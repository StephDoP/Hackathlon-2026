// Builds presentation/CROWD_PILOT_pitch.pptx (12 slides + Q&A appendix) with speaker notes.
// Run from the repo root: NODE_PATH=<folder with pptxgenjs> node presentation/build_deck.js
// Every number comes from the files listed in presentation/numbers_check.md. All results are SIMULATED.
const path = require('path')
const pptxgen = require('pptxgenjs')

const IMG = path.join(__dirname, 'img')
const OUT = path.join(__dirname, 'CROWD_PILOT_pitch.pptx')

// palette: the dashboard's navy with violet and teal accents, amber for hotspots, red for the SIMULATED badge
const BG = '11151F', PANEL = '182030', LINE = '2C3549', INK = 'F1EEE6', BODY = 'B9C3D5', MUTED = '8C97AD'
const VIOLET = '9C88FF', TEAL = '2EC4B6', AMBER = 'F2A93B', RED = 'E5484D', DARK = '141827'
const COST = { free: ['free', '5FD38D'], revenue: ['earns money', 'F2C14E'], sponsor: ['sponsor-paid', '7FB2FF'], partner: ['partner-paid', '7FB2FF'], future: ['future revenue', 'C49CFF'] }
const W = 13.333

const pres = new pptxgen()
pres.layout = 'LAYOUT_WIDE'
pres.title = 'CROWD PILOT: final pitch'
pres.author = 'CROWD PILOT team'
pres.theme = { headFontFace: 'Arial', bodyFontFace: 'Arial' }

const footer = (color) => ({ text: { text: 'CROWD PILOT · Hackstage 2026', options: { x: 0.6, y: 7.02, w: 6, h: 0.3, fontSize: 10, color, fontFace: 'Arial', margin: 0 } } })
pres.defineSlideMaster({
  title: 'CP_TITLE', background: { color: BG },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 1.6, w: 7.7, h: 2.6, fontFace: 'Arial', fontSize: 38, bold: true, color: INK, valign: 'top', margin: 0 }, text: '' } },
    { placeholder: { options: { name: 'body', type: 'body', x: 0.8, y: 4.5, w: 7.7, h: 1.6, fontFace: 'Arial', fontSize: 18, color: BODY, valign: 'top', margin: 0 }, text: '' } },
    footer(MUTED),
  ],
})
pres.defineSlideMaster({
  title: 'CP_CONTENT', background: { color: BG },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.35, w: 10.5, h: 1.15, fontFace: 'Arial', fontSize: 28, bold: true, color: INK, valign: 'top', margin: 0 }, text: '' } },
    footer(MUTED),
  ],
  slideNumber: { x: 12.25, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: MUTED, fontFace: 'Arial', align: 'right' },
})
pres.defineSlideMaster({
  title: 'CP_ACCENT', background: { color: VIOLET },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 0.7, w: 11.7, h: 1.8, fontFace: 'Arial', fontSize: 32, bold: true, color: DARK, valign: 'top', margin: 0 }, text: '' } },
    footer(DARK),
  ],
  slideNumber: { x: 12.25, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: DARK, fontFace: 'Arial', align: 'right' },
})
pres.defineSlideMaster({
  title: 'CP_QA', background: { color: PANEL },
  objects: [
    { text: { text: 'APPENDIX · Q&A', options: { x: 0.6, y: 0.35, w: 4, h: 0.3, fontSize: 12, bold: true, color: TEAL, charSpacing: 2, fontFace: 'Arial', margin: 0 } } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.75, w: 12.1, h: 0.9, fontFace: 'Arial', fontSize: 28, bold: true, color: INK, valign: 'top', margin: 0 }, text: '' } },
    footer(MUTED),
  ],
  slideNumber: { x: 12.25, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: MUTED, fontFace: 'Arial', align: 'right' },
})

// --- helpers ----------------------------------------------------------------------------------------
const badge = (s) => s.addText('SIMULATED', { shape: pres.shapes.ROUNDED_RECTANGLE, x: 11.35, y: 0.4, w: 1.4, h: 0.36, rectRadius: 0.08, fill: { color: RED }, color: 'FFFFFF', bold: true, fontSize: 12, align: 'center', valign: 'middle', margin: 0, objectName: 'simulated-badge' })
const card = (s, x, y, w, h, fill = PANEL, name = 'card') => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: LINE, width: 1 }, objectName: name })
const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, fontFace: 'Arial', color: BODY, fontSize: 16, valign: 'top', ...o })
const pill = (s, type, x, y) => { const [label, color] = COST[type]; s.addText(label, { shape: pres.shapes.ROUNDED_RECTANGLE, x, y, w: 1.45, h: 0.32, rectRadius: 0.16, fill: { color }, color: DARK, bold: true, fontSize: 12, align: 'center', valign: 'middle', margin: 0, objectName: `pill-${type}` }) }
const dot = (s, label, x, y, color = VIOLET, d = 0.5) => s.addText(label, { shape: pres.shapes.OVAL, x, y, w: d, h: d, fill: { color }, color: DARK, bold: true, fontSize: 16, align: 'center', valign: 'middle', margin: 0 })
const notes = (s, who, time, words) => s.addNotes(`[${who} · ${time}]\n${words}`)

