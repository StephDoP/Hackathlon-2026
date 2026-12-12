# Hackstage 2026 (team repo)

A 24 h AI hackathon by Global Records Group · HALO Events, Bucharest · 12 to 13 Dec 2026.

> **Goal:** CROWD PILOT, an AI digital twin of the NIBIRU resort. It predicts crowd hotspots before they form and recommends subtle, tested fixes to the event team.
>
> **Start here:** [PLAN (WIP)](hackstage-brain/PLAN%20%28WIP%29.md) (the 24 h plan with each person's checklist) · [overview](hackstage-brain/overview.md) (goal, approach, outcome, deliverables)
>
> **Status:** build from **Sat 12 Dec 10:00 to Sun 13 Dec 10:00** (Bucharest), first draft demo at 22:00. Project code is written during the hackathon, as the published rules require.

## Getting started (teammates)

1. Clone the repo (the private GitHub link is in the team chat).
2. Open `hackstage-brain/` in Obsidian: vault switcher → **Open folder as vault**.
3. Read `hackstage-brain/overview.md` and `hackstage-brain/PLAN (WIP).md`, then `hackstage-brain/00-Home.md` for status.
4. If you use Claude Code, start it **from the repo root** so `CLAUDE.md` and the skills in `.claude/skills/` load. For other AI tools, point them at `CLAUDE.md`.
5. Create `.env` with your own keys. Never commit it.

## Layout

| Path | What |
|---|---|
| `CLAUDE.md` | Rules and conventions for AI assistants (and humans) |
| `.claude/skills/` | 7 team skills: vault, sprint, ideas, repos, data, experiments, pitch |
| `hackstage-brain/` | Obsidian vault: brief, research, ideas, decisions, plans |
| `twin/`, `ml/`, `app/`, `pitch/`, `contracts/`, `scripts/`, `tests/` | Created at the 10:00 kick-off (see `CLAUDE.md` §7) |
| `third_party/` | Our modified copies of PedNStream and its workshop, with their licences and a change log |
| `params.txt`, `params.py` | Global parameters (night, split, walking, route choice, engine settings) in one file; `params.py` reads and checks them |

## Third-party components

Every library, model and dataset we use, with its licence and link. Python 3.12 versions are pinned in `requirements.txt`.

| Component | Use | Licence | Link |
|---|---|---|---|
| PedNStream (TU Delft), commit `4a85236` | Pedestrian network simulator; the base of the twin. Modified copy in `third_party/pednstream/` (changes logged in `third_party/README.md`) | MIT | https://github.com/WaimenMak/PedNStream |
| pednstream-workshop, commit `5747607` | Helpers, example networks and the setup check. Modified copy in `third_party/pednstream-workshop/` | MIT in `pyproject.toml`; no LICENSE file | https://github.com/WaimenMak/pednstream-workshop |
| LightGBM | Hotspot forecaster | MIT | https://github.com/microsoft/LightGBM |
| MAPIE | Conformal intervals | BSD-3-Clause | https://github.com/scikit-learn-contrib/MAPIE |
| SHAP | Reasons for each alert | MIT | https://github.com/shap/shap |
| Optuna | Layout search | MIT | https://github.com/optuna/optuna |
| scikit-learn, NumPy, SciPy, pandas, NetworkX, joblib, ipykernel, ipywidgets | Data and ML tooling | BSD-3-Clause | https://scikit-learn.org · https://numpy.org · https://scipy.org · https://pandas.pydata.org · https://networkx.org · https://joblib.readthedocs.io · https://ipython.org · https://ipywidgets.readthedocs.io |
| PyArrow | Parquet files | Apache-2.0 | https://arrow.apache.org |
| Matplotlib | Charts | Matplotlib licence (PSF-based) | https://matplotlib.org |
| PyYAML, pytest | Config, tests | MIT | https://pyyaml.org · https://pytest.org |
| tqdm | Progress bars | MPL-2.0 and MIT | https://github.com/tqdm/tqdm |
| React, Vite, deck.gl, Recharts | Dashboard | MIT | https://react.dev · https://vite.dev · https://deck.gl · https://recharts.org |
| NIBIRU map | Background image; not redistributed | © NIBIRU | https://nibiru.net/harta |

## Team

See `hackstage-brain/08-Team/team.md`.
