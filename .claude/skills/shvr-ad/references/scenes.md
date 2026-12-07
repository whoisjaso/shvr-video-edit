# Scenes, layout, timing, sound (`ads/render_ad.py`)

Each voice line is one scene. A scene starts 0.18 s before its line; lines are 0.32 s apart; the ad ends 1.7 s after the last line.
The background is night (near black) until the first `shot`, `morning` or `cta` scene, then crossfades to the brand kit over 0.9 s.

| Scene | Picture | Sounds |
|---|---|---|
| `ring` | A phone on a dark screen: clock, "Incoming Call", decline and accept. It shakes and throws rings three times | house-synth buzz at 0.25, 2.05, 3.85 s; a low tone under all night scenes |
| `missed` | "Missed Call" card drops in; halfway through the clock flips to next morning | `zoom_out`, `text_in`, a soft `step_whoosh` on the flip |
| `pile` | Notification cards stack up every 0.75 s (`phone.pile`) | `text_in` + `badge_pop` each |
| `shot` | A product screen on a rounded card slides in from the right; a chip stamps the outcome halfway through the line | `step_whoosh`, `text_in`; `badge_pop` + `click` on the chip. The first shot also gets `intro_swell` and the music starts |
| `morning` | The phone in brand colours, cards with ticks (`phone.morning`); at 36 % of the line `head` gives way to `head2` | `badge_pop` each, `done_chime`, `logo_hit` on `head2` |
| `cta` | Big logo, headline, button pops at 74 % of the line with a ring, url under it | `logo_hit`, `click` + `done_chime` on the button |

Layout: 16:9 puts the headline in a 720 px column at x 120 and the phone or card on the right (card box 900,150 to 1810,930).
9:16 puts the headline at y 290 and the phone or card under it (card box 60,800 to 1020,1470), clear of the Reels interface
(nothing important above y 250 or below y 1500). Headlines rise 26 px and fade in over 0.6 s on expo-out and fade out 0.18 s before the cut.
Hero type is the kit's hero face at 78 px (16:9) and 88 px (9:16). Music bed -15 dB from the turn, master -16 LUFS, peak ceiling -2.5 dB.

## Marking up a product screen (`shots` in ad.json, source pixels)
1. Save the screen as `ads/<name>/source/<shot>.png` (SHVR's public screenshots from shvr.app, or a demo record. Never a live store).
2. `blur`: a box over every name, phone, email, address and dollar amount. Pad by 8 px.
3. `soft`: one box over a region too busy to box item by item (a calendar full of names); it's blurred until nothing reads.
4. `crop`: one for each format. 16:9 wants roughly 4:3; 9:16 wants roughly 3:2 or squarer so it fills the width.
   Crop out other brands' logos and photos of people.
5. Run `--stills`, then open `frames/<shot>.png` at full size.

## Adding a scene type
Write a function like `shot(cv, k, tt, rem)` inside `render()` (tt = seconds into the scene, rem = seconds left), build its sprites once
with `rr`, `check`, `shadow`, draw with `put`, call it from `frame()`, and add its cues in the audio block. Keep entrances on `expo`,
0.5 to 0.7 s, and give every visible beat a sound.
