"""Histórias Narradas — preview v3 renderer (painted map, 2.5D tilt, clouds, badges, frames, year ruler, parchment)."""
import math, sys
import numpy as np, cairo, shapefile
from PIL import Image, ImageFilter
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union

S = '/tmp/claude-0/s/360893055023/scratchpad'
OW, OH, FPS = 1920, 1080, 30
FW, FH = 2304, 1440          # flat (pre-tilt) render size
Image.MAX_IMAGE_PIXELS = None

# ---------------- palette ----------------
ACCENT = (0x3F/255, 0xA9/255, 0xF5/255)
ACCENT_HI = (0x9B/255, 0xD5/255, 0xFF/255)
NAVYBOX = (0x0E/255, 0x22/255, 0x40/255)
OFFW = (0xEA/255, 0xF2/255, 0xFF/255)
RUSC = (0x2F/255, 0x6E/255, 0xE6/255)     # protagonist fill on the painted map
HORDE = (0xA8/255, 0x22/255, 0x1E/255)
GREEN = (0x2F/255, 0xA8/255, 0x4F/255)
CYAN = (0x5F/255, 0xE1/255, 0xFF/255)
GOLD = (0xF2/255, 0xC1/255, 0x4E/255)
BROWN = (0x4A/255, 0x32/255, 0x1C/255)
PARCH_BOX = (0xF4/255, 0xE6/255, 0xC4/255)
SERIF, SANS = 'Cinzel', 'Inter'

# ---------------- projection ----------------
Z4 = 4096
def px(lon, lat):
    lat = max(min(lat, 85.05), -85.05)
    return (lon + 180) / 360 * Z4, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * Z4

# ---------------- base images ----------------
EXT = 820
def wrap(im):
    w, h = im.size; out = Image.new(im.mode, (w + EXT, h)); out.paste(im, (0, 0)); out.paste(im.crop((0, 0, EXT, h)), (w, 0)); return out
base = wrap(Image.open(f'{S}/build/color_z4.png').convert('RGB'))
bmask = wrap(Image.open(f'{S}/build/landmask3.png').convert('L'))
det = Image.open(f'{S}/build/color_d7.png').convert('RGB')
dmask = Image.open(f'{S}/build/detail7_mask3.png').convert('L')
DOX, DOY, DSC = 18176 / 8, 8704 / 8, 8

# ---------------- geometry ----------------
def shp_country(name, shift=False):
    sf = shapefile.Reader(f'{S}/data/ne/ne_50m_admin_0_countries.shp')
    i = [f[0] for f in sf.fields[1:]].index('ADMIN')
    for r, s in zip(sf.records(), sf.shapes()):
        if r[i] == name:
            pts = s.points; parts = list(s.parts) + [len(pts)]; polys = []
            for k in range(len(parts) - 1):
                ring = pts[parts[k]:parts[k + 1]]
                if shift: ring = [((lo + 360) if lo < 0 else lo, la) for lo, la in ring]
                p = Polygon(ring); polys.append(p if p.is_valid else p.buffer(0))
            return unary_union(polys)
RUS = shp_country('Russia', shift=True)
RUS = unary_union([g for g in RUS.geoms if not g.contains(Point(34.1, 45.0))])   # internationally recognised
BRA = shp_country('Brazil')
SIB = RUS.intersection(box(60, 0, 200, 90))
CRIMEA = Polygon([(32.5,45.4),(33.6,46.15),(34.8,45.95),(35.4,45.3),(36.6,45.4),(35.9,45.0),(34.4,44.5),(33.4,44.55),(33.6,45.1)])
MOSCOW1300 = Polygon([(36.3,55.5),(36.9,56.1),(37.6,56.35),(38.4,56.2),(38.7,55.6),(38.3,55.2),(37.5,55.1),(36.8,55.2)])
HORDE_POLY = Polygon([(29.5,45.2),(27.5,48.5),(31,50.5),(35,52),(39,53.5),(44,55.5),(49,56),(53,57.5),(58,57),(63,57),(70,56),(77,54),(82,51),(84,47),(80,44),(76,45),(70,42),(64,42),(60,41.5),(55,41),(52,40.6),(49.5,41.2),(48.3,42),(44,43.5),(40,44),(37.5,45),(33.5,44.4),(30.5,45.5)])
RUS_PRINC = Polygon([(27.5,57.5),(28.5,59.5),(30,61),(33,64.5),(40,65.5),(50,64),(56,62),(52,58.5),(47,57),(44,56),(40,54),(37,53.5),(34,54),(31,55),(28,55.8)])
def rings(geom):
    out = []
    for g in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if g.is_empty or g.geom_type != 'Polygon': continue
        out.append([px(*c) for c in g.exterior.coords])
        for it in g.interiors: out.append([px(*c) for c in it.coords])
    return out
R_RUS, R_SIB, R_CRIMEA, R_MOS, R_HORDE, R_PRINC = map(rings, (RUS, SIB, CRIMEA, MOSCOW1300, HORDE_POLY, RUS_PRINC))
R_BRA = rings(BRA)
RIVERS = []
_rv = shapefile.Reader(f'{S}/data/ne/ne_50m_rivers_lake_centerlines.shp'); _fi = [f[0] for f in _rv.fields[1:]]
for _r, _s in zip(_rv.records(), _rv.shapes()):
    if not _s.points: continue
    b = _s.bbox
    if b[0] < 10 or b[1] < 36 or b[3] > 80 or _r[_fi.index('scalerank')] > 7: continue
    pts = _s.points; parts = list(_s.parts) + [len(pts)]
    for k in range(len(parts) - 1):
        RIVERS.append(([px(*c) for c in pts[parts[k]:parts[k + 1]]], _r[_fi.index('scalerank')]))

# equal-area silhouettes for the parchment panel
BRA_C = BRA.centroid
def laea(geom, lon0, lat0):
    f0 = math.radians(lat0); out = []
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
EA_K = 1250 / (max(_xs) - min(_xs))
def ea_draw(ctx, rs, dx=0, dy=0, scx=980, scy=478):
    for r in rs:
        ctx.move_to(scx + (r[0][0] - EA_CX + dx) * EA_K, scy + (r[0][1] - EA_CY + dy) * EA_K)
        for x, y in r[1:]: ctx.line_to(scx + (x - EA_CX + dx) * EA_K, scy + (y - EA_CY + dy) * EA_K)
        ctx.close_path()

# ---------------- timing ----------------
def ease(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
def win(t, a, b, fi=0.5, fo=0.5): return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))
def lerp(a, b, u): return a + (b - a) * u
def back(u):
    u = min(max(u, 0.0), 1.0); c1 = 1.9; return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2

# ---------------- camera ----------------
def ck(t, lon, lat, span):
    x, y = px(lon, lat); return (t, x, y, span / 360 * Z4)
CAM = [ck(0.0, 60, 36, 250), ck(7.0, 62, 40, 228), ck(14.6, 64, 42, 222),
       ck(16.8, 104, 60, 182), ck(27.0, 104, 60, 176), ck(31.6, 98, 57, 128),
       ck(34.2, 37.8, 55.0, 12.0), ck(44.4, 37.9, 55.2, 10.0),
       ck(47.6, 50, 50.5, 52), ck(53.5, 52, 51.5, 48), ck(58.5, 92, 55, 140),
       ck(59.6, 98, 57, 104), ck(62.8, 98, 57, 98), ck(64.3, 63, 57.0, 34),
       ck(67.6, 63, 57.0, 30), ck(69.0, 31.5, 58.6, 15), ck(71.0, 31.5, 58.6, 13.5),
       ck(72.5, 34.3, 44.4, 13), ck(75.8, 34.3, 44.4, 11.5), ck(78.2, 102, 57, 150), ck(85, 102, 57, 142)]
def camera(t):
    for (t0, x0, y0, w0), (t1, x1, y1, w1) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            u = ease((t - t0) / (t1 - t0))
            return lerp(x0, x1, u), lerp(y0, y1, u), math.exp(lerp(math.log(w0), math.log(w1), u))
    return CAM[-1][1:]