// --- 1 Hook -------------------------------------------------------------------------------------------
pres.addSection({ title: 'Hook and problem' })
let s = pres.addSlide({ masterName: 'CP_TITLE', sectionTitle: 'Hook and problem' })
text(s, 'CROWD PILOT · HACKSTAGE 2026 · NIBIRU', { x: 0.8, y: 0.8, w: 7.7, h: 0.4, fontSize: 14, bold: true, color: VIOLET, charSpacing: 2 })
s.addText('When the Arena headliner ends, the Berăria walkway turns red about 25 minutes later', { placeholder: 'title' })
s.addText('In 52 of 100 simulated nights.\nTeam [Team name]: [Name] · [Name] · [Name]', { placeholder: 'body' })
s.addShape(pres.shapes.OVAL, { x: 8.95, y: 1.35, w: 3.7, h: 3.7, fill: { color: PANEL }, line: { color: VIOLET, width: 2.5, dashType: 'dash' }, objectName: 'ring' })
text(s, '52/100', { x: 8.95, y: 2.45, w: 3.7, h: 1.0, fontFace: 'Arial', fontSize: 60, bold: true, color: AMBER, align: 'center' })
text(s, 'simulated nights with a red\nBerăria walkway at ~01:13', { x: 9.25, y: 3.5, w: 3.1, h: 0.8, fontSize: 15, color: BODY, align: 'center' })
badge(s)
notes(s, 'M2', '0:30 · total 0:30', 'Good morning. We are CROWD PILOT. At NIBIRU, when the Arena headliner ends, thousands of people start walking at the same moment. In our digital twin of the festival, about 25 minutes later the walkway behind Berăria turns red. Not once: in 52 of 100 simulated nights. We built a system that sees this coming, and does something about it.')

// --- 2 Problem ----------------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Hook and problem' })
s.addText('Crowd crushes build in minutes, and today’s response comes after the fact', { placeholder: 'title' })
badge(s)
const prob = [
  ['Minutes, not hours', '306 of the 325 simulated hotspots started from a calm level only 20 minutes earlier.'],
  ['Seen too late', 'Staff spot a jam on camera once it is there. Closing gates and sending security are reactive and costly.'],
  ['It has happened', 'Love Parade 2010: 21 people died in a crush on an access ramp. Astroworld 2021: 10 died during the headliner’s set.'],
]
prob.forEach(([h, b], i) => {
  const y = 1.85 + i * 1.5
  dot(s, String(i + 1), 0.6, y + 0.05)
  text(s, h, { x: 1.35, y, w: 6.9, h: 0.4, fontFace: 'Arial', fontSize: 20, bold: true, color: INK })
  text(s, b, { x: 1.35, y: y + 0.45, w: 6.9, h: 0.85, fontSize: 16 })
})
card(s, 8.85, 1.85, 3.9, 3.95, PANEL, 'stat-card')
text(s, '306 / 325', { x: 8.85, y: 2.55, w: 3.9, h: 1.0, fontFace: 'Arial', fontSize: 48, bold: true, color: AMBER, align: 'center' })
text(s, 'hotspots that started from a calm level 20 minutes before', { x: 9.15, y: 3.65, w: 3.3, h: 1.0, fontSize: 15, align: 'center' })
text(s, 'SIMULATED · 100 nights of the twin', { x: 9.15, y: 4.95, w: 3.3, h: 0.4, fontSize: 11, color: MUTED, align: 'center' })
text(s, 'Sources: en.wikipedia.org/wiki/Love_Parade_disaster · en.wikipedia.org/wiki/Astroworld_Festival_crowd_crush', { x: 0.6, y: 6.55, w: 12, h: 0.3, fontSize: 10, color: MUTED })
notes(s, 'M2', '0:45 · total 1:15', 'Why does it matter? Crowd density turns dangerous in minutes. In our 100 simulated nights, 306 of the 325 hotspots started from a calm level only 20 minutes earlier. Today, staff see a jam on a camera once it is already there, and the fixes, closing gates and sending security, are reactive and costly. And it is not theoretical: at Love Parade in 2010, 21 people died in a crush on an access ramp. At Astroworld in 2021, 10 people died during the headliner’s set.')

