"""ARQUIVO 002 — O CURUPIRA: every shot after the no-signal open (B3 retro-TV language).

Each visual event is cued to a spoken word (absolute times; see timeline.py / takes.json).
Recurring identifiers: the Curupira is small, ash-grey, with RED flame hair, pale eyes and
feet turned backwards; hunter 1 wears the wide hat, hunter 2 is bare-headed, hunter 3 (the
survivor) carries a backpack. Footprints are the motif: toes point one way, the walk goes
the other.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from render import (BG, WHITE, MID, SLATE, DARK_SLATE, DIM, RED, SKY, TREE_FAR, TREE_MID, GRASS_FG,
                    W, H, SS, SW, SH, CX, SAFE_L, SAFE_R, SAFE_T, Pen, font, clamp, lerp, smooth, ease_out,
                    seg, mix, fade, draw_chrome, tree, moon, static_streaks, cam_hud, stamp)

CUR = (112, 122, 128)          # Curupira body: ash grey, darker than the living
HOT = (246, 128, 104)          # flame highlight (red family)
MUD = (21, 22, 24)
PRINT = (8, 9, 11)
PRINT_RIM = (60, 66, 74)
PAPER = (206, 212, 218)
INK = (58, 66, 76)
OLD = {"grain": 1.3, "flicker": 1.0, "scratch": 0.6}


# ----------------------------------------------------------------------------- helpers
def rot(cx, cy, lx, ly, a):
    ca, sa = math.cos(a), math.sin(a)
    return cx + lx * ca - ly * sa, cy + lx * sa + ly * ca


def sky(p, y0, y1, top, hz, n=20):
    for i in range(n):
        u = i / n
        p.rect(-300, lerp(y0, y1, u), W + 300, lerp(y0, y1, (i + 1) / n) + 1, fill=mix(top, hz, u ** 1.5))


def spotlight(img, cx, cy, r, ambient=0.1, soft=0.35):
    """Darken everything outside a soft flashlight circle (output-pixel coords)."""
    q = 4
    m = Image.new("L", (SW // q, SH // q), int(255 * (1 - ambient)))
    d = ImageDraw.Draw(m)
    rr = r * SS / q
    x, y = cx * SS / q, cy * SS / q
    d.ellipse((x - rr, y - rr * 0.82, x + rr, y + rr * 0.82), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(rr * soft)).resize((SW, SH), Image.BILINEAR)
    img.paste((0, 0, 0), (0, 0, SW, SH), m)


def cone(img, p, origin, ang_deg, length, spread_deg, k=1.0, col=(222, 228, 236)):
    """Additive flashlight cone from origin (pen coords)."""
    q = 4
    lay = Image.new("L", (SW // q, SH // q), 0)
    d = ImageDraw.Draw(lay)
    ox, oy = p.P(*origin)
    L = p.L(length)
    a0, a1 = math.radians(ang_deg - spread_deg / 2), math.radians(ang_deg + spread_deg / 2)
    pts = [(ox / q, oy / q), ((ox + L * math.cos(a0)) / q, (oy + L * math.sin(a0)) / q),
           ((ox + L * math.cos(a1)) / q, (oy + L * math.sin(a1)) / q)]
    d.polygon(pts, fill=int(70 * k))
    lay = lay.filter(ImageFilter.GaussianBlur(p.L(16) / q)).resize((SW, SH), Image.BILINEAR)
    img.paste(col, (0, 0, SW, SH), lay)


def _oval(x, y, lx, ly, rx, ry, a, n=20):
    return [rot(x, y, lx + rx * math.cos(2 * math.pi * i / n), ly + ry * math.sin(2 * math.pi * i / n), a)
            for i in range(n)]


def footprint(p, x, y, s=1.0, ang=-90.0, k=1.0, bg=MUD, fill=PRINT, rim=PRINT_RIM, hl_heel=0.0, hl_toes=0.0):
    """Top-view bare footprint; ang = direction the TOES point (deg, 0 = right, -90 = up)."""
    a = math.radians(ang)
    f = fade(fill, k, bg)
    r_ = fade(rim, k, bg)
    heel = _oval(x, y, -13 * s, 0, 8.5 * s, 7.5 * s, a)
    ball = _oval(x, y, 8 * s, 0.8 * s, 9.5 * s, 10.5 * s, a)
    arch = [rot(x, y, lx, ly, a) for lx, ly in ((-13 * s, -7 * s), (8 * s, -9.5 * s), (8 * s, 10.5 * s),
                                                  (-13 * s, 6 * s))]
    for shp in (heel, ball):
        p.poly(shp, fill=r_)
    p.poly(arch, fill=r_)
    sh = 1.6 * s
    p.poly(_oval(x, y, -13 * s, 0, 8.5 * s - sh, 7.5 * s - sh, a), fill=f)
    p.poly(_oval(x, y, 8 * s, 0.8 * s, 9.5 * s - sh, 10.5 * s - sh, a), fill=f)
    p.poly([rot(x, y, lx, ly, a) for lx, ly in ((-13 * s, -5.6 * s), (8 * s, -8 * s), (8 * s, 9 * s),
                                                 (-13 * s, 4.6 * s))], fill=f)
    for (ly, rr, lx) in ((-8.5, 4.2, 23.5), (-2.4, 3.2, 24.5), (2.8, 2.9, 23.5), (7.4, 2.6, 21.5), (11.2, 2.3, 18.5)):
        tx, ty = rot(x, y, lx * s, ly * s, a)
        p.circle(tx, ty, rr * s, fill=f, outline=r_, width=1.4 * s)
    if hl_heel > 0:
        hx, hy = rot(x, y, -13 * s, 0, a)
        p.circle(hx, hy, 15 * s, outline=fade(RED, hl_heel, bg), width=max(3.4, 1.2 * s))
    if hl_toes > 0:
        tx, ty = rot(x, y, 22 * s, 1 * s, a)
        p.circle(tx, ty, 16 * s, outline=fade(WHITE, hl_toes, bg), width=max(3, 1.0 * s))


def boot_print(p, x, y, s, ang, k=1.0, bg=MUD):
    a = math.radians(ang)
    L = 80 * s
    pts = []
    for i in range(28):
        th = 2 * math.pi * i / 28
        lx = L / 2 * math.cos(th)
        w = (13 + 4 * (lx / (L / 2))) * s
        pts.append(rot(x, y, lx, w * math.sin(th), a))
    p.poly(pts, fill=fade(PRINT, k, bg))
    p.line(pts + [pts[0]], fill=fade(MID, k, bg), width=2.4 * s)
    for j in range(-3, 4):
        a0 = rot(x, y, j * 9 * s, -10 * s, a)
        a1 = rot(x, y, j * 9 * s, 10 * s, a)
        p.line([a0, a1], fill=fade(DARK_SLATE, k, bg), width=2 * s, round_caps=False)


def arrow(p, x0, y0, x1, y1, col, w=6, head=18):
    p.line([(x0, y0), (x1, y1)], fill=col, width=w)
    a = math.atan2(y1 - y0, x1 - x0)
    p.poly([(x1 + head * 0.4 * math.cos(a), y1 + head * 0.4 * math.sin(a)),
            (x1 - head * math.cos(a - 0.5), y1 - head * math.sin(a - 0.5)),
            (x1 - head * math.cos(a + 0.5), y1 - head * math.sin(a + 0.5))], fill=col)


def flames(p, hx, hy, r, t, k=1.0, bg=BG, f=1):
    """The Curupira's hair: flickering red flame tongues around the back/top of the head."""
    if k <= 0:
        return
    p.circle(hx - f * r * 0.2, hy - r * 0.4, r * 2.1, fill=mix(bg, RED, 0.10 * k))
    p.circle(hx - f * r * 0.2, hy - r * 0.4, r * 1.55, fill=mix(bg, RED, 0.16 * k))
    for i in range(7):
        ang = math.radians(-160 + i * 26) if f == 1 else math.radians(-20 - i * 26)
        base = (hx + r * 0.85 * math.cos(ang), hy + r * 0.85 * math.sin(ang))
        ln = r * (0.9 + 0.45 * math.sin(t * 9 + i * 1.7) + 0.25 * math.sin(t * 15 + i)) * (0.4 + 0.6 * k)
        tip_a = ang - f * 0.5 + 0.18 * math.sin(t * 7 + i)
        tip = (base[0] + ln * math.cos(tip_a) - f * r * 0.25, base[1] + ln * math.sin(tip_a) - r * 0.25)
        perp = (math.cos(ang + math.pi / 2) * r * 0.34, math.sin(ang + math.pi / 2) * r * 0.34)
        col = mix(bg, HOT if i % 3 == 0 else RED, k)
        p.poly([(base[0] - perp[0], base[1] - perp[1]), tip, (base[0] + perp[0], base[1] + perp[1])], fill=col)


