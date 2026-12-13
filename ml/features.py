"""Features and labels for the forecaster (PLAN, Forecaster design).

One row per night, scored zone and minute, from params.txt [forecast] history_min into the night
to the last minute whose furthest label exists. Every feature at minute t uses only minutes up to
t of the same night, plus the night's published line-up and expected attendance, which organisers
know in advance. hidden_* settings never get here. Labels: the zone's hotspot level (ml.hotspots,
D-019) h minutes later (y10, y20, y30) and amber_soon (level at amber within params.txt [alerts]
lead_min, the truth for an alert). Stage zones get no rows (they are never hotspots), but their
crowds still feed the neighbour and Arena features. The nights come from the twin, so all of it
is SIMULATED.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

import params
from ml import data
from ml.hotspots import LEVEL, add_level, scored_zones

# Zone types of the contract, in a fixed order, so a type keeps its code on any map
ZONE_TYPES = ("venue", "music_spot", "bar", "food", "shop", "toilets", "safety", "fun_sport",
              "other", "entrance", "walkway", "junction", "exit")
ARENA = "Nibiru Arena"  # the main stage: its set times matter to the whole site
NOW = ("density", "people", "queue", "inflow", "outflow")
LINEUP = ("stage_on", "min_to_set_start", "min_to_set_end", "act_impact")
LAGS = (1, 2, 5, 10, 15)
WINDOWS = (5, 15)
CATEGORICAL = ["zone_type"]


def label(h: int) -> str:
    return f"y{h}"


AMBER_SOON = "amber_soon"      # label: 1 if the zone's level is at amber at some minute in (t, t + lead_min]
AMBER_RECENT = "amber_recent"  # feature: 1 if it was at amber in the last episode_gap_min minutes, now included


def labels() -> list[str]:
    return [label(h) for h in params.load().forecast.horizons] + [AMBER_SOON]


def amber_soon(density: np.ndarray) -> np.ndarray:
    """1 where the zone reaches amber within the next lead_min minutes (params.txt [alerts]),
    0 where it doesn't, NaN where the night ends first."""
    p = params.load()
    amber = (density >= p.density.amber).astype(np.float32)
    ahead = window(amber[..., ::-1], p.alerts.lead_min, "max")[..., ::-1]  # minutes t .. t+lead-1
    return lag(ahead, -1)


def amber_recent(density: np.ndarray) -> np.ndarray:
    """1 where the zone was at amber at some minute of the last episode_gap_min minutes, now
    included: it is still in its episode, so an alert would tell the control room nothing new."""
    p = params.load().density
    return window((density >= p.amber).astype(np.float32), p.episode_gap_min, "max")


def feature_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if c not in data.KEYS and c not in labels()]


def lag(a: np.ndarray, k: int) -> np.ndarray:
    """a k minutes earlier (k > 0) or later (k < 0) in the same night and zone; NaN outside."""
    out = np.full_like(a, np.nan)
    if k > 0:
        out[..., k:] = a[..., :-k]
    else:
        out[..., :k] = a[..., -k:]
    return out


def window(a: np.ndarray, w: int, how: str) -> np.ndarray:
    """mean, max or sum over the last w minutes, now included; NaN until w minutes exist."""
    out = np.full_like(a, np.nan)
    out[..., w - 1:] = getattr(sliding_window_view(a, w, axis=-1), how)(axis=-1)
    return out


def cubes(df: pd.DataFrame, columns) -> tuple[dict, np.ndarray, np.ndarray, int]:
    """Columns as arrays [night, zone, minute], with the sorted night and zone ids."""
    nights, n = np.unique(df["night_id"].to_numpy(), return_inverse=True)
    zone_ids, z = np.unique(df["zone_id"].astype(str).to_numpy(), return_inverse=True)
    t = df["t_min"].to_numpy()
    minutes = int(t.max()) + 1
    problem = ValueError("features need every zone and minute of every night exactly once, from "
                         "minute 0; run scripts.check_data")
    if t.min() < 0 or len(df) != len(nights) * len(zone_ids) * minutes:
        raise problem
    seen = np.zeros((len(nights), len(zone_ids), minutes), dtype=np.int32)
    np.add.at(seen, (n, z, t), 1)
    if (seen != 1).any():  # a repeated row next to a missing one keeps the count right
        raise problem
    out = {}
    for c in columns:
        a = np.full((len(nights), len(zone_ids), minutes), np.nan, dtype=np.float32)
        a[n, z, t] = df[c].to_numpy(dtype=np.float32)
        out[c] = a
    return out, nights, zone_ids, minutes


