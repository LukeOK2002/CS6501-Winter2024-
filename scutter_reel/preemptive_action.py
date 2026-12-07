"""'The government has begun to take preemptive action against homebrewing sites' -- two versions,
60 fps, on a map of the island of Ireland drawn as one shape (no border).

drones : an RAF fighter jet sweeps in from the north-east; targets lock and black explosions go
         off at Muff, Castleblayney and Renvyle, leaving smoking craters. Then: "Conducted with
         the help of the RAF, they have been passed off as [agricultural accidents]."
arrests: a handcuff marker drops onto Belmullet, Tubbercurry and Moville in turn. Then: "Arrests
         have taken place of homebrewing operators under [contrived pretences]."

Geometry: ireland_map.json from build_ireland.py (Eurostat GISCO, © EuroGeographics).
Run: python3 preemptive_action.py [drones|arrests] [dither]     (no version: both;
     'dither' renders <name>_dither.mp4 with the artwork in 1-bit dots;
     STILLS=1.0,2.5,6.0 for preview frames)
"""
import os, sys, json, math
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa
from dither import dither_surface

FPS_P = 60
L = 84
TITLE = 'The government has begun to take preemptive action against homebrewing sites'
VERSIONS = {
    'drones': dict(name='preemptive_drones', dur=7.6, t_sub=4.3,
                   sub=[('w', 'Conducted with the help of the RAF, they have been passed off as'),
                        ('box', 'agricultural accidents'), ('w', '.')]),
    'arrests': dict(name='preemptive_arrests', dur=7.0, t_sub=3.6,
                    sub=[('w', 'Arrests have taken place of homebrewing operators under'),
                         ('box', 'contrived pretences'), ('w', '.')]),
}

F_T = font('med', 66)
TR_T = -2.2
TITLE_LH = 76
F_S = font('med', 38)
TR_S = -1.0
SUB_LH = 52
F_LAB = font('med', 26)
F_NOTE = font('med', 17)

# ---------------------------------------------------------------- map
GEO = json.load(open(os.path.join(HERE, 'ireland_map.json')))


def ll(lat, lon):
    """lat/lon -> screen, same projection as build_ireland.py."""
    l, p, p0 = math.radians(lon - GEO['lon0']), math.radians(lat), math.radians(GEO['lat0'])
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    x = 6371.0 * k * math.cos(p) * math.sin(l)
    y = 6371.0 * k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    return np.array([GEO['x_off'] + x * GEO['scale'], GEO['y_off'] - y * GEO['scale']])


def ring_path(rings):
    p = skia.Path()
    p.setFillType(skia.PathFillType.kEvenOdd)
    for r in rings:
        p.addPoly([skia.Point(x, y) for x, y in r], True)
    return p


def merged(paths):
    """Union, each part grown by ~0.6 px so the seam between them closes completely."""
    b = skia.OpBuilder()
    grow = paint(INK, stroke=1.2)
    for p in paths:
        q = skia.Path()
        grow.getFillPath(p, q)
        b.add(p, skia.PathOp.kUnion_PathOp)
        b.add(q, skia.PathOp.kUnion_PathOp)
    return b.resolve()


ISLAND = merged([ring_path(GEO['ie']), ring_path(GEO['ni'])])     # one island, no border
_MAP_IMG = None


def map_image():
    global _MAP_IMG
    if _MAP_IMG is None:
        s = skia.Surface(W, H)
        c = s.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        c.drawPath(ISLAND, paint('#E8E8E8'))
        c.drawPath(ISLAND, paint(INK, stroke=2.0))
        _MAP_IMG = s.makeImageSnapshot()
    return _MAP_IMG


# ---------------------------------------------------------------- sites
SITES = {   # name, lat, lon, label elbow (dx, dy); drones in the order the jet hits them
    'drones': [('Muff', 55.0672, -7.2708, (70, 56)),
               ('Castleblayney', 54.1196, -6.7375, (60, 52)),
               ('Renvyle', 53.6085, -9.9910, (-56, -50))],
    'arrests': [('Belmullet', 54.2247, -9.9906, (-54, 52)),
                ('Tubbercurry', 54.0558, -8.7286, (54, 52)),
                ('Moville', 55.1897, -7.0400, (66, 62))],
}
SITE_XY = {v: [ll(la, lo) for _, la, lo, _ in ss] for v, ss in SITES.items()}
T_LAB = 0.85


