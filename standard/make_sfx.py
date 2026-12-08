#!/usr/bin/env python3
"""Make the SHVR tutorial sound set (owned, safe to commit) with ElevenLabs sound generation.

usage: python3 standard/make_sfx.py [name ...]        (no names = every cue below that is missing; --force to remake)

Each cue is trimmed to its onset (sync at 0 ms), faded out, peak-normalised to -3 dBFS and saved as standard/sfx/<name>.wav.
The renderer places every cue on its event (see STANDARD.md section 6 for which event gets which sound).
The click stays the Kenney CC0 mouse click (click.ogg): a real mouse is what the viewer's hand knows.
"""
import json, os, subprocess, sys, urllib.request, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "sfx"); SR = 48000
CUES = {   # name: (prompt, seconds)
    "intro_swell": ("soft airy rising swell that resolves into a gentle clean tonal hit, modern software product intro, calm, premium", 2.0),
    "logo_hit":    ("soft deep sub thump with a short airy shimmer tail, clean modern logo reveal, minimal, premium", 1.4),
    "text_in":     ("very soft short airy swish for text sliding into place, subtle modern interface motion", 0.5),
    "badge_pop":   ("tiny soft rounded UI pop, single bubble pop, clean modern app, subtle", 0.5),
    "zoom_in":     ("smooth soft air swoosh for a camera zooming in, gentle, short, modern", 0.8),
    "zoom_out":    ("smooth soft reverse air swoosh for a camera pulling back out, gentle, short, modern", 0.8),
    "step_whoosh": ("soft clean whoosh transition between two slides, airy, modern, smooth, not harsh", 0.8),
    "done_chime":  ("warm bright success chime, two soft ascending bell notes, modern app task complete, pleasant", 1.5),
}

def gen(name, prompt, secs):
    req = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation", method="POST",
        data=json.dumps({"text": prompt, "duration_seconds": secs, "prompt_influence": 0.7}).encode(),
        headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy-injected"), "Content-Type": "application/json"})
    mp3 = os.path.join(OUT, f".{name}.mp3"); open(mp3, "wb").write(urllib.request.urlopen(req, timeout=120).read())
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", mp3, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
    os.remove(mp3)
    env = np.abs(a).max(1); pk = env.max() + 1e-9
    on = max(0, int(np.argmax(env > pk * 0.06)) - int(0.004 * SR))             # onset at 6 % of peak, keep 4 ms of pre-roll
    a = a[on:]; quiet = np.where(env[on:] > pk * 0.003)[0]; a = a[: (quiet[-1] + 1) if len(quiet) else len(a)]
    f = min(len(a), int(0.08 * SR)); a[-f:] *= np.linspace(1, 0, f)[:, None]    # 80 ms fade-out
    a = a / (np.abs(a).max() + 1e-9) * 10 ** (-3 / 20)
    out = os.path.join(OUT, f"{name}.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s16le", out], input=a.astype(np.float32).tobytes(), check=True)
    print(f"{name:12s} {len(a) / SR:.2f}s  {out}")

names = [n for n in sys.argv[1:] if not n.startswith("--")] or list(CUES)
for n in names:
    if "--force" in sys.argv or not os.path.exists(os.path.join(OUT, f"{n}.wav")): gen(n, *CUES[n])
