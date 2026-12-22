"""BACKROOMS, PARTE 3: A LIGAÇÃO. You answer. POV, about 2:40, interactive ending.

Beats: you press "Atender" with NÃO ATENDE dug into the wall behind the phone; the vote; the title; the hum of
the lights on the line; a breath; your own shout from Part 1. The call timer runs backwards: it is a countdown.
On the line your past self does it all again (the frames are the real ones of Parts 1 and 2). You shout at him to
open the door: word for word the voice behind the door. He takes the dark, like you did. Behind his steps there are
other steps. Ten seconds: somebody else speaks into the phone. The call drops; the glass; the whisper; the reveal.
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
import creature
import edges
import full
import p2
import props
import ray
import tl
from look import W, H, ANTON, lerp, seg, ease_out, ease_in, mix, font, clamp
from pov import kf, to_1x, glitch, text_c, heart, bubble

T = tl.Timeline("p3")
PI = math.pi
STAND, NORTH, SOUTH, WEST = 0.6, -PI / 2, PI / 2, PI


def A(i):
    return T.w(i, "p3_a")


def Ae(i):
    return T.we(i, "p3_a")


def B(i):
    return T.w(i, "p3_b")


def Be(i):
    return T.we(i, "p3_b")


def C(i):
    return T.w(i, "p3_c")


def Ce(i):
    return T.we(i, "p3_c")


def S(n):
    return T.segs[n]["t"]


def Se(n):
    sg = T.segs[n]
    return sg["t"] + (sg["b"] - sg["a"]) / sg["tempo"]


T_ANSWER = A(1)                    # the thumb on "Atender"
T_REVEAL = A(2) - 0.1              # "E não devia": the phone drops, the wall says it
T_VOTE = Ae(4) + 0.45
T_TITLE = T_VOTE + 1.95
T_CALL = S(2) - 0.35
T_BREATH = A(16)
T_GRITO, T_GRITO_E = S(5), Se(5)
T_MEM = A(25) - 0.1                # the yellow room
T_BACK = S(8) - 0.15
T_HOURS = A(41)
T_STEPS = S(11) - 0.5              # his footsteps, on the line
T_ROOM, T_CARPET, T_XMARK = B(21) - 0.1, B(24) - 0.05, B(28) - 0.05
T_AGAIN = S(13) - 0.15
T_LIGHTS = S(14) - 0.15
T_RUN = B(48) - 0.1
T_KNOW = S(15) - 0.25
T_PATH1, T_PATH2 = B(57) - 0.1, B(61) - 0.05
T_INDARK = S(16) - 0.15            # "E você sabe o que tem no escuro"
T_SHOUT = B(72) - 0.1
T_PORTA, T_PORTA_E = S(17), Se(17)
T_PCUT = T_PORTA + 1.0             # set below: the breath before "abre a porta"
T_CHOOSE = S(18) - 0.15
T_WARN = S(19) - 0.1
T_VOLTA, T_VOLTA_E = S(20), Se(20)
T_DOOR = S(20) + 1.53 - T.segs[20]["a"]    # "Não entra aí!": and now from where you heard it, in Part 2
T_UNDER = S(21) - 0.1
T_WAS = A(60) - 0.05               # "Era você": the door is open, and it is you, on the phone
T_HALT = S(24) - 0.3               # he stops
T_GOES = S(25) - 0.1
T_ONLY = S(26) - 0.15
T_FOLLOW = S(27) - 0.35            # from behind: him, and what walks behind him
T_NEVER = C(39)
T_TEN = S(29) - 0.15
T_THANKS, T_THANKS_E = S(31), Se(31)
T_DROP = S(32) - 0.2
T_ENDED = A(66)
T_OFF = A(69) + 0.1
T_WHISPER, T_WHISPER_E = S(34), Se(34)
T_GLASS_E = A(70) - 0.1            # until then, something is reflected in the dead screen
T_FACE = T_WHISPER_E + 0.45        # the screen lights once more: it smiles; closer, the mouth opens; it comes
FA, FB, FC = 1.35, 0.62, 0.62      # the three flashes, 0.10 s of black between them
T_FB = T_FACE + FA + 0.10
T_FC = T_FB + FB + 0.08
T_FACE_E = T_FC + FC
T_CARD = S(35) - 0.25
_q = edges.silence("porta_pov", 3)
T_PCUT = T_PORTA + (_q[0] + _q[1]) / 2 - T.segs[17]["a"]

_C = {}


def envelope(take):
    """The take's loudness curve, 0..1 at 50 Hz: drives the waveform on the screen."""
    if take not in _C:
        path = os.path.join(tl.ROOT, "audio/narracao", tl.TAKES[take]["file"])
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "8000", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32)
        x = x[: len(x) // 160 * 160].reshape(-1, 160)
        e = np.sqrt((x ** 2).mean(1))
        _C[take] = np.convolve(e / (np.percentile(e, 97) + 1e-6), np.ones(3) / 3, "same")
    return _C[take]


def level(t):
    """What the line carries at time t."""
    for sg in T.segs:
        if sg["kind"] == "door" and sg["t"] <= t < sg["t"] + sg["b"] - sg["a"]:
            e = envelope(sg["take"])
            return clamp(float(np.interp((sg["a"] + t - sg["t"]) * 50, np.arange(len(e)), e)))
    if A(9) <= t < T_BREATH - 0.3:
        return 0.10 + 0.03 * math.sin(t * 40)                 # the hum
    if T_BREATH - 0.3 <= t < T_GRITO:
        return 0.05 + 0.3 * max(0.0, math.sin((t - T_BREATH) * 2 * PI / 1.7)) ** 2
    near = [math.exp(-(t - s) * 11) for s in line_steps() if 0 <= t - s < 0.4]
    if T_TEN + 0.8 <= t < T_THANKS:                                          # somebody breathing right on the microphone
        near.append(0.55 * max(0.0, math.sin((t - T_TEN) * 2 * PI / 2.1)) ** 2)
    return 0.05 + 0.62 * max(near, default=0.0)


def _walk(t0, t1, period):
    return [t0 + i * period for i in range(int((t1 - t0) / period) + 1)]


def line_steps():
    """His footfalls, heard down the line (picture and sound share these)."""
    if "steps" not in _C:
        _C["steps"] = (_walk(T_STEPS, T_LIGHTS + 0.6, 0.56) + _walk(T_RUN, T_INDARK, 0.31) + _walk(T_CHOOSE, T_WARN + 0.4, 0.30)
                       + _walk(T_HALT - 0.1, C(4), 0.33) + _walk(T_GOES, T_NEVER - 0.1, 0.60))
    return _C["steps"]


def other_steps():
    """And what walks behind him: the same rhythm, a breath late. One step more than he takes."""
    a = [s + 0.17 for s in _C.get("steps") or line_steps() if T_ONLY + 1.5 < s < T_NEVER]
    return a + [a[-1] + 0.95]


def caller_img():
    """You, in the doorway, with the phone against your ear."""
    if "caller" not in _C:
        k = 3                                       # a backlit shape: hood up, one arm bent, the phone at the ear
        m = Image.new("L", (300 * k, 820 * k), 0)
        d = ImageDraw.Draw(m)
        cap = lambda a, b, r0, r1: props.capsule(d, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), r0 * k, r1 * k)
        cap((150, 86), (150, 112), 44, 42)
        cap((150, 130), (150, 165), 34, 50)
        cap((92, 200), (208, 200), 34, 34)
        cap((150, 220), (150, 430), 72, 62)
        cap((82, 205), (66, 340), 30, 24)
        cap((66, 340), (74, 462), 23, 15)
        cap((218, 205), (246, 318), 30, 24)
        cap((246, 318), (204, 138), 22, 15)
        cap((124, 440), (118, 620), 34, 27)
        cap((118, 620), (116, 778), 26, 19)
        cap((176, 440), (184, 620), 34, 27)
        cap((184, 620), (188, 778), 26, 19)
        cap((112, 794), (98, 800), 17, 14)
        cap((190, 794), (204, 800), 17, 14)
        m = props.melt(m, 5 * k).resize((300, 820), Image.LANCZOS)
        im = props.lit(m, (30, 31, 38), light=(0, -0.7), depth=9, amb=0.3)
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((190, 84, 199, 146), radius=4, fill=(206, 224, 255, 255))
        halo = g.filter(ImageFilter.GaussianBlur(9))
        halo.putalpha(halo.getchannel("A").point(lambda v: min(255, v * 2)))
        _C["caller"], _C["caller_glow"] = im, Image.alpha_composite(halo, g)
    return _C["caller"], _C["caller_glow"]


