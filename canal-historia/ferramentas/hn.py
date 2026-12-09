"""Histórias Narradas — motor de capítulos (usa as peças do render3: mapa pintado, inclinação 2.5D, nuvens, selos, régua)."""
import math, sys, os, pickle, functools
import numpy as np, cairo
from PIL import Image, ImageFilter
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(__file__))
import render3 as R
from render3 import (OW, OH, FW, FH, FPS, px, Z4, ease, ramp, win, lerp, back, f2o, flat_scale, sample, arr, rings, path,
                     text_at, callout, bignumber, badge, icon, frame_card, ruler, stripe_route, curved_arrow, cartouche, font, rrect,
                     cloud_layer, RUSC, HORDE, GREEN, CYAN, GOLD, INK, OFFW, ACCENT, ACCENT_HI, NAVYBOX, SERIF, SANS, OCEANS,
                     VIG, HAZE, COEFFS, PARCH, PTEX, RIVERS, base, bmask, det, dmask, DOX, DOY, DSC)

PROJ = '/home/user/fvop/canal-historia/01-russia'
A = f'{PROJ}/assets'
BORD = pickle.load(open(f'{R.S}/build/borders.pkl', 'rb'))
NEUTRAL = (0.86, 0.84, 0.78)
OTTO = (0.18, 0.55, 0.36)

# ---------------- camera ----------------
def ck(t, lon, lat, span):
    x, y = px(lon, lat); return (t, x, y, span / 360 * Z4)
def make_camera(keys):
    def cam(t):
        if t <= keys[0][0]: return keys[0][1:]
        for (t0, x0, y0, w0), (t1, x1, y1, w1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = ease((t - t0) / (t1 - t0))
                return lerp(x0, x1, u), lerp(y0, y1, u), math.exp(lerp(math.log(w0), math.log(w1), u))
        return keys[-1][1:]
    return cam

# ---------------- extra icons ----------------
def icon2(ctx, kind, x, y, r):
    w = (.92, .95, 1)
    ctx.set_source_rgba(*w, 1)
    if kind == 'boat':
        ctx.move_to(x - r * .62, y + r * .05); ctx.line_to(x + r * .62, y + r * .05); ctx.line_to(x + r * .4, y + r * .38); ctx.line_to(x - r * .4, y + r * .38); ctx.close_path(); ctx.fill()
        ctx.rectangle(x - 2, y - r * .62, 4, r * .66); ctx.fill()
        ctx.move_to(x + 3, y - r * .58); ctx.line_to(x + r * .45, y - r * .05); ctx.line_to(x + 3, y - r * .05); ctx.close_path(); ctx.fill()
    elif kind == 'cross':
        ctx.rectangle(x - 3.5, y - r * .62, 7, r * 1.24); ctx.fill()
        ctx.rectangle(x - r * .36, y - r * .34, r * .72, 6); ctx.fill()
        ctx.save(); ctx.translate(x, y + r * .28); ctx.rotate(-0.35); ctx.rectangle(-r * .26, -2.5, r * .52, 5); ctx.fill(); ctx.restore()
    elif kind == 'fire':
        ctx.set_source_rgba(1, .55, .15, 1)
        ctx.move_to(x, y - r * .62); ctx.curve_to(x + r * .55, y - r * .1, x + r * .5, y + r * .5, x, y + r * .55)
        ctx.curve_to(x - r * .5, y + r * .5, x - r * .55, y - r * .05, x - r * .12, y - r * .3)
        ctx.curve_to(x - r * .1, y - r * .05, x + r * .05, y - r * .25, x, y - r * .62); ctx.fill()
        ctx.set_source_rgba(1, .9, .45, 1); ctx.arc(x, y + r * .25, r * .2, 0, 2 * math.pi); ctx.fill()
    elif kind == 'scroll':
        ctx.rectangle(x - r * .42, y - r * .45, r * .84, r * .9); ctx.fill()
        ctx.set_source_rgba(.07, .09, .12, 1)
        for k in range(4): ctx.rectangle(x - r * .3, y - r * .28 + k * r * .18, r * .6, 2.5); ctx.fill()
        ctx.set_source_rgba(.75, .12, .1, 1); ctx.arc(x + r * .25, y + r * .35, r * .16, 0, 2 * math.pi); ctx.fill()
    elif kind == 'shield':
        ctx.move_to(x - r * .5, y - r * .5); ctx.line_to(x + r * .5, y - r * .5); ctx.line_to(x + r * .45, y + r * .05)
        ctx.curve_to(x + r * .35, y + r * .4, x + r * .1, y + r * .55, x, y + r * .62)
        ctx.curve_to(x - r * .1, y + r * .55, x - r * .35, y + r * .4, x - r * .45, y + r * .05); ctx.close_path(); ctx.fill()
    elif kind == 'flag':
        ctx.rectangle(x - r * .45, y - r * .6, 4, r * 1.2); ctx.fill()
        ctx.move_to(x - r * .4, y - r * .58); ctx.curve_to(x, y - r * .7, x + .1 * r, y - r * .3, x + r * .55, y - r * .42)
        ctx.line_to(x + r * .55, y + r * .02); ctx.curve_to(x + .1 * r, y + r * .12, x, y - r * .25, x - r * .4, y - r * .12); ctx.close_path(); ctx.fill()
    elif kind == 'eagle':
        for sgn in (-1, 1):
            ctx.save(); ctx.translate(x + sgn * r * .2, y - r * .32); ctx.arc(0, 0, r * .15, 0, 2 * math.pi); ctx.fill()
            ctx.move_to(sgn * r * .1, -r * .05); ctx.line_to(sgn * r * .3, r * .02); ctx.line_to(sgn * r * .1, r * .08); ctx.fill(); ctx.restore()
            ctx.move_to(x, y - r * .1); ctx.line_to(x + sgn * r * .7, y - r * .35); ctx.line_to(x + sgn * r * .6, y + r * .05)
            ctx.line_to(x + sgn * r * .5, y + r * .02); ctx.line_to(x + sgn * r * .42, y + r * .2); ctx.line_to(x, y + r * .25); ctx.close_path(); ctx.fill()
        ctx.move_to(x - r * .18, y + r * .2); ctx.line_to(x + r * .18, y + r * .2); ctx.line_to(x, y + r * .62); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1, .85, .3, 1); ctx.arc(x, y - r * .58, r * .1, 0, 2 * math.pi); ctx.fill()
    else:
        icon(ctx, kind, x, y, r)
