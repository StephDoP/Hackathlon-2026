---
tags: [hackstage, crowd-pilot, twin, pednstream, handover]
type: tech-note
date: 2026-12-12
status: engine ready (track E, E1 to E4, 14:45; junction fix P7, 15:00); for M2 (twin) and M3 (map)
---

# The engine for the twin: how M2 and M3 use it

> From M1 (core machine). Track E of [[plan-core-machine]] is done: our copies of PedNStream and its workshop in `third_party/` now do what NIBIRU needs. Everything below is tested in `tests/test_engine.py`, and every change is listed in `third_party/README.md`. Global settings live in `params.txt` in the repo root: change values there, not in the code. Background: [[workshop-to-nibiru]].

## The four checks of PLAN 1.1

| Check | Answer |
|---|---|
| (a) Arrivals per gate from our own array | **Yes.** `run(arrivals={0: per_step, 1: per_step})`; each gate's people enter on the step they arrive |
| (b) Destination shares that change over time | **Yes**, two ways with identical results: OD weights as arrays (`od={"0_5": switch(1, 0, 30, steps)}`), or written during the run in `on_step` |
| (c) `copy.deepcopy(net)` for roll-outs | **Yes.** 3 ms on the test site; with the same random state the copy repeats the next 30 minutes exactly. Roll-outs don't need to re-run the night from 18:00 |
| (d) Departures written during the run | **Yes.** In `on_step` at step t, `net.nodes[v].demand[t - 1] += n` sends them at step t |

## Build the NIBIRU network (M2, `twin/network.py`)

```python
import params
from pednstream_workshop.tools import make_network

folder = make_network(corridors, positions, origins=list(range(14)), destinations=list(range(14)),
                      widths=widths, lengths=lengths, names=names,
                      sink_capacity={venue: people_per_minute},
                      folder=folder, **params.network_kwargs())
```

- Corridors, positions, lengths, widths and names come from `contracts/links.csv` and `contracts/nodes.csv`.
- `params.network_kwargs()` adds the night's length (3,420 steps), walking and route choice, zero made-up demand, the entrance queue (P1), the lone-walker fix (P6) and the junction fix (P7).
- The final map (`hackstage-brain/05-Tech/nibiru-map/`, copies in `contracts/`; 59 points, 79 walkways) passes the engine's rules: all 14 gates and venues have exactly one walkway (needed for service rates), and the shortest walkway is 14.6 m (one step of walking is 11 m). The gates enter by walkways 0→14 (7.1 m wide) and 1→25 (7.5 m).
- Speed on the final map: 90 simulated minutes take 5 to 24 s here, so a night is about 35 s to 2.5 min.

## Run a night

```python
res = run(network_dir=folder, arrivals={0: gate_0, 1: gate_1}, seed=night_seed,
          on_step=behaviour, gate_widths={(0, 14): width_0, (1, 25): width_1})
```

| Need | How |
|---|---|
| Arrivals at the gates | `arrivals={gate: people per step}` |
| Scanning rate at an entrance | `gate_widths={(0, 14): width}` limits the way in only; the way out keeps the walkway's width. Width ≈ people per minute ÷ 132 (2 people/m² × 1.1 m/s × 60 s). One number, or 3,421 values (one per step). PedNStream rounds each step to whole people, so check the entered curve (a 0.5 m entry let in 10 a step, not 11) |
| People leaving venues | in `on_step`: `net.nodes[v].demand[t - 1] += n` |
| Destination shares | in `on_step`: `net.od_manager.od_flows[(o, d)][t - 1:] = weight` |
| Service rates | `sink_capacity={venue: people per minute}` when building; in `on_step`: `net.nodes[v].sink_per_step = people per step` (0 = closed, e.g. a full stage) |
| A seed per night | `seed=`: the same seed gives the same night |
| Roll-outs | in `on_step` at step t: `branch = copy.deepcopy(net)` and `state = np.random.get_state()`; later `np.random.set_state(state)` and `branch.network_loading(s)` for each step s |

`on_step(net, t)` runs before every step t (1 to 3,419), after the scheduled gate widths, so it has the last word.

## What to read off

| Quantity | Where |
|---|---|
| Entered at a gate or venue | `net.nodes[n].virtual_incoming_link.cumulative_outflow` |
| Arrived at a gate or venue | `net.nodes[n].virtual_outgoing_link.cumulative_inflow` |
| Queue outside an entrance, or inside a venue waiting to leave | `net.nodes[n].backlog_series` |
| Queue in front of a venue | people on its access walkway: `net.links[(u, v)].num_pedestrians` |
| Density per walkway | `net.links[(u, v)].density` (people/m²) |

Count at the virtual links, not by adding up a node's walkways, which counts through traffic too.

## Known limits

- **Junction rounding: fixed (P7, 15:00).** Upstream, a junction rounded each turn's flow down, so the last people of a flow waited in front of it for good: on the map's own test (600 people from the two gates) 61 people never arrived on the final map, 49 on the earlier one ([[05-Tech/nibiru-map/README|map README]]). With `release_turn_remainders = true` (on in `params.txt`) all 600 arrive by minute 18.2 on the final map, turn shares stay as they were and runs are no slower. Queue clearance and time-to-empty are now meaningful.
- Service rates per venue type and scanning rates per gate aren't set yet: M2 decides them, and they go into `params.txt` with the venue list.

## What M1 needs next

- M2: service rates per venue type (people per minute), scanning rates per gate, then the nights in the agreed format ([[workshop-to-nibiru#3. Handover to the core machine]]).
- M3: nothing new for the engine. The map passes its rules.
