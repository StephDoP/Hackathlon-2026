---
tags: [tech, repos, licences]
type: reference
date: 2026-12-05
method: GitHub REST API via `gh api repos/OWNER/REPO` (stars, licence SPDX, last push, archived) on 2026-12-05
---

# Repo catalogue (verified 2026-12-05)

> **How to use it.** Import libraries; don't fork whole apps. The rules require **project code written during the 24 h**. Use these as dependencies or references and credit every one in the README's third-party table. Re-run the `repo-scout` skill checks before adding anything new.
> **Licence flags:** AGPL means network copyleft, so avoid it in the core if the organisers might turn this into a product. "custom" or "NOASSERTION" means read the LICENSE file. Model **weights** often have a different licence from the code.

## Short-form pipelines and editing

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| mutonby/openshorts | 10.3k | MIT | 2026-12-05 | Reference design: clips, AI-actor UGC, publishing | Closest existing product, so it's **the baseline to beat**. Don't fork it |
| harry0703/MoneyPrinterTurbo | 147.7k | MIT | 2026-12-03 | Reference: topic → script → stock video → TTS → subtitles | Generic faceless content |
| modelscope/FunClip | 6.7k | MIT | 2026-12-03 | ASR plus LLM clipping reference | Docs are Chinese-first |
| Anil-matcha/AI-Youtube-Shorts-Generator | 6.7k | MIT | 2026-11-30 | Long video to shorts reference | Renamed from SamurAIGPT |
| WyattBlue/auto-editor | 6.3k | Unlicense | 2026-12-05 | CLI cutting by silence or motion | Handy for quick rough cuts |
| Breakthrough/PySceneDetect | 5.8k | BSD-3 | 2026-12-05 | Shot boundary detection | |
| Zulko/moviepy | 15.3k | MIT | 2026-08-26 | Python compositing | Slower than raw ffmpeg |
| remotion-dev/remotion | 77.8k | custom | 2026-12-05 | React templated video | Needs a company licence for companies of more than 3 people |
| midrender/revideo | 4.3k | MIT | 2026-07-15 | TypeScript programmatic video | Renamed from redotvideo |
| mifi/editly | 5.7k | MIT | 2025-05-12 | Declarative edits (Node) | Slowing down |
| gitroomhq/postiz-app | 43.1k | AGPL-3.0 | 2026-12-04 | Social scheduler (TikTok, IG) | AGPL |
| n8n-io/n8n | 213k | Sustainable Use (fair-code) | 2026-12-05 | Workflow automation | Not OSI open source |
| gyoridavid/short-video-maker | 1.5k | MIT | archived | none | **Archived** |
| RayVentura/ShortGPT | 8.2k | MIT | 2025-02-10 | none | Stale |
| ClipsAI/clipsai | 0.8k | MIT | 2024-01-17 | none | Stale |

## Music and audio

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| CPJKU/beat_this | 0.5k | MIT | 2026-05-28 | Beat and downbeat tracking (state of the art) | |
| mir-aidj/all-in-one | 0.9k | MIT | 2024-05-09 | Beats and segments (chorus etc.) | **Needs NATTEN: Windows builds from source**, so use WSL2 or skip it |
| adefossez/demucs | 3.7k | MIT | 2026-10-26 | Stem separation | `facebookresearch/demucs` is **archived**; use this fork |
| librosa/librosa | 9.6k | ISC | 2026-12-04 | Features, onsets, self-similarity | |
| MTG/essentia | 3.8k | AGPL-3.0 | 2026-11-18 | Music descriptors | AGPL |
| SYSTRAN/faster-whisper | 27.2k | MIT | 2026-11-25 | Fast ASR on GPU (RO and EN) | |
| m-bain/whisperX | 26.5k | BSD-2 | 2026-11-21 | Word-level timestamps for captions | |
| openai/whisper | 114k | MIT | 2026-08-31 | Reference ASR | |
| LAION-AI/CLAP | 2.4k | CC0 | 2025-05-15 | Audio embeddings | |
| acoustid/chromaprint | 1.4k | LGPL (API: NOASSERTION) | 2026-10-15 | Audio fingerprinting | Check the licence file |
| worldveil/dejavu | 6.8k | MIT | 2024-04-22 | Python fingerprint matching | Stale |
| qiuqiangkong/audioset_tagging_cnn | 1.8k | MIT | 2024-07-25 | PANNs audio tagging (cheering, singing) | |
| racai-ro/Ro-F5TTS | 3 | MIT | 2026-11-27 | Romanian TTS with cloning | Research grade |