def curupira(p, x, fy, s=1.0, facing=1, phase=0.0, moving=0.0, hair=1.0, t=0.0, col=CUR, bg=BG, eye=True,
             body_k=1.0):
    """Side view: small, big round head, RED flame hair, feet turned BACKWARDS."""
    f = facing
    c = mix(bg, col, body_k)
    far = mix(bg, col, 0.6 * body_k)
    hip = (x, fy - 44 * s)
    A = 11 * s * moving
    for k, cc in ((0, far), (1, c)):
        ph = phase + (math.pi if k == 0 else 0)
        ax = x + f * A * math.sin(ph)
        lift = max(0.0, math.cos(ph)) * 5 * s * moving
        knee = ((hip[0] + ax) / 2 - f * 3 * s, (hip[1] + fy) / 2 - lift * 0.5)
        p.limb([hip, knee, (ax, fy - 5 * s - lift)], 8 * s, cc)
        # the foot points BACKWARDS (toes behind the walker)
        p.limb([(ax + f * 3 * s, fy - 4 * s - lift), (ax - f * 13 * s, fy - 3 * s - lift)], 6.5 * s, cc)
    p.rect(x - 11 * s, fy - 92 * s, x + 11 * s, fy - 40 * s, r=9 * s, fill=c)
    hx, hy = x + f * 3 * s, fy - 110 * s
    flames(p, hx, hy, 17 * s, t, hair * body_k, bg, f)
    p.circle(hx, hy, 17 * s, fill=c)
    if eye:
        p.ellipse(hx + f * 8 * s, hy - 2 * s, 3.2 * s, 4.2 * s, fill=mix(bg, (232, 236, 220), body_k))
    sw = math.sin(phase) * 0.5 * moving
    sh = (x + f * 1 * s, fy - 84 * s)
    el = (sh[0] + f * (4 + 10 * sw) * s, sh[1] + 20 * s)
    hd = (el[0] + f * (5 + 10 * sw) * s, el[1] + 20 * s)
    p.limb([sh, el, hd], 10 * s, bg)
    p.limb([sh, el, hd], 6.5 * s, c)
    return (hx, hy)


def straw_hat(p, x, y, r, col=MID):
    p.ellipse(x, y - r * 0.55, r * 1.65, r * 0.22, fill=col)
    sx, sy = p.P(x, y - r * 0.55)
    rr = p.L(r * 0.78)
    p.d.chord((sx - rr, sy - rr * 0.9, sx + rr, sy + rr * 0.9), 180, 360, fill=col)


def hunter(p, x, fy, s=1.0, phase=0.0, facing=1, moving=1.0, kind=1, aim=0.0, light=False, gun=True,
           col=WHITE, far=MID, bg=BG, run=False, talk=0.0, t=0.0, look=None):
    """B3 human (blank head) with walk cycle. kind: 1 hat, 2 bare-headed, 3 backpack (survivor).
    Returns the flashlight hand position."""
    f = facing
    A = (28 if run else 16) * s * moving
    by = -abs(math.sin(phase)) * 3 * s * moving
    hip = (x, fy - 66 * s + by)
    if kind == 3:
        p.rect(x - f * 30 * s, fy - 126 * s + by, x - f * 8 * s, fy - 74 * s + by, r=8 * s, fill=SLATE)
    if gun and aim < 0.5:      # slung across the back
        p.line([(x - f * 22 * s, fy - 70 * s + by), (x + f * 12 * s, fy - 136 * s + by)], fill=DARK_SLATE,
               width=6 * s)
    for k, (c, wd) in enumerate(((far, 13 * s), (col, 13.5 * s))):
        ph = phase + (math.pi if k == 0 else 0)
        fx = x + f * A * math.sin(ph)
        lift = max(0.0, math.cos(ph)) * 6 * s * moving
        knee = ((hip[0] + fx) / 2 + f * 5 * s, (hip[1] + fy) / 2 - lift * 0.5)
        p.limb([hip, knee, (fx, fy - 6 * s - lift)], wd, c)
    p.rect(x - 14 * s, fy - 132 * s + by, x + 14 * s, fy - 62 * s + by, r=12 * s, fill=col)
    lf = f if look is None else look
    hx, hy = x + (f * 4 * s if run else 0), fy - 160 * s + by + talk * 2 * s * math.sin(t * 20)
    p.circle(hx, hy, 18.5 * s, fill=col)
    if kind == 1:
        straw_hat(p, hx, hy, 18.5 * s)
    if talk > 0:
        for j in (1, 2):
            p.arc(hx + lf * 22 * s, hy + 4 * s, (8 + 8 * j) * s, -40 if lf == 1 else 140, 40 if lf == 1 else 220,
                  fill=fade(MID, talk * (0.8 - 0.25 * j)), width=2.4 * s)
    sh = (x + f * 1 * s, fy - 118 * s + by)
    if aim > 0.5:
        hd = (x + f * 34 * s, fy - 122 * s + by)
        p.line([(x - f * 6 * s, fy - 118 * s + by), (x + f * 86 * s, fy - 128 * s + by)], fill=SLATE, width=7 * s)
        el = (x + f * 18 * s, fy - 104 * s + by)
    else:
        sw = math.sin(phase + math.pi) * (0.9 if run else 0.4) * moving
        if light:
            el = (sh[0] + f * 16 * s, sh[1] + 18 * s)
            hd = (sh[0] + f * 32 * s, sh[1] + 22 * s)
        else:
            el = (sh[0] + f * (6 + 14 * sw) * s, sh[1] + 26 * s)
            hd = (el[0] + f * (8 + 18 * sw) * s, el[1] + (22 - 10 * abs(sw)) * s)
    p.limb([sh, el, hd], 15.5 * s, bg)
    p.limb([sh, el, hd], 10.5 * s, col)
    if light:
        p.rect(hd[0] - 4 * s, hd[1] - 6 * s, hd[0] + f * 16 * s, hd[1] + 6 * s, r=3 * s, fill=MID)
        return (hd[0] + f * 16 * s, hd[1])
    return hd


def deer(p, x, gy, s=1.0, facing=1, lying=False, pregnant=False, col=MID, bg=BG, fawn=0.0):
    f = facing
    if not lying:
        by = gy - 62 * s
        for dx in (-28, -18, 22, 32):
            p.limb([(x + f * dx * s, by + 8 * s), (x + f * (dx + 2) * s, gy - 2 * s)], 5 * s,
                   col if dx in (-28, 22) else mix(bg, col, 0.6))
        p.ellipse(x, by, 40 * s, (22 if pregnant else 17) * s, fill=col)
        p.limb([(x + f * 30 * s, by - 6 * s), (x + f * 42 * s, by - 30 * s)], 12 * s, col)
        p.ellipse(x + f * 52 * s, by - 32 * s, 14 * s, 8 * s, fill=col)
        p.ellipse(x + f * 40 * s, by - 44 * s, 3.5 * s, 8 * s, fill=col)
        p.ellipse(x + f * 34 * s, by - 42 * s, 3.5 * s, 8 * s, fill=mix(bg, col, 0.6))
        p.circle(x - f * 40 * s, by - 6 * s, 5 * s, fill=col)
    else:
        by = gy - 18 * s
        p.ellipse(x, by, 42 * s, (19 if pregnant else 15) * s, fill=col)
        p.limb([(x + f * 34 * s, by - 2 * s), (x + f * 58 * s, gy - 8 * s)], 10 * s, col)
        p.ellipse(x + f * 68 * s, gy - 9 * s, 13 * s, 7 * s, fill=col)
        for dx in (-26, 18):
            p.limb([(x + f * dx * s, by + 10 * s), (x + f * (dx + 20) * s, gy - 2 * s)], 5 * s, col)
        if fawn > 0:
            c = fade(DARK_SLATE, fawn, col)
            for i in range(0, 360, 30):
                p.arc(x - f * 4 * s, by + 1 * s, 11 * s, i, i + 15, fill=c, width=2.4 * s)
            p.circle(x + f * 10 * s, by - 3 * s, 4 * s, outline=c, width=2 * s)


