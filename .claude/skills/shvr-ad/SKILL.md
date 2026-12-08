---
name: shvr-ad
description: Use whenever someone wants an ad, promo, launch video or onboarding pitch for SHVR (the home services CRM at shvr.app) or for a ResiBrands brand that runs on it: "make an ad for home service owners", "a Reel to get painters onto SHVR", "promo for the AI call answering", "emotionalize them, future pace them". Produces a narrated motion-graphics ad at 60 fps in 16:9 and 9:16 from one ad.json: a pain scene, a "now picture this" turn, real product screens with privacy blurring, a morning-after payoff and a Book A Demo close, in the brand kit, with a sound on every beat, gates and Jason's review before anything runs. For staff how-to videos use shvr-tutorial.
---

# SHVR ads

One `ads/<name>/ad.json` in, a finished ad out (16:9 and 9:16, 60 fps, about 30 to 50 s). Everything is drawn in code by `ads/render_ad.py`
from the brand kit (`brand/`), the house voice and sounds (`standard/`), so every ad matches the tutorials and the next one is mostly writing.
Reference build: `ads/home-services/` (the missed call at dinner, then the morning with SHVR). Copy it to start.

## Read in this order
| File | When | What it gives you |
|---|---|---|
| `references/ideation.md` | A request arrives | Who the ad is for, the one pain, the arc (pain, turn, proof, payoff, close), angle bank |
| `references/writing.md` | Writing ad.json | Every field, the voice, what a claim may say, banned words |
| `references/scenes.md` | Choosing or adding scenes; marking up screens | Each scene type, layout numbers, timing, the sound map, how to add a scene |
| `references/qa-checklist.md` | Before Jason sees it, and before it runs | Stills, watch list, gates, the licences that block a paid ad |
| `assets/ad.example.json` | Starting | The reference ad's full file |
| `standard/STANDARD.md`, `CLAUDE.md` (repo) | Always | The rules both skills share |

## Owner rules (Jason)
1. **Emotionalize, then future pace** (2026-12-04). Open inside the owner's worst ordinary moment, then show the same life with SHVR.
   The product is the turn, not the opening.
2. **Same prestige as everything else**: brand kit, title-case headings, a sound on every beat, 60 fps, both formats, Brian, -16 LUFS.
3. **Only say what shvr.app says.** Read the site before writing; every claim traces to it. No dollar figures, no income or results promises.
4. **Privacy holds in ads too.** Product screens are SHVR's own public demo screenshots or a demo record; names, contact details and
   dollar amounts are blurred; never a live store's data.
5. **Nothing runs until Jason has watched it** (`review.jason_watched`), and not before the licences in `qa-checklist.md` are cleared.

## Process (from the repo root)
| # | Step | Command | Check |
|---|---|---|---|
| 0 | Assets once per machine | `bash standard/fetch_assets.sh` | fonts and music present |
| 1 | Angle | `references/ideation.md`; fill `audience` | one viewer, one pain, one promise |
| 2 | Facts | read shvr.app (scrape or open it) | each claim has a line on the site |
| 3 | Script | `lines` in ad.json (`references/writing.md`) | 90 to 120 spoken words; reads aloud in under 50 s |
| 4 | Screens | save product screens to `ads/<name>/source/<shot>.png`; mark `blur`, `soft`, `crop` in `shots` | open `frames/` after a stills run: nothing readable that shouldn't be |
| 5 | Voice | `python3 ads/make_voice.py ads/<name> --dry`, then without `--dry` | enough characters; listen to the name |
| 6 | Stills | `python3 ads/render_ad.py ads/<name> --format both --stills` | every PNG in `stills/` |
| 7 | Render | `python3 ads/render_ad.py ads/<name> --format both` | about a minute per format |
| 8 | Gates | `python3 ads/gates.py ads/<name>` | all PASS |
| 9 | Review | send both MP4s to Jason; after he watches, `review.jason_watched: true` | only then to the ad account |

## Lessons
- The turn needs contrast you can hear: a low tone and a buzzing phone at night, then the music arrives at "Now picture this".
- A wide screenshot is unreadable in 9:16: give each shot its own tall crop, and stamp it with a chip that says the outcome in two words.
- Split the script into one voice line per scene. Timing then comes from the audio, and one line can be redone without the rest.
- ElevenLabs Free: 10,000 characters a month and no commercial licence. `make_voice.py --dry` before spending any.
