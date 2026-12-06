---
tags: [pitch, qa]
type: reference
date: 2026-12-05
status: draft (written for idea A; adapt after D-002)
---

# Jury Q&A bank

Draft answers. Replace the estimates with numbers measured at the event.

| Likely question | Likely asker ([[jury]]) | Draft answer |
|---|---|---|
| "Isn't this OpusClip or OpenShorts?" | Bible Chat CTO, Dan Oros | Generic clippers don't know the song, the beat or the artist. We identify songs against the roster, cut on the beat at chorus, drop and singalong moments, rank with an engagement model and learn per artist and market. We also use organiser-owned footage and real ambassadors |
| "Do you have the rights to the music and footage?" | Alexandra Crăciunescu, Ștefan Lucian | The demo uses organiser or official content. In production the festival owns the footage and the label owns the masters, and every clip passes artist approval before posting |
| "Is this AI slop or fake fans?" | The Motans, Ștefan Lucian | No AI personas. These are real moments; AI only does the editing, ranking and learning. Clips are labelled under AI Act Art. 50 and carry C2PA provenance, in line with Global Records' Human First principles |
| "How do you know it improves engagement?" | Bible Chat CEO and CCO | The engagement model is trained on 90k real short videos (SnapUGC) and tested on held-out data. The bandit is compared with baselines in simulation. In production it would be A/B tested on real posts. Until deployment the uplift is simulated, and we say so |
| "Cost per clip? Scale?" | Bible Chat CTO | Measure at the event: GPU seconds for ASR and analysis, VLM API cost per minute of footage, and € per approved clip |
| "Latency after a set ends?" | Selly | Target: first clips in under 10 minutes (measure) |
| "How does it plug into NIBIRU's app and site?" | Mihai Ionică | REST API and webhooks, a web clip wall, Instagram Graph API with the AI label, and TikTok drafts until the app is audited |
| "What did you build and what did you reuse?" | everyone technical | Show the third-party table in the README. All glue, models we trained, the bandit, the evaluation and the UI were written during the 24 h |
| "Privacy and GDPR for crowd footage?" | Ștefan Lucian | Festival terms already cover filming. We add an option to blur non-performers and never identify fans biometrically |
| "Why TikTok and not just Instagram?" | Selly | We support both. TikTok's API is private-only until an app is audited, so v1 hands clips to creators to post; Instagram's API posts directly with the AI label |
| "What's next?" | Ștefan Lucian | A pilot on the opening weekend of NIBIRU 2027 using one artist team and 20 ambassadors, measured against last season's posts. The 12-month priority clause fits this |
