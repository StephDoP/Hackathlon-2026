---
tags: [sprint, checklist, execution]
type: checklist
date: 2026-12-12
---

# CROWD PILOT: execution checklist (M2's laptop, from 20:15)

One small task at a time: implement → test → verify → update this file → next. Statuses: **[DONE]** implemented and verified · **[IN PROGRESS]** · **[PENDING]** · **[BLOCKED]** needs a decision or outside input. Everything the twin produces is SIMULATED.

**Ground rules (decided by M2, 12 Dec 20:15):**
- `third_party/` (the engine) isn't edited here (M1's rule, D-016); `contracts/` changes only with the team.
- New work goes into new files where possible; existing `ml/` files are run, not rewritten.
- The dashboard is M3's (built on M3's laptop, not pushed yet); this laptop does the dataset and the LightGBM training first (user, 20:18).
- Status **[M3]**: done by M3, not on this laptop.
- Nothing is committed or pushed without the user's OK.

**Decisions needed from the user (do not block the tasks before them):**
1. T08: numbers for the demo fixes (set-up minutes and effect), because `solutionCrowdSpread.md` still has `?` and values are never invented.
2. T16: walkway hotspots need a `walk_density` column (a contract change for the team).
3. T19: when to commit, push and merge into `main`.

## Roadmap