// --- 3 Solution ---------------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_ACCENT', sectionTitle: 'Hook and problem' })
s.addText('CROWD PILOT forecasts crowd hotspots 10–30 minutes ahead and recommends actions that cost the festival nothing', { placeholder: 'title' })
;[['FORECAST', 'Five LightGBM models read every zone, every minute, and warn 10, 20 and 30 minutes before a hotspot forms.'],
  ['NUDGE', 'For each recurring hotspot, a staff measure plus rewards and hints for attendees that are free, sponsor-paid or pay for themselves.']]
  .forEach(([h, b], i) => {
    const x = 0.8 + i * 6.0
    card(s, x, 3.0, 5.6, 3.2, DARK, `pillar-${h.toLowerCase()}`)
    text(s, h, { x: x + 0.45, y: 3.4, w: 4.7, h: 0.5, fontFace: 'Arial', fontSize: 24, bold: true, color: i ? TEAL : AMBER, charSpacing: 2 })
    text(s, b, { x: x + 0.45, y: 4.1, w: 4.7, h: 1.8, fontSize: 18, color: INK })
  })
notes(s, 'M2', '0:35 · total 1:50', 'CROWD PILOT is an AI digital twin of NIBIRU, and it does two things. Forecast: it predicts crowd hotspots 10 to 30 minutes ahead. Nudge: it recommends what to do about them, a measure for the staff plus rewards and hints for the attendees, and none of them cost the festival money.')

// --- 4 How it works -----------------------------------------------------------------------------------
pres.addSection({ title: 'How it works' })
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'How it works' })
s.addText('One pipeline turns a digital twin into early warnings and ready-made plans', { placeholder: 'title' })
const steps = [
  ['Digital twin', 'PedNStream walkers on our NIBIRU map + behaviour layer'],
  ['100 nights', '34–50k people; every zone, every minute'],
  ['Hotspot level', 'D-019: worst of walkway, zone, queue wait; stages excluded'],
  ['Forecast', 'LightGBM at +10, +20 and +30 min'],
  ['5 models vote', 'an alert fires when 3 of 5 agree'],
  ['Plans A/B', 'staff measure + no-cost nudges'],
  ['Dashboard', 'map, alerts and plans; runs offline'],
]
const bw = 1.52, gap = 0.245
steps.forEach(([h, b], i) => {
  const x = 0.6 + i * (bw + gap)
  card(s, x, 2.15, bw, 2.45, PANEL, `step-${i + 1}`)
  text(s, h, { x: x + 0.14, y: 2.32, w: bw - 0.28, h: 0.62, fontFace: 'Arial', fontSize: 14, bold: true, color: i < 3 ? TEAL : i < 5 ? AMBER : VIOLET })
  text(s, b, { x: x + 0.14, y: 3.0, w: bw - 0.28, h: 1.5, fontSize: 12 })
  if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + bw + 0.03, y: 3.37, w: gap - 0.06, h: 0, line: { color: VIOLET, width: 2, endArrowType: 'triangle' } })
})
;[['SIMULATE', 0, 3, TEAL], ['LEARN AND WARN', 3, 5, AMBER], ['ACT', 5, 7, VIOLET]].forEach(([label, a, b, color]) => {
  const x = 0.6 + a * (bw + gap), w = (b - a) * bw + (b - a - 1) * gap
  text(s, label, { x, y: 4.85, w, h: 0.35, fontSize: 13, bold: true, color, align: 'center', charSpacing: 2 })
})
text(s, 'Everything the twin produces is SIMULATED: a model of NIBIRU, not data from a real night.', { x: 0.6, y: 5.6, w: 12, h: 0.4, fontSize: 14, color: MUTED })
notes(s, 'M2', '0:50 · total 2:40', 'Here is how it works. We built a digital twin of the site: a pedestrian-flow model, PedNStream, on our own map of NIBIRU, with a behaviour layer for sets, bars, food and queues. We ran 100 nights and recorded every zone, every minute. A hotspot has one definition, our decision D-019: the busiest walkway, the zone’s density or the queue wait, whichever is worst. Stages do not count, people stand close there by design. On top of that, LightGBM forecasts 10, 20 and 30 minutes ahead. Five models vote, and when three agree an alert fires. Each alert brings a plan A and a plan B, and everything shows on one dashboard.')

