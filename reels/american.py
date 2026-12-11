"""Slide 2 - American tradition taking root in Europe: waving flag -> map with highlighted countries."""
import json
import numpy as np
from mono import *
from ireland_chart import wrap

# The French edition is cut tighter and ends on France, where the habit runs through Lydia: its line is drawn
# last, on its own beat, and its label is the orange one.
DUR = L(12.5, 6.8)
TITLE = wrap(L([("Sending payment requests is largely an American tradition which has taken root in ", INK),
                ("several European countries.", OR)],
               [("Venue des États-Unis, la demande de paiement s’est installée dans plusieurs pays d’Europe, ", INK),
                (f"dont{NB}la{NB}France.", OR)]), font('bold', 54), 910)
NAME_FR = {'Norway': 'Norvège', 'Sweden': 'Suède', 'Denmark': 'Danemark', 'Netherlands': 'Pays-Bas',
           'Germany': 'Allemagne', 'Austria': 'Autriche', 'Switzerland': 'Suisse', 'France': 'France'}
HL = ['Netherlands', 'Germany', 'Denmark', 'Norway', 'Sweden', 'Switzerland', 'Austria'] + L([], ['France'])
T_MAP = L(4.4, 1.2)               # flag starts shrinking into a badge
T_ARC = L(5.6, 2.2)               # lines start emanating from the flag badge
ARC_STAGGER, ARC_DUR = .16, .85
T_FRANCE = 3.65                   # French edition: France's line starts on its own beat

# ---------------------------------------------------------------- map data (LAEA, centred 10E 52N)
DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'europe.json')))
L0, P0 = math.radians(10), math.radians(52)


