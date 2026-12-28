"""The cast: the Loira, the guard Nelson, and 'you' (a hooded silhouette and a hand). Each is built once and saved as a .blend."""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit
from body import Human, curl, group, resolve_hands
from kit import N, lathe, mesh, plain, tube

LIB = os.path.join(kit.ROOT, "assets/lib")
os.makedirs(LIB, exist_ok=True)
U = "macrodetails/universal-"
EX = "expression/units/caucasian/"


def subsurf(ob, lv=1):
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = lv
    return ob


def smooth_mesh(v, f, it=8, k=0.5):
    n = len(v)
    a, b = [], []
    for q in f:
        for i in range(len(q)):
            a.append(q[i]); b.append(q[(i + 1) % len(q)])
    a, b = np.array(a + b), np.array(b + a)
    a, b = a[:len(a) // 2 * 2], b[:len(b) // 2 * 2]
    deg = np.bincount(a, minlength=n)[:, None]
    for _ in range(it):
        s = np.zeros_like(v)
        np.add.at(s, a, v[b])
        v = v * (1 - k) + s / np.maximum(deg, 1) * k
    return v


def normals(v, f):
    nr = np.zeros_like(v)
    for q in f:
        c = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        for i in q:
            nr[i] += c
    return nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)


def wrinkle(v, seed, amp, sc=(16, 16, 7)):
    r = np.random.default_rng(seed)
    o = np.zeros(len(v))
    for k in range(9):
        w = r.normal(0, 1, 3) * np.array(sc) * (0.6 + 0.25 * k)
        o += np.abs(np.sin(v @ w + r.uniform(0, 6.3) + 1.4 * np.sin(v @ r.normal(0, 6, 3)))) ** 2 / (1 + 0.45 * k)
    return amp * (o - o.mean())


# ============================================================================ skin
def skin(name, col, eyes=None, ghost=False, stubble=None, scalp=None):
    g = N(name)
    v = g.obj()
    k = g.noise(v, 14, 6, 0.65)
    k2 = g.noise(v, 55, 4, 0.6)
    c = g.mix(k, tuple(x * 0.72 for x in col), tuple(min(1, x * 1.16) for x in col))
    if ghost:
        ve = g.node("TexVoronoi", {"Vector": g.node("Mapping", {"Vector": v, "Scale": (1, 1, 0.55)}).outputs[0], "Scale": 26.0, "Randomness": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]
        vein = g.math("MULTIPLY", g.ramp(ve, [(0.0, 1.0), (0.05, 0.0)]), g.ramp(g.noise(v, 7), [(0.45, 0.0), (0.7, 0.5)]))
        c = g.mix(vein, c, (0.12, 0.15, 0.22))
    if eyes is not None:                                  # sunken, bruised sockets
        for e, r, a, dc in eyes:
            d = g.node("VectorMath", {0: v, 1: tuple(e)}, operation="DISTANCE").outputs[1]
            c = g.mix(g.math("MULTIPLY", g.ramp(g.math("DIVIDE", d, r), [(0.35, 1.0), (1.0, 0.0)]), a), c, dc)
    if stubble:
        z0, z1, y0, sc = stubble
        s = g.node("SeparateXYZ", {0: v})
        a = g.math("MULTIPLY", g.math("MULTIPLY", g.math("GREATER_THAN", s.outputs[2], z0), g.math("LESS_THAN", s.outputs[2], z1)), g.math("GREATER_THAN", s.outputs[1], y0))
        c = g.mix(g.math("MULTIPLY", a, g.ramp(g.noise(v, 600, 2), [(0.4, 0.1), (0.6, 0.65)])), c, sc)
    if scalp:
        z0, y1, sc = scalp
        s = g.node("SeparateXYZ", {0: v})
        a = g.math("MULTIPLY", g.math("GREATER_THAN", g.math("ADD", s.outputs[2], g.math("MULTIPLY", k2, 0.03)), z0 + 0.015), g.math("LESS_THAN", s.outputs[1], y1))
        c = g.mix(a, c, sc)
    h = g.math("ADD", g.math("MULTIPLY", g.noise(v, 420, 3), 0.00035), g.math("MULTIPLY", k2, 0.0006))
    g.bsdf(c, g.math("ADD", 0.30 if ghost else 0.40, g.math("MULTIPLY", k2, 0.18)), 0.0, g.bump(h, 0.8, 1.0), Coat_Weight=0.35 if ghost else 0.05, Coat_Roughness=0.12)
    return g.m


def eye_mat(name, iris, white, pupil=0.17, cloud=0.0):
    g = N(name)
    s = g.node("SeparateXYZ", {0: g.obj()})
    r = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", s.outputs[0], s.outputs[0]), g.math("MULTIPLY", s.outputs[2], s.outputs[2])))
    k = g.noise(g.node("Mapping", {"Vector": g.obj(), "Scale": (3, 1, 3)}).outputs[0], 2.5, 5)
    c = g.mix(g.ramp(r, [(0.42, 1.0), (0.48, 0.0)]), g.mix(g.ramp(k, [(0.5, 0.0), (0.75, 0.6)]), white, (0.35, 0.10, 0.08)), g.mix(k, tuple(x * 0.5 for x in iris), iris))
    c = g.mix(g.math("MULTIPLY", g.ramp(r, [(pupil, 1.0), (pupil + 0.04, 0.0)]), 1 - cloud), c, (0.004, 0.004, 0.005))
    g.bsdf(c, 0.05, Coat_Weight=1.0, Coat_Roughness=0.02)
    return g.m


def eyes(h, mat, look=(0, 0), grow=1.0):
    out = []
    M = np.array([list(r) for r in h.M["head"]])
    for s in "LR":
        c = h.raw[group("joint-%s-eye" % s.lower())].mean(0)
        g = h.raw[group("helper-%s-eye" % s.lower())]
        r = (g[:, 2].max() - g[:, 2].min()) / 2 * grow
        c = g.mean(0) if abs(g.mean(0) - c).max() > 0.004 else c
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1)
        o = bpy.context.object
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.materials.append(mat)
        o.name = "eye" + s
        from mathutils import Euler, Matrix
        o.matrix_world = Matrix([list(x) for x in M]) @ Matrix.Translation(Vector(c)) @ Euler((math.radians(look[1]), 0, math.radians(look[0]))).to_matrix().to_4x4() @ Matrix.Scale(r, 4)
        out.append(o)
    return out


