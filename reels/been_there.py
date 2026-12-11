"""Slide 1 - "We've all been there." Restaurant tap-to-pay, then next-morning notification."""
from mono import *

DUR = 8.0
T_WIPE = 3.3          # circle wipe start (the wipe takes .75 s)
T_SCALE = 6.0 / T_WIPE  # restaurant beats are authored on a 6 s timeline and played faster

# Bedroom beats are authored on their own timeline ("beat time"); this maps seconds since the wipe began to beat
# time, so the request lands just after the wipe, he sits up fast, and the slide ends at DUR.
BED_KEYS = [(0.0, 0.0),
            (0.8, 1.4),     # phone lights up  (wipe done at .75)
            (0.9, 1.65),    # notification drops in
            (1.15, 2.2),    # ...fully in; he has woken
            (1.2, 2.6),     # starts to sit up
            (1.6, 3.45),    # sat up (0.4 s)
            (1.95, 3.95),   # grabs the phone
            (2.4, 4.55),    # phone up to read
            (2.5, 4.65),    # shock
            (3.3, 5.9),     # hand to head
            (DUR - T_WIPE, 7.3)]


def bed_t(t):
    x = t - T_WIPE
    if x <= BED_KEYS[0][0]:
        return BED_KEYS[0][1]
    for (x0, y0), (x1, y1) in zip(BED_KEYS, BED_KEYS[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return BED_KEYS[-1][1]

ANNA = bw(dict(skin=SKIN_LIGHT, hair='#3A2620', style='long', top=(150, 46, 66)))
TOMAS = bw(dict(skin=SKIN_MED, hair='#6B4A32', style='short', beard=True, beardc='#6B4A32', top=(98, 146, 102)))
AMARA = bw(dict(skin=SKIN_DEEP, hair='#1C1412', style='curly', top=(122, 100, 176)))
PAYER = bw(dict(skin=SKIN_TAN, hair='#221A16', style='short', top=(46, 72, 132), glasses=True))
PAYER_PJ = bw(dict(PAYER, top=(172, 172, 172), glasses=False))
WAITER = bw(dict(skin=(238, 204, 176), hair='#2E2420', style='buzz', top=(34, 34, 38)))

R1 = 76            # head radius, restaurant
TABLE_BACK, TABLE_FRONT = 1222, 1292
YF1 = TABLE_BACK + 1.6 * R1   # seated reference so the torso tucks behind the table
WYF = 1312         # waiter reference (standing, legs hidden)
XS = (165, 355, 545, 735)


# ---------------------------------------------------------------- restaurant
def restaurant_bg(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(236, 231, 225), (222, 215, 207)])))
    # arched window with a night city
    wx0, wx1, wy0, wy1 = 108, 318, 470, 840
    arch = skia.Path()
    arch.moveTo(wx0, wy1)
    arch.lineTo(wx0, wy0 + 105)
    arch.arcTo(R(wx0, wy0, wx1, wy0 + 210), 180, 180, False)
    arch.lineTo(wx1, wy1)
    arch.close()
    drop_shadow(cv, arch, 6, 10, 30)
    shaded(cv, arch, (138, 94, 62), (112, 74, 48), dx=-5, dy=-5)
    inner = skia.Path()
    inner.moveTo(wx0 + 16, wy1 - 16)
    inner.lineTo(wx0 + 16, wy0 + 105)
    inner.arcTo(R(wx0 + 16, wy0 + 16, wx1 - 16, wy0 + 194), 180, 180, False)
    inner.lineTo(wx1 - 16, wy1 - 16)
    inner.close()
    cv.save()
    cv.clipPath(inner, skia.ClipOp.kIntersect, True)
    cv.drawRect(R(wx0, wy0, wx1, wy1), paint(shader=lin(0, wy0, 0, wy1, [(22, 30, 66), (52, 62, 112), (98, 90, 138)], [0, .6, 1])))
    for i, (sx, sy) in enumerate([(150, 560), (210, 520), (270, 590), (240, 640), (170, 650), (290, 540)]):
        tw = .6 + .4 * math.sin(t * 2.2 + i * 1.7)
        cv.drawCircle(sx, sy, 2.2, paint('#ffffff', int(200 * tw)))
    glow(cv, 262, 600, 60, (255, 236, 170), 50, mid=1)
    moon = skia.Op(cp(262, 600, 24), cp(274, 592, 21), skia.PathOp.kDifference_PathOp)
    cv.drawPath(moon, paint((252, 236, 178)))
    # skyline
    for bx, bw, bh in [(124, 40, 120), (160, 34, 170), (190, 46, 95), (232, 30, 150), (258, 52, 110)]:
        cv.drawRect(R(bx, wy1 - bh, bx + bw, wy1), paint((26, 28, 52)))
        for k in range(int(bh / 24)):
            for j in range(int(bw / 14)):
                if (k * 7 + j * 3 + bx) % 5 == 0:
                    cv.drawRect(R(bx + 5 + j * 13, wy1 - bh + 10 + k * 24, bx + 11 + j * 13, wy1 - bh + 18 + k * 24),
                                paint((255, 206, 112), 230))
    cv.restore()
    cv.drawRect(R(wx0 + 8, (wy0 + wy1) / 2 + 40, wx1 - 8, (wy0 + wy1) / 2 + 48), paint((126, 85, 56)))
    cv.drawRect(R((wx0 + wx1) / 2 - 4, wy0 + 10, (wx0 + wx1) / 2 + 4, wy1), paint((126, 85, 56)))
    cv.drawRect(R(wx0 - 10, wy1 - 6, wx1 + 10, wy1 + 10), paint((150, 104, 70)))      # sill
    # framed print
    shaded(cv, rrp(560, 520, 690, 690, 6), (250, 248, 245), (226, 221, 215), dx=-5, dy=-5)
    cv.drawRect(R(578, 538, 672, 672), paint((214, 208, 200)))
    cv.drawCircle(640, 580, 16, paint((250, 248, 245)))
    cv.drawPath(poly([(578, 672), (612, 610), (636, 640), (652, 620), (672, 652), (672, 672)]), paint((128, 122, 116)))
    # pendant lamps
    for lx in (420, 800):
        sw = math.sin(t * 1.3 + lx) * 1.5
        cv.drawLine(lx, tp, lx + sw, 560, paint((50, 48, 50), stroke=3))
        glow(cv, lx + sw, 640, 260, (255, 236, 205), 95, mid=1)
        sh = skia.Path()
        sh.moveTo(lx + sw - 62, 615)
        sh.cubicTo(lx + sw - 60, 560, lx + sw + 60, 560, lx + sw + 62, 615)
        sh.close()
        shaded(cv, sh, (36, 35, 38), (20, 20, 22), dx=-6, dy=-3)
        cv.drawOval(R(lx + sw - 26, 606, lx + sw + 26, 626), paint((255, 247, 230)))


