"""'However, underground brewers have vowed to resist this change' -- 8 s, 60 fps.

Opens close on a man in a balaclava, then pulls out to show him tipping a barrel marked SCUTTER
into a home-brewing vat. The subtitle ("Branded 'scutter extremists', ...") follows.

Run: python3 scutter_extremists.py      (STILLS=0.8,2.6,4.0,6.0 for preview frames)
"""
import os, sys, math
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

FPS_X = 60
DUR = 8.0
L = 84
TITLE = 'However, underground brewers have vowed to resist this change'
SUB_PRE, SUB_BOX, SUB_POST = ('Branded', '‘scutter extremists’',
                              ', these brewers have said they will fight till the end to keep their '
                              'original recipes.')

F_T = font('med', 66)
TR_T = -2.2
TITLE_LH = 76
F_S = font('med', 38)
TR_S = -1.0
SUB_LH = 52
F_LAB = font('med', 24)
F_STENCIL = font('bold', 36)

FLOOR = 1330
STAGE_TOP = 560                 # the camera window (title and subtitle sit above it)
ANCHOR = (540.0, 990.0)         # screen point the camera centre maps to
T_PULL = (1.6, 3.7)             # close-up on the balaclava -> wide shot
WIDE_S = 1.1
WIDE_C = (560.0, 1330 - 360 / 1.1)   # wide shot: floor lands at y=1350, scene centred

# ---------------------------------------------------------------- figure layout (world = screen at zoom 1)
HEAD = (716.0, 780.0)
HEAD_R = (40.0, 50.0)
B0 = np.array([585.0, 900.0])   # barrel centre (back end against his chest)
B_LEN, B_R = 190.0, 70.0
VAT_X, VAT_W, VAT_TOP = 452.0, 250.0, 1030.0


def outlined(cv, path, fill=PAPER, w=4.0):
    cv.drawPath(path, paint(fill))
    cv.drawPath(path, paint(INK, stroke=w))


def knock(cv, path, w=4.0):
    """Black silhouette piece with a thin white gap around it, so it reads over other black."""
    cv.drawPath(path, paint(PAPER, stroke=w * 2))
    cv.drawPath(path, paint(INK))


def catmull(pts, n=10, closed=False):
    P = np.asarray(pts, float)
    P = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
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


def limb(joints, widths):
    """Tapered limb through joint points with a width at each joint; one outline, round ends."""
    c = catmull(joints, 10)
    sidx = np.linspace(0, len(joints) - 1, len(c))
    w = np.interp(sidx, np.arange(len(joints)), widths) / 2
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    a, b = c + nrm * w[:, None], c - nrm * w[:, None]

    def cap(cen, r, start_v, sweep_sign):
        ang0 = math.atan2(start_v[1], start_v[0])
        return [cen + r * np.array([math.cos(ang0 + sweep_sign * k), math.sin(ang0 + sweep_sign * k)])
                for k in np.linspace(0, math.pi, 12)[1:-1]]
    pts = list(a)
    pts += cap(c[-1], w[-1], nrm[-1], -1)          # round the far end
    pts += list(b[::-1])
    pts += cap(c[0], w[0], -nrm[0], -1)            # and the near end
    return poly_path(np.array(pts))


# ---------------------------------------------------------------- barrel
def barrel_frame(t):
    ang = -30 + 2.2 * math.sin(t * 2.1)                     # gentle rocking while it glugs
    a = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])   # front -> back (up-right)
    n = np.array([-a[1], a[0]])                             # towards the barrel's underside
    if n[1] < 0:
        n = -n
    return ang, a, n


def barrel_pt(t, u, v):
    _, a, n = barrel_frame(t)
    return B0 + a * u + n * v


