"""Night schedule template -> one randomised night per seed (M2, PLAN (WIP) D-010).

A night is a Scenario: its line-up (who plays where and when, with impact factors),
its arrivals per minute at each entrance, the public row for nights.csv, and the
hidden_* behaviour settings that the forecaster must never see. All of it is SIMULATED.

Venues are referred to by name in the template and resolved to zone ids through a
zones table: twin/map_zones.csv (from the 2D map, made by twin/map_adapter.py) when it
exists, otherwise twin/provisional_zones.csv (PROVISIONAL).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from ml.data import clock

TWIN = Path(__file__).resolve().parent
TEMPLATE = TWIN / "schedule_template.yaml"
PROVISIONAL_ZONES = TWIN / "provisional_zones.csv"
MAP_ZONES = TWIN / "map_zones.csv"          # written by python -m twin.map_adapter
START_MIN = 18 * 60
N_MIN = 570  # 18:00 to 03:30
HIDDEN = ("hidden_attendance_actual", "hidden_w_act", "hidden_w_need", "hidden_w_dist",
          "hidden_w_crowd", "hidden_impact_response", "hidden_response_rate",
          "hidden_entrance_nw_share", "hidden_scan_rate", "hidden_arrival_peak_min",
          "hidden_arrival_rise_sd", "hidden_arrival_tail_sd")


@dataclass
class Scenario:
    night_id: int
    seed: int
    kind: str                      # "pool", "demo" or "stress"
    lineup: pd.DataFrame           # one row per set
    arrivals: pd.DataFrame         # one row per minute and entrance
    hidden: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    gate_capacity: dict = field(default_factory=dict)   # entrance zone id -> people per minute


def to_min(hhmm: str) -> int:
    """'HH:MM' -> minutes since 18:00 (times before 12:00 are after midnight)."""
    h, m = map(int, hhmm.split(":"))
    return (h * 60 + m - START_MIN) % (24 * 60)


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_template(path: Path = TEMPLATE, scenario: str | None = None) -> dict:
    """The night schedule template: the realistic festival, or a named scenario from its
    `scenarios` block laid over it (tpl["scenario"] and tpl["scenario_label"] say which)."""
    with open(path, encoding="utf-8") as f:
        tpl = yaml.safe_load(f)
    scenarios = tpl.pop("scenarios", {}) or {}
    if scenario is None:
        return {**tpl, "scenario": "realistic", "scenario_label": "realistic (public figures, 42k a night)"}
    if scenario not in scenarios:
        raise KeyError(f"unknown scenario {scenario!r}; the template has {sorted(scenarios)}")
    over = dict(scenarios[scenario])
    label = over.pop("label")
    return {**_merge(tpl, over), "scenario": scenario, "scenario_label": label}


def default_zones() -> Path:
    """The 2D map's zones once the adapter has run, otherwise the provisional ones."""
    return MAP_ZONES if MAP_ZONES.exists() else PROVISIONAL_ZONES


def load_zones(path: Path | None = None) -> pd.DataFrame:
    zones = pd.read_csv(path or default_zones(), encoding="utf-8", keep_default_na=False, dtype={"zone_id": str})
    zones["area_m2"] = zones["area_m2"].astype(float)
    if "hosts" not in zones:
        zones["hosts"] = ""
    for col in ("walk_m", "via"):
        if col in zones:
            zones[col] = zones[col].map(json.loads)
    return zones


def hosted(zones: pd.DataFrame) -> dict[str, str]:
    """Stage name -> zone id for stages the map draws as a building inside another zone (column hosts)."""
    return {s: z for z, h in zip(zones["zone_id"], zones["hosts"]) for s in str(h).split(";") if s}


def stage_zones(zones: pd.DataFrame) -> np.ndarray:
    """True for zones where sets play: venues, music spots and zones hosting a stage building."""
    return (zones["type"].isin(["venue", "music_spot"]) | (zones["hosts"].astype(str) != "")).to_numpy()


def zone_ids_by_name(zones: pd.DataFrame, names) -> dict[str, str]:
    """Map template venue names to zone ids; fail loudly if the map lacks one."""
    lookup = dict(zip(zones["name"], zones["zone_id"])) | hosted(zones)
    missing = sorted(set(names) - set(lookup))
    if missing:
        raise KeyError(f"venues in the template are missing from the zones table: {missing}")
    return {n: lookup[n] for n in names}


def _uniform(rng, r: dict) -> float:
    lo, hi = r["min"], r["max"]
    return float(rng.uniform(to_min(lo), to_min(hi)) if isinstance(lo, str) else rng.uniform(lo, hi))