def laea(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    k = math.sqrt(2 / (1 + math.sin(P0) * math.sin(p) + math.cos(P0) * math.cos(p) * math.cos(l - L0)))
    return k * math.cos(p) * math.sin(l - L0), -k * (math.cos(P0) * math.sin(p) - math.sin(P0) * math.cos(p) * math.cos(l - L0))


BOX = [laea(lo, la) for lo, la in [(-11, 31.5), (-11, 60), (31, 30.5), (31, 71), (10, 71.5), (10, 31), (-9, 43), (28, 44)]]
mnx, mxx = min(p[0] for p in BOX), max(p[0] for p in BOX)
mny, mxy = min(p[1] for p in BOX), max(p[1] for p in BOX)
MX0, MY0, MX1, MY1 = 70, 500, 1010, 1372
S = min((MX1 - MX0) / (mxx - mnx), (MY1 - MY0) / (mxy - mny))
OX = (MX0 + MX1) / 2 - S * (mnx + mxx) / 2
OY = (MY0 + MY1) / 2 - S * (mny + mxy) / 2


def P(lon, lat):
    x, y = laea(lon, lat)
    return OX + S * x, OY + S * y


COUNTRY = {}
ALL = []
for n, ring in DATA:
    p = skia.Path()
    for i, (a, b) in enumerate(ring):
        x, y = P(a, b)
        (p.moveTo if i == 0 else p.lineTo)(x, y)
    p.close()
    ALL.append((n, p))
    if n in HL:
        COUNTRY.setdefault(n, skia.Path()).addPath(p)
LAND = skia.Path()
for _, p in ALL:
    LAND.addPath(p)

# label anchor (lon, lat) and label offset direction
LABELS = {
    'Norway': ((8.5, 61.5), (-150, -10)),
    'Sweden': ((15.5, 62.5), (150, -30)),
    'Denmark': ((9.2, 56.0), (-150, -6)),
    'Netherlands': ((5.6, 52.3), (-170, 10)),
    'Germany': ((10.4, 51.2), (175, 30)),
    'Austria': ((14.6, 47.6), (150, 46)),
    'Switzerland': ((8.2, 46.8), (50, 175)),
    'France': ((2.4, 46.9), (-40, 185)),
}

BADGE = (*P(-14.5, 44.5), 128, 68)      # centre x, centre y, w, h  (Atlantic, west of France)
NL = P(5.0, 52.2)
ORIGIN = (BADGE[0] + BADGE[2] / 2 + 4, BADGE[1])


def _dest(n):
    x, y = P(*LABELS[n][0])
    return x, y - 9


# nearest countries are reached first
ORDER = sorted([n for n in HL if n != 'France'], key=lambda n: math.dist(ORIGIN, _dest(n))) + \
    (['France'] if 'France' in HL else [])
ARC_T0 = {n: (T_FRANCE if n == 'France' else T_ARC + i * ARC_STAGGER) for i, n in enumerate(ORDER)}
LAND_T = {n: ARC_T0[n] + ARC_DUR for n in ORDER}
T_GONE = max(LAND_T.values()) + .2   # flag badge disappears once every line has been drawn
T_LEG = T_GONE + .9


def arc_path(n):
    sx, sy = ORIGIN
    ex, ey = _dest(n)
    dx, dy = ex - sx, ey - sy
    L = math.hypot(dx, dy)
    cx, cy = (sx + ex) / 2 + dy / L * .3 * L, (sy + ey) / 2 - dx / L * .3 * L
    p = skia.Path()
    p.moveTo(sx, sy)
    p.quadTo(cx, cy, ex, ey)
    return p


# ---------------------------------------------------------------- flag texture (flat, rendered once at 2x)
FW, FH = 660, 348
TS = 2


def _make_flag():
    info = skia.ImageInfo.Make(FW * TS, FH * TS, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    c = surf.getCanvas()
    c.scale(TS, TS)
    c.clear(col((250, 249, 246)))
    sh = FH / 13
    for k in range(13):
        if k % 2 == 0:
            c.drawRect(R(0, k * sh, FW, (k + 1) * sh + .5), paint((184, 36, 52)))
    cw, ch = FW * .4, sh * 7
    c.drawRect(R(0, 0, cw, ch), paint((52, 56, 112)))
    for r in range(9):
        n = 6 if r % 2 == 0 else 5
        for j in range(n):
            u = (j * 2 + (1 if r % 2 == 0 else 2)) / 12 * cw
            v = (r + 1) / 10 * ch
            pts = []
            for q in range(10):
                rr = 9.5 if q % 2 == 0 else 3.9
                an = -math.pi / 2 + q * math.pi / 5
                pts.append((u + rr * math.cos(an), v + rr * math.sin(an)))
            c.drawPath(poly(pts), paint('#ffffff'))
    # faint stitched seams between the stripes
    for k in range(1, 13):
        y = k * sh
        x_start = cw if k < 7 else 0
        c.drawLine(x_start, y, FW, y, paint((128, 126, 124), 60, stroke=.8))
    return surf.makeImageSnapshot().withDefaultMipmaps()


FLAG = _make_flag()
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
FLAG_SHADER = FLAG.makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, SAMP)

# ---------------------------------------------------------------- cloth simulation (analytic waves on a mesh)
NU, NV = 72, 30
_U = np.linspace(0, 1, NU + 1)
_V = np.linspace(0, 1, NV + 1)
UU, VV = np.meshgrid(_U, _V)                  # (NV+1, NU+1)
IDX = []
for _j in range(NV):
    for _i in range(NU):
        _a = _j * (NU + 1) + _i
        IDX += [_a, _a + 1, _a + NU + 1, _a + 1, _a + NU + 2, _a + NU + 1]
TEX = [skia.Point(float(u * FW * TS), float(v * FH * TS)) for v in _V for u in _U]
LIGHT = np.array([-.45, -.6, .66])
LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0., 0., 1.])
HALF /= np.linalg.norm(HALF)
TRI = skia.Vertices.VertexMode.kTriangles_VertexMode


