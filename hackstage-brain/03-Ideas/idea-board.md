---
tags: [ideas, scoring, application]
type: idea-board
date: 2026-12-05
status: decided, C as a 2D crowd twin (D-002, 2026-12-06)
---

# Idea board

> Built on [[2026-12-05-deep-research]]. The team picks ONE challenge and idea for the application due **Mon 7 Dec, 23:59 Bucharest (21:59 UK)**. See [[decision-log#D-002]].

## Scoring rubric

| Criterion | Weight | A 5 means |
|---|---|---|
| Organiser fit | 20% | Focused on NIBIRU and Beach, Please!; they would switch it on at NIBIRU 2027 |
| Demo wow | 20% | In a 3-minute live demo, judges see output they want to post or use |
| 24 h feasibility | 20% | MVP done by H12 with known tools, 3 people, laptops plus APIs |
| AI depth and learning loop | 15% | Real model, real metric, a baseline, and improvement over time ("trending up") |
| Novelty | 15% | Differentiation checked against prior art |
| Team fit | 10% | Uses all three profiles: AI/maths/aero, AI MSc/cybersecurity, IT/vibecoding |

These scores are a first-pass judgement from 5 Dec. **Re-score them together** before deciding.

## Longlist

| #   | Idea               | Challenge                      | One-liner                                                                                                                                            | AI core                                                                                            | Org | Demo | 24h | Loop | Novel | Team | **Score** |
| --- | ------------------ | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | --- | ---- | --- | ---- | ----- | ---- | --------- |
| A   | **ENCORE**         | Live & Festivals (+Jackpot)    | Turns every NIBIRU/BP show into song-aware UGC shorts for the artists who played it, and learns which ones win                                       | Fingerprinting, beat and chorus detection, VLM moment scoring, engagement model, contextual bandit | 5   | 5    | 4   | 5    | 4     | 5    | **4.65**  |
| B   | **AFTERGLOW**      | Live & Festivals               | A personal recap video for each attendee, from wristband/app data and stage footage, ready to post the next morning                                  | Personalisation, music-synced editing, recommender, share-rate model                               | 5   | 5    | 4   | 3    | 3     | 4    | **4.10**  |
| C   | **CROWD PILOT**    | Live & Festivals               | An RL digital twin of NIBIRU that predicts crowding and acts through nudges, staffing and shuttles                                                   | Agent-based simulation, forecasting, PPO with action masking                                       | 4   | 4    | 3   | 5    | 4     | 5    | **4.05**  |
| D   | AMBASSADOR ENGINE  | Brand Partnerships             | Runs the 500-creator programme: matches creators to assets and markets, builds localised kits, checks for fake followers, allocates budget by bandit | Embeddings, bot detection, bandits, LLM briefs                                                     | 5   | 3    | 4   | 4    | 4     | 4    | **4.00**  |
| F   | CROWD CAM          | Live & Festivals (+Jackpot)    | Many fan phone videos of one song, synced by audio into a multi-angle vertical "crowd music video"                                                   | Audio alignment, beat tracking, shot-quality scoring                                               | 4   | 5    | 3   | 3    | 4     | 4    | **3.85**  |
| E   | HOOK LAB           | Content & Production (Jackpot) | Before release: one song turned into dozens of UGC formats (lyric, POV, slideshow), with hook testing                                                | Structure analysis, templated generation, engagement model, bandit                                 | 3   | 4    | 4   | 5    | 2     | 4    | **3.65**  |
| G   | FESTIVAL CONCIERGE | Live & Festivals               | A multilingual agent for 30k foreign fans covering tickets, transport, Valiza packages and live disruptions                                          | RAG, tools, personalisation                                                                        | 4   | 3    | 5   | 2    | 2     | 3    | **3.30**  |
| L   | SUPERFAN RADAR     | Fans & Audience                | Finds and activates superfans from comments and UGC, invites them to the ambassador programme, filters bots                                          | Romanian NLP, graph, propensity model                                                              | 3   | 3    | 4   | 3    | 3     | 4    | **3.30**  |
| H   | LINEUP ORACLE      | Live & Festivals               | Artist momentum per market used to plan bookings and announcement order for faster ticket sales                                                      | Forecasting (Chronos/TimesFM), optimisation                                                        | 4   | 2    | 3   | 4    | 3     | 4    | **3.25**  |
| I   | VOICE SHIELD       | Tools for Artists              | Detects AI voice clones of roster artists and watermarks official releases                                                                           | Speaker verification, deepfake detection, AudioSeal, C2PA                                          | 2   | 3    | 3   | 4    | 4     | 4    | **3.20**  |
| J   | SPONSOR LENS       | Brand Partnerships             | Measures sponsor exposure in festival UGC and writes the ROI report automatically                                                                    | Logo detection, OCR, reach model                                                                   | 4   | 3    | 3   | 3    | 3     | 3    | **3.20**  |
| K   | DIASPORA BRIDGE    | Fans & Audience                | Finds diaspora fan clusters, localises content and sells travel packages to NIBIRU                                                                   | Geo analytics, translation, recsys                                                                 | 3   | 3    | 3   | 3    | 4     | 3    | **3.15**  |

The ideas combine: **F** (during) and **B** (after) can be modules of **A**, and **D** can be A's distribution layer. So A can grow if we are ahead of schedule.

## Top 3

| | [[idea-A-encore\|A. ENCORE]] (recommended) | [[idea-B-afterglow\|B. AFTERGLOW]] | [[idea-C-crowd-pilot\|C. CROWD PILOT]] |
|---|---|---|---|
| Pitch in one line | Every show becomes song-aware shorts for the artists who played it, and the system learns what wins | Every attendee gets their own vertical recap, which is free reach for the festival | NIBIRU's crowd is predicted and steered in real time |
| Metric judges see | Engagement uplift (simulated) vs baselines; clips per hour; € per clip | Share rate, reach, next-year conversion | Queue minutes, time above density limits, € spend |
| Real data for learning | SnapUGC: 90k real engagement labels; organiser footage | Synthetic traces; public footage | ABM calibrated to public numbers |
| The upward curve | Bandit reward over 30 simulated days vs random and heuristic | Recommender hit-rate; template A/B | PPO training curve vs static plan |
| Hardest 24 h risk | Moment quality on real footage | Footage coverage per set; privacy | Realism of the simulation; demo is a dashboard |
| Jackpot alignment | Direct | Partial (personal UGC) | None |
| Prior art | Generic clippers (OpusClip, OpenShorts) | Boomtown 2024 (77k personal films) | Vendor digital-twin claims |
| Roles | You: loop and evaluation · AI MSc: engagement model and trust layer · vibecoder: pipeline and UI | You: recsys and simulation · AI MSc: privacy and share model · vibecoder: renderer and app UI | You: RL and simulation · AI MSc: forecasting and anomalies · vibecoder: map UI |

**Recommendation: A.** It is the only option that hits the stated brief (views and engagement), the Jackpot and the festival focus together. It uses the organisers' own assets and gives us an honest upward curve. C is the strongest fit for our RL skills but the weakest for the brief. B has the most emotional demo but proven prior art.

## Application drafts

Paste one into "Your idea" (minimum 100 characters). Adjust the voice; numbers come from [[2026-12-05-deep-research]].

**A. ENCORE** · challenge: *Live & Festivals*
> ENCORE turns every NIBIRU and Beach, Please! show into ready-to-post, UGC-style shorts for the artists who played it, minutes after the set ends. It identifies each song by audio fingerprint, finds the moments that hit (drops, choruses, crowd singalongs) from audio and video, and cuts beat-aligned vertical clips with lyric captions in the languages of the festival's audiences. Clips go to the artist's team and to the festival's creator-ambassadors for one-tap approval. A contextual bandit, fed by an engagement model trained on 90,000 real short videos, learns which moments, hooks and formats win for each artist and market, so the clips perform better as the season goes on. It is human-first by design: real fans and real moments, with AI editing that is labelled under the EU AI Act and carries C2PA provenance.

**B. AFTERGLOW** · challenge: *Live & Festivals*
> AFTERGLOW gives every NIBIRU and Beach, Please! visitor a personal, UGC-style recap of their own festival: the sets they actually saw, cut to the songs they heard, with their stats (artists seen, km danced) and captions in their language, ready for TikTok and Instagram the morning after. It combines app and cashless check-ins with official stage footage, uses music-aware editing (beat tracking, chorus detection), and turns each recap into a personalised early-bird offer for next year's line-up using a recommender. With 150,000 attendees each sharing to their own followers, the festival gets reach it doesn't pay for; we measure it with a share-rate model and A/B-tested templates.

**C. CROWD PILOT** · challenge: *Live & Festivals*
> CROWD PILOT is an AI digital twin of NIBIRU that predicts where more than 40,000 daily visitors will be in the next 30 minutes and acts on it: app nudges ("no queue at Bar 4, 10% off now"), bar and gate staffing, shuttle dispatch and set-time buffers when a headliner is delayed. An agent-based simulation calibrated on public season data (42k a day on average, 120k peak, 30k Arena) trains a reinforcement-learning policy to cut queue time and crowd-density risk while raising cashless spend. On stage we show a live heatmap of the resort, a "headliner delayed by weather" scenario, and the policy beating a static plan on wait time, safety margin and revenue.

C v2, sharpened and fact-checked (2026-12-06): [[idea-C-crowd-pilot-expanded#Application text (C v2)]]. The draft above uses the unverified "120k peak".

## Team name ideas

Encore Labs · Drop Theory · Beatmatch · Night Shift · Afterglow · Second Stage

## Decision

**Decided 2026-12-06:** C, CROWD PILOT, refocused as a 2D crowd twin of NIBIRU. See [[goal-nibiru-crowd-twin]] and [[decision-log#D-002]].
