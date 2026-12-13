"""The unseen demo night for the dashboard (app/): python -m scripts.build_demo [--run FOLDER] [--threads 4]

Night 101 is the demo night: split "demo" in nights.csv, in no training, validation or test split of
any model, its settings sealed. This script
1. runs it again on PedNStream from the seed in HACK_DATA/sealed/demo.json (only its night id and
   seed are read; the hidden settings never reach the replay) and checks the re-run equals
   night_0101.parquet, the table the dashboard's numbers come from;
2. builds its features with ml.features and checks they never look ahead (changing the night after
   minute 300 leaves every earlier feature unchanged); the night is padded with copies of its last
   minute so the forecasts reach its end (features look back only, so the padding changes nothing
   before it);
3. forecasts +10, +20 and +30 min with the 5 models of a train_eval run (one per split): the mean
   is the forecast, the lowest and highest of the 5 the band. Each model votes when its alert score
   (highest forecast over the horizons) reaches its own LightGBM threshold from alerts.csv; an alert
   fires (ml.alerts.fire) when 3 or more of the 5 vote. P(amber) is the share of models voting; the
   ETA is the first horizon whose mean forecast reaches amber (ml.alerts.eta);
4. checks the alerts against the night's hotspots (D-019 level): warned N min ahead, false, missed;
5. writes app/public/replays/demo.json in the dashboard's replay format (app/scripts/make-sample.mjs),
   plus meta.unseen, zones[].scored and per frame level, wait, link_people and fc.
Then run `npm run prepare-data` in app/ to list it. SIMULATED: a night of the twin, not a real event.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import params
from ml import alerts, data, evaluate, features, hotspots
from ml.zones import CONTRACTS, load_zones, neighbours
from scripts.export_replays import newest_run, table_diff, walkways, write_json

APP = Path(__file__).resolve().parents[1] / "app"
OUT = APP / "public" / "replays" / "demo.json"
MAP_META = Path(__file__).resolve().parents[1] / "hackstage-brain" / "05-Tech" / "nibiru-map" / "map_meta.json"
MAP_DIR = "site-map"            # app/src/config.js MAP_DIR
VOTES = 3                       # models out of 5 that must reach their threshold for an alert
DATE = "2026-12-13"             # the day the night was simulated; the twin has no festival date
LOOK_AHEAD_CHECK = 300          # minute after which the night is changed to prove features look back only
MAX_MB = 15
LABEL = "SIMULATED"


# --- the night -------------------------------------------------------------------------------------
def sealed_file(root: Path) -> Path:
    """The demo night's sealed settings: scripts.make_nights writes them to sealed/ for nights made
    straight into nights/, else to sealed/<folder>/; nights/delivery.json names the folder the
    nights in use came from."""
    delivery = root / "nights" / "delivery.json"
    if delivery.exists():
        folder = Path(json.loads(delivery.read_text(encoding="utf-8"))["from"]).name
        if (root / "sealed" / folder / "demo.json").exists():
            return root / "sealed" / folder / "demo.json"
    return root / "sealed" / "demo.json"


def demo_settings(root: Path) -> tuple[int, int]:
    """Night id and seed of the demo night from its sealed settings. Nothing else is read out."""
    rec = json.loads(sealed_file(root).read_text(encoding="utf-8"))
    if rec.get("split") != "demo":
        raise SystemExit("sealed/demo.json is not the demo night")
    return int(rec["night_id"]), int(rec["seed"])


def rerun(night_id: int, seed: int, scenario) -> tuple[object, pd.DataFrame, dict]:
    """Run the demo night again, the way scripts.make_nights made it: (scenario, table, walkways)."""
    from twin import night, schedule, validate
    np.random.seed(seed % 2**32)
    tpl, zones = schedule.load_template(scenario=scenario), schedule.load_zones()
    sc = schedule.randomise_night(night_id, seed, tpl, zones, "demo")
    validate.check_scenario(sc, zones, tpl)
    beh, net = night.run_night(sc, zones, tpl)
    return sc, beh.table(), walkways(beh, net)


def link_people(walk: dict, links: pd.DataFrame, minutes: int) -> np.ndarray:
    """People per contracts link (both directions together) and minute: [link, minute]."""
    out = np.zeros((len(links), minutes))
    for i, (a, b) in enumerate(zip(links.from_node, links.to_node)):
        for key in (f"{a}_{b}", f"{b}_{a}"):
            if key in walk:
                out[i] += np.asarray(walk[key]["p"][:minutes], dtype=float)
    return out


# --- features and forecasts ------------------------------------------------------------------------
def pad(table: pd.DataFrame, extra: int) -> pd.DataFrame:
    """The night with `extra` more minutes, each a copy of its last minute."""
    last_t = int(table.t_min.max())
    last = table[table.t_min == last_t]
    more = [last.assign(t_min=last_t + k, clock=data.clock(last_t + k)) for k in range(1, extra + 1)]
    return pd.concat([table, *more], ignore_index=True)


def demo_features(table: pd.DataFrame, meta: pd.DataFrame, zones: pd.DataFrame, nbrs: dict) -> pd.DataFrame:
    """Features for every minute from history_min to the night's last minute, labels dropped (the
    padded minutes would make them wrong). Rows are in features.build order."""
    p = params.load()
    ahead = max(p.forecast.horizons + [p.alerts.lead_min])
    x = features.build(pad(table, ahead), meta, zones, nbrs)
    return x[x.t_min <= table.t_min.max()].drop(columns=features.labels()).reset_index(drop=True)


def looks_back_only(table: pd.DataFrame, meta, zones, nbrs, at: int = LOOK_AHEAD_CHECK) -> bool:
    """True when changing the night from minute `at` on leaves every feature before it unchanged."""
    changed = table.copy()
    later = changed.t_min >= at
    for c in ("people", "density", "queue", "inflow", "outflow", *data.OPTIONAL_COLUMNS):
        if c in changed:
            changed.loc[later, c] = changed.loc[later, c] * 3 + 1
    a, b = (demo_features(t, meta, zones, nbrs) for t in (table, changed))
    a, b = a[a.t_min < at], b[b.t_min < at]
    cols = features.feature_columns(a)
    return a[cols].equals(b[cols])


def load_models(run: Path, seeds, horizons) -> dict:
    return {s: {h: lgb.Booster(model_file=str(run / "models" / f"seed{s}" / f"lgbm_{features.label(h)}.txt"))
                for h in horizons} for s in seeds}


def ensemble(x: pd.DataFrame, models: dict, thresholds: dict, threads: int = 4) -> dict:
    """Mean, lowest and highest forecast per horizon over the models, each model's vote, the votes
    and P(amber) = share of models voting."""
    seeds = sorted(models)
    horizons = sorted(next(iter(models.values())))
    fc = {s: {h: np.clip(b.predict(x[b.feature_name()], num_threads=threads), 0, None)
              for h, b in models[s].items()} for s in seeds}
    out = {"mean": {}, "lo": {}, "hi": {}}
    for h in horizons:
        stack = np.vstack([fc[s][h] for s in seeds])
        out["mean"][h], out["lo"][h], out["hi"][h] = stack.mean(0), stack.min(0), stack.max(0)
    vote = np.vstack([np.max(np.vstack(list(fc[s].values())), axis=0) >= thresholds[s] for s in seeds])
    out["votes"] = vote.sum(0)
    out["p_amber"] = out["votes"] / len(seeds)
    out["threshold"] = float(np.mean([thresholds[s] for s in seeds]))
    return out


def eta_minutes(ens: dict) -> tuple[np.ndarray, np.ndarray]:
    """ETA in minutes and its basis: the first horizon whose mean forecast reaches amber
    (ml.alerts.eta); where none does, the first that reaches the models' mean alert threshold
    (the models under-forecast peaks, EXP-01, so an alert can come with no horizon at amber)."""
    amber = alerts.eta(ens["mean"])
    at_threshold = np.full(len(amber), np.nan)
    for h in sorted(ens["mean"], reverse=True):
        at_threshold = np.where(ens["mean"][h] >= ens["threshold"], h, at_threshold)
    basis = np.where(np.isfinite(amber), "amber", np.where(np.isfinite(at_threshold), "alert threshold", "none"))
    return np.where(np.isfinite(amber), amber, at_threshold), basis


# --- alerts and hotspots ---------------------------------------------------------------------------
def vote_alerts(x: pd.DataFrame, ens: dict, eps: pd.DataFrame, names: dict) -> list[dict]:
    """Alerts where VOTES or more models vote (ml.alerts.fire's rule for one zone's alerts), each
    with its level, P(amber), ETA and outcome against the night's hotspots."""
    p = params.load()
    eta, basis = eta_minutes(ens)
    peak = np.max(np.vstack(list(ens["mean"].values())), axis=0)
    fired = alerts.fire(x, ens["votes"].astype(float), VOTES,
                        extra={"p_amber": ens["p_amber"], "eta": eta, "basis": basis, "peak": peak, "votes": ens["votes"]})
    out = []
    for r in fired.itertuples():
        t, z = int(r.t_min), str(r.zone_id)
        nxt = eps[(eps.zone_id == z) & (eps.start > t) & (eps.start - t <= p.alerts.lead_min)]
        warned = int(nxt.start.min() - t) if len(nxt) else None
        ahead = None if np.isnan(r.eta) else int(r.eta)
        out.append({
            "t": t, "clock": data.clock(t), "zone_id": z, "zone_name": names[z], "card": None,
            "level": "red" if r.peak >= p.density.red else "amber",
            "p_amber": round(float(r.p_amber), 2), "votes": int(r.votes),
            "eta_clock": None if ahead is None else data.clock(t + ahead), "minutes_ahead": ahead, "eta_basis": str(r.basis),
            "outcome": "warned" if warned is not None else "false", "warned_min": warned,
            "outcome_text": f"warned {warned} min ahead" if warned is not None else "false alert: no hotspot within 30 min",
        })
    return out


