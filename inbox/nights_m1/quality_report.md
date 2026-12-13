# Data quality report (2026-12-12 22:07 Bucharest)
SIMULATED (PedNStream on the 2D map, behaviour from twin/night.py, zones from the 2D map). 100 ordinary nights, 30 zones; amber 4 and red 5 people/m2; an episode ends after 10 min below amber.

- Amber episodes per night: median 4, min 2, max 10; calm nights (none): 0 of 100.
- Zone-minutes at amber or above: 0.59%; at red: 0.25%.
- Where episodes start, 20 min before: from green (below 3) 380, from 3 or more 46, too early to tell 0. The green ones are the new hotspots that persistence can't see coming.
- Test nights' amber episodes for split seeds 0 to 4: [67, 56, 63, 69, 75] (enough).
- Stress night: 4 amber episodes. Demo night: format checked only.
- Single walkways at amber (walk_density, walkway zones): 268 episodes in 9 of 16 walkway zones, median 2 a night over 100 nights; test nights for split seeds 0 to 4: [41, 28, 41, 35, 43].
- Longest wait in a queue (wait_min), by zone type: entrance 45.6 min, toilets 14.8 min, food 6.6 min, venue 3.1 min, fun_sport 2.7 min, music_spot 0.1 min.

By zone type:
```
            zones  amber_pct  red_pct  episodes  per_night
type                                                      
venue           4       3.52     1.39       326       3.26
music_spot      1       1.05     0.12        63       0.63
food            2       0.04     0.00        18       0.18
entrance        2       1.28     0.97        15       0.15
fun_sport       2       0.01     0.00         4       0.04
toilets         3       0.00     0.00         0       0.00
walkway        16       0.00     0.00         0       0.00
```
Zones with the most episodes:
```
         episodes  nights               name
zone_id                                     
Z04           191      99      Central Stage
Z06           106      77           The Fool
Z07            63      56     Piațeta Nibiru
Z05            29      26     Berăria Nibiru
Z09            18      17  Market food court
```
Never at amber: toilets, walkway. The forecaster can't learn hotspots there.
