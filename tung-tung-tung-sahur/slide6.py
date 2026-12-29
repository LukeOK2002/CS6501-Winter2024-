"""Slide 6: Drake's voyage to Indonesia, then Tunger beside pentungan. 1080x1440, same look.

  0.0  "English sailors first brought tungers to Indonesia in 1579": the ship follows Drake's course for
       5 seconds, down the Atlantic, through the Strait of Magellan and up the Pacific coast
  5.0  landfall: Indonesia turns black
  5.7  "It is thought that..."; the globe gives way to outlines of the Tunger and the pentungan
  9.9  "The device is traditionally used..."
  8.2  an arrow runs from the label "Pentungan" to the beater, and is gone before the beater moves
 11.5  the beater knocks the pentungan: tung, tung, tung

Run:  python3 slide6.py      STILLS=2,9 OUT=/tmp python3 slide6.py
"""
import os, json, math
import numpy as np
import skia
from slide import *                                   # noqa
from slide2 import F, TR, L

NAME = 'tung-06-voyage'
DUR, COVER = 14.5, 11.28
Y0, LH = 140, 70
T_SAIL, T_TEXT, T_SWAP = (0, 5.0), (5.7, 9.9), (5.8, 6.35)
SP = measure(' ', F) + 2 * TR + 3
F_LAB, F_SMALL = font('semi', 36), font('med', 30)

TEXT0 = [['English sailors first brought'], ['#tungers', 'to Indonesia in 1579']]
TEXT1 = [['It is thought that the Indonesian'], ['#pentungan', 'derives its name from'], ['the English', '#tunger']]
TEXT2 = [['The device is traditionally used'], ['for calling people for', '#Sahur', ', a'],
         ['pre-dawn meal eaten during Ramadan']]


def draw_rows(cv, rows, t, t0, out=0.0):
    """Lines of text ('#word' sits in a black box); they rise in from t0, or are simply there if t0 is None."""
    for r, row in enumerate(rows):
        p = 1.0 if t0 is None else eout(prog(t, t0 + r * .09, t0 + .55 + r * .09))
        x, y = L, Y0 + r * LH - 16 * out
        for s in row:
            if s[0] == '#':
                rv, ta = 1.0, 1.0
                if t0 is not None:
                    b = t0 + .5 + r * .12
                    rv, ta = prog(t, b, b + .35), prog(t, b + .1, b + .3)
                gap = 0 if row[-1][0] == ',' else SP - 4
                x += box_word(cv, s[1:], x, y, F, reveal=rv, text_a=ta, padx=14, pad_top=46, pad_bot=15, track=TR) + gap
                x += 1 if not gap else 0
            else:
                x += draw_text(cv, s, x, y + (1 - p) * 26, F, INK, p, TR) + SP


def draw_words(cv, t):
    starts = [None] + [k + .2 for k in T_TEXT]
    ends = list(T_TEXT) + [DUR + 1]
    for rows, t0, t1 in zip((TEXT0, TEXT1, TEXT2), starts, ends):
        out = ease(prog(t, t1, t1 + .25))
        if out < 1 and (t0 is None or t > t0):
            cv.saveLayerAlpha(None, int(255 * (1 - out)))
            draw_rows(cv, rows, t, t0, out)
            cv.restore()


# ------------------------------------------------------------ globe
G = json.load(open(os.path.join(HERE, 'globe.json')))
CX, CY, RAD = 540, 900, 440


def unit(ll):
    lon, lat = np.radians(np.asarray(ll, float)).T
    return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]


LAND, INDO, COAST = ([unit(a) for a in G[k]] for k in ('land', 'indo', 'coast'))
GRID = [unit([(lo, la) for la in range(-80, 81, 4)]) for lo in range(-180, 180, 20)] + \
       [unit([(lo, la) for lo in range(-180, 181, 4)]) for la in range(-60, 61, 20)]

# Plymouth, Mogador, Cape Verde, Brazil, the Plate, Magellan, Valparaiso, Callao, Guatulco,
# New Albion, Palau, Ternate (longitudes run on westwards past -180)
STOPS = np.array([(-4.2, 50.2), (-9, 44.5), (-11.5, 31.5), (-24, 15.5), (-32, -4), (-33.3, -9), (-37.5, -15), (-41, -24), (-53, -37),
                  (-67, -50), (-74, -54), (-77, -46), (-73, -33), (-78.5, -12), (-82.7, -5), (-82, 2), (-86, 8.5), (-97, 14.6), (-107, 18.5), (-115, 26), (-123, 34),
                  (-125, 38), (-150, 28), (-190, 13), (-225.5, 7.5), (-232.7, .9)], float)


