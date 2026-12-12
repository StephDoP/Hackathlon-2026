"""M2: one night on PedNStream (twin/night.py, D-015). SIMULATED.

Short runs (60 to 90 simulated minutes) on the final map in contracts/, with an early rush so
that a lot happens: a full night takes about 30 s and runs in scripts/make_nights.py instead.
"""
import copy

import numpy as np
import pandas as pd
import pytest

from ml.data import check_night_table
from twin import schedule, validate
from twin.night import FROZEN_MIN, STEPS_PER_MIN, quality, run_night
from twin.schedule import N_MIN

TPL = schedule.load_template()
ZONES = schedule.load_zones()
pytestmark = pytest.mark.skipif("walk_m" not in ZONES, reason="needs twin/map_zones.csv from the map adapter")


def rush(seed: int, people: int, minutes: int, nw_share: float = 0.6, gate_per_min: float | None = None,
         arena_from: int = 0) -> schedule.Scenario:
    """A night whose arrivals all come in the first `minutes`, with a top act on the Arena early on."""
    sc = schedule.randomise_night(seed, seed, TPL, ZONES)
    z = schedule.zone_ids_by_name(ZONES, ["Entrance NW", "Entrance SE", "Arena"])
    per_min = np.full(minutes, people // minutes)
    per_min[: people % minutes] += 1
    nw = np.floor(per_min * nw_share).astype(int)
    t = np.arange(N_MIN)
    rows = []
    for zone, counts in ((z["Entrance NW"], nw), (z["Entrance SE"], per_min - nw)):
        a = np.zeros(N_MIN, dtype=int)
        a[:minutes] = counts
        rows.append(pd.DataFrame({"night_id": sc.night_id, "t_min": t, "clock": [schedule.clock(m) for m in t],
                                  "entrance_zone_id": zone, "arrivals": a}))
    sc.arrivals = pd.concat(rows, ignore_index=True)
    sc.hidden["hidden_attendance_actual"] = people
    top = sc.lineup.index[sc.lineup.zone_id == z["Arena"]][0]
    sc.lineup.loc[top, ["start_min", "end_min", "impact"]] = [arena_from, arena_from + 60, 1.0]
    if gate_per_min:
        sc.gate_capacity = {k: gate_per_min for k in sc.gate_capacity}
    return sc


def test_people_are_conserved_every_minute():
    sc = rush(11, people=9000, minutes=20)
    beh, net = run_night(sc, ZONES, TPL, minutes=90)
    m = beh.recorded
    assert m == 90
    assert np.abs(beh.residual[:m]).max() < 0.5        # entered = left + on walkways + inside + at doors
    last = STEPS_PER_MIN * 90 - 1
    entered = sum(net.nodes[g].virtual_incoming_link.cumulative_outflow[last] for g in beh.L.gates)
    queueing = sum(net.nodes[g].backlog_series[last] for g in beh.L.gates)
    assert entered + queueing == pytest.approx(9000)    # everyone who arrived entered or still queues
    assert beh.stock.sum() > 1000                        # and many of them are at venues
    q = quality(beh)
    assert q["frozen_walkway_min"] == -1 and q["frozen_walkway"] == ""     # nothing froze
    assert q["people_on_walkways_at_end"] > 0


def test_a_squeeze_makes_a_walkway_amber():
    """A rush to the Arena with one walkway on its main route narrowed to 0.5 m (Sports lane,
    50 -> 49, as if a stand blocked it): the walkway before it reaches amber (4 people/m2 or more,
    both directions together) and the jam shows in the gridlock report."""
    sc = rush(12, people=12000, minutes=15, nw_share=0.9, gate_per_min=1500)
    worst = []

    def hook(net, t, beh):
        net.links[(50, 49)].back_gate_width = 0.5
        beh(net, t)
        worst.append(beh._corridor_density(net, t - 1).max())

    beh, _ = run_night(sc, ZONES, TPL, minutes=60, on_step=hook)
    assert max(worst) >= 4.0
    assert beh.jammed.max() > 0
    assert np.abs(beh.residual[:beh.recorded]).max() < 0.5


def test_same_seed_same_night():
    a, _ = run_night(rush(13, 6000, 20), ZONES, TPL, minutes=60)
    b, _ = run_night(rush(13, 6000, 20), ZONES, TPL, minutes=60)
    pd.testing.assert_frame_equal(a.table(), b.table())
    c, _ = run_night(rush(14, 6000, 20), ZONES, TPL, minutes=60)
    assert not a.table()["people"].equals(c.table()["people"])


def test_the_night_table_passes_the_contract_checks():
    sc = rush(15, 8000, 20)
    beh, _ = run_night(sc, ZONES, TPL, minutes=60)
    df = beh.table()
    check_night_table(df)
    validate.check_table(df, sc, ZONES, engine="pednstream")
    stages = df[df.zone_id.isin(sc.lineup.zone_id)]
    assert stages.stage_on.notna().all()


def test_a_rollout_repeats_the_next_30_minutes():
    """copy.deepcopy of the network and the behaviour, plus numpy's random state, at minute 30.
    Two copies replay the next 30 minutes exactly alike, so a roll-out's "with" and "without"
    differ only by the fix. A copy follows the night itself closely but not to the last person:
    after copying, the engine's turning fractions differ by about 1e-16 (summation order), and
    rounding to whole people turns that into a few people here and there (reported to M1)."""
    t0, steps = STEPS_PER_MIN * 30 + 1, STEPS_PER_MIN * 30
    saved = {}

    def hook(net, t, beh):
        if t == t0:
            saved["state"] = np.random.get_state()
            saved["copies"] = [(copy.deepcopy(net), copy.deepcopy(beh)) for _ in range(2)]
        beh(net, t)

    beh, net = run_night(rush(16, 8000, 25), ZONES, TPL, minutes=70, on_step=hook)
    for branch, bbeh in saved["copies"]:
        np.random.set_state(saved["state"])
        for s in range(t0, t0 + steps):
            bbeh(branch, s)
            branch.network_loading(s)
    (na, ba), (nb, bb) = saved["copies"]
    window = slice(t0, t0 + steps)
    for key in net.links:
        np.testing.assert_array_equal(na.links[key].num_pedestrians[window], nb.links[key].num_pedestrians[window])
    np.testing.assert_array_equal(ba.out["people"][:, 30:59], bb.out["people"][:, 30:59])
    assert np.abs(ba.residual[30:59]).max() < 0.5
    total_copy, total_night = ba.out["people"][:, 30:59].sum(axis=0), beh.out["people"][:, 30:59].sum(axis=0)
    assert np.abs(total_copy - total_night).max() <= 0.01 * total_night.max()


def test_a_frozen_walkway_is_reported():
    """Keep the Arena's door shut (sink 0 every step): the queue on its access walkway holds people
    and lets nobody out, so after FROZEN_MIN minutes it is reported as frozen."""
    sc = rush(17, people=8000, minutes=20)

    def hook(net, t, beh):
        beh(net, t)
        net.nodes[2].sink_per_step = 0.0

    beh, net = run_night(sc, ZONES, TPL, minutes=45, on_step=hook)
    q = quality(beh)
    u, v = beh.L.access[2][1], 2
    assert q["frozen_walkway"] == f"{u}->{v}"
    assert FROZEN_MIN <= q["frozen_walkway_min"] < 45