def draw_site_labels(cv, t, version):
    for i, ((name, _, _, (dx, dy)), p0) in enumerate(zip(SITES[version], SITE_XY[version])):
        t0 = T_LAB + i * 0.15
        p = prog(t, t0, t0 + 0.5)
        if p <= 0:
            continue
        x, y = p0
        sx = 1 if dx > 0 else -1
        e = (x + dx, y + dy)
        leader(cv, [(x, y), e, (e[0] + sx * 26, e[1])], eio(p))
        draw_text(cv, name, e[0] + sx * 34, e[1] + 9, F_LAB, INK, prog(t, t0 + 0.25, t0 + 0.6), -0.6,
                  anchor='l' if sx > 0 else 'r')


# ---------------------------------------------------------------- shared helpers
def catmull(pts, n=10):
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for u in np.linspace(0, 1, n, endpoint=False):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    out.append(P[-2])
    return np.array(out)


def poly_path(pts, closed=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def jagged(cx, cy, r_out, r_in, n, rng_vals, rot=0.0):
    """Star-burst polygon: n spikes, radii jittered by rng_vals (2n values in [-1, 1])."""
    pts = []
    for k in range(2 * n):
        a = rot + math.pi * k / n
        r = (r_out if k % 2 == 0 else r_in) * (1 + 0.18 * rng_vals[k])
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly_path(pts)


# ---------------------------------------------------------------- drones: jet path
JET_T0 = 1.25
JET_V = 580.0                   # px per second
HIT_LAG = 0.10                  # explosion just after the jet passes over
_D = SITE_XY['drones']          # in from the north-east, down to Castleblayney, then out west
_ctrl = [_D[0] + (440, -260), _D[0] + (200, -128), _D[0], _D[1], _D[2],
         _D[2] + (-300, 36), _D[2] + (-660, 60)]
PATH = catmull(_ctrl, 90)
_seg = np.hypot(*np.diff(PATH, axis=0).T)
ARC = np.concatenate([[0], np.cumsum(_seg)])
S_SITE = [ARC[int(np.argmin(np.hypot(*(PATH - p).T)))] for p in _D]
T_HIT = [JET_T0 + s / JET_V + HIT_LAG for s in S_SITE]
JET_END = JET_T0 + ARC[-1] / JET_V


def path_at(s):
    s = clamp(s, 0, ARC[-1])
    i = int(np.clip(np.searchsorted(ARC, s) - 1, 0, len(ARC) - 2))
    k = (s - ARC[i]) / max(_seg[i], 1e-9)
    pos = PATH[i] + (PATH[i + 1] - PATH[i]) * k
    j0, j1 = max(i - 3, 0), min(i + 4, len(PATH) - 1)
    d = PATH[j1] - PATH[j0]
    return pos, math.degrees(math.atan2(d[1], d[0]))


def jet_shape():
    up = [(60, 0), (48, 3.6), (30, 6.4), (12, 7.4), (-15, 38), (-24, 38), (-22, 10), (-33, 8),
          (-41, 20), (-49, 21), (-47, 7), (-53, 5)]
    pts = up + [(x, -y) for x, y in up[::-1][:-1]]
    return poly_path(pts)


JET = jet_shape()


def draw_jet(cv, t):
    s = JET_V * (t - JET_T0)
    if s < 0 or s > ARC[-1]:
        return
    pos, ang = path_at(s)
    # shadow on the ground, offset down-right
    cv.save()
    cv.translate(pos[0] + 20, pos[1] + 30)
    cv.rotate(ang)
    cv.scale(1.15, 1.15)
    cv.drawPath(JET, paint(INK, 0.16))
    cv.restore()
    cv.save()
    cv.translate(*pos)
    cv.rotate(ang)
    cv.scale(1.15, 1.15)
    cv.drawPath(JET, paint(PAPER, stroke=5))
    cv.drawPath(JET, paint(INK))
    cv.drawOval(skia.Rect.MakeLTRB(25, -3.6, 43, 3.6), paint(PAPER))          # canopy
    line(cv, 2, 0, 20, 0, 1.6, PAPER)                                          # spine
    for sy in (-1, 1):                                                         # RAF roundels
        cv.drawCircle(-14, sy * 22, 6.0, paint(PAPER))
        cv.drawCircle(-14, sy * 22, 2.6, paint(INK))
    for sy in (-1, 1):
        line(cv, 8, sy * 9, -12, sy * 31, 1.4, PAPER)                           # wing panel lines
    cv.restore()


def draw_trail(cv, t):
    s = JET_V * (t - JET_T0)
    a = 0.5 * (1 - prog(t, T_HIT[-1] + 0.8, T_HIT[-1] + 1.4))     # gone before the subtitle settles
    if s <= 0 or a <= 0:
        return
    n = int(np.searchsorted(ARC, min(s, ARC[-1])))
    if n < 2:
        return
    pts = list(PATH[:n]) + [path_at(s)[0]]
    p = paint(INK, a, stroke=2.4, cap='butt')
    p.setPathEffect(skia.DashPathEffect.Make([14.0, 10.0], 0.0))
    cv.drawPath(poly_path(pts, closed=False), p)


def draw_reticle(cv, xy, t, th):
    t0 = th - 0.85
    if t < t0 or t >= th:
        return
    k = eio(prog(t, t0, t0 + 0.45))
    a = eout(prog(t, t0, t0 + 0.15))
    if k >= 1:
        a *= 1.0 if math.sin((t - t0) * 38) > -0.3 else 0.25      # blink once locked
    r = lerp(50, 22, k)
    rot = math.radians(90 * (1 - k))
    x, y = xy
    cv.drawCircle(x, y, r, paint(INK, a, stroke=2.6))
    for q in range(4):
        c, s = math.cos(rot + q * math.pi / 2), math.sin(rot + q * math.pi / 2)
        line(cv, x + c * (r - 8), y + s * (r - 8), x + c * (r + 11), y + s * (r + 11), 2.6, INK, a)


# ---------------------------------------------------------------- drones: explosions
WIND = np.array([24.0, -30.0])          # px/s: smoke drifts north-east (prevailing south-westerly)


def _expl_params(seed):
    r = np.random.default_rng(seed)
    return dict(
        spikes=r.uniform(-1, 1, 26), core=r.uniform(-1, 1, 22), rot=r.uniform(0, 6.28),
        puffs=[(r.uniform(0, 6.28), r.uniform(22, 40), r.uniform(20, 31)) for _ in range(9)],
        debris=[(r.uniform(0, 6.28), r.uniform(170, 330), r.uniform(3, 6), r.uniform(0, 90))
                for _ in range(13)],
        scorch=r.uniform(-1, 1, 22),
        splat=[(r.uniform(0, 6.28), r.uniform(22, 36), r.uniform(2.2, 4.2)) for _ in range(7)],
        plume=r.normal(0, 1, (200, 2)))


EXPL = [_expl_params(31 + i) for i in range(len(_D))]


def draw_explosion(cv, xy, te, P):
    if te < 0:
        return
    x, y = xy
    # shock ring
    if te < 0.6:
        k = te / 0.6
        cv.drawCircle(x, y, 18 + 125 * eout(k), paint(INK, min(1.0, 4 * (1 - k)), stroke=0.4 + 3.6 * (1 - k)))
    # crater: jagged black scorch plus splatter, stays for the rest of the clip
    if te > 0.12:
        g = eout(prog(te, 0.12, 0.4))
        cv.drawPath(jagged(x, y, 19 * g, 14 * g, 11, P['scorch'], P['rot']), paint(INK))
        for a, d, rr in P['splat']:
            cv.drawCircle(x + d * g * math.cos(a), y + d * g * math.sin(a), rr * g, paint(INK))
    # smoke: solid puffs rising off the crater, drifting down-wind, swelling then shrinking away
    life, step = 1.6, 0.17
    k0 = max(0, int((te - 0.35 - life) / step))
    k1 = int((te - 0.35) / step)
    puffs = []
    for k in range(k0, k1 + 1):
        age = te - 0.35 - k * step
        if age < 0 or age > life:
            continue
        u = age / life
        jx, jy = P['plume'][k % 200]
        c = np.array([x, y]) + WIND * age + np.array([jx, jy]) * (2 + 7 * u)
        rad = (6 + 13 * eout(min(1.0, u * 2.2))) * (1 - ein(u, 2.2))
        if rad > 0.5:
            puffs.append((c[0], c[1], rad))
    for cx, cy, rad in puffs:                    # one puffy silhouette with a thin white rim
        cv.drawCircle(cx, cy, rad + 1.8, paint(PAPER))
    for cx, cy, rad in puffs:
        cv.drawCircle(cx, cy, rad, paint(INK))
    # the blast itself: black burst, billowing puffs, white-hot core
    if te < 1.5:
        grow = eback(prog(te, 0, 0.16), 2.0)
        fade = 1 - ein(prog(te, 0.4, 0.9), 2)
        R = 78 * grow * fade
        if R > 1:
            cv.drawPath(jagged(x, y, R, R * 0.58, 13, P['spikes'], P['rot'] + te * 0.6), paint(INK))
        drift = WIND * te * 0.6
        for a, d, rr in P['puffs']:
            g = eout(prog(te, 0.06, 0.45))
            rad = rr * g * (1 - ein(prog(te, 0.55, 1.45), 1.6))
            if rad <= 0.5:
                continue
            cx = x + drift[0] + math.cos(a) * d * g
            cy = y + drift[1] + math.sin(a) * d * g
            cv.drawCircle(cx, cy, rad, paint(INK))
        Rc = 0.55 * 78 * grow * (1 - ein(prog(te, 0.12, 0.5), 1.5))
        if Rc > 1:
            cv.drawPath(jagged(x, y, Rc, Rc * 0.6, 11, P['core'], -P['rot'] - te), paint(PAPER))
    # debris
    if te < 0.95:
        for a, v0, sz, rot in P['debris']:
            d = v0 * (1 - math.exp(-te * 4.5)) / 4.5
            cx, cy = x + d * math.cos(a), y + d * math.sin(a)
            cv.save()
            cv.translate(cx, cy)
            cv.rotate(rot + te * 400)
            cv.drawRect(skia.Rect.MakeLTRB(-sz / 2, -sz / 2, sz / 2, sz / 2),
                        paint(INK, 1 - prog(te, 0.5, 0.95)))
            cv.restore()


def shake(t):
    off = np.zeros(2)
    for i, th in enumerate(T_HIT):
        te = t - th
        if 0 <= te < 1.0:
            off += 7 * math.exp(-te * 6) * np.array([math.sin(te * 52 + i), math.cos(te * 45 + 2 * i)])
    return off


# ---------------------------------------------------------------- arrests: handcuff markers
T_PIN = [1.7, 2.2, 2.7]
PIN_H, PIN_R = 68.0, 36.0       # circle centre height above the tip, radius


def pin_path():
    h, r = PIN_H, PIN_R
    b = math.asin(r / h)
    Lt = math.sqrt(h * h - r * r)
    tl = (-Lt * math.sin(b), -Lt * math.cos(b))
    a_l = math.degrees(math.atan2(tl[1] + h, tl[0]))
    p = skia.Path()
    p.moveTo(0, 0)
    p.lineTo(*tl)
    p.arcTo(skia.Rect.MakeLTRB(-r, -h - r, r, -h + r), a_l, 360 - 2 * (a_l - 90), False)
    p.close()
    return p


PIN = pin_path()


def _cuff(cv, c, ang):
    """One cuff: the ring, and the lock housing on the side facing the chain (local +x)."""
    cv.save()
    cv.translate(*c)
    cv.rotate(ang)
    cv.drawCircle(0, 0, 10.5, paint(PAPER, stroke=4.6))
    cv.drawRoundRect(skia.Rect.MakeLTRB(6, -6.5, 17, 6.5), 2.5, 2.5, paint(PAPER))
    cv.restore()


def draw_cuffs(cv, cx, cy, s=0.92):
    """White handcuffs icon centred on (cx, cy): two cuffs on a diagonal, chained in the middle."""
    cv.save()
    cv.translate(cx, cy)
    cv.scale(s, s)
    _cuff(cv, (-15, 13), -45)
    _cuff(cv, (15, -13), 135)
    for k, (x, y) in enumerate(((-3.8, 3.4), (0, 0), (3.8, -3.4))):
        cv.save()
        cv.translate(x, y)
        cv.rotate(-41 + (90 if k == 1 else 0))
        cv.drawOval(skia.Rect.MakeLTRB(-4.2, -2.6, 4.2, 2.6), paint(PAPER, stroke=2.0))
        cv.restore()
    cv.restore()


def draw_marker(cv, xy, t, tp):
    x, y = xy
    # siren pulses before the marker lands
    for k in range(2):
        tk = tp - 0.55 + 0.22 * k
        a = prog(t, tk, tk + 0.65)
        if 0 < a < 1:
            cv.drawCircle(x, y, 6 + 54 * eout(a), paint(INK, (1 - a) * 0.9, stroke=2.6))
    d = prog(t, tp, tp + 0.4)
    if d <= 0:
        return
    s = eback(d, 2.2)
    drop = -34 * (1 - eout(d, 3))
    cv.drawOval(skia.Rect.MakeLTRB(x - 15 * s, y - 4.5 * s, x + 15 * s, y + 4.5 * s), paint(INK, 0.22))
    cv.save()
    cv.translate(x, y + drop)
    cv.scale(s, s)
    cv.drawPath(PIN, paint(PAPER, stroke=6))
    cv.drawPath(PIN, paint(INK))
    draw_cuffs(cv, 0, -PIN_H)
    cv.restore()


# ---------------------------------------------------------------- text
def title_lines():
    return wrap(TITLE, F_T, W - 2 * L, TR_T)


def draw_title(cv, t):
    base = 160
    for i, ln in enumerate(title_lines()):
        draw_text(cv, ln, L, base + i * TITLE_LH, F_T, INK, 1.0, TR_T)    # on screen from frame 0


def sub_layout(segs):
    """Words of the subtitle, the boxed phrase kept whole and punctuation glued to what precedes it."""
    toks = []
    for kind, s in segs:
        if kind == 'box':
            toks.append(('box', s))
        else:
            toks += [('w', w) for w in s.split(' ') if w]
    sp = measure(' ', F_S) + TR_S
    lines, cur, x = [], [], 0.0
    pad = 12
    prev = None
    for kind, s in toks:
        w = measure(s, F_S, TR_S) + (2 * pad if kind == 'box' else 0)
        glue = kind == 'w' and s in ('.', ',')
        if cur and not glue and x + sp + w > W - 2 * L:
            lines.append(cur)
            cur, x = [], 0.0
        if cur and not glue:
            x += sp
        cur.append((kind, s, x + (3 if glue and prev == 'box' else 0)))
        x += w
        prev = kind
    lines.append(cur)
    return lines, pad


def draw_subtitle(cv, t, y0, segs, t0):
    lines, pad = sub_layout(segs)
    for i, ln in enumerate(lines):
        p = eout(prog(t, t0 + i * 0.1, t0 + 0.6 + i * 0.1), 3)
        if p <= 0:
            continue
        y = y0 + i * SUB_LH + (1 - p) * 26
        for kind, s, x in ln:
            if kind == 'box':
                box_word(cv, s, L + x, y, F_S, reveal=prog(t, t0 + 0.25, t0 + 0.7),
                         text_a=prog(t, t0 + 0.45, t0 + 0.8), padx=pad, track=TR_S)
            else:
                draw_text(cv, s, L + x, y, F_S, INK, p, TR_S)


# ---------------------------------------------------------------- frame
def make_draw(version, dither=False):
    """dither=True: the map, jet, explosions and markers are dithered to 1-bit dots; the type
    (title, subtitle, place labels, credit) is drawn crisp on top."""
    V = VERSIONS[version]
    art_surf = skia.Surface(W, H) if dither else None

    def draw(cv, t):
        art = cv
        if dither:
            art = art_surf.getCanvas()
            art.clear(col(PAPER))
        off = shake(t) if version == 'drones' else np.zeros(2)
        a = eout(prog(t, 0.15, 0.75))
        art.save()
        art.translate(*off)
        art.save()
        art.translate(0, 24 * (1 - a))
        art.drawImage(map_image(), 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), paint(INK, a))
        art.restore()
        if not dither:
            draw_site_labels(art, t, version)
        if version == 'drones':
            draw_trail(art, t)
            for xy, th in zip(_D, T_HIT):
                draw_reticle(art, xy, t, th)
            for xy, th, P in zip(_D, T_HIT, EXPL):
                draw_explosion(art, xy, t - th, P)
            draw_jet(art, t)
        else:
            for xy, tp in zip(SITE_XY['arrests'], T_PIN):
                draw_marker(art, xy, t, tp)
        art.restore()
        if dither:
            cv.drawImage(dither_surface(art_surf), 0, 0)
            cv.save()
            cv.translate(*off)
            draw_site_labels(cv, t, version)
            cv.restore()
        draw_title(cv, t)
        draw_subtitle(cv, t, 160 + len(title_lines()) * TITLE_LH + 22, V['sub'], V['t_sub'])
        draw_text(cv, 'Boundaries: © EuroGeographics', W - 44, 1428, F_NOTE, GREY, 1.0, -0.1, anchor='r')
    return draw


if __name__ == '__main__':
    args = sys.argv[1:]
    dith = 'dither' in args
    todo = [a for a in args if a != 'dither'] or list(VERSIONS)
    for v in todo:
        name = VERSIONS[v]['name'] + ('_dither' if dith else '')
        print(render(name, VERSIONS[v]['dur'], make_draw(v, dith), fps=FPS_P))