def _spline(P, n=24):
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        s = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s ** 2 + (3 * b - a - 3 * c + d) * s ** 3))
    return np.vstack(out + [P[-2:-1]])


LL = _spline(STOPS)
ROUTE = unit(LL)
_d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ROUTE, axis=0), axis=1))]
U = _d / _d[-1]


def where(u):
    return np.array([np.interp(u, U, LL[:, 0]), np.interp(u, U, LL[:, 1])])


def sail(t):
    p = prog(t, *T_SAIL)
    return .5 * p + .5 * ease(p)


def camera(t):
    """The globe turns to follow the ship, looking a little ahead and smoothing out the corners."""
    c = np.mean([where(sail(t + d)) for d in np.linspace(-.35, .45, 9)], 0)
    return c[0], c[1] * .55 + 4


def project(V, cam):
    lo, la = math.radians(cam[0]), math.radians(cam[1])
    e = np.array([-math.sin(lo), math.cos(lo), 0])
    n = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    f = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    return np.c_[CX + RAD * (V @ e), CY - RAD * (V @ n)], V @ f


def runs(path, V, cam):
    """Add the visible stretches of a line."""
    P, z = project(V, cam)
    ok = z > 0
    if not ok.any():
        return
    cut = np.flatnonzero(np.diff(ok.astype(int))) + 1
    for seg, o in zip(np.split(P, cut), np.split(ok, cut)):
        if o[0] and len(seg) > 1:
            path.addPoly([skia.Point(*q) for q in seg.tolist()], False)


def fills(path, rings, cam):
    for V in rings:
        P, z = project(V, cam)
        if (z > 0).any():
            back = z < 0                               # behind the horizon: slide out to the rim
            if back.any():
                d = P[back] - (CX, CY)
                P[back] = (CX, CY) + d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] * (RAD + 2)
            path.addPoly([skia.Point(*q) for q in P.tolist()], True)


def draw_ship(cv, x, y, t, a):
    """A small galleon, sailing left; the origin is at the waterline."""
    cv.save()
    cv.translate(x, y - 6)
    cv.rotate(4 * math.sin(t * 7))
    cv.scale(1.25, 1.25)
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in [(-42, -16), (-26, -13), (18, -13), (22, -24), (40, -26), (33, 0), (24, 8),
                                        (-22, 8), (-32, -2)]], True)
    for mx, w, top, bot in ((-20, 13, -46, -20), (2, 17, -60, -20), (23, 11, -52, -31)):
        p.addRect(skia.Rect.MakeLTRB(mx - 1.2, top - 9, mx + 1.2, -12))
        q = skia.Path()
        q.moveTo(mx + w * .7, top)
        q.lineTo(mx - w * .7, top)
        q.quadTo(mx - w * 1.6, (top + bot) / 2, mx - w, bot)
        q.lineTo(mx + w * .8, bot)
        q.quadTo(mx + w * .35, (top + bot) / 2, mx + w * .7, top)
        q.close()
        p.addPath(q)
    p.addPoly([skia.Point(*q) for q in [(-40, -15), (-58, -27), (-57, -29), (-36, -18)]], True)
    cv.drawPath(p, paint(PAPER, a, stroke=9))
    cv.drawPath(p, paint(INK, a))
    cv.restore()


