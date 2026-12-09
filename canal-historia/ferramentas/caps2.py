"""Capítulos 3, 5, 6, 7, 8 e 10 — mesma lógica de caps.py (tempo n = segundos de narração; frases alinhadas em capXX.frases.json)."""
import math, sys, os, json
import numpy as np
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
import cairo
sys.path.insert(0, os.path.dirname(__file__))
from caps import *
from caps import CH as CH1

def FR(k):
    F = json.load(open(f'{PROJ}/narracao/cap{k}.frases.json'))
    return [f['start'] for f in F], [f['end'] for f in F]
def lerpc(a, b, u): return tuple(lerp(x, y, u) for x, y in zip(a, b))
def top(ui, t, s_, t0, t1, size=40, y=110):
    callout(ui, s_, OW / 2, y, size, win(t, t0, t1, .4, .5), 'c')
def polyline(c, M, pts, prog=1.0, width=9, col=(.55, .92, 1), a=1.0):
    if a <= 0.01 or prog <= 0: return
    L = [0]
    for p, q in zip(pts, pts[1:]): L.append(L[-1] + math.dist(p, q))
    lim = prog * L[-1]; q = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= lim: q.append(pts[i])
        else:
            f = (lim - L[i - 1]) / max(L[i] - L[i - 1], 1e-9); q.append((lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f))); break
    for w_, cc, aa in ((width + 8, (0.02, 0.1, 0.2), .45), (width, col, 1.0)):
        c.set_source_rgba(*cc, a * aa); c.set_line_width(w_)
        c.move_to(*M.fl(*q[0])); [c.line_to(*M.fl(*p)) for p in q[1:]]; c.stroke()
def mountains(M, pts, a, step=1.1, size=16):
    if a <= 0.01: return
    c = M.lc; c.new_path(); L = [0]
    for p, q in zip(pts, pts[1:]): L.append(L[-1] + math.dist(p, q))
    d = 0
    while d <= L[-1]:
        for i in range(1, len(pts)):
            if L[i] >= d:
                f = (d - L[i - 1]) / max(L[i] - L[i - 1], 1e-9); lo, la = lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f); break
        X, Y = M.fl(lo, la); s = size * (1 + 0.25 * math.sin(d * 7.3))
        c.move_to(X - s, Y + s * .55); c.line_to(X, Y - s); c.line_to(X + s, Y + s * .55); c.close_path()
        c.set_source_rgba(.42, .30, .18, .95 * a); c.fill_preserve(); c.set_source_rgba(1, 1, 1, .9 * a); c.set_line_width(2); c.stroke()
        c.move_to(X - s * .35, Y - s * .3); c.line_to(X, Y - s); c.line_to(X + s * .35, Y - s * .3); c.close_path(); c.set_source_rgba(1, 1, 1, .9 * a); c.fill()
        d += step
def glow_outline(M, rs, a, col=(.6, .85, 1), w=7):
    if a <= 0.01: return
    M.mc.save(); path(M.mc, rs); M.mc.set_source_rgba(*col, a); M.mc.set_line_width(w * M.lw); M.mc.stroke(); M.mc.restore()
def furs(M, t, t0, a, n=170, seed=7, lon=(62, 160), lat=(52, 70)):
    if a <= 0: return
    rng = np.random.default_rng(seed)
    for i in range(n):
        lo = rng.uniform(*lon); la = rng.uniform(*lat)
        if not R.SIB.contains(Point(lo, la)): continue
        k = ramp(t, t0 + i * 0.01, t0 + 0.6 + i * 0.01); X, Y = M.fl(lo, la); r = 7 + 2 * math.sin(t * 3 + i)
        grd = cairo.RadialGradient(X, Y, 0, X, Y, r * 2.6)
        grd.add_color_stop_rgba(0, 1, .9, .55, .95 * a * k); grd.add_color_stop_rgba(1, 1, .7, .2, 0)
        M.lc.set_source(grd); M.lc.arc(X, Y, r * 2.6, 0, 2 * math.pi); M.lc.fill()
def rclip(lon, lat, rad):
    X, Y = px(lon, lat)
    def f(c): c.arc(X, Y, max(rad, 0.01), 0, 2 * math.pi); c.clip()
    return f
def bclip(lon0, lat0, lon1, lat1):
    xa, ya = px(lon0, lat1); xb, yb = px(lon1, lat0)
    def f(c): c.rectangle(xa, ya, xb - xa, yb - ya); c.clip()
    return f
def badge_row(ui, t, items, t1, y=230, gap=420):
    n = len(items)
    for k, (ic, lab, t0) in enumerate(items):
        x = 960 + (k - (n - 1) / 2) * gap
        badge2(ui, ic, x, y, t, t0, t1, 44); callout(ui, lab, x, y + 76, 28, win(t, t0 + .2, t1, .3, .4), 'c')
def finish(out, t, pre, dur, num, title):
    out = title_card(out, t, -pre, -0.2, num, title)
    out = out * ramp(t, -pre, -pre + 0.4) * (1 - ramp(t, dur - 1.0, dur + 0.4))
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
def note(ui, t, a, s_='FRONTEIRAS APROXIMADAS'):
    text_at(ui, s_, OW - 40, OH - 30, 16, a, SANS, OFFW, 'r', shadow=.7)

AI = dict(ai=True, crop_bottom=0.1)
QING = (0.88, 0.62, 0.28); BRIT = (0.86, 0.32, 0.36); USA = (0.60, 0.48, 0.78); PRUS = (0.42, 0.46, 0.56); AUST = (0.96, 0.88, 0.58)
REDS = (0.74, 0.11, 0.12); CRIC = (0.80, 0.36, 0.22)
MOSCOW_ = MOSCOW
# Outer Manchuria (Amur + Ussuri), hand-drawn: Russian only after 1858/1860
OM = Polygon([(121.5, 53.3), (124.0, 53.4), (126.5, 52.6), (127.5, 50.25), (129.5, 49.4), (130.6, 48.0), (132.5, 47.7), (134.7, 48.3), (133.1, 45.1), (131.2, 42.9),
              (130.7, 42.3), (132.5, 43.0), (135.5, 43.8), (138.5, 47.0), (140.5, 50.0), (141.4, 52.5), (140.7, 53.6), (137.0, 54.2), (134.0, 54.6), (128.0, 54.3), (124.0, 54.0)])
AMUR = [(121.5, 53.3), (124.0, 53.5), (126.5, 52.6), (127.5, 50.25), (129.5, 49.4), (130.6, 48.0), (132.5, 47.7), (135.0, 48.45), (136.5, 49.6), (137.0, 50.6), (138.5, 52.2), (140.6, 52.95)]

# =============================== CAPÍTULO 3 ===============================
S3, E3 = FR('03')
C3_PRE, C3_DUR = 2.6, 170.4
URALS0 = [(59.3, 69.0), (60.5, 66.5), (59.6, 64.0), (59.3, 61.5), (59.5, 59.0), (59.8, 57.0), (59.0, 55.0), (58.4, 53.0), (58.6, 51.5)]
URAL_W = Polygon([(10, 82), (61.5, 82), (61.5, 69.0)] + URALS0 + [(58.6, 38), (10, 38)])
MUS30 = geo(1530, 'Tsardom of Muscovy').intersection(URAL_W)
R_MUS30 = rings(MUS30)
KAZH = Polygon([(44.5, 56.4), (46.5, 57.8), (49.0, 58.5), (52.5, 58.3), (54.5, 57.0), (54.0, 55.0), (52.5, 54.0), (50.0, 53.6), (48.0, 54.0), (46.0, 54.8), (45.0, 55.6)]).difference(MUS30)
ASTH = Polygon([(43.5, 48.8), (45.5, 50.0), (47.5, 49.6), (49.0, 48.5), (49.5, 46.8), (48.5, 45.5), (47.0, 44.6), (45.5, 44.8), (44.2, 45.6), (43.6, 47.2)])
R_KAZ3 = rings(KAZH); R_AST3 = rings(ASTH)
SIB3 = unary_union([geo(1530, 'Khanate of Sibir'), Polygon([(59.3, 61.2), (66, 61.5), (70, 60), (72, 57), (70, 55), (64, 55.5), (59.0, 55.8)])]).difference(MUS30).buffer(0)
R_SIB3 = rings(SIB3); R_SIB3o = rings(geo(1530, 'Khanate of Sibir').difference(MUS30))
R_NOG3 = rings(geo(1530, 'Nogai Horde').intersection(box(46, 44, 62, 56)).difference(KAZH).difference(ASTH).difference(MUS30))
VOLGA = [(32.9, 57.25), (34.9, 56.95), (35.9, 56.86), (37.4, 56.75), (38.4, 57.6), (39.9, 57.62), (41.0, 57.45), (42.2, 56.95), (44.0, 56.33), (46.0, 56.1),
         (47.2, 56.1), (48.6, 55.8), (49.1, 55.6), (49.1, 55.3), (48.8, 54.3), (49.4, 53.5), (50.1, 53.2), (49.3, 52.6), (48.0, 52.0), (46.0, 51.5),
         (45.6, 50.4), (44.5, 48.7), (45.4, 47.9), (46.6, 47.1), (48.0, 46.35), (48.4, 46.0), (48.9, 45.7)]
URALS = URALS0
STROG = Polygon([(54.5, 57.3), (55.0, 59.4), (56.5, 60.4), (58.3, 60.0), (58.9, 58.6), (58.3, 57.2), (56.5, 56.8)])
R_STROG = rings(STROG)
YROUTE = [(56.3, 58.0), (57.6, 57.9), (59.0, 58.0), (60.2, 58.1), (61.5, 58.0), (63.0, 57.6), (65.5, 57.15), (67.0, 57.6), (68.2, 58.1), (68.45, 58.05)]
KAZAN, ASTRA, ISKER, TEHRAN, BUKHARA = (49.12, 55.79), (48.03, 46.35), (68.45, 58.05), (51.4, 35.7), (64.42, 39.77)
CAM3 = make_camera([ck(-3, 44, 53, 40), ck(16, 44, 52.5, 38), ck(28.8, 44, 52.5, 38), ck(32, 53, 43, 54), ck(34.0, 53, 43, 54), ck(37, 46, 51.5, 36),
                    ck(48.6, 48, 55, 30), ck(51.0, 47.5, 53.5, 32), ck(54.3, 46, 51.5, 38), ck(63.4, 48, 54, 42), ck(67.5, 60, 57, 50), ck(84.6, 60, 57, 50), ck(88, 57.5, 58, 26),
                    ck(102.8, 57.5, 58, 26), ck(106.5, 50, 53, 48), ck(126.4, 50, 53, 48), ck(129.0, 62.5, 58, 26), ck(147, 66, 58, 24), ck(159.8, 66, 58, 24),
                    ck(166, 95, 60, 120), ck(172, 98, 60, 124)])
