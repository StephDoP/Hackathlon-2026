"""M2: roll-outs and deals in the twin (twin/rollout.py, twin/deals.py). SIMULATED.

One ordinary night saved at 19:00 (a short run, about 5 s) and replayed for 20 minutes.
"""
from types import SimpleNamespace

import numpy as np
import pytest

import params
from twin import deals, rollout, schedule

TPL = schedule.load_template()
ZONES = schedule.load_zones()
pytestmark = pytest.mark.skipif("walk_m" not in ZONES, reason="needs twin/map_zones.csv from the map adapter")
M0, MIN = 60, 20


@pytest.fixture(scope="module")
def snap():
    np.random.seed(5)
    sc = schedule.randomise_night(5, 5, TPL, ZONES)
    return rollout.snapshots(sc, ZONES, TPL, [M0])[M0]


def test_two_replays_of_a_snapshot_are_identical(snap):
    a, b = rollout.replay(snap, MIN), rollout.replay(snap, MIN)
    np.testing.assert_array_equal(a.out["people"], b.out["people"])
    c, d = rollout.replay(snap, MIN, seed=3), rollout.replay(snap, MIN, seed=3)
    np.testing.assert_array_equal(c.out["people"], d.out["people"])
    assert a.recorded == M0 + MIN
    assert np.abs(a.residual[M0:M0 + MIN]).max() < 0.5          # people are conserved in a replay
    assert snap.beh.recorded == M0 - 1 and not snap.beh.deals    # the snapshot itself is untouched


def test_a_go_deal_draws_people_to_its_spot(snap):
    """The quietest food court, announced to people leaving every venue: more people there than
    without the deal, more with a higher appeal, and none of the deal's items beyond its cap."""
    L = snap.beh.L
    cat = deals.load_deals()
    d = cat.loc["D05"].copy()
    d["cap"] = np.inf
    spot = deals.spot(d, snap.beh, M0, hotspot_z=-1, source_z=None)
    assert L.types[spot] in d["spot_types"].split("|")
    everyone = set(L.venues) | set(L.gates)
    base = rollout.replay(snap, MIN, seed=1)
    at_spot = {lv: rollout.replay(snap, MIN, deals.change(d, lv, M0, spot, everyone), seed=1).out["people"][spot, M0 + 10:M0 + MIN].mean()
               for lv in ("low", "high")}
    without = base.out["people"][spot, M0 + 10:M0 + MIN].mean()
    assert without < at_spot["low"] < at_spot["high"]
    d["cap"] = 5.0                       # early in the night few people come: a small cap runs out
    capped = rollout.replay(snap, MIN, deals.change(d, "high", M0, spot, everyone), seed=1)
    assert capped.deals[0]["claimed"] >= 5                                     # it ran out ...
    assert capped.out["people"][spot, M0 + 10:M0 + MIN].mean() < at_spot["high"]   # ... and drew fewer


def test_a_stay_deal_lowers_the_chance_of_leaving():
    beh = SimpleNamespace(util_per_walk_min=0.2)
    from twin.night import Behaviour
    p = np.array([0.12, 0.12, 0.5])
    d = {"venue_k": 0, "bonus_min": 5.0, "reach": 1.0}
    q = Behaviour._stay(beh, p, d)
    b = np.exp(-1.0)
    assert q[0] == pytest.approx(0.12 * b / (0.12 * b + 0.88)) and q[1] == 0.12 and q[2] == 0.5
    assert Behaviour._stay(beh, p, {**d, "reach": 0.0})[0] == pytest.approx(0.12)


def test_people_over_the_amber_limit_d019():
    """D-019: only scored zones count (Z03, the Arena, is a stage: never a hotspot). Cutting the
    people over amber on Berăria approach (Z16) from 500 to 200 a minute while the Market food
    court (Z09) is pushed over amber (walk_density 4.2, 100 people over) gives a cut of
    10 x (300 - 100); Z09 is a new hotspot and Z16's peak is its walk_density."""
    mins = 10
    area = np.array([3813.68, 9888.05, 168.19])
    zid = ["Z16", "Z03", "Z09"]
    def beh(over_16, walk_9, over_9):
        out = {"people": np.tile([[3000.0], [50000.0], [500.0]], mins), "wait_min": np.zeros((3, mins)),
               "walk_density": np.tile([[4.6], [5.0], [walk_9]], mins),
               "over_amber": np.tile([[over_16], [1000.0], [over_9]], mins)}
        return SimpleNamespace(out=out, L=SimpleNamespace(area=area, zid=zid), recorded=mins)
    c = rollout.compare(beh(500.0, 3.5, 0.0), beh(200.0, 4.2, 100.0), 0, mins, 0)
    assert c["over_pm_base"] == 5000 and c["over_pm_deal"] == 3000      # the Arena's 1,000 never counts
    assert c["over_pm_cut"] == 2000 and c["zone_over_pm_deal"] == 2000
    assert c["peak_base"] == pytest.approx(4.6) and c["amber_min_base"] == mins
    assert c["new_hot"] == "Z09"


def test_over_amber_agrees_with_the_d019_level(snap):
    """In a real replay: people are over the amber limit only in scored zone-minutes whose
    D-019 level is at amber or above (same rule, two views of it)."""
    amber = params.load().density.amber
    b = rollout.replay(snap, MIN, seed=2)
    level = rollout.levels(b, M0, MIN)
    over = b.out["over_amber"][:, M0:M0 + MIN] * rollout.scored(b)[:, None]
    assert (over >= 0).all()
    assert (np.nan_to_num(level)[over > 0] >= amber - 1e-6).all()


def test_the_catalogue():
    cat = deals.load_deals()
    assert set(cat["kind"]) <= {"go", "stay"}
    for lv in deals.LEVELS:
        assert (cat[f"appeal_{lv}_min"] > 0).all()
    assert np.isinf(cat.loc["D04", "cap"]) and cat.loc["D01", "cap"] == 150
    assert not deals.possible(cat.loc["D06"], schedule.to_min("23:00")) and deals.possible(cat.loc["D06"], schedule.to_min("01:00"))