def hotspot_list(eps: pd.DataFrame, fired: list[dict], night_id: int, names: dict) -> list[dict]:
    """Each hotspot of the night with the warning it got (None: missed)."""
    a = pd.DataFrame([{"night_id": night_id, "zone_id": f["zone_id"], "t_min": f["t"]} for f in fired],
                     columns=["night_id", "zone_id", "t_min"])
    warn = evaluate.match(a, eps) if len(eps) else pd.Series(dtype=float)
    return [{"zone_id": str(e.zone_id), "zone_name": names[str(e.zone_id)], "start": int(e.start), "end": int(e.end),
             "start_clock": data.clock(int(e.start)), "end_clock": data.clock(int(e.end)),
             "peak": round(float(e.peak), 2), "from_green": bool(e.from_green),
             "warning_min": None if pd.isna(w) else int(w),
             "outcome": "missed" if pd.isna(w) else f"warned {int(w)} min ahead"}
            for e, w in zip(eps.itertuples(), warn)]


# --- the replay ------------------------------------------------------------------------------------
def r2(v) -> float | None:
    return None if v is None or not np.isfinite(v) else round(float(v), 2)


def fc_cube(x: pd.DataFrame, ens: dict, zone_ids: list[str], minutes: int) -> np.ndarray:
    """[zone, minute, 10]: d, lo, hi per horizon, then P(amber); NaN where a zone has no forecast."""
    cube = np.full((len(zone_ids), minutes, 10), np.nan)
    zi = pd.Index(zone_ids).get_indexer(x.zone_id.astype(str))
    t = x.t_min.to_numpy()
    for k, h in enumerate(sorted(ens["mean"])):
        cube[zi, t, 3 * k], cube[zi, t, 3 * k + 1], cube[zi, t, 3 * k + 2] = ens["mean"][h], ens["lo"][h], ens["hi"][h]
    cube[zi, t, 9] = ens["p_amber"]
    return cube


