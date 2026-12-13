"""Evaluate deal recommendations on the test nights (M2), SIMULATED: python -m scripts.eval_deals

Reads HACK_DATA/deals/rollouts.parquet (scripts/make_deal_rollouts.py). For every hotspot of the
test nights, one deal is picked by each policy and scored by what it did in the twin:
  nothing     no deal (the baseline: cut 0)
  random      a deal that fits, at random (its expected cut)
  fixed       always the same deal: the one with the best mean worst-case cut on the training nights
  learned     LightGBM (twin/recommend.py) trained on the training nights; picks the deal with the
              best predicted worst case over the three appeal levels; 5 seeds
  hindsight   the deal with the best worst case in the twin (an upper bound, chosen with the answer;
              also what the live "tested" ranking does, for which the noise makes it optimistic)
Each pick is scored at all three appeal levels, because the true appeal is unknown.
Writes HACK_DATA/deals/report.md and deal_table.csv.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ml.data import hack_data
from twin import recommend
from twin.deals import LEVELS, load_deals
from twin.recommend import HOTSPOT, TARGET

SEEDS = (0, 1, 2, 3, 4)


def score(picks: pd.Series, test: pd.DataFrame) -> pd.DataFrame:
    """Per hotspot and level: the cut, the base and the verdict of the picked deal (picks: hotspot -> deal)."""
    t = test.set_index(HOTSPOT)
    chosen = t[t["deal_id"] == picks.reindex(t.index).to_numpy()]
    out = chosen.reset_index()[HOTSPOT + ["level", "deal_id", TARGET, "over_pm_base", "noise_pm", "new_hot"]]
    out["verdict"] = recommend.verdict(out[TARGET], out["noise_pm"])
    return out


def summary(scored: pd.DataFrame, n_hot: int, rng: np.random.Generator) -> dict:
    """Mean cut per hotspot (a hotspot without a pick counts as 0), its 95% bootstrap interval,
    and the share of hotspots where the pick helps or backfires."""
    cut = np.zeros(n_hot)
    cut[: len(scored)] = scored[TARGET].to_numpy()
    boot = [rng.choice(cut, n_hot).mean() for _ in range(2000)]
    return {"mean_cut": cut.mean(), "lo": np.percentile(boot, 2.5), "hi": np.percentile(boot, 97.5),
            "helps": (scored["verdict"] == "helps").sum() / n_hot, "backfires": (scored["verdict"] == "backfires").sum() / n_hot,
            "new_hotspot": (scored["new_hot"] != "").sum() / n_hot}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=None, help="deal dataset folder (default HACK_DATA/deals)")
    args = ap.parse_args()
    folder = Path(args.data or hack_data() / "deals")
    data = pd.read_parquet(folder / "rollouts.parquet")
    gen = json.loads((folder / "generation.json").read_text(encoding="utf-8"))
    train, test = data[data.split.isin(["train", "val"])], data[data.split == "test"]
    hot_test = test.drop_duplicates(HOTSPOT)[HOTSPOT]
    n_hot = len(hot_test)
    rng = np.random.default_rng(0)

    rows = []
    def add(policy, picks_by_level):
        for level in LEVELS:
            s = picks_by_level(level)
            rows.append({"policy": policy, "level": level, **summary(s, n_hot, rng)})

    add("nothing", lambda lv: test.iloc[:0].assign(verdict=[], new_hot=[]))
    # random: every fitting deal, each hotspot weighted equally
    def rand(lv):
        t = test[test.level == lv].copy()
        t["verdict"] = recommend.verdict(t[TARGET], t["noise_pm"])
        g = t.groupby(HOTSPOT)
        return pd.DataFrame({TARGET: g[TARGET].mean(), "verdict": g["verdict"].agg(lambda v: "helps" if (v == "helps").mean() > 0.5 else "backfires" if (v == "backfires").mean() > 0.5 else "-"),
                             "new_hot": g["new_hot"].agg(lambda v: "x" if (v != "").mean() > 0.5 else "")}).reset_index()
    add("random", rand)
    order = recommend.worst_case(train).groupby("deal_id")[TARGET].mean().sort_values(ascending=False)
    def first_fitting(g):
        have = set(g["deal_id"])
        return next((d for d in order.index if d in have), None)
    fixed = test.groupby(HOTSPOT).apply(first_fitting, include_groups=False)
    add(f"fixed ({order.index[0]})", lambda lv: score(fixed, test[test.level == lv]))
    hind = recommend.pick(test)
    add("hindsight (upper bound)", lambda lv: score(hind, test[test.level == lv]))

    learned_rows, picks_count = [], []
    for seed in SEEDS:
        model, cats = recommend.fit(train, seed)
        picks = recommend.pick(test.assign(pred=recommend.predict(model, cats, test)), "pred")
        picks_count.append(picks.value_counts())
        for level in LEVELS:
            learned_rows.append({"seed": seed, "level": level, **summary(score(picks, test[test.level == level]), n_hot, rng)})
    lr = pd.DataFrame(learned_rows).groupby("level").agg(["mean", "std"])
    for level in LEVELS:
        rows.append({"policy": "learned (LightGBM, 5 seeds)", "level": level,
                     **{k: lr.loc[level, (k, "mean")] for k in ("mean_cut", "lo", "hi", "helps", "backfires", "new_hotspot")},
                     "sd_seeds": lr.loc[level, ("mean_cut", "std")]})
    res = pd.DataFrame(rows)

    # which deals work where (all nights)
    data["verdict"] = recommend.verdict(data[TARGET], data["noise_pm"])
    data["cut_pct"] = 100 * data[TARGET] / data["over_pm_base"].clip(lower=1)
    cat = load_deals()
    table = (data.groupby(["deal_id", "level"]).agg(
        hotspots=(TARGET, "size"), mean_cut=(TARGET, "mean"), median_cut_pct=("cut_pct", "median"),
        helps=("verdict", lambda v: (v == "helps").mean()), backfires=("verdict", lambda v: (v == "backfires").mean()),
        people_at_spot=("claimed", "mean")).reset_index())
    table.insert(1, "deal", table.deal_id.map(cat["deal"]))
    table.to_csv(folder / "deal_table.csv", index=False)
    by_zone = data[data.level == "mid"].pivot_table(index="zone_id", columns="deal_id", values=TARGET, aggfunc="mean").round(0)
    picked = pd.concat(picks_count, axis=1).fillna(0).mean(axis=1).sort_values(ascending=False).round(1)

    fmt = lambda df, index=False: "```\n" + df.to_string(index=index) + "\n```"   # as scripts/train_eval.py
    res_show = res.assign(**{c: (100 * res[c]).round(0).astype(int).astype(str) + "%" for c in ("helps", "backfires", "new_hotspot")},
                          mean_cut=res.mean_cut.round(0), ci95=res.apply(lambda r: f"{r.lo:.0f} to {r.hi:.0f}", axis=1)).drop(columns=["lo", "hi"])
    report = [
        "# Deal recommendations: evaluation on the test nights (SIMULATED)", "",
        f"{gen['label']}. Alert {gen['lead_min']} min before each hotspot; {gen['replay_min']} min replayed. "
        f"Train: {train.drop_duplicates(HOTSPOT).shape[0]} hotspots (train and val nights); test: {n_hot} hotspots.", "",
        "**Cut** = people over the amber limit (people - 4/m2 x area, every zone and minute) removed by the deal, in people-minutes; "
        "a hotspot moved elsewhere counts against it. **Helps / backfires**: the cut is above / below the replay's chance variation.", "",
        "## Policies (one deal per hotspot)", "", fmt(res_show[["policy", "level", "mean_cut", "ci95", "helps", "backfires", "new_hotspot"] + (["sd_seeds"] if "sd_seeds" in res_show else [])]), "",
        "## Deals the learned policy picks (test hotspots, mean over seeds)", "", fmt(picked.rename("picks"), True), "",
        "## Each deal, all hotspots", "", fmt(table.round(2)), "",
        "## Mean cut by hotspot zone and deal (mid appeal)", "", fmt(by_zone, True), "",
    ]
    (folder / "report.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report[:8]))


if __name__ == "__main__":
    main()
