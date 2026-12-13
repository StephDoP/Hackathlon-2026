// Moving dots: about one dot per PEOPLE_PER_DOT people, from stable pools, in three kinds (the playground's logic):
// - crowd: zones without walkway links (stages, bars, toilets, attractions) get dots scattered inside their polygon;
// - walk: walkway and entrance zones are drawn through their links: dots move along each link's path, slower when crowded;
// - queue: a gate's queue (frames[].queue of its zone) grows as a blob outside the gate, nearest places first.
// Slot k of a pool is shown when k < count, so the same dots stay as counts rise and fall.
import { PEOPLE_PER_DOT } from '../config.js'

const K_JAM = 6 // people/m², PedNStream's jam density

function rng(seed) {
  let s = seed >>> 0 || 1
  return () => {
    s = (s + 0x6d2b79f5) >>> 0
    let x = Math.imul(s ^ (s >>> 15), s | 1)
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61)
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296
  }
}

function inside(poly, x, y) {
  let hit = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]
    const [xj, yj] = poly[j]
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit
  }
  return hit
}

function scatter(poly, n, rand) {
  const xs = poly.map((p) => p[0])
  const ys = poly.map((p) => p[1])
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)]
  const out = new Float32Array(n * 3)
  for (let k = 0, tries = 0; k < n && tries < n * 200; tries++) {
    const x = x0 + rand() * (x1 - x0)
    const y = y0 + rand() * (y1 - y0)
    if (!inside(poly, x, y)) continue
    out[k * 3] = x
    out[k * 3 + 1] = y
    out[k * 3 + 2] = rand() * Math.PI * 2
    k++
  }
  return out
}

