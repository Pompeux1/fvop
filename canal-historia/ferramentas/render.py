"""Preview renderer: hook of video 01 (Russia). Frames -> PNG pipe to ffmpeg."""
import math, sys, os
import numpy as np, cairo, shapefile
from PIL import Image
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union

S = '/tmp/claude-0/s/360893055023/scratchpad'
OW, OH, FPS = 1920, 1080, 30
DUR = 85.0
Image.MAX_IMAGE_PIXELS = None

# ---------------- palette ----------------
ACCENT = (0x3F/255, 0xA9/255, 0xF5/255)   # azul-celeste: cor do canal
ACCENT_HI = (0x9B/255, 0xD5/255, 0xFF/255)
HORDE = (0xB8/255, 0x42/255, 0x3A/255)
GREEN = (0x3F/255, 0xA3/255, 0x4D/255)
OFFW = (0xEA/255, 0xF2/255, 0xFF/255)
NAVYBOX = (0x0E/255, 0x22/255, 0x40/255)
INK = (0x12/255, 0x12/255, 0x12/255)
PILL = (0x0A/255, 0x18/255, 0x30/255)

# ---------------- projection (z4 canvas) ----------------
Z4 = 4096
def px(lon, lat):
    lat = max(min(lat, 85.05), -85.05)
    x = (lon + 180) / 360 * Z4
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * Z4
    return x, y
def ylat(lat): return px(0, lat)[1]

# ---------------- base images ----------------
base = Image.open(f'{S}/build/basemap.png').convert('RGB')
bmask = Image.open(f'{S}/build/landmask.png').convert('L')
EXT = 820  # wrap columns (lon 180..252) for Chukotka
def wrap(im):
    w, h = im.size
    out = Image.new(im.mode, (w + EXT, h))
    out.paste(im, (0, 0)); out.paste(im.crop((0, 0, EXT, h)), (w, 0))
    return out
base = wrap(base); bmask = wrap(bmask)
det = Image.open(f'{S}/build/detail7.png').convert('RGB')
dmask = Image.open(f'{S}/build/detail7_mask.png').convert('L')
DOX, DOY, DSC = 18176 / 8, 8704 / 8, 8  # detail offset in z4 px, scale

# ---------------- geometry ----------------
def shp_country(name, shift=False):
    sf = shapefile.Reader(f'{S}/data/ne/ne_50m_admin_0_countries.shp')
    i = [f[0] for f in sf.fields[1:]].index('ADMIN')
    for r, s in zip(sf.records(), sf.shapes()):
        if r[i] == name:
            pts = s.points; parts = list(s.parts) + [len(pts)]
            polys = []
            for k in range(len(parts) - 1):
                ring = pts[parts[k]:parts[k + 1]]
                if shift:
                    ring = [((lo + 360) if lo < 0 else lo, la) for lo, la in ring]
                p = Polygon(ring)
                if not p.is_valid: p = p.buffer(0)
                polys.append(p)
            return unary_union(polys)
RUS = shp_country('Russia', shift=True)
from shapely.geometry import Point
RUS = unary_union([g for g in RUS.geoms if not g.contains(Point(34.1, 45.0))])  # internationally recognised borders
BRA = shp_country('Brazil')
SIB = RUS.intersection(box(60, 0, 200, 90))
CRIMEA = Polygon([(32.5,45.4),(33.6,46.15),(34.8,45.95),(35.4,45.3),(36.6,45.4),(35.9,45.0),(34.4,44.5),(33.4,44.55),(33.6,45.1)])
MOSCOW1300 = Polygon([(36.3,55.5),(36.9,56.1),(37.6,56.35),(38.4,56.2),(38.7,55.6),(38.3,55.2),(37.5,55.1),(36.8,55.2)])
HORDE_POLY = Polygon([(29.5,45.2),(27.5,48.5),(31,50.5),(35,52),(39,53.5),(44,55.5),(49,56),(53,57.5),(58,57),(63,57),(70,56),(77,54),(82,51),(84,47),(80,44),(76,45),(70,42),(64,42),(60,41.5),(55,41),(53,44),(50,46),(48.3,42),(44,43.5),(40,44),(37.5,45),(33.5,44.4),(30.5,45.5)])
RUS_PRINC = Polygon([(27.5,57.5),(28.5,59.5),(30,61),(33,64.5),(40,65.5),(50,64),(56,62),(52,58.5),(47,57),(44,56),(40,54),(37,53.5),(34,54),(31,55),(28,55.8)])

