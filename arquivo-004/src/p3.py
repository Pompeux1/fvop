"""BACKROOMS, PARTE 3 (preview): you answer. POV, about 1:15, interactive ending.

Beats: you press "Atender" with NÃO ATENDE dug into the wall behind the phone; the vote; the title; the hum of
the lights on the line; a breath; your own shout from Part 1; the yellow room where you shouted it; the call
timer runs backwards from 02:40; you try to warn yourself, and it is word for word the voice behind the door
of Part 2; the call drops; black; the whisper at your ear; the one with no face; the choice card.
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import look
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
T_WARN = S(9) - 0.1
T_VOLTA, T_VOLTA_E = S(10), Se(10)
T_DOOR = T.w(2, "volta") - 0.05    # "Não entra aí!": now you hear it from the other side
T_WAS = A(60) - 0.05               # "Era você": the door is open, and it is you, on the phone
T_DROP = S(14) - 0.2
T_ENDED = A(66)
T_OFF = A(69) + 0.1
T_WHISPER, T_WHISPER_E = S(16), Se(16)
T_FACE = T_WHISPER_E + 0.12
T_FACE_E = T_FACE + 0.75
T_CARD = S(17) - 0.25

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
    return 0.05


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


def face_shot(t, k=1.0, zoom=1.0, dy=0):
    """The one with no face, an arm's length away, lit by the phone from below."""
    c = breathe(t, dict(x=42.5, y=5.4, ang=SOUTH, z=STAND, pitch=-40, roll=0.0, fov=52))
    im = dark(t, c, k=0.7 * k, door_k=0.5)
    f = props.faceless()
    a = np.asarray(f).astype(np.float32)
    a[..., :3] *= np.array([0.80, 0.92, 1.15], np.float32) * k
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    s = 1.25 * zoom
    f = f.resize((int(900 * s), int(1300 * s)), Image.BICUBIC)
    im = im.convert("RGBA")
    ox, oy = int(W / 2 - f.size[0] / 2 + 4 * math.sin(t * 3)), int(860 - 410 * s + dy)
    im.paste(f, (ox, oy), f)
    return im.convert("RGB")


