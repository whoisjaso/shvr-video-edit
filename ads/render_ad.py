#!/usr/bin/env python3
"""Render a SHVR ad (motion graphics + product screens) at 60 fps in 16:9 and 9:16.

usage: python3 ads/render_ad.py ads/<name> [--format 16x9|9x16|both] [--stills]

Reads ads/<name>/ad.json (one entry per voice line: scene, say, head, sub, kicker, chip, shot), ads/<name>/vo/lineK.mp3 and
ads/<name>/source/<shot>.png. Scenes: ring, missed, pile (a phone at night), shot (a product screen on a card with a chip),
morning (the phone, booked work), cta (logo and button). Brand kit, fonts, sounds and loudness come from brand/ and standard/.
Privacy: every shot is blurred (SHOTS[...]["blur"]) before it is cropped; check ads/<name>/frames/.
Writes ads/<name>/output/<slug>_<fmt>.mp4, or stills/ with --stills.
"""
import json, math, os, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); STD = os.path.join(ROOT, "standard")
AD = sys.argv[1].rstrip("/"); FMT = sys.argv[sys.argv.index("--format") + 1] if "--format" in sys.argv else "both"
STILLS = "--stills" in sys.argv; FPS = 60
CFG = json.load(open(os.path.join(AD, "ad.json"))); STY = json.load(open(os.path.join(STD, "style.json")))
KDIR = os.path.join(ROOT, "brand", CFG.get("brand_kit", "shvr")); TH = json.load(open(os.path.join(KDIR, "theme.json")))
C = {k: tuple(v) for k, v in TH["colors"].items()}; INK, MUTED, ACCENT, AINK = C["ink"], C["muted"], C["accent"], C["accent_ink"]
RED, AMBER = (236, 84, 76), (240, 170, 60)
LINES = CFG["lines"]; N = len(LINES)

# privacy blur boxes and crops, in source pixels (wide crop for 16:9, tall crop for 9:16)
SHOTS = {
 "calls":    dict(blur=[(960, 276, 1150, 352)], soft=None, crop={"16x9": (440, 30, 1160, 600), "9x16": (440, 30, 1160, 760)}),
 "quotes":   dict(blur=[(110, 715, 330, 780), (585, 715, 810, 780), (1060, 740, 1300, 805)], soft=None,
                  crop={"16x9": (90, 585, 1040, 950), "9x16": (90, 585, 1040, 950)}),
 "calendar": dict(blur=[], soft=(170, 150, 1600, 1000), crop={"16x9": (0, 60, 1600, 1000), "9x16": (0, 60, 960, 1000)}),
 "job":      dict(blur=[(120, 240, 1160, 310), (1230, 215, 1570, 330), (1290, 575, 1560, 615)], soft=None,
                  crop={"16x9": (120, 155, 1010, 640), "9x16": (120, 155, 1010, 640)}),
}

def font(role, size):
    f, w = TH["fonts"][role]; ft = ImageFont.truetype(os.path.join(STD, "fonts", f), size)
    if w: ft.set_variation_by_name(w)
    return ft
def expo(x): x = min(1, max(0, x)); return 1 - pow(2, -10 * x) if x < 1 else 1.0
def inout(x): x = min(1, max(0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def heading(t): return " ".join(w[:1].upper() + w[1:] for w in t.split(" "))
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
def fade(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, a)))); return im
def put(cv, sp, x, y, a=1.0, s=1.0):                          # composite a sprite, clipped to the canvas
    if a <= 0.004: return
    if s != 1.0:
        w, h = max(1, round(sp.width * s)), max(1, round(sp.height * s)); x += (sp.width - w) / 2; y += (sp.height - h) / 2; sp = sp.resize((w, h), Image.BILINEAR)
    x, y = round(x), round(y); l, t = max(0, -x), max(0, -y); r, b = min(sp.width, cv.width - x), min(sp.height, cv.height - y)
    if r <= l or b <= t: return
    if (l, t, r, b) != (0, 0, sp.width, sp.height): sp = sp.crop((l, t, r, b))
    cv.alpha_composite(fade(sp, a), (x + l, y + t))
