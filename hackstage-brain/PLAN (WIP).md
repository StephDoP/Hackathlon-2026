---
tags: [plan, sprint, 24h, digital-twin]
type: plan
date: 2026-12-07
updated: 2026-12-11
status: ready for the build (v1); owners and defaults confirmed at the 10:00 kick-off
---

# PLAN (WIP): the 24 h build

> **The one plan to follow**, from **Sat 12 Dec 10:00 to Sun 13 Dec 10:00** (Bucharest time). Find your checklist (M1, M2 or M3) and work down it. This plan merges the coworker's draft ([[24h-team-plan]], which lists what was corrected) with the phased plan. Background: [[overview]] · [[2026-12-11-algorithm-literature-review]] · [[pednstream]] (the repo we build the twin on).

## At a glance

| Clock | Hour | What happens | Check |
|---|---|---|---|
| Sat 10:00 | H0 | Kick-off, all together (60 min) | PedNStream runs on every laptop |
| 13:00 | H3 | Walking skeleton; merge | One simulated night plays on the map |
| 16:00 | H6 | Merge | 100+ nights generated; LightGBM v1 trained |
| 18:00 | H8 | **Go/no-go**; merge | Does LightGBM warn earlier than the threshold alarm? |
| 21:00 | H11 | Draft freeze, merge, dry run | Demo spine runs on the demo laptop |
| **22:00** | **H12** | **First draft demo** | Tag `v-demo-1` |
| Sun 02:00 | H16 | **Feature freeze**; merge | Only fixes from here on |
| 05:00 | H19 | Backup video recorded | Saved locally and on a USB stick |
| 08:00 | H22 | Final rehearsal | The pitch fits the time limit |
| **10:00** | **H24** | **Build ends: ready for judging** | Tag `v-final` |

Eat at about 16:00, 22:30 and 04:00. Take 90-minute naps from 02:00 onwards, one person at a time: M1 about 02:00, M2 about 03:30, M3 about 05:30.

## Who owns what

| | **M1: AI brain** | **M2: Twin** | **M3: Product and story** |
|---|---|---|---|
| Builds | LightGBM forecaster, alerts and reasons, matcher over the knowledge base, evaluation, layout search | NIBIRU network in PedNStream, crowd behaviour (line-up → movement), scenario generator, roll-outs, data card | Dashboard (map, moving dots, timeline, cards), demo replays, slides, demo script, backup video, README |
| Folder (one owner each) | `ml/` | `twin/` | `app/`, `pitch/` |
| Laptop | Windows i7, 64 GB: training and bulk night generation | Own laptop: twin work, also generates nights | Demo laptop |

Everyone writes `solutionCrowdSpread.md`, checks the others' work at each checkpoint and rehearses.

## What we build on (no code from scratch)

