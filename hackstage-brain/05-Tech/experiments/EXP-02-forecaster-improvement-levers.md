---
tags: [experiment, lightgbm, alerts, simulated]
type: experiment
date: 2026-12-13
id: EXP-02
status: done; nothing adopted as the headline method
---

# EXP-02: three ways to improve the forecaster (SIMULATED)

| Field | Value |
|---|---|
| Question | Can a cheap change beat [[EXP-01-hotspot-forecaster-v1]] (v1), or close the threshold alarm's lead on raw recall? |
| Primary metric | Warning minutes per hotspot episode (a miss counts 0), at 2 false alerts a night tuned on validation; also recall, `recall_10min`, average precision for amber within 30 min on alertable rows |
| Compared | v1 (official run `20261212-234738_seeds`, saved models); threshold alarm; **hybrid** = max(v1 score, level now), one threshold; **classifier** = LightGBM on `amber_soon` (alertable rows, same settings, early stopping on validation log loss); **learning curve** = v1 refit on 17, 35 and 52 training nights |
| Data | **SIMULATED**: the 102 PedNStream nights of EXP-01, same splits |
| Seeds | 5 (learning curve: seeds 0 to 2) |
| Compute | 5.8 min for the probe and 1 min for the matched-budget check, on the laptop's performance cores; scratchpad scripts `improve_probe.py`, `hybrid_check.py`; nothing written to `hack-data` |

## Results (test nights, mean ± 95% CI over 5 seeds)

| Method | Warning min per episode | Warned 10+ min | Recall | False a night | AP (amber in 30 min) |
|---|---|---|---|---|---|
| v1 (EXP-01) | 7.39 ± 1.81 | 30% ± 11 | 49% ± 11 | 2.19 | 0.31 ± 0.10 |
| Threshold alarm | 1.81 ± 1.01 | 4% ± 5 | 58% ± 6 | 2.09 | 0.07 ± 0.02 |
| Hybrid | 7.49 ± 1.52 | 29% ± 8 | 65% ± 9 | **2.44** | 0.30 ± 0.10 |
| Classifier | 8.17 ± 0.63 | 34% ± 4 | 56% ± 16 | 2.19 | **0.41 ± 0.09** |

- **Hybrid:** at its tuned threshold it catches more than the alarm (65% against 58%, 4 of 5 seeds), but it ran over budget on test nights (2.44 false alerts a night). At matched false alerts (2 a night, read off the test curves) it trades: recall 59% against 48% for v1 and 56% for the alarm, but warning 6.3 min against 7.4, and 25% warned 10+ min ahead against 30%. **Not a free win**; useful as a deployment note ("run the alarm and the forecast together").
- **Classifier:** ranks better (AP 0.41 against 0.31) and is steadier across seeds. On the main metric the gain is not reliable: +0.8 ± 1.5 min, better in 3 of 5 seeds. Its probabilities are **miscalibrated**: rows given 0.89 reach amber 58% of the time, rows given 0.03 to 0.07 reach it 8% to 15%. It stopped at 74 to 104 trees. Use it only as the card's "X% likely" after calibration on validation nights (C8), not as the headline method.
- **Learning curve** (v1, seeds 0 to 2): warning minutes per episode 4.3 → 6.1 → 7.4 → 7.5 at 17, 35, 52 and 70 training nights; recall 37% → 45% → 52% → 52%; AP still rising slowly (0.20 → 0.26 → 0.29 → 0.30). **The alert metrics have plateaued around 50 nights**, so more simulated nights won't help much. The next gain needs real counts.
- **Severity of the hotspots v1 catches** (official thresholds, 5 seeds pooled): of the 51 hotspots that reach red, v1 catches 78% (alarm 59%; v1 better in 3 seeds, equal in 1, worse in 1) and warns 10+ min ahead on 37% (alarm 4%; v1 better in 5 of 5). The alarm's extra catches are brief blips (under 10 min, below red): 58% against v1's 31%. The episodes v1 warns about 10+ min ahead hold 55% of all amber minutes; the alarm's hold 2%.
- Late hotspots: rows stop at minute 539 (03:00) because labels need 30 min of future, so the 8 hotspots starting after 03:00 can be warned about only 20+ min ahead.

## Decision (M1, 13 Dec 00:16)

Keep v1 as the headline. Add the severity breakdown and the learning curve to the evidence (pitch charts, C10). Don't generate more nights. Classifier only as calibrated P(amber) for the cards (C8), and only if the cards (T10) get built. The hybrid is a Q&A answer, not the method.

## Caveats (what this does NOT show)

- **All numbers are SIMULATED** (PedNStream nights); nothing is measured at a real event.
- The severity classes use the project's existing thresholds (red 5/m2, 10 min) but the breakdown came after the run: report it as a breakdown, with counts, not as a pre-registered metric.
- 51 red hotspots over 5 splits: about 10 per split, so the per-split shares are noisy.
- The classifier was not tuned (leaves, learning rate, early-stopping metric). A tuned one might do better; this probe doesn't show that.
- The learning curve uses 3 seeds and one validation and test set per seed. `python -m ml.report --learning` redraws it as a chart with all 5 splits and a 7-night point (see Charts in [[EXP-01-hotspot-forecaster-v1]]).

Links: [[EXP-01-hotspot-forecaster-v1]], [[plan-core-machine]] (C8, C10), [[execution-checklist]] (T04 to T11), [[hour-log]].
