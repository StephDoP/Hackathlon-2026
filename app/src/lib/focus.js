// What the CROWD PILOT BRAIN points at: up to MAX_PICKS solutions for the zones that are crowding now (alerts and
// playbook windows), one per zone first, then more for the most urgent zone, so a single hotspot gets up to 3.
// Before the night's next hotspot it shows only the playbook's pick for it. Each pick is one node and one line.
// It only uses what a control room would know at this minute: current alerts, their cards, the playbook.
import { bySetupThenId, candidatesFor, normType, setupFit } from './matcher.js'
import { tOfClock } from './time.js'

export const MAX_PICKS = 3
const LEVEL_ORDER = { red: 0, amber: 1 }
const PLAYBOOK_LEAD_MIN = 30 // for a hotspot the playbook expects, solutions must be ready by then (the longest horizon)

/** Alerts in the order to act on them: red before amber, then the earliest ETA, then the highest P(amber), then the zone id. */
export const byAlertPriority = (a, b) =>
  (LEVEL_ORDER[a.level] ?? 2) - (LEVEL_ORDER[b.level] ?? 2)
  || (a.eta_t ?? a.t) - (b.eta_t ?? b.t)
  || (b.p_amber ?? 0) - (a.p_amber ?? 0)
  || String(a.zone_id).localeCompare(String(b.zone_id))

export const primaryAlert = (alerts) => [...alerts].sort(byAlertPriority)[0] ?? null

/** "Gate 1 · railway" → "Gate 1"; a very short first part keeps the rest ("WC · north" → "WC north"), so zones stay apart. */
export const zoneShort = (name) => {
  const [head, rest] = String(name ?? '').split(' · ')
  return head.length <= 3 && rest ? `${head} ${rest}` : head
}

/** Rows that fit a zone, a level and a warning time: the zone's own type first, then the shortest set-up. */
function matcherRows(kb, zonesById, zoneId, level, ahead) {
  const ownType = normType(zonesById[zoneId]?.type)
  const own = (s) => (s.zone_types ?? []).some((t) => normType(t) === ownType)
  return candidatesFor(kb, zonesById, { zoneId, level, minutesAhead: ahead })
    .filter((c) => c.setup === 'fits').map((c) => c.solution)
    .sort((a, b) => Number(own(b)) - Number(own(a)) || bySetupThenId(a, b))
}

/**
 * Ranked solutions for one hotspot zone, best first, each solution once:
 * the approved card's solution; the alert's card (ranked first by the roll-outs); the playbook's pick for the zone;
 * matcher rows at the hotspot's level; for a red hotspot, amber rows as support (they help while the firm measure acts).
 * The warning time is the one the alert was issued with, so the list doesn't change while the alert runs.
 */
function zoneCandidates(z, { replay, kb, kbById, zonesById, recs }) {
  const out = []
  const add = (kbId, basis, extra = {}) => { if (kbId && kbById[kbId] && !out.some((c) => c.kb_id === kbId)) out.push({ kb_id: kbId, basis, ...extra }) }
  const level = z.level ?? 'amber'
  // An alert without an ETA (minutes_ahead null) still gets candidates: its warning time counts as 30 min.
  const ahead = z.alert ? Math.max(0, z.alert.eta_t !== null && z.alert.eta_t !== undefined ? z.alert.eta_t - z.alert.t : z.alert.minutes_ahead ?? 30) : PLAYBOOK_LEAD_MIN
  if (z.approvedCard) add(z.approvedCard.solution?.kb_id, 'approved', { card_id: z.approvedCard.id, action_zone_name: z.approvedCard.solution?.zone_name ?? null })
  const card = z.alert?.card ? replay.cardsById?.[z.alert.card] : null
  if (card) add(card.solution?.kb_id, 'card', { card_id: card.id, action_zone_name: card.solution?.zone_name ?? null })
  for (const r of recs.filter((x) => x.zone_id === z.zone_id).sort((a, b) => a.rank - b.rank)) {
    const row = kbById[r.kb_id]
    const levelOk = row && (row.alert_level === level || (level === 'red' && row.alert_level === 'amber'))
    if (levelOk && (!z.alert || setupFit(row, ahead) !== 'too_long')) {
      add(r.kb_id, r.fallback ? 'matcher' : 'playbook', { rank: r.rank, action_zone_name: r.action_zone_name ?? null, tested: !r.fallback && r.tested_in_twin !== false })
    }
  }
  // With a real playbook (recommendations.json from scripts/build_playbook.py) only its plans are shown; the matcher's
  // rows are the fallback when there is no valid playbook (the recs are then computed by the rule-based fallback).
  if (recs.some((r) => !r.fallback)) return out
  for (const s of matcherRows(kb, zonesById, z.zone_id, level, ahead)) add(s.id, 'matcher')
  if (level === 'red') for (const s of matcherRows(kb, zonesById, z.zone_id, 'amber', ahead)) add(s.id, 'support')
  return out
}

