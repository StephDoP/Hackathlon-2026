// npm run make-sample -- --seed 1
// Writes SAMPLE data so the dashboard works before the twin's nights exist (all labelled SIMULATED).
// It follows D-019: stage areas (venue, music_spot) are written with scored: false and are never hotspots; every other
// zone gets a toy hotspot level (level[], amber 4, red 5) from density, walk density and wait (wait[] in minutes), and the
// forecasts, alerts (with their outcome), cards and recommendations (with tested_in_twin) are built on that level.
//   app/public/replays/sample_night.json            one night 18:00 to 03:30 in the plan's Replay format
//   app/public/replays/sample_night_with_C1.json    the "with" branch of each card
//   app/public/replays/sample_night_with_C2.json
//   app/public/data/recommendations.json            3 next-night recommendations, tested on sample nights
// Everything comes from the toy model in scripts/lib/night-model.mjs (gates, stages and solution effects looked up in
// site.json and kb.json, no hard-coded ids) and is deterministic for a seed. It prints the hotspots it produced and
// checks that every zone_id and kb_id it wrote exists in site.json and kb.json.
import { existsSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { AMBER, DATA_DIR, FORECAST_HORIZONS, RED, REPLAY_DIR, SAMPLE_REPLAY } from '../src/config.js'
import { candidatesFor, matchesZoneAndLevel } from '../src/lib/matcher.js'
import { clockAt, minToClock } from '../src/lib/time.js'
import { PUBLIC_DIR, arg, mustExist, readText, writeJson } from './lib/io.mjs'
import {
  NIGHT_MINUTES, SAMPLE_SETUP_MIN, buildModel, episodes, hotspotLevels, interventionFor, isStage, makeRng, makeScenario, simulate, venueBehind,
} from './lib/night-model.mjs'
import { writeReplayIndex } from './lib/replay-index.mjs'

const SEED = Number(arg('seed', 1))
if (!Number.isInteger(SEED)) throw new Error('--seed must be an integer')
const HINT = 'Run `npm run prepare-data` first.'
const site = JSON.parse(readText(mustExist(join(PUBLIC_DIR, DATA_DIR, 'site.json'), HINT)))
const kb = JSON.parse(readText(mustExist(join(PUBLIC_DIR, DATA_DIR, 'kb.json'), HINT))).solutions
const model = buildModel(site)
const zonesById = Object.fromEntries(site.zones.map((z) => [z.id, z]))
const START = '18:00'
const DATE = '2026-07-18'
const T = NIGHT_MINUTES
const FC_FROM = 15
const ALERT_P = 0.6
const CARD_AFTER_ETA = 60
const RESPONSE = 0.12
const r2 = (v) => Math.round(v * 100) / 100
const r10 = (v) => Math.round(v / 10) * 10
const clock = (t) => clockAt(START, t)
const scoredZone = (id) => !isStage(zonesById[id])
const HOTSPOT_RULE = 'SAMPLE toy rule (app/scripts/lib/night-model.mjs), a stand-in for D-019: level = highest of density, walk density and a wait score (15 min = amber 4, 20 min = red 5); stage areas are not scored'
const OUTCOME_TOLERANCE = 10 // an alert counts as warned when its level is reached by ETA + 10 min

// ---------- forecasts and alerts ----------

const erf = (x) => {
  const s = Math.sign(x)
  const a = Math.abs(x)
  const t = 1 / (1 + 0.3275911 * a)
  return s * (1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a))
}
const pAbove = (level, mean, sd) => 0.5 * (1 - erf((level - mean) / (sd * Math.SQRT2)))

/** AR(1) noise per horizon and zone, drawn once so the "with" branches see the same forecast errors. */
function forecastNoise(seed) {
  const rng = makeRng(seed * 7919 + 17)
  return FORECAST_HORIZONS.map(() => site.zones.map(() => {
    const e = [rng.normal()]
    for (let t = 1; t < T; t++) e.push(0.9 * e[t - 1] + 0.436 * rng.normal())
    return e
  }))
}

