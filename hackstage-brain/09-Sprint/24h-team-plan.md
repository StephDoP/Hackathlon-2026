---
tags: [plan, sprint, 24h, team, crowd-pilot]
type: plan
date: 2026-12-10
status: draft (roles to confirm with the team)
---

# 24 h team plan: 3 people, 3 laptops

> How the three of us build CROWD PILOT ([[overview]]) in parallel during the 24 h. Each person owns their own folder and their own part of the work, and the three parts meet through four agreed formats (Step 6). Builds on [[PLAN (WIP)]]; stand-ups and scope cuts follow [[24h-runbook]].

Changes from [[PLAN (WIP)]]:

- **Owners per laptop:** every part of the work has one person and one machine.
- **Forecaster decoupled from PPO:** the agent no longer waits on the LightGBM model, so the critical path is shorter.
- **Fixed merge times:** everyone merges at set checkpoints, not whenever they like.

---

## Step 0: Roles and laptops

| | **M1: AI brain** | **M2: Twin** | **M3: Product and story** |
|---|---|---|---|
| Owns | RL environment, PPO, baselines, evaluation, proof charts | Simulation, calibration, scenarios, playbook effects, forecaster | Dashboard, recommendation cards, labels, pitch, video |
| Folder | `ml/` | `twin/` | `app/`, `pitch/` |
| Laptop | **Windows, i7 + 64 GB + RTX 4060**: runs the long training jobs | Any laptop: twin runs are light | **Demo laptop**: the one that goes on stage |
| Profile fit | RL PhD (Member 1) | AI MSc, careful modelling | Vibecoder, fast front end |

People can swap, but keep the rule **one owner per folder**. That alone prevents most git conflicts.

**One design choice keeps the three of us unblocked:**

- PPO's observation uses a **simple built-in forecast** (inflow trend plus the line-up).
- The **LightGBM forecaster** is a separate model used for the dashboard and the "warns 20 min ahead" claim.
- So M1 never waits for the forecaster, and M2 never waits for PPO.

---

## Step 1: Before H0 (Thu 10 and Fri 11 Dec, no code)

| Who | Task | Done when |
|---|---|---|
| **Everyone** | Pick the captain and confirm the roles above. Ask the organisers on Discord about D-006 (code before the event), the start time and the vector map. | Answers recorded |
| **Everyone** | Agree the **4 shared formats** (Step 6) in one call of about 1 h | All three say "yes, I can build against this" |
| **M1** | Set up the `hack26` env and pin versions; time the library's own MaskablePPO example; write the RL spec (181 actions, masks, reward, hyperparameters); write the evaluation protocol | We know how long 1M steps takes |
| **M2** | Trace the NIBIRU map into **~10 zones** with area, capacity, neighbours and walking minutes, in a spreadsheet plus an image with the zone shapes (QGIS or Inkscape, not code). Fill in the calibration table, the line-up file in prose, and the playbook table with assumed ranges. | Zone table filled in |
| **M3** | Choose the UI stack (recommended: **Vite + React** reading replay JSON, no live backend, so it works offline; D-003). Draw the wireframe. Write the card template, pitch skeleton and demo script. Choose the LLM provider and set a spending cap (D-005). Check licences with `repo-scout`. | Wireframe and storyboard agreed |
| **Everyone** | Install Python 3.12, Node, git and VS Code; get access to the repo; set up a shared folder (Drive or OneDrive) for data and model files that stay out of git | `git pull` works on all 3 laptops |

---

## Step 2: H0 to H1, kick-off (all three together, 60 min)

1. **Create the repo skeleton (M1, 10 min):** `twin/ ml/ app/ pitch/ contracts/ scripts/ tests/`, the pinned `requirements.txt`, `.gitignore` and `.env.example`. Push to `main`.
2. **Write the shared formats in code (M1 + M2, 20 min):**
   - `contracts/zones.csv`
   - `contracts/replay_schema.json`
   - `contracts/card_schema.json`
   - a fake replay file, `contracts/sample_replay.json`
3. **M3 builds against the fake replay straight away.** M3 doesn't need the real twin until H6.
4. **Branches:** `twin`, `ml` and `app`. Merge into `main` only at checkpoints, or when something the other two need is ready.
5. **Each person opens a terminal and starts their H1 to H3 tasks.**

---

## Step 3: The build timeline, side by side

### H1 to H3: each part runs on its own

