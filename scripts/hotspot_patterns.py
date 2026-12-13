"""Recurring hotspots over the ordinary nights (M2), SIMULATED: python -m scripts.hotspot_patterns

The pre-event input for the recommendations: where and when hotspots (D-019 level, ml/hotspots.py)
come back night after night. Episodes (ml/episodes.py) of one zone are grouped into a pattern
when their start times, pooled over the nights, lie within GAP_MIN of each other. Each pattern
gets the nights it occurs in, its typical window (median start and end), its peak level, what
drives the level at the peak (the busiest walkway, the zone's density or the queue wait), and
the set change that most often precedes it (a set ending at a stage 0 to 30 min before, from the
public line-up). Writes HACK_DATA/recs/patterns.csv and patterns.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml.data import hack_data
from ml.episodes import amber_episodes
from ml.hotspots import LEVEL, add_level, wait_level
from ml.zones import load_zones
from twin.schedule import clock

GAP_MIN = 45           # episodes of a zone whose starts are this close (pooled over nights) form one pattern
SOURCE_BEFORE = 30     # a set ending this many minutes before an episode starts (or 5 after) may feed it
RECURRING = 5          # nights a pattern needs to count as recurring (planned for before the event)


def load_nights(folder: Path, zones: pd.DataFrame, ids: list[int]) -> pd.DataFrame:
    cols = ["night_id", "t_min", "zone_id", "people", "density", "queue", "walk_density", "wait_min"]
    df = pd.concat(pd.read_parquet(folder / f"night_{n:04d}.parquet", columns=cols) for n in ids)
    return add_level(df, zones)


def driver(row: pd.Series) -> str:
    """What sets the hotspot level at the peak minute."""
    parts = {"busiest walkway": row.walk_density, "crowd in the zone": row.density, "queue wait": float(wait_level(row.wait_min))}
    return max(parts, key=parts.get)


def patterns(df: pd.DataFrame, lineups: pd.DataFrame, zones: pd.DataFrame, n_nights: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    red = params.load().density.red
    eps = amber_episodes(df, column=LEVEL)
    peak_rows = df.set_index(["night_id", "zone_id", "t_min"])
    rows = []
    for _, e in eps.iterrows():
        at_peak = df[(df.night_id == e.night_id) & (df.zone_id == e.zone_id) & df.t_min.between(e.start, e.end)]
        p = at_peak.loc[at_peak[LEVEL].idxmax()]
        lu = lineups[(lineups.night_id == e.night_id) & (e.start - lineups.end_min).between(-5, SOURCE_BEFORE)]
        src = lu.loc[lu.impact.idxmax()] if len(lu) else None
        rows.append({**e.to_dict(), "driver": driver(p), "peak_min": int(p.t_min),
                     "source_zone": "" if src is None else src.zone_id,
                     "source_lag_min": np.nan if src is None else int(e.start - src.end_min)})
    eps = pd.DataFrame(rows).sort_values(["zone_id", "start"])
    # group each zone's episodes by start time, pooled over nights
    eps["pattern"] = ""
    for z, g in eps.groupby("zone_id"):
        starts = g.start.sort_values()
        cut = (starts.diff() > GAP_MIN).cumsum()
        for k, idx in enumerate(cut.groupby(cut).groups.values()):
            eps.loc[idx, "pattern"] = f"{z}-{k + 1}"
    name, ztype = zones["name"], zones["type"]
    out = []
    for pid, g in eps.groupby("pattern"):
        z = g.zone_id.iloc[0]
        src = g.source_zone[g.source_zone != ""]
        top = src.value_counts().index[0] if len(src) else ""
        out.append({
            "pattern": pid, "zone_id": z, "zone_name": name[z], "zone_type": ztype[z],
            "nights": int(g.night_id.nunique()), "nights_total": n_nights, "episodes": len(g),
            "typical_start": clock(int(g.start.median())), "typical_end": clock(int(g.end.median())),
            "start_min_median": int(g.start.median()), "start_min_p10": int(g.start.quantile(0.1)), "start_min_p90": int(g.start.quantile(0.9)),
            "minutes_median": float(g.minutes_above.median()), "peak_median": round(float(g.peak.median()), 2),
            "red_share": round(float((g.peak >= red).mean()), 2), "level": "red" if (g.peak >= red).mean() >= 0.5 else "amber",
            "driver": g.driver.value_counts().index[0],
            "source_zone": top, "source_name": name[top] if top else "",
            "source_share": round(float((g.source_zone == top).mean()), 2) if top else 0.0,
            "source_lag_median": float(g.loc[g.source_zone == top, "source_lag_min"].median()) if top else np.nan,
            "recurring": bool(g.night_id.nunique() >= RECURRING),
        })
    return pd.DataFrame(out).sort_values(["nights", "episodes"], ascending=False, ignore_index=True), eps


def reasons(p: pd.Series) -> list[str]:
    """Plain-language reasons for a pattern (the dashboard's pattern.main_reasons)."""
    out = []
    if p.source_zone and p.source_share >= 0.3:
        out.append(f"{p.source_name} set ends about {p.source_lag_median:.0f} min before ({p.source_share:.0%} of these nights)")
    out.append({"busiest walkway": "one walkway in the zone fills up", "crowd in the zone": "the zone itself fills up",
                "queue wait": "the queue wait passes 10 min"}[p.driver])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nights", default=None, help="dataset folder (default HACK_DATA/nights)")
    ap.add_argument("--out", default=None, help="output folder (default HACK_DATA/recs)")
    args = ap.parse_args()
    folder = Path(args.nights or hack_data() / "nights")
    meta = pd.read_csv(folder / "nights.csv")
    ids = meta.loc[~meta.split.isin(["demo", "stress"]), "night_id"].astype(int).tolist()
    zones = load_zones()
    df = load_nights(folder, zones, ids)
    lineups = pd.read_csv(folder / "lineups.csv")
    pat, eps = patterns(df, lineups, zones, len(ids))
    pat["main_reasons"] = pat.apply(reasons, axis=1)
    out = Path(args.out or hack_data() / "recs")
    out.mkdir(parents=True, exist_ok=True)
    pat.to_csv(out / "patterns.csv", index=False)
    eps.to_csv(out / "pattern_episodes.csv", index=False)
    (out / "patterns.json").write_text(json.dumps({
        "label": "SIMULATED: hotspot patterns over the twin's ordinary nights (D-019 hotspot level)",
        "nights": len(ids), "episodes": int(len(eps)), "gap_min": GAP_MIN, "recurring_min_nights": RECURRING,
        "patterns": json.loads(pat.to_json(orient="records")),
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    show = pat[["pattern", "zone_name", "zone_type", "nights", "episodes", "typical_start", "typical_end", "peak_median",
                "level", "driver", "source_name", "source_share", "source_lag_median"]]
    print(f"{len(eps)} episodes in {len(ids)} nights -> {len(pat)} patterns, {int(pat.recurring.sum())} recurring (>= {RECURRING} nights)")
    print(show.head(20).to_string(index=False))


if __name__ == "__main__":
    main()