| Part | Base | Licence | Why |
|---|---|---|---|
| Twin | **[PedNStream](https://github.com/WaimenMak/PedNStream)**: a Python simulator of pedestrian flows on a network, from TU Delft | MIT | Walkways and junctions form a network, with queues, spillback, route choice that reacts to crowding, and gates. A SAIL Amsterdam event network is already included. Ran on our laptop on 11 Dec ([[pednstream]]) |
| Forecaster | LightGBM + MAPIE (calibrated intervals) + SHAP (reasons) | MIT · BSD-3 · MIT | D-009 |
| Layout search | Optuna | MIT | Multi-objective search |
| Map animation | deck.gl in Vite + React | MIT | Smooth animation of thousands of dots; works offline |

- Install these as dependencies and pin the versions; PedNStream is pinned to commit `d7ecbda` (full hash in [[pednstream]]).
- Wrap or subclass rather than edit their code. If PedNStream must be patched, copy it into `third_party/pednstream/` together with its LICENSE.
- Credit every component in the README table. Judges will ask what we built: the NIBIRU twin, the behaviour layer, the forecaster, the matcher, the evaluation and the dashboard are ours.
- PedNStream examples hard-code the macOS plotting backend: change that line to run them on Windows.

## How it fits together

```mermaid
flowchart LR
  TW["Twin<br/>PedNStream network of NIBIRU<br/>+ our behaviour layer"] -->|500 nights, then the live night| F["LightGBM forecaster<br/>+10, +20, +30 min · P(amber) · reasons"]
  F -->|alert| MA["Matcher<br/>rules over solutionCrowdSpread.md"]
  MA --> RO["Roll-outs in the twin<br/>with vs without each solution"]
  RO --> C["Card to the event team"]
  C -->|approved| TW
  TW --> LS["Layout search, offline<br/>variants · stand-in model · Optuna"]
```

## Demo spine (3 minutes)

1. **The map comes alive:** a NIBIRU night the AI has never seen, with moving dots and zone colours. Label: SIMULATED.
2. **The AI sees it coming:** "Central Stage reaches amber at 22:35 (82% likely), 21 min from now. Why: the Arena set ends at 22:20 and Berăria is full."
3. **The AI picks a solution** from the knowledge base, tested in the twin: "Free soft drinks at Piațeta, first 300, 5 min to set up: peak −22%, no new hotspot."
4. **The manager approves:** side by side, with and without; the hotspot never forms.
5. **Proof:** on held-out nights, earlier warning than a threshold alarm and fewer overcrowded minutes (SIMULATED, with baselines).
6. **Next:** one layout tip from the offline search; after a win, a pilot that feeds the same forecaster with NIBIRU's CCTV counts.

Numbers are examples. Protect these six moments first.

## Kick-off, 10:00 to 11:00 (everyone)

1. **10:00:** confirm owners, captain and the defaults below (5 min).
2. **10:05:** M1 creates the repo skeleton and pushes it to `main`:
   - folders `twin/ ml/ app/ pitch/ contracts/ scripts/ tests/`;
   - a pinned `requirements.txt` and `.env.example`;
   - a `.gitignore` covering the map image, nights, models and `outputs/`.
3. **10:15:** everyone installs `hack26`: PedNStream from GitHub at the pinned commit, plus lightgbm, mapie, shap, optuna, pandas and pyarrow. M3 also installs Node, Vite, React and deck.gl. M2 runs PedNStream's `examples/long_corridor.py`.
4. **10:30:** M1 and M2 write `contracts/` from the zone table and `solutionCrowdSpread.md` (see [[#Interfaces]]); M3 joins for the replay and card formats.
5. **10:50:** create the branches `twin`, `ml` and `app`. Everyone starts their checklist.

## M1: AI brain (`ml/`)

| Clock | Build | Done when |
|---|---|---|
| 11:00 to 13:00 | `ml/features.py`: turns a night table into features and labels. Features: the last 15 min of density, inflow and queue per zone; neighbours' inflow; minutes to the next set start and end; weather; time. Labels: density at +10, +20 and +30 min. `ml/baselines.py`: persistence, a threshold alarm on current density, and the average for the time of night | Both run on M2's first night |
| 13:00 to 16:00 | `ml/forecast.py`: LightGBM, one model per horizon, trained on the first 100 nights (split by night: 70% train, 15% validation, 15% test). MAPIE intervals give P(amber). `ml/alerts.py`: alert when P(amber) passes a threshold set for a fixed false-alarm rate on validation nights | LightGBM v1 and alerts on validation nights |
| 16:00 to 18:00 | `ml/evaluate.py`: minutes of warning, alert precision and recall, and an error weighted towards high densities, all against the baselines; SHAP's top 3 reasons per alert, in plain words. `ml/kb.py`: reads `contracts/kb.csv` and matches alerts to solutions by zone type and alert level, keeping only those whose set-up time fits within the warning time | **Go/no-go numbers at 18:00**; the matcher returns candidates |
| 18:00 to 21:00 | Rank candidates by M2's roll-out effects and build the cards. With M2 and M3, write `scripts/build_demo.py`: demo night → forecasts, alerts, cards and the with/without replays | Replays and cards in `app/public/replays/` |
| 21:00 to 22:00 | Integrate; dry run; fix | **Draft demo** |
| 22:00 to 02:00 | Retrain on all 500 nights. Final evaluation on test nights (5 seeds); three pitch charts labelled SIMULATED. `ml/layout.py`: M2's layout variants → LightGBM stand-in → Optuna → top 3 confirmed in the twin. Stretch: a graph-network challenger | Numbers frozen at 02:00 |
| 02:00 to 10:00 | Nap about 02:00 to 03:30; check every number on slides and cards against the evaluation output; Q&A drill | |

## M2: Twin (`twin/`)

| Clock | Build | Done when |
|---|---|---|
| 11:00 to 11:30 | Check in PedNStream how to: (a) set demand per origin per step, (b) change destination shares over time, (c) copy the network state with `copy.deepcopy`. If (b) or (c) fails, use the fallback zone model (see [[#If we fall behind]]) | Answers posted in the chat |
| 11:30 to 13:00 | `twin/network.py`: the NIBIRU network from `contracts/zones.csv` and `links.csv`. Nodes are venues, entrances and junctions; links are walkways with length and width. `twin/demand.py` v0: arrivals at the two entrances, 18:00 to 03:00, about 42k a night. `scripts/run_night.py`: one night → night table (per minute and zone) plus a replay for M3 | One night runs; M3's map plays it |
| 13:00 to 16:00 | Behaviour layer: line-up pull and venue choice (logit) → origin–destination demand that changes over time. Venues are origin and destination nodes; occupancy = arrivals − departures; density = occupancy ÷ area; queues at bars and toilets. `twin/scenarios.py`: random settings per night from the range table, with seeds; the demo night stays sealed. `scripts/make_nights.py`: 4 background workers on M1's laptop and on yours | 100 nights by 16:00; 500 by about 19:00 |
| 16:00 to 18:00 | Calibration: totals and peaks within ±10% of the public figures (42k a night, Arena 30k, open 18:00 to 03:00). `twin/solutions.py`: each knowledge-base solution as a change in the twin (pull towards a venue for a share of visitors, a gate, route guidance), with a set-up delay and a cap | Calibration table; solutions change the twin |
| 18:00 to 21:00 | `twin/rollout.py`: copy the state at minute t, run 30 min with and without each candidate, and return the effect (peak density, people-minutes above amber, new hotspots). Precompute it for the demo night | Roll-outs feed M1's ranking |
| 21:00 to 22:00 | Integrate; dry run | **Draft demo** |
| 22:00 to 02:00 | Layout variants for M1's search (move food corners or bars, add a third entrance, move a music spot); response-rate sweep from 0 to 20%; data card; privacy notes for the Q&A | Data card and sweep chart |
| 02:00 to 10:00 | Nap about 03:30 to 05:00; README section on the twin and the data; Q&A drill | |

**Speed:** PedNStream's Delft example (818 walkways, 83 simulated minutes) took 56 s on our laptop. Our network is smaller, but a night is 9 hours, so expect about 1 min per night on one core. That is why we generate 500 nights, not 2,000. If it's too slow, use 20 to 30 s steps (with walkways of at least 35 m) and fewer route options.

## M3: Product and story (`app/`, `pitch/`)

| Clock | Build | Done when |
|---|---|---|
| 11:00 to 13:00 | Vite + React + deck.gl app: the official map image as the background (a local file, never committed), zone polygons coloured by density, a time slider, play/pause and speed, a SIMULATED badge. It plays `contracts/sample_replay.json` | At 13:00, M2's real night plays on the map |
| 13:00 to 16:00 | Moving dots sampled from zone and walkway counts; zone heat; a forecast timeline per zone, with amber and red lines and a probability band | The timeline shows M1's forecasts |
| 16:00 to 18:00 | Recommendation board: cards from the card format (time, zone, probability, reasons, solution, set-up time, simulated effect) with Approve and Decline | Cards from M1's output |
| 18:00 to 21:00 | Approve switches to the "with solution" replay; before/after split view; proof tab (PNG charts); demo script v1; slide outline | Demo spine clickable end to end |
| 21:00 to 22:00 | Dry run on the demo laptop, offline; present the draft | **Draft demo** |
| 22:00 to 02:00 | Act on the draft feedback; layout tab; precompute every replay; offline mode; slides v1. If NIBIRU staff are around, ask for one night of gate scans and Festipay totals (optional) | Slides v1 |
| 02:00 to 05:00 | Record the backup video: a screen recording of the demo spine | **Video by 05:00** |
| 05:00 to 10:00 | Nap about 05:30 to 07:00; final slides; three rehearsals; README with run instructions, credits and labels | Ready at 10:00 |

## Team rules

| Rule | Why |
|---|---|
| One owner per folder (`twin/`, `ml/`, `app/`); `contracts/` changes only if all three agree | Almost no merge conflicts |
| Merge to `main` at 13:00, 16:00, 18:00, 21:00 and 02:00, and whenever you deliver something the others need; post "delivered X" in the chat | `main` always works |
| Nights and models stay out of git (in `hack-data`); small demo replays go in `app/public/replays/`; the official map image is never committed | A light repo; © NIBIRU |
| Every script runs from the repo root and takes a seed | Results can be reproduced |
| A 5-minute stand-up at every checkpoint: done, next, blocked; rate each demo moment green, amber or red | Problems surface early |
| No new dependencies after 22:00 unless one replaces something broken | Stability |

## Interfaces

All files live in `contracts/` and are written at 10:30.

| File | From → to | Contents |
|---|---|---|
| `zones.csv` | M2 → all | Zone id, name, type (venue, music spot, bar, food, toilets, entrance, junction), area (m²), capacity at 4 and 5 people/m², x, y, polygon |
| `links.csv` | M2 → M1 | Walkways: from, to, length (m), width (m) |
| Night table (Parquet, one per night) | M2 → M1 | Night id, split, minute and zone: people, density, queue, inflow, outflow; line-up and weather columns |
| `kb.csv` | Everyone → M1, M3 | From `solutionCrowdSpread.md`: id, solution, trigger, zone types, alert level, set-up minutes, cap, expected pull (a range), risks, who acts |
| Card (JSON) | M1 + M2 → M3 | Time, zone, P(amber), minutes ahead, reasons, solution, cap, set-up time, effect with vs without, side effects |
| Replay (JSON) | M2 + M1 → M3 | Per minute and zone: people, density, queue, forecast, alert; the cards; the "with solution" branch |

## Evaluation protocol

Fixed at kick-off.

| Item | Rule |
|---|---|
| Nights | 500, randomised over the range table: attendance, line-up, set times, weather, arrival profile, behaviour settings |
| Split | By night: 70% train, 15% validation, 15% test |
| Demo night | A new combination inside the ranges, with settings sealed by M2. Roll-outs sample settings from the ranges, never the true ones |
| Stress night | One night outside the ranges, reported separately |
| Baselines | Persistence; threshold alarm on current density; average for the time of night |
| Forecast metrics | Minutes of warning before amber; alert precision and recall at a fixed false-alarm rate; error weighted towards high densities |
| Solution metrics | People-minutes above amber, minutes above red and new hotspots elsewhere, with vs without; response rate from 0 to 20% |
| Honesty | 5 seeds; every chart labelled SIMULATED, with a baseline |

## If we fall behind

| Problem | Fallback |
|---|---|
| PedNStream doesn't run our network by 13:00 | A simple zone model (zones, walking delays, capacities), about 1 h of M2's time, producing the same night table |
| Nights too slow | Larger time steps, fewer route options, 300 nights; generate on all three laptops |
| LightGBM doesn't beat the alarm at 18:00 | Check labels and leakage; then roll-outs become the forecaster and LightGBM the challenger, and we say so |
| Roll-outs too slow | Precompute them for the demo night only |
| Calibration off by more than 10% | Show the gap |
| Dashboard late | Play precomputed replays; the backup video exists by 05:00 |

**Cut order:** graph-network challenger → layout search (keep one change checked by hand) → LLM-written card text → ensemble. **Never cut:** the sealed demo night, the forecaster against its baseline, one tested solution card, the SIMULATED labels.

## Tonight (Fri 11 Dec, optional, about 1 h, no code)

| Who | Task |
|---|---|
| Everyone | Read your checklist; confirm owners and the captain in the chat; bring chargers and a USB stick |
| Everyone | Fill in [[solutionCrowdSpread]]: at least 15 solutions |
| M2 | Zone and walkway table on paper from the official map (20 to 30 zones, 40 to 60 walkways), with the scale taken from OpenStreetMap distances; range table; sealed demo-night settings |
| M1 | One-page forecaster spec (features, splits, metrics, alert rule) |
| M3 | Dashboard wireframe; demo script v0 |

## After the hackathon (if we win)

A pilot feeds the same zone table with CCTV counts: counts only, no faces. Two weeks in shadow mode, then retraining on real counts. A DPIA comes first. Details are in [[2026-12-11-cctv-pilot]].

## Open decisions

These defaults apply unless someone objects at 10:00.

| ID | Question | Default |
|---|---|---|
| D-004 | Captain | Decide tonight |
| D-003 | UI stack | Vite + React + deck.gl, offline replays (M3 may change it) |
| D-007 | Simulation engine | PedNStream network model; JuPedSim close-up only as a stretch |
| D-005 | LLM for card text | Template cards; an LLM is optional |
| — | Owners | As above |