def rr(w, h, r, fill, outline=None, ow=0):                    # rounded rectangle sprite, drawn at 2x
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=fill, outline=outline, width=ow * 2)
    return im.resize((w, h), Image.LANCZOS)
def circle(d, fill): return rr(d, d, d // 2, fill)
def check(d, col, bg):                                        # a tick on a disc
    im = Image.new("RGBA", (d * 4, d * 4), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); dr.ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=bg)
    dr.line([(d * 1.15, d * 2.1), (d * 1.75, d * 2.7), (d * 2.9, d * 1.4)], fill=col, width=max(3, d // 3), joint="curve")
    return im.resize((d, d), Image.LANCZOS)
def wrap(text, f, width):
    out, cur = [], ""
    for w in text.split(" "):
        if cur and f.getlength(cur + " " + w) > width: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return out + [cur]
def background(W, H, top, bot, glow, k):
    g = np.linspace(0, 1, H)[:, None, None]; base = np.array(top, float) * (1 - g) + np.array(bot, float) * g
    yy, xx = np.mgrid[0:H, 0:W]; rad = 0.75 * max(W, H)
    gl = np.exp(-(((xx - W * 0.5) ** 2 + (yy + 0.15 * H) ** 2) / rad ** 2) * 2.2)[..., None] * k
    return Image.fromarray(np.clip(base * (1 - gl) + np.array(glow, float) * gl, 0, 255).astype(np.uint8)).convert("RGBA")
def shadow(w, h, r, blur, alpha):
    im = Image.new("RGBA", (w + blur * 4, h + blur * 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((blur * 2, blur * 2, blur * 2 + w, blur * 2 + h), r, fill=(0, 0, 0, alpha))
    return im.filter(ImageFilter.GaussianBlur(blur))

# ---------- timeline (shared by both formats) ----------
VO = [dur(os.path.join(AD, "vo", f"line{k}.mp3")) for k in range(N)]
LEAD, GAP, TAIL = 0.5, 0.32, 1.7
VS = []; t = LEAD
for k in range(N): VS.append(t); t += VO[k] + GAP                # voice starts
SC = [0.0] + [VS[k] - 0.18 for k in range(1, N)]; END = VS[-1] + VO[-1] + TAIL; SC.append(END)   # scene k = [SC[k], SC[k+1])
FIRST_SHOT = next(k for k, l in enumerate(LINES) if l["scene"] == "shot")
MORNING = next(k for k, l in enumerate(LINES) if l["scene"] == "morning"); CTA = next(k for k, l in enumerate(LINES) if l["scene"] == "cta")
PILE = next(k for k, l in enumerate(LINES) if l["scene"] == "pile")
RINGS = [0.25, 2.05, 3.85]                                        # phone buzz bursts in the ring scene (s), each 1.0 s
PILE_N = [("12 Voicemails", "Phone", RED), ("Quote Still Not Sent", "3 days ago", AMBER), ("Invoice Unpaid", "34 days", RED),
          ("Crew: Where Are We Tomorrow?", "Messages", AMBER), ("Missed Call", "Local number", RED)]
MORN_N = [("Call Answered, Job Booked", "SHVR, overnight"), ("Quote Approved Online", "SHVR, overnight"),
          ("Deposit Received", "SHVR, this morning"), ("Crew Confirmed For Today", "SHVR, this morning")]
PILE_AT = [0.25 + 0.75 * i for i in range(len(PILE_N))]; MORN_AT = [0.35 + 0.55 * i for i in range(len(MORN_N))]
HEAD2_AT = VO[MORNING] * 0.36; BTN_AT = VO[CTA] * 0.74 + 0.18; CHIP_F = 0.5

def prepare_shots():
    os.makedirs(os.path.join(AD, "frames"), exist_ok=True); out = {}
    for name, s in SHOTS.items():
        im = Image.open(os.path.join(AD, "source", name + ".png")).convert("RGB")
        if s["soft"]: b = s["soft"]; im.paste(im.crop(b).filter(ImageFilter.GaussianBlur(3.2)), b[:2])
        for b in s["blur"]:
            reg = im.crop(b); small = reg.resize((max(1, reg.width // 14), max(1, reg.height // 14)), Image.BILINEAR)
            im.paste(small.resize(reg.size, Image.NEAREST).filter(ImageFilter.GaussianBlur(7)), b[:2])
        im.save(os.path.join(AD, "frames", name + ".png")); out[name] = im
    return out
SRC = prepare_shots()

def render(fmt):
    W, H = STY["formats"][fmt]; V = fmt == "9x16"
    NIGHT = background(W, H, (13, 14, 19), (4, 4, 6), (30, 22, 30), 0.7); DAY = background(W, H, C["bg_top"], C["bg_bottom"], C["glow"], 0.85)
    # layout
    if V: TX, TY, TW, HS = 84, 290, 912, 88; PH = 900; PCX, PCY = W // 2, 1085; BOX = (60, 800, 1020, 1470)
    else: TX, TY, TW, HS = 120, 0, 720, 78; PH = 860; PCX, PCY = 1420, H // 2 + 6; BOX = (900, 150, 1810, 930)
    PW = round(PH * 0.49); f_hero, f_sub, f_kick = font("hero", HS), font("body", round(HS * 0.42)), font("label", round(HS * 0.3))
    logo = Image.open(os.path.join(KDIR, TH["logo"])).convert("RGBA"); logo = logo.crop(logo.getbbox())
    def logo_h(h): return logo.resize((round(logo.width * h / logo.height), h), Image.LANCZOS)
    small_logo = logo_h(44 if V else 40)

    def head_sprite(l, key="head", center=False):
        lines = wrap(heading(l[key]), f_hero, TW); lh = round(HS * 1.14); kh = round(HS * 0.62) if l.get("kicker") else 0
        subl = wrap(l["sub"], f_sub, TW) if l.get("sub") and key == "head" else []; sh = round(HS * 0.6)
        im = Image.new("RGBA", (TW, kh + lh * len(lines) + 26 + sh * len(subl) + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 0
        def x0(w): return (TW - w) // 2 if center else 0
        if kh:
            kt = l["kicker"].upper(); x = x0(f_kick.getlength(kt) + 3 * len(kt))
            for ch in kt: d.text((x, y), ch, font=f_kick, fill=ACCENT); x += f_kick.getlength(ch) + 3
            y += kh
        for i, ln in enumerate(lines):
            x = x0(f_hero.getlength(ln)); words = ln.split(" ")
            for j, w in enumerate(words):
                last = TH.get("accent_last_word") and i == len(lines) - 1 and j == len(words) - 1
                d.text((x, y), w, font=f_hero, fill=ACCENT if last else INK); x += f_hero.getlength(w + " ")
            y += lh
        y += 22
        for ln in subl: d.text((x0(f_sub.getlength(ln)), y), ln, font=f_sub, fill=MUTED); y += sh
        return im
    HEADS = [head_sprite(l) for l in LINES]; HEAD2 = head_sprite(LINES[MORNING], "head2")
    def head_y(sp): return TY if V else (H - sp.height) // 2
    def draw_head(cv, sp, tt, out_t=None, rem=9):                # rises 26 px and fades in over 0.6 s, fades out at the scene's end
        p = expo(tt / 0.6); a = p * (1 if rem > 0.18 else max(0, rem / 0.18))
        put(cv, sp, TX, head_y(sp) + 26 * (1 - p), a)

    # ----- phone -----
    BODY = rr(PW, PH, round(PW * 0.15), (24, 27, 31, 255), (70, 78, 86, 255), 3); IN = 13; SW, SH_ = PW - 2 * IN, PH - 2 * IN
    def screen(top, bot):
        g = np.linspace(0, 1, SH_)[:, None, None]; a = (np.array(top, float) * (1 - g) + np.array(bot, float) * g).repeat(SW, 1)
        im = Image.fromarray(a.astype(np.uint8)).convert("RGBA"); im.putalpha(rr(SW, SH_, round(PW * 0.15) - IN, (255, 255, 255, 255)).getchannel("A")); return im
    SCR_N, SCR_D = screen((16, 18, 24), (7, 8, 11)), screen((14, 62, 64), (7, 20, 24))
    ISLAND = rr(round(PW * 0.27), round(PW * 0.075), round(PW * 0.04), (0, 0, 0, 255))
    PSHADOW = shadow(PW, PH, round(PW * 0.15), 30, 150)
    f_time, f_ampm, f_nt, f_ns, f_call = font("heading", round(PW * 0.215)), font("label", round(PW * 0.05)), font("heading", round(PW * 0.052)), font("body", round(PW * 0.042)), font("heading", round(PW * 0.078))
    NW, NH = SW - 28, round(PW * 0.172)
    def notif(title, sub, col, day=False, tick=False):
        im = rr(NW, NH, 20, (255, 255, 255, 40) if day else (44, 49, 57, 255)); d = ImageDraw.Draw(im); dd = round(NH * 0.42)
        ic = check(dd, AINK, ACCENT) if tick else circle(dd, col + (255,)); im.alpha_composite(ic, (18, (NH - dd) // 2))
        tx = 18 + dd + 16; ft = f_nt
        while ft.getlength(title) > NW - tx - 14: ft = font("heading", ft.size - 1)
        d.text((tx, NH * 0.2), title, font=ft, fill=INK); d.text((tx, NH * 0.56), sub, font=f_ns, fill=(190, 200, 206) if day else MUTED); return im
    MISSED = notif("Missed Call", "Local number", RED); PILE_S = [notif(a, b, c) for a, b, c in PILE_N]; MORN_S = [notif(a, b, None, True, True) for a, b in MORN_N]
    BTN_R, BTN_G = circle(round(PW * 0.19), RED + (255,)), circle(round(PW * 0.19), (60, 190, 110, 255)); AV = circle(round(PW * 0.3), (60, 66, 76, 255))
    def clock(cv, x, y, text, sub, a):
        im = Image.new("RGBA", (SW, round(PW * 0.36)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text(((SW - f_time.getlength(text)) / 2, 0), text, font=f_time, fill=INK); d.text(((SW - f_ampm.getlength(sub)) / 2, PW * 0.265), sub, font=f_ampm, fill=MUTED if a else MUTED)
        put(cv, im, x, y, a)
    def phone(cv, k, tt, rem, ts):
        sc = LINES[k]["scene"]; first = k == 0 or sc == "morning"; lastk = sc in ("pile", "morning")
        pin = expo(tt / 0.7) if first else 1.0; pout = 1 - inout((0.3 - rem) / 0.3) if lastk and rem < 0.3 else 1.0
        a = pin * pout; x = PCX - PW // 2; y = PCY - PH // 2 + 60 * (1 - pin) + 40 * (1 - pout)
        if sc == "ring":
            for r0 in RINGS:
                u = tt - r0
                if 0 <= u < 1.0: x += 5 * math.sin(2 * math.pi * 17 * u) * (1 - u * 0.4)
                for wv in (0.0, 0.35):                                           # ripple rings behind the phone
                    v = u - wv
                    if 0 <= v < 1.1:
                        rad = PW * (0.62 + 0.5 * expo(v / 1.1)); ring = Image.new("RGBA", (int(rad * 2) + 8, int(rad * 2) + 8), (0, 0, 0, 0))
                        ImageDraw.Draw(ring).ellipse((4, 4, rad * 2 + 4, rad * 2 + 4), outline=(255, 255, 255, int(70 * (1 - v / 1.1))), width=3)
                        put(cv, ring, PCX - rad - 4, PCY - rad - 4, a)
        put(cv, PSHADOW, x - 60, y - 40, a); put(cv, BODY, x, y, a); put(cv, SCR_D if sc == "morning" else SCR_N, x + IN, y + IN, a)
        put(cv, ISLAND, x + (PW - ISLAND.width) / 2, y + IN + 14, a); sx, sy = x + IN, y + IN; cin = a * (expo(tt / 0.35) if not first else 1)
        ny = sy + PW * 0.52
        if sc == "ring":
            clock(cv, sx, sy + PW * 0.17, "7:40", "Thursday evening", a)
            put(cv, AV, sx + (SW - AV.width) / 2, sy + PW * 0.62, a)
            hd = Image.new("RGBA", (SW, round(PW * 0.2)), (0, 0, 0, 0)); d = ImageDraw.Draw(hd)
            d.text(((SW - f_call.getlength("Incoming Call")) / 2, 0), "Incoming Call", font=f_call, fill=INK); d.text(((SW - f_ns.getlength("Local number")) / 2, PW * 0.11), "Local number", font=f_ns, fill=MUTED)
            put(cv, hd, sx, sy + PW * 0.98, a); by = sy + SH_ - BTN_R.height - PW * 0.16
            put(cv, BTN_R, sx + SW * 0.25 - BTN_R.width / 2, by, a); put(cv, BTN_G, sx + SW * 0.75 - BTN_G.width / 2, by, a, 1 + 0.06 * math.sin(ts * 9))
        elif sc == "missed":
            flip = VO[k] * 0.52; m = inout((tt - flip) / 0.5)
            if m < 1: clock(cv, sx, sy + PW * 0.17, "7:41", "Thursday evening", cin * (1 - m))
            if m > 0: clock(cv, sx, sy + PW * 0.17, "6:58", "Friday morning", a * m)
            p = expo((tt - 0.15) / 0.5); put(cv, MISSED, sx + 14, ny - 24 * (1 - p), a * p)
        elif sc == "pile":
            clock(cv, sx, sy + PW * 0.17, "10:52", "Still working", cin)
            for i, sp in enumerate(PILE_S):
                p = expo((tt - PILE_AT[i]) / 0.5)
                if tt >= PILE_AT[i]: put(cv, sp, sx + 14, ny + i * (NH + 12) - 24 * (1 - p), a * p)
        elif sc == "morning":
            clock(cv, sx, sy + PW * 0.17, "6:30", "Friday morning", a)
            for i, sp in enumerate(MORN_S):
                p = expo((tt - MORN_AT[i]) / 0.5)
                if tt >= MORN_AT[i]: put(cv, sp, sx + 14, ny + i * (NH + 12) - 24 * (1 - p), a * p)

    # ----- product screens on a card -----
    f_chip = font("heading", 40 if V else 36); CARDS = {}
    for name, s in SHOTS.items():
        im = SRC[name].crop(s["crop"][fmt]); bw, bh = BOX[2] - BOX[0], BOX[3] - BOX[1]; z = min(bw / im.width, bh / im.height)
        im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS).convert("RGBA"); im.putalpha(rr(im.width, im.height, 22, (255, 255, 255, 255)).getchannel("A"))
        CARDS[name] = (im, shadow(im.width, im.height, 22, 34, 170))
    def chip(text):
        text = heading(text); tw = round(f_chip.getlength(text)); h = round(f_chip.size * 2.1); dd = round(h * 0.56)
        im = rr(tw + dd + h + 18, h, h // 2, ACCENT + (255,)); im.alpha_composite(check(dd, ACCENT, AINK), ((h - dd) // 2 + 4, (h - dd) // 2))
        ImageDraw.Draw(im).text((h + 8, h / 2), text, font=f_chip, fill=AINK, anchor="lm"); return im
    CHIPS = {k: chip(l["chip"]) for k, l in enumerate(LINES) if l.get("chip")}; CSH = {k: shadow(c.width, c.height, c.height // 2, 14, 150) for k, c in CHIPS.items()}
    def shot(cv, k, tt, rem):
        im, sh = CARDS[LINES[k]["shot"]]; p = expo(tt / 0.7); a = p * (1 if rem > 0.18 else max(0, rem / 0.18))
        x = BOX[0] + (BOX[2] - BOX[0] - im.width) / 2 + 90 * (1 - p); y = BOX[1] + (BOX[3] - BOX[1] - im.height) / 2 - 10 * inout(tt / max(1.0, SC[k + 1] - SC[k]))
        put(cv, sh, x - 68, y - 48, a); put(cv, im, x, y, a)
        ct = tt - (0.18 + VO[k] * CHIP_F)
        if ct >= 0:
            c = CHIPS[k]; q = expo(ct / 0.4); cx = x + 34 if not V else x + (im.width - c.width) / 2; cy = y + im.height - c.height * 0.5
            put(cv, CSH[k], cx - 28, cy - 18, a * q, 0.6 + 0.4 * q); put(cv, c, cx, cy, a * q, 0.6 + 0.4 * q)

    # ----- call to action -----
    big = logo_h(150 if V else 124); f_btn = font("heading", 50 if V else 44); f_url = font("label", 34 if V else 30)
    bt = heading(LINES[CTA]["button"]); bw_ = round(f_btn.getlength(bt)) + 150; bh_ = round(f_btn.size * 2.3)
    BTN = rr(bw_, bh_, bh_ // 2, ACCENT + (255,)); d = ImageDraw.Draw(BTN); d.text((bw_ / 2 - 20, bh_ / 2), bt, font=f_btn, fill=AINK, anchor="mm")
    ax = bw_ / 2 - 20 + f_btn.getlength(bt) / 2 + 22; d.line([(ax, bh_ / 2), (ax + 30, bh_ / 2)], fill=AINK, width=5); d.line([(ax + 18, bh_ / 2 - 12), (ax + 30, bh_ / 2), (ax + 18, bh_ / 2 + 12)], fill=AINK, width=5, joint="curve")
    CTAH = head_sprite(LINES[CTA], center=True)
    def cta(cv, tt):
        cy = H * (0.36 if V else 0.3); p = expo(tt / 0.8); put(cv, big, (W - big.width) / 2, cy - big.height / 2 + 30 * (1 - p), p)
        p2 = expo((tt - 0.25) / 0.7); hy = cy + big.height / 2 + (80 if V else 56); put(cv, CTAH, (W - TW) / 2, hy + 26 * (1 - p2), p2)
        bt_ = tt - BTN_AT; by = hy + CTAH.height + (60 if V else 34)
        if bt_ >= 0:
            q = expo(bt_ / 0.45); put(cv, BTN, (W - bw_) / 2, by, q, 0.6 + 0.4 * q)
            if bt_ < 0.9:
                rad = bh_ * (0.6 + 1.5 * expo(bt_ / 0.9)); ring = Image.new("RGBA", (int(bw_ + rad), int(bh_ + rad)), (0, 0, 0, 0))
                ImageDraw.Draw(ring).rounded_rectangle((2, 2, ring.width - 3, ring.height - 3), ring.height // 2, outline=ACCENT + (int(150 * (1 - bt_ / 0.9)),), width=3)
                put(cv, ring, (W - ring.width) / 2, by + bh_ / 2 - ring.height / 2)
            u = LINES[CTA]["url"]; ui = Image.new("RGBA", (TW, 60), (0, 0, 0, 0)); ImageDraw.Draw(ui).text((TW / 2, 30), u, font=f_url, fill=MUTED, anchor="mm")
            put(cv, ui, (W - TW) / 2, by + bh_ + 26, expo((bt_ - 0.2) / 0.6))

    def frame(ts):
        k = max(j for j in range(N) if SC[j] <= ts); tt = ts - SC[k]; rem = SC[k + 1] - ts; l = LINES[k]; sc = l["scene"]
        bt = (ts - (SC[FIRST_SHOT] - 0.25)) / 0.9
        cv = NIGHT.copy() if bt <= 0 else DAY.copy() if bt >= 1 else Image.blend(NIGHT, DAY, inout(bt))
        if k >= FIRST_SHOT and sc != "cta": put(cv, small_logo, TX, 170 if V else 64, expo((ts - SC[FIRST_SHOT]) / 0.8) * (1 if k < CTA - 1 or rem > 0.18 else rem / 0.18))
        if sc in ("ring", "missed", "pile", "morning"): phone(cv, k, tt, rem, ts)
        if sc == "shot": shot(cv, k, tt, rem)
        if sc == "cta": cta(cv, tt)
        elif sc == "morning":
            if tt < HEAD2_AT + 0.2: draw_head(cv, HEADS[k], tt, rem=HEAD2_AT + 0.2 - tt)
            if tt >= HEAD2_AT + 0.1: draw_head(cv, HEAD2, tt - HEAD2_AT - 0.1, rem=rem)
        else: draw_head(cv, HEADS[k], tt, rem=rem)
        if ts < 0.4: cv = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), cv, inout(ts / 0.4))
        if ts > END - 0.5: cv = Image.blend(cv, DAY, inout((ts - (END - 0.5)) / 0.5))
        return cv

    slug = CFG["slug"]
    if STILLS:
        os.makedirs(os.path.join(AD, "stills"), exist_ok=True)
        marks = [(f"{k:02d}_{LINES[k]['scene']}", SC[k] + (SC[k + 1] - SC[k]) * 0.85) for k in range(N)] + [("00b_ring_buzz", 0.6), ("07b_morning_head1", SC[MORNING] + 2.4)]
        for nm, ts in marks: frame(min(ts, END - 0.7)).convert("RGB").save(os.path.join(AD, "stills", f"{fmt}_{nm}.png"))
        print("stills", fmt); return
    os.makedirs(os.path.join(AD, "output"), exist_ok=True); out = os.path.join(AD, "output", f"{slug}_{fmt}.mp4"); silent = out + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for i in range(int(END * FPS)): enc.stdin.write(frame(i / FPS).convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", AUDIO, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(silent); print("wrote", out)

# ---------- audio: voice, a sound on every beat, a low night tone that gives way to the music at "Now picture this" ----------
SR = 48000
def load(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", f, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)
mix = np.zeros((int(END * SR) + 2 * SR, 2), np.float32)
def place(a, t, g): i = max(0, int(t * SR)); a = a[: len(mix) - i] * 10 ** (g / 20); mix[i:i + len(a)] += a
def buzz():                                                   # house synth: a phone vibrating on a table, 1.0 s
    t = np.arange(SR) / SR; a = np.tanh(3 * np.sin(2 * np.pi * 152 * t)) * (0.55 + 0.45 * np.sin(2 * np.pi * 27 * t)) + 0.25 * np.sin(2 * np.pi * 304 * t)
    a *= np.clip(t / 0.03, 0, 1) * np.clip((1.0 - t) / 0.08, 0, 1); a = np.convolve(a, np.ones(24) / 24, "same"); return np.stack([a, a], 1).astype(np.float32) * 0.25
def drone(d):                                                 # house synth: a low uneasy tone under the night scenes
    t = np.arange(int(d * SR)) / SR; a = np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t + 0.6 * np.sin(2 * np.pi * 0.21 * t)) + 0.3 * np.sin(2 * np.pi * 110.7 * t)
    a *= np.clip(t / 1.2, 0, 1) * np.clip((d - t) / 1.0, 0, 1) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * t)); return np.stack([a, a], 1).astype(np.float32) * 0.1
AUDIO = None
if not STILLS:
    for k in range(N):
        a = load(os.path.join(AD, "vo", f"line{k}.mp3")); a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 0.1; place(a, VS[k], 0)
    SFX = {n: os.path.join(STD, "sfx", n + (".ogg" if n == "click" else ".wav")) for n in STY["sfx_db"]}; cache = {}
    def cue(t, name, g):
        if name not in cache: a = load(SFX[name]); cache[name] = a / (np.abs(a).max() + 1e-9) * 0.25
        place(cache[name], t, g)
    bz = buzz()
    for r0 in RINGS: place(bz, r0, -7)
    place(drone(SC[FIRST_SHOT] + 0.4), 0, -9)
    cue(SC[1] + 0.15, "zoom_out", -13); cue(SC[1] + 0.2, "text_in", -15); cue(SC[1] + VO[1] * 0.52, "step_whoosh", -18)
    for i, t0 in enumerate(PILE_AT): cue(SC[PILE] + t0, "text_in", -14); cue(SC[PILE] + t0, "badge_pop", -19)
    cue(SC[FIRST_SHOT] - 0.3, "intro_swell", -9)
    for k, l in enumerate(LINES):
        if l["scene"] == "shot":
            cue(SC[k] - 0.1, "step_whoosh", -13); cue(SC[k] + 0.12, "text_in", -19); c0 = SC[k] + 0.18 + VO[k] * CHIP_F; cue(c0, "badge_pop", -13); cue(c0 + 0.02, "click", -10)
    cue(SC[MORNING] - 0.1, "step_whoosh", -13)
    for i, t0 in enumerate(MORN_AT): cue(SC[MORNING] + t0, "badge_pop", -15)
    cue(SC[MORNING] + MORN_AT[-1] + 0.1, "done_chime", -13); cue(SC[MORNING] + HEAD2_AT + 0.1, "logo_hit", -12); cue(SC[MORNING] + HEAD2_AT + 0.1, "text_in", -18)
    cue(SC[CTA] - 0.1, "step_whoosh", -13); cue(SC[CTA] + 0.05, "logo_hit", -11); cue(SC[CTA] + 0.3, "text_in", -19)
    cue(SC[CTA] + BTN_AT, "click", -8); cue(SC[CTA] + BTN_AT + 0.03, "done_chime", -10)
    mus = os.path.join(STD, "music", CFG.get("music", "discover.mp3"))
    if os.path.exists(mus):
        m0 = SC[FIRST_SHOT] - 0.3; bed = load(mus); bed = bed[: len(mix) - int(m0 * SR)]; bed = bed / (np.sqrt(np.mean(bed ** 2)) + 1e-9) * 0.1; idx = np.arange(len(bed))
        env = np.clip(idx / (1.0 * SR), 0, 1) * np.clip(((END - m0) * SR - idx) / (1.4 * SR), 0, 1); mix[int(m0 * SR): int(m0 * SR) + len(bed)] += bed * 10 ** (-15 / 20) * env[:, None]
    else: print("music file missing (run standard/fetch_assets.sh): rendering without music")
    os.makedirs(os.path.join(AD, "output"), exist_ok=True); AUDIO = os.path.join(AD, "output", "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"loudnorm=I={STY["lufs"]}:TP=-2.5", "-ar", str(SR), AUDIO], input=mix[: int(END * SR)].tobytes(), check=True)
for f in (["16x9", "9x16"] if FMT == "both" else [FMT]): render(f)
if AUDIO: os.remove(AUDIO); json.dump(dict(voice=VS, scenes=SC, end=END), open(os.path.join(AD, "output", "timeline.json"), "w"), indent=1)
