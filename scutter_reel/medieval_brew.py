"""'Scutter has been part of our culture since medieval times' -- 8 s, 60 fps.

A black-and-white Insular miniature in the manner of the Book of Kells: a frame of plaited
interlace with spiral roundels at the corners draws itself in; inside, a haloed monk stirs a
cauldron of scutter over a fire while spiral curls of steam rise from it. A cask beside him is
lettered 'sciodar' in Bunchló GC (Gaelic type). Figures are ringed with rows of dots, as the
manuscript's figures are ringed with red dots.

Run: python3 medieval_brew.py      (STILLS=1.0,3.0,6.0 for preview frames)
"""
import os, sys, math
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

FPS_K = 60
DUR = 8.0
L = 84
TITLE = 'Scutter has been part of our culture since medieval times'
F_T = font('med', 66)
TR_T = -2.2
TITLE_LH = 76
F_CASK = font('gael', 31)


def title_lines():
    return wrap(TITLE, F_T, W - 2 * L, TR_T)


# ---------------------------------------------------------------- frame geometry
BAND = 60.0
FX0, FX1 = float(L), float(W - L)
FY0 = 160 + (len(title_lines()) - 1) * TITLE_LH + 62
FY1 = 1392.0
SX0, SX1, SY0, SY1 = FX0 + BAND, FX1 - BAND, FY0 + BAND, FY1 - BAND     # the picture inside
FLOOR = SY1 - 66                                                          # ground line

T_FRAME = (0.3, 1.35)            # interlace draws itself in, clockwise from top-left
T_SCENE = (0.95, 1.7)            # the miniature inks in


# ---------------------------------------------------------------- small helpers
def V(x, y):
    return np.array([x, y], float)


def catmull(pts, n=10, closed=False):
    P = np.asarray(pts, float)
    P = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for u in np.linspace(0, 1, n, endpoint=False):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    if not closed:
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


def blob(pts):
    return poly_path(catmull(pts, 12, closed=True))


def curve(pts, n=12):
    return poly_path(catmull(pts, n), closed=False)


def inked(cv, path, fill=PAPER, w=3.2):
    cv.drawPath(path, paint(fill))
    cv.drawPath(path, paint(INK, stroke=w))


def stroke(cv, path, w=2.6, c=INK, a=1.0):
    cv.drawPath(path, paint(c, a, stroke=w))


def limb(joints, widths, n=10):
    """Tapered limb through joints with a width at each; one outline with round ends."""
    c = catmull(joints, n)
    sidx = np.linspace(0, len(joints) - 1, len(c))
    w = np.interp(sidx, np.arange(len(joints)), widths) / 2
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    a, b = c + nrm * w[:, None], c - nrm * w[:, None]

    def cap(cen, r, v0):
        a0 = math.atan2(v0[1], v0[0])
        return [cen + r * np.array([math.cos(a0 - k), math.sin(a0 - k)]) for k in np.linspace(0, math.pi, 12)[1:-1]]
    pts = list(a) + cap(c[-1], w[-1], nrm[-1]) + list(b[::-1]) + cap(c[0], w[0], -nrm[0])
    return poly_path(np.array(pts))


def ik(s, h, l1, l2, bend):
    d = h - s
    dist = float(np.clip(np.linalg.norm(d), abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3))
    u = d / max(np.linalg.norm(d), 1e-6)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    hh = math.sqrt(max(l1 * l1 - a * a, 0.0))
    return s + u * a + np.array([-u[1], u[0]]) * hh * bend


# ---------------------------------------------------------------- interlace
def plait_strands(M, N):
    """Closed strands of a plait on an M x N lattice: crossings where i+j is odd, walls at -1/M
    and -1/N that the strands bounce off. With M and N odd no strand runs into a corner."""
    def wall(p):
        return p[0] in (-1, M) or p[1] in (-1, N)
    seen, strands = set(), []
    for i in range(M):
        for j in range(N):
            if (i + j) % 2 == 0:
                continue
            for d in ((1, 1), (1, -1)):
                if ((i, j), d) in seen:
                    continue
                verts, p, dd = [], (i, j), d
                while True:
                    seen.add((p, dd))
                    seen.add((p, (-dd[0], -dd[1])))
                    verts.append(p)
                    q = (p[0] + dd[0], p[1] + dd[1])
                    while wall(q):
                        verts.append(q)
                        if q[0] in (-1, M):
                            dd = (-dd[0], dd[1])
                        if q[1] in (-1, N):
                            dd = (dd[0], -dd[1])
                        q = (q[0] + dd[0], q[1] + dd[1])
                    p = q
                    if p == (i, j) and dd == d:
                        break
                strands.append(verts)
    return strands