SFX3 = [(-2.6, 'sfx-whoosh.wav', -10), (0.2, 'sfx-sino-igreja.wav', -16), (16.2, 'sfx-whoosh.wav', -12), (21.0, 'sfx-pop.wav', -14), (29.4, 'sfx-whoosh.wav', -14),
        (34.6, 'sfx-pop.wav', -14), (38.2, 'sfx-pop.wav', -14), (41.0, 'sfx-whoosh.wav', -12), (41.4, 'sfx-canhao-polvora.wav', -12), (48.9, 'sfx-pop.wav', -12),
        (52.9, 'sfx-carimbo.wav', -10), (63.7, 'sfx-whoosh.wav', -12), (76.0, 'sfx-vento-neve.flac', -16), (83.0, 'sfx-pop.wav', -14), (87.8, 'sfx-pop.wav', -14),
        (103.3, 'sfx-pop.wav', -14), (112.5, 'sfx-pop.wav', -14), (120.5, 'sfx-pop.wav', -14), (124.4, 'sfx-pop.wav', -14), (127.0, 'sfx-whoosh.wav', -12),
        (130.2, 'sfx-whoosh.wav', -14), (135.3, 'sfx-whoosh.wav', -12), (135.8, 'sfx-canhao-polvora.wav', -12), (146.8, 'sfx-carimbo.wav', -10),
        (155.3, 'sfx-pop.wav', -14), (160.2, 'sfx-whoosh.wav', -12), (162.4, 'sfx-vento-neve.flac', -16)]

def cap3(n):
    t = n
    full = win(t, -0.3, 16.2, 0.7, 0.7) + win(t, 41.0, 48.9, .7, .7) + win(t, 130.2, 135.6, .7, .7) + win(t, 135.3, 146.7, .7, .7)
    if full < 0.999:
        M = Map(t, CAM3)
        M.terr(R_MUS30, RUSC, 1.0, fill_a=0.82, ow=2.4)
        M.terr(R_NOG3, (0.80, 0.72, 0.55), win(t, 16.4, 126.5, .8, 1.0), fill_a=0.4, ow=1.6)
        M.tname('HORDA NOGAI', 54.0, 50.0, 30, win(t, 17.0, 60.0, .5, .6), col=(1, .95, .8))
        kz = ramp(t, 48.9, 49.8); asr = ramp(t, 52.9, 53.8); sb = ramp(t, 146.8, 148.2)
        M.terr(R_KAZ3, lerpc((0.78, 0.30, 0.18), RUSC, kz), ramp(t, 16.4, 17.4), fill_a=0.8, ow=2.6)
        M.terr(R_AST3, lerpc((0.55, 0.10, 0.16), RUSC, asr), ramp(t, 16.4, 17.4), fill_a=0.8, ow=2.6)
        M.terr(rings(geo(1530, 'Khanate of Sibir').difference(MUS30)) if False else R_SIB3o, (0.62, 0.22, 0.10), ramp(t, 82.9, 83.8) * (1 - sb), fill_a=0.78, ow=2.6)
        if sb > 0: M.terr(R_SIB3, RUSC, 1.0, fill_a=0.82, ow=2.4, clip=rclip(*ISKER, lerp(0, 260, sb)))
        M.terr(R_STROG, GOLD, win(t, 87.8, 127.0, .6, .8), fill_a=0.7, ow=2.6)
        # the Volga
        va = win(t, 20.9, 64.0, .4, 1.0) * (1 + 0.35 * win(t, 54.5, 58.8, .4, .4) * (0.5 + 0.5 * math.sin(t * 6)))
        polyline(M.lc, M, VOLGA, ramp(t, 21.0, 24.8), 9, (.55, .92, 1), min(va, 1))
        M.tname('RIO VOLGA', 43.6, 52.2, 40, win(t, 22.4, 34.4, .5, .5), col=(.8, .95, 1))
        ta = win(t, 29.4, 34.6, .3, .6)
        curved_arrow(M.lc, M.fl(*ASTRA), M.fl(*TEHRAN), 0.15, ramp(t, 29.6, 31.4), 14, GOLD, ta)
        curved_arrow(M.lc, M.fl(*ASTRA), M.fl(*BUKHARA), -0.15, ramp(t, 30.0, 31.8), 14, GOLD, ta)
        M.tname('PÉRSIA', 52.5, 33.8, 40, ta); M.tname('ÁSIA CENTRAL', 64.5, 41.6, 40, ta)
        M.tname('CANATO DE KAZAN', 51.5, 56.6, 34, win(t, 38.1, 48.8, .4, .5)); M.tname('CANATO DE ASTRACÃ', 46.4, 48.0, 34, win(t, 38.5, 52.6, .4, .5))
        curved_arrow(M.lc, M.fl(*KAZAN), M.fl(58.5, 57.2), -0.1, ramp(t, 61.0, 62.8), 20, ACCENT, win(t, 60.8, 66.0, .3, .6))
        # Urals, Europe | Asia
        ua = ramp(t, 63.8, 66.4) * (1 - 0.5 * ramp(t, 160, 163))
        mountains(M, URALS, ua, 1.15, 15 if t < 160 else 9)
        M.tname('MONTES URAIS', 63.2, 62.3, 40, win(t, 64.4, 84.8, .5, .6))
        M.tname('EUROPA', 50.5, 61.5, 64, win(t, 68.6, 75.6, .5, .6), sp=0.3); M.tname('ÁSIA', 71.5, 61.5, 64, win(t, 69.3, 75.6, .5, .6), sp=0.3)
        M.tname('CANATO DA SIBÉRIA', 69.5, 56.0, 38, win(t, 83.0, 126.6, .5, .6) + win(t, 147.0, 152, .3, .6))
        M.tname('STROGANOV', 56.7, 58.9, 34, win(t, 88.2, 126.6, .5, .6), col=(1, .95, .8))
        # cossacks
        for nm, lo, la, t0 in (('DON', 41.0, 48.3, 112.6), ('IAIK', 53.0, 50.0, 113.4), ('ZAPORÓJIA', 34.8, 47.4, 114.2)):
            M.tname('COSSACOS', lo, la + 0.7, 30, win(t, t0, 126.4, .4, .6), col=(1, .9, .7)); M.tname(nm, lo, la - 0.3, 26, win(t, t0, 126.4, .4, .6), col=(1, .9, .7))
        # Yermak's route
        stripe_route(M.lc, [M.fl(*p) for p in YROUTE], ramp(t, 127.0, 130.6), GOLD, (0.08, 0.06, 0.04), 20, 12, win(t, 126.9, 160.0, .3, .8))
        M.ripple(*ISKER, t, 146.8, 151.0); M.ripple(69.4, 57.9, t, 155.3, 159.4, (1, .45, .35), 200)
        furs(M, t, 162.4, win(t, 162.3, 172, .6, .6))
        M.tname('SIBÉRIA', 100, 64, 80, win(t, 163.0, 172, .6, .6))
        M.city('MOSCOU', *MOSCOW, win(t, 16.4, 63.6, .4, .5), 30, side='l')
        M.city('KAZAN', *KAZAN, win(t, 34.6, 66.0, .4, .5), 30); M.city('ASTRACÃ', *ASTRA, win(t, 34.6, 63.6, .4, .5), 30)
        M.city('ISKER', *ISKER, win(t, 83.0, 160.0, .4, .5), 30)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        X, Y = M.scr(*KAZAN); miniature(ui, 'miniaturas/03-kazan-1552.png', X, Y + 10, t, 48.9, 53.4, 400, 'KAZAN · 1552')
        X, Y = M.scr(*ASTRA); badge2(ui, 'flag', X, Y - 60, t, 52.9, 58.8, 36); callout(ui, '1556 · ASTRACÃ', X + 48, Y - 60, 30, win(t, 53.0, 58.8, .3, .5))
        top(ui, t, 'O QUE ELE FEZ NO MAPA', 16.6, 20.6)
        top(ui, t, 'O MAIOR RIO DA EUROPA', 22.4, 28.6)
        top(ui, t, 'COMÉRCIO COM A PÉRSIA E A ÁSIA CENTRAL', 29.4, 33.9, 38)
        top(ui, t, 'DOIS HERDEIROS DA HORDA', 34.6, 40.6)
        top(ui, t, 'O VOLGA DE PONTA A PONTA', 54.6, 58.9)
        top(ui, t, 'O CAMINHO PARA O LESTE ESTÁ ABERTO', 59.4, 63.4)
        top(ui, t, 'A FRONTEIRA TRADICIONAL ENTRE EUROPA E ÁSIA', 68.6, 75.4, 36)
        top(ui, t, 'FLORESTAS SEM FIM · RIOS GIGANTESCOS', 76.0, 82.6)
        top(ui, t, 'A FAMÍLIA STROGANOV', 87.8, 96.6)
        Xs, Ys = M.scr(56.7, 58.6)
        badge2(ui, 'coin', Xs - 50, Ys - 150, t, 89.6, 102.6, 34); badge2(ui, 'scroll', Xs + 50, Ys - 150, t, 90.4, 102.6, 34)
        callout(ui, 'MINAS DE SAL · COMÉRCIO DE PELES', Xs, Ys + 70, 28, win(t, 90.0, 102.6, .3, .5), 'c')
        top(ui, t, 'PROTEGER AS TERRAS · CHEGAR ÀS PELES', 97.0, 102.6, 36)
        top(ui, t, 'ELES CONTRATAM COSSACOS · LÍDER: YERMAK', 103.3, 108.4, 36)
        top(ui, t, 'QUEM ERAM OS COSSACOS?', 109.0, 112.2)
        badge_row(ui, t, [('flag', 'HOMENS LIVRES', 112.5), ('swords', 'SAQUE · MERCENÁRIOS', 120.5), ('boat', 'MESTRES DOS RIOS', 124.4)], 126.6, 200)
        if 127.0 <= t <= 130.8:
            lo, la = along(YROUTE, ramp(t, 127.0, 130.6) * .98); X, Y = M.scr(lo, la); badge2(ui, 'boat', X, Y - 8, t, 127.0, 130.8, 30)
        X, Y = M.scr(60.2, 58.1); callout(ui, 'ARRASTANDO OS BARCOS PELOS URAIS', X - 30, Y + 70, 28, win(t, 128.0, 130.6, .3, .4), 'c')
        X, Y = M.scr(*ISKER); miniature(ui, 'miniaturas/03-isker.png', X, Y + 10, t, 147.0, 155.0, 400, 'ISKER · 1582')
        top(ui, t, 'A VANTAGEM DECISIVA: A PÓLVORA', 147.0, 149.6)
        top(ui, t, 'ARCABUZES CONTRA ARCO E FLECHA', 149.7, 154.9)
        X, Y = M.scr(69.4, 57.9); callout(ui, '1585 · YERMAK MORRE NO RIO IRTYSH', X + 40, Y - 90, 30, win(t, 155.4, 159.5, .3, .5))
        top(ui, t, 'A PORTA DA SIBÉRIA ESTÁ ABERTA', 160.2, 166.0)
        top(ui, t, 'MILHARES DE QUILÔMETROS DE FLORESTA', 166.2, 172)
        if t < 41: yr = 1547
        elif t < 52.9: yr = 1552
        elif t < 85: yr = 1556
        elif t < 126.8: yr = 1574
        elif t < 135.3: yr = 1581
        elif t < 155.3: yr = 1582
        else: yr = 1585
        ruler(ui, yr, win(t, 16.4, 172, .5, .5)); note(ui, t, win(t, 16.4, 172, .6, .6))
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/03-ivan-terrivel-vasnetsov-1897.jpg', t0=-0.3, t1=16.2, mode='contain', z0=1.0, z1=1.08,
                                  title='Czar Ivan, o Terrível', sub='Viktor Vasnetsov · 1897 · domínio público', text='1547 · O PRIMEIRO CZAR', text_pos=(1500, 120),
                                  extra=[('CZAR, DE "CÉSAR"', 1500, 200, 32, 8.5, 16.0)]))
    out = full_image(out, t, dict(img='reconstrucoes/03-cerco-kazan.png', t0=41.0, t1=48.9, z0=1.02, z1=1.14, c0=(.5, .5), c1=(.6, .45), text='1552 · O CERCO DE KAZAN', text_pos=(OW / 2, 110), **AI))
    out = full_image(out, t, dict(img='reconstrucoes/03-cossacos-arrastando-barcos.png', t0=130.2, t1=135.6, z0=1.02, z1=1.12, c0=(.4, .5), c1=(.55, .5), text='POR RIOS E POR TERRA', text_pos=(OW / 2, 110), **AI))
    out = full_image(out, t, dict(img='pinturas/03-yermak-surikov-1895.jpg', t0=135.3, t1=146.7, z0=1.0, z1=1.2, c0=(.35, .5), c1=(.6, .5),
                                  title='A conquista da Sibéria por Yermak', sub='Vasily Surikov · 1895 · domínio público', text='1582 · YERMAK TOMA ISKER', text_pos=(OW / 2, 110),
                                  extra=[('ALGUMAS CENTENAS CONTRA UM CANATO INTEIRO', OW / 2, 190, 32, 142.8, 146.4)]))
    return finish(out, t, C3_PRE, C3_DUR, 'CAPÍTULO 3', ['IVAN, O TERRÍVEL', 'E A PORTA DA SIBÉRIA'])

