"""One NIBIRU night on PedNStream (M2, D-015). SIMULATED.

PedNStream (third_party/, settings in params.txt) walks people over the map's walkways, gates
and venues (twin/network.py). This module is the behaviour layer that run(on_step=) calls before
every 10 s step. It uses the night from twin/schedule.py and the zone model's choice model:

1. People who reach a venue join its stock.
2. They leave after their stay (a set holds its crowd; food, toilets and so on as in the zone
   model): net.nodes[v].demand[t - 1] += n.
3. Once a minute, the choice model sets where people leaving each gate or venue go:
   net.od_manager.od_flows[(o, d)][t - 1:]. It weighs act pull, needs, walking distance on the
   map, crowding a minute ago and the expected wait in front (queue / service rate). From 01:30
   a growing share heads to the gates.
4. A venue takes in at most its service rate, and nobody once it is full (5.5 people/m2):
   net.nodes[v].sink_per_step. The rest queue on its access walkway. Once that queue reaches
   door_queue_max (2.5 people/m2), or while people inside can't get out past it (in PedNStream a
   dense queue on a venue's one walkway starves the way out), newcomers give up at the door and
   choose elsewhere. So a full venue makes a queue, never a deadlock.
5. Where a music spot stands on a walkway (Eclipse, The Bus, Domeniile Mitroi, Pizza Mafia),
   people on that walkway stop to watch while it plays (link activity_probability).
6. Crowd management, so the night never locks up. In PedNStream both directions of a walkway
   share its space, so crowds meeting head-on at a junction can block each other for good.
   - People avoid destinations whose best route crosses a crowded walkway (route congestion
     in the choice model).
   - Stewards hold people at a gate or venue exit while the area just outside is packed
     (4.5 people/m2 or more): the gate stops scanning, the venue lets nobody out; they wait
     (gate queue, or inside the venue) and go once it clears.

Every minute it writes the contract night table, with the same columns as the zone model, so
ml/data.py loads it unchanged:
- people: venue = inside (stock plus those waiting to leave); walkway = on its links in both
  directions; entrance = gate queue plus its links, at most 6/m2 on its area.
- inflow, outflow: people crossing the zone's edge, found at each node by assuming the people
  arriving there are fully mixed (as PedNStream's OD tracker does). Arrivals at a gate count as
  inflow, people leaving the site through it as outflow.
- queue: entrance = everyone waiting at the gate; venue = people on its access walkway towards
  it; walkway = 0.
- walk_density (D-019): people/m2 on the zone's densest single walkway, both directions together,
  so a jam on one walkway shows even in a large walkway zone; never below the zone's density.
- wait_min (D-019): expected wait in the queue, in minutes: entrance = gate queue / the gates'
  scan rate; venue = queue / its service rate; walkway = 0.

Each link belongs to exactly one zone (contracts/links.csv), so nobody is counted twice.
"""
from __future__ import annotations

import copy
import functools
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import params
from pednstream_workshop.tools import run
from twin import network
from twin.schedule import N_MIN, Scenario, load_template, stage_zones
from twin.zone_model import (ACT_SCALE, ADMIT_DENSITY, CROWD_SCALE, DIST_SCALE, HOP_M, JAM_DENSITY,
                             WALK_M_PER_MIN, home_share, leave_prob, lineup_arrays, need, to_table, walking_m)

STEPS_PER_MIN = 6            # params.txt [engine] unit_time = 10 s
GATE_FLOW_PER_M = 132.0      # people per minute through 1 m of gate (2 people/m2 x 1.1 m/s x 60 s)
OUTSIDE = -1                 # zone index for people leaving the site through a gate
DOOR_OPEN = 1000.0           # people per step a door lets through while people at it give up
STUCK = 20                   # people waiting to leave a venue that count as "can't get out"
PATH_FREE = 2.0              # people/m2 on a route's walkways before people start avoiding it (k_critical)
PATH_SCALE = 1.0             # utility lost per person/m2 above PATH_FREE on the worst walkway of the best route
HOLD_DENSITY = 4.5           # people/m2 just outside a gate or venue exit at which stewards hold people
JAMMED = 5.5                 # people/m2 on a walkway (both directions) counted as jammed (k_jam is 6)
FROZEN_MIN = 30              # minutes a walkway holds people and lets out < 1 before it counts as frozen (M1, D-016):
                             # people walking against a dense crowd stand still 10 to 16 min, then walk off


