# Decision log (why it looks and sounds the way it does)

Append one line per change: date, who asked, what changed, where.

| Date | From | Decision | Where |
|---|---|---|---|
| 2026-11-25 | Jason | Make it "extremely clean" for a staff member (Stephanie) who needs to book jobs: narrated, SFX, voiceover | first tutorial |
| 2026-11-25 | Jason | Set the text in the renderer; crop the text baked into the screenshots | render_tutorial.py `body` |
| 2026-11-25 | Jason (via repo request) | Blur all customer, staff and crew details and unneeded dollar amounts; screenshots only; nothing to a franchise owner until Jason has watched it | STANDARD.md §2, gates.py |
| 2026-11-25 | Jason | Every heading in title case | renderer `heading()` |
| 2026-11-25 | Jason | Turn the motion design into a skill | this skill |
| 2026-12-02 | Jason | "I don't like the fonts": the brand's own type replaces Inter-only | brand kits |
| 2026-12-02 | Jason | "It needs SFX just like any other thing": a sound on every beat | STANDARD.md §6, make_sfx.py |
| 2026-12-02 | Jason | The skill lives in this repo, distinct and catered to SHVR (moved out of vsl-kit) | .claude/skills/shvr-tutorial |
| 2026-12-02 | Jason | Use SHVR's real logo and theme; kits for every brand on SHVR (T1P, Action Exteriors, Monty's, Pink's, EleFence, Garage Up, ResiBrands) | brand/ |
| 2026-12-02 | Jason | Most videos use the SHVR template; brand versions only where a brand needs changes; the whole process lives in the skill | references/brands.md |
| 2026-12-02 | Claude | SHVR default kit is dark (matches shvr.app), teal last-word accent, recoloured highlight boxes | brand/shvr/theme.json |
| 2026-12-02 | Jason | PDFs are part of the system: every tutorial ships a printable guide built from the same files | standard/render_pdf.py, references/pdf.md |
| 2026-12-02 | Jason | Real tutorials are live screen recordings with a high-quality male voice; screenshots are the fallback | recording mode in render_tutorial.py, references/recording.md |
| 2026-12-02 | Jason | Voice: Brian (ElevenLabs) chosen from Brian, Eric, Chris, Roger; replaces Sarah | standard/style.json |
| 2026-12-04 | Jason | An ad for home service owners to onboard onto SHVR: "emotionalize them, future pace them"; both formats | ads/home-services, ads/render_ad.py |
| 2026-12-07 | Jason | Ads live in this repo at the same standard as walkthroughs, usable by any model | .claude/skills/shvr-ad, ads/make_voice.py, ads/gates.py |
