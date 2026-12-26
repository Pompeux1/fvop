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
def cues(kind):
    if kind == "pov":
        import pov as M
        T = M.T
        w = T.w
        offs = M.light_off_times()
        lv = M.lvl()
        clunks = []
        for (lx, ly), to in zip(lv.lights, offs):
            if abs(ly - 24.5) < 0.6 and lx < 40 and to < 1e8:
                camx = M.camera(to)[1]["x"] if M.camera(to)[1] else 22.6
                d = abs(lx - camx)
                clunks.append((float(to), -6 - 1.6 * d))
        return dict(
            T=T, stock=(0.0, M.T_BLACK), give=M.T_FALL, black=(M.T_BLACK, M.T_WAKE), wake=M.T_WAKE,
            walks=[(w(39), w(64)), (M.T_MONT, M.T_PRINTS - 0.1), (w(89), M.T_TURN)], stock_walk=None,
            title=M.T_TITLE, glimpse=M.T_LOOK + 0.7, flick=(w(29), w(30) + 0.6), clunks=clunks,
            ent=M.T_ENT - 0.3, ent_run=(w(110), M.T_RUN1 + 0.2), run=(M.T_RUN0 + 0.3, M.T_RUN1), junction=(M.T_RUN1, M.T_CARD),
            card=M.T_CARD, music=(M.T_WAKE + 1.5, M.T_TURN + 1.0), landing=None, lamp=None)
    if kind == "full":
        import full as M
        T = M.T
        offs = M.light_off_times()
        lv = M.lvl()
        clunks = []
        for (lx, ly), to in zip(lv.lights, offs):
            if abs(ly - 24.5) < 0.6 and lx < 40 and to < 1e8:
                cam = M.camera(to)[1]
                d = abs(lx - (cam["x"] if cam else 22.6))
                clunks.append((float(to), -6 - 1.6 * d))
        hclunks = []
        for (lx, ly), to in zip(lv.lights, M.hook_off_times()):
            if abs(ly - 24.5) < 0.6 and to < 1e8:
                hclunks.append((float(to), -8 - 1.0 * abs(lx - 30.4)))
        X = M
        return dict(
            T=T, full=True, stock=(X.T_STOCK, X.T_BLACK), give=X.T_FALL, black=(X.T_BLACK, X.T_WAKE), wake=X.T_WAKE,
            stock_walk=(X.T_STOCK + 0.3, X.T_LEAN - 0.3),
            walks=[(X.T_WALK1, X.T_X - 0.3), (X.T_SEGUE + 0.3, X.T_SEGUE + 1.0), (X.T_LEGEND, T.w(68, "full_b")),
                   (X.T_MONT, X.T_XAGAIN - 0.05), (X.T_XAGAIN, T.w(102, "full_b")), (T.w(15, "full_c"), X.T_TURN)],
            echo_walk=(X.T_ECHO, X.T_STOP), echo_step=X.T_ECHOSTEP,
            title=X.T_TITLE, glimpse=X.T_LOOK + 0.7, flick=(T.w(92, "full_a"), T.w(93, "full_a") + 0.6), clunks=clunks,
            ent=X.T_ENT - 0.3, ent_run=(T.w(35, "full_c"), X.T_RUN1 + 0.2), run=(X.T_RUN0 + 0.3, X.T_RUN1),
            junction=(X.T_RUN1, X.T_CARD), card=X.T_CARD, music=(X.T_WAKE + 1.5, X.T_TURN + 1.0), landing=None, lamp=None,
            hook=dict(whip=X.H_WHIP, dark=X.H_DARK, door=X.H_DOOR, title=X.H_TITLE, clunks=hclunks),
            scratches=[X.T_XS1, X.T_XS2], two=X.T_TWO + 0.4, batt=X.T_BATT + 0.6, sua=X.T_SUA,
            grito_echo=X.Se(8) + 0.35, phone=X.T_PHONE + 0.25)
    if kind == "p2":
        import p2 as M
        return dict(T=M.T, M=M, black=(1e6, 1e6 + 1))
    if kind in ("p3", "p4"):
        M = __import__(kind)
        return dict(T=M.T, M=M, black=(1e6, 1e6 + 1))
    import cls as M
    T = M.T
    w = T.w
    ta, tb = w(122), w(129) + 0.6
    clunks = [(float(np.interp(1 - min(1, (k - 4) / 10), [0, 1], [ta, tb])), -8 - 1.1 * (k - 4)) for k in range(4, 15, 2)]
    t_run = T.segs[6]["t"] - 1.2
    return dict(
        T=T, stock=(0.0, w(23) + 1.0), give=w(23) - 0.15, black=(w(23) + 1.0, T.segs[2]["t"] - 0.35),
        wake=T.segs[2]["t"] - 0.35, stock_walk=(w(5), w(13)),
        walks=[(w(101) - 0.4, w(106) - 0.3), (w(113), w(120) - 0.3)],
        title=w(81) - 0.05, glimpse=w(88) + 0.4, flick=(w(35), w(41)), clunks=clunks,
        ent=w(131) - 0.2, ent_run=(w(133), t_run + 0.2), run=(t_run, w(136) + 0.3), junction=(w(136) + 0.3, M.T_CARD),
        card=M.T_CARD, music=(T.segs[2]["t"] + 1.0, w(120)), landing=T.segs[2]["t"] - 0.35, lamp=(w(30) - 0.1, w(42) - 0.3))


def design_full(amb, n, dur, C, carpet):
    T = C["T"]
    hk = C["hook"]
    # the hook: an unsteady hum from the first frame, the whip, lights dying behind, the dark, three knocks, the title
    hd = hk["title"] + 0.4
    hm = loop(stereo(hum(min(hd, 8.0))), hd, 0.5)
    stut = env(hm.shape[0], [(0, 0), (0.8, 1), (hd - 0.5, 1), (hd, 0)])
    tt = np.arange(hm.shape[0]) / SR
    stut *= (0.75 + 0.25 * (np.sin(tt * 37) > -0.6)).astype(np.float32)
    place(amb, hm * stut[:, None], 0, db(-27))
    place(amb, stereo(sting(1.8)), hk["whip"] + 0.3, db(-24))
    place(amb, stereo(sub_hit(1.2, 40)), hk["whip"] + 0.25, db(-17))
    for to, g in hk["clunks"]:
        place(amb, stereo(clunk(), rng.uniform(-0.3, 0.3)), to, db(max(-40, g)))
    place(amb, stereo(cluster(hk["door"] - hk["dark"] + 0.6, (41.2, 43.6, 61.7))), hk["dark"], db(-28))
    for i, dt in enumerate((0.15, 0.33, 0.51)):
        place(amb, stereo(band(knock(), None, 900), 0.2), hk["door"] + dt, db(-19))
    place(amb, stereo(riser(1.3, 150, 6000)), hk["title"] - 1.3, db(-24))
    place(amb, stereo(sub_hit(2.4, 32)), hk["title"], db(-13))
    place(amb, stereo(cluster(C["stock"][0] - hk["title"] + 1.2, (41.2, 43.6, 61.7))), hk["title"] + 0.3, db(-27))
    for i, name in enumerate(("glitch_002", "glitch_004")):
        place(amb, decode(os.path.join(LIB, "kenney-interface/%s.ogg" % name)), hk["title"] + i * 0.25, db(-24))
    # the phone comes out: a soft click
    place(amb, stereo(band(click(0.03), 1500, 7000)), C["phone"], db(-30))
    # your shout comes back... much too late, and from too far
    g = decode(os.path.join(ROOT, "audio/narracao", tl.TAKES["grito"]["file"]), "highpass=f=200,lowpass=f=2600")
    g = echo(g, (0.21, 0.47, 0.83), (0.45, 0.28, 0.16), 1800)
    place(amb, g * np.array([0.7, 1.0], np.float32), C["grito_echo"], db(-14))
    # the key in the wallpaper
    for t0 in C["scratches"]:
        place(amb, stereo(scrape(0.45), 0.25), t0, db(-22))
    # your steps have an echo... and the echo takes one more
    e0, e1 = C["echo_walk"]
    ts = e0
    i = 0
    while ts < e1:
        place(amb, carpet[i % 4], ts, db(-27))
        place(amb, band(carpet[(i + 1) % 4], None, 1200) * np.array([1.0, 0.6], np.float32), ts + 0.31, db(-33))
        ts += 0.56
        i += 1
    place(amb, band(carpet[2], None, 1400) * np.array([1.0, 0.55], np.float32), C["echo_step"], db(-26))
    place(amb, stereo(sting(2.0), -0.3), C["echo_step"] + 0.6, db(-31))
    # the second X: a hit and a slow heartbeat until the battery
    place(amb, stereo(sub_hit(2.0, 36)), C["two"], db(-15))
    place(amb, stereo(sting(2.6)), C["two"], db(-27))
    hb = heartbeat(int((C["batt"] - C["two"]) / 0.9), 0.9)
    place(amb, stereo(hb), C["two"] + 0.8, db(-24))
    place(amb, stereo(lowbatt()), C["batt"], db(-24))
    # "É a sua."
    place(amb, stereo(sub_hit(1.6, 34)), C["sua"], db(-15))
    place(amb, decode(os.path.join(LIB, "kenney-interface/glitch_001.ogg")), C["sua"], db(-24))