def draw_barrel(cv, t):
    ang, a, n = barrel_frame(t)
    cv.save()
    cv.translate(*B0)
    cv.rotate(ang)
    # local frame: u along the axis (front end at -B_LEN/2), v towards the underside
    us = np.linspace(-B_LEN / 2, B_LEN / 2, 30)
    bulge = B_R + 9 * (1 - (us / (B_LEN / 2)) ** 2)
    if n @ np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))]) < 0:
        pass
    shape = poly_path(np.vstack([np.stack([us, -bulge], 1), np.stack([us[::-1], bulge[::-1]], 1)]))
    outlined(cv, shape, PAPER, 4.5)
    # staves
    for k in (-0.5, 0.0, 0.5):
        cv.drawPath(poly_path(np.stack([us, k * bulge], 1), closed=False), paint(INK, .55, stroke=2))
    # hoops
    for u0 in (-78, -58, 58, 78):
        r = B_R + 9 * (1 - (u0 / (B_LEN / 2)) ** 2)
        cv.drawRect(skia.Rect.MakeLTRB(u0 - 5, -r, u0 + 5, r), paint(INK))
    # stencil label between the inner hoops
    tw = measure('SCUTTER', F_STENCIL, 1.5)
    tx = 0
    cv.drawRect(skia.Rect.MakeLTRB(tx - tw / 2 - 8, -22, tx + tw / 2 + 8, 22), paint(PAPER))
    draw_text(cv, 'SCUTTER', tx, 11, F_STENCIL, INK, 1.0, 1.5, anchor='c')
    # bung in the front end
    cv.drawRect(skia.Rect.MakeLTRB(-B_LEN / 2 - 7, 6, -B_LEN / 2 + 1, 26), paint(INK))
    cv.restore()


# ---------------------------------------------------------------- vat
def draw_vat(cv, t):
    l, r = VAT_X - VAT_W / 2, VAT_X + VAT_W / 2
    ry = 22
    body = skia.Path()
    body.moveTo(l, VAT_TOP)
    body.lineTo(l + 6, FLOOR - 14)
    body.arcTo(skia.Rect.MakeLTRB(l + 6, FLOOR - 14 - ry, r - 6, FLOOR - 14 + ry), 180, -180, False)
    body.lineTo(r, VAT_TOP)
    body.arcTo(skia.Rect.MakeLTRB(l, VAT_TOP - ry, r, VAT_TOP + ry), 0, 180, False)
    body.close()
    outlined(cv, body, PAPER, 4.5)
    # metal bands
    for y in (VAT_TOP + 62, FLOOR - 64):
        k = (y - VAT_TOP) / (FLOOR - 14 - VAT_TOP)
        ll, rr = l + 6 * k, r - 6 * k
        cv.drawArc(skia.Rect.MakeLTRB(ll, y - ry, rr, y + ry), 0, 180, False, paint(INK, stroke=3))
        cv.drawArc(skia.Rect.MakeLTRB(ll, y - ry + 9, rr, y + ry + 9), 0, 180, False, paint(INK, stroke=3))
    # thermometer dial
    cx, cy = VAT_X + 62, VAT_TOP + 150
    cv.drawCircle(cx, cy, 24, paint(PAPER))
    cv.drawCircle(cx, cy, 24, paint(INK, stroke=3.5))
    na = math.radians(-40 + 6 * math.sin(t * 3))
    line(cv, cx, cy, cx + 17 * math.cos(na), cy + 17 * math.sin(na), 3, INK)
    cv.drawCircle(cx, cy, 3.5, paint(INK))
    # tap near the bottom
    tap = skia.Path()
    tap.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l - 30, FLOOR - 96, l + 4, FLOOR - 80), 4, 4))
    outlined(cv, tap, PAPER, 3.5)
    tap2 = skia.Path()
    tap2.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l - 32, FLOOR - 82, l - 20, FLOOR - 64), 3, 3))
    outlined(cv, tap2, PAPER, 3.5)
    handle = skia.Path()
    handle.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l - 22, FLOOR - 118, l - 12, FLOOR - 94), 4, 4))
    outlined(cv, handle, PAPER, 3.5)
    # the open top: a dark surface with ripples where the stream lands
    top = skia.Rect.MakeLTRB(l + 8, VAT_TOP - ry + 5, r - 8, VAT_TOP + ry - 5)
    cv.drawOval(top, paint(INK))
    cv.drawOval(skia.Rect.MakeLTRB(l, VAT_TOP - ry, r, VAT_TOP + ry), paint(INK, stroke=4.5))
    lx, ly = landing(t)
    cv.save()
    cv.clipRRect(skia.RRect.MakeOval(top))
    for k in range(3):
        ph = (t * 1.6 + k / 3) % 1.0
        rx = 10 + 70 * ph
        cv.drawOval(skia.Rect.MakeLTRB(lx - rx, ly - rx * 0.2, lx + rx, ly + rx * 0.2),
                    paint(PAPER, (1 - ph) * 0.9, stroke=2.5))
    cv.restore()


