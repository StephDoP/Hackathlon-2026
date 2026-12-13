"""Charts that explain the forecaster to the team and the jury (PLAN C9 and C10):
python -m ml.report [--run FOLDER] [--learning]

Reads a train_eval run (default: the newest *_seeds run in HACK_DATA/runs) and its saved models,
rebuilds the features of the stored nights, checks that the models give the run's alerts again,
and draws, on each split's test nights: forecast error against the baselines; the share of
hotspots warned at least X minutes ahead; warning time against the false-alert budget; what the
model looks at (share of split gain by feature group and by feature, per horizon); and two example
hotspots, one caught and one missed. --learning also refits LightGBM on 7 to 52 of each split's
training nights (the learning curve) and split 0 on all of them (its training curves): about
8 minutes. Each chart is a 16:9 PNG with its numbers in a CSV of the same name, in <run>/charts/,
stamped SIMULATED, with the baselines on the same axes. Colours are the dataviz skill's validated
light palette; a method keeps its colour on every chart. The nights come from the twin, so
nothing here is measured at a real event.
"""
from __future__ import annotations

import argparse
import json
import logging
import textwrap
import time
from pathlib import Path

import lightgbm as lgb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter
from scipy import stats

import params
from ml import alerts, baselines, data, evaluate, features, forecast, hotspots
from ml.zones import CONTRACTS, load_zones, neighbours

METHODS = ("lightgbm", "threshold_alarm", "time_of_night")  # as scripts.train_eval
FORECASTERS = ("lightgbm", "persistence", "time_of_night")
SIZES = (7, 17, 35, 52)               # training nights for the learning curve; all 70 is the run itself
CAPS = (0.25, 0.5, 1, 2, 3, 5, 10)    # false alerts a night, for the budget chart

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COLOUR = {"lightgbm": "#257de0", "threshold_alarm": "#f47230", "persistence": "#f47230", "time_of_night": "#00b894"}
NAME = {"lightgbm": "LightGBM forecaster", "threshold_alarm": "Threshold alarm (level now)",
        "persistence": "Persistence (level now)", "time_of_night": "Time-of-night average"}
RAMP = ("#84b9f3", "#257de0", "#0f4a96")  # horizons, near to far: one hue, light to dark
AMBER = "#fbb315"                          # status colour: a hotspot
STAMP = "SIMULATED: nights from the PedNStream twin of NIBIRU; nothing here is measured at a real event"

GROUP = {  # feature group -> {feature: plain name}; stage line-up columns are empty on scored zones
    "Zone now": {"level": "hotspot level now", "density": "density now", "walk_density": "busiest walkway now",
                 "queue": "queue now", "wait_min": "queue wait now", "people": "people now",
                 "inflow": "people coming in now", "outflow": "people leaving now"},
    "Zone, last 15 min": {"level_lag1": "level 1 min ago", "level_lag2": "level 2 min ago",
                          "level_lag5": "level 5 min ago", "level_lag10": "level 10 min ago",
                          "level_lag15": "level 15 min ago", "level_mean5": "mean level, last 5 min",
                          "level_mean15": "mean level, last 15 min", "level_max5": "peak level, last 5 min",
                          "level_max15": "peak level, last 15 min", "level_slope5": "level trend, last 5 min",
                          "level_slope15": "level trend, last 15 min", "inflow_sum5": "people in, last 5 min",
                          "inflow_sum15": "people in, last 15 min", "amber_recent": "amber in the last 10 min"},
    "Neighbouring zones": {"nbr_inflow_sum5": "people into neighbours, 5 min", "nbr_density_max": "busiest neighbour now"},
    "Line-up": {"arena_min_to_set_end": "minutes to the Arena set's end", "arena_act_impact": "Arena act's pull",
                "stage_on": "set playing (stages only)", "min_to_set_start": "minutes to set start (stages only)",
                "min_to_set_end": "minutes to set end (stages only)", "act_impact": "act's pull (stages only)"},
    "Clock and site": {"night_minute": "minute of the night", "site_people": "people on site",
                       "entered_so_far": "people entered so far", "attendance_expected": "expected attendance",
                       "zone_type": "zone type", "area_m2": "zone area"},
}
FEATURE = {f: (g, name) for g, names in GROUP.items() for f, name in names.items()}


# --- numbers -------------------------------------------------------------------------------------
def ci95(values) -> tuple[float, float]:
    """Mean and half-width of the 95% t-interval over splits (0 for a single value)."""
    a = np.asarray(values, dtype=float)
    a = a[~np.isnan(a)]
    if len(a) < 2:
        return (float(a.mean()) if len(a) else np.nan), 0.0
    return float(a.mean()), float(stats.t.ppf(0.975, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a)))