/** Forecasts of the hotspot level for scored zones (null for stage areas): the toy's "models" are the truth plus noise. */
function forecasts(level, noise) {
  return level.map((_, t) => {
    if (t < FC_FROM) return []
    return site.zones.map((z, i) => {
      if (!scoredZone(z.id)) return null
      const out = []
      let p = 0
      FORECAST_HORIZONS.forEach((h, k) => {
        const truth = level[Math.min(t + h, T - 1)][i]
        const sd = (0.03 + (0.04 * h) / 10) * (0.4 + truth / 2.5)
        const d = Math.max(0, truth + 1.2 * sd * noise[k][i][t])
        out.push(r2(d), r2(Math.max(0, d - 1.2816 * sd)), r2(d + 1.2816 * sd))
        p = Math.max(p, pAbove(AMBER, d, sd))
      })
      out.push(r2(p))
      return out
    })
  })
}

function redProb(fcZone) {
  let p = 0
  FORECAST_HORIZONS.forEach((_h, k) => {
    const d = fcZone[3 * k]
    const sd = (fcZone[3 * k + 2] - fcZone[3 * k + 1]) / (2 * 1.2816) || 1e-6
    p = Math.max(p, pAbove(RED, d, sd))
  })
  return p
}

/**
 * The alert's outcome in scripts/build_demo.py's fields: outcome "warned" with warned_min when the zone reached the
 * alert's level by its ETA + 10 min, else "false"; outcome_text says it in words.
 */
function outcomeOf(level, i, t, ahead, lvl) {
  const thr = lvl === 'red' ? RED : AMBER
  for (let u = t; u <= Math.min(T - 1, t + ahead + OUTCOME_TOLERANCE); u++) {
    if (level[u][i] >= thr) return { outcome: 'warned', warned_min: u - t, outcome_text: `warned ${u - t} min ahead` }
  }
  return { outcome: 'false', warned_min: null, outcome_text: 'false alert: no hotspot by the ETA + 10 min' }
}

/**
 * The night's hotspots (amber episodes of each scored zone's level) with the warning each got, as build_demo.py writes
 * them: warning_min = minutes between the earliest alert for that zone that covers the start (by its ETA + 10 min, the
 * same rule as outcomeOf) and the start; null = missed.
 */
function hotspotsOf(L, alertList) {
  const out = []
  site.zones.forEach((z, i) => {
    if (!L.scored[i]) return
    const series = L.level.map((row) => row[i])
    for (const e of episodes(series, AMBER)) {
      const before = alertList.filter((a) => a.zone_id === z.id && a.t <= e.start && e.start - a.t <= (a.minutes_ahead ?? 30) + OUTCOME_TOLERANCE)
      const w = before.length ? e.start - Math.min(...before.map((a) => a.t)) : null
      out.push({
        zone_id: z.id, zone_name: z.name, start: e.start, end: e.end, start_clock: clock(e.start), end_clock: clock(e.end),
        peak: r2(Math.max(...series.slice(e.start, e.end + 1))), warning_min: w, outcome: w === null ? 'missed' : `warned ${w} min ahead`,
      })
    }
  })
  return out.sort((a, b) => a.start - b.start)
}

