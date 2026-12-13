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

### H+09 (19:47) - M1
- Green-light check of M2's `d81ef3a` (merged with `Stefan` `32bf605`), in a scratch folder: merge clean (engine and `params.txt` identical; only an attribution `NOTICE.md` added in the workshop); 190 tests pass; Arena zone 9,888 m2; M2's generator made nights 1 to 8 plus demo and stress here in 261 s on 4 workers; `check_data` FORMAT PASS (171,000 rows). SIMULATED, realistic attendance (D-018): 36,400 to 44,900 people through the gates, no frozen walkway and no standstill over 3 min, conservation within 0.0002 people, 17 to 46 people on walkways at 03:30 (stress night 1,222, moving).
- Not green yet, for the data's content: zone-minutes at amber 0.3 to 1.0%, and the 16 walkway zones and the toilets never reach amber. 27 of 33 episodes are stage audiences (Central Stage 15), which D-017 says are expected, not the target. Single walkways do reach amber on every night (1 to 5 walkways, 5 to 43 min a night, up to 5.2/m2), but a zone's density spreads them over its whole area. Needed first: a `walk_density` column from M2 (`check_data` and the features accept an extra column), and M1's decision on attendance (D-018: 34k to 50k for training; the organisers' figures: 42k a day on average, peaks about 50k, 120k on 15 Aug).

### H+10 (19:59) - M1
- M1 confirms D-017 with one change: stage areas are never hotspots (people stand shoulder to shoulder there by design). Hotspots are everywhere else: walkways, entrances, WCs, food courts and so on. The realistic lineup is in M2's `csv_view`, which isn't on GitHub yet.
- Checked on M2's 8 test nights (SIMULATED): the stages empty between sets (Arena about 9,800 during a set and about 1,400 in the gap, half gone 10 min after the set ends). All 19 single-walkway amber episodes on nights 1, 3, 5 and 7 start within 30 min of a set ending or starting; they recur on Berăria approach 4-15, Planet walk 12-45 and Bar promenade 40-42. Outside the stages, only Entrance NW (up to 6/m2), Market food court (4.0) and Hype Play (4.1) reach amber by zone density. WCs peak at 2.1/m2: their queues (up to 741 people, a 12-min wait) stand on the access walkway, where people give up at 2.5/m2.

### H+10 (20:26) - M1
- Preliminary demo for the organisers: `pitch/CROWD_PILOT_Preliminary_Demo.pdf` (2 A4 pages, 439 words), editable source `pitch/CROWD_PILOT_Preliminary_Demo.html`, figures from `pitch/make_demo_assets.py`. The map shows SIMULATED walkway crowding on test night 5 at 22:52: the Bar promenade reaches 5.0/m2 (1,540 people, both directions) two minutes after the Arena's support act ends. There are no forecast scores in it: the only one so far (zone-model nights, one seed) is marked not for the pitch. Not committed.

