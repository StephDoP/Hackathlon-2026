"""Replays of the SIMULATED nights for the playground (app/playground):
python -m scripts.export_replays [--nights 3 7 12 | --tested] [--workers 4] [--run <train_eval run folder>] [--overwrite]

Each ordinary night of HACK_DATA/nights runs again on PedNStream from its own seed, the way
scripts.make_nights made it, and is checked against its night table (runs repeat exactly on the
laptop that made the nights). Written to HACK_DATA/replays/:
  map.json            walkways (with their drawn paths), zones, buildings and the site outline, in metres
  night_0001.json ... per minute: people and walking speed on each walkway in each direction; people,
                      queue and hotspot level per zone; the night's hotspots; and the forecaster's alerts
                      when a model of the run never saw the night (it was in that model's test split)
  manifest.json       one entry per exported night, rewritten as each night finishes (the page follows it)
Nights already exported are skipped unless --overwrite. The demo and stress nights never run again:
their settings are sealed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml import data, evaluate, hotspots
from ml.zones import load_zones
from twin import schedule, validate
from twin.network import CONTRACTS

MAP_META = Path(__file__).resolve().parents[1] / "hackstage-brain" / "05-Tech" / "nibiru-map" / "map_meta.json"
LABEL = ("SIMULATED: PedNStream twin on a synthetic layout (an AI-assisted trace of the NIBIRU site, "
         "not the official map); nothing here is measured at a real event")


# --- files ---------------------------------------------------------------------------------------
def write_json(path: Path, obj) -> None:
    """Write whole or not at all, so the page never reads half a file."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False), encoding="utf-8")
    os.replace(tmp, path)


def sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def newest_run(runs: Path) -> Path | None:
    found = sorted(runs.glob("*_seeds"))
    return found[-1] if found else None


# --- the map -------------------------------------------------------------------------------------
def map_json() -> dict:
    """The 2D map in metres, x right and y down from the top left (contracts/ and the map's meta)."""
    meta = json.loads(MAP_META.read_text(encoding="utf-8"))
    nodes = pd.read_csv(CONTRACTS / "nodes.csv", dtype={"zone_id": str}, keep_default_na=False)
    links = pd.read_csv(CONTRACTS / "links.csv", dtype={"link_id": str, "zone_id": str})
    zones = pd.read_csv(CONTRACTS / "zones.csv", dtype={"zone_id": str})
    blds = pd.read_csv(CONTRACTS / "buildings.csv", dtype={"zone_id": str})
    at = {int(n): [x, y] for n, x, y in zip(nodes.node_id, nodes.x_m, nodes.y_m)}
    scored = set(hotspots.scored_zones(load_zones()))
    paths, styles, d = meta["link_paths_m"], meta.get("label_styles", {}), params.load().density
    return {
        "label": LABEL,
        "width_m": meta["width_m"], "height_m": meta["height_m"], "perimeter": meta["perimeter"],
        "bands": {"green": d.green, "amber": d.amber, "red": d.red},
        "nodes": [{"id": int(n), "x": x, "y": y, "kind": k, "name": nm, "zone": z or None}
                  for n, x, y, k, nm, z in zip(nodes.node_id, nodes.x_m, nodes.y_m, nodes["kind"], nodes["name"], nodes.zone_id)],
        "links": [{"id": i, "a": int(a), "b": int(b), "w": w, "len": ln, "kind": k, "zone": z,
                   "path": paths.get(i) or [at[int(a)], at[int(b)]]}
                  for i, a, b, w, ln, k, z in zip(links.link_id, links.from_node, links.to_node, links.width_m,
                                                  links.length_m, links.kind, links.zone_id)],
        "zones": [{"id": z, "name": nm, "type": t, "scored": z in scored, "area": a, "x": x, "y": y,
                   "poly": json.loads(p), "links": links.loc[links.zone_id == z, "link_id"].tolist()}
                  for z, nm, t, a, x, y, p in zip(zones.zone_id, zones["name"], zones["type"], zones.area_m2,
                                                  zones.x_m, zones.y_m, zones.polygon)],
        "buildings": [{"id": b, "name": nm, "category": c, "zone": z, "poly": json.loads(p), "label": styles.get(b)}
                      for b, nm, c, z, p in zip(blds.building_id, blds["name"], blds.category, blds.zone_id, blds.polygon)],
    }