# =============================== CAPÍTULO 5 ===============================
S5, E5 = FR('05')
C5_PRE, C5_DUR = 2.6, 169.6
R_MUS1650 = rings(geo(1650, 'Tsardom of Muscovy').difference(OM))
MUS1700 = geo(1700, 'Tsardom of Muscovy').difference(OM)
R_MUS1700 = rings(MUS1700)
R_QING50 = rings(geo(1650, 'Manchu Empire'))
AMURRU = rings(Polygon([(121.6, 52.9), (124.5, 54.0), (128.5, 54.0), (133.0, 52.5), (137.5, 51.0), (136.0, 48.9), (131.5, 48.6), (128.0, 50.0), (126.0, 52.2)]))
CHUK = rings(R.RUS.intersection(box(160, 62, 200, 72)))
R_SW1700 = rings(geo(1700, 'Sweden')); R_OT1700 = rings(geo(1700, 'Ottoman Empire').intersection(box(18, 30, 50, 49))); R_PL1700 = rings(geo(1700, 'Polish–Lithuanian Commonwealth'))
TOBOLSK, TOMSK, IENIS, IAKUTSK, OKHOTSK, NERCH, ALBAZIN = (68.25, 58.2), (84.95, 56.5), (92.17, 58.45), (129.73, 62.03), (143.3, 59.36), (116.6, 51.98), (124.3, 53.4)
PORTAGES = [(60.0, 58.0), (89.0, 58.2), (105.2, 57.3), (137.0, 60.3)]
FORTS = [('TOBOLSK · 1587', TOBOLSK, 64.05, 'l'), ('TOMSK · 1604', TOMSK, 64.45, 'r'), ('IENISSEISK · 1619', IENIS, 64.85, 'r'), ('IAKUTSK · 1632', IAKUTSK, 65.25, 'r')]
PEOPLES = [('KHANTY', 70.5, 62.4), ('MANSI', 62.5, 60.6), ('EVENKS', 100, 61.5), ('SAKHA', 123.5, 65.2), ('BURIATES', 108, 53.4), ('CHUKCHIS', 172, 66.6)]
CAM5 = make_camera([ck(-3, 64, 57, 90), ck(16.8, 64, 57, 90), ck(22.4, 100, 60, 130), ck(45.0, 100, 60, 130), ck(49.6, 88, 58, 64), ck(63.4, 94, 58, 74),
                    ck(65.8, 125, 60, 96), ck(72.6, 138, 60, 80), ck(74.6, 105, 60, 140), ck(94.0, 105, 60, 140), ck(99.0, 126, 60, 150), ck(105.0, 128, 61, 150),
                    ck(109.0, 150, 64, 84), ck(113.6, 150, 64, 84), ck(127.3, 126, 50, 46), ck(150.8, 126, 50, 46), ck(154.8, 100, 57, 150), ck(156.2, 100, 57, 150),
                    ck(159.8, 29, 52, 46), ck(170, 30, 52, 44)])
SFX5 = [(-2.6, 'sfx-whoosh.wav', -10), (0.2, 'sfx-vento-neve.flac', -16), (16.6, 'sfx-whoosh.wav', -12), (17.4, 'sfx-pop.wav', -14), (24.8, 'sfx-whoosh.wav', -14),
        (29.6, 'sfx-tick.wav', -16), (30.6, 'sfx-tick.wav', -16), (31.6, 'sfx-tick.wav', -16), (32.6, 'sfx-tick.wav', -16), (50.0, 'sfx-pop.wav', -12),
        (53.1, 'sfx-pop.wav', -14), (57.9, 'sfx-whoosh.wav', -14), (64.05, 'sfx-pop.wav', -14), (64.45, 'sfx-pop.wav', -14), (64.85, 'sfx-pop.wav', -14),
        (65.25, 'sfx-pop.wav', -14), (70.2, 'sfx-mar-ondas.flac', -14), (75.2, 'sfx-pop.wav', -12), (82.1, 'sfx-whoosh.wav', -14), (92.8, 'sfx-pop.wav', -14),
        (101.0, 'sfx-tick.wav', -16), (101.6, 'sfx-tick.wav', -16), (102.2, 'sfx-tick.wav', -16), (102.8, 'sfx-tick.wav', -16), (103.4, 'sfx-tick.wav', -16),
        (104.0, 'sfx-tick.wav', -16), (113.6, 'sfx-whoosh.wav', -14), (127.3, 'sfx-whoosh.wav', -12), (132.4, 'sfx-pop.wav', -12), (135.6, 'sfx-canhao-polvora.wav', -16),
        (141.4, 'sfx-carimbo.wav', -10), (150.1, 'sfx-pop.wav', -14), (156.3, 'sfx-whoosh.wav', -12), (164.4, 'sfx-pop.wav', -12)]
def WL(t):
    if t < 64.0: return lerp(73, 93, ramp(t, 57.8, 63.6))
    if t < 66.3: return lerp(93, 132, ramp(t, 64.0, 65.8))
    return lerp(132, 192, ramp(t, 66.3, 72.6))

def dist_bars(ui, t, t0, t1):
    a = win(t, t0, t1, .4, .5)
    if a <= 0.01: return
    x0, w0 = 460, 1000
    for k, (lab, val, col) in enumerate((('URAIS ATÉ OKHOTSK (EM LINHA RETA)', 4500, ACCENT), ('LARGURA DO BRASIL', 4320, (0.30, 0.72, 0.40)))):
        y = 200 + k * 120; aa = a * ramp(t, t0 + k * .8, t0 + .6 + k * .8); w = w0 * val / 4500 * ease(ramp(t, t0 + k * .8, t0 + 1.6 + k * .8))
        ui.set_source_rgba(0, 0, 0, .4 * aa); rrect(ui, x0 - 20, y - 46, w0 + 40, 108, 8); ui.fill()
        text_at(ui, lab, x0, y - 14, 26, aa, SANS, OFFW, 'l', 0.05)
        ui.set_source_rgba(*col, aa); rrect(ui, x0, y, max(w, 1), 36, 5); ui.fill()
        text_at(ui, f'≈ {val:,} KM'.replace(',', '.'), x0 + w + 16 if w < w0 - 200 else x0 + w - 16, y + 28, 26, aa, SANS, OFFW, 'l' if w < w0 - 200 else 'r')

