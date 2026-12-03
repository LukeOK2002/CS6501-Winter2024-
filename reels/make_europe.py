"""Build europe.json (country outlines for slide 2) from world-atlas countries-50m TopoJSON.

Usage: python3 make_europe.py /path/to/countries-50m.json
Edits to the source borders:
  - Northern Transylvania (the 1940 Second Vienna Award area, approximate line) moves from Romania to Hungary
  - Catalonia is split from Spain as its own country (approximate Aragon / Valencia border)
"""
import json, sys, os
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.validation import make_valid
from shapely.ops import unary_union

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

# Northern Transylvania -> Hungary (south line of the 1940 award, then the old Transylvania / Moldavia border)
NT = Polygon([(20.5, 46.75), (21.55, 46.72), (22.0, 46.76), (22.45, 46.8), (22.85, 46.8), (23.3, 46.72), (23.7, 46.66),
              (24.1, 46.5), (24.5, 46.4), (24.9, 46.2), (25.3, 45.95), (25.55, 45.76), (25.9, 45.68), (26.2, 45.64),
              (26.42, 45.78), (26.3, 46.1), (26.12, 46.38), (25.98, 46.62), (25.9, 46.88), (25.78, 47.1), (25.5, 47.3),
              (25.2, 47.5), (24.9, 47.72), (24.6, 47.95), (24.6, 48.6), (20.5, 48.6)])
nt = shapes['Romania'].intersection(NT)
shapes['Romania'] = shapes['Romania'].difference(NT)
shapes['Hungary'] = unary_union([shapes['Hungary'], nt.buffer(0.01)]).buffer(-0.01)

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
