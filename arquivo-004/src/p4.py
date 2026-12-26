"""BACKROOMS, PARTE FINAL: SÓ SAI UM. POV, about 2:25. Closes the loop.

Beats: two shapes and one lit door; the title; the mouth at your ear; you run back to the door you never opened; the
wet footprints are already where your feet will land; the X's on the walls were never a map, they were a tally; the
door is locked; the last 1% on its face; it wears your hoodie and your badge: it is what is left of you; its hand
turns the handle; you push, it pulls; the stockroom, 02:41; the phone rings, it is your voice, from inside; and the
hand that holds the phone is not yours.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import creature
import full
import look
import p2
import p3
import pov
import props
import ray
import tl
from look import W, H, ANTON, INTER, lerp, seg, ease_out, ease_in, font, clamp
from pov import kf, glitch, text_c, bubble, eyelids

T = tl.Timeline("p4")
PI = math.pi
STAND, NORTH, SOUTH, WEST = 0.6, -PI / 2, PI / 2, PI
_C = {}
DR = ray.DRES * 4                   # this corridor's own, finer, floor map


def to_1x(arr, c):
    """pov.to_1x, but cropping enough that a tilted camera never shows the corners."""
    im = Image.fromarray(arr)
    roll = abs(c.get("roll", 0.0))
    if roll > 0.05:
        im = im.rotate(c["roll"], resample=Image.BICUBIC)
        a = math.radians(roll)
        sc = math.cos(a) + math.sin(a) * H / W + 0.002
        w_, h_ = im.size
        im = im.crop(((w_ - w_ / sc) / 2, (h_ - h_ / sc) / 2, (w_ + w_ / sc) / 2, (h_ + h_ / sc) / 2))
    return im.resize((W, H), Image.BICUBIC)


def shaken(im, dx, dy, m=40):
    """Shake with the edges carried outwards instead of black."""
    a = np.pad(np.asarray(im.convert("RGB")), ((m, m), (m, m), (0, 0)), mode="edge")
    return Image.fromarray(a).transform((W, H), Image.AFFINE, (1, 0, m + dx, 0, 1, m + dy), resample=Image.BILINEAR)


def A(i):
    return T.w(i, "p4_a")


def B(i):
    return T.w(i, "p4_b")


def C(i):
    return T.w(i, "p4_c")


def Ae(i):
    return T.we(i, "p4_a")


def Be(i):
    return T.we(i, "p4_b")


def Ce(i):
    return T.we(i, "p4_c")


def S(n):
    return T.segs[n]["t"]


def Se(n):
    sg = T.segs[n]
    return sg["t"] + (sg["b"] - sg["a"]) / sg["tempo"]


T_TWO = A(5) - 0.15                # "Mas só sai um": the second shape
T_TITLE = Ae(8) + 0.35
T_DARK = A(9) - 0.35
T_WHISPER, T_WHISPER_E = S(5), Se(5)
T_RUN = A(25) - 0.1
T_PART1 = A(38) - 0.08             # the door you did not open
T_EYES = A(44) - 0.35              # you look back: it does not hurry
T_PRINTS = A(51) - 0.1
T_XS = A(60) - 0.25
T_MANY = A(70) - 0.08
T_WALL = A(71) - 0.2
T_COUNT = A(83)
T_NEWX = A(84) - 0.2
T_DOOR = B(0) - 0.55
T_LOCKED = B(4)
T_STOP = B(11)                     # its steps stop
T_ONE = B(12) - 0.15               # 1%
T_TURN = B(17) - 0.05
T_LIGHT = Be(22) + 0.06             # the screen lights: there it is
T_SNAP1, T_SNAP2 = B(28), B(38)
T_CHEST = B(40) - 0.1
T_BADGE = B(54) - 0.1
T_ISYOU = B(64) - 0.12
T_ONLY, T_ONLY_E = S(26), Se(26)
T_HAND = B(77) - 0.25
T_KNOB = B(82) - 0.1
T_ARRIVE, T_GIRA = B(86) - 0.15, B(87)
T_PUSH = B(90) - 0.08
T_PULL = B(92) - 0.08
T_FALL = B(94) - 0.1
T_THUD = Be(99) + 0.12
T_WAKE = C(0) - 0.55
T_AISLE = C(7) - 0.15
T_CLOCK = C(13) - 0.1
T_TICK, T_41 = C(20), C(25)
T_OUT = C(26) - 0.2
T_BUZZ = C(29) - 0.75
T_RING = C(33) - 0.15
T_ANSWER = C(39) + 0.1
T_GRITO, T_GRITO_E = S(38), Se(38)
T_LOOK, T_SEEN = C(50) - 0.1, C(53) + 0.1
T_ONE_OUT = C(59) - 0.45           # the screen dies: look at the glass
T_NOTYOU = C(62) - 0.1
T_BLACK = Ce(65) + 0.55
T_END = C(66) - 0.12
T_ASK, T_COMMENT = C(67) - 0.1, C(74) - 0.1


# ============================================================================ steps (picture and sound share these)
def _walk(t0, t1, period):
    return [t0 + i * period for i in range(int((t1 - t0) / period) + 1)]


def my_steps():
    return _walk(T_RUN + 0.45, T_PART1, 0.30) + _walk(T_PRINTS, T_XS + 0.2, 0.33) + _walk(T_XS + 0.45, T_WALL, 0.42) + _walk(T_DOOR, B(1), 0.36)


def its_steps():
    return _walk(T_EYES + 0.25, T_PRINTS - 0.1, 0.62) + _walk(B(5) + 0.1, T_STOP, 0.62)


# ============================================================================ worlds
def door_leak(k=1.0):
    """The light on the other side, drawn as a sprite that fits the door texture exactly."""
    if "leak" not in _C:
        n = 768
        g = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(g)
        x0, x1, y0 = 0.262 * n, 0.738 * n, 0.224 * n
        d.rectangle((x0, 0.984 * n, x1, n), fill=255)
        d.rectangle((x0, y0, x0 + 3, n), fill=120)
        d.rectangle((x1 - 3, y0, x1, n), fill=120)
        d.rectangle((x0, y0, x1, y0 + 3), fill=80)
        a = np.asarray(g, np.float32) + 1.5 * np.asarray(g.filter(ImageFilter.GaussianBlur(7)), np.float32) + 1.2 * np.asarray(g.filter(ImageFilter.GaussianBlur(26)), np.float32)
        a = np.clip(a, 0, 255)
        _C["leak"] = Image.fromarray(np.dstack([np.full_like(a, 255), np.full_like(a, 226), np.full_like(a, 150), a]).astype(np.uint8), "RGBA")
    return dict(x=42.5, y=25.972, h=1.0, img=_C["leak"], alpha=k, emissive=True)


def dark_world():
    """The corridor of Part 2, X's on both walls, no lamps: only what leaks from the door."""
    if "dark" not in _C:
        w = ray.level0_dark(False)
        for xx in (41, 43):
            w.grid[9:24, xx] = 3
        w.lights = np.array([(42.5, 25.75), (42.5, 24.6)], np.float32)
        w.panel = (0.0, 0.0)
        w.dark = []
        w.amb = 0.018
        im = Image.new("L", (w.w * DR, w.h * DR), 255)        # bare, wet, one after another, towards the door
        d = ImageDraw.Draw(im)
        D = DR
        y, k = 9.0, 0
        while y < 24.6:
            s = 1 if k % 2 else -1
            cx, cy = (42.5 + s * 0.11) * D, y * D
            L, Wd = 0.27 * D, 0.105 * D
            d.ellipse((cx - Wd * 0.48, cy - L * 0.55, cx + Wd * 0.48, cy - L * 0.12), fill=120)
            d.ellipse((cx + s * Wd * 0.12 - Wd * 0.34, cy - L * 0.4, cx + s * Wd * 0.12 + Wd * 0.34, cy + L * 0.25), fill=130)
            d.ellipse((cx - Wd * 0.66, cy - L * 0.02, cx + Wd * 0.66, cy + L * 0.44), fill=108)
            for j in range(5):
                tx = cx + s * (-Wd * 0.66 + j * Wd * 0.40)
                r = (0.027 - j * 0.0032) * D
                d.ellipse((tx - r, cy + L * (0.60 - 0.017 * j * j) - r, tx + r, cy + L * (0.60 - 0.017 * j * j) + r), fill=108)
            y += 0.46
            k += 1
        _C["prints"] = np.asarray(im.filter(ImageFilter.GaussianBlur(0.9)), np.float32) / 255
        _C["dry"] = np.ones_like(_C["prints"])
        w.decal = _C["dry"]
        _C["dark"] = w
    return _C["dark"]


FAINT = dict(cx=0.5, cy=0.60, sig=0.75, d0=1.5, col=(206, 204, 214), cap=0.9)