def draw_plait(cv, rect, horizontal, N=3, margin=5.0, edge=2.3):
    """A panel of plaitwork: white strands on black, each crossing alternately over and under."""
    x0, y0, x1, y1 = rect
    length = (x1 - x0) if horizontal else (y1 - y0)
    breadth = (y1 - y0) if horizontal else (x1 - x0)
    ub = (breadth - 2 * margin) / (N + 1)
    M = int(round((length - 2 * margin) / ub)) - 1
    if M % 2 == 0:
        M -= 1
    ul = (length - 2 * margin) / (M + 1)

    def xy(i, j):
        a, b = margin + (i + 1) * ul, margin + (j + 1) * ub
        return (x0 + a, y0 + b) if horizontal else (x0 + b, y0 + a)
    cv.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint(INK))
    rw = 0.78 * ub
    for verts in plait_strands(M, N):
        pts = [xy(*v) for v in verts]
        n = len(pts)
        mid = [((pts[k][0] + pts[(k + 1) % n][0]) / 2, (pts[k][1] + pts[(k + 1) % n][1]) / 2) for k in range(n)]
        p = skia.Path()
        p.moveTo(*mid[-1])
        for k in range(n):
            p.quadTo(*pts[k], *mid[k])
        p.close()
        cv.drawPath(p, paint(PAPER, stroke=rw))
        cv.drawPath(p, paint(INK, stroke=1.1))                    # double-contoured strand
    h = 0.47
    for i in range(M):
        for j in range(N):
            if (i + j) % 2 == 0:
                continue
            if i % 2 == 0:
                a, b = xy(i - h, j - h), xy(i + h, j + h)
            else:
                a, b = xy(i - h, j + h), xy(i + h, j - h)
            line(cv, *a, *b, rw + 2 * edge, INK, cap='butt')
            line(cv, *a, *b, rw, PAPER, cap='butt')
            line(cv, *a, *b, 1.1, INK, cap='butt')


_FRAME_IMG = None


def frame_image():
    global _FRAME_IMG
    if _FRAME_IMG is None:
        s = skia.Surface(W, H)
        c = s.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        b = BAND
        draw_plait(c, (FX0 + b, FY0, FX1 - b, FY0 + b), True)          # top
        draw_plait(c, (FX0 + b, FY1 - b, FX1 - b, FY1), True)          # bottom
        draw_plait(c, (FX0, FY0 + b, FX0 + b, FY1 - b), False)         # left
        draw_plait(c, (FX1 - b, FY0 + b, FX1, FY1 - b), False)         # right
        # double rules round the outside and the inside of the band
        c.drawRect(skia.Rect.MakeLTRB(FX0 - 7, FY0 - 7, FX1 + 7, FY1 + 7), paint(INK, stroke=2.2))
        c.drawRect(skia.Rect.MakeLTRB(FX0 + b + 7, FY0 + b + 7, FX1 - b - 7, FY1 - b - 7), paint(INK, stroke=1.6))
        _FRAME_IMG = s.makeImageSnapshot()
    return _FRAME_IMG


def frame_clip(k):
    """Region of the band revealed at progress k: a sweep that runs clockwise round the frame."""
    per = 2 * (FX1 - FX0) + 2 * (FY1 - FY0)
    d = k * per
    p = skia.Path()
    m = 12
    segs = [((FX0 - m, FY0 - m), (FX1 + m, FY0 - m), 'x', FY0 + BAND + m),
            ((FX1 + m, FY0 - m), (FX1 + m, FY1 + m), 'y', FX1 - BAND - m),
            ((FX1 + m, FY1 + m), (FX0 - m, FY1 + m), 'x', FY1 - BAND - m),
            ((FX0 - m, FY1 + m), (FX0 - m, FY0 - m), 'y', FX0 + BAND + m)]
    for (a, b, ax, inner) in segs:
        ln = abs(b[0] - a[0]) + abs(b[1] - a[1])
        f = clamp(d / ln)
        d -= ln
        if f <= 0:
            break
        if ax == 'x':
            xe = a[0] + (b[0] - a[0]) * f
            p.addRect(skia.Rect.MakeLTRB(min(a[0], xe), min(a[1], inner), max(a[0], xe), max(a[1], inner)))
        else:
            ye = a[1] + (b[1] - a[1]) * f
            p.addRect(skia.Rect.MakeLTRB(min(a[0], inner), min(a[1], ye), max(a[0], inner), max(a[1], ye)))
    return p


def triskele(cv, c, R, rot, w=3.4):
    """Three spirals winding out of a common centre (white on black)."""
    p = skia.Path()
    for k in range(3):
        th = rot + k * 2 * math.pi / 3
        ck = 0.47 * R * V(math.cos(th), math.sin(th))
        r0, phm = 0.47 * R, 2.25 * math.pi
        a0 = th + math.pi - phm
        pts = [c + ck + r0 * (ph / phm) * V(math.cos(a0 + ph), math.sin(a0 + ph))
               for ph in np.linspace(0.35, phm, 70)]
        p.addPath(poly_path(pts, closed=False))
        cv.drawCircle(*(c + ck), 2.6, paint(PAPER))
    cv.drawPath(p, paint(PAPER, stroke=w))


def draw_roundels(cv, t, k):
    corners = [(FX0 + BAND / 2, FY0 + BAND / 2), (FX1 - BAND / 2, FY0 + BAND / 2),
               (FX1 - BAND / 2, FY1 - BAND / 2), (FX0 + BAND / 2, FY1 - BAND / 2)]
    for i, c in enumerate(corners):
        s = eback(prog(k, i * 0.25, i * 0.25 + 0.18), 1.8)
        if s <= 0:
            continue
        cv.save()
        cv.translate(*c)
        cv.scale(s, s)
        R = 46
        cv.drawCircle(0, 0, R + 8, paint(PAPER))
        for q in range(28):                                         # ring of dots
            a = q * 2 * math.pi / 28
            cv.drawCircle((R + 13) * math.cos(a), (R + 13) * math.sin(a), 2.4, paint(INK))
        cv.drawCircle(0, 0, R, paint(INK))
        cv.drawCircle(0, 0, R - 6, paint(PAPER, stroke=2.2))
        triskele(cv, V(0, 0), R - 12, t * 0.6 * (1 if i % 2 == 0 else -1) + i)
        cv.restore()


