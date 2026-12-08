#!/usr/bin/env python3
"""Voice every scene of a long-form course, one sentence at a time, so the renderer knows when each sentence starts.

usage:  python3 standard/course_voice.py courses/<name> [--engine kokoro|elevenlabs] [--only <scene id>] [--force]

Reads courses/<name>/course.json (scene "say" lines, course "voice" and "say_as"). Writes courses/<name>/vo/<scene>.wav (48 kHz mono)
and vo/<scene>.json {"dur": s, "sents": [[start, end, "text"], ...]}. A scene is skipped when its text and voice are unchanged.

Pronunciation (STANDARD.md, "Pronunciation and heteronym check"): run standard/pronunciation_check.py on course.json first.
  [read](/ɹˈɛd/)  forces a word's phonemes (Kokoro) or its respelling from pronunciation.csv (ElevenLabs).
  say_as           {"SHVR": "Shiver"} speaks a word another way while the screen keeps the real spelling.
Engines:
  kokoro      local Kokoro-82M (kokoro-onnx). Models from $KOKORO_DIR (kokoro-v1.0.onnx, voices-v1.0.bin). A scratch voice for drafts.
  elevenlabs  the house voice (style.json "voice", Brian). Needs ELEVENLABS_API_KEY or the session proxy. Paid plan before anything runs.
"""
import csv, hashlib, json, os, re, subprocess, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); COURSE = sys.argv[1].rstrip("/")
arg = lambda n, d=None: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
CFG = json.load(open(os.path.join(COURSE, "course.json"))); STY = json.load(open(os.path.join(HERE, "style.json")))
ENGINE = arg("--engine", CFG.get("voice", {}).get("engine", "kokoro")); ONLY = arg("--only"); FORCE = "--force" in sys.argv
SR = 48000; VO = os.path.join(COURSE, "vo"); os.makedirs(VO, exist_ok=True)
MARK = re.compile(r"\[([^\]]+)\]\(/([^/]+)/\)")
RESPELL = {r["ipa"].strip("/"): r["respell"] for r in csv.DictReader(open(os.path.join(HERE, "pronunciation.csv"), encoding="utf-8"))}

def plain(t): return MARK.sub(lambda m: m.group(1), t)
def say_as(t):
    for a, b in CFG.get("say_as", {}).items(): t = re.sub(rf"(?<![\w\[]){re.escape(a)}(?![\w\]])", b, t)
    return t
def sentences(t):
    out, cur = [], ""
    for part in re.split(r"(?<=[.!?])\s+", t.strip()):
        cur = (cur + " " + part).strip()
        if cur.count("[") == cur.count("]"): out.append(cur); cur = ""
    return out + ([cur] if cur else [])
def gap_after(s):                                              # breathing room between sentences
    return 0.42 if s.endswith(("?", "!")) else 0.34 if len(s) > 40 else 0.26
def trim(a, pad=0.03):
    i = np.flatnonzero(np.abs(a) > 0.004)
    return a if len(i) == 0 else a[max(0, i[0] - int(pad * SR)): min(len(a), i[-1] + int(0.12 * SR))]
def to48(data, rate):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(rate), "-ac", "1", "-i", "-", "-ar", str(SR), "-f", "f32le", "-"],
                       input=np.asarray(data, np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

if ENGINE == "kokoro":
    from kokoro_onnx import Kokoro
    KD = os.environ.get("KOKORO_DIR", "/home/user/subconscious-program/models")
    K = Kokoro(os.path.join(KD, "kokoro-v1.0.onnx"), os.path.join(KD, "voices-v1.0.bin"))
    VOICE, SPEED = CFG["voice"].get("kokoro_voice", "am_michael"), CFG["voice"].get("speed", 1.0)
    def forced_phonemes(text):
        ph = K.tokenizer.phonemize(plain(text), "en-us"); orig = ph.split(" ")
        for m in MARK.finditer(text):
            before = plain(text[:m.start()]) + m.group(1); strip = lambda w: w.strip(".,;:!?\"")
            pre = [strip(w) for w in K.tokenizer.phonemize(before, "en-us").split()]; wrong = pre[-1]; n = pre.count(wrong)
            toks = ph.split(" "); hits = [i for i, w in enumerate(orig) if strip(w) == wrong]
            assert len(hits) >= n, (m.group(1), wrong, ph); i = hits[n - 1]; toks[i] = toks[i].replace(wrong, m.group(2)); ph = " ".join(toks)
            print(f"   forced {m.group(1)}: {wrong} -> {m.group(2)}")
        return ph
    def speak(s):
        s = say_as(s)
        if MARK.search(s): a, rate = K.create(forced_phonemes(s), voice=VOICE, speed=SPEED, lang="en-us", is_phonemes=True)
        else: a, rate = K.create(s, voice=VOICE, speed=SPEED, lang="en-us")
        return to48(a, rate)
    VKEY = f"kokoro:{VOICE}:{SPEED}"
else:
    import urllib.request
    V = STY["voice"]; VKEY = f"elevenlabs:{V['voice_id']}:{V['model_id']}"
    def speak(s):
        s = MARK.sub(lambda m: RESPELL.get(m.group(2), m.group(1)), say_as(s))
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{V['voice_id']}?output_format=mp3_44100_128",
                                     data=json.dumps({"text": s, "model_id": V["model_id"], "voice_settings": V["settings"]}).encode(),
                                     headers={"Content-Type": "application/json", "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy")})
        mp3 = urllib.request.urlopen(req, timeout=120).read()
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], input=mp3, capture_output=True, check=True)
        return np.frombuffer(p.stdout, np.float32)

for ch in CFG["chapters"]:
    for sc in ch["scenes"]:
        if not sc.get("say") or (ONLY and sc["id"] != ONLY): continue
        wav, meta = os.path.join(VO, sc["id"] + ".wav"), os.path.join(VO, sc["id"] + ".json")
        key = hashlib.sha1((VKEY + json.dumps(CFG.get("say_as")) + sc["say"]).encode()).hexdigest()
        if not FORCE and os.path.exists(wav) and os.path.exists(meta) and json.load(open(meta)).get("key") == key: continue
        print(sc["id"]); parts, sents, t = [], [], 0.0
        for s in sentences(sc["say"]):
            a = trim(speak(s)); g = gap_after(s); sents.append([round(t, 3), round(t + len(a) / SR, 3), plain(s)])
            parts += [a, np.zeros(int(g * SR), np.float32)]; t += len(a) / SR + g
        a = np.concatenate(parts[:-1]); a = a / (np.abs(a).max() + 1e-9) * 0.89
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", wav], input=a.astype(np.float32).tobytes(), check=True)
        json.dump({"key": key, "engine": VKEY, "dur": round(len(a) / SR, 3), "sents": sents}, open(meta, "w"), indent=1)
print("voice done:", VO)
