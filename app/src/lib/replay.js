// Turns a replay file (PLAN → Reference → Contracts → Replay) into indexes the views share.
import { AMBER, FORECAST_HORIZONS } from '../config.js'
import { clockAt, tOfClock } from './time.js'

function centroid(poly) {
  let x = 0
  let y = 0
  for (const [px, py] of poly) { x += px; y += py }
  return [x / poly.length, y / poly.length]
}

/**
 * fc of zone i at frame f: [d10, lo10, hi10, d20, lo20, hi20, d30, lo30, hi30, p_amber] or null.
 * Two layouts: one list per zone (null for a zone with no forecast, e.g. a stage area under D-019), or one flat list
 * of zones × 10 numbers. A forecast with a missing number is treated as no forecast; p_amber may be null.
 */
export function fcOf(frame, i, nZones) {
  const fc = frame?.fc
  if (!Array.isArray(fc) || !fc.length) return null
  const v = fc.length >= nZones * 10 && !Array.isArray(fc[0]) && fc[0] !== null ? fc.slice(i * 10, i * 10 + 10) : fc[i]
  if (!Array.isArray(v) || v.length < 9) return null
  for (let k = 0; k < 9; k++) if (!Number.isFinite(v[k])) return null
  return v
}

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null)
// After its ETA an alert stays on the map at least this long, so its outcome ("✓ warned 12 min ahead") can be read.
const OUTCOME_SHOW_MIN = 10

/**
 * "✓ warned 12 min ahead", "✗ false alert", or null: an alert's outcome with a mark. outcome is a keyword
 * ("warned" with warned_min, or "false"; scripts/build_demo.py) or, in older replays, the text itself.
 */
export function outcomeLabel(a) {
  const o = typeof a?.outcome === 'string' ? a.outcome.trim() : ''
  if (!o) return null
  if (/false/i.test(o)) return { kind: 'false', text: '✗ false alert' }
  if (/warn/i.test(o)) {
    const w = num(a.warned_min)
    return { kind: 'warned', text: w !== null ? `✓ warned ${w} min ahead` : `✓ ${o}` }
  }
  return { kind: 'other', text: o }
}

/**
 * meta.models (or meta.generator from scripts/build_demo.py) → { n, vote, family, run, band, text } for the header
 * line, or null. Accepts the model count as seeds (a count or a list) or models (a count), and vote as a number (3),
 * "3 of 5" or "3/5".
 */
export function describeModels(models, unseen) {
  if (!models || typeof models !== 'object') return null
  const seeds = Array.isArray(models.seeds) ? models.seeds.length : num(Number(models.seeds)) ?? num(Number(models.models))
  const m = String(models.vote ?? '').match(/(\d+)\s*(?:of|\/)\s*(\d+)/)
  const vote = m ? Number(m[1]) : num(Number(models.vote))
  const n = seeds ?? (m ? Number(m[2]) : null)
  const family = typeof models.family === 'string' ? models.family : typeof models.model === 'string' ? models.model : 'LightGBM'
  const head = n ? `${n} ${family} model${n === 1 ? '' : 's'}` : `${family} models`
  const parts = [`Forecasts: ${head}${vote && n ? `, vote ${vote} of ${n}` : vote ? `, vote ${vote}` : ''}`]
  if (unseen) parts.push('never trained on this night')
  return { n, vote, family, run: models.run ?? null, band: n ? `spread of ${n} models` : null, text: parts.join(' · ') }
}

/** The models block of a replay: meta.models, else meta.generator when it names models or a vote (build_demo.py). */
function modelsMeta(meta) {
  if (meta.models) return meta.models
  const g = meta.generator
  return g && typeof g === 'object' && (g.models !== undefined || g.vote !== undefined || g.seeds !== undefined) ? g : null
}

// A false alert's outcome is shown this long after the alert when it has no ETA (an alert claims amber within 30 min).
const FALSE_AFTER_MIN = 30

const clampT = (t, T) => (Number.isFinite(t) ? Math.max(0, Math.min(T - 1, Math.floor(t))) : 0)

