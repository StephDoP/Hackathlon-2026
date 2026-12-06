---
tags: [idea, shortlist, live-festivals, personalisation]
type: idea-card
date: 2026-12-05
status: shortlisted
challenge: Live & Festivals
score: 4.10
---

# B. AFTERGLOW: your festival, your video (working name)

> **Every NIBIRU and Beach, Please! visitor gets a personal, vertical recap of their own festival the morning after: the sets they saw, cut to the songs they heard, ready to post.**

## Problem and evidence

- After the festival, attention fades fast, and the official aftermovie is the same for everyone.
- 150k attendees (30k foreign) each have their own followers, which is reach the festival doesn't pay for.
- **Prior art:** Boomtown 2024 sent **76,986 personalised films** built from wristband data within a week. Demand is proven, but that was not AI-native, vertical, music-synced, localised, or tied to next-year ticket sales.

## Demo spine

1. Pick an attendee (synthetic) and show their timeline: sets, stages, km walked, top artist.
2. A 20 s vertical recap cut to the beats of the songs they heard, with captions in their language and a stats overlay.
3. A "Share" button, plus a personalised early-bird offer for the 2027 line-up from the recommender.

## AI core

| Step | Method | Tools |
|---|---|---|
| Which sets did they see? | Infer presence from app or Festipay check-ins and stage schedule (HMM or Markov smoothing) | numpy / hmmlearn |
| Best moments per set | Audio energy plus VLM timestamps (shared with [[idea-A-encore]]) | librosa, Gemini |
| Music-synced edit | Beat grid, cuts on downbeats | Beat This!, ffmpeg |
| Copy and captions | LLM stats copy in the attendee's language | Gemini or Claude |
| Next-year offer | Implicit-feedback recommender over set attendance | implicit (ALS) / RecBole |
| Share propensity | Classifier for which template gets shared (simulated A/B) | LightGBM |

## Data

- Synthetic attendee traces calibrated to BP numbers (150k, 30k foreign, 134k on day 2), the published line-up and set times, and preferences by genre affinity. See [[data-sources#Synthetic and simulated data plan]].
- Footage: organisers (ask) or public uploads for analysis.

## Upward evidence

- Recommender hit-rate@10 vs a popularity baseline on a held-out festival day (5 seeds).
- Template share-rate learning (bandit over templates, simulated).
- Cost per video: templated ffmpeg compositing with no per-video generative AI, so seconds of CPU each. 150k videos is roughly a few hundred CPU hours (estimate; measure at the event).

## Scope for 24 h

| Must | Should | Could |
|---|---|---|
| Trace to timeline to 20 s recap for 3 personas | Recommender plus offer card | Localised captions in 3 languages; sponsor end-card |

## Risks

| Risk | Mitigation |
|---|---|
| Privacy / GDPR | Opt-in through the app; no face recognition of fans; aggregate stats only |
| Footage coverage per set | Fall back to stage b-roll and the artist's official video |
| No real wristband data | Fall back to app check-ins or "I was there" self-reports |
| Prior art (Boomtown) | Cite it openly; our edge is AI-native, vertical, music-synced, localised and conversion-linked |

Links: [[idea-board]] · [[idea-A-encore]] · [[2026-12-05-deep-research]]