def corridor(t, c, k=0.30, leak=1.0, prints=None, col=None, sprites=(), exposure=1.6):
    w = dark_world()
    w.decal = _C["dry"]
    if prints is not None:
        w.decal = np.where((np.arange(w.decal.shape[0]) < prints * DR)[:, None], _C["prints"], 1.0)
    fl = 0.93 + 0.07 * math.sin(t * 23) * math.sin(t * 7.1)
    tor = dict(FAINT, k=k) if k > 0 else None
    if col is not None and tor:
        tor["col"] = col
    I = np.array([0.26, 0.07], np.float32) * leak * fl
    keep, ray.DRES = ray.DRES, DR
    try:
        return to_1x(ray.render(w, c, I, sprites=[door_leak(min(1.0, leak) * fl)] + list(sprites), fogk=0.075, torch=tor, exposure=exposure), c)
    finally:
        ray.DRES = keep


def bob(t, c, steps, amt=1.0):
    n = [s for s in steps if s <= t]
    if n:
        u = t - n[-1]
        c["z"] = c.get("z", STAND) - 0.030 * amt * math.exp(-u * 9)
        c["roll"] = c.get("roll", 0.0) + (1 if len(n) % 2 else -1) * 1.1 * amt * math.exp(-u * 4)
    return c


def tex_soap(n=512):
    """Stockroom racking again, but you can read the boxes now."""
    im = Image.new("RGB", (n, n), (20, 20, 24))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(12)
    lv = [0.05, 0.35, 0.64, 0.93]
    kinds = [((40, 92, 170), "SABÃO", "EM PÓ"), ((196, 200, 208), "SABÃO", "EM PÓ"), ((158, 118, 74), "FRÁGIL", ""), ((36, 128, 92), "LIMPA", "TUDO")]
    for i in range(3):
        y0, y1 = int(lv[i] * n) + 12, int(lv[i + 1] * n)
        x = 20
        while x < n - 60:
            wb = min(int(r.uniform(78, 118)), n - 22 - x)
            hb = int(r.uniform(0.66, 0.92) * (y1 - y0))
            c, a, b = kinds[int(r.integers(0, len(kinds)))]
            c = tuple(int(v * r.uniform(0.85, 1.05)) for v in c)
            d.rectangle((x, y1 - hb, x + wb, y1), fill=c)
            d.rectangle((x, y1 - hb, x + wb, y1 - hb + 5), fill=tuple(int(v * 0.7) for v in c))
            ink = (250, 250, 250) if sum(c) < 480 else (30, 60, 130)
            fs = max(12, int(wb * 0.27))
            d.text((x + wb / 2, y1 - hb * 0.55), a, font=font(ANTON, fs, ss=1), fill=ink, anchor="mm")
            if b:
                d.text((x + wb / 2, y1 - hb * 0.55 + fs), b, font=font(ANTON, int(fs * 0.8), ss=1), fill=ink, anchor="mm")
            x += wb + int(r.uniform(3, 9))
    for v in lv:
        d.rectangle((0, int(v * n), n, int(v * n) + 11), fill=(196, 104, 40))
    for u in (0, n - 14):
        d.rectangle((u, 0, u + 14, n), fill=(120, 124, 132))
    return np.asarray(im, np.float32)


def tex_exit(n=512):
    im = Image.fromarray(np.clip(ray.tex_concrete(256, (120, 120, 126)), 0, 255).astype(np.uint8)).resize((n, n))
    d = ImageDraw.Draw(im)
    d.rectangle((40, 130, n - 40, n), fill=(92, 98, 108))
    d.line((n / 2, 130, n / 2, n), fill=(30, 32, 36), width=6)
    for x0 in (90, n / 2 + 40):
        d.rectangle((x0, 180, x0 + 126, 330), fill=(216, 230, 246))
    d.rounded_rectangle((136, 30, n - 136, 104), radius=8, fill=(18, 150, 74))
    d.text((n / 2, 68), "SAÍDA", font=font(ANTON, 58, ss=1), fill=(245, 255, 248), anchor="mm")
    return np.asarray(im, np.float32)


def stock():
    if "stock" not in _C:
        w = ray.stockroom()
        w.tex[1] = tex_soap()
        w.tex[3] = tex_exit()
        w.grid[5:7, 21] = 3
        w.amb = 0.20
        _C["stock"] = w
    return _C["stock"]


def aisle(t, c, k=1.0, exposure=1.25):
    w = stock()
    I = np.full(len(w.lights), 3.0 * k, np.float32) * (0.985 + 0.015 * math.sin(t * 90))
    return to_1x(ray.render(w, c, I, fogk=0.05, exposure=exposure), c)


# ============================================================================ the badge
def badge():
    """Your supermarket badge: the photo has been scratched out with the same X."""
    if "badge" not in _C:
        w, h = 760, 1080
        im = Image.new("RGB", (w, h), (226, 226, 220))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 210), fill=(28, 74, 150))
        d.text((w / 2, 88), "SUPERMERCADO", font=font(ANTON, 92, ss=1), fill=(250, 250, 250), anchor="mm")
        d.text((w / 2, 168), "FUNCIONÁRIO", font=font(INTER, 40, ss=1), fill=(190, 214, 250), anchor="mm")
        px0, py0, px1, py1 = 180, 250, 580, 730
        d.rectangle((px0, py0, px1, py1), fill=(150, 160, 172))
        ph = Image.new("RGBA", (400, 480), (0, 0, 0, 0))
        def part(shape, col, blur=2, **k):
            m = Image.new("L", (400, 480), 0)
            shape(ImageDraw.Draw(m))
            ph.alpha_composite(props.lit(m.filter(ImageFilter.GaussianBlur(blur)), col, light=(-0.4, -0.7), depth=22, amb=0.5, **k))
        part(lambda q: (q.ellipse((20, 330, 380, 700), fill=255), q.polygon([(130, 260), (270, 260), (320, 400), (80, 400)], fill=255)), (52, 66, 112), 6, tex=0.05)
        part(lambda q: q.ellipse((96, 50, 304, 340), fill=255), (44, 56, 98), 4)                        # the hood
        part(lambda q: q.ellipse((128, 88, 272, 318), fill=255), (186, 142, 112), 3)                     # a face
        im.paste(ph, (px0, py0), ph)
        r = np.random.default_rng(4)
        d = ImageDraw.Draw(im)
        cx, cy = 380, 455
        for (a, b, c_, e) in ((-150, -160, 150, 160), (150, -165, -145, 170)):
            for j in range(9):
                o = r.normal(0, 9, 4)
                d.line((cx + a + o[0], cy + b + o[1], cx + c_ + o[2], cy + e + o[3]), fill=(232, 230, 222) if j % 3 else (90, 82, 74), width=int(r.integers(3, 9)))
        d.text((w / 2, 792), "ESTOQUE  ·  NOITE", font=font(ANTON, 58, ss=1), fill=(28, 40, 70), anchor="mm")
        d.text((92, 872), "NOME", font=font(INTER, 34, ss=1), fill=(110, 112, 118), anchor="lm")
        for j in range(30):                                                    # the name, scraped away
            y = 872 + r.normal(0, 15)
            x = r.uniform(215, 560)
            d.line((x, y, x + r.uniform(50, 130), y + r.normal(0, 7)), fill=(172, 168, 158) if j % 2 else (112, 104, 94), width=int(r.integers(3, 8)))
        x = 120
        while x < w - 120:
            b = int(r.integers(2, 9))
            d.rectangle((x, 940, x + b, 1030), fill=(26, 26, 30))
            x += b + int(r.integers(3, 9))
        n = ray._noise(256, 24, 5)
        a = np.asarray(im, np.float32) * (0.72 + 0.28 * np.asarray(Image.fromarray(np.clip(n, 0, 1).astype(np.float32)).resize((w, h), Image.BICUBIC)))[..., None]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
        a *= np.clip(0.62 + edge / 130, 0, 1)[..., None] * np.array([1.0, 0.97, 0.88], np.float32)
        for _ in range(26):                                                    # old water stains
            sx, sy, sr = r.uniform(0, w), r.uniform(0, h), r.uniform(8, 60)
            a *= (1 - 0.16 * np.exp(-(((xx - sx) ** 2 + (yy - sy) ** 2) / sr ** 2) ** 2))[..., None]
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=44, fill=255)
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        out.putalpha(m)
        d = ImageDraw.Draw(out)
        d.rounded_rectangle((w / 2 - 70, 14, w / 2 + 70, 40), radius=13, fill=(16, 18, 26, 255))
        _C["badge"] = out
    return _C["badge"]


BX, BY, BZ, BW = 0.50, -2.28, 0.62, 0.36     # where it hangs on the chest, in the creature's own units


