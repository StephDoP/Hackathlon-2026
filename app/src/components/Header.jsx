import { dayLabel } from '../lib/time.js'

const SPEEDS = [1, 5, 20]
const TICK_EVERY = 60

function PlayIcon({ playing }) {
  return playing ? (
    <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="4" y="3" width="4" height="14" rx="1" /><rect x="12" y="3" width="4" height="14" rx="1" /></svg>
  ) : (
    <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 3l12 7-12 7z" /></svg>
  )
}

export default function Header({ replay, base, minute, playback, replays, currentFile, onPickReplay }) {
  const { meta, start, T } = replay
  const day = dayLabel(meta.date, start, minute) ?? `Night ${meta.night ?? '—'}`
  const sample = Boolean(base.meta.sample)
  const unseen = Boolean(base.meta.unseen)
  const badge = unseen ? 'UNSEEN NIGHT · SIMULATED' : sample ? 'SAMPLE · SIMULATED' : 'SIMULATED'
  const models = base.models
  const ticks = []
  for (let t = 0; t <= T - TICK_EVERY / 2; t += TICK_EVERY) ticks.push(t)
  ticks.push(T) // the night's end (03:30) replaces a tick that would sit too close to it
  return (
    <header className="header">
      <div className="header-row">
        <div className="clock" aria-live="off">
          <span className="clock-day">{day}</span>
          <span className="clock-sep"> · </span>
          <span className="clock-time">{replay.clock(minute)}</span>
        </div>
        <div className="header-meta">
          {!models && <span className="night-id">Night {base.meta.night ?? '—'}</span>}
          <span className="badge-sim" title={unseen ? 'A night the forecasting models never saw in training · SIMULATED' : undefined}>{badge}</span>
        </div>
        <div className="controls">
          <button type="button" className="btn-play" onClick={playback.togglePlay} aria-label={playback.playing ? 'Pause' : 'Play'} title="Play / pause (space)">
            <PlayIcon playing={playback.playing} />
          </button>
          <div className="speeds" role="group" aria-label="Speed">
            {SPEEDS.map((s) => (
              <button key={s} type="button" className={playback.speed === s ? 'on' : ''} onClick={() => playback.setSpeed(s)}>{s}×</button>
            ))}
          </div>
          {replays.length > 1 && (
            <select value={currentFile} onChange={(e) => onPickReplay(e.target.value)} aria-label="Replay">
              {replays.map((r) => <option key={r.file} value={r.file}>{r.file}</option>)}
            </select>
          )}
        </div>
      </div>
      {models && (
        <div className="fc-line" title={`${models.text}${models.run ? ` · model run ${models.run}` : ''}`}>
          Night {base.meta.night ?? '—'} · {models.text}
        </div>
      )}
      <div className="slider-row">
        <input
          type="range" min={0} max={T - 1} step={1} value={minute} aria-label="Time of night"
          onChange={(e) => playback.seek(Number(e.target.value))}
        />
        <div className="slider-ticks">
          {ticks.map((t) => <span key={t} style={{ left: `${Math.min(100, (t / (T - 1)) * 100)}%` }}>{replay.clock(t)}</span>)}
        </div>
      </div>
    </header>
  )
}