### H+10 (20:47) - M1
- Data generation moves to this laptop (user). Local `Stefan` fast-forwarded to M2's `2d8c4af` (not pushed). M2's 100 PedNStream nights (`crowdpilot_nights_100.zip`, no `sealed/`) moved from Downloads to `hack-data\inbox\`; `check_data` FORMAT PASS (102 nights, 1,744,200 rows); accepted into `hack-data\nights\`, and the zone-model nights moved to `nights_replaced_20261212-204651\`. M2's quality: no frozen walkway, residual under 0.0003, standstills of 9 min at most, attendance 35,000 to 49,300.
- On this laptop: 190 tests pass, and runs are deterministic (the same night twice gives identical tables). M2's night settings are reproduced exactly (lineup, arrivals, 12 hidden settings). The crowd outcomes match in statistics, not to the person (night 1: 61 against 60 amber zone-minutes): rounding differs between the two CPUs and the random draws amplify it. Roll-outs therefore need nights made on this laptop.
- Speed: Windows runs background Python on the efficiency cores. The first 90 minutes of night 1 take 32.5 s there against 11.6 s on the performance cores, so runs must be pinned to the performance cores (affinity mask FFF).
- Under M1's hotspot rule (no stage areas), the 100 nights hold only 39 amber episodes (Entrance NW 15, Market food court 20, Hype Play 4; 7 in the test nights) and none on walkways or WCs. Not green for that goal until `walk_density` and `wait_min` exist (M2's T16).

### H+11 (21:06) - M1
- `walk_density` and `wait_min` added to the night table (D-019): `twin/night.py` records them every minute, `twin/zone_model.to_table` writes them after the contract columns, `ml.data.OPTIONAL_COLUMNS` names them, and `scripts/check_data.py` checks and reports them. New `tests/test_walk_wait.py` (7 tests); the full suite has 197 passing tests. Not committed.
- Check on 4 full ordinary nights (scratch, SIMULATED): 12 single-walkway amber episodes where the zone densities showed none; longest waits 6.5 min at WCs and 6.2 min for food. 4 nights pinned to the performance cores, run in parallel, took 105 s.
- Generation of the 100 nights is left to the user (cmd commands in chat), not started by Claude.

### H+11 (21:45) - M1
- 100 + 2 PedNStream nights generated on this laptop (user, pinned to the performance cores): 31 min, in `hack-data\inbox\nights_m1\`; `check_data` FORMAT PASS (1,744,200 rows). No walkway froze, residual under 0.0004, longest standstill 17 min. Not yet accepted into `hack-data\nights\`.
- By zone density alone, 389 of 426 amber episodes are stage audiences, so `ml/` must not train on them as labels. Under D-019 (stages out, walkways on `walk_density`, other zones on density or wait), a 10/20-min wait threshold gives 325 episodes: walkways 268, gates 24, food 18, WCs 11, fun 4; 20 calm nights; 33 to 53 in the test nights per split seed. An 8/15 threshold gives 342 (WCs 24). A 5/10 threshold gives 717, because North food court and the WCs reach it nearly every night.
- Gate 1 · railway: a wait of 20 minutes or more on 11 nights, peaking at 45.6 min (night 90, 23:11, a queue of 5,356 people).

### H+13 (23:10) - M1
- Nights accepted into `hack-data\nights\`; M2's moved to `nights_replaced_20261212-220759\`. Wait thresholds 10 and 20 min (D-019).
- Hotspot rule in `ml/` (D-019). New `ml/hotspots.py`; `params.txt [hotspots]`. Labels, history features, baselines, episodes and metrics use the hotspot level; stage zones get no rows. `check_data` reports on the same rule.
- `train_eval` preflight, run before anything is fitted (`--check` alone). On the real 102 nights it passes: 1,338,750 rows, 36 features, 33 to 53 test episodes per split seed; labels match the level on every row; no feature looks ahead; 8 s. 207 tests pass, and pyflakes is clean. Not committed.
- Timing probe (20 and 80 trees, nothing kept): 14 ms a tree and 0.6 s of setup a fit, so `--quick` takes about 1 to 2 min and 5 seeds about 3 to 9 min. Training left to the user.

### H+13 (23:41) - M1
- First training (user, 23:19 to 23:26, SIMULATED): `train_eval` over 5 seeds in 6.0 min, report GO. Interpretation in [[EXP-01-hotspot-forecaster-v1]].
- The report's threshold alarm was mis-tuned: `ml.alerts.tune` tried 1,001 quantiles and jumped from 3.61 (just over the budget) to 3.99 (almost silent), so the report's "2% recall" understated the alarm. Fixed (every distinct score is a candidate, with a regression test); `recall_10min` added (episodes warned 10+ min ahead).
- Re-scored from the saved models (nothing refit): GO still holds, 5 of 5 seeds. LightGBM gives 7.4 ± 1.8 warning minutes per episode against 1.8 ± 1.0 for the alarm, and warns 10+ min ahead on 30% of episodes against 4%. The alarm catches 58% against 49%, but only 1 to 2 min ahead. RMSE is 48 to 52% below persistence. Gates are caught 16 of 16 (24 min ahead) and walkways 46%; WCs 0 of 11.
- Label-shuffle check: the model collapses (0 recall, RMSE worse than persistence). Next: the user re-runs `train_eval` for the official report with the fixed tuner.

### H+13 (23:55) - M1
- Official rerun (Claude, at the user's request, performance cores): quick in 0.7 min, 5 seeds in 5.8 min, `hack-data\runs\20261212-234738_seeds`. **GO, 5 of 5:** 7.4 against 1.8 warning minutes per episode; 30% against 4% warned 10+ min ahead; the same numbers as the re-scoring predicted (SIMULATED).
- Robust across budgets: from 0.5 to 10 false alerts a night, LightGBM gives more warning minutes than the alarm in 5 of 5 seeds; at 0.5 a night it gives 4.1 min, against 1.9 for the alarm at 2 a night. Gates 16 of 16 (23.5 min ahead), walkways 48%, food 50%, WCs 0 of 11. Write-up: [[EXP-01-hotspot-forecaster-v1]].

### H+14 (00:16) - M1
- Improvement probe, [[EXP-02-forecaster-improvement-levers]] (SIMULATED, 7 min, nothing official touched). Learning curve: the alert metrics plateau at about 50 training nights (warning 7.4 → 7.5 from 52 to 70), so no more nights. Direct classifier on "amber within 30 min": better ranking (AP 0.41 against 0.31) but not reliably more warning (3 of 5 seeds), and miscalibrated. Hybrid (forecast or level): more catches but less early warning at matched false alerts.
- Decision: v1 stays the headline. New evidence for the pitch: of the hotspots that reach red, LightGBM catches 78% against 59% and warns 10+ min ahead on 37% against 4%; the alarm's extra catches are brief blips below red.

### H+15 (01:15) - M1
- Twin playground for the organisers, [[playground]]: the SIMULATED nights play one after another on the 2D map. It shows walkers on the walkways, crowds at the stages, gate queues, hotspots and the AI's alerts with their outcome ("✓ warned N min ahead" or "✗ false alert"). The map clears between nights, and a counter shows the dataset growing by 17,100 rows a night. Plain JS and Canvas, with a standard-library server on 127.0.0.1; no new dependencies.
- Each replay re-runs its night from its seed and is checked against the stored night table: nights 1 and 30 are identical (difference 0.0). AI alerts appear only on nights a model never saw (52 of 100). 7 new tests pass; 60 fps in headless Edge.
- Next: the user runs the export of all 100 nights (about 25 to 30 min on 4 workers); tell M3 about `app/playground/` (M3's folder).

### H+15 (01:46) - M1
- The playground now draws the team's own map, `05-Tech/nibiru-map/map.svg`, unchanged instead of a redrawn one; light theme to match it. Every zone and building shape in the SVG equals the twin's polygon (0.0000 m), so crowds and hotspots land exactly on it (new test; 8 of 8 pass).
- The full export was stopped by the user at 7 nights (1 to 5, 7, 30). New `--tested` flag exports only the nights with AI alerts (47 left, about 13 min). Commands in [[playground]].

### H+15 (01:55) - M1
- Playground in a dark theme: a dark copy of map.svg made in the browser (the repo file is unchanged). Only the light neutrals change; the building class colours and the labels on buildings stay. M (or `&map=original`) shows the map's own colours. A colour-inversion filter was tried first and dropped: it made the walkways almost invisible and turned food & bars brown.

### H+16 (02:50) - M1
- `ml/report.py`: training and interpretation charts in `HACK_DATA\runs\20261212-234738_seeds\charts\` (PNG plus CSV, stamped SIMULATED, baselines on the same axes, 95% CI over 5 splits). The saved models give the run's alerts again in 5 of 5 splits. 2 new tests pass.
- Reading: at +10 min the forecast rides on the zone's state now (73% of gain); at +30, the clock, the site and the Arena line-up carry 38%. LightGBM warns 10+ min ahead on 30% of hotspots against the alarm's 4%, and gives more warning than the alarm at every false-alert budget. Details in [[EXP-01-hotspot-forecaster-v1]] (Charts).
- Next: the user runs `python -m ml.report --learning` (about 10 min) for the learning curve and the training curves.

### H+17 (03:20) - M1
- Pushed to GitHub: `Stefan` with this night's work in 5 commits, merged with M3's dashboard (no conflicts; 218 tests pass).
- The organisers want everything: HACK_DATA goes to the new branch `data` (D-020; 767 files, data card labelled SIMULATED). `sealed/` and the official map stay local until M1 decides.

### H+18 (03:40) - M1
- Stage 1: `scripts/build_demo.py` writes `app/public/replays/demo.json` (1.2 MB) for unseen night 101 (D-021). The re-run equals the stored table; no look-ahead; 5 models vote 3 of 5. SIMULATED result: 1 alert (Arena approach 00:48, warned 30 min ahead), 0 false, 2 of 3 hotspots missed. `npm run prepare-data` lists it.
- Stage 2: `ml/playbook.py` writes `app/public/data/recommendations.json` from the 100 ordinary nights: Berăria approach (63 nights, red, S05), Market food court (17, S02), Gate 1 (16, red, S05), WC west (10, S02), Planet walk (36, S03). `tested_in_twin: false`. Stage 3 not started (M1's call).
