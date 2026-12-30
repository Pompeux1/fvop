"""The igarape: black water, a jetty, a house on stilts, forest down to the water; and what lies under the surface.
The river runs along +y. The water is z = 0 and is rendered as a still mirror: its waves are made by the compositor."""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kit
from kit import N, box, empty, lathe, mesh, plain, tube


# ============================================================================ sky and water
def sky(dusk=2.6, sun_az=90.0, night=False, noon=False):
    """Low sun already behind the trees at the end of the river (+y). One light group ("sky"), tinted later by the hour."""
    w = bpy.context.scene.world
    t = w.node_tree
    n = t.nodes
    bg = n["Background"]
    g = N.__new__(N)
    g.m, g.t, g.n = None, t, n
    d = g.node("TexCoord").outputs["Generated"]
    s = g.node("SeparateXYZ", {0: d})
    up = s.outputs[2]
    a = math.radians(sun_az)
    to = g.node("VectorMath", {0: d, 1: (math.cos(a), math.sin(a), 0.0)}, operation="DOT_PRODUCT").outputs[1]
    base = g.ramp(g.math("MAXIMUM", up, 0.0), [(0.0, (0.60, 0.30, 0.13)), (0.10, (0.42, 0.25, 0.17)), (0.26, (0.13, 0.17, 0.20)), (0.60, (0.035, 0.065, 0.115)), (1.0, (0.018, 0.036, 0.075))])
    glow = g.math("POWER", g.math("MAXIMUM", g.math("SUBTRACT", to, g.math("MULTIPLY", up, 0.35)), 0.0), 7.0)
    c = g.mix(1.0, base, g.mix(g.math("MINIMUM", glow, 1.0), (0.42, 0.48, 0.62), (2.7, 1.75, 1.0)), "MULTIPLY")
    v = g.node("Mapping", {"Vector": d, "Scale": (1.6, 1.6, 7.0)}).outputs[0]
    cl = g.ramp(g.noise(v, 1.9, 7, 0.62, 0.5), [(0.44, 0.0), (0.72, 1.0)])
    lit = g.mix(g.math("MINIMUM", glow, 1.0), (0.030, 0.040, 0.060), (1.15, 0.42, 0.16))
    c = g.mix(g.math("MULTIPLY", cl, 0.62), c, lit)
    if night:
        base = g.ramp(g.math("MAXIMUM", up, 0.0), [(0.0, (0.085, 0.125, 0.170)), (0.12, (0.050, 0.080, 0.125)), (0.40, (0.018, 0.032, 0.062)), (1.0, (0.006, 0.012, 0.028))])
        c = g.mix(1.0, base, g.mix(g.math("MINIMUM", glow, 1.0), (0.55, 0.60, 0.70), (2.6, 2.5, 2.3)), "MULTIPLY")
        c = g.mix(g.math("MULTIPLY", cl, 0.75), c, g.mix(g.math("MINIMUM", glow, 1.0), (0.010, 0.014, 0.022), (0.16, 0.19, 0.22)))
        st = g.node("TexVoronoi", {"Vector": d, "Scale": 130.0}).outputs[0]
        c = g.mix(1.0, c, g.math("MULTIPLY", g.ramp(st, [(0.030, 1.0), (0.055, 0.0)]), g.math("SUBTRACT", 1.0, cl)), "ADD")
    if noon:                                                          # the hour without shadows: white haze low, hard blue above, few clouds
        c = g.ramp(g.math("MAXIMUM", up, 0.0), [(0.0, (0.95, 0.98, 0.95)), (0.12, (0.55, 0.74, 0.92)), (0.45, (0.16, 0.36, 0.72)), (1.0, (0.07, 0.20, 0.52))])
        c = g.mix(g.ramp(g.noise(v, 1.5, 7, 0.6, 0.4), [(0.50, 0.0), (0.70, 0.9)]), c, (1.15, 1.13, 1.08))
    g.set(bg.inputs[0], c)
    bg.inputs[1].default_value = dusk
    w.lightgroup = "sky"
    return w


