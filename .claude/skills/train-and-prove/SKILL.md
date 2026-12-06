---
name: train-and-prove
description: Train models and run simulations so that every improvement claim in the pitch is real. Covers baselines first, held-out evaluation, several seeds, learning curves and bandit or RL reward curves with confidence bands, pitch-ready charts and an experiment note. Use it when the user says "train", "evaluate", "learning curve", "show it improves", "trending upwards", "bandit simulation", "RL training", "A/B", "uplift" or "make the chart for the pitch", or asks whether a result is good, even for a quick sanity run.
---

# train-and-prove: upward curves you can defend

The team wants results that trend upwards. That is the right instinct, because judges remember a curve. But a curve without a baseline, a held-out set and a few seeds is decoration, and three technical jurors will ask about it. The goal is the strongest honest curve the time allows.

## Protocol (every experiment)

1. **Question** in one sentence, one **primary metric**, and at most two secondary metrics.
2. **Baselines first:** random, a simple heuristic ("post the loudest moment", "static plan") and a naive model (mean predictor, popularity). Run them before the main method.
3. **Split:** keep a held-out test set, split by time if the data has time structure. Never tune on the test set.
4. **Seeds:** at least 3, or 5 if cheap. Report mean ± 95% CI (t-interval or bootstrap).
5. **Sanity checks:** a label-shuffle run (it should collapse to the baseline), a scan of features for leakage, and a check that the model can overfit a tiny dataset.
6. **Write it up** in `hackstage-brain/05-Tech/experiments/EXP-NN-<slug>.md` from `Templates/experiment.md`, including what the result does NOT show.

## Evidence that a method improves

| Evidence | When | Notes |
|---|---|---|
| Learning curve vs training-set size | Supervised models (e.g. the engagement predictor) | Metric on a fixed test set at 10, 25, 50 and 100% of the data |
| Online reward vs rounds | Bandits: Thompson sampling or LinUCB vs ε-greedy, random and a heuristic | Plot rolling mean reward per round and cumulative regret |
| RL training curve | PPO and similar | Evaluate the deterministic policy every N updates, 5 seeds, vs static and greedy baselines |
| Uplift with CI | Final comparison | Bar chart of method vs baselines on the same axis |
| Robustness | Simulations | The same comparison across scenarios and parameter ranges |

## Bandit simulation recipe

- **Arms:** discrete creative choices, e.g. moment type × hook length × caption style × market.
- **Context:** artist, market and time features.
- **Reward:** an outcome model trained on real data plus calibrated noise, or a replay of real logged labels.
- **Horizon:** campaign days × posts per day.

Compare policies on identical reward draws within each seed (common random numbers), so differences come from the policy rather than luck.

## Charts for the pitch

- One message per chart, stated in the title, e.g. "Bandit beats random by X% after 10 days (simulated)".
- Put the baseline on the same axes and shade the CI band. Label "simulated" or "real data" in the title or subtitle.
- Use large fonts readable from the back of the room, 16:9. Save a PNG with its source data as CSV next to it. If the `dataviz` skill is available, follow it for palette and layout.
- If the curve doesn't go up, show it anyway in the notes and diagnose why (no signal? not enough capacity? too much noise?), then fix the experiment. Never smooth the curve or cherry-pick seeds.

## Compute on the owner's laptop

RTX 4060 8 GB, 64 GB RAM. Cache features to disk (`HACK_DATA`), keep runs to minutes, use at most 3 or 4 workers and stay on AC power. In 24 h, prefer LightGBM or linear models on frozen embeddings to fine-tuning large models.
