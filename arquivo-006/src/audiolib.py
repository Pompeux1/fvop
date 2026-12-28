#!/usr/bin/env python3
"""BACKROOMS: sound design and mix for both previews. python audio.py pov|cls [out.wav]

Layers: narration (Nassif) placed per timeline segment; the voice behind the door (Rafael),
muffled; the fluorescent hum (120 Hz mains buzz, Brazil's 60 Hz grid) that never stops; the noclip
(glitch + whoosh) and the silence after it; carpet footsteps; the clunk of each light dying; the
thing's steps; breath and heartbeat; a music bed (bundled library, CC-BY Kevin MacLeod); stings and
the countdown on the choice card. Synthesised layers are generated with numpy.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import edges  # noqa: E402
import tl  # noqa: E402

SR = 48000
ROOT = tl.ROOT
LIB = os.path.abspath(os.path.join(ROOT, "../arquivo-001/audio/biblioteca/audio"))
LIB2 = os.path.abspath(os.path.join(ROOT, "../arquivo-001/audio/biblioteca2/audio"))
NAT = os.path.join(LIB2, "antoine-nature/Nature Sounds Pack")
rng = np.random.default_rng(2004)


# ============================================================================ utilities
def decode(path, filt=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if filt:
        cmd += ["-af", filt]
    cmd += ["-f", "f32le", "-ac", "2", "-ar", str(SR), "pipe:1"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def lufs(buf):
    err = subprocess.run(["ffmpeg", "-v", "info", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0",
                          "-af", "ebur128", "-f", "null", "-"], input=buf.astype(np.float32).tobytes(),
                         capture_output=True).stderr.decode()
    return float(err[err.rindex("I:"):].split()[1])


def db(x):
    return 10 ** (x / 20.0)


def level(buf, target):
    return buf * db(target - lufs(buf))


def band(x, lo=None, hi=None, slope=0.15):
    n = x.shape[0]
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    lf = np.log2(np.maximum(f, 1.0))
    if hi:
        g *= 1 / (1 + np.exp((lf - np.log2(hi)) / slope))
    if lo:
        g *= 1 / (1 + np.exp(-(lf - np.log2(lo)) / slope))
    if x.ndim == 2:
        g = g[:, None]
    return np.fft.irfft(X * g, n=n, axis=0).astype(np.float32)


def env(n, pts):
    t = np.arange(n) / SR
    xs, ys = zip(*sorted(pts))
    return np.interp(t, xs, ys).astype(np.float32)


def place(buf, sig, t0, gain=1.0):
    i0 = int(round(t0 * SR))
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    i1 = min(buf.shape[0], i0 + sig.shape[0])
    if i1 > i0:
        buf[i0:i1] += sig[: i1 - i0] * gain


def stereo(x, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l * 1.414, x * r * 1.414], 1).astype(np.float32)


def norm(x):
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def loop(sig, dur, xf=0.5):
    n = int(dur * SR)
    m = int(xf * SR)
    out = np.zeros((n + sig.shape[0], 2), dtype=np.float32)
    wv = np.ones(sig.shape[0], dtype=np.float32)
    wv[:m] = np.linspace(0, 1, m)
    wv[-m:] = np.linspace(1, 0, m)
    i = 0
    while i < n:
        out[i:i + sig.shape[0]] += sig * wv[:, None]
        i += sig.shape[0] - m
    return out[:n]


def echo(x, delays, gains, lp=3500):
    out = x.copy()
    for d, g in zip(delays, gains):
        k = int(d * SR)
        out[k:] += band(x, None, lp)[: len(x) - k] * g
    return out


# ============================================================================ synth layers
def hum(dur, f=120.0):
    """Fluorescent ballast buzz: 120 Hz and harmonics, slightly rough, plus tube hiss."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    wob = 1 + 0.002 * np.sin(2 * np.pi * 0.23 * t)
    ph = 2 * np.pi * f * np.cumsum(wob) / SR
    x = np.zeros(n, np.float32)
    for h, a in ((1, 1.0), (2, 0.55), (3, 0.42), (4, 0.2), (5, 0.24), (7, 0.12), (9, 0.08), (11, 0.05)):
        x += (a * np.sin(h * ph + h * 0.7)).astype(np.float32)
    x = np.tanh(x * 1.6) * 0.6
    hiss = band(rng.normal(0, 1, n).astype(np.float32), 3000, 11000) * 0.05
    amp = 1 + 0.06 * np.sin(2 * np.pi * 0.7 * t) + 0.04 * np.sin(2 * np.pi * 3.1 * t)
    return norm(band(x * amp + hiss, 90, 9000))


