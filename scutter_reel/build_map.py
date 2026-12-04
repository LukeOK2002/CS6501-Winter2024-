"""Project Eurostat GISCO boundaries to screen space for the scutter map (1080x1440).

Inputs (download once):
  https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_03M_2016_4326_LEVL_3.geojson
  https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_03M_2020_4326.geojson
Boundaries © EuroGeographics (GISCO terms: free for non-commercial use with this attribution).

Usage: python3 build_map.py NUTS.geojson CNTR.geojson europe_map.json
"""
import sys, json, math

W, H = 1080, 1440
LON0, LAT0 = 10.0, 52.0          # ETRS89-LAEA centre (spherical approximation)
R = 6371.0


def laea(lon, lat):
    l, p = math.radians(lon - LON0), math.radians(lat)
    p0 = math.radians(LAT0)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    return R * k * math.cos(p) * math.sin(l), R * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))


# screen fit: Malaga's coast near the bottom, North Cape near the top
_ax, _ay = laea(-4.42, 36.62)    # Malaga
_bx, _by = laea(25.78, 71.17)    # North Cape
Y_BOT, Y_TOP = 1366.0, 16.0
SCALE = (Y_BOT - Y_TOP) / (_by - _ay)        # px per km
X_SHIFT = 72.0                               # nudge east/west


def to_screen(lon, lat):
    x, y = laea(lon, lat)
    return W / 2 + x * SCALE + X_SHIFT, Y_BOT - (y - _ay) * SCALE


def proj_ring(ring, tol=0.7):
    out = []
    for lon, lat in ring:
        if lat < 25 or lon < -40 or lon > 70:
            continue
        x, y = to_screen(lon, lat)
        if out and abs(x - out[-1][0]) < tol and abs(y - out[-1][1]) < tol:
            continue
        out.append((round(x, 1), round(y, 1)))
    return out


def in_view(rings, m=60):
    for r in rings:
        for x, y in r:
            if -m < x < W + m and -m < y < H + m:
                return True
    return False


def polys(geom):
    if geom['type'] == 'Polygon':
        return [geom['coordinates']]
    if geom['type'] == 'MultiPolygon':
        return geom['coordinates']
    return []


def main(nuts_path, cntr_path, out_path):
    nuts = json.load(open(nuts_path, encoding='utf-8'))
    cntr = json.load(open(cntr_path, encoding='utf-8'))
    regions = []
    nuts_countries = set()
    for f in nuts['features']:
        pr = f['properties']
        cc = pr['CNTR_CODE']
        nuts_countries.add(cc)
        rings = []
        for poly in polys(f['geometry']):
            for ring in poly:
                r = proj_ring(ring)
                if len(r) >= 3:
                    rings.append(r)
        if rings and in_view(rings):
            regions.append({'id': pr['NUTS_ID'], 'cc': cc, 'rings': rings})
    countries = []
    alias = {'UK': 'UK', 'EL': 'EL'}
    for f in cntr['features']:
        pr = f['properties']
        cc = pr.get('CNTR_ID')
        rings = []
        for poly in polys(f['geometry']):
            for ring in poly:
                r = proj_ring(ring)
                if len(r) >= 3:
                    rings.append(r)
        if not rings or not in_view(rings) or cc in ('GL', 'SJ'):
            continue
        countries.append({'cc': cc, 'rings': rings})
        if cc not in nuts_countries:        # no NUTS data -> whole country is one region
            regions.append({'id': cc, 'cc': cc, 'rings': rings, 'country_only': True})
    json.dump({'W': W, 'H': H, 'scale_px_per_km': SCALE, 'regions': regions, 'countries': countries},
              open(out_path, 'w'), separators=(',', ':'))
    print(len(regions), 'regions,', len(countries), 'countries ->', out_path)
    print('Iceland west', to_screen(-24.5, 65.0), ' Dublin', to_screen(-6.26, 53.35), ' Finland east', to_screen(31.5, 63.0))


if __name__ == '__main__':
    main(*sys.argv[1:4])
