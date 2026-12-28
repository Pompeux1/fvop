"""The two previews, shot by shot. Camera and light are plain functions of time (used by Blender for the keys and again
by the compositor); the stage of each shot is built by a function that only runs inside Blender.

A shot: name, t0, t1, ks (times of the keys), stage(S) -> move(t) for things that move, cam(t) -> loc, target, roll, fov,
lamps(t) -> {group: gain}, and options for the compositor."""
import math
import types

import numpy as np

import tl
from film import ease, smooth, wob

A = np.array


def freeze(f, memo=None):
    """A copy of a function that keeps today's values of the variables around it (t0 and t1 move on from shot to shot)."""
    memo = {} if memo is None else memo
    if not isinstance(f, types.FunctionType) or not f.__closure__:
        return f
    if f in memo:
        return memo[f]
    cells = tuple(types.CellType() for _ in f.__closure__)
    g = types.FunctionType(f.__code__, f.__globals__, f.__name__, f.__defaults__, cells)
    g.__kwdefaults__ = f.__kwdefaults__
    memo[f] = g
    for c, o in zip(cells, f.__closure__):
        try:
            c.cell_contents = freeze(o.cell_contents, memo)
        except ValueError:
            pass
    return g


class Reel(list):
    def append(self, s):
        memo = {}
        super().append({k: freeze(v, memo) for k, v in s.items()})


def span(t0, t1, fps, extra=()):
    n = max(2, int(round((t1 - t0) * fps)) + 1)
    return sorted({round(float(x), 4) for x in list(np.linspace(t0, t1, n)) + [e for e in extra if t0 <= e <= t1]})


def flick(t, seed=0, rate=11.0, deep=1.0):
    """A dying tube: mostly on, with stutters."""
    k = int(t * rate)
    r = np.random.default_rng(seed * 7919 + k).random(3)
    v = 1.0 if r[0] > 0.34 * deep else 0.10 + 0.5 * r[1]
    return v * (0.94 + 0.06 * math.sin(t * 377))


def blackout(t, events):
    """events: (t, length): the lamp is out."""
    return 0.0 if any(a <= t < a + d for a, d in events) else 1.0


def lerp3(a, b, k):
    return A(a, float) + (A(b, float) - A(a, float)) * k


# ============================================================================ stage helpers (Blender side)
def room(mirror=False, wet=0.5, puddles=None, open_=(0, 0, 0)):
    import kit
    import sets
    S = sets.bathroom(wet=wet, puddles=puddles, mirror="hole" if mirror else True)
    S["lamps"][0].group("front")
    S["lamps"][1].group("back")
    S["moon"].lightgroup = S["sky"].lightgroup = "moon"
    for h, a in zip(S["doors"], open_):
        h.rotation_euler = (0, 0, -a)
    if mirror:
        S["R"] = sets.reflect()
    return S


def person(name, loc, rot=0.0, scale=1.0, frame=0):
    import chars
    r = chars.load(name)
    r.location, r.rotation_euler = loc, (0, 0, rot)
    r.scale = (scale,) * 3
    return r


def rim(name, group, loc, target, power, size=(0.4, 0.4), col=(1, 1, 1)):
    import kit
    from mathutils import Vector
    l = kit.area(name, loc, (0, 0, 0), size, power, col)
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    l.lightgroup = group
    return l


def torchlight(group="torch", power=95, angle=34, size=0.02):
    import kit
    s = kit.spot("torch", (0, 0, 0), None, power, angle, 0.55, (1.0, 0.86, 0.66), size)
    s.lightgroup = group
    s.rotation_mode = "QUATERNION"
    return s


def point_torch(s, p, d):
    from mathutils import Vector
    s.location = p
    s.rotation_quaternion = Vector([float(x) for x in d]).to_track_quat("-Z", "Y")


LOCK3 = A([2.1995, 5.255, 1.02])
VALVE1 = A([3.386, 3.015, 1.03])


