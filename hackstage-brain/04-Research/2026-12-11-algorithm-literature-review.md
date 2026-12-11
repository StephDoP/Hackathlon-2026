---
tags: [research, literature-review, algorithms, crowd-forecasting, digital-twin]
type: research
date: 2026-12-11
confidence: medium (33 papers read at abstract level; full texts not read; scores are our judgement)
---

# Which AI algorithm fits CROWD PILOT? A literature review

> **Question:** which algorithms best fit our goal? We need to (1) learn from many synthetic NIBIRU nights, (2) predict hotspots on an unseen night before they form, (3) pick solutions from a knowledge base (`solutionCrowdSpread.md`), and (4) recommend better placement of map elements offline.
> **Method:** 14 Scopus searches on 2026-12-11; abstracts from OpenAlex and Semantic Scholar, plus three abstract pages on the web. Related: [[overview]] · [[PLAN (WIP)]] · [[goal-nibiru-crowd-twin]].

## Top 3 candidates for the core forecaster (goal 2)

| | **1. Gradient-boosted trees** | **2. Twin roll-outs (simulation-based forecasting)** | **3. Spatio-temporal graph neural network** |
|---|---|---|---|
| What it is | LightGBM (or XGBoost or CatBoost) predicts each zone's density 10, 20 and 30 min ahead from recent counts, flows from neighbouring zones and the line-up. Conformal quantiles turn this into a calibrated hotspot probability | Copy the current state into 20 to 50 fast simulator runs with varied behaviour and run them 30 min ahead. Hotspot probability = share of runs above the limit. A Kalman filter keeps the twin in step with what is observed | Zones are graph nodes and walkways are edges. A graph convolution plus a recurrent unit (DCRNN, T-GCN or Graph WaveNet family) forecasts all zones at once |
| Evidence | Best or joint best on real event and tourist data: SAIL2025 (#1), Scheveningen (#2), tourist hotspot (#3) | Real-time forecasts at two music festivals (#15) and Tokyo Dome (#16). Adding an agent model to an ML ensemble cut error by 13% at Kumbh Mela (#6) | A review of 107 studies finds forecasting is converging on these models (#21). Adjacency cut forecast error at event dismissals (#9). They handle irregular zones that grid CNNs can't (#8) |
| Strengths | Trains in minutes on a CPU. Explainable with SHAP ("why this hotspot"). Robust. Easy to forecast several horizons | Nothing to train. Physically consistent. The same runs test solutions ("what if we open Bar 4?") | Learns how crowds spread between zones. Also works as a fast surrogate for the layout search (#10, #31) |
| Weaknesses | Sees spatial effects only through hand-made neighbour features. Can't extrapolate beyond the training ranges | Not a learned model, so it can't be our only "AI". In a synthetic world it shares the ground-truth simulator unless we add mismatch. Costs compute at every forecast | More code and tuning, harder to explain, needs the GPU, higher risk in 24 h |
| Role | **Core** | **Partner:** ensemble member and solution tester | **Challenger:** stretch goal, highest ceiling |

**Scoring** (1 to 5, judgement calls; weights reflect our goal)

| Criterion | Weight | Trees | Twin roll-outs | ST-GNN |
|---|---|---|---|---|
| Accuracy and lead time at 10 to 30 min | 25% | 4 | 4 | 4 |
| Generalises to an unseen night | 20% | 3 | 4 | 4 |
| Explainable to managers | 15% | 5 | 4 | 2 |
| Fits 24 h and our laptop | 20% | 5 | 4 | 3 |
| Reuse for solution testing and layout | 10% | 3 | 5 | 5 |
| Learns from data ("AI depth" for the jury) | 10% | 3 | 1 | 5 |
| **Weighted total** | | **3.95** | **3.80** | **3.70** |

Arithmetic, trees: 0.25×4 + 0.20×3 + 0.15×5 + 0.20×5 + 0.10×3 + 0.10×3 = 3.95. The three are close, so re-score as a team.

**Recommendation:** trees as the trained core; twin roll-outs as the partner that tests knowledge-base solutions and joins an ensemble with the trees (the Kumbh Mela result, #6); the ST-GNN as a challenger if the core works by H8. The pitch line becomes: "we compared gradient boosting, a graph neural network and physics roll-outs on unseen nights".

## The other three parts

| Part | Recommended approach | Evidence |
|---|---|---|
| **1. Synthetic nights** | A fast zone-level (mesoscopic) simulator for thousands of randomised nights. Agent-level 2D only for the map animation and close-ups | A mesoscopic simulation gave real-time festival forecasts (#15). Agent level is slow: 20 min ahead for 3,000 agents took 95 s (#16). Simulated crowd datasets are standard practice (#12, #13, #14) |
| **3. Knowledge base** | Rule-based matching: hotspot type × zone type × alert level → candidate solutions from `solutionCrowdSpread.md`. Drop those whose set-up time exceeds the warning time. Rank the rest by simulated effect (twin roll-outs). An LLM may write the card, grounded in the knowledge base, with every number checked | Escalation matrix (#21) and intervention categories (#25); ontology-based decision support at mass gatherings (#26); simulated what-ifs cut stadium density by 20 to 80% (#33); an LLM grounded in a knowledge graph beat a plain LLM (#28); LLM front end on a crowd twin (#27) |
| **4. Layout** | Surrogate-assisted optimisation: simulate many layout variants, train a surrogate (trees on layout features, or the ST-GNN on edited graphs), search with a genetic algorithm (NSGA-II) or Bayesian optimisation, then confirm the best few in the simulator | Hybrid simulation and optimisation of service-point layouts (#29). A GNN surrogate with R² above 0.99 cut evaluation from 1,800 s to 2.3 s per 100 designs (#31). GNN layout surrogate in building design (#32). Festival stand layout by simulated annealing (#30) |

## Key findings

| Finding | Source | Confidence |
|---|---|---|
| Tree ensembles are the most reliable short-term crowd forecasters on real event and tourist data | #1, #2, #3 | High |
| A LightGBM model with Kalman correction and conformal quantiles gave robust 4-hour forecasts with calibrated 90% intervals at SAIL2025, without any historical data | #1 | High (one event) |
| Every data-driven model trained on simulated data did poorly on **unseen scenario types** | #12 | High (one benchmark, indoor) |
| Adding spatial adjacency (a graph) improves crowd forecasts; GNNs suit irregular zones | #8, #9, #21 | Medium |
| Ensembles that include a simulation model beat single models in complex situations | #6 | Medium |
| Agent-level real-time prediction works but is costly; particle filters don't scale with agents, and ensemble Kalman filters do better | #16, #17, #18 | Medium |
| RL reduced congestion in simulated festival guidance, but it needs a reward design and many runs | #22, #23, #24 | Medium |
| Mixed interventions (design, operations, technology, communication) work best | #25 | Medium (13 studies, mostly observational) |
| An LLM grounded in a knowledge graph gives better guidance than a plain LLM | #28 | Medium (fire evacuation, not festivals) |
| GNN surrogates make layout search hundreds of times faster | #31, #32 | Medium |

## Papers reviewed (33)

| # | Paper | Method | Main finding | Use for us |
|---|---|---|---|---|
| 1 | Daamen et al. 2026, *Short-term crowd forecasting for SAIL2025* (Acta Polytechnica CTU Proc.) | LightGBM retrained during the event + Kalman filter + conformalised quantile regression | Robust 4-hour forecasts with calibrated 90% intervals, learned only from live sensor, weather and event data | Template for our forecaster and calibrated alerts |
| 2 | Hari et al. 2026, *ML and DL for multi-horizon crowd forecasting at Scheveningen Beach* (TRR) | XGBoost, CatBoost, LightGBM, LSTM, Temporal Fusion Transformer | CatBoost best 1 day ahead; CatBoost and LightGBM 7 days; LSTM and LightGBM 30 days. One model per location beat a shared model | Trees first; try a model per zone |
| 3 | Bollenbach et al. 2024, *Short-term occupancy prediction at a touristic point of interest* (IT & Tourism) | Several ML models, explained with SHAP | XGBoost and random forest beat the rest; SHAP shows what drives crowding | Explain every alert |
| 4 | Duives et al. 2019, *Forecasting pedestrian movements using RNNs* (Sensors) | GRU network against 6 benchmarks, GPS traces at a multi-day event | GRU best, even with data from only the first hours of the event | Sequence models as a fallback |
| 5 | Jiang et al. 2019, *DeepUrbanEvent* (KDD) | Recurrent, video-style prediction of citywide crowd maps | At big events behaviour departs from routine; predict the next hour from the current hour | Use the recent state, not only time-of-night averages |
| 6 | Karbovskii et al. 2021, *Ensemble learning for large-scale crowd flow prediction* (EAAI) | Ensemble of time shift, agent-based model and ML; Kumbh Mela CCTV data | Ensemble cut error by 13%; the agent model helped most in complex situations | Combine the ML forecaster with twin roll-outs |
| 7 | Zhang et al. 2018, *ST-ResNet* (Artificial Intelligence) | Residual CNN on city grids | Classic grid baseline (580+ citations) | Not top 3: our zones are irregular |
| 8 | Li et al. 2022, *Crowd flow prediction for irregular regions with Semantic-GAT* (ACM TIST) | CNN plus graph attention network | Grid CNNs can't capture irregular regions; GNNs can | Supports a zone-graph model |
| 9 | Wong et al. 2026, *ST-DIF* (BuildSys) | Area-adjacency graph plus time series; crowds leaving events | Adjacency significantly cut error against time-only models | Neighbour features for trees, or a GNN |
| 10 | Zhang et al. 2024, *Forecaster as a simulator* (Computers & Industrial Engineering) | Knowledge-guided GNN used as the crowd simulator | Beat knowledge-based and data-driven simulators; the knowledge guidance limits drift in rolling forecasts | A GNN can replace slow simulation |
| 11 | Minoura et al. 2021, *Crowd density forecasting by modelling patch-based dynamics* (RA-L) | CNN forecasting density maps from video | Forecasts density maps directly, not each person's path | Not top 3: video-based |
| 12 | Mai et al. 2025, *Crowd flow forecasting benchmark using a synthetic dataset* (IEEE T-ITS) | Simulated scenarios; classical ML to deep time-series models | **All models did poorly on unseen scenario types**; proposes an error metric weighted towards adverse conditions | Randomise training nights; weight high-density errors |
| 13 | Bamaqa et al. 2022, *SIMCD: simulated crowd data* (Expert Systems with Applications) | MassMotion datasets for anomaly detection and prediction | How to build and label synthetic crowd data (crowdedness and severity levels) | Our data card and labels |
| 14 | Gayathri et al. 2025, *Behaviourally informed synthetic datasets* (Results in Engineering) | Pathfinder scenarios; density regression and Level-of-Service classification | R² 0.85 to 0.996; LoS accuracy 94 to 99% (same scenarios as training) | Predict density and an alert class |
| 15 | Matyus et al. 2016, *Simulation-based forecasts of crowd flows at major events* (Traffic and Granular Flow '15) | Fast mesoscopic simulation fed by counting and Bluetooth sensors | Real-time forecasts at two Austrian music festivals; a few sensors were enough | Zone-level roll-outs are proven at festivals |
| 16 | Yasufuku et al. 2024, *Real-time crowd flow prediction and visualisation platform* (J. Disaster Research) | Agent-based simulation in a live platform at Tokyo Dome | Accurate congestion forecasts 10 min ahead; 20 min ahead for 3,000 agents took 95 s | Agent level is slow: roll out zones |
| 17 | Malleson et al. 2020, *Simulating crowds in real time with ABM and a particle filter* (JASSS) | Particle-filter data assimilation | Particles needed grow exponentially with the number of agents | Avoid particle filters at agent level |
| 18 | Suchak et al. 2024, *ABM coupled with an ensemble Kalman filter* (Royal Society Open Science) | Ensemble Kalman filter, Grand Central Station | Much better real-time accuracy, more efficiently than earlier methods | Keep the twin in sync (stretch) |
| 19 | Yano et al. 2026, *Real-time predictive crowd twin by efficient data assimilation* (COMPSAC) | A "lead" simulation runs ahead and a "chase" simulation corrects it; XGBoost destination model | Real-time predictive twin with selective correction | Architecture idea for the live demo |
| 20 | Casadei et al. 2026, *Crowd digital twins: motivation, architecture and roadmap* (FGCS) | Reference architecture | Requirements and components of a crowd digital twin | Vocabulary for the pitch |
| 21 | Zhao et al. 2026, *Context-aware crowd management: a systematic review* (Applied Sciences) | Review of 107 studies, 2020 to 2026 | Forecasting converges on ST-GNNs and simulation-augmented twins; proposes a trigger-and-escalation matrix; asks for explainable AI with people in the loop | Escalation levels for our knowledge base |
| 22 | Kiyama et al. 2025, *Multi-agent RL for pedestrian guidance, Mojiko Fireworks Festival* (Electronics) | MA-DDPG | Reduced congestion in simulation | RL as a later upgrade |
| 23 | Liao et al. 2025, *DRIFT* (IEEE TSMC) | PPO with an LSTM actor-critic controlling entrance inflow | Learns dynamic inflow limits, compared with a static upper bound | Gate control as a knowledge-base action |
| 24 | Nishida et al. 2024, *Multi-objective deep RL for crowd route guidance* (TRR) | Improved Pareto deep Q-network | Beat simple strategies; safety and efficiency conflict | Shows the safety-versus-flow trade-off |
| 25 | Chowhan et al. 2026, *Preventive measures and crowd-management strategies: a systematic review* (Public Health Reviews) | Review of 13 studies | Combined strategies (one-way flows, barriers, operations, monitoring, trained staff) work best | Categories for `solutionCrowdSpread.md` |
| 26 | Delir Haghighi et al. 2013, *Ontology for decision support at mass gatherings* (Decision Support Systems) | Domain ontology plus decision-support architecture | A shared vocabulary makes recommendations consistent | Structure the knowledge base |
| 27 | Vicente-Martínez et al. 2026, *Generative AI-powered digital twins for large-scale events* (Applied Sciences) | Agent-based twin + API + LLM chat interface (TRL 4) | Finds congestion patterns; an LLM front end over the twin | The LLM writes cards; the twin supplies the numbers |
| 28 | Wang T. et al. 2025, *Knowledge-graph-driven LLM for indoor fire evacuation* (Int. J. Digital Earth) | Knowledge graph + LLM + ant-colony routing | Beat a plain LLM; 27% more efficient evacuation in experiments | Ground the LLM in our knowledge base |
| 29 | Mahmoudi et al. 2026, *Hybrid simulation–optimisation of service-point layouts* (J. Advanced Transportation) | Viswalk simulation plus layout optimisation, real CCTV data | Flexible layouts beat fixed assumptions | Method for food trucks and bars |
| 30 | Im et al. 2023, *Stand layout at the Macao Food Festival* (ISPM) | Electrostatic analogy plus simulated annealing | Popular stands "repel" each other, spreading customers | Simple, explainable layout heuristic |
| 31 | Wang W. et al. 2026, *Generative design of station facilities with graph-based acceleration* (Applied Soft Computing) | Evolutionary multi-objective search + physics-informed GNN surrogate | Surrogate R² above 0.99; 1,800 s → 2.3 s per 100 designs | Surrogate-assisted layout search |
| 32 | EG-ICE 2025, *GNNs for building evacuation prediction in BIM workflows* | GNN on layout graphs | Real-time flow prediction during design iterations | The same idea for the NIBIRU map |
| 33 | García et al. 2026, *Stadium ingress under alternative access protocols* (SIMPAT) | Social-force agent model with turnstile data | Access guidelines cut density by about 20%; delaying screening by 2.5 s cut peak local density by about 80% | What-if tests of entrance changes |

## Implications for us

1. **Unseen must not mean out of range.** Randomise every training night widely (line-up, attendance, weather, behaviour, arrival profile). The demo night is a new combination inside those ranges. Report one out-of-range stress test separately and honestly (#12).
2. **Calibrated alerts.** Predict each zone's density at +10, +20 and +30 min with intervals. Alert when the upper bound crosses amber, tuned to a fixed false-alarm rate (#1).
3. **Measure hotspots, not averages.** Report lead time, precision and recall of hotspot alerts, and an error weighted towards high densities (#12). Baselines: persistence, a threshold alarm on current density, and the time-of-night average.
4. **Explain each alert** with SHAP, for example "inflow from the Arena + the headliner ends in 12 min" (#3, #21).
5. **Structure `solutionCrowdSpread.md`** as rows: trigger, zone type, alert level, set-up time, expected effect, risks, who acts (#21, #25, #26).
6. **One engine, two jobs:** the twin roll-outs forecast (partner) and test solutions.
7. **No cheating:** generate the demo night with hidden behaviour settings that the forecaster and roll-outs don't know.
8. **RL is a later upgrade**, to learn which solution works best (#22 to #24).

## Not in the top 3

| Approach | Why not now |
|---|---|
| Grid CNN or ConvLSTM (ST-ResNet, DeepCrowd, patch-based forecasting) | Built for regular grids or video; our map is irregular zones, which GNNs suit better (#8) |
| LSTM, GRU or Transformer per zone | Trees won at short horizons at Scheveningen (#2); a GRU sits inside the ST-GNN anyway |
| RL (MA-DDPG, PPO, DQN) | The goal now picks from a fixed knowledge base; RL needs a reward and many runs. Good later (#22, #23) |
| Video crowd counting | We have no cameras; the simulator already gives us the counts |

## Sources

Papers (by number above): 1 https://doi.org/10.14311/APP.2026.57.0052 · 2 https://doi.org/10.1177/03611981261422125 · 3 https://doi.org/10.1007/s40558-024-00291-2 · 4 https://doi.org/10.3390/s19020382 · 5 https://doi.org/10.1145/3292500.3330654 · 6 https://doi.org/10.1016/j.engappai.2021.104469 · 7 https://doi.org/10.1016/j.artint.2018.03.002 · 8 https://doi.org/10.1145/3501805 · 9 https://doi.org/10.1145/3744256.3812585 · 10 https://doi.org/10.1016/j.cie.2024.110668 · 11 https://doi.org/10.1109/LRA.2020.3043169 · 12 https://doi.org/10.1109/TITS.2025.3559353 · 13 https://doi.org/10.1016/j.eswa.2022.117475 · 14 https://doi.org/10.1016/j.rineng.2025.108210 · 15 https://doi.org/10.1007/978-3-319-33482-0_42 · 16 https://doi.org/10.20965/jdr.2024.p0248 · 17 https://doi.org/10.18564/jasss.4266 · 18 https://doi.org/10.1098/rsos.231553 · 19 https://doi.org/10.1109/COMPSAC69091.2026.00181 · 20 https://doi.org/10.1016/j.future.2026.108475 · 21 https://doi.org/10.3390/app16147342 · 22 https://doi.org/10.3390/electronics14061062 · 23 https://doi.org/10.1109/TSMC.2025.3549627 · 24 https://doi.org/10.1177/03611981231190635 · 25 https://doi.org/10.3389/phrs.2026.1609310 · 26 https://doi.org/10.1016/j.dss.2012.11.013 · 27 https://doi.org/10.3390/app16168092 · 28 https://doi.org/10.1080/17538947.2025.2468407 · 29 https://doi.org/10.1155/atr/9606161 · 30 https://doi.org/10.52202/070275-0162 · 31 https://doi.org/10.1016/j.asoc.2026.115639 · 32 https://doi.org/10.17868/strath.00093235 · 33 https://doi.org/10.1016/j.simpat.2026.103279

Abstract pages used where the APIs had none: https://knova.um.edu.my/research_publications_2021_2025/6092 (#10) · https://research.polyu.edu.hk/en/publications/generative-design-of-underground-station-pedestrian-facilities-ev/ (#31) · https://publications.ait.ac.at/en/publications/simulation-based-forecasts-of-crowd-flows-at-major-events-using-r/ (#15)
