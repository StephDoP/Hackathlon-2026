"""Generate the SIMULATED nights: python -m scripts.make_nights --nights 500 --seed 0

Writes to HACK_DATA/nights/:
  night_0001.parquet ...  one night table per night (contract format, zone model)
  nights.csv              one row per night; demo night's hidden_* left blank
  lineups.csv             every set of every night
  arrivals.parquet        arrivals per night, minute and entrance
  generation.json         settings needed to regenerate everything
and the sealed demo and stress settings to HACK_DATA/sealed/ (never in git).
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

from ml.data import hack_data, night_path, split_nights
from twin import schedule, validate
from twin.zone_model import simulate


def one_night(job: tuple) -> tuple[dict, dict, pd.DataFrame, pd.DataFrame]:
    """Worker: build, simulate, validate and save one night. Returns its meta, hidden settings, line-up and arrivals."""
    night_id, seed, kind, root, template_path, zones_path = job
    tpl, zones = schedule.load_template(Path(template_path)), schedule.load_zones(Path(zones_path))
    sc = schedule.randomise_night(night_id, seed, tpl, zones, kind)
    validate.check_scenario(sc, zones, tpl)
    table = simulate(sc, zones)
    validate.check_table(table, sc, zones)
    table.to_parquet(night_path(night_id, Path(root)), index=False)
    return sc.meta, sc.hidden, sc.lineup, sc.arrivals


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nights", type=int, default=500)
    ap.add_argument("--seed", type=int, default=0, help="base seed; changes every night")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--zones", default=str(schedule.default_zones()),
                    help="zones table: twin/map_zones.csv if the map adapter has run, else the PROVISIONAL one")
    ap.add_argument("--overwrite", action="store_true", help="replace nights already in HACK_DATA/nights")
    args = ap.parse_args()

    validate.check_zones(schedule.load_zones(Path(args.zones)), schedule.load_template())
    provisional = Path(args.zones).resolve() == schedule.PROVISIONAL_ZONES
    root = hack_data()
    out, sealed = root / "nights", root / "sealed"
    out.mkdir(parents=True, exist_ok=True)
    sealed.mkdir(parents=True, exist_ok=True)
    if any(out.glob("night_*.parquet")) and not args.overwrite:
        raise SystemExit(f"{out} already has night tables; pass --overwrite to replace them")
    for old in out.glob("night_*.parquet"):
        old.unlink()

    n = args.nights
    kinds = {i: "pool" for i in range(1, n + 1)} | {n + 1: "demo", n + 2: "stress"}
    jobs = [(i, args.seed * 1_000_000 + i, k, str(root), str(schedule.TEMPLATE), args.zones) for i, k in kinds.items()]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(one_night, jobs, chunksize=8))
    elapsed = time.time() - t0

    splits = split_nights(range(1, n + 1), seed=0)
    rows = []
    for meta, hidden, _, _ in results:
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
    (out / "generation.json").write_text(json.dumps({
        "label": "SIMULATED (zone model, " + ("PROVISIONAL zones until the 2D map arrives)" if provisional else "zones from the 2D map)"),
        "nights": n, "base_seed": args.seed, "demo_night": n + 1, "stress_night": n + 2,
        "zones_file": Path(args.zones).name, "zones_sha": sha(Path(args.zones)),
        "template_sha": sha(schedule.TEMPLATE), "split_seed": 0,
    }, indent=2), encoding="utf-8")
    print(f"{len(results)} nights in {elapsed:.1f}s ({elapsed / len(results):.2f}s each on {args.workers} workers) -> {out}")
    print(f"sealed settings -> {sealed}")
    print(f"zones: {args.zones}" + (" (PROVISIONAL)" if provisional else ""))


if __name__ == "__main__":
    main()