# ---------------- perspective ----------------
OUT_PTS = [(0, 0), (OW, 0), (0, OH), (OW, OH)]
FLAT_PTS = [(FW / 2 - 1130, 40), (FW / 2 + 1130, 40), (FW / 2 - 700, FH - 50), (FW / 2 + 700, FH - 50)]
def homography(src, dst):
    A = []; b = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; b += [u, v]
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return np.append(h, 1).reshape(3, 3)
H_O2F = homography(OUT_PTS, FLAT_PTS)          # output -> flat (for PIL)
H_F2O = np.linalg.inv(H_O2F)
COEFFS = tuple((H_O2F / H_O2F[2, 2]).flatten()[:8])
def f2o(x, y):
    v = H_F2O @ np.array([x, y, 1.0]); return v[0] / v[2], v[1] / v[2]
# map scale: flat px per canvas px so that the screen centre shows `vw` canvas px across
def flat_scale(vw):
    xa = f2o(FW / 2 - 100, FH * 0.55)[0]; xb = f2o(FW / 2 + 100, FH * 0.55)[0]
    return (OW / vw) * (200 / (xb - xa))

# ---------------- procedural textures ----------------
def fbm(n, seed, octaves=(4, 8, 16, 32, 64, 128), gain=0.55):
    rng = np.random.default_rng(seed); acc = np.zeros((n, n), np.float32); w = 1.0; tot = 0
    for o in octaves:
        g = rng.random((o, o)).astype(np.float32)
        g = np.tile(g, (2, 2))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((2 * n, 2 * n), Image.BICUBIC)
        acc += np.asarray(im).astype(np.float32)[:n, :n] / 255 * w; tot += w; w *= gain
    acc /= tot; return (acc - acc.min()) / (acc.max() - acc.min())
CL1 = fbm(1024, 1); CL2 = fbm(1024, 2); CL3 = fbm(1024, 3)
def cloud_alpha(n, thr): return np.clip((n - thr) * 3.2, 0, 1)
CLA = [cloud_alpha(CL1, 0.42), cloud_alpha(CL2, 0.45), cloud_alpha(CL3, 0.40)]
CLS = [0.80 + 0.22 * fbm(1024, 10 + k) for k in range(3)]
CLA_IM = [Image.fromarray((a * 255).astype(np.uint8)) for a in CLA]
CLS_IM = [Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)) for s in CLS]
SHADOW_IM = Image.fromarray((cloud_alpha(fbm(1024, 21), 0.5) * 255).astype(np.uint8))

INK = (0.25, 0.15, 0.07)
def make_oldmap():
    rng = np.random.default_rng(41)
    def up(a): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((OW, OH), Image.BICUBIC)).astype(np.float32) / 255
    fine = up(fbm(1024, 31, octaves=(32, 64, 128, 256, 512))); mid = up(fbm(1024, 32, octaves=(4, 8, 16, 32))); big = up(fbm(1024, 33, octaves=(2, 3, 5)))
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    paper = np.array([0.94, 0.87, 0.71], np.float32); aged = np.array([0.80, 0.65, 0.42], np.float32)
    k = np.clip(0.05 + 0.45 * big + 0.25 * (mid - 0.5), 0, 1)[..., None]
    img = paper * (1 - k) + aged * k
    img = img * (0.92 + 0.12 * fine[..., None])
    # water / tea stains with darker rims
    for _ in range(8):
        cx, cy = rng.uniform(0, OW), rng.uniform(0, OH); r = rng.uniform(70, 260)
        dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r + (mid - 0.5) * 0.6
        f = 0.07 * np.clip((1 - dd) * 5, 0, 1) + 0.16 * np.exp(-((dd - 1) / 0.035) ** 2)
        img = img * (1 - f[..., None]) + aged * 0.7 * f[..., None]
    # foxing spots
    for _ in range(90):
        cx, cy = rng.uniform(0, OW), rng.uniform(0, OH); r = rng.uniform(1.5, 7)
        x0_, x1_, y0_, y1_ = int(max(cx - 4 * r, 0)), int(min(cx + 4 * r, OW)), int(max(cy - 4 * r, 0)), int(min(cy + 4 * r, OH))
        sub = np.exp(-(((xx[y0_:y1_, x0_:x1_] - cx) ** 2 + (yy[y0_:y1_, x0_:x1_] - cy) ** 2) / (r * r)))
        img[y0_:y1_, x0_:x1_] *= (1 - rng.uniform(0.12, 0.35) * sub)[..., None]
    # fold creases (one vertical, one horizontal)
    fx = OW * 0.5 + (mid - 0.5) * 6; fy = OH * 0.52 + (mid - 0.5) * 6
    for d_ in (xx - fx, yy - fy):
        img = img * (1 - 0.10 * np.exp(-(d_ / 2.5) ** 2) + 0.05 * np.exp(-((d_ - 6) / 6) ** 2) - 0.04 * np.exp(-((d_ + 10) / 14) ** 2))[..., None]
    # worn, darkened, slightly burnt edges
    d = np.minimum.reduce([xx, OW - 1 - xx, yy, OH - 1 - yy]) + (mid - 0.5) * 70 + (fine - 0.5) * 14
    edge = (np.clip(1 - d / 190, 0, 1) ** 1.7)[..., None]
    img = img * (1 - 0.55 * edge) + np.array([0.45, 0.28, 0.12]) * 0.55 * edge
    burn = (np.clip(1 - d / 22, 0, 1) ** 1.3)[..., None]
    img = img * (1 - 0.85 * burn) + np.array([0.15, 0.08, 0.03]) * 0.85 * burn
    return np.clip(img, 0, 1).astype(np.float32)

def fleur(ctx, x, y, s):
    """Simple fleur-de-lis pointing up; (x, y) = base centre, s = height."""
    u = s / 100
    ctx.move_to(x, y - 100 * u)
    ctx.curve_to(x + 16 * u, y - 78 * u, x + 18 * u, y - 52 * u, x + 6 * u, y - 30 * u)
    ctx.line_to(x - 6 * u, y - 30 * u)
    ctx.curve_to(x - 18 * u, y - 52 * u, x - 16 * u, y - 78 * u, x, y - 100 * u); ctx.close_path()
    for sg in (1, -1):
        ctx.move_to(x + sg * 5 * u, y - 26 * u)
        ctx.curve_to(x + sg * 22 * u, y - 70 * u, x + sg * 58 * u, y - 62 * u, x + sg * 48 * u, y - 36 * u)
        ctx.curve_to(x + sg * 42 * u, y - 48 * u, x + sg * 26 * u, y - 44 * u, x + sg * 18 * u, y - 22 * u); ctx.close_path()
    rrect(ctx, x - 24 * u, y - 30 * u, 48 * u, 9 * u, 2 * u)
    ctx.move_to(x - 6 * u, y - 21 * u); ctx.line_to(x + 6 * u, y - 21 * u); ctx.line_to(x + 3 * u, y); ctx.line_to(x - 3 * u, y); ctx.close_path()

