"""Global parameters from params.txt (repo root): change them there, not in the code.

    import params
    P = params.load()          # checked; HACK_PARAMS=<path> reads another file instead
    P.engine.unit_time         # 10.0
    make_network(corridors, positions, origins, destinations, **params.network_kwargs())

params.txt uses TOML syntax. load() refuses unknown, missing or mistyped names, so a typo
never goes unnoticed. Each process reads a file once (cached).
"""
import os
import tomllib
from dataclasses import dataclass, fields, is_dataclass
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parent / "params.txt"
DAY_MIN = 24 * 60


def clock_minutes(text: str) -> int:
    """'18:00' -> 1080."""
    try:
        hours, minutes = (int(x) for x in text.split(":"))
    except ValueError:
        raise ValueError(f"times are HH:MM, got {text!r}") from None
    if not (0 <= hours < 24 and 0 <= minutes < 60):
        raise ValueError(f"times are HH:MM, got {text!r}")
    return 60 * hours + minutes


@dataclass(frozen=True)
class Night:
    start: str
    end: str

    def __post_init__(self):
        for text in (self.start, self.end):
            clock_minutes(text)

    @property
    def start_min(self) -> int:
        return clock_minutes(self.start)

    @property
    def minutes(self) -> int:
        """Length of the night in minutes; the end may be after midnight."""
        return (clock_minutes(self.end) - self.start_min) % DAY_MIN or DAY_MIN


@dataclass(frozen=True)
class Split:
    train: float
    val: float
    test: float

    def __post_init__(self):
        if min(self.fractions) <= 0 or abs(sum(self.fractions) - 1) > 1e-9:
            raise ValueError(f"train, val and test must be above 0 and add up to 1, got {self.fractions}")

    @property
    def fractions(self) -> tuple:
        return (self.train, self.val, self.test)


@dataclass(frozen=True)
class Density:
    green: float
    amber: float
    red: float
    episode_gap_min: int

    def __post_init__(self):
        if not 0 < self.green < self.amber < self.red:
            raise ValueError(f"need 0 < green < amber < red, got {self.green}, {self.amber} and {self.red}")
        if self.episode_gap_min < 1:
            raise ValueError(f"episode_gap_min must be 1 or more, got {self.episode_gap_min}")


@dataclass(frozen=True)
class Hotspots:
    not_scored: list
    wait_amber_min: float
    wait_red_min: float

    def __post_init__(self):
        if any(type(t) is not str for t in self.not_scored):
            raise ValueError(f"not_scored must list zone types in quotes, got {self.not_scored}")
        if not 0 < self.wait_amber_min < self.wait_red_min:
            raise ValueError(f"need 0 < wait_amber_min < wait_red_min, got {self.wait_amber_min} and {self.wait_red_min}")


@dataclass(frozen=True)
class Forecast:
    horizons: list
    history_min: int

    def __post_init__(self):
        h = self.horizons
        if not h or any(type(x) is not int or x < 1 for x in h) or sorted(set(h)) != h:
            raise ValueError(f"horizons must be whole minutes above 0, rising, got {h}")
        if self.history_min < 1:
            raise ValueError(f"history_min must be 1 or more, got {self.history_min}")


@dataclass(frozen=True)
class Alerts:
    false_per_night: float
    lead_min: int

    def __post_init__(self):
        if self.false_per_night < 0:
            raise ValueError(f"false_per_night must be 0 or more, got {self.false_per_night}")
        if self.lead_min < 1:
            raise ValueError(f"lead_min must be 1 or more, got {self.lead_min}")


@dataclass(frozen=True)
class LightGBM:
    num_leaves: int
    learning_rate: float
    n_estimators: int
    early_stopping_rounds: int
    min_child_samples: int
    subsample: float
    subsample_freq: int
    colsample_bytree: float
    n_jobs: int

    def __post_init__(self):
        for name in ("num_leaves", "n_estimators", "early_stopping_rounds", "min_child_samples", "n_jobs"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name} must be 1 or more, got {getattr(self, name)}")
        for name in ("learning_rate", "subsample", "colsample_bytree"):
            if not 0 < getattr(self, name) <= 1:
                raise ValueError(f"{name} must be above 0 and at most 1, got {getattr(self, name)}")

    def model_kwargs(self) -> dict:
        """LGBMRegressor arguments (early stopping is a callback, not an argument)."""
        return {f.name: getattr(self, f.name) for f in fields(self) if f.name != "early_stopping_rounds"}


