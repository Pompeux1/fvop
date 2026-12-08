#!/usr/bin/env python3
"""ARQUIVO 001 — sound design and mix (narration-led, restrained, analog).

Layers: narration (ElevenLabs takes, light 'old recording' band-limit), low drone, TV static,
truck engine, distant crickets, three muffled knocks, signal clicks, faint eerie music bed
(bundled library: Darkest Child, CC-BY Kevin MacLeod), tape hiss at the scene-03 transition.
Synthesised layers are generated here with numpy (no external samples).
"""
import json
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


def main(out_path, dur=TL.DURATION):
    n = int(dur * SR)
    amb = np.zeros((n, 2), dtype=np.float32)     # everything except voice (ducked)
    voice = np.zeros((n, 2), dtype=np.float32)

    # ---- narration (band-limited like an old broadcast, still fully intelligible)
    for item in TL.NARRATION:
        take = TL.TAKES[item["take"]]
        v = decode(os.path.join(ROOT, "audio/narracao", take["file"]),
                   "highpass=f=75,lowpass=f=9500,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120")
        place(voice, v, item["start"], 1.0)

    # ---- low drone, whole piece
    place(amb, stereo(drone(dur)) * env(n, [(0, 0), (0.6, 0), (2.0, 1), (dur - 0.4, 1), (dur, 0.3)])[:, None],
          0, db(-27))

    # ---- TV static: searching (0-1s), faint bed under scene 01, bursts on distortions/cuts
    st = static(dur)
    st_env = env(n, [(0, 0), (0.15, 0), (0.25, 1.0), (0.95, 1.0), (1.02, 0.06), (10.8, 0.05),
                     (10.85, 0.0), (19.55, 0.0), (19.7, 0.5), (dur, 0.9)])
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

    # ---- duck ambience under the voice (smooth sidechain)
    vrms = np.sqrt(np.convolve((voice[:, 0] ** 2), np.ones(2400) / 2400, mode="same"))
    duck = 1.0 - 0.45 * np.clip(vrms / (vrms.max() * 0.25 + 1e-9), 0, 1)
    k = np.ones(4800) / 4800
    duck = np.convolve(duck, k, mode="same").astype(np.float32)
    mix = voice + amb * duck[:, None]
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