# ---------------------------------------------------------------- the monk's brew (design coords: floor y=1262)
# The monk stands behind a big cauldron and stirs down into it with both hands; a cask of
# sciodar on the left, a sheaf of barley on the right.
S_SCENE = 1.1                       # design -> screen scale, about the floor
CX_DESIGN = 552.0                   # design x that lands at the centre of the picture
MONK_OFF = V(-180, -18)             # the figure is drawn centred on x=720 and shifted here
POT_X = 540.0
RIM_Y, RIM_RX, RIM_RY = 1000.0, 150.0, 25.0
LIQ_Y, LIQ_RX, LIQ_RY = 1008.0, 136.0, 20.0
STIR_W = 2 * math.pi / 2.2          # one turn of the paddle every 2.2 s


def pot_path():
    return blob([(390, RIM_Y), (372, 1040), (366, 1090), (386, 1146), (440, 1180), (540, 1194),
                 (640, 1180), (694, 1146), (714, 1090), (708, 1040), (690, RIM_Y), (540, RIM_Y - 8)])


POT = pot_path()


def draw_hearth(cv):
    for x0, x1, y0 in ((380, 452, 1232), (448, 522, 1230), (518, 594, 1233), (590, 662, 1229), (658, 712, 1232)):
        p = skia.Path()
        p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x0, y0, x1, 1262), 12, 12))
        inked(cv, p, PAPER, 2.8)
        for q in range(3):
            cv.drawCircle(x0 + 16 + q * 18, y0 + 15 + (q % 2) * 6, 1.8, paint(INK))


def draw_logs(cv):
    for (a, b) in (((470, 1228), (612, 1208)), ((466, 1208), (606, 1230))):
        inked(cv, limb([a, b], [17, 17]), PAPER, 2.6)
        cv.drawOval(skia.Rect.MakeLTRB(b[0] - 5, b[1] - 8.5, b[0] + 5, b[1] + 8.5), paint(INK, stroke=2))
        for k in (0.3, 0.6):
            q = V(*a) + (V(*b) - V(*a)) * k
            line(cv, q[0] - 6, q[1] - 2, q[0] + 6, q[1] + 1, 1.6, INK)


def draw_fire(cv, t):
    """Black tongues of fire with white hearts, each ending in a curl; a thin white edge lets
    them read where they lick up over the black pot."""
    for k, (x, h0, wid) in enumerate(((478, 64, 22), (506, 92, 27), (538, 108, 30), (570, 90, 26), (600, 62, 21))):
        fl = 0.85 + 0.15 * math.sin(t * 8.3 + k * 1.7) + 0.07 * math.sin(t * 14.9 + k * 2.9)
        h = h0 * fl
        sw = 7 * math.sin(t * 5.1 + k * 1.3)
        side = 1 if k % 2 else -1
        base = 1216
        spine = [(x, base), (x + sw * 0.4 - side * 4, base - h * 0.35), (x + sw - side * 2, base - h * 0.7),
                 (x + sw + side * 9, base - h * 0.95), (x + sw + side * 13, base - h * 0.8)]
        fl_p = limb(spine, [wid, wid * 0.72, wid * 0.42, 7, 4])
        cv.drawPath(fl_p, paint(PAPER, stroke=5))
        cv.drawPath(fl_p, paint(INK))
        heart = [(x, base - 4), (x + sw * 0.3, base - h * 0.3), (x + sw * 0.7 - side * 2, base - h * 0.55)]
        cv.drawPath(limb(heart, [wid * 0.36, wid * 0.24, 3]), paint(PAPER))


def draw_pot(cv, t):
    for a, b in (((444, 1160), (428, 1238)), ((636, 1160), (652, 1238))):     # legs
        cv.drawPath(limb([a, b], [18, 12]), paint(INK))
    cv.drawPath(POT, paint(INK))
    cv.save()                                                    # decorated band round the belly
    cv.clipPath(POT, skia.ClipOp.kIntersect, True)
    band = skia.Path()
    band.moveTo(350, 1058)
    band.quadTo(540, 1090, 730, 1058)
    band.lineTo(730, 1102)
    band.quadTo(540, 1134, 350, 1102)
    band.close()
    cv.drawPath(band, paint(PAPER))
    for k in range(-6, 7):
        x = 540 + k * 27
        yy = 1096 - 15 * (k / 7.2) ** 2
        sgn = 1 if k % 2 else -1
        sp = [V(x, yy) + (2 + ph * 1.55) * V(math.cos(ph * sgn), math.sin(ph * sgn))
              for ph in np.linspace(0, 2.4 * math.pi, 40)]
        cv.drawPath(poly_path(sp, closed=False), paint(INK, stroke=2.2))
    cv.restore()
    for cx in (376, 704):                                        # ring handles
        cv.drawCircle(cx, 1028, 16, paint(PAPER, stroke=7))
        cv.drawCircle(cx, 1028, 16, paint(INK, stroke=2.2))
    rim = skia.Rect.MakeLTRB(POT_X - RIM_RX, RIM_Y - RIM_RY, POT_X + RIM_RX, RIM_Y + RIM_RY)
    cv.drawOval(rim, paint(INK))
    cv.drawOval(rim, paint(PAPER, stroke=2.8))
    liq = skia.Rect.MakeLTRB(POT_X - LIQ_RX, LIQ_Y - LIQ_RY, POT_X + LIQ_RX, LIQ_Y + LIQ_RY)
    cv.drawOval(liq, paint(PAPER, stroke=1.6))