# ============================================================================ hair
def hair(name, guides, mat, per=26, spread=0.012, r0=0.00016, seed=1, clump=0.75, frizz=0.0015):
    """guides: (g, n, 3). Children gather towards their guide on the way down (wet strands)."""
    r = np.random.default_rng(seed)
    G, n = guides.shape[:2]
    s = np.linspace(0, 1, n)[None, None, :, None]
    off = r.normal(0, spread, (G, per, 1, 3)) * (1 - clump * s ** 0.6)
    tw = np.cumsum(r.normal(0, frizz, (G, per, n, 3)), 2) * 0.6
    P = (guides[:, None] + off + tw).reshape(-1, n, 3).astype(np.float32)
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([n] * len(P))
    cu.attributes["position"].data.foreach_set("vector", P.ravel())
    rad = np.tile(r0 * (1 - 0.75 * np.linspace(0, 1, n) ** 2), len(P)).astype(np.float32)
    at = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    at.data.foreach_set("value", rad)
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    return kit.link(ob)


def hair_mat(name, col, rough=0.28, body=None):
    g = N(name)
    rnd = g.node("HairInfo").outputs["Random"]
    c = g.mix(rnd, tuple(x * 0.55 for x in col), tuple(min(1, x * 1.35) for x in col))
    b = g.node("BsdfHairPrincipled", {"Color": c, "Roughness": rough, "Radial Roughness": 0.35, "Random Roughness": 0.2}, model="CHIANG", parametrization="COLOR")
    if body:                                            # few light bounces make fair hair go black: give the lock a body of its own
        lk = g.ramp(g.noise(g.node("Mapping", {"Vector": g.pos(), "Scale": (1.0, 1.0, 0.09)}).outputs[0], 95, 3, 0.6), [(0.36, 0.10), (0.62, 1.0)])     # wet locks
        c = g.mix(g.math("MULTIPLY", lk, g.math("ADD", 0.55, g.math("MULTIPLY", rnd, 0.45))), tuple(x * 0.10 for x in body), tuple(min(1, x * 1.25) for x in body))
        d = g.node("BsdfPrincipled", {"Base Color": c, "Roughness": 0.38, "Specular IOR Level": 0.4})
        b = g.node("MixShader", {0: 0.62, 1: b.outputs[0], 2: d.outputs[0]})
    g.t.links.new(b.outputs[0], g.out.inputs[0])
    return g.m


def fall(h, bvh, roots, nrm, length, n=46, gap=0.02, eye_x=0.0, seed=3, part=0.0, stiff=0.65):
    """Guides: leave the scalp, bend to gravity, slide over whatever is underneath."""
    r = np.random.default_rng(seed)
    out = []
    for p0, nn in zip(roots, nrm):
        L = length * r.uniform(0.72, 1.0)
        ds = L / (n - 1)
        side = math.copysign(1.0, p0[0] - part + 1e-6)
        d = nn * 0.36 + np.array([side * 0.75, 0.0, -0.1])
        front = p0[1] - h.at("head")[1]
        d[1] += 0.25 if front > 0.04 else -0.35
        d /= np.linalg.norm(d)
        p, path = p0.copy(), [p0.copy()]
        w = r.uniform(0, 6.3)
        for i in range(1, n):
            g = np.array([0.012 * math.sin(i * 0.33 + w), 0.012 * math.cos(i * 0.27 + w), -1.0])
            a = min(1.0, (i / n) / 0.10)
            d = d * (stiff + 0.12 * (1 - a)) + g * (1 - stiff) * (0.35 + 0.65 * a)
            d /= np.linalg.norm(d)
            q = p + d * ds
            loc, no, _, dist = bvh.find_nearest(Vector(q))
            if loc is not None:
                m = 0.007 + 0.004 * ((i * 7 + int(w * 9)) % 5) / 5
                sd = (Vector(q) - loc).dot(no)
                if sd < m and dist < 0.08:
                    q = np.array(loc) + np.array(no) * m
                    d = q - p
                    d /= max(np.linalg.norm(d), 1e-6)
            if gap and q[1] > h.at("head")[1] + 0.055 and q[2] < p0[2] - 0.01 and abs(q[0] - eye_x) < gap and q[2] > h.at("neck01")[2] - 0.03:
                q[0] = eye_x + math.copysign(gap, q[0] - eye_x if abs(q[0] - eye_x) > 1e-3 else side)
            p = q
            path.append(p.copy())
        out.append(path)
    return np.array(out)


def scalp_roots(h, count, seed, zmin=0.045, yface=0.055, ztop=0.115):
    """Points on the skull behind a hairline. Heights and depths are measured from the head joint, in metres."""
    r = np.random.default_rng(seed)
    u, f = h.faces(range(13380))
    v = h.v[u]
    c = h.at("head")
    fr = np.array([q for q in f if len(q) == 4])
    ce = v[fr].mean(1) - c
    raw = h.raw[u][fr].mean(1) - h.head["head"]
    ok = (raw[:, 2] > zmin) & ((raw[:, 1] < yface) | (raw[:, 2] > ztop - 0.0 * raw[:, 1])) & (np.abs(raw[:, 0]) < 0.095)
    ok &= ~((np.abs(raw[:, 0]) > 0.066) & (raw[:, 2] < 0.075) & (raw[:, 1] > -0.02))          # ears
    ok |= (raw[:, 1] < -0.02) & (raw[:, 2] > -0.005) & (raw[:, 2] < zmin + 0.01) & (np.abs(raw[:, 0]) < 0.07)
    fr = fr[ok]
    a, b, d = v[fr[:, 0]], v[fr[:, 1]], v[fr[:, 3]]
    cr = np.cross(b - a, d - a)
    ar = np.linalg.norm(cr, axis=1)
    k = r.choice(len(fr), count, p=ar / ar.sum())
    s, t = r.random((2, count, 1))
    return a[k] + (b[k] - a[k]) * s + (d[k] - a[k]) * t, cr[k] / ar[k][:, None]


