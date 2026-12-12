---
tags: [plan, sprint, ml, core-machine]
type: plan
date: 2026-12-12
status: active from 10:50 until gate B2 (ready to receive the data); then [[PLAN (WIP)]] takes over
---

# Core machine plan (M1's laptop): ready to receive the data

> **Role (D-012):** this laptop is the project's core machine. It trains, evaluates and interprets. The colleagues make its inputs: M2 the nights (one night schedule template randomised into 500 nights), M3 the map (zones, walkways, and buildings with their movability classes). This plan takes the machine from now to **ready**: when a delivery lands, one command checks it, and one command trains, evaluates, explains and writes a report with charts.
>
> It follows [[PLAN (WIP)]] (steps 1.4 to 1.6, 2.5 to 2.7 and 4.1) with one change: **everything is built and timed on stand-in data first**, so nothing waits for the twin. What changes from the workshop to our scenario, and exactly what this machine receives: [[workshop-to-nibiru]]. Work stays local until M1 says push.

## Where things stand (10:50)

| Done | Detail |
|---|---|
| Environment | `hack26`: Python 3.12.16 (conda-forge), all pinned packages, setup check passed. LightGBM trains on the CPU (20 threads) |
| Repo | Skeleton; `ml/data.py` (load, check, drop `hidden_*`, split 70/15/15 by night with a seed) with 16 tests |
| Plan | v2.2: no weather; night schedule template with impact factors; building classes |
| Inputs | Only these are needed from the colleagues: the generated nights (M2) and the map contracts (M3). See [[workshop-to-nibiru#3. Handover to the core machine]] |

## What comes in, what goes out

| In | From | Out (from this machine) | To |
|---|---|---|---|
| Night tables and `nights.csv` | M2 | Forecasts per zone at +10, +20 and +30 min, with 80% bands and P(amber) | M3 (replays), M2 |
| `zones.csv`, `nodes.csv`, `links.csv`, `buildings.csv` | M3 | Alerts with an ETA and the top 3 reasons | The cards |
| The demo night's table (21:00) | M2 | Evaluation against the baselines, `pitch/numbers.json`, charts labelled SIMULATED | M3 (slides) |

## Readiness gates

| Gate | Target | What it means |
|---|---|---|
| **A · Ready to receive** | 13:30 (M2's first night is due at 13:00) | `scripts/check_data.py` accepts a delivery or says exactly what is wrong; features and baselines run on any accepted night |
| **B1 · Ready to train** | 15:15 | `python -m scripts.train_eval --quick` runs features → LightGBM → baselines → core metrics on stand-in nights |
| **B2 · Finished** | 17:00 | The full pipeline (bands, P(amber), alerts at the budget, SHAP, report, charts) has run on 500 stand-in nights with 5 seeds, and is timed. Real nights then need only the two commands below |

At 16:00, when the first 100 real nights should arrive, check them and run `--quick` straight away, even if B2 isn't finished: the 18:00 go/no-go needs real numbers.

## Stand-in data: why, and the rules

- **Why:** the twin's first night comes at 13:00 and 100 nights at 16:00. A stand-in lets us build, test and time every step now, at full size (500 nights × about 25 zones × 570 minutes).
- **What:** `ml/standin.py` writes nights in exactly the contract format, from a few equations rather than a simulator:
  - arrivals at two entrances, with gate queues;
  - a line-up with an impact factor per act;
  - stages, bars, food, WC and walkways, with people drifting towards whatever pulls them, plus noise;
  - `hidden_*` settings per night, one demo night and one stress night.
  - 500 nights take about a minute.
- **A built-in check:** in the stand-in, crowds really do follow the line-up. LightGBM must therefore beat persistence at +20 and +30 min, and SHAP must rank the line-up features high. If not, the pipeline has a bug.
- **Rules (honesty):**
  - Stand-in nights live in `HACK_DATA\standin\`, never in `HACK_DATA\nights\`, and their `nights.csv` says `generator = standin`.
  - Every chart and report made from them is stamped **STAND-IN DATA: pipeline test, not results**.
  - No stand-in number goes into the pitch.
- **If PedNStream fails** (the fallback in [[PLAN (WIP)#If we fall behind]]): the team may promote the stand-in to the fallback zone model once M2 has calibrated it. Its nights are then reported as SIMULATED (zone model), no longer as stand-in.

## Machine set-up

| Item | Setting |
|---|---|
| Folders in `HACK_DATA` | `inbox\` (deliveries as they arrive), `nights\` (the accepted real nights), `standin\` (stand-in nights and contracts), `models\`, `runs\` (one folder per run). `sealed\` stays empty here: M1 never sees the demo night's settings |
| Power | On mains; sleep off; Windows "Best performance" while training |
| LightGBM threads | Measure 6, 12 and 20 threads in C6 and keep the fastest. Other heavy jobs: at most 4 parallel processes (heat) |
| Memory | 500 nights ≈ 6.6 M rows × about 45 float32 features ≈ 1.2 GB; fine in 64 GB |
| Every run | Writes `HACK_DATA\runs\<time>_<tag>\` with its config (seeds, parameters, features, which delivery), metrics, report, charts and models, so every number in the pitch traces back to one run |
| PedNStream speed here | Measured at 10:45 on a 36-node, 60-walkway test network with 2 entrances and 6 destinations, 3,420 steps (18:00 to 03:30), PedNStream alone: **14.7 s a night** with OD tracking, 12.1 s without. 4 nights in parallel take 18 s and 8 take 25 s, so **500 nights take about 40 min on 4 workers or 25 min on 8**. The behaviour layer will add time. This machine can therefore also generate the nights, once M2's code is on `main` |

## Steps

All steps are M1's, on this laptop. Times are Bucharest time.

- [ ] **C1 10:50 to 11:05 · Handover message** to M2 and M3, from [[workshop-to-nibiru#3. Handover to the core machine]]: what to send, in which format, where and when. Nights go zipped on the USB stick or through a shared folder; contracts through git. Offer M2 the function that turns a finished PedNStream night into the night table (change 11).
  - Done when: both confirm the formats, or say what they will change.
- [ ] **C2 11:05 to 12:00 · `ml/standin.py`:** stand-in nights as described above. `python -m ml.standin --nights 500 --seed 0` writes `HACK_DATA\standin\nights\`, plus stand-in `zones.csv` and `links.csv` in `HACK_DATA\standin\contracts\`.
  - Done when: 500 nights in under 2 min; amber in some zone-minutes but not most (aim for 2 to 8%); tests pass.
- [ ] **C3 12:00 to 12:30 · `scripts/check_data.py` (intake check).** `python -m scripts.check_data <folder>` checks a delivery and prints one screen:
  - Format: the files and `nights.csv` match; the contract columns are there; every zone and minute is present; zone ids exist in `zones.csv`; density = people ÷ area (within 1%); no negative values; demo and stress nights are marked; the `hidden_*` settings are present (they are dropped on load).
  - **Data quality, sent back to M2:** the share of zone-minutes at amber and at red, per zone type; amber episodes per night; how many of them start from below amber (the "new hotspots" the forecaster must catch). Too few or too many means the twin needs calibrating.
  - `--accept` copies a passing delivery into `HACK_DATA\nights\`.
  - Done when: it passes the stand-in and fails clearly on four broken copies (a missing column, an unknown zone, a missing minute, a density that doesn't match).
- [ ] **C3b (only if M2 wants it in C1) · `ml/ingest.py`:** the night table from a finished PedNStream network plus `zones.csv`, tested on a real PedNStream run of the workshop's Station Square network with a made-up zone map. 30 to 45 min.
- [ ] **C4 12:30 to 13:30 · `ml/zones.py` and `ml/features.py`** (PLAN 1.5).
  - `zones.py`: zone type, area and amber and red people from `zones.csv`; neighbours from `links.csv` and `nodes.csv` (zones joined by a walkway). Without links, the neighbour features are left out instead of failing.
  - `features.py`: the features and labels in [[PLAN (WIP)#Forecaster design]], as float32, with rows from 18:15 to 03:00.
  - Tests: lags never cross nights (the first 15 min of each night are empty); a label is the same zone's density h minutes later in the same night; changing anything after minute t changes no feature at t; no `hidden_*` column.
  - **Gate A.** As soon as M2's first night arrives (13:00), check it with C3 and send M2 the quality report within 15 min.
- [ ] **C5 13:30 to 14:00 · `ml/baselines.py`** (PLAN 1.6): persistence; a threshold alarm on current density; the average for the time of night (per zone, from training nights only).
- [ ] **C6 14:00 to 14:45 · `ml/forecast.py`** (PLAN 2.5): one `LGBMRegressor` per horizon with the plan's settings, early stopping on validation nights and weight 1 + density, saved per run.
  - Time it on 100 and on 500 stand-in nights with 6, 12 and 20 threads. If one model takes over 5 min on 500 nights, train on every second minute.
- [ ] **C7 14:45 to 15:15 · `ml/alerts.py` and the core of `ml/evaluate.py`** (PLAN 2.6 and 2.7).
  - Alerts: one per zone and episode (an episode ends after 10 min below amber); a threshold set on validation nights for the false-alert budget (2 per night); ETA = the first horizon whose forecast reaches 4.
  - Metrics against the three baselines at the same budget: warning minutes, recall and precision, new hotspots caught, and the error weighted towards high density.
  - **Gate B1:** `python -m scripts.train_eval --root "$env:HACK_DATA\standin" --quick` runs end to end.
- [ ] **C8 15:15 to 16:00 · `ml/uncertainty.py`** (PLAN 2.6): the 80% band from MAPIE's `ConformalizedQuantileRegressor`; P(amber) from validation residuals grouped by forecast band; band coverage and a reliability table. Alerts then use P(amber) as their score.
- [ ] **C9 16:00 to 16:30 · `ml/reasons.py` and interpretation** (PLAN 2.7).
  - SHAP `TreeExplainer`: the top 3 positive contributions for each alert, turned into phrases from a table ("the Arena set ends at 22:20").
  - For the team and the jury: SHAP by feature group (now, history, neighbours, line-up, context) for each horizon; the error by horizon, zone type and time of night; the list of missed episodes.
  - At 16:00, meanwhile, check the first 100 real nights and run `--quick` on them.
- [ ] **C10 16:30 to 17:00 · Report and full dry run.** `ml/report.py` writes the charts: warning minutes, recall at the budget, reliability, SHAP by group. Each is stamped SIMULATED or STAND-IN and shows the baselines. Run everything on 500 stand-in nights with 5 seeds and note the time.
  - **Gate B2 (finished):** the core machine is ready. From here [[PLAN (WIP)]] takes over with real nights: the 18:00 go/no-go, then 4.1 (final training on 500 nights).

## When a delivery arrives

```powershell
conda activate hack26
python -m scripts.check_data "$env:HACK_DATA\inbox\<delivery>" --accept
python -m scripts.train_eval --quick             # a few minutes: sanity numbers
python -m scripts.train_eval --seeds 0 1 2 3 4   # the real run; report in HACK_DATA\runs\
```

After every delivery, post the quality report to M2. For new contracts: `git fetch`, then `git merge origin/main`.

## Open questions for the team

| Question | Default |
|---|---|
| Who builds the matcher (`ml/kb.py`, PLAN 2.8) and the cards (`ml/cards.py`, PLAN 3.3), now that this machine focuses on training, evaluation and interpretation? | M1, after gate B2 |
| Does M2 write the night table, or call M1's function (C3b)? | M2 writes it; the function is on offer |
| Should the 500 nights be generated here (more cores; about 25 to 40 min for PedNStream alone)? | Yes, once M2's code is on `main` and M2 agrees |
