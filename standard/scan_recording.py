#!/usr/bin/env python3
"""Help mark up a raw screen recording: a timestamped contact sheet and the moments the screen changes.

usage: python3 standard/scan_recording.py tutorials/<topic>/source/recording.mp4 [--every 0.5]

Writes next to the recording:
  recording_sheet_N.png   frames every 0.5 s with their time stamped on them (look at these to find each click and each step's start/end)
  recording_changes.txt   times where the screen changed a lot (page loads, dialogs opening): the frame BEFORE a change is usually the click
Then fill tutorial.json: each step's "clip" [start, end], each target's "t" (the click, in recording seconds) and "box" (recording pixels).
"""
import os, subprocess, sys, re
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tutorial_lib as L

REC = sys.argv[1]; EVERY = float(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 0.5
W, H, FPS, DUR = L.rec_info(REC); base = os.path.splitext(REC)[0]
tw = 480; th = round(H * tw / W); cols, rows = 4, 5
raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", REC, "-vf", f"fps=1/{EVERY},scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
n = len(raw) // (tw * th * 3); f = ImageFont.truetype(os.path.join(L.HERE, "fonts", "Inter.ttf"), 22)
for s in range(0, n, cols * rows):
    sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (20, 20, 20)); d = ImageDraw.Draw(sheet)
    for j in range(s, min(n, s + cols * rows)):
        im = Image.frombytes("RGB", (tw, th), raw[j * tw * th * 3:(j + 1) * tw * th * 3]); x, y = ((j - s) % cols) * tw, ((j - s) // cols) * (th + 34)
        sheet.paste(im, (x, y + 34)); d.text((x + 8, y + 4), f"{j * EVERY:6.2f} s", font=f, fill=(255, 255, 255))
    sheet.save(f"{base}_sheet_{s // (cols * rows) + 1}.png")
e = subprocess.run(["ffmpeg", "-v", "info", "-i", REC, "-vf", "select='gt(scene,0.012)',showinfo", "-f", "null", "-"], capture_output=True, text=True).stderr
times = [float(t) for t in re.findall(r"pts_time:([\d.]+)", e)]
open(f"{base}_changes.txt", "w").write("\n".join(f"{t:.2f}" for t in times) + "\n")
print(f"{W}x{H} at {FPS:.2f} fps, {DUR:.1f} s; {n} thumbnails on {(n + cols * rows - 1) // (cols * rows)} sheets; {len(times)} screen changes:",
      " ".join(f"{t:.1f}" for t in times[:40]))
