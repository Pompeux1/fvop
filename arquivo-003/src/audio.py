#!/usr/bin/env python3
"""SKINWALKER: sound design and mix (narration-led, cinematic, restrained).

Layers: narration + three character voices (ElevenLabs), a low drone, room tone and a clock
for the bedroom, desert wind, crickets and a coyote that fall silent, three knocks on the
glass, creaks as the thing stands up, eye-glow stings, footsteps, breath, a heartbeat,
fire, dawn birds, and two music beds (bundled library, CC-BY Kevin MacLeod).
Synthesised layers are generated with numpy.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import timeline as TL  # noqa: E402

SR = 48000
ROOT = TL.ROOT
LIB = os.path.abspath(os.path.join(ROOT, "../arquivo-001/audio/biblioteca/audio"))
LIB2 = os.path.abspath(os.path.join(ROOT, "../arquivo-001/audio/biblioteca2/audio"))
rng = np.random.default_rng(2003)
NARR_LUFS = -30.0
w, we = TL.w, TL.we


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


def level(buf, target):
    """Static gain so every take sits at the same loudness (no compression of the take itself)."""
    return buf * db(target - lufs(buf))


def db(x):
    return 10 ** (x / 20.0)


def band(x, lo=None, hi=None, slope=0.15):
    """Zero-phase FFT band filter with smooth (log-domain) edges. x: (n,) or (n,2)."""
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
    """Piecewise-linear envelope from [(t, gain), ...]."""
    t = np.arange(n) / SR
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys).astype(np.float32)


def place(buf, sig, t0, gain=1.0):
    i0 = int(round(t0 * SR))
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    i1 = min(buf.shape[0], i0 + sig.shape[0])
    if i1 > i0:
        buf[i0:i1] += sig[: i1 - i0] * gain


def stereo(x, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l * 1.414, x * r * 1.414], 1).astype(np.float32)


def click(dur=0.03):
    n = int(dur * SR)
    e = np.exp(-np.arange(n) / (SR * 0.004))
    return (rng.normal(0, 1, n) * e).astype(np.float32)


def static(dur, lo=900, hi=7000):
    n = int(dur * SR)
    x = rng.normal(0, 1, n).astype(np.float32)
    x = band(x, lo, hi)
    # crackle: sparse impulses
    imp = (rng.random(n) < 0.0009) * rng.normal(0, 6, n)
    x += band(imp.astype(np.float32), 400, 9000)
    return x / (np.abs(x).max() + 1e-9)


def knock():
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.035) + 0.5 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.02)
    tick = rng.normal(0, 1, n) * np.exp(-t / 0.006)
    x = band((body + 0.6 * tick).astype(np.float32), 60, 1800)
    return x / np.abs(x).max()


def engine(dur, f0=34.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if not np.isscalar(f0):
        f0 = np.interp(t, *zip(*f0))
    wob = 1 + 0.015 * np.sin(2 * np.pi * 0.31 * t) + 0.01 * np.sin(2 * np.pi * 1.7 * t)
    ph = 2 * np.pi * np.cumsum(f0 * wob) / SR
    x = np.zeros(n, dtype=np.float32)
    for h, a in ((1, 1.0), (2, 0.7), (3, 0.5), (4, 0.35), (6, 0.2), (8, 0.12)):
        x += (a * np.sin(h * ph + rng.uniform(0, 6))).astype(np.float32)
    rough = band(rng.normal(0, 1, n).astype(np.float32), 60, 500) * (0.6 + 0.4 * np.sin(ph * 2))
    x = x * 0.5 + rough * 1.2
    x = band(x, 30, 420)
    return x / np.abs(x).max()


def crickets(dur, pan):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    f = rng.uniform(4300, 5200)
    carrier = np.sin(2 * np.pi * f * t)
    gate = np.zeros(n, dtype=np.float32)
    tt = rng.uniform(0, 0.6)
    while tt < dur:
        for k in range(3):                      # three-pulse chirp
            i0 = int((tt + k * 0.034) * SR)
            m = int(0.022 * SR)
            if i0 + m < n:
                gate[i0:i0 + m] += np.hanning(m)
        tt += rng.uniform(0.45, 0.9)
    out = (carrier * gate).astype(np.float32)
    return stereo(band(out, 3000, 7000), pan)


def drone(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 41.2 * t) * 0.7 + np.sin(2 * np.pi * 55.0 * t + 1) * 0.45
         + np.sin(2 * np.pi * 82.4 * t) * 0.18) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t))
    air = band(rng.normal(0, 1, n).astype(np.float32), 50, 220) * 0.6
    x = (x + air).astype(np.float32)
    return x / np.abs(x).max()


def beep(f=1150, dur=0.08):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.hanning(n)).astype(np.float32)


NAT = "antoine-nature/Nature Sounds Pack"


def loop(sig, dur, xf=0.5):
    """Loop a short ambience with crossfades to the requested length."""
    n = int(dur * SR)
    m = int(xf * SR)
    out = np.zeros((n + sig.shape[0], 2), dtype=np.float32)
    w = np.ones(sig.shape[0], dtype=np.float32)
    w[:m] = np.linspace(0, 1, m)
    w[-m:] = np.linspace(1, 0, m)
    i = 0
    while i < n:
        out[i:i + sig.shape[0]] += sig * w[:, None]
        i += sig.shape[0] - m
    return out[:n]


def noise_burst(dur, lo, hi, pts):
    n = int(dur * SR)
    x = band(rng.normal(0, 1, n).astype(np.float32), lo, hi)
    x /= np.abs(x).max() + 1e-9
    return x * env(n, pts)


def heartbeat(n_beats, period, f=52):
    one = int(0.32 * SR)
    t = np.arange(one) / SR
    b = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05)
    b2 = np.zeros_like(b)
    d = int(0.16 * SR)
    b2[d:] = 0.7 * b[: one - d]
    beat = band((b + b2).astype(np.float32), 25, 160)
    beat /= np.abs(beat).max()
    out = np.zeros(int((n_beats * period + 0.5) * SR), dtype=np.float32)
    for i in range(n_beats):
        i0 = int(i * period * SR)
        out[i0:i0 + one] += beat
    return out


def sub_hit(dur=1.6, f=38):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t * (1 - 0.15 * t / dur)) * np.exp(-t / (dur * 0.35))
    x += 0.4 * band(rng.normal(0, 1, n).astype(np.float32), 30, 120) * np.exp(-t / (dur * 0.3))
    return (x / np.abs(x).max()).astype(np.float32)


def whistle(dur, f0=1750, f1=2350, f2=1900, vib=6.0, breath=0.25):
    """A long human-like whistle: glide up then settle, vibrato, a little breath noise."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.interp(t, [0, dur * 0.35, dur], [f0, f1, f2])
    f = f * (1 + 0.012 * np.sin(2 * np.pi * vib * t) * np.clip(t / 0.4, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.08 * np.sin(2 * ph)
    br = band(rng.normal(0, 1, n).astype(np.float32), 1200, 4200)
    br /= np.abs(br).max() + 1e-9
    e = env(n, [(0, 0), (0.12, 1), (dur - 0.35, 0.9), (dur, 0)])
    return ((x * (1 - breath) + br * breath) * e).astype(np.float32)


def echo(x, delays, gains, lp=3500):
    out = x.copy()
    for d, g in zip(delays, gains):
        k = int(d * SR)
        y = np.zeros_like(x)
        y[k:] = x[: len(x) - k]
        out += band(y, None, lp) * g
    return out


def crackle(dur, density=0.004):
    n = int(dur * SR)
    imp = (rng.random(n) < density) * rng.normal(0, 1, n)
    c = band(imp.astype(np.float32), 500, 5000)
    roar = band(rng.normal(0, 1, n).astype(np.float32), 70, 400)
    roar /= np.abs(roar).max() + 1e-9
    c /= np.abs(c).max() + 1e-9
    return (c + 0.35 * roar).astype(np.float32)


def gunshot():
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    crack = rng.normal(0, 1, n) * np.exp(-t / 0.012)
    tail = band(rng.normal(0, 1, n).astype(np.float32), 150, 1800) * np.exp(-t / 0.55) * 0.35
    x = band(crack.astype(np.float32), 80, 2600) + tail
    x += 0.8 * sub_hit(2.6, 42)[:n]
    x = echo(x.astype(np.float32), (0.21, 0.47, 0.8), (0.35, 0.22, 0.12), 1500)
    return x / np.abs(x).max()


def squelch():
    """A soft step in wet mud."""
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    x = band(rng.normal(0, 1, n).astype(np.float32), 120, 900) * np.exp(-t / 0.07)
    x += 0.5 * np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.05)
    return (x / np.abs(x).max()).astype(np.float32)


def rewind(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.interp(t, [0, dur], [900, 3200])
    x = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    x += band(rng.normal(0, 1, n).astype(np.float32), 2000, 9000) * 0.25
    return (x * env(n, [(0, 0), (0.1, 1), (dur - 0.1, 1), (dur, 0)])).astype(np.float32)


def scratch(dur):
    n = int(dur * SR)
    x = band(rng.normal(0, 1, n).astype(np.float32), 2500, 7000)
    x /= np.abs(x).max() + 1e-9
    t = np.arange(n) / SR
    am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 4.5 * t + rng.uniform(0, 3)))
    return (x * am * env(n, [(0, 0), (0.05, 1), (dur - 0.05, 1), (dur, 0)])).astype(np.float32)


