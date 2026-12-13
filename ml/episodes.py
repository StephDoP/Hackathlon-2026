"""Amber episodes: the hotspots the forecaster must warn about.

An episode is a stretch of minutes at or above amber in one zone and night. It ends after
params.txt [density] episode_gap_min minutes below amber; a shorter dip belongs to the same
episode, so one crowd surge counts once. Hotspots are judged on the hotspot level
(ml.hotspots, D-019: column="level"); the default column, density, also counts stage audiences.
"""
from __future__ import annotations

import pandas as pd

import params

COLUMNS = ["night_id", "zone_id", "start", "end", "peak", "minutes_above"]


def amber_episodes(df: pd.DataFrame, level: float | None = None, gap: int | None = None,
                   column: str = "density") -> pd.DataFrame:
    """Episodes in a night table (night_id, zone_id, t_min and `column`): one row each with the
    first and last minute at or above `level`, the peak value and the minutes above. Rows whose
    value is missing (zones that aren't scored) never make an episode."""
    d = params.load().density
    level = d.amber if level is None else level
    gap = d.episode_gap_min if gap is None else gap
    hot = df.loc[df[column] >= level, ["night_id", "zone_id", "t_min", column]]
    if hot.empty:
        return pd.DataFrame(columns=COLUMNS)
    hot = hot.sort_values(["night_id", "zone_id", "t_min"])
    prev = hot.shift()
    same = (hot.night_id == prev.night_id) & (hot.zone_id == prev.zone_id) & (hot.t_min - prev.t_min <= gap)
    episode = (~same).cumsum()
    out = hot.groupby(episode).agg(
        night_id=("night_id", "first"), zone_id=("zone_id", "first"), start=("t_min", "min"),
        end=("t_min", "max"), peak=(column, "max"), minutes_above=("t_min", "size"))
    return out.reset_index(drop=True)[COLUMNS]