# --- one night -----------------------------------------------------------------------------------
def ints(a) -> list[int]:
    return np.rint(np.asarray(a, dtype=float)).astype(int).tolist()


def walkways(beh, net) -> dict:
    """People and walking speed (m/s) on each walkway direction ("u_v": u to v) for every minute,
    read at the step at which the behaviour layer records that minute (its end)."""
    from twin.night import STEPS_PER_MIN
    n_min = beh.recorded
    last = len(net.links[beh.L.directed[0]].num_pedestrians) - 2   # the run's final step
    idx = np.minimum(STEPS_PER_MIN * (np.arange(n_min) + 1), last)
    return {f"{u}_{v}": {"p": ints(net.links[(u, v)].num_pedestrians[idx]),
                         "s": np.round(np.nan_to_num(net.links[(u, v)].speed[idx].astype(float)), 2).tolist()}
            for u, v in beh.L.directed}


def table_diff(new: pd.DataFrame, old: pd.DataFrame) -> float:
    """Largest difference between the re-run's night table and the stored one the forecaster used;
    inf if their rows, columns or text differ."""
    if list(new.columns) != list(old.columns) or len(new) != len(old):
        return float("inf")
    a, b = (t.sort_values(data.KEYS).reset_index(drop=True) for t in (new, old))
    num = a.select_dtypes("number").columns
    text = [c for c in a.columns if c not in num]
    if not (a[text].astype(str).to_numpy() == b[text].astype(str).to_numpy()).all():
        return float("inf")
    x, y = a[num].to_numpy(float), b[num].to_numpy(float)
    both_nan = np.isnan(x) & np.isnan(y)
    if (np.isnan(x) ^ np.isnan(y)).any():
        return float("inf")
    return float(np.where(both_nan, 0.0, np.abs(x - y)).max())


def zone_series(level_table: pd.DataFrame) -> dict:
    """Per zone and minute: people, queue and hotspot level (None where zones aren't scored)."""
    out = {}
    for z, g in level_table.sort_values("t_min").groupby("zone_id"):
        lv = g[hotspots.LEVEL].to_numpy(float)
        out[str(z)] = {"p": ints(g.people), "q": ints(g.queue),
                       "lv": [None if np.isnan(v) else round(float(v), 2) for v in lv]}
    return out


def ai_block(night_id: int, ai_seed, alerts: list[dict], eps: pd.DataFrame):
    """The forecaster's alerts on this night and the warning each hotspot got (None: missed or no AI)."""
    if ai_seed is None:
        return None, [None] * len(eps)
    fired = pd.DataFrame(alerts, columns=["zone_id", "t_min", "eta_min", "amber_soon"]).assign(night_id=night_id)
    warn = evaluate.match(fired, eps)
    block = {"seed": int(ai_seed), "lead_min": params.load().alerts.lead_min,
             "alerts": [{"zone": z, "t": int(t), "eta": None if pd.isna(e) else int(e), "ok": bool(s == 1)}
                        for z, t, e, s in zip(fired.zone_id, fired.t_min, fired.eta_min, fired.amber_soon)]}
    return block, [None if pd.isna(w) else int(w) for w in warn]