def whole(f):
    """The sculpture stops under the ribs; carry the hoodie on down to the edge of the frame."""
    a = np.asarray(f).astype(np.float32)
    op = a[..., 3] > 128
    h, w = op.shape
    foot = np.nonzero(op[-1])[0]
    mid = w // 2
    if op[-1, mid] or not len(foot) or foot.min() > mid or foot.max() < mid:
        return f
    x0, x1 = foot[foot < mid].max() - 14, foot[foot > mid].min() + 14
    cols = np.arange(max(0, x0), min(w, x1))
    first_gap = np.array([h - 1 - np.argmax(op[::-1, x][int(h * 0.0):]) if op[-1, x] == 0 and op[:, x].any() else h for x in cols], np.float32)
    ok = first_gap < h
    if not ok.any():
        return f
    e = np.interp(cols, cols[ok], first_gap[ok])
    e = np.convolve(np.pad(e, 20, mode="edge"), np.ones(41) / 41, "valid") - 34       # above the rim light
    yy = np.arange(h)[:, None].astype(np.float32)
    d = yy - e[None]
    src = np.clip(np.abs(((e[None] - np.abs(d)) - (e[None] - 260)) % 520 - 260) * -1 + e[None], 0, h - 1).astype(int)
    tex = a[src, np.broadcast_to(cols, src.shape), :3]
    shade = 0.92 * np.exp(-np.clip(d, 0, None) / 420) * (1 - 0.16 * np.exp(-((d - 60) / 26) ** 2) - 0.12 * np.exp(-((d - 170) / 34) ** 2))
    k = np.clip(d / 30, 0, 1)[..., None]
    sub = a[:, cols]
    was = sub[..., 3:] / 255
    keep = np.where((op[:, cols] & (yy > e[None] + 40))[..., None], 0.0, k)               # the arms stay in front
    col = sub[..., :3] * (1 - keep) + tex * shade[..., None] * keep
    al = np.maximum(was, k)
    a[:, cols, :3] = np.where(al > 0, col, sub[..., :3])
    a[:, cols, 3] = al[..., 0] * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _solid(f):
    """Drop the thin sliver of light between the head and the shoulders."""
    a = np.asarray(f).copy()
    a[1040:1150, 578:626, 3] = 0
    return Image.fromarray(a, "RGBA")


def with_badge(kw):
    """The creature with the badge pinned where the camera says it should be."""
    f = whole(creature.get(**kw)).copy()
    dist, camy = kw["dist"], kw.get("camy", -0.45)
    q = W / (dist - BZ) / 0.92
    x, y, w_ = W / 2 + BX * q, H / 2 - (BY - camy) * q, BW * q
    b = badge().resize((max(2, int(w_)), max(2, int(w_ * 1080 / 760))), Image.LANCZOS)
    b = Image.fromarray(np.clip(np.asarray(b, np.float32) * np.array([0.50, 0.55, 0.64, 1.0]) * (1, 1, 1, 1), 0, 255).astype(np.uint8), "RGBA")
    sh = Image.new("RGBA", (b.size[0] + 80, b.size[1] + 80), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), (40, 40), b.getchannel("A"))
    sh = sh.filter(ImageFilter.GaussianBlur(max(2, w_ * 0.05))).rotate(4, resample=Image.BICUBIC)
    b = b.rotate(4, resample=Image.BICUBIC, expand=True)
    lay = Image.new("RGBA", f.size, (0, 0, 0, 0))
    lay.paste(sh, (int(x - sh.size[0] / 2 + w_ * 0.04), int(y - sh.size[1] / 2 + w_ * 0.06)), sh)
    lay.alpha_composite(b, (max(0, int(x - b.size[0] / 2)), max(0, int(y - b.size[1] / 2)))) if y - b.size[1] / 2 < H else None
    a = np.asarray(lay).copy()
    a[..., 3] = np.minimum(a[..., 3], np.asarray(f)[..., 3])
    f.alpha_composite(Image.fromarray(a, "RGBA"))
    return f


# ============================================================================ the one that stayed
BASE = dict(open=0.0, dist=4.4, camy=-0.55, key=0.85, ss=0.55)
CHEST = dict(open=0.0, tilt=-0.12, dist=3.5, camy=-1.75, key=0.9, ss=0.55)
CLOSE = dict(open=0.0, dist=3.1, camy=-0.35, key=0.85, ss=0.6)


def on12(t, a, d):
    return max(0.0, min(1.0, math.floor((t - a) * 12 + 1e-6) / 12 / d))


def pose4(t):
    """It stands dead still and then its head snaps, on twos."""
    if t < T_CHEST:
        tilt = lerp(lerp(0.04, 0.24, ease_out(on12(t, T_SNAP1, 0.34))), -0.12, ease_out(on12(t, T_SNAP2, 0.42)))
        return dict(BASE, tilt=tilt)
    if t < T_BADGE:
        return CHEST
    if t < T_ONLY - 0.15:
        return dict(CLOSE, tilt=lerp(-0.06, 0.20, ease_out(on12(t, B(72), 0.34))))
    if t < T_HAND:
        e = p3.envelope("so_um")
        sg = T.segs[26]
        o = clamp(float(np.interp((sg["a"] + t - sg["t"]) * 50, np.arange(len(e)), e))) if T_ONLY <= t < T_ONLY_E else 0.0
        return dict(CLOSE, tilt=0.20, open=0.06 * round(o * 4))
    u = on12(t, T_HAND + 0.05, 1.05)
    return dict(CLOSE, tilt=0.20 - 0.10 * u, open=0.0, hand=0.55 + 0.95 * ease_out(u))


def poses():
    out = [dict(p3.whisper_pose(0), open=0.05 * i) for i in range(5)] + [p3.GLASS, dict(p3.BACK, yaw=0.0, tilt=0.0)]
    out += [dict(open=0.0, tilt=0.10, dist=d, camy=-1.35, key=0.45, rim=0.15, ss=0.7) for d in EYE_D]
    for f in range(int(T_LIGHT * 30), int(T_KNOB * 30) + 1):
        out.append(pose4(f / 30))
    for f in range(int(p3.T_FC * 30), int(p3.T_FACE_E * 30) + 1):
        out.append(p3.pose(f / 30))
    seen, uniq = set(), []
    for k in out:
        key = tuple(sorted((a, round(float(b), 4)) for a, b in k.items()))
        if key not in seen:
            seen.add(key)
            uniq.append(k)
    return uniq


def facing(t, f, k=1.0, zoom=1.0, dx=0, dy=0):
    """It, lit by the last of your screen, the corridor behind it."""
    im = corridor(t, dict(x=42.5, y=24.4, ang=NORTH, z=STAND, pitch=-40, roll=0.0, fov=52), k=0.34 * k, leak=0.4, col=(176, 198, 255))
    im = im.filter(ImageFilter.GaussianBlur(5))
    a = np.asarray(f).astype(np.float32)
    a[..., :3] *= 1.22 * k
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if zoom != 1.0:
        w_, h_ = int(W * zoom), int(H * zoom)
        f = f.resize((w_, h_), Image.BICUBIC)
        im.paste(f, (int((W - w_) / 2 + dx), int((H - h_) * 0.40 + dy)), f)
    else:
        im.paste(f, (int(dx), int(dy)), f)
    return im


EYE_D = [9.0, 8.5, 8.0, 7.5, 7.0]


def eyes_shot(t, dist, v=1.0):
    """Behind you, in the dark: two points of light, in no hurry."""
    im = corridor(t, dict(x=42.5, y=17.0, ang=NORTH, z=STAND, pitch=-46, roll=0.0, fov=50), k=0.16, leak=0.0)
    f = whole(creature.get(open=0.0, tilt=0.10, dist=dist, camy=-1.35, key=0.45, rim=0.15, ss=0.7))
    a = np.asarray(f).astype(np.float32)
    a[..., :3] *= 0.55 * v
    a[..., 3] *= np.clip((1430 - np.arange(H)) / 420, 0, 1)[:, None]       # the dark has the rest of it
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    im.paste(f, (0, 0), f)
    lay = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(lay)
    for sx in (-0.246, 0.246):
        X, Y, Z = sx * math.cos(0.10) - 1.44 * math.sin(0.10), -1.35 + 1.44 * math.cos(0.10) + sx * math.sin(0.10), 0.45
        q = W / (dist - Z) / 0.92
        ex, ey = W / 2 + X * q, H / 2 - (Y + 1.35) * q
        d.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=(235, 242, 255))
    glow = lay.filter(ImageFilter.GaussianBlur(9)).point(lambda q_: min(255, q_ * 5))
    return Image.fromarray(np.clip(np.asarray(im, np.float32) + (np.asarray(lay, np.float32) + 0.8 * np.asarray(glow, np.float32)) * v, 0, 255).astype(np.uint8))


# ============================================================================ hands and phones
DEAD = (150, 148, 152)


def sleeve(size, a, b, ra, rb, col, light, seed=4):
    """A hoodie sleeve from a to its cuff at b: cut straight, with a ribbed band."""
    m = Image.new("L", size, 0)
    ux, uy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    props.capsule(ImageDraw.Draw(m), a, b, ra, rb)
    yy, xx = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
    al = (xx - b[0]) * ux + (yy - b[1]) * uy                             # along the arm, 0 at the cuff
    ac = (xx - b[0]) * -uy + (yy - b[1]) * ux
    k = np.asarray(m, np.float32) * np.clip(12 - al - 0.0009 * ac * ac, 0, 1)
    band = rb * 0.62
    k *= np.where(al > -band, np.clip(rb * 0.93 - np.abs(ac), 0, 1), 1)
    s = props.lit(Image.fromarray(k.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), col, light=light, depth=44, amb=0.30, tex=0.09, seed=seed)
    q = np.asarray(s).astype(np.float32)
    rib = np.where(al > -band, 0.80 + 0.16 * np.sin(ac / rb * 34), 1.0)
    fold = 1 - 0.30 * np.exp(-((al + band + 8) / 12) ** 2) - 0.13 * np.exp(-((al + band + 95 + 0.12 * ac) / 20) ** 2) - 0.10 * np.exp(-((al + band + 210 - 0.2 * ac) / 26) ** 2)
    q[..., :3] *= (rib * fold)[..., None]
    return Image.fromarray(np.clip(q, 0, 255).astype(np.uint8), "RGBA")