def moon(az=78.0, el=24.0, disc=True, power=1.0):
    """Moon ahead (+y side), its disc in the picture, its light as a soft sun."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    l = bpy.data.lights.new("moon", "SUN")
    l.energy, l.color, l.angle = 2.2 * power, (0.62, 0.78, 1.0), math.radians(1.2)
    o = kit.link(bpy.data.objects.new("moon", l))
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    o.lightgroup = "moon"
    if disc:
        g = N("moonm")
        k = g.noise(g.obj(), 1.7, 6, 0.6)
        e_ = g.node("Emission", {0: g.mix(g.ramp(k, [(0.42, 0.0), (0.62, 1.0)]), (0.55, 0.62, 0.70), (1.0, 0.98, 0.90)), 1: 4.2})
        g.t.links.new(e_.outputs[0], g.out.inputs[0])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0)
        s = bpy.context.object
        s.name, s.location, s.scale = "moondisc", d * 170, (4.0, 4.0, 4.0)
        s.data.materials.append(g.m)
        s.data.polygons.foreach_set("use_smooth", [True] * len(s.data.polygons))
        s.lightgroup = "moon"
        s.visible_diffuse = s.visible_shadow = False
    return d


def water(size=90):
    g = N("water")
    b = g.bsdf((0.0045, 0.0060, 0.0045), 0.0, Specular_IOR_Level=0.5)
    b.inputs["IOR"].default_value = 1.33
    o = mesh("water", [(-size, -40, 0), (size, -40, 0), (size, 2 * size, 0), (-size, 2 * size, 0)], [(0, 1, 2, 3)], g.m)
    return o


# ============================================================================ plants
def leaf_mat(name, col, var=0.55, rough=0.5):
    g = N(name)
    r = g.node("Attribute", attribute_name="rnd").outputs["Fac"]
    k = g.noise(g.pos(), 3.2, 1)
    c = g.mix(g.math("ADD", g.math("MULTIPLY", r, 0.5), g.math("MULTIPLY", k, 0.6)), tuple(x * (1 - var) for x in col), tuple(x * (1 + var) for x in col))
    b = g.node("BsdfPrincipled", {"Base Color": c, "Roughness": rough, "Specular IOR Level": 0.35})
    tr = g.node("BsdfTranslucent", {"Color": g.mix(0.5, c, (0.16, 0.20, 0.03))})
    m = g.node("MixShader", {0: 0.28, 1: b.outputs[0], 2: tr.outputs[0]})
    g.t.links.new(m.outputs[0], g.out.inputs[0])
    return g.m


def leaf(p, d, up, ln, wd, V, F, fold=0.18, droop=0.25):
    """Six points: a folded, drooping leaf."""
    d = d / np.linalg.norm(d)
    s = np.cross(d, up)
    s /= max(np.linalg.norm(s), 1e-6)
    n = np.cross(s, d)
    k = len(V)
    m1, m2 = p + d * ln * 0.38 - np.array([0, 0, droop * ln * 0.10]), p + d * ln * 0.72 - np.array([0, 0, droop * ln * 0.35])
    V += [p, m1 + s * wd * 0.5 + n * wd * fold, m1, m1 - s * wd * 0.5 + n * wd * fold, m2 + s * wd * 0.38 + n * wd * fold, m2, m2 - s * wd * 0.38 + n * wd * fold,
          p + d * ln - np.array([0, 0, droop * ln * 0.75])]
    F += [(k, k + 2, k + 1), (k, k + 3, k + 2), (k + 1, k + 2, k + 5, k + 4), (k + 2, k + 3, k + 6, k + 5), (k + 4, k + 5, k + 7), (k + 5, k + 6, k + 7)]


def cluster(seed, n, rad, ln, wd, mat, flat=0.75):
    """A ball of leaves, denser outside."""
    r = np.random.default_rng(seed)
    V, F = [], []
    for _ in range(n):
        u = r.normal(0, 1, 3)
        u /= np.linalg.norm(u)
        p = u * rad * r.uniform(0.35, 1.0) ** 0.6 * np.array([1, 1, flat])
        d = u * 0.7 + r.normal(0, 0.55, 3) + np.array([0, 0, -0.25])
        leaf(p, d, np.array([0, 0, 1.0]) + r.normal(0, 0.3, 3), ln * r.uniform(0.6, 1.2), wd * r.uniform(0.7, 1.2), V, F)
    me = mesh("cl%d" % seed, V, F, mat, True)
    data = me.data
    bpy.data.objects.remove(me)
    return data


def frond_palm(seed, mat, ln=2.6, pairs=30):
    """One pinnate leaf, arching."""
    r = np.random.default_rng(seed)
    V, F = [], []
    pts = []
    for i in range(24):
        t = i / 23
        pts.append(np.array([ln * (t - 0.18 * t ** 3), 0, ln * (0.55 * t - 0.85 * t ** 2)]))
    for i in range(23):                                      # the rib
        a, b, w = pts[i], pts[i + 1], 0.018 * (1 - i / 26)
        k = len(V)
        V += [a + [0, w, 0], a - [0, w, 0], b - [0, w, 0], b + [0, w, 0]]
        F.append((k, k + 1, k + 2, k + 3))
    for i in range(pairs):
        t = 0.14 + 0.84 * i / (pairs - 1)
        j = t * 23
        p = pts[int(j)] + (pts[min(23, int(j) + 1)] - pts[int(j)]) * (j - int(j))
        L = 0.62 * math.sin(math.pi * min(1, 0.15 + t * 0.88)) ** 0.7
        for s in (-1, 1):
            leaf(p, np.array([0.55, s * 1.0, -0.35 + r.normal(0, 0.10)]), np.array([0, 0, 1.0]), L * r.uniform(.85, 1.1), 0.045, V, F, 0.1, 0.6)
    me = mesh("fr%d" % seed, V, F, mat, True)
    d = me.data
    bpy.data.objects.remove(me)
    return d


def aninga(seed, mat, stem):
    """Shore plant: a clump of tall stems with big arrow-shaped leaves."""
    r = np.random.default_rng(seed)
    V, F = [], []
    for _ in range(9):
        b = np.array([r.normal(0, 0.22), r.normal(0, 0.22), -0.3])
        h = r.uniform(0.9, 2.0)
        a = r.uniform(0, 6.28)
        out = np.array([math.cos(a), math.sin(a), 0])
        q = [b + out * 0.35 * h * t ** 2 + np.array([0, 0, h * t]) for t in np.linspace(0, 1, 6)]
        for i in range(5):
            k = len(V)
            w = 0.022 * (1 - 0.12 * i)
            s = np.cross(out, [0, 0, 1.0])
            V += [q[i] + s * w, q[i] - s * w, q[i + 1] - s * w * .9, q[i + 1] + s * w * .9]
            F.append((k, k + 1, k + 2, k + 3))
        d = out * 0.8 + np.array([0, 0, -0.75 + r.normal(0, .2)])
        d /= np.linalg.norm(d)
        s = np.cross(d, [0, 0, 1.0])
        s /= np.linalg.norm(s)
        n = np.cross(s, d)
        L, W = r.uniform(0.38, 0.62), r.uniform(0.26, 0.38)
        c = q[-1]
        k = len(V)
        V += [c, c - d * L * .35 + s * W * .45, c + d * L * .10 + s * W * .62 + n * .03, c + d * L * .55 + s * W * .36 + n * .02, c + d * L * 1.05 - [0, 0, .05],
              c + d * L * .55 - s * W * .36 + n * .02, c + d * L * .10 - s * W * .62 + n * .03, c - d * L * .35 - s * W * .45, c + d * L * .5 - n * .02]
        F += [(k, k + 1, k + 2), (k, k + 2, k + 3, k + 8), (k + 8, k + 3, k + 4), (k + 8, k + 4, k + 5), (k, k + 8, k + 5, k + 6), (k, k + 6, k + 7)]
    me = mesh("an%d" % seed, V, F, mat, True)
    d = me.data
    bpy.data.objects.remove(me)
    return d


def inst(data, loc, rot=(0, 0, 0), sc=1.0, parent=None):
    o = bpy.data.objects.new(data.name, data)
    o.location, o.rotation_euler = loc, rot
    o.scale = (sc,) * 3 if not hasattr(sc, "__len__") else sc
    return kit.link(o, parent)


def bark_mat(name="bark", col=(0.075, 0.062, 0.048)):
    g = N(name)
    p = g.pos()
    v = g.node("Mapping", {"Vector": p, "Scale": (5.0, 5.0, 0.8)}).outputs[0]
    k = g.noise(v, 2.4, 7, 0.65)
    moss = g.ramp(g.noise(p, 1.3, 5, 0.6), [(0.48, 0.0), (0.66, 1.0)])
    c = g.mix(k, tuple(x * 0.45 for x in col), tuple(x * 1.7 for x in col))
    c = g.mix(g.math("MULTIPLY", moss, 0.7), c, (0.030, 0.052, 0.016))
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    wet = g.ramp(z, [(0.05, 1.0), (0.45, 0.0)])                       # the line the flood leaves on every trunk
    c = g.mix(g.math("MULTIPLY", wet, 0.7), c, (0.012, 0.010, 0.008))
    g.bsdf(c, 0.85, 0.0, g.bump(k, 0.8, 0.05))
    return g.m


def trunk(r, x, y, h, rad, mat, butt=True):
    lean = np.array([r.normal(0, 0.03) - 0.04 * np.sign(x), r.normal(0, 0.02), 1.0])
    pts, rr = [], []
    for i in range(9):
        t = i / 8
        pts.append(np.array([x, y, -0.6]) + lean * (h + 0.6) * t + np.array([0.25 * math.sin(3 * t + x), 0.2 * math.sin(4 * t + y), 0]) * t)
        rr.append((1 - 0.62 * t) + (0.55 * math.exp(-t * 14) if butt else 0.0))
    tube("trunk", [tuple(p) for p in pts], rad, mat, res=3, radii=rr)
    if butt and rad > 0.22:                                           # plank roots
        for k in range(5):
            a = 6.28 * k / 5 + r.uniform(-.3, .3)
            d = np.array([math.cos(a), math.sin(a), 0])
            L, Hh = rad * r.uniform(3.5, 5.0), rad * r.uniform(5, 8)
            s = np.array([-math.sin(a), math.cos(a), 0]) * rad * 0.10
            q = np.array([x, y, 0.0])
            prof = [(rad * .5, Hh), (rad * 1.05, Hh * .55), (rad * 1.7, Hh * .26), (L, 0.02), (L, -.5), (rad * .4, -.5)]
            V = [q + d * u + np.array([0, 0, z]) + s for u, z in prof] + [q + d * u + np.array([0, 0, z]) - s for u, z in prof]
            n = len(prof)
            mesh("butt", V, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)
    return pts


def weld(kinds, seed=1):
    """Thousands of overlapping instances are slow to trace: turn them into one mesh per material (far ones lose half their leaves)."""
    r = np.random.default_rng(seed)
    kinds = {d.name for d in kinds}
    by = {}
    geo = {}
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.data.name in kinds]:
        me = o.data
        if me.name not in geo:
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            me.calc_loop_triangles()
            t = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", t)
            geo[me.name] = (v.reshape(-1, 3), t.reshape(-1, 3), me.materials[0])
        v, t, m = geo[me.name]
        M = np.array(Matrix.LocRotScale(o.location, o.rotation_euler, o.scale))
        by.setdefault(m.name, [m, []])[1].append((v @ M[:3, :3].T.astype(np.float32) + M[:3, 3].astype(np.float32), t, float(r.random())))
        bpy.data.objects.remove(o)
    for n, (m, L) in by.items():
        off = np.cumsum([0] + [len(v) for v, _, _ in L])
        V = np.concatenate([v for v, _, _ in L])
        T = np.concatenate([t + k for (_, t, _), k in zip(L, off)])
        R = np.concatenate([np.full(len(v), q, np.float32) for v, _, q in L])
        me = bpy.data.meshes.new("weld_" + n)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(T) * 3)
        me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype=np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
        me.update()
        a = me.attributes.new("rnd", "FLOAT", "POINT")
        a.data.foreach_set("value", R)
        me.materials.append(m)
        kit.link(bpy.data.objects.new("weld_" + n, me))


WIDTH = lambda y: 7.0 + 0.9 * math.sin(y * 0.16 + 0.8) + 0.5 * math.sin(y * 0.43) - 0.055 * max(0, y - 6)
CX = lambda y: 1.5 * math.sin(max(0, y - 5) * 0.075)                 # it bends away


def forest(seed=4, y0=-14, y1=62, dense=1.0, leaves=1.0):
    r = np.random.default_rng(seed)
    lm = [leaf_mat("lf0", (0.034, 0.066, 0.018)), leaf_mat("lf1", (0.050, 0.080, 0.022)), leaf_mat("lf2", (0.022, 0.050, 0.020))]
    cl = [cluster(i, int(330 * leaves), 1.0, 0.36, 0.17, lm[i % 3]) for i in range(5)]
    sm = [cluster(20 + i, int(210 * leaves), 0.55, 0.26, 0.10, lm[(i + 1) % 3], 0.9) for i in range(4)]
    fr = [frond_palm(i, lm[1]) for i in range(3)]
    an = [aninga(i, leaf_mat("ani", (0.050, 0.095, 0.030), 0.4, 0.6), None) for i in range(4)]
    bk, pk = bark_mat(), bark_mat("pbark", (0.13, 0.12, 0.10))
    y = y0
    for side in (-1, 1):
        # the ground of the bank
        ys = np.linspace(y0 - 6, y1 + 30, 90)
        V = []
        for yy in ys:
            e = CX(yy) + side * WIDTH(yy)
            for k, (dx, z) in enumerate(((-0.7, -0.55), (0.0, -0.02), (0.35, 0.16), (1.2, 0.34), (4, 0.7), (22, 1.6))):
                V.append((e + side * dx, yy, z + 0.10 * math.sin(yy * 2.3 + k) * (k > 1)))
        soil = plain("soil", (0.055, 0.036, 0.022), 0.8, noise=0.5, scale=1.5, bump=0.6)
        mesh("bank", V, [(i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1) for i in range(len(ys) - 1) for j in range(5)], soil, True)
        y = y0
        while y < y1:                                                 # tall trees, three deep
            for row, (a, b, hh, rd) in enumerate(((0.8, 2.6, (7, 11), (0.10, 0.20)), (3.2, 7.0, (12, 18), (0.24, 0.46)), (8, 15, (15, 22), (0.2, 0.4)))):
                if r.random() > (0.92 if row else 0.70) * dense:
                    continue
                yy = y + r.uniform(-1, 1)
                x = CX(yy) + side * (WIDTH(yy) + r.uniform(a, b))
                if side < 0 and -13 < yy < -2.2 and abs(x) < 8 and row < 2:      # room for the house
                    continue
                h = r.uniform(*hh)
                p = trunk(r, x, yy, h, r.uniform(*rd), bk, row > 0)
                top = p[-1]
                for _ in range(int((9, 15, 13)[row])):
                    q = top + np.array([r.normal(0, 1.5 + 0.7 * (row > 0)), r.normal(0, 1.5), r.uniform(-3.4 - row, 1.2)]) + np.array([-side * r.uniform(0, 0.7), 0, 0])
                    inst(cl[r.integers(5)], q, (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.28)), r.uniform(1.0, 1.9))
                if row and r.random() < 0.7:                          # lianas
                    for _ in range(2):
                        q = top + np.array([-side * r.uniform(0.3, 2.2), r.normal(0, 1), -1.0])
                        L = q[2] - r.uniform(0.2, 3.5)
                        tube("lia", [tuple(q + np.array([0.18 * math.sin(k * 1.3 + x), 0.12 * math.cos(k * 1.7), -L * k / 7])) for k in range(8)], 0.018, bk, res=1)
            y += 2.4 / dense
        y = y0
        while y < min(y1, 46):                                        # acai palms leaning over the water
            if r.random() < 0.72:
                for _ in range(r.integers(1, 4)):
                    yy = y + r.normal(0, 0.5)
                    if side < 0 and -13 < yy < -2.2:
                        continue
                    x = CX(yy) + side * (WIDTH(yy) + r.uniform(0.3, 1.8))
                    h = r.uniform(4.5, 9.0)
                    tip = np.array([x - side * r.uniform(0.3, 1.5), yy + r.normal(0, 0.5), h])
                    base = np.array([x, yy, -0.4])
                    tube("pal", [tuple(base + (tip - base) * t - np.array([side * 0.35 * math.sin(math.pi * t) * -1, 0, 0])) for t in np.linspace(0, 1, 6)], 0.055, pk, res=2, radii=[1.5, 1, .95, .9, .85, .8])
                    for k in range(11):
                        inst(fr[k % 3], tip, (r.normal(0, .12), r.uniform(-.55, .35), 6.28 * k / 11 + r.uniform(-.2, .2)), r.uniform(.75, 1.05))
            y += 3.4
        y = y0
        while y < min(y1, 40):                                        # the skirt of the forest, down to the water
            yy = y + r.uniform(-.3, .3)
            if not (side < 0 and -12.5 < yy < -2.8):
                e = CX(yy) + side * WIDTH(yy)
                for _ in range(3):
                    inst(sm[r.integers(4)], (e + side * r.uniform(-0.25, 1.6), yy + r.normal(0, .4), r.uniform(0.15, 1.5)), (r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6.28)), r.uniform(0.9, 1.9))
                if r.random() < 0.55:
                    inst(an[r.integers(4)], (e - side * r.uniform(0.0, 0.5), yy, 0), (0, 0, r.uniform(0, 6.28)), r.uniform(0.7, 1.15))
            y += 0.75 / dense
    for side in (-1, 1):                                              # thicket behind the first trunks: the sky must not show under the crowns
        for yy in np.arange(y0, y1 + 8, 1.7):
            for _ in range(2):
                inst(cl[r.integers(5)], (CX(yy) + side * (WIDTH(yy) + r.uniform(6, 13)), yy + r.normal(0, .6), r.uniform(0.4, 5.5)), (0, 0, r.uniform(0, 6.28)), r.uniform(1.5, 2.6))
    for _ in range(int(60 * dense)):                                  # and behind the house
        x, yy = r.uniform(-17, 17), r.uniform(y0 - 7, y0 - 1)
        inst(cl[r.integers(5)], (x, yy, r.uniform(0.3, 9.0)), (0, 0, r.uniform(0, 6.28)), r.uniform(1.8, 3.2))
    # the end of the river: a wall of trees
    for _ in range(int(90 * dense)):
        x, yy = r.uniform(-16, 24), r.uniform(y1 - 2, y1 + 14)
        inst(cl[r.integers(5)], (x, yy, r.uniform(0.3, 5.5) * (0.7 + 0.3 * math.sin(x))), (0, 0, r.uniform(0, 6.28)), r.uniform(1.6, 2.8))
    weld(cl + sm + fr + an)
    return dict(bark=bk, leaf=lm)


# ============================================================================ things on the water
def lily(x, y, rad, rot, mat, seed=0):
    """Vitoria-regia: a tray with an upturned rim, ribbed, with a notch."""
    r = np.random.default_rng(seed)
    n, V, F = 56, [], []
    prof = [(0.0, 0.006), (0.35, 0.007), (0.7, 0.008), (0.93, 0.010), (0.985, 0.030), (1.0, 0.085)]
    for j, (q, z) in enumerate(prof):
        for i in range(n):
            a = 2 * math.pi * i / n + rot
            u = min(i, n - i) / 2.0
            c = 1.0 - (0.13 * math.exp(-u * u) if j > 1 else 0)
            rr = rad * q * c * (1 + 0.012 * math.sin(a * 3 + seed))
            V.append((x + rr * math.cos(a), y + rr * math.sin(a), z * (1.0 if j < 4 else rad * 1.5) + (0.004 * math.sin(a * 14) * q if j < 4 else 0)))
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    o = mesh("lily", V, F, mat, True)
    o.modifiers.new("so", "SOLIDIFY").thickness = 0.006
    return o


def lily_mat():
    g = N("lily")
    p = g.pos()
    k = g.noise(p, 6.0, 5, 0.6)
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    c = g.mix(k, (0.035, 0.085, 0.022), (0.085, 0.15, 0.040))
    c = g.mix(g.ramp(z, [(0.018, 0.0), (0.05, 1.0)]), c, (0.17, 0.045, 0.040))        # the rim is red
    g.bsdf(c, 0.28, 0.0, g.bump(g.noise(p, 26.0, 3), 0.4, 0.01), Specular_IOR_Level=0.5)
    return g.m


def planks_mat(name="plank", col=(0.17, 0.125, 0.085)):
    g = N(name)
    v = g.obj()
    r = g.node("ObjectInfo").outputs["Random"]
    k = g.noise(g.node("Mapping", {"Vector": v, "Scale": (1.2, 16.0, 16.0)}).outputs[0], 2.5, 6, 0.6)
    c = g.mix(k, tuple(x * 0.35 for x in col), tuple(x * 1.3 for x in col))
    c = g.mix(1.0, c, g.ramp(r, [(0.0, 0.62), (1.0, 1.15)]), "MULTIPLY")
    c = g.mix(g.ramp(g.noise(g.pos(), 2.2, 5), [(0.55, 0.0), (0.72, 0.6)]), c, (0.024, 0.032, 0.014))
    damp = g.ramp(g.noise(g.pos(), 1.6, 4), [(0.45, 0.0), (0.6, 1.0)])
    g.bsdf(g.mix(g.math("MULTIPLY", damp, 0.45), c, (0.02, 0.014, 0.01)), g.math("SUBTRACT", 0.72, g.math("MULTIPLY", damp, 0.42)), 0.0, g.bump(k, 0.6, 0.01))
    return g.m


TOP = 0.42


def jetty(y0=-3.4, y1=3.0, w=0.62):
    """Old planks on posts, straight out into the river."""
    pm = planks_mat()
    r = random.Random(3)
    y = y0
    while y < y1 - 0.02:
        b = 0.135
        o = box("pl", (-w + r.uniform(-.05, .05), 0.004, -0.030), (w + r.uniform(-.05, .05), b - 0.008, 0.0), pm, 0.004)
        o.location = Vector((0, y + b / 2, TOP - 0.015 + r.uniform(-.004, .004)))
        o.rotation_euler = (r.uniform(-.012, .012), r.uniform(-.012, .012), r.uniform(-.012, .012))
        y += b
    for sx in (-1, 1):
        box("beam", (sx * (w - .12) - .04, y0, TOP - .15), (sx * (w - .12) + .04, y1 - .04, TOP - .035), pm, 0.006)
        for yy in np.arange(y0 + .4, y1, 1.55):
            tube("post", [(sx * (w - .02), yy, -1.2), (sx * (w - .02) + r.uniform(-.03, .03), yy, TOP + (0.42 if (yy > y1 - 1.6 or r.random() < .3) else -0.03))], 0.055, bark_mat("postm", (0.12, 0.09, 0.065)), res=3)
    return pm


def lamparina(loc=(0, 0, 0), group="lamp", power=9.0, parent=None, light=True):
    """A kerosene lamp made of tin with a glass chimney."""
    e = empty("lampa", loc, parent)
    tin = plain("tin", (0.30, 0.24, 0.16), 0.35, 1.0, noise=0.5, scale=20)
    lathe("lb", [(0, 0), (0.048, 0), (0.052, 0.006), (0.052, 0.050), (0.030, 0.066), (0.016, 0.072), (0.016, 0.086), (0.0, 0.088)], tin, 40, e)
    gl = N("chim")
    tr, gs = gl.node("BsdfTransparent", {"Color": (0.97, 0.93, 0.86)}), gl.node("BsdfGlossy", {"Color": (1, 1, 1), "Roughness": 0.05})
    mx = gl.node("MixShader", {0: 0.08, 1: tr.outputs[0], 2: gs.outputs[0]})
    gl.t.links.new(mx.outputs[0], gl.out.inputs[0])
    lathe("lg", [(0.024, 0.086), (0.034, 0.110), (0.036, 0.135), (0.024, 0.175), (0.020, 0.215)], gl.m, 40, e)
    lathe("lt", [(0.021, 0.215), (0.026, 0.218), (0.026, 0.224), (0.014, 0.236), (0.0, 0.238)], tin, 32, e)
    tube("lh", [(0.050, 0, 0.03), (0.085, 0, 0.05), (0.082, 0, 0.15), (0.060, 0, 0.25), (0, 0, 0.285), (-0.060, 0, 0.25), (-0.082, 0, 0.15), (-0.085, 0, 0.05), (-0.050, 0, 0.03)], 0.0022, tin, e)
    f = lathe("fl", [(0, 0.088), (0.0055, 0.096), (0.0075, 0.106), (0.0045, 0.122), (0.0, 0.140)], kit.emit("flame", (1.0, 0.50, 0.14), 40.0), 20, e)
    f.lightgroup = group
    f.visible_diffuse = f.visible_shadow = False
    if light:
        l = kit.point("lampl", (0, 0, 0.118), power, (1.0, 0.55, 0.22), 0.018, e)
        l.lightgroup = group
        l.visible_glossy = False
    return e


def house(lamp=True):
    """Palafita: boards, straw roof, a porch with a lit doorway; stands behind the jetty, on the left bank."""
    w, dk = planks_mat("wall", (0.20, 0.155, 0.11)), plain("ink", (0.006, 0.005, 0.005), 0.9)
    st = N("straw")
    k = st.noise(st.node("Mapping", {"Vector": st.obj(), "Scale": (22, 2.0, 2.0)}).outputs[0], 2, 4)
    st.bsdf(st.mix(k, (0.045, 0.034, 0.020), (0.17, 0.13, 0.075)), 0.9, 0.0, st.bump(k, 0.9, 0.04))
    x0, x1, y0, y1, z0, z1 = -2.6, 2.0, -9.4, -5.4, 0.95, 3.0
    r = random.Random(8)
    x = x0
    while x < x1:                                                     # front wall of upright boards, with a doorway
        b = r.uniform(.13, .19)
        if not (-0.55 < x + b / 2 < 0.42):
            box("wb", (x, y1 - .03, z0), (min(x + b - .006, x1), y1 + r.uniform(-.004, .006), z1), w)
        else:
            box("wb", (x, y1 - .03, z0 + 1.80), (min(x + b - .006, x1), y1, z1), w)
        x += b
    box("in", (x0, y0, z0), (x1, y1 - 1.6, z1), dk)
    for xx in (x0, x1):
        box("side", (xx - .02, y0, z0), (xx + .02, y1, z1), w)
    y = y1 - 1.6
    while y < y1 + 1.45:                                              # floor and porch
        o = box("fb", (x0 - .2, y, z0 - .05), (x1 + .2, y + .14, z0), w)
        y += .147
    for xx in np.linspace(x0, x1, 4):
        for yy in (y0 + .2, y1, y1 + 1.35):
            tube("stilt", [(xx, yy, -1), (xx, yy, z0 - .04)], 0.07, w, res=3)
    for xx in (x0, -0.75, 0.62, x1):
        tube("pp", [(xx, y1 + 1.35, z0), (xx, y1 + 1.35, z1 - .22)], 0.045, w, res=3)
    for a, b in ((x0, -0.75), (0.62, x1)):
        for z in (z0 + .45, z0 + .85):
            tube("rail", [(a, y1 + 1.35, z), (b, y1 + 1.35, z)], 0.028, w, res=2)
    for s in range(5):                                                # steps down to the jetty
        box("stp", (-0.5, y1 + 1.38 + s * .15, z0 - .10 - s * .11), (0.5, y1 + 1.56 + s * .15, z0 - .06 - s * .11), w)
    zc, ym = z1 + 1.35, (y0 + y1) / 2 + .6
    for sg in (-1, 1):
        ye = ym + sg * 3.15
        n = 40
        V = []
        for i in range(n + 1):
            xx = x0 - .5 + (x1 - x0 + 1.0) * i / n
            V += [(xx, ym, zc + .02 * math.sin(i * 1.7)), (xx, ye + .10 * math.sin(i * 2.9) * sg, z1 - .32 + .05 * math.sin(i * 3.7))]
        o = mesh("roof", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], st.m)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.12
    if lamp:
        l = kit.point("inl", (0.55, y1 - .75, z0 + 1.55), 26, (1.0, 0.50, 0.18), 0.05)
        l.lightgroup = "lamp"
    return w


def canoe(loc=(0, 0, 0), rot=0.0, L=3.6):
    e = empty("canoe", loc)
    e.rotation_euler = (0, 0, rot)
    m = planks_mat("cano", (0.15, 0.095, 0.055))
    n, k = 26, 9
    V = []
    for i in range(n):
        t = 2 * i / (n - 1) - 1
        w = 0.36 * (1 - abs(t) ** 2.6) + 0.012
        sheer = 0.24 + 0.16 * abs(t) ** 3
        for j in range(k):
            a = math.pi * j / (k - 1)
            V.append((w * math.cos(a), t * L / 2, sheer - (sheer + 0.13 * (1 - abs(t) ** 4)) * math.sin(a) ** 0.75))
    o = mesh("hull", V, [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)], m, True, parent=e)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.03
    for y in (-0.8, 0.75):
        box("seat", (-0.30, y - .11, 0.12), (0.30, y + .11, 0.145), m, 0.004, e)
    return e


def frog(loc, rot=0.0, sc=1.0):
    """A toad on its pad."""
    import bmesh
    e = empty("frog", loc)
    e.rotation_euler, e.scale = (0, 0, rot), (sc,) * 3
    bm = bmesh.new()
    def ball(c, s, r=(0, 0, 0)):
        from mathutils import Euler
        M = Matrix.Translation(Vector(c)) @ Euler(r).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1, matrix=M)
    ball((0, -.010, .030), (.034, .046, .024), (.42, 0, 0))
    ball((0, .030, .047), (.026, .026, .017), (.12, 0, 0))
    ball((0, .050, .043), (.018, .013, .009))
    for s in (-1, 1):
        ball((s * .015, .034, .061), (.0095, .0095, .0090))
        ball((s * .034, -.026, .018), (.013, .030, .014), (.1, 0, s * .5))                 # thigh
        ball((s * .041, .000, .012), (.008, .026, .008), (0, 0, -s * .35))
        ball((s * .044, .026, .005), (.010, .017, .004), (0, 0, -s * .3))
        ball((s * .027, .026, .022), (.0085, .010, .021), (-.35, s * .25, 0))              # arm
        ball((s * .031, .040, .005), (.010, .011, .004))
        for q in (-1, 0, 1):
            ball((s * .031 + q * .008, .051 - abs(q) * .003, .003), (.0022, .008, .0022), (0, 0, -q * .6))
    me = bpy.data.meshes.new("frog")
    bm.to_mesh(me)
    g = N("frogm")
    p = g.obj()
    k = g.noise(p, 55, 5, 0.6)
    wart = g.node("TexVoronoi", {"Vector": p, "Scale": 210.0}).outputs[0]
    c = g.mix(g.ramp(k, [(0.42, 0.0), (0.58, 1.0)]), (0.055, 0.075, 0.022), (0.17, 0.135, 0.050))
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    c = g.mix(g.ramp(z, [(0.012, 1.0), (0.030, 0.0)]), c, (0.25, 0.22, 0.13))
    g.bsdf(c, 0.22, 0.0, g.bump(g.math("MULTIPLY", wart, -1.0), 0.35, 0.002), Coat_Weight=0.5, Coat_Roughness=0.1)
    me.materials.append(g.m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = kit.link(bpy.data.objects.new("frog", me), e)
    rm = o.modifiers.new("r", "REMESH")
    rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", 0.0011, True
    o.modifiers.new("s", "SMOOTH").iterations = 5
    ey = N("frogeye")
    s = ey.node("SeparateXYZ", {0: ey.obj()})
    slit = ey.math("ADD", ey.math("MULTIPLY", ey.math("ABSOLUTE", s.outputs[2]), 2.6), ey.math("MULTIPLY", ey.math("ABSOLUTE", s.outputs[1]), 1.0))
    ey.bsdf(ey.mix(ey.ramp(slit, [(0.40, 1.0), (0.5, 0.0)]), (0.42, 0.24, 0.03), (0.003, 0.003, 0.003)), 0.03, Coat_Weight=1.0, Coat_Roughness=0.0)
    for q in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1)
        b = bpy.context.object
        b.parent, b.location, b.scale = e, (q * .0190, .0365, .0625), (.0072, .0078, .0072)
        b.data.materials.append(ey.m)
        b.data.polygons.foreach_set("use_smooth", [True] * len(b.data.polygons))
    throat = kit.lathe("throat", [(0, 1), (.38, .92), (.71, .71), (.92, .38), (1, 0), (.92, -.38), (.71, -.71), (.38, -.92), (0, -1)], plain("thr", (0.34, 0.29, 0.17), 0.2, noise=0.2, scale=60), 40, e)
    throat.location, throat.scale = (0, .045, .030), (.017, .014, .012)
    return e, throat


# ============================================================================ the whole place
def river(leaves=1.0, dense=1.0, y1=62, hut=True, jet=True, pads=True, dusk=2.6, seed=4, clear=(), night=False, moon_at=(88, 19), noon=False):
    S = {}
    sky(dusk, night=night, noon=noon)
    S["moon"] = moon(*moon_at, disc=not noon)
    if noon:
        l = bpy.data.objects["moon"].data
        l.energy, l.color, l.angle = 9.0, (1.0, 0.94, 0.82), math.radians(0.6)
    S["water"] = water()
    S["f"] = forest(seed, y1=y1, dense=dense, leaves=leaves)
    if jet:
        jetty()
    if hut:
        house()
    if pads:
        lm = lily_mat()
        r = np.random.default_rng(12)
        P = []
        for i in range(400):
            y = r.uniform(-1, 24)
            s = r.choice([-1, 1])
            x = CX(y) + s * (WIDTH(y) - abs(r.normal(0, 1.0)) - 0.9)
            q = r.uniform(0.22, 0.62)
            if abs(x) < 1.5 + q or any((x - a) ** 2 + (y - b) ** 2 < (q + c + 0.02) ** 2 for a, b, c in list(P) + list(clear)):
                continue
            P.append((x, y, q))
            lily(x, y, q, r.uniform(0, 6.28), lm, i)
            if len(P) > 34:
                break
        S["pads"] = P
    return S
