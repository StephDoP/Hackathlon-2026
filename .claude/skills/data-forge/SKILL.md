---
name: data-forge
description: Get the data a model or demo needs, using real public data first and synthetic or semi-synthetic data only where real data can't be had. Documents every dataset with a data card (source, licence, size, real vs simulated parts, calibration targets, seed). Use it when the user says "we need data", "generate a dataset", "simulate attendees/fans/engagement", "fake data for the demo", "where can we get X data", "calibrate" or "make it realistic", or when a model needs training data, even if they only describe the model.
---

# data-forge: honest data, fast

Some of the judges own the festival's real numbers. Data that is obviously invented, or invented and presented as real, destroys credibility. Real data where possible, with calibrated and clearly labelled simulation elsewhere, builds it. A learning curve also only means something if the data underneath has a signal the model can learn.

## Step 1: real data first

Check `hackstage-brain/05-Tech/data-sources.md` for the catalogue and calibration numbers. Typical real sources:

- Organiser-provided footage and tracks (ask)
- YouTube Data API (views, likes, comments)
- SnapUGC (90k short videos with engagement labels) and SMP-Video (gated)
- TokBoard, Deezer, Last.fm, Kworb, MusicBrainz
- Open-Meteo

Spotify's dev-mode API no longer returns popularity or followers (since Feb 2026), so don't plan on it.

## Step 2: semi-synthetic beats fully synthetic

When decisions are simulated but outcomes can come from real labels, do that. For example, build a bandit whose arms are clusters of real videos and whose rewards are their real engagement labels (supervised-to-bandit conversion). The upward curve then rests on real outcomes.

## Step 3: fully synthetic, when unavoidable

1. **Decide what the data is for.** Name the model or decision it feeds and generate only the fields it needs.
2. **Write a generative story:** entities, arrival processes, choices and outcomes. Use heavy tails where reality has them (views and spend are log-normal or power-law), daily and hourly seasonality, and correlated features rather than independent uniform noise.
3. **Calibrate** to cited numbers: NIBIRU about 42k visitors a day, 120k peak on 15 Aug, a 30k Arena; Beach, Please! about 150k people, 30k foreign, 134k on day 2; Instagram engagement rate 1.58%. Put the targets in the data card.
4. **Embed a known signal** for the model to learn, with noise and confounders so success isn't trivial. Record it so the experiment can check whether the model recovers it.
5. **Seed everything** and save the generator config next to the data.
6. **Validate** by comparing summary statistics with the calibration targets in a small table.

## LLM-generated text data (comments, captions, personas)

Vary the prompts and personas, remove duplicates, check that the label isn't leaked in the text, and include Romanian where the real audience is Romanian. Keep a small sample checked by a human.

## Data card (always)

Write `05-Tech/data/<name>.md` from `Templates/data-card.md`: source or generator, licence or ToS, size and path, fields, which parts are real and which synthetic, calibration targets with sources, seed and config, known biases, and retention.

## Storage and law

- Store data under `C:\Users\s419784\hack-data\` (env `HACK_DATA`), never in the repo or OneDrive.
- No personal data about real fans; synthetic people only. Respect platform ToS: analysis, not redistribution.
- Before the event, downloading datasets counts as preparation. The processing code is written during the 24 h.
