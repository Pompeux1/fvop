"""The film, shot by shot. Camera and light are plain functions of time (used by Blender for the keys and again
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
def person(name, loc, rot=0.0, scale=1.0):
    """A character standing at loc, facing +y turned by rot; and its knobs."""
    import chars
    r = chars.load(name)
    r.location, r.rotation_euler = loc, (0, 0, rot)
    r.scale = (scale,) * 3
    return r, chars.knobs(r)


def rim(name, group, loc, target, power, size=(0.4, 0.4), col=(1, 1, 1)):
    import kit
    from mathutils import Vector
    l = kit.area(name, loc, (0, 0, 0), size, power, col)
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    l.lightgroup = group
    return l


def up_of(r):
    return [o for o in r.children_recursive if o.type == "EMPTY" and o.name.startswith("up")][0]


def eyes_of(r):
    return [o for o in r.children_recursive if o.name.startswith("eye")]


def gaze(r):
    """Remembers how the eyes rest; look(dx, dy) in degrees."""
    import math as m
    from mathutils import Matrix
    E = [(o, o.matrix_basis.copy()) for o in eyes_of(r)]
    def look(dx, dy=0.0):
        out = []
        for o, b in E:
            o.rotation_mode = "QUATERNION"
            q = (b.to_3x3().normalized() @ Matrix.Rotation(m.radians(dx), 3, "Z") @ Matrix.Rotation(m.radians(dy), 3, "X")).to_quaternion()
            o.rotation_quaternion = q
            out.append((o, "rotation_quaternion"))
        return out
    return look


def mouth(T, take, a, b, t, k=1.0):
    """How open a talking mouth is at t: up on every word, closed between."""
    v = 0.0
    for i in range(a, b + 1):
        w0, w1 = T.W[(take, i)]
        if w0 - 0.05 <= t <= w1 + 0.05:
            u = (t - w0) / max(0.08, w1 - w0)
            v = max(v, math.sin(math.pi * min(1, max(0, u))) ** 0.6 * (0.65 + 0.35 * math.cos(i * 2.1 + u * 9)))
    return k * v


NIGHT = lambda k=1.0: dict(sky=1.0 * k, moon=0.75 * k)
FOGN = (0.030, 0.043, 0.055)                                          # mist under the moon
FOGD = (0.115, 0.075, 0.055)                                          # and at sunset
LEV = 0.0


def mae_dagua():
    T = tl.Timeline("regras")
    w, we = T.w, T.we
    h = [T.w(i) for i in (30, 53, 63, 76, 88, 121)]
    ma, av = (lambda i: T.W[("mae", i)]), (lambda i: T.W[("avo", i)])
    D = T.DURATION
    S = Reel()

    def add(name, t0, t1, fps, stage, cam, lamps, groups, extra=(), **k):
        S.append(dict(name=name, t0=t0, t1=t1, ks=k.pop("ks", None) or span(t0, t1, fps, extra), stage=stage, cam=cam, lamps=lamps, groups=groups, **k))

    # ------------------------------------------------------------------ 1. hook: something is already looking at you
    A0, A1 = (0.09, 3.08, 0.140), (0.03, 3.32, 0.120)
    HY = 4.35
    t0, t1 = 0.0, w(9) - 0.15
    dip = w(5) + 0.10

    def eyes_stage(up_t):
        def stage():
            import sets
            sets.river(jet=False, hut=False, clear=[(0, HY, 1.3)])
            r, k = person("mae_eyes", (0, HY, 0), math.pi)
            u = up_of(r)
            z0 = u.location[2]
            import chars
            rim("f", "fill", (0.9, 2.2, 1.1), (0, HY, 0.1), 14.0, (0.7, 0.5), (0.70, 0.92, 1.0))
            def move(t):
                l = up_t(t)
                u.location[2] = z0 + l
                return [(u, "location")] + chars.turn(k, "lift", l) + chars.turn(k, "phase", t * 0.9)
            return move
        return stage

    def cam(t):
        k = (t - 0.0) / 4.3
        return lerp3(A0, A1, k), (0.0, HY, 0.075 - 0.02 * k), -1.2 + 1.2 * k, 27

    add("s01", t0, t1, 4, eyes_stage(lambda t: -0.215 * smooth((t - dip) / 1.05)), cam,
        lambda t: dict(sky=1.7, moon=0.0, fill=1.8, eyes=0.95), ("sky", "moon", "fill", "eyes"), [dip],
        mist=(0.10, 0.55, FOGD), rings=lambda t: [(0, HY, dip + 0.55 + 0.33 * i, 0.10 - 0.02 * i, 0.20) for i in range(4)], sea=0.75, hand=0.5, ev=0.35)

    # ------------------------------------------------------------------ 2. garlic on the wrist
    t0, t1 = S[-1]["t1"], we(17) + 0.12

    def garlic_stage(at, rot, lampat, power=7):
        def stage():
            import sets
            sets.river(hut=False, leaves=0.7)
            r, k = person("braco", at, 0)
            r.rotation_euler = rot
            sets.lamparina(lampat, "lamp", power)
        return stage
    G = A([0.10, 1.9, 0.95])

    def cam(t):
        k = ease(t, t0, t1 + 0.6)
        a = 0.10 + 0.55 * k
        r = 1.12 - 0.22 * k
        q = G + r * A([0.26 * math.sin(a), 0.24 * math.cos(a), 0.31])
        return q, G + A([0.0, -0.018, 0.012]), 6 - 8 * k, 32, float(np.linalg.norm(q - G)) - 0.035
    add("s02", t0, t1, 4, garlic_stage(tuple(G), (0.0, 0.0, 0.25), (0.34, 2.12, 0.86), 9), cam,
        lambda t: dict(sky=0.75, moon=0.2, lamp=1.0 + 0.10 * wob(t, 3, 5)), ("sky", "moon", "lamp"), dof=(0.4, 7.0), mist=(0.06, 0.5, FOGD), sea=0.8, spp=6, hand=0.7, ev=0.45, dust=30)

    # ------------------------------------------------------------------ 3. title over the river
    t0, t1 = S[-1]["t1"], w(18) - 0.12
    TITLE = (t0 + 0.10, t1)

    def stage():
        import sets
        sets.river(jet=False, hut=False, night=True)

    def cam(t):
        k = (t - t0) / (t1 - t0)
        return A([0.3 - 0.2 * k, 3.0 + 3.0 * k, 0.55 + 0.35 * k]), A([0.35, 30, 4.2]), 0, 52
    add("s03", t0, t1, 4, stage, cam, lambda t: NIGHT(1.35), ("sky", "moon"), mist=(0.085, 0.8, FOGN), sea=1.3, hand=0.4, ev=0.3, flies=(26, 1.0))

    # ------------------------------------------------------------------ 4. the oldest ones: the grandmother on the porch
    t0, t1 = S[-1]["t1"], w(24) - 0.12
    AP = A([0.02, -4.55, 0.95])

    def avo_stage(clear=False):
        import sets
        sets.river(leaves=0.7)
        r, k = person("avo", tuple(AP), -0.05)
        import bpy
        hd = [o for o in r.children_recursive if o.name.startswith("mao")][0]
        bpy.context.view_layer.update()
        p = hd.matrix_world.translation
        L = sets.lamparina((p[0], p[1], p[2] - 0.285), "lamp", 5)
        rim("al", "lamp", tuple(AP + A([0.75, 1.5, 1.05])), tuple(AP + A([0, 0, 1.36])), 9, (0.5, 0.5), (1.0, 0.60, 0.28))
        rim("af", "fill", (-1.3, -2.2, 2.6), tuple(AP + A([0, 0, 1.3])), 16, (0.9, 0.9), (0.70, 0.84, 1.0))
        return r, k, L

    def stage():
        import chars
        import math as m
        r, k, L = avo_stage()
        lk = gaze(r)
        def move(t):
            L.rotation_euler = (0.05 * m.sin(t * 2.1), 0.03 * m.sin(t * 1.7), 0)
            return [(L, "rotation_euler")] + lk(-4 + 3 * wob(t, 4, .4), -2)
        return move

    def cam(t):
        k = ease(t, t0, t1 + 0.5)
        return lerp3((0.80, -0.35, 1.55), (0.40, -1.75, 1.95), k), lerp3((0.03, -4.6, 1.98), (0.04, -4.6, 2.12), k), 0, 38 - 3 * k
    add("s04", t0, t1, 4, stage, cam, lambda t: dict(sky=0.42, moon=0.25, lamp=1.45 + 0.14 * wob(t, 3, 5), fill=1.1), ("sky", "moon", "lamp", "fill"), mist=(0.05, 0.6, FOGD), hand=0.6, ev=0.35, flies=(18, 0.8))

    # ------------------------------------------------------------------ 5. whoever broke one: an empty canoe
    t0, t1 = S[-1]["t1"], h[0] - 0.12

    def stage():
        import sets
        sets.river(jet=False, hut=False, night=True, clear=[(0, 6.5, 2.2)])
        c = sets.canoe((0.2, 6.6, 0.0), 0.5)
        rim("cf", "fill", (-2.4, 4.2, 2.6), (0.2, 6.6, 0), 60, (1.0, 1.0), (0.62, 0.82, 1.0))
        def move(t):
            u = t - t0
            c.location = (0.15 + 0.11 * u, 6.4 + 0.20 * u, 0.004 * math.sin(t * 2))
            c.rotation_euler = (0.02 * math.sin(t * 1.5), 0.045 * math.sin(t * 1.9), 0.45 + 0.10 * u)
            return [(c, "location"), (c, "rotation_euler")]
        return move

    def cam(t):
        k = (t - t0) / (t1 - t0)
        return A([-1.7 + 0.5 * k, 1.9 + 0.7 * k, 2.1 - 0.35 * k]), A([0.25, 7.2, 0.45]), -2 + 2 * k, 50
    add("s05", t0, t1, 4, stage, cam, lambda t: dict(sky=2.0, moon=1.3, fill=1.2), ("sky", "moon", "fill"), mist=(0.12, 0.6, FOGN), sea=0.9, hand=0.5, ev=0.6,
        rings=lambda t: [(0.15 + 0.11 * (q - t0), 6.4 + 0.2 * (q - t0), q, 0.045, 0.26) for q in np.arange(t0 - 4, t1, 0.8)])

    # ------------------------------------------------------------------ 6. rule one, first hour: noon. She is there in full light too
    o = lambda i: T.W[("horas", i)]
    t0, t1 = S[-1]["t1"], o(10)[0] - 0.12

    def stage():
        import sets
        import chars
        sets.river(jet=False, hut=False, dusk=1.0, noon=True, moon_at=(-58, 62), clear=[(0, 10.5, 1.6)])
        r, k = person("mae_neck", (0.0, 10.5, -0.05), math.pi)
        rim("nf", "fill", (0.8, 8.2, 0.9), (0, 10.5, 0.15), 30, (0.7, 0.5), (0.9, 1.0, 0.95))
        return lambda t: chars.turn(k, "phase", t * 0.8) + chars.turn(k, "smile", 0.0)

    def cam(t):
        k = ease(t, t0, t1, fn=lambda x: x)
        return A([0.45 - 0.35 * k, 4.6 + 2.2 * k, 0.62 - 0.14 * k]), A([0.0, 14.0, -0.05 - 0.35 * k]), 1.5 - 1.5 * k, 46 - 8 * k
    add("s06n", t0, t1, 3.6, stage, cam, lambda t: dict(sky=(2.1, 2.1, 1.95), moon=3.0, fill=1.4, eyes=0.8), ("sky", "moon", "fill", "eyes"), mist=(0.004, 0.7, (1.5, 1.5, 1.3)), sea=0.7, hand=0.6, ev=0.55)

    # ------------------------------------------------------------------ 6b. second hour: six in the evening, the sun goes down on the river
    t0, t1 = S[-1]["t1"], w(44) - 0.12

    def stage():
        import sets
        sets.river(hut=False, moon_at=(83, 24))

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((0.7, -2.4, 3.6), (0.35, -0.6, 1.75), k), lerp3((0.25, 16.5, 1.6), (0.4, 18, 3.4), k), 0, 56

    def lamps(t):
        k = ease(t, o(12)[0], t1 - 0.2)
        a = lerp3((1.5, 1.45, 1.45), (0.09, 0.15, 0.30), k ** 0.7)
        return dict(sky=tuple(a), moon=0.8 * k ** 2)
    add("s06", t0, t1, 3.8, stage, cam, lamps, ("sky", "moon"), mist=(0.07, 0.9, lambda t: tuple(lerp3(FOGD, FOGN, ease(t, o(12)[0], t1 - 0.2)))), sea=1.2, hand=0.4, ev=0.3, flies=(30, 0.9))

    # ------------------------------------------------------------------ 7. from the water, something watches him
    t0, t1 = S[-1]["t1"], h[1] - 0.12
    RP = A([0.05, 2.55, 0.42])

    def stage():
        import sets
        sets.river(leaves=0.8)
        r, k = person("raimundo_stand", tuple(RP), 0.15)
        rim("rf", "fill", (2.4, 4.6, 2.6), tuple(RP + A([0, 0, 1.2])), 9, (0.8, 0.8), (0.62, 0.80, 1.0))
        rim("rb", "lamp", (-0.9, -0.6, 2.5), tuple(RP + A([0, 0, 1.3])), 34, (0.5, 0.5), (1.0, 0.62, 0.30))
        lk = gaze(r)
        def move(t):
            r.rotation_euler = (0.010 * math.sin(t * 1.3), 0.014 * math.sin(t * 0.9), 0.15 + 0.05 * wob(t, 2, 0.5))
            return [(r, "rotation_euler")] + lk(6 * wob(t, 8, 0.5), -14)
        return move

    def cam(t):
        k = ease(t, t0, t1, fn=lambda x: x ** 1.15)
        return A([1.7 - 1.0 * k + 0.05 * math.sin(t * 1.7), 11.5 - 4.4 * k, 0.10 + 0.035 * math.sin(t * 2.2)]), A([0.02, 2.5, 1.32]), 2.0 * math.sin(t * 1.1), 25
    add("s07", t0, t1, 4, stage, cam, lambda t: dict(sky=(0.45, 0.42, 0.55), moon=0.6, lamp=1.9, fill=0.5), ("sky", "moon", "lamp", "fill"), mist=(0.055, 0.6, (0.026, 0.033, 0.042)), sea=1.1, hand=0.9, ev=0.55, flies=(24, 0.8))

    # ------------------------------------------------------------------ 8. rule two: tied to the wrist
    t0, t1 = S[-1]["t1"], av(0)[0] - 0.12
    G2 = A([1.02, 2.35, 1.02])
    q_ = lambda k: G2 + lerp3((0.31, 0.02, 0.27), (0.19, 0.24, 0.27), k)

    def cam(t):
        k = ease(t, t0, t1 + 0.4)
        return q_(k), G2 + lerp3((0.01, -0.065, 0.0), (0.0, -0.014, 0.012), k), -6 + 6 * k, 33, float(np.linalg.norm(q_(k) - G2)) - 0.03
    add("s08", t0, t1, 3.6, garlic_stage(tuple(G2), (0.05, 0.05, -0.10), (1.38, 2.16, 0.92), 9), cam,
        lambda t: dict(sky=(0.55, 0.62, 0.85), moon=0.8, lamp=1.0 + 0.10 * wob(t, 3, 5)), ("sky", "moon", "lamp"), dof=(0.5, 7.0), mist=(0.05, 0.5, FOGN), sea=0.8, spp=6, hand=0.7, ev=0.35, dust=30)

    # ------------------------------------------------------------------ 9. the grandmother speaks
    t0, t1 = S[-1]["t1"], av(7)[0] - 0.10
    HA = AP + A([0.0, 0.05, 1.385])

    def stage():
        import chars
        r, k, L = avo_stage()
        lk = gaze(r)
        def move(t):
            L.rotation_euler = (0.05 * math.sin(t * 2.1), 0.03 * math.sin(t * 1.7), 0)
            bl = max(0.0, 1 - abs(t - (av(5)[0] + 0.1)) / 0.12)
            return [(L, "rotation_euler")] + lk(7 + 2 * wob(t, 4, .4), -4) + chars.turn(k, "talk", mouth(T, "avo", 0, 11, t) * (1.0 if t < av(7)[0] - 0.1 else 0.5)) + chars.turn(k, "shut", bl) + chars.turn(k, "frown", 0.30 * (t > av(7)[0] - 0.3))
        return move

    def cam(t):
        k = ease(t, t0, t1 + 0.5)
        return HA + lerp3((0.55, 1.50, 0.02), (0.42, 1.18, 0.0), k), HA + A([0.03, 0, -0.06]), 1.5 - 1.5 * k, 28
    LA = lambda t: dict(sky=0.26, moon=0.2, lamp=1.15 + 0.12 * wob(t, 3, 5), fill=1.25)
    add("s09", t0, t1, 7, stage, cam, LA, ("sky", "moon", "lamp", "fill"), spp=6, hand=0.7, ev=0.35, dust=40)
    t0, t1 = S[-1]["t1"], h[2] - 0.12

    def cam(t):
        k = ease(t, t0, t1 + 0.5)
        return HA + lerp3((-0.22, 0.98, -0.10), (-0.16, 0.80, -0.08), k), HA + A([0.0, 0, -0.025]), -2 + 1.0 * k, 24
    add("s10", t0, t1, 7, stage, cam, LA, ("sky", "moon", "lamp", "fill"), spp=6, hand=0.7, ev=0.35, dust=40)

    # ------------------------------------------------------------------ 10. rule three: the toad stops singing
    t0, t1 = S[-1]["t1"], w(69) - 0.12
    FP = A([1.05, 5.0, 0.012])
    hush = w(67) + 0.12

    def stage():
        import sets
        sets.river(jet=False, hut=False, night=True, clear=[(1.0, 5.0, 0.9)])
        lm = sets.lily_mat()
        sets.lily(0.98, 5.02, 0.52, 0.6, lm, 5)
        sets.lily(0.05, 5.9, 0.44, 2.6, lm, 6)
        sets.lily(1.75, 6.1, 0.40, 1.6, lm, 7)
        f, th = sets.frog(tuple(FP), math.pi - 0.75, 1.15)
        rim("ff", "fill", (0.2, 4.1, 0.75), tuple(FP), 9, (0.25, 0.25), (0.80, 0.94, 1.0))
        rim("fl", "lamp", (1.7, 5.6, 0.5), tuple(FP), 7, (0.2, 0.2), (1.0, 0.72, 0.40))
        s0 = tuple(th.scale)
        def move(t):
            on = 1.0 if t < hush else max(0.0, 1 - (t - hush) / 0.18)
            q = on * (0.5 + 0.5 * math.sin((t - t0) * 2 * math.pi * 2.4)) ** 1.4
            th.scale = (s0[0] * (1 + 0.95 * q), s0[1] * (1 + 1.25 * q), s0[2] * (1 + 0.75 * q))
            f.scale = (1.15, 1.15, 1.15 * (1 + 0.025 * q))
            return [(th, "scale"), (f, "scale")]
        return move

    def cam(t):
        k = ease(t, t0, t1 + 0.3)
        q = lerp3((0.48, 4.42, 0.23), (0.72, 4.60, 0.115), k)
        return q, FP + A([0.0, 0.0, 0.045]), 2 - 2 * k, 27, float(np.linalg.norm(q - FP)) - 0.03
    add("s11", t0, t1, 9.6, stage, cam, lambda t: dict(sky=1.6, moon=1.0, fill=1.0, lamp=0.8), ("sky", "moon", "fill", "lamp"), dof=(0.5, 5.0), mist=(0.06, 0.5, FOGN), sea=0.5, spp=6, hand=0.4, ev=0.45,
        rings=lambda t: [(1.05, 5.0, q, 0.012, 0.07) for q in np.arange(t0 - 1, hush, 0.417)])

    # ------------------------------------------------------------------ 11. out of the water, slowly
    t0, t1 = S[-1]["t1"], h[3] - 0.12
    RW = A([0.35, 6.2, -1.32])

    def man(fear, look_=(0, 0), back=0.0, close=False):
        def stage():
            import sets
            import chars
            sets.river(leaves=0.8, clear=[(0.3, 6.2, 1.1)])
            r, k = person("raimundo_water", tuple(RW), 0.0)
            rim("mf", "fill", (1.6, 8.0, 1.6), (0.35, 6.2, 0.3), 9 if not close else 5, (0.6, 0.6), (0.66, 0.84, 1.0))
            rim("ml", "lamp", (-1.2, 4.6, 1.5), (0.35, 6.2, 0.3), 9, (0.4, 0.4), (1.0, 0.62, 0.30))
            lk = gaze(r)
            def move(t):
                u = t - t0
                r.location = (RW[0], RW[1] - back * u, RW[2] + 0.010 * math.sin(t * 2.0))
                o = [(r, "location")]
                lx = look_(t) if callable(look_) else look_
                o += lk(*lx) + chars.turn(k, "fear", fear(t) if callable(fear) else fear)
                bl = max(0.0, 1 - abs((t - t0) - 1.2) / 0.11) if not close else 0.0
                return o + chars.turn(k, "shut", bl)
            return move
        return stage

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((1.15, 9.2, 0.42), (0.85, 8.5, 0.34), k), A([0.30, 5.9, 0.36]), 1.0 - k, 38
    LM = lambda t: dict(sky=(0.55, 0.60, 0.82), moon=0.8, lamp=1.3, fill=0.75)
    MG = ("sky", "moon", "lamp", "fill")
    add("s12", t0, t1, 5, man(lambda t: 0.35 + 0.3 * smooth((t - w(72)) / 1.0), lambda t: (10 * wob(t, 6, 0.6), -6), 0.075), cam, LM, MG, mist=(0.06, 0.6, (0.024, 0.032, 0.042)), sea=0.55, hand=0.7, ev=0.55,
        rings=lambda t: [(0.35, 6.2 - 0.075 * (q - t0), q, 0.035, 0.30) for q in np.arange(t0 - 2, t1, 0.7)] + [(0.95 - 0.10 * (q - t0), 8.6 - 0.45 * (q - t0), q, 0.05, 0.16) for q in np.arange(w(72), t1, 0.12)], flies=(20, 0.7))

    # ------------------------------------------------------------------ 12. rule four: someone sings
    t0, t1 = S[-1]["t1"], w(83) - 0.12
    FC = RW + A([0.0, 0.06, 1.605])

    def stage4():
        mv = man(lambda t: 0.45 + 0.35 * smooth((t - w(81)) / 0.4), lambda t: (24 * smooth((t - w(80)) / 0.35) - 8, 0), 0.0, True)
        def stage():
            m = mv()
            person("mae_neck", (-3.30, 2.6, 0), -0.6)
            rim("bf", "eyes", (-2.0, 4.4, 1.2), (-3.30, 2.6, 0.2), 9, (0.5, 0.5), (0.6, 0.9, 1.0))
            return m
        return stage

    def cam(t):
        k = ease(t, t0, t1 + 0.4)
        return FC + lerp3((0.75, 0.95, 0.03), (0.56, 0.82, 0.02), k), FC + A([-0.05, 0, -0.03]), -1.5 + 1.5 * k, 27, 1.18 - 0.20 * k
    add("s13", t0, t1, 6, stage4(), cam, lambda t: dict(sky=(0.28, 0.36, 0.56), moon=0.8, lamp=0.85, fill=0.75, eyes=2.2 * smooth((t - w(80)) / 0.6)), MG + ("eyes",), dof=(1.1, 4.0), mist=(0.05, 0.6, (0.022, 0.030, 0.040)), sea=0.5, hand=0.8, ev=0.55)

    # ------------------------------------------------------------------ 13. do not look for it
    t0, t1 = S[-1]["t1"], h[4] - 0.12

    def stage():
        import sets
        sets.river(jet=False, hut=False, night=True)

    def cam(t):
        a = ease(t, t0, t0 + 0.95, -46, 24) + ease(t, t0 + 1.25, t0 + 2.0, 0, -24) + 1.5 * wob(t, 3, 0.6)
        r = math.radians(a)
        return A([0.35, 6.2, 0.40]), A([0.35 + 10 * math.sin(r), 6.2 + 10 * math.cos(r), 1.0]), 1.5 * wob(t, 8, 0.6), 48
    add("s14", t0, t1, 8, stage, cam, lambda t: NIGHT(2.4), ("sky", "moon"), mist=(0.14, 0.8, (0.042, 0.058, 0.072)), sea=1.0, hand=1.0, ev=0.4, sub=22, flies=(16, 0.7),
        rings=lambda t: [(0.3, 13.0, t0 + 0.9 + 0.3 * i, 0.12, 0.4) for i in range(5)])

    # ------------------------------------------------------------------ 14. rule five: in the middle of the river
    def there(y, x=0.0):
        def stage():
            import sets
            import chars
            sets.river(jet=False, hut=False, night=True, clear=[(0, y, 1.6), (0, 14, 1.6)], moon_at=(89, 13.5))
            r, k = person("mae_neck", (x, y, 0), math.pi)
            rim("nf", "fill", (x + 1.0, y - 2.2, 1.3), (x, y, 0.2), 26, (0.7, 0.5), (0.72, 0.92, 1.0))
            return lambda t: chars.turn(k, "phase", t * 0.8) + chars.turn(k, "smile", 0.0)
        return stage
    NG = ("sky", "moon", "fill", "eyes")
    t0, t1 = S[-1]["t1"], w(97) - 0.12

    def cam(t):
        k = ease(t, t0, t1, fn=lambda x: x)
        return A([0.30 - 0.2 * k, 8.2 + 1.9 * k, 0.42]), A([0.05, 18.2, 0.42 - 0.22 + 0.05 * k]), 0, 40 - 8 * k
    add("s15", t0, t1, 3.6, there(14.0), cam, lambda t: dict(sky=1.4, moon=1.0, fill=0.7, eyes=1.0 * smooth((t - w(92)) / 0.5)), NG, mist=(0.095, 0.6, FOGN), sea=0.6, hand=0.6, ev=0.4, flies=(16, 0.6))
    c1, c2, c3 = w(97) - 0.12, w(103) + 0.22, w(105) + 0.10
    LN = lambda t: dict(sky=1.4, moon=1.0, fill=0.75, eyes=0.95)

    def near(d0, d1, fov, t0, t1, z=0.36):
        def cam(t):
            k = (t - t0) / (t1 - t0)
            return A([0.10, 14.0 - d0 + (d0 - d1) * k, z]), A([0.0, 14.0, 0.17]), 0.8 * wob(t, 4, 0.6), fov
        return cam
    c4 = w(108) - 0.12
    add("s16", c1, c2, 4, there(14.0), near(4.3, 3.8, 33, c1, c2), LN, NG, mist=(0.085, 0.6, FOGN), sea=0.55, hand=0.7, ev=0.4, blink=[c2])
    add("s17", c2, c3, 5, there(14.0), near(2.2, 2.05, 33, c2, c3, 0.30), LN, NG, mist=(0.07, 0.6, FOGN), sea=0.5, hand=0.8, ev=0.4, blink=[c2, c3])
    add("s18", c3, c4, 5, there(14.0), near(1.15, 1.02, 33, c3, c4, 0.24), LN, NG, mist=(0.05, 0.6, FOGN), sea=0.45, hand=0.9, ev=0.35, blink=[c3])

    # ------------------------------------------------------------------ 15. do not look down
    t0, t1 = S[-1]["t1"], w(113) - 0.08
    UG = ("moon", "fill", "eyes")
    UC = (0.020, 0.052, 0.046)

    def below(who):
        def stage():
            import kit
            import bpy
            sc = bpy.context.scene.world
            sc.node_tree.nodes["Background"].inputs[0].default_value = (0.0, 0.0, 0.0, 1)
            l = rim("um", "moon", (0.8, -1.6, 3.0), (0, 0, -1.0), 330, (1.6, 1.6), (0.66, 0.98, 0.86))
            rim("uf", "fill", (1.6, 2.6, -0.6), (0, 0, -1.4), 60, (1.6, 1.6), (0.40, 0.85, 0.75))
            return who()
        return stage

    def legs():
        r, k = person("raimundo_hang", (0, 0, -1.36), 0.2)
        m, mk = person("mae_under", (0.75, -2.7, -3.65), 0.25)
        import chars
        def move(t):
            u = t - t0
            r.location = (0, 0, -1.36 + 0.03 * math.sin(t * 2.4))
            r.rotation_euler = (0.06 * math.sin(t * 1.9), 0.05 * math.sin(t * 2.3), 0.2)
            m.location = (0.55 - 0.40 * u, -2.3 + 0.30 * u, -3.55 + 0.40 * u)
            return [(r, "location"), (r, "rotation_euler"), (m, "location")] + chars.turn(mk, "phase", t * 2.6)
        return move

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((0.9, 2.3, -1.15), (0.55, 2.15, -1.55), k), lerp3((0.0, -0.1, -0.85), (0.10, -0.6, -1.75), k), 5 - 6 * k, 56
    add("s19", t0, t1, 6, below(legs), cam, lambda t: dict(moon=1.3, fill=1.2, eyes=1.4), UG, under=dict(col=UC, dens=0.30, light=1.5, dark=0.10), spp=6, hand=1.0, ev=0.5, dust=90)

    # ------------------------------------------------------------------ 16. she has no legs
    t0, t1 = S[-1]["t1"], h[5] - 0.12

    def tail():
        import chars
        m, mk = person("mae_under", (0, 0, -1.75), 0.35)
        def move(t):
            m.location = (0.0, 0.0, -1.75 + 0.03 * math.sin(t * 1.7))
            return [(m, "location")] + chars.turn(mk, "phase", t * 2.2)
        return move

    def cam(t):
        k = ease(t, t0 + 0.15, t1 - 0.5, fn=lambda x: smooth(x))
        q = lerp3((0.55, 1.75, -0.35), (1.15, 2.7, -2.35), k)
        return q, lerp3((0.0, 0.05, -0.42), (-0.05, -0.25, -2.05), k), 6 * math.sin(k * 3.1) - 3, 40 + 14 * k
    add("s20", t0, t1, 6, below(tail), cam, lambda t: dict(moon=1.1, fill=0.8, eyes=1.2), UG, under=dict(top=0.9, col=UC, dens=0.24, light=1.5, dark=0.10), spp=6, hand=0.8, ev=0.55, dust=90)

    # ------------------------------------------------------------------ 17. rule six: the baptism
    t0, t1 = S[-1]["t1"], ma(0)[0] - 0.12

    def rises(up_t, reach, speak, smile):
        def stage():
            import sets
            import chars
            sets.river(jet=False, hut=False, night=True, clear=[(0, 14, 1.8)])
            r, k = person("mae_chest", (0, 14.0, 0), math.pi)
            u = up_of(r)
            z0 = u.location[2]
            rim("nf", "fill", (1.1, 12.0, 1.3), (0, 14, 0.35), 26, (0.7, 0.5), (0.72, 0.92, 1.0))
            def move(t):
                l = up_t(t)
                u.location[2] = z0 + l
                return [(u, "location")] + chars.turn(k, "lift", l) + chars.turn(k, "phase", t * 0.8) + chars.turn(k, "reach", reach(t)) + chars.turn(k, "speak", speak(t)) + chars.turn(k, "smile", smile(t))
            return move
        return stage

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((-0.35, 11.7, 0.26), (-0.20, 12.25, 0.34), k), lerp3((0, 14, 0.22), (0, 14, 0.36), k), -2 + 2 * k, 34
    add("s21", t0, t1, 4.5, rises(lambda t: -0.20 + 0.20 * smooth((t - w(123) + 0.2) / 1.9), lambda t: 0.0, lambda t: 0.0, lambda t: 0.6 * smooth((t - w(125)) / 0.8)), cam, LN, NG, mist=(0.07, 0.6, FOGN), sea=0.5, hand=0.7, ev=0.4,
        rings=lambda t: [(0, 14, w(123) + 0.4 * i, 0.05, 0.24) for i in range(6)])
    t0, t1 = S[-1]["t1"], w(128) - 0.10

    def cam(t):
        k = ease(t, t0, t1)
        return lerp3((0.20, 12.72, 0.36), (0.06, 12.98, 0.36), k), lerp3((0.02, 14, 0.27), (0.03, 14, 0.30), k), 1.5 - 2 * k, 42 + 8 * k
    add("s22", t0, t1, 7, rises(lambda t: 0.0, lambda t: smooth((t - ma(0)[0]) / 1.5), lambda t: mouth(T, "mae", 0, 4, t, 0.95), lambda t: 0.45), cam, lambda t: dict(sky=1.4, moon=1.0, fill=0.75, eyes=0.95 + 0.25 * smooth((t - ma(1)[0]) / 1.0)), NG,
        mist=(0.05, 0.6, FOGN), sea=0.5, hand=0.9, ev=0.4, rings=lambda t: [(0.18, 13.7, ma(0)[0] + 0.25 * i, 0.05, 0.12) for i in range(7)])

    # ------------------------------------------------------------------ 18. do not answer
    t0, t1 = S[-1]["t1"], w(130) - 0.10

    def stage6():
        mv = man(1.0, lambda t: (0, 1), 0.0, True)
        def stage():
            import bpy
            import chars
            m = mv()
            r = [o for o in bpy.context.scene.objects if o.name.startswith("raimundo_water") and o.parent is None][0]
            k = chars.knobs(r)
            def move(t):
                q = smooth((t - t1 + 0.55) / 0.4)
                return m(t) + chars.turn(k, "talk", q) + chars.turn(k, "fear", 1 - q)
            return move
        return stage

    def cam(t):
        k = ease(t, t0, t1)
        return FC + lerp3((-0.34, 0.88, -0.04), (-0.20, 0.72, -0.03), k), FC + A([0, 0, -0.030]), 2.0 - 3 * k, 27, 0.86 - 0.20 * k
    add("s23", t0, t1, 7, stage6(), cam, lambda t: dict(sky=(0.55, 0.60, 0.82), moon=0.8, lamp=2.4, fill=0.45), MG, dof=(0.8, 2.8), mist=(0.05, 0.6, (0.022, 0.030, 0.040)), sea=0.5, spp=6, hand=1.0, ev=0.2)

    # ------------------------------------------------------------------ 19. he answered
    t0, t1 = S[-1]["t1"], w(133) - 0.10

    def stage():
        import sets
        sets.river(night=True, hut=False)
        sets.lamparina((0.36, 2.72, 0.42), "lamp", 7)

    def cam(t):
        k = (t - t0) / (t1 - t0)
        return A([-0.55 + 0.1 * k, 0.4 + 0.35 * k, 1.75]), A([0.35, 6.4, 0.0]), 1.5 - 1.5 * k, 48
    add("s24", t0, t1, 4, stage, cam, lambda t: dict(sky=1.5, moon=1.0, lamp=1.0 * (1 - smooth((t - t1 + 0.55) / 0.12))), ("sky", "moon", "lamp"), mist=(0.075, 0.6, FOGN), sea=0.8, hand=0.8, ev=0.4,
        rings=lambda t: [(0.35 + 0.1 * math.sin(i * 2.3), 6.2 + 0.1 * math.cos(i * 1.7), t0 - 0.7 + 0.16 * i, 0.42 * 0.80 ** i, 0.42 - 0.03 * i) for i in range(10)] + [(0.35, 6.2, t0 + 0.9 + 0.23 * i, 0.03, 0.1) for i in range(5)], shake=[(t0, 0.9)])

    # ------------------------------------------------------------------ 20. morning
    t0, t1 = S[-1]["t1"], w(141) - 0.14
    GP = A([0.22, 2.72, 0.408])

    def stage():
        import chars
        import kit
        import sets
        sets.river(hut=False)
        g = chars.garlic()
        g.location = tuple(GP + A([0, 0, 0.006]))
        g.rotation_euler = (math.radians(9), math.radians(17), 0.9)
        rim("sun", "lamp", (2.3, 5.6, 1.55), tuple(GP), 420, (0.35, 0.35), (1.0, 0.66, 0.36))
        rim("sb", "sky", (-0.9, 1.5, 1.5), tuple(GP), 5, (1.0, 1.0), (0.80, 0.90, 1.0))
        sm = kit.plain("twine", (0.40, 0.29, 0.16), 0.9)
        r = np.random.default_rng(3)
        for q in range(2):
            p, a, P = GP + A([0.035, 0.030, 0.004]), 0.4 + q * 2.2, []
            for i in range(26):
                a += r.normal(0.14 * (1 - 2 * q), 0.22)
                p = p + A([math.cos(a), math.sin(a), 0]) * 0.011
                P.append(tuple(p))
            kit.tube("tw", P, 0.0012, sm, res=3)

    def cam(t):
        k = ease(t, t0, t1 + 0.3)
        q = lerp3((-0.02, 2.22, 0.60), (0.08, 2.36, 0.485), k)
        return q, GP + lerp3((0.0, 0.0, 0.035), (0.0, 0.0, 0.030), k), 0, 38 - 6 * k, float(np.linalg.norm(q - GP)) - 0.01
    add("s25", t0, t1, 3.5, stage, cam, lambda t: dict(sky=(2.6, 2.9, 3.4), lamp=1.0), ("sky", "lamp"), dof=(0.6, 5.0), mist=(0.10, 0.9, (0.80, 0.56, 0.38)), sea=0.7, hand=0.5, ev=0.65, dust=30)

    # ------------------------------------------------------------------ 21. and you? the first picture again
    t0, t1 = S[-1]["t1"], D
    rise = w(142) - 0.05

    def cam(t):
        k = (t - t1) / 4.3                                           # arrives where the film began, at the same pace
        return lerp3(A0, A1, k), (0.0, HY, 0.075 - 0.02 * k), -1.2 + 1.2 * k, 27
    add("s26", t0, t1, 4, eyes_stage(lambda t: -0.215 * (1 - smooth((t - rise) / 1.3))), cam, lambda t: dict(sky=1.7, moon=0.0, fill=1.8, eyes=0.95), ("sky", "moon", "fill", "eyes"), [rise],
        mist=(0.10, 0.55, FOGD), rings=lambda t: [(0, HY, rise - 0.15 + 0.33 * i, 0.09 - 0.012 * i, 0.20) for i in range(5)], sea=0.75, hand=0.5, ev=0.35)

    heads = [(i + 1, x - 0.10, T.we(j) + 0.42) for i, (x, j) in enumerate(zip(h, (31, 54, 64, 77, 89, 122)))]
    ends = [23.45, h[2] - 0.14, h[3] - 0.14, h[4] - 0.14, 61.15, w(130) - 0.12]
    tx = ["MEIO-DIA E 6 DA TARDE: LONGE DA ÁGUA", "ALHO AMARRADO NO PULSO", "OS SAPOS CALARAM? SAIA DEVAGAR", "NÃO PROCURE A VOZ", "NÃO PISQUE. NÃO OLHE PRA BAIXO", "NÃO RESPONDA"]
    at = [o(8)[0] + 0.45, w(58), w(69), w(83), w(97), w(128)]
    return dict(T=T, S=list(S), title=TITLE, vote=None, heads=heads, tags=[(i + 1, at[i], ends[i], tx[i]) for i in range(6)], cues={})


FILMS = {"regras": mae_dagua}
