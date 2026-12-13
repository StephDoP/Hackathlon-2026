# Data quality report (2026-12-12 20:46 Bucharest)
SIMULATED (PedNStream on the 2D map, behaviour from twin/night.py, zones from the 2D map). 100 ordinary nights, 30 zones; amber 4 and red 5 people/m2; an episode ends after 10 min below amber.

- Amber episodes per night: median 4, min 2, max 10; calm nights (none): 0 of 100.
- Zone-minutes at amber or above: 0.59%; at red: 0.26%.
- Where episodes start, 20 min before: from green (below 3) 385, from 3 or more 49, too early to tell 0. The green ones are the new hotspots that persistence can't see coming.
- Test nights' amber episodes for split seeds 0 to 4: [66, 55, 66, 71, 74] (enough).
- Stress night: 3 amber episodes. Demo night: format checked only.

By zone type:
```
            zones  amber_pct  red_pct  episodes  per_night
type                                                      
venue           4       3.52     1.42       332       3.32
music_spot      1       1.04     0.13        63       0.63
food            2       0.05     0.00        20       0.20
entrance        2       1.28     0.97        15       0.15
fun_sport       2       0.01     0.00         4       0.04
toilets         3       0.00     0.00         0       0.00
walkway        16       0.00     0.00         0       0.00
```
Zones with the most episodes:
```
         episodes  nights               name
zone_id                                     
Z04           190      99      Central Stage
Z06           108      80           The Fool
Z07            63      57     Piațeta Nibiru
Z05            34      30     Berăria Nibiru
Z09            20      19  Market food court
```
Never at amber: toilets, walkway. The forecaster can't learn hotspots there.
