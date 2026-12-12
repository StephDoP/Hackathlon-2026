---
tags: [plan, sprint, 24h, team, crowd-pilot]
type: plan
date: 2026-12-10
updated: 2026-12-11
status: merged into PLAN (WIP) on 2026-12-11; kept as the record of what changed
---

# 24 h team plan (draft of 10 Dec): merged and corrected

> This draft (from `popica's-branch`) is now part of **[[PLAN (WIP)]]**, the one plan to follow. Its good structure was kept. The original text is in git: `git show ca9719b:hackstage-brain/09-Sprint/24h-team-plan.md`.

## Kept from the draft

- One owner per folder (`twin/`, `ml/`, `app/`, `pitch/`), with `contracts/` changed only if all three agree.
- A 60-minute kick-off with the repo skeleton and shared formats written first, so M3 can build against a sample replay straight away.
- Branches `twin`, `ml` and `app`, merged at fixed times; "delivered X" posts in the chat.
- Small demo replays in `app/public/replays/`; data and models outside git.
- The H8 go/no-go, the H12 end-to-end checkpoint tagged `v-demo-1`, the H16 feature freeze and the backup video by H19.
- 90-minute naps in shifts.
- Vite + React reading replay JSON offline (D-003 default).
- A cut list that protects the demo spine.

## Corrected

| # | Draft said | Problem | Now in [[PLAN (WIP)]] |
|---|---|---|---|
| 1 | The AI core is PPO; LightGBM is a side model | D-009 (11 Dec) makes LightGBM the core, with solutions taken from the knowledge base | LightGBM forecaster + matcher + roll-outs; RL is a stretch at most |
| 2 | M2 owns the twin **and** the forecaster | Too much for one person; the forecaster belongs with its evaluation | Forecaster and evaluation move to M1 |
| 3 | PPO seed 0 for 1M steps from H6, then 5 seeds | 1M steps is about 9,300 nights per seed, impossible on our laptops (3 to 4 workers at most for heat) | Removed from the critical path |
| 4 | Twin written from scratch, "under 1 s per night", 2,000 nights | We now build on PedNStream ([[pednstream]]), at about 20 s per night per core at the pinned commit (estimated from our test; 1 min on `main`) | 500 nights in the background, on two laptops (about 100 since D-014) |
| 5 | About 10 zones | Too coarse for a walkway network: no paths, bottlenecks or food corners | 20 to 30 zones plus 40 to 60 walkways |
| 6 | Evaluation on unseen scenario **types** (grounded headliner, mass egress) | Models trained on simulated data fail on unseen scenario types (Mai et al. 2025), so this tests the wrong thing | The demo night is a new combination inside the training ranges; out-of-range nights are stress tests, reported separately |
| 7 | The app shows the official map image | The © NIBIRU image must never be committed | A local file, listed in `.gitignore` |
| 8 | Folders `twin/ ml/ app/ pitch/ contracts/` | Different from CLAUDE.md §7 | Kept; CLAUDE.md §7 updated to match |
| 9 | The card comes from M1 alone | Its simulated effect comes from M2's roll-outs | Card = M1's forecast and match + M2's effect |
| 10 | Reward bonus for side-stage audience | It could push needless fixes | Only matters if RL is tried: drop the bonus |
| 11 | Safety shield written after training starts | Masks must exist before training | Only matters if RL is tried |
| 12 | Ask about D-006 and the start time | Known now: build from Sat 10:00 to Sun 10:00, code only from 10:00 | The plan uses clock times |
| 13 | A shared Drive or OneDrive folder for data | Nights are large and can be regenerated from seeds | Nights stay local (`hack-data`); share only demo replays and the trained model |
| 14 | No draft demo in the timeline | First draft demo at 22:00 (H12) | Draft freeze at 21:00, dry run, demo at 22:00 |

The RL appendix in the original draft (181 actions, masks, reward, MaskablePPO settings) is the starting point if we try RL as a stretch before the 02:00 freeze. Drop the side-stage bonus if we do.
