---
tags: [tech, demo, twin, playground]
type: tech-note
date: 2026-12-13
status: working (7 of 100 nights exported; the rest on demand)
---

# Twin playground: the SIMULATED nights, one after another, on the 2D map

Built 13 Dec, 00:30 to 01:15 (M1's laptop, Claude), for showing the organisers how the twin makes its data.
It plays every ordinary night (1 to 100) on the 2D map: the site fills from 18:00, crowds move along the walkways, stages fill and empty with the line-up, gate queues grow and drain, and hotspots light up. At 03:30 a card sums up the night, the map clears and the next night starts. A counter shows the forecaster's dataset growing by 17,100 rows (zone × minute) a night.

**Everything on screen is SIMULATED** and says so at all times (bottom line, cards, title). Nothing is measured at a real event. The layout is our synthetic, AI-assisted trace of the site, not the official map.

**The map is the team's map** (since 13 Dec, 01:45, at the user's request): `05-Tech/nibiru-map/map.svg`, legend panel included, read live from the repo (the server sends that one file at `/map.svg`, so an edit to it shows on the next page load). The crowds are drawn over it in its own metre frame (its viewBox). Every zone and building shape in the SVG is the polygon the twin uses, to 0.0000 m (a test checks this), so the dots and hotspots land exactly on the map's walkways, audience areas and buildings.

