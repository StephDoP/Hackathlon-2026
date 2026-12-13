// Small helpers shared by the data scripts: paths, CSV and Markdown tables, JSON output, arguments.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

export const APP_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..')
export const REPO_DIR = resolve(APP_DIR, '..')
export const PUBLIC_DIR = join(APP_DIR, 'public')

export const readText = (p) => readFileSync(p, 'utf8').replace(/^﻿/, '')

export function writeJson(p, obj, { pretty = false } = {}) {
  mkdirSync(dirname(p), { recursive: true })
  writeFileSync(p, JSON.stringify(obj, null, pretty ? 2 : 0) + '\n', 'utf8')
}

/** RFC 4180 CSV → array of objects keyed by the header row. */
export function parseCsv(text) {
  const rows = []
  let row = []
  let cell = ''
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++ }
      else if (c === '"') quoted = false
      else cell += c
    } else if (c === '"') quoted = true
    else if (c === ',') { row.push(cell); cell = '' }
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++
      row.push(cell); cell = ''
      if (row.some((v) => v !== '')) rows.push(row)
      row = []
    } else cell += c
  }
  if (cell !== '' || row.length) { row.push(cell); if (row.some((v) => v !== '')) rows.push(row) }
  const [header, ...body] = rows
  return body.map((r) => Object.fromEntries(header.map((h, k) => [h.trim(), (r[k] ?? '').trim()])))
}

/** First Markdown pipe table after `heading` → array of objects keyed by the header cells. */
export function parseMarkdownTable(text, heading) {
  const lines = text.split(/\r?\n/)
  let i = heading ? lines.findIndex((l) => l.trim().toLowerCase() === heading.toLowerCase()) : 0
  if (i < 0) throw new Error(`Heading "${heading}" not found`)
  while (i < lines.length && !lines[i].trim().startsWith('|')) i++
  const split = (l) => l.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim())
  const header = split(lines[i])
  const out = []
  for (let k = i + 2; k < lines.length && lines[k].trim().startsWith('|'); k++) {
    const cells = split(lines[k])
    out.push(Object.fromEntries(header.map((h, j) => [h, cells[j] ?? ''])))
  }
  return out
}

/** --name value, --name=value, or npm's npm_config_<name> (PowerShell can drop the `--` before script arguments). */
export function arg(name, fallback) {
  const argv = process.argv.slice(2)
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === `--${name}` && argv[i + 1] !== undefined) return argv[i + 1]
    if (argv[i].startsWith(`--${name}=`)) return argv[i].slice(name.length + 3)
  }
  const env = process.env[`npm_config_${name.replace(/-/g, '_')}`]
  if (env === 'true') return argv.find((a) => !a.startsWith('--')) ?? fallback // `npm run x --seed 2` gives npm_config_seed=true and "2"
  return env !== undefined && env !== '' ? env : fallback
}

export function mustExist(p, hint) {
  if (!existsSync(p)) {
    console.error(`Missing ${p}${hint ? `\n${hint}` : ''}`)
    process.exit(1)
  }
  return p
}
