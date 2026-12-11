---
tags: [research, cctv, privacy, pilot]
type: research
date: 2026-12-11
confidence: medium (abstracts only; one source is a preprint, another a concept paper)
---

# CCTV pilot: feeding the forecaster with real counts (after the hackathon)

> **Question:** which studies couple CCTV with crowd forecasting, and how would NIBIRU's cameras feed CROWD PILOT in a pilot after a win? This is not part of the 24 h build.
> Related: [[PLAN (WIP)]] · [[2026-12-11-algorithm-literature-review]] · [[overview]]

## Key findings

| Finding | Source | Confidence |
|---|---|---|
| Studies feed CCTV counts into gradient-boosted, LSTM or ensemble forecasters at mass gatherings | C1 to C5 below | Medium |
| CCTV counts fit our design unchanged: people per camera → people per zone per minute, the same zone table the twin produces | Our design | High |
| SAIL2025 retrained LightGBM during the event from live sensor data alone; that is the template for the pilot | Daamen et al. 2026 | High |

## Studies

| # | Study | What it does | Result | Confidence |
|---|---|---|---|---|
| C1 | *Drishti AI-Event Guardian* (arXiv 2606.05185, 2026, preprint) | CCTV and drone video → crowd density → gradient-boosted forecasts; tested at Kumbh Mela and the RCB victory parade | 5-minute forecasts with 8.3% mean absolute percentage error | Medium-low (not peer-reviewed). It also uses facial recognition, which we exclude |
| C2 | Karbovskii et al. 2021 (EAAI) | Counts from CCTV recordings at Kumbh Mela 2016 → ensemble of time shift, agent model and ML | 13% lower error | High |
| C3 | Kumar et al. 2025 (IEEE GIEST) | CCTV or drone → density on a 5 m grid → LSTM 2 min ahead; alerts above 3.5 people/m² and rising | Concept, not validated | Low |
| C4 | Palo et al. 2024 (IEEE I2CACIS) | Several camera counters → encoder–decoder LSTM; fixes double counting where views overlap | Promising, on an emulated set-up | Medium-low |
| C5 | Bhargavan et al. 2027 (Safety Science) | CCTV early warning at dense religious events | No abstract available yet; read it before citing | — |

## How the pilot would work

```mermaid
flowchart LR
  CAM["NIBIRU cameras"] --> CNT["On-site counter<br/>people per view per minute"]
  CNT --> ZM["Zone mapper<br/>view polygons, overlap fix,<br/>density = count / visible area"]
  ZM --> ZT["Zone table<br/>(same format as the twin's)"]
  ZT --> F["LightGBM forecaster<br/>+ twin kept in step"]
  F --> REC["Solutions → cards"]
```

1. **Before anything:** a DPIA (GDPR Art. 35), updated camera signs and a security review.
2. **Connect:** cameras at entrances and main venues, plus gate scans and Festipay, all feeding the zone table.
3. **Shadow mode:** two weeks of forecasts logged but not acted on.
4. **Retrain** LightGBM on real counts, as SAIL2025 did.
5. **Live**, with human approval of every card.

## Privacy, security and licences

- **Counts only.** Frames are processed on site and dropped. No faces, no identities, no tracking across cameras.
- **No biometric data.** We use no biometric identification or categorisation, which should keep the system outside the AI Act's biometric rules. A lawyer should confirm this before the pilot.
- **Security.** A separate camera network, signed model updates, and no video sent to the cloud.
- **Licences.** C1 and C3 use YOLOv8, which is **AGPL-3.0**, so it can't go in our core. Vet permissive detectors and crowd-counting weights with `repo-scout`.

## Implications for us

- In the pitch, CCTV is one line of the roadmap (demo moment 6). It isn't built during the 24 h.
- The privacy answers above go in [[qa-bank]].

## Sources

C1 https://doi.org/10.48550/arXiv.2606.05185 · C2 https://doi.org/10.1016/j.engappai.2021.104469 · C3 https://doi.org/10.1109/GIEST66547.2025.11387647 · C4 https://doi.org/10.1109/I2CACIS61270.2024.10649817 · C5 https://doi.org/10.1016/j.ssci.2026.107438 · SAIL2025 https://doi.org/10.14311/APP.2026.57.0052
