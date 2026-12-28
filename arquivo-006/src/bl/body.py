"""People. The base mesh, its shapes and its skin weights are MakeHuman's (CC0); posing, clothes and hair are made here."""
import gzip
import json
import math
import os

import numpy as np
from mathutils import Matrix, Vector

D = os.path.join(os.path.dirname(__file__), "../../../arquivo-005/assets/body")
SRC = "/opt/bl/mh/anny/x/anny/data/mpfb2/targets"
_c = {}


def base():
    if "v" not in _c:
        v, vt, f, ft = [], [], [], []
        for l in open(D + "/base.obj"):
            if l.startswith("v "):
                v.append([float(x) for x in l.split()[1:4]])
            elif l.startswith("vt "):
                vt.append([float(x) for x in l.split()[1:3]])
            elif l.startswith("f "):
                q = [p.split("/") for p in l.split()[1:]]
                f.append([int(p[0]) - 1 for p in q])
                ft.append([int(p[1]) - 1 for p in q])
        _c.update(v=np.array(v), vt=np.array(vt), f=f, ft=ft, rig=json.load(open(D + "/rig.default.json")),
                  w=json.load(open(D + "/weights.default.json")), g=json.load(open(D + "/basemesh_vertex_groups.json")))
        if "weights" in _c["w"]:
            _c["w"] = _c["w"]["weights"]
        if "bones" in _c["rig"]:
            _c["rig"] = _c["rig"]["bones"]
    return _c


def target(name):
    p = os.path.join(D, "targets", os.path.basename(name) + ".target.gz")
    if not os.path.exists(p):
        import shutil
        shutil.copy(os.path.join(SRC, name + ".target.gz"), p)
    i, d = [], []
    for l in gzip.open(p, "rt"):
        q = l.split()
        if len(q) == 4 and q[0][0] != "#":
            i.append(int(q[0]))
            d.append([float(x) for x in q[1:]])
    return np.array(i, int), np.array(d, float).reshape(-1, 3)


def group(name):
    o = []
    for a, b in base()["g"][name]:
        o += range(a, b + 1)
    return np.array(o)


class Human:
    """verts in metres, z up, facing +y (its left hand on -x ... seen from the front, on the viewer's right)."""

    def __init__(self, targets, height=1.66):
        c = base()
        v = c["v"].copy()
        for n, k in targets.items():
            i, d = target(n)
            v[i] += d * k
        self.raw = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)
        b = self.raw[:13380]
        self.scale = height / (b[:, 2].max() - b[:, 2].min())
        z0 = b[:, 2].min()
        self.raw[:, 2] -= z0
        self.raw *= self.scale
        rig = c["rig"]
        self.head, self.tail, self.par = {}, {}, {}
        for n, r in rig.items():
            self.head[n], self.tail[n], self.par[n] = self._joint(r["head"]), self._joint(r["tail"]), r["parent"] or None
        self.order = []
        while len(self.order) < len(rig):
            for n in rig:
                if n not in self.order and (self.par[n] is None or self.par[n] in self.order):
                    self.order.append(n)
        self.W = np.zeros((len(self.raw), len(self.order)), np.float32)
        for j, n in enumerate(self.order):
            for i, w in c["w"].get(n, []):
                self.W[i, j] = w
        s = self.W.sum(1, keepdims=True)
        self.W = np.where(s > 0, self.W / np.maximum(s, 1e-6), 0)
        self.v = self.raw.copy()
        self.M = {n: Matrix.Identity(4) for n in self.order}

    def _joint(self, r):
        if r.get("strategy") == "CUBE":
            return self.raw[group(r["cube_name"])].mean(0)
        if r.get("strategy") == "MEAN":
            return self.raw[r["vertex_indices"]].mean(0)
        return self.raw[r["vertex_index"]]

    def pose(self, rots):
        """rots: {bone: [(axis, degrees), ...]} about world axes at the bone's rest head, parents first (forward kinematics)."""
        self.M = {}
        for n in self.order:
            R = Matrix.Identity(4)
            for ax, deg in rots.get(n, []):
                a = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[ax]) if isinstance(ax, str) else Vector(ax)
                R = Matrix.Rotation(math.radians(deg), 4, a) @ R
            h = Vector(self.head[n])
            L = Matrix.Translation(h) @ R @ Matrix.Translation(-h)
            self.M[n] = (self.M[self.par[n]] if self.par[n] else Matrix.Identity(4)) @ L
        A = np.array([[list(r) for r in self.M[n]] for n in self.order])
        T = np.einsum("vj,jab->vab", self.W, A)
        z = self.W.sum(1) < 0.5
        T[z] = np.eye(4)
        h = np.concatenate([self.raw, np.ones((len(self.raw), 1))], 1)
        self.v = np.einsum("vab,vb->va", T, h)[:, :3]
        return self

    def at(self, bone, tail=False):
        p = (self.tail if tail else self.head)[bone]
        return np.array(self.M[bone] @ Vector(p))

    def faces(self, idx):
        """Faces entirely inside a vertex set, reindexed."""
        s = np.zeros(len(self.raw), bool)
        s[idx] = True
        f = [q for q in base()["f"] if all(s[i] for i in q)]
        used = sorted({i for q in f for i in q})
        m = {o: k for k, o in enumerate(used)}
        return np.array(used), [[m[i] for i in q] for q in f]


def curl(side, k=1.0, thumb=1.0, spread=0.0):
    """A fist (k=1) or relaxed hand (k=.25) for the default rig, arms hanging in A pose: axis along the knuckles."""
    r = {}
    for f in range(2, 6):
        for j, d in ((1, 78), (2, 95), (3, 60)):
            r["finger%d-%d.%s" % (f, j, side)] = ("curl", d * k)
    for j, d in ((1, 18), (2, 38), (3, 45)):
        r["finger1-%d.%s" % (j, side)] = ("thumb", d * thumb)
    return r


def resolve_hands(h, pose, extra):
    """Finger curls turn about the rest-pose axis across the palm."""
    out = dict(pose)
    for side in "LR":
        a = h.head["finger5-1." + side] - h.head["finger2-1." + side]
        a = a / np.linalg.norm(a)
        along = h.head["finger3-2." + side] - h.head["finger3-1." + side]
        along = along / np.linalg.norm(along)
        s = 1 if side == "R" else -1
        nrm = np.cross(a, along) * s
        th = np.cross(along, nrm)
        for b, (kind, d) in extra.items():
            if b.endswith("." + side):
                if kind == "curl":
                    out[b] = [(tuple(a), -d * s)]
                else:
                    ta = nrm * 0.75 + a * 0.6
                    out[b] = [(tuple(ta / np.linalg.norm(ta)), -d * s)]
    return out
