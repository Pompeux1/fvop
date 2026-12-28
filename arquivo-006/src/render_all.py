"""Every key of a film: Blender shot after shot, then denoise and keep. Safe to run again: finished shots are skipped.
render_all.py KIND [SHOT...]"""
import glob
import os
import subprocess
import sys

import film
import shots

HERE = os.path.dirname(os.path.abspath(__file__))
kind = sys.argv[1]
F = shots.FILMS[kind]()
dn = film.Oidn()
for s in F["S"]:
    n = s["name"]
    if s.get("src", n) != n or (sys.argv[2:] and n not in sys.argv[2:]):
        continue
    d = os.path.join(film.KEYS, kind + "_" + n)
    if len(glob.glob(d + "/k*.npz")) == len(s["ks"]) and not glob.glob(d + "/k*.exr"):
        print("have", n, flush=True)
        continue
    r = subprocess.run(["/opt/bl/v/bin/python", HERE + "/bl/render_shot.py", kind, n], capture_output=True, text=True)
    t = [float(l.split()[-1][:-1]) for l in r.stdout.splitlines() if l.startswith("KEY")]
    if r.returncode:
        print("FAIL", n, (r.stdout + r.stderr)[-900:], flush=True)
        continue
    film.develop_shot(d, dn=dn)
    print("done %s %s: %d keys, %.1f s each" % (kind, n, len(t), sum(t) / max(1, len(t))), flush=True)
print("ALL", kind, flush=True)
