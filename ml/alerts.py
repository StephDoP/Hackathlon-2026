"""Alerts from a score per zone and minute (PLAN, Forecaster design: Alerts).

An alert says: this zone's hotspot level (ml.hotspots, D-019) will reach amber within params.txt
[alerts] lead_min minutes. It fires
when the zone's score reaches the threshold, unless the zone is at amber or was in the last
[density] episode_gap_min minutes (it is still in its episode; the control room knows). While
the score stays at or above the threshold the zone has one alert, renewed when that alert's
lead_min minutes are over (each renewal is a new claim, true or false); a stretch ends after
episode_gap_min minutes without reaching the threshold. Each method's threshold is set on the
validation nights so that it makes at most false_per_night false alerts a night; a false alert
is one not followed by amber within lead_min minutes (the amber_soon label).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import params
from ml.data import KEYS
from ml.features import AMBER_RECENT, AMBER_SOON


def fire(rows: pd.DataFrame, score: np.ndarray, threshold: float, extra: dict | None = None) -> pd.DataFrame:
    """The alerts: keys, score, amber_soon (if rows have it) and any `extra` arrays at the alert
    minutes. rows need amber_recent and must be in the order features.build makes them
    (night, zone, minute)."""
    eligible = np.flatnonzero((score >= threshold) & (rows[AMBER_RECENT].to_numpy() == 0))
    p = params.load()
    pick = eligible[_alert_minutes(rows["night_id"].to_numpy()[eligible], rows["zone_id"].to_numpy()[eligible],
                                   rows["t_min"].to_numpy()[eligible], p.density.episode_gap_min, p.alerts.lead_min)]
    out = rows.iloc[pick][KEYS].assign(score=score[pick])
    if AMBER_SOON in rows:
        out[AMBER_SOON] = rows[AMBER_SOON].to_numpy()[pick]
    for name, values in (extra or {}).items():
        out[name] = np.asarray(values)[pick]
    return out.reset_index(drop=True)


def _alert_minutes(night, zone, t, gap: int, lead: int) -> np.ndarray:
    """Which eligible minutes (sorted by night, zone, minute) raise an alert: the first of each
    stretch, and the first once the last alert is lead minutes old."""
    start = np.ones(len(t), dtype=bool)
    start[1:] = (night[1:] != night[:-1]) | (zone[1:] != zone[:-1]) | (t[1:] - t[:-1] > gap)
    keep = np.zeros(len(t), dtype=bool)
    last = 0
    for i, (new, minute) in enumerate(zip(start.tolist(), t.tolist())):
        if new or minute - last >= lead:
            keep[i] = True
            last = minute
    return keep


def false_per_night(alerts: pd.DataFrame, nights: int) -> float:
    return float((alerts[AMBER_SOON] == 0).sum() / nights)


def tune(rows: pd.DataFrame, score: np.ndarray, budget: float | None = None) -> float:
    """A threshold whose false alerts per night on these rows stay within the budget, by
    bisection over every distinct eligible score; the lowest such threshold when false alerts
    fall as the threshold rises, which holds closely but not exactly. inf if even the highest
    score makes too many. Every score is a candidate because the thresholds that matter sit in
    the top 0.1% of the scores: a grid of 1,001 quantiles stepped over them (the threshold alarm
    went from 3.61, just over the budget, to 3.99, almost silent; run 20261212-232027)."""
    budget = params.load().alerts.false_per_night if budget is None else budget
    nights = rows["night_id"].nunique()
    ok = (rows[AMBER_RECENT].to_numpy() == 0) & np.isfinite(score)
    if not ok.any():
        return float("inf")
    cands = np.unique(score[ok])
    within = lambda i: false_per_night(fire(rows, score, cands[i]), nights) <= budget
    if not within(len(cands) - 1):
        return float("inf")
    lo, hi = 0, len(cands) - 1  # hi always within the budget
    while lo < hi:
        mid = (lo + hi) // 2
        if within(mid):
            hi = mid
        else:
            lo = mid + 1
    return float(cands[hi])


def eta(forecasts: dict[int, np.ndarray]) -> np.ndarray:
    """Minutes ahead of the first horizon whose forecast reaches amber; NaN if none does."""
    amber = params.load().density.amber
    out = np.full(len(next(iter(forecasts.values()))), np.nan)
    for h in sorted(forecasts, reverse=True):
        out = np.where(forecasts[h] >= amber, h, out)
    return out
