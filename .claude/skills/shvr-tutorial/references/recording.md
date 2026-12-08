# Live screen recordings (the preferred source)

Jason, 2026-12-02: "in a real setting, preferably, it would be a high quality voice, preferably a man, and a live screen
recording/walkthrough". Screenshots stay as the fallback (fast, no recording session needed). Everything else is the same: brand kit,
headings, sound map, voice (Brian), privacy, gates, review.

## 1. Capture (send this to whoever records)
- **Use a demo or test record.** No real customer on screen if it can be avoided; whatever real data shows gets blurred. Never record
  a live store's saved data for its own sake, and never export it.
- Desktop browser, window sized to **1920x1080** (or 1440x900 on a Mac at 2x), browser zoom 100%, bookmarks bar hidden,
  notifications off (Do Not Disturb), one tab.
- Record at **60 fps** (OBS, or macOS Cmd+Shift+5, or Loom/ScreenStudio exported as MP4 without their own zooms, music or webcam).
  No cursor highlight or click effects: the renderer adds the ripple and the click sound.
- **One take per task**, top to bottom. Move the mouse deliberately, **stop on each button for half a second before clicking**,
  then wait about a second after each click for the page to settle. Mistakes are fine; just redo that click and keep going (we cut).
- No talking needed: the narration is written and voiced separately. If someone talks while recording, it's ignored.
- Send the raw MP4 (and ideally a note: "the clicks are Sales, search 2211, Preview, Open estimate ...").

## 2. Mark it up
1. Put it at `tutorials/<topic>/source/recording.mp4`.
2. `python3 standard/scan_recording.py tutorials/<topic>/source/recording.mp4` → contact sheets with timestamps every 0.5 s and the
   moments the screen changed. The frame just before a big change is usually a click.
3. In tutorial.json set `"source": "recording"`, `"recording": "source/recording.mp4"`, a top-level `"body"` (the app area in recording
   pixels, cropping browser chrome), and per step:
   - `"clip": [start, end]` in recording seconds (start just before the cursor starts moving; end once the result is on screen;
     leave the fumbles out: steps can skip any part of the recording)
   - each target: `"box"` (the button, recording pixels), `"t"` (the recording time of the real click), `"at"` (the step time when the
     voice names it, as in writing.md)
4. Privacy boxes take recording pixels and a time range: `{"box": [...], "from": 12.0, "to": 31.5, "why": "customer name"}`. A field
   that's on screen for the whole recording: leave out from/to. Check the zoomed stills: zoom makes blur edges bigger.

## 3. What the renderer does with it
- The card plays the footage inside the brand frame. The camera pushes in on each target exactly as for stills.
- **Time map**: every real click lands on its `at`. Before a click the footage holds and then plays at 1x into the click (or speeds up
  if the voice is quicker than the hand; the renderer prints a warning above 2.5x: then lengthen the line or trim the clip). After the
  last click it plays at 1x and holds on the result. The viewer never waits through loading spinners longer than the voice does.
- The real cursor is in the footage, so the drawn cursor is off (`"draw_cursor": true` turns it back on). The ripple, click sound and
  every other cue stay.
- `--stills` works the same; use it.

## 4. Narration over a recording
Same rules (writing.md), same voice (Brian). Write the lines after marking the clips, so each line matches what the footage shows.
A human read (Jason or a staff member) also works: drop `vo/line0.mp3 ... lineN.mp3` in place and skip make_voice.py; record in a quiet
room, one file per line, and never clean up or cut what they said beyond trimming silence.
