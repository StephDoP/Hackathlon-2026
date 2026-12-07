---
tags: [plan, wip, sprint, digital-twin]
type: plan
date: 2026-12-07
status: WIP (work in progress; stream owners not assigned yet)
---

# PLAN (WIP)

> How we build CROWD PILOT ([[overview]]) from now to the demo. The work is split into three streams, **A, B and C**; we assign owners together. Stand-ups, scope cuts and the feature freeze follow [[24h-runbook]].

## Target: the demo spine (3 minutes)

Everything below serves these five moments. If time runs short, protect them first. Numbers are examples.

1. **Their map comes alive.** A simulated NIBIRU night on the official map: four parties running, with dots and a heatmap. Label: SIMULATED.
2. **The AI sees it coming.** Central Stage is forecast to hit amber at 22:35 (82% likely), more than 20 minutes ahead.
3. **The AI picks a fix**, already tested in the twin: "Free soft drinks at Piațeta, first 300, pushed to app users within 150 m: peak −22%, no new hotspot, 5 min to set up."
4. **The manager approves.** Side by side, with and without the fix: the hotspot never forms.
5. **Proof.** The learning curve and held-out results against the baselines, labelled SIMULATED.

## Steps to build the digital twin

| # | Step | Output | Stream |
|---|---|---|---|
| 1 | Digitise the official map into zones | Zone table and polygons (in `hack-data`) | A |
| 2 | Write the layer files: line-up, behaviour, playbook | Config files; every value sourced or marked as an assumption | A, B |
| 3 | Build the zone simulation: arrivals, venue choice, herding, queues, walking | The twin runs one night | A |
| 4 | Calibrate to public figures (42k visitors a day, Arena 30k, open 18:00 to 03:00) within ±10% | Calibration table | A |
| 5 | Scenario generator: normal, big night, Beach, Please! night, rain, **four-parties clash** | Thousands of simulated nights, with a data card | A |
| 6 | Put the fixes into the twin: each one shifts venue choice for a share of people, with a cap and a set-up delay | Playbook that works in simulation | A, B |
| 7 | Train the hotspot forecaster on simulated nights | Forecaster and lead-time evaluation | B |
| 8 | Wrap the twin as an RL environment; train the agent; build the baselines | Agent, baselines, learning curve | B |
| 9 | Evaluate on held-out nights: seeds, confidence intervals, response-rate sweep (0 to 20%) | Pitch charts | B |
| 10 | Dashboard: map playback, heatmap, forecast timeline, cards with approve, before/after, proof tab | Demo app | C |
| 11 | Recommendation cards: written by an LLM, numbers validated, labelled AI-assisted | Cards in the dashboard | C |
| 12 | Pitch, demo script, backup video, README and credits | Ready for judging | C (everyone rehearses) |

## Work streams (owners TBD)

| Stream | Owns | Skills it needs |
|---|---|---|
| **A. Twin** (simulation and data) | Steps 1 to 6: map, layers, simulation, calibration, scenarios, fixes in the twin | Modelling, numpy, careful data work |
| **B. AI brain** (forecast, RL, evaluation) | Steps 7 to 9, and steps 2 and 6 with A: forecaster, agent, baselines, evaluation and charts | ML, RL, statistics |
| **C. Product and story** (UI, cards, trust, pitch) | Steps 10 to 12: dashboard, LLM cards, labels and privacy, demo and pitch | Front end, integration, storytelling |

## Interfaces

Agree these before H0, so the three streams can work in parallel from the first hour.

| Interface | From → to | Contents |
|---|---|---|
| Zone table | A → B, C | Zone id, name, type, area (m²), space capacity, service capacity (tills, toilets), neighbours, walking minutes, polygon |
| Twin step | A → B | Gymnasium-style environment. State per zone: people, density, queue, inflow; plus time and line-up features. Action: (fix, zone, size). 1-minute steps, one decision every 5 minutes |
| Replay file | A, B → C | Per minute and zone: people, density, queue; events; recommendations made and their effect |
| Card | B → C | Time, zone, forecast and probability, fix, cap, target group, simulated effect, side effects, set-up time |

## Timeline

### Prep: now to Fri 11 Dec

No project code before H0 while D-006 is open; prep is data, specs, set-up and story. If the organisers allow code earlier, steps 3 and 7 move into prep.

| Who | Tasks |
|---|---|
| Everyone | Submit the application today (Mon 7 Dec, 21:59 UK) · ask D-006 on Discord · pick stream owners and the captain · agree the interfaces |
| A | Digitise the map (QGIS or Inkscape) and set the scale from satellite imagery · calibration table: attendance by hour, line-up times, trains, weather · twin spec in prose |
| B | Forecaster and RL specs: features, horizons, actions, masks, reward, safety shield · playbook table with assumed ranges · evaluation protocol fixed in advance · `hack26` environment, with libraries timed on their own examples |
| C | UI wireframe and stack (D-003) · card template and labels · pitch skeleton and demo script · licence checks (`repo-scout`) · LLM provider and spending caps (D-005) |

### Build: 24 h

| Window | A. Twin | B. AI brain | C. Product | Checkpoint |
|---|---|---|---|---|
| H0 to H3 | Zone simulation runs one night without fixes and writes a replay file | Threshold-alarm baseline; data pipeline from simulation runs | Map with zones plays a dummy replay | **H3:** one simulated night plays on the map |
| H3 to H8 | Calibration within ±10%; scenarios including the four-parties clash; fixes in the twin | Forecaster v1; RL environment; agent v1; rule-playbook baseline | Heatmap, forecast timeline, cards, approve flow | **H8:** does the forecaster beat the alarm, and the agent the rule playbook? Keep or cut |
| H8 to H12 | Held-out nights; (could) JuPedSim close-up | 5 seeds in the background; evaluation; charts | LLM cards and validator; labels; before/after view | **H12:** demo spine runs end to end |
| H12 to H16 | Response-rate and sensitivity sweeps | Final charts and held-out table | Polish; precompute every replay; offline mode | **H16:** feature freeze |
| H16 to H24 | Everyone: backup video by H19, slides, rehearsals, README and credits | | | Ready for judging |

## Fallbacks

- **The agent doesn't beat the rule playbook by H8:** rank fixes by simulating each one in the twin (still "tested in the twin"), present RL as the next step and say so honestly.
- **Calibration is off by more than 10%:** show the gap and the sensitivity ranges; don't hide it.
- **The LLM API fails:** use template cards.
- **The UI is late:** play a replay with precomputed cards; the backup video exists by H19.

## Open decisions

| ID | Question | Needed by |
|---|---|---|
| D-004 | Captain | Mon 7 Dec |
| D-006 | May we write code before the event? | As soon as possible |
| D-005 | LLM provider and budget | Thu 10 Dec |
| D-003 | UI stack | Fri 11 Dec |
| D-007 | Simulation engine (leaning: zone model for training, JuPedSim close-up as a stretch) | Fri 11 Dec |
| (new) | Owners of streams A, B and C | Wed 9 Dec |
