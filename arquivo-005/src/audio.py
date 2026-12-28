#!/usr/bin/env python3
"""LOIRA DO BANHEIRO: sound and mix of both previews. python audio.py pov|cls [out.wav]
Everything but the voices and two CC0 door creaks is synthesised here, and played in a tiled room or a long corridor."""
import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edges  # noqa: E402
import shots  # noqa: E402
import tl  # noqa: E402
from audiolib import (LIB, SR, band, breath, clunk, click, cluster, db, decode, drip, echo, env, heartbeat, hum, level,  # noqa: E402
                      loop, lufs, norm, place, riser, sting, stereo, sub_hit, tink, voice_band)

rng = np.random.default_rng(1891)
ROOT = tl.ROOT


# ============================================================================ rooms
def _ir(t60, pre, dark, early, seed):
    r = np.random.default_rng(seed)
    n = int(t60 * 1.2 * SR)
    t = np.arange(n) / SR
    out = []
    for c in range(2):
        x = r.normal(0, 1, n).astype(np.float32)
        hi = band(x, 1500, 9000) * np.exp(-6.9 * t / (t60 * dark))
        lo = band(x, 150, 1500) * np.exp(-6.9 * t / t60)
        y = (lo + 0.8 * hi) * np.clip((t - pre) / 0.012, 0, 1)
        for k in range(early):
            i = int((pre + r.uniform(0.004, 0.05)) * SR)
            y[i] += r.choice([-1, 1]) * r.uniform(4, 9)
        out.append(y)
    y = np.stack(out, 1)
    return (y / np.sqrt((y ** 2).sum(0).mean())).astype(np.float32)


TILE, HALL = _ir(1.5, 0.006, 0.55, 9, 1), _ir(2.6, 0.018, 0.40, 6, 2)


def wet(x, ir=TILE, w=0.5):
    if x.ndim == 1:
        x = stereo(x)
    n = len(x) + len(ir)
    m = int(2 ** math.ceil(math.log2(n)))
    y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir[:, c], m), m)[:n] for c in (0, 1)], 1).astype(np.float32)
    y[: len(x)] += x / max(w, 1e-3)
    return y * w


# ============================================================================ things
def noise(n):
    return rng.normal(0, 1, n).astype(np.float32)


def door_knock(f=1.0):
    """Knuckles on a hollow laminate door."""
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for q, a, d in ((96, 1.0, 0.060), (171, 0.8, 0.042), (263, 0.55, 0.030), (418, 0.35, 0.020), (690, 0.2, 0.012)):
        x += (a * np.sin(2 * np.pi * q * f * t) * np.exp(-t / d)).astype(np.float32)
    x += band(noise(n), 700, 4200) * np.exp(-t / 0.0045) * 0.9
    r = band(noise(n), 1500, 6000) * np.exp(-((t - 0.03) / 0.02) ** 2) * 0.10            # the lock rattles
    return norm(x + r)