def pole_points(t):
    """The paddle pivots in his hands: its blade circles in the pot, its top circles the other way."""
    ph = STIR_W * t
    tip = V(POT_X + 64 * math.cos(ph), LIQ_Y + 80 + 12 * math.sin(ph))
    piv = V(560 - 9 * math.cos(ph), 930 + 3 * math.sin(ph))
    d = (piv - tip) / np.linalg.norm(piv - tip)
    g1, g2, top = piv + d * 28, piv - d * 28, piv + d * 92
    k = (LIQ_Y - tip[1]) / (piv - tip)[1]
    entry = tip + (piv - tip) * k
    return tip, entry, g2, g1, top


def draw_brew_surface(cv, t):
    tip, entry, g2, g1, top = pole_points(t)
    liq = skia.Rect.MakeLTRB(POT_X - LIQ_RX + 3, LIQ_Y - LIQ_RY + 2, POT_X + LIQ_RX - 3, LIQ_Y + LIQ_RY - 2)
    cv.save()
    cv.clipRRect(skia.RRect.MakeOval(liq), skia.ClipOp.kIntersect, True)
    ph = STIR_W * t
    for r in (0.3, 0.55, 0.8):                   # swirl dragged round by the paddle
        a0 = math.degrees(ph) * (1.2 - r * 0.5)
        rect = skia.Rect.MakeLTRB(POT_X - LIQ_RX * r, LIQ_Y - LIQ_RY * r, POT_X + LIQ_RX * r, LIQ_Y + LIQ_RY * r)
        cv.drawArc(rect, a0, 110, False, paint(PAPER, stroke=1.8))
        cv.drawArc(rect, a0 + 180, 70, False, paint(PAPER, stroke=1.8))
    rng = np.random.default_rng(5)
    for k in range(48):                          # bubbles swelling and popping
        t0 = k * 0.175 + rng.uniform(0, 0.15)
        bx = POT_X + rng.uniform(-0.82, 0.82) * LIQ_RX
        by = LIQ_Y + rng.uniform(-0.6, 0.6) * LIQ_RY
        age = (t - t0) % 8.4
        if age < 0.45:
            cv.drawCircle(bx, by, 2 + 6 * eout(age / 0.45), paint(PAPER, stroke=1.8))
        elif age < 0.62:
            q = (age - 0.45) / 0.17
            cv.drawCircle(bx, by, 8 + 6 * q, paint(PAPER, stroke=1.6 * (1 - q) + 0.2))
    for k in range(2):                           # ripples round the paddle
        q = ((t * 1.3) + k * 0.5) % 1.0
        rr = skia.Rect.MakeLTRB(entry[0] - 9 - 34 * q, entry[1] - 3 - 7 * q, entry[0] + 9 + 34 * q, entry[1] + 3 + 7 * q)
        cv.drawOval(rr, paint(PAPER, 1 - q, stroke=1.8))
    cv.restore()


def draw_pole(cv, t):
    tip, entry, g2, g1, top = pole_points(t)
    inked(cv, limb([entry, top], [13, 13]), PAPER, 2.6)
    d = (top - entry) / np.linalg.norm(top - entry)
    for k in (0.12, 0.55, 0.85):                 # wood grain
        a = entry + (top - entry) * k
        b = a + d * 18
        line(cv, a[0] + 1.5, a[1], b[0] + 1.5, b[1], 1.4, INK)


# ---- the monk: a frontal Insular figure, eyes turned to his brew
HEAD = V(720, 726)
HALO = V(720, 716)


def robe_path():
    return blob([(700, 800), (664, 820), (646, 870), (636, 960), (624, 1060), (612, 1160), (604, 1240),
                 (662, 1252), (720, 1254), (778, 1252), (836, 1240), (828, 1160), (816, 1060), (804, 960),
                 (794, 870), (776, 820), (740, 800)])


ROBE = robe_path()


def face_path():
    return blob([(720, 670), (746, 676), (762, 700), (764, 732), (756, 764), (738, 790), (720, 798),
                 (702, 790), (684, 764), (676, 732), (678, 700), (694, 676)])


FACE = face_path()


def hair_paths():
    """The Irish tonsure: crown shaved from ear to ear, long curled hair falling at the sides."""
    left = blob([(684, 704), (670, 724), (662, 760), (660, 800), (668, 828), (684, 826), (690, 790),
                 (688, 750), (692, 718)])
    right = blob([(1440 - x, y) for x, y in [(684, 704), (670, 724), (662, 760), (660, 800), (668, 828),
                                             (684, 826), (690, 790), (688, 750), (692, 718)]])
    return left, right


HAIR_L, HAIR_R = hair_paths()


def spiral_curl(cv, c, r, turns=1.1, sgn=1, w=1.7):
    ph = np.linspace(0, turns * 2 * math.pi, 28)
    pts = [V(*c) + (r * q / ph[-1] + 0.6) * V(math.cos(sgn * q), math.sin(sgn * q)) for q in ph]
    cv.drawPath(poly_path(pts, closed=False), paint(INK, stroke=w))


def draw_halo(cv):
    x, y = HALO
    cv.drawCircle(x, y, 98, paint(PAPER))
    cv.drawCircle(x, y, 98, paint(INK, stroke=4.2))
    cv.drawCircle(x, y, 80, paint(INK, stroke=1.8))
    for q in range(40):
        a = q * 2 * math.pi / 40
        cv.drawCircle(x + 89 * math.cos(a), y + 89 * math.sin(a), 3.0, paint(INK))


