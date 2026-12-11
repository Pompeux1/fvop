"""SKINWALKER — every shot, illustrated in a cinematic silhouette style.

Recurring identifiers: Daniel (short hair, dark-blue silhouette with moonlit rim), Thor (a
shepherd-type dog: pointed ears, bushy tail), the thing (a dog that stands up: long dangling
front legs, tall ears, eyeshine), the old Navajo neighbour (wide-brim hat, cane), the doorway.
Every visual event is cued to a spoken word through TL.w(take, word_index).
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

import timeline as TL
from look import (W, H, SS, SW, SH, CX, CY, Pen, ANTON, NOTO, INTER, NIGHT_TOP, NIGHT_HZ, MOON, MOONLIT, INK, LAMP,
                  EYE, EYE_HOT, AMBER, BLOOD, WHITE, clamp, lerp, smooth, ease_out, ease_in, seg, mix, mul, vgrad,
                  light, eyes, stars, darken, dust)

w = TL.w
we = TL.we

WALL = (14, 20, 38)
WALL_LO = (9, 13, 26)
FLOOR = (12, 15, 26)
BED = (30, 38, 66)
BLANKET = (38, 48, 84)
SKIN = (34, 42, 70)
RIM = (130, 152, 210)
HALL = (26, 34, 60)
WOOD = (92, 62, 44)
SAND = (196, 146, 98)


def rot(cx, cy, x, y, a):
    ca, sa = math.cos(a), math.sin(a)
    return cx + x * ca - y * sa, cy + x * sa + y * ca


def rimmed(fn, rim_col, dx, dy, body_col):
    """Draw a silhouette twice: rim colour shifted toward the light, then the body on top."""
    fn(rim_col, dx, dy)
    fn(body_col, 0, 0)


# ============================================================================ characters
def creature_front(img, p, x, gy, s, rise, t, tilt=0.0, eye_k=1.0, col=INK, fur=True, rim=None):
    """Frontal silhouette: a dog (rise=0) that stands up into a too-tall, too-thin biped (rise=1).
    Organic: digitigrade legs, narrow waist, ribcage, hunched shoulders, long arms, scruff, canine head."""
    r = smooth(rise)
    L = lambda a, b: (lerp(a[0], b[0], r), lerp(a[1], b[1], r))  # noqa: E731
    br = math.sin(t * 1.6) * 1.5 * r   # breathing

    def body(c, dx, dy):
        P = lambda q: (x + q[0] * s + dx, gy + q[1] * s + dy)  # noqa: E731
        for sd in (-1, 1):
            hip = L((sd * 18, -50), (sd * 16, -146))
            knee = L((sd * 24, -30), (sd * 27, -100))
            hock = L((sd * 22, -14), (sd * 17, -46))
            foot = L((sd * 22, 0), (sd * 20, -2))
            p.taper([P(hip), P(knee), P(hock), P(foot)], lerp(22, 30, r) * s, 8 * s, c)
            fx_, fy_ = P(foot)
            p.ellipse(fx_ + sd * 2 * s, fy_ - 2 * s, 11 * s, 5 * s, fill=c)
            sh = L((sd * 24, -70), (sd * 34, -236 + br))
            el = L((sd * 24, -36), (sd * 48, -170))
            wr = L((sd * 22, -6), (sd * 46, -104 + 3 * math.sin(t * 1.1 + sd)))
            p.taper([P(sh), P(el), P(wr)], lerp(17, 16, r) * s, lerp(11, 6, r) * s, c)
            wx, wy = P(wr)
            for k in (-1.5, -0.5, 0.5, 1.5):     # long fingers / claws
                p.line([(wx, wy), (wx + k * 3.2 * s, wy + lerp(6, 26, r) * s), (wx + k * 3.8 * s, wy + lerp(8, 34, r) * s)],
                       c, 2.4 * s, caps=False)
        pel = L((0, -54), (0, -150))
        p.ellipse(*P(pel), lerp(28, 26, r) * s, lerp(16, 18, r) * s, fill=c)
        waist = L((0, -60), (0, -176))
        rib = L((0, -66), (0, -212 + br))
        shc = L((0, -72), (0, -236 + br))
        p.poly([P((-24, pel[1])), P((-13, waist[1])), P((-30, rib[1])), P((-36, shc[1])), P((0, shc[1] - 10)),
                P((36, shc[1])), P((30, rib[1])), P((13, waist[1])), P((24, pel[1]))], c)
        p.ellipse(*P(rib), lerp(30, 30, r) * s, lerp(24, 30, r) * s, fill=c)
        if fur:   # scruff along shoulders and flanks
            rng = random.Random(4)
            for i in range(18):
                sd = -1 if i % 2 else 1
                a = (i // 2) / 8
                bx = sd * lerp(36, 26, a)
                by = lerp(shc[1], rib[1] + 30 * r, a)
                q = rng.uniform(6, 12)
                p.poly([P((bx, by - q * 0.7)), P((bx + sd * q, by + q * 0.1)), P((bx, by + q * 0.5))], c)
            for i in range(7):
                bx = -30 + i * 10
                q = 8 + (i % 2) * 5
                p.poly([P((bx - 6, shc[1] + 2)), P((bx, shc[1] - 6 - q)), P((bx + 6, shc[1] + 2))], c)
        neck = L((0, -86), (0, -248 + br))
        head = L((0, -104), (0, -272 + br))
        hx, hy = P(head)
        nx, ny = P(neck)
        p.taper([(nx, ny + 12 * s), (hx, hy + 8 * s)], 30 * s, 22 * s, c)
        a = math.radians(tilt)
        H_ = lambda u, v: rot(hx, hy, u * s, v * s, a)  # noqa: E731
        # skull wide at the cheeks, narrowing into a muzzle seen head-on
        p.poly([H_(-22, -10), H_(-17, -22), H_(0, -26), H_(17, -22), H_(22, -10), H_(19, 4), H_(11, 12),
                H_(8, 26), H_(0, 30), H_(-8, 26), H_(-11, 12), H_(-19, 4)], c)
        for sd in (-1, 1):
            ear = lerp(22, 30, r)
            p.poly([H_(sd * 6, -20), H_(sd * 15, -20 - ear), H_(sd * 23, -14 - ear * 0.15), H_(sd * 21, -6)], c)
        return H_

    if rim:
        body(rim, -1.8 * s, -1.2 * s)
    H_ = body(col, 0, 0)
    ex, ey = H_(0, -7)
    eyes(img, p, ex, ey, 18 * s, 3.2 * s, eye_k)
    return H_(0, 0)


def dog_side(p, x, gy, s, t, f=1, col=INK, ears_up=1.0, tremble=0.0, sit=0.0, head_down=0.0, coyote=False,
             walk=0.0, howl=0.0):
    """Side-view dog (Thor) facing f. Shepherd-like; coyote=True gives a leaner animal with a bushy low tail."""
    tr = tremble * math.sin(t * 46) * 1.6
    X = lambda u: x + f * u * s + tr  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    # tail
    tail = [(X(-40), Y(-58)), (X(-64), Y(-44 + 6 * sit)), (X(-78), Y(-22 + 18 * sit))]
    p.taper(tail, 13 * s if coyote else 11 * s, 5 * s, col)
    # legs (far then near), walk cycle
    for k, ph in ((0, 0.0), (1, math.pi)):
        c = mix(col, (0, 0, 0), 0.25) if k == 0 else col
        sw = math.sin(t * 7 + ph) * 10 * walk
        if sit > 0.5:
            p.ellipse(X(-26), Y(-24), 28 * s, 20 * s, fill=c)
            p.taper([(X(-14), Y(-14)), (X(-4), Y(-2))], 12 * s, 10 * s, c)
        else:
            p.taper([(X(-34), Y(-50)), (X(-38 + sw * 0.5), Y(-26)), (X(-30 + sw), Y(-10)), (X(-28 + sw), Y(0))],
                    20 * s, 8 * s, c)
        p.taper([(X(44), Y(-50 + 14 * sit)), (X(46 - sw), Y(-20)), (X(46 - sw), Y(0))], 14 * s, 8 * s, c)
    # body
    lift = 22 * sit
    p.ellipse(X(-26), Y(-56 + lift * 0.4), 28 * s, 22 * s, fill=col)
    p.ellipse(X(36), Y(-60), 28 * s, 26 * s, fill=col)
    p.poly([(X(-30), Y(-78 + lift * 0.5)), (X(40), Y(-84)), (X(50), Y(-40)), (X(-30), Y(-36 + lift * 0.4))], col)
    # neck + head
    hd = head_down
    ha = math.radians(-howl * 55)
    nx, ny = X(52), Y(-74)
    hx, hy = X(66 + 8 * hd), Y(-104 + 44 * hd + 12 * howl)
    p.taper([(nx, ny), (hx, hy)], 30 * s, 24 * s, col)
    H_ = lambda u, v: rot(hx, hy, f * u * s, v * s, f * ha)  # noqa: E731
    sn = 34 if coyote else 30
    p.poly([H_(-14, -12), H_(6, -16), H_(sn, -6), H_(sn + 2, 2), H_(8, 10), H_(-14, 10)], col)
    p.circle(hx, hy, 15 * s, fill=col)
    eu = ears_up
    for k, ox in ((0, -8), (1, 2)):
        tip = H_(ox - 6 - 16 * (1 - eu), -40 + 26 * (1 - eu))
        p.poly([H_(ox - 8, -8), tip, H_(ox + 6, -10)], col if k else mix(col, (0, 0, 0), 0.3))
    return hx, hy


def human_side(p, x, gy, s, f=1, col=INK, hat=False, cane=False, hunch=0.0, walk=0.0, t=0.0, head_tilt=0.0,
               hair=True, arm_fwd=0.0):
    """Standing adult, side view (about 1.75 m = 420*s px tall)."""
    X = lambda u: x + f * u * s  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    for k, ph in ((0, math.pi), (1, 0.0)):
        c = mix(col, (0, 0, 0), 0.3) if k == 0 else col
        sw = math.sin(t * 5 + ph) * 16 * walk
        p.taper([(X(0), Y(-205)), (X(sw * 0.4 + 4), Y(-110)), (X(sw), Y(-12))], 34 * s, 22 * s, c)
        p.ellipse(X(sw + 12), Y(-8), 22 * s, 9 * s, fill=c)
    hx = X(8 * hunch + 2)
    p.poly([(X(-22), Y(-215)), (X(24), Y(-215)), (X(26 + 14 * hunch), Y(-330)), (X(-20 + 18 * hunch), Y(-345))], col)
    p.circle(X(4 + 16 * hunch), Y(-334), 26 * s, fill=col)
    # head
    a = math.radians(head_tilt)
    hcx, hcy = X(6 + 26 * hunch), Y(-385 + 14 * hunch)
    p.taper([(X(4 + 20 * hunch), Y(-350)), (hcx, hcy)], 22 * s, 20 * s, col)
    Hh = lambda u, v: rot(hcx, hcy, f * u * s, v * s, f * a)  # noqa: E731
    p.poly([Hh(-22, -26), Hh(8, -32), Hh(24, -16), Hh(26, -2), Hh(34, 6), Hh(26, 12), Hh(24, 24), Hh(14, 34),
            Hh(-6, 32), Hh(-24, 14)], col)
    if hat:
        p.poly([Hh(-50, -18), Hh(56, -24), Hh(56, -18), Hh(-50, -12)], col)
        p.poly([Hh(-24, -18), Hh(-20, -50), Hh(22, -52), Hh(28, -22)], col)
        # braid
        p.taper([Hh(-22, 0), Hh(-30, 40), Hh(-28, 80)], 10 * s, 6 * s, col)
    elif hair:
        p.poly([Hh(-26, -6), Hh(-22, -32), Hh(10, -38), Hh(26, -24), Hh(18, -18), Hh(-10, -16)], col)
    # arm
    ae = arm_fwd
    sh = (X(4 + 18 * hunch), Y(-325))
    el = (X(6 + 30 * ae), Y(-250 + 20 * ae))
    hd = (X(10 + 80 * ae), Y(-180 + 10 * ae))
    if cane:
        hd = (X(48), Y(-200))
        p.line([hd, (X(62), Y(0))], col, 7 * s)
    p.taper([sh, el, hd], 22 * s, 16 * s, col)
    return hcx, hcy


def human_front(p, x, gy, s, col=INK, arms_up=0.0, pelt=0.0, t=0.0):
    """Frontal adult silhouette; pelt>0 drapes an animal skin over the head and shoulders."""
    X = lambda u: x + u * s  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    for sd in (-1, 1):
        p.taper([(X(sd * 18), Y(-200)), (X(sd * 20), Y(-110)), (X(sd * 22), Y(-8))], 30 * s, 20 * s, col)
    p.poly([(X(-46), Y(-340)), (X(46), Y(-340)), (X(30), Y(-200)), (X(-30), Y(-200))], col)
    for sd in (-1, 1):
        up = arms_up
        sh = (X(sd * 44), Y(-330))
        el = (X(sd * lerp(52, 64, up)), Y(lerp(-250, -380, up)))
        hd = (X(sd * lerp(48, 34, up)), Y(lerp(-175, -440, up)))
        p.taper([sh, el, hd], 22 * s, 15 * s, col)
    p.taper([(X(0), Y(-340)), (X(0), Y(-370))], 22 * s, 20 * s, col)
    p.ellipse(X(0), Y(-392), 24 * s, 30 * s, fill=col)
    if pelt > 0:
        k = pelt
        hy = lerp(-470, -400, k)
        # animal head (snout up front) + ears, the skin hanging down the back
        p.poly([(X(-34), Y(hy + 20)), (X(-26), Y(hy - 20)), (X(26), Y(hy - 20)), (X(34), Y(hy + 20)),
                (X(48), Y(hy + 100 * k)), (X(-48), Y(hy + 100 * k))], col)
        for sd in (-1, 1):
            p.poly([(X(sd * 10), Y(hy - 14)), (X(sd * 26), Y(hy - 58)), (X(sd * 30), Y(hy - 8))], col)
        p.ellipse(X(0), Y(hy + 10), 16 * s, 22 * s, fill=col)
        for sd in (-1, 1):
            p.taper([(X(sd * 46), Y(hy + 80 * k)), (X(sd * 60), Y(hy + 160 * k)), (X(sd * 56), Y(hy + 200 * k))],
                    12 * s, 6 * s, col)


def bed_room(img, p, t, dawn=0.0, door_open_k=0.0, clock="3:00", clock_k=1.0, moon_k=1.0):
    """Wide side view of the bedroom (window left, door far left, bed across, nightstand right)."""
    sky_n, sky_d = (12, 20, 46), (250, 170, 120)
    vgrad(img, 0, H, [(0, mix(WALL, (88, 70, 72), dawn)), (0.7, mix(WALL_LO, (60, 46, 52), dawn)),
                      (1, mix(WALL_LO, (40, 30, 36), dawn))])
    # window
    wx0, wy0, wx1, wy1 = 330, 440, 650, 820
    p.rect(wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18, fill=mix((8, 10, 20), (50, 36, 34), dawn))
    p.rect(wx0, wy0, wx1, wy1, fill=mix(sky_n, sky_d, dawn))
    p.rect(wx0, (wy0 + wy1) / 2 - 4, wx1, (wy0 + wy1) / 2 + 4, fill=mix((8, 10, 20), (60, 40, 36), dawn))
    p.rect((wx0 + wx1) / 2 - 4, wy0, (wx0 + wx1) / 2 + 4, wy1, fill=mix((8, 10, 20), (60, 40, 36), dawn))
    if moon_k * (1 - dawn) > 0:
        mx, my = p.P(560, 520)
        light(img, mx / SS, my / SS, 120 * p.s, MOON, 0.35 * moon_k * (1 - dawn))
        p.circle(560, 520, 26, fill=mix(sky_n, MOON, moon_k * (1 - dawn)))
    # curtains
    for sd, x0 in ((-1, wx0 - 70), (1, wx1 + 10)):
        p.poly([(x0, wy0 - 40), (x0 + 60, wy0 - 40), (x0 + 60 + 8 * math.sin(t * 0.8), wy1 + 60), (x0 - 6, wy1 + 70)],
               mix((20, 26, 52), (110, 70, 64), dawn))
    # door (far left)
    dx0, dy0, dx1, dy1 = 40, 500, 230, 1120
    p.rect(dx0 - 14, dy0 - 14, dx1 + 14, dy1, fill=mix((22, 28, 50), (100, 76, 66), dawn))
    p.rect(dx0, dy0, dx1, dy1, fill=mix((4, 5, 10), (40, 30, 30), dawn))
    # floor
    vgrad(img, 1120 * p.s + (p.cy * (1 - p.s)) + p.oy, H, [(0, mix(FLOOR, (70, 50, 46), dawn)), (1, mix((6, 8, 14), (40, 30, 30), dawn))])
    # bed
    p.rect(150, 1010, 1000, 1120, fill=mix(BED, (90, 66, 70), dawn), r=10)
    p.rect(940, 820, 990, 1120, fill=mix((22, 28, 50), (80, 58, 58), dawn), r=8)
    p.rect(150, 1100, 170, 1170, fill=mix((16, 20, 36), (60, 44, 44), dawn))
    p.rect(960, 1100, 980, 1170, fill=mix((16, 20, 36), (60, 44, 44), dawn))
    # nightstand + clock
    p.rect(1000, 960, 1080, 1170, fill=mix((18, 22, 40), (80, 60, 56), dawn))
    p.rect(1006, 930, 1074, 962, fill=(8, 8, 12), r=4)
    if clock_k > 0:
        cx_, cy_ = p.P(1040, 946)
        light(img, cx_ / SS, cy_ / SS, 70 * p.s, (255, 60, 50), 0.25 * clock_k)
        p.text(clock, 1040, 946, 22, mix((8, 8, 12), (255, 80, 70), clock_k), path=INTER)
    # moon stripe on the bed
    if moon_k * (1 - dawn) > 0:
        a = 0.18 * moon_k * (1 - dawn)
        lay = Image.new("L", (SW, SH), 0)
        dl = ImageDraw.Draw(lay)
        pts = [p.P(330, 820), p.P(650, 820), p.P(820, 1120), p.P(380, 1120)]
        dl.polygon(pts, fill=int(255 * a))
        lay = lay.filter(ImageFilter.GaussianBlur(30))
        img.paste(MOON, (0, 0), lay)


def sleeper(img, p, t, eye_open=0.0, hug=0.0, breath=1.0, tremble=0.0, warm=0.0):
    """Daniel lying on his side on the bed, head on the pillow at the right, facing LEFT."""
    b = math.sin(t * 1.4) * 3 * breath
    tr = tremble * math.sin(t * 40) * 1.2
    sk = mix(SKIN, (96, 66, 56), warm)
    p.ellipse(860, 990, 84, 32, fill=mix((56, 66, 104), (200, 170, 150), warm))      # pillow
    p.circle(845 + tr, 958, 44, fill=sk)                                             # head
    p.poly([(812, 930), (850, 912), (890, 926), (888, 966), (860, 944), (830, 938)], mix((14, 18, 32), (40, 26, 22), warm))
    p.poly([(803 + tr, 950), (790 + tr, 962), (804 + tr, 968)], sk)                    # nose
    if eye_open > 0.05:
        p.ellipse(816 + tr, 952, 7, 4 * eye_open, fill=(220, 230, 255))
        p.circle(813 + tr, 952, 2.6 * eye_open, fill=(8, 10, 20))
    else:
        p.line([(810 + tr, 953), (822 + tr, 955)], mix(sk, (0, 0, 0), 0.6), 2)
    # blanket over the curled body
    bl = mix(BLANKET, (150, 90, 70), warm)
    pts = [(860, 1000), (780, 948 - b), (620, 958 - b), (470, 975 - b), (330, 990), (230, 1012), (230, 1030),
           (870, 1030)]
    p.poly(pts, bl)
    p.line(pts[1:6], mix(bl, (150, 170, 220) if not warm else (230, 170, 140), 0.35), 3)
    if hug > 0:
        dog_curled(img, p, 720, 1004, 0.62, t, col=mix((30, 32, 44), (70, 46, 36), warm), tremble=tremble, f=1)
        p.poly([(800, 1002), (760, 984 - b), (700, 990), (690, 1014), (806, 1018)], bl)


def doorway(img, t, s_cam=1.0, cy=880, rise=0.0, tilt=0.0, eye_k=1.0, shake=0.0, day=0.0, creature=True, dog_k=1.0):
    """POV from the bed toward the doorway; the hallway is faintly lit so the silhouette reads."""
    p = Pen(img, s_cam, CX, cy, shake * math.sin(t * 50), 0)
    vgrad(img, 0, H, [(0, mix((10, 14, 30), (110, 84, 70), day)), (1, mix((6, 8, 18), (60, 44, 40), day))])
    # wall planes
    p.rect(-200, 260, 1280, 1240, fill=mix((14, 19, 38), (120, 92, 78), day))
    # door frame + opening
    x0, x1, y0, gy = 360, 720, 420, 1240
    p.rect(x0 - 40, y0 - 40, x1 + 40, gy, fill=mix((26, 32, 58), (150, 112, 90), day))
    p.rect(x0, y0, x1, gy, fill=mix((10, 13, 26), (120, 96, 80), day))
    # hallway: a far window throws a cold square of light
    hx, hy = p.P(540, 600)
    light(img, hx / SS, hy / SS, 300 * p.s, mix((70, 90, 150), (255, 210, 160), day), 0.55, 1.4, sy=1.5)
    p.rect(x0, gy - 120, x1, gy, fill=mix((16, 20, 38), (140, 110, 90), day))
    # open door leaf
    p.poly([(x1, y0), (x1 + 110, y0 - 30), (x1 + 110, gy + 40), (x1, gy)], mix((20, 24, 44), (130, 96, 74), day))
    # floor + moon stripe
    p.rect(-200, gy, 1280, 2200, fill=mix(FLOOR, (90, 66, 56), day))
    if day < 1:
        lay = Image.new("L", (SW, SH), 0)
        ImageDraw.Draw(lay).polygon([p.P(-200, 1320), p.P(240, 1250), p.P(520, 1500), p.P(-200, 1700)],
                                    fill=int(60 * (1 - day)))
        img.paste(MOON, (0, 0), lay.filter(ImageFilter.GaussianBlur(24)))
    hd = None
    if creature and dog_k > 0:
        hd = creature_front(img, p, 540, gy, 2.15, rise, t, tilt, eye_k, col=mix((16, 20, 38), INK, dog_k),
                            rim=mix((14, 19, 38), mix((56, 70, 120), (200, 170, 140), day), dog_k))
    # foreground: foot of the bed / blanket
    p.poly([(-200, 1560), (300, 1500), (700, 1520), (1280, 1480), (1280, 2200), (-200, 2200)], (20, 26, 48))
    p.poly([(-200, 1600), (400, 1560), (1280, 1560), (1280, 2200), (-200, 2200)], (14, 18, 34))
    return p, hd


# ============================================================================ landscapes
def desert(img, p, t, mood="sunset", par=0.0, mesas=True):
    if mood == "sunset":
        vgrad(img, 0, H, [(0, (34, 24, 64)), (0.32, (120, 56, 82)), (0.5, (236, 120, 80)), (0.56, (255, 178, 104)),
                          (0.6, (120, 60, 50)), (1, (34, 18, 22))])
        sx, sy = p.P(450, 1120)
        light(img, sx / SS, sy / SS, 520 * p.s, (255, 160, 90), 0.5)
        p.circle(450, 1128, 70, fill=(255, 206, 150))
        haze, mid, near = (150, 70, 80), (92, 40, 52), (44, 20, 28)
        ground = (54, 26, 30)
    elif mood == "dusk":
        vgrad(img, 0, H, [(0, (16, 14, 44)), (0.38, (70, 40, 82)), (0.56, (210, 100, 76)), (0.6, (90, 44, 48)),
                          (1, (20, 12, 18))])
        haze, mid, near = (96, 50, 74), (56, 28, 44), (28, 14, 22)
        ground = (36, 18, 24)
    elif mood == "dawn":
        vgrad(img, 0, H, [(0, (60, 80, 140)), (0.4, (200, 150, 160)), (0.56, (255, 200, 140)), (0.6, (150, 100, 80)),
                          (1, (70, 46, 40))])
        sx, sy = p.P(380, 1100)
        light(img, sx / SS, sy / SS, 480 * p.s, (255, 220, 160), 0.6)
        haze, mid, near = (190, 140, 140), (140, 92, 90), (90, 58, 56)
        ground = (130, 90, 70)
    else:  # night
        vgrad(img, 0, H, [(0, NIGHT_TOP), (0.5, (14, 20, 44)), (0.6, NIGHT_HZ), (0.62, (16, 18, 30)), (1, (6, 7, 12))])
        stars(p, 7, 260, 0, 1100, t)
        haze, mid, near = (30, 36, 64), (20, 24, 44), (10, 12, 24)
        ground = (14, 16, 28)
    gy = 1150
    if mesas:
        o = par
        p.poly([(-100 - o * 0.2, gy), (-40 - o * 0.2, 930), (260 - o * 0.2, 930), (300 - o * 0.2, gy)], haze)
        p.poly([(600 - o * 0.2, gy), (640 - o * 0.2, 980), (700 - o * 0.2, 960), (980 - o * 0.2, 962), (1020 - o * 0.2, gy)], haze)
        p.poly([(860 - o * 0.4, gy), (880 - o * 0.4, 860), (900 - o * 0.4, 840), (960 - o * 0.4, 842), (980 - o * 0.4, 880),
                (990 - o * 0.4, gy)], mid)
        p.poly([(120 - o * 0.4, gy), (150 - o * 0.4, 1010), (420 - o * 0.4, 1004), (460 - o * 0.4, gy)], mid)
    p.rect(-300, gy, 1400, 2400, fill=ground)
    vgrad(img, gy * p.s + p.cy * (1 - p.s) + p.oy, H, [(0, ground), (1, mul(ground, 0.45))])
    return gy, near


def shrubs(p, seed, gy, n, col, y_span=300, t=0.0):
    rng = random.Random(seed)
    for i in range(n):
        x = rng.uniform(-50, 1130)
        y = gy + rng.uniform(10, y_span)
        r = rng.uniform(8, 26) * (0.6 + (y - gy) / y_span)
        p.ellipse(x, y, r * 1.6, r * 0.7, fill=col)
        if rng.random() < 0.25:     # saguaro-ish cactus
            h = r * 5
            p.taper([(x, y), (x, y - h)], r * 0.7, r * 0.6, col)
            p.taper([(x, y - h * 0.5), (x + r * 1.2, y - h * 0.55), (x + r * 1.2, y - h * 0.8)], r * 0.45, r * 0.4, col)


def ranch(p, x, gy, s, t, col, window=None):
    X = lambda u: x + u * s  # noqa: E731
    Y = lambda v: gy + v * s  # noqa: E731
    p.rect(X(-120), Y(-110), X(120), Y(0), fill=col)
    p.poly([(X(-140), Y(-110)), (X(0), Y(-180)), (X(140), Y(-110))], col)
    p.rect(X(-160), Y(-60), X(-120), Y(0), fill=col)
    if window:
        p.rect(X(-70), Y(-80), X(-30), Y(-40), fill=window)
        p.rect(X(30), Y(-80), X(70), Y(-40), fill=window)
    # windmill
    p.line([(X(200), Y(0)), (X(230), Y(-260))], col, 6 * s)
    p.line([(X(260), Y(0)), (X(230), Y(-260))], col, 6 * s)
    a0 = t * 1.2
    for i in range(8):
        a = a0 + i * math.pi / 4
        p.line([(X(230), Y(-260)), (X(230) + 44 * s * math.cos(a), Y(-260) + 44 * s * math.sin(a))], col, 5 * s)
    p.poly([(X(230), Y(-262)), (X(290), Y(-270)), (X(290), Y(-250))], col)


def pickup(p, x, y, s, col, lights=0.0, img=None):
    X = lambda u: x + u * s  # noqa: E731
    Y = lambda v: y + v * s  # noqa: E731
    p.rect(X(-90), Y(-40), X(90), Y(-8), fill=col, r=6 * s)
    p.poly([(X(-40), Y(-40)), (X(-30), Y(-72)), (X(30), Y(-72)), (X(44), Y(-40))], col)
    for u in (-56, 56):
        p.circle(X(u), Y(-6), 16 * s, fill=mix(col, (0, 0, 0), 0.4))


# ============================================================================ prints
def paw_print(p, x, y, s, ang, col, rim):
    a = math.radians(ang)
    P = lambda u, v: rot(x, y, u * s, v * s, a)  # noqa: E731
    pad = [P(-8 + 10 * math.cos(th), 12 * math.sin(th)) for th in [i * math.pi / 8 for i in range(16)]]
    p.poly([(u + 2, v + 2) for u, v in pad], rim)
    p.poly(pad, col)
    for (u, v) in ((10, -11), (14, -4), (14, 4), (10, 11)):
        cx_, cy_ = P(u, v)
        p.circle(cx_ + 2, cy_ + 2, 4.6 * s, fill=rim)
        p.circle(cx_, cy_, 4.6 * s, fill=col)
        tx, ty = P(u + 9, v * 1.15)
        p.line([(cx_, cy_), (tx, ty)], col, 1.6 * s)


def foot_print(p, x, y, s, ang, col, rim, m=1):
    a = math.radians(ang)
    P = lambda u, v: rot(x, y, u * s, m * v * s, a)  # noqa: E731
    sole = []
    for i in range(28):
        th = 2 * math.pi * i / 28
        u = 22 * math.cos(th)
        sn = math.sin(th)
        wv = (8.5 + 2.6 * (u / 22)) * sn
        if sn < 0 and -12 < u < 8:      # arch on the inner side
            wv *= 0.62 + 0.38 * abs(u + 2) / 10
        sole.append(P(u, wv))
    p.poly([(u + 2, v + 2) for u, v in sole], rim)
    p.poly(sole, col)
    for (v, r, u) in ((-7, 4.4, 28), (-1.4, 3.2, 29.5), (3.4, 2.9, 28.5), (7.4, 2.6, 26.5), (10.6, 2.3, 23)):
        cx_, cy_ = P(u, v)
        p.circle(cx_ + 2, cy_ + 2, r * s, fill=rim)
        p.circle(cx_, cy_, r * s, fill=col)


# ============================================================================ SHOTS
def h1_room(img, t):
    p = Squeeze(img, lerp(1.2, 1.42, seg(t, 0, 6.3, lambda u: u * (2 - u))), 600, 930)
    bed_room(img, p, t, clock="3:00")
    eo = seg(t, w("n01", 12), w("n01", 12) + 0.3)
    sleeper(img, p, t, eye_open=eo)
    fx = {}
    if t < 0.8:
        fx["fade"] = 1 - seg(t, 0.0, 0.8)
    return fx


def h2_door(img, t):
    r0 = w("n02", 8)
    rise = seg(t, r0, w("n02", 13) + 0.2, lambda u: smooth(u) ** 1.2)
    p, hd = doorway(img, t, lerp(1.0, 1.08, seg(t, 6.3, 12.0, lambda u: u)), 900, rise, 0, 0.35 + 0.25 * rise)
    fx = {}
    if r0 <= t < r0 + 1.3:
        fx["shake"] = (0.8 * math.sin(t * 40), 0)
    return fx


def h3_eyes(img, t):
    t0 = w("n03", 0)
    k = seg(t, w("n03", 1), w("n03", 2) + 0.2)
    s_cam = lerp(2.3, 2.55, seg(t, t0, w("n03", 8), lambda u: u))
    p, hd = doorway(img, t, s_cam, 1240 - 268 * 2.15, 1.0, 0, 0.5 + 0.5 * k)
    return {"bloom": 1.0 + 0.4 * k}


def h3_face(img, t):
    vgrad(img, 0, H, [(0, (8, 12, 26)), (1, (4, 6, 14))])
    p = Pen(img, lerp(1.0, 1.08, seg(t, w("n03", 8), w("n04", 0), lambda u: u)), 560, 1000)
    light(img, 300, 500, 800, MOON, 0.12)
    p.ellipse(760, 1230, 420, 120, fill=(44, 52, 90))                       # pillow
    face_up(img, p, 620, 1010, 2.1, t, tremble=1.0, sweat=seg(t, w("n03", 10), w("n04", 0)))
    p.poly([(-100, 1180), (200, 1120), (330, 1150), (300, 1500), (-100, 1500)], (30, 38, 70))   # blanket at chin
    p.rect(-100, 1300, 1180, 2000, fill=(30, 38, 70))
    # the eyes are still there, in the dark beyond him
    eyes(img, p, 200, 520, 26, 3.0, 0.45 + 0.15 * math.sin(t * 2))
    return {}


def h4_snout(img, t):
    down = seg(t, w("n04", 9), w("n04", 9) + 1.4)
    p = Pen(img, 1.0, CX, CY, 0, -560 * down)
    vgrad(img, 0, H, [(0, (12, 16, 32)), (1, (4, 5, 10))])
    p.rect(-100, 300, 1180, 640, fill=(40, 50, 88))                                      # mattress side
    p.poly([(-100, 600), (1180, 600), (1180, 700), (900, 724), (600, 692), (300, 732), (-100, 702)], (32, 42, 78))
    p.rect(-100, 720, 1180, 1760, fill=(3, 4, 8))                                         # under the bed
    p.rect(-100, 1760, 1180, 2700, fill=(12, 15, 26))
    lay = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(lay).polygon([p.P(-100, 1780), p.P(640, 1760), p.P(980, 2600), p.P(-100, 2600)], fill=55)
    img.paste(MOON, (0, 0), lay.filter(ImageFilter.GaussianBlur(30)))
    # the hanging arm and hand, moonlit on one edge
    sk, rimc = (44, 54, 92), (120, 140, 200)
    for c, dx in ((rimc, -4), (sk, 0)):
        p.taper([(660 + dx, 520), (646 + dx, 760), (636 + dx, 880)], 86, 64, c)
        p.ellipse(632 + dx, 930, 50, 62, fill=c)
        for i, fx_ in enumerate((-34, -12, 10, 32)):
            p.taper([(632 + fx_ + dx, 960), (632 + fx_ * 1.15 + dx, 1030 + (6 if i % 2 else 0)),
                     (632 + fx_ * 1.2 + dx, 1062 + (6 if i % 2 else 0))], 22, 16, c)
        p.taper([(676 + dx, 900), (700 + dx, 950), (702 + dx, 990)], 24, 18, c)                    # thumb
    # a muzzle comes out of the dark and touches the fingers on "encostar"
    u = seg(t, w("n04", 3) - 0.4, w("n04", 5) + 0.05, ease_out)
    hx, hy = lerp(150, 560, u), 1104
    col, rc = (20, 22, 34), (70, 80, 120)
    for c, dy in ((rc, -3), (col, 0)):
        p.poly([(hx - 420, hy - 120 + dy), (hx - 160, hy - 90 + dy), (hx - 40, hy - 58 + dy), (hx + 30, hy - 30 + dy),
                (hx + 40, hy - 8 + dy), (hx + 24, hy + 18 + dy), (hx - 80, hy + 40 + dy), (hx - 420, hy + 120 + dy)], c)
    p.ellipse(hx + 22, hy - 22, 22, 17, fill=(4, 4, 6))                     # wet nose
    p.circle(hx + 16, hy - 28, 5, fill=(140, 150, 190))
    p.line([(hx - 50, hy + 22), (hx + 10, hy + 14)], (8, 8, 12), 3)          # mouth line
    for k in range(5):                                                       # whiskers
        p.line([(hx - 20, hy - 10 + k * 6), (hx + 50 + k * 4, hy - 40 + k * 18)], (60, 66, 96), 1.2)
    p.ellipse(hx - 150, hy - 52, 10, 6, fill=mix((0, 0, 0), (150, 170, 220), u * 0.7))   # eye glint
    # below: Thor curled and trembling against the wall
    trem = seg(t, w("n04", 12), w("n04", 12) + 0.2)
    dog_curled(img, p, 560, 1640, 2.6, t, col=(22, 26, 40), tremble=0.5 + trem, eye_k=seg(t, w("n04", 9), w("n04", 11)),
               rim=(70, 82, 124))
    fx = {}
    if w("n04", 5) <= t < w("n04", 5) + 0.15:
        fx["flash"] = 0.05
    return fx


def h5_question(img, t):
    k = seg(t, w("n05", 1), w("n05", 6))
    tilt = -18 * seg(t, w("n05", 1), w("n05", 4))
    p, hd = doorway(img, t, lerp(1.2, 1.9, ease_in(seg(t, w("n05", 0), TL.TITLE_IN))), 760, 1.0, tilt, 0.7 + 0.3 * k)
    fx = {"bloom": 1.0 + 0.5 * k}
    if t > TL.TITLE_IN - 0.25:
        fx["fade"] = seg(t, TL.TITLE_IN - 0.25, TL.TITLE_IN)
    return fx


def title(img, t):
    t0 = TL.TITLE_IN
    t1 = w("n06", 0) - 0.1
    p = Pen(img, lerp(1.0, 1.06, seg(t, t0, t1, lambda u: u)))
    vgrad(img, 0, H, [(0, (2, 3, 8)), (1, (0, 0, 0))])
    ke = seg(t, t0 + 0.25, t0 + 0.7)
    eyes(img, p, CX, 760, 70, 6, ke)
    kt = seg(t, t0 + 0.05, t0 + 0.6, ease_out)
    sp = lerp(40, 10, kt)
    p.text("SKINWALKER", CX, 900, 150, mix((0, 0, 0), WHITE, kt), spacing=sp)
    p.text("A LENDA QUE OS NAVAJO NÃO PRONUNCIAM", CX, 1010, 30, mix((0, 0, 0), (190, 196, 210), seg(t, t0 + 0.6, t0 + 1.2)),
           path=INTER, spacing=4)
    dust(p, 3, 60, t, 0, 300, W, 1500, (120, 130, 160), 0.6 * kt)
    fx = {"bloom": 1.2}
    if t < t0 + 0.12:
        fx["flash"] = 0.35 * (1 - seg(t, t0, t0 + 0.12))
    fx["fade"] = seg(t, t1 - 0.25, t1)
    return fx


def b1_ranch(img, t):
    t0, t1 = w("n06", 0) - 0.1, w("n07", 0)
    u = seg(t, t0, t1, lambda q: q)
    p = Pen(img, lerp(1.0, 1.08, u), CX, 1050)
    gy, near = desert(img, p, t, "sunset", par=u * 60)
    # road in perspective
    p.poly([(520, gy), (560, gy), (900, 1900), (300, 1900)], (70, 40, 40))
    ranch(p, 820, gy + 30, 0.55, t, near, window=(255, 190, 110))
    shrubs(p, 3, gy, 26, near, 500)
    # the pickup comes up the road with a dust plume
    v = seg(t, t0 + 0.3, t1 - 0.5, lambda q: 1 - (1 - q) ** 2)
    ty = lerp(1600, 1220, v)
    tx = lerp(640, 560, v)
    sc = lerp(1.4, 0.45, v)
    for i in range(14):
        cx_, cy_ = p.P(tx + (i % 3 - 1) * 18 * sc, ty + 40 * sc + i * 14 * sc)
        light(img, cx_ / SS, cy_ / SS, (40 + i * 6) * sc * p.s, (230, 170, 130), 0.35 * (1 - i / 14))
    pickup(p, tx, ty, sc, (30, 16, 20))
    # titles
    k = seg(t, t0 + 0.1, t0 + 0.6) * (1 - seg(t, w("n06", 9), w("n06", 9) + 0.5))
    p2 = Pen(img)
    p2.text("SETE DIAS ANTES", CX, 560, 96, mix((0, 0, 0), WHITE, k) if k > 0 else None, spacing=6) if k > 0 else None
    ka = seg(t, w("n06", 13), w("n06", 13) + 0.4)
    if ka > 0:
        p2.rect(90, 1262, 96, 1318, fill=mix((0, 0, 0), AMBER, ka))
        p2.text("ARIZONA", 116, 1276, 40, mix((40, 20, 20), WHITE, ka), anchor="lm", spacing=3)
        p2.text("ESTADOS UNIDOS", 118, 1312, 22, mix((40, 20, 20), (230, 210, 200), ka), path=INTER, anchor="lm", spacing=3)
    kn = seg(t, w("n06", 18), w("n06", 18) + 0.6)
    if kn > 0:
        for i in range(24):
            x = 40 + i * 44
            p.line([(x, gy + 26), (x + 22, gy + 26)], mix((120, 60, 50), (255, 220, 170), kn), 3, caps=False)
        p.text("NAÇÃO NAVAJO", 200, gy - 40, 26, mix((120, 60, 50), (255, 230, 200), kn), path=INTER, spacing=4)
    return {"fade": 1 - seg(t, t0, t0 + 0.35)}


def b2_fence(img, t):
    t0, t1 = w("n07", 0), TL.START["d07"] + 0.05
    p = Pen(img, lerp(1.0, 1.1, seg(t, w("n07", 15), t1)), 600, 1000)
    gy, near = desert(img, p, t, "dusk", mesas=True)
    sil = (18, 10, 16)
    gy2 = 1260
    p.rect(-200, gy2 - 60, 1300, 2400, fill=(30, 16, 22))
    # fence
    for x in range(-40, 1200, 150):
        p.rect(x, gy2 - 170, x + 14, gy2 - 40, fill=sil)
    for yy in (gy2 - 150, gy2 - 100):
        p.line([(-100, yy), (1200, yy + 4)], mix(sil, (120, 70, 70), 0.3), 2.4, caps=False)
    light(img, 640, 1000, 600, (255, 150, 100), 0.18)
    human_side(p, 260, gy2 - 30, 1.05, 1, col=sil)
    ears = 1 - seg(t, w("n07", 12) + 0.2, w("n07", 13) + 0.3)
    dog_side(p, 430, gy2 - 30, 1.2, t, 1, col=sil, ears_up=ears, sit=1.0, head_down=0.3 * (1 - ears),
             tremble=0.3 * (1 - ears))
    # the old neighbour walks in behind the fence and stops; on "olhou para o cachorro" he looks down at Thor
    v = seg(t, w("n07", 8), w("n07", 11), lambda q: 1 - (1 - q) ** 2)
    ox = lerp(1240, 800, v)
    walk = 1.0 if t < w("n07", 11) else 0.0
    human_side(p, ox, gy2 - 70, 0.98, -1, col=sil, hat=True, cane=True, hunch=0.4, walk=walk * 0.7, t=t,
               head_tilt=-16 * seg(t, w("n07", 12), w("n07", 13)))
    return {}


def icon_eye(p, x, y, col, slash):
    p.ellipse(x, y, 30, 15, fill=None, outline=col, width=4)
    p.circle(x, y, 8, fill=col)
    if slash:
        p.line([(x - 32, y + 24), (x + 32, y - 24)], col, 5)


def icon_mouth(p, x, y, col, slash):
    p.rect(x - 28, y - 18, x + 28, y + 14, outline=col, width=4, r=10)
    p.poly([(x - 8, y + 14), (x - 16, y + 28), (x + 4, y + 14)], col)
    if slash:
        p.line([(x - 32, y + 24), (x + 32, y - 24)], col, 5)


def icon_door(p, x, y, col, slash):
    p.rect(x - 18, y - 30, x + 18, y + 30, outline=col, width=4)
    p.circle(x + 9, y + 2, 3.5, fill=col)
    if slash:
        p.line([(x - 32, y + 24), (x + 32, y - 24)], col, 5)


RULES = [("NÃO OLHE NOS OLHOS", icon_eye), ("NÃO RESPONDA", icon_mouth), ("NUNCA ABRA A PORTA", icon_door)]


def rules(p, ts, y0=560, gap=120, k_all=1.0, checks=None, size=56):
    for i, ((txt, ic), ti) in enumerate(zip(RULES, ts)):
        k = seg(ti[0], ti[1], ti[1] + 0.35) * k_all if isinstance(ti, tuple) else 0
        if k <= 0:
            continue
        x = lerp(70, 110, ease_out(k))
        col = mix((0, 0, 0), (255, 120, 100) if i == 2 else WHITE, k)
        ic(p, x + 30, y0 + i * gap, col, True)
        p.text(txt, x + 90, y0 + i * gap, size, col, anchor="lm", spacing=2)
        if checks and checks[i] > 0:
            p.circle(1000, y0 + i * gap, 26, fill=mix((0, 0, 0), (90, 200, 120), checks[i]))
            p.line([(988, y0 + i * gap), (998, y0 + i * gap + 10), (1014, y0 + i * gap - 10)], (8, 20, 12), 5)


def b3_warning(img, t):
    p = Pen(img, lerp(1.0, 1.05, seg(t, TL.START["d07"], w("n08", 0), lambda u: u)), 700, 1100)
    vgrad(img, 0, H, [(0, (26, 16, 44)), (0.45, (120, 50, 60)), (0.7, (230, 110, 70)), (1, (60, 26, 30))])
    light(img, 760, 1300, 700, (255, 170, 110), 0.4)
    sil = (16, 8, 14)
    # big profile of the old man (facing left), wide-brim hat, braid
    x, y, s = 830, 1080, 2.2
    P = lambda u, v: (x + u * s, y + v * s)  # noqa: E731
    prof = [(60, -110), (0, -112), (-40, -96), (-62, -70), (-66, -44), (-84, -18), (-80, -6), (-66, 0), (-70, 14),
            (-64, 22), (-70, 32), (-60, 46), (-44, 64), (-10, 74), (20, 100), (40, 170), (200, 220), (240, 300),
            (240, 400), (60, 400), (80, 160), (110, 40), (100, -60)]
    p.poly([P(u, v) for u, v in prof], sil)
    p.poly([P(u, v) for u, v in ((-150, -84), (-110, -100), (0, -108), (150, -112), (210, -100), (214, -90),
                                 (150, -98), (0, -94), (-110, -88), (-146, -76))], sil)
    p.poly([P(u, v) for u, v in ((-56, -100), (-50, -140), (-30, -160), (20, -166), (80, -160), (104, -140),
                                 (110, -104))], sil)
    p.poly([P(u, v) for u, v in ((-54, -112), (108, -116), (108, -106), (-54, -102))], (90, 30, 30))
    p.taper([P(90, -40), P(110, 60), P(104, 160)], 14 * s, 9 * s, sil)
    rules(p, [(t, w("d07", 6)), (t, w("d07", 10)), (t, w("d07", 12))], y0=520, gap=130)
    return {}


def b4_silence(img, t):
    t0 = w("n08", 0)
    p = Pen(img, lerp(1.0, 1.05, seg(t, t0, w("n08", 15), lambda u: u)), CX, 1100)
    gy, near = desert(img, p, t, "night")
    mx, my = p.P(820, 420)
    light(img, mx / SS, my / SS, 260, MOON, 0.3)
    p.circle(820, 420, 46, fill=(226, 232, 250))
    ranch(p, 700, gy + 40, 0.5, t * 0.2, (8, 10, 20), window=(255, 190, 110))
    lx, ly = p.P(640, gy + 2)
    light(img, lx / SS, ly / SS, 60, LAMP, 0.4)
    # coyote on the ridge: howling, then it stops, lowers its head and slips away
    p.poly([(-100, 1040), (160, 930), (430, 960), (560, 1150), (-100, 1150)], (8, 10, 20))
    stop = seg(t, w("n08", 8), w("n08", 8) + 0.6)
    leave = seg(t, w("n08", 9), w("n08", 13), lambda q: q)
    cxo = lerp(250, -220, leave)
    dog_side(p, cxo, 950, 1.5, t, -1 if leave > 0 else 1, col=(8, 10, 20), coyote=True,
             howl=(1 - stop) * (0.8 + 0.2 * math.sin(t * 3)), head_down=0.5 * stop, walk=1.0 if leave > 0 else 0.0)
    if stop < 1:
        for j in range(3):
            u = ((t * 0.9 + j / 3) % 1.0)
            p.arc(270, 780, 40 + 90 * u, 200, 320, fill=mix((8, 10, 20), (180, 190, 230), (1 - u) * (1 - stop)),
                  width=3)
    # crickets: little chirp marks in the grass that go out on "calaram"
    kc = 1 - seg(t, w("n08", 13), w("n08", 14))
    rng = random.Random(5)
    for i in range(16):
        x, y = rng.uniform(40, 1040), rng.uniform(gy + 60, gy + 280)
        on = (math.sin(t * 9 + i * 1.7) > 0.4)
        if on and kc > 0:
            p.line([(x, y), (x + 6, y - 8)], mix((14, 16, 28), (150, 170, 230), kc * 0.7), 2)
            p.line([(x + 10, y), (x + 16, y - 8)], mix((14, 16, 28), (150, 170, 230), kc * 0.7), 2)
    shrubs(p, 8, gy, 20, (6, 7, 14), 500)
    return {}


def b5_window(img, t):
    t0 = w("n08", 15)
    kt = [w("n08", 20) + 0.04, w("n08", 20) + 0.38, w("n08", 20) + 0.72]
    shake = 0.0
    for k in kt:
        if k <= t < k + 0.16:
            shake = 6 * (1 - (t - k) / 0.16)
    p = Pen(img, lerp(1.0, 1.12, seg(t, t0, w("n09", 0), lambda u: u)), CX, 840)
    vgrad(img, 0, H, [(0, (22, 18, 26)), (1, (10, 8, 12))])
    light(img, 90, 1380, 700, LAMP, 0.35)
    x0, y0, x1, y1 = 240, 440, 840, 1180
    p.rect(x0 - 30, y0 - 30, x1 + 30, y1 + 30, fill=(50, 36, 34))
    sx = shake * math.sin(t * 90)
    p.rect(x0 + sx, y0, x1 + sx, y1, fill=(16, 22, 44))
    gx, gy_ = p.P(700, 640)
    light(img, gx / SS + sx, gy_ / SS, 380, (90, 110, 170), 0.35)
    rng = random.Random(9)
    for i in range(40):
        p.circle(rng.uniform(x0 + 10, x1 - 10) + sx, rng.uniform(y0 + 10, y0 + 400), 1.4, fill=(70, 80, 120))
    # the hand at the glass: long fingers, too long; it knocks three times
    hk = seg(t, kt[0] - 0.5, kt[0] - 0.05)
    if hk > 0:
        hc = mix((16, 22, 44), (2, 2, 4), hk)
        tap = 0.0
        for k in kt:
            if k - 0.12 <= t < k + 0.1:
                tap = 1 - abs(t - k) / 0.12
        hx, hy = 660 + sx, lerp(1240, 820, ease_out(hk)) - 8 * tap
        p.taper([(hx + 40, y1 + 40), (hx + 10, hy + 120), (hx, hy + 40)], 80, 66, hc)
        for j, ln in enumerate((150, 190, 200, 170)):
            fx_ = hx - 36 + j * 24
            p.taper([(fx_, hy + 20), (fx_ - 6 + j * 2, hy - ln * 0.6), (fx_ - 4 + j * 3, hy - ln)], 20, 10, hc)
        p.taper([(hx + 40, hy + 40), (hx + 80, hy - 20), (hx + 96, hy - 70)], 20, 12, hc)
    p.rect((x0 + x1) / 2 - 8 + sx, y0, (x0 + x1) / 2 + 8 + sx, y1, fill=(50, 36, 34))
    p.rect(x0 + sx, (y0 + y1) / 2 - 8, x1 + sx, (y0 + y1) / 2 + 8, fill=(50, 36, 34))
    p.line([(x0 + 40 + sx, y1 - 60), (x0 + 120 + sx, y1 - 140)], (60, 50, 50), 4)
    for i, k in enumerate(kt):
        if t >= k:
            u = clamp((t - k) / 0.7)
            p.circle(660 + sx, 700 - i * 30, 20 + 140 * u, outline=mix((4, 6, 14), (200, 210, 240), (1 - u) * 0.8),
                     width=4)
    p.poly([(x0 - 120, y0 - 80), (x0 + 30, y0 - 80), (x0 + 10, y1 + 140), (x0 - 140, y1 + 160)], (60, 30, 34))
    p.poly([(x1 - 30, y0 - 80), (x1 + 120, y0 - 80), (x1 + 140, y1 + 160), (x1 - 10, y1 + 140)], (60, 30, 34))
    # Daniel seen from behind, lamp rim on his shoulder
    sil, rimc = (8, 6, 8), (120, 80, 54)
    for c, dx in ((rimc, -5), (sil, 0)):
        p.poly([(-40 + dx, 2000), (-20 + dx, 1560), (40 + dx, 1450), (150 + dx, 1400), (220 + dx, 1390),
                (310 + dx, 1400), (420 + dx, 1450), (480 + dx, 1560), (500 + dx, 2000)], c)
        p.taper([(230 + dx, 1400), (232 + dx, 1330)], 90, 84, c)
        p.ellipse(232 + dx, 1250, 78, 96, fill=c)
        p.ellipse(158 + dx, 1262, 12, 24, fill=c)
    fx = {}
    if shake:
        fx["shake"] = (shake * 0.6, 0)
    return fx


def b6_voice(img, t):
    t0 = w("n09", 0)
    p = Pen(img, lerp(1.0, 1.1, seg(t, t0, w("n10", 0), lambda u: u)), CX, 900)
    vgrad(img, 0, H, [(0, (40, 26, 22)), (1, (16, 10, 10))])
    light(img, 1000, 700, 700, LAMP, 0.45)
    x0, y0, x1, y1 = 300, 400, 760, 1300
    p.rect(x0 - 30, y0 - 30, x1 + 30, y1, fill=(70, 46, 34))
    p.rect(x0, y0, x1, y1, fill=(96, 62, 42))
    for yy in range(int(y0 + 60), int(y1), 120):
        p.line([(x0 + 20, yy), (x1 - 20, yy)], (84, 54, 36), 3)
    p.rect(x0 + 140, y0 + 80, x1 - 140, y0 + 260, fill=(4, 6, 12))
    p.circle(x1 - 60, (y0 + y1) / 2 + 40, 16, fill=(200, 170, 110))
    p.rect(x1 - 76, (y0 + y1) / 2 - 40, x1 - 44, (y0 + y1) / 2, fill=(170, 140, 90), r=4)
    # gap under the door: porch light outside... and two shadows that are not feet
    p.rect(x0, y1 - 8, x1, y1, fill=(255, 210, 150))
    lx, ly = p.P(530, y1)
    light(img, lx / SS, ly / SS, 220, (255, 200, 140), 0.3, sy=0.25)
    ks = seg(t, TL.START["d09"], TL.START["d09"] + 0.6)
    if ks > 0:
        for dx in (-50, 40):
            p.rect(530 + dx - 22, y1 - 8, 530 + dx + 22, y1, fill=mix((255, 210, 150), (20, 12, 10), ks))
            for c in (-14, -4, 6, 16):
                p.line([(530 + dx + c, y1 - 8), (530 + dx + c + 2, y1 - 16)], mix((96, 62, 42), (20, 12, 10), ks), 2)
    p.rect(-100, y1, 1180, 2400, fill=(30, 20, 18))
    # Daniel's hand reaching for the knob, stopping short
    reach = seg(t, w("d09", 1), w("d09", 4), ease_out) * (1 - 0.15 * seg(t, w("n10", 0) - 0.4, w("n10", 0)))
    hx = lerp(1180, x1 - 20, reach)
    hy = (y0 + y1) / 2 + 60
    sk, sl = (150, 104, 84), (40, 46, 70)
    p.taper([(1300, hy + 200), (hx + 150, hy + 40)], 110, 92, sl)
    p.taper([(hx + 160, hy + 40), (hx + 40, hy + 6)], 62, 54, sk)
    p.ellipse(hx + 10, hy, 46, 34, fill=sk)
    for k in range(4):
        p.taper([(hx - 10, hy - 22 + k * 15), (hx - 52 + abs(k - 1.5) * 6, hy - 26 + k * 16),
                 (hx - 74 + abs(k - 1.5) * 8, hy - 18 + k * 16)], 15, 12, sk)
    p.taper([(hx + 10, hy + 26), (hx - 30, hy + 34)], 16, 13, sk)
    return {}


def b7_phone(img, t):
    t0 = w("n10", 0)
    vgrad(img, 0, H, [(0, (8, 8, 14)), (1, (2, 2, 6))])
    p = Pen(img, lerp(1.0, 1.06, seg(t, t0, w("n11", 0), lambda u: u)))
    mapk = seg(t, w("n10", 10) - 0.2, w("n10", 10) + 0.3)
    pk = 1 - mapk
    if pk > 0:
        light(img, 540, 900, 520, (120, 150, 255), 0.25 * pk)
        p.rect(300, 420, 780, 1340, fill=mix((0, 0, 0), (14, 14, 20), pk), r=60)
        p.rect(318, 438, 762, 1322, fill=mix((0, 0, 0), (196, 200, 212), pk), r=46)
        p.text("23:47", 400, 480, 22, mix((196, 200, 212), (20, 20, 30), pk), path=INTER, anchor="lm")
        p.circle(540, 600, 56, fill=mix((196, 200, 212), (200, 150, 140), pk))
        p.text("Mãe", 540, 700, 40, mix((196, 200, 212), (20, 20, 30), pk), path=INTER)
        p.text("BELO HORIZONTE · BRASIL", 540, 750, 18, mix((196, 200, 212), (110, 110, 130), pk), path=INTER,
               spacing=2)
        kb = seg(t, w("n10", 4), w("n10", 4) + 0.3)
        if kb > 0:
            p.rect(350, 820, 690, 960, fill=mix((196, 200, 212), (220, 222, 232), kb * pk), r=26)
            p.text("Boa noite, filho.", 380, 860, 26, mix((196, 200, 212), (20, 20, 30), kb * pk), path=INTER, anchor="lm")
            p.text("Dorme com Deus. Te amo.", 380, 904, 26, mix((196, 200, 212), (20, 20, 30), kb * pk), path=INTER,
                   anchor="lm")
            p.text("22:15", 670, 942, 16, mix((196, 200, 212), (120, 120, 140), kb * pk), path=INTER, anchor="rm")
        kl = seg(t, w("n10", 7), w("n10", 9))
        if kl > 0:
            p.text("visto por último há 1 h · Brasil", 540, 1010, 20, mix((196, 200, 212), (90, 110, 160), kl * pk),
                   path=INTER)
    if mapk > 0:
        for i in range(12):
            y = 420 + i * 80
            p.line([(60, y), (1020, y + 20)], mix((0, 0, 0), (24, 30, 50), mapk), 1.5, caps=False)
        for i in range(10):
            x = 80 + i * 100
            p.line([(x, 400), (x + 40, 1360)], mix((0, 0, 0), (24, 30, 50), mapk), 1.5, caps=False)
        ax, ay, bx, by = 260, 620, 780, 1180
        u = seg(t, w("n10", 10), w("n10", 16), lambda q: q)
        pts = []
        for i in range(41):
            q = i / 40 * u
            x = lerp(ax, bx, q)
            y = lerp(ay, by, q) - math.sin(q * math.pi) * 260
            pts.append((x, y))
        if len(pts) > 1:
            p.line(pts, mix((0, 0, 0), AMBER, mapk), 4)
        for (x, y, lab, anc) in ((ax, ay, "ARIZONA", "rm"), (bx, by, "BRASIL", "lm")):
            light(img, x, y, 60, AMBER, 0.5 * mapk)
            p.circle(x, y, 10, fill=mix((0, 0, 0), WHITE, mapk))
            p.text(lab, x + (-24 if anc == "rm" else 24), y, 36, mix((0, 0, 0), WHITE, mapk), anchor=anc, spacing=3)
        km = int(round(8000 * seg(t, w("n10", 13), w("n10", 15) + 0.2, lambda q: q) / 10)) * 10
        p.text("%s KM" % format(km, ",").replace(",", "."), CX, 1260, 92, mix((0, 0, 0), AMBER, mapk), spacing=3)
    return {"bloom": 0.45 if pk > 0.5 else 0.85}


def l1_name(img, t):
    t0 = w("n11", 0)
    p = Pen(img, lerp(1.0, 1.06, seg(t, t0, w("n12", 0), lambda u: u)), CX, 1000)
    vgrad(img, 0, H, [(0, (4, 6, 16)), (0.55, (12, 18, 40)), (0.62, (30, 40, 76)), (0.64, (10, 12, 22)), (1, (4, 5, 10))])
    # milky way band
    for i in range(40):
        q = i / 39
        x, y = lerp(-100, 1180, q), lerp(1050, 150, q) + 40 * math.sin(q * 7)
        light(img, x, y, 140, (90, 100, 160), 0.06)
    stars(p, 21, 420, 0, 1180, t)
    gy = 1210
    for (x0, x1, top, col) in ((-60, 230, 860, (10, 12, 24)), (700, 960, 820, (10, 12, 24)), (380, 470, 960, (14, 16, 30))):
        p.poly([(x0 - 40, gy), (x0, top + 40), (x0 + 20, top), (x1 - 20, top), (x1, top + 40), (x1 + 40, gy)], col)
    p.rect(-200, gy, 1300, 2400, fill=(16, 18, 32))
    vgrad(img, gy * p.s + p.cy * (1 - p.s), H, [(0, (26, 30, 52)), (1, (6, 7, 12))])
    kn = seg(t, w("n11", 16) - 0.1, w("n11", 16) + 0.5, ease_out)
    if kn > 0:
        p.text("SKINWALKER", CX, 560, 120, mix((4, 6, 16), (226, 232, 250), kn * 0.9), spacing=lerp(30, 8, kn))
        p.text("yee naaldlooshii", CX, 650, 30, mix((4, 6, 16), (150, 160, 200), kn * 0.8), path=INTER, spacing=4)
    # a walker on the plain; its long moon-shadow is a four-legged animal
    kw = seg(t, w("n11", 17) - 0.4, w("n11", 17))
    if kw > 0:
        x = lerp(200, 700, seg(t, w("n11", 17) - 0.4, w("n12", 0), lambda q: q))
        human_side(p, x, gy + 40, 0.9, 1, col=mix((16, 18, 32), (2, 2, 6), kw), walk=1.0, t=t)
        # the shadow: drawn squashed toward the viewer
        q = Pen(img, p.s, p.cx, p.cy, p.ox, p.oy)
        dog_side(q, x - 60, gy + 260, 2.0, t, 1, col=mix((16, 18, 32), (6, 7, 12), kw), walk=1.0, coyote=True)
    return {}


def fire(img, p, x, y, t, k=1.0):
    light(img, *[v / SS for v in p.P(x, y - 40)], 520 * p.s, (255, 140, 60), 0.45 * k)
    for i in range(9):
        ph = t * 7 + i * 1.3
        hgt = (70 + 50 * math.sin(ph) + 30 * math.sin(ph * 2.3)) * k
        dx = (i - 4) * 16
        col = (255, 220, 140) if i % 3 == 0 else (255, 150, 60) if i % 3 == 1 else (230, 80, 40)
        p.poly([(x + dx - 18, y), (x + dx + 6 * math.sin(ph * 1.7), y - hgt), (x + dx + 18, y)], col)
    for i in range(5):
        p.taper([(x - 70 + i * 34, y + 8), (x - 40 + i * 20, y - 6)], 14, 12, (40, 20, 14))


def l2_skin(img, t):
    t0 = w("n12", 0)
    p = Pen(img, lerp(1.0, 1.1, seg(t, t0, w("n13", 0), lambda u: u)), CX, 1000)
    vgrad(img, 0, H, [(0, (8, 5, 6)), (1, (18, 10, 8))])
    fl = 0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 5.3)
    # fire-lit canyon wall behind the figure: the silhouette reads against it
    light(img, 540, 1080, 820, (200, 90, 40), 0.55 * fl, 1.5, sy=1.2)
    light(img, 540, 1300, 420, (255, 150, 70), 0.4 * fl)
    rng = random.Random(6)
    for i in range(10):
        y = 500 + i * 80
        p.line([(-100, y + rng.uniform(-20, 20)), (1180, y + rng.uniform(-20, 20))], (60, 28, 18), 2, caps=False)
    gy = 1260
    p.rect(-200, gy, 1300, 2400, fill=(26, 12, 8))
    kp = seg(t, w("n12", 18) - 0.2, w("n12", 20) + 0.2)
    morph = seg(t, w("n12", 25) - 0.1, w("n12", 28) + 0.3)
    sil = (6, 3, 3)
    if morph < 1:
        arms = seg(t, w("n12", 12), w("n12", 17)) * (1 - kp)
        hold = 1 - kp
        human_front(p, 540, gy - 20, 1.25, col=sil, arms_up=arms, pelt=kp)
        if hold > 0.01:
            hx = 540
            yy = lerp(1000, 560, arms)
            p.poly([(hx - 60, yy), (hx + 60, yy), (hx + 48, yy + 200 * hold), (hx - 48, yy + 200 * hold)], sil)
            for sd in (-1, 1):
                p.poly([(hx + sd * 18, yy - 4), (hx + sd * 40, yy - 60), (hx + sd * 48, yy)], sil)
    if morph > 0:
        rise = 1 - seg(t, w("n12", 27), w("n12", 28) + 0.4)
        creature_front(img, p, 540, gy - 20, 1.9, rise, t, 0, seg(t, w("n12", 25), w("n12", 26) + 0.2), col=sil)
    fire(img, p, 540, gy + 220, t)
    fx = {"bloom": 1.0}
    if w("n12", 25) - 0.05 <= t < w("n12", 25) + 0.2:
        fx["flash"] = 0.15
        fx["shake"] = (3, 2)
    return fx


def l3_voice_gaze(img, t):
    t0 = w("n13", 0)
    tg = w("n13", 14)
    if t < tg:
        p = Pen(img, lerp(1.0, 1.06, seg(t, t0, tg, lambda u: u)), CX, 1000)
        vgrad(img, 0, H, [(0, (6, 8, 18)), (1, (3, 4, 10))])
        stars(p, 31, 120, 0, 700, t, 0.6)
        # house front with porch light; the thing waits in the dark beside the door
        p.rect(80, 600, 1000, 1260, fill=(18, 20, 34))
        p.rect(600, 820, 820, 1260, fill=(70, 46, 34))
        p.circle(790, 1040, 9, fill=(200, 170, 110))
        light(img, 710, 760, 360, LAMP, 0.4)
        p.circle(710, 770, 12, fill=(255, 230, 180))
        p.rect(-200, 1260, 1300, 2400, fill=(12, 12, 20))
        hx, hy = creature_front(img, p, 300, 1260, 1.75, 1.0, t, -6, 0.8, col=(4, 4, 8))
        # the copied voice: a waveform travelling from its head to the door, labelled with who you love
        names = ["MÃE", "PAI", "FILHO", "AMOR"]
        u = seg(t, w("n13", 1), w("n13", 13), lambda q: q)
        idx = min(3, int(u * 4))
        pts = []
        for i in range(80):
            q = i / 79
            x = lerp(hx + 40, 600, q)
            amp = 34 * math.sin(q * math.pi) * (0.6 + 0.4 * math.sin(t * 6))
            y = lerp(hy, 1000, q) + amp * math.sin(q * 40 - t * 14)
            pts.append((x, y))
        kv = seg(t, w("n13", 1), w("n13", 1) + 0.3)
        p.line(pts, mix((6, 8, 18), (255, 214, 150), kv), 4)
        if kv > 0:
            p.text(names[idx], 470, 880, 48, mix((6, 8, 18), (255, 230, 200), kv), spacing=4)
        return {}
    # "E dizem que, se você sustentar o olhar dele...": the eyes fill the frame
    vgrad(img, 0, H, [(0, (0, 0, 0)), (1, (0, 0, 0))])
    z = seg(t, tg, w("n13", 25), lambda q: q ** 1.6)
    p = Pen(img, lerp(1.0, 4.0, z), CX, 900)
    eyes(img, p, CX, 900, 220, 22, 1.0)
    for sd in (-1, 1):
        p.ellipse(CX + sd * 110, 900, 4.5, 15, fill=(24, 22, 8))
    fx = {"bloom": 1.3}
    tf = w("n13", 25)
    if tf <= t < tf + 0.5:
        fx["flash"] = 0.6 * (1 - (t - tf) / 0.5)
        fx["shake"] = (5 * math.sin(t * 70), 3 * math.cos(t * 60))
    if t > tf + 0.4:
        fx["fade"] = seg(t, tf + 0.4, w("n14", 0))
    return fx


def c1_rules(img, t):
    t0 = w("n14", 0)
    p = Squeeze(img, 1.3, 600, 930)
    bed_room(img, p, t, clock="3:04")
    sleeper(img, p, t, eye_open=0.0, tremble=0.5)
    darken(img, 0.35)
    q = Pen(img)
    rules(q, [(t, t0 + 0.2), (t, t0 + 0.5), (t, t0 + 0.8)], y0=420, gap=110, size=48,
          checks=[seg(t, w("n14", 6), w("n14", 6) + 0.2), seg(t, w("n14", 8), w("n14", 8) + 0.2),
                  seg(t, w("n14", 12), w("n14", 12) + 0.2)])
    return {"fade": 1 - seg(t, t0, t0 + 0.3)}


def c2_steps(img, t):
    if t < w("n15", 4):
        vgrad(img, 0, H, [(0, (8, 12, 26)), (1, (4, 6, 14))])
        p = Pen(img, 2.0, 500, 960)
        face_up(img, p, 620, 1010, 2.1, t, tremble=1.0)
        return {}
    p = Pen(img, 1.0)
    vgrad(img, 0, H, [(0, (10, 14, 30)), (0.62, (14, 18, 36)), (0.63, (16, 20, 34)), (1, (6, 8, 14))])
    gy = 1200
    # its shadow on the wall, thrown by the moon, grows as it comes in
    s1, s2 = w("n15", 10), w("n15", 11)
    sw = seg(t, w("n15", 4), s2 + 0.6)
    light(img, 420, 760, 640, MOONLIT, 0.22)
    creature_front(img, p, lerp(300, 460, sw), gy + 40, lerp(2.2, 3.2, sw), 1.0, t, 4, 0.0, col=(6, 8, 18), fur=True)
    for i in range(9):
        p.line([(-100, gy + i * 40 + i * i * 3), (1200, gy + i * 40 + i * i * 3)], (10, 12, 22), 3, caps=False)
    lay = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(lay).polygon([p.P(300, gy), p.P(560, gy), p.P(760, 1800), p.P(240, 1800)], fill=70)
    img.paste(MOON, (0, 0), lay.filter(ImageFilter.GaussianBlur(26)))
    p.rect(820, 700, 1200, 1100, fill=(30, 38, 66))
    p.rect(820, 1100, 1200, 1500, fill=(2, 3, 6))
    # the steps: digitigrade hind legs; one step on "Um", another on "Depois outro"
    xa = lerp(-200, 220, seg(t, w("n15", 4), s1, ease_out))
    xb = lerp(-120, 120, seg(t, w("n15", 4), s1, ease_out))
    xb = lerp(xb, 480, seg(t, s2 - 0.1, s2 + 0.4, ease_out))
    col, rc = (3, 3, 6), (60, 72, 120)
    for x in (xa, xb):
        for c, dx in ((rc, -4), (col, 0)):
            p.taper([(x - 30 + dx, 560), (x - 6 + dx, 880), (x - 52 + dx, 1070), (x + 8 + dx, gy - 6)], 84, 26, c)
            p.ellipse(x + 34 + dx, gy - 8, 54, 15, fill=c)
            for cl in (0, 14, 28):
                p.line([(x + 66 + cl * 0.3 + dx, gy - 10 + cl * 0.2), (x + 92 + cl * 0.2 + dx, gy + 4)], c, 4)
        # fur tufts at the hock
        for k in range(4):
            p.poly([(x - 52 + k * 6, 1050), (x - 74 + k * 4, 1070 + k * 6), (x - 46 + k * 6, 1080)], col)
    fx = {}
    for s_ in (s1, s2 + 0.15):
        if s_ <= t < s_ + 0.12:
            fx["shake"] = (0, 3)
    return fx


def c3_breath(img, t):
    vgrad(img, 0, H, [(0, (6, 8, 20)), (1, (3, 4, 10))])
    p = Pen(img, lerp(1.0, 1.08, seg(t, w("n15", 13), w("n16", 0), lambda u: u)), 560, 1000)
    light(img, 760, 400, 700, MOON, 0.1)
    p.ellipse(760, 1230, 420, 120, fill=(44, 52, 90))
    tr = 1.0 + seg(t, TL.START["d15"], TL.START["d15"] + 0.4)
    face_up(img, p, 620, 1010, 2.1, t, tremble=tr)
    p.poly([(-100, 1180), (200, 1120), (330, 1150), (300, 1500), (-100, 1500)], (30, 38, 70))
    p.rect(-100, 1300, 1180, 2000, fill=(30, 38, 70))
    # its head lowers from above, muzzle pointing down at his face
    lean = seg(t, w("n15", 13) - 0.3, w("n15", 15), ease_out)
    hx, hy = 560, lerp(-200, 330, lean)
    col, rc = (2, 2, 5), (70, 84, 140)
    for c, dx in ((rc, 4), (col, 0)):
        p.ellipse(hx + dx, hy, 170, 150, fill=c)
        p.poly([(hx - 70 + dx, hy + 60), (hx + 70 + dx, hy + 60), (hx + 46 + dx, hy + 300), (hx + 10 + dx, hy + 330),
                (hx - 10 + dx, hy + 330), (hx - 46 + dx, hy + 300)], c)
        for sd in (-1, 1):
            p.poly([(hx + sd * 60 + dx, hy - 100), (hx + sd * 150 + dx, hy - 330), (hx + sd * 170 + dx, hy - 70)], c)
        rng = random.Random(2)
        for i in range(12):
            sd = -1 if i % 2 else 1
            yy = hy - 60 + (i // 2) * 30
            q = rng.uniform(14, 26)
            p.poly([(hx + sd * 160 + dx, yy), (hx + sd * (160 + q) + dx, yy + 14), (hx + sd * 150 + dx, yy + 26)], c)
    eyes(img, p, hx, hy + 20, 130, 11, lean)
    p.ellipse(hx, hy + 322, 18, 12, fill=(10, 10, 14))
    # breath: warm vapour puffs on "hálito quente", and again with the whisper
    for tb in (w("n15", 15) - 0.1, w("n15", 15) + 0.9, TL.START["d15"] + 0.1):
        u = clamp((t - tb) / 1.3)
        if 0 < u < 1:
            bx, by = p.P(hx + 20 * math.sin(u * 3), hy + 360 + 160 * u)
            light(img, bx / SS, by / SS, 50 + 120 * u, (190, 196, 220), 0.32 * (1 - u))
    fx = {"bloom": 1.1}
    if TL.START["d15"] <= t < TL.START["d15"] + 1.2:
        fx["grain"] = 1.6
    return fx


def c4_dawn(img, t):
    t0, t1 = w("n16", 0), w("n17", 0)
    dawn = seg(t, w("n16", 10), t1 - 0.3)
    p = Squeeze(img, lerp(1.4, 1.2, seg(t, t0, t1, lambda u: u)), 600, 930)
    mins = int(lerp(3 * 60 + 12, 5 * 60 + 58, seg(t, w("n16", 10), t1 - 0.3, lambda q: q)))
    bed_room(img, p, t, dawn=dawn, clock="%d:%02d" % (mins // 60, mins % 60))
    sleeper(img, p, t, eye_open=0.0, hug=1.0, tremble=1 - dawn)
    return {"fade": 1 - seg(t, t0, t0 + 0.3)}


def d1_claws(img, t):
    t0, t1 = w("n17", 0), w("n18", 0)
    tc = w("n17", 8)
    if t < tc:
        p, _ = doorway(img, t, lerp(1.0, 1.05, seg(t, t0, tc)), 900, creature=False, day=1.0)
        return {"fade": 1 - seg(t, t0, t0 + 0.6)}
    pull = seg(t, w("n17", 13) - 0.2, w("n17", 17), ease_out)
    p = Pen(img, lerp(2.4, 1.0, pull), 520, lerp(700, 900, pull))
    vgrad(img, 0, H, [(0, (120, 92, 78)), (1, (70, 52, 44))])
    p.rect(300, 120, 760, 1600, fill=(150, 104, 72))
    for i in range(14):
        x = 310 + i * 33
        p.line([(x, 120), (x + 6 * math.sin(i), 1600)], (138, 94, 64), 2)
    # four deep gouges at head height
    kx = seg(t, tc, tc + 0.4)
    for j in range(4):
        x = 430 + j * 34
        pts = [(x, 560), (x + 10, 640), (x + 14, 720), (x + 24, 820)]
        p.line(pts, (60, 36, 24), 9)
        p.line([(a + 4, b) for a, b in pts], (220, 180, 140), 2)
    # height ruler
    if pull > 0:
        p.line([(820, 1600), (820, 560)], mix((150, 104, 72), WHITE, pull), 4)
        for i in range(10):
            y = 1600 - i * 104
            p.line([(808, y), (832, y)], mix((150, 104, 72), WHITE, pull), 3)
        p.text("1,80 M", 850, 560, 40, mix((150, 104, 72), WHITE, pull), anchor="lm")
    return {}


def d2_tracks(img, t):
    t0, t1 = w("n18", 0), w("n19", 0)
    tv = w("n18", 16)
    scroll = lerp(0, 1370, seg(t, t0 + 0.6, tv, lambda q: q * q * (3 - 2 * q))) + lerp(0, 1100, seg(t, tv + 0.4, t1, smooth))
    p = Pen(img, 1.0, CX, CY, 0, scroll)
    vgrad(img, 0, H, [(0, (210, 160, 110)), (1, (170, 120, 84))])
    rng = random.Random(13)
    for _ in range(400):
        x, y = rng.uniform(0, W), rng.uniform(-2400, 2000)
        p.circle(x, y, rng.uniform(1, 3), fill=(186, 136, 94) if rng.random() < 0.5 else (224, 178, 128))
    for _ in range(14):
        x, y = rng.uniform(0, W), rng.uniform(-2400, 2000)
        p.ellipse(x, y, rng.uniform(14, 30), rng.uniform(8, 16), fill=(150, 104, 72))
    # the trail goes UP the frame (away from the house): paws, then the change, then bare feet
    col, rimc = (150, 102, 66), (236, 196, 150)
    n = 26
    for i in range(n):
        y = 1800 - i * 170
        side = -1 if i % 2 else 1
        x = 540 + side * 40 + 16 * math.sin(i * 0.7)
        q = i / (n - 1)
        if q < 0.47:
            paw_print(p, x, y, 2.6, -90, col, rimc)
        elif q < 0.53:
            paw_print(p, x - 20, y, 2.4, -90, col, rimc)
            foot_print(p, x + 10, y - 20, 2.6, -90, col, rimc, side)
        else:
            foot_print(p, x, y, 3.2, -90, col, rimc, side)
    return {"grain": 0.8, "fade": 1 - seg(t, t0, t0 + 0.4)}


def d3_leave(img, t):
    t0, t1 = w("n19", 0), w("n20", 0)
    tin = w("n19", 8)
    if t < tin:
        p = Pen(img, 1.0, CX, 1100)
        gy, near = desert(img, p, t, "dawn")
        p.poly([(520, gy), (560, gy), (900, 1900), (300, 1900)], (110, 76, 62))
        v = seg(t, t0, tin, lambda q: q)
        ty = lerp(1300, 1170, v)
        sc = lerp(0.9, 0.3, v)
        for i in range(10):
            cx_, cy_ = p.P(540 + (i % 3 - 1) * 20 * sc, ty + 30 * sc + i * 16 * sc)
            light(img, cx_ / SS, cy_ / SS, (50 + i * 8) * sc, (240, 200, 160), 0.4 * (1 - i / 10))
        pickup(p, 540, ty, sc, (50, 34, 34))
        shrubs(p, 4, gy, 20, near, 500)
        return {}
    # later, somewhere else: a warm lamp, and Thor asleep against him
    p = Squeeze(img, lerp(1.3, 1.42, seg(t, tin, t1, lambda u: u)), 640, 960)
    vgrad(img, 0, H, [(0, (50, 34, 30)), (1, (24, 16, 16))])
    lx, ly = p.P(1010, 860)
    light(img, lx / SS, ly / SS, 500, LAMP, 0.5)
    p.rect(150, 1010, 1000, 1120, fill=(110, 70, 60), r=10)
    p.rect(940, 820, 990, 1120, fill=(80, 50, 40), r=8)
    p.rect(1000, 960, 1080, 1170, fill=(70, 46, 38))
    p.poly([(1010, 880), (1070, 880), (1080, 940), (1000, 940)], (255, 200, 140))
    p.rect(-200, 1120, 1300, 2400, fill=(40, 28, 26))
    sleeper(img, p, t * 0.5, hug=1.0, breath=0.6, warm=1.0)
    return {"fade": 1 - seg(t, tin, tin + 0.3)}


def e1_door(img, t):
    t0 = w("n20", 0)
    rise = 0.35 * seg(t, w("n20", 15), w("n20", 20) + 0.3)
    p, hd = doorway(img, t, lerp(1.0, 1.25, seg(t, t0, w("n20", 21), lambda u: u)), 900, rise, -6 * rise,
                    0.6 + 0.4 * seg(t, w("n20", 7), w("n20", 9)))
    return {"fade": 1 - seg(t, t0, t0 + 0.5)}


def e2_under(img, t):
    t0 = w("n20", 21)
    vgrad(img, 0, H, [(0, (2, 2, 4)), (1, (0, 0, 0))])
    p = Pen(img, lerp(1.0, 1.15, seg(t, t0, t0 + 2.5, lambda u: u)))
    p.rect(-100, 300, 1180, 560, fill=(18, 22, 40))
    lay = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(lay).polygon([p.P(-100, 1500), p.P(700, 1500), p.P(1000, 2000), p.P(-100, 2000)], fill=40)
    img.paste(MOON, (0, 0), lay.filter(ImageFilter.GaussianBlur(30)))
    dog_curled(img, p, 560, 1180, 3.0, t, col=(14, 16, 26), tremble=1.0, eye_k=seg(t, t0 + 0.4, t0 + 0.7),
               rim=(56, 66, 104))
    return {"fade": seg(t, TL.SHOTS[-1]["start"] - 0.25, TL.SHOTS[-1]["start"])}


def e3_end(img, t):
    t0 = TL.SHOTS[-1]["start"]
    vgrad(img, 0, H, [(0, (0, 0, 0)), (1, (0, 0, 0))])
    p = Pen(img, lerp(1.0, 1.04, seg(t, t0, TL.DURATION, lambda u: u)))
    k = seg(t, t0 + 0.2, t0 + 0.8)
    eyes(img, p, CX, 800, 60, 5, k * (1 - seg(t, TL.DURATION - 1.2, TL.DURATION - 0.6)))
    p.text("SKINWALKER", CX, 920, 110, mix((0, 0, 0), WHITE, k), spacing=8)
    p.text("Inspirado na lenda do povo Navajo (Diné). História de ficção.", CX, 1010, 28,
           mix((0, 0, 0), (170, 176, 190), seg(t, t0 + 0.6, t0 + 1.2)), path=INTER)
    p.text("Música: Kevin MacLeod (incompetech.com) · CC BY 4.0", CX, 1300, 24,
           mix((0, 0, 0), (160, 166, 180), seg(t, t0 + 0.8, t0 + 1.4)), path=INTER)
    return {"fade": seg(t, TL.DURATION - 0.5, TL.DURATION), "nocap": True}


def dog_curled(img, p, x, y, s, t, col=(24, 28, 42), tremble=0.0, eye_k=0.0, rim=None, f=1):
    """Thor curled up on the floor (side-on, head resting on the front paws, ears flat), trembling."""
    tr = tremble * math.sin(t * 46) * 1.4

    def body(c, dx, dy):
        X = lambda u: x + f * u * s + tr + dx  # noqa: E731
        Y = lambda v: y + v * s + dy  # noqa: E731
        p.ellipse(X(10), Y(-30), 62 * s, 32 * s, fill=c)            # body
        p.circle(X(48), Y(-30), 30 * s, fill=c)                    # haunch
        p.taper([(X(70), Y(-14)), (X(40), Y(4)), (X(-20), Y(6)), (X(-50), Y(-2))], 16 * s, 8 * s, c)  # tail around
        p.taper([(X(-30), Y(-8)), (X(-80), Y(-2))], 13 * s, 11 * s, c)                                 # front paws
        p.ellipse(X(-84), Y(-2), 12 * s, 7 * s, fill=c)
        hx, hy = X(-58), Y(-26)
        p.circle(hx, hy, 22 * s, fill=c)                                                              # head
        p.poly([(hx - f * 14 * s, hy - 10 * s), (X(-104), Y(-14)), (X(-106), Y(-6)), (hx - f * 8 * s, hy + 12 * s)], c)
        for k in (0, 1):                                                                             # ears, pinned back
            p.poly([(hx + f * (-4 + 12 * k) * s, hy - 14 * s), (hx + f * (14 + 14 * k) * s, hy - 50 * s),
                    (hx + f * (22 + 12 * k) * s, hy - 12 * s)], c)
        return hx, hy

    if rim:
        body(rim, -1.5 * s, -1.5 * s)
    hx, hy = body(col, 0, 0)
    if eye_k > 0:
        ex, ey = hx - f * 10 * s, hy - 6 * s
        p.ellipse(ex, ey, 4.5 * s, 3.4 * s, fill=mix(col, (190, 205, 240), eye_k))
        p.circle(ex - f * 1.4 * s, ey - 1.2 * s, 1.3 * s, fill=mix(col, WHITE, eye_k))


class Squeeze(Pen):
    """The bedroom set was laid out 1080 wide; squeeze it horizontally so it fits a zoomed 9:16 frame."""

    def P(self, x, y):
        return Pen.P(self, 70 + x * 0.82, y)


def face_up(img, p, x, y, s, t, tremble=0.0, sweat=0.0, skin=(26, 32, 58), rim=(150, 172, 232), eye_open=0.0):
    """Daniel lying on his back seen from the side: profile horizontal, nose up, crown to the right."""
    tr = tremble * math.sin(t * 38) * 0.7
    prof = [(20, -150), (-24, -140), (-60, -118), (-76, -84), (-78, -62), (-74, -46), (-96, -18), (-112, -6),
            (-108, 4), (-90, 8), (-86, 18), (-92, 28), (-84, 36), (-80, 42), (-90, 50), (-82, 62), (-86, 82),
            (-64, 100), (-40, 112), (-30, 140), (-30, 260), (90, 260), (84, 150), (112, 80), (132, 0), (124, -70),
            (86, -128)]
    R = lambda u, v: (x - v * s, y + u * s + tr)  # noqa: E731  (rotate +90: nose up, crown right)
    p.poly([(a, b - 4 * s) for a, b in (R(u, v) for u, v in prof)], rim)
    p.poly([R(u, v) for u, v in prof], skin)
    hair = mix(skin, (0, 0, 0), 0.55)
    p.poly([R(u, v) for u, v in ((-58, -120), (-20, -146), (30, -152), (90, -128), (126, -70), (134, 0), (112, 60),
                                 (90, 0), (70, -60), (40, -100), (-10, -118), (-50, -108))], hair)
    ex, ey = R(-56, -40)
    dk = mix(skin, (0, 0, 0), 0.65)
    if eye_open > 0.05:
        p.ellipse(ex, ey, 13 * s, 6 * s * eye_open, fill=(190, 200, 225))
        p.circle(ex - 4 * s, ey, 4.5 * s * eye_open, fill=(10, 12, 20))
    else:   # squeezed shut: lid crease + lashes
        p.arc(ex, ey + 8 * s, 14 * s, 200, 340, fill=dk, width=3 * s)
        for i in range(5):
            lx = ex - 10 * s + i * 5 * s
            p.line([(lx, ey - 2 * s), (lx - 1 * s, ey - 7 * s)], dk, 1.5 * s)
        p.arc(ex - 2 * s, ey + 12 * s, 18 * s, 210, 330, fill=dk, width=1.6 * s)
    p.line([R(-82, -66), R(-62, -70)], dk, 4 * s)                                 # brow, pinched
    p.line([R(-84, 40), R(-78, 40)], dk, 2 * s)                                   # mouth line
    if sweat > 0:
        for k, (u0, v0) in enumerate(((-70, -96), (-40, -118))):
            q = clamp(sweat * 1.4 - k * 0.4)
            if q > 0:
                sx, sy = R(u0 + 40 * q, v0)
                p.ellipse(sx, sy, 3.2 * s, 4.6 * s, fill=(170, 190, 235))
                p.circle(sx - 1 * s, sy - 1.5 * s, 1.1 * s, fill=WHITE)
    return R


SCENES = {
    "h1-quarto": h1_room, "h2-porta": h2_door, "h3-olhos": h3_eyes, "h3-fingindo": h3_face,
    "h4-focinho": h4_snout, "h5-pergunta": h5_question, "t-titulo": title,
    "b1-rancho": b1_ranch, "b2-vizinho": b2_fence, "b3-aviso": b3_warning, "b4-silencio": b4_silence,
    "b5-janela": b5_window, "b6-voz": b6_voice, "b7-telefone": b7_phone,
    "l1-nome": l1_name, "l2-pele": l2_skin, "l3-voz-olhar": l3_voice_gaze,
    "c1-regras": c1_rules, "c2-passos": c2_steps, "c3-halito": c3_breath, "c4-amanhecer": c4_dawn,
    "d1-unhas": d1_claws, "d2-pegadas": d2_tracks, "d3-partida": d3_leave,
    "e1-porta": e1_door, "e2-cama": e2_under, "e3-fim": e3_end,
}


def draw(img, t, shot):
    return SCENES[shot](img, t) or {}
