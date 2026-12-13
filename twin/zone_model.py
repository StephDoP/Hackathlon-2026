"""Zone-level crowd model: Scenario -> night table (M2). SIMULATED.

This is the simple zone model named in PLAN (WIP) "If we fall behind" (zones, walking
delays, capacities), writing the contract night table. It is not PedNStream: people
are counted per zone, not per walkway link. Each minute:

1. Arrivals join the entrance queue; the gates let through lanes x scan rate per minute.
2. People inside a venue, bar, etc. finish their stay with a per-minute probability
   (low while a set they came for is on, high when it ends).
3. Of those, a share heads home (small early, growing from 01:30, everyone after 03:00);
   the rest choose a new destination with a logit: act pull from the impact factor
   + basic needs (bars, food, toilets) - distance - crowding a minute ago.
4. Walkers spend the walking time (map distance at 1.1 m/s, longer on a crowded walkway) on
   the walkway zones of their shortest path, in proportion to the length on each; people going
   home walk to the nearest entrance.
5. Every venue, bar or stand admits people up to 5.5 people/m2; the rest wait in a queue.

The hidden_* behaviour settings of the night scale the four logit weights, so the
forecaster meets nights where people respond differently to the same line-up.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import params
from ml.data import NIGHT_COLUMNS, OPTIONAL_COLUMNS, clock
from twin.schedule import N_MIN, Scenario, stage_zones, to_min

MAX_TRAVEL = 20           # minutes, longest walk plus slowdown
HOP_M = 200.0             # metres of walking that count as one unit of distance in the choice model
WALK_M_PER_MIN = params.load().engine.free_flow_speed * 60   # 1.1 m/s -> 66 m per minute
ADMIT_DENSITY = 5.5       # people/m2 any venue, bar or stand admits before people queue
JAM_DENSITY = 6.0         # k_jam (PLAN twin design): an entrance queue area holds at most this; the rest waits outside
REGION_HOPS = {("N", "N"): 0, ("C", "C"): 0, ("S", "S"): 0, ("N", "C"): 1, ("C", "N"): 1,
               ("C", "S"): 1, ("S", "C"): 1, ("N", "S"): 2, ("S", "N"): 2}
# minutes a visitor stays, on average, by zone type when no set holds them
STAY = {"venue": 8, "music_spot": 12, "bar": 10, "food": 15, "toilets": 5, "fun_sport": 20, "shop": 12}
SERVE_M2 = {"bar": 1.2, "food": 1.2, "toilets": 2.5}   # m2 per person being served; the rest queue
ACT_SCALE, CROWD_SCALE, DIST_SCALE = 5.0, 1.8, 0.7


def need(ztype: str, t: np.ndarray) -> np.ndarray:
    """Basic attraction of a zone type over the night (no act involved)."""
    late = t >= to_min("22:00")
    table = {
        "bar": np.where(late, 1.3, 1.0), "food": np.where((t >= 60) & (t < 270), 1.3, 0.7),
        "toilets": np.full(t.shape, 0.8), "fun_sport": np.where(late, 0.2, 1.1),
        "shop": np.where(t >= to_min("23:00"), 0.0, 0.7), "music_spot": np.full(t.shape, 0.5),
        "venue": np.full(t.shape, 0.2),
    }
    return table[ztype]


def walking_m(zones: pd.DataFrame) -> np.ndarray:
    """Zone x zone walking distance in metres: from the map (column walk_m) or, for the
    provisional zones, HOP_M per region step."""
    if "walk_m" in zones:
        return np.array(zones["walk_m"].tolist(), dtype=float)
    region = zones["region"].tolist()
    return HOP_M * np.array([[REGION_HOPS[(a, b)] for b in region] for a in region], dtype=float)


def path_shares(zones: pd.DataFrame, walk_of: np.ndarray) -> np.ndarray:
    """S[o, j, w]: share of the walk from zone o to zone j spent on walkway zone w. From the map's
    shortest paths (column via); otherwise, or where no path is known, all on j's access walkway."""
    idx = {z: i for i, z in enumerate(zones["zone_id"])}
    Z = len(idx)
    S = np.zeros((Z, Z, Z))
    if "via" in zones:
        for o, paths in enumerate(zones["via"]):
            for j, shares in paths.items():
                for w, f in shares.items():
                    S[o, idx[j], idx[w]] = f
    S /= np.where(S.sum(axis=2, keepdims=True) > 0, S.sum(axis=2, keepdims=True), 1)
    unknown = S.sum(axis=2) == 0
    for j in np.flatnonzero(walk_of >= 0):
        S[unknown[:, j], j, walk_of[j]] = 1.0
    return S


