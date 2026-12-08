# Courses: long-form SOP training videos

A course is a long training video built from chapters, for a new teammate learning a whole job (for example, migrating a store
from HouseCall Pro into SHVR). A tutorial (`tutorials/`) is one task in under 75 seconds. Courses use the same brand kits, voice,
sound set, privacy rules and gates. Each chapter teaches one step, and the chapters are joined into parts: Phase A and Phase B.

## Make or update a course
1. Write `courses/<name>/course.json` (fields below). Narration is source material from the SOP, rewritten warm and plain.
2. Scan the narration before any voice: `python3 standard/pronunciation_check.py courses/<name>/course.json`. Force or confirm every
   flagged word (STANDARD.md, "Pronunciation and heteronym check"). Grow `standard/pronunciation.csv` at every mistake.
3. Voice it: `python3 standard/course_voice.py courses/<name>` (Kokoro scratch voice) or `--engine elevenlabs` (Brian, the house voice).
4. Check the voice: `python3 standard/course_timings.py courses/<name>` (Whisper word timestamps and word accuracy per scene), then
   `python3 standard/pronunciation_check.py courses/<name>/course.json --timings courses/<name>/vo/timings.json --vo courses/<name>/vo --clips courses/<name>/vo/check`
   and listen to every clip. Any wrong word is fixed and re-voiced before a render.
5. Look first: `python3 standard/render_course.py courses/<name> --stills` (one PNG per scene and `stills/contact.png`).
6. Render: `python3 standard/render_course.py courses/<name> --jobs 3` writes `output/<name>_A_16x9.mp4`, `_B_` and `_full_` (60 fps, -16 LUFS).
7. Nothing goes to anyone until Jason has watched it (`review.jason_watched`).

## Screen recordings
Drop each take in `courses/<name>/source/<shot>.mp4` (shot IDs from the shot list, for example `H-05.mp4`; 1920x1080, 60 fps).
A screen scene plays its take instead of the mock. Per scene:
- `"clip": {"in": 12.0, "out": 48.5, "speed": 1.25}` picks the part of the take and its speed (the scene grows to fit it).
- `"privacy": [{"box": [x, y, w, h], "from": 0, "to": 999}]` blurs a region in the take's own pixels between two take times.
  The tracker key column, the Connect box, the extension key field and every customer, owner, staff or crew name, phone, email,
  address, note and home photo are blurred. A legible key means the take is re-recorded, not blurred.
- Callouts can add `"box"` later to point at a spot on the take; without it they stack in the rail on the right.
Takes, outputs, stills and voice WAVs stay out of git (`.gitignore`).

## course.json
- `title`, `short` (top bar), `subtitle`, `brand_kit`, `music`, `voice` (`engine`, `kokoro_voice`, `speed`), `say_as` (spoken form, screen keeps the spelling).
- `parts`: `[{"id": "A", "title": "Phase A: ...", "chapters": [ids]}]`. `confirm`: open questions, shown as a DRAFT chip on scenes that list them.
- `chapters`: `{"id", "title", "card": false (no chapter card), "scenes": [...]}`.
- Every scene: `id`, `kind`, `head`, `sub`, `say`, `confirm` (question ids). Elements land when their `at` phrase is spoken.

| kind | what it shows | extra fields |
|---|---|---|
| `open` / `close` | the storefront in line art; on close its OPEN sign lights | |
| `phases` | two phase cards, then the 8 wizard steps lighting one by one | `items`, `steps`, `steps_at` |
| `screen` | the take (or a mock) on the card, the callout rail, the wizard step | `shot`, `mock`, `callouts` (`text`, `style`: note, key, warn, blur), `wizard`, `wizard_at`, `focus_col`, `focus_rows`, `clip`, `privacy` |
| `cards` | numbered cards | `items` (`t`, `d`, `at`), `cols`, `foot`, `foot_at` |
| `checklist` | boxes ticking | `items`, `final` |
| `recap` | a chain of chips | `items` |
| `rule` | one big rule with an icon | `icon` (esc, stop, info, flag, hand), `style` (warn, calm), `steps`, `steps_at` |
| `flow`, `split` | cause and effect, or two lists | `items`; `left` / `right` |
| `calendar`, `dial`, `message` | the go-live day, the noon to 6 PM clock, the owner draft typing | `items` (dial), `text` (message) |

## Pacing and marks
The voice runs at speed 1.18 with short sentence gaps (0.15 to 0.26 s); scenes hold 0.35 s after the voice, chapter cards 1.6 s.
Screen cards push in slowly (4.5%, toward the focus column). Real marks show where the work happens: the browser bar carries the
system's icon, side-by-side panels carry the Housecall Pro and SHVR logos, every chapter card lists "Work in" with the systems its
screens use, and the open draws Housecall Pro into SHVR. The store on the open and close wears the That 1 Painter mark.

## Sounds
Every beat has one (STANDARD.md section 6): `step_whoosh` between scenes, `text_in` or `badge_pop` per element, `warn_tone` on a
caution, `click` on wizard dots, `type_soft` while text types, `clock_tick_bed` under the clock, `done_chime` only at the end of a phase.
`warn_tone`, `type_soft` and `clock_tick_bed` are house synth originals (`standard/synth_cues.py`).
