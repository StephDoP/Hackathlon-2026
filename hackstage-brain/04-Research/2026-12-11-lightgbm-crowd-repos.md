---
tags: [research, repos, lightgbm, forecasting, digital-twin]
type: research
date: 2026-12-11
confidence: high
---

# LightGBM crowd-forecasting repos, and is PedNStream still our base?

> Question: is there an open GitHub repo, from one author or several, that uses LightGBM to identify or forecast crowd hotspots and that we could build on instead of (or next to) [[pednstream]]?

**Answer:** no repo is a better base. Every LightGBM crowd-forecasting repo we found falls into one of three groups:
- unlicensed student, hackathon or competition code;
- licensed code from a nearby field (e-scooters, buses, rail, airport queues);
- research papers with no code released.

**PedNStream stays the base for the twin**, but we change the pin to commit `4a85236`. That is the commit the author's own workshop pins and tests. It runs **3× faster** than `main` on our laptop, and it supports OD weights that change over time and arrival patterns per gate. LightGBM stays a plain dependency, and three MIT repos below are good references for M1.

## How we searched

| Step | What |
|---|---|
| GitHub repo search | About 60 queries, sorted by stars, in English, Chinese, Japanese and Korean. Examples: crowd/pedestrian/footfall + LightGBM, crowd hotspot, crowd density or flow prediction, festival or event crowd, crowd digital twin, stampede, metro passenger flow (Tianchi), 人流/人群密度/客流 预测, 混雑 予測, 혼잡도 예측 |
| README and code search | LightGBM + crowd terms in READMEs; `gh search code` for LightGBM next to crowd_density, crowd_level, footfall, pedestrian density, hotspot, festival |
| One author's work | All 19 public repos of Weiming Mai (PedNStream's author) |
| Reading | About 35 READMEs plus key source files; 3 papers (TU Delft SAIL2025 group) |
| Test | Windows smoke test of PedNStream at the workshop's commit, using only the tool's own example and the workshop's own setup check, outside our repo |

## Key findings

