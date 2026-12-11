---
tags: [sprint, runbook]
type: plan
date: 2026-12-05
status: draft (start time TBA; H0 = official start)
---

# 24 h runbook

> **2026-12-11:** this timeline was written for an earlier idea. Follow the clock times and checklists in [[PLAN (WIP)]]. The stand-up format, scope-cut rules and sleep rules below still apply.

> **Demo spine first.** Protect the single end-to-end flow shown on stage. Everything else is optional. Stand-ups follow the `hack-sprint` skill; log everything with the `hack-brain` skill in `09-Sprint/hour-log.md`.

## Timeline

| Hour | Goal | Checkpoint |
|---|---|---|
| H0 | Kick-off: confirm the demo spine, roles, repo skeleton, `.env` keys, environments working on all laptops | Everyone can run `python -c "import torch; print(torch.cuda.is_available())"` or the equivalent |
| H0 to H3 | **Walking skeleton**: input to one output, end to end, with stubs (ugly is fine). Start long-running jobs in the background (dataset feature extraction) | **Stand-up 1 (H3):** skeleton runs end to end? |
| H3 to H8 | Core components: song ID and structure, moment scoring, captions, reframing; engagement model v1; bandit simulation v1 | **Stand-up 2 (H8):** first real results; decide what to cut |
| H8 to H12 | Integration: UI clip wall and approval, dashboard charts, labels and C2PA | **Stand-up 3 (H12):** demo spine green? Start the pitch outline |
| H12 to H16 | Harden the demo path on the 2 or 3 real demo inputs; precompute; handle errors | **H16: feature freeze.** Only fixes after this |
| H16 to H19 | Record the backup demo video; slides; final charts; rotating 90-minute naps | Backup video saved locally and on USB |
| H19 to H21 | Rehearsal 1, then fixes; README and third-party credits table | Pitch fits the time limit |
| H21 to H23 | Rehearsal 2; push the final code; tag a release | `git tag demo-final` |
| H23 to H24 | Buffer. Final dry run on the demo laptop, unplugged from dev tools | Ready for judging |

## Stand-up format (5 minutes, every 3 to 4 hours)

| Person | Done | Doing next | Blocked by |
|---|---|---|---|
| | | | |

Then rate each step of the demo spine green, amber or red, and agree **keep, cut or mock** for each amber or red item.

## Scope-cut rules

1. If a step isn't green by its checkpoint, mock it with precomputed output and move on.
2. Never live-generate heavy AI video on stage; precompute it and show it.
3. A recorded backup demo must exist by H19.
4. No new dependencies after H12 unless they replace a broken one.

## Sleep and health

Rotate 90-minute naps from H14 onwards, never all three at once. Drink water. Eat at H6, H12 and H18.
