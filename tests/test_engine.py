"""Tests for our changes to PedNStream and its workshop (change log: third_party/README.md)."""
import copy

import matplotlib

matplotlib.use("Agg")   # the workshop imports pyplot; tests open no windows

import numpy as np
import pytest
import yaml
from pednstream.utils.network_env_generator import NetworkEnvGenerator
from pednstream_workshop.tools import make_network, run, switch

# A small festival site: gates 0 and 1 (entrances and exits) and venues 2 to 5, all of which
# people walk to and leave from, joined through junctions 6 and 7. Corridors are 60 to 85 m.
SITE = dict(
    corridors="0-6 1-7 6-7 6-2 6-3 7-4 7-5",
    positions={0: (0, 0), 1: (200, 0), 2: (0, 60), 3: (60, 60), 4: (140, 60), 5: (200, 60),
               6: (60, 0), 7: (140, 0)},
    origins=[0, 1, 2, 3, 4, 5],
    destinations=[0, 1, 2, 3, 4, 5],
)
GATES, VENUES = (0, 1), (2, 3, 4, 5)


def build(tmp_path, **kw):
    """The site written with the W2 options (10 minutes = 60 steps); returns (folder, YAML)."""
    args = {**SITE, "demand": "zero", "short_links": "error", "minutes": 10,
            "folder": tmp_path / "site", **kw}
    folder = make_network(**args)
    with open(folder / "sim_params.yaml") as f:
        return folder, yaml.safe_load(f)


def gate_run(folder, per_step=3.0):
    """60 steps with `per_step` people arriving at each gate during the first 30 steps."""
    return run(network_dir=folder, arrivals={g: np.full(30, per_step) for g in GATES})


# --- W2: make_network() for a festival site -----------------------------------------------
def test_venues_are_origins_and_destinations(tmp_path):
    _, cfg = build(tmp_path)
    nodes = SITE["origins"]
    assert set(cfg["od_flows"]) == {f"{o}_{d}" for o in nodes for d in nodes if o != d}
    assert len(cfg["od_flows"]) == 6 * 5


def test_site_runs_and_people_reach_the_venues(tmp_path):
    folder, _ = build(tmp_path)
    res = gate_run(folder)
    net, last = res.network, res.steps - 1
    entered = sum(net.nodes[g].virtual_incoming_link.cumulative_outflow[last] for g in GATES)
    at_venues = sum(net.nodes[v].virtual_outgoing_link.cumulative_inflow[last] for v in VENUES)
    assert res.steps == 60
    assert entered == 2 * 30 * 3
    assert 0 < at_venues < entered
    for v in VENUES:   # venues send nobody of their own
        assert net.nodes[v].virtual_incoming_link.cumulative_outflow[last] == 0


def test_zero_demand_writes_no_arrivals(tmp_path):
    folder, cfg = build(tmp_path)
    assert all(d == {"pattern": "constant", "base_lambda": 0} for d in cfg["demand"].values())
    net = NetworkEnvGenerator().create_network(str(folder), verbose=False)
    assert not any(net.nodes[o].demand.any() for o in SITE["origins"])


@pytest.mark.parametrize("demand, reseeds", [("zero", False), ("single_peak", True)])
def test_only_the_rush_reseeds_numpy(tmp_path, demand, reseeds):
    """The rush pattern reseeds numpy's global generator with the network's seed while the
    network is built; zero demand doesn't, so the caller's seed rules the run."""
    def draw_after_build(network_seed):
        folder, _ = build(tmp_path, demand=demand, seed=network_seed, folder=tmp_path / f"s{network_seed}")
        np.random.seed(7)
        NetworkEnvGenerator().create_network(str(folder), verbose=False)
        return np.random.random()

    assert (draw_after_build(1) != draw_after_build(2)) == reseeds


def test_lengths_replace_the_straight_line(tmp_path):
    _, cfg = build(tmp_path, lengths={"6-2": 95.5})
    assert cfg["links"]["2_6"]["length"] == 95.5
    assert cfg["links"]["0_6"]["length"] == 60.0


