"""Load night tables and nights.csv, and split nights into train, val and test.

Formats follow the Contracts section of PLAN (WIP): one Parquet file per night in
HACK_DATA/nights/, one row per minute and zone, plus HACK_DATA/nights/nights.csv with
one row per night. Every night comes from the twin, so all of it is SIMULATED.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

import params

NIGHT_COLUMNS = [
    "night_id", "t_min", "clock", "zone_id", "people", "density", "inflow", "outflow",
    "queue", "stage_on", "min_to_set_start", "min_to_set_end", "act_impact",
]
# Optional, after the contract columns; PedNStream nights have both (D-019). walk_density: people/m2
# on the zone's densest single walkway, both directions together, never below density (a zone
# without walkways: its density). wait_min: expected wait in the zone's queue in minutes (gates:
# queue / scan rate; venues, bars, food, WCs: queue / service rate; walkways: 0).
OPTIONAL_COLUMNS = ["walk_density", "wait_min"]
KEYS = ["night_id", "zone_id", "t_min"]
SPLITS = ("train", "val", "test")
FRACTIONS = params.load().split.fractions  # params.txt [split]
HELD_OUT = ("demo", "stress")
HIDDEN_PREFIX = "hidden_"
START_MIN = params.load().night.start_min  # t_min 0 is the night's start, params.txt [night]


def hack_data() -> Path:
    """Data root: the HACK_DATA environment variable, else ~/hack-data."""
    return Path(os.environ.get("HACK_DATA") or Path.home() / "hack-data")


def clock(t_min: int) -> str:
    """Minutes since the night's start (18:00) as HH:MM, wrapping past midnight."""
    m = START_MIN + int(t_min)
    return f"{m // 60 % 24:02d}:{m % 60:02d}"


def night_path(night_id: int, root: Path | None = None) -> Path:
    return Path(root or hack_data()) / "nights" / f"night_{int(night_id):04d}.parquet"


def drop_hidden(df: pd.DataFrame) -> pd.DataFrame:
    """Remove hidden_* columns: the twin's true behaviour settings are never features."""
    return df.drop(columns=[c for c in df.columns if c.startswith(HIDDEN_PREFIX)])


def check_night_table(df: pd.DataFrame) -> pd.DataFrame:
    """Raise ValueError unless df has the contract columns, unique keys and no missing minutes."""
    missing = [c for c in NIGHT_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"night table is missing columns: {missing}")
    if df.duplicated(KEYS).any():
        raise ValueError("night table has duplicate (night_id, zone_id, t_min) rows")
    span = df.groupby(["night_id", "zone_id"])["t_min"].agg(["min", "max", "count"])
    gaps = span[span["max"] - span["min"] + 1 != span["count"]]
    if len(gaps):
        raise ValueError(f"{len(gaps)} night-zone pairs have missing minutes, e.g. {gaps.index[0]}")
    return df


def load_nights(night_ids=None, root: Path | None = None) -> pd.DataFrame:
    """Night tables as one frame sorted by night, zone and minute. None loads every night."""
    folder = Path(root or hack_data()) / "nights"
    if night_ids is None:
        paths = sorted(folder.glob("night_*.parquet"))
    else:
        paths = [night_path(n, root) for n in night_ids]
    if not paths:
        raise FileNotFoundError(f"no night tables in {folder}; check HACK_DATA")
    df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    df = drop_hidden(df)
    df["zone_id"] = df["zone_id"].astype(str)
    return check_night_table(df).sort_values(KEYS, ignore_index=True)


def load_meta(root: Path | None = None, include_hidden: bool = False) -> pd.DataFrame:
    """nights.csv, one row per night. hidden_* columns are dropped unless include_hidden."""
    meta = pd.read_csv(Path(root or hack_data()) / "nights" / "nights.csv")
    if meta["night_id"].duplicated().any():
        raise ValueError("nights.csv has duplicate night_id values")
    return meta if include_hidden else drop_hidden(meta)


def split_nights(night_ids, seed: int = 0, fractions=None) -> dict[int, str]:
    """Seeded shuffle of night ids into train, val and test. fractions: (train, val, test),
    by default from params.txt (70/15/15)."""
    ids = np.array(sorted(int(n) for n in night_ids), dtype=int)
    np.random.default_rng(seed).shuffle(ids)
    cuts = np.round(np.cumsum((fractions or FRACTIONS)[:2]) * len(ids)).astype(int)
    return {int(n): name for name, part in zip(SPLITS, np.split(ids, cuts)) for n in part}


def split_ids(meta: pd.DataFrame, seed: int = 0, fractions=None) -> dict[str, list[int]]:
    """Night ids per split. Demo and stress nights keep their label from nights.csv;
    all other nights are shuffled into train, val and test with the seed."""
    held = meta["split"].isin(HELD_OUT) if "split" in meta else pd.Series(False, index=meta.index)
    labels = dict(zip(meta.loc[held, "night_id"].astype(int), meta.loc[held, "split"]))
    labels |= split_nights(meta.loc[~held, "night_id"], seed, fractions)
    out: dict[str, list[int]] = {name: [] for name in SPLITS + HELD_OUT}
    for night_id, name in sorted(labels.items()):
        out[name].append(night_id)
    return out
