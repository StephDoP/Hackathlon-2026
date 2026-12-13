"""Pre-event playbook (M2), SIMULATED: python -m scripts.build_playbook

Before the night, for every recurring hotspot pattern (scripts/hotspot_patterns.py: where and when
hotspots come back over the 100 simulated nights, and the set ending that feeds them), the plan is:
- the organiser measure: the knowledge-base row the plan's matcher picks (twin/solutions.py), in
  place before the hotspot's typical start;
- rewards that cost the festival nothing (twin/rewards.csv: free, sponsor- or partner-paid,
  revenue-positive or future revenue), a "stay" one at the stage whose set ends and a "go" one at
  a quiet spot off the jammed route;
- a free hint for the attendees (an alternative walkway, the other gate, the shorter queue).
Quiet spots and alternatives are the least crowded zones at that time over the 100 nights. The plans
are rule-based and not yet tested in the twin ("tested_in_twin": false).

Writes app/public/data/recommendations.json (the dashboard's format, plus the fields rewards, hint,
timeline, cost) and a copy in HACK_DATA/recs/. Don't run `npm run make-sample` afterwards: it
overwrites that file.
"""
from __future__ import annotations

import argparse
import json
import re
from itertools import cycle
from pathlib import Path

import numpy as np
import pandas as pd

from ml.data import hack_data
from ml.hotspots import LEVEL, add_level
from ml.zones import load_zones
from twin import schedule, solutions
from twin.schedule import clock
from twin.zone_model import WALK_M_PER_MIN, walking_m

ROOT = Path(__file__).resolve().parents[1]
REWARDS = ROOT / "twin" / "rewards.csv"
OUT = ROOT / "app" / "public" / "data" / "recommendations.json"
QUIET_SPOTS = ["Z13", "Z14", "Z08", "Z07", "Z06"]        # places a "go" reward can run (fun, food, music, venue)
PREFERRED = {"exit_wave": ["S03", "S01", "S02"], "arrival": ["S04", "S03"], "queue": ["S02", "S03"], "exit_night": ["S04", "S03"]}
GO_ORDER = ["W03", "W04", "W05", "W06", "W07"]           # rotated over the exit-wave plans
LABEL = "SIMULATED · AI recommendation: staff decide"


def category(p: pd.Series) -> str:
    if p.start_min_median >= schedule.to_min("02:30"):
        return "exit_night"
    if p.zone_type == "entrance":
        return "arrival"
    if p.driver == "queue wait":
        return "queue"
    return "exit_wave" if p.source_zone and p.source_share >= 0.3 else "queue" if p.zone_type in ("food", "toilets") else "exit_wave"