def compass_rose(ctx, cx, cy, R):
    cream = (0.96, 0.90, 0.76); navy = (0.10, 0.19, 0.36); red = (0.50, 0.16, 0.10); gold = (0.76, 0.58, 0.26)
    # outer degree ring
    ctx.set_source_rgba(*cream, 0.55); ctx.arc(cx, cy, R, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*INK, 1); ctx.set_line_width(2.6); ctx.arc(cx, cy, R, 0, 2 * math.pi); ctx.stroke()
    ctx.set_line_width(1.1); ctx.arc(cx, cy, R * 0.90, 0, 2 * math.pi); ctx.stroke(); ctx.arc(cx, cy, R * 0.87, 0, 2 * math.pi); ctx.stroke()
    for dgr in range(0, 360, 5):
        an = math.radians(dgr); r0 = R * (0.90 if dgr % 10 == 0 else 0.945)
        ctx.move_to(cx + math.cos(an) * r0, cy + math.sin(an) * r0); ctx.line_to(cx + math.cos(an) * R, cy + math.sin(an) * R)
    ctx.set_line_width(1.0); ctx.stroke()
    # inner decorative rings
    ctx.set_line_width(1.0); ctx.arc(cx, cy, R * 0.42, 0, 2 * math.pi); ctx.stroke()
    ctx.set_dash([2, 4]); ctx.arc(cx, cy, R * 0.47, 0, 2 * math.pi); ctx.stroke(); ctx.set_dash([])
    def point(an_deg, L, w, light, dark):
        an = math.radians(an_deg - 90)
        tx, ty = cx + math.cos(an) * L, cy + math.sin(an) * L
        lx, ly = cx + math.cos(an - math.pi / 2) * w, cy + math.sin(an - math.pi / 2) * w
        rx, ry = cx + math.cos(an + math.pi / 2) * w, cy + math.sin(an + math.pi / 2) * w
        for (bx, by), col in (((lx, ly), light), ((rx, ry), dark)):
            ctx.move_to(cx, cy); ctx.line_to(tx, ty); ctx.line_to(bx, by); ctx.close_path()
            ctx.set_source_rgba(*col, 1); ctx.fill_preserve(); ctx.set_source_rgba(*INK, 1); ctx.set_line_width(0.9); ctx.stroke()
    for k in range(16): point(11.25 + 22.5 * k, R * 0.58, R * 0.045, cream, gold)
    for k in range(8): point(22.5 + 45 * k, R * 0.70, R * 0.065, cream, INK)
    for k in range(4): point(45 + 90 * k, R * 0.82, R * 0.095, cream, red)
    for k in range(4): point(90 * k, R * (1.0 if k else 1.04), R * 0.125, cream, navy)
    ctx.set_source_rgba(*cream, 1); ctx.arc(cx, cy, R * 0.07, 0, 2 * math.pi); ctx.fill_preserve()
    ctx.set_source_rgba(*INK, 1); ctx.set_line_width(1.2); ctx.stroke(); ctx.arc(cx, cy, R * 0.025, 0, 2 * math.pi); ctx.fill()
    # fleur-de-lis on north, letters on the other cardinals
    fleur(ctx, cx, cy - R * 1.06, R * 0.36); ctx.set_source_rgba(*navy, 1); ctx.fill_preserve(); ctx.set_source_rgba(*INK, 1); ctx.set_line_width(1); ctx.stroke()
    for lt, an in (('L', 90), ('S', 180), ('O', 270)):
        a_ = math.radians(an - 90); text_at(ctx, lt, cx + math.cos(a_) * R * 1.13, cy + math.sin(a_) * R * 1.13 + 11, 30, 1, SERIF, INK)

def make_panel_bg(info=True):
    img = make_oldmap()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c = cairo.Context(surf)
    RX, RY, RR = 235, 275, 128
    # rhumb lines (portolan style) from the rose and from two secondary centres
    for (ox, oy, al) in ((RX, RY, 0.20), (1650, 560, 0.10), (700, 980, 0.08)):
        for k in range(32):
            an = math.radians(11.25 * k)
            c.move_to(ox, oy); c.line_to(ox + math.cos(an) * 2600, oy + math.sin(an) * 2600)
            c.set_source_rgba(*((0.50, 0.16, 0.10) if k % 8 == 4 else INK), al * (1.6 if k % 4 == 0 else 1)); c.set_line_width(1.1 if k % 4 == 0 else 0.7); c.stroke()
    # neat-line border with alternating degree scale
    for ins, lw in ((34, 3.0), (52, 1.2)):
        c.rectangle(ins, ins, OW - 2 * ins, OH - 2 * ins); c.set_source_rgba(*INK, 0.9); c.set_line_width(lw); c.stroke()
    seg = 64; k = 0
    for x in range(40, OW - 40, seg):
        if k % 2 == 0:
            c.rectangle(x, 38, min(seg, OW - 40 - x), 10); c.rectangle(x, OH - 48, min(seg, OW - 40 - x), 10)
        k += 1
    k = 0
    for y in range(40, OH - 40, seg):
        if k % 2 == 0:
            c.rectangle(38, y, 10, min(seg, OH - 40 - y)); c.rectangle(OW - 48, y, 10, min(seg, OH - 40 - y))
        k += 1
    c.set_source_rgba(*INK, 0.75); c.fill()
    compass_rose(c, RX, RY, RR)
    # scale bar (true scale of the equal-area panel)
    sx, sy = 90, 985; u = 500 * EA_K
    for i in (range(4) if info else ()):
        c.rectangle(sx + i * u, sy, u, 10); c.set_source_rgba(*(INK if i % 2 == 0 else (0.96, 0.90, 0.76)), 1); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(1); c.stroke()
    for i, lab in (((0, '0'), (2, '1.000'), (4, '2.000 KM')) if info else ()):
        text_at(c, lab, sx + i * u, sy - 8, 15, 1, SERIF, INK, 'c' if i < 4 else 'l')
    if info: text_at(c, 'PROJEÇÃO DE ÁREA IGUAL · MESMA ESCALA', OW - 80, 92, 17, 0.9, SERIF, INK, 'r', spacing=0.04)
    col, al = arr(surf, OW, OH)
    img = img * (1 - al[..., None]) + col
    tex = img.mean(axis=2) / 0.80
    return img.astype(np.float32), np.clip(tex, 0.55, 1.08).astype(np.float32)

def cartouche(ctx, cx, cy, w, h, a):
    x, y = cx - w / 2, cy - h / 2
    ctx.set_source_rgba(0.96, 0.90, 0.76, 0.92 * a); rrect(ctx, x, y, w, h, 6); ctx.fill()
    ctx.set_source_rgba(*INK, a); ctx.set_line_width(2.4); rrect(ctx, x, y, w, h, 6); ctx.stroke()
    ctx.set_line_width(1); rrect(ctx, x + 7, y + 7, w - 14, h - 14, 4); ctx.stroke()
    for (px_, py_) in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
        ctx.save(); ctx.translate(px_, py_); ctx.rotate(math.pi / 4)
        ctx.rectangle(-7, -7, 14, 14); ctx.set_source_rgba(0.96, 0.90, 0.76, a); ctx.fill_preserve(); ctx.set_source_rgba(*INK, a); ctx.set_line_width(1.6); ctx.stroke(); ctx.restore()

# ---------------- drawing helpers ----------------
def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()
def path(ctx, rs):
    for r in rs:
        ctx.move_to(*r[0]); [ctx.line_to(*p) for p in r[1:]]; ctx.close_path()
def font(ctx, fam, size, bold=True):
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)
def text_at(ctx, s, x, y, size, a, fam=SANS, col=OFFW, anchor='c', spacing=0.0, shadow=0.0, glow=None):
    if a <= 0.01: return
    font(ctx, fam, size)
    widths = [ctx.text_extents(ch)[4] for ch in s]
    tw = sum(widths) + spacing * size * (len(s) - 1)
    x0 = x - tw / 2 if anchor == 'c' else (x if anchor == 'l' else x - tw)
    def run(dx, dy):
        cx = x0 + dx
        for ch, w in zip(s, widths):
            ctx.move_to(cx, y + dy); ctx.show_text(ch); cx += w + spacing * size
    if shadow > 0:
        for k in range(1, 4):
            ctx.set_source_rgba(0, 0, 0, shadow * a / k); run(k * 1.6, k * 2.0)
    if glow:
        for k in (6, 3):
            ctx.save(); ctx.set_source_rgba(*glow, 0.10 * a)
            cx = x0
            for ch, w in zip(s, widths):
                ctx.move_to(cx, y); ctx.text_path(ch); cx += w + spacing * size
            ctx.set_line_width(k); ctx.stroke(); ctx.restore()
    ctx.set_source_rgba(*col, a); run(0, 0)
def callout(ctx, s, x, y, size, a, anchor='l'):
    if a <= 0.01: return
    font(ctx, SANS, size); xb, yb, tw, th, _, _ = ctx.text_extents(s)
    asc = size * 0.73; w, h = tw + 32, asc + 18
    bx = x if anchor == 'l' else (x - w / 2 if anchor == 'c' else x - w); by = y - h / 2
    ctx.set_source_rgba(0, 0, 0, 0.35 * a); rrect(ctx, bx + 3, by + 4, w, h, 4); ctx.fill()
    ctx.set_source_rgba(*NAVYBOX, 0.94 * a); rrect(ctx, bx, by, w, h, 4); ctx.fill()
    ctx.set_source_rgba(*ACCENT, a); ctx.rectangle(bx, by, 5, h); ctx.fill()
    ctx.set_source_rgba(*OFFW, a); ctx.move_to(bx + 16 - xb, by + 9 + asc); ctx.show_text(s)
    return bx, by, w, h