@pytest.mark.parametrize("lengths, message", [
    ({"2-3": 40}, "lengths: there is no corridor 2-3"),
    ({"6-2": 0}, "needs a length above 0 m"),
])
def test_bad_lengths_raise(tmp_path, lengths, message):
    with pytest.raises(ValueError, match=message):
        build(tmp_path, lengths=lengths)


def test_short_links_raise_and_list_every_one(tmp_path):
    expected = (r"2 corridor\(s\) shorter than one step of walking \(1\.1 m/s x 10 s = 11 m\): "
                r"2-6 \(6 m\), 4-7 \(10\.9 m\)")
    with pytest.raises(ValueError, match=expected):
        build(tmp_path, lengths={"6-2": 6, "4-7": 10.9})
    build(tmp_path, lengths={"6-2": 11})   # exactly one step is fine


@pytest.mark.parametrize("option", [{"demand": "poisson"}, {"short_links": "clip"}])
def test_unknown_options_raise(tmp_path, option):
    with pytest.raises(ValueError, match="must be"):
        build(tmp_path, **option)


def test_seed_makes_runs_repeatable(tmp_path):
    def densities(seed, name):
        folder, _ = build(tmp_path, seed=seed, widths={"6-7": 1}, folder=tmp_path / name)
        res = gate_run(folder, per_step=20.0)
        return np.stack([link.density for link in res.network.links.values() if hasattr(link, "density")])

    first = densities(1, "a")
    assert np.array_equal(first, densities(1, "b"))
    assert not np.array_equal(first, densities(2, "c"))


def test_settings_dicts_cannot_bypass_arguments(tmp_path):
    with pytest.raises(ValueError, match="own argument"):
        build(tmp_path, link_defaults={"free_flow_speed": 1.5})


def test_defaults_write_the_upstream_file(tmp_path):
    folder = make_network("0-2 1-2 2-3", {0: (0, 0), 1: (100, 0), 2: (50, 0), 3: (50, 3)},
                          [0, 1], [3], folder=tmp_path / "upstream")
    text = (folder / "sim_params.yaml").read_text()
    cfg = yaml.safe_load(text)
    rush = {"pattern": "single_peak", "base_lambda": 5, "peak_lambda": 30, "peak_position": 0.3}
    assert cfg["links"]["2_3"]["length"] == 5.0   # a 3 m corridor is lifted to 5 m
    assert cfg["simulation"]["seed"] == 42
    assert cfg["demand"] == {"origin_0": rush, "origin_1": rush}
    assert cfg["od_flows"] == {"0_3": 1, "1_3": 1}
    assert "&id" not in text   # no YAML anchors


# --- P1: queues at origins (simulation.origin_queue) ----------------------------------------
def narrow_gate(tmp_path, queue):
    """Gate 0 whose first walkway is 0.5 m wide, then destination 2; 2,000 people in 50 steps."""
    folder = make_network("0-1 1-2", {0: (0, 0), 1: (60, 0), 2: (120, 0)}, [0], [2],
                          widths={"0-1": 0.5}, demand="zero", short_links="error",
                          origin_queue=queue, minutes=60, folder=tmp_path / f"gate_{queue}")
    return run(network_dir=folder, arrivals={0: np.full(50, 40.0)})


def test_without_the_queue_a_full_gate_drops_people(tmp_path):
    res = narrow_gate(tmp_path, queue=False)
    gate = res.network.nodes[0]
    assert gate.virtual_incoming_link.cumulative_outflow[res.steps - 1] < 1000   # upstream
    assert gate.backlog_series is None


