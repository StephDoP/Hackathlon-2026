---
tags: [sprint, handover, m2, data, map]
type: handover
date: 2026-12-12
---

# M2 handover: nights on the NIBIRU map (Stefan's Mac, 12 Dec, 15:45)



What the Claude terminal on M2's Mac (Stefan, GitHub popica07) built today, how to use it on another machine, and what M2 does next. Details: [[m2-simulated-nights]] (data card). Plan: [[PLAN (WIP)]]. Engine and core-machine plan: [[engine-for-the-twin]], [[plan-core-machine]].

## State in one table

| Item | State |
|---|---|
| Branch | `popica's-branch`, pushed at 15:35 (`b5ea2a0`). **Not merged to `main`** |
| What the branch holds | `main` (`fdb6002`), all of `Stefan` up to `ef9c382` (map, PedNStream engine E1 to E4, D-012 to D-014; merge `cd85390`), M2's commits `da6e494`, `21926f4`, `b5ea2a0` |
| Dataset | 500 nights + demo (501) + stress (502) on the map's 30 zones, in `HACK_DATA/nights/` (74 MB, not in git); sealed settings in `HACK_DATA/sealed/` |
| Tests | `python -m pytest -q`: 121 passed (M2's 57, M1's data and engine tests included) |
| M1's loader | `ml.data.load_meta`, `split_ids`, `load_nights` read the nights unchanged |

## What was built (all SIMULATED)

| File | What it does |
|---|---|
| `twin/schedule_template.yaml` | One NIBIRU night (D-010): 9 stages and music spots, 24 slots by tier, artists with impact factors 0 to 1, entrances, the range table, the stress night |
| `twin/schedule.py` | Template → one randomised night per seed: attendance 34k to 46k, arrival peak 20:30 to 22:30, set shifts ≤ 30 min, impact noise, behaviour weights ± 30%, hidden settings |
| `twin/zone_model.py` | Minute-by-minute zone model (the plan's "simple zone model"): gate queues, stays held by sets, logit choice over act pull, needs, map walking distance and crowding, walkers spread over every walkway of their shortest path, admission at 5.5/m² with queues, home to the nearest gate from 01:30 |
| `twin/map_adapter.py` | Map contracts → `twin/map_zones.csv`. The map is the reference and is never changed: same 30 zone ids, types and walkable areas; aliases ("Nibiru Arena" → Arena, "Gate 1 · railway" → Entrance NW); stage buildings on walkways host their sets (Eclipse → Z30 Fashion Street, The Bus → Z17, Domeniile Mitroi → Z15, Pizza Mafia → Z20); walking distances and walkway shares along the links |
| `twin/validate.py` | Fails loudly on a bad zones table, line-up, scenario, night table or `nights.csv` |
| `scripts/make_nights.py` | Generates, validates and writes everything; refuses to overwrite without `--overwrite`; seals the demo night |
| `tests/test_m2_nights.py`, `tests/test_m2_map_adapter.py` | Reproducibility, ranges, leakage, sealing, the map adapter (on a toy map) |
| `hackstage-brain/05-Tech/data/m2-simulated-nights.md` | Data card: dictionary, generation, validation, hotspots, map binding, limits |

## The nights on the map (500 ordinary nights)

| Measure             | Value                                                                                                                  |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Rows                | 17,100 a night (30 zones × 570 minutes, 18:00 to 03:30); 8.58 M in total                                               |
| Attendance          | 34k to 46k (mean 41.7k); peak inside 31.8k to 43.9k (median 39.0k)                                                     |
| Line-up             | 23 or 24 sets a night on 9 stages; headliner on the Arena about half the nights                                        |
| Hotspots            | Median 2 amber zones a night (max 5); 7% calm nights; 0.47% of zone-minutes at amber or above                          |
| Amber (red) by zone | Central Stage 88% (41%) of nights · Nibiru Arena 51% (4%) · The Fool 21% (5%) · Gate 1 11% (8%) · Berăria 6%           |
| First 100 nights    | Same mix as the 500; with 70/15/15, the 15 test nights hold 32 to 50 amber episodes for every one of the 5 split seeds |

## Using it on another machine

```bash
git fetch origin && git checkout "popica's-branch" && git pull
pip install -r requirements.txt                       # PedNStream from third_party/, editable (D-013)
python -m scripts.make_nights --nights 500 --seed 0 --workers 4   # same nights, about 30 s; or copy HACK_DATA/nights/
python -m pytest -q
```

The 100 nights of D-014: filter **before** splitting (the `split` column in `nights.csv` was cut over 500).

```python
from ml import data
meta = data.load_meta()
meta = meta[(meta.night_id <= 100) | meta.split.isin(["demo", "stress"])]
ids  = data.split_ids(meta, seed=0)   # train 70, val 15, test 15, demo [501], stress [502]
```

When the map changes: `python -m twin.map_adapter --contracts hackstage-brain/05-Tech/nibiru-map`, then `make_nights ... --overwrite`, then the tests. A renamed stage stops the adapter with the map's names; add the spelling to `ALIASES`.

## For the team to decide or know

- **Engine:** the nights come from M2's zone model on the map, not from PedNStream. M1's plan (D-012, D-014) assumed PedNStream nights at 262 s each. Agree with M1 whether these nights are the training data (they load and pass the contract today) or PedNStream nights replace them later.
- **Retrain:** zone ids are now the map's (Z01 Gate 1 · railway … Z30 Fashion Street), so anything trained on earlier data must be retrained.
- **Calibration gap:** the Arena peaks at a median 21.5k, not 30k. The map's Arena (5,353 m², scale estimated) holds 29.4k at 5.5/m², so 30k is not reachable below red on this map.
- **Limits:** the map's scale is an estimate (0.375 m per pixel); no bar or shop zones on the map, so bar visits aren't modelled; walkways stay below amber; behaviour scales are tuned, not fitted.
- **Housekeeping:** `.obsidian/workspace.json` is committed and changes with every Obsidian session; suggest adding it to `.gitignore` (M1's call).

## Next steps on this machine (M2)

1. **Hand the nights to M1** (copy `HACK_DATA/nights/` or let M1 regenerate) and answer M1's intake check and data-quality report (C3).
2. **Calibration table** `twin/calibration.md` (PLAN 2.3): attendance, peak inside and Arena peak against the public figures, with the Arena gap explained.
3. **`twin/solutions.py`** (PLAN 2.4): each `kb.csv` row becomes a change in the zone model after its set-up time and within its cap. Blocked on `contracts/kb.csv`, which doesn't exist yet; the values in [[solutionCrowdSpread]] are still "?".
4. **`twin/rollout.py`** (PLAN 3.1): snapshot the zone model at minute t and run 30 min with and without each candidate over 5 sampled behaviour settings (never the sealed ones); report peak density, people-minutes above amber, minutes above red and new hotspots. The zone model needs a save/resume of its state for this.
5. **Demo night** (PLAN 3.2): night 501's table is in `HACK_DATA/nights/night_0501.parquet` (its settings stay sealed); precompute the roll-outs at its alert times and write the replays for M3 (`app/public/replays/`).
6. **Stress night and response sweep** (PLAN 4.2): roll-out effect for response rates 0 to 20%.
7. **Merge `popica's-branch` into `main`** when the team agrees, with the team's merge steps.
