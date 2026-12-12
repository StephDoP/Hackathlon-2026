---
tags: [data, m2, simulated, nights]
type: data-card
date: 2026-12-12
real_or_synthetic: synthetic (SIMULATED)
owner: M2
---

# M2 simulated nights: data card and handover

> **SIMULATED data.** 500 NIBIRU nights plus a sealed demo night and a stress night, made from one night schedule template randomised per seed ([[PLAN (WIP)#Night schedule template]], D-010) and run through a zone-level crowd model (the simple zone model in [[PLAN (WIP)#If we fall behind]]). **Zones are PROVISIONAL** (`twin/provisional_zones.csv`) until the 2D map arrives; see "Map binding".

| Field | Value |
|---|---|
| Source or generator | `twin/schedule_template.yaml` → `twin/schedule.py` (randomise) → `twin/zone_model.py` (simulate) → `twin/validate.py` (checks); run by `scripts/make_nights.py` |
| Licence / ToS | Ours. Venue names come from the official NIBIRU map (© NIBIRU, not redistributed); artists are generic ("Headliner A") |
| Size, format, location | `HACK_DATA/nights/` (~59 MB): 502 × `night_NNNN.parquet` (~130 KB each, 12,540 rows), `nights.csv` (124 KB), `lineups.csv` (0.7 MB), `arrivals.parquet` (0.6 MB), `generation.json`. `HACK_DATA/sealed/demo.json`, `stress.json`. Nothing in git |
| Real vs synthetic | Everything is synthetic. Real inputs: venue names, two entrances, 42k visitors a night, Arena about 30k, open 18:00 to 03:00 |
| Calibration targets | Attendance 34k to 46k (mean 42k, public figure). Peak people inside: 31.5k to 43.9k (median 39.0k). Arena peak: 19k to 34.5k (median 26.7k) against 30k capacity |
| Seed and config | Night seed = base seed × 1,000,000 + night id (base 0). Ids 1 to 500 ordinary, 501 demo, 502 stress. Split column from `ml.data.split_nights(seed=0)`. `generation.json` stores template and zones hashes |
| Known biases and limits | See "Limits" |
| Retention | Regenerable in about 20 s; delete freely after the event |

## How to load (M1)

```python
from ml import data
meta  = data.load_meta()              # nights.csv; hidden_* dropped automatically
ids   = data.split_ids(meta, seed=0)  # train 350, val 75, test 75, demo [501], stress [502]
table = data.load_nights(ids["train"])   # contract night table, sorted by night, zone, minute
```

Extra files, if useful: `pd.read_csv(HACK_DATA/nights/lineups.csv)` (every set) and `pd.read_parquet(HACK_DATA/nights/arrivals.parquet)` (arrivals per minute and entrance). **Never use `hidden_*` as features**; the demo night's are blank in `nights.csv` and live only in `sealed/`.

## How to regenerate

```bash
python -m scripts.make_nights --nights 500 --seed 0 --workers 4             # refuses to overwrite
python -m scripts.make_nights --nights 500 --seed 0 --workers 4 --overwrite
python -m pytest -q tests/test_m2_nights.py
```

Same seed, template and zones → identical files (checked on nights 1, 250 and 500). A new `--seed` gives 500 new nights.

## Data dictionary

**Night table** `night_NNNN.parquet`: one row per minute (t_min 0 to 569, 18:00 to 03:29) and zone (22 provisional zones). Contract columns from [[PLAN (WIP)#Contracts]]:

| Column | Type | Unit / range | Meaning |
|---|---|---|---|
| night_id | int | 1 to 502 | Night |
| t_min, clock | int, str | 0 to 569, "HH:MM" | Minutes since 18:00 |
| zone_id | str | Z01 to Z22 | Zone (provisional ids) |
| people | float (whole numbers) | ≥ 0 | People in the zone at the end of the minute. Venue, bar etc.: people inside. Walkway: people walking to a zone it serves or heading out. Entrance: people queueing on the queue area (at most 6/m²) |
| density | float | people/m² | people ÷ area_m2. Venues, bars and stands admit up to 5.5; entrances up to 6 |
| inflow, outflow | float | people/min | Entering and leaving the zone during the minute. Entrance inflow = arrivals, outflow = people through the gates |
| queue | float | people | Entrance: everyone waiting (including beyond the queue area). Venue: people waiting to get in when full. Bar, food, toilets: people beyond those being served |
| stage_on | float | 0/1, NaN | Set playing now (stages and music spots only) |
| min_to_set_start | float | minutes, NaN | Minutes to the next set's start on this zone |
| min_to_set_end | float | minutes, NaN | Minutes to the end of the set playing now |
| act_impact | float | 0 to 1, NaN | Impact factor of the act playing now, or of the next act between sets, as scheduled |

**`nights.csv`**: one row per night.

| Column | Meaning |
|---|---|
| night_id, seed | Night and its seed (demo: −1; true seed sealed) |
| split | train / val / test (default split, seed 0), demo, stress |
| attendance_expected | Tickets sold (public), 34,300 to 45,900 |
| arrival_profile | early (peak before 21:10), mid, late (after 21:50) |
| headliner_zone, headliner_start, headliner_impact | The night's top act: Arena 255 nights, Central Stage 245 |
| hidden_attendance_actual | People who actually come (turnout 0.93 to 1.04, kept in 34k to 46k) |
| hidden_w_act, hidden_w_need, hidden_w_dist, hidden_w_crowd | Choice-model weights, 0.7 to 1.3 (± 30%) |
| hidden_impact_response | How strongly people respond to impact factors tonight, 0.7 to 1.3 |
| hidden_response_rate | Share who would follow a solution, 0 to 0.2 (for roll-outs; unused by the zone model) |
| hidden_entrance_nw_share | Share arriving at the NW entrance, 0.5 to 0.7 (assumption) |
| hidden_scan_rate | People per minute per gate lane, 6 to 10 |
| hidden_arrival_peak_min, hidden_arrival_rise_sd, hidden_arrival_tail_sd | Arrival curve: peak 20:30 to 22:30 (minutes since 18:00), spread before and after it |

**`lineups.csv`**: one row per set: night_id, zone_id, zone_name, slot, tier (headliner, support, opener, comedy, dj), act, start_min, end_min, start, end, impact. 23 or 24 sets a night on 9 stages and music spots (the stress night drops one in the headliner clash).

**`arrivals.parquet`**: night_id, t_min, clock, entrance_zone_id (Z01 NW, Z02 SE), arrivals (people per minute). Sums to `hidden_attendance_actual` per night.

## How a night is generated

1. **Attendance:** tickets ~ normal(42k, 3k) cut to 34k to 46k; actual turnout × 0.93 to 1.04.
2. **Arrivals:** a lopsided bell, rising fast to a peak drawn in 20:30 to 22:30 and tailing off slowly until 01:00; integer counts that add up exactly to attendance, split between entrances.
3. **Line-up:** each slot has a tier; artists are drawn within the tier, biggest stage first, with probability ∝ impact³ (big acts lean to big stages, but not always). Impact factors get per-night noise inside the tier's range. Set times shift by a common stage shift (± 20) plus jitter (± 10), never more than ± 30 min, with a 10-minute changeover.
4. **Crowd (zone model), every minute:** gates let through lanes × scan rate; people end their stay (a set holds its crowd, its end releases it); a share heads home (growing from 01:30, everyone after 03:00); the rest choose a destination with a logit over act pull, needs, distance and crowding a minute ago, weighted by the night's `hidden_w_*`; they walk 2 to 12 min on the walkway zone that leads there; full zones make people queue.

## Validation report (500 ordinary nights, run 12 Dec)

| Check | Result |
|---|---|
| Contract columns, unique keys, no missing minutes (`ml.data.check_night_table`) | Pass, all 502 |
| Every zone × minute present, no missing values outside the line-up columns, no negative counts | Pass |
| density = people ÷ area; venues ≤ 5.5, entrances ≤ 6 people/m² | Pass |
| Line-up: real stage zones, no artist twice, no overlapping sets, inside 18:00 to 03:30, shifts ≤ 30 min | Pass |
| Ranges: attendance, arrival peak, behaviour weights, response rate | Pass |
| Arrivals add up to attendance; people entering = attendance | Pass |
| Leakage: no `hidden_*` in the public row; demo hidden and seed blank in `nights.csv`; sealed files outside git | Pass |
| Reproducibility: regenerated nights identical; different seeds differ | Pass |
| Loads with `ml.data.load_meta`, `split_ids`, `load_nights` unchanged | Pass (6,295,080 rows) |
| Tests | `tests/test_m2_nights.py` (49) and `tests/test_m2_map_adapter.py` (5, on a toy map); full suite 70 passed |

**Variety and hotspots (ordinary nights):** a median of 2 zones reach amber (≥ 4 people/m²) per night, up to 12; 11% of nights stay below amber everywhere, which gives the forecaster negatives. 0.36% of zone-minutes are at amber or above.

| Zone | Nights with amber | Nights with red |
|---|---|---|
| Central Stage | 73% | 22% |
| The Bus | 36% | 4% |
| Piațeta | 24% | 5% |
| Eclipse | 22% | 5% |
| Bars South | 19% | 2% |
| Arena | 16% | 0% |
| Arena Approach | 12% | 2% |
| Berăria | 10% | 1% |
| Entrance NW | 5% | 2% |

## Map binding (when the 2D map arrives)

The template names venues; `twin.schedule.zone_ids_by_name()` resolves names to zone ids and fails loudly if a venue is missing. `twin/map_adapter.py` reads M3's map tracer exports (`contracts/zones.csv`, plus `nodes.csv` and `links.csv` if present) and writes `twin/map_zones.csv`:

| Column | From |
|---|---|
| zone_id, type, area_m2 | Copied from the map, unchanged |
| name | The template's name for stages and entrances ("Nibiru Arena" → "Arena", via `ALIASES`; ș/ț typed with a cedilla also match); the map name otherwise |
| map_name | The map name as written |
| region | N, C or S: which third of the line Entrance NW → Entrance SE the zone's label point is in |
| access_walkway, access_how | The nearest walkway zone along the links (`network`), or by label point if the zone has no node (`nearest`) |

Switch-over, about 5 minutes once `contracts/` is pulled:

```bash
python -m twin.map_adapter                                   # prints every zone, its walkway and region; fails if a stage is missing
python -m scripts.make_nights --nights 500 --seed 0 --workers 4 --overwrite
python -m pytest -q tests/                                   # the tests now run on the map's zones
```

Once `twin/map_zones.csv` exists, `make_nights` and the tests use it by default, and `generation.json` stores its hash. Zone ids then follow the map (Z01 = Entrance NW, and so on), so retrain on the regenerated nights. Then redo the hotspot table above.

## Limits

- **Provisional zones and areas.** Areas other than the Arena (7,500 m² ≈ 30k at 4/m²) are estimates, so where hotspots appear will change with the real map.
- **Zone model, not PedNStream.** No individual walkways, spillback or route choice; walking is a delay on one walkway zone. Densities on walkways are coarse.
- **Not calibrated to real counts.** Behaviour scales (act pull 5, crowding 1.8, distance 0.7, stay times) were tuned so totals and peaks look plausible, not fitted.
- **Assumptions:** 60/40 entrance split, 18 + 14 gate lanes, artist tiers and slot layout.
- Stress night: 50k people, late compressed arrivals, slow gates and a headliner clash; its entrance queues exceed the queue area by design. Report it separately.
