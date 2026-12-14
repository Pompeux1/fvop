"""BACKROOMS, PARTE 1: the complete POV episode (about 2:40), interactive ending.

Beats: hook (a flash-forward: the hum, the lights behind you, the dark, the door, the title), the
stockroom at 02:40, the wall gives way, black, eyes open on the carpet, the phone (no service, the clock
stuck at 02:40), your own shout and the echo that comes back too late, the empty rooms, the X you scratch
in the wallpaper, the legend (title), the glimpse, the echo that takes one more step, hours, the X again
and a second one you did not make, 3% battery, wet bare footprints, the lights dying, "Corre.", the
junction, a voice behind the door (yours), the choice card.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
import pov
import ray
import tl
from look import W, H, ANTON, INTER, lerp, seg, smooth, ease_out, ease_in, clamp, mix, font
from pov import kf, to_1x, glitch, eyelids, text_c, heart, bubble

T = tl.Timeline("full")
PI = math.pi
STAND = 0.6


def A(i):
    return T.w(i, "full_a")


def B(i):
    return T.w(i, "full_b")


def C(i):
    return T.w(i, "full_c")


def Ae(i):
    return T.we(i, "full_a")


def Be(i):
    return T.we(i, "full_b")


def Ce(i):
    return T.we(i, "full_c")


def S(n):
    return T.segs[n]["t"]


def Se(n):
    sg = T.segs[n]
    return sg["t"] + (sg["b"] - sg["a"]) / sg["tempo"]


_C = {}


def lvl():
    if "lvl" not in _C:
        wd = ray.level0()
        pov.footprints(wd)
        _C["lvl"] = wd
        _C["stock"] = ray.stockroom()
        _C["ent"] = pov.entity_img()
        _C["eyes"] = pov.eyes_img()
    return _C["lvl"]


# ============================================================================ cue times
H_WHIP = A(7) - 0.05            # "não olha pra trás"
H_DARK = A(11) - 0.1            # "Daqui a pouco ... o escuro"
H_DOOR = A(22) - 0.05           # "e uma porta"
H_TITLE = A(25) - 0.1           # "E quem decide é você." + title
T_STOCK = S(2) - 0.5
T_LEAN = A(62)
T_FALL = A(70) + 0.25
T_BLACK = Ae(76) + 0.2
T_WAKE = S(5) - 0.45
T_STANDUP = A(89)
T_PHONE = A(94) + 0.15
T_PHONE_DOWN = Se(6) + 0.15
T_SHOUT = S(7) - 0.3
T_WALK1 = S(9) - 0.3
T_X = S(10) - 0.25
T_XS1, T_XS2 = B(19), B(21) + 0.1     # the two strokes
T_SEGUE = B(31)
T_LEGEND = S(11) - 0.3
T_TITLE = B(47) - 0.05
T_LOOK = B(70)
T_WHIP = B(78)
T_ECHO = S(13) - 0.3
T_STOP = B(88) + 0.1
T_ECHOSTEP = Se(13) + 0.55          # the extra step (sound) in the silence
T_LOOKBACK = S(14)
T_MONT = Se(14) + 0.1
T_XAGAIN = S(15) - 0.05
T_TWO = B(111) - 0.2
T_PUSH2 = S(17)
T_BATT = S(18) - 0.35
T_PRINTS = C(7)
T_TURN = C(21)
T_OFF0, T_OFF1 = C(28) - 0.25, C(31) + 0.7
T_ENT = C(33)
T_RUN0 = C(38) - 0.1
T_RUN1 = C(42)
T_LEFT = C(43)
T_RIGHT = C(51)
T_TOWARD = C(59)
T_SUA = C(68)
T_CARD = C(71) - 0.25

XW = dict(x=28.5, y_wall=23.0)      # the pillar face where the X's are
X1 = (28.36, 0.56, 0.10)            # (x on wall, height, half-size)
X2 = (28.70, 0.86, 0.15)


def run_x(t):
    return lerp(23.6, 42.5, seg(t, T_RUN0 + 0.3, T_RUN1, lambda u: u * u * (3 - 2 * u)))


def walk(c, t, ph_rate=5.2, k=1.0):
    ph = t * ph_rate
    c["z"] = c.get("z", STAND) + 0.012 * math.sin(ph) * k
    c["roll"] = c.get("roll", 0.0) + 0.6 * math.sin(ph / 2) * k
    return c


# ============================================================================ camera
def camera(t):
    ex = {}
    # ---------------- hook
    if t < H_WHIP:
        c = dict(x=lerp(29.0, 30.4, seg(t, 0, H_WHIP, lambda u: u)), y=24.5, ang=0.0, z=STAND, pitch=-50, roll=0.0, fov=52)
        ex["hook"] = 1
        return "lvl", c, ex
    if t < H_DARK:
        c = kf(t, [(H_WHIP, dict(ang=0.0)), (H_WHIP + 0.35, dict(ang=PI))])
        c.update(x=30.4, y=24.5, z=STAND, pitch=-30, roll=0.0, fov=52)
        if t < H_WHIP + 0.4:
            ex["blur_turn"] = 1
        ex["hook"] = 2
        ex["sprites"] = [("ent", 27.2, 24.5, 0.97, seg(t, H_WHIP + 0.35, H_WHIP + 0.6))]
        return "lvl", c, ex
    if t < H_DOOR:
        c = dict(x=42.5, y=lerp(24.95, 24.55, seg(t, H_DARK, H_DOOR, lambda u: u)), ang=-PI / 2, z=STAND, pitch=-40, roll=0, fov=56)
        ex["hook"] = 3
        return "lvl", c, ex
    if t < H_TITLE:
        c = dict(x=42.5, y=lerp(24.2, 24.6, seg(t, H_DOOR, H_TITLE, lambda u: u)), ang=PI / 2, z=STAND, pitch=-40, roll=0, fov=56)
        ex["hook"] = 4
        return "lvl", c, ex
    if t < T_STOCK:
        return "title", None, ex
    # ---------------- stockroom
    if t < T_BLACK:
        c = kf(t, [(T_STOCK, dict(x=20.0, y=6.0, ang=PI, z=STAND, pitch=-30, roll=0.0, fov=52)),
                   (A(43), dict(ang=PI)), (A(44) + 0.2, dict(ang=PI + 1.3, pitch=-20)), (A(47), dict(ang=PI + 1.3)),
                   (A(47) + 0.8, dict(ang=PI, pitch=-30)),
                   (A(55), dict(pitch=10)),
                   (T_LEAN - 0.3, dict(x=3.4, ang=PI)), (T_LEAN + 0.9, dict(x=2.9, ang=2 * PI, pitch=0)),
                   (A(68), dict(x=2.35, pitch=30, roll=1.0)),
                   (T_FALL, dict(x=2.25, pitch=60, roll=2.5)),
                   (T_FALL + 0.3, dict(x=2.2, pitch=160, roll=5)),
                   (T_BLACK, dict(x=2.08, pitch=520, z=0.45, roll=14))])
        if t < T_LEAN - 0.3:
            walk(c, t, 4.6, 0.8)
        c["z"] += math.sin(t * 1.3) * 0.004
        return "stock", c, ex
    if t < T_WAKE:
        return "black", None, ex
    # ---------------- awake, the phone, the shout
    if t < T_SHOUT:
        c = kf(t, [(T_WAKE, dict(x=10.3, y=24.5, ang=0.45, z=0.07, pitch=660, roll=-14, fov=52)),
                   (A(86), dict(ang=0.62, pitch=610, roll=-11)),
                   (T_STANDUP, dict(z=0.07, pitch=600)),
                   (T_STANDUP + 0.9, dict(z=0.32, pitch=200, roll=-5, ang=0.4)),
                   (A(93) + 0.4, dict(z=0.34, pitch=-60, roll=-2, ang=0.3)),
                   (T_PHONE, dict(pitch=-120, roll=0)),
                   (T_PHONE_DOWN, dict(pitch=-120)),
                   (T_SHOUT, dict(z=STAND, pitch=-50, ang=0.2))])
        if T_PHONE - 0.3 <= t < T_PHONE_DOWN + 0.5:
            ex["phone"] = dict(k=seg(t, T_PHONE - 0.3, T_PHONE + 0.4, ease_out) * (1 - seg(t, T_PHONE_DOWN - 0.1, T_PHONE_DOWN + 0.4, ease_in)),
                               batt=41, sem=seg(t, A(98) - 0.05, A(98) + 0.2), clock=seg(t, A(102), A(103) + 0.2))
        return "lvl", c, ex
    if t < T_WALK1:
        u = seg(t, T_SHOUT, T_WALK1 - 0.4)
        c = dict(x=10.3, y=24.5, ang=0.2 + 2 * PI * u, z=STAND + 0.004 * math.sin(t * 2), pitch=-55, roll=0, fov=52)
        return "lvl", c, ex
    # ---------------- walking, empty rooms
    if t < T_X:
        x = lerp(10.3, 13.6, seg(t, T_WALK1, T_X, lambda u: u))
        a = 0.45 * math.sin((t - T_WALK1) * 0.9) * seg(t, T_WALK1, T_WALK1 + 1.0)
        c = walk(dict(x=x, y=24.5, ang=a, z=STAND, pitch=-60, roll=0, fov=52), t)
        return "lvl", c, ex
    # ---------------- the X
    if t < T_LEGEND:
        c = kf(t, [(T_X, dict(x=28.5, y=23.42, ang=-PI / 2, z=STAND, pitch=-20, roll=0, fov=52)),
                   (T_SEGUE, dict(y=23.42, ang=-PI / 2, pitch=-20)),
                   (T_SEGUE + 0.9, dict(y=24.4, ang=-0.3, pitch=-50))])
        ex["xmarks"] = dict(s1=seg(t, T_XS1, T_XS1 + 0.42, lambda u: u), s2=seg(t, T_XS2, T_XS2 + 0.42, lambda u: u), two=0.0)
        if T_XS1 - 0.5 <= t < T_XS2 + 1.2:
            ex["hand"] = 1
        return "lvl", c, ex
    # ---------------- the legend, the glimpse
    if t < T_ECHO:
        x = lerp(13.6, 17.6, seg(t, T_LEGEND, B(68), lambda u: u))
        wk = 1 - seg(t, B(67), B(69))
        c = kf(t, [(T_LEGEND, dict(ang=0.0, pitch=-60)), (T_LOOK, dict(ang=0.0)), (T_LOOK + 0.9, dict(ang=0.62, pitch=-4)),
                   (T_WHIP, dict(ang=0.62)), (T_WHIP + 0.25, dict(ang=0.0, pitch=-60))])
        c.update(x=x, y=24.5, z=STAND, roll=0.0, fov=52)
        walk(c, t, 5.2, wk)
        if T_WHIP <= t < T_WHIP + 0.5:
            ex["shake"] = (4 * math.sin(t * 70), 2)
        if T_LOOK + 0.5 < t < T_WHIP + 0.1:
            u = seg(t, T_LOOK + 0.5, T_WHIP, lambda q: q)
            ex["sprites"] = [("ent", lerp(20.6, 23.4, u), 28.0, 0.97, 1.0)]
        return "lvl", c, ex
    # ---------------- the echo takes one more step
    if t < T_MONT:
        x = lerp(30.2, 33.6, seg(t, T_ECHO, T_STOP, lambda u: u))
        wk = 1 - seg(t, T_STOP - 0.2, T_STOP + 0.2)
        c = kf(t, [(T_ECHO, dict(ang=0.0, pitch=-55)), (T_LOOKBACK, dict(ang=0.0, pitch=-40)),
                   (B(95) + 0.3, dict(ang=PI - 0.05, pitch=-35))])
        c.update(x=x, y=24.5, z=STAND, roll=0.0, fov=52)
        walk(c, t, 5.2, wk)
        if T_ECHOSTEP <= t < T_ECHOSTEP + 0.12:
            ex["shake"] = (0, 2)
        return "lvl", c, ex
    # ---------------- hours
    if t < T_XAGAIN:
        n = min(2, int((t - T_MONT) / ((T_XAGAIN - T_MONT) / 3)))
        spots = [(14.2, 23.5, -0.5), (31.0, 25.5, 0.6), (17.0, 24.5, 0.15)]
        x, y, a = spots[n]
        c = walk(dict(x=x + (t - T_MONT) * 0.25, y=y, ang=a, z=STAND, pitch=-40, roll=0, fov=52), t)
        ex["hours"] = ["+3 HORAS", "+7 HORAS", "+12 HORAS"][n]
        ex["cut_k"] = ((t - T_MONT) % ((T_XAGAIN - T_MONT) / 3))
        return "lvl", c, ex
    # ---------------- the X again, and a second one
    if t < T_BATT:
        c = kf(t, [(T_XAGAIN, dict(x=28.5, y=25.7, ang=-PI / 2, pitch=-40)),
                   (B(102), dict(y=24.0, pitch=-25)),
                   (T_TWO, dict(y=23.92, ang=-PI / 2, pitch=-25)),
                   (T_TWO + 1.1, dict(ang=-PI / 2 + 0.14, pitch=130)),
                   (T_PUSH2, dict(y=23.9)),
                   (T_BATT, dict(y=23.62, ang=-PI / 2 + 0.2, pitch=150))])
        c.update(z=STAND, roll=0.0, fov=52)
        walk(c, t, 4.6, 1 - seg(t, B(101), B(102) + 0.2))
        ex["xmarks"] = dict(s1=1.0, s2=1.0, two=seg(t, T_TWO + 0.4, T_TWO + 0.9))
        return "lvl", c, ex
    # ---------------- 3% battery, the footprints
    if t < T_TURN:
        x = lerp(20.8, 22.6, seg(t, C(15), T_TURN, lambda u: u))
        c = kf(t, [(T_BATT, dict(pitch=-120)), (T_PRINTS, dict(pitch=-130)), (C(10), dict(pitch=-470)), (C(14), dict(pitch=-430)),
                   (C(17), dict(pitch=-40)), (T_TURN, dict(pitch=-20))])
        c.update(x=x, y=24.5, ang=0.0, z=STAND, roll=0.0, fov=52)
        walk(c, t, 4.6, seg(t, C(15), C(16)))
        if t < T_PRINTS + 0.6:
            ex["phone"] = dict(k=seg(t, T_BATT, T_BATT + 0.5, ease_out) * (1 - seg(t, T_PRINTS - 0.1, T_PRINTS + 0.5, ease_in)),
                               batt=3, sem=1.0, clock=0.0)
        return "lvl", c, ex
    # ---------------- the lights die behind you, something runs
    if t < T_RUN0 + 0.3:
        c = kf(t, [(T_TURN, dict(ang=0.0, pitch=-20)), (T_TURN + 1.1, dict(ang=PI, pitch=-6)),
                   (T_RUN0, dict(ang=PI)), (T_RUN0 + 0.3, dict(ang=2 * PI, pitch=-10))])
        c.update(x=22.6, y=24.5, z=STAND + 0.003 * math.sin(t * 9), roll=0.0, fov=52)
        if t >= T_ENT - 0.4:
            u = seg(t, C(35), T_RUN0 + 0.3, lambda q: q * q)
            ex["sprites"] = [("ent", lerp(19.0, 21.0, u), 24.5, 0.97, seg(t, T_ENT - 0.4, T_ENT + 0.2))]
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
    # ---------------- the junction, the voice
    if t < T_CARD:
        c = kf(t, [(T_RUN1 + 0.25, dict(ang=0.0, pitch=-6, y=24.5)), (T_LEFT, dict(ang=0.0)), (T_LEFT + 0.55, dict(ang=-PI / 2, pitch=-4)),
                   (T_RIGHT, dict(ang=-PI / 2)), (T_RIGHT + 0.7, dict(ang=PI / 2, pitch=-8)),
                   (T_TOWARD, dict(y=24.5)), (T_TOWARD + 2.0, dict(y=24.75)),
                   (C(64), dict(y=24.75, pitch=-8)), (T_CARD, dict(y=25.15, pitch=-14))])
        br = 0.012 * math.sin(t * 3.2)
        c.update(x=42.5, z=STAND - 0.02 + br, roll=0.0, fov=52)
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


def hook_off_times():
    """The hook: the lights behind you (toward -x from x=30) die fast, farthest first."""
    if "hook" in _OFF:
        return _OFF["hook"]
    wd = lvl()
    off = np.full(len(wd.lights), 1e9, np.float32)
    for i, (lx, ly) in enumerate(wd.lights):
        if lx < 28.0 and abs(ly - 24.5) < 4:
            off[i] = lerp(H_WHIP + 0.5, H_DARK - 0.4, 1 - (lx - 12.0) / 16.0) if lx > 12 else H_WHIP + 0.4
    _OFF["hook"] = off
    return off


def intensities(t):
    wd = lvl()
    n = len(wd.lights)
    rng = np.random.default_rng(int(t * 30) * 13 + 5)
    I = np.full(n, 1.0, np.float32)
    I *= 0.97 + 0.03 * np.sin(t * 120 + np.arange(n))
    flick = (np.arange(n) * 7 + int(t * 3)) % 97 == 0
    I[flick] *= rng.uniform(0.2, 0.9, int(flick.sum()))
    off = hook_off_times() if t < H_DARK else light_off_times()
    dying = np.clip((t - off) / 0.12, 0, 1)
    pop = (t >= off - 0.12) & (t < off) & (rng.random(n) < 0.5)
    I = I * (1 - dying)
    I[pop] *= 0.3
    if t < H_WHIP:                                   # the hook: an unsteady hum
        I *= 0.8 + 0.2 * (math.sin(t * 37) > -0.6)
    if A(92) <= t < A(93) + 0.6:                     # "e as lâmpadas... zumbem"
        I *= 0.75 + 0.25 * (math.sin(t * 47) > -0.2)
    if T_LOOKBACK <= t < T_MONT:                     # looking back after the extra step: one far light stutters
        far = (np.abs(wd.lights[:, 1] - 24.5) < 0.6) & (wd.lights[:, 0] < 24) & (wd.lights[:, 0] > 20)
        I[far] *= 0.15 + 0.85 * (math.sin(t * 23) > 0.3)
    if t >= T_TOWARD:                                # the light over the door stutters
        door = (np.abs(wd.lights[:, 0] - 42.5) < 0.1) & (np.abs(wd.lights[:, 1] - 25.5) < 0.1)
        I[door] *= 0.35 + 0.65 * (rng.random() > 0.12)
    return I


# ============================================================================ overlays
def project(c, X, Y, Z):
    """World point -> 1x screen coordinates, same camera model as ray.render (roll ignored)."""
    fov = math.radians(c.get("fov", 52))
    pl = math.tan(fov / 2)
    f = (ray.RW / 2) / pl
    dx, dy = math.cos(c["ang"]), math.sin(c["ang"])
    sx, sy = X - c["x"], Y - c["y"]
    ty = sx * dx + sy * dy
    tx = -(dy * sx - dx * sy) / pl
    if ty < 0.05:
        return None
    hor = ray.RH / 2 + c.get("pitch", 0.0)
    px = ray.RW / 2 * (1 + tx / ty)
    py = hor + f * (c.get("z", STAND) - Z) / ty
    k = W / ray.RW
    return px * k, py * k


def scratch_x(im, c, X, Zc, r, s1, s2, deep=False, t=0.0):
    """An X scratched into the wallpaper of the pillar face (y = 23)."""
    y = XW["y_wall"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    strokes = [((X - r, Zc + r), (X + r, Zc - r)), ((X + r, Zc + r), (X - r, Zc - r))]
    tips = []
    for (a, b), k in zip(strokes, (s1, s2)):
        if k <= 0:
            tips.append(None)
            continue
        e = (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
        pa, pe = project(c, a[0], y, a[1]), project(c, e[0], y, e[1])
        if pa is None or pe is None:
            tips.append(None)
            continue
        depth = (c["y"] - y)
        wpx = (26 if deep else 15) / max(0.25, depth)
        d.line([pa, pe], fill=(52, 38, 14, 235), width=int(wpx))
        d.line([(pa[0] + wpx * 0.35, pa[1] + wpx * 0.25), (pe[0] + wpx * 0.35, pe[1] + wpx * 0.25)],
               fill=(250, 232, 170, 120), width=max(1, int(wpx * 0.25)))
        if deep:
            # it was dug, not scratched: torn paper and something dark that ran down
            rr = np.random.default_rng(3)
            for j in range(7):
                u = rr.uniform(0.1, 0.9)
                p0 = (lerp(pa[0], pe[0], u), lerp(pa[1], pe[1], u))
                L = rr.uniform(60, 220) / max(0.25, depth) * 0.8 * clamp((t - T_TWO) / 2.5 + 0.4)
                d.line([p0, (p0[0] + rr.uniform(-4, 4), p0[1] + L)], fill=(40, 24, 10, 200), width=max(2, int(wpx * 0.3)))
        tips.append(pe)
    lay = lay.filter(ImageFilter.GaussianBlur(1.1))
    im = Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")
    return im, tips


def hand_key(im, tip, t):
    """Your hand holding a key, its tip on the wall."""
    if tip is None:
        return im
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = tip
    jit = math.sin(t * 60) * 3
    x += jit
    d.line([(x, y), (x + 70, y + 60)], fill=(170, 170, 160, 255), width=14)                  # key blade
    d.ellipse((x + 50, y + 40, x + 120, y + 110), fill=(150, 146, 130, 255))                    # key bow
    skin, shade = (128, 94, 70, 255), (92, 64, 46, 255)
    d.ellipse((x + 70, y + 60, x + 330, y + 300), fill=skin)                                     # fist
    for k in range(4):
        d.ellipse((x + 40 + k * 34, y + 70 + k * 44, x + 130 + k * 34, y + 140 + k * 44), fill=shade)
        d.ellipse((x + 44 + k * 34, y + 66 + k * 44, x + 126 + k * 34, y + 130 + k * 44), fill=skin)
    d.ellipse((x + 40, y + 20, x + 150, y + 100), fill=skin)                                     # thumb
    d.polygon([(x + 230, y + 180), (x + 520, y + 560), (x + 760, y + 420), (x + 330, y + 120)], fill=(34, 36, 46, 255))  # sleeve
    lay = lay.filter(ImageFilter.GaussianBlur(1.5))
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def phone(im, t, k, batt, sem, clock):
    """Your phone, held up from the bottom: no service, the clock stuck at 02:40."""
    if k <= 0.001:
        return im
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 560, lerp(2500, 1060, k)
    pw, ph = 470, 940
    x0, y0 = cx - pw / 2, cy - ph / 2
    # hand behind
    skin, shade = (132, 96, 72, 255), (94, 66, 48, 255)
    d.polygon([(cx - 120, cy + 300), (cx + 160, cy + 300), (cx + 280, H + 400), (cx - 220, H + 400)], fill=(30, 32, 42, 255))
    d.ellipse((cx - 220, cy + 120, cx + 230, cy + 560), fill=skin)
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=60, fill=(14, 14, 18, 255))
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 18, x0 + pw - 18, y0 + ph - 18
    d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=46, fill=(22, 26, 44, 255))
    for i in range(16):
        yy = sy0 + (sy1 - sy0) * i / 16
        d.rectangle((sx0 + 6, yy, sx1 - 6, yy + (sy1 - sy0) / 16 + 1), fill=(int(lerp(30, 12, i / 16)), int(lerp(36, 14, i / 16)), int(lerp(70, 26, i / 16)), 255))
    d.rounded_rectangle((cx - 70, sy0 + 14, cx + 70, sy0 + 46), radius=16, fill=(8, 8, 10, 255))
    fs = font(INTER, 26, ss=1)
    red = (255, 70, 70, 255)
    d.text((sx0 + 34, sy0 + 30), "Sem serviço", font=fs, fill=mix((220, 220, 230), (255, 120, 110), sem) + (255,), anchor="lm")
    bx = sx1 - 110
    col = red if batt < 10 else (230, 230, 236, 255)
    if not (batt < 10 and int(t * 2.5) % 2):
        d.text((bx - 8, sy0 + 30), "%d%%" % batt, font=fs, fill=col, anchor="rm")
    d.rounded_rectangle((bx, sy0 + 20, bx + 54, sy0 + 42), radius=6, outline=(230, 230, 236, 255), width=3)
    d.rectangle((bx + 4, sy0 + 24, bx + 4 + max(2, 46 * batt / 100), sy0 + 38), fill=col)
    d.text((cx, sy0 + 150), "🔒" if False else "", font=fs, fill=(255, 255, 255, 255), anchor="mm")
    tc = mix((245, 245, 250), (255, 214, 120), clock)
    d.text((cx, sy0 + 250), "02:40", font=font(INTER, 150 + 10 * clock, ss=1), fill=tc + (255,), anchor="mm")
    d.text((cx, sy0 + 350), "sábado", font=font(INTER, 32, ss=1), fill=(200, 204, 220, 255), anchor="mm")
    if sem > 0:
        d.rounded_rectangle((sx0 + 30, sy0 + 470, sx1 - 30, sy0 + 580), radius=26, fill=(40, 44, 60, int(230 * sem)))
        d.text((sx0 + 60, sy0 + 505), "Chamadas de emergência", font=font(INTER, 28, ss=1), fill=(240, 240, 245, int(255 * sem)), anchor="lm")
        d.text((sx0 + 60, sy0 + 548), "Nenhuma rede disponível", font=font(INTER, 24, ss=1), fill=(170, 174, 190, int(255 * sem)), anchor="lm")
    # thumb over the edge, fingers on the right
    d.ellipse((x0 - 70, cy + 120, x0 + 80, cy + 330), fill=skin)
    for j in range(3):
        d.ellipse((x0 + pw - 40, cy + 40 + j * 110, x0 + pw + 60, cy + 140 + j * 110), fill=shade)
        d.ellipse((x0 + pw - 44, cy + 34 + j * 110, x0 + pw + 52, cy + 128 + j * 110), fill=skin)
    rot = -7 + 2 * math.sin(t * 1.3)
    lay = lay.rotate(rot, resample=Image.BICUBIC, center=(cx, cy))
    # the screen lights the room a little
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((cx - 600, cy - 700, cx + 600, cy + 500), fill=int(70 * k))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    im = Image.composite(Image.new("RGB", (W, H), (150, 170, 230)), im, glow)
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def title_card(t, frame):
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = seg(t, H_TITLE, H_TITLE + 0.3) * (1 - seg(t, T_STOCK - 0.4, T_STOCK))
    img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    jit = (np.random.default_rng(frame).random() < 0.3) * 10
    text_c(img2, "BACKROOMS", 860 + jit, 170, (255, 248, 220, int(255 * k)), spacing=10)
    text_c(img2, "PARTE 1", 1010, 64, (255, 214, 120, int(255 * k)), path=ANTON, spacing=16)
    im = Image.alpha_composite(im.convert("RGBA"), img2).convert("RGB")
    if k > 0:
        im = glitch(im, 0.25 + 0.5 * (np.random.default_rng(frame + 3).random() < 0.15), frame)
    return im


def card(t, frame):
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
    for pane, y0 in ((top, 0), (bot, 980)):
        p = pane.resize((int(W * zt), int(940 * zt)), Image.BICUBIC)
        p = p.crop(((p.size[0] - W) // 2, (p.size[1] - 940) // 2, (p.size[0] - W) // 2 + W, (p.size[1] - 940) // 2 + 940))
        im.paste(p, (0, y0))
    im = Image.blend(Image.new("RGB", (W, H)), im, k)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    ka = seg(t, C(75) - 0.1, C(75) + 0.3)
    kb = seg(t, C(80) - 0.1, C(80) + 0.3)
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


# ============================================================================ frame
def raycast(t, wname, c, ex):
    if wname == "stock":
        wd = _C["stock"] if "stock" in _C else (lvl() and _C["stock"])
        I = np.full(len(wd.lights), 2.4, np.float32)
        # the back light never stops blinking
        r = np.random.default_rng(int(t * 12))
        I[0] *= 0.15 + 0.85 * (r.random() > 0.35)
        if A(70) <= t:
            I *= 0.4 + 0.6 * (math.sin(t * 61) > 0)
        return ray.render(wd, c, I, fogk=0.22)
    wd = lvl()
    if "xmarks" in ex:
        # close on the pillar face: let it read
        return ray.render(wd, c, intensities(t), fogk=0.15, exposure=1.7)
    I = intensities(t)
    spr = []
    for (name, sx, sy, h, a) in ex.get("sprites", []):
        if a <= 0.01:
            continue
        spr.append({"x": sx, "y": sy, "h": h, "img": _C[name], "alpha": a})
        spr.append({"x": sx, "y": sy, "h": h, "img": _C["eyes"], "alpha": a, "emissive": True})
    return ray.render(wd, c, I, sprites=spr, fogk=0.15)


def frame_image(t, frame):
    lvl()
    wname, c, ex = camera(t)
    fx = {"warm": True, "bloom": 0.75, "grain": 1.0}
    nocap = False
    if wname == "black":
        im = Image.new("RGB", (W, H), (0, 0, 0))
        fx["grain"] = 0.6
    elif wname == "title":
        im = title_card(t, frame)
        fx["grain"] = 0.8
    elif wname == "card":
        im = card(t, frame)
        nocap = True
        fx["bloom"] = 0.5
    else:
        if ex.get("run") or ex.get("blur_turn"):
            acc, n = None, 0
            for k in range(3):
                wn2, c2, ex2 = camera(t - k / 90)
                if wn2 != wname:
                    continue
                a = raycast(t - k / 90, wn2, c2, ex2).astype(np.float32)
                acc = a if acc is None else acc + a
                n += 1
            arr = (acc / n).astype(np.uint8)
        else:
            arr = raycast(t, wname, c, ex)
        im = to_1x(arr, c)
        if ex.get("shake"):
            fx["shake"] = ex["shake"]
        if ex.get("run"):
            fx["shake"] = (3 * math.sin(t * 31), 3 * math.cos(t * 27))
    # ---- overlays
    h = ex.get("hook")
    if h:
        fx["grain"] = 1.4
        if h == 1:
            fx["fade"] = 1 - seg(t, 0.0, 0.9)
        for tc in (H_WHIP, H_DARK, H_DOOR, H_TITLE):
            if tc - 0.08 <= t < tc + 0.14:
                im = glitch(im, 0.7, frame)
        if h in (3, 4):
            fx["bloom"] = 0.6
    if wname == "stock" and t >= T_FALL:
        im = glitch(im, seg(t, T_FALL, T_BLACK - 0.1), frame)
        if t > T_BLACK - 0.22:
            fx["flash"] = 0.8 * (1 - seg(t, T_BLACK - 0.22, T_BLACK))
    if T_WAKE <= t < T_STANDUP:
        k = 1 - seg(t, T_WAKE, T_WAKE + 0.9)
        b = A(84)
        if b - 0.05 <= t < b + 0.35:
            k = max(k, 1 - abs(t - (b + 0.12)) / 0.17)
        im = eyelids(im, clamp(k))
        fx["blur"] = 6 * (1 - seg(t, T_WAKE, T_WAKE + 2.4))
    if "xmarks" in ex:
        xm = ex["xmarks"]
        im, tips = scratch_x(im, c, X1[0], X1[1], X1[2], xm["s1"], xm["s2"])
        if xm["two"] > 0:
            im2, _ = scratch_x(im, c, X2[0], X2[1], X2[2], 1.0, 1.0, deep=True, t=t)
            im = Image.blend(im, im2, xm["two"])
        if ex.get("hand"):
            tip = tips[1] if xm["s2"] > 0 else tips[0]
            if tip is None:
                p0 = project(c, X1[0] - X1[2], XW["y_wall"], X1[1] + X1[2])
                tip = p0
            im = hand_key(im, tip, t)
    if "phone" in ex:
        p = ex["phone"]
        im = phone(im, t, p["k"], p["batt"], p["sem"], p["clock"])
    if T_TITLE <= t < T_TITLE + 2.6:
        kk = seg(t, T_TITLE, T_TITLE + 0.25) * (1 - seg(t, T_TITLE + 2.1, T_TITLE + 2.6))
        jit = (np.random.default_rng(frame).random() < 0.25) * 8
        img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        text_c(img2, "BACKROOMS", 560 + jit, 150, (255, 248, 220, int(255 * kk)), spacing=10)
        text_c(img2, "NÍVEL 0", 690, 62, (255, 214, 120, int(255 * kk)), path=ANTON, spacing=14)
        im = Image.alpha_composite(im.convert("RGBA"), img2).convert("RGB")
    if "hours" in ex:
        text_c(im, ex["hours"], 330, 76, (255, 240, 200), path=ANTON, spacing=4, stroke=4)
        if ex["cut_k"] < 0.08:
            fx["flash"] = 0.25
    if T_SUA <= t < T_SUA + 0.25:
        im = glitch(im, 0.5, frame)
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