# ============================================================================ clothes
def ring_tube(center, axis_u, axis_v, bvh, zs, n, margin, flare, rmin, max_r=0.4):
    """A tube around the torso: at every height the rays from the outside in find the body."""
    v = []
    for z in zs:
        c = center(z)
        rr = []
        for k in range(n):
            a = 2 * math.pi * k / n
            d = axis_u * math.cos(a) + axis_v * math.sin(a)
            hit = bvh.ray_cast(Vector(c + d * max_r), Vector(-d), max_r)
            rr.append(max(rmin, max_r - hit[3]) if hit[0] is not None else rmin)
        rr = np.array(rr)
        for _ in range(3):
            rr = np.maximum(rr, (np.roll(rr, 1) + np.roll(rr, -1)) / 2)
        rr = rr + margin + flare(z)
        for k in range(n):
            a = 2 * math.pi * k / n
            v.append(c + (axis_u * math.cos(a) + axis_v * math.sin(a)) * rr[k])
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(zs) - 1) for k in range(n)]
    return np.array(v), f


def drape(ob, colliders, frames=45, pins=None, quality=6, mass=0.3, tension=15, bend=0.4, dist=0.004):
    """Let the cloth fall; keep the last frame as the garment."""
    sc = bpy.context.scene
    for c in colliders:
        m = c.modifiers.new("col", "COLLISION")
        c.collision.thickness_outer = 0.004
        c.collision.cloth_friction = 12
    if pins is not None:
        vg = ob.vertex_groups.new(name="pin")
        vg.add([int(i) for i in pins], 1.0, "REPLACE")
    m = ob.modifiers.new("cloth", "CLOTH")
    st = m.settings
    st.quality, st.mass, st.tension_stiffness, st.compression_stiffness, st.shear_stiffness, st.bending_stiffness = quality, mass, tension, tension, 5, bend
    st.air_damping = 2.0
    if pins is not None:
        st.vertex_group_mass = "pin"
    m.collision_settings.distance_min = dist
    m.collision_settings.collision_quality = 3
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    ob.vertex_groups.clear()
    sc.frame_set(1)
    for c in colliders:
        c.modifiers.remove(c.modifiers["col"])
    return ob


def cloth_mat(name, col, wet=0.0, weave=900, dirt=None, z0=0.0, z1=0.4, rough=0.85):
    g = N(name)
    v = g.obj()
    k = g.noise(v, 5, 6, 0.65)
    c = g.mix(k, tuple(x * 0.75 for x in col), col)
    z = g.node("SeparateXYZ", {0: v}).outputs[2]
    if dirt:
        lo = g.ramp(g.math("DIVIDE", g.math("SUBTRACT", g.math("ADD", z, g.math("MULTIPLY", k, 0.35)), z0 + 0.17), z1 - z0), [(0.0, 1.0), (1.0, 0.0)])
        c = g.mix(g.math("MULTIPLY", lo, 0.92), c, dirt)
        st = g.ramp(g.noise(v, 3.1, 7, 0.7), [(0.56, 0.0), (0.72, 0.7)])
        c = g.mix(st, c, tuple(x * 1.7 for x in dirt))
    r = rough - wet * 0.45
    h = g.math("MULTIPLY", g.noise(v, weave, 1), 0.0004)
    if wet:
        h = g.math("ADD", h, g.math("MULTIPLY", g.noise(g.node("Mapping", {"Vector": v, "Scale": (30, 30, 3.2)}).outputs[0], 1.0, 4, 0.6, 0.6), 0.010))
    g.bsdf(c, r, 0.0, g.bump(h, 0.5, 1.0), Sheen_Weight=0.2)
    return g.m


def body_ob(h, mat, idx=None, name="body", sub=1):
    u, f = h.faces(range(13380) if idx is None else idx)
    ob = mesh(name, h.v[u], f, mat, True)
    if sub:
        subsurf(ob, sub)
    return ob


def bvh_of(h, part=None):
    u, f = h.faces(range(13380) if part is None else part)
    return BVHTree.FromPolygons([Vector(p) for p in h.v[u]], f)


def by_bones(h, names, thr=0.5):
    j = [i for i, n in enumerate(h.order) if any(n.startswith(s) for s in names)]
    return np.nonzero(h.W[:13380, j].sum(1) > thr)[0]


# ============================================================================ the Loira
GHOST = {"macrodetails/caucasian-female-young": 1, U + "female-young-averagemuscle-minweight": 1, EX + "mouth-open": 0.16, EX + "mouth-depression": 0.5,
         EX + "eye-left-opened-up": 0.75, EX + "eye-right-opened-up": 0.75, EX + "eyebrows-left-inner-up": 0.6, EX + "eyebrows-right-inner-up": 0.6,
         "cheek/l-cheek-volume-decr": 0.8, "cheek/r-cheek-volume-decr": 0.8}


