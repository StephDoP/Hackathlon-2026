// A toy crowd model for SAMPLE data only. It is not the twin (PedNStream, M2): it exists so the dashboard
// has a plausible, internally consistent night to show before the twin's nights arrive.
// One step per minute: gate queues, venue stocks that follow a logit choice (act pull, base need, size,
// crowding), people in transit spread over the walkways near the venues they leave and enter.
// Nothing here names a zone, node or solution id: gates, stages and solution effects are looked up in
// site.json and kb.json, so the generator follows the map when it changes.
// hotspotLevels() turns a run into a toy D-019 hotspot level per scored zone (stage areas are never hotspots):
// the highest of density, walk density on its links (with a bottleneck where a venue's approach link meets a surge)
// and a wait score (gate, food and toilet queues; amber at 15 min, red at 20 min). It is a stand-in for M1's rule,
// so the dashboard shows the D-019 layout before the twin's files arrive; the dashboard itself only reads level[].
import { clockToMin } from '../../src/lib/time.js'

export const NIGHT_MINUTES = 570 // 18:00 to 03:30
const START = 18 * 60
export const tOf = (clock) => (clockToMin(clock) - START + 1440) % 1440

// Sample assumptions (tuned so the sample night, seed 1, shows hotspots on the gates, a walkway, a food court and the WCs).
const BASE_BY_TYPE = { venue: 0.3, music_spot: 0.5, bar: 0.9, food: 0.9, toilets: -0.4, fun_sport: 0.7, shop: 0.3, safety: -3, other: 0 }
const ACT_PULL = 8.6
const CROWD = 0.55
const CROWD_CONVEX = 0.45
const PULL_UTILITY = 7
const GATE_SCAN_PER_M = 11.5 // people per minute per metre of gate width (sample assumption)
const ATTENDANCE = 40000

/** Stage roles of the generic line-up, matched by name first, then by type, then by size. */
const STAGE_ROLES = [
  { key: 'arena', label: 'Arena', name: /arena/ },
  { key: 'central', label: 'Central Stage', name: /central stage/ },
  { key: 'beraria', label: 'Berăria', name: /beraria/ },
  { key: 'fool', label: 'The Fool', name: /the fool/ },
  { key: 'spot', label: 'a music spot', type: 'music_spot' },
]

export const LINEUP_TEMPLATE = [
  ['arena', 'Opener A', '19:30', '20:30', 0.3], ['arena', 'Act B', '20:45', '21:45', 0.55], ['arena', 'Headliner A', '22:00', '23:30', 1.0],
  ['arena', 'Act C', '23:45', '01:00', 0.5], ['arena', 'Closing DJ A', '01:15', '03:00', 0.35],
  ['central', 'DJ D', '19:00', '20:30', 0.3], ['central', 'Act E', '20:30', '22:00', 0.45], ['central', 'Act F', '23:35', '00:50', 0.86], ['central', 'DJ G', '00:50', '02:30', 0.4],
  ['beraria', 'Band H', '20:00', '21:30', 0.35], ['beraria', 'Band I', '21:30', '22:45', 0.4], ['beraria', 'Band J', '00:00', '01:30', 0.55],
  ['fool', 'DJ K', '21:00', '23:00', 0.45], ['fool', 'DJ L', '23:00', '02:00', 0.56],
  ['spot', 'DJ M', '20:00', '22:00', 0.35], ['spot', 'DJ N', '22:00', '01:00', 0.5],
]

const plain = (s) => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

