import { OrthographicView } from '@deck.gl/core'
import { BitmapLayer, PolygonLayer, ScatterplotLayer, TextLayer } from '@deck.gl/layers'
import DeckGL from '@deck.gl/react'
import { memo, useEffect, useMemo, useRef, useState } from 'react'
import { BANDS, PEOPLE_PER_DOT } from '../config.js'
import { bandIndex, bandOf, rgbCss } from '../lib/bands.js'
import { DotField } from '../lib/dots.js'
import { theme } from '../lib/theme.js'

const VIEW = new OrthographicView({ id: 'map', flipY: true })
const FILL_ALPHA = [14, 95, 140, 170] // green, yellow, amber, red: problem zones stand out; fine walkways keep the map's colour
const LEVEL_RGB = { amber: BANDS[2].rgb, red: BANDS[3].rgb }
const PACE = { 1: 7, 5: 11, 20: 16 } // visual walking speed in metres per real second
const LABEL_FONT = "'Inter Tight', 'Segoe UI', system-ui, sans-serif" // bundled (src/assets/fonts), loaded before the map
const MISSED_AFTER_MIN = 10 // a missed hotspot keeps its grey ring this long after it ends
// Characters of the alert labels ("amber · ETA 23:45", "✓ warned 12 min ahead", "✗ false alert"): printable ASCII and a few marks.
const LABEL_CHARS = `${Array.from({ length: 95 }, (_, k) => String.fromCharCode(32 + k)).join('')}·–✓✗`

const LEGEND_GAP = 14 // px kept between the site and the legend
/**
 * The whole site (map_meta's width_m × height_m, not map.svg's legend area) in view. When the legend (bottom right)
 * would cover the site, the site moves left into the free space, never past the left edge.
 */
function fitView(size, meta) {
  if (!size.w || !size.h) return null
  const scale = Math.min(size.w / meta.width_m, size.h / meta.height_m) * 0.97
  const zoom = Math.log2(scale)
  const free = (size.w - meta.width_m * scale) / 2
  const shift = Math.min(Math.max(0, (size.legend ?? 0) + LEGEND_GAP - free), Math.max(0, free - 8))
  return { target: [meta.width_m / 2 + shift / scale, meta.height_m / 2, 0], zoom, minZoom: zoom - 1, maxZoom: zoom + 4 }
}

// Tooltips follow the palette (styles.css): night glass, hairline mauve border, white text.
const tipStyle = () => {
  const t = theme()
  return {
    background: 'rgba(12, 7, 14, 0.94)', color: t.ink, border: `1px solid ${t.edge}`, borderRadius: '14px', fontSize: '14px', lineHeight: '1.4',
    padding: '9px 12px', maxWidth: '300px', fontFamily: LABEL_FONT, boxShadow: '0 10px 30px -10px rgba(0, 0, 0, 0.8), 0 0 24px -12px rgba(255, 160, 209, 0.5)',
  }
}