def test_the_queue_keeps_everyone(tmp_path):
    res = narrow_gate(tmp_path, queue=True)
    net, steps = res.network, res.steps
    gate = net.nodes[0]
    entered = gate.virtual_incoming_link.cumulative_outflow[:steps]
    waiting = gate.backlog_series[:steps]
    arrived_so_far = np.concatenate([[0.0], np.cumsum(gate.demand)])[:steps]   # step t uses demand[t - 1]
    assert np.allclose(arrived_so_far, entered + waiting)   # nobody lost, at every step
    assert waiting.max() > 1000 and waiting[-1] == 0         # a long queue that empties
    assert net.nodes[2].virtual_outgoing_link.cumulative_inflow[steps - 1] == 2000


def test_the_queue_lets_a_trickle_out_of_a_junction(tmp_path):
    """A junction rounds each turn's flow down: 1 person a step split three ways is 0 per turn,
    so upstream loses all of them; with the queue they wait until a whole person can go."""
    def entered(queue):
        folder = make_network("0-1 1-2 1-3", {0: (0, 0), 1: (60, 0), 2: (120, 0), 3: (60, 60)},
                              [1], [0, 2, 3], demand="zero", short_links="error",
                              origin_queue=queue, minutes=20, folder=tmp_path / f"junction_{queue}")
        res = run(network_dir=folder, arrivals={1: np.full(60, 1.0)})
        return res.network.nodes[1].virtual_incoming_link.cumulative_outflow[res.steps - 1]

    assert entered(False) == 0 and entered(True) == 60


def test_demand_written_during_the_run_enters_on_time(tmp_path):
    """Check (d): the behaviour layer writes departures into node.demand while the night runs."""
    folder, _ = build(tmp_path, origin_queue=True)
    np.random.seed(0)
    net = NetworkEnvGenerator().create_network(str(folder), verbose=False)
    venue = net.nodes[3]
    for t in range(1, 30):
        if t == 10:
            venue.demand[20] += 25   # step t sends demand[t - 1], so these 25 leave at step 21
        net.network_loading(t)
    out = venue.virtual_incoming_link.outflow
    assert out[21] == 25 and out.sum() == 25


def test_the_queue_keeps_od_labels(tmp_path):
    folder, _ = build(tmp_path, origin_queue=True, widths={"0-6": 0.5})
    res = gate_run(folder, per_step=30.0)
    net, last = res.network, res.steps - 1
    entered = sum(net.nodes[o].virtual_incoming_link.cumulative_outflow[last] for o in SITE["origins"])
    assert net.nodes[0].backlog_series.max() > 0   # gate 0 queued
    assert net.od_tracker.unlabelled[last] == 0
    assert np.isclose(net.od_tracker.entered[last].sum(), entered)


# --- P2: service capacity (simulation.sink_capacity); P6: lone walkers leave -------------------
RUSH = np.tile([4.0, 3.0, 3.0, 4.0, 3.0, 3.0], 10)   # 20 a minute for 10 minutes = 200 people


def toilets(tmp_path, capacity, fix=True, minutes=70):
    """Gate 0, two 60 m walkways, toilets at node 2 serving `capacity` = {2: people per minute}."""
    return make_network("0-1 1-2", {0: (0, 0), 1: (60, 0), 2: (120, 0)}, [0], [2], demand="zero",
                        short_links="error", origin_queue=True, minutes=minutes, sink_capacity=capacity,
                        link_defaults={"release_lone_walkers": fix}, folder=tmp_path / f"toilets_{fix}")


def test_service_capacity_caps_the_rate_and_serves_everyone(tmp_path):
    np.random.seed(0)
    res = run(network_dir=toilets(tmp_path, {2: 4}), arrivals={0: RUSH})
    net, steps = res.network, res.steps
    served = net.nodes[2].virtual_outgoing_link.cumulative_inflow[:steps]
    assert (served[6:] - served[:-6]).max() <= 5      # 4 a minute, plus at most one saved person
    assert (served[60:] - served[:-60]).max() <= 41
    assert served[-1] == 200                          # everyone is served (needs P6 for the last one)
    assert net.links[(1, 2)].num_pedestrians[:steps].max() > 100   # the queue on the walkway in front
    assert net.od_tracker.arrived[steps - 1].sum() == 200


