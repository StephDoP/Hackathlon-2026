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

/** "✓ warned 12 min ahead", "✗ false alert", or null: the replay's outcome text for an alert, with a mark. */
export function outcomeLabel(a) {
  const o = typeof a?.outcome === 'string' ? a.outcome.trim() : ''
  if (!o) return null
  if (/false/i.test(o)) return { kind: 'false', text: `✗ ${o}` }
  if (/warn/i.test(o)) return { kind: 'warned', text: `✓ ${o}` }
  return { kind: 'other', text: o }
}

/**
 * meta.models → { n, vote, family, run, text } for the header line, or null. Accepts seeds as a count or a list,
 * and vote as a number (3), "3 of 5" or "3/5".
 */
export function describeModels(models, unseen) {
  if (!models || typeof models !== 'object') return null
  const seeds = Array.isArray(models.seeds) ? models.seeds.length : num(Number(models.seeds))
  const m = String(models.vote ?? '').match(/(\d+)\s*(?:of|\/)\s*(\d+)/)
  const vote = m ? Number(m[1]) : num(Number(models.vote))
  const n = seeds ?? (m ? Number(m[2]) : null)
  const family = typeof models.family === 'string' ? models.family : typeof models.model === 'string' ? models.model : 'LightGBM'
  const head = n ? `${n} ${family} model${n === 1 ? '' : 's'}` : `${family} models`
  const parts = [`Forecasts: ${head}${vote && n ? `, vote ${vote} of ${n}` : vote ? `, vote ${vote}` : ''}`]
  if (unseen) parts.push('never trained on this night')
  return { n, vote, family, run: models.run ?? null, text: parts.join(' · ') }
}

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
    const [cx, cy] = s ? [s.x_m, s.y_m] : centroid(z.polygon)
    return {
      ...z, i, x_m: cx, y_m: cy, neighbours: s?.neighbours ?? [], link_ids: s?.link_ids ?? null, amber_people: s?.amber_people ?? AMBER * z.area_m2,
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
      const ahead = a.minutes_ahead ?? card?.minutes_ahead ?? null
      const etaT = eta ? tOfClock(start, eta) : ahead !== null ? a.t + ahead : null
      return {
        ...a, card: cardId, level: a.level ?? card?.level ?? 'amber', eta_clock: eta ?? (etaT !== null ? clockAt(start, etaT) : null), eta_t: etaT,
        i: zoneIndex[a.zone_id], outcome_label: outcomeLabel(a),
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
    if (a.outcome_label && a.eta_t !== null) end = Math.max(end, a.eta_t + OUTCOME_SHOW_MIN)
    const next = alerts.find((b) => b.zone_id === a.zone_id && b.t > a.t)
    a.end_t = Math.max(a.t + 1, Math.min(end, next ? next.t : T))
  }

  let maxLink = []
  let maxZone = new Array(Z).fill(0)
  for (const f of frames) {
    maxZone = maxZone.map((v, i) => Math.max(v, f.people?.[i] ?? 0))
    maxLink = (f.link_people ?? []).map((v, l) => Math.max(v, maxLink[l] ?? 0))
  }

  return {
    file, raw, meta, start, frames, T, zones, zoneIndex, Z, cum, firstAmber, alerts, maxZone, maxLink, hot, hasLevel,
    unscored: zones.some((z) => !z.scored),
    // What the colours and the hotspot charts measure: the D-019 level (amber 4, red 5) or, in older replays, density.
    metric: hasLevel
      ? { key: 'level', name: 'hotspot level', legend: 'Hotspot level (D-019)', unit: '' }
      : { key: 'density', name: 'density', legend: 'Density, people/m²', unit: ' people/m²' },
    models: describeModels(meta.models, Boolean(meta.unseen)),
    links: raw.links ?? [], cards: raw.cards ?? [], cardsById, branches: raw.branches ?? {},
    lineup: (meta.lineup ?? []).map((a) => ({ ...a, start_t: tOfClock(start, a.start), end_t: tOfClock(start, a.end) })),
    clock: (t) => clockAt(start, t),
    // Frame at minute t, clamped to the night: a stale or out-of-range minute (another replay's, NaN) never gives undefined.
    frameAt: (t) => frames[clampT(t, T)],
    horizons: FORECAST_HORIZONS,
    // Hotspot value of zone i at minute t (null: not scored); wait in minutes (null: none in the file).
    hotAt: (t, i) => hot[clampT(t, T)][i] ?? null,
    waitAt: (t, i) => num(frames[clampT(t, T)].wait?.[i]),
  }
}

export const activeAlerts = (replay, t) => replay.alerts.filter((a) => a.t <= t && t < a.end_t)
