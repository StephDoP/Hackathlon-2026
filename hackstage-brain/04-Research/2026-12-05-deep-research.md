---
tags: [research, hackstage, festivals, nibiru, beach-please, ugc, ai-landscape]
type: research
date: 2026-12-05
status: done
confidence: medium (organiser figures are self-reported; see per-row notes)
---

# Deep research: Hackstage 2026 landscape

> Question: which idea gives our team (AI/maths/aerospace + AI MSc/cybersecurity + IT/vibecoding) the best shot at Hackstage, with the focus on **NIBIRU** and **Beach, Please!**, and which AI methods, repos and data can we use?
> Outputs built on this note: [[idea-board]], [[idea-A-encore]], [[idea-B-afterglow]], [[idea-C-crowd-pilot]], [[repo-catalog]], [[data-sources]], [[hackstage-brief]], [[jury]], [[organizer-ecosystem]].

## TL;DR

1. **The organiser is the customer.** Hackstage is run by **Global Records Group** (label: 40bn streams, about €65m revenue in 2025), which is also the majority owner behind **NIBIRU** and **Beach, Please!**. Every logo on the site (WBT, The Drop, Honua, Vidra, Selly Media Network) belongs to its ecosystem. The rules give it 12 months' priority to turn a project into a business, so it will reward ideas it could deploy next season.
2. **Hard dates.** Applications close **Mon 7 Dec, 23:59 Bucharest (21:59 UK)**, and the organisers select teams. One challenge per team. You may bring the idea, research and plan, but **project code must be written during the 24 h**.
3. **NIBIRU is huge.** It is a 160 ha entertainment resort in Costinești, opened 16 Jul 2026. Its first season had more than 2.6M visits including Beach, Please!, about 42k a day on average, 120k on 15 Aug, 350+ events and 500 artists. It has a 30k-capacity Arena, its own app, Festipay cashless payments and ticketing on nibiru.net.
4. **Beach, Please! 2026** (8 to 12 Jul, inside NIBIRU) had about 150k people, 30k of them foreign, and 134k on day 2. Its marketing runs on **500+ international creator-ambassadors** (claimed 100M cumulative reach) and on "content, not ads". The Playboi Carti weather delay showed how much live communication matters.
5. **The jury** combines the owners (Ștefan Lucian, Selly), their web and distribution staff, a talent/brand agency (WBT), the growth team of a consumer AI app (three people from Bible Chat), an artist (The Motans), a producer and a Google AI advisor. It will reward real growth in views and engagement, creative quality and a credible learning loop, more than an API wrapper.
6. **Generic AI UGC tooling already exists**: OpenShorts (10k★), MoneyPrinterTurbo (148k★), OpusClip-style clippers and Freebeat. To stand out, an idea needs to understand music (song ID, beat, chorus, drop, singalong), use festival assets (organiser-owned footage, the schedule, the ambassadors) and close the learning loop.
7. **Compliance now helps you stand out.** EU AI Act **Art. 50** transparency duties apply from **2 Aug 2026**. The Code of Practice was published 10 Jun 2026 and has EU labels "AI + GENERATED" and "AI + MODIFIED". Meta's publishing API has an `is_ai_generated` flag. Fake "fan" personas risk breaching EU consumer law, and Global Records publicly backs "Human First" AI.
8. **Distribution limits.** TikTok's Content Posting API can post only to **private** accounts until the app passes an audit, which takes days to weeks. The demo should therefore export files, use drafts, or hand clips to real creators. Instagram allows 50 to 100 API posts per account per day.
9. **Data.** Spotify's development mode lost the popularity and followers fields in Feb 2026, so use YouTube, Deezer, Last.fm, Kworb and public schedules instead. For learning, **SnapUGC** (90k real short videos with engagement labels) and **SMP-Video** (gated) give real targets.
10. **Hardware.** An 8 GB laptop GPU comfortably runs Whisper, beat tracking, CLIP/CLAP features, LightGBM, bandits and RL. Video generation (Wan 2.2 5B) runs only slowly, so use APIs for generation and VLM calls, and keep local compute for analysis and learning.

## 1. The event (details in [[hackstage-brief]])