def cap5(n):
    t = n
    full = win(t, -0.3, 16.8, .7, .7) + win(t, 113.5, 127.3, .7, .7)
    if full < 0.999:
        M = Map(t, CAM5)
        late = ramp(t, 151.0, 152.0)
        M.terr(MUS1600, RUSC, 1.0, fill_a=0.82, ow=2.4)
        M.terr(R_MUS1650, RUSC, 1 - late, fill_a=0.82, ow=2.4, clip=M.wipe_clip(WL(t)))
        M.terr(R_MUS1700, RUSC, late, fill_a=0.82, ow=2.4)
        M.terr(AMURRU, RUSC, win(t, 134.8, 149.4, .6, 1.4), fill_a=0.55, ow=2, dash=(10, 8))
        M.terr(R_QING50, QING, win(t, 131.9, 152.0, .6, .8), fill_a=0.72)
        wa = win(t, 155.6, 172, .6, .6)
        M.terr(R_SW1700, SWC, wa, fill_a=0.72); M.terr(R_OT1700, OTTO, wa, fill_a=0.75); M.terr(R_PL1700, PLC, wa, fill_a=0.6)
        M.tname('SUÉCIA', 16.5, 62.5, 40, wa); M.tname('IMPÉRIO OTOMANO', 33.0, 39.6, 38, wa); M.tname('POLÔNIA-LITUÂNIA', 25, 52.6, 34, wa)
        # rivers
        rv = win(t, 24.7, 44.7, .6, .8)
        if rv > 0:
            for pts_, rk in RIVERS:
                if pts_[0][0] < px(55, 0)[0]: continue
                M.mc.move_to(*pts_[0]); [M.mc.line_to(*q) for q in pts_[1:]]
            M.mc.set_source_rgba(.55, .92, 1, rv); M.mc.set_line_width(5.5 * M.lw); M.mc.stroke()
        for nm, lo, la in (('OB', 72.5, 62.5), ('IENISSEI', 84.5, 64.5), ('LENA', 119.5, 61.6)):
            M.tname(nm, lo, la, 40, win(t, 25.2, 44.7, .5, .6), col=(.8, .95, 1))
        for k, (lo, la) in enumerate(PORTAGES):
            M.ripple(lo, la, t, 29.6 + k, 44.6, GOLD, 120)
        amr = win(t, 134.9, 152.0, .5, .8)
        polyline(M.lc, M, AMUR, ramp(t, 135.0, 137.0), 9, (.55, .92, 1), amr)
        M.tname('RIO AMUR', 133.0, 50.0, 36, amr, col=(.8, .95, 1))
        M.tname('CHINA · DINASTIA QING', 117, 44.5, 44, win(t, 132.3, 152.0, .5, .8))
        chk = win(t, 105.6, 113.6, .4, .6)
        if chk > 0: glow_outline(M, CHUK, chk * (0.6 + 0.4 * math.sin(t * 6)), GOLD, 6)
        for k, (nm, lo, la) in enumerate(PEOPLES):
            M.tname(nm, lo, la, 40, win(t, 101.0 + k * .6, 113.6, .3, .6), col=(1, .92, .7))
        for nm, p, t0, side in FORTS:
            M.city(nm, *p, win(t, t0, 94.0, .25, .6), 26, side=side)
        M.city('OKHOTSK', *OKHOTSK, win(t, 70.2, 94.0, .3, .6), 30, side='r')
        M.ripple(*OKHOTSK, t, 70.2, 74.4, CYAN, 260)
        M.city('ALBAZIN', *ALBAZIN, win(t, 135.4, 150.8, .4, .6), 26); M.city('NERCHINSK', *NERCH, win(t, 141.2, 150.8, .4, .6), 28, side='l')
        M.city('MOSCOU', *MOSCOW, win(t, 16.8, 24.0, .4, .5) + win(t, 159.0, 172, .4, .5), 30, side='l')
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        X, Y = M.scr(*MOSCOW); badge2(ui, 'coin', X, Y - 60, t, 17.2, 22.3, 36)
        top(ui, t, 'AS PELES: UMA DAS MAIORES RENDAS DO ESTADO', 17.2, 22.3, 36)
        top(ui, t, 'RIOS ENORMES, DE SUL PARA NORTE', 24.7, 29.0)
        top(ui, t, 'MAS OS AFLUENTES QUASE SE ENCOSTAM', 29.4, 33.2)
        top(ui, t, 'SOBE UM RIO · ARRASTA O BARCO · DESCE O PRÓXIMO', 33.8, 42.3, 34)
        top(ui, t, 'UMA ESCADA DE RIOS', 42.8, 45.0)
        top(ui, t, 'O MÉTODO', 45.2, 49.8)
        X, Y = M.scr(*TOMSK); miniature(ui, 'miniaturas/05-ostrog-siberiano.png', X, Y + 10, t, 50.0, 57.6, 400, 'OSTROG · FORTE DE PALIÇADA')
        badge2(ui, 'coin', X + 230, Y - 220, t, 53.1, 57.6, 36); callout(ui, 'IASAK · TRIBUTO EM PELES', X + 280, Y - 220, 30, win(t, 53.2, 57.6, .3, .5))
        top(ui, t, 'A ZIBELINA ACABA? PRÓXIMO RIO', 57.8, 63.8)
        X, Y = M.scr(*IAKUTSK); miniature(ui, 'miniaturas/05-iakutsk-1632.png', X, Y + 10, t, 65.4, 69.8, 380, None)
        X, Y = M.scr(*OKHOTSK); callout(ui, '1639 · O OCEANO PACÍFICO', X + 40, Y + 90, 34, win(t, 70.4, 74.2, .3, .5), 'c')
        bignumber(ui, '≈ 57 ANOS', 960, 170, win(t, 75.2, 81.8, .4, .5), 'DOS URAIS AO PACÍFICO · 1582 – 1639')
        dist_bars(ui, t, 82.1, 92.3)
        badge_row(ui, t, [('boat', 'DE BARCO', 92.8), ('flag', 'A PÉ', 93.2), ('snow', 'DE TRENÓ', 93.6)], 96.2)
        top(ui, t, 'A SIBÉRIA NÃO ESTAVA VAZIA', 96.6, 101.0)
        top(ui, t, 'DEZENAS DE POVOS', 101.1, 105.2)
        X, Y = M.scr(172, 66.0); callout(ui, 'NUNCA TOTALMENTE DOMINADOS', X - 40, Y + 80, 30, win(t, 106.0, 113.4, .3, .5), 'r')
        top(ui, t, 'ALGUÉM DO MESMO TAMANHO', 127.6, 131.8)
        X, Y = M.scr(*ALBAZIN); badge2(ui, 'swords', X, Y - 60, t, 135.6, 141.0, 36); callout(ui, 'CONFRONTOS NO AMUR', X + 48, Y - 60, 30, win(t, 135.7, 141.0, .3, .5))
        X, Y = M.scr(*NERCH); badge2(ui, 'scroll', X, Y - 60, t, 141.4, 150.8, 36); callout(ui, '1689 · TRATADO DE NERCHINSK', X - 50, Y - 60, 30, win(t, 141.5, 150.8, .3, .5), 'r')
        top(ui, t, 'O PRIMEIRO TRATADO ENTRE A CHINA E UMA POTÊNCIA EUROPEIA', 143.0, 147.3, 32)
        top(ui, t, 'A RÚSSIA RECUA DO AMUR', 147.8, 150.1)
        top(ui, t, 'POR ENQUANTO.', 150.1, 151.5)
        top(ui, t, 'DA EUROPA AO PACÍFICO', 151.6, 156.0)
        top(ui, t, 'MAS, NO OESTE, PRESA', 159.0, 161.4)
        top(ui, t, 'SEM UM PORTO DECENTE PARA A EUROPA', 161.8, 164.0)
        X, Y = M.scr(*MOSCOW); badge2(ui, 'crown', X, Y - 64, t, 164.4, 172, 38)
        if t < 64.0: yr = 1587
        elif t < 64.45: yr = 1587
        elif t < 64.85: yr = 1604
        elif t < 65.25: yr = 1619
        elif t < 66.3: yr = 1632
        elif t < 94.0: yr = 1639
        elif t < 127.3: yr = 1650
        elif t < 151.0: yr = 1689
        else: yr = 1700
        ruler(ui, yr, win(t, 16.8, 172, .5, .5)); note(ui, t, win(t, 16.8, 172, .6, .6))
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='reconstrucoes/05-zibelina-taiga.png', t0=-0.3, t1=16.8, z0=1.0, z1=1.18, c0=(.55, .5), c1=(.62, .42), text='A ZIBELINA · O "OURO MACIO"', text_pos=(OW / 2, 110), **AI))
    out = full_image(out, t, dict(img='reconstrucoes/05-povo-siberiano.png', t0=113.5, t1=127.3, z0=1.02, z1=1.16, c0=(.5, .5), c1=(.4, .55), text='TRIBUTO FORÇADO · VIOLÊNCIA · EPIDEMIAS', text_pos=(OW / 2, 110),
                                  extra=[('ALGO PARECIDO COM O QUE ACONTECEU NAS AMÉRICAS', OW / 2, 190, 32, 120.4, 127.0)], **AI))
    out = snow(out, t, win(t, 0.5, 16.0, 1.0, 1.0) * 0.6, n=240, seed=11)
    return finish(out, t, C5_PRE, C5_DUR, 'CAPÍTULO 5', ['O "OURO MACIO"', 'E A CORRIDA AO PACÍFICO'])

# =============================== CAPÍTULO 6 ===============================
S6, E6 = FR('06')
C6_PRE, C6_DUR = 2.6, 137.0
M1650g = geo(1650, 'Tsardom of Muscovy').difference(OM); M1700g = geo(1700, 'Tsardom of Muscovy').difference(OM); M1715g = geo(1715, 'Tsardom of Muscovy').difference(OM)
R_M1650, R_M1700, R_M1715 = rings(M1650g), rings(M1700g), rings(M1715g)
HETG = Polygon([(30.4, 51.6), (31.5, 52.3), (33.3, 52.3), (34.3, 51.6), (35.4, 50.6), (35.6, 49.6), (34.5, 49.0), (33.3, 49.1), (32.2, 49.4), (31.0, 49.9), (30.25, 50.35)]).difference(M1650g)
R_HET = rings(HETG)
BALTG = Polygon([(21.8, 57.6), (21.6, 58.6), (22.5, 59.4), (24.5, 59.6), (27.5, 59.5), (28.6, 60.6), (29.8, 61.2), (30.9, 61.7), (32.5, 61.0), (31.0, 59.8), (30.0, 59.0),
                 (28.2, 58.5), (27.5, 57.6), (26.5, 57.0), (25.0, 56.7), (24.0, 56.9), (23.3, 57.0)]).intersection(unary_union([geo(1700, 'Sweden'), M1715g])).difference(M1700g)
R_BALT = rings(BALTG)
M1721g = unary_union([M1715g, BALTG, HETG]).buffer(0)
R_M1715 = rings(M1721g)
R_PL1650 = rings(geo(1650, 'Polish–Lithuanian Commonwealth').difference(HETG))
SPB, NARVA, ARKH = (30.32, 59.94), (28.19, 59.38), (40.54, 64.54)
CAM6 = make_camera([ck(-3, 33, 50.5, 30), ck(0, 33, 50.5, 28), ck(20, 32, 50.5, 30), ck(26.6, 32, 50.5, 30), ck(43.4, 33, 54.5, 70), ck(58.6, 33, 54.5, 70),
                    ck(67.2, 33, 57, 34), ck(72.8, 33, 57, 34), ck(75.0, 29.5, 58.8, 20), ck(85.6, 29.5, 58.8, 20), ck(104.4, 30.3, 59.9, 7), ck(119.6, 30.3, 59.85, 6.4),
                    ck(122.5, 29, 59.3, 18), ck(126.0, 29, 59.3, 18), ck(131.0, 75, 58, 150), ck(137.5, 78, 58, 150)])
SFX6 = [(-2.6, 'sfx-whoosh.wav', -10), (0.6, 'sfx-pop.wav', -14), (13.0, 'sfx-carimbo.wav', -10), (20.2, 'sfx-whoosh.wav', -14), (26.6, 'sfx-whoosh.wav', -12),
        (43.6, 'sfx-whoosh.wav', -12), (45.0, 'sfx-vento-neve.flac', -18), (52.2, 'sfx-pop.wav', -14), (55.2, 'sfx-pop.wav', -14), (58.7, 'sfx-whoosh.wav', -12),
        (67.4, 'sfx-whoosh.wav', -12), (75.9, 'sfx-canhao-polvora.wav', -12), (82.5, 'sfx-pop.wav', -14), (85.8, 'sfx-whoosh.wav', -12), (86.4, 'sfx-canhao-polvora.wav', -10),
        (88.0, 'sfx-tambores-cavalos.wav', -12), (95.4, 'sfx-whoosh.wav', -12), (95.8, 'sfx-mar-ondas.flac', -18), (104.6, 'sfx-pop.wav', -12), (107.6, 'sfx-pop.wav', -12),
        (113.6, 'sfx-pop.wav', -12), (114.3, 'sfx-sino-igreja.wav', -16), (120.0, 'sfx-carimbo.wav', -10), (126.0, 'sfx-whoosh.wav', -12), (129.0, 'sfx-pop.wav', -12),
        (130.7, 'sfx-sino-igreja.wav', -14)]