function tooltip(info, replay, frame, minute, classes) {
  const o = info.object
  if (!o) return null
  if (info.layer.id === 'buildings') {
    const c = classes?.[o.move_class]
    return { html: `<b>${o.name}</b><br/>Building · class ${o.move_class} ${c ? `(${c.description})` : ''}`, style: tipStyle() }
  }
  if (info.layer.id === 'zones') {
    const d = frame.density?.[o.i] ?? 0
    const p = frame.people?.[o.i] ?? 0
    const crowd = `${Math.round(p).toLocaleString('en-GB')} people · ${d.toFixed(2)} people/m²`
    if (!o.scored) return { html: `<b>${o.name}</b><br/>Audience area · not a hotspot (D-019)<br/>${crowd}<br/><i>SIMULATED</i>`, style: tipStyle() }
    const h = replay.hotAt(minute, o.i) ?? 0
    const w = replay.waitAt(minute, o.i)
    const level = replay.hasLevel ? `Hotspot level ${h.toFixed(2)} · <b>${bandOf(h).key}</b>` : `Band: <b>${bandOf(h).key}</b>`
    // The latest alert of this zone so far: its outcome once it is known (never before), else when it came.
    const a = replay.alerts.filter((x) => x.i === o.i && x.t <= minute).at(-1)
    const known = a && a.reveal_t !== null && a.reveal_t !== undefined && minute >= a.reveal_t
    const alertLine = !a ? '' : known ? `<br/>Alert ${replay.clock(a.t)}: ${a.outcome_text ?? a.outcome_label?.text ?? a.outcome ?? ''}` : `<br/>Alert ${replay.clock(a.t)} · ${a.level}${a.eta_clock ? ` · ETA ${a.eta_clock}` : ' · no ETA'}`
    const missed = replay.hotspots.find((x) => x.i === o.i && x.missed && minute >= x.start_t && minute <= x.end_t + MISSED_AFTER_MIN)
    return {
      html: `<b>${o.name}</b><br/>${o.type.replace('_', ' ')}<br/>${crowd}${w !== null ? `<br/>Wait ${Math.round(w)} min` : ''}<br/>${level}${alertLine}${missed ? `<br/>Hotspot ${missed.start_clock ?? replay.clock(missed.start_t)}: missed · no warning` : ''}<br/><i>SIMULATED</i>`,
      style: tipStyle(),
    }
  }
  return null
}

/** meta.hotspot_rule as one line for the legend's tooltip (a sentence, or an object such as { amber: 4, red: 5, from: [...] }). */
function ruleText(rule) {
  if (!rule) return 'Bands as in the plan: amber 4, red 5'
  if (typeof rule === 'string') return rule
  try { return JSON.stringify(rule) } catch { return '' }
}