def summarise(df: pd.DataFrame, by: list[str], value: str) -> pd.DataFrame:
    """Mean, 95% CI half-width and number of splits of `value` per group."""
    rows = []
    for key, v in df.groupby(by)[value]:
        mean, half = ci95(v)
        rows.append({**dict(zip(by, key if isinstance(key, tuple) else (key,))), "mean": mean, "ci95": half,
                     "splits": int(v.notna().sum())})
    return pd.DataFrame(rows)


def newest_run(runs: Path) -> Path:
    found = sorted(runs.glob("*_seeds"))
    if not found:
        raise SystemExit(f"no *_seeds run in {runs}: run python -m scripts.train_eval first")
    return found[-1]


def predict(boosters: dict, rows: pd.DataFrame) -> dict[int, np.ndarray]:
    """As ml.forecast.predict, for saved models."""
    return {h: np.clip(b.predict(rows[b.feature_name()]), 0, None) for h, b in boosters.items()}


def top(fc: dict) -> np.ndarray:
    """The alert score: the highest forecast over the horizons (scripts.train_eval.scores)."""
    return np.max(np.vstack(list(fc.values())), axis=0)


def splits(x: pd.DataFrame, nights: pd.DataFrame, meta: pd.DataFrame, boosters: dict) -> dict:
    """Per split: its test rows, LightGBM's score on them and the test episodes."""
    out = {}
    for s, bs in boosters.items():
        test = data.split_ids(meta, s)["test"]
        rows = x[x["night_id"].isin(test)]
        out[s] = {"rows": rows, "score": top(predict(bs, rows)), "n": len(test),
                  "eps": evaluate.episodes(nights[nights["night_id"].isin(test)])}
    return out


def same_alerts(S: dict, al: pd.DataFrame, fired: pd.DataFrame) -> int:
    """Splits whose saved models, at the run's threshold, give exactly the run's LightGBM alerts."""
    keys = lambda d: set(zip(d["night_id"].astype(int), d["zone_id"].astype(str), d["t_min"].astype(int)))
    same = 0
    for s, v in S.items():
        threshold = al[(al.seed == s) & (al.method == "lightgbm")]["threshold"].iloc[0]
        mine = alerts.fire(v["rows"], v["score"], threshold)
        same += keys(mine) == keys(fired[(fired.seed == s) & (fired.method == "lightgbm")])
    return same


def warnings(S: dict, fired: pd.DataFrame) -> pd.DataFrame:
    """Every test episode of every split with each method's warning minutes (NaN: missed)."""
    return pd.concat([v["eps"].assign(seed=s, method=m, warning_min=evaluate.match(
        fired[(fired.seed == s) & (fired.method == m)], v["eps"]).to_numpy())
        for s, v in S.items() for m in METHODS], ignore_index=True)


def tradeoff(S: dict) -> pd.DataFrame:
    """Per split and method, the most warning minutes per episode at each cap on false alerts a
    night, sweeping the threshold over the test nights (this compares the curves; the run's own
    thresholds are set on validation nights)."""
    rows = []
    for s, v in S.items():
        test, eps, n = v["rows"], v["eps"], v["n"]
        ok = test[features.AMBER_RECENT].to_numpy() == 0
        for m, score in (("lightgbm", v["score"]), ("threshold_alarm", baselines.threshold_alarm_score(test))):
            cands, points = np.unique(score[ok])[::-1], []
            for i in np.unique(np.geomspace(1, len(cands), 150).astype(int)) - 1:
                fired = alerts.fire(test, score, cands[i])
                false = alerts.false_per_night(fired, n)
                if false > max(CAPS):
                    break
                points.append((false, evaluate.alert_metrics(fired, eps, n)))
            for cap in CAPS:
                best = max((p for f, p in points if f <= cap), key=lambda p: p["warning_per_episode"], default=None)
                rows.append({"seed": s, "method": m, "false_cap": float(cap),
                             "warning_per_episode": best["warning_per_episode"] if best else 0.0,
                             "recall_10min": best["recall_10min"] if best else 0.0})
    return pd.DataFrame(rows)


def importance(boosters: dict) -> pd.DataFrame:
    """Each model's split gain per feature, as a share of its total."""
    rows = []
    for s, bs in boosters.items():
        for h, b in bs.items():
            gain = b.feature_importance("gain")
            rows += [{"seed": s, "horizon": h, "feature": f, "group": FEATURE[f][0], "share": g / gain.sum()}
                     for f, g in zip(b.feature_name(), gain)]
    return pd.DataFrame(rows)