| Finding | Source | Confidence |
|---|---|---|
| No open repo combines a crowd simulator with a LightGBM hotspot forecaster in a form we could build on | Search above | High |
| LightGBM is "hard to beat" for hotspot forecasting: across 1–6 h, the best spatio-temporal GNN came within 0.02 average precision of it but never passed it | [ofer-geo/sdes-oversupply](https://github.com/ofer-geo/sdes-oversupply) (MIT) | High (one city, scooters, not people) |
| LightGBM quantile models tie with an STGCN for demand forecasting, and a simulation then tests the forecast-driven plan | [jawherkhalifa-drugit/transit-demand-twin](https://github.com/jawherkhalifa-drugit/transit-demand-twin) (MIT) | Medium |
| SAIL2025 (TU Delft) ran LightGBM + Kalman filter + conformalized quantile regression (CQR, 90% intervals) live at the event; no code released | Daamen et al. 2026, [Acta Polytechnica CTU Proc. 57:52–60](https://ojs.cvut.cz/ojs/index.php/APP/article/view/11563) | High (abstract) |
| On SAIL2025 sensors, LightGBM leads at 2 h on the busiest sensor (MAE 35.6 vs seasonal naive 85.2 and Chronos-2 49.7); seasonal naive wins at 24 h; no code | Hari et al. 2026, [arXiv 2609.16415](https://arxiv.org/abs/2609.16415) | High |
| PedNStream's author benchmarked crowd-flow forecasters on synthetic simulator data: XGBoost (one model per node) vs VAR, LSTM and GNNs, with in-distribution, out-of-distribution and scenario splits | [WaimenMak/Benchmarking-Crowd-Flow-Prediction](https://github.com/WaimenMak/Benchmarking-Crowd-Flow-Prediction) (no licence: read only) | High |
| The author's workshop (Nov 2026) pins PedNStream to `4a85236` on the `od-tracking` branch, "the od-tracking commit this workshop was tested with". `main` (`d7ecbda`, June 2026) is behind it | [WaimenMak/pednstream-workshop](https://github.com/WaimenMak/pednstream-workshop), `pyproject.toml` | High |
| At `4a85236`, the Delft example ran in **18.0 s** against **55.7 s** at `main` (same laptop, same example). The workshop check installs on Windows with Python 3.13 and runs in 0.23 s with OD tracking on | Our smoke test, 2026-12-11 evening | High |
| PedNStream at that commit accepts OD weights as arrays (one value per step), custom arrival functions per origin, and gate widths per step. The workshop's `make_network()` builds a network from node positions and corridors | Workshop `tools.py` | High |
| PedNStream **drops** arrivals that don't fit into an entrance's first walkway ("turned away"); it doesn't queue them outside the gate | Workshop `sim_params.yaml` comment | High |

## LightGBM crowd repos worth knowing

| Repo | Licence · ★ · last push | What it does | Use for us |
|---|---|---|---|
| [ofer-geo/sdes-oversupply](https://github.com/ofer-geo/sdes-oversupply) | MIT · 0 · 2026-11-13 | Forecasts where e-scooters pile up, 1–6 h ahead on a 100 m grid. One Poisson LightGBM covers all horizons, compared with ST-GNNs. Baselines: no change, same hour last week, usual level. Metrics: average precision (AP) for rare events and "new pile-ups caught". 36 tests on synthetic data | **Best reference for M1's evaluation**: the hotspot metrics and baselines carry over to zones |
| [Marius0G/clarion](https://github.com/Marius0G/clarion) | MIT · 1 · 2026-11-24 | Craiova Hackathon 2026 (Romania): airport crowd control. A per-zone LightGBM corrects camera counts; a Kalman filter per zone; queue-model forecast +30 to +120 min; a Unity twin used only as the test bed; A/B "same day with and without". Uses YOLO11 (AGPL) | **Closest prior art from a Romanian hackathon.** Be ready to say how we differ. Don't reuse its vision part |
| [jawherkhalifa-drugit/transit-demand-twin](https://github.com/jawherkhalifa-drugit/transit-demand-twin) | MIT · 0 · 2026-11-29 | LightGBM quantile forecasts vs STGCN per bus stop, then a SimPy simulation compares forecast-driven and fixed timetables | Reference for the forecaster → twin test-bed structure |
| [RobinaMirbahar/madinah-ethical-spatiotemporal-ai](https://github.com/RobinaMirbahar/madinah-ethical-spatiotemporal-ai) | MIT · 0 · 2026-11-25 | Madinah plaza camera counts at 3-min steps; LightGBM/CatBoost/XGBoost, causal multi-horizon forecasts; a "causality canary" test against future leakage | Idea for a leakage test; the code is over-engineered |
| [simonnaulet/music-festival](https://github.com/simonnaulet/music-festival) | none · 0 · 2026-07-15 | EPITA student project: SimPy festival (gates, stages, bars, toilets) plus gradient boosting forecasting occupancy +30 min vs persistence; split by seed; lags computed per run | Closest concept, but no licence (read only) and no walking network |
| [agave233/2020-CCF-Crowd-Flow-Prediction](https://github.com/agave233/2020-CCF-Crowd-Flow-Prediction) | none · 37 · 2021-12-28 | 1st place, Beijing key-area hourly crowd density (DataFountain 2020): LightGBM + XGBoost blend | Feature ideas only (days ahead, hourly) |
| [PLACE-DS/crowd-prediction](https://github.com/PLACE-DS/crowd-prediction) | none · 3 · 2022-12-13 | Amsterdam counting cameras, 7-day crowdedness, XGBoost and LSTM, with the municipality | Reference only |
| ~40 hackathon "crowd twin" and stampede apps (e.g. GrandPrixGeekRoom, MUSTER, KASC-Crowd-Intelligence-V2, Harshil-Maru/crowd-digital-twin) | Mostly none or AGPL (YOLO) | Dashboards, YOLO counting, LSTM or rule forecasts | Avoid |

Simulators checked again:
- [jupedsim-network](https://github.com/PedestrianDynamics/jupedsim-network) (LGPL-3.0, Jülich): evacuation only, 0.1 s per run. Possibly a stretch for an evacuation check; it can't run a 9 h night of movement between venues.
- The [Mai 2025 benchmark](https://github.com/WaimenMak/Benchmarking-Crowd-Flow-Prediction) used a commercial simulator (PedestrianDynamics), so it's not an option for us.

## Implications for us

1. **Twin:** keep PedNStream (D-007 default) and pin `4a85236b3c47b17f25c2bfe8d5c0ef35651900a7`. Also install `pyyaml pandas tqdm`, which PedNStream uses but doesn't declare.
2. **M2's 11:00 checks:**
   - (a) arrivals per gate and (b) destination shares over time are shown working in the workshop. Confirm them on its station-square network in 10 min.
   - (c) copying the state with `copy.deepcopy` is still open.
3. **Gate queues:** PedNStream turns away people who don't fit into an entrance's first walkway, so M2 adds a long, wide queue walkway in front of each entrance. The entry queues are among NIBIRU's hotspots, so we can't lose them.
4. **Speed:**
   - New estimate: about **20 s per NIBIRU night per core**. Basis: 44 µs per walkway-step × ~150 walkways × 3,240 steps.
   - 500 nights then take about 45 min on 4 workers.
   - Measure again with OD tracking on at 11:30.
5. **M1:**
   - Compute lags and rolling features **within each night only** (group by night), never across nights.
   - Add **average precision** and **"new hotspots caught"** (zones below amber when the forecast is made) next to the existing metrics.
   - Fallback if three models are too slow: one LightGBM with the horizon as a feature.
   - Keep MAPIE CQR: SAIL2025 used CQR live.
6. **Pitch:** "LightGBM + CQR is what TU Delft ran live at SAIL2025; we add a twin that tests a fix before anyone acts." Differences from clarion:
   - a festival, not an airport;
   - our forecaster predicts density 10–30 min ahead, while theirs corrects camera counts;
   - fixes come from a knowledge base and are tested in the twin.

## Sources

- [WaimenMak/PedNStream](https://github.com/WaimenMak/PedNStream) · [WaimenMak/pednstream-workshop](https://github.com/WaimenMak/pednstream-workshop) · [WaimenMak/Benchmarking-Crowd-Flow-Prediction](https://github.com/WaimenMak/Benchmarking-Crowd-Flow-Prediction)
- [ofer-geo/sdes-oversupply](https://github.com/ofer-geo/sdes-oversupply) · [Marius0G/clarion](https://github.com/Marius0G/clarion) · [jawherkhalifa-drugit/transit-demand-twin](https://github.com/jawherkhalifa-drugit/transit-demand-twin) · [RobinaMirbahar/madinah-ethical-spatiotemporal-ai](https://github.com/RobinaMirbahar/madinah-ethical-spatiotemporal-ai) · [simonnaulet/music-festival](https://github.com/simonnaulet/music-festival)
- [agave233/2020-CCF-Crowd-Flow-Prediction](https://github.com/agave233/2020-CCF-Crowd-Flow-Prediction) · [PLACE-DS/crowd-prediction](https://github.com/PLACE-DS/crowd-prediction) · [PedestrianDynamics/jupedsim-network](https://github.com/PedestrianDynamics/jupedsim-network)
- Daamen et al. 2026, [Short-term crowd forecasting for SAIL2025](https://ojs.cvut.cz/ojs/index.php/APP/article/view/11563) · Hari et al. 2026, [arXiv 2609.16415](https://arxiv.org/abs/2609.16415) · Li et al. 2026, [arXiv 2607.17758](https://arxiv.org/abs/2607.17758) · [AiMTT use case: crowd management during events](https://aimtt.nl/use-cases/use-case-1-crowd-management-during-events/)