def frames(level_table: pd.DataFrame, links_t: np.ndarray, cube: np.ndarray, zone_ids: list[str],
           scored: set) -> list[dict]:
    """One frame per minute: zones in zone_ids order, links in contracts order."""
    cols = ["people", "density", "queue", hotspots.LEVEL] + (["wait_min"] if "wait_min" in level_table else [])
    w = level_table.pivot(index="zone_id", columns="t_min", values=cols)
    get = lambda c: w[c].reindex(zone_ids).to_numpy(float)
    people, dens, queue, lv = get("people"), get("density"), get("queue"), get(hotspots.LEVEL)
    wait = get("wait_min") if "wait_min" in level_table else np.zeros_like(dens)
    first = params.load().forecast.history_min
    out = []
    for t in range(people.shape[1]):
        fc = [] if t < first else [
            [r2(v) for v in cube[i, t]] if z in scored and np.isfinite(cube[i, t]).all() else None
            for i, z in enumerate(zone_ids)]
        out.append({
            "t": t,
            "people": np.rint(people[:, t]).astype(int).tolist(),
            "density": [r2(v) for v in dens[:, t]],
            "queue": np.rint(queue[:, t]).astype(int).tolist(),
            "level": [r2(v) if z in scored else None for z, v in zip(zone_ids, lv[:, t])],
            "wait": [None if not np.isfinite(v) else round(float(v), 1) for v in wait[:, t]],
            "link_people": np.rint(links_t[:, t]).astype(int).tolist(),
            "fc": fc,
        })
    return out


