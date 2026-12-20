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


def render(world, cam, inten, sprites=(), fogk=0.16, exposure=1.0, torch=None):
    """cam: dict x, y, ang (rad), z (eye height 0..1), pitch (px), fov (deg). Returns uint8 RH x RW x 3.
    torch: optional hand-held light, dict k (strength), cx, cy (beam centre, fraction of the frame),
    sig (beam width, fraction of the frame width), d0 (distance falloff), col (rgb tint)."""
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
    falb = fcol * dec[..., None]
    fl = world.amb + 0.95 * Lfc
    fcol = fcol * (fl * dec)[..., None] + ((1 - dec) * Lfc * 70)[..., None]      # wet = darker + a sheen
    # ceiling
    ct = world.ceil
    n = ct.shape[0]
    tu = ((fx_ * 2) % 1 * n).astype(np.int32) % n
    tv = ((fy_ * 2) % 1 * n).astype(np.int32) % n
    calb = ct[tv, tu] * 0.8
    ccol = calb / 0.8 * (world.amb * 0.8 + 0.6 * Lfc)[..., None]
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
    alb = np.where(below[..., None], falb, np.where(above[..., None], calb, 0))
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
    alb = np.where(inwall[..., None], wcol * (1.05 - 0.1 * vv)[..., None] * shade[..., None], alb)
    wl = (world.amb + 1.2 * Lw[None, :] * (1.1 - 0.42 * vv)) * shade
    wcol = wcol * wl[..., None]
    out = np.where(inwall[..., None], wcol, out)
    depth = np.where(inwall, perp[None, :], dist_fc)
    tk = None
    if torch and torch.get("k", 0) > 0.001:
        xs_ = np.arange(RW, dtype=np.float32)[None, :]
        tcx, tcy = torch.get("cx", 0.5) * RW, torch.get("cy", 0.5) * RH
        sig = torch.get("sig", 0.42) * RW
        cone = np.exp(-((xs_ - tcx) ** 2 + (Y - tcy) ** 2) / (2 * sig * sig))
        cone = 0.35 * cone + 0.65 * cone ** 1.6 + 0.04
        d0 = torch.get("d0", 1.6)
        tk = (torch["k"], tcx, tcy, sig, d0)
        Tm = np.minimum(torch["k"] * cone / (1 + (depth / d0) ** 2), torch.get("cap", 1.15))
        tcol = np.array(torch.get("col", (255, 246, 228)), np.float32) / 255.0
        out = out + alb * Tm[..., None] * tcol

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
            if tk and not s.get("emissive"):
                cpx = math.exp(-((scr - tk[1]) ** 2 + (ybot - hpx * 0.6 - tk[2]) ** 2) / (2 * tk[3] ** 2))
                lit += tk[0] * (0.25 * cpx + 0.75 * cpx ** 2.2 + 0.05) / (1 + (ty_ / tk[4]) ** 2)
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


