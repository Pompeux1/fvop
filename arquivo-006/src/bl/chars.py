"""The cast: Mae d'Agua (four states), Raimundo, his grandmother, an arm with garlic on the wrist. Each is built once and saved as a .blend."""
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
    g.bsdf(c, g.math("ADD", 0.30 if ghost else 0.47, g.math("MULTIPLY", k2, 0.18)), 0.0, g.bump(h, 0.8, 1.0), Coat_Weight=0.35 if ghost else 0.05, Coat_Roughness=0.12)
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


# ============================================================================ things that sway, sink and change their face
def attr(ob, name, kind, data):
    a = ob.data.attributes.new(name, kind, "POINT")
    a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(data, np.float32).ravel())


def sway(ob, amp, ph, keep=None, bob=None):
    """position += amp * sin(ph + phase) + (0, 0, lift * keep). phase and lift are keyframed by the shot (see knobs())."""
    n = len(amp)
    attr(ob, "amp", "FLOAT_VECTOR", amp)
    attr(ob, "ph", "FLOAT", ph)
    attr(ob, "keep", "FLOAT", np.zeros(n) if keep is None else keep)
    g = bpy.data.node_groups.new("sway", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N_, L = g.nodes, g.links
    i, o = N_.new("NodeGroupInput"), N_.new("NodeGroupOutput")
    def at(nm, t):
        x = N_.new("GeometryNodeInputNamedAttribute")
        x.data_type = t
        x.inputs[0].default_value = nm
        return [q for q in x.outputs if q.enabled and q.name == "Attribute"][0]
    def val(nm):
        x = N_.new("ShaderNodeValue")
        x.name = nm
        x.outputs[0].default_value = 0.0
        return x.outputs[0]
    def m(op, a, b=None):
        x = N_.new("ShaderNodeMath")
        x.operation = op
        L.new(a, x.inputs[0])
        if b is not None:
            L.new(b, x.inputs[1])
        return x.outputs[0]
    s_ = m("SINE", m("ADD", at("ph", "FLOAT"), val("phase")))
    sc = N_.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    L.new(at("amp", "FLOAT_VECTOR"), sc.inputs[0])
    L.new(s_, [q for q in sc.inputs if q.name == "Scale"][0])
    cz = N_.new("ShaderNodeCombineXYZ")
    L.new(m("MULTIPLY", at("keep", "FLOAT"), val("lift")), cz.inputs[2])
    ad = N_.new("ShaderNodeVectorMath")
    ad.operation = "ADD"
    L.new(sc.outputs[0], ad.inputs[0])
    L.new(cz.outputs[0], ad.inputs[1])
    sp = N_.new("GeometryNodeSetPosition")
    L.new(i.outputs[0], sp.inputs[0])
    L.new(ad.outputs[0], [q for q in sp.inputs if q.name == "Offset"][0])
    L.new(sp.outputs[0], o.inputs[0])
    md = ob.modifiers.new("sway", "NODES")
    md.node_group = g
    return md


def knobs(root):
    """{'phase': [sockets], 'lift': [...], key name: [shape keys]} of a loaded character."""
    k = {"phase": [], "lift": []}
    for o in root.children_recursive:
        for md in o.modifiers:
            if md.type == "NODES" and md.node_group:
                for q in ("phase", "lift"):
                    if q in md.node_group.nodes:
                        k[q].append(md.node_group.nodes[q].outputs[0])
        if o.type == "MESH" and o.data.shape_keys:
            for q in o.data.shape_keys.key_blocks[1:]:
                k.setdefault(q.name, []).append(q)
    return k


def turn(k, name, v):
    """Set a knob; gives back what has to be keyframed."""
    out = []
    for q in k.get(name, []):
        if name in ("phase", "lift"):
            q.default_value = v
            out.append((q, "default_value"))
        else:
            q.value = v
            out.append((q, "value"))
    return out


def morph(ob, u, name, v):
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Basis")
    k = ob.shape_key_add(name=name)
    k.data.foreach_set("co", np.asarray(v[u], np.float32).ravel())
    k.value = 0.0


def bare_body(h, mat, idx, others=(), sub=2, name="body"):
    """Only the skin that shows; others: (name, Human in another pose or with another face)."""
    u, f = h.faces(sorted(idx))
    ob = mesh(name, h.v[u], f, mat, True)
    for n, q in others:
        morph(ob, u, n, q.v)
    subsurf(ob, sub)
    return ob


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


# ============================================================================ the cast
MIX = lambda sex, age, w=(0.40, 0.25, 0.35): {"macrodetails/%s-%s-%s" % (r, sex, age): k for r, k in zip(("asian", "african", "caucasian"), w)}


def world(h, q):
    M = np.array([list(r) for r in h.M["head"]])
    return (M @ np.append(q, 1))[:3]


def scale_tile():
    """Tileable fish scales: height, and how far from the rim."""
    p = os.path.join(kit.TEX, "scales.npy")
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n
    h = np.zeros((n, n))
    for row in range(-1, 4):
        for c in range(-1, 3):
            cx, cy = c + 0.5 * (row % 2), row * 0.5
            dx, dy = (xx - cx), (yy - cy)
            r = np.sqrt((dx / 0.56) ** 2 + (dy / 0.72) ** 2)
            inside = (r < 1) & (dy > -0.1)
            v = (1 - 0.55 * np.clip(dy / 0.72, 0, 1)) * 0.35 + 0.65 * (1 - r ** 6)
            v = v + 0.02 * np.sin(dx * 60)
            h = np.where(inside, 0.10 * 0 + v, h)
    im = bpy.data.images.new("scales", n, n, float_buffer=True, is_data=True)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = h[..., None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def tail_mat():
    g = N("tail")
    uv = g.node("TexCoord").outputs["UV"]
    t = g.node("TexImage", {"Vector": uv}, image=scale_tile()).outputs[0]
    k = g.noise(g.obj(), 3.0, 5, 0.6)
    c = g.mix(k, (0.010, 0.030, 0.026), (0.060, 0.120, 0.070))
    c = g.mix(g.ramp(t, [(0.15, 1.0), (0.55, 0.0)]), c, (0.003, 0.006, 0.006))
    g.bsdf(c, 0.20, 0.35, g.bump(t, 0.9, 0.012), Coat_Weight=0.6, Coat_Roughness=0.12, Thin_Film_Thickness=420.0, Thin_Film_IOR=1.45)
    return g.m


def gown(h, tb, mat, z1=0.26, extra=()):
    """A dark dress, wet, up to the collar bones; hangs straight."""
    neck = h.at("neck01")
    zt = neck[2] - 0.055
    zs = np.linspace(zt, z1, 90)
    ux, uy = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    n = 150
    v, f = ring_tube(lambda z: np.array([0.0, 0.035 - 0.02 * max(0, z - 1.2), z]), ux, uy, tb, zs, n, 0.007, lambda z: 0.0 if z > 1.05 else (1.05 - z) * 0.10, 0.05)
    an, zz = np.tile(np.linspace(0, 2 * math.pi, n, False), len(zs)), np.repeat(zs, n)
    k = np.clip((zt - zz) / 0.5, 0, 1)
    rad = (0.012 * np.sin(an * 9 + 0.9 * np.sin(zz * 5)) + 0.007 * np.sin(an * 17 + 2 + zz * 3)) * k
    v[:, 0] += np.cos(an) * rad
    v[:, 1] += np.sin(an) * rad
    v[:, 2] += 0.018 * np.cos(an * 2) * (zz > zt - 0.02) - 0.02 * np.maximum(0, np.sin(an)) * (zz > zt - 0.03)
    d = mesh("gown", v, f, mat, True)
    d.modifiers.new("so", "SOLIDIFY").thickness = 0.003
    subsurf(d, 1)
    return d


MAE = {**MIX("female", "young", (0.45, 0.20, 0.35)), U + "female-young-averagemuscle-minweight": 1, EX + "eye-left-opened-up": 0.45, EX + "eye-right-opened-up": 0.45,
       "cheek/l-cheek-volume-decr": 0.7, "cheek/r-cheek-volume-decr": 0.7}


def mae(kind="neck"):
    """Mae d'Agua. kind: eyes (water at the nose), neck, chest (arm can rise), under (whole, seen in the water). For the first three z = 0 is the water."""
    kit.reset()
    h = Human(MAE, 1.70)
    base = {"upperarm01.R": [("y", 40), ("x", -4)], "upperarm01.L": [("y", -40), ("x", -4)], "neck02": [("x", -3)], "head": [("x", -5)]}
    if kind == "eyes":
        base["head"] = [("x", 2)]
    if kind == "under":
        base.update({"upperarm01.R": [("y", 22), ("x", 14)], "upperarm01.L": [("y", -26), ("x", 6)], "lowerarm01.R": [("x", 24)], "lowerarm01.L": [("x", 18)], "head": [("x", -14)]})
    hands = {**curl("R", 0.18, 0.1), **curl("L", 0.18, 0.1)}
    def make(T, p):
        q = Human(T, 1.70)
        q.pose(resolve_hands(q, p, hands))
        return q
    h.pose(resolve_hands(h, base, hands))
    smile = {**MAE, EX + "mouth-corner-puller": 0.85, EX + "mouth-part-later": 0.35}
    speak = {**MAE, EX + "mouth-open": 0.30, EX + "mouth-corner-puller": 0.35}
    oth = [("smile", make(smile, base)), ("speak", make(speak, base))]
    if kind == "chest":
        up = {**base, "upperarm01.R": [("y", 42), ("x", 62), ("z", 24)], "lowerarm01.R": [("x", 34)], "clavicle.R": [("z", 10)]}
        oth.append(("reach", make(MAE, up)))
    ey = [h.raw[group("joint-%s-eye" % s)].mean(0) for s in "lr"]
    ew = [world(h, e) for e in ey]
    mouth = world(h, h.raw[group("joint-mouth")].mean(0))
    sk = skin("mskin", (0.36, 0.42, 0.37), [(tuple(e + np.array([0, .02, -.004])), 0.038, 0.80, (0.035, 0.050, 0.050)) for e in ew] +
              [(tuple(mouth + np.array([0, .05, -.002])), 0.026, 0.55, (0.10, 0.060, 0.065))], ghost=True)
    for nd in sk.node_tree.nodes:                                    # wet
        if nd.type == "BSDF_PRINCIPLED":
            nd.inputs["Coat Weight"].default_value, nd.inputs["Coat Roughness"].default_value = 0.8, 0.07
    torso = [i for i in range(13380) if i not in set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger")).tolist())]
    nz = h.head["neck01"][2]
    skin_idx = set(verts_where(h, lambda r: r[:, 2] > nz - 0.115).tolist()) | set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"), 0.25).tolist())
    bo = bare_body(h, sk, skin_idx, oth, 1)
    em = eye_mat("meye", (0.62, 0.66, 0.40), (0.030, 0.034, 0.030), 0.15, 0.0)
    es = eyes(h, em, look=(0, 3 if kind != "under" else 10), grow=1.02)
    for o in es:
        o.lightgroup = "eyes"
    t = em.node_tree                                                 # they give light back, as an alligator's do: from inside the pupil
    bs = [nd for nd in t.nodes if nd.type == "BSDF_PRINCIPLED"][0]
    r2 = [nd for nd in t.nodes if nd.type == "MATH" and nd.operation == "SQRT"][0].outputs[0]
    rp = t.nodes.new("ShaderNodeValToRGB")
    t.links.new(r2, rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (1.0, 0.98, 0.72, 1)
    e[1].position, e[1].color = 0.50, (0, 0, 0, 1)
    for ps, c in ((0.17, (0.95, 0.85, 0.42, 1)), (0.24, (0.20, 0.20, 0.07, 1)), (0.42, (0.10, 0.12, 0.05, 1))):
        q = e.new(ps)
        q.color = c
    t.links.new(rp.outputs[0], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 1.6
    gm = cloth_mat("moss", (0.030, 0.045, 0.032), 0.9, 700, dirt=(0.018, 0.022, 0.010), z0=0.2, z1=1.3)
    tb = bvh_of(h, torso)
    dr = gown(h, tb, gm, 0.26 if kind != "under" else 0.80)
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs = [], []
    for o in (bo, dr):
        me = o.evaluated_get(dg).to_mesh()
        k0 = len(vs)
        vs += [o.matrix_world @ x.co for x in me.vertices]
        fs += [[k0 + i for i in q.vertices] for q in me.polygons]
    allb = BVHTree.FromPolygons(vs, fs)
    hm = hair_mat("mhair", (0.012, 0.014, 0.014), 0.16)
    H = h.at("head")
    lev = {"eyes": ew[0][2] - 0.034, "neck": h.at("neck01")[2] + 0.030, "chest": h.at("neck01")[2] - 0.20, "under": -9}[kind]
    ro, nr = scalp_roots(h, 620, 2, ztop=0.108)
    n = 60
    gd = fall(h, allb, ro, nr, 1.15 if kind != "under" else 1.25, n=n, gap=0.050 if kind != "eyes" else 0.045, eye_x=0.0, seed=5, stiff=0.60)
    r = np.random.default_rng(7)
    keep = np.ones(gd.shape[:2])
    amp = np.zeros(gd.shape)
    ph = np.zeros(gd.shape[:2])
    if kind != "under":
        for a in range(len(gd)):
            j = np.nonzero(gd[a, :, 2] < lev + 0.002)[0]
            if not len(j):
                continue
            j = max(1, j[0])
            p = gd[a, j - 1].copy()
            ds = np.linalg.norm(np.diff(gd[a], axis=0), axis=1).mean()
            u = p[:2] - H[:2]
            th = math.atan2(u[1], u[0]) + r.normal(0, 0.28)
            if math.sin(th) > 0.55 and abs(math.cos(th)) < 0.8:         # the front stays open
                th += math.copysign(0.45, math.cos(th) + 1e-3)
            w, c1, c2 = r.uniform(0, 6.28), r.normal(0, 0.030), 0.045 * (1 if u[0] > 0 else -1)
            z = lev + r.uniform(-0.004, 0.003)
            for i in range(j, n):
                th += c1 + c2 * math.sin(i * 0.14 + w) + 0.05 * math.sin(p[0] * 9 + p[1] * 7)
                p = p + np.array([math.cos(th), math.sin(th), 0]) * ds
                p[2] = z + 0.0015 * math.sin(i * .5 + w)
                gd[a, i] = p
            m = np.arange(n)
            keep[a] = np.clip((j - m) / max(4, 0.6 * j), 0, 1) if kind == "eyes" else np.clip((j - m) / 6 + 0.0, 0, 1)
            q = np.clip((m - j) / (n - j), 0, 1)[:, None]
            nrm = np.array([-math.sin(th), math.cos(th), 0.0])
            amp[a] = q * nrm * 0.045
            ph[a] = m * 0.16 + p[0] * 4 + w * 0.12
    else:                                                            # it drifts up and back, like ink
        for a in range(len(gd)):
            p = ro[a].copy()
            d = nr[a] * 0.8 + np.array([0, -0.4, 0.2])
            w = r.uniform(0, 6.28)
            L = r.uniform(0.6, 1.05) * 1.15 / n
            for i in range(n):
                gd[a, i] = p
                f = np.array([0.55 * math.sin(p[2] * 5 + 2.1) + 0.8 * (p[0] - H[0]), -0.55 + 0.5 * math.sin(p[0] * 7 + 1), 0.75 + 0.35 * math.sin(p[0] * 6 + p[1] * 5)])
                f += 0.35 * np.array([math.sin(i * .16 + w), math.cos(i * .13 + w), math.sin(i * .11 + 2 * w)])
                d = d * 0.86 + f * 0.14
                d /= np.linalg.norm(d)
                p = p + d * L
            q = np.linspace(0, 1, n)[:, None] ** 1.3
            amp[a] = q * np.array([0.075, 0.045, 0.030])
            ph[a] = np.arange(n) * -0.09 + ro[a][0] * 5
    per = 34
    ho = hair("hair", gd, hm, per, 0.0095 if kind != "under" else 0.016, 0.00021 if kind != "under" else 0.00026, 1, 0.72 if kind != "under" else 0.35, 0.0013)
    sway(ho, np.repeat(amp, per, 0).reshape(-1, 3), np.repeat(ph, per, 0).ravel(), np.repeat(keep, per, 0).ravel())
    if kind != "under":
        for o in [bo, dr] + es:
            pass
    else:                                                            # what is under the dress
        cv, fv, uv, am, pp = [], [], [], [], []
        m, k = 150, 60
        wz = h.at("upperleg01.L")[2] + 0.13
        cx, cy = 0.0, h.at("spine05")[1] + 0.03
        path, d = [np.array([cx, cy, wz])], np.array([0, 0, -1.0])
        Lt = 3.4
        for i in range(m - 1):
            t = i / m
            ang = -1.9 * math.sin(t * 5.4 + 0.2) * t ** 0.5
            d = np.array([0.55 * math.sin(t * 6.2) * t ** 0.4, -math.sin(ang) * 0.9, -math.cos(ang)])
            d /= np.linalg.norm(d)
            path.append(path[-1] + d * Lt / m)
        path = np.array(path)
        tg = np.gradient(path, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        x_ = np.array([1.0, 0, 0])
        for i in range(m):
            t = i / (m - 1)
            a_ = x_ - tg[i] * (x_ @ tg[i])
            a_ /= np.linalg.norm(a_)
            b_ = np.cross(tg[i], a_)
            x_ = a_
            R = 0.150 * (1 - t) ** 0.72 * (1 + 0.28 * math.exp(-((t - 0.09) / 0.07) ** 2)) + 0.010
            for j in range(k + 1):
                a = 2 * math.pi * j / k
                cv.append(path[i] + (a_ * math.cos(a) * 1.08 + b_ * math.sin(a) * 0.86) * R)
                uv.append((13.0 * j / k, t * 46))
                am.append(a_ * 0.20 * t ** 1.4 + b_ * 0.10 * t ** 1.4)
                pp.append(-t * 5.2)
        for i in range(m - 1):
            for j in range(k):
                fv.append((i * (k + 1) + j, i * (k + 1) + j + 1, (i + 1) * (k + 1) + j + 1, (i + 1) * (k + 1) + j))
        luv = [uv[q] for f in fv for q in f]
        ta = mesh("tail", cv, fv, tail_mat(), True, uvs=luv)
        sway(ta, am, pp)
        # the fin: two torn, see-through lobes
        fg = N("fin")
        s_ = fg.node("TexCoord").outputs["UV"]
        ribs = fg.ramp(fg.noise(fg.node("Mapping", {"Vector": s_, "Scale": (26, 1.2, 1)}).outputs[0], 2, 4), [(0.40, 0.0), (0.60, 1.0)])
        edge = fg.node("SeparateXYZ", {0: s_}).outputs[1]
        hole = fg.math("GREATER_THAN", fg.math("ADD", edge, fg.math("MULTIPLY", fg.noise(fg.node("Mapping", {"Vector": s_, "Scale": (9, 3, 1)}).outputs[0], 1.6, 4), 0.75)), 1.22)
        pr = fg.node("BsdfPrincipled", {"Base Color": fg.mix(ribs, (0.012, 0.035, 0.030), (0.10, 0.17, 0.10)), "Roughness": 0.25, "Transmission Weight": 0.0})
        tl_ = fg.node("BsdfTranslucent", {"Color": (0.10, 0.20, 0.14)})
        m1 = fg.node("MixShader", {0: 0.45, 1: pr.outputs[0], 2: tl_.outputs[0]})
        m2 = fg.node("MixShader", {0: hole, 1: m1.outputs[0], 2: fg.node("BsdfTransparent").outputs[0]})
        fg.t.links.new(m2.outputs[0], fg.out.inputs[0])
        e0, dd, aa = path[-8], tg[-4], x_
        V, F_, UV, AM, PH = [], [], [], [], []
        for sg in (-1, 1):
            k0 = len(V)
            for i in range(26):
                s1 = i / 25
                for j in range(18):
                    v1 = j / 17
                    an_ = sg * (0.12 + 0.95 * s1)
                    di = dd * math.cos(an_) + aa * math.sin(an_)
                    ln = 0.62 * (0.55 + 0.45 * math.sin(s1 * 2.6 + 0.4)) * v1
                    b_ = np.cross(dd, aa)
                    V.append(e0 + di * ln + b_ * 0.05 * math.sin(v1 * 5 + s1 * 6) * v1)
                    UV.append((s1 + (sg > 0), v1))
                    AM.append((x_ * 0.20 + b_ * 0.16) * (1 + 0.5 * v1))
                    PH.append(-5.2 - v1 * 1.1)
            F_ += [(k0 + i * 18 + j, k0 + i * 18 + j + 1, k0 + (i + 1) * 18 + j + 1, k0 + (i + 1) * 18 + j) for i in range(25) for j in range(17)]
        fi = mesh("fin", V, F_, fg.m, True, uvs=[UV[q] for f in F_ for q in f])
        sway(fi, AM, PH)
        return finish("mae_under")
    r_ = finish("mae_" + kind, save=False)
    # everything in one frame of reference: the water at z = 0. What rises (skin, dress, eyes) hangs from "up"; the hair has its own knob
    up = bpy.data.objects.new("up", None)
    kit.link(up, r_)
    for o in list(r_.children):
        if o is not up and o.type != "CURVES":
            o.parent = up
    up.location = (0, 0, -lev)
    ho.location = (0, 0, -lev)
    return save(r_)


RAI = {**MIX("male", "young", (0.38, 0.32, 0.30)), U + "male-young-averagemuscle-averageweight": 1}
FEAR = {EX + "eyebrows-left-inner-up": 0.9, EX + "eyebrows-right-inner-up": 0.9, EX + "eye-left-opened-up": 1.0, EX + "eye-right-opened-up": 1.0, EX + "mouth-open": 0.30, EX + "mouth-retraction": 0.3}
SHUT = {EX + "eye-left-closure": 1.0, EX + "eye-right-closure": 1.0}


def garlic(name="alho", string=True):
    """A head of garlic. Origin at its base, stem up (z)."""
    g = N("garlic")
    p = g.obj()
    st = g.noise(g.node("Mapping", {"Vector": p, "Scale": (1, 1, 0.12)}).outputs[0], 260, 4, 0.6)
    z = g.node("SeparateXYZ", {0: p}).outputs[2]
    c = g.mix(st, (0.62, 0.55, 0.45), (0.86, 0.81, 0.72))
    c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(g.node("Mapping", {"Vector": p, "Scale": (1, 1, 0.15)}).outputs[0], 90, 4), [(0.45, 0.0), (0.62, 0.85)]), g.ramp(z, [(0.006, 1.0), (0.034, 0.25)])), c, (0.30, 0.085, 0.16))
    g.bsdf(c, 0.42, 0.0, g.bump(st, 0.5, 0.0012), Subsurface_Weight=0.15, Coat_Weight=0.15)
    n, m = 96, 40
    V = []
    for i in range(m):
        t = i / (m - 1)
        zc = 0.044 * t if t < 0.8 else 0.0352 + (t - 0.8) * 0.13
        b = math.sin(math.pi * min(1, t / 0.80) ** 0.72) ** 0.62 if t < 0.8 else 0
        for j in range(n):
            a = 2 * math.pi * j / n
            lobe = abs(math.sin(a * 3.5 + 0.3)) ** 0.55
            R = 0.0265 * max(b, 0.0) * (0.86 + 0.16 * lobe) + 0.0042 * (1 + 0.25 * math.sin(a * 5)) * min(1, max(0, t - 0.2) * 3) * (1 if t > 0.5 else 0.6)
            V.append((R * math.cos(a) * (1 + .04 * math.sin(a)), R * math.sin(a), zc))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    o = mesh(name, V, F, g.m, True)
    kit.link(o) if o.name not in bpy.context.scene.objects else None
    rm = plain("root", (0.30, 0.23, 0.15), 0.9)
    r = np.random.default_rng(1)
    hair("roots", np.array([[(0.005 * math.cos(a) * (1 + t), 0.005 * math.sin(a) * (1 + t), 0.001 - 0.004 * t) for t in np.linspace(0, 1, 5)] for a in r.uniform(0, 6.28, 30)]), rm, 3, 0.0012, 0.00016, 2, 0, 0.0003).parent = o
    return o


def braco():
    """Raimundo's forearm with the garlic tied to the wrist. Origin at the wrist; hand towards +y, back of the hand up (z)."""
    kit.reset()
    h = Human(RAI, 1.74)
    h.pose(resolve_hands(h, {}, {**curl("R", 0.30, 0.25)}))
    idx = [i for i in by_bones(h, ("lowerarm01.R", "lowerarm02.R", "wrist.R", "metacarpal", "finger", "upperarm02.R"), 0.4) if h.raw[i, 0] > 0]
    wr, el, kn = h.at("wrist.R"), h.at("lowerarm01.R"), h.at("finger3-1.R")
    k2, k5 = h.at("finger2-1.R"), h.at("finger5-1.R")
    y = (wr - el) / np.linalg.norm(wr - el)
    x = (k5 - k2) - y * np.dot(k5 - k2, y)
    x /= np.linalg.norm(x)
    B = np.stack([x, y, np.cross(x, y)])
    h.v = (h.v - wr) @ B.T
    h.raw = h.v.copy()
    sk = skin("rskin2", (0.30, 0.155, 0.090))
    u, f = h.faces(idx)
    bo = mesh("arm", h.v[u], f, sk, True)
    subsurf(bo, 2)
    bv = BVHTree.FromPolygons([Vector(q) for q in h.v[u]], f)
    sm = plain("twine", (0.40, 0.29, 0.16), 0.9, noise=0.4, scale=300, bump=0.5)
    top = None
    for w in range(4):                                               # turns of twine round the wrist
        pts = []
        for a in np.linspace(0, 2 * math.pi, 40, False):
            yy = -0.030 + w * 0.0030 + 0.003 * math.sin(a + w * 1.7)
            d = np.array([math.cos(a), 0, math.sin(a)])
            c = np.array([0, yy, 0]) + np.array([h.v[u][:, 0][abs(h.v[u][:, 1] - yy) < .01].mean(), 0, h.v[u][:, 2][abs(h.v[u][:, 1] - yy) < .01].mean()])
            hit = bv.ray_cast(Vector(c + d * 0.15), Vector(-d), 0.2)
            q = np.array(hit[0]) + d * 0.0010 if hit[0] is not None else c + d * 0.03
            pts.append(tuple(q))
            if top is None and a > math.pi / 2 - 0.08:
                top = q.copy()
        tube("tw%d" % w, pts, 0.00125, sm, res=3, cyclic=True)
    ga = garlic()
    ga.location = tuple(top + np.array([0.016, 0.0, 0.0225]))
    ga.rotation_euler = (math.radians(12), math.radians(-86), math.radians(14))
    for s, (ox, oy, oz) in enumerate(((0.030, 0.004, 0.002), (0.026, -0.012, 0.004))):
        q0 = top + np.array([0.0, 0.0, 0.0])
        tube("k%d" % s, [tuple(q0), tuple(q0 + [-.020, .006 * (1 - 2 * s), .016]), tuple(q0 + [-.026, 0, .024]), tuple(q0 + [-.034, -.014 + .03 * s, .012]), tuple(q0 + [-.044, -.026 + .05 * s, -.006])], 0.0011, sm, res=3)
    for w in range(3):
        c = np.array(ga.location) + np.array([-0.036 - 0.002 * w, 0.0, 0.002])
        tube("nk%d" % w, [tuple(c + np.array([0.0006 * math.sin(a), 0.0062 * math.cos(a), 0.0062 * math.sin(a)])) for a in np.linspace(0, 6.28, 16, False)], 0.0011, sm, res=3, cyclic=True)
    return finish("braco")


def raimundo(pose="stand"):
    """A young man in an old T-shirt and shorts. pose: stand, walk, water (arms floating out), hang (legs in the water, seen from below)."""
    kit.reset()
    p = {"upperleg01.L": [("y", -6)], "upperleg01.R": [("y", 6)], "upperarm01.L": [("y", -41)], "upperarm01.R": [("y", 41)], "lowerarm01.L": [("x", 12)], "lowerarm01.R": [("x", 12)]}
    if pose == "walk":
        p.update({"upperleg01.L": [("y", -6), ("x", 20)], "upperleg01.R": [("y", 6), ("x", -16)], "lowerleg01.R": [("x", -28)], "lowerleg01.L": [("x", -6)],
                  "upperarm01.L": [("y", -41), ("x", -16)], "upperarm01.R": [("y", 41), ("x", 18)], "lowerarm01.R": [("x", 26)]})
    if pose == "water":
        p.update({"upperarm01.L": [("y", -12), ("x", 26)], "upperarm01.R": [("y", 12), ("x", 26)], "lowerarm01.L": [("x", 20), ("z", -20)], "lowerarm01.R": [("x", 20), ("z", 20)], "neck02": [("x", -2)]})
    if pose == "hang":
        p.update({"upperleg01.L": [("y", -4), ("x", 12)], "upperleg01.R": [("y", 7), ("x", -10)], "lowerleg01.L": [("x", -22)], "lowerleg01.R": [("x", -34)],
                  "upperarm01.L": [("y", 10), ("x", 20)], "upperarm01.R": [("y", -10), ("x", 20)]})
    hands = {**curl("R", .3, .3), **curl("L", .3, .3)}
    def make(T):
        q = Human(T, 1.74)
        q.pose(resolve_hands(q, p, hands))
        return q
    h = make(RAI)
    ey = [h.raw[group("joint-%s-eye" % s)].mean(0) for s in "lr"]
    mouth = world(h, h.raw[group("joint-mouth")].mean(0))
    sk = skin("rskin", (0.30, 0.155, 0.090), [(tuple(world(h, e + np.array([0, .02, -.010]))), 0.028, 0.35, (0.10, 0.045, 0.030)) for e in ey] + [(tuple(mouth + np.array([0, .05, 0])), 0.024, 0.40, (0.20, 0.075, 0.060))],
              stubble=None)
    if pose == "water":
        for nd in sk.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                nd.inputs["Coat Weight"].default_value, nd.inputs["Coat Roughness"].default_value = 0.14, 0.22
    arms = set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"), 0.5).tolist())
    nz, hip = h.head["neck01"][2], h.head["upperleg01.L"][2]
    kn = h.head["lowerleg01.L"][2]
    bare = set(verts_where(h, lambda r: (r[:, 2] > nz - 0.06) & (np.abs(r[:, 0]) < 0.10)).tolist()) | set(by_bones(h, ("upperarm02", "lowerarm", "wrist", "metacarpal", "finger"), 0.25).tolist())         | set(verts_where(h, lambda r: r[:, 2] < kn + 0.14).tolist())
    talk = {**RAI, EX + "mouth-open": 0.30, EX + "eye-left-opened-up": 0.8, EX + "eye-right-opened-up": 0.8, EX + "eyebrows-left-inner-up": 0.7, EX + "eyebrows-right-inner-up": 0.7}
    bare_body(h, sk, bare, [("fear", make({**RAI, **FEAR})), ("shut", make({**RAI, **SHUT})), ("talk", make(talk))], 2 if pose == "water" else 1)
    eyes(h, eye_mat("reye", (0.075, 0.035, 0.015), (0.66, 0.62, 0.57)))
    sh = cloth_mat("tshirt", (0.27, 0.22, 0.14), 0.8 if pose in ("water", "hang") else 0.0, 700, dirt=(0.10, 0.075, 0.045), z0=0.7, z1=1.1)
    so = cloth_mat("shorts", (0.045, 0.060, 0.085), 0.8 if pose in ("water", "hang") else 0.0, 600)
    up = set(by_bones(h, ("upperarm01",), 0.35).tolist())
    top = sorted((set(verts_where(h, lambda r: (r[:, 2] > hip - 0.02) & (r[:, 2] < nz + 0.022)).tolist()) - arms) | up)
    garment(h, top, lambda r: 0.013 + 0.010 * np.clip((1.25 - r[:, 2]) / 0.4, 0, 1), sh, 3, 0.0050, (13, 13, 10), 18, "tshirt")
    legs = [i for i in verts_where(h, lambda r: (r[:, 2] < hip + 0.10) & (r[:, 2] > kn + 0.055)) if i not in arms]
    garment(h, legs, lambda r: 0.016 + 0.030 * np.clip((hip - r[:, 2]) / 0.35, 0, 1), so, 4, 0.0055, it=16, name="shorts")
    # short black hair, eyebrows
    hm = hair_mat("rhair", (0.016, 0.012, 0.010), 0.30)
    ro, nr = scalp_roots(h, 5200, 4, zmin=0.045, yface=0.060, ztop=0.112)
    r = np.random.default_rng(3)
    st = []
    c = h.at("head")
    for a, nn in zip(ro, nr):
        z = np.clip((a[2] - c[2] - 0.06) / 0.08, 0, 1)
        d = nn * (0.75 + 0.2 * z) + np.array([0.25, 0.25 * z, -0.75 * (1 - z)]) + r.normal(0, 0.16, 3)
        if pose == "water":
            d = nn * 0.25 + np.array([0.05, 0.75 * z, -0.6]) + r.normal(0, 0.14, 3)
        d /= np.linalg.norm(d)
        ln = 0.011 + 0.018 * z - 0.006 * (a[1] - c[1] > 0.07)
        st.append([a + d * ln * t - np.array([0, 0, 0.010 * z]) * t * t for t in np.linspace(0, 1, 6)])
    hair("rh", np.array(st), hm, 5, 0.0018, 0.00009, 2, 0.35, 0.0004)
    bv = bvh_of(h)
    R = np.array([list(q)[:3] for q in h.M["head"]])[:3]
    for s, e in zip((-1, 1), ey):
        st = []
        for _ in range(190):
            x = r.uniform(-1, 1)
            q = np.array([e[0] + x * 0.022, h.head["head"][1] + 0.3, e[2] + 0.0190 + 0.0035 * (1 - x * x) + r.uniform(-1, 1) * 0.0026 * (1.05 - 0.75 * max(0, x * s))])
            hit = bv.ray_cast(Vector(world(h, q)), Vector(R @ np.array([0, -1.0, 0])), 0.4)
            if hit[0] is None:
                continue
            a, nn = np.array(hit[0]), np.array(hit[1])
            d = R @ np.array([s * 0.9, 0.05, 0.12]) + r.normal(0, 0.16, 3)
            st.append([a + (d * t + nn * (0.35 * t - 0.4 * t * t)) * 0.0085 for t in np.linspace(0, 1, 5)])
        hair("brow", np.array(st), hm, 2, 0.0010, 0.00008, 5 + s, 0.3, 0.0002)
    if pose in ("stand", "walk"):                                    # the garlic is on his left wrist
        sm = plain("twine", (0.40, 0.29, 0.16), 0.9)
        w, e = h.at("wrist.L"), h.at("lowerarm01.L")
        d = (e - w) / np.linalg.norm(e - w)
        q = w + d * 0.03
        a_ = np.cross(d, [0, 1.0, 0])
        a_ /= np.linalg.norm(a_)
        b_ = np.cross(d, a_)
        for k in range(3):
            tube("tw", [tuple(q + d * 0.004 * k + (a_ * math.cos(t) * 0.027 + b_ * math.sin(t) * 0.032)) for t in np.linspace(0, 6.28, 20, False)], 0.0018, sm, res=3, cyclic=True)
        ga = garlic()
        ga.location = tuple(q + np.array([-0.030, 0.010, -0.010]))
        ga.rotation_euler = (math.radians(170), math.radians(15), 0)
    return finish("raimundo_" + pose)


AVO = {**MIX("female", "old", (0.42, 0.28, 0.30)), U + "female-old-averagemuscle-averageweight": 1, EX + "eyebrows-left-inner-up": 0.55, EX + "eyebrows-right-inner-up": 0.55}


def avo():
    """The grandmother: grey hair in a bun, a printed dress, a shawl; right hand holds the lamp up."""
    kit.reset()
    p = {"upperarm01.L": [("y", -42)], "lowerarm01.L": [("x", 30)], "upperarm01.R": [("y", 42), ("x", 22)], "lowerarm01.R": [("x", 72), ("z", 14)], "spine03": [("x", -7)], "neck02": [("x", 3)], "head": [("x", 2)]}
    hands = {**curl("R", .85, .7), **curl("L", .35, .3)}
    def make(T):
        q = Human(T, 1.52)
        q.pose(resolve_hands(q, p, hands))
        return q
    h = make(AVO)
    ey = [h.raw[group("joint-%s-eye" % s)].mean(0) for s in "lr"]
    mouth = world(h, h.raw[group("joint-mouth")].mean(0))
    sk = skin("askin", (0.33, 0.185, 0.115), [(tuple(world(h, e + np.array([0, .02, -.010]))), 0.032, 0.55, (0.12, 0.055, 0.040)) for e in ey] + [(tuple(mouth + np.array([0, .05, 0])), 0.022, 0.40, (0.20, 0.085, 0.070))])
    # the lines of a long life
    for nd in list(sk.node_tree.nodes):
        if nd.type == "BUMP":
            t = sk.node_tree
            tc = t.nodes.new("ShaderNodeTexCoord")
            mp = t.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (20, 20, 40)
            t.links.new(tc.outputs["Object"], mp.inputs[0])
            nz_ = t.nodes.new("ShaderNodeTexNoise")
            nz_.inputs["Scale"].default_value, nz_.inputs["Detail"].default_value, nz_.inputs["Distortion"].default_value = 1.5, 5, 1.2
            t.links.new(mp.outputs[0], nz_.inputs["Vector"])
            b2 = t.nodes.new("ShaderNodeBump")
            b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.42, 0.004
            t.links.new(nz_.outputs[0], b2.inputs["Height"])
            t.links.new(b2.outputs[0], nd.inputs["Normal"])
    arms = set(by_bones(h, ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"), 0.5).tolist())
    nz = h.head["neck01"][2]
    bare = set(verts_where(h, lambda r: (r[:, 2] > nz - 0.06) & (np.abs(r[:, 0]) < 0.10)).tolist()) | set(by_bones(h, ("lowerarm", "wrist", "metacarpal", "finger"), 0.25).tolist())
    talk = {**AVO, EX + "mouth-open": 0.38}
    bare_body(h, sk, bare, [("talk", make(talk)), ("shut", make({**AVO, **SHUT})), ("frown", make({**AVO, EX + "eyebrows-left-down": 0.8, EX + "eyebrows-right-down": 0.8, EX + "eye-left-opened-up": 0.5, EX + "eye-right-opened-up": 0.5}))], 2)
    eyes(h, eye_mat("aeye", (0.060, 0.035, 0.020), (0.60, 0.55, 0.48), 0.17, 0.12))
    g = N("chita")                                                   # small flowers on dark blue
    q = g.obj()
    vo = g.node("TexVoronoi", {"Vector": q, "Scale": 26.0, "Randomness": 0.75})
    dist, col = vo.outputs[0], vo.outputs[1]
    fl = g.ramp(dist, [(0.20, 1.0), (0.26, 0.0)])
    c = g.mix(fl, (0.030, 0.034, 0.075), g.mix(g.node("SeparateXYZ", {0: col}).outputs[0], (0.55, 0.12, 0.09), (0.62, 0.46, 0.16)))
    c = g.mix(g.ramp(dist, [(0.06, 1.0), (0.09, 0.0)]), c, (0.65, 0.58, 0.40))
    g.bsdf(g.mix(1.0, c, g.ramp(g.noise(q, 4, 5), [(0.3, 0.55), (0.7, 1.05)]), "MULTIPLY"), 0.85, 0.0, g.bump(g.noise(q, 600, 1), 0.3, 0.0005))
    slv = set(by_bones(h, ("upperarm01", "upperarm02"), 0.35).tolist())
    top = sorted((set(verts_where(h, lambda r: (r[:, 2] > 0.70) & (r[:, 2] < nz + 0.016)).tolist()) - arms) | slv)
    garment(h, top, lambda r: 0.022 + 0.014 * np.clip((1.12 - r[:, 2]) / 0.2, 0, 1), g.m, 3, 0.0050, (13, 13, 10), 34, "dress")
    tb = bvh_of(h, [i for i in range(13380) if i not in arms])
    zs = np.linspace(0.92, 0.16, 40)
    v, f = ring_tube(lambda z: np.array([0, 0.02, z]), np.array([1., 0, 0]), np.array([0, 1., 0]), tb, zs, 120, 0.018, lambda z: (0.92 - z) * 0.16, 0.06)
    an, zz = np.tile(np.linspace(0, 6.283, 120, False), 40), np.repeat(zs, 120)
    rd = 0.022 * np.sin(an * 12 + np.sin(zz * 5)) * np.clip((0.92 - zz) / 0.4, 0, 1)
    v[:, 0] += np.cos(an) * rd
    v[:, 1] += np.sin(an) * rd
    subsurf(mesh("skirt", v, f, g.m, True), 1)
    # hair: drawn back into a bun
    hm = hair_mat("ahair", (0.42, 0.40, 0.38), 0.35, (0.46, 0.44, 0.42))
    bun = world(h, h.head["head"] + np.array([0, -0.100, 0.085]))
    ro, nr = scalp_roots(h, 2600, 4, zmin=0.045, yface=0.055, ztop=0.104)
    bv = bvh_of(h)
    r = np.random.default_rng(3)
    st = []
    for a, nn in zip(ro, nr):
        path = [a]
        for i in range(1, 14):
            t = i / 13
            q = a * (1 - t) + bun * t
            loc, no, _, _ = bv.find_nearest(Vector(q))
            q = np.array(loc) + np.array(no) * (0.004 + 0.012 * math.sin(math.pi * t))
            path.append(q * (1 - t ** 6) + bun * t ** 6)
        st.append(path)
    hair("ah", np.array(st), hm, 5, 0.0018, 0.00011, 2, 0.2, 0.0004)
    cu = []
    for _ in range(420):
        a0, e, w = r.uniform(0, 6.28), r.uniform(-1, 1), r.uniform(0.7, 1.0)
        ax = r.normal(0, 1, 3)
        ax /= np.linalg.norm(ax)
        b1 = np.cross(ax, [0.3, 0.5, 0.8])
        b1 /= np.linalg.norm(b1)
        b2 = np.cross(ax, b1)
        cu.append([bun + np.array([0, -0.022, 0]) + (b1 * math.cos(a0 + t) + b2 * math.sin(a0 + t)) * 0.034 * w for t in np.linspace(0, 3.4, 14)])
    hair("bun", np.array(cu), hm, 6, 0.0022, 0.00012, 4, 0.2, 0.0006)
    # a white kerchief tied behind, gold drops in the ears
    hz, hy = h.head["head"][2], h.head["head"][1]
    kc = verts_where(h, lambda r: (r[:, 2] > hz + 0.030) & (r[:, 2] > hz + 0.106 + 0.62 * (r[:, 1] - hy - 0.030)) & (np.abs(r[:, 0]) < 0.10) & ~((np.abs(r[:, 0]) > 0.062) & (r[:, 2] < hz + 0.074) & (r[:, 1] > hy - 0.018)))
    gk = N("lenco")
    vk = gk.node("TexVoronoi", {"Vector": gk.obj(), "Scale": 62.0, "Randomness": 0.25}).outputs[0]
    gk.bsdf(gk.mix(gk.ramp(vk, [(0.22, 1.0), (0.27, 0.0)]), (0.42, 0.045, 0.035), (0.78, 0.70, 0.58)), 0.85, 0.0, gk.bump(gk.noise(gk.obj(), 600, 1), 0.3, 0.0005))
    km = gk.m
    garment(h, kc, 0.031, km, 6, 0.0022, (26, 26, 20), 10, "lenco", 0.0015)
    kn = world(h, h.head["head"] + np.array([0, -0.112, 0.030]))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.015, location=kn)
    bpy.context.object.data.materials.append(km)
    for s in (-1, 1):
        er = h.raw[:13380]
        lob = er[(er[:, 0] * s > 0.066) & (er[:, 2] > hz + 0.005) & (er[:, 2] < hz + 0.05)]
        if len(lob):
            lo_ = world(h, lob[np.argmin(lob[:, 2])])
            au = plain("ouro", (0.80, 0.52, 0.16), 0.18, 1.0)
            tube("brinco", [tuple(lo_ + np.array([s * .002, 0.0085 * math.cos(a), -0.008 + 0.0085 * math.sin(a)])) for a in np.linspace(0, 6.28, 18, False)], 0.0011, au, res=4, cyclic=True)
    hd = bpy.data.objects.new("mao", None)                           # where the lamp hangs
    kit.link(hd)
    hd.location = tuple(h.at("finger3-2.R") * 0.6 + h.at("finger2-2.R") * 0.4)
    return finish("avo")


def finish(name, save=True):
    root = bpy.data.objects.new(name, None)
    sc = bpy.context.scene
    obs = [o for o in sc.objects if o.parent is None]
    kit.link(root)
    for o in obs:
        o.parent = root
    return globals()["save"](root) if save else root


def save(root):
    p = os.path.join(LIB, root.name + ".blend")
    bpy.data.libraries.write(p, {*bpy.context.scene.objects}, compress=True)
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
