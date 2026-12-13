# Data quality report (2026-12-12 16:15 Bucharest)
SIMULATED (zone model, zones from the 2D map). 100 ordinary nights, 30 zones; amber 4 and red 5 people/m2; an episode ends after 10 min below amber.

- Amber episodes per night: median 2, min 0, max 7; calm nights (none): 5 of 100.
- Zone-minutes at amber or above: 0.48%; at red: 0.15%.
- Where episodes start, 20 min before: from green (< 3) 188, from yellow (3 to 4) 56, too early to tell 0. The green ones are the new hotspots that persistence can't see coming.
- Test nights' amber episodes for split seeds 0 to 4: [32, 31, 34, 36, 47] (enough).
- Stress night: 3 amber episodes. Demo night: format checked only.

By zone type:
```
            zones  amber_pct  red_pct  episodes  per_night
type                                                      
venue           4       3.21     0.88       231       2.31
entrance        2       0.70     0.45        10       0.10
walkway        16       0.00     0.00         2       0.02
food            2       0.00     0.00         1       0.01
fun_sport       2       0.00     0.00         0       0.00
toilets         3       0.00     0.00         0       0.00
music_spot      1       0.00     0.00         0       0.00
```
Zones with the most episodes:
```
         episodes  nights              name
zone_id                                    
Z04           139      90     Central Stage
Z03            59      50      Nibiru Arena
Z06            25      24          The Fool
Z01            10      10  Gate 1 · railway
Z05             8       7    Berăria Nibiru
```
Never at amber: fun_sport, toilets, music_spot. The forecaster can't learn hotspots there.
