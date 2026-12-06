---
tags: [idea, top-pick, live-festivals, jackpot, ugc]
type: idea-card
date: 2026-12-05
status: recommended (pending D-002)
challenge: Live & Festivals
score: 4.65
---

# A. ENCORE: the festival content engine (working name)

> **ENCORE turns every NIBIRU and Beach, Please! show into ready-to-post, song-aware UGC shorts for the artists who played it, and learns which clips win.**

## Problem (with evidence)

- **There is a lot of raw material.** One NIBIRU season had 350+ events, 500 artists and 2.6M visits. Beach, Please! had 200+ artists in 5 days. Each show produces hours of footage.
- **Content is the growth strategy.** The festival grows through 500+ creator-ambassadors ("content, not ads"), yet its Instagram engagement rate is 1.58%. The bottleneck is how much content can be produced, and learning which content works.
- **Today's tools fall short.** Generic clippers produce "generic, context-poor" clips (IBC 2026) and don't know the song, the beat or the artist. AI-avatar UGC runs into the AI Act and consumer law and contradicts Global Records' "Human First" stance.

## Users

| User | Job to be done |
|---|---|
| Artist teams (Global Records roster) | Fresh, on-brand clips of their songs from every show, approved in one tap |
| Festival social team | Same-night content per artist and market, at volume |
| Creator-ambassadors (WBT, The Drop) | Ready-to-post kits in their own language |
| Artists | Control and authenticity |

## Demo spine (what judges see in about 90 s)

1. Paste a set video or YouTube URL and pick the artist. Processing runs, precomputed for safety.
2. A **clip wall** shows 10 vertical clips ranked by predicted engagement. Each is tagged with the song, the moment type (drop, chorus or singalong) and captions in RO, EN and one more language.
3. Approve 3 with one tap. They export with an **AI label and C2PA badge**, and can be sent to ambassadors in Italy and Spain.
4. A **learning dashboard** shows a 30-day simulated campaign: bandit vs random vs a "loudest moment" heuristic, with uplift and 95% confidence intervals.

## How it works

```mermaid
flowchart LR
  IN[Set video or YouTube URL<br/>+ artist + schedule] --> SID[Song ID<br/>fingerprint vs roster]
  IN --> MOM[Moment finder<br/>beats, chorus/drop,<br/>crowd energy, VLM timestamps]
  SID --> CUT[Clip builder<br/>9:16 reframe, beat-aligned cuts,<br/>lyric + multi-language captions]
  MOM --> CUT
  CUT --> RANK[Ranker<br/>engagement model<br/>trained on SnapUGC]
  RANK --> WALL[Clip wall + one-tap approval<br/>artist team / ambassadors]
  WALL --> PUB[Export / publish<br/>IG API with AI label,<br/>TikTok drafts, C2PA]
  PUB --> FB[Feedback: views, watch-through<br/>simulated during the hackathon]
  FB --> BAN[Contextual bandit<br/>moment x hook x format x market]
  BAN --> CUT
```

| Step | Method | Library or model (see [[repo-catalog]]) | Runs on |
|---|---|---|---|
| Song ID | Audio fingerprint, or chroma cross-correlation against reference tracks | Chromaprint / librosa | CPU |
| Beats and downbeats | Beat This! | CPJKU/beat_this | GPU or CPU |
| Chorus and drop | Self-similarity and novelty curves, or Gemini audio timestamps | librosa / Gemini API | CPU / API |
| Crowd energy and singalong | Loudness, spectral flux, crowd vocals vs stage vocals | librosa, Demucs (adefossez fork), PANNs | GPU |
| Visual moment score | VLM over video with timestamps (YouTube URL input) | Gemini API | API |
| 9:16 reframe | Face and pose tracking with smoothing | MediaPipe | CPU |
| Lyrics and captions | ASR with word timestamps (RO and EN) | faster-whisper / WhisperX | GPU |
| Translation | LLM | Gemini or Claude API | API |
| Engagement model | Frame embeddings (CLIP/SigLIP) + audio (CLAP) + metadata fed to LightGBM | open_clip, LAION-CLAP, LightGBM | GPU for features, then CPU |
| Learning loop | Contextual Thompson sampling or LinUCB | numpy / river / Vowpal Wabbit | CPU |
| Trust | C2PA manifest, invisible watermark, platform AI label | c2pa-python, videoseal, IG `is_ai_generated` | CPU |