// --- 5 Validating the idea ----------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'How it works' })
s.addText('Hotspots are not random: 325 in 100 nights, and 16 patterns keep coming back', { placeholder: 'title' })
badge(s)
;[['100', 'nights at a realistic 34–50k people (D-018)'], ['1,744,200', 'rows passed the data check (102 nights)'],
  ['325', 'hotspots under one rule (D-019)'], ['16', 'patterns that recur in 5+ of 100 nights']].forEach(([n, l], i) => {
  const x = 0.6 + (i % 2) * 3.05, y = 1.85 + Math.floor(i / 2) * 2.2
  card(s, x, y, 2.85, 1.95, PANEL, `tile-${i + 1}`)
  text(s, n, { x: x + 0.25, y: y + 0.25, w: 2.4, h: 0.75, fontFace: 'Arial', fontSize: n.length > 4 ? 30 : 40, bold: true, color: AMBER })
  text(s, l, { x: x + 0.25, y: y + 1.05, w: 2.4, h: 0.8, fontSize: 14 })
})
s.addChart(pres.charts.BAR, [{ name: 'Nights with the hotspot', labels: ['Berăria approach · 01:13 · red', 'Planet walk · 01:05', 'West promenade · 01:08 · red', 'Berăria approach · 22:50', 'Arena approach · 00:49', 'Gate 1 · railway · 21:57 · red'], values: [52, 34, 30, 30, 21, 16] }], {
  x: 6.85, y: 1.7, w: 5.9, h: 4.4, barDir: 'bar', chartColors: [AMBER], catAxisOrientation: 'maxMin',
  showTitle: true, title: 'Nights with the hotspot, of 100 (top 6 patterns)', titleColor: INK, titleFontSize: 14, titleFontFace: 'Arial',
  showValue: true, dataLabelPosition: 'outEnd', dataLabelColor: INK, dataLabelFontSize: 12, dataLabelFontFace: 'Arial',
  catAxisLabelColor: BODY, catAxisLabelFontSize: 12, catAxisLabelFontFace: 'Arial', valAxisHidden: true, valAxisMaxVal: 62,
  valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, showLegend: false, barGapWidthPct: 45,
})
text(s, 'SIMULATED · hotspot patterns over the 100 ordinary nights', { x: 6.85, y: 6.15, w: 5.9, h: 0.3, fontSize: 11, color: MUTED })
notes(s, 'M2', '0:45 · total 3:25', 'First question: is there anything to predict at all? We simulated 100 nights at a realistic 34 to 50 thousand people. One million, seven hundred forty-four thousand rows passed our data checks. With one clear hotspot definition we found 325 hotspots, and 16 patterns that come back in five or more nights. The walkway behind Berăria alone went red in 52 of them. Hotspots are not random. They repeat, so we can plan for them before the gates open.')

// --- 6 The algorithm ----------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'How it works' })
s.addText('LightGBM forecasts every zone 10, 20 and 30 minutes ahead, and five models must agree', { placeholder: 'title' })
;['Reads 36 signals per zone and minute: the crowd now, the last 15 minutes, the neighbouring zones and the line-up.',
  'Predicts the hotspot level at +10, +20 and +30 minutes.',
  'Five models, trained on five different splits of the nights, vote. An alert fires at 3 of 5; the share voting is P(amber).']
  .forEach((b, i) => {
    const y = 1.85 + i * 1.3
    dot(s, String(i + 1), 0.6, y, TEAL)
    text(s, b, { x: 1.35, y: y + 0.02, w: 6.4, h: 1.1, fontSize: 17, color: INK })
  })
card(s, 8.3, 1.85, 4.45, 3.6, PANEL, 'why-card')
text(s, 'Why LightGBM', { x: 8.6, y: 2.1, w: 3.9, h: 0.45, fontFace: 'Arial', fontSize: 20, bold: true, color: AMBER })
text(s, [
  { text: 'Fast: 5 models trained in 5.8 min on a laptop', options: { bullet: true, breakLine: true } },
  { text: 'Made for table data: 1.34M zone-minutes', options: { bullet: true, breakLine: true } },
  { text: 'Explainable: we can show what drives a forecast', options: { bullet: true } },
], { x: 8.6, y: 2.7, w: 3.95, h: 2.5, fontSize: 16, color: INK, paraSpaceAfter: 10 })
text(s, 'For the tech judges: split by night 70/15/15 · thresholds set on validation nights at 2 false alerts a night · a preflight blocks look-ahead and hidden settings · night 101 is in no model’s data.', { x: 0.6, y: 5.85, w: 12.1, h: 0.6, fontSize: 13, color: MUTED })
notes(s, 'M1', '0:45 · total 4:10', 'So we built a forecaster. LightGBM, gradient-boosted trees: fast, good on table-like data, and explainable. For every zone and minute it reads 36 signals: the crowd now, the last 15 minutes, the neighbouring zones and the line-up. It predicts the hotspot level 10, 20 and 30 minutes ahead. We trained five models on five different splits of the nights. An alert fires only when three of the five agree, and the share that agrees is our probability. For the tech judges: we split by night, set thresholds on validation nights, and a preflight blocks any look-ahead.')