def steps_track(amb, samples, t0, t1, period, gain_db, pan=0.0, jitter=0.02, offset=0.0, fade_out=None):
    ts = t0 + offset
    i = int(rng.integers(0, 4))
    while ts < t1:
        g = gain_db
        if fade_out:
            g += -12 * max(0.0, (ts - fade_out[0]) / max(1e-3, fade_out[1] - fade_out[0]))
        s = samples[i % len(samples)] * np.array([1 - 0.35 * pan, 1 + 0.35 * pan], dtype=np.float32)
        place(amb, s, ts + rng.uniform(-jitter, jitter), db(g))
        ts += period
        i += 1




# ============================================================================ new synth layers
def howl(dur=2.6, f0=520, f1=980, f2=760):
    """A coyote howl: a sliding, slightly broken tone with breath, then a falling tail."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.interp(t, [0, dur * 0.25, dur * 0.7, dur], [f0, f1, f1 * 0.96, f2])
    f = f * (1 + 0.02 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.5, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    br = band(rng.normal(0, 1, n).astype(np.float32), 600, 3500)
    br /= np.abs(br).max() + 1e-9
    e = env(n, [(0, 0), (0.18, 1), (dur * 0.75, 0.85), (dur, 0)])
    return band(((x * 0.8 + br * 0.2) * e).astype(np.float32), 250, 4500)


def whimper(dur=0.7, f0=980, f1=720):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.interp(t, [0, dur * 0.3, dur], [f0 * 0.92, f0, f1]) * (1 + 0.03 * np.sin(2 * np.pi * 9 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.4 * np.sin(2 * ph)
    nz = band(rng.normal(0, 1, n).astype(np.float32), 800, 3000) * 0.25
    return ((x + nz) * env(n, [(0, 0), (0.06, 1), (dur - 0.2, 0.7), (dur, 0)])).astype(np.float32) / 1.4


def sniff():
    out = np.zeros(int(0.5 * SR), dtype=np.float32)
    for k, t0 in enumerate((0.0, 0.12, 0.24)):
        place1(out, noise_burst(0.09, 1500, 6000, [(0, 0), (0.02, 1), (0.09, 0)]), t0, 0.8 - 0.2 * k)
    return out


def place1(buf, sig, t0, g=1.0):
    i0 = int(t0 * SR)
    i1 = min(len(buf), i0 + len(sig))
    if i1 > i0:
        buf[i0:i1] += sig[: i1 - i0] * g


def shimmer(dur=1.8, base=1600):
    """The eye-glow sting: a bright, detuned cluster with a tremolo."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, r in enumerate((1.0, 1.007, 1.5, 1.505, 2.01)):
        x += np.sin(2 * np.pi * base * r * t + k) / (1 + k * 0.6)
    x *= 0.7 + 0.3 * np.sin(2 * np.pi * 11 * t)
    return (x * env(n, [(0, 0), (0.03, 1), (0.4, 0.6), (dur, 0)]) / 3).astype(np.float32)


