"""Slide - "Revolut requests are a means for people to impose the costs of friendship on their disadvantaged peers."
Two friends play catch on a beach; every catch moves a euro from the catcher into his friend's money bag and drains
his colour and joy. Then "Let's reject them, and enjoy fuller lives." - the bag bursts and colour returns."""
import random
from mono import *
from ireland_chart import wrap

DUR = 8.6
FLOOR = 1262
RD = 80                                   # head radius
TX, CX = 318, 790                         # thrower (left) / catcher (right)
BAG = (TX - 186, FLOOR - 52)
BALL_R = 31

TITLE1 = wrap(L([("Revolut requests are a means for people to ", INK), ("impose the costs of friendship", OR),
                 (" on their disadvantaged peers.", INK)],
                [("Avec les demandes Lydia, on ", INK), ("fait payer le coût de l’amitié", OR),
                 (" à ses proches les plus modestes.", INK)]), font('bold', 52), 910)
TITLE2 = wrap(L([("Let's reject them, and ", INK), ("enjoy fuller lives.", OR)],
                [("Refusons-les, et ", INK), ("vivons plus pleinement.", OR)]), font('bold', 60), 910)
T_TEXT = 4.0
T_SHAKE, T_BURST = 4.35, 4.8
# The French narration of the first title runs ~6.3 s, so in French the game of catch is played slower (lazier lobs)
# and the title change, burst and joy follow at normal speed. Beat time drives the story; the sky and sea keep
# real time.
STRETCH, PH1 = L(1.0, 1.65), 4.05
SHIFT = PH1 * (STRETCH - 1)
DUR += SHIFT


def beat(t):
    return t / STRETCH if t < PH1 * STRETCH else t - SHIFT

THROWER = dict(skin=SKIN_MED, hair='#5A3A26', style='short', top=(38, 158, 156), pants=(40, 62, 112), shoes=(232, 190, 158))
# long straight blonde hair (centre parting, past the shoulders) and a goatee; style='long' keeps the back hair
# behind the torso and hides the ears, 'cut' swaps in the hair shapes drawn below
CATCHER = dict(skin=SKIN_TAN, hair=(240, 208, 128), style='long', cut='straight', goatee=(206, 158, 70),
               brow=(170, 124, 60), top=(246, 196, 70), pants=(204, 76, 66), shoes=(200, 148, 108))

CATCH_T = [.85, 2.1, 3.35]                # the three catches, all within 3.5 s
FLIGHTS = [  # (start, end, kind)
    (.38, .85, 'throw'), (1.2, 1.45, 'return'), (1.63, 2.1, 'throw'), (2.45, 2.7, 'return'), (2.88, 3.35, 'throw')]


# ---------------------------------------------------------------- helpers
def sat_paint(s, b=1.0):
    lr, lg, lb = .299, .587, .114
    m = [((1 - s) * lr + s) * b, (1 - s) * lg * b, (1 - s) * lb * b, 0, 0,
         (1 - s) * lr * b, ((1 - s) * lg + s) * b, (1 - s) * lb * b, 0, 0,
         (1 - s) * lr * b, (1 - s) * lg * b, ((1 - s) * lb + s) * b, 0, 0,
         0, 0, 0, 1, 0]
    p = skia.Paint()
    p.setColorFilter(skia.ColorFilters.Matrix(m))
    return p


def nlerp(a, b, k):
    if isinstance(a, (int, float)):
        return a + (b - a) * k
    return tuple(nlerp(x, y, k) for x, y in zip(a, b))


