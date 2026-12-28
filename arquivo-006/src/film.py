"""From rendered keys (4 to 12 a second, one layer per lamp) to 30 fps: temporal gathering, denoising, motion-vector
interpolation with a real shutter, lamps dimmed in linear light, haze, torch beam, dust."""
import ctypes
import glob
import math
import os

import numba as nb
import numpy as np
import OpenEXR

KEYS = os.environ.get("KEYS", "/tmp/claude-0/s/680331245458/scratchpad/keys")
BL = "/opt/bl/v/lib/python3.13/site-packages/bpy/lib/"
nb.set_num_threads(int(os.environ.get("NT", "4")))


# ============================================================================ OIDN (the library that ships with Blender)
class Oidn:
    def __init__(self):
        for n in ("libtbb.so.12", "libOpenImageDenoise_core.so.2.5.0", "libOpenImageDenoise.so.2"):
            self.L = ctypes.CDLL(BL + n, mode=ctypes.RTLD_GLOBAL)
        L, P, C, Z = self.L, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t
        L.oidnNewDevice.restype, L.oidnNewDevice.argtypes = P, [ctypes.c_int]
        L.oidnCommitDevice.argtypes = [P]
        L.oidnNewFilter.restype, L.oidnNewFilter.argtypes = P, [P, C]
        L.oidnSetSharedFilterImage.argtypes = [P, C, P, ctypes.c_int, Z, Z, Z, Z, Z]
        L.oidnSetFilterBool.argtypes = [P, C, ctypes.c_bool]
        L.oidnCommitFilter.argtypes = L.oidnExecuteFilter.argtypes = L.oidnReleaseFilter.argtypes = [P]
        L.oidnGetDeviceError.argtypes = [P, ctypes.POINTER(C)]
        self.d = L.oidnNewDevice(1)
        L.oidnCommitDevice(self.d)

    def __call__(self, col, alb=None, nor=None, hdr=True, clean=False):
        h, w = col.shape[:2]
        out = np.zeros((h, w, 3), np.float32)
        f = self.L.oidnNewFilter(self.d, b"RT")
        keep = []
        for n, a in ((b"color", col), (b"albedo", alb), (b"normal", nor), (b"output", out)):
            if a is None:
                continue
            if n != b"output":
                a = np.ascontiguousarray(a, np.float32)
            keep.append(a)
            self.L.oidnSetSharedFilterImage(f, n, a.ctypes.data_as(ctypes.c_void_p), 3, w, h, 0, 0, 0)
        self.L.oidnSetFilterBool(f, b"hdr", hdr)
        self.L.oidnSetFilterBool(f, b"cleanAux", clean)
        self.L.oidnCommitFilter(f)
        self.L.oidnExecuteFilter(f)
        e = ctypes.c_char_p()
        if self.L.oidnGetDeviceError(self.d, ctypes.byref(e)):
            raise RuntimeError(e.value)
        self.L.oidnReleaseFilter(f)
        return out


# ============================================================================ keys
def read(path):
    """{'z','vec','alb','nor', groups: {...}}"""
    out = {"g": {}}
    with OpenEXR.File(path, separate_channels=True) as f:
        ch = {k: v.pixels for p in range(len(f.parts)) for k, v in f.channels(p).items()}
    get = lambda p, cs: np.dstack([np.asarray(ch[p + "." + c], np.float32) for c in cs])
    pre = sorted({k.rsplit(".", 1)[0] for k in ch})
    for p in pre:
        n = p.split(".")[-1]
        if n.startswith("Combined_"):
            out["g"][n[9:]] = get(p, "RGB")
        elif n in ("Depth", "Z"):
            c = [k for k in ch if k.startswith(p + ".")][0]
            out["z"] = np.asarray(ch[c], np.float32)
        elif n == "Vector":
            out["vec"] = get(p, "XYZW")
        elif n == "Denoising Albedo":
            out["alb"] = get(p, "RGB")
        elif n == "Denoising Normal":
            out["nor"] = get(p, "XYZ")
    return out


