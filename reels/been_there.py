"""Slide 1 - "We've all been there." Restaurant tap-to-pay, then next-morning notification."""
from mono import *

DUR = 14.0
T_WIPE = 6.0          # circle wipe start
T2 = 6.7              # bedroom scene local zero

ANNA = bw(dict(skin=SKIN_LIGHT, hair='#2C2826', style='long', top=(70, 70, 76)))
TOMAS = bw(dict(skin=SKIN_MED, hair='#4A4440', style='short', beard=True, beardc='#4A4440', top=(166, 160, 152)))
AMARA = bw(dict(skin=SKIN_DEEP, hair='#1C1A1B', style='curly', top=(204, 197, 188)))
PAYER = bw(dict(skin=SKIN_TAN, hair='#1E1C1D', style='short', top=(92, 92, 100), glasses=True))
PAYER_PJ = bw(dict(PAYER, top=(172, 172, 172), glasses=False))
WAITER = bw(dict(skin=SKIN_MED, hair='#2A2624', style='buzz', top=(34, 34, 38)))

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
    cv.drawPath(arch, paint((248, 246, 243)))
    inner = skia.Path()
    inner.moveTo(wx0 + 16, wy1 - 16)
    inner.lineTo(wx0 + 16, wy0 + 105)
    inner.arcTo(R(wx0 + 16, wy0 + 16, wx1 - 16, wy0 + 194), 180, 180, False)
    inner.lineTo(wx1 - 16, wy1 - 16)
    inner.close()
    cv.save()
    cv.clipPath(inner, skia.ClipOp.kIntersect, True)
    cv.drawRect(R(wx0, wy0, wx1, wy1), paint(shader=lin(0, wy0, 0, wy1, [(40, 40, 48), (74, 72, 80)])))
    for i, (sx, sy) in enumerate([(150, 560), (210, 520), (270, 590), (240, 640), (170, 650), (290, 540)]):
        tw = .6 + .4 * math.sin(t * 2.2 + i * 1.7)
        cv.drawCircle(sx, sy, 2.2, paint('#ffffff', int(200 * tw)))
    glow(cv, 262, 600, 50, (255, 255, 255), 30, mid=1)
    moon = skia.Op(cp(262, 600, 24), cp(274, 592, 21), skia.PathOp.kDifference_PathOp)
    cv.drawPath(moon, paint((246, 243, 236)))
    # skyline
    for bx, bw, bh in [(124, 40, 120), (160, 34, 170), (190, 46, 95), (232, 30, 150), (258, 52, 110)]:
        cv.drawRect(R(bx, wy1 - bh, bx + bw, wy1), paint((30, 30, 36)))
        for k in range(int(bh / 24)):
            for j in range(int(bw / 14)):
                if (k * 7 + j * 3 + bx) % 5 == 0:
                    cv.drawRect(R(bx + 5 + j * 13, wy1 - bh + 10 + k * 24, bx + 11 + j * 13, wy1 - bh + 18 + k * 24),
                                paint((244, 228, 200), 200))
    cv.restore()
    cv.drawRect(R(wx0 + 8, (wy0 + wy1) / 2 + 40, wx1 - 8, (wy0 + wy1) / 2 + 48), paint((248, 246, 243)))
    cv.drawRect(R((wx0 + wx1) / 2 - 4, wy0 + 10, (wx0 + wx1) / 2 + 4, wy1), paint((248, 246, 243)))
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
    cv.drawPath(top, paint((251, 250, 248)))
    l, tp, rr, b = CARD
    cv.drawRect(R(0, TABLE_FRONT, W, b), paint(shader=lin(0, TABLE_FRONT, 0, b, [(240, 237, 232), (222, 217, 210)])))
    cv.drawRect(R(0, TABLE_FRONT, W, TABLE_FRONT + 10), paint((220, 214, 207)))
    for fx in (150, 330, 520, 700, 880):
        cv.drawRect(R(fx - 3, TABLE_FRONT + 10, fx + 3, b), paint((210, 204, 196), 90, blur=6))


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
    # --- timing
    w_in = ease(prog(t, .2, 1.1))                   # waiter slides in
    reach = ease(prog(t, 1.5, 2.45))                # payer reaches to the machine
    tap_t = 2.55
    bump = math.sin(math.pi * prog(t, 2.45, 2.75)) * (1 - prog(t, 2.45, 2.75))
    back = ease(prog(t, 3.6, 4.4))                  # arm returns
    cheer = ease(prog(t, 3.3, 3.9)) * (1 - ease(prog(t, 5.0, 5.6)))
    tick = prog(t, 2.75, 3.15)

    for x in XS:
        chair_back(cv, x)

    # ---- waiter (standing behind the table end)
    wx = 1190 - 265 * w_in
    wl = -1.3
    person(cv, wx, WYF, R1, WAITER, dict(legs=None, lift=wl, tilt=-3 * w_in,
                                          face=dict(look=(-1, .2), mouth=.7, blink=blink_at(t, (1.9, 4.6)))))
    waiter_vest(cv, wx, WYF, R1, wl)

    # ---- diners (no arms yet; arms go above the table)
    talk = lambda ph: max(0, math.sin(t * 9 + ph)) * .55
    a_face = dict(look=(1, 0), mouth=.8, mopen=talk(0) if t < 2.2 else .0, blink=blink_at(t, (1.2, 4.9)))
    t_face = dict(look=(-1, 0), mouth=.6, blink=blink_at(t, (.7, 3.9)))
    m_face = dict(look=(1, 0), mouth=.7, mopen=talk(2) if 1.0 < t < 2.3 else 0, blink=blink_at(t, (2.0, 5.3)))
    if t > 2.3:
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
    p_face = dict(look=(1, -.3) if t > 1.3 else (-1, 0), mouth=.8, blink=blink_at(t, (1.0, 5.2)))
    if t > 3.0:
        p_face.update(mouth=1, eyes='happy' if t > 3.3 else 'open', mopen=.45 * cheer)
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
    if 2.35 < t < 3.4:
        for i in range(3):
            ph = prog(t, 2.35 + i * .12, 2.95 + i * .12)
            if 0 < ph < 1:
                a = int(255 * math.sin(math.pi * ph))
                p = skia.Path()
                rr_ = 16 + 34 * ph + i * 8
                p.addArc(R(mx - rr_, my - 60 - rr_, mx + rr_, my - 60 + rr_), 215, 110)
                cv.drawPath(p, paint(OR, a, stroke=5))
    pc = prog(t, tap_t + .25, tap_t + .8)
    cx_, cy_ = coin_pos(t)
    if pc > 0:
        burst(cv, cx_, cy_, prog(t, tap_t + .3, tap_t + 1.3))
        coin(cv, cx_, cy_, eback(pc), 255)