def chair_back(cv, x):
    shaded(cv, rrp(x - 1.05 * R1, YF1 - 3.05 * R1, x + 1.05 * R1, TABLE_BACK + 30, .5 * R1), (110, 102, 96), (88, 81, 76),
           dx=-6, dy=-6)


def wine_glass(cv, x, y, fill=.55, tilt=0):
    """Glass standing on (x, y)."""
    cv.save()
    cv.rotate(tilt, x, y)
    cv.drawOval(R(x - 16, y - 5, x + 16, y + 4), paint((250, 250, 250), 230))
    cv.drawLine(x, y, x, y - 34, paint((236, 236, 236), stroke=4))
    bowl = skia.Path()
    bowl.moveTo(x - 20, y - 86)
    bowl.cubicTo(x - 22, y - 46, x + 22, y - 46, x + 20, y - 86)
    bowl.close()
    cv.save()
    cv.clipPath(bowl, skia.ClipOp.kIntersect, True)
    cv.drawRect(R(x - 30, y - 86 + 40 * (1 - fill), x + 30, y - 30), paint((84, 70, 74)))
    cv.restore()
    cv.drawPath(bowl, paint((255, 255, 255), 70))
    cv.drawPath(bowl, paint((205, 205, 205), stroke=2.5))
    cv.drawLine(x - 12, y - 80, x - 13, y - 62, paint('#ffffff', 200, stroke=3))
    cv.restore()


def plate(cv, x, y, food=1):
    drop_shadow(cv, op(x - 66, y - 16, x + 66, y + 16), 3, 4, 30)
    cv.drawOval(R(x - 66, y - 16, x + 66, y + 16), paint((252, 252, 251)))
    cv.drawOval(R(x - 46, y - 10, x + 46, y + 10), paint((236, 234, 231)))
    if food:
        cv.drawOval(R(x - 26, y - 9, x + 18, y + 4), paint((150, 136, 124)))
        cv.drawOval(R(x + 2, y - 8, x + 30, y + 3), paint((112, 118, 104)))


def bottle(cv, x, y):
    b = skia.Path()
    b.addRRect(skia.RRect.MakeRectXY(R(x - 22, y - 96, x + 22, y), 12, 12))
    b.addRRect(skia.RRect.MakeRectXY(R(x - 8, y - 138, x + 8, y - 84), 5, 5))
    shaded(cv, b, (52, 50, 54), (30, 29, 32), dx=-5, dy=0)
    cv.drawRect(R(x - 22, y - 70, x + 22, y - 34), paint((238, 233, 226)))
    cv.drawRect(R(x - 9, y - 142, x + 9, y - 128), paint((150, 70, 40)))
    cv.drawLine(x - 13, y - 90, x - 13, y - 76, paint('#ffffff', 120, stroke=4))


