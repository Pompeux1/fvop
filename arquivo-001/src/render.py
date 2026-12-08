#!/usr/bin/env python3
"""ARQUIVO 001 — O CORPO-SECO · project-local B3 (Retro TV) renderer, native 9:16.

Follows the directing-stickman-videos B3 language: near-black field, refined white/gray
rounded pictograms, blank circular human heads, compact uppercase Noto Sans typography,
restrained analog finish (2x supersampling, RGB chromatic offset, phosphor bloom, 2px
scanlines, rounded bezel, sync twitch at cuts). Captions are composited after the
television pass so the finish never degrades them.

Usage: python3 render.py [--start S] [--end E] [--out PATH] [--workers N] [--frames t1,t2]
"""
import argparse
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import timeline as TL  # noqa: E402

ROOT = TL.ROOT
SKILL = "/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos"
FONT_PATH = os.path.join(SKILL, "assets/fonts/NotoSans.ttf")

W, H = 1080, 1920
SS = 2
SW, SH = W * SS, H * SS
FPS = 30

# B3 palette (from scripts/b3_crt_engine.py) + night extensions
BG = (4, 6, 8)
WHITE = (246, 249, 252)
MID = (166, 178, 190)
SLATE = (92, 104, 118)
DARK_SLATE = (38, 46, 56)
DIM = (92, 102, 114)
RED = (218, 56, 58)
SKY = (6, 9, 13)
TREE_FAR = (17, 22, 28)
TREE_MID = (27, 34, 42)
ROAD = (13, 16, 21)
GRASS_FG = (8, 10, 13)
GLASS = (13, 18, 25)

# Portrait safe area (b1-b2-b3 native portrait defaults)
SAFE_L, SAFE_R = int(W * 0.06), int(W * (1 - 0.12))
SAFE_T, SAFE_B = int(H * 0.08), int(H * (1 - 0.18))
CX = (SAFE_L + SAFE_R) / 2.0          # visual centre of the safe rectangle
CAP_SIZE = 54                          # 64 design units on the 1280 plane
CAP_Y = SAFE_B - (CAP_SIZE * 0.75 + 16)
CAP_BAND_TOP = CAP_Y - (CAP_SIZE * 0.5 + 18 + 48)

_FONTS = {}


def font(size, weight=700, ss=SS):
    key = (size, weight, ss)
    if key not in _FONTS:
        f = ImageFont.truetype(FONT_PATH, int(round(size * ss)))
        f.set_variation_by_axes([weight, 100])
        _FONTS[key] = f
    return _FONTS[key]


# ----------------------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def seg(t, t0, t1, fn=smooth):
    if t <= t0:
        return 0.0
    if t >= t1:
        return 1.0
    return fn((t - t0) / (t1 - t0))


def mix(c1, c2, k):
    k = clamp(k)
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c1, c2))


def fade(col, k, bg=BG):
    """k=1 full colour, k=0 background."""
    return mix(bg, col, k)


# ----------------------------------------------------------------------------- pen
class Pen:
    """Draws in output-pixel coordinates on the 2x canvas, through an optional camera."""

    def __init__(self, img, cam_s=1.0, cam_cx=W / 2, cam_cy=H / 2, ox=0.0, oy=0.0):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.s = cam_s
        self.cx, self.cy = cam_cx, cam_cy
        self.ox, self.oy = ox, oy

    def P(self, x, y):
        return ((self.cx + (x - self.cx) * self.s + self.ox) * SS,
                (self.cy + (y - self.cy) * self.s + self.oy) * SS)

    def L(self, v):
        return v * self.s * SS

    def rect(self, x0, y0, x1, y1, r=0, fill=None, outline=None, width=2):
        a, b = self.P(x0, y0)
        c, e = self.P(x1, y1)
        if r > 0:
            self.d.rounded_rectangle((a, b, c, e), radius=self.L(r), fill=fill, outline=outline,
                                     width=max(1, int(round(self.L(width)))) if outline else 0)
        else:
            self.d.rectangle((a, b, c, e), fill=fill, outline=outline,
                             width=max(1, int(round(self.L(width)))) if outline else 0)

    def circle(self, x, y, r, fill=None, outline=None, width=2):
        a, b = self.P(x, y)
        rr = self.L(r)
        self.d.ellipse((a - rr, b - rr, a + rr, b + rr), fill=fill, outline=outline,
                       width=max(1, int(round(self.L(width)))) if outline else 0)

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, width=2):
        a, b = self.P(x, y)
        self.d.ellipse((a - self.L(rx), b - self.L(ry), a + self.L(rx), b + self.L(ry)), fill=fill,
                       outline=outline, width=max(1, int(round(self.L(width)))) if outline else 0)

    def line(self, pts, fill=WHITE, width=3, round_caps=True):
        sp = [self.P(x, y) for x, y in pts]
        wpx = max(1, int(round(self.L(width))))
        self.d.line(sp, fill=fill, width=wpx, joint="curve")
        if round_caps:
            r = wpx / 2.0
            for (a, b) in (sp[0], sp[-1]):
                self.d.ellipse((a - r, b - r, a + r, b + r), fill=fill)

    def limb(self, pts, width, fill):
        sp = [self.P(x, y) for x, y in pts]
        wpx = max(1, int(round(self.L(width))))
        r = wpx / 2.0
        for i in range(len(sp) - 1):
            self.d.line([sp[i], sp[i + 1]], fill=fill, width=wpx)
        for a, b in sp:
            self.d.ellipse((a - r, b - r, a + r, b + r), fill=fill)

    def poly(self, pts, fill=None, outline=None, width=2):
        sp = [self.P(x, y) for x, y in pts]
        self.d.polygon(sp, fill=fill)
        if outline:
            self.line(pts + [pts[0]], fill=outline, width=width)

    def arc(self, x, y, r, a0, a1, fill=WHITE, width=3):
        a, b = self.P(x, y)
        rr = self.L(r)
        self.d.arc((a - rr, b - rr, a + rr, b + rr), a0, a1, fill=fill,
                   width=max(1, int(round(self.L(width)))))

    def text(self, s, x, y, size, weight=700, fill=WHITE, anchor="mm", spacing=0.0):
        f = font(size * self.s, weight)
        if spacing == 0:
            self.d.text(self.P(x, y), s, font=f, fill=fill, anchor=anchor)
            return
        # tracked text: draw glyph by glyph
        widths = [f.getlength(ch) + spacing * self.L(1) for ch in s]
        total = sum(widths) - spacing * self.L(1)
        px, py = self.P(x, y)
        if anchor[0] == "m":
            px -= total / 2
        elif anchor[0] == "r":
            px -= total
        for ch, wch in zip(s, widths):
            self.d.text((px, py), ch, font=f, fill=fill, anchor="l" + anchor[1])
            px += wch