# ============================================================================ PARTE 2: the dark corridor
def tex_peeling(wall, seed=21, strips=4):
    """Wet wallpaper coming off in strips: grey plaster underneath, water running down."""
    n = wall.shape[0]
    r = np.random.default_rng(seed)
    t = wall.copy() * 0.82
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    plaster = np.array([92, 86, 72], np.float32) * (0.75 + 0.25 * _noise(n, 16, seed)[..., None])
    M = np.zeros((n, n), np.float32)
    L = np.zeros((n, n), np.float32)
    for _ in range(strips):
        u0 = r.uniform(0, n)
        wd = r.uniform(10, 26)
        top = r.uniform(0.0, 0.35) * n
        bot = top + r.uniform(0.3, 0.7) * n
        edge = u0 + 5 * np.sin(y / 11 + r.uniform(0, 6)) + 3 * np.sin(y / 3.7)
        half = wd / 2 * (1 - 0.6 * np.clip((y - top) / (bot - top), 0, 1))     # strips taper as they tear down
        M = np.maximum(M, ((np.abs(x - edge) < half) & (y > top + 6 * np.sin(x / 5)) & (y < bot)).astype(np.float32))
        L = np.maximum(L, ((np.abs(x - edge - half - 2) < 2.5) & (y > top) & (y < bot)).astype(np.float32))
    M = np.asarray(Image.fromarray((M * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
    L = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
    t = t * (1 - M) + plaster * M
    t = t * (1 - 0.55 * L)
    streak = np.zeros((n, n), np.float32)
    for _ in range(9):
        u0 = int(r.uniform(0, n))
        y0 = int(r.uniform(0, 0.4 * n))
        streak[y0:, max(0, u0 - 2):u0 + 2] += np.linspace(0.5, 0.1, n - y0)[:, None]
    streak = np.asarray(Image.fromarray((np.clip(streak, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    t = t * (1 - 0.45 * streak[..., None])
    damp = np.clip((y / n - 0.45) * 2.0, 0, 1)[..., None] * (0.6 + 0.4 * _noise(n, 24, seed + 1)[..., None])
    t = t * (1 - 0.45 * damp)
    return np.clip(t, 0, 255).astype(np.float32)


def _scratch(d, cx, cy, r, w, rng, deep=False):
    for (a, b) in (((cx - r, cy - r), (cx + r, cy + r)), ((cx + r, cy - r), (cx - r, cy + r))):
        j = [(p[0] + rng.uniform(-1.5, 1.5), p[1] + rng.uniform(-1.5, 1.5)) for p in (a, b)]
        d.line(j, fill=(52, 38, 14, 235), width=w)
        d.line([(j[0][0] + 1, j[0][1] + 1), (j[1][0] + 1, j[1][1] + 1)], fill=(250, 232, 170, 110), width=max(1, w // 4))
    if deep:
        for _ in range(4):
            x0 = cx + rng.uniform(-r, r)
            y0 = cy + rng.uniform(-r * 0.3, r)
            d.line([(x0, y0), (x0 + rng.uniform(-1, 1), y0 + rng.uniform(15, 55))], fill=(40, 24, 10, 200), width=max(2, w // 3))


def tex_xs(wall, seed=31):
    """Wallpaper covered in X's: all at the same height (your height), the same hand. Some dug deep."""
    n = wall.shape[0]
    r = np.random.default_rng(seed)
    im = Image.fromarray(np.clip(tex_peeling(wall, seed, 1) * 1.05, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    v = 0.44 * n                      # the height of your first X: 0.56 above the floor
    u = r.uniform(4, 20)
    while u < n:
        _scratch(d, u + r.uniform(-3, 3), v + r.uniform(-4, 4), 0.1 * n * r.uniform(0.9, 1.1), 8, r, deep=r.random() < 0.25)
        u += r.uniform(0.17, 0.3) * n
    for _ in range(r.integers(1, 4)):  # a few above and below, older
        _scratch(d, r.uniform(20, n - 20), v + r.choice([-1, 1]) * r.uniform(0.2, 0.3) * n, 0.08 * n, 3, r)
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(Image.alpha_composite(im, lay).convert("RGB"), np.float32)


def tex_message(wall, mirror=False):
    """NÃO / ATENDE dug into the wallpaper, big, deep, with X's around it."""
    from look import ANTON
    from PIL import ImageFont
    n = wall.shape[0]
    base = Image.fromarray(np.clip(tex_peeling(wall, 41, 0), 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = np.random.default_rng(5)
    for word, y, size in (("NÃO", 0.27, 96), ("ATENDE", 0.56, 70)):
        f = ImageFont.truetype(ANTON, size)
        d.text((n / 2 + 3, y * n + 3), word, font=f, fill=(250, 232, 170, 120), anchor="mm")    # torn paper edge
        d.text((n / 2, y * n), word, font=f, fill=(34, 20, 8, 245), anchor="mm")
    for _ in range(14):        # it ran down from the letters
        x0 = r.uniform(0.18, 0.82) * n
        y0 = r.uniform(0.3, 0.6) * n
        d.line([(x0, y0), (x0 + r.uniform(-2, 2), y0 + r.uniform(20, 80))], fill=(40, 22, 10, 190), width=3)
    _scratch(d, 0.12 * n, 0.44 * n, 0.08 * n, 4, r)
    _scratch(d, 0.88 * n, 0.44 * n, 0.08 * n, 4, r)
    lay = lay.filter(ImageFilter.GaussianBlur(0.7))
    out = Image.alpha_composite(base, lay).convert("RGB")
    if mirror:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return np.asarray(out, np.float32)


def level0_dark(door_open=False):
    """Level 0 plus where the dark corridor really goes: north from the junction (x=42) to y=3, a wall with
    a message at its end, and a long corridor west along y=3. No lights anywhere past the junction.
    door_open: the door (42, 26) stands open on a lit cell behind it."""
    w = level0()
    g = w.grid.copy()
    g[2:24, 41] = 1
    g[2:24, 43] = 1
    g[3:24, 42] = 0
    g[2, 8:44] = 1
    g[4, 8:42] = 1
    g[3, 8:42] = 0
    g[3, 7] = 1
    g[1, :] = 1
    if door_open:
        g[26, 42] = 0
        g[27, 42] = 0
        g[28, 41:44] = 1
        g[27, 41] = 1
        g[27, 43] = 1
    # textures: peeling along the corridor, X's near the end and around the corner, the message on the end wall
    g[np.where(g[9:24, 41] == 1)[0] + 9, 41] = 5
    g[np.where(g[9:24, 43] == 1)[0] + 9, 43] = 5
    for yy in range(2, 9):
        for xx in (41, 43):
            if g[yy, xx]:
                g[yy, xx] = 3
    g[4, 26:41] = 3
    g[2, 26:42] = 3
    g[2, 42] = 4
    g[4, 8:26] = 5
    g[2, 8:26] = 5
    w.grid = g
    wp = w.tex[1]
    w.tex[3] = tex_xs(wp)
    w.tex[4] = tex_message(wp, mirror=True)
    w.tex[5] = tex_peeling(wp)
    lights = [tuple(l) for l in w.lights if not ((l[1] < 23.5 and l[0] > 35) or l[1] < 6)]
    if door_open:
        lights.append((42.5, 27.4))
    w.lights = np.array(lights, np.float32).reshape(-1, 2)
    w.dark = [(42.5, 24.5, 3.2, 40.5, 1.0, 44.5, 24.0), (42.0, 3.5, 3.0, 6.0, 1.0, 44.5, 6.0)]
    w.amb = 0.03
    return w