def table(cv):
    top = poly([(20, TABLE_BACK), (1060, TABLE_BACK), (1080, TABLE_FRONT), (0, TABLE_FRONT)])
    cv.drawPath(top, paint(shader=lin(0, TABLE_BACK, 0, TABLE_FRONT, [(206, 152, 102), (222, 170, 118)])))
    cv.save()
    cv.clipPath(top, skia.ClipOp.kIntersect, True)
    for k, gy in enumerate((TABLE_BACK + 16, TABLE_BACK + 34, TABLE_BACK + 52)):      # wood grain
        g = skia.Path()
        g.moveTo(0, gy)
        for xx in range(0, W + 60, 60):
            g.quadTo(xx + 30, gy + (3 if (xx // 60 + k) % 2 else -3), xx + 60, gy)
        cv.drawPath(g, paint((176, 124, 80), 110, stroke=2))
    cv.restore()
    l, tp, rr, b = CARD
    cv.drawRect(R(0, TABLE_FRONT, W, b), paint(shader=lin(0, TABLE_FRONT, 0, b, [(176, 122, 78), (146, 98, 60)])))
    cv.drawRect(R(0, TABLE_FRONT, W, TABLE_FRONT + 10), paint((134, 90, 56)))
    for fx in (150, 330, 520, 700, 880):
        cv.drawRect(R(fx - 2, TABLE_FRONT + 10, fx + 2, b), paint((120, 80, 48), 150))
        cv.drawRect(R(fx + 2, TABLE_FRONT + 10, fx + 5, b), paint((200, 150, 104), 90))


def card_machine(cv, x, y, tick=0.0, rot=0):
    cv.save()
    cv.rotate(rot, x, y)
    body = rrp(x - 38, y - 70, x + 38, y + 70, 14)
    drop_shadow(cv, body, 6, 8, 40)
    shaded(cv, body, (58, 58, 62), (36, 36, 40), dx=-5, dy=-5)
    scr = rrp(x - 27, y - 58, x + 27, y - 10, 6)
    cv.drawPath(scr, paint((236, 236, 232)))
    if tick > 0:
        cv.drawPath(scr, paint(OR, int(255 * tick)))
        p = skia.Path()
        p.moveTo(x - 12, y - 34)
        p.lineTo(x - 3, y - 24)
        p.lineTo(x + 13, y - 44)
        m = skia.PathMeasure(p, False)
        seg = skia.Path()
        m.getSegment(0, m.getLength() * eout(tick), seg, True)
        cv.drawPath(seg, paint('#ffffff', stroke=6))
    else:
        text(cv, '€24.00', x, y - 34, font('bold', 15), hexc(INK))
    for i in range(3):
        for j in range(3):
            cv.drawRRect(skia.RRect.MakeRectXY(R(x - 25 + i * 18, y + 2 + j * 18, x - 13 + i * 18, y + 12 + j * 18), 3, 3),
                         paint((120, 120, 126)))
    cv.restore()


def phone_upright(cv, x, y, s=1.0, rot=0, lit=0.0):
    cv.save()
    cv.rotate(rot, x, y)
    body = rrp(x - 25 * s, y - 46 * s, x + 25 * s, y + 46 * s, 9 * s)
    if lit > 0:
        glow(cv, x, y, 95 * s, OR, 90 * lit, mid=1)
    shaded(cv, body, (30, 30, 33), (14, 14, 16), dx=-4 * s, dy=-4 * s)
    cv.drawCircle(x - 10 * s, y - 34 * s, 5 * s, paint((70, 70, 76)))
    cv.restore()


def restaurant(cv, t):
    restaurant_bg(cv, t)
    tr = t * T_SCALE                                # beat time (oscillations below stay on real time t)
    # --- timing
    w_in = ease(prog(tr, .2, 1.1))                   # waiter slides in
    reach = ease(prog(tr, 1.5, 2.45))                # payer reaches to the machine
    tap_t = 2.55
    bump = math.sin(math.pi * prog(tr, 2.45, 2.75)) * (1 - prog(tr, 2.45, 2.75))
    back = ease(prog(tr, 3.6, 4.4))                  # arm returns
    cheer = ease(prog(tr, 3.3, 3.9))                # they keep celebrating into the wipe
    tick = prog(tr, 2.75, 3.15)

    for x in XS:
        chair_back(cv, x)

    # ---- waiter (standing behind the table end)
    wx = 1190 - 265 * w_in
    wl = -1.3
    person(cv, wx, WYF, R1, WAITER, dict(legs=None, lift=wl, tilt=-3 * w_in,
                                          face=dict(look=(-1, .2), mouth=.7, blink=blink_at(tr, (1.9, 4.6)))))
    waiter_vest(cv, wx, WYF, R1, wl)

    # ---- diners (no arms yet; arms go above the table)
    talk = lambda ph: max(0, math.sin(t * 9 + ph)) * .55
    a_face = dict(look=(1, 0), mouth=.8, mopen=talk(0) if tr < 2.2 else .0, blink=blink_at(tr, (1.2, 4.9)))
    t_face = dict(look=(-1, 0), mouth=.6, blink=blink_at(tr, (.7, 3.9)))
    m_face = dict(look=(1, 0), mouth=.7, mopen=talk(2) if 1.0 < tr < 2.3 else 0, blink=blink_at(tr, (2.0, 5.3)))
    if tr > 2.3:
        a_face.update(look=(1, -.3))
        t_face.update(look=(1, -.3))
        m_face.update(look=(1, -.3))
    if cheer > 0.3:
        a_face.update(eyes='happy', mopen=.8, mouth=1)
        t_face.update(eyes='happy', mopen=.9, mouth=1)
        m_face.update(eyes='happy', mopen=.7, mouth=1)
    bob = lambda ph: math.sin(t * 12 + ph) * 4 * cheer
    person(cv, XS[0], YF1 + bob(0), R1, ANNA, dict(legs=None, tilt=4 * cheer, face=a_face))
    person(cv, XS[1], YF1 + bob(1), R1, TOMAS, dict(legs=None, tilt=-3 * cheer, face=t_face))
    person(cv, XS[2], YF1 + bob(2), R1, AMARA, dict(legs=None, tilt=3 * cheer, face=m_face))
    p_face = dict(look=(1, -.3) if tr > 1.3 else (-1, 0), mouth=.8, blink=blink_at(tr, (1.0, 5.2)))
    if tr > 3.0:
        p_face.update(mouth=1, eyes='happy' if tr > 3.3 else 'open', mopen=.45 * cheer)
    person(cv, XS[3], YF1, R1, PAYER, dict(legs=None, face=p_face, tilt=-2 * reach * (1 - back)))
    collar(cv, XS[3], YF1, R1, (230, 228, 224))

    # ---- machine held by the waiter
    mx = wx - 74 + 8 * bump
    my = 1112
    hx_, hy_ = mx + 16, my + 54
    arm(cv, wx, WYF, R1, WAITER, -1, (-.95, (hy_ - WYF) / R1 - .55), ((hx_ - wx) / R1, (hy_ - WYF) / R1), lift=wl, hand_r=0)
    card_machine(cv, mx, my, tick, rot=-4)
    hand(cv, hx_, hy_, .18 * R1, WAITER['skin'])
    arm(cv, wx, WYF, R1, WAITER, 1, (1.05, -1.95 - .5), (.95, -1.25 - .3), lift=wl)

    # ---- table and things on it
    table(cv)
    PY = TABLE_BACK + 34
    for i, x in enumerate(XS):
        plate(cv, x, PY, food=(i != 2))
    bottle(cv, 452, PY - 2)
    GY = TABLE_BACK + 40

    # ---- diner arms resting on / lifting from the table
    x0, x1, x2, x3 = XS
    # Anna: left arm on table, right arm raises her glass for the cheers
    arm(cv, x0, YF1, R1, ANNA, -1, (-1.0, -1.55), (-.45, -1.3))
    gx, gy = lerp2((x0 + 68, GY), (x0 + 112, GY - 200), cheer)
    wine_glass(cv, gx, gy, .5, tilt=-8 * cheer)
    arm(cv, x0, YF1, R1, ANNA, 1, lerp2((1.0, -1.55), (1.25, -2.0), cheer), ((gx - x0) / R1 + .05, (gy - YF1) / R1 - .5))
    # Tomas raises his glass too
    arm(cv, x1, YF1, R1, TOMAS, -1, (-1.0, -1.55), (-.5, -1.3))
    gx, gy = lerp2((x1 + 66, GY + 4), (x1 + 96, GY - 208), cheer)
    wine_glass(cv, gx, gy, .45, tilt=6 * cheer)
    arm(cv, x1, YF1, R1, TOMAS, 1, lerp2((1.0, -1.55), (1.3, -2.0), cheer), ((gx - x1) / R1, (gy - YF1) / R1 - .5))
    # Amara claps
    clap = abs(math.sin(t * 14)) * cheer
    arm(cv, x2, YF1, R1, AMARA, -1, (-1.0, -1.55), (-.35 + .15 * clap, -1.45 - .6 * cheer))
    wine_glass(cv, x2 + 70, GY + 2, .4)
    arm(cv, x2, YF1, R1, AMARA, 1, (1.0, -1.55), (.35 - .15 * clap, -1.45 - .6 * cheer))
    # Payer: left arm on the table, right arm holds the phone up to the machine
    wine_glass(cv, x3 - 70, GY + 6, .3)
    arm(cv, x3, YF1, R1, PAYER, -1, (-1.0, -1.55), (-.45, -1.3))
    rest = (x3 + .6 * R1, TABLE_BACK + 30)
    target = (mx - 14, my - 8)
    k = reach * (1 - back)
    px, py = lerp2(rest, target, k)
    px += 10 * bump
    if k < .05:
        phone_upright(cv, rest[0], rest[1], .78, rot=90)
    el = lerp2((1.05, -1.55), (1.45, -1.75), k)
    if k >= .05:
        arm(cv, x3, YF1, R1, PAYER, 1, el, ((px - 4 - x3) / R1, (py + 30 - YF1) / R1), hand_r=0)
        phone_upright(cv, px, py, .78, rot=lerp(90, -10, ease(min(1, k * 1.6))), lit=0)
        hand(cv, px - 4, py + 30, .18 * R1, PAYER['skin'])
    else:
        arm(cv, x3, YF1, R1, PAYER, 1, (1.05, -1.55), (.75, -1.3))

    # ---- contactless waves + euro coin
    if 2.35 < tr < 3.4:
        for i in range(3):
            ph = prog(tr, 2.35 + i * .12, 2.95 + i * .12)
            if 0 < ph < 1:
                a = int(255 * math.sin(math.pi * ph))
                p = skia.Path()
                rr_ = 16 + 34 * ph + i * 8
                p.addArc(R(mx - rr_, my - 60 - rr_, mx + rr_, my - 60 + rr_), 215, 110)
                cv.drawPath(p, paint(OR, a, stroke=5))
    pc = prog(tr, tap_t + .25, tap_t + .8)
    cx_, cy_ = coin_pos(t)
    if pc > 0:
        burst(cv, cx_, cy_, prog(tr, tap_t + .3, tap_t + 1.3))
        coin(cv, cx_, cy_, eback(pc), 255)


def coin_pos(t):
    tr = t * T_SCALE
    float_ = eout(prog(tr, 2.8, 4.4))
    return 770, 900 - 40 * float_ + math.sin(t * 2.5) * 4 * prog(tr, 3.5, 4.5)


def burst(cv, x, y, k):
    if k <= 0 or k >= 1:
        return
    for i in range(10):
        a = i * math.tau / 10 + .3
        d = 50 + 70 * eout(k)
        rr = 6 * (1 - k)
        cv.drawCircle(x + math.cos(a) * d, y + math.sin(a) * d, rr, paint(OR, int(230 * (1 - k))))


def blink_at(t, times, dur=.16):
    v = 0
    for b in times:
        if b < t < b + dur:
            v = math.sin(math.pi * (t - b) / dur)
    return v


# ---------------------------------------------------------------- bedroom
R2 = 64
PIV_LIE = (556, 1114)      # hip pivot while lying
PIV_SIT = (668, 1114)      # he shuffles up toward the headboard as he sits
PAYER_BED = bw(dict(PAYER, top=(58, 112, 168), glasses=False))    # blue t-shirt
TBL_X0, TBL_X1, TBL_TOP = 832, 968, 1104
PHONE_ON_TABLE = (866, 1060)


def bedroom_bg(cv, t2):
    l, tp, rr, b = CARD
    sun = eout(prog(t2, 0, 2.2))
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [mix((206, 206, 210), (236, 233, 229), sun),
                                                                 mix((192, 192, 196), (222, 218, 213), sun)])))
    cv.drawRect(R(l, 1300, rr, b), paint((204, 199, 193)))
    cv.drawRect(R(l, 1300, rr, 1306), paint((186, 181, 175)))
    # skirting board
    cv.drawRect(R(l, 1284, rr, 1300), paint((236, 233, 229)))
    # window
    wx0, wx1, wy0, wy1 = 110, 360, 640, 900
    frame = rrp(wx0, wy0, wx1, wy1, 10)
    drop_shadow(cv, frame, 6, 10, 30)
    shaded(cv, frame, (186, 132, 88), (156, 108, 68), dx=-4, dy=-4)
    cv.save()
    cv.clipRect(R(wx0 + 14, wy0 + 14, wx1 - 14, wy1 - 14))
    # dawn sky warming into a clear blue morning
    cv.drawRect(R(wx0, wy0, wx1, wy1), paint(shader=lin(0, wy0, 0, wy1, [mix((92, 104, 150), (138, 190, 230), sun),
                                                                       mix((196, 150, 150), (252, 214, 170), sun)])))
    sy = 900 - 150 * sun
    glow(cv, 280, sy, 120, (255, 220, 140), 170 * sun, mid=1)
    cv.drawCircle(280, sy, 30, paint((255, 222, 120)))
    for hx_, hw in [(110, 90), (190, 60), (240, 120)]:
        cv.drawOval(R(hx_, 860, hx_ + hw * 1.6, 960), paint(mix((70, 96, 84), (124, 170, 110), sun)))
    cv.restore()
    cv.drawRect(R((wx0 + wx1) / 2 - 4, wy0 + 8, (wx0 + wx1) / 2 + 4, wy1 - 8), paint((176, 124, 82)))
    cv.drawRect(R(wx0 + 8, (wy0 + wy1) / 2 - 4, wx1 - 8, (wy0 + wy1) / 2 + 4), paint((176, 124, 82)))
    cv.drawRRect(skia.RRect.MakeRectXY(R(wx0 - 10, wy1 - 4, wx1 + 10, wy1 + 10), 4, 4), paint((160, 110, 70)))
    # curtains, swaying very slightly
    for i, (cx0, cx1) in enumerate(((wx0 - 40, wx0 + 30), (wx1 - 30, wx1 + 40))):
        sw = math.sin(t2 * 1.1 + i * 2) * 4
        c = skia.Path()
        c.moveTo(cx0, wy0 - 30)
        c.lineTo(cx1, wy0 - 30)
        c.cubicTo(cx1 + sw * .3, wy0 + 200, cx1 + sw, wy1, cx1 + sw, wy1 + 60)
        c.lineTo(cx0 + sw, wy1 + 60)
        c.cubicTo(cx0 + sw, wy1, cx0 + sw * .3, wy0 + 200, cx0, wy0 - 30)
        c.close()
        shaded(cv, c, (224, 180, 92), (194, 148, 64), dx=-8, dy=0)
        for k in range(1, 3):
            xx = cx0 + (cx1 - cx0) * k / 3
            q = skia.Path()
            q.moveTo(xx, wy0 - 20)
            q.quadTo(xx + sw * .4, wy0 + 260, xx + sw, wy1 + 50)
            cv.drawPath(q, paint((186, 138, 56), 130, stroke=3))
    cv.drawRRect(skia.RRect.MakeRectXY(R(wx0 - 60, wy0 - 40, wx1 + 60, wy0 - 28), 6, 6), paint((120, 82, 52)))
    # wall clock (just after eight)
    ccx, ccy = 478, 790
    drop_shadow(cv, cp(ccx, ccy, 50), 5, 8, 35)
    shaded(cv, cp(ccx, ccy, 50), (250, 249, 247), (226, 224, 221), dx=-5, dy=-5)
    cv.drawCircle(ccx, ccy, 50, paint((70, 68, 68), stroke=6))
    for k in range(12):
        a = k * math.tau / 12
        cv.drawLine(ccx + math.cos(a) * 36, ccy + math.sin(a) * 36, ccx + math.cos(a) * 42, ccy + math.sin(a) * 42,
                    paint((90, 88, 88), stroke=3))
    mins = 4 + t2 * .5
    am = math.radians(mins * 6 - 90)
    ah = math.radians((8 + mins / 60) * 30 - 90)
    cv.drawLine(ccx, ccy, ccx + math.cos(ah) * 23, ccy + math.sin(ah) * 23, paint(INK, stroke=6))
    cv.drawLine(ccx, ccy, ccx + math.cos(am) * 34, ccy + math.sin(am) * 34, paint(INK, stroke=4))
    cv.drawCircle(ccx, ccy, 5, paint(OR))
    # sunbeam across the wall and bed, with floating dust
    beam = poly([(wx0 + 20, wy0 + 20), (wx1 - 20, wy0 + 20), (760, 1300), (430, 1300)])
    cv.drawPath(beam, paint(shader=lin(0, wy0, 0, 1300, [((255, 252, 244), 80 * sun), ((255, 252, 244), 0)])))
    for i in range(26):
        fy = ((i * .383) + t2 * .018) % 1
        y = wy0 + 40 + (1290 - wy0 - 40) * fy
        k = (y - wy0) / (1300 - wy0)
        xl, xr = lerp(wx0 + 20, 430, k), lerp(wx1 - 20, 760, k)
        x = lerp(xl, xr, ((i * .618) % 1) * .9 + .05 + .03 * math.sin(t2 * .7 + i))
        a = 200 * sun * math.sin(math.pi * fy) * (.6 + .4 * math.sin(t2 * 2 + i * 1.3))
        cv.drawCircle(x, y, 1.8 + (i % 3) * .8, paint('#ffffff', int(max(0, a))))


