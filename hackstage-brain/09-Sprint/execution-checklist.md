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
| T04 | [DONE] | Score one night with the trained model: alerts with their lead time | The demo night needs its alerts | new `ml/live.py` (or a script) | Demo night: alerts listed with zone, time, forecast; checked against its amber episodes | T03 |
| **Roll-outs in the twin** |||||||
| T05 | [DONE] | Snapshot a night at minute t and continue it (network, behaviour, random state) | Every "with vs without" starts from a snapshot | new `twin/rollout.py`, `tests/test_m2_rollout.py` | Continuing without a fix matches the night itself (within 1%); two branches identical | — |
| T06 | [DONE] | Compare branches: people over the amber limit (whole site), peak, minutes at amber, new hotspots | The card's numbers | `twin/rollout.py` | Unit test on hand-made arrays; a branch with no fix shows no difference | T05 |
| T07 | [IN PROGRESS] | Fixes as changes in the twin: deals for attendees DONE (`twin/deals.py`); organiser fixes (gate lanes, wider exits, delay a set) PENDING | The "tested in the twin" part of a card | new `twin/solutions.py`, tests | Each fix changes the network or behaviour as intended; extra Arena exits lower the Arena approach's peak on an exit-wave night | T05, T06 |
| T08 | [BLOCKED] | `contracts/kb.csv`: values for the demo fixes (deals: proposed in `twin/deals.csv`, appeal tested at 3 levels, set-up shown as "start by"; no longer blocks the demo) | The matcher reads it; values must come from the team | `contracts/kb.csv`, `solutionCrowdSpread.md` | Every demo row has set-up minutes, cap and expected pull | user decision 1 |
| **Matcher and cards** |||||||
| T09 | [DONE] | Matcher: knowledge-base rows per hotspot by the plan's rule (zone type or a neighbour's, level, set-up): `twin/solutions.py` candidates (M2) and `ml/playbook.py` (M1); deal spots, timing and audience in `twin/deals.py` | Picks what to test | `twin/solutions.py`, `ml/playbook.py`, `twin/deals.py` | Matcher checked on the recurring zones; tests | T08 |
| T10 | [IN PROGRESS] | Card: roll out each candidate, rank by worst case over the appeal levels, write the card (`scripts/deal_cards.py`); pre-event plans A/B in `app/public/data/recommendations.json` (R9) | The product's output | `scripts/deal_cards.py`, `scripts/build_playbook.py` | Card for the demo night's first alert, with numbers from T06 | T04, T07, T09 |
| **Demo replay and dashboard** |||||||
| T11 | [IN PROGRESS] | Replay file for the demo night: zone shapes, density per minute, alerts, cards, with/without series | What the dashboard plays | new `scripts/build_demo.py` → `app/public/replays/demo.json` | Schema check; loads in Python and in the page | T04, T10 |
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

## Roadmap R (assessment 13 Dec 03:45): dataset → forecaster → pre-event recommendations

| # | Status | Task |
|---|---|---|
| R1 | [DONE] | M1's D-019 nights and official run from branch `data` |
| R2 | [DONE] | Mac rebuilds of M1's nights: close, not bit-identical |
| R4 | [DONE] | Hotspot pattern catalogue |
| R5 | [DONE] | Effect measure on the D-019 level |
| R6a-b, R8 | [DONE] | S01 pull, S02 info in the twin; Python matcher |
| R9 | [DONE] | Pre-event nudge plan → `app/public/data/recommendations.json` (rule-based; not yet tested in the twin) |
| R6c, R7 | [PENDING] | S04/S05 gates; deals as boosters |

### R1 · M1's data on this Mac · [DONE] 03:45
- **Changed:** `git archive origin/data nights runs/20261212-234738_seeds` → `~/hack-data/inbox/m1_data/`; `check_data --accept --overwrite` (old nights moved to `~/hack-data/nights_replaced_20261213-034429/`); run folder → `~/hack-data/runs/20261212-234738_seeds/`.
- **Tests:** FORMAT PASS (102 nights, 1,744,200 rows); 325 D-019 episodes (walkways 268, gates 24, food 18, WCs 11, fun 4); test episodes per split seed [51, 33, 46, 46, 53]: the same as M1's report. `fired_alerts.csv`: 731 alerts.