def flush(dur=5.0):
    """Valve click, the rush, the gargle, the pipe."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n)
    rush = band(x, 350, 6500) * env(n, [(0, 0), (0.05, 1), (0.9, 0.85), (2.2, 0.35), (3.4, 0.1), (dur, 0)])
    low = band(noise(n), 60, 420) * env(n, [(0, 0), (0.12, 1), (1.4, 1), (2.6, 0.45), (dur, 0)]) * 2.2
    f = 190 + 110 * np.interp(t, np.arange(0, dur + 0.1, 0.07), rng.random(int(dur / 0.07) + 3)[: len(np.arange(0, dur + 0.1, 0.07))])
    garg = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t + 3 * np.sin(2 * np.pi * 2.3 * t))) * env(n, [(0, 0), (1.3, 0), (2.0, 0.55), (3.0, 0.4), (dur, 0)])
    pipe = np.sin(2 * np.pi * 612 * t + 0.6 * np.sin(2 * np.pi * 5 * t)) * env(n, [(0, 0), (2.4, 0), (3.2, 0.05), (dur, 0)])
    out = norm(rush) * 0.8 + norm(low) * 0.7 + garg.astype(np.float32) * 0.5 + pipe.astype(np.float32)
    k = band(click(0.03), 600, 5000)
    out[: len(k)] += norm(k) * 0.7
    return norm(out)


def shoe(hard=1.0):
    """Leather heel, then sole, on hydraulic tile."""
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for t0, a, f in ((0.0, 1.0, 150 * rng.uniform(0.93, 1.07)), (0.075 * rng.uniform(0.9, 1.1), 0.45, 210)):
        q = np.maximum(t - t0, 0)
        on = t >= t0
        x += (a * on * (np.sin(2 * np.pi * f * q) * np.exp(-q / 0.018) + 0.5 * np.sin(2 * np.pi * f * 5.3 * q) * np.exp(-q / 0.005))).astype(np.float32)
        x += a * on * band(noise(n), 900, 5200) * np.exp(-q / 0.006) * 0.55 * hard
    x += band(noise(n), 2500, 8000) * env(n, [(0, 0), (0.05, 0.05), (0.12, 0.03), (0.2, 0)])
    return norm(x)


def bare():
    """A wet bare foot."""
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    return norm(band(noise(n), 180, 2600) * np.exp(-t / 0.018) + 0.3 * band(noise(n), 1200, 5000) * env(n, [(0, 0), (0.05, 0), (0.08, 0.5), (0.13, 0)]))


def bolt(dur):
    """The latch being turned from inside: slow metal scrape, stick-slip, then the clack."""
    n = int((dur + 0.5) * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    q = 0.05
    while q < dur * 0.93:
        i = int(q * SR)
        k = int(0.05 * SR)
        s = np.arange(k) / SR
        f = rng.uniform(1900, 3600)
        g = (np.sin(2 * np.pi * f * s) + 0.6 * np.sin(2 * np.pi * f * 1.48 * s)) * np.exp(-s / 0.008) + band(noise(k), 1500, 8000) * np.exp(-s / 0.006)
        x[i:i + k] += (g * rng.uniform(0.25, 0.6)).astype(np.float32)
        q += rng.uniform(0.03, 0.13)
    x += band(noise(n), 2200, 7000) * 0.12 * env(n, [(0, 0), (0.1, 1), (dur * 0.9, 1), (dur, 0), (dur + 0.5, 0)])
    i = int(dur * SR)
    s = np.maximum(t - dur, 0)
    on = t >= dur
    clk = on * (np.sin(2 * np.pi * 1240 * s) * np.exp(-s / 0.03) + 0.7 * np.sin(2 * np.pi * 2870 * s) * np.exp(-s / 0.018) + 1.3 * np.sin(2 * np.pi * 180 * s) * np.exp(-s / 0.04))
    return norm(x * 0.55 + clk.astype(np.float32) + on * band(noise(n), 800, 7000) * np.exp(-s / 0.005))


def thunder(dur=4.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    c = sum(band(noise(n), 60, 3500 / (k + 1)) * np.exp(-np.maximum(t - k * 0.11, 0) / 0.12) * (t >= k * 0.11) / (k + 1) for k in range(4))
    r = band(noise(n), 25, 190) * env(n, [(0, 0), (0.1, 1), (0.8, 0.8), (1.4, 1), (dur, 0)])
    return norm(norm(c) * 0.55 + norm(r))


def rain(dur):
    n = int(dur * SR)
    a = np.stack([band(noise(n), 500, 9000), band(noise(n), 500, 9000)], 1)
    for _ in range(int(dur * 90)):
        i, k = int(rng.integers(0, n - 800)), 700
        s = np.arange(k) / SR
        a[i:i + k, int(rng.integers(0, 2))] += (np.sin(2 * np.pi * rng.uniform(1200, 3800) * s) * np.exp(-s / 0.003) * rng.uniform(0.5, 3)).astype(np.float32)
    return norm(a)


def drone(dur, f0=41.2, seed=0):
    """The bed: low bowed strings that never settle, a little air on top."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    out = np.zeros((n, 2), np.float32)
    for c in (0, 1):
        for q, a in ((1, 1.0), (1.498, 0.6), (2.0, 0.5), (2.118, 0.33), (3.0, 0.22), (4.24, 0.10)):
            d = 1 + 0.0025 * np.sin(2 * np.pi * r.uniform(0.05, 0.16) * t + r.uniform(0, 6))
            p = 2 * np.pi * f0 * q * np.cumsum(d) / SR + r.uniform(0, 6)
            w = np.sin(p) + 0.35 * np.sin(2 * p) + 0.18 * np.sin(3 * p)
            out[:, c] += (a * w * (0.65 + 0.35 * np.sin(2 * np.pi * r.uniform(0.04, 0.13) * t + r.uniform(0, 6)))).astype(np.float32)
        out[:, c] += band(noise(n), 300, 1400) * 0.10 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t + c)).astype(np.float32)
    return norm(out)