## Vision and generation

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| google-ai-edge/mediapipe | 38k | Apache-2.0 | 2026-12-05 | Face and pose tracking for 9:16 reframing | |
| mlfoundations/open_clip | 14.3k | MIT-style | 2026-12-01 | Image and frame embeddings | |
| ultralytics/ultralytics | 64k | AGPL-3.0 | 2026-12-05 | Detection and tracking | **AGPL**: avoid in the core |
| Wan-Video/Wan2.2 | 19.2k | Apache-2.0 | 2026-09-21 | Open video generation | 5B model fits 8 GB only with offloading, and is slow |
| deepbeepmeep/WanGP | 12.6k | custom | 2026-12-02 | Low-VRAM runner for Wan, LTX etc. | Renamed from Wan2GP |
| Lightricks/LTX-Video | 11.6k | Apache-2.0 (code) | 2026-11-02 | Fast video generation | Check the weights licence |
| Lightricks/LTX-2 | 10.5k | Apache-2.0 (code) | 2026-11-24 | Audio and video generation | Weights have revenue-based commercial terms; heavy |
| Comfy-Org/ComfyUI | 150k | GPL-3.0 | 2026-12-05 | Node workflows for generation | Moved from comfyanonymous |
| TMElyralab/MuseTalk | 7.1k | MIT | 2026-11-30 | Lip-sync | Ethics: no fake fans |
| bytedance/LatentSync | 6.4k | Apache-2.0 | 2025-06-20 | Lip-sync | |
| MeiGen-AI/InfiniteTalk | 8.5k | Apache-2.0 | 2026-05-22 | Audio-driven talking video | |
| KlingAIResearch/LivePortrait | 19.7k | custom | 2026-06-01 | Portrait animation | Uses InsightFace models (non-commercial); check |

## Learning loop, data and forecasting

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| dasongli1/SnapUGC_Engagement | 28 | none | 2025-05-29 | **90k-video engagement dataset** and baseline | Google Drive download; no licence file, so research and demo use only |
| sunwei925/LMM-EVQA | 24 | none | 2025-08-08 | VQualA 2025 winning code | Heavy LMMs; read it for ideas |
| westlake-repl/MicroLens | 317 | none | 2026-03-19 | Micro-video recommendation dataset | |
| lightgbm-org/LightGBM | 19k | MIT | 2026-12-03 | Tabular engagement model | Moved from microsoft |
| online-ml/river | 6.2k | BSD-3 | 2026-12-02 | Online learning, including bandits | |
| VowpalWabbit/vowpal_wabbit | 8.8k | BSD-3 (API: NOASSERTION) | 2026-10-15 | Production contextual bandits | |
| fidelity/mabwiser | 300 | Apache-2.0 | 2024-09-05 | Bandit algorithms | Quiet but stable |
| st-tech/zr-obp | 721 | Apache-2.0 | 2024-06-03 | Off-policy bandit evaluation | Quiet but stable |
| amazon-science/chronos-forecasting | 6.4k | Apache-2.0 | 2026-12-05 | Zero-shot forecasting | |
| google-research/timesfm | 36k | Apache-2.0 | 2026-11-13 | Zero-shot forecasting | |
| RUCAIBox/RecBole | 4.6k | MIT | 2026-11-23 | Recommender zoo | |
| benfred/implicit | 3.8k | MIT | 2026-05-08 | Implicit-feedback recommenders (ALS) | |
| lyst/lightfm | 5.1k | Apache-2.0 | 2024-07-24 | Hybrid recommender | Stale |