def draw_globe(cv, t):
    out = ease(prog(t, *T_SWAP))
    if out >= 1:
        return
    cam, u = camera(t), sail(t)
    cv.saveLayerAlpha(None, int(255 * (1 - out)))
    cv.save()
    k = 1 - .12 * out
    cv.translate(CX, CY); cv.scale(k, k); cv.translate(-CX, -CY)
    disc = skia.Path()
    disc.addCircle(CX, CY, RAD)
    cv.save()
    cv.clipPath(disc, True)
    g = skia.Path()
    for V in GRID:
        runs(g, V, cam)
    cv.drawPath(g, paint('#D4D4D4', 1, stroke=1.6))
    f = skia.Path(); f.setFillType(skia.PathFillType.kWinding)
    fills(f, LAND + INDO, cam)
    cv.drawPath(f, paint(LIGHT))
    cv.drawPath(f, paint(LIGHT, stroke=1))
    c = skia.Path()
    for V in COAST:
        runs(c, V, cam)
    cv.drawPath(c, paint(INK, stroke=2.2))
    hit = ease(prog(t, T_SAIL[1], T_SAIL[1] + .3))
    if hit > 0:
        i = skia.Path()
        fills(i, INDO, cam)
        cv.drawPath(i, paint(INK, hit))
    m = U <= u
    V = np.vstack([ROUTE[m], unit([where(u)])])
    r = skia.Path()
    runs(r, V, cam)
    cv.drawPath(r, paint(PAPER, stroke=11))
    pt = paint(INK, stroke=5.5, cap='butt')
    pt.setPathEffect(skia.DashPathEffect.Make([16, 10], 0))
    cv.drawPath(r, pt)
    cv.restore()
    cv.drawPath(disc, paint(INK, stroke=5))
    P, z = project(ROUTE[:1], cam)
    a = 1 - ease(prog(t, .75, 1.0))
    if z[0] > .1 and a > 0:
        x, y = P[0]
        cv.drawCircle(float(x), float(y), 9, paint(INK, a))
        cv.save(); cv.saveLayerAlpha(None, int(255 * a))
        box_word(cv, 'Plymouth, 1577', float(x) + 62, float(y) - 6, F_LAB, padx=14, pad_top=37, pad_bot=14, track=-.5)
        cv.restore(); cv.restore()
    P, _ = project(unit([where(u)]), cam)
    x, y = map(float, P[0])
    draw_ship(cv, x, y, t, 1)
    if hit > 0:
        box_word(cv, 'Indonesia, 1579', x - 150, y - 130, F_LAB, reveal=prog(t, T_SAIL[1] + .1, T_SAIL[1] + .4),
                 text_a=prog(t, T_SAIL[1] + .2, T_SAIL[1] + .4), padx=14, pad_top=37, pad_bot=14, track=-.5)
    cv.restore()
    cv.restore()


# ------------------------------------------------------------ the two objects
def curve(pts, close=False):
    """Smooth path through points."""
    P = np.array(pts, float)
    Q = np.vstack([P[-1], P, P[:2]]) if close else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    p = skia.Path()
    p.moveTo(*Q[1])
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        p.cubicTo(*(b + (c - a) / 6), *(c - (d - b) / 6), *c)
    if close:
        p.close()
    return p


def almond(cx, cy, w, h):
    p = skia.Path()
    p.moveTo(cx - w, cy + h * .1)
    p.cubicTo(cx - w * .5, cy - h * 1.25, cx + w * .5, cy - h * 1.25, cx + w, cy + h * .1)
    p.cubicTo(cx + w * .45, cy + h * 1.2, cx - w * .45, cy + h * 1.2, cx - w, cy + h * .1)
    p.close()
    return p


def knot(cx, cy, w, h):
    """A knot in the grain: one spindle inside another."""
    return [(almond_v(cx, cy, w * k, h * k), THIN) for k in (1, .42)]


def almond_v(cx, cy, w, h):
    p = skia.Path()
    p.moveTo(cx, cy - h)
    p.cubicTo(cx + w * 1.3, cy - h * .35, cx + w * 1.3, cy + h * .35, cx, cy + h)
    p.cubicTo(cx - w * 1.3, cy + h * .35, cx - w * 1.3, cy - h * .35, cx, cy - h)
    p.close()
    return p


def grain(*lines):
    return [(curve(q), THIN) for q in lines]


BOLD, THIN = 6.5, 3.6                                  # THIN strokes taper at both ends
# the Tunger, in the photo's pixels
LEG_L = curve([(362, 664), (368, 657), (375, 663), (374, 730), (364, 792), (359, 840), (357, 878), (351, 886),
               (344, 879), (349, 832), (350, 794), (360, 732)], True)
LEG_R = curve([(456, 662), (462, 655), (468, 662), (470, 730), (477, 798), (480, 848), (481, 879), (475, 887),
               (468, 880), (467, 842), (465, 800), (458, 732)], True)
