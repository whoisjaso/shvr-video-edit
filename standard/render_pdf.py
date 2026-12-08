#!/usr/bin/env python3
"""Make the printable step-by-step guide (PDF) for a tutorial, in any brand kit. Same screens, words and blur as the video.

usage:  python3 standard/render_pdf.py tutorials/<topic> [--brand <slug>] [--per-page 1|2]

Writes tutorials/<topic>/output/<slug>[_<brand>].pdf (US Letter, portrait): a cover in the brand's colours (logo, title, N steps),
then the steps on white pages (printer-friendly: brand type, accent badges, the screenshot with the highlight recoloured), and the
done block. Text is real text (searchable, sharp at any zoom), set in the kit's fonts. Chromium prints it (Playwright).
Rules: STANDARD.md section 9. Nothing goes to a franchise owner until Jason has seen it, same as the video.
"""
import base64, html, io, json, os, subprocess, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tutorial_lib as L

TUT = sys.argv[1].rstrip("/"); BR = sys.argv[sys.argv.index("--brand") + 1] if "--brand" in sys.argv else None
PER = int(sys.argv[sys.argv.index("--per-page") + 1]) if "--per-page" in sys.argv else 2
CFG, STY, KIT, OWN, KDIR, TH = L.load(TUT, BR)
C = {k: "rgb(%d,%d,%d)" % tuple(v) for k, v in TH["colors"].items()}
DARK = TH["mode"] == "dark"
# printed pages are white; on dark kits the "ink" for print is the kit's darkest colour and highlights use the mark colour
PINK = C["bg_bottom"] if DARK else C["ink"]; PMUTED = "rgb(88,98,108)" if DARK else C["muted"]
WEIGHTS = {"Thin": 100, "ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900, None: 400}
FD = os.path.join(L.HERE, "fonts")

def uri(im, fmt="PNG", q=None):
    b = io.BytesIO(); im.save(b, fmt, **({"quality": q} if q else {})); return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()
def logo(h_px, tint=None):
    im = Image.open(os.path.join(KDIR, TH["logo"])).convert("RGBA"); im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    tint = tint or TH.get("logo_tint")
    if tint: im = Image.merge("RGBA", [Image.new("L", im.size, c) for c in tint] + [im.getchannel("A")])
    return im.resize((max(1, round(im.width * h_px / im.height)), h_px), Image.LANCZOS)
def esc(t): return html.escape(t)

# fonts: each role gets its own family name so variable weights resolve correctly
faces, fam = [], {}
for role, (f, w) in TH["fonts"].items():
    name = f"k_{role}"; fam[role] = (name, WEIGHTS[w])
    faces.append(f"@font-face{{font-family:'{name}';src:url('file://{FD}/{f}');font-weight:100 900;}}")

frames = L.prepare_frames(TUT, CFG, TH, save_blurred=True); n = len(CFG["steps"])
LS = TH.get("logo_scale", 1.0)
cover_logo = uri(logo(int(150 * LS)))
dark_tint = list(TH["colors"]["bg_bottom"]) if DARK else None
foot_logo = uri(logo(int(44 * LS), dark_tint))
shvr_mark = uri(Image.open(os.path.join(L.ROOT, "brand", "shvr", "logo_white_600.png")).convert("RGBA").resize((236, 60), Image.LANCZOS)) if TH.get("show_shvr") else None

title = L.heading(CFG["title"]); words = title.rsplit(" ", 1)
title_html = (esc(words[0]) + f" <span class=acc>{esc(words[1])}</span>") if TH.get("accent_last_word") and len(words) == 2 else esc(title)
tl = os.path.join(TUT, "output", f"timeline_{KIT}.json"); mins = None
if os.path.exists(tl): mins = json.load(open(tl))["end"]
length = f"about {round(mins / 60) if mins and mins >= 90 else 1} minute{'s' if mins and mins >= 90 else ''}" if mins else None

def step_html(k):
    s = CFG["steps"][k]; im = frames[k]; x0, y0, x1, y1 = s["body"]; crop = im.crop((x0, y0, x1, y1))
    return f'''<section class=step><div class=head><div class=badge>{k + 1}</div><div><h2>{esc(L.heading(s["title"]))}</h2>
<p class=detail>{esc(s["text"])}</p></div></div><figure><img src="{uri(crop, "JPEG", 92)}"></figure></section>'''

pages = []; chunks = [list(range(i, min(n, i + PER))) for i in range(0, n, PER)]
done = f'''<section class=done><div class=check><svg viewBox="0 0 24 24"><path d="M6 12.5l4 4 8-9" fill=none stroke="currentColor" stroke-width="2.6" stroke-linecap=round stroke-linejoin=round/></svg></div>
<div><h2>{esc(L.heading(CFG["outro"]["title"]))}</h2><p class=detail>{esc(CFG["outro"]["line"])}</p></div></section>'''
total = 1 + len(chunks) + (0 if len(chunks[-1]) < PER else 1)
for i, ch in enumerate(chunks):
    body = "".join(step_html(k) for k in ch) + (done if i == len(chunks) - 1 and len(ch) < PER else "")
    pages.append((body, i + 2))
if len(chunks[-1]) == PER: pages.append((done, total))
def footer(p): return f'<footer><img src="{foot_logo}"><span>{esc(title)}</span><span class=pg>Page {p} of {total}</span></footer>'

doc = f'''<!doctype html><html><head><meta charset=utf-8><style>
{"".join(faces)}
@page {{ size: Letter; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; padding: 0 }}
html, body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact }}
body {{ font-family: '{fam["body"][0]}'; font-weight: {fam["body"][1]}; color: {PINK} }}
.page {{ width: 8.5in; height: 11in; position: relative; overflow: hidden; page-break-after: always; background: #fff; padding: 0.6in 0.65in 0.9in }}
.cover {{ background: radial-gradient(ellipse 120% 70% at 50% -10%, {C["glow"]} 0%, transparent 70%), linear-gradient({C["bg_top"]}, {C["bg_bottom"]});
  color: {C["ink"]}; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 1in }}
.cover .logo {{ height: {int(150 * LS) / 150 * 0.95:.2f}in; margin-bottom: 0.55in }}
.cover h1 {{ font-family: '{fam["hero"][0]}'; font-weight: {fam["hero"][1]}; font-size: 46pt; line-height: 1.08; letter-spacing: -0.01em }}
.acc {{ color: {C["accent"]} }}
.cover .sub {{ margin-top: 0.22in; font-size: 16pt; color: {C["muted"]} }}
.cover .meta {{ margin-top: 0.5in; display: flex; gap: 0.12in; justify-content: center }}
.pill {{ font-family: '{fam["label"][0]}'; font-weight: {fam["label"][1]}; font-size: 10.5pt; padding: 0.07in 0.16in; border-radius: 99px; border: 1px solid {C["line"]}; color: {C["muted"]} }}
.cover .mark {{ position: absolute; bottom: 0.6in; left: 50%; transform: translateX(-50%); height: 0.16in; opacity: 0.55; {"filter: invert(1);" if not DARK else ""} }}
.step {{ margin-bottom: 0.32in }}
.head {{ display: flex; gap: 0.16in; align-items: flex-start; margin-bottom: 0.14in }}
.badge {{ flex: none; width: 0.42in; height: 0.42in; border-radius: 50%; background: {C["accent"]}; color: {C["accent_ink"]}; display: grid; place-items: center;
  font-family: '{fam["hero"][0]}'; font-weight: {fam["hero"][1]}; font-size: 15pt }}
h2 {{ font-family: '{fam["heading"][0]}'; font-weight: {fam["heading"][1]}; font-size: 17pt; line-height: 1.2; color: {PINK}; margin-top: 0.03in }}
.detail {{ font-size: 11pt; line-height: 1.45; color: {PMUTED}; margin-top: 0.04in }}
figure {{ border-radius: {min(TH.get("radius", 12), 14)}px; overflow: hidden; border: 1px solid rgb(222,226,230); box-shadow: 0 6px 18px rgba(0,0,0,.08) }}
figure img {{ display: block; width: 100%; max-height: {"3.55in" if PER == 2 else "7.6in"}; object-fit: contain; background: #f3f5f7 }}
.done {{ display: flex; gap: 0.16in; align-items: center; padding: 0.22in 0.25in; border-radius: 12px; background: rgb(246,248,249); border: 1px solid rgb(228,232,235) }}
.check {{ flex: none; width: 0.5in; height: 0.5in; border-radius: 50%; background: {C["accent"]}; color: {C["accent_ink"]}; display: grid; place-items: center }}
.check svg {{ width: 0.3in; height: 0.3in }}
footer {{ position: absolute; left: 0.65in; right: 0.65in; bottom: 0.4in; display: flex; align-items: center; gap: 0.14in; font-family: '{fam["label"][0]}';
  font-weight: {fam["label"][1]}; font-size: 9pt; color: {PMUTED}; border-top: 1px solid rgb(228,232,235); padding-top: 0.12in }}
footer img {{ height: 0.2in }} footer .pg {{ margin-left: auto }}
</style></head><body>
<div class="page cover"><img class=logo src="{cover_logo}"><h1>{title_html}</h1><div class=sub>{esc(CFG["subtitle"])}</div>
<div class=meta><span class=pill>{n} steps</span>{f"<span class=pill>{length} video</span>" if length else ""}<span class=pill>Keep it open next to SHVR</span></div>
{f'<img class=mark src="{shvr_mark}">' if shvr_mark else ""}</div>
{"".join(f'<div class=page>{b}{footer(p)}</div>' for b, p in pages)}
</body></html>'''

build = os.path.join(TUT, "pdf_build"); os.makedirs(build, exist_ok=True); os.makedirs(os.path.join(TUT, "output"), exist_ok=True)
page = os.path.join(build, f"guide_{KIT}.html"); open(page, "w").write(doc)
out = os.path.join(TUT, "output", f"{os.path.basename(TUT)}{'' if KIT == OWN else '_' + KIT}.pdf")
js = f'''const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{os.path.abspath(page)}'); await p.evaluate(() => document.fonts.ready);
  await p.pdf({{ path: {json.dumps(os.path.abspath(out))}, format: 'Letter', printBackground: true, preferCSSPageSize: true }});
  await b.close(); }})();'''
npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
subprocess.run(["node", "-e", js], check=True, env={**os.environ, "NODE_PATH": npm_root})
print("wrote", out, f"({total} pages)")