def phone_front(cv, x, y, lit=0.0, shake=0.0, s=1.0, rot=-6):
    """Phone standing upright, screen toward us. Lights up with a payment notification."""
    x += shake
    cv.save()
    cv.rotate(rot, x, y)
    if lit > 0:
        glow(cv, x, y, 120 * s, OR, int(120 * lit), mid=1)
    shaded(cv, rrp(x - 22 * s, y - 40 * s, x + 22 * s, y + 40 * s, 8 * s), (34, 34, 37), (16, 16, 18), dx=-3, dy=-3)
    scr = rrp(x - 18 * s, y - 35 * s, x + 18 * s, y + 35 * s, 5 * s)
    cv.drawPath(scr, paint((44, 44, 48)))
    cv.drawPath(poly([(x - 18 * s, y + 6 * s), (x + 4 * s, y - 35 * s), (x + 14 * s, y - 35 * s), (x - 18 * s, y + 22 * s)]),
                paint('#ffffff', 18))
    if lit > 0:
        cv.drawPath(scr, paint((250, 249, 247), int(255 * lit)))
        cv.saveLayerAlpha(None, int(255 * lit))
        cv.drawCircle(x, y - 8 * s, 10 * s, paint(OR))
        text(cv, '€', x, y - 8 * s, font('bold', 13 * s), '#ffffff')
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 12 * s, y + 8 * s, x + 12 * s, y + 12 * s), 2, 2), paint((190, 188, 186)))
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 8 * s, y + 16 * s, x + 8 * s, y + 20 * s), 2, 2), paint((210, 208, 206)))
        cv.restore()
    cv.restore()


