# shvr-video-edit

Customer tutorial videos for SHVR and the ResiBrands brands that run on it: short narrated, branded walkthroughs that show a staff member exactly where to click to finish one task.
Private. Every tutorial follows [standard/STANDARD.md](standard/STANDARD.md); the Claude Code skill is [.claude/skills/shvr-tutorial](.claude/skills/shvr-tutorial/SKILL.md).

```
.claude/skills/shvr-tutorial/  the tutorial skill: process, motion spec, sound map (loads automatically in this repo)
.claude/skills/shvr-ad/        the ad skill: angle, script, scenes, QA
ads/                      ad renderer, voice and gates tools, one folder per ad (ads/README.md)
brand/<slug>/             brand kits: logo, theme.json (colours, fonts, mode); see brand/README.md
standard/                 the rules every tutorial follows, and the tools
  STANDARD.md             editing rules: privacy, look, motion, narration, sound, gates, hand-off
  style.json              default brand kit, voice settings, sound levels, loudness, formats
  render_tutorial.py      tutorial.json + screenshots + narration -> 16:9 and 9:16 MP4 (60 fps)
  make_voice.py           narration lines -> vo/lineN.mp3 (ElevenLabs, voice "Brian")
  render_pdf.py           tutorial.json -> the printable PDF guide (brand cover, white step pages)
  scan_recording.py       contact sheets + screen-change times for marking up a screen recording
  tutorial_lib.py         shared by video and PDF: brand loading, privacy blur, highlight recolour, recording reader
  detect.py               finds the screenshot area and the orange highlight boxes on each step image
  extract_frames.py       splits a walkthrough GIF into step images
  gates.py                checks a finished tutorial and prints its review state
  make_sfx.py             makes the sound set (ElevenLabs sound generation, owned)
  fetch_assets.sh         downloads the brand fonts (OFL) and the music bed (not stored in git)
  sfx/                    a sound for every beat (owned + Kenney CC0 click)
tutorials/<topic>/        one folder per tutorial
  source/                 the step screenshots (stepN.png) and the original walkthrough
  tutorial.json           problem, steps, on-screen text, narration, click targets, privacy boxes, review state
  vo/                     narration (line0 = intro, lineN = step N)
  frames/                 the screenshots after the privacy blur (made by the renderer; check these)
  output/                 <topic>_16x9.mp4 and <topic>_9x16.mp4 (+ <topic>_<brand>_<fmt>.mp4 for other kits)
```

## Set up a new machine or another Claude (everything needed is in this repo)
1. `git clone https://github.com/whoisjaso/shvr-video-edit.git` (private; until PR #1 merges, add `--branch claude/awesome-ritchie-3ksfpv`).
2. Needs: Python 3 with Pillow and numpy, ffmpeg/ffprobe, Node with Playwright and Chromium (PDF guides and logo rasterising).
3. `bash standard/fetch_assets.sh` (brand fonts and the music bed; not stored in git).
4. An ElevenLabs key as `ELEVENLABS_API_KEY` for new narration and sounds (in a Claude Code cloud session with the ElevenLabs
   connection the proxy supplies it). Paid plan (Starter or higher) before anything goes to franchise owners.
5. Open the repo in Claude Code: the `shvr-tutorial` skill in `.claude/skills/` loads automatically, and CLAUDE.md sets the rules.
6. Check it works: `python3 standard/render_tutorial.py tutorials/book-job-from-estimate --format 16x9 --stills` and
   `python3 standard/render_pdf.py tutorials/book-job-from-estimate`.

## Make a new tutorial (from a screen recording, preferred, or screenshots)
Recording: follow `.claude/skills/shvr-tutorial/references/recording.md` for capture and mark-up; the steps below are the same after that.

1. **Problem.** Write the task in the staff member's words: who it's for, what they're stuck on, what "done" looks like. One task per video.
2. **Screenshots.** One screenshot per click, in order, with the spot to click boxed in orange (the format of the book-job walkthrough).
   If you have a GIF: `python3 standard/extract_frames.py walkthrough.gif tutorials/<topic>`. Otherwise save them as `tutorials/<topic>/source/step1.png`, `step2.png`...
3. **Privacy first.** Open every step image. List a box in `privacy` for each customer name, address, phone, email, staff or crew name,
   and any dollar amount the task doesn't need. Write `privacy_notes`. Screenshots only, never a live store's saved data.
4. **tutorial.json.** Copy `tutorials/book-job-from-estimate/tutorial.json` as a start. Run `python3 standard/detect.py tutorials/<topic>/source/step*.png`
   and paste each step's `body` and `targets`. Write each step's `title` (short, imperative), `text` (one line of detail) and `say` (what the narrator says).
5. **Narration.** `python3 standard/make_voice.py tutorials/<topic>`. Then set each target's `at` to when the voice names that button
   (`ffprobe` the line length if unsure).
6. **Brand and render.** Set `"brand_kit"` in tutorial.json (default `shvr`). `bash standard/fetch_assets.sh` once, look at
   `--stills` first, then `python3 standard/render_tutorial.py tutorials/<topic> --format both [--brand <slug>]`.
7. **PDF.** `python3 standard/render_pdf.py tutorials/<topic> [--brand <slug>]`.
8. **Check.** Look at `frames/` (privacy), then `python3 standard/gates.py tutorials/<topic>`, then watch both MP4s with sound.
9. **Review.** Jason watches it. Set `review.jason_watched: true` and commit. Only then does it go to the franchise owner.

Needs Python 3 with Pillow and numpy, ffmpeg, and an ElevenLabs key for new narration (`ELEVENLABS_API_KEY`; in a Claude Code cloud
session the proxy supplies it).

## Tutorials
| Tutorial | For | Steps | Length | Review |
|---|---|---|---|---|
| [book-job-from-estimate](tutorials/book-job-from-estimate/) | Office staff (Stephanie) | 7 | 0:57 | SHVR + That 1 Painter kits; waiting for Jason |

## Make an ad
Read `.claude/skills/shvr-ad/SKILL.md`. In short: copy `ads/home-services/` to `ads/<name>/`, rewrite `ad.json`, then
`python3 ads/make_voice.py ads/<name>`, `python3 ads/render_ad.py ads/<name> --format both --stills`, the same without `--stills`,
and `python3 ads/gates.py ads/<name>`. Ads are listed in `ads/README.md`.