def test_a_venue_can_close_and_reopen_during_the_run(tmp_path):
    """The behaviour layer sets node.sink_per_step (people per step) while the night runs."""
    np.random.seed(0)
    net = NetworkEnvGenerator().create_network(str(toilets(tmp_path, {2: 30})), verbose=False)
    net.nodes[0].demand[:60] = RUSH
    venue = net.nodes[2]
    for t in range(1, 120):
        if t == 20:
            venue.sink_per_step = 0.0   # full: nobody gets in
        if t == 60:
            venue.sink_per_step = 5.0   # open again, 30 a minute
        net.network_loading(t)
    served = venue.virtual_outgoing_link.cumulative_inflow
    assert served[19] > 0 and served[59] == served[19] and served[119] == 200


@pytest.mark.parametrize("corridors, destinations, capacity, message", [
    ("0-1 1-2", [2], {1: 4}, "must be a destination with exactly one corridor"),
    ("0-1 1-2 2-3", [2, 3], {2: 4}, "must be a destination with exactly one corridor"),
    ("0-1 1-2", [2], {2: -1}, "negative rate"),
])
def test_sink_capacity_needs_a_leaf_destination(tmp_path, corridors, destinations, capacity, message):
    positions = {n: (60 * n, 0) for n in range(4) if str(n) in corridors}
    with pytest.raises(ValueError, match=message):
        make_network(corridors, positions, [0], destinations, demand="zero", sink_capacity=capacity,
                     folder=tmp_path / "bad")


@pytest.mark.parametrize("fix, arrived", [(False, 0), (True, 1)])
def test_a_lone_walker_arrives_only_with_p6(tmp_path, fix, arrived):
    np.random.seed(0)
    res = run(network_dir=toilets(tmp_path, None, fix=fix, minutes=30), arrivals={0: np.array([1.0])})
    assert res.network.nodes[2].virtual_outgoing_link.cumulative_inflow[res.steps - 1] == arrived


# --- W3: run(seed=, on_step=, gate_widths=); checks (a) to (c) of PLAN 1.1 --------------------
def chain(tmp_path, name, corridors="0-1 1-2", positions=None, destinations=(2,), minutes=30, **kw):
    """Gate 0 and leaf venues on 60 m walkways, with the settings the twin uses."""
    positions = positions or {0: (0, 0), 1: (60, 0), 2: (120, 0)}
    return make_network(corridors, positions, [0], list(destinations), demand="zero", short_links="error",
                        origin_queue=True, minutes=minutes, link_defaults={"release_lone_walkers": True},
                        folder=tmp_path / name, **kw)


def test_each_gate_gets_its_own_arrivals(tmp_path):
    """Check (a): arrivals per gate from an array; everyone enters on time."""
    folder, _ = build(tmp_path, origin_queue=True)
    plans = {0: np.tile([0.0, 2.0, 4.0, 6.0, 2.0], 6), 1: np.full(30, 2.0)}
    res = run(network_dir=folder, arrivals=plans, seed=1)
    for g, plan in plans.items():
        entered = res.network.nodes[g].virtual_incoming_link.cumulative_outflow
        assert np.array_equal(entered[1:31], np.cumsum(plan))   # step t sends arrivals[t - 1]


def test_od_weights_can_change_during_the_night(tmp_path):
    """Check (b): OD weights as arrays, or written by on_step, send people to another venue."""
    folder = chain(tmp_path, "od", "0-1 1-2 1-3", {0: (0, 0), 1: (60, 0), 2: (120, 0), 3: (60, 60)}, (2, 3))

    def arrived(**kw):
        res = run(network_dir=folder, arrivals={0: np.full(60, 3.0)}, seed=1, **kw)
        return [res.network.nodes[v].virtual_outgoing_link.cumulative_inflow[: res.steps] for v in (2, 3)]

    def flip(net, t):
        if t == 30:
            net.od_manager.od_flows[(0, 2)][t - 1:] = 0.0
            net.od_manager.od_flows[(0, 3)][t - 1:] = 1.0

    at2, at3 = arrived(od={"0_2": switch(1, 0, 30, 180), "0_3": switch(0, 1, 30, 180)})
    assert at3[30] == 0 and at2[-1] > 60 and at3[-1] > 60 and at2[-1] + at3[-1] == 180
    by_hook = arrived(od={"0_2": 1, "0_3": 0}, on_step=flip)
    assert np.array_equal(at2, by_hook[0]) and np.array_equal(at3, by_hook[1])


