"""ARQUIVO 001 — scenes 03 to 11 (B3 retro-TV), drawn with the shared pen/palette of render.py.

Every visual event is cued to a spoken word (absolute times from timeline.py / takes.json).
"""
import math
import random

from PIL import Image, ImageDraw

from render import (BG, WHITE, MID, SLATE, DARK_SLATE, DIM, RED, SKY, TREE_FAR, TREE_MID, ROAD, GRASS_FG,
                    GLASS, W, H, SS, SW, SH, CX, SAFE_L, SAFE_R, SAFE_T, Pen, font, clamp, lerp, smooth,
                    ease_out, seg, mix, fade, draw_chrome, human, driver_cap, tree, moon, static_streaks,
                    cam_hud, window_layer, stamp, truck, beam, road_world, sign_aparecida, roadside_cross,
                    scene02_cabin, ROAD_TOP, ROAD_BOT, LANE_Y)

CS = (150, 158, 160)          # Corpo-Seco: ash grey, darker than the living (WHITE)
CS_DARK = (96, 104, 108)
HOLLOW = (2, 3, 4)
ROOM_WALL = (13, 16, 21)
ROOM_FLOOR = (9, 11, 14)
OLD = {"grain": 1.4, "flicker": 1.0, "scratch": 0.7}


# ----------------------------------------------------------------------------- helpers
_BG_IMG = {}
_MASKS = {}


def clip_outside(img, rect, r=16):
    """Paint BG outside a rounded rect (used after a camera push inside a framed feed)."""
    key = tuple(rect) + (r,)
    if key not in _MASKS:
        m = Image.new("L", (SW, SH), 255)
        x0, y0, x1, y1 = rect
        ImageDraw.Draw(m).rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), radius=r * SS, fill=0)
        _MASKS[key] = m
    if "bg" not in _BG_IMG:
        _BG_IMG["bg"] = Image.new("RGB", (SW, SH), BG)
    img.paste(_BG_IMG["bg"], (0, 0), _MASKS[key])


def dirv(a_deg, f=1):
    a = math.radians(a_deg)
    return f * math.cos(a), math.sin(a)


def straw_hat(p, x, y, r, col=MID, tilt=0.0):
    """The farmer's identifying hat: wide brim + low crown (y = head centre)."""
    p.ellipse(x, y - r * 0.55, r * 1.65, r * 0.22, fill=col)
    sx, sy = p.P(x, y - r * 0.55)
    rr = p.L(r * 0.78)
    p.d.chord((sx - rr, sy - rr * 0.9, sx + rr, sy + rr * 0.9), 180, 360, fill=col)
    p.line([(x - r * 0.7, y - r * 0.62), (x + r * 0.7, y - r * 0.62)], fill=SLATE, width=r * 0.12,
           round_caps=False)


def hat_alone(p, x, y, r, col=MID):
    """Hat lying on the ground / hanging (no head)."""
    p.ellipse(x, y, r * 1.65, r * 0.22, fill=col)
    sx, sy = p.P(x, y)
    rr = p.L(r * 0.78)
    p.d.chord((sx - rr, sy - rr * 0.9, sx + rr, sy + rr * 0.9), 180, 360, fill=col)
    p.line([(x - r * 0.7, y - r * 0.08), (x + r * 0.7, y - r * 0.08)], fill=SLATE, width=r * 0.12,
           round_caps=False)


def walker(p, x, foot_y, s=1.0, phase=0.0, facing=1, col=WHITE, far=MID, bg=BG, carry=False, run=False,
           moving=1.0):
    """B3 human with a walk cycle (legs swing, slight bob); carry = hand on the shoulder pole."""
    f = facing
    A = (30 if run else 17) * s * moving
    by = -abs(math.sin(phase)) * 3 * s * moving
    hip = (x, foot_y - 66 * s + by)
    for k, (c, w) in enumerate(((far, 13 * s), (col, 13.5 * s))):
        ph = phase + (math.pi if k == 0 else 0)
        fx = x + f * A * math.sin(ph)
        lift = max(0.0, math.cos(ph)) * (10 if run else 6) * s * moving
        knee = ((hip[0] + fx) / 2 + f * 5 * s, (hip[1] + foot_y) / 2 - lift * 0.5)
        p.limb([hip, knee, (fx, foot_y - 6 * s - lift)], w, c)
    p.rect(x - 14 * s, foot_y - 132 * s + by, x + 14 * s, foot_y - 62 * s + by, r=12 * s, fill=col)
    p.circle(x + (f * 4 * s if run else 0), foot_y - 160 * s + by, 18.5 * s, fill=col)
    sh = (x + f * 1 * s, foot_y - 118 * s + by)
    if carry:
        el = (sh[0] + f * 17 * s, sh[1] + 4 * s)
        hd = (sh[0] + f * 9 * s, foot_y - 142 * s + by)
    else:
        sw = math.sin(phase + math.pi) * (0.9 if run else 0.5) * moving
        el = (sh[0] + f * (6 + 14 * sw) * s, sh[1] + 26 * s)
        hd = (el[0] + f * (8 + 18 * sw) * s, el[1] + (22 - 10 * abs(sw)) * s)
    p.limb([sh, el, hd], 15.5 * s, bg)
    p.limb([sh, el, hd], 10.5 * s, col)
    return foot_y - 140 * s + by      # shoulder-pole height


def corpo_seco(p, x, foot_y, s=1.0, facing=1, arm_ext=0.0, col=CS, bg=BG, sway=0.0, eye=True, head_k=0.0):
    """Corpo-Seco, side view: very tall, extremely thin, hunched, arms past the knees."""
    f = facing
    dark = mix(bg, col, 0.45)
    hip = (x, foot_y - 128 * s)
    # legs: thin, knees slightly bent
    for k, (c, dx) in enumerate(((dark, 6), (col, -4))):
        knee = (x + f * (dx + 10) * s, foot_y - 64 * s)
        p.limb([(hip[0] + f * dx * 0.5 * s, hip[1]), knee, (x + f * dx * s, foot_y - 4 * s)], 7.5 * s, c)
        p.limb([(x + f * dx * s, foot_y - 4 * s), (x + f * (dx + 14) * s, foot_y - 3 * s)], 6 * s, c)
    # spine: leaning forward (hunch) — a thin trunk, wider at the ribcage
    sh = (x + f * (22 + sway) * s, foot_y - 228 * s)
    p.limb([hip, (x + f * 8 * s, foot_y - 180 * s), sh], 15 * s, col)
    p.ellipse(x + f * 15 * s, foot_y - 196 * s, 13 * s, 26 * s, fill=col)
    for i in range(4):     # ribs
        yy = foot_y - (212 - i * 11) * s
        p.line([(x + f * 6 * s, yy), (x + f * 24 * s, yy + 3 * s)], fill=dark, width=2.2 * s, round_caps=False)
    # head hangs forward and low, below the shoulder line
    hx, hy = sh[0] + f * (24 + 6 * head_k) * s, sh[1] + (6 - 10 * head_k) * s
    p.limb([sh, (hx - f * 8 * s, hy)], 7 * s, col)
    p.ellipse(hx, hy, 15 * s, 18 * s, fill=col)
    if eye:
        p.ellipse(hx + f * 6 * s, hy - 3 * s, 4.2 * s, 5.6 * s, fill=HOLLOW)
    # far arm (hangs)
    s0 = (sh[0] - f * 4 * s, sh[1] + 6 * s)
    p.limb([s0, (s0[0] + f * 6 * s, s0[1] + 70 * s), (s0[0] + f * 10 * s, s0[1] + 140 * s)], 6 * s, dark)
    # near arm: hangs, or extends slowly toward the road (asking for a ride)
    a1 = lerp(86, -4, arm_ext)
    a2 = lerp(90, -2, arm_ext)
    u = dirv(a1, f)
    el = (sh[0] + u[0] * 72 * s, sh[1] + 4 * s + u[1] * 72 * s)
    v = dirv(a2, f)
    hd = (el[0] + v[0] * 70 * s, el[1] + v[1] * 70 * s)
    p.limb([(sh[0], sh[1] + 4 * s), el, hd], 11 * s, bg)
    p.limb([(sh[0], sh[1] + 4 * s), el, hd], 6.5 * s, col)
    for da in (-9, 0, 9):     # long fingers
        w_ = dirv(a2 + da, f)
        p.line([hd, (hd[0] + w_[0] * 24 * s, hd[1] + w_[1] * 24 * s)], fill=col, width=3 * s)
    if arm_ext > 0.6:
        t_ = dirv(-80, f)
        k = seg(arm_ext, 0.6, 1.0)
        p.line([hd, (hd[0] + t_[0] * 16 * s * k, hd[1] + t_[1] * 16 * s * k)], fill=col, width=3.4 * s)
    return (hx, hy)