# ----------------------------------------------------------------------------- shared art
def draw_chrome(p, label2="REGISTRO DE OCORRÊNCIA", k=1.0):
    """Top-left case chrome (B3 'NIGHT SIGNAL / CASE 003' grammar)."""
    p.text("ARQUIVO 001  /  CORPO-SECO", SAFE_L + 8, SAFE_T + 30, 21, 700, fade(DIM, k), "lm")
    p.text(label2, SAFE_L + 8, SAFE_T + 60, 16, 700, fade((62, 70, 80), k), "lm")


def human(p, x, foot_y, s=1.0, facing=1, cap=False, hat=False, arm_raise=0.0, col=WHITE, far=MID, bg=BG):
    """B3 rounded human pictogram, side view: blank round head, separated arm."""
    f = facing
    p.limb([(x + f * 3 * s, foot_y - 68 * s), (x + f * 4 * s, foot_y - 6 * s)], 13 * s, far)
    p.limb([(x - f * 2 * s, foot_y - 68 * s), (x - f * 2 * s, foot_y - 6 * s)], 13.5 * s, col)
    p.rect(x - 14 * s, foot_y - 132 * s, x + 14 * s, foot_y - 62 * s, r=12 * s, fill=col)
    p.circle(x, foot_y - 160 * s, 18.5 * s, fill=col)
    if cap:
        driver_cap(p, x, foot_y - 160 * s, 18.5 * s, f)
    sh = (x + f * 1 * s, foot_y - 118 * s)
    el = (sh[0] + f * lerp(7, 22, arm_raise) * s, sh[1] + lerp(26, -6, arm_raise) * s)
    hd = (el[0] + f * lerp(5, 22, arm_raise) * s, el[1] + lerp(20, -24, arm_raise) * s)
    p.limb([sh, el, hd], 15.5 * s, bg)
    p.limb([sh, el, hd], 10.5 * s, col)


def driver_cap(p, hx, hy, r, facing=1):
    """The driver's identifying cap: gray crown + short brim (consistent in every shot)."""
    sx, sy = p.P(hx, hy)
    rr = p.L(r)
    p.d.chord((sx - rr * 1.04, sy - rr * 1.08, sx + rr * 1.04, sy + rr * 0.95), 180, 360, fill=MID)
    bx = hx + facing * r * 0.55
    p.limb([(bx, hy - r * 0.08), (bx + facing * r * 0.85, hy - r * 0.02)], r * 0.32, MID)


def tree(p, x, base_y, h, col, kind=0):
    """Simple well-defined silhouette tree (rounded canopy or palm-like araucária)."""
    if kind == 0:   # round canopy
        p.rect(x - h * 0.035, base_y - h * 0.45, x + h * 0.035, base_y, fill=col)
        p.circle(x, base_y - h * 0.62, h * 0.24, fill=col)
        p.circle(x - h * 0.16, base_y - h * 0.5, h * 0.17, fill=col)
        p.circle(x + h * 0.17, base_y - h * 0.52, h * 0.18, fill=col)
    elif kind == 1:  # araucária (Paraná pine): tall trunk, flat layered crown
        p.rect(x - h * 0.02, base_y - h * 0.9, x + h * 0.02, base_y, fill=col)
        for i, (yy, ww) in enumerate(((0.92, 0.30), (0.82, 0.24), (0.74, 0.17))):
            p.ellipse(x, base_y - h * yy, h * ww, h * 0.045, fill=col)
    else:           # bush
        p.ellipse(x, base_y - h * 0.25, h * 0.45, h * 0.28, fill=col)


def moon(p, x, y, r, col=WHITE, bg=SKY):
    p.circle(x, y, r, fill=col)
    p.circle(x + r * 0.42, y - r * 0.2, r * 0.84, fill=bg)


def static_streaks(p, x0, y0, x1, y1, seed, density=1.0, k=1.0):
    rng = random.Random(seed)
    n = int(170 * density)
    for _ in range(n):
        y = rng.uniform(y0 + 10, y1 - 10)
        x = rng.uniform(x0 + 10, x1 - 60)
        ln = rng.uniform(8, 64)
        c = rng.choice((WHITE, MID, MID, SLATE, SLATE, DIM))
        p.line([(x, y), (min(x + ln, x1 - 10), y)], fill=fade(c, k), width=rng.choice((1.6, 2.2, 3.0)),
               round_caps=False)


