"""Checks on M2's generated data: scenarios (line-up, arrivals, nights.csv) and night tables.

Every check raises ValueError with a message, so a bad night never reaches the forecaster.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.data import check_night_table
from twin.schedule import HIDDEN, N_MIN, Scenario, stage_zones, to_min, zone_ids_by_name
from twin.zone_model import ADMIT_DENSITY, JAM_DENSITY, REGION_HOPS, STAY

META_COLUMNS = ["night_id", "seed", "split", "attendance_expected", "arrival_profile",
                "headliner_zone", "headliner_start", "headliner_impact"]


def _fail(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def check_zones(zones: pd.DataFrame, tpl: dict) -> None:
    """The zones table has everything the generator needs (provisional or from the map)."""
    need = ["zone_id", "name", "type", "area_m2", "region", "access_walkway"]
    _fail(all(c in zones.columns for c in need), f"zones table needs the columns {need}")
    _fail(zones["zone_id"].is_unique, "duplicate zone ids")
    _fail((zones["area_m2"].astype(float) > 0).all(), "a zone has no area")
    _fail(zones["region"].isin({r for r, _ in REGION_HOPS}).all(), "a zone has no region (N, C or S)")
    if "walk_m" in zones:
        w = np.array(zones["walk_m"].tolist(), dtype=float)
        _fail(w.shape == (len(zones), len(zones)) and np.isfinite(w).all() and (w >= 0).all(), "walk_m must give a walking distance to every zone")
    ids = zone_ids_by_name(zones, list(tpl["stages"]) + list(tpl["entrances"]))
    ztype = zones.set_index("zone_id")["type"]
    if "via" in zones:
        crossed = {w for v in zones["via"] for shares in v.values() for w in shares}
        _fail(all(ztype.get(w) == "walkway" for w in crossed), "a path crosses a zone that is not a walkway")
    is_stage = dict(zip(zones["zone_id"], stage_zones(zones)))
    _fail(all(is_stage[ids[s]] for s in tpl["stages"]), "a stage in the template is not a venue, music spot or stage building on the map")
    _fail(all(ztype[ids[e]] == "entrance" for e in tpl["entrances"]), "an entrance in the template is not an entrance zone on the map")
    served = zones[zones["type"].isin(list(STAY) + ["entrance"])]
    walkway_of = served["access_walkway"].map(ztype)
    _fail((walkway_of == "walkway").all(), f"zones without a walkway zone to reach them: {list(served.loc[walkway_of != 'walkway', 'zone_id'])}")


def check_lineup(lu: pd.DataFrame, zones: pd.DataFrame, tpl: dict) -> None:
    is_stage = pd.Series(stage_zones(zones), index=zones["zone_id"])
    _fail(lu["zone_id"].isin(is_stage.index).all(), "line-up refers to a zone that is not on the map")
    _fail(lu["zone_id"].map(is_stage).all(), "a set is placed on a zone that is not a stage or music spot")
    _fail(lu["act"].is_unique, "an artist plays twice in one night")
    _fail(((lu.start_min >= 0) & (lu.end_min <= N_MIN)).all(), "a set falls outside 18:00-03:30")
    _fail((lu.end_min - lu.start_min >= 20).all(), "a set is shorter than 20 minutes")
    _fail(lu["impact"].between(0, 1).all(), "an impact factor is outside 0-1")
    gap = tpl["night"]["changeover_min"]
    for stage, g in lu.sort_values("start_min").groupby("zone_name"):
        _fail((g.start_min.to_numpy()[1:] >= g.end_min.to_numpy()[:-1] + gap).all(), f"sets overlap on {stage}")


def check_scenario(sc: Scenario, zones: pd.DataFrame, tpl: dict) -> None:
    r = tpl["ranges"]
    check_lineup(sc.lineup, zones, tpl)
    a = sc.arrivals
    _fail((a["arrivals"] >= 0).all(), "negative arrivals")
    _fail(int(a["arrivals"].sum()) == sc.hidden["hidden_attendance_actual"], "arrivals do not add up to attendance")
    _fail(sorted(sc.hidden) == sorted(HIDDEN), "hidden settings are incomplete")
    _fail(not any(k.startswith("hidden_") for k in sc.meta), "a hidden setting leaked into the public row")
    if sc.kind == "stress":
        return
    att = r["attendance"]
    _fail(att["min"] <= sc.meta["attendance_expected"] <= att["max"], "expected attendance out of range")
    _fail(att["min"] <= sc.hidden["hidden_attendance_actual"] <= att["max"], "actual attendance out of range")
    _fail(to_min(r["arrival_peak"]["min"]) <= sc.hidden["hidden_arrival_peak_min"] <= to_min(r["arrival_peak"]["max"]), "arrival peak out of range")
    for k in ("hidden_w_act", "hidden_w_need", "hidden_w_dist", "hidden_w_crowd", "hidden_impact_response"):
        _fail(r["behaviour_weight"]["min"] <= sc.hidden[k] <= r["behaviour_weight"]["max"], f"{k} out of range")
    _fail(r["response_rate"]["min"] <= sc.hidden["hidden_response_rate"] <= r["response_rate"]["max"], "response rate out of range")
    nominal = {(s, i + 1): to_min(x["start"]) for s, lst in tpl["stages"].items() for i, x in enumerate(lst)}
    shift = sc.lineup.apply(lambda x: x.start_min - nominal[(x.zone_name, x.slot)], axis=1)
    _fail((shift.abs() <= r["set_shift_min"]).all(), "a set moved more than the allowed shift")


def check_table(df: pd.DataFrame, sc: Scenario, zones: pd.DataFrame, engine: str = "zone_model") -> None:
    """engine "pednstream": entrance inflow also counts people walking into the entrance zone, so
    attendance is checked by twin.night's conservation check instead."""
    check_night_table(df)
    _fail(not df.drop(columns=["stage_on", "min_to_set_start", "min_to_set_end", "act_impact"]).isna().any().any(), "missing values in the night table")
    _fail(len(df) == len(zones) * N_MIN, "night table does not have every zone and minute")
    _fail(set(df.zone_id) == set(zones.zone_id), "night table zones differ from the map")
    _fail((df[["people", "inflow", "outflow", "queue"]] >= 0).all().all(), "negative counts in the night table")
    area = df["zone_id"].map(zones.set_index("zone_id")["area_m2"])
    _fail(np.allclose(df["density"], df["people"] / area, atol=1e-3), "density is not people / area")
    ztype = df["zone_id"].map(zones.set_index("zone_id")["type"])
    stage = df["zone_id"].map(dict(zip(zones["zone_id"], stage_zones(zones))))
    dest = ~ztype.isin(["entrance", "walkway", "junction", "exit"])
    _fail((df.loc[dest, "density"] <= ADMIT_DENSITY + 1e-6).all(), "a venue, bar or stand holds more than its admission limit")
    _fail((df.loc[ztype == "entrance", "density"] <= JAM_DENSITY + 1e-6).all(), "an entrance queue exceeds jam density")
    _fail(df.loc[~stage, ["stage_on", "act_impact"]].isna().all().all(), "line-up columns filled on a zone without a stage")
    if engine == "zone_model":
        entered = df.loc[ztype == "entrance", "inflow"].sum()
        _fail(abs(entered - sc.hidden["hidden_attendance_actual"]) <= 1, "people entering do not match attendance")


def check_meta(meta: pd.DataFrame, n_pool: int) -> None:
    _fail(all(c in meta.columns for c in META_COLUMNS), "nights.csv is missing contract columns")
    _fail(meta["night_id"].is_unique, "duplicate night ids in nights.csv")
    _fail(meta["seed"].is_unique, "two nights share a seed")
    _fail((meta["split"] == "demo").sum() == 1 and (meta["split"] == "stress").sum() == 1, "need exactly one demo and one stress night")
    _fail(meta["split"].isin(["train", "val", "test", "demo", "stress"]).all(), "unknown split label")
    _fail((~meta["split"].isin(["demo", "stress"])).sum() == n_pool, "wrong number of ordinary nights")
    hidden = [c for c in meta.columns if c.startswith("hidden_")]
    _fail(meta.loc[meta.split == "demo", hidden].isna().all().all(), "demo night settings are not sealed")
