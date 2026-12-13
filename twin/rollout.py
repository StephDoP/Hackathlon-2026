"""Roll-outs (M2): save a night at minute t and replay the next minutes with and without a change. SIMULATED.

    snaps = snapshots(night_scenario(7), [200, 260])      # run night 7 once, save it at 21:20 and 22:20
    base = replay(snaps[200], 30)                          # the next 30 minutes as they were
    deal = replay(snaps[200], 30, change)                  # ... with change(net, behaviour) applied first
    compare(base, deal, 200, 30, zone_k)                   # what the change did

A snapshot is copy.deepcopy of the network and the behaviour plus numpy's global random state
(the engine draws from it), taken before the step that starts the minute. Two replays of one
snapshot are identical, so "with" and "without" differ only by the change. A replay follows the
original night closely, not to the last person (see tests/test_m2_night.py).
"""
from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml.data import hack_data
from twin import schedule
from twin.night import STEPS_PER_MIN, Behaviour, run_night
from twin.schedule import N_MIN, Scenario


@dataclass
class Snapshot:
    minute: int                  # the minute the replay starts with (0 = 18:00)
    net: object
    beh: Behaviour
    rng_state: tuple


class _Done(Exception):
    """Stops a night once its last snapshot is taken."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def night_scenario(night_id: int, folder: Path | None = None) -> tuple[Scenario, pd.DataFrame, dict]:
    """Rebuild night `night_id` of a dataset folder (default HACK_DATA/nights) exactly as
    scripts/make_nights.py made it: (scenario, zones, template). Fails if the zones or the
    template changed since."""
    folder = Path(folder or hack_data() / "nights")
    gen = json.loads((folder / "generation.json").read_text(encoding="utf-8"))
    zones_path = schedule.TWIN / gen["zones_file"]
    if _sha(zones_path) != gen["zones_sha"] or _sha(schedule.TEMPLATE) != gen["template_sha"]:
        raise ValueError(f"{zones_path.name} or the template changed since {folder} was made")
    n, seed = gen["nights"], gen["base_seed"] * 1_000_000 + night_id
    kind = {n + 1: "demo", n + 2: "stress"}.get(night_id, "pool")
    tpl = schedule.load_template(scenario=None if gen["scenario"] == "realistic" else gen["scenario"])
    zones = schedule.load_zones(zones_path)
    np.random.seed(seed % 2**32)
    return schedule.randomise_night(night_id, seed, tpl, zones, kind), zones, tpl


def snapshots(sc: Scenario, zones: pd.DataFrame, tpl: dict, minutes: list[int]) -> dict[int, Snapshot]:
    """Run the night once up to the last of `minutes` and save it at each of them."""
    at = {STEPS_PER_MIN * m + 1: m for m in sorted(set(minutes)) if 0 < m < N_MIN}
    saved: dict[int, Snapshot] = {}

    def hook(net, t, beh):
        if t in at:
            saved[at[t]] = Snapshot(at[t], copy.deepcopy(net), copy.deepcopy(beh), np.random.get_state())
            if len(saved) == len(at):
                raise _Done
        beh(net, t)

    try:
        run_night(sc, zones, tpl, on_step=hook)
    except _Done:
        pass
    return saved


def replay(snap: Snapshot, minutes: int, change=None, seed: int | None = None) -> Behaviour:
    """Replay `minutes` minutes from a snapshot (on copies; the snapshot is unchanged) and return
    the behaviour, whose .out holds them. change(net, beh) runs first, e.g. to start a deal.
    seed: None continues the night's own random draws; a number draws afresh from there (the same
    seed with and without a change gives common random numbers, for a fairer comparison)."""
    net, beh = copy.deepcopy(snap.net), copy.deepcopy(snap.beh)
    if change is not None:
        change(net, beh)
    if seed is None:
        np.random.set_state(snap.rng_state)
    else:
        np.random.seed(seed)
        beh.rng = np.random.default_rng([seed, 3])
    t0 = STEPS_PER_MIN * snap.minute + 1
    last = min(t0 + STEPS_PER_MIN * minutes, net.simulation_steps - 1)
    for s in range(t0, last + 1):     # the call at step 6m+1 records minute m-1
        beh(net, s)
        if s < last:
            net.network_loading(s)
    return beh


def window(beh: Behaviour, m0: int, minutes: int) -> tuple[np.ndarray, np.ndarray]:
    """People and density per zone (rows) and minute (columns) from m0, as in the night table."""
    m1 = min(m0 + minutes, beh.recorded)
    people = beh.out["people"][:, m0:m1].round()
    return people, people / beh.L.area[:, None]


def measures(beh: Behaviour, m0: int, minutes: int, zone_k: int) -> dict:
    """Crowding over the replayed minutes.
    over_pm: people over the amber limit (people - amber x area, where positive), summed over
    every zone and minute, so a hotspot moved elsewhere still counts; over_red_pm the same over
    the red limit; at the target zone: its own over_pm, peak density and minutes at amber or above."""
    d = params.load().density
    p, rho = window(beh, m0, minutes)
    area = beh.L.area[:, None]
    over, over_red = np.maximum(p - d.amber * area, 0), np.maximum(p - d.red * area, 0)
    return {"over_pm": float(over.sum()), "over_red_pm": float(over_red.sum()), "zone_over_pm": float(over[zone_k].sum()),
            "peak": float(rho[zone_k].max()), "amber_min": int((rho[zone_k] >= d.amber).sum()),
            "hot_zones": set(np.flatnonzero((rho >= d.amber).any(axis=1)).tolist())}


def compare(base: Behaviour, other: Behaviour, m0: int, minutes: int, zone_k: int) -> dict:
    """What a change did over the replayed minutes, against the replay without it (see measures).
    new_hot: zones at amber or above with the change that were not without it."""
    b, w = measures(base, m0, minutes, zone_k), measures(other, m0, minutes, zone_k)
    out = {f"{k}_{n}": v[k] for k in ("over_pm", "over_red_pm", "zone_over_pm", "peak", "amber_min")
           for n, v in (("base", b), ("deal", w))}
    out["over_pm_cut"] = b["over_pm"] - w["over_pm"]
    out["new_hot"] = ",".join(base.L.zid[z] for z in sorted(w["hot_zones"] - b["hot_zones"]))
    return out