def badge2(ctx, kind, x, y, t, t0, t1, r=34, ring=(.85, .88, .92)):
    if t < t0 or t > t1: return
    a = win(t, t0, t1, 0.25, 0.35); sc = max(back((t - t0) / 0.45), 0.02)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.translate(-x, -y)
    ctx.set_source_rgba(0, 0, 0, .35 * a); ctx.arc(x + 3, y + 4, r + 4, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(.07, .09, .12, .95 * a); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*ring, a); ctx.set_line_width(3); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    ctx.push_group(); icon2(ctx, kind, x, y, r); ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    ctx.restore()

# ---------------- images ----------------
@functools.lru_cache(maxsize=None)
def load_img(rel, crop_bottom=0.0):
    im = Image.open(f'{A}/{rel}')
    im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
    if crop_bottom:
        w, h = im.size; im = im.crop((0, 0, w, int(h * (1 - crop_bottom))))
    return im
@functools.lru_cache(maxsize=None)
def blurred_cover(rel):
    im = load_img(rel).convert('RGB'); w, h = im.size
    s = max(OW / w, OH / h); im = im.resize((int(w * s) + 2, int(h * s) + 2), Image.BILINEAR)
    im = im.crop(((im.size[0] - OW) // 2, (im.size[1] - OH) // 2, (im.size[0] - OW) // 2 + OW, (im.size[1] - OH) // 2 + OH))
    im = im.filter(ImageFilter.GaussianBlur(28))
    return np.asarray(im).astype(np.float32) / 255 * 0.45
def kb_crop(im, u, z0, z1, c0, c1, W, H):
    """Ken Burns crop: zoom z (1=cover), centre (cx,cy) in 0..1 of the image."""
    w, h = im.size; z = lerp(z0, z1, ease(u)); cx = lerp(c0[0], c1[0], ease(u)); cy = lerp(c0[1], c1[1], ease(u))
    ar = W / H
    if w / h > ar: ch = h / z; cw = ch * ar
    else: cw = w / z; ch = cw / ar
    x0 = min(max(cx * w - cw / 2, 0), w - cw); y0 = min(max(cy * h - ch / 2, 0), h - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

def credit_bar(ctx, title, sub, a, stamp_ai=False):
    if a <= 0.01: return
    font(ctx, SERIF, 30); tw = ctx.text_extents(title)[4]
    font(ctx, SANS, 19); sw = ctx.text_extents(sub)[4]
    w = max(tw, sw) + 64; x, y = 56, OH - 150
    ctx.set_source_rgba(0, 0, 0, .35 * a); rrect(ctx, x + 4, y + 5, w, 92, 5); ctx.fill()
    ctx.set_source_rgba(*NAVYBOX, .92 * a); rrect(ctx, x, y, w, 92, 5); ctx.fill()
    ctx.set_source_rgba(*ACCENT, a); ctx.rectangle(x, y, 6, 92); ctx.fill()
    text_at(ctx, title, x + 26, y + 44, 30, a, SERIF, OFFW, 'l')
    text_at(ctx, sub, x + 26, y + 74, 19, a, SANS, ACCENT_HI, 'l')
def ai_stamp(ctx, a):
    if a <= 0.01: return
    s = 'RECONSTRUÇÃO POR IA'; font(ctx, SANS, 20); tw = ctx.text_extents(s)[4]
    x, y = OW - 56 - tw - 40, OH - 96
    ctx.set_source_rgba(*NAVYBOX, .9 * a); rrect(ctx, x, y, tw + 40, 44, 4); ctx.fill()
    ctx.set_source_rgba(*ACCENT, a); ctx.set_line_width(2); rrect(ctx, x, y, tw + 40, 44, 4); ctx.stroke()
    text_at(ctx, s, x + 20, y + 29, 20, a, SANS, OFFW, 'l', spacing=0.08)

def full_image(out, t, spec):
    """spec: dict(img, t0, t1, z0, z1, c0, c1, title, sub, ai, mode('cover'|'contain'), crop_bottom)"""
    t0, t1 = spec['t0'], spec['t1']
    a = win(t, t0, t1, 0.7, 0.7)
    if a <= 0: return out
    im = load_img(spec['img'], spec.get('crop_bottom', 0.0)).convert('RGB')
    u = (t - t0) / (t1 - t0)
    if spec.get('mode', 'cover') == 'cover':
        fg = np.asarray(kb_crop(im, u, spec.get('z0', 1.0), spec.get('z1', 1.12), spec.get('c0', (.5, .5)), spec.get('c1', (.5, .5)), OW, OH)).astype(np.float32) / 255
        layer = fg
    else:
        layer = blurred_cover(spec['img']).copy()
        w, h = im.size; z = lerp(spec.get('z0', 1.0), spec.get('z1', 1.06), ease(u))
        Hh = int(OH * 0.86 * z); Ww = int(w / h * Hh)
        if Ww > OW * 0.9: Ww = int(OW * 0.9 * z); Hh = int(h / w * Ww)
        fg = np.asarray(im.resize((Ww, Hh), Image.BICUBIC)).astype(np.float32) / 255
        cx = int(spec.get('cx', 0.5) * OW)
        x0 = cx - Ww // 2; y0 = (OH - Hh) // 2 - 10
        xa, ya = max(x0, 0), max(y0, 0); xb, yb = min(x0 + Ww, OW), min(y0 + Hh, OH)
        # thin metallic frame
        layer[max(ya - 8, 0):min(yb + 8, OH), max(xa - 8, 0):min(xb + 8, OW)] = np.array([.72, .76, .82])
        layer[max(ya - 3, 0):min(yb + 3, OH), max(xa - 3, 0):min(xb + 3, OW)] = np.array([.30, .33, .38])
        layer[ya:yb, xa:xb] = fg[ya - y0:yb - y0, xa - x0:xb - x0]
    us = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); ui = cairo.Context(us)
    ca = win(t, t0 + 0.6, t1 - 0.2, 0.5, 0.5)
    if spec.get('title'): credit_bar(ui, spec['title'], spec['sub'], ca)
    if spec.get('ai'): ai_stamp(ui, ca)
    for (s_, tx, ty, sz, a0, a1) in spec.get('extra', []):
        callout(ui, s_, tx, ty, sz, win(t, a0, a1, .4, .5), 'c')
    if spec.get('text'):
        tx, ty = spec.get('text_pos', (OW / 2, 120))
        callout(ui, spec['text'], tx, ty, 44, win(t, t0 + 0.8, t1 - 0.3, .4, .4), 'c')
    ucol, ua = arr(us, OW, OH); layer = layer * (1 - ua[..., None]) + ucol
    # gentle push-in on the transition
    return out * (1 - a) + layer * a

def framed_painting(ctx, rel, x, y, w, h, a, name, yrs, slide=0):
    """metallic frame with the real painting inside (screen space)."""
    if a <= 0.01: return
    x += slide
    ctx.set_source_rgba(0, 0, 0, .45 * a); rrect(ctx, x + 6, y + 8, w, h, 14); ctx.fill()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    for st, c in ((0, (.80, .84, .90)), (.3, (.45, .50, .58)), (.55, (.92, .95, 1)), (.8, (.42, .47, .55)), (1, (.75, .80, .88))): g.add_color_stop_rgba(st, *c, a)
    ctx.set_source(g); rrect(ctx, x, y, w, h, 14); ctx.fill()
    ix, iy, iw, ih = int(x + 10), int(y + 10), int(w - 20), int(h - 20)
    surf = painting_surface(rel, iw, ih)
    ctx.save(); rrect(ctx, ix, iy, iw, ih, 8); ctx.clip(); ctx.set_source_surface(surf, ix, iy); ctx.paint_with_alpha(a); ctx.restore()
    ctx.set_source_rgba(0, 0, 0, .62 * a); ctx.rectangle(ix, iy + ih - 74, iw, 74); ctx.fill()
    text_at(ctx, name, x + w / 2, iy + ih - 40, 22 if len(name) < 16 else 19, a, SERIF, OFFW)
    text_at(ctx, yrs, x + w / 2, iy + ih - 14, 17, a, SANS, ACCENT_HI)
    for yy in (y, y + h):
        ctx.save(); ctx.translate(x + w / 2, yy); ctx.rotate(math.pi / 4)
        ctx.set_source_rgba(.92, .95, 1, a); ctx.rectangle(-9, -9, 18, 18); ctx.fill()
        ctx.set_source_rgba(.4, .45, .55, a); ctx.set_line_width(2); ctx.rectangle(-9, -9, 18, 18); ctx.stroke(); ctx.restore()
@functools.lru_cache(maxsize=None)
def painting_surface(rel, iw, ih, fy=0.3):
    im = load_img(rel).convert('RGB'); w, h = im.size
    s = max(iw / w, ih / h); nw, nh = int(w * s) + 1, int(h * s) + 1
    im = im.resize((nw, nh), Image.LANCZOS); x0 = (nw - iw) // 2; y0 = int((nh - ih) * fy)
    im = im.crop((x0, y0, x0 + iw, y0 + ih))
    return pil_to_surface(im)
def pil_to_surface(im):
    im = im.convert('RGBA'); a = np.asarray(im).astype(np.float32) / 255
    pre = np.dstack([a[..., 2] * a[..., 3], a[..., 1] * a[..., 3], a[..., 0] * a[..., 3], a[..., 3]])
    buf = (pre * 255).astype(np.uint8).copy(order='C')
    h, w = buf.shape[:2]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    np.ndarray((h, w, 4), np.uint8, surf.get_data())[:] = buf
    surf.mark_dirty(); return surf

@functools.lru_cache(maxsize=None)
def mini_surface(rel, size):
    im = load_img(rel).convert('RGBA'); im = im.resize((size, size), Image.LANCZOS)
    return pil_to_surface(im)
def miniature(ctx, rel, x, y, t, t0, t1, size=420, label=None):
    """3D miniature pops onto the map: (x,y) = base point on screen."""
    if t < t0 or t > t1: return
    a = win(t, t0, t1, 0.3, 0.5); sc = max(back((t - t0) / 0.6), 0.02); bob = 4 * math.sin((t - t0) * 1.6)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    g = cairo.RadialGradient(0, 0, 10, 0, 0, size * .45)
    g.add_color_stop_rgba(0, 0, 0, 0, .45 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.save(); ctx.scale(1, .32); ctx.set_source(g); ctx.arc(0, 0, size * .45, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.set_source_surface(mini_surface(rel, size), -size / 2, -size * .86 + bob); ctx.paint_with_alpha(a)
    ctx.restore()
    if label: callout(ctx, label, x, y + 40, 26, a * ramp(t, t0 + .4, t0 + .8), 'c')

QPARCH, QTEX = R.make_panel_bg(info=False)
def quote_card(out, t, t0, t1, lines, author):
    a = win(t, t0, t1, 0.7, 0.7)
    if a <= 0: return out
    ps = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); pc = cairo.Context(ps)
    n = len(lines); y0 = OH / 2 - (n - 1) * 46 - 40
    for i, ln in enumerate(lines):
        aa = ramp(t, t0 + 0.5 + i * 0.7, t0 + 1.2 + i * 0.7)
        text_at(pc, ln, OW / 2, y0 + i * 92, 58, aa, SERIF, INK, spacing=0.03)
    aa = ramp(t, t0 + 0.6 + n * 0.7, t0 + 1.3 + n * 0.7)
    pc.set_source_rgba(*INK, aa); pc.rectangle(OW / 2 - 140, y0 + n * 92 - 30, 280, 2.5); pc.fill()
    text_at(pc, author, OW / 2, y0 + n * 92 + 22, 28, aa, SERIF, INK)
    # big quote marks
    pcol, pal = arr(ps, OW, OH)
    bgp = QPARCH * (1 - pal[..., None]) + pcol * QTEX[..., None]
    return out * (1 - a) + bgp * a

def snow(out, t, a, n=420, seed=5):
    if a <= 0: return out
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c = cairo.Context(s)
    rng = np.random.default_rng(seed)
    X = rng.uniform(0, OW, n); Y0 = rng.uniform(0, OH, n); sp = rng.uniform(40, 120, n); r = rng.uniform(1.2, 4.2, n); ph = rng.uniform(0, 6.28, n)
    for i in range(n):
        y = (Y0[i] + sp[i] * t) % (OH + 20) - 10; x = X[i] + 18 * math.sin(t * .8 + ph[i])
        c.set_source_rgba(1, 1, 1, a * (.35 + .12 * r[i])); c.arc(x, y, r[i], 0, 2 * math.pi); c.fill()
    col, al = arr(s, OW, OH); return out * (1 - al[..., None]) + col

def title_card(out, t, t0, t1, num, title):
    a = win(t, t0, t1, 0.5, 0.6)
    if a <= 0: return out
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c = cairo.Context(s)
    rg = cairo.RadialGradient(960, 540, 50, 960, 540, 900)
    rg.add_color_stop_rgba(0, 0.01, 0.04, 0.10, 0.55 * a); rg.add_color_stop_rgba(1, 0.01, 0.04, 0.10, 0)
    c.set_source(rg); c.paint()
    text_at(c, num, 960, 470, 34, a * ramp(t, t0, t0 + .5), SANS, ACCENT, spacing=.4, shadow=.6)
    w = 300 * ramp(t, t0 + .2, t0 + .9); c.set_source_rgba(*ACCENT, a); c.rectangle(960 - w, 494, 2 * w, 4); c.fill()
    for i, ln in enumerate(title):
        text_at(c, ln, 960, 580 + i * 84, 70, a * ramp(t, t0 + .3 + i * .2, t0 + .9 + i * .2), SERIF, (1, 1, 1), spacing=.05, shadow=.8)
    col, al = arr(s, OW, OH); return out * (1 - al[..., None]) + col

# ---------------- the map ----------------
class Map:
    """One map frame. Callbacks draw territory (tc, canvas coords) and plane decorations."""
    def __init__(self, t, cam):
        self.t = t
        cx, cy, vw = cam(t); s = flat_scale(vw)
        self.s, self.vw = s, vw
        x0, y0 = cx - (FW / 2) / s, cy - (FH * 0.55) / s
        self.x0, self.y0 = x0, y0
        self.span = vw / Z4 * 360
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
        sh = np.asarray(R.SHADOW_IM.resize((FW // 4, FH // 4), Image.BILINEAR, box=((t * 6) % 512, 100 + (t * 2) % 200, (t * 6) % 512 + 512, 100 + (t * 2) % 200 + 320)).resize((FW, FH), Image.BILINEAR)).astype(np.float32) / 255
        bg = bg * (1 - 0.22 * sh[..., None])
        rs_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); rc = cairo.Context(rs_); rc.scale(s, s); rc.translate(-x0, -y0)
        rc.set_line_cap(cairo.LINE_CAP_ROUND); rc.set_line_join(cairo.LINE_JOIN_ROUND)
        for pts_, rk in RIVERS:
            rc.move_to(*pts_[0]); [rc.line_to(*q) for q in pts_[1:]]
            rc.set_line_width(min(1.6 + 0.20 * s, 7.0) * (1.25 if rk <= 3 else 0.85) / s); rc.set_source_rgba(0.33, 0.72, 0.95, 0.9 * ramp(-self.span, -200, -120)); rc.stroke()
        rcol, ra = arr(rs_, FW, FH); self.bg = bg * (1 - ra[..., None]) + rcol; self.lm = lm
        self.ts = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); self.tc = cairo.Context(self.ts); self.tc.scale(s, s); self.tc.translate(-x0, -y0)
        self.ls = cairo.ImageSurface(cairo.FORMAT_ARGB32, FW, FH); self.lc = cairo.Context(self.ls)
        self.mc = cairo.Context(self.ls); self.mc.scale(s, s); self.mc.translate(-x0, -y0)
        self.lw = 1 / s
        for c in (self.tc, self.mc, self.lc): c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    def fl(self, lon, lat):
        X, Y = px(lon, lat); return (X - self.x0) * self.s, (Y - self.y0) * self.s
    def scr(self, lon, lat): return f2o(*self.fl(lon, lat))
    # territory with optional reveal clip
    def terr(self, rs, col, a, outline=(1, 1, 1), ow=2.2, dash=None, fill_a=0.78, clip=None):
        if a <= 0.005: return
        for ctx_, fill in ((self.tc, True), (self.mc, False)):
            ctx_.save()
            if clip: clip(ctx_)
            path(ctx_, rs)
            if fill:
                if col is not None: ctx_.set_source_rgba(*col, fill_a * a); ctx_.fill()
                else: ctx_.new_path()
            elif outline is not None:
                if dash: ctx_.set_dash([dash[0] * self.lw, dash[1] * self.lw])
                ctx_.set_source_rgba(*outline, 0.9 * a); ctx_.set_line_width(ow * self.lw); ctx_.stroke()
            else: ctx_.new_path()
            ctx_.restore()
    def radial_clip(self, lon, lat, rad_px):
        X, Y = px(lon, lat)
        def f(c): c.arc(X, Y, rad_px / self.s if False else rad_px, 0, 2 * math.pi); c.clip()
        return f
    def wipe_clip(self, lon):
        wx, _ = px(lon, 0)
        def f(c): c.rectangle(-1e5, -1e5, wx + 1e5, 2e5); c.clip()
        return f
    def tname(self, s_, lon, lat, size, a, sp=0.12, col=(1, 1, 1)):
        if a > 0.01:
            X, Y = self.fl(lon, lat); text_at(self.lc, s_, X, Y, size, a, SERIF, col, spacing=sp, shadow=0.6)
    def city(self, nm, lon, lat, a, size=30, dead=0.0, side='r'):
        if a <= 0.01: return
        size = size * 1.35
        X, Y = self.fl(lon, lat); c = self.lc; c.new_path()
        col = (lerp(1, .55, dead), lerp(1, .12, dead), lerp(1, .1, dead))
        c.set_source_rgba(0, 0, 0, .5 * a); c.arc(X + 2, Y + 2, 10, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*col, a); c.arc(X, Y, 9, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(0.1, 0.1, 0.1, a); c.set_line_width(1.5); c.arc(X, Y, 9, 0, 2 * math.pi); c.stroke()
        if nm:
            if side == 'r': text_at(c, nm, X + 18, Y + 12, size, a * (1 - .45 * dead), SERIF, (1, 1, 1), 'l', 0.08, 0.6)
            else: text_at(c, nm, X - 18, Y + 12, size, a * (1 - .45 * dead), SERIF, (1, 1, 1), 'r', 0.08, 0.6)
    def ripple(self, lon, lat, t, t0, t1, col=(1, .8, .55), rmax=330):
        rp = win(t, t0, t1, 0.3, 0.6)
        if rp <= 0: return
        X, Y = self.fl(lon, lat); self.lc.new_path()
        for k in range(3):
            u = ((t - t0) * 0.55 + k / 3) % 1
            self.lc.set_source_rgba(*col, rp * 0.55 * (1 - u)); self.lc.set_line_width(22 * (1 - u) + 4); self.lc.arc(X, Y, 30 + rmax * u, 0, 2 * math.pi); self.lc.stroke()
    def oceans(self, a=1.0):
        for nm, lo, la, smin, smax, size in OCEANS:
            a_ = (ramp(self.span, smin, smin * 1.2) * (1 - ramp(self.span, smax * 0.85, smax))) * a
            if a_ > 0.01:
                X, Y = self.fl(lo, la)
                if -400 < X < FW + 400 and -200 < Y < FH + 200: text_at(self.lc, nm, X, Y, size, 0.9 * a_, SANS, CYAN, spacing=0.55, glow=CYAN)
    def compose(self):
        tcol, ta = arr(self.ts, FW, FH)
        k = np.clip(self.lm * 1.15, 0, 1); ta = ta * k
        L = self.bg.mean(axis=2)
        low = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).resize((FW // 16, FH // 16), Image.BILINEAR).resize((FW, FH), Image.BILINEAR)).astype(np.float32) / 255
        rel = np.clip(L / (low + 1e-3), 0.55, 1.6) ** 1.25
        tint = np.clip(tcol * rel[..., None] * 1.05, 0, 1) * k[..., None]
        flat = self.bg * (1 - ta[..., None]) + tint
        lcol, la_ = arr(self.ls, FW, FH); flat = flat * (1 - la_[..., None]) + lcol
        flat_im = Image.fromarray((np.clip(flat, 0, 1) * 255).astype(np.uint8))
        out = np.asarray(flat_im.transform((OW, OH), Image.PERSPECTIVE, COEFFS, Image.BICUBIC)).astype(np.float32) / 255
        return out * (1 - HAZE[..., None]) + HAZE[..., None] * np.array([0.55, 0.70, 0.85]) * 0.9

def ui_layer():
    us = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); return us, cairo.Context(us)
def over(out, us):
    ucol, ua = arr(us, OW, OH); return out * (1 - ua[..., None]) + ucol

def geo(year, name): return BORD[year][name]
def poly(*pts): return Polygon(pts)