def corpo_seco_front(p, cx, seat_y, s=1.0, tilt=0.0, mouth=0.0, lean=0.0, look=1.0, col=CS, bg=DARK_SLATE,
                     rib_k=0.0, face_cam=0.0):
    """Seated, frontal (from the dashboard): head hunched low between bony shoulders, hollow eyes."""
    dark = mix(bg, col, 0.4)
    shy = seat_y - 250 * s
    # thighs come toward camera: knees
    for sx in (-1, 1):
        p.limb([(cx + sx * 22 * s, seat_y - 8 * s), (cx + sx * 30 * s, seat_y + 44 * s)], 18 * s, col)
        p.circle(cx + sx * 30 * s, seat_y + 46 * s, 15 * s, fill=col)
    # torso: thin, ribs
    p.rect(cx - 30 * s, shy + 6 * s, cx + 30 * s, seat_y, r=14 * s, fill=col)
    p.rect(cx - 22 * s, seat_y - 80 * s, cx + 22 * s, seat_y - 4 * s, r=10 * s, fill=mix(col, dark, 0.35))
    rc = mix(col, HOLLOW, 0.45 + 0.35 * rib_k)
    for i in range(5):
        yy = shy + (34 + i * 17) * s
        pts = [(cx + (u - 0.5) * 52 * s, yy + 7 * s * math.sin(math.pi * u)) for u in [j / 8 for j in range(9)]]
        p.line(pts[:4], fill=rc, width=(2.6 + 1.2 * rib_k) * s)
        p.line(pts[5:], fill=rc, width=(2.6 + 1.2 * rib_k) * s)
    p.line([(cx, shy + 26 * s), (cx, shy + 120 * s)], fill=rc, width=2.4 * s)
    # bony shoulders (high, narrow) and the hanging long arms resting on the legs
    p.limb([(cx - 48 * s, shy - 6 * s), (cx - 14 * s, shy + 4 * s), (cx + 14 * s, shy + 4 * s),
            (cx + 48 * s, shy - 6 * s)], 13 * s, col)
    for sx in (-1, 1):
        sh = (cx + sx * 46 * s, shy + 12 * s)
        el = (cx + sx * 60 * s, shy + 128 * s)
        hd = (cx + sx * 40 * s, seat_y + 44 * s)
        p.limb([sh, el, hd], 13 * s, bg)
        p.limb([sh, el, hd], 8 * s, col)
        for dx in (-7, 0, 7):
            p.line([(hd[0] + dx * s * 0.6, hd[1]), (hd[0] + dx * s, hd[1] + 30 * s)], fill=col, width=3 * s)
    # neck + head: low, pushed forward, leaning toward the driver
    hx = cx + lean
    hy = shy + 8 * s + abs(lean) * 0.1
    p.ellipse(hx, hy, 29 * s, 36 * s, fill=col)
    # hollow eyes: rotate the eye positions with the head tilt; look = gaze offset toward the driver
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    gaze = look * 7 * s * (1 - face_cam)
    R = lambda ox, oy: (hx + ox * ca - oy * sa, hy + ox * sa + oy * ca)
    for ex in (-12, 12):
        ox = ex * s + gaze
        p.ellipse(*R(ox, -6 * s), 7.5 * s, 12.5 * s, fill=HOLLOW)
        a_, b_ = R(ox + (5 if ex < 0 else -5) * s * 0.4, 9 * s), R(ox + (ex * 0.25) * s, 19 * s)
        p.line([a_, b_], fill=mix(col, HOLLOW, 0.5), width=2.4 * s)
    p.ellipse(*R(gaze * 0.6, 24 * s), 9 * s, (1.2 + 5 * mouth) * s, fill=HOLLOW)
    return (hx, hy)


def driver_front(p, cx, seat_y, s=1.0, look=0.0, tremble=0.0, t=0.0, bg=DARK_SLATE, wheel=True):
    """Driver seen from the dashboard: cap, hands on the wheel. look<0 = head turned toward the passenger."""
    tx = tremble * 2.4 * math.sin(t * 61) * s
    shy = seat_y - 168 * s
    p.rect(cx - 56 * s + tx, shy, cx + 56 * s + tx, seat_y + 10 * s, r=28 * s, fill=WHITE)
    hx, hy = cx + tx + look * 6 * s, shy - 50 * s
    p.rect(cx - 12 * s + tx, shy - 20 * s, cx + 12 * s + tx, shy + 6 * s, fill=WHITE)
    p.circle(hx, hy, 40 * s, fill=WHITE)
    sx, sy = p.P(hx, hy)
    rr = p.L(40 * s)
    p.d.chord((sx - rr * 1.05, sy - rr * 1.1, sx + rr * 1.05, sy + rr * 0.72), 180, 360, fill=MID)
    if abs(look) < 0.35:
        p.ellipse(hx, hy - 8 * s, 46 * s, 9 * s, fill=MID)
    else:
        sg = -1 if look < 0 else 1
        p.limb([(hx + sg * 22 * s, hy - 10 * s), (hx + sg * 58 * s, hy - 6 * s)], 11 * s, MID)
    # arms forward to the wheel (separated arm channel)
    wcx, wcy = cx, seat_y - 36 * s
    for sxn in (-1, 1):
        sh = (cx + sxn * 44 * s + tx, shy + 22 * s)
        el = (cx + sxn * 70 * s + tx, shy + 104 * s)
        hd = (wcx + sxn * 70 * s, wcy - 44 * s + sxn * tremble * 2 * math.sin(t * 47) * s)
        p.limb([sh, el, hd], 22 * s, bg)
        p.limb([sh, el, hd], 16 * s, WHITE)
    if wheel:
        p.ellipse(wcx, wcy, 88 * s, 82 * s, outline=bg, width=22 * s)
        p.ellipse(wcx, wcy, 88 * s, 82 * s, outline=MID, width=13 * s)
        p.line([(wcx - 84 * s, wcy + 8 * s), (wcx + 84 * s, wcy + 8 * s)], fill=MID, width=9 * s)
        p.circle(wcx, wcy + 8 * s, 18 * s, fill=SLATE)
        for sxn in (-1, 1):
            p.circle(wcx + sxn * 70 * s, wcy - 44 * s + sxn * tremble * 2 * math.sin(t * 47) * s, 12 * s, fill=WHITE)
    return (hx, hy)


def hammock(p, x0, x1, y, sag, col=SLATE, edge=MID):
    top, bot = [], []
    for i in range(17):
        u = i / 16
        xx = lerp(x0, x1, u)
        top.append((xx, y + sag * 0.45 * math.sin(math.pi * u)))
        bot.append((xx, y + 14 + sag * math.sin(math.pi * u)))
    p.poly(top + bot[::-1], fill=col)
    p.line(top, fill=edge, width=3)
    for i in range(1, 6):
        u = i / 6
        p.line([(lerp(x0, x1, u), y + sag * 0.45 * math.sin(math.pi * u) + 4),
                (lerp(x0, x1, u), y + 10 + sag * math.sin(math.pi * u))], fill=mix(col, BG, 0.3), width=2,
               round_caps=False)


def body_in_hammock(p, x0, x1, y, sag, hat=True, arm_drop=0.0, t=0.0, col=WHITE):
    """The farmer laid in the hammock: head at the left end, feet at the right."""
    hx = lerp(x0, x1, 0.16)
    hy = y + sag * 0.45 * math.sin(math.pi * 0.16) - 14
    p.circle(hx, hy, 22, fill=col)
    # body bulge under the edge
    pts = [(lerp(x0, x1, u), y + sag * 0.45 * math.sin(math.pi * u) - 18 * math.sin(math.pi * (u - 0.2) / 0.7))
           for u in [0.2 + 0.7 * j / 12 for j in range(13)]]
    p.line(pts, fill=col, width=18)
    if hat:
        straw_hat(p, lerp(x0, x1, 0.46), pts[6][1] - 6, 18)
    if arm_drop > 0:
        # limp arm falls out of the hammock and swings, damped
        ax = lerp(x0, x1, 0.36)
        ay = y + sag * 0.45 * math.sin(math.pi * 0.36) + 4
        sw = math.sin(t * 5.5) * 14 * math.exp(-max(0, t) * 0.9)
        ln = 70 * arm_drop
        p.limb([(ax, ay), (ax + sw * 0.5, ay + ln * 0.5), (ax + sw, ay + ln)], 10, col)


