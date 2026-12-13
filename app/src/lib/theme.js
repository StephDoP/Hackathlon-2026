// The palette lives in one place, the CSS variables at the top of src/styles.css. Canvas, WebGL (deck.gl) and SVG
// charts (Recharts) cannot use CSS variables directly, so this reads them once from the page; the fallbacks are the
// same values, for a page where styles.css is not loaded (tests, server-side).
const FALLBACK = {
  '--black': '#000000', '--white': '#ffffff', '--pink': '#ffa0d1', '--pink-2': '#e690bd', '--night': '#3a2036',
  '--edge': '#826989', '--ink': '#ffffff', '--muted': '#c3b8c4', '--grid': '#3b2f3e', '--tip-bg': '#0c070e',
  '--dot-walk': '#ffffff', '--dot-crowd': '#ffa0d1', '--dot-queue': '#d2bcff', '--stage-line': '#9a8a9c', '--false': '#a99aab',
}

/** '#ffa0d1' → [255, 160, 209]. */
export function rgbOf(hex) {
  const h = String(hex).trim().replace('#', '')
  const v = h.length === 3 ? h.split('').map((c) => c + c).join('') : h.slice(0, 6)
  const n = parseInt(v, 16)
  return Number.isFinite(n) ? [(n >> 16) & 255, (n >> 8) & 255, n & 255] : [255, 255, 255]
}

let cached = null

/** { pink: '#ffa0d1', ..., rgb: { pink: [255, 160, 209], ... } } from styles.css. */
export function theme() {
  if (cached) return cached
  const cs = typeof document !== 'undefined' ? getComputedStyle(document.documentElement) : null
  const get = (k) => (cs?.getPropertyValue(k).trim() || FALLBACK[k])
  const t = {}
  for (const k of Object.keys(FALLBACK)) t[k.slice(2).replace(/-(\w)/g, (_m, c) => c.toUpperCase())] = get(k)
  t.rgb = Object.fromEntries(Object.entries(t).map(([k, v]) => [k, rgbOf(v)]))
  // Read again once styles.css has applied (a value from before it loaded would be a fallback).
  if (cs && cs.getPropertyValue('--pink').trim()) cached = t
  return t
}