def phone_back(cv, x, y, s=1.0, rot=0, lit=1.0):
    """Phone held up to read: we see its back, screen light spills around the edges."""
    cv.save()
    cv.rotate(rot, x, y)
    if lit > 0:
        glow(cv, x - 12 * s, y, 110 * s, OR, int(85 * lit), mid=1)
    shaded(cv, rrp(x - 22 * s, y - 40 * s, x + 22 * s, y + 40 * s, 8 * s), (40, 40, 44), (20, 20, 22), dx=-4, dy=-4)
    cv.drawRRect(skia.RRect.MakeRectXY(R(x - 15 * s, y - 33 * s, x + 1 * s, y - 15 * s), 5 * s, 5 * s), paint((24, 24, 26)))
    cv.drawCircle(x - 7 * s, y - 24 * s, 4.5 * s, paint((70, 70, 76)))
    cv.restore()


def bedside_table(cv, t2, phone_here, lit, shake):
    body = rrp(TBL_X0, TBL_TOP + 8, TBL_X1, 1300, 8)
    shaded(cv, body, (186, 132, 88), (156, 108, 68), dx=-6, dy=-6)
    cv.drawRRect(skia.RRect.MakeRectXY(R(TBL_X0 - 8, TBL_TOP, TBL_X1 + 8, TBL_TOP + 14), 5, 5), paint((164, 114, 74)))
    cv.drawRect(R(TBL_X0 + 12, 1176, TBL_X1 - 12, 1179), paint((146, 100, 62)))
    cv.drawRect(R(TBL_X0 + 12, 1236, TBL_X1 - 12, 1239), paint((146, 100, 62)))
    for ky in (1150, 1210):
        cv.drawRRect(skia.RRect.MakeRectXY(R(884, ky - 4, 916, ky + 4), 4, 4), paint((214, 172, 92)))
    # lamp (off)
    cv.drawOval(R(918, TBL_TOP - 8, 962, TBL_TOP + 2), paint((64, 62, 64)))
    cv.drawRect(R(936, 1020, 944, TBL_TOP - 4), paint((64, 62, 64)))
    shade = poly([(908, 1028), (972, 1028), (960, 962), (920, 962)])
    shaded(cv, shade, (246, 230, 196), (222, 200, 160), dx=-6, dy=0)
    # folded glasses
    for sx in (-1, 1):
        cv.drawRRect(skia.RRect.MakeRectXY(R(902 + sx * 11 - 10, TBL_TOP - 12, 902 + sx * 11 + 10, TBL_TOP - 1), 4, 4),
                     paint(INK, stroke=3))
    # phone stand + phone
    cv.drawPath(poly([(852, TBL_TOP), (884, TBL_TOP), (878, TBL_TOP - 14), (858, TBL_TOP - 14)]), paint((70, 68, 70)))
    if phone_here:
        phone_front(cv, PHONE_ON_TABLE[0], PHONE_ON_TABLE[1], lit, shake)
        if lit > 0 and t2 < 3.9:
            for side in (-1, 1):
                for k in range(2):
                    a_ = int(220 * lit * (.5 + .5 * math.sin(t2 * 22 + k * 2)))
                    p = skia.Path()
                    rr_ = 36 + k * 12
                    cx, cy = PHONE_ON_TABLE
                    p.addArc(R(cx - rr_, cy - rr_, cx + rr_, cy + rr_), (180 if side < 0 else 0) - 28, 56)
                    cv.drawPath(p, paint(INK, a_, stroke=3.5))


