import { memo, useEffect, useRef, useState } from 'react'
import { BRAIN_LOOPS, BRAIN_VIDEO, NAME_LAYOUT } from '../config.js'
import { pickSentence } from '../lib/focus.js'
import BrainGlyph from './BrainGlyph.jsx'
import CoreName from './CoreName.jsx'

// CROWD PILOT BRAIN: a holographic planet core drawn on one 2D canvas (no extra dependencies).
// Wireframe globe, pulsing inner core, glow, tilted orbit rings with travelling nodes, rotating HUD arcs,
// particles drifting inwards. Its state follows the simulation: playing and speed, one pulse per simulated
// minute, amber or red while an alert is active, a beam to each new solution it points at, a ripple on Approve.
// Up to 3 nodes on its edge name the solutions for the zones crowding now, or the next hotspot (src/lib/focus.js).

const BRAIN = [182, 156, 255]
const CYAN = [124, 199, 255]
const WHITE = [255, 255, 255]
const ALERT_RGB = { amber: [255, 150, 30], red: [235, 50, 60] }
const SPEED = { 1: 1, 5: 2, 20: 3.5 }
const TILT = 0.38
const N_PARTICLES = 70
const VIDEO_RATE = { paused: 0.25, 1: 0.6, 5: 1, 20: 1.6 }
const BASE = import.meta.env.BASE_URL

const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]

// Unit-sphere wireframe: 5 latitudes and 12 meridians, 48 segments each.
const GLOBE = (() => {
  const lines = []
  const S = 48
  for (const lat of [-60, -30, 0, 30, 60]) {
    const r = Math.cos((lat * Math.PI) / 180)
    const y = Math.sin((lat * Math.PI) / 180)
    lines.push(Array.from({ length: S + 1 }, (_, k) => { const a = (k / S) * 2 * Math.PI; return [r * Math.cos(a), y, r * Math.sin(a)] }))
  }
  for (let m = 0; m < 12; m++) {
    const lon = (m / 12) * Math.PI
    lines.push(Array.from({ length: S + 1 }, (_, k) => {
      const a = (k / S) * 2 * Math.PI
      return [Math.cos(a) * Math.cos(lon), Math.sin(a), Math.cos(a) * Math.sin(lon)]
    }))
  }
  return lines
})()
const ORBITS = [
  { k: 1.14, tilt: 1.18, rz: 0.35, w: 0.55, color: CYAN },
  { k: 1.24, tilt: 1.38, rz: -0.6, w: -0.4, color: BRAIN },
  { k: 1.31, tilt: 0.95, rz: 1.25, w: 0.3, color: WHITE },
]

const LAYOUT = (() => {
  const q = new URLSearchParams(window.location.search).get('name')
  return q === 'arc' || q === 'plate' ? q : NAME_LAYOUT
})()
const LOOP_ORDER = [BRAIN_VIDEO, ...Object.keys(BRAIN_LOOPS).filter((f) => f !== BRAIN_VIDEO)]

/**
 * Core size and position in the cell, the node(s) on its right-hand edge, and the name's place.
 * arc: the name runs along the ring below the core, so the core sits a little higher and the node sits up and right.
 * plate: the core moves up and the nameplate sits under it.
 */
function coreGeometry(w, h, n, layout) {
  const arc = layout === 'arc'
  const R = Math.max(24, Math.min(h * (arc ? 0.27 : 0.25), w * (arc ? 0.23 : 0.22)))
  const cx = Math.min(w * 0.4, w - R * 2.15)
  const cy = h * (arc ? 0.46 : 0.4)
  const rn = R * 1.74
  const spread = n > 1 ? Math.min(0.8, 0.3 * (n - 1)) : 0
  const centre = arc ? -0.36 : 0
  const nodes = Array.from({ length: n }, (_, k) => {
    const a = centre + (n > 1 ? -spread + (2 * spread * k) / (n - 1) : 0)
    return { x: cx + rn * Math.cos(a), y: cy + rn * Math.sin(a) }
  })
  const nameFont = arc ? Math.max(14, Math.min(26, R * 0.19)) : Math.max(15, Math.min(30, R * 0.24, (w * 0.86) / 20))
  return { w, h, R, cx, cy, nodes, nameFont, nameRadius: R * 1.66, plateTop: cy + R * 1.62 }
}

