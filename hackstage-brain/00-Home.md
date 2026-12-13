---
tags: [home, dashboard]
type: dashboard
date: 2026-12-05
updated: 2026-12-12
---

# Hackstage 2026: team brain

> Global Records Group's 24 h AI hackathon · HALO Events, Bucharest · **12 to 13 Dec 2026** · team of 3 · focus: **NIBIRU** and **Beach, Please!** ([[organizer-ecosystem]])

## Deadlines

| Bucharest (EET) | UK (GMT) | What | Done |
|---|---|---|---|
| **Mon 7 Dec, 23:59** | **Mon 7 Dec, 21:59** | **Application closes**: team, ONE challenge, idea (at least 100 characters), captain details, up to 3 "something you built" links | [ ] |
| Tue 8 Dec, 23:59 | Tue 8 Dec, 21:59 | Team places final; captain confirms the invitation | [ ] |
| **Sat 12 Dec, 10:00** | Sat 12 Dec, 08:00 | **24 h build starts**, in person ([[PLAN (WIP)]]) | [ ] |
| **Sat 12 Dec, 22:00** | Sat 12 Dec, 20:00 | **First draft demo** | [ ] |
| **Sun 13 Dec, 10:00** | Sun 13 Dec, 08:00 | **Build ends**; finalists demo live; winners announced | [ ] |

## Now / Next / Blocked