# ---------------------------------------------------------------- pour
G_POUR = 1800.0


def pour_start(t):
    return barrel_pt(t, -B_LEN / 2 - 4, 16)


def landing(t):
    p0 = pour_start(t)
    _, a, _ = barrel_frame(t)
    v0 = -a * 125
    s = np.linspace(0, 0.6, 200)
    ys = p0[1] + v0[1] * s + 0.5 * G_POUR * s * s
    k = np.argmax(ys >= VAT_TOP)
    return p0[0] + v0[0] * s[k], VAT_TOP


def draw_pour(cv, t):
    p0 = pour_start(t)
    _, a, _ = barrel_frame(t)
    v0 = -a * 125
    lx, ly = landing(t)
    s_end = None
    pts, ws = [], []
    for s in np.linspace(0, 0.6, 120):
        x = p0[0] + v0[0] * s
        y = p0[1] + v0[1] * s + 0.5 * G_POUR * s * s
        if y > ly + 2:
            break
        wob = 1.8 * math.sin(s * 60 - t * 26)
        pts.append((x + wob, y))
        ws.append(max(9.0, 17 - 30 * s))
    if len(pts) < 2:
        return
    P = np.array(pts)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    w = np.array(ws)[:, None] / 2
    cv.drawPath(poly_path(np.vstack([P + nrm * w, (P - nrm * w)[::-1]])), paint(INK))
    # splash droplets
    rng = np.random.default_rng(int(t * 7))
    for i in range(6):
        ph = (t * 2.3 + i / 6) % 1.0
        ang = math.radians(-150 + 120 * ((i * 0.37) % 1.0))
        sp = 70 + 50 * ((i * 0.61) % 1.0)
        x = lx + math.cos(ang) * sp * ph
        y = ly + math.sin(ang) * sp * ph + 260 * ph * ph
        if y < ly + 2:
            cv.drawCircle(x, y, 3.2 * (1 - ph) + 1.2, paint(INK))


def draw_bubbles(cv, t):
    for i in range(7):
        ph = (t * 0.55 + i / 7) % 1.0
        x = VAT_X - 80 + (i * 37) % 150 + 6 * math.sin(t * 3 + i)
        y = VAT_TOP - 10 - 120 * ph
        r = 4 + 5 * ph
        cv.drawCircle(x, y, r, paint(INK, (1 - ph), stroke=2.5))


# ---------------------------------------------------------------- the man
def eye_look(t):
    """Pupil offset in head units: suspicious glances in the close-up, then down at the vat."""
    keys = [(0.0, (0, 0)), (0.45, (0, 0)), (0.6, (-5, 0)), (0.95, (-5, 0)), (1.1, (5, 0)),
            (1.45, (5, 0)), (1.65, (0, 0)), (2.2, (-4, 3)), (99, (-4, 3))]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            k = ease(prog(t, t0, t1))
            return lerp(a[0], b[0], k), lerp(a[1], b[1], k)
    return 0, 0


