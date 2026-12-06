---
tags: [sprint, plan, prep]
type: plan
date: 2026-12-05
---

# Prep week plan (5 to 11 Dec)

> The rule: **idea, research and plan only; no project code before the 24 h.** Environment setup, dataset downloads and running third-party tools as-is (to learn their speed and limits) are preparation, not project code. If unsure, ask the organisers (question 4 in [[hackstage-brief#Open questions for the organisers]]).

## Allowed vs not allowed

| Allowed before 12 Dec | Not allowed before 12 Dec |
|---|---|
| Research, idea cards, scoring, plan, architecture diagrams, UI wireframes (Excalidraw or Figma) | Writing the pipeline, models, UI or glue code for the project |
| Creating accounts and API keys, setting budget caps | Building a "throwaway" prototype of the project |
| Creating the conda env, installing libraries, checking the GPU | Pre-training our project model with our own scripts |
| Running third-party CLIs on sample media to time them (record results in repo cards) | Committing code into this repo |
| Downloading public datasets to `C:\Users\s419784\hack-data\` | |
| Writing the pitch skeleton, Q&A bank and demo script (as prose) | |

## Day by day

| Day | Focus | Tasks |
|---|---|---|
| **Sat 5 Dec** | Research, setup | Done: deep research, idea board, repo, vault, skills. Share the idea board with the team; join the Discord; post the open questions |
| **Sun 6 Dec** | Decide | 60-minute team call: re-score the top 3 and pick (D-002); pick a captain (D-004) and team name; finalise the application text; gather 3 "something you built" links |
| **Mon 7 Dec** | **Apply** | Submit **by midday** (hard deadline 21:59 UK / 23:59 Bucharest). Book flights to Bucharest (OTP) and accommodation near HALO Events |
| Tue 8 Dec | Confirm | Captain confirms the invitation by 21:59 UK. Create a private GitHub repo and add teammates. Set up API accounts with caps (D-005) |
| Wed 9 Dec | Environment | `conda create -n hack26 python=3.12`; install a CUDA build of torch and the candidate libraries; time Whisper, Beat This! and PySceneDetect on 2 sample clips. Download SnapUGC (check its size first) and request SMP-Video access |
| Thu 10 Dec | Design | Architecture diagram, UI wireframe, demo spine script, pitch skeleton, update the [[qa-bank]]; list 3 demo inputs (organiser footage or public URLs) and pre-check them by watching (no code) |
| Fri 11 Dec | Travel | Pack (see below); rest; re-read the [[24h-runbook]] |

## Packing list

Laptop and charger · EU plug adapters (×2) · power strip · USB-C hub and HDMI adapter · headphones · phone hotspot or eSIM data (Wi-Fi fallback) · USB stick with datasets, demo inputs and the recorded backup demo · water and snacks · a hoodie (the venue runs 24 h).

## Laptop notes (owner's machine)

RTX 4060 Laptop 8 GB, 64 GB RAM. Keep heavy jobs to 3 or 4 workers, stay on AC power, disable sleep, and save results incrementally. Don't run heavy training alongside UI work on the demo machine.
