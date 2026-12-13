import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import BrainCore from './components/BrainCore.jsx'
import { HotspotChart, ZoneChart } from './components/Charts.jsx'
import Connectors from './components/Connectors.jsx'
import Header from './components/Header.jsx'
import MapView from './components/MapView.jsx'
import SolutionsList from './components/SolutionsList.jsx'
import { loadBaseMap } from './lib/basemap.js'
import { loadKb, loadMapMeta, loadRecommendations, loadReplay, loadReplayIndex, loadSite } from './lib/data.js'
import { focusPicks, pickSentence } from './lib/focus.js'
import { fallbackRecommendations, recDisclosure, recSummary, validateRecommendations } from './lib/recommendations.js'
import { activeAlerts, prepareReplay } from './lib/replay.js'
import { tOfClock } from './lib/time.js'
import { usePlayback, useThrottled } from './lib/usePlayback.js'

/** First alert's zone; else the first recommendation on a scored zone; else the first scored zone. */
function defaultZone(replay, recs) {
  const scored = (id) => replay.zones[replay.zoneIndex[id]]?.scored
  return replay.alerts[0]?.zone_id
    ?? recs.find((r) => scored(r.zone_id))?.zone_id
    ?? replay.zones.find((z) => z.scored)?.id
    ?? replay.zones[0].id
}

/** Inter Tight is bundled (src/assets/fonts); wait for the weights the map labels use. Never blocks on failure. */
function loadFonts() {
  if (!document.fonts?.load) return Promise.resolve()
  return Promise.all(['400 15px "Inter Tight"', '800 15px "Inter Tight"', '900 16px "Orbitron"'].map((f) => document.fonts.load(f))).catch(() => {})
}

async function boot() {
  const [site, kb, mapMeta, recsRaw, replays] = await Promise.all([loadSite(), loadKb(), loadMapMeta(), loadRecommendations(), loadReplayIndex()])
  // The map (map.svg's night copy, else map_clean.png) and the UI font, so map labels are drawn in it from the start.
  const [baseMap] = await Promise.all([loadBaseMap(mapMeta), loadFonts()])
  const params = new URLSearchParams(window.location.search)
  const file = params.get('replay') ?? replays[0].file
  const first = prepareReplay(await loadReplay(file), site, file)
  const t = params.get('t') ? tOfClock(first.start, params.get('t')) : 0
  return { site, kb, mapMeta, baseMap, recsRaw, replays, first, initialMinute: Math.min(first.T - 1, t ?? 0) }
}

export default function App() {
  const [state, setState] = useState({ status: 'loading' })
  useEffect(() => {
    boot().then((data) => setState({ status: 'ready', data })).catch((e) => setState({ status: 'error', message: e.message }))
  }, [])
  if (state.status === 'loading') return <div className="splash">Loading CROWD PILOT · SIMULATED…</div>
  if (state.status === 'error') {
    return (
      <div className="splash error">
        <h1>CROWD PILOT could not load its data</h1>
        <p>{state.message}</p>
        <p>From <code>app/</code> run <code>npm run prepare-data</code>, then <code>npm run make-sample -- --seed 1</code> (or copy a replay into <code>public/replays/</code>), then reload.</p>
      </div>
    )
  }
  return <Dashboard data={state.data} />
}

