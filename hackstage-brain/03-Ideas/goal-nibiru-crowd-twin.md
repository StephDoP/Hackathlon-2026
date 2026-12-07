---
tags: [goal, crowd-simulation, digital-twin, nibiru, live-festivals]
type: project-goal
date: 2026-12-06
status: decided (D-002); pre-event code open (D-006); engine open (D-007)
challenge: Live & Festivals
builds-on: "[[idea-C-crowd-pilot-expanded]]"
---

# Overall goal: a 2D crowd twin of NIBIRU

> **Goal (D-002, 2026-12-06):** build a 2D crowd simulation of NIBIRU on the official site map, then run many simulations with AI to (1) find crowd patterns (hotspots, bottlenecks, queues, flows) and (2) recommend rearrangements. Recommendations come before an event (layout, staffing, schedule, transport) and after it (what to change next time).

> **Direction update (2026-12-06):** the focus is **proactive hotspot prevention**. When several parties run at once and one starts to overflow its physical or logistic capacity, the AI predicts it before it forms. It then recommends subtle fixes to event managers, each tested in the twin first: sponsor offers (no alcohol), surprise sets, flash mobs, artist meet-and-greets, a live screen elsewhere. Safety escalates to firm measures near the red level. The twin is **modular** (venue map, line-up, visitor behaviour and interventions are separate layers) and **scalable** to other events. **AI core:** a spatio-temporal forecaster plus a reinforcement-learning agent trained on thousands of simulated nights (D-008). **The current summary is [[overview]] and the plan is [[PLAN (WIP)]].** The sections below describe the earlier planning-first version; the map, engine options and calibration details still apply.

"Before/after" covers two things: the planning cycle (plan before an event, review after it) and the two flows that matter most (arrivals before the shows, egress after them).
Working name: **CROWD PILOT**. This note builds on [[idea-C-crowd-pilot-expanded]], whose calibration numbers, scenarios, fact check and evidence rules still apply. One thing changes: the core is now **planning and review**, and live RL control ("during" the event) becomes a stretch goal on the same twin.

## Pre-event code (D-006, OPEN)