def cam_hud(p, x0, y0, x1, y1, label, timecode, t):
    p.rect(x0, y0, x1, y1, r=16, outline=(170, 180, 192), width=2.4)
    if int(t * 2) % 2 == 0:
        p.circle(x0 + 30, y0 + 30, 6, fill=RED)
    p.text("REC", x0 + 46, y0 + 30, 19, 700, WHITE, "lm")
    p.text(label, x0 + 26, y1 - 28, 19, 700, MID, "lm")
    p.text(timecode, x1 - 26, y1 - 28, 19, 700, MID, "rm")


# ----------------------------------------------------------------------------- SCENE 01
def scene01_nosignal(img, t):
    p = Pen(img)
    if t < 0.18:
        return {}
    k = seg(t, 0.18, 0.45)
    x0, y0, x1, y1 = 118, 690, 898, 1190
    for (cx, cy, dx, dy) in ((x0 - 22, y0 - 22, 1, 1), (x1 + 22, y0 - 22, -1, 1),
                             (x0 - 22, y1 + 22, 1, -1), (x1 + 22, y1 + 22, -1, -1)):
        p.line([(cx, cy + dy * 26), (cx, cy), (cx + dx * 26, cy)], fill=fade(DIM, k), width=2.4,
               round_caps=False)
    p.rect(x0, y0, x1, y1, r=34, outline=fade(MID, k), width=4)
    p.rect(x0 + 22, y0 + 22, x1 - 22, y1 - 22, r=22, outline=fade(DARK_SLATE, k), width=2)
    roll = (t * 900) % (y1 - y0)
    static_streaks(p, x0 + 22, y0 + 22, x1 - 22, y1 - 22, int(t * FPS) * 7 + 1, 1.0, k)
    # vertical-hold bar rolling through the searching signal
    yb = y0 + 22 + roll
    if yb < y1 - 40:
        p.rect(x0 + 24, yb, x1 - 24, min(y1 - 24, yb + 16), fill=fade((30, 36, 44), k))
    blink = 1.0 if int(t * 3) % 2 == 0 else 0.45
    p.text("PROCURANDO SINAL", CX, y1 + 72, 22, 700, fade(MID, k * blink))
    draw_chrome(p, "SEM SINAL", k * 0.8)
    return {"glitch": 0.35 if t > 0.86 else 0.0}


def window_layer():
    """Static passenger-window glass content (night outside), 2x RGBA, cached."""
    if hasattr(window_layer, "img"):
        return window_layer.img
    gx0, gy0, gx1, gy1 = 250, 780, 766, 1150
    im = Image.new("RGB", (SW, SH), GLASS)
    p = Pen(im)
    moon(p, 668, 868, 30, WHITE, GLASS)
    for (sx, sy) in ((330, 840), (420, 812), (560, 905), (700, 960), (470, 880)):
        p.circle(sx, sy, 2.2, fill=SLATE)
    p.rect(gx0, 1060, gx1, gy1, fill=(10, 13, 18))
    tree(p, 300, 1070, 210, TREE_MID, 1)
    tree(p, 420, 1072, 150, TREE_MID, 0)
    tree(p, 640, 1074, 190, TREE_MID, 1)
    tree(p, 735, 1070, 120, TREE_MID, 2)
    mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((gx0 * SS, gy0 * SS, gx1 * SS, gy1 * SS), radius=30 * SS, fill=255)
    window_layer.img = (im, mask)
    return window_layer.img