class Layout:
    """Fixed links between the zones table and the PedNStream network (one per map)."""

    def __init__(self, zones: pd.DataFrame, site: network.Site, tpl: dict):
        self.zid = zones["zone_id"].tolist()
        idx = {z: i for i, z in enumerate(self.zid)}
        missing = sorted((set(site.node_zone.values()) | set(site.zone_links)) - set(idx))
        if missing:
            raise ValueError(f"the network refers to zones missing from the zones table: {missing}")
        types = zones["type"].to_numpy()
        self.types = np.where(stage_zones(zones) & ~np.isin(types, ["venue", "music_spot"]), "music_spot", types)
        self.area = zones["area_m2"].to_numpy(float)
        self.dist = walking_m(zones)
        self.gates, self.venues = site.gates, site.venues
        self.gate_z = np.array([idx[site.node_zone[g]] for g in self.gates])
        self.venue_z = np.array([idx[site.node_zone[v]] for v in self.venues])
        names = dict(zip(zones["zone_id"], zones["name"]))
        self.gate_is_nw = np.array([names[site.node_zone[g]] == "Entrance NW" for g in self.gates])
        rates = tpl["engine"]["service_rates_per_min"]
        self.rate = np.array([float(rates[self.types[z]]) for z in self.venue_z])
        self.cap = np.floor(ADMIT_DENSITY * self.area[self.venue_z])
        self.jam = np.floor(JAM_DENSITY * self.area[self.gate_z])
        self.linger_max = float(tpl["engine"]["linger_max"])
        self.wait_scale = float(tpl["engine"]["wait_scale"])
        self.access = site.access
        self.inbound = [(site.access[v][1], v) for v in self.venues]
        link_area = {tuple(sorted((int(a), int(b)))): float(l * w) for a, b, l, w in
                     zip(site.links.from_node, site.links.to_node, site.links.length_m, site.links.width_m)}
        self.inbound_area = np.array([link_area[tuple(sorted(k))] for k in self.inbound])
        self.door_max = float(tpl["engine"]["door_queue_max"])
        self.door_zone = np.array([self.link_zone_of(k, site) for k in self.inbound])
        self.zone_links = {idx[z]: keys for z, keys in site.zone_links.items()}
        # walkways as corridors (both directions together), for densities on routes and at exits
        self.corridors = [(int(a), int(b)) for a, b in zip(site.links.from_node, site.links.to_node)]
        self.corridor_area = (site.links.length_m * site.links.width_m).to_numpy(float)
        self.corridor_of = {frozenset(c): j for j, c in enumerate(self.corridors)}
        self.corridor_zone = np.array([idx[z] for z in site.links.zone_id])    # for walk_density
        self.outside = {n: np.array([j for j, c in enumerate(self.corridors) if site.access[n][1] in c or n in c])
                        for n in self.gates + self.venues}
        self.link_zone = {k: z for z, keys in self.zone_links.items() for k in keys}
        self.directed = sorted(self.link_zone)      # every walkway, each direction, in a fixed order
        self.hosts = [idx[z] for z, h in zip(zones["zone_id"], zones["hosts"]) if h and idx[z] in self.zone_links]
        # for zone inflow and outflow: what enters and leaves each node, with zones
        self.node_in: dict[int, list] = {}
        self.node_out: dict[int, list] = {}
        for (u, v), z in self.link_zone.items():
            self.node_in.setdefault(v, []).append(((u, v), z))
            self.node_out.setdefault(u, []).append(((u, v), z))
        self.term_src = {g: idx[site.node_zone[g]] for g in self.gates} | {v: idx[site.node_zone[v]] for v in self.venues}
        self.term_snk = {g: OUTSIDE for g in self.gates} | {v: idx[site.node_zone[v]] for v in self.venues}


    def link_zone_of(self, key, site) -> int:
        """Zone index of a walkway, either direction."""
        u, v = key
        row = site.links[((site.links.from_node == u) & (site.links.to_node == v)) | ((site.links.from_node == v) & (site.links.to_node == u))]
        return self.zid.index(row.zone_id.iloc[0])


