---
name: idea-forge
description: Generate, sharpen, check and score hackathon ideas against the Hackstage brief (five challenges plus the Jackpot), the jury and the 24-hour limit, then turn the winner into application text, a one-line pitch and an idea card. Use it when the user says "brainstorm", "new idea", "what about...", "score these", "compare ideas", "is this original", "which challenge", "write the application", "pitch line" or "idea card", or proposes a pivot mid-build. Use it even if they only describe a problem they noticed at a festival.
---

# idea-forge: ideas that can win this hackathon

A winning hackathon idea sits where three things meet: what the organiser needs, what the jury will feel in a 3-minute demo, and what three people can make work in 24 hours. Novelty matters only after those. This skill keeps all four in view.

## Context to load

- `hackstage-brain/01-Brief/hackstage-brief.md`: rules, challenges, Jackpot text, deadlines.
- `hackstage-brain/01-Brief/jury.md` and `organizer-ecosystem.md`: who decides and what they own.
- `hackstage-brain/03-Ideas/idea-board.md`: existing ideas and scores. Extend it; don't duplicate.
- `hackstage-brain/04-Research/`: evidence.

## Generating ideas

Start from evidence, not technology: a number, a pain point, or an asset the organiser has (footage, catalogue, app, ambassadors, about 42k visitors a day). For each idea, write down who hurts, what they would do with the tool on Monday morning, and which organiser asset makes it hard for others to copy. Then choose the AI core. Spread ideas across the challenges unless the user asked for one.

## Scoring (same rubric as the idea board)

| Criterion | Weight |
|---|---|
| Organiser fit (NIBIRU and Beach, Please! focus, deployable next season) | 20% |
| Demo wow in 3 minutes | 20% |
| 24 h feasibility (3 people, laptops plus APIs) | 20% |
| AI depth and a measurable learning loop (baseline, upward curve) | 15% |
| Novelty (checked against prior art) | 15% |
| Team fit (AI/maths/aero · AI MSc/cybersecurity · IT/vibecoding) | 10% |

Score each criterion 1 to 5, show the arithmetic, and say which scores are judgement calls. Re-scoring with the team beats false precision.

## Prior-art check (before calling anything novel)

Search the web for the idea's core (e.g. "AI personalised festival recap", "automatic concert highlight clips"). Prior art found in our research includes Boomtown's 2024 personal films (77k), the OpenShorts, OpusClip and StreamYard clippers, Freebeat's beat-synced videos and vendor crowd digital twins. Report the closest 2 or 3 and state our differentiation in one line each. Some judges know this market well, and an unearned "world first" costs credibility.

## Idea card

Create `03-Ideas/idea-<letter>-<slug>.md` from `Templates/idea-card.md` and fill in every section. "Demo spine" (what judges see in 90 s) and "Upward evidence" (metric, baseline, real vs simulated) are the sections most often skipped and most often decisive. Add the idea to the board table.

## Application text

The form requires at least 100 characters in "Your idea"; aim for 600 to 900. Structure it as:

1. What it is, in one sentence, with a product name.
2. How it works: the AI core in plain words.
3. Why NIBIRU and Beach, Please!: their assets and numbers.
4. The measurable outcome.
5. A responsible-AI line, if relevant.

Take the numbers from the research notes. Write in English by default and offer a Romanian version on request.

## Pivot check (mid-build)

If someone proposes a pivot during the 24 h, state how many hours it costs, which demo-spine steps it breaks and what it gains in score terms, then give a recommendation. Pivots after H8 almost never pay off; say so plainly when that applies.