def bed_back(cv):
    hb = rrp(790, 992, 824, 1300, 14)
    shaded(cv, hb, (172, 120, 78), (140, 94, 58), dx=-6, dy=-6)
    cv.drawRect(R(148, 1150, 812, 1252), paint((184, 130, 86)))
    cv.drawLine(160, 1190, 800, 1190, paint((160, 110, 70), 120, stroke=2))
    cv.drawRect(R(148, 1230, 812, 1252), paint((150, 102, 64)))
    for lx in (160, 800):
        cv.drawRect(R(lx - 10, 1250, lx + 10, 1290), paint((140, 94, 58)))
    cv.drawRRect(skia.RRect.MakeRectXY(R(140, 1116, 808, 1172), 18, 18), paint((248, 247, 245)))
    pl = rrp(650, 1060, 792, 1136, 34)
    shaded(cv, pl, (252, 252, 251), (226, 225, 223), dx=6, dy=-6)
    cv.drawLine(700, 1072, 710, 1122, paint((226, 225, 223), stroke=3))


def duvet_path(s, breath):
    """s = 0 lying (covers to the shoulders), 1 sitting (covers the lap)."""
    p = skia.Path()
    rx = lerp(702, 760, s)
    ridge = lerp(1060, 1104, s) - breath
    p.moveTo(132, 1196)
    p.lineTo(132, 1124)
    p.cubicTo(140, 1080, 196, 1066, 232, 1082)
    p.cubicTo(300, 1100, 380, ridge + 8, 470, ridge + 2)
    p.cubicTo(560, ridge - 4, rx - 40, ridge - 2 + 6 * s, rx, ridge + 14)
    p.cubicTo(rx + 22, ridge + 40, rx + 10, 1150, rx - 4, 1196)
    p.close()
    return p


def duvet(cv, s, breath):
    p = duvet_path(s, breath)
    drop_shadow(cv, p, 6, 10, 35)
    shaded(cv, p, (150, 182, 150), (118, 150, 118), dx=6, dy=-10)
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    for k in range(9):                      # subtle stitched quilting
        xx = 180 + k * 70
        cv.drawLine(xx, 1040, xx - 10, 1200, paint((124, 156, 124), 150, stroke=2.5))
    cv.restore()
    for fx, fy0, fy1 in [(300, 1110, 1180), (430, 1100, 1185), (560, 1104 + 20 * s, 1172)]:
        q = skia.Path()
        q.moveTo(fx, fy0)
        q.quadTo(fx + 20, (fy0 + fy1) / 2, fx + 6, fy1)
        cv.drawPath(q, paint((112, 142, 112), 170, stroke=4))
    cv.drawRRect(skia.RRect.MakeRectXY(R(126, 1180, 780, 1200), 10, 10), paint((126, 158, 126)))


