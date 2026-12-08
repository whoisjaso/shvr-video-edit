# CLAUDE.md: SHVR videos (tutorials and ads)

Tutorial videos for SHVR (the ResiBrands CRM) and every brand that runs on it. The skill is in this repo: `.claude/skills/shvr-tutorial/SKILL.md` (process, motion design, sound map). `standard/` holds the rules and tools, `brand/<slug>/` the brand kits (logo, colours, type).

Read `standard/STANDARD.md` before making or changing any tutorial, and follow the README's "Make a new tutorial" steps.
Non-negotiables:
- Blur every customer name, address, phone, email and staff or crew name, and any dollar amount the task doesn't need. Record it in `privacy_notes`.
- Screenshots or screen recordings only (a demo record where possible). Never use a live store's saved data, exports or logins.
- Nothing goes to a franchise owner until Jason has watched it (`review.jason_watched`).
- One task per video, 60 fps, 16:9 and 9:16, narration voice "Brian" (ElevenLabs, male), -16 LUFS, no em dashes, no dollar figures in text.
- Every heading in title case (first letter of each word capitalized); the renderer applies it.
- On brand: the brand kit's own logo, colours and type (`brand/`); SHVR by default. A sound on every beat (STANDARD.md section 6); only owned or CC0 sounds in this repo.
- Live screen recordings are the preferred source, screenshots the fallback. Every tutorial also ships as a PDF guide (`standard/render_pdf.py`).
- Run `python3 standard/gates.py tutorials/<topic>` before showing anyone.

## Ads
Ads, promos and onboarding pitches for SHVR use the second skill in this repo: `.claude/skills/shvr-ad/SKILL.md`, with the tools in `ads/`
(`render_ad.py`, `make_voice.py`, `gates.py`) and the reference build `ads/home-services/`. Same rules as above, plus:
- Open on the owner's pain, then future pace ("Now picture this"); the product is the turn.
- Every claim traces to shvr.app as published. No dollar figures, no income or results promises.
- Product screens are SHVR's public demo screenshots or a demo record, blurred like any tutorial screen.
- Nothing runs until Jason has watched it, the voice is on a paid ElevenLabs plan and the music licence covers ads.
- Run `python3 ads/gates.py ads/<name>` before showing anyone.

## Pronunciation and heteronym check (every voiceover, owner rule 2026-12-07)
Full rule: `standard/STANDARD.md` ("Pronunciation and heteronym check"). Tool: `standard/pronunciation_check.py`. Dictionary: `standard/pronunciation.csv`.
- **Before any TTS render**, scan the script for heteronyms (spelled the same, said differently by meaning): live, lives, read, lead, close,
  tear, wind, wound, record, present, minute, use, bow, desert, object, content, refuse, project, produce, permit, separate, estimate and
  the rest of the tool's list. Resolve each from context and force the right sound with the engine's phoneme or respelling control
  (Kokoro: `[live](/lˈɪv/)`; ElevenLabs: pronunciation dictionary, phoneme tags or respelling, "liv").
- **Keep the dictionary** (word, context, IPA, engine syntax) and add a row every time a mistake is found. "olaceo" = "oh-LAH C-E-O".
- **After the render**, transcribe with word timestamps (Whisper), find every flagged word and listen-check those exact moments
  (`standard/pronunciation_check.py <script> --timings ... --clips ...`). Any wrong one is re-rendered before delivery. Nothing ships with a mispronunciation.
- **First entry, why the rule exists:** the pre-sleep video shipped "unable to truly live their lives" with "live" rhyming with "five".
  It is the verb and rhymes with "give".
