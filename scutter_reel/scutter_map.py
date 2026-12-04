"""'How scuttered is Europe?' — animated monochrome choropleth, 1080x1440 @ 60 fps.

Style follows the reference map post: thin borders drawn first, then the regional fill pops in
patch by patch (roughly west to east) over 0.3 s. The values are a made-up "scutter per capita"
field: Ireland blackest by far, the UK dark, black pockets around big German and French cities,
and Barcelona and Málaga much darker than the rest of low-drinking Spain.

Geometry: europe_map.json from build_map.py (Eurostat GISCO NUTS-3 2016 + country borders).
Run: python3 scutter_map.py        (STILLS=0.5,1.15,3.0 for preview PNGs)
"""
import os, sys, json, math
import numpy as np
import skia
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

FPS_MAP = 60
DUR = 5.1
T_FILL, FILL_LEN, POP = 1.0, 0.9, 0.18      # fill starts at 1.0 s and is complete by 1.9 s

GEO = json.load(open(os.path.join(HERE, 'europe_map.json')))
KM = GEO['scale_px_per_km']
NO_DATA = {'MA', 'DZ', 'TN'}                 # North Africa: outline only

# ---------------------------------------------------------------- the (invented) data
BASE = {   # scutter per capita, 0..1
    'IE': 0.84, 'UK': 0.34,
    'DE': 0.20, 'FR': 0.17, 'ES': 0.07, 'PT': 0.09, 'IT': 0.10, 'NL': 0.26, 'BE': 0.27, 'LU': 0.22,
    'CZ': 0.28, 'AT': 0.21, 'CH': 0.14, 'PL': 0.21, 'DK': 0.24, 'SE': 0.13, 'NO': 0.12, 'FI': 0.16,
    'IS': 0.19, 'EE': 0.17, 'LV': 0.17, 'LT': 0.19, 'SK': 0.18, 'HU': 0.16, 'SI': 0.15, 'HR': 0.12,
    'RO': 0.13, 'BG': 0.11, 'EL': 0.08, 'CY': 0.10, 'MT': 0.18, 'RS': 0.12, 'BA': 0.11, 'ME': 0.10,
    'MK': 0.10, 'AL': 0.08, 'TR': 0.05, 'UA': 0.15, 'BY': 0.16, 'RU': 0.15, 'MD': 0.12, 'LI': 0.15,
    'AD': 0.10, 'MC': 0.12, 'SM': 0.10, 'FO': 0.20, 'IM': 0.62, 'JE': 0.45, 'GG': 0.45, 'GI': 0.55,
}
for _k in list(BASE):
    if _k not in ('IE', 'UK', 'IM', 'JE', 'GG', 'GI'):
        BASE[_k] *= 0.55