def test_a_copy_of_the_night_repeats_exactly(tmp_path):
    """Check (c): a roll-out copies the network in on_step; the same random state repeats the next
    30 minutes exactly, another state doesn't."""
    folder, _ = build(tmp_path, origin_queue=True, minutes=40, link_defaults={"release_lone_walkers": True})
    snap = {}

    def take(net, t):
        if t == 60:
            snap["same"], snap["other"] = copy.deepcopy(net), copy.deepcopy(net)
            snap["state"] = np.random.get_state()

    res = run(network_dir=folder, arrivals={g: np.full(120, 5.0) for g in GATES}, seed=3, on_step=take)

    def replay(branch):
        for t in range(60, 240):
            branch.network_loading(t)
        return np.stack([l.density[60:240] for l in branch.links.values() if hasattr(l, "density")])

    night = np.stack([l.density[60:240] for l in res.network.links.values() if hasattr(l, "density")])
    np.random.set_state(snap["state"])
    assert np.array_equal(night, replay(snap["same"]))
    np.random.seed(99)
    assert not np.array_equal(night, replay(snap["other"]))


def test_seed_rules_the_run_even_with_a_rush(tmp_path):
    """The rush pattern reseeds numpy while the network is built, so run(seed=) seeds again after.
    (Every node sends a rush here, so flows meet head-on and random draws shape the result.)"""
    folder, _ = build(tmp_path, demand="single_peak")

    def densities(seed):
        res = run(network_dir=folder, seed=seed)
        return np.stack([l.density for l in res.network.links.values() if hasattr(l, "density")])

    first = densities(1)
    assert np.array_equal(first, densities(1)) and not np.array_equal(first, densities(2))


def test_on_step_runs_before_every_step(tmp_path):
    folder, _ = build(tmp_path, origin_queue=True)
    seen = []

    def hook(net, t):
        seen.append(t)
        if t == 10:
            net.nodes[3].demand[t - 1] += 25   # step t sends demand[t - 1]: these leave now

    res = run(network_dir=folder, seed=1, on_step=hook)
    out = res.network.nodes[3].virtual_incoming_link.outflow
    assert seen == list(range(1, res.steps))
    assert out[10] == 25 and out.sum() == 25


def test_gate_widths_set_one_direction(tmp_path):
    folder = chain(tmp_path, "gate")
    rush = {0: np.full(20, 10.0)}
    res = run(network_dir=folder, arrivals=rush, seed=1, gate_widths={(0, 1): 0.5})
    net = res.network
    assert net.nodes[0].virtual_incoming_link.outflow.max() <= 11   # 0.5 m x 2 /m2 x 1.1 m/s x 10 s
    assert net.links[(0, 1)].back_gate_width == 0.5 and net.links[(1, 0)].back_gate_width == 3.0
    shut = np.where(np.arange(res.steps + 1) < 30, 0.0, 3.0)   # closed for the first 5 minutes
    entered = run(network_dir=folder, arrivals=rush, seed=1, gate_widths={"0-1": shut}
                  ).network.nodes[0].virtual_incoming_link.cumulative_outflow
    assert entered[29] == 0 and entered[30] > 0 and entered[res.steps - 1] == 200


def on_walkways(net):
    """People on every physical walkway, per step."""
    return sum(l.num_pedestrians for l in net.links.values() if hasattr(l, "num_pedestrians"))