| # | Status | Task | Why | Files | Done when (outcome and check) | Needs |
|---|---|---|---|---|---|---|
| **Data** |||||||
| T01 | [DONE] | Generate the 100 PedNStream nights + demo + stress | Training data for the forecaster | `scripts/make_nights.py` → `~/hack-data/nights/` | 102 tables; `quality.csv`: frozen -1 and residual < 1 on every night; `check_data` FORMAT PASS (without `--accept`) | — |
| T02 | [DONE] | Zip the delivery without `sealed/` | M1 trains on the core machine | `~/Desktop/crowdpilot_nights_100.zip` | `unzip -l`: 102 tables + csv files, no `sealed/` | T01 |
| **Forecaster on the real data** |||||||
| T03 | [IN PROGRESS] | `train_eval --quick` on the new nights (go/no-go, milestone B1) | Proves the data → model path end to end; gives the first numbers | `scripts/train_eval.py` (run as is) | Run folder with metrics; LightGBM against persistence and the threshold alarm | T01 |
| T04 | [PENDING] | Score one night with the trained model: alerts with their lead time | The demo night needs its alerts | new `ml/live.py` (or a script) | Demo night: alerts listed with zone, time, forecast; checked against its amber episodes | T03 |
| **Roll-outs in the twin** |||||||
| T05 | [DONE] | Snapshot a night at minute t and continue it (network, behaviour, random state) | Every "with vs without" starts from a snapshot | new `twin/rollout.py`, `tests/test_m2_rollout.py` | Continuing without a fix matches the night itself (within 1%); two branches identical | — |
| T06 | [DONE] | Compare branches: people over the amber limit (whole site), peak, minutes at amber, new hotspots | The card's numbers | `twin/rollout.py` | Unit test on hand-made arrays; a branch with no fix shows no difference | T05 |
| T07 | [IN PROGRESS] | Fixes as changes in the twin: deals for attendees DONE (`twin/deals.py`); organiser fixes (gate lanes, wider exits, delay a set) PENDING | The "tested in the twin" part of a card | new `twin/solutions.py`, tests | Each fix changes the network or behaviour as intended; extra Arena exits lower the Arena approach's peak on an exit-wave night | T05, T06 |
| T08 | [BLOCKED] | `contracts/kb.csv`: values for the demo fixes (deals: proposed in `twin/deals.csv`, appeal tested at 3 levels, set-up shown as "start by"; no longer blocks the demo) | The matcher reads it; values must come from the team | `contracts/kb.csv`, `solutionCrowdSpread.md` | Every demo row has set-up minutes, cap and expected pull | user decision 1 |
| **Matcher and cards** |||||||
| T09 | [DONE] | Matcher for deals: spot, timing and audience per hotspot (`twin/deals.py`: spot, possible, audience) | Picks what to test | new `ml/kb.py`, tests | Unit tests on hand-made alerts and rows | T08 |
| T10 | [IN PROGRESS] | Card: roll out each candidate, rank by worst case over the appeal levels, write the card (`scripts/deal_cards.py`) | The product's output | new `ml/cards.py` or `twin/`, tests | Card for the demo night's first alert, with numbers from T06 | T04, T07, T09 |
| **Demo replay and dashboard** |||||||
| T11 | [PENDING] | Replay file for the demo night: zone shapes, density per minute, alerts, cards, with/without series | What the dashboard plays | new `scripts/build_demo.py` → `app/public/replays/demo.json` | Schema check; loads in Python and in the page | T04, T10 |
| T12 | [M3] | Dashboard v1: the map coloured by density, play/pause, time slider, SIMULATED label | Demo moment 1 | `app/` (M3's laptop, not pushed yet) | — | user, 20:18: M3 has built it; not done here |
| T13 | [M3] | Dashboard v2: alerts on the timeline, card panel, with vs without side by side | Demo moments 2 to 4 | `app/` (M3) | — | as T12 |
| T14 | [PENDING] | Full evaluation, 5 seeds (numbers frozen) | Demo moment 5 (proof) | `scripts/train_eval.py --seeds 0 1 2 3 4` | Report with baselines, SIMULATED | T03 |
| T15 | [M3] | Dashboard proof panel | Demo moment 5 | `app/` (M3) | Numbers from T14 in M3's page | T14 |
| T20 | [IN PROGRESS] | Deal dataset: every hotspot of nights 1-100 × 8 deals × 3 appeal levels, replayed in the twin | Data for the recommender and its proof | `scripts/make_deal_rollouts.py` → `HACK_DATA/deals/rollouts.parquet` | ~10k rows; two replays of a snapshot identical; noise per hotspot recorded | T05, T06 |
| T21 | [PENDING] | Evaluate the recommender on the test nights: learned (LightGBM) vs nothing, random, fixed deal, hindsight | Proof that the recommendations help, with baselines | `twin/recommend.py`, `scripts/eval_deals.py` → `HACK_DATA/deals/report.md` | Report with bootstrap intervals and 5 seeds, SIMULATED | T20 |
| T16 | [BLOCKED] | Walkway hotspots visible (`walk_density`) | D-017: walkways are where the risk is; today the zone density hides them | contract + `twin/night.py` + `ml/` | Walkway amber episodes in the intake report | user decision 2 |
| **Documentation and hand-over** |||||||
| T17 | [PENDING] | Data card for the PedNStream nights | Label and explain the data | `05-Tech/data/m2-simulated-nights.md` | Matches `generation.json` and `quality.csv` | T01 |
| T18 | [PENDING] | Handover note and README: how to run the demo | Anyone can run it | `09-Sprint/m2-handover.md`, `README.md` | Commands tested from a clean shell | T13 |
| T19 | [BLOCKED] | Commit, push, merge into `main` | The team builds on one branch | git | — | user decision 3 |

Optional if time allows: P(amber) and SHAP reasons (M1's C8, C9) for the card's "82% likely, why"; the stress night's response sweep.

## Log

<!-- one entry per finished task: what changed, files, tests, result, what remains -->

### T01 · 100 PedNStream nights · [DONE] 20:20
- **Changed:** generated `~/hack-data/nights/` (102 night tables, `nights.csv`, `lineups.csv`, `arrivals.parquet`, `quality.csv`, `generation.json`) and `~/hack-data/sealed/` (demo and stress settings). No code changed. Commit `c4ecf53`, base seed 0, 4 workers, 16.7 min (40 s a night).
- **Tests:** `quality.csv` on all 102 nights: frozen walkway -1 on every night, max residual 0.0003 people, longest standstill 9 min (median 2), 14 to 64 people on walkways at 03:30. Attendance 34,650 to 49,547 (median 41,357); demo 37,618; stress 55,000. `python -m scripts.check_data ~/hack-data/nights` (without `--accept`): **FORMAT PASS** (1,744,200 rows).
- **Result:** passed. Intake report: 434 amber episodes (median 4 a night, no calm night); test nights per split seed 55 to 74 (enough, at least 20). Amber at venues, the music spot, food and gates; **never on walkways or toilets** (T16).
- **Remains:** T02 (zip), T03 (training).

### T02 · Delivery zip · [DONE] 20:24
- **Changed:** `~/Desktop/crowdpilot_nights_100.zip` (13 MB): the folder `nights/` with 102 night tables, `nights.csv`, `lineups.csv`, `arrivals.parquet`, `quality.csv`, `quality_report.md`, `generation.json`. Not in git (CLAUDE.md rule 4).
- **Tests:** `unzip -t`: no errors; 109 entries, 102 night tables, 0 `sealed` entries; demo night 101 in `nights.csv`: seed -1 and all 12 `hidden_*` columns blank.
- **Result:** passed. `~/hack-data/sealed/` stays on this laptop.
- **Remains:** T03 on the stronger laptop (user, 20:22): copy the zip there, then `check_data --accept --overwrite` and `train_eval --quick`.

### T05, T06, T09 · Roll-outs and deals in the twin · [DONE] 13 Dec 01:20
- **Changed:** new `twin/rollout.py` (night_scenario rebuilds a stored night exactly; snapshots; replay with or without a change, optional common random seed; measures and compare), `twin/deals.py` + `twin/deals.csv` (8 deals proposed by M2: jersey drop, artist signing, front-pit pass, secret set, sponsor drinks, charging lounge, crowd photo, outro), `twin/night.py` (deal hooks: a "go" deal adds `appeal` minutes of walking to its spot in the choice model; a "stay" deal shifts the leaving chance; nothing changes without deals). Tests `tests/test_m2_rollout.py`.
- **Tests:** 12 passed (5 new, 7 night tests). Nights 1 and 101 regenerated after the change: identical to the stored tables. Two replays of one snapshot identical.
- **Result:** measure changed from "people in zones at amber" (±15,000 people-min by chance, because a 9,000-person zone flips at 4.0/m2) to "people over the amber limit" (±1,000). Finding: a stay deal that works too well backfires (holds the crowd, lets it go into the peak), so the ranking uses the worst case over the three appeal levels.
- **Remains:** T20 dataset, T21 evaluation, T10 cards for the demo night, organiser fixes (T07).
