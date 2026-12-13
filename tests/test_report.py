"""ml/report.py: every input the forecaster gets has a plain name and a group on the charts, and the
interval is the 95% t-interval. Fake nights only (SIMULATED random values)."""
import numpy as np
import pandas as pd
from scipy import stats

from ml import features, report
from tests.fakes import fake_meta, fake_night, fake_zones


def test_every_input_has_a_group_and_a_plain_name():
    nights = pd.concat([fake_night(n, 90) for n in (1, 2)], ignore_index=True).assign(walk_density=1.0, wait_min=2.0)
    zones = fake_zones().set_index("zone_id")
    zones.loc["Z01", "name"] = features.ARENA  # the Arena's line-up reaches every zone
    nbrs = {"Z01": ["Z03"], "Z02": ["Z03"], "Z03": ["Z01", "Z02"]}
    x = features.build(nights, fake_meta([1, 2]), zones, nbrs)
    built = set(features.feature_columns(x))
    assert {"walk_density", "wait_min", "nbr_density_max", "arena_min_to_set_end"} <= built
    assert built <= set(report.FEATURE)
    assert len({name for _, name in report.FEATURE.values()}) == len(report.FEATURE)


def test_the_interval_is_the_95_percent_t_interval():
    a = [1.0, 2.0, 3.0, 4.0, 5.0]
    mean, half = report.ci95(a)
    assert mean == 3.0
    assert np.isclose(half, stats.t.ppf(0.975, 4) * np.std(a, ddof=1) / np.sqrt(5))
    assert report.ci95([2.0, np.nan]) == (2.0, 0.0)