## Simulation and RL

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| **WaimenMak/PedNStream** | 4 | MIT | 2026-12-04 | **Twin base (2026-12-11):** pedestrian network-flow simulator (TU Delft) | Alpha; pin `4a85236` (od-tracking, 3× faster than `main` in our test); see [[pednstream]] |
| WaimenMak/pednstream-workshop | 0 | MIT (pyproject; no LICENSE file) | 2026-11-18 | The author's workshop: how to use PedNStream (OD weights over time, arrivals per gate, gates, `make_network`) | Our how-to; source of the pin |
| ofer-geo/sdes-oversupply | 0 | MIT | 2026-11-13 | LightGBM vs ST-GNN hotspot forecasting (e-scooter pile-ups), with baselines, AP and "new pile-ups caught" | Reference for M1's evaluation; see [[2026-12-11-lightgbm-crowd-repos]] |
| jawherkhalifa-drugit/transit-demand-twin | 0 | MIT | 2026-11-29 | LightGBM quantile vs STGCN forecasts + SimPy simulation as the test bed | Reference for structure |
| Marius0G/clarion | 1 | MIT | 2026-11-24 | Romanian hackathon (Craiova): airport cameras, per-zone LightGBM count correction, Unity twin | Prior art; its vision part uses YOLO11 (AGPL) |
| crest-cassia/CrowdWalk | 27 | MIT | 2026-06-23 | Network pedestrian simulator with festival samples | Java + Ruby: avoid |
| toruseo/UXsim | 267 | MIT | 2026-11-10 | Mesoscopic vehicle traffic simulator | Cars, not people |
| scikit-learn-contrib/MAPIE | 1.7k | BSD-3 | 2026-12-09 | Conformal prediction intervals for the forecaster | |
| shap/shap | 26k | MIT | 2026-12-11 | Reasons for each alert | |
| optuna/optuna | 15k | MIT | 2026-12-11 | Layout search | |
| visgl/deck.gl | 15k | MIT | 2026-12-11 | Map animation (moving dots, polygons, image background) | |
| mesa/mesa | 4.0k | Apache-2.0 | 2026-12-05 | Agent-based simulation | Renamed from projectmesa |
| PedestrianDynamics/jupedsim | 104 | LGPL (API: NOASSERTION) | 2026-12-04 | Pedestrian dynamics | |
| DLR-RM/stable-baselines3 | 14.1k | MIT | 2026-11-28 | PPO and friends | |
| Stable-Baselines-Team/stable-baselines3-contrib | 746 | MIT | 2026-10-26 | **MaskablePPO**, RecurrentPPO | |
| vwxyzjn/cleanrl | 10.8k | MIT (API: NOASSERTION) | 2026-04-20 | Single-file RL | |
| Farama-Foundation/PettingZoo | 3.6k | MIT | 2026-12-01 | Multi-agent environments | |
| TencentYoutuResearch/CrowdCounting-P2PNet | 566 | custom | 2024-05-29 | Crowd counting | Check the licence |
| cvlab-stonybrook/DM-Count | 249 | MIT | 2022-06-27 | Crowd counting | Stale |

## Trust and safety

| Repo | ★ | Licence | Last push | Use |
|---|---|---|---|---|
| contentauth/c2pa-python | 111 | Apache-2.0 | 2026-12-03 | Write and read C2PA manifests |
| contentauth/c2pa-rs | 463 | MIT/Apache (API: NOASSERTION) | 2026-12-05 | C2PA core and CLI |
| facebookresearch/videoseal | 832 | MIT | 2026-11-10 | Invisible video watermark |
| facebookresearch/audioseal | 813 | MIT | 2026-11-03 | Audio watermark |
| clovaai/aasist | 318 | MIT | 2023-06-25 | Audio deepfake detection (stale) |

## Utilities

| Repo | ★ | Licence | Last push | Use | Notes |
|---|---|---|---|---|---|
| yt-dlp/yt-dlp | 213k | Unlicense | 2026-12-05 | Fetch public videos for analysis | YouTube ToS: analysis only, never redistribute; prefer organiser footage |
| SHI-Labs/NATTEN | 820 | MIT | 2026-07-26 | Dependency of all-in-one | Windows builds from source |

## APIs (bring your own keys; set budget caps)

| API | For | Notes |
|---|---|---|
| Gemini API | Video and audio understanding with timestamps, YouTube URL input, translation | Check the live model list; 1 FPS default sampling |
| fal.ai / Replicate | Hosted video, image and lip-sync models | Pay per use |
| ElevenLabs | Romanian TTS | Commercial |
| YouTube Data API v3 | Real view, like and comment counts | 10k units/day free |
| Instagram Content Publishing | Posting to a test business account | `is_ai_generated` flag; 50 to 100 posts a day |
| TikTok Content Posting | Drafts only until audited | Private-only for unaudited apps |