function resolveStages(stocks) {
  const candidates = stocks.filter(({ z }) => z.type === 'venue' || z.type === 'music_spot')
  if (!candidates.length) throw new Error('No stages: site.json has no venue or music_spot zone with a venue node, so the sample line-up has nowhere to play.')
  const used = new Set()
  const roles = {}
  for (const r of STAGE_ROLES) {
    const free = candidates.filter(({ z }) => !used.has(z.id))
    if (!free.length) break
    const pick = (r.name && free.find(({ z }) => r.name.test(plain(z.name))))
      ?? (r.type && free.find(({ z }) => z.type === r.type))
      ?? [...free].sort((a, b) => b.z.area_m2 - a.z.area_m2)[0]
    roles[r.key] = { zone_id: pick.z.id, name: pick.z.name, how: r.name?.test(plain(pick.z.name)) ? 'name' : r.type && pick.z.type === r.type ? 'type' : 'largest remaining' }
    used.add(pick.z.id)
  }
  return roles
}

function resolveGates(site, zIndex) {
  const gateNodes = site.nodes.filter((n) => n.kind === 'gate' || n.kind === 'entrance_outside')
  const byZone = new Map()
  for (const n of gateNodes) {
    if (byZone.has(n.zone_id) || zIndex[n.zone_id] === undefined) continue
    const li = site.links.findIndex((l) => l.kind === 'gate' && (l.from === n.id || l.to === n.id))
    const l = li >= 0 ? li : site.links.findIndex((x) => x.from === n.id || x.to === n.id)
    if (l < 0) continue
    const width = site.links[l].gate_width_m ?? site.links[l].width_m
    byZone.set(n.zone_id, { zone_id: n.zone_id, node: n.id, link: l, width })
  }
  const gates = [...byZone.values()]
  if (!gates.length) throw new Error('No gates: site.json has no node of kind "gate" or "entrance_outside" with a link.')
  const total = gates.reduce((a, g) => a + g.width, 0)
  gates.forEach((g) => { g.share = g.width / total; g.cap = GATE_SCAN_PER_M * g.width })
  return gates
}

/** Static structures derived from site.json. */
export function buildModel(site) {
  const zones = site.zones
  const zIndex = Object.fromEntries(zones.map((z, i) => [z.id, i]))
  const venues = zones.map((z, i) => ({ z, i })).filter(({ z }) => z.link_ids.length === 0 && z.node_ids.length > 0)
  const links = site.links
  const adj = new Map(site.nodes.map((n) => [n.id, []]))
  for (const l of links) { adj.get(l.from).push(l.to); adj.get(l.to).push(l.from) }
  const hopsFrom = (src) => {
    const d = new Map([[src, 0]])
    const q = [src]
    while (q.length) { const u = q.shift(); for (const v of adj.get(u)) if (!d.has(v)) { d.set(v, d.get(u) + 1); q.push(v) } }
    return d
  }
  const prox = venues.map(({ z }) => {
    const d = hopsFrom(z.node_ids[0])
    return links.map((l) => Math.exp(-Math.min(d.get(l.from) ?? 99, d.get(l.to) ?? 99) / 2.2))
  })
  const linkArea = links.map((l) => l.length_m * l.width_m)
  const totalLinkArea = linkArea.reduce((a, b) => a + b, 0)
  const linkZone = links.map((l) => zIndex[l.zone_id])
  const roles = resolveStages(venues)
  const gates = resolveGates(site, zIndex)
  const lineup = LINEUP_TEMPLATE.filter(([role]) => roles[role]).map(([role, act, s, e, impact]) => ({ zone_id: roles[role].zone_id, act, start: tOf(s), end: tOf(e), impact }))
  const types = new Set(venues.map(({ z }) => z.type))
  // The link that joins each venue to the walkway network: its approach, where arrival and leaving surges meet.
  const venueOfNode = new Map()
  venues.forEach(({ z }, k) => z.node_ids.forEach((n) => venueOfNode.set(n, k)))
  const approach = links.map((l) => venueOfNode.get(l.from) ?? venueOfNode.get(l.to) ?? -1)
  return { site, zones, zIndex, venues, links, prox, linkArea, totalLinkArea, linkZone, roles, gates, lineup, types, approach }
}

