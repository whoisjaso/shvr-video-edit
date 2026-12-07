#!/usr/bin/env python3
"""Checks before anyone sees an ad. usage: python3 ads/gates.py ads/<name>
Fails on: a missing render, wrong size or frame rate, loudness off -16 LUFS by more than 1, peak above -1.5 dB, an em dash or a dollar
figure in any text or voice line, a shot with no privacy entry, missing privacy_notes. Prints the review state: nothing runs until
review.jason_watched is true."""
import json, os, re, subprocess, sys
AD = sys.argv[1].rstrip("/"); cfg = json.load(open(os.path.join(AD, "ad.json"))); ok = True
def gate(name, good, note=""):
    global ok; ok &= bool(good); print(("PASS  " if good else "FAIL  ") + name + (f"  ({note})" if note else ""))
text = json.dumps({k: cfg[k] for k in ("lines", "phone") if k in cfg}, ensure_ascii=False)
gate("no em dashes", "\u2014" not in text); gate("no dollar figures", not re.search(r"\$\s?\d", text))
gate("privacy notes written", bool(cfg.get("privacy_notes")))
used = {l["shot"] for l in cfg["lines"] if l.get("shot")}
gate("every shot has blur and crop entries", all(s in cfg.get("shots", {}) and os.path.exists(os.path.join(AD, "frames", s + ".png")) for s in used), "look at frames/ yourself")
for fmt, (w, h) in {"16x9": (1920, 1080), "9x16": (1080, 1920)}.items():
    f = os.path.join(AD, "output", f"{cfg['slug']}_{fmt}.mp4")
    if not os.path.exists(f): gate(f"{fmt} rendered", False); continue
    p = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", f], text=True).strip()
    gate(f"{fmt} {w}x{h} at 60 fps", p == f"{w},{h},60/1", p)
    e = subprocess.run(["ffmpeg", "-nostats", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); pk = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
    gate(f"{fmt} loudness", abs(i + 16) <= 1 and pk <= -1.5, f"{i} LUFS, peak {pk} dB")
print("REVIEW  jason_watched =", cfg.get("review", {}).get("jason_watched", False), "(an ad runs only after Jason has watched it)")
sys.exit(0 if ok else 1)
