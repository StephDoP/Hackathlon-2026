---
tags: [idea, shortlist, live-festivals, reinforcement-learning, digital-twin]
type: idea-card
date: 2026-12-05
status: shortlisted
challenge: Live & Festivals
score: 4.05
---

# C. CROWD PILOT: an RL digital twin for NIBIRU (working name)

> **CROWD PILOT predicts where NIBIRU's crowd will be in the next 30 minutes and steers it with app nudges, staffing and shuttles, cutting queues and crowd risk while lifting cashless spend.**

> **Expanded on 2026-12-06:** [[idea-C-crowd-pilot-expanded]] adds the sharper framing, the build plan, a v2 application text and a fact check. The "120k on 15 Aug" figure below is unverified; see the fact check there.

## Problem and evidence

- About 42k visitors a day on average and **120k on 15 Aug**; a 30k Arena; 134k on one Beach, Please! day; 120 shuttle buses running non-stop; heat at the station.
- Headliner disruption is real: Playboi Carti's weather delay in 2026 moved a show on a night with more than 120k people on site.
- The cost shows up as queues, density risk, lost bar revenue and a worse fan experience.

## Demo spine

1. A live heatmap of NIBIRU zones (gates, Arena, Berăria, Promenada, beach, bars, bus stops).
2. A scenario: "Headliner delayed 60 min by weather".
3. Side by side: static plan vs RL policy on wait minutes, minutes above the density limit and € spend, with replay.

## RL formulation

| Element | Choice |
|---|---|
| Environment | Mesa agent-based model on a zone graph; arrivals driven by the schedule; service queues per bar, gate and bus stop |
| State | Zone densities, queue lengths, forecast inflows for the next 30 min, time, schedule events, heat index |
| Actions (discrete, masked) | Nudge zone k (offer or route), open or close extra tills, move staff, dispatch shuttles, insert a set buffer |
| Reward | −Σ wait − λ · density risk (time above about 4 people/m²) + μ · spend − cost of actions |
| Algorithm | PPO with invalid-action masking (sb3-contrib MaskablePPO), optionally recurrent. Baselines: static plan and greedy heuristic |
| Forecaster | Chronos or TimesFM zero-shot on simulated zone counts |

Our RL background (LSTM-PPO with action masking) transfers directly. **Reuse the know-how, not existing code:** the rules require code written at the event.

## Data

Fully synthetic but calibrated to cited numbers (see [[data-sources#Calibration numbers]]). Show a sensitivity analysis so "the simulation is made up" becomes "these are the results across plausible parameter ranges".

## Upward evidence

PPO learning curve (evaluation episodes, 5 seeds, mean ± CI) vs static and greedy baselines; final metrics table; robustness across scenarios (rain, delay, heat wave).

## Scope for 24 h

| Must | Should | Could |
|---|---|---|
| 6-zone simulation; PPO beats the static plan | Delay scenario plus heatmap UI | Camera crowd counting (P2PNet); mock push notification in the app |

## Risks

| Risk | Mitigation |
|---|---|
| Realism of the simulation | Calibrate to cited figures; show sensitivity analysis |
| Off-brief (the brief stresses views and engagement) | Frame it as fan experience plus revenue, with "fans spend more time at shows" |
| Demo is a dashboard | Make the map beautiful; tell the story through the delay scenario |
| Training time on a laptop | Small zone graph; vectorised environments; train during H4 to H10 |

Links: [[idea-board]] · [[2026-12-05-deep-research]] · [[repo-catalog]]
