"""BACKROOMS, PARTE 2: the dark corridor (the vote went to the likes). POV, about 2:27, interactive ending.

Beats: the flash-forward (your phone rings in the dark: the caller is you), the rewind, the vote, the run
into the dark, the title, your own voice begging you to come back, silence, the door opening behind you,
the torch at 3%, every light dies and the hum stops, the wet peeling walls, the steps that keep your rhythm
(and one more), the figure in the doorway (your size, your clothes), hundreds of X's at your height,
NÃO ATENDE dug into the end wall, 1%, black, the phone wakes up by itself: incoming call, your number,
the choice card (answer / hang up and run).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
import pov
import ray
import tl
from look import W, H, ANTON, INTER, lerp, seg, smooth, ease_out, ease_in, clamp, mix, font
from pov import kf, to_1x, glitch, text_c, heart, bubble

T = tl.Timeline("p2")
PI = math.pi
STAND = 0.6
NORTH = -PI / 2           # facing -y, into the dark corridor
SOUTH = PI / 2            # facing +y, back toward the junction and the door
WEST = PI


def A(i):
    return T.w(i, "p2_a")


def B(i):
    return T.w(i, "p2_b")


def C(i):
    return T.w(i, "p2_c")


def Ae(i):
    return T.we(i, "p2_a")


def Be(i):
    return T.we(i, "p2_b")


def Ce(i):
    return T.we(i, "p2_c")


def S(n):
    return T.segs[n]["t"]


def Se(n):
    sg = T.segs[n]
    return sg["t"] + (sg["b"] - sg["a"]) / sg["tempo"]


_C = {}


def worlds():
    if "closed" not in _C:
        _C["closed"] = ray.level0_dark(False)
        _C["open"] = ray.level0_dark(True)
        _C["ent"] = pov.entity_img()
        _C["eyes"] = pov.eyes_img()
        _C["you"] = you_img()
    return _C


def you_img():
    """Someone your size, in your clothes: dark hoodie, jeans, arms hanging, standing too still."""
    Wd, Hd = 300, 820
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = Wd / 2
    hood, jean, skin = (34, 36, 46, 255), (40, 48, 66, 255), (96, 72, 56, 255)
    d.ellipse((cx - 44, 40, cx + 44, 150), fill=skin)                                          # head
    d.chord((cx - 54, 26, cx + 54, 150), 180, 360, fill=hood)                                  # hood over it
    d.polygon([(cx - 92, 190), (cx + 92, 190), (cx + 80, 470), (cx - 80, 470)], fill=hood)     # torso
    d.ellipse((cx - 98, 150, cx + 98, 240), fill=hood)                                         # shoulders
    for sd in (-1, 1):
        d.line([(cx + sd * 92, 205), (cx + sd * 104, 360), (cx + sd * 98, 470)], fill=hood, width=40)
        d.ellipse((cx + sd * 98 - 20, 460, cx + sd * 98 + 20, 510), fill=skin)                 # hands
        d.line([(cx + sd * 40, 460), (cx + sd * 46, 640), (cx + sd * 44, Hd - 20)], fill=jean, width=58)
        d.ellipse((cx + sd * 44 - 34, Hd - 36, cx + sd * 44 + 30, Hd - 4), fill=(20, 20, 22, 255))
    return im.filter(ImageFilter.GaussianBlur(1.4))


# ============================================================================ cue times
H_GLITCH = S(1) - 0.2                # "Mas isso é daqui a pouco." rewind
T_VOTE = S(2) - 0.25                 # "Vocês escolheram."
T_TURN = A(25) - 0.1                 # "E você corre pro escuro."
T_RUN0 = A(25) + 0.35
T_TITLE = Ae(29) + 1.0
T_DARK = S(3) - 0.35                 # stopped in the dark; the voice behind
T_VOICE = S(4)
T_OPEN = A(45)                       # the door opens (world switch)
T_NOLOOK = S(7)
T_PHONE = S(8) - 0.1
T_TORCH = A(52) + 0.1
T_PHONE_DOWN = Ae(59) + 0.5
T_HUMOFF = A(70)                     # every light dies, the hum stops
T_WALLS = S(11)
T_WALK = S(12)
T_STOP = B(26)
T_EXTRA = Be(26) + 0.55              # the extra step
T_BACK = S(15)
T_FIG = S(16)
T_FRONT = S(17)
T_FIND = S(18)
T_XS = S(19)
T_CENT = B(73)
T_SUA = B(84)
T_AGAIN = S(21)
T_END = S(22)
T_MSG = C(10)
T_BATT = S(24) - 0.1
T_OFF = C(20)                        # "apaga"
T_BUZZ = C(41) - 0.4                 # "vibra"
T_WAKE = C(44)                       # "acende sozinha"
T_NAME = C(49)
T_REFL = C(63)                       # "também era a sua": something behind you in the glass
T_CARD = C(67) - 0.25

Y_STOP = 21.7                        # where you stop in the dark
Y_FIG_CAM = 16.5


def walk(c, t, ph_rate=5.2, k=1.0):
    ph = t * ph_rate
    c["z"] = c.get("z", STAND) + 0.012 * math.sin(ph) * k
    c["roll"] = c.get("roll", 0.0) + 0.6 * math.sin(ph / 2) * k
    return c


def corridor_y(t):
    """Your position along the dark corridor (x = 42.5), walking north."""
    return float(np.interp(t, [T_HUMOFF, T_WALLS, B(12), T_WALK, T_STOP, T_BACK, T_FRONT + 0.6, T_FIND, T_XS, T_AGAIN, T_END, T_MSG, T_BATT],
                           [Y_STOP, 20.9, 20.8, 20.7, 16.5, Y_FIG_CAM, Y_FIG_CAM, 9.2, 8.2, 5.8, 5.6, 4.1, 4.0]))


# ============================================================================ camera
def camera(t):
    ex = {}
    # ---------------- flash-forward: the call
    if t < H_GLITCH:
        c = dict(x=40.2, y=3.5, ang=WEST, z=STAND, pitch=-60, roll=0.0, fov=52)
        c["ang"] += 0.03 * math.sin(t * 0.7)
        ex["call"] = dict(k=1.0, name=seg(t, A(15) - 0.1, A(16) + 0.2))
        ex["glow"] = 1.0
        ex["world"] = "open"
        if t < 0.8:
            ex["fadein"] = 1 - t / 0.8
        return "lvl", c, ex
    if t < T_VOTE:
        c = dict(x=42.5, y=24.6, ang=PI / 2, z=STAND, pitch=-40, roll=0, fov=56)
        ex["rewind"] = 1
        ex["world"] = "closed"
        return "lvl", c, ex
    if t < T_TURN:
        return "vote", None, ex
    # ---------------- the run into the dark
    if t < T_TITLE:
        u = seg(t, T_RUN0, T_TITLE - 0.3, lambda q: q * (2 - q))
        y = lerp(24.5, 20.6, u)
        ph = (t - T_RUN0) * 13
        k = seg(t, T_RUN0, T_RUN0 + 0.3)
        c = kf(t, [(T_TURN, dict(ang=PI / 2)), (T_RUN0 + 0.05, dict(ang=NORTH + 2 * PI))])
        c["ang"] -= 2 * PI if c["ang"] > PI else 0
        c.update(x=42.5 + 0.04 * math.sin(ph / 2) * k, y=y, z=STAND + 0.03 * math.sin(ph) * k, pitch=-10 + 18 * math.sin(ph) * k,
                 roll=1.8 * math.sin(ph / 2) * k, fov=56)
        ex["run"] = 1
        ex["dark"] = 1
        ex["world"] = "closed"
        ex["fadeout"] = seg(t, T_TITLE - 0.5, T_TITLE)
        return "lvl", c, ex
    if t < T_DARK:
        return "title", None, ex
    # ---------------- stopped in the dark; the voice; the door
    if t < T_PHONE:
        c = kf(t, [(T_DARK, dict(ang=NORTH, pitch=-30)), (T_NOLOOK + 0.2, dict(ang=NORTH)), (T_NOLOOK + 0.9, dict(ang=NORTH + 0.55, pitch=-20)),
                   (Ae(50), dict(ang=NORTH + 0.5)), (Ae(50) + 0.5, dict(ang=NORTH, pitch=-30))])
        br = 0.01 * math.sin(t * 2.6)
        c.update(x=42.5, y=Y_STOP + 0.4 * (1 - seg(t, T_DARK, T_DARK + 1.2)), z=STAND - 0.02 + br, roll=0.0, fov=52)
        ex["world"] = "open" if t >= T_OPEN else "closed"
        ex["dark"] = 1
        if T_VOICE <= t < Se(4) + 0.2:
            ex["shake"] = (2.5 * math.sin(t * 40), 1.2 * math.sin(t * 33))
        return "lvl", c, ex
    # ---------------- the torch, the hum stops, the walls
    if t < T_BACK:
        y = corridor_y(t)
        c = kf(t, [(T_PHONE, dict(ang=NORTH, pitch=-30)), (T_WALLS + 0.3, dict(ang=NORTH, pitch=-40)),
                   (T_WALLS + 1.5, dict(ang=NORTH + 1.05, pitch=-20)), (B(10), dict(ang=NORTH + 1.15, pitch=-5)),
                   (B(12) + 0.2, dict(ang=NORTH + 1.15)), (T_WALK, dict(ang=NORTH, pitch=-40)),
                   (T_STOP, dict(pitch=-40)), (T_EXTRA, dict(pitch=-30)), (T_EXTRA + 0.6, dict(pitch=-30, ang=NORTH + 0.12))])
        c.update(x=42.5, y=y, z=STAND, roll=0.0, fov=52)
        moving = 1.0 if (T_HUMOFF + 0.5 < t < T_WALLS) or (T_WALK < t < T_STOP) else 0.0
        walk(c, t, 4.4, moving)
        if T_EXTRA <= t < T_EXTRA + 0.12:
            ex["shake"] = (0, 2)
        ex["world"] = "open"
        ex["torch"] = 1
        if T_PHONE - 0.3 <= t < T_PHONE_DOWN + 0.5:
            ex["phone"] = dict(mode="torch", k=seg(t, T_PHONE - 0.3, T_PHONE + 0.4, ease_out) * (1 - seg(t, T_PHONE_DOWN - 0.1, T_PHONE_DOWN + 0.4, ease_in)),
                               batt=3, on=seg(t, T_TORCH - 0.05, T_TORCH))
        return "lvl", c, ex
    # ---------------- look back: the figure in the doorway
    if t < T_FRONT + 0.5:
        c = kf(t, [(T_BACK, dict(ang=NORTH, pitch=-30, fov=52)), (T_BACK + 1.2, dict(ang=SOUTH, pitch=-34, fov=52)),
                   (T_FIG + 0.4, dict(fov=52)), (B(45), dict(fov=30)), (B(52), dict(fov=19, pitch=-30)),
                   (T_FRONT, dict(ang=SOUTH, fov=21)), (T_FRONT + 0.5, dict(ang=NORTH + 2 * PI, pitch=-40, fov=52))])
        c.update(x=42.5, y=corridor_y(t), z=STAND + 0.006 * math.sin(t * 2.4), roll=0.0)
        if c["ang"] > PI:
            c["ang"] -= 2 * PI
        ex["world"] = "open"
        ex["torch"] = 1
        ex["sprites"] = [("you", 42.5, 24.7, 0.84, 1.0)]
        if t >= T_FRONT:
            ex["blur_turn"] = 1
        return "lvl", c, ex
    # ---------------- faster; the X's
    if t < T_END:
        y = corridor_y(t)
        L, R = NORTH - 0.95, NORTH + 0.95
        c = kf(t, [(T_FRONT + 0.5, dict(ang=NORTH, pitch=-40)), (T_FIND, dict(ang=NORTH, pitch=-40)),
                   (T_FIND + 1.2, dict(ang=L, pitch=-26)), (T_XS, dict(ang=L - 0.05)), (B(70), dict(ang=L + 0.15)), (B(72) + 0.2, dict(ang=L + 0.05)),
                   (T_CENT, dict(ang=L)), (T_CENT + 0.7, dict(ang=R, pitch=-22)), (B(78), dict(ang=R - 0.1, pitch=-6)),
                   (T_SUA, dict(ang=R - 0.12, pitch=0)), (T_AGAIN, dict(ang=R - 0.1)), (T_AGAIN + 1.0, dict(ang=NORTH, pitch=-34))])
        c.update(x=42.5, y=y, z=STAND, roll=0.0, fov=52)
        walk(c, t, 5.4, 1.0 if t < T_FIND + 0.6 else (0.5 if t < T_AGAIN else 0.0))
        ex["world"] = "open"
        ex["torch"] = 1
        if T_SUA <= t < T_SUA + 0.4:
            ex["shake"] = (5 * math.sin(t * 70), 2)
        return "lvl", c, ex
    # ---------------- the end wall, 1%, the screen dies
    if t < T_OFF + 0.35:
        c = kf(t, [(T_END, dict(ang=NORTH, pitch=-34)), (T_MSG, dict(pitch=-48)), (T_BATT, dict(pitch=-48)), (T_OFF, dict(pitch=-60))])
        c.update(x=42.5, y=corridor_y(t), z=STAND, roll=0.0, fov=52)
        walk(c, t, 4.4, 1.0 - seg(t, T_MSG - 0.8, T_MSG))
        ex["world"] = "open"
        ex["torch"] = 1
        if t >= T_BATT - 0.3:
            ex["phone"] = dict(mode="low", k=seg(t, T_BATT - 0.3, T_BATT + 0.4, ease_out), batt=1, on=1.0 - seg(t, T_OFF, T_OFF + 0.05))
        return "lvl", c, ex
    # ---------------- black; then the call
    if t < T_WAKE:
        ex["afterimage"] = 1
        return "black", None, ex
    if t < T_CARD:
        c = dict(x=42.5, y=4.0, ang=NORTH + 0.02 * math.sin(t * 0.8), z=STAND, pitch=-56, roll=0.0, fov=52)
        ex["world"] = "open"
        ex["glow"] = seg(t, T_WAKE, T_WAKE + 0.25)
        ex["call"] = dict(k=seg(t, T_WAKE - 0.05, T_WAKE + 0.35, ease_out), name=seg(t, T_NAME - 0.1, T_NAME + 0.3),
                          refl=seg(t, T_REFL, T_REFL + 1.4))
        return "lvl", c, ex
    return "card", None, ex


# ============================================================================ lights
def intensities(t, wname):
    wd = worlds()[wname]
    n = len(wd.lights)
    rng = np.random.default_rng(int(t * 30) * 13 + 5)
    I = np.full(n, 1.0, np.float32)
    I *= 0.97 + 0.03 * np.sin(t * 120 + np.arange(n))
    flick = (np.arange(n) * 7 + int(t * 3)) % 97 == 0
    I[flick] *= rng.uniform(0.2, 0.9, int(flick.sum()))
    behind = (np.abs(wd.lights[:, 0] - 42.5) < 0.1) & (wd.lights[:, 1] > 25)
    if t >= T_HUMOFF:                              # every light dies at once; only the one behind the door stays
        die = clamp((t - T_HUMOFF) / 0.12)
        I = np.where(behind, I, I * (1 - die))
    if t >= T_OPEN:
        I[behind] *= 1.5 * (0.85 + 0.15 * (math.sin(t * 9) > -0.8))
    return I


def torch_at(t, ex):
    """The phone torch (3%): unsteady, a little warm. At 1% it stutters; then it dies."""
    if ex.get("glow"):
        g = ex["glow"]
        return dict(k=0.95 * g, cx=0.5, cy=0.86, sig=0.75, d0=0.9, col=(176, 196, 255))
    if (not ex.get("torch") and not ex.get("dark")) or t < T_TORCH:
        if T_RUN0 <= t < T_TORCH + 0.1:       # no torch yet: only your eyes getting used to the dark
            v = 0.32 if t < T_TITLE else 0.18 + 0.34 * seg(t, T_DARK, T_DARK + 4.0)
            return dict(k=v, cx=0.5, cy=0.55, sig=1.1, d0=1.3, col=(150, 160, 190), cap=0.5)
        return None
    k = 2.0 * seg(t, T_TORCH, T_TORCH + 0.06)
    r = np.random.default_rng(int(t * 24))
    if r.random() < 0.04:
        k *= 0.55
    if t >= T_BATT:
        k *= 0.35 + 0.65 * (r.random() > 0.35)
    if t >= T_OFF:
        k *= 0.0
    sway = 0.012 * math.sin(t * 1.7)
    return dict(k=k, cx=0.56 + sway, cy=0.58 + 0.01 * math.sin(t * 2.3), sig=0.26, d0=1.25, cap=0.85)


# ============================================================================ overlays
def phone(im, t, ex):
    """Your phone, held up from the bottom. mode: torch (lock screen, torch button), low (1%), call (incoming: EU)."""
    p = ex.get("phone") or dict(ex["call"], mode="call")
    k = p["k"]
    if k <= 0.001:
        return im
    mode = p["mode"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = 560, lerp(2500, 920 if mode == "call" else 1200, k)
    if mode == "call":           # it vibrates: bursts of 0.5 s every second
        if (t - T_BUZZ) % 1.0 < 0.5 or t < H_GLITCH:
            cx += 5 * math.sin(t * 160)
            cy += 3 * math.cos(t * 137)
    pw, ph = 470, 940
    x0, y0 = cx - pw / 2, cy - ph / 2
    skin, shade = (128, 94, 70, 255), (92, 64, 46, 255)
    d.polygon([(cx - 120, cy + 300), (cx + 160, cy + 300), (cx + 280, H + 400), (cx - 220, H + 400)], fill=(30, 32, 42, 255))
    d.ellipse((cx - 220, cy + 120, cx + 230, cy + 560), fill=skin)
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=60, fill=(14, 14, 18, 255))
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 18, x0 + pw - 18, y0 + ph - 18
    on = p.get("on", 1.0)
    fs = font(INTER, 26, ss=1)
    red = (255, 70, 70, 255)
    if mode == "call":
        d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=46, fill=(18, 22, 30, 255))
        for i in range(16):
            yy = sy0 + (sy1 - sy0) * i / 16
            d.rectangle((sx0 + 6, yy, sx1 - 6, yy + (sy1 - sy0) / 16 + 1),
                        fill=(int(lerp(40, 10, i / 16)), int(lerp(46, 12, i / 16)), int(lerp(62, 18, i / 16)), 255))
        d.rounded_rectangle((cx - 70, sy0 + 14, cx + 70, sy0 + 46), radius=16, fill=(8, 8, 10, 255))
        d.text((sx0 + 34, sy0 + 30), "Sem serviço", font=fs, fill=(255, 120, 110, 255), anchor="lm")
        d.text((sx1 - 34, sy0 + 30), "1%", font=fs, fill=red, anchor="rm")
        d.text((cx, sy0 + 150), "Chamada recebida", font=font(INTER, 30, ss=1), fill=(200, 204, 220, 255), anchor="mm")
        nm = p.get("name", 1.0)
        d.text((cx, sy0 + 240), "EU", font=font(INTER, 110, ss=1), fill=(245, 245, 250, int(255 * (0.35 + 0.65 * nm))), anchor="mm")
        d.text((cx, sy0 + 320), "celular · este aparelho", font=font(INTER, 28, ss=1), fill=(170, 174, 190, int(255 * nm)), anchor="mm")
        # the dark glass at the top of the screen: something over your shoulder
        rf = p.get("refl", 0.0)
        if rf > 0:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(g)
            ex_, ey_ = cx + 70, sy0 + 420
            gd.ellipse((ex_ - 70, ey_ - 90, ex_ + 70, ey_ + 110), fill=(0, 0, 0, int(110 * rf)))
            for sd in (-1, 1):
                gd.ellipse((ex_ + sd * 22 - 6, ey_ - 4, ex_ + sd * 22 + 6, ey_ + 4), fill=(255, 250, 220, int(200 * rf)))
            g = g.filter(ImageFilter.GaussianBlur(2.2))
            lay = Image.alpha_composite(lay, g)
            d = ImageDraw.Draw(lay)
        # decline / accept
        for bx, col, lab in ((sx0 + 110, (230, 60, 60), "Recusar"), (sx1 - 110, (60, 200, 100), "Atender")):
            pulse = 1 + 0.06 * math.sin(t * 8) if lab == "Atender" else 1.0
            r = 58 * pulse
            d.ellipse((bx - r, sy1 - 190 - r, bx + r, sy1 - 190 + r), fill=col + (255,))
            d.text((bx, sy1 - 92), lab, font=font(INTER, 26, ss=1), fill=(230, 230, 236, 255), anchor="mm")
        d.line([(sx0 + 92, sy1 - 196), (sx0 + 128, sy1 - 184)], fill=(255, 255, 255, 255), width=10)
        d.line([(sx1 - 128, sy1 - 196), (sx1 - 92, sy1 - 184)], fill=(255, 255, 255, 255), width=10)
    else:
        batt = p["batt"]
        if on > 0.5 or mode == "torch":
            d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=46, fill=(22, 26, 44, 255))
            for i in range(16):
                yy = sy0 + (sy1 - sy0) * i / 16
                d.rectangle((sx0 + 6, yy, sx1 - 6, yy + (sy1 - sy0) / 16 + 1),
                            fill=(int(lerp(30, 12, i / 16)), int(lerp(36, 14, i / 16)), int(lerp(70, 26, i / 16)), 255))
            d.rounded_rectangle((cx - 70, sy0 + 14, cx + 70, sy0 + 46), radius=16, fill=(8, 8, 10, 255))
            d.text((sx0 + 34, sy0 + 30), "Sem serviço", font=fs, fill=(255, 120, 110, 255), anchor="lm")
            bx = sx1 - 110
            if not int(t * 2.5) % 2:
                d.text((bx - 8, sy0 + 30), "%d%%" % batt, font=fs, fill=red, anchor="rm")
            d.rounded_rectangle((bx, sy0 + 20, bx + 54, sy0 + 42), radius=6, outline=(230, 230, 236, 255), width=3)
            d.rectangle((bx + 4, sy0 + 24, bx + 4 + max(2, 46 * batt / 100), sy0 + 38), fill=red)
            d.text((cx, sy0 + 250), "02:40", font=font(INTER, 150, ss=1), fill=(245, 245, 250, 255), anchor="mm")
            d.text((cx, sy0 + 350), "sábado", font=font(INTER, 32, ss=1), fill=(200, 204, 220, 255), anchor="mm")
            if mode == "low":
                d.rounded_rectangle((sx0 + 30, sy0 + 470, sx1 - 30, sy0 + 580), radius=26, fill=(60, 30, 30, 235))
                d.text((sx0 + 60, sy0 + 505), "Bateria fraca", font=font(INTER, 28, ss=1), fill=(255, 230, 230, 255), anchor="lm")
                d.text((sx0 + 60, sy0 + 548), "1% restante", font=font(INTER, 24, ss=1), fill=(220, 170, 170, 255), anchor="lm")
            # the torch button
            tb = sx0 + 90, sy1 - 110
            lit = p.get("on", 0.0) if mode == "torch" else on
            d.ellipse((tb[0] - 52, tb[1] - 52, tb[0] + 52, tb[1] + 52), fill=mix((50, 54, 70), (245, 245, 250), lit) + (255,))
            ic = mix((235, 235, 240), (20, 20, 24), lit) + (255,)
            d.rectangle((tb[0] - 12, tb[1] - 6, tb[0] + 12, tb[1] + 30), fill=ic)
            d.polygon([(tb[0] - 20, tb[1] - 30), (tb[0] + 20, tb[1] - 30), (tb[0] + 12, tb[1] - 6), (tb[0] - 12, tb[1] - 6)], fill=ic)
        else:
            d.rounded_rectangle((sx0, sy0, sx1, sy1), radius=46, fill=(4, 4, 6, 255))
    d.ellipse((x0 - 70, cy + 120, x0 + 80, cy + 330), fill=skin)
    for j in range(3):
        d.ellipse((x0 + pw - 40, cy + 40 + j * 110, x0 + pw + 60, cy + 140 + j * 110), fill=shade)
        d.ellipse((x0 + pw - 44, cy + 34 + j * 110, x0 + pw + 52, cy + 128 + j * 110), fill=skin)
    rot = -7 + 2 * math.sin(t * 1.3)
    lay = lay.rotate(rot, resample=Image.BICUBIC, center=(cx, cy))
    if mode == "call" or (on > 0.5):
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse((cx - 600, cy - 700, cx + 600, cy + 500), fill=int(60 * k))
        glow = glow.filter(ImageFilter.GaussianBlur(120))
        im = Image.composite(Image.new("RGB", (W, H), (150, 170, 230)), im, glow)
    return Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")


def title_card(t, frame):
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = seg(t, T_TITLE, T_TITLE + 0.3) * (1 - seg(t, T_DARK - 0.4, T_DARK))
    img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    jit = (np.random.default_rng(frame).random() < 0.3) * 10
    text_c(img2, "BACKROOMS", 860 + jit, 170, (255, 248, 220, int(255 * k)), spacing=10)
    text_c(img2, "PARTE 2", 1010, 64, (255, 214, 120, int(255 * k)), path=ANTON, spacing=16)
    text_c(img2, "O ESCURO", 1090, 40, (200, 190, 160, int(200 * k)), path=ANTON, spacing=12)
    im = Image.alpha_composite(im.convert("RGBA"), img2).convert("RGB")
    if k > 0:
        im = glitch(im, 0.25 + 0.5 * (np.random.default_rng(frame + 3).random() < 0.15), frame)
    return im


def panes():
    if "panes" not in _C:
        wd = worlds()["closed"]
        I = intensities(0.0, "closed")
        top = ray.render(wd, dict(x=42.5, y=24.9, ang=NORTH, z=STAND, pitch=-40, fov=60), I)
        bot = ray.render(wd, dict(x=42.5, y=24.3, ang=SOUTH, z=STAND, pitch=-40, fov=60), I)

        def crop(a):
            im = Image.fromarray(a)
            y0 = (ray.RH - 627) // 2 + 40
            return im.crop((0, y0, ray.RW, y0 + 627)).resize((W, 940), Image.BICUBIC)
        _C["panes"] = (crop(top), crop(bot))
        wo = worlds()["open"]
        cam = dict(x=40.2, y=3.5, ang=WEST, z=STAND, pitch=-40, fov=60)
        a = ray.render(wo, cam, intensities(T_CARD, "open"), fogk=0.15, exposure=1.7,
                       torch=dict(k=1.5, cx=0.5, cy=0.8, sig=0.75, d0=1.1, col=(176, 196, 255)))
        _C["west"] = crop(a)
    return _C["panes"]


def vote_card(t, frame):
    """Part 1's choice card again: the heart wins, the door goes grey."""
    top, bot = panes()
    im = Image.new("RGB", (W, H), (0, 0, 0))
    im.paste(top, (0, 0))
    g = bot.convert("L").convert("RGB")
    lose = seg(t, A(24) - 0.2, A(24) + 0.4)
    im.paste(Image.blend(bot, Image.blend(g, Image.new("RGB", g.size), 0.5), lose), (0, 980))
    d = ImageDraw.Draw(im)
    win = seg(t, T_VOTE + 0.1, T_VOTE + 0.5)
    hot = (255, 70, 90)
    r = 54 * (1 + 0.25 * math.exp(-max(0, t - A(24)) * 6) * (t >= A(24)))
    heart(d, 160, 760, r, hot)
    d.text((240, 735), "CURTIU", font=font(ANTON, 92, ss=1), fill=(255, 255, 255), anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((244, 822), "CORRE PRO ESCURO", font=font(ANTON, 50, ss=1), fill=(255, 214, 120), anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    gc = mix((90, 170, 255), (90, 90, 96), lose)
    bubble(d, 160, 1130, 54, gc)
    d.text((240, 1105), "COMENTE “PORTA”", font=font(ANTON, 84, ss=1), fill=mix((255, 255, 255), (130, 130, 136), lose), anchor="lm",
           stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((244, 1190), "ABRE A PORTA", font=font(ANTON, 50, ss=1), fill=mix((255, 214, 120), (110, 110, 116), lose), anchor="lm",
           stroke_width=5, stroke_fill=(0, 0, 0))
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    if win > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle((W / 2 - 360, 900, W / 2 + 360, 1020), radius=26, fill=(12, 10, 6, int(235 * win)), outline=(255, 70, 90, int(255 * win)), width=6)
        ld.text((W / 2, 962), "VOCÊS ESCOLHERAM", font=font(ANTON, 70, ss=1), fill=(255, 255, 255, int(255 * win)), anchor="mm")
        sc = 1 + 0.3 * (1 - ease_out(win))
        lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC).crop((int((W * sc - W) / 2), int((H * sc - H) / 2), int((W * sc - W) / 2) + W, int((H * sc - H) / 2) + H))
        im = Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")
    if t < T_VOTE + 0.15:
        im = glitch(im, 0.6, frame)
    return im


def card(t, frame):
    panes()
    west = _C["west"]
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = seg(t, T_CARD, T_CARD + 0.5)
    # top: the call
    ph_ = Image.new("RGB", (W, H), (6, 6, 10))
    ph_ = phone(ph_, t, dict(call=dict(k=1.0, name=1.0, refl=0.0)))
    ph_ = ph_.crop((0, 380, W, 1420)).resize((640, 616), Image.BICUBIC)
    top = Image.new("RGB", (W, 940), (6, 6, 10))
    m = Image.new("L", ph_.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((40, 30, ph_.size[0] - 40, ph_.size[1] - 10), radius=60, fill=255)
    top.paste(ph_, (440, 30), m.filter(ImageFilter.GaussianBlur(30)))
    zt = 1 + 0.03 * seg(t, T_CARD, T.DURATION, lambda u: u)
    p = west.resize((int(W * zt), int(940 * zt)), Image.BICUBIC)
    p = p.crop(((p.size[0] - W) // 2, (p.size[1] - 940) // 2, (p.size[0] - W) // 2 + W, (p.size[1] - 940) // 2 + 940))
    im.paste(top, (0, 0))
    im.paste(p, (0, 980))
    im = Image.blend(Image.new("RGB", (W, H)), im, k)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    ka = seg(t, C(71) - 0.1, C(71) + 0.3)
    kb = seg(t, C(74) - 0.1, C(74) + 0.3)
    hot = (255, 70, 90)
    if ka > 0:
        heart(d, 160, 790, 54, mix((0, 0, 0), hot, ka))
        d.text((240, 765), "CURTIU", font=font(ANTON, 92, ss=1), fill=mix((0, 0, 0), (255, 255, 255), ka), anchor="lm",
               stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 852), "VOCÊ ATENDE", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), ka),
               anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
    if kb > 0:
        bubble(d, 160, 1130, 54, mix((0, 0, 0), (90, 170, 255), kb))
        d.text((240, 1105), "COMENTE “DESLIGA”", font=font(ANTON, 80, ss=1), fill=mix((0, 0, 0), (255, 255, 255), kb),
               anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, 1190), "RECUSA E CORRE NO ESCURO", font=font(ANTON, 50, ss=1), fill=mix((0, 0, 0), (255, 214, 120), kb),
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
            d.text((cx, cy + 2), "A PARTE 3 É VOCÊ QUEM DECIDE", font=font(ANTON, 50, ss=1), fill=(255, 255, 255), anchor="mm")
    return im


def afterimage(t, frame):
    """In the black: the words you just read, burnt into your eyes, fading. Then nothing."""
    im = Image.new("RGB", (W, H), (0, 0, 0))
    k = 1 - seg(t, T_OFF + 0.3, T_OFF + 4.2, lambda u: u)
    if k > 0.01:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        text_c(lay, "NÃO", 760, 230, (60, 90, 120, int(90 * k)), path=ANTON)
        text_c(lay, "ATENDE", 980, 170, (60, 90, 120, int(90 * k)), path=ANTON)
        lay = lay.filter(ImageFilter.GaussianBlur(14))
        im = Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")
    return im


# ============================================================================ frame
def raycast(t, wname, c, ex):
    ws = worlds()
    key = ex.get("world", "open")
    wd = ws[key]
    I = intensities(t, key)
    spr = []
    for (name, sx, sy, h, a) in ex.get("sprites", []):
        if a <= 0.01:
            continue
        spr.append({"x": sx, "y": sy, "h": h, "img": ws[name], "alpha": a})
    tor = torch_at(t, ex)
    return ray.render(wd, c, I, sprites=spr, fogk=0.15, torch=tor, exposure=1.35 if ex.get("torch") or ex.get("glow") else 1.0)


def frame_image(t, frame):
    worlds()
    wname, c, ex = camera(t)
    fx = {"warm": True, "bloom": 0.75, "grain": 1.0}
    nocap = False
    if wname == "black":
        im = afterimage(t, frame)
        fx["grain"] = 0.7
    elif wname == "title":
        im = title_card(t, frame)
        fx["grain"] = 0.8
    elif wname == "vote":
        im = vote_card(t, frame)
        fx["bloom"] = 0.5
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
    if ex.get("rewind"):
        im = glitch(im, 0.9, frame)
        d = ImageDraw.Draw(im)
        for i in range(2):
            x0 = 410 + i * 120
            d.polygon([(x0 + 110, 760), (x0 + 110, 920), (x0, 840)], fill=(255, 255, 255))
        text_c(im, "PARTE 1", 1000, 70, (255, 240, 200), path=ANTON, spacing=10, stroke=4)
        fx["grain"] = 1.6
    if "call" in ex or "phone" in ex:
        im = phone(im, t, ex)
    if ex.get("fadein"):
        fx["fade"] = ex["fadein"]
    if ex.get("fadeout"):
        fx["fade"] = ex["fadeout"]
    if H_GLITCH - 0.08 <= t < H_GLITCH + 0.14:
        im = glitch(im, 0.8, frame)
    if T_SUA <= t < T_SUA + 0.25:
        im = glitch(im, 0.5, frame)
    if T_WAKE <= t < T_WAKE + 0.12:
        fx["flash"] = 0.4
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
