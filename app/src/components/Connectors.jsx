import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'

const visibleIn = (rect, box) => rect.top + rect.height / 2 >= box.top && rect.top + rect.height / 2 <= box.bottom

function bezierLength(x1, y1, c1x, c1y, c2x, c2y, x2, y2) {
  let len = 0
  let px = x1
  let py = y1
  for (let k = 1; k <= 24; k++) {
    const t = k / 24
    const u = 1 - t
    const x = u * u * u * x1 + 3 * u * u * t * c1x + 3 * u * t * t * c2x + t * t * t * x2
    const y = u * u * u * y1 + 3 * u * u * t * c1y + 3 * u * t * t * c2y + t * t * t * y2
    len += Math.hypot(x - px, y - py)
    px = x
    py = y
  }
  return len
}

/**
 * Curved connector from the node on the CROWD PILOT BRAIN core to the matching badge in the solutions list (one id,
 * 'focus', in the dashboard; the component draws one path per id). Recomputed on resize, on any scroll and when
 * `version` changes; hidden when either end is out of view. Live ids get travelling pulses; `burst` sends one bright
 * pulse along the given ids (after Approve).
 */
export default function Connectors({ rootRef, nodesRef, badgesRef, coreRef, listRef, ids, liveIds, burst, version }) {
  const [paths, setPaths] = useState([])
  const frame = useRef(0)

  const measure = useCallback(() => {
    cancelAnimationFrame(frame.current)
    frame.current = requestAnimationFrame(() => {
      const root = rootRef.current
      const list = listRef.current
      const core = coreRef.current
      if (!root || !list || !core) return
      const origin = root.getBoundingClientRect()
      const listBox = list.getBoundingClientRect()
      const coreBox = core.getBoundingClientRect()
      const out = []
      for (const id of ids) {
        const a = nodesRef.current[id]
        const b = badgesRef.current[id]
        if (!a || !b) continue
        const ra = a.getBoundingClientRect()
        const rb = b.getBoundingClientRect()
        if (!visibleIn(ra, coreBox) || !visibleIn(rb, listBox)) continue
        const x1 = ra.right - origin.left + 2
        const y1 = ra.top + ra.height / 2 - origin.top
        const x2 = rb.left - origin.left - 4
        const y2 = rb.top + rb.height / 2 - origin.top
        const dx = Math.max(40, (x2 - x1) / 2)
        out.push({
          id, x1, y1,
          d: `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`,
          len: Math.round(bezierLength(x1, y1, x1 + dx, y1, x2 - dx, y2, x2, y2)),
        })
      }
      setPaths(out)
    })
  }, [rootRef, nodesRef, badgesRef, coreRef, listRef, ids])

  useLayoutEffect(() => { measure() }, [measure, version])

  useEffect(() => {
    const ro = new ResizeObserver(measure)
    if (rootRef.current) ro.observe(rootRef.current)
    if (listRef.current) ro.observe(listRef.current)
    window.addEventListener('resize', measure)
    document.addEventListener('scroll', measure, true)
    const slow = setInterval(measure, 400) // rows grow when a card opens; cheap to re-measure a few rectangles
    return () => {
      clearInterval(slow)
      ro.disconnect()
      window.removeEventListener('resize', measure)
      document.removeEventListener('scroll', measure, true)
      cancelAnimationFrame(frame.current)
    }
  }, [measure, rootRef, listRef])

  return (
    <svg className="connectors" aria-hidden="true">
      <defs>
        <marker id="cp-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" />
        </marker>
        <marker id="cp-arrow-live" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" />
        </marker>
      </defs>
      {paths.map((p) => {
        const live = liveIds.includes(p.id)
        return (
          <g key={p.id} className={live ? 'live' : undefined}>
            <path className="connector-halo" d={p.d} />
            <path className="connector" d={p.d} markerEnd={`url(#cp-arrow${live ? '-live' : ''})`} />
            {live && <path className="connector-flow" d={p.d} />}
            {burst?.ids?.includes(p.id) && <path key={burst.key} className="connector-burst" d={p.d} style={{ '--len': `${p.len}px` }} />}
          </g>
        )
      })}
    </svg>
  )
}
