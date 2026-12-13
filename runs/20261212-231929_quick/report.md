# CROWD PILOT run: forecaster vs baselines (SIMULATED)

**SIMULATED (PedNStream on the 2D map, behaviour from twin/night.py, zones from the 2D map).** Every number below comes from simulated nights; none is measured at a real event.
Seeds [0] (one train/val/test split each); test nights only; run took 0.9 min.
Budget: 2 false alerts a night, set on the validation nights; amber 4 people/m2; an alert is true if amber follows within 30 min.

**GO:** LightGBM warns earlier than the threshold alarm in 1 of 1 seeds (warning minutes per episode, mean over seeds: 7.5 against 0.0).

## Alerts (mean over seeds, min to max)
```
                 threshold  alerts_per_night  false_per_night  precision  episodes  recall  recall_new  warning_median  warning_per_episode
method                                                                                                                                     
lightgbm             3.731             4.067            2.067      0.492      51.0   0.569       0.609             9.0                7.510
threshold_alarm      3.994             0.000            0.000        NaN      51.0   0.000       0.000             NaN                0.000
time_of_night        2.619             2.000            1.800      0.100      51.0   0.059       0.022            17.0                0.784
```

## Forecast error on test nights (hotspot level, people/m2)
```
                        rmse  rmse_weighted  rmse_at_amber  ap_new
method        horizon                                             
lightgbm      10       0.196          0.271          1.136   0.415
              20       0.240          0.331          1.501   0.348
              30       0.258          0.360          1.676   0.423
persistence   10       0.380          0.541          2.176   0.053
              20       0.483          0.682          2.779   0.022
              30       0.533          0.745          3.071   0.017
time_of_night 10       0.396          0.630          3.642   0.011
              20       0.397          0.631          3.642   0.012
              30       0.397          0.631          3.642   0.013
```

## Data and preflight
- Hotspot level (D-019): stage zones (venue, music_spot) are not scored; every other zone takes the highest of its busiest walkway's density, its density and its queue wait (10 min counts as amber 4/m2, 20 min as red 5/m2).
- 102 nights, 25 scored zones of 30 (not scored: Z03, Z04, Z05, Z06, Z07), 1,338,750 rows, 36 features.
- Seed 0: train 70 nights, val 15, test 15 with 51 amber episodes, 46 of them from green.
- Checked: labels = level [10, 20, 30] min later on every row; no feature changes when every value after minute 284 changes; no hidden settings; no stage rows; splits apart.
