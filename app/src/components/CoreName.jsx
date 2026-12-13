import { memo, useEffect, useId, useRef, useState } from 'react'

// "CROWD PILOT BRAIN" in Orbitron, kept out of the core's centre (the brain owns it).
// layout 'arc': along the lower part of the outer HUD ring (SVG textPath). layout 'plate': on a HUD nameplate under the core.
// Effects: decode on load (random glyphs settling left to right, ~1.2 s, then a flash); a light sweep while playing
// (every ~4 s at 1×, faster at 5× and 20×); a 200 ms RGB-split glitch when the alert level changes, then amber or red;
// a pulse when a recommendation goes live. prefers-reduced-motion: none of these, a static gradient and glow.

const NAME = 'CROWD PILOT BRAIN'
const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#<>/=+*'
const SWEEP_S = { 1: 4, 5: 2.6, 20: 1.4 }
const DECODE_MS = 1200
const scramble = (settled) => NAME.split('').map((c, i) => (c === ' ' || i < settled ? c : GLYPHS[Math.floor(Math.random() * GLYPHS.length)])).join('')

function useNameFx(alertLevel, liveRanks) {
  const [reduced] = useState(() => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false)
  const [ready, setReady] = useState(false)
  const [text, setText] = useState(NAME)
  const [flash, setFlash] = useState(false)
  const [glitch, setGlitch] = useState(false)
  const [pulse, setPulse] = useState(0)
  const [level, setLevel] = useState(alertLevel ?? 'calm')

  // Wait for Orbitron (bundled locally), then decode the letters left to right.
  useEffect(() => {
    let alive = true
    let id = 0
    const fonts = document.fonts?.load('900 24px Orbitron') ?? Promise.resolve()
    fonts.catch(() => {}).then(() => {
      if (!alive) return
      setReady(true)
      if (reduced) return
      const t0 = performance.now()
      const tick = () => {
        const p = Math.min(1, (performance.now() - t0) / DECODE_MS)
        setText(p < 1 ? scramble(Math.floor(p * NAME.length)) : NAME)
        if (p < 1) id = window.setTimeout(tick, 45)
        else { setFlash(true); id = window.setTimeout(() => setFlash(false), 650) }
      }
      setText(scramble(0))
      tick()
    })
    return () => { alive = false; clearTimeout(id) }
  }, [reduced])

  // Alert level change: a 200 ms glitch, then the colours shift.
  useEffect(() => {
    const next = alertLevel ?? 'calm'
    if (next === level) return undefined
    const raf = requestAnimationFrame(() => { if (!reduced) setGlitch(true) })
    const id = window.setTimeout(() => { setGlitch(false); setLevel(next) }, reduced ? 0 : 200)
    return () => { cancelAnimationFrame(raf); clearTimeout(id) }
  }, [alertLevel, level, reduced])

  // A recommendation goes live: one pulse.
  const prevLive = useRef(liveRanks)
  useEffect(() => {
    const added = [...liveRanks].some((r) => !prevLive.current.has(r))
    prevLive.current = liveRanks
    if (reduced || !added) return undefined
    const id = requestAnimationFrame(() => setPulse((p) => p + 1))
    return () => cancelAnimationFrame(id)
  }, [liveRanks, reduced])

  return { reduced, ready, text, flash, glitch, pulse, level }
}

function ArcName({ g, fx, sweeping, speed }) {
  const uid = `n${useId().replace(/[^a-zA-Z0-9]/g, '')}`
  const r = g.nameRadius
  const font = g.nameFont
  const arcPath = `M ${g.cx - r} ${g.cy} A ${r} ${r} 0 0 0 ${g.cx + r} ${g.cy}` // left → bottom → right: upright text
  const len = r * 2.27 // about 130° of the ring, centred at the bottom
  const line = (cls, fill, extra = {}) => (
    <text className={cls} fill={fill} fontSize={font} textAnchor="middle" {...extra}>
      <textPath href={`#${uid}p`} startOffset="50%" textLength={len} lengthAdjust="spacing">{fx.text}</textPath>
    </text>
  )
  return (
    <svg className={`core-name-arc level-${fx.level}${fx.ready ? ' ready' : ''}`} width={g.w} height={g.h} aria-hidden="true">
      <defs>
        <path id={`${uid}p`} d={arcPath} />
        {/* Radial gradient: the glyph tops point to the centre, so this reads as white (top) → lilac → cyan (baseline). */}
        <radialGradient id={`${uid}g`} gradientUnits="userSpaceOnUse" cx={g.cx} cy={g.cy} r={r + font * 0.05}>
          <stop className="s0" offset={Math.max(0, (r - font * 0.85) / r)} />
          <stop className="s1" offset={Math.max(0, (r - font * 0.42) / r)} />
          <stop className="s2" offset="1" />
        </radialGradient>
        <pattern id={`${uid}s`} width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="rgba(6, 8, 16, 0.45)" /></pattern>
        <linearGradient id={`${uid}w`} gradientUnits="userSpaceOnUse" x1={g.cx - r * 1.4} y1="0" x2={g.cx - r * 0.9} y2="0">
          <stop offset="0" stopColor="#fff" stopOpacity="0" />
          <stop offset="0.5" stopColor="#fff" stopOpacity="0.9" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
          {sweeping && <animateTransform key={speed} attributeName="gradientTransform" type="translate" from="0 0" to={`${r * 2.6} 0`} dur={`${SWEEP_S[speed] ?? 3}s`} repeatCount="indefinite" />}
        </linearGradient>
      </defs>
      <g key={`pulse-${fx.pulse}`} className={`arc-body${fx.pulse ? ' pulse' : ''}${fx.flash ? ' flash' : ''}`}>
        {fx.glitch && line('ghost ghost-r', 'rgba(255, 40, 80, 0.85)', { dx: 3 })}
        {fx.glitch && line('ghost ghost-c', 'rgba(60, 220, 255, 0.85)', { dx: -3 })}
        {line('halo', 'none', { strokeWidth: Math.max(2.5, font * 0.17) })}
        {line('fill', `url(#${uid}g)`)}
        {line('scan', `url(#${uid}s)`)}
        {sweeping && line('sweep', `url(#${uid}w)`)}
      </g>
    </svg>
  )
}

function PlateName({ g, fx, sweeping, speed }) {
  return (
    <div
      className={`name-plate level-${fx.level}${fx.ready ? ' ready' : ''}`}
      style={{ left: g.cx, top: g.plateTop, fontSize: g.nameFont, minWidth: g.R * 2.6, '--sweep': `${SWEEP_S[speed] ?? 3}s` }}
      aria-hidden="true"
    >
      <i className="corner tl" /><i className="corner tr" /><i className="corner bl" /><i className="corner br" />
      {!fx.reduced && <i className="plate-scan" />}
      <span key={`pulse-${fx.pulse}`} className={`plate-text${fx.glitch ? ' glitch' : ''}${sweeping ? ' sweeping' : ''}${fx.pulse ? ' pulse' : ''}${fx.flash ? ' flash' : ''}`} data-text={fx.text}>
        {fx.text}
      </span>
    </div>
  )
}

function CoreName({ layout, geom, alertLevel, playing, speed, liveRanks }) {
  const fx = useNameFx(alertLevel, liveRanks)
  const sweeping = playing && !fx.reduced
  return layout === 'plate'
    ? <PlateName g={geom} fx={fx} sweeping={sweeping} speed={speed} />
    : <ArcName g={geom} fx={fx} sweeping={sweeping} speed={speed} />
}

export default memo(CoreName)
