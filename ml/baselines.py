"""The three baselines every result is shown against (PLAN, Evaluation protocol).

- persistence: the density in h minutes equals the density now;
- threshold alarm: alert on the current density (its score is the density now; ml.alerts sets
  its threshold to the same false-alert budget as every other method);
- time of night: the average density of the zone at that minute over the training nights.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.features import label


def persistence(x: pd.DataFrame) -> np.ndarray:
    return x["density"].to_numpy()


def threshold_alarm_score(x: pd.DataFrame) -> np.ndarray:
    return x["density"].to_numpy()


def time_of_night(train: pd.DataFrame, x: pd.DataFrame, h: int) -> np.ndarray:
    """Mean density h minutes later at this zone and minute over the training rows; where training
    has no such row, the zone's overall mean."""
    by_minute = train.groupby(["zone_id", "t_min"])[label(h)].mean()
    keys = pd.MultiIndex.from_arrays([x["zone_id"], x["t_min"]])
    out = by_minute.reindex(keys).to_numpy()
    fallback = x["zone_id"].map(train.groupby("zone_id")[label(h)].mean()).to_numpy()
    return np.where(np.isnan(out), fallback, out)