| M1 (AI brain) | M2 (Twin) | M3 (Product) |
|---|---|---|
| Stub twin (3 zones) with the same interface as M2's real twin | Zone model v1: arrivals by hour, stage choice by logit over the line-up, movement between zones with walking lag | App skeleton: the official map image + zone shapes |
| Gymnasium wrapper `reset/step`; `check_env` passes | Queues at bars and toilets (Little's law) | Plays the fake replay: dots + heatmap per zone, time slider |
| Map the flat 181-action list; masks; reward from a config | Writes a **replay file** for a night with no fixes | Play, pause and speed (1× to 60×) controls |
| B0 (no action) + a random agent that only picks valid actions; PPO smoke run on the stub (50k steps) | One night runs in < 1 s | |

**✅ H3 checkpoint (10-min stand-up):** M2's real replay plays on M3's map, and PPO learns on the stub. All three merge to `main`.

### H3 to H6: connecting the parts

| M1 | M2 | M3 |
|---|---|---|
| Swap the stub for M2's twin (same interface) | **Scenarios:** normal, big night, Beach, Please!, rain, heat, **four-parties clash** (+ the held-out grounded headliner and mass egress) | Forecast timeline per zone (density over time with amber and red lines) |
| Randomise uncertain settings each night: response rate 0 to 20%, demand ±30%, service speed ±20% | **Playbook effects:** each fix shifts zone choice for a share of app users, with a cap and a set-up delay | Card panel (from the card format): zone, forecast, fix, simulated effect, **Approve / Decline** |
| **B1 rule playbook** + grid search | **Calibration:** totals and peaks within ±10% of the public figures → calibration table | SIMULATED labels everywhere; "AI-assisted" tag on cards |
| Reward check: is the ranking B1 > B0 > random? If not, fix the reward now | Generate **2,000 nights** of data for the forecaster | |

**✅ H6:** M1 launches **PPO seed 0, 1M steps** on the Windows laptop. It trains in the background while everyone keeps working.

### H6 to H8: training in progress

| M1 | M2 | M3 |
|---|---|---|
| Watch TensorBoard: entropy, explained variance, KL, each reward term | **LightGBM forecaster:** density at +10, +20 and +30 min, and the chance of amber | **Before/after split screen:** the same night without and with the agent |
| Write the evaluation script (frozen policy, held-out nights, metrics to CSV) | Lead time vs the threshold alarm at the same false-alarm rate → chart | Dashboard reads the forecaster's output file |
| Safety shield (rules applied after the agent acts; every activation logged) | Sensitivity runs: how much do results move with the response rate? | |

**✅ H8 go / no-go (15-min stand-up, all three)**

| Result | Decision |
|---|---|
| PPO > B0 and close to or above B1 | **Go:** launch seeds 1 to 4 |
| PPO > B0, clearly < B1 | One more try (shaping + curriculum); decide at H10 |
| PPO ≤ B0 | **Fallback:** for each candidate fix, simulate the next 30 min in the twin and pick the best (B2). The pitch is "tested in the twin", with RL as the roadmap. |

### H8 to H12: evaluation and integration

| M1 | M2 | M3 |
|---|---|---|
| **5 seeds** running in the background (at most 3 to 4 workers for thermals) | Help M1 run the held-out nights; response-rate sweep 0, 2, 5, 10, 15, 20% | **LLM cards**: generated **ahead of time** from the card JSON; a validator checks every number against the simulation; a template is the fallback |
| Evaluation on held-out nights: 50 nights × 5 seeds × {B0, B1, PPO} | Write the data card (synthetic, seed, generator config) | **Proof tab** (charts from M1 and M2) |
| **Export the demo replays + cards:** the clash night, with and without the agent | Pre-event insights: where and when hotspots recur | Start the slides |

**✅ H12 checkpoint:** the **whole demo spine plays end to end** on the demo laptop, offline. Merge everything to `main` and tag `v-demo-1`.

### H12 to H16: proof and polish (sleep in shifts)

| M1 | M2 | M3 |
|---|---|---|
| Final charts: learning curve (5 seeds, 95% band, B0 and B1 lines), held-out table, response-rate sweep | Calibration chart ("our twin reproduces your numbers") | UI polish; precompute every replay; test fully offline |
| Optional ablation (PPO without the forecast in its observation) | Optional: JuPedSim 2D close-up of one hotspot | Demo script fitted to the real numbers |
| `scripts/reproduce.sh` | README: how to run + the credits table | |

**Sleep:** each person takes a 90-minute nap while their background jobs run. Suggested: M1 around H13 (seeds running), M2 around H14, M3 around H17 after the freeze.

**🔒 H16: feature freeze.** No new features; only bug fixes, charts, text and rehearsal.

### H16 to H24: getting ready for judging

| When | Everyone |
|---|---|
| H16 to H19 | Finish the slides; **record the backup video by H19** (a screen recording of the demo spine) |
| H19 to H21 | Rehearse the 3-min pitch ×3; jury Q&A drill ([[qa-bank]]): safety, liability, "is it real data?", privacy, AI Act |
| H21 to H23 | Final README, credits, labels check, `main` tagged `v-final`, demo laptop charged with notifications off |
| H23 to H24 | Buffer. Do **not** touch the code. |

---

## Step 4: The demo spine (what everything serves)

1. **Their map comes alive:** four parties on NIBIRU's map, dots + heatmap (M2's twin + M3's UI).
2. **The AI sees it coming:** "Center Stage amber at 22:35, 82% likely" (M2's forecaster).
3. **The AI picks a fix tested in the twin:** a soft-drink offer at Piațeta, peak −22% (M1's PPO).
4. **The manager approves:** split screen, the hotspot never forms (M3).
5. **Proof:** learning curve + held-out table vs the baselines, labelled SIMULATED (M1).

Numbers above are examples. If time runs out, protect these five and cut everything else.

---

## Step 5: How three laptops work without stepping on each other

| Rule | Why |
|---|---|
| One owner per folder (`twin/`, `ml/`, `app/`) | Almost no merge conflicts |
| `contracts/` changes only with all three agreeing | Nobody breaks someone else's code without warning |
| Merge to `main` at **H3, H6, H8, H12, H16** + whenever you deliver something the others need | `main` always works |
| Data, model checkpoints and large replays go in the **shared folder**, not git; small demo replays go in `app/public/replays/` | Keeps the repo light |
| Every script runs from the repo root; every run gets a seed | Results can be reproduced |
| Stand-up at every checkpoint, 5 min: done, next, blocked | Problems surface early |
| One chat channel; post "📦 delivered X to main" | Others know when to pull |

---

## Step 6: The 4 shared formats (agreed before H0)

| Format | From → to | Contents |
|---|---|---|
| **Zone table** `zones.csv` | M2 → M1, M3 | id, name, type, area m², capacity, service capacity, neighbours, walking minutes, polygon |
| **Twin interface** | M2 → M1 | `reset(seed, scenario, params)` → state; `step(fix, zone, size)` → state; state = people, density, queue, inflow per zone + time |
| **Replay file** | M1/M2 → M3 | per minute and zone: people, density, queue; events; fixes applied |
| **Card** | M1 → M3 | time, zone, forecast + probability, fix, cap, target group, simulated effect, side effects, set-up time |

---

## Step 7: Cut list if we fall behind

| First to cut | Then | Never cut |
|---|---|---|
| JuPedSim close-up, ablation, MPC | LLM cards (use the template), pre-event insights | The twin on the map, the forecast, one tested fix, before/after, the proof chart with baselines, SIMULATED labels |

---

## Appendix: stream B (RL) spec to agree in prep

| Item | Proposal |
|---|---|
| Decision step | Every 5 min; the twin ticks every minute inside. 108 decisions (NIBIRU), 144 (Beach, Please!) |
| Actions | One flat Discrete list of **181** = do nothing + 6 fix types × ~10 zones × 3 sizes (caps 100 / 300 / 600). Flat, not MultiDiscrete, because sb3-contrib masks MultiDiscrete parts independently and our safety rules need (fix, zone) pairs |
| Observation, per zone | Density as a fraction of the 4 p/m² limit · queue in minutes · inflow over the last 15 min · simple forecast at 10, 20 and 30 min · minutes until a running fix takes effect |
| Observation, global | Time (sin/cos) · minutes to the next set start and end per stage · rain, heat and delay flags · budget left per fix type |
| Masks | Target zone amber or forecast amber · budget used up · no free artist or DJ · same fix already set up there · cooldown per zone |
| Reward | −1.0 × people-minutes above amber (scaled) − 50 if any zone is red − cost of the fix + 0.1 × side-stage audience gained. Weights live in a config |
| Hyperparameters (start) | MaskablePPO · lr 3e-4 · n_steps 512 per env × 4 · batch 256 · 10 passes · γ 0.99 · λ 0.95 · ε 0.2 · entropy coefficient 0.01 · MLP with two 256-unit layers · VecNormalize |
| Baselines | B0 no action · B1 tuned rule playbook (same tuning budget) · B2 MPC (fallback) |
| Evaluation | Held-out: grounded headliner, mass egress · 50 nights × 5 seeds · people-minutes above amber, minutes in red (must be 0), % hotspots prevented, fix cost, shield activations · response-rate sweep 0 to 20% · all labelled SIMULATED |

## Open decisions this plan depends on

D-003 UI stack · D-004 captain · D-005 LLM provider and budget · D-006 code before the event · stream owners. See [[decision-log]].
