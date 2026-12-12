---
tags: [plan, sprint, ml, core-machine, pednstream]
type: plan
date: 2026-12-12
status: active from 10:50; engine track added 11:30 (D-013); about 100 nights and no clock targets since 11:40 (D-014); E1 done 12:00; params.txt and E2 done 12:15; E3 and P6 done 14:15; E4 done 14:45 (track E complete); P7 done 15:00; after milestone B2, [[PLAN (WIP)]] takes over
---

# Core machine plan (M1's laptop): the engine for NIBIRU, then ready for the data

> **Role (D-012):** this laptop is the project's core machine. It trains, evaluates and interprets. The colleagues make its inputs: M2 **about 100 nights** (one night schedule template, randomised per night; D-014), M3 the map (zones, walkways, and buildings with their movability classes). This plan takes the machine to **ready**: when a delivery lands, one command checks it, and one command trains, evaluates, explains and writes a report with charts.
>
> **Engine first, then the pipeline.** PedNStream and its workshop are our own copies in `third_party/` (D-013). Reading them showed that the simulator loses people at a full entrance, that a venue takes in everyone at once, and that the workshop's builder can't make venues. **Track E** fixes these in the engine; **track C** then builds the training pipeline ([[PLAN (WIP)]] steps 1.4 to 1.6, 2.5 to 2.7 and 4.1). A night with venues as origins and destinations takes 262 s here, so the 100 nights take about 1.5 h on 8 workers: the speed-up (E5) is optional.
>
> **No clock targets for now** (M1, 11:40): the build runs overnight, so the steps are in order, with rough durations. What changes from the workshop to our scenario, and what this machine receives: [[workshop-to-nibiru]]. Work stays local until M1 says push.

## Next

**C7 code done (16:31); no training until the PedNStream nights land** (M1's call). When they do: `check_data <delivery> --accept --overwrite`, then `train_eval --quick` (milestone B1, the go/no-go). Meanwhile C8 (uncertainty band, P(amber)) can be built and tested on fake nights. C3 to C6 done by 16:22 on M2's zone-model nights (below). **Track C on M2's zone-model nights** (D-015, 16:00). Track E and P7 are done and pushed with the final map (`hackstage-brain/05-Tech/nibiru-map/`, copies in `contracts/`: 59 points, 79 walkways; it passes the engine's rules). M2 moves the nights onto PedNStream ([[engine-for-the-twin]]) and regenerates 100 of them; until then M1 builds track C on M2's 500 zone-model nights, filtered to 100 and labelled as such, instead of a stand-in, and retrains when the PedNStream nights land. Rechecked on the final map: the map's own test left 61 of 600 people on walkways for good without P7; with P7 all arrive by minute 18.2. A one-command check of the map files stays proposed.

**Global parameters:** `params.txt` in the repo root (TOML syntax: night, split, walking, route choice, engine settings), read and checked by `params.py`. Change values there, not in the code; `HACK_PARAMS=<path>` runs an experiment with a copy. Each step adds its own parameters when its code exists (service rates per venue type with the venue list; C3 amber and red; C4 horizons; C7 the alert budget).

## Where things stand (12:15)