class Crowd:
    """Mean hotspot level (density for stages) per zone and minute over the 100 nights."""

    def __init__(self, folder: Path, zones: pd.DataFrame):
        meta = pd.read_csv(folder / "nights.csv")
        ids = meta.loc[~meta.split.isin(["demo", "stress"]), "night_id"].astype(int)
        cols = ["night_id", "t_min", "zone_id", "density", "walk_density", "wait_min"]
        df = add_level(pd.concat(pd.read_parquet(folder / f"night_{n:04d}.parquet", columns=cols) for n in ids), zones)
        df[LEVEL] = df[LEVEL].fillna(df["density"])
        self.mean = df.pivot_table(index="zone_id", columns="t_min", values=LEVEL, aggfunc="mean")

    def at(self, zone_id: str, m: int) -> float:
        return float(self.mean.loc[zone_id, int(np.clip(m, 0, self.mean.columns.max()))])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--recs", default=None, help="folder with patterns.csv (default HACK_DATA/recs)")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    recs = Path(args.recs or hack_data() / "recs")
    pat = pd.read_csv(recs / "patterns.csv", keep_default_na=False, na_values=[""])
    pat = pat[pat.recurring].copy()
    pat["source_zone"] = pat["source_zone"].fillna("")
    zones, site, kb = load_zones(), solutions.Site(), solutions.load_kb()
    rewards = pd.read_csv(REWARDS, keep_default_na=False).set_index("id")
    crowd = Crowd(hack_data() / "nights", zones)
    tz = schedule.load_zones()
    dist = pd.DataFrame(walking_m(tz), index=tz.zone_id, columns=tz.zone_id)
    walk_min = lambda a, b: max(1, round(dist.loc[a, b] / WALK_M_PER_MIN))

    pat["category"] = pat.apply(category, axis=1)
    pat["priority"] = pat.nights * np.where(pat.level == "red", 2, 1)
    pat = pat.sort_values(["priority", "nights"], ascending=False)
    hot_windows = [(r.zone_id, r.start_min_p10, r.start_min_p90 + r.minutes_median) for r in pat.itertuples()]
    go_rewards = cycle(GO_ORDER)
    plans = {"A": [], "B": []}
    for n, p in enumerate(pat.itertuples(), 1):
        z, cat, s0, s1 = p.zone_id, p.category, int(p.start_min_median), int(p.start_min_median + max(p.minutes_median, 5))
        near = set(site.nbrs.get(z, [])) | {z}
        hot_then = {hz for hz, a, b in hot_windows if a <= s1 and b >= s0 - 15}

        def quietest(cands, m, skip=()):
            ok = [c for c in cands if c not in near | hot_then | set(skip) and c in crowd.mean.index]
            return min(ok, key=lambda c: crowd.at(c, m)) if ok else None

        cand = solutions.candidates(kb, site, z, "amber")
        ranked = [k for k in PREFERRED[cat] if k in cand.index] + [k for k in cand.index if k not in PREFERRED[cat]]
        if not ranked:
            continue
        red_rows = list(solutions.candidates(kb, site, z, "red").index) if p.level == "red" else []
        kb_ids = {"A": ranked[0], "B": ranked[1] if len(ranked) > 1 else red_rows[0] if red_rows else ranked[0]}
        set_end = (s0 - int(p.source_lag_median) if cat in ("exit_wave", "queue") and p.source_zone
                   and not np.isnan(p.source_lag_median) else None)      # gates jam from arrivals, not set ends
        for variant, kb_id in kb_ids.items():
            timeline, chosen = [], []
            if cat == "exit_wave":
                m_start, m_end = s0 - 15, s1 + 10
                t_go = (set_end if set_end is not None else s0 - 20) + 2
                stay = ("W01" if p.level == "red" else "W02") if variant == "A" else ("W02" if p.level == "red" else "W01")
                picks = [(stay, set_end)] if set_end is not None and site.type.get(p.source_zone) in ("venue", "music_spot") else []
                picks.append((next(go_rewards), t_go))
                hint_at = (set_end if set_end is not None else s0 - 20) + 3
                alts = [a for a in site.nbrs.get(z, []) if site.type.get(a) == "walkway"]
                alt = quietest(alts, s0)
                hint = (f"{site.name[z]} will be busy {clock(s0)} to {clock(s1)}: take {site.name[alt]} instead."
                        if alt else f"{site.name[z]} will be busy {clock(s0)} to {clock(s1)}: wait a few minutes before you set off.")
            elif cat in ("arrival", "exit_night"):
                other = next(g for g in ("Z01", "Z02") if g != z) if site.type[z] == "entrance" else quietest(["Z01", "Z02"], s0)
                m_start, m_end = s0 - 30, s1 + 10
                ws = {("arrival", "A"): ("W08", "W09"), ("arrival", "B"): ("W15", "W16"),
                      ("exit_night", "A"): ("W13", "W14"), ("exit_night", "B"): ("W19", "W20")}[(cat, variant)]
                picks = [(w, s0 - 30) for w in ws]
                hint_at, alt = s0 - 30, other
                hint = (f"Long queue expected at {site.name[z]} from {clock(s0)}: {site.name[other]} is quicker."
                        if cat == "arrival" else f"{site.name[z]} will be packed from {clock(s0)}: leave via {site.name[other]}, it's quicker.")
            else:   # queue
                same = [c for c in zones.index if zones.loc[c, "type"] == (site.type[z] if site.type[z] in ("food", "toilets") else "food") and c != z]
                alt = quietest(same, s0) or (same[0] if same else None)
                m_start, m_end = s0 - 10, s1 + 10
                toilets = site.type.get(alt) == "toilets"
                picks = [(("W11" if toilets else "W10") if variant == "A" else ("W17" if toilets else "W18"), s0 - 10)]
                hint_at = s0 - 10
                hint = f"Queue expected at {site.name[z]} from {clock(s0)}: no queue at {site.name[alt]}." if alt else f"Queue expected at {site.name[z]} from {clock(s0)}."
            if kb_id == "S05":                       # the red escalation: hold entry if it still gets there
                m_start, m_end = s0 - 5, s0 + 20
            row = kb.loc[kb_id]
            timeline.append({"clock": clock(m_start), "who": row["who_acts"], "action": f"{kb_id}: {row['solution']}", "cost_type": "operations"})
            for wid, t in picks:
                w = rewards.loc[wid]
                spot = (p.source_zone if w.spot == "source" else
                        quietest(QUIET_SPOTS, t, skip=[p.source_zone]) if w.spot == "quiet" else
                        alt if w.spot in ("other_gate", "other_same_type") else None)
                if not spot:
                    continue
                frm = p.source_zone if (w.spot == "quiet" and p.source_zone) else z
                fill = {"n": n if variant == "A" else n + len(pat), "spot": site.name[spot], "source": site.name.get(p.source_zone, "the stage"),
                        "start": clock(t), "end": clock(t + int(w.duration_min)), "early": clock(s0 - 45),
                        "walk": f"{walk_min(frm, spot)} min walk." if spot != frm else ""}
                chosen.append({"id": wid, "reward": w.reward, "role": w.role, "cost_type": w.cost_type, "cost_note": w.cost_note,
                               "spot_zone_id": spot, "spot": site.name[spot], "start_clock": clock(t),
                               "end_clock": clock(t + int(w.duration_min)), "cap": int(w.cap) if str(w.cap).strip() else None,
                               "who_acts": w.who_acts, "organiser": w.organiser_text.format(**fill).strip(),
                               "attendee": w.attendee_text.format(**fill).strip()})
                timeline.append({"clock": clock(t), "who": w.who_acts, "action": chosen[-1]["organiser"], "cost_type": w.cost_type})
            timeline.append({"clock": clock(hint_at), "who": "app team and LED screens", "action": f"Hint: {hint}", "cost_type": "free"})
            timeline.sort(key=lambda e: schedule.to_min(e["clock"]))
            reasons = json.loads(p.main_reasons.replace("'", '"')) if isinstance(p.main_reasons, str) and p.main_reasons.startswith("[") else []
            costs = sorted({r["cost_type"] for r in chosen})
            plans[variant].append({
                "rank": 0, "kb_id": kb_id, "zone_id": z, "zone_name": site.name[z],
                "start_clock": clock(m_start), "end_clock": clock(m_end),
                **({"action_zone_id": z, "action_zone_name": site.name[z]} if kb_id in ("S03", "S04", "S05") else {}),
                "pattern": {"nights_with_hotspot": int(p.nights), "nights_total": int(p.nights_total), "typical_start": p.typical_start,
                            "typical_end": p.typical_end, "level": p.level, "main_reasons": reasons},
                "why": (("" if variant == "A" else "Alternative plan. ")
                        + f"In {p.nights} of {p.nights_total} nights {site.name[z]} passed {p.level} {p.typical_start}–{p.typical_end}"
                        + (f", about {p.source_lag_median:.0f} min after the {site.name[p.source_zone]} set ends" if set_end is not None else "")
                        + f". Plan {variant}: {kb_id} from {clock(m_start)}, " + " and ".join(lower_first(r["reward"]) for r in chosen) + ", and a free hint."),
                "confidence": "high" if p.nights >= 30 else "medium" if p.nights >= 10 else "low",
                "plan": variant, "pattern_id": p.pattern, "category": cat,
                "trigger": ({"zone_id": p.source_zone, "name": site.name[p.source_zone], "event": "set ends", "clock": clock(set_end)}
                            if set_end is not None else None),
                "rewards": chosen,
                "hint": {"text": hint, "alt_zone_id": alt, "push_clock": clock(hint_at), "cost_type": "free"},
                "timeline": timeline,
                "cost": {"types": costs, "summary": "No cost to the festival: " + ", ".join(costs) + (" (+ revenue)" if "revenue" in costs else "")},
                "tested_in_twin": False,
            })
    items = plans["A"] + plans["B"]                  # the main plans first, then the alternatives
    for k, r in enumerate(items, 1):
        r["rank"] = k
    rank_a = {r["pattern_id"]: r["rank"] for r in plans["A"]}
    for r in plans["B"]:
        r["alternative_to_rank"] = rank_a[r["pattern_id"]]
    out = {"label": LABEL, "source": "twin_playbook", "generated_at": pd.Timestamp.now(tz="Europe/Bucharest").isoformat(timespec="seconds"),
           "nights_analysed": int(pat.nights_total.iloc[0]),
           "summary": (f"Pre-event nudge plans, a main plan (A) and an alternative (B), for the {len(plans['A'])} hotspots that came back in 5 or more of "
                       f"{int(pat.nights_total.iloc[0])} simulated nights: an organiser measure from the knowledge base, rewards "
                       "that cost the festival nothing (free, sponsor-paid or revenue), and a free hint. SIMULATED; "
                       "patterns from the twin, plans rule-based and not yet tested in the twin."),
           "recommendations": items}
    check(out, kb, zones)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    for path in (Path(args.out), recs / "recommendations.json"):
        path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(items)} recommendations -> {args.out} (copy in {recs})")
    for r in items:
        print(f"{r['rank']:2d}. {r['plan']} {r['zone_name']:<22} {r['pattern']['typical_start']} {r['pattern']['level']:<5} "
              f"{r['pattern']['nights_with_hotspot']:>2}/100  {r['kb_id']}  " + " + ".join(f"{w['id']} {w['cost_type']}" for w in r["rewards"]))


def lower_first(text: str) -> str:
    """'Crowd photo ...' -> 'crowd photo ...', but 'NIBIRU quest ...' stays."""
    word = text.split(" ", 1)[0]
    return text if word.isupper() else text[0].lower() + text[1:]


def check(out: dict, kb: pd.DataFrame, zones: pd.DataFrame) -> None:
    """The dashboard's validation (app/src/lib/recommendations.js): kb_id and zone_id exist, clocks
    are HH:MM; plus: every reward costs the festival nothing."""
    hhmm = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
    for r in out["recommendations"]:
        assert r["kb_id"] in kb.index and r["zone_id"] in zones.index, r
        clocks = [r["start_clock"], r["end_clock"], r["pattern"]["typical_start"], r["pattern"]["typical_end"]]
        clocks += [e["clock"] for e in r["timeline"]] + [w["start_clock"] for w in r["rewards"]]
        assert all(hhmm.match(c) for c in clocks), clocks
        assert all(w["cost_type"] in ("free", "sponsor", "partner", "revenue", "future") for w in r["rewards"]), r["rewards"]
        assert r.get("action_zone_id") is None or r["action_zone_id"] in zones.index


if __name__ == "__main__":
    main()
