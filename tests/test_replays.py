"""Replays for the playground (scripts/export_replays.py) and the server that shows them
(scripts/serve_playground.py). Short PedNStream runs on the final map (SIMULATED)."""
import json
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

import params
from ml import data, hotspots
from ml.zones import load_zones
from scripts.export_replays import ai_block, alerts_by_night, build_replay, map_json, table_diff, walkways
from scripts.serve_playground import FIXED, resolve
from tests.fakes import fake_meta, fake_night
from tests.test_m2_night import TPL, ZONES, rush
from twin.night import run_night

needs_map = pytest.mark.skipif("walk_m" not in ZONES, reason="needs twin/map_zones.csv from the map adapter")


@pytest.fixture(scope="module")
def short_night():
    sc = rush(21, people=9000, minutes=20)
    beh, net = run_night(sc, ZONES, TPL, minutes=30)
    return sc, beh, net


@needs_map
def test_walkway_people_add_up_to_their_zone_in_the_night_table(short_night):
    """Read at the wrong step, the walkways would drift from the night table the forecaster uses."""
    _, beh, net = short_night
    walk, table, L = walkways(beh, net), beh.table(), beh.L
    assert len(walk) == len(L.directed) and all(len(w["p"]) == beh.recorded == len(w["s"]) for w in walk.values())
    people = table.pivot(index="zone_id", columns="t_min", values="people")
    skip = set(np.atleast_1d(L.gate_z)) | set(np.atleast_1d(L.door_zone))   # gate queues and people at venue doors
    checked = 0
    for z, keys in L.zone_links.items():
        if z in skip:
            continue
        total = np.sum([walk[f"{u}_{v}"]["p"] for u, v in keys], axis=0)
        np.testing.assert_allclose(total, people.loc[L.zid[z]].to_numpy()[: beh.recorded], atol=0.5 * len(keys) + 1e-9)
        checked += 1
    assert checked >= 10
    assert max(max(w["p"]) for w in walk.values()) > 0


@needs_map
def test_a_short_night_makes_a_replay_the_page_can_read(short_night):
    sc, beh, net = short_night
    replay, entry = build_replay(sc, beh.table(), walkways(beh, net), {"ai_seed": None, "alerts": []}, 0.0)
    n = beh.recorded
    json.dumps(replay, allow_nan=False)                       # the page's JSON.parse rejects NaN
    assert replay["minutes"] == n and replay["ai"] is None and replay["check"]["same_as_training_data"]
    assert set(replay["zones"]) == set(ZONES.zone_id)
    scored = set(hotspots.scored_zones(load_zones()))
    for z, s in replay["zones"].items():
        assert len(s["p"]) == len(s["q"]) == len(s["lv"]) == n
        assert all(v is None for v in s["lv"]) == (z not in scored)
    assert all(len(v) == n for v in replay["site"].values())
    assert replay["attendance"] == 9000 and replay["lineup"] and replay["headliner"]["act"]
    assert entry["file"] == f"night_{sc.night_id:04d}.json" and entry["hotspots"] == len(replay["hotspots"])


def test_ai_block_marks_the_hotspots_an_alert_warned_about():
    eps = pd.DataFrame({"night_id": 7, "zone_id": ["Z15", "Z16"], "start": [100, 200], "end": [110, 205], "peak": [4.5, 5.2]})
    alerts = [{"zone_id": "Z15", "t_min": 80, "eta_min": np.nan, "amber_soon": 1},
              {"zone_id": "Z16", "t_min": 150, "eta_min": 10.0, "amber_soon": 0}]   # 50 min before: too early to count
    block, warned = ai_block(7, 3, alerts, eps)
    assert warned == [20, None]
    assert block == {"seed": 3, "lead_min": params.load().alerts.lead_min,
                     "alerts": [{"zone": "Z15", "t": 80, "eta": None, "ok": True},
                                {"zone": "Z16", "t": 150, "eta": 10, "ok": False}]}
    assert ai_block(7, None, alerts, eps) == (None, [None, None])


def test_table_diff_finds_any_change_to_a_night_table():
    a = fake_night(1, minutes=20)
    assert table_diff(a, a.copy()) == 0.0
    assert table_diff(a, a.sample(frac=1, random_state=0)) == 0.0     # row order doesn't matter
    b = a.copy()
    b.loc[5, "people"] += 3
    assert table_diff(a, b) == 3.0
    c = a.copy()
    c.loc[5, "clock"] = "99:99"
    assert table_diff(a, c) == float("inf")
    assert table_diff(a, a.iloc[1:]) == float("inf")
    assert table_diff(a, a[a.columns[::-1]]) == float("inf")
    d, e = a.copy(), a.copy()
    d.loc[3, "density"] = e.loc[3, "density"] = np.nan
    assert table_diff(d, e) == 0.0
    assert table_diff(d, a) == float("inf")