function alertsFrom(level, fc) {
  const alerts = []
  const state = site.zones.map(() => ({ open: false, level: null, below: 0 }))
  for (let t = FC_FROM; t < T; t++) {
    site.zones.forEach((z, i) => {
      const f = fc[t][i]
      if (!f) return // D-019: no forecast and no alert for a stage area
      const s = state[i]
      const pa = f[9]
      const pr = redProb(f)
      const lvl = pr >= 0.5 ? 'red' : pa >= ALERT_P ? 'amber' : null
      if (lvl && (!s.open || (s.level === 'amber' && lvl === 'red'))) {
        const thr = lvl === 'red' ? RED : AMBER
        const k = FORECAST_HORIZONS.findIndex((_h, j) => f[3 * j] >= thr)
        const ahead = k >= 0 ? FORECAST_HORIZONS[k] : FORECAST_HORIZONS.at(-1)
        alerts.push({
          t, zone_id: z.id, card: null, level: lvl, p_amber: r2(pa), eta_clock: clock(t + ahead), minutes_ahead: ahead,
          eta_basis: k >= 0 ? 'forecast reaches the level' : 'last horizon', ...outcomeOf(level, i, t, ahead, lvl),
        })
        Object.assign(s, { open: true, level: lvl, below: 0 })
      }
      if (s.open) {
        s.below = level[t][i] < AMBER && pa < ALERT_P ? s.below + 1 : 0
        if (s.below >= 10) Object.assign(s, { open: false, level: null, below: 0 })
      }
    })
  }
  return alerts
}

// ---------- one night, its cards and branches ----------

const r1 = (v) => (v === null ? null : Math.round(v * 10) / 10)

function framesOf(run, L, fc) {
  return run.people.map((row, t) => ({
    t,
    people: row.map(Math.round),
    density: run.density[t].map(r2),
    level: L.level[t].map((v) => (v === null ? null : r2(v))),
    wait: L.wait[t].map(r1),
    queue: run.queues[t].map(Math.round),
    link_people: run.linkPeople[t].map(Math.round),
    fc: fc[t],
  }))
}

/** People-minutes above amber: per minute, how many people would have to leave for the zone to be back at amber. */
const excessMinutes = (L, zi, t0, t1) => {
  let s = 0
  for (let t = t0; t < Math.min(t1, T); t++) s += L.excess[t][zi]
  return s
}

function newHotspots(baseL, withL, hotIndex, t0, t1) {
  let n = 0
  site.zones.forEach((_z, i) => {
    if (i === hotIndex || !baseL.scored[i]) return
    const hit = (L) => L.level.slice(t0, t1).some((row) => row[i] >= AMBER)
    if (hit(withL) && !hit(baseL)) n++
  })
  return n
}

function evaluate(baseL, withL, zi, t0, t1) {
  const peak = (L) => Math.max(...L.level.slice(t0, t1).map((row) => row[zi]))
  const pw = peak(baseL)
  const pwith = peak(withL)
  return {
    peak_without: r2(pw), peak_with: r2(pwith), peak_change_pct: Math.round(((pwith - pw) / pw) * 100),
    people_min_above_amber_without: r10(excessMinutes(baseL, zi, t0, t1)), people_min_above_amber_with: r10(excessMinutes(withL, zi, t0, t1)),
    new_hotspots: newHotspots(baseL, withL, zi, t0, t1),
  }
}

/** Why a scored zone crowds, in words from the line-up and the zone type (for cards and the playbook's main_reasons). */
function whyZone(zoneId, from, to, lineup, { verb = 'at' } = {}) {
  const z = zonesById[zoneId]
  const name = (id) => zonesById[id].name
  const out = []
  const behind = venueBehind(model, zoneId)
  for (const a of lineup) {
    if (a.zone_id === behind && a.end >= from - 10 && a.end <= to + 5) out.push(`${a.act} ends at ${name(a.zone_id)} ${verb} ${clock(a.end)}: the crowd leaves along ${z.name}`)
    if (a.zone_id === behind && a.impact >= 0.5 && a.start >= from - 5 && a.start <= to + 10) out.push(`${a.act} starts at ${name(a.zone_id)} ${verb} ${clock(a.start)}: arrivals walk in along ${z.name}`)
    if ((z.type === 'food' || z.type === 'toilets') && a.impact >= 0.5 && a.end >= from - 20 && a.end <= to + 5) out.push(`The ${name(a.zone_id)} set ends ${verb} ${clock(a.end)}: many go for food or the WCs at once`)
  }
  if (z.type === 'entrance') out.push('Arrivals peak faster than the gate can scan')
  if (z.type === 'toilets') out.push('Few cubicles for the late-night crowd')
  if (z.type === 'food') out.push('Small food court with few serving points')
  return [...new Set(out)].slice(0, 3)
}

