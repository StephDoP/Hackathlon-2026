import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Night playback. 1× = one simulated minute per real second.
 * tf (a ref) holds the fractional minute for smooth animation; `minute` (state) changes once per simulated minute.
 */
export function usePlayback(T, initial = 0) {
  const tf = useRef(initial)
  const [minute, setMinute] = useState(initial)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const minuteRef = useRef(initial)

  const seek = useCallback((m) => {
    if (!Number.isFinite(m)) return
    const v = Math.max(0, Math.min(T - 1, m))
    tf.current = v
    minuteRef.current = Math.floor(v)
    setMinute(Math.floor(v))
  }, [T])

  useEffect(() => {
    if (!playing) return undefined
    let last = performance.now()
    let id = 0
    const loop = (now) => {
      const dt = Math.min(0.25, (now - last) / 1000)
      last = now
      tf.current = Math.min(T - 1, tf.current + dt * speed)
      const m = Math.floor(tf.current)
      if (m !== minuteRef.current) {
        minuteRef.current = m
        setMinute(m)
      }
      if (tf.current >= T - 1) setPlaying(false)
      else id = requestAnimationFrame(loop)
    }
    id = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(id)
  }, [playing, speed, T])

  /** Play / pause; Play at the last minute of the night starts again from the beginning. */
  const togglePlay = useCallback(() => {
    if (!playing && tf.current >= T - 1) seek(0)
    setPlaying(!playing)
  }, [playing, T, seek])

  return { tf, minute, playing, setPlaying, togglePlay, speed, setSpeed, seek }
}

/** Returns `value`, updated at most every `ms` while `busy` (and at once when not busy). */
export function useThrottled(value, ms, busy) {
  const [out, setOut] = useState(value)
  const lastRef = useRef(0)
  useEffect(() => {
    if (!busy) return undefined
    const wait = Math.max(0, lastRef.current + ms - performance.now())
    const id = setTimeout(() => { lastRef.current = performance.now(); setOut(value) }, wait)
    return () => clearTimeout(id)
  }, [value, ms, busy])
  return busy ? out : value
}