**Dark theme** (13 Dec, 01:55, at the user's request): the page shows a dark copy of map.svg, made in the browser at load time; the file in the repo is not changed. Only the map's light neutral colours change: background, site, walkways, audience areas, the open attraction, the legend panel, and the labels on the ground. Every shape, every building class colour, and every label on a building keep their colours (a label counts as on a building when its centre is inside a coloured polygon: 31 labels, checked one by one). Press M, or use `&map=original`, for the map's own colours; the dots change colour with it.

## Run it (cmd; each line works from any folder)

Both are `python -m scripts....` commands, so they must run in the repo root, which is what the `cd /d` at the start of each line does. Without it: `No module named 'scripts'`.

**Regeneration with visualization:** run both lines, each in its own cmd window. The page plays the nights already made while the export makes more; new nights join the playlist and the tile strip within 4 s.

| Step | Command | Notes |
|---|---|---|
| Visualization: serve and open | `cd /d "C:\Users\s419784\OneDrive - Cranfield University\Desktop\Hackathlon 2026" && C:\Users\s419784\AppData\Local\anaconda3\envs\hack26\python.exe -m scripts.serve_playground` | Opens http://127.0.0.1:8765/ (this laptop only). Ctrl+C stops it. "refused to connect" in the browser means the server isn't running. A tab left open from before needs Ctrl+F5 |
| Regeneration, progress in the window | `cd /d "C:\Users\s419784\OneDrive - Cranfield University\Desktop\Hackathlon 2026" && start "" /affinity FFF /b /wait C:\Users\s419784\AppData\Local\anaconda3\envs\hack26\python.exe -m scripts.export_replays --tested --workers 4 --run C:\Users\s419784\hack-data\runs\20261212-234738_seeds` | As below, with a line per finished night in the window instead of a log |
| Regeneration, minimized with a log | `cd /d "C:\Users\s419784\OneDrive - Cranfield University\Desktop\Hackathlon 2026" && start "replays" /min /affinity FFF cmd /c "C:\Users\s419784\AppData\Local\anaconda3\envs\hack26\python.exe -m scripts.export_replays --tested --workers 4 --run C:\Users\s419784\hack-data\runs\20261212-234738_seeds > C:\Users\s419784\hack-data\export_replays.log 2>&1"` | `--tested` exports only the nights with AI alerts (52; 47 still to do on 13 Dec, about 13 min); without it, all 100 (about 25 min). The time is the PedNStream re-run, about 60 s a night per worker; the page doesn't slow it. `--run` keeps every replay on the official run's alerts, even after a retrain. Progress: `type C:\Users\s419784\hack-data\export_replays.log`; the minimized window closes when it's done. It continues where it stopped; finished nights are kept. It writes to `HACK_DATA\replays\` (about 780 KB a night; outside git) |

Exported so far (13 Dec, 01:30): nights 1, 2, 3, 4, 5, 7 and 30. The user stopped the full export at 7 nights. Nights with AI alerts: 2, 3, 5, 7 and 30.

**Keys**

| Key | Action |
|---|---|
| Space | Pause |
| ← → | Previous or next night |
| ↑ ↓ | Speed: 1, 2, 4, 8 (default), 16, 32 or 60 simulated min per second |
| S | Skip the intro or summary card |
| A | AI alerts on or off |
| M | Map colours: dark copy (default) or the map's own |
| H | Hide the panels (map only) |
| F | Full screen |
| Click a tile | Jump to that night |

**URL options**

| Option | Effect |
|---|---|
| `?tested=1` | Only the nights a forecaster never saw, with its alerts |
| `?nights=30,12,55` | Only these nights, in this order |
| `&speed=16` | Start at this speed |
| `&start=30` | Start at this night |
| `&at=00:56&pause=1` | Jump to a time and pause there |
| `&ai=0` | Hide the AI alerts |
| `&map=original` | Start with the map's own (light) colours |
| `&debug=1` | Show errors and the fps on screen |

**For the organisers:** `http://127.0.0.1:8765/?tested=1&speed=16`. A good night is 30: 7 hotspots, and the AI warned 5 of them ahead (median 7 min), with 3 false alerts. Use F for full screen.

**Best AI nights not yet exported** (scored from the stored night tables, without re-running; 13 Dec, about 02:00):

| Night | Hotspots | Warned | Median warning | False alerts |
|---|---|---|---|---|
| 17 | 10 | 5 | 19 min | 1 |
| 80 | 8 | 5 | 20 min | 2 |
| 57 | 5 | 5 | 12 min | 2 |
| 37 | 7 | 4 | 23.5 min | 2 |
| 34 | 5 | 4 | 15.5 min | 1 |

Export only these with `--nights 17 80 57 37 34` (about 2 to 3 min). They are the best of the 52 AI nights. Across all 52, the AI warned 79 of 168 hotspots (47%), with 109 false alerts; this uses the playground's counting (one seed per night), not the run report's metric. Quote that, not the best nights, and keep a weak night in the playlist (for example 5: 0 of 5 warned).

## What is on the map

| Element | Meaning | Source |
|---|---|---|
| The map itself | `05-Tech/nibiru-map/map.svg`: its dark copy, or its own colours with M | The repo |
| White dots on walkways (dark on the original map) | About 20 people each, walking in their direction of travel (each direction keeps to its own right-hand side) | People per walkway and direction each minute (PedNStream link state at the minute's step). The dots speed up and slow down with the simulated walking speed, played faster so the flow reads at any playback speed |
| Light blue dots in audience areas, bars, WCs and fun zones | About 20 people each, scattered inside the zone | Zone `people` from the night table |
| Amber dots outside a gate | People queuing to get in | Gate backlog (`queue`) |
| Walkway colour, green to red | Busy walkways only, from 1.5 people/m² (both directions together); bands 3, 4 and 5 from `params.txt`. Below 1.5 the map shows through and only the dots move | Link people / (length × width) |
| Pulsing, glowing amber or red zone and label | Hotspot now: the zone's hotspot level is 4+ (amber) or 5+ (red), by D-019 | `ml.hotspots.add_level`; stages are never scored |
| Dashed cyan outline: "AI: hotspot within 30 min" or "amber in ~N min" | A LightGBM alert, then its outcome: "✓ AI warned N min ahead" or "✗ false alert: no hotspot" | `fired_alerts.csv` of run `20261212-234738_seeds`, matched to hotspots by the rule in `ml.evaluate.match` |
| Purple tags | The set playing on each stage | The night's line-up |
| Side panel | On site, walking, queuing, hotspots now and tonight, how many the AI warned, a chart of the night and an event feed | |

## Why it can be trusted (and what it is not)

- **The same nights as the training data.** Each replay re-runs its night on PedNStream from the seed `make_nights` used, then checks it minute by minute against the stored night table. Nights 1 and 30: identical (largest difference 0.0). If a re-run ever differs (for example on another laptop, or after a template change), the summary card says so and the export prints "DIFFERS".
- **The AI is shown only where its test is fair.** Alerts appear only on nights that were in a model's test split; the first such seed of the run is used, 52 of the 100 nights. On the other nights the card says why there are none.
- **The dots are illustrative.** PedNStream simulates flows, not individual people. The people per walkway, the zone counts, the queues and the hotspot levels are exact. Where a dot sits along its walkway and inside a venue is drawn, not simulated.
- **Two different measures.** The walkway glow is the density of one walkway. The hotspot outline is the zone's hotspot level (densest walkway, zone density or queue wait), so the two can differ.

## Files

| File | Owner | What |
|---|---|---|
| `scripts/export_replays.py` | M1 | Re-runs and checks nights; writes `map.json`, `night_NNNN.json` and `manifest.json` |
| `scripts/serve_playground.py` | M1 | Standard-library server on 127.0.0.1; serves only `app/playground/`, the replays and the repo's `map.svg` (tested against path tricks) |
| `app/playground/` (index.html, playground.css, playground.js) | **M3's folder: tell M3** | Plain JS and Canvas 2D, with no build step and no dependencies; dark theme (the recolouring table is `DARK_SVG` in playground.js). Doesn't settle D-003; the replay files can feed M3's dashboard too |
| `tests/test_replays.py` | M1 | 8 tests: walkway people sum to their zone in the night table, which proves the step mapping; replay shape and no NaN; alert matching; the table check; each night's alerts come from a model that never saw it; every map path runs from its link's start to its end; map.svg has the twin's shapes at the same coordinates; server path safety |

Checked on 13 Dec, 01:45: headless Edge screenshots of the repo map at 1600×900 and 1920×1080, 57 to 59 fps with the GPU off; `node --check` and pyflakes clean; 8 of 8 tests pass. Dark theme, 01:55: screenshots at 1920×1080 (dark and `&map=original`) and 1366×768, 56 to 57 fps; `node --check` clean; no Python changed.

## Backup video (optional)

While the page plays full screen: `C:\ffmpeg\bin\ffmpeg.exe -f gdigrab -framerate 30 -i desktop -t 180 -c:v libx264 -pix_fmt yuv420p C:\Users\s419784\hack-data\playground_demo.mp4` records 3 minutes. The on-screen SIMULATED label is part of the recording.

Related: [[EXP-01-hotspot-forecaster-v1]] · [[plan-core-machine]] · [[hour-log]] · [[00-Home]]