TUNGER = [
    (curve([(421, 113), (447, 121), (463, 146), (467, 190), (466, 300), (463, 430), (461, 560), (459, 690),
            (453, 742), (436, 763), (414, 766), (390, 757), (376, 733), (372, 680), (372, 560), (371, 430),
            (373, 300), (375, 190), (380, 145), (396, 121)], True), BOLD),
    (LEG_L, 5), (LEG_R, 5),
    (almond(394, 210, 15, 11), 4.6), (almond(444, 212, 16, 11), 4.6),
    (curve([(421, 114), (424, 160), (420, 230), (423, 310), (419, 420), (424, 520), (421, 610), (427, 690), (422, 764)]), 3.6),
    (curve([(358, 709), (368, 715), (379, 707)]), 4.6), (curve([(358, 717), (368, 723), (379, 715)]), 4.6),
    (curve([(451, 707), (462, 715), (473, 710)]), 4.6), (curve([(451, 715), (462, 723), (473, 718)]), 4.6),
] + grain(
    [(396, 133), (393, 158), (397, 186)], [(408, 128), (407, 160), (410, 188)], [(446, 135), (450, 160), (446, 188)],
    [(435, 130), (437, 160), (434, 192)], [(385, 240), (389, 330), (384, 420)], [(398, 236), (402, 290), (397, 350)],
    [(410, 250), (407, 330), (411, 400)], [(436, 240), (433, 275), (438, 300)], [(455, 240), (452, 300), (455, 350)],
    [(441, 375), (438, 450), (443, 520)], [(453, 390), (450, 470), (452, 560)], [(384, 450), (388, 530), (383, 620)],
    [(397, 400), (400, 450), (396, 500)], [(410, 450), (413, 500), (409, 540)], [(436, 560), (440, 620), (436, 690)],
    [(448, 590), (446, 620), (449, 648)], [(391, 640), (394, 690), (392, 735)], [(408, 620), (412, 680), (408, 740)],
    [(438, 712), (440, 730), (437, 748)]) + knot(444, 335, 8, 26) + knot(403, 575, 8, 28)

# the pentungan: a hollowed log with a long slit, hung on a cord; origin at its top centre
_body = skia.Path()
_body.moveTo(-58, 4)
_body.cubicTo(-63, 110, -56, 210, -60, 330)
_body.cubicTo(-64, 440, -57, 540, -60, 634)
_body.cubicTo(-58, 666, 58, 666, 60, 634)
_body.cubicTo(57, 540, 65, 440, 60, 330)
_body.cubicTo(55, 210, 63, 110, 58, 4)
_rim = skia.Path(); _rim.addOval(skia.Rect.MakeLTRB(-58, -18, 58, 26))
_ring = skia.Path(); _ring.addOval(skia.Rect.MakeLTRB(-40, -10, 40, 18))
_ring2 = skia.Path(); _ring2.addOval(skia.Rect.MakeLTRB(-20, -3, 20, 11))
_cord = skia.Path()
_cord.moveTo(-28, 4)
_cord.cubicTo(-30, -110, 30, -110, 28, 4)
KENT = [(_body, BOLD), (_rim, BOLD), (_cord, 6), (_ring, 2.6), (_ring2, 2.6)] + grain(
    [(-45, 40), (-48, 120), (-43, 210)], [(-33, 34), (-31, 70), (-34, 104)], [(-10, 40), (-8, 70), (-11, 98)],
    [(10, 36), (13, 62), (9, 88)], [(33, 40), (30, 90), (34, 140)], [(46, 50), (43, 130), (47, 200)],
    [(-30, 130), (-33, 200), (-28, 270)], [(-48, 240), (-44, 300), (-48, 360)], [(30, 170), (33, 230), (29, 290)],
    [(47, 400), (50, 470), (46, 540)], [(-46, 400), (-50, 480), (-45, 570)], [(-29, 440), (-32, 510), (-28, 580)],
    [(31, 430), (28, 500), (32, 560)], [(-12, 585), (-9, 612), (-13, 640)], [(12, 580), (15, 606), (11, 630)],
    [(36, 580), (39, 606), (36, 632)], [(-36, 598), (-34, 616), (-37, 634)]) + knot(41, 320, 9, 42) + knot(-33, 360, 7, 30)
SLIT = skia.Path()
SLIT.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-13, 118, 13, 560), 13, 13))
_bat = skia.Path()
_bat.moveTo(-10, 372)
_bat.cubicTo(-8, 260, -20, 130, -20, 28)
_bat.cubicTo(-20, -8, 20, -8, 20, 28)
_bat.cubicTo(20, 130, 8, 260, 10, 372)
_bat.cubicTo(10, 388, -10, 388, -10, 372)
_bat.close()
BEATER = [(_bat, BOLD)] + grain([(-8, 22), (-10, 90), (-6, 160)], [(3, 40), (5, 110), (2, 190)], [(11, 24), (12, 70), (9, 120)],
                                [(-2, 210), (0, 270), (-2, 340)])
T_ARROW = (8.2, 10.8)                                  # drawn from, wiped away from
KNOCKS = [11.5, 11.9, 12.3]