def loira(tilt=0.0, nod=9, alive=False, reach=0.0, name="loira"):
    kit.reset()
    T = dict(GHOST)
    if alive:
        T = {"macrodetails/caucasian-female-young": 1, U + "female-young-averagemuscle-averageweight": 1}
    h = Human(T, 1.70)
    p = {"upperarm01.R": [("y", 43), ("x", -4)], "upperarm01.L": [("y", -43), ("x", -4)], "lowerarm01.R": [("x", 14)], "lowerarm01.L": [("x", 14)],
         "neck02": [("x", -nod * 0.5), ("y", tilt * 0.4)], "head": [("x", -nod * 0.5), ("y", tilt * 0.6)], "upperleg01.L": [("y", -8)], "upperleg01.R": [("y", 8)],
         "clavicle.L": [("y", -5)], "clavicle.R": [("y", 5)]}
    p = resolve_hands(h, p, {**curl("R", 0.22, 0.2), **curl("L", 0.22, 0.2)})
    h.pose(p)
    ey = [h.raw[group("joint-%s-eye" % s)].mean(0) for s in "lr"]
    M = np.array([list(r) for r in h.M["head"]])
    ew = [(M @ np.append(e, 1))[:3] for e in ey]
    mouth = (M @ np.append(h.raw[group("joint-mouth")].mean(0), 1))[:3]
    if alive:
        sk = skin("skin", (0.62, 0.44, 0.35), [(tuple(mouth + np.array([0, .05, 0])), 0.028, 0.35, (0.42, 0.12, 0.10))])
    else:
        sk = skin("skin", (0.50, 0.53, 0.52), [(tuple(e + np.array([0, .02, -.006])), 0.040, 0.92, (0.030, 0.022, 0.034)) for e in ew] +
                  [(tuple(mouth + np.array([0, .05, -.004])), 0.030, 0.6, (0.07, 0.035, 0.055))], ghost=True)
    bo = body_ob(h, sk, sub=1)
    eyes(h, eye_mat("eye", (0.16, 0.24, 0.20), (0.62, 0.60, 0.56)) if alive else eye_mat("eye", (0.42, 0.47, 0.48), (0.50, 0.50, 0.46), 0.13, 0.25), look=(0, 6))
    if not alive:                                       # a faint shine of their own: the stare must read in the dark
        for o in bpy.data.objects:
            if o.name.startswith("eye") and o.type == "MESH":
                o.lightgroup = "ghost"
        for nd in bpy.data.materials["eye"].node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                src = nd.inputs["Base Color"]
                if src.is_linked:
                    bpy.data.materials["eye"].node_tree.links.new(src.links[0].from_socket, nd.inputs["Emission Color"])
                nd.inputs["Emission Strength"].default_value = 0.16
    # what fills the open mouth: darkness
    # nightgown
    arms = set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger")).tolist())
    torso = [i for i in range(13380) if i not in arms]
    tb = bvh_of(h, torso)
    col = mesh("collider", *(lambda u, f: (h.v[u], f))(*h.faces(range(13380))))
    neck = h.at("neck01")
    zt = neck[2] + 0.015
    zs = np.concatenate([np.linspace(zt, zt - 0.10, 9), np.linspace(zt - 0.115, 0.26, 92)])
    cx = lambda z: np.array([0.0, 0.035 - 0.02 * max(0, (z - 1.2)), z])
    fl = lambda z: 0.0 if z > 1.05 else (1.05 - z) * 0.12
    ux, uy = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    n = 150
    v, f = ring_tube(cx, ux, uy, tb, zs, n, 0.008, fl, 0.05)
    an = np.tile(np.linspace(0, 2 * math.pi, n, False), len(zs))
    zz = np.repeat(zs, n)
    k = np.clip((1.05 - zz) / 0.6, 0, 1)
    rad = (0.022 * np.sin(an * 11 + 0.8 * np.sin(zz * 4)) + 0.012 * np.sin(an * 19 + 2)) * k
    v[:, 0] += np.cos(an) * rad
    v[:, 1] += np.sin(an) * rad
    dress = mesh("dress", v, f, cloth_mat("gown", (0.70, 0.70, 0.66), 0.5, dirt=None if alive else (0.055, 0.05, 0.036), z0=0.3, z1=0.95), True)
    shoulder = [i for i in range(len(v)) if v[i, 2] > zt - 0.055]
    drape(dress, [col], 40, shoulder)
    parts = [dress]
    for s in "LR":                                              # sleeves
        idx = np.nonzero(h.W[:13380, [i for i, b in enumerate(h.order) if b in ("shoulder01." + s, "upperarm01." + s, "upperarm02." + s, "lowerarm01." + s, "lowerarm02." + s)]].sum(1) > 0.22)[0]
        u, fa = h.faces(idx)
        w = smooth_mesh(h.v[u].copy(), fa, 10)
        nn = normals(w, fa)
        t = np.clip((h.at("upperarm01." + s)[2] - w[:, 2]) / 0.5, 0, 1)
        w = w + nn * (0.010 + 0.022 * t + wrinkle(w, 5, 0.0035, (30, 30, 22)))[:, None]
        sl = subsurf(mesh("sleeve" + s, w, fa, dress.data.materials[0], True))
        parts.append(sl)
    # a gathered collar, a placket with little buttons: it has to read as an old nightgown
    gm = dress.data.materials[0]
    fr, nf = [], 130
    for j in range(5):
        for i in range(nf):
            a = 2 * math.pi * i / nf
            r_ = [0.058, 0.060, 0.064, 0.074, 0.084][j] + 0.004 * j / 4 * math.sin(a * 26)
            fr.append(neck + np.array([math.cos(a) * r_, math.sin(a) * r_ + 0.004, [0.052, 0.030, 0.016, 0.006, -0.006][j] - 0.014 * max(0, math.sin(a)) + 0.003 * j / 4 * math.cos(a * 26)]))
    parts.append(mesh("frill", fr, [(j * nf + i, j * nf + (i + 1) % nf, (j + 1) * nf + (i + 1) % nf, (j + 1) * nf + i) for j in range(4) for i in range(nf)], gm, True))
    tdg = bpy.context.evaluated_depsgraph_get()
    db_ = BVHTree.FromObject(dress, tdg)
    pl, bt = [], plain("btnb", (0.10, 0.085, 0.065), 0.3)
    for i in range(30):
        z = neck[2] - 0.012 - i * 0.012
        row = []
        for x in (-0.013, -0.0115, 0.0115, 0.013):
            hit = db_.ray_cast(Vector((x, 1.0, z)), Vector((0, -1, 0)), 2)
            y = hit[0][1] if hit[0] is not None else 0.1
            row.append((x, y + (0.0035 if abs(x) < 0.012 else 0.0), z))
        pl += row
        if i % 4 == 1:
            b = lathe("bt", [(0, 0.0022), (0.0042, 0.0022), (0.005, 0.0)], bt, 14)
            b.location, b.rotation_euler = (0, row[1][1] + 0.001, z), (-math.pi / 2, 0, 0)
    parts.append(mesh("placket", pl, [(i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j) for i in range(29) for j in range(3)], gm, True))
    for q in parts:
        m = q.modifiers.new("so", "SOLIDIFY")
        m.thickness = 0.0015
    bpy.data.objects.remove(col)
    # hair
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs = [], []
    for o in [bo] + parts:
        me = o.evaluated_get(dg).to_mesh()
        k0 = len(vs)
        vs += [o.matrix_world @ x.co for x in me.vertices]
        fs += [[k0 + i for i in q.vertices] for q in me.polygons]
    allb = BVHTree.FromPolygons(vs, fs)
    if alive:
        ro, nr = scalp_roots(h, 420, 2)
        g = fall(h, allb, ro, nr, 0.62, gap=0.075, seed=5, stiff=0.72)
        hair("hair", g, hair_mat("hairm", (0.78, 0.58, 0.27), 0.27, (0.74, 0.57, 0.33)), 34, 0.010, 0.00020, 1, 0.35, 0.0009)
    else:
        ro, nr = scalp_roots(h, 460, 2, ztop=0.105)
        g = fall(h, allb, ro, nr, 0.74, gap=0.030, eye_x=0.012, seed=5, stiff=0.60)
        hair("hair", g, hair_mat("hairm", (0.80, 0.66, 0.36), 0.24, (0.70, 0.575, 0.37)), 30, 0.0085, 0.00020, 1, 0.80, 0.0013)
        ro, nr = scalp_roots(h, 90, 9, ztop=0.105)                    # a few loose, dry ones
        g = fall(h, allb, ro, nr, 0.5, gap=0.012, eye_x=0.012, seed=8, stiff=0.80)
        hair("hair2", g, bpy.data.materials["hairm"], 5, 0.012, 0.00014, 4, 0.1, 0.0025)
        # the cotton
        cm = plain("cotton", (0.74, 0.72, 0.66), 0.95)
        r = np.random.default_rng(6)
        hv = h.raw[:13380]
        c = hv[(np.abs(hv[:, 0]) < 0.004) & (hv[:, 2] > ey[0][2] - 0.06) & (hv[:, 2] < ey[0][2] - 0.015)]
        tip = c[np.argmax(c[:, 1])]
        for sx in (-1, 1):
            q = (M @ np.append(tip + np.array([sx * 0.0068, -0.0085, -0.0085]), 1))[:3]
            pt = r.normal(0, 1, (260, 3))
            pt /= np.linalg.norm(pt, axis=1, keepdims=True)
            st = []
            for x in pt:
                a = q + x * np.array([.0034, .0040, .0046])
                w = [a]
                d = x + r.normal(0, 0.5, 3)
                for _ in range(7):
                    d = d + r.normal(0, 0.8, 3)
                    d /= np.linalg.norm(d)
                    w.append(w[-1] + d * 0.0007)
                st.append(w)
            hair("cot%d" % sx, np.array(st), cm, 3, 0.0004, 0.00012, 3, 0, 0.0002)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=q)
            o = bpy.context.object
            o.scale = (.0036, .0042, .0050)
            o.data.materials.append(cm)
    return finish(name)


