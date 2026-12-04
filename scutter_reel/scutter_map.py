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
DUR = 4.5
T_FILL, FILL_LEN, POP = 1.0, 0.3, 0.06      # fill starts at 1.0 s and is complete by 1.3 s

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
    (54.20, -8.55, .48, 24), (52.18, -7.60, .45, 28),                                # Sligo, Waterford (paler)
]
HOT = [   # lat, lon, strength, radius km   -> dark pockets
    (53.35, -6.26, .45, 34), (51.90, -8.47, .40, 30), (53.27, -9.05, .30, 26),       # Dublin, Cork, Galway
    (51.51, -0.13, .08, 45), (53.48, -2.24, .42, 30), (55.86, -4.25, 1.0, 30),       # London, Manchester, Glasgow (black)
    (53.41, -2.98, .72, 26), (54.98, -1.61, .70, 26), (55.95, -3.19, .30, 24),       # Liverpool, Newcastle, Edinburgh
    (50.30, -5.05, .45, 40),                                                         # west Cornwall
    (52.52, 13.40, 0.91, 42), (53.55, 9.99, 0.83, 36), (48.14, 11.58, 0.86, 36),        # Berlin, Hamburg, Munich
    (50.94, 6.96, 0.80, 34), (51.45, 7.10, 0.66, 48), (50.11, 8.68, 0.72, 30),          # Cologne, Ruhr, Frankfurt
    (48.78, 9.18, 0.63, 28), (51.34, 12.37, 0.52, 26), (52.37, 9.73, 0.47, 24),         # Stuttgart, Leipzig, Hanover
    (51.05, 13.74, 0.44, 22), (49.45, 11.08, 0.47, 24), (53.08, 8.80, 0.41, 22),        # Dresden, Nuremberg, Bremen
    (48.86, 2.35, 0.94, 58), (45.76, 4.84, 0.72, 34), (43.30, 5.37, 0.69, 32),          # Paris, Lyon, Marseille
    (50.63, 3.06, 0.69, 30), (44.84, -0.58, 0.58, 30), (43.60, 1.44, 0.58, 30),         # Lille, Bordeaux, Toulouse
    (47.22, -1.55, 0.44, 24), (48.57, 7.75, 0.44, 22), (43.70, 7.26, 0.47, 22),         # Nantes, Strasbourg, Nice
    (41.39, 2.17, .97, 56), (36.72, -4.42, .97, 54), (36.51, -4.88, .75, 34),        # Barcelona, Málaga, Marbella
]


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
    # Great Britain: north-leaning but deliberately messy -- each area gets a random nudge, a
    # low-frequency blotch field spills across county lines, and the blur is wider than for Ireland
    gb_r = np.array([c == 'UK' and not i.startswith('UKN') for c, i in zip(cc, rid)])
    fixed = np.array([any(i.startswith(k) for k in NUTS_OVERRIDE) for i in rid])
    cy = np.array([R_PATH[i].computeTightBounds().centerY() for i in range(len(REGIONS))])
    y_s, y_n = latlon_to_xy(52.3, -2.0)[1], latlon_to_xy(55.2, -3.0)[1]
    ramp = np.clip((y_s - cy) / (y_s - y_n), 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    jit = np.random.default_rng(21).normal(0, 0.085, len(REGIONS))
    gb_val = np.clip(0.36 + 0.20 * ramp + jit, 0.18, 0.78)
    base_r = np.where(gb_r & ~fixed, gb_val, base_r)
    base = base_r[idx].astype(np.float32)
    m = (land > 0).astype(np.float32)
    gbm = (gb_r[idx]).astype(np.float32) * m
    blot = gaussian_filter(np.random.default_rng(33).standard_normal((H, W)).astype(np.float32), 16)
    blot /= blot.std()
    base = base + gbm * 0.085 * blot
    irl = (np.isin(cc[idx], ['IE']) | np.char.startswith(rid[idx], 'UKN')).astype(np.float32) * m
    blot2 = gaussian_filter(np.random.default_rng(57).standard_normal((H, W)).astype(np.float32), 12)
    blot2 /= blot2.std()
    base = base + irl * 0.075 * blot2
    sm = gaussian_filter(base * m, 9) / np.maximum(gaussian_filter(m, 9), 1e-3)
    sm_isles = gaussian_filter(base * m, 2.5) / np.maximum(gaussian_filter(m, 2.5), 1e-3)
    sm_gb = gaussian_filter(base * m, 6) / np.maximum(gaussian_filter(m, 6), 1e-3)
    isl = (np.isin(cc[idx], ['IE']) | np.char.startswith(rid[idx], 'UKN')).astype(np.float32) * m
    wi = gaussian_filter(isl, 3)            # island of Ireland: small areas, tight blur
    wg = gaussian_filter(gbm, 3)            # Great Britain: wider blur so values spill over borders
    base = sm * (1 - wi - wg).clip(0, 1) + sm_isles * wi + sm_gb * wg
    # near-black clamp for the Republic + Catholic-majority NI (soft edge: no hard border)
    dark = (gaussian_filter(((base_r[idx] >= 0.9) & np.isin(cc[idx], ['IE', 'UK'])).astype(np.float32), 2.0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hot = np.zeros((H, W), np.float32)
    for lat, lon, s, rkm in HOT:
        x0, y0 = latlon_to_xy(lat, lon)
        sg = rkm * KM
        hot += s * np.exp(-((xx - x0) ** 2 + (yy - y0) ** 2) / (2 * sg * sg))
    rng = np.random.default_rng(4)
    n1 = gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 22)
    n1 /= n1.std()
    n2 = gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 4)
    n2 /= n2.std()
    cool = np.zeros((H, W), np.float32)
    for lat, lon, s, rkm in COOL:
        x0, y0 = latlon_to_xy(lat, lon)
        sg = rkm * KM
        cool += s * np.exp(-((xx - x0) ** 2 + (yy - y0) ** 2) / (2 * sg * sg))
    V = (base + hot * (1 - base)) * (1 - np.clip(cool, 0, .8)) + 0.03 * n1 + 0.016 * n2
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