function reasonsFor(zoneId, t, eta, run, lineup, L) {
  const out = whyZone(zoneId, t, eta, lineup)
  const zi = model.zIndex[zoneId]
  const w = L.wait[t][zi]
  if (w !== null && w >= 5) out.push(`Wait already ${Math.round(w)} min`)
  const rise = run.people[t][zi] - run.people[Math.max(0, t - 10)][zi]
  if (rise > 0) out.push(`${Math.round(rise).toLocaleString('en-GB')} more people in the zone than 10 min ago`)
  return out.slice(0, 3)
}

/** Card for one alert: its matching solutions tested with and without; null when none helps in the toy model. */
function cardCandidates(alert, base, baseL, scenario) {
  const zi = model.zIndex[alert.zone_id]
  return candidatesFor(kb, zonesById, { zoneId: alert.zone_id, level: alert.level, minutesAhead: alert.minutes_ahead })
    .map(({ solution }) => {
      const until = alert.t + alert.minutes_ahead + CARD_AFTER_ETA
      const iv = interventionFor(model, solution, alert.zone_id, alert.t, base.density[alert.t], RESPONSE, until - alert.t)
      if (!iv) return null
      const run = simulate(model, scenario, iv)
      const L = hotspotLevels(model, run, iv)
      const effect = evaluate(baseL, L, zi, alert.t, Math.min(T, until))
      const score = effect.people_min_above_amber_without - effect.people_min_above_amber_with - 2000 * effect.new_hotspots
      return { solution, iv, run, L, effect, score }
    })
    .filter((c) => c && c.effect.people_min_above_amber_with < c.effect.people_min_above_amber_without)
    .sort((a, b) => b.score - a.score)
}

function printHotspots(L) {
  const lines = []
  site.zones.forEach((z, i) => {
    if (!L.scored[i]) return
    const series = L.level.map((row) => row[i])
    const amber = episodes(series, AMBER)
    if (!amber.length) return
    const red = episodes(series, RED)
    const span = (eps) => eps.map((e) => `${clock(e.start)}–${clock(e.end)}`).join(', ')
    lines.push(`    ${z.id} ${z.name} (${z.type}): amber ${span(amber)}${red.length ? `; RED ${span(red)}` : ''} (peak level ${Math.max(...series).toFixed(2)})`)
  })
  console.log(`  hotspots in the sample night (${lines.length} scored zones at or above amber; stage areas are not scored):`)
  lines.forEach((l) => console.log(l))
}

