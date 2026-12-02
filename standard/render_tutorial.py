#!/usr/bin/env python3
"""Render a narrated SHVR tutorial from step screenshots, in any ResiBrands brand kit.

usage:  python3 standard/render_tutorial.py tutorials/<topic> [--format 16x9|9x16|both] [--brand shvr|t1p|pinks|montys|action|elefence|garageup|resibrands]
                                                              [--stills]
  --brand   which kit in brand/<slug>/theme.json dresses the video (default: tutorial.json "brand_kit", else style.json "brand_kit", "shvr").
            A kit other than the tutorial's own writes <slug>_<brand>_<fmt>.mp4 so both can sit side by side.
  --stills  writes one PNG per beat (title, each step at its first click, done) to tutorials/<topic>/stills/ and no video. Look first.

Reads tutorials/<topic>/tutorial.json (fields: STANDARD.md), the step screenshots and the voice lines in tutorials/<topic>/vo/ (make_voice.py).
Writes tutorials/<topic>/frames/ (screenshots after the privacy blur: check these) and tutorials/<topic>/output/ (60 fps MP4s).
Look: the brand's own colours, logo and type (brand/<slug>/theme.json), the screen on one rounded card, highlight boxes recoloured to the brand,
a cursor that glides and clicks, step headings that rise in, a logo outro. Every beat has its sound (STANDARD.md section 6).
"""
import json, math, os, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
TUT = sys.argv[1].rstrip("/"); FMT = (sys.argv[sys.argv.index("--format") + 1] if "--format" in sys.argv else "both")
CFG = json.load(open(os.path.join(TUT, "tutorial.json"))); STY = json.load(open(os.path.join(HERE, "style.json")))
OWN_KIT = CFG.get("brand_kit", STY.get("brand_kit", "shvr"))
KIT = sys.argv[sys.argv.index("--brand") + 1] if "--brand" in sys.argv else OWN_KIT
KDIR = os.path.join(ROOT, "brand", KIT); TH = json.load(open(os.path.join(KDIR, "theme.json")))
STILLS = "--stills" in sys.argv; FPS = 60
C = {k: tuple(v) for k, v in TH["colors"].items()}
INK, MUTED, ACCENT, AINK, MARK, LINE, PAPER = (C[k] for k in ("ink", "muted", "accent", "accent_ink", "mark", "line", "paper"))
DARK = TH["mode"] == "dark"
SFX = {n: os.path.join(HERE, "sfx", n + (".ogg" if n == "click" else ".wav")) for n in STY["sfx_db"]}

def font(role, size):
    f, w = TH["fonts"][role]; ft = ImageFont.truetype(os.path.join(HERE, "fonts", f), size)
    if w: ft.set_variation_by_name(w)
    return ft
def expo(x): x = min(1, max(0, x)); return 1 - pow(2, -10 * x) if x < 1 else 1.0        # ease-out, close to cubic-bezier(.19,1,.22,1)
def inout(x): x = min(1, max(0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def heading(t): return " ".join(w[:1].upper() + w[1:] for w in t.split(" "))           # owner rule 2026-11-25: title case on every heading
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
def logo_img(path, h, tint=None):
    im = Image.open(path).convert("RGBA"); im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    if tint: im = Image.merge("RGBA", [Image.new("L", im.size, c) for c in tint] + [im.getchannel("A")])
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
def fade(im, a):                                              # multiply an RGBA layer's alpha
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, a)))); return im

