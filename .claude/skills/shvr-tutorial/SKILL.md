---
name: shvr-tutorial
description: Use whenever someone needs a how-to video for SHVR (the ResiBrands CRM at shvr.app) or for any ResiBrands brand that runs on it (That 1 Painter, Pink's Window Services, Monty's Handyman, Action Exteriors, EleFence, Garage Up, ResiBrands): "show her how to book a job", "make a walkthrough for this franchise", "turn these screenshots into a video", a GIF of annotated steps. Produces a branded, narrated motion walkthrough at 60 fps in 16:9 and 9:16 from a live screen recording or screenshots, plus a printable PDF guide, in the brand's own colours, logo and type, with a sound on every beat, privacy blurring, gates and Jason's review before anything goes out.
---

# SHVR tutorial videos

Screenshots and a problem in, a narrated, branded walkthrough out (16:9 and 9:16, 60 fps). Everything is drawn in code from one
`tutorials/<topic>/tutorial.json` plus a brand kit, so every tutorial looks and sounds like the brand and a new one is mostly writing.
This skill is the SHVR repo's own: the rules are `standard/STANDARD.md`, the tools are in `standard/`, the kits are in `brand/`.

## The playbook (read in this order; everything a model needs is in this folder)
| File | Read it when | What it gives you |
|---|---|---|
| `references/ideation.md` | Before anything: a request arrives | Intake questions, is it worth a video, the backlog by role, how to capture screenshots, planning the beats |
| `references/writing.md` | Writing tutorial.json | Every field's job with examples, the narration voice, banned words, timing the clicks |
| `references/brands.md` | Choosing the kit, or a brand needs something different | SHVR template vs brand variant (what goes where), each kit's quirks, adding a brand |
| `references/recording.md` | The source is a screen recording (preferred) | Capture spec to send the recorder, marking clips and clicks, the time map, human reads |
| `references/pdf.md` | Every tutorial (the guide ships with the video) | What the PDF contains, options, QA |
| `references/motion-spec.md` | Changing how anything looks or moves | Every size, colour role, timing and easing in numbers |
| `references/qa-checklist.md` | Before Jason sees it, and at hand-off | Stills checklist, watch checklist, gates, hand-off steps |
| `references/troubleshooting.md` | Something breaks or looks off | Known failures and fixes, logo rasterising snippet |
| `references/decisions.md` | Before changing a rule; after Jason gives feedback | Why each rule exists; append a line for every new decision |
| `assets/tutorial.template.json` | Starting a new tutorial | The empty shape with every field |
| `standard/STANDARD.md` (repo) | Always | The rules as law; this skill is how to follow them |

## How to think about every tutorial
- **One person, one task, one sitting.** Picture the staff member with SHVR open in the next tab. Every second of the video either
  shows them where to click next or it goes.
- **SHVR template first.** Most videos are SHVR-branded and work for every brand. Make a brand version only when the brand looks,
  words or steps actually differ (`brands.md`).
- **Look before you render.** `--stills` takes seconds; a render takes minutes. Iterate on stills.
- **Privacy is the first gate, not the last.** A blur missed once is a customer's name sent to a franchise.
- **Jason's taste is the bar.** He scores the result; when he gives a score or a note, fix it and log it in `decisions.md` so the next
  model starts where he left off.

## Owner rules (Jason)
1. **Extremely clean, and on brand.** The brand's own colours, logo and type (2026-12-02: "find their logo, theme, etc, so that the
   videos use those colors"). SHVR's kit is the default; every ResiBrands brand has its own (`brand/<slug>/theme.json`).
2. **A sound on every beat, like every other edit** (2026-12-02: "it needs to SFX just like anyother thing"). Not a lone click.
3. **Every heading in title case** (2026-11-25). The renderer does it. Detail lines and narration stay in sentence case.
4. **Privacy before anything leaves the machine.** Blur customer names, addresses, phones, emails, staff and crew names, and any dollar
   amount the task doesn't need. Screenshots only, never a live store's saved data, exports or logins.
5. **Nothing goes to a franchise owner until Jason has watched it** (`review.jason_watched`).
6. One task per video, the exact button names, a voice that sounds like a patient colleague: **Brian** (male, chosen 2026-12-02).
7. **Live screen recording is the real standard** (2026-12-02); screenshots are the fallback. **Every tutorial also ships as a PDF guide.**

