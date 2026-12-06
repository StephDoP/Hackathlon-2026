---
name: repo-scout
description: Find and vet open-source repos, models and APIs before the team builds on them. Checks GitHub stars, licence (code and weights), last push, archived status, Windows and 8 GB GPU fit, install pain, and API pricing and limits, then records the verdict as a repo card. Use it when someone asks "is there a repo for X", "which library should we use", "can we use Y", "will it run on my laptop" or "what's the licence", names a GitHub repo or Hugging Face model, or is about to add any new dependency during the build.
---

# repo-scout: vet before you build on it

In 24 hours there is no time for a dependency that won't install on Windows, needs 24 GB of VRAM, was archived last year, or has a licence that kills the organiser's interest in turning the project into a product. Ten minutes of vetting prevents all of that.

## Procedure

1. **Pin down the capability.** One sentence: what input becomes what output, how fast, on whose machine.
2. **Find candidates.** Check `hackstage-brain/05-Tech/repo-catalog.md` first (verified 2026-12-05), then search the web and GitHub for 2 to 4 more.
3. **Get metadata from GitHub.** This is fast and reliable, and renamed repos resolve to their new name:

   ```bash
   gh api repos/OWNER/REPO --jq '[.full_name,.stargazers_count,.license.spdx_id,.pushed_at[0:10],.archived]|@tsv'
   gh api repos/OWNER/REPO/readme -H "Accept: application/vnd.github.raw" | grep -inE "windows|cuda|vram|requirements|install"
   ```

4. **Check platform fit.** The owner's laptop is Windows 11 with an RTX 4060 Laptop GPU (8 GB) and 64 GB RAM; teammates' machines are listed in `08-Team/team.md`. Flag Linux-only builds (e.g. NATTEN for all-in-one, which needs WSL2), pinned CUDA versions and VRAM needs. If it won't fit, look for a hosted version (fal.ai, Replicate, Gemini) and note the cost.
5. **Check the licence, for code and weights separately.**

   | Licence | What it means for us |
   |---|---|
   | MIT, BSD, Apache-2.0, ISC, Unlicense, CC0 | Fine |
   | LGPL | Fine as a dynamically linked dependency |
   | GPL-3.0 | Fine for internal tools; think before shipping it inside a product |
   | AGPL-3.0 | Avoid in the core (network copyleft), e.g. ultralytics, essentia, postiz |
   | Custom, NOASSERTION, or non-commercial weights | Read the LICENSE and flag it to the team (e.g. the Remotion company licence, InsightFace models, LTX-2 weight terms) |
   | No licence file (common for datasets) | Research and demo use only; say so |

6. **Smoke test, if time allows.** Run the tool as-is from its own CLI on one sample file and time it. Before the event this counts as environment testing and is allowed; writing our own project code is not. Keep smoke tests to the tool's own commands, outside the repo.
7. **Give a verdict:** Use, Use via API, or Avoid, with a one-line reason. Write `05-Tech/repos/<repo-name>.md` from `Templates/repo-card.md` and update the catalogue row.

## Rules of thumb

- Import, don't fork. Use repos as dependencies and write our own glue during the event. List every component in the README's third-party table: the rules say project code is written during the hackathon, and the judges will ask what we built.
- Prefer active repos (pushed within about 6 months) unless the code is small and stable.
- One solid library beats three half-working ones.