def cap6(n):
    t = n
    full = win(t, 26.6, 43.6, .7, .7) + win(t, 58.7, 67.4, .7, .7) + win(t, 85.8, 95.6, .7, .7) + win(t, 95.4, 104.6, .7, .7)
    if full < 0.999:
        M = Map(t, CAM6)
        imp = ramp(t, 125.5, 126.5)
        M.terr(R_M1650, RUSC, 1 - imp, fill_a=0.82, ow=2.4)
        het = ramp(t, 13.0, 14.4)
        M.terr(R_HET, lerpc((0.95, 0.62, 0.25), RUSC, het), ramp(t, 0.6, 1.6) * (1 - imp), fill_a=0.8, ow=2.6)
        M.terr(R_PL1650, PLC, win(t, -3, 43.6, .5, .6), fill_a=0.6)
        wa = win(t, 52.1, 126.0, .5, .8)
        M.terr(R_OT1700, OTTO, wa, fill_a=0.75)
        sa = ramp(t, 55.2, 55.9) * (1 - ramp(t, 126, 127))
        M.terr(R_SW1700, SWC, sa, fill_a=0.72)
        bt = ramp(t, 120.0, 121.2)
        M.terr(R_BALT, lerpc(SWC, RUSC, bt), max(sa, bt * (1 - imp)), fill_a=0.85, ow=2.8)
        M.terr(R_M1715, RUSC, imp, fill_a=0.82, ow=2.4)
        if imp > 0: glow_outline(M, R_M1715, win(t, 126.0, 137, .6, .6) * (0.6 + 0.4 * math.sin(t * 5)), (.7, .9, 1), 6)
        M.tname('HETMANATO COSSACO', 34.6, 49.6, 34, win(t, 1.0, 20.0, .5, .6), col=(1, .92, .75))
        M.tname('POLÔNIA-LITUÂNIA', 24.5, 52.3, 36, win(t, -3, 26.6, .5, .6))
        M.tname('IMPÉRIO OTOMANO', 31, 39.6, 36, win(t, 52.4, 58.6, .5, .5))
        M.tname('SUÉCIA', 16.5, 62.5, 40, win(t, 55.3, 72.8, .5, .5))
        curved_arrow(M.lc, M.fl(*MOSCOW), M.fl(*SPB), -0.15, ramp(t, 68.0, 70.0), 22, ACCENT, win(t, 67.6, 73.2, .3, .6))
        curved_arrow(M.lc, M.fl(23.5, 59.0), M.fl(27.7, 59.3), 0.2, ramp(t, 76.0, 77.4), 22, SWC, win(t, 75.9, 85.6, .3, .6))
        M.ripple(*NARVA, t, 76.0, 81.6, (1, .45, .35), 220)
        M.ripple(*KIEV, t, 9.0, 13.6, (.6, .8, 1), 220)
        M.ripple(*ARKH, t, 45.0, 51.4, (.8, .95, 1), 200)
        M.city('KIEV', *KIEV, win(t, 0.4, 26.6, .4, .5), 30, side='l'); M.city('MOSCOU', *MOSCOW, win(t, 0.4, 26.6, .4, .5) + win(t, 43.6, 73.2, .4, .5), 30, side='l')
        M.city('ARKHANGELSK', *ARKH, win(t, 44.9, 58.6, .4, .5), 30)
        M.city('NARVA', *NARVA, win(t, 73.4, 85.6, .4, .5), 30, side='l')
        M.city('SÃO PETERSBURGO' if t > 105 else '', *SPB, win(t, 104.6, 126.0, .4, .5), 22)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        X, Y = M.scr(34.6, 49.6); callout(ui, '1654 · OS COSSACOS ACEITAM A PROTEÇÃO DO CZAR', X, Y - 170, 30, win(t, 0.8, 8.3, .3, .5), 'c')
        X, Y = M.scr(*KIEV); callout(ui, 'KIEV · RECONHECIDA EM TRATADO COM A POLÔNIA EM 1686', X + 30, Y + 110, 28, win(t, 9.0, 19.6, .3, .5), 'l')
        top(ui, t, 'UMA HISTÓRIA LIDA DE FORMAS DIFERENTES ATÉ HOJE', 20.2, 26.2, 36)
        top(ui, t, 'O PROBLEMA', 43.8, 46.0)
        X, Y = M.scr(*ARKH); badge2(ui, 'snow', X, Y - 64, t, 45.0, 58.6, 36); callout(ui, 'ÚNICO PORTO · CONGELADO BOA PARTE DO ANO', X + 48, Y - 64, 28, win(t, 45.1, 52.0, .3, .5))
        top(ui, t, 'O MAR NEGRO: DOS OTOMANOS', 52.2, 55.0)
        top(ui, t, 'O BÁLTICO: UM "LAGO SUECO"', 55.2, 58.6)
        top(ui, t, 'A META: TIRAR O BÁLTICO DA SUÉCIA', 67.6, 73.0)
        X, Y = M.scr(*NARVA); badge2(ui, 'swords', X, Y - 64, t, 75.9, 82.2, 36); callout(ui, '1700 · DESASTRE EM NARVA', X + 48, Y - 64, 30, win(t, 76.0, 82.2, .3, .5))
        top(ui, t, 'UM EXÉRCITO SUECO MUITO MENOR', 77.0, 81.8)
        top(ui, t, 'PEDRO RECONSTRÓI O EXÉRCITO DO ZERO', 82.4, 85.6)
        X, Y = M.scr(*SPB)
        miniature(ui, 'miniaturas/06-sao-petersburgo-1-pantano.png', X, Y + 150, t, 104.6, 107.7, 520, '1703 · O PÂNTANO')
        miniature(ui, 'miniaturas/06-sao-petersburgo-2-fortaleza.png', X, Y + 150, t, 107.6, 113.7, 520, 'FORTALEZA DE PEDRO E PAULO')
        miniature(ui, 'miniaturas/06-sao-petersburgo-3-cidade.png', X, Y + 150, t, 113.6, 120.0, 520, 'SÃO PETERSBURGO')
        top(ui, t, 'SÃO PETERSBURGO', 105.9, 107.4, 44)
        top(ui, t, 'DEZENAS DE MILHARES DE TRABALHADORES FORÇADOS', 107.6, 113.6, 36)
        top(ui, t, 'A NOVA CAPITAL', 114.2, 116.6)
        top(ui, t, '"JANELA PARA A EUROPA"', 116.9, 119.8)
        X, Y = M.scr(27.0, 59.0); badge2(ui, 'scroll', X, Y - 70, t, 120.0, 125.4, 36); callout(ui, '1721 · PAZ COM A SUÉCIA', X + 48, Y - 70, 30, win(t, 120.1, 125.4, .3, .5))
        top(ui, t, 'NÃO ERA MAIS SÓ CZAR...', 125.2, 128.9)
        top(ui, t, 'ERA IMPERADOR', 129.0, 130.6, 44)
        X, Y = M.scr(*MOSCOW); badge2(ui, 'eagle', X, Y - 70, t, 129.0, 137.5, 40, ring=(1, .85, .4))
        bignumber(ui, 'IMPÉRIO RUSSO', 960, 150, win(t, 130.7, 137.5, .4, .5), 'A PARTIR DE 1721')
        if t < 8.7: yr = 1654
        elif t < 43.6: yr = 1686
        elif t < 67.4: yr = 1696
        elif t < 82.4: yr = 1700
        elif t < 104.6: yr = 1703
        elif t < 120.0: yr = 1703
        else: yr = 1721
        ruler(ui, yr, win(t, 0.4, 137.5, .5, .5)); note(ui, t, win(t, 0.4, 137.5, .6, .6))
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/06-pedro-serov-1907.jpg', t0=26.6, t1=43.6, z0=1.0, z1=1.18, c0=(.5, .5), c1=(.42, .45),
                                  title='Pedro I', sub='Valentin Serov · 1907 · domínio público', text='1696 · PEDRO GOVERNA SOZINHO', text_pos=(OW / 2, 110),
                                  extra=[('MAIS DE 2 METROS DE ALTURA', OW / 2, 190, 32, 33.3, 38.6), ('MODERNIZAR À MANEIRA EUROPEIA', OW / 2, 190, 32, 39.0, 43.2)]))
    out = full_image(out, t, dict(img='reconstrucoes/06-estaleiro-holandes.png', t0=58.7, t1=67.4, z0=1.02, z1=1.14, c0=(.5, .5), c1=(.42, .5), text='PEDRO NUM ESTALEIRO NA HOLANDA', text_pos=(OW / 2, 110), **AI))
    out = full_image(out, t, dict(img='pinturas/06-poltava.jpg', t0=85.8, t1=95.6, z0=1.0, z1=1.22, c0=(.5, .5), c1=(.4, .62),
                                  title='Batalha de Poltava', sub='Pierre-Denis Martin · 1726 · domínio público', text='1709 · POLTAVA', text_pos=(OW / 2, 110),
                                  extra=[('O FIM DA SUÉCIA COMO GRANDE POTÊNCIA', OW / 2, 190, 32, 92.5, 95.3)]))
    out = full_image(out, t, dict(img='reconstrucoes/06-pantano-neva.png', t0=95.4, t1=104.6, z0=1.02, z1=1.16, c0=(.5, .5), c1=(.55, .45), text='1703 · NA FOZ DO RIO NEVA', text_pos=(OW / 2, 110), **AI))
    return finish(out, t, C6_PRE, C6_DUR, 'CAPÍTULO 6', ['PEDRO, O GRANDE'])

# =============================== CAPÍTULO 7 ===============================
S7, E7 = FR('07')
C7_PRE, C7_DUR = 2.6, 95.0
RE83 = geo(1783, 'Russian Empire').difference(OM); RE00 = geo(1800, 'Russian Empire').difference(OM)
PL15 = geo(1715, 'Polish–Lithuanian Commonwealth')
CRI7 = CRI.intersection(RE83)
R_CRI7 = rings(CRI7)
R_BLK = rings(RE83.difference(M1715g).intersection(box(28, 41, 50, 49.5)).difference(CRI7))
RU1 = RE83.difference(M1715g).intersection(PL15); PR1 = geo(1783, 'Prussia').intersection(PL15); AU1 = geo(1783, 'Austrian Empire').intersection(PL15)
RU2 = RE00.intersection(PL15).difference(RU1); PR2 = geo(1800, 'Prussia').intersection(PL15).difference(PR1); AU2 = geo(1800, 'Austrian Empire').intersection(PL15).difference(AU1)
R_PL15 = rings(PL15)
PARTS = [(rings(RU1), RUSC, 66.8), (rings(PR1), PRUS, 67.2), (rings(AU1), AUST, 67.6), (rings(RU2), RUSC, 70.8), (rings(PR2), PRUS, 71.2), (rings(AU2), AUST, 73.6)]
R_PR83 = rings(geo(1783, 'Prussia').difference(PL15)); R_AU83 = rings(geo(1783, 'Austrian Empire').difference(PL15))
R_OT83 = rings(geo(1783, 'Ottoman Empire').intersection(box(18, 30, 50, 49)))
RA = geo(1815, 'Russian Empire').intersection(box(190.5, 50, 240, 75)); R_RA = rings(RA)
SEBAST, KODIAK, SITKA, BERLIN, VIENNA = (33.52, 44.6), (207.6, 57.6), (224.67, 57.05), (13.4, 52.52), (16.37, 48.2)
CAM7 = make_camera([ck(-3, 34, 48, 30), ck(14.4, 33, 49, 32), ck(22.5, 34, 47, 24), ck(50.9, 34, 47, 24), ck(54.5, 24, 51.5, 30), ck(78.2, 24, 51.5, 30),
                    ck(81.0, 110, 58, 160), ck(84.0, 205, 60, 64), ck(95.5, 208, 59.5, 58)])