| Done | Detail |
|---|---|
| Environment | `hack26`: Python 3.12.16 (conda-forge), all pinned packages, setup check passed. LightGBM trains on the CPU (20 threads) |
| Repo | Skeleton; `ml/data.py` (load, check, drop `hidden_*`, split 70/15/15 by night with a seed) with 16 tests. PedNStream (`4a85236`) and the workshop (`5747607`) copied into `third_party/` and installed editable; change log in `third_party/README.md`. Local commits `8de1bef` (code) and `e196ac2` (vault), not pushed |
| Plan | v2.2: no weather; night schedule template with impact factors; building classes; about 100 nights (D-014) |
| Engine read | PedNStream `ltm/` (node, link, network, OD manager, path finder, OD tracker), `utils/config.py` and `utils/network_env_generator.py`; the workshop's `tools.py`. Findings below |
| Speed measured | One night (3,420 steps, OD tracking on) on a 6 × 6 grid (36 nodes, 60 walkways) where 12 venues send and receive people and 2 gates are entrances and exits: 182 OD pairs, **262 s**. The same grid with 12 OD pairs took 15 s. Most of the time goes to Python loops over OD pairs (profile below) |
| Inputs | Only these are needed from the colleagues: the generated nights (M2) and the map contracts (M3). See [[workshop-to-nibiru#3. Handover to the core machine]] |
| E1 done (12:00) | Change W2: `make_network()` builds festival sites (venues as origins and destinations, `lengths=`, `short_links="error"`, `demand="zero"`, `seed=`). Defaults write byte-identical files to upstream. 13 new tests in `tests/test_engine.py`, 29 in total pass; the workshop's setup check is unchanged. Not committed |
| Parameters (12:15) | `params.txt` and `params.py`: night, split, walking, route choice and engine settings in one file; `ml/data.py` reads its split and night start from it; `params.network_kwargs()` gives `make_network()` its arguments (W2 gained `origin_queue=`, `link_defaults=`, `route_choice=` for this). 13 tests in `tests/test_params.py` |
| E2 done (12:15) | Change P1: opt-in `simulation.origin_queue`, with `node.backlog` and `node.backlog_series`. PedNStream's suite unchanged (62 passed, 1 error; Delft regression exact). 6 new tests; 48 in total pass. Not committed |
| E3 done (14:15) | Change P2: opt-in `simulation.sink_capacity` (people per minute, leaf venues), `node.sink_per_step` during the run. It exposed an upstream bug, fixed as opt-in P6 (`release_lone_walkers`, finding 2b); a related one at junctions stays open (finding 2c). PedNStream's suite unchanged (62 passed, 1 error); defaults still byte-identical to upstream; the workshop's setup check unchanged. 7 new tests; 55 in total pass. Committed locally (`db42b3b` code, `422dd68` vault), not pushed |
| E4 done (14:45) | Change W3: `run(seed=, on_step=, gate_widths=)`; the four checks of PLAN 1.1 pass. 9 new tests; 64 in total pass. Message to M2 and M3: [[engine-for-the-twin]]. Committed locally (code `eb74273`, then the vault), not pushed |
| P7 done (15:00) | Opt-in `simulation.release_turn_remainders` (on in `params.txt`): a junction also sends the people that rounding each turn down held back, to turns drawn in proportion to their remainders. NIBIRU map, 600 people: 49 never arrived upstream, all 600 by minute 16.7 with P7 (final map, 15:05: 61 against all 600 by minute 18.2); turn shares unchanged; no slowdown. 5 new tests; 69 in total pass. Pushed at 16:00 with the final map |

## What the analysis found

| # | NIBIRU needs | What the code does now | Change | Id |
|---|---|---|---|---|
| 1 | People wait in a queue at a full entrance | An origin sends only this step's arrivals and drops whatever doesn't fit into its first walkway (`ltm/node.py`, line 147). The workshop counts them as "turned away" | Carry the rest over: send arrivals plus backlog. `node.backlog` per step is the entrance queue. People leaving a full venue wait inside in the same way. Measured in E2: 2,000 people at a gate with a 0.5 m entrance walkway, upstream let in 453 and lost 1,547; with the queue all 2,000 entered and arrived, and the queue (peak 1,547) was empty after 40 min | P1, done |
| 1b | Venues at junctions | A junction rounds each turn's flow down, so a small flow from a junction origin is lost every step: 1 person a step split three ways is 0 per turn (E2: 0 of 60 entered) | The queue fixes it: people wait until a whole person can go (E2: all 60 entered). Leaf venues avoid the rounding altogether, so keep them as leaves (finding 10) | P1, done |
| 2 | Bars, food, toilets and full stages serve only so many people a minute | A destination takes in everyone at once (`r = self.M`, `node.py`, line 157) | `simulation.sink_capacity` in people per minute (`make_network(sink_capacity={node: rate})`); during the run `node.sink_per_step` (0 = closed). Whole people, unused capacity carried over up to one person. People queue on the access walkway by themselves. Leaf venues only: at a junction the node model rounds each walkway's share of the room down. Measured in E3: toilets at 4/min with 20/min arriving served at most 4 a minute, held a queue of 164 on the walkway and served all 200 by minute 52 | P2, done |
| 2b | Everyone who can walk on does | A walkway smooths what it sends with `floor(0.8 × s + 0.2 × previous)` (`link.py`, line 325). After a step that sent nobody, 1 person becomes 0 and the 0 is stored, so a lone walker never leaves (E3: a group of 1 never arrived; groups of 2 and 5 lost one each; the toilets above served 199 of 200). At 1 person a step, trips took 219 s instead of 109 s | Opt-in link setting `release_lone_walkers`: a walkway that can send one person sends at least one (`release_lone_walkers = true` in `params.txt`). Then everyone arrives and the trickle's trips take 110 s | P6, done |
| 2c | Through traffic at junctions | A junction rounds each turn's flow down, so the last 2 or 3 people on a walkway into a junction stay there until someone else comes (E3, small site: 10 people stuck from minute 7 to 9 on four walkways into the two junctions, with or without P6) | Opt-in `release_turn_remainders` (on in `params.txt`): each incoming walkway sends the whole number of people its turns add up to, the extra ones to turns drawn in proportion to their remainders. Measured: the map's own test (600 people) left 49 on walkways for good upstream, and with P7 all arrived by minute 16.7; the small site went from 7 to 10 stuck to 0; turn shares unchanged | P7, done |
| 3 | 100 nights, plus re-runs after calibration, roll-outs and the layout search | 262 s a night with 182 OD pairs (15 s with 12). Every step, the route-choice probabilities are recomputed for every OD pair at every junction (`path_finder.py`, `update_node_turn_probs`), and the OD tracker loops over all OD pairs for every turn (`od_tracker.py`, `_turn_probs` and `origin_mix`) | Optional speed-up (E5): route choice once every N steps (N = 6: once a minute); cache the tracker's turn vectors and origin mixes; the node model's per-turn loop as numpy arrays | P3, P4, P5 |
| 4 | Venues are origins and destinations | `make_network()` refuses a node that is both (`tools.py`, line 261). PedNStream itself allows it | Allow it, and check that every origin can reach every destination other than itself | W2, done |
| 5 | Every link at least one step of walking long | `make_network()` lifts short links to 5 m (`tools.py`, line 282), but a person walks 11 m in a 10 s step. PedNStream rounds walking time to whole steps, so a link under 5.5 m gets 0 steps: walking one way, people stay on it until it is crowded (measured in E1: 37 people on a 5 m link and 11 never arrived, against 7 on a 6 m or 11 m link) | `make_network(short_links="error")` lists every link shorter than `free_flow_speed × unit_time`. The NIBIRU builder must use it, never the 5 m floor | W2, done |
| 6 | No made-up demand at venues | An origin without demand settings gets the `gaussian_peaks` pattern: 5 to 15 random people per step at every venue. The pattern also reseeds numpy's global generator with the network's seed (`network.py`, line 173; `od_manager.py`, line 262) | `make_network(demand="zero")` gives every origin `constant 0`. Gate arrivals come from `run(arrivals=...)`, venue departures from the behaviour layer | W2, done |
| 7 | Lengths and gate widths from `links.csv` | Straight-line lengths; one width per corridor | `lengths=` (done in W2). Gate widths per direction at run time: `run(gate_widths={(u, v): width})`, because in `sim_params.yaml` a corridor's gate width applies to both directions (finding 11) | W2, W3, done |
| 8 | A seed per night, and a hook for the behaviour layer | `run()` seeds numpy with the network's seed (42) and has no per-step hook | `run(seed=, on_step=)`: `on_step(net, t)` runs before each step, for venue stocks, OD weights, sink capacities and solutions | W3, done |
| 9 | People prefer the shorter route | With PedNStream's default `temp` of 0.1, people split 51/49 between a 100 m and a 300 m route. The workshop's networks use `temp` 5, which gives 92/8 | Our builder keeps the workshop's values: `temp` 5, `alpha` 1, `beta` 2, `omega` 1, `k_paths` 2 | setting |
| 10 | Correct counts at venues | The workshop's `entered()` and `arrivals()` add up a node's walkways, which also counts through traffic when the node is a junction (our benchmark showed more people entering than arriving) | Count at the virtual links: entered = `virtual_incoming_link.cumulative_outflow`, arrived = `virtual_outgoing_link.cumulative_inflow`. Keep venues as leaf nodes | twin |
| 11 | Exits that aren't scanned | A corridor's gate widths apply to both directions: the `gate` branch of `init_nodes_and_links` copies them without swapping (`network.py`, line 308) | `run(gate_widths={(u, v): width})` sets `net.links[(u, v)].back_gate_width` for one direction only | W3, done |
| 12 | Reproducible nights and roll-outs | Random draws (people released from a walkway, room on the next one, route noise) come from numpy's global generator. Building a network also draws one number (`path_finder.py`, line 186, even with `std_dev` 0), so seed before building, as `run()` does | Seed each night with `run(seed=)` (W3, done); roll-outs copy the network and `np.random.get_state()` in `on_step` (check c passes: the copy repeats the next 30 min exactly) | W3, done; twin |
| 13 | People stopping at music spots or stands | `activity_probability` per link already holds back a share of the people each step (`link.py`, line 312) | Use it as a link setting; nothing to change | setting |

**Where the time goes** (600 steps with 182 OD pairs under cProfile, 82 s in total): route-choice probabilities 17 s; the OD tracker per turn 27 s (turn lookups 13 s, origin mixes 5 s); turning fractions 9 s; the node model 7 s; walkway flows 12 s.

**Rules for engine changes**

- Defaults stay exactly as upstream. PedNStream's Delft regression test checks exact equality, so it must keep passing. A change that alters results is switched on by a setting (`simulation.origin_queue`, `simulation.sink_capacity`, `default_link.release_lone_walkers`, `simulation.release_turn_remainders`, `path_finder.route_update_steps`), and our builder writes those settings.
- Each change gets the comment `Hackstage change <id>`, a row in `third_party/README.md`, a test in `tests/test_engine.py`, and a rerun of PedNStream's suite (the baseline is 62 passed, 1 error).
- The NIBIRU wiring stays in `twin/` (M2): the network from `contracts/`, the behaviour layer (venue stocks, dwell times, choice model), the night runner and the night table.

## Milestones

| Milestone | What it means |
|---|---|
| **E · Engine ready** | E1 to E4 done and tested; M2 and M3 know how to use the new settings; pushed when M1 says |
| **A · Ready to receive** | `scripts/check_data.py` accepts a delivery or says exactly what is wrong; features run on any accepted night |
| **B1 · Ready to train** | Features → LightGBM → baselines → core metrics run end to end and give the go/no-go numbers |
| **B2 · Finished** | Bands, P(amber), alerts at the budget, SHAP, report and charts, with 5 seeds |

If no real night has arrived when track E is done, write the stand-in (C2) and build track C on it; switch to the real nights when they come.

## Track E: the engine for NIBIRU, step by step

All steps are M1's, on this laptop, in `third_party/` and `tests/`. Durations are rough.

- [x] **E0 · Analysis and speed baseline** (done 11:30): code read, 262 s a night measured and profiled (above).
- [x] **E1 · W2: `make_network()` for a festival site** (the workshop's `tools.py`; done 12:00).
  - Venues can be both origins and destinations; reachability is checked for every pair with o ≠ d, and the OD weights skip o → o.
  - `lengths=` overrides the straight-line length (values from `links.csv`). `short_links="error"` refuses every link shorter than `free_flow_speed × unit_time` and lists them all; the default keeps upstream's 5 m floor.
  - `demand="zero"` gives every origin `constant 0` (no made-up arrivals, no reseeding of numpy); `seed=` writes `simulation.seed`. Later steps add `origin_queue=` (E2) and, if E5 runs, `route_update_steps=`.
  - Gate widths moved to E4: `sim_params.yaml` can only give a corridor one gate width for both directions (finding 11), so they are set per direction at run time.
  - Checks: with the defaults, the output files are byte-identical to the committed upstream copy. Measured why short links matter (finding 5). 13 tests in `tests/test_engine.py`: the site (2 gates, 4 venues that send and receive) builds and runs 60 steps, every gate arrival enters and venues send nobody; OD pairs are n × (n − 1); lengths override; short links listed, exactly 11 m accepted; zero demand doesn't reseed numpy but the rush does; the same seed repeats a run exactly and another seed changes it; the defaults write upstream's values.
- [x] **E2 · P1: queues instead of dropped arrivals** (`ltm/node.py`, `ltm/network.py`, `utils/config.py`; setting `simulation.origin_queue`, `make_network(origin_queue=True)`, `origin_queue = true` in `params.txt`; done 12:15).
  - An origin sends this step's arrivals plus its backlog. `node.backlog` and `node.backlog_series` hold who is still waiting. With the setting off, every line runs as upstream.
  - Tests (6): with the setting off, a full gate drops people, as upstream. With it on: arrivals so far = entered + waiting at every step (exactly), a queue of over 1,000 empties after the rush, and all 2,000 reach the destination; a junction origin lets a trickle out (0 of 60 without the queue, 60 with it); OD labels stay conserved under the queue. Check (d) passes: 25 people written into `node.demand[20]` at step 10 leave the venue at step 21 (step t sends `demand[t - 1]`).
  - PedNStream's suite: 62 passed, 1 error, as before (the Delft regression compares exactly).
- [x] **E3 · P2: service capacity at destinations** (`ltm/node.py`, `ltm/network.py`, `utils/config.py`; setting `simulation.sink_capacity` in people per minute per node, `make_network(sink_capacity=)`, `node.sink_per_step` during the run; done 14:15).
  - A destination takes in at most its rate in whole people a step; unused capacity carries over up to one person, so an idle bar can't save up a burst. Leaf venues only (a junction would round small capacities away); `make_network()` and the engine both refuse anything else.
  - Tests (7, with P6): toilets at 4/min with 20/min arriving serve at most 4 a minute (5 with the saved person) and all 200 people, with a queue of over 100 on the walkway in front and OD labels kept; a venue closed at step 20 (`sink_per_step = 0`) takes nobody until it reopens at step 60, then serves everyone; non-destinations, junctions and negative rates are refused; a lone walker arrives only with P6.
  - **P6 (found here):** upstream's smoothing kept a lone walker on a walkway forever (finding 2b), so the last person at the toilets was never served. Fixed as the opt-in link setting `release_lone_walkers`, on in `params.txt`.
  - PedNStream's suite: 62 passed, 1 error, as before. Defaults still byte-identical to upstream; the workshop's setup check unchanged (9,005 people).
- [x] **E4 · W3: `run(seed=, on_step=, gate_widths=)` and checks (a) to (c)** (the workshop's `tools.py`; done 14:45).
  - `seed=` seeds numpy before building and again before the first step (a rush pattern reseeds it while building). `on_step(net, t)` runs before every step, after the scheduled widths. `gate_widths={(u, v): width or one value per step}` sets `net.links[(u, v)].back_gate_width` for one direction only: entrances scanned on the way in, exits free on the way out.
  - Tests (9): (a) each gate's arrivals enter on time; (b) OD weights switched at step 30 move people from one venue to another, by arrays or by `on_step` with identical results; (c) `copy.deepcopy(net)` in `on_step` (3 ms) repeats the next 30 min exactly with the same random state and differs with another; the seed rules the run even with a rush; `on_step` runs before every step and its departures leave on time; a 0.5 m entry lets in at most 11 a step (10 measured) and the way back keeps 3 m; a gate shut for 5 minutes lets nobody in, then everyone; bad widths raise. 64 tests pass; the workshop's setup check is unchanged.
  - Message to M2 and M3 (replaces C1): [[engine-for-the-twin]], with the four answers, how to build and run a NIBIRU night, what to read off, and the known limits. The map passes the engine's rules (14 leaf gates and venues, no walkway under 11 m).
  - **Push point (M1 decides):** M2 builds `twin/` on the new engine.
- [x] **E4b · P7: junction remainders** (`ltm/node.py`, `ltm/network.py`, `utils/config.py`; setting `simulation.release_turn_remainders`, `make_network(release_turn_remainders=True)`, on in `params.txt`; done 15:00). Added after the map landed: its own test run left 49 of 600 people on walkways for good.
  - Each incoming walkway at a junction sends `floor(sum of its turns)` people, never more than its sending flow; the extra people go to turns drawn in proportion to their remainders (systematic sampling), only while the outgoing walkway has room.
  - Tests (5): the last people get through junctions only with P7; a venue at a junction sends a trickle without the queue (60 of 60); OD 60/40 keeps its shares; at every step everyone who entered has arrived or is on a walkway, no walkway goes below 0 and every person keeps an OD label.
  - Measured: the map's test, 49 stuck upstream against all 600 arrived by minute 16.7 (final map: 61 against all 600 by minute 18.2); small site 7 to 10 stuck against 0; no slowdown.
  - PedNStream's suite: 62 passed, 1 error, as before. Defaults still byte-identical to the upstream copy (`8de1bef`); the workshop's setup check unchanged.
- [ ] **E5 · Speed: P3, P4, P5 (optional; about 75 min)** (`ltm/path_finder.py`, `ltm/od_tracker.py`, `ltm/node.py`).
  - Worth it if M2 re-generates the nights several times during calibration, or if roll-outs or the layout search are too slow. At 262 s a night, 100 nights take about 1.5 h on this laptop's 8 workers and 2.2 h on 4.
  - First, turn the scratch benchmark into `scripts/bench_engine.py`: the 182-pair night, run from the repo root, with `--steps` and `--workers` options.
  - P3: `path_finder.route_update_steps` = N recomputes the route-choice probabilities every N steps (6 for us) instead of every step. It changes results slightly, so it is a setting.
  - P4: the OD tracker keeps each junction's turn vectors until that junction's probabilities change, and computes the origin mix once per step. Same results.
  - P5: the node model's per-turn loop as numpy arrays. Same results.
  - Measure after each change; aim for 60 s a night or less. If more is needed, choose one with M2 and M3: P6, turning fractions as one matrix product per incoming walkway (about 45 min); 20 s steps (half the time; links at least 22 m); or fewer origin and destination nodes.
  - Tests:
    - with default settings, PedNStream's suite gives the same result as before;
    - with P3, arrivals per destination stay within 2% of N = 1 on the benchmark;
    - OD labels are still conserved.
- [ ] **E6 · Write-up** (after E4, and again after E5 if it runs; about 15 min):
  - the change log in `third_party/README.md`;
  - [[workshop-to-nibiru]]: which changes now live in the engine;
  - new rows for [[PLAN (WIP)#Twin design]] (gate queues, venue queues, speed), proposed to M2;
  - the hour log.

## Track C: ready to receive the data, then train

All steps are M1's, on this laptop. Durations are rough.

- [x] **C1 · Handover message:** now part of E4.
- [x] **C2 · skipped (16:10):** M2's zone-model nights arrived instead (regenerated here from `popica's-branch` `b5ea2a0`, nights 1 to 100 plus demo 501 and stress 502; the sealed settings stayed in the scratch folder, unread). Original step: **`ml/standin.py`, only if no real night has arrived when track E is done** (about 30 min): stand-in nights in exactly the contract format, from a few equations rather than a simulator. The rules for stand-in data are below.
- [x] **C3 done (16:15):** `scripts/check_data.py`, `ml/zones.py` (`load_zones`), `ml/episodes.py` (amber episodes), `params.txt [density]`; 17 tests. M2's delivery passed (102 nights, 1.74 M rows) and was accepted into `HACK_DATA\nights\`. Quality report (SIMULATED, zone model; `quality_report.md` in the delivery): median 2 amber episodes a night (0 to 7), 5 calm nights; 0.48% of zone-minutes at amber; 231 of 244 episodes at venues (Central Stage 139, Arena 59, The Fool 25), walkways 2 in 100 nights; 188 episodes rise from green within 20 min; test nights hold 31 to 47 episodes for split seeds 0 to 4 (enough). Original step: **`scripts/check_data.py`, the intake check** (about 30 min). `python -m scripts.check_data <folder>` checks a delivery and prints one screen:
  - Format: the files and `nights.csv` match; the contract columns are there; every zone and minute is present; zone ids exist in `zones.csv`; density = people ÷ area (within 1%); no negative values; demo and stress nights are marked; the `hidden_*` settings are present (they are dropped on load).
  - **Data quality, sent back to M2:** the share of zone-minutes at amber and at red, per zone type; amber episodes per night; how many of them start from below amber (the "new hotspots" the forecaster must catch). Too few or too many means the twin needs calibrating. With only about 15 test nights, check that they hold enough amber episodes for the metrics; if not, ask M2 for more nights.
  - `--accept` copies a passing delivery into `HACK_DATA\nights\`.
  - Done when: it passes M2's first night (or the stand-in) and fails clearly on four broken copies (a missing column, an unknown zone, a missing minute, a density that doesn't match).
- [ ] **C3b · Night table from a PedNStream run:** stays with M2, who writes the night table. M1's function is still on offer; its counts must come from the virtual links (finding 10).
- [x] **C4 done (16:18), milestone A:** `ml/features.py` and `ml.zones.neighbours` (zones that touch the same map node), `params.txt [forecast]`; 9 tests (no look-ahead, no crossing nights, no `hidden_*`). On the 102 nights: 1.6 M rows × 32 float32 features in 1.3 s; 43% of rows that reach amber 30 min later are below 3 people/m² now. Original step: **`ml/zones.py` and `ml/features.py`** (PLAN 1.5; about 60 min).
  - `zones.py`: zone type, area and amber and red people from `zones.csv`; neighbours from `links.csv` and `nodes.csv` (zones joined by a walkway). Without links, the neighbour features are left out instead of failing.
  - `features.py`: the features and labels in [[PLAN (WIP)#Forecaster design]], as float32, with rows from 18:15 to 03:00.
  - Tests: lags never cross nights (the first 15 min of each night are empty); a label is the same zone's density h minutes later in the same night; changing anything after minute t changes no feature at t; no `hidden_*` column.
  - When the 100 nights arrive, check them with C3 and send M2 the quality report.
  - **Milestone A.**
- [x] **C5 · `ml/baselines.py`** (PLAN 1.6; about 20 min): persistence; a threshold alarm on current density; the average for the time of night (per zone, from training nights only). Done 16:20.
- [x] **C6 · `ml/forecast.py`** (PLAN 2.5; about 40 min): one `LGBMRegressor` per horizon with the plan's settings (now `params.txt [lightgbm]`), early stopping on validation nights and weight 1 + density, saved per run. Done 16:22; 3 tests.
  - Timed on 1.1 M training rows: 13.9 ms a tree with 6 threads, 12.7 with 12, 14.0 with 20; `n_jobs = 12`. Other thread counts give slightly different models, so it stays fixed. About 20 to 30 s per horizon.
  - First check (SIMULATED, zone-model nights, split seed 0, test nights; RMSE in people/m², all rows / rows at amber): +10 min LightGBM 0.085 / 0.26, persistence 0.234 / 0.80; +30 min LightGBM 0.179 / 0.64, persistence 0.498 / 2.09, time of night 0.365 / 1.90. Top features at +30: density, act impact, minutes to set start and end. The +10 and +20 models stop at the 2,000-tree cap (still improving slowly). Not a result for the pitch: one seed, zone-model nights.
- [x] **C7 · `ml/alerts.py` and the core of `ml/evaluate.py`** (PLAN 2.6 and 2.7; about 45 min). **Code done 16:31; milestone B1 waits for the PedNStream nights** (M1: no training until that data lands). 10 tests on hand-made rows and fake nights; `train_eval` ran end to end only on fake nights.
  - Alerts: one per zone and episode (an episode ends after 10 min below amber); a threshold set on validation nights for the false-alert budget (2 per night); ETA = the first horizon whose forecast reaches 4.
  - Metrics against the three baselines at the same budget: warning minutes, recall and precision, new hotspots caught, and the error weighted towards high density.
  - **Milestone B1:** `python -m scripts.train_eval --quick` runs end to end and gives the go/no-go numbers.
  - As built (`params.txt [alerts]`: `false_per_night = 2.0`, `lead_min = 30`):
    - **Alert rule** (revised 16:45 after the code check): an alert claims "amber within 30 min". It fires when the score reaches the threshold, unless the zone is at amber or was in the last 10 min (still in its episode; new feature `amber_recent`). While the score stays high the alert is renewed every 30 min, each renewal a new claim, true or false; a stretch ends after 10 min below the threshold. Why: on 15 real test nights with a fixed alarm (nothing fitted), the first rule re-alerted inside episodes (27 of 84 to 146 alerts), and every missed episode had a stretch running that began over 30 min before it; with the new rule both are 0. Scores: LightGBM, the highest forecast over the three horizons (P(amber) after C8); threshold alarm, the density now; time of night, its highest forecast. Persistence is compared on forecast error only: as an alarm it is the threshold alarm.
    - **Threshold:** bisection over 1,001 candidate values to the lowest threshold within the budget on the validation nights.
    - **Truth:** a new label `amber_soon` (amber within the next 30 min) in `ml/features.py`; a false alert has `amber_soon` 0. An episode is caught by an alert 1 to 30 min before it starts; episodes in the first 15 min are left out (nothing can warn about them). New hotspots: episodes rising from below 3 people/m² 20 min before.
    - **Metrics** (`alerts.csv`): alerts and false alerts per night, precision, recall, recall on new hotspots, median warning minutes, warning minutes per episode (a miss counts 0). Forecasts (`errors.csv`): RMSE, RMSE weighted 1 + density, RMSE at amber, average precision for amber at t+h on rows below amber now.
    - **Go/no-go:** GO when LightGBM's warning minutes per episode beat the threshold alarm's in every seed.
    - **Run folder:** `HACK_DATA\runs\<time>_<tag>\` with `config.json` (seeds, every parameter, features, the delivery's label, git commit, best iterations), `alerts.csv`, `errors.csv`, `fired_alerts.csv`, `report.md` (stamped with the data's label and SIMULATED) and the models per seed.
- [ ] **C8 · `ml/uncertainty.py`** (PLAN 2.6; about 45 min): the 80% band from MAPIE's `ConformalizedQuantileRegressor`; P(amber) from validation residuals grouped by forecast band; band coverage and a reliability table. Alerts then use P(amber) as their score.
- [ ] **C9 · `ml/reasons.py` and interpretation** (PLAN 2.7; about 30 min).
  - SHAP `TreeExplainer`: the top 3 positive contributions for each alert, turned into phrases from a table ("the Arena set ends at 22:20").
  - For the team and the jury: SHAP by feature group (now, history, neighbours, line-up, context) for each horizon; the error by horizon, zone type and time of night; the list of missed episodes.
- [ ] **C10 · Report and full dry run** (about 30 min). `ml/report.py` writes the charts: warning minutes, recall at the budget, reliability, SHAP by group. Each is stamped SIMULATED and shows the baselines. Run everything with 5 seeds (5 different splits of the 100 nights) and note the time.
  - **Milestone B2 (finished):** the core machine is ready. From here [[PLAN (WIP)]] takes over: 4.1, the final training and evaluation on the 100 nights.

## Stand-in data (only if C2 runs)

- **What:** `ml/standin.py` writes nights in exactly the contract format, from a few equations: arrivals at two entrances with gate queues; a line-up with an impact factor per act; stages, bars, food, WC and walkways, with people drifting towards whatever pulls them, plus noise; `hidden_*` settings per night, one demo night and one stress night. 100 nights take seconds.
- **A built-in check:** in the stand-in, crowds really do follow the line-up. LightGBM must therefore beat persistence at +20 and +30 min, and SHAP must rank the line-up features high. If not, the pipeline has a bug.
- **Rules (honesty):**
  - Stand-in nights live in `HACK_DATA\standin\`, never in `HACK_DATA\nights\`, and their `nights.csv` says `generator = standin`.
  - Every chart and report made from them is stamped **STAND-IN DATA: pipeline test, not results**.
  - No stand-in number goes into the pitch.

## Machine set-up

| Item | Setting |
|---|---|
| Folders in `HACK_DATA` | `inbox\` (deliveries as they arrive), `nights\` (the accepted real nights), `standin\` (only if C2 runs), `models\`, `runs\` (one folder per run). `sealed\` stays empty here: M1 never sees the demo night's settings |
| Power | On mains; sleep off; Windows "Best performance" while training |
| LightGBM threads | Measure 6, 12 and 20 threads in C6 and keep the fastest. Other heavy jobs: at most 4 parallel processes (heat), 8 for the night runs if the laptop stays cool |
| Memory | 100 nights ≈ 1.3 M rows × about 45 float32 features ≈ 0.25 GB; no limit here |
| Every run | Writes `HACK_DATA\runs\<time>_<tag>\` with its config (seeds, parameters, features, which delivery), metrics, report, charts and models, so every number in the pitch traces back to one run |
| PedNStream speed here | 6 × 6 test grid (36 nodes, 60 walkways), 3,420 steps (18:00 to 03:30), OD tracking on. With 2 entrances and 6 destinations (12 OD pairs): 14.7 s a night, 25 s for 8 nights in parallel. With 12 venues that send and receive plus 2 gates (182 OD pairs): **262 s a night** (measured 11:30), so 100 nights take about 1.5 h on 8 workers and 2.2 h on 4 |

## When a delivery arrives

```powershell
conda activate hack26
python -m scripts.check_data "$env:HACK_DATA\inbox\<delivery>" --accept --overwrite   # replaces the zone-model nights
python -m scripts.train_eval --quick             # a few minutes: sanity numbers and the go/no-go
python -m scripts.train_eval --seeds 0 1 2 3 4   # the real run; report in HACK_DATA\runs\
```

After every delivery, post the quality report to M2. For new contracts: `git fetch`, then `git merge origin/main`.

## Open questions for the team

| Question | Default |
|---|---|
| Does M2 use the engine's entrance and venue queues (P1, P2) instead of queue walkways and queue links? | Yes, after E4's message |
| How many origin and destination nodes (gates and venues) will the map have? Run time grows with the number of OD pairs, n × (n − 1) | At most 14 (182 pairs, 262 s a night); group small stands into one venue node per zone |
| Who builds the matcher (`ml/kb.py`, PLAN 2.8) and the cards (`ml/cards.py`, PLAN 3.3), now that this machine focuses on the engine, training, evaluation and interpretation? | M1, after milestone B2 |
| Does M2 write the night table, or call M1's function (C3b)? | M2 writes it; the function is on offer |
| Where do the 100 nights run? | Here (8 workers, about 1.5 h) or on M2's laptop (4 workers, about 2.2 h), once M2's code is on `main` and M2 agrees |