/** Hotspot zones to act on, most urgent first (at most MAX_PICKS). */
function hotspotZones({ replay, minute, alertsNow, recs, approved, zoneName }) {
  const zones = []
  const card = approved?.card
  const approvedOn = card && minute >= card.t_min && minute < approved.until_t
  for (const a of [...alertsNow].sort(byAlertPriority)) {
    if (zones.some((z) => z.zone_id === a.zone_id)) continue
    zones.push({ zone_id: a.zone_id, level: a.level, alert: a, kind: 'alert', status: a.eta_t !== null && a.eta_t !== undefined && minute < a.eta_t ? 'forming' : 'now' })
  }
  if (approvedOn) {
    const z = zones.find((x) => x.zone_id === card.zone_id)
    if (z) Object.assign(z, { approvedCard: card, status: 'approved', level: card.level ?? z.level })
    else zones.push({ zone_id: card.zone_id, level: card.level ?? 'amber', alert: null, approvedCard: card, kind: 'approved', status: 'approved', eta_t: tOfClock(replay.start, card.eta_clock) })
    // Red first; the approved zone next (staff decided on it); then the alert order.
    zones.sort((a, b) => (LEVEL_ORDER[a.level] ?? 2) - (LEVEL_ORDER[b.level] ?? 2) || Number(Boolean(b.approvedCard)) - Number(Boolean(a.approvedCard)))
  }
  if (!zones.length) {
    const unscored = new Set(replay.zones.filter((z) => z.scored === false).map((z) => z.id)) // D-019: never a hotspot
    const windows = recs
      .filter((r) => r.kb_id && !unscored.has(r.zone_id))
      .map((r) => ({ r, s: tOfClock(replay.start, r.start_clock), e: tOfClock(replay.start, r.end_clock) }))
      .filter((x) => x.s !== null && x.e !== null)
    const now = windows.filter((x) => x.s <= minute && minute <= x.e).sort((a, b) => a.r.rank - b.r.rank)
    const next = windows.filter((x) => x.s > minute).sort((a, b) => a.s - b.s || a.r.rank - b.r.rank).slice(0, 1)
    for (const { r } of now.length ? now : next) {
      if (zones.some((z) => z.zone_id === r.zone_id)) continue
      zones.push({
        zone_id: r.zone_id, level: r.pattern?.level ?? 'amber', alert: null, kind: now.length ? 'window' : 'next', status: now.length ? 'window' : 'next',
        start_clock: r.start_clock, end_clock: r.end_clock, typical_start: r.pattern?.typical_start ?? null,
      })
    }
  }
  return zones.slice(0, MAX_PICKS).map((z) => ({ ...z, zone_name: zoneName(z.zone_id) }))
}

/**
 * Up to MAX_PICKS picks: [{ id, order, zone_id, zone_name, zone_short, level, status: 'approved' | 'forming' | 'now' | 'window' | 'next',
 * kind, eta_clock, alert_clock, start_clock, end_clock, typical_start, kb_id, basis, card_id, rank, action_zone_name, shared }].
 * Round 1 gives every zone its best solution not already shown (or shares one if it has nothing else); later rounds add
 * the next solutions zone by zone, most urgent first, until MAX_PICKS (1 when the only zone is the next expected one).
 */
