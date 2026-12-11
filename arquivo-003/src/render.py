"""SKINWALKER — frame renderer: scenes on a 2x canvas -> LANCZOS -> film finish -> karaoke captions."""
import argparse
import math
import os
import subprocess
from multiprocessing import Pool

from PIL import Image

import timeline as TL
import look
import scenes003

ROOT = TL.ROOT
W, H, SW, SH, FPS = look.W, look.H, look.SW, look.SH, look.FPS


def render_frame(f):
    t = f / FPS
    img = Image.new("RGB", (SW, SH), (0, 0, 0))
    shot = TL.shot_at(t)["id"]
    fx = scenes003.draw(img, t, shot)
    im1 = img.resize((W, H), Image.LANCZOS)
    out = look.finish(im1, f, fx)
    if not fx.get("nocap") and not fx.get("blackout"):
        look.captions(out, t, TL.chunk_at(t))
    return out


def render_range(args):
    f0, f1, path = args
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                             "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0", "-an",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", path],
                            stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(render_frame(f).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed for " + path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=TL.DURATION)
    ap.add_argument("--out", default=os.path.join(ROOT, "out/_video.mp4"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    f0, f1 = int(round(a.start * FPS)), int(round(a.end * FPS))
    n = a.workers
    step = math.ceil((f1 - f0) / (n * 3))
    tmp = os.path.dirname(a.out)
    os.makedirs(tmp, exist_ok=True)
    jobs = [(f0 + i * step, min(f1, f0 + (i + 1) * step), os.path.join(tmp, f"_part{i:02d}.mp4"))
            for i in range(n * 3) if f0 + i * step < f1]
    with Pool(n) as pool:
        parts = pool.map(render_range, jobs, chunksize=1)
    lst = os.path.join(tmp, "_parts.txt")
    with open(lst, "w") as fh:
        for pth in parts:
            fh.write(f"file '{pth}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", a.out],
                   check=True)
    for pth in parts:
        os.remove(pth)
    os.remove(lst)
    print("video:", a.out)


if __name__ == "__main__":
    main()
