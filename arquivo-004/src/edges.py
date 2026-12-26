"""Where a take may really be cut: the word timings of the generator are approximate (up to ~150 ms late), so every
cut is moved into the measured silence between the two words. Run directly for an audit of all the episodes."""
import os
import subprocess

import numpy as np

import tl

HOP = 0.005
_E = {}


def envelope(take):
    if take not in _E:
        path = os.path.join(tl.ROOT, "audio/narracao", tl.TAKES[take]["file"])
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32)
        x = x[: len(x) // 80 * 80].reshape(-1, 80)
        e = np.convolve((x ** 2).mean(1), np.ones(3) / 3, "same")
        _E[take] = 10 * np.log10(e + 1e-9)
    return _E[take]


def silence(take, i):
    """The quiet stretch (start, end) before word i of the take (i = number of words: after the last one)."""
    e = envelope(take)
    ws = tl.TAKES[take]["words"]
    n = len(e)
    lo = 0.0 if i == 0 else (ws[i - 1]["start"] + ws[i - 1]["end"]) / 2 - 0.05
    hi = n * HOP if i == len(ws) else ws[i]["start"] + 0.12
    k0, k1 = max(0, int(lo / HOP)), min(n, int(hi / HOP))
    thr = np.sort(e)[-8] - 37
    for _ in range(12):
        q = e[k0:k1] < thr
        # a bump shorter than 25 ms inside a silence is noise, not voice
        d = np.diff(np.concatenate([[True], q, [True]]).astype(int))
        for s_, f_ in zip(np.where(d == -1)[0], np.where(d == 1)[0]):
            if (f_ - s_) * HOP < 0.025:
                q[s_:f_] = True
        d = np.diff(np.concatenate([[False], q, [False]]).astype(int))
        s, f = np.where(d == 1)[0], np.where(d == -1)[0]
        if len(s) and (f - s).max() * HOP >= 0.03:
            j = int(np.argmax(f - s))
            return (k0 + s[j]) * HOP, (k0 + f[j]) * HOP
        thr += 2
    m = k0 + int(np.argmin(e[k0:k1]))
    return m * HOP, m * HOP


def cut(sg):
    """Real (start, end) to read from the take for a timeline segment, inside silence on both sides."""
    q0, q1 = silence(sg["take"], sg["i0"])
    a = max(q0, q1 - 0.09)
    r0, r1 = silence(sg["take"], sg["i1"] + 1)
    b = min(r1 - 0.01, r0 + 0.30) if r1 - r0 > 0.05 else r1
    return a, max(b, r0)


if __name__ == "__main__":
    for kind in ("full", "p2", "p3", "p4"):
        T = tl.Timeline(kind)
        bad = []
        for sg in T.segs:
            q0, q1 = silence(sg["take"], sg["i0"])
            r0, r1 = silence(sg["take"], sg["i1"] + 1)
            ws = tl.TAKES[sg["take"]]["words"]
            head, tail = (sg["a"] + 0.01 - q1) * 1000, (r0 - (sg["b"] - 0.03)) * 1000
            if head > 15 or tail > 15:
                bad.append("%6.1fs %-9s '%s' head cut %3d ms, tail '%s' cut %3d ms" % (
                    sg["t"], sg["take"], ws[sg["i0"]]["text"], max(0, head), ws[sg["i1"]]["text"], max(0, tail)))
        print(kind, "%d of %d cuts eat into the voice" % (len(bad), len(T.segs)))
        print("\n".join("   " + b for b in bad))
