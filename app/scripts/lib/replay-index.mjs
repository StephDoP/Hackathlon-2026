// Writes app/public/replays/index.json: the replays the header can switch between.
// "With" branches (named in another replay's `branches`, or *_with_*.json) are left out:
// they are opened by Approve on a card.
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { REPLAY_DIR, REPLAY_INDEX } from '../../src/config.js'
import { PUBLIC_DIR, readText, writeJson } from './io.mjs'

const order = (r) => (r.file === 'demo.json' ? 0 : r.sample ? 2 : 1)

export function writeReplayIndex() {
  const dir = join(PUBLIC_DIR, REPLAY_DIR)
  const files = readdirSync(dir).filter((f) => f.endsWith('.json') && f !== REPLAY_INDEX)
  const replays = []
  const branchFiles = new Set()
  for (const file of files) {
    let meta
    let branches
    try {
      const json = JSON.parse(readText(join(dir, file)))
      meta = json.meta ?? {}
      branches = json.branches ?? {}
    } catch (e) {
      console.warn(`  skipped ${file}: not valid JSON (${e.message})`)
      continue
    }
    Object.values(branches).forEach((b) => branchFiles.add(b))
    replays.push({ file, night: meta.night ?? null, date: meta.date ?? null, sample: Boolean(meta.sample), unseen: Boolean(meta.unseen), branch_of: meta.branch_of ?? null })
  }
  const list = replays
    .filter((r) => !branchFiles.has(r.file) && !r.branch_of && !/_with_/.test(r.file))
    .sort((a, b) => order(a) - order(b) || a.file.localeCompare(b.file))
    .map(({ branch_of: _b, ...r }) => r)
  writeJson(join(dir, REPLAY_INDEX), { label: 'SIMULATED', replays: list }, { pretty: true })
  console.log(`  replays/${REPLAY_INDEX}: ${list.map((r) => r.file).join(', ') || '(none)'}`)
  return list
}
