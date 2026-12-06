---
tags: [tech, data, calibration]
type: reference
date: 2026-12-05
---

# Data sources and the synthetic data plan

> Rule of thumb (`data-forge` skill): **real data first, synthetic only where real data can't be had**, and every dataset gets a data card (`Templates/data-card`).
> Storage: `C:\Users\s419784\hack-data\` (outside OneDrive, never committed). Downloading datasets before the event counts as research; the processing code is written during the 24 h.

## Real data

| Source | What | Access | Licence / ToS | Use in |
|---|---|---|---|---|
| **Organisers** (ask) | Festival footage, roster tracks, maybe app or Festipay schemas | Discord / hello@hackstage.ai | They own the rights | A, B, C |
| Official YouTube channels (BP, NIBIRU, artists) | Aftermovies, sets, music videos; views, likes, comments | YouTube Data API v3 (10k units/day); yt-dlp for analysis | No redistribution; demo only | A, B, F |
| **SnapUGC** (ECCV 2024) | 90k Snapchat Spotlight videos with NAWP (watch %) and ECR labels | Google Drive train and val links in `dataset/readme.md` | No licence file, so research use; size unknown, check first | A (engagement model) |
| **SMP-Video** (SMP Challenge 2025) | Social video posts with popularity labels | Hugging Face, gated: request now | Licence on request | A |
| TokBoard songs (arXiv 2411.01239) | TikTok popularity of 1,989 songs to May 2022, plus Google Trends | Authors' release | Research | E, H |
| MicroLens | Micro-video recommendation interactions | GitHub / HF | Check | B |
| Kworb.net | Spotify, YouTube and Apple charts including Romania; artist totals | Public pages | Scrape politely | H, K |
| Deezer API | Artists, fan counts, related artists, 30 s previews, BPM | Free, mostly no auth | API terms | E, H |
| Last.fm API | Listeners, play counts, tags, similar artists | Free key | Non-commercial terms | H, K |
| MusicBrainz | Open music metadata (ISRC, recordings) | Free | CC0 core data | all |
| Spotify Web API | Catalogue only. **No popularity or followers in dev mode since Feb 2026**; Premium and 5 users | Dev mode | Restricted | Avoid |
| Open-Meteo | Historical weather for Costinești (heat) | Free | CC BY 4.0 | C |
| Public schedules and press | Line-ups, set times, capacities | Websites (by hand into CSV) | Cite | B, C |

## Calibration numbers

Cite these in any synthetic dataset and in the pitch. All figures come from the organisers via the press unless marked otherwise.

| Quantity | Value | Source |
|---|---|---|
| NIBIRU average daily visitors | about 42,000 | Selly, Sept 2026 press conference |
| NIBIRU peaks | about 50,000; **120,000 on 15 Aug** | same |
| NIBIRU season visits | more than 2.0M (2.6M including BP) | organisers (methodology not given) |
| NIBIRU events and artists | 350+ events, 500 artists | organisers |
| Arena capacity | 30,000 | Zile și Nopți |
| Berăria seats | 1,000 | Zile și Nopți |
| App downloads on launch day | about 9,000 | Zile și Nopți |
| BP 2026 attendance | about 150,000 people, 30,000 foreign | TVR |
| BP day 2 | 134,000 | Adevărul / G4Media |
| BP site | 21 ha | organiser |
| BP shuttle fleet | 120 buses, non-stop | G4Media |
| BP ambassadors | 500+ creators, 7+ countries, "100M+ cumulative audience" | Revista Biz / G4Media (claim) |
| BP Instagram | about 581k followers, engagement rate 1.58% | HypeAuditor (third party) |
| NIBIRU online launch | about 5 h live, 90 artists, more than 100k prizes (about €600k) | G4Media / Zile și Nopți |

## Synthetic and simulated data plan

| Idea | What we simulate | Generative story | Validation |
|---|---|---|---|
| **A. ENCORE** | The posting environment for the bandit | Arms are moment type × hook length × caption style × market × post hour. Reward is the engagement model's score for the real clip, times log-normal noise fitted to the SnapUGC label distribution. 20 posts a day for 30 days, 5 seeds | Replay check on real SnapUGC labels (supervised-to-bandit); label charts "simulated" |
| **B. AFTERGLOW** | Attendee traces | N = 10k agents (scaled). Arrival times from the gate profile; stage choice is a logit over the line-up weighted by genre affinity; dwell times; Festipay spend; consent flag | Summary statistics match calibration (daily totals, foreign share); held-out day for the recommender |
| **C. CROWD PILOT** | The resort as agents | Zone graph (gates, Arena, Berăria, Promenada, beach, bars, toilets, bus stops). Arrivals follow the schedule; walking speeds; service rates per till; delay and heat scenarios | Daily totals and peaks match calibration; sensitivity analysis over key parameters |

Honesty rules: label synthetic or simulated data on every chart; never present simulated uplift as measured; keep the seed and the generator config with the data card.
