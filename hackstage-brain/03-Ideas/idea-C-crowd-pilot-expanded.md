---
tags: [idea, deep-dive, live-festivals, reinforcement-learning, digital-twin, crowd-flow]
type: idea-deep-dive
date: 2026-12-06
status: draft for the D-002 team call
challenge: Live & Festivals
parent: "[[idea-C-crowd-pilot]]"
score: 4.25
score_card: 4.05
confidence: medium (organiser figures are claims; every simulated number is labelled)
---

# C. CROWD PILOT, expanded: mission control for NIBIRU

> **CROWD PILOT is mission control for NIBIRU. It forecasts where the crowd will be in the next 30 minutes and moves it with app nudges, staff and shuttles, so fans queue less, side stages fill up and every zone stays below the safe-density limit.**

> **Update 2026-12-06:** the team set the overall goal to a 2D crowd twin for planning and review before and after events: [[goal-nibiru-crowd-twin]]. The live RL control described here is now the stretch goal ("during"). Calibration, scenarios, the fact check and the evidence rules still apply.

This note expands [[idea-C-crowd-pilot]] for the D-002 call ([[decision-log#D-002]]). Facts were re-checked on 2026-12-06, and some numbers elsewhere in the vault did not hold up (see [[#Fact check (2026-12-06)]]). Nothing here is code; it is the plan for the 24 h.
Working name: CROWD PILOT. Alternatives that match NIBIRU's space-themed festivals (Galaxia, Nebula X, Stardust, Retrograde): ORBIT, MISSION CONTROL.

## TL;DR

1. **What changes from the card.** It is no longer a "crowd safety dashboard"; it becomes **flow plus discovery**. The twin and the RL policy stay the same, but the reward now also counts side-stage audiences and sponsor footfall. That connects it to the brief ("grows audience … or gives our artists, talents and clients a better service"). Safety becomes a hard guarantee instead of a term to trade off.
2. **The demo replays a night the jury lived through.** On the second night of Beach, Please! 2026 (120,000+ on site), bad weather grounded the headliner's flight from Paris and the set moved to about 04:00. We replay that night: the static plan against CROWD PILOT.
3. **Feasibility goes up.** A count-based zone model replaces the Mesa agent model, so a million training steps take minutes on a laptop CPU (an estimate; measure at H6). The critical path has no video pipeline, no paid API and no dependence on organiser data.
4. **The honest weak spots remain.** Every improvement the policy shows is simulated, it misses the Jackpot entirely, and its fit with the brief is indirect. [[idea-A-encore]] still leads on the rubric: 4.65 against C's re-scored 4.25.
5. **"Will fans follow a push?" gets a chart, not a promise.** A compliance sweep shows the benefit from 0% (staff and shuttle levers only) up to 15% of nudged fans acting, calibrated on public push benchmarks.

## Why it could win, and why it might not

| For | Against |
|---|---|
| The people who own the problem sit on the jury: Selly (BP), Ștefan Lucian (NIBIRU), Mihai Ionică (NIBIRU web) | The brief leads with audience, engagement and views, so creative jurors may see ops software as "not entertainment" |
| The brief's second clause ("… or gives our artists, talents and clients a better service") and Live & Festivals ("before, during and after") both cover it | It has nothing to do with the Jackpot |
| The organisers say they "changed flows" in 2026 and promise "simpler access" in 2027 | All uplift is simulated, so "your simulation is made up" will be the first question |
| Strongest team fit: M1's RL PhD (PPO with action masking) is the core, and M2's security background gets real work (privacy, push-channel security) | Unless the story and the map carry it, the demo is a dashboard |
| RL produces a learning curve naturally, and the baseline (a tuned rule playbook) is strong and honest | Monitoring tools, planning twins and theme-park apps are prior art, so there is no "world first" |
| Few dependencies: numpy, gymnasium, Stable-Baselines3 and a front end | Its value depends on organiser processes (staffing, shuttles) that we can only simulate |

## The problem, with evidence

| Evidence | Source (confidence) |
|---|---|
| **BP 2026, second night: 120,000+ on site.** The festival blamed bad weather for grounding Playboi Carti's flight from Paris (one report cites a yellow rain warning). The set moved to about 04:00 and tens of thousands waited for it. The organisers waited to announce anything until they knew whether he could still arrive that night, then gave the new slot on Instagram. A parent said: "în fața scenei este foarte aglomerat" (it's very crowded in front of the stage). Day-ticket holders were offered another day, a 2027 pass or a refund | Euronews RO ×3 (medium-high; the sources disagree on whether he played the same night or the next) |
| BP 2026: 600,000+ visits over five days (about 120k a day), 30k of them foreign. **Over €11M spent inside the festival**, which is about **€18 per person per day** by our arithmetic | Stirile ProTV, 13 Jul 2026, quoting Selly (medium: an organiser claim, method not given) |
| NIBIRU 2026: 42,000 visitors a day on average (50,000 including the BP days). Peaks of 82,000 on a Galaxia day and about 90,000 on Sat 1 Aug | Zile și Nopți; G4Media (advertorial) (medium: organiser figures, method not given) |
| NIBIRU was open 18:00 to 03:00. Water cost 13 lei, beer 16 to 22 lei, a burger 30 to 70 lei. There were queues on opening day, including at the on-site supermarket | Playtech, 22 Jul 2026 (medium) |
| At K-POP DAYS, fans were at the gates from 05:00 with numbered wristbands to hold their places in line | Zile și Nopți, 2 Aug 2026 (medium) |
| The organisers "au lucrat la transport, au modificat fluxuri" (worked on transport, changed flows) and promise "acces mai simplu" (simpler access) in 2027. The 2027 season runs 24 Jun to 5 Sep (74 days) | Zile și Nopți, 1 Sep 2026 (medium) |
| Festipay already manages NIBIRU's operational data on flows and transactions (it confirmed the 1M-visit milestone) | Zile și Nopți, 10 Aug 2026 (medium) |
| BP 2024: hundreds of festival-goers waited for trains on the unshaded Costinești platform during a red heat warning. CFR apologised and promised to modernise the halt | Spotmedia; Știri pe surse, 15 Jul 2024 (high) |
| BP 2024: 120 buses ran non-stop on the Constanța–Mangalia route, with extra trains and a purpose-built access road | G4Media, 9 Jul 2024 (medium: advertorial) |

**So what.** The worst crowding comes from the schedule (headliners, closing time, rain), not from the average day, yet staffing and shuttle timetables are sized for the average. The signals needed to act early already exist in the organisers' own systems: gate scans, Festipay and the app.

## The sharpened concept: four levers, three outcomes, one guarantee

| Levers (what it can do) | Outcomes (what it optimises) | Guarantee (what it never trades) |
|---|---|---|
| **Nudge:** app pushes, badges on the map, screens ("no queue at Bar 4", "surprise set at Center Stage in 10 min", "buses every 3 min from 05:00") | **Flow:** fewer person-minutes spent queuing at bars, gates and shuttles | **Safety:** no zone goes above the density limit. A shield blocks any action that sends people towards a busy zone, and a person approves schedule changes and mass pushes |
| **Staff:** open or close tills, move gate lanes | **Audience:** fans reach side stages and emerging acts, and they open the app because it is useful | |
| **Shuttles:** dispatch extra buses ahead of a wave | **Revenue:** spending at quiet bars, plus footfall for sponsors (nudges become inventory sponsors can buy) | |
| **Schedule (human-approved only):** extend a DJ set, or start a fill-in act during a delay | | |

An illustration, not a forecast: one extra 18-lei drink for every ten visits, across 2.6M visits, comes to about 4.7M lei (about €0.9M) a season.

### Positioning options

| Framing | Pitch line | For | Against |
|---|---|---|---|
| Safety twin | "Predict and prevent dangerous crowding" | Clear social value | Off-brief and fear-led; questions about liability take over the Q&A |
| Flow plus spend | "Shorter queues, more sales" | A case in euros for the owners | "Nudging people to spend" sounds manipulative, and it is still off the audience brief |
| **Flow plus discovery (recommended)** | **"Every queue is an audience you're wasting"** | Hits the brief (artist audiences, app engagement, sponsors), keeps safety as a guarantee, and needs the same build | The discovery value is simulated, and the reward has one more term to tune |

### Users

| User | Job to be done |
|---|---|
| Ops and safety manager | See the next 30 minutes and get ranked actions with reasons, approved in one tap |
| Festival app and marketing team | Send pushes that help and don't annoy, and give fans a reason to open the app every night |
| Emerging and side-stage artists (Global Records roster) | Fuller crowds at early and side-stage sets |
| Sponsors and bar operators (WBT partners) | Footfall from sponsored nudges that can be measured; shorter queues mean more sales |
| Fans (30k foreign at BP 2026) | Less waiting, and clear information in their own language |

## Demo spine: the night the headliner's flight was grounded (90 s)

The replay is precomputed and labelled **SIMULATED (calibrated twin)**.

1. **Map:** NIBIRU's zones coloured by density, with queue badges, buses and a clock, on a BP night with 120,000 people on site.
2. **Event at 21:00:** "Headliner's flight grounded; new slot 03:00 to 04:00, not yet confirmed." Rain starts at 22:00. The twin's 30-minute forecast turns the Arena approach and the covered bars amber.
3. **Split screen at 60× speed:** the static plan against CROWD PILOT, with an action log that explains each move (illustrative lines):
   - `21:10` Nudge 8% of app users near the Arena: "Center Stage: surprise set in 10 min" (Arena approach forecast at 4.4 people/m² by 21:40) · approved
   - `22:05` Open 3 extra tills at Promenada (forecast queue drops from 14 to 6 min)
   - `00:40` Send out 20 extra buses early (a wave of early leavers is forecast after the rain)
   - `03:20` Push in RO, EN, BG and HU: "Headliner at 04:00. Buses every 3 min from 05:00"
4. **Scoreboard:** person-minutes queuing, minutes above the density limit (zero is the bar), spend in euros, side-stage audience-minutes, pushes per fan.
5. **Proof tab:** the learning curve against baselines (5 seeds, 95% CI), the table of held-out scenarios and the compliance sweep, all labelled as simulated.
6. **Phone mock (Should):** the push as a fan sees it, tagged "AI-assisted".

**Pitch guidance.** Present the night as the organisers' save, never as a failure: "you got a headliner on stage at 04:00 in front of 120,000 people; this is mission control for the next time". Don't name the artist on stage, because the jury knows which night it was. Don't mention crowd disasters: sell comfort and flow, and present safety as the guarantee. Hook: *an aerospace engineer built mission control for a resort named after a planet.*

## How it works

```mermaid
flowchart LR
  SIG["Signals<br/>gate scans · Festipay per bar<br/>app location, opt-in, per zone<br/>schedule changes · weather"] --> EST["State estimator<br/>twin + filter"]
  EST --> FC["30-min forecast<br/>twin roll-outs"]
  FC --> POL["RL policy<br/>MaskablePPO"]
  POL --> SH["Safety shield<br/>hard rules"]
  SH --> OPS["Ops console<br/>approve; auto only for low-risk nudges"]
  OPS --> ACT["Actions<br/>push · map · screens<br/>tills · shuttles · set times"]
  ACT --> SITE["NIBIRU<br/>at the hackathon: the twin"]
  SITE --> SIG
```

At the hackathon, the twin stands in for NIBIRU and generates the signals. In production, real signals replace it, and the state estimator keeps correcting the twin from sensor counts, the way a navigation filter fuses sensors (this is where M1's aerospace background comes in).

| Component | Hackathon version | Production version | Owner |
|---|---|---|---|
| Twin | Count-based zone model in numpy behind a gymnasium API, calibrated (see below) | The same model, fitted to 2026 Festipay, gate and app data | M1 |
| Forecaster | Monte Carlo roll-outs of the twin, 30 min ahead | Roll-outs plus a learned correction on live counts (LightGBM or Chronos) | M2 |
| Policy | MaskablePPO (sb3-contrib, MIT) | The same, retrained before each event on that event's schedule | M1 |
| Shield and approval | A list of rules plus an "approve" button in the UI | The same, plus roles, an audit log and two people to sign off a site-wide push | M2 |
| Nudge texts | Templates written by an LLM in 4 languages, precomputed and labelled | Templates approved by the marketing team and filled in live | M2 |
| UI | A replay player over precomputed JSON: map, split screen, action log, charts | A live ops console plus a map overlay in the app | M3 |

UI stack (D-003): for C, a static web front end that plays replay JSON (SVG or deck.gl map) suits the map animation best. Streamlit works if M3 prefers it. Decide with M3.

## The twin

**Why not Mesa.** PPO needs about 10⁶ environment steps per seed, and Mesa runs Python code for every agent at every step. With 40,000 agents, that would take days; even at 1 agent = 100 people, it costs about an hour per seed. In a count-based model, each zone holds counts by fan type and activity, and transitions are vectorised, so a step costs a fraction of a millisecond. The PPO update then sets the pace: about 10 to 20 minutes per million steps on a CPU (an estimate; measure at H6). The map can still show individual dots.

| Element | Design (assumptions marked) |
|---|---|
| Time | 5-minute steps. NIBIRU nights run 18:00 to 03:00 (108 steps); BP nights run 18:00 to 06:00 (144 steps) |
| Zones | **Must (6):** gates, Arena, Center Stage and side stages, Promenada and bars, beach, transport hub. **Should (10 to 12):** split the bars, add Berăria, The Fool, toilets, a second gate and the CFR halt. Areas and walking distances traced from the official map (a prep task) |
| Fan types | 4 types (hip-hop, pop/roster, event-specific such as K-pop, casual/beach), each split into app-with-push and no app: 8 cohorts |
| Arrivals | Driven by the schedule, following a gate profile scaled to the day's total; limited by transport capacity at the hub |
| Stage choice | Logit over the line-up: artist pull × genre affinity − walking time − crowding, plus a nudge term for fans who comply. Artist pull comes from **real** Deezer fan counts or YouTube views |
| Queues | For each service cluster: open tills × service rate (assumption: 45 s per cashless order). Waiting time from Little's law. Above about 10 min, some fans give up and the sale is lost |
| Walking | 1.34 m/s free flow, slowing as density rises (Weidmann's fundamental diagram), modelled as a lag of 1 to 3 steps |
| Spend | Propensity per person-hour × Playtech prices, calibrated to about €18 per person per day (the BP claim) |
| Nudges | Only app users with push enabled can comply. Base compliance depends on the message (info 2%, offer 5%, sponsor offer 8%) and is swept from 0 to 15%. It decays with repeated pushes, and each push carries a small opt-out risk |
| Egress | The end of the headliner and closing time send waves to the hub, served by bus trips (assumption: 80 people per trip, 40-min round trip) and train slots |

### Calibration targets

| Quantity | Target | Source |
|---|---|---|
| Normal NIBIRU day | 42,000 | Zile și Nopți (organiser) |
| Big NIBIRU day | 82,000 to 90,000 | G4Media (advertorial); Zile și Nopți |
| BP night | 120,000+ | Euronews RO |
| Arena / Berăria | 30,000 / 1,000 seats | Zile și Nopți |
| On-site spend | about €18 per person per day | derived from Stirile ProTV (Selly) |
| Push opt-in | about 50% of app users | Airship 2025 medians (49% iOS, 53% Android); a benchmark, not NIBIRU data |
| Visitors with the app and push enabled | 30% (swept 15 to 60%) | assumption; ask the organisers |
| Push response | base 3%. Generic pushes average 1.7 to 2.8% click-through; contextual pushes get about 14% opens | Pushwoosh 2025; Batch 2025 (vendor benchmarks) |
| Density limits | amber at 4 people/m², red at 5, in areas where people walk; the stage front follows the event's safety plan | crowd-science sources (see Sources); ask the organisers |
| Shuttle fleet | 120 buses | G4Media, BP 2024 (advertorial) |

**Validation:** simulated daily totals, peaks and spend must land within ±10% of these targets. That table goes in the pitch ("our twin reproduces your numbers"). The dataset gets a data card (`data-forge` skill) recording the seed and the generator config.

### Scenarios

| Scenario | What happens | Use |
|---|---|---|
| Normal day | 42k visitors, clear weather | Training |
| Big day | 90k visitors, a Galaxia-style line-up | Training |
| BP night | 120k on site, three stages, a wave of leavers at closing | Training |
| Heat wave | Red heat warning: more demand at bars and for water, longer stays on the beach | Training |
| Rain | Fans crowd the covered bars; some leave early | Training |
| **Grounded headliner** | The slot moves to about 04:00 with an uncertain arrival time, plus rain | **Held out (the demo)** |
| Mass egress | The Arena empties at 02:00 before the trains start | Held out |

## The RL problem

| Element | Choice |
|---|---|
| Observation (~50 to 80 numbers) | Per zone: density as a fraction of the limit, queue length, inflow over the last 15 min, forecast inflow over the next 30 min, open tills. Global: time (sin/cos), minutes to the next set start and end on each stage, scenario flags (delay, rain, heat), buses available, nudge budget left |
| Action (MultiDiscrete, every 5 min) | Nudge target (none or zone k) × nudge type (info, offer, sponsor) × extra till (none or zone k) × shuttles (0, +5 or +10) × schedule (none, or extend / fill-in) |
| Masks | No nudge towards a zone that is amber or forecast amber. An hourly nudge budget, the staff pool and the fleet size cap the other actions. Schedule actions only at changeovers or during a delay, at most 2 a night |
| Reward | Priced in euro-equivalents (see below) |
| Shield | Fixed rules applied after the policy acts: block nudges into amber or red zones; if a zone is forecast red within 15 min, force relief actions and alert a person; never take staff away from a busy zone. Every activation is counted and logged |
| Algorithm | MaskablePPO, MLP 256×256, γ = 0.99 (an effective horizon of about 8 h at 5-min steps), 4 environments (the laptop's thermal limit). Curriculum from normal to big to disrupted days. The uncertain parameters are randomised (compliance, demand ±30%, service rate ±20%, app share) |
| Baselines | **B0, static plan:** the published schedule, a staff roster sized for the average day, a fixed shuttle timetable, no nudges. **B1, tuned rule playbook:** threshold rules for tills, nudges and buses, grid-searched on the training scenarios with the same evaluation budget as PPO (this is the fair comparison). **B2, MPC (stretch):** choose the action whose 30-min twin roll-outs score best; strong, but slow |
| Budget | 5 seeds × about 1M steps, run in the background from H6 to H12 |

$$r_t = -v\,Q_t \;-\; w_r R_t \;-\; P\,\mathbf{1}[\text{any zone red}] \;+\; S_t \;+\; w_d D_t \;-\; C_t$$

- $Q_t$: person-minutes spent queuing in the step. $v$: the value of a fan-minute (e.g. €0.10, an assumption).
- $R_t$: person-minutes above amber. $P$: a large penalty (the shield should mean it is never paid).
- $S_t$: spending in euros. $D_t$: side-stage audience-minutes from fans who acted on a nudge.
- $C_t$: costs of actions (pushes, staff moves, extra buses, schedule changes, expected opt-outs).
- The organisers set these exchange rates, so every trade-off the policy makes can be explained in euros.

**The claim to aim for** is "beats the tuned playbook on held-out scenarios, with zero minutes above red", not "beats doing nothing". If PPO only matches B1, we say so, and the pitch becomes twin + shield + playbook, with RL as the next step.

## Evidence plan ("trending up", honestly)

| Chart | Data | Baseline | Label |
|---|---|---|---|
| Learning curve: evaluation return and queue minutes against training steps, mean ± 95% CI over 5 seeds | Twin | B0 and B1 as horizontal bands | Simulated |
| Table of held-out scenarios: grounded headliner and mass egress, every KPI with its CI | Twin | B0, B1 (B2 if done) | Simulated |
| Compliance sweep: benefit against the share of nudged fans who act (0 to 15%); the 0% point is the benefit of the operational levers alone | Twin | B1 | Simulated, calibrated on push benchmarks |
| Sensitivity tornado: demand, service rate, app share, walking speed | Twin | B1 | Simulated |
| Twin validation: simulated totals against published numbers | Twin vs press figures | – | Calibration |
| (Could) Forecaster on real pedestrian counts: City of Melbourne hourly sensors on event nights, against seasonal-naive | Real (a proxy domain; licence still to confirm) | Seasonal-naive | Real data |
| (Could) Privacy: KPIs with differentially private zone counts across a range of ε | Twin | Exact counts | Simulated |
| Operations: ms per decision, CPU load, training time | Measured at the event | – | Measured |

**A "real vs simulated" slide for the pitch.** Real: the schedule, capacities, prices, weather, artist pull and attendance totals. Simulated: individual movement, how fans respond to nudges, queue dynamics, and therefore every outcome. We fix the metrics and seeds before training.

## Responsible AI, privacy and security (M2)

| Risk | Design choice |
|---|---|
| Tracking individuals | Only counts per zone; any zone with fewer than k devices is suppressed; optional differential-privacy noise. Nothing biometric: we count people, not faces |
| Location consent | Opt-in in the app, coarse zones only, short retention. A pilot will probably need a DPIA (GDPR Art. 35) |
| Manipulative nudges | Only true statements (no fake scarcity); frequency caps built into the action mask; opt-out in one tap; no targeting by sensitive traits; messages tagged "AI-assisted" |
| The AI sending people into danger | The shield; a person approves schedule changes and mass pushes; automatic fallback to the static plan if the data drops out |
| A hijacked push channel (a false push to 40k phones is a crowd hazard in itself) | Signed actions, roles, rate limits, two people to sign off a site-wide push, an audit log. An official, verified channel also counters fake news such as the "cancelled because of drones" story the festival had to deny |
| EU AI Act | As we read it, crowd steering without biometric identification isn't in the Annex III high-risk list. We design nudges as transparent offers, well away from the Art. 5 ban on manipulative techniques. Confirm with counsel, and don't claim legal certainty on stage |

## Risks and mitigations

| Risk | Early warning | Mitigation |
|---|---|---|
| PPO doesn't beat the tuned playbook | H8 checkpoint | Reward shaping, the curriculum and longer runs. If it still doesn't, pitch twin + shield + playbook with MPC as the smart layer and RL as the roadmap |
| The twin looks fake | Calibration more than 10% off | Calibrate in plain view: show the validation table and the sensitivity ranges |
| Jurors read it as "not entertainment" | Rehearsal feedback | Lead with fans, artists (discovery) and sponsor money; present safety as the guarantee |
| Dashboard fatigue | Rehearsal | Map first, a replay of a real night, the phone mock, 60× speed |
| Training time or thermals | Timing run at H6 | The count-based twin, 4 environments, background runs with checkpoints |
| Organiser data never arrives | 10 Dec | Calibration is fully public; organiser data is a bonus |
| Overclaiming | Slide review | "SIMULATED" on every chart, relative claims with CIs, no "world first" |

## Scope for 24 h

| Must (by H12) | Should (by H16) | Could (stretch) | Won't (in 24 h) |
|---|---|---|---|
| A 6-zone twin that reproduces the calibration targets | The grounded-headliner and egress scenarios | 10 to 12 zones | Real sensor integration |
| B0 and a tuned B1 | Split screen, plus an action log with reasons and an approve button | Forecaster on Melbourne data; a Chronos baseline | Sending real pushes |
| MaskablePPO beating B0 on normal days and BP nights | 5 seeds, the held-out table and the compliance sweep | The DP privacy demo | Pedestrian physics at the level of individuals |
| A replay UI with heatmap, KPIs and "SIMULATED" labels | Multilingual nudge texts (precomputed); the phone mock | An MPC baseline; live what-if sliders (FastAPI) | Multi-agent RL |
| | | Camera crowd counting (check licences first: P2PNet is under a custom licence) | |

## Team split and timeline

| Window | M1 (RL) | M2 (AI MSc, security) | M3 (IT, vibecoding) | Checkpoint |
|---|---|---|---|---|
| H0 to H3 | 6-zone twin; one static-plan episode written out as replay JSON | Calibration config from this note; schedules, weather, artist pull | Replay JSON schema (with M1); SVG zone map; animate a dummy replay | **H3:** one static episode plays on the map |
| H3 to H8 | Tuned B1; MaskablePPO v1; reward tuning | Scenario generator (rain, heat, grounded headliner, egress); roll-out forecaster | KPI tiles, split screen, action log | **H8:** PPO beats B0 on normal days? Keep or cut |
| H8 to H12 | 5 seeds in the background; evaluation harness; held-out table | Shield rules, privacy layer, nudge texts, data card | Phone mock, proof tab, approve flow | **H12:** demo spine green |
| H12 to H16 | Compliance and sensitivity sweeps; final charts | Trust slide; C answers in the [[qa-bank]] | Polish; precompute every replay; offline mode | **H16:** feature freeze |
| H16 to H24 | Follow the [[24h-runbook]] | Follow the runbook | Backup video | |

## Prep tasks before H0 (allowed: no project code)

- [ ] Trace the NIBIRU site into a zone table (name, type, area in m², capacity, neighbours, walking distance) from the official map and OpenStreetMap distances, saved as `05-Tech/nibiru-zone-map.md`
- [ ] Transcribe the BP 2026 night schedules and one normal NIBIRU day (stage, artist, start, end) into a CSV in `hack-data`
- [ ] Add the calibration assumptions and their sources to [[data-sources]]: service times, gate throughput, bus capacity, density limits, push benchmarks
- [ ] Post the C-specific questions to the organisers (below) on Discord
- [ ] Install `gymnasium`, `stable-baselines3` and `sb3-contrib` in `hack26`, then run the library's own MaskablePPO example to time it
- [ ] Wireframe the map UI; draft the demo script and the pitch skeleton for C
- [ ] Check licences: Melbourne pedestrian data (the hourly set is listed as "licence not specified") and the P2PNet weights (custom)
- [ ] Find primary sources for (a) reports of full trains and long delays on the way home from BP 2026 and (b) the claim that "halving waits lifts spending by 42%" (an Oracle report quoted in WaitTime coverage). Don't use either claim before then

## Prior art and differentiation

A quick search on 2026-12-06 turned up twins that simulate and forecast, and products that monitor and send messages. **It found no public example of an RL policy acting on a festival twin.** So say "we found no public example", never "world first".

| Closest prior art | What it does | How we differ, in one line |
|---|---|---|
| Crowd Connected (UK): a location SDK inside festival apps, at 50+ festivals by 2017 | Heatmaps from app users' locations; operators can message an area | It shows and messages. We forecast, decide what to send, to whom and when, and coordinate staff, shuttles and the schedule |
| WaitTime (US): computer vision on stadium food-stand queues (Pacers from 2016, Etihad Stadium) | Live wait times on screens and in the app, so fans spread themselves out; revenue from ads on the screens | It reacts and informs; we act 30 min ahead with several levers. Its ad model supports our idea of nudges as sponsor inventory |
| Event twins: Esri with uCrowds, ST Engineering, a 3D twin with XGBoost risk forecasts (Scheveningen), an agent-based twin with an LLM interface (May 2026 preprint) | Planning, simulation, risk forecasting | None of them learns a control policy or acts live |
| Theme parks: Disney Genie (2021; general knowledge, not re-checked); patents on recommendation planners and incentives that balance queues | Itineraries and incentives that spread guests across a park | The closest concept, but built for rides. We handle surges driven by the schedule, delays and egress, behind a safety shield |
| Research: steering congestion games with recommendations; crowd-aware itinerary recommendation | Theory and algorithms | Not applied to a calibrated festival twin with operational levers |

## Re-score (draft for the team call)

| Criterion (weight) | Card | Expanded | Why it changed |
|---|---|---|---|
| Organiser fit (20%) | 4 | 4* | The owners' pain is real and documented, but the brief still leads with audience and engagement. Make it 4.5 if the jury buys discovery and app engagement |
| Demo wow (20%) | 4 | 4* | Replaying a night they lived through helps, but it is still a dashboard |
| 24 h feasibility (20%) | 3 | **4*** | The count-based twin; no media pipeline; neither organiser data nor a paid API on the critical path |
| AI depth and loop (15%) | 5 | 5 | RL with a tuned baseline and held-out scenarios |
| Novelty (15%) | 4 | 4 | Monitoring tools, twins and theme parks are prior art; we found no public RL controller |
| Team fit (10%) | 5 | 5 | RL core (M1), privacy and security (M2), map UI (M3) |
| **Weighted** | **4.05** | **4.25** | 0.8 + 0.8 + 0.8 + 0.75 + 0.6 + 0.5 |

\* Judgement calls: re-score them together. For comparison, A. ENCORE scored 4.65 (not re-scored here).

| | A. ENCORE | C. CROWD PILOT (expanded) |
|---|---|---|
| Brief and Jackpot | Direct, and covers the Jackpot | Indirect (fan experience, artist audiences, app engagement); misses the Jackpot |
| Jurors it speaks to most | Content and growth (Bible Chat, the artist, the producer, Selly) | Owners, ops and tech (Selly, Lucian, Ionică, Iordache, Oros), plus growth on the push loop |
| Hardest 24 h risk | Moment quality on real footage; rights | Realism of the twin; RL beating the tuned playbook |
| Real data | SnapUGC labels; organiser footage | Real schedule, capacities, weather and artist pull; behaviour is simulated |

**Bottom line for the call.** C is a credible pick if the team values feasibility and RL depth more than the Jackpot and fit with the brief; A remains the safer bet on the rubric. If C is chosen, the flow-plus-discovery framing and the grounded-headliner replay are what make it competitive. Decisions for the call: (1) Are we willing to give up the Jackpot? (2) Do we adopt the flow-plus-discovery framing? (3) Who pitches? (4) Which UI stack (D-003)?

## Jury Q&A (C-specific)

| Likely question | Likely asker ([[jury]]) | Answer |
|---|---|---|
| "Your simulation is made up." | Dan Oros, Marius Iordache | It is calibrated to your published numbers and driven by real schedules, weather and artist pull. Our claims are relative (policy against plan, in the same twin) and come with sensitivity ranges. A pilot in shadow mode would measure the real effect |
| "Will people follow a push?" | Bible Chat CEO and CCO | Generic pushes get about 2 to 3% taps, and contextual ones get far more opens. Our chart starts at 0%, where staff and shuttles act alone, and goes up from there. We report the break-even rate measured in the twin |
| "Isn't this Crowd Connected, WaitTime or Disney Genie?" | Dan Oros | Those show information or send messages. We forecast, decide, and coordinate staff, shuttles and set times behind a safety shield, and the policy learns |
| "Who is liable if it sends people into a crush?" | Ștefan Lucian | It can't do that. The shield blocks nudges into busy zones, a person approves schedule changes and mass pushes, and the system falls back to the static plan if the data drops out |
| "How does it plug into our app, Festipay and gates?" | Mihai Ionică | Pushes go through the app's existing provider, with an endpoint for the map overlay. Festipay counts per bar and gate scans act as sensors (aggregates only), over REST and webhooks |
| "What does RL add over a good ops manager with rules?" | Marius Iordache | We compare it with a tuned rule playbook, not with doing nothing. RL acts 30 min ahead and coordinates the levers. Where it only matches the playbook, we show that |
| "Does it help artists?" | The Motans, Alex Cotoi | It brings fuller crowds to side-stage sets. Set changes always need the artist's and the stage manager's approval, and the policy never cuts a set |
| "How does it make money?" | Claudiu Ilioiu, Ștefan Lucian | Sponsored nudges sold as inventory, with footfall measured through Festipay; bar sales from shorter queues; cheaper staffing and shuttles. The pilot would run in NIBIRU 2027's opening week (from 24 Jun) |

## Application text (C v2)

Challenge: *Live & Festivals* · 887 characters (the form requires at least 100). It uses only figures we have checked.

> CROWD PILOT is mission control for NIBIRU and Beach, Please!: an AI that forecasts where the crowd will be in the next 30 minutes and acts before queues form. A digital twin of the resort, calibrated on the festivals' own numbers (42,000 visitors a day on average, 120,000+ on a Beach, Please! night, a 30,000-capacity Arena), trains a reinforcement-learning policy that coordinates four levers: multilingual app nudges, bar and gate staffing, shuttle dispatch and set-time changes. Nudges send fans to quiet bars and side stages, so emerging artists gain audiences and sponsors gain footfall. On stage we replay the night a headliner's flight was grounded: static plan vs CROWD PILOT on waiting time, minutes above safe density, spend and side-stage audience, all labelled as simulated. A safety shield and human approval keep stewards in charge; data is aggregated and never biometric.

## Pilot at NIBIRU 2027 (24 Jun to 5 Sep, 74 days)

| Phase | When | What | Measured |
|---|---|---|---|
| 0. Fit | Spring 2027 | Fit the twin to 2026 Festipay aggregates, gate scans and app analytics; validate on held-out 2026 nights | Error on zone counts |
| 1. Shadow | Opening week | The policy recommends; people decide | How often people agree with it; estimated counterfactual effect |
| 2. Experiment | July | Nudges randomised by user cohort and by time slot | Real compliance, effect on queues, opt-outs |
| 3. Assist | BP 2027 and the August peaks | Staffing, shuttle and nudge actions, each approved by a person | Queue minutes, minutes above limits, spend and side-stage attendance, compared with 2026 |

## Questions for the organisers (C-specific)

1. Can we get a site map with zone areas (or a CAD export), plus the number of gates, lanes, bars, tills and toilets per zone?
2. Can we get hourly aggregates for a few 2026 nights: Festipay transactions per bar and gate scans?
3. App: what share of visitors use it, what is the push opt-in rate, and what is the typical tap rate?
4. Shuttles: what are the fleet, routes, frequency and capacity?
5. What density thresholds does the event safety plan set for stage fronts and walkways?
6. May we show a simulated replay inspired by the second night of BP 2026?

## Fact check (2026-12-06)

These points correct or qualify numbers in [[idea-C-crowd-pilot]], [[idea-board]], [[data-sources]], [[organizer-ecosystem]] and [[2026-12-05-deep-research]]:

| Claim in the vault | What the sources say | Action |
|---|---|---|
| "120k on 15 Aug" at NIBIRU | Not in any of the 4 season-end articles checked. The verified peaks are 82,000 (a Galaxia day, advertorial) and about 90,000 (Sat 1 Aug). A search result puts 120,000+ tourists **on the whole coast** on the last weekend of August, which may be where the figure came from | Treat as unverified; use 90k until a source turns up |
| "Peaks about 50k" | 50,000 is the season **average including the BP days** | Correct it |
| Headliner delay | Weather was cited for grounding the flight from Paris; the set moved to about 04:00; 120,000+ were on site. Sources conflict on whether it was the same night or the next | Keep, with this nuance |
| "120 buses non-stop" | Comes from a 2024 advertorial (BP 2024) | Label it 2024 |
| "Crowds waiting for trains in heat" | BP 2024 (red heat warning); CFR promised to modernise the halt for later seasons | Label it 2024 |
| NIBIRU 2026 hours | 18:00 to 03:00 (Playtech). The season ran 16 Jul to 31 Aug and was extended to 6 Sep | Add |

Links: [[idea-C-crowd-pilot]] · [[idea-board]] · [[decision-log#D-002]] · [[data-sources]] · [[repo-catalog]] · [[jury]] · [[qa-bank]] · [[24h-runbook]]

## Sources

- BP 2026 headliner night: https://www.euronews.ro/articole/selly-explica-de-ce-playboi-carti-nu-a-ajuns-la-festivalul-beach-please-2026-vrea · https://www.euronews.ro/articole/playboi-carti-a-urcat-in-sfarsit-pe-scena-beach-please-zeci-de-mii-de-fani-au-ast · https://www.euronews.ro/articole/peste-120000-de-oameni-la-beach-please-in-a-doua-seara-de-festival-playboi-carti · https://g4media.ro/beach-please-festival-ziua-2-134-000-de-participanti-iar-playboi-carti-ofera-show-ul-asteptat-de-o-tara-intreaga.html (advertorial)
- BP 2026 spend and participation: https://stirileprotv.ro/divers/festivalul-beach-please-a-adus-bani-record-pe-litoral-turistii-au-cheltuit-peste-11-milioane-de-euro.html
- NIBIRU 2026 attendance, flows and 2027 season: https://zilesinopti.ro/2026/09/01/primul-sezon-nibiru-vizitatori/ · https://www.puterea.ro/?p=578946 · https://www.g4media.ro/o-noua-zi-sold-out-la-nibiru-82-000-de-vizitatori-in-statiunea-de-pe-litoral-si-un-show-de-neuitat-a-lui-hugel-in-a-doua-zi-a-festivalului-galaxia.html (advertorial) · https://zilesinopti.ro/?p=872910 · https://zilesinopti.ro/2026/08/31/final-de-august-la-nibiru-2026/ · https://zilesinopti.ro/2026/08/10/nibiru-depaseste-pragul-1000000-vizite/
- NIBIRU prices and hours: https://playtech.ro/2026/cat-costa-o-bere-si-un-burger-la-nibiru-2026-bugetul-real-pentru-o-zi-la-mare/
- BP 2024 mobility: https://spotmedia.ro/stiri/social/aglomeratie-si-caldura-insuportabila-la-gara-costinesti-dupa-festivalul-beach-please-video · https://www.stiripesurse.ro/video-statiunea-tineretului-intre-beach-please-si-cfr-te-implor-sute-de-tineri-asteapta-trenul-in-soare-pe-peronul-incins_3378843.html · https://www.g4media.ro/infrastructura-de-proportii-la-beach-please-120-de-autobuze-care-circula-non-stop-trenuri-suplimentate-drum-special-asfaltat-in-mai-putin-de-o-saptamana.html (advertorial)
- Crowd density: https://en.wikipedia.org/wiki/Crowd_collapses_and_crushes · https://stockton.gov.uk/2i-crowd-dynamics · https://interactive.guim.co.uk/uploader/embed/2015/10/hajj_risk-zip/giv-31114SO37WRcmf93V/ · Weidmann (1993) for walking speed against density (literature)
- Push benchmarks (vendor studies): https://www.pushwoosh.com/blog/push-notification-benchmarks/ · https://batch.com/blog/case-studies/benchmark-notifications-push-crm-mobile · https://airship.com/resources/benchmark-report/mobile-app-push-notification-benchmarks-for-2025
- Prior art, monitoring: https://www.crowdconnected.com/blog/festival-insights-2017 · https://appmiral.com/supercharge-your-app-with-location-intelligence · https://www.engadget.com/2016/10/10/indiana-pacers-use-ai-to-shorten-wait-times/ · https://thespoon.tech/waittime-is-like-the-waze-for-long-food-lines-at-stadiums/ · https://www.dbusiness.com/daily-news/detroit-based-waittime-expands-software-service-to-sports-arenas-worldwide/
- Prior art, twins: https://arxiv.org/abs/2308.00076 · https://cris.unibo.it/retrieve/58e4185b-9fe8-48a2-b04a-580299a2407d/2026-fgcs-crowd-digital-twins.pdf · https://www.preprints.org/manuscript/202605.1355 · https://www.esri.com/arcgis-blog/products/arcgis/public-safety/from-2d-plans-to-3d-intelligence-how-a-digital-twin-can-transform-safety-at-a-special-event · https://www.stengg.com/en/innovation/digital-twins-shaping-the-future-of-crowd-and-safety-management · https://www.ticketfairy.com/blog/digital-twins-for-event-planning-in-2026-predictive-simulations-to-eliminate-surprises-2.md
- Prior art, recommendations and theme parks: https://arxiv.org/abs/2502.18988 · https://arxiv.org/abs/1909.07775 · https://patentsgazette.uspto.gov/week40/OG/html/1539-1/US12437546-20251007.html · https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8775244
- Real pedestrian counts (licence to confirm): https://data.gov.au/data/dataset/e186c808-8179-4a40-9cfc-09114b3bf90a