def keyed(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t <= t1:
            return nlerp(p0, p1, ease(prog(t, t0, t1)))
    return keys[-1][1]


def apathy(t):
    return sum(ease(prog(t, tc, tc + .45)) for tc in CATCH_T) / 3


def joy(t):
    return eout(prog(t, T_BURST, T_BURST + .9))


# ---------------------------------------------------------------- poses (r units, relative to (x, floor))
# thrower's right arm: (elbow, hand)
HOLD, WIND, REL = ((1.0, -2.25), (1.3, -2.8)), ((1.0, -3.25), (.5, -3.95)), ((1.2, -3.2), (1.55, -3.55))
FOL, CATCHR, IDLE = ((1.05, -2.3), (1.4, -2.05)), ((1.1, -2.6), (1.45, -3.0)), ((.95, -1.95), (1.0, -1.35))
JOY_R, JOY_L = ((1.05, -3.35), (1.35, -4.25)), ((-1.05, -3.35), (-1.35, -4.25))
T_LEFT_IDLE = ((-.85, -2.0), (-.95, -1.35))
THROW_KEYS = [(0, HOLD), (.15, HOLD), (.3, WIND), (.38, REL), (.6, FOL), (1.2, FOL), (1.45, CATCHR), (1.53, WIND),
              (1.63, REL), (1.85, FOL), (2.45, FOL), (2.7, CATCHR), (2.78, WIND), (2.88, REL), (3.1, FOL), (3.8, IDLE),
              (T_BURST, IDLE), (T_BURST + .35, JOY_R)]
# catcher: (left arm, right arm, ball offset)
# both hands meet the ball in front of his chest (no arm crossing the body)
READY = (((-1.0, -2.1), (-1.18, -2.62)), ((1.0, -2.1), (.95, -2.62)), (-.4, -2.7))
CATCH = (((-1.0, -2.05), (-.84, -2.5)), ((.95, -2.0), (.06, -2.5)), (-.39, -2.58))
HOLDC = (((-.98, -1.95), (-.8, -2.3)), ((.92, -1.9), (.04, -2.3)), (-.38, -2.38))
TOSS_LOW = (((-.95, -1.95), (-.82, -1.85)), ((.9, -1.95), (.02, -1.85)), (-.4, -1.92))
TOSS_UP = (((-1.05, -2.2), (-1.18, -2.6)), ((.75, -2.05), (-.34, -2.62)), (-.76, -2.7))
LIMP = (((-.85, -2.0), (-.95, -1.3)), ((.85, -2.0), (.95, -1.3)), (-.38, -2.38))
JOYC = (JOY_L, JOY_R, (-.38, -2.38))
CATCH_KEYS = [(0, READY), (.6, READY), (.85, CATCH), (.97, HOLDC), (1.1, TOSS_LOW), (1.2, TOSS_UP), (1.45, READY),
              (1.85, READY), (2.1, CATCH), (2.22, HOLDC), (2.35, TOSS_LOW), (2.45, TOSS_UP), (2.7, READY), (3.1, READY),
              (3.35, CATCH), (3.5, HOLDC), (3.85, HOLDC), (4.1, LIMP), (T_BURST, LIMP), (T_BURST + .35, JOYC)]


def hop(t, phase=0):
    return -abs(math.sin((t - T_BURST) * 7 + phase)) * 24 * joy(t) if t > T_BURST else 0


def U_at(x, yf, p):
    return x + p[0] * RD, yf + p[1] * RD


# ---------------------------------------------------------------- ball
def beach_ball(cv, x, y, spin=0.0, r=BALL_R):
    cv.drawOval(R(x - r * .9, FLOOR - 6, x + r * .9, FLOOR + 8), paint(INK, 0))
    cv.save()
    cv.clipPath(cp(x, y, r), skia.ClipOp.kIntersect, True)
    cols = [(228, 62, 62), (250, 250, 248), (48, 118, 214), (250, 250, 248), (248, 200, 54), (250, 250, 248)]
    for i, c in enumerate(cols):
        p = skia.Path()
        p.moveTo(x, y)
        p.arcTo(R(x - r, y - r, x + r, y + r), math.degrees(spin) + i * 60, 60, False)
        p.close()
        cv.drawPath(p, paint(c))
    cv.drawCircle(x - r * .3, y - r * .35, r * .5, paint('#ffffff', 60))
    cv.drawCircle(x + r * .25, y + r * .3, r * .9, paint((0, 0, 0), 22))
    cv.restore()
    cv.drawCircle(x, y, r * .18, paint((250, 250, 248)))
    cv.drawCircle(x, y, r, paint((60, 58, 62), 90, stroke=1.5))


def thrower_ball_pos(t):
    el, hd = keyed(THROW_KEYS, t)
    hx, hy = U_at(TX, FLOOR, hd)
    return hx + 4, hy - .42 * RD


def catcher_ball_pos(t):
    _, _, b = keyed(CATCH_KEYS, t)
    return U_at(CX, FLOOR, b)


def ball_state(t):
    """(x, y, spin) of the beach ball."""
    for (t0, t1, kind) in FLIGHTS:
        if t0 <= t < t1:
            k = (t - t0) / (t1 - t0)
            if kind == 'throw':
                a, b, peak = thrower_ball_pos(t0), catcher_ball_pos(t1), 690
            else:
                a, b, peak = catcher_ball_pos(t0), thrower_ball_pos(t1), 880
            x = lerp(a[0], b[0], k)
            base = lerp(a[1], b[1], k)
            hgt = min(a[1], b[1]) - peak
            y = base - 4 * hgt * k * (1 - k)
            return x, y, (k * 6.0 if kind == 'throw' else -k * 3.0)
    held_by_thrower = t < .38 or 1.45 <= t < 1.63 or 2.7 <= t < 2.88
    if held_by_thrower:
        x, y = thrower_ball_pos(t)
        return x, y, 0
    if t < 3.9:
        x, y = catcher_ball_pos(t)
        return x, y, 0
    # dropped without interest: falls and dribbles to a stop
    x0, y0 = catcher_ball_pos(3.9)
    gy = FLOOR - BALL_R + 4
    if t < T_BURST + .25:
        tt = t - 3.9
        fall = math.sqrt(2 * (gy - y0) / 2600)
        if tt < fall:
            return x0 - 30 * tt, y0 + 1300 * tt * tt, -tt
        tt -= fall
        b = 60 * math.exp(-tt * 5) * abs(math.sin(tt * 10))
        return x0 - 30 * fall - 20 * min(tt, .8), gy - b, -(fall + tt * .4)
    # joy: the ball springs up and bounces between them
    xr = x0 - 30 * math.sqrt(2 * (gy - y0) / 2600) - 16
    tt = t - (T_BURST + .25)
    x = lerp(xr, (TX + CX) / 2 + 10, eout(min(1, tt / 1.2)))
    y = gy - abs(math.sin(tt * 4.2)) * 190 * (.75 + .25 * math.exp(-tt))
    return x, y, -tt * 5


# ---------------------------------------------------------------- characters
def _curtain(x, y, r, s):
    """One side of a centre-parted head of long straight hair (s=-1 left, +1 right)."""
    q = skia.Path()
    q.moveTo(x + s * .03 * r, y - 1.07 * r)
    q.cubicTo(x + s * .72 * r, y - 1.13 * r, x + s * 1.13 * r, y - .74 * r, x + s * 1.15 * r, y - .08 * r)
    q.cubicTo(x + s * 1.17 * r, y + .55 * r, x + s * 1.19 * r, y + 1.2 * r, x + s * 1.16 * r, y + 1.86 * r)
    q.lineTo(x + s * 1.03 * r, y + 1.8 * r)               # straight-cut ends, slightly uneven
    q.lineTo(x + s * .95 * r, y + 1.88 * r)
    q.lineTo(x + s * .84 * r, y + 1.74 * r)
    q.cubicTo(x + s * .86 * r, y + 1.0 * r, x + s * .88 * r, y + .32 * r, x + s * .81 * r, y - .2 * r)
    q.cubicTo(x + s * .72 * r, y - .56 * r, x + s * .38 * r, y - .76 * r, x + s * .03 * r, y - .9 * r)
    q.close()
    return q


def _straight_back(cv, x, y, r, sp):
    hc = sp['hair']
    p = skia.Path()
    p.moveTo(x - 1.1 * r, y)
    p.arcTo(R(x - 1.1 * r, y - 1.12 * r, x + 1.1 * r, y + 1.08 * r), 180, 180, False)
    p.cubicTo(x + 1.16 * r, y + .7 * r, x + 1.2 * r, y + 1.2 * r, x + 1.14 * r, y + 1.72 * r)
    p.lineTo(x - 1.14 * r, y + 1.72 * r)
    p.cubicTo(x - 1.2 * r, y + 1.3 * r, x - 1.16 * r, y + .7 * r, x - 1.1 * r, y)
    p.close()
    shaded(cv, p, dark(hc, .14), dark(hc, .3), dx=-.1 * r, dy=0)


def _straight_front(cv, x, y, r, sp):
    hc = sp['hair']
    for s in (-1, 1):
        q = _curtain(x, y, r, s)
        shaded(cv, q, hc, dark(hc, .2), dx=-.07 * r * s, dy=-.05 * r, hi=(light(hc, .35), 90))
        # a few strand lines running down the hair
        cv.save()
        cv.clipPath(q, skia.ClipOp.kIntersect, True)
        for k, f in enumerate((.3, .55, .8)):
            ln = skia.Path()
            ln.moveTo(x + s * (.12 + .5 * f) * r, y - (1.0 - .1 * f) * r)
            ln.cubicTo(x + s * (.6 + .4 * f) * r, y - .8 * r, x + s * (.86 + .25 * f) * r, y - .2 * r,
                       x + s * (.88 + .22 * f) * r, y + (1.2 + .2 * k) * r)
            cv.drawPath(ln, paint(dark(hc, .24), 150, stroke=.035 * r))
        cv.restore()
    # parting
    cv.drawPath(poly([(x, y - 1.07 * r), (x + .02 * r, y - .9 * r)], False), paint(dark(hc, .3), stroke=.04 * r))


def _goatee(cv, x, y, r, c):
    """Slim moustache joined to a small pointed chin tuft (a classic goatee); the mouth is drawn on top."""
    g = skia.Path()
    g.moveTo(x - .22 * r, y + .47 * r)
    g.cubicTo(x - .24 * r, y + .32 * r, x - .1 * r, y + .24 * r, x, y + .28 * r)
    g.cubicTo(x + .1 * r, y + .24 * r, x + .24 * r, y + .32 * r, x + .22 * r, y + .47 * r)
    g.cubicTo(x + .22 * r, y + .64 * r, x + .12 * r, y + .82 * r, x, y + .94 * r)
    g.cubicTo(x - .12 * r, y + .82 * r, x - .22 * r, y + .64 * r, x - .22 * r, y + .47 * r)
    g.close()
    hole = skia.Path()                                   # bare skin round the mouth
    hole.addOval(R(x - .17 * r, y + .385 * r, x + .17 * r, y + .64 * r))
    g = skia.Op(g, hole, skia.PathOp.kDifference_PathOp)
    shaded(cv, g, c, dark(c, .18), dx=-.02 * r, dy=-.02 * r)


_kz_back, _kz_front = kz._back_hair, kz._front_hair


def _back_hair(cv, x, y, r, sp):
    (_straight_back if sp.get('cut') == 'straight' else _kz_back)(cv, x, y, r, sp)


def _front_hair(cv, x, y, r, sp):
    (_straight_front if sp.get('cut') == 'straight' else _kz_front)(cv, x, y, r, sp)
    if sp.get('goatee'):
        _goatee(cv, x, y, r, sp['goatee'])


kz._back_hair, kz._front_hair = _back_hair, _front_hair


def tee_arm(cv, x, yf, sp, s, el, hd, lift=0.0):
    sh = U_at(x, yf, (s * .6, -2.7 + lift))
    e, h_ = U_at(x, yf, el), U_at(x, yf, hd)
    kz._arm(cv, [sh, e, h_], sp['skin'], .27 * RD)
    kz._arm(cv, [sh, lerp2(sh, e, .55)], sp['top'], .42 * RD)
    hand(cv, h_[0], h_[1], .18 * RD, sp['skin'])


def beach_person(cv, x, yf, sp, face, arms, tilt=0.0, lift=0.0):
    r = RD
    for s in (-1, 1):
        shaded(cv, rrp(*U_at(x, yf, (s * .32 - .14, -1.0)), *U_at(x, yf, (s * .32 + .14, -.14)), .1 * r), sp['skin'],
               dx=-.05 * r, dy=0)
        shaded(cv, rrp(*U_at(x, yf, (s * .34 - .25, -1.4)), *U_at(x, yf, (s * .34 + .25, -.76)), .12 * r), sp['pants'],
               dx=-.06 * r, dy=0)
        foot = op(*U_at(x, yf, (s * .36 - .24 + s * .06, -.2)), *U_at(x, yf, (s * .36 + .24 + s * .06, .03)))
        shaded(cv, foot, sp['skin'], dx=-.05 * r, dy=-.05 * r)
        cv.drawPath(poly([U_at(x, yf, (s * .36 - .2 + s * .06, -.06)), U_at(x, yf, (s * .36 + .2 + s * .06, -.06))], False),
                    paint((70, 66, 64), stroke=.07 * r))
    person(cv, x, yf, r, sp, dict(legs=None, face=face, tilt=tilt, lift=lift))
    for s, (el, hd) in zip((-1, 1), arms):
        tee_arm(cv, x, yf, sp, s, el, hd, lift)


def thrower(cv, t):
    ap, jy = apathy(t), joy(t)
    yf = FLOOR + hop(t)
    if jy > .3:
        f = dict(eyes='happy', mouth=1, mopen=.7, blush=.9, look=(1, 0))
    else:
        f = dict(eyes='open', mouth=.75 - .35 * ap, look=(1, -.2), blush=.55 - .3 * ap,
                 brows=((-2, .04), (-2, .04)), blink=blink_at(t, [1.9, 5.2]))
    right = keyed(THROW_KEYS, t)
    left = nlerp(T_LEFT_IDLE, JOY_L, jy) if t > T_BURST else T_LEFT_IDLE
    beach_person(cv, TX, yf, THROWER, f, [left, right])


def catcher(cv, t):
    ap, jy = apathy(t), joy(t)
    yf = FLOOR + hop(t, 1.2)
    a = ap * (1 - jy)
    if jy > .3:
        f = dict(eyes='happy', mouth=1, mopen=.75, blush=.9, look=(-1, 0))
    else:
        f = dict(eyes='open', mouth=.85 - 1.0 * a, blink=.5 * a + blink_at(t, [1.3]) * (1 - a), look=(-1, .6 * a),
                 brows=((-2 + 6 * a, .04 - .06 * a), (-2 + 6 * a, .04 - .06 * a)), blush=.55 * (1 - a))
    L, Rr, _ = keyed(CATCH_KEYS, t)
    beach_person(cv, CX, yf, CATCHER, f, [L, Rr], tilt=-5 * a, lift=-.12 * a)


def blink_at(t, times, dur=.16):
    for tb in times:
        if tb <= t < tb + dur:
            return math.sin(math.pi * (t - tb) / dur)
    return 0


# ---------------------------------------------------------------- scene
def beach_bg(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, 930), paint(shader=lin(0, tp, 0, 930, [(116, 190, 236), (204, 232, 248)])))
    glow(cv, 880, 530, 200, (255, 236, 170), 150, mid=1)
    cv.drawCircle(880, 530, 52, paint((255, 222, 110)))
    for i, (cx, cy, s, v) in enumerate([(240, 520, 1.0, 7), (620, 470, .8, 5), (470, 640, .6, 9)]):
        x = (cx + t * v) % 1160 - 40
        p = skia.Path()
        for dx, dy, rr_ in [(-50, 8, 30), (-12, -12, 42), (34, 4, 34), (68, 14, 24)]:
            p.addCircle(x + dx * s, cy + dy * s, rr_ * s)
        p.addRRect(skia.RRect.MakeRectXY(R(x - 76 * s, cy + 4 * s, x + 90 * s, cy + 38 * s), 17 * s, 17 * s))
        cv.drawPath(skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp), paint('#ffffff', 220))
    # sea
    cv.drawRect(R(l, 900, rr, 1040), paint(shader=lin(0, 900, 0, 1040, [(40, 132, 186), (84, 180, 210)])))
    for k in range(4):
        y = 920 + k * 30
        p = skia.Path()
        p.moveTo(l, y)
        for xx in range(int(l), int(rr) + 60, 60):
            p.quadTo(xx + 30 + 10 * math.sin(t * 1.5 + k), y + (5 if k % 2 else -5), xx + 60, y)
        cv.drawPath(p, paint('#ffffff', 70 - k * 10, stroke=2.5))
    # sailboat on the horizon
    bx = 120 + t * 6
    cv.drawPath(poly([(bx - 22, 912), (bx + 22, 912), (bx + 15, 922), (bx - 15, 922)]), paint((60, 58, 66)))
    cv.drawPath(poly([(bx, 870), (bx, 910), (bx + 22, 910)]), paint('#ffffff'))
    cv.drawPath(poly([(bx - 2, 878), (bx - 2, 910), (bx - 18, 910)]), paint((236, 120, 80)))
    # sand + foam
    sand = skia.Path()
    sand.moveTo(l, 1040)
    for xx in range(int(l), int(rr) + 40, 40):
        sand.quadTo(xx + 20, 1036 + 6 * math.sin(xx * .05 + t * 1.6), xx + 40, 1040)
    sand.lineTo(rr, b)
    sand.lineTo(l, b)
    sand.close()
    cv.drawPath(sand, paint('#ffffff', 200, stroke=14))
    cv.drawPath(sand, paint(shader=lin(0, 1040, 0, b, [(244, 220, 170), (232, 200, 146)])))
    rnd = random.Random(3)
    for _ in range(90):
        x, y = rnd.uniform(l, rr), rnd.uniform(1060, b)
        cv.drawCircle(x, y, rnd.uniform(1.2, 2.6), paint((206, 172, 120), 150))
    # parasol and towel on the right
    px_ = 975
    cv.drawLine(px_, 1270, px_ - 40, 1030, paint((120, 100, 90), stroke=7))
    canopy = skia.Path()
    canopy.moveTo(px_ - 190, 1060)
    canopy.quadTo(px_ - 60, 900, px_ + 110, 1000)
    canopy.close()
    cv.save()
    cv.clipPath(canopy, skia.ClipOp.kIntersect, True)
    for i in range(7):
        c = (236, 98, 70) if i % 2 == 0 else (252, 248, 240)
        cv.drawPath(poly([(px_ - 40, 960), (px_ - 240 + i * 60, 1100), (px_ - 180 + i * 60, 1100)]), paint(c))
    cv.restore()
    cv.drawPath(canopy, paint((160, 70, 50), 120, stroke=2))
    # character shadows
    for x in (TX, CX):
        cv.drawOval(R(x - 105, FLOOR - 12, x + 105, FLOOR + 14), paint((150, 110, 60), 70, blur=6))