# --- P7: junctions also send the people that rounding each turn down holds back -------------
@pytest.mark.parametrize("p7, stuck", [(False, True), (True, False)])
def test_the_last_people_get_through_junctions_only_with_p7(tmp_path, p7, stuck):
    folder, _ = build(tmp_path, origin_queue=True, minutes=30, release_turn_remainders=p7,
                      link_defaults={"release_lone_walkers": True})
    res = run(network_dir=folder, arrivals={g: np.full(30, 3.0) for g in GATES}, seed=0)
    assert (on_walkways(res.network)[res.steps - 1] > 0) == stuck   # 25 min after the last arrival


def test_p7_lets_a_venue_at_a_junction_send_a_trickle(tmp_path):
    """1 person a step split three ways: 0 of 60 leave upstream (see P1); with P7 all do, no queue needed."""
    folder = make_network("0-1 1-2 1-3", {0: (0, 0), 1: (60, 0), 2: (120, 0), 3: (60, 60)}, [1], [0, 2, 3],
                          demand="zero", short_links="error", minutes=20, release_turn_remainders=True,
                          folder=tmp_path / "trickle")
    res = run(network_dir=folder, arrivals={1: np.full(60, 1.0)}, seed=0)
    assert res.network.nodes[1].virtual_incoming_link.cumulative_outflow[res.steps - 1] == 60


def test_p7_keeps_the_turn_shares(tmp_path):
    folder = chain(tmp_path, "shares", "0-1 1-2 1-3", {0: (0, 0), 1: (60, 0), 2: (120, 0), 3: (60, 60)}, (2, 3),
                   minutes=110, release_turn_remainders=True)
    res = run(network_dir=folder, arrivals={0: np.full(600, 1.0)}, od={"0_2": 3, "0_3": 2}, seed=0)
    a2, a3 = (res.network.nodes[v].virtual_outgoing_link.cumulative_inflow[res.steps - 1] for v in (2, 3))
    assert a2 + a3 == 600 and abs(a2 / 600 - 0.6) < 0.02   # OD weights 3:2


def assert_conserved(res):
    """At every step, everyone who entered has arrived or is on a walkway, no walkway holds fewer
    than 0 people, and every person keeps an OD label."""
    net, steps = res.network, res.steps
    entered = sum(net.nodes[o].virtual_incoming_link.cumulative_outflow for o in SITE["origins"])
    arrived = sum(net.nodes[d].virtual_outgoing_link.cumulative_inflow for d in SITE["destinations"])
    assert np.allclose(entered[:steps], (arrived + on_walkways(net))[:steps])
    assert min(l.num_pedestrians.min() for l in net.links.values() if hasattr(l, "num_pedestrians")) >= 0
    assert net.od_tracker.unlabelled[steps - 1] == 0
    assert np.isclose(net.od_tracker.entered[steps - 1].sum(), entered[steps - 1])


def test_p7_conserves_people_and_od_labels(tmp_path):
    """A crowded junction (6-7 is 1 m wide)."""
    folder, _ = build(tmp_path, origin_queue=True, widths={"6-7": 1}, release_turn_remainders=True,
                      link_defaults={"release_lone_walkers": True})
    assert_conserved(run(network_dir=folder, arrivals={g: np.full(30, 20.0) for g in GATES}, seed=0))


@pytest.mark.parametrize("widths, message", [
    ({(0, 2): 1.0}, "there is no walkway 0-2"),
    ({(0, 1): np.ones(5)}, "need 181 values"),
    ({(0, 1): -1.0}, "can't be negative"),
])
def test_bad_gate_widths_raise(tmp_path, widths, message):
    with pytest.raises(ValueError, match=message):
        run(network_dir=chain(tmp_path, "bad"), gate_widths=widths)


