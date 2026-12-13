// Clock helpers. A night starts at meta.start_clock ("18:00"); frame t is minutes since then.

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const CLOCK_RE = /^([01]\d|2[0-3]):([0-5]\d)$/

export const isClock = (s) => typeof s === 'string' && CLOCK_RE.test(s)

export function clockToMin(s) {
  const m = CLOCK_RE.exec(s ?? '')
  return m ? Number(m[1]) * 60 + Number(m[2]) : null
}

export function minToClock(totalMin) {
  const m = ((Math.round(totalMin) % 1440) + 1440) % 1440
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`
}

/** Clock at frame t of a night that starts at startClock. Passes midnight correctly. */
export const clockAt = (startClock, t) => minToClock((clockToMin(startClock) ?? 0) + t)

/** Frame minute of a clock inside a night (clocks before the start belong to the next day). */
export function tOfClock(startClock, clock) {
  const s = clockToMin(startClock) ?? 0
  const c = clockToMin(clock)
  return c === null ? null : (c - s + 1440) % 1440
}

/** "Sat 18 Jul 2026" for frame t; the calendar day moves on after midnight. Null without a valid ISO date. */
export function dayLabel(isoDate, startClock, t) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate ?? '')
  if (!m) return null
  const daysAfter = Math.floor(((clockToMin(startClock) ?? 0) + t) / 1440)
  const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]) + daysAfter))
  return `${DAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`
}