def build_replay(sc, table: pd.DataFrame, walk: dict, job: dict, diff: float) -> tuple[dict, dict]:
    minutes = len(next(iter(walk.values()))["p"])                 # the recorded minutes (all 570 on a full night)
    lv = hotspots.add_level(table[table.t_min < minutes], load_zones())
    zs = zone_series(lv)
    linked = {z for z in pd.read_csv(CONTRACTS / "links.csv", dtype={"zone_id": str}).zone_id}
    zones = load_zones()
    walking = np.sum([w["p"] for w in walk.values()], axis=0)
    inside = np.sum([s["p"] for z, s in zs.items() if z not in linked], axis=0)
    queuing = np.sum([s["q"] for z, s in zs.items() if zones.at[z, "type"] == "entrance"], axis=0)
    eps = evaluate.episodes(lv)
    ai, warned = ai_block(sc.night_id, job["ai_seed"], job["alerts"], eps)
    head = schedule.headliner(sc.lineup)
    names = zones["name"].to_dict()
    hots = [{"zone": z, "start": int(s), "end": int(e), "peak": round(float(p), 2), "warning": w}
            for z, s, e, p, w in zip(eps.zone_id, eps.start, eps.end, eps.peak, warned)]
    replay = {
        "id": sc.night_id, "label": LABEL, "minutes": minutes, "start_clock": "18:00",
        "attendance": int(sc.hidden["hidden_attendance_actual"]), "attendance_expected": int(sc.meta["attendance_expected"]),
        "arrival_profile": sc.meta["arrival_profile"],
        "headliner": {"zone": head["zone_id"], "stage": names.get(head["zone_id"], head["zone_id"]),
                      "act": head["act"], "start": head["start"]},
        "lineup": [{"zone": r.zone_id, "stage": names.get(r.zone_id, r.zone_id), "act": r.act, "tier": r.tier,
                    "start": int(r.start_min), "end": int(r.end_min), "impact": round(float(r.impact), 2)}
                   for r in sc.lineup.itertuples()],
        "walkways": walk, "zones": zs,
        "site": {"walking": ints(walking), "inside": ints(inside), "queuing": ints(queuing)},
        "hotspots": hots, "ai": ai,
        "check": {"same_as_training_data": diff < 1e-6, "max_diff": diff if np.isfinite(diff) else None},
    }
    entry = {"id": sc.night_id, "file": f"night_{sc.night_id:04d}.json", "attendance": replay["attendance"],
             "arrival_profile": replay["arrival_profile"],
             "headliner": f"{head['act']} · {replay['headliner']['stage']} {head['start']}",
             "hotspots": len(hots), "peak": max((h["peak"] for h in hots), default=None),
             "ai_seed": None if ai is None else ai["seed"], "warned": sum(w is not None for w in warned),
             "false_alerts": 0 if ai is None else sum(not a["ok"] for a in ai["alerts"]),
             "same_as_training_data": replay["check"]["same_as_training_data"]}
    return replay, entry


def one_replay(job: dict) -> dict:
    """Worker: run one night again, check it, write its replay and return its manifest entry."""
    from twin import night
    t0 = time.time()
    np.random.seed(job["seed"] % 2**32)                 # as scripts.make_nights.one_night
    tpl, zones = schedule.load_template(scenario=job["scenario"]), schedule.load_zones()
    sc = schedule.randomise_night(job["night_id"], job["seed"], tpl, zones, "pool")
    validate.check_scenario(sc, zones, tpl)
    beh, net = night.run_night(sc, zones, tpl)
    table = beh.table()
    diff = table_diff(table, pd.read_parquet(Path(job["src"]) / f"night_{job['night_id']:04d}.parquet"))
    replay, entry = build_replay(sc, table, walkways(beh, net), job, diff)
    write_json(Path(job["out"]) / entry["file"], replay)
    return {**entry, "seconds": round(time.time() - t0, 1)}


# --- all nights ----------------------------------------------------------------------------------
def alerts_by_night(run: Path | None, meta: pd.DataFrame) -> tuple[dict, dict]:
    """For each night, the first seed of the run whose model never saw it (a test night), and that
    model's LightGBM alerts on it."""
    if run is None or not (run / "fired_alerts.csv").exists():
        return {}, {}
    fired = pd.read_csv(run / "fired_alerts.csv", dtype={"zone_id": str})
    fired = fired[fired.method == "lightgbm"]
    seed_of: dict[int, int] = {}
    for s in sorted(fired.seed.unique()):
        for n in data.split_ids(meta, int(s))["test"]:
            seed_of.setdefault(int(n), int(s))
    alerts = {n: fired[(fired.seed == s) & (fired.night_id == n)][["zone_id", "t_min", "eta_min", "amber_soon"]]
              .to_dict("records") for n, s in seed_of.items()}
    return seed_of, alerts