def learning(x: pd.DataFrame, nights: pd.DataFrame, meta: pd.DataFrame, seeds) -> tuple[pd.DataFrame, dict]:
    """LightGBM refit on the first SIZES of each split's training nights (a seeded order; validation
    and test nights fixed), scored as in train_eval. Split 0 is also refit on all its training
    nights for the training curves."""
    rows, curves, far = [], {}, max(params.load().forecast.horizons)
    for s in seeds:
        t0, ids = time.time(), data.split_ids(meta, s)
        order = np.random.default_rng(s).permutation(ids["train"])
        val, test = (x[x["night_id"].isin(ids[k])] for k in ("val", "test"))
        eps = evaluate.episodes(nights[nights["night_id"].isin(ids["test"])])
        for k in SIZES + ((len(order),) if s == seeds[0] else ()):
            train = x[x["night_id"].isin(order[:k])]
            models = forecast.fit_all(train, val, s)
            if k == len(order):
                curves = training_curves(models, train)
                continue
            fc = forecast.predict(models, test)
            threshold = alerts.tune(val, top(forecast.predict(models, val)))
            rows.append({"seed": s, "train_nights": k, "threshold": threshold,
                         **evaluate.alert_metrics(alerts.fire(test, top(fc), threshold), eps, len(ids["test"])),
                         f"rmse_{far}": evaluate.forecast_metrics(test, fc[far], far)["rmse"]})
        print(f"  learning curve: split {s} done ({(time.time() - t0) / 60:.1f} min)", flush=True)
    return pd.DataFrame(rows), curves


def training_curves(models: dict, train: pd.DataFrame) -> dict:
    """Validation RMSE after every tree (LightGBM's record) and training RMSE on 50,000 training
    rows at 25 points, per horizon; both weighted 1 + level, as in the fit."""
    sample, out = train.sample(min(50_000, len(train)), random_state=0), {}
    cols = features.feature_columns(train)
    for h, m in models.items():
        val = np.sqrt(next(iter(m.evals_result_.values()))["l2"])
        y = sample[features.label(h)].to_numpy()
        trees = np.unique(np.linspace(1, len(val), 25).astype(int))
        tr = [np.sqrt(np.average((m.predict(sample[cols], num_iteration=int(k)) - y) ** 2, weights=1 + y)) for k in trees]
        out[h] = {"val": val, "trees": trees, "train": np.array(tr), "best": int(m.best_iteration_)}
    return out


# --- drawing -------------------------------------------------------------------------------------
def figure(title: str, subtitle: str, run: str, ncols: int = 1, left: float = 0.07, top: float = 0.735):
    """A 16:9 chart: title, subtitle, a legend row, the plot and the SIMULATED stamp. Lower `top`
    when the panels have titles of their own."""
    fig, axes = plt.subplots(1, ncols, figsize=(16, 9), dpi=100, squeeze=False)
    fig.subplots_adjust(left=left, right=0.97, top=top, bottom=0.13, wspace=0.2)
    fig.text(0.07, 0.96, title, fontsize=24, weight="semibold", color=INK, va="top")
    fig.text(0.07, 0.9, textwrap.fill(subtitle, 128), fontsize=15, color=INK2, va="top", linespacing=1.35)
    fig.text(0.07, 0.03, f"{STAMP} · run {run}", fontsize=12, color=INK2)
    for ax in axes.ravel():
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(AXIS)
        ax.grid(axis="y", color=GRID, linewidth=1)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelsize=14, colors=INK2, pad=6)
        ax.xaxis.label.set(color=INK2, fontsize=14)
        ax.yaxis.label.set(color=INK2, fontsize=14)
    return fig, list(axes.ravel())


def legend(fig, handles) -> None:
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.064, 0.818), ncol=len(handles),
               frameon=False, fontsize=14, handlelength=1.8, columnspacing=2.2, labelcolor=INK)


def line_key(colour: str, label: str, marker: str | None = "o", lw: float = 1.8, ms: float = 8) -> Line2D:
    return Line2D([], [], color=colour, lw=lw, marker=marker, ms=ms, mec="white", mew=1.5, label=label)


def band_line(ax, x, mean, half, colour: str) -> None:
    """A 2px line with ringed markers over its 95% CI band (the series hue at low opacity)."""
    x, mean, half = (np.asarray(v, dtype=float) for v in (x, mean, half))
    ax.fill_between(x, mean - half, mean + half, color=colour, alpha=0.12, linewidth=0)
    ax.plot(x, mean, color=colour, lw=1.8, solid_capstyle="round", solid_joinstyle="round",
            marker="o", ms=7, mec="white", mew=1.5, zorder=3)