function buildSampleNight() {
  const scenario = makeScenario(model, makeRng(SEED))
  const base = simulate(model, scenario)
  const baseL = hotspotLevels(model, base)
  printHotspots(baseL)
  const noise = forecastNoise(SEED)
  const fc = forecasts(baseL.level, noise)
  const alerts = alertsFrom(baseL.level, fc)
  const cards = []
  const branches = {}
  const branchFiles = []
  // Up to two cards on different zones: the first red alert where a solution helps, then the first amber one; ids by time.
  const order = [...alerts.filter((a) => a.level === 'red'), ...alerts.filter((a) => a.level === 'amber')]
  const chosen = []
  for (const alert of order) {
    if (chosen.length === 2 || chosen.some((c) => c.alert.zone_id === alert.zone_id || c.alert.level === alert.level)) continue
    const tested = cardCandidates(alert, base, baseL, scenario)
    if (tested.length) chosen.push({ alert, tested })
  }
  chosen.sort((a, b) => a.alert.t - b.alert.t).forEach(({ alert, tested }, k) => {
    const id = `C${k + 1}`
    const best = tested[0]
    const file = SAMPLE_REPLAY.replace('.json', `_with_${id}.json`)
    const s = best.solution
    cards.push({
      id, t_min: alert.t, clock: clock(alert.t), zone_id: alert.zone_id, zone_name: zonesById[alert.zone_id].name,
      level: alert.level, p_amber: alert.p_amber, eta_clock: alert.eta_clock, minutes_ahead: alert.minutes_ahead,
      reasons: reasonsFor(alert.zone_id, alert.t, alert.t + alert.minutes_ahead, base, base.lineup, baseL),
      solution: {
        kb_id: s.id, text: s.solution, zone_id: best.iv.to ?? alert.zone_id, zone_name: zonesById[best.iv.to ?? alert.zone_id].name,
        setup_min: s.setup_min, cap: s.cap, who_acts: s.who_acts,
      },
      effect: { ...best.effect, rollouts: 1, response_rate: `${Math.round(RESPONSE * 100)}% (sample assumption)` },
      side_effects: s.risks ? [s.risks] : [],
      alternatives: tested.slice(1, 3).map((c) => ({ kb_id: c.solution.id, peak_change_pct: c.effect.peak_change_pct })),
      branch: file,
      label: 'SIMULATED · SAMPLE · AI recommendation: staff decide',
    })
    alert.card = id
    branches[id] = file
    branchFiles.push({ id, file, alert, run: best.run, L: best.L })
  })
  const replay = (run, L, fcArr, alertList, extraMeta, withCards) => ({
    meta: {
      night: `sample-${SEED}`, label: 'SIMULATED', sample: true, title: 'Sample night (toy generator, not the twin)', date: DATE,
      start_clock: START, minutes: T,
      map: { file: `${site.map.dir}/${site.map.file}`, width_m: site.map.width_m, height_m: site.map.height_m },
      amber: AMBER, red: RED, hotspot_rule: HOTSPOT_RULE,
      lineup: run.lineup.map((a) => ({ zone_id: a.zone_id, act: a.act, start: clock(a.start), end: clock(a.end), impact: a.impact })),
      generator: { script: 'app/scripts/make-sample.mjs', seed: SEED },
      ...extraMeta,
    },
    zones: site.zones.map((z) => ({ id: z.id, name: z.name, type: z.type, area_m2: z.area_m2, scored: scoredZone(z.id), polygon: z.polygon })),
    links: site.links.map((l) => ({ id: l.id, from: l.path[0], to: l.path.at(-1), width_m: l.width_m })),
    frames: framesOf(run, L, fcArr),
    alerts: alertList,
    hotspots: hotspotsOf(L, alertList),
    cards: withCards ? cards : [],
    branches: withCards ? branches : {},
  })
  const dir = join(PUBLIC_DIR, REPLAY_DIR)
  writeJson(join(dir, SAMPLE_REPLAY), replay(base, baseL, fc, alerts, {}, true))
  const outcomes = alerts.reduce((a, x) => ({ ...a, [x.outcome.startsWith('warned') ? 'warned' : 'false']: (a[x.outcome.startsWith('warned') ? 'warned' : 'false'] ?? 0) + 1 }), {})
  console.log(`  replays/${SAMPLE_REPLAY}: ${T} frames, ${alerts.length} alerts (${outcomes.warned ?? 0} warned, ${outcomes.false ?? 0} false), cards ${cards.map((c) => `${c.id} ${c.zone_name} ${c.level} → ${c.solution.kb_id}`).join('; ') || '(none)'}`)
  for (const b of branchFiles) {
    // Before the card's minute the branch is the base night, forecasts included: nothing leaks back in time.
    const fcWith = forecasts(b.L.level, noise).map((f, t) => (t < b.alert.t ? fc[t] : f))
    for (let t = 0; t < b.alert.t; t++) {
      if (b.run.people[t].some((p, i) => Math.abs(p - base.people[t][i]) > 1e-6)) throw new Error(`branch ${b.id} differs before its card at t=${t}`)
    }
    const alertsWith = [...alerts.filter((a) => a.t < b.alert.t), ...alertsFrom(b.L.level, fcWith).filter((a) => a.t >= b.alert.t)]
      .map((a) => ({ ...a, card: a.t < b.alert.t ? a.card : null }))
    writeJson(join(dir, b.file), replay(b.run, b.L, fcWith, alertsWith, { branch_of: SAMPLE_REPLAY, card: b.id, from_t: b.alert.t }, false))
    console.log(`  replays/${b.file}: "with" branch of ${b.id} from ${clock(b.alert.t)}`)
  }
  return base
}