def coin_pos(t):
    float_ = eout(prog(3.0, 2.8, 4.2)) * 0 + eout(prog(t, 2.8, 4.4))
    return 770 + 0 * float_, 900 - 40 * float_ + math.sin(t * 2.5) * 4 * prog(t, 3.5, 4.5)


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
PIV = (560, 1112)     # hip pivot
R2 = 60
YF2 = PIV[1] + 1.1 * R2


def bedroom_bg(cv, t2):
    l, tp, rr, b = CARD
    sun = eout(prog(t2, 0, 2.2))
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [mix((214, 210, 206), (236, 231, 225), sun),
                                                                 mix((200, 195, 190), (222, 215, 207), sun)])))
    cv.drawRect(R(l, 1300, rr, b), paint((206, 198, 189)))
    cv.drawRect(R(l, 1300, rr, 1306), paint((188, 180, 171)))
    # window
    wx0, wx1, wy0, wy1 = 110, 360, 640, 900
    frame = rrp(wx0, wy0, wx1, wy1, 10)
    drop_shadow(cv, frame, 6, 10, 30)
    cv.drawPath(frame, paint((248, 246, 243)))
    cv.save()
    cv.clipRect(R(wx0 + 14, wy0 + 14, wx1 - 14, wy1 - 14))
    cv.drawRect(R(wx0, wy0, wx1, wy1), paint(shader=lin(0, wy0, 0, wy1, [mix((150, 150, 158), (246, 240, 230), sun),
                                                                       mix((180, 176, 176), (236, 226, 212), sun)])))
    sy = 900 - 150 * sun
    glow(cv, 280, sy, 110, (255, 246, 224), 160 * sun, mid=1)
    cv.drawCircle(280, sy, 30, paint((255, 252, 244)))
    for hx_, hw in [(110, 90), (190, 60), (240, 120)]:
        cv.drawOval(R(hx_, 860, hx_ + hw * 1.6, 960), paint(mix((120, 120, 124), (210, 204, 196), sun)))
    cv.restore()
    cv.drawRect(R((wx0 + wx1) / 2 - 4, wy0 + 8, (wx0 + wx1) / 2 + 4, wy1 - 8), paint((248, 246, 243)))
    cv.drawRect(R(wx0 + 8, (wy0 + wy1) / 2 - 4, wx1 - 8, (wy0 + wy1) / 2 + 4), paint((248, 246, 243)))
    # curtains
    for cx0, cx1 in ((wx0 - 40, wx0 + 30), (wx1 - 30, wx1 + 40)):
        c = rrp(cx0, wy0 - 30, cx1, wy1 + 60, 18)
        shaded(cv, c, (176, 168, 160), (150, 142, 134), dx=-8, dy=0)
        for k in range(1, 3):
            xx = cx0 + (cx1 - cx0) * k / 3
            cv.drawLine(xx, wy0 - 20, xx, wy1 + 50, paint((150, 142, 134), 120, stroke=3))
    cv.drawRRect(skia.RRect.MakeRectXY(R(wx0 - 60, wy0 - 40, wx1 + 60, wy0 - 28), 6, 6), paint((90, 84, 80)))
    # wall clock (just after eight)
    ccx, ccy = 730, 850
    drop_shadow(cv, cp(ccx, ccy, 52), 5, 8, 35)
    shaded(cv, cp(ccx, ccy, 52), (250, 248, 245), (226, 221, 215), dx=-5, dy=-5)
    cv.drawCircle(ccx, ccy, 52, paint((70, 66, 62), stroke=6))
    for k in range(12):
        a = k * math.tau / 12
        cv.drawLine(ccx + math.cos(a) * 38, ccy + math.sin(a) * 38, ccx + math.cos(a) * 44, ccy + math.sin(a) * 44,
                    paint((90, 86, 82), stroke=3))
    mins = 4 + t2 * .5
    am = math.radians(mins * 6 - 90)
    ah = math.radians((8 + mins / 60) * 30 - 90)
    cv.drawLine(ccx, ccy, ccx + math.cos(ah) * 24, ccy + math.sin(ah) * 24, paint(INK, stroke=6))
    cv.drawLine(ccx, ccy, ccx + math.cos(am) * 36, ccy + math.sin(am) * 36, paint(INK, stroke=4))
    cv.drawCircle(ccx, ccy, 5, paint(OR))
    # sunbeam across the wall and bed
    beam = poly([(wx0 + 20, wy0 + 20), (wx1 - 20, wy0 + 20), (760, 1300), (430, 1300)])
    cv.drawPath(beam, paint(shader=lin(0, wy0, 0, 1300, [((255, 252, 240), 70 * sun), ((255, 252, 240), 0)])))