def lineup_arrays(sc: Scenario, zone_ids: list[str], impact_response: float) -> dict[str, np.ndarray]:
    """Per zone and minute: act pull for the choice model and the four contract line-up columns."""
    Z, t = len(zone_ids), np.arange(N_MIN)
    pull = np.zeros((Z, N_MIN))
    on = np.full((Z, N_MIN), np.nan)
    to_start, to_end, impact = (np.full((Z, N_MIN), np.nan) for _ in range(3))
    for zi, zid in enumerate(zone_ids):
        sets = sc.lineup[sc.lineup["zone_id"] == zid].sort_values("start_min")
        if sets.empty:
            continue
        on[zi] = 0.0
        for _, s in sets.iterrows():
            s0, s1, imp = int(s.start_min), int(s.end_min), float(s.impact)
            eff = min(1.0, imp * impact_response)
            ramp = np.clip((t - (s0 - 15)) / 15, 0, 1) * np.clip((s1 + 5 - t) / 5, 0, 1)
            pull[zi] = np.maximum(pull[zi], eff * ramp)
            playing = (t >= s0) & (t < s1)
            on[zi, playing] = 1.0
            to_end[zi, playing] = s1 - t[playing]
        for _, s in sets.iloc[::-1].iterrows():       # latest first, so the nearest next set wins
            before = t < s.start_min
            to_start[zi, before] = s.start_min - t[before]
            impact[zi, before] = s.impact
        for _, s in sets.iterrows():                  # the act on stage overrides the next one
            impact[zi, (t >= s.start_min) & (t < s.end_min)] = s.impact
    return {"pull": pull, "stage_on": on, "min_to_set_start": to_start, "min_to_set_end": to_end, "act_impact": impact}


def leave_prob(types: np.ndarray, la: dict, t: int) -> np.ndarray:
    """Per-minute chance that someone in each zone ends their stay."""
    base = np.array([1.0 / STAY.get(z, 10) for z in types])
    on, to_end = la["stage_on"][:, t], la["min_to_set_end"][:, t]
    playing = on == 1.0
    held = playing & (la["pull"][:, t] > 0)
    p = base.copy()
    p[held] = 0.006 + 0.03 * (1 - la["pull"][held, t])          # a set holds its crowd
    just_ended = (on == 0.0) & (la["pull"][:, t] < 0.05) & (np.nan_to_num(la["act_impact"][:, t]) > 0)
    p[just_ended & np.isin(types, ["venue", "music_spot"])] = np.maximum(p[just_ended & np.isin(types, ["venue", "music_spot"])], 0.12)
    if t >= to_min("03:00"):
        p = np.maximum(p, 0.25)
    return np.clip(p, 0, 1)


def home_share(t: int) -> float:
    """Share of people finishing a stay who head home."""
    if t >= to_min("03:00"):
        return 1.0
    if t >= to_min("01:30"):
        return 0.08 + 0.5 * (t - to_min("01:30")) / 90
    return 0.004 if t < to_min("23:00") else 0.02