def design(amb, n, dur, C):
    T = C["T"]
    s0, s1 = C["stock"]
    b0, b1 = C["black"]
    # ---- stockroom: cold hum (lower, cleaner) + a far compressor
    place(amb, stereo(hum(s1 - s0 + 0.5, 120.0) * env(int((s1 - s0 + 0.5) * SR), [(0, 0), (0.6, 1), (s1 - s0 - 0.2, 1), (s1 - s0 + 0.5, 0)]), 0.0),
          s0, db(-36))
    comp = band(rng.normal(0, 1, int((s1 - s0) * SR)).astype(np.float32), 40, 180)
    place(amb, stereo(norm(comp), -0.3), s0, db(-30))
    steps = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "highpass=f=200,lowpass=f=5000") for i in (1, 2, 3, 4)]
    carpet = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "lowpass=f=1600,highpass=f=60") for i in (1, 2, 3, 4)]
    heavy = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "asetrate=33000,aresample=48000,lowpass=f=700") for i in (1, 2, 3, 4)]
    if C["stock_walk"]:
        steps_track(amb, steps, C["stock_walk"][0], C["stock_walk"][1], 0.6 if C.get("full") else 0.55, -30)
    if C.get("full"):
        t = s0
        while t < s1 - 0.3:                     # the back light that never stops blinking
            place(amb, stereo(tink(), 0.3), t, db(-31))
            t += rng.uniform(0.12, 0.5)
        design_full(amb, n, dur, C, carpet)
    # ---- the wall gives way: glitch, riser, whoosh, then nothing
    g = C["give"]
    place(amb, stereo(riser(1.4, 200, 6000)), g - 1.4, db(-24))
    for i, name in enumerate(("glitch_001", "glitch_003", "glitch_002", "glitch_004")):
        gl = decode(os.path.join(LIB, "kenney-interface/%s.ogg" % name))
        place(amb, gl, g + i * 0.22, db(-20 + i))
    place(amb, stereo(whoosh_down(b0 - g + 0.2)), g + 0.1, db(-16))
    place(amb, stereo(sub_hit(1.4, 36)), b0 - 0.05, db(-14))
    # ---- waking in the yellow: tinnitus, then the hum takes over everything
    wk = C["wake"]
    if C["landing"]:
        place(amb, stereo(sub_hit(0.8, 60)), wk, db(-18))
        place(amb, carpet[0], wk + 0.02, db(-14))
    place(amb, stereo(tinnitus(3.5)), wk, db(-38))
    hd = dur - wk
    hm = hum(min(hd, 12.0), 120.0)
    hl = loop(stereo(hm, 0.0), hd + 0.1, 0.8)[: int(hd * SR)]
    he = env(hl.shape[0], [(0, 0), (1.6, 1), (hd, 1)])
    # the hum drops as the lights die and in the dark
    if C["clunks"]:
        last = max(c[0] for c in C["clunks"])
        first = min(c[0] for c in C["clunks"])
        he *= env(hl.shape[0], [(0, 1), (first - wk, 1), (last - wk, 0.55), (C["card"] - wk, 0.55), (C["card"] - wk + 0.3, 0.3), (hd, 0.3)])
    place(amb, hl * he[:, None], wk, db(-27))
    if C["lamp"]:
        l0, l1 = C["lamp"]
        place(amb, stereo(hum(l1 - l0, 120.0)) * env(int((l1 - l0) * SR), [(0, 0), (0.3, 1), (l1 - l0 - 0.3, 1), (l1 - l0, 0)])[:, None], l0, db(-29))
    f0, f1 = C["flick"]
    t = f0
    while t < f1:
        place(amb, stereo(tink(), rng.uniform(-0.3, 0.3)), t, db(-24))
        t += rng.uniform(0.07, 0.3)
    # ---- footsteps on carpet
    for a, b in C["walks"]:
        steps_track(amb, carpet, a, b, 0.56, -27)
    # ---- music bed (low), the legend section
    m0, m1 = C["music"]
    mus = decode(os.path.join(LIB, "music/bgm-darkest-child.mp3"), "atrim=start=20,asetpts=PTS-STARTPTS")
    mdur = m1 - m0 + 2.0
    mus = mus[: int(mdur * SR)]
    mus = level(mus, -38) * env(mus.shape[0], [(0, 0), (3.0, 1), (mdur - 2.5, 1), (mdur, 0)])[:, None]
    place(amb, mus, m0)
    # ---- title: a low boom
    place(amb, stereo(sub_hit(2.2, 34)), C["title"], db(-15))
    place(amb, stereo(cluster(4.0)), C["title"], db(-30))
    # ---- glimpse: a high sting, a far creak
    place(amb, stereo(sting(2.4), -0.4), C["glimpse"], db(-29))
    cr = decode(os.path.join(LIB, "kenney-rpg/creak1.ogg"), "lowpass=f=2500")
    place(amb, cr, C["glimpse"] + 0.6, db(-30))
    # ---- lights dying behind
    for to, gdb in C["clunks"]:
        place(amb, stereo(clunk(), rng.uniform(-0.2, 0.2)), to, db(max(-40, gdb)))
    # ---- the thing appears; then it runs
    e0 = C["ent"]
    place(amb, stereo(sting(3.0)), e0, db(-24))
    place(amb, stereo(cluster(5.0, (49.0, 51.9, 73.4, 77.8), trem=0.6)), e0, db(-24))
    r0, r1 = C["ent_run"]
    steps_track(amb, heavy, r0, r1, 0.23, -26, ramp=(-6, 8), jitter=0.01)
    place(amb, stereo(riser(r1 - r0 + 0.8, 150, 5000)), r0 - 0.5, db(-22))
    # ---- the run: fast steps, panting, heartbeat
    q0, q1 = C["run"]
    steps_track(amb, carpet, q0, q1, 0.27, -20, jitter=0.01)
    panting(amb, q0, C["card"] - 0.5, 0.75, -30)
    hb = heartbeat(int((C["card"] - q0) / 0.5) + 1, 0.5)
    place(amb, stereo(hb), q0, db(-20))
    j0, j1 = C["junction"]
    place(amb, stereo(sub_hit(1.2, 42)), j0, db(-20))
    # ---- the door: knocks and a rattle under the voice
    d0 = T.door(0)
    for i, dt in enumerate((-0.6, -0.42, -0.24)):
        place(amb, stereo(knock(), 0.2), d0 + dt, db(-17))
    place(amb, stereo(rattle(0.6), 0.2), T.door(6) + 0.1, db(-24))
    for i, dt in enumerate((0.3, 0.48)):
        place(amb, stereo(knock(), 0.2), T.door(6) + dt + 0.4, db(-19))
    # ---- the choice card: a hit, a low drone, a ticking countdown
    c0 = C["card"]
    place(amb, stereo(sub_hit(2.0, 34)), c0, db(-14))
    place(amb, stereo(cluster(dur - c0, (41.2, 43.6, 61.7))), c0, db(-30))
    t3 = T.end_voice + 0.2
    for i in range(3):
        place(amb, stereo(tick()), t3 + i, db(-18))
    place(amb, stereo(sub_hit(1.6, 40)), t3 + 3, db(-15))


