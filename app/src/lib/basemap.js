// The map under the crowd: the team's map.svg (hackstage-brain/05-Tech/nibiru-map/map.svg, copied to
// app/public/<MAP_DIR>/ by `npm run prepare-data`), drawn in its own metre frame. Its viewBox (-16.5 -24 864 486) shares
// the origin of map_clean (0,0 = top left, x right, y down, metres), so zones, dots and alert rings sit on its walkways.
// Night copy, ported from the playground (app/playground/playground.js, DARK_SVG and darkSvg()): only the map's light
// neutrals change (background, walkways, areas, ground labels); shapes, building class colours and labels on buildings
// stay. The SVG's own legend is removed (the dashboard has its legend) and the picture is cropped to the site.
// It is rasterised once, at MAP_PX_PER_M pixels per metre, so it stays sharp on a full screen.
// If map.svg is missing or does not draw, map_clean.png is used, as before. Offline: both come from app/public/.
import { MAP_DIR } from '../config.js'
import { loadImage } from './data.js'

const BASE = import.meta.env.BASE_URL
const MAP_PX_PER_M = 7 // about 4600 × 3400 px for the site: sharper than map_clean.png (5.3 px/m)
const MAX_PX = 8192
const SITE_MARGIN_M = 20 // kept right of the site's edge when the legend area is cropped away

// Night palette (CROWD PILOT × NIBIRU): near-black page, deep night-purple ground, mauve walkways, pink stage labels.
export const NIGHT_SVG = {
  fill: { '#FFFFFF': '#050307', '#E2E8F0': '#2c2230', '#EDF2FF': '#1d1323', '#E3F8F3': '#17141b', '#F6F8FC': '#0f0a12' },
  stroke: {
    '#334155': '#050307', '#9CB0D7': '#5b3f5f', '#7DBFAF': '#4a4152', '#CAD4E4': '#2f2434', '#D5DDEA': '#2f2434', '#C5D0DF': '#3e3044',
  },
  // Ground labels only: a label on a building keeps its colour.
  text: {
    '#101828': '#f4ecf2', '#495D78': '#b9adba', '#334155': '#cdc1ce', '#2344A2': '#ffa0d1', '#0E594E': '#d8ccda', '#354D88': '#f0c6dd',
    '#526A9E': '#c9b4c6',
  },
  site: { fill: '#110b14', stroke: '#826989' },
}

const svgPoints = (s) => s.trim().split(/\s+/).map((p) => p.split(',').map(Number))

function inPoly(x, y, p) {
  let hit = false
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [xi, yi] = p[i]
    const [xj, yj] = p[j]
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit
  }
  return hit
}

/**
 * The night copy of map.svg, cropped to the site (meta: map_meta.json): { svg, box: [x, y, width, height] in metres,
 * px: [width, height] }. Throws when the text is not an SVG with a viewBox.
 */
export function nightSvg(text, meta, D = NIGHT_SVG) {
  const doc = new DOMParser().parseFromString(text, 'image/svg+xml')
  const root = doc.documentElement
  if (doc.querySelector('parsererror') || root.nodeName !== 'svg') throw new Error('map.svg does not parse')
  const vb = (root.getAttribute('viewBox') ?? '').trim().split(/[\s,]+/).map(Number)
  if (vb.length !== 4 || vb.some((v) => !Number.isFinite(v))) throw new Error('map.svg has no viewBox')
  const swap = (el, attr, table) => {
    const c = table[(el.getAttribute(attr) || '').toUpperCase()]
    if (c) el.setAttribute(attr, c)
  }
  const solid = [] // polygons that keep a class colour: their labels keep theirs too
  for (const el of doc.querySelectorAll('rect, polygon, line')) {
    const fill = (el.getAttribute('fill') || '').toUpperCase()
    if (el.tagName === 'polygon' && fill.startsWith('#') && !D.fill[fill]) solid.push(svgPoints(el.getAttribute('points')))
    swap(el, 'fill', D.fill)
    swap(el, 'stroke', D.stroke)
  }
  const site = doc.querySelector('#site-boundary polygon')
  if (site) { site.setAttribute('fill', D.site.fill); site.setAttribute('stroke', D.site.stroke) }
  for (const t of doc.querySelectorAll('text')) { // (x, y) is the label's centre
    const x = +t.getAttribute('x')
    const y = +t.getAttribute('y')
    if (!solid.some((p) => inPoly(x, y, p))) swap(t, 'fill', D.text)
  }
  doc.querySelector('#legend')?.remove()
  // Crop to the site (the legend sat right of it), keeping the viewBox origin so metres stay metres.
  const right = Math.min(vb[0] + vb[2], (meta?.width_m ?? vb[0] + vb[2]) + SITE_MARGIN_M)
  const box = [vb[0], vb[1], right - vb[0], vb[3]]
  const scale = Math.min(MAP_PX_PER_M, MAX_PX / box[2], MAX_PX / box[3])
  const px = [Math.round(box[2] * scale), Math.round(box[3] * scale)]
  root.setAttribute('viewBox', box.join(' '))
  root.setAttribute('width', String(px[0]))
  root.setAttribute('height', String(px[1]))
  return { svg: new XMLSerializer().serializeToString(doc), box, px }
}

async function rasterise(svg, [w, h]) {
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }))
  try {
    const img = new Image()
    img.src = url
    await img.decode()
    const canvas = document.createElement('canvas')
    canvas.width = w
    canvas.height = h
    canvas.getContext('2d').drawImage(img, 0, 0, w, h)
    return canvas
  } finally {
    URL.revokeObjectURL(url)
  }
}

/**
 * { image, bounds: [left, bottom, right, top] in metres, kind: 'svg' | 'png' } for the BitmapLayer.
 * map.svg's night copy; map_clean.png (tinted by the map view) when map.svg is missing or fails.
 */
export async function loadBaseMap(meta) {
  try {
    const res = await fetch(`${BASE}${MAP_DIR}/map.svg`, { cache: 'no-cache' })
    if (!res.ok || !(res.headers.get('content-type') ?? '').includes('svg')) throw new Error(`HTTP ${res.status}`)
    const { svg, box, px } = nightSvg(await res.text(), meta)
    const image = await rasterise(svg, px)
    return { image, bounds: [box[0], box[1] + box[3], box[0] + box[2], box[1]], kind: 'svg' }
  } catch (e) {
    console.warn(`CROWD PILOT: ${MAP_DIR}/map.svg not drawn (${e.message}); using ${meta.file}. Run npm run prepare-data.`)
    const image = await loadImage(`${MAP_DIR}/${meta.file}`)
    return { image, bounds: [0, meta.height_m, meta.width_m, 0], kind: 'png' }
  }
}