def check_sources(gen: dict) -> None:
    """Warn when the template or zones changed since the nights were made (the re-runs may differ)."""
    now = {"template_sha": sha16(schedule.TEMPLATE), "zones_sha": sha16(schedule.default_zones())}
    for k, v in now.items():
        if gen.get(k) != v:
            print(f"warning: {k} is {v}, the nights were made with {gen.get(k)}; re-runs may differ")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nights", type=int, nargs="*", help="night ids (default: every ordinary night)")
    ap.add_argument("--tested", action="store_true", help="only nights a model of the run never saw (the nights with AI alerts)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--run", type=Path, default=None, help="train_eval run with fired_alerts.csv (default: the newest *_seeds run)")
    ap.add_argument("--overwrite", action="store_true", help="export nights again even if their replay exists")
    args = ap.parse_args()

    root = data.hack_data()
    src, out = root / "nights", root / "replays"
    out.mkdir(parents=True, exist_ok=True)
    gen = json.loads((src / "generation.json").read_text(encoding="utf-8"))
    check_sources(gen)
    meta = data.load_meta()
    ordinary = meta[~meta.split.isin(data.HELD_OUT)]
    ids = args.nights or ordinary.night_id.astype(int).tolist()
    if sealed := sorted(set(ids) - set(ordinary.night_id.astype(int))):
        raise SystemExit(f"only ordinary nights can run again (demo and stress settings are sealed): {sealed}")
    run = args.run or newest_run(root / "runs")
    seed_of, alerts = alerts_by_night(run, meta)
    print(f"AI alerts from {run} ({len(seed_of)} nights were test nights of a seed)" if run else "no run: no AI alerts")
    if args.tested and not (ids := [i for i in ids if i in seed_of]):
        raise SystemExit("--tested: no night has AI alerts (is there a train_eval run with fired_alerts.csv?)")
    write_json(out / "map.json", map_json())

    man_path = out / "manifest.json"
    old = json.loads(man_path.read_text(encoding="utf-8"))["nights"] if man_path.exists() else []
    entries = {e["id"]: e for e in old if (out / e["file"]).exists()}
    manifest = {"label": LABEL, "total_nights": len(ordinary), "rows_per_night": 0, "run": str(run) if run else None}
    manifest["rows_per_night"] = len(pd.read_parquet(src / f"night_{ids[0]:04d}.parquet"))
    scenario = None if gen.get("scenario", "realistic") == "realistic" else gen["scenario"]
    info = ordinary.set_index("night_id")
    todo = [i for i in ids if args.overwrite or i not in entries]
    jobs = [{"night_id": i, "seed": int(info.at[i, "seed"]), "scenario": scenario, "src": str(src), "out": str(out),
             "ai_seed": seed_of.get(i), "alerts": alerts.get(i, [])}
            for i in todo]
    write_json(man_path, {**manifest, "nights": sorted(entries.values(), key=lambda e: e["id"])})
    print(f"{len(todo)} nights to export on {args.workers} workers ({len(ids) - len(todo)} already done) -> {out}", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for done, fut in enumerate(as_completed([ex.submit(one_replay, j) for j in jobs]), 1):
            e = fut.result()
            entries[e["id"]] = e
            write_json(man_path, {**manifest, "nights": sorted(entries.values(), key=lambda x: x["id"])})
            same = "same as its night table" if e["same_as_training_data"] else "DIFFERS from its night table"
            print(f"[{done}/{len(jobs)} {time.time() - t0:5.0f} s] night {e['id']}: {e['hotspots']} hotspots, "
                  f"AI seed {e['ai_seed']}, {e['seconds']} s, {same}", flush=True)
    print(f"done in {time.time() - t0:.0f} s; serve with: python -m scripts.serve_playground")


if __name__ == "__main__":
    main()
