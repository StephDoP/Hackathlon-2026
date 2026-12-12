# Hackstage 2026: team repo (instructions for Claude Code and other AI tools)

> A 24 h AI hackathon by Global Records Group · HALO Events, Bucharest · 12 to 13 Dec 2026 · team of 3.
> Brief: build anything that grows audience, engagement or views, or gives artists, talents and clients a better service. Our focus: **NIBIRU** and **Beach, Please!**
> **Goal (D-002, refocused in D-008):** CROWD PILOT, an AI digital twin of NIBIRU that predicts crowd hotspots before they form and recommends subtle, tested fixes to the event team. See `hackstage-brain/overview.md` and `hackstage-brain/PLAN (WIP).md`.
> Status and decisions live in the vault. Start every session by reading `hackstage-brain/00-Home.md`.

## 1. Hard rules

1. **No project code before the event.** The organisers allow the idea, research and plan to be prepared, but the project's code must be written during the 24 h. Before H0, write only notes, plans, prose and environment setup. Don't scaffold app, pipeline or model code here before then, even if asked casually; point to this rule instead.
2. **Separate from the PhD.** This repo and vault are independent of the owner's PhD workspace (`...\Desktop\PhD\`). Never read from, write to or link into the PhD vault, PhD code or the PhD Claude memory from a hackathon session. The owner's PhD skills (`end-of-day-logger`, `morning-briefing`, `meeting-prep`, `research-pipeline`, `knowledge-collector`, `notebooklm-research`, `related-work-integrator` and similar) also show up here because they are installed for the user, but they write to the PhD vault, so never use them in this repo; use `hack-brain` for logs, briefings and research notes. On the owner's machine, `.claude/settings.local.json` blocks Claude's file edits in the PhD folder and PhD memory as a backstop.
3. **Secrets** go in `.env` (gitignored). Never commit keys, paste them into notes or print them in logs.
4. **Data, media and weights** live in `C:\Users\s419784\hack-data\` (env var `HACK_DATA`), outside OneDrive and outside git. The repo itself sits in OneDrive, so keep it light.
5. **Licences:** check before adding a dependency (`repo-scout` skill). Avoid AGPL code and non-commercial weights in the core, because the organisers may want to turn the project into a product (12-month priority clause). Credit every third-party component in the README table.
6. **AI-content labelling:** EU AI Act Art. 50 has applied since 2 Aug 2026. Label AI-generated or AI-modified media, prefer real footage and real creators, and never build fake fan personas.
7. **Honesty:** label synthetic data and simulated results on every chart, always show a baseline, and never present simulated uplift as measured.
8. **Permission prompts may be off.** `Hackathon Claude.bat` starts Claude with `--dangerously-skip-permissions`, so nothing asks before acting. Ask in chat before deleting files, rewriting git history, pushing, publishing, or changing anything outside this folder.

## 2. Team

| Member | Profile | Default ownership |
|---|---|---|
| Member 1 (repo owner) | AI, maths, aerospace; RL PhD | Learning loop, evaluation, music analysis |
| Member 2 | AI MSc, cybersecurity | Engagement model; trust layer (C2PA, labels, secrets) |
| Member 3 | IT, vibecoding | Pipeline orchestration, UI, demo machine |

Details: `hackstage-brain/08-Team/team.md`.

## 3. The vault is the team brain (`hackstage-brain/`)

- **Read first:** `00-Home.md` (status), the latest `02-Daily/` note, `06-Decisions/decision-log.md`, `09-Sprint/board.md`.
- **Write:** YAML frontmatter (tags, type, date) on every note; `[[wikilinks]]` to related notes; templates from `Templates/`; update the Now/Next/Blocked section of `00-Home.md` when status changes; give each decision a D-number in the decision log.
- **Folders:** 01-Brief · 02-Daily · 03-Ideas · 04-Research · 05-Tech · 06-Decisions · 07-Pitch · 08-Team · 09-Sprint · Templates.
- Use the `hack-brain` skill for vault reads and writes.

## 4. Skills (`.claude/skills/`)

| Skill | Use it for |
|---|---|
| `hack-brain` | Vault memory: session start, logging, decisions, research capture |
| `hack-sprint` | Running the 24 h: stand-ups, scope cuts, feature freeze, demo readiness |
| `idea-forge` | Ideas, scoring, prior-art checks, application text, pivots |
| `repo-scout` | Vetting repos, models and APIs (licence, Windows, 8 GB GPU) |
| `data-forge` | Real data first; synthetic data with data cards |
| `train-and-prove` | Experiments with baselines and seeds; honest upward-trend charts |
| `pitch-demo` | Pitch, demo script, backup video, jury Q&A |

## 5. Working style

- Be concise and direct. Use tables for comparisons. Show options with trade-offs, then recommend one.
- Give honest feasibility assessments: say what won't fit in 24 h.
- Code (during the event only): concrete and runnable, versions pinned, short functions, no dead code, every script runnable from the repo root.
- Keep shell commands short. Git Bash on the owner's laptop crashes on long one-liners; PowerShell is also available.

## 6. Environment (owner's laptop)

| Item | Value |
|---|---|
| OS | Windows 11 Enterprise |
| CPU / RAM / GPU | i7-13700H / 64 GB / RTX 4060 Laptop 8 GB (driver 621.14) |
| Python | Anaconda (`conda` on PATH: `C:\Users\s419784\AppData\Local\anaconda3`); project env `hack26` (Python 3.12.16 from conda-forge, `PYTHONUTF8=1`) created on 2026-12-12 with step 0.3 in `hackstage-brain/PLAN (WIP).md`; LightGBM trains on the CPU (the pip build has no GPU support) |
| Node | v26 |
| ffmpeg | `C:\ffmpeg\bin\ffmpeg.exe` (2025-02 build) |
| GitHub | `gh` CLI authenticated |
| Thermal | Heavy jobs at most 3 or 4 workers; on AC power; sleep disabled |

Teammates' machines: see `08-Team/team.md`.

## 7. Build-time layout (create at H0, not before)

One owner per folder (see `hackstage-brain/PLAN (WIP).md`):

```
twin/       digital twin: PedNStream network, behaviour layer, scenarios, roll-outs (M2)
ml/         forecaster, matcher, evaluation, layout search (M1)
app/        dashboard (M3; stack in D-003)
pitch/      slides, demo script, video assets (M3)
contracts/  shared formats all three agree on: zones, links, knowledge base, card, replay
scripts/    runnable scripts: run a night, make nights, build the demo
tests/      smoke tests for the demo spine
third_party/  our modified copies of PedNStream (4a85236) and pednstream-workshop (5747607)
params.txt    global parameters (TOML syntax); change values there, not in code. params.py loads and checks them
```

Install third-party code as dependencies; don't copy it. If a repo must be vendored, put it in `third_party/` with its LICENSE and list it in the README. PedNStream and its workshop are vendored this way (D-013) and installed editable from `requirements.txt`: mark every edit there `Hackstage change <id>` and log it in `third_party/README.md`.

## 8. Key dates

- Application: **Mon 7 Dec, 23:59 Bucharest (21:59 UK)**.
- Team places final: Tue 8 Dec, 23:59 Bucharest.
- Build: **Sat 12 Dec 10:00 to Sun 13 Dec 10:00** (Bucharest); first draft demo **Sat 22:00**; final demos Sun 13 Dec.
