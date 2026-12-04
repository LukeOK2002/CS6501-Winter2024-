"""Project the island of Ireland (plus nearby Great Britain and the Isle of Man for context) to
screen space for the 'pre-emptive action' slide (1080x1440).

Inputs (download once):
  https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_01M_2021_4326_LEVL_1.geojson
  https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_01M_2020_4326.geojson
Boundaries © EuroGeographics (GISCO terms: free for non-commercial use with this attribution).

The island is stored as two sets of rings (IE0 and UKN); the slide merges them into one shape,
so no border is drawn across it.

Usage: python3 -I build_ireland.py NUTS_L1.geojson CNTR.geojson ireland_map.json
"""
import sys, json, math

W, H = 1080, 1440
LON0, LAT0 = -7.9, 53.4          # Lambert azimuthal equal-area, centred on the island
R = 6371.0
# fit: Malin Head near the top of the map area, Mizen Head near the bottom of the frame
Y_TOP, Y_BOT = 598.0, 1392.0
X_CENTRE = 548.0                 # centre of the island's bounding box


def laea(lon, lat):
    l, p, p0 = math.radians(lon - LON0), math.radians(lat), math.radians(LAT0)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    return (R * k * math.cos(p) * math.sin(l),
            R * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l)))


def polys(geom):
    return [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']


def inside(pt, ring):
    """Even-odd ray cast."""
    x, y = pt
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def area(r):
    return 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1])))


def main(nuts_path, cntr_path, out_path):
    nuts = json.load(open(nuts_path, encoding='utf-8'))
    cntr = json.load(open(cntr_path, encoding='utf-8'))
    feats = {f['properties']['NUTS_ID']: f for f in nuts['features']}
    ie, ni = polys(feats['IE0']['geometry']), polys(feats['UKN']['geometry'])
    # projected bounding box of the island -> screen transform
    xs, ys = [], []
    for poly in ie + ni:
        for lon, lat in poly[0]:
            x, y = laea(lon, lat)
            xs.append(x)
            ys.append(y)
    scale = (Y_BOT - Y_TOP) / (max(ys) - min(ys))
    x_off = X_CENTRE - (min(xs) + max(xs)) / 2 * scale
    y_off = Y_TOP + max(ys) * scale

    def to_screen(lon, lat):
        x, y = laea(lon, lat)
        return x_off + x * scale, y_off - y * scale

    def proj(poly_list, min_area=3.0, tol=0.45):
        rings = []
        for poly in poly_list:
            for ring in poly:
                out = []
                for lon, lat in ring:
                    x, y = to_screen(lon, lat)
                    if out and abs(x - out[-1][0]) < tol and abs(y - out[-1][1]) < tol:
                        continue
                    out.append((round(x, 2), round(y, 2)))
                if len(out) >= 3 and area(out) >= min_area:
                    rings.append(out)
        return rings

    # Great Britain from the country layer, minus the polygons that belong to Northern Ireland
    ni_rings = [[to_screen(*q) for q in poly[0]] for poly in ni]
    gb, im = [], []
    for f in cntr['features']:
        cc = f['properties']['CNTR_ID']
        if cc == 'IM':
            im = polys(f['geometry'])
        elif cc == 'UK':
            for poly in polys(f['geometry']):
                ring = poly[0]
                cx = sum(q[0] for q in ring) / len(ring)
                cy = sum(q[1] for q in ring) / len(ring)
                if not any(inside(to_screen(cx, cy), r) for r in ni_rings):
                    gb.append(poly)
    out = {'W': W, 'H': H, 'lon0': LON0, 'lat0': LAT0, 'scale': scale, 'x_off': x_off, 'y_off': y_off,
           'ie': proj(ie), 'ni': proj(ni), 'gb': proj(gb, 6.0), 'im': proj(im)}
    json.dump(out, open(out_path, 'w'), separators=(',', ':'))
    print(f'{scale:.3f} px/km; island x {min(xs) * scale + x_off:.0f}..{max(xs) * scale + x_off:.0f}',
          '; rings ie/ni/gb/im', *(len(out[k]) for k in ('ie', 'ni', 'gb', 'im')), '->', out_path)


if __name__ == '__main__':
    main(*sys.argv[1:4])
