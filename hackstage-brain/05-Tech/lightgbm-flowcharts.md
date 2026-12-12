---
tags: [tech, ml, lightgbm, flowchart, design]
type: design
date: 2026-12-12
status: proposal for M1's build (ml/); follows the Forecaster design in PLAN (WIP)
---

# LightGBM flowcharts: the author's pipeline and ours

> **The PedNStream workshop has no LightGBM.** Its four notebooks, `tools.py` and README only run simulations: they show how OD weights shape pedestrian flows (checked 2026-12-12 at commit `5747607`). The author's own gradient-boosting forecaster is in a different repo, [Benchmarking-Crowd-Flow-Prediction](https://github.com/WaimenMak/Benchmarking-Crowd-Flow-Prediction) (Mai et al. 2025, IEEE T-ITS), and it uses **XGBoost**, not LightGBM. That repo has no licence file, so we read it but copy no code.
>
> So section 1 shows the author's two pieces: the workshop's simulation loop (Figure 1a), which is what our twin reuses to make data, and the benchmark's gradient-boosting forecaster (Figure 1b), the closest "original" to our model. Section 2 (Figure 2) is our approach for NIBIRU. Section 3 lists what we change and why. Related: [[PLAN (WIP)#Forecaster design]] · [[pednstream]] · [[2026-12-11-algorithm-literature-review]] · [[2026-12-11-lightgbm-crowd-repos]].

## 1. The author's pipeline

### Figure 1a: PedNStream workshop, simulation only (no forecaster)

```mermaid
flowchart TD
  NET["Network folder<br/>sim_params.yaml · node_positions.json · names.json<br/>(Station Square or Amsterdam)"] --> RUN["run(od, demand, arrivals, links, open_routes)"]
  OD["OD weights per origin<br/>fixed, or one value per step (switch, ramp)"] --> RUN
  ARR["Arrivals per gate<br/>arrival_plan → custom demand function"] --> RUN
  RUN --> GEN["NetworkEnvGenerator.create_network<br/>(od_tracking on)"]
  GEN --> LOOP["For each 10 s step t:<br/>set gate widths of open or closed routes,<br/>then net.network_loading(t)"]
  LOOP --> RES["Result: density, flow and speed<br/>per walkway and step"]
  RES --> KPI["kpis(): total demand, people reaching each destination,<br/>turned away at gates, worst corridor, peak density,<br/>corridor-minutes congested"]
  RES --> PLOT["Maps, plots and animation"]
```

### Figure 1b: the author's gradient-boosting forecaster (XGBoost, benchmark repo)

```mermaid
flowchart TD
  SIM["Simulated train station<br/>scenarios such as train delay, high demand, evacuation"] --> SEN["35 virtual sensors<br/>flow left→right, right→left, sum"]
  SEN --> WIN["Sliding windows<br/>input: last 12 steps · target: next 12 steps"]
  WIN --> SCL["Scale each feature"]
  SCL --> SPL{"Dataset"}
  SPL -->|in-distribution| ID["train / val / test windows"]
  SPL -->|out-of-distribution| OOD["train / val / test windows<br/>from unseen conditions"]
  ID & OOD --> LAY{"Model layout"}
  LAY -->|v1: one global model| G1["One XGBRegressor<br/>input: 12 steps × 3 flows × 35 sensors, flattened<br/>output: all 12 × 3 × 35 values"]
  LAY -->|v2: one model per sensor| G2["35 XGBRegressors<br/>input: own sensor's 12 × 3 values<br/>output: own next 12 × 3 values"]
  G1 & G2 --> FIT["Squared error; early stopping after 10 rounds<br/>on validation RMSE"]
  FIT --> PRED["Predict test windows; undo scaling"]
  PRED --> MET["Masked RMSE, MAE and MAPE:<br/>averaged, at step 6 and at step 12"]
```

In the published code the `fit` calls are commented out and saved models are loaded, so the repo reproduces the evaluation, not the training run.

## 2. Our approach for NIBIRU (Figure 2)

Everything below runs on **SIMULATED** data from our twin. Owners: M2 builds the twin; M1 builds everything in `ml/`.

