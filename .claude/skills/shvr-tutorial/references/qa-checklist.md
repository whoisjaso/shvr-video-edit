# QA: stills, watch, gates, hand-off

Nothing reaches Jason that fails this list; nothing reaches a franchise owner that Jason hasn't watched.

## 1. Stills (before spending minutes on a render)
`python3 standard/render_tutorial.py tutorials/<topic> --format both [--brand <slug>] --stills`, then open every PNG in `stills/`:
- [ ] Title card: logo sharp and readable, title fits on 1 to 2 lines, nothing touches the edges, last-word accent looks intentional.
- [ ] Each step: title and detail fully visible (9:16 wraps more), badge number right, step counter and dots right.
- [ ] The card shows the right part of the screen; the highlight is inside the zoomed view; the cursor sits on the target.
- [ ] Highlight boxes took the brand colour and nothing else in the app changed colour (if the app has orange UI, set
      `"recolor_highlights": false`).
- [ ] Privacy: every name, address, phone, email, staff/crew name and unneeded dollar amount is unreadable. Zoomed views make blurs
      bigger: check the zoomed still, not just `frames/`.
- [ ] Done card: check, title, line and logo spaced evenly.

## 2. Watch (both formats, with sound, start to finish)
- [ ] The voice names each button as the cursor clicks it (within about half a second).
- [ ] Every beat has its sound and none is louder than the voice; nothing doubles up (two whooshes at once).
- [ ] Motion is smooth: no jumps between steps, no jitter in the camera.
- [ ] The words on screen match what the voice says.
- [ ] Under 75 seconds.

## 3. Gates
`python3 standard/gates.py tutorials/<topic> [--brand <slug>]` must print `all gates pass`: 60/1 fps and the right size for both
formats, -16 LUFS ±1, true peak ≤ -1 dBTP, no em dashes, no dollar figures, narration files present, privacy notes written.

## 4. Hand-off
1. Send Jason both MP4s (SendUserFile) with one line: what it teaches, who it's for, the kit, the length.
2. Commit the tutorial (outputs included) and push the branch.
3. After Jason watches and OKs it: set `review.jason_watched: true`, commit.
4. Only then does it go to the franchise owner or staff member. Set `review.sent_to_franchise_owner: true` with the date.
5. Update the README tutorials table.