NUTS_OVERRIDE = {   # longest NUTS-code prefix wins
    # Northern Ireland, by majority community background (2021 census): Catholic-majority areas as
    # dark as the rest of the island, Protestant-majority areas noticeably lighter (not zero)
    'UKN08': 0.84, 'UKN10': 0.84, 'UKN11': 0.84, 'UKN16': 0.84,     # Newry/Mourne/Down, Derry/Strabane, Mid Ulster, Fermanagh/Omagh
    'UKN06': 0.72,                                                  # Belfast (mixed)
    'UKN07': 0.62,                                                  # Armagh/Banbridge/Craigavon (narrow Protestant plurality)
    'UKN12': 0.53, 'UKN13': 0.50, 'UKN14': 0.50,                    # Causeway Coast, Antrim/Newtownabbey, Lisburn/Castlereagh
    'UKN09': 0.46, 'UKN15': 0.46,                                   # Ards/North Down, Mid & East Antrim
    # Great Britain: see gb_values() -- patchy, north-leaning, plus a few fixed spots
    'UKK30': 0.72,                                                  # Cornwall & Scilly
    'UKE41': 0.30, 'UKE42': 0.32, 'UKG31': 0.20,                    # Bradford, Leeds, Birmingham
}
COOL = [   # lat, lon, strength, radius km  -> lighter pockets
    (53.80, -1.55, .30, 13), (53.79, -1.76, .30, 11), (52.48, -1.90, .40, 13),       # Leeds, Bradford, Birmingham
    (54.22, -8.50, .58, 32), (52.20, -7.45, .55, 34),                                # Sligo, Waterford (paler)
]
# City hot spots are granular rather than airbrushed: the map is cut into small, municipality-sized
# cells and a cell near a city is either darkened by the city's full strength or not at all. The
# chance that a cell is "on" follows a Gaussian of its distance from the centre, so each city is a
# solid core that breaks up into scattered dark cells, with no soft halo.
HOT = [   # lat, lon, strength, sigma km
    # island of Ireland / Great Britain (regional variation; Glasgow black)
    (53.35, -6.26, .45, 20), (51.90, -8.47, .40, 18), (53.27, -9.05, .30, 16),       # Dublin, Cork, Galway
    (51.51, -0.13, .40, 20), (53.48, -2.24, .45, 18), (55.86, -4.25, 1.3, 21),       # London, Manchester, Glasgow (black)
    (53.41, -2.98, .72, 16), (54.98, -1.61, .70, 16), (55.95, -3.19, .32, 15),       # Liverpool, Newcastle, Edinburgh
    (50.30, -5.05, .45, 24),                                                         # west Cornwall
    # big non-capital cities (toned down)
    (53.55, 9.99, .48, 18), (48.14, 11.58, .50, 18), (50.94, 6.96, .46, 17),          # Hamburg, Munich, Cologne
    (51.45, 7.10, .40, 24), (50.11, 8.68, .42, 16), (48.78, 9.18, .38, 15),           # Ruhr, Frankfurt, Stuttgart
    (51.34, 12.37, .32, 14), (52.37, 9.73, .30, 14), (51.05, 13.74, .28, 14),         # Leipzig, Hanover, Dresden
    (49.45, 11.08, .30, 14), (53.08, 8.80, .27, 14),                                  # Nuremberg, Bremen
    (45.76, 4.84, .42, 17), (43.30, 5.37, .40, 16), (50.63, 3.06, .40, 16),           # Lyon, Marseille, Lille
    (44.84, -0.58, .35, 15), (43.60, 1.44, .35, 15), (47.22, -1.55, .28, 14),         # Bordeaux, Toulouse, Nantes
    (48.57, 7.75, .28, 14), (43.70, 7.26, .30, 14), (48.69, 6.18, .34, 15),          # Strasbourg, Nice, Nancy
    # Barcelona (capital of an independent Catalonia here) and Malaga: far darker than the rest of Spain
    (41.39, 2.17, .78, 26), (36.72, -4.42, .78, 26), (36.51, -4.88, .55, 16),         # Barcelona, Malaga, Marbella
]
# Every European capital gets a hot spot, except in Muslim-majority countries
# (Sarajevo, Tirana, Pristina, Ankara are left out). Off-screen capitals are skipped.
CAPITALS = {   # name: lat, lon, strength, sigma km
    'Paris': (48.86, 2.35, .58, 26), 'Berlin': (52.52, 13.40, .55, 22), 'Madrid': (40.42, -3.70, .42, 20),
    'Rome': (41.90, 12.50, .40, 20), 'Lisbon': (38.72, -9.14, .38, 17), 'Amsterdam': (52.37, 4.90, .45, 17),
    'Brussels': (50.85, 4.35, .45, 17), 'Luxembourg': (49.61, 6.13, .38, 14), 'Bern': (46.95, 7.45, .32, 14),
    'Vienna': (48.21, 16.37, .42, 18), 'Prague': (50.08, 14.44, .48, 18), 'Warsaw': (52.23, 21.01, .40, 18),
    'Copenhagen': (55.68, 12.57, .40, 16), 'Oslo': (59.91, 10.75, .35, 16), 'Stockholm': (59.33, 18.07, .36, 17),
    'Helsinki': (60.17, 24.94, .36, 16), 'Reykjavik': (64.15, -21.94, .35, 16), 'Tallinn': (59.44, 24.75, .34, 14),
    'Riga': (56.95, 24.11, .34, 15), 'Vilnius': (54.69, 25.28, .34, 15), 'Minsk': (53.90, 27.57, .34, 16),
    'Kyiv': (50.45, 30.52, .36, 18), 'Chisinau': (47.01, 28.86, .30, 14), 'Bucharest': (44.43, 26.10, .36, 17),
    'Sofia': (42.70, 23.32, .32, 15), 'Athens': (37.98, 23.73, .34, 17), 'Skopje': (42.00, 21.43, .28, 14),
    'Podgorica': (42.44, 19.26, .26, 14), 'Belgrade': (44.79, 20.45, .34, 16), 'Zagreb': (45.81, 15.98, .32, 15),
    'Ljubljana': (46.06, 14.51, .30, 14), 'Budapest': (47.50, 19.04, .40, 18), 'Bratislava': (48.15, 17.11, .32, 14),
    'Valletta': (35.90, 14.51, .34, 14), 'Vaduz': (47.14, 9.52, .26, 14), 'Monaco': (43.73, 7.42, .30, 14),
    'San Marino': (43.94, 12.45, .26, 14), 'Andorra la Vella': (42.51, 1.52, .28, 14), 'Moscow': (55.76, 37.62, .38, 20),
    'Nicosia': (35.17, 33.36, .30, 14),
}
GRAIN = 4.0             # city-cluster cell spacing, px (~11 km)
SUB = 13.0              # background sub-region spacing, px (~36 km)


