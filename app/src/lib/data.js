// Loads the static files in app/public/. No other network access: everything is served by Vite.
import { DATA_DIR, MAP_DIR, REPLAY_DIR, REPLAY_INDEX, SAMPLE_REPLAY } from '../config.js'

const BASE = import.meta.env.BASE_URL

export async function fetchJson(path) {
  const res = await fetch(`${BASE}${path}`, { cache: 'no-cache' })
  // A missing file is a 404, or the dev/preview server's index.html fallback.
  if (res.status === 404 || (res.headers.get('content-type') ?? '').includes('text/html')) throw new Error(`missing: ${path}`)
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`)
  const text = await res.text()
  try {
    return JSON.parse(text)
  } catch {
    throw new Error(`${path}: not JSON`)
  }
}

export function loadImage(path) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error(`${path}: image not found`))
    img.src = `${BASE}${path}`
  })
}

export const loadSite = () => fetchJson(`${DATA_DIR}/site.json`)
export const loadKb = () => fetchJson(`${DATA_DIR}/kb.json`).then((k) => k.solutions ?? [])
export const loadMapMeta = () => fetchJson(`${MAP_DIR}/map_meta.json`)
export const loadMapImage = (meta) => loadImage(`${MAP_DIR}/${meta.file}`)
export const loadReplay = (file) => fetchJson(`${REPLAY_DIR}/${file}`)

/** Recommendations, or { __error } when the file is missing or not JSON (the bubble then computes its fallback). */
export const loadRecommendations = () => fetchJson(`${DATA_DIR}/recommendations.json`).catch((e) => ({ __error: e.message }))

export async function loadReplayIndex() {
  try {
    const idx = await fetchJson(`${REPLAY_DIR}/${REPLAY_INDEX}`)
    if (Array.isArray(idx.replays) && idx.replays.length) return idx.replays
  } catch {
    // No index yet: fall back to the sample night.
  }
  return [{ file: SAMPLE_REPLAY, night: 'sample', sample: true }]
}