def dead_hand():
    """The same grip as your hand; grey, too long, one joint too many, black nails."""
    if "dead" in _C:
        return _C["dead"]
    CW, CH, PX, PY, PW = props.CW, props.CH, props.PX, props.PY, props.PW
    cap, lit = props.capsule, props.lit
    back = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    m = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(m)
    cap(d, (PX + 100, PY + 780), (PX + 230, PY + 1010), 120, 150)
    cap(d, (PX + 340, PY + 730), (PX + 280, PY + 1010), 125, 135)
    cap(d, (PX + 240, PY + 1010), (PX + 205, PY + 1260), 128, 78)
    back.alpha_composite(lit(props.melt(m, 14), tuple(int(c * 0.8) for c in DEAD), depth=40, tex=0.07))
    td = Image.new("L", (CW, CH), 0)                                   # tendons
    q = ImageDraw.Draw(td)
    for x in (150, 205, 262, 316):
        cap(q, (PX + x, PY + 1000), (PX + 180 + (x - 230) * 0.35, PY + 1250), 11, 7)
    back.alpha_composite(lit(td.filter(ImageFilter.GaussianBlur(3)), tuple(int(c * 0.92) for c in DEAD), depth=8, amb=0.3))
    back.alpha_composite(sleeve((CW, CH), (PX + 40, PY + 2100), (PX + 198, PY + 1235), 235, 128, (44, 54, 88), (-0.5, -0.5)))
    front = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))

    def finger(pts, rs, seed):
        nonlocal front
        m = Image.new("L", (CW, CH), 0)
        d = ImageDraw.Draw(m)
        for (a, b, r0, r1) in zip(pts, pts[1:], rs, rs[1:]):
            cap(d, a, b, r0 * 0.84, r1 * 0.84)
        for p, r in list(zip(pts, rs))[1:-1]:                          # swollen joints
            d.ellipse((p[0] - r * 1.18, p[1] - r * 1.18, p[0] + r * 1.18, p[1] + r * 1.18), fill=255)
        m = props.melt(m, 5)
        sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(13)).point(lambda v: int(v * 0.65)))
        front.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (13, 0), (0, 1)), "RGBA"))
        front.alpha_composite(lit(m, DEAD, light=(-0.6, -0.5), depth=15, tex=0.06, seed=seed, amb=0.3))
        (x0, y0), (x1, y1) = pts[-2], pts[-1]                          # the nail: a black thorn
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        n = Image.new("L", (CW, CH), 0)
        cap(ImageDraw.Draw(n), (x1 - ux * 6, y1 - uy * 6), (x1 + ux * 58, y1 + uy * 58), rs[-1] * 0.72, 2.5)
        front.alpha_composite(lit(n.filter(ImageFilter.GaussianBlur(1)), (44, 36, 34), light=(-0.6, -0.6), depth=6, amb=0.4))
    ex = PX + PW
    for k, (y, ln) in enumerate(((372, 118), (486, 156), (600, 140), (706, 98))):
        finger([(ex + 60, PY + y + 78), (ex + 46, PY + y + 14), (ex - ln * 0.42, PY + y - 16), (ex - ln, PY + y + 6)], (30, 29, 24, 17), k)
    finger([(PX + 10, PY + 960), (PX - 52, PY + 750), (PX - 20, PY + 580), (PX + 74, PY + 452)], (70, 46, 34, 21), 9)
    _C["dead"] = (back, front)
    return _C["dead"]


def its_phone(im, t, scr, **k):
    """props.draw_phone, held by the other hand."""
    keep = dict(props._C)
    props._C.clear()
    props._C.update(_C.setdefault("dead_cache", {}))
    props._C["hand"] = dead_hand()
    try:
        return props.draw_phone(im, t, scr, **k)
    finally:
        _C["dead_cache"] = dict(props._C)
        props._C.clear()
        props._C.update(keep)


def bare_phone(im, scr, scale, rot=0.0, cy=880, dx=0.0):
    """Only the phone, too close to see who is holding it."""
    w, h = props.PW, props.PH
    p = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    d.rounded_rectangle((0, 0, w + 7, h + 7), radius=68, fill=(48, 50, 58, 255))
    d.rounded_rectangle((4, 4, w + 4, h + 4), radius=64, fill=(6, 6, 9, 255))
    m = Image.new("L", scr.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, scr.size[0] - 1, scr.size[1] - 1), radius=48, fill=255)
    p.paste(scr, (20, 20), m)
    p = p.resize((int(p.size[0] * scale), int(p.size[1] * scale)), Image.LANCZOS).rotate(rot, resample=Image.BICUBIC, expand=True)
    im = im.convert("RGB")
    im.paste(p, (int(W / 2 - p.size[0] / 2 + dx), int(cy - p.size[1] / 2)), p)
    return im


def lock_screen(t):
    """02:40 and one per cent."""
    S_ = 2
    w, h = props.SW, props.SH
    im = Image.new("RGB", (w * S_, h * S_), (7, 9, 15))
    d = ImageDraw.Draw(im)
    tx = lambda x, y, s, size, col: d.text((x * S_, y * S_), s, font=font(INTER, size * S_, ss=1), fill=col, anchor="mm")
    d.rounded_rectangle(((w / 2 - 58) * S_, 14 * S_, (w / 2 + 58) * S_, 44 * S_), radius=15 * S_, fill=(0, 0, 0))
    tx(w / 2, 210, "02:40", 128, (214, 220, 236))
    on = math.sin(t * 9) > -0.4
    c = (255, 78, 78) if on else (120, 40, 40)
    d.rounded_rectangle(((w / 2 - 84) * S_, 430 * S_, (w / 2 + 76) * S_, 514 * S_), radius=18 * S_, outline=c, width=6 * S_)
    d.rounded_rectangle(((w / 2 + 80) * S_, 456 * S_, (w / 2 + 92) * S_, 488 * S_), radius=4 * S_, fill=c)
    d.rounded_rectangle(((w / 2 - 72) * S_, 442 * S_, (w / 2 - 60) * S_, 502 * S_), radius=4 * S_, fill=c)
    tx(w / 2, 590, "1%", 96, c)
    return im.resize((w, h), Image.LANCZOS)


def glass(v):
    """The dead screen; in it, whoever is holding the phone."""
    scr = props.screen(0.0, "dead").convert("RGB")
    if "glass" not in _C:
        g = with_badge(p3.GLASS)
        bg = Image.new("RGB", g.size)
        bg.paste(g, (0, 0), g)
        g = bg.crop((150, 330, 930, 330 + int(780 * scr.size[1] / scr.size[0]))).resize(scr.size, Image.LANCZOS)
        _C["glass"] = np.asarray(g.transpose(Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(1.1)), np.float32)
    tint = np.array([0.82, 0.92, 1.05], np.float32)
    return Image.fromarray(np.clip(np.asarray(scr, np.float32) + _C["glass"] * tint * v, 0, 255).astype(np.uint8))


def level(t):
    if T_GRITO <= t < T_GRITO_E:
        e, sg = p3.envelope("grito"), T.segs[38]
        return clamp(float(np.interp((sg["a"] + t - sg["t"]) * 50, np.arange(len(e)), e)))
    return 0.07 + 0.03 * math.sin(t * 40)


def call_secs(t):
    """The countdown of Part 3, starting again: 02:07."""
    return max(0, int(math.ceil(127 - max(0.0, t - T_ANSWER))))