def design_p2(amb, n, dur, C):
    M = C["M"]
    T = C["T"]
    A, B, Cw = M.A, M.B, M.C
    carpet = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "lowpass=f=1600,highpass=f=60") for i in (1, 2, 3, 4)]
    behind = [band(s, None, 1100) * np.array([1.0, 0.62], np.float32) for s in carpet]
    # ---- flash-forward: the phone vibrating in the dark, a low drone, your breath
    place(amb, stereo(buzz(M.H_GLITCH - 0.3)), 0.3, db(-24))
    place(amb, stereo(cluster(M.H_GLITCH + 0.6, (41.2, 43.6, 61.7))), 0.0, db(-29))
    panting(amb, 0.4, M.H_GLITCH - 0.2, 1.6, -36)
    place(amb, stereo(sub_hit(1.4, 36)), A(15), db(-19))
    # ---- the rewind
    g = M.H_GLITCH
    place(amb, stereo(whoosh_down(1.0)[::-1].copy()), g - 0.2, db(-20))
    for i, name in enumerate(("glitch_003", "glitch_001", "glitch_004")):
        place(amb, decode(os.path.join(LIB, "kenney-interface/%s.ogg" % name)), g + i * 0.3, db(-21))
    # ---- the vote
    place(amb, stereo(sub_hit(1.6, 38)), M.T_VOTE, db(-17))
    place(amb, stereo(cluster(M.T_TURN - M.T_VOTE + 0.4, (55.0, 58.3, 82.4))), M.T_VOTE, db(-30))
    place(amb, stereo(knock()), A(24), db(-22))
    # ---- the hum, from the junction until every light dies
    h0, h1 = M.T_VOTE, M.T_HUMOFF
    hl = loop(stereo(hum(min(h1 - h0, 12.0))), h1 - h0 + 0.1, 0.8)[: int((h1 - h0) * SR)]
    he = env(hl.shape[0], [(0, 0), (0.4, 1), (M.T_TITLE - h0, 0.7), (M.T_DARK - h0, 0.5), (h1 - h0 - 0.02, 0.5), (h1 - h0, 0)])
    place(amb, hl * he[:, None], h0, db(-27))
    # ---- the run into the dark
    place(amb, stereo(sting(1.4)), M.T_TURN, db(-27))
    steps_track(amb, carpet, M.T_RUN0, M.T_TITLE - 0.3, 0.27, -20, jitter=0.01)
    panting(amb, M.T_RUN0, M.T_DARK + 4.0, 0.8, -30)
    place(amb, stereo(heartbeat(int((M.T_DARK + 6 - M.T_RUN0) / 0.55), 0.55)), M.T_RUN0, db(-22))
    # ---- title
    place(amb, stereo(riser(1.2, 150, 6000)), M.T_TITLE - 1.0, db(-24))
    place(amb, stereo(sub_hit(2.4, 32)), M.T_TITLE, db(-13))
    for i, name in enumerate(("glitch_002", "glitch_004")):
        place(amb, decode(os.path.join(LIB, "kenney-interface/%s.ogg" % name)), M.T_TITLE + i * 0.25, db(-24))
    # ---- the voice behind you: pounding first, then it begs
    v0 = M.T_VOICE
    for dt in (-0.75, -0.55, -0.35):
        place(amb, stereo(band(knock(), None, 700), 0.3), v0 + dt, db(-19))
    place(amb, stereo(rattle(0.5), 0.3), M.Se(4) + 0.1, db(-27))
    # ---- the door opens: a long, slow creak behind you, far
    cr = decode(os.path.join(LIB, "kenney-rpg/creak2.ogg"), "asetrate=30000,aresample=48000,lowpass=f=1800")
    cr = echo(cr, (0.13, 0.29), (0.35, 0.18), 1500)
    place(amb, cr * np.array([1.0, 0.7], np.float32), M.T_OPEN - 0.1, db(-19))
    place(amb, stereo(cluster(5.0, (36.7, 38.9, 55.0))), M.T_OPEN, db(-29))
    # ---- the torch
    place(amb, stereo(band(click(0.03), 1500, 7000)), M.T_PHONE, db(-30))
    place(amb, stereo(band(click(0.03), 900, 6000)), M.T_TORCH, db(-22))
    place(amb, stereo(lowbatt()), A(57), db(-27))
    # ---- every light dies at once; the hum stops
    t0 = M.T_HUMOFF
    for i in range(5):
        place(amb, stereo(clunk(), rng.uniform(-0.4, 0.4)), t0 + rng.uniform(0, 0.08), db(-18 - 3 * i))
    place(amb, stereo(sub_hit(1.8, 34)), t0, db(-16))
    # the silence after: a faint low room, water dripping somewhere
    rt = band(rng.normal(0, 1, int((M.T_CARD - t0) * SR)).astype(np.float32), 30, 140)
    place(amb, stereo(norm(rt)), t0 + 0.6, db(-40))
    td = t0 + 2.0
    while td < M.T_CARD:
        place(amb, stereo(drip(), rng.uniform(-0.7, 0.7)), td, db(rng.uniform(-36, -30)))
        td += rng.uniform(1.6, 4.5)
    # ---- the walls peel: a soft wet tear
    place(amb, stereo(band(scrape(0.9), 300, 2500), 0.4), B(8), db(-27))
    # ---- steps that keep your rhythm (and then one more)
    def walk_pair(a_, b_, period):
        ts = a_
        i = 0
        while ts < b_:
            place(amb, carpet[i % 4], ts, db(-26))
            place(amb, behind[(i + 2) % 4], ts + 0.035, db(-31))
            ts += period
            i += 1
    walk_pair(M.T_HUMOFF + 0.6, M.T_WALLS, 0.6)
    walk_pair(M.T_WALK, M.T_STOP, 0.6)
    place(amb, behind[1], M.T_EXTRA, db(-24))
    place(amb, stereo(sting(2.0), -0.3), M.T_EXTRA + 0.5, db(-31))
    # ---- look back: the figure in the doorway
    place(amb, stereo(whoosh_down(0.6), -0.2), M.T_BACK + 0.2, db(-30))
    place(amb, stereo(cluster(M.T_FRONT - M.T_FIG + 1.0, (49.0, 51.9, 73.4, 77.8), trem=0.3)), M.T_FIG, db(-25))
    place(amb, stereo(sting(2.6)), B(44), db(-28))
    place(amb, stereo(sub_hit(1.4, 38)), B(51), db(-19))
    # ---- faster; the X's
    place(amb, stereo(sting(1.2)), M.T_FRONT, db(-28))
    walk_pair(M.T_FRONT + 0.5, M.T_FIND + 0.6, 0.42)
    for w_ in (68, 70, 72):
        place(amb, stereo(sub_hit(0.8, 46)), B(w_), db(-22))
    place(amb, stereo(sub_hit(2.0, 34)), M.T_CENT, db(-16))
    place(amb, stereo(cluster(5.0, (55.0, 58.3, 82.4, 87.3), trem=0.5)), M.T_CENT, db(-26))
    place(amb, stereo(sub_hit(1.8, 32)), M.T_SUA, db(-14))
    place(amb, decode(os.path.join(LIB, "kenney-interface/glitch_001.ogg")), M.T_SUA, db(-23))
    # ---- music bed, under the corridor
    m0, m1 = M.T_HUMOFF + 3.0, M.T_OFF
    mus = decode(os.path.join(LIB, "music/bgm-darkest-child.mp3"), "atrim=start=60,asetpts=PTS-STARTPTS")
    mdur = m1 - m0 + 1.0
    mus = mus[: int(mdur * SR)]
    mus = level(mus, -39) * env(mus.shape[0], [(0, 0), (3.0, 1), (mdur - 1.5, 1), (mdur, 0)])[:, None]
    place(amb, mus, m0)
    # ---- the end wall, 1%, the screen dies
    walk_pair(M.T_AGAIN + 1.0, M.T_MSG - 0.8, 0.6)
    place(amb, stereo(sting(2.4)), M.T_MSG, db(-27))
    place(amb, stereo(heartbeat(int((M.T_OFF - M.T_MSG) / 0.75), 0.75)), M.T_MSG, db(-25))
    for dt in (0.0, 1.2):
        place(amb, stereo(lowbatt()), M.T_BATT + 0.4 + dt, db(-23))
    place(amb, stereo(band(click(0.03), 900, 6000)), M.T_OFF, db(-22))
    place(amb, stereo(whoosh_down(0.5)), M.T_OFF, db(-28))
    # ---- black: your breath; then another, behind you, in the same rhythm
    b0 = M.T_OFF + 0.4
    ts = b0
    inh = True
    other0, stop = Cw(29), M.T_REFL
    while ts < M.T_CARD:
        d_ = 1.7 * (0.42 if inh else 0.58)
        br = breath(d_ * 1.1, inhale=inh)
        place(amb, stereo(br, 0.05), ts, db(-31 + (0 if inh else 2)))
        if other0 <= ts < stop:
            o = band(br, 200, 1500)
            place(amb, stereo(o, -0.75), ts + 0.02, db(-33 + (0 if inh else 2)))
        ts += d_
        inh = not inh
    place(amb, stereo(heartbeat(int((M.T_WAKE - b0) / 0.8), 0.8)), b0 + 1.0, db(-23))
    # ---- the call: it vibrates; the screen wakes by itself
    place(amb, stereo(buzz(M.T_CARD - M.T_BUZZ + 0.4)), M.T_BUZZ, db(-24))
    place(amb, stereo(sting(2.2)), M.T_WAKE, db(-25))
    place(amb, stereo(sub_hit(1.6, 36)), M.T_WAKE, db(-17))
    place(amb, stereo(sub_hit(1.4, 34)), M.T_REFL, db(-18))
    place(amb, stereo(sting(1.6), -0.6), M.T_REFL + 0.1, db(-30))
    # ---- the choice card
    c0 = M.T_CARD
    place(amb, stereo(sub_hit(2.0, 34)), c0, db(-14))
    place(amb, stereo(cluster(dur - c0, (41.2, 43.6, 61.7))), c0, db(-30))
    place(amb, stereo(buzz(dur - c0 - 0.5)), c0, db(-34))
    t3 = T.end_voice + 0.2
    for i in range(3):
        place(amb, stereo(tick()), t3 + i, db(-18))
    place(amb, stereo(sub_hit(1.6, 40)), t3 + 3, db(-15))


