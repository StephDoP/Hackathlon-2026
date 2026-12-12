---
tags: [sprint, hour-log, build]
type: log
date: 2026-12-12
---

# Hour log (Sat 12 to Sun 13 Dec 2026, Bucharest time)

One entry per checkpoint or notable event, as `### H+NN (HH:MM) - who`, then 1 to 4 bullets (done, problem, decision). Newest at the bottom. This becomes the pitch's "how we built it". Plan: [[PLAN (WIP)]].

### H+00 (10:00) - All
- The organisers gave the green light; the build started.
- Split of work: a colleague fills in [[solutionCrowdSpread]] and does every map task; M1's laptop works only on the LightGBM forecaster (`ml/`).

### H+00 (10:15) - M1
- `hack26` ready: Python 3.12.16 from conda-forge (Anaconda's default channel needs a paid licence at large organisations), all pinned packages, workshop check passed (0.23 s), ML stack OK. LightGBM's pip build has no GPU support, so it trains on the CPU (20 threads).
- Flowcharts of the author's pipeline and ours: [[lightgbm-flowcharts]]. The workshop has no forecaster; the author's own one (benchmark repo) uses XGBoost.
- Step 0.5 done on local branch `Stefan` (not pushed yet); step 1.4 `ml/data.py` done early, 16 tests pass on a fake table (2 nights, 3 zones).

### H+00 (10:20) - M1
- D-010: no weather. M2 generates the data on the 2D map from one night schedule template (artists, stages, set times, crowds), randomised into 500 nights; each artist has an impact factor that sets how many people head and queue for its stage.
- Plan, contracts (`act_pop` → `act_impact`; `rain`, `temp_c`, `rain_start` removed), flowcharts and `ml/data.py` updated; branch `Stefan` pushed.

### H+00 (10:30) - M1
- D-011: M3 draws the 2D map and puts every building into one of 7 movability classes (1 stages and gates, hardest to move; 7 other, easiest). Stages and entrances stay put by default.
- Plan updated: new `buildings.csv` contract, "Building classes" section, move effort as a third layout-search objective, and no class 1 or 2 moves in cards.