def scene01_archive(img, t):
    """t = absolute seconds (1.0–10.8)."""
    p = Pen(img)
    fx = {}
    lt = t - 1.0
    w_open = seg(t, 1.0, 1.5)
    draw_chrome(p, "REGISTRO DE OCORRÊNCIA", w_open)

    # --- title card ---------------------------------------------------------
    k_title = seg(t, 1.05, 1.6)
    p.text("ARQUIVO 001", CX, 420, 112, 800, fade(WHITE, k_title), spacing=3)
    p.text("REGISTRO DE OCORRÊNCIA", CX, 512, 36, 700, fade(MID, seg(t, 1.35, 1.85)), spacing=4)
    rule = seg(t, 1.6, 2.3, ease_out)
    if rule > 0:
        p.line([(CX - 190, 562), (CX - 190 + 380 * rule, 562)], fill=RED, width=4, round_caps=False)

    # --- passenger window (cue: "três batidas na janela do passageiro") ------
    knocks = [2.12, 2.48, 2.86]
    kw = seg(t, 1.5, 2.0) * (1.0 - 0.62 * seg(t, 6.05, 6.35)) * (1.0 - seg(t, 7.3, 7.7))
    shake = 0.0
    for tk in knocks:
        if tk <= t < tk + 0.25:
            shake += 4.0 * math.sin((t - tk) * 70) * (1 - (t - tk) / 0.25)
    if kw > 0.01:
        gx0, gy0, gx1, gy1 = 250, 780, 766, 1150
        pw = Pen(img, ox=shake)
        # door panel below the glass
        pw.rect(222, 1150, 794, 1338, r=18, fill=fade(DARK_SLATE, kw))
        pw.line([(236, 1182), (780, 1182)], fill=fade(SLATE, kw), width=2, round_caps=False)
        pw.rect(612, 1222, 700, 1244, r=10, fill=fade(SLATE, kw))
        # glass content composited with fade
        gimg, gmask = window_layer()
        m = gmask.point(lambda v: int(v * kw))
        if shake:
            gimg = gimg.transform(gimg.size, Image.AFFINE, (1, 0, -shake * SS, 0, 1, 0))
            m = m.transform(m.size, Image.AFFINE, (1, 0, -shake * SS, 0, 1, 0))
        img.paste(gimg, (0, 0), m)
        pw.rect(gx0, gy0, gx1, gy1, r=30, outline=fade(WHITE, kw), width=7)
        pw.line([(gx0 + 30, gy0 - 22), (gx1 + 20, gy0 - 22)], fill=fade(MID, kw * 0.7), width=4)
        # knock impacts on the glass: expanding rings, a lasting smudge and the "TOC"
        pts = [(430, 965), (505, 930), (582, 972)]
        for i, (tk, (kx, ky)) in enumerate(zip(knocks, pts)):
            if t < tk:
                continue
            u = (t - tk) / 0.5
            if u < 1:
                for j, rr in enumerate((14 + 46 * ease_out(u), 6 + 30 * ease_out(u))):
                    pw.circle(kx, ky, rr, outline=mix(GLASS, MID, (1 - u) * kw * (1 - 0.3 * j)), width=3)
            pw.circle(kx, ky, 5, fill=mix(GLASS, SLATE, kw))
            ktoc = seg(t, tk, tk + 0.08) * (1 - seg(t, 4.3, 4.7)) * kw
            if ktoc > 0:
                pw.text("TOC", kx, ky - 70 - 10 * ease_out(u), 30, 800, fade(WHITE, ktoc))
        # label (cue: "na janela do passageiro")
        kl = seg(t, 3.15, 3.6) * kw
        if kl > 0:
            p.text("JANELA DO PASSAGEIRO", CX, 1376, 24, 700, fade(MID, kl), spacing=3)
        # clock (cue: "durante a madrugada")
        kc = seg(t, 4.76, 5.2) * kw
        if kc > 0:
            p.circle(712, 708, 21, outline=fade(WHITE, kc), width=3)
            p.line([(712, 708), (712, 694)], fill=fade(WHITE, kc), width=3)
            p.line([(712, 708), (721, 712)], fill=fade(WHITE, kc), width=3)
            p.text("02:17", 746, 708, 30, 800, fade(WHITE, kc), "lm")

    # --- "não olhe": eye pictogram + red prohibition --------------------------
    ke = seg(t, 6.12, 6.4) * (1 - seg(t, 7.3, 7.7))
    if ke > 0:
        ex, ey = CX, 965
        pts = []
        for i in range(41):
            a = math.pi * i / 40
            pts.append((ex - 150 * math.cos(a), ey - 78 * math.sin(a)))
        for i in range(41):
            a = math.pi * i / 40
            pts.append((ex + 150 * math.cos(a), ey + 78 * math.sin(a)))
        p.poly(pts, fill=fade(BG, ke))
        p.line(pts + [pts[0]], fill=fade(WHITE, ke), width=9)
        p.circle(ex, ey, 44, fill=fade(WHITE, ke))
        p.circle(ex, ey, 18, fill=fade(BG, ke))
        ring = seg(t, 6.28, 6.62, ease_out)
        if ring > 0:
            p.arc(ex, ey, 196, -90, -90 + 360 * ring, fill=RED, width=15)
        sl = seg(t, 6.55, 6.78, ease_out)
        if sl > 0:
            a0 = (ex - 138, ey - 138)
            p.line([a0, (a0[0] + 276 * sl, a0[1] + 276 * sl)], fill=RED, width=15)
    if 6.24 <= t < 6.5:
        fx["glitch"] = 0.6

    # --- "esta é a história do Corpo-Seco": the case file ----------------------
    kf = seg(t, 7.6, 8.05)
    if kf > 0:
        rise = 30 * (1 - ease_out(seg(t, 7.6, 8.2)))
        y0 = 800 + rise
        p.rect(292, y0 - 34, 470, y0 + 10, r=12, fill=fade(SLATE, kf))
        p.rect(292, y0, 724, y0 + 330, r=18, fill=fade(SLATE, kf))
        p.rect(306, y0 + 26, 738, y0 + 350, r=18, fill=fade((214, 221, 229), kf))
        p.line([(330, y0 + 70), (520, y0 + 70)], fill=fade(MID, kf), width=4, round_caps=False)
        p.line([(330, y0 + 98), (460, y0 + 98)], fill=fade(MID, kf), width=4, round_caps=False)
        p.text("CASO Nº 001", 330, y0 + 140, 26, 800, fade(SLATE, kf), "lm", spacing=2)
        p.rect(330, y0 + 180, 714, y0 + 262, r=10, fill=fade(DARK_SLATE, kf))
        name = "CORPO-SECO"
        n = int(round(len(name) * seg(t, 9.24, 9.95, lambda u: u)))
        if n:
            p.text(name[:n], 350, y0 + 222, 52, 800, WHITE, "lm", spacing=2)
        ks = seg(t, 10.28, 10.36)
        if ks > 0:
            stamp(img, 640, y0 + 318, "NÃO RESOLVIDO", ks)
    return fx


def stamp(img, x, y, txt, k):
    f = font(30, 800)
    tw = int(f.getlength(txt)) + 40 * SS
    th = 70 * SS
    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(235 * k)
    d.rounded_rectangle((3 * SS, 3 * SS, tw - 3 * SS, th - 3 * SS), radius=8 * SS, outline=RED + (a,), width=4 * SS)
    d.text((tw / 2, th / 2), txt, font=f, fill=RED + (a,), anchor="mm")
    lay = lay.rotate(8, resample=Image.BICUBIC, expand=True)
    img.paste(lay, (int(x * SS - lay.width / 2), int(y * SS - lay.height / 2)), lay)


# ----------------------------------------------------------------------------- SCENE 02 road
ROAD_TOP, ROAD_BOT = 1110, 1262
LANE_Y = 1232            # truck wheel contact
SPEED = 360.0            # world px / s
T_ROAD0 = 10.8


