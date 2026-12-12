"""Generate the SIMULATED nights: python -m scripts.make_nights --nights 100 --seed 0 --engine pednstream

Engines (D-015):
  pednstream   PedNStream on the map's walkways, driven by twin/night.py (default) -> HACK_DATA/nights/
  zone_model   the minute-by-minute zone model (labelled fallback) -> HACK_DATA/nights_zone_model/
--scenario <name> uses a named scenario from the template (e.g. high_attendance: 90-100k people a
night); without it the nights are the realistic festival. --out picks another folder. Sealed demo and stress settings: HACK_DATA/sealed/ for HACK_DATA/nights/
(the dataset ml.data loads), otherwise HACK_DATA/sealed/<folder name>/. Never in git.

Writes to the output folder:
  night_0001.parquet ...  one night table per night (contract format)
  nights.csv              one row per night; demo night's hidden_* left blank
  lineups.csv             every set of every night
  arrivals.parquet        arrivals per night, minute and entrance
  quality.csv             pednstream only: conservation and gridlock per night
  generation.json         settings needed to regenerate everything
Night ids: 1..N ordinary, N+1 demo, N+2 stress. Night seed = base seed x 1,000,000 + night id.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ml.data import hack_data, split_nights
from twin import schedule, validate

ENGINES = {"pednstream": "nights", "zone_model": "nights_zone_model"}   # default output folder in HACK_DATA


def one_night(job: tuple) -> tuple[dict, dict, pd.DataFrame, pd.DataFrame, dict]:
    """Worker: build, simulate, validate and save one night. Returns its meta, hidden settings,
    line-up, arrivals and quality checks."""
    night_id, seed, kind, out, template_path, zones_path, engine, scenario = job
    np.random.seed(seed % 2**32)
    tpl, zones = schedule.load_template(Path(template_path), scenario), schedule.load_zones(Path(zones_path))
    sc = schedule.randomise_night(night_id, seed, tpl, zones, kind)
    validate.check_scenario(sc, zones, tpl)
    info: dict = {"night_id": night_id}
    t0 = time.time()
    if engine == "pednstream":
        from twin import night
        table = night.simulate(sc, zones, tpl, info=info)
    else:
        from twin.zone_model import simulate
        table = simulate(sc, zones)
    info["seconds"] = round(time.time() - t0, 1)
    validate.check_table(table, sc, zones, engine=engine)
    table.to_parquet(Path(out) / f"night_{night_id:04d}.parquet", index=False)
    return sc.meta, sc.hidden, sc.lineup, sc.arrivals, info


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nights", type=int, default=100, help="ordinary nights (D-014: about 100)")
    ap.add_argument("--seed", type=int, default=0, help="base seed; changes every night")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--engine", choices=list(ENGINES), default="pednstream")
    ap.add_argument("--scenario", default=None, help="a named scenario from the template; default: the realistic festival")
    ap.add_argument("--zones", default=str(schedule.default_zones()),
                    help="zones table: twin/map_zones.csv if the map adapter has run, else the PROVISIONAL one")
    ap.add_argument("--out", default=None, help="output folder (default: by engine, see above)")
    ap.add_argument("--overwrite", action="store_true", help="replace nights already in the output folder")
    args = ap.parse_args()

    zones = schedule.load_zones(Path(args.zones))
    tpl = schedule.load_template(scenario=args.scenario)
    validate.check_zones(zones, tpl)
    provisional = Path(args.zones).resolve() == schedule.PROVISIONAL_ZONES
    if args.engine == "pednstream" and provisional:
        raise SystemExit("the PedNStream engine needs the map's zones (run python -m twin.map_adapter first)")
    root = hack_data()
    out = (Path(args.out) if args.out else root / ENGINES[args.engine]).expanduser().resolve()
    sealed = root / "sealed" if out == (root / "nights").resolve() else root / "sealed" / out.name
    out.mkdir(parents=True, exist_ok=True)
    sealed.mkdir(parents=True, exist_ok=True)
    if any(out.glob("night_*.parquet")) and not args.overwrite:
        raise SystemExit(f"{out} already has night tables; pass --overwrite to replace them")
    for old in out.glob("night_*.parquet"):
        old.unlink()

    n = args.nights
    kinds = {i: "pool" for i in range(1, n + 1)} | {n + 1: "demo", n + 2: "stress"}
    jobs = [(i, args.seed * 1_000_000 + i, k, str(out), str(schedule.TEMPLATE), args.zones, args.engine, args.scenario)
            for i, k in kinds.items()]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(one_night, jobs, chunksize=1 if args.engine == "pednstream" else 8))
    elapsed = time.time() - t0

    splits = split_nights(range(1, n + 1), seed=0)
    rows = []
    for meta, hidden, _, _, _ in results:
        row = {**meta, **hidden}
        if meta["split"] == "pool":
            row["split"] = splits[meta["night_id"]]
        rows.append(row)
    meta = pd.DataFrame(rows).sort_values("night_id", ignore_index=True)
    for kind in ("demo", "stress"):
        rec = meta[meta.split == kind].iloc[0].to_dict()
        (sealed / f"{kind}.json").write_text(json.dumps(rec, indent=2, default=float, ensure_ascii=False), encoding="utf-8")
    hidden_cols = [c for c in meta.columns if c.startswith("hidden_")]
    meta.loc[meta.split == "demo", hidden_cols] = np.nan
    meta.loc[meta.split == "demo", "seed"] = -1          # the demo seed would regenerate its settings
    validate.check_meta(meta, n)
    meta.to_csv(out / "nights.csv", index=False, encoding="utf-8")
    pd.concat([r[2] for r in results], ignore_index=True).to_csv(out / "lineups.csv", index=False, encoding="utf-8")
    pd.concat([r[3] for r in results], ignore_index=True).to_parquet(out / "arrivals.parquet", index=False)
    if args.engine == "pednstream":
        pd.DataFrame([r[4] for r in results]).sort_values("night_id").to_csv(out / "quality.csv", index=False)
    label = "PedNStream on the 2D map, behaviour from twin/night.py" if args.engine == "pednstream" else "zone model"
    (out / "generation.json").write_text(json.dumps({
        "label": f"SIMULATED ({label}, " + ("PROVISIONAL zones)" if provisional else "zones from the 2D map)"),
        "engine": args.engine, "nights": n, "base_seed": args.seed, "demo_night": n + 1, "stress_night": n + 2,
        "zones_file": Path(args.zones).name, "zones_sha": sha(Path(args.zones)),
        "template_sha": sha(schedule.TEMPLATE), "split_seed": 0,
        "scenario": tpl["scenario"], "scenario_label": tpl["scenario_label"],
        "attendance": tpl["ranges"]["attendance"],
        "gate_lanes": {k: v["lanes"] for k, v in tpl["entrances"].items()},
    }, indent=2), encoding="utf-8")
    print(f"scenario: {tpl['scenario_label']}")
    print(f"{len(results)} nights ({args.engine}) in {elapsed:.1f}s ({elapsed / len(results):.1f}s each on {args.workers} workers) -> {out}")
    print(f"sealed settings -> {sealed}")
    print(f"zones: {args.zones}" + (" (PROVISIONAL)" if provisional else ""))


if __name__ == "__main__":
    main()
