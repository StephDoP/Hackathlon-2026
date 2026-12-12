---
tags: [sprint, hour-log, build]
type: log
date: 2026-12-12
---

# Hour log (Sat 12 to Sun 13 Dec 2026, Bucharest time)

One entry per checkpoint or notable event, as `### H+NN (HH:MM) - who`, then 1 to 4 bullets (done, problem, decision). Newest at the bottom. This becomes the pitch's "how we built it". Plan: [[PLAN (WIP)]].

### H+00 (10:00) - All
- The organisers gave the green light; the build started.
- Split of work: a colleague fills in [[solutionCrowdSpread]] and does every map task; M1's laptop works only on the LightGBM forecaster (`ml/`).

### H+00 (10:15) - M1
- `hack26` ready: Python 3.12.16 from conda-forge (Anaconda's default channel needs a paid licence at large organisations), all pinned packages, workshop check passed (0.23 s), ML stack OK. LightGBM's pip build has no GPU support, so it trains on the CPU (20 threads).
- Flowcharts of the author's pipeline and ours: [[lightgbm-flowcharts]]. The workshop has no forecaster; the author's own one (benchmark repo) uses XGBoost.
- Step 0.5 done on local branch `Stefan` (not pushed yet); step 1.4 `ml/data.py` done early, 16 tests pass on a fake table (2 nights, 3 zones).

### H+00 (10:20) - M1
- D-010: no weather. M2 generates the data on the 2D map from one night schedule template (artists, stages, set times, crowds), randomised into 500 nights; each artist has an impact factor that sets how many people head and queue for its stage.
- Plan, contracts (`act_pop` → `act_impact`; `rain`, `temp_c`, `rain_start` removed), flowcharts and `ml/data.py` updated; branch `Stefan` pushed.

### H+00 (10:30) - M1
- D-011: M3 draws the 2D map and puts every building into one of 7 movability classes (1 stages and gates, hardest to move; 7 other, easiest). Stages and entrances stay put by default.
- Plan updated: new `buildings.csv` contract, "Building classes" section, move effort as a third layout-search objective, and no class 1 or 2 moves in cards.

### H+00 (10:50) - M1
- D-012: this laptop is the core machine (training, evaluation, interpretation). Own plan to "ready to receive the data": [[plan-core-machine]] (gates A 13:30, B1 15:15, B2 17:00), built on stand-in data first.
- Read the workshop and PedNStream code: 14 changes from the workshop to NIBIRU ([[workshop-to-nibiru]]). The core machine needs only the nights (M2) and the map contracts (M3). PedNStream allows venue nodes that are both origin and destination; the workshop's `make_network()` doesn't.
- Measured here: one 9.5 h night (3,420 steps, a 36-node test network) takes 14.7 s in PedNStream; 8 in parallel take 25 s, so 500 nights take about 25 to 40 min.

### H+01 (11:00) - M1
- D-013: PedNStream (`4a85236`) and the workshop (`5747607`) copied into `third_party/` to modify directly; installed editable from `requirements.txt`; change log in `third_party/README.md` (W1: the workshop now depends on our copy).
- Checks before any change: setup check passed; our 16 tests pass; PedNStream's own tests 62 passed, 1 error (needs `pytest-mock`).
- Found in `ltm/node.py`: origins drop arrivals that don't fit; destinations take people without limit. Both are small edits now ([[workshop-to-nibiru]] section 2b).

### H+01 (11:30) - M1
- Read the whole engine (PedNStream `ltm/`, config, generator; workshop `tools.py`): 13 findings, listed in [[plan-core-machine#What the analysis found]].
- Speed problem: a night with 12 venues that send and receive plus 2 gates (182 OD pairs) takes 262 s, against 15 s with 12 OD pairs; 500 nights would take about 8 h. Most of the time goes to Python loops over OD pairs.
- [[plan-core-machine]] now has track E (engine changes W2, W3, P1 to P5, opt-in, step by step) before track C; gates re-timed (E 14:30, A 16:15, B1 18:00, B2 20:00). Local commits `8de1bef` (code) and `e196ac2` (vault), not pushed.

### H+01 (11:40) - M1
- D-014: about 100 nights in total for training, validation and testing (70/15/15 by night, 5 seeds with their own splits), plus the demo and stress nights. At 262 s a night they take about 1.5 h on 8 workers, so the engine speed-up (E5) is optional.
- The core machine's plan drops its clock targets (the build runs overnight): steps in order with rough durations; gates E, A, B1 and B2 stay as milestones. Next: E1, the network builder for venues.
- 500-night figures updated in [[PLAN (WIP)]], [[plan-core-machine]], [[workshop-to-nibiru]] and [[lightgbm-flowcharts]]; older log and decision entries stay as they were.

### H+02 (12:00) - M1
- E1 done (change W2): the workshop's `make_network()` builds festival sites. Venues can be origins and destinations; new options `lengths=`, `short_links="error"`, `demand="zero"` and `seed=`. The defaults write byte-identical files to upstream; 13 new tests, 29 in total pass.
- Found: PedNStream rounds walking time to whole steps, so a link under 5.5 m gets 0 steps. Walking one way, people then pile up on it: 37 people on a 5 m link (upstream's floor) and 11 never arrived, against 7 on a 6 m or 11 m link. The NIBIRU builder must refuse short links, never round them up.
- Gate widths move to E4 as a run-time setting per direction (a corridor in `sim_params.yaml` has one gate width for both directions). Next: E2, queues at full entrances. Not committed.

### H+02 (12:15) - M1
- Global parameters in `params.txt` (repo root, TOML syntax): night, split, walking, route choice, engine settings; `params.py` refuses unknown, missing or mistyped names. `ml/data.py` and `make_network()` (via `params.network_kwargs()`) read them.
- E2 done (change P1, inside PedNStream): opt-in `simulation.origin_queue`. 2,000 people at a gate with a 0.5 m entrance walkway: upstream let in 453 and lost 1,547; with the queue all 2,000 arrived, and the queue (peak 1,547) emptied after 40 min.
- Found: a junction origin rounds each turn down, so upstream lost every person of a trickle (0 of 60 entered); with the queue all 60 did. PedNStream's own suite is unchanged (62 passed, 1 error); 48 of our tests pass. Next: E3, service capacity at bars, toilets and stages. Not committed.

### H+04 (14:15) - M1
- E3 done (change P2): venues serve at most so many people a minute (`sink_capacity`), and the twin can close and reopen them during the run. Toilets at 4/min with 20/min arriving: at most 4 a minute, a queue of 164 on the walkway in front, all 200 served by minute 52.
- Found and fixed an upstream bug (P6, opt-in, on in `params.txt`): a walkway's smoothing kept a lone walker on it forever, and at 1 person a step trips took twice the free-flow time (219 s against 109 s). With P6 everyone arrives and trips take 110 s.
- Still open: a junction keeps the last 2 or 3 people of a flow until someone else comes (about 0.01 people/m²). PedNStream's suite unchanged (62 passed, 1 error); 55 of our tests pass. Next: E4. Not committed.

### H+04 (14:45) - M1
- Committed E1 to E3 locally (`db42b3b` code, `422dd68` vault), not pushed. The map landed at 13:40 (untracked): it passes the engine's rules (14 leaf gates and venues, no walkway under 11 m), and its own test run hit the junction rounding (41 people held).
- E4 done (change W3): `run(seed=, on_step=, gate_widths=)`. The four checks of PLAN 1.1 pass, including roll-outs by `copy.deepcopy` (3 ms, exact repeat). Track E is complete; 64 of our tests pass.
- Message to M2 and M3: [[engine-for-the-twin]]. Push point: M1 decides. Proposed next: P7 (junction rounding), then a check of the map files, then track C. Not committed.

### H+05 (15:00) - M1
- E4 committed locally (`eb74273` code, `3792592` vault), not pushed.
- P7 done (opt-in, on in `params.txt`): a junction also sends the people that rounding each turn down held back, to turns drawn in proportion to their remainders. On the map's own test (600 people) 49 never arrived upstream; with P7 all 600 arrive by minute 16.7. Turn shares unchanged, no slowdown; 69 of our tests pass. Next: a check of the map files, then track C. Not committed.

### H+06 (16:00) - M1
- M2's handover (15:45): 500 nights from M2's own zone model, not PedNStream; they load in `ml/data.py`, but walkways never reach amber and gate or route fixes can't be tested. D-015: the training nights come from PedNStream (M2's template and choice model through `run(on_step=)`), 100 of them; M1 builds track C on the zone-model nights meanwhile.
- The final map was regenerated at 15:05 (59 points, 79 walkways, 0.375 m per pixel); it passes the engine's rules, and P7 still lets all 600 of the map's test arrive (61 stuck without it). P7, the map copies in `contracts/` and the notes pushed on `Stefan`; next-steps prompt sent to M2.

### H+06 (16:22) - M1
- M2's zone-model nights regenerated here from `popica's-branch` (102 nights in 64 s; sealed settings left unread in the scratch folder). C3 intake check passes them and accepts them into `HACK_DATA\nights\`; the quality report for M2: hotspots almost only at venues (231 of 244 episodes), walkways 2 in 100 nights, 31 to 47 episodes in every seed's test nights.
- C4 features (32, 1.6 M rows in 1.3 s), C5 baselines, C6 LightGBM per horizon (12 threads, 20 to 30 s a horizon). First check, SIMULATED zone-model nights, one seed: +30 min error 0.18 against persistence 0.50 (crowded minutes 0.64 against 2.09). 105 tests pass. Next: C7 alerts and the go/no-go.

### H+06 (16:31) - M1
- C7 code done: `ml/alerts.py` (alerts below amber only, one per stretch, threshold by bisection to 2 false alerts a night on validation nights), `ml/evaluate.py` (warning minutes, recall, new hotspots, precision, forecast errors), `scripts/train_eval.py` (run folder with config, metrics, report, models). 115 tests pass; `train_eval` ran only on fake nights.
- Decision (M1): no training until the PedNStream nights land, so milestone B1 (the go/no-go) waits for them.

### H+06 (16:45) - M1
- Full code check: our 119 tests and pyflakes clean; PedNStream's suite at its baseline (62 passed, 1 known error); workshop check 9,005 people; defaults identical to upstream; M2's branch merges with no conflict and his 57 tests pass on our code (172 together); the map contracts are consistent (59 nodes, 79 walkways, 30 zones, 96 buildings).
- Found and fixed: the alert rule re-alerted inside amber episodes and let long warnings lapse (now no alert within 10 min of amber, renewal every 30 min; checked on real tables with a fixed alarm, nothing fitted); a strict exactly-once check in the features; `check_data --overwrite` now moves the old delivery aside; one definition of "green" (`params.txt`); `scripts/__init__.py`.

### H+07 (17:34) - M1
- Map update: the Arena audience area (Z03) is now a 128.6 m x 76.9 m rectangle, 9,888 m2 (was 5,353); the east VIP bar moved outside it; nodes and walkways unchanged; the map check passes and our 119 tests pass. M2: re-run the map adapter before the next nights.
- M2's counterflow freeze reproduced here with his generator (`36dd4d4`, 90k to 100k people a night), SIMULATED: with the engine as it is, all 8 nights freeze, leaving 32,700 to 62,600 people on walkways at 03:30. Cause: at a junction each direction keeps the way free for everyone who wants to come out the other way, even people who can't move; the smoothing of the receiving flow then keeps the 0. M2's 30% reservation still leaves 13,000 to 40,000 stuck on 6 of 8 nights. Sharing each walkway end between the two directions in proportion to demand (proposed P8): 37 to 136 people still walking at 03:30, no frozen walkway, conservation exact, one-way traffic unchanged, 5% slower. A 50% reservation also clears them (37 to 206) but can pass more people through a walkway end than its width carries.
- Also found: PedNStream keeps origin demand and OD weights as whole numbers (M2's `demand += 2.6` stores 2), so his conservation check fails (20 to 71 people) once nights flow (proposed P9); his `gridlock_from_min` counts dense crowds (500+ people at 5.5/m2 or more), not frozen ones. Data generation waits for P8 and P9.

### H+09 (19:25) - M1
- Work split (D-016): the engine is fixed only on M1's machine; M2's machine does the twin and runs the 100 nights only after M1's green light (checklist in [[plan-core-machine]]).
- P8 (crowds meeting head-on share each walkway end by demand, opt-in, on in `params.txt`) and P9 (decimal departures and OD weights) built into the engine. 6 new tests, 125 pass; PedNStream's suite and the workshop check unchanged. On M2's 8 nights (`36dd4d4`, SIMULATED): 91,700 to 99,300 people through the gates, 41 to 147 left walking at 03:30 (32,700 to 62,600 frozen before), conservation within 0.001 people, M2's residual under 0.001, 60 to 77 s a night. Not pushed yet.
- A frozen-walkway measure needs care. Counting "people on it and nobody out in the last 10 min" flagged crowds that had just stepped onto an empty walkway; requiring people for the whole 10 min still flagged 3 standstills (10 to 12.3 min) of people walking against a dense crowd, whom PedNStream's speed model slows to 0.02 to 0.16 m/s until the crowd thins. Frozen now means a 30-minute standstill: none on the 8 nights.