class Behaviour:
    """The on_step(net, t) hook. Holds no reference to the network, so copy.deepcopy of it and
    of the network can branch a night for a roll-out."""

    def __init__(self, sc: Scenario, layout: Layout):
        L, h = layout, sc.hidden
        self.L, self.sc = L, sc
        Z, nv = len(L.zid), len(L.venues)
        self.rng = np.random.default_rng([sc.seed, 2])
        self.la = lineup_arrays(sc, L.zid, h["hidden_impact_response"])
        t = np.arange(N_MIN)
        self.needs = np.zeros((Z, N_MIN))
        for z in L.venue_z:
            self.needs[z] = need(L.types[z], t)
        arr = sc.arrivals.pivot(index="t_min", columns="entrance_zone_id", values="arrivals").reindex(t, fill_value=0)
        self.gate_arrivals = np.array([arr[L.zid[z]].to_numpy(float) if L.zid[z] in arr else np.zeros(N_MIN) for z in L.gate_z])
        self.gate_rate = np.array([float(sc.gate_capacity[L.zid[z]]) for z in L.gate_z])   # people scanned per minute
        self.stock = np.zeros(nv)            # people inside each venue (not counting those waiting to leave)
        self.seen = np.zeros(nv)             # arrivals at each venue already added to its stock
        self.p_step = np.zeros(nv)           # chance a person ends their stay this step
        self.turned = np.zeros(nv)           # people who gave up at the door; they leave next step
        self.door_open = np.zeros(nv, bool)  # the door lets everyone through, and those over the limit turn away
        self.crowd = np.zeros(Z)             # density a minute ago; venues include their queue
        self.wait = np.zeros(nv)             # expected wait in front of each venue a minute ago, minutes
        self.out = {k: np.zeros((Z, N_MIN)) for k in ("people", "inflow", "outflow", "queue", "walk_density", "wait_min", "over_amber")}
        self.residual = np.full(N_MIN, np.nan)   # entered - (left + on walkways + inside), per minute
        self.recorded = 0
        self._prev = None
        self.paths = None                    # (o, d) -> corridor indices of each candidate route
        self.exit_width = {}                 # gate or venue -> its normal entry width onto its walkway
        self.held = np.zeros(N_MIN)          # exit-steps on hold at gates and venues, per minute (report)
        self.jammed = np.zeros(N_MIN)        # people on jammed walkways, per minute (report: crowding)
        self.held_min = np.zeros((len(L.directed), N_MIN), bool)   # walkway direction held >= 1 person at every step of the minute
        self.out_cum = np.zeros((len(L.directed), N_MIN))         # people it has let out since 18:00, at the end of the minute
        self.walkers_end = 0.0               # people on the walkways at the last recorded minute
        self.deals: list[dict] = []          # deals running in a roll-out (twin/deals.py); none in a plain night
        self.util_per_walk_min = h["hidden_w_dist"] * DIST_SCALE / HOP_M * WALK_M_PER_MIN   # utility of 1 min of walking

    def __deepcopy__(self, memo):
        new = copy.copy(self)               # the layout and the scenario are shared and never change
        for k in ("rng", "stock", "seen", "p_step", "turned", "door_open", "crowd", "wait", "out", "residual", "_prev",
                  "exit_width", "held", "jammed", "held_min", "out_cum", "deals", "la"):
            setattr(new, k, copy.deepcopy(getattr(self, k), memo))
        return new

    # --- the hook -----------------------------------------------------------------------------
    def __call__(self, net, t: int) -> None:
        i = t - 1
        self._absorb(net, i)
        if i % STEPS_PER_MIN == 0:
            m = i // STEPS_PER_MIN
            if m > 0:
                self._record(net, m - 1, i)
            if m < N_MIN:
                self._choose(net, m, t)
        self._depart(net, t)

    def finish(self, net, last_index: int) -> None:
        """After the run: count the last arrivals and record the last (possibly short) minute."""
        self._absorb(net, last_index)
        m = min((last_index - 1) // STEPS_PER_MIN, N_MIN - 1)
        if m >= self.recorded:
            self._record(net, m, last_index)

    # --- people at venues ---------------------------------------------------------------------
    def _absorb(self, net, i: int) -> None:
        """People who reached each venue in the last step go in, up to its room (and its service
        rate while the door is open); the others give up at the door."""
        L = self.L
        cum = np.array([net.nodes[v].virtual_outgoing_link.cumulative_inflow[i] for v in L.venues])
        arrived, self.seen = cum - self.seen, cum
        wait_v = np.array([net.nodes[v].backlog for v in L.venues])
        limit = np.maximum(L.cap - self.stock - wait_v, 0)
        limit = np.where(self.door_open, np.minimum(limit, L.rate / STEPS_PER_MIN), limit)
        admitted = np.minimum(arrived, limit)
        self.stock += admitted
        self.turned += arrived - admitted
        for d in self._deals("go", i // STEPS_PER_MIN):
            d["claimed"] += float(arrived[d["venue_k"]])     # everyone reaching the spot can claim one

    def _corridor_density(self, net, i: int, which=None) -> np.ndarray:
        L = self.L
        idx = range(len(L.corridors)) if which is None else which
        return np.array([(net.links[L.corridors[j]].num_pedestrians[i] + net.links[L.corridors[j][::-1]].num_pedestrians[i])
                         / L.corridor_area[j] for j in idx])

    def _hold_exits(self, net, t: int) -> None:
        """Stewards hold people at a gate or venue exit while the area just outside is packed."""
        L = self.L
        for n in L.gates + L.venues:
            key = L.access[n]
            link = net.links[key]
            if n not in self.exit_width:
                self.exit_width[n] = float(link.back_gate_width)
            packed = self._corridor_density(net, t - 1, L.outside[n]).max() >= HOLD_DENSITY
            link.back_gate_width = 0.0 if packed else self.exit_width[n]
            if packed:
                self.held[(t - 1) // STEPS_PER_MIN] += 1

    def _depart(self, net, t: int) -> None:
        L = self.L
        self._hold_exits(net, t)
        n = self.rng.binomial(np.floor(self.stock).astype(np.int64), self.p_step)
        door = np.array([net.links[k].num_pedestrians[t - 1] for k in L.inbound]) / L.inbound_area
        for k, v in enumerate(L.venues):
            node = net.nodes[v]
            if n[k] or self.turned[k]:
                node.demand[t - 1] += n[k] + self.turned[k]
            room = L.cap[k] - self.stock[k] - node.backlog      # those leaving are inside until they go
            self.door_open[k] = door[k] >= L.door_max or (node.backlog >= STUCK and door[k] >= 0.5)
            node.sink_per_step = DOOR_OPEN if self.door_open[k] else float(max(min(L.rate[k] / STEPS_PER_MIN, room - 1), 0.0))
        self.stock -= n
        self.turned[:] = 0

    # --- choices, once a minute ---------------------------------------------------------------
    def _choose(self, net, m: int, t: int) -> None:
        L, h = self.L, self.sc.hidden
        p_min = leave_prob(L.types, self.la, m)[L.venue_z]
        for d in self._deals("stay", m):
            p_min = self._stay(p_min, d)
        self.p_step = 1 - (1 - p_min) ** (1 / STEPS_PER_MIN)
        base = (h["hidden_w_act"] * ACT_SCALE * self.la["pull"][:, m] + h["hidden_w_need"] * self.needs[:, m]
                - h["hidden_w_crowd"] * CROWD_SCALE * np.maximum(self.crowd - 2.5, 0) + 0.35 * np.log(L.area))
        dist_w = h["hidden_w_dist"] * DIST_SCALE / HOP_M
        if self.paths is None:
            self.paths = {od: [np.array([L.corridor_of[frozenset(e)] for e in zip(p[:-1], p[1:])]) for p in ps]
                          for od, ps in net.path_finder.od_paths.items()}
        dens = self._corridor_density(net, t - 1)
        route = {od: min(dens[p].max() for p in ps) for od, ps in self.paths.items()}
        path_w = h["hidden_w_crowd"] * PATH_SCALE
        home = home_share(m)
        pref = np.where(L.gate_is_nw, h["hidden_entrance_nw_share"], 1 - h["hidden_entrance_nw_share"])
        od = net.od_manager.od_flows
        for o in L.gates + L.venues:
            oz = L.term_src[o]
            jam = np.array([max(route.get((o, d), 0.0) - PATH_FREE, 0.0) for d in L.venues])
            u = (base[L.venue_z] - dist_w * L.dist[oz, L.venue_z] - h["hidden_w_crowd"] * L.wait_scale * self.wait
                 - path_w * jam)
            u = np.where(np.array(L.venues) == o, -np.inf, u)
            p = np.exp(u - u.max())
            p /= p.sum()
            for d in self._deals("go", m):
                p = self._go(o, u, p, d)
            if o in L.gates:
                to_venue, to_gate = p, np.zeros(len(L.gates))
            else:
                gjam = np.array([max(route.get((o, d), 0.0) - PATH_FREE, 0.0) for d in L.gates])
                g = pref * np.exp(-dist_w * L.dist[oz, L.gate_z] - path_w * gjam)
                to_venue, to_gate = (1 - home) * p, home * g / g.sum()
            for d, w in zip(L.venues + L.gates, np.concatenate([to_venue, to_gate])):
                if d != o:
                    od[(o, d)][t - 1:] = w          # decimal weights since P9
        for z in L.hosts:                     # music spots on walkways: people stop to watch
            a = L.linger_max * float(self.la["pull"][z, m])
            for key in L.zone_links[z]:
                net.links[key].activity_probability = a

    # --- deals in a roll-out (twin/deals.py) ---------------------------------------------------
    def _deals(self, kind: str, m: int) -> list[dict]:
        """Changes of this kind (twin/deals.py, twin/solutions.py) running in minute m: items not all
        claimed, and the target below its stop density (KB: stop at 80% of its amber people)."""
        return [d for d in self.deals if d["kind"] == kind and d["start"] <= m < d["end"] and d["claimed"] < d["cap"]
                and self.crowd[self.L.venue_z[d["venue_k"]]] < d.get("stop_density", np.inf)]

    def _go(self, o: int, u: np.ndarray, p: np.ndarray, d: dict) -> np.ndarray:
        """A "go" change for people choosing at o (only at nodes in `heard_at`, if given), mode:
        bonus (a deal): a share `reach` of them value its spot `bonus_min` minutes of walking more;
        switch (KB pull): a share `reach` change destination to the spot;
        redirect (KB info): a share `reach` of those heading to `from_k` go to the spot instead."""
        if d.get("heard_at") is not None and o not in d["heard_at"]:
            return p
        k, mode = d["venue_k"], d.get("mode", "bonus")
        if mode == "redirect":
            q = p.copy()
            moved = d["reach"] * p[d["from_k"]]
            q[d["from_k"]] -= moved
            q[k] += moved
            return q
        if mode == "switch":
            if not np.isfinite(u[k]):          # the spot is where they are
                return p
            q = np.zeros_like(p)
            q[k] = 1.0
            return (1 - d["reach"]) * p + d["reach"] * q
        v = u.copy()
        v[d["venue_k"]] += d["bonus_min"] * self.util_per_walk_min
        q = np.exp(v - v.max())
        return (1 - d["reach"]) * p + d["reach"] * q / q.sum()

    def _stay(self, p_min: np.ndarray, d: dict) -> np.ndarray:
        """A "stay" deal at a venue: staying is worth `bonus_min` minutes of walking more to those
        who hear of it, so their chance of leaving this minute drops (binary logit shift)."""
        k, b = d["venue_k"], np.exp(-d["bonus_min"] * self.util_per_walk_min)
        p = p_min.copy()
        shifted = p[k] * b / (p[k] * b + 1 - p[k])
        p[k] = (1 - d["reach"]) * p[k] + d["reach"] * shifted
        return p

    # --- the night table ----------------------------------------------------------------------
    def _record(self, net, m: int, i: int) -> None:
        L = self.L
        Z = len(L.zid)
        people, queue = np.zeros(Z), np.zeros(Z)
        on_links = 0.0
        for z, keys in L.zone_links.items():
            n = float(sum(net.links[k].num_pedestrians[i] for k in keys))
            people[z] += n
            on_links += n
        wait_v = np.array([net.nodes[v].backlog_series[i] for v in L.venues])
        inside = self.stock + wait_v
        at_door = np.maximum(inside - L.cap, 0)        # people who gave up and can't step out yet
        people[L.venue_z] += inside - at_door
        np.add.at(people, L.door_zone, at_door)
        queue[L.venue_z] = np.array([net.links[k].num_pedestrians[i] for k in L.inbound]) + at_door
        wait_g = np.array([net.nodes[g].backlog_series[i] for g in L.gates])
        people[L.gate_z] = np.minimum(people[L.gate_z] + wait_g, L.jam)
        queue[L.gate_z] = wait_g
        inflow, outflow = self._flows(net, i)
        self._walkways(net, m, i)
        self.walkers_end = on_links
        inflow[L.gate_z] += self.gate_arrivals[:, m]
        dens = self._corridor_density(net, i)                 # each walkway, both directions together
        walk = np.zeros(Z)
        np.maximum.at(walk, L.corridor_zone, dens)
        self.wait = queue[L.venue_z] / L.rate
        wait = np.zeros(Z)
        wait[L.venue_z] = self.wait
        wait[L.gate_z] = wait_g / np.maximum(self.gate_rate, 1.0)
        o = self.out
        o["people"][:, m], o["inflow"][:, m], o["outflow"][:, m], o["queue"][:, m] = people, inflow, outflow, queue
        o["walk_density"][:, m], o["wait_min"][:, m] = walk, wait
        entered = sum(net.nodes[g].virtual_incoming_link.cumulative_outflow[i] for g in L.gates)
        left = sum(net.nodes[g].virtual_outgoing_link.cumulative_inflow[i] for g in L.gates)
        self.residual[m] = entered - left - on_links - self.stock.sum() - wait_v.sum() - self.turned.sum()
        on = np.array([net.links[c].num_pedestrians[i] + net.links[c[::-1]].num_pedestrians[i] for c in L.corridors])
        self.jammed[m] = on[dens >= JAMMED].sum()
        o["over_amber"][:, m] = self._over_amber(people, on, queue)
        self.crowd = people / L.area
        self.crowd[L.venue_z] = (self.stock + wait_v + queue[L.venue_z]) / L.area[L.venue_z]
        self.recorded = m + 1

    def _over_amber(self, people: np.ndarray, on: np.ndarray, queue: np.ndarray) -> np.ndarray:
        """People over the amber limit per zone, judged as D-019 judges a zone (ml/hotspots.py), for
        roll-outs (not written to the night table): the most of (a) people over amber x area on the
        zone's walkways, summed over them, (b) people over amber x area in the zone, and (c) people
        queuing beyond wait_amber_min minutes of service (venues: service rate; gates: scan rate)."""
        L, p = self.L, params.load()
        amber, wait_amber = p.density.amber, p.hotspots.wait_amber_min
        walk = np.zeros(len(L.zid))
        np.add.at(walk, L.corridor_zone, np.maximum(on - amber * L.corridor_area, 0))
        zone = np.maximum(people - amber * L.area, 0)
        waiting = np.zeros(len(L.zid))
        waiting[L.venue_z] = np.maximum(queue[L.venue_z] - wait_amber * L.rate, 0)
        waiting[L.gate_z] = np.maximum(queue[L.gate_z] - wait_amber * self.gate_rate, 0)
        return np.maximum(np.maximum(walk, zone), waiting)

    def _walkways(self, net, m: int, i: int) -> None:
        """Per walkway and direction, for minute m (steps i-5 to i): did it hold 1 person or more at
        every step, and how many people has it let out since 18:00 (for standstills())."""
        lo = max(i - STEPS_PER_MIN + 1, 0)
        for j, key in enumerate(self.L.directed):
            link = net.links[key]
            self.held_min[j, m] = link.num_pedestrians[lo:i + 1].min() >= 1
            self.out_cum[j, m] = link.cumulative_outflow[i]

    def _flows(self, net, i: int) -> tuple[np.ndarray, np.ndarray]:
        """People crossing each zone's edge since the last record (fully mixed at every node)."""
        L = self.L
        cum = {k: (net.links[k].cumulative_inflow[i], net.links[k].cumulative_outflow[i]) for k in L.link_zone}
        term = {n: (net.nodes[n].virtual_incoming_link.cumulative_outflow[i],
                    net.nodes[n].virtual_outgoing_link.cumulative_inflow[i]) for n in L.term_src}
        prev, self._prev = self._prev, (cum, term)
        inflow, outflow = np.zeros(len(L.zid)), np.zeros(len(L.zid))
        if prev is None:
            prev = ({k: (0.0, 0.0) for k in cum}, {n: (0.0, 0.0) for n in term})
        for n in set(L.node_in) | set(L.node_out):
            src = [(cum[k][1] - prev[0][k][1], z) for k, z in L.node_in.get(n, [])]
            snk = [(cum[k][0] - prev[0][k][0], z) for k, z in L.node_out.get(n, [])]
            if n in term:
                src.append((term[n][0] - prev[1][n][0], L.term_src[n]))
                snk.append((term[n][1] - prev[1][n][1], L.term_snk[n]))
            total = sum(f for f, _ in snk)
            if total <= 0:
                continue
            for fs, zs in src:
                for fk, zk in snk:
                    if zs != zk and fs > 0 and fk > 0:
                        f = fs * fk / total
                        if zk != OUTSIDE:
                            inflow[zk] += f
                        if zs != OUTSIDE:
                            outflow[zs] += f
        return inflow, outflow

    def table(self) -> pd.DataFrame:
        return to_table(self.sc, self.L.zid, self.L.types, self.L.area, self.out, self.la)


# --- running a night ------------------------------------------------------------------------------
@functools.lru_cache(maxsize=4)
def network_dir(contracts: str, rates: tuple, minutes: float | None) -> Path:
    """Build the network once per process (and per service rates and length)."""
    folder = Path(tempfile.mkdtemp(prefix="nibiru_net_")) / "net"
    return network.build(network.load_site(Path(contracts)), folder, dict(rates), minutes=minutes)


def gate_arrivals(behaviour: Behaviour, steps: int) -> dict[int, np.ndarray]:
    """People per 10 s step at each gate: a minute's arrivals spread over its 6 steps, whole people."""
    out = {}
    for g, per_min in zip(behaviour.L.gates, behaviour.gate_arrivals.astype(np.int64)):
        per_step = np.repeat(per_min // STEPS_PER_MIN, STEPS_PER_MIN)
        extra = np.arange(STEPS_PER_MIN)[None, :] < (per_min % STEPS_PER_MIN)[:, None]
        per_step = per_step + extra.ravel()
        a = np.zeros(steps + 1)
        a[: min(len(per_step), steps + 1)] = per_step[: steps + 1]
        out[g] = a
    return out


def run_night(sc: Scenario, zones: pd.DataFrame, tpl: dict | None = None, contracts: Path = network.CONTRACTS,
              minutes: float | None = None, on_step=None):
    """Run one night (or its first `minutes`) and return (behaviour, network). The behaviour holds
    the night table (behaviour.table()) and the conservation residual per minute."""
    tpl = tpl or load_template()
    layout = Layout(zones, network.load_site(contracts), tpl)
    rates = tuple((v, float(r)) for v, r in zip(layout.venues, layout.rate))
    folder = network_dir(str(contracts), rates, minutes)
    beh = Behaviour(sc, layout)
    steps = int(round((minutes or N_MIN) * STEPS_PER_MIN))
    widths = {layout.access[g]: sc.gate_capacity[layout.zid[z]] / GATE_FLOW_PER_M for g, z in zip(layout.gates, layout.gate_z)}
    hook = beh if on_step is None else (lambda net, t: on_step(net, t, beh))
    res = run(network_dir=folder, arrivals=gate_arrivals(beh, steps), seed=int(sc.seed) % 2**32,
              gate_widths=widths, on_step=hook)
    beh.finish(res.network, res.steps - 1)
    return beh, res.network


def standstills(held: np.ndarray, out_cum: np.ndarray) -> np.ndarray:
    """Standstill length per walkway direction (rows) and minute (columns): the longest stretch of
    minutes ending at that minute in which the walkway held 1 person or more at every step and let
    out fewer than 1 person in total. held: bool, out_cum: people let out since 18:00, both at the
    end of each minute. A crowd that has just stepped onto an empty walkway starts at 0."""
    n, mins = held.shape
    before = np.hstack([np.zeros((n, 1)), out_cum])      # before[:, s] = people let out before minute s
    rows, start = np.arange(n), np.zeros(n, dtype=int)
    run = np.zeros((n, mins), dtype=int)
    for m in range(mins):
        start = np.where(held[:, m], start, m + 1)
        while True:
            moved = (start <= m) & (before[:, m + 1] - before[rows, np.minimum(start, m)] >= 1.0)
            if not moved.any():
                break
            start = start + moved
        run[:, m] = m + 1 - start
    return run


def quality(beh: Behaviour) -> dict:
    """Per-night checks for the data-quality report (quality.csv); recorded, never raised on.
    frozen_walkway_min: first minute at which a walkway direction has held 1 person or more for the
    whole previous FROZEN_MIN (30) minutes and let out fewer than 1 person in them, -1 if never;
    frozen_walkway names it ("u->v"). longest_standstill_min: the longest such stretch of the night,
    any length. max_people_jammed: most people at once on walkways at 5.5/m2 or more (a crowding
    measure, not a freeze)."""
    m = beh.recorded
    run = standstills(beh.held_min[:, :m], beh.out_cum[:, :m])
    frozen_min, frozen = -1, ""
    hit = np.flatnonzero((run >= FROZEN_MIN).any(axis=0))
    if len(hit):
        frozen_min = int(hit[0])
        u, v = beh.L.directed[int(np.argmax(run[:, frozen_min]))]
        frozen = f"{u}->{v}"
    longest = int(run.max()) if run.size else 0
    u, v = beh.L.directed[int(np.unravel_index(np.argmax(run), run.shape)[0])] if longest else ("", "")
    return {
        "max_abs_residual": float(np.nanmax(np.abs(beh.residual[:m]))),
        "frozen_walkway_min": frozen_min,
        "frozen_walkway": frozen,
        "longest_standstill_min": longest,
        "longest_standstill_walkway": f"{u}->{v}" if longest else "",
        "max_people_jammed": float(beh.jammed[:m].max()),
        "people_on_walkways_at_end": float(beh.walkers_end),
        "people_on_site_at_end": float(beh.out["people"][:, m - 1].sum()),
        "exit_holds_min": float(beh.held[:m].sum() / STEPS_PER_MIN),
    }


def simulate(sc: Scenario, zones: pd.DataFrame, tpl: dict | None = None, info: dict | None = None) -> pd.DataFrame:
    """The night table of one full night on PedNStream; fails if people are lost or made up.
    If `info` is a dict, the night's quality() is written into it."""
    beh, _ = run_night(sc, zones, tpl)
    q = quality(beh)
    if q["max_abs_residual"] > 1.0:
        raise ValueError(f"people not conserved: off by {q['max_abs_residual']:.1f} in some minute")
    if info is not None:
        info.update(q)
    return beh.table()
