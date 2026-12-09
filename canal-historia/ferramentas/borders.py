"""Extrai e simplifica as entidades relevantes de historical-basemaps para o motor (pickle por ano)."""
import json, pickle, sys
from shapely.geometry import shape, box
from shapely.ops import unary_union
A = '/home/user/fvop/canal-historia/01-russia/assets/fronteiras'
OUT = '/tmp/claude-0/s/360893055023/scratchpad/build/borders.pkl'
YEARS = [1000, 1200, 1279, 1300, 1400, 1492, 1500, 1530, 1600, 1650, 1700, 1715, 1783, 1800, 1815, 1880, 1900, 1914, 1920]
ROI = box(-30, 20, 200, 82)
def shift(g):
    # leva longitudes < -100 (Chukotka/Alasca) para > 180, igual ao mapa
    from shapely.affinity import translate
    parts = g.geoms if hasattr(g, 'geoms') else [g]
    out = []
    for p in parts:
        if p.bounds[2] < -100: p = translate(p, 360, 0)
        out.append(p)
    return unary_union(out)
data = {}
for y in YEARS:
    d = json.load(open(f'{A}/world_{y}.geojson')); ents = {}
    for f in d['features']:
        n = f['properties'].get('NAME') or '?'
        try: g = shape(f['geometry']).buffer(0)
        except Exception: continue
        try:
            g = shift(g).buffer(0)
        except Exception:
            continue
        if g.is_empty or not g.intersects(ROI): continue
        g = g.simplify(0.03, preserve_topology=True)
        try:
            ents[n] = unary_union([ents[n], g]).buffer(0) if n in ents else g
        except Exception:
            pass
    data[y] = ents
    print(y, len(ents))
pickle.dump(data, open(OUT, 'wb'))