# ---------------------------------------------------------------- money
COIN_ROW = [(CX + (k - 1) * 56, FLOOR - 5.4 * RD) for k in range(3)]


def coins_transfer(cv, t):
    """The catcher's three euros: one leaves him with every catch and lands in his friend's bag."""
    arrived = 0
    for k in range(3):
        idx = 2 - k                                     # take from the right
        sx, sy = COIN_ROW[idx]
        tc = CATCH_T[k]
        pop_ = eback(prog(t, 0, .4 + idx * .08))
        lift = prog(t, tc + .08, tc + .22)
        fly = prog(t, tc + .22, tc + .85)
        if fly >= 1:
            arrived += 1
            continue
        if lift <= 0:
            bob = math.sin(t * 3 + idx) * 4
            coin(cv, sx, sy + bob, pop_, 255, r=24)
            continue
        if fly <= 0:
            coin(cv, sx, sy - 22 * eout(lift), 1 + .15 * math.sin(math.pi * lift), 255, r=24)
            continue
        e = ease(fly)
        ex, ey = BAG[0], BAG[1] - 70
        cxp, cyp = (sx + ex) / 2, 520
        x = (1 - e) ** 2 * sx + 2 * (1 - e) * e * cxp + e * e * ex
        y = (1 - e) ** 2 * (sy - 22) + 2 * (1 - e) * e * cyp + e * e * ey
        coin(cv, x, y, 1 - .3 * e, 255, r=24)
    return arrived