SFX7 = [(-2.6, 'sfx-whoosh.wav', -10), (0.2, 'sfx-sino-igreja.wav', -16), (14.4, 'sfx-whoosh.wav', -12), (22.9, 'sfx-whoosh.wav', -14), (28.4, 'sfx-canhao-polvora.wav', -16),
        (29.2, 'sfx-pop.wav', -14), (31.8, 'sfx-carimbo.wav', -12), (40.0, 'sfx-carimbo.wav', -8), (44.7, 'sfx-pop.wav', -12), (45.0, 'sfx-mar-ondas.flac', -18),
        (51.2, 'sfx-whoosh.wav', -12), (61.2, 'sfx-whoosh.wav', -14), (66.8, 'sfx-papel-rasgando.wav', -12), (70.8, 'sfx-papel-rasgando.wav', -12),
        (73.6, 'sfx-papel-rasgando.wav', -12), (76.1, 'sfx-pop.wav', -14), (78.7, 'sfx-whoosh.wav', -10), (84.4, 'sfx-pop.wav', -12), (84.6, 'sfx-mar-ondas.flac', -16),
        (86.6, 'sfx-pop.wav', -12)]

def cap7(n):
    t = n
    full = win(t, -0.3, 14.4, .7, .7)
    if full < 0.999:
        M = Map(t, CAM7)
        M.terr(rings(M1715g), RUSC, 1.0, fill_a=0.82, ow=2.4)
        M.terr(R_OT83, OTTO, win(t, -3, 54.0, .5, .8), fill_a=0.75)
        ind = ramp(t, 31.8, 32.8); ann = ramp(t, 40.0, 41.0)
        M.terr(R_CRI7, lerpc(lerpc((0.40, 0.70, 0.50), (0.88, 0.80, 0.62), ind), RUSC, ann), 1.0, fill_a=0.8, ow=2.6)
        M.terr(R_BLK, RUSC, ramp(t, 32.0, 33.2), fill_a=0.82, ow=2.4)
        pa = win(t, 51.0, 96, .5, .5)
        M.terr(R_PL15, PLC, pa * (1 - ramp(t, 73.6, 74.6)), fill_a=0.7)
        M.terr(R_PR83, PRUS, ramp(t, 61.0, 62.0) * pa, fill_a=0.72); M.terr(R_AU83, AUST, ramp(t, 61.0, 62.0) * pa, fill_a=0.72)
        for rs, col, t0 in PARTS:
            pul = 1 + (0.4 * win(t, 76.0, 78.2, .3, .3) * (0.5 + 0.5 * math.sin(t * 7)) if col == RUSC else 0)
            M.terr(rs, col, ramp(t, t0, t0 + 0.6), fill_a=min(0.82 * pul, 1), ow=2.6)
        M.terr(R_RA, RUSC, 1.0, fill_a=0.82, ow=2.4, clip=M.wipe_clip(lerp(190, 242, ramp(t, 84.4, 88.4))))
        M.tname('IMPÉRIO OTOMANO', 31, 39.8, 36, win(t, 22.9, 51.0, .5, .5))
        M.tname('CRIMEIA', 34.2, 45.3, 30, win(t, 31.8, 51.0, .4, .5))
        M.tname('POLÔNIA-LITUÂNIA', 24.0, 53.0, 40, win(t, 51.4, 74.0, .5, .6))
        M.tname('PRÚSSIA', 13.0, 53.6, 36, win(t, 61.2, 79, .5, .5)); M.tname('ÁUSTRIA', 16.5, 47.6, 36, win(t, 61.2, 79, .5, .5))
        aa = win(t, 61.1, 66.6, .3, .6)
        curved_arrow(M.lc, M.fl(33.5, 55.5), M.fl(27.2, 53.6), 0.12, ramp(t, 61.2, 62.8), 18, RUSC, aa)
        curved_arrow(M.lc, M.fl(*BERLIN), M.fl(19.0, 52.6), -0.12, ramp(t, 61.6, 63.2), 18, PRUS, aa)
        curved_arrow(M.lc, M.fl(*VIENNA), M.fl(21.5, 50.2), 0.12, ramp(t, 62.0, 63.6), 18, (0.85, 0.72, 0.3), aa)
        M.tname('ESTREITO DE BERING', 191.0, 63.6, 30, win(t, 79.5, 95, .5, .5), col=CYAN)
        curved_arrow(M.lc, M.fl(160.0, 56.5), M.fl(205.5, 57.4), -0.12, ramp(t, 81.5, 84.0), 16, GOLD, win(t, 81.4, 90.0, .3, .6))
        M.tname('AMÉRICA RUSSA', 210, 64.5, 44, win(t, 89.0, 96, .5, .5))
        M.city('SEBASTOPOL', *SEBAST, win(t, 44.7, 51.0, .4, .5), 28, side='l')
        M.city('KODIAK', *KODIAK, win(t, 84.4, 96, .4, .5), 28, side='l')
        M.city('SITKA', *SITKA, win(t, 86.6, 96, .4, .5), 28)
        M.ripple(*KODIAK, t, 84.4, 88.6, CYAN, 220)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        framed_painting(ui, 'pinturas/07-catarina-ii.jpg', 80, 220, 320, 470, win(t, 14.4, 22.6, .45, .45), 'CATARINA II', '1729 – 1796', (1 - ease((t - 14.4) / .5)) * -60)
        top(ui, t, '34 ANOS NO TRONO · 1762 – 1796', 14.6, 19.2)
        top(ui, t, 'CATARINA, A GRANDE', 19.3, 22.6, 44)
        top(ui, t, 'O OBJETIVO: O MAR NEGRO', 22.9, 28.1)
        X, Y = M.scr(37.5, 47.0); badge2(ui, 'swords', X - 50, Y - 40, t, 28.4, 31.4, 36); badge2(ui, 'swords', X + 50, Y - 40, t, 29.2, 31.4, 36)
        top(ui, t, 'DUAS GUERRAS CONTRA OS OTOMANOS', 28.3, 31.4)
        X, Y = M.scr(34.2, 45.3); callout(ui, '1774 · DEIXA DE SER PROTEGIDA OTOMANA', X + 60, Y - 90, 28, win(t, 32.0, 38.2, .3, .5))
        badge2(ui, 'scroll', X, Y - 90, t, 38.6, 44.0, 36); callout(ui, '1783 · ANEXADA POR DECRETO', X + 48, Y - 90, 30, win(t, 38.7, 44.0, .3, .5))
        X, Y = M.scr(*SEBAST); miniature(ui, 'miniaturas/07-sebastopol-1783.png', X, Y + 20, t, 44.7, 51.0, 420, 'SEBASTOPOL · BASE DA FROTA DO MAR NEGRO')
        top(ui, t, 'NO OESTE, ALGO AINDA MAIS RADICAL', 51.2, 54.4)
        top(ui, t, 'FRACA E DIVIDIDA', 55.0, 60.6)
        top(ui, t, 'RÚSSIA · PRÚSSIA · ÁUSTRIA', 61.1, 65.4)
        for k, (yr_, t0) in enumerate((('1772', 66.8), ('1793', 70.8), ('1795', 73.6))):
            x = 960 + (k - 1) * 200
            callout(ui, yr_, x, 200, 40, win(t, t0, 76.0, .3, .5), 'c')
        top(ui, t, 'TRÊS PARTILHAS', 65.8, 75.5)
        top(ui, t, 'A POLÔNIA DESAPARECE DO MAPA', 75.5, 76.0)
        top(ui, t, 'A MAIOR FATIA FICA COM A RÚSSIA', 76.0, 78.4)
        X, Y = M.scr(*KODIAK); callout(ui, '1784 · PRIMEIRO ASSENTAMENTO PERMANENTE', X - 40, Y + 80, 28, win(t, 84.5, 90.2, .3, .5), 'r')
        X, Y = M.scr(*SITKA); miniature(ui, 'miniaturas/07-sitka-novo-arkhangelsk.png', X - 60, Y + 30, t, 86.6, 96, 400, 'NOVO-ARKHANGELSK (SITKA)')
        top(ui, t, 'UM PÉ NA AMÉRICA DO NORTE', 90.3, 96)
        if t < 31.6: yr = 1762
        elif t < 38.5: yr = 1774
        elif t < 51.0: yr = 1783
        elif t < 70.8: yr = 1772
        elif t < 73.6: yr = 1793
        elif t < 79.0: yr = 1795
        else: yr = 1784
        ruler(ui, yr, win(t, 14.4, 96, .5, .5)); note(ui, t, win(t, 14.4, 96, .6, .6))
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/07-catarina-ii.jpg', t0=-0.3, t1=14.4, mode='contain', z0=1.0, z1=1.08,
                                  title='Catarina II', sub='Vigilius Eriksen · c. 1762 · domínio público', text='1762 · UMA PRINCESA ALEMÃ NO TRONO', text_pos=(1480, 120)))
    return finish(out, t, C7_PRE, C7_DUR, 'CAPÍTULO 7', ['CATARINA, A GRANDE'])

# =============================== CAPÍTULO 8 ===============================
S8, E8 = FR('08')
C8_PRE, C8_DUR = 2.6, 127.8
RE00b = RE00
GEO8 = geo(1914, 'Georgia'); FIN8 = geo(1914, 'Grand Duchy of Finland')
BESS = Polygon([(26.6, 48.3), (27.8, 48.4), (28.6, 48.1), (29.2, 47.5), (29.6, 46.9), (30.1, 46.4), (29.7, 45.3), (28.2, 45.4), (28.1, 46.0), (27.2, 47.4)])
CAUCP = Polygon([(37.0, 44.9), (39.5, 44.0), (41.5, 43.3), (43.5, 42.8), (45.7, 42.4), (47.5, 41.4), (48.6, 41.8), (47.8, 43.0), (47.4, 44.0), (45.0, 44.4), (42.0, 44.6), (39.5, 45.0), (37.5, 45.2)])
RE14 = geo(1914, 'Russian Empire')
CENT = RE14.difference(geo(1815, 'Russian Empire')).intersection(box(46, 34, 90, 52))
SAKH = geo(1914, 'Sakhalin (RU)')
E1914 = unary_union([RE14, GEO8, FIN8, SAKH]).buffer(0.01)
R_E1914 = rings(E1914)
R_RE00 = rings(RE00b.difference(CAUCP)); R_GEO8, R_FIN8, R_BESS, R_CAUC, R_CENT, R_OM = rings(GEO8), rings(FIN8), rings(BESS), rings(CAUCP), rings(CENT), rings(OM)
R_RAJ = rings(geo(1880, 'British Raj')); R_AFG = rings(geo(1880, 'Afghanistan')); R_QING80 = rings(geo(1880, 'Manchu Empire').difference(OM))
R_OT80 = rings(geo(1880, 'Ottoman Empire').intersection(box(18, 30, 50, 49)))
PARIS, TASHKENT, SAMARK, KHIVA, VLADIV = (2.35, 48.85), (69.24, 41.3), (66.97, 39.65), (60.36, 41.38), (131.9, 43.12)
CAM8 = make_camera([ck(-3, 33, 53.5, 72), ck(0, 33, 53.5, 72), ck(22.6, 33, 53.5, 72), ck(33.6, 43, 43.5, 18), ck(41.6, 43, 43.5, 18), ck(48.9, 67, 37.5, 46),
                    ck(61.2, 67, 37.5, 46), ck(64.6, 129, 48.5, 40), ck(84.4, 129, 48.5, 40), ck(88.0, 205, 60, 62), ck(115.4, 205, 60, 62), ck(121.0, 100, 55, 176), ck(128.5, 100, 55, 180)])
