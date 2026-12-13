import { memo, useMemo } from 'react'
import {
  Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, LabelList, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { AMBER, BANDS, RED } from '../config.js'
import { bandOf, rgbCss } from '../lib/bands.js'
import { fcOf } from '../lib/replay.js'

const INK = '#e8edf5'
const MUTED = '#9aa7bd'
const GRID = '#263043'
const FC = '#7cc7ff'
const AXIS = { stroke: GRID, tick: { fill: MUTED, fontSize: 13 } }

function ZoneTooltip({ active, payload, label, replay }) {
  if (!active || !payload?.length) return null
  const row = payload[0].payload
  return (
    <div className="chart-tip">
      <b>{replay.clock(label)}</b>
      {row.d !== undefined && <div>Density {row.d.toFixed(2)} ({bandOf(row.d).key})</div>}
      {row.b !== undefined && <div>Without (baseline) {row.b.toFixed(2)}</div>}
      {row.f !== undefined && row.h > 0 && <div>Forecast +{row.h} min {row.f.toFixed(2)} (80%: {row.band[0].toFixed(2)}–{row.band[1].toFixed(2)})</div>}
    </div>
  )
}

/** Selected zone: density so far, forecasts at +10/+20/+30 with their 80% band, amber and red lines, "now". */
export const ZoneChart = memo(function ZoneChart({ replay, baseline, zoneId, minute: rawMinute }) {
  const minute = Math.max(0, Math.min(replay.T - 1, Number.isFinite(rawMinute) ? rawMinute : 0)) // a throttled minute can lag a replay switch
  const z = replay.zones.find((x) => x.id === zoneId) ?? replay.zones[0]
  const { data, pAmber, yMax } = useMemo(() => {
    const rows = new Map()
    const put = (t, o) => rows.set(t, { ...(rows.get(t) ?? { t }), ...o })
    let top = RED + 1
    for (let t = 0; t <= minute; t++) {
      const d = replay.frames[t].density?.[z.i] ?? 0
      put(t, { d })
      top = Math.max(top, d)
      if (baseline) {
        const bi = baseline.zoneIndex[z.id]
        const b = baseline.frames[t]?.density?.[bi]
        if (b !== undefined) { put(t, { b }); top = Math.max(top, b) }
      }
    }
    const fc = fcOf(replay.frames[minute], z.i, replay.Z)
    if (fc) {
      const now = replay.frames[minute].density?.[z.i] ?? 0
      put(minute, { f: now, band: [now, now], h: 0 })
      replay.horizons.forEach((h, k) => {
        if (minute + h < replay.T + 30) put(minute + h, { f: fc[3 * k], band: [fc[3 * k + 1], fc[3 * k + 2]], h })
        top = Math.max(top, fc[3 * k + 2])
      })
    }
    return { data: [...rows.values()].sort((a, b) => a.t - b.t), pAmber: fc ? fc[9] : null, yMax: Math.ceil(top + 0.3) }
  }, [replay, baseline, z, minute])
  const ticks = []
  for (let t = 0; t < replay.T + 30; t += 60) ticks.push(t)
  return (
    <section className="chart" aria-label="Selected zone density">
      <h2>
        <span className="chart-zone">{z.name}</span>
        <span className="chart-sub">density, people/m²</span>
        <span className="chart-p">P(amber) {pAmber === null ? '—' : `${Math.round(pAmber * 100)}%`}</span>
        <span className="tag-sim">SIMULATED</span>
      </h2>
      <div className="chart-legend">
        <span><i className="key-line" />so far</span>
        <span><i className="key-dash" />forecast +10/+20/+30 min</span>
        <span><i className="key-band" />80% band</span>
        {baseline && <span><i className="key-base" />without (baseline)</span>}
      </div>
      <div className="chart-body">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 8, right: 64, bottom: 0, left: -8 }}>
            <CartesianGrid stroke={GRID} strokeDasharray="2 4" vertical={false} />
            <XAxis dataKey="t" type="number" domain={[0, replay.T + 29]} ticks={ticks} tickFormatter={replay.clock} {...AXIS} />
            <YAxis domain={[0, yMax]} ticks={Array.from({ length: yMax + 1 }, (_, k) => k)} width={44} {...AXIS} />
            <Tooltip content={<ZoneTooltip replay={replay} />} cursor={{ stroke: MUTED, strokeDasharray: '3 3' }} isAnimationActive={false} />
            <Area dataKey="band" stroke="none" fill={FC} fillOpacity={0.22} isAnimationActive={false} connectNulls />
            {baseline && <Line dataKey="b" stroke={MUTED} strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={false} />}
            <Line dataKey="d" stroke={INK} strokeWidth={2} dot={false} isAnimationActive={false} />
            <Line dataKey="f" stroke={FC} strokeWidth={2} strokeDasharray="6 4" dot={{ r: 4, fill: FC, stroke: '#0b0f17', strokeWidth: 2 }} isAnimationActive={false} connectNulls />
            <ReferenceLine y={AMBER} stroke={rgbCss(BANDS[2].rgb)} strokeDasharray="4 3" label={{ value: 'amber 4', position: 'right', fill: INK, fontSize: 13 }} />
            <ReferenceLine y={RED} stroke={rgbCss(BANDS[3].rgb)} strokeDasharray="4 3" label={{ value: 'red 5', position: 'right', fill: INK, fontSize: 13 }} />
            <ReferenceLine x={minute} stroke={INK} label={{ value: `now ${replay.clock(minute)}`, position: 'insideTopLeft', fill: INK, fontSize: 13 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
})

function BarTip({ active, payload }) {
  if (!active || !payload?.length) return null
  const r = payload[0].payload
  return <div className="chart-tip"><b>{r.name}</b><div>{r.minutes} min at or above amber so far</div><div>Now: {r.band} ({r.d.toFixed(2)} people/m²)</div></div>
}

/** The 8 zones with the most minutes at or above amber so far tonight, coloured by their current band. */
export const HotspotChart = memo(function HotspotChart({ replay, minute: rawMinute, selected, onSelect }) {
  const minute = Math.max(0, Math.min(replay.T - 1, Number.isFinite(rawMinute) ? rawMinute : 0))
  const data = useMemo(() => {
    const cum = replay.cum[minute]
    const frame = replay.frames[minute]
    return replay.zones
      .map((z) => ({ id: z.id, name: z.name, minutes: cum[z.i], d: frame.density?.[z.i] ?? 0 }))
      .filter((r) => r.minutes > 0)
      .sort((a, b) => b.minutes - a.minutes || a.id.localeCompare(b.id))
      .slice(0, 8)
      .map((r) => ({ ...r, band: bandOf(r.d).key, fill: rgbCss(bandOf(r.d).rgb) }))
  }, [replay, minute])
  return (
    <section className="chart" aria-label="Hotspot overview">
      <h2>
        <span className="chart-zone">Hotspots so far tonight</span>
        <span className="chart-sub">minutes at or above amber · colour = band now · click a bar</span>
        <span className="tag-sim">SIMULATED</span>
      </h2>
      <div className="chart-body">
        {data.length === 0 ? (
          <p className="chart-empty">No zone has reached amber yet tonight.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" margin={{ top: 4, right: 44, bottom: 0, left: 4 }} barCategoryGap={4}>
              <CartesianGrid stroke={GRID} strokeDasharray="2 4" horizontal={false} />
              <XAxis type="number" allowDecimals={false} {...AXIS} />
              <YAxis type="category" dataKey="name" width={170} interval={0} {...AXIS} tick={{ fill: INK, fontSize: 13 }} />
              <Tooltip content={<BarTip />} cursor={{ fill: 'rgba(255,255,255,0.06)' }} isAnimationActive={false} />
              <Bar dataKey="minutes" radius={[0, 4, 4, 0]} isAnimationActive={false} onClick={(e) => onSelect(e?.payload?.id ?? e?.id)} cursor="pointer" maxBarSize={22}>
                {data.map((r) => <Cell key={r.id} fill={r.fill} stroke={r.id === selected ? '#ffffff' : 'none'} strokeWidth={2} />)}
                <LabelList dataKey="minutes" position="right" fill={INK} fontSize={13} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  )
})
