---
tags: [knowledge-base, solutions, playbook]
type: knowledge-base
date: 2026-12-11
status: skeleton; the team writes and decides the content (aim for at least 15 rows by Sat 10:30)
---

# solutionCrowdSpread: the knowledge base of solutions

> The matcher (M1) reads this table, via `contracts/kb.csv`, when a hotspot is forecast. A row is a candidate only if its zone type and alert level match and its set-up time fits within the warning time. Roll-outs in the twin (M2) then rank the candidates. See [[PLAN (WIP)]].

## Columns

| Column | Meaning |
|---|---|
| id | Short code, e.g. `S01` |
| solution | What happens, in one line |
| trigger | Hotspot type it answers: venue over capacity, walkway jam, queue at bars or toilets, entrance surge, egress wave |
| zone types | Where it can be used: venue, music spot, bar, food, toilets, entrance, walkway |
| alert level | amber (subtle fixes) or red (firm measures) |
| set-up min | Minutes from approval to effect |
| cap | Limit, e.g. the first 300 people |
| expected pull | Share of nearby visitors who respond, as a range (an assumption until measured) |
| risks | Side effects, e.g. a new hotspot elsewhere |
| who acts | Bar staff, stage manager, stewards, app team, security |

## Solutions

The rows come from the playbook in [[overview]]. Values marked `?` are for the team to decide.

| id | solution | trigger | zone types | alert level | set-up min | cap | expected pull | risks | who acts |
|---|---|---|---|---|---|---|---|---|---|
| S01 | Free soft drinks for 10 min at a partner stand in a quieter area | venue over capacity | bar, food | amber | ? | first 300 | ? | queue at the stand | partner stand |
| S02 | Pop-up DJ or surprise set in a quieter area | venue over capacity | music spot | amber | ? | — | ? | pulls too many | stage manager |
| S03 | Flash mob or street performers near another stand | walkway jam, venue over capacity | walkway, food | amber | ? | — | ? | stops flow on the walkway | entertainment team |
| S04 | Artist meet-and-greet in a quieter area | venue over capacity | music spot, venue | amber | ? | first 200 | ? | queue at the meet-and-greet | artist team |
| S05 | Live screen of the packed set somewhere else | venue over capacity | music spot | amber | ? | — | ? | — | production |
| S06 | Info push: "no queue at Bar 4" | queue at bars or toilets | bar, toilets | amber | ? | — | ? | over-reaction | app team |
| S07 | Hold entry at the venue gate | venue over capacity | venue, entrance | red | ? | — | ? | queue outside | security |
| S08 | Open extra exits | egress wave, venue over capacity | venue | red | ? | — | ? | — | security |
| S09 | Add stewards to guide flows | walkway jam, entrance surge | walkway, entrance | red | ? | — | ? | — | stewards |
| S10 | Delay the next act | venue over capacity | venue | red | ? | — | ? | crowd frustration | stage manager |
