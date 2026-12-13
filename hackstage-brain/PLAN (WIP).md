---
tags: [plan, sprint, 24h, digital-twin]
type: plan
date: 2026-12-07
updated: 2026-12-12
status: in use (build started Sat 12 Dec 10:00); v2.1 adds the night schedule template with artist impact factors and removes weather (D-010); v2.2 adds the 7 building movability classes from the 2D map (D-011)
---
# PLAN (WIP): the 24 h build

> **The one plan to follow**, from **Sat 12 Dec 10:00 to Sun 13 Dec 10:00** (Bucharest time). The build runs in seven phases, 0 to 6. Each phase has a goal, an exit check and numbered steps. Each step has an owner (**[M1]**, **[M2]**, **[M3]** or **[All]**) and a time; most also name the file and say when the step is done. Tick the boxes as you go and post "done 2.3" in the chat. The specs (contracts, twin design, forecaster design, tested versions) are in the [[#Reference]] at the end. Background: [[overview]] · [[2026-12-11-algorithm-literature-review]] · [[pednstream]] · [[2026-12-11-lightgbm-crowd-repos]]. The coworker's draft ([[24h-team-plan]]) is merged here.
>
> No project code exists before 10:00 (CLAUDE.md rule 1), so this plan holds commands, specs and schemas only. When you give a step to an AI coding tool, paste the step and the matching Reference section, and ask it to follow the contracts exactly.

## At a glance

| Phase | Clock (Bucharest) | Goal | Exit check |
|---|---|---|---|
| **0 Setup** | Sat 10:00 to 11:00 (H0 to H1) | The same pinned tools on every laptop; repo skeleton; `contracts/` | The setup check passes on all three laptops; `contracts/` is on `main` |
| **1 Walking skeleton** | 11:00 to 13:00 (H1 to H3) | One simulated night flows: twin → night table → features → map | **13:00:** one night plays on the map |
| **2 Core** | 13:00 to 18:00 (H3 to H8) | Behaviour layer, 100 nights, LightGBM v1 with P(amber) and alerts, cards view | **18:00 go/no-go:** LightGBM warns earlier than the threshold alarm |
| **3 Integration** | 18:00 to 22:00 (H8 to H12) | Roll-outs, matcher, cards, with/without replays; the demo spine is clickable | **22:00 first draft demo**, tag `v-demo-1` |
| **4 Scale and proof** | 22:00 to 02:00 (H12 to H16) | Final evaluation on the 100 nights over 5 seeds (D-014), one layout tip, slides v1 | **02:00 feature freeze**; numbers frozen |
| **5 Polish and video** | 02:00 to 05:00 (H16 to H19) | Fixes only; every number checked; backup video | **05:00:** video saved on two laptops and a USB stick |
| **6 Rehearse and present** | 05:00 to 10:00 (H19 to H24) | Final slides and README; three rehearsals | **10:00 ready for judging**, tag `v-final` |

Merges and 5-minute stand-ups happen at 13:00, 16:00, 18:00, 21:00 and 02:00 (format in [[24h-runbook]]). Eat at about 16:00, 22:30 and 04:00. Take 90-minute naps, one person at a time: M1 about 02:00, M2 about 03:30, M3 about 05:30.

## Who owns what

| | **M1: AI brain** | **M2: Twin** | **M3: Product and story** |
|---|---|---|---|
| Builds | Features, baselines, LightGBM forecaster, P(amber) and alerts, SHAP reasons, matcher, cards, evaluation, layout search | NIBIRU network in PedNStream with gate queues, data generation on the 2D map: the night schedule template (artists, stages, set times, impact factors) and its randomisation into about 100 nights (D-014), behaviour layer (line-up → movement), calibration, solutions in the twin, roll-outs, data card | The 2D map, with every building classified into 7 movability classes (`buildings.csv`); dashboard (map, moving dots, timeline, cards, proof), demo replays, demo script, slides, backup video, README |
| Folder (one owner each) | `ml/` | `twin/` | `app/`, `pitch/` |
| Also | `scripts/build_demo.py` (with M2 and M3), `tests/`, `requirements.txt`, `.gitignore` | `scripts/run_night.py`, `scripts/make_nights.py` | The demo laptop |
| Laptop | **Core machine** (Windows i7, 20 threads, 64 GB): training, evaluation and interpretation; receives every delivery; can also generate the nights ([[plan-core-machine]]) | Own laptop: twin work, also generates nights | Demo laptop |

Everyone checks the others' work at each checkpoint and rehearses. `contracts/` changes only if all three agree.

**Work split, updated Sat 12 Dec 10:20 (D-010):**

- **M1's laptop is the core machine** for training, evaluation and interpretation (`ml/`, its tests, its evaluation and its charts). Its own plan up to "ready to receive the data" is [[plan-core-machine]]; the handover from the colleagues is in [[workshop-to-nibiru]] (D-012).
- **The colleagues cover the rest:** [[solutionCrowdSpread]] and every map task.
- **M2 owns data generation on the 2D map:**
  - a one-night schedule template (artists, stages, set times, crowds per stage and other factors);
  - randomising that template into about 100 different nights (D-014), so the crowd flows differ from night to night.
  - Each artist has an **impact factor** that sets how many people find the act interesting and queue for its stage. See [[#Night schedule template]].
- **No weather.** Rain and temperature are removed from the twin, the night table, `nights.csv`, the range table and the features.
- **M3 creates the 2D map** and classifies every building on it into **7 movability classes**: from class 1, the hardest to move (stages and entrance gates), to class 7, the easiest. Anything can move, but stages and entrances should stay put because that infrastructure is already built. The layout search and the matcher follow these classes (D-011, [[#Building classes]]).

## What we build on (no code from scratch)

| Part | Base | Licence | Why |
|---|---|---|---|
| Twin | **[PedNStream](https://github.com/WaimenMak/PedNStream)**: a Python simulator of pedestrian flows on a network, from TU Delft | MIT | Walkways and junctions form a network, with queues, spillback, route choice that reacts to crowding, and gates. A SAIL Amsterdam event network is already included. Ran on our laptop on 11 Dec ([[pednstream]]) |
| Forecaster | LightGBM + MAPIE (calibrated intervals) + SHAP (reasons) | MIT · BSD-3 · MIT | D-009 |
| Layout search | Optuna | MIT | Multi-objective search |
| Map animation | deck.gl and Recharts in Vite + React | MIT | Smooth animation of thousands of dots; works offline |

- All versions are pinned and were tested together on 11 Dec (Python 3.12.8, Node 26.4): see [[#Versions and set-up details]]. PedNStream is pinned to commit **`4a85236`**, the `od-tracking` commit the author's workshop uses. It ran 3× faster than `main` on our laptop ([[pednstream]]).
- The author's workshop ([pednstream-workshop](https://github.com/WaimenMak/pednstream-workshop), `src/pednstream_workshop/tools.py`) is our how-to: time-varying OD weights, arrivals per gate, gate closures, and `make_network()` from node positions. It has no LICENSE file; its `pyproject.toml` declares MIT.
- **Both repos are copied into `third_party/`** (PedNStream at `4a85236`, the workshop at `5747607`) and **we change their code directly** (D-013). They are installed editable from `requirements.txt`, so edits take effect without reinstalling. Every change is marked `Hackstage change <id>` and logged in `third_party/README.md`, which also has the licences, the left-out files, the tests and how to compare with upstream. Our own code stays in `twin/` and `ml/`.
- Credit every component in the README table. Judges will ask what we built: the NIBIRU twin with its gate queues, the behaviour layer, the forecaster, the matcher, the evaluation and the dashboard are ours.

## How it fits together

```mermaid
flowchart LR
  TW["Twin<br/>PedNStream network of NIBIRU<br/>+ gate queues + our behaviour layer"] -->|about 100 nights, then the live night| F["LightGBM forecaster<br/>+10, +20, +30 min · P(amber) · reasons"]
  F -->|alert| MA["Matcher<br/>rules over solutionCrowdSpread.md"]
  MA --> RO["Roll-outs in the twin<br/>with vs without each solution"]
  RO --> C["Card to the event team"]
  C -->|approved| TW
  TW --> LS["Layout search, offline<br/>variants · Optuna · confirm in the twin"]
```

## Demo spine (3 minutes)

1. **The map comes alive:** a NIBIRU night the AI has never seen, with moving dots and zone colours. Label: SIMULATED.
2. **The AI sees it coming:** "Central Stage reaches amber at 22:35 (82% likely), 21 min from now. Why: the Arena set ends at 22:20 and Berăria is full."
3. **The AI picks a solution** from the knowledge base, tested in the twin: "Free soft drinks at Piațeta, first 300, 5 min to set up: peak −22%, no new hotspot."
4. **The manager approves:** side by side, with and without; the hotspot never forms.
5. **Proof:** on held-out nights, earlier warning than a threshold alarm and fewer overcrowded minutes (SIMULATED, with baselines).
6. **Next:** one layout tip from the offline search that moves only easy-to-move buildings (stages and gates stay put); after a win, a pilot that feeds the same forecaster with NIBIRU's CCTV counts.

Numbers are examples. Protect these six moments first.

## Before 10:00 (Fri night or Sat morning, no code)

- [ ] **[M1]** Add M2 and M3 to the private repo (GitHub → Settings → Collaborators; needs their usernames). They accept the email invitation.
- [ ] **[All]** Install the tools from step 0.2 that you don't have. Creating `hack26` (step 0.3) tonight is allowed: it is environment setup, not project code, and it saves 10 minutes at 10:00.
- [ ] **[All]** Fill in [[solutionCrowdSpread]]: at least 15 rows, including set-up minutes and expected pull.
- [ ] **[M2]** Zone and walkway table on paper from the official map: 20 to 30 zones, 40 to 60 walkways and the two entrances, with the scale taken from OpenStreetMap distances. Also the range table ([[#Twin design]]) and the sealed demo-night settings (kept private).
- [ ] **[M2 or M3]** Save the official map from https://nibiru.net/harta to `hack-data\map\`. It is © NIBIRU: never commit it.
- [ ] **[M1]** Read [[#Forecaster design]]. **[M3]** Dashboard wireframe and demo script v0.
- [ ] **[All]** Pack a charger, a USB stick (8 GB or more) and a phone hotspot as Wi-Fi backup.

## Phase 0: Setup (10:00 to 11:00)

**Goal:** every laptop runs the same pinned stack; the repo skeleton and `contracts/` are on `main`.
**Exit check (11:00):** the workshop setup check passes on all three laptops; M3's Vite page opens; `contracts/` is pushed.

- [ ] **0.1 [All] 10:00 · Kick-off (5 min).** Confirm owners, captain (D-004) and the defaults in [[#Open decisions]], including D-009 (LightGBM core) and D-007 (PedNStream with gate queues). Ask the organisers for the pitch length and format. All times are Bucharest time.
- [ ] **0.2 [All] 10:05 · Tools.** Check each one and install what's missing.

| Tool | Version (tested 11 Dec) | Check |
|---|---|---|
| Git for Windows | 2.55 | `git --version` |
| GitHub CLI | 2.87 | `gh auth status` (if not logged in: `gh auth login`) |
| Anaconda or Miniconda | any recent | `conda --version`. Once: `conda init powershell`, then reopen the terminal |
| Node.js (M3, and anyone touching `app/`) | 22 LTS or newer (26.4 tested) | `node -v` |
| VS Code | latest | Extensions: Python, Pylance, Jupyter, ESLint, Prettier |
| Obsidian | latest | Open `hackstage-brain/` as a vault |
| OBS Studio (M3) | latest | Records 1080p. Fallback: Xbox Game Bar (Win+Alt+R) |
| ffmpeg (M3) | any 2024 or newer build | `ffmpeg -version` |

- [ ] **0.3 [All] 10:05 · Clone, data folder and Python environment** (10 min; tested on 11 Dec with Python 3.12.8). In PowerShell:

```powershell
gh repo clone <owner>/Hackathlon-2026
cd Hackathlon-2026
setx HACK_DATA "$HOME\hack-data"
$env:HACK_DATA = "$HOME\hack-data"
mkdir -Force "$env:HACK_DATA\nights", "$env:HACK_DATA\models", "$env:HACK_DATA\map", "$env:HACK_DATA\sealed"
conda create -n hack26 -c conda-forge --override-channels python=3.12 pip -y
conda env config vars set -n hack26 PYTHONUTF8=1
conda activate hack26
pip install -r requirements.txt
```

- The repo link is in the team chat.
- `setx` sets `HACK_DATA` for new terminals, and the line after it sets it for this one.
- `PYTHONUTF8=1` makes Python read and write UTF-8 by default: Romanian names in the CSVs, and the ✔ marks the setup check prints.
- `-c conda-forge --override-channels` avoids Anaconda's default channel, whose terms require a paid licence at organisations of 200 or more people. This gave Python 3.12.16 on 12 Dec; everything else comes from pip, so the versions are unchanged.
- Run `pip install -r requirements.txt` from the repo root: it installs PedNStream and the workshop from `third_party/` in editable mode, plus the pinned packages. If you installed them from GitHub earlier, run it again after pulling; pip swaps them for the local copies.

- [ ] **0.4 [All] 10:20 · Check the setup.**

```powershell
python third_party\pednstream-workshop\check_setup.py
python -c "import lightgbm, mapie, shap, optuna, pyarrow; print('ML stack OK')"
python -c "import pednstream; print(pednstream.__file__)"   # must point into third_party\pednstream
```

Expect `Simulation ran in 0.2s; 9005 people reached a destination`, then `ML stack OK`. If `import lightgbm` fails on Windows, install the Microsoft Visual C++ Redistributable (x64); on a Mac, run `brew install libomp`.

- [ ] **0.5 [M1] 10:05 to 10:15 · Repo skeleton, pushed to `main`.**
  - Folders `twin/ ml/ pitch/ contracts/ scripts/ tests/`, with an empty `__init__.py` in `twin/` and `ml/`. M3 creates `app/` in 0.6.
  - `requirements.txt` from [[#Versions and set-up details]]; `.env.example` containing `HACK_DATA=`. The `.gitignore` already covers the build (added on 11 Dec).
  - `README.md`: what it is, run instructions (filled in later), the credits table.
  - `hackstage-brain/09-Sprint/hour-log.md` with frontmatter and a first entry `### H+00 (10:00) - All`.
  - At 10:30: `pip freeze | Out-File -Encoding utf8 requirements-lock.txt`, a full record of the environment (in PowerShell 5.1, `>` would write UTF-16).
  - Done when: `git pull` on the other two laptops shows the skeleton.
- [ ] **0.6 [M3] 10:15 · Dashboard project** (tested on 11 Dec: installs and builds with all four packages imported):

```powershell
npx create-vite@9.4.0 app --template react --no-interactive --no-immediate
cd app
npm install
npm install @deck.gl/core@9.4.2 @deck.gl/layers@9.4.2 @deck.gl/react@9.4.2 recharts@3.11.3
npm run dev
```

The page opens at http://localhost:5173. Commit `package.json` and `package-lock.json` (not `node_modules/`). Copy the map image to `app/public/map/`, which is gitignored.

- [ ] **0.7 [M1, M2; M3 joins] 10:30 · Contracts v1** in `contracts/`, following [[#Contracts]]:
  - [M2] `zones.csv`, `nodes.csv` and `links.csv` from the paper table. Rectangles are fine as v1 polygons.
  - [M1] `kb.csv` from [[solutionCrowdSpread]], plus the twin columns (`twin_action`, `target_rule`, `duration_min`).
  - [M3] `sample_replay.json` by hand (3 zones, 10 minutes, made-up values, labelled SIMULATED) and `sample_card.json`.
  - [M3] `buildings.csv` from the 2D map: every building with its movability class from 1 to 7 ([[#Building classes]]). Rectangles are fine as v1 footprints.
  - [All] `contracts/README.md`: copy the [[#Contracts]] tables. From now on `contracts/` is the source of truth.
  - [M1] `tests/test_contracts.py`: the files parse, ids are unique, every link's nodes and zone exist, and every building has a class from 1 to 7 and an existing zone.
  - Done when: pushed as "contracts v1" and `python -m pytest -q` passes.
- [ ] **0.8 [All] 10:50 · Branches, then start.** `git switch -c ml` (M1), `git switch -c twin` (M2), `git switch -c app` (M3). Start Phase 1.

## Phase 1: Walking skeleton (11:00 to 13:00)

**Goal:** one simulated night flows end to end. Ugly is fine.
**Exit check (13:00):** M2's first night plays on M3's map, and M1's features and baselines run on it.

**M2: twin**

- [ ] **1.1 11:00 to 11:30 · Four checks** on the workshop's `station_square` network, with `od_tracking: true` (examples in the workshop's `tools.py`):
  - (a) arrivals per gate from a custom demand function;
  - (b) destination shares that change over time (OD weights as arrays, one value per step);
  - (c) `copy.deepcopy(net)` at step t, then run both copies on: with the same numpy random state they must give the same result;
  - (d) raise `net.nodes[o].demand[t+k]` during the run and confirm that the extra people enter (needed for people leaving venues).
  - Post four one-line answers in the chat. Code reading suggests all four work. If (c) fails, roll-outs re-run the night from 18:00 with the same seed (about 20 s each). If (d) fails, use the open loop in [[#Twin design]].
- [ ] **1.2 11:30 to 12:30 · `twin/network.py`:** builds the PedNStream network from `contracts/` (pattern: `make_network()` in the workshop).
  - Each entrance is a chain: outside node (origin) → **queue walkway** of about 120 m × 6 m → gate link with `back_gate_width` set from the scanning rate → inside ([[#Twin design]]).
  - Venues are both origin and destination nodes. Every link is at least 12 m long (10 s steps).
  - Done when: the network builds and steps through a whole night (3,420 steps, 18:00 to 03:30) without errors.
- [ ] **1.3 12:30 to 13:00 · `twin/demand.py` v0 and `scripts/run_night.py`.**
  - The one-night schedule template v0 ([[#Night schedule template]]): artists, stages, set times and impact factors for one night.
  - Arrivals at the two entrances from 18:00, about 42k in total, peaking around 21:00 to 22:30; fixed destination shares for v0.
  - `python -m scripts.run_night --seed 1` writes the night table to `HACK_DATA\nights\` and the replay to `app/public/replays/night_0001.json`. It prints the run time, people entered, people turned away (must be 0) and the peak queue.
  - Done when: M3's map plays it.

**M1: AI brain**

- [ ] **1.4 11:00 to 11:30 · `ml/data.py`:** loads night tables and `nights.csv`; splits by night (seeded shuffle, 70/15/15). Until 13:00, develop on a tiny fake table (2 nights, 3 zones, random values) in `tests/`.
- [ ] **1.5 11:30 to 12:30 · `ml/features.py`:** features and labels as in [[#Forecaster design]]. Lags and rolling windows are grouped by night and zone, never across nights.
  - Done when: `tests/test_features.py` shows that the first 15 minutes of each night have empty lags.
- [ ] **1.6 12:30 to 13:00 · `ml/baselines.py`:** persistence, a threshold alarm on current density, and the average for the time of night.
  - Done when: all three run on M2's first night.

**M3: product**

- [ ] **1.7 11:00 to 13:00 · Map view** in `app/`: `OrthographicView` in metres, the map as a `BitmapLayer`, zones as a `PolygonLayer` coloured by density band ([[#Contracts]]), buildings from `buildings.csv` as a second `PolygonLayer` that can be coloured by class, a time slider, play and pause, speeds 1×, 5× and 20× (1× = one simulated minute per second), and a SIMULATED badge. It loads files from `public/replays/`.
  - Done when: `sample_replay.json` plays; at 13:00, M2's `night_0001.json` plays.

**13:00 checkpoint [All]:** merge ([[#Team rules]]); 5-minute stand-up; rate each demo-spine moment green, amber or red; one hour-log entry.

## Phase 2: Core (13:00 to 18:00)

**Goal:** a believable twin with 100 nights, LightGBM v1 with P(amber) and alerts, and the cards view.
**Exit check (18:00, go/no-go):** on validation nights, with the same false-alert budget, LightGBM catches more amber episodes and warns earlier than the threshold alarm.

**M2: twin**

- [ ] **2.1 13:00 to 15:00 · Behaviour layer** in `twin/lineup.py` and `twin/behaviour.py`: line-up pull from each act's impact factor, queues at stages, bars and toilets, venue stocks with dwell times, logit venue choice, re-entry of people leaving venues ([[#Twin design]]).
  - Done when: on the map, crowds move between stages when sets change.
- [ ] **2.2 15:00 to 16:00 · `twin/scenarios.py` and `scripts/make_nights.py`.**
  - Each night is the schedule template randomised with its own seed ([[#Night schedule template]]): which artist plays when and on which stage, set times, impact factors, attendance, arrival profile and behaviour settings.
  - Write `nights.csv`; keep the sealed demo night's settings in `HACK_DATA\sealed\` (not in git).
  - Run 100 nights on 4 worker processes.
  - Done when: 100 nights exist by 16:00. Note the time per night.
- [ ] **2.3 16:00 to 17:15 · Calibration:** totals and peaks within ±10% of the public figures (42k a night, Arena 30k, open 18:00 to 03:00), in a table in `twin/calibration.md`.
  - Then freeze twin v2 and merge it to `main`, so M1's laptop runs the same code. Generate the final 100 nights (D-014) with twin v2 in the background, splitting the seeds between M1's laptop and yours (about 1 h on both laptops at 262 s a night).
  - Copy your Parquet files to M1's `HACK_DATA\nights\` with the USB stick.
- [ ] **2.4 17:15 to 18:00 · `twin/solutions.py`:** each `kb.csv` row becomes a change in the twin that starts after its set-up time and respects its cap ([[#Twin design]]).
  - Done when: S01 visibly pulls people towards its stand in a test night.

**M1: AI brain**

- [ ] **2.5 13:00 to 14:30 · `ml/forecast.py`:** one LightGBM regressor per horizon (+10, +20, +30 min), trained on the first 100 nights with early stopping on validation nights. Models are saved to `HACK_DATA\models\`.
  - Done when: the validation error beats persistence at +20 and +30 min.
- [ ] **2.6 14:30 to 16:00 · `ml/uncertainty.py` and `ml/alerts.py`.**
  - An 80% band from MAPIE's `ConformalizedQuantileRegressor`, and P(amber) from conformal residuals, checked with a reliability plot.
  - Alerts use a threshold set on validation nights for the false-alert budget, with one alert per zone and episode, and an ETA.
- [ ] **2.7 16:00 to 17:30 · `ml/evaluate.py` and `ml/reasons.py`:** the metrics in [[#Evaluation protocol]], against the three baselines; SHAP's top 3 reasons per alert, as plain phrases.
- [ ] **2.8 17:30 to 18:00 · `ml/kb.py`:** the matcher over `kb.csv`. It keeps rows that match the zone type and alert level and whose set-up time is at least 5 min shorter than the warning time.
  - Done when: the **go/no-go numbers** are ready at 18:00 and the matcher returns candidates for every validation alert.

**M3: product**

- [ ] **2.9 13:00 to 15:00 · Moving dots and heat.**
  - Draw dots with a `ScatterplotLayer`, about 1 dot per 10 people. Keep a stable pool of dots per zone and walkway, and add or remove dots as counts change.
  - Dots on walkways move along their link. Each zone is filled by its density band.
- [ ] **2.10 15:00 to 16:00 · Timeline (Recharts):** the selected zone's density, the forecast at +10/+20/+30 min with its 80% band, amber (4) and red (5) lines, and a "now" line.
- [ ] **2.11 16:00 to 18:00 · Recommendation board** from `sample_card.json`.
  - Each card shows the zone, ETA, probability, reasons, solution, set-up time, the effect with and without, and side effects.
  - Approve and Decline buttons; the label "AI recommendation: staff decide".

**16:00 checkpoint [All]:** merge; stand-up; eat.

**18:00 go/no-go [All] (15 min):** M1 shows the validation table.

- **Go:** LightGBM stays the forecaster.
- **No-go:** take 30 min to check labels and leakage. If it still loses, twin roll-outs become the forecaster and LightGBM the challenger, and the pitch says so.

Then re-rate the demo spine and apply the [[#If we fall behind|cut order]] if needed.

## Phase 3: Integration and draft demo (18:00 to 22:00)

**Goal:** the demo spine runs end to end on the sealed demo night.
**Exit check (22:00):** the draft demo is shown from the demo laptop, offline; tag `v-demo-1`.

- [ ] **3.1 [M2] 18:00 to 20:00 · `twin/rollout.py`:** copy the state at minute t, then run 30 min with and without each candidate, over 5 sampled behaviour settings (never the sealed ones). It returns the peak density, people-minutes above amber, minutes above red and new hotspots elsewhere.
- [ ] **3.2 [M2] 20:00 to 21:00 · Demo night:** run the sealed night; give M1 its night table (not its settings); precompute the roll-outs at the alert times.
- [ ] **3.3 [M1] 18:00 to 19:30 · `ml/cards.py`:** rank candidates by roll-out effect (people-minutes above amber avoided, with a penalty for new hotspots) and write cards in the card format.
- [ ] **3.4 [M1 with M2 and M3] 19:30 to 21:00 · `scripts/build_demo.py`:** demo night → forecasts, alerts, cards and the with/without replays in `app/public/replays/` (`demo.json`, `demo_with_<card id>.json`).
- [ ] **3.5 [M3] 18:00 to 21:00 · Demo flow.**
  - Approve switches to the "with" replay from the card's minute.
  - A split view shows without and with on a shared clock.
  - A proof tab shows M1's PNG charts.
  - Write demo script v1 in `pitch/demo-script.md` (who clicks what, moment by moment) and a slide outline.
- [ ] **3.6 [All] 21:00 · Draft freeze:** merge; on the demo laptop, run `npm run build` then `npm run preview` with Wi-Fi off; walk through the six moments; fix only blockers.
- [ ] **3.7 [All] 22:00 · First draft demo.** Then `git tag v-demo-1` and `git push origin v-demo-1`. Write the feedback in the hour log; eat at 22:30.

## Phase 4: Scale and proof (22:00 to 02:00)

**Goal:** final numbers on the 100 nights (D-014), one layout tip, slides v1.
**Exit check (02:00, feature freeze):** `pitch/numbers.json` and the three charts are final, everything is merged, and only fixes happen from here on.

- [ ] **4.1 [M1] 22:00 to 00:00 · Final training and evaluation.**
  - Retrain on the 100 nights (70/15/15 by night) and evaluate on the test nights over 5 seeds, each seed with its own split (D-014).
  - Write `pitch/numbers.json`, the single source of every number on slides and cards.
  - Make three charts in `pitch/charts/`: warning minutes, recall at the false-alert budget, and people-minutes above amber with and without. Each is labelled SIMULATED and shows its baselines.
- [ ] **4.2 [M2] 22:00 to 23:30 · Stress night and response sweep:** one night outside the ranges, reported separately; a chart of the roll-out effect for response rates from 0 to 20%.
- [ ] **4.3 [M2] 23:30 to 01:00 · Data card** in `05-Tech/data/` from `Templates/data-card.md`: what is simulated, the ranges, the calibration targets, the seeds. Add privacy notes for the Q&A.
- [ ] **4.4 [M1 with M2] 00:00 to 02:00 · Layout search (cuttable).**
  - M2's layout variants in `twin/layouts.py`, built from `buildings.csv` ([[#Building classes]]): move class 3 to 7 buildings (food, shops, WC, fun and sport, other) among a few candidate spots each; widen a walkway. Safety (class 2) moves only if emergency access is kept. Stages and gates (class 1, including a third entrance) are a separate "infrastructure option", reported apart.
  - Search them with Optuna, then confirm the top 3 in the twin ([[#Forecaster design]]).
  - Result: one layout tip with its numbers with and without, and which buildings move, with their classes.
- [ ] **4.5 [M3] 22:30 to 02:00 · Product.**
  - Act on the draft feedback; add the layout tab (buildings before and after, coloured by class); precompute every replay; check offline mode; make slides v1 (outline in 6.2).
  - If NIBIRU staff are around, ask for one night of gate-scan and Festipay totals, for calibration (optional).
- [ ] **4.6 [All] 02:00 · Feature freeze.** Merge; `python -m pytest -q` passes; on a fresh clone of `main` (with the nights and models in `HACK_DATA`), `python -m scripts.build_demo` rebuilds every replay.

## Phase 5: Polish and backup video (02:00 to 05:00)

**Goal:** a stable demo path and a recorded backup.
**Exit check (05:00):** the backup video is saved on the demo laptop, a second laptop and the USB stick.

- [ ] **5.1 [M1]** Nap 02:00 to 03:30. Then check every number on the slides, cards and README against `pitch/numbers.json`, and write the README section on the forecaster and the evaluation.
- [ ] **5.2 [M2]** 02:00 to 03:30: README section on the twin and the data. Nap 03:30 to 05:00.
- [ ] **5.3 [M3]** 02:00 to 03:00: fixes on the demo path only. 03:00 to 04:30: record the backup video in OBS (1920×1080, 30 fps): the six moments in 3 minutes, with our own voices or captions. 04:30: compress and copy it:

```powershell
ffmpeg -i raw.mkv -c:v libx264 -crf 23 -preset medium -c:a aac -b:a 128k crowd-pilot-demo.mp4
```

Videos are gitignored: keep them in `HACK_DATA` and on the USB stick.

## Phase 6: Rehearse and present (05:00 to 10:00)

**Goal:** a timed pitch and a demo that works offline.
**Exit check (10:00):** tag `v-final` is pushed, the demo laptop is ready, and three rehearsals are done.

- [ ] **6.1 [All] 05:00 · Stand-up:** is every demo-spine moment green? M3 naps 05:30 to 07:00 while M1 and M2 finish the slides and README.
- [ ] **6.2 [M3 with all] · Final slides** (6 to 8), exported as a PDF to `pitch/` as a backup:
  1. Title and one line.
  2. The problem: 42k people a night, and hotspots form in minutes.
  3. How it works: the architecture diagram (the one slide for the technical jurors).
  4. Live demo (moments 1 to 4).
  5. Proof: the three SIMULATED charts with baselines.
  6. What we built and what we reused (credits).
  7. Next: the CCTV pilot and deployment next season.
  8. Team.
- [ ] **6.3 [All] · Rehearsals.**
  - 07:00: rehearsal 1, timed, then fixes.
  - 08:00: final rehearsal; the pitch must fit the time limit.
  - 09:00: rehearsal 3 on the demo laptop, offline, with the Q&A drill from [[qa-bank]].
- [ ] **6.4 [M2] · README final:** what it is, how to run it, the credits table, and the labels (synthetic data, SIMULATED results, AI recommendations). Note: "map © NIBIRU, not included".
- [ ] **6.5 [All] 09:30 · Release:** final merge; `git tag v-final`; `git push origin main v-final`.
- [ ] **6.6 [M3] 09:45 · Demo laptop.**
  - On mains power, with the display adapter tested and `npm run preview` running.
  - Browser full screen at 100% zoom; notifications off; Wi-Fi off.
  - The backup video and the slide PDF on the desktop.
- [ ] **6.7 [All] 10:00 · Ready for judging.** The finals are on Sunday (time to be announced) and use the same script. Default roles: M3 drives the demo, M1 presents the AI and the proof, M2 takes twin, data and privacy questions (confirm at kick-off).

## Team rules

| Rule | Why |
|---|---|
| One owner per folder; `contracts/` changes only if all three agree; only M1 edits `requirements.txt` and `.gitignore` (ask in the chat) | Almost no merge conflicts |
| Work on your branch (`ml`, `twin`, `app`). Merge at 13:00, 16:00, 18:00, 21:00 and 02:00, and whenever you deliver something the others need; post "delivered X" in the chat | `main` always works |
| Merge steps: commit → `git fetch` → `git merge origin/main` → `python -m pytest -q` → `git switch main` → `git pull` → `git merge <your branch>` → `git push` → `git switch <your branch>` | The same steps for everyone |
| Nights, models and videos stay in `HACK_DATA` (outside git and OneDrive); small demo replays go in `app/public/replays/`; the official map image is never committed | A light repo; © NIBIRU |
| Run everything from the repo root as modules (`python -m scripts.run_night --seed 1`, `python -m pytest -q`); every script takes a seed | Imports work; results can be reproduced |
| A 5-minute stand-up at every checkpoint: done, next, blocked. Rate each demo moment green, amber or red. Add an hour-log entry (`### H+NN (HH:MM) - who`) | Problems surface early; the log feeds the pitch |
| No new dependencies after 22:00 unless one replaces something broken; check licences first (`repo-scout`) | Stability; licences fit a product |
| Every chart and screen with simulated data says SIMULATED and shows a baseline | Honesty (CLAUDE.md rule 7) |

## Evaluation protocol

Fixed at kick-off.

| Item | Rule |
|---|---|
| Nights | About 100 (D-014), each the night schedule template randomised with its own seed: line-up (which artist plays when and where), set times, impact factors, attendance, arrival profile, behaviour settings. No weather |
| Split | By night: 70% train, 15% validation, 15% test. Validation nights set early stopping, the conformal band and the alert thresholds |
| Demo night | A new combination inside the ranges, with settings sealed by M2. Roll-outs sample settings from the ranges, never the true ones |
| Stress night | One night outside the ranges, reported separately |
| Baselines | Persistence; threshold alarm on the current hotspot level; average for the time of night (all on the hotspot level, D-019) |
| Alert rule | Every method gets the same false-alert budget, set on validation nights (default: 2 false alerts per night across all zones). A false alert is one not followed by amber within 30 min |
| Forecast metrics | Minutes of warning before amber; share of hotspots warned 10+ min ahead (added 12 Dec 23:41: a 1-minute warning counts for recall but leaves no time to act); alert recall and precision at the budget; average precision; **new hotspots caught** (recall and average precision only where the zone is below amber when the forecast is made; persistence scores nothing there; idea from [sdes-oversupply](https://github.com/ofer-geo/sdes-oversupply)); error weighted towards high densities |
| Solution metrics | People-minutes above amber, minutes above red and new hotspots elsewhere, with vs without; response rate from 0 to 20% |
| Honesty | 5 seeds (mean and range); every chart labelled SIMULATED, with a baseline |

## If we fall behind

| Problem | Fallback |
|---|---|
| pip refuses PedNStream ("conflicting dependencies") | Something still asks for PedNStream from a git URL: install both from `third_party/` with `pip install -r requirements.txt` (the workshop's own dependency was changed for this, change W1) |
| PedNStream doesn't run our network by 13:00 | A simple zone model (zones, walking delays, capacities), about 1 h of M2's time, writing the same night table |
| People turned away at a gate | Lengthen or widen the queue walkway; check the gate width |
| Copying the state (check c) fails | Roll-outs re-run the night from 18:00 with the same seed, then branch (about 20 s each); precompute them for the demo night |
| Changing demand mid-run (check d) fails | Open loop: precompute people leaving venues from the line-up before the run |
| Nights too slow (over 60 s) | 20 s steps (links at least 23 m), `k_paths` 2, 300 nights; generate on all three laptops |
| LightGBM doesn't beat the alarm at 18:00 | Check labels and leakage; then roll-outs become the forecaster and LightGBM the challenger, and we say so |
| Roll-outs too slow | Precompute them for the demo night only |
| Calibration off by more than 10% | Show the gap |
| Dashboard late | Play precomputed replays; the backup video exists by 05:00 |
| deck.gl blocks M3 | The same layers in Streamlit with pydeck (Python); replay files unchanged |

**Cut order:** RL (stretch) → graph-network challenger → layout search (keep one change checked by hand) → LLM-written card text → ensemble with roll-outs → split view (use two clips instead). **Never cut:** the sealed demo night, the forecaster against its baselines, one tested solution card, the SIMULATED labels.

## After the hackathon (if we win)

A pilot feeds the same zone table with CCTV counts: counts only, no faces. Two weeks in shadow mode, then retraining on real counts. A DPIA comes first. Details are in [[2026-12-11-cctv-pilot]].

## Open decisions

These defaults apply unless someone objects at 10:00.

| ID | Question | Default |
|---|---|---|
| D-004 | Captain | Decide tonight |
| D-003 | UI stack | Vite + React + deck.gl + Recharts, offline replays; tested on 11 Dec (M3 may change it) |
| D-007 | Simulation engine | PedNStream at `4a85236` with a queue walkway at each entrance (M1 confirmed on 11 Dec); JuPedSim close-up only as a stretch |
| D-005 | LLM for card text | Template cards; an LLM is optional |
| — | False-alert budget | 2 false alerts per night across all zones |
| — | Pitch length and format | Ask the organisers at 10:00; prepare 3 minutes plus Q&A |
| — | Owners and speakers | As above |

## Reference

### Contracts

Units are metres, people and minutes. Positions are in metres from the map image's top-left corner, with x to the right and y down; the scale comes from two landmarks measured on OpenStreetMap. Text files are UTF-8, because names such as Berăria and Piațeta have diacritics. Density bands for colours: below 3 people/m² green, 3 to 4 yellow, 4 to 5 amber, 5 and above red.

**`zones.csv`** (20 to 30 rows)

| Column | Meaning |
|---|---|
| zone_id | `Z01`, `Z02`, … |
| name | Display name |
| type | venue, music_spot, bar, food, shop, toilets, safety, fun_sport, other, entrance, walkway, junction or exit |
| area_m2 | Walkable area |
| amber_people, red_people | 4 × and 5 × the area |
| x_m, y_m | Label position |
| polygon | JSON list of `[x, y]` points in metres |
| node_ids, link_ids | Twin elements in the zone, separated by `;` (a venue has a node; a walkway zone has links) |

**`buildings.csv`** (M3, from the 2D map; one row per building, tent or stand)

| Column | Meaning |
|---|---|
| building_id | `B01`, `B02`, … |
| name | Display name |
| move_class | 1 to 7, from hardest to easiest to move ([[#Building classes]]) |
| category | stage_gate, safety, food, shop, wc, fun_sport or other (matches the class) |
| zone_id | The zone it stands in or serves |
| node_id | The twin node people walk to, if any (blank for, say, a police post) |
| x_m, y_m | Centre |
| polygon | Footprint: JSON list of `[x, y]` points in metres |

**`nodes.csv`:** node_id (integer from 0, the PedNStream index), name, kind (entrance_outside, gate, junction, venue or exit), x_m, y_m, zone_id.

**`links.csv`** (each walkway once; PedNStream adds the reverse direction): link_id (`u_v` with u < v), from_node, to_node, length_m (at least 12), width_m, kind (walkway, queue or gate), gate_width_m (blank means the full width), zone_id.

**Night table** (Parquet, one file per night, `HACK_DATA\nights\night_0001.parquet`; one row per minute and zone)

| Column | Meaning |
|---|---|
| night_id, t_min, clock | Night, minutes since 18:00, `HH:MM` |
| zone_id | Zone |
| people, density | At the end of the minute; density = people ÷ area_m2 |
| inflow, outflow | People entering and leaving during the minute |
| queue | People waiting (entrance queue walkway, stage, bar or toilet queue); 0 elsewhere |
| stage_on, min_to_set_start, min_to_set_end, act_impact | Line-up at this zone (stages and music spots only; empty elsewhere). `act_impact` is the impact factor of the act playing now, or of the next act between sets, as written in the night's schedule |
| walk_density, wait_min | Optional, after the contract columns; PedNStream nights have both (D-019). `walk_density`: people/m² on the zone's busiest single walkway, both directions together, never below density. `wait_min`: expected queue wait in minutes (gate queue ÷ scan rate; venue queue ÷ service rate; 0 on walkways) |

**`nights.csv`** (`HACK_DATA\nights\nights.csv`, one row per night): night_id, seed, split (train, val, test, demo or stress; the default split uses seed 0), attendance_expected, arrival_profile, headliner_zone, headliner_start, headliner_impact, and `hidden_*` columns for the behaviour settings (including any per-night change to how strongly people actually respond to an act). **M1 never uses `hidden_*` columns as features** (`ml/data.py` drops them on load). Only `demo` and `stress` in the split column are binding: `ml.data.split_ids(meta, seed)` shuffles all other nights into train, val and test (70/15/15), so the 5 seeds can use 5 different splits.

**`kb.csv`:** the [[solutionCrowdSpread]] columns (id, solution, trigger, zone_types, alert_level, setup_min, cap, pull_low, pull_high, risks, who_acts), plus twin_action (pull, info, gate, route or schedule), target_rule (for example "quietest bar within 150 m") and duration_min.

**Card (JSON).** Example values:

```json
{"id": "C1", "t_min": 254, "clock": "22:14", "zone_id": "Z03", "zone_name": "Central Stage",
 "level": "amber", "p_amber": 0.82, "eta_clock": "22:35", "minutes_ahead": 21,
 "reasons": ["The Arena set ends at 22:20", "Berăria is full", "Inflow from the south walkway is rising"],
 "solution": {"kb_id": "S01", "text": "Free soft drinks at Piațeta, first 300", "zone_id": "Z11",
              "setup_min": 5, "cap": 300, "who_acts": "partner stand"},
 "effect": {"peak_without": 4.6, "peak_with": 3.6, "peak_change_pct": -22,
            "people_min_above_amber_without": 3100, "people_min_above_amber_with": 450,
            "new_hotspots": 0, "rollouts": 5, "response_rate": "5 to 20%"},
 "side_effects": ["Queue at the stand"],
 "alternatives": [{"kb_id": "S06", "peak_change_pct": -9}],
 "branch": "demo_with_C1.json",
 "label": "SIMULATED · AI recommendation: staff decide"}
```

**Replay (JSON).** Arrays follow the order of `zones` and `links`, which keeps a night at about 1 to 2 MB.

| Key | Contents |
|---|---|
| meta | night, label "SIMULATED", start_clock "18:00", minutes, map {file, width_m, height_m}, amber 4, red 5, lineup [{zone_id, act, start, end, impact}] with generic act names ("Headliner A") |
| zones | [{id, name, type, area_m2, polygon}], in a fixed order |
| links | [{id, from [x, y], to [x, y], width_m}], in a fixed order |
| frames | One per minute: {t, people[], density[], queue[] (zone order), link_people[] (link order), fc[] (zone order: [d10, lo10, hi10, d20, lo20, hi20, d30, lo30, hi30, p_amber], or empty before forecasts start)} |
| alerts | [{t, zone_id, card}] |
| cards | Card objects as above |
| branches | {card id: file name of its "with" replay} |

### Building classes

Owner: M3 (the 2D map). Every building, tent or stand on the map gets one class in `buildings.csv`. Class 1 is the least likely and hardest to move, class 7 the easiest. Anything can move, but we would much rather not move stages or entrances, because that infrastructure is already built. Added 12 Dec (D-011).

| Class | Buildings | Rule |
|---|---|---|
| 1 | Stages and entrance gates | Fixed in the layout search and never moved by a card. A move is shown only as a separate "infrastructure option" |
| 2 | Safety: medical tents, police, firefighters, etc. | A layout tip may move one only if emergency access stays clear; never moved by a card during a night |
| 3 | Food shops | Movable in the layout search; also pop-up food stands in cards |
| 4 | Shops | Movable |
| 5 | WC | Movable |
| 6 | Fun and sport | Movable |
| 7 | Other | Movable; tried first |

- **Move effort** = Σ over moved buildings of (8 − class) × metres moved. A metre moved costs 7 for class 1, 1 for class 7. These are starting weights; the layout search reports the effort next to each tip's effect.
- **Classes and zone types:** a building's category gives the zone it serves a type in `zones.csv` (food, shop, toilets, safety, fun_sport, other; stages and gates are venue, music_spot or entrance).
- **The forecaster does not use classes.** It sees zone types, which already say what a zone is.

### Night schedule template

Owner: M2 (data generation on the 2D map). M2 chooses the file name and format, in `twin/`. Added 12 Dec (D-010).

| Part | Design |
|---|---|
| Template (one night) | The stages and music spots (zones from `zones.csv`); time slots with set times from 18:00 to 03:30; artists with generic names ("Headliner A") and an **impact factor** each; other factors M2 needs, such as stage capacity and the arrival curve |
| Impact factor | How many people find the act interesting and head for its stage, and so how long the stage queue gets. It drives the act pull in the [[#Twin design\|choice model]]. Example scale: 0 (nobody) to 1 (everyone on site would like to see it) |
| About 100 nights (D-014) | Each night randomises the template with its own seed. Examples: which artist plays in which slot and on which stage, set times ± 30 min, impact factors within a range, attendance, arrival profile, behaviour settings. The headliner and its stage and start time go in `nights.csv` |
| What M1 sees | In the night table: `stage_on`, `min_to_set_start`, `min_to_set_end` and `act_impact`, as written in that night's schedule, which organisers would know in advance. If the twin also varies how strongly people actually respond to an act on a given night, that value is a `hidden_*` column, never a feature |
| What M3 shows | `meta.lineup` in the replay, with the impact factor per act |

### Twin design

| Part | Design |
|---|---|
| Time | 10 s steps (`unit_time: 10`); 18:00 to 03:30 is 3,420 steps; the night table is per minute |
| Links | Workshop defaults: `free_flow_speed` 1.1 m/s, `k_critical` 2 and `k_jam` 6 people/m². Every link is at least one step of walking long: 12 m at 10 s steps |
| Gate queues | Entrance = outside node (origin) → queue walkway of about 120 m × 6 m (holds about 4,300 people at `k_jam` 6) → gate link of about 12 m with `back_gate_width` W → inside. Gate flow is at most 132 × W people/min (2 × 1.1 × 60 per metre of width); PedNStream releases about 70 to 85% of that, so measure it. Set W from the scanning rate in the range table (lanes × 6 to 10 people/min per lane, an assumption). PedNStream drops arrivals that don't fit into an entrance's first walkway, so "turned away" (arrivals minus queue-walkway inflow) must be 0 on the busiest night. Queue = people on the queue walkway; wait ≈ queue ÷ gate flow |
| Venues as stocks | Venues are origin and destination nodes. Our layer moves people who arrive at a venue into its stock, with a dwell time (stage: until the set ends ± 10 min; bar 5 to 15 min; food 10 to 20; toilets 3 to 8). When the dwell ends, they re-enter as demand at the venue's origin node, with destinations from the choice model. Each step, check how many actually entered (the origin's outflow or `od_tracker.entered`) and keep the rest in the stock: PedNStream drops what doesn't fit |
| Choice model | Logit over destinations: utility = act pull from the act's impact factor (rises 15 min before a set, falls at its end) + base need (bars, food, toilets) − distance − crowding (density a minute ago). People drawn to a stage queue at its entry when it is full. Weights are drawn per night from the range table (`hidden_*`). From 01:30 a growing share heads to the exits |
| Closed loop | Write `net.nodes[v].demand[t+1:]` and `net.od_manager.od_flows[(v, d)][t+1:]` before those steps run (check d). Fallback (open loop): precompute people leaving venues from the line-up before the run |
| Zone values | Venue zone: people = its stock. Walkway zone: people on its links, both directions. Density = people ÷ area_m2 |
| Range table | Starting values; M2 owns them: attendance 34k to 46k; arrival peak 20:30 to 22:30; line-up randomised from the schedule template ([[#Night schedule template]]); behaviour weights ± 30%; response rate 0 to 20%. No weather |
| Roll-outs | `copy.deepcopy` of the network and our layer; copy `np.random.get_state()` into both branches so they see the same random numbers; apply the solution in one branch; run 30 min (180 steps); 5 sampled settings per candidate. Fallback: re-run from 18:00 with the same seed |
| Solutions | pull: raise a venue's utility for a share (the response rate) of people nearby, up to the cap (S01 to S05). info: shift bar choice to a named bar (S06). gate: `back_gate_width` 0 or lower on a venue entry for N min (S07); wider exits (S08). route: stewards widen a walkway's effective width or close one direction (S09). schedule: shift a set (S10). Each starts after `setup_min` and lasts `duration_min` |
| Speed | **Measured 12 Dec, 11:30** (M1's laptop, OD tracking on, 3,420 steps): 15 s a night with 12 OD pairs, but **262 s with 182 OD pairs** (12 venues that send and receive, plus 2 gates). Run time grows with the number of OD pairs, n × (n − 1) for n origin-and-destination nodes. At this speed the 100 nights (D-014) take about 1.5 h on M1's 8 workers or 2.2 h on 4. A speed-up is optional ([[plan-core-machine]] step E5: route choice once a minute, caches, numpy); other options are 20 s steps (links at least 22 m) or fewer venue nodes |
| Windows | `make_nights.py` needs `if __name__ == "__main__":` and a top-level worker function. Seed numpy in each worker: PedNStream draws from numpy's global random generator |
| Layout variants | `twin/layouts.py`: 3 to 6 parameters for M1's search, built from `buildings.csv`: the spot of a few class 3 to 7 buildings (each among a few candidate spots), a bottleneck's width. Class 2 only with emergency access kept; class 1 (a stage's position, a third entrance) only as a separate infrastructure option ([[#Building classes]]) |

### Forecaster design

Flowcharts of this design, next to the author's original pipeline: [[lightgbm-flowcharts]].

| Part | Design |
|---|---|
| Hotspot level (D-019) | What every label, alert, baseline and metric uses (`ml/hotspots.py`, `params.txt [hotspots]`). Stage zones (venues, music spots) are never scored: their audiences stand shoulder to shoulder by design. Every other zone takes the highest of its busiest walkway's density (`walk_density`), its density and its queue wait on the same scale (10 min = amber 4/m², 20 min = red 5/m²) |
| Rows | One per night, scored zone and minute, from 18:15 (15 min of history) to 03:00: 25 of the 30 zones, 1.34 M rows for the 102 nights. Stage crowds still feed the neighbour and Arena features |
| Features (36) | Zone now: density, people, queue, inflow, outflow, walk_density, wait_min, level. History in the same night: level 1, 2, 5, 10 and 15 min ago; mean and max over 5 and 15 min; slope over 5 and 15 min; inflow over 5 and 15 min. Neighbours (zone adjacency from `links.csv`): inflow into adjacent zones over 5 min; highest neighbour density. Line-up: stage_on, min_to_set_start, min_to_set_end and act_impact for the zone, plus the Arena's min_to_set_end and act_impact. Context: t_min, people entered so far, attendance expected, zone type (categorical), area. No weather |
| Never as features | `hidden_*` settings; anything after minute t; anything a real control room couldn't see |
| Labels | Hotspot level at t+10, t+20 and t+30 (regression); level ≥ 4 within 30 min (`amber_soon`, the truth for an alert) |
| Preflight | `train_eval` checks the real feature table before fitting anything and stops on any problem: no `hidden_*` column, no stage row, every label equal to the level h min later, no feature that changes when the second half of a night changes, separate splits, amber in every validation and test split. `--check` runs it alone |
| Point model | `LGBMRegressor` per horizon. Start with `num_leaves` 63, `learning_rate` 0.05, up to 2,000 trees with early stopping after 100 rounds, `min_child_samples` 50, `subsample` 0.8 with `subsample_freq` 1, `colsample_bytree` 0.8, `random_state` = seed. Sample weight 1 + true level, so errors at high levels count more. If training is slow, use every second minute |
| Band | MAPIE 1.6 `ConformalizedQuantileRegressor` around `LGBMRegressor(objective="quantile")`, `confidence_level` 0.8: `fit` on training nights, `conformalize` on validation nights, `predict_interval` |
| P(amber) | Conformal residuals: on validation nights, take residuals r = true − forecast per horizon and group them by forecast band (below 2, 2 to 3, 3 to 3.5, 3.5 to 4, 4 and above). P(amber) = the share of the band's residuals with forecast + r ≥ 4. Check with a reliability plot. If the high bands are off, use `LGBMClassifier` on the amber label with isotonic calibration on validation nights |
| Alerts | Score = the highest P(amber) over the three horizons. The threshold is set on validation nights to the false-alert budget. One alert per zone per episode; an episode ends after 10 min below amber. ETA = the first horizon whose forecast reaches 4 |
| Reasons | SHAP `TreeExplainer` on the alert horizon's model; the top 3 positive contributions; a table in `ml/reasons.py` turns feature names into phrases ("the Arena set ends at 22:20") |
| Matcher | `kb.csv` rows whose zone types include the alert zone's type (or a neighbour's), whose level matches, and whose `setup_min` ≤ minutes ahead − 5. During a night it never proposes moving a class 1 or class 2 building ([[#Building classes]]). Roll-outs rank them |
| Layout search | Objectives: people-minutes above amber (mean over 5 scenario nights), walking distance, and move effort (Σ over moved buildings of (8 − class) × metres moved, so class 7 is the cheapest to move); constraint: no zone above red. Class 1 stays fixed unless the infrastructure option is run separately. If a night takes 30 s or less, Optuna calls the twin directly: about 100 trials on 4 processes, using ask-and-tell (Optuna's `n_jobs` uses threads, which won't speed up PedNStream). Otherwise, train a LightGBM stand-in on 200 twin runs and search that. Confirm the top 3 in the twin |
| Challenger (stretch) | A spatio-temporal graph network on the same features, only if everything is green at 22:00 |

### Versions and set-up details

**Tested on 11 Dec 2026** on Windows 11: a clean Python 3.12.8 environment, and Node 26.4.0 with npm 11.17.0. The workshop setup check passed ("Simulation ran in 0.19s; 9005 people reached a destination"). `npm run build` passed with deck.gl and Recharts imported.

**`requirements.txt`** (in the repo; since 12 Dec it installs PedNStream and the workshop from `third_party/`):

```text
# CROWD PILOT: Python 3.12 (conda env hack26). Tested together on 2026-12-11.
-e ./third_party/pednstream
-e ./third_party/pednstream-workshop
numpy==2.5.5
scipy==1.18.1
pandas==3.1.2
pyarrow==26.0.1
networkx==3.7
matplotlib==3.11.2
PyYAML==6.0.4
tqdm==4.70.1
scikit-learn==1.10.0
lightgbm==4.7.0
MAPIE==1.6.0
shap==0.54.1
optuna==5.1.0
joblib==1.6.0
pytest==9.2.0
ipykernel==7.4.0
ipywidgets==8.1.9
```

**`.gitignore`** (already in the repo since 11 Dec): secrets, `data/`, `outputs/`, media, `node_modules/` and `.cache/`, plus the build block `*.parquet`, `*.joblib`, `*.pkl`, `/models/` and `app/public/map/`. The vault's `05-Tech/data/` is excepted so data cards are committed.

**Dashboard packages:** create-vite 9.4.0 (React template), vite 8.4.2, react and react-dom 19.3.1, `@deck.gl/core`, `@deck.gl/layers` and `@deck.gl/react` 9.4.2, recharts 3.11.3.

**Credits table for the README** (licences checked on 11 Dec):

| Component | Use | Licence |
|---|---|---|
| PedNStream (TU Delft) | Pedestrian network simulator; the base of the twin; modified copy in `third_party/` | MIT |
| pednstream-workshop | Helpers, example networks, setup check; modified copy in `third_party/` | MIT in `pyproject.toml`; no LICENSE file |
| LightGBM | Forecaster | MIT |
| MAPIE | Conformal intervals | BSD-3-Clause |
| SHAP | Reasons | MIT |
| Optuna | Layout search | MIT |
| scikit-learn, NumPy, SciPy, pandas, NetworkX, joblib, ipykernel, ipywidgets | Data and ML tooling | BSD-3-Clause |
| PyArrow | Parquet files | Apache-2.0 |
| Matplotlib | Charts | Matplotlib licence (PSF-based) |
| PyYAML, pytest | Config, tests | MIT |
| tqdm | Progress bars | MPL-2.0 and MIT |
| React, Vite, deck.gl, Recharts | Dashboard | MIT |
| NIBIRU map | Background image; not redistributed | © NIBIRU |

**Known pitfalls**

- pip: PedNStream and the workshop come from `third_party/` (editable). Don't also install them from GitHub: pip refuses two sources for one package.
- PedNStream's examples and its `test_long_corridor.py` call `matplotlib.use('macosx')`: change it to `Agg` to run them on Windows.
- `python -m pytest -q` from the repo root runs our tests only (`pytest.ini`); PedNStream's own tests run from `third_party/pednstream` (see `third_party/README.md`).
- PedNStream can write logs to `outputs/logs/` in the working folder; `outputs/` is gitignored.
- In PowerShell 5.1, `>` writes UTF-16 files that Python can't read as code or CSV: download with `curl.exe -o`, or write with `Out-File -Encoding utf8`.
- Git Bash crashes on long one-liners on the owner's laptop: use PowerShell.
- Keep nights and models in `HACK_DATA`, outside OneDrive, so syncing doesn't slow down writes.
- Run tests as `python -m pytest -q` from the repo root: plain `pytest` doesn't put the repo root on the import path.