// --- 7 Results ----------------------------------------------------------------------------------------
pres.addSection({ title: 'Proof and demo' })
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Proof and demo' })
s.addText('On nights it never saw, the forecaster gives four times the warning of a threshold alarm', { placeholder: 'title' })
badge(s)
const chartOpts = (title, max, x) => ({
  x, y: 1.75, w: 5.2, h: 4.0, barDir: 'col', barGrouping: 'clustered', chartColors: [VIOLET, MUTED],
  showTitle: true, title, titleColor: INK, titleFontSize: 16, titleFontFace: 'Arial',
  showValue: true, dataLabelPosition: 'outEnd', dataLabelColor: INK, dataLabelFontSize: 16, dataLabelFontFace: 'Arial',
  catAxisHidden: true, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: max, valGridLine: { style: 'none' }, catGridLine: { style: 'none' },
  showLegend: true, legendPos: 'b', legendColor: BODY, legendFontSize: 13, legendFontFace: 'Arial', barGapWidthPct: 60,
})
s.addChart(pres.charts.BAR, [{ name: 'LightGBM (ours)', labels: ['warning'], values: [7.4] }, { name: 'Threshold alarm (baseline)', labels: ['warning'], values: [1.8] }], chartOpts('Warning minutes per hotspot', 9, 0.6))
s.addChart(pres.charts.BAR, [{ name: 'LightGBM (ours)', labels: ['10+'], values: [30] }, { name: 'Threshold alarm (baseline)', labels: ['10+'], values: [4] }], chartOpts('Hotspots warned 10+ minutes ahead (%)', 36, 6.05))
card(s, 11.45, 1.9, 1.3, 3.7, PANEL, 'go-card')
text(s, 'GO', { x: 11.45, y: 2.2, w: 1.3, h: 0.6, fontFace: 'Arial', fontSize: 30, bold: true, color: TEAL, align: 'center' })
text(s, 'in 5 of 5 data splits', { x: 11.55, y: 2.85, w: 1.1, h: 0.9, fontSize: 13, align: 'center' })
text(s, 'red hotspots caught: 78% vs 59%', { x: 11.55, y: 3.95, w: 1.1, h: 1.4, fontSize: 13, align: 'center' })
text(s, 'SIMULATED · test nights of 5 splits · baseline: an alarm on the current hotspot level, tuned to the same 2 false alerts a night', { x: 0.6, y: 6.0, w: 12.1, h: 0.4, fontSize: 12, color: MUTED })
notes(s, 'M1', '0:45 · total 4:55', 'Does it work? On test nights the models never saw, we compare it with a threshold alarm on the current level, tuned to the same two false alerts a night. LightGBM gives 7.4 minutes of warning per hotspot, against 1.8. It warns 10 or more minutes ahead on 30 percent of hotspots, against 4 percent. And it held in five out of five data splits. All of this is simulated, and always shown next to the baseline.')

// --- 8 Live demo --------------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Proof and demo' })
s.addText('Live demo: on unseen night 101 the alert comes 30 minutes before the jam', { placeholder: 'title' })
badge(s)
;[['t0040.png', '?t=00:40 · calm before the Arena set ends'], ['t0048.png', '?t=00:48 · alert on Arena approach, 4 of 5 models; plan A on screen'], ['t0118.png', '?t=01:18 · the hotspot arrives: warned 30 min ahead']]
  .forEach(([f, cap], i) => {
    const x = 0.6 + i * 4.1
    s.addImage({ path: path.join(IMG, f), x, y: 1.75, w: 3.9, h: 2.44, altText: `CROWD PILOT dashboard on night 101 at ${cap.slice(3, 8)}` })
    text(s, cap, { x, y: 4.3, w: 3.9, h: 0.7, fontSize: 14, color: INK })
  })
