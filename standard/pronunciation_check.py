#!/usr/bin/env python3
"""Heteronym check for any voiceover script. Run it BEFORE the TTS render and again AFTER. Standard library only.

A heteronym is a word spelled one way and said two ways by meaning: "to live" (rhymes with give) and "a live show" (rhymes with five).
TTS engines guess, and they guess wrong. Why this exists: on 2026-12-07 a delivered video said "unable to truly live their lives"
with the first "live" rhyming with five. See the first row of pronunciation.csv.

  before:  python3 pronunciation_check.py script.json            # or .md / .txt; exits 1 while any flagged word is unresolved
  after:   python3 pronunciation_check.py script.json --timings vo/timings.json --vo vo --clips vo/check

A flagged word is resolved in one of two ways:
  1. forced in the script with the engine's control, written inline as [live](/lˈɪv/) (word, then the phonemes or respelling), or
  2. confirmed: you looked at what the engine will say for THIS sentence and it is right. Record it in <script>.heteronyms.json as
     {"<word> @ <previous word> <word> <next word>": "what it says and why that is right"} (the tool prints the exact key).
JSON scripts: every string under say / text / line / lines / narration / voiceover / vo / script is read, with the sibling "id" if any.
--timings takes {"<id>": {"words": [["word", start_seconds], ...]}} (word timestamps from Whisper); with --vo and --clips it cuts a
2 second WAV around each flagged word (needs ffmpeg) so a person can listen to exactly those moments.
The dictionary (pronunciation.csv beside this file, or in docs/, or --dict) adds its own words to the list. Grow it at every mistake.
"""
import csv, json, os, re, subprocess, sys
HETERONYMS = set("""live lives read reads lead leads close closes tear tears wind winds wound record records present presents minute minutes
use uses used bow bows desert deserts object objects content contents refuse project projects produce permit permits separate estimate estimates
does dove row rows sow sewer bass invalid resume polish august number excuse house abuse conduct conflict contract contracts contest
convert convict decrease increase insert insult address addresses advocate alternate associate deliberate duplicate elaborate graduate
moderate perfect rebel subject suspect survey transfer transport update upset import export progress protest recall refund reject
research compound combine console digest discount entrance incline intimate lima mobile moped number putting recreation sake
attribute appropriate approximate articulate coordinate delegate intimate aged blessed learned wicked beloved cursed dogged crooked
affect complex compact extract impact frequent patent primer route either neither data caramel""".split())
KEYS = {"say", "text", "line", "lines", "narration", "voiceover", "vo", "script"}
MARK = re.compile(r"\[([^\]]+)\]\(/([^/]+)/\)")
arg = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
here = os.path.dirname(os.path.abspath(__file__))
DICT = arg("--dict") or next((p for p in (os.path.join(here, "pronunciation.csv"), os.path.join(here, "..", "docs", "pronunciation.csv"),
                                          os.path.join(here, "..", "knowledge", "pronunciation.csv"), os.path.join(here, "..", "reference", "pronunciation.csv")) if os.path.exists(p)), None)
known = {}
if DICT:
    for r in csv.DictReader(open(DICT, encoding="utf-8")): known.setdefault(r["word"].lower(), []).append(r)
words_to_flag = HETERONYMS | set(known)

def lines_of(path):
    if path.endswith(".json"):
        out = []
        def walk(o, sid=None):
            if isinstance(o, dict):
                sid = o.get("id", sid)
                for k, v in o.items():
                    if k in KEYS and isinstance(v, str): out.append((str(sid or k), v))
                    elif k in KEYS and isinstance(v, list) and all(isinstance(x, str) for x in v): out.extend((f"{sid or k}[{i}]", x) for i, x in enumerate(v))
                    else: walk(v, sid)
            elif isinstance(o, list):
                for x in o: walk(x, sid)
        walk(json.load(open(path, encoding="utf-8"))); return out
    return [(f"line {i + 1}", l) for i, l in enumerate(open(path, encoding="utf-8").read().splitlines()) if l.strip()]

files = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and not sys.argv[i - 1].startswith("--")]
if not files: sys.exit(__doc__)
TIM = json.load(open(arg("--timings"))) if arg("--timings") else None; VO, CLIPS = arg("--vo"), arg("--clips"); open_n = 0
for path in files:
    okp = path + ".heteronyms.json"; ok = json.load(open(okp, encoding="utf-8")) if os.path.exists(okp) else {}
    for sid, text in lines_of(path):
        forced = {}                                            # token index -> phonemes, for words written as [word](/phonemes/)
        toks = []
        for m in re.finditer(r"\[([^\]]+)\]\(/([^/]+)/\)|[A-Za-z][A-Za-z']*", text):
            if m.group(1): forced[len(toks)] = m.group(2); toks.append(m.group(1))
            else: toks.append(m.group(0))
        seen = {}
        for i, w in enumerate(toks):
            lw = w.lower(); nth = seen[lw] = seen.get(lw, -1) + 1
            if lw not in words_to_flag: continue
            key = f"{lw} @ {' '.join(t.lower() for t in toks[max(0, i - 1): i + 2])}"; ctx = " ".join(toks[max(0, i - 4): i + 5])
            state = f"FORCED /{forced[i]}/" if i in forced else f"CONFIRMED ({ok[key]})" if key in ok else "OPEN"
            open_n += state == "OPEN"; where = ""
            if TIM and sid in TIM:
                hits = [t for x, t in TIM[sid]["words"] if x == re.sub(r"[^a-z0-9']", "", lw)]
                if len(hits) > nth:
                    where = f"  at {hits[nth]:.2f} s in {sid}"
                    if VO and CLIPS:
                        os.makedirs(CLIPS, exist_ok=True); dst = os.path.join(CLIPS, f"{sid}_{lw}_{nth}.wav")
                        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0, hits[nth] - 0.8)), "-t", "2", "-i", os.path.join(VO, sid + ".wav"), dst], check=True); where += f"  clip {dst}"
                else: where = "  NOT FOUND in the transcript: listen to this line"
            print(f"{state:<10} {os.path.basename(path)} {sid}: \"{w}\" in \"...{ctx}...\"{where}")
            if state == "OPEN":
                for r in known.get(lw, []): print(f"             dictionary: {r['meaning']} = {r['ipa']}  kokoro {r['kokoro']}  respell {r['respell']}")
                print(f"             to confirm instead, add to {os.path.basename(okp)}: \"{key}\": \"<what the engine says here and why it is right>\"")
print(f"{open_n} unresolved" if open_n else "all flagged words are forced or confirmed" + (". Now listen to each clip." if CLIPS else ""))
sys.exit(1 if open_n else 0)