def tee_arm(cv, x, yf, r, sp, s, el, hd, hand_r=.18):
    """Bare arm with a short t-shirt sleeve (shoulder -> elbow -> hand in r units)."""
    U = U_(x, yf, r)
    sh, e, h_ = U((s * .6, -2.7)), U(el), U(hd)
    kz._arm(cv, [sh, e, h_], sp['skin'], .27 * r)
    kz._arm(cv, [sh, lerp2(sh, e, .55)], sp['top'], .4 * r)
    if hand_r:
        hand(cv, h_[0], h_[1], hand_r * r, sp['skin'])
    return h_


def neckline(cv, x, yf, r, lift=0):
    U = U_(x, yf, r)
    hc = U((0, -3.85 + lift))
    cv.save()
    cv.clipPath(cp(hc[0], hc[1], r * 1.02), skia.ClipOp.kDifference, True)
    p = skia.Path()
    p.moveTo(*U((-.34, -2.98 + lift)))
    p.quadTo(*U((0, -2.6 + lift)), *U((.34, -2.98 + lift)))
    cv.drawPath(p, paint((40, 84, 136), stroke=.07 * r))
    cv.restore()


def to_screen(p, piv, ang):
    """Point drawn inside cv.rotate(ang, piv) -> where it lands on screen."""
    a = math.radians(ang)
    dx, dy = p[0] - piv[0], p[1] - piv[1]
    return piv[0] + dx * math.cos(a) - dy * math.sin(a), piv[1] + dx * math.sin(a) + dy * math.cos(a)


def to_local(px, py, piv, ang):
    """Screen point -> person-local r units (for a body rotated by ang around piv)."""
    a = math.radians(ang)
    dx, dy = px - piv[0], py - piv[1]
    lx = dx * math.cos(a) + dy * math.sin(a)
    ly = -dx * math.sin(a) + dy * math.cos(a)
    return lx / R2, (ly - 1.1 * R2) / R2


def bedroom(cv, t):
    t2r = t - T_WIPE                       # real seconds in the bedroom (for idle motion)
    t2 = bed_t(t)                          # beat time (for the story beats)
    bedroom_bg(cv, t2r)

    lit = eout(prog(t2, 1.4, 1.6))
    sit = ease(prog(t2, 2.6, 3.45))
    sit_ov = sit + .05 * math.sin(math.pi * prog(t2, 3.2, 3.7))
    reach = ease(prog(t2, 3.45, 3.95))
    grab = t2 >= 3.95
    lift_ = ease(prog(t2, 3.95, 4.55))
    shock = prog(t2, 4.65, 5.0)
    stress = ease(prog(t2, 5.35, 5.9))
    breath = math.sin(t2r * 2.4) * 3 * (1 - sit)
    shake = math.sin(t2r * 80) * 3 if 1.4 < t2 < 3.9 else 0

    bedside_table(cv, t2, not grab, lit, shake)
    bed_back(cv)

    piv = lerp2(PIV_LIE, PIV_SIT, sit)
    ang = lerp(84, 6, sit_ov) + 14 * reach * (1 - lift_) - 8 * lift_
    yf = piv[1] + 1.1 * R2
    jolt = -.18 * math.sin(math.pi * shock)

    if t2 < 2.1:
        f = dict(eyes='closed', mouth=.2, mopen=.12 + .05 * math.sin(t2 * 2.4), blush=.3)
    elif sit < .5:
        f = dict(eyes='open', blink=.55 if t2 < 2.4 else .3, mouth=0, look=(.1, -1), brows=((-4, .02), (-4, .02)))
    elif lift_ < .5:
        f = dict(eyes='open', blink=.25, mouth=-.1, look=(1, .5), brows=((-6, .04), (-6, .04)))
    elif shock <= 0:
        f = dict(eyes='open', mouth=0, look=(.8, .7), brows=((0, .04), (0, .04)))
    elif t2 < 5.15:
        f = dict(eyes='wide', o=True, look=(.6, .5), brows=((-24, .14), (-24, .14)), blush=0)
    else:
        f = dict(eyes='wide', wavy=True, look=(.6, .6), brows=((-24, .12), (-24, .12)), blush=0)

    cv.save()
    cv.rotate(ang, *piv)
    person(cv, piv[0], yf, R2, PAYER_BED, dict(legs=None, face=f, lift=jolt))
    neckline(cv, piv[0], yf, R2, jolt)
    cv.restore()

    arms_on_top = sit > .55
    if arms_on_top:
        duvet(cv, sit, breath)

    show_arms = sit > .3        # while lying, his arms are tucked under the duvet
    cv.save()
    cv.rotate(ang, *piv)
    if not show_arms:
        cv.clipRect(R(0, 0, 1, 1))
    # left arm: rests, then goes to his head in disbelief
    l_el = lerp2((-1.0, -1.75), (-1.45, -2.65), stress)
    l_hd = lerp2((-.62, -1.4), (-.95, -3.55 + jolt), stress)
    tee_arm(cv, piv[0], yf, R2, PAYER_BED, -1, l_el, l_hd)
    # right arm: rest -> phone on the table -> holds it up to read
    rest_hd = (.62, -1.4)
    tbl = to_local(PHONE_ON_TABLE[0] - 4, PHONE_ON_TABLE[1] + 26, piv, ang)
    up = (1.15, -2.45)
    hp = lerp2(lerp2(rest_hd, tbl, reach), up, lift_)
    el = lerp2(lerp2((1.0, -1.75), (1.35, -2.0), reach), (1.55, -1.7), lift_)
    hpos = to_screen(tee_arm(cv, piv[0], yf, R2, PAYER_BED, 1, el, hp, hand_r=0), piv, ang)
    cv.restore()
    if not arms_on_top:
        if show_arms:
            hand(cv, hpos[0], hpos[1], .18 * R2, PAYER_BED['skin'])
        duvet(cv, sit, breath)
    if grab:
        # the phone leaves the table exactly where it stood, gripped at its base, and turns toward him
        # (a quick edge-on flip from screen-out to screen-in) as he lifts it
        k = ease(lift_)
        grip = (4, -26)                              # phone centre relative to the hand that reached for it
        off = lerp2(grip, (2, -34), k)
        px_, py_ = hpos[0] + off[0], hpos[1] + off[1]
        rot = lerp(-6, ang - 14 + 10 * lift_, k)
        flip = prog(t2, 4.05, 4.4)
        sx = max(.06, abs(math.cos(math.pi * flip)))
        cv.save()
        cv.translate(px_, py_)
        cv.rotate(rot)
        cv.scale(sx, 1)
        if flip < .5:
            phone_front(cv, 0, 0, 1.0, 0, s=lerp(1.0, .95, k), rot=0)
        else:
            phone_back(cv, 0, 0, lerp(1.0, .95, k), rot=0, lit=1.0)
        cv.restore()
    if arms_on_top:
        hand(cv, hpos[0], hpos[1], .18 * R2, PAYER_BED['skin'])

    # head centre on screen (for effects)
    a = math.radians(ang)
    dloc = -(3.85 - 1.1 - jolt) * R2
    hcx, hcy = piv[0] - dloc * math.sin(a), piv[1] + dloc * math.cos(a)

    # zzz while asleep
    if t2 < 2.3:
        za = 1 - prog(t2, 2.0, 2.3)
        for k in range(3):
            z = ((t2r * .45) + k / 3) % 1
            text(cv, 'z', hcx + 30 + z * 60 + k * 6, hcy - 70 - z * 150, font('bold', 26 + z * 22),
                 hexc((120, 120, 120)), int(255 * math.sin(z * math.pi) * za))
    # shock lines
    if 0 < shock < 1 or 4.65 < t2 < 5.4:
        k = prog(t2, 4.65, 5.4)
        for i, ang_ in enumerate((-125, -90, -55)):
            ra = math.radians(ang_)
            r0, r1 = R2 * (1.25 + .25 * k), R2 * (1.6 + .35 * k)
            cv.drawLine(hcx + math.cos(ra) * r0, hcy + math.sin(ra) * r0, hcx + math.cos(ra) * r1, hcy + math.sin(ra) * r1,
                        paint(INK, int(255 * (1 - k)), stroke=5))
    # sweat drop
    if t2 > 5.0:
        d = prog(t2, 5.0, 6.4)
        x, y = hcx + .95 * R2, hcy - .3 * R2 + d * 26
        p = skia.Path()
        p.moveTo(x, y - 20)
        p.quadTo(x + 15, y + 2, x, y + 11)
        p.quadTo(x - 15, y + 2, x, y - 20)
        cv.drawPath(p, paint((250, 250, 250), int(255 * (1 - d * .4))))
        cv.drawPath(p, paint((140, 140, 140), int(255 * (1 - d * .4)), stroke=3))