```mermaid
flowchart TD
  subgraph DATA["1 · Data from the twin (M2) · SIMULATED"]
    TPL["Night schedule template (M2)<br/>artists, stages, set times,<br/>impact factor per artist"] --> RNG["Randomised per night with a seed<br/>line-up, set times, impact factors,<br/>attendance, arrivals, behaviour (hidden_*)"]
    RNG --> TWIN["NIBIRU twin: PedNStream 4a85236<br/>+ queue walkway and gate at each entrance<br/>+ stage queues, venue stocks, dwell times,<br/>logit venue choice"]
    TWIN --> NT["Night table per minute and zone<br/>people, density, inflow, outflow, queue,<br/>line-up timing, act impact"]
    NT --> NIGHTS["About 100 nights + nights.csv<br/>split by night 70/15/15<br/>+ sealed demo night + stress night"]
  end

  subgraph FEAT["2 · Features · ml/features.py"]
    GRP["Group by night and zone<br/>(lags never cross nights)"] --> X["Now: density, people, queue, inflow, outflow<br/>History: lags 1 to 15 min; mean, max, slope over 5 and 15 min<br/>Neighbours: inflow, highest density<br/>Line-up: minutes to set start and end, act impact<br/>Context: time, entered so far, zone type (no weather)"]
    X --> Y["Labels: density at t+10, t+20, t+30<br/>never hidden_* settings, never anything after t"]
  end

  subgraph MODEL["3 · Models · ml/forecast.py, ml/uncertainty.py"]
    LGB["Per horizon h = 10, 20, 30 min:<br/>one LGBMRegressor for all zones<br/>weight 1 + density · early stopping on validation nights"]
    CQR["MAPIE ConformalizedQuantileRegressor<br/>80% band: fit on train, conformalize on validation"]
    PAM["P(amber): validation residuals grouped by forecast band<br/>P = share with forecast + residual ≥ 4 people/m²"]
    LGB --> PAM
  end

  subgraph DECIDE["4 · Decisions · ml/alerts.py, reasons.py, kb.py, cards.py"]
    ALR{"Highest P(amber) over the 3 horizons<br/>≥ threshold?<br/>threshold = 2 false alerts per night on validation"}
    ALR -->|no| WATCH["Keep watching"]
    ALR -->|yes, once per episode| ALERT["Alert: zone, ETA, P(amber)"]
    ALERT --> WHY["SHAP: top 3 reasons as plain phrases"]
    ALERT --> MATCH["Matcher over kb.csv<br/>zone type, alert level, set-up ≤ ETA − 5 min"]
    MATCH --> ROLL["Roll-outs in the twin (M2)<br/>with vs without each candidate, 5 sampled settings"]
    ROLL --> RANK["Rank: people-minutes above amber avoided,<br/>minus new hotspots elsewhere"]
    WHY & RANK --> CARD["Card to the event team<br/>AI recommendation: staff decide"]
  end

  subgraph PROOF["5 · Proof · ml/evaluate.py · SIMULATED"]
    EV["Test nights × 5 seeds against baselines:<br/>persistence, threshold alarm, time-of-night average"] --> MET["Warning minutes · recall and precision at the budget ·<br/>average precision · new hotspots caught · high-density error"]
    MET --> GO{"18:00 go/no-go: earlier warning than<br/>the threshold alarm at the same budget?"}
    GO -->|yes| KEEP["LightGBM stays the forecaster"]
    GO -->|no| SWAP["Check labels and leakage; else roll-outs forecast,<br/>LightGBM becomes the challenger"]
  end

  NIGHTS --> GRP
  Y --> LGB
  Y --> CQR
  PAM --> ALR
  CQR --> DASH["Dashboard timeline: forecast + 80% band"]
  LGB --> EV
  ALERT --> EV
  CARD -->|approved| TWIN
```

## 3. What we change, and why

| Step | Author's benchmark (XGBoost) | Ours (LightGBM, NIBIRU) | Why |
|---|---|---|---|
| Data | Train-station simulation; 35 sensors | PedNStream twin of NIBIRU with gate and stage queues and venue stocks; about 100 nights (D-014) randomised from one night schedule template | Our venue, our line-up, our scenarios |
| Target | Next 12 steps of flows (3 per sensor) | Zone density at +10, +20 and +30 min | Amber and red are densities (4 and 5 people/m²); 10 to 30 min leaves time to act |
| Inputs | The last 12 raw steps, flattened | Engineered features: lags, trends, neighbours, line-up timing and each act's impact factor (no weather) | Festival crowds follow the line-up; trees need lags and trends spelled out |
| Model layout | One global multi-output model, or one model per sensor | One model per horizon, all zones pooled, zone type as a category | More rows per model; zones share patterns; 3 models instead of one per zone |
| Library | XGBoost | LightGBM | Same tree family (D-009); fast histogram training on millions of rows on our CPU (20 threads); native categories; MIT |
| Loss | Squared error | Squared error, weighted by 1 + density | Errors at high density matter most |
| Uncertainty | None | 80% CQR band and P(amber) | Managers act on a probability; CQR follows the SAIL2025 forecaster (Daamen et al. 2026) |
| Explanations | None | SHAP top 3 reasons per alert | Every card says why |
| Splits | Windows split into in-distribution and out-of-distribution sets | By night, 70/15/15; sealed demo night; stress night outside the ranges | No leakage between nights; an honest demo on an unseen night |
| Output | Error metrics | Alerts → matcher → roll-outs → cards | The goal is prevention, not just prediction |
| Metrics | RMSE, MAE, MAPE at steps 6 and 12 | Warning minutes, recall and precision at a fixed false-alert budget, average precision, new hotspots caught, high-density error; 3 baselines; 5 seeds | Measures what the event team cares about |

## Sources

- PedNStream workshop, commit `5747607`: https://github.com/WaimenMak/pednstream-workshop (`src/pednstream_workshop/tools.py`, `run()` and `Result.kpis()`)
- Author's benchmark: https://github.com/WaimenMak/Benchmarking-Crowd-Flow-Prediction (`baselines/XGBOOST.py`, `baselines/XGBOOST_v2.py`); Mai, Duives, Krishnakumari and Hoogendoorn (2025), "Evaluating Crowd Flow Forecasting Algorithms for Indoor Pedestrian Spaces: A Benchmark Using a Synthetic Dataset", IEEE T-ITS, doi:10.1109/TITS.2025.3559353
- Our design: [[PLAN (WIP)#Forecaster design]] and D-009 in [[decision-log]]