## The learning loop and the "trending up" evidence

| Evidence | How | Label it as |
|---|---|---|
| Engagement model quality | Train on the SnapUGC train split, test on val; SRCC and PLCC against simple baselines (mean, duration-only); learning curve over the number of training videos | Real data, proxy domain (Snapchat UGC is not festival clips) |
| Bandit uplift | Arms are moment type × hook length × caption style × market. Reward is the engagement model's score for the actual clip plus calibrated noise. 30 days × 20 posts a day, 5 seeds. Thompson sampling vs ε-greedy vs random vs heuristic, mean ± 95% CI | Simulated |
| Replay check | Supervised-to-bandit conversion on real SnapUGC labels (arms are clusters of real videos) | Real labels, simulated decisions |
| Operations | Minutes from input to the first approved clip; € per clip | Measured at the event |

## Data (details in [[data-sources]])

| Need | Source | Status |
|---|---|---|
| Festival footage | Organisers (ask); official YouTube uploads for analysis | Ask on Discord |
| Songs and metadata | Organisers / roster; public music videos | Ask |
| Engagement labels | SnapUGC (90k), SMP-Video (gated) | Download / request access |
| Calibration | [[data-sources#Calibration numbers]] | Done |

## Scope for 24 h

| Must (by H12) | Should (by H18) | Could (stretch) |
|---|---|---|
| One input gives 10 ranked vertical clips with captions and a song tag | Second caption language; approval UI; AI label and C2PA | Crowd-cam multi-angle edit (idea F) |
| Engagement model v1 with offline evaluation | Bandit simulation dashboard with baselines | Per-ambassador kits (idea D) |
| | | Personal recaps (idea B); posting to an IG test account with `is_ai_generated` |

## Team split

| Who | Owns |
|---|---|
| You (AI, maths, aerospace) | Learning loop (bandit simulator, evaluation, charts); music analysis (beats, chorus, drop) |
| AI MSc / cybersecurity | Engagement model (features and LightGBM); trust layer (C2PA, watermark, AI labels, consent, secrets) |
| IT / vibecoding | Pipeline orchestration (ffmpeg, captions, reframing); UI (clip wall, approval, dashboard); demo machine |

## Differentiation

| | OpusClip / StreamYard / OpenShorts clips | Freebeat / TuneArt | AI-avatar UGC | **ENCORE** |
|---|---|---|---|---|
| Knows the song (ID, beat, chorus, drop) | no | partly (beat) | no | **yes** |
| Uses real festival moments | partly | no | no | **yes** |
| Learns what wins per artist and market | no | no | no | **yes** |
| AI Act labelling and provenance | rarely | rarely | rarely | **built in** |
| Artist approval loop | no | no | no | **yes** |

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Rights to footage and music | Use organiser-owned assets; ask on Discord; keep the demo private |
| Weak moment detection on real footage | Cross-check Gemini timestamps with local audio signals; pick and hand-check 3 demo inputs in advance (analysis only, no code) |
| 8 GB GPU and API latency | Precompute demo inputs; use Whisper small or medium; Gemini for the VLM step; keep local fallbacks |
| Domain shift in the engagement model | Say so openly; present it as a prior to fine-tune on NIBIRU's own analytics |
| "This already exists" | Show the differentiation table and what generic clippers miss |
| TikTok posting limits | Use drafts and exports, route through ambassadors; IG API with the AI label |

Links: [[idea-board]] · [[2026-12-05-deep-research]] · [[repo-catalog]] · [[data-sources]] · [[jury]] · [[qa-bank]]
