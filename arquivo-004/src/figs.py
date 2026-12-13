"""Figures shared with ARQUIVO 003 (silhouettes drawn with look.Pen)."""
import math
from look import INK, lerp, mix


def rot(cx, cy, x, y, a):
    ca, sa = math.cos(a), math.sin(a)
    return cx + x * ca - y * sa, cy + x * sa + y * ca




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