def replay(night_id: int, level_table: pd.DataFrame, links_t: np.ndarray, cube: np.ndarray, zones: pd.DataFrame,
           links: pd.DataFrame, lineup: pd.DataFrame, fired: list[dict], hots: list[dict], extra_meta: dict) -> dict:
    """The dashboard's replay (PLAN, Contracts: Replay; app/scripts/make-sample.mjs) for the unseen night."""
    p = params.load()
    zone_ids = [str(z) for z in zones.index]
    scored = set(hotspots.scored_zones(zones))
    mm = json.loads(MAP_META.read_text(encoding="utf-8"))
    names = zones["name"].to_dict()
    return {
        "meta": {
            "night": f"{night_id} · unseen demo night", "night_id": night_id, "unseen": True, "label": LABEL,
            "title": "Unseen demo night: no model saw it in training, validation or testing", "date": DATE,
            "start_clock": data.clock(0), "minutes": int(level_table.t_min.max()) + 1,
            "map": {"file": f"{MAP_DIR}/{mm.get('file', 'map_clean.png')}", "width_m": mm["width_m"], "height_m": mm["height_m"]},
            "amber": p.density.amber, "red": p.density.red,
            "lineup": [{"zone_id": str(r.zone_id), "stage": names.get(str(r.zone_id), str(r.zone_id)), "act": r.act,
                        "start": data.clock(int(r.start_min)), "end": data.clock(int(r.end_min)),
                        "impact": round(float(r.impact), 2)} for r in lineup.itertuples()],
            "hotspot_rule": hotspots.rule_text(level_table),
            **extra_meta,
        },
        "zones": [{"id": z, "name": names[z], "type": zones.at[z, "type"], "area_m2": round(float(zones.at[z, "area_m2"]), 3),
                   "polygon": json.loads(zones.at[z, "polygon"]) if "polygon" in zones else None, "scored": z in scored}
                  for z in zone_ids],
        "links": [{"id": str(i), "from": int(a), "to": int(b), "width_m": float(w)}
                  for i, a, b, w in zip(links.link_id, links.from_node, links.to_node, links.width_m)],
        "frames": frames(level_table, links_t, cube, zone_ids, scored),
        "alerts": fired,
        "hotspots": hots,
        "cards": [],
        "branches": {},
    }