# ---------- privacy blur, then recolour the orange highlight boxes to the brand's mark colour ----------
STEPS = CFG["steps"]; os.makedirs(os.path.join(TUT, "frames"), exist_ok=True)
ORANGE = np.array([255, 106, 0], float); frames = []
for k, s in enumerate(STEPS):
    im = Image.open(os.path.join(TUT, s["frame"])).convert("RGB")
    for p in CFG.get("privacy", []):
        if p["step"] == k + 1:
            x0, y0, x1, y1 = p["box"]; reg = im.crop((x0, y0, x1, y1))
            reg = reg.resize((max(1, (x1 - x0) // 10), max(1, (y1 - y0) // 10)), Image.BILINEAR).resize((x1 - x0, y1 - y0), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
            im.paste(reg, (x0, y0))
    im.save(os.path.join(TUT, "frames", f"step{k + 1}.png"))
    if CFG.get("recolor_highlights", True) and MARK != (255, 106, 0):
        a = np.asarray(im).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx, mn = a.max(2), a.min(2)
        hue_ok = (r >= g) & (g >= b) & (r - b > 40) & ((g - b) < 0.62 * (r - b)) & ((g - b) > 0.2 * (r - b))   # orange hues only
        w = np.where(hue_ok, np.clip((mx - mn) / 255.0, 0, 1), 0)[..., None]                                    # anti-aliased edges blend
        a = np.clip(a + w * (np.array(MARK, float) - ORANGE), 0, 255); im = Image.fromarray(a.astype(np.uint8))
    frames.append(im)

# ---------- timeline (shared by both formats) ----------
vo = [dur(os.path.join(TUT, "vo", f"line{k}.mp3")) for k in range(len(STEPS) + 1)]
INTRO = max(vo[0] + 0.9, 3.0); spans = []; t = INTRO
for k, s in enumerate(STEPS):
    last_at = max([g["at"] for g in s["targets"]] or [0]); d = max(vo[k + 1] + 1.1, last_at + 1.6); spans.append((t, d)); t += d
LAST = t; OUTRO = 3.6; LOGO_AT = 1.0; END = LAST + OUTRO; N = int(END * FPS)

def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if d.textlength(nxt, font=f) <= width: cur = nxt
        else: lines.append(cur); cur = w
    return lines + [cur] if cur else lines

def background(W, H):
    g = np.linspace(0, 1, H)[:, None, None]; base = np.array(C["bg_top"], float) * (1 - g) + np.array(C["bg_bottom"], float) * g
    yy, xx = np.mgrid[0:H, 0:W]; cx, cy, rad = W * 0.5, -0.15 * H, 0.75 * max(W, H)
    glow = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / rad ** 2) * 2.2)[..., None] * (0.85 if DARK else 0.6)
    img = base * (1 - glow) + np.array(C["glow"], float) * glow
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

def render(fmt):
    V = fmt == "9x16"; W, H = (1080, 1920) if V else (1920, 1080); BG = background(W, H)
    M = 60 if V else 160
    fTitle, fSub = font("heading", 60 if V else 50), font("body", 34 if V else 28)
    fSmall, fBadge = font("label", 26 if V else 24), font("hero", 30)
    LS = TH.get("logo_scale", 1.0); LOGO_TOP = logo_img(os.path.join(KDIR, TH["logo"]), int((44 if V else 40) * LS), TH.get("logo_tint"))
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10))); tw_max = W - M - (M + 84)
    title_l = [wrap(tmp, heading(s["title"]), fTitle, tw_max) for s in STEPS]; sub_l = [wrap(tmp, s["text"], fSub, tw_max) for s in STEPS]
    TOP = 84 if V else 56; Y0 = 200 if V else 150
    if V:                                                     # card under the tallest text block so it never moves between steps
        text_h = max(len(a) * 72 + 16 + len(b) * 44 for a, b in zip(title_l, sub_l)); CARD = (M, Y0 + text_h + 60, W - M, H - 190)
    else: CARD = (160, 300, 1760, 1020)
    CW, CH = CARD[2] - CARD[0], CARD[3] - CARD[1]; R = TH.get("radius", 14)
    mask = Image.new("L", (CW, CH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, CW - 1, CH - 1], R, fill=255)
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(deco)
    if TH.get("card_glow"): dd.rounded_rectangle([CARD[0] - 10, CARD[1] - 10, CARD[2] + 10, CARD[3] + 10], R + 10, fill=ACCENT + (70,))
    deco = deco.filter(ImageFilter.GaussianBlur(48)); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([CARD[0], CARD[1] + 18, CARD[2], CARD[3] + 18], R, fill=C["shadow"] + (130 if DARK else 55,))
    deco = Image.alpha_composite(deco, sh.filter(ImageFilter.GaussianBlur(28)))
    n = len(STEPS)
    BASE = Image.alpha_composite(BG, deco); bd = ImageDraw.Draw(BASE)
    BASE.alpha_composite(LOGO_TOP, (M, TOP))
    if not V: bd.text((M + LOGO_TOP.width + 22, TOP + (LOGO_TOP.height - 26) / 2), "·   " + heading(CFG["title"]), font=fSmall, fill=MUTED)
    def topbar(k):
        img = BASE.copy(); d = ImageDraw.Draw(img); lab = f"Step {k + 1} of {n}"; lw = d.textlength(lab, font=fSmall); dw = n * 22; yy = TOP + LOGO_TOP.height / 2
        d.text((W - M - lw - dw - 24, yy - 15), lab, font=fSmall, fill=MUTED)
        for i in range(n):
            x = W - M - dw + i * 22 + 6; col = ACCENT if i == k else (C["dot_next"] if i > k else C["dot_done"]); d.ellipse([x, yy - 5, x + 10, yy + 5], fill=col)
        return img
    def text_layers(k):                                       # title and detail on their own layers so they can rise in
        tl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = Y0
        for ln in title_l[k]: ImageDraw.Draw(tl).text((M + 84, y), ln, font=fTitle, fill=INK); y += 72 if V else 62
        y += 10
        for ln in sub_l[k]: ImageDraw.Draw(sl).text((M + 86, y), ln, font=fSub, fill=MUTED); y += 44 if V else 38
        return tl, sl
    def badge(k):
        b = Image.new("RGBA", (120, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(b); d.ellipse([0, 0, 119, 119], fill=ACCENT); s = str(k + 1)
        fb = font("hero", 60); bb = d.textbbox((0, 0), s, font=fb); d.text((60 - (bb[0] + bb[2]) / 2, 60 - (bb[1] + bb[3]) / 2), s, font=fb, fill=AINK)
        return b
    TOPS = [topbar(k) for k in range(n)]; TEXT = [text_layers(k) for k in range(n)]; BADGE = [badge(k) for k in range(n)]
    def chrome(k, tt):                                        # badge pops at 0.05 s, title rises at 0.1 s, detail at 0.22 s (expo-out, 0.7 s)
        img = TOPS[k].copy(); p = expo((tt - 0.05) / 0.5)
        if p > 0:
            sz = max(2, int(60 * (0.6 + 0.4 * p))); b = fade(BADGE[k].resize((sz, sz), Image.LANCZOS), p); img.alpha_composite(b, (int(M + 30 - sz / 2), int(Y0 + 40 - sz / 2)))
        for lay, t0 in zip(TEXT[k], (0.10, 0.22)):
            q = expo((tt - t0) / 0.7)
            if q > 0: img.alpha_composite(fade(lay, q), (0, int((1 - q) * 26)))
        return img
    STATIC = {}
    def chrome_c(k, tt):
        if tt >= 1.0:
            if k not in STATIC: STATIC[k] = chrome(k, 9)
            return STATIC[k]
        return chrome(k, tt)

    def body_box(k): return STEPS[k]["body"]
    def zoom_for(k, box):
        bx0, by0, bx1, by1 = body_box(k); fit = min(CW / (bx1 - bx0), CH / (by1 - by0)); w = (box[2] - box[0]) * fit; h = (box[3] - box[1]) * fit
        lo, hi = (1.6, 2.8) if V else (1.4, 2.2)
        return min(hi, max(lo, min(0.4 * CW / w, 0.42 * CH / h)))
    def view(k, ts):
        bx0, by0, bx1, by1 = body_box(k); c0 = ((bx0 + bx1) / 2, (by0 + by1) / 2); T = STEPS[k]["targets"]
        keys = [(0.0, 1.0) + c0] + [(g["at"], zoom_for(k, g["box"]), (g["box"][0] + g["box"][2]) / 2, (g["box"][1] + g["box"][3]) / 2) for g in T]
        z, cx, cy = keys[0][1:]
        for (t0, z0, x0, y0), (t1, z1, x1, y1) in zip(keys, keys[1:]):
            if ts >= t1 - 0.8: z, cx, cy = z1, x1, y1; continue
            if ts >= t0: p = inout((ts - (t1 - 0.8)) / 0.8) if ts > t1 - 0.8 else 0; z, cx, cy = z0 + (z1 - z0) * p, x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
        d = spans[k][1]
        if ts > d - 0.7: p = inout((ts - (d - 0.7)) / 0.7); z, cx, cy = z + (1 - z) * p, cx + (c0[0] - cx) * p, cy + (c0[1] - cy) * p
        return z, cx, cy
    def window(k, z, cx, cy):
        bx0, by0, bx1, by1 = body_box(k); bw, bh = bx1 - bx0, by1 - by0; ca = CW / CH
        vw, vh = (bw, bw / ca) if bw / bh > ca else (bh * ca, bh); vw /= z; vh /= z
        x0 = min(max(cx - vw / 2, bx0), bx1 - vw) if vw <= bw else (bx0 + bx1) / 2 - vw / 2
        y0 = min(max(cy - vh / 2, by0), by1 - vh) if vh <= bh else (by0 + by1) / 2 - vh / 2
        return x0, y0, vw, vh
    def body(k, x0, y0, vw, vh):
        src = frames[k]; c = Image.new("RGB", (int(round(vw)) + 2, int(round(vh)) + 2), PAPER); bx0, by0, bx1, by1 = body_box(k)
        sx0, sy0, sx1, sy1 = max(bx0, x0), max(by0, y0), min(bx1, x0 + vw), min(by1, y0 + vh)
        c.paste(src.crop((int(sx0), int(sy0), int(sx1), int(sy1))), (int(sx0 - x0), int(sy0 - y0)))
        return c.crop((0, 0, int(round(vw)), int(round(vh)))).resize((CW, CH), Image.BICUBIC)
    def arrow(scale):
        s = 2; pts = [(0, 0), (0, 34), (9, 26), (15, 40), (21, 37), (15, 24), (27, 24)]
        im = Image.new("RGBA", (60 * s, 60 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.polygon([(x * s + 3, y * s + 4) for x, y in pts], fill=(0, 0, 0, 70))
        im = im.filter(ImageFilter.GaussianBlur(2)); d = ImageDraw.Draw(im)
        d.polygon([(x * s, y * s) for x, y in pts], fill=(17, 24, 39)); d.line([(x * s, y * s) for x, y in pts] + [(0, 0)], fill=(255, 255, 255), width=3)
        w = int(60 * scale * (1.25 if V else 1)); return im.resize((w, w), Image.LANCZOS)
    A1, A2 = arrow(1.0), arrow(0.86)
    def cursor(k, ts):
        bx0, by0, bx1, by1 = body_box(k); T = STEPS[k]["targets"]
        pts = [(0.0, ((bx0 + bx1) / 2 + 60, (by0 + by1) / 2 + 80))] + [(g["at"], ((g["box"][0] + g["box"][2]) / 2, (g["box"][1] + g["box"][3]) / 2)) for g in T]
        pos = pts[0][1]
        for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
            if ts >= t1: pos = p1; continue
            if ts >= t1 - 0.9: q = inout((ts - (t1 - 0.9)) / 0.9); pos = (p0[0] + (p1[0] - p0[0]) * q, p0[1] + (p1[1] - p0[1]) * q - 30 * math.sin(math.pi * q))
            else: pos = p0
            break
        return pos
    def step_frame(k, ts):
        z, cx, cy = view(k, ts); x0, y0, vw, vh = window(k, z, cx, cy)
        img = chrome_c(k, ts).copy(); img.paste(body(k, x0, y0, vw, vh), (CARD[0], CARD[1]), mask); ImageDraw.Draw(img).rounded_rectangle(CARD, R, outline=LINE, width=2)
        px, py = cursor(k, ts); ox = CARD[0] + (px - x0) / vw * CW; oy = CARD[1] + (py - y0) / vh * CH; T = STEPS[k]["targets"]
        for g in T:
            a = ts - g["at"]
            if 0 <= a < 0.6:
                r = 10 + 44 * expo(a / 0.6); al = int(220 * (1 - a / 0.6)); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov).ellipse([ox - r, oy - r, ox + r, oy + r], outline=MARK + (al,), width=5); img = Image.alpha_composite(img, ov)
        if CARD[0] - 20 < ox < CARD[2] and CARD[1] - 20 < oy < CARD[3]:
            img.alpha_composite(A2 if any(0 <= ts - g["at"] < 0.16 for g in T) else A1, (int(ox), int(oy)))
        return img

    # ---------- title card and done card ----------
    LOGO_BIG = logo_img(os.path.join(KDIR, TH["logo"]), int((120 if V else 110) * LS), TH.get("logo_tint"))
    SHVR_MARK = logo_img(os.path.join(ROOT, "brand", "shvr", "logo_white_600.png"), 26, MUTED) if TH.get("show_shvr") else None
    fHero, fMid = font("hero", 84 if V else 96), font("body", 34 if V else 36)
    def title_lines(d, text, f):
        lines = wrap(d, text, f, W - 2 * M); out = []
        for i, ln in enumerate(lines):                        # signature from shvr.app: the last word of the title in the accent
            if TH.get("accent_last_word") and i == len(lines) - 1 and " " in ln: a, b = ln.rsplit(" ", 1); out.append([(a + " ", INK), (b, ACCENT)])
            elif TH.get("accent_last_word") and i == len(lines) - 1: out.append([(ln, ACCENT)])
            else: out.append([(ln, INK)])
        return out
    def put_runs(img, runs, f, y, p):
        d = ImageDraw.Draw(img); tw = sum(d.textlength(s, font=f) for s, _ in runs); x = (W - tw) / 2
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        for s, col in runs: dl.text((x, y), s, font=f, fill=col); x += dl.textlength(s, font=f)
        img.alpha_composite(fade(lay, p), (0, int((1 - p) * 28)))
    def intro(ts):
        img = BG.copy(); d = ImageDraw.Draw(img); tl = title_lines(d, heading(CFG["title"]), fHero); lh = 110 if V else 120
        sub = CFG["subtitle"] + f"  ·  {n} steps"; total = LOGO_BIG.height + 70 + len(tl) * lh + 30 + 50 + (70 if SHVR_MARK else 0); y = (H - total) / 2
        p = expo((ts - 0.05) / 0.9); img.alpha_composite(fade(LOGO_BIG, p), (int((W - LOGO_BIG.width) / 2), int(y + (1 - p) * 20))); y += LOGO_BIG.height + 70
        for i, runs in enumerate(tl): put_runs(img, runs, fHero, y, expo((ts - 0.35 - 0.08 * i) / 0.9)); y += lh
        y += 30; put_runs(img, [(sub, MUTED)], fMid, y, expo((ts - 0.6) / 0.9)); y += 50
        if SHVR_MARK: q = expo((ts - 0.9) / 0.9); img.alpha_composite(fade(SHVR_MARK, q), (int((W - SHVR_MARK.width) / 2), int(y + 44)))
        return img
    fDone = font("hero", 72 if V else 80)
    def outro(ts):
        img = BG.copy(); d = ImageDraw.Draw(img); lines = wrap(d, heading(CFG["outro"]["title"]), fDone, W - 2 * M); lh = 100
        total = 112 + 60 + len(lines) * lh + 60 + LOGO_BIG.height * 0.7 + 60; y = (H - total) / 2
        cy = y + 56; r = 56 * expo(ts / 0.6); d.ellipse([W / 2 - r, cy - r, W / 2 + r, cy + r], fill=ACCENT)
        if ts > 0.25: q = inout((ts - 0.25) / 0.4); pts = [(W / 2 - 24, cy + 2), (W / 2 - 6, cy + 20), (W / 2 + 26, cy - 18)]; d.line(pts[:2] if q < 0.4 else pts, fill=AINK, width=10, joint="curve")
        y += 112 + 60
        for i, ln in enumerate(lines): put_runs(img, [(ln, INK)], fDone, y, expo((ts - 0.15 - 0.08 * i) / 0.9)); y += lh
        y += 22; put_runs(img, [(CFG["outro"]["line"], MUTED)], fMid, y, expo((ts - 0.35) / 0.9)); y += 60 + 50
        lg = LOGO_BIG.resize((int(LOGO_BIG.width * 0.7), int(LOGO_BIG.height * 0.7)), Image.LANCZOS); q = expo((ts - LOGO_AT) / 0.9)
        img.alpha_composite(fade(lg, q), (int((W - lg.width) / 2), int(y + (1 - q) * 20)))
        return img

    slug = os.path.basename(TUT); tag = "" if KIT == OWN_KIT else f"_{KIT}"
    if STILLS:
        d = os.path.join(TUT, "stills"); os.makedirs(d, exist_ok=True)
        intro(3.0).convert("RGB").save(os.path.join(d, f"{KIT}_{fmt}_00_title.png"))
        for k in range(n):
            T = STEPS[k]["targets"]; at = (T[0]["at"] + 0.05) if T else 1.0
            step_frame(k, at).convert("RGB").save(os.path.join(d, f"{KIT}_{fmt}_{k + 1:02d}_step.png"))
        step_frame(0, 0.3).convert("RGB").save(os.path.join(d, f"{KIT}_{fmt}_01a_entrance.png"))
        outro(3.0).convert("RGB").save(os.path.join(d, f"{KIT}_{fmt}_99_done.png")); print("stills in", d); return
    out = os.path.join(TUT, "output", f"{slug}{tag}_{fmt}.mp4"); silent = out + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-tune", "animation", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for i in range(N):
        ts = i / FPS
        if ts < INTRO: img = intro(ts)
        elif ts < LAST:
            k = max(j for j in range(n) if spans[j][0] <= ts); tt = ts - spans[k][0]; img = step_frame(k, tt)
            if tt < 0.35: pv = intro(INTRO) if k == 0 else step_frame(k - 1, spans[k - 1][1]); img = Image.blend(pv, img, inout(tt / 0.35))
        else:
            tt = ts - LAST; img = outro(tt)
            if tt < 0.35: img = Image.blend(step_frame(n - 1, spans[-1][1]), img, inout(tt / 0.35))
        if ts > END - 0.6: img = Image.blend(img, BG, inout((ts - (END - 0.6)) / 0.6))
        enc.stdin.write(img.convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", AUDIO, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(silent); print("wrote", out)

# ---------- audio (shared): a sound on every beat, the voice on top, a quiet bed under it ----------
SR = 48000
def load(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", f, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)
mix = np.zeros((int(END * SR) + 2 * SR, 2), np.float32)
def put(a, t, g): i = max(0, int(t * SR)); a = a[: len(mix) - i] * 10 ** (g / 20); mix[i:i + len(a)] += a
AUDIO = None
if not STILLS:
    for k in range(len(STEPS) + 1):
        a = load(os.path.join(TUT, "vo", f"line{k}.mp3")); a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 0.1; put(a, 0.9 if k == 0 else spans[k - 1][0] + 0.25, 0)
    cues = [(0.0, "intro_swell"), (0.05, "logo_hit"), (0.35, "text_in")]
    for k, s in enumerate(STEPS):
        t0, d = spans[k]; cues += [(t0 - 0.12, "step_whoosh"), (t0 + 0.05, "badge_pop"), (t0 + 0.12, "text_in")]
        prev = None
        for g in s["targets"]:
            if prev is None or g["box"] != prev: cues.append((t0 + g["at"] - 0.8, "zoom_in"))
            cues.append((t0 + g["at"], "click")); prev = g["box"]
        if s["targets"]: cues.append((t0 + d - 0.7, "zoom_out"))
    cues += [(LAST - 0.1, "step_whoosh"), (LAST + 0.05, "done_chime"), (LAST + LOGO_AT, "logo_hit")]
    L = STY["sfx_db"]; cache = {}
    for t0, name in cues:
        if name not in cache: a = load(SFX[name]); cache[name] = a / (np.abs(a).max() + 1e-9) * 0.25
        put(cache[name], t0, L[name])
    mus = CFG.get("music") and os.path.join(HERE, "music", CFG["music"])
    if mus and os.path.exists(mus):
        bed = load(mus)[: len(mix)]; bed = bed / (np.sqrt(np.mean(bed ** 2)) + 1e-9) * 0.1; idx = np.arange(len(bed))
        env = np.clip(idx / (1.5 * SR), 0, 1) * np.clip((END * SR - idx) / (1.5 * SR), 0, 1); mix[: len(bed)] += bed * 10 ** (STY["music_db"] / 20) * env[:, None]
    elif mus: print("music file missing (run standard/fetch_assets.sh): rendering without music")
    os.makedirs(os.path.join(TUT, "output"), exist_ok=True); AUDIO = os.path.join(TUT, "output", f"mix_{KIT}.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"loudnorm=I={STY['lufs']}:TP=-1.5", "-ar", str(SR), AUDIO], input=mix[: int(END * SR)].tobytes(), check=True)
for f in (["16x9", "9x16"] if FMT == "both" else [FMT]): render(f)
if AUDIO:
    os.remove(AUDIO); json.dump(dict(brand=KIT, intro=INTRO, steps=spans, end=END), open(os.path.join(TUT, "output", f"timeline_{KIT}.json"), "w"), indent=1)