@nb.njit(parallel=True, fastmath=True, cache=True)
def gather(acc, wt, src, zs, zd, flow, ad, as_):
    """Add a neighbouring key, moved along the motion vectors, wherever it still sees the same surface."""
    h, w, c = acc.shape
    for y in nb.prange(h):
        for x in range(w):
            u, v = x + flow[y, x, 0], y + flow[y, x, 1]
            if u < 0 or v < 0 or u > w - 1.001 or v > h - 1.001:
                continue
            i, j = int(u + 0.5), int(v + 0.5)
            if abs(zs[j, i] - zd[y, x]) > 0.06 * zd[y, x] + 0.03:
                continue
            e = abs(ad[y, x, 0] - as_[j, i, 0]) + abs(ad[y, x, 1] - as_[j, i, 1]) + abs(ad[y, x, 2] - as_[j, i, 2])
            if e > 0.10:
                continue
            i0, j0 = int(u), int(v)
            fu, fv = u - i0, v - j0
            for k in range(c):
                acc[y, x, k] += (src[j0, i0, k] * (1 - fu) + src[j0, i0 + 1, k] * fu) * (1 - fv) + (src[j0 + 1, i0, k] * (1 - fu) + src[j0 + 1, i0 + 1, k] * fu) * fv
            wt[y, x] += 1.0


@nb.njit(parallel=True, fastmath=True, cache=True)
def despeck(a):
    """A pixel brighter than anything around it (by far) is one lucky ray, not light."""
    h, w, c = a.shape
    o = a.copy()
    for y in nb.prange(h):
        for x in range(w):
            for g in range(0, c, 3):
                m1 = m2 = s = 0.0
                n = 0
                for j in range(max(0, y - 2), min(h, y + 3)):
                    for i in range(max(0, x - 2), min(w, x + 3)):
                        if i == x and j == y:
                            continue
                        q = a[j, i, g] + a[j, i, g + 1] + a[j, i, g + 2]
                        s += q
                        n += 1
                        if q > m1:
                            m1, m2 = q, m1
                        elif q > m2:
                            m2 = q
                q = a[y, x, g] + a[y, x, g + 1] + a[y, x, g + 2]
                lim = max(m2 * 1.05, 3.0 * s / n) + 0.004
                if q > lim:
                    for k in range(3):
                        o[y, x, g + k] *= lim / q
    return o


def vectors(v, first, last):
    """Pixel displacement to the previous and to the next key (x right, y down)."""
    p = np.dstack([-v[..., 0], v[..., 1]])
    n = np.dstack([v[..., 2], -v[..., 3]])
    p, n = SIGN[0] * p, SIGN[1] * n
    if first:
        p = -n
    if last:
        n = -p
    return p.astype(np.float32), n.astype(np.float32)


SIGN = [-1.0, -1.0]        # measured against the albedo of the neighbouring keys


def develop_shot(d, keep_raw=False, dn=None, reach=1):
    """raw exr of a shot -> npz (float16) per key. Denoise every key alone first (mixing the raw neighbours in ties the
    noise of near pixels together, and the denoiser then takes it for texture); steady the clean pictures afterwards."""
    fs = sorted(glob.glob(d + "/k*.exr"))
    dn = dn or Oidn()
    cache = {}

    def clean(j):
        if j not in cache:
            k = read(fs[j])
            alb = dn(np.clip(k["alb"], 0, 1), hdr=False)
            k["names"] = sorted(k["g"])
            k["d"] = np.dstack([dn(despeck(np.ascontiguousarray(k["g"][n].astype(np.float32))), alb, k["nor"]) for n in k["names"]])
            del k["g"]
            cache[j] = k
        return cache[j]
    for i, f in enumerate(fs):
        for j in [j for j in cache if j < i - reach]:
            del cache[j]
        k = clean(i)
        pv, nx = vectors(k["vec"], i == 0, i == len(fs) - 1)
        acc, wt = 2.0 * np.ascontiguousarray(k["d"]), np.full(k["z"].shape, 2.0, np.float32)
        for j, fl in ((i - 1, pv), (i + 1, nx)):
            if reach and 0 <= j < len(fs):
                q = clean(j)
                gather(acc, wt, np.ascontiguousarray(q["d"]), q["z"], k["z"], fl, k["alb"], q["alb"])
        acc /= wt[..., None]
        np.savez(f[:-4] + ".npz", z=np.minimum(k["z"], 6e4).astype(np.float16), pv=pv.astype(np.float16), nx=nx.astype(np.float16),
                 **{"g_" + n: acc[..., 3 * q:3 * q + 3].astype(np.float16) for q, n in enumerate(k["names"])})
    if not keep_raw:
        for f in fs:
            os.remove(f)