def nightstand(cv, t2, lamp=0.0):
    shaded(cv, rrp(880, 1120, 1004, 1300, 10), (122, 114, 108), (98, 91, 86), dx=-6, dy=-6)
    cv.drawRect(R(892, 1170, 992, 1174), paint((98, 91, 86)))
    cv.drawCircle(942, 1150, 5, paint((70, 66, 62)))
    # lamp
    cv.drawRect(R(930, 1040, 940, 1120), paint((60, 58, 60)))
    cv.drawOval(R(905, 1112, 965, 1124), paint((60, 58, 60)))
    shade = poly([(895, 1048), (975, 1048), (960, 975), (910, 975)])
    shaded(cv, shade, (238, 233, 226), (214, 208, 200), dx=-6, dy=0)
    # glasses folded on the nightstand
    for s in (-1, 1):
        cv.drawRRect(skia.RRect.MakeRectXY(R(970 + s * 13 - 11, 1108, 970 + s * 13 + 11, 1120), 4, 4), paint(INK, stroke=3))


def bed_back(cv):
    hb = rrp(818, 960, 872, 1300, 22)
    shaded(cv, hb, (96, 90, 86), (76, 70, 66), dx=-7, dy=-7)
    cv.drawRect(R(148, 1150, 850, 1252), paint((110, 103, 97)))
    cv.drawRect(R(148, 1230, 850, 1252), paint((90, 84, 79)))
    for lx in (160, 836):
        cv.drawRect(R(lx - 10, 1250, lx + 10, 1300), paint((90, 84, 79)))
    cv.drawRRect(skia.RRect.MakeRectXY(R(140, 1116, 852, 1172), 18, 18), paint((248, 246, 242)))
    # pillow
    pl = rrp(668, 1060, 820, 1132, 34)
    shaded(cv, pl, (252, 251, 249), (226, 222, 216), dx=6, dy=-6)


