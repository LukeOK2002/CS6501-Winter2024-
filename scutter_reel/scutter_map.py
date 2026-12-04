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
    'IE': 0.96, 'UK': 0.70,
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
NUTS_OVERRIDE = {'UKN': 0.86}                # Northern Ireland sits between IE and GB
HOT = [   # lat, lon, strength, radius km   -> dark pockets
    (53.35, -6.26, .08, 60), (51.90, -8.47, .06, 45), (53.27, -9.05, .04, 40),       # Dublin, Cork, Galway
    (51.51, -0.13, .16, 55), (53.48, -2.24, .17, 40), (55.86, -4.25, .18, 40),       # London, Manchester, Glasgow
    (53.41, -2.98, .14, 30), (52.49, -1.89, .12, 35), (54.98, -1.61, .14, 30),       # Liverpool, Birmingham, Newcastle
    (53.80, -1.55, .12, 30), (55.95, -3.19, .14, 28), (51.48, -3.18, .12, 26),       # Leeds, Edinburgh, Cardiff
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
    base_r = np.array([NUTS_OVERRIDE.get(rid[i][:3], BASE.get(cc[i], 0.12)) for i in range(len(REGIONS))])
    base = base_r[idx].astype(np.float32)
    m = (land > 0).astype(np.float32)
    sm = gaussian_filter(base * m, 9) / np.maximum(gaussian_filter(m, 9), 1e-3)
    ie = (cc[idx] == 'IE')
    base = np.where(ie, base, sm)           # keep Ireland's edge crisp against NI / sea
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
    V = base + hot * (1 - base) + 0.03 * n1 + 0.016 * n2
    V = np.where(ie, np.maximum(V, 0.93), V)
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
    # regional borders appear with their fill
    for i, p in enumerate(R_PATH):
        if rv[i] <= 0 or NODATA[i]:
            continue
        if MEANV[i] > 0.6:
            cv.drawPath(p, paint(PAPER, 0.2 * rv[i], stroke=0.6))
        else:
            cv.drawPath(p, paint(INK, 0.10 * rv[i], stroke=0.7))
    # country borders + coastlines from the start
    for p in C_PATH:
        cv.drawPath(p, paint(INK, oa, stroke=1.15))


def draw(cv, t):
    draw_map(cv, t)
    draw_title(cv, t)
    draw_legend(cv, t)
    draw_text(cv, 'Administrative boundaries: © EuroGeographics', 44, 1428, F_NOTE, GREY,
              eout(prog(t, 0.5, 0.9)), -0.1)


if __name__ == '__main__':
    print(render('scutter_map', DUR, draw, fps=FPS_MAP))
