#!/usr/bin/env python3
"""ARQUIVO 001 — sound design and mix (narration-led, restrained, analog).

Layers: narration (ElevenLabs takes, light 'old recording' band-limit), low drone, TV static,
truck engine, distant crickets, three muffled knocks, signal clicks, faint eerie music bed
(bundled library: Darkest Child, CC-BY Kevin MacLeod), tape hiss at the scene-03 transition.
Synthesised layers are generated here with numpy (no external samples).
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
LIB = os.path.join(ROOT, "audio/biblioteca/audio")
rng = np.random.default_rng(1974)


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


LIB2 = os.path.join(ROOT, "audio/biblioteca2/audio")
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


def film_rest(amb, n, dur):
    """Scenes 03-11 (the approved first 20 s above are untouched)."""
    L = lambda *p: os.path.join(LIB, *p)
    L2 = lambda *p: os.path.join(LIB2, *p)
    g = [decode(L("kenney-interface/glitch_00%d.ogg" % i)) for i in (1, 2, 3, 4)]
    creak = [decode(L("kenney-rpg/creak1.ogg"), "lowpass=f=3500"), decode(L("kenney-rpg/creak2.ogg"), "lowpass=f=3500")]
    steps = [decode(L2(NAT, "Footstep/FootstepGrass0%d.wav" % i)) for i in (1, 2, 3, 4)]
    fol = [decode(L2(NAT, "Foliage/Foliage0%d.wav" % i)) for i in (1, 2, 3)]
    nat = decode(L(NAT, "Ambient/AmbientNatureOutside.wav"), "lowpass=f=6000")
    darkest = decode(L("music/bgm-darkest-child.mp3"), "lowpass=f=2200")
    heart = decode(L2("music/bgm-heartbreaking.mp3"), "lowpass=f=3200")

    # cuts: a dry signal click on every shot change (none into the silence / after the power-off)
    for i, sh in enumerate(TL.SHOTS):
        t0 = sh["start"]
        if t0 < 20 or t0 in (106.4, 134.9):
            continue
        place(amb, g[i % 4], t0, db(-17))
        place(amb, stereo(click()), t0, db(-26))

    # ---- 03-04 old recording: tape hiss + flutter bed, melancholic music (cut on "fugiram")
    hb = band(rng.normal(0, 1, int(24.6 * SR)).astype(np.float32), 2500, 11000)
    hb /= np.abs(hb).max()
    hb *= (1 + 0.25 * np.sin(2 * np.pi * 0.8 * np.arange(len(hb)) / SR)).astype(np.float32)
    place(amb, stereo(hb * env(len(hb), [(0, 0), (0.4, 1), (24.2, 1), (24.6, 0)])), 19.6, db(-37))
    m_dur = 41.3 - 19.9
    hm = heart[: int(m_dur * SR)] * env(int(m_dur * SR), [(0, 0), (2.0, 1), (m_dur - 0.03, 1), (m_dur, 0)])[:, None]
    place(amb, hm, 19.9, db(-27))
    # slow, discreet heartbeat of the sick farmer
    place(amb, stereo(heartbeat(6, 1.45)), 20.4, db(-29))
    # "Nossa Senhora Aparecida": soft glow chime
    cd = 2.2
    tt = np.arange(int(cd * SR)) / SR
    chime = (np.sin(2 * np.pi * 880 * tt) + 0.5 * np.sin(2 * np.pi * 1320 * tt) + 0.3 * np.sin(2 * np.pi * 1760 * tt))         * np.exp(-tt / 0.7) * np.minimum(1, tt / 0.05)
    place(amb, stereo(chime.astype(np.float32)), 24.42, db(-36))
    # the pole is lifted / creaks while they walk
    for t0, k, gg in ((28.6, 0, -24), (31.6, 1, -29), (33.9, 0, -30), (39.5, 1, -24), (40.3, 0, -26)):
        place(amb, creak[k], t0, db(gg))
    # night nature bed through scenes 04-05
    nb = loop(nat, 25.2)
    place(amb, nb * env(len(nb), [(0, 0), (1.0, 1), (24.2, 1), (25.2, 0)])[:, None], 30.3, db(-26))
    # footsteps of the two carriers (walk cycle: a step every 0.507 s each), stopping on "perceberam"
    per = math.pi / 6.2
    k = 0
    tt0 = 30.3
    while tt0 < 35.55:
        for off, pan in ((0.0, -0.3), (0.6 / 6.2, 0.3)):
            ts = tt0 + off
            if ts < 35.6:
                gain = -27 if ts < 35.3 else -31
                place(amb, steps[k % 4] * np.array([1 - 0.3 * pan, 1 + 0.3 * pan], dtype=np.float32), ts, db(gain))
                k += 1
        tt0 += per
    # "morrido": a low hollow hit; hammock set down in the leaves
    place(amb, stereo(sub_hit(1.4, 44)), 36.42, db(-21))
    place(amb, fol[0], 39.6, db(-21))
    place(amb, fol[1], 40.4, db(-24))
    # "fugiram": music stops dead; running steps fade into the dark
    ts = 41.3
    i = 0
    while ts < 43.6:
        d = ts - 41.3
        place(amb, steps[i % 4], ts, db(-22 - 7 * d))
        place(amb, steps[(i + 2) % 4], ts + 0.11, db(-24 - 7 * d))
        ts += math.pi / 14
        i += 1
    place(amb, fol[2], 41.4, db(-26))

    # ---- 05a the body rises: creaks + bone clicks on each stepped jerk, dry breath
    for i in range(7):
        t0 = 45.0 + i * (2.4 / 7)
        place(amb, creak[i % 2], t0, db(-23))
        place(amb, stereo(band(click(0.05), 200, 2500), 0.2 * (-1) ** i), t0 + 0.02, db(-18))
    for t0 in (46.1, 47.3):
        place(amb, stereo(noise_burst(0.9, 300, 2600, [(0, 0), (0.25, 1), (0.9, 0)])), t0, db(-30))
    place(amb, stereo(sub_hit(2.5, 36)), 44.2, db(-24))

    # ---- 05b the figure by the road: crickets, interference on the identification
    for pan, gg in ((-0.7, -39), (0.6, -41)):
        place(amb, crickets(7.6, pan), 47.8, db(gg))
    place(amb, stereo(static(0.6) * np.hanning(int(0.6 * SR))), 48.04, db(-21))
    dm = darkest[int(9.4 * SR): int(9.4 * SR) + int(7.4 * SR)]
    place(amb, dm * env(len(dm), [(0, 0), (1.5, 1), (6.9, 1), (7.4, 0)])[:, None], 48.0, db(-31))

    # ---- 06 warning broadcast: alert tones, a beep + dry snap per rule, three soft knocks
    for i, (f, t0) in enumerate(((880, 55.45), (660, 55.62), (880, 55.85), (660, 56.02))):
        place(amb, stereo(beep(f, 0.15)), t0, db(-27))
    st6 = static(13.2)
    place(amb, stereo(st6 * env(len(st6), [(0, 0), (0.3, 1), (12.9, 1), (13.2, 0)])), 55.4, db(-40))
    for t0 in (60.52, 61.72, 64.6):
        place(amb, stereo(beep(1150, 0.09)), t0 - 0.05, db(-26))
        place(amb, stereo(click(0.04)), t0 + 0.12, db(-19))
    for t0 in (67.12, 67.42, 67.72):
        place(amb, stereo(knock(), 0.3), t0, db(-24))
    place(amb, stereo(static(0.3) * np.hanning(int(0.3 * SR))), 68.35, db(-22))

    # ---- 07-10 the night drive: engine (muffled inside the cab), crickets, music bed
    e0, e1 = 68.6, 117.6
    ed = e1 - e0
    eng = engine(ed, [(0, 34.0), (107.4 - e0, 34.0), (ed, 22.0)])
    et = np.arange(len(eng)) / SR + e0
    outside = (et >= 71.4) & (et < 77.2)
    eng_mix = np.where(outside, eng, band(eng, 30, 160) * 1.25)
    e_env = env(len(eng), [(0, 0), (0.4, 0.9), (79.5 - e0, 0.9), (79.8 - e0, 0.55), (83.7 - e0, 0.55),
                           (84.5 - e0, 0.75), (106.3 - e0, 0.75), (107.4 - e0, 0.6), (115.0 - e0, 0.4), (ed, 0.0)])
    place(amb, stereo(eng_mix * e_env, -0.1), e0, db(-20))
    cr_env = env(int(ed * SR), [(0, 0.3), (71.4 - e0, 1), (77.2 - e0, 0.25), (ed, 0.2)])
    for pan, gg in ((-0.7, -39), (0.6, -41), (0.1, -44)):
        place(amb, crickets(ed, pan) * cr_env[:, None], e0, db(gg))
    place(amb, stereo(beep()), 70.0, db(-30))
    m0 = 69.0
    md = 79.6 - m0
    mm = darkest[int(20 * SR): int(20 * SR) + int(md * SR)]
    place(amb, mm * env(len(mm), [(0, 0), (2.0, 1), (md - 0.05, 1), (md, 0)])[:, None], m0, db(-30))
    # the figure revealed by the headlights; a dull whoosh as he passes
    place(amb, stereo(sub_hit(2.2, 40)), 73.72, db(-22))
    place(amb, stereo(noise_burst(1.4, 180, 1400, [(0, 0), (0.8, 1), (1.4, 0)]), -0.4), 76.0, db(-29))
    # THE KNOCKS: clear, dry, close (after a held breath of near-silence)
    for t0 in (79.9, 80.25, 80.6):
        place(amb, stereo(knock(), 0.45), t0, db(-8))
        place(amb, stereo(band(click(0.02), 1500, 6000), 0.45), t0, db(-24))
    # the driver's breathing, the window, interference
    for t0 in (81.55, 82.25, 82.95):
        place(amb, stereo(noise_burst(0.5, 400, 3000, [(0, 0), (0.12, 1), (0.5, 0)])), t0, db(-31))
    s8 = static(0.5)
    place(amb, stereo(s8 * env(len(s8), [(0, 0), (0.4, 1), (0.5, 0)])), 83.25, db(-19))
    # reveal: low vibration
    place(amb, stereo(sub_hit(4.0, 34)), 83.7, db(-15))
    rum = band(rng.normal(0, 1, int(11.3 * SR)).astype(np.float32), 25, 90)
    rum /= np.abs(rum).max()
    place(amb, stereo(rum * env(len(rum), [(0, 0), (1, 1), (11.3, 1)])), 83.7, db(-28))
    # 09: the driver's heart, the rumble swells, the head turns, the radio dies
    place(amb, stereo(heartbeat(9, 0.82)), 95.6, db(-27))
    rum2 = band(rng.normal(0, 1, int(8.4 * SR)).astype(np.float32), 25, 110)
    rum2 /= np.abs(rum2).max()
    place(amb, stereo(rum2 * env(len(rum2), [(0, 1), (7.9, 2.2), (8.4, 0.6)])), 95.0, db(-28))
    place(amb, stereo(sub_hit(1.2, 46)), 102.95, db(-17))
    s9 = static(3.0)
    place(amb, stereo(s9 * env(len(s9), [(0, 0.15), (0.88, 0.25), (2.9, 1.0), (3.0, 1.0)])), 103.4, db(-15))
    # 10: transmission returns — radio hiss, engine winding down, last distant knock
    s10 = static(10.2, 1500, 8000)
    place(amb, stereo(s10 * env(len(s10), [(0, 0.8), (0.4, 0.35), (6.4, 0.35), (10.2, 1.0)])), 107.4, db(-30))
    place(amb, stereo(heartbeat(6, 0.95)), 108.3, db(-30))
    place(amb, creak[1], 114.3, db(-27))
    place(amb, stereo(band(knock(), 60, 700), 0.6), 117.4, db(-27))

    # ---- 11 dawn: wind and nature, radio voice crackle, the silhouette, the end card
    nb = loop(nat, 17.4)
    place(amb, nb * env(len(nb), [(0, 0), (0.6, 1), (16.8, 1), (17.4, 0)])[:, None], 117.6, db(-27))
    s11 = static(5.6, 800, 6000)
    place(amb, stereo(s11 * env(len(s11), [(0, 0), (0.3, 1), (5.3, 1), (5.6, 0)])), 120.4, db(-30))
    md = 134.8 - 126.0
    mm = darkest[int(40 * SR): int(40 * SR) + int(md * SR)]
    place(amb, mm * env(len(mm), [(0, 0), (2.5, 1), (md - 1.5, 1), (md, 0)])[:, None], 126.0, db(-31))
    place(amb, stereo(static(0.35) * np.hanning(int(0.35 * SR))), 134.6, db(-21))
    place(amb, stereo(sub_hit(3.0, 36)), 134.9, db(-23))
    place(amb, stereo(static(0.35) * np.hanning(int(0.35 * SR))), 138.0, db(-19))
    # CRT power-off: falling whine + snap
    wd = 0.5
    tt = np.arange(int(wd * SR)) / SR
    whine = np.sin(2 * np.pi * np.cumsum(np.interp(tt, [0, wd], [7800, 1800])) / SR) * np.exp(-tt / 0.2)
    place(amb, stereo(whine.astype(np.float32)), 138.4, db(-36))
    place(amb, stereo(click(0.03)), 138.88, db(-20))


def main(out_path, dur=TL.DURATION):
    n = int(dur * SR)
    amb = np.zeros((n, 2), dtype=np.float32)     # everything except voice (ducked)
    voice = np.zeros((n, 2), dtype=np.float32)

    # ---- narration (band-limited like an old broadcast, still fully intelligible)
    global NARR_LUFS
    ref = [decode(os.path.join(ROOT, "audio/narracao", TL.TAKES[k]["file"]),
                  "highpass=f=75,lowpass=f=9500,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120")
           for k in ("s01", "s02")]
    NARR_LUFS = (lufs(ref[0]) + lufs(ref[1])) / 2
    print("narration reference loudness", round(NARR_LUFS, 2))
    for item in TL.NARRATION:
        take = TL.TAKES[item["take"]]
        path = os.path.join(ROOT, "audio/narracao", take["file"])
        comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
        if item["kind"] == "cs":
            # Corpo-Seco: slightly lower pitch (duration and word timing kept), dry, close, rough
            v = decode(path, "asetrate=%d,aresample=%d,atempo=%.6f,highpass=f=110,lowpass=f=6500,%s"
                       % (int(44100 * 0.93), SR, 1 / 0.93, comp))
            v = np.tanh(v * 2.2) / np.tanh(2.2)
            air = band(v, 2500, 7000)
            v = v + np.roll(air, int(0.011 * SR), axis=0) * 0.35
            place(voice, level(v, NARR_LUFS + 1.0), item["start"])
        elif item["kind"] == "radio":
            v = decode(path, "highpass=f=450,lowpass=f=3000," + comp)
            v = np.tanh(v * 3.0) / np.tanh(3.0)
            place(voice, level(v, NARR_LUFS - 1.0), item["start"])
        elif item["kind"] == "drv":
            v = decode(path, "highpass=f=80,lowpass=f=8000," + comp)
            place(voice, level(v, NARR_LUFS + 0.5), item["start"])
        else:
            v = decode(path, "highpass=f=75,lowpass=f=9500," + comp)
            if item["take"] in ("s01", "s02"):      # approved preview takes: unchanged gain
                place(voice, v, item["start"], 1.0)
            else:
                place(voice, level(v, NARR_LUFS), item["start"])

    # ---- low drone, whole piece
    place(amb, stereo(drone(dur)) * env(n, [(0, 0), (0.6, 0), (2.0, 1), (dur - 0.4, 1), (dur, 0.3)])[:, None],
          0, db(-27))

    # ---- TV static: searching (0-1s), faint bed under scene 01, bursts on distortions/cuts
    st = static(dur)
    st_env = env(n, [(0, 0), (0.15, 0), (0.25, 1.0), (0.95, 1.0), (1.02, 0.06), (10.8, 0.05),
                     (10.85, 0.0), (19.55, 0.0), (19.7, 0.5), (20.0, 0.0), (dur, 0.0)])
    # tuning wobble while searching
    tt = np.arange(n) / SR
    wob = np.where(tt < 1.0, 0.7 + 0.3 * np.sin(2 * np.pi * 7 * tt), 1.0)
    place(amb, stereo(st * st_env * wob), 0, db(-20))
    for t0, d0, g in ((6.24, 0.26, -24), (10.74, 0.12, -22)):
        b = static(d0) * np.hanning(int(d0 * SR))
        place(amb, stereo(b), t0, db(g))
    whistle = np.sin(2 * np.pi * np.cumsum(np.interp(tt[:SR], [0, 1], [2600, 1700])) / SR) * env(SR, [(0, 0), (0.3, 1), (0.95, 1), (1, 0)])
    place(amb, stereo(whistle.astype(np.float32)), 0, db(-44))

    # ---- signal clicks / estalos at the image changes
    g1 = decode(os.path.join(LIB, "kenney-interface/glitch_001.ogg"))
    g3 = decode(os.path.join(LIB, "kenney-interface/glitch_003.ogg"))
    for t0, s in ((1.0, g1), (6.26, g3), (10.8, g1), (13.4, g3), (15.6, g3), (19.6, g1)):
        place(amb, s, t0, db(-14))
        place(amb, stereo(click()), t0, db(-24))

    # ---- three muffled knocks (illustrating the warning; kept low and soft)
    for t0 in (2.12, 2.48, 2.86):
        place(amb, stereo(knock(), 0.35), t0, db(-17))

    # ---- red prohibition ring: low sub thump; case-file stamp
    thump = band(np.sin(2 * np.pi * 48 * np.arange(int(0.5 * SR)) / SR).astype(np.float32)
                 * np.exp(-np.arange(int(0.5 * SR)) / (SR * 0.12)), 20, 200)
    place(amb, stereo(thump), 6.3, db(-16))
    wood = decode(os.path.join(LIB, "kenney-impact/impactWood_heavy_000.ogg"), "lowpass=f=1500")
    place(amb, wood, 10.3, db(-18))

    # ---- road: truck engine, crickets, faint eerie bed
    e_dur = 19.9 - 10.8
    eng = engine(e_dur)
    e_env = env(len(eng), [(0, 0), (1.5, 0.85), (2.6, 1.0), (e_dur - 0.4, 1.0), (e_dur, 0)])
    # inside the cab (13.4-15.6): engine heard muffled; outside it opens up again
    inside = (np.arange(len(eng)) / SR + 10.8 >= 13.4) & (np.arange(len(eng)) / SR + 10.8 < 15.6)
    eng_in = band(eng, 30, 160)
    eng_mix = np.where(inside, eng_in * 1.25, eng)
    place(amb, stereo(eng_mix * e_env, -0.1), 10.8, db(-19))
    for pan, g in ((-0.7, -38), (0.6, -40), (0.1, -43)):
        c = crickets(e_dur, pan)
        cin = np.where(inside[:, None], 0.25, 1.0)
        place(amb, c * cin * e_env[:, None], 10.8, db(g))
    place(amb, stereo(beep()), 14.56, db(-30))

    music = decode(os.path.join(LIB, "music/bgm-darkest-child.mp3"), "lowpass=f=2200")
    m_dur = 20.0 - 10.6
    music = music[: int(m_dur * SR)]
    music *= env(len(music), [(0, 0), (2.5, 1), (m_dur - 0.6, 1), (m_dur, 0)])[:, None]
    place(amb, music, 10.6, db(-31))

    # ---- transition to the old recording: tape hiss rising
    hiss = band(rng.normal(0, 1, int(0.5 * SR)).astype(np.float32), 2500, 12000)
    hiss /= np.abs(hiss).max()
    place(amb, stereo(hiss * env(len(hiss), [(0, 0), (0.3, 1), (0.5, 0.8)])), 19.5, db(-30))

    film_rest(amb, n, dur)

    # ---- duck ambience under the voice (smooth sidechain)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2), np.ones(2400) / 2400, mode="same"))
    duck = 1.0 - 0.45 * np.clip(vrms / (vrms.max() * 0.25 + 1e-9), 0, 1)
    k = np.ones(4800) / 4800
    duck = np.convolve(duck, k, mode="same").astype(np.float32)
    mix = voice + amb * duck[:, None]
    gate = env(n, [(0, 1), (106.38, 1), (106.42, 0), (107.38, 0), (107.42, 1), (138.95, 1), (139.0, 0), (dur, 0)])
    mix *= gate[:, None]
    mix /= np.abs(mix).max() / 0.89
    tmp = out_path + ".raw.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0",
                    tmp], input=mix.astype(np.float32).tobytes(), check=True)
    # two-pass *linear* loudness normalisation: one static gain, so pauses stay quiet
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