def truck(p, x, t, bob=0.0, lights=True, driver=True, look=1):
    """Side-view stickman truck facing right; x = rear of trailer. Returns headlight point."""
    by = bob
    # shadow
    p.ellipse(x + 300, LANE_Y + 4, 330, 10, fill=(7, 9, 11))
    # trailer
    p.rect(x, 1028 + by, x + 372, 1190 + by, r=14, fill=MID)
    for i in range(1, 6):
        xx = x + 372 * i / 6
        p.line([(xx, 1040 + by), (xx, 1178 + by)], fill=(150, 162, 175), width=2, round_caps=False)
    p.rect(x + 8, 1190 + by, x + 372, 1202 + by, r=4, fill=SLATE)
    # coupling
    p.rect(x + 366, 1176 + by, x + 392, 1192 + by, fill=SLATE)
    # cab
    cx0 = x + 386
    p.rect(cx0, 1060 + by, cx0 + 140, 1204 + by, r=18, fill=WHITE)            # cabin
    p.rect(cx0 + 120, 1118 + by, cx0 + 206, 1204 + by, r=14, fill=WHITE)       # hood
    p.rect(cx0 + 200, 1168 + by, cx0 + 214, 1206 + by, r=4, fill=MID)          # bumper
    # window with the driver (cap) inside
    p.rect(cx0 + 64, 1076 + by, cx0 + 130, 1126 + by, r=8, fill=GLASS)
    if driver:
        p.circle(cx0 + 92, 1106 + by, 13, fill=MID)
        driver_cap(p, cx0 + 92, 1106 + by, 13, look)
        p.rect(cx0 + 80, 1119 + by, cx0 + 104, 1128 + by, fill=MID)
    p.line([(cx0 + 20, 1140 + by), (cx0 + 50, 1140 + by)], fill=MID, width=3)  # door handle
    p.rect(cx0 + 40, 1046 + by, cx0 + 48, 1076 + by, fill=MID)                 # exhaust
    hl = (cx0 + 204, 1150 + by)
    p.rect(hl[0] - 10, hl[1] - 9, hl[0] + 2, hl[1] + 9, r=3, fill=WHITE if lights else MID)
    # wheels (rotating hubs)
    ang = (t * SPEED / 28.0)
    for wx in (x + 70, x + 130, x + 300, cx0 + 40, cx0 + 168):
        p.circle(wx, LANE_Y - 26, 27, fill=(20, 24, 29))
        p.circle(wx, LANE_Y - 26, 27, outline=SLATE, width=3)
        p.circle(wx, LANE_Y - 26, 10, fill=MID)
        for j in range(3):
            a = ang + j * 2.094
            p.line([(wx, LANE_Y - 26), (wx + 18 * math.cos(a), LANE_Y - 26 + 18 * math.sin(a))],
                   fill=SLATE, width=3)
    return hl


