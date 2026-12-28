"""The sets: a Brazilian public school bathroom, the corridor outside, the school from the street."""
import math
import os
import random

import bpy
import kit
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from kit import (CHROME, N, TEX, area, box, emit, empty, glass_mirror, lathe, mesh, paint, plain, point, tiles, tube, wet_floor)

ANTON = "/home/user/kaomei/stickman-video-director/skills/directing-stickman-videos/assets/fonts/Anton.ttf"
W, L, HT = 3.4, 6.2, 2.85
SX = 2.2                       # the line of the stall doors
SY = (2.45, 3.68, 4.91, 6.14)  # the partitions
DOOR_W, DOOR_Z0, DOOR_Z1 = 0.74, 0.21, 2.02


# ============================================================================ pictures
def scrawl(d, x, y, text, size, col, seed, w=3, jitter=1.6):
    """Handwriting with a key: every letter a few shaky strokes."""
    from PIL import ImageFont
    r = random.Random(seed)
    f = ImageFont.truetype(ANTON, size)
    for ch in text:
        lw = f.getlength(ch) if ch != " " else size * 0.35
        for _ in range(3):
            d.text((x + r.gauss(0, jitter), y + r.gauss(0, jitter)), ch, font=ImageFont.truetype(ANTON, int(size * r.uniform(0.94, 1.06))),
                   fill=None, stroke_width=1, stroke_fill=col) if False else None
        strokes(d, ch, x, y + r.uniform(-3, 3), lw * 1.0, size, col, r, w)
        x += lw + size * 0.16