card(s, 0.6, 5.25, 12.1, 0.95, PANEL, 'misses-card')
text(s, 'Honest misses: Bar promenade at 01:17 and Berăria approach at 01:38 came without a warning. We show them, and that is the next model iteration.', { x: 0.9, y: 5.42, w: 11.5, h: 0.65, fontSize: 16, color: BODY })
notes(s, 'M3', '2:20 · total 7:15', [
  'DEMO STEPS (dashboard: cd app && npm run build && npm run preview, Wi-Fi off; open http://127.0.0.1:4173/?t=00:40). Screenshots: presentation/img/t0040.png, t0048.png, t0118.png, t0048_plan.png.',
  '[open ?t=00:40] Let me show you. This is night 101. No model ever saw it: not in training, not in validation, not in testing. It is 00:40. The dots are people in the twin, the colours are the hotspot level. Calm.',
  '[press 2 for 5x speed, Space to play] At 00:48, an alert on Arena approach. Four of five models agree; amber expected at 01:18. And in the same minute the recommendations panel shows the plan for that zone. Plan A: stewards keep the walkway moving, a free ten-minute outro DJ at the Arena so the crowd leaves in a trickle, and a sponsor-paid charging lounge at Museum of the Planets to split the flow. Plan B is right below it.',
  '[go to ?t=01:18] 01:18: the hotspot arrives, exactly where we said. Warned 30 minutes ahead.',
  '[go to ?t=01:40] And we show our misses: Bar promenade at 01:17 and Berăria approach at 01:38 came without a warning, the grey rings. That is the next model iteration.',
  'FALLBACK: if the demo stalls, say “let me show you the recording” and play the backup video; this slide has the three moments as screenshots.',
].join('\n'))

// --- 9 Recommendations --------------------------------------------------------------------------------
pres.addSection({ title: 'Recommendations and roll-out' })
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Recommendations and roll-out' })
s.addText('Every nudge is free, sponsor-paid or pays for itself', { placeholder: 'title' })
badge(s)
text(s, 'Berăria approach · red at 01:13 in 52 of 100 nights · two plans ready before the event', { x: 0.6, y: 1.25, w: 10.5, h: 0.4, fontSize: 16, color: AMBER, bold: true })
const plans = [
  ['Plan A · S03 Stewards keep the walkway moving', [['free', 'Crowd photo from the Arena stage after the last song · 00:48'], ['revenue', 'Numbered NIBIRU jersey drop, sold only at Museum of the Planets · 00:50']]],
  ['Plan B · S01 Open a second spot', [['free', '10-minute outro DJ at the Arena after the set · 00:48'], ['free', 'Front-pit pass for the next big act, first 300 · 00:50']]],
]
plans.forEach(([h, rows], i) => {
  const y = 1.85 + i * 2.05
  card(s, 0.6, y, 6.1, 1.85, PANEL, `plan-${i ? 'b' : 'a'}`)
  text(s, h, { x: 0.85, y: y + 0.18, w: 5.6, h: 0.4, fontFace: 'Arial', fontSize: 15, bold: true, color: INK })
  rows.forEach(([type, r], k) => {
    pill(s, type, 0.85, y + 0.72 + k * 0.5)
    text(s, r, { x: 2.45, y: y + 0.72 + k * 0.5, w: 4.1, h: 0.45, fontSize: 13, color: BODY, valign: 'middle' })
  })
})
s.addImage({ path: path.join(IMG, 't0048_panel.png'), x: 6.95, y: 1.85, w: 5.8, h: 2.45, altText: 'Recommendations panel at 00:48: plan A for Arena approach with cost badges, attendee messages, hint and timeline' })
text(s, 'The dashboard at 00:48: plan A for Arena approach with its cost badges, messages and timeline', { x: 6.95, y: 4.35, w: 5.8, h: 0.5, fontSize: 12, color: MUTED })
text(s, 'Staff measures S01–S05 from the team’s knowledge base: pull · info · route · gate · gate-hold', { x: 6.95, y: 4.95, w: 5.8, h: 0.6, fontSize: 14, color: INK })
text(s, 'Honest: these plans are rule-based from 100 simulated nights, not yet tested in the twin.', { x: 0.6, y: 6.15, w: 12.1, h: 0.4, fontSize: 14, color: MUTED, italic: true })
notes(s, 'M2', '0:55 · total 8:10', 'Now the heart of it: what to do. For every recurring hotspot we prepare two plans before the event. A staff measure from our knowledge base, S01 to S05: open a second spot, point people to a short queue, stewards on the walkway, open gate lanes, or hold entry. Plus nudges for the attendees. A crowd photo from the stage keeps people in place for five minutes, and it is free. A numbered jersey drop at a quiet spot is sold, so it earns money. An outro DJ, a front-pit pass for the next act. Every nudge is free, sponsor-paid or pays for itself. To be honest: these plans come from 100 simulated nights, and we have not yet tested them in the twin.')