# ============================================================================ in-betweens
@nb.njit(fastmath=True, cache=True)
def _cub(t):
    a = -0.5
    return (a * (t ** 3 - 2 * t ** 2 + t), (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1, -(a + 2) * t ** 3 + (2 * a + 3) * t ** 2 - a * t, a * (t ** 2 - t ** 3))


@nb.njit(parallel=True, fastmath=True, cache=True)
def near_flow(z, r):
    """For each pixel, where the closest surface in the neighbourhood is (edges move with what is in front)."""
    h, w = z.shape
    o = np.zeros((h, w, 2), np.int16)
    for y in nb.prange(h):
        for x in range(w):
            b, bi, bj = z[y, x] * 0.93, x, y
            for dy in range(-r, r + 1, 2):
                for dx in range(-r, r + 1, 2):
                    i, j = x + dx, y + dy
                    if 0 <= i < w and 0 <= j < h and z[j, i] < b:
                        b, bi, bj = z[j, i], i, j
            o[y, x, 0], o[y, x, 1] = bi, bj
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def warp(out, wt, zo, img, z, pv, nx, nf, s, w0, M, W, H):
    """Backward: for every output pixel solve q + d(q, s) = p, then read img at q (bicubic). M: output -> key pixels (2x3)."""
    h, w = z.shape
    for y in nb.prange(H):
        for x in range(W):
            px = M[0, 0] * x + M[0, 1] * y + M[0, 2]
            py = M[1, 0] * x + M[1, 1] * y + M[1, 2]
            best, bu, bv = 1e9, px, py
            for attempt in range(2):
                i, j = min(max(int(px + 0.5), 0), w - 1), min(max(int(py + 0.5), 0), h - 1)
                if attempt == 0:
                    i, j = nf[j, i, 0], nf[j, i, 1]
                u, v = px, py
                e = 1e9
                for it in range(5):
                    dx = s * (nx[j, i, 0] - pv[j, i, 0]) * 0.5 + s * s * (nx[j, i, 0] + pv[j, i, 0]) * 0.5
                    dy = s * (nx[j, i, 1] - pv[j, i, 1]) * 0.5 + s * s * (nx[j, i, 1] + pv[j, i, 1]) * 0.5
                    e = abs(u + dx - px) + abs(v + dy - py) if it else 1e9
                    if e < 0.15:
                        break
                    u, v = px - dx, py - dy
                    i, j = min(max(int(u + 0.5), 0), w - 1), min(max(int(v + 0.5), 0), h - 1)
                if e < best - 0.3:
                    best, bu, bv = e, u, v
                if best < 0.6:
                    break
            k = w0 * (1.0 if best < 0.8 else max(0.004, math.exp(-best)))
            u, v = bu, bv
            if u < 0 or v < 0 or u > w - 1 or v > h - 1:
                k *= 0.02
            u, v = min(max(u, 1.0), w - 2.001), min(max(v, 1.0), h - 2.001)
            i, j = int(u), int(v)
            cx, cy = _cub(u - i), _cub(v - j)
            for c in range(3):
                a, lo, hi = 0.0, 1e9, -1e9
                for m in range(4):
                    jj = min(max(j - 1 + m, 0), h - 1)
                    for n in range(4):
                        q = img[jj, min(max(i - 1 + n, 0), w - 1), c]
                        a += q * cx[n] * cy[m]
                        if 0 < m < 3 and 0 < n < 3:
                            lo, hi = min(lo, q), max(hi, q)
                r = (hi - lo) * 0.25
                out[y, x, c] += k * min(max(a, lo - r), hi + r)
            zo[y, x] += k * z[min(int(v + 0.5), h - 1), min(int(u + 0.5), w - 1)]
            wt[y, x] += k


@nb.njit(cache=True)
def nearest(b):
    """For every pixel of the mask, (about) the closest one outside it: two sweeps handing the address along."""
    h, w = b.shape
    J, I = np.full((h, w), -9999, np.int32), np.full((h, w), -9999, np.int32)
    for y in range(h):
        for x in range(w):
            if not b[y, x]:
                J[y, x], I[y, x] = y, x
    for sw in range(2):
        g = 1 if sw == 0 else -1
        for yy in range(h):
            y = yy if sw == 0 else h - 1 - yy
            for g2 in (g, -g):
                for xx in range(w):
                    x = xx if g2 == 1 else w - 1 - xx
                    d = (J[y, x] - y) ** 2 + (I[y, x] - x) ** 2
                    for dy, dx in ((0, -g2), (-g, 0), (-g, -g2), (-g, g2)):
                        j, i = y + dy, x + dx
                        if 0 <= j < h and 0 <= i < w and J[j, i] >= 0:
                            e = (J[j, i] - y) ** 2 + (I[j, i] - x) ** 2
                            if e < d:
                                d, J[y, x], I[y, x] = e, J[j, i], I[j, i]
    return J, I


class Clip:
    """The keys of one shot, at times ks."""

    def __init__(self, d, ks, cam=None, empty=False):
        """cam(t): lets the sky, which comes without motion, turn with the camera. empty: nothing at all behind the things,
        so what is behind may simply move with whatever is nearest (or it eats the edges of all that moves fast)."""
        self.d, self.ks, self.c, self.cam, self.empty = d, list(ks), {}, cam, empty

    def behind(self, i, z, pv, nx):
        b = z > 5e4
        if not b.any() or b.all():
            return
        if self.empty:
            jy, jx = nearest(b)
            pv[b], nx[b] = pv[jy[b], jx[b]], nx[jy[b], jx[b]]
        elif self.cam:
            h, w = z.shape
            y, x = np.nonzero(b)
            c = self.cam(self.ks[i])
            f = h / 2 / math.tan(math.radians(c[3]) / 2)
            D = np.stack([(x + 0.5 - w / 2) / f, (h / 2 - y - 0.5) / f, -np.ones(len(x))], 1) @ look(*c[:3])
            fl = {}
            for j in (i - 1, i + 1):
                if 0 <= j < len(self.ks):
                    q = self.cam(self.ks[j])
                    e = D @ look(*q[:3]).T
                    g = h / 2 / math.tan(math.radians(q[3]) / 2)
                    fl[j] = np.stack([w / 2 - g * e[:, 0] / e[:, 2] - 0.5 - x, h / 2 + g * e[:, 1] / e[:, 2] - 0.5 - y], 1)
            if fl:
                pv[b] = fl[i - 1] if i - 1 in fl else -fl[i + 1]
                nx[b] = fl[i + 1] if i + 1 in fl else -fl[i - 1]

    def key(self, i):
        if i not in self.c:
            f = np.load(self.d + "/k%04d.npz" % i)
            z = f["z"].astype(np.float32)
            pv, nx = f["pv"].astype(np.float32), f["nx"].astype(np.float32)
            self.behind(i, z, pv, nx)
            self.c[i] = dict(z=z, pv=pv, nx=nx, nf=near_flow(z, 4),
                             g={k[2:]: f[k].astype(np.float32) for k in f.files if k.startswith("g_")})
            for k in [k for k in self.c if abs(k - i) > 2]:
                del self.c[k]
        return self.c[i]

    def frame(self, t, gains, M, size, shutter=1 / 60, fog=None, maxsub=10):
        """Linear picture and depth at time t. gains: {group: rgb}; M(t) -> output to key pixel matrix."""
        W, H = size
        ks = self.ks
        out, wt, zo = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
        cur = np.clip(np.searchsorted(ks, t, "right") - 1, 0, max(0, len(ks) - 2))
        need = {}
        def lit(i):
            if i not in need:
                k = self.key(i)
                a = np.zeros(k["z"].shape + (3,), np.float32)
                for n, g in k["g"].items():
                    gg = np.asarray(gains.get(n, 0.0), np.float32)
                    if np.any(gg):
                        a += g * gg
                if fog:
                    dens, col = fog
                    f = 1 - np.exp(-dens * np.minimum(k["z"], 40.0))
                    a = a * (1 - f[..., None] * 0.6) + f[..., None] * np.asarray(col, np.float32)
                need[i] = a
            return need[i]
        if len(ks) == 1:
            sub = [t]
        else:
            k = self.key(cur)
            dt = ks[cur + 1] - ks[cur]
            mv = np.percentile(np.abs(k["nx"]).max(-1), 90) * shutter / dt * W / k["z"].shape[1]
            n = int(np.clip(mv / 1.4, 1, maxsub))
            sub = [t + (q + 0.5) / n * shutter - shutter / 2 for q in range(n)]
        for ts in sub:
            m = np.asarray(M(ts), np.float32)
            if len(ks) == 1:
                k = self.key(0)
                warp(out, wt, zo, lit(0), k["z"], k["pv"], k["nx"], k["nf"], 0.0, 1.0, m, W, H)
                continue
            i = int(np.clip(np.searchsorted(ks, ts, "right") - 1, 0, len(ks) - 2))
            s = float(np.clip((ts - ks[i]) / (ks[i + 1] - ks[i]), 0, 1))
            for j, sj, w0 in ((i, s, 1 - s), (i + 1, s - 1, s)):
                if w0 > 0.002:
                    k = self.key(j)
                    warp(out, wt, zo, lit(j), k["z"], k["pv"], k["nx"], k["nf"], sj, w0, m, W, H)
        wt = np.maximum(wt, 1e-6)
        return out / wt[..., None], zo / wt


# ============================================================================ camera in numbers
def look(loc, target, roll=0.0):
    """Rows: right, up, back."""
    loc, target = np.asarray(loc, float), np.asarray(target, float)
    b = loc - target
    b /= np.linalg.norm(b)
    r = np.cross([0, 0, 1.0], b)
    r /= np.linalg.norm(r)
    u = np.cross(b, r)
    a = math.radians(roll)
    return np.stack([r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a), b])


