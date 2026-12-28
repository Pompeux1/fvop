"""Contact sheet of the --look frames, lamps set as in the film. looksheet.py KIND out.png SHOT..."""
import glob
import sys

import numpy as np
from PIL import Image, ImageDraw

import film
import grade
import shots

kind, out = sys.argv[1:3]
F = shots.FILMS[kind]()
dn = film.Oidn()
tiles = []
for s in F["S"]:
    if s["name"] not in sys.argv[3:]:
        continue
    d = film.KEYS + "/look/" + kind + "_" + s["name"]
    ts = [float(x) for x in open(d + "/ts").read().split()]
    for t, f in zip(ts, sorted(glob.glob(d + "/k*.exr"))):
        k = film.read(f)
        g = s["lamps"](t)
        a = sum(film.despeck(np.ascontiguousarray(k["g"][n])) * np.float32(g.get(n, 0)) for n in k["g"])
        a = dn(a, np.clip(k["alb"], 0, 1), k["nor"])
        if s.get("fog"):
            e = 1 - np.exp(-s["fog"][0] * np.minimum(k["z"], 40))[..., None]
            a = a * (1 - 0.6 * e) + e * np.float32(s["fog"][1])
        im = grade.develop(a, ev=s.get("ev", 0.0), size=(324, 576), grain=0.01)
        ImageDraw.Draw(im).text((6, 6), "%s %.1f" % (s["name"], t), fill=(255, 220, 90))
        tiles.append(im)
n = min(7, len(tiles))
S = Image.new("RGB", (n * 324, -(-len(tiles) // n) * 576))
for i, im in enumerate(tiles):
    S.paste(im, (i % n * 324, i // n * 576))
S.save(out)
