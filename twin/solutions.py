"""The knowledge base's solutions in the twin (M2): contracts/kb.csv. SIMULATED.

Matcher (PLAN → Forecaster design → Matcher; the same rule as app/src/lib/matcher.js): a row is a
candidate for a hotspot when one of its zone_types is the hotspot zone's type or a neighbouring
zone's type and its alert_level is the hotspot's level; live, also setup_min <= minutes ahead - 5.
Before the event there is no warning-time limit: the action is planned to be in effect before the
hotspot's typical start.

Twin actions, as contracts/kb.csv target_rule says (the share is pull_low to pull_high %):
- pull (S01): target = the quietest venue or music_spot within 450 m walking of the hotspot, not
  the hotspot; the share of people leaving zones in and next to the hotspot change destination
  to it (night.Behaviour._go, mode switch).
- info (S02): the crowded zone is the hotspot if it is food or toilets, else its most crowded
  neighbour of those types; target = the same-type zone with the shortest queue within 600 m of
  it; the share of people heading to the crowded zone go to the target instead (mode redirect).
Both stop while the target is at 80% of its amber people and last duration_min.
gate (S04, S05) and route (S03) are not in the twin yet.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml.zones import CONTRACTS, load_zones, neighbours
from twin.night import Behaviour

KB = Path(CONTRACTS) / "kb.csv"
IN_TWIN = ("pull", "info")
WALK_LIMIT_M = {"pull": 450.0, "info": 600.0}
STOP_SHARE = 0.8


def load_kb(path: Path = KB) -> pd.DataFrame:
    """contracts/kb.csv as contracts/README.md says to read it, zone_types split into lists."""
    kb = pd.read_csv(path, dtype={"cap": "Int64"}, keep_default_na=False, na_values=[""])
    kb["zone_types"] = kb["zone_types"].map(lambda s: [t.strip() for t in str(s).split(",") if t.strip()])
    return kb.set_index("id")


class Site:
    """Zone types and neighbours from contracts/ (what the matcher and the dashboard use)."""

    def __init__(self):
        z = load_zones()
        self.type = z["type"].astype(str).to_dict()
        self.name = z["name"].astype(str).to_dict()
        self.nbrs = {k: list(v) for k, v in neighbours(list(z.index)).items()}

    def types_around(self, zone_id: str) -> set[str]:
        return {self.type[zone_id]} | {self.type[n] for n in self.nbrs.get(zone_id, []) if n in self.type}


def candidates(kb: pd.DataFrame, site: Site, zone_id: str, level: str, minutes_ahead: float | None = None) -> pd.DataFrame:
    """Rows of the knowledge base that fit a hotspot (the plan's matcher rule)."""
    around = site.types_around(zone_id)
    ok = (kb["alert_level"] == level) & kb["zone_types"].map(lambda ts: bool(set(ts) & around))
    if minutes_ahead is not None:
        ok &= kb["setup_min"] <= minutes_ahead - 5
    return kb[ok]


def _venue_k(beh: Behaviour, z: int) -> int:
    return list(beh.L.venue_z).index(z)


def target(row: pd.Series, beh: Behaviour, site: Site, hotspot: str) -> tuple[int, int | None] | None:
    """(target zone index, crowded zone index for info) for a row in the twin, or None when no
    zone fits its target_rule."""
    L = beh.L
    hz = L.zid.index(hotspot)
    venues = [int(z) for z in L.venue_z]
    limit = WALK_LIMIT_M[row["twin_action"]]
    if row["twin_action"] == "pull":
        ok = [z for z in venues if z != hz and site.type[L.zid[z]] in row["zone_types"] and L.dist[hz, z] <= limit]
        return (min(ok, key=lambda z: beh.crowd[z]), None) if ok else None
    # info: the crowded zone of the row's types, then the same-type zone with the shortest queue
    types = set(row["zone_types"])
    if site.type[hotspot] in types and hz in venues:
        crowded = hz
    else:
        near = [L.zid.index(n) for n in site.nbrs.get(hotspot, []) if site.type.get(n) in types and L.zid.index(n) in venues]
        if not near:
            return None
        crowded = max(near, key=lambda z: beh.crowd[z])
    same = [z for z in venues if z != crowded and site.type[L.zid[z]] == site.type[L.zid[crowded]] and L.dist[crowded, z] <= limit]
    if not same:
        return None
    wait = dict(zip(venues, beh.wait))
    return min(same, key=lambda z: wait[z]), crowded


def audience(beh: Behaviour, site: Site, hotspot: str) -> set[int]:
    """Nodes where people leave zones in and next to the hotspot (gates and venues)."""
    L = beh.L
    zones = {hotspot} | set(site.nbrs.get(hotspot, []))
    nodes = [(v, z) for v, z in zip(L.venues, L.venue_z)] + [(g, z) for g, z in zip(L.gates, L.gate_z)]
    return {n for n, z in nodes if L.zid[z] in zones}


def change(row: pd.Series, share: float, start: int, beh: Behaviour, site: Site, hotspot: str):
    """A change for rollout.replay: the row in effect from minute `start` for duration_min, with
    `share` (0 to 1) of the people concerned responding; None if the row has no target here.
    Returns (apply, target zone id)."""
    if row["twin_action"] not in IN_TWIN:
        return None
    t = target(row, beh, site, hotspot)
    if t is None:
        return None
    tz, crowded = t
    amber = params.load().density.amber
    spec = {"kind": "go", "start": start, "end": start + int(row["duration_min"]), "claimed": 0.0,
            "cap": float(row["cap"]) if pd.notna(row["cap"]) else np.inf, "venue_k": _venue_k(beh, tz), "reach": share,
            "stop_density": STOP_SHARE * amber}
    if row["twin_action"] == "pull":
        spec |= {"mode": "switch", "heard_at": audience(beh, site, hotspot)}
    else:
        spec |= {"mode": "redirect", "from_k": _venue_k(beh, crowded), "heard_at": None}

    def apply(net, b: Behaviour) -> None:
        b.deals.append(dict(spec))
    return apply, beh.L.zid[tz]