/** One randomised night from the template (the sample's equivalent of the plan's night schedule template). */
export function makeScenario(model, rng, { jitter = true } = {}) {
  const j = (k) => (jitter ? k : 0)
  const shift = () => Math.round(j(rng.normal() * 9) / 5) * 5
  const lineup = model.lineup.map((a) => {
    const d = shift()
    return { ...a, start: a.start + d, end: a.end + d, impact: +(a.impact * (1 + j(rng.normal() * 0.07))).toFixed(2) }
  })
  // Sets on one stage never overlap: a set that would start before the previous one ends moves later.
  const last = {}
  for (const a of lineup) {
    const prev = last[a.zone_id]
    if (prev && a.start < prev.end + 5) { const dur = a.end - a.start; a.start = prev.end + 5; a.end = a.start + dur }
    last[a.zone_id] = a
  }
  const capJitter = 1 + j(rng.normal() * 0.03)
  return {
    attendance: Math.round(ATTENDANCE * (1 + j(rng.normal() * 0.04))),
    arrivalPeak: tOf('21:45') + Math.round(j(rng.normal() * 12)),
    gateCap: Object.fromEntries(model.gates.map((g, k) => [g.zone_id, g.cap * (k === 0 ? capJitter : 1)])),
    lineup,
  }
}

function arrivalWeights(peak) {
  const g = (t, m, s) => Math.exp(-0.5 * ((t - m) / s) ** 2) / s
  const w = Array.from({ length: NIGHT_MINUTES }, (_, t) => (t > 420 ? 0 : 0.2 * g(t, 100, 55) + 0.62 * g(t, peak, 48) + 0.18 * g(t, 305, 40)))
  const s = w.reduce((a, b) => a + b, 0)
  return w.map((v) => v / s)
}

/** Share of the people inside who head for the gates each minute: a trickle after midnight, then the exit wave. */
function leaveRate(t) {
  if (t < 330) return 0
  if (t < 420) return 0.002
  return 0.002 + (0.034 * (t - 420)) / 150
}

function actPull(lineup, zoneId, t) {
  let best = 0
  for (const a of lineup) {
    if (a.zone_id !== zoneId) continue
    let r = 0
    if (t >= a.start - 20 && t < a.start) r = (t - (a.start - 20)) / 20
    else if (t >= a.start && t < a.end) r = 1
    else if (t >= a.end && t < a.end + 12) r = 1 - (t - a.end) / 12
    best = Math.max(best, a.impact * r)
  }
  return best
}

/** Time-of-night change by zone type: food at dinner time, attractions winding down late. */
function lateFactor(type, t) {
  if (type === 'food' || type === 'bar') return t > 90 && t < 270 ? 0.35 : 0
  if (type === 'fun_sport') return t > 300 ? -0.003 * (t - 300) : 0
  return 0
}

/**
 * Runs one night. intervention (optional): { kind: 'pull'|'hold'|'exits'|'stewards'|'delay', hot: zoneId,
 * to: zoneId, from_t, until_t, share, cap }.
 */