def draw_robe(cv):
    for sgn, x0 in ((-1, 690), (1, 750)):            # feet splayed outwards, Insular fashion
        shoe = blob([(x0 - sgn * 10, 1242), (x0 + sgn * 34, 1250), (x0 + sgn * 50, 1262),
                     (x0 - sgn * 4, 1263), (x0 - sgn * 14, 1256)])
        cv.drawPath(shoe, paint(INK))
    inked(cv, ROBE, PAPER, 3.4)
    cv.save()
    cv.clipPath(ROBE, skia.ClipOp.kIntersect, True)
    for sgn in (-1, 1):                              # long folds, mirrored
        for off in (36, 62):
            x = 720 + sgn * off
            stroke(cv, curve([(x, 900), (x + sgn * 6, 1040), (x + sgn * 12, 1170), (x + sgn * 16, 1244)]), 2.6)
    for k in range(3):                               # nested folds hanging from the shoulders
        stroke(cv, curve([(684 + k * 8, 868 + k * 4), (720, 902 + k * 16), (756 - k * 8, 868 + k * 4)]), 2.2)
    stroke(cv, curve([(560, 1192), (720, 1204), (880, 1192)]), 2.6)        # hem band
    stroke(cv, curve([(560, 1228), (720, 1240), (880, 1228)]), 2.6)
    zz, dd = [], []
    for k in range(17):
        x = 608 + k * 14
        yb = 1193 + 11 * (1 - ((x - 720) / 160) ** 2)
        zz.append((x, yb + (4 if k % 2 == 0 else 31)))
        if k < 16:
            dd.append((x + 7, yb + (25 if k % 2 == 0 else 10)))
    stroke(cv, poly_path(zz, closed=False), 2.2)
    for x, y in dd:
        cv.drawCircle(x, y, 1.9, paint(INK))
    cv.restore()
    belt = curve([(632, 990), (720, 1004), (808, 990)])          # rope belt
    cv.drawPath(belt, paint(INK, stroke=9))
    cv.drawPath(belt, paint(PAPER, stroke=4.5))
    for k in range(14):
        x = 638 + k * 13
        y = 990 + 14 * (1 - ((x - 720) / 92) ** 2) * 0.9
        line(cv, x - 3, y - 3, x + 3, y + 3, 1.6, INK)
    for sgn in (-1, 1):                                          # cords hanging from the knot
        cord = curve([(720 + sgn * 4, 1004), (720 + sgn * 10, 1060), (720 + sgn * 6, 1110), (720 + sgn * 12, 1146)])
        cv.drawPath(cord, paint(INK, stroke=8))
        cv.drawPath(cord, paint(PAPER, stroke=3.6))
        cv.drawPath(blob([(720 + sgn * 12, 1144), (720 + sgn * 4, 1166), (720 + sgn * 12, 1174), (720 + sgn * 21, 1166)]),
                    paint(INK))
    cv.drawCircle(720, 1004, 10, paint(PAPER))
    cv.drawCircle(720, 1004, 10, paint(INK, stroke=2.6))
    cowl = blob([(676, 806), (720, 836), (764, 806), (782, 828), (720, 878), (658, 828)])     # cowl
    inked(cv, cowl, PAPER, 3.0)
    stroke(cv, curve([(672, 826), (720, 858), (768, 826)]), 2.0)


def eye_dir(t):
    """Pupils: on the brew, a sly look out at us mid-way, then back to the brew."""
    keys = [(0, (-5, 2)), (4.4, (-5, 2)), (4.7, (0, -0.5)), (5.9, (0, -0.5)), (6.2, (-5, 2)), (99, (-5, 2))]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            k = ease(prog(t, t0, t1))
            return lerp(a[0], b[0], k), lerp(a[1], b[1], k)
    return keys[-1][1]


def blink(t):
    for tb in (2.6, 6.9):
        k = prog(t, tb, tb + 0.18)
        if 0 < k < 1:
            return math.sin(k * math.pi)
    return 0.0


def almond(cx, cy, w, h):
    p = skia.Path()
    p.moveTo(cx - w, cy + h * 0.15)
    p.cubicTo(cx - w * 0.5, cy - h * 1.25, cx + w * 0.5, cy - h * 1.25, cx + w, cy + h * 0.15)
    p.cubicTo(cx + w * 0.5, cy + h * 1.1, cx - w * 0.5, cy + h * 1.1, cx - w, cy + h * 0.15)
    p.close()
    return p


def draw_head(cv, t):
    inked(cv, FACE, PAPER, 3.2)
    for hp, sgn in ((HAIR_L, -1), (HAIR_R, 1)):
        inked(cv, hp, PAPER, 2.8)
        cv.save()
        cv.clipPath(hp, skia.ClipOp.kIntersect, True)
        for row in range(6):
            spiral_curl(cv, (720 + sgn * (44 + (row % 2) * 6), 716 + row * 20), 6.5, sgn=sgn)
        cv.restore()
    # curly beard to a point, with a moustache
    beard = blob([(690, 762), (700, 782), (720, 790), (740, 782), (750, 762), (758, 780), (748, 808),
                  (720, 832), (692, 808), (682, 780)])
    inked(cv, beard, PAPER, 2.8)
    for k, (cx, cy) in enumerate(((700, 794), (720, 806), (740, 794), (710, 818), (730, 818))):
        spiral_curl(cv, (cx, cy), 5.5, sgn=1 if k % 2 else -1, w=1.6)
    for sgn in (-1, 1):
        stroke(cv, curve([(720, 760), (720 + sgn * 12, 764), (720 + sgn * 24, 774), (720 + sgn * 26, 784)]), 2.4)
    stroke(cv, curve([(712, 772), (720, 774), (728, 772)]), 2.2)            # mouth
    # big almond eyes; the lids stay inside them when he blinks
    dx, dy = eye_dir(t)
    bl = blink(t)
    for cx in (703, 737):
        e = almond(cx, 720, 13, 7.5)
        cv.drawPath(e, paint(PAPER))
        cv.save()
        cv.clipPath(e, skia.ClipOp.kIntersect, True)
        cv.drawCircle(cx + dx, 720 + dy, 6.6, paint(INK))
        cv.drawCircle(cx + dx + 1.8, 720 + dy - 1.8, 1.4, paint(PAPER))
        if bl > 0:
            cv.drawRect(skia.Rect.MakeLTRB(cx - 15, 710, cx + 15, 710 + 20 * bl), paint(INK))
        cv.restore()
        cv.drawPath(e, paint(INK, stroke=2.2))
    # brows sweep in and run down as one long nose
    nose = curve([(688, 708), (700, 700), (714, 702), (719, 712), (719, 734), (717, 748), (710, 754), (716, 757)])
    stroke(cv, nose, 2.6)
    stroke(cv, curve([(752, 708), (740, 700), (726, 702), (721, 712)]), 2.6)
    stroke(cv, curve([(722, 750), (728, 755), (723, 757)]), 2.0)
    # the shaved crown: a light line where the hair begins, ear to ear
    stroke(cv, curve([(686, 704), (700, 682), (720, 676), (740, 682), (754, 704)]), 1.4, INK, 0.7)


