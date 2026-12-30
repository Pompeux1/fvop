#!/usr/bin/env python3
"""MAE D'AGUA: sound and mix. python audio.py regras [out.wav]
Everything but the three voices is synthesised here: toads, crickets, water, the bell, her song."""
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


TILE, HALL = _ir(0.55, 0.008, 0.5, 6, 1), _ir(3.4, 0.045, 0.42, 5, 2)          # a wooden porch; the river at night, far banks answering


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


def toad(f=430.0, dur=0.32, rate=34.0):
    """One croak: a pulsed, two-formant buzz."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = np.clip(np.sin(2 * np.pi * rate * t), 0, 1) ** 1.5
    x = (np.sin(2 * np.pi * f * t * (1 + 0.06 * t / dur)) + 0.6 * np.sin(2 * np.pi * 2.02 * f * t) + 0.35 * np.sin(2 * np.pi * 3.1 * f * t)) * p
    return norm((x * env(n, [(0, 0), (0.04, 1), (dur * 0.7, 0.9), (dur, 0)])).astype(np.float32))


def peep(f=2300.0):
    """A small tree frog."""
    n = int(0.11 * SR)
    t = np.arange(n) / SR
    return norm((np.sin(2 * np.pi * (f * t + 900 * t * t)) * env(n, [(0, 0), (0.012, 1), (0.05, 0.7), (0.11, 0)])).astype(np.float32))


def chorus(dur, seed=1, dens=1.0):
    """Toads and frogs on both banks, each with its own voice, place and rhythm."""
    r = np.random.default_rng(seed)
    n = int((dur + 1) * SR)
    x = np.zeros((n, 2), np.float32)
    for k in range(int(9 * dens)):
        f, per, pan, g = r.uniform(230, 620), r.uniform(0.75, 1.9), r.uniform(-0.9, 0.9), r.uniform(0.25, 1.0)
        c = stereo(toad(f, r.uniform(0.22, 0.42), r.uniform(26, 48)), pan) * g
        t = r.uniform(0, per)
        while t < dur:
            place(x, c, t, r.uniform(0.6, 1.0))
            t += per * r.uniform(0.92, 1.10) * (1 if r.random() > 0.12 else 2.6)
    for k in range(int(7 * dens)):
        f, per, pan, g = r.uniform(1700, 3300), r.uniform(0.35, 1.1), r.uniform(-1, 1), r.uniform(0.10, 0.35)
        c = stereo(peep(f), pan) * g
        t = r.uniform(0, per)
        while t < dur:
            place(x, c, t, r.uniform(0.5, 1.0))
            t += per * r.uniform(0.95, 1.06) * (1 if r.random() > 0.08 else 4)
    return norm(wet(x, HALL, 0.45)[:n])


def crickets(dur, seed=2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    x = np.zeros((n, 2), np.float32)
    for k in range(6):
        f, rate, per, pan = r.uniform(3900, 5600), r.uniform(28, 44), r.uniform(0.5, 1.1), r.uniform(-1, 1)
        g = np.clip(np.sin(2 * np.pi * rate * t), 0, 1) * np.clip(np.sin(2 * np.pi * t / per + r.uniform(0, 6)) * 3 + 0.8, 0, 1)
        y = np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 7 * t)) * g * r.uniform(0.3, 1.0)
        x += stereo(y.astype(np.float32), pan)
    return norm(x)


def cicadas(dur, seed=9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    x = np.zeros((n, 2), np.float32)
    for k in range(7):
        f, rate = r.uniform(4300, 7200), r.uniform(85, 150)
        g = np.clip(np.sin(2 * np.pi * rate * t + r.uniform(0, 6)) * 1.4, 0, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * r.uniform(0.5, 1.6) * t + r.uniform(0, 6)))
        x += stereo((g * (np.sin(2 * np.pi * f * t) + 0.6 * band(noise(n), f - 500, f + 500)) * r.uniform(0.4, 1.0)).astype(np.float32), r.uniform(-1, 1))
    return norm(x)


def lapping(dur, seed=3):
    """Slow water against wood: filtered noise in small swells, and bubbles."""
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    x = np.zeros((n, 2), np.float32)
    for c in (0, 1):
        g = np.interp(np.arange(n), np.arange(0, n + SR // 3, SR // 3), r.random(n // (SR // 3) + 2) ** 2.2)
        x[:, c] = band(noise(n), 180, 1100) * g + 0.35 * band(noise(n), 900, 3200) * g ** 2
    for _ in range(int(dur * 2.6)):
        place(x, stereo(blub(r.uniform(380, 1100)), r.uniform(-0.8, 0.8)), r.uniform(0, dur - 0.2), r.uniform(0.1, 0.6))
    return norm(x)


def blub(f=600.0, dur=0.11):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return norm((np.sin(2 * np.pi * (f * t + f * 2.2 * t * t)) * np.exp(-t / 0.028) * np.clip(t / 0.004, 0, 1)).astype(np.float32))


def splash(big=1.0, dur=1.6):
    """Something goes in: slap, crown, bubbles."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(noise(n), 250, 5200) * np.exp(-t / (0.10 + 0.13 * big)) + 0.9 * big * band(noise(n), 50, 260) * np.exp(-t / 0.16)
    x += 0.4 * band(noise(n), 1500, 8000) * env(n, [(0, 0), (0.08, 0.2), (0.28, 1), (0.8, 0.12), (dur, 0)]) * big
    x = stereo(norm(x))
    for _ in range(int(16 * big)):
        place(x, stereo(blub(rng.uniform(250, 900)), rng.uniform(-0.7, 0.7)), rng.uniform(0.15, dur - 0.2), rng.uniform(0.08, 0.35))
    return norm(x)


