# The printable guide (PDF)

Every tutorial also ships as a PDF the staff member can print or keep open: `python3 standard/render_pdf.py tutorials/<topic>
[--brand <slug>] [--per-page 1|2]` → `output/<topic>[_<brand>].pdf`, US Letter.

- Built from the same tutorial.json, brand kit, privacy blur and highlight recolour as the video (shared code in `standard/tutorial_lib.py`),
  so the video and the guide never disagree. Change the words in tutorial.json, rebuild both.
- **Cover** in the brand's colours: logo, title (title case, accent on the last word where the kit does that), subtitle, "N steps",
  "about N minute video" (from the last render's timeline), "Keep it open next to SHVR"; the small SHVR mark under franchise kits.
- **Step pages are white** (printer-friendly, also for dark kits): badge in the accent, step title in the kit's heading face, the detail
  line, the screenshot (the step's `body` crop). Two steps per page by default; `--per-page 1` for big screenshots.
- **Done block** after the last step: check in the accent, the outro title and line. Footer on every page: logo, task, "Page n of N".
- Text is real text (searchable, sharp at any zoom), set in the kit's fonts; Chromium prints it (Playwright).
- Recording tutorials: the PDF needs stills; it uses each step's `frame` if set, so save one screenshot per step (or grab the frame at
  each click with ffmpeg: `ffmpeg -ss <t> -i recording.mp4 -frames:v 1 source/stepN.png`) and run the same privacy boxes on them.
- QA: open every page; check the blur on the full-size screenshot; nothing cut off; page count sensible. Same review rule: Jason sees
  it before any franchise owner does.