# ============================================================================ (A) first person
def pov():
    T = tl.Timeline("pov")
    w, we = T.w, T.we
    c = lambda i: T.W[("chama", i)][0]
    ce = lambda i: T.W[("chama", i)][1]
    lo = lambda i: T.W[("loira", i)][0]
    D = T.DURATION
    S = Reel()

    # 1. hook: towards the last stall. It is not quite closed.
    t0, t1 = 0.0, w(14) - 0.28
    face = w(13) - 0.02
    dark = face + 0.62

    def stage():
        r = room(open_=(0, 0, 0.34), puddles=[(1.5, 4.4, 0.9, 0.16)])
        person("loira", (2.50, 5.36, 0), math.radians(118))
        rim("peek", "ghost", (1.55, 4.75, 1.95), (2.35, 5.35, 1.55), 2.6, (0.12, 0.12), (0.75, 0.92, 1.0))
        return None

    def cam(t):
        k = ease(t, 0.0, face, fn=lambda x: smooth(x) ** 0.9)
        return lerp3((1.02, 2.70, 1.30), (1.50, 4.62, 1.50), k), lerp3((2.0, 5.6, 1.05), (2.32, 5.36, 1.50), k), ease(t, 0, face, -3.5, 1.0), ease(t, 0, face, 60, 46)

    def lamps(t):
        off = blackout(t, [(1.62, 0.10), (2.9, 0.07), (3.05, 0.13), (face - 0.55, 0.55)])
        b = 0.42 * flick(t, 3, deep=0.5) * off
        g = 0.0
        if face <= t < dark:
            q = blackout(t, [(face + 0.13, 0.07), (face + 0.30, 0.05)])
            b, g = 0.10 * q, 1.5 * q
        if t >= dark:
            b = 0.0
        m = 1.0 if t < dark else ease(t, dark + 0.2, dark + 1.2, 0.0, 3.0)
        return dict(front=0.015 * off * (t < dark), back=b, moon=0.9 * m, ghost=g)
    S.append(dict(name="p01", t0=t0, t1=t1, ks=span(0, face, 5) + [dark + 0.2, t1], stage=stage, cam=cam, lamps=lamps, fog=(0.028, (0.0030, 0.0042, 0.0046)),
                  groups=("front", "back", "moon", "ghost"), shake=[(face, 1.1), (dark, 0.5)], hand=0.8, dust=60, ev=0.6, vis=lambda t: face - 0.25 <= t < dark, pairs=[face - 0.25, dark]))

    # 2. the corridor
    t0, t1 = S[-1]["t1"], w(31) - 0.12

    def stage():
        import kit
        import sets
        C = sets.corridor()
        for i, l in enumerate(C["lamps"]):
            l.group("c%d" % i)
        C["wc"].group("wc")
        C["moon"].lightgroup = "moon"
        C["bdoor"].rotation_euler = (0, 0, 0.42)

    def cam(t):
        k = (t - t0) / (t1 - t0)
        y = 0.8 + 11.4 * (k ** 1.05)
        return A([1.28 + 0.06 * math.sin(t * 2.6), y, 1.58]), A([1.22 + 0.15 * wob(t, 5, 0.4), y + 5.0, 1.42 - 0.10 * k]), 0.6 * math.sin(t * 2.6), 64

    def lamps(t):
        out1 = w(20)                                  # "acabou": the lights of the building go off, one bank after another
        g = lambda i: (1.0 if t < out1 + 0.42 * i else 0.0) * (flick(t, 20 + i, deep=0.8) if t > out1 - 0.5 else 1.0)
        return dict(c0=0.8 * g(0), c1=0.55 * g(1), c2=0.5 * g(2), wc=(0.55 + 0.9 * ease(t, out1, out1 + 1.2)) * flick(t, 9, deep=0.7), moon=0.7 + 1.3 * ease(t, out1, out1 + 1.3))
    S.append(dict(name="p02", t0=t0, t1=t1, ks=span(t0, t1, 5.5), stage=stage, cam=cam, lamps=lamps, groups=("c0", "c1", "c2", "wc", "moon"),
                  fog=(0.020, (0.0030, 0.0040, 0.0052)), hand=1.4, walk=1.95, dust=90, ev=0.55))

    # 3. the door of the bathroom gives way
    t0, t1 = t1, w(36) - 0.10

    def stage():
        import kit
        import sets
        C = sets.corridor()
        C["wc"].group("wc")
        C["moon"].lightgroup = "moon"
        for i, l in enumerate(C["lamps"]):
            l.group("c0")
        h = person("fist", (0, 0, 0))
        def move(t):
            C["bdoor"].rotation_euler = (0, 0, ease(t, t0 + 0.1, t1, 0.42, 1.40))
            return [(C["bdoor"], "rotation_euler")]
        h.hide_render = True
        for o in h.children_recursive:
            o.hide_render = True
        return move

    def cam(t):
        k = ease(t, t0, t1)
        return A([1.20, 14.9 + 1.55 * k, 1.56]), A([1.24, 19.5, 1.30 - 0.1 * k]), -1.5 + 3 * k, 60
    S.append(dict(name="p03", t0=t0, t1=t1, ks=span(t0, t1, 8), stage=stage, cam=cam, lamps=lambda t: dict(c0=0, wc=1.4 * flick(t, 31, deep=0.8), moon=1.6),
                  groups=("c0", "wc", "moon"), fog=(0.03, (0.0040, 0.0052, 0.0055)), hand=1.3, walk=1.9, dust=40))

    # 4. three knocks
    t0, t1 = t1, w(40) - 0.12
    hits = [w(37) + 0.02 + 0.27 * i for i in range(3)]

    def reach(t):
        x = 0.0
        for h in hits:
            x = max(x, math.exp(-((t - h) / (0.055 if t < h else 0.075)) ** 2))
        return x

    def stage():
        r = room()
        h = person("fist", (0, 0, 0))
        h.rotation_mode = "XYZ"
        rim("k", "key", (1.2, 4.5, 2.2), (2.1, 5.4, 1.45), 9, (0.35, 0.35), (0.86, 1.0, 0.93))
        def move(t):
            x = reach(t)
            h.location = (2.137 - 0.115 * (1 - x) - 0.35 * ease(t, t0, t0 + 0.3, 1, 0) - 0.02, 5.50, 1.44 + 0.035 * (1 - x) - 0.30 * ease(t, t0, t0 + 0.3, 1, 0))
            h.rotation_euler = (math.radians(13 + 20 * (1 - x)), math.radians(14), math.radians(-76))
            return [(h, "location"), (h, "rotation_euler")]
        return move
    fine = [h + d for h in hits for d in (-0.13, -0.09, -0.055, -0.025, 0.0, 0.035, 0.07)]
    S.append(dict(name="p04", t0=t0, t1=t1, ks=span(t0, t1, 7, fine), stage=stage, cam=lambda t: (A([1.62, 5.20, 1.60]) + A([0.05, 0.02, 0]) * (t - t0), A([2.25, 5.61, 1.44]), 4 - 3 * (t - t0), 50),
                  lamps=lambda t: dict(front=0.03, back=0.35 * flick(t, 41, deep=0.6), moon=1.3, key=0.8), groups=("front", "back", "moon", "key"), hand=0.9, dust=20,
                  shake=[(h, 1.0) for h in hits]))

    # 5. three flushes
    t0, t1 = t1, w(42) - 0.12
    push = [w(41) - 0.05 + 0.36 * i for i in range(3)]

    def stage():
        r = room(open_=(1.4, 0, 0))
        v = r["valve"][0]
        x0 = v.location.x
        rim("k", "key", (2.55, 2.75, 1.75), (3.38, 3.02, 1.03), 5, (0.25, 0.25), (0.86, 1.0, 0.93))
        rim("k2", "key", (2.9, 3.45, 0.75), (3.38, 3.02, 1.03), 0.9, (0.1, 0.3), (0.5, 0.7, 1.0))
        h = person("fist", (0, 0, 0))
        def move(t):
            x = max(math.exp(-((t - p) / 0.07) ** 2) for p in push)
            v.location = (x0 + 0.010 * x, v.location.y, v.location.z)
            h.location = (3.352 - 0.060 * (1 - x) - 0.5 * ease(t, t0, t0 + 0.25, 1, 0), 3.02, 1.075 - 0.02 * (1 - x))
            h.rotation_euler = (math.radians(12 + 5 * (1 - x)), math.radians(8), math.radians(-88))
            return [(v, "location"), (h, "location"), (h, "rotation_euler")]
        return move
    fine = [p + d for p in push for d in (-0.13, -0.08, -0.035, 0.0, 0.05, 0.10)]
    S.append(dict(name="p05", t0=t0, t1=t1, ks=span(t0, t1, 7, fine), stage=stage, cam=lambda t: (A([2.86, 2.78, 1.42]) + A([0.06, 0.02, -0.03]) * (t - t0), A([3.36, 3.04, 1.03]), -5 + 4 * (t - t0), 46),
                  lamps=lambda t: dict(front=0.4 * flick(t, 51, deep=0.6), back=0.2, moon=0.8, key=0.9), groups=("front", "back", "moon", "key"), hand=0.9, dust=10,
                  shake=[(p, 0.6) for p in push]))

    # 6. the name, three times: somebody already wrote it on the door
    t0, t1 = t1, w(48) - 0.12
    marks = [w(46) - 0.02, w(46) + 0.28, max(w(47) + 0.02, w(46) + 0.58)]

    def stage():
        room()
        for i in range(3):
            rim("x%d" % i, "x%d" % i, (1.55, 5.75 - 0.2 * i, 1.75), (2.2, 5.68 - 0.12 * i, 1.43), 0.26, (0.08, 0.08), (1.0, 0.80, 0.62)).data.spread = math.radians(26)
    S.append(dict(name="p06", t0=t0, t1=t1, ks=span(t0, t1, 4), stage=stage,
                  cam=lambda t: (lerp3((1.25, 5.00, 1.40), (1.50, 5.40, 1.50), ease(t, t0, t1)), lerp3((2.2, 5.60, 1.55), (2.2, 5.56, 1.49), ease(t, t0, t1)), ease(t, t0, t1, 5, -2), ease(t, t0, t1, 52, 44)),
                  lamps=lambda t: dict(front=0.02, back=0.30 * flick(t, 61, deep=0.8), moon=1.2, **{"x%d" % i: (0.95, 0.62, 0.62)[i] * (t >= m) for i, m in enumerate(marks)}),
                  groups=("front", "back", "moon", "x0", "x1", "x2"), hand=0.9, dust=20, shake=[(m, 0.5) for m in marks]))

    # 7 to 10. the mirror. You call.
    def mirror_stage(cam, ghost=None, last_open=False, extra=None, side=0.02):
        def stage():
            r = room(mirror=True, open_=(0.0, 0.0, 0.0))
            if last_open:
                door = r["R"]["hinge2"]
            y = person("you", (0, 0, 0))
            rim("ed", "back", (1.9, -2.6, 2.5), (1.5, -1.0, 1.5), 5, (0.3, 0.3), (0.8, 0.95, 1.0))
            if ghost:
                gg = person("loira", (ghost[0], ghost[1], 0), ghost[2])
                rim("gk", "ghost", (0.42, 0.72, 2.30), (0, 0, 1.52), 5.0, (0.15, 0.15), (0.70, 0.90, 1.0)).parent = gg
            if extra:
                extra(r)
            def move(t):
                l = cam(t)[0]
                y.location = (l[0] + side, -l[1] - 0.10, l[2] - 1.60)
                o = [(y, "location")]
                if last_open:
                    door.rotation_euler = (0, 0, -1.25 if t >= blink + 0.33 else 0.0)
                    o.append((door, "rotation_euler"))
                if ghost and len(ghost) > 3:
                    gg.location = tuple(A([ghost[0], ghost[1], 0]) + A(ghost[3](t)))
                    o.append((gg, "location"))
                return o
            return move
        return stage
    m1, m2, m3, m4 = t1, c(3) - 0.30, c(6) - 0.32, w(55) - 0.14
    ns = [w(48) - 0.12, c(0) - 0.35, m2, m3, m4]
    cams = [lambda t: (lerp3((1.18, 1.55, 1.58), (1.26, 1.25, 1.58), ease(t, ns[0], ns[1])), A([1.30, 0, 1.48]), ease(t, ns[0], ns[1], -2, 0), 54),
            lambda t: (lerp3((1.34, 1.10, 1.58), (1.38, 0.98, 1.58), ease(t, ns[1], ns[2])), A([1.40, 0, 1.53]), 0.6, 48),
            lambda t: (lerp3((1.46, 0.90, 1.58), (1.48, 0.80, 1.58), ease(t, ns[2], ns[3])), A([1.49, 0, 1.56]), -0.8, 42),
            lambda t: (lerp3((1.52, 0.70, 1.58), (1.52, 0.60, 1.58), ease(t, ns[3], ns[4])), A([1.52, 0, 1.575]), 0.4, 38)]
    def mlamps(t):
        n = sum(t >= x for x in (c(0), c(3), c(6)))
        dim = [1.0, 0.86, 0.68, 0.46][n]
        q = blackout(t, [(ce(2) + 0.12, 0.09), (ce(5) + 0.05, 0.10), (ce(5) + 0.22, 0.07), (ce(8) + 0.05, 0.12), (ce(8) + 0.24, 0.08)])
        return dict(front=0.09 * dim, back=0.95 * dim * q * (0.97 + 0.03 * math.sin(t * 377)), moon=1.0)
    for i in range(4):
        S.append(dict(name="p%02d" % (7 + i), t0=ns[i], t1=ns[i + 1], ks=span(ns[i], ns[i + 1], 3.2), stage=mirror_stage(cams[i]), cam=cams[i], lamps=mlamps,
                      groups=("front", "back", "moon"), fog=(0.030, (0.0030, 0.0042, 0.0046)), hand=0.8, dust=70, ev=0.35))

    # 11. the tap
    t0, t1 = ns[4], w(59) - 0.14
    lip = A([1.70, 0.1985, 0.898])
    drops = [w(56) - 0.10, w(58) + 0.05]

    def dz(t, d):
        """Hang, swell, let go."""
        g = t - d
        return 0.0 if g < 0 else 4.9 * g * g

    def stage():
        import bpy
        import kit
        r = room()
        g = kit.N("drop")
        b = g.node("BsdfPrincipled", {"Base Color": (0.9, 0.97, 1.0), "Roughness": 0.0, "Transmission Weight": 1.0, "IOR": 1.33})
        g.t.links.new(b.outputs[0], g.out.inputs[0])
        ds = []
        for d in drops:
            o = kit.lathe("dr", [(0.0, 0.0065), (0.0014, 0.0050), (0.0030, 0.0016), (0.0036, -0.0010), (0.0030, -0.0033), (0.0014, -0.0045), (0.0, -0.0048)], g.m, 28)
            ds.append(o)
        rim("k", "key", (2.05, 0.55, 1.15), tuple(lip), 1.3, (0.10, 0.30), (0.75, 0.92, 1.0))
        rim("k2", "key", (1.30, 0.10, 1.10), tuple(lip), 0.7, (0.05, 0.25), (1.0, 0.85, 0.7))
        def move(t):
            out = []
            for o, d in zip(ds, drops):
                s = max(0.05, min(1.0, (t - (d - 0.75)) / 0.75)) if t < d else 1.0
                z = dz(t, d)
                if z > 0.24:
                    s = 0.001
                o.location = (lip[0], lip[1], lip[2] - 0.0035 * s - min(z, 0.25))
                o.scale = (s, s, s * (1 + min(0.5, z * 3)))
                out += [(o, "location"), (o, "scale")]
            return out
        return move
    fine = [d + x for d in drops for x in (-0.4, -0.2, -0.05, 0.0, 0.03, 0.06, 0.09, 0.12, 0.15, 0.18, 0.21, 0.24)]
    S.append(dict(name="p11", t0=t0, t1=t1, ks=span(t0, t1, 3, fine), stage=stage,
                  cam=lambda t: (lerp3((1.88, 0.62, 0.99), (1.845, 0.52, 0.965), ease(t, t0, t1)), A([1.70, 0.165, 0.905]), ease(t, t0, t1, -4, -1), 33),
                  lamps=lambda t: dict(front=0.10, back=0.35, moon=1.0, key=0.9), groups=("front", "back", "moon", "key"), hand=0.4, dust=12, dof=(0.415, 5.0), ev=0.2))

    # 12. the light blinks; in the mirror, the last door is open
    t0, t1 = t1, w(71) - 0.10
    blink = w(62) - 0.02

    def cam(t):
        k = ease(t, w(63) - 0.1, w(69))
        l = lerp3((1.18, 0.92, 1.58), (0.62, 0.62, 1.58), k)
        return l, lerp3((1.24, -5.3, 1.15), (1.72, -5.3, 1.20), k), 0.4 - 2.2 * k, ease(t, w(63) - 0.1, t1 - 0.2, 50, 25)

    def lamps(t):
        q = blackout(t, [(blink, 0.08), (blink + 0.16, 0.06), (blink + 0.30, 0.34)])
        return dict(front=0.05, back=(0.55 if t < blink + 0.6 else 0.85 * flick(t, 121, deep=0.35)) * q, moon=1.1)
    S.append(dict(name="p12", t0=t0, t1=t1, ks=span(t0, t1, 4.5), stage=mirror_stage(cam, last_open=True, side=-0.10), cam=cam, lamps=lamps, groups=("front", "back", "moon"),
                  fog=(0.030, (0.0030, 0.0042, 0.0046)), hand=0.8, dust=60, ev=0.35, door=lambda t: t >= blink + 0.33, pairs=[blink + 0.33]))

    # 13. you turn round: closed
    t0, t1 = t1, w(74) - 0.12
    tw = w(72) - 0.02

    def cam(t):
        k = ease(t, tw - 0.05, tw + 0.36, fn=lambda x: 1 - (1 - min(max(x, 0), 1)) ** 2.4 if x > 0 else 0)
        a = math.radians(-82 + 158 * k + 16 * max(0, t - tw - 0.30) * math.exp(-max(0, t - tw - 0.30) * 7))
        loc = lerp3((1.02, 0.62, 1.58), (0.80, 2.9, 1.54), ease(t, tw + 0.1, t1))
        d = A([math.cos(a) if k < 0.5 else math.cos(a), math.sin(a), -0.055])
        tg = loc + d * 3 if t < tw + 0.40 else lerp3(loc + d * 3, (2.10, 5.50, 1.25), ease(t, tw + 0.40, tw + 0.8))
        return loc, tg, 6 * math.sin(math.pi * k), ease(t, tw, t1, 50, 40)
    S.append(dict(name="p13", t0=t0, t1=t1, ks=span(t0, t1, 4, list(np.arange(tw - 0.08, tw + 0.46, 0.035))), stage=lambda: room(mirror=True) and None, cam=cam,
                  lamps=lambda t: dict(front=0.05, back=0.75 * flick(t, 131, deep=0.6), moon=1.1), groups=("front", "back", "moon"), fog=(0.030, (0.0030, 0.0042, 0.0046)),
                  sub=28, hand=1.5, dust=60, ev=0.35))

    # 14. the mirror again. Now there is somebody
    t0, t1 = t1, lo(0) - 0.16
    seen = w(82) - 0.02

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((1.44, 1.02, 1.58), (1.46, 0.78, 1.58), k), lerp3((1.47, 0, 1.50), (1.56, 0, 1.54), k), ease(t, seen, t1, 0.5, -3), ease(t, t0, t1, 50, 39)

    def lamps(t):
        q = blackout(t, [(w(78) - 0.05, 0.08), (w(80) - 0.10, seen - w(80) + 0.10), (seen + 0.5, 0.05), (we(85) + 0.25, 0.10)])
        g = 0.0 if t < seen else 1.0 * q
        return dict(front=0.03, back=0.60 * q * (1.0 if t < seen else 0.8), moon=1.0, ghost=g)
    S.append(dict(name="p14", t0=t0, t1=t1, ks=span(t0, t1, 4), stage=mirror_stage(cam, ghost=(1.80, -1.62, 0.10)), cam=cam, lamps=lamps, groups=("front", "back", "moon", "ghost"),
                  fog=(0.030, (0.0030, 0.0042, 0.0046)), shake=[(seen, 1.2)], hand=0.8, dust=60, ev=0.55, vis=lambda t: t >= seen, pairs=[seen]))

    # 15. she speaks into your ear; the choice
    t0, t1 = t1, w(86) - 0.12

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((1.55, 0.62, 1.60), (1.56, 0.50, 1.60), k), lerp3((1.63, 0, 1.595), (1.655, 0, 1.60), k), ease(t, t0, t1, -3, -5), ease(t, t0, t1, 37, 32)
    S.append(dict(name="p15", t0=t0, t1=t1, ks=span(t0, t1, 4), stage=mirror_stage(cam, ghost=(1.80, -0.86, 0.10, lambda t: (0, 0.05 * ease(t, t0, t1), 0))), cam=cam,
                  lamps=lambda t: dict(front=0.02, back=0.42 * flick(t, 151, deep=0.6), moon=0.9, ghost=1.0 * (0.85 + 0.15 * flick(t, 152))), groups=("front", "back", "moon", "ghost"),
                  fog=(0.030, (0.0030, 0.0042, 0.0046)), hand=0.9, dust=40, ev=0.6))
    t0 = t1
    end = D - 0.75

    def cam(t):
        k = ease(t, t0, D, fn=lambda x: min(max(x, 0), 1))
        return lerp3((1.44, 0.98, 1.58), (1.50, 0.62, 1.59), k), lerp3((1.52, 0, 1.52), (1.60, 0, 1.585), k), ease(t, t0, D, 2, -2.5), ease(t, t0, D, 47, 35)

    def lamps(t):
        q = blackout(t, [(w(89), 0.10), (w(91) + 0.02, 0.07), (w(92) + 0.10, 0.12), (we(108) + 0.45, 0.12), (we(108) + 1.35, 0.14), (end, 9)])
        d = ease(t, w(93), D - 1.0, 1.0, 0.72)
        return dict(front=0.02, back=0.50 * d * q * flick(t, 161, 7, 0.4), moon=0.9 * (t < end), ghost=0.85 * d * q)
    S.append(dict(name="p16", t0=t0, t1=D, ks=span(t0, D, 2.2), stage=mirror_stage(cam, ghost=(1.80, -1.50, 0.10, lambda t: (-0.05 * ease(t, t0, D), 0.62 * ease(t, t0, D, fn=lambda x: min(max(x, 0), 1)), 0))),
                  cam=cam, lamps=lamps, groups=("front", "back", "moon", "ghost"), fog=(0.030, (0.0030, 0.0042, 0.0046)), hand=0.8, dust=50, ev=0.6, card=True))
    title = (dark + 0.35, S[0]["t1"])
    vote = dict(a=w(93) - 0.1, b=w(98) - 0.1, end=w(103) - 0.05, left=("CURTIU", "CORRE PRA PORTA"), right=("COMENTOU “ESPELHO”", "CONTINUA OLHANDO"))
    cues = dict(face=face, dark=dark, hits=hits, push=push, marks=marks, drops=drops, blink=blink, whip=tw, seen=seen, end=end, corridor=(S[1]["t0"], S[1]["t1"]), door=S[2]["t0"], calls=[c(0), c(3), c(6)],
                calls_e=[ce(2), ce(5), ce(8)], out=w(20), mirror=ns)
    return dict(T=T, S=S, title=title, vote=vote, cues=cues)