def garment(h, idx, off, mat, seed, amp, sc=(22, 22, 12), it=8, name="g", thick=0.002):
    u, fa = h.faces(idx)
    w = smooth_mesh(h.v[u].copy(), fa, it)
    nn = normals(w, fa)
    o = off(h.raw[u]) if callable(off) else off
    w = w + nn * (o + wrinkle(h.raw[u], seed, amp, sc))[:, None]
    ob = subsurf(mesh(name, w, fa, mat, True), 2)
    m = ob.modifiers.new("so", "SOLIDIFY")
    m.thickness = thick
    return ob


def verts_where(h, fn):
    r = h.raw[:13380]
    return np.nonzero(fn(r))[0]


ARM = lambda s, a=("upperarm01", "upperarm02", "lowerarm01", "lowerarm02"): tuple("%s.%s" % (b, s) for b in a)


def nelson(name="nelson", pose="torch", hood=False):
    """The guard: cap, moustache, light blue uniform shirt. pose: torch (light held forward) or knock (fist up at a door)."""
    kit.reset()
    T = {"macrodetails/caucasian-male-young": 0.55, "macrodetails/caucasian-male-old": 0.45, U + "male-young-averagemuscle-averageweight": 0.55,
         U + "male-old-averagemuscle-averageweight": 0.45, EX + "eyebrows-left-inner-up": 0.35, EX + "eyebrows-right-inner-up": 0.35,
         EX + "eye-left-opened-up": 0.35, EX + "eye-right-opened-up": 0.35}
    h = Human(T, 1.77)
    p = {"upperleg01.L": [("y", -7)], "upperleg01.R": [("y", 7)], "upperarm01.L": [("y", -42)], "lowerarm01.L": [("x", 10)], "clavicle.R": [("y", 3)], "clavicle.L": [("y", -3)]}
    if pose == "torch":
        p.update({"upperarm01.R": [("y", 44), ("x", 12)], "lowerarm01.R": [("x", 62), ("z", 8)], "neck02": [("x", 3)], "upperleg01.L": [("y", -7), ("x", 9)], "upperleg01.R": [("y", 7), ("x", -9)],
                  "lowerleg01.R": [("x", -10)]})
    elif pose == "listen":
        p.update({"upperarm01.R": [("y", 44), ("x", 12)], "lowerarm01.R": [("x", 62), ("z", 8)], "neck02": [("x", 2), ("z", 16)], "head": [("z", 18)]})
    else:
        p.update({"upperarm01.R": [("y", 40), ("x", 50)], "lowerarm01.R": [("x", 80), ("z", 14)], "neck02": [("x", -4)]})
    p = resolve_hands(h, p, {**curl("R", 0.85 if pose != "knock" else 1.0, 0.8), **curl("L", 0.3, 0.3)})
    h.pose(p)
    M = np.array([list(r) for r in h.M["head"]])
    W = lambda q: (M @ np.append(q, 1))[:3]
    ey = [h.raw[group("joint-%s-eye" % s)].mean(0) for s in "lr"]
    hz = h.head["head"][2]
    sk = skin("nskin", (0.44, 0.26, 0.18), [(tuple(W(e + np.array([0, .02, -.012]))), 0.030, 0.45, (0.16, 0.07, 0.05)) for e in ey])
    bare = set(by_bones(h, ("wrist", "metacarpal", "finger"), 0.05).tolist()) | set(verts_where(h, lambda r: (r[:, 2] > h.head["neck01"][2] - 0.05) & (np.abs(r[:, 0]) < 0.085)).tolist())
    body_ob(h, sk, sorted(bare), sub=1)
    eyes(h, eye_mat("neye", (0.10, 0.05, 0.02), (0.60, 0.57, 0.53)), look=(0, 0))
    shirt = cloth_mat("shirt", (0.115, 0.155, 0.21), 0, 700)
    pants = cloth_mat("pants", (0.030, 0.035, 0.05), 0, 700)
    leather = plain("leather", (0.02, 0.018, 0.016), 0.35, noise=0.2)
    chrome = kit.CHROME()
    waist = h.head["upperleg01.L"][2] + 0.10
    arms = set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"), 0.5).tolist())
    hands = set(by_bones(h, ("wrist", "metacarpal", "finger"), 0.4).tolist())
    neckz = h.head["neck01"][2]
    top = [i for i in verts_where(h, lambda r: (r[:, 2] > waist - 0.10) & (r[:, 2] < neckz + 0.012)) if i not in hands and (i in arms or h.raw[i, 2] > waist - 0.10)]
    top = sorted(set(top) | (arms - hands))
    sh = garment(h, top, lambda r: 0.013 + 0.008 * np.clip((r[:, 2] - 0.9) / 0.4, 0, 1), shirt, 3, 0.0042, (15, 15, 11), 22)
    legs = [i for i in verts_where(h, lambda r: (r[:, 2] < waist) & (r[:, 2] > 0.085)) if i not in arms]
    garment(h, legs, lambda r: 0.016 + 0.016 * np.clip((0.75 - r[:, 2]) / 0.6, 0, 1), pants, 4, 0.0045, it=14)
    # collar, belt, shoes
    n0 = h.at("neck01")
    ch = h.raw[:13380]
    ring = lambda z, m, k: [np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, k, False)]
    bb = bvh_of(h, [i for i in range(13380) if i not in arms])
    v, f = ring_tube(lambda z: np.array([0, h.at("spine05")[1] + 0.02, z]), np.array([1., 0, 0]), np.array([0, 1., 0]), bb, np.linspace(waist + 0.012, waist - 0.03, 4), 64, 0.024, lambda z: 0, 0.06)
    subsurf(mesh("belt", v, f, leather, True), 1)
    box_ = kit.box("buckle", (-0.028, 0, -0.02), (0.028, 0.012, 0.02), chrome, 0.003)
    fr = v[np.argmax(v[:, 1])]
    box_.location = (0, fr[1] + 0.004, waist - 0.009)
    for s in "LR":
        ft = by_bones(h, ("foot." + s, "toe"), 0.3)
        ft = [i for i in ft if (h.raw[i, 0] < 0) == (s == "L")]
        c = h.v[ft]
        a, b = c.min(0), c.max(0)
        import bmesh
        bm = bmesh.new()
        for q in h.v[ft]:
            q = np.array(q)
            q[:2] = c.mean(0)[:2] + (q[:2] - c.mean(0)[:2]) * np.array([1.22, 1.12])
            q[2] = max(0.0, q[2] - 0.004) * 1.1
            bm.verts.new(q)
        ge = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
        me = bpy.data.meshes.new("shoe")
        bm.to_mesh(me)
        me.materials.append(leather)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        so = kit.link(bpy.data.objects.new("shoe", me))
        rm = so.modifiers.new("r", "REMESH")
        rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", 0.007, True
        sm = so.modifiers.new("s", "SMOOTH")
        sm.iterations = 6
    # collar points and buttons
    nn0 = h.at("neck01")
    for s in (-1, 1):
        q = []
        for i in range(9):
            a = math.radians(90 + s * (12 + i * 21))
            cc = np.array([math.cos(a) * 0.074, math.sin(a) * 0.074 + 0.004, 0.0]) + nn0
            lo = np.array([math.cos(a) * 0.098, math.sin(a) * 0.105 + 0.004, 0.0]) + nn0
            front = max(0.0, 1 - i / 2.2)
            q += [cc + [0, 0, 0.034 - 0.010 * front], (cc + lo) / 2 + [0, 0, 0.040 - 0.014 * front], lo + [0.0, 0.012 * front, -0.004 - 0.034 * front]]
        fc = [(i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1) for i in range(8) for j in range(2)]
        o = subsurf(mesh("collar", q, fc, shirt, True), 2)
        o.modifiers.new("so", "SOLIDIFY").thickness = 0.003
    dg = bpy.context.evaluated_depsgraph_get()
    tb = BVHTree.FromObject(sh, dg)
    btn = plain("btn", (0.55, 0.55, 0.52), 0.25)
    for i in range(6):
        z = nn0[2] - 0.035 - i * 0.075
        hit = tb.ray_cast(Vector((0.0, 1.0, z)), Vector((0, -1, 0)), 2)
        if hit[0] is not None:
            b = lathe("bt", [(0, 0.0025), (0.0052, 0.0025), (0.006, 0.0)], btn, 16)
            b.rotation_mode = "QUATERNION"
            b.location, b.rotation_quaternion = hit[0], hit[1].to_track_quat("Z", "Y")
    for s in (-1, 1):                                       # pockets with flaps
        P = []
        for iz in range(5):
            for ix in range(6):
                hit = tb.ray_cast(Vector((s * (0.045 + ix * 0.019), 1.0, nn0[2] - 0.155 - iz * 0.028)), Vector((0, -1, 0)), 2)
                P.append(np.array(hit[0]) + np.array(hit[1]) * 0.003 if hit[0] is not None else np.zeros(3))
        fq = [(i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j) for i in range(4) for j in range(5)]
        mesh("pocket", P, fq, shirt, True).modifiers.new("so", "SOLIDIFY").thickness = 0.004
        fl = [P[j] + [0, 0.003, 0] for j in range(6)] + [P[6 + j] + [0, 0.005, 0.004 if j in (0, 5) else -0.004 * (1 - abs(j - 2.5) / 2.5)] for j in range(6)]
        mesh("flap", fl, [(j, j + 1, j + 7, j + 6) for j in range(5)], shirt, True).modifiers.new("so", "SOLIDIFY").thickness = 0.004
    # the cap
    c = W(np.array([0, h.head["head"][1] + 0.012, hz + 0.118]))
    R = M[:3, :3]
    cap = kit.empty("cap", c)
    from mathutils import Matrix
    cap.rotation_mode = "QUATERNION"
    cap.rotation_quaternion = (Matrix(R.tolist()) @ Matrix.Rotation(math.radians(-7), 3, "X")).to_quaternion()
    navy = cloth_mat("navy", (0.022, 0.028, 0.045), 0, 700)
    lathe("crown", [(0.099, -0.034), (0.101, -0.010), (0.101, 0.012), (0.110, 0.026), (0.122, 0.046), (0.123, 0.056), (0.112, 0.068), (0.07, 0.078), (0, 0.080)], navy, 64, cap, sx=0.86, sy=1.10)
    lathe("capband", [(0.1022, -0.032), (0.1035, -0.028), (0.1035, 0.004), (0.1022, 0.008)], leather, 64, cap, sx=0.86, sy=1.10)
    vv, ff = [], []
    nb = 25
    for j in range(6):
        for i in range(nb):
            a = math.radians(20 + 140 * i / (nb - 1))
            t = j / 5
            e = math.sin(math.pi * i / (nb - 1)) ** 0.55
            vv.append((math.cos(a) * (0.0855 + 0.004 * t), math.sin(a) * 0.108 + 0.062 * t * e, -0.028 - 0.026 * t * e - 0.010 * (math.cos(a) ** 2)))
    for j in range(5):
        for i in range(nb - 1):
            ff.append((j * nb + i, j * nb + i + 1, (j + 1) * nb + i + 1, (j + 1) * nb + i))
    vis = subsurf(mesh("visor", vv, ff, plain("patent", (0.008, 0.008, 0.010), 0.10), True, parent=cap), 2)
    m = vis.modifiers.new("so", "SOLIDIFY")
    m.thickness = 0.003
    b = lathe("badge", [(0, 0.006), (0.014, 0.005), (0.018, 0.0)], plain("brass", (0.55, 0.38, 0.12), 0.25, 1.0), 24, cap)
    b.location, b.rotation_euler = (0, 0.121, 0.032), (-math.pi / 2, 0, 0)
    # hair below the cap, eyebrows, moustache
    bv = bvh_of(h)
    hm = hair_mat("nhair", (0.10, 0.075, 0.06), 0.35)
    ro, nr = scalp_roots(h, 2600, 4, zmin=0.03, yface=0.045, ztop=0.2)
    st = []
    r = np.random.default_rng(3)
    for a, nn in zip(ro, nr):
        d = nn * 0.35 + np.array([0, -0.25, -0.9]) + r.normal(0, 0.12, 3)
        d /= np.linalg.norm(d)
        st.append([a + d * 0.018 * t + nn * 0.004 * math.sin(t * 3.0) for t in np.linspace(0, 1, 6)])
    hair("nh", np.array(st), hm, 6, 0.0022, 0.00008, 2, 0.2, 0.0003)
    raw = h.raw[:13380]
    def tuft(cx, cz, wx, wz, cnt, ln, dirf, seed, col=hm):
        r = np.random.default_rng(seed)
        st = []
        for _ in range(cnt):
            x, z = cx + r.uniform(-1, 1) * wx, cz(0) + r.uniform(-1, 1) * wz
            z = cz(x - cx) + r.uniform(-1, 1) * wz
            o = Vector(W(np.array([x, h.head["head"][1] + 0.3, z])))
            hit = bv.ray_cast(o, Vector(R @ np.array([0, -1.0, 0])), 0.4)
            if hit[0] is None:
                continue
            a, nn = np.array(hit[0]), np.array(hit[1])
            d = R @ np.array(dirf(x - cx))
            d = d + r.normal(0, 0.16, 3)
            st.append([a + (d * t + nn * (0.35 * t - 0.45 * t * t) * 1.2) * ln * r.uniform(.7, 1.1) for t in np.linspace(0, 1, 6)])
        hair("tuft", np.array(st), col, 3, 0.0012, 0.00013, seed, 0.35, 0.0002)
    gm = hair_mat("mousth", (0.30, 0.26, 0.22), 0.35, (0.36, 0.32, 0.27))
    mz = h.raw[group("joint-mouth")].mean(0)[2]
    lips = raw[(np.abs(raw[:, 0]) < 0.003) & (raw[:, 2] > ey[0][2] - 0.10) & (raw[:, 2] < ey[0][2] - 0.02)]
    nose = lips[np.argmax(lips[:, 1])]
    tuft(0, lambda x: nose[2] - 0.0215 - 0.0045 * abs(x / 0.03) ** 1.5, 0.029, 0.0040, 520, 0.0110, lambda x: (x * 16, 0.1, -0.9), 7, gm)
    for s, e in zip((-1, 1), ey):
        tuft(e[0], lambda x, s=s: e[2] + 0.0195 + 0.004 * (1 - (x / 0.022) ** 2), 0.022, 0.003, 260, 0.009, lambda x, s=s: (s * 0.9, 0.05, 0.12), 9 + s)
    # things of the job
    if pose != "knock":
        w = h.at("finger3-1.R") * 0.6 + h.at("finger3-2.R") * 0.4
        d = Vector((0.0, 1.0, -0.10)).normalized()
        t = kit.empty("torch", tuple(w + np.array([0.0, 0.0, 0.0])))
        t.rotation_mode = "QUATERNION"
        t.rotation_quaternion = d.to_track_quat("Z", "Y")
        blk = plain("torchm", (0.015, 0.015, 0.017), 0.3, noise=0.2)
        lathe("tb", [(0, -0.10), (0.017, -0.10), (0.018, -0.095), (0.018, 0.07), (0.027, 0.10), (0.029, 0.135), (0.026, 0.137), (0.025, 0.130)], blk, 40, t)
        lathe("tl", [(0, 0.129), (0.025, 0.129)], kit.emit("torchlens", (1.0, 0.92, 0.75), 60.0), 32, t)
    kx = h.at("upperleg01.L") + np.array([-0.15, 0.03, 0.04])
    for i in range(4):
        q = tube("ring", [(kx[0] - .003, kx[1] + 0.018 * math.cos(a), kx[2] + 0.018 * math.sin(a)) for a in np.linspace(0, 6.28, 12)], 0.0012, chrome) if i == 0 else \
            kit.box("key", (kx[0] - .006 + i * .004, kx[1] - 0.012 + i * 0.006, kx[2] - 0.078 - i * 0.004), (kx[0] - .004 + i * .004, kx[1] - 0.002 + i * 0.006, kx[2] - 0.016), chrome)
    return finish(name)


