"""BACKROOMS: preview B, the classic illustrated style (third person, Lucas).

Flat illustrated shots on a 2x canvas, like ARQUIVO 003: silhouettes, rim light, soft glows, film
finish. The yellow rooms are drawn as a one-point-perspective corridor built from flat quads.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
import tl
from figs import human_side, human_front, foot_print, rot
from look import (W, H, SS, SW, SH, ANTON, INTER, NOTO, Pen, vgrad, light, darken, lerp, seg, smooth, ease_out,
                  ease_in, clamp, mix, mul, font)

T = tl.Timeline("cls")
w, we = T.w, T.we

WALL = (214, 186, 92)
CARPET = (156, 128, 54)
CEIL = (176, 166, 128)
PANEL = (255, 250, 222)
FOG = (34, 27, 10)
LIGHTC = (255, 236, 170)
INKY = (16, 13, 6)
RIM = (255, 214, 120)
COLD = (190, 214, 255)


# ============================================================================ the yellow corridor
class Corr:
    """One-point-perspective corridor. World: x lateral (walls at +-hw), y up from the eye, z forward."""

    def __init__(self, img, vp=(540, 820), f=760, hw=1.0, eye=0.56, top=0.44, camx=0.0, z0=0.0):
        self.img, self.vp, self.f, self.hw, self.eye, self.top, self.camx, self.z0 = img, vp, f, hw, eye, top, camx, z0
        self.p = Pen(img, 1.0)

    def P(self, x, y, z):
        rel = max(0.05, z - self.z0)
        return (self.vp[0] + self.f * (x - self.camx) / rel, self.vp[1] - self.f * y / rel)

    def quad(self, pts, col):
        self.p.poly([self.P(*q) for q in pts], col)

    def ground(self, z):
        """Screen y of the floor and the scale (px per world unit) at depth z."""
        rel = max(0.05, z - self.z0)
        return self.vp[1] + self.f * self.eye / rel, self.f / rel


def shade(col, L, rel, fogk=0.075):
    fg = math.exp(-rel * fogk)
    c = mul(col, clamp(L, 0, 1.25))
    return mix(FOG, c, fg)


def corridor(img, z0=0.0, lights=lambda k: 1.0, opens=None, end=None, door_right=None, dark_left=None,
             vp=(540, 820), f=760, camx=0.0, zmax=34, amb=0.08, t=0.0, damp=True):
    """Draws the corridor; returns the Corr (for placing figures). lights(k) is the intensity of the panel at z=k+0.5
    (k even). opens: {k: 'L'|'R'|'LR'} side openings. end: z of a closing wall. door_right / dark_left: segment k."""
    c = Corr(img, vp, f, camx=camx, z0=z0)
    hw, ey, tp = c.hw, c.eye, c.top
    opens = opens or {}
    vgrad(img, 0, H, [(0, mul(FOG, 0.6)), (0.5, FOG), (1, mul(FOG, 0.6))])
    k_lo = int(math.floor(z0 + 0.35))
    k_hi = int(math.ceil(z0 + zmax)) if end is None else int(math.ceil(end)) - 1
    lpos = [k for k in range(k_lo - 6, k_hi + 6) if k % 2 == 0]
    LI = {k: lights(k) for k in lpos}

    def Lz(z):
        s = amb
        for k in lpos:
            s += LI[k] * 0.62 / (1 + ((z - (k + 0.5)) / 1.25) ** 2)
        return s

    if end is not None:
        rel = end - z0
        if rel > 0.35:
            L = Lz(end - 0.2)
            c.quad([(-hw, -ey, end), (hw, -ey, end), (hw, tp, end), (-hw, tp, end)], shade(mul(WALL, 0.92), L, rel))
            for j in range(-3, 4):
                x = j * 0.28
                c.p.line([c.P(x, -ey, end), c.P(x, tp, end)], shade(mul(WALL, 0.84), L, rel), max(1, 3 / rel), caps=False)
    for k in range(k_hi, k_lo - 1, -1):
        za, zb = max(k, z0 + 0.35), k + 1
        if zb <= za:
            continue
        rel = (za + zb) / 2 - z0
        L = Lz((za + zb) / 2)
        Lf, Lc = L, L * 0.85
        op = opens.get(k, "")
        # floor, ceiling
        c.quad([(-hw, -ey, za), (hw, -ey, za), (hw, -ey, zb), (-hw, -ey, zb)], shade(CARPET, Lf, rel))
        c.quad([(-hw, tp, za), (hw, tp, za), (hw, tp, zb), (-hw, tp, zb)], shade(CEIL, Lc, rel))
        gl = shade(mul(CEIL, 0.72), Lc, rel)
        lw = max(1, 3 / rel)
        c.p.line([c.P(-hw, tp, zb), c.P(hw, tp, zb)], gl, lw, caps=False)
        for x in (-0.34, 0.34):
            c.p.line([c.P(x, tp, za), c.P(x, tp, zb)], gl, lw, caps=False)
        if damp and (k * 37) % 5 == 1:
            cx_, cz_ = ((k * 13) % 7 - 3) * 0.18, k + 0.5
            pts = [c.P(cx_ + 0.2 * math.cos(a), -ey, cz_ + 0.14 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)]
            c.p.poly(pts, shade(mul(CARPET, 0.94), Lf, rel))
        # walls
        for sd, tag in ((-1, "L"), (1, "R")):
            x = sd * hw
            if tag in op or (tag == "L" and dark_left == k):
                deep = (4, 3, 1) if (tag == "L" and dark_left == k) else shade(mul(WALL, 0.55), L * 0.5, rel + 2)
                c.quad([(x, -ey, za), (x, tp, za), (x, tp, zb), (x, -ey, zb)], deep)
                if not (tag == "L" and dark_left == k):
                    # far wall of the side passage
                    c.quad([(x + sd * 1.0, -ey, za + 0.15), (x + sd * 1.0, tp, za + 0.15), (x + sd * 1.0, tp, zb - 0.15),
                            (x + sd * 1.0, -ey, zb - 0.15)], shade(mul(WALL, 0.7), L * 0.6, rel + 1))
                    c.quad([(x, -ey, za), (x + sd * 1.0, -ey, za + 0.15), (x + sd * 1.0, -ey, zb - 0.15), (x, -ey, zb)],
                           shade(mul(CARPET, 0.7), L * 0.6, rel + 1))
                # the near jamb
                c.quad([(x, -ey, za), (x + sd * 0.12, -ey, za), (x + sd * 0.12, tp, za), (x, tp, za)],
                       shade(mul(WALL, 0.78), L, rel))
                continue
            c.quad([(x, -ey, za), (x, tp, za), (x, tp, zb), (x, -ey, zb)], shade(mul(WALL, 0.95 if sd < 0 else 0.88), L, rel))
            sc = shade(mul(WALL, 0.8), L, rel)
            for j in range(4):
                z = za + (zb - za) * j / 4
                c.p.line([c.P(x, -ey + 0.07, z), c.P(x, tp, z)], sc, max(1, 2.4 / rel), caps=False)
            c.quad([(x, -ey, za), (x, -ey + 0.07, za), (x, -ey + 0.07, zb), (x, -ey, zb)], shade(mul(WALL, 0.6), L, rel))
            if tag == "R" and door_right == k:
                d0, d1 = k + 0.2, k + 0.8
                c.quad([(x, -ey, d0 - 0.06), (x, -ey + 0.86, d0 - 0.06), (x, -ey + 0.86, d1 + 0.06), (x, -ey, d1 + 0.06)],
                       shade((120, 96, 56), L, rel))
                c.quad([(x, -ey, d0), (x, -ey + 0.8, d0), (x, -ey + 0.8, d1), (x, -ey, d1)], shade((78, 60, 38), L, rel))
                kx, ky = c.P(x, -ey + 0.4, d0 + 0.08)
                c.p.circle(kx, ky, max(2, 10 / rel), fill=shade((200, 180, 120), L, rel))
        # ceiling panel
        if k % 2 == 0:
            I = LI.get(k, 0.0)
            pz0, pz1 = k + 0.32, k + 0.68
            if pz1 > z0 + 0.35:
                pz0 = max(pz0, z0 + 0.35)
                col = mix(shade(mul(CEIL, 0.6), Lc, rel), PANEL, clamp(I))
                c.quad([(-0.27, tp, pz0), (0.27, tp, pz0), (0.27, tp, pz1), (-0.27, tp, pz1)], col)
    # glows on top
    for k in lpos:
        I = LI[k]
        rel = k + 0.5 - z0
        if I > 0.05 and 0.6 < rel < (end - z0 if end is not None else zmax):
            x, y = c.P(0, tp, k + 0.5)
            light(img, x, y, 260 / rel + 30, LIGHTC, 0.28 * I * math.exp(-rel * 0.06))
            gx, gy = c.P(0, -ey, k + 0.5)
            light(img, gx, gy, 300 / rel + 20, LIGHTC, 0.12 * I * math.exp(-rel * 0.06), sy=0.35)
    return c


def flicker(t, seed, rate=0.08):
    r = random.Random(int(t * 15) * 31 + seed)
    return 0.25 if r.random() < rate else 1.0


# ============================================================================ figures
def entity(p, x, gy, s, t=0.0, run=0.0, col=INKY, lean=0.0):
    """The thing: very tall and thin, too-long arms. s=1 -> 940 px tall."""
    X = lambda u: x + (u + lean * (-(gy - 0) * 0) ) * s  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    sh = lean * 140
    ph = t * 9
    for sd in (-1, 1):
        sw = math.sin(ph + (0 if sd < 0 else math.pi)) * 90 * run
        p.taper([(X(sd * 18 + sh * 0.4), Y(-390)), (X(sd * 26 + sw * 0.5 + sh * 0.2), Y(-200)), (X(sd * 20 + sw), Y(-4))],
                26 * s, 14 * s, col)
    p.poly([(X(-40 + sh * 0.5), Y(-380)), (X(40 + sh * 0.5), Y(-380)), (X(34 + sh), Y(-640)), (X(-34 + sh), Y(-640))], col)
    p.ellipse(X(sh), Y(-650), 62 * s, 46 * s, fill=col)
    p.ellipse(X(sh * 1.15), Y(-750), 34 * s, 52 * s, fill=col)
    for sd in (-1, 1):
        sw = math.sin(ph + (math.pi if sd < 0 else 0)) * 120 * run
        p.taper([(X(sd * 50 + sh), Y(-660)), (X(sd * 82 + sh * 0.7 + sw * 0.4), Y(-420)), (X(sd * 70 + sh * 0.4 + sw), Y(-150))],
                22 * s, 10 * s, col)
        for kf in range(4):
            p.line([(X(sd * 70 + sh * 0.4 + sw), Y(-150)), (X(sd * (60 + kf * 8) + sh * 0.4 + sw), Y(-80 + kf * 4))], col, 5 * s)


def entity_eyes(img, p, x, gy, s, k=1.0, lean=0.0):
    if k <= 0:
        return
    sh = lean * 140 * 1.15
    for sd in (-1, 1):
        ex, ey = p.P(x + (sd * 14 + sh) * s, gy - 760 * s)
        light(img, ex / SS, ey / SS, 40 * s + 6, (255, 250, 220), 0.4 * k)
        p.circle(x + (sd * 14 + sh) * s, gy - 760 * s, max(1.2, 6 * s), fill=mix(INKY, (255, 252, 230), k))


def lucas_back(p, x, gy, s, col=INKY, rim=None, breath=0.0, t=0.0, head=0.0):
    """Lucas from behind (front silhouette, no face), work cap. 420*s px tall."""
    bob = math.sin(t * 2.4) * 3 * breath * s
    if rim:
        human_front(p, x - 4 * s, gy + bob, s, col=rim)
        p.ellipse(x - 4 * s + head * 8 * s, gy - 418 * s + bob, 30 * s, 12 * s, fill=rim)
    human_front(p, x, gy + bob, s, col=col)
    p.ellipse(x + head * 8 * s, gy - 414 * s + bob, 28 * s, 12 * s, fill=col)      # cap


def lucas_run_front(p, x, gy, s, t, col=INKY, rim=None):
    """Running toward camera."""
    ph = t * 12
    X = lambda u: x + u * s  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    bob = abs(math.sin(ph)) * -16
    for c, dx in ((rim, -5), (col, 0)) if rim else ((col, 0),):
        for sd in (-1, 1):
            lift = max(0, math.sin(ph + (0 if sd < 0 else math.pi)))
            p.taper([(X(sd * 18 + dx), Y(-200 + bob)), (X(sd * 26 + dx), Y(-110 + bob - 30 * lift)),
                     (X(sd * 20 + dx), Y(-10 - 70 * lift + bob * 0.3))], 32 * s, 22 * s, c)
        p.poly([(X(-40 + dx), Y(-205 + bob)), (X(40 + dx), Y(-205 + bob)), (X(46 + dx), Y(-335 + bob)), (X(-46 + dx), Y(-335 + bob))], c)
        for sd in (-1, 1):
            sw = math.sin(ph + (math.pi if sd < 0 else 0))
            p.taper([(X(sd * 44 + dx), Y(-325 + bob)), (X(sd * 66 + dx), Y(-260 + bob - 30 * sw)), (X(sd * 40 + dx), Y(-215 + bob - 70 * sw))],
                    22 * s, 15 * s, c)
        p.taper([(X(dx), Y(-340 + bob)), (X(dx), Y(-370 + bob))], 22 * s, 20 * s, c)
        p.ellipse(X(dx), Y(-392 + bob), 24 * s, 30 * s, fill=c)
        p.ellipse(X(dx), Y(-416 + bob), 28 * s, 12 * s, fill=c)


# ============================================================================ shots
def s_clock(img, t):
    """02:40, stockroom."""
    vgrad(img, 0, H, [(0, (6, 8, 14)), (1, (2, 3, 6))])
    p = Pen(img, 1.0)
    k = seg(t, 0.2, 0.8)
    light(img, 540, 900, 520, (255, 60, 40), 0.18 * k)
    p.rect(250, 780, 830, 1020, fill=(10, 8, 8), r=26, outline=(40, 30, 30), width=4)
    on = (255, 70, 50) if int(t * 2) % 2 or t < 1.5 else (255, 70, 50)
    colon = on if int(t * 1.6) % 2 == 0 else (60, 16, 12)
    p.text("02", 420, 902, 170, mix((40, 10, 8), on, k), path=ANTON)
    p.text(":", 540, 894, 170, mix((40, 10, 8), colon, k), path=ANTON)
    p.text("40", 660, 902, 170, mix((40, 10, 8), on, k), path=ANTON)
    p.text("ESTOQUE · SUPERMERCADO", 540, 1100, 34, mix((0, 0, 0), (150, 160, 180), k), path=ANTON, spacing=8)
    return {}


def stock_bg(img, p, t, cam=0.0):
    vgrad(img, 0, H, [(0, (30, 36, 48)), (0.6, (58, 64, 78)), (0.61, (66, 72, 86)), (1, (26, 28, 36))])
    gy = 1260
    # shelving racks in silhouette, two depths
    for depth, colr, sc, off in ((1, (40, 44, 56), 0.7, 0.3), (0, (16, 18, 24), 1.0, 1.0)):
        y0 = gy - 760 * sc - (60 if depth else 0)
        for i in range(-1, 6):
            x = i * 420 * sc - cam * off % (420 * sc)
            p.rect(x, y0, x + 18 * sc, gy - (50 if depth else 0), fill=colr)
            p.rect(x + 380 * sc, y0, x + 398 * sc, gy - (50 if depth else 0), fill=colr)
            for sh in range(4):
                yy = y0 + 40 * sc + sh * 190 * sc
                p.rect(x, yy, x + 398 * sc, yy + 14 * sc, fill=colr)
                rnd = random.Random(i * 10 + sh + depth * 100)
                bx = x + 24 * sc
                while bx < x + 370 * sc:
                    bw, bh = rnd.uniform(50, 110) * sc, rnd.uniform(60, 150) * sc
                    p.rect(bx, yy - bh, bx + bw, yy, fill=mix(colr, (60, 54, 44), 0.25 if depth else 0.12))
                    bx += bw + rnd.uniform(4, 16) * sc
    # fluorescent tubes
    for x in (180, 720):
        p.rect(x - 140, 300, x + 140, 316, fill=(230, 240, 255))
        light(img, x, 330, 420, COLD, 0.2)
    p.rect(0, gy, W, H, fill=(40, 44, 54))
    light(img, 540, gy + 40, 700, COLD, 0.18, sy=0.3)
    return gy


def s_stock(img, t):
    """Lucas closing the stockroom alone; leans on the back wall; the wall gives way."""
    p = Pen(img, 1.0)
    t_lean, t_give = w(13), w(23) - 0.15
    if t < t_lean:
        cam = (t - w(5)) * 30
        gy = stock_bg(img, p, t, cam)
        x = lerp(200, 520, seg(t, w(5), t_lean, lambda u: u))
        human_side(p, x - 4, gy, 1.25, f=1, col=(150, 170, 210), walk=1.0, t=t * 1.3, hair=True)
        human_side(p, x, gy, 1.25, f=1, col=(6, 7, 10), walk=1.0, t=t * 1.3, hair=True)
        return {}
    # frontal: Lucas against a concrete wall
    vgrad(img, 0, H, [(0, (40, 44, 52)), (1, (22, 24, 30))])
    for i in range(0, 14):
        y = 160 + i * 130
        p.line([(0, y), (W, y)], (30, 33, 40), 3, caps=False)
        for j in range(5):
            x = (j * 260 + (130 if i % 2 else 0)) % (W + 260) - 60
            p.line([(x, y), (x, y + 130)], (30, 33, 40), 3, caps=False)
    light(img, 540, 200, 700, COLD, 0.16)
    gy = 1520
    p.rect(0, gy, W, H, fill=(16, 18, 22))
    give = seg(t, t_give, t_give + 0.5)
    fall = seg(t, t_give + 0.25, t_give + 1.1, ease_in)
    if give > 0:
        # the wall turns to yellow light behind him: a rectangle that is not concrete anymore
        r = random.Random(int(t * 30))
        ww = lerp(60, 760, give)
        hh = lerp(200, 1300, give)
        gx0, gy0 = 540 - ww / 2, gy - hh
        p.rect(gx0, gy0, gx0 + ww, gy, fill=mix((40, 44, 52), WALL, give))
        for _ in range(int(12 * give)):
            yy = r.uniform(gy0, gy)
            p.rect(gx0 + r.uniform(-60, 60), yy, gx0 + ww + r.uniform(-60, 60), yy + r.uniform(4, 30), fill=mix(WALL, (255, 244, 190), r.random()))
        light(img, 540, gy - hh / 2, 700, LIGHTC, 0.5 * give)
    s = 1.9 * (1 - 0.55 * fall)
    sl = seg(t, t_lean, t_lean + 0.8)
    lucas_back(p, 540, lerp(gy + 10, gy - 300, fall), s, col=(8, 9, 12), rim=(60, 66, 80) if give == 0 else RIM, t=t)
    fx = {}
    if t_give <= t < t_give + 1.2:
        fx["shake"] = (5 * math.sin(t * 60) * (1 - fall), 3 * math.cos(t * 47) * (1 - fall))
        fx["glitch"] = give
    if t > t_give + 0.95:
        fx["flash"] = 0.9 * (1 - seg(t, t_give + 0.95, t_give + 1.25)) if t < t_give + 1.25 else 0
    return fx


def s_black(img, t):
    return {"blackout": True}


_CARPET = {}


def carpet_tex():
    if "c" not in _CARPET:
        r = np.random.default_rng(3)
        n = r.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
        im = Image.fromarray(np.clip(128 + n * 30, 0, 255).astype(np.uint8)).resize((SW, SH), Image.BICUBIC)
        a = np.asarray(im, np.float32) / 255.0
        base = np.array(CARPET, np.float32)
        rgb = base[None, None] * (0.85 + 0.3 * a[..., None])
        # damp blotches
        bl = Image.new("L", (W // 2, H // 2), 0)
        d = ImageDraw.Draw(bl)
        rr = random.Random(5)
        for _ in range(9):
            x, y, rx, ry = rr.uniform(0, W / 2), rr.uniform(0, H / 2), rr.uniform(40, 140), rr.uniform(30, 100)
            d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=int(rr.uniform(60, 120)))
        bl = np.asarray(bl.filter(ImageFilter.GaussianBlur(24)).resize((SW, SH), Image.BILINEAR), np.float32)[..., None] / 255.0
        rgb = rgb * (1 - 0.35 * bl)
        _CARPET["c"] = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    return _CARPET["c"]


def lying(p, x, y, s, col, t, arm=0.0):
    p.d = ImageDraw.Draw(p.img, "RGBA")
    """Top-down: a person lying on their back, head up."""
    X = lambda u: x + u * s  # noqa: E731
    Y = lambda v: y + v * s  # noqa: E731
    for sd in (-1, 1):
        p.taper([(X(sd * 24), Y(60)), (X(sd * 44), Y(170)), (X(sd * 64), Y(290))], 40 * s, 28 * s, col)
        p.ellipse(X(sd * 66), Y(300), 16 * s, 24 * s, fill=col)
        p.taper([(X(sd * 54), Y(-90)), (X(sd * (96 + 30 * arm)), Y(0 - 40 * arm)), (X(sd * (110 + 40 * arm)), Y(90 - 120 * arm))], 26 * s, 18 * s, col)
    p.rect(X(-56), Y(-110), X(56), Y(70), fill=col, r=30 * s)
    p.ellipse(X(0), Y(-150), 34 * s, 40 * s, fill=col)


def s_carpet(img, t):
    """From above: Lucas on the damp yellow carpet; the camera rises."""
    t0 = T.segs[2]["t"]
    u = seg(t, t0 - 0.2, w(30), lambda q: q)
    zoom = lerp(1.35, 1.0, ease_out(u))
    tex = carpet_tex()
    if zoom != 1.0:
        tw, th = int(SW * zoom), int(SH * zoom)
        tx = tex.resize((tw, th), Image.BILINEAR).crop(((tw - SW) // 2, (th - SH) // 2, (tw - SW) // 2 + SW, (th - SH) // 2 + SH))
    else:
        tx = tex
    img.paste(tx, (0, 0))
    p = Pen(img, zoom, 540, 960)
    # shadow + body
    lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    pl = Pen(lay, zoom, 540, 960)
    lying(pl, 540, 960, 1.5, (20, 22, 30, 255), t, arm=0.15 * seg(t, w(28), w(29)))
    pl.ellipse(540, 960 - 150 * 1.5, 30 * 1.5, 36 * 1.5, fill=(150, 120, 90, 255))     # face up
    pl.ellipse(540, 960 - 168 * 1.5, 32 * 1.5, 22 * 1.5, fill=(20, 22, 30, 255))       # hair
    lay = lay.rotate(-28, resample=Image.BICUBIC, center=(540 * SS, 960 * SS))
    sha = lay.getchannel("A").filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.6))
    img.paste((40, 30, 8), (int(26 * SS), int(30 * SS)), sha)
    img.paste(lay, (0, 0), lay)
    # face highlight (top light): eyes open
    light(img, 540, 960 - 225 * zoom, 260 * zoom, LIGHTC, 0.12)
    light(img, 540, 300, 700, LIGHTC, 0.25 * flicker(t, 1, 0.05))
    return {}


def s_lamp(img, t):
    """Close: the fluorescent panel humming, flickering. Then: no window, no door."""
    vgrad(img, 0, H, [(0, (150, 142, 112)), (1, (110, 102, 76))])
    p = Pen(img, 1.0 + 0.04 * seg(t, w(30), w(42), lambda u: u))
    for i in range(-2, 8):
        p.line([(i * 300 - 60, 0), (i * 300 - 60, H)], (90, 84, 62), 6, caps=False)
        p.line([(0, i * 300 + 60), (W, i * 300 + 60)], (90, 84, 62), 6, caps=False)
    fl = 1.0
    if w(35) <= t < w(41):
        fl = flicker(t, 7, 0.18)
    p.rect(180, 660, 900, 1260, fill=(70, 66, 50))
    p.rect(200, 680, 880, 1240, fill=mix((120, 116, 96), PANEL, fl))
    for x in (380, 540, 700):
        p.line([(x, 680), (x, 1240)], mix((100, 96, 80), (230, 226, 200), fl), 4, caps=False)
    light(img, 540, 960, 760, LIGHTC, 0.45 * fl)
    # buzz: a dead fly in the diffuser
    p.ellipse(612, 1120, 10, 6, fill=(40, 36, 24))
    return {"bloom": 1.0}


def s_corr_wide(img, t):
    """Only corridors, all the same, as far as the eye can see. Lucas tiny, from behind."""
    z0 = lerp(0.0, 1.6, seg(t, w(42) - 0.3, w(55), lambda u: u))
    opens = {3: "L", 6: "R", 9: "L", 11: "R", 14: "L", 17: "LR", 21: "R", 24: "L", 28: "R"}
    c = corridor(img, z0, lights=lambda k: flicker(t, k, 0.02), opens=opens, t=t)
    gy, sc = c.ground(z0 + 3.4)
    lucas_back(c.p, 540, gy, sc * 0.68 / 420, col=(14, 12, 8), rim=mul(RIM, 0.7), t=t)
    return {"warm": True}


def forum_card(img, t, t0):
    """A generic anonymous-forum post (2019): a photo of a yellow room and a warning."""
    p = Pen(img, 1.0)
    k = seg(t, t0, t0 + 0.4, ease_out)
    y = lerp(1000, 0, k)
    p.rect(70, 300 + y, 1010, 1330 + y, fill=(22, 22, 26), r=24, outline=(60, 60, 70), width=3)
    p.text("FÓRUM ANÔNIMO", 120, 360 + y, 34, (200, 200, 210), path=ANTON, anchor="lm", spacing=4)
    p.text("2019", 960, 360 + y, 34, (140, 140, 150), path=ANTON, anchor="rm")
    p.line([(100, 400 + y), (980, 400 + y)], (60, 60, 70), 3, caps=False)
    p.circle(140, 460 + y, 28, fill=(70, 70, 80))
    p.text("Anônimo", 190, 448 + y, 36, (230, 230, 236), path=INTER, anchor="lm")
    p.text("postou uma foto", 190, 488 + y, 28, (150, 150, 160), path=INTER, anchor="lm")
    # the photo: a yellow room, drawn small and grainy
    if "photo" not in _CARPET:
        ph = Image.new("RGB", (SW, SH))
        corridor(ph, 0.4, opens={2: "L", 4: "R", 7: "L"}, f=900, vp=(600, 900))
        ph = ph.crop((0, int(SH * 0.25), SW, int(SH * 0.25) + int(SW * 0.62))).resize((int(860 * SS), int(520 * SS)), Image.LANCZOS)
        _CARPET["photo"] = ph
    img.paste(_CARPET["photo"], (int(110 * SS), int((540 + y) * SS)))
    lines = [("“se você sair da realidade", w(70)), ("no lugar errado...”", w(75))]
    for i, (s, ts) in enumerate(lines):
        kk = seg(t, ts - 0.1, ts + 0.3)
        if kk > 0:
            p.text(s, 120, 1140 + i * 60 + y, 46, mix((22, 22, 26), (240, 240, 244), kk), path=INTER, anchor="lm")


def s_legend(img, t):
    """2019: a photo on an anonymous forum. Then the name."""
    tb = w(81) - 0.05
    if t < tb:
        z0 = 2.0 + 0.3 * seg(t, w(55), tb, lambda u: u)
        corridor(img, z0, opens={3: "L", 6: "R", 9: "L"}, t=t)
        darken(img, 0.62)
        if t >= w(57) - 0.3:
            forum_card(img, t, w(57) - 0.3)
        else:
            p = Pen(img, 1.0)
            k = seg(t, w(55), w(56) + 0.2)
            p.text("2019", 540, 900, 260, mix((0, 0, 0), (255, 236, 170), k), path=ANTON)
        return {"warm": True}
    z0 = 2.3 + 0.5 * seg(t, tb, w(101), lambda u: u)
    corridor(img, z0, opens={5: "L", 8: "R", 11: "L"}, t=t)
    p = Pen(img, 1.0)
    kk = seg(t, tb, tb + 0.25) * (1 - seg(t, tb + 2.2, tb + 2.7))
    jit = 8 if random.Random(int(t * 30)).random() < 0.2 else 0
    if kk > 0:
        darken(img, 0.45 * kk)
        p.text("BACKROOMS", 540 + jit, 640, 150, mix((60, 50, 20), (255, 248, 220), kk), path=ANTON, spacing=10)
        p.text("NÍVEL 0", 540, 770, 62, mix((60, 50, 20), (255, 214, 120), kk), path=ANTON, spacing=14)
    # "something walking near you": far, a head and long fingers around the corner
    tp = w(88)
    if tp <= t < w(100) + 0.6:
        c = Corr(img, z0=z0)
        k2 = seg(t, tp, tp + 1.2) * (1 - seg(t, w(100) + 0.1, w(100) + 0.5))
        gy, sc = c.ground(5.75)
        xr, _ = c.P(-1.0, 0, 5.75)
        s = sc * 0.97 / 940
        x = xr + lerp(-60 * s * 4, 30 * s * 4, k2) * 0 - (1 - k2) * 80 * s
        entity(c.p, xr + 30 * s - (1 - k2) * 160 * s, gy, s, t=t, lean=0.3 * k2, col=(20, 16, 6))
        entity_eyes(img, c.p, xr + 30 * s - (1 - k2) * 160 * s, gy, s, k2, lean=0.3 * k2)
        # re-draw the near jamb of that opening so it hides behind the corner
        c.quad([(-1.0, -c.eye, 5.0), (-0.88, -c.eye, 5.0), (-0.88, c.top, 5.0), (-1.0, c.top, 5.0)], mul(WALL, 0.5))
    if w(94) <= t:
        # Lucas in the foreground, turning his head
        gy = 1920 + 10
        human_side(p, 800, gy, 2.7, f=-1, col=(12, 10, 6), head_tilt=-8 * seg(t, w(94), w(95)))
    return {"warm": True}


def s_hours(img, t):
    """Walking for hours: side-scrolling past identical walls."""
    t0, t1 = w(101) - 0.4, w(106)
    n = min(2, int((t - t0) / ((t1 - t0) / 3)))
    p = Pen(img, 1.0)
    vgrad(img, 0, H, [(0, (190, 180, 140)), (0.24, (176, 166, 128)), (0.25, WALL), (0.72, mul(WALL, 0.9)), (0.73, CARPET), (1, mul(CARPET, 0.7))])
    cam = (t - t0) * 260 + n * 700
    for i in range(-1, 8):
        x = i * 300 - cam % 300
        p.line([(x, 480), (x, 1400)], mul(WALL, 0.82), 4, caps=False)
    for i in range(-1, 4):
        x = i * 900 - (cam * 1.0) % 900 + 200
        p.rect(x, 700, x + 300, 1400, fill=mul(WALL, 0.45))
        p.rect(x + 20, 720, x + 280, 1400, fill=mul(FOG, 1.4))
    for i in range(-1, 6):
        x = i * 400 - cam % 400 + 100
        p.rect(x, 470, x + 220, 492, fill=PANEL)
        light(img, x + 110, 500, 300, LIGHTC, 0.22)
    p.rect(0, 1390, W, 1404, fill=mul(WALL, 0.55))
    human_side(p, 540, 1400, 1.5, f=1, col=(14, 12, 8), walk=1.0, t=t * 1.2)
    lab = ["+3 HORAS", "+7 HORAS", "+12 HORAS"][n]
    p.text(lab, 540, 330, 80, (255, 240, 200), path=ANTON, spacing=4, stroke=4, stroke_fill=(0, 0, 0))
    fx = {"warm": True}
    if ((t - t0) % ((t1 - t0) / 3)) < 0.07:
        fx["flash"] = 0.25
    return fx


def s_prints(img, t):
    """Wet bare footprints in the carpet, going the same way he goes."""
    t0 = w(106) - 0.3
    tex = carpet_tex()
    scroll = (t - t0) * 120
    off = int(scroll * SS) % SH
    img.paste(tex, (0, off - SH))
    img.paste(tex, (0, off))
    p = Pen(img, 1.0)
    wet, rim = (92, 74, 30), (120, 98, 42)
    for i in range(-2, 12):
        y = 1900 - i * 230 + scroll % 460 - 460
        m = 1 if i % 2 else -1
        x = 540 + m * 70
        kk = clamp((y + 100) / 400)
        foot_print(p, x, y, 3.2, -90, wet, rim, m=-m)
    # Lucas's sneakers enter at the bottom
    ks = seg(t, w(113), w(115))
    for sd, ph in ((-1, 0.0), (1, math.pi)):
        stp = math.sin(t * 5 + ph)
        x = 540 + sd * 250
        y = 1900 - 300 * ks + 60 * stp - (1 - ks) * -300
        p.ellipse(x, y, 58, 128, fill=(200, 200, 206))
        p.ellipse(x, y - 4, 50, 118, fill=(26, 26, 34))
        for j in range(4):
            p.line([(x - 22, y + 10 + j * 22), (x + 22, y + 10 + j * 22)], (170, 170, 180), 5)
    light(img, 540, 400, 800, LIGHTC, 0.2)
    return {"warm": True}


def off_time(k, t_a, t_b, kmax):
    """Lights behind die farthest first."""
    return lerp(t_a, t_b, 1 - clamp(k / kmax))


def s_back(img, t):
    """Behind him the lights go out, one by one. Something starts to run."""
    ta, tb = w(122), w(129) + 0.6
    def L(k):
        if k <= 2:
            return flicker(t, k, 0.03)
        to = lerp(ta, tb, 1 - clamp((k - 4) / 10))
        if t >= to:
            return 0.0
        if to - 0.15 < t:
            return 0.3
        return flicker(t, k, 0.03)
    c = corridor(img, 0.0, lights=L, opens={4: "L", 7: "R", 10: "L"}, t=t)
    # the thing: comes into the last light
    te = w(131) - 0.2
    if t >= te:
        run = seg(t, w(133), w(135))
        z = lerp(2.3, 1.1, seg(t, w(133) + 0.1, T.segs[6]["t"] - 1.2, ease_in))
        gy, sc = c.ground(z)
        s = sc * 0.97 / 940
        a = seg(t, te, te + 0.6)
        entity(c.p, 470, gy, s, t=t, run=run, col=mix(mul(FOG, 0.6), INKY, a), lean=0.18 * run)
        entity_eyes(img, c.p, 470, gy, s, a, lean=0.18 * run)
    # Lucas over the shoulder (foreground right)
    lucas_back(c.p, 930, 2260, 3.2, col=(10, 8, 4), rim=mul(RIM, 0.5), t=t, breath=1.0, head=-1)
    fx = {"warm": True}
    for k in range(4, 15, 2):
        to = lerp(ta, tb, 1 - clamp((k - 4) / 10))
        if to <= t < to + 0.06:
            fx["shake"] = (0, 2)
    return fx


def s_run(img, t):
    """He runs at us; the dark eats the corridor behind him."""
    t0 = T.segs[6]["t"] - 1.2
    z0 = 2.0 - (t - t0) * 2.4
    td = t0 + 0.2
    D = 6.5 - (t - t0) * 2.0
    def L(k):
        return 0.0 if (k + 0.5 - z0) > D else flicker(t, k, 0.06)
    c = corridor(img, z0, lights=L, opens={1: "L", -3: "R", -6: "L"}, t=t)
    gy, sc = c.ground(z0 + 1.6)
    lucas_run_front(c.p, 540, gy, sc * 0.68 / 420, t, col=(12, 10, 6), rim=mul(RIM, 0.6))
    return {"warm": True, "shake": (3 * math.sin(t * 31), 3 * math.cos(t * 27))}


def junction(img, t, pan=0.0, lucas=True):
    vx = 540 + pan
    c = corridor(img, 1.6, lights=lambda k: 0.0 if k >= 4 else flicker(t, k, 0.05),
                 end=5.0, dark_left=4, door_right=4, opens={}, vp=(vx, 820), t=t)
    # light above the door
    x, y = c.P(1.0, c.top - 0.05, 4.5)
    light(img, x - 20, y + 40, 260, LIGHTC, 0.4 * flicker(t, 99, 0.12))
    if lucas:
        lucas_back(c.p, 540 + pan * 0.4, 2060, 2.2, col=(12, 10, 6), rim=mul(RIM, 0.5), t=t, breath=1.6)
    return c


def s_junction(img, t):
    junction(img, t, 0.0)
    return {"warm": True}


def s_dark(img, t):
    """To the left: a corridor with no light at all."""
    z0 = -0.3 + 0.5 * seg(t, w(140) - 0.2, w(148), lambda u: u)
    corridor(img, z0, lights=lambda k: 0.55 * flicker(t, 5, 0.1) if k == 0 else 0.0, opens={3: "L", 6: "R"}, amb=0.0, t=t)
    p = Pen(img, 1.0)
    lucas_back(p, 140, 2100, 2.6, col=(10, 8, 4), rim=mul(RIM, 0.4), t=t, breath=1.6, head=-1)
    return {"warm": True}


def s_door(img, t):
    """The door. Someone behind it calls his name."""
    p = Pen(img, 1.0 + 0.07 * seg(t, w(148), T.door(6) + 0.8, lambda u: u))
    vgrad(img, 0, H, [(0, mul(WALL, 0.7)), (0.8, mul(WALL, 0.55)), (0.81, mul(CARPET, 0.6)), (1, mul(CARPET, 0.35))])
    for i in range(-1, 9):
        p.line([(i * 140, 0), (i * 140, 1540)], mul(WALL, 0.48), 4, caps=False)
    shk = 0.0
    if T.door(0) <= t < T.door(6) + 0.4:
        shk = 6 * math.sin(t * 50)
    p.rect(250, 420, 830, 1560, fill=(120, 96, 56))
    p.rect(290 + shk, 460, 790 + shk, 1544, fill=(76, 58, 36))
    for y0 in (520, 1040):
        p.rect(340 + shk, y0, 740 + shk, y0 + 440, outline=(60, 44, 26), width=6)
    knob_y = 1000 + (4 * math.sin(t * 70) if shk else 0)
    p.circle(730 + shk, knob_y, 22, fill=(210, 190, 130))
    # light under the door
    fl = flicker(t, 3, 0.15) if t >= T.door(0) - 0.4 else 1.0
    p.rect(290, 1540, 790, 1552, fill=mix((40, 30, 10), (255, 240, 200), fl))
    light(img, 540, 1560, 420, LIGHTC, 0.4 * fl, sy=0.25)
    light(img, 540, 300, 500, LIGHTC, 0.25 * flicker(t, 4, 0.08))
    fx = {"warm": True}
    if shk:
        fx["shake"] = (2 * math.sin(t * 40), 1)
    return fx


# ---- the choice card (drawn panes)
def heart(d, cx, cy, r, fill):
    d.ellipse((cx - r, cy - r * 0.8, cx, cy + r * 0.2), fill=fill)
    d.ellipse((cx, cy - r * 0.8, cx + r, cy + r * 0.2), fill=fill)
    d.polygon([(cx - r * 0.97, cy - 0.1 * r), (cx + r * 0.97, cy - 0.1 * r), (cx, cy + r * 1.05)], fill=fill)


def bubble(d, cx, cy, r, fill):
    d.rounded_rectangle((cx - r, cy - r * 0.75, cx + r, cy + r * 0.55), radius=r * 0.4, fill=fill)
    d.polygon([(cx - r * 0.45, cy + r * 0.4), (cx - r * 0.75, cy + r * 1.0), (cx - r * 0.05, cy + r * 0.45)], fill=fill)


_PANE = {}


def panes():
    if not _PANE:
        a = Image.new("RGB", (SW, SH))
        corridor(a, -0.3, lights=lambda k: 0.55 if k == 0 else 0.0, opens={3: "L", 6: "R"}, vp=(540, 900), amb=0.0)
        _PANE["top"] = a.resize((W, H), Image.LANCZOS).crop((0, 420, W, 1360))
        b = Image.new("RGB", (SW, SH))
        s_door(b, w(148) - 0.2)
        _PANE["bot"] = b.resize((W, H), Image.LANCZOS).crop((0, 420, W, 1360))
    return _PANE["top"], _PANE["bot"]


T_CARD = w(164) - 0.3


def card(t):
    top, bot = panes()
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = seg(t, T_CARD, T_CARD + 0.5)
    zt = 1 + 0.03 * seg(t, T_CARD, T.DURATION, lambda u: u)
    for pane, y0 in ((top, 0), (bot, 980)):
        p = pane.resize((int(W * zt), int(940 * zt)), Image.BICUBIC)
        p = p.crop(((p.size[0] - W) // 2, (p.size[1] - 940) // 2, (p.size[0] - W) // 2 + W, (p.size[1] - 940) // 2 + 940))
        im.paste(p, (0, y0))
    im = Image.blend(Image.new("RGB", (W, H)), im, k)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    ka = seg(t, w(166) - 0.1, w(166) + 0.3)
    kb = seg(t, w(172) - 0.1, w(172) + 0.3)
    hot = (255, 70, 90)
    if ka > 0:
        heart(d, 160, 760, 54, mix((0, 0, 0), hot, ka))
        d.text((240, 735), "CURTIU", font=font(ANTON, 92, ss=1), fill=mix((0, 0, 0), (255, 255, 255), ka), anchor="lm",
               stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 822), "LUCAS CORRE PRO ESCURO", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), ka),
               anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    if kb > 0:
        bubble(d, 160, 1130, 54, mix((0, 0, 0), (90, 170, 255), kb))
        d.text((240, 1105), "COMENTE “PORTA”", font=font(ANTON, 84, ss=1), fill=mix((0, 0, 0), (255, 255, 255), kb),
               anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 1190), "ELE ABRE A PORTA", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), kb),
               anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    t3 = T.end_voice + 0.2
    if t >= t3:
        n = 3 - int((t - t3) / 1.0)
        cx, cy = W / 2, 960
        if n >= 1:
            u = ((t - t3) % 1.0)
            r = 78 + 10 * (1 - ease_out(min(1, u * 4)))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(12, 10, 6), outline=(255, 214, 120), width=8)
            d.arc((cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16), -90, -90 + 360 * (1 - u), fill=(255, 70, 90), width=10)
            d.text((cx, cy + 4), str(n), font=font(ANTON, 100, ss=1), fill=(255, 255, 255), anchor="mm")
        else:
            d.rounded_rectangle((cx - 330, cy - 70, cx + 330, cy + 70), radius=30, fill=(12, 10, 6), outline=(255, 214, 120), width=6)
            d.text((cx, cy + 2), "A PARTE 2 É VOCÊ QUEM DECIDE", font=font(ANTON, 50, ss=1), fill=(255, 255, 255), anchor="mm")
    return im


# ============================================================================ timeline of shots
SHOTS = [
    (0.0, s_clock),
    (w(5) - 0.15, s_stock),
    (w(23) + 1.0, s_black),
    (T.segs[2]["t"] - 0.35, s_carpet),
    (w(30) - 0.1, s_lamp),
    (w(42) - 0.3, s_corr_wide),
    (w(55) - 0.4, s_legend),
    (w(101) - 0.4, s_hours),
    (w(106) - 0.3, s_prints),
    (w(120) - 0.3, s_back),
    (T.segs[6]["t"] - 1.2, s_run),
    (w(136) + 0.3, s_junction),
    (w(140) - 0.2, s_dark),
    (w(148) - 0.2, s_door),
]


def shot_at(t):
    cur = SHOTS[0][1]
    for t0, fn in SHOTS:
        if t >= t0:
            cur = fn
    return cur


def glitch(im, k, frame):
    a = np.asarray(im).copy()
    r = np.random.default_rng(frame)
    for _ in range(int(6 + 30 * k)):
        y0 = int(r.integers(0, H - 40))
        hgt = int(r.integers(4, 60))
        sh = int(r.normal(0, 80 * k))
        a[y0:y0 + hgt] = np.roll(a[y0:y0 + hgt], sh, axis=1)
    off = int(12 * k)
    if off:
        a[..., 0] = np.roll(a[..., 0], off, axis=1)
        a[..., 2] = np.roll(a[..., 2], -off, axis=1)
    return Image.fromarray(a)


def render_frame(f):
    t = f / look.FPS
    if t >= T_CARD:
        out = look.finish(card(t), f, {"warm": True, "bloom": 0.5, "fade": seg(t, T.DURATION - 0.35, T.DURATION)})
        return out
    img = Image.new("RGB", (SW, SH), (0, 0, 0))
    fn = shot_at(t)
    fx = fn(img, t) or {}
    im1 = img.resize((W, H), Image.LANCZOS)
    if fx.get("glitch"):
        im1 = glitch(im1, fx["glitch"], f)
    fx.setdefault("warm", fn not in (s_clock, s_stock))
    out = look.finish(im1, f, fx)
    if not fx.get("blackout"):
        look.captions(out, t, T.chunk_at(t))
    return out
