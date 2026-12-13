"""Intake check for a delivery of nights: python -m scripts.check_data <folder> [--accept]

Checks the files against the contract (PLAN, Contracts), then prints a data-quality report for
M2 and saves it as quality_report.md in the delivery. --accept copies a passing delivery into
HACK_DATA/nights/; with --overwrite the nights already there are first moved aside to
HACK_DATA/nights_replaced_<time>/, never deleted. Every night comes from the twin, so all of it
is SIMULATED.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml import data
from ml.episodes import amber_episodes
from ml.evaluate import NEW_LOOKBACK, level_before
from ml.hotspots import LEVEL, add_level, rule_text
from ml.zones import load_zones

VALUES = ["people", "density", "inflow", "outflow", "queue"]
META_COLUMNS = ["night_id", "seed", "split", "attendance_expected", "arrival_profile",
                "headliner_zone", "headliner_start", "headliner_impact"]
DENSITY_TOLERANCE = (0.01, 1e-3)  # density = people / area within 1%, or 0.001 people/m2
SEEDS = range(5)                  # the 5 splits of the evaluation protocol
MIN_TEST_EPISODES = 20            # fewer amber episodes in a seed's test nights: metrics too noisy
SHOW = 5                          # examples per problem
NIGHT_FILE = re.compile(r"night_(\d+)\.parquet")


def read_delivery(folder: Path) -> tuple[pd.DataFrame | None, pd.DataFrame | None, list[str]]:
    """All night tables as one frame, nights.csv, and problems with the files themselves."""
    if not (folder / "nights.csv").exists():
        return None, None, [f"no nights.csv in {folder}"]
    meta = pd.read_csv(folder / "nights.csv")
    problems, files = [], {}
    for p in sorted(folder.glob("night_*.parquet")):
        m = NIGHT_FILE.fullmatch(p.name)
        if m and p.name == data.night_path(int(m.group(1))).name:
            files[int(m.group(1))] = p
        else:
            problems.append(f"{p.name}: night tables are named like night_0001.parquet")
    listed = set(meta["night_id"].astype(int)) if "night_id" in meta else set()
    if missing := sorted(listed - set(files)):
        problems.append(f"nights.csv lists nights without a table: {missing[:SHOW]}")
    if extra := sorted(set(files) - listed):
        problems.append(f"tables missing from nights.csv: {extra[:SHOW]}")
    if not files:
        return None, meta, problems + [f"no night_*.parquet files in {folder}"]
    tables = []
    for night_id, path in files.items():
        t = pd.read_parquet(path)
        if missing := [c for c in data.NIGHT_COLUMNS if c not in t.columns]:
            problems.append(f"{path.name} is missing columns: {missing}")
        if "night_id" in t and (t["night_id"] != night_id).any():
            problems.append(f"{path.name}: its night_id column doesn't match the file name")
        tables.append(t)
    return pd.concat(tables, ignore_index=True), meta, problems


def check_meta(meta: pd.DataFrame) -> list[str]:
    """nights.csv: contract columns, unique ids, one demo and one stress night, hidden settings."""
    if missing := [c for c in META_COLUMNS if c not in meta.columns]:
        return [f"nights.csv is missing columns: {missing}"]
    problems = []
    if meta["night_id"].duplicated().any():
        problems.append("nights.csv repeats night ids")
    for kind in data.HELD_OUT:
        if (n := int((meta["split"] == kind).sum())) != 1:
            problems.append(f"nights.csv needs exactly one {kind} night, has {n}")
    if not any(c.startswith(data.HIDDEN_PREFIX) for c in meta.columns):
        problems.append("nights.csv has no hidden_* columns (the twin's behaviour settings)")
    return problems


def check_tables(df: pd.DataFrame, zones: pd.DataFrame, minutes: int) -> list[str]:
    """Night tables: contract columns, known zones, every zone and minute, density = people / area,
    no missing or negative values."""
    if missing := [c for c in data.NIGHT_COLUMNS if c not in df.columns]:
        return [f"night tables are missing columns: {missing}"]
    df = df.assign(zone_id=df["zone_id"].astype(str))
    problems = []
    if unknown := sorted(set(df["zone_id"]) - set(zones.index)):
        problems.append(f"unknown zone ids (not in zones.csv): {unknown[:SHOW]}")
    if df.duplicated(data.KEYS).any():
        problems.append("repeated (night_id, zone_id, t_min) rows")
    zones_per_night = df.groupby("night_id")["zone_id"].nunique()
    if short := sorted(zones_per_night.index[zones_per_night < len(zones)]):
        problems.append(f"nights without every zone of zones.csv: {short[:SHOW]}")
    span = df.groupby(["night_id", "zone_id"])["t_min"].agg(["min", "max", "nunique"])
    gaps = span[(span["min"] != 0) | (span["max"] != minutes - 1) | (span["nunique"] != minutes)]
    if len(gaps):
        problems.append(f"{len(gaps)} night-zone pairs lack some of minutes 0 to {minutes - 1}, "
                        f"e.g. {list(gaps.index[:SHOW])}")
    values = VALUES + [c for c in data.OPTIONAL_COLUMNS if c in df.columns]
    if nan := [c for c in values if df[c].isna().any()]:
        problems.append(f"missing values in {nan}")
    if negative := [c for c in values if (df[c] < 0).any()]:
        problems.append(f"negative values in {negative}")
    problems += check_density(df, zones)
    if "walk_density" in df.columns and (below := df["walk_density"] < df["density"] - DENSITY_TOLERANCE[1]).any():
        problems.append(f"{int(below.sum())} rows where walk_density is below density, "
                        f"e.g. {df.loc[below, data.KEYS].head(SHOW).values.tolist()}")
    return problems


def check_density(df: pd.DataFrame, zones: pd.DataFrame) -> list[str]:
    known = df[df["zone_id"].isin(zones.index)]
    expected = known["people"] / known["zone_id"].map(zones["area_m2"])
    rel, absolute = DENSITY_TOLERANCE
    bad = (known["density"] - expected).abs() > np.maximum(rel * expected.abs(), absolute)
    if not bad.any():
        return []
    rows = known.loc[bad, data.KEYS].head(SHOW).values.tolist()
    return [f"{int(bad.sum())} rows where density isn't people / area_m2, e.g. {rows}"]


def new_hotspot_counts(df: pd.DataFrame, eps: pd.DataFrame) -> dict[str, int]:
    """Episodes by the zone's level NEW_LOOKBACK minutes before they start: from green, from
    green or above, or too early in the night to tell (as ml.evaluate counts new hotspots)."""
    before = level_before(df, eps)
    green = params.load().density.green
    return {"green": int((before < green).sum()), "not green": int((before >= green).sum()),
            "too early": int(np.isnan(before).sum())}


def by_zone_type(df: pd.DataFrame, eps: pd.DataFrame, zones: pd.DataFrame, nights: int,
                 column: str = LEVEL) -> pd.DataFrame:
    d = params.load().density
    rows = df.assign(type=df["zone_id"].map(zones["type"]))
    table = rows.groupby("type").agg(zones=("zone_id", "nunique"),
                                     amber_pct=(column, lambda x: 100 * (x >= d.amber).mean()),
                                     red_pct=(column, lambda x: 100 * (x >= d.red).mean()))
    eps = eps.assign(type=eps["zone_id"].map(zones["type"]))
    table["episodes"] = eps.groupby("type").size().reindex(table.index, fill_value=0)
    table["per_night"] = table["episodes"] / nights
    return table.sort_values("episodes", ascending=False)


def longest_waits(scored: pd.DataFrame, zones: pd.DataFrame) -> list[str]:
    """The longest queue wait by scored zone type (walkways have no queue), if the nights have
    wait_min."""
    kind = scored["zone_id"].map(zones["type"])
    if "wait_min" not in scored or not (kind != "walkway").any():
        return []
    longest = scored[kind != "walkway"].groupby(kind)["wait_min"].max().round(1).sort_values(ascending=False)
    return ["- Longest wait in a queue (wait_min), by zone type: "
            + ", ".join(f"{t} {w:g} min" for t, w in longest.items()) + "."]


def with_level(df: pd.DataFrame, ids, zones: pd.DataFrame) -> pd.DataFrame:
    """These nights' rows with the hotspot level (ml.hotspots)."""
    return add_level(df[df["night_id"].isin(ids)].assign(zone_id=lambda x: x["zone_id"].astype(str)), zones)