def history(c: dict) -> dict:
    """The hotspot level's recent past (lags, means, peaks, slopes) and the recent inflow."""
    d, f = c[LEVEL], {}
    for k in LAGS:
        f[f"level_lag{k}"] = lag(d, k)
    for w in WINDOWS:
        f[f"level_mean{w}"] = window(d, w, "mean")
        f[f"level_max{w}"] = window(d, w, "max")
        f[f"level_slope{w}"] = (d - lag(d, w)) / w
        f[f"inflow_sum{w}"] = window(c["inflow"], w, "sum")
    return f


def neighbour_features(c: dict, inflow5: np.ndarray, zone_ids, nbrs: dict) -> dict:
    """Inflow into the neighbours over 5 min and the busiest neighbour's density now."""
    if not nbrs:
        return {}
    index = {z: i for i, z in enumerate(zone_ids)}
    total, busiest = np.full_like(inflow5, np.nan), np.full_like(inflow5, np.nan)
    for i, z in enumerate(zone_ids):
        js = [index[n] for n in nbrs.get(z, []) if n in index]
        if js:
            total[:, i] = inflow5[:, js].sum(axis=1)
            busiest[:, i] = c["density"][:, js].max(axis=1)
    return {"nbr_inflow_sum5": total, "nbr_density_max": busiest}


def context(c: dict, meta: pd.DataFrame, zones: pd.DataFrame, nights, zone_ids) -> dict:
    shape = c["density"].shape
    z = zones.reindex(zone_ids)
    entrances = z["type"].to_numpy() == "entrance"
    attendance = meta.set_index("night_id")["attendance_expected"].reindex(nights).to_numpy()
    codes = z["type"].map({t: i for i, t in enumerate(ZONE_TYPES)}).to_numpy(dtype=float)
    f = {
        "night_minute": np.broadcast_to(np.arange(shape[2], dtype=np.float32), shape),
        "site_people": np.broadcast_to(c["people"].sum(axis=1, keepdims=True), shape),
        "entered_so_far": np.broadcast_to(c["inflow"][:, entrances].sum(axis=1, keepdims=True).cumsum(axis=2), shape),
        "attendance_expected": np.broadcast_to(attendance[:, None, None], shape),
        "zone_type": np.broadcast_to(codes[None, :, None], shape),
        "area_m2": np.broadcast_to(z["area_m2"].to_numpy()[None, :, None], shape),
    }
    if ARENA in set(z["name"]):
        a = list(z["name"]).index(ARENA)
        for col in ("min_to_set_end", "act_impact"):
            f[f"arena_{col}"] = np.broadcast_to(c[col][:, a:a + 1], shape)
    return f


def build(df: pd.DataFrame, meta: pd.DataFrame, zones: pd.DataFrame, nbrs: dict | None = None) -> pd.DataFrame:
    """The feature table: keys, about 35 float32 features, one label per horizon and amber_soon,
    for the scored zones only. nbrs: zone -> neighbouring zones (ml.zones.neighbours); without it
    the neighbour features are left out. walk_density and wait_min are features when the nights
    have them."""
    fc = params.load().forecast
    df = add_level(df, zones)  # always recomputed, so the level follows params.txt and zones.csv
    now = NOW + tuple(c for c in data.OPTIONAL_COLUMNS if c in df) + (LEVEL,)
    c, nights, zone_ids, minutes = cubes(df, now + LINEUP)
    f = {k: c[k] for k in now + LINEUP}
    f |= history(c)
    f |= neighbour_features(c, window(c["inflow"], 5, "sum"), zone_ids, nbrs or {})
    f |= context(c, data.drop_hidden(meta), zones, nights, zone_ids)
    f[AMBER_RECENT] = amber_recent(c[LEVEL])
    f |= {label(h): lag(c[LEVEL], -h) for h in fc.horizons}
    f[AMBER_SOON] = amber_soon(c[LEVEL])
    ahead = max(fc.horizons + [params.load().alerts.lead_min])
    rows = slice(fc.history_min, minutes - ahead)
    if rows.start >= rows.stop:
        raise ValueError(f"nights of {minutes} minutes are too short for the history and horizons")
    keep = np.flatnonzero(np.isin(zone_ids, scored_zones(zones)))
    if not len(keep):
        raise ValueError("no zone is scored: every zone type is in params.txt [hotspots] not_scored")
    n, z, t = np.meshgrid(np.arange(len(nights)), keep, np.arange(minutes)[rows], indexing="ij")
    out = pd.DataFrame({"night_id": nights[n.ravel()], "zone_id": zone_ids[z.ravel()], "t_min": t.ravel()})
    for name, a in f.items():
        out[name] = np.ascontiguousarray(a[:, keep][..., rows], dtype=np.float32).ravel()
    return out
