// Turns a replay file (PLAN → Reference → Contracts → Replay) into indexes the views share.
import { AMBER, FORECAST_HORIZONS } from '../config.js'
import { clockAt, tOfClock } from './time.js'

function centroid(poly) {
  let x = 0
  let y = 0
  for (const [px, py] of poly) { x += px; y += py }
  return [x / poly.length, y / poly.length]
}

/** fc of zone i at frame f: [d10, lo10, hi10, d20, lo20, hi20, d30, lo30, hi30, p_amber] or null. */
export function fcOf(frame, i, nZones) {
  const fc = frame?.fc
  if (!fc || !fc.length) return null
  if (Array.isArray(fc[0])) return fc[i]?.length >= 10 ? fc[i] : null
  return fc.length >= nZones * 10 ? fc.slice(i * 10, i * 10 + 10) : null
}

export function prepareReplay(raw, site, file) {
  const meta = raw.meta ?? {}
  const start = meta.start_clock ?? '18:00'
  const frames = raw.frames ?? []
  const T = frames.length
  if (!T) throw new Error(`${file}: no frames`)
  const siteZones = Object.fromEntries((site?.zones ?? []).map((z) => [z.id, z]))
  const zones = (raw.zones ?? []).map((z, i) => {
    const s = siteZones[z.id]
    const [cx, cy] = s ? [s.x_m, s.y_m] : centroid(z.polygon)
    return { ...z, i, x_m: cx, y_m: cy, neighbours: s?.neighbours ?? [], link_ids: s?.link_ids ?? null, amber_people: s?.amber_people ?? AMBER * z.area_m2 }
  })
  const zoneIndex = Object.fromEntries(zones.map((z) => [z.id, z.i]))
  const Z = zones.length

  // Minutes at or above amber so far, per zone: cum[t][i] counts frames 0..t.
  const cum = []
  let run = new Array(Z).fill(0)
  for (let t = 0; t < T; t++) {
    run = run.map((v, i) => v + ((frames[t].density?.[i] ?? 0) >= AMBER ? 1 : 0))
    cum.push(run)
  }
  const firstAmber = zones.map((_z, i) => frames.findIndex((f) => (f.density?.[i] ?? 0) >= AMBER))

  const cardsById = Object.fromEntries((raw.cards ?? []).map((c) => [c.id, c]))
  const alerts = (raw.alerts ?? [])
    .map((a) => {
      const cardId = typeof a.card === 'string' ? a.card : a.card?.id ?? null
      const card = cardId ? cardsById[cardId] : null
      const eta = a.eta_clock ?? card?.eta_clock ?? null
      const ahead = a.minutes_ahead ?? card?.minutes_ahead ?? null
      const etaT = eta ? tOfClock(start, eta) : ahead !== null ? a.t + ahead : null
      return { ...a, card: cardId, level: a.level ?? card?.level ?? 'amber', eta_clock: eta ?? (etaT !== null ? clockAt(start, etaT) : null), eta_t: etaT, i: zoneIndex[a.zone_id] }
    })
    .filter((a) => a.i !== undefined)
    .sort((a, b) => a.t - b.t)
  // An alert lasts until the zone has been below amber for 10 minutes after its ETA, or until the next alert for the zone.
  for (const a of alerts) {
    const from = Math.max(a.t, a.eta_t ?? a.t)
    let end = T
    let below = 0
    for (let t = from; t < T; t++) {
      below = (frames[t].density?.[a.i] ?? 0) < AMBER ? below + 1 : 0
      if (below >= 10) { end = t - 9; break }
    }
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
    file, raw, meta, start, frames, T, zones, zoneIndex, Z, cum, firstAmber, alerts, maxZone, maxLink,
    links: raw.links ?? [], cards: raw.cards ?? [], cardsById, branches: raw.branches ?? {},
    lineup: (meta.lineup ?? []).map((a) => ({ ...a, start_t: tOfClock(start, a.start), end_t: tOfClock(start, a.end) })),
    clock: (t) => clockAt(start, t),
    // Frame at minute t, clamped to the night: a stale or out-of-range minute (another replay's, NaN) never gives undefined.
    frameAt: (t) => frames[Number.isFinite(t) ? Math.max(0, Math.min(T - 1, Math.floor(t))) : 0],
    horizons: FORECAST_HORIZONS,
  }
}

export const activeAlerts = (replay, t) => replay.alerts.filter((a) => a.t <= t && t < a.end_t)