def old_tape_hud(p, t, label="REGISTRO ANTIGO  ·  FITA 03"):
    draw_chrome(p, label)
    x = SAFE_R - 10
    y = SAFE_T + 34
    if int(t * 1.25) % 2 == 0:
        p.poly([(x - 92, y - 13), (x - 92, y + 13), (x - 70, y)], fill=MID)
    p.text("PLAY", x, y, 22, 800, MID, "rm")
    secs = int((t - 19.6) * 1) + 2 * 3600 + 11 * 60
    p.text("%d:%02d:%02d" % (secs // 3600 % 10, secs // 60 % 60, secs % 60), x, y + 34, 18, 700, DIM, "rm")


# ----------------------------------------------------------------------------- SCENE 03
def scene03_room(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.06, seg(t, 19.6, 28.4)), cam_cy=1000)
    # wall, floor, window with moon
    p.rect(-60, 460, W + 60, 1250, fill=ROOM_WALL)
    p.rect(-60, 1250, W + 60, 1420, fill=ROOM_FLOOR)
    p.line([(-60, 1250), (W + 60, 1250)], fill=DARK_SLATE, width=3, round_caps=False)
    for i in range(9):
        p.line([(i * 140 - 40, 470), (i * 140 - 40, 1248)], fill=(16, 19, 24), width=2, round_caps=False)
    p.rect(150, 600, 380, 860, r=10, fill=SKY, outline=DARK_SLATE, width=8)
    p.line([(265, 604), (265, 856)], fill=DARK_SLATE, width=6, round_caps=False)
    p.line([(154, 730), (376, 730)], fill=DARK_SLATE, width=6, round_caps=False)
    moon(p, 320, 660, 22, (200, 208, 216), SKY)
    # oratório (wall niche) with Nossa Senhora Aparecida: mantle silhouette + crown
    glow = seg(t, 24.42, 24.7) * (1 - 0.6 * seg(t, 25.4, 26.2))
    nx, ny = 790, 760
    if glow > 0:
        for rr, a in ((150, 0.10), (110, 0.18), (78, 0.28)):
            p.circle(nx, ny + 10, rr, fill=mix(ROOM_WALL, (70, 78, 88), a * glow / 0.28))
    p.rect(nx - 62, ny - 80, nx + 62, ny + 96, r=60, fill=(9, 11, 15), outline=fade(SLATE, 0.6 + 0.4 * glow, ROOM_WALL),
           width=5)
    mc = mix(DIM, WHITE, glow)
    p.poly([(nx, ny - 32), (nx - 38, ny + 78), (nx + 38, ny + 78)], fill=mc)
    p.circle(nx, ny - 30, 13, fill=mc)
    for dx in (-10, 0, 10):
        p.circle(nx + dx, ny - 50 - (5 if dx == 0 else 0), 4, fill=mc)
    # shelf + candle (flickers)
    p.rect(nx - 70, ny + 120, nx + 70, ny + 132, r=4, fill=DARK_SLATE)
    p.rect(nx - 9, ny + 82, nx + 9, ny + 120, r=3, fill=MID)
    fl = 0.8 + 0.2 * math.sin(t * 17) * math.sin(t * 7.3)
    p.ellipse(nx, ny + 70, 6 * fl, 11 * fl, fill=mix(MID, WHITE, fl))
    # bed: headboard (left), mattress, footboard; the hat hangs on the bedpost
    p.rect(200, 960, 236, 1250, r=8, fill=DARK_SLATE)
    p.rect(820, 1050, 852, 1250, r=8, fill=DARK_SLATE)
    p.rect(222, 1110, 840, 1170, r=12, fill=SLATE)
    p.rect(214, 1170, 230, 1250, fill=DARK_SLATE)
    p.rect(828, 1170, 844, 1250, fill=DARK_SLATE)
    hat_alone(p, 218, 948, 30)
    # the farmer: head on the pillow, body under the blanket breathing slowly
    cough = 0.0
    if 22.3 <= t < 22.9:
        cough = math.sin((t - 22.3) * 40) * 3 * (1 - (t - 22.3) / 0.6)
    br = 6 * math.sin(t * 1.4)
    p.ellipse(300, 1100, 56, 20, fill=(120, 130, 142))
    p.circle(304 + cough * 0.5, 1074 + cough, 30, fill=WHITE)
    # sweat (doente)
    ks = seg(t, 22.26, 22.5) * (1 - seg(t, 23.4, 23.8))
    if ks > 0:
        for i, (dx, ph) in enumerate(((-34, 0.0), (36, 0.4), (-6, 0.8))):
            u = ((t - 22.26) * 0.9 + ph) % 1.0
            p.ellipse(304 + dx, 1034 + 60 * u, 4, 6, fill=fade(MID, ks * (1 - u), ROOM_WALL))
    blanket = [(340, 1112)]
    for i in range(13):
        u = i / 12
        xx = lerp(340, 812, u)
        bump = 34 * math.exp(-((u - 0.18) / 0.16) ** 2) * (1 + br / 34) + 18 * math.exp(-((u - 0.62) / 0.2) ** 2) \
            + 22 * math.exp(-((u - 0.95) / 0.06) ** 2)
        blanket.append((xx, 1074 - bump))
    blanket.append((812, 1112))
    p.poly(blanket, fill=(205, 212, 220))
    p.line(blanket[1:-1], fill=WHITE, width=4)
    # promise: the hand rises (Prometeu) and holds through "Nossa Senhora Aparecida"
    up = seg(t, 23.25, 23.75, ease_out) * (1 - seg(t, 25.5, 26.3))
    sh = (360, 1062)
    el = (lerp(392, 380, up), lerp(1080, 1000, up))
    hd = (lerp(430, 402, up), lerp(1080, 930, up))
    p.limb([sh, el, hd], 16, ROOM_WALL if up > 0.2 else (205, 212, 220))
    p.limb([sh, el, hd], 11, WHITE)
    # sobrevivesse -> santuário: a dotted path from the bed to the niche
    kd = seg(t, 25.83, 27.6, lambda u: u)
    kfade = 1 - seg(t, 28.0, 28.4)
    if kd > 0:
        a0, a1 = (420, 980), (nx - 40, ny + 40)
        n = 22
        for i in range(int(n * kd) + 1):
            u = i / n
            xx = lerp(a0[0], a1[0], u)
            yy = lerp(a0[1], a1[1], u) - 120 * math.sin(math.pi * u)
            p.circle(xx, yy, 4.4, fill=fade(WHITE, kfade, ROOM_WALL))
    if t >= 27.58:
        k = seg(t, 27.58, 27.9) * kfade
        p.text("SANTUÁRIO", nx, ny - 140, 26, 800, fade(WHITE, k, ROOM_WALL), spacing=3)
    old_tape_hud(Pen(img), t)
    fx = dict(OLD)
    if t < 19.9:
        fx["tape"] = 1 - seg(t, 19.6, 19.9)
        fx["glitch"] = 0.6 * (1 - seg(t, 19.6, 19.9))
    if 24.42 <= t < 24.56:
        fx["glitch"] = 0.25
    return fx


def scene03_hammock(img, t):
    p = Pen(img, cam_s=1.04, cam_cy=1050)
    p.rect(-60, 400, W + 60, 1240, fill=SKY)
    moon(p, 800, 640, 30, (200, 208, 216), SKY)
    for i, (xx, hh, kd) in enumerate(((60, 300, 1), (180, 220, 0), (900, 320, 1), (1010, 240, 0))):
        tree(p, xx, 1240, hh, TREE_FAR, kd)
    p.rect(-60, 1240, W + 60, 1420, fill=(10, 12, 15))
    # carriers lift the pole onto their shoulders on "carregado"
    lift = seg(t, 28.5, 29.3, ease_out)
    fy = 1240
    s = 1.18
    phase = 0.0
    walker(p, 230, fy, s, phase, 1, carry=True, moving=0)
    walker(p, 850, fy, s, phase, 1, carry=True, moving=0)
    py = fy - 142 * s - 2 - 0 * lift
    pole_y = lerp(py + 70, py, lift)
    # hammock hanging from the pole (ropes)
    hx0, hx1 = 330, 750
    hy = pole_y + 70
    p.line([(hx0 - 10, pole_y + 6), (hx0, hy)], fill=MID, width=3)
    p.line([(hx1 + 10, pole_y + 6), (hx1, hy)], fill=MID, width=3)
    hammock(p, hx0, hx1, hy, 90)
    body_in_hammock(p, hx0, hx1, hy, 90, hat=True)
    p.limb([(150, pole_y), (930, pole_y)], 12, (130, 116, 96) if False else MID)
    old_tape_hud(Pen(img), t)
    k = seg(t, 29.14, 29.4) * (1 - seg(t, 30.0, 30.3))
    if k > 0:
        p.text("REDE", hx0 + 210, hy + 160, 26, 800, fade(MID, k, (10, 12, 15)), spacing=6)
    return dict(OLD)


# ----------------------------------------------------------------------------- SCENE 04
def ground_world(p, t, off, dusk=True, sky=SKY):
    p.rect(-200, 300, W + 200, 1180, fill=sky)
    moon(p, 820, 560, 28, (196, 204, 212), sky)
    for i in range(-2, 12):
        bx = i * 130 - (off * 0.25 % 130)
        r2 = random.Random(int((i + off * 0.25 // 130) * 7919) & 0xFFFF)
        tree(p, bx, 1182, r2.uniform(140, 230), TREE_FAR, r2.choice((0, 1, 1, 2)))
    p.rect(-200, 1150, W + 200, 1182, fill=TREE_FAR)
    p.rect(-200, 1180, W + 200, 1420, fill=(12, 14, 17))
    # dirt road
    p.rect(-200, 1205, W + 200, 1290, fill=(19, 21, 25))
    for i in range(-2, 16):
        bx = i * 90 - (off % 90)
        r2 = random.Random(int((i + off // 90) * 31337) & 0xFFFF)
        p.ellipse(bx, 1250 + r2.uniform(-25, 25), r2.uniform(6, 14), 3, fill=(28, 31, 36))


def grass_fg(p, t, off, wind=1.0):
    p.rect(-200, 1300, W + 200, 1440, fill=GRASS_FG)
    for i in range(-2, 30):
        bx = i * 42 - (off * 1.3 % 42)
        r2 = random.Random(int((i + off * 1.3 // 42) * 15485863) & 0xFFFF)
        h = r2.uniform(20, 52)
        sw = math.sin(t * 2.1 + bx * 0.02) * 6 * wind
        p.line([(bx, 1312), (bx + sw, 1312 - h)], fill=(15, 18, 22), width=4)


def scene04_abandon(img, t):
    fx = dict(OLD)
    walk_end = 35.3
    v = 120.0
    tw = min(t, walk_end) - 30.3
    stop_k = seg(t, walk_end, walk_end + 0.5)
    travelled = v * tw + v * 0.25 * stop_k
    cam = lerp(1.0, 1.1, seg(t, 41.8, 44.2))
    p = Pen(img, cam_s=cam, cam_cx=560, cam_cy=1160)
    ground_world(p, t, travelled)
    # the forest edge ("mata") comes into view at the right as they stop
    mata_x = 1500 - travelled
    for i, (dx, hh) in enumerate(((0, 420), (120, 360), (230, 470), (360, 400), (-80, 300))):
        tree(p, mata_x + dx, 1210, hh, TREE_MID, i % 2)
    fy = 1262
    s = 1.0
    moving = 1.0 - stop_k
    phase = (t - 30.3) * 6.2
    # pole / hammock state
    lower = seg(t, 39.4, 40.6, smooth)                # set down on the ground at "abandonaram"
    flee = t >= 41.3
    back_x, front_x = 290, 750
    face_front = 1
    if 37.55 <= t < 41.3:
        face_front = -1                                # turns back: the two men look at each other
    pole_y = fy - 140 * s
    ground_y = fy - 6
    # hammock between them (lowered to the ground near the trees)
    hx0, hx1 = back_x + 50, front_x - 50
    hy = lerp(pole_y + 64, ground_y - 22, lower)
    sag = lerp(86, 14, lower)
    if not flee:
        bob = abs(math.sin(phase)) * 3 * moving
        hyb = hy - bob
        if lower < 0.95:
            p.line([(hx0 - 10, lerp(pole_y, ground_y - 30, lower) + 4), (hx0, hyb)], fill=MID, width=3)
            p.line([(hx1 + 10, lerp(pole_y, ground_y - 30, lower) + 4), (hx1, hyb)], fill=MID, width=3)
        hammock(p, hx0, hx1, hyb, sag)
        body_in_hammock(p, hx0, hx1, hyb, sag, hat=t < 36.6, arm_drop=seg(t, 36.42, 36.7) * (1 - lower),
                        t=t - 36.42)
        carry = lower < 0.5
        walker(p, back_x, fy, s, phase, 1, carry=carry, moving=moving)
        walker(p, front_x, fy, s, phase + 0.6, face_front, carry=carry, moving=moving)
        if lower < 0.98:
            py = lerp(pole_y, ground_y - 8, lower)
            p.limb([(back_x - 70, py), (front_x + 70, py)], 11, MID)
        # hat falls when the arm drops (morrido)
        if t >= 36.6:
            u = seg(t, 36.6, 37.1, lambda q: q * q)
            hat_alone(p, lerp(520, 560, u), lerp(hyb + sag * 0.5 - 30, ground_y - 4, u), 18)
    else:
        # abandoned hammock on the ground, the men run back the way they came
        hammock(p, hx0, hx1, ground_y - 22, 14)
        body_in_hammock(p, hx0, hx1, ground_y - 22, 14, hat=False)
        p.limb([(back_x - 70, ground_y - 8), (front_x + 70, ground_y - 8)], 11, MID)
        hat_alone(p, 560, ground_y - 4, 18)
        ru = t - 41.3
        rx = 420 * ru + 60 * ru * ru
        if rx < 900:
            walker(p, back_x - 40 - rx, fy, s, ru * 14, -1, run=True)
            walker(p, front_x - 120 - rx * 1.08, fy, s, ru * 14 + 1.3, -1, run=True)
    # "em vez de cumprir a promessa": the route to Aparecida, interrupted
    kr = seg(t, 38.3, 38.7) * (1 - seg(t, 41.2, 41.7))
    if kr > 0:
        q = Pen(img)
        y = 780
        q.text("CAMBIRA", 150, y - 40, 20, 800, fade(MID, kr), "lm", spacing=2)
        q.text("APARECIDA", 930, y - 40, 20, 800, fade(MID, kr), "rm", spacing=2)
        prog = 0.18
        for i in range(30):
            u = i / 29
            c = WHITE if u <= prog else DIM
            q.circle(lerp(160, 920, u), y, 4.5 if u <= prog else 3.5, fill=fade(c, kr))
        cxp = lerp(160, 920, prog)
        kx = seg(t, 39.3, 39.6)
        if kx > 0:
            q.line([(cxp - 18, y - 18), (cxp - 18 + 36 * kx, y - 18 + 36 * kx)], fill=RED, width=7)
            q.line([(cxp + 18, y - 18), (cxp + 18 - 36 * kx, y - 18 + 36 * kx)], fill=RED, width=7)
    grass_fg(p, t, travelled)
    old_tape_hud(Pen(img), t)
    if 36.42 <= t < 36.56:
        fx["glitch"] = 0.3
    return fx


# ----------------------------------------------------------------------------- SCENE 05
def scene05_rise(img, t):
    """The abandoned body rises in stepped, unnatural motion."""
    p = Pen(img, cam_s=lerp(1.12, 1.3, seg(t, 44.2, 47.8)), cam_cx=560, cam_cy=1150)
    night = (5, 7, 10)
    ground_world(p, t, 600, sky=night)
    for i, (dx, hh) in enumerate(((0, 420), (120, 360), (230, 470), (360, 400), (-80, 300))):
        tree(p, 900 + dx - 0, 1210, hh, (20, 25, 31), i % 2)
    fy = 1256
    hammock(p, 340, 700, fy - 22, 14, col=(52, 60, 70), edge=SLATE)
    p.limb([(220, fy - 8), (780, fy - 8)], 11, SLATE)
    hat_alone(p, 560, fy - 4, 18, col=SLATE)
    raw = seg(t, 45.0, 47.4, lambda u: u)
    steps = 7
    i = math.floor(raw * steps)
    frac = raw * steps - i
    u = min(1.0, (i + smooth(clamp(frac * 5))) / steps)
    jitter = 0
    if 0 < frac < 0.2 and raw < 1:
        jitter = 1
    # draw the figure on its own layer, standing at the pivot, then rotate it up from lying
    lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    q = Pen(lay, cam_s=p.s, cam_cx=p.cx, cam_cy=p.cy)
    pivot = (640, fy - 14)
    corpo_seco(q, pivot[0], pivot[1], 1.05, 1, 0.0, col=CS, bg=night, head_k=1 - u)
    ang = 90 * (1 - u)
    px, py = q.P(*pivot)
    lay = lay.rotate(ang, resample=Image.BICUBIC, center=(px, py))
    img.paste(lay, (0, 0), lay)
    grass_fg(p, t, 600, wind=1.6)
    draw_chrome(Pen(img), "REGISTRO  ·  MATA  ·  SEM DATA")
    fx = {"grain": 1.0}
    if jitter:
        fx["glitch"] = 0.45
    if t < 44.45:
        fx["glitch"] = 0.7 * (1 - seg(t, 44.2, 44.45))
    return fx


def scene05_figure(img, t):
    fx = {}
    s_cam = lerp(1.0, 1.14, seg(t, 47.8, 55.4))
    p = Pen(img, cam_s=s_cam, cam_cx=640, cam_cy=1000)
    lit_sign = 0.3 + 0.55 * seg(t, 53.78, 54.2)
    specs = [{"x": 250, "draw": sign_aparecida}]
    road_world(img, p, t, 0.0, -1e9, -1e8, [])
    # Aparecida sign far behind on the shoulder
    sign_aparecida(p, 250, lit_sign)
    ext = seg(t, 50.39, 53.4, smooth)
    sway = 2.0 * math.sin(t * 0.9)
    corpo_seco(p, 700, ROAD_TOP + 2, 1.3, -1, ext, col=fade(CS, 0.85, SKY), bg=SKY, sway=sway)
    q = Pen(img)
    # identification tag with interference
    kt = seg(t, 48.04, 48.3)
    if kt > 0:
        jx = (random.Random(int(t * 30)).uniform(-14, 14) if t < 48.7 else 0)
        q.rect(SAFE_L + 20 + jx, 560, SAFE_R - 20 + jx, 640, r=10, fill=fade((24, 10, 12), kt),
               outline=fade(RED, kt), width=3)
        q.text("IDENTIFICAÇÃO:  CORPO-SECO", CX + jx, 600, 34, 800, fade(WHITE, kt), spacing=2)
        hx, hy = p.P(700, ROAD_TOP + 2 - 228 * 1.3)
        q.line([(CX, 642), (hx / SS - 10, hy / SS - 40)], fill=fade(RED, kt * 0.8), width=3)
    if 48.04 <= t < 48.7:
        fx["glitch"] = 0.8 * (1 - seg(t, 48.3, 48.7))
    # "uma carona até Aparecida": label near the hand
    kc = seg(t, 53.12, 53.4) * (1 - seg(t, 55.0, 55.4))
    if kc > 0:
        q.text("CARONA?", 330, 930, 30, 800, fade(MID, kc, SKY), spacing=4)
    draw_chrome(Pen(img), "CAM 04  /  ESTRADA  ·  KM 211")
    return fx


# ----------------------------------------------------------------------------- SCENE 06
def icon_stop(p, x, y, k):
    pts = [(x + 52 * math.cos(math.radians(22.5 + 45 * i)), y + 52 * math.sin(math.radians(22.5 + 45 * i)))
           for i in range(8)]
    p.poly(pts, fill=fade(DARK_SLATE, k), outline=fade(WHITE, k), width=5)
    p.text("PARE", x, y, 24, 800, fade(WHITE, k))


def icon_window(p, x, y, k):
    p.rect(x - 52, y - 44, x + 52, y + 44, r=14, fill=fade(GLASS, k), outline=fade(WHITE, k), width=5)
    p.line([(x, y - 22), (x, y + 22)], fill=fade(MID, k), width=6)
    p.poly([(x - 14, y + 12), (x + 14, y + 12), (x, y + 30)], fill=fade(MID, k))


def icon_eye(p, x, y, k):
    pts = []
    for i in range(25):
        a = math.pi * i / 24
        pts.append((x - 56 * math.cos(a), y - 30 * math.sin(a)))
    for i in range(25):
        a = math.pi * i / 24
        pts.append((x + 56 * math.cos(a), y + 30 * math.sin(a)))
    p.poly(pts, fill=fade(BG, k))
    p.line(pts + [pts[0]], fill=fade(WHITE, k), width=5)
    p.circle(x, y, 16, fill=fade(WHITE, k))
    p.circle(x, y, 7, fill=fade(BG, k))


def scene06_protocol(img, t):
    p = Pen(img)
    fx = {}
    kh = seg(t, 55.4, 55.8)
    sl = 1 - ease_out(seg(t, 55.4, 55.9))
    p.rect(SAFE_L + 8 - 600 * sl, 520, SAFE_R - 8 - 600 * sl, 590, r=10, fill=fade(RED, kh))
    blink = 1.0 if int(t * 2) % 2 == 0 else 0.0
    p.circle(SAFE_L + 40 - 600 * sl, 555, 9, fill=fade(WHITE, kh * blink, RED))
    p.text("TRANSMISSÃO DE ADVERTÊNCIA", CX + 14 - 600 * sl, 555, 33, 800, fade(WHITE, kh, RED), spacing=1)
    ka = seg(t, 56.28, 56.6)
    p.text("AVISO AOS MOTORISTAS", CX, 650, 42, 800, fade(WHITE, ka), spacing=2)
    k3 = seg(t, 58.76, 59.0)
    if k3 > 0:
        pop = 1 + 0.25 * (1 - ease_out(seg(t, 58.76, 59.1)))
        p.text("3 RECOMENDAÇÕES", CX, 708, 30 * pop, 800, fade(RED, k3), spacing=3)
    rules = [
        (60.52, 61.0, "REGRA 01", ["NUNCA PARE."], icon_stop, 760, 930),
        (61.72, 62.52, "REGRA 02", ["NUNCA ABAIXE", "O VIDRO."], icon_window, 950, 1120),
        (64.6, 65.08, "REGRA 03", ["NUNCA OLHE PARA O", "BANCO DO PASSAGEIRO"], icon_eye, 1140, 1400),
    ]
    for (t0, tslash, tag, lines, icon, y0, y1) in rules:
        k = seg(t, t0 - 0.06, t0 + 0.2)
        if k <= 0:
            continue
        dx = 40 * (1 - ease_out(seg(t, t0 - 0.06, t0 + 0.3)))
        x0, x1 = SAFE_L + 8 + dx, SAFE_R - 8 + dx
        hot = tag == "REGRA 03" and 67.12 <= t < 68.4
        p.rect(x0, y0, x1, y1, r=16, fill=fade((12, 15, 19), k), outline=fade(RED if hot else SLATE, k),
               width=4 if hot else 3)
        ix, iy = x0 + 92, (y0 + y1) / 2 if tag != "REGRA 03" else y0 + 92
        icon(p, ix, iy, k)
        ks = seg(t, tslash, tslash + 0.22, ease_out)
        if ks > 0:
            p.arc(ix, iy, 70, -90, -90 + 360 * ks, fill=RED, width=8)
            if ks > 0.6:
                kk = seg(ks, 0.6, 1.0)
                p.line([(ix - 48, iy - 48), (ix - 48 + 96 * kk, iy - 48 + 96 * kk)], fill=RED, width=8)
        tx = x0 + 196
        p.text(tag, tx, y0 + 42, 22, 800, fade(RED, k), "lm", spacing=3)
        for j, ln in enumerate(lines):
            p.text(ln, tx, y0 + 92 + j * 50, 40, 800, fade(WHITE, k), "lm")
        if tag == "REGRA 03":
            kb = seg(t, 66.6, 66.9)
            if kb > 0:
                p.text("SE OUVIR BATIDAS", tx, y0 + 206, 30, 800, fade(RED, kb), "lm", spacing=2)
            for i, tk in enumerate((67.12, 67.42, 67.72)):
                if t >= tk:
                    u = seg(t, tk, tk + 0.4)
                    p.text("TOC", tx + 344 + i * 92, y0 + 206, 26, 800, fade(WHITE, 1 - 0.5 * u), "lm")
    if any(t0 - 0.06 <= t < t0 + 0.1 for t0 in (60.52, 61.72, 64.6)):
        fx["glitch"] = 0.3
    if t >= 68.4:
        fx["glitch"] = 0.7
    draw_chrome(p, "CANAL 06  /  ALERTA RODOVIÁRIO")
    return fx


# ----------------------------------------------------------------------------- SCENE 07
def scene07_road(img, t):
    fx = {}
    v = 230.0
    wx = 3000 + v * (t - 71.4)
    p = Pen(img)
    truck_x = -130
    bob = 1.6 * math.sin(t * 47) + 0.8 * math.sin(t * 13)
    hl = (truck_x + 590, 1150 + bob)
    fig_x = 3000 + 1550 - 0 - 0  # world x

    def fig(pp, sx, lit):
        corpo_seco(pp, sx, ROAD_TOP + 4, 1.2, -1, 0.0, col=fade(CS, lit, SKY), bg=SKY, eye=lit > 0.5)
    specs = [{"x": fig_x - 3000 + 3000 - 0 + 0 + (1550 - 1550), "draw": fig}]
    specs = [{"x": 3000 + 1040 + v * (73.72 - 71.4), "draw": fig}]
    road_world(img, p, t, wx, hl[0] + 20, hl[0] + 620, specs)
    beam(img, hl, p, 1.0)
    look = 1
    if 76.55 <= t < 77.05:
        look = -1
    truck(p, truck_x, t, bob, look=look)
    draw_chrome(Pen(img), "CAM 01  /  RODOVIA  ·  02:17")
    return fx


def window_scene(img, t, knocks=(), knock_pts=(), label=None, handprint=0.0, shake_amp=7.0, toc_until=None,
                 glass_dim=1.0, dawn=False, last_knock=None):
    """Passenger window from inside (same design as scene 01), with loud knocks / handprint."""
    p = Pen(img)
    shake = 0.0
    for tk in knocks:
        if tk <= t < tk + 0.3:
            shake += shake_amp * math.sin((t - tk) * 70) * (1 - (t - tk) / 0.3)
    vib = 0.8 * math.sin(t * 53)
    gx0, gy0, gx1, gy1 = 250, 780, 766, 1150
    pw = Pen(img, ox=shake + vib)
    pw.rect(180, 690, 836, 1360, r=28, fill=(16, 19, 24))
    pw.rect(222, 1150, 794, 1338, r=18, fill=DARK_SLATE)
    pw.line([(236, 1182), (780, 1182)], fill=SLATE, width=2, round_caps=False)
    pw.rect(612, 1222, 700, 1244, r=10, fill=SLATE)
    # lock pin: down (locked)
    pw.rect(270, 1166, 290, 1186, r=4, fill=MID)
    gimg, gmask = window_layer()
    off = shake + vib
    if off:
        gimg = gimg.transform(gimg.size, Image.AFFINE, (1, 0, -off * SS, 0, 1, 0))
        gmask = gmask.transform(gmask.size, Image.AFFINE, (1, 0, -off * SS, 0, 1, 0))
    if glass_dim < 1:
        gmask = gmask.point(lambda v: int(v * glass_dim))
    img.paste(gimg, (0, 0), gmask)
    pw.rect(gx0, gy0, gx1, gy1, r=30, outline=WHITE, width=7)
    pw.line([(gx0 + 30, gy0 - 22), (gx1 + 20, gy0 - 22)], fill=MID, width=4)
    for i, (tk, (kx, ky)) in enumerate(zip(knocks, knock_pts)):
        if t < tk:
            continue
        u = (t - tk) / 0.55
        if u < 1:
            for j, rr in enumerate((18 + 64 * ease_out(u), 8 + 40 * ease_out(u))):
                pw.circle(kx, ky, rr, outline=mix(GLASS, WHITE, (1 - u) * (1 - 0.3 * j)), width=4)
        pw.circle(kx, ky, 6, fill=mix(GLASS, MID, 0.8))
        if toc_until is None or t < toc_until:
            pw.text("TOC", kx, ky - 84 - 14 * ease_out(min(u, 1)), 44, 800, WHITE)
    if last_knock is not None and t >= last_knock:
        u = (t - last_knock) / 0.5
        if u < 1:
            pw.circle(640, 900, 10 + 30 * ease_out(u), outline=mix(GLASS, MID, (1 - u) * 0.6), width=3)
    if handprint > 0:
        hand_print(pw, 470, 990, handprint)
    if label:
        p.text(label, CX, 1400, 24, 700, MID, spacing=3)
    return shake


def hand_print(p, x, y, k):
    """Long-fingered handprint on the inside of the glass (pale smear), drawn palm first."""
    col = (110, 118, 124)
    kp = seg(k, 0.0, 0.35)
    if kp > 0:
        p.ellipse(x, y, 40 * kp, 48 * kp, fill=mix(GLASS, col, 0.85))
    fingers = [(-34, -150, -100), (-12, -176, -96), (12, -170, -94), (32, -140, -100), (-52, -60, -150)]
    for i, (dx, ln, ang) in enumerate(fingers):
        kf = seg(k, 0.3 + i * 0.12, 0.5 + i * 0.12)
        if kf <= 0:
            continue
        a = math.radians(ang + (dx * 0.25))
        x0, y0 = x + dx * 0.9, y - 30 if i < 4 else y - 4
        L = abs(ln) * kf
        p.limb([(x0, y0), (x0 + L * 0.5 * math.cos(a), y0 + L * 0.5 * math.sin(a)),
                (x0 + L * math.cos(a), y0 + L * math.sin(a))], 13, mix(GLASS, col, 0.85))


def scene07_window(img, t):
    knocks = (79.9, 80.25, 80.6)
    pts = ((420, 975), (508, 925), (596, 980))
    shake = window_scene(img, t, knocks, pts, label="JANELA DO PASSAGEIRO")
    p = Pen(img)
    p.circle(712, 708, 21, outline=WHITE, width=3)
    p.line([(712, 708), (712, 694)], fill=WHITE, width=3)
    p.line([(712, 708), (721, 712)], fill=WHITE, width=3)
    p.text("02:17", 746, 708, 30, 800, WHITE, "lm")
    draw_chrome(p, "CAM 03  /  CABINE  ·  LADO DO PASSAGEIRO")
    fx = {}
    if shake:
        fx["shake"] = (shake * 0.6, 0)
    return fx


# ----------------------------------------------------------------------------- SCENE 08
def scene08_face(img, t):
    p = Pen(img)
    tr = 3 * math.sin(t * 63)
    # side window behind, dark
    p.rect(140, 600, 940, 1300, r=30, fill=(9, 12, 16))
    p.rect(180, 640, 900, 1000, r=26, fill=GLASS)
    for (sx, sy) in ((300, 700), (520, 760), (760, 690)):
        p.circle(sx, sy, 2.4, fill=SLATE)
    turn = seg(t, 81.9, 82.08)
    hx, hy = 560 + tr, 1010
    # shoulders + head (big) with the cap; brim flips from forward (right) to the window (left)
    p.rect(330 + tr, 1180, 790 + tr, 1420, r=90, fill=WHITE)
    p.rect(520 + tr, 1120, 600 + tr, 1200, fill=WHITE)
    p.circle(hx, hy, 160, fill=WHITE)
    sx, sy = p.P(hx, hy)
    rr = p.L(160)
    p.d.chord((sx - rr * 1.04, sy - rr * 1.08, sx + rr * 1.04, sy + rr * 0.95), 180, 360, fill=MID)
    f = 1 - 2 * turn
    if abs(f) > 0.3:
        bx = hx + f * 160 * 0.55
        p.limb([(bx, hy - 13), (bx + f * 160 * 0.85, hy - 3)], 52, MID)
    else:
        p.ellipse(hx, hy - 20, 190, 30, fill=MID)
    # a drop of sweat
    kd = seg(t, 82.1, 82.6)
    if kd > 0:
        p.ellipse(hx + 130 * (1 if turn < 0.5 else -1), hy + 30 + 50 * kd, 9, 14, fill=MID)
    draw_chrome(p, "CAM 02  /  CABINE")
    return {}


def scene08_glass(img, t):
    window_scene(img, t, label=None)
    draw_chrome(Pen(img), "CAM 03  /  CABINE  ·  LADO DO PASSAGEIRO")
    fx = {}
    if t > 83.3:
        fx["glitch"] = seg(t, 83.3, 83.7) * 1.0
    return fx


FEED = (70, 500, 946, 1400)


def cab_two_shot(img, t, cam_s=1.0, cam_c=(500, 950), creature=True, cs_state=None, drv_state=None,
                 dirt=0.0, ghost=0.0, label="CAM 05  /  PAINEL", tc="02:19:%02d", tc0=83.7):
    """Frontal two-shot from the dashboard: passenger (left of frame), driver (right)."""
    p = Pen(img, cam_s=cam_s, cam_cx=cam_c[0], cam_cy=cam_c[1])
    x0, y0, x1, y1 = FEED
    p.rect(x0, y0, x1, y1, fill=(8, 10, 13))
    # cab rear wall + rear window
    p.rect(x0, 560, x1, 1300, fill=(14, 17, 22))
    p.rect(150, 640, 866, 860, r=26, fill=SKY, outline=(26, 32, 40), width=10)
    for (sx, sy) in ((240, 700), (420, 760), (640, 690), (790, 790), (530, 820)):
        p.circle(sx, sy, 2.4, fill=SLATE)
    p.rect(150, 820, 866, 860, fill=TREE_FAR)
    p.line([(x0, 572), (x1, 572)], fill=DARK_SLATE, width=6, round_caps=False)
    pcx, dcx, seat_y = 312, 712, 1226
    # seats
    for sx in (pcx, dcx):
        p.rect(sx - 118, 860, sx + 118, 1300, r=40, fill=DARK_SLATE)
        p.rect(sx - 60, 790, sx + 60, 870, r=22, fill=DARK_SLATE)
        p.line([(sx - 90, 1000), (sx + 90, 1000)], fill=(46, 54, 64), width=3, round_caps=False)
    if dirt > 0:
        rng = random.Random(5)
        for i in range(16):
            kk = seg(dirt, i / 20, i / 20 + 0.25)
            if kk <= 0:
                continue
            dx, dy = rng.uniform(-90, 90), rng.uniform(1150, 1290)
            p.ellipse(pcx + dx, dy, rng.uniform(6, 16) * kk, rng.uniform(4, 9) * kk, fill=(64, 60, 54))
    if ghost > 0:
        # dashed outline where the creature sat, flickers once and is gone
        for i in range(0, 36, 2):
            a0, a1 = i * 10, i * 10 + 10
            p.arc(pcx, seat_y - 260, 36, a0, a1, fill=fade(SLATE, ghost, DARK_SLATE), width=3)
        for yy in range(int(seat_y - 220), int(seat_y), 22):
            p.line([(pcx - 30, yy), (pcx - 30, yy + 11)], fill=fade(SLATE, ghost, DARK_SLATE), width=3)
            p.line([(pcx + 30, yy), (pcx + 30, yy + 11)], fill=fade(SLATE, ghost, DARK_SLATE), width=3)
    cs = cs_state or {}
    dv = drv_state or {}
    if creature:
        corpo_seco_front(p, pcx + cs.get("dx", 0), seat_y, 1.22, tilt=cs.get("tilt", 0), mouth=cs.get("mouth", 0),
                         lean=cs.get("lean", 0), look=cs.get("look", 1), rib_k=cs.get("rib", 0),
                         face_cam=cs.get("face_cam", 0))
    driver_front(p, dcx, seat_y, 1.0, look=dv.get("look", 0), tremble=dv.get("tremble", 0), t=t)
    # dashboard edge (foreground)
    p.rect(x0, 1316, x1, y1 + 40, r=30, fill=(20, 24, 30))
    p.line([(x0 + 20, 1320), (x1 - 20, 1320)], fill=SLATE, width=3)
    clip_outside(img, FEED, 16)
    q = Pen(img)
    tcs = tc % (int(t - tc0 + 4) % 60) if "%" in tc else tc
    cam_hud(q, x0, y0, x1, y1, label, tcs, t)
    return p


def scene08_reveal(img, t):
    talk = 0.0
    for (a, b) in ((84.83, 87.68), (91.44, 94.24)):
        if a <= t < b:
            talk = 0.5 + 0.5 * abs(math.sin(t * 14))
    lean = 46 * seg(t, 91.2, 93.0) + 6 * seg(t, 84.4, 86.0)
    tilt = -10 - 12 * seg(t, 84.0, 88.0)
    cs = {"tilt": tilt, "mouth": talk, "lean": lean, "look": 1}
    trem = 0.5 + 0.5 * seg(t, 88.2, 88.6)
    dv = {"look": 0.0, "tremble": trem}
    cs_ = lerp(1.0, 1.06, seg(t, 83.7, 95.0))
    cab_two_shot(img, t, cam_s=cs_, cam_c=(508, 1000), cs_state=cs, drv_state=dv)
    draw_chrome(Pen(img), "CAM 05  /  CABINE  ·  PAINEL")
    fx = {}
    if t < 83.9:
        fx["glitch"] = 0.6 * (1 - seg(t, 83.7, 83.9))
    return fx


# ----------------------------------------------------------------------------- SCENE 09
def scene09_look(img, t):
    look = -1.0 * seg(t, 96.16, 96.5)
    push = seg(t, 97.8, 102.9, smooth)
    cam_s = lerp(1.06, 1.75, push)
    cx = lerp(508, 340, push)
    cy = lerp(1000, 960, push)
    face = seg(t, 102.95, 103.3, ease_out)
    cs = {"tilt": lerp(-22, 0, face), "mouth": 0.0, "lean": lerp(46, 0, face), "look": 1,
          "rib": seg(t, 100.96, 101.96), "face_cam": face}
    dv = {"look": look, "tremble": 1.0}
    cab_two_shot(img, t, cam_s=cam_s, cam_c=(cx, cy), cs_state=cs, drv_state=dv)
    draw_chrome(Pen(img), "CAM 05  /  CABINE  ·  PAINEL")
    fx = {}
    if 102.95 <= t < 103.2:
        fx["glitch"] = 0.5
    return fx


def radio(p, t, display="FM  87.9", needle=0.42, noise=0.0, wave=0.0, bgcol=(14, 17, 22), seed=0):
    p.rect(110, 700, 906, 1260, r=30, fill=bgcol)
    p.rect(150, 760, 866, 1200, r=26, fill=DARK_SLATE, outline=SLATE, width=4)
    # speaker grille
    for i in range(6):
        for j in range(6):
            p.circle(214 + i * 30, 860 + j * 30, 7, fill=(20, 24, 30))
    # display
    dx0, dy0, dx1, dy1 = 420, 800, 830, 920
    p.rect(dx0, dy0, dx1, dy1, r=12, fill=(8, 10, 13), outline=SLATE, width=3)
    if display:
        p.text(display, (dx0 + dx1) / 2, (dy0 + dy1) / 2, 52, 800, WHITE)
    if wave > 0:
        pts = []
        rng = random.Random(seed)
        for i in range(41):
            u = i / 40
            pts.append((lerp(dx0 + 20, dx1 - 20, u),
                        (dy0 + dy1) / 2 + wave * 34 * math.sin(u * 31 + t * 40) * math.sin(math.pi * u) *
                        rng.uniform(0.4, 1.0)))
        p.line(pts, fill=WHITE, width=4)
    if noise > 0:
        static_streaks(p, dx0, dy0, dx1, dy1, seed + 3, 0.35 * noise, min(1.0, noise))
    # tuning scale + needle
    sx0, sx1, sy = 420, 830, 990
    p.line([(sx0, sy), (sx1, sy)], fill=MID, width=3)
    for i in range(21):
        xx = lerp(sx0, sx1, i / 20)
        p.line([(xx, sy - (18 if i % 5 == 0 else 10)), (xx, sy)], fill=MID, width=3, round_caps=False)
    for i, lab in enumerate(("88", "92", "96", "100", "104")):
        p.text(lab, lerp(sx0, sx1, i / 4), sy + 32, 20, 700, DIM)
    nx = lerp(sx0, sx1, needle)
    p.line([(nx, sy - 40), (nx, sy + 8)], fill=RED, width=5)
    # knobs
    for kx in (500, 750):
        p.circle(kx, 1120, 40, fill=SLATE)
        p.circle(kx, 1120, 40, outline=MID, width=4)
        a = math.radians(-60 + (needle * 120 if kx == 750 else 30))
        p.line([(kx, 1120), (kx + 30 * math.sin(a), 1120 - 30 * math.cos(a))], fill=WHITE, width=5)


def scene09_radio(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.08, seg(t, 103.4, 106.4)), cam_cy=980)
    lost = seg(t, 104.28, 105.64)
    rng = random.Random(int(t * 30))
    needle = 0.42 + lost * rng.uniform(-0.05, 0.05)
    disp = "FM  87.9"
    if lost > 0.2 and rng.random() < lost:
        disp = "- -  - -"
    radio(p, t, display=disp, needle=needle, noise=lost * 1.6, seed=int(t * 30))
    draw_chrome(Pen(img), "CAM 05  /  CABINE  ·  RÁDIO")
    if t >= 105.64:
        q = Pen(img)
        k = seg(t, 105.64, 105.8)
        q.text("SEM SINAL", CX, 1320, 34, 800, fade(RED, k), spacing=6)
    return {"glitch": 0.15 + 0.85 * seg(t, 104.28, 106.3), "grain": 2.0 * lost, "tape": seg(t, 105.6, 106.4)}


def scene09_silence(img, t):
    return {"blackout": True}


# ----------------------------------------------------------------------------- SCENE 10
def scene10_empty(img, t):
    dv = {"look": -1.0 if t < 109.9 else lerp(-1, -1, 0), "tremble": 1.0}
    ghost = 0.0
    if 110.7 <= t < 111.3:
        ghost = 1.0 if int(t * 12) % 2 == 0 else 0.3
    dirt = seg(t, 112.46, 113.74, lambda u: u)
    cab_two_shot(img, t, cam_s=lerp(1.04, 1.1, seg(t, 107.4, 113.8)), cam_c=(420, 1000), creature=False,
                 drv_state=dv, dirt=dirt, ghost=ghost)
    q = Pen(img)
    kv = seg(t, 110.7, 110.95) * (1 - seg(t, 113.3, 113.7))
    if kv > 0:
        q.text("VAZIO", 312, 1060, 40, 800, fade(WHITE, kv, DARK_SLATE), spacing=8)
    kd = seg(t, 112.46, 112.7)
    if kd > 0:
        q.text("TERRA", 312, 1350, 24, 800, fade(MID, kd, (20, 24, 30)), spacing=5)
    draw_chrome(Pen(img), "CAM 05  /  CABINE  ·  PAINEL")
    fx = {}
    if t < 108.2:   # transmission returns: scan-in from black
        y = int(SH * seg(t, 107.4, 108.1))
        ImageDraw.Draw(img).rectangle((0, y, SW, SH), fill=BG)
        ImageDraw.Draw(img).rectangle((0, y - 4 * SS, SW, y), fill=MID)
        fx["glitch"] = 0.6
    return fx


def scene10_hand(img, t):
    hp = seg(t, 114.3, 115.3, lambda u: u)
    window_scene(img, t, label=None, handprint=hp, last_knock=117.4)
    p = Pen(img)
    kl = seg(t, 116.18, 116.5)
    if kl > 0:
        p.text("LADO DE DENTRO", CX, 1400, 24, 700, fade(MID, kl), spacing=3)
    draw_chrome(p, "CAM 03  /  CABINE  ·  LADO DO PASSAGEIRO")
    g = seg(t, 115.6, 117.6) * 0.9
    return {"glitch": g, "grain": g * 1.5}


# ----------------------------------------------------------------------------- SCENE 11
DAWN_TOP = (12, 15, 20)
DAWN_HZ = (64, 70, 80)


def dawn_sky(p, y0, y1):
    n = 24
    for i in range(n):
        u = i / n
        p.rect(-200, lerp(y0, y1, u), W + 200, lerp(y0, y1, (i + 1) / n) + 1, fill=mix(DAWN_TOP, DAWN_HZ, u ** 1.6))


def scene11_dawn(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.04, seg(t, 117.6, 120.4)), cam_cy=1150)
    dawn_sky(p, 300, ROAD_TOP)
    p.ellipse(760, ROAD_TOP, 260, 60, fill=mix(DAWN_HZ, (110, 118, 128), 0.6))
    for i in range(-1, 10):
        r2 = random.Random(i * 7919)
        tree(p, i * 120 + 30, ROAD_TOP + 2, r2.uniform(130, 210), (30, 35, 42), r2.choice((0, 1, 1, 2)))
    p.rect(-200, ROAD_TOP - 30, W + 200, ROAD_TOP, fill=(30, 35, 42))
    p.rect(-200, ROAD_TOP, W + 200, ROAD_BOT, fill=(24, 28, 34))
    for i in range(-1, 10):
        p.line([(i * 140, 1186), (i * 140 + 70, 1186)], fill=(70, 78, 88), width=5, round_caps=False)
    p.rect(-200, ROAD_BOT, W + 200, H + 200, fill=(14, 17, 21))
    # the truck stopped on the shoulder, lights off, cab empty, door open
    truck(p, 160, 0.0, 0.0, lights=False, driver=False)
    cx0 = 160 + 386
    p.rect(cx0 + 14, 1086, cx0 + 60, 1196, r=6, fill=(10, 12, 15))
    p.rect(cx0 - 30, 1080, cx0 + 14, 1200, r=6, fill=SLATE)
    k = seg(t, 118.0, 118.5)
    p.text("CABINE VAZIA", cx0 + 60, 980, 26, 800, fade(WHITE, k, DAWN_TOP), spacing=4)
    draw_chrome(Pen(img), "CAM 01  /  RODOVIA  ·  AMANHECER")
    return {}


def scene11_radio(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.12, seg(t, 120.4, 125.9)), cam_cy=980)
    words = [(120.96, 122.24), (122.72, 124.0), (124.4, 125.68)]
    wave = 0.0
    disp = "FM  87.9"
    for a, b in words:
        if a <= t < b:
            wave = 0.5 + 0.5 * abs(math.sin(t * 9))
            disp = None
    radio(p, t, display=disp, needle=0.42, wave=wave, noise=0.3, bgcol=(26, 30, 36), seed=int(t * 30))
    q = Pen(img)
    for i, (a, b) in enumerate(words):
        if t >= a:
            k = seg(t, a, a + 0.2)
            q.text("APARECIDA", CX, 1300 - 0 + 0, 36, 800, fade(WHITE if a <= t < b else DIM, k), spacing=8) \
                if a <= t < b or i == max(j for j, (aa, _) in enumerate(words) if t >= aa) else None
    draw_chrome(Pen(img), "CAM 05  /  CABINE  ·  RÁDIO  ·  06:02")
    fx = {"grain": 0.6}
    for a, _ in words:
        if a <= t < a + 0.12:
            fx["glitch"] = 0.4
    return fx


def scene11_silhouette(img, t):
    push = seg(t, 125.9, 134.9, smooth)
    p = Pen(img, cam_s=lerp(1.0, 1.42, push), cam_cx=CX, cam_cy=985)
    hz = 960
    dawn_sky(p, 300, hz)
    p.ellipse(CX, hz, 300, 70, fill=mix(DAWN_HZ, (120, 128, 138), 0.55))
    # tree walls on both sides
    for side in (-1, 1):
        for i in range(9):
            u = i / 8
            xx = CX + side * lerp(150, 620, u ** 1.3)
            hh = lerp(110, 520, u ** 1.4)
            tree(p, xx, lerp(hz + 6, hz + 300, u ** 1.5), hh, mix((26, 31, 38), (12, 15, 19), u), i % 2)
    p.rect(-200, hz, W + 200, H + 200, fill=(16, 19, 24))
    p.poly([(CX - 16, hz), (CX + 16, hz), (CX + 560, 1430), (CX - 560, 1430)], fill=(26, 30, 36))
    for i in range(7):
        z0 = (i + 0.5) / 7
        z1 = z0 + 0.05
        ya, yb = hz + (1430 - hz) * z0 ** 2, hz + (1430 - hz) * z1 ** 2
        p.poly([(CX - 2 - 9 * z0, ya), (CX + 2 + 9 * z0, ya), (CX + 2 + 9 * z1, yb), (CX - 2 - 9 * z1, yb)],
               fill=(84, 92, 102))
    # low mist band
    p.rect(-200, hz - 6, W + 200, hz + 26, fill=mix((16, 19, 24), DAWN_HZ, 0.5))
    # the silhouette in the middle of the road, facing the camera side-on, arm slowly extends ("com ele")
    ext = seg(t, 132.12, 133.9, smooth)
    corpo_seco(p, CX - 6, hz + 96, 0.62, 1, ext, col=(10, 12, 15), bg=mix((16, 19, 24), DAWN_HZ, 0.3), eye=False)
    draw_chrome(Pen(img), "CAM 01  /  RODOVIA  ·  AMANHECER")
    fx = {}
    if 133.92 <= t < 134.1:
        fx["glitch"] = 0.35
    if t > 134.6:
        fx["glitch"] = 0.9
    return fx


def scene11_end(img, t):
    p = Pen(img)
    k = seg(t, 135.1, 135.6)
    off = seg(t, 138.4, 138.9)
    if t >= 138.9:
        return {"blackout": True}
    p.text("ARQUIVO 001", CX, 860, 104, 800, fade(WHITE, k), spacing=3)
    kr = seg(t, 135.4, 136.0, ease_out)
    if kr > 0:
        p.line([(CX - 190, 932), (CX - 190 + 380 * kr, 932)], fill=RED, width=4, round_caps=False)
    ke = seg(t, 135.9, 136.3)
    p.text("ENCERRADO", CX, 1000, 44, 800, fade(MID, ke), spacing=10)
    kc = seg(t, 136.4, 136.9)
    p.text("CASO NÃO RESOLVIDO", CX, 1080, 24, 700, fade(RED, kc), spacing=5)
    km = seg(t, 136.6, 137.1) * 0.9
    p.text("MÚSICA: KEVIN MACLEOD (INCOMPETECH.COM) · CC BY 4.0", CX, 1330, 20, 700, fade(DIM, km))
    draw_chrome(p, "FIM DA TRANSMISSÃO", k)
    fx = {}
    if 138.0 <= t < 138.35:
        fx["glitch"] = 0.9
    if off > 0:
        # CRT power-off: picture collapses to a line
        hh = int(SH * (1 - off) * 0.5)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, SW, SH // 2 - hh - 2 * SS), fill=BG)
        d.rectangle((0, SH // 2 + hh + 2 * SS, SW, SH), fill=BG)
        d.rectangle((0, SH // 2 - 2 * SS, SW, SH // 2 + 2 * SS), fill=fade(WHITE, 1 - seg(off, 0.6, 1.0)))
    return fx


SCENES = {
    "s03a-quarto": scene03_room,
    "s03b-rede": scene03_hammock,
    "s04-abandono": scene04_abandon,
    "s05a-levanta": scene05_rise,
    "s05b-figura": scene05_figure,
    "s06-protocolo": scene06_protocol,
    "s07a-cabine": lambda img, t: scene02_cabin(img, t, t_change=70.0) or {},
    "s07b-acostamento": scene07_road,
    "s07c-janela": scene07_window,
    "s08a-rosto": scene08_face,
    "s08b-vidro": scene08_glass,
    "s08c-banco": scene08_reveal,
    "s09a-banco": scene09_look,
    "s09b-radio": scene09_radio,
    "s09c-silencio": scene09_silence,
    "s10a-banco": scene10_empty,
    "s10b-vidro": scene10_hand,
    "s11a-amanhecer": scene11_dawn,
    "s11b-radio": scene11_radio,
    "s11c-silhueta": scene11_silhouette,
    "s11d-encerrado": scene11_end,
}


def draw(img, t, shot):
    return SCENES[shot](img, t) or {}
