"""Capítulos 1 e 2 — linha do tempo amarrada às frases da narração (tempo n = segundos de narração)."""
import math, sys, os
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(__file__))
from hn import *

SIL = '(domínio público)'
# ---------------- shared geometry ----------------
KR = rings(geo(1000, 'Kyivan Rus'))
P1200 = {k: rings(geo(1200, k)) for k in ('Principality of Novgorod', 'Principality of Vladimir-Suzdal', 'Other Rus Principalities', 'Principality of Kyiv')}
P1200_COL = {'Principality of Novgorod': (0.80, 0.77, 0.66), 'Principality of Vladimir-Suzdal': (0.90, 0.83, 0.68),
             'Other Rus Principalities': (0.76, 0.79, 0.72), 'Principality of Kyiv': (0.92, 0.87, 0.75)}
M1300 = R.MOSCOW1300
M1340 = Polygon([(35.6,55.4),(36.2,56.2),(37.4,56.7),(38.9,56.8),(39.6,56.2),(39.4,55.3),(38.6,54.9),(37.3,54.9),(36.2,55.1)])
M1389 = Polygon([(35.4,55.3),(36.0,56.3),(37.0,57.1),(38.6,57.6),(40.0,58.2),(42.5,58.6),(43.5,58.0),(42.6,57.0),(41.8,56.0),(40.6,55.4),(39.4,54.8),(38.2,54.4),(36.6,54.6)])
M1462 = Polygon([(35.2,55.0),(36.3,56.4),(37.0,57.2),(37.6,58.6),(38.5,60.2),(41.0,60.8),(44.5,60.5),(46.5,59.5),(45.0,57.8),(43.5,56.8),(42.0,55.8),(40.5,55.0),(39.4,54.3),(37.8,53.8),(35.8,54.2)])
M1505g = unary_union([M1462, geo(1500, 'Grand Duchy of Moscow'), geo(1492, 'Grand Duchy of Moscow')]).buffer(0.05).buffer(-0.05)
NOVG = M1505g.difference(M1462.buffer(0.02))
R_M = {k: rings(g) for k, g in (('1300', M1300), ('1340', M1340), ('1389', M1389), ('1462', M1462), ('1505', M1505g), ('nov', NOVG))}
KAZ = geo(1530, 'Kazan Khanate'); AST = geo(1530, 'Astrakhan Khanate'); CRI = geo(1492, 'Crimean Khanate'); SIBK = geo(1492, 'Khanate of Sibir')
GH = geo(1492, 'Golden Horde').difference(AST).difference(KAZ).difference(M1462)
KAZ = KAZ.difference(SIBK).difference(M1505g)
PIECES = [(rings(GH), (0.66, 0.13, 0.12), 'GRANDE HORDA', 44.5, 49.6), (rings(KAZ), (0.78, 0.30, 0.18), 'CANATO DE KAZAN', 50.5, 55.6),
          (rings(AST), (0.55, 0.10, 0.16), 'ASTRACÃ', 46.8, 46.1), (rings(CRI), (0.80, 0.36, 0.22), 'CRIMEIA', 34.5, 46.6),
          (rings(SIBK), (0.62, 0.22, 0.10), 'CANATO DA SIBÉRIA', 68.5, 57.4)]
OTT = rings(geo(1492, 'Ottoman Empire').intersection(box(18, 34, 46, 48.5)))

ROUTE = [(24.5, 59.7), (29.0, 60.0), (31.6, 60.4), (32.3, 60.0), (31.27, 58.52), (31.4, 57.0), (32.05, 54.78), (30.9, 52.6), (30.52, 50.45),
         (32.2, 48.6), (33.3, 47.4), (32.0, 46.6), (31.0, 45.0), (29.6, 42.6), (28.98, 41.01)]
def along(pts, u):
    L = [0]
    for p, q in zip(pts, pts[1:]): L.append(L[-1] + math.dist(p, q))
    d = u * L[-1]
    for i in range(1, len(pts)):
        if L[i] >= d:
            f = (d - L[i - 1]) / max(L[i] - L[i - 1], 1e-9); return lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)
    return pts[-1]

KIEV, NOVGOROD, MOSCOW, VLADIMIR, RYAZAN, SARAI, CONST = (30.52, 50.45), (31.27, 58.52), (37.62, 55.75), (40.4, 56.13), (39.7, 54.62), (47.2, 46.6), (28.98, 41.01)
TVER, ROSTOV = (35.9, 56.86), (39.4, 57.18)

