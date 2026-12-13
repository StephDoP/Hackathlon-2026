---
tags: [experiment, lightgbm, alerts, simulated]
type: experiment
date: 2026-12-12
id: EXP-01
status: official run 20261212-234738_seeds (fixed tuner), GO
---

# EXP-01: hotspot forecaster v1 against the baselines (SIMULATED)

| Field | Value |
|---|---|
| Question | At the same false-alert budget, does LightGBM warn the control room earlier than a threshold alarm about hotspots outside the stage areas? |
| Primary metric | Warning minutes per hotspot episode (a miss counts 0); secondary: share of episodes warned 10+ min ahead (`recall_10min`), forecast RMSE |
| Baselines | Threshold alarm on the current hotspot level; persistence (forecasts); average for the time of night |
| Data (real / simulated) | **SIMULATED**: 100 + 2 PedNStream nights made on M1's laptop (`hack-data\nights`, 12 Dec 21:39), hotspot level of D-019 (stages not scored; walkways, gates, WCs, food, fun) |
| Split | By night, 70 / 15 / 15; validation sets early stopping and every method's alert threshold (2 false alerts a night); test nights scored only |
| Seeds | 5 splits (seeds 0 to 4); 33 to 53 test episodes each |
| Compute and runtime | 5.8 min for 5 seeds on the laptop (official run; 6.0 for the first), 12 threads on the performance cores; models 562 to 1,431 trees, none at the 2,000 cap |

Official run: `hack-data\runs\20261212-234738_seeds` (12 Dec 23:47, 5.8 min, fixed tuner; quick run `20261212-234652_quick`). The first run, `20261212-232027_seeds`, is superseded: same models, but a mis-tuned alarm (below). Code: the `Stefan` working tree on 12 Dec, not committed. Analysis scripts in the session scratchpad (`interpret_run.py`, `retune.py`, `shuffle_check.py`).

## A tuning bug found and fixed

The run's report showed the threshold alarm at a threshold of 3.99, nearly silent: 2% recall, "6.8 against 0.0 warning minutes". The alarm's useful thresholds sit in the top 0.1% of its scores, and `ml.alerts.tune` tried only 1,001 quantiles, so it jumped from 3.61 (2.3 false alerts a night, just over the budget) to 3.99. Fix: every distinct score is a candidate (regression test `test_the_tuner_finds_thresholds_in_the_top_tail_of_the_scores`). The first run's saved models re-scored with the fixed tuner predicted the numbers below; the official rerun reproduces them exactly (the models are identical, the thresholds are tuned correctly now).

## Results (test nights, mean ± 95% CI over 5 seeds, fixed tuner)

| Method | Warning min per episode | Warned 10+ min ahead | Recall (any warning) | Median warning | Precision | False alerts a night |
|---|---|---|---|---|---|---|
| **LightGBM** | **7.39 ± 1.81** | **30% ± 11** | 49% ± 11 | 14 min | 0.43 ± 0.08 | 2.19 ± 0.42 |
| Threshold alarm | 1.81 ± 1.01 | 4% ± 5 | 58% ± 6 | 1.4 min | 0.46 ± 0.07 | 2.09 ± 0.54 |
| Time of night | 0.93 ± 0.96 | 4% ± 4 | 4% ± 4 | (few hits) | 0.07 ± 0.06 | 1.89 ± 0.13 |

- **GO (5 of 5 seeds):** LightGBM gives 5.6 ± 1.0 more warning minutes per episode than the alarm, 4.1 times as many, and warns 10+ min ahead on 26 ± 7 percentage points more episodes.
- The alarm catches slightly more episodes, but 1 to 2 minutes before they start, too late to act. Its "catches" are the level crossing about 3.6 just before it crosses 4.
- Forecast error: LightGBM's RMSE is 48 to 52% below persistence at every horizon (0.20 / 0.24 / 0.25 against 0.38 / 0.48 / 0.54 people/m2). Average precision for a new hotspot within h minutes is 0.26 to 0.34, against 0.01 to 0.04 for persistence.
- **The lead holds at every alert budget.** Reading each method's test curve at a cap on false alerts, LightGBM gives more warning minutes per episode than the alarm in 5 of 5 seeds at every cap from 0.5 to 10 a night. The thresholds here are read off the test curve, so this compares curves; the tuned numbers are in the table above.