def duvet_path(s, breath):
    """s = 0 lying (covers to the shoulders), 1 sitting (covers the lap)."""
    p = skia.Path()
    rx = lerp(704, 664, s)
    ridge = lerp(1062, 1108, s) - breath
    p.moveTo(132, 1196)
    p.lineTo(132, 1124)
    p.cubicTo(140, 1080, 196, 1066, 232, 1082)
    p.cubicTo(300, 1100, 380, ridge + 8, 470, ridge + 2)
    p.cubicTo(560, ridge - 4, rx - 30, ridge - 2 + 6 * s, rx, ridge + 12)
    p.cubicTo(rx + 22, ridge + 40, rx + 10, 1150, rx - 4, 1196)
    p.close()
    return p


def duvet(cv, s, breath):
    p = duvet_path(s, breath)
    drop_shadow(cv, p, 6, 10, 35)
    shaded(cv, p, (204, 197, 189), (178, 170, 162), dx=6, dy=-10)
    for fx, fy0, fy1 in [(300, 1110, 1180), (420, 1100, 1185), (520, 1104 + 30 * s, 1170)]:
        q = skia.Path()
        q.moveTo(fx, fy0)
        q.quadTo(fx + 20, (fy0 + fy1) / 2, fx + 6, fy1)
        cv.drawPath(q, paint((176, 168, 160), 160, stroke=4))
    cv.drawRRect(skia.RRect.MakeRectXY(R(126, 1180, 720, 1200), 10, 10), paint((188, 180, 172)))


