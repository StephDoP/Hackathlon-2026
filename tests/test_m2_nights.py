"""M2: schedule randomisation, zone model and the generated files (all SIMULATED)."""
import json
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from ml import data
from twin import schedule, validate
from twin.zone_model import simulate

TPL = schedule.load_template()
ZONES = schedule.load_zones()


def night(seed, kind="pool"):
    return schedule.randomise_night(seed, seed, TPL, ZONES, kind)


def test_same_seed_same_night():
    a, b = night(7), night(7)
    pd.testing.assert_frame_equal(a.lineup, b.lineup)
    pd.testing.assert_frame_equal(a.arrivals, b.arrivals)
    assert a.hidden == b.hidden and a.meta == b.meta
    pd.testing.assert_frame_equal(simulate(a, ZONES), simulate(b, ZONES))


def test_different_seeds_different_nights():
    a, b = night(1), night(2)
    assert not a.lineup[["act", "start_min"]].equals(b.lineup[["act", "start_min"]])
    assert a.meta["attendance_expected"] != b.meta["attendance_expected"] or a.hidden != b.hidden
    assert not simulate(a, ZONES)["density"].equals(simulate(b, ZONES)["density"])


@pytest.mark.parametrize("seed", range(1, 41))
def test_every_night_passes_validation(seed):
    sc = night(seed)
    validate.check_scenario(sc, ZONES, TPL)
    validate.check_table(simulate(sc, ZONES), sc, ZONES)


def test_stress_night_is_outside_the_ranges_and_valid():
    sc = night(9999, "stress")
    validate.check_scenario(sc, ZONES, TPL)
    validate.check_table(simulate(sc, ZONES), sc, ZONES)
    assert sc.hidden["hidden_attendance_actual"] > TPL["ranges"]["attendance"]["max"]
    heads = sc.lineup[sc.lineup.tier == "headliner"]
    assert heads.start_min.nunique() == 1          # the two headliners clash


def test_realistic_is_the_default_and_scenarios_are_explicit():
    assert TPL["scenario"] == "realistic"
    assert (TPL["ranges"]["attendance"]["min"], TPL["ranges"]["attendance"]["max"]) == (34000, 50000)
    assert TPL["entrances"]["Entrance NW"]["lanes"] == 18 and TPL["stress"]["attendance"] > 50000
    high = schedule.load_template(scenario="high_attendance")
    assert (high["ranges"]["attendance"]["min"], high["ranges"]["attendance"]["max"]) == (90000, 100000)
    assert high["entrances"]["Entrance NW"]["lanes"] == 43 and high["stress"]["attendance"] > 100000
    assert high["ranges"]["arrival_peak"] == TPL["ranges"]["arrival_peak"]     # the rest is unchanged
    assert "SCENARIO" in high["scenario_label"]
    with pytest.raises(KeyError, match="unknown scenario"):
        schedule.load_template(scenario="nope")


def test_zones_table_has_what_the_generator_needs():
    validate.check_zones(ZONES, TPL)
    broken = ZONES.copy()
    broken.loc[broken.type == "food", "access_walkway"] = ""
    with pytest.raises(ValueError, match="walkway"):
        validate.check_zones(broken, TPL)


def test_missing_venue_on_the_map_fails_loudly():
    with pytest.raises(KeyError, match="Arena"):
        schedule.randomise_night(1, 1, TPL, ZONES[ZONES.name != "Arena"])


def test_overlapping_sets_are_rejected():
    lu = night(3).lineup.copy()
    arena = lu.index[lu.zone_name == "Arena"]
    lu.loc[arena[1], "start_min"] = lu.loc[arena[0], "end_min"] - 5
    with pytest.raises(ValueError, match="overlap"):
        validate.check_lineup(lu, ZONES, TPL)


def test_line_up_columns_follow_the_schedule():
    sc = night(5)
    df = simulate(sc, ZONES)
    s = sc.lineup.iloc[0]
    rows = df[(df.zone_id == s.zone_id) & (df.t_min == s.start_min + 1)].iloc[0]
    assert rows.stage_on == 1 and rows.act_impact == s.impact
    assert rows.min_to_set_end == s.end_min - s.start_min - 1
    walk = df[df.zone_id == ZONES.loc[(ZONES.type == "walkway") & (ZONES.hosts == ""), "zone_id"].iloc[0]]
    assert walk[["stage_on", "act_impact"]].isna().all().all()


def test_arrivals_follow_attendance_and_peak_window():
    for seed in range(1, 11):
        sc = night(seed)
        per_min = sc.arrivals.groupby("t_min")["arrivals"].sum()
        assert per_min.sum() == sc.hidden["hidden_attendance_actual"]
        smooth = per_min.rolling(15, center=True).mean()
        assert abs(smooth.idxmax() - sc.hidden["hidden_arrival_peak_min"]) <= 20


def test_make_nights_end_to_end(tmp_path):
    env = {"HACK_DATA": str(tmp_path), "PYTHONUTF8": "1", "PATH": ""}
    subprocess.run([sys.executable, "-m", "scripts.make_nights", "--nights", "10", "--workers", "2",
                    "--engine", "zone_model", "--out", str(tmp_path / "nights")],
                   check=True, env=env, capture_output=True)
    meta = data.load_meta(root=tmp_path)
    assert not any(c.startswith("hidden_") for c in meta.columns)
    full = data.load_meta(root=tmp_path, include_hidden=True)
    demo = full[full.split == "demo"]
    assert demo.filter(like="hidden_").isna().all().all() and demo.seed.iloc[0] == -1
    sealed = json.loads((tmp_path / "sealed" / "demo.json").read_text(encoding="utf-8"))
    assert sealed["seed"] > 0 and "hidden_w_act" in sealed
    ids = data.split_ids(meta, seed=0)
    assert ids["demo"] == [11] and ids["stress"] == [12] and sum(len(ids[s]) for s in data.SPLITS) == 10
    df = data.load_nights(root=tmp_path)
    assert df.night_id.nunique() == 12 and df.groupby("night_id").size().nunique() == 1
    lineups = pd.read_csv(tmp_path / "nights" / "lineups.csv")
    assert set(lineups.zone_id) <= set(ZONES.zone_id)
    arrivals = pd.read_parquet(tmp_path / "nights" / "arrivals.parquet")
    att = full.set_index("night_id")["hidden_attendance_actual"].dropna()
    assert np.allclose(arrivals.groupby("night_id").arrivals.sum().loc[att.index], att)