// ---------- next-night recommendations from sample nights ----------

const median = (xs) => {
  const s = [...xs].sort((a, b) => a - b)
  return s[Math.floor((s.length - 1) / 2)]
}

function patterns(nights) {
  const out = []
  site.zones.forEach((z, i) => {
    if (!scoredZone(z.id)) return
    const hits = []
    let reds = 0
    let pm = 0
    for (const { L } of nights) {
      const series = L.level.map((row) => row[i])
      const eps = episodes(series, AMBER)
      if (!eps.length) continue
      const main = eps.reduce((a, b) => (b.end - b.start > a.end - a.start ? b : a))
      hits.push(main)
      if (episodes(series, RED).length) reds++
      pm += excessMinutes(L, i, 0, T)
    }
    if (!hits.length) return
    out.push({
      zone: z, i, nights_with_hotspot: hits.length, level: reds >= hits.length / 2 ? 'red' : 'amber',
      start: median(hits.map((h) => h.start)), end: median(hits.map((h) => h.end)), pm,
    })
  })
  return out.sort((a, b) => b.nights_with_hotspot - a.nights_with_hotspot || b.pm - a.pm)
}

function testCandidate(solution, p, testScenarios, rng) {
  const startT = Math.max(0, p.start - 15)
  let without = 0
  let withSum = 0
  let success = 0
  let newHot = 0
  const actionZones = {}
  for (const { scenario, run, L } of testScenarios) {
    const iv = interventionFor(model, solution, p.zone.id, startT - (solution.setup_min ?? SAMPLE_SETUP_MIN), run.density[startT], 0.05 + 0.15 * rng.next(), p.end - startT + 10)
    if (!iv) return null
    if (iv.to) actionZones[iv.to] = (actionZones[iv.to] ?? 0) + 1
    const w = simulate(model, scenario, iv)
    const wL = hotspotLevels(model, w, iv)
    const t1 = Math.min(T, p.end + 30)
    const a = excessMinutes(L, p.i, startT, t1)
    const b = excessMinutes(wL, p.i, startT, t1)
    const nh = newHotspots(L, wL, p.i, startT, t1)
    without += a
    withSum += b
    if (nh) newHot++
    if (a > 0 && (a - b) / a >= 0.3 && !nh) success++
  }
  const n = testScenarios.length
  const action = Object.entries(actionZones).sort((x, y) => y[1] - x[1])[0]?.[0] ?? null
  return {
    solution, action, startT,
    effect: {
      test_nights: n, rollouts: 2 * n,
      people_min_above_amber_without: r10(without / n), people_min_above_amber_with: r10(withSum / n),
      reduction_pct: without > 0 ? Math.round((1 - withSum / without) * 100) : 0, success_nights: success, new_hotspot_nights: newHot,
    },
  }
}