def cloth(t, x0, y0, w, h, amp):
    """Mesh positions and shading for a flag pinned at its hoist, rippling in a gusty breeze.
    amp = depth of the folds in px (0 = flat)."""
    tp = .95 * t + .1 * math.sin(.8 * t)                       # wave clock, with gusts
    gust = 1 + .2 * math.sin(.6 * t + .4) + .08 * math.sin(1.9 * t)
    env = (1 - np.exp(-3.4 * UU)) * (.6 + .4 * UU)              # pinned at the pole, freer at the fly
    ph1 = 2 * math.pi * (1.3 * UU - tp) + 1.2 * VV              # main diagonal ripples
    ph2 = 2 * math.pi * (2.45 * UU - 1.55 * tp) - .9 * VV + 1.3
    ph3 = 2 * math.pi * (4.1 * UU - 2.2 * tp) + 2.3 * VV        # flutter at the free end
    Z = amp * gust * (env * (np.sin(ph1) + .3 * np.sin(ph2)) + .16 * UU ** 3 * np.sin(ph3))
    du, dv = w / NU, h / NV
    Zx = np.gradient(Z, du, axis=1)
    Zy = np.gradient(Z, dv, axis=0)
    # cloth tilted out of the picture plane covers less width (foreshortening)
    step = du / np.sqrt(1 + Zx ** 2)
    X = x0 + np.concatenate([np.zeros((NV + 1, 1)), np.cumsum((step[:, 1:] + step[:, :-1]) / 2, axis=1)], axis=1)
    # seen from slightly above, plus a little gravity droop toward the fly
    Y = y0 + VV * h + .36 * Z + .4 * amp * UU ** 1.7 * (.35 + .65 * VV)
    nz = 1 / np.sqrt(1 + Zx ** 2 + Zy ** 2)
    nx, ny = -Zx * nz, -Zy * nz
    rel = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2] - LIGHT[2]
    depth = np.clip(-Z / (amp + 1e-3), 0, 1)                     # folds that recede get a touch darker
    shade = np.clip(1 + 1.35 * np.minimum(rel, 0) - .08 * depth, .45, 1)
    spec = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1)
    hi = np.clip(1.6 * np.maximum(rel, 0) + 6 * np.maximum(spec ** 24 - HALF[2] ** 24, 0), 0, 1)
    return X, Y, shade, hi


def flag_mesh(c, t, x0, y0, w, h, amp):
    X, Y, shade, hi = cloth(t, x0, y0, w, h, amp)
    pos = [skia.Point(float(x), float(y)) for x, y in zip(X.ravel(), Y.ravel())]
    sv = (shade.ravel() * 255).astype(int)
    cols = [int(0xFF000000 | (s << 16) | (s << 8) | s) for s in sv]
    p = skia.Paint()
    p.setShader(FLAG_SHADER)
    c.drawVertices(skia.Vertices.MakeCopy(TRI, pos, TEX, cols, IDX), p, skia.BlendMode.kModulate)
    ha = (hi.ravel() * 90).astype(int)
    cols2 = [int((a << 24) | 0xFFFFFF) for a in ha]
    c.drawVertices(skia.Vertices.MakeCopy(TRI, pos, None, cols2, IDX), skia.Paint(), skia.BlendMode.kDst)   # kDst = vertex colours only
    return X, Y


def supersampled(cv, box, fn, S=4):
    """Render fn(canvas) at S x resolution inside box (screen px) and box-filter it down: clean edges on the mesh."""
    l, tp, r, b = int(math.floor(box[0])), int(math.floor(box[1])), int(math.ceil(box[2])), int(math.ceil(box[3]))
    w, h = r - l, b - tp
    if w <= 0 or h <= 0:
        return
    surf = skia.Surface.MakeRasterN32Premul(w * S, h * S)
    c = surf.getCanvas()
    c.clear(0)
    c.scale(S, S)
    c.translate(-l, -tp)
    fn(c)
    img = surf.makeImageSnapshot()
    lin_s = skia.SamplingOptions(skia.FilterMode.kLinear)
    while S > 1:
        S //= 2
        s2 = skia.Surface.MakeRasterN32Premul(w * S, h * S)
        s2.getCanvas().clear(0)
        s2.getCanvas().drawImageRect(img, R(0, 0, w * S, h * S), lin_s)
        img = s2.makeImageSnapshot()
    cv.drawImage(img, l, tp)


