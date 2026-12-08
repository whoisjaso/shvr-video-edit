#!/usr/bin/env python3
"""House-synth sound cues for the long-form SOP courses (owned originals, made in code, no samples). usage: python3 standard/synth_cues.py

warn_tone       soft, low, two falling tones. A caution, never an alarm.
type_soft       a short run of quiet keystrokes, for text typing on screen.
clock_tick_bed  a muted tick each second, 12 s, loops cleanly. Only under the noon to 6 PM clock.
Writes 48 kHz stereo WAVs to standard/sfx/. Levels live in style.json sfx_db.
"""
import os, wave, numpy as np
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); rng = np.random.default_rng(7)
def t(d): return np.arange(int(d * SR)) / SR
def env(n, a, r):                                             # attack / release in seconds, sine-shaped
    e = np.ones(n); ia, ir = int(a * SR), int(r * SR)
    e[:ia] = np.sin(np.linspace(0, np.pi / 2, ia)) ** 2; e[-ir:] = np.cos(np.linspace(0, np.pi / 2, ir)) ** 2; return e
def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y
def save(name, x, width=0.0):
    x = x / (np.abs(x).max() + 1e-9) * 0.7; d = int(0.0006 * SR)
    st = np.stack([x, np.concatenate([np.zeros(d), x[:-d]]) * (1 - width) + x * width], 1) if width else np.stack([x, x], 1)
    with wave.open(os.path.join(HERE, "sfx", name + ".wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print("wrote", name)

# warn_tone: two soft sine-and-octave tones, D4 then A3, each with a gentle bloom, a little room
out = np.zeros(int(1.5 * SR))
for start, f in ((0.0, 293.66), (0.34, 220.0)):
    tt = t(0.9); tone = (np.sin(2 * np.pi * f * tt) + 0.28 * np.sin(4 * np.pi * f * tt) + 0.08 * np.sin(6 * np.pi * f * tt)) * env(len(tt), 0.025, 0.75) * np.exp(-tt * 2.2)
    i = int(start * SR); out[i:i + len(tone)] += tone * (1.0 if start == 0 else 0.85)
room = np.convolve(out, np.exp(-np.arange(int(0.35 * SR)) / (0.08 * SR)) * rng.normal(0, 1, int(0.35 * SR)) * 0.02, "full")[: len(out)]
save("warn_tone", out + room, 0.5)

# type_soft: 7 keystrokes, irregular spacing, each a filtered tick and a softer key-up
out = np.zeros(int(1.0 * SR)); tt = 0.02
for k in range(7):
    n = int(0.03 * SR); click = rng.normal(0, 1, n) * np.exp(-np.arange(n) / (0.004 * SR))
    click = lowpass(click, 2600 + rng.uniform(-400, 400)) * rng.uniform(0.6, 1.0); i = int(tt * SR); out[i:i + n] += click
    j = i + int(rng.uniform(0.05, 0.08) * SR); out[j:j + n] += click * 0.35; tt += rng.uniform(0.09, 0.15)
save("type_soft", out)

# clock_tick_bed: 12 ticks, one per second, alternating pitch (tick, tock), muffled
out = np.zeros(int(12 * SR))
for k in range(12):
    n = int(0.05 * SR); f = 1900 if k % 2 == 0 else 1600; tt_ = np.arange(n) / SR
    tick = (np.sin(2 * np.pi * f * tt_) * 0.6 + lowpass(rng.normal(0, 1, n), 3000)) * np.exp(-tt_ / 0.006)
    out[int((k + 0.02) * SR):int((k + 0.02) * SR) + n] += lowpass(tick, 4200)
save("clock_tick_bed", out)