# --- P8: the two directions share each walkway end by demand --------------------------------
def head_on(tmp_path, p8, per_step=40.0, steps=30, both=True):
    """A corridor 0-1-2-3 of three 60 m walkways, 3 m wide (an end carries 3 x 2 x 1.1 x 10 = 66
    people a step), with the settings the twin uses: `per_step` people a step for `steps` steps
    walk from end 0 to end 3 and, if `both`, as many from 3 to 0. One hour."""
    folder = make_network("0-1 1-2 2-3", {0: (0, 0), 1: (60, 0), 2: (120, 0), 3: (180, 0)}, [0, 3], [0, 3],
                          demand="zero", short_links="error", origin_queue=True, minutes=60,
                          link_defaults={"release_lone_walkers": True}, release_turn_remainders=True,
                          share_walkway_ends=p8, folder=tmp_path / f"head_on_{p8}_{both}")
    arrivals = {0: np.full(steps, per_step), **({3: np.full(steps, per_step)} if both else {})}
    return run(network_dir=folder, arrivals=arrivals, seed=1)


def arrived_at(res, nodes):
    return sum(res.network.nodes[d].virtual_outgoing_link.cumulative_inflow[res.steps - 1] for d in nodes)


@pytest.mark.parametrize("p8", [False, True])
def test_crowds_meeting_head_on_get_through_only_with_p8(tmp_path, p8):
    """Upstream, the way into a walkway gives way to everyone who wants out at that end, and the
    smoothing keeps the 0: 1,241 of 2,400 people are still on walkways 30 min after the last one
    entered. With P8 all 2,400 arrive."""
    res = head_on(tmp_path, p8)
    if p8:
        assert arrived_at(res, (0, 3)) == 2400
    else:
        assert on_walkways(res.network)[res.steps - 1] > 1000


def test_p8_never_passes_more_through_a_walkway_end_than_it_carries(tmp_path):
    """3,000 people each way: at every end and every step, the people coming out plus the people
    going in are at most 66, and everyone arrives (upstream's sending flow can leave a fraction
    of a person on a walkway)."""
    res = head_on(tmp_path, True, per_step=50.0, steps=60)
    links = {key: l for key, l in res.network.links.items() if hasattr(l, "num_pedestrians")}
    through = max((l.inflow + links[(v, u)].outflow).max() for (u, v), l in links.items())
    assert through <= 66 and arrived_at(res, (0, 3)) > 6000 - 1


def test_p8_changes_nothing_while_people_walk_one_way(tmp_path):
    off, on = (head_on(tmp_path, p8, both=False).network for p8 in (False, True))
    for key, link in off.links.items():
        if hasattr(link, "density"):
            assert np.array_equal(link.density, on.links[key].density)
            assert np.array_equal(link.inflow, on.links[key].inflow)


def test_p8_conserves_people_and_od_labels(tmp_path):
    """The crowded junction of the P7 test: 6-7 is 1 m wide and both gates send people across it."""
    folder, _ = build(tmp_path, origin_queue=True, widths={"6-7": 1}, release_turn_remainders=True,
                      share_walkway_ends=True, link_defaults={"release_lone_walkers": True})
    assert_conserved(run(network_dir=folder, arrivals={g: np.full(30, 20.0) for g in GATES}, seed=0))


# --- P9: departures and OD weights keep their fractions ---------------------------------------
def test_departures_and_od_weights_keep_fractions(tmp_path):
    """Venue 3 has no arrivals of its own (demand "zero"), so upstream its demand was a
    whole-number array: half a person a step written during the run stored 0 and nobody left."""
    folder, _ = build(tmp_path, origin_queue=True, minutes=20)

    def leave(net, t):
        if t <= 60:
            net.nodes[3].demand[t - 1] += 0.5   # 30 people in 10 minutes
        net.od_manager.od_flows[(3, 4)][t - 1] = 0.25

    res = run(network_dir=folder, seed=1, on_step=leave)
    assert res.network.nodes[3].virtual_incoming_link.cumulative_outflow[res.steps - 1] == 30
    assert res.network.od_manager.od_flows[(3, 4)][10] == 0.25