# =============================== CAPÍTULO 1 ===============================
C1_PRE, C1_DUR = 3.0, 140.4
CAM1 = make_camera([ck(-3, 33, 53, 46), ck(1.0, 33, 52.5, 40), ck(6.6, 31.2, 51.6, 22), ck(12.6, 31.2, 51.4, 24), ck(17.5, 30.5, 48.6, 46),
                    ck(24.8, 30.6, 48.8, 46), ck(28.0, 33, 53, 36), ck(45.5, 33, 53, 34), ck(64.0, 34.5, 54, 34), ck(73.5, 35, 54.5, 30),
                    ck(82.4, 37.4, 55.6, 15), ck(84.4, 37.4, 55.6, 15), ck(89.0, 44, 52.5, 44), ck(100.0, 42, 53, 42), ck(103.5, 38, 52, 40),
                    ck(108.0, 40, 52, 42), ck(111.0, 48, 50.5, 54), ck(127.0, 47, 51, 50), ck(134.3, 44, 53, 40), ck(138.9, 37.6, 55.6, 15), ck(141, 37.6, 55.6, 14)])
SFX1 = [(-3.0, 'sfx-whoosh.wav', -10), (6.7, 'sfx-pop.wav', -14), (8.2, 'sfx-whoosh.wav', -16), (46.2, 'sfx-whoosh.wav', -12), (46.9, 'sfx-sino-igreja.wav', -16),
        (63.4, 'sfx-whoosh.wav', -12), (82.7, 'sfx-pop.wav', -12), (84.0, 'sfx-whoosh.wav', -10), (84.2, 'sfx-tambores-cavalos.wav', -6),
        (96.6, 'sfx-pop.wav', -14), (97.6, 'sfx-pop.wav', -14), (98.6, 'sfx-pop.wav', -14), (104.0, 'sfx-pop.wav', -12),
        (121.0, 'sfx-carimbo.wav', -10), (134.4, 'sfx-pop.wav', -14)]