function Dashboard({ data }) {
  const { site, kb, mapMeta, baseMap, recsRaw, replays } = data
  const [base, setBase] = useState(data.first)
  const [active, setActive] = useState(data.first)
  const [approved, setApproved] = useState(null)
  const [cardState, setCardState] = useState({})
  const [toast, setToast] = useState(null)
  const [flashKb, setFlashKb] = useState(null)
  const [approvePulse, setApprovePulse] = useState(null)
  const [fullReal, setFullReal] = useState(false) // the map cell is in browser full screen
  const [fullCss, setFullCss] = useState(false) // fallback where the Fullscreen API is refused: the cell covers the window
  const playback = usePlayback(active.T, data.initialMinute)
  const { minute, playing, seek, setPlaying, setSpeed, togglePlay } = playback
  const chartMinute = useThrottled(minute, 250, playing)

  const zonesById = useMemo(() => Object.fromEntries(site.zones.map((z) => [z.id, z])), [site])
  const kbById = useMemo(() => Object.fromEntries(kb.map((s) => [s.id, s])), [kb])

  const recInfo = useMemo(() => {
    const v = validateRecommendations(recsRaw, kbById, zonesById)
    if (v.ok) return { mode: 'file', ...v }
    return { mode: 'fallback', reason: v.reason, dropped: v.dropped, meta: {}, recs: fallbackRecommendations(base, kb, zonesById) }
  }, [recsRaw, kbById, zonesById, base, kb])

  // Selected zone at start: the first alert's zone, then the playbook's first scored zone, then the first scored zone.
  const [selectedZone, setSelectedZone] = useState(() => defaultZone(data.first, recInfo.recs))

  // Each replay file is fetched and prepared once (demo.json can be 15 MB): switching back, or Approve after Back, reuses it.
  const replayCache = useRef(new Map([[data.first.file, data.first]]))
  const getReplay = useCallback(async (file) => {
    const hit = replayCache.current.get(file)
    if (hit) return hit
    const r = prepareReplay(await loadReplay(file), site, file)
    replayCache.current.set(file, r)
    return r
  }, [site])

  // Current alerts.
  const alertsNow = useMemo(() => activeAlerts(active, minute), [active, minute])

  // What the core points at (src/lib/focus.js): up to 3 solutions for the zones crowding now, one per zone first, then
  // more for the most urgent zone; before the next expected hotspot, the playbook's pick. One node and one line each.
  const approvedFocus = useMemo(() => {
    const card = approved ? base.cardsById[approved] : null
    if (!card) return null
    const alert = base.alerts.find((a) => a.card === card.id)
    return { card, until_t: alert?.end_t ?? card.t_min + 60 }
  }, [approved, base])
  const picksKey = JSON.stringify(focusPicks({ replay: active, minute, alertsNow, kb, kbById, zonesById, recs: recInfo.recs, approved: approvedFocus }))
  const picks = useMemo(() => JSON.parse(picksKey), [picksKey])
  // When nothing is due now: the latest alert so far, its outcome once known, and the plans for its zone.
  const lastAlert = active.alerts.filter((a) => a.t <= minute).at(-1) ?? null
  const earlierKey = lastAlert ? `${lastAlert.t}:${lastAlert.zone_id}:${lastAlert.reveal_t !== null && lastAlert.reveal_t !== undefined && minute >= lastAlert.reveal_t}` : ''
  const earlier = useMemo(() => {
    if (!lastAlert) return null
    const known = lastAlert.reveal_t !== null && lastAlert.reveal_t !== undefined && minute >= lastAlert.reveal_t
    return {
      clock: active.clock(lastAlert.t), zone: lastAlert.zone_name ?? active.zones[lastAlert.i]?.name ?? lastAlert.zone_id,
      outcome: known ? lastAlert.outcome_label?.text ?? null : null,
      kbs: [...new Set(recInfo.recs.filter((r) => r.zone_id === lastAlert.zone_id).map((r) => r.kb_id))],
    }
  }, [earlierKey, recInfo.recs]) // eslint-disable-line react-hooks/exhaustive-deps
  // On the core the nodes follow the rows' order (the list is sorted by id), so the lines don't cross.
  const corePicks = useMemo(() => {
    const at = Object.fromEntries(kb.map((s, k) => [s.id, k]))
    return [...picks].sort((a, b) => (at[a.kb_id] ?? -1) - (at[b.kb_id] ?? -1) || a.order - b.order)
  }, [picks, kb])
  const pickIds = useMemo(() => picks.map((p) => p.id), [picks])
  const focusLive = useMemo(() => new Set(pickIds), [pickIds])
  const liveKb = useMemo(() => new Set(picks.map((p) => p.kb_id)), [picks])
  const alertLevel = alertsNow.some((a) => a.level === 'red') ? 'red' : alertsNow.length ? 'amber' : null
  const summary = useMemo(() => recSummary(recInfo), [recInfo])
  const disclosure = useMemo(() => recDisclosure(recInfo), [recInfo])
  const ariaText = useMemo(
    () => `CROWD PILOT BRAIN. ${picks.length ? picks.map(pickSentence).join(' ') : 'No hotspot now or expected for the rest of the night.'} ${summary} ${disclosure}.`,
    [picks, summary, disclosure],
  )

  const visibleKey = base.cards.filter((c) => c.t_min <= minute).map((c) => c.id).join(',')
  const visibleCards = useMemo(() => base.cards.filter((c) => visibleKey.split(',').includes(c.id)), [base, visibleKey])

  // Refs for the lines between the core's nodes and the rows' zone badges (one id per pick).
  const rootRef = useRef(null)
  const listRef = useRef(null)
  const coreRef = useRef(null)
  const nodesRef = useRef({})
  const badgesRef = useRef({})
  const rowsRef = useRef({})
  const registerNode = useCallback((id, el) => { nodesRef.current[id] = el }, [])
  const registerBadge = useCallback((id, el) => { badgesRef.current[id] = el }, [])
  const registerRow = useCallback((id, el) => { rowsRef.current[id] = el }, [])

  const pickFocus = useCallback((f) => {
    setSelectedZone(f.zone_id)
    const row = f.kb_id && rowsRef.current[f.kb_id]
    if (row) {
      row.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
      setFlashKb(f.kb_id)
      setTimeout(() => setFlashKb(null), 1400)
    }
  }, [])

  // Keep the most urgent pick's row in view, so its line can be drawn, whenever it changes.
  const focusKb = picks[0]?.kb_id ?? null
  useEffect(() => {
    if (focusKb) rowsRef.current[focusKb]?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [focusKb])

  const approve = useCallback(async (card) => {
    const file = base.branches[card.id]
    try {
      const branch = await getReplay(file)
      setActive(branch)
      setCardState((s) => {
        const next = { ...s, [card.id]: 'approved' }
        if (approved && approved !== card.id) delete next[approved]
        return next
      })
      setApproved(card.id)
      setApprovePulse({ key: performance.now(), ids: [`${card.zone_id}:${card.solution?.kb_id}`] }) // the approved solution's line (src/lib/focus.js)
      rowsRef.current[card.solution?.kb_id]?.scrollIntoView({ block: 'start', behavior: 'smooth' }) // bring its badge and connector into view
      setSelectedZone(card.zone_id)
      seek(card.t_min)
      setPlaying(true)
    } catch (e) {
      setToast(`Could not open the "with" replay ${file}: ${e.message}`)
    }
  }, [base, getReplay, approved, seek, setPlaying])

  const decline = useCallback((card) => {
    setCardState((s) => ({ ...s, [card.id]: 'declined' }))
    if (approved === card.id) { setActive(base); setApproved(null) }
  }, [approved, base])

  const backToBase = useCallback(() => {
    setActive(base)
    setCardState((s) => { const next = { ...s }; delete next[approved]; return next })
    setApproved(null)
  }, [base, approved])

  const pickReplay = useCallback(async (file) => {
    try {
      const r = await getReplay(file)
      setBase(r)
      setActive(r)
      setApproved(null)
      setCardState({})
      setSelectedZone((cur) => r.alerts[0]?.zone_id ?? (r.zoneIndex[cur] !== undefined ? cur : defaultZone(r, [])))
      seek(0)
      setPlaying(false)
    } catch (e) {
      setToast(`Could not open ${file}: ${e.message}`)
    }
  }, [getReplay, seek, setPlaying])

  // Map on the whole screen, with the header (clock, timeline, play) kept: Fullscreen API on the map cell,
  // or a fixed full-window cell where the browser refuses it (some embedded views). F or the button toggles; Esc leaves.
  const mapCellRef = useRef(null)
  const mapFull = fullReal || fullCss
  const toggleMapFull = useCallback(async () => {
    const el = mapCellRef.current
    if (!el) return
    if (document.fullscreenElement) { await document.exitFullscreen().catch(() => {}); return }
    if (fullCss) { setFullCss(false); return }
    try {
      if (!el.requestFullscreen) throw new Error('no Fullscreen API')
      await el.requestFullscreen({ navigationUI: 'hide' })
    } catch {
      setFullCss(true)
    }
  }, [fullCss])
  useEffect(() => {
    const onChange = () => setFullReal(Boolean(mapCellRef.current) && document.fullscreenElement === mapCellRef.current)
    document.addEventListener('fullscreenchange', onChange)
    return () => document.removeEventListener('fullscreenchange', onChange)
  }, [])

  useEffect(() => {
    if (!toast) return undefined
    const id = setTimeout(() => setToast(null), 6000)
    return () => clearTimeout(id)
  }, [toast])

  // Keyboard: space play/pause, arrows ±1 min (shift ±10), 1 / 2 / 3 for 1× 5× 20×.
  useEffect(() => {
    const onKey = (e) => {
      const tag = e.target.tagName
      if (['INPUT', 'SELECT', 'TEXTAREA', 'BUTTON'].includes(tag)) return
      if (e.code === 'Space') { e.preventDefault(); togglePlay() }
      else if (e.key === 'ArrowRight') seek(playback.tf.current + (e.shiftKey ? 10 : 1))
      else if (e.key === 'ArrowLeft') seek(playback.tf.current - (e.shiftKey ? 10 : 1))
      else if (e.key === '1') setSpeed(1)
      else if (e.key === '2') setSpeed(5)
      else if (e.key === '3') setSpeed(20)
      else if (e.key === 'f' || e.key === 'F') toggleMapFull()
      else if (e.key === 'Escape' && fullCss) setFullCss(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [seek, setSpeed, togglePlay, playback.tf, toggleMapFull, fullCss])

  return (
    <div className="app" ref={rootRef}>
      <div className="cell cell-charts">
        <ZoneChart replay={active} baseline={approved ? base : null} zoneId={selectedZone} minute={chartMinute} />
        <HotspotChart replay={active} minute={chartMinute} selected={selectedZone} onSelect={setSelectedZone} />
      </div>
      <div className={`cell cell-map${fullCss ? ' map-max' : ''}`} ref={mapCellRef}>
        <Header
          replay={active} base={base} minute={minute} playback={playback} replays={replays} currentFile={base.file}
          onPickReplay={pickReplay}
        />
        <MapView
          site={site} mapMeta={mapMeta} baseMap={baseMap} replay={active} tfRef={playback.tf} minute={minute}
          playing={playing} speed={playback.speed} selectedZone={selectedZone} onSelectZone={setSelectedZone} alerts={alertsNow}
          fullscreen={mapFull} onToggleFullscreen={toggleMapFull}
        />
        {approved && (
          <div className="badge-with" role="status">
            WITH {approved} · approved · from {base.cardsById[approved]?.clock ?? '—'}
            <button type="button" onClick={backToBase}>Back to without</button>
          </div>
        )}
      </div>
      <div className="cell cell-brain" ref={coreRef}>
        <BrainCore
          picks={corePicks} focusLive={focusLive} alertLevel={alertLevel} playing={playing} speed={playback.speed} minute={minute}
          approvePulse={approvePulse} summary={summary} ariaText={ariaText} onPick={pickFocus} registerNode={registerNode} selectedZone={selectedZone}
        />
      </div>
      <div className="cell cell-list">
        <SolutionsList
          kb={kb} recs={recInfo.recs} picks={picks} cards={visibleCards} branches={base.branches} levelMode={base.hasLevel} cardState={cardState}
          onApprove={approve} onDecline={decline} registerRow={registerRow} registerBadge={registerBadge} listRef={listRef} flashKb={flashKb}
          liveKb={liveKb} disclosure={disclosure} dropped={recInfo.dropped} earlier={picks.length ? null : earlier} nowClock={active.clock(minute)}
        />
      </div>
      <Connectors
        rootRef={rootRef} nodesRef={nodesRef} badgesRef={badgesRef} coreRef={coreRef} listRef={listRef}
        ids={pickIds} liveIds={pickIds} burst={approvePulse} version={`${visibleKey}|${flashKb}|${approved}|${picksKey}`}
      />
      {toast && <div className="toast" role="status">{toast}</div>}
      <footer className="app-foot">Prototype for NIBIRU · SIMULATED data · not an official NIBIRU product</footer>
    </div>
  )
}
