import { useState } from 'react'
import Title from './Title.jsx'

// The Solutions panel when a pre-event playbook is loaded (recommendations.json from scripts/build_playbook.py, whose
// items carry rewards, hint and timeline): the plans themselves, not the knowledge base's generic rows.
// "Now": the plans the brain picks at this minute (each with its zone badge, the end of the brain's line), with their
// rewards, what each costs the festival, the attendee message and the hint. "Tonight's playbook": every plan by time.

const COST_LABEL = { free: 'free', sponsor: 'sponsor-paid', partner: 'partner-paid', revenue: 'earns money', future: 'future revenue' }
const toMin = (c) => { const [h, m] = String(c ?? '').split(':').map(Number); return (((h * 60 + m - 1080) % 1440) + 1440) % 1440 }
const kbTitle = (kb, id) => {
  const t = kb.find((s) => s.id === id)?.solution ?? ''
  return t.split(/[:,(]/)[0].trim()
}

function Rewards({ r, full }) {
  const rewards = Array.isArray(r.rewards) ? r.rewards : []
  return (
    <>
      <div className="plan-chips">
        {rewards.map((w) => (
          <span key={w.id} className="plan-chip">
            <span className={`cost cost-${w.cost_type}`}>{COST_LABEL[w.cost_type] ?? w.cost_type}</span>{' '}
            <b>{w.role === 'stay' ? 'Stay' : 'Go'}:</b> {w.reward} · {w.spot} {w.start_clock}–{w.end_clock}{w.cap ? ` · first ${w.cap}` : ''}
          </span>
        ))}
      </div>
      {full && rewards.map((w) => w.attendee && <div key={`m${w.id}`} className="d-msg">App and screens: “{w.attendee}”</div>)}
      {r.hint?.text && (
        <div className="plan-hint"><span className="cost cost-free">free</span> <b>Hint</b> {r.hint.push_clock}: “{r.hint.text}”</div>
      )}
    </>
  )
}

function Timeline({ r }) {
  const timeline = Array.isArray(r.timeline) ? r.timeline : []
  if (!timeline.length) return null
  return <ol className="d-timeline">{timeline.map((e, k) => <li key={k}><b>{e.clock}</b> {e.action}</li>)}</ol>
}

function PlanList({ kb, recs, picks, registerBadge, registerRow, listRef, earlier, nowClock, flashKb }) {
  const [open, setOpen] = useState({})
  const toggle = (rank) => setOpen((o) => ({ ...o, [rank]: !o[rank] }))
  const now = toMin(nowClock)
  const nowPlans = picks
    .map((p) => ({ p, r: recs.find((x) => x.rank === p.rank && x.kb_id === p.kb_id) ?? null }))
    .filter((x) => x.r)
  const byTime = [...recs].sort((a, b) => toMin(a.start_clock) - toMin(b.start_clock) || a.rank - b.rank)
  const plansA = recs.filter((r) => r.plan !== 'B').length

  return (
    <section className="solutions" aria-label="Pre-event recommendations">
      <div className="sol-title">
        <h2><Title text="Recommendations" /> <span className="chart-sub">pre-event plans from 100 simulated nights · lines from the brain = what to do now · click a plan for its timeline</span></h2>
        <span className="tag-sim">SIMULATED</span>
      </div>
      {earlier && (
        <p className="sol-earlier">
          Nothing due now · earlier tonight: <b>{earlier.zone}</b> alert {earlier.clock}{earlier.outcome ? ` (${earlier.outcome})` : ''}
          {earlier.kbs.length > 0 && <> → {earlier.kbs.join(', ')}</>}
        </p>
      )}
      <div className="sol-body" ref={listRef}>
        {nowPlans.length > 0 && <div className="plan-section">Now</div>}
        {nowPlans.map(({ p, r }) => (
          <div
            key={p.id} ref={(el) => registerRow(r.kb_id, el)} role="button" tabIndex={0}
            className={`plan-card live${flashKb === r.kb_id ? ' flash' : ''}`}
            onClick={() => toggle(r.rank)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(r.rank) } }}
          >
            <div className="plan-head">
              <b className={`zone-badge zb-${p.level ?? 'amber'} st-${p.status}`} ref={(el) => registerBadge(p.id, el)}>
                {p.zone_short}{p.status === 'next' ? ' · next' : ''}
              </b>
              <span className="plan-tag">Plan {r.plan ?? 'A'}</span>
              <span className="plan-when">{r.start_clock}–{r.end_clock}</span>
              <span className="plan-kb"><b>{r.kb_id}</b> {kbTitle(kb, r.kb_id)}</span>
              {r.cost?.summary && <span className="cost-sum">{r.cost.summary}</span>}
            </div>
            <div className="plan-why">{r.why}</div>
            <Rewards r={r} full />
            {open[r.rank] && <Timeline r={r} />}
          </div>
        ))}
        <div className="plan-section">Tonight's playbook · {recs.length} plans ({plansA} main, {recs.length - plansA} alternatives) by time · not tested in the twin yet</div>
        {byTime.map((r) => {
          const past = toMin(r.end_clock) < now
          const current = toMin(r.start_clock) <= now && now <= toMin(r.end_clock)
          return (
            <div
              key={r.rank} role="button" tabIndex={0} className={`plan-row${past ? ' past' : ''}${current ? ' current' : ''}`}
              onClick={() => toggle(r.rank)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(r.rank) } }}
            >
              <div className="plan-line">
                <span className="plan-when">{r.start_clock}–{r.end_clock}</span>
                <b className="plan-zone">{r.zone_name}</b>
                <span className="plan-tag">{r.plan ?? 'A'}</span>
                <span className={`lvl lvl-${r.pattern?.level ?? 'amber'}`}>{r.pattern?.level ?? ''}</span>
                <span className="plan-kb"><b>{r.kb_id}</b> {kbTitle(kb, r.kb_id)}</span>
                <span className="plan-mini">
                  {(r.rewards ?? []).map((w) => <span key={w.id} className={`cost cost-${w.cost_type}`} title={`${w.reward} · ${COST_LABEL[w.cost_type] ?? w.cost_type}`}>{w.reward.split(/[,(]/)[0].trim()}</span>)}
                </span>
                <span className="plan-nights">{r.pattern?.nights_with_hotspot}/{r.pattern?.nights_total} nights</span>
              </div>
              {open[r.rank] && (
                <div className="plan-detail">
                  <div className="plan-why">{r.why}</div>
                  <Rewards r={r} full />
                  <Timeline r={r} />
                </div>
              )}
            </div>
          )
        })}
      </div>
      <div className="sol-foot"><b>AI recommendation: staff decide</b> · plans rule-based from 100 simulated nights, not yet tested in the twin · SIMULATED</div>
    </section>
  )
}

export default PlanList