def blink(t):
    for tb in (0.3, 2.9, 5.6):
        k = prog(t, tb, tb + 0.16)
        if 0 < k < 1:
            return math.sin(k * math.pi)
    return 0.0


def draw_head(cv, t):
    hx, hy = HEAD
    rx, ry = HEAD_R
    head = blob([(hx - rx * .95, hy - ry * .25), (hx - rx * .7, hy - ry * .85), (hx, hy - ry),
                 (hx + rx * .8, hy - ry * .75), (hx + rx, hy), (hx + rx * .8, hy + ry * .7),
                 (hx + rx * .1, hy + ry * 1.02), (hx - rx * .7, hy + ry * .85), (hx - rx * 1.02, hy + ry * .3)])
    knock(cv, head, 3)
    # knitted ribbing (seen properly in the close-up)
    cv.save()
    cv.clipPath(head)
    for k in range(-5, 6):
        x = hx + k * 8.5
        p = skia.Path()
        p.moveTo(x - 4, hy - ry - 4)
        p.quadTo(x + 2 - k * 1.2, hy, x - 4, hy + ry + 4)
        cv.drawPath(p, paint('#3A3A3A', stroke=1.4))
    cv.restore()
    # eye slot (face is turned a little to our left)
    ex, ey = hx - 10, hy - 10
    slot = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(ex - 30, ey - 8.5, ex + 26, ey + 8.5), 8.5, 8.5)
    cv.drawRRect(slot, paint(PAPER))
    cv.save()
    cv.clipRRect(slot)
    dx, dy = eye_look(t)
    bl = blink(t)
    for cx in (ex - 15, ex + 11):
        sc = skia.Rect.MakeLTRB(cx - 9, ey - 6, cx + 9, ey + 6)
        cv.drawOval(sc, paint(PAPER))
        cv.drawOval(sc, paint(INK, stroke=1.4))
        cv.drawCircle(cx + dx * 0.8, ey + dy * 0.6, 4.2, paint(INK))
        cv.drawCircle(cx + dx * 0.8 + 1.4, ey + dy * 0.6 - 1.4, 1.1, paint(PAPER))
        if bl > 0:                                  # eyelid comes down, confined to the eye itself
            cv.save()
            cv.clipRRect(skia.RRect.MakeOval(sc), skia.ClipOp.kIntersect, True)
            edge = ey - 6 + 12.5 * bl               # lid's lower edge, bowed down like a real lid
            lid = skia.Path()
            lid.moveTo(cx - 10, ey - 7)
            lid.lineTo(cx + 10, ey - 7)
            lid.lineTo(cx + 10, edge - 1.5)
            lid.quadTo(cx, edge + 2.5 * (1 - bl) + 1.5, cx - 10, edge - 1.5)
            lid.close()
            cv.drawPath(lid, paint(INK))
            cv.restore()
            cv.drawOval(sc, paint(INK, stroke=1.4))
    # brows pulled down: the slot's upper edge dips towards the middle
    brow = skia.Path()
    brow.moveTo(ex - 32, ey - 10)
    brow.lineTo(ex - 6, ey - 4.5)
    brow.lineTo(ex + 28, ey - 10)
    brow.lineTo(ex + 28, ey - 14)
    brow.lineTo(ex - 32, ey - 14)
    brow.close()
    cv.drawPath(brow, paint(INK))
    cv.restore()
    cv.drawRRect(slot, paint(INK, stroke=1.6))
    # mouth hole, mouth set in a grim line
    mx, my = hx - 14, hy + 25
    mo = skia.Rect.MakeLTRB(mx - 14, my - 7, mx + 14, my + 7)
    cv.drawOval(mo, paint(PAPER))
    cv.drawOval(mo, paint(INK, stroke=1.6))
    line(cv, mx - 8, my + 1, mx + 8, my, 2.2, INK)