def you(name="you"):
    """The viewer: a dark hoodie, hood up, no face to be seen. Faces +y."""
    kit.reset()
    h = Human({"macrodetails/caucasian-male-young": 0.85, "macrodetails/caucasian-female-young": 0.15, U + "male-young-averagemuscle-averageweight": 0.85,
               U + "female-young-averagemuscle-averageweight": 0.15, "torso/measure-bust-circ-decr": 1.0}, 1.70)
    p = {"upperarm01.R": [("y", 47), ("x", -2)], "upperarm01.L": [("y", -47), ("x", -2)], "lowerarm01.R": [("x", 8), ("y", 8)], "lowerarm01.L": [("x", 8), ("y", -8)], "neck02": [("x", -4)],
         "upperleg01.L": [("y", -7)], "upperleg01.R": [("y", 7)]}
    h.pose(resolve_hands(h, p, {**curl("R", .5, .5), **curl("L", .5, .5)}))
    body_ob(h, plain("yskin", (0.010, 0.008, 0.007), 0.8, noise=0.15), sorted(set(by_bones(h, ("wrist", "metacarpal", "finger"), 0.05).tolist()) | set(verts_where(h, lambda r: (r[:, 2] > h.head["neck01"][2] - 0.05) & (np.abs(r[:, 0]) < 0.085)).tolist())), sub=1)
    eyes(h, eye_mat("yeye", (0.05, 0.03, 0.02), (0.02, 0.02, 0.02)))
    hm = cloth_mat("hoodie", (0.045, 0.048, 0.060), 0, 420)
    arms = set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"), 0.5).tolist())
    hands = set(by_bones(h, ("wrist", "metacarpal", "finger"), 0.35).tolist())
    nz = h.head["neck01"][2]
    top = sorted((set(verts_where(h, lambda r: (r[:, 2] > 0.80) & (r[:, 2] < nz + 0.05)).tolist()) - arms) | (arms - hands))
    garment(h, top, 0.030, hm, 5, 0.0075, (12, 12, 9), 40)
    legs = [i for i in verts_where(h, lambda r: (r[:, 2] < 0.95) & (r[:, 2] > 0.06)) if i not in arms]
    garment(h, legs, 0.016, cloth_mat("jeans", (0.03, 0.035, 0.05), 0, 600), 4, 0.003, it=10)
    hoodmesh(h, hm)
    return finish(name)