def on_line(x):
    """Heard through a phone speaker."""
    x = band(x, 320, 3400, 0.08)
    return np.tanh(x / (np.abs(x).max() + 1e-9) * 1.7).astype(np.float32) * 0.5


def place_line(voice, path, trim, comp, sg, narr):
    """PARTE 3 character voices: the shout down the line; the warning, close and then behind the door; the whisper."""
    v = decode(path, trim + "highpass=f=90,lowpass=f=9500," + comp)
    pad = np.zeros((int(1.2 * SR), 2), np.float32)
    if sg["take"] == "grito":
        v = echo(np.concatenate([on_line(v), pad]), (0.08, 0.19, 0.34), (0.3, 0.18, 0.1), 2600)
        place(voice, level(v, narr - 0.5), sg["t"])
    elif sg["take"] == "volta":
        q0, q1 = edges.silence("volta", 2)           # the filter changes in the breath before the second "Não"
        cut = int(((q0 + q1) / 2 - sg["a"]) * SR)
        near = v[:cut] * env(cut, [(0, 1), (cut / SR - 0.03, 1), (cut / SR, 0)])[:, None]
        place(voice, level(echo(np.concatenate([near, pad]), (0.05, 0.11), (0.16, 0.08), 3000), narr + 0.5), sg["t"])
        far = np.concatenate([band(v[cut:], 200, 1700), pad])
        far = echo(far, (0.11, 0.23, 0.38, 0.6), (0.35, 0.22, 0.12, 0.07), 1500)
        place(voice, level(far, narr - 1.5), sg["t"] + cut / SR)
    elif sg["take"] == "porta_pov":
        # you, shouting into the phone; and from the breath on, what he hears: the voice behind the door of Part 1
        q0, q1 = edges.silence("porta_pov", 3)
        cut = int(((q0 + q1) / 2 - sg["a"]) / sg["tempo"] * SR)
        near = v[:cut] * env(cut, [(0, 1), (cut / SR - 0.03, 1), (cut / SR, 0)])[:, None]
        place(voice, level(echo(np.concatenate([near, pad]), (0.05, 0.11), (0.16, 0.08), 3000), narr + 0.5), sg["t"])
        far = echo(np.concatenate([band(v[cut:], 180, 2400), pad]), (0.09, 0.19, 0.31), (0.25, 0.14, 0.07), 1800)
        place(voice, level(far, narr - 1.5) * np.array([0.85, 1.15], np.float32), sg["t"] + cut / SR)
    elif sg["take"] == "obrigado":              # not him: on the same line, far too close to the microphone
        low = decode(path, trim + "asetrate=%d,aresample=%d,atempo=1.25,highpass=f=70,lowpass=f=900," % (int(SR * 0.8), SR) + comp)
        k = min(len(v), len(low))
        v = level(on_line(v[:k]), narr) + level(low[:k], narr - 13)
        place(voice, level(v, narr - 0.5), sg["t"])
    elif sg["take"] == "so_um":                 # an arm's length away, in a throat that has not talked for years
        low = decode(path, trim + "asetrate=%d,aresample=%d,atempo=1.25,highpass=f=60,lowpass=f=1400," % (int(SR * 0.8), SR) + comp)
        k = min(len(v), len(low))
        v = level(v[:k], narr) + level(low[:k], narr - 7)
        v = echo(np.concatenate([v, pad]), (0.06, 0.13, 0.24), (0.2, 0.12, 0.06), 2600)
        place(voice, level(v, narr - 0.5), sg["t"])
    else:                                       # the whisper: dry, hard to the left ear
        place(voice, level(v, narr - 1.0) * np.array([1.32, 0.38], np.float32), sg["t"])