export function simulate(model, scenario, intervention = null) {
  const { zones, venues, links, prox, linkArea, totalLinkArea, linkZone, gates } = model
  const Z = zones.length
  const T = NIGHT_MINUTES
  const lineup = scenario.lineup.map((a) => ({ ...a }))
  const arrivals = arrivalWeights(scenario.arrivalPeak).map((w) => w * scenario.attendance)
  const queue = Object.fromEntries(gates.map((g) => [g.zone_id, 0]))
  const largest = venues.reduce((a, v) => (v.z.area_m2 > a.z.area_m2 ? v : a))
  const stock = venues.map((v) => (v === largest ? 1 : 0))
  let inside = 0
  let prevMoves = 0
  let held = null
  const people = []
  const queues = []
  const linkPeople = []
  const waits = []
  const active = (t) => intervention && t >= intervention.from_t && t < intervention.until_t
  // The venue a pull, hold, exits or delay acts on: the hotspot itself, or the venue behind a hotspot walkway (source).
  const src = intervention ? intervention.source ?? intervention.hot : null
  if (intervention?.kind === 'delay') {
    const next = lineup.filter((a) => a.zone_id === src && a.start >= intervention.from_t).sort((a, b) => a.start - b.start)[0]
    if (next) { next.start += 15; next.end += 15 }
  }
  for (let t = 0; t < T; t++) {
    // Gates: arrivals join the queue; the gate lets in up to its capacity per minute; leavers exit the same way.
    const served = {}
    const exitFlow = {}
    const gateWait = {}
    const leaving = inside * leaveRate(t)
    for (const g of gates) {
      let cap = scenario.gateCap[g.zone_id]
      if (active(t) && intervention.kind === 'stewards' && intervention.hot === g.zone_id) cap *= 1.35
      queue[g.zone_id] += arrivals[t] * g.share
      served[g.zone_id] = Math.min(queue[g.zone_id], cap)
      queue[g.zone_id] -= served[g.zone_id]
      exitFlow[g.zone_id] = leaving * g.share
      gateWait[g.zone_id] = { wait: queue[g.zone_id] / cap, cap }
    }
    inside += Object.values(served).reduce((a, b) => a + b, 0) - leaving

    // Venue targets from a logit choice.
    const prevDensity = stock.map((s, k) => s / venues[k].z.area_m2)
    const u = venues.map(({ z }, k) =>
      (BASE_BY_TYPE[z.type] ?? 0) + 0.5 * Math.log(z.area_m2 / 1000) + ACT_PULL * actPull(lineup, z.id, t) ** 1.5 + lateFactor(z.type, t)
      - CROWD * prevDensity[k] - CROWD_CONVEX * Math.max(0, prevDensity[k] - 3.5) ** 2)
    if (active(t) && intervention.kind === 'pull') {
      // Responders choose the action spot instead of the hotspot: a utility shift, smaller when a cap limits it.
      const k = venues.findIndex(({ z }) => z.id === src)
      const capFactor = intervention.cap ? Math.min(1, intervention.cap / (intervention.share * Math.max(1, stock[k]))) : 1
      if (k >= 0) u[k] -= PULL_UTILITY * intervention.share * capFactor
    }
    const m = Math.max(...u)
    const e = u.map((v) => Math.exp(v - m))
    const es = e.reduce((a, b) => a + b, 0)
    const transit = Math.min(0.35 * inside, 0.075 * inside + 3.2 * prevMoves)
    const pool = Math.max(0, inside - transit)
    const target = e.map((v) => (pool * v) / es)

    if (active(t)) applyIntervention({ ...intervention, hot: src }, target, stock, venues, () => held, (v) => { held = v })

    let moves = 0
    const delta = []
    for (let k = 0; k < stock.length; k++) {
      const a = target[k] < stock[k] ? 0.2 : 0.11
      const d = (target[k] - stock[k]) * a
      delta.push(d)
      stock[k] += d
      moves += Math.abs(d)
    }
    const sum = stock.reduce((a, b) => a + b, 0)
    if (sum > 0) for (let k = 0; k < stock.length; k++) stock[k] *= pool / sum
    prevMoves = moves / 2

    // Transit people on the walkways: a base share by link area plus the links near venues that change.
    const w = links.map((_, l) => {
      let near = 0
      for (let k = 0; k < venues.length; k++) near += Math.abs(delta[k]) * prox[k][l]
      return { base: linkArea[l] / totalLinkArea, near }
    })
    const nearSum = w.reduce((a, b) => a + b.near, 0) || 1
    const lp = w.map(({ base, near }) => transit * (0.45 * base + (0.55 * near) / nearSum))
    for (const g of gates) lp[g.link] += queue[g.zone_id] + served[g.zone_id] + exitFlow[g.zone_id]

    const zp = new Array(Z).fill(0)
    venues.forEach(({ i }, k) => { zp[i] = stock[k] })
    lp.forEach((p, l) => { if (linkZone[l] !== undefined) zp[linkZone[l]] += p })
    const zq = new Array(Z).fill(0)
    const zw = new Array(Z).fill(null)
    for (const g of gates) { zq[model.zIndex[g.zone_id]] = queue[g.zone_id]; zw[model.zIndex[g.zone_id]] = gateWait[g.zone_id] }
    waits.push(zw)
    people.push(zp)
    queues.push(zq)
    linkPeople.push(lp)
  }
  const density = people.map((row) => row.map((p, i) => p / zones[i].area_m2))
  return { people, queues, linkPeople, density, lineup, gateWaits: waits }
}

