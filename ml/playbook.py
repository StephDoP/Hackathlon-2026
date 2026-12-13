"""What the 100 ordinary nights teach about recurring hotspots (the playbook):
python -m ml.playbook [--out app/public/data/recommendations.json]

On the hotspot level (D-019), per scored zone: on how many nights it reaches amber, when its main
hotspot (the longest that night) typically starts and ends (medians), whether it usually reaches
red, and what tends to come with it: a set ending at a stage in the 30 minutes before, a set
starting within 15 minutes, or the night's arrival peak within 30 minutes (lineups.csv and
arrivals.parquet; counted in nights, shown when at least 40% of the hotspot nights have it). The
top patterns, of different zone types where possible, are matched to contracts/kb.csv with the
plan's matcher rule (a row whose zone types include the zone's type or a neighbour's, at the same
level; the zone's own type first, then the shortest set-up), to start setup_min + 10 minutes
before the typical start. Nothing here is tested in the twin, so no effect is claimed
(tested_in_twin: false). SIMULATED: nights of the twin, not a real event.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml import data, hotspots
from ml.episodes import amber_episodes
from ml.zones import CONTRACTS, load_zones, neighbours

OUT = Path(__file__).resolve().parents[1] / "app" / "public" / "data" / "recommendations.json"
MIN_NIGHTS = 10          # a pattern needs a hotspot on at least this many nights
TOP = 5
REASON_SHARE = 0.4       # a reason is shown when at least this share of the hotspot nights has it
LEAD_MIN = 10            # a recommendation starts this long before the typical start, after its set-up
ENDS_BEFORE, STARTS_NEAR, ARRIVALS_NEAR = 30, 15, 30   # minutes


def main_episodes(level_table: pd.DataFrame) -> pd.DataFrame:
    """The longest amber episode of each zone on each night (the earliest on a tie)."""
    eps = amber_episodes(level_table, column=hotspots.LEVEL)
    eps = eps.sort_values(["night_id", "zone_id", "minutes_above", "start"], ascending=[True, True, False, True])
    return eps.drop_duplicates(["night_id", "zone_id"]).reset_index(drop=True)


def arrival_peaks(arrivals: pd.DataFrame) -> pd.Series:
    """Per night, the minute that ends the busiest 10 minutes of arrivals over all gates."""
    per_min = arrivals.groupby(["night_id", "t_min"])["arrivals"].sum()
    rolled = per_min.groupby(level=0).transform(lambda s: s.rolling(10, min_periods=1).sum())
    return rolled.groupby(level=0).idxmax().map(lambda k: k[1])


def reasons(main: pd.DataFrame, lineups: pd.DataFrame, peaks: pd.Series, names: dict) -> list[str]:
    """What comes with one zone's hotspots, in nights, most common first (at most 3)."""
    seen: dict[tuple, set] = {}
    for e in main.itertuples():
        s = int(e.start)
        sets = lineups[lineups.night_id == e.night_id]
        for r in sets.itertuples():
            if s - ENDS_BEFORE <= r.end_min <= s + 5:
                seen.setdefault(("ends", r.zone_id), set()).add(e.night_id)
            if abs(r.start_min - s) <= STARTS_NEAR:
                seen.setdefault(("starts", r.zone_id), set()).add(e.night_id)
        if e.night_id in peaks.index and abs(int(peaks[e.night_id]) - s) <= ARRIVALS_NEAR:
            seen.setdefault(("arrivals", None), set()).add(e.night_id)
    n = main.night_id.nunique()
    ranked = sorted(seen.items(), key=lambda kv: -len(kv[1]))
    keep = [kv for kv in ranked if len(kv[1]) / n >= REASON_SHARE] or ranked[:1]
    text = {"ends": lambda z: f"a set ends at {names.get(z, z)} in the {ENDS_BEFORE} min before",
            "starts": lambda z: f"a set starts at {names.get(z, z)} within {STARTS_NEAR} min",
            "arrivals": lambda z: f"arrivals peak within {ARRIVALS_NEAR} min"}
    return [f"{text[k](z)} ({len(v)} of {n} nights)" for (k, z), v in keep[:3]]


def patterns(level_table: pd.DataFrame, zones: pd.DataFrame) -> pd.DataFrame:
    """One row per scored zone with a hotspot on MIN_NIGHTS nights or more, most nights first."""
    red = params.load().density.red
    main = main_episodes(level_table)
    rows = []
    for z, g in main.groupby("zone_id"):
        if g.night_id.nunique() < MIN_NIGHTS:
            continue
        rows.append({"zone_id": str(z), "type": zones.at[z, "type"], "nights": int(g.night_id.nunique()),
                     "start": int(round(g.start.median())), "end": int(round(g.end.median())),
                     "red_share": float((g.peak >= red).mean()), "minutes_above": float(g.minutes_above.median())})
    out = pd.DataFrame(rows, columns=["zone_id", "type", "nights", "start", "end", "red_share", "minutes_above"])
    out["level"] = np.where(out.red_share >= 0.5, "red", "amber")
    return out.sort_values(["nights", "minutes_above"], ascending=False, ignore_index=True)