# ============================================================================ worlds, light
def memory_world():
    if "mem" not in _C:
        _C["mem"] = ray.level0()
    return _C["mem"]


GLOW = dict(cx=0.5, cy=0.62, sig=0.62, d0=1.25, col=(176, 198, 255), cap=0.95)


def dark(t, c, k=1.15, world="open", sprites=(), junction=False, door_k=1.0):
    wd = p2.worlds()[world]
    I = p2.intensities(0.0 if junction else 1e3, world)
    if not junction:
        I = I * door_k
    tor = dict(GLOW, k=k) if k > 0 else None
    return to_1x(ray.render(wd, c, I, sprites=sprites, fogk=0.15, torch=tor, exposure=1.55), c)


def breathe(t, c, amt=1.0):
    c["z"] = c.get("z", STAND) + 0.007 * amt * math.sin(t * 2.4)
    c["ang"] += 0.012 * amt * math.sin(t * 0.9)
    return c


def wall_cam(t, y=4.0, pitch=-56):
    return breathe(t, dict(x=42.5, y=y, ang=NORTH, z=STAND, pitch=pitch, roll=0.0, fov=52))


# ============================================================================ cards
def split_card(top, bot, rows, k=1.0, zoom=1.0):
    """Two panes and two choices. rows: [(icon, title, sub, alpha, grey)], first over the top pane."""
    im = Image.new("RGB", (W, H))
    for pane, y0 in ((top, 0), (bot, 980)):
        p = pane.resize((int(W * zoom), int(940 * zoom)), Image.BICUBIC)
        ox, oy = (p.size[0] - W) // 2, (p.size[1] - 940) // 2
        im.paste(p.crop((ox, oy, ox + W, oy + 940)), (0, y0))
    # a soft dark band under each label
    sh = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sh)
    for (icon, a, b, al, grey), y in zip(rows, (735, 1105)):
        sd.rectangle((-50, y - 80, W + 50, y + 150), fill=int(165 * al))
    im = Image.composite(Image.new("RGB", (W, H)), im, sh.filter(ImageFilter.GaussianBlur(45)))
    lay = im.copy()
    d = ImageDraw.Draw(lay)
    d.rectangle((0, 940, W, 980), fill=(0, 0, 0))
    out = lay
    for (icon, a, b, al, grey), y in zip(rows, (735, 1105)):
        if al <= 0:
            continue
        pic = out.copy()
        d = ImageDraw.Draw(pic)
        g = lambda c: mix(c, (104, 104, 110), grey)
        if icon == "heart":
            heart(d, 160, y + 25, 54, g((255, 70, 90)))
        else:
            bubble(d, 160, y + 25, 54, g((90, 170, 255)))
        d.text((240, y), a, font=font(ANTON, 88, ss=1), fill=g((255, 255, 255)), anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
        d.text((244, y + 86), b, font=font(ANTON, 50, ss=1), fill=g((255, 214, 120)), anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
        out = Image.blend(out, pic, al)
    return out if k >= 1 else Image.blend(Image.new("RGB", (W, H)), out, k)


def pane(im, y0=400):
    return im.crop((0, y0, W, y0 + 940))


def vote(t, frame):
    if "vote" not in _C:
        a = dark(0, dict(x=42.5, y=4.0, ang=NORTH, z=STAND, pitch=-56, fov=52))
        a = props.draw_phone(a, 0.0, props.screen(0.0, "ringing"), scale=0.72, dy=-200, dx=0)
        b = dark(0, dict(x=40.2, y=3.5, ang=WEST, z=STAND, pitch=-40, fov=60), k=1.7)
        _C["vote"] = (pane(a, 210), pane(b, 420), pane(b, 420).convert("L").convert("RGB").point(lambda v: int(v * 0.5)))
    a, b, bg = _C["vote"]
    lose = seg(t, T_VOTE + 0.45, T_VOTE + 0.85)
    im = split_card(a, Image.blend(b, bg, lose), [("heart", "CURTIU", "VOCÊ ATENDE", 1, 0),
                                                 ("bubble", "COMENTE “DESLIGA”", "RECUSA E CORRE NO ESCURO", 1, lose)])
    win = seg(t, T_VOTE + 0.35, T_VOTE + 0.6)
    if win > 0:
        s = Image.new("RGBA", (760, 160), (0, 0, 0, 0))
        d = ImageDraw.Draw(s)
        d.rounded_rectangle((20, 20, 740, 140), radius=26, fill=(12, 10, 6, 240), outline=(255, 70, 90, 255), width=6)
        d.text((380, 82), "VOCÊS ESCOLHERAM", font=font(ANTON, 70, ss=1), fill=(255, 255, 255), anchor="mm")
        sc = 1 + 0.5 * (1 - ease_out(win))
        s = s.resize((int(760 * sc), int(160 * sc)), Image.BICUBIC)
        s.putalpha(s.getchannel("A").point(lambda v: int(v * win)))
        im = im.convert("RGBA")
        im.alpha_composite(s, (max(0, (W - s.size[0]) // 2), 960 - s.size[1] // 2), (max(0, (s.size[0] - W) // 2), 0))
        im = im.convert("RGB")
    return glitch(im, 0.6, frame) if t < T_VOTE + 0.12 else im


def title(t, frame):
    k = seg(t, T_TITLE, T_TITLE + 0.2) * (1 - seg(t, T_CALL - 0.35, T_CALL))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = np.random.default_rng(frame)
    text_c(lay, "BACKROOMS", 860 + (r.random() < 0.3) * 10, 170, (255, 248, 220, int(255 * k)), spacing=10)
    text_c(lay, "PARTE 3", 1010, 64, (255, 214, 120, int(255 * k)), path=ANTON, spacing=16)
    text_c(lay, "A LIGAÇÃO", 1100, 46, (206, 198, 172, int(230 * k)), path=ANTON, spacing=12)
    im = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), lay).convert("RGB")
    return glitch(im, 0.6 if r.random() < 0.15 else 0.12, frame) if k > 0 else im


def pose(t):
    """The creature at time t of the reveal, drawn on twos (12 poses a second): it does not move like a person."""
    q = lambda a: round((t - a) * 12) / 12
    if t < T_FACE + FA + 0.05:
        u = max(0.0, min(1.0, q(T_FACE) / FA))
        jerk = 0.05 * ((int(u * 16) * 7) % 5 - 2) / 2 * (u > 0.45)
        return dict(open=0.0 if u < 0.7 else 0.09, tilt=0.02 + 0.36 * ease_in(seg(u, 0.35, 1.0)) + jerk, dist=3.75 - 0.25 * u, key=0.8, ss=0.55)
    if t < T_FC - 0.04:
        u = max(0.0, min(1.0, q(T_FB) / FB))
        return dict(open=0.22 + 0.34 * u, tilt=0.30 - 0.12 * u, dist=3.3 - 0.35 * u, hand=0.65 + 0.45 * u, key=0.8, camy=-0.45, ss=0.55)
    u = max(0.0, min(1.0, round((t - T_FC) * 15) / 15 / FC))
    e = ease_in(u)
    return dict(open=0.62 + 0.38 * ease_out(min(1, u * 1.6)), tilt=0.10 - 0.22 * u, dist=2.95 - 1.15 * e, hand=1.15 + 0.30 * u, key=0.85,
                camy=-0.50 - 0.12 * e, ss=0.5)


STILL = dict(open=0.42, tilt=0.26, dist=3.6, hand=0.0, key=0.62, ss=0.6)
GLASS = dict(open=0.0, tilt=0.14, dist=3.6, key=0.8, ss=0.4)


def whisper_pose(t):
    """Its mouth moves with the words at your ear."""
    lv = envelope("sussurro")
    sg = T.segs[34]
    o = 0.0
    if sg["t"] - 0.1 <= t < Se(34) + 0.1:
        o = clamp(float(np.interp((sg["a"] + t - sg["t"]) * 50, np.arange(len(lv)), lv)))
    return dict(open=0.05 * round(o * 4), tilt=-0.12, yaw=-0.55, dist=2.7, camy=-0.30, key=0.7, rim=0.9, ss=0.5)


def poses():
    """Every distinct drawing the preview needs."""
    out = [dict(open=0.0, tilt=0.10, dist=9.0, camy=-1.35, key=0.45, rim=0.15, ss=0.7), STILL, GLASS] + [dict(whisper_pose(0), open=0.05 * i) for i in range(5)]
    for i in range(int(T_NEVER * 30), int(T_TEN * 30) + 1):
        out.append(back_pose(i / 30))
    f = int(T_FACE * 30)
    while f / 30 < T_FACE_E:
        out.append(pose(f / 30))
        f += 1
    seen, uniq = set(), []
    for k in out:
        key = tuple(sorted((a, round(float(b), 4)) for a, b in k.items()))
        if key not in seen:
            seen.add(key)
            uniq.append(k)
    return uniq


def face_shot(t, kw, k=1.0, dx=0):
    """It, an arm's length away, lit by the phone from below, the corridor behind."""
    c = breathe(t, dict(x=42.5, y=5.4, ang=SOUTH, z=STAND, pitch=-40, roll=0.0, fov=52))
    im = dark(t, c, k=0.55 * k, door_k=0.8).convert("RGB")
    im = im.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.75 * k))
    f = creature.get(**kw)
    a = np.asarray(f).astype(np.float32)
    a[..., :3] *= 1.25 * k
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    im.paste(f, (int(dx), 0), f)
    return im


def card(t, frame):
    if "card" not in _C:
        top = dark(0, dict(x=42.5, y=21.6, ang=SOUTH, z=STAND, pitch=-40, roll=0, fov=46), k=0.5, door_k=2.2)
        bot = face_shot(0.0, STILL, k=0.95)
        _C["card"] = (pane(top, 480), pane(bot, 340))
    a, b = _C["card"]
    im = split_card(a, b, [("heart", "CURTIU", "CORRE PRA PORTA", seg(t, A(83) - 0.1, A(83) + 0.25), 0),
                           ("bubble", "COMENTE “LUZ”", "ACENDE A TELA E ENCARA", seg(t, A(88) - 0.1, A(88) + 0.25), 0)],
                    k=seg(t, T_CARD, T_CARD + 0.4), zoom=1 + 0.04 * seg(t, T_CARD, T.DURATION, lambda u: u))
    t3 = T.end_voice + 0.2
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, 960
    if t >= t3 + 3:
        d.rounded_rectangle((cx - 345, cy - 70, cx + 345, cy + 70), radius=30, fill=(12, 10, 6), outline=(255, 214, 120), width=6)
        d.text((cx, cy + 2), "A PARTE 4 É VOCÊ QUEM DECIDE", font=font(ANTON, 50, ss=1), fill=(255, 255, 255), anchor="mm")
    elif t >= t3:
        u = (t - t3) % 1.0
        r = 78 + 10 * (1 - ease_out(min(1, u * 4)))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(12, 10, 6), outline=(255, 214, 120), width=8)
        d.arc((cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16), -90, -90 + 360 * (1 - u), fill=(255, 70, 90), width=10)
        d.text((cx, cy + 4), str(3 - int(t - t3)), font=font(ANTON, 100, ss=1), fill=(255, 255, 255), anchor="mm")
    return im