def rings(geom):
    gs = geom.geoms if hasattr(geom, 'geoms') else [geom]
    out = []
    for g in gs:
        if g.is_empty or g.geom_type != 'Polygon': continue
        out.append([px(*c) for c in g.exterior.coords])
        for it in g.interiors: out.append([px(*c) for c in it.coords])
    return out
R_RUS, R_BRA, R_SIB = rings(RUS), rings(BRA), rings(SIB)
R_CRIMEA, R_MOS, R_HORDE, R_PRINC = rings(CRIMEA), rings(MOSCOW1300), rings(HORDE_POLY), rings(RUS_PRINC)

BRA_C = BRA.centroid
def laea(geom, lon0, lat0):
    f0 = math.radians(lat0)
    out = []
    for g in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if g.area < 0.05: continue
        ring = []
        for lo, la in g.exterior.coords:
            f, dl = math.radians(la), math.radians(lo - lon0)
            k = math.sqrt(2 / (1 + math.sin(f0) * math.sin(f) + math.cos(f0) * math.cos(f) * math.cos(dl)))
            ring.append((6371 * k * math.cos(f) * math.sin(dl), -6371 * k * (math.cos(f0) * math.sin(f) - math.sin(f0) * math.cos(f) * math.cos(dl))))
        out.append(ring)
    return out
EA_RUS = laea(RUS, 100, 62); EA_SIB = laea(SIB, 100, 62); EA_BRA = laea(BRA, BRA_C.x, BRA_C.y)
_xs = [p[0] for r in EA_RUS for p in r]; _ys = [p[1] for r in EA_RUS for p in r]
EA_CX, EA_CY = (min(_xs) + max(_xs)) / 2, (min(_ys) + max(_ys)) / 2
EA_K = 1250 / (max(_xs) - min(_xs))  # px per km
def ea_draw(ctx, rings_, dx_km=0, dy_km=0, scx=960, scy=470):
    for r in rings_:
        ctx.move_to(scx + (r[0][0] - EA_CX + dx_km) * EA_K, scy + (r[0][1] - EA_CY + dy_km) * EA_K)
        for x, y in r[1:]: ctx.line_to(scx + (x - EA_CX + dx_km) * EA_K, scy + (y - EA_CY + dy_km) * EA_K)
        ctx.close_path()
def brazil_at(lon1, lat1):
    """True-size Brazil moved to (lon1,lat1): keeps km distances, re-projected."""
    lon0, lat0 = BRA_C.x, BRA_C.y
    def mv(lo, la):
        dx = (lo - lon0) * 111.32 * math.cos(math.radians(la)); dy = (la - lat0) * 110.57
        nla = lat1 + dy / 110.57
        nlo = lon1 + dx / (111.32 * math.cos(math.radians(nla)))
        return px(nlo, nla)
    gs = BRA.geoms if hasattr(BRA, 'geoms') else [BRA]
    return [[mv(*c) for c in g.exterior.coords] for g in gs if g.area > 0.05]

# ---------------- timing helpers ----------------
def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)
def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
def win(t, a, b, fi=0.5, fo=0.5):
    return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))
def lerp(a, b, u): return a + (b - a) * u

# ---------------- camera ----------------
def cam_key(t, lon, lat, span):
    x, y = px(lon, lat); return (t, x, y, span / 360 * Z4)
