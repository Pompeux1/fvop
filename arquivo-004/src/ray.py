"""BACKROOMS: a small numpy raycaster for the first-person preview.

Grid world (1 cell = 1 unit, walls 1 unit tall), textured walls / carpet / ceiling tiles, ceiling
light panels that can flicker or die one by one (a per-frame lightmap), distance fog, wet decals on
the carpet, a door, billboard sprites with a z-buffer, camera pitch (y-shearing) and height.
Renders at RW x RH and is upscaled by the scene code.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RW, RH = 720, 1280
LRES = 8                     # lightmap texels per cell
DRES = 64                    # decal texels per cell
rng0 = np.random.default_rng(404)


# ============================================================================ procedural textures
def _noise(n, scale, seed):
    """Smooth value noise, n x n, features about `scale` px."""
    r = np.random.default_rng(seed)
    m = max(2, n // scale)
    g = r.random((m + 1, m + 1)).astype(np.float32)
    g[-1, :] = g[0, :]
    g[:, -1] = g[:, 0]
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((n + n // m, n + n // m), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:n, :n] / 255.0


def tex_wallpaper(n=256):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    base = np.array([222, 196, 102], np.float32)
    t = np.ones((n, n, 1), np.float32)
    stripe = ((x % 32) < 3).astype(np.float32)[..., None]
    t = t * (1 - 0.07 * stripe)
    # faint repeating diamonds
    dx = np.abs(((x + 16) % 32) - 16)
    dy = np.abs(((y + 0) % 40) - 20) * 0.8
    dia = ((dx + dy) > 13) & ((dx + dy) < 15)
    t = t * (1 - 0.05 * dia[..., None])
    t = t * (0.94 + 0.06 * rng0.random((n, n, 1), dtype=np.float32))
    stain = _noise(n, 64, 1)[..., None]
    t = t * (1 - 0.18 * np.clip((stain - 0.55) * 3, 0, 1))
    damp = np.clip((y / n - 0.72) * 3.0, 0, 1)[..., None] * (0.5 + 0.5 * _noise(n, 32, 2)[..., None])
    t = t * (1 - 0.25 * damp)
    col = t * base
    col[int(n * 0.94):] = np.array([118, 96, 52], np.float32) * (0.9 + 0.1 * rng0.random((n - int(n * 0.94), n, 1)))
    return np.clip(col, 0, 255).astype(np.float32)


def tex_carpet(n=128):
    base = np.array([166, 140, 64], np.float32)
    t = 0.84 + 0.16 * rng0.random((n, n, 1), dtype=np.float32)
    t = t * (0.95 + 0.05 * np.roll(rng0.random((n, n, 1), dtype=np.float32), 1, axis=1))
    return base * t


def tex_ceiling(n=128):
    y, x = np.mgrid[0:n, 0:n]
    base = np.array([206, 196, 156], np.float32)
    t = 0.93 + 0.07 * rng0.random((n, n, 1), dtype=np.float32)
    grid = (((x % (n // 2)) < 2) | ((y % (n // 2)) < 2))[..., None]
    t = np.where(grid, 0.62, t)
    t = t * (1 - 0.15 * np.clip((_noise(n, 32, 5)[..., None] - 0.6) * 4, 0, 1))
    return base * t


def tex_concrete(n=128, base=(96, 98, 104), seed=7):
    t = 0.8 + 0.2 * _noise(n, 24, seed)[..., None]
    t = t * (0.9 + 0.1 * rng0.random((n, n, 1), dtype=np.float32))
    return np.array(base, np.float32) * t


def tex_shelves(n=256):
    """Stockroom racking: grey uprights, orange beams, cardboard boxes."""
    im = Image.new("RGB", (n, n), (20, 20, 24))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(9)
    levels = [0.06, 0.36, 0.64, 0.92]
    for i in range(3):
        y0, y1 = int(levels[i] * n) + 6, int(levels[i + 1] * n)
        x = 10
        while x < n - 20:
            wbox = int(r.uniform(30, 60))
            hbox = int(r.uniform(0.55, 0.9) * (y1 - y0))
            c = tuple(int(v) for v in np.array([150, 112, 70]) * r.uniform(0.75, 1.05))
            d.rectangle((x, y1 - hbox, min(n - 12, x + wbox), y1), fill=c)
            d.line((x + wbox // 2, y1 - hbox, x + wbox // 2, y1 - hbox + 10), fill=(190, 170, 120), width=3)
            x += wbox + int(r.uniform(2, 8))
    for lv in levels:
        d.rectangle((0, int(lv * n), n, int(lv * n) + 6), fill=(196, 104, 40))
    for u in (0, n - 8):
        d.rectangle((u, 0, u + 8, n), fill=(120, 124, 132))
    return np.asarray(im, dtype=np.float32)


def tex_door(wall):
    """A plain metal door set into the wallpaper."""
    n = wall.shape[0]
    t = wall.copy()
    u0, u1, v0 = int(0.26 * n), int(0.74 * n), int(0.2 * n)
    t[v0:, u0 - 6:u1 + 6] = np.array([150, 132, 84], np.float32)
    t[v0 + 6:, u0:u1] = np.array([92, 86, 78], np.float32) * (0.92 + 0.08 * rng0.random((n - v0 - 6, u1 - u0, 1)))
    t[int(0.6 * n):int(0.64 * n), u1 - 30:u1 - 14] = np.array([200, 196, 180], np.float32)
    return t


# ============================================================================ world
class World:
    def __init__(self, grid, theme="yellow", lights=None, door_cells=()):
        self.grid = np.asarray(grid, np.int8)          # 0 empty, 1 wall, 2 door
        self.h, self.w = self.grid.shape
        self.theme = theme
        if theme == "yellow":
            wp = tex_wallpaper()
            self.tex = {1: wp, 2: tex_door(wp)}
            self.floor = tex_carpet()
            self.ceil = tex_ceiling()
            self.fog_col = np.array([46, 38, 16], np.float32)
            self.amb = 0.07
        else:  # stockroom
            self.tex = {1: tex_shelves(), 2: tex_concrete(256, (110, 110, 116))}
            self.floor = tex_concrete(128, (88, 90, 96), 11)
            self.ceil = tex_concrete(128, (40, 42, 48), 13)
            self.fog_col = np.array([8, 10, 14], np.float32)
            self.amb = 0.05
        self.lights = np.array(lights if lights is not None else [], np.float32).reshape(-1, 2)
        self.decal = np.ones((self.h * DRES, self.w * DRES), np.float32)     # 1 = dry, <1 = wet
        self.dark = []      # (cx, cy, radius_scale, x0, y0, x1, y1): light is suppressed inside the rect
        self.panel = (0.32, 0.18) if theme == "yellow" else (0.06, 0.42)

    # ---- lightmap (per frame, intensities per light)
    def lightmap(self, inten, radius=3.6):
        Lm = np.zeros((self.h * LRES, self.w * LRES), np.float32)
        r = int(radius * LRES)
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32) / LRES
        d2 = xx * xx + yy * yy
        k = (1.0 / (1.0 + d2 / 0.55)) * np.clip(1 - np.sqrt(d2) / radius, 0, 1) ** 1.5
        for (lx, ly), I in zip(self.lights, inten):
            if I <= 0.01:
                continue
            cx, cy = int(lx * LRES), int(ly * LRES)
            x0, y0 = cx - r, cy - r
            ax0, ay0 = max(0, x0), max(0, y0)
            ax1, ay1 = min(Lm.shape[1], x0 + 2 * r + 1), min(Lm.shape[0], y0 + 2 * r + 1)
            if ax1 <= ax0 or ay1 <= ay0:
                continue
            Lm[ay0:ay1, ax0:ax1] += I * k[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
        for (cx, cy, sc, x0, y0, x1, y1) in self.dark:
            a0, a1, b0, b1 = int(x0 * LRES), int(x1 * LRES), int(y0 * LRES), int(y1 * LRES)
            yy, xx = np.mgrid[b0:b1, a0:a1].astype(np.float32) / LRES
            Lm[b0:b1, a0:a1] *= np.exp(-np.hypot(xx - cx, yy - cy) / sc)
        return Lm


def _sample_L(Lm, x, y):
    h, w = Lm.shape
    xi = np.clip((x * LRES).astype(np.int32), 0, w - 1)
    yi = np.clip((y * LRES).astype(np.int32), 0, h - 1)
    return Lm[yi, xi]


def render(world, cam, inten, sprites=(), fogk=0.16, exposure=1.0):
    """cam: dict x, y, ang (rad), z (eye height 0..1), pitch (px), fov (deg). Returns uint8 RH x RW x 3."""
    px, py, ang = cam["x"], cam["y"], cam["ang"]
    camz = cam.get("z", 0.6)
    fov = math.radians(cam.get("fov", 52))
    hor = RH / 2 + cam.get("pitch", 0.0)
    dx, dy = math.cos(ang), math.sin(ang)
    pl = math.tan(fov / 2)
    plx, ply = -dy * pl, dx * pl
    f = (RW / 2) / pl
    Lm = world.lightmap(inten)

    camx = 2 * (np.arange(RW, dtype=np.float32) + 0.5) / RW - 1
    rdx = dx + plx * camx
    rdy = dy + ply * camx

    # ---------------- walls: vectorised DDA
    mx = np.full(RW, int(px), np.int32)
    my = np.full(RW, int(py), np.int32)
    ddx = np.abs(1 / np.where(rdx == 0, 1e-9, rdx))
    ddy = np.abs(1 / np.where(rdy == 0, 1e-9, rdy))
    stx = np.where(rdx < 0, -1, 1).astype(np.int32)
    sty = np.where(rdy < 0, -1, 1).astype(np.int32)
    sdx = np.where(rdx < 0, (px - mx) * ddx, (mx + 1.0 - px) * ddx)
    sdy = np.where(rdy < 0, (py - my) * ddy, (my + 1.0 - py) * ddy)
    hit = np.zeros(RW, bool)
    side = np.zeros(RW, np.int8)
    cell = np.zeros(RW, np.int8)
    for _ in range(80):
        act = ~hit
        if not act.any():
            break
        gox = act & (sdx < sdy)
        goy = act & ~gox
        sdx = np.where(gox, sdx + ddx, sdx)
        mx = np.where(gox, mx + stx, mx)
        sdy = np.where(goy, sdy + ddy, sdy)
        my = np.where(goy, my + sty, my)
        side = np.where(gox, 0, np.where(goy, 1, side)).astype(np.int8)
        inside = (mx >= 0) & (mx < world.w) & (my >= 0) & (my < world.h)
        v = np.where(inside, world.grid[np.clip(my, 0, world.h - 1), np.clip(mx, 0, world.w - 1)], 1)
        newhit = act & (v > 0)
        cell = np.where(newhit, v, cell).astype(np.int8)
        hit |= newhit
    perp = np.where(side == 0, sdx - ddx, sdy - ddy)
    perp = np.maximum(perp, 1e-3)
    wx = np.where(side == 0, py + perp * rdy, px + perp * rdx)
    wx = wx - np.floor(wx)
    flip = ((side == 0) & (rdx > 0)) | ((side == 1) & (rdy < 0))
    wx = np.where(flip, 1 - wx, wx)
    hx = px + perp * rdx
    hy = py + perp * rdy
    # light at the hit point, sampled a little in front of the wall
    back = 0.12
    Lw = _sample_L(Lm, hx - rdx / np.hypot(rdx, rdy) * back, hy - rdy / np.hypot(rdx, rdy) * back)
    top = hor - f * (1.0 - camz) / perp
    bot = hor + f * camz / perp

    Y = np.arange(RH, dtype=np.float32)[:, None]
    out = np.zeros((RH, RW, 3), np.float32)

    # ---------------- floor and ceiling (per pixel world coordinates)
    below = Y > hor + 0.5
    above = Y < hor - 0.5
    dist_f = np.where(below, f * camz / np.maximum(Y - hor, 0.5), 0)
    dist_c = np.where(above, f * (1.0 - camz) / np.maximum(hor - Y, 0.5), 0)
    dist = np.where(below, dist_f, dist_c)                                 # (RH, 1)
    dist = np.minimum(dist, 60.0)
    fx_ = px + dist * rdx[None, :]
    fy_ = py + dist * rdy[None, :]
    Lfc = _sample_L(Lm, fx_, fy_)
    # floor
    ft = world.floor
    n = ft.shape[0]
    tu = ((fx_ * 2) % 1 * n).astype(np.int32) % n
    tv = ((fy_ * 2) % 1 * n).astype(np.int32) % n
    fcol = ft[tv, tu]
    dec = world.decal[np.clip((fy_ * DRES).astype(np.int32), 0, world.decal.shape[0] - 1),
                      np.clip((fx_ * DRES).astype(np.int32), 0, world.decal.shape[1] - 1)]
    fl = world.amb + 0.95 * Lfc
    fcol = fcol * (fl * dec)[..., None] + ((1 - dec) * Lfc * 70)[..., None]      # wet = darker + a sheen
    # ceiling
    ct = world.ceil
    n = ct.shape[0]
    tu = ((fx_ * 2) % 1 * n).astype(np.int32) % n
    tv = ((fy_ * 2) % 1 * n).astype(np.int32) % n
    ccol = ct[tv, tu] * (world.amb * 0.8 + 0.6 * Lfc)[..., None]
    # light panels (emissive): nearest light centre
    if len(world.lights):
        cx_ = np.floor(fx_) + 0.5
        cy_ = np.floor(fy_) + 0.5
        pw, ph = world.panel
        key = {}
        for i, (lx, ly) in enumerate(world.lights):
            key[(int(lx), int(ly))] = i
        idx = np.full(fx_.shape, -1, np.int32)
        cxi, cyi = np.floor(fx_).astype(np.int32), np.floor(fy_).astype(np.int32)
        lid = np.full((world.h, world.w), -1, np.int32)
        for (ix, iy), i in key.items():
            if 0 <= ix < world.w and 0 <= iy < world.h:
                lid[iy, ix] = i
        idx = lid[np.clip(cyi, 0, world.h - 1), np.clip(cxi, 0, world.w - 1)]
        inp = (np.abs(fx_ - cx_) < pw) & (np.abs(fy_ - cy_) < ph) & (idx >= 0) & above
        Iarr = np.concatenate([np.asarray(inten, np.float32), [0.0]])
        Ipx = Iarr[idx]
        panel_col = np.array([255, 250, 214], np.float32) if world.theme == "yellow" else np.array([200, 226, 255], np.float32)
        edge = np.minimum(pw - np.abs(fx_ - cx_), ph - np.abs(fy_ - cy_))
        frame = inp & (edge < 0.025)
        em = np.where(inp, Ipx, 0)[..., None] * panel_col * 1.05
        dead = np.array([150, 148, 130], np.float32) * (world.amb + 0.25 * Lfc)[..., None]
        ccol = np.where(inp[..., None], np.maximum(em, dead), ccol)
        ccol = np.where(frame[..., None], ccol * 0.55, ccol)
    out = np.where(below[..., None], fcol, np.where(above[..., None], ccol, 0))
    dist_fc = dist

    # ---------------- walls over floor/ceiling
    inwall = (Y >= top[None, :]) & (Y < bot[None, :])
    vv = np.clip((Y - top[None, :]) / np.maximum(bot - top, 1e-3)[None, :], 0, 0.999)
    wcol = np.zeros((RH, RW, 3), np.float32)
    for cid, tx in world.tex.items():
        m = cell == cid
        if not m.any():
            continue
        n = tx.shape[0]
        tu = (wx * n).astype(np.int32) % n
        tvv = (vv * n).astype(np.int32)
        samp = tx[tvv, tu[None, :]]
        wcol = np.where((inwall & m[None, :])[..., None], samp, wcol)
    shade = np.where(side == 0, 1.0, 0.8)[None, :]
    wl = (world.amb + 1.2 * Lw[None, :] * (1.1 - 0.42 * vv)) * shade
    wcol = wcol * wl[..., None]
    out = np.where(inwall[..., None], wcol, out)
    depth = np.where(inwall, perp[None, :], dist_fc)

    # ---------------- fog
    fogf = np.exp(-depth * fogk)[..., None]
    out = out * fogf + world.fog_col * (1 - fogf) * (0.25 + 0.75 * min(1.0, float(np.mean(inten)) * 1.6 if len(inten) else 0.3))

    # ---------------- sprites (billboards, back to front)
    if sprites:
        inv = 1.0 / (plx * dy - dx * ply)
        order = sorted(sprites, key=lambda s: -((s["x"] - px) ** 2 + (s["y"] - py) ** 2))
        for s in order:
            sx, sy = s["x"] - px, s["y"] - py
            tx_ = inv * (dy * sx - dx * sy)
            ty_ = inv * (-ply * sx + plx * sy)
            if ty_ < 0.15:
                continue
            scr = RW / 2 * (1 + tx_ / ty_)
            hpx = f * s["h"] / ty_
            wpx = hpx * s["img"].size[0] / s["img"].size[1]
            ybot = hor + f * (camz - s.get("z0", 0.0)) / ty_
            ytop = ybot - hpx
            x0 = int(scr - wpx / 2)
            if wpx < 1 or hpx < 1 or x0 > RW or x0 + wpx < 0 or wpx > 6000:
                continue
            spr = np.asarray(s["img"].resize((max(1, int(wpx)), max(1, int(hpx))), Image.BILINEAR), np.float32)
            ys0 = int(ytop)
            a_y0, a_y1 = max(0, ys0), min(RH, ys0 + spr.shape[0])
            a_x0, a_x1 = max(0, x0), min(RW, x0 + spr.shape[1])
            if a_y1 <= a_y0 or a_x1 <= a_x0:
                continue
            sub = spr[a_y0 - ys0:a_y1 - ys0, a_x0 - x0:a_x1 - x0]
            vis = (perp[a_x0:a_x1] > ty_)[None, :]
            Ls = float(_sample_L(Lm, np.array([s["x"]]), np.array([s["y"]]))[0])
            lit = (world.amb + Ls) if not s.get("emissive") else 1.0
            fg = math.exp(-ty_ * fogk)
            rgb = sub[..., :3] * lit * fg + world.fog_col * (1 - fg) * 0.5
            al = sub[..., 3:4] / 255.0 * vis[..., None] * s.get("alpha", 1.0)
            region = out[a_y0:a_y1, a_x0:a_x1]
            out[a_y0:a_y1, a_x0:a_x1] = region * (1 - al) + rgb * al
            depth[a_y0:a_y1, a_x0:a_x1] = np.where(al[..., 0] > 0.5, ty_, depth[a_y0:a_y1, a_x0:a_x1])
    out = out * exposure
    return np.clip(out, 0, 255).astype(np.uint8)


# ============================================================================ the Level 0 map used by the POV preview
def level0():
    """48 x 48. Main corridor along y=24 (walk toward +x) through open, randomly partitioned rooms.
    T-junction at (42, 24): left (-y) a corridor with no lights, right (+y) a door."""
    W_, H_ = 48, 48
    g = np.zeros((H_, W_), np.int8)
    g[0, :] = g[-1, :] = 1
    g[:, 0] = g[:, -1] = 1
    r = np.random.default_rng(19)
    # partition walls with gaps, Backrooms style
    for x in range(4, W_ - 4, 4):
        for y in range(1, H_ - 1):
            if r.random() < 0.55:
                g[y, x] = 1
    for y in range(4, H_ - 4, 4):
        for x in range(1, W_ - 1):
            if r.random() < 0.45:
                g[y, x] = 1
    for _ in range(60):                     # pillars
        g[r.integers(2, H_ - 2), r.integers(2, W_ - 2)] = 1
    # carve the walked corridor (3 wide, open feel) and room for the turn-around
    g[23:26, 2:40] = 0
    g[26:32, 19:33] = 0                     # an open hall on the right where something can be glimpsed
    g[32, 18:34] = 1
    for x in range(6, 40, 5):              # a few side openings stay open
        g[20:23, x] = 0
        g[26:29, x + 2] = 0
    # approach to the junction: narrow corridor
    g[22:27, 38:46] = 1
    g[24, 38:43] = 0
    g[24, 42] = 0
    g[25, 42] = 0
    g[26, 42] = 2                          # the door (to the right when facing +x), one cell in
    g[25:28, 41] = 1
    g[25:28, 43] = 1
    g[23:26, 43] = 1
    # the dark corridor to the left
    g[8:24, 41] = 1
    g[8:24, 43] = 1
    g[8:24, 42] = 0
    g[7, 41:44] = 1
    g[24, 38:42] = 0
    lights = []
    for y in range(1, H_ - 1):
        for x in range(1, W_ - 1):
            if g[y, x] == 0 and x % 3 == 0 and y % 3 == 0:
                lights.append((x + 0.5, y + 0.5))
    for x in range(2, 42, 2):                # the corridor gets a regular row
        if (x + 0.5, 24.5) not in lights:
            lights.append((x + 0.5, 24.5))
    lights = [l for l in lights if not (41 <= l[0] <= 44 and l[1] < 24)]   # no light in the dark corridor
    lights = [l for l in lights if not (38 <= l[0] <= 46 and 24.6 < l[1] < 30)]
    lights.append((42.5, 25.5))               # one over the door
    w = World(g, "yellow", lights)
    w.dark.append((42.5, 24.5, 2.2, 40.5, 6.0, 44.5, 24.0))
    return w


def stockroom():
    """A supermarket stockroom aisle: shelving on both sides, a back wall of concrete behind the camera."""
    g = np.ones((12, 30), np.int8)
    g[5:7, 2:28] = 0
    g[5:7, 1] = 2           # back wall (concrete) at x=1
    lights = [(x + 0.5, 6.0) for x in range(3, 28, 3)]
    w = World(g, "stock", lights)
    w.amb = 0.14
    return w