def beam(img, hl, p, k=1.0):
    """Soft headlight cone (additive), 2x RGBA."""
    lay = Image.new("L", (SW // 4, SH // 4), 0)
    d = ImageDraw.Draw(lay)
    x, y = p.P(*hl)
    x, y = x / 4, y / 4
    L = p.L(560) / 4
    d.polygon([(x, y - p.L(6) / 4), (x + L, y - p.L(70) / 4), (x + L, y + p.L(95) / 4), (x, y + p.L(8) / 4)],
              fill=int(64 * k))
    d.ellipse((x + L * 0.25, y + p.L(40) / 4, x + L * 1.0, y + p.L(110) / 4), fill=int(40 * k))
    lay = lay.filter(ImageFilter.GaussianBlur(p.L(18) / 4)).resize((SW, SH), Image.BILINEAR)
    white = Image.new("RGB", (SW, SH), (225, 232, 240))
    img.paste(white, (0, 0), lay)


def road_world(img, p, t, world_x, beam_x0, beam_x1, sign_specs):
    """Night sky, trees (parallax), road, roadside props. world_x = distance travelled."""
    p.rect(-200, -200, W + 200, ROAD_TOP, fill=SKY)
    rng = random.Random(11)
    for _ in range(46):
        sx, sy = rng.uniform(30, W - 30), rng.uniform(300, 980)
        tw = 0.55 + 0.45 * math.sin(t * rng.uniform(1.0, 2.6) + rng.uniform(0, 6))
        p.circle(sx - (world_x * 0.01) % 2, sy, rng.choice((1.6, 2.0, 2.6)), fill=fade(SLATE, tw, SKY))
    moon(p, 790, 470, 34, (226, 232, 238), SKY)
    # far tree line
    off = world_x * 0.22
    for i in range(-2, 14):
        bx = i * 120 - (off % 120)
        r2 = random.Random(int((i + off // 120) * 7919) & 0xFFFF)
        tree(p, bx, ROAD_TOP + 2, r2.uniform(130, 210), TREE_FAR, r2.choice((0, 1, 1, 2)))
    p.rect(-200, ROAD_TOP - 30, W + 200, ROAD_TOP, fill=TREE_FAR)
    # mid trees (few, well defined)
    off = world_x * 0.55
    for i in range(-2, 8):
        bx = i * 260 - (off % 260)
        r2 = random.Random(int((i + off // 260) * 104729) & 0xFFFF)
        tree(p, bx + r2.uniform(-40, 40), ROAD_TOP + 4, r2.uniform(230, 330), TREE_MID, r2.choice((0, 1)))
    # roadside props on the far shoulder (move with the road)
    for spec in sign_specs:
        sx = spec["x"] - world_x
        if -300 < sx < W + 300:
            lit = 0.35
            if beam_x0 < sx < beam_x1:
                lit = 1.0 - 0.55 * abs((sx - (beam_x0 + beam_x1) / 2) / ((beam_x1 - beam_x0) / 2))
            spec["draw"](p, sx, lit)
    # road
    p.rect(-200, ROAD_TOP, W + 200, ROAD_BOT, fill=ROAD)
    p.line([(-50, ROAD_TOP), (W + 50, ROAD_TOP)], fill=(44, 52, 62), width=3, round_caps=False)
    p.line([(-50, ROAD_BOT), (W + 50, ROAD_BOT)], fill=(44, 52, 62), width=3, round_caps=False)
    off = world_x % 140
    for i in range(-1, 10):
        x0 = i * 140 - off
        p.line([(x0, 1186), (x0 + 70, 1186)], fill=(58, 66, 76), width=5, round_caps=False)
    # foreground grass/bushes (fastest parallax, darkest)
    p.rect(-200, ROAD_BOT, W + 200, H + 200, fill=GRASS_FG)
    off = world_x * 1.35
    for i in range(-2, 9):
        bx = i * 170 - (off % 170)
        r2 = random.Random(int((i + off // 170) * 15485863) & 0xFFFF)
        p.ellipse(bx, ROAD_BOT + 26, r2.uniform(60, 110), r2.uniform(26, 44), fill=(12, 15, 19))
        for j in range(5):
            gx = bx + r2.uniform(-60, 60)
            p.line([(gx, ROAD_BOT + 30), (gx + r2.uniform(-10, 10), ROAD_BOT - r2.uniform(14, 40))],
                   fill=(14, 17, 22), width=4)


def sign_cambira(p, x, lit):
    c = fade(WHITE, lit, SKY)
    p.rect(x - 4, 940, x + 4, ROAD_TOP + 2, fill=fade(MID, lit, SKY))
    p.rect(x - 150, 838, x + 150, 958, r=12, fill=fade(DARK_SLATE, max(0.6, lit), SKY), outline=c, width=4)
    p.text("CAMBIRA", x, 884, 46, 800, c, spacing=3)
    p.text("PARANÁ", x, 930, 22, 700, fade(MID, lit, SKY), spacing=5)


def sign_aparecida(p, x, lit):
    c = fade(WHITE, lit, SKY)
    p.rect(x - 6, 950, x + 6, ROAD_TOP + 2, fill=fade(MID, lit, SKY))
    p.rect(x - 176, 832, x + 176, 968, r=12, fill=fade(DARK_SLATE, max(0.6, lit), SKY), outline=c, width=4)
    p.text("APARECIDA", x - 156, 878, 40, 800, c, "lm", spacing=2)
    p.text("700 KM", x + 156, 930, 34, 800, c, "rm", spacing=2)
    p.line([(x - 156, 930), (x - 70, 930)], fill=fade(MID, lit, SKY), width=4)
    p.poly([(x - 162, 930), (x - 146, 919), (x - 146, 941)], fill=fade(MID, lit, SKY))


def roadside_cross(p, x, lit):
    c = fade((206, 214, 222), lit, SKY)
    p.limb([(x, ROAD_TOP + 2), (x, 980)], 12, c)
    p.limb([(x - 38, 1012), (x + 38, 1012)], 11, c)
    for dx, dy in ((-22, ROAD_TOP - 8), (-12, ROAD_TOP - 14), (18, ROAD_TOP - 10), (26, ROAD_TOP - 4)):
        p.circle(x + dx, dy, 5, fill=fade(SLATE, lit, SKY))


SIGNS = [
    {"x": 1446, "draw": sign_cambira},          # reaches centre during "Cambira, no Paraná"
    {"x": 1960 + SPEED * 2.2, "draw": roadside_cross},       # lit by the headlights on "morreu"
    {"x": 2650 + SPEED * 2.2, "draw": sign_aparecida},        # passes on "chegar ao seu destino"
]


def world_at(t):
    """Distance travelled; the cabin insert (13.4–15.6) keeps the road moving off-screen."""
    return SPEED * (t - T_ROAD0)


def scene02_road(img, t, shot):
    fx = {}
    if shot == "s02a-estrada":
        s = 1.0
        truck_x = lerp(-560, 196, seg(t, 10.8, 12.3, ease_out))
    else:
        s = lerp(0.9, 1.0, seg(t, 15.6, 19.6))
        truck_x = 196 + 20 * seg(t, 15.6, 19.6)
    p = Pen(img, cam_s=s, cam_cy=1150)
    wx = world_at(t) + (0 if shot == "s02a-estrada" else SPEED * 0.0)
    bob = 1.6 * math.sin(t * 47) + 0.8 * math.sin(t * 13)
    hl = (truck_x + 386 + 204, 1150 + bob)
    road_world(img, p, t, wx, hl[0] + 30, hl[0] + 600, SIGNS)
    beam(img, hl, p, 1.0)
    truck(p, truck_x, t, bob)
    draw_chrome(Pen(img), "CAM 01  /  RODOVIA  ·  MADRUGADA")
    if shot == "s02c-estrada" and t > 19.35:
        fx["glitch"] = seg(t, 19.35, 19.6) * 0.8
    return fx


def scene02_cabin(img, t, t_change=14.56, label="CAM 02  /  CABINE"):
    """Framed in-cab feed: driver (cap) at the wheel, empty passenger seat, dash clock."""
    p = Pen(img)
    draw_chrome(p, label)
    x0, y0, x1, y1 = 84, 560, 932, 1360
    # windshield view
    p.rect(x0, y0, x1, y1, r=16, fill=(5, 7, 10))
    wy0, wy1 = y0 + 64, 1010
    p.rect(x0 + 40, wy0, x1 - 40, wy1, r=26, fill=SKY)
    hz = 820
    p.rect(x0 + 40, hz - 26, x1 - 40, hz, fill=TREE_FAR)
    for i, xx in enumerate((150, 230, 300, 720, 800, 870)):
        tree(p, xx, hz + 4, 150 + 30 * (i % 3), TREE_MID, i % 2)
    p.poly([(CX - 18, hz), (CX + 18, hz), (CX + 330, wy1), (CX - 330, wy1)], fill=ROAD)
    for i in range(6):
        u = ((t * 1.6 + i / 6.0) % 1.0)
        z0, z1 = u, min(1.0, u + 0.06)
        ya, yb = hz + (wy1 - hz) * z0 ** 2, hz + (wy1 - hz) * z1 ** 2
        p.poly([(CX - 2 - 10 * z0, ya), (CX + 2 + 10 * z0, ya), (CX + 2 + 10 * z1, yb), (CX - 2 - 10 * z1, yb)],
               fill=(70, 78, 88))
    moon(p, 790, 690, 22, (226, 232, 238), SKY)
    p.rect(x0 + 40, wy0, x1 - 40, wy1, r=26, outline=(30, 37, 46), width=10)
    # dashboard
    p.rect(x0 + 10, 1000, x1 - 10, 1100, r=20, fill=DARK_SLATE)
    p.line([(x0 + 30, 1002), (x1 - 30, 1002)], fill=SLATE, width=3)
    # dash clock 02:16 -> 02:17 on "história"
    p.rect(CX - 90, 1022, CX + 90, 1082, r=10, fill=(8, 10, 13), outline=SLATE, width=2)
    mm = "17" if t >= t_change else "16"
    colon = ":" if int(t * 2) % 2 == 0 else " "
    flash = 1.0 - 0.5 * (1 - seg(t, t_change, t_change + 0.35)) if t >= t_change else 0.82
    p.text("02" + colon + mm, CX, 1052, 44, 800, fade(WHITE, flash, (8, 10, 13)))
    # steering wheel (small correction turns)
    rot = 4.0 * math.sin(t * 1.7)
    wcx, wcy = 330, 1122
    p.ellipse(wcx, wcy, 122, 104, outline=WHITE, width=15)
    a = math.radians(rot)
    p.line([(wcx - 110 * math.cos(a), wcy - 110 * math.sin(a)), (wcx + 110 * math.cos(a), wcy + 110 * math.sin(a))],
           fill=MID, width=12)
    # seats (driver left, passenger right — empty)
    p.rect(206, 1170, 456, 1360, r=30, fill=SLATE)
    p.rect(572, 1170, 822, 1360, r=30, fill=SLATE)
    p.rect(642, 1100, 752, 1172, r=18, fill=SLATE)                     # passenger headrest
    p.line([(697, 1176), (697, 1350)], fill=(80, 91, 104), width=3)
    # driver seen from behind: shoulders, arms to the wheel, round head + cap
    p.rect(268, 1110, 392, 1196, r=30, fill=WHITE)
    lw = 18
    p.limb([(282, 1132), (238, 1094 - 18 * math.sin(a)), (224, 1072 - 20 * math.sin(a))], lw + 6, SLATE)
    p.limb([(282, 1132), (238, 1094 - 18 * math.sin(a)), (224, 1072 - 20 * math.sin(a))], lw, WHITE)
    p.limb([(378, 1132), (422, 1094 + 18 * math.sin(a)), (436, 1072 + 20 * math.sin(a))], lw + 6, SLATE)
    p.limb([(378, 1132), (422, 1094 + 18 * math.sin(a)), (436, 1072 + 20 * math.sin(a))], lw, WHITE)
    p.circle(330, 1066, 40, fill=WHITE)
    sx, sy = p.P(330, 1066)
    rr = p.L(40)
    p.d.chord((sx - rr * 1.05, sy - rr * 1.1, sx + rr * 1.05, sy + rr * 0.75), 180, 360, fill=MID)
    p.line([(296, 1060), (364, 1060)], fill=(140, 152, 166), width=3)
    # HUD
    secs = 58 + (t - 13.4) / (t_change - 13.4) * 2.0
    if t < t_change:
        tc = "02:16:%02d" % min(59, int(secs))
    else:
        tc = "02:17:%02d" % (int(t - t_change) % 60)
    cam_hud(p, x0, y0, x1, y1, label, tc, t)
    return {}


def scene03_transition(img, t):
    p = Pen(img)
    k = seg(t, 19.6, 19.95)
    # the last road frame dissolves into an old-tape signal
    scene02_road(img, 19.6, "s02c-estrada")
    dark = Image.new("RGB", (SW, SH), (10, 11, 12))
    img.paste(dark, (0, 0), Image.new("L", (SW, SH), int(200 * k)))
    if t > 19.75:
        p.text("REGISTRO ANTIGO", CX, 960, 34, 800, fade(MID, seg(t, 19.75, 19.9), (10, 11, 12)), spacing=6)
    return {"glitch": 0.9 * (1 - abs(t - 19.72) / 0.28), "grain": 2.5 * k, "tape": k}


# ----------------------------------------------------------------------------- finish
_Y, _X = np.mgrid[0:H, 0:W]
_SCAN = np.where((_Y % 2) == 0, 1.0, 0.90).astype(np.float32)[:, :, None]
_RX = (_X - W / 2) / (W / 2)
_RY = (_Y - H / 2) / (H / 2)
_VIG = np.clip(1.0 - 0.2 * (_RX ** 2 * 0.8 + _RY ** 2 * 0.7), 0.7, 1.0).astype(np.float32)[:, :, None]
_bm = Image.new("L", (W * 2, H * 2), 0)
ImageDraw.Draw(_bm).rounded_rectangle((12, 12, W * 2 - 12, H * 2 - 12), radius=64, fill=255)
_BEZEL = (np.array(_bm.resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0)[:, :, None]
del _bm


def crt(im1x, frame, fx, cut_twitch=0):
    if fx.get("shake"):
        im1x = im1x.transform(im1x.size, Image.AFFINE, (1, 0, fx["shake"][0], 0, 1, fx["shake"][1]))
    src = np.asarray(im1x, dtype=np.float32)
    small = im1x.resize((W // 4, H // 4), Image.BILINEAR)
    b1 = np.asarray(small.filter(ImageFilter.GaussianBlur(1.0)).resize((W, H), Image.BILINEAR), dtype=np.float32)
    b2 = np.asarray(small.filter(ImageFilter.GaussianBlur(3.2)).resize((W, H), Image.BILINEAR), dtype=np.float32)
    rng = np.random.default_rng(frame * 7 + 3)
    g = fx.get("glitch", 0.0)
    if cut_twitch:
        src = np.roll(src, cut_twitch, axis=1)
    if g > 0:
        src = src.copy()
        for _ in range(int(3 + 6 * g)):
            y0 = int(rng.uniform(0, H - 40))
            hh = int(rng.uniform(6, 60 * g + 8))
            src[y0:y0 + hh] = np.roll(src[y0:y0 + hh], int(rng.uniform(-40, 40) * g), axis=1)
    r = 0.65 * np.roll(src[:, :, 0], 3, axis=1) + 0.35 * np.roll(src[:, :, 0], 1, axis=1)
    gch = 0.8 * src[:, :, 1] + 0.2 * np.roll(src[:, :, 1], 1, axis=1)
    b = 0.68 * np.roll(src[:, :, 2], -3, axis=1) + 0.32 * np.roll(src[:, :, 2], -1, axis=1)
    out = np.stack([r, gch, b], axis=2) + b1 * 0.22 + b2 * 0.09
    # slow rolling brightness bar + grain
    yy = (frame * 6) % (H + 400) - 200
    band = 1.0 + 0.035 * np.exp(-((np.arange(H) - yy) / 90.0) ** 2)[:, None, None]
    out = out * band
    gamt = 4.5 * (1.0 + fx.get("grain", 0.0))
    out += rng.normal(0, gamt, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1).astype(np.float32)
    if fx.get("tape", 0) > 0:
        ty = int((frame * 37) % H)
        out[ty:ty + 40] += rng.normal(30, 40, (min(40, H - ty), W, 1)).astype(np.float32) * fx["tape"]
    if fx.get("flicker"):
        out *= 1.0 + 0.045 * fx["flicker"] * rng.uniform(-1, 1)
    if fx.get("scratch"):
        for _ in range(int(rng.integers(0, 3))):
            x = int(rng.uniform(40, W - 40))
            out[:, x:x + 2] += 26 * fx["scratch"]
    out = out * _SCAN * _VIG * _BEZEL
    if fx.get("blackout"):
        out[:] = 0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def draw_caption(im1x, t):
    for c in TL.CUES:
        if c["start"] <= t < c["end"]:
            k = min(seg(t, c["start"], c["start"] + 0.08), 1 - seg(t, c["end"] - 0.08, c["end"]))
            d = ImageDraw.Draw(im1x)
            f = font(CAP_SIZE, 600, ss=1)
            txt = c["text"]
            # soft dark under-shadow for legibility over the picture
            for dx, dy in ((0, 3), (2, 3), (-2, 3)):
                d.text((CX + dx, CAP_Y + dy), txt, font=f, fill=fade((0, 0, 0), k), anchor="mm")
            d.text((CX, CAP_Y), txt, font=f, fill=mix((0, 0, 0), WHITE, k), anchor="mm")
            return


# ----------------------------------------------------------------------------- frame
CUT_FRAMES = {int(round(s["start"] * FPS)) for s in TL.SHOTS[1:]}


def render_frame(f):
    t = f / FPS
    img = Image.new("RGB", (SW, SH), BG)
    shot = next((s for s in TL.SHOTS if s["start"] <= t < s["end"]), TL.SHOTS[-1])["id"]
    if shot == "s01a-sem-sinal":
        fx = scene01_nosignal(img, t)
    elif shot == "s01b-arquivo":
        fx = scene01_archive(img, t)
        if t < 1.45:   # scan-in reveal: content appears top-to-bottom
            y = int(SH * seg(t, 1.0, 1.45))
            ImageDraw.Draw(img).rectangle((0, y, SW, SH), fill=BG)
            ImageDraw.Draw(img).rectangle((0, y - 4 * SS, SW, y), fill=MID)
        if t > 10.66:
            fx["glitch"] = 0.7
    elif shot == "s02b-cabine":
        fx = scene02_cabin(img, t)
    elif shot.startswith("s02"):
        fx = scene02_road(img, t, shot)
    else:
        import scenes2
        fx = scenes2.draw(img, t, shot)
    im1 = img.resize((W, H), Image.LANCZOS)
    tw = 5 if f in CUT_FRAMES else (-2 if (f - 1) in CUT_FRAMES else 0)
    out = crt(im1, f, fx, tw)
    if not fx.get("blackout"):
        draw_caption(out, t)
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
    ap.add_argument("--frames", default="")
    a = ap.parse_args()
    if a.frames:
        for tt in a.frames.split(","):
            fr = int(round(float(tt) * FPS))
            render_frame(fr).save(os.path.join(os.path.dirname(a.out), f"frame_{float(tt):06.2f}.png"))
        return
    f0, f1 = int(round(a.start * FPS)), int(round(a.end * FPS))
    n = a.workers
    step = math.ceil((f1 - f0) / n)
    tmp = os.path.dirname(a.out)
    jobs = [(f0 + i * step, min(f1, f0 + (i + 1) * step), os.path.join(tmp, f"_part{i}.mp4")) for i in range(n)
            if f0 + i * step < f1]
    with Pool(n) as pool:
        parts = pool.map(render_range, jobs)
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