# ============================================================================ frame
def timer(t):
    """The call timer: 02:40 when you answer, 00:10 at "dez segundos", 00:00 when the line dies."""
    s9 = S(9)
    v = np.interp(t, [T_ANSWER, s9, T_ENDED - 10, T_ENDED], [160, 160 - (s9 - T_ANSWER), 10, 0])
    return max(0, int(math.ceil(v - 0.02)))


LABEL = {1: "PARTE 1", 2: "PARTE 2"}


def past(t, frame, part, t0, src, speed=1.0, gain=1.0):
    """The same frames you already lived: Part 1 or 2 at `src`, seen again while he walks into them."""
    mod = full if part == 1 else p2
    tt = src + (t - t0) * speed
    im, fx, _ = mod.frame_image(tt, int(tt * 30))
    if gain != 1:
        im = Image.fromarray(np.clip(np.asarray(im, np.float32) * gain, 0, 255).astype(np.uint8))
    im = im.convert("RGB")
    text_c(im, LABEL[part], 250, 58, (255, 240, 200), path=ANTON, spacing=10, stroke=4)
    if t - t0 < 0.13 or np.random.default_rng(frame // 3).random() < 0.07:
        im = glitch(im, 0.5, frame)
    fx = dict(fx, grain=1.5)
    return im, fx, False


def walker_img(step):
    """You from behind, mid-stride, black against your own torch."""
    key = "walker%d" % step
    if key not in _C:
        k = 3
        m = Image.new("L", (300 * k, 820 * k), 0)
        d = ImageDraw.Draw(m)
        cap = lambda a, b, r0, r1: props.capsule(d, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), r0 * k, r1 * k)
        s = 1 if step else -1
        cap((150, 86), (150, 112), 44, 44)
        cap((150, 130), (150, 165), 36, 52)
        cap((92, 200), (208, 200), 34, 34)
        cap((150, 220), (150, 430), 72, 62)
        cap((82, 205), (64, 335), 30, 24)
        cap((64, 335), (78 + 6 * s, 450), 23, 16)
        cap((218, 205), (238, 330), 30, 24)
        cap((238, 330), (206, 402), 23, 16)
        a, b = (0, 34) if step else (34, 0)
        cap((124, 440), (120, 620 - a / 2), 34, 27)
        cap((120, 620 - a / 2), (118, 780 - a), 26, 19)
        cap((176, 440), (180, 620 - b / 2), 34, 27)
        cap((180, 620 - b / 2), (184, 780 - b), 26, 19)
        cap((118, 796 - a), (110, 800 - a), 17, 14)
        cap((184, 796 - b), (192, 800 - b), 17, 14)
        _C[key] = props.lit(props.melt(m, 5 * k).resize((300, 820), Image.LANCZOS), (24, 26, 34), light=(0, -0.7), depth=9, amb=0.25)
    if "halo" not in _C:
        yy, xx = np.mgrid[0:400, 0:400].astype(np.float32)
        r = np.sqrt((xx - 200) ** 2 + ((yy - 200) * 1.0) ** 2) / 200
        al = np.clip(1 - r, 0, 1) ** 2.2 * 255
        _C["halo"] = Image.fromarray(np.dstack([np.full_like(al, 255), np.full_like(al, 226), np.full_like(al, 150), al]).astype(np.uint8), "RGBA")
    return _C[key], _C["halo"]


