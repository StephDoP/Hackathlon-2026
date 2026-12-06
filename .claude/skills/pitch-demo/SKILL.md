---
name: pitch-demo
description: Build and rehearse the final Hackstage pitch and live demo, including the 3-minute story, the demo spine, a slide outline, a recorded backup video and jury Q&A on rights, AI Act labelling, cost, scale and data honesty. Use it when the user says "pitch", "demo", "slides", "deck", "rehearse", "script", "what will the jury ask", "one-liner", "elevator pitch" or "backup video", or when the build enters its last 8 hours, even if they just ask "are we ready?".
---

# pitch-demo: win the room in 3 minutes

The jury sees the product for a few minutes, after 24 hours of work they never saw. Everything they score comes from that window: a clear problem stated in their own numbers, a demo that works, one proof that it improves, and a believable next step. Build the pitch around the demo spine, not around the architecture.

## Inputs

- Jury map: `hackstage-brain/01-Brief/jury.md` (who cares about what).
- The chosen idea card (`03-Ideas/`), experiment notes (`05-Tech/experiments/`) and Q&A bank (`07-Pitch/qa-bank.md`).
- Pitch length and format from the organisers. Ask if unknown; default to 3 minutes plus Q&A.

## Pitch structure (default 3 minutes)

| Time | Beat | Content |
|---|---|---|
| 0:00 to 0:20 | Hook | One real moment or number from *their* world, e.g. "350 shows at NIBIRU this summer. How many became posts?" |
| 0:20 to 0:45 | Problem | Who hurts, the evidence (their figures), why current tools miss it |
| 0:45 to 2:00 | **Live demo** | One flow, end to end, on a real input. Narrate outcomes, not clicks |
| 2:00 to 2:20 | How it works | One architecture slide naming the AI pieces in plain words |
| 2:20 to 2:40 | Proof | The upward chart with baseline and CI, labelled real or simulated |
| 2:40 to 3:00 | Value and next step | € or hours saved, or views gained; a pilot proposal (e.g. NIBIRU 2027 opening weekend); thanks and the team |

Write the script as spoken sentences in `07-Pitch/pitch-script.md`, assign speakers and time it.

## Demo rules

- Precompute heavy steps. Run live only what is fast and reliable, and keep the cached result one click away.
- Record a backup video of the full demo by H19. Keep it offline on the demo laptop and on a USB stick.
- On stage: no logins, no terminal, no dependence on Wi-Fi. Use large fonts, turn notifications off, keep the laptop on power.
- Show the AI label, the C2PA badge and the artist-approval step. They answer "is this AI slop?" before anyone asks.

## Slides (6 to 8)

Title and hook · problem · demo (with a video placeholder for the backup) · how it works · proof chart · business value · next step and team. Use the `pptx` skill or a deck artifact if the team wants a file, and keep the text minimal.

## Q&A prep

Start from `07-Pitch/qa-bank.md`. For each likely question, prepare a two-sentence answer backed by a number measured at the event. Rehearse the three hardest: rights, "isn't this OpusClip?" and "is the uplift real?". Answer unknowns honestly: "We measured X. Y is simulated; in a pilot we would measure Y by...".

## Rehearsal loop

- **Run 1 (H19):** a full timed run; note every stumble, then fix them.
- **Run 2 (H21):** with Q&A from a teammate playing a sceptical juror.
- **Final dry run (H23):** on the demo laptop.
