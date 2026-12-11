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
| Install | `pip install git+https://github.com/WaimenMak/PedNStream@d7ecbda107eca41feb3844985bb22e736b06dbe2` (main on 2026-12-11). Examples call `matplotlib.use('macosx')`: change it to `Agg` or `TkAgg` on Windows |
| Smoke test (2026-12-11, Windows 11, Anaconda Python 3.13, one core) | `examples/delft_exp.py` (298 nodes, 818 walkways, 500 steps of 10 s = 83 simulated minutes, ~55k trips): **simulation 55.7 s**. It then fails only on the macOS backend line. Estimate for NIBIRU (about 30 nodes, 60 walkways, 9 h): **about 1 min per night per core** |
| Risks | Alpha research code with a single author; README paths are out of date (`src.utils` → `pednstream.utils`). SAIL demand helper `rl/demand_function.py` is not in the repo. Venues aren't stocks (nodes only pass flow), so venue occupancy is tracked in our code. Speed needs care for thousands of runs |
| Verdict | **Use** as a pinned dependency; wrap it rather than fork it. Fallback: our own count-based zone model if (b) time-varying destination shares or (c) copying the state fails in the first 30 min ([[PLAN (WIP)]]) |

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

Companion libraries (dependencies, not forks): LightGBM (MIT, 19k★), MAPIE (BSD-3, 1.7k★), SHAP (MIT, 26k★), Optuna (MIT, 15k★), deck.gl (MIT, 15k★). All were pushed in December 2026.

Method: GitHub search across 18 queries and topics, `gh api` metadata, README and source reading, the PedNStream paper abstract, and a Windows smoke test of the repo's own example outside our repo.
