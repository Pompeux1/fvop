"""The one that answered: it wears your hoodie and it is getting your face wrong. A sculpted head (signed distance
field, sphere-traced), lit from below by the phone and from behind by the lit door.

render(w, h, open, tilt, yaw, dist, ...) -> RGBA uint8. open: 0 the mouth is still sealed under the skin, 1 the jaw is
down on the chest. hand: 0..1, the fingers come up towards you.
"""
import math
import os

import numba as nb
import numpy as np
from PIL import Image

F = nb.float64
J = dict(cache=True, fastmath=True)


@nb.njit(inline="always", **J)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@nb.njit(inline="always", **J)
def smax(a, b, k):
    return -smin(-a, -b, k)


@nb.njit(inline="always", **J)
def ell(x, y, z, cx, cy, cz, rx, ry, rz):
    x, y, z = x - cx, y - cy, z - cz
    k0 = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2)
    k1 = math.sqrt((x / (rx * rx)) ** 2 + (y / (ry * ry)) ** 2 + (z / (rz * rz)) ** 2)
    return k0 * (k0 - 1.0) / (k1 + 1e-9)


@nb.njit(inline="always", **J)
def cap(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    px, py, pz = x - ax, y - ay, z - az
    dx, dy, dz = bx - ax, by - ay, bz - az
    t = (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz + 1e-9)
    t = min(1.0, max(0.0, t))
    return math.sqrt((px - dx * t) ** 2 + (py - dy * t) ** 2 + (pz - dz * t) ** 2) - (ra + (rb - ra) * t)


@nb.njit(inline="always", **J)
def h3(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1440662683) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@nb.njit(**J)
def noise(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    u, v, w = x - i, y - j, z - k
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    i, j, k = int(i), int(j), int(k)
    a = h3(i, j, k) * (1 - u) + h3(i + 1, j, k) * u
    b = h3(i, j + 1, k) * (1 - u) + h3(i + 1, j + 1, k) * u
    c = h3(i, j, k + 1) * (1 - u) + h3(i + 1, j, k + 1) * u
    d = h3(i, j + 1, k + 1) * (1 - u) + h3(i + 1, j + 1, k + 1) * u
    return (a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w


@nb.njit(**J)
def fbm(x, y, z):
    return 0.5 * noise(x, y, z) + 0.25 * noise(2.1 * x, 2.1 * y, 2.1 * z) + 0.125 * noise(4.3 * x, 4.3 * y, 4.3 * z) + 0.0625 * noise(8.7 * x, 8.7 * y, 8.7 * z)


# materials: 1 skin, 2 cloth, 3 tooth, 4 eye, 5 nail
@nb.njit(**J)
def head(x, y, z, op):
    """Distance to the head, in head space (y up, the face looks to +z), and its material."""
    ax = abs(x)
    jaw = 0.62 * op
    # skull, a face a little too long
    d = ell(x, y, z, 0.0, 0.40, -0.14, 0.69, 0.70, 0.80)
    d = smin(d, ell(x, y, z, 0.0, -0.22, 0.16, 0.52, 0.92, 0.55), 0.30)
    d = smin(d, ell(x, y, z, 0.0, -1.02 - jaw, 0.22 - 0.10 * op, 0.27, 0.23, 0.31), 0.32)               # chin
    d = smin(d, cap(ax, y, z, 0.50, -0.30, 0.02, 0.24, -0.98 - jaw, 0.24, 0.13, 0.11), 0.20)            # jaw line
    d = smin(d, cap(ax, y, z, 0.24, 0.02, 0.60, 0.52, -0.02, 0.30, 0.10, 0.11), 0.16)                   # cheekbone
    d = smin(d, cap(ax, y, z, 0.07, 0.32, 0.70, 0.44, 0.36, 0.48, 0.10, 0.10), 0.16)                    # brow
    d = smin(d, cap(x, y, z, 0.0, 0.24, 0.68, 0.015, -0.20, 0.90, 0.045, 0.080), 0.10)
    d = smin(d, ell(ax, y, z, 0.085, -0.235, 0.80, 0.055, 0.050, 0.085), 0.06)                     # what is left of the nose
    d = smax(d, -ell(ax, y, z, 0.50, -0.50, 0.46, 0.17, 0.38, 0.26), 0.22)                              # hollow cheeks
    d = smax(d, -ell(ax, y, z, 0.60, 0.36, 0.42, 0.08, 0.20, 0.20), 0.22)                               # temples
    d = smax(d, -ell(ax, y, z, 0.055, -0.285, 0.84, 0.030, 0.045, 0.09), 0.03)                           # nostrils: slits
    d = smax(d, -ell(ax, y + 0.10 * (ax - 0.26), z, 0.255, 0.115, 0.72, 0.150, 0.118, 0.36), 0.11)                           # sockets
    # the mouth: a seam pulled up at the ends, then far too wide
    mw = 0.30 + 0.05 * op
    cy = -0.63 - 0.40 * op
    seam = 0.10 * (ax / mw) ** 2 * (1.0 - 0.6 * op)
    m = ell(x, y - seam, z, 0.0, cy, 0.62, mw, 0.016 + 0.47 * op, 0.40)
    d = smax(d, -m, 0.04 + 0.05 * op)
    # wrinkles that all pull towards the mouth and the eyes
    if d < 0.12:
        yy = y + 0.63 + 0.3 * op
        g = fbm(x * 2.6 + 3, y * 2.6, z * 2.6)
        r = math.sqrt(x * x + yy * yy)
        w = math.exp(-((r - 0.50) / 0.20) ** 2) * max(0.0, g * 2.6 - 0.75)
        d += 0.013 * w * math.sin(math.atan2(yy, x) * (17.0 + 3.0 * op) + 16.0 * g)              # pulled to the mouth
        re = math.sqrt((ax - 0.255) ** 2 + ((y - 0.06) * 1.2) ** 2)
        d += 0.007 * math.exp(-((re - 0.24) / 0.07) ** 2) * math.sin(re * 60.0 + 14.0 * g)     # bags under the eyes
        d += 0.006 * math.exp(-((y - 0.55) / 0.16) ** 2) * math.sin(y * 62.0 + 9.0 * g + 2 * ax)   # forehead
        d += 0.045 * (g - 0.47) + 0.012 * (noise(x * 11, y * 11, z * 11) - 0.5)
    mat = 1
    # teeth: two uneven rows, human, too many
    if op > 0.05 and z > 0.1:
        for row in range(2):
            up = row == 0
            ty = cy + (0.42 * op if up else -0.40 * op)
            n = 7
            for i in range(-n, n + 1):
                a = i * 0.145
                wob = h3(i + 20, row, 3)
                tx = 0.27 * math.sin(a) * (1.0 + 0.1 * op)
                tz = 0.36 + 0.25 * math.cos(a)
                curve = (0.13 if up else -0.13) * op * (abs(i) / n) ** 2
                ln = (0.105 + 0.075 * wob) * min(1.0, op * 2.5)
                y0 = ty - curve
                t = cap(x, y, z, tx, y0, tz, tx + 0.012 * (wob - 0.5), y0 - ln if up else y0 + ln, tz + 0.012, 0.022, 0.012 - 0.004 * wob)
                if t < d:
                    d, mat = t, 3
        # the skin that used to seal it, stretched into threads
        for i in range(7):
            sx = (-0.27, -0.215, -0.13, 0.035, 0.15, 0.21, 0.275)[i]
            thin = 0.002 + 0.010 * max(0.0, 1.0 - op * 1.05) + 0.007 * h3(i, 4, 4)
            sag = 0.03 * math.sin(3.0 * y + i)
            s = cap(x + sag, y, z, sx, cy + 0.48 * op, 0.58, sx * 0.8 + 0.12 * (h3(i, 2, 8) - 0.5), cy - 0.48 * op, 0.52, thin + 0.012, thin + 0.012)
            s += 0.012 * math.sin(max(-1.0, min(1.0, (y - cy) / (0.48 * op + 1e-6))) * 1.57 + 1.57)
            nd = smin(d, s, 0.025)
            if nd < d:
                if s < d:
                    mat = 1
                d = nd
    # eyes: very deep, very small
    e = math.sqrt((ax - 0.250) ** 2 + (y - 0.100) ** 2 + (z - 0.40) ** 2) - 0.055
    if e < d:
        d, mat = e, 4
    if y > -0.75 and z > 0.0:
        for i in range(17):
            hx0 = -0.50 + 0.0625 * i + 0.06 * (h3(i, 7, 7) - 0.5)
            le = -0.10 + 0.95 * h3(i, 5, 2) * (0.35 + 1.6 * abs(hx0))
            y0 = 0.72 - 0.75 * hx0 * hx0
            yl = y0 - 0.45 - le
            u = min(1.0, max(0.0, (y0 - y) / (y0 - yl)))
            cx = hx0 * (1.0 + 0.10 * u) + 0.045 * math.sin(5.0 * u + i * 2.1)
            # it lies on the face
            fz = 0.30 + 0.47 * math.sqrt(max(0.0, 1.0 - (hx0 / 0.66) ** 2)) * math.sin(min(1.57, 0.55 + 1.9 * u)) + 0.03
            yc = min(y0, max(yl, y))
            q = math.sqrt((x - cx) ** 2 + (y - yc) ** 2 + (z - fz) ** 2 * 0.35) - (0.0085 * (1.0 - 0.8 * u) + 0.002 + 0.007 * (h3(i, 3, 3) - 0.4))
            q *= 0.6
            if q < d:
                d, mat = q, 6
    return d, mat


@nb.njit(**J)
def hand_sdf(x, y, z, k):
    """Left of frame: long fingers with one joint too many, reaching up and forward."""
    d, mat = 1e9, 1
    up = -1.3 + 1.3 * k
    bx, by, bz = -0.72, -2.02 + up, 0.75 + 0.45 * min(k, 1.0)
    d = ell(x, y, z, bx, by, bz, 0.27, 0.34, 0.13)
    d = smin(d, cap(x, y, z, bx - 0.02, by - 0.25, bz - 0.03, bx - 0.15, by - 1.4, bz - 0.7, 0.14, 0.17), 0.15)
    for i in range(5):
        if i < 4:
            sp = (i - 1.5) * 0.155
            x0, y0, z0 = bx + sp, by + 0.27 - 0.03 * abs(i - 1.5), bz + 0.03
            le = 0.36 + 0.05 * (1.5 - abs(i - 1.6))
            dirx, bend = sp * 0.9 + 0.10, 0.17 + 0.10 * h3(i, 1, 1)
        else:
            x0, y0, z0 = bx + 0.22, by - 0.10, bz + 0.05
            le, dirx, bend = 0.27, 0.62, 0.20
        r = 0.052
        a = 0.30 + 0.25 * h3(i, 6, 3)
        for s in range(4):
            q = 0.80 ** s
            x1 = x0 + le * q * dirx
            y1 = y0 + le * q * math.cos(a)
            z1 = z0 + le * q * math.sin(a)
            d = smin(d, cap(x, y, z, x0, y0, z0, x1, y1, z1, r, r * 0.80), 0.035)
            d = smin(d, math.sqrt((x - x0) ** 2 + (y - y0) ** 2 + (z - z0) ** 2) - r * 1.16, 0.04)       # knuckle
            x0, y0, z0, r = x1, y1, z1, r * 0.80
            a += bend * 1.7
        n = cap(x, y, z, x0, y0, z0 - 0.0, x0 + 0.05 * dirx, y0 + 0.10 * math.cos(a), z0 + 0.10 * math.sin(a), r * 0.75, 0.006)
        if n < d:
            d, mat = n, 5
    return d, mat


@nb.njit(**J)
def scene(x, y, z, op, ct, st, cy, sy, hk, th):
    # the body: your hoodie
    bod = ell(x, y, z, 0.0, -2.95, -0.55, 1.75, 1.10, 0.72)
    bod = smin(bod, cap(abs(x), y, z, 1.18, -2.45, -0.5, 1.55, -4.5, -0.4, 0.42, 0.36), 0.35)
    bod = smin(bod, ell(x, y, z, 0.0, -1.78, -0.45, 0.80, 0.42, 0.62), 0.45)
    # head space: tilt and turn about the base of the neck
    px, py, pz = x, y + 1.35, z + 0.25
    hx, hy = ct * px + st * py, -st * px + ct * py
    hx, hz = cy * hx - sy * pz, sy * hx + cy * pz
    hy, hz = hy - 1.35, hz - 0.25
    # hood: a thick cloth shell with the front torn open
    o = ell(hx, hy, hz, 0.0, 0.06, -0.24, 0.98, 1.28, 1.16)
    hood = max(o, -(o + th))
    hood = smax(hood, -ell(hx, hy, hz, 0.0, -0.30, 0.95, 0.64, 1.16, 0.95), 0.10)
    cl = smin(bod, hood, 0.30)
    if cl < 0.25:
        f = fbm(x * 1.3 + 3, y * 0.8, z * 1.3)
        cl += 0.10 * (f - 0.47) + 0.040 * math.sin(3.0 * y - 5.0 * abs(x) + 13.0 * f)
    # inside of the neck of the hoodie
    cl = smax(cl, -ell(hx, hy, hz, 0.0, -1.35, -0.05, 0.40, 0.66, 0.52), 0.10)
    # the drawstrings
    for q in range(2):
        sx = -0.30 + 0.60 * q
        yb = -2.75 - 0.25 * q
        yc = min(-1.62, max(yb, y))
        zf = 0.20 + 0.16 * (-1.62 - yc)
        cl = min(cl, math.sqrt((x - sx - 0.05 * math.sin(3 * yc + q)) ** 2 + (y - yc) ** 2 + (z - zf) ** 2) - (0.022 + 0.014 * (yc < yb + 0.10)))
    d, mat = cl * 0.8, 2
    hd = ell(hx, hy, hz, 0.0, -0.3, 0.1, 1.0, 1.9, 1.15)
    if hd < 0.3:
        h, m = head(hx, hy, hz, op)
        nk = cap(hx, hy, hz, 0.0, -0.8, -0.22, 0.0, -2.2, -0.42, 0.25, 0.27)
        nk = smin(nk, cap(abs(hx), hy, hz, 0.24, -0.85, -0.02, 0.07, -1.95, -0.10, 0.045, 0.045), 0.06)
        if nk < h:
            m = 1
        h = smin(h, nk, 0.12) * 0.75
        if h < d:
            d, mat = h, m
    elif hd * 0.8 < d:
        d = max(hd * 0.8, 0.05)
    if hk > 0.0:
        h, m = hand_sdf(x, y, z, hk)
        if h < d:
            d, mat = h * 0.9, (7 if m == 1 else m)
    return d, mat, hx, hy, hz


@nb.njit(parallel=True, **J)
def trace(w, hh, op, tilt, yaw, dist, camy, foc, key, rim, hk, az):
    out = np.zeros((hh, w, 4), np.float32)
    ct, st, cy, sy = math.cos(tilt), math.sin(tilt), math.cos(yaw), math.sin(yaw)
    A = (op, ct, st, cy, sy, hk, 0.085 if az == 0.0 else 0.30)      # from behind the cloth must not have holes
    ca, sa = math.cos(az), math.sin(az)                   # az: the camera walks around it (pi: from behind)
    L = (0.30 * ca + 2.35 * sa, -2.45, -0.30 * sa + 2.35 * ca)                                # the phone, held low
    R = (0.9 * ca - 3.0 * sa, 1.6, -0.9 * sa - 3.0 * ca)                                  # the lit door behind it
    for j in nb.prange(hh):
        for i in range(w):
            u, v = (i + 0.5 - w / 2) / w * foc, (hh / 2 - j - 0.5) / w * foc
            n = math.sqrt(u * u + v * v + 1.0)
            dx, dy, dz = (u * ca - sa) / n, v / n, (-u * sa - ca) / n
            ox, oz = dist * sa, dist * ca
            t, near = dist - 2.6, 1e9
            if t < 0.05:
                t = 0.05
            hit = False
            mat = 0
            hx = hy = hz = 0.0
            for _ in range(150):
                x, y, z = ox + dx * t, camy + dy * t, oz + dz * t
                d, mat, hx, hy, hz = scene(x, y, z, *A)
                near = min(near, d / t)
                if d < 0.0012 * t:
                    hit = True
                    break
                t += d * 0.85
                if t > dist + 3.0:
                    break
            px = foc / w                                   # one pixel, as an angle
            if not hit:
                a = max(0.0, 1.0 - near / (1.2 * px))
                out[j, i, 3] = a * 0.6
                continue
            x, y, z = ox + dx * t, camy + dy * t, oz + dz * t
            on_hand = mat == 7
            if on_hand:
                mat = 1
            e = 0.004
            g0 = scene(x, y, z, *A)[0]
            nx = scene(x + e, y, z, *A)[0] - g0
            ny = scene(x, y + e, z, *A)[0] - g0
            nz = scene(x, y, z + e, *A)[0] - g0
            # fine bump: pores and creases on skin, weave on cloth
            if mat == 1:
                s, amp = 26.0, 0.0011
            elif mat == 2:
                s, amp = 48.0, 0.0022
            else:
                s, amp = 14.0, 0.0002
            b0 = noise(hx * s, hy * s, hz * s) + 0.6 * noise(hx * s * 2.3, hy * s * 2.3, hz * s * 2.3)
            nx += amp * (noise(hx * s + 0.4, hy * s, hz * s) + 0.6 * noise(hx * s * 2.3 + 0.6, hy * s * 2.3, hz * s * 2.3) - b0)
            ny += amp * (noise(hx * s, hy * s + 0.4, hz * s) + 0.6 * noise(hx * s * 2.3, hy * s * 2.3 + 0.6, hz * s * 2.3) - b0)
            nn = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            nx, ny, nz = nx / nn, ny / nn, nz / nn
            # occlusion
            ao, sc = 0.0, 1.0
            for q in range(1, 6):
                r = 0.05 * q * q * 0.55
                ao += sc * max(0.0, r - scene(x + nx * r, y + ny * r, z + nz * r, *A)[0])
                sc *= 0.62
            ao = max(0.0, 1.0 - 2.1 * ao) ** 1.35
            # key light and its shadow
            lx, ly, lz = L[0] - x, L[1] - y, L[2] - z
            ll = math.sqrt(lx * lx + ly * ly + lz * lz)
            lx, ly, lz = lx / ll, ly / ll, lz / ll
            sh, q = 1.0, 0.04
            for _ in range(26):
                d = scene(x + lx * q, y + ly * q, z + lz * q, *A)[0]
                sh = min(sh, 6.5 * d / q)
                if sh < 0.02:
                    sh = 0.0
                    break
                q += min(0.25, max(0.03, d))
                if q > ll:
                    break
            sh = max(0.0, sh)
            ndl = nx * lx + ny * ly + nz * lz
            dif = max(0.0, ndl)
            wrap = max(0.0, (ndl + 0.35) / 1.35) if mat == 1 else dif
            fall = 9.0 / (ll * ll + 3.4)
            hxv, hyv, hzv = lx - dx, ly - dy, lz - dz
            hn = math.sqrt(hxv * hxv + hyv * hyv + hzv * hzv)
            ndh = max(0.0, (nx * hxv + ny * hyv + nz * hzv) / hn)
            rx, ry, rz = R[0] - x, R[1] - y, R[2] - z
            rn = math.sqrt(rx * rx + ry * ry + rz * rz)
            fr = max(0.0, 1.0 + (nx * dx + ny * dy + nz * dz))
            rimv = fr ** 2.2 * max(0.0, (nx * rx + ny * ry + nz * rz) / rn + 0.35)
            cr = cg = cb = 0.0
            spec = 0.0
            if mat == 1 or mat == 5:
                f = fbm(hx * 2.6 + 11, hy * 2.6, hz * 2.6)
                vein = abs(noise(hx * 5.0 + 4 * f, hy * 4.0, hz * 5.0 + 9) - 0.5)
                vein = math.exp(-(vein / 0.022) ** 2) * (0.35 + 0.65 * noise(hx * 2, hy * 2 + 5, 3.0))
                cr, cg, cb = 0.62 - 0.36 * f, 0.58 - 0.40 * f, 0.52 - 0.34 * f
                cr, cg, cb = cr * (1 - 0.34 * vein), cg * (1 - 0.30 * vein), cb * (1 - 0.12 * vein)
                if on_hand:
                    hy -= 50.0                                                       # no eye sockets on a hand
                rs = math.sqrt((abs(hx) - 0.262) ** 2 + ((hy - 0.10) * 0.9) ** 2)
                dk = math.exp(-(rs / 0.27) ** 4)                                     # bruised around the eyes
                cr, cg, cb = cr * (1 - 0.62 * dk), cg * (1 - 0.74 * dk), cb * (1 - 0.66 * dk)
                cy_ = -0.63 - 0.40 * op
                m_ = ell(hx, hy - 0.10 * (hx / 0.33) ** 2 * (1 - 0.6 * op), hz, 0.0, cy_, 0.62, 0.30 + 0.05 * op, 0.016 + 0.47 * op, 0.40)
                if hz > -0.1 and hz < 1.1 and not on_hand:
                    gum = math.exp(-(max(0.0, m_) / 0.028) ** 2)                         # raw, wet edge; black inside
                    deep = min(1.0, max(0.0, (0.60 - hz) / 0.16)) * gum
                    k = 1 - 0.96 * deep
                    cr, cg, cb = cr * (1 - 0.45 * gum) * k, cg * (1 - 0.80 * gum) * k, cb * (1 - 0.78 * gum) * k
                if hy < -0.75 and hz < 0.12 and not on_hand:                                          # the neck stays in the dark
                    cr, cg, cb = cr * 0.34, cg * 0.31, cb * 0.31
                grime = max(0.0, fbm(hx * 4 + 2, hy * 1.6, hz * 4 + 6) - 0.50) * 2.6
                cr, cg, cb = cr * (1 - 0.7 * grime), cg * (1 - 0.8 * grime), cb * (1 - 0.8 * grime)
                spec = 0.30 * ndh ** 38 + 0.10 * ndh ** 9
                if on_hand:                                # the hand: filthy fingertips
                    q = min(1.0, max(0.0, 0.15 + 0.9 * f + 0.7 * (z - 1.0)))
                    cr, cg, cb = cr * (0.62 - 0.35 * q), cg * (0.58 - 0.36 * q), cb * (0.56 - 0.34 * q)
                if mat == 5:
                    cr, cg, cb = 0.20, 0.17, 0.15
            elif mat == 2:
                f = fbm(x * 2.0, y * 2.0, z * 2.0 + 4)
                k = 0.55 + 0.8 * f
                k *= 0.30 + 0.70 * math.exp(-((y + 1.0) / 1.5) ** 2)
                cr, cg, cb = 0.040 * k, 0.050 * k, 0.092 * k                          # your navy hoodie, soaked
                wet = max(0.0, noise(x * 1.6, y * 0.9, 8.0) - 0.45)
                cr, cg, cb = cr * (1 - wet), cg * (1 - wet), cb * (1 - wet)
                spec = 0.05 * ndh ** 12 + 0.10 * wet * ndh ** 30
            elif mat == 3:
                f = noise(hx * 30, hy * 9, hz * 30)
                cr, cg, cb = 0.72 - 0.20 * f, 0.64 - 0.24 * f, 0.46 - 0.22 * f
                spec = 0.55 * ndh ** 50
            elif mat == 6:
                cr, cg, cb = 0.020, 0.018, 0.018
                spec = 0.22 * ndh ** 14
            else:
                cr = cg = cb = 0.004
                spec = 0.5 * ndh ** 90
            lit = key * fall * (0.93 * wrap * sh + 0.012) * (0.35 + 0.65 * ao) + 0.010 * ao
            sp = key * fall * spec * sh * (0.3 + 0.7 * ao)
            r_ = rim * rimv * (0.25 + 0.75 * ao)
            red = max(0.0, 0.035 * (1 - abs(ndl) * 3)) * sh if mat == 1 else 0.0       # light bleeding through skin
            cR = (cr * lit + sp) * 0.80 + cr * red * key + r_ * 1.00 * (0.25 + cr)
            cG = (cg * lit + sp) * 0.92 + r_ * 0.80 * (0.25 + cg)
            cB = (cb * lit + sp) * 1.12 + r_ * 0.34 * (0.25 + cb)
            if mat == 4:                                                             # a pin of light, always on you
                exx = abs(hx) - 0.246
                gl = math.exp(-((exx / 0.011) ** 2 + ((hy - 0.090) / 0.011) ** 2)) * min(1.0, key * 1.5)
                cR += 0.9 * gl
                cG += 1.0 * gl
                cB += 1.1 * gl
            out[j, i, 0], out[j, i, 1], out[j, i, 2], out[j, i, 3] = cR, cG, cB, 1.0
    return out


def render(w=1080, h=1920, open=0.0, tilt=0.0, yaw=0.0, dist=4.6, camy=-0.45, foc=0.92, key=1.0, rim=0.5, hand=0.0, ss=0.6, az=0.0):
    """ss: internal resolution (1 = full). Returns an RGBA image, w x h."""
    iw, ih = int(w * ss), int(h * ss)
    o = trace(iw, ih, float(open), float(tilt), float(yaw), float(dist), float(camy), float(foc), float(key), float(rim), float(hand), float(az))
    c = np.clip(o[..., :3], 0, None)
    c = 1 - np.exp(-c * 1.55)
    c = np.clip(c, 0, 1) ** (1 / 1.9)
    a = np.dstack([c, np.clip(o[..., 3:], 0, 1)])
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "_cr")


def get(**kw):
    """render() with a cache on disk (out/_cr): the shots are drawn once, then only composited."""
    kw = {k: round(float(v), 4) for k, v in sorted(kw.items())}      # az only appears in the name when used
    path = os.path.join(CACHE, "_".join("%s%g" % (k, v) for k, v in kw.items()) + ".png")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        tmp = path + ".%d.tmp" % os.getpid()
        render(**kw).save(tmp, "PNG")
        os.replace(tmp, path)
    return Image.open(path).convert("RGBA")


if __name__ == "__main__":
    import sys
    import time
    out = sys.argv[1]
    sh = Image.new("RGB", (2160, 1280), (10, 10, 12))
    for i, kw in enumerate((dict(dist=3.9, key=0.75), dict(open=0.4, tilt=0.26, dist=3.7, hand=0.6, key=0.75), dict(open=1.0, tilt=-0.10, dist=3.3, hand=1.0, camy=-0.6, key=0.75))):
        t0 = time.time()
        im = render(720, 1280, ss=0.8, **kw)
        print(kw, round(time.time() - t0, 1), "s")
        sh.paste(im, (720 * i, 0), im)
    sh.save(out)