def musicbox(dur, dead):
    """A little tune of our own on a tired music box; from `dead` on it runs down and out of tune."""
    notes = [76, 72, 69, 71, 72, 69, 64, None, 74, 71, 68, 69, 71, 68, 64, None]
    n = int((dur + 3) * SR)
    x = np.zeros(n, np.float32)
    q, i = 0.0, 0
    while q < dur:
        m = notes[i % 16]
        slow = 1 + 0.9 * max(0, q - dead) / max(0.1, dur - dead)
        if m:
            f = 440 * 2 ** ((m - 69 + rng.normal(0, 0.05) - 1.1 * max(0, q - dead) / max(0.1, dur - dead)) / 12)
            k = int(1.6 * SR)
            s = np.arange(k) / SR
            g = sum(a * np.sin(2 * np.pi * f * h * s) * np.exp(-s / d) for h, a, d in ((1, 1, 0.45), (3.01, 0.35, 0.16), (6.2, 0.18, 0.05)))
            j = int(q * SR)
            e = min(n, j + k)
            x[j:e] += (g[: e - j] * rng.uniform(0.75, 1.0)).astype(np.float32)
        q += 0.36 * slow
        i += 1
    return norm(band(x, 350, 6000))


def whisper(dur):
    """Breathy voice with no words, turning around the head."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n)
    y = band(x, 900, 1500) + 0.8 * band(x, 2300, 3400) + 0.35 * band(x, 5000, 9000)
    y *= np.clip(0.5 + 0.9 * np.sin(2 * np.pi * 3.3 * t + 2 * np.sin(2 * np.pi * 0.7 * t)), 0, 1) * env(n, [(0, 0), (dur * 0.25, 1), (dur * 0.8, 1), (dur, 0)])
    p = np.sin(2 * np.pi * 0.35 * t)
    return norm(np.stack([y * (0.6 - 0.4 * p), y * (0.6 + 0.4 * p)], 1).astype(np.float32))


def creak(i, rate=1.0):
    a = decode(os.path.join(LIB, "kenney-rpg/creak%d.ogg" % i), "asetrate=%d,aresample=%d" % (int(44100 * rate), SR))
    return norm(a)


def reverse_swell(dur=1.4):
    x = wet(sting(dur), HALL, 0.8)[: int(dur * SR)]
    return norm(x[::-1] * np.linspace(0, 1, int(dur * SR))[:, None].astype(np.float32) ** 1.5)


def tubes(amb, F, key, base):
    """The buzz of the tubes, following exactly the lamps of the picture (crackle at every strike)."""
    n = len(amb)
    fps = 120
    m = int(n / SR * fps)
    g = np.zeros(m, np.float32)
    S = F["S"]
    j = 0
    for i in range(m):
        t = i / fps
        while j + 1 < len(S) and t >= S[j]["t1"]:
            j += 1
        g[i] = sum(float(np.max(S[j]["lamps"](t).get(k, 0))) * v for k, v in key.items())
    g = np.minimum(g, 1.0)
    G = np.interp(np.arange(n) / SR, np.arange(m) / fps, g).astype(np.float32)
    b = loop(stereo(hum(8.0)), n / SR + 0.1, 0.5)[:n]
    amb += b * (np.sqrt(G) * db(base))[:, None]
    last = -1
    for i in range(1, m):
        if g[i] - g[i - 1] > 0.18 and i - last > 9:
            place(amb, wet(tink(), TILE, 0.4), i / fps, db(base + 6 + rng.uniform(-3, 0)))
            last = i


# ============================================================================ the two films
def title_hit(amb, F, dark):
    t = F["title"][0]
    place(amb, wet(clunk(), TILE, 0.6), dark, db(-12))
    place(amb, reverse_swell(1.2), t - 1.2 + 0.05, db(-20))
    place(amb, stereo(sub_hit(2.6, 34)), t, db(-9))
    for x0, v in ((0.0, -16), (0.15, -20), (0.24, -20), (0.42, -15), (0.63, -21)):
        place(amb, wet(tink(), TILE, 0.5), t + x0, db(v))
    place(amb, stereo(norm(hum(max(0.5, F["title"][1] - t)))) , t, db(-31))


def drips(amb, t0, t1, gap, g, avoid=()):
    t = t0 + rng.uniform(0.1, 0.8)
    while t < t1:
        if not any(a - 0.3 < t < a + 0.5 for a in avoid):
            place(amb, wet(stereo(drip(), rng.uniform(-0.6, 0.6)), TILE, 0.8), t, db(g + rng.uniform(-3, 2)))
        t += gap * rng.uniform(0.7, 1.4)


def pov(amb, F):
    T, C = F["T"], F["cues"]
    D = T.DURATION
    by = {s["name"]: s for s in F["S"]}
    w = T.w
    n = len(amb)
    # rooms: air
    air = wet(band(noise(int(D * SR)), 60, 500) * 0.4, HALL, 0.5)[:n]
    amb[: len(air)] += air * db(-38) / max(1e-6, np.abs(air).max()) * 1.0
    tubes(amb, F, dict(back=1.1, front=0.4, c0=0.5, c1=0.4, c2=0.4, wc=0.35), -33)
    d = drone(D + 0.2, 41.2, 3)[:n]
    amb += d * env(n, [(0, .5), (4, .9), (C["dark"], 1), (C["dark"] + 0.1, .25), (8, .5), (16, .7), (C["mirror"][0], .5), (C["calls"][2], .9), (C["calls_e"][2] + .3, .15), (w(59), .25),
                       (C["blink"], .8), (C["whip"], 1), (w(74), .55), (C["seen"] - .6, 1), (C["seen"], .3), (55, .55), (C["end"] - .5, 1), (C["end"], .0), (D, 0)])[:, None] * db(-19)
    # hook: it is ajar, and moves
    place(amb, wet(creak(1, 0.62), TILE, 0.6), 0.7, db(-24))
    place(amb, wet(creak(2, 0.55), TILE, 0.6), 3.1, db(-26))
    drips(amb, 0, C["face"] - 0.6, 1.1, -20)
    place(amb, riser(2.4, 120, 3800), C["face"] - 2.42, db(-20))
    place(amb, stereo(sub_hit(1.4, 46)), C["face"], db(-9))
    place(amb, stereo(sting(1.6)), C["face"], db(-22))
    title_hit(amb, F, C["dark"])
    # corridor: shoes, the building going dark bank by bank
    t0, t1 = C["corridor"]
    t = t0 + 0.15
    k = 0
    while t < C["door"] + 1.3:
        place(amb, wet(stereo(shoe(), 0.12 * (-1) ** k), HALL, 0.42), t, db(-17 + rng.uniform(-1.5, 1)))
        t += 1 / 1.95
        k += 1
    for i in range(3):
        place(amb, wet(stereo(clunk(), 0.0), HALL, 0.6), C["out"] + 0.42 * i, db(-13 + 1.0 * i))
    place(amb, wet(creak(1, 0.48), HALL, 0.6), C["door"] + 0.05, db(-14))
    place(amb, wet(creak(2, 0.70), HALL, 0.6), C["door"] + 0.75, db(-18))
    for i, h in enumerate(C["hits"]):
        place(amb, wet(stereo(door_knock(1.0 - 0.02 * i), 0.1), TILE, 0.55), h - 0.004, db(-9.5 + 0.8 * i))
    for i, p in enumerate(C["push"]):
        place(amb, wet(stereo(flush(1.9 if i == 2 else 1.0), 0.2), TILE, 0.22), p, db(-22))
    for i, m in enumerate(C["marks"]):
        place(amb, wet(stereo(sub_hit(0.8, 52 - 5 * i)), TILE, 0.3), m, db(-13))
        place(amb, wet(clunk(), TILE, 0.5), m, db(-17))
    # the mirror: breath, heart
    b0 = C["mirror"][0]
    t = b0 + 0.5
    inh = True
    said = [(a - 0.25, e + 0.1) for a, e in zip(C["calls"], C["calls_e"])]
    while t < C["calls_e"][2] + 3.0:
        if not any(a < t + 0.6 and t < e for a, e in said):
            place(amb, wet(stereo(breath(1.15, inh)), TILE, 0.25), t, db(-27))
        t += 1.45
        inh = not inh
    hb = heartbeat(int((C["calls_e"][2] - b0) / 0.95), 0.95)
    place(amb, stereo(hb), b0 + 0.2, db(-15))
    for i, e in enumerate(C["calls_e"]):
        place(amb, wet(stereo(sub_hit(1.4, 44 - 5 * i)), TILE, 0.3), e + 0.10, db(-13 + 1.5 * i))
        place(amb, wet(whisper(0.9 + 0.3 * i), HALL, 0.7), e + 0.02, db(-29 + 2.5 * i))
    place(amb, riser(2.6, 100, 3000), C["calls_e"][2] - 2.5, db(-21))
    # nothing. only a tap
    for x in C["drops"]:
        place(amb, wet(stereo(drip(), 0.15), TILE, 0.9), x + 0.20, db(-15))
    drips(amb, C["calls_e"][2] + 1.0, C["whip"], 2.3, -22, C["drops"])
    # the last door
    place(amb, wet(stereo(clunk()), TILE, 0.6), C["blink"], db(-15))
    place(amb, wet(creak(1, 0.42), TILE, 0.9), C["blink"] + 0.35, db(-13))
    place(amb, stereo(sting(2.4)), w(69) + 0.1, db(-29))
    place(amb, stereo(sub_hit(2.0, 36)), w(69) + 0.1, db(-12))
    wh = norm(band(noise(int(0.5 * SR)), 200, 2600) * env(int(0.5 * SR), [(0, 0), (0.16, 1), (0.30, 0.5), (0.5, 0)]))
    place(amb, stereo(wh), C["whip"] - 0.08, db(-24))
    place(amb, wet(stereo(door_knock(0.8), 0.3), TILE, 0.7), w(73) - 0.30, db(-15))
    # the mirror again
    place(amb, stereo(heartbeat(int((C["seen"] - w(74)) / 0.72), 0.72)), w(74), db(-13))
    place(amb, riser(2.2, 120, 5000), C["seen"] - 2.2, db(-18))
    place(amb, stereo(sub_hit(2.4, 40)), C["seen"] - 0.06, db(-8))
    place(amb, wet(stereo(sting(1.6)), HALL, 0.3), C["seen"] - 0.06, db(-22))
    lo = T.W[("loira", 0)][0]
    place(amb, wet(whisper(lo - T.we(85) + 0.3), TILE, 0.5), T.we(85) - 0.1, db(-22))
    place(amb, stereo(breath(1.0, True), -0.5), lo - 1.0, db(-17))
    place(amb, stereo(sub_hit(2.0, 33)), T.W[("loira", 2)][1], db(-11))
    # the choice
    t = 55.0
    q = 0.86
    while t < C["end"] - 0.1:
        place(amb, stereo(heartbeat(1, 0.5)), t, db(-15))
        t += q
        q = max(0.50, q * 0.965)
    for wd in (89, 91):
        place(amb, wet(clunk(), TILE, 0.4), w(wd), db(-20))
    for t in (w(93) - 0.1, w(98) - 0.1):
        place(amb, wet(tink(), TILE, 0.5), t, db(-17))
        place(amb, stereo(sub_hit(0.6, 60)), t, db(-17))
    drips(amb, 55, C["end"], 2.0, -23)
    place(amb, wet(stereo(bare(), -0.3), TILE, 0.7), T.we(108) + 0.55, db(-14))
    place(amb, wet(stereo(bare(), -0.15), TILE, 0.7), T.we(108) + 1.35, db(-11))
    place(amb, riser(2.4, 120, 5200), C["end"] - 2.4, db(-16))
    place(amb, wet(clunk(), TILE, 0.7), C["end"], db(-9))
    place(amb, stereo(sub_hit(0.8, 38)), C["end"], db(-9))


def cls(amb, F):
    T, C = F["T"], F["cues"]
    D = T.DURATION
    w, we = T.w, T.we
    n = len(amb)
    air = wet(band(noise(int(D * SR)), 60, 500) * 0.4, HALL, 0.5)[:n]
    amb[: len(air)] += air * db(-38) / max(1e-6, np.abs(air).max())
    tubes(amb, F, dict(back=0.9, front=0.8, c0=0.7, c1=0.6, c2=0.6, wc=0.3, inside=0.3), -34)
    p0, p1 = C["portrait"]
    m0, m1 = C["mansion"]
    d = drone(D + 0.2, 38.9, 8)[:n]
    amb += d * env(n, [(0, .6), (C["see"], 1), (C["dark"], .3), (9, .5), (C["hear"] - 1.2, .55), (C["hear"] - .3, .1), (C["hear"] + 1.8, .5), (p0, .75), (p1, .95), (m1, .5), (C["feet"], .9), (C["hits"][0] - .6, .3),
                       (C["hits"][2], .35), (C["turn"][0], .7), (C["choice"], .55), (C["end"] - .3, 1), (C["end"], 0), (D, 0)])[:, None] * db(-19)
    # hook
    drips(amb, 0, C["see"] - 0.5, 1.2, -19)
    place(amb, wet(creak(2, 0.5), TILE, 0.7), 1.5, db(-28))
    place(amb, riser(2.2, 120, 3600), C["see"] - 2.25, db(-20))
    place(amb, stereo(sub_hit(1.4, 46)), C["see"], db(-9))
    place(amb, stereo(sting(1.4)), C["see"], db(-22))
    title_hit(amb, F, C["dark"])
    # Nelson's round
    s0, s1 = C["steps"]
    t, k = s0 + 0.10, 0
    while t < s1 + 0.3:
        place(amb, wet(stereo(shoe(), 0.10 * (-1) ** k), HALL, 0.42), t, db(-15.5 + rng.uniform(-1.5, 1)))
        if k % 2:
            j = band(noise(int(0.12 * SR)), 3500, 9500) * np.exp(-np.arange(int(0.12 * SR)) / SR / 0.03)
            place(amb, wet(norm(j), HALL, 0.4), t + 0.05, db(-28))                          # keys on the belt
        t += 1 / 1.8
        k += 1
    for i, o in enumerate(C["outs"]):
        place(amb, wet(clunk(), HALL, 0.6), o, db(-13 + i))
    # the flush at the end of an empty building
    f = wet(flush(3.0), HALL, 0.7)
    place(amb, band(f, None, 2600), C["hear"] - 0.55, db(-15))
    place(amb, stereo(sub_hit(1.8, 40)), C["hear"], db(-12))
    place(amb, stereo(heartbeat(5, 0.9)), C["hear"] + 0.6, db(-15))
    place(amb, wet(creak(1, 0.42), HALL, 0.8), w(37), db(-22))
    # who she was: the music box
    mb = musicbox(p1 - p0 - 0.4, w(53) - p0)
    place(amb, wet(stereo(mb), HALL, 0.45), p0 + 0.25, db(-23))
    r = rain(m1 - m0 + 0.6)
    place(amb, r * env(len(r), [(0, 0), (0.15, 1), (m1 - m0, 1), (m1 - m0 + 0.5, 0)])[:, None], m0, db(-22))
    place(amb, stereo(thunder()), C["cut"] - 0.02, db(-8.5))
    # three stalls
    drips(amb, C["bath"], C["hits"][0] - 0.8, 1.5, -19)
    t = C["bath"] + 0.2
    while t < w(73) - 0.3:
        place(amb, wet(shoe(0.7), TILE, 0.55), t, db(-19))
        t += 0.78
    place(amb, wet(creak(2, 0.6), TILE, 0.7), w(71), db(-19))
    place(amb, wet(clunk(), TILE, 0.5), w(75) - 0.15, db(-24))
    place(amb, stereo(sub_hit(1.8, 38)), w(75) + 0.05, db(-12))
    place(amb, riser(2.6, 100, 3200), C["feet"] - 2.6, db(-22))
    place(amb, stereo(sub_hit(2.2, 36)), C["feet"], db(-11))
    place(amb, wet(stereo(sting(2.2)), HALL, 0.4), C["feet"], db(-22))
    for wd in (85, 86):
        place(amb, wet(bare(), TILE, 0.7), w(wd) - 0.12, db(-15))
    # the knocks
    for i, h in enumerate(C["hits"]):
        place(amb, wet(stereo(door_knock(1.0 - 0.03 * i)), TILE, 0.6 + 0.08 * i), h - 0.004, db(-8.5 + 0.8 * i))
    for a, b in ((C["hits"][0] + 0.9, C["hits"][1] - 0.4), (C["hits"][1] + 0.9, C["hits"][2] - 0.4)):
        place(amb, stereo(heartbeat(max(1, int((b - a) / 0.8)), 0.8)), a, db(-13))
        place(amb, wet(stereo(breath(1.0, True)), TILE, 0.3), a + 0.2, db(-25))
    # somebody answers
    lo = T.W[("loira", 3)][0]
    place(amb, wet(whisper(lo - we(100) + 0.2), TILE, 0.6), we(100), db(-22))
    place(amb, stereo(sub_hit(2.4, 34)), T.W[("loira", 4)][1] + 0.02, db(-8.5))
    place(amb, wet(stereo(sting(2.4)), HALL, 0.4), T.W[("loira", 4)][1], db(-24))
    g0, g1 = C["turn"]
    place(amb, wet(bolt(g1 - g0 - 0.25), TILE, 0.45), g0, db(-12))
    # the choice
    place(amb, wet(creak(1, 0.36), TILE, 0.8), C["choice"] + 0.7, db(-16))
    place(amb, wet(creak(2, 0.33), TILE, 0.8), we(113) + 0.05, db(-17))
    place(amb, wet(creak(1, 0.30), TILE, 0.8), we(118) + 0.05, db(-17))
    t, q = C["choice"] + 0.2, 0.86
    while t < C["end"] - 0.1:
        place(amb, stereo(heartbeat(1, 0.5)), t, db(-15))
        t += q
        q = max(0.50, q * 0.96)
    for t in (w(108) - 0.1, w(114) - 0.1):
        place(amb, wet(tink(), TILE, 0.5), t, db(-17))
        place(amb, stereo(sub_hit(0.6, 60)), t, db(-17))
    pk = [a for a, _ in C["peek"]]
    place(amb, wet(tink(), TILE, 0.6), pk[0], db(-11))
    place(amb, wet(tink(), TILE, 0.6), pk[1], db(-11))
    place(amb, riser(1.9, 120, 5200), pk[2] - 1.9, db(-17))
    place(amb, stereo(sub_hit(1.4, 40)), pk[2], db(-7))
    place(amb, wet(stereo(sting(1.4)), HALL, 0.4), pk[2], db(-13))
    place(amb, wet(clunk(), TILE, 0.7), C["end"], db(-9))


# ============================================================================ mix
def main(kind, out_path):
    F = shots.FILMS[kind]()
    T = F["T"]
    dur = T.DURATION
    n = int(dur * SR)
    amb, voice = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
    nd = os.path.join(ROOT, "audio/narracao")
    clean = "highpass=f=75,lowpass=f=9500," + comp
    NARR = lufs(decode(os.path.join(nd, tl.TAKES[kind]["file"]), clean))
    for sg in T.segs:
        path = os.path.join(nd, tl.TAKES[sg["take"]]["file"])
        ca, cb = edges.cut(sg)                      # cut in real silence; the word itself stays where the picture expects it
        t = sg["t"] - (sg["a"] - ca)
        trim = "atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.08," % (ca, cb, max(0, cb - ca - 0.08))
        if sg["take"] == "chama":                   # you, in front of a mirror, in a tiled room
            v = decode(path, trim + "highpass=f=110,lowpass=f=8500," + comp)
            place(voice, level(wet(v, TILE, 0.16), NARR - 1.5), t)
        elif sg["take"] == "loira":                 # her: at the ear, and everywhere
            v = decode(path, trim + "highpass=f=140,lowpass=f=9000," + comp)
            dbl = decode(path, trim + "asetrate=%d,aresample=%d,atempo=%.4f,highpass=f=100,lowpass=f=3500" % (int(44100 * 0.84), SR, 1 / 0.84))
            v = np.concatenate([v, np.zeros((int(1.2 * SR), 2), np.float32)])
            q = v.copy()
            m = min(len(q), len(dbl))
            q[:m] += 0.45 * dbl[:m]
            pre = wet(v[::-1], HALL, 0.9)[: len(v)][::-1]                                    # the echo arrives before the voice
            x = q * (np.array([1.15, 0.80], np.float32) if kind == "pov" else 1.0) + 0.0
            place(voice, level(wet(x, TILE, 0.20), NARR + 0.5), t)
            place(amb, level(pre, NARR - 13), t)
        else:
            place(voice, decode(path, trim + clean), t)
    {"pov": pov, "cls": cls}[kind](amb, F)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2 + voice[:, 1] ** 2) / 2, np.ones(2400) / 2400, mode="same"))
    # hold the bed down through a whole sentence: no pumping between the words
    hop = 480
    lv = np.clip(vrms[: n // hop * hop].reshape(-1, hop).max(1) / (vrms.max() * 0.25 + 1e-9), 0, 1)
    hold = np.array([lv[max(0, i - 55): i + 12].max() for i in range(len(lv))])
    hold = np.interp(np.arange(n), np.arange(len(hold)) * hop + hop / 2, hold)
    hold = np.convolve(hold, np.ones(9600) / 9600, mode="same").astype(np.float32)[:, None]
    # where the words live (250 Hz to 5 kHz) the bed steps back 20 dB; the lows and the air only 4
    mid = np.stack([voice_band(amb[:, c]) for c in (0, 1)], 1)
    amb = (amb - mid) * (1 - 0.37 * hold) + mid * (1 - 0.90 * hold)
    amb -= 0.55 * band(amb, None, 110, 0.12)       # phones do not play it, the limiter would only push the voice with it
    mixb = voice + amb
    mixb *= env(n, [(0, 1), (dur - 0.15, 1), (dur, 0)])[:, None]
    mixb /= np.abs(mixb).max() / 0.89
    tmp = out_path + ".raw.wav"
    if os.environ.get("STEMS"):
        np.savez(os.environ["STEMS"], voice=band(voice.mean(1), None, 7000)[::3], amb=band(amb.mean(1), None, 7000)[::3], hold=hold[::480, 0])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0", tmp], input=mixb.astype(np.float32).tobytes(), check=True)
    meas = subprocess.run(["ffmpeg", "-v", "info", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    # one fixed gain, then a limiter: loudnorm silently turns dynamic when the peaks do not fit, and rides the voice
    print("raw %s LUFS, peak %s" % (m["input_i"], m["input_tp"]))
    g = -16.0 - float(m["input_i"])
    for _ in range(2):                             # the limiter shaves the knocks: measure once more and make up for it
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", "volume=%.2fdB,alimiter=limit=0.84:attack=4:release=120:level=false" % g,
                        "-ar", str(SR), "-c:a", "pcm_s24le", out_path], check=True)
        g += -16.0 - lufs(decode(out_path))
    os.remove(tmp)
    print("audio:", out_path)


if __name__ == "__main__":
    k = sys.argv[1]
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    main(k, sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out/_audio_%s.wav" % k))
