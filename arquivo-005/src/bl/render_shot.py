"""blender side: python render_shot.py KIND SHOT [--look n]   (--look: n small frames for judging the picture)"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import types  # noqa: E402

for m in ("numba", "OpenEXR"):                      # the shot list only needs the maths of film.py
    if m not in sys.modules:
        x = types.ModuleType(m)
        x.njit = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
        x.prange, x.set_num_threads = range, lambda n: None
        sys.modules[m] = x
import bpy  # noqa: E402
import kit  # noqa: E402
import shots  # noqa: E402

KEYS = os.environ.get("KEYS", "/tmp/claude-0/s/680331245458/scratchpad/keys")


def main(kind, name, look=0):
    F = shots.FILMS[kind]()
    s = [q for q in F["S"] if q["name"] == name][0]
    ks = s["ks"]
    d = os.path.join(KEYS, "look" if look else "", kind + "_" + name)
    os.makedirs(d, exist_ok=True)
    if look:
        off = s.get("off", 0.0)
        ts = [s["t0"] + (s["t1"] - s["t0"]) * f for f in ([0.5] if look == 1 else [0.06 + 0.88 * i / (look - 1) for i in range(look)])]
        ts = sorted(ts[:len(ts) - len(s.get("pairs", []))] + [min(p + 0.15, s["t1"]) for p in s.get("pairs", [])])[:max(look, 1)]
        if os.environ.get("AT"):
            ts = [float(x) for x in os.environ["AT"].split(",")]
        ks = [t - off for t in ts]
        for f in os.listdir(d):
            os.remove(d + "/" + f)
        open(d + "/ts", "w").write(" ".join("%.4f" % t for t in ts))
    done = lambda i: os.path.exists(d + "/k%04d.exr" % i) or os.path.exists(d + "/k%04d.npz" % i)
    if not look and all(done(i) for i in range(len(ks))):
        return
    kit.reset()
    move = s["stage"]()
    w, h = (324, 576) if look else (648, 1152)
    dof = s.get("dof")
    cam = kit.camera(50, *(dof if dof else (None,)))
    sc = kit.film(list(s["groups"]), w, h, 8 if look else s.get("spp", 6))
    known = {g.name for g in bpy.context.view_layer.lightgroups}
    for o in bpy.context.scene.objects:
        if o.lightgroup and o.lightgroup not in known:
            print("LOST LIGHTGROUP", o.name, o.lightgroup)
    # what jumps in and out of the picture
    ghosts = [o for r in bpy.context.scene.objects if r.type == "EMPTY" and r.name.startswith("loira") and r.parent is None for o in r.children_recursive]
    for i, t in enumerate(ks):
        c = s["cam"](t)
        kit.aim(cam, c[0], c[1], c[2])
        import math
        cam.data.angle = math.radians(c[3])
        kit.key(cam, i, "location", "rotation_quaternion")
        cam.data.keyframe_insert("lens", frame=i)
        if len(c) > 4:
            cam.data.dof.focus_distance = c[4]
            cam.data.dof.keyframe_insert("focus_distance", frame=i)
        if move:
            for ob, p in move(t):
                if hasattr(ob, "keyframe_insert"):
                    ob.keyframe_insert(p, frame=i)
        if "vis" in s:
            for o in ghosts:
                o.hide_render = not s["vis"](t)
                o.keyframe_insert("hide_render", frame=i)
    kit.linear()
    for i, t in enumerate(ks):
        if done(i):
            continue
        a = time.time()
        sc.frame_set(i)
        kit.render(d + "/_tmp.exr")
        os.replace(d + "/_tmp.exr", d + "/k%04d.exr" % i)
        print("KEY %s %s %d/%d %.1fs" % (kind, name, i + 1, len(ks), time.time() - a), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[4]) if len(sys.argv) > 4 else 0)
