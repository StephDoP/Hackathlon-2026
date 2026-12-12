# third_party: our modified copies of PedNStream and its workshop

We copied both repos here at the commits we tested on 11 Dec, so that we can change their
code directly (D-013 in `hackstage-brain/06-Decisions/decision-log.md`). They are installed
**editable** from `requirements.txt`, so an edit here takes effect the next time Python
starts; no reinstall is needed.

| Folder | Upstream | Commit | Licence | Left out |
|---|---|---|---|---|
| `pednstream/` | https://github.com/WaimenMak/PedNStream | `4a85236b3c47b17f25c2bfe8d5c0ef35651900a7` | MIT (`LICENSE`, © 2025 mmai; TU Delft `WAIVER`) | `docs/_static/network_animation.gif` (9.6 MB), `data/melbourne/` and `data/melbourne_val/` (5.2 MB of Melbourne sensor data, used only by two examples) |
| `pednstream-workshop/` | https://github.com/WaimenMak/pednstream-workshop | `5747607a6eda2f7cee324f2540c56f9bd2377e8f` | MIT as declared in its `pyproject.toml`; upstream has **no LICENSE file** | Nothing |

**Licence note:** PedNStream is MIT: keep its `LICENSE` and credit it. The workshop declares MIT
only in its package metadata. That is fine for the hackathon, with credit. Before any product
use, ask the author to add a LICENSE file, or replace what we use from it with our own code.

## Rules for changing the code

1. Change the code in place. Mark each change with a comment `Hackstage change <id>` (P1, P2, …
   in PedNStream; W1, W2, … in the workshop) and add a row to the change log below.
2. After changing `pednstream/src/`, run its own tests (below): the regression tests compare
   results with upstream's saved baselines, so they show whether a change alters the physics.
   A planned change of results is fine: say so in the change log.
3. Our own code goes in `twin/` and `ml/`, not here.

## Tests

```powershell
python -m pytest -q          # from the repo root: our tests only (pytest.ini)
cd third_party\pednstream
python -m pytest -q --ignore=tests/test_long_corridor.py --ignore=tests/test_network_dashboard_metrics.py
```

Before any change to PedNStream (12 Dec, 11:00), after P1 (12:15), after P2 and P6 (14:20) and after P7 (15:00): **62 passed, 1 error**
(run it without a path: the 62nd test is `scripts/test_video_generation.py`). The error is
`test_create_network_overwrite_dir`, which needs `pytest-mock` (not installed). Two test files
are skipped above:

- `test_long_corridor.py` calls `matplotlib.use("macosx")`, a Mac-only backend, as do most of
  `examples/`. On Windows, use `"Agg"` (no window) or `"TkAgg"` instead.
- `test_network_dashboard_metrics.py` needs `requests` and the other `dashboard` extras.

## Compare with upstream

```powershell
$u = "$env:TEMP\pednstream-upstream"
git clone -q https://github.com/WaimenMak/PedNStream.git $u
git -C $u checkout -q 4a85236b3c47b17f25c2bfe8d5c0ef35651900a7
git diff --no-index --stat "$u\src" third_party\pednstream\src
```

## Change log