def project(P, cam, w, h):
    """World points to key pixels and depth."""
    loc, tgt, roll, fov = cam[:4]
    q = (np.asarray(P, float) - np.asarray(loc, float)) @ look(loc, tgt, roll).T
    f = h / 2 / math.tan(math.radians(fov) / 2)
    d = -q[..., 2]
    dd = np.where(np.abs(d) < 1e-4, 1e-4, d)
    return w / 2 + f * q[..., 0] / dd - 0.5, h / 2 - f * q[..., 1] / dd - 0.5, d


@nb.njit(parallel=True, fastmath=True, cache=True)
def beam(z, R, loc, f, w, h, p0, dr, cosa, reach, sx, sy, W, H):
    """Light scattered by the air inside a torch cone, integrated along every pixel's ray up to what it hits."""
    o = np.zeros((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            u, v = (x + 0.5) * sx, (y + 0.5) * sy
            a, b = (u - w / 2) / f, -(v - h / 2) / f
            d0 = R[0, 0] * a + R[1, 0] * b - R[2, 0]
            d1 = R[0, 1] * a + R[1, 1] * b - R[2, 1]
            d2 = R[0, 2] * a + R[1, 2] * b - R[2, 2]
            zz = min(z[min(int(v), h - 1), min(int(u), w - 1)], reach)
            n = 40
            s = 0.0
            jt = ((x * 0.754877 + y * 0.569840) % 1.0)
            for k in range(n):
                t = zz * (k + jt) / n
                q0, q1, q2 = loc[0] + d0 * t - p0[0], loc[1] + d1 * t - p0[1], loc[2] + d2 * t - p0[2]
                r = math.sqrt(q0 * q0 + q1 * q1 + q2 * q2) + 1e-6
                c = (q0 * dr[0] + q1 * dr[1] + q2 * dr[2]) / r
                if c > cosa:
                    e = (c - cosa) / (1 - cosa)
                    s += min(1.0, e * 1.8) * (0.35 + 0.65 * e * e) / (r * r + 0.06)
            o[y, x] = s * zz / n
    return o


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease(t, t0, t1, a=0.0, b=1.0, fn=smooth):
    return a + (b - a) * fn((t - t0) / max(1e-6, t1 - t0))


def wob(t, seed, f=1.0):
    """Smooth noise in about [-1, 1]."""
    r = np.random.default_rng(seed)
    p, k = r.uniform(0, 6.28, 5), np.array([0.7, 1.13, 1.91, 3.07, 5.3]) * f
    return float((np.sin(t * k * 2 * math.pi * 0.5 + p) * np.array([0.42, 0.30, 0.18, 0.08, 0.04])).sum())
