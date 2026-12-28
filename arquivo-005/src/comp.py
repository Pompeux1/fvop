"""Compositor: keys -> 30 fps film. Hand-held camera, haze, torch beam, dust, rain, title in light, captions, vote card.
comp.py KIND                 the whole film, in parallel -> out/_video_KIND.mp4
comp.py KIND --still t1,t2.. out.png   contact sheet"""
import math
import os
import subprocess
import sys

if "--part" in sys.argv:
    os.environ["NT"] = "1"
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import film  # noqa: E402
import grade  # noqa: E402
import look  # noqa: E402
import shots  # noqa: E402
from film import ease, smooth, wob  # noqa: E402

FPS = 30
W, H = 810, 1440                                         # linear stage; the grade brings it to 1080x1920
KW, KH = 648, 1152
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../out"))


def soft(a, s):
    """Gaussian blur of a small float picture."""
    n = int(s * 3) + 1
    g = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    g /= g.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, mode="edge"), g, "valid"), ax, a)
    return a.astype(np.float32)


class Film:
    def __init__(self, kind):
        self.kind, self.F = kind, shots.FILMS[kind]()
        self.S, self.T = self.F["S"], self.F["T"]
        self.clips = {}
        self.titles = {}

    def shot(self, t):
        for s in self.S:
            if s["t0"] <= t < s["t1"]:
                return s
        return self.S[-1]

    def clip(self, s):
        n = s.get("src", s["name"])
        if n not in self.clips:
            self.clips = {n: film.Clip(os.path.join(film.KEYS, self.kind + "_" + n), s["ks"])}
        return self.clips[n]

    # ---- the operator's body
    def body(self, s, t):
        """Shift (fraction of the width), roll (degrees), zoom."""
        a, q = s.get("hand", 0.5), sum(map(ord, s["name"]))
        x = a * (0.0045 * wob(t, q, 0.45) + 0.0011 * wob(t, q + 1, 2.6))
        y = a * (0.0050 * wob(t, q + 2, 0.40) + 0.0012 * wob(t, q + 3, 2.9))
        r = a * (0.28 * wob(t, q + 4, 0.35) + 0.05 * wob(t, q + 5, 2.2))
        if "walk" in s:
            p = math.pi * s["walk"] * (t - s["t0"])
            y += 0.0105 * abs(math.sin(p)) - 0.005
            x += 0.0050 * math.sin(p)
            r += 0.35 * math.sin(p)
        for h, k in s.get("shake", ()):
            d = t - h
            if 0 <= d < 0.6:
                e = k * math.exp(-d * 13)
                x += 0.007 * e * math.sin(d * 71)
                y += 0.013 * e * math.cos(d * 58)
                r += 0.55 * e * math.sin(d * 47)
        z = s.get("zoom", 1.0)
        return x, y, r, 1.055 * (z(t) if callable(z) else z)

    def matrix(self, s, off):
        def M(ts):
            x, y, r, z = self.body(s, ts + off)
            c = KW / W / z
            a = math.radians(r)
            ca, sa = c * math.cos(a), c * math.sin(a)
            return [[ca, -sa, KW / 2 + x * KW - ca * W / 2 + sa * H / 2], [sa, ca, KH / 2 + y * KW - sa * W / 2 - ca * H / 2]]
        return M

    # ---- linear picture
    def linear(self, t):
        s = self.shot(t)
        off = s.get("off", 0.0)
        gains = s["lamps"](t)
        fog = s.get("fog")
        a, z = self.clip(s).frame(t - off, gains, self.matrix(s, off), (W, H), shutter=1 / 60, fog=fog, maxsub=s.get("sub", 10))
        cam = s["cam"](t)
        lit = max([float(np.max(v)) for v in gains.values()] + [0])
        if s.get("sky"):
            a = self.sky(a, z, t, gains)
        if s.get("beam"):
            a = a + self.beam(s, t, cam, z, float(gains.get("torch", 0)))
        if s.get("dust") and lit > 0.02:
            self.dust(a, s, t, cam, z, gains)
        if s.get("rain"):
            a = a + self.rain(t, s["rain"], gains)[..., None] * np.float32([0.75, 0.88, 1.1])
        return a, z, s

    def inv(self, s, t):
        """Key pixels -> output pixels."""
        m = np.vstack([self.matrix(s, 0.0)(t), [0, 0, 1]])
        return np.linalg.inv(m)

    def beam(self, s, t, cam, z, g):
        p, d, half, k = s["beam"](t)
        d = np.asarray(d, float)
        d = d / np.linalg.norm(d)
        q = 3
        w, h = W // q, H // q
        zs = np.ascontiguousarray(z[::q, ::q][:h, :w]).astype(np.float32)
        f = h / 2 / math.tan(math.radians(cam[3]) / 2) * self.body(s, t)[3]
        R = film.look(*cam[:3])
        b = film.beam(zs, R, np.asarray(cam[0], float), f, w, h, np.asarray(p, float), d, math.cos(math.radians(half)), 14.0, 1.0, 1.0, w, h)
        b = np.asarray(Image.fromarray(soft(b, 2)).resize((W, H), Image.BICUBIC))
        n = self.smoke(t)
        return (0.030 * k * g * np.minimum(b, 6.0) * (0.55 + 0.9 * n))[..., None] * np.float32([1.0, 0.90, 0.74])

    _sm = None

    def smoke(self, t):
        if Film._sm is None:
            r = np.random.default_rng(5)
            a = np.zeros((512, 512), np.float32)
            for o in (4, 8, 16, 32):
                g = r.random((o, o)).astype(np.float32)
                g = np.tile(g, (3, 3))
                a += np.asarray(Image.fromarray(g).resize((1536, 1536), Image.BICUBIC))[512:1024, 512:1024] / o ** 0.6
            Film._sm = (a - a.min()) / (a.max() - a.min())
        x, y = int(t * 9) % 512, int(t * 5) % 512
        fx, fy = t * 9 % 1, t * 5 % 1
        a = np.roll(Film._sm, (-y, -x), (0, 1))
        a = np.asarray(Image.fromarray(np.tile(a, (2, 1))).transform((W, H), Image.AFFINE, (0.55, 0, fx, 0, 0.55, fy), Image.BICUBIC))
        return a

    def dust(self, a, s, t, cam, z, gains):
        n = s["dust"] * 5
        r = np.random.default_rng(sum(map(ord, s["name"])) * 31)
        box = np.array([3.2, 3.2, 2.4])
        P = r.random((n, 3)) * box
        ph = r.random((n, 4)) * 6.28
        v = (r.random((n, 3)) - 0.5) * np.array([0.05, 0.05, 0.03])
        P = P + v * t + 0.03 * np.sin(t * (0.3 + 0.4 * ph[:, :3] / 6.28) + ph[:, :3])
        loc = np.asarray(cam[0], float)
        R = film.look(*cam[:3])
        ctr = loc - R[2] * 1.7
        P = (P - ctr + box / 2) % box + ctr - box / 2      # an endless room of dust round the camera
        x, y, d = film.project(P, cam, KW, KH)
        m = self.inv(s, t)
        X, Y = m[0, 0] * x + m[0, 1] * y + m[0, 2], m[1, 0] * x + m[1, 1] * y + m[1, 2]
        k = max(1, W // 90)
        sm = soft(np.asarray(Image.fromarray(a.mean(-1)).resize((W // k, H // k), Image.BOX), np.float32), 4)
        bm = s["beam"](t) if s.get("beam") else None
        if bm:
            bp, bd = np.asarray(bm[0], float), np.asarray(bm[1], float)
            bd = bd / np.linalg.norm(bd)
        tint = np.float32([1.0, 0.98, 0.92])
        for i in range(n):
            if not 0.25 < d[i] < 3.2 or not -20 < X[i] < W + 20 or not -20 < Y[i] < H + 20:
                continue
            xi, yi = min(max(int(X[i]), 0), W - 1), min(max(int(Y[i]), 0), H - 1)
            if d[i] > z[yi, xi]:
                continue
            g = 0.30 * min(1.2, float(sm[min(yi // k, sm.shape[0] - 1), min(xi // k, sm.shape[1] - 1)])) + 0.0015
            if bm:
                q = P[i] - bp
                l = np.linalg.norm(q) + 1e-6
                if q @ bd / l > math.cos(math.radians(bm[2])):
                    g += 0.5 * float(gains.get("torch", 0)) / (l * l + 0.3)
            g *= (0.55 + 0.45 * math.sin(t * 1.3 + ph[i, 3])) * min(1.0, (d[i] - 0.25) / 0.3)
            blur = abs(1 / d[i] - 1 / 1.5) * 3.4 * H / 1440
            sg = 0.75 + blur
            g *= 2.2 / (sg * sg) ** 0.75
            n0 = int(sg * 2.6) + 1
            cx, cy = int(round(X[i])), int(round(Y[i]))
            x0, x1, y0, y1 = max(0, cx - n0), min(W, cx + n0 + 1), max(0, cy - n0), min(H, cy + n0 + 1)
            if x0 >= x1 or y0 >= y1:
                continue
            e = np.exp(-0.5 * ((np.arange(x0, x1) - X[i]) / sg) ** 2)[None] * np.exp(-0.5 * ((np.arange(y0, y1) - Y[i]) / sg) ** 2)[:, None]
            a[y0:y1, x0:x1] += (g * e)[..., None].astype(np.float32) * tint

    def sky(self, a, z, t, gains):
        m = np.clip((z - 60) / 60, 0, 1)[..., None]
        n = np.clip(self.smoke(t * 1.6), 0, 1)
        yy = np.linspace(1, 0, H, dtype=np.float32)[:, None]
        fl = float(gains.get("flash", 0))
        c = (0.004 + 0.030 * n ** 2 * (0.4 + yy) + fl * (0.05 + 0.55 * n ** 1.5) * (0.35 + yy))[..., None] * np.float32([0.62, 0.78, 1.15])
        return a * (1 - m) + c * m

    def rain(self, t, k, gains):
        """Three depths of rain, each drop with its own streak."""
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        r = np.random.default_rng(77)
        for n, v, ln, wd, br in ((260, 1500, 34, 1, 60), (110, 2300, 70, 1, 95), (26, 3400, 150, 2, 90)):
            q = r.random((n, 3))
            for i in range(n):
                per = (H + 400) / v
                c = (t / per + q[i, 0])
                y = (c % 1) * (H + 400) - 200
                rr = np.random.default_rng(int(c) * 1009 + i * 7 + n)
                x = rr.random() * (W + 200) - 100 + (y / H) * -60
                d.line([(x, y), (x + 0.045 * ln, y - ln * (0.7 + 0.6 * q[i, 1]))], fill=int(br * (0.5 + 0.5 * q[i, 2])), width=wd)
        e = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
        return e * k * (0.16 + 0.9 * float(gains.get("flash", 0)))

    # ---- title: letters of light, like a tube that will not start
    def title(self, a, t):
        t0, t1 = self.F["title"]
        if not t0 - 0.05 <= t < t1:
            return a
        if not self.titles:
            for nm, rows in (("big", (("LOIRA DO", 178, 600), ("BANHEIRO", 188, 790))), ("small", (("ARQUIVO 005", 44, 480),))):
                im = Image.new("L", (W * 2, H * 2), 0)
                d = ImageDraw.Draw(im)
                for tx, sz, y in rows:
                    f = look.font(look.ANTON, sz * 1.5, ss=1)
                    sp = 5 if nm == "big" else 22
                    ws = [f.getlength(c) + sp for c in tx]
                    x = W - (sum(ws) - sp) / 2
                    for c, w in zip(tx, ws):
                        d.text((x, y * 1.5), c, font=f, fill=255, anchor="lm")
                        x += w
                self.titles[nm] = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
        u = t - t0
        on = 0.0 if u < 0 else 1.0
        for x0, x1, v in ((0.07, 0.15, 0.06), (0.20, 0.24, 0.35), (0.31, 0.42, 0.04), (0.60, 0.63, 0.5)):
            if x0 <= u < x1:
                on = v
        on *= 0.96 + 0.04 * math.sin(t * 377)
        if t > t1 - 0.16:
            on *= 0.25 if t > t1 - 0.10 else 0.7
        big, sm = self.titles["big"], self.titles["small"]
        z = 1 + 0.018 * u
        big = np.asarray(Image.fromarray(big).transform((W, H), Image.AFFINE, (1 / z, 0, W / 2 - W / 2 / z, 0, 1 / z, 695 * .75 - 695 * .75 / z), Image.BICUBIC))
        return a + 1.75 * on * big[..., None] * np.float32([0.80, 1.0, 0.94]) + 0.55 * min(1, max(0, u) * 4) * sm[..., None] * np.float32([1.0, 0.62, 0.30])

    # ---- vote
    def vote(self, im, t):
        v = self.F["vote"]
        if t < v["a"]:
            return im
        S = 2
        ov = Image.new("RGBA", (1080 * S, 420 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for i, (t0, (hd, tx), col) in enumerate(((v["a"], v["left"], (232, 58, 74)), (v["b"], v["right"], (92, 196, 232)))):
            u = min(1, max(0, (t - t0) / 0.28))
            if u <= 0:
                continue
            u = 1 - (1 - u) ** 3
            pulse = 0.5 + 0.5 * math.sin((t - v["end"]) * 5.2 + i * math.pi) if t > v["end"] else 0.0
            cx = (292 if i == 0 else 788)
            cy = 200 + 40 * (1 - u)
            w, h = 456 + 10 * pulse, 268 + 6 * pulse
            al = int(255 * u)
            box = [(cx - w / 2) * S, (cy - h / 2) * S, (cx + w / 2) * S, (cy + h / 2) * S]
            d.rounded_rectangle(box, 30 * S, fill=(6, 12, 14, int(205 * u)), outline=col + (al,), width=int((4 + 3 * pulse) * S))
            ix, iy = cx * S, (cy - 74) * S
            if i == 0:                                   # heart
                r = 21 * S * (1 + 0.12 * pulse)
                d.ellipse((ix - 2 * r + 2, iy - r, ix + 2, iy + r), fill=col + (al,))
                d.ellipse((ix - 2, iy - r, ix + 2 * r - 2, iy + r), fill=col + (al,))
                d.polygon([(ix - 1.90 * r, iy + 0.42 * r), (ix + 1.90 * r, iy + 0.42 * r), (ix, iy + 2.45 * r)], fill=col + (al,))
            else:                                        # speech bubble
                q = 1 + 0.10 * pulse
                d.rounded_rectangle((ix - 44 * S * q, iy - 25 * S * q, ix + 44 * S * q, iy + 27 * S * q), 18 * S, fill=col + (al,))
                d.polygon([(ix - 24 * S, iy + 24 * S), (ix - 2 * S, iy + 24 * S), (ix - 26 * S, iy + 48 * S)], fill=col + (al,))
                for k in (-1, 0, 1):
                    d.ellipse((ix + (k * 20 - 5) * S, iy - 4 * S, ix + (k * 20 + 5) * S, iy + 6 * S), fill=(6, 12, 14, al))
            f = look.font(look.ANTON, 38, ss=S)
            while f.getlength(hd) > 410 * S:
                f = look.font(look.ANTON, f.size / S - 1, ss=S)
            d.text((ix, (cy + 26) * S), hd, font=f, fill=col + (al,), anchor="mm")
            f = look.font(look.ANTON, 54, ss=S)
            while f.getlength(tx) > 412 * S:
                f = look.font(look.ANTON, f.size / S - 1, ss=S)
            d.text((ix, (cy + 88) * S), tx, font=f, fill=(244, 246, 250, al), anchor="mm")
        ov = ov.resize((1080, 420), Image.LANCZOS)
        im = im.convert("RGBA")
        im.alpha_composite(ov, (0, 175))
        return im.convert("RGB")

    def frame(self, t):
        a, z, s = self.linear(t)
        a = self.title(a, t)
        im = grade.develop(a, ev=s.get("ev", 0.0), seed=int(t * FPS) + 11, size=(1080, 1920))
        im = self.vote(im, t)
        c = self.T.chunk_at(t)
        if c:
            look.captions(im, t, c)
        return im


def part(kind, f0, f1, out):
    F = Film(kind)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-threads", "1", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(F.frame(f / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    os.replace(out + ".tmp.mp4", out)


def main(kind, jobs=4):
    from concurrent.futures import ThreadPoolExecutor
    F = Film(kind)
    n = int(F.T.DURATION * FPS)
    os.makedirs(OUT, exist_ok=True)
    cuts = [0] + [int(math.ceil(s["t0"] * FPS - 1e-6)) for s in F.S[1:]] + [n]       # one part per shot (or less), so the keys stay in memory
    ps = []
    for a, b in zip(cuts, cuts[1:]):
        m = max(1, round((b - a) / 100))
        e = [a + (b - a) * i // m for i in range(m + 1)]
        ps += list(zip(e, e[1:]))
    todo = [(a, b, OUT + "/_part_%s_%05d.mp4" % (kind, a)) for a, b in ps if b > a]

    def ready(f):                                    # READY=1: only the shots whose keys are all there
        s = F.shot((f + 0.5) / FPS)
        d = os.path.join(film.KEYS, kind + "_" + s.get("src", s["name"]))
        return all(os.path.exists(d + "/k%04d.npz" % i) for i in range(len(s["ks"])))
    if os.environ.get("READY"):
        todo = [q for q in todo if ready(q[0])]

    def run(q):
        a, b, o = q
        if not os.path.exists(o):
            subprocess.run([sys.executable, __file__, kind, "--part", str(a), str(b), o], check=True)
            print(kind, a, b, flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(run, sorted(todo, key=lambda q: q[0] - q[1])))
    if os.environ.get("READY"):
        return
    with open(OUT + "/_list_%s.txt" % kind, "w") as fh:
        fh.writelines("file '%s'\n" % o for _, _, o in todo)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", OUT + "/_list_%s.txt" % kind, "-c", "copy", OUT + "/_video_%s.mp4" % kind], check=True)


if __name__ == "__main__":
    k = sys.argv[1]
    if "--part" in sys.argv:
        i = sys.argv.index("--part")
        part(k, int(sys.argv[i + 1]), int(sys.argv[i + 2]), sys.argv[i + 3])
    elif "--still" in sys.argv:
        i = sys.argv.index("--still")
        ts = [float(x) for x in sys.argv[i + 1].split(",")]
        F = Film(k)
        n = min(7, len(ts))
        q = (324, 576)
        S = Image.new("RGB", (n * q[0], -(-len(ts) // n) * q[1]))
        for j, t in enumerate(ts):
            im = F.frame(t)
            if len(ts) == 1:
                S = im
                break
            im = im.resize(q, Image.LANCZOS)
            ImageDraw.Draw(im).text((6, 6), "%.2f" % t, fill=(255, 220, 90))
            S.paste(im, (j % n * q[0], j // n * q[1]))
        S.save(sys.argv[i + 2])
    else:
        main(k, int(os.environ.get("JOBS", "4")))