| Id | Date | File | Change | Why |
|---|---|---|---|---|
| W1 | 2026-12-12 | `pednstream-workshop/pyproject.toml` | Depends on `pednstream` (our copy) instead of the git URL at `4a85236` | pip refuses two different sources for one package |
| W2 | 2026-12-12 | `pednstream-workshop/src/pednstream_workshop/tools.py`: `make_network()`, new `_corridor_lengths()` and `_refuse_short_links()` | A node can be both an origin and a destination (pairs from a node to itself are skipped). New options: `lengths=` (metres per corridor), `short_links="error"` (refuse every link shorter than `free_flow_speed × unit_time`, listing them all), `demand="zero"` (every origin `constant 0`), `seed=`; then `origin_queue=` (writes `simulation.origin_queue`, P1), `link_defaults=` and `route_choice=` (merged into `default_link` and `path_finder`, so `params.txt` can set them), `sink_capacity=` (writes `simulation.sink_capacity`, P2; refuses a node that isn't a destination with exactly one corridor, and negative rates), `release_turn_remainders=` (writes `simulation.release_turn_remainders`, P7). With the defaults it writes byte-identical files to upstream (checked against the committed copy, 12 Dec, after each addition). Tests: `tests/test_engine.py`, `tests/test_params.py` | Festival venues send and receive people; lengths come from `links.csv`; no made-up arrivals at venues, and no reseeding of numpy by the rush pattern. PedNStream gives a link under half a step of walking 0 steps of travel time; walking one way, people then stay on it until it is crowded (measured: a 5 m link, upstream's floor, held 37 people and 11 never arrived; a 6 m or 11 m link held 7). PedNStream itself is unchanged |
| W3 | 2026-12-12 | `pednstream-workshop/src/pednstream_workshop/tools.py`: `run()`, new `_gate_widths()` | New `run()` arguments: `seed=` (seeds numpy before building and again before the first step, because a rush pattern reseeds it while building), `on_step=` (`on_step(net, t)` before every step, after the scheduled widths) and `gate_widths=` (`{(u, v): metres or steps + 1 values}`, sets `back_gate_width` of that direction only; unknown walkways, wrong lengths and negative widths raise). Without them, `run()` takes upstream's path; the workshop's setup check is unchanged (9,005 people). Tests: `tests/test_engine.py` | The twin's behaviour layer acts during the night (departures, OD weights, service rates, roll-outs), every night needs its own seed, and scanned entrances need a width in one direction (in `sim_params.yaml` a corridor's gate width applies to both). Checks of PLAN 1.1 measured: (a) each gate's arrivals enter on time; (b) OD weights switched at step 30, by arrays or by `on_step` (identical results), moved people from one venue to another; (c) `copy.deepcopy(net)` in `on_step` took 3 ms and repeated the next 30 min exactly with the same random state; a 0.5 m entry let in at most 10 people a step |
| P1 | 2026-12-12 | `pednstream/src/pednstream/utils/config.py`, `ltm/network.py`, `ltm/node.py` | Opt-in setting `simulation.origin_queue`. An origin then sends this step's arrivals plus everyone still waiting, and keeps whoever couldn't enter: `node.backlog` (now) and `node.backlog_series` (after every step). Off by default: then every line runs as upstream, and PedNStream's suite gives the same result (62 passed, 1 error, Delft regression exact) | Upstream drops arrivals that don't fit. Measured: 2,000 people at a gate with a 0.5 m entrance walkway, 453 entered and 1,547 were lost; with the queue all 2,000 entered and arrived (queue peak 1,547, empty after 40 min, conservation exact at every step). A junction origin rounds each turn down, so upstream lost all of 1 person a step split three ways (0 of 60 entered); with the queue all 60 did. OD labels stay conserved: people are labelled when they enter |
| P2 | 2026-12-12 | `pednstream/src/pednstream/utils/config.py`, `ltm/network.py` (`_set_sink_capacities`), `ltm/node.py` | Opt-in setting `simulation.sink_capacity: {node: people per minute}`. That destination then takes in at most `node.sink_per_step` people a step (rate × `unit_time` / 60; the twin can change it during the run, 0 = closed), in whole people, with unused capacity carried over up to one person. Only for destinations with one walkway (leaf nodes); anything else raises. Off by default: then every line runs as upstream, and PedNStream's suite gives the same result | Bars, toilets and full stages serve at a rate, but upstream destinations take in everyone at once (`r = M = 1e6`). Measured: toilets at 4/min with 20/min arriving (200 people) served at most 4 a minute and 40 in 10 minutes, with a queue of up to 164 people on the walkway in front; all 200 served by minute 52 (with P6). Leaves only, because at a junction the node model shares the room between incoming walkways and rounds each share down, which would block small capacities |
| P6 | 2026-12-12 | `pednstream/src/pednstream/ltm/link.py` (`Link.__init__`, end of `cal_sending_flow`) | Opt-in link setting `release_lone_walkers` (in `default_link`). After the smoothing step `floor(0.8 × s + 0.2 × previous)`, a walkway that can send at least one person sends at least one. Nothing else changes: the case only arises when s is 1 and the walkway's sending flow the step before was below 1 (usually 0). Off by default: as upstream (P3 to P5 are reserved for the speed-up) | Upstream's smoothing turns "1 person can leave" into 0 after a step that sent nobody and stores the 0, so the next step repeats it: a lone walker never leaves. Measured on two 60 m walkways, 10 runs each: a group of 1 never arrived, and groups of 2 and 5 lost one person each; at 1 person a step, trips took 219 s instead of 109 s at free flow (11 people on a walkway instead of 6); the toilets above served 199 of 200. With P6: everyone arrives, trips take 110 s, and 200 of 200 are served |
| P7 | 2026-12-12 | `pednstream/src/pednstream/ltm/node.py` (`RegularNode.solve`, classic; new `_release_remainders`), `ltm/network.py`, `utils/config.py` | Opt-in setting `simulation.release_turn_remainders`. A junction still rounds each turn down, then lets each incoming walkway send `floor(sum of its turns)` people, never more than its sending flow: the extra people go to turns drawn in proportion to their remainders (systematic sampling: one random number per walkway that has extras, an exact count, and each turn's expected flow following its remainder), only while the outgoing walkway has room. Off by default: as upstream | Rounding each turn down held back up to one person per turn, so the last people of a flow waited in front of a junction until someone else came (1 person split 0.5/0.3/0.2 sends 0/0/0). Measured (12 Dec): on the NIBIRU map (600 people from the two gates, the map's own diagnostic) 49 people were still on walkways after 90 min, against all 600 arrived by minute 16.7 with P7 (on the final map of 15:05: 61, against all 600 by minute 18.2); on a 2-gate, 4-venue site 7 to 10 people stuck against 0; a venue at a junction sending 1 a step without the queue: 0 of 60 against 60. Turn shares unchanged (OD 60/40 gave 0.600 with and without), no slowdown (90 min on the map: 21.6 s against 23.6 s). Tests check conservation at every step, walkways never below 0 and OD labels kept |