SFX8 = [(-2.6, 'sfx-whoosh.wav', -10), (5.4, 'sfx-pop.wav', -12), (8.1, 'sfx-pop.wav', -12), (12.2, 'sfx-pop.wav', -12), (16.0, 'sfx-tambores-cavalos.wav', -14),
        (18.0, 'sfx-vento-neve.flac', -16), (23.2, 'sfx-whoosh.wav', -12), (23.6, 'sfx-canhao-polvora.wav', -16), (33.6, 'sfx-whoosh.wav', -12), (37.0, 'sfx-carimbo.wav', -12),
        (42.0, 'sfx-whoosh.wav', -12), (48.9, 'sfx-whoosh.wav', -12), (49.4, 'sfx-pop.wav', -14), (56.6, 'sfx-pop.wav', -12), (61.9, 'sfx-whoosh.wav', -12),
        (69.6, 'sfx-carimbo.wav', -10), (77.8, 'sfx-pop.wav', -12), (78.0, 'sfx-mar-ondas.flac', -18), (84.8, 'sfx-whoosh.wav', -12), (86.2, 'sfx-pop.wav', -14),
        (88.0, 'sfx-pop.wav', -14), (89.8, 'sfx-pop.wav', -14), (92.6, 'sfx-whoosh.wav', -12), (100.5, 'sfx-whoosh.wav', -12), (101.6, 'sfx-carimbo.wav', -10),
        (108.4, 'sfx-whoosh.wav', -12), (115.9, 'sfx-whoosh.wav', -10), (117.0, 'sfx-sino-igreja.wav', -14)]

def cap8(n):
    t = n
    full = win(t, 23.2, 33.6, .7, .7) + win(t, 42.0, 48.9, .7, .7) + win(t, 92.6, 100.6, .7, .7) + win(t, 100.5, 108.4, .7, .7)
    if full < 0.999:
        M = Map(t, CAM8)
        fin = ramp(t, 115.9, 117.0)
        M.terr(R_RE00, RUSC, 1 - fin, fill_a=0.82, ow=2.4)
        cau = ramp(t, 36.8, 38.0)
        M.terr(R_CAUC, lerpc((0.80, 0.36, 0.22), RUSC, cau), (1 - fin) * ramp(t, 33.0, 34.0), fill_a=0.8, ow=2.4)
        for rs, t0 in ((R_GEO8, 5.4), (R_FIN8, 8.1), (R_BESS, 12.2)):
            fl_ = math.exp(-max(t - t0, 0) * 1.5) if t >= t0 else 0
            M.terr(rs, lerpc(RUSC, (0.75, 0.9, 1.0), fl_), ramp(t, t0, t0 + .4) * (1 - fin), fill_a=0.85, ow=3)
        M.terr(R_CENT, RUSC, 1 - fin, fill_a=0.82, ow=2.4, clip=bclip(40, lerp(53, 33, ramp(t, 49.0, 51.6)), 95, 60))
        M.terr(R_OM, RUSC, (1 - fin), fill_a=0.82, ow=2.4, clip=rclip(133, 50, lerp(0, 320, ramp(t, 69.6, 71.8))))
        usa = ramp(t, 108.6, 109.8)
        M.terr(R_RA, lerpc(RUSC, USA, usa), 1.0, fill_a=0.82, ow=2.4)
        M.terr(R_E1914, RUSC, fin, fill_a=0.82, ow=2.4)
        if fin > 0: glow_outline(M, R_E1914, win(t, 116.0, 130, .6, .6) * (0.6 + 0.4 * math.sin(t * 5)), (.7, .9, 1), 6)
        M.terr(R_OT80, OTTO, win(t, 33.6, 42.0, .5, .5), fill_a=0.72)
        M.terr(R_RAJ, BRIT, win(t, 49.2, 61.6, .5, .6), fill_a=0.72)
        if t > 56: glow_outline(M, R_AFG, win(t, 56.6, 61.6, .4, .6) * (0.6 + 0.4 * math.sin(t * 6)), GOLD, 6)
        M.terr(R_QING80, QING, win(t, 61.6, 85.0, .5, .6), fill_a=0.72)
        M.tname('GEÓRGIA', 44.0, 42.6, 30, win(t, 5.5, 23.0, .4, .5)); M.tname('FINLÂNDIA', 26.5, 63.5, 34, win(t, 8.2, 23.0, .4, .5)); M.tname('BESSARÁBIA', 28.8, 46.3, 26, win(t, 12.3, 23.0, .4, .5))
        nap = win(t, 16.0, 23.0, .3, .6)
        curved_arrow(M.lc, M.fl(*PARIS), M.fl(36.6, 55.6), -0.1, ramp(t, 16.2, 18.4), 22, (0.30, 0.32, 0.42), nap)
        M.tname('CHECHENOS', 45.6, 43.6, 26, win(t, 33.8, 41.6, .4, .5), col=(1, .9, .75)); M.tname('DAGUESTANESES', 47.2, 42.2, 26, win(t, 34.2, 41.6, .4, .5), col=(1, .9, .75))
        M.tname('CIRCASSIANOS', 39.0, 44.4, 26, win(t, 34.6, 41.6, .4, .5), col=(1, .9, .75))
        curved_arrow(M.lc, M.fl(39.0, 44.0), M.fl(36.0, 41.4), 0.2, ramp(t, 38.4, 40.0), 16, OTTO, win(t, 38.2, 41.6, .3, .5))
        M.tname('ÍNDIA BRITÂNICA', 75.5, 28.0, 40, win(t, 49.4, 61.6, .5, .6)); M.tname('AFEGANISTÃO', 66.0, 33.6, 30, win(t, 56.6, 61.6, .4, .6))
        ga = win(t, 56.8, 61.6, .3, .6)
        curved_arrow(M.lc, M.fl(*TASHKENT), M.fl(67.4, 36.6), -0.15, ramp(t, 57.0, 58.4), 16, ACCENT, ga)
        curved_arrow(M.lc, M.fl(73.0, 31.0), M.fl(68.6, 34.0), 0.15, ramp(t, 57.4, 58.8), 16, BRIT, ga)
        amr = win(t, 61.9, 85.0, .5, .6)
        polyline(M.lc, M, AMUR, ramp(t, 62.2, 63.8), 8, (.55, .92, 1), amr)
        M.tname('RIO AMUR', 129.5, 51.4, 32, amr, col=(.8, .95, 1)); M.tname('CHINA', 122, 42.0, 44, win(t, 61.8, 85, .5, .6))
        M.tname('ESTADOS UNIDOS', 214, 63.5, 40, win(t, 109.0, 115.6, .5, .5))
        for nm, p, t0, side in (('TASHKENT', TASHKENT, 44.0, 'r'), ('BUKHARA', BUKHARA, 44.0, 'l'), ('KHIVA', KHIVA, 44.0, 'l'), ('SAMARCANDA', SAMARK, 44.0, 'r')):
            M.city(nm, *p, win(t, max(t0, 49.0), 61.4, .4, .5), 26, side=side)
        M.city('MOSCOU', *MOSCOW, win(t, 16.0, 23.0, .4, .5), 28, side='l')
        M.city('VLADIVOSTOK', *VLADIV, win(t, 77.8, 85.0, .4, .5), 30)
        M.ripple(*VLADIV, t, 77.8, 81.6, CYAN, 220)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        top(ui, t, 'VÁRIAS FRENTES AO MESMO TEMPO', 0.3, 5.2)
        X, Y = M.scr(44.0, 42.0); callout(ui, '1801', X, Y + 50, 30, win(t, 5.5, 23.0, .3, .5), 'c')
        X, Y = M.scr(26.5, 63.0); callout(ui, '1809', X, Y + 50, 30, win(t, 8.2, 23.0, .3, .5), 'c')
        X, Y = M.scr(28.8, 46.6); callout(ui, '1812', X - 60, Y + 40, 30, win(t, 12.3, 23.0, .3, .5), 'r')
        X, Y = M.scr(20, 52); callout(ui, '1812 · NAPOLEÃO INVADE A RÚSSIA', X, Y - 70, 30, win(t, 16.2, 23.0, .3, .5), 'c')
        top(ui, t, 'E PERDE QUASE TODO O EXÉRCITO NO INVERNO', 18.6, 23.0, 36)
        top(ui, t, 'O CÁUCASO: DÉCADAS DE RESISTÊNCIA', 33.6, 37.0)
        top(ui, t, 'DÉCADA DE 1860 · CIRCASSIANOS EXPULSOS', 37.0, 41.8, 36)
        top(ui, t, 'AS CIDADES DA ROTA DA SEDA', 49.0, 51.8)
        top(ui, t, 'OS BRITÂNICOS, NA ÍNDIA, ASSISTIAM PREOCUPADOS', 51.8, 56.2, 34)
        top(ui, t, '"O GRANDE JOGO"', 56.6, 61.6, 44)
        top(ui, t, 'LEMBRA DO AMUR? (1689)', 64.6, 67.0)
        top(ui, t, 'A CHINA, ENFRAQUECIDA PELAS GUERRAS DO ÓPIO', 67.2, 69.8, 36)
        top(ui, t, '1858 – 1860 · TUDO DE VOLTA E MAIS UM POUCO', 69.8, 77.6, 36)
        X, Y = M.scr(*VLADIV); miniature(ui, 'miniaturas/08-vladivostok-1860.png', X, Y + 10, t, 77.8, 84.6, 420, 'VLADIVOSTOK · 1860')
        top(ui, t, '"A SENHORA DO ORIENTE"', 81.3, 84.6, 44)
        badge_row(ui, t, [('clock', 'LONGE DEMAIS', 86.2), ('shield', 'DIFÍCIL DE DEFENDER', 88.0), ('coin', 'PELES ACABANDO', 89.8)], 92.6)
        top(ui, t, 'E O ALASCA?', 84.8, 86.0, 44)
        top(ui, t, '"DINHEIRO JOGADO FORA"?', 110.6, 115.4, 44)
        bignumber(ui, '≈ 22 MILHÕES DE KM²', 960, 160, win(t, 117.0, 129, .4, .5), '≈ 1/6 DE TODA A TERRA FIRME DO PLANETA')
        if t < 5.4: yr = 1800
        elif t < 8.1: yr = 1801
        elif t < 12.2: yr = 1809
        elif t < 33.6: yr = 1812
        elif t < 48.9: yr = 1864
        elif t < 61.9: yr = int(lerp(1865, 1873, ramp(t, 49.0, 52.0)))
        elif t < 69.6: yr = 1858
        elif t < 84.8: yr = 1860
        elif t < 108.4: yr = 1856
        elif t < 115.9: yr = 1867
        else: yr = 1914
        ruler(ui, yr, win(t, 0.3, 129, .5, .5)); note(ui, t, win(t, 0.3, 129, .6, .6))
        out = over(out, us) * VIG[..., None]
        out = snow(out, t, win(t, 18.4, 23.0, .8, .8) * 0.7, n=300, seed=3)
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/08-gunib-roubaud.jpg', t0=23.2, t1=33.6, z0=1.0, z1=1.16, c0=(.5, .5), c1=(.45, .58),
                                  title='A captura de Gunib', sub='Franz Roubaud · 1886 · domínio público', text='CÁUCASO · UMA CONQUISTA LONGA E SANGRENTA', text_pos=(OW / 2, 110)))
    out = full_image(out, t, dict(img='pinturas/08-portas-tamerlao-vereshchagin-1872.jpg', t0=42.0, t1=48.9, mode='contain', z0=1.0, z1=1.07,
                                  title='As portas de Tamerlão', sub='Vasily Vereshchagin · 1872 · domínio público', text='ÁSIA CENTRAL', text_pos=(1500, 120),
                                  extra=[('TASHKENT · BUKHARA · KHIVA · SAMARCANDA', 1500, 200, 28, 43.6, 48.7)]))
    out = full_image(out, t, dict(img='pinturas/00-mapa-alasca-antigo.jpg', t0=92.6, t1=100.6, mode='contain', z0=1.0, z1=1.07,
                                  title='Território do Alasca', sub='J. H. Colton · 1869 · domínio público', text='DEPOIS DA GUERRA DA CRIMEIA (1853 – 1856)', text_pos=(OW / 2, 70)))
    out = full_image(out, t, dict(img='pinturas/08-tratado-alasca-leutze-1867.jpg', t0=100.5, t1=108.4, z0=1.0, z1=1.14, c0=(.5, .5), c1=(.55, .45),
                                  title='A assinatura do tratado do Alasca', sub='Emanuel Leutze · 1867 · domínio público', text='1867 · VENDIDO POR US$ 7,2 MILHÕES', text_pos=(OW / 2, 110)))
    return finish(out, t, C8_PRE, C8_DUR, 'CAPÍTULO 8', ['O SÉCULO XIX', 'E A VENDA DO ALASCA'])