def cap1(n):
    t = n
    full = win(t, 46.4, 63.6, 0.7, 0.7) + win(t, 84.3, 90.6, 0.7, 0.7)
    if full < 0.999:
        M = Map(t, CAM1)
        # Kievan Rus (neutral)
        kr = win(t, 25.6, 70.0, 1.0, 2.0)
        if kr > 0:
            M.terr(KR, NEUTRAL, kr, clip=M.wipe_clip(lerp(20, 50, ramp(t, 25.6, 28.0))), fill_a=0.72)
        frag = win(t, 68.6, 108.6, 1.4, 1.2)
        for k, rs in P1200.items():
            M.terr(rs, P1200_COL[k], frag, ow=2.6, fill_a=0.72)
        # Mongol arrows
        for i, (p0, p1, b) in enumerate((((57, 53.5), RYAZAN, 0.15), ((56.5, 57.0), VLADIMIR, -0.12), ((54, 50.5), (40.6, 52.8), 0.18))):
            curved_arrow(M.lc, M.fl(*p0), M.fl(*p1), b, ramp(t, 89.4 + i * .7, 92.6 + i * .7), 22, HORDE, win(t, 89.2, 101.0, .3, .8))
        curved_arrow(M.lc, M.fl(41, 49.2), M.fl(31.2, 50.3), -0.12, ramp(t, 102.0, 104.0), 22, HORDE, win(t, 101.8, 108.0, .3, .8))
        # Horde
        hz = ramp(t, 108.4, 109.4)
        if hz > 0:
            rad = lerp(0, 1600, ramp(t, 108.6, 111.6)); sx, sy = px(*SARAI)
            def clipc(c): c.arc(sx, sy, rad, 0, 2 * math.pi); c.clip()
            M.terr(R.R_HORDE, HORDE, hz, clip=clipc)
            pa = ramp(t, 113.4, 114.4)
            if pa > 0:
                M.mc.save(); path(M.mc, R.R_PRINC); M.mc.set_dash([12 * M.lw, 8 * M.lw]); M.mc.set_line_width(3.5 * M.lw); M.mc.set_source_rgba(1, .85, .8, .95 * pa); M.mc.stroke(); M.mc.restore()
        # modern Russia ghost outline at the start
        ga = win(t, 0.6, 6.4, 0.8, 0.8)
        if ga > 0:
            M.mc.save(); path(M.mc, R.R_RUS); M.mc.set_dash([12 * M.lw, 8 * M.lw]); M.mc.set_line_width(2.5 * M.lw); M.mc.set_source_rgba(1, 1, 1, .8 * ga); M.mc.stroke(); M.mc.restore()
            M.tname('RÚSSIA (HOJE)', 42, 55.5, 52, ga)
        # the river road
        ra = win(t, 8.0, 45.0, .4, 1.0)
        if ra > 0:
            stripe_route(M.lc, [M.fl(*p) for p in ROUTE], ramp(t, 8.2, 12.4), GOLD, (0.08, 0.06, 0.04), 24, 14, ra)
        # Kievan labels
        M.tname('RUS DE KIEV', 34.5, 55.2, 70, win(t, 33.9, 63.0, .6, .6))
        M.ripple(*KIEV, t, 6.6, 9.5)
        M.ripple(*RYAZAN, t, 96.4, 98.4, (1, .45, .35)); M.ripple(*VLADIMIR, t, 97.4, 99.4, (1, .45, .35)); M.ripple(*MOSCOW, t, 98.4, 100.4, (1, .45, .35)); M.ripple(*KIEV, t, 103.8, 106.4, (1, .45, .35))
        M.ripple(*MOSCOW, t, 134.4, 138.9, (0.6, .8, 1), 200)
        cities_a = win(t, 6.6, 141, .4, .5)
        M.city('KIEV', *KIEV, cities_a * (1 - win(t, 108.6, 127, .5, .5) * 0), 32, dead=ramp(t, 104.0, 104.6) * (1 - ramp(t, 126, 127)), side='l')
        M.city('NOVGOROD', *NOVGOROD, win(t, 13.0, 108.6, .4, .6), 30)
        M.city('CONSTANTINOPLA', *CONST, win(t, 17.6, 25.0, .4, .6), 30)
        M.city('VLADIMIR', *VLADIMIR, win(t, 69.6, 112.0, .4, .6), 28, dead=ramp(t, 97.6, 98.2))
        M.city('RIAZAN', *RYAZAN, win(t, 69.9, 112.0, .4, .6), 28, dead=ramp(t, 96.6, 97.2))
        M.city('MOSCOU', *MOSCOW, win(t, 82.7, 141, .3, .5), 34 if t < 84.4 else 28, dead=ramp(t, 98.6, 99.2) * (1 - ramp(t, 126, 127)), side='l')
        M.tname('HORDA DOURADA', 55, 50.0, 72, win(t, 109.6, 134.5, .5, .6))
        M.city('SARAI', *SARAI, win(t, 108.8, 134.5, .4, .6), 30)
        M.ripple(*SARAI, t, 119.0, 124.0)
        tr = win(t, 119.2, 126.6, .4, .8)
        if tr > 0:
            for i, c0 in enumerate((MOSCOW, VLADIMIR, (32.0, 56.0))):
                pts = [M.fl(*p) for p in (c0, (lerp(c0[0], SARAI[0], .5) + 1.5, lerp(c0[1], SARAI[1], .5)), SARAI)]
                stripe_route(M.lc, pts, ramp(t, 119.4 + i * .5, 122.0 + i * .5), GOLD, (0.08, 0.06, 0.04), 18, 10, tr)
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        # Kiev miniature
        X, Y = M.scr(*KIEV); miniature(ui, 'miniaturas/01-kiev-seculo-x.png', X - 40, Y - 20, t, 6.9, 13.0, 380, 'KIEV · SÉCULO X')
        callout(ui, 'ROTA DOS VARANGIANOS AOS GREGOS', OW / 2, 110, 40, win(t, 8.4, 24.6, .4, .5), 'c')
        # boats
        for k, (u0, u1) in enumerate(((13.4, 23.8), (16.0, 24.6))):
            if u0 <= t <= u1:
                lo, la = along(ROUTE, (t - u0) / (u1 - u0) * .98); X, Y = M.scr(lo, la); badge2(ui, 'boat', X, Y - 6, t, u0, u1, 30)
        X, Y = M.scr(33.6, 49.0); callout(ui, 'PELES · MEL · CERA · ESCRAVIZADOS', X + 30, Y, 28, win(t, 16.6, 24.6, .4, .5))
        callout(ui, 'DINASTIA RURIKIDA', OW / 2, 110, 40, win(t, 29.0, 37.2, .4, .5), 'c')
        callout(ui, 'RUSSOS · UCRANIANOS · BIELORRUSSOS', OW / 2, 110, 40, win(t, 40.8, 46.0, .4, .5), 'c')
        callout(ui, 'DEZENAS DE PRINCIPADOS RIVAIS', OW / 2, 110, 40, win(t, 69.4, 73.4, .4, .5), 'c')
        X, Y = M.scr(*MOSCOW); callout(ui, '1147 · PRIMEIRA MENÇÃO A MOSCOU', X + 40, Y - 80, 34, win(t, 82.8, 88.4, .3, .5))
        X, Y = M.scr(*RYAZAN); badge2(ui, 'fire', X + 40, Y - 40, t, 96.6, 108.0, 26)
        X, Y = M.scr(*VLADIMIR); badge2(ui, 'fire', X + 40, Y - 40, t, 97.6, 108.0, 26)
        X, Y = M.scr(*MOSCOW); badge2(ui, 'fire', X - 40, Y - 40, t, 98.6, 108.0, 26)
        X, Y = M.scr(*KIEV); badge2(ui, 'fire', X, Y - 50, t, 104.0, 108.6, 30); callout(ui, 'KIEV · 1240', X + 40, Y - 50, 30, win(t, 104.2, 108.6, .3, .5))
        callout(ui, 'EM 3 ANOS, QUASE TODA A RUS ARRASADA', OW / 2, 110, 40, win(t, 96.6, 101.4, .4, .5), 'c')
        X, Y = M.scr(37, 60.5); callout(ui, 'PRINCIPADOS RUSSOS · DEPENDENTES DA HORDA', X, Y, 28, win(t, 113.6, 127.0, .4, .5), 'c')
        X, Y = M.scr(*SARAI); badge2(ui, 'scroll', X, Y - 90, t, 120.8, 126.8, 34); callout(ui, 'CAPITAL: SARAI', X + 60, Y - 112, 30, win(t, 119.2, 126.8, .3, .5))
        callout(ui, 'LICENÇA DO KHAN PARA GOVERNAR', X + 60, Y - 66, 24, win(t, 121.4, 126.8, .3, .5))
        bignumber(ui, '≈ 240 ANOS', 960, 170, win(t, 127.3, 134.2, .4, .5), 'JUGO TÁRTARO-MONGOL · 1240 – 1480')
        X, Y = M.scr(*MOSCOW); badge2(ui, 'question', X, Y - 70, t, 134.6, 141, 34)
        # ruler
        if t < 25.5: yr = 862
        elif t < 64.5: yr = 988
        elif t < 73.6: yr = 1100
        elif t < 84.0: yr = 1147
        elif t < 101.7: yr = 1237
        elif t < 127.2: yr = 1240
        else: yr = int(lerp(1240, 1480, ramp(t, 127.6, 133.6)))
        ruler(ui, yr, win(t, 8.0, 141, .5, .5))
        text_at(ui, 'FRONTEIRAS APROXIMADAS', OW - 40, OH - 30, 16, win(t, 25.6, 141, .6, .6), SANS, OFFW, 'r', shadow=.7)
        out = over(out, us) * VIG[..., None]
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/01-batismo-kiev.jpg', t0=46.4, t1=63.6, mode='contain', z0=1.0, z1=1.07,
                                  title='O batismo do príncipe Vladimir', sub='Viktor Vasnetsov · c. 1890 · domínio público', text='988 · CRISTIANIZAÇÃO', text_pos=(1560, 120)))
    out = full_image(out, t, dict(img='reconstrucoes/01-cavaleiros-mongois-estepe.png', t0=84.3, t1=90.6, crop_bottom=0.1, z0=1.0, z1=1.14, c0=(.45, .5), c1=(.55, .45),
                                  ai=True, text='1237 · OS MONGÓIS CHEGAM', text_pos=(OW / 2, 110)))
    out = cloud_layer(out, t, -6.6, 1.6)
    out = title_card(out, t, -3.0, -0.3, 'CAPÍTULO 1', ['RUS DE KIEV', 'E A CHEGADA DOS MONGÓIS'])
    out = out * (1 - ramp(t, C1_DUR - 0.2, C1_DUR + 0.6) * 0)  # continuous into ch.2
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