def unseen(meta: pd.DataFrame, night_id: int, seeds) -> bool:
    """The night is labelled demo and in no split of any model."""
    row = meta[meta.night_id == night_id]
    in_split = any(night_id in data.split_ids(meta, int(s))[k] for s in seeds for k in data.SPLITS)
    return len(row) == 1 and row.split.iloc[0] == "demo" and not in_split


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, default=None, help="train_eval run (default: the newest *_seeds run)")
    ap.add_argument("--threads", type=int, default=4, help="LightGBM prediction threads")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    t0 = time.time()
    root = data.hack_data()
    run = args.run or newest_run(root / "runs")
    cfg = json.loads((run / "config.json").read_text(encoding="utf-8"))
    seeds, horizons = [int(s) for s in cfg["seeds"]], params.load().forecast.horizons
    meta, zones = data.load_meta(), load_zones()
    night_id, seed = demo_settings(root)
    if not unseen(meta, night_id, seeds):
        raise SystemExit(f"night {night_id} is not an unseen demo night")
    print(f"night {night_id}: demo night, in no split of the {len(seeds)} models of {run.name}", flush=True)

    gen = json.loads((root / "nights" / "generation.json").read_text(encoding="utf-8"))
    scenario = None if gen.get("scenario", "realistic") == "realistic" else gen["scenario"]
    sc, table, walk = rerun(night_id, seed, scenario)
    stored = pd.read_parquet(data.night_path(night_id))
    diff = table_diff(table, stored)
    print(f"re-run on PedNStream: {time.time() - t0:.0f} s; largest difference from night_{night_id:04d}.parquet: {diff:g}", flush=True)
    if diff > 1e-6:
        raise SystemExit("the re-run differs from the stored night; the walkers would not match the numbers")

    table = data.load_nights([night_id])                       # the stored table, exactly as the forecaster reads it
    nbrs = neighbours(list(zones.index), CONTRACTS)
    if not looks_back_only(table, meta, zones, nbrs):
        raise SystemExit("features changed when the night after minute 300 changed: look-ahead")
    x = demo_features(table, meta, zones, nbrs)
    thresholds = pd.read_csv(run / "alerts.csv").query("method == 'lightgbm'").set_index("seed")["threshold"].to_dict()
    ens = ensemble(x, load_models(run, seeds, horizons), {int(k): v for k, v in thresholds.items()}, args.threads)
    print(f"features: {len(x):,} rows, no look-ahead; forecasts from {len(seeds)} models", flush=True)

    lv = hotspots.add_level(table, zones)
    eps = evaluate.episodes(lv)
    names = zones["name"].to_dict()
    fired = vote_alerts(x, ens, eps, names)
    hots = hotspot_list(eps, fired, night_id, names)
    warned = [h for h in hots if h["warning_min"] is not None]
    print(f"alerts ({VOTES} of {len(seeds)} models): {len(fired)}; {sum(a['outcome'] == 'warned' for a in fired)} followed by a hotspot, "
          f"{sum(a['outcome'] == 'false' for a in fired)} false. Hotspots: {len(hots)}, warned {len(warned)} "
          f"(median {np.median([h['warning_min'] for h in warned]) if warned else 0:g} min ahead), missed {len(hots) - len(warned)}",
          flush=True)

    links = pd.read_csv(CONTRACTS / "links.csv", dtype={"link_id": str, "zone_id": str})
    minutes = int(table.t_min.max()) + 1
    lineup = pd.read_csv(root / "nights" / "lineups.csv", dtype={"zone_id": str}).query("night_id == @night_id")
    out = replay(night_id, lv, link_people(walk, links, minutes), fc_cube(x, ens, list(map(str, zones.index)), minutes),
                 zones, links, lineup, fired, hots,
                 {"generator": {"script": "scripts/build_demo.py", "run": run.name, "models": len(seeds),
                                "vote": f"{VOTES} of {len(seeds)}", "band": "lowest to highest of the models",
                                "p_amber": "share of models whose alert score reached their own threshold"},
                  "check": {"same_as_stored_table": True, "max_diff": diff, "features_look_back_only": True}})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, out)
    mb = args.out.stat().st_size / 1e6
    print(f"wrote {args.out} ({mb:.1f} MB, {len(out['frames'])} frames) in {time.time() - t0:.0f} s", flush=True)
    if mb > MAX_MB:
        raise SystemExit(f"{args.out} is {mb:.1f} MB, over {MAX_MB} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
