---
name: hack-sprint
description: Run the 24-hour Hackstage build like a mission, with time checkpoints, 5-minute stand-ups, a Kanban board, scope cuts, a feature freeze and demo-readiness checks. Use it whenever the team asks "standup", "status", "what's next", "how much time is left", "we're behind", "should we cut X", "replan", "feature freeze" or "are we demo-ready". Also use it when someone describes a blocker during the hackathon (e.g. "the model is too slow", "the API keeps failing"), even if they don't ask for a plan.
---

# hack-sprint: running the 24 hours

Hackathons are lost at integration, not at the idea stage. The usual failure is a set of impressive parts that never become one working demo. This skill keeps the team on the **demo spine**, the single end-to-end flow shown on stage, and turns scope cuts into a routine, unemotional decision.

## Inputs to read

- `hackstage-brain/09-Sprint/24h-runbook.md` for the timeline and checkpoints. H0 is the official start time; ask for it if unknown and record it there.
- `hackstage-brain/09-Sprint/board.md` (Kanban) and `09-Sprint/hour-log.md`.
- The chosen idea card in `03-Ideas/`, especially its "Demo spine" and "Scope" sections.

## Stand-up (every 3 to 4 h, about 5 minutes)

Produce exactly this, then act on it:

1. **Clock:** current H+NN, hours left, next checkpoint.
2. **Per person:** Done · Doing next · Blocked by (one line each).
3. **Demo spine status:** each step green, amber or red, with one line of evidence. "Runs on the real input in 40 s" is evidence; "almost done" is not.
4. **Decisions:** for every amber or red step, choose keep (with a deadline), cut, or mock with precomputed output, and name the owner.
5. **Log it:** append to `09-Sprint/hour-log.md` and move cards on `board.md`, following the hack-brain conventions.

## Scope-cut rules (apply without debate)

- If a step isn't green by its checkpoint, mock it with precomputed output and move on. Come back to it only if time remains.
- Never generate heavy AI video live on stage. Precompute it and show the result.
- No new dependencies after H12 unless they replace a broken one.
- Feature freeze at H16. After that, only fixes, polish and demo hardening.
- A recorded backup demo must exist by H19, stored locally and on USB.

These rules are strict because judges score what they see working. A smaller thing that runs beats a bigger thing that crashes.

## Blocker triage

When someone reports a blocker, work through these in order:

1. Can we route around it (an API instead of a local model, a smaller model, a cached result)?
2. What is the smallest mock that keeps the spine green?
3. Who pairs on it, and for how long? Timebox to 45 minutes, then make a cut decision.

## Laptop and venue reality

- Owner's laptop: RTX 4060 8 GB. Keep heavy jobs to at most 3 or 4 workers, stay on AC power and disable sleep. Don't train on the demo machine during rehearsal.
- Hackathon Wi-Fi fails. Keep demo inputs, outputs and the backup video offline, with a phone hotspot as fallback.
- APIs rate-limit. Cache every API response to disk during development so the demo can run from cache.

## Health

From H14, rotate 90-minute naps; never have all three asleep at once. Eat at H6, H12 and H18.