def riser(dur, lo=120, hi=4000):
    """Noise swell that opens up toward the end (pre-impact)."""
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
    return ((out / (np.abs(out).max() + 1e-9) + tone) * (t / dur) ** 2.2).astype(np.float32)


def cluster(dur, notes=(55.0, 58.3, 82.4, 87.3), trem=0.0):
    """Dark, dissonant pad (sines + gentle saw harmonics), slow fade in/out."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k, f in enumerate(notes):
        for h, a in ((1, 1.0), (2, 0.4), (3, 0.2), (4, 0.1)):
            x += a * np.sin(2 * np.pi * f * h * t * (1 + 0.002 * math.sin(k)) + k)
    if trem:
        x *= 0.75 + 0.25 * np.sin(2 * np.pi * trem * t)
    x = band(x.astype(np.float32), 40, 1200)
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def wind(dur, lo=150, hi=1400, rate=0.11):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(rng.normal(0, 1, n).astype(np.float32), lo, hi)
    x /= np.abs(x).max() + 1e-9
    am = 0.55 + 0.3 * np.sin(2 * np.pi * rate * t) + 0.15 * np.sin(2 * np.pi * rate * 2.7 * t + 1)
    return (x * am).astype(np.float32)


def glass_knock():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = knock()[: n] if len(knock()) >= n else np.pad(knock(), (0, n - len(knock())))
    ring = (np.sin(2 * np.pi * 2350 * t) + 0.6 * np.sin(2 * np.pi * 3710 * t)) * np.exp(-t / 0.09) * 0.25
    return ((x + ring) / 1.3).astype(np.float32)


def tick():
    n = int(0.04 * SR)
    t = np.arange(n) / SR
    return (band(rng.normal(0, 1, n).astype(np.float32), 2000, 7000) * np.exp(-t / 0.004)
            + np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.006) * 0.5).astype(np.float32)


def breath(dur=1.4, inhale=False):
    n = int(dur * SR)
    x = band(rng.normal(0, 1, n).astype(np.float32), 250, 2600)
    x /= np.abs(x).max() + 1e-9
    pts = [(0, 0), (dur * 0.7, 1), (dur, 0)] if inhale else [(0, 0), (0.08, 1), (dur * 0.5, 0.7), (dur, 0)]
    return (x * env(n, pts)).astype(np.float32)


def birds(dur, density=1.0):
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    tt = rng.uniform(0, 0.5)
    while tt < dur - 0.4:
        k = int(rng.integers(2, 5))
        f0 = rng.uniform(2800, 4600)
        for j in range(k):
            m = int(rng.uniform(0.05, 0.11) * SR)
            t = np.arange(m) / SR
            f = np.interp(t, [0, t[-1]], [f0 * rng.uniform(0.9, 1.1), f0 * rng.uniform(1.15, 1.4)])
            c = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m)
            place1(out, c.astype(np.float32), tt + j * 0.13, rng.uniform(0.4, 1.0))
        tt += rng.uniform(0.7, 2.2) / density
    return out


def rattle(dur=0.5):
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    for t0 in np.arange(0, dur - 0.05, 0.06):
        place1(out, click(0.03) * 0.6 + band(click(0.03), 800, 3000), t0 + rng.uniform(0, 0.01), rng.uniform(0.5, 1))
    return out


# ============================================================================ the edit, in sound
NAT = "antoine-nature/Nature Sounds Pack"


def design(amb, n, dur):
    L = lambda *p: os.path.join(LIB, *p)  # noqa: E731
    L2 = lambda *p: os.path.join(LIB2, *p)  # noqa: E731
    creak = [decode(L("kenney-rpg/creak1.ogg"), "lowpass=f=3000"), decode(L("kenney-rpg/creak2.ogg"), "lowpass=f=3000")]
    creak_lo = [decode(L("kenney-rpg/creak1.ogg"), "asetrate=33075,aresample=48000,lowpass=f=1800"),
                decode(L("kenney-rpg/creak2.ogg"), "asetrate=33075,aresample=48000,lowpass=f=1800")]
    wood = decode(L("kenney-impact/impactWood_heavy_000.ogg"), "lowpass=f=1500")
    steps = [decode(L2(NAT, "Footstep/FootstepGrass0%d.wav" % i)) for i in (1, 2, 3, 4)]
    heavy = [decode(L2(NAT, "Footstep/FootstepGrass0%d.wav" % i), "asetrate=36000,aresample=48000,lowpass=f=900")
             for i in (1, 2)]
    nat = decode(L(NAT, "Ambient/AmbientNatureOutside.wav"), "lowpass=f=5000")
    darkest = decode(L("music/bgm-darkest-child.mp3"), "lowpass=f=2400")
    heart = decode(L2("music/bgm-heartbreaking.mp3"), "lowpass=f=3400")

    def bed(sig, t0, t1, gain, fi=1.0, fo=1.0, src_off=0.0):
        d = t1 - t0
        m = sig[int(src_off * SR): int(src_off * SR) + int(d * SR)]
        if m.ndim == 1:
            m = np.stack([m, m], 1)
        place(amb, m * env(len(m), [(0, 0), (fi, 1), (max(fi, d - fo), 1), (d, 0)])[:, None], t0, db(gain))

    S = {s["id"]: s for s in TL.SHOTS}
    st = lambda k: S[k]["start"]  # noqa: E731
    en = lambda k: S[k]["end"]  # noqa: E731

    # ---------------------------------------------------------------- HOOK (bedroom, 3 a.m.)
    room = band(rng.normal(0, 1, int(32 * SR)).astype(np.float32), 60, 400)
    room /= np.abs(room).max()
    bed(stereo(room), 0, TL.TITLE_IN, -40, 0.6, 0.2)
    bed(loop(nat, 32), 0, st("h2-porta") + 0.6, -34, 0.8, 0.8)                  # night outside the window
    for k in np.arange(0.5, TL.TITLE_IN - 0.4, 1.0):                             # bedside clock
        if not (w("n02", 8) - 0.2 < k < w("n02", 13) + 0.6):
            place(amb, stereo(tick(), 0.4), k, db(-36))
    place(amb, stereo(cluster(6.0, (49.0, 51.9)), 0) * env(int(6 * SR), [(0, 0), (2.5, 1), (6, 0)])[:, None],
          w("n01", 12) - 1.0, db(-24))                                            # "observado"
    # the dog stands up: wooden creaks + a rising dissonance
    r0, r1 = w("n02", 8), w("n02", 13)
    place(amb, creak_lo[0], r0 - 0.1, db(-20))
    place(amb, creak_lo[1], r0 + (r1 - r0) * 0.55, db(-21))
    place(amb, creak[0], r1 - 0.05, db(-22))
    d = r1 - r0 + 2.5
    place(amb, stereo(cluster(d, (55.0, 58.3, 77.8, 116.5), 0.3)) * env(int(d * SR), [(0, 0), (d - 2.4, 1), (d, 0)])[:, None],
          r0, db(-18))
    place(amb, stereo(sub_hit(2.0, 34)), r1 + 0.1, db(-20))
    # the eyes light up
    place(amb, stereo(shimmer(2.2, 1550), -0.1), w("n03", 1) - 0.05, db(-27))
    place(amb, stereo(sub_hit(1.6, 40)), w("n03", 1) - 0.05, db(-19))
    # faking sleep: a held breath, a heartbeat
    hb = heartbeat(10, 0.62)
    place(amb, stereo(hb), st("h3-fingindo") - 1.2, db(-20))
    # the cold nose on his hand: sniffing, a small whimper, trembling
    place(amb, stereo(sniff(), -0.3), w("n04", 3) - 0.1, db(-22))
    place(amb, stereo(sniff(), -0.3), w("n04", 5) - 0.05, db(-20))
    place(amb, stereo(whimper(0.8, 1000, 760), -0.2), w("n04", 12) + 0.05, db(-27))
    place(amb, stereo(whimper(0.6, 920, 700), -0.2), w("n04", 14) + 0.25, db(-30))
    # the question, then black, then the title
    rd = TL.TITLE_IN - w("n05", 0) + 0.05
    place(amb, stereo(riser(rd)), w("n05", 0), db(-20))
    place(amb, stereo(sub_hit(3.2, 32)), TL.TITLE_IN, db(-14))
    place(amb, wood, TL.TITLE_IN, db(-16))
    place(amb, stereo(shimmer(2.6, 1200)), TL.TITLE_IN + 0.3, db(-30))

    # ---------------------------------------------------------------- music bed 1 (title .. legend)
    bed(darkest, TL.TITLE_IN + 0.2, en("l3-voz-olhar") - 0.3, -24, 2.5, 2.0, src_off=0.0)

    # ---------------------------------------------------------------- BACKSTORY
    # b1 desert at sunset: wind, a truck up the dirt road
    bed(stereo(wind(en("b2-vizinho") - st("b1-rancho") + 1, 150, 1600)), st("b1-rancho"), en("b2-vizinho") + 1, -30, 1.0, 1.5)
    td = en("b1-rancho") - st("b1-rancho")
    eng = engine(td, [(0, 30), (td * 0.6, 38), (td, 33)])
    place(amb, stereo(eng * env(len(eng), [(0, 0), (1, 0.6), (td * 0.65, 1), (td, 0)])), st("b1-rancho"), db(-24))
    grav = band(rng.normal(0, 1, int(td * SR)).astype(np.float32), 300, 2500)
    place(amb, stereo(grav / np.abs(grav).max() * env(len(grav), [(0, 0), (1.5, 0.5), (td * 0.65, 1), (td, 0)])),
          st("b1-rancho"), db(-36))
    # b2 the old neighbour walks up; Thor's ears go down
    steps_track(amb, steps, w("n07", 8), w("n07", 11), 0.62, -28, pan=0.4)
    place(amb, stereo(whimper(0.9, 760, 600), 0.0), w("n07", 12) + 0.4, db(-32))
    for i in range(3):
        place(amb, crickets(en("b3-aviso") - st("b2-vizinho"), -0.6 + i * 0.6), st("b2-vizinho"), db(-42))
    # b4 night: crickets loud, a coyote howling; the coyote stops on "pararam", the crickets on "calaram"
    b4a, b4b = st("b4-silencio"), en("b4-silencio")
    stop_c = w("n08", 8)
    stop_k = w("n08", 13) + 0.2
    for i in range(5):
        c = crickets(b4b - b4a + 1, -0.8 + i * 0.4)
        c = c * env(len(c), [(0, 0), (0.6, 1), (stop_k - b4a, 1), (stop_k - b4a + 0.15, 0), (len(c) / SR, 0)])[:, None]
        place(amb, c, b4a, db(-33))
    hw = howl(2.4)
    place(amb, echo(stereo(hw, -0.5), (0.31, 0.62), (0.3, 0.14), 2500), b4a + 0.1, db(-27))
    hw2 = howl(3.4, 560, 1040, 820)
    cut = stop_c - (b4a + 2.4)
    hw2 = hw2[: max(1, int(cut * SR))]
    hw2 = hw2 * env(len(hw2), [(0, 1), (len(hw2) / SR - 0.06, 1), (len(hw2) / SR, 0)])
    place(amb, stereo(hw2, -0.4), b4a + 2.4, db(-27))
    bed(stereo(wind(b4b - b4a + 2, 120, 900, 0.07)), b4a, b4b + 1.5, -34, 1.0, 1.5)
    # silence after the crickets die: only the drone (handled by the drone envelope); then three knocks
    for k in (0.04, 0.38, 0.72):
        place(amb, stereo(glass_knock(), 0.15), w("n08", 20) + k, db(-11))
    place(amb, stereo(sub_hit(1.4, 46)), w("n08", 23), db(-22))
    # b6 the voice at the door: interior room tone, a creak of the floor as he walks up
    bed(stereo(room[: int(10 * SR)]), st("b6-voz"), en("b6-voz"), -38, 0.5, 0.5)
    place(amb, creak[1], st("b6-voz") + 0.6, db(-28))
    place(amb, rattle(0.4) * 0.6, w("d09", 4) + 0.1, db(-30))
    place(amb, stereo(cluster(5.0, (61.7, 65.4)), 0) * env(int(5 * SR), [(0, 0), (2, 1), (5, 0)])[:, None],
          TL.START["d09"] + 0.2, db(-22))
    # b7 the phone: a message tick, a whoosh to the map, a low hit on "oito mil"
    place(amb, stereo(tick(), 0), w("n10", 4) - 0.05, db(-28))
    place(amb, stereo(noise_burst(0.8, 300, 5000, [(0, 0), (0.5, 1), (0.8, 0)])), w("n10", 10) - 0.5, db(-30))
    place(amb, stereo(sub_hit(2.0, 36)), w("n10", 13), db(-17))

    # ---------------------------------------------------------------- LEGEND
    bed(stereo(wind(en("l1-nome") - st("l1-nome") + 1, 100, 700, 0.05)), st("l1-nome"), en("l1-nome") + 0.5, -32, 1.0, 1.0)
    place(amb, stereo(sub_hit(2.6, 34)), w("n11", 16) - 0.05, db(-18))
    place(amb, stereo(shimmer(2.4, 1300)), w("n11", 16), db(-31))
    l2a, l2b = st("l2-pele"), en("l2-pele")
    fire = crackle(l2b - l2a + 1)
    place(amb, stereo(fire) * env(len(fire), [(0, 0), (0.6, 1), (l2b - l2a, 1), (l2b - l2a + 1, 0)])[:, None], l2a, db(-27))
    place(amb, stereo(noise_burst(1.2, 200, 3000, [(0, 0), (0.9, 1), (1.2, 0)])), w("n12", 18) - 0.8, db(-30))
    place(amb, stereo(riser(1.4, 100, 2500)), w("n12", 25) - 1.4, db(-24))
    place(amb, stereo(sub_hit(2.2, 36)), w("n12", 25), db(-18))
    for k, c in enumerate(creak_lo):
        place(amb, c, w("n12", 25) + 0.15 + 0.35 * k, db(-20))
    place(amb, wood, w("n12", 25), db(-20))
    # l3 the voice and the gaze: a pulse, then a riser into the flash on "entrar"
    tf = w("n13", 25)
    place(amb, stereo(cluster(tf - w("n13", 0), (73.4, 77.8), 4.0)) * env(int((tf - w("n13", 0)) * SR),
          [(0, 0), (1.5, 0.7), (tf - w("n13", 0), 1)])[:, None], w("n13", 0), db(-24))
    place(amb, stereo(riser(tf - w("n13", 14))), w("n13", 14), db(-19))
    place(amb, stereo(sub_hit(3.0, 30)), tf, db(-14))
    place(amb, stereo(shimmer(1.8, 1800)), tf, db(-26))

    # ---------------------------------------------------------------- COMBAT (the rules, applied)
    for i, k in enumerate((w("n14", 6), w("n14", 8), w("n14", 12))):
        place(amb, stereo(beep(660 + 110 * i, 0.09)), k + 0.05, db(-31))
    place(amb, creak_lo[0], w("n15", 4) - 0.1, db(-22))                        # the floor gives
    for k, tt in enumerate((w("n15", 10), w("n15", 11) + 0.15)):                 # "Um." "Depois outro."
        place(amb, heavy[k % 2], tt - 0.02, db(-9))
        place(amb, creak[k % 2], tt + 0.05, db(-27))
    hb2 = heartbeat(22, 0.55)
    place(amb, stereo(hb2 * env(len(hb2), [(0, 0), (1.5, 1), (len(hb2) / SR - 2, 1), (len(hb2) / SR, 0)])),
          w("n15", 4), db(-17))
    for tb in (w("n15", 15) - 0.15, w("n15", 15) + 0.85, TL.START["d15"] + 0.05):
        place(amb, stereo(breath(1.3)), tb, db(-24))
    place(amb, stereo(cluster(8.0, (46.2, 48.9, 69.3), 0.0)) * env(int(8 * SR), [(0, 0), (2, 1), (6.5, 1), (8, 0)])[:, None],
          w("n15", 13) - 1.0, db(-20))
    # dawn: Thor held tight, the sky clears, birds
    bed(heart, st("c4-amanhecer") + 0.3, en("d3-partida") + 0.5, -24, 3.0, 2.5, src_off=0.0)
    bed(stereo(birds(en("d1-unhas") - w("n16", 10) + 1, 0.7), 0.2), w("n16", 10), en("d1-unhas") + 0.5, -33, 2.0, 1.5)
    place(amb, stereo(whimper(0.8, 820, 650)), w("n16", 3) + 0.3, db(-32))

    # ---------------------------------------------------------------- MORNING
    place(amb, creak[1], st("d1-unhas") + 0.15, db(-23))
    place(amb, stereo(scratch(0.9), -0.1), w("n17", 8) + 0.05, db(-26))
    place(amb, stereo(sub_hit(1.8, 42)), w("n17", 13), db(-20))
    bed(stereo(wind(en("d2-pegadas") - st("d2-pegadas") + 1, 200, 1800, 0.09)), st("d2-pegadas"), en("d2-pegadas") + 0.4,
        -31, 0.8, 1.0)
    place(amb, stereo(riser(1.2, 100, 2200)), w("n18", 17) - 1.2, db(-26))
    place(amb, stereo(sub_hit(2.4, 36)), w("n18", 17), db(-18))
    place(amb, stereo(shimmer(2.0, 1450)), w("n18", 17), db(-30))
    # the truck leaves
    dd = w("n19", 8) - st("d3-partida")
    eng2 = engine(dd + 0.5, [(0, 36), (dd, 31)])
    place(amb, stereo(eng2 * env(len(eng2), [(0, 0), (0.4, 1), (dd, 0.25), (dd + 0.5, 0)])), st("d3-partida"), db(-24))

    # ---------------------------------------------------------------- ENDING (the circle closes)
    e1a = st("e1-porta")
    for k in np.arange(e1a + 0.5, en("e2-cama") - 0.2, 1.0):
        place(amb, stereo(tick(), 0.4), k, db(-35))
    place(amb, creak_lo[1], w("n20", 15) - 0.1, db(-17))
    dd = w("n20", 21) - w("n20", 15)
    place(amb, stereo(cluster(dd + 0.4, (55.0, 58.3, 77.8, 116.5), 0.5)) * env(int((dd + 0.4) * SR),
          [(0, 0), (dd, 1), (dd + 0.4, 0)])[:, None], w("n20", 15), db(-19))
    place(amb, stereo(shimmer(1.5, 1550)), w("n20", 8), db(-31))
    place(amb, stereo(whimper(0.9, 980, 720), -0.1), w("n20", 21) + 0.6, db(-26))
    place(amb, stereo(sub_hit(3.4, 30)), st("e3-fim"), db(-15))
    place(amb, wood, st("e3-fim"), db(-17))
    bed(darkest, st("e3-fim") + 0.3, dur, -27, 0.6, 1.2, src_off=60.0)


def drone_env(n):
    return env(n, [(0, 0), (0.8, 0.35), (w("n02", 8), 0.6), (TL.TITLE_IN - 0.05, 1.0), (TL.TITLE_IN, 0.0),
                   (TL.TITLE_IN + 0.4, 0.5), (w("n08", 13), 0.5), (w("n08", 14), 1.0), (w("n09", 0), 0.8),
                   (w("n13", 14), 0.8), (w("n13", 25), 1.0), (w("n14", 0), 0.6), (w("n15", 13), 1.0),
                   (w("n16", 10), 0.6), (w("n17", 0), 0.2), (w("n20", 0), 0.3), (w("n20", 21), 1.0),
                   (TL.SHOTS[-1]["start"], 0.6), (TL.DURATION, 0.0)])


def main(out_path, dur=TL.DURATION):
    n = int(dur * SR)
    amb = np.zeros((n, 2), dtype=np.float32)
    voice = np.zeros((n, 2), dtype=np.float32)
    comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
    tempo = "atempo=%.4f" % TL.ATEMPO
    nd = os.path.join(ROOT, "audio/narracao")

    global NARR_LUFS
    ref = [decode(os.path.join(nd, TL.TAKES[k]["file"]), "highpass=f=75,lowpass=f=9500," + comp) for k in ("n06", "n11")]
    NARR_LUFS = (lufs(ref[0]) + lufs(ref[1])) / 2
    print("narration reference loudness", round(NARR_LUFS, 2))
    for it in TL.NARRATION:
        path = os.path.join(nd, TL.TAKES[it["take"]]["file"])
        kind = it["kind"]
        if kind == "old":
            # the old neighbour: warm, a little distance (porch, open air)
            v = decode(path, tempo + ",highpass=f=90,lowpass=f=6500," + comp)
            v = echo(v, (0.07, 0.15), (0.12, 0.06), 2500)
            place(voice, level(v, NARR_LUFS + 0.3), it["start"])
        elif kind == "mom":
            # the mother's voice through a door: muffled, warm... with something underneath it
            v = decode(path, tempo + ",highpass=f=140,lowpass=f=3800," + comp)
            low = decode(path, tempo + ",asetrate=35280,aresample=48000,atempo=1.25,highpass=f=80,lowpass=f=1500")
            m = min(len(v), len(low))
            v = v[:m] + low[:m] * 0.22
            v = echo(v, (0.11, 0.23, 0.37), (0.22, 0.12, 0.06), 2000)
            place(voice, level(v, NARR_LUFS - 0.5), it["start"])
        elif kind == "whisper":
            # right next to his face: close, breathy, the doubled low layer again
            v = decode(path, tempo + ",highpass=f=160,lowpass=f=9000," + comp)
            low = decode(path, tempo + ",asetrate=35280,aresample=48000,atempo=1.25,highpass=f=80,lowpass=f=1200")
            m = min(len(v), len(low))
            v = v[:m] + low[:m] * 0.3 + band(v[:m], 3000, 9000) * 0.5
            v = echo(v, (0.05, 0.11), (0.2, 0.1), 3000)
            place(voice, level(v, NARR_LUFS - 1.5), it["start"])
        else:
            v = decode(path, tempo + ",highpass=f=75,lowpass=f=9500," + comp)
            place(voice, level(v, NARR_LUFS), it["start"])

    place(amb, stereo(drone(dur)) * drone_env(n)[:, None], 0, db(-26))
    design(amb, n, dur)

    # ---- duck ambience under the voices (smooth sidechain)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2 + voice[:, 1] ** 2) / 2, np.ones(2400) / 2400, mode="same"))
    duck = 1.0 - 0.45 * np.clip(vrms / (vrms.max() * 0.25 + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(4800) / 4800, mode="same").astype(np.float32)
    mix = voice + amb * duck[:, None]
    # hard silences: the black before the title, and after "entrar em você"
    tf = w("n13", 25)
    gate = env(n, [(0, 1), (TL.TITLE_IN - 0.32, 1), (TL.TITLE_IN - 0.3, 0.0), (TL.TITLE_IN - 0.01, 0.0),
                   (TL.TITLE_IN, 1), (dur, 1)])
    mix *= gate[:, None]
    mix /= np.abs(mix).max() / 0.89
    tmp = out_path + ".raw.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0",
                    tmp], input=mix.astype(np.float32).tobytes(), check=True)
    meas = subprocess.run(["ffmpeg", "-v", "info", "-i", tmp, "-af",
                           "loudnorm=I=-16:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    af = ("loudnorm=I=-16:TP=-1.5:LRA=20:linear=true:measured_I={input_i}:measured_TP={input_tp}:"
          "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}").format(**m)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af + ",alimiter=limit=0.84:level=false",
                    "-ar", str(SR), "-c:a", "pcm_s24le", out_path], check=True)
    os.remove(tmp)
    print("audio:", out_path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out/_audio.wav"))
