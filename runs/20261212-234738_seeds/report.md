# CROWD PILOT run: forecaster vs baselines (SIMULATED)

**SIMULATED (PedNStream on the 2D map, behaviour from twin/night.py, zones from the 2D map).** Every number below comes from simulated nights; none is measured at a real event.
Seeds [0, 1, 2, 3, 4] (one train/val/test split each); test nights only; run took 5.8 min.
Budget: 2 false alerts a night, set on the validation nights; amber 4 people/m2; an alert is true if amber follows within 30 min.

**GO:** LightGBM warns earlier than the threshold alarm in 5 of 5 seeds (warning minutes per episode, mean over seeds: 7.4 against 1.8; episodes warned 10+ min ahead: 30% against 4%).

## Alerts (mean over seeds, min to max)
```
                              threshold       alerts_per_night       false_per_night              precision         episodes                  recall             recall_new            recall_10min         warning_median     warning_per_episode
method                                                                                                                                                                                                                                            
lightgbm         3.707 (3.687 to 3.761)  3.84 (3.267 to 4.667)    2.187 (1.6 to 2.4)   0.43 (0.345 to 0.51)  45.8 (33 to 53)  0.488 (0.377 to 0.627)  0.489 (0.385 to 0.63)  0.299 (0.217 to 0.413)     14.0 (9.0 to 22.0)  7.391 (5.547 to 8.913)
threshold_alarm  3.665 (3.619 to 3.725)  3.88 (2.667 to 4.467)  2.093 (1.467 to 2.6)  0.46 (0.418 to 0.548)  45.8 (33 to 53)   0.579 (0.543 to 0.63)   0.57 (0.516 to 0.63)    0.041 (0.0 to 0.087)       1.4 (1.0 to 2.0)   1.81 (0.783 to 2.848)
time_of_night    2.479 (2.445 to 2.523)   2.027 (2.0 to 2.067)  1.893 (1.733 to 2.0)   0.066 (0.0 to 0.133)  45.8 (33 to 53)    0.043 (0.0 to 0.087)   0.022 (0.0 to 0.049)    0.035 (0.0 to 0.087)  22.625 (16.5 to 27.0)    0.926 (0.0 to 2.109)
```

## Forecast error on test nights (hotspot level, people/m2)
```
                                         rmse           rmse_weighted           rmse_at_amber                  ap_new
method        horizon                                                                                                
lightgbm      10        0.197 (0.19 to 0.204)   0.28 (0.265 to 0.309)  1.313 (1.136 to 1.559)  0.341 (0.298 to 0.415)
              20       0.239 (0.227 to 0.251)  0.343 (0.318 to 0.382)  1.712 (1.478 to 1.981)  0.259 (0.143 to 0.368)
              30        0.255 (0.236 to 0.27)  0.365 (0.333 to 0.406)  1.803 (1.533 to 2.046)  0.324 (0.187 to 0.425)
persistence   10       0.379 (0.358 to 0.391)   0.543 (0.51 to 0.568)  2.165 (1.876 to 2.428)  0.042 (0.031 to 0.053)
              20       0.484 (0.451 to 0.511)   0.687 (0.634 to 0.74)    2.8 (2.417 to 3.168)  0.018 (0.008 to 0.024)
              30       0.535 (0.499 to 0.567)  0.752 (0.692 to 0.813)   3.093 (2.679 to 3.42)  0.013 (0.007 to 0.017)
time_of_night 10       0.402 (0.375 to 0.434)  0.646 (0.584 to 0.757)  3.828 (3.642 to 4.256)  0.009 (0.006 to 0.011)
              20       0.404 (0.377 to 0.434)  0.649 (0.586 to 0.757)  3.829 (3.642 to 4.256)   0.01 (0.008 to 0.012)
              30       0.404 (0.377 to 0.434)  0.649 (0.586 to 0.757)  3.829 (3.642 to 4.256)   0.01 (0.008 to 0.013)
```

## Data and preflight
- Hotspot level (D-019): stage zones (venue, music_spot) are not scored; every other zone takes the highest of its busiest walkway's density, its density and its queue wait (10 min counts as amber 4/m2, 20 min as red 5/m2).
- 102 nights, 25 scored zones of 30 (not scored: Z03, Z04, Z05, Z06, Z07), 1,338,750 rows, 36 features.
- Seed 0: train 70 nights, val 15, test 15 with 51 amber episodes, 46 of them from green.
- Seed 1: train 70 nights, val 15, test 15 with 33 amber episodes, 31 of them from green.
- Seed 2: train 70 nights, val 15, test 15 with 46 amber episodes, 45 of them from green.
- Seed 3: train 70 nights, val 15, test 15 with 46 amber episodes, 41 of them from green.
- Seed 4: train 70 nights, val 15, test 15 with 53 amber episodes, 52 of them from green.
- Checked: labels = level [10, 20, 30] min later on every row; no feature changes when every value after minute 284 changes; no hidden settings; no stage rows; splits apart.