def clouds(cv, t, a=1.0):
    for i, (cx, cy, s, v) in enumerate([(220, 520, 1.0, 9), (760, 600, 1.3, 6), (520, 1240, 1.1, 7), (930, 1150, .8, 10)]):
        x = (cx + t * v) % 1200 - 60
        p = skia.Path()
        for dx, dy, rr in [(-60, 10, 38), (-15, -14, 52), (40, 4, 42), (80, 16, 30)]:
            p.addCircle(x + dx * s, cy + dy * s, rr * s)
        p.addRRect(skia.RRect.MakeRectXY(R(x - 90 * s, cy + 4 * s, x + 105 * s, cy + 46 * s), 21 * s, 21 * s))
        p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)
        cv.drawPath(p, paint('#ffffff', int(200 * a)))


FX0, FY0 = 250, 640            # hoist corner of the flag
POLE_X = FX0 - 13             # pole centre


def pole_alpha(t):
    return 1 - prog(t, T_MAP, T_MAP + .5)


def flag_scene(cv, t):
    l, tp, rr, b = CARD
    k = ease(prog(t, T_MAP, T_MAP + 1.1))
    # sky -> sea colour
    top = mix((232, 229, 226), (226, 223, 219), k)
    bot = mix((246, 244, 241), (226, 223, 219), k)
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [top, bot])))
    clouds(cv, t, 1 - k)
    pa = int(255 * pole_alpha(t))
    if pa > 0:
        cv.saveLayerAlpha(None, pa)
        px = POLE_X
        # metal pole: cylindrical shading
        pole = rrp(px - 9, FY0 - 50, px + 9, b + 20, 9)
        cv.drawPath(pole, paint(shader=lin(px - 9, 0, px + 9, 0,
                                           [(74, 72, 74), (150, 148, 146), (196, 194, 191), (120, 118, 118), (62, 60, 62)],
                                           [0, .3, .42, .7, 1])))
        # collar under the finial
        cv.drawRRect(skia.RRect.MakeRectXY(R(px - 13, FY0 - 58, px + 13, FY0 - 48), 4, 4),
                     paint(shader=lin(px - 13, 0, px + 13, 0, [(70, 68, 68), (180, 178, 175), (64, 62, 62)], [0, .4, 1])))
        # ball finial
        fy = FY0 - 78
        cv.drawCircle(px, fy, 20, paint(shader=rad(px - 7, fy - 8, 26, [(222, 220, 216), (140, 138, 136), (70, 68, 68)], [0, .5, 1])))
        cv.drawCircle(px - 7, fy - 8, 5, paint('#ffffff', 170))
        # halyard: from the top of the pole down to a cleat
        rope = paint((88, 84, 82), stroke=2.4)
        hp = skia.Path()
        hp.moveTo(px + 6, fy + 12)
        hp.quadTo(px + 12, FY0 - 20, FX0 + 4, FY0 + 10)
        hp.moveTo(FX0 + 4, FY0 + FH - 10)
        hp.quadTo(px + 14, FY0 + FH + 140, px + 8, b - 120)
        cv.drawPath(hp, rope)
        cv.drawRRect(skia.RRect.MakeRectXY(R(px + 6, b - 128, px + 14, b - 104), 3, 3), paint((70, 68, 68)))
        cv.restore()
    return k


