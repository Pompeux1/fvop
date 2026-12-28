"""Water made after the render: the river comes out of Blender as a still mirror; here every pixel of it gets a normal from moving
waves and rings, and looks up what the mirror shows in the direction it now reflects. Also low mist, light shafts, the view from below."""
import math

import numba as nb
import numpy as np


def waves(seed=3, n=16, lo=0.16, hi=3.2, slope=0.022, wind=100.0):
    r = np.random.default_rng(seed)
    out = []
    for i in range(n):
        lam = lo * (hi / lo) ** (i / (n - 1)) * r.uniform(0.85, 1.15)
        k = 2 * math.pi / lam
        a = math.radians(wind + r.normal(0, 48))
        om = math.sqrt(9.81 * k + 7.3e-5 * k ** 3) * 0.55
        s = slope * (0.55 + 0.6 * r.random()) * (lam / 1.0) ** 0.12
        out.append((k * math.cos(a), k * math.sin(a), om, s, r.uniform(0, 6.28)))
    return np.array(out, np.float64)


W0 = waves()


def _tile():
    r = np.random.default_rng(5)
    from PIL import Image
    a = np.zeros((256, 256), np.float32)
    for o in (4, 8, 16, 32):
        g = np.tile(r.random((o, o)).astype(np.float32), (3, 3))
        a += np.asarray(Image.fromarray(g).resize((768, 768), Image.BICUBIC))[256:512, 256:512] / o ** 0.7
    return ((a - a.min()) / (a.max() - a.min())).astype(np.float32)


TILE = _tile()


@nb.njit(fastmath=True, cache=True)
def tex(T, u, v):
    n = T.shape[0]
    u, v = (u % 1.0) * n, (v % 1.0) * n
    i, j = int(u) % n, int(v) % n
    fu, fv = u - int(u), v - int(v)
    i1, j1 = (i + 1) % n, (j + 1) % n
    return (T[j, i] * (1 - fu) + T[j, i1] * fu) * (1 - fv) + (T[j1, i] * (1 - fu) + T[j1, i1] * fu) * fv


@nb.njit(fastmath=True, cache=True)
def slope_at(x, y, t, foot, Wv, rings, sea, T):
    sx = sy = lost = 0.0
    gust = 0.35 + 1.3 * tex(T, x * 0.055 + t * 0.010, y * 0.055 - t * 0.016)
    for i in range(Wv.shape[0]):
        kx, ky, om, s, ph = Wv[i, 0], Wv[i, 1], Wv[i, 2], Wv[i, 3], Wv[i, 4]
        k = math.sqrt(kx * kx + ky * ky)
        q = 0.45 * k * foot
        f = math.exp(-q * q)
        a = s * sea * gust
        c = a * f * math.cos(kx * x + ky * y - om * t + ph)
        sx += c * kx / k
        sy += c * ky / k
        lost += (a * (1 - f)) ** 2 * 0.5
    for i in range(rings.shape[0]):
        rx, ry, t0, amp, lam = rings[i, 0], rings[i, 1], rings[i, 2], rings[i, 3], rings[i, 4]
        age = t - t0
        if age <= 0 or age > 7:
            continue
        dx, dy = x - rx, y - ry
        r = math.sqrt(dx * dx + dy * dy) + 1e-4
        front = 0.62 * age * math.sqrt(lam / 0.3)
        wd = 0.10 + 0.16 * age + lam * 0.6
        e = (r - front) / wd
        if e > 2.5 or e < -4.0:
            continue
        env = math.exp(-e * e) if e > 0 else math.exp(-e * e * 0.35)
        q = 2 * math.pi / lam
        f = math.exp(-(0.45 * q * foot) ** 2)
        c = amp * env * f * math.exp(-age * 0.55) / math.sqrt(0.35 + r) * math.cos(q * (r - front))
        sx += c * dx / r
        sy += c * dy / r
    return sx, sy, math.sqrt(lost)