def reference(ax, text: str, y: float | None = None, x: float | None = None, side: str = "right",
              below: bool = False) -> None:
    """A dashed reference line in the secondary ink, named at its end."""
    style = {"color": INK2, "lw": 1.1, "ls": (0, (6, 4)), "zorder": 2}
    if y is not None:
        ax.axhline(y, **style)
        at, dx, ha = (1, -4, "right") if side == "right" else (0, 4, "left")
        ax.annotate(text, (at, y), xycoords=("axes fraction", "data"), xytext=(dx, -5 if below else 5),
                    textcoords="offset points", ha=ha, va="top" if below else "bottom", color=INK2, fontsize=13)
    else:
        ax.axvline(x, **style)
        lo, hi = ax.get_xlim()
        right = (np.log(x / lo) / np.log(hi / lo) if ax.get_xscale() == "log" else (x - lo) / (hi - lo)) > 0.65
        ax.annotate(text, (x, 1), xycoords=("data", "axes fraction"), xytext=(-6 if right else 6, -2),
                    textcoords="offset points", ha="right" if right else "left", va="top", color=INK2, fontsize=13)


def note(ax, x, y, text: str, dx: float = 8, dy: float = 6) -> None:
    """A selective direct label, in the text ink."""
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=INK, fontsize=14, weight="semibold")


def save(fig, table: pd.DataFrame, out: Path, name: str) -> None:
    fig.savefig(out / f"{name}.png", facecolor="white")
    plt.close(fig)
    table.to_csv(out / f"{name}.csv", index=False)
    print(f"  {name}.png", flush=True)


def dots(ax, t: pd.DataFrame, items: list[str], names: dict) -> None:
    """One row per item, one ringed dot per horizon (light to dark) with its 95% CI, joined by a line."""
    hs = sorted(t["horizon"].unique())
    for i, item in enumerate(items):
        s = t[t["item"] == item].set_index("horizon")
        ax.plot([s["mean"].min(), s["mean"].max()], [i, i], color=AXIS, lw=2, solid_capstyle="round", zorder=1)
        for k, h in enumerate(hs):
            ax.errorbar(s.at[h, "mean"], i, xerr=s.at[h, "ci95"], fmt="o", color=RAMP[k], ms=10, mec="white",
                        mew=1.5, elinewidth=1.4, capsize=0, zorder=3)
    ax.set_yticks(range(len(items)), [names[i] for i in items], fontsize=15, color=INK)
    ax.set_ylim(len(items) - 0.5, -0.6)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=1)
    ax.set_xlim(0, None)


def horizon_keys(hs) -> list:
    return [line_key(RAMP[k], f"+{h} min ahead", lw=0, ms=10) for k, h in enumerate(hs)]


