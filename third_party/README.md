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

Before any change to PedNStream (12 Dec, 11:00): **62 passed, 1 error**. The error is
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