def draw_arm(cv, s, el, hand, side):
    """Habit sleeve from shoulder to hand: the upper arm runs down the body's side, the wide
    sleeve opens towards the cuff and hangs in a fold under the forearm."""
    d = (hand - el) / np.linalg.norm(hand - el)
    nrm = V(-d[1], d[0])
    if nrm[1] < 0:
        nrm = -nrm                                    # nrm points down, towards the hanging fold
    cuff = hand - d * 11
    inked(cv, limb([s, el], [38, 40]), PAPER, 3.2)               # upper arm
    inked(cv, limb([el, cuff], [41, 50]), PAPER, 3.2)            # forearm, over it at the elbow
    line(cv, *(cuff + nrm * 24), *(cuff - nrm * 24), 2.6, INK)                    # cuff
    line(cv, *(cuff - d * 9 + nrm * 22.5), *(cuff - d * 9 - nrm * 22.5), 1.8, INK)


def draw_hand(cv, c, ang):
    cv.save()
    cv.translate(*c)
    cv.rotate(ang)
    fist = skia.Path()
    fist.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-12, -15, 12, 15), 10, 10))
    inked(cv, fist, PAPER, 2.8)
    for k in (-5.5, 0, 5.5):
        line(cv, k, -15, k, -5, 1.8, INK)
    cv.restore()


def draw_cask(cv):
    x0, x1, y0, y1 = 228, 336, 1084, 1262
    cx = (x0 + x1) / 2
    body = blob([(x0 + 10, y0), (x0 - 4, (y0 + y1) / 2), (x0 + 10, y1), (cx, y1 + 3), (x1 - 10, y1),
                 (x1 + 4, (y0 + y1) / 2), (x1 - 10, y0), (cx, y0 - 3)])
    inked(cv, body, PAPER, 3.2)
    cv.save()
    cv.clipPath(body, skia.ClipOp.kIntersect, True)
    for k in range(-2, 3):                                         # staves
        x = cx + k * 22
        stroke(cv, curve([(x - k * 2, y0), (x + k * 3, (y0 + y1) / 2), (x - k * 2, y1)]), 1.6)
    for y in (y0 + 20, y0 + 34, y1 - 34, y1 - 20):                 # hoops
        cv.drawRect(skia.Rect.MakeLTRB(x0 - 10, y - 4, x1 + 10, y + 4), paint(INK))
    lab = skia.Rect.MakeLTRB(cx - 55, 1148, cx + 55, 1198)
    cv.drawRect(lab, paint(PAPER))
    cv.drawRect(lab, paint(INK, stroke=2.4))
    cv.restore()
    draw_text(cv, 'sciodar', cx, 1183, F_CASK, INK, 1.0, 0.0, anchor='c')
    m = skia.Path()                                                # a wooden mether on top
    m.moveTo(cx - 20, y0 - 2)
    m.lineTo(cx - 24, y0 - 46)
    m.lineTo(cx + 24, y0 - 46)
    m.lineTo(cx + 20, y0 - 2)
    m.close()
    inked(cv, m, PAPER, 2.8)
    for sx in (-1, 1):
        h = skia.Path()
        h.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(cx + sx * 24 - 6, y0 - 40, cx + sx * 24 + 6, y0 - 18), 4, 4))
        inked(cv, h, PAPER, 2.4)
    line(cv, cx - 23, y0 - 34, cx + 23, y0 - 34, 1.6, INK)


SHEAF_X = 812.0


