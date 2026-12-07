#!/usr/bin/env python3
"""Narration for an ad: ads/<name>/vo/lineK.mp3, one per entry in ad.json "lines" ("say"), in the house voice (standard/style.json).
usage: python3 ads/make_voice.py ads/<name> [--only 7] [--dry]
Each line is sent with the lines before and after it so the read flows across cuts. --dry prints the character count and the plan's
remaining characters without spending any. Key: ELEVENLABS_API_KEY; in a Claude Code cloud session the proxy adds it, so any value works.
Write "say" the way it is spoken: "seven forty", and SHVR as ad.json "say_name_as" (check that with Jason). No em dashes."""
import json, os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); AD = sys.argv[1].rstrip("/")
cfg = json.load(open(os.path.join(AD, "ad.json"))); v = json.load(open(os.path.join(HERE, "..", "standard", "style.json")))["voice"]
L = [l["say"] for l in cfg["lines"]]; only = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None
H = {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "set-by-proxy"), "Content-Type": "application/json"}
need = sum(len(t) for k, t in enumerate(L) if only in (None, k))
sub = json.load(urllib.request.urlopen(urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers=H), timeout=60))
left = sub["character_limit"] - sub["character_count"]; print(f"{need} characters needed, {left} left on the {sub['tier']} plan")
if sub["tier"] == "free": print("NOTE: the free plan is not licensed for commercial use. Upgrade and re-voice before an ad runs.")
if "--dry" in sys.argv: sys.exit(0)
assert need <= left, "not enough characters left this cycle"
os.makedirs(os.path.join(AD, "vo"), exist_ok=True)
for k, t in enumerate(L):
    if only is not None and k != only: continue
    assert "\u2014" not in t, f"em dash in line {k}"
    body = {"text": t, "model_id": v["model_id"], "voice_settings": v["settings"], "previous_text": " ".join(L[:k])[-300:], "next_text": " ".join(L[k + 1:])[:300]}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}?output_format=mp3_44100_128", data=json.dumps(body).encode(), headers=H)
    open(os.path.join(AD, "vo", f"line{k}.mp3"), "wb").write(urllib.request.urlopen(req, timeout=120).read()); print("line", k, "ok")