def forest(p, t, off=0.0, gy=1250, top=(6, 8, 11), hz=(16, 20, 26), near=True, seed=3, far_col=TREE_FAR,
           mid_col=TREE_MID):
    sky(p, -300, gy, top, hz, 28)
    for i in range(-2, 14):
        bx = i * 110 - (off * 0.25 % 110)
        r2 = random.Random(int((i + off * 0.25 // 110) * 7919 + seed) & 0xFFFF)
        tree(p, bx, gy + 2, r2.uniform(200, 320), far_col, r2.choice((0, 0, 1, 2)))
    p.rect(-300, gy - 40, W + 300, gy + 4, fill=far_col)
    for i in range(-2, 8):
        bx = i * 230 - (off * 0.6 % 230)
        r2 = random.Random(int((i + off * 0.6 // 230) * 104729 + seed) & 0xFFFF)
        tree(p, bx + r2.uniform(-40, 40), gy + 6, r2.uniform(330, 520), mid_col, r2.choice((0, 0, 1)))
    p.rect(-300, gy, W + 300, H + 300, fill=(11, 13, 16))


def foreground(p, t, off=0.0, gy=1250, wind=1.0):
    p.rect(-300, gy + 70, W + 300, H + 300, fill=GRASS_FG)
    for i in range(-2, 34):
        bx = i * 36 - (off * 1.3 % 36)
        r2 = random.Random(int((i + off * 1.3 // 36) * 15485863) & 0xFFFF)
        h = r2.uniform(22, 60)
        sw = math.sin(t * 1.9 + bx * 0.02) * 5 * wind
        p.line([(bx, gy + 80), (bx + sw, gy + 80 - h)], fill=(14, 17, 21), width=4)


def rings(p, t, sources, col=WHITE, speed=240, life=1.6, width=3.4):
    """Whistle visualised: arcs expanding from sources [(x, y, t_start, ang_center)]."""
    for (x, y, t0, ac) in sources:
        if t < t0:
            continue
        for k in range(3):
            u = ((t - t0) / life + k / 3) % 1.0
            if (t - t0) < k * life / 3:
                continue
            r = 20 + u * speed
            p.arc(x, y, r, ac - 50, ac + 50, fill=fade(col, (1 - u) * 0.9), width=width)


def tape_hud(p, t, label, t0=0.0):
    draw_chrome(p, label)
    x = SAFE_R - 10
    y = SAFE_T + 34
    if int(t * 1.25) % 2 == 0:
        p.poly([(x - 92, y - 13), (x - 92, y + 13), (x - 70, y)], fill=MID)
    p.text("PLAY", x, y, 22, 800, MID, "rm")


# ----------------------------------------------------------------------------- A01 hook
def a01_tracks(img, t):
    p = Pen(img)
    fx = {}
    k = seg(t, 1.0, 1.5)
    draw_chrome(p, "REGISTRO DE OCORRÊNCIA", k)
    kt = seg(t, 1.05, 1.6)
    p.text("ARQUIVO 002", CX, 420, 112, 800, fade(WHITE, kt), spacing=3)
    p.text("REGISTRO DE OCORRÊNCIA", CX, 512, 36, 700, fade(MID, seg(t, 1.35, 1.85)), spacing=4)
    rule = seg(t, 1.6, 2.3, ease_out)
    if rule > 0:
        p.line([(CX - 190, 562), (CX - 190 + 380 * rule, 562)], fill=RED, width=4, round_caps=False)
    kp = seg(t, 1.3, 1.8) * (1 - seg(t, 7.3, 7.7))
    if kp > 0.01:
        x0, y0, x1, y1 = 150, 640, 930, 1300
        p.rect(x0, y0, x1, y1, r=26, fill=fade(MUD, kp), outline=fade(DARK_SLATE, kp), width=3)
        rng = random.Random(2)
        for _ in range(70):
            p.circle(rng.uniform(x0 + 20, x1 - 20), rng.uniform(y0 + 20, y1 - 20), rng.uniform(1.5, 3.5),
                     fill=fade((32, 34, 38), kp))
        # trail from bottom-left to the top-right "exit"; toes point to the exit
        ang = math.degrees(math.atan2(-520, 560))
        n = 7
        for i in range(n):
            ti = 1.4 + i * 0.3
            kk = seg(t, ti, ti + 0.12) * kp
            if kk <= 0:
                continue
            u = i / (n - 1)
            cx_, cy_ = lerp(270, 760, u), lerp(1200, 760, u)
            side = -1 if i % 2 else 1
            ox, oy = rot(0, 0, 0, side * 22, math.radians(ang))
            hl = seg(t, 5.64 + i * 0.08, 5.9 + i * 0.08) * kp
            footprint(p, cx_ + ox, cy_ + oy, 1.25, ang, kk, MUD, hl_heel=hl)
        ke = seg(t, 3.48, 3.75) * kp
        if ke > 0:
            dimk = 1 - 0.6 * seg(t, 5.64, 6.0)
            arrow(p, 790, 760, 880, 690, fade(WHITE, ke * dimk, MUD), 6, 22)
            p.text("SAÍDA", 850, 650, 30, 800, fade(WHITE, ke * dimk, MUD), spacing=3)
        # "não siga": red ring + slash over the trail
        kr = seg(t, 4.48, 4.8, ease_out) * kp * (1 - seg(t, 5.5, 5.9))
        if kr > 0:
            p.arc(CX, 975, 230, -90, -90 + 360 * kr, fill=RED, width=14)
            if kr > 0.6:
                kk = seg(kr, 0.6, 1.0)
                p.line([(CX - 160, 815), (CX - 160 + 320 * kk, 815 + 320 * kk)], fill=RED, width=14)
        # "estão indo para dentro": the real direction
        kd = seg(t, 6.0, 6.5, ease_out) * kp
        if kd > 0:
            arrow(p, 700, 900, lerp(700, 330, kd), lerp(900, 1150, kd), fade(RED, kd, MUD), 9, 30)
            p.text("DENTRO", 300, 1220, 34, 800, fade(RED, kd, MUD), spacing=4)
    if 4.48 <= t < 4.7:
        fx["glitch"] = 0.4
    # "Esta é a história do Curupira": the case file
    kf = seg(t, 7.6, 8.05)
    if kf > 0:
        rise = 30 * (1 - ease_out(seg(t, 7.6, 8.2)))
        y0 = 800 + rise
        p.rect(292, y0 - 34, 470, y0 + 10, r=12, fill=fade(SLATE, kf))
        p.rect(292, y0, 724, y0 + 330, r=18, fill=fade(SLATE, kf))
        p.rect(306, y0 + 26, 738, y0 + 350, r=18, fill=fade(PAPER, kf))
        p.line([(330, y0 + 70), (520, y0 + 70)], fill=fade(MID, kf), width=4, round_caps=False)
        p.line([(330, y0 + 98), (460, y0 + 98)], fill=fade(MID, kf), width=4, round_caps=False)
        p.text("CASO Nº 002", 330, y0 + 140, 26, 800, fade(SLATE, kf), "lm", spacing=2)
        p.rect(330, y0 + 180, 714, y0 + 262, r=10, fill=fade(DARK_SLATE, kf))
        name = "CURUPIRA"
        n = int(round(len(name) * seg(t, 9.24, 9.9, lambda u: u)))
        if n:
            p.text(name[:n], 350, y0 + 222, 52, 800, WHITE, "lm", spacing=3)
        ks = seg(t, 10.2, 10.28)
        if ks > 0:
            stamp(img, 640, y0 + 318, "NÃO RESOLVIDO", ks)
    if t < 1.45:
        y = int(SH * seg(t, 1.0, 1.45))
        ImageDraw.Draw(img).rectangle((0, y, SW, SH), fill=BG)
        ImageDraw.Draw(img).rectangle((0, y - 4 * SS, SW, y), fill=MID)
    if t > 10.66:
        fx["glitch"] = 0.7
    return fx


# ----------------------------------------------------------------------------- A02 Anchieta, 1560
QUOTE = ["“HÁ CERTOS DEMÔNIOS, A QUE", "OS BRASIS CHAMAM CORUPIRA,", "QUE ACOMETEM AOS ÍNDIOS", "MUITAS VEZES NO MATO...”"]


def a02_letter(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.05, seg(t, 10.8, 22.0)), cam_cy=950)
    fx = dict(OLD)
    k = seg(t, 10.8, 11.2)
    # rewinding year counter (2026 -> 1560) on "Em mil quinhentos e sessenta"
    u = seg(t, 11.0, 12.1, lambda q: 1 - (1 - q) ** 3)
    year = int(round(lerp(2026, 1560, u)))
    p.text(str(year), CX, 470, 96, 800, fade(WHITE, k), spacing=4)
    if t < 12.1:
        cr = fade(MID, k * (1 if int(t * 6) % 2 else 0.4))
        for dx in (0, 26):
            p.poly([(CX - 26 + dx, 560), (CX + dx, 545), (CX + dx, 575)], fill=cr)
        fx["tape"] = 0.6
    else:
        p.text("CARTA DE SÃO VICENTE", CX, 560, 26, 700, fade(MID, seg(t, 12.1, 12.5)), spacing=4)
    x0, y0, x1, y1 = 170, 620, 910, 1340
    kp = seg(t, 11.6, 12.2)
    if kp > 0:
        p.rect(x0, y0, x1, y1, r=14, fill=fade(PAPER, kp))
        p.rect(x0 + 18, y0 + 18, x1 - 18, y1 - 18, r=8, outline=fade((176, 184, 192), kp), width=2)
        # handwriting lines (drawn progressively while the narrator speaks)
        rng = random.Random(7)
        for i in range(8):
            yy = y0 + 70 + i * 34
            if yy > y0 + 300:
                break
            kl = seg(t, 12.6 + i * 0.35, 13.1 + i * 0.35, lambda q: q)
            if kl <= 0:
                continue
            xs = x0 + 60
            xe = xs + (x1 - x0 - 120) * kl * rng.uniform(0.75, 1.0)
            pts = [(xx, yy + 4 * math.sin(xx * 0.11 + i)) for xx in range(int(xs), int(xe), 6)]
            if len(pts) > 1:
                p.line(pts, fill=fade(INK, kp, PAPER), width=3)
        # signature on "padre José de Anchieta"
        ks = seg(t, 13.08, 13.5)
        if ks > 0:
            p.line([(x1 - 330, y1 - 110), (x1 - 80, y1 - 110)], fill=fade(INK, ks, PAPER), width=2)
            p.text("PE. JOSÉ DE ANCHIETA", x1 - 205, y1 - 80, 22, 800, fade(INK, ks, PAPER), spacing=2)
            p.line([(x1 - 360, y1 - 96), (x1 - 360, y1 - 64)], fill=fade(INK, ks, PAPER), width=3)
            p.line([(x1 - 372, y1 - 86), (x1 - 348, y1 - 86)], fill=fade(INK, ks, PAPER), width=3)
        # the quoted passage, typed in on "atacava quem entrava na mata"
        kq = seg(t, 16.3, 16.6)
        if kq > 0:
            qy = y0 + 380
            p.rect(x0 + 40, qy - 40, x1 - 40, qy + 200, r=10, fill=fade((226, 230, 234), kq, PAPER),
                   outline=fade(SLATE, kq, PAPER), width=2)
            total = sum(len(s) for s in QUOTE)
            nchar = int(total * seg(t, 16.5, 18.6, lambda q: q))
            for i, line in enumerate(QUOTE):
                vis = line[:max(0, min(len(line), nchar))]
                nchar -= len(line)
                if vis:
                    p.text(vis, x0 + 64, qy + i * 46, 30, 800, fade(DARK_SLATE, kq, PAPER), "lm")
            # "Curupira": highlight the word in the 1560 spelling
            kc = seg(t, 20.6, 20.9, ease_out)
            if kc > 0:
                f30 = font(30, 800, ss=1)
                pre = f30.getlength("OS BRASIS CHAMAM ")
                wd = f30.getlength("CORUPIRA")
                xs = x0 + 64 + pre
                p.line([(xs, qy + 46 + 22), (xs + wd * kc, qy + 46 + 22)], fill=RED, width=5, round_caps=False)
        kh = seg(t, 19.04, 19.4)
        if kh > 0:
            p.text("ANCHIETA, 1560", x0 + 40, y1 + 40, 22, 700, fade(DIM, kh), "lm", spacing=3)
    tape_hud(Pen(img), t, "REGISTRO HISTÓRICO  ·  1560")
    if 20.6 <= t < 20.75:
        fx["glitch"] = 0.3
    return fx


# ----------------------------------------------------------------------------- A03 identification
def a03_sheet(img, t):
    p = Pen(img)
    fx = {}
    gy = 1300
    # height chart (police line-up)
    for i, (lab, h) in enumerate((("0,5 M", 0.5), ("1,0 M", 1.0), ("1,5 M", 1.5), ("2,0 M", 2.0))):
        yy = gy - h * 330
        p.line([(140, yy), (940, yy)], fill=(26, 31, 38), width=3, round_caps=False)
        p.text(lab, 150, yy - 18, 18, 700, DIM, "lm")
    p.line([(140, gy), (940, gy)], fill=SLATE, width=4, round_caps=False)
    # comparison: an adult outline (dim) at the left on "Pequeno"
    kc = seg(t, 22.4, 22.8)
    if kc > 0:
        s = 1.75 * 330 / 175
        c = fade((40, 46, 54), kc)
        p.circle(330, gy - 160 * s / 1.0 * 0.333 * 3 / 3, 1, fill=c)
        hs = 330 * 1.75 / 175
        p.rect(330 - 15 * hs, gy - 132 * hs, 330 + 15 * hs, gy - 62 * hs, r=12 * hs, fill=c)
        p.circle(330, gy - 160 * hs, 18.5 * hs, fill=c)
        p.limb([(330, gy - 66 * hs), (325, gy - 6 * hs)], 13 * hs, c)
        p.limb([(330, gy - 66 * hs), (338, gy - 6 * hs)], 13 * hs, c)
        p.text("ADULTO", 330, gy + 30, 20, 700, fade(DIM, kc), spacing=3)
    # the Curupira: about 1,10 m, facing right; hair ignites on "vermelhos como fogo"
    s = 1.1 * 330 / 128
    hair = seg(t, 23.92, 24.5) + 0.0
    curupira(p, 640, gy, s, 1, 0, 0, hair, t)
    p.text("1,10 M", 760, gy + 30, 20, 700, MID, spacing=3)
    # feet turned backwards: arrows (face -> right, toes <- left)
    ka = seg(t, 26.32, 26.7)
    if ka > 0:
        arrow(p, 690, gy - 300, lerp(690, 860, ka), gy - 300, fade(WHITE, ka), 6, 22)
        p.text("ROSTO", 790, gy - 340, 22, 800, fade(WHITE, ka), spacing=3)
        kb = seg(t, 26.64, 27.1)
        arrow(p, 640, gy + 74, lerp(640, 450, kb), gy + 74, fade(RED, kb), 7, 24)
        p.text("PÉS", 400, gy + 74, 26, 800, fade(RED, kb), "rm", spacing=3)
        p.circle(615, gy - 6, 46, outline=fade(RED, kb), width=4)
    kt = seg(t, 22.0, 22.3)
    p.rect(SAFE_L + 20, 560, SAFE_R - 20, 640, r=10, fill=fade((24, 10, 12), kt), outline=fade(RED, kt), width=3)
    p.text("IDENTIFICAÇÃO:  CURUPIRA", CX, 600, 34, 800, fade(WHITE, kt), spacing=2)
    draw_chrome(p, "FICHA  ·  ENTIDADE DA MATA")
    if 23.92 <= t < 24.1:
        fx["glitch"] = 0.35
    return fx


def a03_trail(img, t):
    """Top-down: the creature walks UP leaving prints whose toes point DOWN; a hunter follows the toes."""
    p = Pen(img)
    fx = {}
    x0, y0, x1, y1 = 90, 560, 990, 1400
    p.rect(x0, y0, x1, y1, r=24, fill=MUD)
    rng = random.Random(4)
    for _ in range(60):
        p.circle(rng.uniform(x0 + 20, x1 - 20), rng.uniform(y0 + 20, y1 - 20), rng.uniform(1.5, 3.5),
                 fill=(31, 33, 37))
    for (cx_, cy_, r) in ((170, 640, 90), (930, 700, 110), (150, 1260, 100), (940, 1320, 80), (860, 980, 60)):
        p.circle(cx_, cy_, r, fill=TREE_MID)
        p.circle(cx_ - r * 0.3, cy_ - r * 0.25, r * 0.55, fill=(33, 41, 50))
    # creature path: from y 1150 up to 650 between 27.6 and 29.4
    u = seg(t, 27.7, 29.4, lambda q: q)
    cy_c = lerp(1160, 640, u)
    n = 9
    for i in range(n):
        yy = lerp(1160, 640, i / (n - 1))
        if yy < cy_c + 10:
            continue
        side = -1 if i % 2 else 1
        footprint(p, 540 + side * 24, yy, 1.5, 90, 1.0, MUD)
    kc = 1 - seg(t, 29.4, 29.9)
    if kc > 0:
        p.circle(540, cy_c, 30, fill=mix(MUD, RED, 0.25 * kc))
        flames(p, 540, cy_c, 14, t, kc, MUD, 1)
        p.circle(540, cy_c, 14, fill=fade(CUR, kc, MUD))
    kr = seg(t, 28.2, 28.6)
    if kr > 0:
        p.text("RASTRO", 640, 1180, 24, 800, fade(MID, kr, MUD), "lm", spacing=4)
    # hunter (top view) follows the toes: walks DOWN, away from the creature
    kh = seg(t, 29.0, 29.4)
    if kh > 0:
        hy = lerp(760, 1260, seg(t, 29.4, 32.3, lambda q: q))
        bob = math.sin(t * 9) * 3
        cone(img, p, (540, hy + 20), 90, 220, 40, kh * 0.8)
        p.ellipse(540, hy, 30, 16, fill=fade(WHITE, kh, MUD))
        p.circle(540 + bob * 0.2, hy, 14, fill=fade(MID, kh, MUD))
        straw_hat_top = None
        kw = seg(t, 30.52, 30.9)
        if kw > 0:
            arrow(p, 620, hy - 20, 620, hy + 90, fade(RED, kw, MUD), 6, 20)
            p.text("DIREÇÃO ERRADA", 660, hy + 40, 26, 800, fade(RED, kw, MUD), "lm", spacing=2)
    draw_chrome(p, "MAPA  ·  VISTA DE CIMA")
    return fx


# ----------------------------------------------------------------------------- A04 the law of the forest
def a04_hunt(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.06, seg(t, 32.4, 37.8)), cam_cy=1100)
    fx = {}
    gy = 1250
    forest(p, t, 0, gy, top=(5, 7, 10), hz=(14, 18, 24))
    moon(p, 820, 520, 26, (196, 204, 212), (6, 8, 11))
    # the guardian among the trees on "protege a floresta"
    kg = seg(t, 32.9, 33.4) * (1 - seg(t, 34.3, 34.9))
    if kg > 0:
        curupira(p, 600, gy + 10, 1.45, -1, 0, 0, kg, t, bg=(11, 13, 16), body_k=kg * 0.9)
    # hunter aims at a deer on "Quem caça por prazer"
    kh = seg(t, 34.6, 35.0)
    if kh > 0:
        aim = 1.0 if t >= 35.0 else 0.0
        hunter(p, 200, gy + 40, 1.5, 0, 1, 0, kind=1, aim=aim, col=fade(WHITE, kh), far=fade(MID, kh))
        shot = t >= 35.56
        deer(p, 800, gy + 40, 1.6, -1, lying=shot, col=fade(MID, kh))
        if 35.56 <= t < 35.7:
            p.circle(200 + 86 * 1.5 + 16, gy + 40 - 128 * 1.5, 28, fill=WHITE)
            fx["shake"] = (4, 0)
            fx["glitch"] = 0.4
    # "mata mais do que precisa": a tally of kills
    for i, ti in enumerate((36.48, 36.9, 37.3)):
        kk = seg(t, ti, ti + 0.15)
        if kk > 0:
            xx = 330 + i * 200
            deer(p, xx, 720, 1.0, -1, col=fade(MID, kk * 0.8), lying=True)
            p.line([(xx - 50, 640), (xx + 80, 740)], fill=fade(RED, kk), width=7)
    foreground(p, t, 0, gy)
    draw_chrome(Pen(img), "REGISTRO  ·  A LEI DA MATA")
    return fx


def a04_circles(img, t):
    fx = {}
    if t < 39.9:
        p = Pen(img, cam_s=1.08, cam_cy=1100)
        gy = 1250
        forest(p, t, 0, gy, top=(5, 7, 10), hz=(14, 18, 24))
        look = 1 if int((t - 38.3) * 2.2) % 2 == 0 or t < 38.3 else -1
        hunter(p, 520, gy + 40, 1.8, 0, look, 0, kind=1)
        srcs = [(110, 820, 38.3, 0), (980, 760, 38.55, 180), (300, 1180, 38.8, -30), (820, 1160, 39.0, 210),
                (560, 660, 38.95, 90)]
        rings(p, t, srcs)
        foreground(p, t, 0, gy)
        draw_chrome(Pen(img), "REGISTRO  ·  A LEI DA MATA")
        if 38.96 <= t < 39.1:
            fx["glitch"] = 0.3
        return fx
    # top-down: walking in circles around the same tree, then the signal is lost
    p = Pen(img)
    x0, y0, x1, y1 = 90, 560, 990, 1400
    p.rect(x0, y0, x1, y1, r=24, fill=MUD)
    for (cx_, cy_, r) in ((200, 680, 90), (900, 660, 110), (170, 1280, 100), (930, 1300, 90)):
        p.circle(cx_, cy_, r, fill=TREE_MID)
    cx_, cy_ = 540, 980
    p.circle(cx_, cy_, 70, fill=TREE_MID)
    p.circle(cx_ - 20, cy_ - 18, 38, fill=(33, 41, 50))
    tt = t - 39.9
    lost = seg(t, 42.24, 43.4)
    ang_now = tt * 2.6
    # trail of the circles walked so far (dotted spiral that keeps overlapping)
    n = int(ang_now / 0.12)
    for i in range(n):
        a = i * 0.12
        r = 210 + 18 * math.sin(a * 0.9)
        p.circle(cx_ + r * math.cos(a), cy_ + r * math.sin(a) * 0.82, 4, fill=mix(MUD, MID, 0.55))
    r = 210 + 18 * math.sin(ang_now * 0.9)
    hx, hy = cx_ + r * math.cos(ang_now), cy_ + r * math.sin(ang_now) * 0.82
    kh = 1 - lost
    if kh > 0:
        p.ellipse(hx, hy, 26, 14, fill=fade(WHITE, kh, MUD))
        p.circle(hx, hy, 12, fill=fade(MID, kh, MUD))
    laps = int(ang_now / (2 * math.pi))
    p.text("VOLTAS: %d" % laps, x1 - 40, y0 + 50, 26, 800, MID, "rm", spacing=2)
    if t >= 43.52:
        k = seg(t, 43.52, 43.8)
        p.text("SINAL PERDIDO", CX, 1250, 34, 800, fade(RED, k, MUD), spacing=5)
    draw_chrome(p, "MAPA  ·  VISTA DE CIMA")
    if t < 40.1:
        fx["glitch"] = 0.5
    if lost > 0:
        fx["grain"] = lost
    return fx


# ----------------------------------------------------------------------------- A05 three hunters
def a05_enter(img, t):
    fx = {}
    if t < 45.35:
        p = Pen(img)
        k = seg(t, 44.6, 44.85) * (1 - seg(t, 45.15, 45.35))
        p.text("OCORRÊNCIA", CX, 860, 30, 800, fade(MID, k), spacing=8)
        p.text("INTERIOR DO PARÁ", CX, 930, 56, 800, fade(WHITE, k), spacing=3)
        p.text("04:40", CX, 1010, 34, 800, fade(RED, k), spacing=4)
        draw_chrome(p, "CAM 01  /  BEIRA DA MATA")
        return {"glitch": 0.5 if t < 44.8 else 0.0}
    cam_x = 120 * seg(t, 45.4, 55.4, lambda q: q)
    p = Pen(img, ox=-cam_x * 0.0)
    gy = 1250
    off = cam_x
    forest(p, t, off, gy, top=(8, 10, 14), hz=(26, 30, 38))
    walk_u = seg(t, 45.4, 51.6, lambda q: q)
    leave = seg(t, 51.6, 54.2, lambda q: q)
    xs = [lerp(-140, 420, walk_u) + 760 * leave, lerp(-350, 210, walk_u) + 760 * leave,
          lerp(-560, 0, walk_u) + 760 * leave]
    ph = (t - 45.4) * 6.0
    hands = []
    for i, (xx, kind) in enumerate(zip(xs, (1, 2, 3))):
        if -200 < xx < W + 200:
            hands.append((hunter(p, xx, gy + 40, 1.35, ph + i * 1.3, 1, 1.0, kind=kind, light=True), xx))
    for hd, xx in hands:
        cone(img, p, hd, 22, 460, 26, 0.9)
    # carried game: sacks on their backs (Mataram mais do que podiam carregar)
    ks = seg(t, 49.16, 49.5)
    if ks > 0:
        for xx in xs:
            if -200 < xx < W + 200:
                by = gy + 40 - 128 * 1.35
                p.ellipse(xx - 40, by + 20, 30 * ks, 38 * ks, fill=SLATE)
    kc = seg(t, 49.16, 49.4) * (1 - seg(t, 51.3, 51.7))
    if kc > 0:
        n = int(1 + 6 * seg(t, 49.3, 50.9, lambda q: q))
        p.text("ABATES", CX, 700, 26, 800, fade(MID, kc), spacing=6)
        p.text("%02d" % n, CX, 780, 96, 800, fade(RED, kc), spacing=4)
    # the pregnant doe left on the path
    kd = seg(t, 51.6, 52.2)
    if kd > 0:
        deer(p, lerp(860, 600, seg(t, 51.6, 53.0)), gy + 40, 1.8, -1, lying=True, pregnant=True,
             col=fade(MID, kd), fawn=seg(t, 53.0, 53.6))
    foreground(p, t, off, gy)
    draw_chrome(Pen(img), "CAM 01  /  BEIRA DA MATA  ·  04:40")
    if t < 45.6:
        fx["glitch"] = 0.5
    return fx


# ----------------------------------------------------------------------------- A06 the small prints
def a06_mud(img, t):
    p = Pen(img)
    fx = {}
    p.rect(-50, 380, W + 50, 1460, fill=MUD)
    rng = random.Random(9)
    for _ in range(160):
        p.circle(rng.uniform(0, W), rng.uniform(400, 1450), rng.uniform(1.5, 4), fill=(30, 32, 36))
    for _ in range(14):
        x = rng.uniform(0, W)
        p.line([(x, 1460), (x + rng.uniform(-20, 20), 1400)], fill=(16, 19, 22), width=4)
    # trail running up the frame; toes point UP (toward the exit)
    n = 8
    for i in range(n):
        yy = lerp(1330, 560, i / (n - 1))
        side = -1 if i % 2 else 1
        footprint(p, 500 + side * 34, yy, 2.0, -90, 1.0, MUD)
    # "parecia de criança": a boot print beside one of them
    kb = seg(t, 59.88, 60.2)
    if kb > 0:
        boot_print(p, 760, 960, 2.4, -90, kb, MUD)
        p.text("BOTA  ·  28 CM", 760, 1080, 24, 800, fade(WHITE, kb, MUD), spacing=2)
        p.text("PEGADA  ·  14 CM", 330, 1080, 24, 800, fade(WHITE, kb, MUD), spacing=2)
    ka = seg(t, 61.08, 61.5)
    if ka > 0:
        arrow(p, 640, 860, 640, lerp(860, 560, ka), fade(WHITE, ka, MUD), 6, 22)
        p.text("SAÍDA", 670, 560, 30, 800, fade(WHITE, ka, MUD), "lm", spacing=3)
    # the flashlight finds the trail
    v = seg(t, 56.6, 59.0)
    sx = 520 + 30 * math.sin(t * 1.3) + 60 * seg(t, 59.8, 60.2)
    sy = lerp(1300, 1000, v) if t < 61.0 else lerp(1000, 820, seg(t, 61.0, 62.6))
    r = 300 if t < 59.8 else lerp(300, 420, seg(t, 59.8, 60.2))
    spotlight(img, sx, sy, r, 0.12)
    draw_chrome(Pen(img), "CAM 02  /  LANTERNA  ·  TRILHA")
    return fx


# ----------------------------------------------------------------------------- A07 the marked tree
def a07_loop(img, t):
    fx = {}
    gy = 1250
    # world speed ramps up a little each pass; the marked tree comes back
    v = 260.0
    off = v * (t - 63.0)
    p = Pen(img)
    forest(p, t, off, gy, top=(5, 7, 10), hz=(14, 18, 24), seed=11)
    passes = [65.96, 67.92, 69.0]
    for i, tp in enumerate(passes):
        tx = CX + 120 + (tp - t) * 640
        if -200 < tx < W + 200:
            p.rect(tx - 34, gy - 520, tx + 34, gy + 40, fill=(36, 44, 54))
            p.circle(tx, gy - 560, 170, fill=(30, 37, 46))
            p.line([(tx - 20, gy - 250), (tx + 20, gy - 200)], fill=WHITE, width=7)
            p.line([(tx + 20, gy - 250), (tx - 20, gy - 200)], fill=WHITE, width=7)
    ph = (t - 63.0) * 6.0
    hands = []
    for i, (xx, kind) in enumerate(((660, 1), (450, 2), (240, 3))):
        hands.append(hunter(p, xx, gy + 40, 1.3, ph + i * 1.3, 1, 1.0, kind=kind, light=True))
    for hd in hands:
        cone(img, p, hd, 18, 380, 26, 0.8)
    kh = seg(t, 63.4, 63.7) * (1 - seg(t, 64.6, 65.0))
    if kh > 0:
        p.text("+1 HORA", CX, 700, 44, 800, fade(MID, kh), spacing=6)
    count = sum(1 for tp in passes if t >= tp)
    if count:
        p.text("MESMA ÁRVORE", CX, 680, 24, 800, MID, spacing=5)
        p.text("%d×" % count, CX, 760, 84, 800, RED if count > 1 else WHITE, spacing=2)
    foreground(p, t, off, gy)
    draw_chrome(Pen(img), "CAM 01  /  TRILHA  ·  05:41")
    for tp in passes[1:]:
        if tp <= t < tp + 0.2:
            fx["glitch"] = 0.5
    return fx


# ----------------------------------------------------------------------------- A08 dialogue
def a08_talk(img, t):
    fx = {}
    gy = 1300
    p = Pen(img, cam_s=lerp(1.0, 1.07, seg(t, 70.4, 80.6)), cam_cy=1050)
    forest(p, t, 300, gy, top=(4, 6, 9), hz=(12, 15, 20), seed=21)
    # footprints between them, lit by hunter 2's flashlight on "rastro"
    kf = seg(t, 74.5, 75.0)
    tr = (0.6 * math.sin(t * 37) if t > 76.2 else 0.0)
    talk1 = 1.0 if 70.84 <= t < 73.0 else 0.0
    talk2 = 1.0 if 73.64 <= t < 76.25 else 0.0
    turn = t >= 79.0
    h1 = hunter(p, 300 + tr, gy + 40, 1.7, 0, 1, 0, kind=1, light=True, talk=talk1, t=t,
                look=None)
    h2 = hunter(p, 780 - tr, gy + 40, 1.7, 0, -1, 0, kind=2, light=True, talk=talk2, t=t)
    cone(img, p, h1, 12 if not turn else -40, 330, 24, 0.7)
    cone(img, p, h2, 180 - lerp(0, 55, kf) if not turn else 220, 330, 24, 0.8)
    if kf > 0:
        for i in range(3):
            footprint(p, 450 + i * 90, gy + 34 + (i % 2) * 14, 1.5, -8, kf, (11, 13, 16), fill=(4, 5, 6),
                      rim=(90, 96, 104))
    # the whisper: eyes and a red glow in the dark between them
    ke = seg(t, 77.6, 77.9) * (1 - seg(t, 79.7, 80.1))
    if ke > 0:
        ex, ey = 545, 930
        p.circle(ex, ey - 20, 60, fill=mix((12, 15, 20), RED, 0.14 * ke))
        flames(p, ex, ey - 6, 16, t, 0.5 * ke, (12, 15, 20), -1)
        p.circle(ex, ey, 16, fill=mix((12, 15, 20), (20, 24, 28), ke))
        for dx in (-7, 7):
            p.ellipse(ex + dx, ey - 1, 3, 3.6, fill=mix((12, 15, 20), (232, 236, 220), ke))
    foreground(p, t, 300, gy)
    draw_chrome(Pen(img), "CAM 02  /  LANTERNA  ·  06:10")
    if 77.6 <= t < 77.75:
        fx["glitch"] = 0.35
    return fx


# ----------------------------------------------------------------------------- A09 the whistle
def a09_whistle(img, t):
    fx = {}
    gy = 1260
    p = Pen(img, cam_s=lerp(1.0, 1.1, seg(t, 80.6, 87.4)), cam_cy=1050)
    forest(p, t, 600, gy, top=(4, 6, 9), hz=(12, 15, 20), seed=31)
    spin = seg(t, 82.2, 87.4, lambda q: q)
    hands = []
    for i, (xx, kind, f0) in enumerate(((290, 1, -1), (540, 2, 1), (790, 3, 1))):
        fface = f0 if int((t + i * 0.37) * (0.8 + 2.2 * spin)) % 2 == 0 else -f0
        hands.append((hunter(p, xx, gy + 40, 1.4, 0, fface, 0, kind=kind, light=True), fface))
    for hd, ff in hands:
        cone(img, p, hd, 10 if ff == 1 else 170, 360, 26, 0.75)
    srcs = [(60, 800, 82.2, 0), (1020, 760, 82.5, 180), (200, 1200, 84.84, -30), (900, 1180, 85.0, 210),
            (540, 600, 85.2, 90), (60, 1050, 85.35, 10), (1020, 1000, 85.5, 170)]
    rings(p, t, srcs, width=4)
    foreground(p, t, 600, gy)
    draw_chrome(Pen(img), "CAM 02  /  LANTERNA  ·  06:12")
    if t > 84.84:
        fx["shake"] = (1.6 * math.sin(t * 50), 0)
    return fx


def a09_heel(img, t):
    p = Pen(img, cam_s=lerp(1.0, 1.06, seg(t, 87.4, 93.4)), cam_cy=960)
    fx = {}
    p.rect(-50, 380, W + 50, 1460, fill=MUD)
    rng = random.Random(12)
    for _ in range(140):
        p.circle(rng.uniform(0, W), rng.uniform(400, 1450), rng.uniform(1.5, 4), fill=(30, 32, 36))
    # one big print: toes DOWN (toward the camera / the exit); the heel is AHEAD (up, into the forest)
    footprint(p, CX, 960, 7.0, 90, 1.0, MUD)
    kn = seg(t, 92.75, 92.9)
    if kn > 0:
        footprint(p, CX + 90, 520, 4.0, 90, kn, MUD)
    # flashlight finds the print on "iluminou o chão"
    v = seg(t, 88.48, 89.5)
    sx = CX + lerp(-260, 0, v) + 10 * math.sin(t * 7)
    sy = lerp(1250, 960, v)
    r = lerp(200, 380, seg(t, 89.5, 90.2))
    if t > 92.8:
        sy = lerp(960, 700, seg(t, 92.8, 93.2))
    spotlight(img, sx, sy, r, 0.05)
    # annotations sit on top of the darkness
    q = Pen(img, cam_s=p.s, cam_cy=960)
    kh = seg(t, 90.2, 90.6)
    if kh > 0:
        q.circle(CX, 960 - 13 * 7.0, 80, outline=fade(RED, kh), width=6)
        q.text("CALCANHAR", CX - 120, 830, 26, 800, fade(RED, kh), "rm", spacing=3)
    ka = seg(t, 91.56, 92.0, ease_out)
    if ka > 0:
        arrow(q, CX + 250, 1180, CX + 250, lerp(1180, 720, ka), fade(RED, ka), 9, 30)
        q.text("PARA DENTRO", CX + 250, 680, 28, 800, fade(RED, ka), spacing=3)
        q.text("DEDOS", CX - 120, 1150, 26, 800, fade(MID, ka), "rm", spacing=3)
    # something at the edge of the light
    kg = seg(t, 92.95, 93.15)
    if kg > 0:
        flames(q, CX + 80, 420, 24, t, kg, BG, -1)
    draw_chrome(Pen(img), "CAM 02  /  LANTERNA  ·  CHÃO")
    if t > 93.1:
        fx["glitch"] = 0.9
    return fx


# ----------------------------------------------------------------------------- A10 the survivor
def a10_back(img, t):
    fx = {}
    gy = 1250
    p = Pen(img, cam_s=lerp(1.0, 1.05, seg(t, 94.4, 100.4)), cam_cy=1100)
    forest(p, t, 900, gy, top=(14, 17, 22), hz=(70, 76, 86), seed=41, far_col=(32, 37, 44), mid_col=(24, 29, 36))
    u = seg(t, 94.6, 100.2, lambda q: q)
    x = lerp(140, 640, u)
    ph = (t - 94.4) * 4.0
    drop = t >= 98.04
    hunter(p, x, gy + 40, 1.5, ph, 1, 0.8, kind=3, gun=not drop)
    if drop:
        k = seg(t, 98.04, 98.4, lambda q: q * q)
        gx = lerp(x_at(98.04), x_at(98.04) + 20, k)
        gy2 = lerp(gy - 90, gy + 34, k)
        ang = lerp(-0.9, 0.05, k)
        p.line([(gx - 50 * math.cos(ang), gy2 - 50 * math.sin(ang)), (gx + 50 * math.cos(ang), gy2 + 50 * math.sin(ang))],
               fill=SLATE, width=7)
    kd = seg(t, 96.36, 96.7) * (1 - seg(t, 97.8, 98.1))
    if kd > 0:
        p.text("+3 DIAS", CX, 700, 52, 800, fade(WHITE, kd, (14, 17, 22)), spacing=6)
    foreground(p, t, 900, gy, wind=0.6)
    draw_chrome(Pen(img), "CAM 01  /  BEIRA DA MATA  ·  AMANHECER")
    if t < 94.7:
        y = int(SH * seg(t, 94.4, 94.7))
        ImageDraw.Draw(img).rectangle((0, y, SW, SH), fill=BG)
        ImageDraw.Draw(img).rectangle((0, y - 4 * SS, SW, y), fill=MID)
        fx["glitch"] = 0.5
    return fx


def x_at(tt):
    return lerp(140, 640, seg(tt, 94.6, 100.2, lambda q: q))


def a10_interview(img, t):
    fx = {}
    p = Pen(img)
    x0, y0, x1, y1 = 84, 560, 996, 1400
    p.rect(x0, y0, x1, y1, r=16, fill=(16, 19, 24))
    # porch wall planks + window with the dark forest
    for i in range(12):
        xx = x0 + i * 80
        p.line([(xx, y0), (xx, y1)], fill=(22, 26, 32), width=3, round_caps=False)
    wx0, wy0, wx1, wy1 = 560, 640, 940, 960
    p.rect(wx0, wy0, wx1, wy1, r=8, fill=(8, 10, 13), outline=DARK_SLATE, width=8)
    for i in range(6):
        tx_ = wx0 + 45 + i * 60
        cy_ = wy0 + 150 + 30 * (i % 3)
        p.rect(tx_ - 6, cy_, tx_ + 6, wy1, fill=(20, 25, 31))
        p.circle(tx_, cy_, 42 - 6 * (i % 2), fill=(20, 25, 31))
    glow = 0.35 + 0.65 * seg(t, 101.04, 101.5) * (0.75 + 0.25 * math.sin(t * 6))
    p.circle(820, 900, 18, fill=mix((8, 10, 13), RED, 0.35 * glow))
    p.circle(820, 900, 7, fill=mix((8, 10, 13), HOT, glow))
    p.line([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], fill=DARK_SLATE, width=6, round_caps=False)
    # the survivor seated on a stool, facing right; rifle leaning nowhere: hands empty
    gy = 1330
    p.rect(250, gy - 72, 370, gy - 60, r=4, fill=SLATE)
    p.rect(260, gy - 60, 272, gy, fill=SLATE)
    p.rect(348, gy - 60, 360, gy, fill=SLATE)
    s = 1.35
    x = 310
    p.rect(x - 30 * s, gy - 160 * s, x - 8 * s, gy - 108 * s, r=8 * s, fill=SLATE)
    p.rect(x - 14 * s, gy - 162 * s, x + 14 * s, gy - 92 * s, r=12 * s, fill=WHITE)
    p.limb([(x, gy - 96 * s), (x + 42 * s, gy - 92 * s), (x + 46 * s, gy - 40 * s)], 13 * s, WHITE)
    p.limb([(x - 4, gy - 96 * s), (x + 36 * s, gy - 90 * s), (x + 40 * s, gy - 40 * s)], 13 * s, MID)
    p.circle(x + 2 * s, gy - 188 * s, 18.5 * s, fill=WHITE)
    p.limb([(x + 1 * s, gy - 146 * s), (x + 18 * s, gy - 118 * s), (x + 36 * s, gy - 104 * s)], 15.5 * s, (16, 19, 24))
    p.limb([(x + 1 * s, gy - 146 * s), (x + 18 * s, gy - 118 * s), (x + 36 * s, gy - 104 * s)], 10.5 * s, WHITE)
    tremble = 1.5 * math.sin(t * 31)
    p.circle(x + 2 * s + tremble * 0.3, gy - 188 * s, 1, fill=WHITE)
    # inset memory on "porque ele não tinha atirado na veada"
    ki = seg(t, 103.8, 104.2)
    if ki > 0:
        ix0, iy0, ix1, iy1 = 520, 1000, 960, 1330
        p.rect(ix0, iy0, ix1, iy1, r=12, fill=fade((10, 12, 15), ki), outline=fade(MID, ki), width=3)
        deer(p, 760, iy1 - 40, 1.0, -1, lying=True, pregnant=True, col=fade(MID, ki, (10, 12, 15)),
             bg=(10, 12, 15))
        hunter(p, 590, iy1 - 30, 0.95, 0, 1, 0, kind=3, col=fade(WHITE, ki, (10, 12, 15)),
               far=fade(MID, ki, (10, 12, 15)), bg=(10, 12, 15), gun=False)
        p.line([(590 + 32 * 0.95, iy1 - 30 - 96 * 0.95), (590 + 70, iy1 - 34)], fill=fade(SLATE, ki, (10, 12, 15)), width=6)
        kk = seg(t, 104.76, 105.2)
        if kk > 0:
            p.text("NÃO ATIROU", (ix0 + ix1) / 2, iy0 + 44, 26, 800, fade(WHITE, kk, (10, 12, 15)), spacing=4)
    cam_hud(p, x0, y0, x1, y1, "ENTREVISTA  ·  FITA 07", "00:%02d:%02d" % (14 + int(t - 100.4) // 60, (int(t - 100.4) + 31) % 60), t)
    draw_chrome(p, "DEPOIMENTO DO SOBREVIVENTE")
    fx.update(OLD)
    if 101.04 <= t < 101.18:
        fx["glitch"] = 0.3
    return fx


# ----------------------------------------------------------------------------- A11 missing / the offering
def a11_missing(img, t):
    p = Pen(img)
    fx = {}
    for i, (cx_, kind, ts) in enumerate(((330, 1, 108.9), (750, 2, 109.25))):
        k = seg(t, 106.5 + i * 0.25, 106.9 + i * 0.25)
        x0, y0, x1, y1 = cx_ - 190, 700, cx_ + 190, 1240
        p.rect(x0, y0, x1, y1, r=14, fill=fade(PAPER, k))
        p.rect(x0 + 30, y0 + 30, x1 - 30, y0 + 330, r=8, fill=fade((180, 188, 196), k, PAPER))
        hunter(p, cx_, y0 + 330, 1.45, 0, 1, 0, kind=kind, gun=False, col=fade(DARK_SLATE, k, PAPER),
               far=fade(SLATE, k, PAPER), bg=fade((180, 188, 196), k, PAPER))
        p.text("CAÇADOR %d" % (i + 1), cx_, y0 + 380, 30, 800, fade(DARK_SLATE, k, PAPER), spacing=3)
        p.line([(x0 + 40, y0 + 430), (x1 - 40, y0 + 430)], fill=fade(MID, k, PAPER), width=4)
        p.line([(x0 + 40, y0 + 462), (x1 - 100, y0 + 462)], fill=fade(MID, k, PAPER), width=4)
        ks = seg(t, ts, ts + 0.08)
        if ks > 0:
            stamp(img, cx_, y0 + 445, "DESAPARECIDO", ks)
    kb = seg(t, 109.0, 109.4)
    p.text("BUSCAS ENCERRADAS", CX, 1320, 28, 800, fade(MID, kb), spacing=5)
    draw_chrome(p, "ARQUIVO POLICIAL")
    return fx


def a11_offering(img, t):
    fx = {}
    gy = 1260
    p = Pen(img, cam_s=lerp(1.0, 1.12, seg(t, 110.2, 117.6)), cam_cy=1150)
    forest(p, t, 1400, gy, top=(4, 6, 9), hz=(12, 15, 20), seed=51)
    # a house light far away ("quem mora perto da mata")
    kl = seg(t, 111.36, 111.8)
    if kl > 0:
        p.rect(70, gy - 70, 200, gy, fill=(20, 24, 30))
        p.poly([(60, gy - 70), (135, gy - 120), (210, gy - 70)], fill=(20, 24, 30))
        p.rect(110, gy - 50, 150, gy - 20, fill=mix((20, 24, 30), (226, 210, 170), kl * 0.8))
    # stump with the fumo (rolled tobacco) and a thin thread of smoke
    sx_, sy_ = 560, gy + 20
    p.rect(sx_ - 90, sy_ - 90, sx_ + 90, sy_ + 10, r=12, fill=(40, 46, 54))
    p.ellipse(sx_, sy_ - 90, 90, 20, fill=(56, 63, 72))
    taken = t >= 117.15
    kf = seg(t, 113.08, 113.5)
    if kf > 0 and not taken:
        p.limb([(sx_ - 50, sy_ - 106), (sx_ + 50, sy_ - 106)], 24, fade(MID, kf))
        for i in range(4):
            p.line([(sx_ - 33 + i * 22, sy_ - 118), (sx_ - 33 + i * 22, sy_ - 94)], fill=fade(SLATE, kf), width=2.4)
        pts = [(sx_ + 48 + 12 * math.sin(t * 2 + j * 0.5) * (j / 14), sy_ - 116 - j * 18) for j in range(15)]
        p.line(pts, fill=fade((70, 78, 88), kf * 0.7), width=3)
    # the owner of the forest comes for it: backward prints walk up to the stump
    for i in range(5):
        ti = 115.64 + i * 0.28
        kk = seg(t, ti, ti + 0.1)
        if kk > 0:
            yy = gy + 150 - i * 0
            xx = lerp(980, 640, i / 4)
            footprint(p, xx, gy + 60 + (i % 2) * 22, 0.9, 0, kk, (11, 13, 16), fill=(4, 5, 6), rim=(80, 86, 94))
    kg = seg(t, 115.9, 116.4) * (1 - seg(t, 117.0, 117.4))
    if kg > 0:
        curupira(p, 790, gy + 40, 1.4, -1, 0, 0, kg, t, bg=(11, 13, 16), body_k=kg * 0.9)
    foreground(p, t, 1400, gy, wind=0.8)
    draw_chrome(Pen(img), "CAM 03  /  BEIRA DA TRILHA  ·  HOJE")
    if 117.1 <= t < 117.3:
        fx["glitch"] = 0.7
    return fx


def a12_end(img, t):
    p = Pen(img)
    k = seg(t, 117.8, 118.3)
    off = seg(t, 122.0, 122.5)
    if t >= 122.5:
        return {"blackout": True}
    p.text("ARQUIVO 002", CX, 860, 104, 800, fade(WHITE, k), spacing=3)
    kr = seg(t, 118.1, 118.7, ease_out)
    if kr > 0:
        p.line([(CX - 190, 932), (CX - 190 + 380 * kr, 932)], fill=RED, width=4, round_caps=False)
    p.text("ENCERRADO", CX, 1000, 44, 800, fade(MID, seg(t, 118.6, 119.0)), spacing=10)
    p.text("CASO NÃO RESOLVIDO", CX, 1080, 24, 700, fade(RED, seg(t, 119.1, 119.6)), spacing=5)
    km = seg(t, 119.3, 119.8) * 0.9
    p.text("MÚSICA: KEVIN MACLEOD (INCOMPETECH.COM) · CC BY 4.0", CX, 1330, 20, 700, fade(DIM, km))
    draw_chrome(p, "FIM DA TRANSMISSÃO", k)
    fx = {}
    if 121.5 <= t < 121.85:
        fx["glitch"] = 0.9
    if off > 0:
        hh = int(SH * (1 - off) * 0.5)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, SW, SH // 2 - hh - 2 * SS), fill=BG)
        d.rectangle((0, SH // 2 + hh + 2 * SS, SW, SH), fill=BG)
        d.rectangle((0, SH // 2 - 2 * SS, SW, SH // 2 + 2 * SS), fill=fade(WHITE, 1 - seg(off, 0.6, 1.0)))
    return fx


SCENES = {
    "a01-pegadas": a01_tracks,
    "a02-carta": a02_letter,
    "a03-ficha": a03_sheet,
    "a03-rastro": a03_trail,
    "a04-caca": a04_hunt,
    "a04-circulos": a04_circles,
    "a05-entrada": a05_enter,
    "a06-barro": a06_mud,
    "a07-arvore": a07_loop,
    "a08-dialogo": a08_talk,
    "a09-assobio": a09_whistle,
    "a09-calcanhar": a09_heel,
    "a09-silencio": lambda img, t: {"blackout": True},
    "a10-volta": a10_back,
    "a10-sobrevivente": a10_interview,
    "a11-desaparecidos": a11_missing,
    "a11-oferenda": a11_offering,
    "a12-encerrado": a12_end,
}


def draw(img, t, shot):
    return SCENES[shot](img, t) or {}