# ============================================================================ drawn shots
def knob(t, frame):
    """The handle, and a hand that is not yours coming over your shoulder."""
    if "slab" not in _C:
        r = np.random.default_rng(3)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.repeat(r.normal(0, 1, (H // 24 + 1, W)), 24, 0)[:H]                      # brushed metal, old
        a = np.array([88, 86, 84], np.float32)[None, None] * (1 + 0.035 * g[..., None])
        a *= (0.8 + 0.2 * np.asarray(Image.fromarray(ray._noise(256, 20, 8).astype(np.float32)).resize((W, H), Image.BICUBIC)))[..., None]
        for _ in range(60):
            x, y, l = r.uniform(300, 900), r.normal(1010, 170), r.uniform(20, 160)
            im_ = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            ImageDraw.Draw(im_).line((x, y, x + r.normal(0, l * 0.4), y + l), fill=(122, 118, 110), width=2)
            a = np.asarray(im_, np.float32)
        jamb = xx > 905
        a = np.where(jamb[..., None], np.array([132, 116, 74], np.float32) * (0.9 + 0.06 * np.sin(xx / 13)[..., None]), a)
        a *= np.where((xx > 860) & ~jamb, 0.72, 1.0)[..., None]
        light = 1.25 * np.exp(-(((xx - 560) / 520) ** 2 + ((yy - 980) / 640) ** 2)) + 0.05
        _C["slab"] = a * light[..., None] * np.array([0.86, 0.95, 1.12], np.float32)
    turn = ease_out(seg(t, T_GIRA, T_GIRA + 0.55, lambda u: u))
    gap = seg(t, T_GIRA + 0.35, T_PUSH, lambda u: u)
    a = _C["slab"].copy()
    xx = np.arange(W, dtype=np.float32)
    fl = 0.9 + 0.1 * math.sin(t * 31)
    seam = np.clip(1 - np.abs(xx - 902) / (3 + 16 * gap), 0, 1) + 0.45 * (0.3 + gap) * np.exp(-np.abs(xx - 902) / (40 + 160 * gap))
    a += seam[None, :, None] * np.array([255, 228, 160], np.float32) * (0.55 + 0.9 * gap) * fl
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    K = (640, 1000)
    # plate and lever
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((K[0] - 62, K[1] - 170, K[0] + 62, K[1] + 230), radius=34, fill=255)
    im.alpha_composite(props.lit(m, (120, 122, 128), depth=10, amb=0.35, tex=0.04))
    d = ImageDraw.Draw(im)
    d.ellipse((K[0] - 15, K[1] + 120, K[0] + 15, K[1] + 150), fill=(8, 8, 10, 255))
    d.rectangle((K[0] - 7, K[1] + 140, K[0] + 7, K[1] + 188), fill=(8, 8, 10, 255))
    ang = math.radians(4 + 34 * turn)
    tip = (K[0] - 270 * math.cos(ang), K[1] + 270 * math.sin(ang))
    m = Image.new("L", (W, H), 0)
    q = ImageDraw.Draw(m)
    props.capsule(q, K, K, 46, 46)
    props.capsule(q, K, tip, 30, 25)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (22, 10), (0, 1)), "RGBA"))
    im.alpha_composite(props.lit(m, (176, 176, 182), depth=12, amb=0.3))
    # the hand, from the upper right
    e = seg(t, T_KNOB + 0.05, T_ARRIVE, lambda u: u)
    e = ease_out(round(e * 14) / 14)
    if e > 0:
        im.alpha_composite(_grip(ang, 1 - e))
    return im.convert("RGB")


def _grip(ang, away):
    """Long fingers closing over the lever. away: 1 out of frame, 0 holding."""
    ox, oy = 760 * away, -1050 * away
    K = (640 + ox, 1000 + oy)
    on = lambda u, dv=0: (K[0] - u * math.cos(ang) + dv * math.sin(ang), K[1] + u * math.sin(ang) + dv * math.cos(ang))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pm = on(130, -190)
    arm = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(arm)
    wrist = (pm[0] + 150, pm[1] - 190)
    props.capsule(d, (pm[0] + 640, pm[1] - 900), wrist, 118, 62)
    props.capsule(d, wrist, pm, 62, 98)
    props.capsule(d, pm, on(150, -150), 98, 92)
    arm = props.melt(arm, 16)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(arm.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.7)))
    lay.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (60, 20), (0, 1)), "RGBA"))
    lay.alpha_composite(props.lit(arm, DEAD, light=(-0.5, 0.5), depth=34, amb=0.22, tex=0.05))
    lay.alpha_composite(sleeve((W, H), (pm[0] + 700, pm[1] - 1000), (pm[0] + 262, pm[1] - 350), 230, 118, (48, 62, 104), (-0.5, 0.5), seed=5))
    for k, (u, s, ln) in enumerate(((40, 196, 120), (108, 214, 150), (178, 206, 142), (246, 180, 112))):
        p0, p1, p2_, p3_ = on(u * 0.75 + 45, -165), on(u + 6, -78), on(u + 2, 26), on(u + 26, ln * 0.62)
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        props.capsule(d, p0, p1, 34, 27)
        props.capsule(d, p1, p2_, 25, 22)
        props.capsule(d, p2_, p3_, 21, 14)
        for p, r in ((p1, 32), (p2_, 27)):
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
        m = props.melt(m, 5)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6)))
        lay.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (12, 8), (0, 1)), "RGBA"))
        lay.alpha_composite(props.lit(m, DEAD, light=(-0.6, 0.2), depth=13, amb=0.26, tex=0.06, seed=k))
        L = math.hypot(p3_[0] - p2_[0], p3_[1] - p2_[1])
        ux, uy = (p3_[0] - p2_[0]) / L, (p3_[1] - p2_[1]) / L
        n = Image.new("L", (W, H), 0)
        props.capsule(ImageDraw.Draw(n), p3_, (p3_[0] + ux * 62, p3_[1] + uy * 62), 12, 2)
        lay.alpha_composite(props.lit(n, (46, 38, 36), light=(-0.6, 0.0), depth=5, amb=0.4))
    return lay


SEG7 = {"0": "abcdef", "1": "bc", "2": "abged", "4": "fgbc"}


def led_clock(t):
    """The clock on the stockroom wall: 02:40, for hours. Then it moves."""
    if "ledbg" not in _C:
        im = aisle(0.0, dict(x=3.0, y=6.0, ang=PI, z=0.78, pitch=30, roll=0.0, fov=52), k=0.55).filter(ImageFilter.GaussianBlur(3))
        d = ImageDraw.Draw(im)
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((90, 690, 990, 1090), radius=40, fill=190)
        im = Image.composite(Image.new("RGB", (W, H), (4, 4, 6)), im, sh.filter(ImageFilter.GaussianBlur(30)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((100, 660, 980, 1040), radius=34, fill=(26, 27, 32))
        d.rounded_rectangle((126, 686, 954, 1014), radius=20, fill=(9, 5, 6))
        d.line((130, 666, 950, 666), fill=(84, 88, 98), width=3)
        _C["ledbg"] = im
    s = "02:41" if t >= T_41 else "02:40"
    running = t >= T_TICK
    colon = (not running) or ((t - T_TICK) % 1.0) < 0.5
    lay = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(lay)
    off = Image.new("RGB", (W, H))
    do = ImageDraw.Draw(off)

    def seg_poly(x, y, w, h, k, th=24):
        g = 4
        hz = lambda yy: [(x + g, yy), (x + th * 0.5 + g, yy - th / 2), (x + w - th * 0.5 - g, yy - th / 2), (x + w - g, yy), (x + w - th * 0.5 - g, yy + th / 2), (x + th * 0.5 + g, yy + th / 2)]
        vt = lambda xx, y0, y1: [(xx, y0 + g), (xx + th / 2, y0 + th * 0.5 + g), (xx + th / 2, y1 - th * 0.5 - g), (xx, y1 - g), (xx - th / 2, y1 - th * 0.5 - g), (xx - th / 2, y0 + th * 0.5 + g)]
        return dict(a=hz(y), g=hz(y + h / 2), d=hz(y + h), f=vt(x, y, y + h / 2), b=vt(x + w, y, y + h / 2), e=vt(x, y + h / 2, y + h), c=vt(x + w, y + h / 2, y + h))[k]
    x = 196
    for ch in s:
        if ch == ":":
            for yy in (800, 900):
                do.ellipse((x - 2, yy - 15, x + 28, yy + 15), fill=(34, 6, 6))
                if colon:
                    d.ellipse((x - 2, yy - 15, x + 28, yy + 15), fill=(255, 44, 34))
            x += 74
            continue
        for k in "abcdefg":
            do.polygon(seg_poly(x, 740, 112, 220, k), fill=(30, 6, 6))
            if k in SEG7[ch]:
                d.polygon(seg_poly(x, 740, 112, 220, k), fill=(255, 44, 34))
        x += 166
    fl = 0.92 + 0.08 * math.sin(t * 60)
    a = np.asarray(_C["ledbg"], np.float32) + np.asarray(off, np.float32) + np.asarray(lay, np.float32) * fl
    a += 0.9 * np.asarray(lay.filter(ImageFilter.GaussianBlur(22)), np.float32) + 0.8 * np.asarray(lay.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(26)).resize((W, H)), np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    z = 1.0 + 0.07 * seg(t, T_CLOCK, T_OUT, lambda u: u) + 0.05 * ease_out(clamp((t - T_41) / 0.2)) * (t >= T_41)
    w_, h_ = W / z, H / z
    return im.crop((int((W - w_) / 2), int((H - h_) * 0.44), int((W + w_) / 2), int((H - h_) * 0.44 + h_))).resize((W, H), Image.BICUBIC)


def _persp(src, quad):
    """Coefficients that carry src's rectangle onto quad (tl, tr, br, bl)."""
    w, h = src
    M = []
    for (X, Y), (u, v) in zip(quad, ((0, 0), (w, 0), (w, h), (0, h))):
        M.append([X, Y, 1, 0, 0, 0, -u * X, -u * Y])
        M.append([0, 0, 0, X, Y, 1, -v * X, -v * Y])
    return np.linalg.solve(np.array(M, float), np.array([0, 0, w, 0, w, h, 0, h], float))


def on_floor(t, z=1.0):
    """The phone, face up on the concrete, walking a little with every buzz."""
    im = aisle(t, dict(x=9.0 + 0.1 * seg(t, T_BUZZ, T_RING), y=6.0, ang=0.0, z=STAND, pitch=-330, roll=0.0, fov=52), k=0.7)
    on = (t - T_BUZZ) % 1.0 < 0.55
    j = 5 * math.sin(t * 170) * on
    q = [(430 + j, 900), (668 + j, 880), (742 + j, 1230), (438 + j, 1258)]
    glow = Image.new("RGB", (W, H))
    ImageDraw.Draw(glow).ellipse((250, 800, 930, 1400), fill=(70, 88, 130))
    im = Image.fromarray(np.clip(np.asarray(im, np.float32) + 0.8 * np.asarray(glow.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(30)).resize((W, H)), np.float32), 0, 255).astype(np.uint8))
    p = bare_phone(Image.new("RGB", (W, H), (255, 0, 255)), props.screen(t, "ringing"), 1.0, cy=H / 2)
    x0, y0 = (W - props.PW - 8) // 2, (H - props.PH - 8) // 2
    p = p.crop((x0, y0, x0 + props.PW + 8, y0 + props.PH + 8))
    m = Image.new("L", p.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, p.size[0] - 1, p.size[1] - 1), radius=68, fill=255)
    co = _persp(p.size, q)
    pw = p.transform((W, H), Image.PERSPECTIVE, co, Image.BICUBIC)
    mw = m.transform((W, H), Image.PERSPECTIVE, co, Image.BICUBIC)
    sh = Image.fromarray(np.roll(np.asarray(mw.filter(ImageFilter.GaussianBlur(9))), (14, 6), (0, 1))).point(lambda v: int(v * 0.7))
    im = Image.composite(Image.new("RGB", (W, H)), im, sh)
    im.paste(pw, (0, 0), mw)
    if z > 1:
        w_, h_ = W / z, H / z
        x0, y0 = int(clamp((585 - w_ / 2) / W) * W), int(clamp((1070 - h_ / 2) / H) * H)
        x0, y0 = min(x0, int(W - w_)), min(y0, int(H - h_))
        im = im.crop((x0, y0, int(x0 + w_), int(y0 + h_))).resize((W, H), Image.BICUBIC)
    return im


