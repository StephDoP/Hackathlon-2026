// recommendations.json: validation, the fixed sentence template, and the rule-based fallback.
import { AMBER, FALLBACK_LEAD_MIN } from '../config.js'
import { bySetupThenId, matchesZoneAndLevel } from './matcher.js'
import { isClock } from './time.js'

const CLOCK_FIELDS = (r) => [r.start_clock, r.end_clock, r.pattern?.typical_start, r.pattern?.typical_end]
const int = (v) => (Number.isFinite(Number(v)) ? Math.round(Number(v)) : null)

/**
 * Keeps items whose kb_id and zone_id exist and whose clocks are HH:MM, then renumbers ranks 1, 2, 3…
 * Returns { ok, recs, dropped, meta, reason }.
 */
export function validateRecommendations(json, kbById, zonesById) {
  if (!json || typeof json !== 'object' || json.__error) return { ok: false, recs: [], dropped: 0, reason: json?.__error ?? 'missing' }
  if (!Array.isArray(json.recommendations)) return { ok: false, recs: [], dropped: 0, reason: 'no "recommendations" list' }
  const kept = []
  json.recommendations.forEach((r, order) => {
    if (!r || !kbById[r.kb_id] || !zonesById[r.zone_id]) return
    if (!isClock(r.start_clock) || !isClock(r.end_clock)) return
    if (CLOCK_FIELDS(r).some((c) => c !== undefined && c !== null && !isClock(c))) return
    const action = r.action_zone_id && zonesById[r.action_zone_id] ? r.action_zone_id : null
    kept.push({
      ...r, order,
      zone_name: r.zone_name || zonesById[r.zone_id].name,
      action_zone_id: action,
      action_zone_name: action ? r.action_zone_name || zonesById[action].name : null,
    })
  })
  kept.sort((a, b) => (int(a.rank) ?? Infinity) - (int(b.rank) ?? Infinity) || a.order - b.order)
  const recs = kept.map((r, k) => ({ ...r, rank: k + 1 }))
  const meta = {
    label: json.label ?? 'SIMULATED',
    source: json.source ?? null,
    sample: json.source === 'sample',
    generated_at: json.generated_at ?? null,
    nights_analysed: int(json.nights_analysed),
    rollouts: recs.reduce((a, r) => a + (testedInTwin(r) ? int(r.effect?.rollouts) ?? 0 : 0), 0),
    summary: typeof json.summary === 'string' ? json.summary : null,
  }
  return { ok: recs.length > 0, recs, dropped: json.recommendations.length - recs.length, meta, reason: recs.length ? null : 'no valid recommendation' }
}

const pct = (v) => `${v >= 0 ? '−' : '+'}${Math.abs(Math.round(v))}%`

/** First half of the sentence: the recurring pattern ("In 78 of 100 nights Central Stage passed amber 22:20–22:50."). */
export function patternSentence(r) {
  if (r.fallback) return `Tonight ${r.zone_name} first reached amber at ${r.first_amber_clock} (${r.minutes_above} min above amber in total).`
  const p = r.pattern ?? {}
  if (int(p.nights_with_hotspot) !== null && int(p.nights_total) && p.typical_start && p.typical_end) {
    return `In ${p.nights_with_hotspot} of ${p.nights_total} nights ${r.zone_name} passed ${p.level ?? 'amber'} ${p.typical_start}–${p.typical_end}.`
  }
  return ''
}

/** The recommendation's main reasons ("Main reasons: the Arena set ends at 23:30; arrivals peak."), or ''. */
export function reasonsSentence(r) {
  const rs = Array.isArray(r.pattern?.main_reasons) ? r.pattern.main_reasons.map((x) => String(x).trim().replace(/\.$/, '')).filter(Boolean) : []
  return rs.length ? `Main reasons: ${rs.join('; ')}.` : ''
}

/** false when the file says the recommendation was not tested in the twin (tested_in_twin: false) or it is rule-based. */
export const testedInTwin = (r) => !r.fallback && r.tested_in_twin !== false

