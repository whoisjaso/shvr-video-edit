# SHVR tutorial video standard

Every SHVR how-to video follows this file. It is built from two house standards: the website VSL standard (calm, one job, receipts
not claims, eased motion, measured gates, owner OK before shipping) and the talking-head edit standard (narration, sound design,
pacing, privacy). The first video made to this standard is `tutorials/book-job-from-estimate/`.

## 1. One video, one job
- A tutorial teaches one task from start to finish ("book a job from an approved estimate"). If the problem needs two tasks, make two videos.
- Start from the problem in the staff member's words (`problem` in tutorial.json) and the screenshots of each click.
- 3 to 9 steps. One step = one screen and one or two clicks.
- Target length: under 75 seconds. People watch these while the app is open next to them.

## 2. Privacy (non-negotiable)
Before any render leaves this machine:
- Blur every customer name, address, phone number and email, and every staff or crew name (salesperson chips, filters named after a
  person, roster lists). Blur dollar amounts that the task does not need (pipeline value, totals). `privacy` boxes in tutorial.json
  are blurred automatically by the renderer; check `frames/` after every render.
- Write what was blurred and what was checked in `privacy_notes`. The gate fails without it.
- Use screenshots or screen recordings only, of a demo record where possible; blur whatever real data shows. Never use a live store's saved data, exports or logins to build a tutorial.
- Nothing goes to a franchise owner until Jason has watched it. Set `review.jason_watched` to true only after he has.

## 3. Look (the brand's own: colours, logo, type)
- **On brand** (Jason, 2026-12-02): every tutorial is dressed in a brand kit from `brand/<slug>/theme.json`: the brand's real logo,
  its site colours and its type (an OFL twin where the site's font is commercial). SHVR's kit is the default; the franchise brands that
  run on SHVR each have one (That 1 Painter, Pink's, Monty's, Action Exteriors, EleFence, Garage Up, ResiBrands). Pick the kit of the
  franchise the viewer works for (`"brand_kit"` in tutorial.json, or `--brand`). Kits and sources: `brand/README.md`.
- SHVR kit: near-black #060B0E with a soft teal glow from above, white type, teal accent #5CBDB9 (the last word of the task title in
  teal, like "payment." on shvr.app), Plus Jakarta Sans headings, Inter body, the white SHVR wordmark.
- **Headings in title case** (Jason, 2026-11-25): every word of every heading starts with a capital: the task title on the title card and top bar, each step title, the done card ("How To Book A Job", "Click A Free Time On The Calendar"). The renderer does it, so write titles normally in tutorial.json. Detail lines and narration stay in sentence case.
- Text is set by the renderer, never left baked into the screenshot. The orange highlight boxes in the screenshots are recoloured to the
  brand's mark colour.
- Top bar on every step: brand logo, task name (16:9) and "Step N of M" with progress dots.
- The screen sits on one rounded card (radius from the kit, soft shadow, 2 px hairline; dark kits add a faint accent glow). The card never moves between steps.
- Title card at the start (logo, task, "N steps", a small SHVR mark under franchise kits); done card at the end (check mark, what is
  now true, the logo).
- No stats or claims that are not on the screen. No prices in the text.

## 4. Motion
- Each step: the full screen first (about 1 s, long enough to read the title), then the camera eases in on the highlight, holds while
  the narration names it, and eases back out before the next step.
- A cursor glides to each spot (a slight arc), presses, and an accent ripple marks the click. Zoom 1.4x to 2.2x on 16:9, 1.6x to
  2.8x on 9:16 (the card is narrower).
- Steps change with a 0.35 s crossfade. Entrances use the expo-out curve of the web standard (cubic-bezier .19,1,.22,1); camera moves
  use a sine in-out. Nothing bounces.
- 60 fps exactly. 16:9 is 1920x1080, 9:16 is 1080x1920.

## 5. Narration
- Voice: ElevenLabs "Brian" (deep, resonant, comforting, American man; Jason picked him from four male auditions on 2026-12-02), settings in `style.json`. One voice across every SHVR tutorial. A human read is allowed (recording.md in the skill).
- One line per step plus a one-line intro ("Here's how to... It takes N quick steps.") and a short close on the last step ("And that's it. You're done.").
- Plain words, second person, contractions, one action per sentence. Name every button exactly as it is labelled. Say numbers the
  way a person would. No em dashes.
- The narration says the same thing as the on-screen text, a little warmer. It never adds steps the screen does not show.
- Each target's `at` (seconds into the step) is set to land about when the voice names that button.

