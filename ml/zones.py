"""Zones of the NIBIRU map from contracts/zones.csv (the final map: an AI-assisted trace with
estimated dimensions, so areas are SIMULATED estimates)."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pandas as pd

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
NEEDED = ("zone_id", "name", "type", "area_m2")


def load_zones(path: Path | None = None) -> pd.DataFrame:
    """zones.csv indexed by zone_id; raises ValueError on missing columns, repeated ids or
    areas that aren't above 0."""
    z = pd.read_csv(path or CONTRACTS / "zones.csv", dtype={"zone_id": str}, encoding="utf-8")
    missing = [c for c in NEEDED if c not in z.columns]
    if missing:
        raise ValueError(f"zones.csv is missing columns: {missing}")
    if z["zone_id"].duplicated().any():
        raise ValueError(f"zones.csv repeats zone ids: {sorted(z.zone_id[z.zone_id.duplicated()])}")
    if (z["area_m2"] <= 0).any() or z["area_m2"].isna().any():
        raise ValueError("zones.csv: every area_m2 must be above 0")
    return z.set_index("zone_id")


def neighbours(zone_ids, folder: Path | None = None) -> dict[str, list[str]]:
    """Zones joined on the map: two zones are neighbours when they touch the same node (a
    walkway of one ends at a node of the other, or walkways of both meet). Reads links.csv and
    nodes.csv in `folder` (default contracts/); {} if either is missing."""
    folder = Path(folder or CONTRACTS)
    if not (folder / "links.csv").exists() or not (folder / "nodes.csv").exists():
        return {}
    links = pd.read_csv(folder / "links.csv", dtype={"zone_id": str})
    nodes = pd.read_csv(folder / "nodes.csv", dtype={"zone_id": str}).dropna(subset=["zone_id"])
    touching = defaultdict(set)
    for node, zone in zip(nodes["node_id"], nodes["zone_id"]):
        touching[node].add(zone)
    for u, v, zone in links[["from_node", "to_node", "zone_id"]].dropna().itertuples(index=False):
        touching[u].add(zone)
        touching[v].add(zone)
    out = {z: set() for z in zone_ids}
    for group in touching.values():
        known = group & out.keys()
        for a in known:
            out[a] |= known - {a}
    return {z: sorted(n) for z, n in out.items()}
