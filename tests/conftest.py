import pytest

from ml.data import night_path
from tests.fakes import fake_meta, fake_night


@pytest.fixture
def fake_root(tmp_path, monkeypatch):
    """A HACK_DATA folder with two fake nights and nights.csv; HACK_DATA points at it."""
    (tmp_path / "nights").mkdir()
    for night_id in (1, 2):
        fake_night(night_id).to_parquet(night_path(night_id, tmp_path), index=False)
    fake_meta([1, 2]).to_csv(tmp_path / "nights" / "nights.csv", index=False)
    monkeypatch.setenv("HACK_DATA", str(tmp_path))
    return tmp_path
