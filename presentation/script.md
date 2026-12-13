# CROWD PILOT: 10-minute pitch script (Hackstage 2026 final)

Generated from the speaker notes of `presentation/CROWD_PILOT_pitch.pptx` (source of truth: rebuild with `node presentation/build_deck.js`).
Speakers: M1 = algorithm and results · M2 = twin, recommendations, roll-out · M3 = dashboard and demo. All results SIMULATED.

| # | Slide | Speaker | Time | Running total | Words |
|---|---|---|---|---|---|
| 1 | Hook | M2 | 0:30 | 0:30 | 60 |
| 2 | Problem | M2 | 0:45 | 1:15 | 85 |
| 3 | Solution in one sentence | M2 | 0:35 | 1:50 | 52 |
| 4 | How it works | M2 | 0:50 | 2:40 | 112 |
| 5 | Validating the idea | M2 | 0:45 | 3:25 | 79 |
| 6 | The algorithm | M1 | 0:45 | 4:10 | 96 |
| 7 | Results | M1 | 0:45 | 4:55 | 77 |
| 8 | Live demo, night 101 (unseen) | M3 | 2:20 | 7:15 | 150 |
| 9 | Recommendations that pay for themselves | M2 | 0:55 | 8:10 | 124 |
| 10 | Real-life roll-out at NIBIRU | M2 | 0:50 | 9:00 | 102 |
| 11 | Honest limits and next steps | M1 | 0:30 | 9:30 | 50 |
| 12 | Close and ask | M2 | 0:30 | 10:00 | 37 |
| | **Total** | | **10:00** | | **1024** |

Spoken words: 1024 (about 7.9 min at 130 words a minute); the rest of the 10:00 is the demo clicks, pauses and slide changes.

## Demo checklist (M3, before going on stage)

- `cd app && npm run build && npm run preview`, Wi-Fi off, browser full screen at 100% zoom; open `http://127.0.0.1:4173/?t=00:40`.
- Keys: Space play/pause, 2 = 5×, 3 = 20×, change `?t=` in the address bar to jump.
- Fallback: the backup video, and slide 8 shows the three moments as screenshots.

## 1. Hook · M2 · 0:30 (running 0:30)

Good morning. We are CROWD PILOT. At NIBIRU, when the Arena headliner ends, thousands of people start walking at the same moment. In our digital twin of the festival, about 25 minutes later the walkway behind Berăria turns red. Not once: in 52 of 100 simulated nights. We built a system that sees this coming, and does something about it.

## 2. Problem · M2 · 0:45 (running 1:15)

Why does it matter? Crowd density turns dangerous in minutes. In our 100 simulated nights, 306 of the 325 hotspots started from a calm level only 20 minutes earlier. Today, staff see a jam on a camera once it is already there, and the fixes, closing gates and sending security, are reactive and costly. And it is not theoretical: at Love Parade in 2010, 21 people died in a crush on an access ramp. At Astroworld in 2021, 10 people died during the headliner’s set.

## 3. Solution in one sentence · M2 · 0:35 (running 1:50)

CROWD PILOT is an AI digital twin of NIBIRU, and it does two things. Forecast: it predicts crowd hotspots 10 to 30 minutes ahead. Nudge: it recommends what to do about them, a measure for the staff plus rewards and hints for the attendees, and none of them cost the festival money.

## 4. How it works · M2 · 0:50 (running 2:40)

Here is how it works. We built a digital twin of the site: a pedestrian-flow model, PedNStream, on our own map of NIBIRU, with a behaviour layer for sets, bars, food and queues. We ran 100 nights and recorded every zone, every minute. A hotspot has one definition, our decision D-019: the busiest walkway, the zone’s density or the queue wait, whichever is worst. Stages do not count, people stand close there by design. On top of that, LightGBM forecasts 10, 20 and 30 minutes ahead. Five models vote, and when three agree an alert fires. Each alert brings a plan A and a plan B, and everything shows on one dashboard.

## 5. Validating the idea · M2 · 0:45 (running 3:25)

First question: is there anything to predict at all? We simulated 100 nights at a realistic 34 to 50 thousand people. One million, seven hundred forty-four thousand rows passed our data checks. With one clear hotspot definition we found 325 hotspots, and 16 patterns that come back in five or more nights. The walkway behind Berăria alone went red in 52 of them. Hotspots are not random. They repeat, so we can plan for them before the gates open.

