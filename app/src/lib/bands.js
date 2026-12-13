import { BANDS } from '../config.js'

export function bandIndex(density) {
  let i = 0
  for (let k = 0; k < BANDS.length; k++) if (density >= BANDS[k].min) i = k
  return i
}

export const bandOf = (density) => BANDS[bandIndex(density)]

export const rgbCss = (rgb, a = 1) => `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, ${a})`