def union(paths):
    ob = skia.OpBuilder()
    for q in paths:
        ob.add(q, skia.PathOp.kUnion_PathOp)
    return ob.resolve()


L_SH = (662.0, 892.0)           # shoulder on the viewer's left: arm reaches up behind the barrel
R_SH, R_EL = (784.0, 896.0), (796.0, 992.0)   # shoulder on the right: outlined arm under the barrel
SHOE_HEELS = (782.0, 676.0)     # back foot, front foot


def shoe_path(hx):
    """Side view of an ordinary lace-up shoe pointing left; hx = back of the heel."""
    F = FLOOR
    p = skia.Path()
    p.moveTo(hx - 6, F - 40)                               # back of the collar
    p.cubicTo(hx + 2, F - 34, hx + 3, F - 14, hx + 1, F - 4)  # heel counter
    p.quadTo(hx, F, hx - 6, F)
    p.lineTo(hx - 86, F)                                   # sole
    p.cubicTo(hx - 96, F, hx - 98, F - 8, hx - 95, F - 13)    # toe
    p.cubicTo(hx - 91, F - 21, hx - 78, F - 24, hx - 62, F - 27)  # toe cap up to the vamp
    p.cubicTo(hx - 46, F - 30, hx - 32, F - 40, hx - 26, F - 44)  # laces / tongue
    p.lineTo(hx - 6, F - 40)
    p.close()
    return p


def draw_man(cv, t):
    """Body as ONE black silhouette (no joints drawn): legs, boots, torso, neck, upper arms."""
    parts = []
    for joints, widths in (([(735, 1052), (748, 1192), (760, 1302)], [62, 48, 40]),
                           ([(678, 1052), (664, 1192), (650, 1302)], [62, 48, 40])):
        parts.append(limb(joints, widths))
    for hx in SHOE_HEELS:
        parts.append(shoe_path(hx))
    parts.append(blob([(694, 846), (662, 858), (642, 884), (636, 950), (646, 1040), (652, 1074),
                       (706, 1088), (764, 1072), (776, 1040), (794, 950), (798, 884), (776, 858),
                       (740, 846)]))
    neck = skia.Path()
    neck.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(694, 806, 742, 856), 12, 12))
    parts.append(neck)
    body = union(parts)
    cv.drawPath(body, paint(PAPER, stroke=6))
    cv.drawPath(body, paint(INK))
    # white lines: the jumper's hem, the shoes' soles and laces
    line(cv, 660, 1044, 772, 1044, 3, PAPER)
    for hx in SHOE_HEELS:                          # sole, heel block and laces
        sole = skia.Path()
        sole.moveTo(hx - 84, FLOOR - 8)
        sole.lineTo(hx - 30, FLOOR - 8)
        sole.lineTo(hx - 28, FLOOR - 1)
        cv.drawPath(sole, paint(PAPER, stroke=2.6))
        line(cv, hx - 26, FLOOR - 10, hx + 2, FLOOR - 10, 2.6, PAPER)
        for k in range(3):
            x0 = hx - 46 + k * 9
            line(cv, x0 - 4, FLOOR - 27 - k * 3.5, x0 + 4, FLOOR - 31 - k * 3.5, 2.2, PAPER)
    draw_head(cv, t)


def bulge_r(u):
    return B_R + 9 * (1 - (u / (B_LEN / 2)) ** 2)


TOP_U = 30.0                    # where the top hand comes over the barrel's upper edge


def knock_all(cv, paths, w=3.0):
    """Like knock() for several overlapping pieces, without a path union: every white rim first,
    then every black fill, so the rims survive only on the outside of the combined shape."""
    for p in paths:
        cv.drawPath(p, paint(PAPER, stroke=w * 2))
    for p in paths:
        cv.drawPath(p, paint(INK))