# ---------------------------------------------------------------- geometry
def ring_path(rings):
    p = skia.Path()
    p.setFillType(skia.PathFillType.kEvenOdd)
    for r in rings:
        p.addPoly([skia.Point(x, y) for x, y in r], True)
    return p


REGIONS = GEO['regions']
R_PATH = [ring_path(r['rings']) for r in REGIONS]
C_PATH = [ring_path(c['rings']) for c in GEO['countries']]
LAND_PATH = [p for p, c in zip(C_PATH, GEO['countries']) if c['cc'] not in NO_DATA]


def union_outline(paths):
    """Union of region paths; each is grown by ~0.7 px so tiny slivers between neighbours close."""
    b = skia.OpBuilder()
    grow = paint(INK, stroke=1.4)
    for p in paths:
        q = skia.Path()
        grow.getFillPath(p, q)
        b.add(p, skia.PathOp.kUnion_PathOp)
        b.add(q, skia.PathOp.kUnion_PathOp)
    return b.resolve()


def _regions(pred):
    return [R_PATH[i] for i, r in enumerate(REGIONS) if pred(r['id'], r['cc'])]


REDRAWN = {'IE', 'UK', 'ES'}
BORDERS = [p for p, c in zip(C_PATH, GEO['countries']) if c['cc'] not in REDRAWN] + [
    union_outline(_regions(lambda i, c: c == 'IE' or i.startswith('UKN'))),           # Ireland, united
    union_outline(_regions(lambda i, c: c == 'UK' and not i.startswith('UKN'))),      # Great Britain
    union_outline(_regions(lambda i, c: c == 'ES' and not i.startswith('ES51'))),     # Spain
    union_outline(_regions(lambda i, c: i.startswith('ES51'))),                       # Catalonia, independent
]
# land = country shapes, except Ireland / GB / Spain / Catalonia, which come from their regions
LAND_PATH = [p for p, c in zip(C_PATH, GEO['countries']) if c['cc'] not in NO_DATA | REDRAWN] + BORDERS[-4:]
LAND_CLIP = skia.Path()
for _p in LAND_PATH:
    LAND_CLIP.addPath(_p)


def latlon_to_xy(lat, lon):
    lon0, lat0 = 10.0, 52.0
    l, p, p0 = math.radians(lon - lon0), math.radians(lat), math.radians(lat0)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    x = 6371 * k * math.cos(p) * math.sin(l)
    y = 6371 * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    # same fit as build_map.py (anchor: Malaga coast at y=1392)
    l, p = math.radians(-4.42 - lon0), math.radians(36.62)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    ay = 6371 * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    return W / 2 + x * KM + 72.0, 1366.0 - (y - ay) * KM


