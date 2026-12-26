"""BACKROOMS: frame renderer for both previews. python render.py pov|cls [--start s --end s]."""
import argparse
import importlib
import math
import os
import subprocess
from multiprocessing import Pool

import look
import tl

ROOT = tl.ROOT
W, H, FPS = look.W, look.H, look.FPS
MOD = {"pov": "pov", "cls": "cls", "full": "full", "p2": "p2", "p3": "p3", "p4": "p4"}
_S = {}


def scene(kind):
    if kind not in _S:
        _S[kind] = importlib.import_module(MOD[kind])
    return _S[kind]


def render_range(args):
    kind, f0, f1, path = args
    sc = scene(kind)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                             "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0", "-an",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", path],
                            stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(sc.render_frame(f).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed for " + path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["pov", "cls", "full", "p2", "p3", "p4"])
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    T = scene(a.kind).T
    end = a.end if a.end is not None else T.DURATION
    out = os.path.join(ROOT, f"out/_video_{a.kind}.mp4")
    f0, f1 = int(round(a.start * FPS)), int(round(end * FPS))
    n = a.workers
    step = math.ceil((f1 - f0) / (n * 3))
    tmp = os.path.dirname(out)
    jobs = [(a.kind, f0 + i * step, min(f1, f0 + (i + 1) * step), os.path.join(tmp, f"_{a.kind}_part{i:02d}.mp4"))
            for i in range(n * 3) if f0 + i * step < f1]
    with Pool(n) as pool:
        parts = pool.map(render_range, jobs, chunksize=1)
    lst = os.path.join(tmp, f"_{a.kind}_parts.txt")
    with open(lst, "w") as fh:
        for pth in parts:
            fh.write(f"file '{pth}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    for pth in parts:
        os.remove(pth)
    os.remove(lst)
    print("video:", out)


if __name__ == "__main__":
    main()
