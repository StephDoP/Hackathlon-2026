"""The point forecaster: one LightGBM regressor per horizon, all scored zones pooled (PLAN,
Forecaster design). It forecasts the hotspot level (ml.hotspots, D-019). Settings in params.txt
[lightgbm]. Rows are weighted 1 + true level, so errors in crowded minutes count more; early
stopping watches the validation nights. Trained on nights from the twin, so every result is
SIMULATED.
"""
from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import params
from ml.features import CATEGORICAL, feature_columns, label


def fit(train: pd.DataFrame, val: pd.DataFrame, h: int, seed: int) -> lgb.LGBMRegressor:
    """One horizon's model; stops when the validation error hasn't improved for
    early_stopping_rounds trees."""
    p = params.load().lightgbm
    cols = feature_columns(train)
    y, yv = train[label(h)], val[label(h)]
    model = lgb.LGBMRegressor(**p.model_kwargs(), random_state=seed, verbose=-1)
    model.fit(train[cols], y, sample_weight=1 + y, eval_X=(val[cols],), eval_y=(yv,),
              eval_sample_weight=[1 + yv], categorical_feature=CATEGORICAL,
              callbacks=[lgb.early_stopping(p.early_stopping_rounds, verbose=False)])
    return model


def fit_all(train: pd.DataFrame, val: pd.DataFrame, seed: int) -> dict[int, lgb.LGBMRegressor]:
    return {h: fit(train, val, h, seed) for h in params.load().forecast.horizons}


def predict(models: dict, x: pd.DataFrame) -> dict[int, np.ndarray]:
    """Forecast hotspot level per horizon, never below 0."""
    cols = feature_columns(x)
    return {h: np.clip(m.predict(x[cols]), 0, None) for h, m in models.items()}


def save(models: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for h, m in models.items():
        m.booster_.save_model(str(folder / f"lgbm_{label(h)}.txt"))