def bedroom(cv, t):
    t2 = t - T2
    bedroom_bg(cv, t2)
    nightstand(cv, t2)
    bed_back(cv)

    buzz_on = 1.4 < t2 < 3.6
    lit = prog(t2, 1.4, 1.6)
    wake = prog(t2, 2.3, 2.45)
    sit = ease(prog(t2, 2.7, 3.55))
    sit_ov = sit + .06 * math.sin(math.pi * prog(t2, 3.3, 3.8))
    grab = ease(prog(t2, 3.6, 4.15))
    lift_ = ease(prog(t2, 4.15, 4.75))
    breath = math.sin(t2 * 2.4) * 3 * (1 - sit)

    ang = lerp(84, 3, sit_ov)
    f = dict(eyes='closed', mouth=.2, mopen=.12 + .05 * math.sin(t2 * 2.4), blush=.4)
    if wake > 0:
        f = dict(eyes='open', blink=1 - wake, mouth=0, brows=((-6, .06), (-6, .06)), look=(.6, -.2))
    if sit > .5:
        f = dict(eyes='open', mouth=-.2, look=(1, .9), brows=((-10, .08), (-10, .08)))
    if lift_ > .6:
        f = dict(eyes='wide', wavy=True, look=(1, .6), brows=((-22, .1), (-22, .1)), blush=.2)

    cv.save()
    cv.rotate(ang, *PIV)
    person(cv, PIV[0], YF2, R2, PAYER_PJ, dict(legs=None, face=f))
    cv.restore()

    duvet(cv, sit, breath)

    # phone resting on the duvet, then picked up
    rest = (470, 1092 - breath + 40 * sit)
    shake = math.sin(t2 * 75) * 4 if buzz_on and grab < .5 else 0
    if grab < .999:
        px = rest[0] + shake
        py = rest[1]
        if lit > 0:
            glow(cv, px, py - 10, 120, OR, 110 * lit, mid=1)
        shaded(cv, rrp(px - 38, py - 10, px + 38, py + 6, 6), (34, 34, 37), (18, 18, 20), dx=-3, dy=-3)
        if lit > 0:
            cv.drawRRect(skia.RRect.MakeRectXY(R(px - 33, py - 10, px + 33, py - 5), 3, 3), paint(OR, int(255 * lit)))
        if buzz_on:
            for s_ in (-1, 1):
                for k in range(2):
                    a_ = int(200 * (.5 + .5 * math.sin(t2 * 20 + k)))
                    p = skia.Path()
                    rr_ = 52 + k * 14
                    p.addArc(R(px - rr_, py - 12 - rr_ * .6, px + rr_, py - 12 + rr_ * .6), 180 - 25 if s_ < 0 else -25, 50)
                    cv.drawPath(p, paint(INK, a_, stroke=3.5))

    # arms (drawn above the duvet once he sits up)
    if sit > .85:
        cv.save()
        cv.rotate(ang, *PIV)
        hx0, hy0 = PIV[0], YF2
        arm(cv, hx0, hy0, R2, PAYER_PJ, -1, (-1.0, -1.7), (-.6, -1.35))
        if grab > 0:
            # hand travels to the phone, then lifts it in front of the chest
            loc_rest = ((rest[0] - hx0) / R2, (rest[1] - hy0) / R2)
            loc_up = (1.35, -2.25)
            hp = lerp2(lerp2((.7, -1.45), loc_rest, grab), loc_up, lift_)
            el = lerp2((1.15, -1.75), (1.6, -1.55), lift_)
            hpos = arm(cv, hx0, hy0, R2, PAYER_PJ, 1, el, hp, hand_r=0)
            if grab > .999:
                phone_upright(cv, hpos[0] + 6, hpos[1] - 34, .85, rot=-8, lit=1.0)
            hand(cv, hpos[0], hpos[1], .18 * R2, PAYER_PJ['skin'])
        else:
            arm(cv, hx0, hy0, R2, PAYER_PJ, 1, (1.0, -1.7), (.7, -1.45))
        cv.restore()

    # zzz while asleep
    if t2 < 2.4:
        za = 1 - prog(t2, 2.1, 2.4)
        for k in range(3):
            z = ((t2 * .45) + k / 3) % 1
            text(cv, 'z', 760 + z * 70 + k * 6, 1010 - z * 150, font('bold', 28 + z * 22), hexc((120, 116, 112)),
                 int(255 * math.sin(z * math.pi) * za))

    # sweat drop
    if lift_ > .7:
        d = prog(t2, 4.9, 6.2)
        hc = (PIV[0] - 3, PIV[1] - 2.75 * R2)
        x, y = hc[0] - .95 * R2, hc[1] - .35 * R2 + d * 24
        p = skia.Path()
        p.moveTo(x, y - 20)
        p.quadTo(x + 15, y + 2, x, y + 11)
        p.quadTo(x - 15, y + 2, x, y - 20)
        cv.drawPath(p, paint((250, 250, 250), int(255 * (1 - d * .4))))
        cv.drawPath(p, paint((150, 146, 142), int(255 * (1 - d * .4)), stroke=3))



# ---------------------------------------------------------------- frame
def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, [[("We've all been there.", INK)]], y0=128, size=78, t0=.05)
    sub = [[("Your friend pays for a round of drinks", INK)],
           [("or a meal, and then the next morning", INK)],
           [("the notification", OR), (" comes in.", INK)]]
    header_lines(cv, t, sub, y0=226, size=40, gap=56, t0=.35, stagger=.15, weight='med')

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
        z = 1 + .03 * ease(prog(t, T2, DUR))
        cv.translate(540, 900)
        cv.scale(z, z)
        cv.translate(-540, -900)
        cv.translate(600, 1300)
        cv.scale(1.13, 1.13)
        cv.translate(-600, -1300)
        zf = 1 + .3 * ease(prog(t, T2 + 4.5, T2 + 6.6))
        cv.translate(575, 1000)
        cv.scale(zf, zf)
        cv.translate(-575, -1000)
        bedroom(cv, max(t, T2))
        cv.restore()
        t2 = t - T2
        nk = eback(prog(t2, 1.65, 2.2))
        notification(cv, 540, 505 + 30 * (1 - min(1, nk)), nk)
        if wp < 1:
            cv.drawCircle(cx_, cy_, rad_, paint(OR, 255, stroke=8))
    cv.restore()


if __name__ == '__main__':
    run('weve_all_been_there', DUR, draw)