def card(t, frame):
    if "card" not in _C:
        top = dark(0, dict(x=42.5, y=21.6, ang=SOUTH, z=STAND, pitch=-40, roll=0, fov=46), k=0.5, door_k=2.2)
        bot = face_shot(0.0, k=0.62, zoom=0.72)
        _C["card"] = (pane(top, 480), pane(bot, 440))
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
    """The call timer starts at 02:40 and runs backwards."""
    return max(0, 160 - int(max(0.0, t - T_ANSWER)))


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
    if t < T_MEM or T_BACK <= t < T_DOOR:                                    # ---- on the line
        warn = T_WARN <= t
        if t < T_MEM:
            zoom = lerp(0.98, 1.2, seg(t, T_CALL, T_MEM))
        elif not warn:
            zoom = lerp(1.0, 1.55, seg(t, T_BACK, T_HOURS + 0.9))              # into the timer
        else:
            zoom = 1.12
        lv = level(t)
        im = dark(t, wall_cam(t, y=4.0 + 0.5 * seg(t, T_CALL, T_MEM)), k=1.0)
        dy = 420 * (zoom - 1.0) if t >= T_BACK and not warn else 0
        shake = lv * (9 if t >= T_VOLTA else 5) if (T_GRITO <= t < T_GRITO_E or t >= T_VOLTA) else 0
        im = props.draw_phone(im, t, props.screen(t, "call", sec=timer(t), level=lv), scale=zoom, dy=dy,
                              dx=shake * math.sin(t * 95), rot=None if zoom < 1.3 else -4)
        if shake:
            fx["shake"] = (shake * math.sin(t * 71), shake * math.cos(t * 63))
        if T_BACK <= t < T_BACK + 0.12:
            im = glitch(im, 0.7, frame)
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
    if t < T_DROP:                                                           # ---- the other side of the door
        was = t >= T_WAS
        if not was:
            y = lerp(23.4, 24.9, seg(t, T_DOOR, T_WAS, lambda q: q))
            c = breathe(t, dict(x=42.5, y=y, ang=SOUTH, z=STAND, pitch=-34, roll=0.0, fov=52), 0.6)
            im = dark(t, c, k=0.0, world="closed", junction=True)
            hit = sum(math.exp(-(t - h) * 16) for h in door_hits() if t >= h)
            fx["shake"] = (7 * hit * math.sin(t * 90), 5 * hit * math.cos(t * 80))
            if t < T_DOOR + 0.12:
                im = glitch(im, 0.6, frame)
        else:
            body, halo = caller_img()
            z = seg(t, T_WAS, T_DROP, lambda q: q)
            c = breathe(t, dict(x=42.5, y=lerp(23.5, 24.25, z), ang=SOUTH, z=STAND, pitch=-34, roll=0.0, fov=52), 0.6)
            spr = [dict(x=42.5, y=26.15, h=0.86, img=body, alpha=1.0), dict(x=42.5, y=26.149, h=0.86, img=halo, alpha=0.95, emissive=True)]
            im = dark(t, c, k=0.0, sprites=spr, door_k=1.35)
            if t < T_WAS + 0.1:
                fx["flash"] = 0.3
            if t < T_WAS + 0.16:
                im = glitch(im, 0.6, frame)
        return im, fx, False
    if t < T_OFF + 0.12:                                                     # ---- the call drops, the screen dies
        on = 1 - seg(t, T_OFF, T_OFF + 0.1)
        scr = props.screen(t, "ended" if t >= T_ENDED else "call", sec=timer(t), level=0.05)
        im = dark(t, wall_cam(t, y=4.5), k=1.0 * on)
        im = props.draw_phone(im, t, scr if t < T_OFF else props.screen(t, "dead"), glow=on)
        if T_ENDED <= t < T_ENDED + 0.12:
            im = glitch(im, 0.4, frame)
        fx["fade"] = 1 - on
        return im, fx, False
    if T_FACE <= t < T_FACE_E:                                               # ---- the screen lights once more
        u = t - T_FACE
        on = 1.0 if u < 0.07 or 0.15 < u < 0.21 or u > 0.27 else 0.05
        z = 1.0 + 0.55 * seg(u, 0.27, 0.75, ease_in)
        im = face_shot(t, k=on * 1.05, zoom=z, dy=40 * (z - 1))
        if u > 0.6:
            im = glitch(im, 0.9, frame)
        fx["shake"] = (6 * math.sin(t * 90), 5 * math.cos(t * 77))
        return im, fx, True
    if t < T_CARD:                                                           # ---- black: the ghost of the screen on your eyes
        im = Image.new("RGB", (W, H))
        g = 1 - seg(t, T_OFF, T_OFF + 3.4, lambda q: q)
        if g > 0.01 and t < T_FACE:
            lay = Image.new("L", (W, H), 0)
            ImageDraw.Draw(lay).rounded_rectangle((320, 400, 780, 1320), radius=60, fill=int(62 * g))
            lay = lay.rotate(-6, center=(550, 860)).filter(ImageFilter.GaussianBlur(26))
            im = Image.composite(Image.new("RGB", (W, H), (70, 110, 150)), im, lay)
        v = seg(t, A(73), T_WHISPER + 1.2) * (t < T_FACE)
        if v > 0.01:                                                         # look closely: it is already beside you
            f = props.faceless()
            a = np.asarray(f).astype(np.float32)
            a[..., :3] *= np.array([0.7, 0.88, 1.2], np.float32) * 0.55 * v
            f = Image.fromarray(a.astype(np.uint8), "RGBA").resize((1350, 1950), Image.BICUBIC)
            g2 = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            g2.paste(f, (int(lerp(-960, -640, v)), 120), f)
            im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(g2.convert("RGB"))))
        return im, dict(fx, grain=0.6), False
    im = card(t, frame)
    if t >= T.DURATION - 0.35:
        fx["fade"] = seg(t, T.DURATION - 0.35, T.DURATION)
    return im, dict(fx, bloom=0.5), True


def door_hits():
    """The pounding on the door (picture and sound share these)."""
    v = T.w(2, "volta")
    return [v + 0.02, v + 0.28, v + 0.54, v + 0.86, A(55) - 0.1, A(55) + 0.12, A(55) + 0.34]


def render_frame(f):
    t = f / look.FPS
    im, fx, nocap = frame_image(t, f)
    out = look.finish(im, f, fx)
    if not nocap:
        look.captions(out, t, T.chunk_at(t))
    return out