def draw_sheaf(cv, t):
    """A sheaf of barley, tied at the waist; the ears sway a little in the heat."""
    tie = V(SHEAF_X, 1150)
    sway = 2.5 * math.sin(t * 1.6)
    for k in range(-3, 4):
        foot = V(SHEAF_X + k * 7, 1262)
        head = V(SHEAF_X + k * 17 + sway * (1 + abs(k) * 0.2), 1010 + abs(k) * 12)
        stroke(cv, curve([foot, tie + V(k * 3, 0), head]), 2.4)
        # the ear: a column of grains in herringbone, with long awns
        d = head - (tie + V(k * 3, 0))
        d /= np.linalg.norm(d)
        nrm = V(-d[1], d[0])
        for j in range(5):
            c = head + d * (6 + j * 11)
            for sgn in (-1, 1):
                g = c + nrm * sgn * 5
                cv.save()
                cv.translate(*g)
                cv.rotate(math.degrees(math.atan2(d[1], d[0])) + sgn * 30)
                cv.drawOval(skia.Rect.MakeLTRB(-6, -3.2, 6, 3.2), paint(PAPER))
                cv.drawOval(skia.Rect.MakeLTRB(-6, -3.2, 6, 3.2), paint(INK, stroke=1.8))
                cv.restore()
                aw = g + (d * 1.0 + nrm * sgn * 0.5) * 26
                line(cv, g[0], g[1], aw[0], aw[1], 1.1, INK)
    band = skia.Path()
    band.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(SHEAF_X - 30, 1142, SHEAF_X + 30, 1160), 6, 6))
    inked(cv, band, PAPER, 2.4)
    for k in range(5):
        x = SHEAF_X - 22 + k * 11
        line(cv, x - 3, 1145, x + 3, 1157, 1.5, INK)


def shifted(p, off):
    q = skia.Path(p)
    q.transform(skia.Matrix.Translate(*off))
    return q


# ---- Insular dotting round the figures
_DOTS = None


def dots():
    global _DOTS
    if _DOTS is None:
        sil = skia.Path()
        for p in (ROBE, FACE, HAIR_L, HAIR_R):
            sil.addPath(shifted(p, MONK_OFF))
        sil.addPath(POT)
        for r in ((224, 1034, 340, 1262), (420, 1150, 660, 1262), (SHEAF_X - 78, 990, SHEAF_X + 82, 1262)):
            q = skia.Path()
            q.addRect(skia.Rect.MakeLTRB(*r))
            sil.addPath(q)
        halo = skia.Path()
        halo.addCircle(*(HALO + MONK_OFF), 98)
        sil.addPath(halo)
        b = skia.OpBuilder()
        b.add(sil, skia.PathOp.kUnion_PathOp)
        sil = b.resolve()
        off = skia.Path()
        paint(INK, stroke=26).getFillPath(sil, off)
        b = skia.OpBuilder()
        b.add(off, skia.PathOp.kUnion_PathOp)
        b.add(sil, skia.PathOp.kUnion_PathOp)
        grown = b.resolve()
        out = []
        pm = skia.PathMeasure(grown, False, 1)
        while True:
            ln = pm.getLength()
            n = int(ln // 11)
            for k in range(n):
                pos, _ = pm.getPosTan(k * ln / n)
                if pos.y() < 1250:                     # none along the ground
                    out.append((pos.x(), pos.y()))
            if not pm.nextContour():
                break
        _DOTS = out
    return _DOTS


# ---- steam: Insular spirals that unfurl as they rise and are rubbed out tail-first,
# rising either side of the monk's head
def draw_steam(cv, t):
    rng = np.random.default_rng(17)
    life = 3.0
    for k in range(46):
        t0 = 0.5 + k * 0.29 + rng.uniform(0, 0.1)
        side = -1 if k % 2 == 0 else 1
        x0 = POT_X + side * rng.uniform(80, 128)
        hand = side
        age = t - t0
        if age < 0 or age > life:
            continue
        u = age / life
        y = RIM_Y - 24 - 420 * eout(u, 1.6)
        x = x0 + 14 * math.sin(age * 2.2 + k) + side * 60 * eout(u, 1.5)
        R = 9 + 21 * eout(u, 2)
        ph = np.linspace(0, 1.7 * 2 * math.pi, 70)
        rot = hand * (age * 1.4 + k)
        pts = [V(x, y) + R * (q / ph[-1]) * V(math.cos(hand * q + rot), math.sin(hand * q + rot)) for q in ph]
        end = pts[-1]
        tail = [end + V(-side * 5, 14 + 10 * j) + V(4 * math.sin(j * 1.5 + age * 3), 0) for j in range(1, 5)]
        allp = np.array(pts + list(catmull([end] + tail, 6)[1:]))
        a_tail = eout(prog(age, 0.0, 0.5))                      # unfurls from the eye outwards
        a_rub = prog(age, life - 0.9, life)                     # rubbed out from the tail inwards
        m = len(allp)
        i1 = max(2, int(m * a_tail))
        i0 = int(m * (1 - a_rub)) if a_rub > 0 else m
        seg = allp[:min(i1, i0)]
        if len(seg) >= 2:
            cv.drawPath(poly_path(seg, closed=False), paint(INK, stroke=3.4))


def draw_floor(cv):
    line(cv, SX0, FLOOR, SX1, FLOOR, 2.6, INK, cap='butt')
    y0, y1 = FLOOR + 12, SY1 - 10                  # a band of alternating triangles below the ground
    line(cv, SX0 + 14, y0, SX1 - 14, y0, 1.8, INK, cap='butt')
    line(cv, SX0 + 14, y1, SX1 - 14, y1, 1.8, INK, cap='butt')
    k, x = 0, SX0 + 18
    while x + 24 < SX1 - 14:
        tri = skia.Path()
        if k % 2 == 0:
            tri.moveTo(x, y1 - 3)
            tri.lineTo(x + 12, y0 + 4)
            tri.lineTo(x + 24, y1 - 3)
        else:
            tri.moveTo(x, y0 + 4)
            tri.lineTo(x + 12, y1 - 3)
            tri.lineTo(x + 24, y0 + 4)
        tri.close()
        cv.drawPath(tri, paint(INK if k % 2 == 0 else PAPER))
        x += 12
        k += 1


S_LEFT, S_RIGHT = V(492, 832), V(588, 832)       # shoulders (design coords, after MONK_OFF)
E_LEFT, E_RIGHT = V(470, 936), V(626, 944)       # elbows, tucked in at his sides


ARCH_RO = (SX1 - SX0) / 2
ARCH_C = V((SX0 + SX1) / 2, SY0 + ARCH_RO + 6)
ARCH_W = 34.0


def window_path():
    """The picture's opening: a rectangle with a round arch on top (inside the arch band)."""
    p = skia.Path()
    ri = ARCH_RO - ARCH_W
    p.addCircle(*ARCH_C, ri)
    p.addRect(skia.Rect.MakeLTRB(ARCH_C[0] - ri, ARCH_C[1], ARCH_C[0] + ri, SY1))
    b = skia.OpBuilder()
    b.add(p, skia.PathOp.kUnion_PathOp)
    return b.resolve()


WINDOW = window_path()


def draw_arch(cv, t):
    x, y = ARCH_C
    ro, ri = ARCH_RO, ARCH_RO - ARCH_W
    # spandrels: black, each holding a turning triskele
    sp = skia.Path()
    sp.addRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, y))
    disc = skia.Path()
    disc.addCircle(x, y, ro)
    sp = skia.Op(sp, disc, skia.PathOp.kDifference_PathOp)
    cv.drawPath(sp, paint(INK))
    for sgn in (-1, 1):
        c = V(x + sgn * (ro - 52), SY0 + 50)
        cv.drawCircle(*c, 30, paint(PAPER, stroke=2.0))
        triskele(cv, c, 25, t * 0.5 * sgn, 2.8)
    # the arch band: white between two rules, a row of small spirals running round it
    band = skia.Path()
    band.addCircle(x, y, ro)
    inner = skia.Path()
    inner.addCircle(x, y, ri)
    band = skia.Op(band, inner, skia.PathOp.kDifference_PathOp)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, y + 1))
    cv.drawPath(band, paint(PAPER))
    cv.drawCircle(x, y, ro - 1.5, paint(INK, stroke=3))
    cv.drawCircle(x, y, ri, paint(INK, stroke=3))
    rm = (ro + ri) / 2
    n = 27
    for k in range(n + 1):
        a = math.pi + math.pi * k / n
        c = V(x + rm * math.cos(a), y + rm * math.sin(a))
        sgn = 1 if k % 2 else -1
        pts = [c + (1.5 + q * 1.5) * V(math.cos(sgn * q + a), math.sin(sgn * q + a)) for q in np.linspace(0, 2.3 * math.pi, 36)]
        cv.drawPath(poly_path(pts, closed=False), paint(INK, stroke=2.0))
    cv.restore()


