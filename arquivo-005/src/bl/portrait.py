"""The photograph on the wall: Maria Augusta as she was, and as she is. Same chair, same light."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import chars  # noqa: E402
import kit  # noqa: E402

for tag, who in [q for q in (("alive", "alive"), ("dead", "loira")) if q[0] in (sys.argv[1:] or ("alive", "dead"))]:
    kit.reset()
    r = chars.load(who)
    r.rotation_euler = (0, 0, 0.18 if tag == "alive" else 0.05)
    import bpy
    dk = chars.cloth_mat("mourning", (0.030, 0.026, 0.024), 0, 600)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.name.split(".")[0] in ("dress", "sleeveL", "sleeveR", "placket"):
            o.data.materials[0] = dk
    g = kit.N("bg")
    p = g.pos()
    g.bsdf(g.mix(g.noise(p, 1.4, 5), (0.05, 0.05, 0.05), (0.22, 0.22, 0.22)), 0.9)
    kit.box("bg", (-3, -1.4, -1), (3, -1.3, 4), g.m)
    a = kit.area("k", (1.0, 1.3, 2.25), (0, 0, 0), (0.7, 0.7), 26)
    a.rotation_euler = (0.75, 0, 2.48)
    kit.area("f", (-1.6, 1.4, 1.4), (1.3, 0, -2.3), (0.8, 0.8), 4)
    kit.area("r", (-0.8, -1.0, 2.2), (-0.9, 0, -0.6), (0.3, 0.3), 14)
    kit.point("bgl", (0.5, -0.9, 1.3), 5)
    kit.area("hl", (0.9, -0.7, 2.3), (0.9, 0, 2.2), (0.3, 0.3), 22)
    cam = kit.camera(20)
    kit.setup(560, 774, 40)
    kit.aim(cam, (0, 1.55, 1.56), (0, 0, 1.515))
    kit.render(os.path.join(kit.TEX, "_p_%s.exr" % tag))