| False alerts a night, at most | 0.5 | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|
| LightGBM, warning min per episode | 4.1 | 5.6 | 7.4 | 7.9 | 8.6 | 10.4 |
| Threshold alarm, warning min per episode | 0.3 | 0.6 | 1.9 | 2.4 | 3.5 | 5.0 |
| LightGBM, warned 10+ min ahead | 15% | 21% | 30% | 32% | 35% | 43% |
| Threshold alarm, warned 10+ min ahead | 0% | 1% | 5% | 6% | 10% | 17% |

  At 0.5 false alerts a night, LightGBM already gives more than twice the warning the alarm gives at 2 a night. Even at 10 false alerts a night, the alarm gives less warning (5.0 min per episode) than LightGBM at 1 a night (5.6). The alarm wins only on raw recall at 2 or more false alerts a night, because it counts last-minute catches. In seed 0 both catch the same share (63%), but LightGBM warns 8.4 min per episode against 2.2.
- **Where it works** (official thresholds, 5 seeds pooled): gate queues 16 of 16 caught (median 23.5 min ahead); walkways 90 of 188, 48% (10.5 min); food 6 of 12 (25 min); Berăria approach 70%, Planet walk 58%. **Where it doesn't:** WCs 0 of 11, Bar promenade 0 of 9, Arena approach 28%, North promenade 29%, hotspots after 03:00 0 of 8.
- **By severity** (a breakdown made after the run, 5 seeds pooled; details in [[EXP-02-forecaster-improvement-levers]]): of the 51 hotspots that reach red, LightGBM catches 78% against the alarm's 59%, and warns 10+ min ahead on 37% against 4% (better in 5 of 5 seeds). The alarm's extra catches are brief blips under 10 min and below red: 58% against 31%.
- The misses are briefer: a median of 6 min above amber against 10 for the caught ones, with peaks of 4.7 against 4.9. False alerts fall on walkways (108), food (45), gates (10) and fun (1) over 75 test nights.
- **What drives it** (share of gain): at +10 min, the level now (42%) and the busiest walkway (14%); at +30 min, the zone's density (24%), **the Arena's minutes to set end (12%)**, the queue (9%) and the minute of the night (7%). The model learned that walkways fill when the main stage empties.

## Charts (`ml/report.py`, 13 Dec 02:50)