def flag_draw(cv, t, k):
    bx, by, bw, bh = BADGE
    x0 = lerp(FX0, bx - bw / 2, k)
    y0 = lerp(FY0, by - bh / 2, k)
    w = lerp(FW, bw, k)
    h = lerp(FH, bh, k)
    amp = 46 * (1 - k)
    pa = pole_alpha(t)
    if k < 1:
        def fn(c):
            flag_mesh(c, t, x0, y0, w, h, amp)
            if pa > 0:
                # canvas heading sleeve at the hoist, with two grommets clipped to the pole
                c.saveLayerAlpha(None, int(255 * pa))
                sl = R(x0 - 4, y0 - 1, x0 + 14, y0 + h + 1)
                c.drawRect(sl, paint(shader=lin(x0 - 4, 0, x0 + 14, 0, [(214, 211, 206), (246, 244, 240), (200, 197, 192)], [0, .45, 1])))
                for gy in (y0 + 12, y0 + h - 12):
                    c.drawCircle(x0 + 5, gy, 5, paint((96, 92, 90), stroke=2.6))
                    clip = skia.Path()
                    clip.moveTo(x0 + 1, gy)
                    clip.quadTo(POLE_X + 4, gy - 9, POLE_X - 10, gy - 1)
                    c.drawPath(clip, paint((70, 68, 68), stroke=3))
                c.restore()
        pad = amp + 30
        supersampled(cv, (min(x0, POLE_X) - 24, y0 - pad, x0 + w + 20, y0 + h + pad * 1.2), fn)
    else:
        g = prog(t, T_GONE, T_GONE + .55)
        if g >= 1:
            return
        sc = (1 + .12 * math.sin(math.pi * prog(g, 0, .35))) * (1 - ease(prog(g, .3, 1)))
        cv.save()
        cv.translate(bx, by)
        cv.scale(sc, sc)
        cv.translate(-bx, -by)
        cv.saveLayerAlpha(None, int(255 * (1 - prog(g, .5, 1))))
        card = rrp(x0 - 7, y0 - 7, x0 + w + 7, y0 + h + 7, 10)
        drop_shadow(cv, card, 6, 10, 45)
        cv.drawPath(card, paint('#ffffff'))
        cv.save()
        cv.clipPath(rrp(x0, y0, x0 + w, y0 + h, 5), skia.ClipOp.kIntersect, True)
        cv.drawImageRect(FLAG, R(x0, y0, x0 + w, y0 + h), SAMP)
        cv.restore()
        cv.restore()
        cv.restore()
        # a soft puff where it was
        if g > .3:
            pk = prog(g, .3, 1)
            cv.drawCircle(bx, by, 30 + 60 * eout(pk), paint((150, 146, 142), int(120 * (1 - pk)), stroke=3))


def map_layer(cv, t):
    a = eout(prog(t, T_MAP + .3, T_MAP + 1.2))
    if a <= 0:
        return
    cv.save()
    map_zoom(cv, t)
    cv.saveLayerAlpha(None, int(255 * a))
    # graticule
    for lat in range(35, 75, 10):
        p = skia.Path()
        for i, lon in enumerate(range(-30, 50, 2)):
            (p.moveTo if i == 0 else p.lineTo)(*P(lon, lat))
        cv.drawPath(p, paint((205, 201, 196), 160, stroke=1.5))
    for lon in range(-20, 50, 10):
        p = skia.Path()
        for i, lat in enumerate(range(30, 78, 2)):
            (p.moveTo if i == 0 else p.lineTo)(*P(lon, lat))
        cv.drawPath(p, paint((205, 201, 196), 160, stroke=1.5))
    drop_shadow(cv, LAND, 7, 9, 38)
    cv.drawPath(LAND, paint((252, 251, 249)))
    for n, p in ALL:
        cv.drawPath(p, paint((206, 201, 195), stroke=1.6))
    cv.restore()
    # highlighted countries fill with orange inside their own borders, one after another
    for i, n in enumerate(HL):
        k = prog(t, LAND_T[n], LAND_T[n] + .55)
        if k <= 0:
            continue
        p = COUNTRY[n]
        c = mix((252, 251, 249), OR, eout(min(1, k * 1.6)))
        cv.save()
        cv.clipPath(p, skia.ClipOp.kIntersect, True)
        cv.drawPath(p, paint(c))
        # inner shade along the border so the fill reads as sitting inside it
        cv.drawPath(p, paint(mix(c, OR_D, .7), int(140 * min(1, k * 2)), stroke=7, blur=3))
        cv.restore()
    for n, p in ALL:
        if n in HL:
            cv.drawPath(p, paint((252, 251, 249), stroke=1.6))
    cv.restore()