function applyIntervention(iv, target, stock, venues, getHeld, setHeld) {
  const k = venues.findIndex(({ z }) => z.id === iv.hot)
  if (k < 0) return
  const spread = (amount) => {
    const rest = target.reduce((a, b, j) => (j === k ? a : a + b), 0) || 1
    for (let j = 0; j < target.length; j++) if (j !== k) target[j] += (amount * target[j]) / rest
  }
  if (iv.kind === 'pull') {
    const to = venues.findIndex(({ z }) => z.id === iv.to)
    const moved = Math.min(iv.cap ?? Infinity, iv.share * target[k])
    target[k] -= moved
    if (to >= 0) target[to] += moved
  } else if (iv.kind === 'hold') {
    // Entry is held while the zone is near amber: its target cannot go above 97% of the amber count.
    if (getHeld() === null) setHeld(0.97 * venues[k].z.amber_people)
    const over = target[k] - getHeld()
    if (over > 0) { target[k] -= over; spread(over) }
  } else if (iv.kind === 'exits') {
    const out = target[k] * iv.share * 1.5
    target[k] -= out
    spread(out)
  }
}

export const SAMPLE_SETUP_MIN = 5
export const SAMPLE_DURATION_MIN = 40
const TWIN_ACTION_KIND = { pull: 'pull', info: 'pull', gate: 'hold', route: 'route', schedule: 'delay' }

/**
 * How a knowledge-base row acts in the toy model (the twin's version is twin/solutions.py): from its twin_action
 * column when kb.csv has one, otherwise from its wording. Pull solutions move people to a zone of one of the row's types.
 */
export function sampleActionOf(solution) {
  const text = plain(`${solution.solution} ${solution.trigger}`)
  // A gate row that adds lanes or width (S04) raises the gate's capacity, like stewards at a gate; other gate rows hold entry.
  const widens = solution.twin_action === 'gate' && /reserve lanes|widen|x 1\.5/.test(plain(`${solution.solution} ${solution.target_rule ?? ''}`))
  const kind = (widens ? 'stewards' : null) ?? TWIN_ACTION_KIND[solution.twin_action]
    ?? (/hold entry|close .*gate/.test(text) ? 'hold'
      : /exit/.test(text) ? 'exits'
        : /walkway|one-way/.test(text) ? 'route'
          : /steward/.test(text) ? 'stewards'
          : /delay|postpone|shift .*set/.test(text) ? 'delay'
            : 'pull')
  const to = new Set((solution.zone_types ?? []).flatMap((t) => (t === 'bar' ? ['bar', 'food'] : [t])).filter((t) => !['walkway', 'entrance', 'junction', 'exit'].includes(t)))
  if (kind === 'pull' && !to.size) to.add('food')
  const cap = Number((String(solution.cap ?? '').match(/\d+/) ?? [])[0]) || null
  return { kind, to: [...to], cap, info: solution.twin_action === 'info' || /info|push|app/.test(text) }
}