def design_p3(amb, n, dur, C):
    M, T = C["M"], C["T"]
    A = M.A
    iface = lambda k: decode(os.path.join(LIB, "kenney-interface/glitch_00%d.ogg" % k))
    # ---- ringing in your hand; you answer
    place(amb, stereo(sub_hit(1.4, 38)), 0.0, db(-17))
    place(amb, stereo(buzz(M.T_ANSWER + 0.05)), 0.0, db(-21))
    place(amb, stereo(cluster(M.T_VOTE + 0.4, (41.2, 43.6, 61.7))), 0.0, db(-27))
    place(amb, stereo(tick()), M.T_ANSWER, db(-20))
    place(amb, stereo(sub_hit(2.0, 34)), M.T_REVEAL + 0.25, db(-13))
    place(amb, stereo(sting(1.8)), M.T_REVEAL + 0.2, db(-26))
    # ---- the vote, the title
    place(amb, iface(3), M.T_VOTE, db(-22))
    place(amb, stereo(sub_hit(1.2, 40)), M.T_VOTE + 0.45, db(-14))
    place(amb, stereo(knock()), M.T_VOTE + 0.45, db(-19))
    place(amb, stereo(riser(1.5, 150, 6000)), M.T_TITLE - 1.5, db(-24))
    place(amb, stereo(sub_hit(2.4, 32)), M.T_TITLE, db(-12))
    place(amb, iface(2), M.T_TITLE, db(-23))
    place(amb, stereo(cluster(M.T_CALL - M.T_TITLE + 1.4, (41.2, 43.6, 61.7))), M.T_TITLE + 0.1, db(-27))
    # ---- a wet, dark room under everything until the card
    rt = band(rng.normal(0, 1, int((M.T_CARD - M.T_CALL) * SR)).astype(np.float32), 30, 140)
    place(amb, stereo(norm(rt)), M.T_CALL, db(-37))
    td = M.T_CALL + 1.0
    while td < M.T_CARD - 1:
        if not (M.T_MEM - 0.3 < td < M.T_BACK):
            place(amb, stereo(drip(), rng.uniform(-0.7, 0.7)), td, db(rng.uniform(-35, -30)))
        td += rng.uniform(1.8, 4.2)
    # ---- on the line: the hum of the lights, then somebody breathing
    def line_hum(t0, t1, g):
        d_ = t1 - t0
        h = stereo(on_line(hum(d_)))
        place(amb, h * env(h.shape[0], [(0, 0), (0.08, 1), (d_ - 0.1, 1), (d_, 0)])[:, None], t0, db(g))
    place(amb, stereo(band(click(0.03), 900, 5000)), M.T_CALL + 0.1, db(-24))
    line_hum(A(9) - 0.35, A(14), -21)
    line_hum(A(14), M.T_MEM, -29)
    line_hum(M.T_BACK, M.T_STEPS, -28)
    line_hum(M.T_STEPS, M.T_UNDER, -33)
    line_hum(M.T_HALT, M.T_DROP, -33)
    ts, inh = M.T_BREATH - 0.3, False
    while ts < M.T_GRITO - 0.4:
        place(amb, stereo(on_line(breath(0.85, inhale=inh))), ts, db(-19))
        ts += 0.85
        inh = not inh
    # ---- the yellow room: the hum at full size, your shout still going round it
    d_ = M.T_BACK - M.T_MEM
    h = stereo(hum(d_))
    place(amb, h * env(h.shape[0], [(0, 0), (0.03, 1), (d_ - 0.03, 1), (d_, 0)])[:, None], M.T_MEM, db(-29))
    place(amb, iface(1), M.T_MEM, db(-21))
    place(amb, stereo(sub_hit(1.2, 44)), M.T_MEM, db(-17))
    g = decode(os.path.join(ROOT, "audio/narracao", tl.TAKES["grito"]["file"]), "highpass=f=200,lowpass=f=2400")
    g = echo(np.concatenate([g, np.zeros((SR, 2), np.float32)]), (0.21, 0.47, 0.83), (0.5, 0.32, 0.2), 1800)
    place(amb, g[: int((d_ + 0.1) * SR)], M.T_MEM + 0.2, db(-21))
    # ---- it is you: the timer going backwards, a clock in the dark
    place(amb, iface(4), M.T_BACK, db(-22))
    place(amb, stereo(sub_hit(1.8, 34)), A(40), db(-14))
    for k in range(int(M.T_ENDED - M.T_BACK) + 1):     # on the second the number changes
        tk = M.T_ENDED - k
        if tk < M.T_STEPS or tk > M.T_TEN - 0.1:
            place(amb, stereo(band(tick(), None, 2600)), tk, db(-25 if tk < M.T_STEPS else -23 + 0.5 * max(0, 10 - k)))
    for h0, h1, per, g_ in ((M.T_BACK, M.T_STEPS, 0.80, -25), (M.T_RUN, M.T_UNDER, 0.52, -24), (M.T_TEN, M.T_OFF, 0.62, -23)):
        place(amb, stereo(heartbeat(int((h1 - h0) / per), per)), h0, db(g_))
    # ---- his footsteps, on the line; and in the rooms you remember, almost in the open
    carpet = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "lowpass=f=2200,highpass=f=60") for i in (1, 2, 3, 4)]
    line = [stereo(on_line(c.mean(1))) for c in carpet]
    line = [x / (np.abs(x).max() + 1e-9) * np.abs(c).max() for x, c in zip(line, carpet)]
    for i, ts in enumerate(M.line_steps()):
        there = M.T_ROOM <= ts < M.T_AGAIN or M.T_LIGHTS <= ts < M.T_KNOW or M.T_PATH1 <= ts < M.T_INDARK or M.T_CHOOSE <= ts < M.T_WARN \
            or M.T_GOES <= ts < M.T_ONLY or ts >= M.T_FOLLOW
        place(amb, (carpet if there else line)[i % 4], ts, db(-23.5 if there else -21.5))
    others = M.other_steps()
    for i, ts in enumerate(others):                    # the ones behind: lower, wetter, on the left where it stands
        g_ = np.interp(ts, [others[0], M.T_FOLLOW, M.T_NEVER], [-31, -23, -18]) if ts < M.T_NEVER else -13
        place(amb, band(carpet[(i + 2) % 4], None, 900) * np.array([1.25, 0.5], np.float32), ts, db(float(g_)))
    # ---- his lights go out, one bank after another; he runs
    for i, dt in enumerate((0.55, 1.05, 1.5, 1.9, 2.25, 2.55)):
        place(amb, stereo(clunk(), rng.uniform(-0.3, 0.3)), M.T_LIGHTS + dt, db(-32 + 1.2 * i))
    panting(amb, M.T_RUN + 0.2, M.T_KNOW, 0.62, -29)
    panting(amb, M.T_CHOOSE, M.T_WARN, 0.62, -29)
    place(amb, stereo(cluster(M.T_SHOUT - M.T_PATH1 + 0.6, (41.2, 43.6, 61.7), trem=0.3)), M.T_PATH1, db(-28))
    place(amb, stereo(cluster(M.T_SHOUT - M.T_INDARK, (73.4, 77.8, 103.8), trem=0.4)), M.T_INDARK, db(-27))
    place(amb, stereo(sub_hit(1.4, 34)), M.T_INDARK - 0.1, db(-19))
    place(amb, stereo(riser(M.T_PORTA - M.T_SHOUT, 150, 5000)), M.T_SHOUT, db(-25))
    place(amb, stereo(sub_hit(1.6, 36)), T.we(81, "p3_b") + 0.05, db(-15))
    place(amb, stereo(riser(M.T_VOLTA - M.T_WARN + 0.1, 150, 5000)), M.T_WARN - 0.1, db(-26))
    # ---- he stops; he goes on; and what goes on behind him
    place(amb, stereo(cluster(M.T_TEN - M.T_ONLY, (41.2, 43.6, 61.7), trem=0.2)), M.T_ONLY, db(-27))
    place(amb, stereo(sub_hit(1.4, 34)), M.T_FOLLOW - 0.15, db(-20))
    e_ = M.Ce(41)
    place(amb, stereo(sting(1.6), -0.4), e_ + 0.05, db(-25))
    for q in range(4):                                 # its neck
        place(amb, stereo(band(click(0.02), 700, 5200), -0.5), e_ - 0.55 + 0.17 * q, db(-22))
    place(amb, stereo(clunk()), M.T_TEN - 0.1, db(-20))
    # ---- ten seconds: somebody breathes into the phone. it is not him
    k = 1
    while M.T_TEN + 2.1 * k + 1.0 < M.T_THANKS:
        place(amb, stereo(on_line(breath(1.05, inhale=False))), M.T_TEN + 2.1 * k, db(-17))
        k += 1
    place(amb, stereo(cluster(M.T_DROP - M.T_THANKS + 0.6, (69.3, 73.4, 103.8), trem=0.5)), M.T_THANKS - 0.1, db(-26))
    place(amb, stereo(sub_hit(1.8, 32)), M.T_THANKS - 0.35, db(-14))
    place(amb, iface(1), M.T_THANKS_E + 0.1, db(-22))
    # ---- the other side of the door
    place(amb, stereo(sub_hit(1.0, 46)), M.T_UNDER, db(-16))
    for t0 in M.door_hits():
        place(amb, stereo(band(knock(), None, 800), 0.1), t0, db(-14))
        place(amb, stereo(sub_hit(0.35, 60)), t0, db(-20))
    place(amb, stereo(hum(M.T_WAS - M.T_UNDER)), M.T_UNDER, db(-31))
    place(amb, stereo(cluster(M.T_HALT - M.T_UNDER + 0.8, (49.0, 51.9, 73.4, 77.8), trem=0.3)), M.T_UNDER, db(-25))
    cr = decode(os.path.join(LIB, "kenney-rpg/creak2.ogg"), "asetrate=30000,aresample=48000,lowpass=f=1800")
    place(amb, cr, M.T_WAS - 0.45, db(-20))
    place(amb, stereo(sub_hit(2.2, 32)), M.T_WAS, db(-12))
    place(amb, stereo(sting(2.6)), M.T_WAS, db(-24))
    # ---- the call drops: three dead tones, the screen dies, nothing
    tt = np.arange(int(0.22 * SR)) / SR
    bp = np.sin(2 * np.pi * 425 * tt) * np.interp(tt, [0, 0.01, 0.21, 0.22], [0, 1, 1, 0])
    for i in range(3):
        place(amb, stereo(on_line(bp.astype(np.float32))), M.T_ENDED + i * 0.42, db(-22))
    place(amb, stereo(whoosh_down(0.5)), M.T_OFF, db(-25))
    ts, inh = M.T_OFF + 0.5, True
    while ts < M.T_WHISPER - 1.3:
        place(amb, stereo(breath(0.8, inhale=inh), 0.05), ts, db(-31))
        if ts > A(73) - 0.3:                      # and another one, at your left ear
            place(amb, stereo(breath(0.8, inhale=inh), -0.85), ts + 0.12, db(-28))
        ts += 0.85
        inh = not inh
    # ---- something in the dead glass
    place(amb, stereo(cluster(2.0, (73.4, 77.8, 103.8), trem=0.3)), M.T_OFF + 0.2, db(-26))
    # ---- the screen lights once more: it smiles; the mouth opens; it comes
    f = M.T_FACE
    for dt in (0.0, 0.14, 0.25, 1.03):
        place(amb, stereo(clunk()), f + dt, db(-24))
    place(amb, stereo(sting(1.6)), f, db(-28))
    place(amb, stereo(sub_hit(1.8, 36)), f + 0.02, db(-18))
    place(amb, stereo(cluster(M.T_FACE_E - f, (92.5, 98.0, 138.6, 146.8), trem=0.6)), f, db(-34))
    for q in range(5):                            # the neck, vertebra by vertebra
        place(amb, stereo(band(click(0.02), 700, 5200), 0.2), f + 0.62 + 0.13 * q, db(-19))
    place(amb, stereo(sub_hit(1.2, 44)), M.T_FB, db(-15))
    place(amb, stereo(clunk()), M.T_FB, db(-21))
    place(amb, stereo(riser(M.T_FACE_E - M.T_FB, 200, 7000)), M.T_FB, db(-24))
    # the scream: your own "Volta", slowed down and torn
    sc = decode(os.path.join(ROOT, "audio/narracao", tl.TAKES["volta"]["file"]), "atrim=start=0.88:end=1.43,asetpts=PTS-STARTPTS,asetrate=26000,aresample=48000,highpass=f=90")
    sc = np.tanh(sc / (np.abs(sc).max() + 1e-9) * 5.0).astype(np.float32)
    k = min(len(sc), int((M.T_FACE_E - M.T_FC + 0.02) * SR))
    sc = sc[:k] * env(k, [(0, 0), (0.05, 1), (k / SR - 0.02, 1), (k / SR, 0)])[:, None]
    place(amb, sc, M.T_FC, db(-18))
    place(amb, stereo(sting(0.8)), M.T_FC, db(-18))
    place(amb, stereo(sub_hit(1.4, 34)), M.T_FC, db(-10))
    place(amb, iface(1), M.T_FACE_E - 0.2, db(-16))
    # ---- the choice card
    c0 = M.T_CARD
    place(amb, stereo(sub_hit(2.0, 34)), c0, db(-15))
    place(amb, stereo(cluster(dur - c0, (41.2, 43.6, 61.7))), c0, db(-28))
    t3 = T.end_voice + 0.2
    for i in range(3):
        place(amb, stereo(tick()), t3 + i, db(-18))
    place(amb, stereo(sub_hit(1.6, 40)), t3 + 3, db(-15))