function MapView({ site, mapMeta, baseMap, replay, tfRef, minute, playing, speed, selectedZone, onSelectZone, alerts, fullscreen, onToggleFullscreen }) {
  const wrapRef = useRef(null)
  const [size, setSize] = useState({ w: 0, h: 0, legend: 0 })
  const legendRef = useRef(null)
  const [userView, setUserView] = useState(null)
  const [{ tick, pulse }, setAnim] = useState({ tick: 0, pulse: 0 })
  const dots = useMemo(() => new DotField(replay, site), [replay, site])
  const anim = useRef(null)
  const playRef = useRef({ playing, speed })
  useEffect(() => { playRef.current = { playing, speed } }, [playing, speed])

  useEffect(() => {
    const el = wrapRef.current
    const legend = legendRef.current
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight, legend: legend?.offsetWidth ?? 0 }))
    if (legend) ro.observe(legend)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const viewState = userView ?? fitView(size, mapMeta)

  // Animation: dots move every frame while playing; while paused only the alert rings pulse (about 20 fps).
  useEffect(() => {
    let id = 0
    anim.current ??= { last: performance.now(), wobble: 0, lastRender: 0 }
    const loop = (now) => {
      const a = anim.current
      const dt = Math.min(0.1, (now - a.last) / 1000)
      a.last = now
      const { playing: p, speed: s } = playRef.current
      if (p) a.wobble += dt
      dots.update(tfRef.current, dt, p ? PACE[s] ?? 10 : 0, a.wobble)
      if (p || now - a.lastRender > 50) {
        a.lastRender = now
        setAnim((x) => ({ tick: (x.tick + 1) % 1e9, pulse: (Math.sin(now / 260) + 1) / 2 }))
      }
      id = requestAnimationFrame(loop)
    }
    id = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(id)
  }, [dots, tfRef])

  const frame = replay.frameAt(minute)
  const T = theme().rgb
  const STAGE_LINE = [...T.stageLine, 170] // D-019: a stage area is drawn as a thin outline, never as a hotspot
  const FALSE_RGB = T.false
  const selected = replay.zones.find((z) => z.id === selectedZone)
  // A label shows the outcome from the replay ("✓ warned 12 min ahead" / "✗ false alert") once it is revealed (at the
  // ETA; without one, when the hotspot came or 30 min after the alert), "now" after the ETA, else the ETA or "no ETA".
  const ringData = alerts.map((a) => {
    const etaPast = a.eta_t !== null && a.eta_t !== undefined && minute >= a.eta_t
    const out = a.reveal_t !== null && a.reveal_t !== undefined && minute >= a.reveal_t ? a.outcome_label : null
    const rgb = out?.kind === 'false' ? FALSE_RGB : LEVEL_RGB[a.level] ?? LEVEL_RGB.amber
    const text = out ? out.text : etaPast ? `${a.level} now` : a.eta_clock ? `${a.level} · ETA ${a.eta_clock}` : `${a.level} · no ETA`
    return { ...a, zone: replay.zones[a.i], rgb, text }
  })
  // Hotspots no alert warned about: a grey ring from their start to MISSED_AFTER_MIN after their end.
  const missedData = replay.hotspots
    .filter((h) => h.missed && minute >= h.start_t && minute <= h.end_t + MISSED_AFTER_MIN)
    .map((h) => ({ ...h, zone: replay.zones[h.i], text: 'missed · no warning' }))
  const zoneData = useMemo(() => replay.zones.filter((z) => z.polygon), [replay])

  const layers = [
    // map.svg's night copy in its own metre frame; the light map_clean.png fallback is tinted to the night.
    new BitmapLayer({
      id: 'base-map', image: baseMap.image, bounds: baseMap.bounds,
      ...(baseMap.kind === 'png' ? { tintColor: [74, 58, 78], desaturate: 0.2 } : {}), opacity: 1,
    }),
    new PolygonLayer({
      id: 'zones', data: zoneData, getPolygon: (z) => z.polygon, pickable: true, autoHighlight: true,
      highlightColor: [...T.pink, 55], stroked: true, filled: true, lineWidthUnits: 'pixels',
      getFillColor: (z) => { if (!z.scored) return [0, 0, 0, 0]; const b = bandIndex(replay.hotAt(minute, z.i) ?? 0); return [...BANDS[b].rgb, FILL_ALPHA[b]] },
      getLineColor: (z) => { if (!z.scored) return STAGE_LINE; const b = bandIndex(replay.hotAt(minute, z.i) ?? 0); return [...BANDS[b].rgb, b ? 230 : 90] }, getLineWidth: 1,
      updateTriggers: { getFillColor: [minute, replay.file], getLineColor: [minute, replay.file] },
      onClick: ({ object }) => object && onSelectZone(object.id),
    }),
    new PolygonLayer({
      id: 'buildings', data: site.buildings, getPolygon: (b) => b.polygon, pickable: true, autoHighlight: true,
      highlightColor: [...T.pink, 80], stroked: false, getFillColor: [0, 0, 0, 1],
      onClick: ({ object }) => object?.zone_id && onSelectZone(object.zone_id),
    }),
    selected?.polygon && new PolygonLayer({
      id: 'selected', data: [selected], getPolygon: (z) => z.polygon, filled: false, stroked: true,
      getLineColor: [...T.pink, 255], lineWidthUnits: 'pixels', getLineWidth: 4, lineJointRounded: true,
    }),
    // Dots as in the playground: people walking (white), at a stage, bar or WC (pink), queuing outside a gate (lilac).
    ...[['walk', T.dotWalk, 215], ['crowd', T.dotCrowd, 225], ['queue', T.dotQueue, 230]].map(([kind, rgb, alpha]) => new ScatterplotLayer({
      id: `dots-${kind}`, data: { length: dots[kind].count, attributes: { getPosition: { value: dots[kind].positions, size: 2 } } },
      radiusUnits: 'meters', getRadius: 0.85, radiusMinPixels: 1.4, radiusMaxPixels: 4,
      getFillColor: [...rgb, alpha], updateTriggers: { getPosition: tick },
    })),
    new ScatterplotLayer({
      id: 'alert-rings', data: ringData, getPosition: (a) => [a.zone.x_m, a.zone.y_m], stroked: true, filled: false,
      radiusUnits: 'pixels', getRadius: 18 + 12 * pulse, lineWidthUnits: 'pixels', getLineWidth: 3,
      getLineColor: (a) => [...a.rgb, 120 + 135 * (1 - pulse)],
      updateTriggers: { getRadius: tick, getLineColor: tick },
    }),
    missedData.length > 0 && new ScatterplotLayer({
      id: 'missed-rings', data: missedData, getPosition: (h) => [h.zone.x_m, h.zone.y_m], stroked: true, filled: false,
      radiusUnits: 'pixels', getRadius: 18, lineWidthUnits: 'pixels', getLineWidth: 3, getLineColor: [...FALSE_RGB, 220],
      updateTriggers: { getPosition: minute },
    }),
    missedData.length > 0 && new TextLayer({
      id: 'missed-labels', data: missedData, getPosition: (h) => [h.zone.x_m, h.zone.y_m], characterSet: LABEL_CHARS,
      getText: (h) => h.text, getSize: 15, getPixelOffset: [0, -36], getColor: [15, 18, 26, 255], background: true,
      getBackgroundColor: [...FALSE_RGB, 240], backgroundPadding: [7, 3], fontFamily: LABEL_FONT, fontWeight: 800,
      updateTriggers: { getPosition: minute },
    }),
    new TextLayer({
      updateTriggers: { getText: minute, getBackgroundColor: minute },
      id: 'alert-labels', data: ringData, getPosition: (a) => [a.zone.x_m, a.zone.y_m], characterSet: LABEL_CHARS,
      getText: (a) => a.text, getSize: 15, getPixelOffset: [0, -36],
      getColor: [15, 18, 26, 255], background: true, getBackgroundColor: (a) => [...a.rgb, 240],
      backgroundPadding: [7, 3], fontFamily: LABEL_FONT, fontWeight: 800,
    }),
  ].filter(Boolean)

  return (
    <div className="map-wrap" ref={wrapRef}>
      {viewState && (
        <DeckGL
          views={VIEW}
          viewState={viewState}
          onViewStateChange={({ viewState: v }) => setUserView(v)}
          controller={{ doubleClickZoom: false }}
          layers={layers}
          getTooltip={(info) => tooltip(info, replay, frame, minute, site.classes)}
          getCursor={({ isHovering }) => (isHovering ? 'pointer' : 'grab')}
        />
      )}
      <div className="map-tag">SIMULATED · our own layout, not the official map</div>
      <div className="map-tools">
        {userView && <button type="button" onClick={() => setUserView(null)}>Fit map</button>}
        <button
          type="button" className="map-full" aria-pressed={fullscreen}
          onClick={(e) => { e.currentTarget.blur(); onToggleFullscreen() }} // blur, so space, arrows, F and Esc keep working
          title={fullscreen ? 'Back to the dashboard (Esc or F)' : 'Map on the whole screen, with the clock and play controls (F)'}
        >
          {fullscreen ? '✕ Exit full screen' : '⛶ Full screen'}
        </button>
      </div>
      <div className="map-legend" aria-label="Map legend" ref={legendRef}>
        <div className="legend-title" title={ruleText(replay.meta.hotspot_rule)}>{replay.metric.legend}</div>
        <div className="legend-bands">
          {BANDS.map((b) => (
            <div key={b.key} className="legend-row"><span className="swatch" style={{ background: rgbCss(b.rgb) }} />{b.label}</div>
          ))}
        </div>
        {replay.unscored && <div className="legend-row"><span className="swatch swatch-stage" />Stage area · not a hotspot</div>}
        <div className="legend-row legend-dots">
          <span className="dot dot-walk" />walking <span className="dot dot-crowd" />at a venue <span className="dot dot-queue" />gate queue
        </div>
        <div className="legend-row legend-note">1 dot ≈ {PEOPLE_PER_DOT} people</div>
      </div>
    </div>
  )
}

export default memo(MapView)
