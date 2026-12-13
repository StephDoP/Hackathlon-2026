"""ml/playbook.py: recurring hotspots over many nights, matched to contracts/kb.csv. Planted fake
patterns (SIMULATED), the real knowledge base."""
import json

import numpy as np
import pandas as pd

from ml import data, playbook

NIGHTS = 12
ZONES = pd.DataFrame({"zone_id": ["W", "T", "V"], "name": ["Walk", "Loo", "Stage"],
                      "type": ["walkway", "toilets", "venue"], "area_m2": [100.0, 50.0, 400.0]}).set_index("zone_id")


def level_table(walk_peak: float = 4.5) -> pd.DataFrame:
    """Walk at amber 30-40 on every night, Loo at amber 50-55 on 11 nights, the stage never scored."""
    rows = []
    for n in range(1, NIGHTS + 1):
        t = np.arange(90)
        walk = np.where((t >= 30) & (t <= 40), walk_peak, 1.0)
        loo = np.where((t >= 50) & (t <= 55) & (n != 1), 4.2, 1.0)
        for z, lv in (("W", walk), ("T", loo), ("V", np.full(90, np.nan))):
            rows.append(pd.DataFrame({"night_id": n, "zone_id": z, "t_min": t, "level": lv}))
    return pd.concat(rows, ignore_index=True)


LINEUPS = pd.DataFrame({"night_id": range(1, NIGHTS + 1), "zone_id": "V", "start_min": 0, "end_min": 25, "impact": 0.9})
ARRIVALS = pd.DataFrame({"night_id": np.repeat(range(1, NIGHTS + 1), 90), "t_min": np.tile(np.arange(90), NIGHTS),
                         "arrivals": np.tile(np.where(np.arange(90) == 45, 500, 10), NIGHTS)})


def recs(walk_peak: float = 4.5) -> dict:
    return playbook.recommendations(level_table(walk_peak), ZONES, LINEUPS, ARRIVALS, playbook.load_kb(), {}, NIGHTS)


def test_patterns_count_nights_and_typical_times_and_skip_unscored_zones():
    pats = playbook.patterns(level_table(), ZONES).set_index("zone_id")
    assert list(pats.index) == ["W", "T"]
    assert pats.at["W", "nights"] == 12 and pats.at["T", "nights"] == 11
    assert (pats.at["W", "start"], pats.at["W", "end"]) == (30, 40)
    assert pats.at["W", "level"] == "amber"


def test_each_pattern_gets_the_matching_solution_started_before_the_typical_start():
    out = recs()
    json.dumps(out, allow_nan=False)
    assert out["source"] == "twin_playbook" and out["nights_analysed"] == NIGHTS and out["tested_in_twin"] is False
    by_zone = {r["zone_id"]: r for r in out["recommendations"]}
    assert by_zone["W"]["kb_id"] == "S03" and by_zone["T"]["kb_id"] == "S02"   # walkway route; toilets info
    kb = playbook.load_kb().set_index("id")
    assert by_zone["W"]["start_clock"] == data.clock(30 - int(kb.at["S03", "setup_min"]) - playbook.LEAD_MIN)
    for r in out["recommendations"]:
        assert "effect" not in r and r["tested_in_twin"] is False
        assert r["pattern"]["nights_total"] == NIGHTS and r["confidence"] in ("low", "medium")
    assert [r["rank"] for r in out["recommendations"]] == list(range(1, len(out["recommendations"]) + 1))


def test_reasons_name_the_set_that_ends_and_the_arrival_peak():
    reasons = {r["zone_id"]: r["pattern"]["main_reasons"] for r in recs()["recommendations"]}
    assert reasons["W"][0] == "a set ends at Stage in the 30 min before (12 of 12 nights)"
    assert any(x.startswith("arrivals peak") and "(11 of 11 nights)" in x for x in reasons["T"])


def test_a_red_pattern_gets_a_red_solution():
    w = next(r for r in recs(walk_peak=5.3)["recommendations"] if r["zone_id"] == "W")
    assert w["pattern"]["level"] == "red" and w["kb_id"] == "S05"
