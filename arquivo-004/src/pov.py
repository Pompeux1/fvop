"""BACKROOMS: preview A, first person (POV). Every frame is raycast; overlays are drawn at 1x.

Beats: stockroom, the wall gives way (noclip), black, eyes open on the carpet, standing up, the
endless yellow rooms, the legend (title), a glimpse of something far away, hours of walking, wet
bare footprints, the lights dying behind you one by one, the run, the junction (dark corridor /
door), the choice card.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
import ray
import tl
from look import W, H, ANTON, INTER, lerp, seg, smooth, ease_out, ease_in, clamp, mix, font

T = tl.Timeline("pov")
w, we = T.w, T.we
PI = math.pi

_C = {}


def lvl():
    if "lvl" not in _C:
        wd = ray.level0()
        footprints(wd)
        _C["lvl"] = wd
        _C["stock"] = ray.stockroom()
        _C["ent"] = entity_img()
        _C["eyes"] = eyes_img()
    return _C["lvl"]


# ============================================================================ assets
def footprints(wd):
    """Wet bare footprints on the carpet, from x=21 to the junction, then they stop."""
    im = Image.fromarray((wd.decal * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    D = ray.DRES
    x = 20.6
    k = 0
    while x < 42.2:
        side = 1 if k % 2 else -1
        cx, cy = x * D, (24.5 + side * 0.11) * D
        L, Wd = 0.26 * D, 0.1 * D
        d.ellipse((cx - L * 0.5, cy - Wd * 0.55, cx + L * 0.25, cy + Wd * 0.55), fill=120)       # heel to arch
        d.ellipse((cx + L * 0.05, cy - Wd * 0.75, cx + L * 0.5, cy + Wd * 0.75), fill=110)       # ball
        for j in range(5):
            ty = cy + side * (-Wd * 0.7 + j * Wd * 0.34)
            r = (0.05 - j * 0.006) * D
            d.ellipse((cx + L * 0.55 - r, ty - r, cx + L * 0.55 + r, ty + r), fill=110)
        x += 0.46
        k += 1
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    wd.decal = np.asarray(im, np.float32) / 255.0


def entity_img():
    """Something tall and thin: too-long arms, small head, hunched under the ceiling."""
    Wd, Hd = 300, 940
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (14, 11, 6, 255)
    cx = Wd / 2
    d.polygon([(cx - 40, 300), (cx + 40, 300), (cx + 30, 560), (cx - 30, 560)], fill=c)          # torso
    d.ellipse((cx - 60, 230, cx + 60, 330), fill=c)                                               # shoulders
    d.ellipse((cx - 34, 120, cx + 34, 230), fill=c)                                               # head
    for sd in (-1, 1):
        d.line([(cx + sd * 48, 270), (cx + sd * 78, 520), (cx + sd * 70, 800)], fill=c, width=22)  # arms
        for k in range(4):
            d.line([(cx + sd * 70, 800), (cx + sd * (60 + k * 8), 870 + k * 4)], fill=c, width=6)
        d.line([(cx + sd * 18, 550), (cx + sd * 30, 740), (cx + sd * 22, Hd - 6)], fill=c, width=26)  # legs
    return im


def eyes_img():
    im = Image.new("RGBA", (300, 940), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for sd in (-1, 1):
        d.ellipse((150 + sd * 16 - 7, 168 - 4, 150 + sd * 16 + 7, 168 + 4), fill=(255, 250, 220, 255))
    return im.filter(ImageFilter.GaussianBlur(1.0))


# ============================================================================ camera
def kf(t, keys):
    """Smooth piecewise interpolation through [(time, {param: value}), ...]; params carry forward."""
    keys = sorted(keys, key=lambda k: k[0])
    full = []
    cur = {}
    for tk, dct in keys:
        cur = dict(cur, **dct)
        full.append((tk, dict(cur)))
    if t <= full[0][0]:
        return dict(full[0][1])
    for (t0, a), (t1, b) in zip(full, full[1:]):
        if t0 <= t < t1:
            u = smooth((t - t0) / max(1e-6, t1 - t0))
            return {k: lerp(a[k], b.get(k, a[k]), u) for k in a}
    return dict(full[-1][1])


STAND = 0.6
# ---- cue times
T_FALL = w(11)
T_BLACK = we(13) + 0.18
T_WAKE = T.segs[1]["t"] - 0.45
T_ROUND0, T_ROUND1 = w(31), w(38) + 0.5
T_TITLE = w(45) - 0.05
T_LOOK = w(70)
T_WHIP = w(75)
T_MONT = w(78)
T_PRINTS = w(82)
T_TURN = w(96)
T_OFF0, T_OFF1 = w(103) - 0.25, w(106) + 0.7
T_ENT = w(108)
T_RUN0 = w(112) + 0.05
T_RUN1 = w(116)
T_LEFT = w(117)
T_RIGHT = w(125)
T_CARD = w(138) - 0.25


def run_x(t):
    return lerp(23.6, 42.5, seg(t, T_RUN0 + 0.3, T_RUN1, lambda u: u * u * (3 - 2 * u)))


def camera(t):
    """Returns (world_name, cam, extras)."""
    ex = {}
    if t < T_BLACK:
        c = kf(t, [(0, dict(x=7.2, y=6.0, ang=0.0, z=STAND, pitch=-10, roll=0.0, fov=52)),
                   (w(1), dict(x=7.0)),
                   (w(6), dict(x=3.1, pitch=20, roll=1.0)),
                   (w(10), dict(x=2.5, pitch=60, roll=2.5)),
                   (T_FALL + 0.1, dict(x=2.25, pitch=150, roll=5)),
                   (T_BLACK, dict(x=2.08, pitch=520, z=0.45, roll=14))])
        b = math.sin(t * 1.3) * 0.004
        c["z"] += b
        return "stock", c, ex
    if t < T_WAKE:
        return "black", None, ex
    if t < T_ROUND0:
        c = kf(t, [(T_WAKE, dict(x=10.3, y=24.5, ang=0.45, z=0.07, pitch=660, roll=-14, fov=52)),
                   (w(26), dict(ang=0.62, pitch=610, roll=-11)),
                   (w(28), dict(z=0.3, pitch=260, roll=-5, ang=0.4)),
                   (w(30) + 0.2, dict(z=STAND, pitch=-50, roll=0, ang=0.2))])
        return "lvl", c, ex
    if t < w(39):
        u = seg(t, T_ROUND0, T_ROUND1)
        c = dict(x=10.3, y=24.5, ang=0.2 + (2 * PI - 0.2) * u, z=STAND + 0.004 * math.sin(t * 2), pitch=-60, roll=0, fov=52)
        return "lvl", c, ex
    if t < T_MONT:
        walk = 1 - seg(t, w(64), w(66))
        x = lerp(10.3, 18.6, seg(t, w(39), w(66), lambda u: u))
        ph = (t - w(39)) * 5.2
        c = kf(t, [(w(39), dict(ang=0.0, pitch=-60, roll=0)), (T_LOOK, dict(ang=0.0)), (T_LOOK + 0.9, dict(ang=0.62, pitch=-4)),
                   (T_WHIP, dict(ang=0.62)), (T_WHIP + 0.25, dict(ang=0.0, pitch=-60))])
        c.update(x=x, y=24.5 + 0.03 * math.sin(ph / 2) * walk, z=STAND + 0.012 * math.sin(ph) * walk, fov=52)
        c["roll"] = 0.6 * math.sin(ph / 2) * walk
        if T_WHIP <= t < T_WHIP + 0.5:
            ex["shake"] = (4 * math.sin(t * 70), 2)
        # the glimpse: something crosses far away while you look
        if T_LOOK + 0.5 < t < T_WHIP + 0.1:
            u = seg(t, T_LOOK + 0.5, T_WHIP, lambda q: q)
            ex["sprites"] = [("ent", lerp(20.6, 23.4, u), 28.0, 0.97, 1.0)]
        return "lvl", c, ex
    if t < T_PRINTS:
        n = int((t - T_MONT) / ((T_PRINTS - T_MONT) / 3))
        spots = [(14.2, 23.5, -0.5), (31.0, 25.5, 0.6), (17.0, 24.5, 0.15)]
        x, y, a = spots[min(n, 2)]
        ph = t * 5.2
        c = dict(x=x + (t - T_MONT) * 0.25, y=y, ang=a, z=STAND + 0.012 * math.sin(ph), pitch=-12, roll=0.5 * math.sin(ph / 2), fov=52)
        ex["hours"] = ["+3 HORAS", "+7 HORAS", "+12 HORAS"][min(n, 2)]
        ex["cut_k"] = ((t - T_MONT) % ((T_PRINTS - T_MONT) / 3))
        return "lvl", c, ex
    if t < T_TURN:
        walk = seg(t, w(89), w(90))
        x = lerp(21.0, 22.6, seg(t, w(89), T_TURN, lambda u: u))
        ph = t * 4.6
        c = kf(t, [(T_PRINTS, dict(pitch=-470)), (w(88), dict(pitch=-430)), (w(91), dict(pitch=-40)), (T_TURN, dict(pitch=-20))])
        c.update(x=x, y=24.5, ang=0.0, z=STAND + 0.01 * math.sin(ph) * walk, roll=0.4 * math.sin(ph / 2) * walk, fov=52)
        return "lvl", c, ex
    if t < T_RUN0 + 0.3:
        c = kf(t, [(T_TURN, dict(ang=0.0, pitch=-20)), (T_TURN + 1.1, dict(ang=PI, pitch=-6)),
                   (T_RUN0, dict(ang=PI)), (T_RUN0 + 0.3, dict(ang=2 * PI, pitch=-10))])
        c.update(x=22.6, y=24.5, z=STAND + 0.003 * math.sin(t * 9), roll=0.0, fov=52)
        if t >= T_ENT - 0.4:
            u = seg(t, w(110), T_RUN0 + 0.3, lambda q: q * q)
            ex["sprites"] = [("ent", lerp(19.0, 21.0, u), 24.5, 0.97, 1.0)]
        if t >= T_RUN0:
            ex["blur_turn"] = 1
        return "lvl", c, ex
    if t < T_RUN1 + 0.25:
        x = run_x(t)
        ph = (t - T_RUN0) * 13
        c = dict(x=x, y=24.5 + 0.04 * math.sin(ph / 2), ang=0.0, z=STAND + 0.03 * math.sin(ph), pitch=-10 + 18 * math.sin(ph),
                 roll=1.8 * math.sin(ph / 2), fov=lerp(52, 60, seg(t, T_RUN0, T_RUN0 + 0.8) * (1 - seg(t, T_RUN1 - 0.4, T_RUN1 + 0.2))))
        ex["run"] = 1
        return "lvl", c, ex
    if t < T_CARD:
        c = kf(t, [(T_RUN1 + 0.25, dict(ang=0.0, pitch=-6)), (T_LEFT, dict(ang=0.0)), (T_LEFT + 0.55, dict(ang=-PI / 2, pitch=-4)),
                   (T_RIGHT, dict(ang=-PI / 2)), (T_RIGHT + 0.7, dict(ang=PI / 2, pitch=-8))])
        br = 0.012 * math.sin(t * 3.2)
        c.update(x=42.5, y=24.5, z=STAND - 0.02 + br, roll=0.0, fov=52)
        if T.door(0) <= t < T.door(6) + 0.6:
            ex["shake"] = (2.5 * math.sin(t * 40), 1.2 * math.sin(t * 33))
        return "lvl", c, ex
    return "card", None, ex


# ============================================================================ lights
_OFF = {}


def light_off_times():
    if "off" in _OFF:
        return _OFF["off"]
    wd = lvl()
    off = np.full(len(wd.lights), 1e9, np.float32)
    xmin = 2.0
    ts = np.arange(T_RUN0, T_RUN1 + 1.0, 0.02)
    xs = np.array([run_x(t) for t in ts])
    for i, (lx, ly) in enumerate(wd.lights):
        if lx < 16.0:
            off[i] = lerp(T_OFF0, T_OFF1, (lx - xmin) / (16.0 - xmin))
        elif lx < 23.0:
            off[i] = T_RUN0 + 0.25 + (23.0 - lx) * 0.03
        elif lx < 39.0:
            j = np.searchsorted(xs, lx + 2.6)
            off[i] = ts[min(j, len(ts) - 1)]
    _OFF["off"] = off
    return off


def intensities(t):
    wd = lvl()
    n = len(wd.lights)
    rng = np.random.default_rng(int(t * 30) * 13 + 5)
    I = np.full(n, 1.0, np.float32)
    I *= 0.97 + 0.03 * np.sin(t * 120 + np.arange(n))                   # mains hum shimmer
    flick = (np.arange(n) * 7 + int(t * 3)) % 97 == 0
    I[flick] *= rng.uniform(0.2, 0.9, int(flick.sum()))
    off = light_off_times()
    dying = np.clip((t - off) / 0.12, 0, 1)
    pop = (t >= off - 0.12) & (t < off) & (rng.random(n) < 0.5)          # a stutter before going out
    I = I * (1 - dying)
    I[pop] *= 0.3
    # overhead flicker when "as lâmpadas zumbem"
    if w(29) <= t < w(30) + 0.6:
        I *= 0.75 + 0.25 * (math.sin(t * 47) > -0.2)
    return I


# ============================================================================ frame
def raycast(t, wname, c, ex):
    if wname == "stock":
        wd = _C["stock"] if "stock" in _C else (lvl() and _C["stock"])
        I = np.full(len(wd.lights), 2.4, np.float32)
        if w(9) <= t < w(10) + 0.4:
            I *= 0.4 + 0.6 * (math.sin(t * 61) > 0)
        return ray.render(wd, c, I, fogk=0.22)
    wd = lvl()
    I = intensities(t)
    spr = []
    for (name, sx, sy, h, a) in ex.get("sprites", []):
        spr.append({"x": sx, "y": sy, "h": h, "img": _C[name], "alpha": a})
        spr.append({"x": sx, "y": sy, "h": h, "img": _C["eyes"], "alpha": a, "emissive": True})
    return ray.render(wd, c, I, sprites=spr, fogk=0.15)


def to_1x(arr, c):
    im = Image.fromarray(arr)
    roll = c.get("roll", 0.0) if c else 0.0
    if abs(roll) > 0.05:
        im = im.rotate(roll, resample=Image.BICUBIC)
        sc = 1 + abs(math.sin(math.radians(roll))) * 1.2
        ww, hh = im.size
        cw, ch = ww / sc, hh / sc
        im = im.crop(((ww - cw) / 2, (hh - ch) / 2, (ww + cw) / 2, (hh + ch) / 2))
    return im.resize((W, H), Image.BICUBIC)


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


def eyelids(im, k):
    """k=1 closed, 0 open."""
    if k <= 0.001:
        return im
    d = ImageDraw.Draw(im)
    h = (H / 2 + 120) * k
    d.ellipse((-300, -2 * H + h * 2 - 200, W + 300, h), fill=(0, 0, 0))
    d.ellipse((-300, H - h, W + 300, 3 * H - h * 2 + 200), fill=(0, 0, 0))
    return im


def text_c(im, s, y, size, fill, path=ANTON, spacing=0, stroke=0):
    d = ImageDraw.Draw(im)
    f = font(path, size, ss=1)
    if spacing:
        widths = [f.getlength(ch) + spacing for ch in s]
        x = W / 2 - (sum(widths) - spacing) / 2
        for ch, wc in zip(s, widths):
            d.text((x, y), ch, font=f, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += wc
    else:
        d.text((W / 2, y), s, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0))


def heart(d, cx, cy, r, fill):
    d.ellipse((cx - r, cy - r * 0.8, cx, cy + r * 0.2), fill=fill)
    d.ellipse((cx, cy - r * 0.8, cx + r, cy + r * 0.2), fill=fill)
    d.polygon([(cx - r * 0.97, cy - 0.1 * r), (cx + r * 0.97, cy - 0.1 * r), (cx, cy + r * 1.05)], fill=fill)


def bubble(d, cx, cy, r, fill):
    d.rounded_rectangle((cx - r, cy - r * 0.75, cx + r, cy + r * 0.55), radius=r * 0.4, fill=fill)
    d.polygon([(cx - r * 0.45, cy + r * 0.4), (cx - r * 0.75, cy + r * 1.0), (cx - r * 0.05, cy + r * 0.45)], fill=fill)


def card(t, frame):
    """Split choice card: top = the dark corridor (like), bottom = the door (comment)."""
    if "card" not in _C:
        wd = lvl()
        I = intensities(T_CARD)
        top = ray.render(wd, dict(x=42.5, y=24.9, ang=-PI / 2, z=STAND, pitch=-40, fov=60), I)
        bot = ray.render(wd, dict(x=42.5, y=24.3, ang=PI / 2, z=STAND, pitch=-40, fov=60), I)
        def crop(a):
            im = Image.fromarray(a)
            y0 = (ray.RH - 627) // 2 + 40
            return im.crop((0, y0, ray.RW, y0 + 627)).resize((W, 940), Image.BICUBIC)
        _C["card"] = (crop(top), crop(bot))
    top, bot = _C["card"]
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = seg(t, T_CARD, T_CARD + 0.5)
    zt = 1 + 0.03 * seg(t, T_CARD, T.DURATION, lambda u: u)
    for j, (pane, y0) in enumerate(((top, 0), (bot, 980))):
        p = pane.resize((int(W * zt), int(940 * zt)), Image.BICUBIC)
        p = p.crop(((p.size[0] - W) // 2, (p.size[1] - 940) // 2, (p.size[0] - W) // 2 + W, (p.size[1] - 940) // 2 + 940))
        im.paste(p, (0, y0))
    im = Image.blend(Image.new("RGB", (W, H)), im, k)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    # labels
    ka = seg(t, w(142) - 0.1, w(142) + 0.3)
    kb = seg(t, w(147) - 0.1, w(147) + 0.3)
    hot = (255, 70, 90)
    if ka > 0:
        heart(d, 160, 760, 54, mix((0, 0, 0), hot, ka))
        d.text((240, 735), "CURTIU", font=font(ANTON, 92, ss=1), fill=mix((0, 0, 0), (255, 255, 255), ka), anchor="lm",
               stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 822), "CORRE PRO ESCURO", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), ka),
               anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    if kb > 0:
        bubble(d, 160, 1130, 54, mix((0, 0, 0), (90, 170, 255), kb))
        d.text((240, 1105), "COMENTE “PORTA”", font=font(ANTON, 84, ss=1), fill=mix((0, 0, 0), (255, 255, 255), kb),
               anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 1190), "ABRE A PORTA", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), kb),
               anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    # countdown 3-2-1 in the seam, then "PARTE 2"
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


def frame_image(t, frame):
    wname, c, ex = camera(t)
    fx = {"warm": True, "bloom": 0.75, "grain": 1.0}
    nocap = False
    if wname == "black":
        im = Image.new("RGB", (W, H), (0, 0, 0))
        fx["grain"] = 0.6
    elif wname == "card":
        im = card(t, frame)
        nocap = True
        fx["bloom"] = 0.5
    else:
        if ex.get("run") or ex.get("blur_turn"):
            acc = None
            dt = 1 / 90
            for k in range(3):
                wn2, c2, ex2 = camera(t - k * dt)
                a = raycast(t - k * dt, wn2, c2, ex2).astype(np.float32) if wn2 == wname else None
                if a is None:
                    continue
                acc = a if acc is None else acc + a
                n = k + 1
            arr = (acc / n).astype(np.uint8)
        else:
            arr = raycast(t, wname, c, ex)
        im = to_1x(arr, c)
        if ex.get("shake"):
            fx["shake"] = ex["shake"]
        if ex.get("run"):
            fx["shake"] = (3 * math.sin(t * 31), 3 * math.cos(t * 27))
    # ---- per-beat overlays
    if wname == "stock" and t >= T_FALL:
        im = glitch(im, seg(t, T_FALL, T_BLACK - 0.1), frame)
        if t > T_BLACK - 0.22:
            fx["flash"] = 0.8 * (1 - seg(t, T_BLACK - 0.22, T_BLACK))
    if T_WAKE <= t < T_ROUND0:
        k = 1 - seg(t, T_WAKE, T_WAKE + 0.9)
        b = w(21)
        if b - 0.05 <= t < b + 0.35:
            k = max(k, 1 - abs(t - (b + 0.12)) / 0.17)
        im = eyelids(im, clamp(k))
        fx["blur"] = 6 * (1 - seg(t, T_WAKE, T_WAKE + 2.4))
    if T_TITLE <= t < T_TITLE + 2.6:
        kk = seg(t, T_TITLE, T_TITLE + 0.25) * (1 - seg(t, T_TITLE + 2.1, T_TITLE + 2.6))
        jit = (np.random.default_rng(frame).random() < 0.25) * 8
        img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        text_c(img2, "BACKROOMS", 560 + jit, 150, (255, 248, 220, int(255 * kk)), spacing=10, stroke=0)
        text_c(img2, "NÍVEL 0", 690, 62, (255, 214, 120, int(255 * kk)), path=ANTON, spacing=14)
        im = Image.alpha_composite(im.convert("RGBA"), img2).convert("RGB")
    if "hours" in ex:
        text_c(im, ex["hours"], 330, 76, (255, 240, 200), path=ANTON, spacing=4, stroke=4)
        if ex["cut_k"] < 0.08:
            fx["flash"] = 0.25
    if wname == "lvl" and T_TURN <= t < T_RUN0 + 0.3:
        fx["bloom"] = 0.6
    if t >= T.DURATION - 0.35:
        fx["fade"] = seg(t, T.DURATION - 0.35, T.DURATION)
    return im, fx, nocap


def render_frame(f):
    t = f / look.FPS
    im, fx, nocap = frame_image(t, f)
    out = look.finish(im, f, fx)
    if not nocap:
        look.captions(out, t, T.chunk_at(t))
    return out