def simulate(sc: Scenario, zones: pd.DataFrame) -> pd.DataFrame:
    """Run one night minute by minute and return its night table (contract columns)."""
    rng = np.random.default_rng([sc.seed, 1])
    h = sc.hidden
    zid = zones["zone_id"].tolist()
    types = zones["type"].to_numpy()
    stage = stage_zones(zones)
    types = np.where(stage & ~np.isin(types, ["venue", "music_spot"]), "music_spot", types)   # a stage building on a walkway
    area = zones["area_m2"].to_numpy()
    idx = {z: i for i, z in enumerate(zid)}
    Z = len(zid)
    dest = np.isin(types, list(STAY))
    walk_of = np.array([idx[w] if w else -1 for w in zones["access_walkway"]])
    walk_of[dest & (walk_of < 0)] = np.flatnonzero(dest & (walk_of < 0))      # its crowd stands on that walkway
    dist = walking_m(zones)
    walk_min = dist / WALK_M_PER_MIN
    entr = [idx[e] for e in sc.arrivals["entrance_zone_id"].unique()]
    S = path_shares(zones, walk_of)
    on_path = (S > 0).astype(float)
    exit_of = np.array(entr)[np.argmin(dist[:, entr], axis=1)]       # nearest entrance, for going home
    home_path, home_on = S[np.arange(Z), exit_of], on_path[np.arange(Z), exit_of]
    serve_cap = np.array([area[i] / SERVE_M2[ty] if ty in SERVE_M2 else np.inf for i, ty in enumerate(types)])

    la = lineup_arrays(sc, zid, h["hidden_impact_response"])
    tgrid = np.arange(N_MIN)
    needs = np.zeros((Z, N_MIN))
    for i, ty in enumerate(types):
        if dest[i]:
            needs[i] = need(ty, tgrid)
    arr = sc.arrivals.pivot(index="t_min", columns="entrance_zone_id", values="arrivals").reindex(tgrid, fill_value=0)
    gate_cap = {idx[z]: c for z, c in sc.gate_capacity.items()}

    stock = np.zeros(Z)            # people inside each destination zone / waiting at an entrance
    squeue = np.zeros(Z)           # people queueing to get into a full stage
    transit = np.zeros((Z, Z, MAX_TRAVEL))   # walkers from zone o to zone j, by minutes left
    homeward = np.zeros((Z, MAX_TRAVEL))     # walkers from zone o to its nearest entrance, by minutes left
    prev_density = np.zeros(Z)
    choosers = np.zeros(Z)         # people choosing where to go next, by the zone they are in (fractions carry over)
    out = {k: np.zeros((Z, N_MIN)) for k in ("people", "inflow", "outflow", "queue")}

    for t in range(N_MIN):
        inflow, outflow = np.zeros(Z), np.zeros(Z)
        # 1. entrances: arrivals queue, gates let people through
        for e in entr:
            a = arr.at[t, zid[e]] if zid[e] in arr.columns else 0
            stock[e] += a
            inflow[e] += a
            passed = min(stock[e], gate_cap[e])
            stock[e] -= passed
            outflow[e] += passed
            choosers[e] += passed
        # 2. stays end
        leaving = rng.binomial(stock.astype(int) * dest, leave_prob(types, la, t))
        stock -= leaving
        outflow += leaving
        home = rng.binomial(leaving, home_share(t))
        stay_on = leaving - home
        for i in np.flatnonzero(home):
            homeward[i, min(MAX_TRAVEL - 1, 1 + int(walk_min[i, exit_of[i]]) + int(rng.integers(0, 2)))] += home[i]
        inflow += home @ home_on
        choosers += stay_on
        # 3. destination choice per origin zone (logit)
        crowd = np.maximum(prev_density - 2.5, 0)
        base = (h["hidden_w_act"] * ACT_SCALE * la["pull"][:, t] + h["hidden_w_need"] * needs[:, t]
                - h["hidden_w_crowd"] * CROWD_SCALE * crowd + 0.35 * np.log(area))
        slow = 1 + (prev_density > 3).astype(int) + (prev_density > 4) + 2 * (prev_density > 5)
        cols = np.arange(Z)
        for o in np.flatnonzero(choosers >= 1):
            u = np.where(dest, base - h["hidden_w_dist"] * DIST_SCALE * dist[o] / HOP_M, -np.inf)
            p = np.exp(u - u.max())
            counts = rng.multinomial(int(choosers[o]), p / p.sum())
            choosers[o] -= int(choosers[o])
            slowest = np.where(on_path[o] > 0, slow, 1).max(axis=1)        # most crowded walkway on each path
            k = np.minimum(MAX_TRAVEL - 1, 1 + walk_min[o].astype(int) + slowest + rng.integers(0, 2, size=Z))
            transit[o, cols, k] += counts
            inflow += counts @ on_path[o]
        # 4. walkers arrive; stages admit up to their limit
        arrive_oj = transit[:, :, 0].copy()
        transit[:, :, :-1], transit[:, :, -1] = transit[:, :, 1:], 0
        arrive = arrive_oj.sum(axis=0)
        done_home = homeward[:, 0].copy()
        homeward[:, :-1], homeward[:, -1] = homeward[:, 1:], 0
        outflow += np.einsum("oj,ojw->w", arrive_oj, on_path) + done_home @ home_on
        squeue += arrive * dest
        room = np.maximum(np.floor(ADMIT_DENSITY * area) - stock, 0)
        admit = np.where(dest, np.minimum(squeue, room), 0)
        squeue -= admit
        stock += admit
        inflow += np.where(dest, admit, 0)
        # 5. zone values at the end of the minute
        walkers = np.einsum("oj,ojw->w", transit.sum(axis=2), S) + homeward.sum(axis=1) @ home_path
        people = np.where(dest, stock, 0) + walkers
        people[entr] = np.minimum(stock[entr], np.floor(JAM_DENSITY * area[entr]))
        queue = np.where(dest, squeue, 0) + np.where(np.isfinite(serve_cap), np.maximum(stock - serve_cap, 0), 0)
        queue[entr] = stock[entr]
        out["people"][:, t], out["inflow"][:, t], out["outflow"][:, t], out["queue"][:, t] = people, inflow, outflow, queue
        prev_density = people / area

    return to_table(sc, zid, types, area, out, la)


def to_table(sc: Scenario, zid, types, area, out: dict, la: dict) -> pd.DataFrame:
    Z, t = len(zid), np.arange(N_MIN)
    music = np.isin(types, ["venue", "music_spot"])
    df = pd.DataFrame({
        "night_id": sc.night_id,
        "t_min": np.tile(t, Z),
        "clock": np.tile([clock(m) for m in t], Z),
        "zone_id": np.repeat(zid, N_MIN),
        "people": out["people"].ravel().round(),
        "inflow": out["inflow"].ravel().round(),
        "outflow": out["outflow"].ravel().round(),
        "queue": out["queue"].ravel().round(),
    })
    df["density"] = (df["people"] / np.repeat(area, N_MIN)).round(4)
    for col in ("stage_on", "min_to_set_start", "min_to_set_end", "act_impact"):
        vals = la[col].copy()
        vals[~music] = np.nan
        df[col] = vals.ravel()
    if "walk_density" in out:     # from twin/night.py only; never below the zone's own density
        df["walk_density"] = np.maximum(out["walk_density"].ravel().round(4), df["density"])
    if "wait_min" in out:
        df["wait_min"] = out["wait_min"].ravel().round(2)
    return df[NIGHT_COLUMNS + [c for c in OPTIONAL_COLUMNS if c in out]]
