"""Shared by render_tutorial.py (video) and render_pdf.py (printable guide), so both show exactly the same screens.

load(tut, brand)      -> (cfg, style, kit_slug, own_kit_slug, kit_dir, theme)
prepare_frames(...)   -> list of PIL images: privacy blur first (also saved to <tut>/frames/), then the orange highlight boxes recoloured
                         to the kit's mark colour
heading(text)         -> title case (owner rule 2026-11-25)
"""
import json, os, numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ORANGE = np.array([255, 106, 0], float)

def heading(t): return " ".join(w[:1].upper() + w[1:] for w in t.split(" "))

def load(tut, brand=None):
    cfg = json.load(open(os.path.join(tut, "tutorial.json"))); sty = json.load(open(os.path.join(HERE, "style.json")))
    own = cfg.get("brand_kit", sty.get("brand_kit", "shvr")); kit = brand or own; kdir = os.path.join(ROOT, "brand", kit)
    return cfg, sty, kit, own, kdir, json.load(open(os.path.join(kdir, "theme.json")))

def blur(im, boxes):
    for x0, y0, x1, y1 in boxes:
        reg = im.crop((x0, y0, x1, y1))
        reg = reg.resize((max(1, (x1 - x0) // 10), max(1, (y1 - y0) // 10)), Image.BILINEAR).resize((x1 - x0, y1 - y0), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        im.paste(reg, (x0, y0))
    return im

def recolor(im, mark):
    if tuple(mark) == (255, 106, 0): return im
    a = np.asarray(im).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx, mn = a.max(2), a.min(2)
    hue_ok = (r >= g) & (g >= b) & (r - b > 40) & ((g - b) < 0.62 * (r - b)) & ((g - b) > 0.2 * (r - b))   # orange hues only
    w = np.where(hue_ok, np.clip((mx - mn) / 255.0, 0, 1), 0)[..., None]                                    # anti-aliased edges blend
    return Image.fromarray(np.clip(a + w * (np.array(mark, float) - ORANGE), 0, 255).astype(np.uint8))

def prepare_frames(tut, cfg, theme, save_blurred=True):
    out = []; os.makedirs(os.path.join(tut, "frames"), exist_ok=True)
    for k, s in enumerate(cfg["steps"]):
        im = blur(Image.open(os.path.join(tut, s["frame"])).convert("RGB"), [p["box"] for p in cfg.get("privacy", []) if p["step"] == k + 1])
        if save_blurred: im.save(os.path.join(tut, "frames", f"step{k + 1}.png"))
        if cfg.get("recolor_highlights", True): im = recolor(im, theme["colors"]["mark"])
        out.append(im)
    return out

# ---------------------------------------------------------------------------------------------------------------------------------
# Live screen recordings (tutorial.json "source": "recording"). The card plays the footage instead of a still.
# Each step: "clip": [start, end] in recording seconds; each target: "t" = recording time of the real click, "at" = step time when the
# voice names the button. The time map makes every real click land on its "at": before a click the footage holds on the clip's
# current frame and then plays at 1x into the click (or fast-forwards if the voice is quicker than the hand); after the last click it
# plays at 1x and holds on the result.
import subprocess

def rec_info(path):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                 "-of", "json", path]).decode(); j = json.loads(o); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d), float(j["format"]["duration"])

def step_time_map(step, d):
    a, b = step["clip"]; anchors = [(0.0, a)] + [(g["at"], g["t"]) for g in step["targets"]] + [(d, b)]; segs = []; warn = []
    for i, ((s0, r0), (s1, r1)) in enumerate(zip(anchors, anchors[1:])):
        ds, dr = max(1e-6, s1 - s0), max(0.0, r1 - r0); last = i == len(anchors) - 2
        if dr > ds * 1.02 and dr / ds > 2.5: warn.append(f"segment {i} fast-forwards {dr / ds:.1f}x (voice shorter than the action)")
        segs.append((s0, s1, r0, r1, last))
    def f(ts):
        for s0, s1, r0, r1, last in segs:
            if ts <= s1 or (s0, s1) == segs[-1][:2]:
                ds, dr = s1 - s0, r1 - r0; u = ts - s0
                if dr >= ds: return r0 + min(dr, u * dr / ds)                     # 1x or faster
                return (r0 + min(dr, u)) if last else (r0 if u < ds - dr else r0 + (u - (ds - dr)))   # play-then-hold / hold-then-play
        return b
    return f, warn

class Recording:
    """Sequential frame reader with a small cache; random access (stills, crossfade back-looks) falls back to a single-frame seek."""
    def __init__(self, path, privacy=()):
        self.path = path; self.W, self.H, self.fps, self.dur = rec_info(path); self.privacy = list(privacy); self.cache = {}; self._open()
    def _open(self):
        self.p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); self.pos = -1; self.cur = None
    def _blur(self, im, t):
        return blur(im, [p["box"] for p in self.privacy if p.get("from", 0) <= t <= p.get("to", 1e9)])
    def _grab(self, t):
        raw = subprocess.run(["ffmpeg", "-v", "quiet", "-ss", f"{t:.3f}", "-i", self.path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        return Image.frombytes("RGB", (self.W, self.H), raw[: self.W * self.H * 3]) if len(raw) >= self.W * self.H * 3 else Image.new("RGB", (self.W, self.H))
    def get(self, t):
        i = max(0, min(int(round(t * self.fps)), int(self.dur * self.fps) - 1))
        if i in self.cache: return self.cache[i]
        if i < self.pos: im = self._grab(i / self.fps)
        else:
            sz = self.W * self.H * 3
            while self.pos < i:
                raw = self.p.stdout.read(sz)
                if len(raw) < sz: break
                self.pos += 1; self.cur = raw
            im = Image.frombytes("RGB", (self.W, self.H), self.cur) if self.cur else self._grab(t)
        im = self._blur(im, i / self.fps)
        if len(self.cache) > 4: self.cache.pop(next(iter(self.cache)))
        self.cache[i] = im; return im
    def reset(self):
        self.p.kill(); self.cache = {}; self._open()
