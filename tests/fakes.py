"""Tiny fake night tables that follow the contract. SIMULATED random values, for tests only."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.data import clock

ZONES = {"Z01": ("venue", 400.0), "Z02": ("bar", 100.0), "Z03": ("walkway", 240.0)}
SET_START, SET_END = 20, 50  # fake set on Z01, in t_min


def fake_night(night_id: int, minutes: int = 60, seed: int = 0) -> pd.DataFrame:
    """One night: every zone, every minute; densities wander between 0 and 6 people/m2."""
    rng = np.random.default_rng(seed * 1000 + night_id)
    t = np.arange(minutes)
    frames = []
    for zone_id, (zone_type, area) in ZONES.items():
        wave = 2 + 1.5 * np.sin(t / 15 + night_id) + rng.normal(0, 0.3, minutes)
        people = np.round(np.clip(wave, 0, 6) * area)
        music = zone_type == "venue"
        on_stage = (t >= SET_START) & (t < SET_END)
        frames.append(pd.DataFrame({
            "night_id": night_id,
            "t_min": t,
            "clock": [clock(m) for m in t],
            "zone_id": zone_id,
            "people": people,
            "density": people / area,
            "inflow": rng.poisson(20, minutes).astype(float),
            "outflow": rng.poisson(20, minutes).astype(float),
            "queue": rng.poisson(5, minutes).astype(float) if zone_type == "bar" else 0.0,
            "stage_on": on_stage.astype(float) if music else np.nan,
            "min_to_set_start": np.where(t < SET_START, SET_START - t, np.nan) if music else np.nan,
            "min_to_set_end": np.where(on_stage, SET_END - t, np.nan) if music else np.nan,
            "act_impact": 0.8 if music else np.nan,
        }))
    return pd.concat(frames, ignore_index=True)


def fake_zones() -> pd.DataFrame:
    """zones.csv rows for ZONES."""
    return pd.DataFrame([{"zone_id": z, "name": f"Zone {z}", "type": kind, "area_m2": area,
                          "amber_people": 4 * area, "red_people": 5 * area}
                         for z, (kind, area) in ZONES.items()])


def fake_meta(night_ids, splits=None) -> pd.DataFrame:
    """nights.csv rows, with two hidden_* behaviour settings that must never become features."""
    ids = list(night_ids)
    return pd.DataFrame({
        "night_id": ids,
        "seed": ids,
        "split": splits or ["pool"] * len(ids),
        "attendance_expected": 42000,
        "arrival_profile": "late",
        "headliner_zone": "Z01",
        "headliner_start": "22:00",
        "headliner_impact": 0.9,
        "hidden_choice_beta": 1.2,
        "hidden_bar_need": 0.5,
    })