def bignumber(ctx, num, x, y, a, sub=None):
    r = callout(ctx, num, x, y, 78, a, 'c')
    if r and sub:
        font(ctx, SANS, 24); xb, yb, tw, th, _, _ = ctx.text_extents(sub)
        bx, by = x - (tw + 28) / 2, r[1] + r[3] + 10
        ctx.set_source_rgba(*ACCENT, a); rrect(ctx, bx, by, tw + 28, 40, 4); ctx.fill()
        ctx.set_source_rgba(*NAVYBOX, a); ctx.move_to(bx + 14 - xb, by + 28); ctx.show_text(sub)

# --- badges (icon in a dark circle, pops in) ---
def icon(ctx, kind, x, y, r):
    if kind == 'coin':
        for k, dy in enumerate((10, 2, -6)):
            g = cairo.LinearGradient(x - r * .5, 0, x + r * .5, 0)
            g.add_color_stop_rgb(0, .85, .62, .16); g.add_color_stop_rgb(.5, 1, .86, .4); g.add_color_stop_rgb(1, .78, .55, .12)
            ctx.save(); ctx.translate(x, y + dy * r / 34); ctx.scale(1, .45); ctx.arc(0, 0, r * .52, 0, 2 * math.pi); ctx.restore()
            ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.45, .3, .05, 1); ctx.set_line_width(1.5); ctx.stroke()
    elif kind == 'crown':
        s = r / 34; pts = [(-22, 12), (-24, -12), (-11, 0), (0, -18), (11, 0), (24, -12), (22, 12)]
        ctx.move_to(x + pts[0][0] * s, y + pts[0][1] * s); [ctx.line_to(x + a * s, y + b * s) for a, b in pts[1:]]; ctx.close_path()
        g = cairo.LinearGradient(0, y - 18 * s, 0, y + 12 * s); g.add_color_stop_rgb(0, 1, .88, .45); g.add_color_stop_rgb(1, .8, .55, .1)
        ctx.set_source(g); ctx.fill()
        for a, b in ((-24, -12), (0, -18), (24, -12)):
            ctx.arc(x + a * s, y + b * s, 3.2 * s, 0, 2 * math.pi); ctx.set_source_rgb(1, .93, .6); ctx.fill()
    elif kind == 'swords':
        for ang in (-45, 45):
            ctx.save(); ctx.translate(x, y); ctx.rotate(math.radians(ang)); s = r / 34
            ctx.rectangle(-3 * s, -24 * s, 6 * s, 34 * s); ctx.set_source_rgb(.88, .9, .93); ctx.fill()
            ctx.rectangle(-10 * s, 10 * s, 20 * s, 4 * s); ctx.set_source_rgb(.55, .36, .18); ctx.fill()
            ctx.rectangle(-2.5 * s, 14 * s, 5 * s, 9 * s); ctx.set_source_rgb(.4, .26, .12); ctx.fill(); ctx.restore()
    elif kind == 'question':
        text_at(ctx, '?', x, y + r * .42, r * 1.2, 1, SANS, OFFW)
    elif kind == 'clock':
        ctx.arc(x, y, r * .55, 0, 2 * math.pi); ctx.set_source_rgb(*OFFW); ctx.set_line_width(3); ctx.stroke()
        ctx.move_to(x, y); ctx.line_to(x, y - r * .4); ctx.move_to(x, y); ctx.line_to(x + r * .3, y); ctx.stroke()
    elif kind == 'city':
        s = r / 34; ctx.set_source_rgb(*OFFW)
        ctx.move_to(x - 22 * s, y - 6 * s); ctx.line_to(x, y - 20 * s); ctx.line_to(x + 22 * s, y - 6 * s); ctx.close_path(); ctx.fill()
        for k in (-15, -5, 5, 15): ctx.rectangle(x + (k - 2.5) * s, y - 4 * s, 5 * s, 16 * s); ctx.fill()
        ctx.rectangle(x - 22 * s, y + 13 * s, 44 * s, 4 * s); ctx.fill()
    elif kind == 'snow':
        ctx.set_source_rgb(*OFFW); ctx.set_line_width(3)
        for k in range(3):
            a_ = math.radians(60 * k); ctx.move_to(x - math.cos(a_) * r * .55, y - math.sin(a_) * r * .55); ctx.line_to(x + math.cos(a_) * r * .55, y + math.sin(a_) * r * .55)
        ctx.stroke()
def badge(ctx, kind, x, y, t, t0, t1, r=34):
    if t < t0 or t > t1: return
    a = win(t, t0, t1, 0.25, 0.35); sc = max(back((t - t0) / 0.45), 0.02)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.translate(-x, -y)
    ctx.set_source_rgba(0, 0, 0, .35 * a); ctx.arc(x + 3, y + 4, r + 4, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(.07, .09, .12, .95 * a); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(.85, .88, .92, a); ctx.set_line_width(3); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    ctx.push_group(); icon(ctx, kind, x, y, r); ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    ctx.restore()

# --- metallic portrait frame (monogram placeholder until a real painting is dropped in) ---
def frame_card(ctx, x, y, w, h, mono, name, yrs, a, slide=0):
    if a <= 0.01: return
    x += slide
    ctx.set_source_rgba(0, 0, 0, .45 * a); rrect(ctx, x + 6, y + 8, w, h, 14); ctx.fill()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    for st, c in ((0, (.80, .84, .90)), (.3, (.45, .50, .58)), (.55, (.92, .95, 1)), (.8, (.42, .47, .55)), (1, (.75, .80, .88))): g.add_color_stop_rgba(st, *c, a)
    ctx.set_source(g); rrect(ctx, x, y, w, h, 14); ctx.fill()
    ix, iy, iw, ih = x + 10, y + 10, w - 20, h - 20
    rg = cairo.RadialGradient(ix + iw * .5, iy + ih * .4, 10, ix + iw * .5, iy + ih * .4, ih * .8)
    rg.add_color_stop_rgba(0, .20, .25, .36, a); rg.add_color_stop_rgba(1, .04, .06, .12, a)
    ctx.set_source(rg); rrect(ctx, ix, iy, iw, ih, 8); ctx.fill()
    text_at(ctx, mono, x + w / 2, iy + ih * .48, 74 if len(mono) < 3 else 58, a, SERIF, ACCENT_HI, shadow=.5)
    ctx.set_source_rgba(0, 0, 0, .55 * a); ctx.rectangle(ix, iy + ih - 74, iw, 74); ctx.fill()
    text_at(ctx, name, x + w / 2, iy + ih - 40, 22 if len(name) < 16 else 19, a, SERIF, OFFW)
    text_at(ctx, yrs, x + w / 2, iy + ih - 14, 17, a, SANS, ACCENT_HI)
    for yy in (y, y + h):
        ctx.save(); ctx.translate(x + w / 2, yy); ctx.rotate(math.pi / 4)
        ctx.set_source_rgba(.92, .95, 1, a); ctx.rectangle(-9, -9, 18, 18); ctx.fill()
        ctx.set_source_rgba(.4, .45, .55, a); ctx.set_line_width(2); ctx.rectangle(-9, -9, 18, 18); ctx.stroke(); ctx.restore()

_RC = {}
def real_card(ctx, rel, fx, x, y, w, h, name, yrs, a, slide=0):
    if a <= 0.01: return
    x += slide; iw, ih = int(w - 20), int(h - 20)
    key = (rel, iw, ih)
    if key not in _RC:
        im = Image.open('/home/user/fvop/canal-historia/01-russia/assets/' + rel).convert('RGB'); W_, H_ = im.size
        sc = max(iw / W_, ih / H_); nw, nh = int(W_ * sc) + 1, int(H_ * sc) + 1
        im = im.resize((nw, nh), Image.LANCZOS); x0 = int((nw - iw) * fx); y0 = int((nh - ih) * 0.3)
        im = im.crop((x0, y0, x0 + iw, y0 + ih)).convert('RGBA')
        b = np.asarray(im)[..., [2, 1, 0, 3]].copy(order='C')
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, iw, ih); np.ndarray((ih, iw, 4), np.uint8, surf.get_data())[:] = b; surf.mark_dirty()
        _RC[key] = surf
    ctx.set_source_rgba(0, 0, 0, .45 * a); rrect(ctx, x + 6, y + 8, w, h, 14); ctx.fill()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    for st, c in ((0, (.80, .84, .90)), (.3, (.45, .50, .58)), (.55, (.92, .95, 1)), (.8, (.42, .47, .55)), (1, (.75, .80, .88))): g.add_color_stop_rgba(st, *c, a)
    ctx.set_source(g); rrect(ctx, x, y, w, h, 14); ctx.fill()
    ix, iy = int(x + 10), int(y + 10)
    ctx.save(); rrect(ctx, ix, iy, iw, ih, 8); ctx.clip(); ctx.set_source_surface(_RC[key], ix, iy); ctx.paint_with_alpha(a); ctx.restore()
    ctx.set_source_rgba(0, 0, 0, .62 * a); ctx.rectangle(ix, iy + ih - 74, iw, 74); ctx.fill()
    text_at(ctx, name, x + w / 2, iy + ih - 40, 22 if len(name) < 16 else 19, a, SERIF, OFFW)
    text_at(ctx, yrs, x + w / 2, iy + ih - 14, 17, a, SANS, ACCENT_HI)

