"""Deals for attendees, tested in a roll-out (M2). SIMULATED; the appeal values are assumptions.

The catalogue is twin/deals.csv (proposed by M2, values for the team to confirm). A deal's appeal
is the extra walking, in minutes, that people who hear of it would accept for it; it is tested at
three levels (low, mid, high) because nobody has measured it yet. In the twin:
- "go": people choosing where to go next at a stage (they see its screens) or at the hotspot
  value the deal's spot `appeal` minutes of walking more (night.Behaviour._go), until `cap`
  people have reached the spot or `duration_min` has passed.
- "stay": people at the stage whose set just ended value staying `appeal` minutes of walking
  more for `duration_min` (night.Behaviour._stay), so the crowd leaves in a trickle.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from twin.night import Behaviour
from twin.schedule import to_min

CATALOGUE = Path(__file__).with_name("deals.csv")
LEVELS = ("low", "mid", "high")
NEXT_STAGE_MIN = 60          # front-pit pass: a set starting within this many minutes


def load_deals(path: Path = CATALOGUE) -> pd.DataFrame:
    deals = pd.read_csv(path, encoding="utf-8", keep_default_na=False)
    deals["cap"] = pd.to_numeric(deals["cap"]).fillna(np.inf)
    return deals.set_index("deal_id")


def possible(deal: pd.Series, m: int) -> bool:
    """Whether the deal can run at minute m (some only after a clock time)."""
    return not deal["from_clock"] or m >= to_min(deal["from_clock"])


def spot(deal: pd.Series, beh: Behaviour, m: int, hotspot_z: int, source_z: int | None) -> int | None:
    """Zone index where the deal runs, or None if there is no suitable spot.
    quiet: the least crowded zone of the allowed types a minute ago; next_stage: the stage with
    the biggest act starting within NEXT_STAGE_MIN; source: the stage whose set just ended."""
    L = beh.L
    if deal["spot"] == "source":      # only a venue holds a crowd that can stay (not a stage on a walkway)
        return source_z if source_z in set(L.venue_z.tolist()) - {hotspot_z} else None
    types = set(deal["spot_types"].split("|"))
    allowed = [int(z) for z in L.venue_z if L.types[z] in types and z not in (hotspot_z, source_z)]
    if deal["spot"] == "next_stage":
        to_start, impact = beh.la["min_to_set_start"][:, m], beh.la["act_impact"][:, m]
        soon = [z for z in allowed if 0 < to_start[z] <= NEXT_STAGE_MIN]
        return max(soon, key=lambda z: impact[z]) if soon else None
    return min(allowed, key=lambda z: beh.crowd[z]) if allowed else None


def audience(beh: Behaviour, hotspot_z: int) -> set[int]:
    """Nodes where people choosing hear of a "go" deal: every stage (its screens) and the hotspot."""
    L = beh.L
    stage = ~np.isnan(beh.la["stage_on"][:, 0])
    return {v for v, z in zip(L.venues, L.venue_z) if stage[z] or z == hotspot_z}


def change(deal: pd.Series, level: str, m0: int, spot_z: int, heard_at: set[int], reach: float = 1.0):
    """A change for rollout.replay: the deal starts at minute m0 at zone spot_z."""
    appeal = float(deal[f"appeal_{level}_min"])

    def apply(net, beh: Behaviour) -> None:
        beh.deals.append({"kind": deal["kind"], "start": m0, "end": m0 + int(deal["duration_min"]),
                          "cap": float(deal["cap"]), "claimed": 0.0, "venue_k": list(beh.L.venue_z).index(spot_z),
                          "heard_at": heard_at, "reach": reach, "bonus_min": appeal})
    return apply
