#!/usr/bin/env python3
"""Render a long-form SOP training course (several chapters, motion-graphic scenes, screen recordings) in a ResiBrands brand kit.

usage:  python3 standard/render_course.py courses/<name> [--stills] [--part A|B|all] [--jobs 3] [--draft]
  --stills  one PNG per scene (at its settled moment) and per chapter card in courses/<name>/stills/, plus contact.png. No video. Look first.
  --part    which part to render (course.json "parts"); default all, then the parts are also joined into one full file.
  --jobs    chapters rendered in parallel (default 3).
  --draft   fast encode for review only.
Reads courses/<name>/course.json and the voice in courses/<name>/vo/ (standard/course_voice.py). Screen scenes play the take in
courses/<name>/source/<shot>.mp4 when it exists (scene "clip": {"in", "out", "speed"}, privacy boxes in "privacy"); until then they show a
labelled mock of the screen with no data in it. Writes courses/<name>/output/<name>_<part>_16x9.mp4 (60 fps, -16 LUFS) and timeline.json.

Scene kinds: open, phases, screen, cards, checklist, recap, rule, flow, split, calendar, dial, message, close (fields: course README).
A callout or item lands on the moment its "at" phrase is spoken (sentence timing from the voice, then the phrase's place in it).
Every beat has a sound (STANDARD.md section 6): whoosh between scenes, text_in or badge_pop on each element, warn_tone on cautions,
click on each wizard dot, type_soft while text types, clock_tick_bed under the clock, done_chime only at phase ends.
"""
import json, math, os, re, subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); COURSE = sys.argv[1].rstrip("/")
arg = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
CFG = json.load(open(os.path.join(COURSE, "course.json"))); STY = json.load(open(os.path.join(HERE, "style.json")))
KIT = arg("--brand", CFG.get("brand_kit", "shvr")); KDIR = os.path.join(ROOT, "brand", KIT); TH = json.load(open(os.path.join(KDIR, "theme.json")))
STILLS = "--stills" in sys.argv; DRAFT = "--draft" in sys.argv; SEGMENT = arg("--segment"); PART = arg("--part", "all"); JOBS = int(arg("--jobs", "3"))
W, H, FPS = 1920, 1080, 60; SLUG = os.path.basename(COURSE); OUT = os.path.join(COURSE, "output")
C = {k: tuple(v) for k, v in TH["colors"].items()}
INK, MUTED, ACCENT, AINK, MARK, LINE, PAPER = (C[k] for k in ("ink", "muted", "accent", "accent_ink", "mark", "line", "paper"))
WARN = (236, 128, 108); PANEL = (14, 24, 29); DIM = (40, 56, 63)
LEAD, XFADE = 0.2, 0.22
MARKUP = re.compile(r"\[([^\]]+)\]\(/([^/]+)/\)")

# ---------------------------------------------------------------- helpers
_fc = {}
def font(role, size):
    if (role, size) not in _fc:
        f, w = TH["fonts"][role]; ft = ImageFont.truetype(os.path.join(HERE, "fonts", f), size)
        if w: ft.set_variation_by_name(w)
        _fc[role, size] = ft
    return _fc[role, size]