# ============================================================================ (B) told in the third person
def cls():
    T = tl.Timeline("cls")
    w, we = T.w, T.we
    lo = lambda i: T.W[("loira", i)][0]
    D = T.DURATION
    S = Reel()
    FOG = (0.030, (0.0030, 0.0042, 0.0046))

    # 1. hook: crane down into the bathroom nobody uses alone
    t0, t1 = 0.0, w(11) - 0.28
    see = w(10) + 0.10
    dark = we(10) + 0.12

    def stage():
        room(open_=(1.25, 0.9, 0.0), puddles=[(1.3, 3.2, 1.1, 0.14)])
        person("loira", (1.22, 5.62, 0), math.pi)
        rim("g", "ghost", (1.9, 4.4, 2.5), (1.22, 5.6, 1.4), 9, (0.2, 0.2), (0.70, 0.90, 1.0))

    def cam(t):
        k = ease(t, 0, dark)
        return lerp3((1.55, 0.72, 2.42), (1.28, 1.95, 1.18), k), lerp3((1.35, 4.2, 0.35), (1.24, 5.6, 1.22), k), ease(t, 0, dark, 6, 0), ease(t, 0, dark, 66, 54)

    def lamps(t):
        q = blackout(t, [(1.35, 0.09), (1.52, 0.06), (see - 0.42, 0.42), (dark, 9)])
        q2 = blackout(t, [(see - 0.42, 0.42), (dark, 9)])
        return dict(front=0.55 * q * flick(t, 201, deep=0.4) * (t < see - 0.42), back=0.55 * q2 * flick(t, 202, deep=0.5), moon=1.0 if t < dark else ease(t, dark + 0.2, dark + 1.2, 0, 0.10), ghost=1.0 * (see <= t < dark))
    S.append(dict(name="c01", t0=t0, t1=t1, ks=span(0, dark, 5) + [t1], stage=stage, cam=cam, lamps=lamps, groups=("front", "back", "moon", "ghost"), fog=FOG, shake=[(see, 0.9)], zoom=lambda t: 1.0 if t < see else 1.10 + 0.28 * ease(t, see, dark, fn=lambda x: min(max(x, 0), 1)), hand=0.25, dust=90, ev=0.3,
                  vis=lambda t: see <= t < dark, pairs=[see, dark]))

    # 2, 3. Nelson on his round
    def corridor(ops=0.0):
        import sets
        C = sets.corridor()
        for i, l in enumerate(C["lamps"]):
            l.group("c%d" % i)
        C["wc"].group("wc")
        C["moon"].lightgroup = "moon"
        C["bdoor"].rotation_euler = (0, 0, ops)
        return C
    t0, t1 = t1, w(15) - 0.16
    ny = lambda t: 4.6 + 1.05 * (t - t0)
    TR = A([0.36, 0.545, 1.224])                    # the lens of his torch, from his feet

    def stage():
        corridor()
        n = person("nelson", (1.15, 0, 0))
        s = torchlight(power=70)
        rim("fk", "key", (1.9, 5.2, 2.5), (1.15, 5.2, 1.5), 9, (0.3, 0.3), (0.55, 0.72, 1.0)).parent = n
        import bpy
        k = bpy.context.scene.objects["fk"]
        k.location = (0.95, 0.35, 2.15)
        k.rotation_euler = (math.radians(38), 0, math.radians(110))
        def move(t):
            b = 0.022 * abs(math.sin(math.pi * 1.8 * t))
            n.location = (1.15 + 0.012 * math.sin(math.pi * 1.8 * t), ny(t), b)
            n.rotation_euler = (0, math.radians(1.2 * math.sin(math.pi * 1.8 * t)), 0)
            point_torch(s, tuple(A(n.location) + TR), A([0.05 + 0.10 * wob(t, 3, 0.5), 1, -0.10]))
            return [(n, "location"), (n, "rotation_euler"), (s, "location"), (s, "rotation_quaternion")]
        return move
    S.append(dict(name="c02", t0=t0, t1=t1, ks=span(t0, t1, 8), stage=stage, cam=lambda t: (A([1.60, ny(t) + 1.75 + 0.1 * (t - t0), 1.40]), A([1.12, ny(t), 1.60]), 1.5, 27),
                  lamps=lambda t: dict(c0=0.35, c1=0.35, c2=0.0, wc=0.4, moon=0.9, torch=0.9, key=1.0), groups=("c0", "c1", "c2", "wc", "moon", "torch", "key"),
                  fog=(0.022, (0.0030, 0.0040, 0.0052)), hand=0.7, dust=70, ev=0.45, beam=lambda t: (A([1.15, ny(t), 0]) + TR, A([0.05 + 0.10 * wob(t, 3, 0.5), 1, -0.10]), 17, 0.9)))
    t0, t1 = t1, w(22) - 0.18
    ny2 = lambda t: 4.4 + 1.05 * (t - t0)
    td = lambda t: A([-0.20 - 0.20 * math.sin((t - t0) * 1.5 + 0.4), 1, -0.24 + 0.06 * wob(t, 6, 0.6)])

    def stage():
        corridor(0.10)
        n = person("nelson", (1.15, 0, 0))
        s = torchlight(power=1500, angle=36)
        def move(t):
            b = 0.022 * abs(math.sin(math.pi * 1.8 * t))
            n.location = (1.25 + 0.012 * math.sin(math.pi * 1.8 * t), ny2(t), b)
            n.rotation_euler = (0, math.radians(1.2 * math.sin(math.pi * 1.8 * t)), math.radians(6 * math.sin((t - t0) * 1.5 + 0.4)))
            point_torch(s, tuple(A(n.location) + TR), td(t))
            return [(n, "location"), (n, "rotation_euler"), (s, "location"), (s, "rotation_quaternion")]
        return move
    outs = [w(18) + 0.05, w(20) + 0.05, w(21) + 0.15]
    S.append(dict(name="c03", t0=t0, t1=t1, ks=span(t0, t1, 7), stage=stage, cam=lambda t: (A([0.78, ny2(t) - 1.55, 1.52 - 0.05 * (t - t0)]), A([1.28, ny2(t) + 2.6, 1.45]), -1.5, 52),
                  lamps=lambda t: dict(c0=0.7 * (t < outs[0]), c1=0.6 * (t < outs[1]) * flick(t, 230, deep=0.5), c2=0.6 * (t < outs[2]), wc=0.25, moon=0.75, torch=1.0),
                  groups=("c0", "c1", "c2", "wc", "moon", "torch"), fog=(0.022, (0.0030, 0.0040, 0.0052)), hand=0.7, dust=90, ev=0.45, beam=lambda t: (A([1.25, ny2(t), 0]) + TR, td(t), 17, 1.0)))

    # 4. three in the morning: he hears it
    t0, t1 = t1, we(30) + 0.55
    hear = we(30) + 0.10

    def stage():
        corridor()
        n = person("nelson_l", (1.25, 6.2, 0))
        rim("fk", "key", (2.1, 7.0, 2.3), (1.25, 6.25, 1.62), 6, (0.25, 0.25), (0.55, 0.72, 1.0))
        rim("fw", "warm", (0.7, 7.1, 1.05), (1.25, 6.3, 1.6), 1.6, (0.15, 0.15), (1.0, 0.72, 0.42))
        def move(t):
            n.rotation_euler = (0, 0, math.radians(-22 + 20 * ease(t, w(28), hear + 0.3)))
            n.location = (1.25, 6.2, 0.004 * math.sin(t * 2.2))
            return [(n, "rotation_euler"), (n, "location")]
        return move
    S.append(dict(name="c04", t0=t0, t1=t1, ks=span(t0, t1, 4.5), stage=stage, cam=lambda t: (lerp3((1.02, 7.55, 1.60), (1.07, 7.12, 1.63), ease(t, t0, t1)), A([1.22, 6.25, 1.63]), ease(t, t0, t1, 3, -1.5), ease(t, t0, t1, 33, 27), ease(t, t0, t1, 1.22, 0.80)),
                  lamps=lambda t: dict(c0=0.25, c1=0, c2=0, wc=0.2, moon=0.7, key=1.0, warm=0.9), groups=("c0", "c1", "c2", "wc", "moon", "key", "warm"), fog=(0.022, (0.0030, 0.0040, 0.0052)),
                  hand=0.5, dust=50, ev=0.4, dof=(0.85, 2.8)))

    # 5. the end of the corridor
    t0, t1 = t1, w(39) - 0.20

    def stage():
        C = corridor(0.16)
        n = person("nelson", (1.44, 10.1, 0))
        s = torchlight(power=700)
        def move(t):
            n.location = (1.44, 10.1, 0.004 * math.sin(t * 2.2))
            point_torch(s, tuple(A(n.location) + TR), A([-0.12 + 0.02 * wob(t, 8), 1, -0.16]))
            C["bdoor"].rotation_euler = (0, 0, ease(t, w(34), we(38) + 0.3, 0.14, 0.30))
            return [(s, "rotation_quaternion"), (n, "location"), (C["bdoor"], "rotation_euler")]
        return move
    S.append(dict(name="c05", t0=t0, t1=t1, ks=span(t0, t1, 3.6), stage=stage, cam=lambda t: (lerp3((1.02, 7.5, 0.92), (1.06, 8.75, 1.22), ease(t, t0, t1)), lerp3((1.22, 17, 1.25), (1.18, 17, 1.25), ease(t, t0, t1)), ease(t, t0, t1, -3, 0), 46),
                  lamps=lambda t: dict(c0=0, c1=0, c2=0, wc=1.7 * flick(t, 250, deep=0.9), moon=0.75, torch=0.55), groups=("c0", "c1", "c2", "wc", "moon", "torch"),
                  fog=(0.026, (0.0030, 0.0040, 0.0052)), hand=0.35, dust=80, ev=0.5, beam=lambda t: (A([1.44, 10.1, 0]) + TR, A([-0.12, 1, -0.16]), 17, 0.6)))

    # 6. who she was
    t0, t1 = t1, w(59) - 0.18
    turn = (w(46), we(58))

    def stage():
        import bpy
        import kit
        import sets
        g = kit.N("paper")
        p = g.pos()
        st = g.math("GREATER_THAN", g.math("SINE", g.math("MULTIPLY", g.node("SeparateXYZ", {0: p}).outputs[0], 62.0)), 0.0)
        c = g.mix(st, (0.075, 0.035, 0.028), (0.105, 0.050, 0.036))
        c = g.mix(g.ramp(g.noise(p, 2.2, 8, 0.7), [(0.45, 0.0), (0.8, 0.85)]), c, (0.03, 0.022, 0.016))
        g.bsdf(c, 0.7, 0.0, g.bump(g.noise(p, 30, 4), 0.3, 0.004))
        kit.box("wall", (-3, 0, -1), (3, 0.1, 4), g.m)
        W2, H2 = 0.21, 0.29
        gold = kit.plain("gold", (0.36, 0.22, 0.07), 0.32, 1.0, noise=0.5, scale=30, bump=0.4)
        n = 72
        prof = [(0.0, 0.002), (0.004, 0.022), (0.016, 0.030), (0.026, 0.024), (0.034, 0.034), (0.050, 0.042), (0.062, 0.030), (0.068, 0.004)]
        vs, fs = [], []
        for (q, h) in prof:
            for i in range(n):
                a = 2 * math.pi * i / n
                bead = 0.0018 * (math.sin(a * 36) if 0.03 < q < 0.06 else 0)
                vs.append((math.cos(a) * (W2 + q), -(h + bead), 1.5 + math.sin(a) * (H2 + q)))
        for j in range(len(prof) - 1):
            for i in range(n):
                fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
        kit.mesh("frame", vs, fs, gold, True)
        m = kit.N("photo")
        uv = m.node("Mapping", {"Vector": m.swiz(m.pos(), "xz0"), "Location": (0.5, 0.5 - 1.5 / (2 * H2), 0), "Scale": (1 / (2 * W2), 1 / (2 * H2), 1)}).outputs[0]
        ims = [m.node("TexImage", {"Vector": uv}, image=bpy.data.images.load(kit.TEX + "/portrait_%s.png" % k), extension="EXTEND").outputs[0] for k in ("alive", "dead")]
        fade = m.node("Value")
        cc = m.mix(fade.outputs[0], ims[0], ims[1])
        crk = m.ramp(m.noise(m.node("Mapping", {"Vector": m.pos(), "Scale": (1, 1, 0.5)}).outputs[0], 26, 8, 0.75), [(0.68, 0.0), (0.70, 0.55)])
        cc = m.mix(crk, cc, (0.22, 0.17, 0.11))
        m.bsdf(cc, 0.30, Coat_Weight=0.5, Coat_Roughness=0.06)
        el = [(math.cos(2 * math.pi * i / n) * (W2 + 0.004), -0.003, 1.5 + math.sin(2 * math.pi * i / n) * (H2 + 0.004)) for i in range(n)]
        kit.mesh("ph", el, [tuple(range(n))], m.m)
        wax = kit.plain("wax", (0.72, 0.64, 0.48), 0.45)
        kit.box("shelf", (-0.62, -0.20, 0.98), (0.62, 0.0, 1.02), kit.plain("dw", (0.10, 0.045, 0.02), 0.3, noise=0.5, scale=4), 0.006)
        for x, h in ((-0.36, 0.15), (0.40, 0.10), (0.47, 0.17)):
            kit.lathe("cdl", [(0, h), (0.013, h), (0.0155, h - 0.004), (0.015, h - 0.03), (0.016, 0.0)], wax, 32).location = (x, -0.10, 1.02)
            kit.tube("wick", [(x, -0.10, 1.02 + h), (x + 0.001, -0.10, 1.02 + h + 0.010)], 0.0008, kit.plain("wk", (0.01, 0.01, 0.01), 0.9))
            f = kit.lathe("flame", [(0, 0.0), (0.0045, 0.006), (0.0058, 0.014), (0.0040, 0.026), (0.0014, 0.038), (0, 0.044)], kit.emit("fl", (1.0, 0.50, 0.14), 26), 24)
            f.location = (x, -0.10, 1.02 + h + 0.005)
            f.visible_shadow = False
            f.lightgroup = "candle"
            l = kit.point("cl", (x, -0.115, 1.02 + h + 0.03), 1.5, (1.0, 0.52, 0.20), 0.012)
            l.lightgroup = "candle"
        rim("cf", "candle", (0.35, -1.25, 1.10), (0, 0, 1.5), 5.5, (0.25, 0.25), (1.0, 0.60, 0.28))
        rim("mo", "moon", (-1.8, -1.6, 2.6), (0, 0, 1.5), 22, (0.5, 0.5), (0.45, 0.62, 1.0))
        def move(t):
            fade.outputs[0].default_value = ease(t, *turn)
            return [(fade.outputs[0], "default_value")]
        return move
    S.append(dict(name="c06", t0=t0, t1=t1, ks=span(t0, t1, 3), stage=stage, cam=lambda t: (lerp3((-0.34, -1.30, 1.36), (0.05, -0.84, 1.55), ease(t, t0, t1)), lerp3((0.0, 0, 1.40), (0.0, 0, 1.535), ease(t, t0, t1)), ease(t, t0, t1, -5, 1), 42),
                  lamps=lambda t: dict(candle=(0.82 + 0.12 * wob(t, 61, 5) + 0.10 * wob(t, 62, 2)) * (1 - 0.70 * ease(t, w(53), w(58))), moon=0.35 + 0.75 * ease(t, w(53), w(58))), groups=("candle", "moon"), hand=0.3, dust=50, ev=0.25))

    # 7, 8. the mansion; the school
    t0, t1 = t1, w(67) - 0.20
    cut = w(65) - 0.02

    def cam(t):
        k = ease(t, t0, t1, fn=lambda x: min(max(x, 0), 1))
        return lerp3((-3.4, -13.6, 1.0), (-2.0, -11.2, 1.7), k), lerp3((0.2, 0, 4.9), (0.1, 0, 3.9), k), ease(t, t0, t1, -2, 0.5), 58
    for nm, a, b, sch in (("c07", t0, cut, False), ("c08", cut, t1, True)):
        def stage(sch=sch):
            import sets
            C = sets.casarao(sch)
            C["moon"].lightgroup = "moon"
            import bpy
            for o in bpy.context.scene.objects:
                if o.name.startswith("gls") and o.data.materials[0].name == "warm":
                    o.lightgroup = "win"
            rim("fl", "flash", (6, -14, 12), (0, 0, 3), 9000, (2, 2), (0.75, 0.85, 1.0))
        S.append(dict(name=nm, t0=a, t1=b, ks=span(a, b, 3), stage=stage, cam=cam, lamps=lambda t: dict(moon=1.3, win=0.75 + 0.2 * wob(t, 71, 3), flash=0.75 * math.exp(-abs(t - cut) * 9) + 0.5 * math.exp(-abs(t - cut - 0.22) * 14)),
                      groups=("moon", "win", "flash"), hand=0.3, sky=True, ev=0.45, rain=0.6, fog=(0.012, (0.006, 0.008, 0.012))))

    # 9. three stalls
    t0, t1 = t1, w(73) - 0.16
    y9 = lambda t: ease(t, t0, t1, 1.55, 3.55)
    tp = lambda t: A([0.55, y9(t) - 0.35, 1.25])
    aimy = lambda t: ease(t, w(69) - 0.2, we(72) + 0.1, 2.7, 4.6)
    tdir = lambda t: A([2.35, aimy(t), 0.95 + 0.12 * wob(t, 91, 0.7)]) - tp(t)

    def stage():
        room(open_=(1.28, 1.12, 0.0), puddles=[(1.5, 4.9, 1.0, 0.2)])
        s = torchlight(power=120, angle=38)
        def move(t):
            point_torch(s, tuple(tp(t)), tdir(t))
            return [(s, "location"), (s, "rotation_quaternion")]
        return move
    S.append(dict(name="c09", t0=t0, t1=t1, ks=span(t0, t1, 6), stage=stage, cam=lambda t: (A([0.62, y9(t) - 0.7, 1.50]), A([2.35, ease(t, t0, t1, 3.0, 5.2), 1.12]), ease(t, t0, t1, 2, -1), 56),
                  lamps=lambda t: dict(front=0.0, back=0.05 * flick(t, 260), moon=0.9, torch=1.0), groups=("front", "back", "moon", "torch"), fog=FOG, hand=0.9, dust=90, ev=0.5,
                  beam=lambda t: (tp(t), tdir(t), 19, 0.8)))

    # 10. locked, from the inside
    t0, t1 = t1, w(78) - 0.18

    def lockroom(turning=None):
        r = room()
        rim("k", "key", (1.45, 4.55, 1.75), tuple(LOCK3), 10, (0.16, 0.16), (1.0, 0.86, 0.66))
        rim("k2", "key", (1.75, 5.95, 1.35), tuple(LOCK3), 2.0, (0.06, 0.3), (0.55, 0.75, 1.0))
        return r
    S.append(dict(name="c10", t0=t0, t1=t1, ks=span(t0, t1, 3.6), stage=lambda: lockroom() and None,
                  cam=lambda t: (lerp3((1.42, 4.90, 1.36), LOCK3 + A([-0.21, -0.06, 0.05]), ease(t, t0, we(76))), lerp3((2.2, 5.45, 1.18), LOCK3 + A([0, 0, 0.004]), ease(t, t0, w(75) + 0.3)), ease(t, t0, t1, 4, -1), ease(t, t0, we(76), 50, 40)),
                  lamps=lambda t: dict(front=0.0, back=0.10 * flick(t, 270), moon=0.8, key=1.0), groups=("front", "back", "moon", "key"), fog=FOG, hand=0.6, dust=20, ev=0.35))

    # 11. two feet
    t0, t1 = t1, w(87) - 0.22

    def stage():
        room(wet=0.52, puddles=[(2.35, 5.5, 0.8, 0.30), (1.6, 5.0, 0.6, 0.18)])
        person("loira", (2.52, 5.55, 0), math.radians(90))
        rim("k", "key", (0.85, 4.35, 0.35), (2.3, 5.5, 0.10), 9, (0.10, 0.10), (1.0, 0.86, 0.66)).data.spread = math.radians(50)
        rim("k2", "rimx", (3.1, 5.9, 0.9), (2.5, 5.5, 0.1), 2.2, (0.15, 0.15), (0.5, 0.72, 1.0))
    S.append(dict(name="c11", t0=t0, t1=t1, ks=span(t0, t1, 4), stage=stage,
                  cam=lambda t: (lerp3((0.95, 4.60, 0.62), (1.52, 5.18, 0.085), ease(t, t0, w(83))) + A([0.16, 0.06, 0]) * ease(t, w(83), t1), lerp3((2.2, 5.5, 0.72), (2.45, 5.52, 0.105), ease(t, t0, w(83))), ease(t, t0, w(84), -5, 0), ease(t, t0, t1, 46, 33)),
                  lamps=lambda t: dict(front=0.0, back=0.06 * flick(t, 280), moon=0.6, key=0.42, rimx=1.0), groups=("front", "back", "moon", "key", "rimx"), fog=FOG, hand=0.45, dust=30, ev=0.4))

    # 12. he knocks. once; twice; three times
    hits = [w(91) + 0.02, w(95) + 0.05, w(98) + 0.10]
    KN = 0.62                                           # the knock plate runs from KN before to KN after

    def door_stage(nel="nelson_k", nl=(1.60, 4.98, 0), rot=-62):
        def stage():
            room(puddles=[(2.1, 5.4, 0.7, 0.2)])
            n = person(nel, nl, math.radians(rot))
            s = torchlight(power=16, angle=80)
            point_torch(s, (1.62, 5.52, 1.05), A([1.0, 0.03, 0.16]))
            rim("rk", "key", (0.9, 5.95, 2.45), (1.75, 5.1, 1.4), 7, (0.3, 0.3), (0.50, 0.70, 1.0))
            def move(t):
                n.location = (nl[0], nl[1], 0.004 * math.sin(t * 2.4))
                n.rotation_euler = (0, 0, math.radians(rot + 1.5 * wob(t, 12, 0.5)))
                return [(n, "location"), (n, "rotation_euler")]
            return move
        return stage
    dl = lambda t: dict(front=0.0, back=0.16 * flick(t, 300, deep=0.8), moon=0.9, torch=0.8, key=1.0)
    dg = ("front", "back", "moon", "torch", "key")
    a0, a1 = t1, hits[0] - 0.42
    S.append(dict(name="c12", t0=a0, t1=a1, ks=span(a0, a1, 3), stage=door_stage(), cam=lambda t: (lerp3((0.72, 3.62, 1.55), (0.80, 3.80, 1.55), ease(t, a0, a1)), A([2.0, 5.35, 1.36]), 1.5, 50),
                  lamps=dl, groups=dg, fog=FOG, hand=0.5, dust=60, ev=0.45))

    def kstage():
        room()
        h = person("fist_n", (0, 0, 0))
        rim("k", "key", (1.35, 4.75, 1.95), (2.1, 5.45, 1.45), 5, (0.2, 0.2), (1.0, 0.86, 0.66))
        rim("kb", "key", (1.7, 6.0, 1.9), (2.1, 5.45, 1.45), 2, (0.1, 0.3), (0.5, 0.7, 1.0))
        def move(t):                                    # t runs from -KN to KN around the blow
            x = math.exp(-(t / (0.060 if t < 0 else 0.085)) ** 2)
            up = ease(t, -0.55, -0.14)
            h.location = (2.137 - 0.135 * (1 - x) * (0.55 + 0.45 * up) - 0.02, 5.46, 1.44 + 0.045 * (1 - x))
            h.rotation_euler = (math.radians(13 + 22 * (1 - x)), math.radians(14), math.radians(-76))
            return [(h, "location"), (h, "rotation_euler")]
        return move
    kks = sorted({round(x, 4) for x in [-KN, -0.45, -0.32, -0.22, -0.16, -0.12, -0.085, -0.055, -0.028, 0.0, 0.035, 0.07, 0.11, 0.17, 0.28, 0.44, KN]})
    e1 = [min(hits[0] + 0.75, w(92) - 0.10), min(hits[1] + 0.70, w(96) - 0.10), w(99) - 0.14]
    for i, (nm, h) in enumerate(zip(("c13", "c15", "c17"), hits)):
        b0 = [a1, hits[1] - 0.45, hits[2] - 0.50][i]
        S.append(dict(name=nm, src="c13", t0=b0, t1=e1[i], ks=kks, off=h, stage=kstage, cam=lambda t: (A([1.50, 5.12, 1.56]), A([2.2, 5.58, 1.43]), 3, 46), lamps=lambda t, i=i: dict(front=0.0, back=0.14, moon=1.0, key=[1.0, 0.85, 0.7][i]),
                      groups=("front", "back", "moon", "key"), hand=0.7, dust=20, ev=0.35, shake=[(h, 1.0 + 0.5 * i)], zoom=[1.0, 1.14, 1.32][i]))
    b0, b1 = e1[0], S[-2]["t0"]
    S.append(dict(name="c14", t0=b0, t1=b1, ks=span(b0, b1, 3), stage=door_stage(), cam=lambda t: (lerp3((1.18, 6.02, 1.62), (1.22, 5.96, 1.62), ease(t, b0, b1)), A([1.86, 5.10, 1.56]), -2, 38), lamps=dl, groups=dg, fog=FOG, hand=0.5, dust=30, ev=0.45))
    d0, d1 = e1[1], S[-2]["t0"]

    def fstage():
        room()
        n = person("nelson_l", (1.55, 5.0, 0), math.radians(-112))
        rim("fk", "key", (2.1, 4.3, 2.0), (1.6, 5.0, 1.62), 3.0, (0.2, 0.2), (0.55, 0.72, 1.0))
        rim("fw", "warm", (2.1, 5.2, 1.0), (1.6, 5.0, 1.6), 0.9, (0.12, 0.12), (1.0, 0.72, 0.42))
        def move(t):
            n.location = (1.55 + 0.05 * ease(t, d0, d1), 5.0, 0.004 * math.sin(t * 2.4))
            return [(n, "location")]
        return move
    S.append(dict(name="c16", t0=d0, t1=d1, ks=span(d0, d1, 4), stage=fstage, cam=lambda t: (lerp3((2.16, 4.66, 1.62), (2.10, 4.70, 1.63), ease(t, d0, d1)), A([1.62, 4.98, 1.63]), 2, 31),
                  lamps=lambda t: dict(front=0.0, back=0.2 * flick(t, 310), moon=0.8, key=1.0, warm=1.0), groups=("front", "back", "moon", "key", "warm"), fog=FOG, hand=0.6, dust=20, ev=0.4))

    # 13. somebody answers
    t0, t1 = e1[2], w(101) - 0.35

    def stage():
        room(puddles=[(2.1, 5.4, 0.7, 0.2)])
        person("loira", (2.52, 5.55, 0), math.radians(90))
        rim("k", "key", (0.9, 4.5, 1.5), (2.2, 5.5, 1.3), 5.5, (0.12, 0.12), (1.0, 0.86, 0.66)).data.spread = math.radians(46)
        rim("in", "inside", (3.0, 5.5, 1.9), (2.4, 5.55, 0.0), 3.5, (0.3, 0.3), (0.60, 0.95, 0.90))
    S.append(dict(name="c18", t0=t0, t1=t1, ks=span(t0, t1, 3), stage=stage, cam=lambda t: (lerp3((0.62, 5.36, 1.12), (1.12, 5.44, 1.16), ease(t, t0, t1)), lerp3((2.2, 5.53, 1.14), (2.2, 5.53, 1.22), ease(t, t0, t1)), ease(t, t0, t1, 0, -2.5), 58),
                  lamps=lambda t: dict(front=0.0, back=0.10 * flick(t, 320), moon=0.9, key=0.75, inside=1.5 * ease(t, lo(3) - 0.15, lo(3) + 0.15) * (0.8 + 0.2 * flick(t, 321))), groups=("front", "back", "moon", "key", "inside"),
                  fog=FOG, hand=0.5, dust=50, ev=0.4))

    # 14. the bolt
    t0, t1 = t1, w(106) - 0.30
    g0, g1 = w(103) - 0.05, we(105) + 0.10

    def stage():
        r = lockroom()
        def move(t):
            k = ease(t, g0, g1, fn=lambda x: 0.35 * smooth(x / 0.35) + 0.65 * smooth((x - 0.5) / 0.5))
            r["turn"][2].rotation_euler = (math.radians(-90 * k), 0, 0)
            r["slide"][2].location = (0, -0.0212 * k, 0)
            return [(r["turn"][2], "rotation_euler"), (r["slide"][2], "location")]
        return move
    S.append(dict(name="c19", t0=t0, t1=t1, ks=span(t0, t1, 5), stage=stage, cam=lambda t: (LOCK3 + lerp3((-0.150, -0.060, 0.035), (-0.118, -0.035, 0.022), ease(t, t0, t1)), LOCK3 + A([0, 0, 0.003]), ease(t, t0, t1, -5, 2), 38),
                  lamps=lambda t: dict(front=0.0, back=0.10 * flick(t, 330), moon=0.8, key=1.0), groups=("front", "back", "moon", "key"), hand=0.35, dust=6, ev=0.35))

    # 15. open it, or run
    t0, t1 = t1, D
    end = D - 0.75
    opn = lambda t: ease(t, t0 + 0.3, D - 0.5, 0.05, 0.37, fn=lambda x: smooth(x) * 0.8 + 0.2 * min(max(x, 0), 1))

    def stage():
        r = room(puddles=[(1.9, 5.1, 0.9, 0.24)])
        n = person("nelson", (1.42, 5.24, 0), math.radians(-74))
        gg = person("loira", (2.56, 5.63, 0), math.radians(125))
        s = torchlight(power=13, angle=44)
        point_torch(s, (1.42 + 0.36 * math.cos(1.2915) + 0.56 * math.sin(1.2915), 5.24 - 0.36 * math.sin(1.2915) + 0.56 * math.cos(1.2915), 1.224), A([1.0, 0.92, 0.12]))
        rim("rk", "key", (0.7, 5.9, 2.5), (1.4, 5.2, 1.4), 5, (0.3, 0.3), (0.50, 0.70, 1.0))
        rim("in", "inside", (3.15, 5.45, 2.0), (2.3, 5.4, 0.3), 5.0, (0.3, 0.3), (0.60, 0.95, 0.90))
        rim("gk", "ghost", (1.80, 5.05, 1.95), (2.56, 5.70, 1.55), 1.8, (0.10, 0.10), (0.75, 0.92, 1.0))
        def move(t):
            r["doors"][2].rotation_euler = (0, 0, -opn(t))
            n.location = (1.42, 5.24, 0.004 * math.sin(t * 2.4))
            return [(r["doors"][2], "rotation_euler"), (n, "location")]
        return move
    peek = [(we(124) + 0.55, 0.16), (we(124) + 1.05, 0.10), (we(124) + 1.55, end - we(124) - 1.55)]

    def lamps(t):
        q = blackout(t, [(end, 9)])
        g = 1.0 * any(a <= t < a + d for a, d in peek)
        return dict(front=0.0, back=0.13 * q * flick(t, 340, deep=0.8), moon=0.8 * q, torch=0.55 * q, key=1.0 * q, inside=(0.55 + 0.45 * flick(t, 341, 8)) * q * (0.35 if g else 1.0), ghost=1.35 * g * q)
    S.append(dict(name="c20", t0=t0, t1=D, ks=span(t0, D, 2.4), stage=stage, cam=lambda t: (lerp3((0.40, 3.75, 1.38), (0.80, 4.22, 1.52), ease(t, t0, D, fn=lambda x: min(max(x, 0), 1))), lerp3((2.15, 5.52, 1.28), (2.30, 5.60, 1.50), ease(t, t0, D)), ease(t, t0, D, -3, 2), ease(t, t0, D, 56, 38)),
                  lamps=lamps, groups=("front", "back", "moon", "torch", "key", "inside", "ghost"), fog=FOG, shake=[(peek[2][0], 1.3)], hand=0.5, dust=60, ev=0.45, card=True, vis=lambda t: any(a <= t < a + d for a, d in peek), pairs=[x for a, d in peek for x in (a, a + d)]))
    S.sort(key=lambda s: s["t0"])
    title = (dark + 0.35, S[0]["t1"])
    vote = dict(a=w(108) - 0.1, b=w(114) - 0.1, end=w(119) - 0.05, left=("CURTIU", "ABRE A PORTA"), right=("COMENTOU “CORRE”", "SAI DALI"))
    cues = dict(see=see, dark=dark, outs=outs, hear=hear, cut=cut, hits=hits, turn=(g0, g1), end=end, peek=peek, steps=(S[1]["t0"], w(22) - 0.18), portrait=(w(39) - 0.2, w(59) - 0.18), mansion=(w(59) - 0.18, w(67) - 0.2),
                bath=w(67) - 0.2, feet=w(84), choice=t0)
    return dict(T=T, S=S, title=title, vote=vote, cues=cues)


def film_of(kind):
    F = {"pov": pov, "cls": cls}[kind]()
    for s in F["S"]:
        for p in s.get("pairs", []):                 # something jumps here: one key on each side, a hair apart
            s["ks"] = sorted({k for k in s["ks"] if abs(k - p) > 0.05} | {round(p - 0.004, 4), round(p + 0.004, 4)})
    return F


FILMS = {k: (lambda k=k: film_of(k)) for k in ("pov", "cls")}

if __name__ == "__main__":
    tot = 0
    for k, f in FILMS.items():
        F = f()
        n = sum(len(s["ks"]) for s in F["S"] if s.get("src", s["name"]) == s["name"])
        tot += n
        print(k, F["T"].DURATION, "keys", n)
        for a, b in zip(F["S"], F["S"][1:]):
            assert abs(a["t1"] - b["t0"]) < 1e-6, (a["name"], a["t1"], b["name"], b["t0"])
        print("  ", " ".join("%s[%.1f-%.1f:%d]" % (s["name"], s["t0"], s["t1"], len(s["ks"])) for s in F["S"]))
    print(tot)
