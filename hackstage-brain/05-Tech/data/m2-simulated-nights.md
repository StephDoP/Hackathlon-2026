---
tags: [data, m2, simulated, nights]
type: data-card
date: 2026-12-12
real_or_synthetic: synthetic (SIMULATED)
owner: M2
---

# M2 simulated nights: data card and handover

> **Datasets (12 Dec, 17:30).** The **primary realistic dataset will be 100 PedNStream nights** (34k to 50k people; D-014, D-015, D-018), generated once the engine's counterflow fix (P8) passes validation. Until then two zone-model sets exist: the realistic fallback described below (500 nights, `HACK_DATA/nights/`) and the separate 90-100k **scenario** (section below). They are never combined.
>
> **SIMULATED data.** 500 NIBIRU nights plus a sealed demo night and a stress night, made from one night schedule template randomised per seed ([[PLAN (WIP)#Night schedule template]], D-010) and run through a zone-level crowd model (the simple zone model in [[PLAN (WIP)#If we fall behind]]). **Zones come from the NIBIRU 2D map** (`hackstage-brain/05-Tech/nibiru-map/`, commit ef9c382): the map is the reference and is never changed. `twin/map_adapter.py` turns it into `twin/map_zones.csv`, so the dataset's 30 zone ids are exactly the map's (see "Map binding").

| Field | Value |
|---|---|
| Source or generator | `twin/schedule_template.yaml` → `twin/schedule.py` (randomise) → `twin/zone_model.py` (simulate) → `twin/validate.py` (checks); run by `scripts/make_nights.py` |
| Licence / ToS | Ours. Venue names come from the official NIBIRU map (© NIBIRU, not redistributed); artists are generic ("Headliner A") |
| Size, format, location | `HACK_DATA/nights/` (~74 MB): 502 × `night_NNNN.parquet` (~170 KB each, 17,100 rows = 30 zones × 570 minutes), `nights.csv` (132 KB), `lineups.csv` (0.7 MB), `arrivals.parquet` (0.6 MB), `generation.json`. `HACK_DATA/sealed/demo.json`, `stress.json`. Nothing in git |
| Real vs synthetic | Everything is synthetic. Real inputs: the NIBIRU map's zones, walkable areas, paths and stage positions (traced, scale estimated), venue names, two gates, 42k visitors a night, Arena about 30k, open 18:00 to 03:00 |
| Calibration targets | Attendance 34k to 46k (mean 42k, public figure). Peak people inside: 31.8k to 43.9k (median 39.0k). Arena peak: 15.2k to 29.3k (median 21.5k); the map's Arena holds 29.4k at 5.5/m² |
| Seed and config | Night seed = base seed × 1,000,000 + night id (base 0). Ids 1 to 500 ordinary, 501 demo, 502 stress. Split column from `ml.data.split_nights(seed=0)`. `generation.json` stores template and zones hashes |
| Known biases and limits | See "Limits" |
| Retention | Regenerable in about 30 s; delete freely after the event |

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
python -m scripts.make_nights --nights 100 --seed 0 --workers 4             # PRIMARY: 100 realistic PedNStream nights (after P8)
python -m scripts.make_nights --engine zone_model --nights 500 --seed 0 --out ~/hack-data/nights --overwrite   # this zone-model fallback set
python -m pytest -q tests/test_m2_nights.py
```

Same seed, template and zones → identical files (checked on nights 1, 250 and 500). A new `--seed` gives new nights. The 500 files on disk were made by commit `b5ea2a0`; since 17:00 attendance outside the range is drawn again instead of clipped, so a rebuild differs slightly.

## Data dictionary

**Night table** `night_NNNN.parquet`: one row per minute (t_min 0 to 569, 18:00 to 03:29) and zone (the map's 30 zones). Contract columns from [[PLAN (WIP)#Contracts]]:

| Column | Type | Unit / range | Meaning |
|---|---|---|---|
| night_id | int | 1 to 502 | Night |
| t_min, clock | int, str | 0 to 569, "HH:MM" | Minutes since 18:00 |
| zone_id | str | Z01 to Z30 | Zone id, identical to the map's `zones.csv` (Z01 Gate 1 · railway, Z03 Nibiru Arena, …) |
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

**`lineups.csv`**: one row per set: night_id, zone_id, zone_name, slot, tier (headliner, support, opener, comedy, dj), act, start_min, end_min, start, end, impact. 23 or 24 sets a night on 9 stages and music spots (the stress night drops one in the headliner clash). `zone_name` is the template's stage name. Eclipse, Domeniile Mitroi, The Bus and Pizza Mafia are buildings standing on a walkway on the map, so their sets play in that walkway zone: Z30 Fashion Street, Z15 West promenade, Z17 West circle and Z20 Sports crossing.

**`arrivals.parquet`**: night_id, t_min, clock, entrance_zone_id (Z01 NW, Z02 SE), arrivals (people per minute). Sums to `hidden_attendance_actual` per night.

## How a night is generated

1. **Attendance:** tickets ~ normal(42k, 3k) cut to 34k to 46k; actual turnout × 0.93 to 1.04.
2. **Arrivals:** a lopsided bell, rising fast to a peak drawn in 20:30 to 22:30 and tailing off slowly until 01:00; integer counts that add up exactly to attendance, split between entrances.
3. **Line-up:** each slot has a tier; artists are drawn within the tier, biggest stage first, with probability ∝ impact³ (big acts lean to big stages, but not always). Impact factors get per-night noise inside the tier's range. Set times shift by a common stage shift (± 20) plus jitter (± 10), never more than ± 30 min, with a 10-minute changeover.
4. **Crowd (zone model), every minute:** gates let through lanes × scan rate; people end their stay (a set holds its crowd, its end releases it); a share heads home (growing from 01:30, everyone after 03:00); the rest choose a destination with a logit over act pull, needs, distance and crowding a minute ago, weighted by the night's `hidden_w_*`; they walk along the map's shortest path (1.1 m/s, slower when a walkway on it is crowded) and count on every walkway zone it crosses, in proportion to the length on each; people going home walk to the nearest gate; full zones make people queue.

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
| Loads with `ml.data.load_meta`, `split_ids`, `load_nights` unchanged | Pass (8,584,200 rows) |
| Map match | The 30 zone ids are identical to the map's `zones.csv`; all 9 stages play; all 16 walkways carry walkers | Pass |
| Tests | `tests/test_m2_nights.py` (49, on the map's zones) and `tests/test_m2_map_adapter.py` (8, on a toy map); full suite 121 passed |

**Variety and hotspots (500 ordinary nights on the map):** a median of 2 zones reach amber (≥ 4 people/m²) per night, up to 5; 7% of nights stay below amber everywhere, which gives the forecaster negatives. 0.47% of zone-minutes are at amber or above. The stress night reaches jam density at both gates and 4.5/m² at Central Stage.

| Zone (map) | Area m² | Nights with amber | Nights with red |
|---|---|---|---|
| Z04 Central Stage | 1,944 | 88% | 41% |
| Z03 Nibiru Arena | 5,353 | 51% | 4% |
| Z06 The Fool | 241 | 21% | 5% |
| Z01 Gate 1 · railway | 433 | 11% | 8% |
| Z05 Berăria Nibiru | 2,263 | 6% | 0% |
| Z09 Market food court, Z17 West circle (The Bus) | 168, 1,625 | 1% | 0% |

## Map binding

The template names venues; `twin.schedule.zone_ids_by_name()` resolves names to zone ids and fails loudly if a venue is missing. `twin/map_adapter.py` reads the map's contracts (`zones.csv`, plus `nodes.csv`, `links.csv` and `buildings.csv` if present) and writes `twin/map_zones.csv`. Nothing on the map is changed:

| Column | From |
|---|---|
| zone_id, type, area_m2 | Copied from the map, unchanged |
| name | The template's name for stages and entrances ("Nibiru Arena" → "Arena", "Gate 1 · railway" → "Entrance NW", via `ALIASES`; ș/ț typed with a cedilla also match); the map name otherwise |
| map_name | The map name as written |
| region | N, C or S: which third of the line Entrance NW → Entrance SE the zone's label point is in |
| access_walkway, access_how | The nearest walkway zone along the links (`network`), or by label point if the zone has no node (`nearest`) |
| hosts | Template stages the map draws as a building inside this zone (from `buildings.csv`): their sets play here |
| walk_m | Walking distance in metres to every zone along the links (median 238 m, longest 654 m) |
| via | For each destination, the walkway zones the shortest path crosses and the share of the length on each |

When the map changes (run from the repo root, about 1 minute):

```bash
python -m twin.map_adapter --contracts hackstage-brain/05-Tech/nibiru-map   # or contracts/ once the CSVs are copied there
python -m scripts.make_nights --nights 100 --seed 0 --workers 4 --overwrite
python -m pytest -q tests/
```

`make_nights` and the tests use `twin/map_zones.csv` whenever it exists (else `twin/provisional_zones.csv`), and `generation.json` stores its hash. If a stage is renamed on the map, the adapter stops and lists the map's names; add the new spelling to `ALIASES`.

## Scenario: 90,000 to 100,000 people a night (12 Dec)

> **SIMULATED SCENARIO, not the public figure.** M2 decided to train on busier nights: 90,000 to 100,000 people a night instead of NIBIRU's public 42,000. Label every chart and number from these nights "scenario: 90-100k people a night".

| Field | Value |
|---|---|
| Location | `HACK_DATA/scenario_100k/nights/` (sealed demo and stress settings in `HACK_DATA/scenario_100k/sealed/`). The 42k nights above stay in `HACK_DATA/nights/` |
| Engine | Zone model on the 2D map (PedNStream nights wait for the engine's counterflow fix, D-015) |
| Nights | 100 ordinary (ids 1 to 100), demo 101, stress 102; split from `ml.data.split_ids` (70/15/15) |
| Template | `--scenario high_attendance` (the `scenarios` block of the template): `attendance: {min: 90000, max: 100000, mean: 95000, sd: 3000}`; gate lanes scaled x2.4 (Entrance NW 43, Entrance SE 34) so everyone can get in; stress night 120,000. Tickets x turnout is drawn again, not clipped, so no night piles up at 90k or 100k |
| People who came | 90,339 to 99,703 (median 94,172); 9.44 M over the 100 nights |
| Most on site at once | 83,558 to 92,729 (median 87,954) |
| Gate queues | median 17 people, worst night 8,196 (stress night 45,965 by design) |
| Hotspots | every night has amber zones (median 9, up to 14); 2.27% of zone-minutes at amber or above. Central Stage amber on 100% of nights (red 93%), Market food court 99% (81%), WC · Arena 99% (72%), Nibiru Arena 98% (84%; full at 29,439 most nights), WC · north 96%, The Fool 95%, Berăria 82% |

Load it with `HACK_DATA=~/hack-data/scenario_100k` or `ml.data.load_meta(root=Path.home() / "hack-data/scenario_100k")`. Regenerate (about 8 s, identical files): `HACK_DATA=<folder> python -m scripts.make_nights --engine zone_model --scenario high_attendance --nights 100 --seed 0 --out <folder>/nights`. Without `--scenario` the template gives the realistic festival.

## Limits

- **Map scale is estimated.** The map's README assumes 0.375 m per reference pixel, so areas and distances carry that error. Where hotspots appear follows the map's walkable areas: Central Stage (1,944 m²) and The Fool (241 m²) are small for their crowds.
- **No bar or shop zones on the map.** Bars and shops are buildings inside walkways and venues, so people's visits to them are not modelled separately; the four music spots on walkways are.
- **Zone model, not PedNStream.** Walkers are spread over the walkway zones of their shortest path, not simulated link by link: no spillback or route choice. Walkways stay below amber.
- **Not calibrated to real counts.** Behaviour scales (act pull 5, crowding 1.8, distance 0.7, stay times) were tuned so totals and peaks look plausible, not fitted.
- **Assumptions:** 60/40 entrance split, 18 + 14 gate lanes, artist tiers and slot layout.
- Stress night: 50k people, late compressed arrivals, slow gates and a headliner clash; its entrance queues exceed the queue area by design. Report it separately.