function buildRecommendations() {
  const N_PATTERN = 20
  const N_TEST = 10
  const rng = makeRng(SEED * 104729 + 3)
  const nights = Array.from({ length: N_PATTERN }, (_, k) => {
    const run = simulate(model, makeScenario(model, makeRng(SEED * 1000 + 100 + k)))
    return { run, L: hotspotLevels(model, run) }
  })
  const testScenarios = Array.from({ length: N_TEST }, (_, k) => {
    const scenario = makeScenario(model, makeRng(SEED * 1000 + 500 + k))
    const run = simulate(model, scenario)
    return { scenario, run, L: hotspotLevels(model, run) }
  })
  const recs = []
  let untested = null
  for (const p of patterns(nights)) {
    if (recs.length === 3) break
    const cands = kb.filter((s) => matchesZoneAndLevel(s, zonesById, p.zone.id, p.level))
    const tested = cands.map((s) => testCandidate(s, p, testScenarios, rng)).filter(Boolean)
    tested.sort((a, b) => b.effect.reduction_pct - 20 * b.effect.new_hotspot_nights - (a.effect.reduction_pct - 20 * a.effect.new_hotspot_nights))
    const best = tested[0]
    const pattern = {
      nights_with_hotspot: p.nights_with_hotspot, nights_total: N_PATTERN, typical_start: clock(p.start), typical_end: clock(p.end),
      level: p.level, main_reasons: whyZone(p.zone.id, p.start, p.end, model.lineup, { verb: 'around' }),
    }
    if (!best || best.effect.reduction_pct <= 0) {
      // No matching solution helps in the toy model: keep the first such zone as a playbook entry with no effect numbers.
      const row = cands.sort((a, b) => (a.setup_min ?? 99) - (b.setup_min ?? 99) || a.id.localeCompare(b.id))[0]
      if (row && !untested) {
        untested = {
          kb_id: row.id, zone_id: p.zone.id, zone_name: p.zone.name, start_clock: clock(Math.max(0, p.start - 15)), end_clock: clock(Math.min(T - 1, p.end)),
          action_zone_id: null, action_zone_name: null, pattern, tested_in_twin: false,
          why: `Matches the ${p.zone.type.replace('_', ' ')} zone and the ${p.level} level; no matching solution was tested for it yet.`, confidence: 'low',
        }
      }
      continue
    }
    const e = best.effect
    recs.push({
      rank: recs.length + 1, kb_id: best.solution.id, zone_id: p.zone.id, zone_name: p.zone.name,
      start_clock: clock(best.startT), end_clock: clock(Math.min(T - 1, p.end)),
      action_zone_id: best.action, action_zone_name: best.action ? zonesById[best.action].name : null,
      pattern, effect: e, tested_in_twin: true,
      why: `Matches the ${p.zone.type.replace('_', ' ')} zone and the ${p.level} level; best of ${tested.length} matching solutions over ${e.test_nights} sample test nights.`,
      confidence: e.success_nights >= 8 ? 'high' : e.success_nights >= 5 ? 'medium' : 'low',
    })
  }
  if (untested) recs.push({ rank: recs.length + 1, ...untested })
  const rollouts = recs.reduce((a, r) => a + (r.effect?.rollouts ?? 0), 0)
  const out = {
    label: 'SIMULATED', source: 'sample', generated_at: `${DATE}T12:00:00Z`, nights_analysed: N_PATTERN,
    summary: `SAMPLE from the toy generator in app/scripts (not the twin; "tested" means tested on the toy's sample nights): ${recs.length} hotspots recur in the ${N_PATTERN} sample nights (D-019: stage areas are not scored). `
      + `${recs.filter((r) => r.tested_in_twin).length} recommendations were tested with and without on ${N_TEST} more sample nights (${rollouts} runs)${untested ? '; one is not tested yet' : ''}. The team's pipeline replaces this file.`,
    recommendations: recs,
  }
  writeJson(join(PUBLIC_DIR, DATA_DIR, 'recommendations.json'), out, { pretty: true })
  console.log(`  data/recommendations.json: ${recs.map((r) => `${r.rank}. ${r.kb_id} for ${r.zone_name} ${r.start_clock}–${r.end_clock} (${r.tested_in_twin ? `−${r.effect.reduction_pct}%, ${r.effect.success_nights}/${r.effect.test_nights}` : 'not tested'})`).join('; ')}`)
}