@nb.njit(parallel=True, fastmath=True, cache=True)
def ripple(out, img, z, M, Mi, R, loc, f, KW, KH, t, Wv, rings, sea, T, ns, seed):
    """R: rows right, up, back. M: picture -> key pixel, Mi: its inverse."""
    H, W = z.shape
    for y in nb.prange(H):
        for x in range(W):
            u, v = M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]
            a, b = (u + 0.5 - KW / 2) / f, -(v + 0.5 - KH / 2) / f
            d0, d1, d2 = R[0, 0] * a + R[1, 0] * b - R[2, 0], R[0, 1] * a + R[1, 1] * b - R[2, 1], R[0, 2] * a + R[1, 2] * b - R[2, 2]
            if d2 > -1e-4:
                continue
            tp = -loc[2] / d2
            if z[y, x] < tp * 0.975 - 0.015 or z[y, x] > tp * 1.12 + 0.05:
                continue
            px, py = loc[0] + d0 * tp, loc[1] + d1 * tp
            ln = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
            c0 = -d2 / ln
            foot = tp / f * (1.0 / max(c0, 0.02)) * 0.5
            sx, sy, lost = slope_at(px, py, t, foot, Wv, rings, sea, T)
            F0 = 0.02 + 0.98 * (1 - c0) ** 5
            r0 = r1 = r2 = 0.0
            h = (x * 73856093) ^ (y * 19349663) ^ (seed * 83492791)
            for s in range(ns):
                jx = jy = 0.0
                if lost > 1e-4:
                    h = (h * 1103515245 + 12345) & 0x7FFFFFFF
                    u1 = ((h >> 8) % 10007) / 10007.0 + 1e-4
                    h = (h * 1103515245 + 12345) & 0x7FFFFFFF
                    u2 = ((h >> 8) % 10007) / 10007.0
                    g = lost * math.sqrt(-2 * math.log(min(u1, 0.9999)))
                    jx, jy = g * math.cos(6.2832 * u2), g * math.sin(6.2832 * u2)
                ax, ay = sx + jx, sy + jy
                nl = 1.0 / math.sqrt(1 + ax * ax + ay * ay)
                n0, n1, n2 = -ax * nl, -ay * nl, nl
                dn = d0 * n0 + d1 * n1 + d2 * n2
                if dn > -0.004 * ln:
                    dn = -0.004 * ln
                e0, e1, e2 = d0 - 2 * dn * n0, d1 - 2 * dn * n1, d2 - 2 * dn * n2
                e2 = -max(e2, 0.004)                       # what the flat mirror shows in that direction
                q0, q1, q2 = R[0, 0] * e0 + R[0, 1] * e1 + R[0, 2] * e2, R[1, 0] * e0 + R[1, 1] * e1 + R[1, 2] * e2, -(R[2, 0] * e0 + R[2, 1] * e1 + R[2, 2] * e2)
                X, Y = float(x), float(y)
                if q2 > 0.05:
                    ku, kv = KW / 2 + f * q0 / q2 - 0.5, KH / 2 - f * q1 / q2 - 0.5
                    X2, Y2 = Mi[0, 0] * ku + Mi[0, 1] * kv + Mi[0, 2], Mi[1, 0] * ku + Mi[1, 1] * kv + Mi[1, 2]
                    k = 1.0
                    for tr in range(5):
                        X, Y = x + (X2 - x) * k, y + (Y2 - y) * k
                        if 0 <= X < W - 1.01 and 0 <= Y < H - 1.01:
                            i, j = int(X + 0.5), int(Y + 0.5)
                            uu, vv = M[0, 0] * i + M[0, 1] * j + M[0, 2], M[1, 0] * i + M[1, 1] * j + M[1, 2]
                            aa, bb = (uu + 0.5 - KW / 2) / f, -(vv + 0.5 - KH / 2) / f
                            dz = R[0, 2] * aa + R[1, 2] * bb - R[2, 2]
                            if dz < -1e-4:
                                tt = -loc[2] / dz
                                if tt * 0.975 - 0.015 <= z[j, i] <= tt * 1.12 + 0.05:
                                    break
                        k *= 0.5
                    else:
                        X, Y = float(x), float(y)
                i, j = min(int(X), W - 2), min(int(Y), H - 2)
                fu, fv = X - i, Y - j
                c1 = -dn / ln
                fr = (0.02 + 0.98 * (1 - min(c1, 1.0)) ** 5) / F0
                fr = min(max(fr, 0.35), 2.4)
                for c in range(3):
                    q = ((img[j, i, c] * (1 - fu) + img[j, i + 1, c] * fu) * (1 - fv) + (img[j + 1, i, c] * (1 - fu) + img[j + 1, i + 1, c] * fu) * fv) * fr
                    if c == 0:
                        r0 += q
                    elif c == 1:
                        r1 += q
                    else:
                        r2 += q
            out[y, x, 0], out[y, x, 1], out[y, x, 2] = r0 / ns, r1 / ns, r2 / ns


