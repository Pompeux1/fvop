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
import water  # noqa: E402
from film import ease, smooth, wob  # noqa: E402

FPS = 30
W, H = 810, 1440                                         # linear stage; the grade brings it to 1080x1920
KW, KH = 648, 1152
if "--looks" in sys.argv:                                  # judge the picture from small single keys
    W, H, KW, KH = 405, 720, 324, 576
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../out"))


def soft(a, s):
    """Gaussian blur of a small float picture."""
    n = int(s * 3) + 1
    g = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    g /= g.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, mode="edge"), g, "valid"), ax, a)
    return a.astype(np.float32)


def soft_box(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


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
            self.clips = {n: film.Clip(os.path.join(film.KEYS, self.kind + "_" + n), s["ks"], s["cam"], bool(s.get("under")))}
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
        a, z = self.clip(s).frame(t - off, gains, self.matrix(s, off), (W, H), shutter=1 / 60, maxsub=s.get("sub", 10))
        cam = s["cam"](t)
        a, z = np.ascontiguousarray(a, np.float32), np.ascontiguousarray(z, np.float32)
        M = np.asarray(self.matrix(s, off)(t - off), np.float64)
        Mi = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
        R, loc = film.look(*cam[:3]), np.asarray(cam[0], float)
        f = KH / 2 / math.tan(math.radians(cam[3]) / 2)
        if s.get("under"):
            u = s["under"]
            o = np.empty_like(a)
            water.deep(o, a, z, M, R, loc - np.array([0.0, 0.0, u.get("top", 0.0)]), f, KW, KH, t, np.asarray(u["col"], float), u["dens"], np.asarray(u.get("sun", (0.35, -0.5)), float), float(u["light"](t) if callable(u["light"]) else u["light"]),
                       water.TILE, 22, u.get("dark", 0.10))
            m = soft((z < 5e4).astype(np.float32), 1.3)                       # the outline is cut pixel by pixel out of the depth: round it off
            e = np.clip(4.5 * m * (1 - m), 0, 1)[..., None]
            a = o * (1 - e) + e * np.stack([soft(np.ascontiguousarray(o[..., c]), 1.3) for c in range(3)], 2)
        else:
            if s.get("flies"):
                self.flies(a, s, t, cam, z, float(s["flies"][1]))
            if s.get("sea", 1.0):
                rg = s["rings"](t) if s.get("rings") else []
                rg = np.asarray(rg, np.float64).reshape(-1, 5)
                o = a.copy()
                water.ripple(o, a, z, M, Mi, R, loc, f, KW, KH, t, water.W0, rg, float(s.get("sea", 1.0)), water.TILE, 6, int(t * FPS))
                a = o
            if s.get("mist"):
                m = s["mist"]
                q = 5
                fo = water.mist(z, M, R, loc, f, KW, KH, t, m[0], m[1], 70.0, water.TILE, q)
                fo = np.asarray(Image.fromarray(soft(fo, 2.0)).resize((W, H), Image.BICUBIC))[..., None]
                c = m[2](t) if callable(m[2]) else m[2]
                a = a * (1 - fo) + fo * np.float32(c)
        if s.get("dust"):
            self.dust(a, s, t, cam, z, gains)
        bl = s.get("blink")
        if bl:
            a = a * self.lids(t, bl)
        return a, z, s

    def lids(self, t, bl):
        """Eyelids: they close and open round a moment."""
        k = max([0.0] + [1 - abs(t - c) / 0.15 for c in bl])
        if k <= 0:
            return 1.0
        k = min(1.0, k * 1.25) ** 0.8
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        x = (xx / W - 0.5) * 2
        half = (1 - k) * (0.62 - 0.16 * x * x) - 0.05 * (k > 0.98)
        d = np.abs(yy / H - 0.54) * 1.0
        return np.clip((half - d) / 0.035 + 0.5, 0, 1)[..., None] ** 1.5

    def flies(self, a, s, t, cam, z, g):
        """Fireflies: slow, blinking, doubled by the river."""
        n = s["flies"][0]
        r = np.random.default_rng(sum(map(ord, s["name"])))
        P = np.stack([r.uniform(-7, 7, n), r.uniform(-1, 26, n), r.uniform(0.25, 2.6, n)], 1)
        ph = r.uniform(0, 6.28, (n, 5))
        P = P + np.stack([0.5 * np.sin(t * 0.5 + ph[:, 0]) + 0.2 * np.sin(t * 1.3 + ph[:, 1]), 0.5 * np.cos(t * 0.43 + ph[:, 2]), 0.22 * np.sin(t * 0.8 + ph[:, 3])], 1)
        on = np.clip(np.sin(t * (1.6 + 0.9 * ph[:, 0] / 6.28) + ph[:, 4]) * 1.6, 0, 1) ** 2
        m = self.inv(s, t)
        for mir in (1, -1):
            Q = P * np.array([1, 1, mir])
            x, y, d = film.project(Q, cam, KW, KH)
            X, Y = m[0, 0] * x + m[0, 1] * y + m[0, 2], m[1, 0] * x + m[1, 1] * y + m[1, 2]
            for i in range(n):
                if on[i] < 0.02 or not 0.6 < d[i] or not 2 < X[i] < W - 3 or not 2 < Y[i] < H - 3:
                    continue
                zz = z[int(Y[i]), int(X[i])]
                if (mir > 0 and zz < d[i]) or (mir < 0 and zz > d[i] * 1.0):
                    continue
                sg = max(0.9, 5.0 / d[i])
                k = int(sg * 4) + 2
                x0, x1, y0, y1 = max(0, int(X[i]) - k), min(W, int(X[i]) + k + 1), max(0, int(Y[i]) - k), min(H, int(Y[i]) + k + 1)
                r2 = (np.arange(x0, x1)[None] - X[i]) ** 2 + (np.arange(y0, y1)[:, None] - Y[i]) ** 2
                e = np.exp(-r2 / (2 * sg * sg)) * 2.6 + 0.10 * np.exp(-r2 / (2 * (3 * sg) ** 2))
                a[y0:y1, x0:x1] += (g * on[i] * (1.0 if mir > 0 else 0.45) * e)[..., None].astype(np.float32) * np.float32([0.75, 1.0, 0.22])

    def inv(self, s, t):
        """Key pixels -> output pixels."""
        m = np.vstack([self.matrix(s, 0.0)(t), [0, 0, 1]])
        return np.linalg.inv(m)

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

    # ---- letters of light standing on water: the lower half is their own reflection
    def letters(self, key, rows):
        """rows: (text, size, y, tracking) at 1080x1920. Returns the picture W x H of the letters alone."""
        if key not in self.titles:
            im = Image.new("L", (W * 2, H * 2), 0)
            d = ImageDraw.Draw(im)
            for tx, sz, y, sp in rows:
                sp = sp * W / 810
                f = look.font(look.ANTON, sz * 2 * W / 1080, ss=1)
                ws = [f.getlength(c) + sp for c in tx]
                x = W - (sum(ws) - sp) / 2
                for c, w in zip(tx, ws):
                    d.text((x, y * 2 * W / 1080), c, font=f, fill=255, anchor="lm")
                    x += w
            self.titles[key] = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
        return self.titles[key]

    def stand(self, a, big, t, on, line, col, refl=0.42, sink=0.0, dim=0.45):
        """Add letters and, under the line (a height at 1080x1920), their wavering double. sink: 0..1 slides them under."""
        y0 = int(line * W / 1080)
        big = np.roll(big, int(sink * 260), 0)
        up = big.copy()
        up[y0:] = 0
        n = H - y0
        yy = np.arange(n, dtype=np.float32)
        src = np.clip(y0 - 1 - yy * 1.0 + 2.2 * np.sin(yy * 0.21 - t * 5.0) + 1.5 * np.sin(yy * 0.09 + t * 3.1), 0, H - 1)
        dx = (1.0 + yy * 0.035) * (np.sin(yy * 0.16 - t * 6.0) + 0.7 * np.sin(yy * 0.37 + t * 4.3 + 1.0))
        xs = np.arange(W, dtype=np.float32)[None] + dx[:, None]
        i = np.clip(xs, 0, W - 2)
        i0 = i.astype(int)
        row = big[src.astype(int)]
        r = np.take_along_axis(row, i0, 1) * (1 - (i - i0)) + np.take_along_axis(row, i0 + 1, 1) * (i - i0)
        low = np.zeros_like(big)
        low[y0:] = r * refl * np.exp(-yy / 125.0)[:, None] * (0.75 + 0.25 * np.sin(yy * 0.5 - t * 8))[:, None]
        k = a.mean() * 0
        shade = np.clip(soft_box(up, 14) * (1.0 if dim < 0.5 else 2.2), 0, 1)[..., None]
        return a * (1 - dim * on * shade) + on * (1.9 * up + 1.5 * low + k)[..., None] * np.float32(col)

    def title(self, a, t):
        t0, t1 = self.F["title"]
        if t0 - 0.05 <= t < t1:
            u = t - t0
            on = smooth(u / 0.35) * (1 - smooth((t - t1 + 0.30) / 0.30))
            big = self.letters("big", (("MÃE", 236, 890, 8), ("D'ÁGUA", 236, 1150, 4)))
            a = self.stand(a, big, t, on, 1280, (0.62, 1.0, 0.92), sink=(1 - smooth(u / 0.55)) * 0.55)
            sm = self.letters("small", (("ARQUIVO 006", 44, 700, 20),))
            a = a + 0.55 * on * sm[..., None] * np.float32([1.0, 0.72, 0.38])
        for n, t0, t1 in self.F["heads"]:
            if t0 - 0.02 <= t < t1:
                u = t - t0
                on = smooth(u / 0.18) * (1 - smooth((t - t1 + 0.26) / 0.26))
                big = self.letters("h%d" % n, (("REGRA", 112, 470, 26), (str(n), 420, 745, 0)))
                a = self.stand(a, big, t, on, 925, (1.0, 0.80, 0.44), sink=(1 - smooth(u / 0.30)) * 0.35, dim=0.93 if n == 1 else 0.45)
        return a

    # ---- the rule that is in force, small, on top
    def tag(self, im, t):
        for n, t0, t1, tx in self.F["tags"]:
            if not t0 <= t < t1:
                continue
            u = smooth((t - t0) / 0.25) * (1 - smooth((t - t1 + 0.2) / 0.2))
            S = 2
            ov = Image.new("RGBA", (1080 * S, 250 * S), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            f, g = look.font(look.ANTON, 36, ss=S), look.font(look.ANTON, 58, ss=S)
            hd = "REGRA %d" % n
            while g.getlength(tx) > 860 * S:
                g = look.font(look.ANTON, g.size / S - 1, ss=S)
            w = max(g.getlength(tx), 420 * S) + 72 * S
            d.rounded_rectangle((540 * S - w / 2, 14 * S, 540 * S + w / 2, 196 * S), 26 * S, fill=(6, 12, 12, 150))
            d.text((540 * S, 52 * S), hd, font=f, fill=(255, 205, 112, 255), anchor="mm")
            d.text((540 * S, 116 * S), tx, font=g, fill=(240, 246, 242, 255), anchor="mm")
            for i in range(6):
                x = (540 + (i - 2.5) * 34) * S
                d.ellipse((x - 6 * S, 166 * S, x + 6 * S, 178 * S), fill=(255, 205, 112, 255) if i < n else (150, 165, 160, 110))
            ov = ov.resize((1080, 250), Image.LANCZOS)
            al = np.asarray(ov).copy()
            al[..., 3] = (al[..., 3] * u).astype(np.uint8)
            im = im.convert("RGBA")
            im.alpha_composite(Image.fromarray(al), (0, int(190 - 14 * (1 - u))))
            im = im.convert("RGB")
        return im

    def frame(self, t):
        a, z, s = self.linear(t)
        a = self.title(a, t)
        im = grade.develop(a, ev=s.get("ev", 0.0), seed=int(t * FPS) + 11, size=(1080, 1920))
        im = self.tag(im, t)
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
    elif "--looks" in sys.argv:
        i = sys.argv.index("--looks")
        F = Film(k)
        dn = film.Oidn()
        tiles = []
        for n in sys.argv[i + 2:]:
            s = [q for q in F.S if q["name"] == n][0]
            d = os.path.join(film.KEYS, "look", k + "_" + n)
            film.develop_shot(d, dn=dn, reach=0)
            for j, t in enumerate(float(x) for x in open(d + "/ts").read().split()):
                c = film.Clip(d, [t])
                c.key = lambda _, j=j, c=c: film.Clip.key(c, j)
                F.clips = {n: c}
                F.shot = lambda _, s=s: s
                im = F.frame(t).resize((324, 576), Image.LANCZOS)
                ImageDraw.Draw(im).text((6, 6), "%s %.2f" % (n, t), fill=(255, 220, 90))
                tiles.append(im)
        n = min(7, len(tiles))
        S = Image.new("RGB", (n * 324, -(-len(tiles) // n) * 576))
        for j, im in enumerate(tiles):
            S.paste(im, (j % n * 324, j // n * 576))
        S.save(sys.argv[i + 1])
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