def money_bag(cv, t, arrived):
    x, y = BAG
    if t >= T_BURST:
        # torn, empty sack left on the sand
        k = eout(prog(t, T_BURST, T_BURST + .3))
        p = skia.Path()
        p.moveTo(x - 60, y + 60)
        p.cubicTo(x - 76, y + 30, x - 60, y + 6, x - 44, y + 4)
        for i, (dx, dy) in enumerate([(-30, -18), (-16, 2), (-2, -22), (14, 0), (28, -16), (44, 4)]):
            p.lineTo(x + dx, y + dy * (1 - .5 * k) + 8)
        p.cubicTo(x + 62, y + 8, x + 74, y + 34, x + 60, y + 60)
        p.close()
        shaded(cv, p, (214, 186, 140), (186, 156, 110), dx=-6, dy=-4)
        return
    grow = 1 + .13 * arrived
    bump = 0
    for k in range(3):
        bump += .1 * math.sin(math.pi * prog(t, CATCH_T[k] + .85, CATCH_T[k] + 1.1))
    shake = prog(t, T_SHAKE, T_BURST)
    swell = 1 + .14 * shake
    rot = math.sin(t * 46) * 7 * shake
    s = (grow + bump) * swell * .9
    cv.save()
    cv.translate(x, y + 60)
    cv.rotate(rot)
    cv.scale(s, s)
    body = skia.Path()
    body.moveTo(-20, -112)
    body.cubicTo(-70, -90, -78, -20, -50, -2)
    body.cubicTo(-20, 12, 20, 12, 50, -2)
    body.cubicTo(78, -20, 70, -90, 20, -112)
    body.close()
    shaded(cv, body, (214, 186, 140), (186, 156, 110), dx=-8, dy=-6)
    neck = poly([(-24, -112), (24, -112), (34, -134), (-34, -134)])
    shaded(cv, neck, (202, 172, 126), (176, 146, 100), dx=-4, dy=0)
    cv.drawRRect(skia.RRect.MakeRectXY(R(-28, -118, 28, -108), 5, 5), paint((120, 86, 54)))
    coin(cv, 0, -48, 1, 255, r=30)
    if shake > .3:                                   # seams straining
        for dx in (-30, 0, 30):
            cv.drawLine(dx, -90, dx + 6 * math.sin(t * 60), -60, paint((150, 120, 80), int(200 * shake), stroke=3))
    cv.restore()