def scratch(im, cx, cy, r, u1, u2, seed=2):
    """An X being dug into the wall. u1, u2: how far each stroke has gone."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    g = np.random.default_rng(seed)
    for (a, b, u) in (((-r, -r), (r, r), u1), ((r, -r), (-r, r), u2)):
        if u <= 0:
            continue
        n = 60
        for s in range(5):                                             # nails, not a knife: five scores side by side
            o = (s - 2) * r * 0.045 + g.normal(0, r * 0.008)
            jit = np.convolve(g.normal(0, r * 0.012, n + 9), np.ones(9) / 9, "valid")
            nx, ny = (b[1] - a[1]) / (2 * r) * 0.7, -(b[0] - a[0]) / (2 * r) * 0.7
            pts = [(cx + lerp(a[0], b[0], i / n) + nx * (o + jit[i]), cy + lerp(a[1], b[1], i / n) + ny * (o + jit[i])) for i in range(n + 1)][: int(n * u) + 1]
            if len(pts) < 2:
                continue
            for i in range(len(pts) - 1):
                e = min(1.0, 0.25 + i / 8, 0.25 + (n - i) / 8)
                w_ = max(1, int(r * 0.040 * e * (1.25 if s in (1, 2) else 0.8)))
                q_ = (pts[i], pts[i + 1])
                d.line([(x + r * 0.016, y + r * 0.016) for x, y in q_], fill=(232, 206, 140, 120), width=w_)
                d.line(q_, fill=(38, 25, 9, 240), width=w_)
    out = im.convert("RGBA")
    out.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.8)))
    return out.convert("RGB")


def bare_wall(t, k=0.8):
    """A clean stretch of wallpaper, close."""
    c = dict(x=42.22 + 0.03 * math.sin(t * 0.8), y=16.5, ang=0.0, z=STAND + 0.005 * math.sin(t * 2.2), pitch=0, roll=0.6 * math.sin(t), fov=52)
    w = dark_world()
    keep = w.tex[3]
    w.tex[3] = w.tex[1]
    try:
        return corridor(t, c, k=k, leak=0.0)
    finally:
        w.tex[3] = keep


# ============================================================================ titles
def title(t, frame):
    k = seg(t, T_TITLE, T_TITLE + 0.2) * (1 - seg(t, T_DARK - 0.3, T_DARK))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = np.random.default_rng(frame)
    text_c(lay, "BACKROOMS", 860 + (r.random() < 0.3) * 10, 170, (255, 248, 220, int(255 * k)), spacing=10)
    text_c(lay, "PARTE FINAL", 1016, 78, (255, 214, 120, int(255 * k)), path=ANTON, spacing=16)
    im = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), lay).convert("RGB")
    return glitch(im, 0.6 if r.random() < 0.15 else 0.12, frame) if k > 0 else im


def ending(t, frame):
    """A wall, one more X; the end; and the question."""
    if "endbg" not in _C:
        c = dict(x=42.16, y=13.4, ang=0.0, z=STAND, pitch=60, roll=0.0, fov=64)
        im = corridor(0.0, c, k=0.95, leak=0.0)
        a = np.asarray(im, np.float32) * 0.62
        _C["endbg"] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    z = 1.0 + 0.05 * seg(t, T_END, T.DURATION, lambda u: u)
    w_, h_ = W / z, H / z
    im = _C["endbg"].crop((int((W - w_) / 2), int((H - h_) / 2), int((W + w_) / 2), int((H + h_) / 2))).resize((W, H), Image.BICUBIC)
    ask = seg(t, T_ASK, T_ASK + 0.35)
    k = seg(t, T_END, T_END + 0.12)
    im = im.convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = int(lerp(900, 560, ask))
    text_c(lay, "FIM", y, int(lerp(420, 300, ask)), (255, 248, 220, int(255 * k)), spacing=14, stroke=10)
    text_c(lay, "BACKROOMS  ·  4 PARTES", y + int(lerp(270, 205, ask)), 46, (255, 214, 120, int(255 * k)), path=ANTON, spacing=6, stroke=5)
    if ask > 0:
        q = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(q)
        dy = int(40 * (1 - ask))
        d.rounded_rectangle((90, 960 + dy, W - 90, 1240 + dy), radius=44, fill=(10, 9, 7, 236), outline=(255, 214, 120, 255), width=7)
        text_c(q, "QUAL LENDA", 1050 + dy, 104, (255, 255, 255, 255), path=ANTON)
        text_c(q, "VEM AGORA?", 1162 + dy, 104, (255, 214, 120, 255), path=ANTON)
        q.putalpha(q.getchannel("A").point(lambda v: int(v * ask)))
        lay.alpha_composite(q)
    cm = seg(t, T_COMMENT, T_COMMENT + 0.25, ease_out)
    if cm > 0:
        q = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(q)
        pu = 1 + 0.06 * math.sin((t - T_COMMENT) * 6)
        bubble(d, 262, 1372, 56 * pu, (90, 170, 255, 255))
        d.text((350, 1366), "COMENTA AQUI", font=font(ANTON, 88, ss=1), fill=(255, 255, 255, 255), anchor="lm", stroke_width=7, stroke_fill=(0, 0, 0, 255))
        q.putalpha(q.getchannel("A").point(lambda v: int(v * cm)))
        lay.alpha_composite(q)
    im.alpha_composite(lay)
    im = im.convert("RGB")
    return glitch(im, 0.7, frame) if t < T_END + 0.12 else im


# ============================================================================ frame
def black(fx):
    return Image.new("RGB", (W, H)), dict(fx, grain=0.6), False


def frame_image(t, frame):
    fx = {"warm": True, "bloom": 0.7, "grain": 0.8}
    rnd = np.random.default_rng(frame // 3).random()
    if t < T_TITLE:                                                          # ---- one lit door, two shapes
        u = seg(t, 0.0, T_TITLE, lambda q: q)
        n = int(t / 0.62)
        body, _ = p3.walker_img(n % 2)
        c = p3.breathe(t, dict(x=42.5, y=lerp(20.4, 21.1, u), ang=SOUTH, z=STAND, pitch=-40, roll=0.0, fov=50), 0.7)
        spr = [dict(x=42.5, y=lerp(23.6, 25.3, u), h=0.84 - 0.012 * math.exp(-(t % 0.62) * 9), img=body, alpha=1.0)]
        im = p3.dark(t, c, k=0.0, sprites=spr, door_k=2.0)
        e = seg(t, T_TWO, T_TWO + 0.9, ease_out)
        if e > 0:
            f = creature.get(**dict(p3.BACK, yaw=0.0, tilt=0.0))
            im = im.convert("RGB")
            nk = Image.new("RGBA", f.size, (0, 0, 0, 0))                       # the back of its neck
            ImageDraw.Draw(nk).polygon([(470, 940), (720, 940), (760, 1230), (420, 1230)], fill=(10, 11, 17, 255))
            f = Image.alpha_composite(nk.filter(ImageFilter.GaussianBlur(7)), _solid(f))
            im.paste(f, (int(lerp(-1050, -330, e) + 6 * math.sin(t * 2)), 150), f)
        if t < 0.12:
            fx["fade"] = 1 - t / 0.12
        if t > T_TITLE - 0.1:
            im = glitch(im, 0.9, frame)
        return im, fx, False
    if t < T_DARK:
        return title(t, frame), fx, False
    if t < T_RUN:                                                            # ---- the mouth at your ear
        v = seg(t, A(11) - 0.2, A(17)) * (1 - seg(t, T_RUN - 0.12, T_RUN))
        if v <= 0.01:
            return black(fx)
        e, sg = p3.envelope("sussurro"), T.segs[5]
        o = clamp(float(np.interp((sg["a"] + t - sg["t"]) * 50, np.arange(len(e)), e))) if T_WHISPER - 0.1 <= t < T_WHISPER_E + 0.1 else 0.0
        f = creature.get(**dict(p3.whisper_pose(0), open=0.05 * round(o * 4)))
        a = np.asarray(f).astype(np.float32)
        a = a[..., :3] * a[..., 3:] / 255 * np.array([0.8, 0.92, 1.12], np.float32) * 0.70 * v
        a *= np.clip((1040 - np.arange(W)) / 330, 0, 1)[None, :, None] ** 1.3
        im = Image.new("RGB", (W, H))
        im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (int(lerp(-560, -320, v) + 5 * math.sin(t * 1.7)), 0))
        return im, dict(fx, grain=0.6), False
    if t < T_PART1:                                                          # ---- you run
        u = seg(t, T_RUN + 0.3, T_PART1, lambda q: q)
        c = kf(t, [(T_RUN, dict(ang=NORTH + 0.4, pitch=-20)), (T_RUN + 0.42, dict(ang=SOUTH, pitch=-46))])
        c.update(x=42.5 + 0.03 * math.sin(t * 5.2), y=lerp(9.0, 16.5, u), z=STAND, fov=lerp(52, 60, seg(t, T_RUN + 0.3, T_RUN + 1.0)), roll=0.0)
        im = corridor(t, bob(t, c, my_steps()), k=0.42, leak=1.0)
        if t < T_RUN + 0.35:
            fx["blur"] = 6
        fx["shake"] = (3 * math.sin(t * 40), 4 * math.cos(t * 33))
        return im, fx, False
    if t < T_EYES:                                                           # ---- the door of Part 1
        return p3.past(t, frame, 1, T_PART1, full.T_TOWARD + 0.35)
    if t < T_PRINTS:                                                         # ---- behind you
        n = sum(1 for s in its_steps() if s <= t)
        v = seg(t, T_EYES + 0.1, T_EYES + 0.6)
        im = eyes_shot(t, EYE_D[min(len(EYE_D) - 1, n)], v)
        if t < T_EYES + 0.2:
            fx["blur"] = 7
        return im, fx, False
    if t < T_XS:                                                             # ---- the prints get there first
        u = seg(t, T_PRINTS, T_XS, lambda q: q)
        y = lerp(12.0, 15.8, u)
        c = dict(x=42.5, y=y, ang=SOUTH, z=STAND, pitch=-300, roll=0.0, fov=58)
        ahead = 0.46 * math.floor((y + 1.55) / 0.46)
        im = corridor(t, bob(t, c, my_steps()), k=0.95, leak=1.0, prints=ahead)
        fx["shake"] = (2 * math.sin(t * 40), 3 * math.cos(t * 33))
        return im, fx, False
    if t < T_MANY:                                                           # ---- your fingers on the wall
        u = seg(t, T_XS, T_MANY, lambda q: q)
        c = dict(x=42.22, y=lerp(14.0, 17.4, u), ang=0.50, z=STAND, pitch=10, roll=-1.0, fov=56)
        return corridor(t, bob(t, c, my_steps(), 0.5), k=0.75, leak=1.0), fx, False
    if t < T_WALL:                                                           # ---- hundreds
        u = seg(t, T_MANY, T_WALL, ease_out)
        c = dict(x=42.5, y=lerp(17.4, 18.0, u), ang=SOUTH, z=STAND, pitch=-10, roll=0.0, fov=lerp(58, 84, u))
        return corridor(t, bob(t, c, my_steps(), 0.5), k=1.0, leak=1.2), fx, False
    if t < T_NEWX:                                                           # ---- not a map: a tally
        u = seg(t, T_WALL, T_NEWX, lambda q: q)
        c = p3.breathe(t, dict(x=42.12, y=lerp(11.2, 13.4, u), ang=0.0, z=STAND, pitch=10, roll=0.0, fov=56), 0.6)
        k = 0.8
        if t >= T_COUNT:                                                     # each one, like a count
            k = 0.45 + 0.75 * math.exp(-((t - T_COUNT) % 0.16) * 14)
        return corridor(t, c, k=k, leak=0.0), fx, False
    if t < T_DOOR:                                                           # ---- one more
        im = bare_wall(t)
        s1, s2 = A(85) - 0.1, A(88) - 0.05
        im = scratch(im, 540, 800, 210, seg(t, s1, s1 + 0.28, lambda q: q), seg(t, s2, s2 + 0.28, lambda q: q))
        for s in (s1, s2):
            if s <= t < s + 0.28:
                fx["shake"] = (5 * math.sin(t * 90), 6 * math.cos(t * 80))
        fx["fade"] = seg(t, T_DOOR - 0.18, T_DOOR) * 0.9
        return im, fx, False
    if t < T_ONE:                                                            # ---- the door
        c = kf(t, [(T_DOOR, dict(y=20.5, pitch=-46)), (B(3) + 0.1, dict(y=25.02, pitch=-24)), (T_ONE, dict(y=25.10))])
        c.update(x=42.5, ang=SOUTH, z=STAND, roll=0.0, fov=54)
        c = p3.breathe(t, bob(t, c, my_steps()), 0.8)
        hit = sum(math.exp(-(t - h) * 15) for h in rattles() if t >= h)
        fx["shake"] = (9 * hit * math.sin(t * 95), 5 * hit * math.cos(t * 83))
        return corridor(t, c, k=0.45, leak=1.0 - 0.25 * min(1, hit)), fx, False
    if t < T_TURN:                                                           # ---- one per cent
        c = p3.breathe(t, dict(x=42.5, y=25.05, ang=SOUTH, z=STAND, pitch=-90, roll=0.0, fov=54), 0.8)
        im = corridor(t, c, k=0.40, leak=0.9, col=(176, 198, 255))
        up = seg(t, T_ONE, T_ONE + 0.35, ease_out)
        z = 1.0 + 0.12 * seg(t, T_ONE, T_TURN, lambda q: q)
        return props.draw_phone(im, t, lock_screen(t), k=up, glow=0.52, scale=z, dy=60 * (z - 1)), fx, False
    if t < T_LIGHT:                                                          # ---- you turn
        u = seg(t, T_TURN, T_TURN + 0.5)
        if u >= 1:
            return black(fx)
        im = corridor(t, dict(x=42.5, y=24.8, ang=SOUTH + PI * u, z=STAND, pitch=-40, roll=0.0, fov=54), k=0.22, leak=0.9 * (1 - u))
        return im, dict(fx, blur=8 * math.sin(PI * u) + 0.1, fade=0.95 * u), False
    if t < T_KNOB and not T_CHEST <= t < T_ISYOU:                            # ---- there it is
        kw = pose4(t)
        u = t - T_LIGHT
        on = 0.10 if (0.06 < u < 0.13 or 0.20 < u < 0.25) else 1.0
        if t >= T_ONLY_E and rnd < 0.18:
            on = 0.45                                                        # the battery is going
        if t < T_CHEST:
            z = 1.0 + 0.16 * seg(t, T_LIGHT, T_CHEST, lambda q: q)
        elif t < T_HAND:
            z = 1.0 + 0.14 * seg(t, T_ISYOU, T_HAND, lambda q: q)
        else:
            z = 1.14 + 0.10 * seg(t, T_HAND, T_KNOB, ease_in)
        im = facing(t, with_badge(kw), k=on, zoom=z, dx=3 * math.sin(t * 1.1), dy=4 * math.sin(t * 2.3))
        if t < T_LIGHT + 0.08:
            fx["flash"] = 0.18
        if T_ISYOU <= t < T_ISYOU + 0.1:
            im = glitch(im, 0.7, frame)
        return im, dict(fx, grain=0.9), False
    if T_CHEST <= t < T_BADGE:                                               # ---- the hoodie
        z = lerp(1.0, 1.22, seg(t, T_CHEST, T_BADGE, lambda q: q))
        return facing(t, with_badge(CHEST), zoom=z, dy=-40 * (z - 1), dx=3 * math.sin(t * 1.3)), fx, False
    if T_BADGE <= t < T_ISYOU:                                               # ---- the badge
        if "cloth" not in _C:
            f = creature.get(**CHEST)
            bg = Image.new("RGB", f.size, (10, 12, 20))
            bg.paste(f, (0, 0), f)
            _C["cloth"] = bg.crop((330, 900, 870, 1860)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(7))
        im = _C["cloth"].copy()
        z = lerp(0.98, 1.10, seg(t, T_BADGE, T_ISYOU, lambda q: q))
        b = badge().resize((int(760 * z), int(1080 * z)), Image.BICUBIC).rotate(3.5 + 0.7 * math.sin(t * 1.6), resample=Image.BICUBIC, expand=True)
        x, y = int((W - b.size[0]) / 2 + 3 * math.sin(t * 1.3)), int(760 - b.size[1] / 2)
        sh = Image.new("L", (W, H), 0)
        sh.paste(b.getchannel("A").point(lambda v: int(v * 0.75)), (x + 16, y + 30))
        im = Image.composite(Image.new("RGB", (W, H)), im, sh.filter(ImageFilter.GaussianBlur(26)))
        d = ImageDraw.Draw(im)
        d.polygon([(W / 2 - 60, -10), (W / 2 + 60, -10), (W / 2 + 44, y + 70), (W / 2 - 44, y + 70)], fill=(24, 30, 48))
        d.rounded_rectangle((W / 2 - 52, y + 20, W / 2 + 52, y + 92), radius=12, fill=(126, 130, 138))
        im.paste(b, (x, y), b)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        gl = np.exp(-(((xx - 470 - 60 * math.sin(t * 0.9)) / 560) ** 2 + ((yy - 640) / 680) ** 2))
        a = np.asarray(im, np.float32) * (0.12 + 0.86 * gl)[..., None] * np.array([0.86, 0.94, 1.08], np.float32)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        return (glitch(im, 0.5, frame) if t < T_BADGE + 0.1 else im), dict(fx, bloom=0.3), False
    if t < T_PUSH:                                                           # ---- its hand on the handle
        im = knob(t, frame)
        z = 1.0 + 0.10 * seg(t, T_KNOB, T_PUSH, lambda q: q)
        w_, h_ = W / z, H / z
        im = im.crop((int((W - w_) * 0.6), int((H - h_) / 2), int((W - w_) * 0.6 + w_), int((H + h_) / 2))).resize((W, H), Image.BICUBIC)
        fx["shake"] = (2 * math.sin(t * 9), 2 * math.cos(t * 7))
        return im, dict(fx, bloom=0.5), False
    if t < T_THUD:                                                           # ---- you push; it pulls; somebody falls
        if T_PULL <= t < T_FALL - 0.05:
            u = clamp((t - T_PULL) / (T_FALL - 0.05 - T_PULL))
            im = p3.face_shot(t, p3.pose(p3.T_FC + 0.02 + u * (p3.FC - 0.06)), k=1.0)
            fx["shake"] = ((10 + 18 * u) * math.sin(t * 90), (8 + 14 * u) * math.cos(t * 77))
            if u > 0.85 or rnd < 0.12:
                im = glitch(im, 0.6, frame)
            return im, dict(fx, grain=0.9), False
        if t < T_FALL + 0.55:
            a0, a1 = (T_PUSH, T_PULL) if t < T_PULL else (T_FALL - 0.05, T_FALL + 0.55)
            u = clamp((t - a0) / (a1 - a0))
            y0, y1 = (24.2, 25.3) if t < T_PULL else (25.2, 26.7)
            c = dict(x=42.5, y=lerp(y0, y1, u), ang=SOUTH, z=STAND, pitch=-34, roll=5 * math.sin(t * 13) * (1 if t < T_PULL else u), fov=56)
            im = to_1x(np.asarray(p3.dark(t, dict(c, roll=0.0), k=0.0, door_k=2.6).convert("RGB")), c)
            fx["shake"] = (12 * math.sin(t * 60), 10 * math.cos(t * 53))
            fx["flash"] = (0.7 * (1 - clamp((t - T_PUSH) / 0.3))) if t < T_PULL else 0.12 + 0.9 * ease_in(u)
            return im, fx, False
        u = clamp((t - T_FALL - 0.55) / (T_THUD - T_FALL - 0.55))              # white, and then a ceiling that turns over
        c = dict(x=9.0, y=6.0, ang=0.6 * u, z=lerp(0.75, 0.08, u * u), pitch=lerp(60, 520, ease_in(u)), roll=lerp(-10, 34, u), fov=60)
        im = aisle(t, c)
        return im, dict(fx, flash=0.9 * (1 - ease_out(min(1, u * 2.2))), blur=5, fade=seg(t, T_THUD - 0.05, T_THUD)), False
    if t < T_WAKE:
        return black(fx)
    if t < T_CLOCK:                                                          # ---- cold floor; the back aisle
        c = kf(t, [(T_WAKE, dict(z=0.09, pitch=40, roll=16, ang=0.18, x=7.0)), (C(4), dict(z=0.10, pitch=24, roll=13, ang=0.10)),
                   (T_AISLE + 0.2, dict(z=0.16, pitch=10, roll=6)), (C(10), dict(z=STAND, pitch=-46, roll=0.0, ang=0.0, x=7.2)), (T_CLOCK, dict(x=7.7))])
        c.update(y=6.0, fov=54)
        im = aisle(t, p3.breathe(t, c, 0.6))
        lid = 1 - seg(t, T_WAKE + 0.05, T_WAKE + 0.5) + 0.8 * seg(t, T_WAKE + 0.75, T_WAKE + 0.85) * (1 - seg(t, T_WAKE + 0.9, T_WAKE + 1.05))
        im = eyelids(im, clamp(lid))
        return im, dict(fx, warm=False, blur=5 * (1 - seg(t, T_WAKE, T_WAKE + 1.3)) + 0.01), False
    if t < T_OUT:
        return led_clock(t), dict(fx, warm=False, bloom=0.4), False
    if t < T_BUZZ:                                                           # ---- out
        c = dict(x=lerp(11.5, 14.4, seg(t, T_OUT, T_BUZZ + 0.4, lambda q: q)), y=6.0, ang=0.0, z=STAND, pitch=-40, roll=0.0, fov=52)
        c = bob(t, c, out_steps(), 0.4)
        return aisle(t, c, k=1.15), dict(fx, warm=False), False
    if t < T_RING:                                                           # ---- on the floor, behind you, a buzz
        z = 1.0 + 0.45 * seg(t, T_BUZZ + 0.2, T_RING, lambda q: q * q)
        im = on_floor(t, z)
        if t < T_BUZZ + 0.16:
            fx["blur"] = 7
        return im, dict(fx, warm=False), False
    if t < T_BLACK:                                                          # ---- the call
        bg = aisle(t, p3.breathe(t, dict(x=12.0, y=6.0, ang=0.0, z=STAND, pitch=-60, roll=0.0, fov=52), 0.6), k=0.55).filter(ImageFilter.GaussianBlur(4))
        if t < T_ANSWER + 0.1:
            press = seg(t, T_ANSWER - 0.12, T_ANSWER)
            on = (t - T_BUZZ) % 1.0 < 0.55
            z = lerp(1.95, 2.15, seg(t, T_RING, T_ANSWER, lambda q: q))
            return bare_phone(bg, props.screen(t, "ringing", press=press), z, rot=-2, cy=960, dx=5 * math.sin(t * 160) * on), dict(fx, warm=False), False
        lv = level(t)
        if t < T_LOOK:
            shake = 6 * lv if T_GRITO <= t < T_GRITO_E else 0
            z = lerp(2.15, 2.4, seg(t, T_ANSWER, T_LOOK, lambda q: q))
            im = bare_phone(bg, props.screen(t, "call", sec=call_secs(t), level=lv), z, rot=-2, cy=1150, dx=shake * math.sin(t * 95))
            return im, dict(fx, warm=False), False
        off = t >= T_ONE_OUT
        z = lerp(2.5, 0.96, seg(t, T_LOOK, T_SEEN)) if not off else lerp(1.0, 1.55, seg(t, T_ONE_OUT, T_BLACK, lambda q: q))
        if off:
            v = 0.92 * seg(t, T_ONE_OUT + 0.15, T_ONE_OUT + 0.8)
            scr = glass(v)
            bg = Image.fromarray((np.asarray(bg, np.float32) * lerp(1, 0.45, seg(t, T_ONE_OUT, T_ONE_OUT + 0.3))).astype(np.uint8))
        else:
            scr = props.screen(t, "call", sec=call_secs(t), level=lv)
        dy = lerp(290, 0, seg(t, T_LOOK, T_SEEN)) if not off else 110 * (z - 1)
        im = its_phone(bg, t, scr, scale=z, dy=dy, rot=lerp(-2, -5, seg(t, T_LOOK, T_SEEN)), glow=0.85 if not off else 0.6)
        if off and t < T_ONE_OUT + 0.1:
            im = glitch(im, 0.5, frame)
        fx["fade"] = seg(t, T_BLACK - 0.06, T_BLACK)
        return im, dict(fx, warm=False), False
    if t < T_END:
        return black(fx)
    im = ending(t, frame)
    if t >= T.DURATION - 0.6:
        fx["fade"] = seg(t, T.DURATION - 0.6, T.DURATION - 0.05)
    return im, dict(fx, bloom=0.5), True


def rattles():
    """You try the handle (picture and sound share these); never on the word."""
    e = Be(4) + 0.02
    return [B(3) + 0.42, e, e + 0.16, e + 0.30]


def out_steps():
    return _walk(T_OUT + 0.2, T_BUZZ - 0.2, 0.62)


def render_frame(f):
    t = f / look.FPS
    im, fx, nocap = frame_image(t, f)
    if fx.get("shake"):
        im = shaken(im, *fx.pop("shake"))
    out = look.finish(im, f, fx)
    if not nocap:
        look.captions(out, t, T.chunk_at(t))
    return out