def draw_attendance(rng, tpl: dict) -> tuple[int, int]:
    """Expected attendance (ticket sales, public) and actual attendance (hidden = tickets x turnout),
    both inside the range. Draws again instead of clipping, so no night piles up at the limits."""
    r = tpl["ranges"]["attendance"]
    if r["min"] == r["max"]:
        return int(r["min"]), int(r["min"])
    while True:
        expected = int(round(rng.normal(r["mean"], r["sd"]), -2))
        actual = int(round(expected * _uniform(rng, tpl["ranges"]["turnout"])))
        if r["min"] <= expected <= r["max"] and r["min"] <= actual <= r["max"]:
            return expected, actual


def arrival_curve(peak: float, rise_sd: float, tail_sd: float, end_min: int) -> np.ndarray:
    """Share of the night's arrivals in each minute: a lopsided bell that rises fast
    to the peak and tails off slowly, zero after end_min."""
    t = np.arange(N_MIN, dtype=float)
    sd = np.where(t < peak, rise_sd, tail_sd)
    w = np.exp(-0.5 * ((t - peak) / sd) ** 2)
    w[t >= end_min] = 0.0
    return w / w.sum()


def draw_arrivals(rng, tpl: dict, attendance: int, nw_share: float, peak: float,
                  rise_sd: float, tail_sd: float, zone_of: dict) -> pd.DataFrame:
    """Integer arrivals per minute and entrance that add up exactly to attendance."""
    curve = arrival_curve(peak, rise_sd, tail_sd, to_min(tpl["ranges"]["arrivals_end"]))
    total = rng.multinomial(attendance, curve)
    nw = rng.binomial(total, nw_share)
    t = np.arange(N_MIN)
    rows = [pd.DataFrame({"t_min": t, "entrance_zone_id": zone_of[name], "arrivals": counts})
            for name, counts in (("Entrance NW", nw), ("Entrance SE", total - nw))]
    df = pd.concat(rows, ignore_index=True)
    df["clock"] = [clock(m) for m in df["t_min"]]
    return df


def night_impacts(rng, tpl: dict) -> dict[str, tuple[str, float]]:
    """artist -> (tier, impact factor for this night), base value plus noise, kept in the tier's range."""
    sd = tpl["ranges"]["impact_noise_sd"]
    out = {}
    for tier, artists in tpl["artists"].items():
        lo, hi = tpl["tiers"][tier]["min"], tpl["tiers"][tier]["max"]
        for name, base in artists.items():
            out[name] = (tier, round(float(np.clip(base + rng.normal(0, sd), lo, hi)), 3))
    return out


def assign_artists(rng, tpl: dict, impacts: dict, capacity: dict) -> list[dict]:
    """Fill every slot with an artist of its tier. Slots are filled from the biggest stage
    down, drawing artists with probability ~ impact^3, so big acts lean to big stages."""
    slots = [{"stage": s, "slot": i + 1, **slot} for s, lst in tpl["stages"].items() for i, slot in enumerate(lst)]
    filled = []
    for tier in tpl["tiers"]:
        tier_slots = sorted((s for s in slots if s["tier"] == tier), key=lambda s: -capacity[s["stage"]])
        pool = [a for a, (t, _) in impacts.items() if t == tier]
        if len(pool) < len(tier_slots):
            raise ValueError(f"tier {tier}: {len(tier_slots)} slots but only {len(pool)} artists")
        for s in tier_slots:
            w = np.array([impacts[a][1] for a in pool]) ** 3
            artist = pool.pop(int(rng.choice(len(pool), p=w / w.sum())))
            filled.append({**s, "act": artist, "impact": impacts[artist][1]})
    return filled


def place_sets(rng, tpl: dict, filled: list[dict]) -> list[dict]:
    """Move set times: a common shift per stage plus jitter per set, at most +-30 min from
    the template. Then enforce the changeover gap and keep everything inside the night."""
    r, gap = tpl["ranges"], tpl["night"]["changeover_min"]
    stage_shift = {s: int(rng.integers(-r["stage_shift_min"], r["stage_shift_min"] + 1)) for s in tpl["stages"]}
    out = []
    for stage in tpl["stages"]:
        sets = sorted((f for f in filled if f["stage"] == stage), key=lambda f: f["slot"])
        for f in sets:
            nom_s, nom_e = to_min(f["start"]), to_min(f["end"])
            j = rng.integers(-r["set_jitter_min"], r["set_jitter_min"] + 1, size=2)
            start = int(np.clip(nom_s + stage_shift[stage] + j[0], nom_s - r["set_shift_min"], nom_s + r["set_shift_min"]))
            f |= {"start_min": max(start, 0), "end_min": min(start + (nom_e - nom_s) + int(j[1]), N_MIN)}
        for prev, nxt in zip(sets, sets[1:]):
            prev["end_min"] = min(prev["end_min"], nxt["start_min"] - gap)
        out += sets
    return out


def build_lineup(night_id: int, placed: list[dict], zone_of: dict) -> pd.DataFrame:
    df = pd.DataFrame([{
        "night_id": night_id, "zone_id": zone_of[p["stage"]], "zone_name": p["stage"], "slot": p["slot"],
        "tier": p["tier"], "act": p["act"], "start_min": p["start_min"], "end_min": p["end_min"],
        "start": clock(p["start_min"]), "end": clock(p["end_min"]), "impact": p["impact"],
    } for p in placed])
    return df.sort_values(["zone_id", "start_min"], ignore_index=True)