def bell(f=392.0, dur=5.0):
    """The chapel bell across the river."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * q * t + q) * np.exp(-t / d) for q, a, d in ((0.5, 0.6, 2.4), (1, 1, 1.7), (1.19, 0.7, 1.4), (1.5, 0.45, 1.1), (2.0, 0.55, 0.9), (2.51, 0.3, 0.5), (3.01, 0.22, 0.35), (4.1, 0.15, 0.2)))
    return norm((x * np.clip(t / 0.002, 0, 1)).astype(np.float32))


def song(dur, seed=5):
    """A woman's voice with no words, far over the water: a glottal source through moving vowels, sliding between the notes of a lullaby of our own."""
    notes = [(69, 1.0), (72, 0.7), (71, 1.3), (69, 0.7), (64, 1.6), (65, 0.8), (69, 0.8), (68, 2.0), (64, 1.0), (69, 0.9), (76, 1.6), (74, 0.7), (72, 0.7), (71, 1.2), (69, 2.4)]
    n = int(dur * SR)
    t = np.arange(n) / SR
    tt, mm, q, i = [], [], 0.0, 0
    while q < dur:
        m, d = notes[i % len(notes)]
        tt += [q + 0.06, q + d * 0.92]
        mm += [m, m]
        q += d * 1.02
        i += 1
    m = np.interp(t, tt, mm)
    m = np.convolve(np.pad(m, 2400, mode="edge"), np.hanning(4801) / np.hanning(4801).sum(), "valid")[:n]
    vib = 0.22 * np.sin(2 * np.pi * 5.1 * t + 0.8 * np.sin(2 * np.pi * 0.6 * t)) * np.clip(np.sin(2 * np.pi * 0.21 * t) + 0.9, 0, 1)
    f = 440 * 2 ** ((m + vib - 69) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    vow = 0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * t + 1.0)                       # between "oo" and "ah"
    F1, F2, F3 = 380 + 380 * vow, 900 + 320 * vow, 2700 + 0 * t
    x = np.zeros(n, np.float32)
    for h in range(1, 14):
        fh = f * h
        a = (1 / (1 + ((fh - F1) / 95) ** 2) + 0.55 / (1 + ((fh - F2) / 130) ** 2) + 0.16 / (1 + ((fh - F3) / 220) ** 2) + (0.35 if h == 1 else 0.0)) / h ** 0.35
        x += (a * np.sin(ph * h + h * h * 0.3)).astype(np.float32)
    x += band(noise(n), 1200, 5200) * 0.030 * (np.abs(x) > 0)
    br = np.clip(np.interp(t, [z for k in range(int(dur / 4.3) + 2) for z in (k * 4.3, k * 4.3 + 0.35, k * 4.3 + 3.7, k * 4.3 + 4.15)], [v for k in range(int(dur / 4.3) + 2) for v in (0, 1, 0.9, 0)]), 0, 1)
    return norm(x * br.astype(np.float32))


