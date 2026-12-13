// Shared constants for the dashboard (browser) and the data scripts (Node). Plain ESM, no Vite features.

// Folder under app/public/ that holds map_clean.png, map_clean.svg and map_meta.json.
// The repo's .gitignore still ignores app/public/map/ (it was meant for the © NIBIRU image),
// so our own drawing goes to site-map/. Change this one constant if the team removes that line.
export const MAP_DIR = 'site-map'

export const DATA_DIR = 'data'
export const REPLAY_DIR = 'replays'
export const REPLAY_INDEX = 'index.json'
export const SAMPLE_REPLAY = 'sample_night.json'

// Density bands in people/m² (PLAN → Reference → Contracts).
export const AMBER = 4
export const RED = 5
export const YELLOW = 3

export const BANDS = [
  { key: 'green', label: 'below 3', min: 0, rgb: [46, 204, 113] },
  { key: 'yellow', label: '3 – 4', min: YELLOW, rgb: [241, 214, 64] },
  { key: 'amber', label: '4 – 5', min: AMBER, rgb: [255, 150, 30] },
  { key: 'red', label: '5 and above', min: RED, rgb: [235, 50, 60] },
]

export const PEOPLE_PER_DOT = 10
export const FORECAST_HORIZONS = [10, 20, 30]

// Plan matcher rule: set-up minutes must be at most (minutes ahead − 5).
export const MATCHER_MARGIN_MIN = 5
// Fallback recommendation starts this many minutes before the zone first reached amber.
export const FALLBACK_LEAD_MIN = 15

// Background loop behind the CROWD PILOT BRAIN core. BRAIN_VIDEO is the one file used; if it is missing, the other
// loops below are tried in order, then the canvas alone (always complete, with the brain drawn in code).
// brain: the loop already shows a brain (the code glyph then draws only its circuit traces).
// scale: video width in core radii. ids: the Higgsfield jobs it was made from (for the AI-generated credit).
export const BRAIN_VIDEO = 'brain/core_loop.mp4'
export const BRAIN_LOOPS = {
  'brain/core_loop.mp4': { poster: 'brain/core_poster.jpg', brain: true, scale: 2.2, ids: 'still 81cafb25 (edit of 8ffac019), video 64efd8c2' },
  'brain/core_loop_v1.mp4': { poster: 'brain/core_poster_v1.jpg', brain: false, scale: 2.5, ids: 'still 204f610f, video 4b0c60ed' },
}

// Where the name "CROWD PILOT BRAIN" goes, so the brain keeps the centre: 'arc' (along the lower HUD ring)
// or 'plate' (a HUD nameplate under the core). For a side-by-side look, ?name=arc or ?name=plate overrides it.
export const NAME_LAYOUT = 'arc'