// --- 10 Roll-out --------------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Recommendations and roll-out' })
s.addText('CROWD PILOT can run at NIBIRU next season on data the festival already has', { placeholder: 'title' })
text(s, 'Real signals replace simulated ones', { x: 0.6, y: 1.7, w: 5.6, h: 0.4, fontFace: 'Arial', fontSize: 18, bold: true, color: TEAL })
;['Ticket and gate scans', 'Wi-Fi and Bluetooth device counts', 'People-counting on existing CCTV: aggregate counts, no faces', 'Bar and WC queue data', 'App check-ins'].forEach((t, i) => {
  dot(s, '', 0.65, 2.32 + i * 0.62, TEAL, 0.22)
  text(s, t, { x: 1.05, y: 2.22 + i * 0.62, w: 5.2, h: 0.45, fontSize: 16, color: INK })
})
text(s, 'Calibrate the twin on past NIBIRU editions.', { x: 0.6, y: 5.45, w: 5.6, h: 0.4, fontSize: 15, color: BODY, italic: true })
;[['1', 'Shadow mode', 'One night: alerts only, staff do nothing; we measure the lead time.'], ['2', 'Pilot', 'Two or three hot zones, with staff measures and nudges.'], ['3', 'Live', 'Ops dashboard, LED screens and the NIBIRU app.']]
  .forEach(([n, h, b], i) => {
    const y = 1.7 + i * 1.3
    card(s, 6.9, y, 5.85, 1.12, PANEL, `stage-${n}`)
    dot(s, n, 7.12, y + 0.31, AMBER)
    text(s, h, { x: 7.85, y: y + 0.14, w: 4.7, h: 0.4, fontFace: 'Arial', fontSize: 17, bold: true, color: INK })
    text(s, b, { x: 7.85, y: y + 0.55, w: 4.7, h: 0.5, fontSize: 14 })
  })
text(s, 'Runs on a laptop: no new hardware to start.', { x: 6.9, y: 5.65, w: 5.85, h: 0.4, fontSize: 16, bold: true, color: AMBER })
notes(s, 'M2', '0:50 · total 9:00', 'Can it run for real? Yes, with data NIBIRU already has or can get cheaply: ticket and gate scans, Wi-Fi and Bluetooth device counts, people-counting on existing cameras with aggregate numbers only and no faces, bar and toilet queues, and app check-ins. We calibrate the twin on past editions. Then three steps. Shadow mode for one night: alerts only, the staff do nothing, and we measure the lead time. A pilot on two or three hot zones. Then live, on the ops dashboard, the LED screens and the app. It runs on a laptop, so there is no new hardware to start.')

// --- 11 Limits ----------------------------------------------------------------------------------------
pres.addSection({ title: 'Close' })
s = pres.addSlide({ masterName: 'CP_CONTENT', sectionTitle: 'Close' })
s.addText('What is still simulated, and what we do next', { placeholder: 'title' })
badge(s)
const hdr = (t) => ({ text: t, options: { bold: true, color: AMBER, fill: { color: PANEL }, fontSize: 16, fontFace: 'Arial' } })
const cell = (t, c = INK) => ({ text: t, options: { color: c, fontSize: 16, fontFace: 'Arial' } })
s.addTable([
  [hdr('Limit today'), hdr('Next step')],
  [cell('All nights are simulated, not field data'), cell('Calibrate the twin on real counts from past NIBIRU editions', BODY)],
  [cell('Plans not yet measured with vs without'), cell('Roll out each plan in the twin before the event (the tools exist)', BODY)],
  [cell('2 of 3 hotspots missed on night 101'), cell('Next model iteration; misses are the short ones (median 6 vs 10 min)', BODY)],
  [cell('No real sensors connected yet'), cell('Shadow mode at the next NIBIRU', BODY)],
], { x: 0.6, y: 1.8, w: 12.1, colW: [5.2, 6.9], rowH: 0.62, border: { type: 'solid', color: LINE, pt: 0.75 }, valign: 'middle', margin: [0.08, 0.15, 0.08, 0.15] })
notes(s, 'M1', '0:30 · total 9:30', 'What is left. Everything is simulated, and the twin needs calibration on real counts. The plans need with-versus-without tests in the twin; the tools already exist. And the model missed two of three hotspots on night 101. Misses tend to be the short ones, and that is our next iteration.')

// --- 12 Close -----------------------------------------------------------------------------------------
s = pres.addSlide({ masterName: 'CP_TITLE', sectionTitle: 'Close' })
s.addText('Let us run CROWD PILOT in shadow mode at the next NIBIRU', { placeholder: 'title' })
s.addText('Fewer crushes, happier attendees, and sponsors paying for the nudges.\nTeam [Team name]: [Name] · [Name] · [Name]', { placeholder: 'body' })
;[['1 night', AMBER], ['no risk', TEAL], ['real numbers', VIOLET]].forEach(([t, c], i) => {
  s.addText(t, { shape: pres.shapes.OVAL, x: 9.1, y: 1.3 + i * 1.55, w: 1.4, h: 1.4, fill: { color: PANEL }, line: { color: c, width: 2.5 }, color: c, bold: true, fontSize: 15, align: 'center', valign: 'middle', margin: 0 })
})
text(s, 'All results SIMULATED · AI recommendations: staff decide', { x: 0.8, y: 6.45, w: 7.7, h: 0.35, fontSize: 12, color: MUTED })
notes(s, 'M2', '0:30 · total 10:00', 'So our ask is simple: let us run CROWD PILOT in shadow mode at the next NIBIRU. One night, no risk, real numbers. The payoff: fewer crushes, happier attendees, and sponsors paying for the nudges. Thank you.')

