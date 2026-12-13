"""ml/alerts.py, ml/evaluate.py and scripts/train_eval.py. Hand-made rows and fake nights only
(SIMULATED values); no real night is trained on here."""
import json

import numpy as np
import pandas as pd
import pytest

from ml import alerts, evaluate
from ml.data import night_path
from scripts import train_eval
from tests.fakes import fake_meta, fake_night, fake_zones


def rows(scores: dict, density: dict | None = None, amber_soon: dict | None = None, minutes=60):
    """Feature-table-like rows for one night: {zone: {minute: value}}; density 1 elsewhere;
    amber_recent as ml.features makes it (amber in the last 10 minutes, now included)."""
    out = []
    for zone in sorted(scores):
        t = np.arange(minutes)
        d = pd.Series([(density or {}).get(zone, {}).get(m, 1.0) for m in t])
        out.append(pd.DataFrame({
            "night_id": 1, "zone_id": zone, "t_min": t, "density": d,
            "amber_recent": (d >= 4).astype(float).rolling(10, min_periods=1).max(),
            "amber_soon": [(amber_soon or {}).get(zone, {}).get(m, 0.0) for m in t],
            "score": [scores[zone].get(m, 0.0) for m in t]}))
    return pd.concat(out, ignore_index=True)


def fired_at(r, threshold=0.5):
    return alerts.fire(r, r["score"].to_numpy(), threshold)[["zone_id", "t_min"]].values.tolist()


def test_one_alert_per_stretch_and_a_new_one_after_ten_quiet_minutes():
    r = rows({"A": {m: 0.9 for m in [10, 11, 12, 21, 33]}})  # 21 is 9 min after 12; 33 is 12 after 21
    assert fired_at(r) == [["A", 10], ["A", 33]]


def test_no_alert_at_amber_or_in_the_ten_minutes_after_and_zones_alert_apart():
    # A is at amber at minute 20: minutes 20 to 29 are still its episode, 30 is the first free one
    r = rows({"A": {m: 0.9 for m in (20, 21, 29, 30)}, "B": {20: 0.9}}, density={"A": {20: 4.5}})
    assert fired_at(r) == [["A", 30], ["B", 20]]


def test_a_long_warning_is_renewed_every_30_minutes():
    r = rows({"A": {m: 0.9 for m in range(5, 60)}})
    assert fired_at(r) == [["A", 5], ["A", 35]]


def test_the_threshold_keeps_false_alerts_within_the_budget():
    nights = []
    for n in (1, 2, 3, 4):
        r = rows({"A": {10: 0.9}, "B": {10: 0.5}, "C": {10: 0.3}}, amber_soon={"A": {10: 1.0}})
        nights.append(r.assign(night_id=n))
    r = pd.concat(nights, ignore_index=True)
    s = r["score"].to_numpy()
    assert 0.5 < alerts.tune(r, s, budget=0) <= 0.9    # only the true alerts
    assert 0.3 < alerts.tune(r, s, budget=1) <= 0.5    # plus B, one false alert a night
    assert alerts.tune(r, s, budget=2) <= 0.3          # plus C
    assert alerts.false_per_night(alerts.fire(r, s, alerts.tune(r, s, budget=1)), 4) == 1


def test_the_tuner_finds_thresholds_in_the_top_tail_of_the_scores():
    """Run 20261212-232027: the alarm's useful thresholds sat in the top 0.1% of its scores, and a
    grid of 1,001 quantiles jumped from too many false alerts straight to an almost silent alarm.
    Here 60 quiet zones bury three scored ones (0.08% of the rows): the tuner must still find B."""
    quiet = {f"Q{i:02d}": {} for i in range(60)}
    nights = []
    for n in (1, 2, 3, 4):
        r = rows({"A": {10: 0.9}, "B": {10: 0.5}, "C": {10: 0.3}, **quiet}, amber_soon={"A": {10: 1.0}})
        nights.append(r.assign(night_id=n))
    r = pd.concat(nights, ignore_index=True)
    assert 0.3 < alerts.tune(r, r["score"].to_numpy(), budget=1) <= 0.5   # A and B; the quantile grid gave 0.9


def test_eta_is_the_first_horizon_reaching_amber():
    got = alerts.eta({10: np.array([3, 4.5, 3]), 20: np.array([4.2, 5, 3]), 30: np.array([5, 5, 3.9])})
    assert got[:2].tolist() == [20, 10] and np.isnan(got[2])