function drawCore(ctx, g, st, now, reduced, hasVideo) {
  const { w, h, R, cx, cy } = g
  ctx.clearRect(0, 0, w, h)
  ctx.globalCompositeOperation = 'lighter'
  const alertRGB = ALERT_RGB[st.alertShown] ?? ALERT_RGB.amber
  const core = mix(BRAIN, alertRGB, st.alertMix)
  const breath = 0.5 + 0.5 * Math.sin(now / 700)
  const pulse = st.pulse
  const ga = hasVideo ? 0.5 : 1 // globe and inner glow at half strength over the video's sphere

  // Glow and inner core.
  let gr = ctx.createRadialGradient(cx, cy, R * 0.1, cx, cy, R * 1.7)
  gr.addColorStop(0, rgba(core, (0.26 + 0.16 * pulse + 0.06 * breath) * ga))
  gr.addColorStop(0.45, rgba(core, 0.08 * ga))
  gr.addColorStop(1, rgba(core, 0))
  ctx.fillStyle = gr
  ctx.fillRect(cx - R * 1.7, cy - R * 1.7, R * 3.4, R * 3.4)
  const rc = R * (0.52 + 0.08 * pulse + 0.03 * breath)
  gr = ctx.createRadialGradient(cx, cy, 0, cx, cy, rc)
  gr.addColorStop(0, rgba(WHITE, 0.45 * ga))
  gr.addColorStop(0.35, rgba(core, 0.5 * ga))
  gr.addColorStop(1, rgba(core, 0))
  ctx.fillStyle = gr
  ctx.beginPath()
  ctx.arc(cx, cy, rc, 0, Math.PI * 2)
  ctx.fill()

  // Wireframe globe: front strokes bright, back strokes faint.
  const front = new Path2D()
  const back = new Path2D()
  const cr = Math.cos(st.rot)
  const sr = Math.sin(st.rot)
  const ct = Math.cos(TILT)
  const stl = Math.sin(TILT)
  for (const line of GLOBE) {
    let px = 0
    let py = 0
    let pz = 0
    line.forEach(([x, y, z], k) => {
      const x1 = x * cr + z * sr
      const z1 = -x * sr + z * cr
      const y2 = y * ct - z1 * stl
      const z2 = y * stl + z1 * ct
      const sx = cx + R * x1
      const sy = cy - R * y2
      if (k) { const p = z2 + pz > 0 ? front : back; p.moveTo(px, py); p.lineTo(sx, sy) }
      px = sx; py = sy; pz = z2
    })
  }
  ctx.lineWidth = 1
  ctx.strokeStyle = rgba(BRAIN, 0.13 * ga)
  ctx.stroke(back)
  ctx.strokeStyle = rgba(mix(BRAIN, core, 0.6), 0.55 * ga)
  ctx.stroke(front)

  // Orbit rings with travelling nodes.
  ORBITS.forEach((o, i) => {
    const rz = o.rz + now / 20000
    const cz = Math.cos(rz)
    const sz = Math.sin(rz)
    const ctl = Math.cos(o.tilt)
    const stt = Math.sin(o.tilt)
    const pt = (a) => {
      const x = Math.cos(a)
      const y0 = Math.sin(a)
      const y = y0 * ctl
      const z = y0 * stt
      return [cx + R * o.k * (x * cz - y * sz), cy + R * o.k * (x * sz + y * cz), z]
    }
    const f = new Path2D()
    const b = new Path2D()
    let prev = pt(0)
    for (let k = 1; k <= 64; k++) {
      const cur = pt((k / 64) * Math.PI * 2)
      const p = cur[2] + prev[2] > 0 ? f : b
      p.moveTo(prev[0], prev[1])
      p.lineTo(cur[0], cur[1])
      prev = cur
    }
    ctx.strokeStyle = rgba(o.color, 0.1)
    ctx.stroke(b)
    ctx.strokeStyle = rgba(o.color, 0.42)
    ctx.stroke(f)
    const [nx, ny, nz] = pt(st.orbit[i])
    ctx.fillStyle = rgba(o.color, nz > 0 ? 0.95 : 0.35)
    ctx.beginPath()
    ctx.arc(nx, ny, nz > 0 ? 3 : 2, 0, Math.PI * 2)
    ctx.fill()
  })

  // HUD arcs turning in opposite directions; faster during an alert.
  const hud = mix(CYAN, alertRGB, st.alertMix * 0.8)
  ctx.lineWidth = 2
  ctx.strokeStyle = rgba(hud, 0.5)
  ctx.beginPath()
  for (let k = 0; k < 6; k++) { const a = st.hud + (k * Math.PI) / 3; ctx.moveTo(cx + R * 1.36 * Math.cos(a), cy + R * 1.36 * Math.sin(a)); ctx.arc(cx, cy, R * 1.36, a, a + 0.7) }
  ctx.stroke()
  ctx.lineWidth = 1.5
  ctx.setLineDash([2, 7])
  ctx.lineDashOffset = -st.hud * R * 2
  ctx.strokeStyle = rgba(hud, 0.35)
  ctx.beginPath()
  ctx.arc(cx, cy, R * 1.44, 0, Math.PI * 2)
  ctx.stroke()
  ctx.setLineDash([])
  ctx.lineWidth = 3
  ctx.strokeStyle = rgba(mix(BRAIN, core, 0.7), 0.45)
  ctx.beginPath()
  for (let k = 0; k < 3; k++) { const a = -st.hud * 0.7 + (k * 2 * Math.PI) / 3; ctx.moveTo(cx + R * 1.52 * Math.cos(a), cy + R * 1.52 * Math.sin(a)); ctx.arc(cx, cy, R * 1.52, a, a + 1.2) }
  ctx.stroke()

  // Particles drifting towards the centre, drawn in three alpha buckets.
  if (!reduced) {
    const buckets = [new Path2D(), new Path2D(), new Path2D()]
    for (const p of st.particles) {
      const fadeIn = Math.min(1, (R * 2.2 - p.r) / (R * 0.35))
      const fadeOut = Math.min(1, (p.r - R * 0.45) / (R * 0.4))
      const a = Math.max(0, Math.min(fadeIn, fadeOut))
      if (a <= 0.05) continue
      buckets[a > 0.66 ? 2 : a > 0.33 ? 1 : 0].rect(cx + p.r * Math.cos(p.a) - 0.9, cy + p.r * Math.sin(p.a) - 0.9, 1.8, 1.8)
    }
    buckets.forEach((b, k) => { ctx.fillStyle = rgba(mix(CYAN, WHITE, 0.4), 0.25 + 0.3 * k); ctx.fill(b) })
  }

  // Beams to newly live recommendations, and ripples after Approve.
  for (const b of st.beams) {
    const age = (now - b.t0) / 700
    const node = g.nodes[b.index]
    if (age > 1 || !node) continue
    ctx.lineWidth = 3 * (1 - age) + 0.5
    ctx.strokeStyle = rgba(WHITE, 0.9 * (1 - age))
    ctx.beginPath()
    ctx.moveTo(cx, cy)
    ctx.lineTo(node.x, node.y)
    ctx.stroke()
    const t = Math.min(1, age * 1.6)
    ctx.fillStyle = rgba(WHITE, 1 - age)
    ctx.beginPath()
    ctx.arc(cx + (node.x - cx) * t, cy + (node.y - cy) * t, 4, 0, Math.PI * 2)
    ctx.fill()
  }
  for (const r of st.ripples) {
    const age = (now - r.t0) / 1100
    if (age > 1) continue
    ctx.lineWidth = 3 * (1 - age) + 0.5
    ctx.strokeStyle = rgba(mix(WHITE, BRAIN, age), 0.85 * (1 - age))
    ctx.beginPath()
    ctx.arc(cx, cy, R * (1 + 1.1 * age), 0, Math.PI * 2)
    ctx.stroke()
  }
  ctx.globalCompositeOperation = 'source-over'
}

