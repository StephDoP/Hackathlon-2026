---
tags: [decisions]
type: decision-log
date: 2026-12-05
---

# Decision log

| ID | Date | Decision | Status |
|---|---|---|---|
| D-001 | 2026-12-05 | The hackathon has its own repo and Obsidian vault; the PhD workspace is untouched | **Decided** |
| D-002 | 2026-12-06 | Challenge and idea: Live & Festivals, CROWD PILOT as a 2D crowd twin of NIBIRU ([[goal-nibiru-crowd-twin]]) | **Decided** |
| D-003 | before 2026-12-12 | UI stack | OPEN (default in [[PLAN (WIP)]]: Vite + React + deck.gl + Recharts with offline replays, tested 2026-12-11; M3 decides at kick-off) |
| D-004 | due 2026-12-07 | Captain (receives the invitation; their details go on the form) | OPEN |
| D-005 | before 2026-12-10 | API providers and budget caps | OPEN |
| D-006 | ASAP | May we write project code before the event? | **OPEN** (ask the organisers; rule 1 applies until then) |
| D-007 | before 2026-12-12 | Simulation engine | OPEN (default: PedNStream at `4a85236` with a queue walkway at each entrance, [[pednstream]]; M1 confirmed it on 2026-12-11; the team confirms at the 10:00 kick-off) |
| D-008 | 2026-12-06 | Focus: proactive hotspot prevention with subtle, tested fixes; AI = forecaster + RL agent ([[overview]]) | **Decided** (AI core updated by D-009) |
| D-009 | 2026-12-11 | AI core: LightGBM hotspot forecaster; twin roll-outs test solutions from the knowledge base; graph network as challenger; RL a stretch ([[2026-12-11-algorithm-literature-review]]) | **Decided** (M1; team to confirm tonight) |
| D-010 | 2026-12-12 | No weather; nights come from one night schedule template (artists with impact factors) randomised 500 times by M2; M1's laptop works only on LightGBM | **Decided** (M1, 10:20; night count now about 100, D-014) |
| D-011 | 2026-12-12 | Buildings on the 2D map get 7 movability classes (1 stages and gates, hardest; 7 other, easiest); stages and entrances stay put by default | **Decided** (team, 10:30) |
| D-012 | 2026-12-12 | M1's laptop is the core machine (training, evaluation, interpretation); its pipeline is built and timed on stand-in data, which is never reported ([[plan-core-machine]]) | **Decided** (M1, 10:50) |
| D-013 | 2026-12-12 | PedNStream (`4a85236`) and its workshop (`5747607`) are copied into `third_party/` and modified directly, installed editable; every change logged | **Decided** (M1, 11:00) |
| D-014 | 2026-12-12 | About 100 nights in total for training, validation and testing (instead of 500), plus the sealed demo night and the stress night; the core machine works through its steps in order, without clock targets | **Decided** (M1, 11:40) |
| D-015 | 2026-12-12 | The training nights come from PedNStream on the final map (M2's template, randomiser and choice model drive it through `run(on_step=)`); M2's zone-model nights are a labelled fallback that M1 may use to build track C until then | **Decided** (M1, 16:00; M2 to confirm) |
| D-016 | 2026-12-12 | Crowds meeting head-on share each walkway end in proportion to demand (P8), and departures and OD weights stay decimal (P9), both in the engine on M1's machine only; M2's machine owns the twin and runs the 100 nights only after M1's green light ([[plan-core-machine#Green light for the 100 nights (D-016)]]) | **Decided** (M1, about 17:45) |
| D-017 | 2026-12-12 | Hotspot focus: circulation (walkways, junctions, gates, queues), not stage audiences; a full stage during a set is expected and alerts only above its safe limit or when its door queue spills onto walkways | **Decided by M2**; M1 and M3 to confirm |
| D-018 | 2026-12-12 | Realistic nights: 34,000 to 50,000 people (mean 42,000, sd 4,000); stress night 55,000; the 90,000 to 100,000 nights are a separate, labelled scenario (`--scenario high_attendance`), never mixed into training | **Decided by M2**; M1 to confirm the training set |
| D-019 | 2026-12-12 | The night table gains two optional columns, `walk_density` (densest single walkway in the zone) and `wait_min` (expected queue wait); stage areas are never hotspots; every other zone is judged on one hotspot level, the highest of its busiest walkway's density, its density and its wait (10 min amber, 20 min red); the 100 nights are regenerated on M1's laptop | **Decided** (M1, 21:06; thresholds 10/20 min and `ml/` rule 23:10) |
| D-020 | 2026-12-13 | The organisers get all the data: HACK_DATA goes to GitHub on its own branch `data` (an exception to CLAUDE.md rule 4), without `sealed/` and the official map | **Decided** (M1, 03:20; `sealed/` and the official map wait for M1) |
| D-021 | 2026-12-13 | The demo plays unseen night 101; an alert fires when 3 of the 5 split models reach their own threshold; the forecast is their mean and the band their lowest to highest; P(amber) is the share voting | **Decided** (M1, 03:40) |

---

## D-001: Separate repo and vault for the hackathon

- **Date:** 2026-12-05 · **Status:** decided
- **Context:** The owner's PhD vault (`Desktop\PhD\Vault`) must stay untouched by hackathon work.
- **Decision:** All hackathon work lives in `Desktop\Hackathlon 2026` (git repo) with its own vault `hackstage-brain/`, its own `CLAUDE.md` and project skills in `.claude/skills/`. Heavy data goes in `C:\Users\s419784\hack-data\`, outside OneDrive.
- **Consequences:** Start Claude Code sessions for the hackathon from the repo folder. Teammates get the vault and skills via git.

## D-002: Challenge and idea for the application

- **Due:** Mon 7 Dec, 23:59 Bucharest (21:59 UK)
- **Options:** [[idea-A-encore]] (4.65), [[idea-B-afterglow]] (4.10), [[idea-C-crowd-pilot]] (4.05); full list in [[idea-board]].
- **Recommendation (2026-12-05):** A, ENCORE, under **Live & Festivals**. It covers the brief (views and engagement), the Jackpot and the festival focus together, uses the organisers' own assets, and gives an honest upward curve.
- **Decision (2026-12-06):** **C, CROWD PILOT, under Live & Festivals**, refocused as a **2D crowd twin of NIBIRU**: a simulation on the official map, where AI finds crowd patterns and recommends rearrangements before and after events. Details are in [[goal-nibiru-crowd-twin]], which builds on [[idea-C-crowd-pilot-expanded]].
- **Why:** the team prefers it; it is the strongest fit for our skills (simulation, optimisation, RL); it can be done in 24 h with mature libraries; and it uses the organisers' own map and numbers.
- **Consequences:** no Jackpot. The application uses the final text ([[goal-nibiru-crowd-twin#Application text (final)]]). Novelty rests on the AI rearrangement search and the brief, with live RL as the roadmap. The question of code before the event moves to D-006.

## D-003: UI stack

- **Options:** (a) Streamlit or Gradio: fastest, Python only, plainer looks. (b) Next.js front end with a FastAPI back end: best looking, more integration work. (c) A static HTML clip wall plus a Python CLI back end.
- **Leaning:** (a) for the dashboard, or (c) if the vibecoder prefers. Decide with the person who owns the UI.

## D-004: Captain

- The captain fills in the form and receives the invitation email; they must confirm by Tue 8 Dec, 23:59 Bucharest.

## D-005: APIs and budget

- Candidates: Gemini API (video and audio understanding, translation), fal.ai (generation, only if needed), ElevenLabs (Romanian TTS, only if needed).
- Set hard spending caps; never commit keys (`.env` is gitignored).

## D-006: Project code before the event?

- **Raised:** 2026-12-06 · **Status:** OPEN
- **Context:** the team would like to write the simulation code before 12 Dec and run the simulations at the event. The published rule ([[hackstage-brief#Rules (quoted)]]) says: "You can come with the idea, the research and the plan of attack, but **the project's code must be written during the hackathon**."
- **Risk:** commit timestamps show when code was written, and jurors ask "what did you build here?". Breaking the rule could disqualify us.
- **Action:** ask on Discord today (open question 4); the draft is in [[goal-nibiru-crowd-twin#Pre-event code (D-006, OPEN)]].
- **Until answered:** `CLAUDE.md` rule 1 applies: notes, data, specs and environment setup only. If the answer is yes, update rule 1 and the README.

## D-007: Simulation engine

- **Options:** (A) JuPedSim, a 2D microscopic library with queues built in and Windows wheels; (B) our own floor-field grid model on the GPU; (C) a count-based zone model. Trade-offs are in [[goal-nibiru-crowd-twin#Simulation engine (D-007, OPEN)]].
- **Recommendation:** A for 2D runs and the showcase, plus C to screen candidates quickly; consider B if D-006 allows code before the event. Decide after timing JuPedSim on the laptop.
- **Update (2026-12-07, after D-008):** RL training needs thousands of fast nights, so C becomes the training engine; A is a stretch for a 2D close-up of one hotspot.
- **Update (2026-12-11, default unless the team objects at kick-off):** **PedNStream** (TU Delft, MIT), a Python pedestrian network-flow simulator ([[pednstream]]), replaces writing C from scratch. It has walkway queues, spillback, congestion-aware routing, gates and route guidance. Smoke test on our laptop: about 1 min per NIBIRU night per core (estimated), so we generate 500 nights. Fallback: our own count-based zone model if PedNStream can't change destination shares over time or copy its state. JuPedSim stays a stretch for a 2D close-up.
- **Update (2026-12-11 evening):** a second search, focused on LightGBM crowd-forecasting repos, found no better base ([[2026-12-11-lightgbm-crowd-repos]]). We pin PedNStream to `4a85236`, the `od-tracking` commit that the author's own workshop uses. On our laptop it ran 3× faster than `main` (Delft example 18 s vs 56 s). The workshop shows destination shares changing over time and arrivals per gate. Still to check at kick-off: copying the state.
- **Update (2026-12-11 night, M1 confirmed):** keep PedNStream at `4a85236`, **with a queue walkway at each entrance**. PedNStream drops arrivals that don't fit into an entrance's first walkway, so each entrance becomes: outside node → queue walkway (about 120 m × 6 m, holding about 4,300 people) → gate link whose width sets the scanning rate → inside. "Turned away" must be 0 on the busiest night. The same rule applies to people leaving venues: our layer keeps in the venue's stock anyone who doesn't fit onto the walkway. The full pinned stack (Python 3.12.8, Node 26.4) was installed and tested together on 2026-12-11. [[PLAN (WIP)]] now holds the phases and the step-by-step build guide.

## D-008: Focus on proactive hotspot prevention

- **Date:** 2026-12-06 · **Status:** decided
- **Context:** the team wants the AI to act before hotspots form, with subtle, entertaining fixes, rather than only advising on layout before and after events.
- **Decision:** CROWD PILOT predicts hotspots 10 to 30 minutes ahead and recommends fixes from a pre-agreed playbook (partner-stand soft-drink offers, surprise sets, flash mobs, artist meet-and-greets, live screens), each tested in the twin first. The event team approves every recommendation. The AI core is a forecaster plus an RL agent trained on thousands of simulated nights. Layout and schedule advice (the planning mode in D-002) becomes a by-product: pre-event insights. The application text is NIBIRU-only ([[goal-nibiru-crowd-twin#Application text (final)]]).
- **Why:** it is more novel than layout planning, it suits the jury (sponsors, artists, fan experience) and it plays to the team's RL strength.
- **Consequences:** live RL moves from stretch to core; the zone model becomes the training engine (D-007). Summary in [[overview]], plan in [[PLAN (WIP)]].

## D-009: AI core is a LightGBM hotspot forecaster

- **Date:** 2026-12-11 · **Status:** decided by M1; the team confirms at the Phase 0 call
- **Context:** the goal now asks for live hotspot forecasts on an unseen simulated night, solutions picked from a knowledge base the team writes (`solutionCrowdSpread.md`), and offline layout tips. A review of 33 papers ([[2026-12-11-algorithm-literature-review]]) scored three candidates: gradient-boosted trees 3.95, twin roll-outs 3.80, spatio-temporal graph network 3.70.
- **Decision:**
  - **Core:** LightGBM, one model per horizon (+10, +20 and +30 min), with calibrated intervals (conformalised quantile regression) giving P(amber), and SHAP reasons.
  - **Partner:** twin roll-outs test each candidate solution, with and without it, and join the forecast as an ensemble.
  - **Challenger:** a spatio-temporal graph network, only if the core is on track at H8.
  - **Solutions:** rules match each alert to entries in the knowledge base, and roll-outs rank them. An LLM may write the card text, with every number checked.
  - **Layout:** simulated variants, then a stand-in model and an optimiser; the top 3 are confirmed in the twin.
  - **RL:** a stretch goal (learning which solution works best).
- **Why:** it has the best evidence on real event data (SAIL2025, Scheveningen), trains in minutes on a laptop and can be explained to managers. Roll-outs add physics and test solutions. The review's three findings are built into the evaluation protocol in [[PLAN (WIP)]].
- **Consequences:** this replaces D-008's "forecaster + RL agent" core. [[PLAN (WIP)]] is rewritten in phases, with proposed owners. The AI table in [[overview]] is out of date until revised. MaskablePPO work moves to stretch. Satellite imagery is ruled out as a data source. CCTV comes only in a pilot after a win ([[2026-12-11-cctv-pilot]]).

## D-010: No weather; nights from a randomised schedule template

- **Date:** 2026-12-12, 10:20 · **Status:** decided by M1 during Phase 0
- **Context:** the build started at 10:00. One colleague works on data generation on the 2D map: the artist line-up, the stages, the crowds and other factors, set up as a one-night schedule template. Weather would add a scenario axis that nobody has time to model or calibrate.
- **Decision:**
  - **No weather** in the twin, the night table (`rain` and `temp_c` removed), `nights.csv` (`rain_start` and `temp_c` removed), the range table or the features.
  - **Nights come from one schedule template**, randomised with a seed per night into 500 different nights (line-up order and stages, set times, impact factors, attendance, arrivals, behaviour).
  - **Each artist has an impact factor:** how many people find the act interesting and queue for its stage. The night table carries it as `act_impact` (renamed from `act_pop`); any per-night variation in how strongly people actually respond is a `hidden_*` setting.
  - **Work split:** M1's laptop works only on the LightGBM forecaster; the colleagues cover [[solutionCrowdSpread]] and every map task.
- **Why:** less to build and calibrate in 24 h. The line-up already drives most of the crowd movement at a festival, and the forecaster still meets very different nights.
- **Consequences:** [[PLAN (WIP)]] has a new Reference section, "Night schedule template", and updated contracts, range table, features and evaluation protocol. [[lightgbm-flowcharts]] is updated. `ml/data.py` follows the new columns. Weather scenarios in the old idea notes ([[idea-C-crowd-pilot-expanded]]) are out of scope.
## D-011: Seven movability classes for buildings on the 2D map

- **Date:** 2026-12-12, about 10:30 · **Status:** decided by the team (M3 classifies, M1 integrated it into the plan)
- **Context:** M3 is drawing the 2D map of NIBIRU. The layout search and the solution cards need to know what can be moved and at what cost. Anything can move, but the stages and entrances are infrastructure that is already built.
- **Decision:** every building, tent or stand gets one class in `contracts/buildings.csv`, from 1 (least likely, hardest to move) to 7 (easiest):
  1. stages and entrance gates;
  2. safety (medical tents, police, firefighters, etc.);
  3. food shops;
  4. shops;
  5. WC;
  6. fun and sport;
  7. other.
- **Rules:** class 1 is fixed in the layout search and appears only as a separate "infrastructure option"; class 2 moves only if emergency access stays clear, and never during a night; classes 3 to 7 are movable. Move effort = Σ (8 − class) × metres moved, a third objective next to people-minutes above amber and walking distance. Cards never move class 1 or 2 during a night.
- **Why:** layout tips must be ones the organisers would actually carry out, and the cost of a tip should show next to its effect.
- **Consequences:** [[PLAN (WIP)]] gains the `buildings.csv` contract and a "Building classes" section; steps 0.7, 1.7, 4.4 and 4.5, the zone types, the layout variants, the matcher and the layout search are updated. The forecaster does not use the classes.
## D-012: M1's laptop is the core machine; the pipeline is built on stand-in data first

- **Date:** 2026-12-12, 10:50 · **Status:** decided by M1
- **Context:** the colleagues make the inputs: M2 the nights (first night 13:00, 100 nights 16:00, 500 about 19:00), M3 the map contracts. The 18:00 go/no-go needs a working pipeline the moment real data lands.
- **Decision:**
  - This laptop trains, evaluates and interprets for the whole project and receives every delivery. Its plan up to "ready to receive the data" is [[plan-core-machine]]; the handover and the changes from the workshop to our scenario are in [[workshop-to-nibiru]].
  - The pipeline is built, tested and timed on stand-in nights from `ml/standin.py`, written in the contract format. They live in `HACK_DATA\standin\`, every chart made from them is stamped STAND-IN, and none of their numbers goes into the pitch.
  - Every delivery passes an intake check (`scripts/check_data.py`), and M2 gets a data-quality report within 15 min.
- **Why:** nothing waits for the twin; real data then needs only two commands; data problems reach M2 early.
- **Consequences:** M1's steps 1.4 to 2.7 of [[PLAN (WIP)]] run earlier, on stand-in data. Open question: who builds the matcher and the cards (default: M1 after 17:00). PedNStream alone was measured on this laptop: about 15 s per 9.5 h night, so 500 nights in about 25 to 40 min, which means this machine can also generate the nights.

## D-013: Copy PedNStream and its workshop into the repo and modify them directly

- **Date:** 2026-12-12, 11:00 · **Status:** decided by M1
- **Context:** the plan said to wrap or subclass PedNStream rather than edit it, and to use the workshop only for its setup check. Reading the code showed changes that are much simpler inside it: origins drop arrivals that don't fit, destinations take people without limit, and the workshop's `make_network()` rejects venue nodes ([[workshop-to-nibiru]]).
- **Decision:**
  - Copy both repos at the tested commits into `third_party/pednstream/` and `third_party/pednstream-workshop/`, leaving out a 9.6 MB GIF and 5.2 MB of Melbourne data.
  - Install both editable from `requirements.txt` (`-e ./third_party/...`), so edits take effect without reinstalling. The workshop's own dependency now points at our copy (change W1).
  - Mark every edit `Hackstage change <id>` and log it in `third_party/README.md`, with the licences, the left-out files, the tests and how to compare with upstream.
- **Licences:** PedNStream is MIT (its LICENSE is kept). The workshop declares MIT in `pyproject.toml` but has no LICENSE file: fine for the hackathon with credit; ask the author before any product use.
- **Checks (11:00, before any change to PedNStream):** setup check passed; our 16 tests pass; PedNStream's own suite gives 62 passed, 1 error (needs `pytest-mock`); two of its test files are Mac- or dashboard-only.
- **Consequences:** replaces "wrap or subclass rather than edit" in [[PLAN (WIP)]]. A root `pytest.ini` keeps `python -m pytest -q` to our tests. Teammates rerun `pip install -r requirements.txt` after pulling. Our own code stays in `twin/` and `ml/`.

## D-014: About 100 nights for training, validation and testing

- **Date:** 2026-12-12, 11:40 · **Status:** decided by M1
- **Context:** the plan assumed 500 nights (D-010; [[PLAN (WIP)]] 2.3 and 4.1). A NIBIRU-sized night with venues as origins and destinations takes 262 s on M1's laptop (182 OD pairs; [[plan-core-machine]]). The build runs overnight, so the core machine doesn't need today's clock targets.
- **Decision:**
  - About **100 nights** in total, split by night 70/15/15 (about 70 for training, 15 for validation, 15 for testing), plus the sealed demo night and the stress night.
  - The 5 seeds use 5 different splits; results are reported as the mean and range.
  - M1's plan ([[plan-core-machine]]) lists its steps in order with rough durations instead of clock times. Next: E1, the network builder for venues.
- **Why:** 100 nights give about 1.3 M rows (about 25 zones × 525 minutes a night), plenty for LightGBM with about 45 features. At the current speed they take about 1.5 h on this laptop's 8 workers (2.2 h on 4), so the engine speed-up becomes optional.
- **Consequences:**
  - [[PLAN (WIP)]]: 2.3, Phase 4, 4.1, the evaluation protocol, the night schedule template and the forecaster's row count now say about 100 nights.
  - The engine speed-up (E5 in [[plan-core-machine]]) is optional: worth it if M2 re-generates the nights several times, or if roll-outs or the layout search are too slow.
  - With about 15 test nights, check that they hold enough amber episodes for the metrics (C3's quality report counts them); if not, generate more nights.

## D-015: Training nights from PedNStream, on the final map

- **Date:** 2026-12-12, 16:00 (M1; M2 to confirm)
- **Context:** M2's terminal generated 500 nights with its own minute-by-minute zone model (`twin/zone_model.py`), not with PedNStream (handover at 15:45). The plan allows a zone model only as the fallback if PedNStream couldn't run our network by 13:00; it does, with the engine changes of track E ([[engine-for-the-twin]]). In the zone model walkways never reach amber, so bottlenecks and gate queues can't become hotspots, gate and route fixes (S07 to S09) can't be tested, and roll-outs need a save and resume that doesn't exist yet.
- **Options:** (A) train on the zone-model nights; (B) PedNStream nights, driven by M2's template, randomiser and choice model through `run(on_step=)`; (C) B, with M1 building track C on the zone-model nights until B's nights land.
- **Decision:** C. The final map is `hackstage-brain/05-Tech/nibiru-map/` (59 points, 79 walkways, 30 zones, scale 0.375 m per pixel), with identical copies in `contracts/`. 100 nights plus the demo and stress nights (D-014); the split comes from `ml.data.split_ids` and `params.txt`.
- **Why:** walkway and gate crowding are part of what CROWD PILOT must forecast and fix; PedNStream already handles entrance queues, service rates, a per-step hook, roll-outs by copying and the junction fix (P7). Measured on the final map: 90 minutes take 5 to 24 s, so a night is about 35 s to 2.5 min and 100 nights fit in well under an hour on 4 to 8 workers.
- **Consequences:** M2 adds `twin/night.py` on PedNStream, keeps the zone model as a labelled fallback, and regenerates 100 nights; the night table's format stays the same, so `ml/` needs no change. M1 starts track C on the zone-model nights (labelled as such) and retrains when the PedNStream nights land.

## D-016: Crowds meeting head-on share each walkway end; the engine is fixed on M1's machine, and M2 generates after M1's green light

- **Date:** 2026-12-12, about 17:45 (M1); P8 and P9 built and checked by 19:30
- **Context:** with 90,000 to 100,000 people a night, M2's PedNStream nights (`36dd4d4`) froze on every test night: 32,700 to 62,600 people on walkways at 03:30. M1 reproduced the cause in the engine: the way into a walkway gets its room minus everyone who wants out at that end, and the smoothing keeps the 0, so where two crowds meet head-on both ways in lock for good. M2's machine drafted a fix (reserve 30% of each walkway for the other direction) while M1's machine tested rules, so both machines were working on the same problem. M2's conservation check also failed (20 to 71 people a night) because PedNStream stored departures and OD weights as whole numbers.
- **Options:** (A) M2's 30% reservation; (B) a 50% reservation; (C) share each walkway end between the two directions in proportion to demand; (D) leave the engine as it is.
- **Decision:** C as opt-in P8 `simulation.share_walkway_ends` (on in `params.txt`), plus P9 (decimal departures and OD weights), both built, tested and pushed from M1's machine, which owns `third_party/`. M2's machine doesn't patch the engine; it updates the twin (map adapter for the new Arena, a frozen-walkway measure) and runs the 100 nights only after M1 has merged M2's branch in a scratch folder, checked 8 nights and given the green light.
- **Why:** on M2's 8 test nights (SIMULATED), A still left 13,000 to 40,000 people stuck on 6 of 8 nights; B cleared them (37 to 206 left walking at 03:30) but lets more people through an end than its width carries; C cleared them (41 to 147, all still walking) without exceeding the width, and leaves one-way traffic exactly as upstream. With P9, M2's residual fell under 0.001 people. One owner per folder stops the two machines from fixing the same code twice.
- **Consequences:**
  - `third_party/README.md` logs P8 and P9; 6 new tests, 125 in total pass; PedNStream's own suite unchanged.
  - M2 drops the reservation patch and the `astype(float)` workaround, which P9 makes unnecessary.
  - Data generation waits for the checklist in [[plan-core-machine#Green light for the 100 nights (D-016)]].

## D-017: Hotspot focus on circulation, not stage audiences

- **Date:** 2026-12-12, 17:45 · **Status:** decided by M2; M1 (alert rule) and M3 (map colours) to confirm
- **Context:** during a headliner the main stages (Nibiru Arena, Central Stage, Berăria Nibiru) are full by design. A dense, standing, managed audience is the show, not the risk. Crowd-safety risk sits on circulation routes: bottlenecks, two-way flows on one walkway, the exit wave when a set ends, gate surges, queues spilling onto walkways. The engine's counterflow deadlock (Arena leavers against arrivals on the Arena approach) is exactly this case.
- **Decision:**
  - Stages: forecast their density as before; alert only above their safe limit (red, or full) or when the queue at their door spills onto walkways.
  - Walkways and junctions: the main alert target, amber 4 and red 5 people/m² on the walkway itself (needs the `walk_density` column, proposed to M1 and M3).
  - Gates: queue and density at the arrival peak and at closing. Toilets and food: waiting time and queues that spill onto walkways.
  - The key moments: a headliner starting (inflow), a headliner ending (exit wave), one stage ending while another starts (crossing crowds). Demo cards: one-way in/out lanes or extra exits on the Arena approach (S08, S09), delaying the next act (S10), more gate lanes or a hold at a gate surge (S07).
- **Why:** the stage crowd is wanted; the dangerous crowding is on the paths in between, and that is where a 10 to 30 min warning and a small fix change the outcome.
- **Consequences:** the forecaster stays the same; M1's alert step (C7) applies the rule by zone type. Walkways must be able to show crowding: engine fix P8 (no permanent counterflow deadlock) and `walk_density`. Roll-outs and cards focus on set changes. No stage hotspots are forced: headliners fill the stages through their impact factors.

## D-018: Realistic nights up to 50,000 people; 90-100k only as a labelled scenario

- **Date:** 2026-12-12, 17:45 · **Status:** decided by M2; M1 to confirm the training set
- **Context:** the range table had 34k to 46k (D-010). The team wants busy nights up to 50k. A 90k to 100k test showed the map's stages overfull every night (Central Stage red 93% of nights, about 9 amber zones a night), so hotspots become certain.
- **Decision:** realistic attendance 34,000 to 50,000, mean 42,000 (public figure), sd 4,000; stress night 55,000. The 90k to 100k nights stay a separate scenario (`--scenario high_attendance`, `HACK_DATA/scenario_100k/`), labelled everywhere and never mixed into training.
- **Check (zone model, 100 nights, in memory):** 34,650 to 49,547 people (median 41,357; 9 nights above 46k); nobody left queueing at 03:30; Central Stage amber on 91% of nights and red on 43%, Arena amber 50% and red 4%, median 2 amber zones a night. Stress night: a 23,427-person gate queue, everyone in by 03:20.
- **Consequences:** the primary dataset is 100 realistic PedNStream nights in this range (after P8). The 500 zone-model nights on disk used 34k to 46k and stay a labelled fallback. PLAN's range table (D-010) still says 34k to 46k: M1 to update it to 34k to 50k (M1's file, not edited by M2).

## D-019: Hotspots outside the stage areas; walk_density and wait_min in the night table

- **Date:** 2026-12-12, 21:06 · **Status:** decided by M1; the wait thresholds are a proposal to confirm
- **Context:** M1's rule: people stand shoulder to shoulder in front of a stage by design, so stage areas are never hotspots; walkways, WCs, the food court, entrances and fun zones are. Stages empty between sets (Arena about 9,800 people in a set, about 1,400 in the gap), so walkways crowd at set changes. A zone's density averages over all its walkways, so a jam on one walkway in a large walkway zone never reached amber: M2's 100 nights held 39 non-stage amber episodes and none on walkways or WCs, where queues stand on the access walkway.
- **Decision:** two optional columns after the contract columns (`ml.data.OPTIONAL_COLUMNS`), written by `twin/night.py`. `walk_density` is the people per m2 on the zone's densest single walkway, both directions together, and never below the zone's density. `wait_min` is the expected wait in minutes: gates = gate queue / scan rate, venues (stages, bars, food, WCs, fun) = queue / service rate, walkways 0. Hotspot rule for `ml/`: stage zones are excluded; walkway zones are amber at `walk_density` 4 and red at 5; the other zones are amber at density 4 or `wait_min` 10, red at density 5 or `wait_min` 20 (wait thresholds to confirm).
- **Check (4 full ordinary nights on this laptop, SIMULATED, scratch only):** single-walkway amber episodes 4, 1, 6 and 1 where the zone densities showed none (peaks 4.8 to 5.1; Planet walk, Berăria approach, Arena approach, North promenade, West promenade); longest waits WCs 4.0 to 6.5 min, food 5.3 to 6.2, gates 0 to 2.1; nothing frozen.
- **Consequences:** M2's delivered nights lack the columns, so the 100 nights are regenerated on M1's laptop (pinned to the performance cores), which also gives the exact nights that roll-outs need. The zone model still writes only the contract columns. `check_data` checks the new columns when they are there (no gaps, not negative, `walk_density` not below density) and reports walkway episodes and longest waits. With amber at 10 min, few nights will hold wait hotspots: WCs and food peak around 6 min on the 4 nights checked.
- **Thresholds (23:10):** 10 and 20 min, M1's choice among 5/10 (717 episodes: North food court and the WCs nearly every night), 8/15 (342) and 10/20 (325) on the 100 new nights.
- **In `ml/` (23:10):** `ml/hotspots.py` computes the level, the highest of `walk_density`, density and the wait on the density scale (0 → 0, 10 min → 4, 20 min → 5, linear). Entrance zones also hold walkway links, the gate approaches, so their `walk_density` counts too. Stage zones get no rows; their crowds still feed the neighbour and Arena features. Labels, `amber_soon`, `amber_recent`, the history features, persistence, the threshold alarm, the episodes and the metrics all use the level. `train_eval` runs a preflight before fitting and stops on any leak or gap; `--check` runs it alone. On the 102 nights: 25 scored zones, 1,338,750 rows, 36 features, and 51, 33, 46, 46 and 53 test episodes for split seeds 0 to 4.

## D-020: All the data to GitHub for the organisers, on its own branch

- **Date:** 2026-12-13, 03:20 · **Status:** decided by M1
- **Context:** the organisers want everything. CLAUDE.md rule 4 keeps data, media and weights out of git and out of OneDrive, so the code branches stay light.
- **Decision:** a snapshot of HACK_DATA goes to the private repo as the orphan branch `data` (767 files, about 147 MB compressed): `nights/`, both `nights_replaced_*`, `inbox/`, `runs/` with the models and charts, `replays/`, the map tracing in `map/`, `check_setup.py`, and the presentation recording as `media/`. Its `README.md` is the data card, labelled SIMULATED. It was built in a temporary repo outside OneDrive, so nothing was copied into the repo folder and `Stefan` and `main` are unchanged.
- **Left out:** `sealed/` (the hidden settings of demo night 101 and stress night 102, until the final demos are over) and `map/source/` (the organisers' official map and a road reference image). M1 decides whether they go too. Machine state stays local: `.claude/settings.local.json`, `.vscode/`, `.cache/`, the Obsidian workspace and the logs.
- **Consequences:** a plain `git pull` downloads the branch once (about 150 MB); `git pull origin Stefan` fetches only `Stefan`. The data on GitHub is a snapshot: HACK_DATA stays the working copy, and a later change needs a new commit on `data`.

## D-021: The demo night is unseen; 5 models vote

- **Date:** 2026-12-13, 03:40 · **Status:** decided by M1
- **Context:** the dashboard needs a night with forecasts and alerts. A night the model trained on would overstate it. The 5-split run (`20261212-234738_seeds`) has five models, one per split, each with its own alert threshold.
- **Decision:** the demo plays night 101, split `demo`, which is in no training, validation or test split of any of the 5 models and whose settings stay sealed. `scripts/build_demo.py` runs it again from its sealed seed (identical to the stored table: largest difference 0), builds its features (checked: changing the night after minute 300 leaves every earlier feature unchanged) and forecasts +10/+20/+30 min with all 5 models. The forecast is their mean; the band is their lowest to highest. An alert fires when 3 or more of the 5 reach their own threshold (`ml.alerts.fire`'s rules); P(amber) is the share of models voting. The ETA is the first horizon whose mean forecast reaches amber, else the first that reaches the models' mean threshold (`eta_basis` says which).
- **Result (SIMULATED, one night):** 3 hotspots; 1 alert, Arena approach at 00:48, 4 of 5 votes, warned 30 min ahead of the 01:18 hotspot; no false alert; Berăria approach (01:38) and Bar promenade (01:17) missed (best mean forecasts 1.9 and 3.2 against amber 4). Any vote rule from 2 to 4 of 5 gives the same alerts. One night is an example, not a measurement: the 5-split numbers are in [[EXP-01-hotspot-forecaster-v1]].
- **Consequences:** `app/public/replays/demo.json` (1.2 MB) carries per minute `level`, `wait`, `link_people` and `fc`, plus `alerts[]` with their outcome and `hotspots[]` with the warning each got. `ml/playbook.py` writes `app/public/data/recommendations.json` from the 100 ordinary nights, with no effect numbers (`tested_in_twin: false`) until roll-outs exist.