def build_layers():
    # region index map (area-descending so enclaves win)
    order = sorted(range(len(REGIONS)), key=lambda i: -R_PATH[i].computeTightBounds().width()
                   * R_PATH[i].computeTightBounds().height())
    idx_img = Image.new('I', (W, H), 0)
    dr = ImageDraw.Draw(idx_img)
    for i in order:
        if REGIONS[i]['cc'] in NO_DATA:
            continue
        for r in REGIONS[i]['rings']:
            if len(r) >= 3:
                dr.polygon([tuple(q) for q in r], fill=i + 1)
    idx = np.array(idx_img, np.int32) - 1
    # anti-aliased land mask from the country polygons
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(skia.ColorTRANSPARENT)
    for p in LAND_PATH:
        cv.drawPath(p, paint(INK))
    land = surf.makeImageSnapshot().toarray()[..., 3].astype(np.float32) / 255
    # land pixels with no region (coast AA, Kosovo) take the nearest region
    _, (iy, ix) = distance_transform_edt(idx < 0, return_indices=True)
    idx = idx[iy, ix]
    # value field
    cc = np.array([REGIONS[i]['cc'] for i in range(len(REGIONS))])
    rid = np.array([REGIONS[i]['id'] for i in range(len(REGIONS))])
    def region_value(i):
        for k in (rid[i][:5], rid[i][:4], rid[i][:3]):
            if k in NUTS_OVERRIDE:
                return NUTS_OVERRIDE[k]
        return BASE.get(cc[i], 0.12)
    base_r = np.array([region_value(i) for i in range(len(REGIONS))])
    # Great Britain: north-leaning but deliberately messy -- each area gets a random nudge and a
    # low-frequency blotch pattern (sampled per sub-region below) runs across county lines
    gb_r = np.array([c == 'UK' and not i.startswith('UKN') for c, i in zip(cc, rid)])
    ie_r = np.array([c == 'IE' or i.startswith('UKN') for c, i in zip(cc, rid)])
    fixed = np.array([any(i.startswith(k) for k in NUTS_OVERRIDE) for i in rid])
    cy = np.array([R_PATH[i].computeTightBounds().centerY() for i in range(len(REGIONS))])
    y_s, y_n = latlon_to_xy(52.3, -2.0)[1], latlon_to_xy(55.2, -3.0)[1]
    ramp = np.clip((y_s - cy) / (y_s - y_n), 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    jit = np.random.default_rng(21).normal(0, 0.085, len(REGIONS))
    gb_val = np.clip(0.36 + 0.20 * ramp + jit, 0.18, 0.78)
    base_r = np.where(gb_r & ~fixed, gb_val, base_r)

    # ---- flat sub-regions: every NUTS-3 region bigger than a few cells is cut into Voronoi
    # sub-regions (~37 km); each sub-region gets ONE flat value, nothing is blurred across edges
    def voronoi(step, seed, scatter=False):
        r = np.random.default_rng(seed)
        if scatter:                # fully random seeds -> irregular, municipality-like shapes
            n = int(W * H / step ** 2)
            sx, sy = r.uniform(0, W - 1, n), r.uniform(0, H - 1, n)
        else:
            gx, gy = np.meshgrid(np.arange(step / 2, W, step), np.arange(step / 2, H, step))
            sx = np.clip(gx + r.uniform(-.45, .45, gx.shape) * step, 0, W - 1).ravel()
            sy = np.clip(gy + r.uniform(-.45, .45, gy.shape) * step, 0, H - 1).ravel()
        seeds = np.full((H, W), -1, np.int32)
        seeds[sy.astype(int), sx.astype(int)] = np.arange(len(sx))
        _, (iy, ix) = distance_transform_edt(seeds < 0, return_indices=True)
        return seeds[iy, ix], sx, sy, r
    coarse, _, _, _ = voronoi(SUB, 3, scatter=True)
    npx = np.bincount(idx.ravel(), minlength=len(REGIONS))
    coarse = np.where(npx[idx] < 2.5 * SUB * SUB, 0, coarse)          # small regions stay whole
    key = idx.astype(np.int64) * (coarse.max() + 1) + coarse
    uk_, uid = np.unique(key.ravel(), return_inverse=True)
    uid = uid.reshape(H, W).astype(np.int32)
    nu = len(uk_)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cnt_u = np.bincount(uid.ravel(), minlength=nu).astype(np.float32)
    ux = np.bincount(uid.ravel(), weights=xx.ravel(), minlength=nu) / cnt_u
    uy = np.bincount(uid.ravel(), weights=yy.ravel(), minlength=nu) / cnt_u
    ureg = (uk_ // (coarse.max() + 1)).astype(np.int32)
    uxi, uyi = np.clip(ux.astype(int), 0, W - 1), np.clip(uy.astype(int), 0, H - 1)

    def field(sig, seed):          # smooth random pattern, only ever *sampled* at sub-region centres
        f_ = gaussian_filter(np.random.default_rng(seed).standard_normal((H, W)).astype(np.float32), sig)
        return (f_ / f_.std())[uyi, uxi]
    # background: Gaussian-distributed values per sub-region around the country level, with a
    # loose spatial pattern so neighbours are related but each one is its own flat colour
    u_rng = np.random.default_rng(77)
    bu = base_r[ureg].astype(np.float32)
    isle = ie_r[ureg] | gb_r[ureg]
    bu += np.where(gb_r[ureg], 0.085 * field(16, 33), 0) + np.where(ie_r[ureg], 0.075 * field(12, 57), 0)
    bu += np.where(isle, 0.0, 0.03 * field(22, 4))
    bu += u_rng.normal(0, 1, nu) * np.where(isle, 0.045, np.maximum(0.016, 0.24 * bu))
    bu = np.clip(bu, 0.0, 1.0)
    spots = HOT + [c for c in CAPITALS.values()
                   if 0 <= latlon_to_xy(c[0], c[1])[0] < W and 0 <= latlon_to_xy(c[0], c[1])[1] < H]
    # cities also lift the sub-regions around them a little (Gaussian in distance, flat per sub-region)
    sub_b = np.zeros(nu, np.float32)
    for lat, lon, s, skm in spots:
        x0, y0 = latlon_to_xy(lat, lon)
        sg = 2.4 * skm * KM
        sub_b += 0.24 * min(s, 1.0) * np.exp(-((ux - x0) ** 2 + (uy - y0) ** 2) / (2 * sg * sg))
    bu = bu + np.clip(sub_b, 0, 0.5) * (1 - bu)
    cool_u = np.zeros(nu, np.float32)
    for lat, lon, s, rkm in COOL:
        x0, y0 = latlon_to_xy(lat, lon)
        sg = rkm * KM
        cool_u += s * np.exp(-((ux - x0) ** 2 + (uy - y0) ** 2) / (2 * sg * sg))
    cool_u = np.clip(cool_u, 0, .8)

    # ---- city clusters: small cells (~11 km), each either part of the city or not; the chance
    # follows a Gaussian of distance, and every cell has its own darkness
    cell, sx, sy, g_rng = voronoi(GRAIN, 8)
    u, dv = g_rng.uniform(0, 1, len(sx)), g_rng.normal(0, 1, len(sx))
    hot_c = np.zeros(len(sx), np.float32)
    for lat, lon, s, skm in spots:
        x0, y0 = latlon_to_xy(lat, lon)
        sg = skm * KM
        g = np.exp(-((sx - x0) ** 2 + (sy - y0) ** 2) / (2 * sg * sg))
        dark_c = s * np.clip((0.55 + 0.45 * g) * (1 + 0.38 * dv), 0.2, 1.6)
        hot_c = np.maximum(hot_c, np.where(u < np.clip(1.3 * g, 0, 1), dark_c, 0))
    hot = np.clip(hot_c[cell], 0, 1)
    b_px = bu[uid]
    V = (b_px + hot * (1 - b_px)) * (1 - cool_u[uid])
    V = np.clip(V, 0, 1)
    V = 0.035 + 0.965 * V
    grey = 255 - 255 * V                     # 0 = black
    # per-region timing: sweep west -> east with jitter (like the reference)
    cx = np.array([R_PATH[i].computeTightBounds().centerX() for i in range(len(REGIONS))])
    xn = np.clip((cx - cx.min()) / (cx.max() - cx.min()), 0, 1)
    jit = np.random.default_rng(9).uniform(0, 1, len(REGIONS))
    t_start = T_FILL + (FILL_LEN - POP) * np.clip(0.6 * xn + 0.4 * jit, 0, 1)
    # mean value per region -> contrasting border colour
    cnt = np.bincount(idx.ravel(), minlength=len(REGIONS)).astype(np.float32)
    meanV = np.bincount(idx.ravel(), weights=V.ravel(), minlength=len(REGIONS)) / np.maximum(cnt, 1)
    nodata = np.array([c in NO_DATA for c in cc])
    return idx, land, grey.astype(np.float32), t_start, meanV, nodata


IDX, LAND, GREYMAP, T_START, MEANV, NODATA = build_layers()


def reveal(t):
    return np.clip((t - T_START) / POP, 0, 1)


def fill_image(t):
    rv = reveal(t)
    r = rv[IDX] * LAND
    g = 255 - (255 - GREYMAP) * r
    a = np.clip(LAND * 255, 0, 255)
    rgba = np.empty((H, W, 4), np.uint8)
    # premultiplied grey over white land
    gm = (g * LAND).astype(np.uint8)
    rgba[..., 0] = gm
    rgba[..., 1] = gm
    rgba[..., 2] = gm
    rgba[..., 3] = a.astype(np.uint8)
    return skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


_CACHE = {}

F_TITLE = font('bold', 52)
F_SUB = font('med', 25)
F_LEG = font('semi', 22)
F_SMALL = font('med', 18)
F_NOTE = font('med', 15)


def draw_title(cv, t):
    p = eout(prog(t, 0.05, 0.55), 4)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, 4, W, 76))
    draw_text(cv, 'How scuttered is Europe?', 44, 62 + (1 - p) * 70, F_TITLE, INK, 1.0, -1.6)
    cv.restore()
    draw_text(cv, 'Scutter per capita, by region', 46, 97, F_SUB, INK, eout(prog(t, 0.25, 0.7)), -0.4)