# =============================== CAPÍTULO 2 ===============================
C2_PRE, C2_DUR = 2.6, 190.6
CAM2 = make_camera([ck(-3, 40, 53.5, 40), ck(9.2, 40, 53.5, 40), ck(25.0, 41, 53, 42), ck(30.0, 38.5, 55.4, 18), ck(53.0, 38.5, 55.6, 16),
                    ck(59.0, 38.8, 55.8, 20), ck(71.4, 38.4, 55.0, 14), ck(83.4, 38.4, 55.2, 15), ck(86.5, 50, 52, 52), ck(95.8, 50, 52, 52),
                    ck(100.6, 41, 57.5, 34), ck(111.5, 41, 57.5, 34), ck(115.0, 41, 57, 34), ck(119.0, 36.2, 54.6, 7.5), ck(140.0, 36.2, 54.55, 7.0),
                    ck(148.5, 37, 55, 14), ck(152.0, 28, 47.5, 46), ck(168.6, 27, 48.5, 46), ck(171.5, 24, 49.5, 50), ck(181.5, 24, 49.5, 50),
                    ck(186.5, 42, 57, 40), ck(192, 42, 57, 38)])
SFX2 = [(-2.6, 'sfx-whoosh.wav', -10), (9.3, 'sfx-whoosh.wav', -14), (16.4, 'sfx-tick.wav', -12), (25.5, 'sfx-tick.wav', -12), (27.7, 'sfx-tick.wav', -12),
        (36.0, 'sfx-sino-igreja.wav', -14), (53.4, 'sfx-pop.wav', -12), (59.7, 'sfx-whoosh.wav', -10), (60.0, 'sfx-canhao-polvora.wav', -14),
        (71.3, 'sfx-whoosh.wav', -12), (74.0, 'sfx-pop.wav', -14), (84.2, 'sfx-whoosh.wav', -14), (90.4, 'sfx-papel-rasgando.wav', -14),
        (96.2, 'sfx-pop.wav', -14), (101.4, 'sfx-pop.wav', -12), (115.6, 'sfx-whoosh.wav', -12), (126.3, 'sfx-whoosh.wav', -12),
        (126.5, 'sfx-vento-neve.flac', -12), (140.8, 'sfx-carimbo.wav', -10), (149.2, 'sfx-whoosh.wav', -12), (151.4, 'sfx-canhao-polvora.wav', -16),
        (158.6, 'sfx-pop.wav', -14), (167.7, 'sfx-pop.wav', -12), (173.2, 'sfx-papel-rasgando.wav', -12), (181.4, 'sfx-whoosh.wav', -12)]