@nb.njit(parallel=True, fastmath=True, cache=True)
def mist(z, M, R, loc, f, KW, KH, t, dens, hgt, reach, T, q):
    """How much low mist lies between the eye and the picture (0..1), one value per q x q pixels."""
    H, W = z.shape[0] // q, z.shape[1] // q
    o = np.zeros((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            X, Y = (x + 0.5) * q, (y + 0.5) * q
            u, v = M[0, 0] * X + M[0, 1] * Y + M[0, 2], M[1, 0] * X + M[1, 1] * Y + M[1, 2]
            a, b = (u + 0.5 - KW / 2) / f, -(v + 0.5 - KH / 2) / f
            d0, d1, d2 = R[0, 0] * a + R[1, 0] * b - R[2, 0], R[0, 1] * a + R[1, 1] * b - R[2, 1], R[0, 2] * a + R[1, 2] * b - R[2, 2]
            ln = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
            zz = min(z[int(Y), int(X)], reach)
            s = 0.0
            n = 18
            jt = (x * 0.754877 + y * 0.569840) % 1.0
            for k in range(n):
                g = (k + jt) / n
                p = zz * g * g
                ds = zz * 2 * g / n * ln
                hz = loc[2] + d2 * p
                if hz < -0.05:
                    continue
                wx, wy = loc[0] + d0 * p, loc[1] + d1 * p
                m = tex(T, wx * 0.045 + t * 0.012 + hz * 0.05, wy * 0.045 - t * 0.006) * 0.65 + tex(T, wx * 0.13 - t * 0.02, wy * 0.13 + hz * 0.22) * 0.35
                m = max(0.0, (m - 0.28) * 1.9)
                s += dens * math.exp(-max(hz, 0.0) / hgt) * m * ds
            o[y, x] = 1 - math.exp(-s)
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def deep(out, a, z, M, R, loc, f, KW, KH, t, col, dens, sun, light, T, ns, dark):
    """Seen from under the water: extinction, green gloom that darkens downwards, light shafts, and the bright rippling lid above (z = 0)."""
    H, W = z.shape
    for y in nb.prange(H):
        for x in range(W):
            u, v = M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]
            aa, bb = (u + 0.5 - KW / 2) / f, -(v + 0.5 - KH / 2) / f
            d0, d1, d2 = R[0, 0] * aa + R[1, 0] * bb - R[2, 0], R[0, 1] * aa + R[1, 1] * bb - R[2, 1], R[0, 2] * aa + R[1, 2] * bb - R[2, 2]
            ln = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
            zz = z[y, x]
            c0, c1, c2 = a[y, x, 0], a[y, x, 1], a[y, x, 2]
            if d2 > 1e-3:
                tp = -loc[2] / d2
                if tp < zz:
                    zz = tp
                    px, py = loc[0] + d0 * tp, loc[1] + d1 * tp
                    w = tex(T, px * 0.55 + t * 0.05, py * 0.55 - t * 0.035) + 0.7 * tex(T, px * 1.5 - t * 0.09, py * 1.5 + t * 0.07)
                    cs = d2 / ln
                    s = 1.0 / (1.0 + math.exp(-((cs - 0.62) * 9 + (w - 0.85) * 4.5)))
                    k = light * (0.10 + 1.5 * s * (0.5 + w * w))
                    c0, c1, c2 = k * col[0] * 9, k * col[1] * 9, k * col[2] * 9
            dist = min(zz, 30.0) * ln
            n = ns
            jt = ((x * 0.754877 + y * 0.569840) + t * 7.31) % 1.0
            s = 0.0
            for k in range(n):
                p = min(dist, 9.0) * (k + jt) / n
                hz = loc[2] + d2 / ln * p
                if hz > 0:
                    break
                wx, wy = loc[0] + d0 / ln * p + sun[0] * hz, loc[1] + d1 / ln * p + sun[1] * hz
                g = tex(T, wx * 0.42 + t * 0.016, wy * 0.42 - t * 0.012) * 0.6 + tex(T, wx * 1.1 - t * 0.03, wy * 1.1 + t * 0.022) * 0.4
                g = max(0.0, g - 0.46) * 5.0
                s += g * g * math.exp(hz * 0.55) * math.exp(-dens * p)
            s = s * min(dist, 9.0) / n * light
            up = 0.5 + 0.5 * d2 / ln
            am = (1 - math.exp(-dens * dist)) * (dark + 0.9 * up * up * up) * math.exp(loc[2] * 0.30) * light
            e = math.exp(-dens * dist)
            out[y, x, 0] = c0 * e ** 1.7 + col[0] * (am + 0.55 * s)
            out[y, x, 1] = c1 * e + col[1] * (am + 0.55 * s)
            out[y, x, 2] = c2 * e ** 1.12 + col[2] * (am + 0.55 * s)