- **Now (Sun 13 Dec, 01:15):** **twin playground ready** ([[playground]]): the SIMULATED nights play one after another on the 2D map. It shows walkers, stage crowds, gate queues, hotspots and the AI's alerts with their outcomes; the map clears between nights. Each replay is checked minute by minute against the night table the forecaster used. Run from the repo root (commands with the `cd` in [[playground]]): `python -m scripts.serve_playground`, then http://127.0.0.1:8765/?tested=1. Nights 1 to 5, 7 and 30 are exported (the user stopped the full export at 01:30); `python -m scripts.export_replays --workers 4` adds the rest whenever wanted. `app/playground/` is M3's folder: tell M3. Nothing is committed yet.
- **Earlier (Sat 12 Dec, 23:56):** **milestone B1 passed: GO in 5 of 5 seeds** (SIMULATED). At 2 false alerts a night, LightGBM warns 7.4 min per hotspot against 1.8 for a threshold alarm, and warns 10+ min ahead on 30% of hotspots against 4%. Its lead holds at every budget from 0.5 to 10 false alerts a night. Gates are caught 16 of 16 (24 min ahead), walkways 48%, WCs 0 of 11. Run `hack-data\runs\20261212-234738_seeds`; write-up [[EXP-01-hotspot-forecaster-v1]]. A tuner bug that made the alarm look nearly silent was found and fixed first (208 tests pass). Nothing is committed yet.
- **Earlier (Sat 12 Dec, 23:10):** the 100 + 2 PedNStream nights were made on M1's laptop with `walk_density` and `wait_min`, passed `check_data` and sit in `hack-data\nights\`. The hotspot rule (D-019: no stage hotspots; walkways, gates, WCs, food and fun judged on one hotspot level) is in `ml/`. The training preflight passes on the real nights, and 207 tests pass. **Green light for training** (T03): the user runs `train_eval`, about 1 to 2 min for `--quick` and 3 to 9 min for 5 seeds. Nothing is committed yet.
- **Earlier (Sat 12 Dec, 16:00, build running):** M1's laptop is the core machine (training, evaluation, interpretation; D-012) and follows [[plan-core-machine]] step by step, without clock targets (the build runs overnight). Track E is complete: the engine handles venues, queues at full entrances, service rates at bars, toilets and stages, a per-step hook for the behaviour layer, a seed per night, roll-outs by copying, and entrance widths in one direction; since 15:00 junctions no longer hold back the last people of a flow (P7: on the final map all 600 people of the map's test arrive, where 61 never did); how the twin uses it: [[engine-for-the-twin]]. The final map is `05-Tech/nibiru-map/` (copies in `contracts/`), pushed at 16:00 with the engine. **D-015:** the training nights come from PedNStream; M2 has 500 zone-model nights and moves them onto PedNStream, while M1 starts track C on the zone-model nights. Global parameters live in `params.txt` in the repo root: change values there, not in the code. **D-014: about 100 nights** in total for training, validation and testing; at 262 s a night (182 OD pairs) they take about 1.5 h on 8 workers, so the engine speed-up is optional. The handover is in [[workshop-to-nibiru]]. Done: `hack26`, skeleton, `ml/data.py` with tests, on branch `Stefan`. D-013: PedNStream and its workshop are copied into `third_party/` and modified directly (change log in `third_party/README.md`). A colleague does [[solutionCrowdSpread]] and the map. D-010: no weather; M2 generates the nights from one night schedule template with an impact factor per artist. D-011: M3's 2D map puts every building into one of 7 movability classes; stages and gates stay put. Progress: [[hour-log]].
- **Before the build (Fri 11 Dec, night):** [[PLAN (WIP)]] is ready to follow. It has seven phases (0 Setup to 6 Rehearse and present), each with step-by-step checklists per person; install commands tested on 11 Dec (Python 3.12.8, Node 26.4); and the contracts, twin design and forecaster design. Before 10:00: add M2 and M3 to the repo; create the conda env `hack26` (step 0.3; it doesn't exist yet); fill in [[solutionCrowdSpread]]; M2 drafts the zone and walkway table. AI core: LightGBM (D-009). Twin base: PedNStream at `4a85236` with a queue walkway at each entrance ([[pednstream]], D-007; M1 confirmed); a second search found no better base ([[2026-12-11-lightgbm-crowd-repos]]).
- **Next (01:15):** the user exports all 100 replays and opens the playground; M3 sees `app/playground/` (it can reuse the replay files). Then M1: C8 (P(amber) and the 80% band, because the forecaster under-forecasts peaks and the map should show calibrated values), C9 (SHAP reasons per alert) and C10 (pitch charts, SIMULATED with baselines) in [[plan-core-machine]]; commit and push on the user's word. M2: `twin/night.py` on PedNStream (done, `36dd4d4`, 90k to 100k people a night) and 100 new nights ([[engine-for-the-twin]], D-015). Fixed by the organisers: **22:00 first draft demo**; Sun 10:00 build ends.
- **Blocked (01:15):** nothing. Commit and push wait for the user's word.
- **Was blocked (19:25):** the 100 nights wait for M1's green light (D-016; checklist in [[plan-core-machine#Green light for the 100 nights (D-016)]]). Engine side done on M1's machine: P8 (crowds meeting head-on share each walkway end by demand) and P9 (decimal departures and OD weights); on M2's 8 test nights (SIMULATED) 41 to 147 people left walking at 03:30 instead of 32,700 to 62,600, no frozen walkway, M2's residual under 0.001. Not pushed yet (M1 decides). M2's side: merge `Stefan`, map adapter for the new Arena (9,888 m2), the frozen-walkway measure, 8 test nights, push; then M1 merges in a scratch folder, checks and gives the green light.

## Goal (D-002, refocused in D-008; AI core in D-009)

**CROWD PILOT** (Live & Festivals): an AI digital twin of NIBIRU that predicts crowd hotspots before they form and recommends subtle, tested fixes (partner-stand offers, surprise sets, artist meet-and-greets) to the event team.
**Start here: [[PLAN (WIP)]] (the 24 h plan with each person's checklist) and [[overview]] (goal, approach, outcome, deliverables).**
Background: [[goal-nibiru-crowd-twin]] (map, engine options) and [[idea-C-crowd-pilot-expanded]] (calibration, RL design, fact check). Not chosen: [[idea-A-encore|ENCORE]] and [[idea-B-afterglow|AFTERGLOW]].

## Map

| Area | Notes |
|---|---|
| Brief | [[hackstage-brief]] · [[jury]] · [[organizer-ecosystem]] |
| Research | [[2026-12-05-deep-research]] · [[2026-12-11-algorithm-literature-review]] · [[2026-12-11-lightgbm-crowd-repos]] · [[2026-12-11-cctv-pilot]] |
| Goal | [[PLAN (WIP)]] · [[overview]] · [[solutionCrowdSpread]] · [[goal-nibiru-crowd-twin]] |
| Ideas | [[idea-board]] · [[idea-A-encore]] · [[idea-B-afterglow]] · [[idea-C-crowd-pilot]] · [[idea-C-crowd-pilot-expanded]] |
| Tech | [[repo-catalog]] · [[pednstream]] · [[lightgbm-flowcharts]] · [[workshop-to-nibiru]] · [[data-sources]] · [[playground]] |
| Decisions | [[decision-log]] |
| Pitch | [[qa-bank]] |
| Team | [[team]] |
| Sprint | [[PLAN (WIP)]] · [[plan-core-machine]] (M1's laptop) · [[hour-log]] · [[24h-team-plan]] (merged; corrections) · [[24h-runbook]] · [[board]] · [[prep-week-plan]] |
| Daily | [[2026-12-05]] |

## Rules we must not break

1. Idea, research and plan may be prepared; **project code is written only during the 24 h**.
2. AI use is **required**; AI tools, open-source libraries and frameworks are allowed.
3. The project stays ours; the organisers get 12 months' priority on collaboration talks.
4. Everything must be ready for judging when the 24 h end.
5. Label synthetic data and simulated results; label AI-generated media (EU AI Act Art. 50).
