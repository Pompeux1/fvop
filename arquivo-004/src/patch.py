"""Re-render only some stretches of a finished _video_KIND.mp4 and put them back in place.
python patch.py KIND a-b a-b ... (seconds)"""
import os
import subprocess
import sys
from multiprocessing import Pool

import render
from render import FPS, H, ROOT, W

if __name__ == "__main__":
    kind, out = sys.argv[1], os.path.join(ROOT, "out")
    jobs = []
    for r in sys.argv[2:]:
        a, b = (int(round(float(v) * FPS)) for v in r.split("-"))
        for f in range(a, b, 40):
            jobs.append((kind, f, min(b, f + 40), os.path.join(out, "_%s_patch%05d.mp4" % (kind, f))))
    print(sum(j[2] - j[1] for j in jobs), "frames", flush=True)
    with Pool(4) as pool:
        for q in pool.imap_unordered(render.render_range, jobs, chunksize=1):
            print(os.path.basename(q), flush=True)
    src, tmp = os.path.join(out, "_video_%s.mp4" % kind), os.path.join(out, "_video_%s_new.mp4" % kind)
    size = W * H * 3 // 2
    read = lambda p: subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    base, new, f, n = read(src), {j[1]: j for j in jobs}, 0, 0
    cur = None
    while True:
        old = base.stdout.read(size)
        if len(old) < size:
            break
        if f in new:
            cur = (read(new[f][3]), new[f][2])
        if cur:
            old = cur[0].stdout.read(size)
            assert len(old) == size, f
            n += 1
            if f + 1 == cur[1]:
                cur = None
        enc.stdin.write(old)
        f += 1
    enc.stdin.close()
    assert enc.wait() == 0
    os.replace(tmp, src)
    for j in jobs:
        os.remove(j[3])
    print("ALLDONE", f, "frames,", n, "replaced")