def click(dur=0.03):
    n = int(dur * SR)
    e = np.exp(-np.arange(n) / (SR * 0.004))
    return (rng.normal(0, 1, n) * e).astype(np.float32)


def clunk():
    """A fluorescent light dying: relay snap, a brief zap of the ballast, a low thud of the room going quiet."""
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    x[: int(0.03 * SR)] += band(click(0.03), 900, 8000) * 1.0
    zap = np.sin(2 * np.pi * 120 * t) * (np.sin(2 * np.pi * 240 * t) > 0.3) * np.exp(-t / 0.06)
    x += band(zap.astype(np.float32), 100, 4000) * 0.6
    x += (np.sin(2 * np.pi * 52 * t) * np.exp(-t / 0.12)).astype(np.float32) * 0.8
    return norm(x)


def tink():
    """Tiny tube flicker crackle."""
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    x = band(rng.normal(0, 1, n).astype(np.float32), 1500, 9000) * np.exp(-t / 0.01)
    x += np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.03) * 0.7
    return norm(x)


def sub_hit(dur=1.6, f=38):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t * (1 - 0.15 * t / dur)) * np.exp(-t / (dur * 0.35))
    x += 0.4 * band(rng.normal(0, 1, n).astype(np.float32), 30, 120) * np.exp(-t / (dur * 0.3))
    return norm(x)


def riser(dur, lo=120, hi=4000):
    n = int(dur * SR)
    x = rng.normal(0, 1, n).astype(np.float32)
    seg_n = n // 8
    out = np.zeros(n, dtype=np.float32)
    for i in range(8):
        a, b = i * seg_n, n if i == 7 else (i + 1) * seg_n
        h = lo + (hi - lo) * ((i + 1) / 8) ** 2
        out[a:b] = band(x[a:b], 80, h)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, dur], [55, 110])) / SR) * 0.6
    return ((norm(out) + tone) * (t / dur) ** 2.2).astype(np.float32)


def whoosh_down(dur=1.2):
    """Falling through: noise sweeping down + a pitch dive."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n).astype(np.float32)
    out = np.zeros(n, np.float32)
    k = 10
    for i in range(k):
        a, b = i * n // k, (i + 1) * n // k
        out[a:b] = band(x[a:b], 60, 6000 * (1 - i / k) + 200)
    dive = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, dur], [420, 40])) / SR)
    e = np.interp(t, [0, dur * 0.2, dur], [0, 1, 0.0])
    return norm((norm(out) + 0.5 * dive) * e)


def tinnitus(dur, f=6200):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.interp(t, [0, 0.05, dur], [0, 1, 0])).astype(np.float32)


def heartbeat(n_beats, period, f=52):
    one = int(0.32 * SR)
    t = np.arange(one) / SR
    b = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05)
    b2 = np.zeros_like(b)
    d = int(0.16 * SR)
    b2[d:] = 0.7 * b[: one - d]
    beat = norm(band((b + b2).astype(np.float32), 25, 160))
    out = np.zeros(int((n_beats * period + 0.5) * SR), dtype=np.float32)
    for i in range(n_beats):
        i0 = int(i * period * SR)
        out[i0:i0 + one] += beat
    return out


def breath(dur=1.4, inhale=False):
    n = int(dur * SR)
    x = norm(band(rng.normal(0, 1, n).astype(np.float32), 250, 2600))
    pts = [(0, 0), (dur * 0.7, 1), (dur, 0)] if inhale else [(0, 0), (0.08, 1), (dur * 0.5, 0.7), (dur, 0)]
    return (x * env(n, pts)).astype(np.float32)


def panting(amb, t0, t1, period, gain_db):
    t = t0
    inh = True
    while t < t1:
        d = period * (0.42 if inh else 0.58)
        place(amb, stereo(breath(d * 1.1, inhale=inh), 0.05), t, db(gain_db + (0 if inh else 2)))
        t += d
        inh = not inh


def cluster(dur, notes=(55.0, 58.3, 82.4, 87.3), trem=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for i, f in enumerate(notes):
        x += np.sin(2 * np.pi * f * t + i) * (1 + 0.3 * np.sin(2 * np.pi * (0.2 + 0.07 * i) * t))
        x += 0.3 * np.sin(2 * np.pi * f * 2.003 * t)
    if trem:
        x *= 1 - trem * 0.5 * (1 + np.sin(2 * np.pi * 7 * t))
    return norm(x * np.interp(t, [0, dur * 0.3, dur * 0.8, dur], [0, 1, 1, 0]))


def sting(dur=2.2):
    """High dissonant bowed cluster for the sight of the thing."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for f in (1480, 1568, 1661, 2217):
        x += np.sin(2 * np.pi * f * t + 4 * np.sin(2 * np.pi * 5.5 * t)) * 0.25
    x += band(rng.normal(0, 1, n).astype(np.float32), 1200, 5000) * 0.4
    return norm(x * np.interp(t, [0, 0.05, dur * 0.3, dur], [0, 1, 0.7, 0]))


