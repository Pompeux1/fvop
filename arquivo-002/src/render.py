#!/usr/bin/env python3
"""ARQUIVO 002 — O CURUPIRA · project-local B3 (Retro TV) renderer, native 9:16 (engine shared with ARQUIVO 001).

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
        a, b = self.P(min(x0, x1), min(y0, y1))
        c, e = self.P(max(x0, x1), max(y0, y1))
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
    p.text("ARQUIVO 002  /  CURUPIRA", SAFE_L + 8, SAFE_T + 30, 21, 700, fade(DIM, k), "lm")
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
    if shot == "a01-sem-sinal":
        fx = scene01_nosignal(img, t)
    else:
        import scenes002
        fx = scenes002.draw(img, t, shot)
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
