"""Miniaturas (thumbnails) do vídeo 01 — usa o mesmo motor de mapa do vídeo.
uso: python3 thumb.py base   -> renderiza os mapas-base (lento)
     python3 thumb.py final  -> compõe textos e exporta 1280x720
"""
import sys, math, os, pickle
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
B = '/tmp/claude-0/s/360893055023/scratchpad/build/thumb'
os.makedirs(B, exist_ok=True)
OUT = '/home/user/fvop/canal-historia/01-russia/miniaturas'
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'

R6371 = 6371.0
def laea_f(lo, la, lon0, lat0):
    f0, f, dl = map(math.radians, (lat0, la, lo - lon0))
    k = math.sqrt(2 / (1 + math.sin(f0) * math.sin(f) + math.cos(f0) * math.cos(f) * math.cos(dl)))
    return R6371 * k * math.cos(f) * math.sin(dl), R6371 * k * (math.cos(f0) * math.sin(f) - math.sin(f0) * math.cos(f) * math.cos(dl))
def laea_i(x, y, lon0, lat0):
    f0 = math.radians(lat0); rho = math.hypot(x, y)
    if rho < 1e-9: return lon0, lat0
    c = 2 * math.asin(rho / (2 * R6371))
    la = math.asin(math.cos(c) * math.sin(f0) + y * math.sin(c) * math.cos(f0) / rho)
    lo = lon0 + math.degrees(math.atan2(x * math.sin(c), rho * math.cos(f0) * math.cos(c) - y * math.sin(f0) * math.sin(c)))
    return lo, math.degrees(la)