BACK = dict(az=PI, dist=4.7, camy=-0.75, key=0.26, rim=0.6, ss=0.55)


def back_pose(t):
    """Its head comes round, on twos, after "nunca foi eco"."""
    u = max(0.0, min(1.0, round((t - T_NEVER - 0.35) * 12) / 12 / 1.1))
    return dict(BACK, yaw=-1.9 * ease_in(u), tilt=0.10 * u)


def follow(t, frame):
    """Not your eyes any more. Whoever is looking stands behind both of you."""
    n = sum(1 for s in line_steps() if s <= t)
    last = max([s for s in line_steps() if s <= t], default=t)
    u = seg(t, T_FOLLOW, T_TEN, lambda q: q)
    c = breathe(t, dict(x=42.5, y=lerp(22.4, 20.6, u), ang=NORTH, z=STAND + 0.02, pitch=-46, roll=0.0, fov=50), 0.7)
    wy = lerp(18.3, 15.0, u)
    body, halo = walker_img(n % 2)
    bob = 0.012 * math.exp(-(t - last) * 9)
    spr = [dict(x=42.5, y=wy - 0.35, h=1.05, img=halo, alpha=0.75, emissive=True), dict(x=42.5 + 0.02 * math.sin(t * 2), y=wy, h=0.86 - bob, img=body, alpha=1.0)]
    tor = dict(k=1.5, cx=0.5, cy=0.56, sig=0.20, d0=3.2, col=(255, 236, 190), cap=0.85)
    wd = p2.worlds()["open"]
    I = p2.intensities(1e3, "open") * 0.0
    im = to_1x(ray.render(wd, c, I, sprites=spr, fogk=0.10, torch=tor, exposure=1.7), c)
    e = seg(t, C(29) - 0.2, C(30) + 0.7, ease_out)                            # it steps in from the left, between you and him
    if e > 0:
        ph = [s for s in other_steps() if s <= t]
        k = math.exp(-(t - ph[-1]) * 7) if ph else 0.0
        f = creature.get(**back_pose(t))
        a = np.asarray(f).astype(np.float32)
        f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        im = im.convert("RGB")
        im.paste(f, (int(lerp(-1050, -345, e) + 12 * math.sin(len(ph) * PI)), int(150 + 14 * k)), f)
    return im