GLY = {  # letters as polylines in a unit box (x right, y down)
    "A": [[(0, 1), (.5, 0), (1, 1)], [(.2, .62), (.8, .62)]], "B": [[(0, 1), (0, 0), (.8, .15), (.75, .42), (0, .5)], [(0, .5), (1, .62), (.9, .95), (0, 1)]],
    "C": [[(1, .1), (.3, 0), (0, .5), (.3, 1), (1, .9)]], "D": [[(0, 0), (0, 1), (.7, .9), (1, .5), (.7, .1), (0, 0)]], "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.8, .5)]],
    "F": [[(1, 0), (0, 0), (0, 1)], [(0, .5), (.8, .5)]], "G": [[(1, .1), (.3, 0), (0, .5), (.3, 1), (1, .9), (1, .55), (.6, .55)]], "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]],
    "I": [[(.5, 0), (.5, 1)]], "J": [[(1, 0), (1, .8), (.5, 1), (0, .8)]], "L": [[(0, 0), (0, 1), (.9, 1)]], "M": [[(0, 1), (0, 0), (.5, .6), (1, 0), (1, 1)]], "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "O": [[(.5, 0), (0, .5), (.5, 1), (1, .5), (.5, 0)]], "P": [[(0, 1), (0, 0), (1, .2), (.9, .5), (0, .55)]], "Q": [[(.5, 0), (0, .5), (.5, 1), (1, .5), (.5, 0)], [(.6, .7), (1, 1.1)]],
    "R": [[(0, 1), (0, 0), (1, .2), (.9, .5), (0, .55), (1, 1)]], "S": [[(1, .1), (.2, 0), (0, .3), (1, .65), (.8, 1), (0, .9)]], "T": [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    "U": [[(0, 0), (.1, .9), (.5, 1), (.9, .9), (1, 0)]], "V": [[(0, 0), (.5, 1), (1, 0)]], "X": [[(0, 0), (1, 1)], [(1, 0), (0, 1)]], "Z": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "3": [[(0, .05), (.9, .1), (.4, .45), (1, .75), (.5, 1), (0, .92)]], "~": [[(0, .5), (.3, .2), (.7, .7), (1, .4)]], "+": [[(.5, .1), (.5, .9)], [(.1, .5), (.9, .5)]],
    "|": [[(.5, 0), (.45, 1)]]}


def strokes(d, ch, x, y, w, h, col, r, lw):
    for pl in GLY.get(ch, []):
        for rep in range(2):
            pts = [(x + px * w + r.gauss(0, h * 0.028), y + py * h + r.gauss(0, h * 0.028)) for px, py in pl]
            d.line(pts, fill=col, width=max(1, lw - rep), joint="curve")


def graffiti(k):
    """What three decades of pupils scratched into a stall door."""
    path = os.path.join(TEX, "door%d.png" % k)
    im = Image.new("RGBA", (740, 1800), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pale, ink, red = (196, 200, 190, 255), (18, 20, 26, 235), (120, 22, 18, 240)
    if k == 0:
        scrawl(d, 90, 300, "JU + RAFA", 74, pale, 1, 5)
        scrawl(d, 330, 700, "3 B", 90, ink, 2, 7)
        scrawl(d, 110, 1050, "PROVA CANCELADA", 44, pale, 3, 4)
    elif k == 1:
        scrawl(d, 120, 420, "TURMA 96", 86, ink, 5, 7)
        scrawl(d, 200, 860, "BIA", 100, pale, 6, 5)
        scrawl(d, 90, 1200, "NAO TEM PAPEL", 50, pale, 7, 4)
    else:
        scrawl(d, 95, 330, "NAO CHAMA", 112, pale, 8, 5, 2.5)
        scrawl(d, 97, 332, "NAO CHAMA", 112, pale, 28, 3, 2.5)
        for i in range(3):
            scrawl(d, 190 + i * 120, 560, "X", 90, red, 10 + i, 7)
            scrawl(d, 192 + i * 120, 562, "X", 88, red, 30 + i, 5)
        scrawl(d, 130, 1010, "ELA OUVE", 78, ink, 12, 7)
        r = random.Random(4)
        for i in range(4):                       # four long marks, close together, from the inside of a hand
            x = 420 + i * 34
            d.line([(x + r.gauss(0, 3) + j * 1.6, 1200 + j * 14) for j in range(int(r.uniform(16, 24)))], fill=pale, width=4)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(path)
    return path


def text_png(name, text, size, col, bg, wh, sub=None, font=ANTON):
    path = os.path.join(TEX, name + ".png")
    im = Image.new("RGBA", wh, bg)
    d = ImageDraw.Draw(im)
    d.text((wh[0] / 2, wh[1] / 2 - (size * 0.35 if sub else 0)), text, font=ImageFont.truetype(font, size), fill=col, anchor="mm")
    if sub:
        d.text((wh[0] / 2, wh[1] / 2 + size * 0.55), sub, font=ImageFont.truetype(font, int(size * 0.42)), fill=col, anchor="mm")
    im.save(path)
    return path


def picture(name, path, rough=0.4, emission=0.0, metal=0.0):
    g = N(name)
    im = bpy.data.images.load(path)
    t = g.node("TexImage", {}, image=im, extension="EXTEND")
    b = g.bsdf(t.outputs[0], rough, metal)
    if emission:
        g.set(b.inputs["Emission Color"], t.outputs[0])
        b.inputs["Emission Strength"].default_value = emission
    return g.m


def quad(name, pts, mat):
    return mesh(name, pts, [(0, 1, 2, 3)], mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ============================================================================ lamps
class Tube:
    """A fluorescent fixture: two tubes, a sheet metal tray, and the light they give. set(k) dims everything together."""

    def __init__(self, x, y, z, length=1.2, along="y", power=26, col=(0.86, 1.0, 0.93), tray=True, strength=9.0):
        self.m = emit("tube", col, strength)
        self.e = [n for n in self.m.node_tree.nodes if n.type == "EMISSION"][0]
        self.s0, self.p0 = strength, power
        a = Vector((0, 1, 0)) if along == "y" else Vector((1, 0, 0))
        side = Vector((1, 0, 0)) if along == "y" else Vector((0, 1, 0))
        c = Vector((x, y, z))
        self.t = []
        for s in (-0.055, 0.055):
            p = c + side * s
            self.t.append(tube("t", [p - a * length / 2, p + a * length / 2], 0.013, self.m, res=4))
        if tray:
            w = plain("tray", (0.55, 0.56, 0.54), 0.45, 0.0, noise=0.2)
            h = side * 0.11 + a * (length / 2 + 0.04)
            box("tray", c - h + Vector((0, 0, 0.03)), c + h + Vector((0, 0, 0.075)), w, 0.004)
            for e in (-1, 1):
                q = c + a * (length / 2 + 0.012) * e
                h2 = side * 0.09 + a * 0.012
                box("cap", q - h2 - Vector((0, 0, 0.02)), q + h2 + Vector((0, 0, 0.03)), w)
        self.l = area("fl", c - Vector((0, 0, 0.03)), (0, 0, 0), (0.12, length) if along == "y" else (length, 0.12), power, col)

    def group(self, name):
        self.l.lightgroup = name
        for t in self.t:
            t.lightgroup = name
        return self

    def set(self, k):
        self.e.inputs[1].default_value = max(0.012, self.s0 * k)
        self.l.data.energy = self.p0 * k


# ============================================================================ the bathroom
def toilet(x, y, mat, seat, water):
    """Bowl facing -x (towards the door)."""
    p = empty("wc", (x, y, 0))
    prof = [(0.13, 0.0), (0.125, 0.04), (0.10, 0.12), (0.105, 0.20), (0.16, 0.30), (0.195, 0.37), (0.20, 0.40), (0.192, 0.41), (0.165, 0.402),
            (0.150, 0.36), (0.12, 0.28), (0.07, 0.22), (0.0, 0.205)]
    lathe("bowl", prof, mat, 48, p, sx=1.28, sy=0.95)
    lathe("ring", [(0.205, 0.408), (0.208, 0.420), (0.200, 0.430), (0.150, 0.430), (0.143, 0.422), (0.146, 0.410)], seat, 48, p, sx=1.26, sy=0.95)
    w = lathe("water", [(0.0, 0.262), (0.05, 0.262), (0.108, 0.262)], water, 40, p, sx=1.28, sy=0.95)
    box("back", (0.17, -0.10, 0.0), (0.33, 0.10, 0.385), mat, 0.03, p)
    return p, w


def basin(x, y, z, mat, chrome):
    lathe("basin", [(0.205, z + 0.012), (0.212, z + 0.016), (0.208, z + 0.004), (0.19, z - 0.02), (0.165, z - 0.09), (0.09, z - 0.135), (0.022, z - 0.145), (0.02, z - 0.16)],
          mat, 56, sx=1.12, sy=0.80).location = (x, y, 0)
    lathe("drain", [(0.0, z - 0.141), (0.022, z - 0.140), (0.026, z - 0.143)], chrome, 24).location = (x, y, 0)


def tap(x, y, z, chrome):
    """The push tap of every school: a short fat body, a beak, a button."""
    e = empty("tap", (x, y, z))
    lathe("body", [(0.028, 0), (0.028, 0.006), (0.021, 0.012), (0.019, 0.05), (0.021, 0.085), (0.019, 0.095)], chrome, 32, e)
    lathe("btn", [(0.0165, 0.095), (0.0175, 0.10), (0.0175, 0.118), (0.013, 0.124), (0, 0.125)], chrome, 32, e)
    tube("beak", [(0, 0.0, 0.068), (0, 0.05, 0.078), (0, 0.095, 0.074), (0, 0.112, 0.052)], 0.0115, chrome, e)
    lathe("aer", [(0.0125, 0.0), (0.0128, 0.012), (0.0115, 0.014)], chrome, 24, e).location = (0, 0.1135, 0.040)
    return Vector((x, y + 0.1135, z + 0.038))


def reflect():
    """Everything in the scene once more on the other side of y = 0: a mirror whose reflection can lie."""
    R = empty("reflection")
    R.scale = (1, -1, 1)
    src = [o for o in bpy.context.scene.objects if o is not R and not o.name.startswith(("sheet", "mirror"))]
    new = {}
    for o in src:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        new[o] = c
    for o, c in new.items():
        c.parent = new[o.parent] if o.parent in new else R
        c.matrix_parent_inverse = o.matrix_parent_inverse
        for m in c.modifiers:
            if m.type == "BOOLEAN" and m.object in new:
                m.object = new[m.object]
    return {o.name: c for o, c in new.items()}


def bathroom(wet=0.5, puddles=None, mirror=True):
    S = {}
    band = (1.52, 1.68, (0.10, 0.26, 0.30))
    wx = tiles("wall_x", "yz0", band=band)
    wy = tiles("wall_y", "xz0", band=band)
    up = plain("upper", (0.47, 0.50, 0.44), 0.7, noise=0.25, scale=2.0, bump=0.15)
    ceil = plain("ceil", (0.52, 0.52, 0.48), 0.8, noise=0.35, scale=1.4, bump=0.1)
    fl = wet_floor("floor", wet=wet, center=puddles)
    box("fl", (0, 0, -0.1), (W, L, 0), fl)
    box("ce", (0, 0, HT), (W, L, HT + 0.1), ceil)
    T = 2.1                                    # tiles up to here
    box("wL", (-0.1, 0, 0), (0, L, T), wx)
    box("wLu", (-0.1, 0, T), (-0.004, L, HT), up)
    box("wR", (W, 0, 0), (W + 0.1, L, T), wx)
    box("wRu", (W + 0.004, 0, T), (W + 0.1, L, HT), up)
    if mirror == "hole":                       # a single sheet with an opening: the room goes on behind it, reversed
        for (x0, x1, z0, z1, m) in ((0, W, 0, 1.04, wy), (0, W, 2.02, T, wy), (0, 0.30, 1.04, 2.02, wy), (W - 0.30, W, 1.04, 2.02, wy), (0, W, T, HT, up)):
            mesh("sheet", [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], [(0, 1, 2, 3)], m)
    else:
        box("wM", (0, -0.1, 0), (W, 0, T), wy)
        box("wMu", (0, -0.1, T), (W, -0.004, HT), up)
    # the far wall, with a louvred window
    wx0, wx1, wz0, wz1 = 0.62, 1.58, 1.80, 2.45
    for a, b, m in (((0, L, 0), (W, L + 0.12, wz0), wy), ((0, L, wz0), (wx0, L + 0.12, T), wy), ((wx1, L, wz0), (W, L + 0.12, T), wy),
                    ((0, L + 0.004, T), (wx0, L + 0.12, HT), up), ((wx1, L + 0.004, T), (W, L + 0.12, HT), up), ((wx0, L + 0.004, wz1), (wx1, L + 0.12, HT), up)):
        box("far", a, b, m)
    iron = plain("iron", (0.16, 0.18, 0.18), 0.5, 0.6, noise=0.3)
    for x in (wx0, (wx0 + wx1) / 2, wx1 - 0.02):
        box("fr", (x, L + 0.03, wz0), (x + 0.02, L + 0.07, wz1), iron)
    gl = N("frost")
    gb = gl.node("BsdfPrincipled", {"Base Color": (0.55, 0.66, 0.72), "Roughness": 0.35, "Transmission Weight": 0.85, "IOR": 1.2})
    gl.t.links.new(gb.outputs[0], gl.out.inputs[0])
    for i in range(6):
        z = wz0 + 0.055 + i * 0.105
        s = box("slat", (wx0 + 0.02, -0.05, -0.003), (wx1 - 0.02, 0.05, 0.003), gl.m)
        s.location = ((wx0 + wx1) / 2, L + 0.05, z)
        s.rotation_euler = (math.radians(-38), 0, 0)
    S["moon"] = area("moon", (0.7, L + 0.9, 2.9), (math.radians(-62), 0, math.radians(-8)), (0.9, 0.9), 55, (0.42, 0.62, 1.0))
    sky = box("sky", (wx0 - 0.6, L + 1.4, wz0 - 1), (wx1 + 0.6, L + 1.42, wz1 + 1), emit("sky", (0.10, 0.20, 0.42), 0.55))
    S["sky"] = sky
    # stalls
    part = tiles("part", "xz0", band=None, dirt=0.7)
    cap = plain("cap", (0.30, 0.31, 0.30), 0.35, noise=0.3, scale=10)
    for y in SY[:3]:
        box("part", (SX, y - 0.05, 0), (W, y + 0.05, 2.02), part, 0.004)
        box("capst", (SX - 0.012, y - 0.06, 2.02), (W, y + 0.06, 2.05), cap, 0.004)
    frame = paint("frame", (0.10, 0.23, 0.24), 0.4, 0.9)
    S["doors"], S["locks"], S["wc"], S["water"] = [], [], [], []
    china = plain("china", (0.70, 0.70, 0.66), 0.12, noise=0.12, scale=5)
    seat = plain("seat", (0.62, 0.61, 0.56), 0.3, noise=0.1)
    wat = plain("wat", (0.03, 0.045, 0.045), 0.02)
    chrome = CHROME()
    S["chrome"] = chrome
    for k in range(3):
        y0, y1 = SY[k] + 0.05, SY[k + 1] - (0.05 if k < 2 else 0.0)
        mid = (y0 + y1) / 2
        a, b = mid - DOOR_W / 2, mid + DOOR_W / 2
        box("jamb", (SX, y0, 0), (SX + 0.05, a - 0.004, 2.05), frame, 0.004)
        box("jamb", (SX, b + 0.004, 0), (SX + 0.05, y1, 2.05), frame, 0.004)
        box("head", (SX, a - 0.004, 2.035), (SX + 0.05, b + 0.004, 2.09), frame, 0.004)
        hinge = empty("hinge%d" % k, (SX + 0.02, b, 0))          # hinged on the far side: it opens towards the mirror
        dm = paint("door%d" % k, (0.075, 0.25, 0.27), 0.34, 1.0, image=graffiti(k), img_order="yz0",
                   img_map=((0.5, 0.5, 0), (-1 / DOOR_W, 1 / (DOOR_Z1 - DOOR_Z0), 1)))
        leaf = box("leaf", (-0.02, -DOOR_W, DOOR_Z0), (0.015, 0, DOOR_Z1), dm, 0.004, hinge)
        for z in (0.45, 1.75):
            lathe("hg", [(0.009, 0), (0.009, 0.09)], chrome, 12, hinge, cap=True).location = (-0.024, 0.0, z)
        # latch: a round plate, a little window that says who is in, and the slot that turns with the bolt
        lk = empty("lock%d" % k, (-0.0205, -DOOR_W + 0.075, 1.02), hinge)
        base = lathe("disc", [(0.0, 0.002), (0.033, 0.002), (0.0335, 0.0)], plain("lockin", (0.02, 0.02, 0.02), 0.5), 48, lk)
        base.rotation_euler = (0, -math.pi / 2, 0)
        n_, wy, wz0, wz1 = 40, 0.0096, 0.010, 0.0215            # front plate with a window cut in it: grid minus a rectangle
        vs, fs = [], []
        ys = sorted(set([-0.036 + 0.072 * i / n_ for i in range(n_ + 1)] + [-wy, wy]))
        zs = sorted(set([-0.036 + 0.072 * i / n_ for i in range(n_ + 1)] + [wz0, wz1]))
        idx = {}
        def vid(y, z):
            r_ = math.hypot(y, z)
            if r_ > 0.036:
                y, z = y * 0.036 / r_, z * 0.036 / r_
            k_ = (round(y, 6), round(z, 6))
            if k_ not in idx:
                idx[k_] = len(vs)
                vs.append((-0.0045 - 0.0022 * math.sqrt(max(0, 1 - (math.hypot(y, z) / 0.0361) ** 2)), y, z))
            return idx[k_]
        for i in range(len(ys) - 1):
            for j in range(len(zs) - 1):
                cy, cz = (ys[i] + ys[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if math.hypot(cy, cz) > 0.0365 or (abs(cy) < wy and wz0 < cz < wz1):
                    continue
                q = [vid(ys[i], zs[j]), vid(ys[i + 1], zs[j]), vid(ys[i + 1], zs[j + 1]), vid(ys[i], zs[j + 1])]
                q = [c_ for m_, c_ in enumerate(q) if c_ != q[m_ - 1]]
                if len(q) > 2:
                    fs.append(q)
        fp = mesh("face", vs, fs, chrome, True, parent=lk)
        rg = lathe("rim", [(0.0335, 0.0), (0.0385, 0.001), (0.0395, 0.005), (0.0380, 0.0082), (0.0350, 0.0088), (0.0325, 0.0072), (0.0322, 0.0040)], chrome, 72, lk)
        rg.rotation_euler = (0, -math.pi / 2, 0)
        so = fp.modifiers.new("so", "SOLIDIFY")
        so.thickness, so.offset = 0.0015, 0
        sl = empty("slide", (0, 0, 0), lk)
        box("red", (-0.0032, -wy - 0.001, wz0 - 0.001), (-0.0025, wy + 0.001, wz1 + 0.001), plain("lred", (0.52, 0.012, 0.010), 0.35, noise=0.2, scale=200), parent=sl)
        box("grn", (-0.0032, wy + 0.001, wz0 - 0.001), (-0.0025, 3 * wy + 0.003, wz1 + 0.001), plain("lgrn", (0.02, 0.30, 0.08), 0.35, noise=0.2, scale=200), parent=sl)
        tu = empty("turn", (-0.0060, 0, -0.007), lk)
        kb = lathe("knob", [(0, 0.0050), (0.0128, 0.0050), (0.0142, 0.0038), (0.0145, 0.0)], chrome, 40, tu)
        kb.rotation_euler = (0, -math.pi / 2, 0)
        box("slot", (-0.0056, -0.0100, -0.0013), (-0.0046, 0.0100, 0.0013), plain("slotm", (0.005, 0.005, 0.005), 0.6), parent=tu)
        S.setdefault("slide", []).append(sl)
        S.setdefault("turn", []).append(tu)
        S["locks"].append(lk)
        S["doors"].append(hinge)
        wc, w = toilet(W - 0.36, mid, china, seat, wat)
        S["wc"].append(wc)
        S["water"].append(w)
        # flush valve on the wall: the metal plate and its big button
        box("valve", (W - 0.014, mid - 0.065, 0.96), (W - 0.0, mid + 0.065, 1.10), chrome, 0.01)
        b_ = lathe("vb", [(0.0, 0.018), (0.030, 0.018), (0.034, 0.014), (0.034, 0.0)], chrome, 32)
        b_.location, b_.rotation_euler = (W - 0.014, mid, 1.03), (0, -math.pi / 2, 0)
        S.setdefault("valve", []).append(b_)
        tube("pipe", [(W - 0.03, mid, 0.96), (W - 0.03, mid, 0.6), (W - 0.06, mid, 0.44), (W - 0.12, mid, 0.40)], 0.019, plain("pvc", (0.6, 0.6, 0.55), 0.4, noise=0.2))
    # counter, basins, taps
    gran = N("granite")
    v = gran.obj()
    sp = gran.ramp(gran.noise(v, 190, 3, 0.7), [(0.40, 0.02), (0.55, 0.16), (0.66, 0.40)])
    gran.bsdf(sp, 0.12)
    slab_y, slab_z = 0.56, 0.86
    slab = box("slab", (0.02, 0.0, slab_z - 0.03), (W - 0.02, slab_y, slab_z), gran.m, 0.005)
    box("splash", (0.02, 0.0, slab_z), (W - 0.02, 0.018, slab_z + 0.09), gran.m, 0.003)
    box("apron", (0.02, slab_y - 0.02, slab_z - 0.12), (W - 0.02, slab_y, slab_z - 0.03), gran.m, 0.003)
    S["taps"] = []
    for x in (0.62, 1.70, 2.78):
        cut = lathe("cut", [(0.0, slab_z - 0.2), (0.196, slab_z - 0.2), (0.196, slab_z + 0.1), (0.0, slab_z + 0.1)], None, 48, sx=1.12, sy=0.80)
        cut.location = (x, 0.32, 0)
        cut.hide_render = True
        m = slab.modifiers.new("c", "BOOLEAN")
        m.object, m.operation, m.solver = cut, "DIFFERENCE", "EXACT"
        basin(x, 0.32, slab_z, china, chrome)
        S["taps"].append(tap(x, 0.085, slab_z, chrome))
        tube("trap", [(x, 0.32, slab_z - 0.15), (x, 0.32, 0.5), (x, 0.26, 0.42), (x, 0.2, 0.5), (x, 0.02, 0.52)], 0.02, plain("pvc2", (0.55, 0.55, 0.5), 0.4))
    # mirror with rotten edges
    if mirror:
        mx0, mx1, mz0, mz1 = 0.30, W - 0.30, 1.04, 2.02
        n, q = 60, 34
        vs, fs, ed = [], [], []
        for j in range(q + 1):
            for i in range(n + 1):
                u, w_ = i / n, j / q
                vs.append((mx0 + u * (mx1 - mx0), 0.0 if mirror == "hole" else 0.012, mz0 + w_ * (mz1 - mz0)))
                e = min(u * (mx1 - mx0), (1 - u) * (mx1 - mx0), w_ * (mz1 - mz0) * 0.8, (1 - w_) * (mz1 - mz0))
                ed.append(max(0.0, 1 - e / 0.16))
        for j in range(q):
            for i in range(n):
                a = j * (n + 1) + i
                fs.append((a + 1, a, a + n + 1, a + n + 2))
        mo = mesh("mirror", vs, fs, kit.dirty_pane() if mirror == "hole" else glass_mirror())
        at = mo.data.attributes.new("edge", "FLOAT", "POINT")
        at.data.foreach_set("value", ed)
        S["mirror"] = mo
        for x in (mx0 + 0.25, W / 2, mx1 - 0.25):
            for z in (mz0, mz1):
                box("clip", (x - 0.012, 0.0, z - 0.012), (x + 0.012, 0.02, z + 0.012), chrome, 0.003)
    # small life: soap, towel box, bin, drain, bucket sign
    white = plain("abs", (0.55, 0.56, 0.55), 0.35, noise=0.15)
    box("towel", (0.004, 0.75, 1.20), (0.13, 1.05, 1.56), white, 0.02)
    box("paper", (0.05, 0.80, 1.13), (0.085, 1.00, 1.20), plain("paper", (0.75, 0.74, 0.68), 0.8))
    lathe("bin", [(0.0, 0.0), (0.12, 0.0), (0.15, 0.42), (0.156, 0.425), (0.145, 0.42), (0.118, 0.02)], plain("binm", (0.05, 0.06, 0.07), 0.4, noise=0.2), 40).location = (0.22, 0.90, 0)
    r = random.Random(8)
    pm = plain("pap", (0.72, 0.71, 0.66), 0.85, noise=0.1)
    for i in range(9):                         # crumpled paper in and beside the bin
        s = r.uniform(0.028, 0.045)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=s, location=(0.22 + r.gauss(0, 0.05), 0.90 + r.gauss(0, 0.05), 0.42 + r.uniform(0, 0.05)) if i < 6 else
                                              (r.uniform(0.35, 1.3), r.uniform(1.0, 3.6), s * 0.7))
        o = bpy.context.object
        for vv in o.data.vertices:
            vv.co *= r.uniform(0.7, 1.15)
        o.data.materials.append(pm)
    grate = lathe("grate", [(0.0, 0.003), (0.05, 0.003), (0.054, 0.0)], chrome, 32)
    grate.location = (1.15, 3.0, 0)
    # way out, on the left wall
    dfr = paint("dfr", (0.20, 0.20, 0.17), 0.5, 0.8)
    box("exitf", (-0.01, 1.30, 0), (0.03, 2.30, 2.16), dfr, 0.005)
    box("exit", (0.0, 1.36, 0.01), (0.04, 2.24, 2.10), paint("exitd", (0.33, 0.30, 0.20), 0.4, 0.8), 0.004)
    lathe("knob", [(0.0, 0.06), (0.026, 0.055), (0.03, 0.04), (0.012, 0.02), (0.022, 0.0)], chrome, 32).location = (0.04, 1.44, 1.02)
    bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, 0)
    # lamps
    S["lamps"] = [Tube(1.25, 1.55, HT - 0.10), Tube(1.25, 4.45, HT - 0.10)]
    return S


# ============================================================================ the corridor
def desk(x, y, rot, wood, steel):
    e = empty("desk", (x, y, 0))
    e.rotation_euler = (0, 0, rot)
    box("top", (-0.30, -0.20, 0.70), (0.30, 0.20, 0.722), wood, 0.006, e)
    for sx in (-0.26, 0.26):
        tube("leg", [(sx, -0.17, 0.70), (sx, -0.18, 0.02), (sx, 0.18, 0.02), (sx, 0.17, 0.70)], 0.011, steel, e)
    c = empty("chair", (0.05, -0.52, 0), e)
    c.rotation_euler = (0, 0, 0.35)
    box("seat", (-0.19, -0.19, 0.43), (0.19, 0.19, 0.446), wood, 0.006, c)
    box("backr", (-0.19, -0.205, 0.66), (0.19, -0.19, 0.84), wood, 0.006, c)
    for sx in (-0.17, 0.17):
        tube("leg", [(sx, 0.16, 0.0), (sx, 0.17, 0.43), (sx, -0.17, 0.43), (sx, -0.20, 0.84)], 0.010, steel, c)
        tube("leg", [(sx, -0.17, 0.43), (sx, -0.19, 0.0)], 0.010, steel, c)


def corridor(CL=17.0, CW=2.5):
    """Public school corridor: enamel paint up to the shoulder, waxed granilite, classroom doors, moonlight on the right."""
    S = {}
    H = 3.1
    g = N("cwall")
    p = g.pos()
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    k, big = g.noise(p, 7, 7, 0.68), g.noise(p, 0.9, 6, 0.62)
    edge = g.math("GREATER_THAN", g.math("ADD", z, g.math("MULTIPLY", g.noise(p, 30, 2), 0.006)), 1.38)
    low = g.mix(g.ramp(k, [(0.35, 0.0), (0.7, 1.0)]), (0.055, 0.17, 0.19), (0.075, 0.22, 0.235))
    top = g.mix(g.ramp(big, [(0.35, 0.0), (0.7, 1.0)]), (0.42, 0.40, 0.33), (0.52, 0.50, 0.42))
    c = g.mix(edge, low, top)
    peel = g.math("MULTIPLY", g.ramp(g.noise(p, 2.4, 9, 0.72), [(0.60, 0.0), (0.625, 1.0)]), 1.0)
    c = g.mix(peel, c, (0.30, 0.27, 0.22))
    damp = g.ramp(g.math("ADD", g.math("MULTIPLY", z, -0.9), g.math("MULTIPLY", big, 1.5)), [(0.45, 0.0), (0.95, 0.75)])
    c = g.mix(damp, c, (0.035, 0.035, 0.022))
    r = g.math("ADD", g.mix(edge, (0.24,) * 3, (0.72,) * 3), g.math("MULTIPLY", peel, 0.4), True)
    h = g.math("ADD", g.math("MULTIPLY", peel, -0.0018), g.math("MULTIPLY", g.noise(p, 45, 4), 0.0012))
    g.bsdf(c, r, 0.0, g.bump(h, 0.9, 1.0))
    wall = g.m
    fl = wet_floor("cfloor", 1.0, (0.20, 0.19, 0.165), wet=0.40)
    # waxed: lower the base roughness
    ce = plain("cceil", (0.40, 0.39, 0.35), 0.85, noise=0.4, scale=0.9, bump=0.1)
    box("fl", (0, 0, -0.1), (CW, CL, 0), fl)
    box("ce", (0, 0, H), (CW, CL, H + 0.1), ce)
    doors = [2.6, 6.6, 10.6]                                    # classroom doors on the left
    y = 0.0
    dw = 0.95
    for d in doors + [None]:
        e = CL if d is None else d
        box("wl", (-0.15, y, 0), (0, e, H), wall)
        if d is None:
            break
        box("wl", (-0.15, d, 2.62), (0, d + dw, H), wall)
        y = d + dw
    wood = paint("cdoor", (0.24, 0.13, 0.06), 0.38, 0.7, (0.10, 0.07, 0.05))
    fr = paint("cframe", (0.10, 0.23, 0.24), 0.4, 0.8)
    pane = emit("pane", (0.05, 0.09, 0.16), 0.35)
    for i, d in enumerate(doors):
        box("f", (-0.16, d, 0), (0.02, d + 0.05, 2.66), fr, 0.004)
        box("f", (-0.16, d + dw - 0.05, 0), (0.02, d + dw, 2.66), fr, 0.004)
        box("f", (-0.16, d, 2.10), (0.02, d + dw, 2.15), fr, 0.004)
        box("f", (-0.16, d, 2.60), (0.02, d + dw, 2.66), fr, 0.004)
        box("pn", (-0.10, d + 0.05, 2.15), (-0.09, d + dw - 0.05, 2.60), pane)
        hg = empty("hd", (-0.05, d + 0.05, 0))
        lf = box("leaf", (-0.02, 0, 0.01), (0.02, dw - 0.10, 2.10), wood, 0.004, hg)
        lathe("kn", [(0, .055), (0.024, .05), (0.028, .038), (0.011, .02), (0.02, 0)], plain("brass", (0.45, 0.32, 0.13), 0.3, 1.0), 24, hg).location = (0.02, dw - 0.17, 1.02)
        bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, 0)
        pl = picture("plate%d" % i, text_png("sala%d" % i, "SALA %d" % (7 + i), 120, (235, 235, 225, 255), (20, 52, 70, 255), (512, 200)), 0.3)
        quad("pl", [(0.012, d + dw + 0.10, 1.72), (0.012, d + dw + 0.46, 1.72), (0.012, d + dw + 0.46, 1.86), (0.012, d + dw + 0.10, 1.86)], pl)
        if i == 1:
            hg.rotation_euler = (0, 0, 0.5)
    # windows on the right: tall steel sashes, moonlight falling through them
    y = 0.0
    wins = [1.6, 4.5, 7.4, 10.3, 13.2]
    ww, z0, z1 = 1.7, 1.15, 2.55
    for d in wins + [None]:
        e = CL if d is None else d
        box("wr", (CW, y, 0), (CW + 0.15, e, H), wall)
        if d is None:
            break
        box("wr", (CW, d, 0), (CW + 0.15, d + ww, z0), wall)
        box("wr", (CW, d, z1), (CW + 0.15, d + ww, H), wall)
        y = d + ww
    iron = plain("ciron", (0.07, 0.09, 0.10), 0.45, 0.5, noise=0.3)
    for d in wins:
        for i in range(5):
            yy = d + i * ww / 4
            box("m", (CW + 0.05, yy - 0.014, z0), (CW + 0.09, yy + 0.014, z1), iron)
        for i in range(4):
            zz = z0 + i * (z1 - z0) / 3
            box("m", (CW + 0.05, d, zz - 0.014), (CW + 0.09, d + ww, zz + 0.014), iron)
        box("sill", (CW - 0.03, d - 0.04, z0 - 0.03), (CW + 0.15, d + ww + 0.04, z0), plain("sill", (0.30, 0.29, 0.26), 0.5, noise=0.3), 0.004)
    l = bpy.data.lights.new("moon", "SUN")
    l.energy, l.color, l.angle = 2.6, (0.40, 0.60, 1.0), math.radians(0.8)
    S["moon"] = kit.link(bpy.data.objects.new("moon", l)) if False else None
    import kit as K
    S["moon"] = K.link(bpy.data.objects.new("moon", l))
    S["moon"].rotation_euler = Vector((-0.80, -0.22, -0.72)).to_track_quat("-Z", "Y").to_euler()
    box("sky", (CW + 6, -4, -2), (CW + 6.02, CL + 4, 9), emit("sky", (0.06, 0.12, 0.26), 0.5)).visible_shadow = False
    # far end: the bathroom
    ex0, ex1 = 0.72, 1.62
    box("we", (0, CL, 0), (ex0, CL + 0.15, H), wall)
    box("we", (ex1, CL, 0), (CW, CL + 0.15, H), wall)
    box("we", (ex0, CL, 2.12), (ex1, CL + 0.15, H), wall)
    for a, b in (((ex0, CL - 0.02, 0), (ex0 + 0.05, CL + 0.16, 2.14)), ((ex1 - 0.05, CL - 0.02, 0), (ex1, CL + 0.16, 2.14)), ((ex0, CL - 0.02, 2.08), (ex1, CL + 0.16, 2.14))):
        box("f", a, b, fr, 0.004)
    hg = empty("bd", (ex0 + 0.05, CL + 0.03, 0))
    box("leaf", (0, -0.02, 0.018), (ex1 - ex0 - 0.10, 0.02, 2.08), paint("bdoor", (0.075, 0.25, 0.27), 0.3, 1.0), 0.004, hg)
    box("push", (ex1 - ex0 - 0.22, -0.026, 0.92), (ex1 - ex0 - 0.13, -0.02, 1.16), CHROME(), 0.002, hg)
    S["bdoor"] = hg
    pl = picture("wcplate", text_png("wc", "BANHEIRO", 150, (235, 235, 225, 255), (20, 52, 70, 255), (900, 220)), 0.3)
    quad("pl", [(0.87, CL - 0.025, 2.24), (1.47, CL - 0.025, 2.24), (1.47, CL - 0.025, 2.39), (0.87, CL - 0.025, 2.39)], pl)
    wt = tiles("wcback", "xz0")                                 # a stub of the bathroom beyond
    box("bk", (-0.5, CL + 2.2, 0), (CW + 0.5, CL + 2.3, H), wt)
    box("bkf", (-0.5, CL + 0.15, -0.1), (CW + 0.5, CL + 2.3, 0), fl)
    box("bkc", (-0.5, CL + 0.15, H - .2), (CW + 0.5, CL + 2.3, H), ce)
    box("bks", (-0.6, CL + 0.15, 0), (-0.5, CL + 2.3, H), wall)
    box("bks", (CW + 0.5, CL + 0.15, 0), (CW + 0.6, CL + 2.3, H), wall)
    S["wc"] = Tube(1.2, CL + 1.1, H - 0.32, power=60, length=1.0)
    S["lamps"] = [Tube(CW / 2, yy, H - 0.06, power=34, length=1.2) for yy in (3.2, 9.0, 14.8)]
    # life: notice board, desks left outside, bench, extinguisher
    cork = plain("cork", (0.30, 0.19, 0.10), 0.9, noise=0.4, scale=40)
    box("board", (0.0, 4.35, 1.35), (0.025, 5.75, 2.15), cork, 0.003)
    r = random.Random(3)
    for i in range(11):
        yy, zz, w_, h_ = r.uniform(4.42, 5.45), r.uniform(1.42, 1.86), 0.21, 0.27
        a = r.gauss(0, 0.05)
        ph = plain("sheet%d" % i, r.choice([(0.72, 0.70, 0.62), (0.70, 0.62, 0.38), (0.45, 0.60, 0.66), (0.66, 0.42, 0.40)]), 0.8)
        o = quad("sh", [(0.0, 0.0, 0.0), (0.0, w_, 0.0), (0.010, w_, h_), (0.0, 0.0, h_)], ph)
        o.location, o.rotation_euler = (0.030 + i * 0.0006, yy, zz), (a, 0, 0)
    wood2 = plain("wood2", (0.36, 0.22, 0.10), 0.35, noise=0.4, scale=6)
    desk(0.42, 8.55, math.radians(80), wood2, iron)
    desk(2.10, 12.45, math.radians(-100), wood2, iron)
    red = plain("red", (0.45, 0.02, 0.015), 0.25, noise=0.2)
    e = lathe("ext", [(0, 0), (0.075, 0), (0.08, 0.02), (0.08, 0.42), (0.06, 0.49), (0.025, 0.52), (0.025, 0.58), (0, 0.58)], red, 32)
    e.location = (0.10, 14.0, 0.75)
    bpy.context.view_layer.update()
    return S


# ============================================================================ the mansion that became a school
def casarao(school=False):
    """Colonial town house, two storeys, tall arched windows. school: the same walls a century on."""
    S = {}
    g = N("lime")
    p = g.pos()
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    k, big = g.noise(p, 3.0, 8, 0.7), g.noise(p, 0.6, 6, 0.6)
    base = (0.50, 0.44, 0.33) if not school else (0.42, 0.47, 0.44)
    c = g.mix(g.ramp(big, [(0.3, 0.0), (0.7, 1.0)]), tuple(x * 0.7 for x in base), base)
    if school:
        lowp = g.math("LESS_THAN", z, 1.5)
        c = g.mix(lowp, c, (0.06, 0.20, 0.22))
    st = g.noise(g.node("Mapping", {"Vector": p, "Scale": (3.0, 3.0, 0.35)}).outputs[0], 1.4, 5, 0.6)
    c = g.mix(g.ramp(st, [(0.52, 0.0), (0.75, 0.8)]), c, (0.07, 0.065, 0.05))
    peel = g.ramp(k, [(0.63, 0.0), (0.65, 1.0)])
    c = g.mix(peel, c, (0.24, 0.13, 0.08))
    g.bsdf(c, 0.9, 0.0, g.bump(g.math("ADD", g.math("MULTIPLY", peel, -0.012), g.math("MULTIPLY", k, 0.012)), 0.9, 1.0))
    wall = g.m
    stone = plain("stone", (0.34, 0.31, 0.26), 0.85, noise=0.4, scale=5, bump=0.4)
    wood = plain("shut", (0.10, 0.06, 0.035) if not school else (0.05, 0.13, 0.14), 0.6, noise=0.4)
    dark = plain("dark", (0.01, 0.01, 0.013), 0.08)
    warm = emit("warm", (1.0, 0.55, 0.20), 1.6 if not school else 0.0)
    WX, HZ = 8.0, 7.2
    xs = [-6.0, -3.6, -1.2, 1.2, 3.6, 6.0]
    # facade as one mesh with holes: strips between the openings
    ow, of = 1.05, ((0.75, 2.75), (4.15, 6.15))
    def strip(a, b):
        box("w", a, b, wall)
    zc = [0.0] + [q for r in of for q in r] + [HZ]
    for i in range(0, 5, 2):
        strip((-WX, 0, zc[i]), (WX, 0.4, zc[i + 1]))
    for (z0, z1) in of:
        x = -WX
        for cx in xs + [None]:
            e = WX if cx is None else cx - ow / 2
            strip((x, 0, z0), (e, 0.4, z1))
            if cx is None:
                break
            x = cx + ow / 2
    r = random.Random(5)
    lit = [(1, 2)] if not school else []
    S["lit"] = None
    for fi, (z0, z1) in enumerate(of):
        for i, cx in enumerate(xs):
            box("sill", (cx - ow / 2 - 0.14, -0.10, z0 - 0.14), (cx + ow / 2 + 0.14, 0.02, z0), stone, 0.01)
            for s in (-1, 1):
                box("jb", (cx + s * (ow / 2 + 0.06) - 0.07, -0.05, z0), (cx + s * (ow / 2 + 0.06) + 0.07, 0.02, z1), stone, 0.01)
            box("lt", (cx - ow / 2 - 0.16, -0.08, z1), (cx + ow / 2 + 0.16, 0.02, z1 + 0.17), stone, 0.01)
            box("gls", (cx - ow / 2, 0.22, z0), (cx + ow / 2, 0.24, z1), warm if (fi, i) in lit else dark)
            for t in (0.0, 0.5, 1.0):
                box("mu", (cx - ow / 2 + t * ow - 0.022, 0.17, z0), (cx - ow / 2 + t * ow + 0.022, 0.22, z1), wood)
            for t in (0.0, 0.33, 0.66, 1.0):
                box("mu", (cx - ow / 2, 0.17, z0 + t * (z1 - z0) - 0.02), (cx + ow / 2, 0.22, z0 + t * (z1 - z0) + 0.02), wood)
            if not school and (fi + i) % 3:
                for s in (-1, 1):                               # shutters hanging open
                    h = empty("sh", (cx + s * ow / 2, 0.0, 0))
                    h.rotation_euler = (0, 0, s * r.uniform(0.2, 1.1))
                    box("shut", (0 if s > 0 else -0.52, -0.03, z0), (0.52 if s > 0 else 0.0, 0.0, z1), wood, 0.005, h)
    # door
    box("dstep", (-0.0 - 1.0, -0.9, 0), (1.0, 0.05, 0.22), stone, 0.02)
    box("dfr", (-0.62, -0.10, 0.22), (0.62, 0.05, 3.10), stone, 0.02)
    for sx in (-1, 1):
        box("dl", (0.02 * sx if sx > 0 else -0.50, -0.14, 0.24), (0.50 if sx > 0 else -0.02, -0.08, 2.95), wood, 0.01)
        for zz in (0.45, 1.35, 2.2):
            box("dp", ((0.10 if sx > 0 else -0.42), -0.165, zz), ((0.42 if sx > 0 else -0.10), -0.13, zz + 0.62), wood, 0.02)
    # cornice, plinth, corner pilasters, roof
    box("plinth", (-WX - 0.06, -0.10, 0), (WX + 0.06, 0.1, 0.55), stone, 0.02)
    box("belt", (-WX - 0.05, -0.08, 3.40), (WX + 0.05, 0.1, 3.58), stone, 0.02)
    box("corn", (-WX - 0.25, -0.28, HZ), (WX + 0.25, 0.4, HZ + 0.16), stone, 0.03)
    box("corn", (-WX - 0.38, -0.42, HZ + 0.16), (WX + 0.38, 0.4, HZ + 0.30), stone, 0.03)
    for x in (-WX, WX - 0.5):
        box("pil", (x, -0.07, 0.5), (x + 0.5, 0.1, HZ), stone, 0.02)
    tile = plain("roof", (0.17, 0.07, 0.04), 0.8, noise=0.5, scale=3)
    vs, fs = [], []
    for i in range(110):                                        # clay tiles: half round columns running up the slope
        x = -WX - 0.5 + i * (2 * WX + 1.0) / 109
        for j in range(7):
            a = math.pi * j / 6
            for (y, zz) in ((-0.62, HZ + 0.30), (4.0, HZ + 2.7)):
                vs.append((x + 0.075 * math.cos(a), y, zz + 0.075 * math.sin(a)))
        b = i * 14
        fs += [(b + 2 * j, b + 2 * j + 1, b + 2 * j + 3, b + 2 * j + 2) for j in range(6)]
    mesh("roof", vs, fs, tile, True)
    mesh("roofb", [(-WX - .5, -.6, HZ + .28), (WX + .5, -.6, HZ + .28), (WX + .5, 4, HZ + 2.68), (-WX - .5, 4, HZ + 2.68)], [(0, 1, 2, 3)], tile)
    # ground
    gr = wet_floor("cobble", 0.22, (0.17, 0.16, 0.14), wet=0.53)
    box("gr", (-30, -30, -0.1), (30, 0.3, 0), gr)
    if school:
        pl = picture("escola", text_png("escola", "ESCOLA ESTADUAL", 190, (235, 232, 215, 255), (16, 40, 56, 255), (1800, 300)), 0.4)
        quad("pl", [(-2.6, -0.12, 3.62), (2.6, -0.12, 3.62), (2.6, -0.12, 4.02), (-2.6, -0.12, 4.02)], pl)
        for x in np.arange(-9, 9.01, 0.14):                     # railings
            if abs(x) > 1.4:
                box("rail", (x - 0.011, -5.01, 0), (x + 0.011, -4.99, 2.0), dark)
        for zz in (0.25, 1.8):
            for a, b in ((-9, -1.4), (1.4, 9)):
                box("rail", (a, -5.02, zz), (b, -4.98, zz + 0.04), dark)
    # dead tree
    r = random.Random(11)
    bark = plain("bark", (0.05, 0.04, 0.035), 0.9, noise=0.4)
    def branch(p, d, ln, rad, lv):
        pts, rr = [tuple(p)], [1.0]
        for i in range(6):
            d = (d + Vector((r.gauss(0, .16), r.gauss(0, .16), r.gauss(0.05, .12)))).normalized()
            p = p + d * ln / 6
            pts.append(tuple(p))
            rr.append(1 - 0.10 * (i + 1))
            if lv and i > 1:
                branch(p.copy(), (d + Vector((r.gauss(0, .8), r.gauss(0, .8), r.gauss(.1, .4)))).normalized(), ln * r.uniform(.45, .7), rad * rr[-1] * 0.55, lv - 1)
        tube("br", pts, rad, bark, res=2, radii=rr)
    branch(Vector((-5.4, -5.6, 0)), Vector((0.12, 0, 1)), 4.4, 0.17, 3)
    l = bpy.data.lights.new("moon", "SUN")
    l.energy, l.color, l.angle = 1.6, (0.55, 0.70, 1.0), math.radians(0.6)
    import kit as K
    S["moon"] = K.link(bpy.data.objects.new("moon", l))
    S["moon"].rotation_euler = Vector((0.62, 0.50, -0.62)).to_track_quat("-Z", "Y").to_euler()
    return S