def move_true_size(geom, lon1, lat1, rot=0.0):
    """Leva a forma para outro lugar preservando a área real (projeção azimutal equivalente)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    c = geom.centroid; out = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for g in geom.geoms if hasattr(geom, 'geoms') else [geom]:
        if g.area < 0.3: continue
        pts = []
        for lo, la in g.exterior.coords:
            x, y = laea_f(lo, la, c.x, c.y); x, y = x * cr - y * sr, x * sr + y * cr
            pts.append(laea_i(x, y, lon1, lat1))
        out.append(Polygon(pts).buffer(0))
    return unary_union(out)

def base():
    import hn
    from hn import Map, make_camera, ck, rings, geo, ui_layer, over
    import render3 as R
    from shapely.geometry import box
    which = sys.argv[2:] or ['b1', 'b2']
    BRA_A = move_true_size(R.BRA, 79, 62.5, rot=0)
    BRA_B = move_true_size(R.BRA, 126, 64.0, rot=0)
    pickle.dump((BRA_A, BRA_B), open(f'{B}/bras.pkl', 'wb'))
    RUS = R.RUS
    MOS = geo(1300, 'Grand Duchy of Moscow')
    for w in which:
        if w == 'a':
            cam = make_camera([ck(0, 104, 57.5, 128)])
            M = Map(0.0, cam)
            M.terr(rings(RUS), R.RUSC, 1, outline=(1, 1, 1), ow=3.2, fill_a=0.92)
            for g in (BRA_A, BRA_B):
                M.terr(rings(g), (0.16, 0.68, 0.30), 1, outline=(1, 0.97, 0.85), ow=4.0, fill_a=0.93)
        else:
            cam = make_camera([ck(0, 96, 56, 150)])
            M = Map(0.0, cam)
            if w == 'b1':
                M.terr(rings(RUS), None, 1, outline=(1, 1, 1), ow=3.0, dash=(14, 10))
                M.terr(rings(MOS), (1.0, 0.78, 0.25), 1, outline=(1, 1, 1), ow=2.5, fill_a=1.0)
                X, Y = M.fl(MOS.centroid.x, MOS.centroid.y)
                c = M.lc
                for r_, a_ in ((46, 1.0), (80, .6), (118, .3)):
                    c.new_path(); c.set_source_rgba(1, .82, .35, a_); c.set_line_width(9); c.arc(X, Y, r_, 0, 2 * math.pi); c.stroke()
            else:
                M.terr(rings(RUS), R.RUSC, 1, outline=(1, 1, 1), ow=3.0, fill_a=0.92)
        out = M.compose()
        Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(f'{B}/base_{w}.png')
        # tela -> pixel do centro de Moscou para setas
        if w == 'b1':
            sx, sy = M.scr(MOS.centroid.x, MOS.centroid.y); open(f'{B}/mos_xy.txt', 'w').write(f'{sx} {sy}')
        print('base', w)

if __name__ == '__main__':
    if sys.argv[1] == 'base': base()

# ---------------- composição final ----------------
W, H = 1920, 1080
def dark_bg(src, k=0.42, blur=10):
    im = Image.open(src).convert('RGB').resize((W, H)).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(im).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.55 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    a = a * k * np.clip(v, 0.25, 1)[..., None] + np.array([0.02, 0.05, 0.12]) * 0.6
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def vignette(im, s=0.55):
    a = np.asarray(im).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - s * np.clip(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2, 0, 1)
    return Image.fromarray((np.clip(a * v[..., None], 0, 1) * 255).astype(np.uint8))
def big_text(im, txt, x, y, size, fill=(255, 255, 255), anchor='mm', stroke=10, font=FB, shadow=18):
    f = ImageFont.truetype(font, size)
    sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).text((x + 8, y + 12), txt, font=f, fill=255, anchor=anchor, stroke_width=stroke + 6)
    sh = sh.filter(ImageFilter.GaussianBlur(shadow))
    im.paste(Image.new('RGB', im.size, (0, 0, 0)), (0, 0), sh.point(lambda v: int(v * 0.85)))
    ImageDraw.Draw(im).text((x, y), txt, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(8, 14, 30))
    return ImageDraw.Draw(im).textbbox((x, y), txt, font=f, anchor=anchor, stroke_width=stroke)
def rounded(im, r):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), r, fill=255); return m
YEL = (255, 206, 64); BLUE = (47, 110, 230); GRN = (41, 173, 77)

def concept_a():
    import cairo, render3 as R
    from shapely.geometry import Polygon
    def ea_rings(geom, lon0, lat0, minarea=0.3):
        out = []
        for g in geom.geoms if hasattr(geom, 'geoms') else [geom]:
            if g.area < minarea: continue
            out.append([laea_f(lo, la, lon0, lat0) for lo, la in g.exterior.coords])
        return out
    RU = ea_rings(R.RUS, 100, 62); c = R.BRA.centroid; BR = ea_rings(R.BRA, c.x, c.y)
    def bounds(rs):
        xs = [p[0] for r in rs for p in r]; ys = [p[1] for r in rs for p in r]; return min(xs), min(ys), max(xs), max(ys)
    rb, bb = bounds(RU), bounds(BR)
    rw, rh = rb[2] - rb[0], rb[3] - rb[1]; bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    gapE, gapP, mx = 150, 40, 85
    K = (W - 2 * mx - gapE - gapP) / (rw + 2 * bw)
    print('Russia km', rw, rh, 'Brazil km', bw, bh, 'K', K)
    base_y = 1010   # bases alinhadas embaixo
    im = dark_bg(f'{B}/base_b2.png')
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    def draw(rs, b, ox, oy, col, glow):
        for pass_ in range(2):
            for r in rs:
                ctx.move_to(ox + (r[0][0] - b[0]) * K, oy + (b[3] - r[0][1]) * K)
                for x, y in r[1:]: ctx.line_to(ox + (x - b[0]) * K, oy + (b[3] - y) * K)
                ctx.close_path()
            if pass_ == 0:
                ctx.set_source_rgba(*glow, 0.55); ctx.set_line_width(22); ctx.stroke_preserve(); ctx.new_path()
            else:
                ctx.set_source_rgba(*col, 1); ctx.fill_preserve(); ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(4); ctx.stroke()
    xR = mx; yR = base_y - rh * K
    draw(RU, rb, xR, yR, tuple(v / 255 for v in BLUE), (0.35, 0.6, 1.0))
    xB1 = xR + rw * K + gapE; xB2 = xB1 + bw * K + gapP; yB = base_y - bh * K
    for xb in (xB1, xB2): draw(BR, bb, xb, yB, tuple(v / 255 for v in GRN), (0.3, 0.9, 0.45))
    surf.flush(); buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    rgba = Image.fromarray(buf[..., [2, 1, 0, 3]].copy(), 'RGBA')
    im.paste(rgba, (0, 0), rgba)
    # sinais
    xe = xR + rw * K + gapE / 2; big_text(im, '=', xe, base_y - bh * K / 2, 190, stroke=8)
    # rótulos sobre as formas
    big_text(im, 'RÚSSIA', xR + rw * K * 0.48, yR + rh * K * 0.42, 92, stroke=7, shadow=10)
    for xb in (xB1, xB2): big_text(im, 'BRASIL', xb + bw * K * 0.53, yB + bh * K * 0.33, 58, stroke=6, shadow=8)
    # manchete
    big_text(im, '2 BRASIS', W / 2, 180, 260, fill=YEL, stroke=12)
    big_text(im, 'EM ÁREA', W / 2, 345, 70, stroke=7)
    return vignette(im, 0.25)

def concept_b():
    im = dark_bg(f'{B}/base_b2.png', k=0.30, blur=16)
    pw = 880; y0 = 470
    for i, (w, lab, col) in enumerate((('b1', '1300', YEL), ('b2', 'HOJE', (255, 255, 255)))):
        p = Image.open(f'{B}/base_{w}.png').convert('RGB').crop((0, 40, 1920, 1060))
        ph = int(p.size[1] * pw / p.size[0]); p = p.resize((pw, ph), Image.LANCZOS)
        x0 = 50 + i * (pw + 60)
        d = ImageDraw.Draw(im); d.rounded_rectangle((x0 - 7, y0 - 7, x0 + pw + 7, y0 + ph + 7), 30, fill=col)
        im.paste(p, (x0, y0), rounded(p, 24))
        big_text(im, lab, x0 + pw / 2, 265, 250, fill=col, stroke=12)
        if i == 0: yb = y0 + ph
    # seta
    d = ImageDraw.Draw(im); xa, ya = W / 2, 265
    pts = [(xa - 95, ya - 26), (xa + 20, ya - 26), (xa + 20, ya - 70), (xa + 105, ya), (xa + 20, ya + 70), (xa + 20, ya + 26), (xa - 95, ya + 26)]
    sh = Image.new('L', im.size, 0); ImageDraw.Draw(sh).polygon([(x + 8, y + 10) for x, y in pts], fill=200); sh = sh.filter(ImageFilter.GaussianBlur(14))
    im.paste(Image.new('RGB', im.size, 0), (0, 0), sh)
    d.polygon(pts, fill=YEL, outline=(8, 14, 30), width=8)
    # rótulo Moscou no painel 1
    mx_, my_ = map(float, open(f'{B}/mos_xy.txt').read().split())
    sx = 50 + mx_ * pw / 1920; sy = y0 + (my_ - 40) * pw / 1920
    f = ImageFont.truetype(FB, 40); d.text((sx + 70, sy - 60), 'MOSCOU', font=f, fill=YEL, anchor='lm', stroke_width=6, stroke_fill=(8, 14, 30))
    return vignette(im, 0.2)

def concept_c():
    im = Image.open(f'{B}/base_b2.png').convert('RGB')
    a = np.asarray(im).astype(np.float32) / 255 * 0.85; im = Image.fromarray((a * 255).astype(np.uint8))
    pt = Image.open(f'{B}/serov.jpg').convert('RGB').crop((560, 40, 1010, 760))
    ph = H; pw = int(pt.size[0] * ph / pt.size[1]); pt = pt.resize((pw, ph), Image.LANCZOS)
    x0 = W - pw
    m = np.ones((ph, pw), np.float32); fade = 230
    m[:, :fade] = np.linspace(0, 1, fade)[None, :] ** 1.3
    im.paste(pt, (x0, 0), Image.fromarray((m * 255).astype(np.uint8)))
    big_text(im, 'COMO?', 90, 180, 270, fill=YEL, anchor='lm', stroke=13)
    big_text(im, '500 ANOS NO MAPA', 98, 335, 74, anchor='lm', stroke=7)
    return vignette(im, 0.3)

def final():
    os.makedirs(OUT, exist_ok=True)
    for nm, fn in (('a-2-brasis', concept_a), ('b-1300-hoje', concept_b), ('c-pedro-como', concept_c)):
        im = fn().resize((1280, 720), Image.LANCZOS)
        im.save(f'{OUT}/miniatura-{nm}.png', optimize=True)
        im.save(f'{OUT}/miniatura-{nm}.jpg', quality=92)
        print(nm, os.path.getsize(f'{OUT}/miniatura-{nm}.jpg') // 1024, 'KB')

if __name__ == '__main__' and sys.argv[1] == 'final': final()
