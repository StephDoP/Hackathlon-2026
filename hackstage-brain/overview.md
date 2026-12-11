---
tags: [overview, goal, digital-twin, nibiru, live-festivals]
type: overview
date: 2026-12-07
status: current (D-002, refocused in D-008)
---

# CROWD PILOT: overview

> An AI digital twin of NIBIRU that spots crowd hotspots before they form and recommends subtle, tested fixes to the event team. Challenge: **Live & Festivals**.
> How we build it: [[PLAN (WIP)]]. Background: [[goal-nibiru-crowd-twin]] (map, engine options) · [[idea-C-crowd-pilot-expanded]] (calibration, RL design, fact check).
> **Update 2026-12-11 (D-009):** the AI core is now a LightGBM forecaster. Solutions are picked from the knowledge base `solutionCrowdSpread.md` and tested by roll-outs in the twin; RL is a stretch goal. [[PLAN (WIP)]] is current; the AI table below predates this change.

## Goal

Keep NIBIRU's parties full but never overcrowded. A party overflows when it runs out of **space** (area × safe density) or **logistics** (bars, toilets, exits). When several parties run at once and one starts to overflow, CROWD PILOT should:

1. **Predict** the hotspot 10 to 30 minutes before it forms.
2. **Test** subtle fixes in a digital twin of the resort and pick the best one.
3. **Recommend** it to the event team, who approve or decline it.
4. **Learn** from thousands of simulated nights which fixes work where and when, so hotspots become less likely in the first place.

## Approach

**The digital twin** is a simulation of NIBIRU on its official map, built from swappable layers. A new event or venue needs new layer files, not new code.

| Layer | Contents |
|---|---|
| Map | Zones traced from the official map (venues, music spots, bars, food, toilets, entrances, paths) with area and capacity |
| Line-up | Who plays where and when, and how strongly each artist pulls |
| Behaviour | Arrivals by hour, venue choice, herding (crowds attract crowds), dwell and walking times, queues |
| Playbook | Fixes pre-agreed with sponsors and artists, each with pull strength, set-up time, cap and cost |

The core is a fast zone-level model: a whole night runs in well under a second, so thousands of nights are available for training. It is shown as moving dots and a heatmap on the official map. A detailed 2D close-up of a single hotspot (JuPedSim) is a stretch goal (D-007).

**The AI**

| Part | Method | Compared with |
|---|---|---|
| Hotspot forecaster | Gradient-boosted trees (LightGBM) per zone: density 10, 20 and 30 min ahead, and the chance of crossing amber | A threshold alarm on current density |
| Intervention agent | Reinforcement learning (MaskablePPO) picks which fix, where and how big, after testing options in the twin | No action · a tuned rule playbook · random fixes on the same budget |
| Recommendation card | An LLM writes the card in plain English or Romanian; a validator checks every number against the simulation | A fixed text template |

```mermaid
flowchart LR
  LAY["Layers<br/>map · line-up · behaviour · playbook"] --> TWIN["Digital twin<br/>zone simulation of NIBIRU"]
  TWIN --> F["1 Predict<br/>hotspot 10-30 min ahead"]
  F --> T["2 Test<br/>RL agent tries fixes in the twin"]
  T --> R["3 Recommend<br/>card to the event team"]
  R -->|approved| TWIN
  TWIN --> L["4 Learn<br/>patterns over thousands of nights"]
```

**Playbook examples:** free soft drinks for 10 minutes at a partner stand (capped, e.g. the first 300) · a pop-up DJ or surprise set in a quieter area · a flash mob or street performers · an artist meet-and-greet · a live screen of the packed set elsewhere · an info push ("no queue at Bar 4").

**Safety and trust**
- Subtle fixes at **amber** (4 people/m²); firm measures near **red** (5 people/m²): hold entry, open exits, add stewards, delay the next act.
- People decide: every recommendation needs approval.
- No free alcohol, only real offers, messages labelled AI-assisted.
- Counts per zone only; no tracking of individuals.
- Every chart says SIMULATED and shows a baseline.

## Outcome

What success looks like at the demo. All results are simulated, measured on held-out nights the AI never trained on, over several seeds:

- **Earlier warning:** the forecaster warns more minutes ahead than a threshold alarm, at the same false-alarm rate.
- **Fewer overcrowded minutes:** the agent cuts people-minutes above amber (people × minutes spent above 4 people/m²) compared with no action and with the rule playbook, with zero minutes above red.
- **It learns:** the share of hotspots prevented rises over training (the upward curve).
- **Honest range:** results across visitor response rates from 0 to 20%, because nobody knows exactly how many people follow an offer.
- **Path to a pilot:** at NIBIRU 2027, feed the twin with real gate scans and app counts, and A/B test the playbook.

## Deliverables

| # | Deliverable | Priority |
|---|---|---|
| 1 | Digitised NIBIRU map: zone table and polygons, with scale | Must |
| 2 | The twin: layered simulation, scenario generator (including the four-parties clash), calibration report against public figures | Must |
| 3 | Synthetic dataset of simulated nights, with a data card | Must |
| 4 | Hotspot forecaster, with its evaluation | Must |
| 5 | Intervention agent (RL), with baselines and evaluation | Must |
| 6 | Ops dashboard: map with heatmap, forecast timeline, recommendation cards with approve or decline, before/after view | Must |
| 7 | Pitch deck, 3-minute demo script, backup video, jury Q&A | Must |
| 8 | README with run instructions and third-party credits | Must |
| 9 | LLM-written recommendation cards with the number validator | Should |
| 10 | Pre-event insights: where and when hotspots recur, with layout and schedule tips | Should |
| 11 | 2D close-up of a hotspot (JuPedSim) | Could |

## Open decisions

D-003 UI stack · D-004 captain · D-005 LLM provider and budget · D-006 code before the event · D-007 simulation engine. Details in [[decision-log]].
