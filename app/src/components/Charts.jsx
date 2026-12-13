import { memo, useMemo } from 'react'
import {
  Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, LabelList, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { AMBER, BANDS, RED } from '../config.js'
import { bandOf, rgbCss } from '../lib/bands.js'
import { fcOf, tallyAt } from '../lib/replay.js'
import { theme } from '../lib/theme.js'
import Title from './Title.jsx'

// Chart colours come from the palette in styles.css (lib/theme.js): white lines, pink forecast, mauve grid.
function palette() {
  const t = theme()
  const tick = { fill: t.muted, fontSize: 13, fontFamily: "'Inter Tight', 'Segoe UI', sans-serif" }
  return { INK: t.ink, MUTED: t.muted, GRID: t.grid, FC: t.pink, BG: t.black, AXIS: { stroke: t.grid, tick }, TICK: tick }
}

function ZoneTooltip({ active, payload, label, replay, spread }) {
  if (!active || !payload?.length) return null
  const row = payload[0].payload
  const unit = replay.metric.unit
  const name = replay.hasLevel ? 'Hotspot level' : 'Density'
  return (
    <div className="chart-tip">
      <b>{replay.clock(label)}</b>
      {row.d !== undefined && <div>{name} {row.d.toFixed(2)}{unit} ({bandOf(row.d).key})</div>}
      {replay.hasLevel && row.den !== undefined && <div>Density {row.den.toFixed(2)} people/m²</div>}
      {row.w !== undefined && row.w !== null && <div>Wait {Math.round(row.w)} min</div>}
      {row.b !== undefined && <div>Without (baseline) {row.b.toFixed(2)}</div>}
      {row.f !== undefined && row.h > 0 && <div>Forecast +{row.h} min {row.f.toFixed(2)} ({spread}: {row.band[0].toFixed(2)}–{row.band[1].toFixed(2)})</div>}
    </div>
  )
}

/**
 * Selected zone: its hotspot level so far (D-019; density in older replays), forecasts at +10/+20/+30 with their band
 * (the spread of the models when meta.models says so), amber and red lines, "now". A stage area shows its density only.
 */
export const ZoneChart = memo(function ZoneChart({ replay, baseline, zoneId, minute: rawMinute }) {
  const { INK, MUTED, GRID, FC, BG, AXIS } = palette()
  const minute = Math.max(0, Math.min(replay.T - 1, Number.isFinite(rawMinute) ? rawMinute : 0)) // a throttled minute can lag a replay switch
  const z = replay.zones.find((x) => x.id === zoneId) ?? replay.zones.find((x) => x.scored) ?? replay.zones[0]
  const scored = z.scored
  const spread = replay.models?.band ?? '80% band'
  const { data, pAmber, yMax } = useMemo(() => {
    const rows = new Map()
    const put = (t, o) => rows.set(t, { ...(rows.get(t) ?? { t }), ...o })
    let top = RED + 1
    const bi = baseline?.zoneIndex[z.id]
    for (let t = 0; t <= minute; t++) {
      const den = replay.frames[t].density?.[z.i] ?? 0
      const d = scored ? replay.hot[t][z.i] ?? 0 : den
      put(t, { d, den, w: replay.waitAt(t, z.i) })
      top = Math.max(top, d)
      if (baseline && bi !== undefined && t < baseline.T) {
        const b = scored ? baseline.hot[t][bi] : baseline.frames[t]?.density?.[bi]
        if (b !== undefined && b !== null) { put(t, { b }); top = Math.max(top, b) }
      }
    }
    const fc = scored ? fcOf(replay.frames[minute], z.i, replay.Z) : null
    if (fc) {
      const now = replay.hot[minute][z.i] ?? 0
      put(minute, { f: now, band: [now, now], h: 0 })
      replay.horizons.forEach((h, k) => {
        if (minute + h < replay.T + 30) put(minute + h, { f: fc[3 * k], band: [fc[3 * k + 1], fc[3 * k + 2]], h })
        top = Math.max(top, fc[3 * k + 2])
      })
    }
    const p = fc && Number.isFinite(fc[9]) ? fc[9] : null
    return { data: [...rows.values()].sort((a, b) => a.t - b.t), pAmber: p, yMax: Math.min(12, Math.ceil(top + 0.3)) }
  }, [replay, baseline, z, scored, minute])
  const ticks = []
  for (let t = 0; t < replay.T + 30; t += 60) ticks.push(t)
  const sub = !scored ? 'audience area · not a hotspot (D-019) · density, people/m²' : replay.hasLevel ? 'hotspot level (D-019)' : 'density, people/m²'
  return (
    <section className="chart" aria-label="Selected zone">
      <h2>
        <Title text={z.name} className="chart-zone" />
        <span className="chart-sub">{sub}</span>
        {scored && <span className="chart-p">P(amber) {pAmber === null ? '—' : `${Math.round(pAmber * 100)}%`}</span>}
        <span className="tag-sim">SIMULATED</span>
      </h2>
      <div className="chart-legend">
        <span><i className="key-line" />so far</span>
        {scored && <span><i className="key-dash" />forecast +10/+20/+30 min</span>}
        {scored && <span><i className="key-band" />{spread}</span>}
        {baseline && <span><i className="key-base" />without (baseline)</span>}
      </div>
      <div className="chart-body">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 8, right: 64, bottom: 0, left: -8 }}>
            <CartesianGrid stroke={GRID} strokeDasharray="2 4" vertical={false} />
            <XAxis dataKey="t" type="number" domain={[0, replay.T + 29]} ticks={ticks} tickFormatter={replay.clock} {...AXIS} />
            <YAxis domain={[0, yMax]} ticks={Array.from({ length: yMax + 1 }, (_, k) => k)} width={44} allowDataOverflow {...AXIS} />
            <Tooltip content={<ZoneTooltip replay={replay} spread={spread} />} cursor={{ stroke: MUTED, strokeDasharray: '3 3' }} isAnimationActive={false} />
            <Area dataKey="band" stroke="none" fill={FC} fillOpacity={0.22} isAnimationActive={false} connectNulls />
            {baseline && <Line dataKey="b" stroke={MUTED} strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={false} />}
            <Line dataKey="d" stroke={INK} strokeWidth={2} dot={false} isAnimationActive={false} />
            <Line dataKey="f" stroke={FC} strokeWidth={2} strokeDasharray="6 4" dot={{ r: 4, fill: FC, stroke: BG, strokeWidth: 2 }} isAnimationActive={false} connectNulls />
            {scored && <ReferenceLine y={AMBER} stroke={rgbCss(BANDS[2].rgb)} strokeDasharray="4 3" label={{ value: 'amber 4', position: 'right', fill: INK, fontSize: 13 }} />}
            {scored && <ReferenceLine y={RED} stroke={rgbCss(BANDS[3].rgb)} strokeDasharray="4 3" label={{ value: 'red 5', position: 'right', fill: INK, fontSize: 13 }} />}
            <ReferenceLine x={minute} stroke={INK} label={{ value: `now ${replay.clock(minute)}`, position: 'insideTopLeft', fill: INK, fontSize: 13 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
})

function BarTip({ active, payload, metric }) {
  if (!active || !payload?.length) return null
  const r = payload[0].payload
  return <div className="chart-tip"><b>{r.name}</b><div>{r.minutes} min at or above amber so far</div><div>Now: {r.band} ({r.d.toFixed(2)}{metric.unit})</div></div>
}

/** The 8 scored zones with the most minutes at or above amber so far tonight, coloured by their current band. Stage areas never appear (D-019). */
export const HotspotChart = memo(function HotspotChart({ replay, minute: rawMinute, selected, onSelect }) {
  const { INK, GRID, AXIS, TICK, FC: FC_SEL } = palette()
  const minute = Math.max(0, Math.min(replay.T - 1, Number.isFinite(rawMinute) ? rawMinute : 0))
  const data = useMemo(() => {
    const cum = replay.cum[minute]
    const hot = replay.hot[minute]
    return replay.zones
      .filter((z) => z.scored)
      .map((z) => ({ id: z.id, name: z.name, minutes: cum[z.i], d: hot[z.i] ?? 0 }))
      .filter((r) => r.minutes > 0)
      .sort((a, b) => b.minutes - a.minutes || a.id.localeCompare(b.id))
      .slice(0, 8)
      .map((r) => ({ ...r, band: bandOf(r.d).key, fill: rgbCss(bandOf(r.d).rgb) }))
  }, [replay, minute])
  // Alerts and hotspots so far: only what is known at this minute (outcomes once revealed, hotspots once started).
  const tally = replay.alerts.length || replay.hotspots.length ? tallyAt(replay, minute) : null
  return (
    <section className="chart" aria-label="Hotspot overview">
      <h2>
        <Title text="Hotspots so far tonight" className="chart-zone" />
        <span className="chart-sub">minutes at or above amber{replay.hasLevel ? ' (hotspot level)' : ''} · colour = band now{replay.unscored ? ' · stage areas excluded (D-019)' : ''} · click a bar</span>
        <span className="tag-sim">SIMULATED</span>
      </h2>
      {tally && (
        <p className="chart-tally">
          So far: {tally.alerts} alert{tally.alerts === 1 ? '' : 's'} ({tally.warned} warned, {tally.false} false)
          {replay.hotspots.length > 0 && <> · {tally.hotspots} hotspot{tally.hotspots === 1 ? '' : 's'} ({tally.hotWarned} warned, {tally.missed} missed)</>}
        </p>
      )}
      <div className="chart-body">
        {data.length === 0 ? (
          <p className="chart-empty">No zone has reached amber yet tonight.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" margin={{ top: 4, right: 44, bottom: 0, left: 4 }} barCategoryGap={4}>
              <CartesianGrid stroke={GRID} strokeDasharray="2 4" horizontal={false} />
              <XAxis type="number" allowDecimals={false} {...AXIS} />
              <YAxis type="category" dataKey="name" width={170} interval={0} {...AXIS} tick={{ ...TICK, fill: INK }} />
              <Tooltip content={<BarTip metric={replay.metric} />} cursor={{ fill: 'rgba(255,255,255,0.06)' }} isAnimationActive={false} />
              <Bar dataKey="minutes" radius={[0, 6, 6, 0]} isAnimationActive={false} onClick={(e) => onSelect(e?.payload?.id ?? e?.id)} cursor="pointer" maxBarSize={22}>
                {data.map((r) => <Cell key={r.id} fill={r.fill} stroke={r.id === selected ? FC_SEL : 'none'} strokeWidth={2} />)}
                <LabelList dataKey="minutes" position="right" fill={INK} fontSize={13} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  )
})