def labels(cv, t):
    z = 1.0
    for i, n in enumerate(HL):
        k = eout(prog(t, LAND_T[n] + .3, LAND_T[n] + .8))
        if k <= 0:
            continue
        (lon, lat), (dx, dy) = LABELS[n]
        ax, ay = P(lon, lat)
        ay -= 9
        hero = n == 'France'
        f = font('bold' if hero else 'semi', 32 if hero else 26)
        n = NAME_FR.get(n, n) if FR else n
        if dx == 0 and dy == 0:
            text(cv, n, ax, ay, f, '#ffffff', int(255 * k))
            continue
        lx, ly = ax + dx, ay + dy
        tw = f.measureText(n)
        cx = lx - tw / 2 if dx < 0 else lx + tw / 2
        ph = 27 if hero else 22
        pill = rrp(cx - tw / 2 - 16 - (6 if hero else 0), ly - ph, cx + tw / 2 + 16 + (6 if hero else 0), ly + ph, ph)
        cv.saveLayerAlpha(None, int(255 * k))
        ex = lx + (8 if dx < 0 else -8)
        cv.drawLine(ax, ay, ex, ly, paint(INK, stroke=2.5))
        cv.drawCircle(ax, ay, 6, paint('#ffffff'))
        cv.drawCircle(ax, ay, 4, paint(INK))
        drop_shadow(cv, pill, 4, 6, 35)
        cv.drawPath(pill, paint(OR if hero else '#ffffff'))
        text(cv, n, cx, ly, f, '#ffffff' if hero else hexc(INK))
        cv.restore()


def map_zoom(cv, t):
    z = 1.08 - .08 * ease(prog(t, T_MAP + .2, T_MAP + 1.6))
    cv.translate(540, 870)
    cv.scale(z, z)
    cv.translate(-540, -870)


def arcs(cv, t):
    """The habit of splitting the bill spreading out from the American flag to each country."""
    if t < T_ARC:
        return
    cv.save()
    map_zoom(cv, t)
    for i, n in enumerate(ORDER):
        t0 = ARC_T0[n]
        k = prog(t, t0, t0 + ARC_DUR)
        if k <= 0:
            continue
        # once the flag has gone, each line drains into its country
        r = ease(prog(t, T_GONE + .05 * i, T_GONE + .55 + .05 * i))
        if r >= 1:
            continue
        p = arc_path(n)
        m = skia.PathMeasure(p, False)
        L = m.getLength()
        seg = skia.Path()
        m.getSegment(L * r, L * ease(k), seg, True)
        pt = paint(OR, stroke=4.5)
        pt.setPathEffect(skia.DashPathEffect.Make([13, 10], -t * 40))
        cv.drawPath(seg, pt)
        if k < 1:
            pos, _ = m.getPosTan(L * ease(k))
            coin(cv, pos.x(), pos.y(), 1.0, 255, r=15)
        land = prog(t, LAND_T[n], LAND_T[n] + .6)
        if 0 < land < 1:
            ex, ey = _dest(n)
            cv.drawCircle(ex, ey, 10 + 44 * eout(land), paint(OR, int(220 * (1 - land)), stroke=4))
    cv.restore()


def legend(cv, t):
    k = eout(prog(t, T_LEG, T_LEG + .6))
    if k <= 0:
        return
    f = font('med', 27)
    s = L('Countries where requests to split payments are most common',
          'Pays où ces demandes sont les plus courantes')
    tw = f.measureText(s)
    x0, y = 92, 456 - 12 * (1 - k)
    pill = rrp(x0 - 22, y - 30, x0 + 52 + tw + 22, y + 30, 30)
    cv.saveLayerAlpha(None, int(255 * k))
    drop_shadow(cv, pill, 5, 8, 35)
    cv.drawPath(pill, paint('#ffffff'))
    cv.drawRRect(skia.RRect.MakeRectXY(R(x0, y - 15, x0 + 30, y + 15), 7, 7), paint(OR))
    text(cv, s, x0 + 48, y, f, hexc(INK), anchor='l')
    cv.restore()


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, TITLE, y0=124, size=54, gap=70)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    k = flag_scene(cv, t)
    map_layer(cv, t)
    arcs(cv, t)
    flag_draw(cv, t, k)
    labels(cv, t)
    legend(cv, t)
    cv.restore()


if __name__ == '__main__':
    run('american_tradition', DUR, draw)
