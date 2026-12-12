"""params.txt and params.py: the global parameters."""
import matplotlib

matplotlib.use("Agg")   # the workshop imports pyplot; tests open no windows

import pytest
import yaml
from pednstream_workshop.tools import make_network

import params

# A valid file with the values of 12 Dec, independent of later edits to params.txt
VALID = """
[night]
start = "18:00"
end = "03:30"

[split]
train = 0.70
val = 0.15
test = 0.15

[engine]
unit_time = 10
free_flow_speed = 1.1
width = 3.0
k_critical = 2.0
k_jam = 6.0
gamma = 0.01
short_links = "error"
origin_queue = true
release_lone_walkers = true
release_turn_remainders = true

[route_choice]
k_paths = 2
temp = 5.0
alpha = 1.0
beta = 2.0
omega = 1.0
std_dev = 0.0
"""


def write(tmp_path, text):
    path = tmp_path / "params.txt"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_repo_file_is_valid():
    p = params.load(params.FILE)
    assert p.night.minutes > 0 and p.engine.unit_time > 0


def test_values_and_types(tmp_path):
    p = params.load(write(tmp_path, VALID))
    assert p.night.start_min == 18 * 60 and p.night.minutes == 570
    assert p.split.fractions == (0.70, 0.15, 0.15)
    assert p.engine.unit_time == 10.0 and isinstance(p.engine.unit_time, float)
    assert p.engine.origin_queue is True and p.route_choice.k_paths == 2


@pytest.mark.parametrize("old, new, message", [
    ("unit_time = 10", "unit_tme = 10", r"unknown \['unit_tme'\], missing \['unit_time'\]"),
    ("[route_choice]", "[routes]", r"unknown \['routes'\], missing \['route_choice'\]"),
    ("k_paths = 2", "k_paths = 2.5", "k_paths must be int"),
    ("origin_queue = true", "origin_queue = 1", "origin_queue must be bool"),
    ('short_links = "error"', "short_links = error", "Text values need quotes"),
    ('short_links = "error"', 'short_links = "clip"', "short_links must be"),
    ("train = 0.70", "train = 0.80", "add up to 1"),
    ("k_jam = 6.0", "k_jam = 2.0", "must be above k_critical"),
    ('end = "03:30"', 'end = "3h30"', "HH:MM"),
])
def test_mistakes_are_refused(tmp_path, old, new, message):
    with pytest.raises(ValueError, match=message):
        params.load(write(tmp_path, VALID.replace(old, new)))


def test_hack_params_points_to_another_file(tmp_path, monkeypatch):
    monkeypatch.setenv("HACK_PARAMS", str(write(tmp_path, VALID.replace("unit_time = 10", "unit_time = 20"))))
    assert params.load().engine.unit_time == 20.0


def test_network_kwargs_reach_the_network_file(tmp_path):
    p = params.load(write(tmp_path, VALID))
    folder = make_network("0-1 1-2", {0: (0, 0), 1: (60, 0), 2: (120, 0)}, [0, 2], [0, 2],
                          folder=tmp_path / "net", **params.network_kwargs(p))
    cfg = yaml.safe_load((folder / "sim_params.yaml").read_text())
    sim = cfg["simulation"]
    assert sim["simulation_steps"] == 3420 and sim["unit_time"] == 10.0 and sim["origin_queue"] is True
    assert cfg["default_link"]["k_jam"] == 6.0 and sim["path_finder"]["temp"] == 5.0
    assert cfg["default_link"]["release_lone_walkers"] is True and sim["release_turn_remainders"] is True
    assert all(d == {"pattern": "constant", "base_lambda": 0} for d in cfg["demand"].values())
