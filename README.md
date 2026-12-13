# CROWD PILOT: the data (branch `data`)

Everything the NIBIRU twin and the hotspot forecaster produced at Hackstage 2026 (12 to 13 Dec 2026),
handed to the organisers. The code is on the `Stefan` branch.

**SIMULATED: every night here comes from the PedNStream twin of NIBIRU. Nothing is measured at a real
event.**

| Folder | What it holds |
|---|---|
| `nights/` | The 102 night tables in use (100 ordinary nights, demo night 101, stress night 102): 18:00 to 03:30, every zone every minute. Also `nights.csv`, `lineups.csv`, `arrivals.parquet`, `generation.json`, `delivery.json`, `quality.csv` and `quality_report.md` |
| `nights_replaced_20261212-204651/`, `nights_replaced_20261212-220759/` | Earlier versions of `nights/`, replaced on 12 Dec (kept for the record) |
| `inbox/` | Night deliveries as received: `crowdpilot_nights_100/` and its zip, `m2_zone_model_b5ea2a0/`, `nights_m1/` |
| `runs/` | The forecaster's runs. `20261212-234738_seeds` is the official one: 5 splits of the 100 nights, 15 LightGBM models (`models/`), `alerts.csv`, `errors.csv`, `fired_alerts.csv`, `report.md` and the charts (`charts/`). `20261212-232027_seeds` was superseded by it; the `_quick` runs are one-split checks |
| `replays/` | Nights re-run for the twin playground, with the walkers' positions (`manifest.json`, `map.json`, one file per night) |
| `map/` | The team's tracing of the site map: `compare.html` and two earlier versions in `archive/`. The overlays point to the official map, which is not included |
| `media/` | `dataGeneration_playgorund.mp4`: a recording for the presentation video |
| `check_setup.py` | The environment check |

Not included:

- `sealed/`: the hidden settings of demo night 101 and stress night 102, kept sealed until the final demos are over.
- `map/source/`: the organisers' official NIBIRU map and a road reference image.

Results and how to read them: `hackstage-brain/05-Tech/experiments/EXP-01-hotspot-forecaster-v1.md` on the `Stefan` branch.
