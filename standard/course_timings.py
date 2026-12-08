#!/usr/bin/env python3
"""Word timestamps for every voiced scene (faster-whisper), for the after-render pronunciation check.
usage: python3 standard/course_timings.py courses/<name> [--model base.en]
Writes courses/<name>/vo/timings.json {"<scene>": {"words": [["word", start_s], ...], "text": "..."}} and prints a word-accuracy line per scene.
Then: python3 standard/pronunciation_check.py courses/<name>/course.json --timings courses/<name>/vo/timings.json --vo courses/<name>/vo --clips courses/<name>/vo/check
"""
import difflib, json, os, re, subprocess, sys, numpy as np
from faster_whisper import WhisperModel
C = sys.argv[1].rstrip("/"); M = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "base.en"
cfg = json.load(open(os.path.join(C, "course.json"))); model = WhisperModel(M, device="cpu", compute_type="int8"); out = {}
norm = lambda t: re.sub(r"[^a-z0-9' ]", " ", re.sub(r"\[([^\]]+)\]\(/[^/]+/\)", r"\1", t).lower().replace("-", " ")).split()
for ch in cfg["chapters"]:
    for sc in ch["scenes"]:
        f = os.path.join(C, "vo", sc["id"] + ".wav")
        if not sc.get("say") or not os.path.exists(f): continue
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        segs, _ = model.transcribe(a, language="en", word_timestamps=True, beam_size=5)
        words = [[re.sub(r"[^a-z0-9']", "", w.word.lower()), round(w.start, 2)] for s in segs for w in s.words]
        heard = " ".join(w for w, _ in words); want = norm(sc["say"])
        for a_, b_ in cfg.get("say_as", {}).items(): want = [b_.lower() if w == a_.lower() else w for w in want]
        r = difflib.SequenceMatcher(None, " ".join(want).split(), heard.split()).ratio()
        out[sc["id"]] = {"words": words, "text": heard, "accuracy": round(r, 3)}; print(f"{sc['id']:10s} {r:.2f}  {heard[:110]}")
json.dump(out, open(os.path.join(C, "vo", "timings.json"), "w"), indent=0)