## 6. Sound (a cue on every beat, Jason 2026-12-02: "it needs to SFX just like anyother thing")
| Beat | Sound | Level |
|---|---|---|
| Video opens | `intro_swell` + `logo_hit` | -12 / -11 dB |
| Title text rises | `text_in` | -19 dB |
| Step changes | `step_whoosh` (0.12 s early) | -13 dB |
| Badge pops, step title rises | `badge_pop`, `text_in` | -16 / -19 dB |
| Camera pushes in / pulls out | `zoom_in` (at push start), `zoom_out` | -17 / -20 dB |
| Cursor clicks | `click` | -8 dB |
| Done card, then the logo | `done_chime`, `logo_hit` | -9 / -11 dB |
- Files in `sfx/`, levels in `style.json` (`sfx_db`). The click is Kenney's mouse click (CC0). Everything else is made for this repo
  with ElevenLabs sound generation by `make_sfx.py` (owned; see `sfx/LICENSE.md`). Never put Epidemic or other licensed creator packs here.
- Music: one calm track very low under the voice (`music_db` -18 under the voice before loudness normalisation). Default: Mixkit
  "Discover" (free licence, may not be redistributed as a file, so `fetch_assets.sh` downloads it). Optional: a tutorial can set
  `"music": null`.
- Master -16 LUFS (spoken content on phones and laptops), true peak below -1.5 dBTP.

## 7. Gates (run `python3 standard/gates.py tutorials/<topic> [--brand <slug>]`)
Both formats exist at 60/1 and the right size; loudness in range; no em dashes or dollar figures in the text; narration files match
the steps; privacy notes recorded. Then a person watches both outputs with sound before Jason sees them.

## 8. Sources: live recording first, screenshots as the fallback
Jason, 2026-12-02: a real tutorial is a live screen recording with a high-quality male voice. Record a demo record at 1920x1080, 60 fps,
one take; mark clips and clicks (`scan_recording.py`); the renderer plays the footage in the brand frame and lands every real click on
the narration. Screenshots stay for quick ones. Full process: `.claude/skills/shvr-tutorial/references/recording.md`.

## 9. The PDF guide
Every tutorial ships with a printable guide from the same tutorial.json, kit and blur: `python3 standard/render_pdf.py tutorials/<topic>
[--brand <slug>]`. Brand cover, white step pages (printer-friendly), done block, page footers. Details: the skill's `references/pdf.md`.

## 10. Hand-off
1. Render, gate, watch. Build the PDF.
2. Jason watches. Set `review.jason_watched: true` in tutorial.json and commit.
3. Only then does it go to the franchise owner or staff member. Record that in `review.sent_to_franchise_owner`.

## Pronunciation and heteronym check

Standing rule from the owner (2026-12-07) for every voiceover, in every repo, with every engine. Nothing ships with a mispronunciation.

**Why this exists.** The pre-sleep video was delivered saying "unable to truly live their lives" with the first "live" rhyming with
"five" (as in a live show). It is the verb and rhymes with "give". The engine guessed, nobody checked, and the owner caught it by ear.
That mistake is the first row of the pronunciation dictionary.

**Before any TTS render**
1. Scan the script for heteronyms, words spelled the same and said differently by meaning: live, lives, read, lead, close, tear, wind,
   wound, record, present, minute, use, bow, desert, object, content, refuse, project, produce, permit, separate, estimate, and the
   others in the tool's list (does, house, excuse, contract, conduct, increase, address, perfect, subject, graduate, resume, polish...).
   Run `python3 standard/pronunciation_check.py <script>`. It exits 1 while any flagged word is unresolved.
2. Resolve each one from its sentence, then force the right sound with the engine's own control:
   - **Kokoro** (misaki G2P): inline phonemes, `[live](/lˈɪv/)`. With `kokoro-onnx`, phonemize the whole line, swap in that word's
     phonemes and pass `is_phonemes=True`.
   - **ElevenLabs**: a pronunciation dictionary or phoneme tags on the models that support them. On models that ignore them (v3),
     respell the word in the text sent to the engine ("liv", "cloze", "red") and keep the real spelling in the script and on screen.
   - Any other engine: its phoneme, SSML or respelling control. If it has none, respell.
   If the engine's default is already right for that sentence, record that you checked it (the tool tells you where).
3. Brand names and odd words go through the same gate. "olaceo" is said "oh-LAH C-E-O", never "oh-lay-see-oh".

**The dictionary.** `standard/pronunciation.csv` holds one row per word and meaning: word, context, meaning, IPA, engine syntax (Kokoro, respelling),
date found, note. Add a row every time a mistake is found, by anyone, in any repo. Never delete rows.

**After the render**
1. Transcribe the audio with word timestamps (Whisper or faster-whisper).
2. Find every flagged word and check that exact moment. Run the tool again with `--timings` and `--clips` to cut a short clip of each.
   A transcript alone proves nothing here: Whisper writes "live" for both sounds.
3. A person listens to each clip. An agent that cannot hear must do both of these and say so in the delivery note: confirm the phonemes
   the engine was given for that word, and compare the clip against the same voice saying a rhyme pair (give / five, doze / dose).
   Then hand the clip list to the owner.
4. Any wrong word is re-rendered before delivery. Patch only that line, keep its length (pad it, or take the difference out of the
   pause after it) so the cut does not move, and keep room tone and music running through the patch.