def design_p4(amb, n, dur, C):
    """PARTE FINAL. The corridor (a wet room, two sets of steps), the door, the light, the white, and then a place with
    no drone at all: fridge hum, a clock. Then the buzz."""
    M, T = C["M"], C["T"]
    A, B, Cw = M.A, M.B, M.C
    iface = lambda k: decode(os.path.join(LIB, "kenney-interface/glitch_00%d.ogg" % k))
    carpet = [decode(os.path.join(NAT, "Footstep/FootstepGrass0%d.wav" % i), "lowpass=f=2200,highpass=f=60") for i in (1, 2, 3, 4)]
    behind = [band(s, None, 900) * np.array([0.7, 1.15], np.float32) for s in carpet]

    def bed(notes, t0, t1, g, trem=0.0):
        place(amb, stereo(cluster(t1 - t0, notes, trem=trem)), t0, db(g))

    def room(t0, t1, g):
        rt = band(rng.normal(0, 1, int((t1 - t0) * SR)).astype(np.float32), 30, 140)
        place(amb, stereo(norm(rt)) * env(len(rt), [(0, 0), (0.3, 1), (t1 - t0 - 0.2, 1), (t1 - t0, 0)])[:, None], t0, db(g))
    # ---- one lit door, two shapes
    place(amb, stereo(sub_hit(1.8, 36)), 0.0, db(-16))
    bed((41.2, 43.6, 61.7), 0.0, M.T_TITLE + 0.3, -27)
    for i in range(int(M.T_TITLE / 0.62)):
        place(amb, carpet[i % 4], 0.62 * i + 0.05, db(-27))
        if 0.62 * i > M.T_TWO:
            place(amb, behind[(i + 2) % 4], 0.62 * i + 0.12, db(-21))
    place(amb, stereo(riser(1.4, 150, 6000)), M.T_TITLE - 1.4, db(-26))
    place(amb, stereo(sub_hit(2.4, 32)), M.T_TITLE, db(-12))
    place(amb, iface(2), M.T_TITLE, db(-23))
    # ---- the dark
    room(M.T_DARK, M.T_THUD, -37)
    td = M.T_DARK + 1.0
    while td < M.T_LIGHT:
        place(amb, stereo(drip(), rng.uniform(-0.7, 0.7)), td, db(rng.uniform(-36, -31)))
        td += rng.uniform(1.8, 4.2)
    ts, inh = M.T_DARK + 0.3, True
    while ts < M.T_WHISPER - 0.9:
        place(amb, stereo(breath(0.85, inhale=inh), -0.85), ts, db(-28))
        ts += 0.9
        inh = not inh
    bed((73.4, 77.8, 103.8), A(18), M.T_WHISPER_E + 0.3, -29, 0.3)
    # ---- run
    place(amb, stereo(whoosh_down(0.5)), M.T_RUN, db(-23))
    place(amb, stereo(sub_hit(1.4, 40)), M.T_RUN + 0.05, db(-15))
    for i, s in enumerate(M.my_steps()):
        place(amb, carpet[i % 4], s, db(-23))
    for i, s in enumerate(M.its_steps()):
        place(amb, behind[i % 4], s, db(-18))
        place(amb, stereo(sub_hit(0.3, 52)), s, db(-27))
    panting(amb, M.T_RUN + 0.5, M.T_PART1, 0.62, -27)
    panting(amb, M.T_PRINTS, M.T_XS, 0.66, -30)
    place(amb, stereo(heartbeat(int((M.T_XS - M.T_RUN) / 0.5), 0.5)), M.T_RUN, db(-25))
    bed((41.2, 43.6, 61.7), M.T_RUN, M.T_PART1, -28)
    place(amb, iface(1), M.T_PART1, db(-24))
    place(amb, stereo(hum(M.T_EYES - M.T_PART1)), M.T_PART1, db(-33))
    place(amb, stereo(whoosh_down(0.45), -0.2), M.T_EYES, db(-26))
    bed((73.4, 77.8, 103.8), M.T_EYES, M.T_PRINTS, -28, 0.4)
    # ---- the X's
    bed((55.0, 58.3, 82.4), M.T_XS, M.T_DOOR, -29, 0.2)
    for q in (A(65) + 0.5, M.T_WALL + 0.1):
        place(amb, stereo(scrape(0.5), 0.4), q, db(-29))
    for w_ in (67, 69):
        place(amb, stereo(sub_hit(0.8, 48)), M.Ae(w_) + 0.02, db(-20))
    place(amb, stereo(sub_hit(1.8, 34)), M.Ae(70) + 0.03, db(-15))
    place(amb, stereo(sting(1.8)), M.Ae(70) + 0.03, db(-28))
    q = M.Ae(83) + 0.02
    while q < M.T_NEWX:
        place(amb, stereo(tick()), q, db(-22))
        q += 0.16
    for q in (A(85) - 0.1, A(88) - 0.05):
        place(amb, stereo(scrape(0.32), 0.1), q, db(-19))
    place(amb, stereo(sub_hit(2.0, 34)), M.Ae(96) + 0.03, db(-13))
    # ---- the door
    place(amb, stereo(band(knock(), None, 900)), B(3) + 0.42, db(-15))
    place(amb, stereo(rattle(0.5)), M.Be(4) + 0.02, db(-19))
    place(amb, stereo(hum(M.T_TURN - M.T_DOOR)), M.T_DOOR, db(-37))
    place(amb, stereo(sting(1.8), 0.3), M.Be(11) + 0.05, db(-27))
    place(amb, stereo(heartbeat(int((M.T_LIGHT - M.T_STOP) / 0.62), 0.62)), M.T_STOP, db(-22))
    place(amb, lowbatt_st(), M.Be(16) + 0.05, db(-26))
    place(amb, stereo(whoosh_down(0.5)), M.T_TURN, db(-27))
    # ---- the light on its face: a hit, then almost nothing
    f = M.T_LIGHT
    for dt in (0.0, 0.13, 0.25):
        place(amb, stereo(clunk()), f + dt, db(-24))
    place(amb, stereo(sub_hit(2.2, 34)), f, db(-11))
    place(amb, stereo(sting(2.4)), f, db(-21))
    bed((92.5, 98.0, 138.6), f, M.T_CHEST, -33, 0.5)
    for s0 in (M.T_SNAP1, M.T_SNAP2, B(72)):           # its neck
        for k in range(3):
            place(amb, stereo(band(click(0.02), 700, 5200), 0.1), s0 + 0.09 * k, db(-19))
    ts, inh = f + 1.2, True
    while ts < M.T_BADGE:
        place(amb, stereo(band(breath(1.1, inhale=inh), None, 1500)), ts, db(-29))
        ts += 1.25
        inh = not inh
    bed((49.0, 51.9, 73.4), M.T_CHEST, M.T_ISYOU, -28, 0.2)
    place(amb, iface(4), M.T_BADGE, db(-26))
    place(amb, stereo(sub_hit(2.0, 34)), M.Be(59) + 0.03, db(-14))
    place(amb, iface(2), M.T_ISYOU, db(-24))
    place(amb, stereo(sub_hit(2.4, 30)), M.Be(66) + 0.02, db(-12))
    bed((41.2, 43.6, 61.7, 65.4), M.T_ISYOU, M.T_PUSH, -27, 0.3)
    place(amb, stereo(sting(1.4)), M.T_ONLY_E, db(-26))
    # ---- the hand, the handle
    for k in range(5):
        place(amb, stereo(band(click(0.02), 600, 4000), 0.3), M.T_HAND + 0.1 + 0.19 * k, db(-22))
    cr = decode(os.path.join(LIB, "kenney-rpg/creak2.ogg"), "asetrate=30000,aresample=48000,lowpass=f=2200")
    place(amb, stereo(clunk()), M.Be(89) + 0.03, db(-13))
    place(amb, cr, M.Be(89) + 0.08, db(-19))
    place(amb, stereo(riser(M.T_PUSH - M.T_GIRA, 120, 5000)), M.T_GIRA, db(-26))
    # ---- you push, it pulls
    place(amb, stereo(sub_hit(1.6, 40)), M.T_PUSH, db(-13))
    place(amb, stereo(hum(M.T_FALL + 0.6 - M.T_PUSH)), M.T_PUSH, db(-28))
    sc = decode(os.path.join(ROOT, "audio/narracao", tl.TAKES["volta"]["file"]), "atrim=start=0.88:end=1.43,asetpts=PTS-STARTPTS,asetrate=26000,aresample=48000,highpass=f=90")
    sc = np.tanh(sc / (np.abs(sc).max() + 1e-9) * 5.0).astype(np.float32)
    s0 = M.Be(93) - 0.04
    k = min(len(sc), int(0.9 * SR))
    place(amb, sc[:k] * env(k, [(0, 0), (0.05, 1), (k / SR - 0.08, 1), (k / SR, 0)])[:, None], s0, db(-19))
    place(amb, stereo(sting(0.8)), M.T_PULL, db(-22))
    place(amb, stereo(riser(M.T_THUD - M.T_FALL, 200, 8000)), M.T_FALL, db(-24))
    place(amb, stereo(sub_hit(1.8, 44)), M.T_THUD, db(-9))
    place(amb, stereo(band(knock(), None, 500)), M.T_THUD, db(-11))
    # ---- a real place: fridges far away, no drone. it should feel like relief
    d_ = M.T_ONE_OUT - M.T_WAKE + 0.4
    fr = stereo(band(hum(d_), 80, 420))
    place(amb, fr * env(fr.shape[0], [(0, 0), (1.2, 1), (d_ - 0.4, 1), (d_, 0)])[:, None], M.T_WAKE - 0.2, db(-38))
    place(amb, stereo(breath(1.1, inhale=True)), M.T_WAKE - 0.35, db(-24))
    place(amb, stereo(breath(1.2, inhale=False)), M.Ce(6) - 0.02, db(-28))
    q = M.T_TICK
    while q < M.T_BUZZ:
        place(amb, stereo(tick()), q, db(-24))
        q += 1.0
    place(amb, stereo(clunk()), M.Ce(25) + 0.02, db(-21))
    for i, s in enumerate(M.out_steps()):
        place(amb, band(carpet[i % 4], 200, None) if i % 2 else carpet[i % 4], s, db(-25))
    # ---- the buzz on the concrete
    q = M.T_BUZZ
    while q < M.T_ANSWER - 0.1:
        place(amb, stereo(buzz(0.55)), q, db(-20 if q < M.T_BUZZ + 0.5 else -26))
        place(amb, stereo(band(rattle(0.5), 300, 3000)), q, db(-31 if q < M.T_BUZZ + 0.5 else -38))
        q += 1.0
    place(amb, stereo(sub_hit(1.8, 34)), M.T_BUZZ, db(-15))
    bed((41.2, 43.6, 61.7), M.T_BUZZ + 0.3, M.T_BLACK, -29, 0.2)
    place(amb, stereo(tick()), M.T_ANSWER, db(-20))
    d_ = M.T_ONE_OUT - M.T_ANSWER
    lh = stereo(on_line(hum(d_)))
    place(amb, lh * env(lh.shape[0], [(0, 0), (0.08, 1), (d_ - 0.05, 1), (d_, 0)])[:, None], M.T_ANSWER, db(-31))
    # ---- the hand
    place(amb, stereo(riser(M.T_SEEN - M.T_LOOK, 120, 4000)), M.T_LOOK, db(-28))
    place(amb, stereo(sub_hit(2.4, 32)), M.Ce(58) + 0.03, db(-12))
    place(amb, stereo(sting(2.0)), M.Ce(58) + 0.03, db(-22))
    place(amb, stereo(whoosh_down(0.5)), M.T_ONE_OUT, db(-26))
    bed((73.4, 77.8, 103.8), M.T_ONE_OUT, M.T_BLACK, -29, 0.4)
    place(amb, stereo(sub_hit(2.6, 30)), M.Ce(65) + 0.02, db(-9))
    place(amb, iface(1), M.T_BLACK - 0.1, db(-20))
    # ---- the end: and, very far, behind a door, somebody still knocking
    place(amb, stereo(sub_hit(2.2, 34)), M.T_END, db(-13))
    bed((41.2, 43.6, 61.7), M.T_END, dur, -30)
    place(amb, stereo(tick()), M.T_COMMENT, db(-24))
    e = T.end_voice + 0.5
    for dt in (0.0, 0.26, 0.52):
        place(amb, stereo(band(knock(), None, 700), 0.2), e + dt, db(-19))
    g = decode(os.path.join(ROOT, "audio/narracao", tl.TAKES["grito"]["file"]), "highpass=f=180,lowpass=f=900")
    g = echo(np.concatenate([g, np.zeros((SR, 2), np.float32)]), (0.21, 0.47, 0.83), (0.5, 0.32, 0.2), 900)
    place(amb, g, e + 0.95, db(-13))


