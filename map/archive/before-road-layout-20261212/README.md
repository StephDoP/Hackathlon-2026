---
tags: [hackstage, crowd-pilot, map, simulation]
type: map
date: 2026-12-12
status: synthetic
---

# NIBIRU 2026 · CROWD PILOT

![Simplified festival plan](map.png)

Open [the comparison](compare.html) in a browser to fade between the [official plan](https://nibiru.net/harta) and the simplified trace. Toggle labels, zone outlines and the pedestrian network. Hover over a building to see its ID, class and zone.

## Which files to use

| File | Purpose |
|---|---|
| [map.svg](map.svg) and [map.png](map.png) | Labelled 16∶9 presentation with the seven-class key |
| [map_clean.svg](map_clean.svg) and [map_clean.png](map_clean.png) | Same site without margins, text or key. Use these for overlays. |
| [map_meta.json](map_meta.json) | Extent, source crop, units, colours, active nodes and checks |
| [buildings.csv](buildings.csv) | 62 separate physical blocks, with adjacent vendors grouped |
| [zones.csv](zones.csv) | 30 non-overlapping walkable areas for per-minute aggregate data |
| [nodes.csv](nodes.csv) and [links.csv](links.csv) | 50 nodes and 60 two-way connections, each listed once |

The team copies belong in `contracts/` for the four CSVs and `app/public/map/` for the SVGs, PNGs and metadata. Keep the official WebP in `hack-data/map/source/` outside git. The comparison needs this local reference. All other views work without the original.

## Interpretation

The AI-assisted trace follows the [2026 NIBIRU illustration](https://nibiru.net/harta/harta-oficiala-2026-v2.webp) © NIBIRU. The two gates mark the illustrated entrance tents. The A–D stage blocks and adjoining audience space together represent the four principal venues. The west lawn is an open attraction. Only the site and crowd-relevant facilities are shown. Rows of small stalls share a block. Sponsor logos, landscaping, transport, camping and off-site businesses are omitted.

The official illustration has no scale bar. The assumed conversion is **0.30 m per source pixel**. The clean map spans a synthetic 615 × 471 m window. Its upper left corresponds to pixel (1480, 335) of the 3840 × 2016 reference. X increases right and Y down. Multiply source offsets by 0.30 to get metres. Divide metres by 0.15 to get clean PNG pixels. The labelled sheet has extra margins and a legend, so use the clean version for positioning.

Projected footprints, route widths, walking links, audience areas and thresholds are modelling assumptions. Use them only for simulation. Polygon areas drive the project’s density features. `amber_people` and `red_people` follow the four and five times area settings in [[PLAN (WIP)]]. No surveyed measurements or certified capacity figures are implied.

## Running the model

Use gate nodes 0 and 1 plus the 12 venue nodes 2 through 13 as both origins and destinations. Nodes 14 through 49 are junctions. Smaller stands can share an access point. A building’s `node_id` may reference a junction for visual access, while its `zone_id` is the area it serves. Non-public posts have no destination node. Keep class 1 fixed. Restrict changes to class 2 to offline planning with access preserved. See [[workshop-to-nibiru]] and [[decision-log]] D-011.

Run these in the map directory with the team's `hack26` Python environment.

```powershell
python generate_map.py --out .\regenerated
python verify_simulation.py
```

The generator uses the existing NetworkX and Pillow packages and Segoe UI on Windows. The optional `--m-per-px` argument changes the synthetic scale. Rebuild all files together if the scale or layout changes. The generator verifies simple, disjoint polygons, reference IDs, route coverage, connectedness, minimum link length, label separation, SVG and CSV agreement, and PNG integrity.

**Simulation diagnostic, 12 December.** In a 45-minute run with seed 2026, 300 people entered at each gate. PedNStream found routes for all 182 ordered origin–destination pairs. All 12 venues received arrivals. Of the 600 people, 551 arrived and 49 remained on links. At the final step 41 of the 49 were on links where every fractional turn was below one person and rounded down to zero. This test checks connectivity and accounting. Investigate low-flow rounding at junctions before interpreting queue clearance or time-to-empty results.
