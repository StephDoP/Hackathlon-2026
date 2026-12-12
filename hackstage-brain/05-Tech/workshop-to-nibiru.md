---
tags: [tech, twin, pednstream, handover, data]
type: design
date: 2026-12-12
status: analysis for the team; M2 (twin) and M3 (map) decide the details of their parts
---

# From the PedNStream workshop to NIBIRU: what changes

> The workshop is a teaching layer over PedNStream: one network folder, a `run()` helper, arrivals per gate, OD weights that can change over time, route closures, and plots of one short run. For NIBIRU we keep PedNStream and the workshop's patterns, and change the 14 things below. **Since 12 Dec both repos are copied into `third_party/`** (PedNStream at `4a85236`, the workshop at `5747607`) **and we change their code directly** (D-013; change log, licences and tests in `third_party/README.md`). So a change can now go inside PedNStream as well as in our `twin/` code: see section 2b.
>
> **The core machine (M1's laptop) needs the results of only two of these changes:** the generated nights (change 11) and the map contracts (change 1). Section 3 is the handover. Checked against the code on 2026-12-12: workshop `5747607` (`tools.py`, `networks/`) and PedNStream `4a85236` (`ltm/network.py`, `ltm/od_manager.py`, `ltm/link.py`, `utils/network_env_generator.py`, `utils/output_handler.py`). Related: [[pednstream]] · [[lightgbm-flowcharts]] · [[plan-core-machine]].

## 1. What the workshop gives us

| Part | In the workshop | Use for NIBIRU |
|---|---|---|
| Network folder | `sim_params.yaml` (origins, destinations, steps, link defaults, demand, OD weights), with the adjacency inline or in `adj_matrix.npy`; lengths in `edge_distances.pkl`; `node_positions.json`; `names.json`. Amsterdam adds `background.jpg` and `background.json` (the image's extent in map metres) | The same format, generated from our map |
| `make_network()` | Writes a network folder from corridors, node positions, origins, destinations and widths | The pattern for `twin/network.py`, with two limits removed (changes 2 and 3) |
| `run()` | Loads a network; applies OD, demand and link overrides, custom arrivals and gate widths per step; calls `net.network_loading(t)` for every step | The pattern for one night |
| `arrival_plan()` | People per step from people per minute, in 10-minute blocks | Arrivals at the two entrances |
| `switch()`, `ramp()` | OD weights that change over time (one value per step) | Line-up pull (change 7) |
| `open_routes`, `route_plan()` | Gate width 0 on a route's first street while it is closed (`back_gate_width`) | Entrance scanning rate (change 5); gate solutions (change 12) |
| `widen()` | Wider streets as link overrides | Walkway solutions and layout variants |
| `Result` | Density per corridor (both directions), people entered and arrived, turned away, KPIs, maps, animation | Debugging only; the night table replaces it (change 11) |
| Example networks | Station Square (7 corridors, 50 min); Amsterdam Centraal to Museumplein (112 nodes, 124 corridors, 2 h) | Test networks on the core machine |

## 2. What changes for NIBIRU

| # | Change | Why | How (PedNStream hook) | Owner |
|---|---|---|---|---|
| 1 | Our network from the 2D map | The workshop's networks are a toy square and an Amsterdam street network | `contracts/nodes.csv` and `links.csv` (from M3's map) → `sim_params.yaml`, `adj_matrix.npy`, `edge_distances.pkl` and `node_positions.json` in `twin/networks/nibiru/` (since W2, `make_network(..., lengths=...)` can write all of it from the contracts: `sim_params.yaml` with the adjacency and lengths inline, plus `node_positions.json`), with the map's extent like Amsterdam's `background.json`. The © map image stays out of git | M3 (map) → M2 |
| 2 | Venues are both origin and destination | `make_network()` refused a node that is both. PedNStream itself allows it: its OD manager skips only the pair from a node to itself | **Done in the engine (W2, 12 Dec):** `make_network()` accepts such nodes and skips the pairs from a node to itself. Keep each venue a leaf node on a short access walkway, so everything flowing in is an arrival and everything flowing out a departure | M1 (engine, done); M2 (venue layout) |
| 3 | Every link at least one step of walking long (11 m at 10 s steps) | `make_network()` lifts short links to 5 m, but PedNStream rounds walking time to whole steps: a link under 5.5 m gets 0 steps, and walking one way people stay on it until it is crowded (measured 12 Dec: 37 people on a 5 m link, 11 never arrived) | **Check done (W2):** `make_network(short_links="error")` lists every link shorter than one step. Merge short segments on the map | M1 (check, done); M3 (map) |
| 4 | A whole night | The workshop runs 50 min to 2 h (300 to 720 steps) | `simulation_steps: 3420` (18:00 to 03:30); every arrival and OD array has 3,421 values | M2 |
| 5 | Queues at the entrances | PedNStream drops arrivals that don't fit into the first link (the workshop's "turned away"; measured 12 Dec: 1,547 of 2,000 lost at a narrow entrance) | **Done in the engine (P1, 12 Dec):** `origin_queue = true` in `params.txt`, or `make_network(origin_queue=True)`. People who can't enter wait; the queue per step is `net.nodes[g].backlog_series`. No queue walkway needed. The gate link's `back_gate_width` still follows the scanning rate (set per direction at run time, E4) | M1 (engine, done); M2 (scanning rate) |
| 6 | Arrival curve over the night | The workshop uses a single peak | `arrival_plan()` from the night's attendance and arrival profile; departures grow after 01:30 | M2 |
| 7 | The line-up drives where people go | The workshop's OD weights are set by hand | OD weights per step from the night schedule: a stage's weight follows its act's impact factor, rising 15 min before a set and falling at its end; bars, food and WC have a base need ([[PLAN (WIP)#Night schedule template]]) | M2 |
| 8 | People stay at a venue, then leave | A PedNStream destination absorbs people | When a dwell time ends, the behaviour layer adds the people back as demand at the venue (`net.nodes[v].demand[t+k]`), with destinations from the choice model (check d). Fallback: precompute departures from the line-up | M2 |
| 9 | Queues at stages, bars and WC | Not in the workshop | **Done in the engine (P2, 12 Dec):** `make_network(sink_capacity={venue: people per minute})`; people queue on the access walkway by themselves, so no queue link is needed. During the run `net.nodes[v].sink_per_step` (people per step) changes it, e.g. 0 while a stage is full. Venues must be leaf nodes. Service rates per venue type are M2's (they go into `params.txt` with the venue list) | M1 (engine, done); M2 (rates) |
| 10 | About 100 different nights (D-014) | The workshop runs one scenario at a time, and PedNStream draws from numpy's global random generator | A runner that seeds numpy per night inside each worker process (Windows needs `if __name__ == "__main__":`), and writes `nights.csv` with the `hidden_*` settings | M2 |
| 11 | One table per night, per zone and minute | `Result` holds 10 s link series in memory. PedNStream's `OutputHandler` writes them as JSON: tens of MB a night at our size, several GB for 100 nights | At the end of each night: zone people = people on its links (both directions) or the venue's stock; density = people ÷ area; inflow and outflow per minute. Write `night_NNNN.parquet` (well under 1 MB) | M2 (M1 can supply the function) |
| 12 | Solutions in the twin | The workshop only closes routes and widens streets | `kb.csv` actions as gate widths, OD pull and link widths, each starting after its set-up time; roll-outs on a `copy.deepcopy` of the network | M2 |
| 13 | Layout variants | None in the workshop | Moves of class 3 to 7 buildings from `buildings.csv` ([[PLAN (WIP)#Building classes]]) | M2, M1 |
| 14 | What people see | Matplotlib maps and animations | The dashboard reads replay JSON; the workshop's plots stay useful for debugging | M3 |

## 2b. Changes that are simpler inside the copied code

Now that the code is ours to edit (`third_party/`), four changes are smaller inside PedNStream or the workshop than around them. Each one gets an id in `third_party/README.md`, and PedNStream's regression tests show whether its results change. **Since 11:30, M1 makes the first three in the engine** (track E in [[plan-core-machine]]: W2, P1, P2), together with a speed-up (P3 to P5) and a per-step hook in `run()` (W3); M2 decides how the twin uses them.

| Change (section 2) | Inside the copied code | Instead of | Trade-off |
|---|---|---|---|
| 2, 3 | Workshop `make_network()`: drop the origin-and-destination check; raise an error for links shorter than one step of walking, instead of rounding them up to 5 m | Writing our own builder from scratch | Two small edits; our builder can then call `make_network()`. **Done: W2 (12 Dec)**, as options `short_links="error"`, `demand="zero"`, `lengths=` and `seed=`; the defaults are unchanged |
| 5 | PedNStream `ltm/node.py`, `assign_flows()`: an origin sends only this step's arrivals (`self.demand[time_step - 1]`) and loses what doesn't fit. Carry the rest over as a waiting queue: send arrivals plus backlog, keep what wasn't sent | A 120 m queue walkway in front of each gate | Exact queue counts and a simpler network, but the queue isn't drawn on a walkway. Results change only when an origin is full. **Done: P1 (12 Dec)**, opt-in setting `simulation.origin_queue`; it also stops a junction origin losing small flows to rounding |
| 9 | Same function: a destination can receive without limit (`r[j] = self.M`). Give bars, WC and stage entries a service rate instead, so people queue on the access walkway by themselves (LTM spillback) | A separate queue link with a gate width | Fewer links and natural queues; needs a capacity per destination node in the config. **Done: P2 (12 Dec)**, opt-in setting `simulation.sink_capacity`, leaf venues only. It showed an upstream bug (a lone walker never leaves a walkway), fixed as opt-in P6 |
| 8 | Keep it in `twin/`: write `node.demand[t + k]` during the run | Changing PedNStream | No engine change, unless check (d) fails |

## 3. Handover to the core machine

For training, evaluation and interpretation, the core machine needs only the generated nights and the map contracts.

| Item | From | Format and place | Used for | When |
|---|---|---|---|---|
| Night tables | M2 | `night_NNNN.parquet`, one per night, with the contract columns ([[PLAN (WIP)#Contracts]]) | Everything | The first night as soon as the twin runs; then the about 100 nights (D-014). No clock targets on the core machine |
| `nights.csv` | M2 | One row per night: seed, split (`demo` and `stress` marked), headliner, `hidden_*` settings | Splits. The hidden settings serve error analysis only, never as features | With every delivery |
| `zones.csv` | M3 | `contracts/`, via git | Zone type and area (features); zone ids | Contracts v1 |
| `nodes.csv`, `links.csv` | M3, with M2 | `contracts/`, via git | Which zones are neighbours (features) | Contracts v1 |
| `buildings.csv` | M3 | `contracts/`, via git | The layout search only | Contracts v1 |
| Demo night | M2 | Its night table only, never its settings | The sealed demo | 21:00 |
| Twin code | M2 | `twin/` on `main` | Roll-outs and layout runs, later | After 18:00 |

Not needed on the core machine: the map image (© NIBIRU), PedNStream's raw link output, the replays.

**How the nights travel:** never through git. M2 zips the nights folder (roughly 20 to 60 MB for 100 nights) and passes it on the USB stick or through a shared folder. M1 unzips it to `HACK_DATA\inbox\<name>\` and runs the intake check ([[plan-core-machine]]). Contracts travel through git: `git fetch`, then `git merge origin/main`.

## 4. Risks found in the code

| Risk | Where | What to do |
|---|---|---|
| Venue nodes rejected | `make_network()` | Our own builder (change 2) |
| Links shorter than one step of walking | `make_network()` keeps links of 5 m | At least 12 m (change 3) |
| Arrivals silently dropped | PedNStream origins | Queue walkways; check that turned away is 0 on the busiest night |
| Identical random numbers in every worker, or custom demand left unseeded | numpy's global generator | Seed each night inside its worker |
| Huge outputs | `OutputHandler` writes JSON | Aggregate to the night table inside the run |
| Run time for 3,420 steps | Grows with links, OD pairs and OD tracking | Measured on the core machine: [[plan-core-machine#Machine set-up]] |

## Sources

- Workshop, commit `5747607`: https://github.com/WaimenMak/pednstream-workshop (`src/pednstream_workshop/tools.py`, `networks/`)
- PedNStream, commit `4a85236`: https://github.com/WaimenMak/PedNStream (`ltm/network.py`: `_create_origin_destination`, `network_loading`; `ltm/od_manager.py`: `init_od_flows`; `ltm/link.py`; `utils/network_env_generator.py`: `load_network_data`; `utils/output_handler.py`)
