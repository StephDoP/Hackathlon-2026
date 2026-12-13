"""The three baselines every result is shown against (PLAN, Evaluation protocol), all on the
hotspot level (ml.hotspots, D-019):

- persistence: the level in h minutes equals the level now;
- threshold alarm: alert on the current level (its score is the level now; ml.alerts sets
  its threshold to the same false-alert budget as every other method);
- time of night: the average level of the zone at that minute over the training nights.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.features import label
from ml.hotspots import LEVEL


def persistence(x: pd.DataFrame) -> np.ndarray:
    return x[LEVEL].to_numpy()


def threshold_alarm_score(x: pd.DataFrame) -> np.ndarray:
    return x[LEVEL].to_numpy()


def time_of_night(train: pd.DataFrame, x: pd.DataFrame, h: int) -> np.ndarray:
    """Mean level h minutes later at this zone and minute over the training rows; where training
    has no such row, the zone's overall mean."""
    by_minute = train.groupby(["zone_id", "t_min"])[label(h)].mean()
    keys = pd.MultiIndex.from_arrays([x["zone_id"], x["t_min"]])
    out = by_minute.reindex(keys).to_numpy()
    fallback = x["zone_id"].map(train.groupby("zone_id")[label(h)].mean()).to_numpy()
    return np.where(np.isnan(out), fallback, out)
