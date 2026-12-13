"""ml/baselines.py and ml/forecast.py on fake nights (SIMULATED random values)."""
import numpy as np
import pandas as pd
import pytest

from ml import baselines, features, forecast
from tests.fakes import fake_meta, fake_night, fake_zones

MINUTES = 90
TRAIN, VAL, TEST = range(1, 9), range(9, 11), range(11, 13)


@pytest.fixture(scope="module")
def x():
    nights = pd.concat([fake_night(n, MINUTES) for n in range(1, 13)], ignore_index=True)
    return features.build(nights, fake_meta(range(1, 13)), fake_zones().set_index("zone_id"))


def part(x, ids):
    return x[x.night_id.isin(ids)]


def test_time_of_night_is_the_training_mean_at_that_zone_and_minute(x):
    train, test = part(x, TRAIN), part(x, TEST)
    got = baselines.time_of_night(train, test, 20)
    row = test.index.get_loc(test[(test.zone_id == "Z02") & (test.t_min == 33)].index[0])
    want = train[(train.zone_id == "Z02") & (train.t_min == 33)]["y20"].mean()
    assert got[row] == pytest.approx(want)
    assert np.array_equal(baselines.persistence(test), test["level"].to_numpy())
    assert np.array_equal(baselines.threshold_alarm_score(test), test["level"].to_numpy())


def test_the_forecaster_is_repeatable_and_saves(x, tmp_path):
    train, val, test = part(x, TRAIN), part(x, VAL), part(x, TEST)
    a = forecast.predict(forecast.fit_all(train, val, seed=3), test)
    models = forecast.fit_all(train, val, seed=3)
    b = forecast.predict(models, test)
    assert sorted(a) == [10, 20, 30]
    for h in a:
        assert np.array_equal(a[h], b[h]) and (a[h] >= 0).all() and np.isfinite(a[h]).all()
    forecast.save(models, tmp_path / "models")
    assert sorted(p.name for p in (tmp_path / "models").iterdir()) == [
        "lgbm_y10.txt", "lgbm_y20.txt", "lgbm_y30.txt"]


def test_the_forecaster_beats_persistence_on_a_predictable_wave(x):
    """The fake densities follow a slow wave, so the history predicts the next 30 min."""
    train, val, test = part(x, TRAIN), part(x, VAL), part(x, TEST)
    model = forecast.fit(train, val, 30, seed=0)
    y = test["y30"].to_numpy()
    err = lambda f: np.sqrt(np.mean((f - y) ** 2))
    assert err(forecast.predict({30: model}, test)[30]) < 0.8 * err(baselines.persistence(test))