BURST = []
_rb = random.Random(5)
for _i in range(30):
    a = math.radians(_rb.uniform(-165, -15))
    sp = _rb.uniform(650, 1250)
    BURST.append(dict(vx=math.cos(a) * sp, vy=math.sin(a) * sp, gy=FLOOR + _rb.uniform(-30, 110),
                      spin=_rb.uniform(5, 14)))


def burst(cv, t):
    if t < T_BURST:
        return
    tt = t - T_BURST
    x0, y0 = BAG[0], BAG[1] - 40
    ring = prog(tt, 0, .5)
    if ring < 1:
        cv.drawCircle(x0, y0, 30 + 220 * eout(ring), paint(OR, int(200 * (1 - ring)), stroke=6))
        glow(cv, x0, y0, 260, (255, 230, 170), int(160 * (1 - ring)), mid=1)
    G = 2200
    for c in BURST:
        # time to land on its own resting line
        A, B, C = .5 * G, c['vy'], y0 - c['gy']
        tl = (-B + math.sqrt(B * B - 4 * A * C)) / (2 * A)
        if tt < tl:
            x = x0 + c['vx'] * tt
            y = y0 + c['vy'] * tt + .5 * G * tt * tt
            spin = tt * c['spin']
        else:
            x = x0 + c['vx'] * tl + c['vx'] * .08 * (1 - math.exp(-(tt - tl) * 6))
            y = c['gy']
            spin = tl * c['spin']
        if not (CARD[0] - 40 < x < CARD[2] + 40):
            continue
        coin_small(cv, x, y, 22, spin)


