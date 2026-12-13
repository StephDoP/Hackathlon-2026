"""scripts/build_demo.py: the unseen demo night's replay. Fake nights (SIMULATED random values) and
stub models; the last test reads app/public/replays/demo.json when it has been built."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml import evaluate, hotspots
from scripts import build_demo as bd
from tests.fakes import fake_meta, fake_night, fake_zones

MINUTES = 90
NBRS = {"Z01": ["Z03"], "Z02": ["Z03"], "Z03": ["Z01", "Z02"]}


class Stub:
    """A model that forecasts the level now times a factor."""

    def __init__(self, factor: float):
        self.factor = factor

    def feature_name(self):
        return ["level"]

    def predict(self, x, num_threads=1):
        return x["level"].to_numpy(float) * self.factor


def night():
    n = fake_night(1, MINUTES)
    return n.assign(walk_density=n["density"], wait_min=np.where(n.zone_id == "Z02", 2.0, 0.0))


def zones():
    return fake_zones().set_index("zone_id")


def models(factors=(0.5, 0.8, 1.0, 1.2, 1.5)):
    return {s: {h: Stub(f) for h in (10, 20, 30)} for s, f in enumerate(factors)}


def test_forecasts_reach_the_last_minute_and_never_look_ahead():
    x = bd.demo_features(night(), fake_meta([1]), zones(), NBRS)
    assert x.t_min.min() == 15 and x.t_min.max() == MINUTES - 1
    assert set(x.zone_id) == {"Z02", "Z03"}                     # the stage (venue) is not scored
    assert not any(c.startswith("y") and c[1:].isdigit() for c in x.columns) and "amber_soon" not in x
    assert bd.looks_back_only(night(), fake_meta([1]), zones(), NBRS, at=50)


def test_an_alert_needs_three_of_five_models():
    x = pd.DataFrame({"level": [1.0, 3.0, 4.0]})
    ens = bd.ensemble(x, models(), {s: 3.5 for s in range(5)})
    assert ens["votes"].tolist() == [0, 2, 3]                   # 3.0 x (1.2, 1.5); 4.0 x (1.0, 1.2, 1.5); 0.8 x 4.0 = 3.2 < 3.5
    assert ens["p_amber"].tolist() == [0.0, 0.4, 0.6]
    assert np.allclose(ens["mean"][10], [1.0, 3.0, 4.0])
    assert np.allclose(ens["lo"][30], [0.5, 1.5, 2.0]) and np.allclose(ens["hi"][20], [1.5, 4.5, 6.0])


def test_the_eta_falls_back_to_the_alert_threshold_when_no_horizon_reaches_amber():
    ens = {"mean": {10: np.array([4.2, 3.0, 1.0]), 20: np.array([3.0, 3.6, 1.0]), 30: np.array([3.0, 3.9, 1.0])},
           "threshold": 3.5}
    eta, basis = bd.eta_minutes(ens)
    assert eta[0] == 10 and eta[1] == 20 and np.isnan(eta[2])
    assert basis.tolist() == ["amber", "alert threshold", "none"]


def build():
    lv = hotspots.add_level(night(), zones())
    x = bd.demo_features(night(), fake_meta([1]), zones(), NBRS)
    ens = bd.ensemble(x, models(), {s: 3.5 for s in range(5)})
    eps = evaluate.episodes(lv)
    names = zones()["name"].to_dict()
    fired = bd.vote_alerts(x, ens, eps, names)
    links = pd.DataFrame({"link_id": ["L1", "L2"], "from_node": [1, 2], "to_node": [2, 3], "width_m": [4.0, 6.0]})
    lineup = pd.DataFrame({"zone_id": ["Z01"], "act": ["Act A"], "start_min": [20], "end_min": [50], "impact": [0.8]})
    cube = bd.fc_cube(x, ens, ["Z01", "Z02", "Z03"], MINUTES)
    out = bd.replay(1, lv, np.ones((2, MINUTES)), cube, zones(), links, lineup, fired,
                    bd.hotspot_list(eps, fired, 1, names), {"check": {"same_as_stored_table": True}})
    return out, fired


def test_the_replay_has_one_frame_a_minute_and_nulls_where_zones_are_not_scored():
    out, fired = build()
    json.dumps(out, allow_nan=False)                            # valid JSON for the browser
    assert out["meta"]["unseen"] is True and out["meta"]["label"] == "SIMULATED"
    assert [z["scored"] for z in out["zones"]] == [False, True, True]
    assert len(out["frames"]) == MINUTES and [f["t"] for f in out["frames"]] == list(range(MINUTES))
    for f in out["frames"]:
        assert all(len(f[k]) == 3 for k in ("people", "density", "queue", "level", "wait"))
        assert len(f["link_people"]) == 2
        assert f["level"][0] is None and f["level"][1] is not None
        if f["t"] < 15:
            assert f["fc"] == []
        else:
            assert f["fc"][0] is None and len(f["fc"][1]) == 10 and len(f["fc"][2]) == 10
            assert f["fc"][1][1] <= f["fc"][1][0] <= f["fc"][1][2]   # band around the mean
    for a in fired:
        assert a["votes"] >= bd.VOTES and a["zone_id"] != "Z01"
        assert a["outcome"] in ("warned", "false") and (a["warned_min"] is None) == (a["outcome"] == "false")
        assert a["level"] in ("amber", "red") and 0 <= a["p_amber"] <= 1


DEMO = Path(__file__).resolve().parents[1] / "app" / "public" / "replays" / "demo.json"


@pytest.mark.skipif(not DEMO.exists(), reason="demo.json not built yet (python -m scripts.build_demo)")
def test_the_built_demo_night():
    assert DEMO.stat().st_size < bd.MAX_MB * 1e6
    out = json.loads(DEMO.read_text(encoding="utf-8"))
    assert out["meta"]["unseen"] is True and out["meta"]["night"].startswith("101")
    assert len(out["frames"]) == out["meta"]["minutes"] == 570
    scored = [z["scored"] for z in out["zones"]]
    for f in out["frames"][15:]:
        assert [v is not None for v in f["level"]] == scored
        assert [v is not None for v in f["fc"]] == scored
        assert len(f["link_people"]) == len(out["links"])
    assert all(a["outcome"] in ("warned", "false") for a in out["alerts"])
