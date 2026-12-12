"""M2: the 2D map adapter. Uses a TOY map written to a temporary folder (test only, not the real map):
the tracer's zone names laid out on a straight 1.2 km line, with junctions every 50 m."""
import subprocess
import sys

import pandas as pd
import pytest

from twin import map_adapter, schedule, validate
from twin.zone_model import simulate

TPL = schedule.load_template()
# name, type, x (m), area (m2); y = 0 for every zone. "Piaţeta" is typed with a cedilla on purpose.
TOY = [("Entrance NW", "entrance", 0, 720), ("Berăria Nibiru", "venue", 200, 1500), ("Eclipse", "music_spot", 300, 400),
       ("Cafés/bars", "bar", 450, 800), ("The Fool", "venue", 500, 600), ("Piaţeta Nibiru", "music_spot", 550, 700),
       ("Nibiru Central Stage", "venue", 600, 4000), ("The Bus", "music_spot", 650, 350),
       ("Domeniile Mitroi", "music_spot", 700, 300), ("Food Corner Central crescent", "food", 750, 1500),
       ("Hospital / medical", "safety", 850, 300), ("Toilet cluster 01", "toilets", 900, 400),
       ("Pizza Mafia", "music_spot", 1000, 250), ("Nibiru Arena", "venue", 1100, 7500), ("Entrance SE", "entrance", 1200, 720),
       ("North avenue", "walkway", 200, 3000), ("Central ring", "walkway", 600, 4000), ("East promenade", "walkway", 1000, 3000)]
NO_NODE = {"Hospital / medical"}


def walkway_at(x):
    return "North avenue" if x < 400 else "Central ring" if x < 800 else "East promenade"


def write_toy(folder, drop=(), links=True):
    rows = [r for r in TOY if r[0] not in drop]
    zid = {name: f"Z{i + 1:02d}" for i, (name, *_) in enumerate(rows)}
    zones = pd.DataFrame([{"zone_id": zid[n], "name": n, "type": t, "area_m2": a, "amber_people": 4 * a, "red_people": 5 * a,
                           "x_m": x, "y_m": 50, "polygon": "", "node_ids": "", "link_ids": ""} for n, t, x, a in rows])
    zones.to_csv(folder / "zones.csv", index=False, encoding="utf-8")
    if not links:
        return zid
    nodes, edges = [], []
    for x in range(0, 1201, 50):                                   # junctions along the walkways
        nodes.append({"node_id": len(nodes), "name": f"J{x}", "kind": "junction", "x_m": x, "y_m": 0, "zone_id": zid[walkway_at(x)]})
    for i in range(len(nodes) - 1):
        edges.append((i, i + 1, 50.0, zid[walkway_at(nodes[i]["x_m"] + 25)]))
    for n, t, x, _ in rows:                                        # one node per zone, 30 m off the walkway
        if t == "walkway" or n in NO_NODE:
            continue
        nodes.append({"node_id": len(nodes), "name": n, "kind": "venue", "x_m": x, "y_m": 30, "zone_id": zid[n]})
        edges.append((x // 50, len(nodes) - 1, 30.0, zid[n]))
    pd.DataFrame(nodes).to_csv(folder / "nodes.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"link_id": f"{u}_{v}", "from_node": u, "to_node": v, "length_m": d, "width_m": 6, "kind": "walkway",
                   "gate_width_m": "", "zone_id": z} for u, v, d, z in edges]).to_csv(folder / "links.csv", index=False, encoding="utf-8")
    return zid


def test_names_walkways_and_regions(tmp_path):
    zid = write_toy(tmp_path)
    z = map_adapter.adapt(tmp_path, TPL).set_index("map_name")
    assert z.loc["Nibiru Arena", "name"] == "Arena" and z.loc["Piaţeta Nibiru", "name"] == "Piațeta"
    assert z.loc["Cafés/bars", "name"] == "Cafés/bars"                       # non-stage zones keep the map name
    for n, t, x, _ in TOY:
        if t != "walkway":
            assert z.loc[n, "access_walkway"] == zid[walkway_at(x)], n
    assert z.loc["Hospital / medical", "access_how"] == "nearest" and z.loc["The Bus", "access_how"] == "network"
    assert (z.loc["Entrance NW", "region"], z.loc["Central ring", "region"], z.loc["Entrance SE", "region"]) == ("N", "C", "S")


def test_adapted_map_runs_through_the_generator(tmp_path):
    write_toy(tmp_path)
    zones = map_adapter.adapt(tmp_path, TPL)
    validate.check_zones(zones, TPL)
    sc = schedule.randomise_night(1, 1, TPL, zones)
    validate.check_scenario(sc, zones, TPL)
    validate.check_table(simulate(sc, zones), sc, zones)


def test_missing_stage_names_the_map_zones(tmp_path):
    write_toy(tmp_path, drop={"The Bus"})
    with pytest.raises(KeyError, match="The Bus.*Map zone names"):
        map_adapter.adapt(tmp_path, TPL)


def test_without_nodes_and_links_uses_nearest_walkway(tmp_path):
    write_toy(tmp_path, links=False)
    zones = map_adapter.adapt(tmp_path, TPL)
    assert set(zones.loc[zones.type != "walkway", "access_how"]) == {"nearest"}
    validate.check_zones(zones, TPL)


def test_command_line_writes_the_zones_table(tmp_path):
    write_toy(tmp_path)
    out = tmp_path / "map_zones.csv"
    res = subprocess.run([sys.executable, "-m", "twin.map_adapter", "--contracts", str(tmp_path), "--out", str(out)],
                         capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, res.stderr
    assert len(schedule.load_zones(out)) == len(TOY) and "18 zones" in res.stdout
