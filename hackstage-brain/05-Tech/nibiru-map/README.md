---
tags: [hackstage, crowd-pilot, map, simulation]
type: map
date: 2026-12-12
status: synthetic
---

# NIBIRU 2026 · CROWD PILOT

[Open the comparison](compare.html) in a browser. It starts with the roads and open areas. Choose **Add block** to step through the 96 rows of [buildings.csv](buildings.csv), or **Show all** to see the finished map. Adjust **Map opacity** to compare the trace with the supplied overhead view. **Pedestrian network** shows the routes and junctions. Select or hover over a block to read its ID, name, class and zone.

![Simplified festival plan with seven building classes](map.png)

## Map files

| Use | Files |
|---|---|
| Inspect routes and activity areas before placing any blocks | [Roads SVG](map_roads.svg) · [PNG](map_roads.png) |
| Project synthetic movement on the finished site | [Clean SVG](map_clean.svg) · [PNG](map_clean.png) |
| Present the layout with names and the colour key | [Labelled SVG](map.svg) · [PNG](map.png) |
| Read 30 walkable polygons and their derived areas | [zones.csv](zones.csv) |
| Build the pedestrian graph with 59 nodes and 79 two-way links | [nodes.csv](nodes.csv) · [links.csv](links.csv) |
| Read the 96 individual footprints | [buildings.csv](buildings.csv) |
| Match the reference to the map and draw bends | [map_meta.json](map_meta.json) |

The project copies of the four CSVs live in `contracts/`. The maps and metadata live in `app/public/map/`. Keep these files together as one version. The coordinate system and junctions changed from the earlier illustrated map. The original columns, gate IDs 0–1, venue IDs 2–13 and seven class colours are unchanged. Junctions now use IDs 14–58.

## Reference and scale

This AI-assisted map uses the **1652 × 1169 overhead view** for the road layout. The [official NIBIRU map](https://nibiru.net/harta) and [venue key](https://nibiru.net/harta/harta-oficiala-2026-v2.webp) informed the attraction names, services and classes. The two WC pins in the supplied view are supplemented by the Arena WC in the official guide. A block can represent several adjacent stalls. The layout omits decoration, trees, sponsors, vehicles, camping and off-site businesses. The western lawn is an open attraction.

The Arena audience area (Z03) is a rectangle measuring 128.625 ? 76.875 synthetic metres. The east VIP bar (B37) sits just beyond its right edge. The entrance node and all walking links retain their original positions. Use the updated Z03 and Z23 areas in `zones.csv` for density calculations.

The picture has no scale bar. The assumed scale of **0.375 metres per reference pixel** gives a synthetic window of 619.5 × 438.375 m. The origin is at the top left. X increases to the right and Y increases down. Both clean and roads-only PNGs are 3304 × 2338 pixels. Divide metre coordinates by 0.1875 to position points in either PNG. The corresponding SVG viewBoxes use metres directly. The labelled map has additional margins and a legend.

Road widths, link lengths, footprints, service locations and capacity thresholds are estimates for simulation. The zone thresholds follow the project settings of four and five people per square metre in [[PLAN (WIP)]]. These values have no operational certification.

## Editing the CSVs

1. Edit the roads in [zones.csv](zones.csv), [nodes.csv](nodes.csv) and [links.csv](links.csv). Zone polygons hold the full road surfaces. Each undirected link appears once in ascending node order. The `link_paths_m` entry in [map_meta.json](map_meta.json) stores bends under the same link ID so the existing CSV header stays unchanged. Endpoints come from the node table. A new link with no bends uses a straight segment.
2. Place one footprint per row in [buildings.csv](buildings.csv). Use `polygon` for the vertices in metres, with each point written as `[x,y]`. A building's `zone_id` identifies the area it serves. An optional `node_id` points to public access. Smaller blocks can share a junction. The 14 gate and venue nodes are the active origins and destinations.
3. Rebuild the map, then review the comparison before updating the project copies. The generator recalculates centroids, zone areas, membership lists and lengths along each path. The row ID keys each block's short label in `label_styles`. Review the label positions when moving a block.

Run these commands from this directory in the project's `hack26` environment.

```powershell
python .\generate_map.py --out .\regenerated
python .\verify_simulation.py
```

The first command reads the four CSVs and metadata beside the generator. It writes the rebuilt package to the named folder. With no `--out` it updates the local exports in place. The second command tests the CSVs beside the diagnostic script. The comparison uses `hack-data/map/source/road-reference.png` under the user's home directory or the equivalent `HACK_DATA` location. All static exports and CSV checks work without the reference images.

## Checks on 12 December

The rectangular Arena shares a straight boundary with the approach (Z23). The node and link tables are unchanged. The final map has 30 disjoint walkable zones and 96 non-overlapping blocks across seven classes. All 79 links stay inside their assigned walkable areas. The shortest link measures 14.61 synthetic metres. Each gate and venue has one connecting link.

In a **simulated** 45-minute PedNStream run with seed 2026, 300 people entered at each gate. All 182 ordered origin–destination pairs had routes. All 600 people arrived, every venue received visitors and zero people remained on the links. This checks connectivity and flow accounting for one scenario.

For the earlier map, the engine before the P7 junction fix recorded 551 arrivals and 49 people left on the links. See [[engine-for-the-twin]] for the fix and [[workshop-to-nibiru]] for the simulation interface. The old run used different road geometry.

## Prompt for reproducing this layout

> Generate a flat, top-down 2D festival map for synthetic crowd simulation. Trace the supplied overhead reference in its original orientation and aspect ratio. Use the official NIBIRU venue guide to identify facilities. Build the roads first, including the gate approaches, circular junctions, curved western paths, garden diagonals, market aisles and Arena approach. Keep open audience areas separate. Draw one rectangular audience area in front of Nibiru Arena with both VIP bars outside it. Freeze the road geometry, then place each relevant block individually in the existing CSV format. Use simple rectangles or basic polygons, white ground and light grey paths. Keep one solid fill per class. Use 1 stages and gates #2344A2, 2 safety #BF225D, 3 food and bars #FFAC59, 4 shops #8250BC, 5 WC #65C9F0, 6 fun and sport #18B493, 7 other services #606C80. Keep the 2D view free of perspective, shadows, textures, logos and decoration. Check that blocks never cover paths or each other. Supply a roads-only map, a clean map for overlays and a labelled map with a separate key. Mark estimated dimensions as synthetic.