### R2 · Mac rebuilds of M1's nights · [DONE] 03:55
- **Changed:** `twin/rollout.py` compares the zones file and template whatever the line endings (M1's Windows checkout hashed them with CRLF; content identical).
- **Tests:** nights 1, 57, 101 rebuilt here: not bit-identical (first difference at minute 6, 61, 39; up to 415 / 236 / 1,876 people in one zone-minute), but 10 of 12 D-019 hotspots reappear in the same zone within 1 min with nearly the same peak; the 2 missing were borderline (4.05, 4.99).
- **Result:** roll-out effects are measured against a Mac replay (consistent); pattern counts come from M1's nights; only hotspots that also appear in the Mac replay are tested.

### R4 · Hotspot pattern catalogue · [DONE] 04:00
- **Changed:** new `scripts/hotspot_patterns.py` → `HACK_DATA/recs/patterns.csv`, `patterns.json`, `pattern_episodes.csv` (episodes of a zone within 45 min of each other, pooled over nights, form a pattern; driver at the peak; the set ending 0-30 min before, from the public line-up).
- **Tests:** 325 episodes, types and nights per zone equal `check_data` (Z16 63, Z27 36, Z15 34, Z23 31, Z18 20); every episode in one pattern.
- **Result:** 26 patterns, 16 recurring (5+ nights). After the Arena headliner ends, walkways jam 18-25 min later (01:05-01:15): Berăria approach 52 nights (red), Planet walk 34, West promenade 30 (red); Gate 1 arrival rush 16 nights (red).

### R5 · Effect measure on the D-019 level · [DONE] 04:10
- **Changed:** `twin/night.py` records `over_amber` per zone and minute for roll-outs (people over 4/m2 x area on each walkway, in the zone, or queuing beyond 10 min of service; not written to the night table); `twin/rollout.py` `levels` (D-019 level, stages NaN), `measures`/`compare` on scored zones only (peak level, amber and red minutes, new hotspots).
- **Tests:** 20 passed (rollout, night, walk_wait); new: hand-made D-019 case (stage never counts, new hotspot counted against), and over_amber > 0 only where the level is at amber or above in a real replay.

### R6a-b, R8 · Matcher and S01/S02 in the twin · [DONE] 04:00 (S01/S02 not yet tried on a real hotspot)
- **Changed:** new `twin/solutions.py` (load_kb, Site, candidates = the plan's matcher rule as in `app/src/lib/matcher.js`, targets and changes for S01 pull and S02 info as kb.csv target_rule says); `twin/night.py` `_go` modes switch (KB pull) and redirect (KB info), stop at 80% of the target's amber people.
- **Tests:** matcher on the recurring zones (e.g. Berăria approach: S01-S04 amber, S05 red; Planet walk: S03 only); twin tests 20 passed.

### R9 · Pre-event nudge plan · [DONE] 04:07
- **Decision (user, 04:00):** quickest system for the demo; rewards that cost the festival nothing (free, sponsor- or partner-paid, revenue-positive, future revenue); hints free.
- **Changed:** new `twin/rewards.csv` (14 rewards with cost type and messages), new `scripts/build_playbook.py`: each recurring pattern → KB measure (matcher, preferred by category), a stay reward at the stage whose set ends, a go reward at the quietest spot off the jammed route (mean level over the 100 nights), a free hint (quietest neighbouring walkway, other gate, shorter queue), a timeline. Writes `app/public/data/recommendations.json` (+ copy in `HACK_DATA/recs/`).
- **Tests:** the dashboard's own validator (`validateRecommendations`, run with node): ok, 16 of 16 kept; Python check: every reward has a non-cost type, every clock HH:MM.
- **Result:** 16 recommendations; top: Berăria approach red 52/100 nights at 01:13 after the Arena set: S03 + crowd photo (free) + jersey drop sold at Museum of the Planets (revenue) + hint. Rule-based; `tested_in_twin: false`.
- **Remains:** do not run `npm run make-sample` (it overwrites the file); M3 displays the extra fields (rewards, hint, timeline, cost).

### R9b · 32 recommendations: plan A and plan B per hotspot · [DONE] 04:20
- **Decision (user):** double the recommendations. Not by adding rare patterns (1-4 nights of 100: weak), but a main plan (A) and an alternative (B) per recurring hotspot.
- **Changed:** `twin/rewards.csv` + 6 rewards (W15-W20: arrival slot with fast-lane QR, sponsor welcome stand, sponsor refresh station, app pre-order, closing set +20 min, partner after-party discount; all free, sponsor/partner-paid or revenue). `scripts/build_playbook.py`: plan B = the next matched KB row (S05 hold for red hotspots when no other row fits), the other stay reward and the next go reward; ranks 1-16 = plans A, 17-32 = plans B (`plan`, `alternative_to_rank`).
- **Tests:** dashboard validator (node): ok, 32 of 32 kept; every reward is free, sponsor, partner, revenue or future.

### Final check 13 Dec 05:10-05:40 (criteria 1-6)
- **Verified:** check_data PASS (102 nights, 1,744,200 rows, 325 D-019 hotspots); 233 Python tests pass (224 + M1's build_demo/playbook tests); night 101 in no split of run 20261212-234738_seeds, demo.json built from it (3 of 5, same as stored table); recommendations 32/32 valid, costs in {free, sponsor, partner, revenue, future}, tested_in_twin false; demo.json: alert Arena approach 00:48 (4/5 votes) warned 30 min ahead, hotspots Bar promenade 01:17 and Berăria approach 01:38 missed; dashboard 0 console errors at 22:00, 00:40, 00:48, 01:05, 01:18, 01:40, 03:29, online and offline; screenshots in ~/Desktop/crowdpilot_dashboard/check_0510/.
- **Fix 1 (app/src/components/SolutionsList.jsx, styles.css):** an opened Solutions row lists the plans that answer its current pick first ("Now for <zone>": same zone, time window fits the alert or the playbook window), with rewards, cost badges, hint and timeline; its other plans fold behind a button; label "fits hotspots at or next to" (the KB zone types match the hotspot or a neighbour, never a stage hotspot). Check: 00:48, S03 opened shows "Now for Arena approach" plan A (00:49 pattern) first, 18 others folded; 0 errors.
- **Fix 2 (app/src/App.jsx, SolutionsList.jsx):** when nothing is due, "Nothing due now · earlier tonight: <zone> alert <clock> (<outcome once known>) → <plans>". Check: 03:29 shows "Arena approach alert 00:48 (✓ warned 30 min ahead) → S03, S01"; hidden at 01:05 and 01:40.
- **No change:** header date "Mon 14 Dec" after midnight (demo.json meta.date 2026-12-13, header rolls over at midnight; "Sun" before 00:00).