def load_kb(path: Path = CONTRACTS / "kb.csv") -> pd.DataFrame:
    kb = pd.read_csv(path, dtype={"cap": "Int64"}, keep_default_na=False, na_values=[""])
    kb["zone_types"] = kb["zone_types"].map(lambda s: [t.strip() for t in str(s).split(",") if t.strip()])
    return kb


def match(kb: pd.DataFrame, zone_id: str, level: str, zones: pd.DataFrame, nbrs: dict):
    """The plan's matcher rule without the timing test (the playbook plans ahead): rows at the
    level whose zone types include the zone's type or a neighbour's; own type first, then the
    shortest set-up, then the id. (row, own type?) or None."""
    own = zones.at[zone_id, "type"]
    around = {own} | {zones.at[n, "type"] for n in nbrs.get(zone_id, []) if n in zones.index}
    rows = [(r, own in r.zone_types) for r in kb.itertuples() if r.alert_level == level and set(r.zone_types) & around]
    rows.sort(key=lambda p: (not p[1], p[0].setup_min, p[0].id))
    return rows[0] if rows else None


def by_type_first(pats: pd.DataFrame) -> pd.DataFrame:
    """Patterns in the order they are tried: the most common of each zone type first, then the rest."""
    first = pats.drop_duplicates("type")
    return pd.concat([first, pats.drop(first.index)])


def recommendations(level_table, zones, lineups, arrivals, kb, nbrs, nights_total: int) -> dict:
    names = zones["name"].to_dict()
    main = main_episodes(level_table)
    peaks = arrival_peaks(arrivals)
    pats = patterns(level_table, zones)
    recs = []
    for p in by_type_first(pats).itertuples():
        if len(recs) == TOP:
            break
        m = match(kb, p.zone_id, p.level, zones, nbrs)
        if m is None:
            continue
        row, own = m
        start = max(0, p.start - int(row.setup_min) - LEAD_MIN)
        share = p.nights / nights_total
        recs.append({
            "rank": len(recs) + 1, "kb_id": row.id, "zone_id": p.zone_id, "zone_name": names[p.zone_id],
            "start_clock": data.clock(start), "end_clock": data.clock(p.end),
            "pattern": {"nights_with_hotspot": p.nights, "nights_total": nights_total,
                        "typical_start": data.clock(p.start), "typical_end": data.clock(p.end), "level": p.level,
                        "main_reasons": reasons(main[main.zone_id == p.zone_id], lineups, peaks, names)},
            "why": (f"{names[p.zone_id]} ({p.type.replace('_', ' ')}) reached {p.level} on {p.nights} of {nights_total} "
                    f"nights, typically {data.clock(p.start)} to {data.clock(p.end)}. {row.id} matches "
                    f"{'its own zone type' if own else 'a neighbouring zone type'} at {p.level}; with {int(row.setup_min)} min "
                    f"set-up it starts {int(row.setup_min) + LEAD_MIN} min before the typical start. "
                    f"Not yet tested in the twin, so no effect is claimed."),
            "confidence": "medium" if share >= 0.5 else "low",
            "tested_in_twin": False,
        })
    return {
        "label": "SIMULATED", "source": "twin_playbook",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nights_analysed": nights_total, "tested_in_twin": False,
        "summary": (f"From the hotspots of the {nights_total} ordinary SIMULATED nights of the twin (hotspot level, "
                    f"D-019): the {len(recs)} most common patterns, of different zone types where possible, each with "
                    f"the knowledge-base solution the plan's matcher picks. Not yet tested in the twin: no effect numbers."),
        "recommendations": recs,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    root = data.hack_data()
    meta, zones = data.load_meta(), load_zones()
    ids = meta.loc[~meta.split.isin(data.HELD_OUT), "night_id"].astype(int).tolist()
    level_table = hotspots.add_level(data.load_nights(ids), zones)
    lineups = pd.read_csv(root / "nights" / "lineups.csv", dtype={"zone_id": str}).query("night_id in @ids")
    arrivals = pd.read_parquet(root / "nights" / "arrivals.parquet").query("night_id in @ids")
    out = recommendations(level_table, zones, lineups, arrivals, load_kb(), neighbours(list(zones.index), CONTRACTS), len(ids))
    unknown = [r for r in out["recommendations"] if r["zone_id"] not in zones.index or r["kb_id"] not in set(load_kb().id)]
    if unknown:
        raise SystemExit(f"unknown ids: {unknown}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(ids)} ordinary nights; {len(patterns(level_table, zones))} zones with a hotspot on {MIN_NIGHTS}+ nights")
    for r in out["recommendations"]:
        p = r["pattern"]
        print(f"  {r['rank']}. {r['zone_name']}: {p['level']} on {p['nights_with_hotspot']}/{p['nights_total']} nights, "
              f"{p['typical_start']}-{p['typical_end']} -> {r['kb_id']} from {r['start_clock']}; {'; '.join(p['main_reasons'])}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
