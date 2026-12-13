"""The deal dataset (M2), SIMULATED: python -m scripts.make_deal_rollouts --workers 6

For every amber episode (hotspot) in nights 1..N of HACK_DATA/nights, the night is rebuilt, saved
`--lead` minutes before the hotspot starts (the alert), and the next `--minutes` minutes are
replayed without a deal and with each deal of twin/deals.csv at each appeal level (low, mid,
high). All replays of one hotspot share one random seed (common random numbers); one more replay
without a deal on another seed gives the chance variation (noise_pm). The appeal values are
assumptions (twin/deals.csv), so every number here is a simulated effect, not a measured one.

Writes HACK_DATA/deals/rollouts.parquet (one row per hotspot, deal and level) and
HACK_DATA/deals/generation.json.
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ml.data import hack_data
from ml.episodes import amber_episodes
from twin import deals, rollout

SEED, NOISE_SEED = 1, 2
SOURCE_WINDOW = (-10, 15)     # a set ending this many minutes around the alert feeds the wave (median lag 11 min)


def situation(df: pd.DataFrame, lu: pd.DataFrame, e: pd.Series, m0: int) -> dict:
    """What is known at the alert: the hotspot zone a minute before it, and the set that just
    ended or is about to end elsewhere (the source of the wave), from the public line-up."""
    z = df[df.zone_id == e.zone_id].set_index("t_min")
    now, before = z.loc[m0 - 1], z.loc[max(m0 - 11, 0)]
    near = lu[(lu.zone_id != e.zone_id) & (lu.end_min - m0).between(*SOURCE_WINDOW)]
    src = near.loc[near.impact.idxmax()] if len(near) else None
    return {
        "density_now": float(now.density), "people_now": float(now.people),
        "density_trend_10": float(now.density - before.density),
        "stage_on": now.get("stage_on", np.nan), "min_to_set_start": now.get("min_to_set_start", np.nan),
        "min_to_set_end": now.get("min_to_set_end", np.nan), "act_impact": now.get("act_impact", np.nan),
        "source_zone": "" if src is None else src.zone_id,
        "source_impact": np.nan if src is None else float(src.impact),
        "min_to_source_end": np.nan if src is None else int(src.end_min - m0),
    }


def one_night(job: tuple) -> list[dict]:
    nid, folder, lead, minutes = job
    folder = Path(folder)
    df = pd.read_parquet(folder / f"night_{nid:04d}.parquet")
    lu = pd.read_csv(folder / "lineups.csv")
    lu = lu[lu.night_id == nid]
    eps = amber_episodes(df)
    eps = eps[eps.start - lead >= 11]
    if eps.empty:
        return []
    sc, zones, tpl = rollout.night_scenario(nid, folder)
    snaps = rollout.snapshots(sc, zones, tpl, (eps.start - lead).tolist())
    cat = deals.load_deals()
    rows = []
    for _, e in eps.iterrows():
        m0 = int(e.start) - lead
        snap = snaps[m0]
        L = snap.beh.L
        hz = L.zid.index(e.zone_id)
        sit = situation(df, lu, e, m0)
        src = L.zid.index(sit["source_zone"]) if sit["source_zone"] else None
        base = rollout.replay(snap, minutes, seed=SEED)
        noise = rollout.compare(base, rollout.replay(snap, minutes, seed=NOISE_SEED), m0, minutes, hz)["over_pm_cut"]
        heard = deals.audience(snap.beh, hz)
        head = {"night_id": nid, "zone_id": e.zone_id, "zone_type": L.types[hz], "alert_min": m0,
                "episode_start": int(e.start), "episode_peak": float(e.peak), "episode_minutes": int(e.minutes_above),
                **sit, "noise_pm": abs(noise)}
        for did, d in cat.iterrows():
            z = deals.spot(d, snap.beh, m0, hz, src)
            if z is None or not deals.possible(d, m0):
                continue
            start = max(m0, int(sit["min_to_source_end"]) + m0) if d["kind"] == "stay" else m0
            for level in deals.LEVELS:
                w = rollout.replay(snap, minutes, deals.change(d, level, start, z, heard), seed=SEED)
                rows.append({**head, "deal_id": did, "kind": d["kind"], "cap": float(d["cap"]),
                             "duration_min": int(d["duration_min"]), "level": level,
                             "appeal_min": float(d[f"appeal_{level}_min"]), "deal_start_min": start,
                             "spot_zone": L.zid[z], "spot_type": L.types[z], "spot_density_now": float(snap.beh.crowd[z]),
                             "spot_walk_m": float(L.dist[hz, z]), "claimed": float(w.deals[0]["claimed"]),
                             **rollout.compare(base, w, m0, minutes, hz)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nights", default=None, help="dataset folder (default HACK_DATA/nights)")
    ap.add_argument("--only", type=int, nargs="*", help="only these night ids (a quick check)")
    ap.add_argument("--lead", type=int, default=15, help="minutes between the alert and the hotspot")
    ap.add_argument("--minutes", type=int, default=40, help="minutes replayed from the alert")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default=None, help="output folder (default HACK_DATA/deals)")
    args = ap.parse_args()
    folder = Path(args.nights or hack_data() / "nights").expanduser().resolve()
    gen = json.loads((folder / "generation.json").read_text(encoding="utf-8"))
    ids = args.only or list(range(1, gen["nights"] + 1))
    out = Path(args.out or hack_data() / "deals").expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    jobs = [(i, str(folder), args.lead, args.minutes) for i in ids]
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        rows = [r for night in ex.map(one_night, jobs, chunksize=1) for r in night]
    table = pd.DataFrame(rows)
    splits = pd.read_csv(folder / "nights.csv").set_index("night_id")["split"]
    table.insert(1, "split", table.night_id.map(splits))
    name = "rollouts.parquet" if not args.only else "rollouts_check.parquet"
    table.to_parquet(out / name, index=False)
    (out / "generation.json").write_text(json.dumps({
        "label": "SIMULATED: deal effects in the twin; appeal values are assumptions (twin/deals.csv)",
        "nights_folder": str(folder), "nights": ids if args.only else len(ids), "lead_min": args.lead,
        "replay_min": args.minutes, "seed": SEED, "noise_seed": NOISE_SEED, "levels": list(deals.LEVELS),
        "rows": len(table), "hotspots": int(table.groupby(["night_id", "alert_min", "zone_id"]).ngroups) if len(table) else 0,
        "seconds": round(time.time() - t0),
    }, indent=2), encoding="utf-8")
    print(f"{len(table)} rows, {len(ids)} nights in {time.time() - t0:.0f} s -> {out / name}")


if __name__ == "__main__":
    main()
