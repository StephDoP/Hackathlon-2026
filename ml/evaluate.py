"""Metrics for alerts and forecasts (PLAN, Evaluation protocol). All on nights from the twin, so
every number is SIMULATED.

Alerts, per method at the same false-alert budget: alerts and false alerts per night, precision,
recall (amber episodes caught by an alert at most lead_min minutes before they start), recall on
new hotspots (episodes rising from green, params.txt [density], 20 minutes before), and warning
minutes (the median over caught episodes, blank if none; the mean over all episodes with 0 for a
miss).
Forecasts, per horizon: RMSE, RMSE weighted 1 + density, RMSE at amber, and the average precision
for "amber at t+h" on the rows that are below amber now.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

import params
from ml.episodes import amber_episodes
from ml.features import label

NEW_LOOKBACK = 20  # minutes before an episode at which "from green" is judged


def density_before(nights: pd.DataFrame, eps: pd.DataFrame) -> np.ndarray:
    """The zone's density NEW_LOOKBACK minutes before each episode starts; NaN before the night."""
    density = nights.set_index(["night_id", "zone_id", "t_min"])["density"]
    keys = pd.MultiIndex.from_arrays([eps["night_id"], eps["zone_id"], eps["start"] - NEW_LOOKBACK])
    return density.reindex(keys).to_numpy(dtype=float)


def episodes(nights: pd.DataFrame) -> pd.DataFrame:
    """Amber episodes that a forecast can warn about (they start after the history minutes), each
    marked from_green when the zone was below green NEW_LOOKBACK minutes before."""
    eps = amber_episodes(nights)
    eps = eps[eps["start"] > params.load().forecast.history_min].reset_index(drop=True)
    return eps.assign(from_green=density_before(nights, eps) < params.load().density.green)


def match(alerts: pd.DataFrame, eps: pd.DataFrame) -> pd.Series:
    """Warning minutes per episode: its start minus the earliest alert for that zone and night in
    the lead_min minutes before it; NaN if there was none."""
    lead = params.load().alerts.lead_min
    pairs = eps.reset_index().merge(alerts[["night_id", "zone_id", "t_min"]], on=["night_id", "zone_id"])
    ahead = pairs["start"] - pairs["t_min"]
    pairs = pairs[(ahead >= 1) & (ahead <= lead)]
    first = pairs.groupby("index")["t_min"].min()
    return (eps["start"] - first.reindex(eps.index)).rename("warning_min")


def alert_metrics(alerts: pd.DataFrame, eps: pd.DataFrame, nights: int) -> dict:
    warn = match(alerts, eps)
    caught = warn.notna()
    n_alerts = len(alerts)
    return {
        "alerts_per_night": n_alerts / nights,
        "false_per_night": float((alerts["amber_soon"] == 0).sum() / nights),
        "precision": float((alerts["amber_soon"] == 1).mean()) if n_alerts else np.nan,
        "episodes": len(eps),
        "recall": float(caught.mean()) if len(eps) else np.nan,
        "recall_new": float(caught[eps["from_green"]].mean()) if eps["from_green"].any() else np.nan,
        "warning_median": float(warn.median()) if caught.any() else np.nan,
        "warning_per_episode": float(warn.fillna(0).mean()) if len(eps) else np.nan,
    }


def forecast_metrics(rows: pd.DataFrame, forecast: np.ndarray, h: int) -> dict:
    amber = params.load().density.amber
    y = rows[label(h)].to_numpy()
    err = forecast - y
    hot = y >= amber
    below = rows["density"].to_numpy() < amber
    target = hot[below]
    return {
        "rmse": float(np.sqrt(np.mean(err ** 2))),
        "rmse_weighted": float(np.sqrt(np.average(err ** 2, weights=1 + y))),
        "rmse_at_amber": float(np.sqrt(np.mean(err[hot] ** 2))) if hot.any() else np.nan,
        "ap_new": float(average_precision_score(target, forecast[below])) if target.any() else np.nan,
    }