# --- year ruler (bottom) ---
def ruler(ctx, year, a):
    if a <= 0.01: return
    bw, gap = 96, 7; n = 7; tot = n * bw + (n - 1) * gap; x0 = OW / 2 - tot / 2; y0 = OH - 70
    ctx.set_source_rgba(.03, .06, .12, .75 * a); rrect(ctx, x0 - 9, y0 - 9, tot + 18, 56, 7); ctx.fill()
    for k in range(n):
        yv = year - 3 + k; cur = k == 3; x = x0 + k * (bw + gap)
        ctx.set_source_rgba(*(ACCENT if cur else OFFW), a * (1 if cur else .92)); rrect(ctx, x, y0, bw, 38, 3); ctx.fill()
        text_at(ctx, str(yv), x + bw / 2, y0 + 27, 22, a, SANS, NAVYBOX if not cur else (1, 1, 1))

# --- stripe route & curved arrow (map plane, flat coords) ---
def stripe_route(ctx, pts, prog, c1, c2, w0, w1, a):
    if a <= 0.01 or prog <= 0: return
    L = [0]
    for p, q in zip(pts, pts[1:]): L.append(L[-1] + math.dist(p, q))
    tot = L[-1]; lim = prog * tot; step = 16; d = 0; k = 0
    def at(dd):
        for i in range(1, len(pts)):
            if L[i] >= dd:
                f = (dd - L[i - 1]) / max(L[i] - L[i - 1], 1e-6)
                return lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f), math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
        return pts[-1][0], pts[-1][1], 0
    while d < lim:
        d2 = min(d + step, lim)
        xa, ya, an = at(d); xb, yb, _ = at(d2); w = lerp(w0, w1, d / tot) / 2
        nx, ny = -math.sin(an) * w, math.cos(an) * w
        ctx.move_to(xa + nx, ya + ny); ctx.line_to(xb + nx, yb + ny); ctx.line_to(xb - nx, yb - ny); ctx.line_to(xa - nx, ya - ny); ctx.close_path()
        ctx.set_source_rgba(*(c1 if k % 2 == 0 else c2), a); ctx.fill(); d = d2; k += 1
def curved_arrow(ctx, p0, p1, bend, prog, width, col, a):
    if a <= 0.01 or prog <= 0: return
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; c = (mx - dy * bend, my + dx * bend)
    pts = [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]) for u in np.linspace(0, prog, 60)]
    for wv, cc in ((width + 12, (1, 1, 1)), (width, col)):
        ctx.set_source_rgba(*cc, a); ctx.set_line_width(wv); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:-3]]; ctx.stroke()
    (xa, ya), (xb, yb) = pts[-4], pts[-1]; an = math.atan2(yb - ya, xb - xa); hl = width * 2.4
    for grow, cc in ((9, (1, 1, 1)), (0, col)):
        ctx.move_to(xb + math.cos(an) * (grow * .8), yb + math.sin(an) * (grow * .8))
        ctx.line_to(xb - math.cos(an - .55) * (hl + grow), yb - math.sin(an - .55) * (hl + grow))
        ctx.line_to(xb - math.cos(an + .55) * (hl + grow), yb - math.sin(an + .55) * (hl + grow)); ctx.close_path()
        ctx.set_source_rgba(*cc, a); ctx.fill()

# ---------------- frame ----------------
def sample(img, x0, y0, x1, y1, size, rs=Image.BILINEAR): return img.resize(size, rs, box=(x0, y0, x1, y1))
def arr(surf, w, h):
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data()).astype(np.float32) / 255
    return a[..., [2, 1, 0]], a[..., 3]

PARCH, PTEX = make_panel_bg()

OCEANS = [('OCEANO ÁRTICO', 72, 77.0, 60, 400, 34), ('OCEANO PACÍFICO', 170, 43, 60, 400, 34), ('OCEANO ATLÂNTICO', -36, 30, 150, 400, 34),
          ('MAR NEGRO', 34.5, 43.3, 6, 75, 28), ('MAR CÁSPIO', 50.8, 41.6, 6, 75, 26), ('MAR BÁLTICO', 19.6, 58.0, 8, 75, 26),
          ('MAR BRANCO', 38.6, 66.0, 8, 60, 24), ('MAR DE AZOV', 36.6, 46.2, 5, 18, 20), ('MAR DE OKHOTSK', 149, 54.2, 40, 160, 24)]

