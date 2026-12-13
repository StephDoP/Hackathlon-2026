"""Recommending deals (M2): which deal to offer when a hotspot is forecast. SIMULATED.

The deals that fit a hotspot (twin/deals.py) are ranked in one of two ways:
- tested: replay the next minutes in the twin with each deal (twin/rollout.py) at the three
  appeal levels and rank the deals by their WORST case: the fewest people over the amber limit
  they remove at any level. The appeal is unknown, and effects are not monotonic (a "stay" deal
  that works too well holds the crowd and lets it go at once, into the peak). Slow (seconds per
  deal), exact for the twin.
- learned: a LightGBM model trained on the deal dataset (scripts/make_deal_rollouts.py) predicts
  that cut from what is known at the alert, so the ranking is instant. It learns the twin, so
  its numbers are simulated too.
A cut within the chance variation of the replay (noise_pm) counts as "no clear effect".
"""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

HOTSPOT = ["night_id", "zone_id", "alert_min"]
CATEGORICAL = ["zone_id", "zone_type", "deal_id", "kind", "spot_zone", "spot_type", "source_zone"]
NUMERIC = ["alert_min", "density_now", "people_now", "density_trend_10", "stage_on", "min_to_set_start",
           "min_to_set_end", "act_impact", "source_impact", "min_to_source_end", "cap", "duration_min",
           "appeal_min", "deal_delay_min", "spot_density_now", "spot_walk_m"]
TARGET = "over_pm_cut"
NO_CAP = 10_000.0             # stands in for "no cap" in the model


def frame(rows: pd.DataFrame, categories: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Model inputs: what is known at the alert about the hotspot and the deal."""
    x = rows.assign(cap=rows["cap"].replace(np.inf, NO_CAP), deal_delay_min=rows["deal_start_min"] - rows["alert_min"])
    x = x[CATEGORICAL + NUMERIC].copy()
    categories = categories or {c: sorted(x[c].astype(str).unique()) for c in CATEGORICAL}
    for c in CATEGORICAL:
        x[c] = pd.Categorical(x[c].astype(str), categories=categories[c])
    return x, categories


def fit(train: pd.DataFrame, seed: int = 0) -> tuple[lgb.LGBMRegressor, dict]:
    x, cats = frame(train)
    model = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=20,
                              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)
    model.fit(x, train[TARGET])
    return model, cats


def predict(model: lgb.LGBMRegressor, cats: dict, rows: pd.DataFrame) -> np.ndarray:
    return model.predict(frame(rows, cats)[0])


def worst_case(rows: pd.DataFrame, value: str = TARGET) -> pd.DataFrame:
    """Per hotspot and deal: the smallest `value` over the appeal levels (the robust score)."""
    return rows.groupby(HOTSPOT + ["deal_id"], as_index=False)[value].min()


def pick(rows: pd.DataFrame, value: str = TARGET) -> pd.Series:
    """Per hotspot: the deal with the best worst case (rows: one per hotspot, deal and level)."""
    w = worst_case(rows, value)
    return w.loc[w.groupby(HOTSPOT)[value].idxmax()].set_index(HOTSPOT)["deal_id"]


def verdict(cut: pd.Series, noise: pd.Series) -> pd.Series:
    """helps / no clear effect / backfires, against the replay's chance variation."""
    return pd.Series(np.select([cut > noise, cut < -noise], ["helps", "backfires"], "no clear effect"), index=cut.index)