@dataclass(frozen=True)
class Engine:
    unit_time: float
    free_flow_speed: float
    width: float
    k_critical: float
    k_jam: float
    gamma: float
    short_links: str
    origin_queue: bool
    release_lone_walkers: bool
    release_turn_remainders: bool
    share_walkway_ends: bool

    def __post_init__(self):
        for name in ("unit_time", "free_flow_speed", "width", "k_critical"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be above 0, got {getattr(self, name)}")
        if self.k_jam <= self.k_critical:
            raise ValueError(f"k_jam ({self.k_jam}) must be above k_critical ({self.k_critical})")
        if self.gamma < 0:
            raise ValueError(f"gamma must be 0 or more, got {self.gamma}")
        if self.short_links not in ("error", "floor"):
            raise ValueError(f'short_links must be "error" or "floor", got {self.short_links!r}')


@dataclass(frozen=True)
class RouteChoice:
    k_paths: int
    temp: float
    alpha: float
    beta: float
    omega: float
    std_dev: float

    def __post_init__(self):
        if self.k_paths < 1:
            raise ValueError(f"k_paths must be 1 or more, got {self.k_paths}")
        for name in ("temp", "alpha", "beta", "omega", "std_dev"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be 0 or more, got {getattr(self, name)}")


@dataclass(frozen=True)
class Params:
    night: Night
    split: Split
    density: Density
    hotspots: Hotspots
    forecast: Forecast
    alerts: Alerts
    lightgbm: LightGBM
    engine: Engine
    route_choice: RouteChoice


def load(path: str | Path | None = None) -> Params:
    """The parameters from `path`, else from the file named in HACK_PARAMS, else params.txt."""
    return _read(Path(path or os.environ.get("HACK_PARAMS") or FILE).resolve())


@lru_cache(maxsize=None)
def _read(path: Path) -> Params:
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except tomllib.TOMLDecodeError as err:
        raise ValueError(f'{path.name}: {err}. Text values need quotes, e.g. short_links = "error"') from None
    return _build(Params, raw, path.name)


def _build(cls, raw: dict, where: str):
    """cls(**raw), refusing unknown, missing or mistyped names; ints are fine as floats."""
    kinds = {f.name: f.type for f in fields(cls)}
    unknown, missing = sorted(set(raw) - set(kinds)), sorted(set(kinds) - set(raw))
    if unknown or missing:
        raise ValueError(f"{where}: unknown {unknown}, missing {missing}; expected {sorted(kinds)}")
    values = {}
    for name, kind in kinds.items():
        value = raw[name]
        if is_dataclass(kind):
            if not isinstance(value, dict):
                raise ValueError(f"{where}: {name} must be a [{name}] section")
            values[name] = _build(kind, value, f"{where} [{name}]")
            continue
        if kind is float and type(value) is int:
            value = float(value)
        if type(value) is not kind:
            raise ValueError(f"{where}: {name} must be {kind.__name__}, got {value!r}")
        values[name] = value
    try:
        return cls(**values)
    except ValueError as err:
        raise ValueError(f"{where}: {err}") from None


def network_kwargs(p: Params | None = None) -> dict:
    """make_network() arguments for a festival site: the night's length, walking, route choice
    and the engine settings. Arrivals come from the twin, so the network makes none (demand "zero")."""
    p = p or load()
    e, r = p.engine, p.route_choice
    return {
        "minutes": p.night.minutes,
        "unit_time": e.unit_time,
        "free_flow_speed": e.free_flow_speed,
        "width": e.width,
        "k_paths": r.k_paths,
        "short_links": e.short_links,
        "demand": "zero",
        "origin_queue": e.origin_queue,
        "release_turn_remainders": e.release_turn_remainders,
        "share_walkway_ends": e.share_walkway_ends,
        "link_defaults": {"k_critical": e.k_critical, "k_jam": e.k_jam, "gamma": e.gamma,
                          "release_lone_walkers": e.release_lone_walkers},
        "route_choice": {"temp": r.temp, "alpha": r.alpha, "beta": r.beta, "omega": r.omega,
                         "std_dev": r.std_dev},
    }