def test_an_episode_is_caught_only_by_an_alert_up_to_30_min_before_it():
    eps = pd.DataFrame({"night_id": [1, 1, 1], "zone_id": ["A", "B", "C"], "start": [40, 40, 40],
                        "from_green": [True, False, True]})
    al = pd.DataFrame({"night_id": 1, "zone_id": ["A", "A", "B", "C"], "t_min": [15, 30, 5, 40],
                       "amber_soon": [1.0, 1.0, 0.0, 1.0]})
    assert evaluate.match(al, eps).tolist()[0] == 25 and evaluate.match(al, eps).isna().tolist()[1:] == [True, True]
    m = evaluate.alert_metrics(al, eps, nights=1)
    assert m["recall"] == pytest.approx(1 / 3) and m["recall_new"] == pytest.approx(1 / 2)
    assert m["false_per_night"] == 1 and m["precision"] == 0.75
    assert m["warning_median"] == 25 and m["warning_per_episode"] == pytest.approx(25 / 3)
    assert m["recall_10min"] == pytest.approx(1 / 3)          # A, warned 25 min ahead
    late = evaluate.alert_metrics(al.assign(t_min=[35, 39, 5, 40]), eps, nights=1)
    assert late["recall"] == pytest.approx(1 / 3) and late["recall_10min"] == 0   # caught 5 min ahead: too late to act


def test_episodes_skip_the_history_and_mark_new_hotspots():
    d = {**{t: 1.0 for t in range(100)}, 10: 4.5, **{t: 4.2 for t in (50, 51)}, **{t: 3.5 for t in range(60, 81)}, 80: 4.1}
    night = pd.DataFrame({"night_id": 1, "zone_id": "A", "t_min": range(100), "level": [d[t] for t in range(100)]})
    stage = night.assign(zone_id="S", density=6.0, level=np.nan)  # a full stage: not scored, never an episode
    eps = evaluate.episodes(pd.concat([night.assign(density=1.0), stage], ignore_index=True))
    assert eps[["zone_id", "start", "from_green"]].values.tolist() == [["A", 50, True], ["A", 80, False]]
    with pytest.raises(ValueError, match="hotspot level"):
        evaluate.episodes(night.drop(columns="level"))


def test_forecast_metrics_score_a_perfect_forecast_as_perfect():
    r = pd.DataFrame({"level": [1.0, 3.0, 4.5, 2.0], "y10": [1.0, 4.2, 5.0, 2.5]})
    m = evaluate.forecast_metrics(r, r["y10"].to_numpy(), 10)
    assert m["rmse"] == m["rmse_weighted"] == m["rmse_at_amber"] == 0 and m["ap_new"] == 1


@pytest.fixture
def fake_hack_data(tmp_path, monkeypatch):
    """HACK_DATA with 12 fake ordinary nights, a demo and a stress night; a map folder with zones."""
    (tmp_path / "nights").mkdir()
    ids = list(range(1, 15))
    for n in ids:
        fake_night(n, 90).to_parquet(night_path(n, tmp_path), index=False)
    fake_meta(ids, ["pool"] * 12 + ["demo", "stress"]).to_csv(tmp_path / "nights" / "nights.csv", index=False)
    (tmp_path / "nights" / "delivery.json").write_text(json.dumps({"label": "SIMULATED (fake test nights)"}))
    (tmp_path / "map").mkdir()
    fake_zones().to_csv(tmp_path / "map" / "zones.csv", index=False)
    monkeypatch.setenv("HACK_DATA", str(tmp_path))
    return tmp_path


def test_train_eval_runs_end_to_end_on_fake_nights(fake_hack_data, capsys):
    assert train_eval.main(["--quick", "--map", str(fake_hack_data / "map"), "--tag", "test"]) == 0
    run = next((fake_hack_data / "runs").iterdir())
    report = (run / "report.md").read_text(encoding="utf-8")
    assert "SIMULATED (fake test nights)" in report and ("**GO:**" in report or "**NO-GO:**" in report)
    al, er = pd.read_csv(run / "alerts.csv"), pd.read_csv(run / "errors.csv")
    assert sorted(al["method"]) == sorted(train_eval.METHODS) and len(er) == 9
    assert al["false_per_night"].notna().all() and len(list((run / "models" / "seed0").iterdir())) == 3
    cfg = json.loads((run / "config.json").read_text(encoding="utf-8"))
    assert cfg["seeds"] == [0] and "amber_soon" not in cfg["features"] and cfg["params"]["alerts"]["lead_min"] == 30