export function focusPicks({ replay, minute, alertsNow, kb, kbById, zonesById, recs, approved = null }) {
  const zoneName = (id) => zonesById[id]?.name ?? replay.zones.find((z) => z.id === id)?.name ?? id
  const zones = hotspotZones({ replay, minute, alertsNow, recs, approved, zoneName })
  const limit = zones.length && zones.every((z) => z.kind === 'next') ? 1 : MAX_PICKS
  const lists = zones.map((z) => zoneCandidates(z, { replay, kb, kbById, zonesById, recs }))
  const used = new Set()
  const next = zones.map(() => 0)
  const picks = []
  const take = (k, c, shared = false) => {
    const z = zones[k]
    used.add(c.kb_id)
    picks.push({
      id: `${z.zone_id}:${c.kb_id}`, zone_id: z.zone_id, zone_name: z.zone_name, zone_short: zoneShort(z.zone_name), level: z.level ?? null,
      status: c.basis === 'approved' ? 'approved' : z.status, kind: z.kind,
      eta_clock: z.alert?.eta_clock ?? z.approvedCard?.eta_clock ?? null, alert_clock: z.alert ? replay.clock(z.alert.t) : z.approvedCard?.clock ?? null,
      start_clock: z.start_clock ?? null, end_clock: z.end_clock ?? null, typical_start: z.typical_start ?? null,
      kb_id: c.kb_id, basis: c.basis, card_id: c.card_id ?? null, rank: c.rank ?? null, action_zone_name: c.action_zone_name ?? null, shared,
      tested: c.tested ?? null,
    })
  }
  zones.forEach((_z, k) => {
    const list = lists[k]
    const i = list.findIndex((c) => !used.has(c.kb_id))
    if (i >= 0) { take(k, list[i]); next[k] = i + 1 } else if (list.length) { take(k, list[0], true); next[k] = list.length }
  })
  let added = true
  while (picks.length < limit && added) {
    added = false
    for (let k = 0; k < zones.length && picks.length < limit; k++) {
      const list = lists[k]
      while (next[k] < list.length && used.has(list[next[k]].kb_id)) next[k]++
      if (next[k] < list.length) { take(k, list[next[k]]); next[k]++; added = true }
    }
  }
  // Group by zone (most urgent zone first), so a zone's lines sit together on the core.
  const zoneOrder = zones.map((z) => z.zone_id)
  return picks
    .map((p, k) => ({ ...p, k }))
    .sort((a, b) => zoneOrder.indexOf(a.zone_id) - zoneOrder.indexOf(b.zone_id) || a.k - b.k)
    .map(({ k: _k, ...p }, order) => ({ ...p, order }))
}

const BASIS = {
  approved: (p) => `approved by staff (card ${p.card_id}), in action`,
  card: (p) => `best in the roll-outs for this alert (card ${p.card_id})`,
  playbook: (p) => (p.tested === false ? 'in the playbook for this zone; not tested in the twin yet' : 'tested in the playbook for this zone'),
  matcher: () => 'fits the zone, the level and the warning time; not tested',
  support: () => 'amber measure that helps while the red one acts; not tested',
}

/** "Central Stage · red at 23:45" */
export function pickWhen(p) {
  const lvl = p.level ?? 'amber'
  if (p.status === 'next') return `${p.zone_name} · ${lvl} expected about ${p.typical_start ?? p.start_clock}`
  if (p.status === 'window') return `${p.zone_name} · usually ${lvl} ${p.start_clock}–${p.end_clock}`
  return `${p.zone_name} · ${lvl} at ${p.eta_clock ?? '—'}`
}

/** One sentence: where, when, which solution and why. */
export function pickSentence(p) {
  const where = p.action_zone_name ? ` at ${p.action_zone_name}` : ''
  return `${pickWhen(p)}: ${p.kb_id}${where}, ${BASIS[p.basis]?.(p) ?? ''}.`
}