The team believes code can be written before the event and the simulations run there. The published rule ([[hackstage-brief#Rules (quoted)]]) says otherwise: *"You can come with the idea, the research and the plan of attack, but **the project's code must be written during the hackathon**."*

- **Risk:** the repo's commit history shows when code was written, and jurors often ask "what did you build here?". Pre-written code could cost us the prize.
- **Do today:** ask on Discord (it is already open question 4). Draft: *"Hi! Rules question: may a team write its own simulation engine before 12 Dec and build the project on top of it during the 24 h, or must all project code be written at the event? Thanks!"*
- **Until answered:** `CLAUDE.md` rule 1 applies. If the organisers say yes, update rule 1 and the README, then start coding.
- **The strict reading still works:** libraries count as allowed tools, and JuPedSim (below) supplies the simulation physics. The pre-event work that remains is map digitising (data), calibration, specs and environment setup, and most of it is legitimate.

## The map

![NIBIRU official map 2026](https://nibiru.net/harta/harta-oficiala-2026-v2.webp)
*© NIBIRU, hot-linked from nibiru.net/harta. Keep downloaded copies in `hack-data`; never commit the file.*

| Item | What we know (from the map, 2026-12-06) |
|---|---|
| Source | `https://nibiru.net/harta/harta-oficiala-2026-v2.webp`: a 3840 × 2016 px illustration (raster, no vector data, no scale bar). Ask the organisers for the vector or CAD original |
| Venues | **A** Arena (south) · **B** Central Stage (north-east) · **C** Berăria by Ursus (north-west) · **D** The Fool stand-up comedy (east) |
| Experiences | E Hype Play · F amusement park · G Muzeul Planetelor (the large western lawn) · H Ferris wheel · I Space Theatre · J Lidl zipline · K gaming café · L reptile expo · M tattoo · N braids |
| Sport and music | O basketball (BT) · P padel (Lidl) · Q roller rink · music spots R Eclipse, S Domeniile Mitroi, T The Bus, V Piațeta, 17 Pizza Mafia |
| Commerce | Food corner 1 to 48 · cafés and bars 49 to 56 · Fashion Street 1 to 27 · partner activations (Ursus, Lidl, Coca-Cola, Red Bull, …) · Lidl supermarket (east) |
| Facilities (legend) | bar, toilets, tickets, check-in, lockers, hospital point, medical caravan, top-up, help desk, cup deposit system, ATM, police (MAI), VIP areas |
| Access | **Two "Acces rapid" entrances.** North-west: right beside the **railway level crossing**, with entry tents, top-up kiosks and lockers. South-east: on Str. Henri Coandă by the beach, with ticket booths, lockers, medical point and police |
| Surroundings | West of the railway: bus station, parking and heliport (DN39). South-west: Gara Costinești. South: Costinești town. East: beach and the Black Sea. North: camping |

**First hypotheses for the simulation:**
- Every bus and car arrival funnels through **one level crossing** whose barriers close for trains.
- Top-up kiosks sit **inside the north-west entry funnel**.
- When the Arena (30k) empties, the crowd splits between two entrances with very different onward transport.
- Toilets look sparse along the Arena approach (to check).

## What we build

```mermaid
flowchart LR
  MAP["Official map<br/>digitised to GeoJSON"] --> GEO["Walkable area, obstacles,<br/>entrances, POIs, capacities"]
  CAL["Calibration data<br/>attendance, schedule, trains,<br/>weather, prices"] --> SCN["Scenario builder<br/>arrivals, line-up, agent types"]
  GEO --> SIM["2D crowd simulation<br/>JuPedSim + fast zone model"]
  SCN --> SIM
  SIM --> PAT["AI pattern finder<br/>density, queues, hotspots, causes"]
  PAT --> OPT["AI rearrangement search<br/>layouts, staffing, schedule, shuttles"]
  OPT --> SIM
  OPT --> REC["AI planning brief<br/>ranked recommendations<br/>with simulated effect"]
  REC --> UI["Map viewer<br/>playback, before/after, cards"]
```

| Mode | Input | Output |
|---|---|---|
| **Before the event** (plan) | Event day: line-up and set times, expected attendance by hour, weather, current layout | Predicted hotspots and queues over time, and ranked rearrangements, each with its simulated effect against the current layout |
| **After the event** (review) | What happened: organiser aggregates in production (gate scans, Festipay, app); a simulated "actual" night at the hackathon, such as the grounded-headliner night | A replay, where the plan broke down, counterfactuals ("with X, the queue would have been Y") and changes for next season |

## Where the AI is (the rules require it)

| AI part | Method | Library (licence still to verify with `repo-scout`) |
|---|---|---|
| **Calibration** | Fit unknown behaviour parameters (arrival curves, dwell times, venue choice, service times) so the simulation reproduces the published totals | Optuna (MIT) |
| **Pattern finder** | Density from Voronoi cells, flows across lines, people-minutes above 4 and 5 people/m², queue times; cluster hotspots in space and time and trace which flows feed them | PedPy, scikit-learn |
| **Rearrangement search** | Search over a "rearrangement menu" (below) for the best trade-off between safety, waiting and cost. Bayesian optimisation, or NSGA-II for a Pareto front; a learned surrogate screens candidates before full runs | Optuna, pymoo (Apache-2.0), LightGBM (MIT) |
| **Planning brief** | An LLM turns the metrics and before/after differences into a ranked, plain-language brief. Every number comes from the simulation and a validator checks them. The brief is labelled AI-generated | Claude or Gemini API (D-005) |
| Stretch: live control | RL policy for nudges, staff and shuttles on the same twin (see [[idea-C-crowd-pilot-expanded]]) | sb3-contrib MaskablePPO |
| Could: AI personas | An LLM writes visitor personas and itineraries from the line-up; rules then move the agents. LLM-driven agents don't scale to 40k people | LLM API |

**Rearrangement menu** (each item has candidate positions, and a cost):

| Layout | Capacity | Flow | Schedule and transport |
|---|---|---|---|
| Positions of bars and food trucks, toilet blocks, top-up kiosks, water points | Tills per bar, toilet units, gate lanes per entrance, staff | One-way loops at egress, temporary barriers, an extra exit, closing a path | Stagger end times between Arena and Central Stage; fireworks timing; shuttle departures timed between trains at the level crossing |

**KPIs**
- Safety: peak density per area, people-minutes above 4 and 5 people/m², Arena clearance time, queue at the level crossing.
- Comfort: median and p95 waits at gates, bars, toilets and top-ups, and walking time to the nearest toilet.
- Business: purchases completed and sales lost to queues.
- Cost: elements moved or added, extra staff-hours.

## Simulation engine (D-007, OPEN)

| Option | For | Against |
|---|---|---|
| **A. JuPedSim** (Jülich research software, LGPL per our catalogue; 1.4.2 on PyPI with **Windows wheels for Python 3.10 to 3.14**) | Realistic 2D agents on polygons; waypoints, **queues and waiting areas built in**; trajectories to SQLite; little engine code to write, so it fits the strict rule | Too slow for a whole night with 40k+ agents, so simulate the critical windows (entry rush, egress, rain) at full density |
| **B. Our own grid model** (floor-field cellular automaton, numpy or PyTorch on the 8 GB GPU) | Whole nights with 100k+ agents in about a minute per run, fast enough for optimisation | We write and validate the physics ourselves: the most code, all of it at the event under the strict rule |
| **C. Zone model** (count-based, from [[idea-C-crowd-pilot-expanded]]) | Thousands of runs per minute; ideal for screening rearrangements | Coarse and not visually 2D |

**Recommendation:** use A for the 2D simulation and the showcase runs, and C to screen candidates quickly. Only the best layouts get confirmed in A (multi-fidelity, a standard approach in simulation-based optimisation). If D-006 allows code before the event, consider B, which gives whole-night 2D patterns at scale. First measure how JuPedSim performs on this laptop with its own examples at 5k and 20k agents (a prep task).

## Demo spine (3 minutes)

1. **Their map comes alive.** The official NIBIRU map runs a Beach, Please!-scale night at 60× speed, with dots on the paths and a heatmap overlay. Label: SIMULATED, calibrated twin.
2. **AI finds the hotspots.** The top 3, each with its time and cause (e.g. the level crossing during the 20:30 entry rush; Arena egress towards the north-west at 02:00; top-up queues in the entry funnel).
3. **AI rearranges.** The recommended layout and schedule, shown before and after as side-by-side heatmaps. Also shown: a KPI table with confidence intervals across seeds, the Pareto chart (waiting against density against cost) and the optimiser's curve against random search (the "trending up" chart).
4. **After the event.** A replay of the grounded-headliner night with counterfactuals.
5. **The planning brief.** One page an ops manager could act on Monday, labelled AI-generated.

Honesty: the baseline is today's official layout, plus random search on the same evaluation budget. Every chart says SIMULATED. The map is illustrated and not to scale, so we state the scale uncertainty.

## Prior art (be precise on stage)

| Prior art | What it does | Our difference |
|---|---|---|
| Pedestrian simulators: LEGION, MassMotion, Pathfinder, Vadere, JuPedSim; uCrowds with Esri for events | Expert tools; consultants set up scenarios by hand | Automated: from map to simulation to a search over hundreds of rearrangements to a plain-language brief, tailored to NIBIRU's map, line-up and data |
| Research: SCENARIO (Malta, genetic algorithm plus crowd simulation for event layouts); Macao Food Festival booth placement (simulated annealing); exit placement optimisation | Shows that layout optimisation via simulation works | Multi-objective, schedule-aware, with a before/after loop on organiser data and an LLM brief |

Novelty is modest (simulation for event planning is established practice). The hook is "AI tests hundreds of layouts of **your** resort overnight and tells you what to move". Keep live RL as the "during" roadmap for the novelty question.

## Work before H0 (allowed under the strict reading)

- [ ] **D-006:** ask on Discord today, and also ask for the vector or CAD map, path widths, gate lanes, toilet units and bar tills
- [ ] **Digitise the map** by hand (QGIS or Inkscape): walkable areas, obstacles, entrances, POIs with type and capacity, path widths. Set the scale from satellite imagery (check 2 or 3 distances). Export GeoJSON to `hack-data/map/`. This is data, not code
- [ ] Calibration table: attendance by hour, dwell times, service times, **CFR train times at Costinești** (barrier closures), weather (Open-Meteo); extend [[data-sources]]
- [ ] Environment: install `jupedsim`, `pedpy`, `shapely`, `optuna`, `pymoo` and `lightgbm` in `hack26`; time JuPedSim's own examples at 5k and 20k agents
- [ ] Licence checks with `repo-scout` (JuPedSim LGPL, PedPy, pymoo, Optuna)
- [ ] Specs as prose: agent types and behaviour, KPI definitions, scenarios, rearrangement menu with candidate slots
- [ ] UI wireframe (map playback, before/after slider, recommendation cards); demo script; pitch skeleton
- [ ] Submit the application (the final text below) by **Mon 7 Dec, 21:59 UK**

## Team split

| Who | Owns |
|---|---|
| M1 (RL, maths, aerospace) | Simulation core (JuPedSim scenarios, zone model), calibration, rearrangement search, evaluation and charts, stretch RL |
| M2 (AI MSc, security) | Map digitising and the POI/capacity table, scenario data, pattern finder, LLM planning brief with its number validator, data handling and AI labels |
| M3 (IT, vibecoding) | Map viewer (trajectory and heatmap playback, before/after, recommendation cards), demo machine, backup video |

Proposed code layout once code is allowed: `sim/` (geometry, scenarios, simulators), `ai/` (calibration, patterns, search, brief), `app/` (viewer), `scripts/`, `tests/`.

## Application text (final)

Challenge: *Live & Festivals* · 588 characters (the team's limit is 600; plain ASCII, so any counter agrees) · NIBIRU-only, 2026-12-06. It combines a scene opener with the three-step explanation.

> It's midnight at NIBIRU. Four parties are running, and one is filling up faster than it can handle. CROWD PILOT, our AI digital twin of the resort, sees it coming. It works in three steps. First, a forecasting model predicts the hotspot before it forms. Second, a reinforcement-learning agent, trained on thousands of simulated nights, tests fixes in the twin: free soft drinks at a partner stand, a surprise set or an artist meet-and-greet in a quieter area. Third, it recommends the best fix to the event team, who make the call. The result: people stay spread out, safe and having fun.

Previous NIBIRU-only version (590 characters, denser; mentions the official map, calibration and modular layers): "CROWD PILOT is an AI digital twin of NIBIRU, built on the official resort map and calibrated to its own numbers. Modular layers (venues, line-up, visitor behaviour, interventions) scale from one party to the whole resort. …"

General version (586 characters, for the pitch's "what's next" slide): "CROWD PILOT is an AI digital twin for live events. Modular layers (venue map, line-up, visitor behaviour, interventions) scale it from one stage to a whole resort and to any festival, stadium or city event. … First deployment: NIBIRU and Beach, Please!, calibrated to their numbers."

Earlier planning-focused version (591 characters): "CROWD PILOT is an AI digital twin of NIBIRU and Beach, Please!: a 2D crowd simulation on the resort's official map. …ranks the best changes before each event… replays the night to learn what to change."

Longer version (v3, 827 characters, for the pitch or README). It uses only figures from the [[idea-C-crowd-pilot-expanded#Fact check (2026-12-06)]]:

> CROWD PILOT is a digital twin of NIBIRU: a 2D crowd simulation on the resort's official map, where AI tests hundreds of layouts and schedules before an event and replays it afterwards to learn what to change. Simulated visitors arrive by bus, train and on foot, pass the gates and move between the Arena, Central Stage, Berăria, food corners, bars and toilets, following the real line-up. Calibrated on the festivals' own numbers (42,000 visitors a day, 120,000+ on a Beach, Please! night, a 30,000 Arena), the AI finds the hotspots (entry rushes, Arena egress, queues) and recommends concrete changes: where to place bars, toilets and top-up points, how many gate lanes to open, how to stagger set times and time the shuttles. Each recommendation shows its simulated effect on waiting and crowd density against today's layout.

## Sources

- Official map: https://nibiru.net/harta (image `harta-oficiala-2026-v2.webp`, fetched 2026-12-06)
- JuPedSim on PyPI (version and wheels checked 2026-12-06): https://pypi.org/project/jupedsim/
- Layout optimisation prior art: https://www.um.edu.mt/library/oar/handle/123456789/25030 · https://arxiv.org/pdf/2201.06291v2 · https://link.springer.com/content/pdf/10.1007/s10287-023-00482-y.pdf · https://bura.brunel.ac.uk/bitstream/2438/7581/1/FulltextThesis.pdf
- Event twin with uCrowds: https://www.esri.com/arcgis-blog/products/arcgis/public-safety/from-2d-plans-to-3d-intelligence-how-a-digital-twin-can-transform-safety-at-a-special-event
- Everything else (attendance, density limits, push benchmarks, prior art): see [[idea-C-crowd-pilot-expanded#Sources]]
