#!/usr/bin/env python3
"""ARQUIVO 002 — O CURUPIRA: sound design and mix (narration-led, restrained, analog).

Layers: narration + three character voices (ElevenLabs), low drone, TV static, night forest
bed (library ambience + synthesised crickets), footsteps in mud/grass, the Curupira's
whistle (synthesised glides from several directions), flame crackle, a muffled distant
shot, tape/paper foley, signal clicks, two music beds (bundled library, CC-BY Kevin MacLeod).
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
rng = np.random.default_rng(2002)
NARR_LUFS = -30.0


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


def film(amb, n, dur):
    L = lambda *p: os.path.join(LIB, *p)
    L2 = lambda *p: os.path.join(LIB2, *p)
    g = [decode(L("kenney-interface/glitch_00%d.ogg" % i)) for i in (1, 2, 3, 4)]
    creak = [decode(L("kenney-rpg/creak1.ogg"), "lowpass=f=3500"), decode(L("kenney-rpg/creak2.ogg"), "lowpass=f=3500")]
    wood = decode(L("kenney-impact/impactWood_heavy_000.ogg"), "lowpass=f=1500")
    grass = [decode(L2(NAT, "Footstep/FootstepGrass0%d.wav" % i)) for i in (1, 2, 3, 4)]
    mud = [decode(L2(NAT, "Footstep/FootstepGrass0%d.wav" % i), "lowpass=f=1800") for i in (1, 2, 3, 4)]
    fol = [decode(L2(NAT, "Foliage/Foliage0%d.wav" % i)) for i in (1, 2, 3)]
    nat = decode(L(NAT, "Ambient/AmbientNatureOutside.wav"), "lowpass=f=6000")
    darkest = decode(L("music/bgm-darkest-child.mp3"), "lowpass=f=2200")
    heart = decode(L2("music/bgm-heartbreaking.mp3"), "lowpass=f=3200")

    def bed(sig, t0, t1, gain, fi=1.0, fo=1.0, src_off=0.0):
        d = t1 - t0
        m = sig[int(src_off * SR): int(src_off * SR) + int(d * SR)]
        place(amb, m * env(len(m), [(0, 0), (fi, 1), (d - fo, 1), (d, 0)])[:, None], t0, db(gain))

    # ---- cuts: dry signal click on every shot change (not into the silence or after the end)
    for i, sh in enumerate(TL.SHOTS):
        t0 = sh["start"]
        if t0 < 1.0 or t0 in (93.4, 94.4):
            continue
        place(amb, g[i % 4], t0, db(-18))
        place(amb, stereo(click()), t0, db(-27))

    # ---- A01 hook: prints pressed into mud, exit beep, red ring, reversal, typing, stamp
    for i in range(7):
        place(amb, stereo(squelch(), -0.3 + 0.1 * i), 1.4 + i * 0.3, db(-25))
    place(amb, stereo(beep(1150, 0.08)), 3.48, db(-31))
    thump = band(np.sin(2 * np.pi * 48 * np.arange(int(0.5 * SR)) / SR).astype(np.float32)
                 * np.exp(-np.arange(int(0.5 * SR)) / (SR * 0.12)), 20, 200)
    place(amb, stereo(thump), 4.48, db(-15))
    place(amb, g[2], 4.48, db(-17))
    rev = noise_burst(0.7, 200, 2400, [(0, 0), (0.6, 1), (0.7, 0)])
    place(amb, stereo(rev), 5.4, db(-28))
    place(amb, stereo(sub_hit(1.6, 40)), 6.0, db(-22))
    place(amb, fol[0], 7.6, db(-30))
    for i in range(8):
        place(amb, stereo(band(click(0.025), 1200, 6000), 0.1), 9.24 + i * 0.083, db(-25))
    place(amb, wood, 10.2, db(-18))

    # ---- A02 1560: tape rewind, tape hiss, pen scratches, typed quote, underline
    place(amb, stereo(rewind(1.1)), 11.0, db(-30))
    hb = band(rng.normal(0, 1, int(11.2 * SR)).astype(np.float32), 2500, 11000)
    hb /= np.abs(hb).max()
    place(amb, stereo(hb * env(len(hb), [(0, 0), (0.4, 1), (10.8, 1), (11.2, 0)])), 10.8, db(-38))
    for i in range(7):
        place(amb, stereo(scratch(0.42), 0.15), 12.6 + i * 0.35, db(-36))
    place(amb, stereo(scratch(0.35), 0.2), 13.1, db(-34))
    for i in range(38):
        place(amb, stereo(band(click(0.02), 1500, 6000), 0.1), 16.5 + i * 0.055 + rng.uniform(0, 0.015), db(-31))
    place(amb, stereo(scratch(0.25), 0.1), 20.6, db(-33))
    bed(darkest, 11.2, 22.2, -32, 2.0, 0.8, 3.0)

    # ---- A03 identification: the hair ignites; arrows; the trail
    place(amb, stereo(noise_burst(0.6, 300, 4000, [(0, 0), (0.1, 1), (0.6, 0)])), 23.86, db(-25))
    cr = crackle(3.7)
    place(amb, stereo(cr * env(len(cr), [(0, 0), (0.1, 1), (3.3, 0.8), (3.7, 0)])), 23.92, db(-32))
    place(amb, stereo(beep(880, 0.08)), 26.32, db(-31))
    place(amb, stereo(beep(660, 0.12)), 26.64, db(-30))
    for i in range(8):
        place(amb, stereo(squelch(), 0.1), 27.75 + i * 0.21, db(-31))
    steps_track(amb, mud, 29.4, 32.3, 0.55, -30)
    place(amb, stereo(thump), 30.52, db(-21))

    # ---- night forest bed: A04 to A08 (thins out before the whisper)
    nb = loop(nat, 48.4)
    nb_env = env(len(nb), [(0, 0), (1.0, 1), (44.6 - 32.4, 1), (45.4 - 32.4, 0.7), (75.0 - 32.4, 0.7),
                           (77.3 - 32.4, 0.0), (48.4, 0.0)])
    place(amb, nb * nb_env[:, None], 32.4, db(-28))
    cdur = 80.6 - 32.4
    c_env = env(int(cdur * SR), [(0, 0.0), (1.0, 1.0), (38.0 - 32.4, 1.0), (38.3 - 32.4, 0.1), (40.0 - 32.4, 0.1),
                                 (41.0 - 32.4, 0.8), (76.4 - 32.4, 0.8), (77.2 - 32.4, 0.0), (cdur, 0.0)])
    for pan, gg in ((-0.7, -40), (0.6, -42), (0.1, -45)):
        place(amb, crickets(cdur, pan) * c_env[:, None], 32.4, db(gg))

    # ---- A04 the law of the forest
    place(amb, stereo(crackle(1.6) * env(int(1.6 * SR), [(0, 0), (0.3, 1), (1.3, 1), (1.6, 0)]), -0.1), 32.95, db(-35))
    place(amb, stereo(sub_hit(2.0, 38)), 32.9, db(-25))
    place(amb, fol[1], 34.6, db(-27))
    place(amb, stereo(click(0.04), -0.5), 34.95, db(-24))        # the rifle is cocked
    place(amb, stereo(gunshot(), -0.2), 35.56, db(-14))
    for t0 in (36.48, 36.9, 37.3):
        place(amb, stereo(thump), t0, db(-23))
        place(amb, stereo(band(click(0.03), 800, 4000)), t0, db(-25))
    # the whistle around the hunter
    for t0, d, pan, gg, fs in ((38.3, 1.55, -0.8, -24, (1650, 2300, 1950)), (38.55, 1.3, 0.8, -26, (1800, 2450, 2100)),
                              (38.85, 1.0, -0.3, -28, (1550, 2150, 1800)), (39.0, 0.9, 0.4, -27, (1900, 2600, 2200))):
        w = whistle(d, *fs)
        place(amb, stereo(echo(w, (0.11, 0.23), (0.3, 0.15)), pan), t0, db(gg - 3))
    # walking in circles (steps keep going, then fade with the signal)
    steps_track(amb, grass, 40.0, 43.4, 0.5, -27, fade_out=(42.2, 43.4))
    st = static(1.6)
    place(amb, stereo(st * env(len(st), [(0, 0), (1.2, 1), (1.6, 0)])), 42.4, db(-28))
    place(amb, stereo(beep(440, 0.25)), 43.52, db(-30))

    # ---- A05 three hunters before dawn
    place(amb, stereo(beep(1150, 0.08)), 44.62, db(-30))
    for k, (off, pan) in enumerate(((0.0, 0.3), (0.17, 0.0), (0.35, -0.3))):
        steps_track(amb, grass, 45.5, 54.4, math.pi / 6.0, -28 - k, pan, offset=off)
    for i in range(6):
        place(amb, stereo(beep(1300, 0.05)), 49.3 + i * 0.27, db(-34))
    place(amb, stereo(sub_hit(3.0, 36)), 51.6, db(-24))
    place(amb, stereo(heartbeat(4, 0.42, 70)), 53.0, db(-31))
    bed(darkest, 45.0, 55.4, -33, 2.0, 0.6, 22.0)

    # ---- A06 the small prints (flashlight on the mud)
    place(amb, stereo(band(click(0.03), 1500, 6000), 0.3), 55.5, db(-22))
    steps_track(amb, mud, 55.8, 62.8, 0.62, -31, 0.1)
    place(amb, stereo(sub_hit(1.4, 46)), 59.88, db(-22))
    place(amb, stereo(beep(1150, 0.08)), 61.08, db(-31))

    # ---- A07 the marked tree comes back
    place(amb, stereo(rewind(0.4)), 63.4, db(-32))
    for k, (off, pan) in enumerate(((0.0, 0.3), (0.17, 0.0), (0.35, -0.3))):
        steps_track(amb, grass, 63.1, 70.3, math.pi / 6.0, -29 - k, pan, offset=off)
    for t0, gg in ((65.96, -25), (67.92, -21), (69.0, -18)):
        place(amb, creak[int(t0) % 2], t0 - 0.1, db(gg - 4))
        place(amb, stereo(sub_hit(1.2, 44)), t0, db(gg))
    bed(darkest, 63.0, 70.4, -32, 1.0, 0.3, 40.0)

    # ---- A08 dialogue: the forest goes quiet, then the whisper
    place(amb, fol[2], 74.4, db(-30))
    for t0 in (76.3, 76.9):
        place(amb, stereo(noise_burst(0.5, 400, 3000, [(0, 0), (0.12, 1), (0.5, 0)])), t0, db(-33))
    place(amb, stereo(sub_hit(3.5, 34)), 77.55, db(-20))
    rum = band(rng.normal(0, 1, int(3.0 * SR)).astype(np.float32), 25, 100)
    rum /= np.abs(rum).max()
    place(amb, stereo(rum * env(len(rum), [(0, 0), (0.6, 1), (2.4, 1), (3.0, 0)])), 77.6, db(-29))

    # ---- A09 the whistle from every side
    srcs = [(82.2, -0.9, 0), (82.5, 0.9, 1), (84.84, -0.5, 2), (85.0, 0.5, 3), (85.2, 0.0, 4), (85.35, -1.0, 5),
            (85.5, 1.0, 6)]
    for t0, pan, i in srcs:
        d = 87.4 - t0 + 0.3
        f0 = 1600 + 90 * i
        w = whistle(d, f0, f0 + 650, f0 + 380, vib=5.5 + 0.4 * i)
        place(amb, stereo(echo(w, (0.13, 0.29), (0.35, 0.18)), pan), t0, db(-32 + (3 if t0 < 84 else 0)))
    place(amb, stereo(heartbeat(9, 0.62)), 83.0, db(-28))
    rum2 = band(rng.normal(0, 1, int(5.5 * SR)).astype(np.float32), 25, 110)
    rum2 /= np.abs(rum2).max()
    place(amb, stereo(rum2 * env(len(rum2), [(0, 0.3), (5.0, 1.6), (5.5, 0.0)])), 82.0, db(-29))

    # ---- A09 the heel: near silence, flashlight, one hit, a fresh print, flames, cut
    place(amb, stereo(band(click(0.03), 1500, 6000), 0.3), 88.42, db(-22))
    place(amb, stereo(heartbeat(5, 0.95)), 88.6, db(-30))
    place(amb, stereo(sub_hit(2.2, 40)), 90.2, db(-17))
    place(amb, stereo(thump), 91.56, db(-22))
    place(amb, stereo(squelch(), 0.1), 92.75, db(-17))
    c2 = crackle(0.5, 0.01)
    place(amb, stereo(c2 * env(len(c2), [(0, 0), (0.1, 1), (0.45, 1), (0.5, 0)])), 92.92, db(-25))
    s9 = static(0.5)
    place(amb, stereo(s9 * env(len(s9), [(0, 0.1), (0.4, 1), (0.48, 1), (0.5, 0)])), 92.9, db(-16))

    # ---- A10 dawn, the survivor, the interview (music: Heartbreaking)
    nb2 = loop(nat, 12.0)
    place(amb, nb2 * env(len(nb2), [(0, 0), (0.8, 1), (5.4, 1), (6.0, 0.25), (12.0, 0.25)])[:, None], 94.4, db(-27))
    steps_track(amb, grass, 94.8, 98.4, 0.78, -29, -0.1, jitter=0.06)
    steps_track(amb, grass, 98.9, 100.3, 0.95, -31, 0.1, jitter=0.06)
    place(amb, wood, 98.32, db(-21))
    place(amb, fol[0], 98.4, db(-31))
    bed(heart, 94.6, 110.4, -28, 2.0, 1.0, 0.0)
    hb2 = band(rng.normal(0, 1, int(6.0 * SR)).astype(np.float32), 2500, 11000)
    hb2 /= np.abs(hb2).max()
    place(amb, stereo(hb2 * env(len(hb2), [(0, 0), (0.3, 1), (5.7, 1), (6.0, 0)])), 100.4, db(-39))
    place(amb, stereo(crackle(0.8, 0.003) * env(int(0.8 * SR), [(0, 0), (0.2, 1), (0.8, 0)]), 0.5), 101.04, db(-37))
    place(amb, stereo(rewind(0.3)), 103.75, db(-33))

    # ---- A11 the missing, the offering
    for t0 in (108.9, 109.25):
        place(amb, wood, t0, db(-19))
    nb3 = loop(nat, 7.4)
    place(amb, nb3 * env(len(nb3), [(0, 0), (0.8, 1), (7.0, 1), (7.4, 0.4)])[:, None], 110.2, db(-28))
    for pan, gg in ((-0.7, -41), (0.6, -43)):
        place(amb, crickets(5.2, pan) * env(int(5.2 * SR), [(0, 0), (0.6, 1), (5.0, 1), (5.2, 0)])[:, None],
              110.2, db(gg))
    place(amb, stereo(noise_burst(0.45, 800, 6000, [(0, 0), (0.03, 1), (0.45, 0)]), 0.1), 112.95, db(-28))
    place(amb, stereo(crackle(1.2, 0.002) * env(int(1.2 * SR), [(0, 0), (0.1, 1), (1.2, 0)]), 0.1), 113.1, db(-38))
    for i in range(5):
        place(amb, stereo(squelch(), 0.6 - 0.15 * i), 115.64 + i * 0.28, db(-28))
    w = whistle(1.3, 1700, 2250, 1950)
    place(amb, stereo(echo(w, (0.15, 0.32), (0.4, 0.2)), 0.5), 116.05, db(-30))
    place(amb, stereo(crackle(1.2, 0.006) * env(int(1.2 * SR), [(0, 0), (0.3, 1), (0.9, 1), (1.2, 0)]), 0.4), 115.9, db(-34))
    place(amb, stereo(sub_hit(2.0, 38)), 117.15, db(-22))
    bed(darkest, 115.5, 122.3, -31, 1.5, 0.8, 60.0)

    # ---- A12 end card, glitch, CRT power-off
    place(amb, stereo(static(0.35) * np.hanning(int(0.35 * SR))), 121.5, db(-21))
    wd = 0.5
    tt = np.arange(int(wd * SR)) / SR
    whine = np.sin(2 * np.pi * np.cumsum(np.interp(tt, [0, wd], [7800, 1800])) / SR) * np.exp(-tt / 0.2)
    place(amb, stereo(whine.astype(np.float32)), 122.0, db(-36))
    place(amb, stereo(click(0.03)), 122.48, db(-24))


def main(out_path, dur=TL.DURATION):
    n = int(dur * SR)
    amb = np.zeros((n, 2), dtype=np.float32)
    voice = np.zeros((n, 2), dtype=np.float32)
    comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
    nd = os.path.join(ROOT, "audio/narracao")

    global NARR_LUFS
    ref = [decode(os.path.join(nd, TL.TAKES[k]["file"]), "highpass=f=75,lowpass=f=9500," + comp) for k in ("s01", "s02")]
    NARR_LUFS = (lufs(ref[0]) + lufs(ref[1])) / 2
    print("narration reference loudness", round(NARR_LUFS, 2))
    for it in TL.NARRATION:
        path = os.path.join(nd, TL.TAKES[it["take"]]["file"])
        kind = it["kind"]
        if kind == "cur":
            # the Curupira: slightly higher (timing kept), thin, breathy, echoing from every side
            r = 1.07
            v = decode(path, "asetrate=%d,aresample=%d,atempo=%.6f,highpass=f=220,lowpass=f=7000,%s"
                       % (int(44100 * r), SR, 1 / r, comp))
            air = band(v, 2500, 8000)
            v = v + air * 0.4
            wet = np.zeros((v.shape[0] + int(0.6 * SR), 2), dtype=np.float32)
            wet[: v.shape[0]] += v
            for d, gl, gr in ((0.09, 0.45, 0.15), (0.17, 0.12, 0.42), (0.29, 0.25, 0.08), (0.41, 0.06, 0.22)):
                k = int(d * SR)
                wet[k:k + v.shape[0], 0] += band(v[:, 0], 300, 3500) * gl
                wet[k:k + v.shape[0], 1] += band(v[:, 1], 300, 3500) * gr
            place(voice, level(wet, NARR_LUFS - 1.0), it["start"])
        elif kind in ("h1", "h2"):
            v = decode(path, "highpass=f=80,lowpass=f=8000," + comp)
            pan = -0.25 if kind == "h1" else 0.25
            v = v * np.array([1 - 0.3 * pan, 1 + 0.3 * pan], dtype=np.float32)
            place(voice, level(v, NARR_LUFS + 0.5), it["start"])
        else:
            v = decode(path, "highpass=f=75,lowpass=f=9500," + comp)
            place(voice, level(v, NARR_LUFS), it["start"])

    # ---- low drone across the piece (pulled back in the dawn scenes)
    place(amb, stereo(drone(dur)) * env(n, [(0, 0), (0.6, 0), (2.0, 1), (93.4, 1), (94.4, 0.0), (95.5, 0.5),
                                              (110.2, 0.5), (111.5, 1), (dur - 0.4, 1), (dur, 0.3)])[:, None],
          0, db(-27))
    # ---- TV static: searching (0-1 s) and a faint bed under the hook
    st = static(dur)
    st_env = env(n, [(0, 0), (0.15, 0), (0.25, 1.0), (0.95, 1.0), (1.02, 0.06), (10.8, 0.05), (10.85, 0.0), (dur, 0.0)])
    tt = np.arange(n) / SR
    wob = np.where(tt < 1.0, 0.7 + 0.3 * np.sin(2 * np.pi * 7 * tt), 1.0)
    place(amb, stereo(st * st_env * wob), 0, db(-20))
    tw = np.sin(2 * np.pi * np.cumsum(np.interp(tt[:SR], [0, 1], [2600, 1700])) / SR) * env(SR, [(0, 0), (0.3, 1), (0.95, 1), (1, 0)])
    place(amb, stereo(tw.astype(np.float32)), 0, db(-44))
    g1 = decode(os.path.join(LIB, "kenney-interface/glitch_001.ogg"))
    place(amb, g1, 1.0, db(-14))
    place(amb, stereo(click()), 1.0, db(-24))

    film(amb, n, dur)

    # ---- duck ambience under the voices (smooth sidechain)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2 + voice[:, 1] ** 2) / 2, np.ones(2400) / 2400, mode="same"))
    duck = 1.0 - 0.45 * np.clip(vrms / (vrms.max() * 0.25 + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(4800) / 4800, mode="same").astype(np.float32)
    mix = voice + amb * duck[:, None]
    gate = env(n, [(0, 1), (93.38, 1), (93.42, 0), (94.38, 0), (94.42, 1), (122.5, 1), (122.55, 0), (dur, 0)])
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
