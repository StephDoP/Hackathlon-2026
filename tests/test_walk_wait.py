"""walk_density and wait_min (D-019): the densest single walkway in a zone and the expected wait in a
queue. Short PedNStream runs on the final map (SIMULATED) and tiny fake deliveries."""
import numpy as np
import pandas as pd
import pytest

from ml.data import NIGHT_COLUMNS, OPTIONAL_COLUMNS
from tests.fakes import fake_meta, fake_night, fake_zones
from tests.test_check_data import IDS, MINUTES, SPLITS, run
from tests.test_m2_night import TPL, ZONES, rush
from twin import schedule, validate
from twin.night import run_night
from twin.zone_model import simulate as zone_model_night

needs_map = pytest.mark.skipif("walk_m" not in ZONES, reason="needs twin/map_zones.csv from the map adapter")
TYPE = ZONES.set_index("zone_id")["type"]


def recorded(beh) -> pd.DataFrame:
    df = beh.table()
    return df[df.t_min < beh.recorded].assign(type=lambda x: x.zone_id.map(TYPE))


@needs_map
def test_a_squeezed_walkway_shows_in_walk_density_but_not_in_the_zone_density():
    """The squeeze of test_m2_night (Sports lane narrowed to 0.5 m during a rush to the Arena): one
    walkway reaches amber, its large walkway zone doesn't, and walk_density shows it."""
    sc = rush(12, people=12000, minutes=15, nw_share=0.9, gate_per_min=1500)

    def hook(net, t, beh):
        net.links[(50, 49)].back_gate_width = 0.5
        beh(net, t)

    beh, _ = run_night(sc, ZONES, TPL, minutes=60, on_step=hook)
    df = recorded(beh)
    validate.check_table(beh.table(), sc, ZONES, engine="pednstream")
    assert list(beh.table().columns) == NIGHT_COLUMNS + OPTIONAL_COLUMNS
    assert (df.walk_density >= df.density).all()
    walk = df[df.type == "walkway"]
    assert ((walk.walk_density >= 4.0) & (walk.density < 4.0)).any()
    no_walkway = ~df.zone_id.isin({beh.L.zid[z] for z in beh.L.corridor_zone})
    assert (df.loc[no_walkway, "walk_density"] == df.loc[no_walkway, "density"]).all()


@needs_map
def test_wait_is_the_queue_over_the_rate_it_is_served():
    """Slow gates (200 people a minute) make a queue: its wait is queue / 200; at venues the wait
    is queue / service rate; walkways have no queue."""
    sc = rush(15, people=8000, minutes=20, gate_per_min=200)
    beh, _ = run_night(sc, ZONES, TPL, minutes=40)
    df = recorded(beh)
    gates = df[df.type == "entrance"]
    assert gates.wait_min.max() > 2                      # 60% of 400 a minute at a 200-a-minute gate: about 4 min by minute 20
    np.testing.assert_allclose(gates.wait_min, gates.queue / 200, atol=0.01)
    rate = dict(zip([beh.L.zid[z] for z in beh.L.venue_z], beh.L.rate))
    venues = df[df.zone_id.isin(rate)]
    np.testing.assert_allclose(venues.wait_min, venues.queue / venues.zone_id.map(rate), atol=0.02)  # queue is rounded
    assert (df.loc[df.type == "walkway", "wait_min"] == 0).all()


def test_zone_model_nights_keep_only_the_contract_columns():
    sc = schedule.randomise_night(3, 3, TPL, ZONES)
    assert list(zone_model_night(sc, ZONES).columns) == NIGHT_COLUMNS


@pytest.fixture
def delivery(tmp_path):
    """The fake delivery of test_check_data: 8 ordinary nights, a demo and a stress night."""
    folder = tmp_path / "inbox" / "d1"
    folder.mkdir(parents=True)
    for n in IDS:
        fake_night(n, MINUTES).to_parquet(folder / f"night_{n:04d}.parquet", index=False)
    fake_meta(IDS, SPLITS).to_csv(folder / "nights.csv", index=False)
    fake_zones().to_csv(tmp_path / "zones.csv", index=False)
    return folder, tmp_path / "zones.csv"


def with_optional(folder, change=lambda t: t, nights=None):
    """Add walk_density and wait_min to the fake delivery's tables (all, or the given nights)."""
    for path in sorted(folder.glob("night_*.parquet")):
        if nights and int(path.stem[-4:]) not in nights:
            continue
        t = pd.read_parquet(path)
        t = t.assign(walk_density=np.where(t.zone_id == "Z03", t.density + 3.0, t.density), wait_min=t.queue / 10)
        change(t).to_parquet(path, index=False)


def walkway_episodes(report: str) -> int:
    """The walkway row's episode count in the report's zone-type table."""
    row = next(line for line in report.splitlines() if line.startswith("walkway "))
    return int(row.split()[4])


def test_the_intake_check_judges_hotspots_like_ml(delivery, capsys):
    """A crowded single walkway (walk_density 3 above the zone density) makes walkway hotspots;
    the venue (a stage) is reported apart and never scored."""
    folder, zones = delivery
    assert run(folder, zones) == 0
    plain = capsys.readouterr().out
    assert "falls back to density" in plain and "Stage audiences (not scored, never hotspots)" in plain
    with_optional(folder)
    assert run(folder, zones) == 0
    out = capsys.readouterr().out
    assert "falls back" not in out and "Longest wait in a queue (wait_min), by zone type: bar" in out
    assert walkway_episodes(out) > walkway_episodes(plain)
    assert "\nvenue " not in out.split("By zone type")[1]   # no stage row in the scored table


@pytest.mark.parametrize("change, nights, message", [
    (lambda t: t.assign(walk_density=t.density - 0.5), None, "rows where walk_density is below density"),
    (lambda t: t.assign(wait_min=-1.0), None, "negative values in ['wait_min']"),
    (lambda t: t, {1, 2}, "missing values in ['walk_density', 'wait_min']"),
])
def test_bad_optional_columns_fail_clearly(delivery, capsys, change, nights, message):
    folder, zones = delivery
    with_optional(folder, change, nights)
    assert run(folder, zones) == 1
    out = capsys.readouterr().out
    assert "FORMAT: FAIL" in out and message in out
