import { Fragment, memo, useState } from 'react'
import { pickSentence } from '../lib/focus.js'
import { patternSentence, reasonsSentence, testedInTwin } from '../lib/recommendations.js'

// Knowledge base of solutions, kept short: zone badge (where a line from the core lands), ID, solution, level,
// set-up. Everything else (full text, who acts, risks, pull, playbook results, cards) opens on a click.

const dash = (v) => (v === null || v === undefined || v === '' ? '—' : v)
const listText = (v) => (v ? String(v).split(',').map((x) => x.trim()).filter(Boolean).join(', ') : null)
const zoneTypesText = (s) => (s.zone_types?.length ? s.zone_types.map((t) => t.replace(/_/g, ' ')).join(', ') : listText(s.zone_types_text))
/** The solution's name: its text up to the first ":" or " (" ("Hold entry to the over-full zone"). */
const shortTitle = (text) => { const t = String(text ?? ''); const cut = t.search(/:| \(/); return cut > 0 ? t.slice(0, cut) : t }
const n0 = (v) => (Number.isFinite(v) ? Math.round(v).toLocaleString('en-GB') : '—')
const sign = (v) => (Number.isFinite(v) ? `${v > 0 ? '+' : v < 0 ? '−' : '±'}${Math.abs(v)}%` : '—')

function effectLine(r) {
  if (r.fallback) return 'not tested in the twin (rule-based, current night only)'
  if (!testedInTwin(r)) return 'Not tested in the twin yet'
  const e = r.effect ?? {}
  const parts = []
  if (Number.isFinite(e.reduction_pct)) parts.push(`${e.reduction_pct >= 0 ? '−' : '+'}${Math.abs(e.reduction_pct)}% people-minutes above amber`)
  if (Number.isFinite(e.success_nights) && e.test_nights) parts.push(`worked in ${e.success_nights} of ${e.test_nights} test nights`)
  return parts.length ? `${parts.join(', ')} · SIMULATED` : 'no test results in the file'
}

function CardDetail({ card, state, hasBranch, levelMode, onApprove, onDecline }) {
  const e = card.effect ?? {}
  const s = card.solution ?? {}
  return (
    <div className={`card card-${state ?? 'open'}`}>
      <div className="card-head">
        Card {card.id} · {card.zone_name} · <b className={`lvl lvl-${card.level}`}>{card.level}</b> at {dash(card.eta_clock)}
        {Number.isFinite(card.p_amber) && <> · P(amber) {Math.round(card.p_amber * 100)}%</>}
        {' '}· alert {card.clock}{Number.isFinite(card.minutes_ahead) && ` (${card.minutes_ahead} min ahead)`}
      </div>
      {card.reasons?.length > 0 && <ul className="card-reasons">{card.reasons.map((r) => <li key={r}>{r}</li>)}</ul>}
      <div className="card-sol">
        <b>{s.kb_id}</b> {dash(s.text)} · at {dash(s.zone_name ?? s.zone_id)} · set-up {s.setup_min ?? '—'}{s.setup_min !== null && s.setup_min !== undefined ? ' min' : ''} · cap {dash(s.cap)} · {dash(s.who_acts)}
      </div>
      <table className="card-effect">
        <thead><tr><th>Effect (SIMULATED)</th><th>Without</th><th>With</th><th>Change</th></tr></thead>
        <tbody>
          <tr><td>{levelMode ? 'Peak hotspot level' : 'Peak density, people/m²'}</td><td>{dash(e.peak_without)}</td><td>{dash(e.peak_with)}</td><td>{sign(e.peak_change_pct)}</td></tr>
          <tr><td>People-minutes above amber</td><td>{n0(e.people_min_above_amber_without)}</td><td>{n0(e.people_min_above_amber_with)}</td><td /></tr>
          <tr><td>New hotspots elsewhere</td><td>—</td><td>{dash(e.new_hotspots)}</td><td /></tr>
        </tbody>
      </table>
      <div className="card-more">
        {card.side_effects?.length > 0 && <span>Side effects: {card.side_effects.join('; ')}</span>}
        {card.alternatives?.length > 0 && <span>Alternatives: {card.alternatives.map((a) => `${a.kb_id} (${sign(a.peak_change_pct)} peak)`).join(', ')}</span>}
        <span>Roll-outs {dash(e.rollouts)} · response {dash(e.response_rate)}</span>
      </div>
      <div className="card-actions">
        {state === 'approved' && <span className="state ok">Approved · playing the "with" replay</span>}
        {state === 'declined' && <span className="state no">Declined</span>}
        {!hasBranch && <span className="state untested">not tested in the twin</span>}
        <button type="button" className="btn-approve" disabled={!hasBranch || state === 'approved'} onClick={() => onApprove(card)} title={hasBranch ? '' : 'Not tested in the twin: no "with" replay for this card'}>Approve</button>
        <button type="button" className="btn-decline" disabled={state === 'declined'} onClick={() => onDecline(card)}>Decline</button>
      </div>
      <div className="card-label">{card.label ?? 'SIMULATED · AI recommendation: staff decide'}</div>
    </div>
  )
}

function SolutionsList({ kb, recs, picks, cards, branches, levelMode, cardState, onApprove, onDecline, registerRow, registerBadge, listRef, flashKb, liveKb, disclosure, dropped }) {
  const [open, setOpen] = useState({})
  const [openCard, setOpenCard] = useState({})
  const by = (list, key) => {
    const out = {}
    for (const x of list) { const k = key(x); if (k) (out[k] ??= []).push(x) }
    return out
  }
  const picksByKb = by(picks, (p) => p.kb_id)
  const recsByKb = by(recs, (r) => r.kb_id)
  const cardsByKb = by(cards, (c) => c.solution?.kb_id ?? '?')
  const known = new Set(kb.map((s) => s.id))
  const orphans = Object.keys(cardsByKb).filter((k) => !known.has(k)).map((k) => ({ id: k, solution: cardsByKb[k][0].solution?.text ?? '(not in the knowledge base)', orphan: true }))
  const rows = [...orphans, ...kb]
  const toggle = (id) => setOpen((o) => ({ ...o, [id]: !o[id] }))

  return (
    <section className="solutions" aria-label="Knowledge base of solutions">
      <div className="sol-title">
        <h2>Solutions <span className="chart-sub">lines from the brain = what to do now · click a row for details</span></h2>
        <span className="tag-sim">SIMULATED</span>
      </div>
      <div className="sol-grid sol-head" role="row">
        <span title="Zone where the solution applies now (a dashed badge: the next expected hotspot)">Zone</span><span>ID</span><span>Solution</span><span>Level</span><span>Set-up</span><span />
      </div>
      <div className="sol-body" ref={listRef}>
        {rows.map((s) => {
          const pp = picksByKb[s.id] ?? []
          const rr = recsByKb[s.id] ?? []
          const cs = cardsByKb[s.id] ?? []
          const isOpen = Boolean(open[s.id])
          return (
            <div key={s.id} ref={(el) => registerRow(s.id, el)} className={`sol-row${pp.length ? ' picked' : ''}${liveKb.has(s.id) ? ' live' : ''}${flashKb === s.id ? ' flash' : ''}`}>
              <div
                className="sol-grid sol-main" role="button" tabIndex={0} aria-expanded={isOpen}
                onClick={() => toggle(s.id)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(s.id) } }}
              >
                <span className="zones">
                  {pp.map((p) => (
                    <b key={p.id} className={`zone-badge zb-${p.level ?? 'amber'} st-${p.status}`} ref={(el) => registerBadge(p.id, el)} title={pickSentence(p)}>
                      {p.zone_short}{p.status === 'next' ? ' · next' : ''}
                    </b>
                  ))}
                </span>
                <span className="sid">{s.id}</span>
                <span className="stext">
                  <span title={s.solution ?? ''}>{shortTitle(s.solution) || '—'}</span>
                  {cs.map((c) => (
                    <button
                      key={c.id} type="button" className={`card-chip${cardState[c.id] ? ` is-${cardState[c.id]}` : ' is-new'}`} aria-expanded={Boolean(openCard[c.id])}
                      onClick={(e) => { e.stopPropagation(); setOpenCard((o) => ({ ...o, [c.id]: !o[c.id] })) }}
                      title={`Card ${c.id} · ${c.zone_name} ${c.level}${c.eta_clock ? ` at ${c.eta_clock}` : ''}`}
                    >
                      Card {c.id}{cardState[c.id] ? ` · ${cardState[c.id]}` : ''}
                    </button>
                  ))}
                </span>
                <span className={`lvl lvl-${s.alert_level}`}>{dash(s.alert_level)}</span>
                <span>{s.setup_min === null || s.setup_min === undefined ? '—' : `${s.setup_min} min`}</span>
                <span className="chev" aria-hidden="true">{isOpen ? '▾' : '▸'}</span>
              </div>
              {cs.filter((c) => openCard[c.id]).map((c) => (
                <Fragment key={c.id}>
                  <CardDetail card={c} state={cardState[c.id]} hasBranch={Boolean(branches[c.id])} levelMode={levelMode} onApprove={onApprove} onDecline={onDecline} />
                </Fragment>
              ))}
              {isOpen && (
                <div className="sol-detail">
                  <p>{dash(s.solution)}</p>
                  {pp.map((p) => <p key={p.id} className="d-now">Now: {pickSentence(p)}</p>)}
                  <p><b>Who:</b> {dash(s.who_acts)}</p>
                  <p><b>For:</b> {dash(listText(s.trigger))} · <b>zones:</b> {dash(zoneTypesText(s))}</p>
                  <p><b>Pull:</b> {dash(s.pull)}{s.cap ? <> · <b>cap:</b> {s.cap}</> : null} · <b>risks:</b> {dash(s.risks)}</p>
                  {rr.map((r) => (
                    <p key={r.rank} className="d-playbook">
                      <b>Playbook:</b> {r.zone_name} {r.start_clock}–{r.end_clock}{r.action_zone_name ? ` at ${r.action_zone_name}` : ''}.{' '}
                      <b>Pattern:</b> {patternSentence(r) || '—'} {reasonsSentence(r)}{' '}
                      <b>Effect:</b> {testedInTwin(r) || r.fallback ? `${effectLine(r)}.` : <span className="untested">{effectLine(r)}</span>}
                    </p>
                  ))}
                </div>
              )}
            </div>
          )
        })}
      </div>
      <div className="sol-foot">
        <span>AI recommendation: staff decide</span>
        <span className="sol-disclosure">{disclosure}</span>
        {dropped > 0 && <span className="sol-dropped">{dropped} invalid item(s) skipped</span>}
      </div>
    </section>
  )
}

export default memo(SolutionsList)
