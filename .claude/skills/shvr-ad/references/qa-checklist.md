# QA: before Jason sees it, and before it runs

## Stills (`--stills`, both formats)
- Every headline fits, nothing orphaned on a last line, the accent lands on the right word.
- 9:16: nothing important above y 250 or below y 1500.
- Each product card is readable and its chip doesn't cover the part that proves the point.
- `frames/`: no name, phone, email, address or dollar amount readable in any shot. No other brand's logo, no people.

## Watch (both MP4s, with sound, then once muted)
- The name is said the way Jason says it.
- The turn lands: the night is quiet and uneasy, the music arrives with "Now picture this".
- Each chip stamps on the word it names. The button pops on "Book a demo".
- Muted, the headlines alone tell the story.

## Gates
`python3 ads/gates.py ads/<name>`: size, 60 fps, -16 LUFS, peak, no em dashes, no dollar figures, privacy notes, review state.

## Before a paid ad runs (the gates can't check these)
- **Voice licence**: ElevenLabs Starter or higher, and the lines regenerated on that plan. The free plan is not licensed for commercial use.
- **Music licence**: confirm the bed's licence covers paid advertising, or swap in a cleared track (`"music"` in ad.json, file in `standard/music/`).
- **Platform rules**: no income claims, no "you" + a personal hardship stated as fact about the viewer in the ad text (Meta personal attributes policy).
- **Jason has watched it**: `review.jason_watched: true`, set only when he says so.