| Item | Fact |
|---|---|
| Organiser | Global Records Group (site footer) |
| Where / when | HALO Events, Bucharest, 12 to 13 Dec 2026, in person, 24 h |
| Teams | 2 to 6 people, one application per team, free, selected by organisers |
| Challenges | 01 Fans & Audience, 02 Tools for Artists & Talents, 03 Brand Partnerships, 04 Live & Festivals, 05 Content & Production, plus "Something else" on the form |
| Jackpot | "Automated content for artists: UGC-style videos for artists and their songs, made automatically for TikTok and Instagram." No separate amount or entry route is stated |
| Prizes | €15k total: €10k / €3k / €2k, plus job offers for the best builders |
| Key rules | AI use **required**; code written during the event; the project stays yours; organisers get 12 months' priority on collaboration talks |
| Not stated | judging criteria, pitch length, hour-by-hour schedule, start time |

## 2. Who is behind it (details in [[organizer-ecosystem]])

| Entity | Role | Why it matters to us |
|---|---|---|
| Global Records / Global Records Group | Largest independent label in CEE (INNA, Carla's Dreams, Antonia, Alina Eremia, Irina Rimes, Minelli). Believe holds 25% (2024) | Owns the catalogue (songs) and the artists our tool would serve |
| NIBIRU (NIBIRU Real Estate SRL) | Resort in Costinești. Global Records is the majority shareholder, Selly holds about 15%, and Iulian Stanciu's fund is joining | Owns the venue, the footage, the app and visitor data |
| Beach, Please! | Hip-hop festival, CEO Andrei Șelaru (Selly), inside NIBIRU | Flagship event; runs the ambassador programme |
| WBT (We Believe in Talents) | Endorsement/talent agency; GM handles partnerships for BP and NIBIRU | Brand partnerships challenge, creator network |
| The Drop | Global Records' special projects division for artists and brands (2024) | Content for brands, a likely buyer of content automation |
| Honua Music Group | LA-based publisher arm | Publishing rights |
| Viva la Vidra Production | Film production stake | Video production |
| Selly Media Network | Selly's creator/media network | Distribution to creators |
| Valiza.ro | Travel agency, 50/50 Selly and Global Records Group | Travel packages for festival-goers |

## 3. The festivals in numbers

| Metric | Value | Source (confidence) |
|---|---|---|
| NIBIRU size, investment | 1.6M m² (160 ha) between Costinești and Tuzla; €50M first phase | ZF, Revista Biz (organiser) |
| NIBIRU season 2026 | 16 Jul to 6 Sep (extended); 350+ events; 500 artists | Puterea, Revista Biz (organiser) |
| NIBIRU visits | 282k in the first 4 days, 547k in 10 days, 1M by 10 Aug, more than 2.0M for the season (2.6M with BP) | Zile și Nopți, Revista Biz (organiser, methodology not given) |
| Daily load | about 42k a day on average, about 50k at peaks, **120k on 15 Aug** | Selly at the Sept press conference (organiser) |
| Venues | Arena 30,000; Berăria 1,000 seats; Promenada (25 RON minimum spend); The Fool | Zile și Nopți |
| NIBIRU festivals | Galaxia, Nebula X, K-Pop Days, Rock Days, Stardust, Porc Fest (hip-hop), Retrograde; Rock Days 2027 announced | Zile și Nopți, Romania Insider |
| Digital | Official app (programme, map, restaurants), about 9k downloads on day one; Festipay cashless; nibiru.net accounts | Zile și Nopți |
| Online event | 16 Apr 2026 YouTube live with eMAG: about 5 h, 90 artists announced, more than 100k prizes (about €600k) for nibiru.net users | G4Media, Zile și Nopți |
| Beach, Please! 2026 | 8 to 12 Jul, 5th edition, 21 ha; **about 150k people, 30k foreign**; 134k on day 2 | TVR, Adevărul, G4Media |
| BP headliners | Playboi Carti (weather stopped his flight from Paris; the show was moved and then played), Yeat, Future, Don Toliver; 200+ artists | Euronews RO, Adevărul, Romania Insider |
| BP mobility | 120 buses running non-stop, extra CFR trains, a special road paved in under a week; crowds waiting for trains in 31 °C heat (year unclear) | G4Media, Informat |
| BP marketing | 500+ creator-ambassadors from BG, HU, FR, UK, ES, IT, DE; "more than 100M cumulative audience" | Revista Biz, G4Media (sponsored-style, organiser claim) |
| BP Instagram | about 581k followers, engagement rate 1.58% | HypeAuditor (third party) |
| BP tickets | Personal and non-transferable; sold through iabilet.ro and tickets.beach-please.ro; resale scams in Facebook groups | Capital, InfoCons, Bitdefender |
| Regional impact | about €400M for Constanța county (organiser estimate); 2027 target of 150k foreign tourists on the coast | Puterea |

## 4. Pain points mapped to opportunities

| Evidence | Pain or opportunity | Ideas that address it |
|---|---|---|
| 350+ events and 500 artists a season; hours of footage per show | Turning footage into postable, song-linked shorts per artist and market is manual and slow | A, F |
| 500+ ambassadors and a "content, not ads" strategy | Supplying, localising and measuring creator content at scale | A, D |
| IG engagement rate 1.58% on 581k followers | Room for engagement uplift | A, L |
| 30k foreign attendees; 2027 target of 150k foreign tourists | Localisation, travel packages (Valiza), diaspora | G, K |
| Headliner weather delay; 134k people on site | Real-time re-planning and multilingual communication | C, G |
| 120 buses, trains, heat at the station | Mobility and heat-risk operations | C |
| App with 9k downloads on day one; nibiru.net accounts; Festipay | First-party data for personal experiences and loops | B |
| Ticket scams, fake news about cancellation | Trust and verification (cybersecurity angle) | add-on to G or L |
| Global Records' "Human First" AI principles; NPR reporting on fake fan accounts | Authentic automation (real moments) beats synthetic personas | A, B |

## 5. Romanian music market context

| Fact | Source | Confidence |
|---|---|---|
| Romania's entertainment and media market about €5.22bn in 2026, digital segments growing fastest | PwC Romania | high |
| Recorded music and publishing about €94.9m in 2026 | IBISWorld | medium |
| Romania grew faster than almost any European market; more than half of recorded-music money comes from performance rights (radio) | Interspace blog citing IFPI | medium |
| YouTube should be treated as a primary commercial market for Romanian releases, not only a promo channel | Interspace | medium |
| Radio quotas push local content | wifitalents aggregator | low |
| Short-form video (TikTok, Reels, Shorts) is the discovery layer; Spotify retains | Magnetic Mag, Soundstripe (industry blogs) | medium |
| The strongest artist campaigns use a repeatable concept, not one-off announcements; TikTok's Fan Spotlight features fan videos | industry review (Jul 2026) | medium |
| Labels pay creators, often without disclosure, and some agencies run fake fan accounts | NPR | high |

## 6. Platform rules and data access

| Platform / rule | What matters | Implication for us |
|---|---|---|
| TikTok Content Posting API | Unaudited clients can post **only to private accounts**, at most 5 users per 24 h; the audit takes days to two weeks | No public auto-posting in the demo. Export files or drafts, or hand clips to creators who post them |
| Instagram Content Publishing API | 50 to 100 API posts per account per 24 h (Meta pages disagree); App Review for users without a role on the app; `is_ai_generated=true` applies the "AI info" label | Auto-posting works for our own test business account; label AI content through the API |
| Spotify Web API | Since Feb 2026, development mode requires Premium, allows 5 users per app and drops fields such as popularity and followers; extended access only for established organisations (May 2025) | Don't build on Spotify metrics |
| YouTube Data API v3 | Free quota of 10k units a day; views, likes and comments on public videos | Real engagement data for festival and artist videos |
| EU AI Act Art. 50 | Applies from 2 Aug 2026. Providers mark AI output in machine-readable form (metadata plus watermark); deployers label deepfakes. The Code of Practice (10 Jun 2026) provides "AI + GENERATED" and "AI + MODIFIED" icons | Build labelling and C2PA in from hour 1 and show it on stage |
| EU consumer law (UCPD) | Presenting oneself falsely as a consumer is a blacklisted practice | Avoid AI "fans" or fake testimonials; use real moments and real creators with disclosure |

## 7. AI landscape (what exists and what runs on our hardware)

### 7.1 Short-form and UGC automation

| Tool | Type | What it does | Gap we can exploit |
|---|---|---|---|
| OpenShorts (MIT, 10.3k★) | open source | Clip generator, AI-actor UGC (fal.ai), Gemini picks "viral moments", direct publishing | Doesn't know the music: no song ID, beat or chorus awareness, no learning loop |
| MoneyPrinterTurbo (MIT, 148k★) | open source | Topic to script to stock footage, TTS and subtitles | Generic, faceless content |
| FunClip (MIT, 6.7k★) | open source | ASR plus LLM clipping | Speech-centred |
| OpusClip, Vizard, StreamYard AI Clips, YouTube auto-clips | commercial | Long video to captioned vertical clips | An IBC 2026 session found fully automated clips "generic, context-poor" |
| OpenClip "for music artists" | commercial | Concert VOD to clip candidates | Detects moments from the transcript and audio cues, no learning loop |
| AWS Elemental Inference (Fox Sports) | enterprise | Live AI vertical crops with editors in the loop | Shows live vertical clipping is real, with humans in the loop |
| Freebeat (claims 1M creators), TuneArt, SoundSpark | commercial | Beat-synced AI visuals, song-based video ideas | Synthetic visuals, not real moments |
| TikTok Symphony Creative Studio | platform | AI ads for brands | Brand-side, not artist-side |

### 7.2 Music and audio analysis (runs on our laptops)

Beat and downbeat tracking: **Beat This!** (CPJKU, MIT). Structure, such as the chorus: **all-in-one** (needs NATTEN; on Windows it must be built from source, so use WSL2), librosa self-similarity, or Gemini audio timestamps. Stems: **Demucs** (the `facebookresearch` repo is archived; use the `adefossez` fork). ASR with word timing: **faster-whisper** and **WhisperX**, which handle Romanian and English. Audio embeddings: **LAION-CLAP**. Audio tagging for cheering and singing: **PANNs**. Fingerprinting: **Chromaprint**. Romanian TTS: Ro-F5TTS (research grade, MIT) or ElevenLabs (commercial).

### 7.3 Generation on 8 GB VRAM

| Model | Licence | 8 GB? | Note |
|---|---|---|---|
| Wan 2.2 TI2V-5B | Apache-2.0 | yes, with GGUF/offloading (ComfyUI, WanGP) | minutes per clip on a laptop |
| Wan 2.1 1.3B, LTX-Video 2B | Apache-2.0 | yes | lower quality |
| LTX-2.x | code Apache-2.0; weights with revenue-based commercial terms | no (large) | API instead |
| HunyuanVideo | custom | no (24 GB+ even quantised) | API instead |
| Lip-sync: MuseTalk (MIT), LatentSync (Apache), InfiniteTalk (Apache) | open | borderline | ethics: no fake fans |

**Conclusion:** if generation is needed, use APIs (fal.ai, Veo through the Gemini API, Kling, etc.) with a budget cap. Our main idea should not depend on generation.

### 7.4 Vision-language models for finding moments

Current Gemini models accept video files or **YouTube URLs**, process audio and frames (1 FPS by default, configurable) and return answers with **timestamps**. Newer models also have an "agentic video understanding" mode. Model names vary between doc pages, so check the live model list. This is the fastest route to a "find the best moments" function in 24 h. Validate it against cheap local signals (loudness, motion, beats).

### 7.5 The learning loop: data and algorithms

| Asset | What | Use |
|---|---|---|
| **SnapUGC** (ECCV 2024) | 90k Snapchat Spotlight videos with NAWP (watch %) and ECR (continuation rate) labels; Google Drive; no licence file | Train an engagement model with real labels |
| VQualA 2025 EVQA-SnapUGC | ICCV 2025 challenge: 97 participants; the winner ensembled VideoLLaMA2 and Qwen2.5-VL, and the audio-aware model did better | Benchmarks and lessons (audio matters) |
| **SMP-Video** | SMP Challenge 2025 video track, popularity labels; Hugging Face, gated | Second real target; request access now |
| TokBoard songs | TikTok popularity of 1,989 songs (to May 2022) plus Google Trends | Song-level virality research |
| Bandits | Thompson sampling or LinUCB (own numpy, river, Vowpal Wabbit); OBP for off-policy evaluation | Learn which moment, hook, format and market wins: the upward curve |

### 7.6 Festival-tech prior art (check before claiming novelty)

| Idea family | Prior art | So what |
|---|---|---|
| Personal recap films | **Boomtown 2024: 76,986 personalised films** built from wristband data and sent through the app within a week | Demand is proven, so we can't claim a world first. Pitch it as AI-native, vertical, music-synced and localised |
| Live clipping | OpenClip, StreamYard, Vizard, AWS/Fox Sports | Our edge is music awareness and organiser data |
| Crowd digital twins | Vendor claims (Ticket Fairy, Esri); a May 2026 preprint combining ABM with an LLM interface | Few public deployments with measured results, so there is room for an RL twin |

## 8. Implications for picking an idea

1. Choose something **the organiser can switch on at NIBIRU 2027** and that grows **views and engagement**. That is their stated brief and the Jackpot.
2. Use **their unfair advantages**: organiser-owned footage, the catalogue, the schedule, the ambassadors and app data. Generic tools don't have them.
3. Make the **learning loop** visible. It gives the "trending upwards" chart, matches our team (bandits, RL, evaluation) and sets us apart from wrappers.
4. Treat **Human First and AI Act labelling** as a feature. It differentiates us from AI-avatar UGC teams and matches the organiser's own principles.
5. Keep the **demo spine** small: one input, one output wall, one chart. Anything that needs live generative video on a laptop is a demo risk.

## 9. Open questions for the organisers (Discord or hello@hackstage.ai)

See [[hackstage-brief#Open questions for the organisers]].

## Sources

- Hackstage site (fetched 2026-12-05): https://hackstage.ai/
- NIBIRU ownership and investment: https://www.economica.net/selly-nibiru-costinesti_858958.html · https://startupcafe.ro/fostul-sef-al-emag-iulian-stanciu-intra-in-afacerea-nibiru-a-lui-selly-a-finantat-proiectul-inainte-de-lansare-108195 · https://www.revistabiz.ro/nibiru-cea-mai-noua-statiune-de-pe-litoral-lansata-de-selly-investitie-de-50-mil-euro/ · https://www.romania-insider.com/index%2Ephp/selly-resort-black-sea-jul-2025
- NIBIRU season: https://www.puterea.ro/?p=578946 · https://zilesinopti.ro/2026/09/01/primul-sezon-nibiru-vizitatori/ · https://zilesinopti.ro/2026/08/10/nibiru-depaseste-pragul-1000000-vizite/ · https://www.revistabiz.ro/nibiru-a-atras-282-000-de-vizitatori-in-primele-4-zile-de-la-deschidere/ · https://zilesinopti.ro/?p=868563 · https://zilesinopti.ro/nibiru/
- NIBIRU online launch event: https://www.g4media.ro/nibiru-anunta-2-noi-festivaluri-80-artisti-si-un-eveniment-online-de-4-ore-cu-premii-in-valoare-de-615-000-euro-pe-16-aprilie.html · https://www.g4media.ro/nibiru-90-de-artisti-si-festivaluri-noi-in-cel-mai-mare-anunt-de-pana-acum-dezvaluit-intr-un-live-maraton-de-5-ore.html
- Beach, Please! 2026: https://tvrinfo.ro/beach-please-la-final-150-000-de-tineri-au-fost-la-festival-iar-30-000-dintre-acestia-au-fost-straini/ · https://adevarul.ro/showbiz/muzica/beach-please-festival-ziua-2-134000-de-2542505.html · https://www.euronews.ro/articole/selly-explica-de-ce-playboi-carti-nu-a-ajuns-la-festivalul-beach-please-2026-vrea · https://www.romania-insider.com/yeat-beach-please-festival-romania-2026 · https://en.wikipedia.org/wiki/Beach,_Please!_Festival
- BP marketing and ambassadors: https://www.revistabiz.ro/cum-a-generat-beach-please-vizibilitate-pentru-romania-la-peste-100-mil-oameni/ · https://www.g4media.ro/cum-ajunge-romania-in-fata-a-peste-100-de-milioane-de-oameni-printr-un-proiect-de-divertisment-dezvoltat-local.html · https://hypeauditor.com/fr/instagram/beachplease/
- BP mobility and tickets: https://www.g4media.ro/infrastructura-de-proportii-la-beach-please-120-de-autobuze-care-circula-non-stop-trenuri-suplimentate-drum-special-asfaltat-in-mai-putin-de-o-saptamana.html · https://informat.ro/actualitate/tinerii-asteapta-trenul-in-soare-la-costinesti · https://www.capital.ro/escrocheria-care-va-lasa-cu-ochii-in-soare-atentie-la-aceste-coduri-tinerii-raman-fara-bani-si-fara-bilete.html · https://infocons.ro/ghidul-infocons-al-participantilor-la-festivalul-beach-please-2026/
- Global Records: https://www.musicbusinessworldwide.com/with-40bn-streams-75m-revenues-last-year-and-double-digit-growth-forecast-for-2026-romanias-global-records-is-redefining-indie-success-in-central-and-eastern-europe/ · https://business-review.eu/business/media-marketing/global-records-launches-the-drop-a-special-projects-division-for-artists-and-brands-261217 · https://www.romania-insider.com/believe-global-records-stake-july-2024 · https://forbes.ro/dosar-25-pentru-2025-lucian-stefan-fondator-global-records-ai-in-orice-432881
- WBT: https://ro.linkedin.com/in/claudiu-ilioiu (self-reported)
- Bible Chat: https://tech.eu/2025/06/20/how-romanian-startup-bible-chat-turned-ai-and-faith-into-a-global-phenomenon/ · https://appfigures.com/resources/insights/20250418?f=5
- Market: https://www.pwc.ro/en/press-room/press-releases-2026/PwC-report-Romania-s-entertainment-and-media-industry-to-reach-EUR-5-22-billion-this-year-driven-by-digital-segments.html · https://interspacemusic.com/blog/romania-grew-faster-than-almost-any-market-in-europe-half-its-music-money-comes-from-radio/ · https://www.npr.org/nx-s1-5849926
- Platforms: https://developers.tiktok.com/doc/content-posting-api-reference-direct-post · https://developers.facebook.com/docs/instagram-platform/content-publishing/ · https://developers.facebook.com/documentation/instagram-platform/changelog · https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide · https://developer.spotify.com/blog/2025-04-15-updating-the-criteria-for-web-api-extended-access
- AI Act: https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content · https://www.orrick.com/en/Insights/2026/08/EU-AI-Act-Transparency-OBLIGATIONS-for-AI-Generated-Content-Article-50
- UGC tooling and prior art: https://github.com/mutonby/openshorts · https://openclip.app/for/music-artists · https://aws.amazon.com/blogs/media/how-aws-built-a-live-ai-powered-vertical-video-capability-for-fox-sports-with-aws-elemental-inference · https://show.ibc.org/ibc2026/highlights-30-the-next-era-of-live-content-is-human-led-ai-accelerated · https://freebeat.ai/music-promotion/music-teasers-promo-clips · https://amplify.one/resources/news/boomtown-unboxed
- Datasets: https://github.com/dasongli1/SnapUGC_Engagement · https://arxiv.org/html/2509.02969v1 · https://huggingface.co/datasets/smpchallenge/SMP-Video · https://arxiv.org/abs/2507.00950 · https://arxiv.org/html/2411.01239v1
- Video models on 8 GB: https://vdf.ai/blog/best-local-video-generation-models/ · https://blog.ossium.in/what-s-the-best-open-source-ai-video-model-you-can-actually-run-8gb-24gb-vram
- Gemini video understanding: https://ai.google.dev/gemini-api/docs/video-understanding
- Romanian TTS: https://arxiv.org/html/2512.12297v1
- Repo metadata: GitHub API on 2026-12-05 (see [[repo-catalog]])