def pen(cv, strokes, t, t0, span):
    for i, (path, w) in enumerate(strokes):
        a = t0 + span * .75 * i / len(strokes)
        p = eio(prog(t, a, a + (.9 if w > 4 else .4)))
        if p <= 0:
            continue
        m = skia.PathMeasure(path, False)
        n = m.getLength()
        if w == THIN:
            k = max(6, int(n / 5))
            q = [m.getPosTan(n * p * j / k)[0] for j in range(k + 1)]
            for j in range(k):
                cv.drawLine(q[j], q[j + 1], paint(INK, stroke=.9 + (w - .9) * math.sin(math.pi * p * (j + .5) / k) ** .7))
            continue
        if path in (LEG_L, LEG_R, _rim):                # these sit in front of the body
            cv.drawPath(path, paint(PAPER, p))
        seg = skia.Path()
        m.getSegment(0, n * p, seg, True)
        if p >= 1:
            seg = path
        cv.drawPath(seg, paint(INK, stroke=w))


def beat(t):
    for i, k in enumerate(KNOCKS):
        if k - .16 <= t < k:
            return ein(prog(t, k - .16, k), 2)
        if k <= t < k + .22:
            return 1 - eout(prog(t, k, k + .22), 2)
    return 0.0


def draw_objects(cv, t):
    t0 = T_SWAP[0] + .25
    if t < t0:
        return
    s, top = 1.03, 442
    cv.save()
    cv.translate(300 - 419 * s, top - 112 * s)
    cv.scale(s, s)
    pen(cv, TUNGER, t, t0, 1.6)
    cv.restore()
    shake = sum(6 * math.exp(-(t - k) * 10) * math.sin((t - k) * 34) for k in KNOCKS if t > k)
    cv.save()
    cv.translate(720 - shake * .4, top + 92)
    cv.scale(s * 1.04, s * 1.04)
    cv.rotate(-shake * .12)
    pen(cv, KENT, t, t0 + .5, 1.6)
    p = eio(prog(t, t0 + 1.2, t0 + 1.8))
    if p > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(-20, 110, 20, 110 + 460 * p))
        cv.drawPath(SLIT, paint(INK))
        cv.restore()
    cv.restore()
    cv.save()                                           # the beater swings from its handle
    cv.translate(880, 1090)
    cv.rotate(lerp(10, -11, beat(t)))
    cv.translate(0, -388)
    pen(cv, BEATER, t, t0 + 1.3, .8)
    cv.restore()
    for k in KNOCKS:
        p = prog(t, k, k + .26)
        if 0 < p < 1:
            e = eout(p, 2.5)
            for a in (-75, -45, -15):
                c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                r0, r1 = 24 + 34 * e, 40 + 56 * e
                cv.drawLine(812 + c * r0, 690 + q * r0, 812 + c * r1, 690 + q * r1, paint(INK, stroke=6 * (1 - p) + .6))
    for cx, name, sub, d in ((300, 'Tunger', 'England', .9), (720, 'Pentungan', 'Indonesia', 1.5)):
        w = measure(name, F_LAB, -.5) + 32
        box_word(cv, name, cx - w / 2, 1330, F_LAB, reveal=prog(t, t0 + d, t0 + d + .35),
                 text_a=prog(t, t0 + d + .1, t0 + d + .3), padx=16, pad_top=37, pad_bot=14, track=-.5)
        draw_text(cv, sub, cx, 1384, F_SMALL, INK, prog(t, t0 + d + .3, t0 + d + .6), -.4, anchor='c')


def draw_arrow(cv, t):
    """From the label up to the beater's handle; it leaves the way it came."""
    p, q = eio(prog(t, T_ARROW[0], T_ARROW[0] + .6)), eio(prog(t, T_ARROW[1], T_ARROW[1] + .4))
    if p <= 0 or q >= 1:
        return
    c = skia.Path()
    c.moveTo(842, 1319)
    c.cubicTo(905, 1319, 935, 1240, 893, 1118)
    m = skia.PathMeasure(c, False)
    n = m.getLength()
    seg = skia.Path()
    m.getSegment(n * q, n * p, seg, True)
    cv.drawPath(seg, paint(INK, stroke=5))
    pos, tan = m.getPosTan(n * p)
    cv.save()
    cv.translate(pos.x(), pos.y())
    cv.rotate(math.degrees(math.atan2(tan.y(), tan.x())))
    h = skia.Path()
    h.moveTo(-17, -15); h.lineTo(0, 0); h.lineTo(-17, 15)
    cv.drawPath(h, paint(INK, min(1, p * 4) * (1 - ease(prog(q, .8, 1))), stroke=5))
    cv.restore()


def draw(cv, t):
    draw_words(cv, t)
    draw_globe(cv, t)
    draw_objects(cv, t)
    draw_arrow(cv, t)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
