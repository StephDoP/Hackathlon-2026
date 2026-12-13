"""scripts/check_data.py, ml/episodes.py and ml/zones.py: the intake check of a delivery of nights.
All nights here are tiny fakes (SIMULATED random values)."""
import pandas as pd
import pytest

from ml import data
from ml.episodes import amber_episodes
from ml.zones import load_zones
from scripts import check_data
from tests.fakes import fake_meta, fake_night, fake_zones

MINUTES = 570  # params.txt [night]: 18:00 to 03:30
IDS = list(range(1, 11))
SPLITS = ["pool"] * 8 + ["demo", "stress"]


@pytest.fixture
def delivery(tmp_path):
    """An inbox delivery of 8 ordinary nights, a demo and a stress night, and its zones.csv."""
    folder = tmp_path / "inbox" / "d1"
    folder.mkdir(parents=True)
    for n in IDS:
        fake_night(n, MINUTES).to_parquet(folder / f"night_{n:04d}.parquet", index=False)
    fake_meta(IDS, SPLITS).to_csv(folder / "nights.csv", index=False)
    zones = tmp_path / "zones.csv"
    fake_zones().to_csv(zones, index=False)
    return folder, zones


def run(folder, zones, *extra):
    return check_data.main([str(folder), "--zones", str(zones), *extra])


def break_night(folder, change):
    path = folder / "night_0003.parquet"
    change(pd.read_parquet(path)).to_parquet(path, index=False)


def test_a_good_delivery_passes_and_reports(delivery, capsys):
    folder, zones = delivery
    assert run(folder, zones) == 0
    out = capsys.readouterr().out
    assert "FORMAT: PASS (10 nights" in out and "By zone type" in out
    assert "Test nights' amber episodes for split seeds 0 to 4" in out
    assert (folder / "quality_report.md").exists()


@pytest.mark.parametrize("change, message", [
    (lambda t: t.drop(columns="queue"), "missing columns: ['queue']"),
    (lambda t: t.replace({"zone_id": {"Z03": "Z99"}}), "unknown zone ids (not in zones.csv): ['Z99']"),
    (lambda t: t[~((t.zone_id == "Z02") & (t.t_min == 30))], "lack some of minutes 0 to 569"),
    (lambda t: t.assign(density=t.density * 1.05), "density isn't people / area_m2"),
    (lambda t: t.assign(people=-t.people, density=-t.density), "negative values"),
    (lambda t: t.assign(queue=float("nan")), "missing values in ['queue']"),
])
def test_broken_tables_fail_clearly(delivery, capsys, change, message):
    folder, zones = delivery
    break_night(folder, change)
    assert run(folder, zones) == 1
    out = capsys.readouterr().out
    assert "FORMAT: FAIL" in out and message in out


@pytest.mark.parametrize("change, message", [
    (lambda m: m.assign(split=m.split.replace("stress", "pool")), "exactly one stress night, has 0"),
    (lambda m: m.drop(columns=["hidden_choice_beta", "hidden_bar_need"]), "no hidden_* columns"),
    (lambda m: m[m.night_id != 4], "tables missing from nights.csv: [4]"),
    (lambda m: m.drop(columns="seed"), "nights.csv is missing columns: ['seed']"),
])
def test_a_broken_nights_csv_fails_clearly(delivery, capsys, change, message):
    folder, zones = delivery
    change(pd.read_csv(folder / "nights.csv")).to_csv(folder / "nights.csv", index=False)
    assert run(folder, zones) == 1
    assert message in capsys.readouterr().out


def test_accept_copies_once_and_overwrite_moves_the_old_delivery_aside(delivery, tmp_path, monkeypatch):
    folder, zones = delivery
    monkeypatch.setenv("HACK_DATA", str(tmp_path / "hd"))
    assert run(folder, zones, "--accept") == 0
    dest = tmp_path / "hd" / "nights"
    assert len(list(dest.glob("night_*.parquet"))) == 10 and (dest / "delivery.json").exists()
    (dest / "lineups.csv").write_text("an old delivery's file\n")
    with pytest.raises(SystemExit, match="--overwrite"):
        run(folder, zones, "--accept")
    assert run(folder, zones, "--accept", "--overwrite") == 0
    assert data.load_nights(root=tmp_path / "hd")["night_id"].nunique() == 10
    assert not (dest / "lineups.csv").exists()  # nothing of the old delivery mixes in
    aside = list((tmp_path / "hd").glob("nights_replaced_*"))
    assert len(aside) == 1 and (aside[0] / "lineups.csv").exists()


def test_a_misnamed_night_table_is_refused(delivery, capsys):
    folder, zones = delivery
    (folder / "night_0003.parquet").rename(folder / "night_3.parquet")
    assert run(folder, zones) == 1
    out = capsys.readouterr().out
    assert "night_3.parquet: night tables are named like night_0001.parquet" in out
    assert "nights.csv lists nights without a table: [3]" in out


def test_a_failing_delivery_is_not_accepted(delivery, tmp_path, monkeypatch):
    folder, zones = delivery
    monkeypatch.setenv("HACK_DATA", str(tmp_path / "hd"))
    break_night(folder, lambda t: t.drop(columns="queue"))
    assert run(folder, zones, "--accept") == 1
    assert not (tmp_path / "hd" / "nights").exists()


def series(densities, zone="Z01", night=1):
    return pd.DataFrame({"night_id": night, "zone_id": zone, "t_min": range(len(densities)),
                         "density": densities})


def test_a_short_dip_stays_in_one_episode():
    eps = amber_episodes(series([0, 4, 4.5] + [3] * 9 + [4.2, 0]))
    assert eps[["start", "end", "minutes_above"]].values.tolist() == [[1, 12, 3]]
    assert eps["peak"].iloc[0] == 4.5


def test_ten_minutes_below_amber_end_an_episode():
    eps = amber_episodes(series([4] + [3] * 10 + [4]))
    assert eps[["start", "end"]].values.tolist() == [[0, 0], [11, 11]]


def test_episodes_never_join_across_zones_or_nights():
    df = pd.concat([series([4, 4], "Z01", 1), series([4, 4], "Z02", 1), series([4, 4], "Z01", 2)])
    assert len(amber_episodes(df)) == 3
    assert amber_episodes(series([1, 2, 3.99])).empty


def test_new_hotspots_are_counted_by_the_level_20_min_before():
    df = pd.concat([series([1.0] * 25 + [4.0] + [3.5] * 24 + [4.0]), series([4.0], "Z02")])
    df = df.assign(level=df["density"])
    eps = amber_episodes(df, column="level")  # Z01 at 25 (from 1.0) and 50 (from 3.5); Z02 at minute 0
    assert check_data.new_hotspot_counts(df, eps) == {"green": 1, "not green": 1, "too early": 1}


def test_zones_csv_mistakes_are_refused(tmp_path):
    path = tmp_path / "zones.csv"
    pd.concat([fake_zones(), fake_zones().head(1)]).to_csv(path, index=False)
    with pytest.raises(ValueError, match=r"repeats zone ids: \['Z01'\]"):
        load_zones(path)
    fake_zones().assign(area_m2=0).to_csv(path, index=False)
    with pytest.raises(ValueError, match="area_m2 must be above 0"):
        load_zones(path)


def test_the_final_map_zones_load():
    zones = load_zones()
    assert len(zones) == 30 and zones["area_m2"].gt(0).all()
