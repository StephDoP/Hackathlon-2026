# NIBIRU map tracer

A single-file editor (`nibiru_map_tracer.html`) for tracing the official NIBIRU 2D map **exactly as it is** and exporting the map contracts the twin and the dashboard read: `zones.csv`, `buildings.csv`, `nodes.csv` and `links.csv` (PLAN (WIP) → Reference → Contracts, step 0.7, D-011).

- **Owner:** M3 (2D map and building classes). **Main user of the output:** M2 (twin network, behaviour layer, layout variants).
- **Runs:** offline, no install, no libraries. Double-click the file to open it in Chrome or Edge on Windows 11.
- **The layout is never changed.** The tool records where each stand, stage and facility already is. It never groups or moves anything.

## Files and where they go

| File | Where | In git? |
|---|---|---|
| `nibiru_map_tracer.html` | `app/tools/map-tracer/` | Yes |
| `README.md` (this file) | `app/tools/map-tracer/` | Yes |
| `nibiru_map_project.json` (Save project) | `app/tools/map-tracer/` | Yes: geometry only, no image. Anyone can reopen it and keep editing |
| `zones.csv`, `buildings.csv`, `nodes.csv`, `links.csv` | `contracts/` | Yes: the source of truth once pushed. Changes need all three to agree |
| `map_calibration.json` | `contracts/` (helper, not a contract) | Yes: scale, crop and map size in metres |
| `map_cropped.png` | `HACK_DATA\map\` and `app/public/map/` | **No.** © NIBIRU; `app/public/map/` is gitignored |
| The original map screenshot | `HACK_DATA\map\` | **No.** © NIBIRU |

## Coordinates (same as the contracts)

- Metres, origin at the **top-left corner of the cropped map**, x to the right, y **down**.
- `map_cropped.png` is exactly the crop, so on the dashboard pixel (0, 0) = (0 m, 0 m), and `width_m` and `height_m` in `map_calibration.json` give the image bounds for deck.gl's `BitmapLayer`.
- The editor stores geometry in image pixels and converts on export, so changing the scale or crop later updates every coordinate, area and length.

## Workflow

The **Issues** panel on the right lists errors (red) and warnings (amber) at every step. Click a chip in it to jump to the element.

1. **Load map image** (`harta_2d_completa.png`). The image is read from disk only: it is never put in the project file, the autosave or any CSV.
2. **Crop** (step 0): drag a rectangle around the festival site, leaving out the legend panel and the 3D/2D and zoom buttons. Then **Export cropped map (PNG)**.
3. **Scale pair**: click two points whose real distance you measured on OpenStreetMap or Google Maps, then type the metres. Add up to 3 pairs, far apart and in different directions (for example railway to Str. Emil Costinescu, and a north–south distance). The panel shows m/px per pair and the spread: keep it under 10%. The map is an illustration, so a few per cent is normal. Write the spread in the data card.
4. **Overlay** (optional): load the top-down 3D screenshot, set the opacity and **Align (2 points)**: click a feature on the overlay, then the same feature on the map, twice. It is only a visual aid and is never exported.
5. **Entrances (E)**: click the gate, then a point away from the site. This creates the chain outside node → 120 m × 6 m queue → gate node → 12 m gate link → inside junction, plus an `entrance` zone around it. Do it for **Entrance NW** and **Entrance SE**. If the queue runs off the image, drag the outside node closer and type `length_m` = 120 as an override on the queue link.
6. **Buildings**: click an item in the **Legend** panel on the left, then click its marker on the map (Stamp). A footprint of the default size is placed and the panel jumps to the next unplaced item. Drag to adjust; R / Shift+R rotates by 15°; the corner handles resize. LOC (stages), SPT (courts), Hospital and VIP area are drawn with the Polygon tool (the tool switches automatically). Facilities (Bar, Toilet, ATM, …) can be stamped many times and are auto-numbered.
7. **Zones**: pick a name in the **ZONES – checklist** at the bottom of the Legend panel, then draw it with Polygon (P) or Rectangle (B). The dialog suggests a type from the buildings inside; confirm or change it. Corners snap to neighbouring zones so they don't overlap (hold Alt to disable). **Zones must cover every node, link and building.**
8. **Nodes (N)** and **links (L)**:
   - a `venue` node in every destination zone (venue, music_spot, bar, food, shop, toilets, fun_sport): this is where people walk to;
   - `junction` nodes along the walkways;
   - an `exit` node at each entrance (people leave from 01:30);
   - links: click node → node; the chain continues from the last node until Esc. Set the default width in the toolbar. Links must be at least 12 m; red means too short, amber means under 23 m.
9. Fix the errors, **Save project (.json)** (Ctrl+S), then **Export contracts**. The first time, Chrome or Edge asks for a folder (choose `contracts/` in your clone); later exports overwrite the same 5 files. Shift+click picks another folder. Without the folder picker, the files are downloaded instead: rename `zones (1).csv` back to `zones.csv` if needed.

## Shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| V | Select / move | Del | Delete selection |
| S | Stamp legend item | Ctrl+Z / Ctrl+Y | Undo / redo |
| P | Polygon | Ctrl+S | Save project |
| B | Rectangle | F | Fit to screen |
| N | Node | Arrows (+Shift) | Nudge |
| L | Link | Enter / Backspace | Close polygon / remove last vertex |
| E | Entrance wizard | Esc | Cancel drawing / deselect |
| R / Shift+R | Rotate ±15° | Wheel, Space+drag | Zoom, pan |
| ? | Help | Double-click edge / vertex | Insert / remove vertex |

## What the exports contain

The columns are exactly those in PLAN (WIP) → Reference → Contracts. The rules the tool applies:

| Rule | How |
|---|---|
| File format | UTF-8 without BOM, `\n` line endings, RFC 4180 quoting, `.` decimals, empty fields (never `null` or `NaN`) |
| IDs | `Z01…`, `B01…` (B100 and above are fine); `node_id` 0…n in array order; `link_id` = `from_node_to_node` with `from_node < to_node`; each walkway once |
| Zone of an element | The smallest zone containing the node, the link midpoint or the building centroid. Each element belongs to exactly one zone, so `zone_id` columns and `node_ids`/`link_ids` always agree |
| `area_m2` | Walkable area = polygon − footprints of the buildings inside (at least 10% of the polygon); can be overridden. `amber_people` = 4 × area, `red_people` = 5 × area |
| `polygon` | JSON `[[x, y], …]` in metres, corners only (first point not repeated). A checkbox under Export options repeats it if a test wants closed rings |
| Building `name` | Legend code + name: `F17 Pizza Mafia`, `CAFE49 5 To Go`, `FASH1 Porc`, `LOC-A Nibiru Arena`, `MUS-17 Pizza Mafia`, `P-D Lidl`, `Toilet 03` |
| `move_class` and `category` | Class 1–7 from the legend defaults (editable); category always follows the class: 1 stage_gate · 2 safety · 3 food · 4 shop · 5 wc · 6 fun_sport · 7 other. Stages, gates and music spots are class 1 |
| Building `node_id` | Nearest `venue` node in the same zone (or chosen by hand); blank for class 2 (safety) |
| Queue length | From the geometry, or the typed override (queue links only) |

## Validation

| Errors | Warnings |
|---|---|
| No crop or no scale (export is blocked: there are no metres to write) | Network not connected from the entrances; isolated nodes |
| Duplicate IDs | Destination zone without a venue node; walkway zone without links |
| Link shorter than 12 m, or joining missing nodes | No `exit` node |
| Node, link or building outside every zone | Overlapping zones |
| Building without a class 1–7 | Links shorter than 23 m (they block the 20 s time-step fallback) |
| Zone polygon not closed or with zero area | Scale spread above 10% |
| Fewer than 2 `entrance_outside` nodes | Zones outside 20–30; walkway links outside 40–60; legend items not placed |

## For M2: using the files

```python
import json
import pandas as pd