def clock_axis(ax, lo: int, hi: int, step: int = 15) -> None:
    ticks = np.arange(-(-lo // step) * step, hi + 1, step)
    ax.set_xticks(ticks, [data.clock(t) for t in ticks])
    ax.set_xlim(lo, hi)


# --- charts --------------------------------------------------------------------------------------
def chart_error(er: pd.DataFrame, out: Path, run: str) -> None:
    hs = sorted(er["horizon"].unique())
    t = pd.concat([summarise(er, ["method", "horizon"], c).assign(metric=c) for c in ("rmse", "rmse_at_amber")],
                  ignore_index=True)
    v = t[t.metric == "rmse"].set_index(["method", "horizon"])["mean"]
    cut = [1 - v["lightgbm", h] / min(v["persistence", h], v["time_of_night", h]) for h in hs]
    fig, axes = figure(f"LightGBM's forecast error: {min(cut):.0%} to {max(cut):.0%} below the best baseline",
                       f"Error of the hotspot-level forecast on test nights, by how far ahead it forecasts (a queue "
                       f"wait counts on the people/m² scale) · mean of {t.splits.max()} splits, band: 95% CI",
                       run, ncols=2, top=0.7)
    for ax, metric, head in zip(axes, ("rmse", "rmse_at_amber"),
                                ("Every minute", "Minutes at amber (4 people/m²) or above")):
        for m in FORECASTERS:
            s = t[(t.metric == metric) & (t.method == m)].sort_values("horizon")
            band_line(ax, s["horizon"], s["mean"], s["ci95"], COLOUR[m])
            note(ax, s["horizon"].iloc[-1], s["mean"].iloc[-1], f"{s['mean'].iloc[-1]:.2f}", dy=-5)
        ax.set_title(head, loc="left", fontsize=17, color=INK, pad=12)
        ax.set_xticks(hs, [f"+{h} min" for h in hs])
        ax.set_xlim(hs[0] - 2, hs[-1] + 5)
        ax.set_ylim(0, None)
        ax.set_ylabel("RMSE, people/m² scale")
    legend(fig, [line_key(COLOUR[m], NAME[m]) for m in FORECASTERS])
    save(fig, t, out, "forecast_error")


def chart_warning(warn: pd.DataFrame, out: Path, run: str) -> None:
    early, xs = evaluate.EARLY_MIN, np.arange(1, params.load().alerts.lead_min + 1)
    share = pd.DataFrame([{"seed": s, "method": m, "at_least_min": int(x), "share": float((g["warning_min"] >= x).mean())}
                          for (s, m), g in warn.groupby(["seed", "method"]) for x in xs])
    t = summarise(share, ["method", "at_least_min"], "share")
    v = t.set_index(["method", "at_least_min"])["mean"]
    fig, (ax,) = figure(f"Warned {early}+ min ahead: {v['lightgbm', early]:.0%} of hotspots with LightGBM, "
                        f"{v['threshold_alarm', early]:.0%} with the alarm",
                        f"Share of test-night hotspots warned at least X minutes before they start; each method's "
                        f"threshold set on validation nights for {params.load().alerts.false_per_night:g} false alerts a night "
                        f"· mean of {t.splits.max()} splits, band: 95% CI", run)
    for m in METHODS:
        s = t[t.method == m]
        band_line(ax, s["at_least_min"], s["mean"], s["ci95"], COLOUR[m])
    for m in ("lightgbm", "threshold_alarm"):
        note(ax, early, v[m, early], f"{v[m, early]:.0%}")
        note(ax, 1, v[m, 1], f"{v[m, 1]:.0%}", dx=-30, dy=8)
    reference(ax, f"{early} min: time to open a lane or send staff", x=early)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xlim(0, xs[-1] + 0.5)
    ax.set_ylim(0, None)
    ax.set_xlabel("warned at least this many minutes before the hotspot starts")
    ax.set_ylabel("share of hotspots")
    legend(fig, [line_key(COLOUR[m], NAME[m]) for m in METHODS])
    save(fig, t, out, "warning_time")


def chart_tradeoff(tr: pd.DataFrame, out: Path, run: str) -> None:
    t = summarise(tr, ["method", "false_cap"], "warning_per_episode")
    v = t.set_index(["method", "false_cap"])["mean"]
    budget = float(params.load().alerts.false_per_night)
    wins = sum(v["lightgbm", float(c)] > v["threshold_alarm", float(c)] for c in CAPS)
    title = ("More warning than the alarm at every false-alert budget" if wins == len(CAPS)
             else f"More warning than the alarm at {wins} of {len(CAPS)} false-alert budgets")
    fig, (ax,) = figure(title, f"Warning minutes per test-night hotspot (a miss counts 0) at each cap on false alerts a "
                        f"night, threshold swept on the test nights to compare the curves (the run used {budget:g} a "
                        f"night, set on validation nights) · mean of {t.splits.max()} splits, band: 95% CI", run)
    for m in ("lightgbm", "threshold_alarm"):
        s = t[t.method == m].sort_values("false_cap")
        band_line(ax, s["false_cap"], s["mean"], s["ci95"], COLOUR[m])
        note(ax, budget, v[m, budget], f"{v[m, budget]:.1f} min")
    reference(ax, f"the run's budget: {budget:g} a night", x=budget)
    ax.set_xscale("log")
    ax.set_xticks(CAPS, [f"{c:g}" for c in CAPS])
    ax.minorticks_off()
    ax.set_ylim(0, None)
    ax.set_xlabel("false alerts a night, at most")
    ax.set_ylabel("warning minutes per hotspot")
    legend(fig, [line_key(COLOUR[m], NAME[m]) for m in ("lightgbm", "threshold_alarm")])
    save(fig, t, out, "warning_vs_false_alerts")


def chart_groups(imp: pd.DataFrame, out: Path, run: str) -> None:
    g = imp.groupby(["seed", "horizon", "group"], as_index=False)["share"].sum()
    t = summarise(g, ["group", "horizon"], "share").rename(columns={"group": "item"})
    hs = sorted(t["horizon"].unique())
    m = t.pivot(index="item", columns="horizon", values="mean")
    change = m[hs[-1]] - m[hs[0]]
    up, down = change.idxmax(), change.idxmin()
    fig, (ax,) = figure(f"Further ahead it relies less on the {down.lower()}, more on the {up.lower()}",
                        f"Share of each model's split gain by feature group: how much each group of inputs cut the "
                        f"training error. It shows what the model uses, not cause and effect · mean of "
                        f"{t.splits.max()} splits, whisker: 95% CI", run, left=0.2)
    items = list(GROUP)
    dots(ax, t, items, {i: i for i in items})
    for item in (up, down):
        for h, dy in ((hs[0], 10), (hs[-1], 10)):
            note(ax, m.at[item, h], items.index(item), f"{m.at[item, h]:.0%}", dx=-14, dy=dy)
    ax.set_xlabel("share of the model's split gain")
    legend(fig, horizon_keys(hs))
    save(fig, t, out, "what_drives_it_groups")


def chart_features(imp: pd.DataFrame, out: Path, run: str, k: int = 4) -> None:
    t = summarise(imp, ["feature", "horizon"], "share").rename(columns={"feature": "item"})
    hs = sorted(t["horizon"].unique())
    m = t.pivot(index="item", columns="horizon", values="mean")
    items = list(dict.fromkeys(f for h in hs for f in m[h].nlargest(k).index))
    items.sort(key=lambda f: -m.loc[f].max())
    lead = {h: m[h].idxmax() for h in hs}
    name = lambda f: FEATURE[f][1]
    title = (f"Top input at every horizon: {name(lead[hs[0]])}" if lead[hs[0]] == lead[hs[-1]] else
             f"Top input: {name(lead[hs[0]])} at +{hs[0]} min, {name(lead[hs[-1]])} at +{hs[-1]} min")
    fig, (ax,) = figure(title, f"Share of each model's split gain for the {len(items)} inputs that rank in the top {k} at "
                        f"any horizon (36 inputs in all). It shows what the model uses, not cause and effect · mean of "
                        f"{t.splits.max()} splits, whisker: 95% CI", run, left=0.26)
    dots(ax, t, items, {f: f"{name(f)}  ·  {FEATURE[f][0].lower()}" for f in items})
    for h in (hs[0], hs[-1]):
        note(ax, m.at[lead[h], h], items.index(lead[h]), f"{m.at[lead[h], h]:.0%}", dx=-14, dy=10)
    ax.set_xlabel("share of the model's split gain")
    legend(fig, horizon_keys(hs))
    t["name"], t["group"] = t["item"].map(name), t["item"].map(lambda f: FEATURE[f][0])
    save(fig, t, out, "what_drives_it_features")


def pick_examples(warn: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """A typical catch (LightGBM's warning nearest its median) and the miss with the highest peak,
    among hotspots that rose from green and stayed amber 10+ minutes."""
    lg = warn[(warn.method == "lightgbm") & warn.from_green & (warn.minutes_above >= 10)]
    caught, missed = lg[lg.warning_min.notna()], lg[lg.warning_min.isna()]
    typical = caught.iloc[int(np.argmin((caught.warning_min - caught.warning_min.median()).abs().to_numpy()))]
    return typical, missed.loc[missed.peak.idxmax()]


def draw_example(ax, ep: pd.Series, S: dict, nights: pd.DataFrame, warn: pd.DataFrame, fired: pd.DataFrame,
                 al: pd.DataFrame, zones: pd.DataFrame) -> pd.DataFrame:
    s, n, z = int(ep.seed), int(ep.night_id), str(ep.zone_id)
    rows, score = S[s]["rows"], S[s]["score"]
    mine = ((rows["night_id"] == n) & (rows["zone_id"] == z)).to_numpy()
    t_all, sc_all = rows["t_min"].to_numpy()[mine], score[mine]
    lo, hi = max(int(ep.start) - 75, int(t_all.min())), min(int(ep["end"]) + 20, int(t_all.max()))
    keep = (t_all >= lo) & (t_all <= hi)
    t, sc = t_all[keep], sc_all[keep]
    level = nights[(nights.night_id == n) & (nights.zone_id == z)].set_index("t_min")[hotspots.LEVEL].loc[lo:hi]
    threshold = al[(al.seed == s) & (al.method == "lightgbm")]["threshold"].iloc[0]
    ax.axvspan(ep.start, ep["end"], color=AMBER, alpha=0.18, lw=0, zorder=0)
    ax.plot(level.index, level.to_numpy(), color=INK, lw=1.8, zorder=3)
    ax.plot(t, sc, color=COLOUR["lightgbm"], lw=1.8, zorder=3)
    reference(ax, f"amber {params.load().density.amber:g}", y=params.load().density.amber)
    reference(ax, f"AI alert threshold {threshold:.2f}", y=threshold, side="left", below=True)
    for m, ys in (("lightgbm", pd.Series(sc_all, index=t_all)), ("threshold_alarm", level)):
        a = fired[(fired.seed == s) & (fired.method == m) & (fired.night_id == n) & (fired.zone_id == z)
                  & fired.t_min.between(lo, hi)]
        for tm in a.t_min:
            ax.plot(tm, ys.get(tm, np.nan), marker="v", ms=13, color=COLOUR[m], mec="white", mew=1.5, zorder=4, lw=0)
    other = warn[(warn.method == "threshold_alarm") & (warn.seed == s) & (warn.night_id == n) & (warn.zone_id == z)
                 & (warn.start == ep.start)]["warning_min"].iloc[0]
    alarm = "alarm: missed" if np.isnan(other) else f"alarm: {other:.0f} min ahead"
    head = "Missed" if np.isnan(ep.warning_min) else f"Caught {ep.warning_min:.0f} min ahead"
    ax.set_title(f"{head}: {zones.at[z, 'name']}, night {n} ({alarm})", loc="left", fontsize=15, color=INK, pad=12)
    clock_axis(ax, lo, hi)
    ax.set_ylim(0, max(5.5, float(ep.peak) + 0.5))
    ax.set_ylabel("hotspot level, people/m² scale")
    return pd.DataFrame({"example": head, "seed": s, "night_id": n, "zone_id": z, "t_min": level.index,
                         "clock": [data.clock(m) for m in level.index], "level": level.to_numpy(),
                         "lightgbm_score": pd.Series(sc, index=t).reindex(level.index).to_numpy(),
                         "lightgbm_threshold": threshold})


def chart_examples(warn: pd.DataFrame, S: dict, nights: pd.DataFrame, fired: pd.DataFrame, al: pd.DataFrame,
                   zones: pd.DataFrame, out: Path, run: str) -> None:
    fig, axes = figure("How a warning looks on a test night, and how a miss looks",
                       "Two test-night hotspots that rose from green and stayed amber 10+ min: a typical catch "
                       "(LightGBM's warning nearest its median) and the miss with the highest peak. Examples, not averages",
                       run, ncols=2, top=0.7)
    table = pd.concat([draw_example(ax, ep, S, nights, warn, fired, al, zones)
                       for ax, ep in zip(axes, pick_examples(warn))], ignore_index=True)
    legend(fig, [line_key(INK, "hotspot level", None),
                 line_key(COLOUR["lightgbm"], "LightGBM: highest forecast, next 10 to 30 min", None),
                 Patch(color=AMBER, alpha=0.35, label="hotspot (amber)"),
                 line_key(COLOUR["lightgbm"], "AI alert", "v", lw=0, ms=13),
                 line_key(COLOUR["threshold_alarm"], "alarm alert", "v", lw=0, ms=13)])
    save(fig, table, out, "example_hotspots")


def chart_learning(lt: pd.DataFrame, al: pd.DataFrame, er: pd.DataFrame, out: Path, run: str) -> None:
    far = max(params.load().forecast.horizons)
    full = (al[al.method == "lightgbm"][["seed", "warning_per_episode"]]
            .merge(er[(er.method == "lightgbm") & (er.horizon == far)][["seed", "rmse"]], on="seed")
            .rename(columns={"rmse": f"rmse_{far}"}).assign(train_nights=70))
    both = pd.concat([lt, full], ignore_index=True)
    a = summarise(both, ["train_nights"], "warning_per_episode")
    b = summarise(both, ["train_nights"], f"rmse_{far}")
    alarm = ci95(al[al.method == "threshold_alarm"]["warning_per_episode"])[0]
    persist = ci95(er[(er.method == "persistence") & (er.horizon == far)]["rmse"])[0]
    w = a.set_index("train_nights")["mean"]
    plateau = (f"; {(w[SIZES[-1]] - w[SIZES[0]]) / (w[70] - w[SIZES[0]]):.0%} of the gain from {SIZES[0]} to 70 nights "
               f"comes by {SIZES[-1]}" if w[70] > w[SIZES[0]] else "")
    fig, (ax1, ax2) = figure(f"More training nights, earlier warnings: {w.iloc[0]:.1f} to {w.iloc[-1]:.1f} min per hotspot",
                             f"LightGBM refit on the first {', '.join(map(str, SIZES))} of each split's 70 training nights "
                             f"(validation and test nights fixed); 70 is the run itself{plateau} · mean of "
                             f"{a.splits.min()} splits, band: 95% CI", run, ncols=2, top=0.7)
    for ax, s, head, ylabel, fmt in ((ax1, a, "Warning minutes per hotspot (a miss counts 0)", "minutes", ".1f"),
                                     (ax2, b, f"Forecast error at +{far} min", "RMSE, people/m² scale", ".2f")):
        band_line(ax, s["train_nights"], s["mean"], s["ci95"], COLOUR["lightgbm"])
        note(ax, s["train_nights"].iloc[-1], s["mean"].iloc[-1], format(s["mean"].iloc[-1], fmt), dy=8)
        ax.set_title(head, loc="left", fontsize=17, color=INK, pad=12)
        ax.set_xticks(list(SIZES) + [70])
        ax.set_xlabel("training nights")
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, None)
    for ax, ref, text in ((ax1, alarm, f"threshold alarm: {alarm:.1f} min (needs no training)"),
                          (ax2, persist, f"persistence: {persist:.2f} (needs no training)")):
        ax.set_ylim(0, max(ax.get_ylim()[1], ref * 1.15))
        reference(ax, text, y=ref)
    save(fig, pd.concat([a.assign(metric="warning_per_episode"), b.assign(metric=f"rmse_{far}")]), out, "learning_curve")


def chart_curves(curves: dict, cfg: dict, out: Path, run: str) -> None:
    hs = sorted(curves)
    near = {h: int(np.argmax(c["val"] <= c["val"].min() * 1.01)) + 1 for h, c in curves.items()}
    same = all(curves[h]["best"] == cfg["best_iterations"]["0"][str(h)] for h in hs)
    fig, axes = figure(f"Validation error is within 1% of its best after {min(near.values()):,} to "
                       f"{max(near.values()):,} trees",
                       f"Split 0 refit on its 70 training nights as in the run: it stops after 100 trees without "
                       f"improvement on the validation nights and keeps the best"
                       f"{', at the same trees as the run' if same else ' (NOT at the same trees as the run)'}. "
                       f"RMSE weighted 1 + level", run, ncols=len(hs), top=0.7)
    rows = []
    for ax, h in zip(axes, hs):
        c = curves[h]
        it = np.arange(1, len(c["val"]) + 1)
        ax.plot(it, c["val"], color=COLOUR["lightgbm"], lw=1.8, zorder=3)
        ax.plot(c["trees"], c["train"], color=INK2, lw=1.8, marker="o", ms=6, mec="white", mew=1.5, zorder=3)
        reference(ax, f"kept: {c['best']:,} trees", x=c["best"])
        ax.set_title(f"+{h} min ahead", loc="left", fontsize=17, color=INK, pad=12)
        ax.set_xlabel("trees")
        ax.set_ylim(0, None)
        rows += [{"horizon": h, "trees": int(i), "validation_rmse": float(v)} for i, v in zip(it, c["val"])]
        rows += [{"horizon": h, "trees": int(i), "training_rmse": float(v)} for i, v in zip(c["trees"], c["train"])]
    axes[0].set_ylabel("RMSE, people/m² scale")
    legend(fig, [Line2D([], [], color=COLOUR["lightgbm"], lw=1.8, label="validation nights (decide when to stop)"),
                 line_key(INK2, "training nights (50,000-row sample)")])
    save(fig, pd.DataFrame(rows), out, "training_curves")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, default=None, help="train_eval run folder (default: the newest *_seeds run)")
    ap.add_argument("--learning", action="store_true",
                    help="also refit LightGBM for the learning curve and split 0's training curves (about 8 min)")
    args = ap.parse_args(argv)
    plt.switch_backend("Agg")
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"]})
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # DejaVu (glyph fallback) has no semibold
    t0 = time.time()
    run = args.run or newest_run(data.hack_data() / "runs")
    cfg = json.loads((run / "config.json").read_text(encoding="utf-8"))
    al, er = pd.read_csv(run / "alerts.csv"), pd.read_csv(run / "errors.csv")
    fired = pd.read_csv(run / "fired_alerts.csv", dtype={"zone_id": str})
    seeds, hs = cfg["seeds"], params.load().forecast.horizons
    boosters = {s: {h: lgb.Booster(model_file=str(run / "models" / f"seed{s}" / f"lgbm_{features.label(h)}.txt"))
                    for h in hs} for s in seeds}
    meta, zones = data.load_meta(), load_zones()
    nights = hotspots.add_level(data.load_nights(), zones)
    x = features.build(nights, meta, zones, neighbours(list(zones.index), CONTRACTS))
    print(f"{run.name}: {len(seeds)} splits, {len(x):,} feature rows ({(time.time() - t0) / 60:.1f} min)", flush=True)
    S = splits(x, nights, meta, boosters)
    warn = warnings(S, fired)
    recall = warn.groupby(["seed", "method"])["warning_min"].apply(lambda w: w.notna().mean())
    agree = np.allclose(recall.to_numpy(), al.set_index(["seed", "method"])["recall"].reindex(recall.index).to_numpy())
    print(f"check: the saved models give the run's LightGBM alerts again in {same_alerts(S, al, fired)} of "
          f"{len(seeds)} splits; recall per split and method as in alerts.csv: {agree}", flush=True)
    out = run / "charts"
    out.mkdir(exist_ok=True)
    chart_error(er, out, run.name)
    chart_warning(warn, out, run.name)
    chart_tradeoff(tradeoff(S), out, run.name)
    imp = importance(boosters)
    chart_groups(imp, out, run.name)
    chart_features(imp, out, run.name)
    chart_examples(warn, S, nights, fired, al, zones, out, run.name)
    if args.learning:
        lt, curves = learning(x, nights, meta, seeds)
        chart_learning(lt, al, er, out, run.name)
        chart_curves(curves, cfg, out, run.name)
    print(f"charts in {out} ({(time.time() - t0) / 60:.1f} min)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