UGRA = [(33.4, 54.75), (34.2, 54.62), (34.9, 54.72), (35.3, 54.68), (35.7, 54.6), (36.0, 54.53), (36.25, 54.47)]
OKA = [(35.6, 54.0), (36.0, 54.3), (36.25, 54.5), (36.45, 54.55), (37.2, 54.85), (38.0, 54.9)]
KULIKOVO = (38.67, 53.67)
ROME = (12.5, 41.9)

def cap2(n):
    t = n
    full = win(t, -3.5, 9.2, 0.0, 0.7) + win(t, 59.8, 71.2, 0.7, 0.7) + win(t, 126.3, 135.3, 0.7, 0.7) + win(t, 173.3, 181.4, 0.7, 0.7)
    if full < 0.999:
        M = Map(t, CAM2)
        # dependent principalities and the Horde (as left by ch.1)
        hz = 1 - ramp(t, 89.8, 91.4)
        M.terr(R.R_HORDE, HORDE, hz)
        if hz > 0:
            M.mc.save(); path(M.mc, R.R_PRINC); M.mc.set_dash([12 * M.lw, 8 * M.lw]); M.mc.set_line_width(3.5 * M.lw); M.mc.set_source_rgba(1, .85, .8, .95 * hz * (1 - ramp(t, 140, 141))); M.mc.stroke(); M.mc.restore()
        # Horde splits
        sp = ramp(t, 90.0, 91.6)
        for i, (rs, col, nm, lo, la) in enumerate(PIECES):
            a_ = sp * (1 - ramp(t, 148.5, 150.0) * (0 if nm == 'CRIMEIA' else 1))
            M.terr(rs, col, a_, ow=4.5)
            M.tname(nm, lo, la, 34 if len(nm) > 10 else 38, win(t, 90.6 + i * .5, 114.5, .4, .6))
        # Moscow stages
        st = [('1300', 9.0), ('1340', 30.2), ('1389', 57.8), ('1462', 92.6), ('1505', 104.0)]
        for k, (key, t0) in enumerate(st):
            a_ = ramp(t, t0, t0 + 1.0) * (1 - ramp(t, st[k + 1][1] + 0.6, st[k + 1][1] + 1.0) if k + 1 < len(st) else 1)
            if key == '1505' and t < 106.0:
                fl_ = 0.5 + 0.5 * math.sin((t - 101.0) * 7)
                M.terr(R_M['nov'], (0.95, 0.85, 0.5), win(t, 101.2, 106.0, .3, .3) * fl_, fill_a=0.7)
            M.terr(R_M[key], RUSC, a_, fill_a=0.84 * (1 - 0.62 * win(t, 116.0, 149.0, 1.5, 1.5)), ow=2.4)
        glow = win(t, 53.4, 58.4, .3, .5)
        if glow > 0:
            M.mc.save(); path(M.mc, R_M['1340']); M.mc.set_source_rgba(.6, .85, 1, glow * (0.5 + 0.5 * math.sin(t * 6))); M.mc.set_line_width(7 * M.lw); M.mc.stroke(); M.mc.restore()
        # tribute
        for i, c0 in enumerate((TVER, RYAZAN, VLADIMIR, ROSTOV, NOVGOROD)):
            curved_arrow(M.lc, M.fl(*c0), M.fl(*lerp_pt(c0, MOSCOW, .86)), 0.15, ramp(t, 16.5 + i * .35, 18.5 + i * .35), 10, GOLD, win(t, 16.4, 29.0, .3, .6))
        tr = win(t, 21.8, 29.6, .4, .8)
        if tr > 0:
            pts = [M.fl(*p) for p in (MOSCOW, (40.5, 53.5), (43.5, 50.5), (45.8, 48.4), SARAI)]
            stripe_route(M.lc, pts, ramp(t, 22.0, 24.6), GOLD, (0.08, 0.06, 0.04), 26, 12, tr)
        # Ugra
        ug = win(t, 116.5, 148.6, .8, .8)
        if ug > 0:
            for pts_, w_ in ((UGRA, 11),):
                M.lc.set_source_rgba(.55, .9, 1, ug); M.lc.set_line_width(w_)
                M.lc.move_to(*M.fl(*pts_[0])); [M.lc.line_to(*M.fl(*p)) for p in pts_[1:]]; M.lc.stroke()
            M.tname('RIO UGRA', 33.9, 54.52, 40, ug, col=(0.8, .95, 1))
        # Rome -> Constantinople -> Moscow
        ro = win(t, 168.8, 192, .5, .6)
        if ro > 0:
            curved_arrow(M.lc, M.fl(*ROME), M.fl(*CONST), -0.18, ramp(t, 169.0, 170.6), 16, GOLD, ro)
            curved_arrow(M.lc, M.fl(*CONST), M.fl(*MOSCOW), 0.15, ramp(t, 170.6, 172.4), 16, GOLD, ro)
        M.terr(OTT, OTTO, win(t, 151.4, 192, .8, .6), fill_a=0.8)
        M.ripple(*CONST, t, 151.4, 157.6, (.6, 1, .7))
        M.ripple(*KULIKOVO, t, 71.6, 76.0)
        M.ripple(*MOSCOW, t, 74.4, 78.2, (1, .45, .35))
        ca = win(t, 9.4, 192, .4, .5)
        M.city('MOSCOU', *MOSCOW, ca, 34 if (t < 59 or t > 181) else 28, side='l')
        M.city('TVER', *TVER, win(t, 13.0, 30.0, .4, .5), 26); M.city('RIAZAN', *RYAZAN, win(t, 13.0, 30.0, .4, .5), 26)
        M.city('VLADIMIR', *VLADIMIR, win(t, 13.0, 30.0, .4, .5), 26); M.city('ROSTOV', *ROSTOV, win(t, 13.0, 30.0, .4, .5), 26)
        M.city('NOVGOROD', *NOVGOROD, win(t, 13.0, 30.0, .4, .5), 28)
        M.city('SARAI', *SARAI, win(t, 9.4, 30.0, .4, .5), 28)
        M.city('KULIKOVO', *KULIKOVO, win(t, 71.4, 83.4, .4, .5), 30)
        M.city('CONSTANTINOPLA', *CONST, win(t, 151.0, 192, .4, .5), 30); M.city('ROMA', *ROME, win(t, 168.8, 192, .4, .5), 30)
        M.tname('IMPÉRIO OTOMANO', 31.5, 38.6, 40, win(t, 152.4, 192, .5, .5))
        M.oceans()
        out = M.compose()
        us, ui = ui_layer()
        X, Y = M.scr(*MOSCOW)
        frame_card(ui, 80, 300, 260, 360, 'I·K', 'IVAN I · KALITÁ', 'c. 1288 – 1340', win(t, 9.4, 16.2, .45, .45), (1 - ease((t - 9.4) / .5)) * -60)
        callout(ui, 'MOSCOU · A COBRADORA OFICIAL DA HORDA', OW / 2, 110, 38, win(t, 21.7, 25.4, .4, .5), 'c')
        Xs, Ys = M.scr(*SARAI); badge2(ui, 'coin', Xs, Ys - 60, t, 25.4, 29.6, 34)
        badge2(ui, 'coin', X - 70, Y - 50, t, 27.7, 35.6, 34)
        callout(ui, 'TERRAS · ALIADOS · CASAMENTOS', OW / 2, 110, 38, win(t, 29.6, 35.6, .4, .5), 'c')
        badge2(ui, 'cross', X + 70, Y - 50, t, 36.0, 53.0, 34)
        callout(ui, '1325 · O LÍDER DA IGREJA RUSSA SE MUDA PARA MOSCOU', OW / 2, 110, 34, win(t, 36.2, 41.0, .4, .5), 'c')
        badge2(ui, 'coin', X - 70, Y - 50, t, 42.0, 53.0, 34)
        callout(ui, 'DINHEIRO + PRESTÍGIO RELIGIOSO', OW / 2, 110, 38, win(t, 42.2, 53.0, .4, .5), 'c')
        callout(ui, 'AZUL = MOSCOU', X + 50, Y + 70, 34, win(t, 53.4, 59.4, .3, .5))
        Xk, Yk = M.scr(*KULIKOVO); badge2(ui, 'swords', Xk, Yk - 60, t, 71.5, 83.4, 34); callout(ui, '1380 · VITÓRIA EM KULIKOVO', Xk + 44, Yk - 60, 30, win(t, 71.8, 76.0, .3, .5))
        badge2(ui, 'fire', X - 60, Y - 60, t, 74.4, 79.0, 30); callout(ui, '1382 · MOSCOU INCENDIADA', X - 100, Y - 60, 30, win(t, 74.6, 79.0, .3, .5), 'r')
        callout(ui, 'MOSCOU LIDERA OS RUSSOS CONTRA A HORDA', OW / 2, 110, 36, win(t, 79.2, 83.6, .4, .5), 'c')
        callout(ui, 'SUCESSÃO · PESTE · REBELIÕES', OW / 2, 110, 36, win(t, 86.6, 90.2, .4, .5), 'c')
        framed_painting(ui, 'pinturas/02-ivan-iii-retrato.jpg', 80, 260, 300, 420, win(t, 96.2, 101.6, .45, .45), 'IVAN III · O GRANDE', '1440 – 1505', (1 - ease((t - 96.2) / .5)) * -60)
        Xn, Yn = M.scr(*NOVGOROD); miniature(ui, 'miniaturas/02-novgorod-santa-sofia.png', Xn, Yn + 10, t, 101.4, 110.0, 360, 'NOVGOROD · 1478')
        Xu, Yu = M.scr(35.6, 54.8); Xh, Yh = M.scr(35.5, 54.38)
        ua = win(t, 121.4, 148.6, .5, .6)
        badge2(ui, 'shield', Xu, Yu - 40, t, 121.6, 148.6, 38, ring=(.55, .75, 1)); callout(ui, 'MOSCOU', Xu + 48, Yu - 40, 28, ua)
        hx = Xh - 260 * ramp(t, 136.0, 140.0); hy = Yh + 160 * ramp(t, 136.0, 140.0)
        badge2(ui, 'flag', hx, hy - 40, t, 121.4, 141.2, 38, ring=(1, .55, .5)); callout(ui, 'GRANDE HORDA', hx - 48, hy - 40, 28, win(t, 121.6, 141.2, .5, .6), 'r')
        callout(ui, '1480 · FIM DO JUGO MONGOL', OW / 2, 110, 40, win(t, 141.0, 145.0, .4, .5), 'c')
        callout(ui, '"A GRANDE PARADA NO UGRA"', OW / 2, 110, 40, win(t, 145.2, 148.8, .4, .5), 'c')
        Xc, Yc = M.scr(*CONST); callout(ui, '1453 · QUEDA DE CONSTANTINOPLA', Xc + 40, Yc - 70, 32, win(t, 151.6, 158.4, .3, .5))
        framed_painting(ui, 'pinturas/02-ivan-iii-sofia.png', OW - 400, 200, 320, 540, win(t, 158.6, 168.4, .45, .45), 'IVAN III E SOFIA', 'CASAMENTO · 1472', (1 - ease((t - 158.6) / .5)) * 60)
        badge2(ui, 'eagle', X, Y - 70, t, 167.7, 192, 40, ring=(1, .85, .4))
        callout(ui, 'A ÁGUIA DE DUAS CABEÇAS', X + 50, Y - 70, 30, win(t, 167.9, 172.0, .3, .5))
        Xr, Yr = M.scr(*ROME); callout(ui, '1ª ROMA', Xr, Yr - 60, 30, win(t, 169.0, 173.4, .3, .4), 'c')
        callout(ui, '2ª ROMA', Xc, Yc + 70, 30, win(t, 170.4, 173.4, .3, .4), 'c')
        callout(ui, '3ª ROMA', X, Y + 70, 30, win(t, 172.2, 173.4, .3, .4) + win(t, 181.6, 192, .3, .5), 'c')
        callout(ui, 'DE PRINCIPADO A HERDEIRA DE UM IMPÉRIO', OW / 2, 110, 36, win(t, 182.0, 192, .4, .5), 'c')
        if t < 59.5: yr = 1325
        elif t < 74.2: yr = 1380
        elif t < 84.0: yr = 1382
        elif t < 96.0: yr = 1440
        elif t < 115.4: yr = int(lerp(1462, 1478, ramp(t, 96.6, 101.4)))
        elif t < 150.8: yr = 1480
        elif t < 158.4: yr = 1453
        elif t < 168.6: yr = 1472
        else: yr = 1505
        ruler(ui, yr, win(t, 9.4, 192, .5, .5))
        text_at(ui, 'FRONTEIRAS APROXIMADAS', OW - 40, OH - 30, 16, win(t, 9.4, 192, .6, .6), SANS, OFFW, 'r', shadow=.7)
        out = over(out, us) * VIG[..., None]
        out = snow(out, t, win(t, 129.6, 141.0, 1.0, 1.0) * 0.9)
    else:
        out = np.zeros((OH, OW, 3), np.float32)
    out = full_image(out, t, dict(img='pinturas/02-kremlin-kalita-vasnetsov.jpg', t0=-3.4, t1=9.2, z0=1.0, z1=1.16, c0=(.5, .55), c1=(.42, .5),
                                  title='O Kremlin de Moscou no tempo de Ivan Kalitá', sub='Apollinary Vasnetsov · 1921 · domínio público'))
    out = full_image(out, t, dict(img='pinturas/02-kulikovo-yvon-1850.jpg', t0=59.8, t1=71.2, mode='contain', z0=1.0, z1=1.06,
                                  title='Batalha de Kulikovo', sub='Adolphe Yvon · 1850 · domínio público', text='1380 · KULIKOVO', text_pos=(1560, 120)))
    out = full_image(out, t, dict(img='reconstrucoes/02-rio-ugra-1480.png', t0=126.3, t1=135.3, crop_bottom=0.1, z0=1.04, z1=1.16, c0=(.4, .5), c1=(.6, .5),
                                  ai=True, text='RIO UGRA · OUTONO DE 1480', text_pos=(OW / 2, 110)))
    out = snow(out, t, win(t, 126.6, 135.0, .8, .8) * 0.7, n=260, seed=9)
    out = quote_card(out, t, 173.3, 181.4, ['DUAS ROMAS CAÍRAM,', 'A TERCEIRA ESTÁ DE PÉ,', 'E UMA QUARTA NÃO HAVERÁ.'], 'MONGE FILOTEU · c. 1520')
    out = title_card(out, t, -2.6, -0.2, 'CAPÍTULO 2', ['MOSCOU: DE COBRADORA', 'A "TERCEIRA ROMA"'])
    out = out * (1 - ramp(t, C2_DUR - 1.0, C2_DUR + 0.4))
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

def lerp_pt(a, b, u): return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))

CH = {'1': (cap1, C1_PRE, C1_DUR, SFX1), '2': (cap2, C2_PRE, C2_DUR, SFX2)}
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
