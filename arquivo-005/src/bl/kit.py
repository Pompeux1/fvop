"""Small toolbox over bpy: meshes, procedural materials, lights, camera, render settings (Cycles on the CPU)."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
TEX = os.path.join(ROOT, "assets/tex")
os.makedirs(TEX, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.03, 0.05, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    bpy.context.scene.world = w


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def mesh(name, verts, faces, mat=None, smooth=False, uvs=None, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    if uvs is not None:
        lay = me.uv_layers.new(name="uv")
        lay.data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link(ob, parent)


def box(name, a, b, mat=None, bevel=0.0, parent=None, seg=2):
    (x0, y0, z0), (x1, y1, z1) = a, b
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    h = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    v = [(sx * h[0], sy * h[1], sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, v, f, mat, parent=parent)
    ob.location = c
    if bevel:
        m = ob.modifiers.new("b", "BEVEL")
        m.width, m.segments = bevel, seg
        ob.data.polygons.foreach_set("use_smooth", [True] * 6)
        n = ob.modifiers.new("n", "WEIGHTED_NORMAL")
        n.keep_sharp = True
    return ob


def lathe(name, prof, mat=None, n=48, parent=None, sx=1.0, sy=1.0, cap=False):
    """Revolve (radius, z) pairs around z."""
    v, f = [], []
    for r, z in prof:
        for k in range(n):
            a = 2 * math.pi * k / n
            v.append((r * math.cos(a) * sx, r * math.sin(a) * sy, z))
    for i in range(len(prof) - 1):
        for k in range(n):
            f.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if cap:
        f.append(tuple(range(n))[::-1])
        f.append(tuple((len(prof) - 1) * n + k for k in range(n)))
    return mesh(name, v, f, mat, smooth=True, parent=parent)


def tube(name, pts, r, mat=None, parent=None, res=8, cyclic=False, radii=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, res, True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        sp.points[i].radius = radii[i] if radii else 1.0
    sp.use_endpoint_u, sp.order_u, sp.resolution_u, sp.use_cyclic_u = True, min(4, len(pts)), 12, cyclic
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    return link(ob, parent)


def empty(name="e", loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    return link(ob, parent)


# ============================================================================ materials
class N:
    """Node graph helper."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.n = self.t.nodes
        self.n.clear()
        self.out = self.n.new("ShaderNodeOutputMaterial")

    def node(self, kind, inputs=None, **attrs):
        nd = self.n.new("ShaderNode" + kind)
        for k, v in attrs.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            self.set(nd.inputs[k], v)
        return nd

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        nd = self.node("Math", {0: a, 1: b}, operation=op, use_clamp=clamp)
        return nd.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        nd = self.node("Mix", data_type="RGBA", blend_type=mode)
        ins = [s for s in nd.inputs if s.type == "RGBA"]
        self.set(nd.inputs[0], f)
        self.set(ins[0], a)
        self.set(ins[1], b)
        return [s for s in nd.outputs if s.type == "RGBA"][0]

    def ramp(self, f, stops):
        nd = self.node("ValToRGB", {0: f})
        e = nd.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c, 1)
        return nd.outputs[0]

    def pos(self):
        return self.node("NewGeometry").outputs["Position"]

    def obj(self):
        return self.node("TexCoord").outputs["Object"]

    def swiz(self, v, order):
        s = self.node("SeparateXYZ", {0: v})
        o = {"x": s.outputs[0], "y": s.outputs[1], "z": s.outputs[2], "0": 0.0}
        return self.node("CombineXYZ", {0: o[order[0]], 1: o[order[1]], 2: o[order[2]]}).outputs[0]

    def noise(self, v, scale, detail=4.0, rough=0.55, dist=0.0):
        nd = self.node("TexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        return nd.outputs[0]

    def bump(self, h, strength=0.3, dist=0.01, normal=None):
        i = {"Height": h, "Strength": strength, "Distance": dist}
        if normal:
            i["Normal"] = normal
        return self.node("Bump", i).outputs[0]

    def bsdf(self, color, rough, metal=0.0, normal=None, **extra):
        i = {"Base Color": color, "Roughness": rough, "Metallic": metal}
        if normal is not None:
            i["Normal"] = normal
        for k, v in extra.items():
            i[k.replace("_", " ")] = v
        b = self.node("BsdfPrincipled", i)
        self.t.links.new(b.outputs[0], self.out.inputs[0])
        return b


def plain(name, col, rough=0.5, metal=0.0, noise=0.0, scale=8.0, bump=0.0, **extra):
    g = N(name)
    v = g.obj()
    c, r, nr = col, rough, None
    if noise:
        k = g.noise(v, scale)
        c = g.mix(g.math("MULTIPLY", k, 1.0), tuple(x * (1 - noise) for x in col), tuple(min(1, x * (1 + noise * 0.6)) for x in col))
        r = g.math("ADD", rough - 0.12, g.math("MULTIPLY", k, 0.24))
    if bump:
        nr = g.bump(g.noise(v, scale * 6), bump, 0.004)
    g.bsdf(c, r, metal, nr, **extra)
    return g.m


def tiles(name, order, size=0.15, col=(0.62, 0.66, 0.66), grout=(0.16, 0.15, 0.13), rough=0.10, var=0.06, dirt=0.6, z_dirt=True, seam=0.003,
          band=None, cracked=0.0):
    """Glazed ceramic: every tile a little tilted and tinted, dark grout, grime that gathers low and in the joints."""
    g = N(name)
    p = g.pos()
    uv = g.swiz(p, order)
    br = g.node("TexBrick", {"Vector": uv, "Color1": (0, 0, 0), "Color2": (1, 1, 1), "Mortar": (0.5, 0.5, 0.5), "Scale": 1.0, "Mortar Size": seam,
                             "Mortar Smooth": 0.25, "Bias": 0.0, "Brick Width": size, "Row Height": size}, offset=0.0, squash=1.0)
    tint, joint = br.outputs[0], br.outputs[1]
    c = g.mix(tint, tuple(x * (1 - var) for x in col), tuple(min(1, x * (1 + var)) for x in col))
    if band:
        z = g.node("SeparateXYZ", {0: p}).outputs[2]
        z0, z1, bc = band
        inside = g.math("MULTIPLY", g.math("GREATER_THAN", z, z0), g.math("LESS_THAN", z, z1))
        c = g.mix(inside, c, g.mix(tint, tuple(x * 0.85 for x in bc), bc))
    big = g.noise(p, 1.3, 6, 0.62)
    fine = g.noise(p, 11.0, 5, 0.6)
    grime = g.math("MULTIPLY", g.ramp(big, [(0.42, 0.0), (0.72, 1.0)]), dirt)
    if z_dirt:
        z = g.node("SeparateXYZ", {0: p}).outputs[2]
        low = g.ramp(g.math("ADD", z, g.math("MULTIPLY", fine, 0.35)), [(0.10, 1.0), (0.62, 0.0)])
        streak = g.noise(g.node("Mapping", {"Vector": p, "Scale": (9.0, 9.0, 0.7)}).outputs[0], 1.6, 4, 0.6)
        grime = g.math("ADD", grime, g.math("MULTIPLY", low, dirt * 0.9), True)
        grime = g.math("ADD", grime, g.math("MULTIPLY", g.ramp(streak, [(0.55, 0.0), (0.75, 1.0)]), dirt * 0.45), True)
    c = g.mix(g.math("MULTIPLY", grime, 0.75), c, (0.075, 0.062, 0.038))
    c = g.mix(joint, c, grout)
    r = g.math("ADD", rough, g.math("ADD", g.math("MULTIPLY", grime, 0.45), g.math("MULTIPLY", joint, 0.6)), True)
    r = g.math("ADD", r, g.math("MULTIPLY", fine, 0.07), True)
    # each tile leans a hair its own way: that is what makes a tiled wall glitter instead of mirror
    tilt = g.math("MULTIPLY", g.math("SUBTRACT", tint, 0.5), 1.0)
    sx = g.node("SeparateXYZ", {0: uv})
    lean = g.math("MULTIPLY", tilt, g.math("ADD", sx.outputs[0], sx.outputs[1]))
    h = g.math("ADD", g.math("MULTIPLY", joint, -0.0022), g.math("MULTIPLY", g.noise(p, 5.0, 2), 0.0016))
    h = g.math("ADD", h, g.math("MULTIPLY", lean, 0.012))
    g.bsdf(c, r, 0.0, g.bump(h, 0.9, 1.0), Specular_IOR_Level=0.55)
    return g.m


def wet_floor(name, size=0.30, col=(0.26, 0.27, 0.26), wet=0.5, center=None):
    g = N(name)
    p = g.pos()
    br = g.node("TexBrick", {"Vector": p, "Color1": (0, 0, 0), "Color2": (1, 1, 1), "Mortar": (0.5, 0.5, 0.5), "Scale": 1.0, "Mortar Size": 0.004,
                             "Mortar Smooth": 0.3, "Bias": 0.0, "Brick Width": size, "Row Height": size}, offset=0.0)
    tint, joint = br.outputs[0], br.outputs[1]
    speck = g.ramp(g.noise(p, 260.0, 2, 0.5), [(0.38, 0.55), (0.62, 1.25)])
    c = g.mix(tint, tuple(x * 0.9 for x in col), tuple(x * 1.08 for x in col))
    c = g.mix(1.0, c, speck, "MULTIPLY")
    c = g.mix(joint, c, (0.05, 0.045, 0.04))
    dirt = g.ramp(g.noise(p, 2.2, 7, 0.65), [(0.45, 0.0), (0.75, 0.7)])
    c = g.mix(dirt, c, (0.05, 0.042, 0.03))
    pud = g.math("ADD", g.noise(p, 1.15, 5, 0.52), wet - 0.5)
    if center:                                  # water gathers around some points
        for (cx, cy, r, k) in center:
            d = g.node("VectorMath", {0: p, 1: (cx, cy, 0.0)}, operation="DISTANCE").outputs[1]
            pud = g.math("ADD", pud, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("DIVIDE", d, r), True), k))
    w = g.ramp(pud, [(0.54, 0.0), (0.585, 1.0)])
    c = g.mix(w, c, g.mix(1.0, c, (0.42, 0.42, 0.44), "MULTIPLY"))
    r = g.math("ADD", 0.34, g.math("MULTIPLY", dirt, 0.25))
    r = g.math("ADD", g.math("MULTIPLY", r, g.math("SUBTRACT", 1.0, w)), g.math("MULTIPLY", w, 0.025))
    h = g.math("ADD", g.math("MULTIPLY", joint, -0.002), g.math("MULTIPLY", g.noise(p, 40.0, 3), 0.0006))
    h = g.math("MULTIPLY", h, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", w, 0.96)))
    g.bsdf(c, r, 0.0, g.bump(h, 0.9, 1.0), Specular_IOR_Level=0.6)
    return g.m


def paint(name, col, rough=0.45, wear=0.5, wear_col=(0.13, 0.11, 0.09), image=None, img_order=None, img_map=None):
    """Old enamel paint: chips along nothing in particular, runs, hand grime. image: an RGBA overlay in object space."""
    g = N(name)
    v = g.obj()
    k = g.noise(v, 3.0, 8, 0.7)
    chips = g.math("MULTIPLY", g.ramp(k, [(0.60, 0.0), (0.64, 1.0)]), wear)
    smear = g.ramp(g.noise(v, 1.4, 4), [(0.35, 0.70), (0.70, 1.12)])
    c = g.mix(1.0, col, smear, "MULTIPLY")
    c = g.mix(chips, c, wear_col)
    if image:
        im = bpy.data.images.load(image)
        uv = g.node("Mapping", {"Vector": g.swiz(v, img_order), "Location": img_map[0], "Scale": img_map[1]}).outputs[0]
        ti = g.node("TexImage", {"Vector": uv}, extension="CLIP", image=im)
        face = g.math("LESS_THAN", g.node("SeparateXYZ", {0: v}).outputs[0], 0.0)      # written on the outside only
        c = g.mix(g.math("MULTIPLY", ti.outputs[1], face), c, ti.outputs[0])
    r = g.math("ADD", rough, g.math("MULTIPLY", chips, 0.4), True)
    h = g.math("ADD", g.math("MULTIPLY", chips, -0.0015), g.math("MULTIPLY", g.noise(v, 90.0, 3), 0.0004))
    g.bsdf(c, r, 0.0, g.bump(h, 0.8, 1.0))
    return g.m


def emit(name, col, strength):
    g = N(name)
    e = g.node("Emission", {0: col, 1: strength})
    g.t.links.new(e.outputs[0], g.out.inputs[0])
    return g.m


def glass_mirror(name="mirror"):
    """An old mirror: silver eaten away at the edges, water spots, a faint film."""
    g = N(name)
    v = g.obj()
    spots = g.ramp(g.noise(v, 14.0, 6, 0.7), [(0.63, 0.0), (0.72, 1.0)])
    film = g.noise(v, 4.0, 5, 0.6)
    edge = g.node("Attribute", attribute_name="edge").outputs["Fac"]
    rot = g.ramp(g.math("ADD", edge, g.math("MULTIPLY", g.noise(v, 7.0, 7, 0.7), 0.9)), [(1.02, 0.0), (1.16, 1.0)]) if False else \
        g.ramp(g.math("MULTIPLY", g.math("ADD", edge, g.math("MULTIPLY", g.noise(v, 9.0, 7, 0.7), 0.9)), 0.6), [(0.70, 0.0), (0.80, 1.0)])
    bad = g.math("ADD", rot, g.math("MULTIPLY", spots, 0.12), True)
    gl = g.node("BsdfGlossy", {"Color": (0.80, 0.85, 0.84), "Roughness": g.math("MULTIPLY", g.ramp(film, [(0.5, 0.0), (0.9, 1.0)]), 0.03)})
    df = g.node("BsdfPrincipled", {"Base Color": (0.035, 0.03, 0.022), "Roughness": 0.4})
    mx = g.node("MixShader", {0: bad, 1: gl.outputs[0], 2: df.outputs[0]})
    g.t.links.new(mx.outputs[0], g.out.inputs[0])
    return g.m


def dirty_pane(name="pane"):
    """What is left of a mirror when its silver is an opening: rot at the edges, spots, a film of dust."""
    g = N(name)
    v = g.obj()
    edge = g.node("Attribute", attribute_name="edge").outputs["Fac"]
    rot = g.ramp(g.math("MULTIPLY", g.math("ADD", edge, g.math("MULTIPLY", g.noise(v, 9.0, 7, 0.7), 0.9)), 0.6), [(0.70, 0.0), (0.80, 1.0)])
    spots = g.ramp(g.noise(v, 16.0, 6, 0.7), [(0.64, 0.0), (0.72, 0.35)])
    film = g.math("MULTIPLY", g.ramp(g.noise(v, 3.0, 6, 0.65), [(0.45, 0.0), (0.85, 1.0)]), 0.07)
    a = g.math("ADD", g.math("ADD", rot, spots, True), g.math("ADD", film, 0.02), True)
    df = g.node("BsdfPrincipled", {"Base Color": g.mix(rot, (0.22, 0.24, 0.23), (0.035, 0.03, 0.022)), "Roughness": 0.5})
    tr = g.node("BsdfTransparent", {"Color": (0.86, 0.91, 0.90)})
    mx = g.node("MixShader", {0: a, 1: tr.outputs[0], 2: df.outputs[0]})
    g.t.links.new(mx.outputs[0], g.out.inputs[0])
    return g.m


CHROME = lambda: plain("chrome", (0.62, 0.63, 0.65), 0.17, 1.0, noise=0.12, scale=22)


# ============================================================================ lights, camera, render
def area(name, loc, rot, size, power, col=(1, 1, 1), parent=None, spread=math.pi):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color, l.spread = "RECTANGLE", size[0], size[1], power, col, spread
    ob = bpy.data.objects.new(name, l)
    ob.location, ob.rotation_euler = loc, rot
    ob.visible_camera = False
    ob.visible_glossy = False
    return link(ob, parent)


def spot(name, loc, target, power, angle=40, blend=0.5, col=(1, 1, 1), size=0.03, parent=None):
    l = bpy.data.lights.new(name, "SPOT")
    l.energy, l.spot_size, l.spot_blend, l.color, l.shadow_soft_size = power, math.radians(angle), blend, col, size
    ob = bpy.data.objects.new(name, l)
    ob.location = loc
    if target is not None:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return link(ob, parent)


def point(name, loc, power, col=(1, 1, 1), size=0.05, parent=None):
    l = bpy.data.lights.new(name, "POINT")
    l.energy, l.color, l.shadow_soft_size = power, col, size
    ob = bpy.data.objects.new(name, l)
    ob.location = loc
    return link(ob, parent)


def camera(fov=62, dof=None, fstop=2.8):
    c = bpy.data.cameras.new("cam")
    c.sensor_fit, c.angle = "VERTICAL", math.radians(fov)
    c.clip_start = 0.01
    if dof:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, dof, fstop
    ob = link(bpy.data.objects.new("cam", c))
    bpy.context.scene.camera = ob
    return ob


def aim(ob, loc, target, roll=0.0):
    ob.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()


def setup(w=648, h=1152, spp=24, bounces=5, fast=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = spp, True, 0.03, 8
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_input_passes, c.denoising_prefilter = "RGB_ALBEDO_NORMAL", "FAST"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = bounces, 3, 4, 3, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.sample_clamp_direct = 3.0, 0.0
    c.blur_glossy = 0.6
    c.use_light_tree = True
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "16"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.exr_codec = "ZIP"
    s.render.threads_mode = "AUTO"
    s.view_settings.view_transform = "Standard"
    return s


def render(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ============================================================================ baking the procedural surfaces
def _bsdf(m):
    return [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]


def bake(m, order, a, b, ppm=420):
    """Turn a position-driven material into three pictures (colour, roughness, height) covering the plane a..b (metres in the
    two axes of `order`), then rebuild it from them: same look, half the render time."""
    s = bpy.context.scene
    size = (int((b[0] - a[0]) * ppm), int((b[1] - a[1]) * ppm))
    ax = ["xyz".index(c) for c in order[:2]]
    third = [i for i in range(3) if i not in ax][0]
    pts = []
    for u, v in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])):
        p = [0.0, 0.0, 0.0]
        p[ax[0]], p[ax[1]], p[third] = u, v, 0.0
        pts.append(p)
    ob = mesh("bake", pts, [(0, 1, 2, 3)], m, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    nt = m.node_tree
    bs = _bsdf(m)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    bump = bs.inputs["Normal"].links[0].from_node if bs.inputs["Normal"].links else None
    src = [("col", bs.inputs["Base Color"]), ("rough", bs.inputs["Roughness"])] + ([("height", bump.inputs["Height"])] if bump else [])
    ims = {}
    tn = nt.nodes.new("ShaderNodeTexImage")
    nt.nodes.active = tn
    s.render.engine = "CYCLES"
    keep = (s.cycles.samples, s.cycles.use_denoising)
    s.cycles.samples, s.cycles.use_denoising = 1 if ppm > 600 else 4, False
    for o in s.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    hidden = [o for o in s.objects if o is not ob and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    for name, sock in src:
        if sock.links:
            nt.links.new(sock.links[0].from_socket, em.inputs[0])
        else:
            for l in list(em.inputs[0].links):
                nt.links.remove(l)
            v = sock.default_value
            em.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
        im = bpy.data.images.new("%s_%s" % (m.name, name), size[0], size[1], float_buffer=True, is_data=True)
        tn.image = im
        bpy.ops.object.bake(type="EMIT", margin=2)
        im.pack()
        ims[name] = im
    for o in hidden:
        o.hide_render = False
    s.cycles.samples, s.cycles.use_denoising = keep
    bpy.data.objects.remove(ob)
    g = N(m.name + "_b")
    uv = g.node("Mapping", {"Vector": g.swiz(g.pos(), order), "Location": (-a[0] / (b[0] - a[0]), -a[1] / (b[1] - a[1]), 0),
                            "Scale": (1 / (b[0] - a[0]), 1 / (b[1] - a[1]), 1)}).outputs[0]
    tx = {k: g.node("TexImage", {"Vector": uv}, image=i, extension="EXTEND").outputs[0] for k, i in ims.items()}
    nr = g.bump(tx["height"], bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value) if bump else None
    g.bsdf(tx["col"], tx["rough"], bs.inputs["Metallic"].default_value, nr, Specular_IOR_Level=bs.inputs["Specular IOR Level"].default_value)
    for o in bpy.data.objects:
        if o.type == "MESH":
            for sl in o.material_slots:
                if sl.material == m:
                    sl.material = g.m
    return g.m


def light_groups(names):
    vl = bpy.context.view_layer
    for n in names:
        vl.lightgroups.add(name=n)


# ============================================================================ film passes
def group_of(ob, name):
    ob.lightgroup = name


def film(groups, w=648, h=1152, spp=6, dof=False):
    """Every group of lamps on its own layer (they are dimmed later, frame by frame), plus depth, motion, albedo, normal."""
    s = setup(w, h, spp)
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    vl = bpy.context.view_layer
    for g in groups:
        if g not in [x.name for x in vl.lightgroups]:
            vl.lightgroups.add(name=g)
    vl.use_pass_z = vl.use_pass_vector = True
    vl.cycles.denoising_store_passes = True
    s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    s.render.image_settings.color_depth = "16"
    s.render.image_settings.exr_codec = "ZIP"
    return s


def key(ob, frame, *props):
    for p in props:
        ob.keyframe_insert(p, frame=frame)


def linear():
    """Straight lines between keys: the curve is put back by the interpolator, from the motion vectors."""
    for a in bpy.data.actions:
        fcs = []
        if hasattr(a, "fcurves"):
            fcs = list(a.fcurves)
        else:
            for l in a.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        fcs += list(cb.fcurves)
        for f in fcs:
            for k in f.keyframe_points:
                k.interpolation = "LINEAR"
