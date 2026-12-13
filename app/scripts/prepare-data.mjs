// npm run prepare-data [-- --map-dir <folder>] [-- --csv-dir <folder>]
// 1. Copies map_clean.png, map_clean.svg, map_meta.json and map.svg (the dashboard's base map; map_clean.png is its
//    fallback) from the map folder to app/public/<MAP_DIR>/.
// 2. Converts zones.csv, nodes.csv, links.csv and buildings.csv to app/public/data/site.json: from contracts/ when it
//    holds all four (the project's source of truth), otherwise from the map folder. Prints where each file came from
//    and what changed in the zones since the previous site.json.
// 3. Converts contracts/kb.csv (or, if it does not exist, the table in hackstage-brain/solutionCrowdSpread.md)
//    to app/public/data/kb.json. "?" and "—" become null.
// 4. Rewrites app/public/replays/index.json. Deterministic: the same inputs give the same files.
import { copyFileSync, existsSync, mkdirSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { DATA_DIR, MAP_DIR, REPLAY_DIR } from '../src/config.js'
import { normType } from '../src/lib/matcher.js'
import { APP_DIR, PUBLIC_DIR, REPO_DIR, arg, mustExist, parseCsv, parseMarkdownTable, readText, writeJson } from './lib/io.mjs'
import { writeReplayIndex } from './lib/replay-index.mjs'

const MAP_SRC = resolve(REPO_DIR, arg('map-dir', 'hackstage-brain/05-Tech/nibiru-map'))
const CSV_FILES = ['zones.csv', 'nodes.csv', 'links.csv', 'buildings.csv']
const CONTRACTS = join(REPO_DIR, 'contracts')
const CSV_SRC = arg('csv-dir', null)
  ? resolve(REPO_DIR, arg('csv-dir', null))
  : CSV_FILES.every((f) => existsSync(join(CONTRACTS, f))) ? CONTRACTS : MAP_SRC
const KB_CSV = join(REPO_DIR, 'contracts', 'kb.csv')
const KB_MD = join(REPO_DIR, 'hackstage-brain', 'solutionCrowdSpread.md')
const MAP_FILES = ['map_clean.png', 'map_clean.svg', 'map_meta.json']
const MAP_OPTIONAL = ['map.svg'] // without it the dashboard draws map_clean.png
const NULLS = new Set(['', '?', '—', '–', '-', 'n/a'])

const rel = (p) => relative(REPO_DIR, p).replaceAll('\\', '/')
const r3 = (v) => Math.round(v * 1000) / 1000
const num = (v) => (v === '' || v === undefined ? null : Number(v))
const nul = (v) => (v === undefined || NULLS.has(String(v).trim().toLowerCase()) ? null : String(v).trim())
const ids = (v) => (v ? v.split(';').map((s) => s.trim()).filter(Boolean) : [])

function copyMap() {
  const out = join(PUBLIC_DIR, MAP_DIR)
  mkdirSync(out, { recursive: true })
  for (const f of MAP_FILES) {
    copyFileSync(mustExist(join(MAP_SRC, f)), join(out, f))
    console.log(`  ${rel(join(MAP_SRC, f))} → app/public/${MAP_DIR}/${f}`)
  }
  for (const f of MAP_OPTIONAL) {
    if (!existsSync(join(MAP_SRC, f))) { console.warn(`  WARNING: ${rel(join(MAP_SRC, f))} not found: the dashboard falls back to map_clean.png`); continue }
    copyFileSync(join(MAP_SRC, f), join(out, f))
    console.log(`  ${rel(join(MAP_SRC, f))} → app/public/${MAP_DIR}/${f}`)
  }
  const gitignore = join(REPO_DIR, '.gitignore')
  const ignored = existsSync(gitignore) && readText(gitignore).split(/\r?\n/).some((l) => l.trim().replace(/\/$/, '') === 'app/public/map')
  if (MAP_DIR === 'map' && ignored) console.warn('  WARNING: .gitignore still ignores app/public/map/: the map will not be committed.')
  if (MAP_DIR !== 'map' && !ignored) console.log("  note: .gitignore no longer ignores app/public/map/; MAP_DIR in src/config.js could go back to 'map'.")
  return JSON.parse(readText(join(out, 'map_meta.json')))
}

function linkPath(link, nodesById, paths) {
  const a = [nodesById[link.from].x_m, nodesById[link.from].y_m]
  const b = [nodesById[link.to].x_m, nodesById[link.to].y_m]
  const p = paths?.[link.id]
  if (!Array.isArray(p) || p.length < 2) return [a, b]
  const d = (u, v) => Math.hypot(u[0] - v[0], u[1] - v[1])
  return (d(p[0], a) <= d(p[0], b) ? p : [...p].reverse()).map(([x, y]) => [r3(x), r3(y)])
}

function buildSite(meta) {
  const read = (f) => {
    console.log(`  read ${rel(join(CSV_SRC, f))}`)
    return parseCsv(readText(mustExist(join(CSV_SRC, f))))
  }
  const nodes = read('nodes.csv').map((r) => ({ id: Number(r.node_id), name: r.name, kind: r.kind, x_m: r3(+r.x_m), y_m: r3(+r.y_m), zone_id: r.zone_id }))
  const nodesById = Object.fromEntries(nodes.map((n) => [n.id, n]))
  const links = read('links.csv').map((r) => ({
    id: r.link_id, from: Number(r.from_node), to: Number(r.to_node), length_m: r3(+r.length_m), width_m: r3(+r.width_m),
    kind: r.kind, gate_width_m: num(r.gate_width_m), zone_id: r.zone_id,
  }))
  for (const l of links) {
    if (!nodesById[l.from] || !nodesById[l.to]) throw new Error(`links.csv ${l.id}: unknown node`)
    l.path = linkPath(l, nodesById, meta.link_paths_m)
  }
  const zones = read('zones.csv').map((r) => ({
    id: r.zone_id, name: r.name, type: normType(r.type), area_m2: r3(+r.area_m2), amber_people: r3(+r.amber_people), red_people: r3(+r.red_people),
    x_m: r3(+r.x_m), y_m: r3(+r.y_m), polygon: JSON.parse(r.polygon), node_ids: ids(r.node_ids).map(Number), link_ids: ids(r.link_ids), neighbours: [],
  }))
  const zonesById = Object.fromEntries(zones.map((z) => [z.id, z]))
  // Zones are neighbours when one link touches both (its own zone or the zones of its two nodes).
  for (const l of links) {
    const touched = [...new Set([l.zone_id, nodesById[l.from].zone_id, nodesById[l.to].zone_id])].filter((z) => zonesById[z])
    for (const a of touched) for (const b of touched) if (a !== b && !zonesById[a].neighbours.includes(b)) zonesById[a].neighbours.push(b)
  }
  zones.forEach((z) => z.neighbours.sort())
  const buildings = read('buildings.csv').map((r) => ({
    id: r.building_id, name: r.name, move_class: Number(r.move_class), category: r.category, zone_id: r.zone_id,
    node_id: num(r.node_id), x_m: r3(+r.x_m), y_m: r3(+r.y_m), polygon: JSON.parse(r.polygon),
  }))
  return {
    label: 'SIMULATED',
    note: 'Our own simplified festival layout (synthetic scale), not the official © NIBIRU map.',
    source: rel(CSV_SRC),
    map_source: rel(MAP_SRC),
    map: { dir: MAP_DIR, file: meta.file, vector: meta.vector, width_m: meta.width_m, height_m: meta.height_m },
    classes: meta.classes,
    zones, nodes, links, buildings,
  }
}

function solutionFromRow(r) {
  const setup = nul(r.setup_min)
  const low = nul(r.pull_low)
  const high = nul(r.pull_high)
  const pull = 'pull' in r ? nul(r.pull) : low !== null && high !== null ? `${low}–${high}%` : low !== null || high !== null ? `${low ?? high}%` : null
  return {
    id: r.id, solution: nul(r.solution), trigger: nul(r.trigger),
    zone_types: (nul(r.zone_types) ?? '').split(',').map(normType).filter(Boolean),
    zone_types_text: nul(r.zone_types), alert_level: (nul(r.alert_level) ?? '').toLowerCase() || null,
    setup_min: setup !== null && Number.isFinite(Number(setup)) ? Number(setup) : null,
    cap: nul(r.cap), pull, risks: nul(r.risks), who_acts: nul(r.who_acts),
    twin_action: nul(r.twin_action), target_rule: nul(r.target_rule),
    duration_min: nul(r.duration_min) !== null && Number.isFinite(Number(r.duration_min)) ? Number(r.duration_min) : null,
  }
}

function buildKb() {
  if (existsSync(KB_CSV)) return { source: rel(KB_CSV), rows: parseCsv(readText(KB_CSV)) }
  console.log(`  ${rel(KB_CSV)} not found: reading the table in ${rel(KB_MD)}`)
  const md = parseMarkdownTable(readText(mustExist(KB_MD)), '## Solutions')
  const key = {
    'zone types': 'zone_types', 'alert level': 'alert_level', 'set-up min': 'setup_min', 'expected pull': 'pull', 'who acts': 'who_acts',
    'twin action': 'twin_action', 'target rule': 'target_rule', 'duration min': 'duration_min',
  }
  const rows = md.map((r) => Object.fromEntries(Object.entries(r).map(([k, v]) => [key[k.toLowerCase()] ?? k.toLowerCase(), v])))
  return { source: rel(KB_MD), rows }
}

/** What changed in the zones since the previous site.json: ids, names, types, and areas by more than 1%. */
function reportZoneChanges(prev, site) {
  if (!prev) return
  const a = Object.fromEntries(prev.zones.map((z) => [z.id, z]))
  const b = Object.fromEntries(site.zones.map((z) => [z.id, z]))
  const lines = []
  for (const id of Object.keys(a)) if (!b[id]) lines.push(`removed ${id} ${a[id].name}`)
  for (const id of Object.keys(b)) {
    if (!a[id]) { lines.push(`added ${id} ${b[id].name} (${b[id].type})`); continue }
    if (a[id].name !== b[id].name) lines.push(`${id} name: ${a[id].name} → ${b[id].name}`)
    if (a[id].type !== b[id].type) lines.push(`${id} type: ${a[id].type} → ${b[id].type}`)
    if (Math.abs(a[id].area_m2 - b[id].area_m2) > 0.01 * a[id].area_m2) lines.push(`${id} ${b[id].name} area: ${Math.round(a[id].area_m2)} → ${Math.round(b[id].area_m2)} m²`)
  }
  const count = (s) => `${s.zones.length}/${s.nodes.length}/${s.links.length}/${s.buildings.length}`
  console.log(`  compared with the previous site.json (zones/nodes/links/buildings ${count(prev)} → ${count(site)}): ${lines.length ? '' : 'no zone id, name, type or area change'}`)
  lines.forEach((l) => console.log(`    ${l}`))
}

console.log('prepare-data')
const meta = copyMap()
const sitePath = join(PUBLIC_DIR, DATA_DIR, 'site.json')
const prev = existsSync(sitePath) ? JSON.parse(readText(sitePath)) : null
const site = buildSite(meta)
writeJson(sitePath, site)
console.log(`  data/site.json: ${site.zones.length} zones, ${site.nodes.length} nodes, ${site.links.length} links, ${site.buildings.length} buildings (CSVs from ${site.source}, map from ${site.map_source})`)
reportZoneChanges(prev, site)

const kb = buildKb()
const solutions = kb.rows.map(solutionFromRow).filter((s) => s.id)
writeJson(join(PUBLIC_DIR, DATA_DIR, 'kb.json'), { label: 'Knowledge base of solutions', source: kb.source, solutions }, { pretty: true })
const unknownSetup = solutions.filter((s) => s.setup_min === null).length
console.log(`  data/kb.json: ${solutions.length} solutions (from ${kb.source}); set-up time unknown for ${unknownSetup}`)
// A zone type that no zone on the map has can never match an alert: say so (not fatal, the map may grow).
const mapTypes = new Set(site.zones.map((z) => normType(z.type)))
for (const s of solutions) {
  const missing = s.zone_types.filter((t) => !mapTypes.has(t))
  if (missing.length) console.warn(`  WARNING: ${s.id} lists zone type(s) not in zones.csv: ${missing.join(', ')} (it can never match there)`)
}

if (existsSync(join(PUBLIC_DIR, REPLAY_DIR))) writeReplayIndex()
console.log(`done (${rel(APP_DIR)})`)