function step(st, g, dt, live, reduced) {
  const { playing, speed, alertLevel } = live
  const k = playing ? SPEED[speed] ?? 1 : 0.35
  const slow = reduced ? 0.25 : 1
  st.rot += dt * 0.32 * k * slow
  st.hud += dt * 0.18 * (alertLevel ? 2.6 : 1) * (playing ? 1 + 0.25 * (SPEED[speed] ?? 1) : 0.6) * slow
  st.orbit = st.orbit.map((a, i) => a + dt * ORBITS[i].w * k * 1.6 * slow)
  st.pulse *= Math.exp(-dt * 5)
  if (alertLevel) st.alertShown = alertLevel
  st.alertMix += ((alertLevel ? 1 : 0) - st.alertMix) * Math.min(1, dt * 3)
  if (!reduced) {
    for (const p of st.particles) {
      p.r -= dt * p.v * g.R * k
      p.a += dt * 0.25 * k
      if (p.r < g.R * 0.45) Object.assign(p, newParticle(g.R))
    }
  }
}

function newParticle(R, spread = false) {
  return { a: Math.random() * Math.PI * 2, r: R * (spread ? 0.5 + Math.random() * 1.7 : 1.6 + Math.random() * 0.6), v: 0.08 + Math.random() * 0.14 }
}

