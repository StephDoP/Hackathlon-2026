---
tags: [repo, simulation, digital-twin]
type: repo-card
date: 2026-12-11
verdict: use
---

# PedNStream: the base for our twin

| Field | Value |
|---|---|
| Repo | [WaimenMak/PedNStream](https://github.com/WaimenMak/PedNStream) · paper: [arXiv 2607.01021](https://arxiv.org/abs/2607.01021) |
| Author | Weiming Mai, TU Delft. He is also first author of the synthetic-data forecasting benchmark in our review (Mai et al. 2025, T-ITS) |
| Stars · last push · archived | 4 · 2026-12-04 · no. Version 1.0.0-alpha (CITATION), PyPI `pednstream` 0.0.2a0 (older than GitHub) |
| Code licence | **MIT**, plus a TU Delft copyright waiver. No model weights |
| What it does | Pedestrian flows on a network of walkways and junctions (Link Transmission Model). Each walkway has length, width, free speed and critical and jam densities. It models queues and spillback, and route choice that reacts to congestion (K shortest paths, utility based). Controllers: gates, flow separation, route guidance. Time-varying demand per origin, an OD manager, output handler, matplotlib animation, and a Streamlit + folium dashboard. Bundled networks include Delft, Melbourne, the **SAIL Amsterdam event** and test scenarios |
| What we'd use it for | The physics of the NIBIRU twin: walkway densities, bottlenecks (the level crossing, entry funnels), and the effect of gates and route guidance. Our own code adds the behaviour layer (line-up → time-varying origin–destination demand), venue occupancy, scenarios, roll-outs and the night table |
| Platform | Pure Python ≥ 3.11 (our `hack26` is 3.12). Core dependencies: numpy, scipy, matplotlib, networkx. Optional extras: dashboard (dash, plotly, pandas), video (selenium, opencv), dev (gymnasium, SB3, torch) |
| GPU and VRAM | None (CPU) |
| Install (**pin changed 2026-12-11 evening**) | `pip install "pednstream @ git+https://github.com/WaimenMak/PedNStream.git@4a85236b3c47b17f25c2bfe8d5c0ef35651900a7" pyyaml pandas tqdm`. This is the `od-tracking` commit that the author's own workshop pins and tests. Keep the `.git` in the URL: the workshop declares it that way, and pip refuses to install both when the URLs differ (seen on 2026-12-11). `pyyaml`, `pandas` and `tqdm` are used but not declared. Examples call `matplotlib.use('macosx')`: change it to `Agg` or `TkAgg` on Windows. The old pin `d7ecbda` (`main`, June 2026) is behind. The full pinned set (Python 3.12.8, tested 2026-12-11) is in [[PLAN (WIP)#Versions and set-up details]] |
| Smoke test (2026-12-11, Windows 11, Anaconda Python 3.13, one core) | `examples/delft_exp.py` (298 nodes, 818 walkways, 500 steps of 10 s = 83 simulated minutes, ~55k trips): **18.0 s at `4a85236`**, against 55.7 s at `main`. In both runs it then fails only on the macOS backend line. The workshop's own `check_setup.py`, in a fresh venv: installs and runs in 0.23 s with OD tracking on. Estimate for NIBIRU (about 30 nodes, 60 walkways, 9 h at 10 s steps): **about 20 s per night per core**; measure with OD tracking on at kick-off |
| What the workshop shows (our how-to) | [pednstream-workshop](https://github.com/WaimenMak/pednstream-workshop) `tools.py`: `NetworkEnvGenerator().create_network(dir, od_flows=..., demand_params_overrides=..., link_params_overrides=..., custom_demand_functions=[...])`. **OD weights can be arrays** (one value per step) and **arrivals per origin** come from a custom function. Then `for t in range(1, steps): net.network_loading(t)`. Gates: set `link.back_gate_width` per step (0 = closed). `make_network(corridors, positions, origins, destinations, widths)` writes a `sim_params.yaml`. Output: `net.links[(u, v)].density` over time. `simulation: od_tracking: true` keeps each person's destination |
| Risks | Alpha research code with a single author; branches diverge (`dev` is 61 commits ahead of `main`; `refactor` is active), so stay on the pin. README paths are out of date (`src.utils` → `pednstream.utils`). SAIL demand helper `rl/demand_function.py` is not in the repo. Venues aren't stocks (nodes only pass flow), so our code tracks venue occupancy. **Arrivals that don't fit into an entrance's first walkway are dropped, not queued**: add a queue walkway in front of each gate |
| Verdict | **Use** as a pinned dependency; wrap it rather than fork it. Checks (a) per-origin arrivals and (b) time-varying destination shares are shown working in the workshop. Still to check at 11:00: (c) copying the state and (d) changing an origin's demand mid-run. Code reading suggests both work: `node.demand` and the OD weight arrays are plain numpy arrays read at each step. Fallbacks: re-run from the start with the same seed for (c); an open loop for (d); our own count-based zone model if PedNStream can't run our network by 13:00 ([[PLAN (WIP)]], step 1.1). LightGBM search: [[2026-12-11-lightgbm-crowd-repos]] |

## Candidates compared (2026-12-11)

| Candidate | What it is | Licence · ★ · last push | Fit for us | Verdict |
|---|---|---|---|---|
| **[PedNStream](https://github.com/WaimenMak/PedNStream)** | Pedestrian network-flow simulator in Python, with gates, route guidance and an event network (SAIL) | MIT · 4 · 2026-12-04 | Network = our zones and walkways; fast enough for hundreds of nights; control hooks match our solutions | **Use** |
| [JuPedSim](https://github.com/PedestrianDynamics/jupedsim) | Microscopic 2D simulator (C++ core, Python API) with journeys, stages and queues | LGPL-3.0 · 105 · 2026-12-11 | Very realistic, but too slow for hundreds of 42k-person nights | Stretch: 2D close-up of one hotspot |
| [Mesa](https://github.com/mesa/mesa) (+ mesa-geo) | General agent-based modelling framework with browser visualisation | Apache-2.0 · 4.0k · 2026-12-11 | Solid, but we would write all the crowd dynamics ourselves | Fallback framework |
| [CrowdWalk](https://github.com/crest-cassia/CrowdWalk) | Network-based pedestrian simulator from AIST, with fireworks-festival samples | MIT · 27 · 2026-06-23 | Right idea, wrong stack (Java + Ruby) | Avoid |
| [UXsim](https://github.com/toruseo/UXsim) | Fast mesoscopic **vehicle** traffic simulator | MIT · 267 · 2026-11-10 | Would need adapting from cars to people | Avoid |
| [Menge](https://github.com/MengeCrowdSim/Menge) | Microscopic crowd framework in C++ | Apache-2.0 · 156 · 2025-12-02 | C++, built for robotics and animation | Avoid |
| [crowddynamics](https://github.com/crowddynamics/crowddynamics) | Python multi-agent crowd engine | MIT · 44 · 2022-12-27 | Stale | Avoid |
| [crowdsynthetic](https://github.com/mksimple-blip/crowdsynthetic) | Concert crowd proof of concept (OpenCV): zones, risk, trend prediction, recommendation text | MIT · 1 · 2025-12-26 | A toy, but a useful idea reference for the dashboard | Reference only |
| "crowd digital twin" and "festival crowd" repos from 2026 (e.g. Harshil-Maru/crowd-digital-twin) | Small hackathon-style apps | Mostly no licence · 0 to 3 | No licence means no right to reuse; often YOLOv8 (AGPL) | Avoid |
| [jupedsim-network](https://github.com/PedestrianDynamics/jupedsim-network) (added 2026-12-11 evening) | Coarse network **evacuation** model from Jülich, NumPy only, 0.1 s per run | LGPL-3.0 · 1 · 2026-12-09 | Evacuation only: no 9 h night of movement between venues | Stretch: evacuation check |
| [simonnaulet/music-festival](https://github.com/simonnaulet/music-festival) (added 2026-12-11 evening) | SimPy festival (gates, stages, bars, toilets) + gradient-boosting forecast +30 min | none · 0 · 2026-07-15 | Closest concept, but no licence and no walking network | Reference only |
| [Marius0G/clarion](https://github.com/Marius0G/clarion) (added 2026-12-11 evening) | Romanian hackathon (Craiova, Nov 2026): airport cameras → per-zone LightGBM count correction + Kalman; Unity twin as test bed | MIT · 1 · 2026-11-24 | Different venue and set-up; vision part uses YOLO11 (AGPL) | Prior art: know how we differ |

Companion libraries (dependencies, not forks): LightGBM (MIT, 19k★), MAPIE (BSD-3, 1.7k★), SHAP (MIT, 26k★), Optuna (MIT, 15k★), deck.gl (MIT, 15k★). All were pushed in December 2026.

Method: GitHub search across 18 queries and topics, `gh api` metadata, README and source reading, the PedNStream paper abstract, and a Windows smoke test of the repo's own example outside our repo. Second pass (2026-12-11 evening): about 60 more queries focused on LightGBM crowd forecasting, the author's 19 repos and branches, and a smoke test at the workshop's commit ([[2026-12-11-lightgbm-crowd-repos]]).
