"""Train and evaluate the forecaster against the baselines: python -m scripts.train_eval --quick

For each seed (a different train/val/test split of the nights in HACK_DATA/nights/): build the
features, fit LightGBM per horizon, set every method's alert threshold on the validation nights
to the same false-alert budget, and score alerts and forecasts on the test nights. Hotspots are
judged on the hotspot level (ml.hotspots, D-019: stage audiences are never hotspots). Before
anything is fitted, a preflight checks the real feature table (no hidden settings, no stage rows,
labels equal to the level later, no feature that looks ahead, separate splits, amber in every
validation and test split); any problem stops the run, and --check runs the preflight alone.
Writes HACK_DATA/runs/<time>_<tag>/ with config.json, alerts.csv, errors.csv, report.md and the
models, so every number traces back to one run. All results are SIMULATED (nights from the twin).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

import params
from ml import alerts, baselines, data, evaluate, features, forecast, hotspots
from ml.zones import CONTRACTS, load_zones, neighbours

METHODS = ("lightgbm", "threshold_alarm", "time_of_night")  # compared on alerts
FORECASTERS = ("lightgbm", "persistence", "time_of_night")    # compared on forecast error
MIN_TEST_EPISODES = 20  # fewer amber episodes in a seed's test nights: its numbers are noisy (as scripts.check_data)


def label_problems(x: pd.DataFrame, nights: pd.DataFrame) -> list[str]:
    """Every label row against the level h minutes later in the night tables."""
    level = nights.set_index(data.KEYS)[hotspots.LEVEL]
    out = []
    for h in params.load().forecast.horizons:
        want = level.reindex(pd.MultiIndex.from_arrays([x["night_id"], x["zone_id"], x["t_min"] + h])).to_numpy()
        if not np.allclose(x[features.label(h)].to_numpy(dtype=float), want, rtol=1e-5, atol=1e-4):
            out.append(f"label {features.label(h)} is not the zone's level {h} minutes later")
    return out


def lookahead_problems(nights: pd.DataFrame, meta: pd.DataFrame, zones: pd.DataFrame, nbrs: dict, cut: int) -> list[str]:
    """Rebuild the first night's features with every value after minute `cut` changed to 99: no
    feature up to `cut` may change, and the labels just before it must."""
    one = nights[nights["night_id"] == nights["night_id"].min()]
    later = one.copy()
    values = [c for c in later.columns if c not in data.KEYS and pd.api.types.is_numeric_dtype(later[c])]
    later.loc[later["t_min"] > cut, values] = 99.0
    a, b = features.build(one, meta, zones, nbrs), features.build(later, meta, zones, nbrs)
    past, cols = a["t_min"] <= cut, features.feature_columns(a)
    furthest = features.label(max(params.load().forecast.horizons))
    out = []
    if not a.loc[past, cols].equals(b.loc[past, cols]):
        changed = [c for c in cols if not a.loc[past, c].equals(b.loc[past, c])]
        out.append(f"features look ahead: changing minutes after {cut} changed {changed}")
    if a.loc[past, furthest].equals(b.loc[past, furthest]):
        out.append("the look-ahead probe changed no label, so it tested nothing")
    return out


def preflight(x: pd.DataFrame, nights: pd.DataFrame, meta: pd.DataFrame, zones: pd.DataFrame,
              nbrs: dict, seeds) -> tuple[list[str], list[str]]:
    """Checks on the real feature table before anything is fitted: report lines and problems."""
    cols = features.feature_columns(x)
    lines = [hotspots.rule_text(nights),
             f"{x['night_id'].nunique()} nights, {x['zone_id'].nunique()} scored zones of {len(zones)} "
             f"(not scored: {', '.join(sorted(set(zones.index) - set(x['zone_id'])))}), "
             f"{len(x):,} rows, {len(cols)} features."]
    problems = []
    if hidden := [c for c in x.columns if c.startswith(data.HIDDEN_PREFIX)]:
        problems.append(f"hidden settings in the feature table: {hidden}")
    if unscored := sorted(set(x["zone_id"]) - set(hotspots.scored_zones(zones))):
        problems.append(f"rows for zones that are never hotspots: {unscored}")
    if gaps := [c for c in features.labels() if x[c].isna().any()]:
        problems.append(f"missing labels in {gaps}")
    cut = int(nights["t_min"].max()) // 2  # the middle of the night
    problems += label_problems(x, nights) + lookahead_problems(nights, meta, zones, nbrs, cut)
    for seed in seeds:
        ids = data.split_ids(meta, seed)
        parts = {s: set(ids[s]) for s in data.SPLITS + data.HELD_OUT}
        if any(parts[a] & parts[b] for a, b in combinations(parts, 2)):
            problems.append(f"seed {seed}: train, val, test, demo and stress nights overlap")
        val = x[x["night_id"].isin(parts["val"])]
        eps = evaluate.episodes(nights[nights["night_id"].isin(parts["test"])])
        if not len(val) or val[features.AMBER_SOON].sum() == 0:
            problems.append(f"seed {seed}: no amber in the validation nights, so no alert threshold can be set")
        if not len(eps):
            problems.append(f"seed {seed}: no amber episode in the test nights, so recall can't be measured")
        few = f" (under {MIN_TEST_EPISODES}: noisy)" if len(eps) < MIN_TEST_EPISODES else ""
        lines.append(f"Seed {seed}: train {len(parts['train'])} nights, val {len(parts['val'])}, test "
                     f"{len(parts['test'])} with {len(eps)} amber episodes{few}, {int(eps['from_green'].sum())} "
                     f"of them from green.")
    lines.append(f"Checked: labels = level {params.load().forecast.horizons} min later on every row; no feature "
                 f"changes when every value after minute {cut} changes; no hidden settings; no stage rows; splits apart.")
    return lines, problems


def forecasts(models: dict, train: pd.DataFrame, rows: pd.DataFrame) -> dict[str, dict[int, np.ndarray]]:
    """Hotspot-level forecasts per method and horizon for these rows."""
    hs = params.load().forecast.horizons
    return {"lightgbm": forecast.predict(models, rows),
            "persistence": {h: baselines.persistence(rows) for h in hs},
            "time_of_night": {h: baselines.time_of_night(train, rows, h) for h in hs}}


def scores(fc: dict, rows: pd.DataFrame) -> dict[str, np.ndarray]:
    """Alert score per method: the highest forecast over the horizons; the alarm uses the level now."""
    top = lambda f: np.max(np.vstack(list(f.values())), axis=0)
    return {"lightgbm": top(fc["lightgbm"]), "threshold_alarm": baselines.threshold_alarm_score(rows),
            "time_of_night": top(fc["time_of_night"])}


def run_seed(x: pd.DataFrame, nights: pd.DataFrame, meta: pd.DataFrame, seed: int, folder: Path):
    ids = data.split_ids(meta, seed)
    train, val, test = (x[x["night_id"].isin(ids[s])] for s in data.SPLITS)
    models = forecast.fit_all(train, val, seed)
    forecast.save(models, folder / "models" / f"seed{seed}")
    fc_val, fc_test = forecasts(models, train, val), forecasts(models, train, test)
    s_val, s_test = scores(fc_val, val), scores(fc_test, test)
    eps = evaluate.episodes(nights[nights["night_id"].isin(ids["test"])])
    n_test = len(ids["test"])
    alert_rows, fired = [], []
    for m in METHODS:
        threshold = alerts.tune(val, s_val[m])
        extra = {"eta_min": alerts.eta(fc_test["lightgbm"])} if m == "lightgbm" else None
        a = alerts.fire(test, s_test[m], threshold, extra)
        fired.append(a.assign(seed=seed, method=m))
        alert_rows.append({"seed": seed, "method": m, "threshold": threshold,
                           **evaluate.alert_metrics(a, eps, n_test)})
    error_rows = [{"seed": seed, "method": m, "horizon": h, **evaluate.forecast_metrics(test, fc_test[m][h], h)}
                  for m in FORECASTERS for h in params.load().forecast.horizons]
    best = {h: m.best_iteration_ for h, m in models.items()}
    return alert_rows, error_rows, pd.concat(fired, ignore_index=True), best


def go_no_go(al: pd.DataFrame) -> str:
    """GO when LightGBM warns earlier than the threshold alarm (warning minutes per episode, a
    miss counting 0) at the same budget in every seed."""
    w = al.pivot(index="seed", columns="method", values="warning_per_episode")
    early = al.groupby("method")["recall_10min"].mean()
    wins = int((w["lightgbm"] > w["threshold_alarm"]).sum())
    verdict = "GO" if wins == len(w) else "NO-GO"
    return (f"**{verdict}:** LightGBM warns earlier than the threshold alarm in {wins} of {len(w)} seeds "
            f"(warning minutes per episode, mean over seeds: {w['lightgbm'].mean():.1f} against "
            f"{w['threshold_alarm'].mean():.1f}; episodes warned {evaluate.EARLY_MIN}+ min ahead: "
            f"{early['lightgbm']:.0%} against {early['threshold_alarm']:.0%}).")


def summary(table: pd.DataFrame, by: list[str]) -> str:
    """Mean over seeds, with min to max when there is more than one seed."""
    cols = [c for c in table.columns if c not in by + ["seed"]]
    g = table.groupby(by, sort=False)[cols]
    mean = g.mean().round(3)
    if table["seed"].nunique() > 1:
        lo, hi = g.min().round(3), g.max().round(3)
        mean = mean.astype(str) + " (" + lo.astype(str) + " to " + hi.astype(str) + ")"
    return mean.to_string()


def report(al: pd.DataFrame, er: pd.DataFrame, label_text: str, seeds, minutes: float, checks: list[str]) -> str:
    p = params.load()
    return "\n".join([
        "# CROWD PILOT run: forecaster vs baselines (SIMULATED)",
        "", f"**{label_text}.** Every number below comes from simulated nights; none is measured at a real event.",
        f"Seeds {list(seeds)} (one train/val/test split each); test nights only; run took {minutes:.1f} min.",
        f"Budget: {p.alerts.false_per_night:g} false alerts a night, set on the validation nights; "
        f"amber {p.density.amber:g} people/m2; an alert is true if amber follows within {p.alerts.lead_min} min.",
        "", go_no_go(al), "", "## Alerts (mean over seeds, min to max)", "```", summary(al, ["method"]), "```",
        "", "## Forecast error on test nights (hotspot level, people/m2)", "```", summary(er, ["method", "horizon"]), "```",
        "", "## Data and preflight", *[f"- {line}" for line in checks], "",
    ])


def config(args, seeds, x: pd.DataFrame, best: dict, checks: list[str]) -> dict:
    root = data.hack_data() / "nights"
    delivery = json.loads((root / "delivery.json").read_text(encoding="utf-8")) if (root / "delivery.json").exists() else {}
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = ""
    return {"seeds": list(seeds), "tag": args.tag, "map": str(args.map), "git_commit": commit,
            "delivery": delivery, "nights": int(x["night_id"].nunique()), "rows": len(x),
            "features": features.feature_columns(x), "best_iterations": best, "preflight": checks,
            "params": dataclasses.asdict(params.load())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="seed 0 only: a few minutes, sanity numbers")
    ap.add_argument("--check", action="store_true", help="preflight only: build the features, run the checks, fit nothing")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--tag", default="")
    ap.add_argument("--map", type=Path, default=CONTRACTS, help="folder with zones.csv (and links.csv, nodes.csv)")
    args = ap.parse_args(argv)
    seeds = [0] if args.quick else args.seeds
    t0 = time.time()
    meta, zones = data.load_meta(), load_zones(args.map / "zones.csv")
    nights = hotspots.add_level(data.load_nights(), zones)
    nbrs = neighbours(list(zones.index), args.map)
    x = features.build(nights, meta, zones, nbrs)
    checks, problems = preflight(x, nights, meta, zones, nbrs, seeds)
    print("\n".join(checks))
    if problems:
        print(f"PREFLIGHT: FAIL, {len(problems)} problems; nothing was fitted", *[f"  - {p}" for p in problems], sep="\n")
        return 1
    print(f"PREFLIGHT: PASS ({(time.time() - t0) / 60:.1f} min)")
    if args.check:
        return 0
    stamp = pd.Timestamp.now(tz="Europe/Bucharest").strftime("%Y%m%d-%H%M%S")
    folder = data.hack_data() / "runs" / f"{stamp}_{args.tag or ('quick' if args.quick else 'seeds')}"
    folder.mkdir(parents=True, exist_ok=False)
    al, er, fired, best = [], [], [], {}
    for seed in seeds:
        a, e, f, best[seed] = run_seed(x, nights, meta, seed, folder)
        al, er, fired = al + a, er + e, fired + [f]
        print(f"seed {seed} done ({(time.time() - t0) / 60:.1f} min)")
    al, er = pd.DataFrame(al), pd.DataFrame(er)
    al.to_csv(folder / "alerts.csv", index=False)
    er.to_csv(folder / "errors.csv", index=False)
    pd.concat(fired, ignore_index=True).to_csv(folder / "fired_alerts.csv", index=False)
    cfg = config(args, seeds, x, best, checks)
    (folder / "config.json").write_text(json.dumps(cfg, indent=2, default=str), encoding="utf-8")
    text = report(al, er, cfg["delivery"].get("label", "SIMULATED"), seeds, (time.time() - t0) / 60, checks)
    (folder / "report.md").write_text(text, encoding="utf-8")
    print(text, f"\nRun folder: {folder}", sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