def gulp(dur):
    """Head under the water: a closed, throbbing low world."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.stack([band(noise(n), 40, 320), band(noise(n), 40, 320)], 1) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * t))[:, None].astype(np.float32)
    x = norm(x)
    for _ in range(int(dur * 9)):
        place(x, stereo(blub(rng.uniform(140, 420), 0.2), rng.uniform(-0.8, 0.8)), rng.uniform(0, max(0.1, dur - 0.25)), rng.uniform(0.1, 0.45))
    return norm(x * env(n, [(0, 0), (0.05, 1), (dur - 0.06, 1), (dur, 0)])[:, None])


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


def reverse_swell(dur=1.4):
    x = wet(sting(dur), HALL, 0.8)[: int(dur * SR)]
    return norm(x[::-1] * np.linspace(0, 1, int(dur * SR))[:, None].astype(np.float32) ** 1.5)


# ============================================================================ the film
def regras(amb, F):
    T = F["T"]
    D = T.DURATION
    n = len(amb)
    w, we = T.w, T.we
    by = {q["name"]: q for q in F["S"]}
    at, to = (lambda k: by[k]["t0"]), (lambda k: by[k]["t1"])
    ma = lambda i: T.W[("mae", i)]
    hush = w(67) + 0.12
    # the river, alive until the toads stop; from then on it never quite comes back
    night = [(0, .75), (w(5), .75), (w(5) + .25, .10), (at("s02"), .25), (at("s02") + .5, .7), (at("s03"), 1), (at("s06n") - .1, 1), (at("s06n") + .15, .08), (at("s06") - .02, .08), (at("s06") + .5, 1), (at("s09"), .8), (at("s09") + .1, .45), (at("s11"), .5), (at("s11") + .1, 1.35), (hush, 1.35), (hush + .07, 0),
             (at("s25") - .1, 0), (at("s25") + .6, .35), (at("s26"), .45), (at("s26") + .2, .75), (w(142), .75), (w(142) + .4, .15), (D - .25, .3), (D, .75)]
    ch = chorus(D)[:n]
    amb[: len(ch)] += ch * env(len(ch), night)[:, None] * db(-15.5)
    cr = crickets(D)[:n]
    amb += cr * env(n, [(0, .8), (hush, 1), (hush + .4, .10), (at("s15"), .06), (at("s19"), 0), (at("s25"), 0), (at("s25") + 1, .25), (D - 4, .6), (D, .8)])[:, None] * db(-33)
    la = lapping(D)[:n]
    amb += la * env(n, [(0, .9), (at("s04"), .5), (at("s11"), .5), (hush, .8), (at("s12"), 1.2), (at("s19") - .05, 1), (at("s19"), 0), (at("s21") - .05, 0), (at("s21"), 1), (D, .9)])[:, None] * db(-24)
    d = drone(D + 0.2, 38.9, 3)[:n]
    amb += d * env(n, [(0, .8), (at("s02"), .4), (at("s03"), .8), (at("s05"), .6), (at("s07"), .9), (at("s08"), .4), (at("s11"), .35), (hush, .1), (at("s12"), .5), (at("s13"), .7), (at("s15"), .85), (at("s18"), 1.1), (at("s19"), .6),
                       (at("s21"), .7), (at("s22"), 1), (at("s23"), .9), (at("s24") - .05, 1.1), (at("s24"), .1), (at("s25"), .3), (at("s26"), .5), (D - .4, .9), (D, .8)])[:, None] * db(-19)
    # the hook: eyes, then only rings
    place(amb, stereo(sub_hit(2.2, 36)), 0.0, db(-10))
    place(amb, splash(0.35, 1.1), w(5) + 0.45, db(-22))
    for i in range(5):
        place(amb, stereo(blub(rng.uniform(300, 700)), 0.1), w(5) + 0.95 + 0.17 * i, db(-19))
    # the title rises
    t = F["title"][0]
    place(amb, reverse_swell(1.1), t - 1.05, db(-21))
    place(amb, stereo(sub_hit(2.4, 34)), t + 0.1, db(-9))
    place(amb, wet(song(2.6), HALL, 0.9), t, db(-26))
    # one bell for every rule, and one more stroke each time under it
    for k, t0, _ in F["heads"]:
        place(amb, wet(bell(392.0 * 2 ** (-(k - 1) / 12)), HALL, 0.55), t0, db(-19))
        place(amb, stereo(sub_hit(1.6, 40 - k)), t0, db(-11.5))
    place(amb, wet(stereo(rustle(0.7)), TILE, 0.3), at("s02") + 0.1, db(-27))
    # who broke one: wood knocks on wood
    for q in (0.5, 1.45, 2.3):
        place(amb, wet(stereo(hollow(), -0.3), HALL, 0.4), at("s05") + q, db(-19))
    place(amb, riser(2.6, 90, 2400), T.W[("horas", 18)][0] - 2.4, db(-24))
    # noon: cicadas, one held breath of heat; they stop dead when the evening cuts in
    c0, c1 = at("s06n"), to("s06n")
    ci = cicadas(c1 - c0 + 0.5)
    place(amb, ci * env(len(ci), [(0, 0), (0.25, .8), (c1 - c0 - 0.05, 1), (c1 - c0 + 0.06, 0), (c1 - c0 + 0.5, 0)])[:, None], c0, db(-25))
    # watched from the river
    place(amb, stereo(heartbeat(4, 0.98)), at("s07") + 0.1, db(-15))
    place(amb, wet(stereo(rustle(0.9)), TILE, 0.3), w(58), db(-25))
    # silence: the toads stop
    place(amb, stereo(sub_hit(1.8, 33)), hush + 0.02, db(-13))
    t = hush + 0.9
    while t < at("s13"):
        place(amb, wet(stereo(blub(rng.uniform(260, 520)), 0.4), HALL, 0.4), t, db(-23))
        t += rng.uniform(0.35, 0.8)
    place(amb, stereo(breath(1.2, True)), at("s12") + 1.9, db(-26))
    # she sings: far, then nearer, then it stops with the first blink
    s0, s1 = w(78) - 0.2, at("s16") + 0.1
    so = song(s1 - s0 + 0.6)
    e = env(len(so), [(0, 0), (0.8, .55), (w(83) - s0, .8), (at("s15") - s0, 1.0), (at("s15") - s0 + 3, 1.25), (s1 - s0, 1.3), (s1 - s0 + .1, 0), (s1 - s0 + .6, 0)])
    place(amb, wet(stereo(so * e, -0.25), HALL, 0.75), s0, db(-25))
    # each blink
    for i, c in enumerate((at("s17"), at("s18"))):
        place(amb, reverse_swell(0.7), c - 0.62, db(-22 + 3 * i))
        place(amb, stereo(sub_hit(1.5, 46 - 5 * i)), c + 0.03, db(-9.5 + i))
        place(amb, wet(stereo(sting(1.2)), HALL, 0.4), c + 0.03, db(-25 + 4 * i))
    place(amb, stereo(heartbeat(6, 0.86)), at("s15") + 0.6, db(-16))
    # under
    u = gulp(at("s21") - at("s19"))
    place(amb, u, at("s19"), db(-23))
    place(amb, splash(0.5, 1.0), at("s19") - 0.02, db(-20))
    place(amb, stereo(sub_hit(3.0, 30)), w(117) - 0.05, db(-10))
    gl = band(wet(song(3.6, 6), HALL, 0.9), None, 700)
    place(amb, gl, at("s20") + 0.2, db(-34))
    # the baptism
    place(amb, splash(0.4, 1.4), at("s21") + 1.4, db(-23))
    place(amb, riser(2.8, 90, 2600), ma(0)[0] - 2.7, db(-22))
    t, q = at("s21") + 0.4, 0.95
    while t < at("s24") - 0.2:
        place(amb, stereo(heartbeat(1, 0.5)), t, db(-15))
        t += q
        q = max(0.46, q * 0.94)
    for i in range(9):
        place(amb, stereo(drip(), 0.3), ma(0)[0] + 0.5 + 0.26 * i, db(-22))
    place(amb, stereo(breath(1.1, True)), at("s23") + 0.75, db(-18))
    # he answered
    x = at("s24")
    place(amb, splash(1.0, 2.0), x - 0.03, db(-9.5))
    place(amb, stereo(sub_hit(2.6, 32)), x, db(-8))
    for i in range(12):
        place(amb, stereo(blub(rng.uniform(180, 480), 0.16), rng.uniform(-.3, .3)), x + 0.6 + 0.10 * i + rng.uniform(0, .05), db(-18 - 0.5 * i))
    place(amb, wet(clunk(), TILE, 0.4), to("s24") - 0.50, db(-22))
    # morning; and again the first picture
    place(amb, wet(bell(329.6), HALL, 0.8), at("s25") + 0.1, db(-24))
    place(amb, riser(2.6, 100, 3000), D - 2.6, db(-23))
    place(amb, splash(0.35, 1.2), w(142) + 0.35, db(-22))


def rustle(dur):
    n = int(dur * SR)
    k = int(dur / 0.05) + 3
    g = np.interp(np.arange(n) / SR, np.arange(k) * 0.05, rng.random(k)) ** 2
    return norm((band(noise(n), 900, 5500) * g * env(n, [(0, 0), (0.1, 1), (dur * .8, .7), (dur, 0)])).astype(np.float32))


def hollow():
    """The side of a canoe against a post."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((118, 1, 0.09), (203, .7, 0.06), (331, .4, 0.04), (540, .2, 0.02)))
    return norm(x.astype(np.float32) + band(noise(n), 500, 3000) * np.exp(-t / 0.005) * 0.6)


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
        if sg["take"] == "avo":                     # close, on a wooden porch
            v = decode(path, trim + "highpass=f=90,lowpass=f=9000," + comp)
            place(voice, level(wet(v, TILE, 0.10), NARR), t)
        elif sg["take"] == "mae":                   # her: at the ear, and everywhere
            v = decode(path, trim + "highpass=f=140,lowpass=f=9500," + comp)
            dbl = decode(path, trim + "asetrate=%d,aresample=%d,atempo=%.4f,highpass=f=90,lowpass=f=3500" % (int(44100 * 0.80), SR, 1 / 0.80))
            v = np.concatenate([v, np.zeros((int(1.4 * SR), 2), np.float32)])
            q = v.copy()
            m = min(len(q), len(dbl))
            q[:m] += 0.40 * dbl[:m]
            pre = wet(v[::-1], HALL, 0.9)[: len(v)][::-1]                                    # the echo arrives before the voice
            place(voice, level(wet(q, HALL, 0.16), NARR + 0.5), t)
            place(amb, level(pre, NARR - 13), t)
        else:
            place(voice, decode(path, trim + clean) * db(-1.1 if sg["take"] == "horas" else 0.0), t)       # a later recording, a touch louder
    {"regras": regras}[kind](amb, F)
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
