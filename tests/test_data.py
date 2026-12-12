import pandas as pd
import pytest

from ml import data
from tests.fakes import ZONES, fake_meta, fake_night


def test_load_nights_reads_every_night_sorted(fake_root):
    df = data.load_nights()
    assert set(df["night_id"]) == {1, 2}
    assert set(data.NIGHT_COLUMNS) <= set(df.columns)
    assert len(df) == 2 * len(ZONES) * 60
    assert df.equals(df.sort_values(data.KEYS, ignore_index=True))


def test_load_nights_subset_and_explicit_root(fake_root, monkeypatch, tmp_path_factory):
    monkeypatch.setenv("HACK_DATA", str(tmp_path_factory.mktemp("empty")))
    df = data.load_nights([2], root=fake_root)
    assert set(df["night_id"]) == {2}


def test_load_nights_without_files_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        data.load_nights(root=tmp_path)


def test_load_nights_drops_hidden_columns(fake_root):
    night = fake_night(3).assign(hidden_choice_beta=1.0)
    night.to_parquet(data.night_path(3, fake_root), index=False)
    assert not any(c.startswith("hidden_") for c in data.load_nights([3]).columns)


@pytest.mark.parametrize("break_it, message", [
    (lambda df: df.drop(columns="queue"), "missing columns"),
    (lambda df: pd.concat([df, df.head(1)]), "duplicate"),
    (lambda df: df[df["t_min"] != 30], "missing minutes"),
])
def test_check_night_table_rejects_bad_tables(break_it, message):
    with pytest.raises(ValueError, match=message):
        data.check_night_table(break_it(fake_night(1)))


def test_load_meta_hides_behaviour_settings(fake_root):
    assert not any(c.startswith("hidden_") for c in data.load_meta().columns)
    assert "hidden_choice_beta" in data.load_meta(include_hidden=True).columns


@pytest.mark.parametrize("n, sizes", [(100, (70, 15, 15)), (500, (350, 75, 75))])
def test_split_nights_fractions(n, sizes):
    split = data.split_nights(range(1, n + 1), seed=0, fractions=(0.70, 0.15, 0.15))
    assert sorted(split) == list(range(1, n + 1))
    counts = pd.Series(split).value_counts()
    assert tuple(counts[name] for name in data.SPLITS) == sizes


def test_split_nights_is_seeded():
    ids = range(1, 41)
    assert data.split_nights(ids, seed=0) == data.split_nights(reversed(ids), seed=0)
    assert data.split_nights(ids, seed=0) != data.split_nights(ids, seed=1)


def test_split_ids_keeps_demo_and_stress_nights():
    meta = fake_meta(range(1, 23), splits=["demo", "stress"] + ["pool"] * 20)
    for seed in range(5):
        ids = data.split_ids(meta, seed)
        assert ids["demo"] == [1] and ids["stress"] == [2]
        assert sorted(sum((ids[s] for s in data.SPLITS), [])) == list(range(3, 23))


@pytest.mark.parametrize("t_min, expected", [(0, "18:00"), (359, "23:59"), (360, "00:00"), (570, "03:30")])
def test_clock(t_min, expected):
    assert data.clock(t_min) == expected