/** Every zone_id and kb_id written by this script must exist in site.json and kb.json. */
function checkIds() {
  const zones = new Set(site.zones.map((z) => z.id))
  const kbIds = new Set(kb.map((x) => x.id))
  const bad = []
  const zone = (id, where) => { if (id !== null && id !== undefined && !zones.has(id)) bad.push(`${where}: zone ${id}`) }
  const sol = (id, where) => { if (!kbIds.has(id)) bad.push(`${where}: kb ${id}`) }
  const dir = join(PUBLIC_DIR, REPLAY_DIR)
  for (const f of readdirSync(dir).filter((x) => x.startsWith(SAMPLE_REPLAY.replace('.json', '')))) {
    const r = JSON.parse(readText(join(dir, f)))
    r.zones.forEach((z) => zone(z.id, f))
    r.alerts.forEach((a) => zone(a.zone_id, `${f} alert`))
    r.meta.lineup.forEach((a) => zone(a.zone_id, `${f} lineup`))
    r.cards.forEach((c) => { zone(c.zone_id, `${f} ${c.id}`); zone(c.solution.zone_id, `${f} ${c.id}`); sol(c.solution.kb_id, `${f} ${c.id}`); c.alternatives.forEach((a) => sol(a.kb_id, `${f} ${c.id}`)) })
  }
  const recPath = join(PUBLIC_DIR, DATA_DIR, 'recommendations.json')
  if (existsSync(recPath)) {
    JSON.parse(readText(recPath)).recommendations.forEach((r) => { zone(r.zone_id, `recommendation ${r.rank}`); zone(r.action_zone_id, `recommendation ${r.rank}`); sol(r.kb_id, `recommendation ${r.rank}`) })
  }
  if (bad.length) throw new Error(`Unknown ids in the sample files:\n  ${bad.join('\n  ')}`)
  console.log(`  check: every zone_id and kb_id in the sample files exists in site.json (${zones.size} zones) and kb.json (${kbIds.size} solutions)`)
  // D-019: no alert, card or recommendation on a stage area, and stage areas have no level or forecast.
  const d19 = []
  for (const f of readdirSync(dir).filter((x) => x.startsWith(SAMPLE_REPLAY.replace('.json', '')))) {
    const r = JSON.parse(readText(join(dir, f)))
    const off = new Set(r.zones.filter((z) => z.scored === false).map((z) => z.id))
    r.zones.forEach((z, i) => { if (off.has(z.id) && r.frames.some((fr) => fr.level[i] !== null || (fr.fc[i] ?? null) !== null)) d19.push(`${f}: ${z.id} has a level or forecast`) })
    r.alerts.forEach((a) => { if (off.has(a.zone_id)) d19.push(`${f}: alert on stage area ${a.zone_id}`) })
    r.cards.forEach((c) => { if (off.has(c.zone_id)) d19.push(`${f}: card ${c.id} on stage area ${c.zone_id}`) })
  }
  if (existsSync(recPath)) JSON.parse(readText(recPath)).recommendations.forEach((r) => { if (isStage(zonesById[r.zone_id])) d19.push(`recommendation ${r.rank} on stage area ${r.zone_id}`) })
  if (d19.length) throw new Error(`D-019 broken in the sample files:\n  ${d19.join('\n  ')}`)
  console.log('  check: D-019, stage areas are scored: false and have no level, forecast, alert, card or recommendation')
}

console.log(`make-sample --seed ${SEED}`)
const roles = Object.entries(model.roles).map(([k, r]) => `${k} → ${r.zone_id} ${r.name} (by ${r.how})`).join('; ')
console.log(`  stages: ${roles}`)
console.log(`  gates: ${model.gates.map((g) => `${g.zone_id} (node ${g.node}, ${g.width} m, ${Math.round(g.share * 100)}% of arrivals)`).join('; ')}`)
buildSampleNight()
buildRecommendations()
writeReplayIndex()
checkIds()
console.log(`done; every file is labelled SIMULATED and SAMPLE (${minToClock(18 * 60)} to ${clock(T)})`)