## Process (run from the repo root)
| # | Step | Command | Check |
|---|---|---|---|
| 0 | Assets once per machine | `bash standard/fetch_assets.sh` | brand fonts and the music bed in `standard/fonts`, `standard/music` |
| 1 | Problem | intake (`references/ideation.md`); `audience`, `problem` in tutorial.json (from `assets/tutorial.template.json`) | one task; "done" is clear |
| 2 | Screens | Recording (preferred): `references/recording.md`, `python3 standard/scan_recording.py <mp4>`. Screenshots: GIF: `python3 standard/extract_frames.py walk.gif tutorials/<topic>`; or `source/step1.png`... | one screen per click, spot boxed in orange |
| 3 | Privacy | `privacy` boxes per step + `privacy_notes` | open every image: names, contact details, money |
| 4 | Layout | `python3 standard/detect.py tutorials/<topic>/source/step*.png` -> `body` + `targets` | boxes match the highlights |
| 5 | Brand | `"brand_kit"` in tutorial.json (default `shvr`); brand variant rules in `references/brands.md` | template or variant decided |
| 6 | Words | each step `title`, `text`, `say`; `intro_say`, `outro` (`references/writing.md`) | no em dashes, no dollar figures, exact labels |
| 7 | Voice | `python3 standard/make_voice.py tutorials/<topic>` | listen to a line or two |
| 8 | Timing | each target's `at` = when the voice names that button | ffprobe the line if unsure |
| 9 | Stills | `python3 standard/render_tutorial.py tutorials/<topic> --format both --stills` | every PNG in `stills/`: nothing cut off, privacy holds, logo reads |
| 10 | Render | `python3 standard/render_tutorial.py tutorials/<topic> --format both [--brand <slug>]` | about 4 to 6 min per format on 4 CPUs |
| 11 | Gates + QA | `references/qa-checklist.md`, then `python3 standard/gates.py tutorials/<topic> [--brand <slug>]` | all PASS; prints the review state |
| 11b | PDF | `python3 standard/render_pdf.py tutorials/<topic> [--brand <slug>]` | every page looked at |
| 12 | Review | send to Jason; after he watches, `review.jason_watched: true` | only then to the franchise |

The same tutorial can go out in another brand's kit: `--brand t1p` writes `<topic>_t1p_16x9.mp4` beside the default one.

## Brand kits (`brand/<slug>/theme.json`, sources and fonts: `brand/README.md`)
| Slug | Brand | Mode | Accent | Type (free twin where the site's font is commercial) |
|---|---|---|---|---|
| `shvr` | SHVR | dark | teal #5CBDB9 | Plus Jakarta Sans + Inter |
| `t1p` | That 1 Painter | dark navy | blue #148BE6 | Montserrat + DM Sans |
| `pinks` | Pink's Window Services | light | pink #F9ABAC, navy ink | Oswald + DM Sans |
| `montys` | Monty's Handyman | dark | gold #D7A614 | Francois One + Overpass |
| `action` | Action Exteriors | light cream | red #BE4847 | Jost |
| `elefence` | EleFence | light cream | orange #EE8217 | Bungee + Nunito Sans |
| `garageup` | Garage Up | light | teal #00494B, lime | Jost |
| `resibrands` | ResiBrands | light | gold #E8B53C | Space Grotesk + DM Sans |
New brand: make `brand/<slug>/` with the logo (PNG with transparency, or rasterise an SVG), copy a theme.json of the same mode, set the
colours from the brand's site, pick an OFL font (add it to `fetch_assets.sh`), render `--stills`, look.

## The motion design (exact numbers: `references/motion-spec.md`)
- **Title card**: brand logo, task title in the hero face (last word in the accent where the brand does that, like shvr.app's
  "payment."), "from ... · N steps", a small SHVR mark under franchise kits. Each piece rises 20 to 28 px and fades in on expo-out,
  staggered.
- **Each step**: top bar (logo, task, "Step N of M" + progress dots), number badge pops in (scale 0.6 to 1), step title rises in at 0.1 s,
  detail line at 0.22 s. The card never moves between steps. Highlight boxes baked into the screenshots are recoloured to the brand's mark colour.
- **Camera**: about 1 s on the full screen, a 0.8 s sine ease into the highlight (1.4x to 2.2x on 16:9, 1.6x to 2.8x on 9:16), hold,
  glide to a second target, ease back out over the last 0.7 s.
- **Cursor**: dark arrow, white edge, 0.9 s glide on a 30 px arc, press 0.86 for 0.16 s, ripple ring in the mark colour.
- **Done card**: accent circle grows, check draws, "The X Is Done." + what is now true, then the logo rises in at 1.0 s.
- Nothing bounces, nothing flashes, no glass. 60 fps, 1920x1080 and 1080x1920.

## Sound: a cue on every beat (`standard/sfx/`, levels in `standard/style.json`)
| Beat | Sound | Level |
|---|---|---|
| Video opens | `intro_swell` + `logo_hit` | -12 / -11 dB |
| Title text rises | `text_in` | -19 dB |
| Step changes | `step_whoosh` (0.12 s early) | -13 dB |
| Badge pops, step title rises | `badge_pop`, `text_in` | -16 / -19 dB |
| Camera pushes in / pulls out | `zoom_in` (at push start), `zoom_out` | -17 / -20 dB |
| Cursor clicks | `click` (Kenney CC0 mouse click) | -8 dB |
| Done card, logo | `done_chime`, `logo_hit` | -9 / -11 dB |
All but the click are made with ElevenLabs sound generation by `standard/make_sfx.py` (owned, safe to commit; remake one with
`--force <name>`). Never put Epidemic or other licensed creator sounds in this repo. Music bed -18 dB, master -16 LUFS, TP <= -1.5 dBTP.

## Lessons
- Text baked into screenshots looks small at 1080p: crop it out (`body`) and set your own type.
- A pulse alone doesn't tell a non-technical viewer where to click; a cursor that clicks does.
- Easy-to-miss blurs: salesperson chips, filters named after a person, pipeline and estimate totals.
- Square logos (EleFence, Garage Up) read small at a fixed height: set `logo_scale` in the kit.
- Google Fonts: fetch from raw.githubusercontent.com (github.com/raw is blocked in cloud sessions).