def episodes_in_test_nights(meta: pd.DataFrame, eps: pd.DataFrame) -> list[int]:
    """Amber episodes in the test nights of each of the 5 splits."""
    return [int(eps["night_id"].isin(data.split_ids(meta, seed)["test"]).sum()) for seed in SEEDS]


def quality_report(df: pd.DataFrame, meta: pd.DataFrame, zones: pd.DataFrame, label: str) -> str:
    """The data-quality report for M2, on the ordinary nights (the demo night is not looked at).
    Hotspots are judged as ml/ judges them: on the hotspot level, never in stage zones (D-019)."""
    meta = data.drop_hidden(meta)
    ordinary = meta.loc[~meta["split"].isin(data.HELD_OUT), "night_id"]
    stress = meta.loc[meta["split"] == "stress", "night_id"]
    night = with_level(df, ordinary, zones)
    scored, stage = night[night[LEVEL].notna()], night[night[LEVEL].isna()]
    eps = amber_episodes(night, column=LEVEL)
    per_night = eps.groupby("night_id").size().reindex(ordinary, fill_value=0)
    per_zone = eps.groupby("zone_id").agg(episodes=("start", "size"), nights=("night_id", "nunique"))
    per_zone = per_zone.sort_values("episodes", ascending=False).head(SHOW)
    types = by_zone_type(scored, eps, zones, len(ordinary))
    fresh = new_hotspot_counts(night, eps)
    tests = episodes_in_test_nights(meta, eps)
    stress_eps = len(amber_episodes(with_level(df, stress, zones), column=LEVEL))
    d = params.load().density
    lines = [
        f"# Data quality report ({now()} Bucharest)",
        f"{label}. {len(ordinary)} ordinary nights, {df['zone_id'].nunique()} zones "
        f"({scored['zone_id'].nunique()} scored); amber {d.amber:g} and red {d.red:g} people/m2; an episode "
        f"ends after {d.episode_gap_min} min below amber.",
        rule_text(df),
        "",
        f"- Amber episodes per night: median {per_night.median():g}, min {per_night.min()}, "
        f"max {per_night.max()}; calm nights (none): {int((per_night == 0).sum())} of {len(ordinary)}.",
        f"- Scored zone-minutes at amber or above: {100 * (scored[LEVEL] >= d.amber).mean():.2f}%; "
        f"at red: {100 * (scored[LEVEL] >= d.red).mean():.2f}%.",
        f"- Where episodes start, {NEW_LOOKBACK} min before: from green (below {d.green:g}) "
        f"{fresh['green']}, from {d.green:g} or more {fresh['not green']}, too early to tell "
        f"{fresh['too early']}. The green ones are the new hotspots that persistence can't see coming.",
        f"- Test nights' amber episodes for split seeds 0 to 4: {tests} "
        f"({'enough' if min(tests) >= MIN_TEST_EPISODES else f'under {MIN_TEST_EPISODES}: ask M2 for more nights'}).",
        f"- Stress night: {stress_eps} amber episodes. Demo night: format checked only.",
        *longest_waits(scored, zones),
    ]
    if len(stage):
        lines.append(f"- Stage audiences (not scored, never hotspots): density at amber in "
                     f"{100 * (stage['density'] >= d.amber).mean():.2f}% of their zone-minutes, "
                     f"{len(amber_episodes(stage))} episodes; expected during sets.")
    lines += ["", "By zone type (scored zones, hotspot level):", "```", types.round(2).to_string(), "```",
              "Zones with the most episodes:", "```",
              per_zone.assign(name=zones["name"].reindex(per_zone.index)).to_string(), "```"]
    if never := [t for t, n in types["episodes"].items() if n == 0]:
        lines.append(f"Never at amber: {', '.join(never)}. The forecaster can't learn hotspots there.")
    return "\n".join(lines)