/** Second half: what to do and the tested effect ("S01 at Piațeta from 22:05: −64% people-minutes above amber, …"). */
export function actionSentence(r) {
  if (r.fallback) return r.kb_id ? `${r.kb_id} from ${r.start_clock}: rule-based, not tested in the twin.` : 'No amber solution in the knowledge base matches this zone.'
  const e = r.effect ?? {}
  const head = `${r.kb_id}${r.action_zone_name ? ` at ${r.action_zone_name}` : ''} from ${r.start_clock}`
  if (!testedInTwin(r)) return `${head}: not tested in the twin yet.`
  const eff = []
  if (Number.isFinite(e.reduction_pct)) eff.push(`${pct(e.reduction_pct)} people-minutes above amber`)
  if (int(e.success_nights) !== null && int(e.test_nights)) eff.push(`worked in ${e.success_nights} of ${e.test_nights} test nights`)
  if (int(e.new_hotspot_nights) !== null && int(e.test_nights)) {
    eff.push(e.new_hotspot_nights === 0 ? `no new hotspot in ${e.test_nights} test nights` : `a new hotspot in ${e.new_hotspot_nights} of ${e.test_nights}`)
  }
  return eff.length ? `${head}: ${eff.join(', ')}.` : `${head}.`
}

/** The one sentence per recommendation, built only from fields in the file. */
export const recommendationSentence = (r) => [patternSentence(r), reasonsSentence(r), actionSentence(r)].filter(Boolean).join(' ')

/** Disclosure for the Solutions footer. info: { mode: 'file' | 'fallback', meta }. */
export function recDisclosure(info) {
  if (info.mode === 'fallback') return 'CROWD PILOT BRAIN · Rule-based, current night only, not tested in the twin'
  const m = info.meta
  if (m.sample) return 'CROWD PILOT BRAIN · SAMPLE · SIMULATED · sample generator, not the twin'
  if (m.source === 'twin_playbook') return `CROWD PILOT BRAIN · computed from ${m.nights_analysed ?? '—'} simulated nights · SIMULATED`
  return `CROWD PILOT BRAIN · computed from ${m.nights_analysed ?? '—'} simulated nights and ${m.rollouts} twin tests · SIMULATED`
}

/** Summary shown as the core's tooltip. */
export function recSummary(info) {
  if (info.mode !== 'fallback') return info.meta.summary ?? ''
  const why = info.reason?.startsWith('missing') ? 'is missing' : `is not usable (${info.reason})`
  return `Rule-based, current night only, not tested in the twin. recommendations.json ${why}, so these are the 3 zones with the most minutes above amber tonight, `
    + `each with the matching amber solution with the shortest set-up time, scheduled ${FALLBACK_LEAD_MIN} min before the zone first reached amber.`
}

/** "worked in 9 of 10 test nights", or null when the file has no test numbers. */
export function successText(r) {
  if (!testedInTwin(r)) return null
  const e = r.effect ?? {}
  return int(e.success_nights) !== null && int(e.test_nights) ? `worked in ${e.success_nights} of ${e.test_nights} test nights` : null
}

/**
 * Fallback when recommendations.json is missing or invalid, from the current replay only: for each of the 3 zones
 * with the most minutes above amber, the matching amber solution with the shortest set-up time,
 * scheduled 15 minutes before the zone first reached amber.
 */
export function fallbackRecommendations(replay, kb, zonesById) {
  const last = replay.cum[replay.T - 1]
  const ranked = replay.zones
    .filter((z) => z.scored)
    .map((z) => ({ z, minutes: last[z.i] }))
    .filter((x) => x.minutes > 0)
    .sort((a, b) => b.minutes - a.minutes || a.z.id.localeCompare(b.z.id))
    .slice(0, 3)
  return ranked.map(({ z, minutes }, k) => {
    const zones = zonesById[z.id] ? zonesById : { ...zonesById, [z.id]: z }
    const sol = kb.filter((s) => matchesZoneAndLevel(s, zones, z.id, 'amber')).sort(bySetupThenId)[0] ?? null
    const first = replay.firstAmber[z.i]
    let end = first
    let below = 0
    for (let t = first; t < replay.T; t++) {
      below = (replay.hot[t][z.i] ?? 0) < AMBER ? below + 1 : 0
      if (below >= 10) break
      if (!below) end = t
    }
    return {
      rank: k + 1, fallback: true, kb_id: sol?.id ?? null, zone_id: z.id, zone_name: z.name,
      start_clock: replay.clock(Math.max(0, first - FALLBACK_LEAD_MIN)), end_clock: replay.clock(end),
      first_amber_clock: replay.clock(first), minutes_above: minutes, setup_min: sol?.setup_min ?? null,
    }
  })
}