def hoodmesh(h, mat):
    """A hood: a shell round the head, open in front, slumping onto the shoulders."""
    c = h.at("head") + np.array([0, 0.005, 0.055])
    vs, fs = [], []
    na, nb = 40, 22
    r = np.random.default_rng(2)
    for j in range(nb):
        t = j / (nb - 1)                       # 0: rim round the face, 1: back of the head
        for i in range(na):
            a = 2 * math.pi * i / na           # around the opening
            th = math.radians(62 + 118 * t)
            x, z = math.sin(th) * math.cos(a), math.sin(th) * math.sin(a)
            y = math.cos(th)
            q = np.array([x * 0.128, y * 0.150 + (0.030 if t < 0.05 else 0.0), z * (0.150 if z > 0 else 0.185)])
            if z < 0:
                q[0] *= 1 + 0.30 * abs(z)
                q[1] -= 0.012 * abs(z)
            q *= 1 + 0.018 * math.sin(a * 5 + t * 6) + 0.012 * math.sin(a * 11 + t * 9)
            vs.append(c + q)
    for j in range(nb - 1):
        for i in range(na):
            fs.append((j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i))
    o = subsurf(mesh("hood", vs, fs, mat, True), 2)
    m = o.modifiers.new("so", "SOLIDIFY")
    m.thickness = 0.006
    # the folded collar
    n0 = h.at("neck01") + np.array([0, 0.0, 0.035])
    pts = [n0 + np.array([0.098 * math.cos(a), 0.092 * math.sin(a) + 0.004, 0.018 * math.sin(a * 1.0 + math.pi) + 0.006 * math.sin(3 * a)]) for a in np.linspace(0, 2 * math.pi, 26, False)]
    tube("collar", pts, 0.030, mat, res=6, cyclic=True)