function polyline(path) {
  const cum = [0]
  for (let i = 1; i < path.length; i++) cum.push(cum[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
  return { path, cum, length: Math.max(cum.at(-1), 1e-6) }
}

/** Places outside a gate for its queue, nearest first (a sunflower blob in front of the gate, away from the site). */
function queuePoints(gate, n) {
  const pts = new Float32Array(n * 3)
  const golden = Math.PI * (3 - Math.sqrt(5))
  const [ux, uy] = gate.out
  const cx = gate.x + ux * 6
  const cy = gate.y + uy * 6
  let k = 0
  for (let j = 0; k < n && j < n * 4 + 40; j++) {
    const r = 1.5 * Math.sqrt(j + 0.5)
    const x = cx + r * Math.cos(j * golden)
    const y = cy + r * Math.sin(j * golden)
    if ((x - gate.x) * ux + (y - gate.y) * uy <= 1.5) continue
    pts[k * 3] = x
    pts[k * 3 + 1] = y
    pts[k * 3 + 2] = j * 0.7
    k++
  }
  return pts.subarray(0, k * 3)
}

/** Gate zone id → { x, y, out: unit vector away from the site }, from site.json's gate nodes and their links. */
function gatesOf(site) {
  const nodes = Object.fromEntries((site?.nodes ?? []).map((n) => [n.id, n]))
  const out = {}
  for (const n of site?.nodes ?? []) {
    if (n.kind !== 'gate' || !n.zone_id) continue
    const l = (site.links ?? []).find((x) => x.from === n.id || x.to === n.id)
    const o = l && nodes[l.from === n.id ? l.to : l.from]
    if (!o) continue
    const dx = n.x_m - o.x_m
    const dy = n.y_m - o.y_m
    const d = Math.hypot(dx, dy) || 1
    out[n.zone_id] = { x: n.x_m, y: n.y_m, out: [dx / d, dy / d] }
  }
  return out
}

const pool = (cap) => ({ positions: new Float32Array(Math.max(1, cap) * 2), count: 0 })

export class DotField {
  constructor(replay, site) {
    const rand = rng(20260718)
    const siteLinks = Object.fromEntries((site?.links ?? []).map((l) => [l.id, l]))
    this.replay = replay
    // Crowd pools: only zones that have no links (their people are not on the walkway network).
    this.zones = replay.zones
      .filter((z) => !(z.link_ids && z.link_ids.length) && z.polygon)
      .map((z) => {
        const cap = Math.ceil((replay.maxZone[z.i] ?? 0) / PEOPLE_PER_DOT) + 1
        return { i: z.i, cap, pts: scatter(z.polygon, cap, rand) }
      })
    // Queue pools: gate zones with a queue at some minute.
    const gates = gatesOf(site)
    this.queues = replay.zones
      .filter((z) => gates[z.id])
      .map((z) => {
        const max = replay.frames.reduce((m, f) => Math.max(m, f.queue?.[z.i] ?? 0), 0)
        const pts = queuePoints(gates[z.id], Math.ceil(max / PEOPLE_PER_DOT) + 1)
        return { i: z.i, cap: pts.length / 3, pts }
      })
      .filter((q) => q.cap > 0)
    this.links = replay.links.map((l, li) => {
      const s = siteLinks[l.id]
      const pl = polyline(s?.path ?? [l.from, l.to])
      const width = s?.width_m ?? l.width_m ?? 4
      const cap = Math.ceil((replay.maxLink[li] ?? 0) / PEOPLE_PER_DOT) + 1
      const slots = new Float32Array(cap * 4)
      for (let k = 0; k < cap; k++) {
        slots[k * 4] = rand() * pl.length // start offset
        slots[k * 4 + 1] = (rand() * 2 - 1) * 0.42 * width // lateral offset
        slots[k * 4 + 2] = rand() < 0.5 ? 1 : -1 // direction
        slots[k * 4 + 3] = 0.8 + rand() * 0.4 // speed factor
      }
      return { li, pl, width, cap, slots, phase: 0 }
    })
    const sum = (xs) => xs.reduce((a, x) => a + x.cap, 0)
    this.crowd = pool(sum(this.zones))
    this.queue = pool(sum(this.queues))
    this.walk = pool(sum(this.links))
    this.count = 0
  }

  /** tf: fractional minute; dt: real seconds since the last call; pace: visual walking speed multiplier (0 when paused). */
  update(tf, dt, pace, wobbleTime) {
    const { frames, T } = this.replay
    const t0 = Math.max(0, Math.min(T - 1, Math.floor(tf)))
    const t1 = Math.min(T - 1, t0 + 1)
    const a = tf - t0
    const f0 = frames[t0]
    const f1 = frames[t1]
    const scatterPool = (pools, key, out) => {
      const pos = out.positions
      let n = 0
      for (const z of pools) {
        const people = (f0[key]?.[z.i] ?? 0) * (1 - a) + (f1[key]?.[z.i] ?? 0) * a
        const c = Math.min(z.cap, Math.round(people / PEOPLE_PER_DOT))
        for (let k = 0; k < c; k++) {
          const ph = z.pts[k * 3 + 2]
          pos[n * 2] = z.pts[k * 3] + 0.5 * Math.sin(wobbleTime * 0.9 + ph)
          pos[n * 2 + 1] = z.pts[k * 3 + 1] + 0.5 * Math.cos(wobbleTime * 0.7 + ph * 1.3)
          n++
        }
      }
      out.count = n
    }
    scatterPool(this.zones, 'people', this.crowd)
    scatterPool(this.queues, 'queue', this.queue)
    const pos = this.walk.positions
    let n = 0
    for (const l of this.links) {
      const people = (f0.link_people?.[l.li] ?? 0) * (1 - a) + (f1.link_people?.[l.li] ?? 0) * a
      const c = Math.min(l.cap, Math.round(people / PEOPLE_PER_DOT))
      const k = people / (l.pl.length * l.width)
      l.phase += dt * pace * Math.max(0.06, 1 - k / K_JAM)
      const { path, cum, length } = l.pl
      for (let s = 0; s < c; s++) {
        let d = (l.slots[s * 4] + l.slots[s * 4 + 2] * l.slots[s * 4 + 3] * l.phase) % length
        if (d < 0) d += length
        let j = 1
        while (j < cum.length - 1 && cum[j] < d) j++
        const seg = cum[j] - cum[j - 1] || 1e-6
        const u = (d - cum[j - 1]) / seg
        const [x0, y0] = path[j - 1]
        const [x1, y1] = path[j]
        const nx = -(y1 - y0) / seg
        const ny = (x1 - x0) / seg
        const lat = l.slots[s * 4 + 1]
        pos[n * 2] = x0 + (x1 - x0) * u + nx * lat
        pos[n * 2 + 1] = y0 + (y1 - y0) * u + ny * lat
        n++
      }
    }
    this.walk.count = n
    this.count = this.crowd.count + this.queue.count + n
    return this.count
  }
}