def story(t, frame, fx):
    """Everything between the timer and the last ten seconds that is not the phone. None: show the phone."""
    if T_ROOM <= t < T_CARPET:
        return past(t, frame, 1, T_ROOM, 61.2)
    if T_CARPET <= t < T_XMARK:
        return past(t, frame, 1, T_CARPET, 115.4)
    if T_XMARK <= t < T_AGAIN:
        return past(t, frame, 1, T_XMARK, 99.6)
    if T_LIGHTS <= t < T_RUN:
        return past(t, frame, 1, T_LIGHTS, full.T_OFF0 - 0.5)
    if T_RUN <= t < T_KNOW:
        return past(t, frame, 1, T_RUN, full.T_RUN0 + 0.2)
    if T_PATH1 <= t < T_PATH2:
        return past(t, frame, 1, T_PATH1, full.T_LEFT + 0.35, gain=1.9)
    if T_PATH2 <= t < T_INDARK:
        return past(t, frame, 1, T_PATH2, full.T_RIGHT + 0.4)
    if T_INDARK <= t < T_SHOUT:                                              # two points of light at the end of the dark
        im = dark(t, breathe(t, dict(x=42.5, y=21.5, ang=NORTH, z=STAND, pitch=-46, roll=0.0, fov=50)), k=0.0, door_k=0.0)
        f = creature.get(open=0.0, tilt=0.10, dist=9.0, camy=-1.35, key=0.45, rim=0.15, ss=0.7)
        a = np.asarray(f).astype(np.float32)
        v = seg(t, T_INDARK + 0.2, T_INDARK + 1.1)
        a[..., :3] *= 0.42 * v
        f = Image.fromarray(a.astype(np.uint8), "RGBA")
        im = im.convert("RGB")
        im.paste(f, (0, 0), f)
        lay = Image.new("RGB", (W, H))                                        # its eyes find the light before you find it
        d = ImageDraw.Draw(lay)
        for sx in (-0.246, 0.246):
            X, Y, Z = sx * math.cos(0.10) - 1.44 * math.sin(0.10), -1.35 + 1.44 * math.cos(0.10) + sx * math.sin(0.10), 0.45
            q = W / (9.0 - Z) / 0.92
            ex, ey = W / 2 + X * q, H / 2 - (Y + 1.35) * q
            d.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=(235, 242, 255))
        glow = lay.filter(ImageFilter.GaussianBlur(9)).point(lambda q_: min(255, q_ * 5))
        im = Image.fromarray(np.clip(np.asarray(im, np.float32) + (np.asarray(lay, np.float32) + np.asarray(glow, np.float32) * 0.8) * v, 0, 255).astype(np.uint8))
        return im, fx, False
    if T_PCUT <= t < T_CHOOSE:                                               # "abre a porta!": from where you heard it
        r = past(t, frame, 1, T_PCUT, full.T_TOWARD + 0.6)
        hit = sum(math.exp(-(t - h) * 16) for h in door_hits() if t >= h)
        r[1]["shake"] = (7 * hit * math.sin(t * 90), 5 * hit * math.cos(t * 80))
        return r
    if T_CHOOSE <= t < T_WARN:
        return past(t, frame, 2, T_CHOOSE, p2.T_RUN0 + 0.05, speed=0.5, gain=2.0)
    if T_DOOR <= t < T_UNDER:
        return past(t, frame, 2, T_DOOR, p2.T_VOICE + 1.4, gain=2.0)
    if T_UNDER <= t < T_HALT:                                                # ---- the other side of the door
        was = t >= T_WAS
        if not was:
            y = lerp(23.4, 24.9, seg(t, T_UNDER, T_WAS, lambda q: q))
            c = breathe(t, dict(x=42.5, y=y, ang=SOUTH, z=STAND, pitch=-34, roll=0.0, fov=52), 0.6)
            im = dark(t, c, k=0.0, world="closed", junction=True)
            hit = sum(math.exp(-(t - h) * 16) for h in door_hits() if t >= h)
            fx["shake"] = (7 * hit * math.sin(t * 90), 5 * hit * math.cos(t * 80))
            if t < T_UNDER + 0.12:
                im = glitch(im, 0.6, frame)
        else:
            body, halo = caller_img()
            z = seg(t, T_WAS, T_HALT, lambda q: q)
            c = breathe(t, dict(x=42.5, y=lerp(23.5, 24.25, z), ang=SOUTH, z=STAND, pitch=-34, roll=0.0, fov=52), 0.6)
            spr = [dict(x=42.5, y=26.15, h=0.86, img=body, alpha=1.0), dict(x=42.5, y=26.149, h=0.86, img=halo, alpha=0.95, emissive=True)]
            im = dark(t, c, k=0.0, sprites=spr, door_k=1.35)
            if t < T_WAS + 0.1:
                fx["flash"] = 0.3
            if t < T_WAS + 0.16:
                im = glitch(im, 0.6, frame)
        return im, fx, False
    if T_GOES <= t < T_ONLY:
        return past(t, frame, 2, T_GOES, p2.T_WALK + 0.8, gain=1.35)
    if T_FOLLOW <= t < T_TEN:
        if t > T_TEN - 0.10:
            return Image.new("RGB", (W, H)), dict(fx, grain=0.6), False
        im = follow(t, frame)
        if t < T_FOLLOW + 0.12:
            im = glitch(im, 0.6, frame)
        return im, dict(fx, grain=1.1), False
    return None