export function prepareReplay(raw, site, file) {
  const meta = raw.meta ?? {}
  const start = meta.start_clock ?? '18:00'
  const frames = raw.frames ?? []
  const T = frames.length
  if (!T) throw new Error(`${file}: no frames`)
  const siteZones = Object.fromEntries((site?.zones ?? []).map((z) => [z.id, z]))
  // D-019: a stage area is never a hotspot. zones[].scored says so; a file with level[] but no flag marks a zone whose
  // level is null in every frame as not scored.
  const hasLevel = frames.some((f) => Array.isArray(f.level))
  const noLevel = (i) => hasLevel && frames.every((f) => num(f.level?.[i]) === null)
  const zones = (raw.zones ?? []).map((z, i) => {
    const s = siteZones[z.id]
    // A replay may leave a zone's polygon out (null): the map's own polygon for that zone id is used instead.
    const polygon = Array.isArray(z.polygon) && z.polygon.length ? z.polygon : Array.isArray(s?.polygon) && s.polygon.length ? s.polygon : null
    const [cx, cy] = s ? [s.x_m, s.y_m] : polygon ? centroid(polygon) : [0, 0]
    return {
      ...z, polygon, i, x_m: cx, y_m: cy, neighbours: s?.neighbours ?? [], link_ids: s?.link_ids ?? null, amber_people: s?.amber_people ?? AMBER * z.area_m2,
      scored: z.scored === false ? false : z.scored === true ? true : !noLevel(i),
    }
  })
  const zoneIndex = Object.fromEntries(zones.map((z) => [z.id, z.i]))
  const Z = zones.length

  // The hotspot value per frame and zone (D-019): the frame's level[] when the file has it, otherwise density (older
  // replays). null for a zone that is not scored. Computed once here, so playback at 20× only reads arrays.
  const hot = frames.map((f) => {
    const lv = Array.isArray(f.level) ? f.level : null
    return zones.map((z, i) => (z.scored ? (lv ? num(lv[i]) ?? 0 : num(f.density?.[i]) ?? 0) : null))
  })

  // Minutes at or above amber so far, per scored zone: cum[t][i] counts frames 0..t.
  const cum = []
  let run = new Array(Z).fill(0)
  for (let t = 0; t < T; t++) {
    const h = hot[t]
    run = run.map((v, i) => v + ((h[i] ?? 0) >= AMBER ? 1 : 0))
    cum.push(run)
  }
  const firstAmber = zones.map((_z, i) => hot.findIndex((h) => (h[i] ?? 0) >= AMBER))

  const cardsById = Object.fromEntries((raw.cards ?? []).map((c) => [c.id, c]))
  const alerts = (raw.alerts ?? [])
    .map((a) => {
      const cardId = typeof a.card === 'string' ? a.card : a.card?.id ?? null
      const card = cardId ? cardsById[cardId] : null
      const eta = a.eta_clock ?? card?.eta_clock ?? null
      const ahead = num(a.minutes_ahead ?? card?.minutes_ahead ?? null)
      const etaT = eta ? tOfClock(start, eta) : ahead !== null ? a.t + ahead : null
      const label = outcomeLabel(a)
      // The outcome is revealed at the ETA; without one, when the hotspot came (warned) or 30 min after the alert (false).
      const revealT = etaT ?? (label?.kind === 'warned' && num(a.warned_min) !== null ? a.t + num(a.warned_min) : label?.kind === 'false' ? a.t + FALSE_AFTER_MIN : null)
      return {
        ...a, card: cardId, level: a.level ?? card?.level ?? 'amber', eta_clock: eta ?? (etaT !== null ? clockAt(start, etaT) : null), eta_t: etaT,
        i: zoneIndex[a.zone_id], outcome_label: label, reveal_t: revealT,
      }
    })
    .filter((a) => a.i !== undefined && zones[a.i].scored && Number.isFinite(a.t))
    .sort((a, b) => a.t - b.t)
  // An alert lasts until the zone has been below amber for 10 minutes after its ETA, or until the next alert for the zone;
  // with an outcome, at least OUTCOME_SHOW_MIN minutes past the ETA.
  for (const a of alerts) {
    const from = Math.max(a.t, a.eta_t ?? a.t)
    let end = T
    let below = 0
    for (let t = from; t < T; t++) {
      below = (hot[t][a.i] ?? 0) < AMBER ? below + 1 : 0
      if (below >= 10) { end = t - 9; break }
    }
    if (a.outcome_label && a.reveal_t !== null) end = Math.max(end, a.reveal_t + OUTCOME_SHOW_MIN)
    const next = alerts.find((b) => b.zone_id === a.zone_id && b.t > a.t)
    a.end_t = Math.max(a.t + 1, Math.min(end, next ? next.t : T))
  }

  // The night's hotspots with the warning each got (hotspots[]; warning_min null = missed). Older replays have none.
  const hotspots = (Array.isArray(raw.hotspots) ? raw.hotspots : [])
    .map((h) => {
      const startT = num(h.start) ?? (h.start_clock ? tOfClock(start, h.start_clock) : null)
      const endT = num(h.end) ?? (h.end_clock ? tOfClock(start, h.end_clock) : startT)
      const w = num(h.warning_min)
      return { ...h, i: zoneIndex[h.zone_id], start_t: startT, end_t: endT, warning_min: w, missed: w === null }
    })
    .filter((h) => h.i !== undefined && h.start_t !== null)
    .sort((a, b) => a.start_t - b.start_t)

  // "Wait N min" only for zones whose wait is above 0 at some minute (a file may hold zeros where the twin has no wait).
  const hasWait = zones.map((_z, i) => frames.some((f) => (num(f.wait?.[i]) ?? 0) > 0))

  let maxLink = []
  let maxZone = new Array(Z).fill(0)
  for (const f of frames) {
    maxZone = maxZone.map((v, i) => Math.max(v, f.people?.[i] ?? 0))
    maxLink = (f.link_people ?? []).map((v, l) => Math.max(v, maxLink[l] ?? 0))
  }

  return {
    file, raw, meta, start, frames, T, zones, zoneIndex, Z, cum, firstAmber, alerts, hotspots, maxZone, maxLink, hot, hasLevel,
    unscored: zones.some((z) => !z.scored),
    // What the colours and the hotspot charts measure: the D-019 level (amber 4, red 5) or, in older replays, density.
    metric: hasLevel
      ? { key: 'level', name: 'hotspot level', legend: 'Hotspot level (D-019)', unit: '' }
      : { key: 'density', name: 'density', legend: 'Density, people/m²', unit: ' people/m²' },
    models: describeModels(modelsMeta(meta), Boolean(meta.unseen)),
    links: raw.links ?? [], cards: raw.cards ?? [], cardsById, branches: raw.branches ?? {},
    lineup: (meta.lineup ?? []).map((a) => ({ ...a, start_t: tOfClock(start, a.start), end_t: tOfClock(start, a.end) })),
    clock: (t) => clockAt(start, t),
    // Frame at minute t, clamped to the night: a stale or out-of-range minute (another replay's, NaN) never gives undefined.
    frameAt: (t) => frames[clampT(t, T)],
    horizons: FORECAST_HORIZONS,
    // Hotspot value of zone i at minute t (null: not scored); wait in minutes (null: none in the file).
    hotAt: (t, i) => hot[clampT(t, T)][i] ?? null,
    waitAt: (t, i) => (hasWait[i] ? num(frames[clampT(t, T)].wait?.[i]) : null),
  }
}

/**
 * What is known at minute t, never the future: alerts raised so far (with the outcomes revealed so far) and hotspots
 * started so far (warned before they started, or missed).
 */
export function tallyAt(replay, t) {
  const raised = replay.alerts.filter((a) => a.t <= t)
  const shown = (a) => a.reveal_t !== null && a.reveal_t !== undefined && a.reveal_t <= t
  const started = replay.hotspots.filter((h) => h.start_t <= t)
  return {
    alerts: raised.length,
    warned: raised.filter((a) => shown(a) && a.outcome_label?.kind === 'warned').length,
    false: raised.filter((a) => shown(a) && a.outcome_label?.kind === 'false').length,
    hotspots: started.length,
    hotWarned: started.filter((h) => !h.missed).length,
    missed: started.filter((h) => h.missed).length,
  }
}

export const activeAlerts = (replay, t) => replay.alerts.filter((a) => a.t <= t && t < a.end_t)