def lowbatt_st():
    x = lowbatt()
    return x if x.ndim == 2 else stereo(x)


def voice_band(x):
    """Zero-phase 250 Hz .. 5 kHz part of x, soft edges (x minus it is exactly the rest)."""
    m = int(2 ** math.ceil(math.log2(len(x))))
    X = np.fft.rfft(x, m)
    f = np.fft.rfftfreq(m, 1 / SR) + 1e-6
    X *= 1 / (1 + (250 / f) ** 6) / (1 + (f / 5000) ** 6)
    return np.fft.irfft(X, m)[: len(x)].astype(np.float32)


def main(kind, out_path):
    C = cues(kind)
    T = C["T"]
    dur = T.DURATION
    n = int(dur * SR)
    amb = np.zeros((n, 2), dtype=np.float32)
    voice = np.zeros((n, 2), dtype=np.float32)
    comp = "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120"
    nd = os.path.join(ROOT, "audio/narracao")
    main_file = os.path.join(nd, tl.TAKES[tl.MAIN.get(kind, kind)]["file"])
    ref = decode(main_file, "highpass=f=75,lowpass=f=9500," + comp)
    NARR = lufs(ref)
    TG = {}
    for sg in T.segs:
        path = os.path.join(nd, tl.TAKES[sg["take"]]["file"])
        ca, cb = edges.cut(sg)                      # cut in real silence; the word itself stays where the picture expects it
        sg = dict(sg, t=sg["t"] - (sg["a"] - ca) / sg["tempo"], a=ca, b=cb)
        trim = "atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.08," % (
            ca, cb, max(0, cb - ca - 0.08))
        tempo = "atempo=%.4f," % sg["tempo"] if abs(sg["tempo"] - 1) > 1e-3 else ""
        if kind in ("p3", "p4") and sg["kind"] == "door":
            place_line(voice, path, trim, comp, sg, NARR)
        elif sg["take"] == "grito":
            v = decode(path, trim + "highpass=f=120,lowpass=f=8000," + comp)
            v = echo(v, (0.07, 0.15, 0.26, 0.4), (0.32, 0.2, 0.12, 0.07), 3500)
            place(voice, level(v, NARR - 0.5), sg["t"])
        elif sg["take"] == "volta":
            v = decode(path, trim + "highpass=f=220,lowpass=f=1900," + comp)
            v = echo(v, (0.11, 0.23, 0.38, 0.6), (0.35, 0.22, 0.12, 0.07), 1500)
            v = v * np.array([1.1, 0.8], np.float32)
            place(voice, level(v, NARR - 3.0), sg["t"])
        elif sg["take"].startswith("porta"):
            v = decode(path, trim + tempo + "highpass=f=180,lowpass=f=2400," + comp)
            v = echo(v, (0.09, 0.19, 0.31), (0.25, 0.14, 0.07), 1800)
            v = v * np.array([0.85, 1.15], np.float32)
            place(voice, level(v, NARR - 2.5), sg["t"])
        else:
            if sg["take"] not in TG:
                TG[sg["take"]] = NARR - lufs(decode(path, "highpass=f=75,lowpass=f=9500," + comp))
            v = decode(path, trim + tempo + "highpass=f=75,lowpass=f=9500," + comp)
            place(voice, v * db(TG[sg["take"]]), sg["t"])
    if kind == "p4":
        design_p4(amb, n, dur, C)
    elif kind == "p3":
        design_p3(amb, n, dur, C)
    elif kind == "p2":
        design_p2(amb, n, dur, C)
    else:
        design(amb, n, dur, C)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2 + voice[:, 1] ** 2) / 2, np.ones(2400) / 2400, mode="same"))
    # hold the bed down through a whole sentence: no pumping between the words
    hop = 480
    lv = np.clip(vrms[: n // hop * hop].reshape(-1, hop).max(1) / (vrms.max() * 0.25 + 1e-9), 0, 1)
    hold = np.array([lv[max(0, i - 55): i + 12].max() for i in range(len(lv))])
    hold = np.interp(np.arange(n), np.arange(len(hold)) * hop + hop / 2, hold)
    hold = np.convolve(hold, np.ones(9600) / 9600, mode="same").astype(np.float32)[:, None]
    # where the words live (250 Hz to 5 kHz) the bed steps back 16 dB; the lows and the air only 4
    mid = np.stack([voice_band(amb[:, c]) for c in (0, 1)], 1)
    amb = (amb - mid) * (1 - 0.37 * hold) + mid * (1 - 0.84 * hold)
    if kind in ("p3", "p4"):                       # phones do not play it, the limiter would only push the voice with it
        amb -= 0.55 * band(amb, None, 110, 0.12)
    mixb = voice + amb
    b0, b1 = C["black"]
    gate = env(n, [(0, 1), (b0 + 0.35, 1), (b0 + 0.6, 0.0), (b1 - 0.05, 0.0), (b1 + 0.1, 1), (dur, 1)])
    mixb *= gate[:, None]
    mixb *= env(n, [(0, 1), (dur - 0.4, 1), (dur, 0)])[:, None]
    mixb /= np.abs(mixb).max() / 0.89
    tmp = out_path + ".raw.wav"
    if os.environ.get("STEMS"):
        np.savez(os.environ["STEMS"], voice=band(voice.mean(1), None, 7000)[::3], amb=band(amb.mean(1), None, 7000)[::3], hold=hold[::480, 0])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0", tmp],
                   input=mixb.astype(np.float32).tobytes(), check=True)
    meas = subprocess.run(["ffmpeg", "-v", "info", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=20:print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    # one fixed gain, then a limiter: loudnorm silently turns dynamic when the peaks do not fit, and rides the voice
    af = "volume=%.2fdB" % (-16.0 - float(m["input_i"]))
    print("raw %s LUFS, peak %s, target_offset %s" % (m["input_i"], m["input_tp"], m["target_offset"]), m["normalization_type"])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af + ",alimiter=limit=0.84:attack=4:release=120:level=false",
                    "-ar", str(SR), "-c:a", "pcm_s24le", out_path], check=True)
    os.remove(tmp)
    print("audio:", out_path)


if __name__ == "__main__":
    k = sys.argv[1]
    main(k, sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out/_audio_%s.wav" % k))
