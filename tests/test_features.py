"""ml/features.py and ml/zones.neighbours: features never look ahead or across nights.
Fake nights only (SIMULATED random values). The fakes have no walk_density or wait_min, so the
hotspot level is the density; Z01 is a venue (a stage), so it has no rows (D-019)."""
import numpy as np
import pandas as pd
import pytest

from ml import features
from ml.zones import neighbours
from tests.fakes import fake_meta, fake_night, fake_zones

MINUTES = 90  # rows run from minute 15 to 59 (the last whose +30 label exists)


@pytest.fixture
def nights():
    return pd.concat([fake_night(n, MINUTES) for n in (1, 2)], ignore_index=True)


@pytest.fixture
def zones():
    return fake_zones().set_index("zone_id")


def map_folder(tmp_path):
    """Z01 -(walkway Z03)- Z02: nodes 0 (Z01), 1 (Z02) and 2 (Z03); links 0_2 and 1_2 in Z03."""
    pd.DataFrame({"node_id": [0, 1, 2], "zone_id": ["Z01", "Z02", "Z03"]}).to_csv(tmp_path / "nodes.csv", index=False)
    pd.DataFrame({"from_node": [0, 1], "to_node": [2, 2], "zone_id": ["Z03", "Z03"]}).to_csv(tmp_path / "links.csv", index=False)
    return tmp_path


def density_at(df, night, zone, t):
    return df[(df.night_id == night) & (df.zone_id == zone) & (df.t_min == t)]["density"].iloc[0]


def test_rows_start_after_the_history_and_lags_stay_in_the_night(nights, zones):
    x = features.build(nights, fake_meta([1, 2]), zones)
    assert x["t_min"].min() == 15 and x["t_min"].max() == MINUTES - 31
    first = x[x.t_min == 15].set_index(["night_id", "zone_id"])
    for (night, zone), row in first.iterrows():
        assert row["level_lag15"] == pytest.approx(density_at(nights, night, zone, 0))
    assert first["level_mean15"].notna().all() and first["inflow_sum15"].notna().all()
    assert set(x["zone_id"]) == {"Z02", "Z03"}  # the venue is a stage: never a hotspot


def test_a_label_is_the_same_zones_density_later_that_night(nights, zones):
    x = features.build(nights, fake_meta([1, 2]), zones)
    row = x[(x.night_id == 2) & (x.zone_id == "Z02") & (x.t_min == 40)].iloc[0]
    for h in (10, 20, 30):
        assert row[f"y{h}"] == pytest.approx(density_at(nights, 2, "Z02", 40 + h))


def test_amber_soon_means_amber_within_the_next_30_minutes(nights, zones):
    x = features.build(nights, fake_meta([1, 2]), zones)
    d = nights.set_index(["night_id", "zone_id", "t_min"])["density"]
    for _, row in x.sample(40, random_state=0).iterrows():
        ahead = d.loc[(row.night_id, row.zone_id, slice(row.t_min + 1, row.t_min + 30))]
        assert row["amber_soon"] == float((ahead >= 4).any())
    assert "amber_soon" not in features.feature_columns(x)


def test_amber_recent_means_amber_in_the_last_10_minutes(nights, zones):
    x = features.build(nights, fake_meta([1, 2]), zones)
    d = nights.set_index(["night_id", "zone_id", "t_min"])["density"]
    for _, row in x.sample(40, random_state=1).iterrows():
        past = d.loc[(row.night_id, row.zone_id, slice(row.t_min - 9, row.t_min))]
        assert row["amber_recent"] == float((past >= 4).any())
    assert "amber_recent" in features.feature_columns(x)


def test_changing_the_future_changes_no_feature_now(nights, zones):
    meta = fake_meta([1, 2])
    before = features.build(nights, meta, zones)
    later = nights.copy()
    future = (later.night_id == 1) & (later.t_min > 40)
    for c in ["people", "density", "inflow", "outflow", "queue", "stage_on", "min_to_set_start",
              "min_to_set_end", "act_impact"]:
        later.loc[future, c] = 99.0
    after = features.build(later, meta, zones)
    cols = features.feature_columns(before)
    past = before.t_min <= 40
    pd.testing.assert_frame_equal(before.loc[past, cols], after.loc[past, cols])
    assert not before.loc[past, "y10"].equals(after.loc[past, "y10"])  # labels do look ahead


def test_hidden_settings_never_become_features(nights, zones):
    meta = fake_meta([1, 2])
    x = features.build(nights, meta, zones)
    assert not [c for c in x.columns if c.startswith("hidden_")]
    other = features.build(nights, meta.assign(hidden_choice_beta=-5.0, hidden_bar_need=9.0), zones)
    pd.testing.assert_frame_equal(x, other)


def test_features_are_float32_with_stable_zone_type_codes(nights, zones):
    x = features.build(nights, fake_meta([1, 2]), zones)
    cols = features.feature_columns(x)
    assert all(x[c].dtype == np.float32 for c in cols) and "night_minute" in cols
    codes = x.groupby("zone_id")["zone_type"].first().to_dict()
    assert codes == {"Z02": 2.0, "Z03": 10.0}  # bar, walkway in ZONE_TYPES


def test_neighbours_come_from_shared_nodes(tmp_path):
    assert neighbours(["Z01", "Z02", "Z03"], map_folder(tmp_path)) == {
        "Z01": ["Z03"], "Z02": ["Z03"], "Z03": ["Z01", "Z02"]}
    assert neighbours(["Z01"], tmp_path / "nowhere") == {}


def test_neighbour_features_only_with_a_map(nights, zones, tmp_path):
    meta = fake_meta([1, 2])
    plain = features.build(nights, meta, zones)
    assert "nbr_density_max" not in plain
    nbrs = neighbours(list(zones.index), map_folder(tmp_path))
    x = features.build(nights, meta, zones, nbrs).set_index(["night_id", "zone_id", "t_min"])
    assert x.loc[(1, "Z02", 30), "nbr_density_max"] == pytest.approx(density_at(nights, 1, "Z03", 30))
    inflow = nights.set_index(["night_id", "zone_id", "t_min"])["inflow"]
    # the stage's crowd still counts for its neighbour, though the stage has no rows of its own
    want = inflow.loc[(1, "Z01", slice(26, 30))].sum() + inflow.loc[(1, "Z02", slice(26, 30))].sum()
    assert x.loc[(1, "Z03", 30), "nbr_inflow_sum5"] == pytest.approx(want)


def test_the_arena_set_reaches_every_zone(nights, zones):
    named = zones.assign(name=["Nibiru Arena", "Bar", "Walk"])
    x = features.build(nights, fake_meta([1, 2]), named).set_index(["night_id", "zone_id", "t_min"])
    on_stage = nights.set_index(["night_id", "zone_id", "t_min"]).loc[(1, "Z01", 30), "min_to_set_end"]
    assert x.loc[(1, "Z03", 30), "arena_min_to_set_end"] == x.loc[(1, "Z02", 30), "arena_min_to_set_end"] == on_stage == 20
    assert "arena_act_impact" not in features.build(nights, fake_meta([1, 2]), zones)


def test_a_missing_minute_is_refused(nights, zones):
    with pytest.raises(ValueError, match="every zone and minute"):
        features.build(nights.drop(index=5), fake_meta([1, 2]), zones)
    swapped = pd.concat([nights.drop(index=5), nights.loc[[6]]])  # one minute twice, one missing
    with pytest.raises(ValueError, match="exactly once"):
        features.build(swapped, fake_meta([1, 2]), zones)
