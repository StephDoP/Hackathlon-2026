"""ml/hotspots.py and the hotspot rule through features, baselines and the train_eval preflight
(D-019): stage zones are never hotspots; every other zone is judged on its busiest walkway, its
density or its queue wait. Fake nights only (SIMULATED values)."""
import json

import numpy as np
import pandas as pd
import pytest

from ml import features, hotspots
from ml.data import night_path
from scripts import train_eval
from tests.fakes import fake_meta, fake_night, fake_zones

ZONES = fake_zones().set_index("zone_id")  # Z01 venue (a stage), Z02 bar, Z03 walkway
MINUTES = 90
SURGE = range(30, 40)  # a set change: Z03's busiest walkway is at 5/m2 or more for 10 minutes every night


def with_columns(night: pd.DataFrame) -> pd.DataFrame:
    """A fake night with walk_density and wait_min: Z03's busiest walkway is 0.5/m2 above the
    zone's density, and at least 5/m2 during SURGE; the bar Z02 waits its queue / 2 minutes."""
    walkway = night.zone_id == "Z03"
    walk = np.where(walkway, night.density + 0.5, night.density)
    walk = np.where(walkway & night.t_min.isin(SURGE), np.maximum(walk, 5.0), walk)
    return night.assign(walk_density=walk, wait_min=np.where(night.zone_id == "Z02", night.queue / 2, 0.0))


def test_a_wait_maps_onto_the_density_scale():
    got = hotspots.wait_level([0, 7.5, 10, 15, 20, 30])
    np.testing.assert_allclose(got, [0, 3, 4, 4.5, 5, 6])   # 10 min amber, 20 min red, 7.5 min green's edge


def test_the_level_is_the_worst_of_walkway_density_and_wait_and_stages_are_not_scored():
    rows = pd.DataFrame({"zone_id": ["Z01", "Z02", "Z02", "Z03"], "density": [6.0, 1.0, 3.5, 2.0],
                         "walk_density": [6.0, 1.0, 3.5, 4.5], "wait_min": [30.0, 12.0, 1.0, 0.0]})
    level = hotspots.add_level(rows, ZONES)["level"].to_numpy()
    assert np.isnan(level[0])                                 # a full stage is no hotspot
    np.testing.assert_allclose(level[1:], [4.2, 3.5, 4.5])   # wait 12 min; density; busiest walkway
    plain = hotspots.add_level(rows.drop(columns=["walk_density", "wait_min"]), ZONES)["level"]
    np.testing.assert_allclose(plain[1:], rows["density"][1:])  # nights without the columns: density
    assert hotspots.scored_zones(ZONES) == ["Z02", "Z03"]
    with pytest.raises(ValueError, match="zones missing from zones.csv"):
        hotspots.add_level(rows.assign(zone_id="Z99"), ZONES)


def test_labels_follow_the_level_and_the_new_columns_are_features():
    nights = pd.concat([with_columns(fake_night(n, MINUTES)) for n in (1, 2)], ignore_index=True)
    x = features.build(nights, fake_meta([1, 2]), ZONES)
    lv = hotspots.add_level(nights, ZONES).set_index(["night_id", "zone_id", "t_min"])["level"]
    row = x[(x.night_id == 2) & (x.zone_id == "Z03") & (x.t_min == 40)].iloc[0]
    density_50 = nights[(nights.night_id == 2) & (nights.zone_id == "Z03") & (nights.t_min == 50)].density.iloc[0]
    assert row["y10"] == pytest.approx(lv[(2, "Z03", 50)]) == pytest.approx(density_50 + 0.5)  # its busiest walkway
    before_surge = x[(x.zone_id == "Z03") & (x.t_min == 25)]
    assert (before_surge["y10"] >= 5).all() and (before_surge["amber_soon"] == 1).all()
    for _, r in x.sample(60, random_state=0).iterrows():
        ahead = lv.loc[(r.night_id, r.zone_id, slice(r.t_min + 1, r.t_min + 30))]
        assert r["amber_soon"] == float((ahead >= 4).any())
    cols = features.feature_columns(x)
    assert {"walk_density", "wait_min", "level", "level_lag5"} <= set(cols) and "Z01" not in set(x.zone_id)


def test_no_feature_looks_ahead_at_the_new_columns():
    nights = pd.concat([with_columns(fake_night(n, MINUTES)) for n in (1, 2)], ignore_index=True)
    later = nights.copy()
    later.loc[later.t_min > 40, ["walk_density", "wait_min", "density", "queue"]] = 99.0
    a, b = (features.build(n, fake_meta([1, 2]), ZONES) for n in (nights, later))
    cols, past = features.feature_columns(a), a.t_min <= 40
    pd.testing.assert_frame_equal(a.loc[past, cols], b.loc[past, cols])
    assert not a.loc[past, "y30"].equals(b.loc[past, "y30"])


@pytest.fixture
def hack_data(tmp_path, monkeypatch):
    """HACK_DATA with 12 fake ordinary nights (with walk_density and wait_min), a demo and a
    stress night; a map folder with the fake zones."""
    (tmp_path / "nights").mkdir()
    ids = list(range(1, 15))
    for n in ids:
        with_columns(fake_night(n, MINUTES)).to_parquet(night_path(n, tmp_path), index=False)
    fake_meta(ids, ["pool"] * 12 + ["demo", "stress"]).to_csv(tmp_path / "nights" / "nights.csv", index=False)
    (tmp_path / "nights" / "delivery.json").write_text(json.dumps({"label": "SIMULATED (fake test nights)"}))
    (tmp_path / "map").mkdir()
    fake_zones().to_csv(tmp_path / "map" / "zones.csv", index=False)
    monkeypatch.setenv("HACK_DATA", str(tmp_path))
    return tmp_path


def test_the_preflight_passes_clean_nights_and_check_fits_nothing(hack_data, capsys):
    assert train_eval.main(["--check", "--map", str(hack_data / "map")]) == 0
    out = capsys.readouterr().out
    assert "PREFLIGHT: PASS" in out and "Seed 4:" in out and "not scored: Z01" in out
    assert not (hack_data / "runs").exists()


def test_the_preflight_stops_a_feature_that_looks_ahead(hack_data, capsys, monkeypatch):
    honest = features.history
    monkeypatch.setattr(features, "history", lambda c: honest(c) | {"cheat": features.lag(c["level"], -5)})
    assert train_eval.main(["--map", str(hack_data / "map")]) == 1
    out = capsys.readouterr().out
    assert "PREFLIGHT: FAIL" in out and "features look ahead" in out and "cheat" in out
    assert not (hack_data / "runs").exists()


def test_the_preflight_stops_hidden_settings_and_stage_rows(hack_data):
    meta, zones = fake_meta(range(1, 15), ["pool"] * 12 + ["demo", "stress"]), fake_zones().set_index("zone_id")
    nights = hotspots.add_level(pd.concat([with_columns(fake_night(n, MINUTES)) for n in range(1, 15)],
                                          ignore_index=True), zones)
    x = features.build(nights, meta, zones)
    stage = x[x.zone_id == "Z02"].assign(zone_id="Z01")
    _, problems = train_eval.preflight(pd.concat([x, stage]).assign(hidden_choice_beta=1.0), nights, meta, zones, {}, [0])
    assert any("hidden settings" in p for p in problems) and any("never hotspots: ['Z01']" in p for p in problems)