def cloud_layer(out, t, T0, T1, year=None):
    u = (t - T0) / (T1 - T0)
    if u <= 0 or u >= 1: return out
    cov = math.sin(math.pi * u) ** 0.55
    def lay(k, o, w=1.0):
        sc = 1.0 + u * 1.6 + k * 0.45
        n = 1024 / sc; cx, cy = 512 + k * 60, 512 - k * 40
        bx = (cx - n / 2, cy - n * 9 / 32, cx + n / 2, cy + n * 9 / 32)
        al = np.asarray(CLA_IM[k].resize((OW // 2, OH // 2), Image.BILINEAR, box=bx).resize((OW, OH), Image.BILINEAR)).astype(np.float32) / 255
        sh = np.asarray(CLS_IM[k].resize((OW // 2, OH // 2), Image.BILINEAR, box=bx).resize((OW, OH), Image.BILINEAR)).astype(np.float32) / 255
        al = np.clip(al * 1.5 * cov + (cov - 0.75) * 2.2, 0, 1) * w
        col = np.stack([sh * .93, sh * .96, sh * 1.0], -1)
        return o * (1 - al[..., None]) + col * al[..., None]
    out = lay(2, out); out = lay(1, out)
    ya = float(np.clip(cov * 1.8 - 0.4, 0, 1)) if year else 0.0
    if year:
        if ya > 0:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c = cairo.Context(surf)
            sc = lerp(0.85, 1.25, u); c.translate(OW / 2, OH / 2); c.scale(sc, sc); c.translate(-OW / 2, -OH / 2)
            font(c, SANS, 330); xb, yb, tw, th, _, _ = c.text_extents(year); x0 = OW / 2 - tw / 2 - xb; y0 = OH / 2 + th / 2
            c.move_to(x0 + 30, y0 + 48); c.text_path(year); c.set_source_rgba(0.1, 0.15, 0.25, 0.25 * ya); c.fill()
            for k in range(26, 0, -1):
                f_ = k / 26
                c.move_to(x0 + k * 1.0, y0 + k * 1.5); c.text_path(year)
                c.set_source_rgba(lerp(.30, .07, f_), lerp(.47, .16, f_), lerp(.70, .33, f_), ya); c.fill()
            g = cairo.LinearGradient(0, y0 - th, 0, y0)
            g.add_color_stop_rgba(0, 1, 1, 1, ya); g.add_color_stop_rgba(.55, .86, .93, 1, ya); g.add_color_stop_rgba(1, .62, .78, .96, ya)
            c.move_to(x0, y0); c.text_path(year); c.set_source(g); c.fill_preserve()
            c.set_source_rgba(.05, .14, .30, ya); c.set_line_width(3); c.stroke()
            tc, ta = arr(surf, OW, OH); out = out * (1 - ta[..., None]) + tc
    out = lay(0, out, 1 - 0.75 * ya)
    return out

def render(t):
    cx, cy, vw = camera(t)
    s = flat_scale(vw)
    x0, y0 = cx - (FW / 2) / s, cy - (FH * 0.55) / s
    vwf, vhf = FW / s, FH / s
    bg = np.asarray(sample(base, x0, y0, x0 + vwf, y0 + vhf, (FW, FH))).astype(np.float32) / 255
    lm = np.asarray(sample(bmask, x0, y0, x0 + vwf, y0 + vhf, (FW, FH))).astype(np.float32) / 255
    dx0, dy0 = (x0 - DOX) * DSC, (y0 - DOY) * DSC; dx1, dy1 = dx0 + vwf * DSC, dy0 + vhf * DSC
    inside = dx0 >= 0 and dy0 >= 0 and dx1 <= det.size[0] and dy1 <= det.size[1]
    wdet = ramp(-vw, -420, -260) if inside else 0.0
    if wdet > 0:
        dbg = np.asarray(sample(det, dx0, dy0, dx1, dy1, (FW, FH))).astype(np.float32) / 255
        dlm = np.asarray(sample(dmask, dx0, dy0, dx1, dy1, (FW, FH))).astype(np.float32) / 255
        bg = bg * (1 - wdet) + dbg * wdet; lm = lm * (1 - wdet) + dlm * wdet
    # drifting cloud shadows
    sh = np.asarray(SHADOW_IM.resize((FW // 4, FH // 4), Image.BILINEAR, box=((t * 6) % 512, 100 + (t * 2) % 200, (t * 6) % 512 + 512, 100 + (t * 2) % 200 + 320)).resize((FW, FH), Image.BILINEAR)).astype(np.float32) / 255
    bg = bg * (1 - 0.22 * sh[..., None])
    span = vw / Z4 * 360
    rs_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); rc = cairo.Context(rs_); rc.scale(s, s); rc.translate(-x0, -y0)
    rc.set_line_cap(cairo.LINE_CAP_ROUND); rc.set_line_join(cairo.LINE_JOIN_ROUND)
    for pts_, rk in RIVERS:
        rc.move_to(*pts_[0]); [rc.line_to(*q) for q in pts_[1:]]
        rc.set_line_width(min(1.6 + 0.20 * s, 7.0) * (1.25 if rk <= 3 else 0.85) / s); rc.set_source_rgba(0.33, 0.72, 0.95, 0.9 * ramp(-span, -200, -120)); rc.stroke()
    rcol, ra = arr(rs_, FW, FH); bg = bg * (1 - ra[..., None]) + rcol

    # ---- territory surface (flat, map coords) ----
    ts = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); tc = cairo.Context(ts); tc.scale(s, s); tc.translate(-x0, -y0); lw = 1 / s
    ls_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); lc = cairo.Context(ls_)     # flat lines/labels (map plane)
    mc = cairo.Context(ls_); mc.scale(s, s); mc.translate(-x0, -y0)
    def fl(lon, lat):
        X, Y = px(lon, lat); return (X - x0) * s, (Y - y0) * s
    def scr(lon, lat): return f2o(*fl(lon, lat))

    panel = max(win(t, 8.0, 15.4, 0.5, 0.7), win(t, 27.7, 32.0, 0.5, 0.5))
    rus_a = (win(t, 0.6, 32.6, 0.4, 0.8) + ramp(t, 76.6, 78.6) * (1 - ramp(t, 81.0, 81.6))) * (1 - panel)
    if rus_a > 0:
        wipe = lerp(18, 195, ramp(t, 0.8, 3.6)) if t < 30 else lerp(18, 195, ramp(t, 76.6, 78.8))
        tc.save(); wx, _ = px(wipe, 0); tc.rectangle(-1e5, -1e5, wx + 1e5, 2e5); tc.clip()
        path(tc, R_RUS); tc.set_source_rgba(*RUSC, 0.78 * rus_a); tc.fill(); tc.restore()
        mc.save(); wx, _ = px(wipe, 0); mc.rectangle(-1e5, -1e5, wx + 1e5, 2e5); mc.clip()
        path(mc, R_RUS); mc.set_source_rgba(1, 1, 1, 0.85 * rus_a); mc.set_line_width(2.2 * lw); mc.stroke(); mc.restore()
    dash_a = win(t, 54.5, 77.2, 1.2, 0.8)
    if dash_a > 0:
        mc.save(); path(mc, R_RUS); mc.set_dash([12 * lw, 8 * lw]); mc.set_line_width(2.5 * lw); mc.set_source_rgba(1, 1, 1, 0.8 * dash_a); mc.stroke(); mc.restore()
    bra_a = win(t, 7.0, 8.8, 0.5, 0.4)
    if bra_a > 0:
        path(tc, R_BRA); tc.set_source_rgba(*GREEN, 0.8 * bra_a); tc.fill()
        path(mc, R_BRA); mc.set_source_rgba(1, 1, 1, bra_a); mc.set_line_width(2.2 * lw); mc.stroke()
    tz_a = win(t, 15.4, 27.8, 0.6, 0.6)
    if tz_a > 0:
        tc.save(); path(tc, R_RUS); tc.clip()
        nshow = int(min(11, max(0, (t - 15.6) / 2.2 * 11 + 1)))
        for k in range(min(nshow, 11)):
            xa, _ = px(22.5 + 15 * k, 0); xb, _ = px(37.5 + 15 * k, 0)
            if k % 2: tc.rectangle(xa, -1e5, xb - xa, 2e5); tc.set_source_rgba(0.02, 0.08, 0.25, 0.35 * tz_a); tc.fill()
        tc.restore()
        mc.save(); path(mc, R_RUS); mc.clip()
        for k in range(min(nshow, 11)):
            xb, _ = px(37.5 + 15 * k, 0); mc.move_to(xb, -1e5); mc.line_to(xb, 1e5)
        mc.set_source_rgba(1, 1, 1, 0.55 * tz_a); mc.set_line_width(1.5 * lw); mc.stroke(); mc.restore()
    mos_a = win(t, 36.4, 59.2, 1.0, 0.8)
    if mos_a > 0:
        g = max(ramp(t, 36.6, 38.2), 0.001); mx, my = px(37.6, 55.75)
        for ctx_, fill in ((tc, True), (mc, False)):
            ctx_.save(); ctx_.translate(mx, my); ctx_.scale(g, g); ctx_.translate(-mx, -my); path(ctx_, R_MOS)
            if fill: ctx_.set_source_rgba(*RUSC, 0.85 * mos_a); ctx_.fill()
            else: ctx_.set_source_rgba(1, 1, 1, mos_a); ctx_.set_line_width(2.4 * lw); ctx_.stroke()
            ctx_.restore()
    hz = win(t, 47.3, 59.4, 0.8, 1.0)
    if hz > 0:
        sx, sy = px(47.2, 46.6); rad = lerp(0, 1600, ramp(t, 47.4, 50.6))
        for ctx_, fill in ((tc, True), (mc, False)):
            ctx_.save(); ctx_.arc(sx, sy, rad, 0, 2 * math.pi); ctx_.clip(); path(ctx_, R_HORDE)
            if fill: ctx_.set_source_rgba(*HORDE, 0.78 * hz); ctx_.fill()
            else: ctx_.set_source_rgba(1, 1, 1, 0.85 * hz); ctx_.set_line_width(2.2 * lw); ctx_.stroke()
            ctx_.restore()
        pa = hz * ramp(t, 49.4, 50.6)
        if pa > 0:
            mc.save(); path(mc, R_PRINC); mc.set_dash([12 * lw, 8 * lw]); mc.set_line_width(3.5 * lw); mc.set_source_rgba(1, .85, .8, .95 * pa); mc.stroke(); mc.restore()
    crim = win(t, 71.6, 76.6, 0.5, 0.8)
    if crim > 0:
        path(tc, R_CRIMEA); tc.set_source_rgba(*RUSC, 0.85 * crim * ramp(t, 72.0, 72.8)); tc.fill()

    # ---- map-plane decorations (flat px) ----
    # ripples around Sarai
    rp = win(t, 48.6, 53.6, 0.3, 0.6)
    if rp > 0:
        X, Y = fl(47.2, 46.6)
        for k in range(3):
            u = ((t - 48.6) * 0.55 + k / 3) % 1
            lc.set_source_rgba(1, .8, .55, rp * 0.55 * (1 - u)); lc.set_line_width(22 * (1 - u) + 4); lc.arc(X, Y, 30 + 330 * u, 0, 2 * math.pi); lc.stroke()
    # tribute route Moscow -> Sarai (striped)
    tr = win(t, 49.8, 58.6, 0.4, 0.8)
    if tr > 0:
        pts = [fl(*p) for p in ((37.6, 55.75), (40.5, 53.5), (43.5, 50.5), (45.8, 48.4), (47.2, 46.6))]
        stripe_route(lc, pts, ramp(t, 50.0, 52.6), GOLD, (0.08, 0.06, 0.04), 30, 12, tr)
    # Yermak arrow
    ya_ = win(t, 63.4, 68.3, 0.3, 0.6)
    if ya_ > 0:
        curved_arrow(lc, fl(56.2, 59.4), fl(68.4, 58.15), -0.25, ramp(t, 63.7, 66.2), 28, ACCENT, ya_)
    # furs glow
    fur = win(t, 58.9, 64.0, 0.8, 0.6)
    if fur > 0:
        rng = np.random.default_rng(7)
        for i in range(170):
            lo = rng.uniform(62, 160); la = rng.uniform(52, 70)
            if not SIB.contains(Point(lo, la)): continue
            k = ramp(t, 59.0 + i * 0.012, 59.6 + i * 0.012); X, Y = fl(lo, la); r = 7 + 2 * math.sin(t * 3 + i)
            grd = cairo.RadialGradient(X, Y, 0, X, Y, r * 2.6)
            grd.add_color_stop_rgba(0, 1, .9, .55, .95 * fur * k); grd.add_color_stop_rgba(1, 1, .7, .2, 0)
            lc.set_source(grd); lc.arc(X, Y, r * 2.6, 0, 2 * math.pi); lc.fill()
    # serif territory names (on the plane)
    def tname(s_, lon, lat, size, a, sp=0.12):
        if a > 0.01:
            X, Y = fl(lon, lat); text_at(lc, s_, X, Y, size, a, SERIF, (1, 1, 1), spacing=sp, shadow=0.6)
    tname('RÚSSIA', 96, 63, 96, win(t, 2.6, 7.4, 0.6, 0.5) * (1 - panel) + win(t, 77.6, 79.5, 0.6, 0.4))
    tname('MOSCOU', 37.6, 54.88, 58, win(t, 37.2, 47.8, 0.5, 0.6))
    tname('HORDA DOURADA', 60, 49.8, 74, win(t, 48.6, 58.9, 0.5, 0.6))
    tname('SIBÉRIA', 104, 63.5, 88, win(t, 59.2, 63.2, 0.5, 0.5))
    tname('CRIMEIA', 34.2, 45.55, 46, win(t, 72.2, 76.6, 0.4, 0.5))
    for nm, lo, la in (('TVER', 35.9, 56.86), ('RIAZAN', 39.7, 54.62), ('VLADIMIR', 40.4, 56.13)):
        a_ = win(t, 39.0, 47.6, 0.6, 0.5)
        if a_ > 0:
            X, Y = fl(lo, la); lc.set_source_rgba(1, 1, 1, a_); lc.arc(X, Y, 6, 0, 2 * math.pi); lc.fill()
            text_at(lc, nm, X + 14, Y + 10, 30, a_, SERIF, (1, 1, 1), 'l', 0.08, 0.6)
    X, Y = fl(47.2, 46.6); a_ = win(t, 48.0, 58.9, 0.4, 0.6)
    if a_ > 0:
        lc.set_source_rgba(1, 1, 1, a_); lc.arc(X, Y, 7, 0, 2 * math.pi); lc.fill(); text_at(lc, 'SARAI', X + 16, Y + 10, 32, a_, SERIF, (1, 1, 1), 'l', 0.08, 0.6)
    # ocean labels (cyan, letter-spaced)
    for nm, lo, la, smin, smax, size in OCEANS:
        a_ = (ramp(span, smin, smin * 1.2) * (1 - ramp(span, smax * 0.85, smax))) * (1 - panel)
        if a_ > 0.01:
            X, Y = fl(lo, la)
            if -400 < X < FW + 400 and -200 < Y < FH + 200: text_at(lc, nm, X, Y, size, 0.9 * a_, SANS, CYAN, spacing=0.55, glow=CYAN)

    # ---- composite flat ----
    tcol, ta = arr(ts, FW, FH)
    k = np.clip(lm * 1.15, 0, 1); ta = ta * k
    L = bg.mean(axis=2)
    low = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).resize((FW // 16, FH // 16), Image.BILINEAR).resize((FW, FH), Image.BILINEAR)).astype(np.float32) / 255
    rel = np.clip(L / (low + 1e-3), 0.55, 1.6) ** 1.25
    unp = np.where(ta[..., None] > 1e-4, tcol / np.maximum(ta[..., None] / k[..., None], 1e-4), 0) if False else tcol
    tint = np.clip(tcol * rel[..., None] * 1.05, 0, 1) * k[..., None]
    flat = bg * (1 - ta[..., None]) + tint
    lcol, la_ = arr(ls_, FW, FH); flat = flat * (1 - la_[..., None]) + lcol
    flat_im = Image.fromarray((np.clip(flat, 0, 1) * 255).astype(np.uint8))
    out = np.asarray(flat_im.transform((OW, OH), Image.PERSPECTIVE, COEFFS, Image.BICUBIC)).astype(np.float32) / 255
    # atmospheric haze toward the horizon
    out = out * (1 - HAZE[..., None]) + HAZE[..., None] * np.array([0.55, 0.70, 0.85]) * 0.9

    # ---- parchment panel (equal-area comparisons) ----
    if panel > 0:
        ps = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); pc = cairo.Context(ps)
        sib = win(t, 27.7, 32.0, 0.5, 0.5)
        def edge_wash(rs, dx, dy, col, al):
            pc.save(); ea_draw(pc, rs, dx, dy); pc.clip(); ea_draw(pc, rs, dx, dy); pc.set_source_rgba(*col, al); pc.set_line_width(16); pc.stroke(); pc.restore()
        rc_ = tuple(lerp(c1, c2, sib) for c1, c2 in zip(RUSC, (0.74, 0.62, 0.44)))
        ea_draw(pc, EA_RUS); pc.set_source_rgba(*rc_, (0.82 - 0.40 * sib)); pc.fill()
        edge_wash(EA_RUS, 0, 0, (0.08, 0.20, 0.55) if sib < 0.5 else (0.45, 0.32, 0.18), 0.45 - 0.25 * sib)
        ea_draw(pc, EA_RUS); pc.set_source_rgba(*INK, .95); pc.set_line_width(2.5); pc.stroke()
        if sib > 0:
            ea_draw(pc, EA_SIB); pc.set_source_rgba(*RUSC, 0.85 * sib); pc.fill(); edge_wash(EA_SIB, 0, 0, (0.08, 0.20, 0.55), 0.45 * sib)
            g = ramp(t, 28.6, 29.8)
            ea_draw(pc, EA_BRA, 1500, -150); pc.set_source_rgba(*GREEN, 0.74 * g); pc.fill(); edge_wash(EA_BRA, 1500, -150, (0.05, 0.38, 0.15), 0.5 * g); ea_draw(pc, EA_BRA, 1500, -150); pc.set_source_rgba(0.98, 0.94, 0.84, g); pc.set_line_width(2.5); pc.stroke()
            for txt, x_, y_, a0 in (('SIBÉRIA: 13,1 MI KM²', 1290, 150, 28.0), ('BRASIL: 8,5 MI KM²', 1290, 980, 29.4)):
                aa = ramp(t, a0, a0 + .5)
                font(pc, SERIF, 30); xb, yb, tw, th, _, _ = pc.text_extents(txt)
                cartouche(pc, x_, y_, tw + 70, 66, aa)
                text_at(pc, txt, x_, y_ + 11, 30, aa, SERIF, INK)
        else:
            for (ta0, tb0, dx, dy) in ((8.5, 10.3, -1650, 150), (10.9, 12.6, 900, -900)):
                if t < ta0: continue
                u = ramp(t, ta0, tb0); ddx = lerp(-9000 if dx < 0 else 9000, dx, u)
                ea_draw(pc, EA_BRA, ddx, dy); pc.set_source_rgba(*GREEN, 0.72); pc.fill(); edge_wash(EA_BRA, ddx, dy, (0.05, 0.38, 0.15), 0.5); ea_draw(pc, EA_BRA, ddx, dy); pc.set_source_rgba(0.98, 0.94, 0.84, 1); pc.set_line_width(2.5); pc.stroke()
            aa = win(t, 12.6, 15.4, .3, .6)
            if aa > 0:
                cartouche(pc, 1580, 935, 520, 140, aa)
                text_at(pc, '2 × BRASIL', 1580, 935, 62, aa, SERIF, INK, shadow=0)
                text_at(pc, '8,5 + 8,5 ≈ 17 MILHÕES DE KM² · EM ÁREA', 1580, 978, 19, aa, SANS, INK)
        pcol, pal = arr(ps, OW, OH)
        bgp = PARCH * (1 - pal[..., None]) + pcol * PTEX[..., None]
        out = out * (1 - panel) + bgp * panel

    # ---- screen UI ----
    us = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); ui = cairo.Context(us)
    if t < 8:
        bignumber(ui, '≈ 17,1 MILHÕES KM²', 1330, 250, win(t, 3.0, 7.3, 0.4, 0.4), 'RÚSSIA · O MAIOR PAÍS DO MUNDO')
    if not panel:
        pass
    X, Y = scr(-52, -11); callout(ui, 'BRASIL · 8,5 MI KM²', X, Y - 70, 26, win(t, 7.0, 8.6, 0.3, 0.4), 'c')
    nz = int(min(11, max(1, (t - 15.6) / 2.2 * 11 + 1)))
    callout(ui, f'{nz} FUSOS HORÁRIOS', 960, 120, 52, win(t, 15.6, 27.6, 0.4, 0.5), 'c')
    X, Y = scr(20.5, 54.7); badge(ui, 'clock', X, Y - 50, t, 18.6, 27.6); callout(ui, 'KALININGRADO · 06:00', X + 44, Y - 50, 24, win(t, 18.9, 27.6, .3, .5))
    X, Y = scr(177, 65.5); badge(ui, 'clock', X, Y - 50, t, 22.4, 27.6); callout(ui, 'CHUKOTKA · 16:00', X - 44, Y - 50, 24, win(t, 22.7, 27.6, .3, .5), 'r')
    text_at(ui, 'FAIXAS NOMINAIS DE 15° · OS FUSOS REAIS SEGUEM DIVISAS REGIONAIS', OW - 40, 52, 16, win(t, 16.0, 27.6, .5, .5), SANS, OFFW, 'r', shadow=.6)
    # Moscow / Horde badges
    X, Y = scr(37.6, 55.75)
    badge(ui, 'coin', X - 70, Y - 40, t, 47.6, 53.4)
    badge(ui, 'question', X, Y - 60, t, 53.9, 58.6)
    text_at(ui, 'FRONTEIRAS APROXIMADAS', OW - 40, OH - 30, 16, win(t, 36.6, 76.6, .6, .6), SANS, OFFW, 'r', shadow=.7)
    # year ruler
    yr = 1300 if t < 58.8 else (1582 if t < 68.0 else (1703 if t < 71.4 else 1783))
    ruler(ui, yr, win(t, 36.0, 58.7, .5, .4) + win(t, 63.2, 67.9, .4, .3) + win(t, 68.1, 71.3, .3, .3) + win(t, 71.5, 76.8, .3, .6))
    # beats
    X, Y = scr(110, 58.5); badge(ui, 'snow', X - 230, Y, t, 59.3, 63.6); callout(ui, 'PELES · O "OURO MACIO"', X - 180, Y, 30, win(t, 59.5, 63.4, .4, .4))
    X, Y = scr(68.4, 58.15); badge(ui, 'swords', X, Y - 50, t, 65.6, 68.2)
    X, Y = scr(30.3, 59.94); badge(ui, 'city', X, Y - 55, t, 68.6, 71.8); callout(ui, 'SÃO PETERSBURGO · 1703', X + 46, Y - 55, 28, win(t, 68.8, 71.8, .4, .5))
    X, Y = scr(34.2, 45.3); badge(ui, 'crown', X, Y - 120, t, 72.1, 76.4)
    for (img, fx, nm, yrs, a0, a1) in (('pinturas/03-yermak-surikov-1895.jpg', 0.30, 'YERMAK', 'c. 1532 – 1585', 63.7, 68.2), ('pinturas/06-pedro-serov-1907.jpg', 0.40, 'PEDRO, O GRANDE', '1672 – 1725', 68.5, 71.6),
                                       ('pinturas/07-catarina-ii.jpg', 0.5, 'CATARINA II', '1729 – 1796', 71.9, 76.5)):
        ca = win(t, a0, a1, .45, .45)
        real_card(ui, img, fx, 80, 300, 260, 360, nm, yrs, ca, (1 - ease((t - a0) / .5)) * -60)
    # final title
    fa = win(t, 79.3, 81.3, .4, .5)
    if fa > 0:
        rg = cairo.RadialGradient(960, 560, 50, 960, 560, 900)
        rg.add_color_stop_rgba(0, 0.01, 0.04, 0.10, 0.62 * fa); rg.add_color_stop_rgba(1, 0.01, 0.04, 0.10, 0)
        ui.set_source(rg); ui.paint()
        text_at(ui, 'COMO A RÚSSIA FICOU', 960, 500, 76, fa, SERIF, (1, 1, 1), spacing=.06, shadow=.8)
        text_at(ui, 'TÃO GRANDE?', 960, 600, 96, fa, SERIF, (1, 1, 1), spacing=.06, shadow=.8)
        ui.set_source_rgba(*ACCENT, fa); ui.rectangle(960 - 220 * fa, 630, 440 * fa, 6); ui.fill()
    ucol, ua = arr(us, OW, OH); out = out * (1 - ua[..., None]) + ucol
    out = out * VIG[..., None]
    # clouds: intro reveal and the jump back to 1300
    out = cloud_layer(out, t, -2.8, 1.9)
    out = cloud_layer(out, t, 31.6, 36.6, '1300')
    # ident
    la = win(t, 81.4, 85.0, .6, .6)
    if la > 0:
        out = cloud_layer(out, t, 80.6, 84.0) if False else out
        out = out * (1 - .92 * la)
        ls2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c2 = cairo.Context(ls2)
        d = ramp(t, 81.6, 83.0); R = 110; hx, hy = 960, 450
        hp = [(hx + R * math.cos(math.radians(60 * k - 90)), hy + R * math.sin(math.radians(60 * k - 90))) for k in range(7)]
        c2.set_line_width(8); c2.set_source_rgba(*ACCENT, la); c2.set_dash([6 * R * d + .1, 6 * R]); c2.move_to(*hp[0]); [c2.line_to(*p) for p in hp[1:]]; c2.stroke(); c2.set_dash([])
        text_at(c2, 'HN', 960, 478, 74, la * ramp(t, 82.3, 83.0), SERIF, ACCENT_HI)
        text_at(c2, 'HISTÓRIAS NARRADAS', 960, 650, 60, la * ramp(t, 82.6, 83.4), SERIF, OFFW, spacing=.06)
        text_at(c2, 'O MUNDO CONTADO NO MAPA', 960, 700, 22, la * ramp(t, 82.9, 83.7), SANS, ACCENT, spacing=.3)
        lcol2, lal2 = arr(ls2, OW, OH); out = out * (1 - lal2[..., None]) + lcol2
    out = out * ramp(t, 0.0, 0.5)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

yy, xx = np.mgrid[0:OH, 0:OW]
VIG = (1 - 0.42 * np.clip(((xx - OW / 2) / (OW * 0.62)) ** 2 + ((yy - OH / 2) / (OH * 0.66)) ** 2, 0, 1)).astype(np.float32)
HAZE = (0.20 * np.clip(1 - yy / (OH * 0.32), 0, 1) ** 1.6).astype(np.float32)

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            Image.fromarray(render(float(ts))).save(f'{S}/build/v3_{ts}.png')
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3]); out = sys.stdout.buffer
        for f in range(a, b): out.write(render(f / FPS).tobytes())