def draw_top_arm(cv, t):
    """Left-shoulder arm, drawn BEFORE the barrel: it reaches up behind it, so none of it shows
    over the barrel (only the hand, drawn later, comes over the top edge)."""
    r0 = bulge_r(TOP_U + 12)
    wrist = barrel_pt(t, TOP_U + 12, -r0 + 18)
    el = barrel_pt(t, TOP_U + 42, -12)
    cv.drawPath(limb([L_SH, tuple(el), tuple(wrist)], [44, 38, 32]), paint(INK))


# fingers of the top hand, front end of the barrel -> back: (offset along the barrel, length onto the face)
TOP_FINGERS = ((-18, 21), (-6, 26), (6, 24), (18, 18))


def draw_top_hand(cv, t):
    """Gloved hand hooked over the barrel's top edge: knuckles above the rim, four fingers draped
    down onto the face. Drawn in the barrel's own frame so it rocks with it."""
    ang, a, n = barrel_frame(t)
    cv.save()
    cv.translate(*B0)
    cv.rotate(ang)
    r0 = bulge_r(TOP_U)
    U, V = TOP_U, -r0                                    # rim point under the middle of the hand
    knuckles = blob([(U + 29, V + 3), (U + 25, V - 12), (U + 10, V - 19), (U - 10, V - 19),
                     (U - 25, V - 12), (U - 29, V + 3)])
    fingers = [limb([(U + du, V - 10), (U + du - 1.5, V + ln - 6.25)], [12.5, 12.5])
               for du, ln in TOP_FINGERS]
    knock_all(cv, [knuckles] + fingers, 3.0)
    for (du0, l0), (du1, l1) in zip(TOP_FINGERS, TOP_FINGERS[1:]):   # gaps between the fingers
        um = U + (du0 + du1) / 2 - 1
        line(cv, um, V + 2, um - 0.6, V + min(l0, l1) - 6, 2.2, PAPER)
    cv.restore()


def draw_under_arm(cv, t):
    """Right-shoulder arm, shoulder to glove, crossing in front of the body to cradle the barrel
    from below: one shape with a white outline all round."""
    h = barrel_pt(t, 38, B_R + 10)
    knock_all(cv, [limb([R_SH, R_EL, tuple(h)], [48, 41, 33]), glove(h, t)], 3.0)


def glove(c, t):
    """Gloved hand cupping the barrel from below, fingers curled up round its side."""
    ang, a, n = barrel_frame(t)
    pts = [c + n * 12 - a * 24, c - n * 2 - a * 30, c - n * 16 - a * 22, c - n * 20 - a * 6,
           c - n * 12 + a * 14, c + n * 2 + a * 22, c + n * 14 + a * 14]
    return blob([tuple(q) for q in pts])


# ---------------------------------------------------------------- camera
def camera(t):
    k = eio(prog(t, *T_PULL))
    push = 0.08 * ease(prog(t, 0.0, T_PULL[0]))     # slow push-in during the close-up
    s0, s1 = 3.3 + push, WIDE_S
    s = math.exp(lerp(math.log(s0), math.log(s1), k))
    c0 = np.array([HEAD[0] - 8, HEAD[1] + 6])
    c1 = np.array(WIDE_C)
    # move the centre so the zoom feels like a pull-back rather than a slide
    w = (1 / s - 1 / s0) / (1 / s1 - 1 / s0) if k > 0 else 0.0
    c = c0 + (c1 - c0) * w
    return s, c


# ---------------------------------------------------------------- text
def title_lines():
    return wrap(TITLE, F_T, W - 2 * L, TR_T)


def draw_title(cv, t):
    base = 160
    for i, ln in enumerate(title_lines()):
        p = eout(prog(t, 0.05 + i * 0.09, 0.6 + i * 0.09), 4)
        y = base + i * TITLE_LH
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(0, y - 74, W, y + 22))
        draw_text(cv, ln, L, y + (1 - p) * 80, F_T, INK, 1.0, TR_T)
        cv.restore()


