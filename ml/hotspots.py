"""Where hotspots count and how hot a zone is (D-019): the hotspot level every label, alert and
score uses.

People stand shoulder to shoulder in front of a stage by design, so stage zones (params.txt
[hotspots] not_scored: venues and music spots) are never scored. Every other zone gets one level
per minute, in people/m2 so that the [density] green, amber and red bands apply unchanged. It is
the highest of
- walk_density: the zone's most crowded single walkway, both directions together, never below
  the zone's density (a zone without walkways: its density);
- its queue wait on the same scale: wait_amber_min minutes counts as amber and wait_red_min as
  red, linear from 0 to amber, between amber and red, and on above red.
Nights without walk_density or wait_min (the zone model) are judged on density alone. The nights
come from the twin, so every level is SIMULATED.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import params

LEVEL = "level"


def wait_level(wait_min) -> np.ndarray:
    """A queue wait in minutes on the density scale: 0 -> 0, wait_amber_min -> amber,
    wait_red_min -> red, straight lines in between and beyond."""
    p = params.load()
    d, h = p.density, p.hotspots
    w = np.asarray(wait_min, dtype=float)
    above = d.amber + (w - h.wait_amber_min) * (d.red - d.amber) / (h.wait_red_min - h.wait_amber_min)
    return np.where(w <= h.wait_amber_min, d.amber * w / h.wait_amber_min, above)


def scored_zones(zones: pd.DataFrame) -> list[str]:
    """Zone ids that can have hotspots (zones.csv indexed by zone_id)."""
    return sorted(zones.index[~zones["type"].isin(params.load().hotspots.not_scored)].astype(str))


def add_level(df: pd.DataFrame, zones: pd.DataFrame) -> pd.DataFrame:
    """df with the hotspot level column: NaN in zones that aren't scored."""
    kind = df["zone_id"].astype(str).map(zones["type"])
    if unknown := sorted(set(df.loc[kind.isna(), "zone_id"].astype(str))):
        raise ValueError(f"zones missing from zones.csv: {unknown}")
    level = np.maximum(df["density"], df["walk_density"]) if "walk_density" in df else df["density"]
    if "wait_min" in df:
        level = np.maximum(level, wait_level(df["wait_min"]))
    level = pd.Series(np.asarray(level, dtype=float), index=df.index)
    return df.assign(**{LEVEL: level.where(~kind.isin(params.load().hotspots.not_scored))})


def rule_text(df: pd.DataFrame | None = None) -> str:
    """The rule in one sentence for reports; says so when the nights lack the optional columns."""
    p = params.load()
    d, h = p.density, p.hotspots
    text = (f"Hotspot level (D-019): stage zones ({', '.join(h.not_scored)}) are not scored; every other "
            f"zone takes the highest of its busiest walkway's density, its density and its queue wait "
            f"({h.wait_amber_min:g} min counts as amber {d.amber:g}/m2, {h.wait_red_min:g} min as red {d.red:g}/m2).")
    if df is not None and (missing := [c for c in ("walk_density", "wait_min") if c not in df]):
        text += f" These nights have no {' or '.join(missing)}, so that part falls back to density."
    return text