/** Intervention for `solution` against hotspot `hot`, approved at t0, acting after its set-up time for `duration` min. */
export function interventionFor(model, solution, hot, t0, densityRow, share, duration = SAMPLE_DURATION_MIN) {
  const a = sampleActionOf(solution)
  let to = null
  // A pull for a hotspot walkway acts on the biggest venue whose approach link is in it (fewer people leave at once).
  const isVenue = model.venues.some(({ z }) => z.id === hot)
  const behind = isVenue ? null : venueBehind(model, hot)
  if (a.kind === 'pull' && !isVenue && !behind) return null
  const source = a.kind === 'pull' ? behind ?? hot : hot
  if (a.kind === 'pull') {
    const options = model.venues.filter(({ z }) => z.id !== source && a.to.includes(z.type))
    options.sort((x, y) => densityRow[x.i] - densityRow[y.i] || x.z.id.localeCompare(y.z.id))
    to = options[0]?.z.id ?? null
    if (!to) return null
  }
  const setup = solution.setup_min ?? SAMPLE_SETUP_MIN
  return { kind: a.kind, hot, source, to, from_t: t0 + setup, until_t: t0 + setup + duration, share: a.info ? share * 0.6 : share, cap: a.cap }
}

/** The biggest venue whose approach link lies in zone `zoneId`, or null. */
export function venueBehind(model, zoneId) {
  let best = null
  model.links.forEach((l, li) => {
    const k = model.approach[li]
    if (k < 0 || l.zone_id !== zoneId) return
    if (!best || model.venues[k].z.area_m2 > best.z.area_m2) best = model.venues[k]
  })
  return best?.z.id ?? null
}

// ---------- toy D-019 hotspot level ----------

export const isStage = (z) => z.type === 'venue' || z.type === 'music_spot'
const AMBER_L = 4 // amber on the D-019 scale (plan: amber 4, red 5)
const V0 = 1.34 // free walking speed, m/s
const RHO_JAM = 6 // people/m²
const RHO_CAP = RHO_JAM / 2 // density at the walkway's capacity
const Q_MAX = (60 * V0 * RHO_JAM) / 4 // people per minute per metre of width
const SECTION_M = 40 // length of the approach section where a surge bunches up
const WAIT_AMBER_MIN = 15 // a 15-minute wait scores amber (4), 20 minutes red (5)
const waitScore = (w) => (w > 0 ? 1 + w / 5 : 0)
const FOOD_QUEUE_SHARE = 0.25 // share of the people at a food court who are queuing
const FOOD_M2_PER_SERVE = 45 // one served per minute per this many m² of food court
const WC_M2_PER_CUBICLE = 11
const WC_SERVICE_MIN = 2.2
const ROUTE_WIDTH = 1.15 // S03: one-way flow, effective width +15%
const HOLD_SHARE = 0.7 // S05 on a walkway: its entries metered to 70% of capacity, the rest wait upstream

/**
 * Toy D-019 level per minute and zone for a run (null for stage areas), the wait in minutes (null where the zone has
 * no queue), and the people above amber (how many would have to leave for the zone to be back at amber).
 * intervention: the same object simulate() got; 'route' and 'hold' on a walkway act on its approach links here.
 */