def coin_small(cv, x, y, r, spin):
    """Same orange € coin as everywhere else; it wobbles rather than flipping so the € always shows."""
    cv.save()
    cv.rotate(28 * math.sin(spin), x, y)
    coin(cv, x, y, 1, 255, r=r)
    cv.restore()


# ---------------------------------------------------------------- frame
def titles(cv, t):
    out_ = prog(t, T_TEXT - .15, T_TEXT + .2)
    if out_ < 1:
        cv.saveLayerAlpha(None, int(255 * (1 - out_)))
        header_lines(cv, t, TITLE1, y0=124, size=52, gap=68)
        cv.restore()
    if t > T_TEXT + .25:
        header_lines(cv, t - (T_TEXT + .25), TITLE2, y0=150, size=60, gap=80, t0=0)


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    tr, t = t, beat(t)
    titles(cv, t)
    ap, jy = apathy(t), joy(t)
    s_bg = lerp(1 - .55 * ap, 1.06, jy)
    s_t = lerp(1 - .35 * ap, 1.08, jy)
    s_c = lerp(1 - .9 * ap, 1.1, jy)
    b_c = lerp(1 - .1 * ap, 1.0, jy)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    cv.saveLayer(None, sat_paint(s_bg, lerp(1 - .06 * ap, 1, jy)))
    beach_bg(cv, tr)
    cv.restore()
    arrived = sum(1 for tc in CATCH_T if t >= tc + .85)
    money_bag(cv, t, arrived)
    cv.saveLayer(None, sat_paint(s_t))
    thrower(cv, t)
    cv.restore()
    cv.saveLayer(None, sat_paint(s_c, b_c))
    catcher(cv, t)
    cv.restore()
    bx, by, spin = ball_state(t)
    cv.saveLayer(None, sat_paint(s_bg))
    beach_ball(cv, bx, by, spin)
    cv.restore()
    coins_transfer(cv, t)
    burst(cv, t)
    cv.restore()


if __name__ == '__main__':
    run('beach_friendship', DUR, draw)
    if not os.environ.get('STILLS'):
        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        draw(surf.getCanvas(), 3.75 * STRETCH, 0)
        surf.makeImageSnapshot().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), out_name('beach_friendship') + '.png'),
                                      skia.kPNG)
