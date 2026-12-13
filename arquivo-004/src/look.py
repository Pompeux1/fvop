"""SKINWALKER — cinematic look: drawing pen, gradients, lights, film finish and karaoke captions.

Native 9:16 1080x1920, drawn on a 2x canvas. No television framing: full-bleed illustrated
shots, moonlight / lamp / sunset lighting, soft bloom, film grain, vignette and a gentle grade.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SS = 2
SW, SH = W * SS, H * SS
FPS = 30
CX, CY = W / 2, H / 2

FONTS_DIR = "/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts"
ANTON = os.path.join(FONTS_DIR, "Anton.ttf")
NOTO = os.path.join(FONTS_DIR, "NotoSans.ttf")
INTER = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"

# palette
NIGHT_TOP = (5, 8, 20)
NIGHT_HZ = (24, 34, 66)
MOON = (214, 226, 255)
MOONLIT = (120, 140, 190)
INK = (4, 5, 10)
LAMP = (255, 176, 96)
EYE = (236, 250, 170)
EYE_HOT = (255, 255, 230)
AMBER = (255, 196, 72)
BLOOD = (200, 40, 40)
WHITE = (244, 246, 250)

_F = {}


def font(path, size, ss=SS, weight=None):
    key = (path, round(size * ss), weight)
    if key not in _F:
        f = ImageFont.truetype(path, int(round(size * ss)))
        if weight is not None:
            try:
                f.set_variation_by_axes([weight, 100])
            except Exception:
                pass
        _F[key] = f
    return _F[key]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def seg(t, t0, t1, fn=smooth):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return fn(clamp((t - t0) / (t1 - t0)))


def mix(c1, c2, k):
    k = clamp(k)
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c1, c2))


def mul(c, k):
    return tuple(int(clamp(v * k, 0, 255)) for v in c)


class Pen:
    """Draws in output-pixel coordinates on the 2x canvas, through a camera (scale about cx, cy + offset)."""

    def __init__(self, img, s=1.0, cx=CX, cy=CY, ox=0.0, oy=0.0, rot=0.0):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.s, self.cx, self.cy, self.ox, self.oy = s, cx, cy, ox, oy

    def P(self, x, y):
        return ((self.cx + (x - self.cx) * self.s + self.ox) * SS, (self.cy + (y - self.cy) * self.s + self.oy) * SS)

    def L(self, v):
        return v * self.s * SS

    def rect(self, x0, y0, x1, y1, fill=None, r=0, outline=None, width=2):
        a, b = self.P(min(x0, x1), min(y0, y1))
        c, e = self.P(max(x0, x1), max(y0, y1))
        if r:
            self.d.rounded_rectangle((a, b, c, e), radius=self.L(r), fill=fill, outline=outline,
                                     width=max(1, int(self.L(width))) if outline else 0)
        else:
            self.d.rectangle((a, b, c, e), fill=fill, outline=outline, width=max(1, int(self.L(width))) if outline else 0)

    def circle(self, x, y, r, fill=None, outline=None, width=2):
        a, b = self.P(x, y)
        rr = self.L(r)
        self.d.ellipse((a - rr, b - rr, a + rr, b + rr), fill=fill, outline=outline,
                       width=max(1, int(self.L(width))) if outline else 0)

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, width=2):
        a, b = self.P(x, y)
        self.d.ellipse((a - self.L(rx), b - self.L(ry), a + self.L(rx), b + self.L(ry)), fill=fill, outline=outline,
                       width=max(1, int(self.L(width))) if outline else 0)

    def poly(self, pts, fill=None):
        self.d.polygon([self.P(x, y) for x, y in pts], fill=fill)

    def line(self, pts, fill, width=3, caps=True):
        sp = [self.P(x, y) for x, y in pts]
        wp = max(1, int(round(self.L(width))))
        self.d.line(sp, fill=fill, width=wp, joint="curve")
        if caps:
            r = wp / 2
            for a, b in (sp[0], sp[-1]):
                self.d.ellipse((a - r, b - r, a + r, b + r), fill=fill)

    def limb(self, pts, width, fill):
        sp = [self.P(x, y) for x, y in pts]
        wp = max(1, int(round(self.L(width))))
        r = wp / 2
        for i in range(len(sp) - 1):
            self.d.line([sp[i], sp[i + 1]], fill=fill, width=wp)
        for a, b in sp:
            self.d.ellipse((a - r, b - r, a + r, b + r), fill=fill)

    def taper(self, pts, w0, w1, fill):
        """A limb that narrows from w0 to w1 along a polyline (drawn as overlapping discs + quads)."""
        n = len(pts)
        for i in range(n - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            a0 = lerp(w0, w1, i / (n - 1)) / 2
            a1 = lerp(w0, w1, (i + 1) / (n - 1)) / 2
            ang = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            ca, sa = math.cos(ang), math.sin(ang)
            self.poly([(x0 + ca * a0, y0 + sa * a0), (x1 + ca * a1, y1 + sa * a1),
                       (x1 - ca * a1, y1 - sa * a1), (x0 - ca * a0, y0 - sa * a0)], fill)
            self.circle(x1, y1, a1, fill)
        self.circle(pts[0][0], pts[0][1], w0 / 2, fill)

    def arc(self, x, y, r, a0, a1, fill, width=3):
        a, b = self.P(x, y)
        rr = self.L(r)
        self.d.arc((a - rr, b - rr, a + rr, b + rr), a0, a1, fill=fill, width=max(1, int(self.L(width))))

    def text(self, s, x, y, size, fill, path=ANTON, anchor="mm", spacing=0.0, weight=None, stroke=0, stroke_fill=None):
        f = font(path, size * self.s, weight=weight)
        px, py = self.P(x, y)
        if spacing == 0:
            self.d.text((px, py), s, font=f, fill=fill, anchor=anchor, stroke_width=int(stroke * SS * self.s),
                        stroke_fill=stroke_fill)
            return
        widths = [f.getlength(ch) + spacing * self.L(1) for ch in s]
        total = sum(widths) - spacing * self.L(1)
        if anchor[0] == "m":
            px -= total / 2
        elif anchor[0] == "r":
            px -= total
        for ch, wch in zip(s, widths):
            self.d.text((px, py), ch, font=f, fill=fill, anchor="l" + anchor[1], stroke_width=int(stroke * SS * self.s),
                        stroke_fill=stroke_fill)
            px += wch


# ----------------------------------------------------------------------------- fills and lights
def vgrad(img, y0, y1, stops, x0=0, x1=W):
    """Vertical gradient (output coords) through colour stops [(u, col), ...]."""
    a, b = int(y0 * SS), int(y1 * SS)
    if b <= a:
        return
    n = b - a
    u = np.linspace(0, 1, n)
    us = [s[0] for s in stops]
    cols = np.array([s[1] for s in stops], dtype=np.float32)
    rgb = np.stack([np.interp(u, us, cols[:, k]) for k in range(3)], 1).astype(np.uint8)
    strip = Image.fromarray(np.repeat(rgb[:, None, :], int((x1 - x0) * SS), 1), "RGB")
    img.paste(strip, (int(x0 * SS), a))


_SPR = {}


def _sprite(r, power=2.0):
    key = (int(r), power)
    if key not in _SPR:
        n = max(2, int(r) * 2)
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.sqrt((xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2) / (n / 2)
        a = np.clip(1 - d, 0, 1) ** power
        _SPR[key] = Image.fromarray((a * 255).astype(np.uint8), "L")
    return _SPR[key]


def light(img, x, y, r, col, k=1.0, power=2.0, sy=1.0):
    """Soft radial light (alpha-blended toward col). x, y, r in output pixels."""
    if k <= 0 or r <= 0:
        return
    R = r * SS
    spr = _sprite(min(R, 1400), power)
    if spr.size[0] != int(2 * R) or sy != 1.0:
        spr = spr.resize((max(2, int(2 * R)), max(2, int(2 * R * sy))), Image.BILINEAR)
    if k < 1:
        spr = spr.point(lambda v: int(v * k))
    img.paste(col, (int(x * SS - spr.size[0] / 2), int(y * SS - spr.size[1] / 2)), spr)


def eyes(img, p, x, y, sep, r, k=1.0, col=EYE, glow=True):
    """A pair of glowing eyes (eyeshine). Coordinates through the pen camera."""
    if k <= 0:
        return
    for dx in (-sep / 2, sep / 2):
        ex, ey = p.P(x + dx, y)
        ex, ey = ex / SS, ey / SS
        rr = r * p.s
        if glow:
            light(img, ex, ey, rr * 9, col, 0.35 * k, 2.2)
            light(img, ex, ey, rr * 3.5, col, 0.75 * k, 1.6)
        d = ImageDraw.Draw(img)
        d.ellipse(((ex - rr) * SS, (ey - rr * 0.8) * SS, (ex + rr) * SS, (ey + rr * 0.8) * SS), fill=mix(INK, EYE_HOT, k))


def stars(p, seed, n, y0, y1, t, k=1.0, col=(220, 228, 255)):
    rng = random.Random(seed)
    for i in range(n):
        x, y = rng.uniform(0, W), rng.uniform(y0, y1)
        b = rng.random() ** 2.2
        tw = 0.75 + 0.25 * math.sin(t * rng.uniform(1.5, 4) + i)
        r = 0.8 + 1.8 * b
        p.circle(x, y, r, fill=mix(NIGHT_TOP, col, k * (0.35 + 0.65 * b) * tw))


def darken(img, k, col=(0, 0, 0)):
    if k <= 0:
        return
    img.paste(col, (0, 0, SW, SH), Image.new("L", (SW, SH), int(255 * clamp(k))))


def dust(p, seed, n, t, x0, y0, x1, y1, col, k=1.0, drift=(8, -4)):
    rng = random.Random(seed)
    for i in range(n):
        x = (rng.uniform(x0, x1) + drift[0] * t * rng.uniform(0.5, 1.5)) % (x1 - x0) + x0
        y = (rng.uniform(y0, y1) + drift[1] * t * rng.uniform(0.5, 1.5)) % (y1 - y0) + y0
        a = (0.4 + 0.6 * abs(math.sin(t * 0.7 + i))) * k
        p.circle(x, y, rng.uniform(1.0, 2.6), fill=None if a <= 0 else mix(INK, col, a))


# ----------------------------------------------------------------------------- film finish
_Y, _X = np.mgrid[0:H, 0:W]
_RX = (_X - W / 2) / (W / 2)
_RY = (_Y - H / 2) / (H / 2)
_VIG = np.clip(1.0 - 0.42 * (_RX ** 2 * 0.9 + _RY ** 2 * 0.55), 0.35, 1.0).astype(np.float32)[:, :, None]
del _Y, _X, _RX, _RY


def finish(im, frame, fx):
    """Bloom, grade, vignette, grain. im: 1x RGB. fx: dict(shake, flash, fade, grain, bloom, blur)."""
    if fx.get("shake"):
        dx, dy = fx["shake"]
        im = im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.BILINEAR)
    if fx.get("blur"):
        im = im.filter(ImageFilter.GaussianBlur(fx["blur"]))
    src = np.asarray(im, dtype=np.float32)
    # bloom from highlights (quarter resolution)
    small = im.resize((W // 4, H // 4), Image.BILINEAR)
    sa = np.asarray(small, dtype=np.float32)
    lum = sa.max(axis=2, keepdims=True)
    hi = sa * np.clip((lum - 150) / 105, 0, 1)
    hb = Image.fromarray(hi.astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
    out = src + np.asarray(hb, dtype=np.float32) * fx.get("bloom", 0.85)
    # grade: lift blacks slightly toward deep blue, gentle S-curve
    out = out / 255.0
    # hue-preserving highlight shoulder, then clip (the S-curve below must only see 0..1)
    m = out.max(axis=2, keepdims=True)
    knee = 0.8
    mm = np.where(m > knee, knee + (1 - knee) * (1 - np.exp(-(m - knee) / (1 - knee))), m)
    out = np.clip(out * (mm / np.maximum(m, 1e-4)), 0, 1)
    out = out * out * (3 - 2 * out) * 0.35 + out * 0.65
    out = out * 0.97 + (np.array([0.012, 0.01, 0.004], dtype=np.float32) if fx.get("warm") else np.array([0.008, 0.012, 0.03], dtype=np.float32))
    out = out * 255.0 * _VIG
    rng = np.random.default_rng(frame * 7919 + 17)
    g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[:, :, None]
    out += g * 7.0 * fx.get("grain", 1.0)
    if fx.get("flash"):
        out = out + 255 * fx["flash"]
    if fx.get("fade"):
        out = out * (1 - fx["fade"])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ----------------------------------------------------------------------------- karaoke captions
CAP_Y = 1440
CAP_SIZE = 74
CAP_HI = AMBER


def captions(im, t, chunk, k=1.0):
    """Draw a 1-3 word chunk; the word being spoken is amber, the rest white; heavy outline for any background."""
    if chunk is None or k <= 0:
        return
    words = chunk["words"]
    f = font(ANTON, CAP_SIZE, ss=1)
    d = ImageDraw.Draw(im)
    sp = f.getlength(" ")
    widths = [f.getlength(wd["text"]) for wd in words]
    total = sum(widths) + sp * (len(words) - 1)
    # pop-in of the chunk
    u = seg(t, chunk["t0"], chunk["t0"] + 0.12, ease_out)
    size_k = 0.9 + 0.1 * u
    if size_k < 0.999:
        f = font(ANTON, CAP_SIZE * size_k, ss=1)
        widths = [f.getlength(wd["text"]) for wd in words]
        sp = f.getlength(" ")
        total = sum(widths) + sp * (len(words) - 1)
    x = W / 2 - total / 2
    italic_kind = chunk["kind"] != "narr"
    for wd, wdt in zip(words, widths):
        active = wd["start"] - 0.04 <= t
        cur = active and (t < wd["end"] + 0.08 or wd is words[-1])
        col = CAP_HI if cur else (WHITE if active else (200, 204, 212))
        if italic_kind:
            col = (255, 214, 150) if cur else (236, 222, 200)
        a = k
        fill = mix((0, 0, 0), col, a)
        d.text((x, CAP_Y), wd["text"], font=f, fill=fill, anchor="lm", stroke_width=7, stroke_fill=(0, 0, 0))
        x += wdt + sp