def sub_layout():
    """Words of the subtitle with the boxed phrase kept together: [(line, [(kind, text, x)])]."""
    toks = [('w', SUB_PRE), ('box', SUB_BOX), ('w', ',')] + [('w', w) for w in SUB_POST.lstrip(',').split(' ') if w]
    sp = measure(' ', F_S) + TR_S
    lines, cur, x = [], [], 0.0
    pad = 12
    for kind, s in toks:
        w = measure(s, F_S, TR_S) + (2 * pad if kind == 'box' else 0)
        glue = kind == 'w' and s == ','
        if cur and not glue and x + sp + w > W - 2 * L:
            lines.append(cur)
            cur, x = [], 0.0
        if cur and not glue:
            x += sp
        cur.append((kind, s, x + (3 if glue else 0)))
        x += w
    lines.append(cur)
    return lines, pad


def draw_subtitle(cv, t, y0):
    lines, pad = sub_layout()
    for i, ln in enumerate(lines):
        p = eout(prog(t, 4.15 + i * 0.1, 4.75 + i * 0.1), 3)
        if p <= 0:
            continue
        y = y0 + i * SUB_LH + (1 - p) * 26
        for kind, s, x in ln:
            if kind == 'box':
                rv = prog(t, 4.35, 4.8)
                box_word(cv, s, L + x, y, F_S, reveal=rv, text_a=prog(t, 4.55, 4.9), padx=pad,
                         track=TR_S)
            else:
                draw_text(cv, s, L + x, y, F_S, INK, p, TR_S)


def draw_labels(cv, t, s, c):
    def scr(pt):
        return ((pt[0] - c[0]) * s + ANCHOR[0], (pt[1] - c[1]) * s + ANCHOR[1])
    p = prog(t, 3.75, 4.3)
    if p <= 0:
        return
    # the brewer
    a = scr((790, 930))
    leader(cv, [a, (a[0] + 70, a[1] - 70), (a[0] + 96, a[1] - 70)], eio(p))
    draw_text(cv, 'Underground', a[0] + 104, a[1] - 78, F_LAB, INK, prog(t, 4.0, 4.4), -0.6)
    draw_text(cv, 'brewer', a[0] + 104, a[1] - 50, F_LAB, INK, prog(t, 4.0, 4.4), -0.6)
    # the vat
    b = scr((VAT_X - VAT_W / 2 + 4, VAT_TOP + 200))
    leader(cv, [b, (b[0] - 60, b[1] - 60), (b[0] - 86, b[1] - 60)], eio(p))
    draw_text(cv, 'Home', b[0] - 94, b[1] - 68, F_LAB, INK, prog(t, 4.0, 4.4), -0.6, anchor='r')
    draw_text(cv, 'brewing vat', b[0] - 94, b[1] - 40, F_LAB, INK, prog(t, 4.0, 4.4), -0.6, anchor='r')


# ---------------------------------------------------------------- frame
def draw_world(cv, t):
    hw = (W / 2 - L)
    line(cv, W / 2 - hw - 400, FLOOR, W / 2 + hw + 400, FLOOR, 2.2, INK, cap='butt')
    draw_vat(cv, t)
    draw_bubbles(cv, t)
    draw_man(cv, t)
    draw_top_arm(cv, t)             # behind the barrel
    draw_pour(cv, t)
    draw_barrel(cv, t)
    draw_top_hand(cv, t)
    draw_under_arm(cv, t)


def draw(cv, t):
    draw_title(cv, t)
    nt = len(title_lines())
    draw_subtitle(cv, t, 160 + nt * TITLE_LH + 22)
    s, c = camera(t)
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, STAGE_TOP, W, H))
    cv.translate(*ANCHOR)
    cv.scale(s, s)
    cv.translate(-c[0], -c[1])
    draw_world(cv, t)
    cv.restore()
    draw_labels(cv, t, s, c)


if __name__ == '__main__':
    print(render('scutter_extremists', DUR, draw, fps=FPS_X))