`python -m ml.report` (about 40 s, no training) writes a 16:9 PNG and a CSV with the same numbers for each chart to `HACK_DATA\runs\20261212-234738_seeds\charts\`. Every chart is stamped SIMULATED and shows the baselines on the same axes; bands are 95% t-intervals over the 5 splits. Before drawing, it checks that the saved models give the run's LightGBM alerts again (5 of 5 splits) and that recall per split and method equals `alerts.csv` (it does).

| Chart | What it says |
|---|---|
| `forecast_error` | Error 37% to 48% below the best baseline at +10, +20 and +30 min (0.20 to 0.25 against 0.38 to 0.40). In amber minutes the error is 1.3 to 1.8: it under-forecasts peaks, which is why the alert threshold sits near 3.7, below amber |
| `warning_time` | Share of hotspots warned at least X min ahead. 1+ min: alarm 58%, LightGBM 49%. 5+ min: 41% against 8%. 10+ min: 30% against 4%. 20+ min: 19% against 2%. The alarm's extra catches come in the last minutes |
| `warning_vs_false_alerts` | The pitch chart from Next 1. LightGBM gives more warning at every budget from 0.25 to 10 false alerts a night: 7.4 against 2.1 min per hotspot at 2 a night, and the alarm at 10 a night (5.0) stays below LightGBM at 1 a night (5.9). The thresholds are swept on the test nights with a finer grid than the table above, so values differ from it by up to 0.4 min |
| `what_drives_it_groups` | Share of split gain by input group. The zone's state now falls from 73% at +10 to 49% at +30; the clock and site rise from 11% to 23% and the line-up from 6% to 15%; neighbouring zones stay at 3 to 4% |
| `what_drives_it_features` | Top input at +10: hotspot level now (42%). At +30: density now (24%), minutes to the Arena set's end (12%), queue now (9%), minute of the night (7%) |
| `example_hotspots` | A typical catch: Planet walk, night 76 (split 2). The forecast climbs from 00:06 while the level is still 0.3, crosses its threshold at 00:31 and warns 11 min before the hotspot; the alarm misses it, because the level jumps from 1.8 to 4.5 in 3 min. The worst miss: Berăria approach, night 55 (split 3). The forecast reaches 3.68, just under its 3.76 threshold, a minute before the hotspot; the alarm catches it 3 min ahead, after a false alert at 22:40 |

With `--learning` (about 10 min of refits, run by the user): `learning_curve` (7, 17, 35, 52 and 70 training nights, 5 splits) and `training_curves` (split 0: validation and training error after each tree, and the tree kept). A smoke test on split 0 stopped at the same trees as the run (1,028, 565 and 562) and gave 3.2 min of warning per hotspot with 7 training nights, against 7.4 with 70.

Reading the charts: gain share shows what the model uses, not cause and effect, and overlapping inputs split the credit (the level is the highest of density, busiest walkway and queue wait, so "level now" at +10 and "density now" at +30 are largely one signal). The 5 splits re-use the same 100 nights, so the intervals are approximate.

## Sanity checks

| Check | Result |
|---|---|
| Label shuffle (seed 0, training labels shuffled) | Collapses: 1 to 10 trees, 0 recall, 0 warning minutes, RMSE 0.63 (worse than persistence), AP at the base rate 0.002 |
| Leakage | `train_eval` preflight: no feature changes when the second half of a night changes; no `hidden_*`; labels equal to the level later on every row |
| Repeatability | Both runs give the same 15 models (the same best iteration for every seed and horizon; forecast errors equal to 1e-15); the quick run equals seed 0 of the full run exactly; the saved models reproduce the reported metrics exactly |

## Caveats (what this does NOT show)

- **Nothing here is measured at a real event.** The forecaster learns the twin's dynamics on SIMULATED nights. Real gains need real counts (CCTV, gate scans) in a pilot.
- The forecaster sees walkway densities and queue waits that a real site would have to measure. Missing or noisy sensors are not tested.
- **It under-forecasts peaks:** the RMSE at amber minutes is 1.3 to 1.8 people/m2. Use it as an alert score (threshold 3.7), not as a literal density on the map, until P(amber) is calibrated (PLAN: conformal residuals).
- 5 splits of 15 test nights give wide intervals: recall varies from 38% to 63% between splits.
- WC queues are rarely hotspots in these nights (11 test episodes over 5 splits) and none is caught; food queues (12) are caught half the time. Both counts are too small to judge.
- On test nights both methods run slightly over the 2-a-night budget (2.19 and 2.09 false alerts), because thresholds are set on only 15 validation nights.
- One map and one line-up template. Other layouts and festivals are untested.

## Next

1. ~~Pitch chart: warning minutes per episode against false alerts a night~~ Done: `warning_vs_false_alerts.png` (see Charts).
2. Calibrate P(amber) before showing forecast values on the map.
3. If time allows: WCs and the Bar promenade (0 caught); a queue-trend feature is the first thing to try.

Links: [[decision-log]] (D-019), [[PLAN (WIP)]] (Forecaster design, Evaluation protocol), [[hour-log]].
