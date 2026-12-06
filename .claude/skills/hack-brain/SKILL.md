---
name: hack-brain
description: Read and write the team's Obsidian vault (hackstage-brain/), the long-term memory for the Hackstage 2026 hackathon. Use it at the start of every hackathon session to load context. Also use it whenever someone wants to log progress, save research, record a decision, update the dashboard or write a daily or hour-log entry, or asks "where are we", "what did we decide", "save this", "note this", "log it", "eod" or "wrap up", even if they never say "vault" or "Obsidian".
---

# hack-brain: the team's vault memory

The vault at `hackstage-brain/` (repo root) is how three people and several AI sessions share one memory across a prep week and a 24-hour build. Context is lost between sessions, so anything not written down is effectively forgotten. Keep the vault accurate, short and linked.

## Boundaries

- Use only this vault. The owner's PhD vault (`...\Desktop\PhD\Vault`) and PhD memory are off limits: never read, write or link them from here. The owner explicitly asked for this separation.
- No secrets (API keys, tokens) and no personal contact details of teammates. The vault is committed to git and shared.
- Keep facts and assumptions apart. Mark organiser figures as claims and simulated numbers as simulated, because the jury will ask.

## Folder map

| Path | Holds |
|---|---|
| `00-Home.md` | Dashboard: deadlines, Now/Next/Blocked, recommended idea, map |
| `01-Brief/` | Rules, jury, organiser ecosystem |
| `02-Daily/YYYY-MM-DD.md` | Daily notes (prep week) |
| `03-Ideas/` | Idea board and idea cards |
| `04-Research/YYYY-MM-DD-<slug>.md` | Research notes with sources |
| `05-Tech/` | Repo catalogue, data sources, architecture, `repos/`, `experiments/`, `data/` |
| `06-Decisions/decision-log.md` | D-numbered decisions |
| `07-Pitch/` | Q&A bank, pitch script, demo script |
| `08-Team/` | Roles, laptops, tools (no contact details) |
| `09-Sprint/` | Prep plan, 24 h runbook, Kanban `board.md`, `hour-log.md` |
| `Templates/` | daily, idea-card, decision, repo-card, experiment, research-note, data-card |

## Session start

Do this before anything else in a hackathon session.

1. Read `00-Home.md`, the newest file in `02-Daily/`, `06-Decisions/decision-log.md` and `09-Sprint/board.md`. During the 24 h, also read `09-Sprint/hour-log.md`.
2. Reply with a 5-line status: deadline countdown · decision state · Now · Next · Blocked. Then carry on with the user's request.

## Writing conventions

- Give every note YAML frontmatter with `tags`, `type` and `date`, plus `status` or `confidence` where useful.
- Link generously with `[[note-name]]` (file name without `.md`). Link each new note from at least one existing note, usually `00-Home.md` or the folder's index note, so nothing is orphaned.
- Start from the matching file in `Templates/`. When you write a file yourself, replace Obsidian placeholders such as `{{date}}` and `{{title}}` with real values.
- Prefer tables to prose for comparisons. One idea per note. Put sources as links at the bottom.
- Use absolute dates (2026-12-07), never "tomorrow".

## Operations

| Request | What to do |
|---|---|
| "log", "eod", "wrap up" (prep week) | Append Done, Decisions, Blockers and Next to today's `02-Daily/` note (create it from the template if missing). Update Now/Next/Blocked in `00-Home.md` and tick items on `09-Sprint/board.md` |
| Hour log (during the 24 h) | Append to `09-Sprint/hour-log.md` as `### H+NN (HH:MM) - <who>` followed by 1 to 4 bullets (done, problem, decision). Keep it terse; it becomes the pitch's "how we built it" |
| Decision | Add a row and a section to `06-Decisions/decision-log.md` with the next D-number: context, options, decision, why, consequences. Mirror it in `00-Home.md` if it changes the plan |
| Research capture | Create `04-Research/YYYY-MM-DD-<slug>.md` from `Templates/research-note.md`, with a findings table (source and confidence) and implications for us. Link it from the relevant idea card or `00-Home.md` |
| "Where are we?" | Read the notes listed under Session start and answer from the vault, citing the notes. If the vault is stale, say so and offer to update it |

## Git

The vault lives in the repo. After substantial updates, remind the user to pull, commit and push; don't commit unless asked. If a note has a merge conflict, merge by hand, keep both sides' content and never drop a teammate's entries.