def frame_image(t, frame):
    fx = {"warm": True, "bloom": 0.7, "grain": 0.8}
    if t < T_VOTE:                                                           # ---- you answer
        down = seg(t, T_REVEAL, T_REVEAL + 0.55, ease_out)
        im = dark(t, wall_cam(t, pitch=lerp(-56, -20, down)), k=lerp(1.0, 1.5, down))
        ringing = t < T_ANSWER + 0.12
        press = seg(t, T_ANSWER - 0.12, T_ANSWER)
        scr = props.screen(t, "ringing", press=press) if ringing else props.screen(t, "call", sec=timer(t), level=0.05)
        buzz = ringing and (t % 1.0) < 0.5
        im = props.draw_phone(im, t, scr, dx=5 * math.sin(t * 160) * buzz, dy=3 * math.cos(t * 137) * buzz + 760 * down,
                              scale=1.0 + 0.05 * press)
        if T_ANSWER <= t < T_ANSWER + 0.1:
            fx["flash"] = 0.12
        return im, fx, False
    if t < T_TITLE:
        return vote(t, frame), dict(fx, bloom=0.5), False
    if t < T_CALL:
        return title(t, frame), fx, False
    if T_STEPS <= t < T_DROP or T_DOOR <= t < T_DROP:
        r = story(t, frame, fx)
        if r is not None:
            return r
    if t < T_MEM or T_BACK <= t < T_DROP:                                    # ---- on the line
        base = [s for s in (T_CALL, T_BACK, T_STEPS, T_AGAIN, T_KNOW, T_SHOUT, T_WARN, T_HALT, T_ONLY, T_TEN) if s <= t][-1]
        shout = T_PORTA <= t < T_PCUT or T_VOLTA <= t < T_DOOR
        if base == T_CALL:
            zoom = lerp(0.98, 1.2, seg(t, T_CALL, T_MEM))
        elif base == T_BACK:                                                 # into the timer
            zoom = lerp(1.0, 1.5, seg(t, T_BACK, T_HOURS + 0.9)) + 0.45 * seg(t, S(9) - 0.2, T_STEPS)
        elif base == T_TEN:
            zoom = lerp(1.75, 1.5, seg(t, T_TEN, T_THANKS)) + 0.10 * seg(t, T_THANKS, T_DROP, lambda q: q)
        elif base in (T_SHOUT, T_WARN):
            zoom = 1.12
        else:
            zoom = 1.0 + 0.05 * seg(t, base, base + 4, lambda q: q)
        lv = level(t)
        im = dark(t, wall_cam(t, y=4.0 + 0.5 * seg(t, T_CALL, T_MEM)), k=1.0)
        dy = 420 * (zoom - 1.0) if zoom > 1.21 else (0 if base != T_BACK else 420 * (zoom - 1.0))
        shake = lv * (9 if shout else 5) if (T_GRITO <= t < T_GRITO_E or shout or T_THANKS <= t < T_THANKS_E) else 0
        im = props.draw_phone(im, t, props.screen(t, "call", sec=timer(t), level=lv), scale=zoom, dy=dy,
                              dx=shake * math.sin(t * 95), rot=None if zoom < 1.3 else -4)
        if shake:
            fx["shake"] = (shake * math.sin(t * 71), shake * math.cos(t * 63))
        if base != T_CALL and t < base + 0.12:
            im = glitch(im, 0.7, frame)
        if t >= T_THANKS and np.random.default_rng(frame // 2).random() < 0.10 + 0.25 * seg(t, T_THANKS, T_DROP, lambda q: q):
            im = glitch(im, 0.5, frame)
        return im, fx, False
    if t < T_BACK:                                                           # ---- the memory: Part 1, awake, shouting
        wd = memory_world()
        u = seg(t, T_MEM, T_BACK, lambda q: q)
        c = dict(x=10.3, y=24.5, ang=0.2 + 1.7 * PI * u, z=STAND + 0.004 * math.sin(t * 2), pitch=-55, roll=1.5 * math.sin(t), fov=56)
        n = len(wd.lights)
        acc = 0
        for j in range(3):                                                   # motion blur on the spin
            cj = dict(c, ang=c["ang"] - j * 0.006)
            acc = acc + ray.render(wd, cj, np.full(n, 0.95 + 0.05 * math.sin(t * 47), np.float32), fogk=0.13, exposure=1.35).astype(np.float32)
        im = to_1x((acc / 3).astype(np.uint8), c)
        if t < T_MEM + 0.14 or np.random.default_rng(frame // 3).random() < 0.12:
            im = glitch(im, 0.45, frame)
        text_c(im, "PARTE 1", 250, 58, (255, 240, 200), path=ANTON, spacing=10, stroke=4)
        fx["grain"] = 1.5
        if t < T_MEM + 0.1:
            fx["flash"] = 0.35
        return im, fx, False
    if t < T_GLASS_E:                                                        # ---- the call drops, the screen dies
        on = 1 - seg(t, T_OFF, T_OFF + 0.1)
        off = t >= T_OFF
        scr = props.screen(t, "ended" if t >= T_ENDED else "call", sec=timer(t), level=0.05)
        if off:                                                              # black glass: you are not alone in it
            scr = props.screen(t, "dead").convert("RGB")
            if "glass" not in _C:
                g = creature.get(**GLASS)
                bg = Image.new("RGB", g.size)
                bg.paste(g, (0, 0), g)
                h = int(g.size[0] * scr.size[1] / scr.size[0])
                g = bg.crop((150, 330, 930, 330 + int(780 * scr.size[1] / scr.size[0]))).resize(scr.size, Image.LANCZOS)
                _C["glass"] = np.asarray(g.transpose(Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(1.6)), np.float32)
            v = 0.62 * seg(t, T_OFF + 0.12, T_OFF + 0.75)
            tint = np.array([0.72, 0.88, 1.1], np.float32)
            scr = Image.fromarray(np.clip(np.asarray(scr, np.float32) + _C["glass"] * tint * v, 0, 255).astype(np.uint8))
        g = max(on, 0.34)
        im = dark(t, wall_cam(t, y=4.5), k=1.0 * on + 0.22 * (1 - on))
        z = 1.0 + 0.32 * seg(t, T_OFF, T_GLASS_E + 0.4)
        im = props.draw_phone(im, t, scr, glow=round(g, 2), scale=z, dy=90 * (z - 1))
        if T_ENDED <= t < T_ENDED + 0.12:
            im = glitch(im, 0.4, frame)
        fx["fade"] = seg(t, T_GLASS_E - 0.08, T_GLASS_E)
        return im, fx, False
    if T_FACE <= t < T_FACE_E:                                               # ---- the screen lights once more
        if T_FACE + FA <= t < T_FB or T_FB + FB <= t < T_FC:
            return Image.new("RGB", (W, H)), dict(fx, grain=0.6), True
        u = t - T_FACE
        on = 0.12 if (0.07 < u < 0.14 or 0.21 < u < 0.25 or 0.98 < u < 1.03) else 1.0
        kw = pose(t)
        im = face_shot(t, kw, k=on)
        if t >= T_FC:
            v = seg(t, T_FC, T_FACE_E)
            fx["shake"] = (22 * v * math.sin(t * 90), 18 * v * math.cos(t * 77))
            if v > 0.72:
                im = glitch(im, 0.9, frame)
        elif t >= T_FB:
            fx["shake"] = (5 * math.sin(t * 90), 4 * math.cos(t * 77))
        return im, dict(fx, grain=0.9), True
    if t < T_CARD:                                                           # ---- black: the ghost of the screen on your eyes
        im = Image.new("RGB", (W, H))
        v = seg(t, A(73) - 0.2, T_WHISPER + 0.6) * (1 - seg(t, T_WHISPER_E + 0.12, T_WHISPER_E + 0.3)) * (t < T_FACE)
        if v > 0.01:                                                         # look closely: it is already beside you
            f = creature.get(**whisper_pose(t))
            a = np.asarray(f).astype(np.float32)
            a = a[..., :3] * a[..., 3:] / 255 * np.array([0.8, 0.92, 1.12], np.float32) * 0.62 * v
            a *= np.clip((1040 - np.arange(W)) / 330, 0, 1)[None, :, None] ** 1.3
            g2 = Image.new("RGB", (W, H))
            g2.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (int(lerp(-560, -330, v) + 5 * math.sin(t * 1.7)), 0))
            im = g2
        return im, dict(fx, grain=0.6), False
    im = card(t, frame)
    if t >= T.DURATION - 0.35:
        fx["fade"] = seg(t, T.DURATION - 0.35, T.DURATION)
    return im, dict(fx, bloom=0.5), True


def door_hits():
    """The pounding on the door (picture and sound share these): never on top of a word."""
    return [T_PORTA_E + 0.02, T_PORTA_E + 0.26, T_PORTA_E + 0.50]


def render_frame(f):
    t = f / look.FPS
    im, fx, nocap = frame_image(t, f)
    out = look.finish(im, f, fx)
    if not nocap:
        look.captions(out, t, T.chunk_at(t))
    return out