def scrape(dur=0.45):
    """A key dragged through wallpaper: gritty, stuttering noise."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(rng.normal(0, 1, n).astype(np.float32), 1800, 7000)
    grain = (np.sin(2 * np.pi * 38 * t + 3 * np.sin(2 * np.pi * 7 * t)) > 0.2).astype(np.float32) * 0.7 + 0.3
    return norm(x * grain * np.interp(t, [0, 0.03, dur * 0.8, dur], [0, 1, 0.8, 0]))


def lowbatt():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for t0 in (0.0, 0.22):
        m = (t >= t0) & (t < t0 + 0.09)
        x[m] += np.sin(2 * np.pi * 1320 * (t[m] - t0)) * np.exp(-(t[m] - t0) / 0.05)
    return norm(x)


def buzz(dur):
    """A phone vibrating in your hand: bursts of 0.5 s every second, a rough 170 Hz motor."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.6 + np.sin(2 * np.pi * 344 * t) * 0.3
    x = band(x.astype(np.float32), 80, 2500)
    gate = ((t % 1.0) < 0.5).astype(np.float32)
    gate = np.convolve(gate, np.ones(480) / 480, mode="same")
    wob = 0.8 + 0.2 * np.sin(2 * np.pi * 23 * t)
    return norm(x * gate * wob)


def drip():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    f = np.interp(t, [0, 0.03], [700, 1700])
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.025)
    return norm(echo(np.stack([x, x], 1).astype(np.float32), (0.09, 0.2), (0.3, 0.15), 3000)[:, 0])


def tick():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.012) + np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.03) * 0.5
    return norm(x)


def knock():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.035) + 0.5 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.02)
    tk = rng.normal(0, 1, n) * np.exp(-t / 0.006)
    return norm(band((body + 0.6 * tk).astype(np.float32), 60, 1800))


def rattle(dur=0.5):
    """Door knob rattling."""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    k = int(0.03 * SR)
    for i in range(0, n - k, int(0.045 * SR)):
        out[i:i + k] += band(click(0.03), 1200, 6000) * rng.uniform(0.5, 1.0)
    return norm(out)


def steps_track(amb, samples, t0, t1, period, gain_db, pan=0.0, jitter=0.02, ramp=None):
    ts = t0
    i = int(rng.integers(0, 4))
    while ts < t1:
        g = gain_db
        if ramp:
            g += np.interp(ts, [t0, t1], ramp)
        s = samples[i % len(samples)] * np.array([1 - 0.35 * pan, 1 + 0.35 * pan], dtype=np.float32)
        place(amb, s, ts + rng.uniform(-jitter, jitter), db(g))
        ts += period
        i += 1


# ============================================================================ cues per preview
def voice_band(x):
    """Zero-phase 250 Hz .. 5 kHz part of x, soft edges (x minus it is exactly the rest)."""
    m = int(2 ** math.ceil(math.log2(len(x))))
    X = np.fft.rfft(x, m)
    f = np.fft.rfftfreq(m, 1 / SR) + 1e-6
    X *= 1 / (1 + (250 / f) ** 6) / (1 + (f / 5000) ** 6)
    return np.fft.irfft(X, m)[: len(x)].astype(np.float32)


