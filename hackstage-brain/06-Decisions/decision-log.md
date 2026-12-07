---
tags: [decisions]
type: decision-log
date: 2026-12-05
---

# Decision log

| ID | Date | Decision | Status |
|---|---|---|---|
| D-001 | 2026-12-05 | The hackathon has its own repo and Obsidian vault; the PhD workspace is untouched | **Decided** |
| D-002 | 2026-12-06 | Challenge and idea: Live & Festivals, CROWD PILOT as a 2D crowd twin of NIBIRU ([[goal-nibiru-crowd-twin]]) | **Decided** |
| D-003 | before 2026-12-12 | UI stack | OPEN |
| D-004 | due 2026-12-07 | Captain (receives the invitation; their details go on the form) | OPEN |
| D-005 | before 2026-12-10 | API providers and budget caps | OPEN |
| D-006 | ASAP | May we write project code before the event? | **OPEN** (ask the organisers; rule 1 applies until then) |
| D-007 | before 2026-12-12 | Simulation engine | OPEN (leaning: zone model for training, JuPedSim 2D close-up as a stretch) |
| D-008 | 2026-12-06 | Focus: proactive hotspot prevention with subtle, tested fixes; AI = forecaster + RL agent ([[overview]]) | **Decided** |

---

## D-001: Separate repo and vault for the hackathon

- **Date:** 2026-12-05 · **Status:** decided
- **Context:** The owner's PhD vault (`Desktop\PhD\Vault`) must stay untouched by hackathon work.
- **Decision:** All hackathon work lives in `Desktop\Hackathlon 2026` (git repo) with its own vault `hackstage-brain/`, its own `CLAUDE.md` and project skills in `.claude/skills/`. Heavy data goes in `C:\Users\s419784\hack-data\`, outside OneDrive.
- **Consequences:** Start Claude Code sessions for the hackathon from the repo folder. Teammates get the vault and skills via git.

## D-002: Challenge and idea for the application

- **Due:** Mon 7 Dec, 23:59 Bucharest (21:59 UK)
- **Options:** [[idea-A-encore]] (4.65), [[idea-B-afterglow]] (4.10), [[idea-C-crowd-pilot]] (4.05); full list in [[idea-board]].
- **Recommendation (2026-12-05):** A, ENCORE, under **Live & Festivals**. It covers the brief (views and engagement), the Jackpot and the festival focus together, uses the organisers' own assets, and gives an honest upward curve.
- **Decision (2026-12-06):** **C, CROWD PILOT, under Live & Festivals**, refocused as a **2D crowd twin of NIBIRU**: a simulation on the official map, where AI finds crowd patterns and recommends rearrangements before and after events. Details are in [[goal-nibiru-crowd-twin]], which builds on [[idea-C-crowd-pilot-expanded]].
- **Why:** the team prefers it; it is the strongest fit for our skills (simulation, optimisation, RL); it can be done in 24 h with mature libraries; and it uses the organisers' own map and numbers.
- **Consequences:** no Jackpot. The application uses the final text ([[goal-nibiru-crowd-twin#Application text (final)]]). Novelty rests on the AI rearrangement search and the brief, with live RL as the roadmap. The question of code before the event moves to D-006.

## D-003: UI stack

- **Options:** (a) Streamlit or Gradio: fastest, Python only, plainer looks. (b) Next.js front end with a FastAPI back end: best looking, more integration work. (c) A static HTML clip wall plus a Python CLI back end.
- **Leaning:** (a) for the dashboard, or (c) if the vibecoder prefers. Decide with the person who owns the UI.

## D-004: Captain

- The captain fills in the form and receives the invitation email; they must confirm by Tue 8 Dec, 23:59 Bucharest.

## D-005: APIs and budget

- Candidates: Gemini API (video and audio understanding, translation), fal.ai (generation, only if needed), ElevenLabs (Romanian TTS, only if needed).
- Set hard spending caps; never commit keys (`.env` is gitignored).

## D-006: Project code before the event?

- **Raised:** 2026-12-06 · **Status:** OPEN
- **Context:** the team would like to write the simulation code before 12 Dec and run the simulations at the event. The published rule ([[hackstage-brief#Rules (quoted)]]) says: "You can come with the idea, the research and the plan of attack, but **the project's code must be written during the hackathon**."
- **Risk:** commit timestamps show when code was written, and jurors ask "what did you build here?". Breaking the rule could disqualify us.
- **Action:** ask on Discord today (open question 4); the draft is in [[goal-nibiru-crowd-twin#Pre-event code (D-006, OPEN)]].
- **Until answered:** `CLAUDE.md` rule 1 applies: notes, data, specs and environment setup only. If the answer is yes, update rule 1 and the README.

## D-007: Simulation engine

- **Options:** (A) JuPedSim, a 2D microscopic library with queues built in and Windows wheels; (B) our own floor-field grid model on the GPU; (C) a count-based zone model. Trade-offs are in [[goal-nibiru-crowd-twin#Simulation engine (D-007, OPEN)]].
- **Recommendation:** A for 2D runs and the showcase, plus C to screen candidates quickly; consider B if D-006 allows code before the event. Decide after timing JuPedSim on the laptop.
- **Update (2026-12-07, after D-008):** RL training needs thousands of fast nights, so C becomes the training engine; A is a stretch for a 2D close-up of one hotspot.

## D-008: Focus on proactive hotspot prevention

- **Date:** 2026-12-06 · **Status:** decided
- **Context:** the team wants the AI to act before hotspots form, with subtle, entertaining fixes, rather than only advising on layout before and after events.
- **Decision:** CROWD PILOT predicts hotspots 10 to 30 minutes ahead and recommends fixes from a pre-agreed playbook (partner-stand soft-drink offers, surprise sets, flash mobs, artist meet-and-greets, live screens), each tested in the twin first. The event team approves every recommendation. The AI core is a forecaster plus an RL agent trained on thousands of simulated nights. Layout and schedule advice (the planning mode in D-002) becomes a by-product: pre-event insights. The application text is NIBIRU-only ([[goal-nibiru-crowd-twin#Application text (final)]]).
- **Why:** it is more novel than layout planning, it suits the jury (sponsors, artists, fan experience) and it plays to the team's RL strength.
- **Consequences:** live RL moves from stretch to core; the zone model becomes the training engine (D-007). Summary in [[overview]], plan in [[PLAN (WIP)]].