// --- Appendix: Q&A ------------------------------------------------------------------------------------
pres.addSection({ title: 'Appendix · Q&A' })
const qa = [
  ['Why trust a simulation?', ['PedNStream, a pedestrian-flow model, walks people over our map of NIBIRU; people are conserved (residual under 0.0004 people on M1’s nights).', 'Attendance is set from NIBIRU’s public figures: 34–50k a night (D-018).', 'We label every result SIMULATED; shadow mode at a real NIBIRU is how we validate it.'], 'hour-log.md line 121 · decision-log.md D-018 line 28'],
  ['What if the festival has fewer sensors?', ['Not tested yet: honest answer.', 'Next step: a sensor-ablation run in the twin, dropping zones from the model’s 36 inputs to see how warning time degrades.', 'The twin can simulate exactly which zones are counted.'], 'decision-log.md line 216 (36 features)'],
  ['What about privacy and GDPR?', ['Only aggregate counts per zone and minute: no faces, no IDs, no tracking of individuals.', 'Camera counting outputs numbers, not images; nudges go out on screens and the app.', 'AI recommendations are labelled, and staff decide.'], 'design principle; CLAUDE.md rules 6–7'],
  ['Why LightGBM and not deep learning?', ['Table data (1.34M zone-minutes): gradient-boosted trees are strong, fast (5 models in 5.8 min) and explainable.', 'Its forecast error is 48–52% below persistence at every horizon.', 'We tried a direct classifier: better ranking, but not reliably more warning (3 of 5 seeds); v1 stays.'], 'EXP-01 lines 19, 37 · hour-log.md line 142'],
  ['What if people ignore the nudge?', ['Plan A’s staff measure does not depend on attendees.', 'The knowledge base assumes only 5–15% respond (S01, S02); plans are ranked by their worst case.', 'Our twin tests showed that a too-strong stay reward can backfire (it holds the crowd, then releases it into the peak), so we test before use.'], 'contracts/kb.csv lines 2–3 · execution-checklist.md line 76'],
  ['Who pays for the rewards?', ['Free: crowd photo, front-pit pass, fast lanes, app quest stamps.', 'Earns money: merch drops sold on the spot, happy hour at the quiet bar, combo of the hour.', 'Sponsor- or partner-paid: sampling, charging lounge, ride codes; future revenue: presale codes.'], 'twin/rewards.csv (cost_type column)'],
  ['What does it cost to deploy?', ['Software: it runs on a laptop; 5 models train in 5.8 min; the dashboard works offline.', 'Data: signals the festival already has (scans, counts, queues).', 'Sensor and staffing costs: [TODO: number], not measured yet.'], 'EXP-01 line 19 · final check log (offline dashboard)'],
  ['How did you avoid data leakage?', ['Split by night 70/15/15; thresholds set on validation nights only.', 'A preflight checks labels, blocks look-ahead and hidden settings, and keeps splits apart.', 'Night 101 is in no split of any model; its re-run equals the stored night.'], 'EXP-01 line 17 · decision-log.md lines 216, 231 · demo.json meta.check'],
  ['Why do you show your misses?', ['Because the jury should trust the numbers: we show the baseline and the misses.', 'Misses are briefer: median 6 min above amber against 10 for the caught ones.', 'A threshold alarm catches more blips, but only 1–2 min ahead.'], 'EXP-01 line 50 · report.md line 14'],
]
qa.forEach(([q, bullets, src]) => {
  s = pres.addSlide({ masterName: 'CP_QA', sectionTitle: 'Appendix · Q&A' })
  s.addText(q, { placeholder: 'title' })
  text(s, bullets.map((b, i) => ({ text: b, options: { bullet: true, breakLine: i < bullets.length - 1 } })), { x: 0.6, y: 1.9, w: 12.1, h: 3.8, fontSize: 18, color: INK, paraSpaceAfter: 14 })
  text(s, `Source: ${src}`, { x: 0.6, y: 6.35, w: 12.1, h: 0.35, fontSize: 11, color: MUTED })
  s.addNotes(`Q&A: ${q}\n${bullets.join('\n')}\nSource: ${src}`)
})

pres.writeFile({ fileName: OUT }).then((f) => console.log('wrote', f))