def draw_scene(cv, t):
    draw_arch(cv, t)
    cv.save()
    cv.clipPath(WINDOW, skia.ClipOp.kIntersect, True)
    draw_floor(cv)
    cv.save()
    cv.translate((SX0 + SX1) / 2, FLOOR)
    cv.scale(S_SCENE, S_SCENE)
    cv.translate(-CX_DESIGN, -1262)
    for x, y in dots():
        cv.drawCircle(x, y, 2.4, paint(INK))
    cv.save()
    cv.translate(*MONK_OFF)
    draw_halo(cv)
    draw_robe(cv)
    draw_head(cv, t)
    cv.restore()
    draw_cask(cv)
    draw_sheaf(cv, t)
    draw_hearth(cv)
    draw_logs(cv)
    draw_pot(cv, t)
    draw_brew_surface(cv, t)
    draw_fire(cv, t)
    tip, entry, g2, g1, top = pole_points(t)
    ang = math.degrees(math.atan2(*(top - entry)[::-1]))
    m1, m2 = pole_points(0.0)[3], pole_points(0.0)[2]
    draw_arm(cv, S_LEFT, E_LEFT + (g2 - m2) * 0.35, g2, -1)       # lower grip
    draw_arm(cv, S_RIGHT, E_RIGHT + (g1 - m1) * 0.35, g1, 1)      # upper grip
    draw_pole(cv, t)
    draw_hand(cv, g2, ang)
    draw_hand(cv, g1, ang)
    draw_steam(cv, t)
    cv.restore()
    cv.restore()


# ---------------------------------------------------------------- frame
def draw_title(cv, t):
    for i, ln in enumerate(title_lines()):
        p = eout(prog(t, 0.05 + i * 0.09, 0.6 + i * 0.09), 4)
        y = 160 + i * TITLE_LH
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(0, y - 74, W, y + 22))
        draw_text(cv, ln, L, y + (1 - p) * 80, F_T, INK, 1.0, TR_T)
        cv.restore()


def draw(cv, t):
    draw_title(cv, t)
    a = eio(prog(t, *T_SCENE))
    if a > 0:                                   # the miniature opens out from its centre (no fade)
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1))
        if a < 1:
            iris = skia.Path()
            c = ((SX0 + SX1) / 2, (SY0 + SY1) / 2)
            iris.addCircle(*c, a * math.hypot(SX1 - SX0, SY1 - SY0) / 2)
            cv.clipPath(iris, skia.ClipOp.kIntersect, True)
        draw_scene(cv, t)
        cv.restore()
    k = eio(prog(t, *T_FRAME))
    if k > 0:
        cv.save()
        cv.clipPath(frame_clip(k), skia.ClipOp.kIntersect, True)
        cv.drawImage(frame_image(), 0, 0)
        cv.restore()
        draw_roundels(cv, t, k)


if __name__ == '__main__':
    print(render('medieval_brew', DUR, draw, fps=FPS_K))