CAM = [
    cam_key(0.0, 58, 30, 300), cam_key(7.0, 58, 30, 286), cam_key(14.6, 60, 32, 280),
    cam_key(16.8, 105, 62, 170), cam_key(27.0, 105, 62, 160), cam_key(28.5, 105, 60, 150),
    cam_key(32.3, 100, 60, 145), cam_key(35.6, 37.7, 55.8, 9.5), cam_key(44.4, 37.7, 55.8, 8.3),
    cam_key(47.6, 52, 52, 62), cam_key(53.5, 54, 52, 58), cam_key(58.5, 95, 58, 165),
    cam_key(59.6, 100, 60, 120), cam_key(62.8, 100, 60, 112), cam_key(64.3, 62.5, 58.6, 40),
    cam_key(67.6, 62.5, 58.6, 36), cam_key(69.0, 31, 59.5, 16), cam_key(71.0, 31, 59.5, 14),
    cam_key(72.5, 34.5, 45.5, 13), cam_key(75.8, 34.5, 45.5, 11.5), cam_key(78.2, 104, 60, 175),
    cam_key(85, 104, 60, 168),
]
def camera(t):
    for (t0, x0, y0, w0), (t1, x1, y1, w1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            u = ease((t - t0) / (t1 - t0))
            # zoom in log space for constant-feeling speed
            w = math.exp(lerp(math.log(w0), math.log(w1), u))
            return lerp(x0, x1, u), lerp(y0, y1, u), w
    return CAM[-1][1:]

# ---------------- drawing helpers ----------------
FONT = 'Inter'
def path(ctx, rs):
    for r in rs:
        ctx.move_to(*r[0])
        for p in r[1:]: ctx.line_to(*p)
        ctx.close_path()

def label(ctx, text, x, y, size=30, a=1.0, anchor='l', bg=NAVYBOX, fg=OFFW, pad=(16, 9)):
    if a <= 0.01: return
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    asc = size * 0.73
    w, h = tw + 2 * pad[0], asc + 2 * pad[1]
    bx = x if anchor == 'l' else (x - w / 2 if anchor == 'c' else x - w)
    by = y - h / 2
    ctx.save()
    ctx.set_source_rgba(0, 0, 0, 0.35 * a)
    rrect(ctx, bx + 3, by + 4, w, h, 4); ctx.fill()
    ctx.set_source_rgba(*bg, a * (0.94 if bg == NAVYBOX else 1)); rrect(ctx, bx, by, w, h, 4); ctx.fill()
    if bg == NAVYBOX:
        ctx.set_source_rgba(*ACCENT, a); ctx.rectangle(bx, by, 5, h); ctx.fill()
    ctx.set_source_rgba(*fg, a)
    ctx.move_to(bx + pad[0] - xb, by + pad[1] + asc); ctx.show_text(text)
    ctx.restore()
    return bx, by, w, h

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def bignumber(ctx, num, x, y, a, sub=None):
    if a <= 0.01: return
    r = label(ctx, num, x, y, size=78, a=a, anchor='c', pad=(28, 18))
    if r and sub:
        bx, by, w, h = r
        label(ctx, sub, x, by + h + 30, size=26, a=a, anchor='c', bg=ACCENT, fg=NAVYBOX, pad=(14, 8))

def pill(ctx, text, a):
    if a <= 0.01: return
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(38)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    w, h = max(tw + 64, 170), 62
    x, y = OW / 2 - w / 2, OH - 40 - h
    ctx.set_source_rgba(*PILL, 0.92 * a); rrect(ctx, x, y, w, h, h / 2); ctx.fill_preserve()
    ctx.set_source_rgba(*ACCENT, 0.9 * a); ctx.set_line_width(2); ctx.stroke()
    ctx.set_source_rgba(*OFFW, a)
    ctx.move_to(OW / 2 - tw / 2 - xb, y + h / 2 + 14); ctx.show_text(text)

def small(ctx, text, x, y, a, size=18, anchor='r', col=(0.85, 0.83, 0.79)):
    if a <= 0.01: return
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(text)
    xx = x - tw if anchor == 'r' else (x - tw / 2 if anchor == 'c' else x)
    ctx.set_source_rgba(*col, a); ctx.move_to(xx - xb, y); ctx.show_text(text)

# ---------------- frame ----------------
def sample(img, x0, y0, x1, y1, size):
    return img.resize(size, Image.BILINEAR, box=(x0, y0, x1, y1))

def render(t):
    cx, cy, vw = camera(t)
    vh = vw * OH / OW
    x0, y0 = cx - vw / 2, cy - vh / 2
    s = OW / vw
    bg = np.asarray(sample(base, x0, y0, x0 + vw, y0 + vh, (OW, OH))).astype(np.float32)
    lm = np.asarray(sample(bmask, x0, y0, x0 + vw, y0 + vh, (OW, OH))).astype(np.float32) / 255
    # detail layer cross-fade when zoomed in & inside detail region
    dx0, dy0 = (x0 - DOX) * DSC, (y0 - DOY) * DSC
    dx1, dy1 = dx0 + vw * DSC, dy0 + vh * DSC
    inside = dx0 >= 0 and dy0 >= 0 and dx1 <= det.size[0] and dy1 <= det.size[1]
    wdet = ramp(-vw, -260, -160) if inside else 0.0
    if wdet > 0:
        dbg = np.asarray(sample(det, dx0, dy0, dx1, dy1, (OW, OH))).astype(np.float32)
        dlm = np.asarray(sample(dmask, dx0, dy0, dx1, dy1, (OW, OH))).astype(np.float32) / 255
        bg = bg * (1 - wdet) + dbg * wdet; lm = lm * (1 - wdet) + dlm * wdet

    # territory surface (masked by land)
    ts = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); tc = cairo.Context(ts)
    tc.scale(s, s); tc.translate(-x0, -y0)
    lw = 1 / s
    # UI surface in map coords (lines) and screen coords (labels)
    us = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); uc = cairo.Context(us)
    def scr(lon, lat):
        X, Y = px(lon, lat); return (X - x0) * s, (Y - y0) * s
    mc = cairo.Context(us); mc.scale(s, s); mc.translate(-x0, -y0)

    # 1) modern Russia (wipe west->east)
    rus_a = win(t, 0.4, 33.2, 0.3, 0.9) + ramp(t, 76.6, 78.6) * (1 - ramp(t, 80.9, 81.6))
    rus_a *= 1 - max(win(t, 8.0, 15.4, 0.5, 0.7), win(t, 27.7, 32.5, 0.5, 0.6))
    if rus_a > 0:
        wipe_lon = lerp(18, 195, ramp(t, 0.5, 3.4)) if t < 30 else lerp(18, 195, ramp(t, 76.6, 78.8))
        tc.save(); wx, _ = px(wipe_lon, 0); tc.rectangle(-1e5, -1e5, wx + 1e5, 2e5); tc.clip()
        sib_boost = win(t, 27.7, 32.6, 0.6, 0.6)
        path(tc, R_RUS); tc.set_source_rgba(*ACCENT, 0.55 * rus_a * (1 - 0.6 * sib_boost)); tc.fill()
        if sib_boost > 0:
            path(tc, R_SIB); tc.set_source_rgba(*ACCENT, 0.55 * sib_boost); tc.fill()
        path(tc, R_RUS); tc.set_source_rgba(*ACCENT, 0.95 * rus_a); tc.set_line_width(2.2 * lw); tc.stroke()
        tc.restore()
    # dashed modern outline during history beats
    dash_a = win(t, 54.5, 77.2, 1.2, 0.8)
    if dash_a > 0:
        mc.save(); path(mc, R_RUS); mc.set_dash([10 * lw, 7 * lw]); mc.set_line_width(2 * lw)
        mc.set_source_rgba(*ACCENT, 0.85 * dash_a); mc.stroke(); mc.restore()

    # 2) Brazil + true-size copies
    bra_a = win(t, 7.0, 15.6, 0.6, 0.8)
    if bra_a > 0:
        path(mc, R_BRA); mc.set_source_rgba(*GREEN, 0.35 * bra_a); mc.fill_preserve()
        mc.set_source_rgba(*GREEN, 0.9 * bra_a); mc.set_line_width(2 * lw); mc.stroke()

    # 3) time zones (nominal 15-degree bands, clipped to Russia)
    tz_a = win(t, 15.4, 27.8, 0.6, 0.6)
    if tz_a > 0:
        tc.save(); path(tc, R_RUS); tc.clip()
        nshow = int(min(11, max(0, (t - 15.6) / 2.2 * 11 + 1)))
        for k in range(11):
            if k >= nshow: break
            la, lb = 22.5 + 15 * k, 37.5 + 15 * k
            xa, _ = px(la, 0); xb, _ = px(lb, 0)
            tc.rectangle(xa, -1e5, xb - xa, 2e5)
            tc.set_source_rgba(0, 0, 0, (0.28 if k % 2 else 0.0) * tz_a); tc.fill()
            tc.move_to(xb, -1e5); tc.line_to(xb, 1e5)
            tc.set_source_rgba(*OFFW, 0.35 * tz_a); tc.set_line_width(1.2 * lw); tc.stroke()
        tc.restore()

    # 4) Moscow 1300 + neighbours
    mos_a = win(t, 36.6, 59.2, 1.0, 0.8)
    if mos_a > 0:
        g = max(ramp(t, 36.8, 38.4), 0.001)
        mx, my = px(37.6, 55.75)
        tc.save(); tc.translate(mx, my); tc.scale(g, g); tc.translate(-mx, -my)
        path(tc, R_MOS); tc.set_source_rgba(*ACCENT, 0.65 * mos_a); tc.fill_preserve()
        tc.set_source_rgba(*ACCENT, mos_a); tc.set_line_width(2.5 * lw); tc.stroke(); tc.restore()

    # 5) Golden Horde
    hz = win(t, 47.3, 59.4, 0.8, 1.0)
    if hz > 0:
        sx, sy = px(47.2, 46.6)
        rad = lerp(0, 1600, ramp(t, 47.4, 50.6))
        tc.save(); tc.arc(sx, sy, rad, 0, 2 * math.pi); tc.clip()
        path(tc, R_HORDE); tc.set_source_rgba(*HORDE, 0.62 * hz); tc.fill_preserve()
        tc.set_source_rgba(*HORDE, 0.95 * hz); tc.set_line_width(2 * lw); tc.stroke(); tc.restore()
        pa = hz * ramp(t, 49.4, 50.6)
        if pa > 0:
            mc.save(); path(mc, R_PRINC); mc.set_source_rgba(*HORDE, 0.16 * pa); mc.fill_preserve(); mc.set_dash([12 * lw, 7 * lw]); mc.set_line_width(4 * lw)
            mc.set_source_rgba(*HORDE, 0.95 * pa); mc.stroke(); mc.restore()

    # 6) beats: furs, Yermak, St Petersburg, Crimea
    fur = win(t, 58.9, 64.0, 0.8, 0.6)
    if fur > 0:
        rng = np.random.default_rng(7)
        for i in range(160):
            lo = rng.uniform(62, 160); la = rng.uniform(52, 70)
            if not SIB.contains(Polygon([(lo, la), (lo + .01, la), (lo, la + .01)]).centroid): continue
            k = ramp(t, 59.0 + i * 0.012, 59.6 + i * 0.012)
            X, Y = scr(lo, la); r = 5 + 2 * math.sin(t * 3 + i)
            grd = cairo.RadialGradient(X, Y, 0, X, Y, r * 2.4)
            grd.add_color_stop_rgba(0, 1, 0.83, 0.5, 0.95 * fur * k); grd.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
            uc.set_source(grd); uc.arc(X, Y, r * 2.4, 0, 2 * math.pi); uc.fill()
    yer = win(t, 63.0, 68.4, 0.4, 0.6)
    if yer > 0:
        route = [(56.2, 59.4), (57.8, 59.0), (59.5, 58.8), (61.2, 58.3), (63.0, 58.0), (65.5, 57.9), (68.4, 58.15)]
        pts = [px(*p) for p in route]
        u = ramp(t, 63.6, 66.4)
        L = [0]
        for a_, b_ in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a_, b_))
        mc.save(); mc.set_dash([7 * lw, 6 * lw]); mc.set_line_width(4 * lw); mc.set_source_rgba(*ACCENT, yer)
        mc.move_to(*pts[0]); lim = u * L[-1]
        for i in range(1, len(pts)):
            if L[i] <= lim: mc.line_to(*pts[i])
            else:
                f = (lim - L[i - 1]) / (L[i] - L[i - 1]); mc.line_to(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)); break
        mc.stroke(); mc.restore()
    spb = win(t, 68.2, 72.0, 0.5, 0.6)
    crim = win(t, 71.6, 76.6, 0.5, 0.8)
    if crim > 0:
        path(tc, R_CRIMEA); tc.set_source_rgba(*ACCENT, 0.7 * crim * ramp(t, 72.0, 72.8)); tc.fill()

    # ---- composite map layers ----
    def arr(surf):
        a = np.ndarray((OH, OW, 4), np.uint8, surf.get_data()).astype(np.float32) / 255
        return a[..., [2, 1, 0]], a[..., 3]
    tcol, ta = arr(ts)
    ta = ta * np.clip(lm * 1.15, 0, 1)
    tcol = tcol * np.clip(lm * 1.15, 0, 1)[..., None]
    out = bg / 255 * (1 - ta[..., None]) + tcol
    # equal-area comparison panel
    pa_ = max(win(t, 8.0, 15.4, 0.5, 0.7), win(t, 27.7, 32.5, 0.5, 0.6))
    if pa_ > 0:
        out = out * (1 - 0.72 * pa_)
        ps = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); pc = cairo.Context(ps)
        sib = win(t, 27.7, 32.5, 0.5, 0.6)
        ea_draw(pc, EA_RUS); pc.set_source_rgba(*ACCENT, (0.55 - 0.35 * sib) * pa_); pc.fill_preserve()
        pc.set_source_rgba(*ACCENT, pa_); pc.set_line_width(2); pc.stroke()
        if sib > 0:
            ea_draw(pc, EA_SIB); pc.set_source_rgba(*ACCENT, 0.7 * sib); pc.fill()
            g = ramp(t, 28.6, 29.8)
            ea_draw(pc, EA_BRA, 1500, -150); pc.set_source_rgba(*GREEN, 0.5 * g * sib); pc.fill_preserve()
            pc.set_source_rgba(0.75, 1, 0.78, g * sib); pc.set_line_width(2.5); pc.stroke()
            label(pc, 'SIBÉRIA ≈ 13 MI KM²', 1300, 220, 30, sib * ramp(t, 28.0, 28.6), 'c')
            label(pc, 'BRASIL ≈ 8,5 MI KM²', 1290, 600, 26, sib * ramp(t, 29.4, 30.0), 'c', bg=GREEN, fg=(1, 1, 1))
        else:
            for (ta, tb, dx) in ((8.5, 10.3, -2150), (10.9, 12.6, 2150)):
                if t < ta: continue
                u = ramp(t, ta, tb)
                ddx = lerp(-9000 if dx < 0 else 9000, dx, u)
                ea_draw(pc, EA_BRA, ddx, 0); pc.set_source_rgba(*GREEN, 0.5 * pa_); pc.fill_preserve()
                pc.set_source_rgba(0.75, 1, 0.78, pa_); pc.set_line_width(2.5); pc.stroke()
            bignumber(pc, '2×', 960, 930, win(t, 12.6, 15.4, 0.3, 0.6))
            small(pc, '8,5 + 8,5 ≈ 17 MI KM² · EM ÁREA', 960, 1030, win(t, 13.0, 15.4, 0.3, 0.6), 22, 'c')
        small(pc, 'PROJEÇÃO DE ÁREA IGUAL · MESMA ESCALA', OW - 40, 60, pa_, 18)
        pcol, pal = arr(ps)
        out = out * (1 - pal[..., None]) + pcol
    # screen-space UI drawn onto same 'us' surface after map lines
    ui = uc
    # markers & labels
    def ring(lon, lat, a, r=10):
        if a <= 0.01: return
        X, Y = scr(lon, lat)
        ui.set_source_rgba(*ACCENT, a); ui.arc(X, Y, 6, 0, 2 * math.pi); ui.fill()
        rr = r + 14 * ((t * 0.8) % 1)
        ui.set_source_rgba(*ACCENT, a * (1 - (t * 0.8) % 1)); ui.set_line_width(2.5); ui.arc(X, Y, rr, 0, 2 * math.pi); ui.stroke()
    bignumber(ui, '≈ 17,1 MILHÕES KM²', 1340, 300, win(t, 3.0, 7.3, 0.4, 0.4) if t < 8 else 0)
    if 3.0 < t < 7.3:
        small(ui, 'RÚSSIA · O MAIOR PAÍS DO MUNDO', 1340, 450, win(t, 3.4, 7.3, 0.4, 0.4), 20, 'c')
    X, Y = scr(-50, -12)
    label(ui, 'BRASIL · 8,5 MI KM²', X, Y + 0, 26, win(t, 7.0, 8.6, 0.3, 0.4), 'c')
    # time zones
    nz = int(min(11, max(1, (t - 15.6) / 2.2 * 11 + 1)))
    bignumber(ui, f'{nz} FUSOS HORÁRIOS', 960, 130, win(t, 15.6, 27.6, 0.4, 0.5))
    X, Y = scr(20.5, 54.7); ring(20.5, 54.7, win(t, 18.6, 27.6, 0.3, 0.5))
    label(ui, 'KALININGRADO · 06:00', X + 22, Y + 40, 26, win(t, 18.8, 27.6, 0.3, 0.5))
    X, Y = scr(177, 65.5); ring(177, 65.5, win(t, 22.4, 27.6, 0.3, 0.5))
    label(ui, 'CHUKOTKA · 16:00', X - 22, Y + 44, 26, win(t, 22.6, 27.6, 0.3, 0.5), 'r')
    small(ui, 'FAIXAS NOMINAIS DE 15° · OS FUSOS REAIS SEGUEM DIVISAS REGIONAIS', OW - 40, 60, win(t, 16.0, 27.6, 0.5, 0.5), 16)
    # Siberia
    # 1300 Moscow
    pill(ui, '1300' if t < 58.8 else ('SÉC. XVII' if t < 63.1 else ('1582' if t < 68.0 else ('1703' if t < 71.4 else '1783'))),
         win(t, 33.6, 77.0, 0.6, 0.6))
    X, Y = scr(37.6, 55.75); ring(37.6, 55.75, win(t, 36.2, 47.8, 0.4, 0.6))
    label(ui, 'MOSCOU', X + 40, Y - 8, 32, win(t, 37.4, 47.8, 0.4, 0.6))
    for nm, lo, la in (('TVER', 35.9, 56.86), ('RIAZAN', 39.7, 54.62), ('VLADIMIR', 40.4, 56.13)):
        X2, Y2 = scr(lo, la)
        ui.set_source_rgba(0.9, 0.88, 0.84, win(t, 39.0, 47.6, 0.6, 0.5)); ui.arc(X2, Y2, 5, 0, 2 * math.pi); ui.fill()
        small(ui, nm, X2 + 12, Y2 + 7, win(t, 39.0, 47.6, 0.6, 0.5), 22, 'l')
    small(ui, 'FRONTEIRAS APROXIMADAS', OW - 40, OH - 46, win(t, 37.0, 76.6, 0.6, 0.6), 18)
    # Horde
    X, Y = scr(58, 49.5); label(ui, 'HORDA DOURADA', X, Y, 34, win(t, 48.4, 58.9, 0.5, 0.6), 'c', bg=HORDE, fg=(1, 1, 1))
    X, Y = scr(47.2, 46.6)
    ui.set_source_rgba(1, 1, 1, win(t, 48.0, 58.9, 0.4, 0.6)); ui.arc(X, Y, 6, 0, 2 * math.pi); ui.fill()
    small(ui, 'SARAI', X + 12, Y + 7, win(t, 48.0, 58.9, 0.4, 0.6), 22, 'l')
    X, Y = scr(41, 62.5); label(ui, 'PRINCIPADOS RUSSOS · PAGAM TRIBUTO', X, Y, 24, win(t, 50.2, 58.9, 0.5, 0.6), 'c')
    X, Y = scr(68, 46); label(ui, 'MONGÓIS', X, Y, 26, win(t, 51.9, 58.9, 0.3, 0.6), 'c', bg=PILL, fg=OFFW)
    label(ui, 'COMO ISTO VIROU ISTO?', 960, 120, 40, win(t, 55.2, 58.8, 0.4, 0.5), 'c')
    # beats
    X, Y = scr(110, 57); label(ui, 'PELES · O "OURO MACIO"', X, Y, 32, win(t, 59.4, 63.2, 0.4, 0.4), 'c')
    X, Y = scr(68.4, 58.15); label(ui, 'YERMAK E OS COSSACOS', X + 30, Y - 70, 30, win(t, 63.8, 68.2, 0.4, 0.5))
    X, Y = scr(58.4, 56.9); small(ui, 'MONTES URAIS', X, Y, win(t, 64.4, 68.0, 0.5, 0.5), 24, 'c', col=(1, 0.85, 0.7))
    X, Y = scr(30.3, 59.94); ring(30.3, 59.94, spb)
    label(ui, 'SÃO PETERSBURGO · 1703', X + 30, Y - 50, 30, spb)
    small(ui, 'ERGUIDA SOBRE UM PÂNTANO', X + 32, Y + 2, spb, 20, 'l')
    X, Y = scr(34.2, 45.3); label(ui, 'CRIMEIA · 1783', X, Y - 110, 32, crim, 'c')
    # --- kit: timeline ribbon (no images needed) ---
    tl_a = win(t, 59.0, 76.8, 0.6, 0.6)
    if tl_a > 0:
        nodes = [('PELES', 59.0), ('1582', 63.1), ('1703', 68.0), ('1783', 71.4)]
        xL, xR, yT = 620, 1300, 70
        ui.set_source_rgba(*OFFW, 0.25 * tl_a); ui.set_line_width(3); ui.move_to(xL, yT); ui.line_to(xR, yT); ui.stroke()
        prog = 0
        for k, (_, tk) in enumerate(nodes):
            if t >= tk: prog = k + ramp(t, tk, tk + 0.8) * (1 if k < 3 else 0)
        prog = min(prog, 3)
        ui.set_source_rgba(*ACCENT, tl_a); ui.move_to(xL, yT); ui.line_to(xL + (xR - xL) * prog / 3, yT); ui.stroke()
        for k, (nm, tk) in enumerate(nodes):
            X = xL + (xR - xL) * k / 3; on = ramp(t, tk, tk + 0.4)
            ui.set_source_rgba(*(ACCENT if on > 0.5 else (0.3, 0.38, 0.5)), tl_a); ui.arc(X, yT, 9 + 3 * on, 0, 2 * math.pi); ui.fill()
            small(ui, nm, X, yT + 38, tl_a * (0.45 + 0.55 * on), 20, 'c', col=OFFW)
    # --- kit: character card with hexagon monogram (works without a portrait) ---
    for (mono, nm, yrs, role, a0, a1) in (('Y', 'YERMAK', 'c. 1532 – 1585', 'CHEFE COSSACO', 63.7, 68.2),
                                          ('P·I', 'PEDRO, O GRANDE', '1672 – 1725', 'CZAR E PRIMEIRO IMPERADOR', 68.5, 71.6),
                                          ('C·II', 'CATARINA, A GRANDE', '1729 – 1796', 'IMPERATRIZ', 71.9, 76.5)):
        ca = win(t, a0, a1, 0.45, 0.45)
        if ca <= 0: continue
        slide = (1 - ease((t - a0) / 0.5)) * -40
        bx, by = 60 + slide, 820
        ui.set_source_rgba(*NAVYBOX, 0.9 * ca); rrect(ui, bx, by, 560, 150, 10); ui.fill()
        hx, hy, R = bx + 85, by + 75, 58
        hp = [(hx + R * math.cos(math.radians(60 * k - 90)), hy + R * math.sin(math.radians(60 * k - 90))) for k in range(6)]
        ui.move_to(*hp[0]); [ui.line_to(*q) for q in hp[1:]]; ui.close_path()
        ui.set_source_rgba(0.04, 0.09, 0.19, ca); ui.fill_preserve(); ui.set_source_rgba(*ACCENT, ca); ui.set_line_width(4); ui.stroke()
        small(ui, mono, hx, hy + 14, ca, 36 if len(mono) < 3 else 28, 'c', col=ACCENT_HI)
        small(ui, nm, bx + 165, by + 58, ca, 30, 'l', col=OFFW)
        small(ui, yrs, bx + 165, by + 92, ca, 20, 'l', col=ACCENT)
        small(ui, role, bx + 165, by + 124, ca, 18, 'l', col=(0.7, 0.76, 0.86))
    # --- kit: snow particles over Siberia beats ---
    sn = win(t, 58.9, 68.2, 0.8, 0.8)
    if sn > 0:
        rng = np.random.default_rng(11)
        sx_, sy_, sp_, sz_ = rng.random(170), rng.random(170), rng.uniform(25, 70, 170), rng.uniform(1.2, 3.2, 170)
        for i in range(170):
            X = (sx_[i] * OW + 30 * math.sin(t * 0.6 + i)) % OW; Y = (sy_[i] * OH + t * sp_[i]) % OH
            ui.set_source_rgba(1, 1, 1, 0.55 * sn * (sz_[i] / 3.2)); ui.arc(X, Y, sz_[i], 0, 2 * math.pi); ui.fill()
    # final title
    fa = win(t, 79.3, 81.3, 0.4, 0.5)
    if fa > 0:
        label(ui, 'COMO A RÚSSIA FICOU TÃO GRANDE?', 960, 540, 64, fa, 'c', pad=(30, 22))
        ui.set_source_rgba(*ACCENT, fa); ui.rectangle(960 - 260 * fa, 600, 520 * fa, 6); ui.fill()
    # preview tag
    small(ui, 'PRÉVIA v2 · NARRAÇÃO E IMAGENS PROVISÓRIAS', 40, 46, 0.55, 16, 'l')

    ucol, ua = arr(us)
    out = out * (1 - ua[..., None]) + ucol
    # vignette
    out = out * VIG[..., None]
    # channel ident (logo) at the end
    la = win(t, 81.4, 85.0, 0.6, 0.6)
    if la > 0:
        out = out * (1 - 0.92 * la)
        ls = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); lc = cairo.Context(ls)
        d = ramp(t, 81.6, 83.0)
        R = 110; cxh, cyh = 960, 470
        hexp = [(cxh + R * math.cos(math.radians(60 * k - 90)), cyh + R * math.sin(math.radians(60 * k - 90))) for k in range(7)]
        per = 6 * R; lc.set_line_width(8); lc.set_source_rgba(*ACCENT, la)
        lc.set_dash([per * d + 0.1, per]); lc.move_to(*hexp[0])
        for p in hexp[1:]: lc.line_to(*p)
        lc.stroke(); lc.set_dash([])
        small(lc, 'HN', 960, 492, la * ramp(t, 82.3, 83.0), 62, 'c', col=ACCENT_HI)
        small(lc, 'HISTÓRIAS NARRADAS', 960, 660, la * ramp(t, 82.6, 83.4), 58, 'c', col=OFFW)
        small(lc, 'O MUNDO CONTADO NO MAPA', 960, 712, la * ramp(t, 82.9, 83.7), 24, 'c', col=ACCENT)
        lcol, lal = arr(ls)
        out = out * (1 - lal[..., None]) + lcol
    # black fade-in at start
    out = out * ramp(t, 0.0, 0.6)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

yy, xx = np.mgrid[0:OH, 0:OW]
VIG = (1 - 0.38 * np.clip(((xx - OW / 2) / (OW * 0.62)) ** 2 + ((yy - OH / 2) / (OH * 0.66)) ** 2, 0, 1)).astype(np.float32)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for ts in sys.argv[2:]:
            Image.fromarray(render(float(ts))).save(f'{S}/build/still_{ts}.png')
    else:  # range of frames to raw stdout
        a, b = int(sys.argv[2]), int(sys.argv[3])
        out = sys.stdout.buffer
        for f in range(a, b):
            out.write(render(f / FPS).tobytes())