def expo(x): x = min(1, max(0, x)); return 1 - pow(2, -10 * x) if x < 1 else 1.0
def inout(x): x = min(1, max(0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def heading(t): return " ".join(w[:1].upper() + w[1:] for w in t.split(" "))
def plain(t): return MARKUP.sub(lambda m: m.group(1), t)
def fade(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, a)))); return im
def wrap(text, f, width):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8))); lines, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if d.textlength(nxt, font=f) <= width or not cur: cur = nxt
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])
def tlen(s, f): return ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(s, font=f)
def text_layer(lines, f, fill, lh, width=None, align="left"):
    width = width or int(max([tlen(l, f) for l in lines] + [1])) + 8; im = Image.new("RGBA", (width, lh * len(lines) + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = (width - tlen(l, f)) / 2 if align == "center" else 0; d.text((x, i * lh), l, font=f, fill=fill)
    return im
def rise(img, lay, x, y, t, t0, dur=0.45, dy=24):
    dur = min(dur, 0.5)
    p = expo((t - t0) / dur)
    if p > 0: img.alpha_composite(fade(lay, p), (int(x), int(y + (1 - p) * dy)))
def rrect(size, r, fill, outline=None, width=2):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill, outline=outline, width=width); return im
def logo_img(path, h, tint=None):
    im = Image.open(path).convert("RGBA"); im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    if tint: im = Image.merge("RGBA", [Image.new("L", im.size, c) for c in tint] + [im.getchannel("A")])
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
def background():
    g = np.linspace(0, 1, H)[:, None, None]; base = np.array(C["bg_top"], float) * (1 - g) + np.array(C["bg_bottom"], float) * g
    yy, xx = np.mgrid[0:H, 0:W]; glow = np.exp(-(((xx - W * 0.5) ** 2 + (yy + 0.15 * H) ** 2) / (0.75 * W) ** 2) * 2.2)[..., None] * 0.85
    return Image.fromarray(np.clip(base * (1 - glow) + np.array(C["glow"], float) * glow, 0, 255).astype(np.uint8)).convert("RGBA")
def pixel_noise(w, h, seed):                                  # what a blurred cell looks like: colour noise, pixelated and blurred (no data)
    r = np.random.default_rng(seed); a = (r.random((max(1, h // 6), max(1, w // 6), 3)) * 90 + 60).astype(np.uint8)
    im = Image.fromarray(a).resize((w, h), Image.NEAREST).filter(ImageFilter.GaussianBlur(4)); return im.convert("RGBA")
def check_mark(d, cx, cy, s, col, p=1.0, width=6):
    pts = [(cx - 0.42 * s, cy + 0.02 * s), (cx - 0.12 * s, cy + 0.3 * s), (cx + 0.45 * s, cy - 0.32 * s)]
    if p <= 0: return
    if p < 0.4: q = p / 0.4; d.line([pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * q, pts[0][1] + (pts[1][1] - pts[0][1]) * q)], fill=col, width=width)
    else: q = (p - 0.4) / 0.6; d.line([pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * q, pts[1][1] + (pts[2][1] - pts[1][1]) * q)], fill=col, width=width, joint="curve")
def dur_of(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))

BG = background(); LOGO = logo_img(os.path.join(KDIR, TH["logo"]), 34); LOGO_BIG = logo_img(os.path.join(KDIR, TH["logo"]), 64)
SYSD = os.path.join(ROOT, "brand", "systems")                 # the outside tools the course names, by their own marks (brand/systems/NOTICE.md)
def sysl(name, h, a=1.0): return fade(logo_img(os.path.join(SYSD, name), h), a) if os.path.exists(os.path.join(SYSD, name)) else Image.new("RGBA", (1, 1))
SHVR_ICON = logo_img(os.path.join(ROOT, "brand", "shvr", "app_icon_512.png"), 20)
TAB_ICON = {"sheets": sysl("gsheets_icon.png", 20), "hcp": sysl("hcp_icon.png", 20), "shvr": SHVR_ICON}
T1P_LOGO = logo_img(os.path.join(ROOT, "brand", "t1p", "logo_white.png"), 120) if os.path.exists(os.path.join(ROOT, "brand", "t1p", "logo_white.png")) else None
CHAPTERS = {c["id"]: c for c in CFG["chapters"]}
NUMBERED = [c["id"] for p in CFG["parts"] for c in (CHAPTERS[i] for i in p["chapters"]) if c.get("card", True)]
PART_OF = {cid: p for p in CFG["parts"] for cid in p["chapters"]}

# ---------------------------------------------------------------- voice timing and anchors
def vo_meta(sid):
    p = os.path.join(COURSE, "vo", sid + ".json")
    return json.load(open(p)) if os.path.exists(p) else None
def anchor(sc, phrase, default):
    m = sc.get("_vo")
    if not phrase or not m: return default
    ph = plain(phrase).lower()
    for s0, s1, text in m["sents"]:
        i = text.lower().find(ph)
        if i >= 0: return LEAD + s0 + (s1 - s0) * (i / max(1, len(text)))
    print(f"  ! {sc['id']}: phrase not found in the voice: {phrase!r}"); return default

def frames(d): return int(math.ceil(d * FPS))
def scene_duration(sc):
    m = sc.get("_vo"); vo = m["dur"] if m else max(2.5, len(plain(sc.get("say", ""))) / 15)
    tail = {"rule": 0.55, "checklist": 0.7, "recap": 0.9, "close": 2.2, "open": 0.5, "message": 0.7}.get(sc["kind"], 0.35)
    d = LEAD + vo + tail
    if sc["kind"] == "message": d = max(d, 0.6 + len(sc["text"]) / 48 + 1.2)
    clip = clip_path(sc)
    if clip: c = sc.get("clip", {}); d = max(d, ((c.get("out") or dur_of(clip)) - c.get("in", 0)) / c.get("speed", 1.0) + 0.6)
    return frames(max(d, 2.2)) / FPS
def clip_path(sc):
    if sc.get("kind") != "screen" or not sc.get("shot"): return None
    p = os.path.join(COURSE, "source", sc.get("clip", {}).get("file", sc["shot"] + ".mp4")); return p if os.path.exists(p) else None

CARD_D = frames(1.6) / FPS
def timeline():
    """[(part, [segment]), ...]; a segment is one chapter: optional chapter card then its scenes, with absolute start times inside the part."""
    out = []
    for p in CFG["parts"]:
        t = 0.0; segs = []
        for cid in p["chapters"]:
            ch = CHAPTERS[cid]; seg = {"id": cid, "start": t, "items": []}
            if ch.get("card", True): seg["items"].append({"kind": "chapter", "id": cid + "-card", "start": t, "dur": CARD_D, "ch": ch}); t += CARD_D
            for sc in ch["scenes"]:
                sc["_vo"] = vo_meta(sc["id"]); d = scene_duration(sc); seg["items"].append(dict(sc, start=t, dur=d, ch=ch)); t += d
            seg["dur"] = t - seg["start"]; segs.append(seg)
        out.append((p, segs))
    return out

# ---------------------------------------------------------------- shared chrome
fHead, fSub, fLab, fSmall = font("heading", 52), font("body", 28), font("label", 25), font("label", 20)
def topbar(ch):
    img = BG.copy(); d = ImageDraw.Draw(img); y = 46
    img.alpha_composite(LOGO, (80, y)); d.text((80 + LOGO.width + 20, y + 5), "·   " + heading(CFG.get("short", CFG["title"])), font=fSmall, fill=MUTED)
    if ch and ch["id"] in NUMBERED:
        k, n = NUMBERED.index(ch["id"]), len(NUMBERED); part = PART_OF[ch["id"]]; lab = f"{part['title'].split(':')[0]}  ·  Chapter {k + 1} of {n}"
        dw = n * 18; lw = tlen(lab, fSmall); d.text((W - 80 - dw - 22 - lw, y + 5), lab, font=fSmall, fill=MUTED)
        for i in range(n):
            x = W - 80 - dw + i * 18 + 4; col = ACCENT if i == k else (C["dot_done"] if i < k else C["dot_next"]); d.ellipse([x, y + 12, x + 9, y + 21], fill=col)
    return img
class Scene:
    settle = None                                             # after this time the frame no longer changes (cached)
    def __init__(s, sc):
        s.sc, s.d = sc, sc["dur"]; s.cues = []; s.base = topbar(sc["ch"])
        s.head = text_layer(wrap(heading(sc["head"]), fHead, 1720), fHead, INK, 62) if sc.get("head") else None
        s.sub = text_layer(wrap(sc["sub"], fSub, 1720), fSub, MUTED, 38) if sc.get("sub") else None
        if s.head: s.cue(0.12, "text_in")
        s.conf = None
        if sc.get("confirm"):
            q = ", ".join(sc["confirm"]); lab = f"DRAFT  ·  placeholder, to confirm with Jason ({q})"; f = font("label", 19)
            s.conf = rrect((int(tlen(lab, f)) + 48, 36), 18, (38, 30, 22, 235), (190, 150, 90), 1); ImageDraw.Draw(s.conf).ellipse([14, 13, 24, 23], fill=(222, 170, 90))
            ImageDraw.Draw(s.conf).text((34, 7), lab, font=f, fill=(230, 205, 160))
    def at(s, phrase, default): return anchor(s.sc, phrase, default)
    def cue(s, t, name, gain=0.0): s.cues.append((t, name, gain))
    def chrome(s, t):
        img = s.base.copy()
        if s.head: rise(img, s.head, 80, 98, t, 0.05)
        if s.sub: rise(img, s.sub, 82, 166, t, 0.16)
        if s.conf: rise(img, s.conf, 80, H - 58, t, 0.6, 0.6, 10)
        return img
    def frame(s, t): return s.chrome(t)

# ---------------------------------------------------------------- open / close: a small painter's storefront in line art
def storefront(lit, w=980, h=520):
    S = 2; im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = 5 * S; col = ACCENT + (255,); soft = MUTED + (255,)
    X0, X1, Y0, Y1 = 120 * S, (w - 120) * S, 70 * S, (h - 40) * S
    if lit:                                                    # warm light in the window and doorway
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.rectangle([X0 + 60 * S, Y0 + 150 * S, X0 + 420 * S, Y1 - 70 * S], fill=(255, 214, 150, 120)); gd.rectangle([X1 - 260 * S, Y0 + 150 * S, X1 - 90 * S, Y1], fill=(255, 214, 150, 90))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30 * S))); d = ImageDraw.Draw(im)
    d.line([(30 * S, Y1), ((w - 30) * S, Y1)], fill=soft, width=3 * S)                                      # ground
    d.rectangle([X0, Y0, X1, Y1], outline=col, width=lw)                                                    # building
    d.rectangle([X0 - 20 * S, Y0 - 34 * S, X1 + 20 * S, Y0], outline=col, width=lw)                          # parapet
    d.rounded_rectangle([X0 + 210 * S, Y0 - 26 * S, X1 - 210 * S, Y0 - 8 * S], 6 * S, outline=soft, width=3 * S)  # sign board
    aw_y0, aw_y1 = Y0 + 70 * S, Y0 + 130 * S; n = 12; sw = (X1 - X0 + 40 * S) / n                           # striped awning with scallops
    for i in range(n):
        x = X0 - 20 * S + i * sw
        if i % 2 == 0: d.polygon([(x, aw_y0), (x + sw, aw_y0), (x + sw, aw_y1), (x, aw_y1)], fill=(ACCENT[0], ACCENT[1], ACCENT[2], 70))
        d.arc([x, aw_y1 - sw / 2, x + sw, aw_y1 + sw / 2], 0, 180, fill=col, width=3 * S)
    d.line([(X0 - 20 * S, aw_y0), (X1 + 20 * S, aw_y0)], fill=col, width=lw)
    if T1P_LOGO is not None:                                   # whose store it is: the brand's own mark on the facade
        lg = T1P_LOGO.resize((T1P_LOGO.width * S * 44 // T1P_LOGO.height, 44 * S), Image.LANCZOS); lg = fade(lg, 1.0 if lit else 0.75)
        im.alpha_composite(lg, (int((w * S - lg.width) / 2), int(Y0 + (aw_y0 - Y0 - lg.height) / 2))); d = ImageDraw.Draw(im)
    wx0, wy0, wx1, wy1 = X0 + 60 * S, Y0 + 170 * S, X0 + 420 * S, Y1 - 70 * S
    d.rectangle([wx0, wy0, wx1, wy1], outline=col, width=lw); d.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=col, width=3 * S)
    d.line([(wx0 - 14 * S, wy1 + 12 * S), (wx1 + 14 * S, wy1 + 12 * S)], fill=col, width=lw)               # sill
    for k, (px, ph_) in enumerate(((wx0 + 40 * S, 70), (wx0 + 100 * S, 52))):                              # paint cans in the window
        d.rectangle([px, wy1 - ph_ * S, px + 46 * S, wy1], outline=soft, width=3 * S); d.arc([px, wy1 - ph_ * S - 8 * S, px + 46 * S, wy1 - ph_ * S + 8 * S], 180, 360, fill=soft, width=3 * S)
    rx = wx0 + 230 * S; d.rounded_rectangle([rx, wy0 + 60 * S, rx + 110 * S, wy0 + 100 * S], 16 * S, outline=soft, width=3 * S)  # roller
    d.line([(rx + 110 * S, wy0 + 80 * S), (rx + 130 * S, wy0 + 80 * S), (rx + 130 * S, wy0 + 130 * S), (rx + 55 * S, wy0 + 130 * S), (rx + 55 * S, wy0 + 190 * S)], fill=soft, width=3 * S)
    dx0, dx1 = X1 - 260 * S, X1 - 90 * S
    d.rectangle([dx0, Y0 + 170 * S, dx1, Y1], outline=col, width=lw); d.rectangle([dx0 + 26 * S, Y0 + 200 * S, dx1 - 26 * S, Y0 + 330 * S], outline=col, width=3 * S)
    d.ellipse([dx1 - 40 * S, Y0 + 370 * S, dx1 - 24 * S, Y0 + 386 * S], fill=col)
    sx0, sy0, sx1, sy1 = dx0 + 34 * S, Y0 + 230 * S, dx1 - 34 * S, Y0 + 290 * S                              # OPEN sign on the door
    if lit: d.rounded_rectangle([sx0, sy0, sx1, sy1], 10 * S, fill=ACCENT + (255,))
    else: d.rounded_rectangle([sx0, sy0, sx1, sy1], 10 * S, outline=soft, width=3 * S)
    f = font("hero", 30 * S); tx = (sx0 + sx1) / 2 - tlen("OPEN", f) / 2; d.text((tx, sy0 + 10 * S), "OPEN", font=f, fill=AINK if lit else soft)
    return im.resize((w, h), Image.LANCZOS)
def title_runs(text, f, width):
    out = []
    for i, ln in enumerate(wrap(text, f, width)):
        last = i == len(wrap(text, f, width)) - 1
        if TH.get("accent_last_word") and last and " " in ln: a, b = ln.rsplit(" ", 1); out.append([(a + " ", INK), (b, ACCENT)])
        else: out.append([(ln, ACCENT if (TH.get("accent_last_word") and last) else INK)])
    return out
def runs_layer(runs, f, lh):
    wmax = int(max(sum(tlen(s, f) for s, _ in r) for r in runs)) + 10; im = Image.new("RGBA", (W, lh * len(runs) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, r in enumerate(runs):
        x = (W - sum(tlen(s, f) for s, _ in r)) / 2
        for s, c in r: d.text((x, i * lh), s, font=f, fill=c); x += tlen(s, f)
    return im
class Open(Scene):
    lit = False
    def __init__(s, sc):
        super().__init__(sc); s.head = s.sub = None; s.base = BG.copy()
        s.dark, s.light = storefront(False), storefront(True); fT = font("hero", 74)
        s.title = runs_layer(title_runs(heading(sc["head"]), fT, 1500), fT, 86); s.subl = text_layer([sc["sub"]], font("body", 34), MUTED, 44, W, "center")
        s.light_at = s.at(sc.get("light_at"), LEAD + 0.6 * sc["_vo"]["dur"] if sc.get("_vo") else 3.0) if s.lit else None
        if s.lit: s.cue(s.light_at, "done_chime"); s.cue(s.d - 2.2, "logo_hit")
        else: s.cue(0.0, "intro_swell"); s.cue(0.08, "logo_hit"); s.cue(0.9, "text_in")
    def frame(s, t):
        img = s.base.copy(); z = 1.0 + 0.05 * inout(t / s.d); sf = s.dark
        if s.lit:
            q = inout((t - s.light_at) / 0.9); sf = Image.blend(s.dark, s.light, q) if 0 < q < 1 else (s.light if q >= 1 else s.dark)
        if not s.lit:                                          # wipe the line art in from the left over 1.4 s
            p = inout((t - 0.2) / 1.4); m = Image.new("L", sf.size, 0); ImageDraw.Draw(m).rectangle([0, 0, int(sf.width * p), sf.height], fill=255)
            sf = sf.copy(); sf.putalpha(Image.fromarray(np.minimum(np.asarray(sf.getchannel("A")), np.asarray(m))))
        sw, sh = int(sf.width * z), int(sf.height * z); big = sf.resize((sw, sh), Image.BICUBIC)
        img.alpha_composite(big, ((W - sw) // 2, 150 - (sh - sf.height) // 2))
        if not s.lit:                                          # from HouseCall Pro, into SHVR
            hw_ = BRIDGE_HCP; gap = 150; tot = hw_.width + gap + LOGO_BIG.width; x0 = (W - tot) / 2; cy = 90
            rise(img, hw_, x0, cy - hw_.height / 2, t, 0.05, 0.5, 14); p = inout((t - 0.45) / 0.55)
            if p > 0:
                d = ImageDraw.Draw(img); ax0 = x0 + hw_.width + 28; ax1 = ax0 + (gap - 56) * p; d.line([(ax0, cy), (ax1, cy)], fill=ACCENT, width=5)
                if p > 0.85: d.polygon([(ax1 - 2, cy - 12), (ax1 + 14, cy), (ax1 - 2, cy + 12)], fill=ACCENT)
            rise(img, LOGO_BIG, x0 + hw_.width + gap, cy - LOGO_BIG.height / 2, t, 0.95, 0.5, 14)
        ty = 700; rise(img, s.title, 0, ty, t, 0.9 if not s.lit else 0.3, 0.9); rise(img, s.subl, 0, ty + 86 * (s.title.height // 86) + 10, t, 1.3 if not s.lit else 0.6, 0.9)
        if s.lit: rise(img, LOGO_BIG, (W - LOGO_BIG.width) / 2, 990, t, s.d - 2.2, 0.9, 12)
        return img
class Close(Open): lit = True
BRIDGE_HCP = sysl("hcp_wordmark_white.png", 50)

# ---------------------------------------------------------------- chapter card
SYS_OF = {"tracker": "sheets", "hcp": "hcp", "split": "both", "calendar": "both"}
def where_row(ch):
    seen = []
    for sc in ch["scenes"]:
        if sc.get("kind") != "screen": continue
        for k in {"both": ["hcp", "shvr"]}.get(SYS_OF.get(sc.get("mock"), "shvr"), [SYS_OF.get(sc.get("mock"), "shvr")]):
            if k not in seen: seen.append(k)
    if not seen: return None
    f = font("label", 20); parts = []
    for k in seen:
        if k == "sheets":
            ic = sysl("gsheets_icon.png", 36); lay = Image.new("RGBA", (ic.width + 14 + int(tlen("Migration Tracker", font("heading", 26))) + 4, 40), (0, 0, 0, 0))
            lay.alpha_composite(ic, (0, 2)); ImageDraw.Draw(lay).text((ic.width + 14, 4), "Migration Tracker", font=font("heading", 26), fill=INK); parts.append(lay)
        elif k == "hcp": parts.append(sysl("hcp_wordmark_white.png", 30))
        else: parts.append(logo_img(os.path.join(KDIR, TH["logo"]), 32))
    lab = "WORK IN"; lw = int(tlen(lab, f)) + 22; wtot = lw + sum(p.width for p in parts) + 44 * (len(parts) - 1) + 10
    im = Image.new("RGBA", (wtot, 44), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((0, 11), lab, font=f, fill=MUTED); x = lw
    for i, p_ in enumerate(parts):
        im.alpha_composite(p_, (x, (44 - p_.height) // 2)); x += p_.width
        if i < len(parts) - 1: d.ellipse([x + 18, 18, x + 26, 26], fill=LINE); x += 44
    return im
class Chapter(Scene):
    def __init__(s, sc):
        ch = sc["ch"]; super().__init__(dict(sc, head=None, sub=None)); s.base = BG.copy(); k = NUMBERED.index(ch["id"]); n = len(NUMBERED)
        s.num = text_layer([f"{k + 1:02d}"], font("hero", 230), ACCENT, 240); s.lab = text_layer([f"Chapter {k + 1} of {n}  ·  {PART_OF[ch['id']]['title']}"], font("label", 28), MUTED, 36)
        s.tit = text_layer(wrap(heading(ch["title"]), font("hero", 76), 1080), font("hero", 76), INK, 88)
        s.cue(-0.1, "step_whoosh"); s.cue(0.08, "badge_pop"); s.cue(0.3, "text_in"); s.where = where_row(ch)
        if k == 0 or PART_OF[ch["id"]]["chapters"][0] == ch["id"] or (PART_OF[ch["id"]]["chapters"][0] in CHAPTERS and not CHAPTERS[PART_OF[ch["id"]]["chapters"][0]].get("card", True) and PART_OF[ch["id"]]["chapters"][1] == ch["id"]): s.cue(0.0, "logo_hit", -3)
    settle = 1.3
    def frame(s, t):
        img = s.base.copy(); x0 = 200; ytop = (H - 240) / 2 - 20
        rise(img, s.num, x0, ytop, t, 0.05, 0.8, 30); p = expo((t - 0.2) / 0.8)
        ImageDraw.Draw(img).rectangle([x0 + 560, ytop + 30, x0 + 560 + 6, ytop + 30 + 180 * p], fill=ACCENT)
        rise(img, s.lab, x0 + 610, ytop + 34, t, 0.25); rise(img, s.tit, x0 + 610, ytop + 84, t, 0.35, 0.8)
        if s.where: rise(img, s.where, x0 + 612, ytop + 84 + s.tit.height + 26, t, 0.55, 0.45, 10)
        return img

# ---------------------------------------------------------------- screen scenes: a recording, or a labelled mock until it arrives
CARD = (80, 236, 1424, 992); CW, CH = CARD[2] - CARD[0], CARD[3] - CARD[1]; RAIL = (1468, 236, 1840, 992)
CMASK = Image.new("L", (CW, CH), 0); ImageDraw.Draw(CMASK).rounded_rectangle([0, 0, CW - 1, CH - 1], TH.get("radius", 14), fill=255)
def card_deco():
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(deco)
    d.rounded_rectangle([CARD[0] - 10, CARD[1] - 10, CARD[2] + 10, CARD[3] + 10], 24, fill=ACCENT + (55,)); deco = deco.filter(ImageFilter.GaussianBlur(44))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([CARD[0], CARD[1] + 18, CARD[2], CARD[3] + 18], 14, fill=(0, 0, 0, 130))
    return Image.alpha_composite(deco, sh.filter(ImageFilter.GaussianBlur(28)))
DECO = card_deco()

def bar(d, x, y, w, h=12, col=DIM): d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=col)
def chip(d, x, y, text, f=None, fg=INK, bg=DIM, pad=12, h=30):
    f = f or font("label", 17); w = tlen(text, f) + 2 * pad; d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=bg); d.text((x + pad, y + (h - 20) / 2 - 1), text, font=f, fill=fg); return w
def browser(title):
    im = Image.new("RGBA", (CW, CH), PANEL + (255,)); d = ImageDraw.Draw(im); d.rectangle([0, 0, CW, 40], fill=(10, 18, 22))
    for i, c in enumerate(((236, 110, 100), (230, 190, 90), (100, 190, 120))): d.ellipse([18 + i * 22, 14, 30 + i * 22, 26], fill=c + (160,))
    d.rounded_rectangle([110, 9, 760, 31], 11, fill=(22, 34, 40)); x = 126
    k = "sheets" if title.startswith("Resi Master") else "shvr" if (title.startswith("SHVR") or title.startswith("HouseCall Pro Migration")) else "hcp" if title.startswith("HouseCall Pro") else None
    if k: im.alpha_composite(TAB_ICON[k], (x, 10)); x += TAB_ICON[k].width + 10
    d.text((x, 11), title, font=font("label", 15), fill=MUTED); return im, d
TRACK_COLS = [("Wave", 70), ("Brand", 120), ("Loc #", 70), ("Location Name", 170), ("Account Name", 150), ("HCP API KEY (OPS)", 190),
              ("Initial Migration Status", 175), ("Go Live Migration", 150), ("Port Switchover Date (DEV)", 150), ("Notes / Blockers", 99)]
def col_x(name):
    x = 12
    for n, w in TRACK_COLS:
        if n == name: return x, w
        x += w
    return None
def mock_tracker(sc, rng):
    im, d = browser("Resi Master_SHVR_Migration_Tracker  ·  Location Tracker"); y0 = 60; rh = 46; f = font("label", 14)
    d.rectangle([0, y0, CW, y0 + 56], fill=(20, 32, 38)); x = 12
    for n, w in TRACK_COLS:
        for i, ln in enumerate(wrap(n, f, w - 12)[:2]): d.text((x + 6, y0 + 8 + i * 19), ln, font=f, fill=INK)
        d.line([(x, y0), (x, CH)], fill=LINE); x += w
    status = ["Complete", "Complete", "In Progress", "Not Started", "Not Started", "Complete", "Not Started", "Not Started", "Not Started", "Not Started", "Not Started", "Not Started", "Not Started"]
    for r in range(13):
        y = y0 + 56 + r * rh; d.line([(0, y), (CW, y)], fill=LINE); x = 12
        for n, w in TRACK_COLS:
            if n == "HCP API KEY (OPS)": im.alpha_composite(pixel_noise(w - 14, 22, r * 7 + 3), (x + 7, y + 12))
            elif n in ("Initial Migration Status", "Go Live Migration"):
                st = status[r] if n.startswith("Initial") else ("Not Started" if status[r] != "Complete" or r > 1 else "Complete")
                chip(d, x + 6, y + 9, st, font("label", 14), INK if st != "Not Started" else MUTED, (24, 70, 66) if st == "Complete" else DIM, 9, 26)
            elif n == "Port Switchover Date (DEV)": bar(d, x + 8, y + 17, 70, 11)
            else: bar(d, x + 8, y + 17, int(rng.uniform(0.35, 0.85) * (w - 16)), 11)
            x += w
    return im
def mock_wizard(sc, rng, step):
    im, d = browser("SHVR  ·  Settings  ·  Integrations  ·  HouseCall Pro Migration"); d.rounded_rectangle([60, 64, CW - 60, CH - 24], 14, fill=(18, 30, 36), outline=LINE)
    im.alpha_composite(HCP_ICON30, (92, 82)); d.text((92 + HCP_ICON30.width + 14, 84), "HouseCall Pro Migration", font=font("heading", 26), fill=INK); names = ["Select CRM", "Options", "Lead Sources", "Statuses", "Price book", "Compare", "Preview", "Import"]
    sx = 92; sw = (CW - 184) / 8
    for i, n in enumerate(names):
        x = sx + i * sw; on = i + 1 == step; done = i + 1 < step; c = ACCENT if on else ((60, 110, 108) if done else DIM)
        d.ellipse([x, 136, x + 30, 166], fill=c); d.text((x + 15 - tlen(str(i + 1), font("label", 16)) / 2, 140), str(i + 1), font=font("label", 16), fill=AINK if (on or done) else MUTED)
        fs = font("label", 14); d.text((x + 38, 143), n, font=fs, fill=INK if on else MUTED); ex = x + 38 + tlen(n, fs) + 8
        if i < 7 and ex < x + sw - 14: d.line([(ex, 151), (x + sw - 8, 151)], fill=LINE, width=2)
    y = 200
    if step in (3, 4, 5, 6):
        for r in range(9):
            d.line([(92, y), (CW - 92, y)], fill=LINE); bar(d, 104, y + 20, int(rng.uniform(120, 300))); bar(d, 470, y + 20, 40)
            if step != 6: d.rounded_rectangle([CW - 420, y + 10, CW - 104, y + 42], 8, outline=LINE, fill=(24, 38, 44)); bar(d, CW - 404, y + 21, int(rng.uniform(80, 200)), 11, (60, 78, 86)); d.text((CW - 130, y + 12), "⌄", font=font("label", 20), fill=MUTED)
            else: bar(d, CW - 560, y + 20, 60); bar(d, CW - 420, y + 20, 60); chip(d, CW - 260, y + 12, ["Match", "Mapping", "Importer", "Definition", "Real data"][r % 5], font("label", 14), INK, DIM, 10, 26)
            y += 54
        if sc.get("assigned") and step == 3: chip(d, 92, CH - 80, "All values assigned  ·  0 left", font("label", 18), AINK, ACCENT, 16, 34)
    elif step in (1, 2):
        d.rounded_rectangle([92, 210, CW - 92, 330], 12, outline=ACCENT if step == 1 else LINE, width=2); d.text((116, 230), "HouseCall Pro", font=font("heading", 22), fill=INK)
        d.text((116, 270), "Pull through the HouseCall Pro API:  Connected as", font=font("label", 17), fill=MUTED); im.alpha_composite(pixel_noise(170, 22, 11), (560, 270))
        d.rounded_rectangle([92, 360, CW - 92, 560], 12, outline=ACCENT if step == 2 else LINE, width=2); d.text((116, 380), "Options", font=font("heading", 22), fill=INK)
        d.rounded_rectangle([116, 430, 520, 470], 8, outline=LINE, fill=(24, 38, 44)); d.text((132, 440), "Estimates from (leave blank)", font=font("label", 16), fill=MUTED)
        d.rounded_rectangle([116, 495, 170, 523], 14, fill=ACCENT); d.ellipse([144, 498, 166, 520], fill=INK); d.text((186, 497), "Bring over the price book", font=font("label", 18), fill=INK)
    else:
        for r in range(6): d.line([(92, y), (CW - 92, y)], fill=LINE); bar(d, 104, y + 22, int(rng.uniform(140, 260))); bar(d, CW - 300, y + 22, 90); y += 60
    return im
HCP_ICON30 = sysl("hcp_icon.png", 32); HCPW = {h: sysl("hcp_wordmark_white.png", h) for h in (24, 28, 30)}
JOBW = sysl("jobber_white.png", 26, 0.45); SHVRW = {h: logo_img(os.path.join(KDIR, TH["logo"]), h) for h in (24, 26)}
def mock_apps(sc, rng):
    im, d = browser("SHVR  ·  Settings  ·  Integrations  ·  Apps and other software"); d.text((60, 66), "Apps and other software", font=font("heading", 28), fill=INK)
    d.rounded_rectangle([60, 130, 660, 470], 14, fill=(18, 30, 36), outline=ACCENT if sc.get("connected") else LINE, width=2); im.alpha_composite(HCPW[28], (90, 154))
    if sc.get("connected"):
        chip(d, 90, 200, "Connected", font("label", 16), AINK, ACCENT); d.text((90, 250), "Connected as", font=font("label", 17), fill=MUTED); im.alpha_composite(pixel_noise(220, 24, 5), (220, 248))
        d.rounded_rectangle([90, 400, 290, 446], 10, fill=ACCENT); d.text((112, 410), "Start migration", font=font("label", 18), fill=AINK)
    else:
        d.text((90, 205), "Connect HouseCall Pro", font=font("label", 17), fill=MUTED); d.rounded_rectangle([90, 236, 630, 280], 8, fill=(24, 38, 44), outline=LINE)
        d.text((106, 244), "•" * 32, font=font("label", 20), fill=MUTED); d.rounded_rectangle([90, 300, 230, 344], 10, fill=ACCENT); d.text((118, 310), "Validate", font=font("label", 18), fill=AINK)
    d.rounded_rectangle([700, 130, CW - 60, 470], 14, fill=(18, 30, 36), outline=LINE); im.alpha_composite(JOBW, (730, 156)); bar(d, 730, 210, 260)
    d.rounded_rectangle([60, 510, CW - 60, CH - 30], 14, fill=(18, 30, 36), outline=LINE); d.text((90, 530), "Import runs", font=font("heading", 22), fill=INK)
    d.text((90, 590), "No import runs yet", font=font("label", 18), fill=MUTED); return im
def mock_switcher(sc, rng):
    im, d = browser("SHVR"); d.rectangle([0, 40, 330, CH], fill=(12, 20, 24)); d.rounded_rectangle([20, 60, 310, 130], 12, fill=(22, 34, 40), outline=ACCENT, width=3)
    d.rounded_rectangle([34, 72, 80, 118], 10, fill=(214, 90, 60)); bar(d, 96, 80, 160, 12, (120, 140, 148)); bar(d, 96, 104, 110, 10)
    for i in range(7): bar(d, 40, 170 + i * 46, int(rng.uniform(120, 220)))
    d.rounded_rectangle([340, 64, 900, 500], 12, fill=(20, 32, 38), outline=LINE); d.rounded_rectangle([360, 84, 880, 124], 8, fill=(26, 40, 46)); d.text((376, 92), "Search locations", font=font("label", 17), fill=MUTED)
    for i in range(6):
        y = 144 + i * 58; d.rounded_rectangle([372, y + 6, 408, y + 42], 8, fill=[(214, 90, 60), (226, 120, 160), (90, 140, 210)][i % 3]); bar(d, 424, y + 14, int(rng.uniform(180, 300))); bar(d, 424, y + 32, 90, 8)
    for i in range(6): bar(d, 960, 90 + i * 70, int(rng.uniform(200, 380)))
    return im
def mock_rows(title, rng, n=10, blur_first=True, nums=2):
    im, d = browser(title); y = 70
    for i, tab in enumerate(["Customers", "Jobs", "Estimates", "Invoices"]): chip(d, 60 + i * 150, y, tab, font("label", 16), INK if i == 0 else MUTED, (26, 44, 50) if i == 0 else PANEL)
    y = 130
    for r in range(n):
        d.line([(40, y), (CW - 40, y)], fill=LINE)
        if blur_first: im.alpha_composite(pixel_noise(220, 22, r + 40), (60, y + 14))
        else: bar(d, 60, y + 18, int(rng.uniform(140, 240)))
        for k in range(nums): bar(d, 520 + k * 240, y + 18, int(rng.uniform(60, 140)))
        y += 54
    return im
def mock_split(sc, rng):
    im, d = browser("HouseCall Pro  |  SHVR"); hw = (CW - 120) // 2
    for k, name in enumerate(["HouseCall Pro", "SHVR"]):
        x = 40 + k * (hw + 40); d.rounded_rectangle([x, 64, x + hw, CH - 24], 14, fill=(18, 30, 36), outline=LINE); lg = HCPW[30] if k == 0 else SHVRW[26]; im.alpha_composite(lg, (x + 24, 86))
        rr = np.random.default_rng(3)
        for r in range(8):
            y = 150 + r * 62; bar(d, x + 24, y + 12, int(rr.uniform(130, 230))); bar(d, x + hw - 150, y + 12, 90, 12, (70, 92, 100)); d.line([(x + 18, y + 46), (x + hw - 18, y + 46)], fill=LINE)
        if sc.get("tie"): d.text((x + 24, CH - 92), "Total", font=font("heading", 22), fill=INK); bar(d, x + hw - 170, CH - 84, 110, 14, ACCENT)
    return im
def mock_reason(sc, rng):
    im, d = browser("HouseCall Pro Migration  ·  Compare  ·  Override"); d.text((60, 70), "Why are these lines off?", font=font("heading", 24), fill=INK)
    d.rounded_rectangle([60, 120, CW - 60, CH - 140], 12, fill=(20, 32, 38), outline=LINE)
    d.rounded_rectangle([60, CH - 110, 330, CH - 60], 10, fill=ACCENT); d.text((84, CH - 98), "Override and review", font=font("label", 19), fill=AINK)
    d.text((370, CH - 98), "Reviewed by", font=font("label", 18), fill=MUTED); im.alpha_composite(pixel_noise(140, 22, 9), (490, CH - 98)); return im
def mock_pricebook(sc, rng):
    im, d = browser("SHVR  ·  Price book"); d.text((60, 70), "Price books", font=font("heading", 26), fill=INK)
    for r in range(6):
        y = 130 + r * 64; d.line([(60, y), (CW - 60, y)], fill=LINE); bar(d, 80, y + 24, int(rng.uniform(180, 320))); chip(d, CW - 300, y + 16, "New", font("label", 16), AINK, ACCENT)
    for i, b in enumerate(["Place the price book again", "Place the price book", "Copy"]):
        x = 60 + i * 330; d.rounded_rectangle([x, CH - 110, x + 300, CH - 60], 10, fill=ACCENT if i == 0 else (26, 44, 50), outline=LINE); d.text((x + 20, CH - 98), b, font=font("label", 18), fill=AINK if i == 0 else INK)
    return im
def mock_jobcosts(sc, rng):
    im, d = browser("SHVR  ·  Bring In Job Costs"); d.text((60, 70), "Bring In Job Costs", font=font("heading", 26), fill=INK)
    d.rounded_rectangle([60, 130, CW - 60, 420], 16, outline=ACCENT, width=2, fill=(18, 30, 36))
    for i, n in enumerate(["jobs.csv", "materials.csv", "miscellaneous_items.csv"]):
        x = 100 + i * 390; d.rounded_rectangle([x, 200, x + 350, 340], 14, fill=(26, 44, 50), outline=ACCENT); d.text((x + 24, 250), n, font=font("label", 22), fill=INK)
    d.rounded_rectangle([60, 470, 420, 570], 14, outline=WARN, width=2); d.text((90, 504), "export.zip", font=font("label", 22), fill=MUTED); d.line([(80, 560), (400, 480)], fill=WARN, width=4)
    for r in range(4): bar(d, 480, 480 + r * 30, int(rng.uniform(300, 600)))
    return im
def mock_calendar(sc, rng):
    im, d = browser("Tomorrow  ·  HouseCall Pro  |  SHVR"); hw = (CW - 120) // 2; ev = [(1, 2), (3, 1.5), (5, 2), (7.5, 1)]
    for k, name in enumerate(["HouseCall Pro  ·  tomorrow", "SHVR  ·  tomorrow"]):
        x = 40 + k * (hw + 40); d.rounded_rectangle([x, 64, x + hw, CH - 24], 14, fill=(18, 30, 36), outline=LINE); lg = HCPW[24] if k == 0 else SHVRW[24]
        im.alpha_composite(lg, (x + 24, 84)); d.text((x + 24 + lg.width + 12, 82), "·  tomorrow", font=font("heading", 22), fill=MUTED)
        for h_ in range(10): y = 130 + h_ * 58; d.line([(x + 80, y), (x + hw - 20, y)], fill=LINE); d.text((x + 20, y - 10), f"{(h_ + 7 - 1) % 12 + 1}", font=font("label", 15), fill=MUTED)
        for st, ln in ev:
            y = 130 + st * 58; d.rounded_rectangle([x + 90, y + 4, x + hw - 30, y + ln * 58 - 4], 8, fill=(30, 80, 78)); im.alpha_composite(pixel_noise(180, 18, int(st * 10)), (x + 104, int(y + 14)))
    return im
def mock_runs(sc, rng):
    im, d = browser("SHVR  ·  Import runs"); d.text((60, 70), "Import runs", font=font("heading", 26), fill=INK)
    for i, h_ in enumerate(["Run", "Status", "Started", "Finished", "Totals"]): d.text((80 + i * 250, 140), h_, font=font("label", 17), fill=MUTED)
    for r in range(3):
        y = 180 + r * 70; d.line([(60, y), (CW - 60, y)], fill=LINE); bar(d, 80, y + 28, 120); chip(d, 330, y + 18, "Complete", font("label", 15), AINK, ACCENT)
        bar(d, 580, y + 28, 150, 12, (70, 92, 100)); bar(d, 830, y + 28, 150, 12, ACCENT if r == 0 else (70, 92, 100)); bar(d, 1080, y + 28, 140)
    return im
def mock_sentlog(sc, rng):
    im, d = browser("SHVR  ·  Messages sent"); d.text((60, 70), "Sent to customers", font=font("heading", 26), fill=INK)
    for r in range(9):
        y = 130 + r * 62; d.line([(60, y), (CW - 60, y)], fill=LINE); chip(d, 80, y + 16, ["Text", "Email", "Reminder"][r % 3], font("label", 14), INK, DIM, 10, 26)
        im.alpha_composite(pixel_noise(200, 20, r + 70), (220, y + 20)); bar(d, 520, y + 24, int(rng.uniform(200, 420)))
    return im
def mock_result(sc, rng):
    im, d = browser("HouseCall Pro Migration  ·  Import  ·  Result"); d.text((60, 70), "Import finished", font=font("heading", 26), fill=INK)
    for r, n in enumerate(["Customers", "Estimates", "Jobs", "Visits", "Invoices", "Payments", "Photos"]):
        y = 140 + r * 70; d.line([(60, y), (CW - 60, y)], fill=LINE); d.text((80, y + 20), n, font=font("label", 20), fill=INK)
        chip(d, 400, y + 16, "new", font("label", 15), AINK, ACCENT); bar(d, 470, y + 26, 60, 12, ACCENT); chip(d, 620, y + 16, "skipped", font("label", 15), INK, DIM); bar(d, 720, y + 26, 120, 12, (70, 92, 100))
    return im
def mock_static(sc, step=None):
    rng = np.random.default_rng(abs(hash(sc["id"])) % 2 ** 32); m = sc.get("mock", "generic")
    if m == "tracker": im = mock_tracker(sc, rng)
    elif m == "wizard": im = mock_wizard(sc, rng, step or sc["wizard"][0])
    elif m == "hcp": im = mock_rows("HouseCall Pro  ·  housecallpro.com", rng)
    else: im = {"apps": mock_apps, "switcher": mock_switcher, "split": mock_split, "reason": mock_reason, "pricebook": mock_pricebook, "jobcosts": mock_jobcosts,
                "calendar": mock_calendar, "runs": mock_runs, "sentlog": mock_sentlog, "result": mock_result}.get(m, lambda s, r: browser("")[0])(sc, rng)
    d = ImageDraw.Draw(im); lab = f"MOCK  ·  recording {sc['shot']} goes here"; f = font("label", 16); w = tlen(lab, f) + 30
    d.rounded_rectangle([CW - w - 18, CH - 46, CW - 18, CH - 14], 16, fill=(10, 16, 20, 230), outline=(222, 170, 90)); d.text((CW - w - 3, CH - 41), lab, font=f, fill=(230, 205, 160))
    return im

class Clip:                                                   # streams a recording at card size, 60 fps, with privacy blur per frame
    def __init__(s, sc, path):
        c = sc.get("clip", {}); s.path, s.t0, s.speed, s.priv = path, c.get("in", 0.0), c.get("speed", 1.0), sc.get("privacy", [])
        w, h = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", path]).decode().split(","))
        s.sx, s.sy = CW / w, CH / h; s.proc = None; s.i = -1; s.last = None
    def get(s, t):                                            # t: scene time; frames are read in order while rendering
        src = s.t0 + max(0.0, t - LEAD * 0) * s.speed; i = int(round(t * FPS))
        if s.proc is None:
            s.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s.t0 + t * s.speed:.3f}", "-i", s.path, "-vf", f"setpts=PTS/{s.speed},fps={FPS},scale={CW}:{CH}",
                                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); s.i = i - 1
        while s.i < i:
            b = s.proc.stdout.read(CW * CH * 3)
            if len(b) < CW * CH * 3: break
            s.last = Image.frombytes("RGB", (CW, CH), b); s.i += 1
        im = (s.last or Image.new("RGB", (CW, CH), PANEL)).copy(); boxes = []
        for p in s.priv:
            if p.get("from", 0) <= src <= p.get("to", 1e9): x, y, w_, h_ = p["box"]; boxes.append((int(x * s.sx), int(y * s.sy), int((x + w_) * s.sx), int((y + h_) * s.sy)))
        for x0, y0, x1, y1 in boxes:
            reg = im.crop((x0, y0, x1, y1)); reg = reg.resize((max(1, (x1 - x0) // 12), max(1, (y1 - y0) // 12)), Image.BILINEAR).resize((x1 - x0, y1 - y0), Image.BILINEAR).filter(ImageFilter.GaussianBlur(8)); im.paste(reg, (x0, y0))
        return im.convert("RGBA")

PILL_W = RAIL[2] - RAIL[0]
def pill(text, style):
    f = font("label", 24); lines = wrap(text, f, PILL_W - 58); hh = 30 * len(lines) + 30
    tag = {"warn": "CAREFUL", "blur": "BLUR THIS", "key": "KEY STEP"}.get(style)
    if tag and tag.lower() == text.lower(): tag = None
    hh += 26 if tag else 0
    bc = {"warn": WARN, "key": ACCENT, "blur": ACCENT}.get(style, (90, 110, 118))
    im = rrect((PILL_W, hh), 12, PANEL + (245,), LINE, 1); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 6, hh - 1], 3, fill=bc); y = 14
    if tag: d.text((26, y), tag, font=font("label", 16), fill=bc); y += 26
    for l in lines: d.text((26, y), l, font=f, fill=INK); y += 30
    return im
class Screen(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.base = Image.alpha_composite(s.base, DECO); s.clip = Clip(sc, clip_path(sc)) if clip_path(sc) else None
        wz = sc.get("wizard"); wat = sc.get("wizard_at", [0] * len(wz or [])); s.wiz = [(s.at(a, 0.0) if isinstance(a, str) else a, n) for a, n in zip(wat, wz)] if wz else []
        s.mocks = {n: mock_static(sc, n) for _, n in s.wiz} if (wz and not s.clip) else ({None: mock_static(sc)} if not s.clip else {})
        y = RAIL[1]
        if s.wiz:                                              # where you are in the 8-step wizard
            s.wpan = {n: s.wizpanel(n) for _, n in s.wiz}; y += 150
            for t_, n in s.wiz[1:]: s.cue(t_, "step_whoosh", -4)
        s.pills = []; n = len(sc.get("callouts", []))
        for k, c in enumerate(sc.get("callouts", [])):
            t0 = s.at(c.get("at"), LEAD + (k + 1) * (s.d - LEAD - 1) / (n + 1)); im = pill(c["text"], c.get("style", "note"))
            if y + im.height > RAIL[3]: y = RAIL[1] + (150 if s.wiz else 0)                                     # rail full: start over at the top
            s.pills.append((t0, im, y, c)); y += im.height + 14
            s.cue(t0, {"warn": "warn_tone", "key": "badge_pop", "blur": "badge_pop"}.get(c.get("style"), "text_in"), -2 if c.get("style") == "warn" else 0)
        s.focus = sc.get("focus_col"); s.blur_at = next((p[0] for p in s.pills if p[3].get("style") == "blur"), None)
        s.rows = sc.get("focus_rows", [sc["focus_row"]] if sc.get("focus_row") else [])
        s.settle = None                                        # the card keeps a slow push-in, so no frame is ever still
        s.zc = (col_x(s.focus)[0] + col_x(s.focus)[1] / 2) / CW if (s.focus and col_x(s.focus)) else 0.5
    def wizpanel(s, n):
        names = ["Select CRM", "Options", "Lead Sources", "Statuses", "Price book", "Compare", "Preview", "Import"]
        im = rrect((PILL_W, 134), 12, (16, 30, 34, 245), ACCENT, 1); d = ImageDraw.Draw(im); d.text((22, 14), "THE WIZARD", font=font("label", 16), fill=ACCENT)
        d.text((22, 40), f"Step {n} of 8", font=font("heading", 30), fill=INK); d.text((22, 80), names[n - 1], font=font("label", 22), fill=MUTED)
        for i in range(8): x = 22 + i * 40; d.rounded_rectangle([x, 116, x + 32, 122], 3, fill=ACCENT if i + 1 == n else ((60, 110, 108) if i + 1 < n else DIM))
        return im
    def frame(s, t):
        img = s.chrome(t); step = None
        for t_, n in s.wiz:
            if t >= t_: step = n
        body = s.clip.get(t) if s.clip else s.mocks[step if s.wiz else None].copy()
        if not s.clip and s.sc.get("mock") == "tracker": s.tracker_marks(body, t)
        if not s.clip and s.sc.get("progress"):
            d = ImageDraw.Draw(body); p = 0.08 + 0.55 * inout(t / s.d); d.rounded_rectangle([92, CH - 130, CW - 92, CH - 110], 10, fill=DIM)
            d.rounded_rectangle([92, CH - 130, 92 + (CW - 184) * p, CH - 110], 10, fill=ACCENT); d.text((92, CH - 100), "Copying photos and attachments", font=font("label", 18), fill=MUTED)
        if not s.clip and s.sc.get("mock") == "reason": s.typing(body, t)
        if not s.clip and s.sc.get("mock") == "split": s.ticks(body, t)
        z = 1.0 + 0.045 * inout(t / s.d); cw_, ch_ = CW / z, CH / z; cx = min(max(s.zc * CW, cw_ / 2), CW - cw_ / 2); cy = CH / 2
        body = body.crop((int(cx - cw_ / 2), int(cy - ch_ / 2), int(cx + cw_ / 2), int(cy + ch_ / 2))).resize((CW, CH), Image.BILINEAR)
        p = expo((t - 0.05) / 0.5); bl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); bl.paste(body, (0, 0), CMASK)
        img.alpha_composite(fade(bl, p), (CARD[0], int(CARD[1] + (1 - p) * 30)))
        ImageDraw.Draw(img).rounded_rectangle(CARD, 14, outline=LINE, width=2)
        if s.wiz and step: rise(img, s.wpan[step], RAIL[0], RAIL[1], t, s.wiz[0][0] + 0.3 if step == s.wiz[0][1] else [t_ for t_, n in s.wiz if n == step][0], 0.5, 12)
        shown = [p_ for p_ in s.pills if t >= p_[0]]; ys = {}
        for t0, im, y, c in shown:
            if any(o[2] == y and o[0] > t0 for o in shown): continue                                                  # replaced after the rail filled up
            rise(img, im, RAIL[0], y, t, t0, 0.55, 0); q = expo((t - t0) / 0.55)
            if q < 1: img.alpha_composite(fade(im, 0), (RAIL[0] + int((1 - q) * 40), y))
        return img
    def tracker_marks(s, body, t):
        d = ImageDraw.Draw(body); y0 = 60
        for r in s.rows:
            ov = Image.new("RGBA", body.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rectangle([0, y0 + 56 + r * 46, CW, y0 + 56 + (r + 1) * 46], fill=ACCENT + (34,)); body.alpha_composite(ov)
        if s.focus and col_x(s.focus):
            x, w = col_x(s.focus); t0 = s.blur_at if s.blur_at is not None else (s.pills[0][0] if s.pills else 0.8); a = t - t0
            if a >= 0:
                pulse = 0.5 + 0.5 * math.cos(min(a, 3.0) / 0.5 * math.pi) if a < 3.0 else 1.0; wd = 3 + int(3 * (1 - pulse))
                col = ACCENT if s.blur_at is None or "KEY" not in s.focus else ACCENT
                d.rounded_rectangle([x - 2, y0 - 2, x + w + 2, CH - 6], 8, outline=col, width=wd)
                if s.blur_at is not None:
                    lab = "BLUR THIS"; f = font("hero", 20); lw = tlen(lab, f) + 24; d.rounded_rectangle([x + w / 2 - lw / 2, CH - 52, x + w / 2 + lw / 2, CH - 20], 14, fill=ACCENT)
                    d.text((x + w / 2 - lw / 2 + 12, CH - 50), lab, font=f, fill=AINK)
    def typing(s, body, t):
        d = ImageDraw.Draw(body); rng = np.random.default_rng(4); n = int(max(0, (t - 1.0)) * 7); k = 0
        for para in range(4):
            y = 150 + para * 120
            for ln in range(3):
                w = int(rng.uniform(0.6, 1.0) * (CW - 200)) if ln < 2 else int(rng.uniform(0.3, 0.6) * (CW - 200)); show = min(w, max(0, n - k) * 60); k += w // 60 + 1
                if show > 0: bar(d, 90, y + ln * 32, show, 12, (90, 110, 118))
            if show > 0: bar(d, 90, y - 26, 160, 13, ACCENT)
    def ticks(s, body, t):
        d = ImageDraw.Draw(body); hw = (CW - 120) // 2; x = 40 + hw + 40
        for r in range(8):
            a = t - (1.2 + r * 0.35)
            if a > 0: d.ellipse([x + hw - 48, 150 + r * 62 + 4, x + hw - 22, 150 + r * 62 + 30], fill=ACCENT); check_mark(d, x + hw - 35, 150 + r * 62 + 17, 18, AINK, min(1, a / 0.3), 3)

# ---------------------------------------------------------------- cards, checklist, recap, rule, flow, split, calendar, dial, message, phases
def card_im(w, h, num, title, desc, hl=False):
    im = rrect((w, h), 16, PANEL + (250,), ACCENT if hl else LINE, 2); d = ImageDraw.Draw(im)
    if num is not None: d.ellipse([26, 26, 68, 68], fill=ACCENT); f = font("hero", 22); d.text((47 - tlen(str(num), f) / 2, 32), str(num), font=f, fill=AINK)
    ft = font("heading", 34); fd = font("body", 25); x = 90 if num is not None else 28; y = 26
    for l in wrap(title, ft, w - x - 26): d.text((x, y), l, font=ft, fill=INK); y += 42
    y += 6
    for l in wrap(desc or "", fd, w - x - 26): d.text((x, y), l, font=fd, fill=MUTED); y += 34
    return im
class Cards(Scene):
    def __init__(s, sc):
        super().__init__(sc); items = sc["items"]; n = len(items); cols = sc.get("cols", 2 if n <= 4 else 3); rows = math.ceil(n / cols)
        gap = 28; cw = (1760 - gap * (cols - 1)) // cols; ch = min(230, (800 - 60 - gap * (rows - 1)) // rows); top = 250
        s.items = []
        for k, it in enumerate(items):
            r, c = divmod(k, cols); x = 80 + c * (cw + gap); y = top + r * (ch + gap)
            t0 = s.at(it.get("at"), LEAD + (k + 0.5) * (s.d - LEAD - 1) / n); s.items.append((t0, card_im(cw, ch, k + 1, it["t"], it.get("d")), card_im(cw, ch, k + 1, it["t"], it.get("d"), True), x, y))
            s.cue(t0, "text_in", 1)
        s.foot = None
        if sc.get("foot"):
            s.foot = (s.at(sc.get("foot_at"), s.d - 2), text_layer([sc["foot"]], font("heading", 40), ACCENT, 50, W, "center")); s.cue(s.foot[0], "badge_pop")
        s.settle = max([i[0] for i in s.items] + [s.foot[0] if s.foot else 0]) + 1.6
    def frame(s, t):
        img = s.chrome(t); shown = [i for i in s.items if t >= i[0]]; latest = shown[-1][0] if shown else None
        for t0, im, hi, x, y in s.items: rise(img, hi if (t0 == latest and t - t0 < 1.4) else im, x, y, t, t0, 0.6, 22)
        if s.foot: rise(img, s.foot[1], 0, 960, t, s.foot[0], 0.7, 14)
        return img
class Checklist(Scene):
    def __init__(s, sc):
        super().__init__(sc); items = sc["items"]; n = len(items); s.two = n > 5; per = math.ceil(n / 2) if s.two else n
        s.rows = []; f = font("heading", 36)
        for k, it in enumerate(items):
            col, r = divmod(k, per) if s.two else (0, k); x = 120 + col * 880; y = 270 + r * 104
            t0 = s.at(it.get("at"), LEAD + (k + 0.5) * (s.d - LEAD - 1.3) / n); s.rows.append((t0, x, y, it["t"])); s.cue(t0, "badge_pop", -3)
        s.layers = {k: (text_layer([r[3]], f, MUTED, 44), text_layer([r[3]], f, INK, 44)) for k, r in enumerate(s.rows)}
        s.done = max(r[0] for r in s.rows) + 0.5
        if sc.get("final") or sc.get("chime", True): s.cue(s.done, "done_chime", -2 if not sc.get("final") else 0)
        s.settle = s.done + 1.0
    def frame(s, t):
        img = s.chrome(t); d = ImageDraw.Draw(img)
        for k, (t0, x, y, txt) in enumerate(s.rows):
            appear = expo((t - 0.3 - k * 0.06) / 0.6)
            if appear <= 0: continue
            box = rrect((58, 58), 14, PANEL + (255,), (90, 110, 118), 3); p = expo((t - t0) / 0.45)
            if p > 0: box = rrect((58, 58), 14, ACCENT + (int(255 * p),), ACCENT, 3); check_mark(ImageDraw.Draw(box), 29, 29, 34, AINK, min(1, (t - t0) / 0.35), 6)
            img.alpha_composite(fade(box, appear), (x, int(y + (1 - appear) * 16))); lay = s.layers[k][1] if t >= t0 else s.layers[k][0]
            img.alpha_composite(fade(lay, appear), (x + 84, int(y + 6 + (1 - appear) * 16)))
        return img
class Recap(Scene):
    def __init__(s, sc):
        super().__init__(sc); f = font("heading", 38); s.chips = []; x, y = 0, 0; rows = [[]]
        for k, it in enumerate(sc["items"]):
            w = int(tlen(it["t"], f)) + 60
            if x + w > 1700: rows.append([]); x = 0
            rows[-1].append((k, it, w)); x += w + 70
        for r, row in enumerate(rows):
            tw = sum(w for _, _, w in row) + 70 * (len(row) - 1); x = (W - tw) / 2
            for k, it, w in row:
                t0 = s.at(it.get("at"), LEAD + k * 0.8); off = rrect((w, 78), 39, PANEL + (255,), LINE, 2); on = rrect((w, 78), 39, ACCENT + (255,))
                ImageDraw.Draw(off).text((30, 16), it["t"], font=f, fill=MUTED); ImageDraw.Draw(on).text((30, 16), it["t"], font=f, fill=AINK)
                s.chips.append((t0, x, 380 + r * 130, off, on, k)); s.cue(t0, "badge_pop", -3); x += w + 70
        s.done = max(c[0] for c in s.chips) + 0.4; s.cue(s.done, "done_chime"); s.settle = s.done + 1.0
    def frame(s, t):
        img = s.chrome(t); d = ImageDraw.Draw(img)
        for i, (t0, x, y, off, on, k) in enumerate(s.chips):
            a = expo((t - 0.3 - k * 0.07) / 0.6)
            if a <= 0: continue
            img.alpha_composite(fade(off, a), (int(x), int(y))); q = expo((t - t0) / 0.4)
            if q > 0: img.alpha_composite(fade(on, q), (int(x), int(y)))
            if i + 1 < len(s.chips) and s.chips[i + 1][2] == y: d.text((x + off.width + 22, y + 12), "›", font=font("heading", 44), fill=ACCENT if t >= s.chips[i + 1][0] else DIM)
        return img
def icon(kind, style, size=170):
    S = 2; im = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = WARN if style == "warn" else ACCENT; r = size * S
    d.ellipse([6 * S, 6 * S, r - 6 * S, r - 6 * S], outline=c, width=7 * S, fill=c + (28,)); m = r / 2
    if kind == "esc":
        d.rounded_rectangle([m - 46 * S, m - 34 * S, m + 46 * S, m + 34 * S], 12 * S, outline=INK, width=5 * S); f = font("hero", 28 * S); d.text((m - tlen("esc", f) / 2, m - 22 * S), "esc", font=f, fill=INK)
        d.line([(m - 62 * S, m + 52 * S), (m + 62 * S, m - 52 * S)], fill=c, width=8 * S)
    elif kind == "stop": d.rounded_rectangle([m - 40 * S, m - 10 * S, m + 40 * S, m + 10 * S], 6 * S, fill=c)
    elif kind == "flag": d.line([(m - 30 * S, m + 50 * S), (m - 30 * S, m - 50 * S)], fill=INK, width=6 * S); d.polygon([(m - 30 * S, m - 50 * S), (m + 44 * S, m - 32 * S), (m - 30 * S, m - 10 * S)], fill=c)
    elif kind == "hand": d.rounded_rectangle([m - 48 * S, m - 28 * S, m + 48 * S, m + 28 * S], 14 * S, outline=INK, width=5 * S); f = font("label", 22 * S); d.text((m - tlen("Go live", f) / 2, m - 16 * S), "Go live", font=f, fill=INK); d.line([(m - 62 * S, m + 50 * S), (m + 62 * S, m - 50 * S)], fill=c, width=8 * S)
    else: f = font("hero", 80 * S); g = "i" if kind == "info" else "!"; d.text((m - tlen(g, f) / 2, m - 52 * S), g, font=f, fill=c)
    return im.resize((size, size), Image.LANCZOS)
class Rule(Scene):
    def __init__(s, sc):
        super().__init__(dict(sc, head=None, sub=None)); s.ic = icon(sc.get("icon", "warn"), sc.get("style", "warn"))
        fT = font("hero", 66); s.tt = text_layer(wrap(heading(sc["head"]), fT, 1500), fT, INK, 80, W, "center"); s.st = text_layer(wrap(sc.get("sub", ""), font("body", 34), 1300), font("body", 34), MUTED, 46, W, "center")
        s.cue(0.12, "warn_tone" if sc.get("style") == "warn" else "badge_pop"); s.cue(0.35, "text_in")
        s.steps = []
        if sc.get("steps"):
            t0 = s.at(sc.get("steps_at"), 2.0); f = font("heading", 36)
            for k, n in enumerate(sc["steps"]): s.steps.append((t0 + k * 0.6, n)); s.cue(t0 + k * 0.6, "click", -6)
        s.settle = max([1.5] + [t_ + 0.8 for t_, _ in s.steps])
    def frame(s, t):
        img = s.base.copy(); y = 250 if not s.steps else 200; p = expo((t - 0.05) / 0.6); sz = max(2, int(170 * (0.7 + 0.3 * p)))
        img.alpha_composite(fade(s.ic.resize((sz, sz), Image.LANCZOS), p), (int((W - sz) / 2), int(y + (170 - sz) / 2)))
        rise(img, s.tt, 0, y + 220, t, 0.25, 0.8); rise(img, s.st, 0, y + 220 + s.tt.height + 10, t, 0.4, 0.8)
        if s.steps:
            f = font("heading", 36); ws = [tlen(n, f) + 70 for _, n in s.steps]; x = (W - sum(ws) - 60 * (len(ws) - 1)) / 2; yy = 830
            for (t0, n), w in zip(s.steps, ws):
                q = expo((t - t0) / 0.4); ch_ = rrect((int(w), 70), 35, ACCENT + (255,) if q > 0 else PANEL + (255,), None if q > 0 else LINE, 2)
                ImageDraw.Draw(ch_).text((35, 13), n, font=f, fill=AINK if q > 0 else MUTED); rise(img, ch_, x, yy, t, 0.6, 0.6, 10); x += w + 60
        return img
class Flow(Scene):
    def __init__(s, sc):
        super().__init__(sc); n = len(sc["items"]); gap = 110; cw = (1760 - gap * (n - 1)) // n; s.nodes = []
        for k, it in enumerate(sc["items"]):
            t0 = s.at(it.get("at"), LEAD + k * 2); s.nodes.append((t0, 80 + k * (cw + gap), card_im(cw, 260, k + 1, it["t"], it.get("d")))); s.cue(t0, "text_in", 1)
        s.cw, s.gap = cw, gap; s.settle = s.nodes[-1][0] + 1.2
    def frame(s, t):
        img = s.chrome(t); d = ImageDraw.Draw(img); y = 420
        for k, (t0, x, im) in enumerate(s.nodes):
            rise(img, im, x, y, t, t0, 0.6, 20)
            if k + 1 < len(s.nodes):
                p = expo((t - s.nodes[k + 1][0] + 0.4) / 0.5)
                if p > 0: x0 = x + s.cw + 18; x1 = x0 + (s.gap - 36) * p; d.line([(x0, y + 130), (x1, y + 130)], fill=ACCENT, width=5); d.polygon([(x1, y + 120), (x1 + 14, y + 130), (x1, y + 140)], fill=ACCENT) if p > 0.9 else None
        return img
class Split(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.cols = []
        for k, side in enumerate(("left", "right")):
            o = sc[side]; t0 = s.at(o.get("at"), LEAD + k * 3); col = ACCENT if k == 0 else WARN
            card = rrect((850, 640), 18, PANEL + (250,), col, 2); d = ImageDraw.Draw(card); d.text((40, 34), o["t"], font=font("heading", 40), fill=col)
            rows = [text_layer([it], font("body", 32), INK, 40) for it in o["items"]]; s.cols.append((t0, 80 + k * 910, card, rows, col)); s.cue(t0, "badge_pop")
        s.settle = max(c[0] for c in s.cols) + 0.3 * 5 + 1.0
    def frame(s, t):
        img = s.chrome(t)
        for t0, x, card, rows, col in s.cols:
            rise(img, card, x, 260, t, t0, 0.6, 20)
            for k, r in enumerate(rows):
                tk = t0 + 0.35 + k * 0.28
                if t >= tk:
                    dot = rrect((16, 16), 8, col + (255,)); rise(img, dot, x + 44, 260 + 128 + k * 86 + 12, t, tk, 0.4, 0); rise(img, r, x + 78, 260 + 128 + k * 86, t, tk, 0.4, 10)
        return img
class Calendar(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.cue(0.5, "step_whoosh", -2); s.cue(1.1, "badge_pop"); s.settle = 2.4
        s.tile = rrect((460, 470), 24, PANEL + (255,), LINE, 2); d = ImageDraw.Draw(s.tile); d.rounded_rectangle([0, 0, 459, 110], 24, fill=ACCENT); d.rectangle([0, 60, 459, 110], fill=ACCENT)
        f = font("label", 24); lab = "PORT SWITCHOVER DATE"; d.text((230 - tlen(lab, f) / 2, 40), lab, font=f, fill=AINK)
        f2 = font("hero", 64); d.text((230 - tlen("Go-Live", f2) / 2, 190), "Go-Live", font=f2, fill=INK); d.text((230 - tlen("Day", f2) / 2, 270), "Day", font=f2, fill=ACCENT)
        f3 = font("body", 24); d.text((230 - tlen("from the store's own row", f3) / 2, 380), "from the store's own row", font=f3, fill=MUTED)
        s.side = [card_im(520, 190, None, "Day before", "Cutoff, changes list, sent check."), card_im(520, 190, None, "On the day", "Noon to 6:00 PM Central.")]
    def frame(s, t):
        img = s.chrome(t); p = expo((t - 0.5) / 0.7); h = max(2, int(470 * p)); tile = s.tile.resize((460, h), Image.BICUBIC)
        img.alpha_composite(fade(tile, min(1, p * 1.5)), ((W - 460) // 2, 290 + (470 - h) // 2))
        rise(img, s.side[0], 140, 430, t, 1.1, 0.6, 16); rise(img, s.side[1], W - 140 - 520, 430, t, 1.4, 0.6, 16); return img
class Dial(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.items = []; f = font("heading", 34)
        for k, it in enumerate(sc.get("items", [])):
            t0 = s.at(it.get("at"), LEAD + k * 2); col = WARN if it.get("style") == "warn" else (ACCENT if it.get("style") == "key" else INK)
            s.items.append((t0, text_layer(wrap(it["t"], f, 760), f, col, 44))); s.cue(t0, "warn_tone" if it.get("style") == "warn" else "text_in", -2)
        for k in range(int(s.d // 12) + 1): s.cue(k * 12.0, "clock_tick_bed")
        s.band_at = s.at("Noon to six", 1.5); s.cue(s.band_at, "badge_pop", -3)
    def frame(s, t):
        img = s.chrome(t); cx, cy, r = 470, 620, 300; S = 2; lay = Image.new("RGBA", (2 * r * S + 40 * S, 2 * r * S + 40 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); o = 20 * S; R = r * S
        d.ellipse([o, o, o + 2 * R, o + 2 * R], fill=PANEL + (255,), outline=LINE, width=4 * S); p = expo((t - s.band_at) / 1.0)
        if p > 0: d.pieslice([o + 18 * S, o + 18 * S, o + 2 * R - 18 * S, o + 2 * R - 18 * S], -90, -90 + 180 * p, fill=ACCENT + (70,))
        for h_ in range(12):
            a = math.radians(h_ * 30 - 90); r0 = R - 40 * S if h_ % 3 == 0 else R - 26 * S; d.line([(o + R + r0 * math.cos(a), o + R + r0 * math.sin(a)), (o + R + (R - 12 * S) * math.cos(a), o + R + (R - 12 * S) * math.sin(a))], fill=MUTED, width=(5 if h_ % 3 == 0 else 3) * S)
        f = font("heading", 30 * S)
        for lab, hh in (("12", 0), ("3", 3), ("6", 6), ("9", 9)):
            a = math.radians(hh * 30 - 90); d.text((o + R + (R - 82 * S) * math.cos(a) - tlen(lab, f) / 2, o + R + (R - 82 * S) * math.sin(a) - 22 * S), lab, font=f, fill=INK)
        a = math.radians(4.5 * 30 - 90); d.line([(o + R + (R - 50 * S) * math.cos(a), o + R + (R - 50 * S) * math.sin(a)), (o + R + (R + 6 * S) * math.cos(a), o + R + (R + 6 * S) * math.sin(a))], fill=WARN, width=8 * S)
        d.line([(o + R, o + 2 * R - 60 * S), (o + R, o + 2 * R + 14 * S)], fill=WARN, width=10 * S)
        hp = inout(t / s.d); ang = math.radians(hp * 180 - 90)                                                  # the hand sweeps noon to six across the scene
        d.line([(o + R, o + R), (o + R + (R - 70 * S) * math.cos(ang), o + R + (R - 70 * S) * math.sin(ang))], fill=INK, width=8 * S); d.ellipse([o + R - 14 * S, o + R - 14 * S, o + R + 14 * S, o + R + 14 * S], fill=ACCENT)
        lay = lay.resize((lay.width // S, lay.height // S), Image.LANCZOS); img.alpha_composite(fade(lay, expo(t / 0.6)), (cx - r - 20, cy - r - 20))
        dd = ImageDraw.Draw(img); fl = font("label", 22); dd.text((cx + 236, cy + 214), "4:30 PM", font=fl, fill=WARN); dd.text((cx - 50, cy + r + 30), "6:00 PM  ·  finished and proven", font=fl, fill=WARN)
        for k, (t0, lay2) in enumerate(s.items): rise(img, lay2, 1010, 330 + k * 130, t, t0, 0.6, 14)
        return img
class Message(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.text = sc["text"]; s.t0 = 0.9; s.rate = 34; s.end = s.t0 + len(s.text) / s.rate
        k = s.t0
        while k < s.end: s.cue(k, "type_soft"); k += 1.0
        s.cue(s.end + 0.4, "badge_pop"); s.settle = s.end + 1.2
    def frame(s, t):
        img = s.chrome(t); x0, y0, w = 330, 270, 1260; card = rrect((w, 560), 22, PANEL + (252,), LINE, 2); d = ImageDraw.Draw(card)
        d.text((44, 34), "Draft to the owner", font=font("heading", 30), fill=INK); d.text((44, 80), "Not sent. Your manager approves it first.", font=font("label", 22), fill=MUTED)
        n = int(max(0, t - s.t0) * s.rate); shown = s.text[:n]; f = font("body", 36); lines = wrap(shown, f, w - 160) if shown else []
        bub_h = 60 + 52 * max(1, len(wrap(s.text, f, w - 160))); d.rounded_rectangle([44, 140, w - 44, 140 + bub_h], 20, fill=(24, 60, 58))
        for i, l in enumerate(lines): d.text((80, 168 + i * 52), l, font=f, fill=INK)
        if t < s.end + 0.2 and int(t * 2) % 2 == 0: lx = 80 + (tlen(lines[-1], f) if lines else 0); ly = 168 + (len(lines) - 1 if lines else 0) * 52; d.rectangle([lx + 4, ly + 4, lx + 8, ly + 44], fill=ACCENT)
        q = expo((t - s.end - 0.4) / 0.5)
        if q > 0: st = rrect((440, 56), 28, None, ACCENT, 3); ImageDraw.Draw(st).text((30, 13), "Manager approves before sending", font=font("label", 22), fill=ACCENT); card.alpha_composite(fade(st, q), (w - 44 - 440, 470))
        rise(img, card, x0, y0, t, 0.25, 0.7, 20); return img
class Phases(Scene):
    def __init__(s, sc):
        super().__init__(sc); s.cards = []
        for k, it in enumerate(sc["items"]):
            t0 = s.at(it.get("at"), LEAD + k * 3); s.cards.append((t0, 80 + k * 910, card_im(850, 230, None, it["t"], it["d"], True))); s.cue(t0, "badge_pop")
        s.st0 = s.at(sc.get("steps_at"), s.d - 4); s.steps = sc["steps"]
        for k in range(len(s.steps)): s.cue(s.st0 + 0.3 + k * 0.32, "click", -7)
        s.settle = s.st0 + 0.3 + len(s.steps) * 0.32 + 0.8
    def frame(s, t):
        img = s.chrome(t)
        for t0, x, im in s.cards: rise(img, im, x, 280, t, t0, 0.7, 22)
        a = expo((t - s.st0) / 0.6)
        if a > 0:
            lay = Image.new("RGBA", (1760, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); n = len(s.steps); sw = 1760 / n; f = font("label", 22)
            d.text((0, 0), "THE 8 WIZARD STEPS", font=font("label", 18), fill=ACCENT)
            for k, nm in enumerate(s.steps):
                cx = sw * k + sw / 2; on = t >= s.st0 + 0.3 + k * 0.32; d.line([(cx + 30, 72), (cx + sw - 30, 72)], fill=LINE, width=3) if k < n - 1 else None
                d.ellipse([cx - 26, 46, cx + 26, 98], fill=ACCENT if on else PANEL, outline=ACCENT if on else LINE, width=3); fn = font("hero", 24)
                d.text((cx - tlen(str(k + 1), fn) / 2, 56), str(k + 1), font=fn, fill=AINK if on else MUTED); d.text((cx - tlen(nm, f) / 2, 116), nm, font=f, fill=INK if on else MUTED)
            img.alpha_composite(fade(lay, a), (80, int(640 + (1 - a) * 20)))
        return img

KINDS = {"open": Open, "close": Close, "chapter": Chapter, "screen": Screen, "cards": Cards, "checklist": Checklist, "recap": Recap, "rule": Rule,
         "flow": Flow, "split": Split, "calendar": Calendar, "dial": Dial, "message": Message, "phases": Phases}
def build(item):
    o = KINDS[item["kind"]](item); o.cues.append((0.0 if item["kind"] in ("open", "chapter") else -0.12, "step_whoosh", -3 if item["kind"] != "chapter" else 0)) if item["kind"] not in ("open", "chapter") else None
    return o

# ---------------------------------------------------------------- render one chapter segment (silent)
def render_segment(seg, path):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                            "-crf", "24" if DRAFT else "17", "-preset", "veryfast" if DRAFT else "medium", "-tune", "animation", "-pix_fmt", "yuv420p", "-g", "240", path], stdin=subprocess.PIPE)
    prev = None
    for it in seg["items"]:
        o = build(it); n = frames(it["dur"]); cache = None
        for i in range(n):
            t = i / FPS
            if o.settle is not None and t >= o.settle and i > XFADE * FPS:
                if cache is None: cache = o.frame(o.settle).convert("RGB").tobytes()
                enc.stdin.write(cache); continue
            img = o.frame(t)
            if t < XFADE:
                img = Image.blend(prev, img, inout(t / XFADE)) if prev is not None else Image.blend(BG, img, inout(t / XFADE))
            enc.stdin.write(img.convert("RGB").tobytes())
        prev = o.frame(it["dur"] - 1 / FPS) if o.settle is None or it["dur"] < o.settle else o.frame(o.settle)
    enc.stdin.close(); enc.wait()

# ---------------------------------------------------------------- audio: voice, a cue on every beat, a quiet bed, -16 LUFS
SR = 48000
def load(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", f, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)
SFX = {n: os.path.join(HERE, "sfx", n + (".ogg" if n == "click" else ".wav")) for n in STY["sfx_db"]}
def mix_part(segs, path):
    end = segs[-1]["start"] + segs[-1]["dur"]; mix = np.zeros((int(end * SR) + SR, 2), np.float32); cache = {}
    def put(a, t, g):
        i = max(0, int(t * SR)); a = a[: len(mix) - i] * 10 ** (g / 20); mix[i:i + len(a)] += a
    for seg in segs:
        for it in seg["items"]:
            if it.get("say") and os.path.exists(os.path.join(COURSE, "vo", it["id"] + ".wav")):
                a = load(os.path.join(COURSE, "vo", it["id"] + ".wav")); a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 0.1; put(a, it["start"] + LEAD, 0)
            for t, name, g in build(it).cues:
                if name not in cache: a = load(SFX[name]); cache[name] = a / (np.abs(a).max() + 1e-9) * 0.25
                put(cache[name], it["start"] + t, STY["sfx_db"][name] + g)
    mus = CFG.get("music") and os.path.join(HERE, "music", CFG["music"])
    if mus and os.path.exists(mus):
        bed = load(mus); bed = bed / (np.sqrt(np.mean(bed ** 2)) + 1e-9) * 0.1; L = len(mix); xf = int(4 * SR); out = np.zeros((L, 2), np.float32); pos = 0
        ramp = np.linspace(0, 1, xf)[:, None]
        while pos < L:                                         # loop the bed with 4 s crossfades
            seg = bed.copy(); seg[:xf] *= ramp if pos else 1; seg[-xf:] *= ramp[::-1]; n = min(len(seg), L - pos); out[pos:pos + n] += seg[:n]; pos += len(bed) - xf
        idx = np.arange(L); env = np.clip(idx / (2 * SR), 0, 1) * np.clip((end * SR - idx) / (2.5 * SR), 0, 1); mix += out * 10 ** (STY["music_db"] / 20) * env[:, None]
    else: print("music file missing (standard/fetch_assets.sh): no bed")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"loudnorm=I={STY['lufs']}:TP=-1.5:LRA=11", "-ar", str(SR), path],
                   input=mix[: int(end * SR)].tobytes(), check=True)

# ---------------------------------------------------------------- main
TL = timeline()
if SEGMENT:
    seg = next(s for _, segs in TL for s in segs if s["id"] == SEGMENT); render_segment(seg, os.path.join(OUT, "seg", f"{SEGMENT}.mp4")); sys.exit(0)
if STILLS:
    d = os.path.join(COURSE, "stills"); os.makedirs(d, exist_ok=True); shots = []
    for p, segs in TL:
        for seg in segs:
            for it in seg["items"]:
                o = build(it); t = min(it["dur"] - 0.05, o.settle if o.settle is not None else it["dur"] * 0.8); f = os.path.join(d, f"{it['id']}.png")
                o.frame(t).convert("RGB").save(f); shots.append(f)
    cols = 4; tw, th = 480, 270; sheet = Image.new("RGB", (cols * tw, math.ceil(len(shots) / cols) * th), (0, 0, 0))
    for i, f in enumerate(shots): sheet.paste(Image.open(f).resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    sheet.save(os.path.join(d, "contact.png")); print(len(shots), "stills in", d); sys.exit(0)

os.makedirs(os.path.join(OUT, "seg"), exist_ok=True); parts = [(p, s) for p, s in TL if PART in ("all", p["id"])]
todo = [seg["id"] for _, segs in parts for seg in segs]
def run(cid):
    cmd = [sys.executable, os.path.abspath(__file__), COURSE, "--segment", cid] + (["--draft"] if DRAFT else []) + (["--brand", KIT] if "--brand" in sys.argv else [])
    r = subprocess.run(cmd, capture_output=True, text=True); print(("ok   " if r.returncode == 0 else "FAIL ") + cid, r.stderr[-800:] if r.returncode else "", flush=True); return r.returncode
with ThreadPoolExecutor(JOBS) as ex: codes = list(ex.map(run, todo))
if any(codes): sys.exit("segment render failed")
finals = []
for p, segs in parts:
    lst = os.path.join(OUT, "seg", f"part_{p['id']}.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(os.path.join(OUT, 'seg', s['id'] + '.mp4'))}'\n" for s in segs))
    vid = os.path.join(OUT, "seg", f"part_{p['id']}.video.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    wav = os.path.join(OUT, "seg", f"part_{p['id']}.wav"); mix_part(segs, wav)
    out = os.path.join(OUT, f"{SLUG}_{p['id']}_16x9.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(vid); os.remove(wav); finals.append(out); print("wrote", out)
    json.dump([{"id": s["id"], "start": round(s["start"], 3), "dur": round(s["dur"], 3), "scenes": [{"id": i["id"], "start": round(i["start"], 3), "dur": round(i["dur"], 3)} for i in s["items"]]} for s in segs],
              open(os.path.join(OUT, f"timeline_{p['id']}.json"), "w"), indent=1)
if len(finals) > 1:
    lst = os.path.join(OUT, "seg", "full.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in finals))
    full = os.path.join(OUT, f"{SLUG}_full_16x9.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", full], check=True); print("wrote", full)
