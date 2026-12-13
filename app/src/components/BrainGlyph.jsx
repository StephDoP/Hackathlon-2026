import { memo, useEffect, useRef, useState } from 'react'

// A line-art brain (side view) drawn in SVG at the centre of the CROWD PILOT BRAIN core.
// mode 'full': outline, far hemisphere, folds and circuit traces (when the background loop shows no brain).
// mode 'traces': only the circuit traces, faint, as live accents over a loop that already shows a brain.
// Light pulses run along the traces while playing (faster at 5× and 20×), one glow pulse per simulated minute at 1×,
// amber or red during an alert, and a short flash when a recommendation goes live or a card is approved.

const OUTLINE = 'M172 104 C188 92 192 66 178 46 C166 26 140 14 112 14 C86 12 60 18 42 32 C22 46 12 66 16 86 C18 98 26 106 38 108 '
  + 'C52 116 74 118 96 116 C120 118 150 116 172 104 Z'
const FAR = 'M178 98 C194 84 196 60 182 40 C170 22 144 10 116 10 C92 8 68 14 50 26'
const CEREBELLUM = 'M30 104 C26 118 36 132 54 134 C72 136 86 128 88 116 C80 112 60 112 44 108 C38 106 33 105 30 104 Z'
const STEM = 'M86 116 C90 128 92 142 96 156 M100 116 C102 128 104 142 108 156'
const FOLDS = [
  'M106 16 C102 34 108 48 98 62 C92 72 96 84 90 96', // central sulcus
  'M160 96 C140 88 118 90 98 84 C84 80 70 84 58 82', // lateral fissure
  'M66 24 C62 38 72 46 64 58 C58 66 64 74 56 80',
  'M140 24 C134 36 146 44 138 56 C132 64 140 72 132 80',
  'M38 52 C48 50 52 60 62 58', 'M150 60 C160 56 168 64 178 60', 'M120 40 C128 48 122 58 130 64',
  'M44 120 C56 118 70 120 82 118', 'M40 127 C54 126 68 128 80 125',
]
const TRACES = [
  'M60 46 H80 V36 H100', 'M120 58 H142 V72 H160', 'M70 92 H96 V74', 'M130 30 V46 H150', 'M48 70 H64 V60',
  'M112 96 V84 H132', 'M88 50 H104 V40',
]
const NODES = [[100, 36], [160, 72], [96, 74], [150, 46], [64, 60], [132, 84], [104, 40]]
const FLOW = { 1: '2.4s', 5: '1.3s', 20: '0.7s' }

function BrainGlyph({ mode, cx, cy, width, alertLevel, playing, speed, minute, liveRanks, approvePulse }) {
  const [flash, setFlash] = useState(0)
  const prevLive = useRef(liveRanks)
  // One glow pulse per simulated minute at 1× (at 5× and 20× the flowing traces carry the rhythm): keyed by the minute.
  const beat = playing && speed === 1 ? minute : null

  // A flash when a recommendation goes live or a card is approved (started on the next frame, like the animation).
  useEffect(() => {
    const added = [...liveRanks].some((r) => !prevLive.current.has(r))
    prevLive.current = liveRanks
    if (!added) return undefined
    const id = requestAnimationFrame(() => setFlash((f) => f + 1))
    return () => cancelAnimationFrame(id)
  }, [liveRanks])
  useEffect(() => {
    if (!approvePulse) return undefined
    const id = requestAnimationFrame(() => setFlash((f) => f + 1))
    return () => cancelAnimationFrame(id)
  }, [approvePulse])

  const height = width * 0.8
  const level = alertLevel ?? 'calm'
  return (
    <svg
      className={`brain-glyph mode-${mode} level-${level}${playing ? ' playing' : ''}`} viewBox="0 0 200 160" aria-hidden="true"
      style={{ left: cx - width / 2, top: cy - height / 2, width, height, '--flow': FLOW[speed] ?? '2s' }}
    >
      {beat !== null && <ellipse key={`beat-${beat}`} className="glyph-beat" cx="100" cy="70" rx="92" ry="66" />}
      {mode === 'full' && (
        <g className="glyph-shape">
          <path className="far" d={FAR} />
          <path className="outline" d={OUTLINE} />
          <path className="outline" d={CEREBELLUM} />
          <path className="stem" d={STEM} />
          {FOLDS.map((d) => <path key={d} className="fold" d={d} />)}
        </g>
      )}
      <g className="glyph-traces">
        {TRACES.map((d) => <path key={d} className="trace-base" d={d} />)}
        {TRACES.map((d, k) => <path key={`f${d}`} className="trace-flow" d={d} style={{ animationDelay: `${-k * 0.31}s` }} />)}
        {NODES.map(([x, y]) => <circle key={`${x}-${y}`} className="trace-node" cx={x} cy={y} r="2.6" />)}
      </g>
      {flash > 0 && (
        <g key={`flash-${flash}`} className="glyph-flash">
          {mode === 'full' && <path d={OUTLINE} />}
          {TRACES.map((d) => <path key={d} d={d} />)}
        </g>
      )}
    </svg>
  )
}

export default memo(BrainGlyph)
