# contracts/

Shared files that M1 (forecaster and matcher), M2 (twin) and M3 (map and dashboard) read the same way. `zones.csv`, `nodes.csv`, `links.csv` and `buildings.csv` are described in `hackstage-brain/PLAN (WIP).md` → Reference → Contracts.

## kb.csv: the knowledge base of solutions

One row per solution. The source of truth for the content is `hackstage-brain/solutionCrowdSpread.md`, which also holds the sources and assumptions behind every number; `kb.csv` holds no source column.

**Format:** UTF-8 without BOM, comma separator, a header row, `\n` line endings, RFC 4180 quoting (a field that contains a comma or a quote is wrapped in `"`, and a quote inside it is doubled), `.` for decimals. An empty field is empty, never `null`, `NA` or `?`.

| Column | Type | Unit or values | Meaning |
|---|---|---|---|
| id | text | `S01` to `S05` | Unique id; cards and recommendations refer to it as `kb_id` |
| solution | text | | What happens, in one line |
| trigger | list | values separated by `,` inside one quoted field | Hotspot types it answers: `venue over capacity`, `walkway jam`, `queue at bars or toilets`, `entrance surge`, `egress wave`. For people only; the matcher does not read it |
| zone_types | list | values separated by `,` inside one quoted field, e.g. `"food,toilets"` | Zone types from `zones.csv` → `type`, written exactly as there (snake_case). Used for matching and, for `pull` and `info`, for the target's type |
| alert_level | text | `amber` or `red` | The alert level the row answers. One level per row |
| setup_min | integer | minutes | From approval to the first effect |
| cap | integer or empty | people | Most people the solution may move. Empty: no fixed head count; the stop condition in `target_rule` applies |
| pull_low, pull_high | number | percent, 0 to 100 | Share of the people concerned who respond (the response rate). `pull_low` ≤ `pull_high` |
| risks | text | | Side effects, and what the twin should check |
| who_acts | text | | The roles that carry it out |
| twin_action | text | `pull`, `info`, `gate`, `route` or `schedule` | How `twin/solutions.py` applies it (PLAN → Twin design → Solutions) |
| target_rule | text | | Where and how the twin applies it, e.g. "quietest venue or music_spot within 450 m walking" |
| duration_min | integer | minutes | How long it stays in effect, counted from the end of set-up |

**Reading it:**
- Python: `pd.read_csv("contracts/kb.csv", dtype={"cap": "Int64"}, keep_default_na=False, na_values=[""])`, then split the lists with `[t.strip() for t in s.split(",")]`.
- Dashboard: `app/scripts/prepare-data.mjs` reads it into `app/public/data/kb.json` and splits `zone_types` on `,`.

**Matcher rule** (PLAN → Forecaster design → Matcher): a row is a candidate for an alert when one of its `zone_types` is the alert zone's type or a neighbouring zone's type (zones are neighbours when one link touches both), its `alert_level` equals the alert's level, and `setup_min` ≤ minutes ahead − 5.

**What "pull share" means per action:**
- `pull` and `info`: the share of people in and next to the hotspot who change destination to the target.
- `route`: the share of walkers going with the flow who take the next shortest path; walkers against a one-way all reroute.
- `gate`: the share of people held or arriving at the gate who go elsewhere (another zone of the same type or the other entrance) instead of waiting.