# ---------------------------------------------------------------- frame
SUB_A = L([[("Your friend pays for a round of drinks", INK)], [("or a meal,", INK)]],
          [[("Un ami paie une tournée", INK)], [("ou le resto,", INK)]])
SUB_B = L([[("then the next morning,", INK)], [("the payment request", OR), (" arrives.", INK)]],
          [[("et le lendemain matin,", INK)], [("la demande Lydia", OR), (" arrive.", INK)]])


def subtitles(cv, t):
    """First caption for the restaurant; it hands over to the second as the scene wipes to the bedroom."""
    f = font('med', 40)
    out = ease(prog(t, T_WIPE, T_WIPE + .4))
    inn = eout(prog(t, T_WIPE + .3, T_WIPE + .85))
    if out < 1:
        for i, segs in enumerate(SUB_A):
            k = eout(prog(t, .35 + i * .15, .95 + i * .15)) * (1 - out)
            x, y = 90, 226 + i * 56 + 14 * (1 - eout(prog(t, .35 + i * .15, .95 + i * .15))) - 22 * out
            for s_, c in segs:
                x += text(cv, s_, x, y, f, hexc(c), int(255 * k), anchor='l')
    if inn > 0:
        for i, segs in enumerate(SUB_B):
            k = eout(prog(t, T_WIPE + .3 + i * .12, T_WIPE + .85 + i * .12))
            x, y = 90, 226 + i * 56 + 22 * (1 - k)
            for s_, c in segs:
                x += text(cv, s_, x, y, f, hexc(c), int(255 * k), anchor='l')


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, [[(L("We've all been there.", "On est tous passés par là."), INK)]], y0=128, size=78, t0=.05)
    subtitles(cv, t)

    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    wp = ease(prog(t, T_WIPE, T_WIPE + .75))
    cx_, cy_ = coin_pos(t)
    if wp < 1:
        cv.save()
        z = 1 + .03 * ease(prog(t, 0, T_WIPE))
        cv.translate(540, 900)
        cv.scale(z, z)
        cv.translate(-540, -900)
        restaurant(cv, t)
        cv.restore()
    if wp > 0:
        rad_ = 1300 * wp
        cv.save()
        cv.clipPath(cp(cx_, cy_, rad_), skia.ClipOp.kIntersect, True)
        z = 1 + .03 * ease(prog(t, T_WIPE, DUR))
        cv.translate(540, 900)
        cv.scale(z, z)
        cv.translate(-540, -900)
        cv.translate(600, 1300)
        cv.scale(1.13, 1.13)
        cv.translate(-600, -1300)
        zf = 1 + .28 * ease(prog(bed_t(t), 4.4, 6.6))
        cv.translate(700, 1000)
        cv.scale(zf, zf)
        cv.translate(-700, -1000)
        bedroom(cv, t)
        cv.restore()
        nk = eback(prog(bed_t(t), 1.65, 2.2))
        notification(cv, 540, 505 + 30 * (1 - min(1, nk)), nk)
        if wp < 1:
            cv.drawCircle(cx_, cy_, rad_, paint(OR, 255, stroke=8))
    cv.restore()


if __name__ == '__main__':
    run('weve_all_been_there', DUR, draw)