def draw_legend(cv, t):
    a = eout(prog(t, 0.45, 0.85))
    if a <= 0:
        return
    x, y = 44, 392
    draw_text(cv, 'Scutter per capita', x, y, F_LEG, INK, a, -0.4)
    bw, bh = 168, 11
    r = skia.Rect.MakeXYWH(x, y + 16, bw, bh)
    sh = skia.GradientShader.MakeLinear([skia.Point(x, 0), skia.Point(x + bw, 0)],
                                        [col('#F0F0F0', a), col(INK, a)])
    pt = skia.Paint(AntiAlias=True)
    pt.setShader(sh)
    cv.drawRoundRect(r, bh / 2, bh / 2, pt)
    cv.drawRoundRect(r, bh / 2, bh / 2, paint(INK, a * .6, stroke=1))
    draw_text(cv, 'Low', x, y + 52, F_SMALL, INK, a, -0.2)
    draw_text(cv, 'High', x + bw, y + 52, F_SMALL, INK, a, -0.2, anchor='r')


def draw_map(cv, t):
    oa = eout(prog(t, 0.1, 0.6))
    key = round(float(np.clip(t, T_FILL - 0.02, T_FILL + FILL_LEN + 0.02)), 4)
    if key not in _CACHE:
        _CACHE.clear() if len(_CACHE) > 3 else None
        _CACHE[key] = fill_image(t)
    cv.drawImage(_CACHE[key], 0, 0)
    rv = reveal(t)
    # regional borders appear with their fill (clipped to land so estuaries stay clean)
    cv.save()
    cv.clipPath(LAND_CLIP, skia.ClipOp.kIntersect, True)
    for i, p in enumerate(R_PATH):
        if rv[i] <= 0 or NODATA[i]:
            continue
        if MEANV[i] > 0.6:
            cv.drawPath(p, paint(PAPER, 0.2 * rv[i], stroke=0.6))
        else:
            cv.drawPath(p, paint(INK, 0.10 * rv[i], stroke=0.7))
    cv.restore()
    # country borders + coastlines from the start
    for p in BORDERS:
        cv.drawPath(p, paint(INK, oa, stroke=1.15))


def draw(cv, t):
    draw_map(cv, t)
    draw_title(cv, t)
    draw_legend(cv, t)
    draw_text(cv, 'Administrative boundaries: © EuroGeographics', 44, 1428, F_NOTE, GREY,
              eout(prog(t, 0.5, 0.9)), -0.1)


if __name__ == '__main__':
    print(render('scutter_map', DUR, draw, fps=FPS_MAP))