# =============================== CAPÍTULO 10 ===============================
S10, E10 = FR('10')
C10_PRE, C10_DUR = 2.6, 60.0
PIECES10 = [(nm, geo(1920, k).intersection(E1914), lo, la) for nm, k, lo, la in (('FINLÂNDIA', 'Finland', 26.5, 63.5), ('POLÔNIA', 'Poland', 20.5, 52.2), ('ESTÔNIA', 'Estonia', 25.8, 58.8),
                                                                               ('LETÔNIA', 'Latvia', 25.4, 56.9), ('LITUÂNIA', 'Lithuania', 23.8, 55.3))]
ROM10 = geo(1920, 'Romania').intersection(E1914)
USSR = E1914.difference(unary_union([g for _, g, _, _ in PIECES10] + [ROM10])).buffer(0)
R_USSR = rings(USSR); R_P10 = [(nm, rings(g), lo, la) for nm, g, lo, la in PIECES10]
CAM10 = make_camera([ck(-3, 92, 56, 168), ck(6.4, 92, 56, 168), ck(9.8, 92, 56, 168), ck(11.0, 36, 57, 52), ck(14.6, 36, 57, 52), ck(19.5, 95, 56, 172), ck(39.6, 95, 56, 172),
                     ck(62, 95, 56, 176)])
SFX10 = [(-2.6, 'sfx-whoosh.wav', -10), (0.2, 'sfx-tambores-cavalos.wav', -16), (6.4, 'sfx-whoosh.wav', -12), (6.6, 'sfx-pop.wav', -12), (10.2, 'sfx-papel-rasgando.wav', -10),
         (15.1, 'sfx-whoosh.wav', -12), (21.3, 'sfx-carimbo.wav', -10), (24.4, 'sfx-whoosh.wav', -12), (29.2, 'sfx-pop.wav', -14), (33.0, 'sfx-sino-igreja.wav', -16),
         (39.7, 'sfx-whoosh.wav', -12)]

def end_screen(out, t, t0):
    a = ramp(t, t0, t0 + 1.0)
    if a <= 0: return out
    out = out * (1 - 0.6 * a) + 0.6 * a * np.array([0.01, 0.03, 0.08])
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH); c = cairo.Context(s)
    text_at(c, 'OBRIGADO POR ASSISTIR', 960, 150, 60, a * ramp(t, t0 + .2, t0 + .9), SERIF, (1, 1, 1), spacing=.08, shadow=.8)
    c.set_source_rgba(*ACCENT, a); w = 260 * ramp(t, t0 + .4, t0 + 1.2); c.rectangle(960 - w, 182, 2 * w, 4); c.fill()
    callout(c, 'QUAL IMPÉRIO VOCÊ QUER VER NO MAPA? DEIXE NOS COMENTÁRIOS', 960, 250, 34, a * ramp(t, t0 + 1.0, t0 + 1.6), 'c')
    text_at(c, 'INSCREVA-SE', 960, 930, 46, a * ramp(t, t0 + 1.4, t0 + 2.0), SANS, ACCENT_HI, spacing=.3, shadow=.6)
    text_at(c, 'HISTÓRIAS NARRADAS', 960, 990, 34, a * ramp(t, t0 + 1.6, t0 + 2.2), SERIF, OFFW, spacing=.2, shadow=.6)
    col, al = arr(s, OW, OH); return out * (1 - al[..., None]) + col

def cap10(n):
    t = n
    full = win(t, -0.3, 6.4, .7, .7)
    if full < 0.999:
        M = Map(t, CAM10)
        tear = ramp(t, 10.2, 11.2); red = ramp(t, 15.2, 21.4); now = ramp(t, 24.3, 25.8)
        M.terr(R_USSR, RUSC, 1 - red, fill_a=0.82, ow=2.4)
        if red > 0:
            M.terr(R_USSR, REDS, 1 - now, fill_a=0.82, ow=2.4, clip=rclip(*MOSCOW, lerp(0, 3200, red)))
        for nm, rs, lo, la in R_P10:
            M.terr(rs, lerpc(RUSC, (0.86, 0.82, 0.70), tear), 1 - now, fill_a=0.8, ow=3.2)
            M.tname(nm, lo, la, 26, win(t, 10.4, 19.0, .4, .5))
        M.terr(R.R_RUS if hasattr(R, 'R_RUS') else rings(R.RUS), RUSC, now, fill_a=0.86, ow=2.6)
        if now > 0: glow_outline(M, R.R_RUS, win(t, 24.5, 39.6, .6, .6) * (0.6 + 0.4 * math.sin(t * 4)), (.75, .92, 1), 6)
        m13 = win(t, 29.2, 39.6, .5, .6)
        if m13 > 0:
            M.terr(R_M['1300'], GOLD, m13, fill_a=0.9, ow=3)
            M.ripple(*MOSCOW, t, 29.4, 39.0, GOLD, 260)
        M.tname('RÚSSIA', 95, 62, 90, win(t, 25.0, 39.6, .6, .6), sp=.3)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        framed_painting(ui, 'pinturas/10-nicolau-ii.jpg', 80, 230, 300, 420, win(t, 6.4, 10.0, .45, .45), 'NICOLAU II', '1868 – 1918', (1 - ease((t - 6.4) / .5)) * -60)
        top(ui, t, 'O ÚLTIMO CZAR É DERRUBADO', 6.6, 9.8)
        top(ui, t, 'FINLÂNDIA · POLÔNIA · PAÍSES BÁLTICOS: INDEPENDENTES', 10.3, 14.7, 34)
        top(ui, t, 'POUCOS ANOS DEPOIS, UMA BANDEIRA NOVA', 15.1, 21.0, 36)
        bignumber(ui, 'URSS', 960, 150, win(t, 21.3, 24.2, .4, .5), 'UNIÃO SOVIÉTICA · 1922')
        top(ui, t, 'DO BÁLTICO AO PACÍFICO', 24.4, 29.0)
        X, Y = M.scr(*MOSCOW); callout(ui, 'MOSCOU · c. 1300', X + 30, Y - 90, 32, win(t, 29.4, 39.6, .3, .5), 'l')
        top(ui, t, 'MAIS DE 500 ANOS DE EXPANSÃO', 29.2, 34.2)
        top(ui, t, 'A PARTIR DE UM PRINCIPADO QUE PAGAVA IMPOSTOS AOS MONGÓIS', 34.2, 39.6, 32)
        if t < 10.2: yr = 1917
        elif t < 15.1: yr = 1918
        else: yr = 1922
        ruler(ui, yr, win(t, 6.4, 24.3, .5, .5))
        note(ui, t, win(t, 6.4, 39.6, .6, .6), 'FRONTEIRAS APROXIMADAS' if t < 24 else 'RÚSSIA HOJE · FRONTEIRAS INTERNACIONALMENTE RECONHECIDAS')
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/10-revolucao-1917.jpg', t0=-0.3, t1=6.4, z0=1.0, z1=1.12, c0=(.5, .55), c1=(.5, .45),
                                  title='Sessão do Soviete de Petrogrado', sub='Fotografia · 1917 · domínio público', text='1917 · O IMPÉRIO DESMORONA', text_pos=(OW / 2, 110)))
    out = end_screen(out, t, 39.7)
    return finish(out, t, C10_PRE, C10_DUR, 'CAPÍTULO 10', ['DO IMPÉRIO', 'À RÚSSIA DE HOJE'])

CH = dict(CH1)
CH.update({'3': (cap3, C3_PRE, C3_DUR, SFX3), '5': (cap5, C5_PRE, C5_DUR, SFX5), '6': (cap6, C6_PRE, C6_DUR, SFX6),
           '7': (cap7, C7_PRE, C7_DUR, SFX7), '8': (cap8, C8_PRE, C8_DUR, SFX8), '10': (cap10, C10_PRE, C10_DUR, SFX10)})
def nframes(ch):
    f, pre, dur, _ = CH[ch]; return int(round((pre + dur) * FPS))
if __name__ == '__main__':
    ch = sys.argv[2]; fn, pre, dur, _ = CH[ch]
    if sys.argv[1] == 'still':
        from PIL import Image
        for ts in sys.argv[3:]:
            Image.fromarray(fn(float(ts))).save(f'{R.S}/build/c{ch}_{ts}.png')
    elif sys.argv[1] == 'n':
        print(nframes(ch))
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4]); out = sys.stdout.buffer
        for f in range(a, b): out.write(fn(f / FPS - pre).tobytes())