## 6. The algorithm · M1 · 0:45 (running 4:10)

So we built a forecaster. LightGBM, gradient-boosted trees: fast, good on table-like data, and explainable. For every zone and minute it reads 36 signals: the crowd now, the last 15 minutes, the neighbouring zones and the line-up. It predicts the hotspot level 10, 20 and 30 minutes ahead. We trained five models on five different splits of the nights. An alert fires only when three of the five agree, and the share that agrees is our probability. For the tech judges: we split by night, set thresholds on validation nights, and a preflight blocks any look-ahead.

## 7. Results · M1 · 0:45 (running 4:55)

Does it work? On test nights the models never saw, we compare it with a threshold alarm on the current level, tuned to the same two false alerts a night. LightGBM gives 7.4 minutes of warning per hotspot, against 1.8. It warns 10 or more minutes ahead on 30 percent of hotspots, against 4 percent. And it held in five out of five data splits. All of this is simulated, and always shown next to the baseline.

## 8. Live demo, night 101 (unseen) · M3 · 2:20 (running 7:15)

DEMO STEPS (dashboard: cd app && npm run build && npm run preview, Wi-Fi off; open http://127.0.0.1:4173/?t=00:40). Screenshots: presentation/img/t0040.png, t0048.png, t0118.png, t0048_plan.png.
[open ?t=00:40] Let me show you. This is night 101. No model ever saw it: not in training, not in validation, not in testing. It is 00:40. The dots are people in the twin, the colours are the hotspot level. Calm.
[press 2 for 5x speed, Space to play] At 00:48, an alert on Arena approach. Four of five models agree; amber expected at 01:18. And in the same minute the recommendations panel shows the plan for that zone. Plan A: stewards keep the walkway moving, a free ten-minute outro DJ at the Arena so the crowd leaves in a trickle, and a sponsor-paid charging lounge at Museum of the Planets to split the flow. Plan B is right below it.
[go to ?t=01:18] 01:18: the hotspot arrives, exactly where we said. Warned 30 minutes ahead.
[go to ?t=01:40] And we show our misses: Bar promenade at 01:17 and Berăria approach at 01:38 came without a warning, the grey rings. That is the next model iteration.
FALLBACK: if the demo stalls, say “let me show you the recording” and play the backup video; this slide has the three moments as screenshots.

## 9. Recommendations that pay for themselves · M2 · 0:55 (running 8:10)

Now the heart of it: what to do. For every recurring hotspot we prepare two plans before the event. A staff measure from our knowledge base, S01 to S05: open a second spot, point people to a short queue, stewards on the walkway, open gate lanes, or hold entry. Plus nudges for the attendees. A crowd photo from the stage keeps people in place for five minutes, and it is free. A numbered jersey drop at a quiet spot is sold, so it earns money. An outro DJ, a front-pit pass for the next act. Every nudge is free, sponsor-paid or pays for itself. To be honest: these plans come from 100 simulated nights, and we have not yet tested them in the twin.

## 10. Real-life roll-out at NIBIRU · M2 · 0:50 (running 9:00)

Can it run for real? Yes, with data NIBIRU already has or can get cheaply: ticket and gate scans, Wi-Fi and Bluetooth device counts, people-counting on existing cameras with aggregate numbers only and no faces, bar and toilet queues, and app check-ins. We calibrate the twin on past editions. Then three steps. Shadow mode for one night: alerts only, the staff do nothing, and we measure the lead time. A pilot on two or three hot zones. Then live, on the ops dashboard, the LED screens and the app. It runs on a laptop, so there is no new hardware to start.

## 11. Honest limits and next steps · M1 · 0:30 (running 9:30)

What is left. Everything is simulated, and the twin needs calibration on real counts. The plans need with-versus-without tests in the twin; the tools already exist. And the model missed two of three hotspots on night 101. Misses tend to be the short ones, and that is our next iteration.

## 12. Close and ask · M2 · 0:30 (running 10:00)

So our ask is simple: let us run CROWD PILOT in shadow mode at the next NIBIRU. One night, no risk, real numbers. The payoff: fewer crushes, happier attendees, and sponsors paying for the nudges. Thank you.