def arrival_profile(peak: float) -> str:
    return "early" if peak < to_min("21:10") else "late" if peak > to_min("21:50") else "mid"


def headliner(lineup: pd.DataFrame) -> pd.Series:
    """The night's top act: highest impact factor (ties: earliest start)."""
    return lineup.sort_values(["impact", "start_min"], ascending=[False, True]).iloc[0]


def make_clash(lineup: pd.DataFrame) -> pd.DataFrame:
    """Stress night: the two headliners start together (the later one moves earlier)."""
    heads = lineup[lineup["tier"] == "headliner"].sort_values("start_min")
    if len(heads) >= 2:
        first, second = heads.index[0], heads.index[1]
        dur = lineup.at[second, "end_min"] - lineup.at[second, "start_min"]
        lineup.loc[second, ["start_min", "end_min"]] = [lineup.at[first, "start_min"], lineup.at[first, "start_min"] + dur]
        lineup.at[second, "start"] = clock(lineup.at[second, "start_min"])
        lineup.at[second, "end"] = clock(lineup.at[second, "end_min"])
        # the set before it on the same stage must end before the moved headliner starts
        s0, s1 = lineup.at[second, "start_min"], lineup.at[second, "end_min"]
        same = lineup[(lineup["zone_id"] == lineup.at[second, "zone_id"]) & (lineup.index != second)]
        clashing = same.index[(same.start_min < s1 + 10) & (same.end_min > s0 - 10)]
        lineup = lineup.drop(index=clashing)
    return lineup.sort_values(["zone_id", "start_min"], ignore_index=True)


def randomise_night(night_id: int, seed: int, tpl: dict, zones: pd.DataFrame, kind: str = "pool") -> Scenario:
    """One night from the template. The same (seed, template, zones) always gives the same night."""
    rng = np.random.default_rng(seed)
    r = tpl["ranges"]
    names = list(tpl["stages"]) + list(tpl["entrances"])
    zone_of = zone_ids_by_name(zones, names)
    zone_area = dict(zip(zones["zone_id"], zones["area_m2"]))
    area = {n: zone_area[z] for n, z in zone_of.items()}
    stress = tpl["stress"] if kind == "stress" else None

    if stress:
        expected = actual = int(stress["attendance"])
        peak, rise, tail = to_min(stress["arrival_peak"]), stress["arrival_rise_sd_min"], stress["arrival_tail_sd_min"]
        weights = {k: float(stress["behaviour_weight"]) for k in ("act", "need", "dist", "crowd")}
        impact_resp, scan = float(stress["impact_response"]), float(stress["scan_rate_per_lane"])
    else:
        expected, actual = draw_attendance(rng, tpl)
        peak, rise, tail = _uniform(rng, r["arrival_peak"]), _uniform(rng, r["arrival_rise_sd_min"]), _uniform(rng, r["arrival_tail_sd_min"])
        weights = {k: _uniform(rng, r["behaviour_weight"]) for k in ("act", "need", "dist", "crowd")}
        impact_resp, scan = _uniform(rng, r["behaviour_weight"]), _uniform(rng, r["scan_rate_per_lane"])
    nw_share = _uniform(rng, r["entrance_nw_share"])
    response = _uniform(rng, r["response_rate"])

    placed = place_sets(rng, tpl, assign_artists(rng, tpl, night_impacts(rng, tpl), area))
    lineup = build_lineup(night_id, placed, zone_of)
    if stress and stress.get("clash"):
        lineup = make_clash(lineup)
    arrivals = draw_arrivals(rng, tpl, actual, nw_share, peak, rise, tail, zone_of)
    arrivals.insert(0, "night_id", night_id)

    head = headliner(lineup)
    hidden = {
        "hidden_attendance_actual": actual, "hidden_w_act": weights["act"], "hidden_w_need": weights["need"],
        "hidden_w_dist": weights["dist"], "hidden_w_crowd": weights["crowd"],
        "hidden_impact_response": impact_resp, "hidden_response_rate": response,
        "hidden_entrance_nw_share": nw_share, "hidden_scan_rate": scan,
        "hidden_arrival_peak_min": peak, "hidden_arrival_rise_sd": rise, "hidden_arrival_tail_sd": tail,
    }
    meta = {
        "night_id": night_id, "seed": seed, "split": kind, "attendance_expected": expected,
        "arrival_profile": arrival_profile(peak),
        "headliner_zone": head["zone_id"], "headliner_start": head["start"],
        "headliner_impact": float(head["impact"]),
    }
    gates = {zone_of[n]: e["lanes"] * scan for n, e in tpl["entrances"].items()}
    return Scenario(night_id, seed, kind, lineup, arrivals, hidden, meta, gates)