zones = pd.read_csv("contracts/zones.csv")
zones["polygon"] = zones["polygon"].map(json.loads)          # list of [x, y] in metres
zones["node_ids"] = zones["node_ids"].fillna("").map(lambda s: [int(v) for v in str(s).split(";") if v])
links = pd.read_csv("contracts/links.csv", dtype={"link_id": str})
nodes = pd.read_csv("contracts/nodes.csv")                  # node_id = PedNStream index
buildings = pd.read_csv("contracts/buildings.csv", dtype={"node_id": "Int64"})
```

- `nodes.csv` and `links.csv` feed `twin/network.py`. The entrance chains (queue and gate links) are already there.
- `buildings.csv` gives the exact stand positions for the matcher's target rules (for example "quietest bar within 150 m") and for the layout variants (D-011: classes 3–7 movable, class 1 fixed).
- To change the map: open the HTML, load the map image, **Load project** (`nibiru_map_project.json`) or **Import CSV** (the 4 CSVs + `map_calibration.json`), edit, export again. Re-imported positions are rounded to 0.1 m, so areas can move by a few m².

## Known limits

- Tested in headless Chrome on the real map image; the folder picker on Windows was not tested for real (downloads are the fallback).
- The scale comes from an illustrated map, so distances and areas are approximate. Report the spread from `map_calibration.json`.
- After reopening the tool, load the map image again: images are never stored. The autosave lives in the browser's localStorage, so use **Save project** to keep a real copy.