def accept(folder: Path, overwrite: bool) -> Path:
    """Copy the delivery's files into HACK_DATA/nights/. A delivery already there stays unless
    --overwrite, which moves the whole folder aside (so no old file mixes with the new ones)."""
    dest = data.hack_data() / "nights"
    if dest.exists() and any(dest.iterdir()):
        if not overwrite:
            raise SystemExit(f"{dest} already holds a delivery; add --overwrite to move it aside and accept this one")
        aside = dest.with_name(f"nights_replaced_{pd.Timestamp.now(tz='Europe/Bucharest'):%Y%m%d-%H%M%S}")
        dest.rename(aside)
        print(f"Moved the previous delivery to {aside}")
    dest.mkdir(parents=True, exist_ok=True)
    for path in folder.iterdir():
        if path.is_file():
            shutil.copy2(path, dest / path.name)
    stamp = {"from": str(folder), "accepted_bucharest": now(), "label": label_of(folder)}
    (dest / "delivery.json").write_text(json.dumps(stamp, indent=2), encoding="utf-8")
    return dest


def now() -> str:
    """The event's local time (the laptops' clocks may be on another zone)."""
    return pd.Timestamp.now(tz="Europe/Bucharest").strftime("%Y-%m-%d %H:%M")


def label_of(folder: Path) -> str:
    gen = folder / "generation.json"
    if gen.exists():
        return json.loads(gen.read_text(encoding="utf-8")).get("label", "SIMULATED")
    return "SIMULATED"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path, help="the delivery: night_*.parquet and nights.csv")
    ap.add_argument("--zones", type=Path, help="zones.csv (default: contracts/zones.csv)")
    ap.add_argument("--accept", action="store_true", help="copy a passing delivery into HACK_DATA/nights/")
    ap.add_argument("--overwrite", action="store_true",
                    help="with --accept: move the nights there aside to nights_replaced_<time>/ first")
    args = ap.parse_args(argv)
    zones = load_zones(args.zones)
    df, meta, problems = read_delivery(args.folder)
    if meta is not None:
        problems += check_meta(meta)
    if df is not None:
        problems += check_tables(df, zones, params.load().night.minutes)
    if problems:
        print(f"FORMAT: FAIL, {len(problems)} problems in {args.folder}")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print(f"FORMAT: PASS ({df['night_id'].nunique()} nights, {len(df):,} rows)\n")
    report = quality_report(df, meta, zones, label_of(args.folder))
    (args.folder / "quality_report.md").write_text(report + "\n", encoding="utf-8")
    print(report)
    if args.accept:
        print(f"\nAccepted into {accept(args.folder, args.overwrite)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