def fist(name="fist", shirt=False):
    """Your right arm, knuckles towards +y, ready to knock. Origin at the knuckles."""
    kit.reset()
    h = Human({"macrodetails/caucasian-male-young": 0.5, "macrodetails/caucasian-female-young": 0.5, U + "male-young-averagemuscle-averageweight": 0.5,
               U + "female-young-averagemuscle-averageweight": 0.5}, 1.70)
    p = resolve_hands(h, {}, curl("R", 0.98, 0.9))
    h.pose(p)
    idx = by_bones(h, ("lowerarm01.R", "lowerarm02.R", "wrist.R", "metacarpal", "finger"), 0.4)
    idx = [i for i in idx if h.raw[i, 0] > 0]
    kn, wr, el = h.at("finger3-1.R"), h.at("wrist.R"), h.at("lowerarm01.R")
    k2, k5 = h.at("finger2-1.R"), h.at("finger5-1.R")
    y = (kn - el) / np.linalg.norm(kn - el)
    x = (k5 - k2) - y * np.dot(k5 - k2, y)
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    B = np.stack([x, y, z])                      # local axes: x index->little, y forward, z back of the hand or palm
    h.v = (h.v - kn) @ B.T
    h.raw = h.v.copy()
    body_ob(h, skin("fskin", (0.42, 0.27, 0.20)), idx, sub=2)
    hm = cloth_mat("shirt", (0.115, 0.155, 0.21), 0, 700) if shirt else cloth_mat("hoodie", (0.045, 0.048, 0.060), 0, 420)
    sl = by_bones(h, ("lowerarm01.R", "lowerarm02.R"), 0.35)
    garment(h, [i for i in sl if h.raw[i, 1] < -0.085], 0.013, hm, 5, 0.0035, (30, 30, 30), 6, thick=0.004)
    arm = lathe("arm", [(0.028, 0.0), (0.043, 0.03), (0.050, 0.12), (0.056, 0.25), (0.062, 0.42), (0.066, 0.62), (0.0, 0.63)], hm, 40)
    e_ = np.array([(0 - 0) for _ in range(3)], float)
    el = h.v[[i for i in sl if h.raw[i, 1] < -0.17]]
    e_ = el.mean(0) if len(el) else np.array([0, -0.2, 0])
    arm.rotation_euler = (math.pi / 2, 0, 0)                 # the rest of the sleeve, back past the elbow
    arm.location = (e_[0], e_[1] + 0.02, e_[2])
    return finish(name)


def finish(name):
    root = bpy.data.objects.new(name, None)
    sc = bpy.context.scene
    obs = [o for o in sc.objects if o.parent is None]
    kit.link(root)
    for o in obs:
        o.parent = root
    p = os.path.join(LIB, name + ".blend")
    bpy.data.libraries.write(p, {*sc.objects}, compress=True)
    return root


def load(name):
    """Bring a saved character into the scene; returns its root."""
    with bpy.data.libraries.load(os.path.join(LIB, name + ".blend"), link=False) as (a, b):
        b.objects = a.objects
    root = None
    for o in b.objects:
        kit.link(o)
        if o.parent is None:
            root = o
    return root


if __name__ == "__main__":
    for a in sys.argv[1:]:
        eval(a)
