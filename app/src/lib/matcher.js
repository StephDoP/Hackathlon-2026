// The plan's matcher rule (PLAN → Forecaster design → Matcher):
// a knowledge-base row is a candidate for an alert when its zone types include the type of the
// alert zone or of a neighbouring zone, its alert level is the alert's level, and
// setup_min ≤ minutes ahead − 5. Unknown set-up times ("?" in the knowledge base) cannot pass
// the last test; they are reported as 'unknown' so the UI can say so instead of hiding the row.
import { MATCHER_MARGIN_MIN } from '../config.js'

export const normType = (s) => String(s ?? '').trim().toLowerCase().replace(/[\s-]+/g, '_')

/** Types of a zone and of its neighbours. zonesById: id → { type, neighbours: [ids] }. */
export function typesAround(zonesById, zoneId) {
  const z = zonesById[zoneId]
  if (!z) return new Set()
  const out = new Set([normType(z.type)])
  for (const n of z.neighbours ?? []) if (zonesById[n]) out.add(normType(zonesById[n].type))
  return out
}

/** Zone-type and level test only (no timing). */
export function matchesZoneAndLevel(solution, zonesById, zoneId, level) {
  if (solution.alert_level !== level) return false
  const around = typesAround(zonesById, zoneId)
  return (solution.zone_types ?? []).some((t) => around.has(normType(t)))
}

/** 'fits' | 'too_long' | 'unknown' for the set-up rule. */
export function setupFit(solution, minutesAhead) {
  if (solution.setup_min === null || solution.setup_min === undefined) return 'unknown'
  return solution.setup_min <= minutesAhead - MATCHER_MARGIN_MIN ? 'fits' : 'too_long'
}

/** Candidates for one alert: [{ solution, setup }], zone type and level already matching. */
export function candidatesFor(kb, zonesById, { zoneId, level, minutesAhead }) {
  return kb
    .filter((s) => matchesZoneAndLevel(s, zonesById, zoneId, level))
    .map((s) => ({ solution: s, setup: setupFit(s, minutesAhead) }))
}

/** Shortest known set-up first, unknown set-up last, then by id (used by the rule-based fallback). */
export function bySetupThenId(a, b) {
  const sa = a.setup_min ?? Infinity
  const sb = b.setup_min ?? Infinity
  return sa - sb || String(a.id).localeCompare(String(b.id))
}