function BrainCore({ picks, focusLive, alertLevel, playing, speed, minute, approvePulse, summary, ariaText, onPick, registerNode, selectedZone }) {
  const wrapRef = useRef(null)
  const canvasRef = useRef(null)
  const videoRef = useRef(null)
  const [geom, setGeom] = useState(null)
  const [loop, setLoop] = useState(null) // { file, poster, brain, scale, ids } of the loop found, or null
  const video = Boolean(loop)
  const liveRef = useRef({ playing, speed, alertLevel, minute, hasVideo: false })
  const stRef = useRef(null)
  const n = picks.length

  useEffect(() => {
    liveRef.current = { playing, speed, alertLevel, minute, hasVideo: video }
  }, [playing, speed, alertLevel, minute, video])

  useEffect(() => {
    const el = wrapRef.current
    const ro = new ResizeObserver(([e]) => setGeom(coreGeometry(e.contentRect.width, e.contentRect.height, n, LAYOUT)))
    ro.observe(el)
    return () => ro.disconnect()
  }, [n])

  // The background loop: BRAIN_VIDEO if it exists, otherwise the next loop that exists, otherwise none (canvas only).
  useEffect(() => {
    let alive = true
    const exists = (file) => fetch(`${BASE}${file}`, { method: 'HEAD' })
      .then((r) => r.ok && (r.headers.get('content-type') ?? '').startsWith('video'))
      .catch(() => false)
    ;(async () => {
      for (const file of LOOP_ORDER) {
        if (await exists(file)) { if (alive) setLoop({ file, ...BRAIN_LOOPS[file] }); return }
      }
    })()
    return () => { alive = false }
  }, [])
  useEffect(() => {
    if (videoRef.current) videoRef.current.playbackRate = playing ? VIDEO_RATE[speed] ?? 1 : VIDEO_RATE.paused
  }, [loop, playing, speed])

  // A pulse each simulated minute while playing; a beam to each node that points at a new solution; a ripple on Approve.
  useEffect(() => {
    if (stRef.current && playing) stRef.current.pulse = 1
  }, [minute, playing])
  const prevPicks = useRef(null)
  useEffect(() => {
    const st = stRef.current
    if (st && prevPicks.current) picks.forEach((p, index) => { if (!prevPicks.current.has(p.id)) st.beams.push({ index, t0: performance.now() }) })
    prevPicks.current = new Set(picks.map((p) => p.id))
  }, [picks])
  useEffect(() => {
    if (approvePulse && stRef.current) stRef.current.ripples.push({ t0: performance.now() })
  }, [approvePulse])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!geom || !canvas) return undefined
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    canvas.width = Math.round(geom.w * dpr)
    canvas.height = Math.round(geom.h * dpr)
    const ctx = canvas.getContext('2d')
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    const reducedQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
    stRef.current ??= { rot: 0, hud: 0, orbit: ORBITS.map((_, i) => i * 2), pulse: 0, alertMix: 0, alertShown: null, beams: [], ripples: [], particles: [] }
    const st = stRef.current
    if (!st.particles.length) st.particles = Array.from({ length: N_PARTICLES }, () => newParticle(geom.R, true))
    let id = 0
    let last = performance.now()
    let spent = 0
    let frames = 0
    const loop = (now) => {
      const dt = Math.min(0.1, (now - last) / 1000)
      last = now
      const t0 = performance.now()
      step(st, geom, dt, liveRef.current, reducedQuery.matches)
      drawCore(ctx, geom, st, now, reducedQuery.matches, liveRef.current.hasVideo)
      st.beams = st.beams.filter((b) => now - b.t0 < 700)
      st.ripples = st.ripples.filter((r) => now - r.t0 < 1100)
      spent += performance.now() - t0
      if (++frames === 120) { canvas.dataset.ms = (spent / frames).toFixed(3); spent = 0; frames = 0 }
      id = requestAnimationFrame(loop)
    }
    const start = () => { cancelAnimationFrame(id); last = performance.now(); id = requestAnimationFrame(loop) }
    const onVisibility = () => (document.hidden ? cancelAnimationFrame(id) : start())
    document.addEventListener('visibilitychange', onVisibility)
    start()
    return () => { cancelAnimationFrame(id); document.removeEventListener('visibilitychange', onVisibility) }
  }, [geom])

  const credit = loop ? `\n\nBackground loop: AI-generated with Higgsfield (${loop.ids}).` : ''
  return (
    <section className="brain-core" aria-label={ariaText}>
      <div className={`core-stage layout-${LAYOUT}`} ref={wrapRef} title={`${summary}${credit}`}>
        {loop && geom && (
          <video
            key={loop.file} ref={videoRef} className={`core-video${alertLevel ? ` alert-${alertLevel}` : ''}`} src={`${BASE}${loop.file}`} poster={`${BASE}${loop.poster}`}
            autoPlay muted loop playsInline aria-hidden="true"
            onError={() => setLoop((cur) => { const next = LOOP_ORDER[LOOP_ORDER.indexOf(cur.file) + 1]; return next ? { file: next, ...BRAIN_LOOPS[next] } : null })}
            style={{ left: geom.cx - (geom.R * loop.scale) / 2, top: geom.cy - (geom.R * loop.scale) / 2, width: geom.R * loop.scale, height: geom.R * loop.scale }}
          />
        )}
        <canvas ref={canvasRef} className="core-canvas" aria-hidden="true" />
        {geom && (
          <>
            <BrainGlyph
              mode={loop?.brain ? 'traces' : 'full'} cx={geom.cx} cy={geom.cy} width={geom.R * 0.9} alertLevel={alertLevel}
              playing={playing} speed={speed} minute={minute} liveRanks={focusLive} approvePulse={approvePulse}
            />
            <CoreName layout={LAYOUT} geom={geom} alertLevel={alertLevel} playing={playing} speed={speed} liveRanks={focusLive} />
            {picks.map((p, k) => geom.nodes[k] && (
              <button
                key={p.id} type="button" ref={(el) => registerNode(p.id, el)}
                className={`core-node nl-${p.level ?? 'amber'} st-${p.status} live${p.zone_id === selectedZone ? ' on' : ''}`}
                style={{ left: geom.nodes[k].x, top: geom.nodes[k].y }}
                onClick={() => onPick(p)} title={pickSentence(p)} aria-label={pickSentence(p)}
              >
                {p.kb_id}
              </button>
            ))}
          </>
        )}
      </div>
    </section>
  )
}

export default memo(BrainCore)
