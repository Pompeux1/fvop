"""BACKROOMS, PARTE 3 props: the phone in your hand (shaded, with a live screen) and the one with no face.

Shapes are drawn as masks and lit with a cheap height-map (blurred mask -> normals), so hands and
heads read as volumes under the cold light of the screen instead of flat cut-outs.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from look import INTER, font, mix

_C = {}
SKIN = (150, 112, 88)
SLEEVE = (40, 43, 56)


def capsule(d, p0, p1, r0, r1, fill=255):
    """A tapered finger segment: circles swept from p0 (radius r0) to p1 (radius r1)."""
    n = 40
    for i in range(n + 1):
        u = i / n
        x, y = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
        r = r0 + (r1 - r0) * u
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def melt(m, r):
    """Smooth union: rounds off the joints between overlapping shapes."""
    return m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(max(0, min(255, (v - 104) * 5.5))))


def lit(mask, col, light=(-0.5, -0.6), depth=22, amb=0.42, tex=0.0, seed=0):
    """mask (L image) -> RGBA volume lit from `light` (screen space)."""
    m = np.asarray(mask, np.float32) / 255
    h = np.asarray(mask.filter(ImageFilter.GaussianBlur(depth)), np.float32) / 255
    h = h * 0.65 + 0.35 * np.asarray(mask.filter(ImageFilter.GaussianBlur(depth / 2.5)), np.float32) / 255
    gy, gx = np.gradient(h * depth * 1.6)
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    L = np.array([light[0], light[1], 0.75])
    L = L / np.linalg.norm(L)
    s = np.clip((-gx * L[0] - gy * L[1] + L[2]) * nz, 0, 1)
    s = amb + (1 - amb) * s
    if tex:
        r = np.random.default_rng(seed).normal(0, 1, (m.shape[0] // 3 + 1, m.shape[1] // 3 + 1)).astype(np.float32)
        r = np.asarray(Image.fromarray(r).resize((m.shape[1], m.shape[0]), Image.BILINEAR))
        s = s * (1 + tex * r)
    rgb = np.clip(np.array(col, np.float32)[None, None] * s[..., None], 0, 255)
    return Image.fromarray(np.dstack([rgb, m * 255]).astype(np.uint8), "RGBA")


# ============================================================================ the phone in the hand
PW, PH = 480, 980               # phone body
CW, CH = 1100, 2100             # canvas; the phone sits at (PX, PY)
PX, PY = 330, 160
SX, SY, SW, SH = PX + 16, PY + 16, PW - 32, PH - 32


def _hand():
    """Left hand: palm and forearm behind the phone, four fingertips over the right edge, thumb along the left."""
    if "hand" in _C:
        return _C["hand"]
    back = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    m = Image.new("L", (CW, CH), 0)                                     # palm and wrist
    d = ImageDraw.Draw(m)
    capsule(d, (PX + 90, PY + 760), (PX + 230, PY + 1010), 150, 185)
    capsule(d, (PX + 330, PY + 700), (PX + 280, PY + 1010), 150, 160)
    capsule(d, (PX + 240, PY + 1010), (PX + 200, PY + 1240), 165, 118)
    back.alpha_composite(lit(m.filter(ImageFilter.GaussianBlur(2)), tuple(int(c * 0.8) for c in SKIN), depth=46, tex=0.02))
    m = Image.new("L", (CW, CH), 0)                                     # sleeve, wider than the wrist, with folds
    d = ImageDraw.Draw(m)
    capsule(d, (PX + 195, PY + 1330), (PX + 40, PY + 2100), 168, 235)
    sl = lit(m.filter(ImageFilter.GaussianBlur(3)), SLEEVE, depth=60, amb=0.35, tex=0.05, seed=4)
    fd = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(fd)
    for k, yy in enumerate((1440, 1540, 1690, 1800)):
        dd.arc((PX - 90 - k * 16, PY + yy - 80, PX + 380 - k * 22, PY + yy + 60), 20 + k * 9, 150 - k * 6, fill=(8, 9, 14, 170), width=9)
    dd.arc((PX + 22, PY + 1150, PX + 372, PY + 1290), 10, 170, fill=(12, 13, 18, 255), width=16)
    fd = fd.filter(ImageFilter.GaussianBlur(5))
    fd.putalpha(Image.fromarray(np.minimum(np.asarray(fd)[..., 3], np.asarray(m))))
    back.alpha_composite(sl)
    back.alpha_composite(fd)
    front = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    # fingertips: each comes from behind the right edge and bends onto the bezel
    for k, (yy, r, ln) in enumerate(((430, 37, 44), (522, 40, 54), (616, 39, 48), (704, 34, 34))):
        m = Image.new("L", (CW, CH), 0)
        d = ImageDraw.Draw(m)
        ex = PX + PW
        capsule(d, (ex + 40, PY + yy + 26), (ex + 26, PY + yy + 6), r + 2, r)
        capsule(d, (ex + 26, PY + yy + 6), (ex - ln + 24, PY + yy - 4), r, r - 7)
        sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.55)))
        front.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (12, -5), (0, 1)), "RGBA"))
        front.alpha_composite(lit(m.filter(ImageFilter.GaussianBlur(1.2)), SKIN, light=(-0.8, -0.35), depth=17, tex=0.02, seed=k))
        cr = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))                  # the crease of the last joint
        ImageDraw.Draw(cr).arc((ex + 4, PY + yy - 26, ex + 34, PY + yy + 34), 100, 260, fill=(70, 44, 34, 150), width=4)
        front.alpha_composite(cr.filter(ImageFilter.GaussianBlur(1.6)))
    # thumb: from the base of the palm up along the left edge, its tip resting on the glass
    m = Image.new("L", (CW, CH), 0)
    d = ImageDraw.Draw(m)
    capsule(d, (PX - 6, PY + 930), (PX - 48, PY + 730), 96, 62)
    capsule(d, (PX - 48, PY + 730), (PX - 14, PY + 590), 60, 50)
    capsule(d, (PX - 14, PY + 590), (PX + 30, PY + 510), 50, 38)
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
    front.alpha_composite(Image.fromarray(np.roll(np.asarray(sh), (14, 8), (0, 1)), "RGBA"))
    front.alpha_composite(lit(m.filter(ImageFilter.GaussianBlur(1.2)), SKIN, light=(0.75, -0.45), depth=26, tex=0.02, seed=9))
    nl = Image.new("L", (200, 200), 0)                                  # the nail
    ImageDraw.Draw(nl).rounded_rectangle((72, 52, 124, 128), radius=24, fill=255)
    nl = nl.rotate(-29, resample=Image.BICUBIC)
    nm = Image.new("L", (CW, CH), 0)
    nm.paste(nl, (PX - 78, PY + 428))
    front.alpha_composite(lit(nm.filter(ImageFilter.GaussianBlur(1)), (190, 154, 134), light=(0.7, -0.5), depth=9, amb=0.6))
    cr = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(cr)
    for o in (0, 12):
        dd.arc((PX - 78, PY + 596 + o, PX + 30, PY + 650 + o), 200, 330, fill=(76, 48, 38, 130), width=4)
    front.alpha_composite(cr.filter(ImageFilter.GaussianBlur(1.6)))
    _C["hand"] = (back, front)
    return _C["hand"]


def _handset(d, cx, cy, s, ang, fill=(255, 255, 255, 255)):
    """The telephone glyph: an arc with two pads."""
    n = 26
    pts_o, pts_i = [], []
    for i in range(n + 1):
        a = math.radians(205 + 130 * i / n)
        pts_o.append((math.cos(a) * s, math.sin(a) * s * 0.82 + s * 0.45))
        pts_i.append((math.cos(a) * s * 0.62, math.sin(a) * s * 0.45 + s * 0.45))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def tr(p):
        return cx + p[0] * ca - p[1] * sa, cy + p[0] * sa + p[1] * ca
    d.polygon([tr(p) for p in pts_o + pts_i[::-1]], fill=fill)
    for sd in (-1, 1):
        box = [(sd * s * 0.98, s * 0.0), (sd * s * 0.52, s * 0.0), (sd * s * 0.52, s * 0.44), (sd * s * 0.98, s * 0.44)]
        d.polygon([tr(p) for p in box], fill=fill)


def screen(t, mode, **k):
    """The live screen, 2x supersampled. mode: ringing | call | ended | dead."""
    S = 2
    im = Image.new("RGB", (SW * S, SH * S), (3, 3, 5))
    if mode == "dead":
        return im.resize((SW, SH), Image.LANCZOS)
    g = np.linspace(0, 1, SH * S, dtype=np.float32)[:, None, None]
    im = Image.fromarray(np.broadcast_to(np.array([34, 42, 62], np.float32) * (1 - g) + np.array([9, 11, 18], np.float32) * g,
                                         (SH * S, SW * S, 3)).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cx = SW * S / 2

    def tx(x, y, s, size, col, anchor="mm"):
        d.text((x * S, y * S), s, font=font(INTER, size * S, ss=1), fill=col, anchor=anchor)
    d.rounded_rectangle((cx - 58 * S, 14 * S, cx + 58 * S, 44 * S), radius=15 * S, fill=(0, 0, 0))
    tx(74, 30, "Sem rede", 21, (255, 130, 118))
    if int(t * 2.5) % 2 == 0:
        tx(SW - 92, 30, "1%", 21, (255, 84, 84))
    d.rounded_rectangle(((SW - 68) * S, 20 * S, (SW - 28) * S, 39 * S), radius=5 * S, outline=(225, 225, 232), width=2 * S)
    d.rectangle(((SW - 64) * S, 24 * S, (SW - 61) * S, 35 * S), fill=(255, 84, 84))
    red, green, wh = (232, 58, 58), (52, 196, 96), (246, 247, 250)
    if mode == "ringing":
        tx(SW / 2, 150, "Chamada recebida", 27, (190, 196, 214))
        tx(SW / 2, 240, "EU", 118, wh)
        tx(SW / 2, 322, "este aparelho", 25, (160, 166, 186))
        press = k.get("press", 0.0)
        for bx, col, lab, a in ((112, red, "Recusar", 135), (SW - 112, green, "Atender", 0)):
            r = 56 * (1 + (0.05 * math.sin(t * 8) - 0.16 * press if lab == "Atender" else 0))
            c = mix(col, (255, 255, 255), 0.45 * press) if lab == "Atender" else col
            d.ellipse(((bx - r) * S, (SH - 180 - r) * S, (bx + r) * S, (SH - 180 + r) * S), fill=c)
            _handset(d, bx * S, (SH - 180) * S, 27 * S, a if a else -45 + 0)
            tx(bx, SH - 98, lab, 24, (224, 226, 234))
    else:
        ended = mode == "ended"
        tx(SW / 2, 118, "EU", 88, wh if not ended else (150, 154, 168))
        sec = k.get("sec", 160)
        tx(SW / 2, 194, "Chamada encerrada" if ended else "%02d:%02d" % (sec // 60, sec % 60), 27 if ended else 38,
           (255, 130, 118) if ended else (255, 210, 120))
        lv = 0.0 if ended else k.get("level", 0.0)           # the voice on the other end
        n = 27
        for i in range(n):
            x = 50 + (SW - 100) * i / (n - 1)
            e = math.exp(-((i - n / 2) / (n * 0.3)) ** 2)
            hh = 3 + 88 * lv * e * (0.35 + 0.65 * abs(math.sin(t * 13 + i * 1.9) * math.sin(t * 7.3 + i * 0.8)))
            d.rounded_rectangle(((x - 4) * S, (380 - hh) * S, (x + 4) * S, (380 + hh) * S), radius=4 * S,
                                fill=mix((86, 100, 136), (255, 214, 130), min(1, lv * 1.3)))
        r = 56
        d.ellipse(((SW / 2 - r) * S, (SH - 180 - r) * S, (SW / 2 + r) * S, (SH - 180 + r) * S), fill=red if not ended else (74, 40, 44))
        _handset(d, SW / 2 * S, (SH - 180) * S, 27 * S, 135)
    return im.resize((SW, SH), Image.LANCZOS)


def draw_phone(im, t, scr, k=1.0, dx=0.0, dy=0.0, rot=None, glow=1.0, scale=1.0):
    """Composite hand + phone + screen on the frame. k: raised (0 below the frame .. 1). scr: screen image."""
    if k <= 0.001:
        return im
    W, H = im.size
    key = ("lit", round(glow, 2))
    if key not in _C:                                                   # the hand is lit by the screen only
        back, front = _hand()
        base_ = back.copy()
        d = ImageDraw.Draw(base_)
        d.rounded_rectangle((PX - 3, PY - 3, PX + PW + 3, PY + PH + 3), radius=66, fill=(62, 64, 72, 255))
        d.rounded_rectangle((PX, PY, PX + PW, PY + PH), radius=63, fill=(6, 6, 9, 255))
        m = Image.new("L", (SW, SH), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, SW - 1, SH - 1), radius=48, fill=255)
        tint = (0.22 + 0.6 * glow) * np.array([0.88, 0.96, 1.12, 1.0], np.float32)
        tint[3] = 1.0
        dim = lambda q: Image.fromarray(np.clip(np.asarray(q, np.float32) * tint, 0, 255).astype(np.uint8), "RGBA")
        _C[key] = (dim(base_), dim(front), m)
    b_, f_, m = _C[key]
    lay = b_.copy()
    lay.paste(scr, (SX, SY), m)
    lay.alpha_composite(f_)
    rot = (-6 + 1.6 * math.sin(t * 1.3)) if rot is None else rot
    lay = lay.rotate(rot, resample=Image.BICUBIC, center=(PX + PW / 2, PY + PH / 2))
    if scale != 1.0:
        lay = lay.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    cx, cy = W / 2 + 10 + dx, 860 + dy + (1 - k) * 1500
    ox, oy = int(cx - (PX + PW / 2) * scale), int(cy - (PY + PH / 2) * scale)
    base = im.convert("RGBA")
    base.paste(lay, (ox, oy), lay)
    return base.convert("RGB")


# ============================================================================ the one with no face
def faceless(w=900, h=1300):
    """Your hoodie, your height, and under the hood nothing: a smooth face, sockets with no eyes."""
    if "face" in _C:
        return _C["face"]
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx = w / 2
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((cx - 420, 700, cx + 420, 1500), fill=255)
    d.rectangle((cx - 420, 1100, cx + 420, h + 80), fill=255)
    d.polygon([(cx - 190, 560), (cx + 190, 560), (cx + 330, 800), (cx - 330, 800)], fill=255)
    out.alpha_composite(lit(melt(m, 45).filter(ImageFilter.GaussianBlur(2)), SLEEVE, light=(0, 0.6), depth=60, amb=0.3, tex=0.06, seed=2))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((cx - 250, 60, cx + 250, 760), fill=255)
    out.alpha_composite(lit(m.filter(ImageFilter.GaussianBlur(3)), SLEEVE, light=(0, 0.6), depth=50, amb=0.35, tex=0.06, seed=3))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse((cx - 190, 130, cx + 190, 730), fill=255)
    hole = Image.new("RGBA", (w, h), (5, 5, 8, 255))
    hole.putalpha(m.filter(ImageFilter.GaussianBlur(9)))
    out.alpha_composite(hole)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((cx - 142, 200, cx + 142, 560), fill=255)
    d.ellipse((cx - 104, 380, cx + 104, 690), fill=255)
    m = melt(m, 34).filter(ImageFilter.GaussianBlur(3))
    f = np.asarray(lit(m, (186, 160, 144), light=(0, 0.75), depth=42, amb=0.12)).astype(np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)

    def blob(bx, by, sx, sy):
        return np.exp(-((x - bx) / sx) ** 2 - ((y - by) / sy) ** 2)
    s = 1 - 0.86 * blob(cx - 64, 392, 40, 30) - 0.86 * blob(cx + 64, 392, 40, 30)      # sockets, nothing in them
    s += 0.16 * blob(cx, 470, 16, 70) - 0.25 * blob(cx, 545, 36, 12)                   # the hint of a nose
    s -= 0.22 * blob(cx, 604, 66, 9)                                                  # where a mouth should be
    s *= 0.45 + 0.55 * np.clip((y - 190) / 220, 0, 1)                                   # the hood's shadow
    f[..., :3] *= np.clip(s, 0.03, 1.3)[..., None]
    out.alpha_composite(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), "RGBA"))
    _C["face"] = out
    return out


if __name__ == "__main__":
    im = Image.new("RGB", (1080, 1920), (20, 22, 26))
    a = draw_phone(im, 0.2, screen(0.2, "ringing"))
    b = draw_phone(im, 0.2, screen(0.2, "call", sec=158, level=0.9))
    c = im.copy()
    fc = faceless()
    c.paste(fc, (90, 500), fc)
    s = Image.new("RGB", (2160, 1280))
    for i, q in enumerate((a, b, c)):
        s.paste(q.resize((720, 1280)), (720 * i, 0))
    s.save("/tmp/claude-0/s/680331245458/scratchpad/props.png")
