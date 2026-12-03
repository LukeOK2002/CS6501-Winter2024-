"""Build europe.json (country outlines for slide 2) from world-atlas countries-50m TopoJSON.

Usage: python3 make_europe.py /path/to/countries-50m.json
Edits to the source borders:
  - Catalonia is split from Spain as its own country (approximate Aragon / Valencia border)
"""
import json, sys, os
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.validation import make_valid

src = json.load(open(sys.argv[1]))
tr = src['transform']
sx, sy = tr['scale']
tx, ty = tr['translate']
arcs = []
for a in src['arcs']:
    x = y = 0
    pts = []
    for dx, dy in a:
        x += dx
        y += dy
        pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)


def ring(idx):
    out = []
    for i in idx:
        pts = arcs[i] if i >= 0 else arcs[~i][::-1]
        out.extend(pts if not out else pts[1:])
    return out


def geom(g, unwrap=False):
    polys = []
    shapes = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
    for shape in shapes:
        rings = [ring(r) for r in shape]
        if unwrap:
            rings = [[(x + 360 if x < -150 else x, y) for x, y in r] for r in rings]
        polys.append(Polygon(rings[0], rings[1:]))
    return make_valid(MultiPolygon(polys) if len(polys) > 1 else polys[0])


CLIP = box(-30, 25, 90, 82)
shapes = {}
for g in src['objects']['countries']['geometries']:
    if g['type'] not in ('Polygon', 'MultiPolygon'):
        continue
    n = g['properties']['name']
    shp = geom(g, unwrap=(n == 'Russia')).intersection(CLIP)
    if not shp.is_empty:
        shapes[n] = shp

# Catalonia (east of the Aragon border, north of the Valencia border), incl. the Val d'Aran
CAT = Polygon([(0.66, 43.6), (0.66, 42.86), (0.72, 42.6), (0.73, 42.3), (0.55, 42.0), (0.40, 41.75), (0.35, 41.5),
               (0.25, 41.35), (0.25, 41.1), (0.15, 40.85), (0.25, 40.7), (0.52, 40.52), (0.8, 40.4), (4.5, 40.4),
               (4.5, 43.6)])
spain_main = shapes['Spain']
shapes['Catalonia'] = spain_main.intersection(CAT)
shapes['Spain'] = spain_main.difference(CAT)

out = []
for n, shp in shapes.items():
    parts = shp.geoms if hasattr(shp, 'geoms') else [shp]
    for p in parts:
        if p.geom_type != 'Polygon' or p.area < 0.02:
            continue
        p = p.simplify(0.03, preserve_topology=True)
        out.append([n, [[round(x, 3), round(y, 3)] for x, y in p.exterior.coords]])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'europe.json'), 'w'))
print(len(out), 'rings')