def test_each_night_gets_alerts_from_a_model_that_never_saw_it(tmp_path):
    meta = fake_meta(range(1, 41))
    rows = [{"night_id": n, "zone_id": "Z15", "t_min": 50 + s, "score": 0.9, "amber_soon": 1, "eta_min": np.nan,
             "seed": s, "method": m}
            for s in (0, 1, 2) for n in data.split_ids(meta, s)["test"] for m in ("lightgbm", "threshold")]
    pd.DataFrame(rows).to_csv(tmp_path / "fired_alerts.csv", index=False)
    seed_of, alerts = alerts_by_night(tmp_path, meta)
    for n, s in seed_of.items():
        assert s == min(k for k in (0, 1, 2) if n in data.split_ids(meta, k)["test"])
        (only,) = alerts[n]                                   # that seed's LightGBM alert, not the threshold alarm's
        assert (only["zone_id"], only["t_min"], only["amber_soon"]) == ("Z15", 50 + s, 1) and pd.isna(only["eta_min"])
    tested = {n for s in (0, 1, 2) for n in data.split_ids(meta, s)["test"]}
    assert set(seed_of) == tested
    assert alerts_by_night(None, meta) == ({}, {})
    assert alerts_by_night(tmp_path / "no-run", meta) == ({}, {})


def test_map_json_paths_run_from_each_link_start_to_its_end():
    """The page walks dots along link paths: a path drawn backwards would send people the wrong way."""
    m = map_json()
    nodes = {n["id"]: (n["x"], n["y"]) for n in m["nodes"]}
    for link in m["links"]:
        (x0, y0), (x1, y1) = link["path"][0], link["path"][-1]
        assert np.hypot(x0 - nodes[link["a"]][0], y0 - nodes[link["a"]][1]) < 1.0, link["id"]
        assert np.hypot(x1 - nodes[link["b"]][0], y1 - nodes[link["b"]][1]) < 1.0, link["id"]
    ids = {link["id"] for link in m["links"]}
    assert all(set(z["links"]) <= ids for z in m["zones"])
    assert {z["id"] for z in m["zones"] if z["scored"]} == set(hotspots.scored_zones(load_zones()))
    d = params.load().density
    assert m["bands"] == {"green": d.green, "amber": d.amber, "red": d.red}
    assert all(n["zone"] for n in m["nodes"] if n["kind"] == "gate")
    json.dumps(m, allow_nan=False)


def test_the_map_svg_shares_the_frame_of_map_json():
    """The page draws the crowds over the repo's map.svg in metres: every zone and building shape in
    the SVG must be the polygon the twin uses, at the same coordinates."""
    root = ET.parse(FIXED["/map.svg"]).getroot()
    m = map_json()
    shapes = {z["id"]: z["poly"] for z in m["zones"]} | {b["id"]: b["poly"] for b in m["buildings"]}
    drawn = [p for p in root.iter("{http://www.w3.org/2000/svg}polygon") if p.get("id") in shapes]
    assert {p.get("id") for p in drawn} == set(shapes)                     # all 30 zones and 96 buildings
    for p in drawn:
        pts = [[float(v) for v in xy.split(",")] for xy in p.get("points").split()]
        np.testing.assert_allclose(pts, shapes[p.get("id")], atol=0.01, err_msg=p.get("id"))


def test_the_server_only_serves_its_two_folders(tmp_path):
    page, replays = tmp_path / "page", tmp_path / "replays"
    page.mkdir()
    replays.mkdir()
    (page / "index.html").write_text("page")
    (replays / "manifest.json").write_text("{}")
    (tmp_path / "secret.txt").write_text("secret")
    assert resolve("/", page, replays) == (page / "index.html").resolve()
    assert resolve("/?nights=3", page, replays) == (page / "index.html").resolve()
    assert resolve("/replays/manifest.json", page, replays) == (replays / "manifest.json").resolve()
    for bad in ["/../secret.txt", "/replays/../../secret.txt", "/..%2fsecret.txt", "/replays/..%5c..%5csecret.txt",
                "/replays/..\\..\\secret.txt", f"/{tmp_path.as_posix()}/secret.txt", "/C:/Windows/win.ini"]:
        got = resolve(bad, page, replays)
        assert got is None or any(base.resolve() in got.parents for base in (page, replays)), bad
    svg = FIXED["/map.svg"]
    assert svg.exists() and resolve("/map.svg", page, replays, FIXED) == svg    # the repo's map, nothing else
    assert resolve("/map.svg/../secret.txt", page, replays, FIXED) == (page / "secret.txt").resolve()