export function hotspotLevels(model, run, intervention = null) {
  const { zones, links, approach, venues, zIndex } = model
  const T = run.people.length
  const Z = zones.length
  const scored = zones.map((z) => !isStage(z))
  const linkLen = links.map((l) => l.length_m * l.width_m)
  const backlog = links.map(() => 0)
  // A gate's queue stands outside, on the queue walkway: it counts in the wait, not in the gate link's walk density.
  const gateOfLink = new Map(model.gates.map((g) => [g.link, zIndex[g.zone_id]]))
  const level = []
  const wait = []
  const excess = []
  for (let t = 0; t < T; t++) {
    const on = intervention && t >= intervention.from_t && t < intervention.until_t
    const walk = new Array(Z).fill(0)
    const walkExcess = new Array(Z).fill(0)
    links.forEach((l, li) => {
      const zi = zIndex[l.zone_id]
      if (zi === undefined) return
      const queued = gateOfLink.has(li) ? run.queues[t][gateOfLink.get(li)] : 0
      let rho = Math.min(RHO_JAM, Math.max(0, run.linkPeople[t][li] - queued) / linkLen[li])
      let ex = (rho - AMBER_L) * linkLen[li]
      const k = approach[li]
      if (k >= 0) {
        const vi = venues[k].i
        const flow = t ? Math.abs(run.people[t][vi] - run.people[t - 1][vi]) : 0
        const route = on && intervention.kind === 'route' && intervention.hot === l.zone_id
        const hold = on && intervention.kind === 'hold' && intervention.hot === l.zone_id
        const w = l.width_m * (route ? ROUTE_WIDTH : 1)
        const cap = Q_MAX * w * (hold ? HOLD_SHARE : 1)
        const demand = flow * (route ? 1 - intervention.share : 1) + backlog[li]
        const served = Math.min(demand, cap)
        backlog[li] = hold ? 0 : demand - served // held people wait upstream, inside the venue
        const area = Math.min(SECTION_M, l.length_m) * w
        const q = served / w
        let sec = (RHO_JAM / 2) * (1 - Math.sqrt(Math.max(0, 1 - q / Q_MAX)))
        if (backlog[li] > 0) sec = Math.min(RHO_JAM, RHO_CAP + backlog[li] / area)
        if (sec > rho) { rho = sec; ex = (sec - AMBER_L) * area }
      }
      if (rho > walk[zi]) { walk[zi] = rho; walkExcess[zi] = ex }
    })
    const lv = new Array(Z).fill(null)
    const wt = new Array(Z).fill(null)
    const exc = new Array(Z).fill(0)
    zones.forEach((z, i) => {
      if (!scored[i]) return
      const p = run.people[t][i]
      let w = null
      let waitEx = 0
      const g = run.gateWaits?.[t]?.[i]
      if (g) { w = g.wait; waitEx = run.queues[t][i] - g.cap * WAIT_AMBER_MIN }
      else if (z.type === 'food') { const mu = z.area_m2 / FOOD_M2_PER_SERVE; const queue = FOOD_QUEUE_SHARE * p; w = queue / mu; waitEx = queue - mu * WAIT_AMBER_MIN }
      else if (z.type === 'toilets') {
        const cubicles = Math.max(4, Math.round(z.area_m2 / WC_M2_PER_CUBICLE))
        const mu = cubicles / WC_SERVICE_MIN
        const queue = Math.max(0, p - cubicles)
        w = queue / mu
        waitEx = queue - mu * WAIT_AMBER_MIN
      }
      const d = (g ? p - run.queues[t][i] : p) / z.area_m2
      lv[i] = Math.max(d, walk[i], w === null ? 0 : waitScore(w))
      wt[i] = w
      exc[i] = Math.max(0, d * z.area_m2 - AMBER_L * z.area_m2, walkExcess[i], waitEx)
    })
    level.push(lv)
    wait.push(wt)
    excess.push(exc)
  }
  return { level, wait, excess, scored }
}

/** Seeded PRNG (mulberry32) with a normal draw. */
export function makeRng(seed) {
  let s = (Number(seed) >>> 0) || 1
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0
    let x = s
    x = Math.imul(x ^ (x >>> 15), x | 1)
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61)
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296
  }
  return {
    next,
    normal: () => {
      const u = Math.max(next(), 1e-12)
      return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * next())
    },
  }
}

/** Minute ranges where density ≥ level (an episode ends after 10 minutes below). */
export function episodes(series, level, gap = 10) {
  const out = []
  let cur = null
  series.forEach((d, t) => {
    if (d >= level) {
      if (cur && t - cur.end <= gap) cur.end = t
      else { cur = { start: t, end: t }; out.push(cur) }
    }
  })
  return out
}
