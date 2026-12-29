"""World outlines for slide 6, with the Americas (and Antarctica) left out.
python -I build_globe.py countries-50m.json globe.json     (npm package world-atlas, Natural Earth)"""
import sys, json
from collections import Counter
import numpy as np

T = json.load(open(sys.argv[1]))
sx, sy = T['transform']['scale']; tx, ty = T['transform']['translate']
ARC = [np.cumsum(np.array(a, float), 0) * (sx, sy) + (tx, ty) for a in T['arcs']]
AMERICAS = set('''Antarctica|United States of America|Canada|Mexico|Greenland|Brazil|Argentina|Chile|Peru|Colombia
Venezuela|Bolivia|Ecuador|Paraguay|Uruguay|Guyana|Suriname|Guatemala|Belize|Honduras|El Salvador|Nicaragua
Costa Rica|Panama|Cuba|Haiti|Dominican Rep.|Jamaica|Bahamas|Puerto Rico|Trinidad and Tobago'''.replace('\n', '|').split('|'))
land, indo, used = [], [], Counter()


def ring(ids):
    out = [ARC[i] if i >= 0 else ARC[~i][::-1] for i in ids]
    return np.concatenate([out[0]] + [a[1:] for a in out[1:]])


for g in T['objects']['countries']['geometries']:
    name = g['properties']['name']
    if name in AMERICAS or not g.get('arcs'):
        continue
    for poly in ([g['arcs']] if g['type'] == 'Polygon' else g['arcs']):
        r = ring(poly[0])
        x, y = r.mean(0)
        if (-130 < x < -30 and y > -62) or np.ptp(r, 0).max() < .35:      # leftovers and specks
            continue
        (indo if name == 'Indonesia' else land).append(r)
        used.update(i if i >= 0 else ~i for ids in poly for i in ids)
R = lambda a: np.round(a, 2).tolist()
# arcs used once are coast; arcs used twice are borders, which stay off the map
coast = [a for a in (ARC[i] for i, n in used.items() if n == 1)
         if not (np.abs(np.abs(a[:, 0]) - 180) < .01).all()]
json.dump(dict(land=[R(a) for a in land], indo=[R(a) for a in indo], coast=[R(a) for a in coast]),
          open(sys.argv[2], 'w'), separators=(',', ':'))
print(len(land), len(indo), len(coast))
