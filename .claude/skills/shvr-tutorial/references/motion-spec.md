# Motion spec (what the renderer does, in numbers)

All values are from `standard/render_tutorial.py` (2026-12-02). Change them there, then update this file.

## Canvas
| | 16:9 | 9:16 |
|---|---|---|
| Size | 1920x1080, 60/1 fps | 1080x1920, 60/1 fps |
| Side margin | 160 px | 60 px |
| Top bar (logo top) | y 56, logo 40 px tall x `logo_scale` | y 84, 44 px x `logo_scale` |
| Step title block | y 150 | y 200, wraps (72 px per title line, 44 px per detail line) |
| Screen card | x 160-1760, y 300-1020 | x 60-1020, 60 px under the tallest text block to y 1730 |
| Card | radius from the kit, 2 px hairline `line`, shadow 130 alpha (dark) / 55 (light), offset 18, blur 28; dark kits add an accent glow (alpha 70, blur 48) | same |
| Background | vertical gradient `bg_top` to `bg_bottom` plus a soft `glow` from above centre | same |
| Zoom range | 1.4x to 2.2x | 1.6x to 2.8x |

## Type (roles from the kit: hero, heading, body, label)
| Role | 16:9 | 9:16 |
|---|---|---|
| Title card task title (hero) | 96 px | 84 px |
| Title card logo | 110 px tall x `logo_scale` | 120 px |
| Title card subtitle (body) | 36 px, muted | 34 px |
| Step title (heading) | 50 px, ink | 60 px |
| Step detail (body) | 28 px, muted | 34 px |
| Top bar task and "Step N of M" (label) | 24 px, muted | 26 px; task hidden |
| Badge | 60 px circle, accent, number in hero face, `accent_ink` | same |
| Done card title (hero) | 80 px | 72 px |
Headings run through title case. `accent_last_word` paints the title's last word in the accent.

## Timing
| Beat | Value |
|---|---|
| Intro length | max(narration line 0 + 0.9 s, 3.0 s); voice starts at 0.9 s |
| Title card | logo rises at 0.05 s, title lines at 0.35 s (+0.08 s per line), subtitle 0.6 s, SHVR mark 0.9 s; 0.9 s expo-out each |
| Step length | max(narration + 1.1 s, last click time + 1.6 s); voice 0.25 s in |
| Step entrance | badge 0.05 s (0.5 s, scale 0.6 to 1), title 0.10 s, detail 0.22 s (0.7 s expo-out, rise 26 px) |
| Step crossfade | 0.35 s, sine in-out |
| Camera push | starts 0.8 s before the click, sine in-out; return over the last 0.7 s |
| Cursor | 0.9 s glide before each click, 30 px arc; press 0.86 for 0.16 s |
| Click ripple | 0.6 s, radius 10 to 54 px, 5 px, mark colour, alpha 220 to 0 |
| Done card | 3.6 s: circle 0.6 s, check from 0.25 s over 0.4 s, title 0.15 s, line 0.35 s, logo 1.0 s; last 0.6 s fades to the background |

## Sound
See the table in SKILL.md. Voice lines normalised to the same loudness; SFX peak-normalised then set by `sfx_db`; music -18 dB with
1.5 s fades; master loudnorm -16 LUFS, TP -1.5.
