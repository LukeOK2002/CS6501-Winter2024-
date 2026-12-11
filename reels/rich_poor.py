"""Slide 4 - "Revolut requests allow the rich to extract wealth from the poor." -> 72% figure."""
from mono import *

DUR = L(10.0, 8.0)       # the French edition is cut tighter
T_WIPE = 3.4
FLOOR = 1300

RICH = bw(dict(skin=(248, 206, 186), hair='#B9B2AA', style='buzz', top=(30, 30, 34)))
POOR = bw(dict(skin=(226, 186, 156), hair='#6A4E3A', style='curly', top=(128, 122, 88), pants=(86, 100, 124),
               shoes=(96, 72, 56)))
RX, RR = 372, 70          # rich man x, head radius
PX, PR = 790, 62          # poor man x, head radius
BAG = (RX - 118, 1196)    # money bag centre (rich man's left hand)
SENDS = [(.75, money(42.5)), (1.3, money(18)), (1.85, money(63.9)), (2.4, money(9.4)), (2.95, money(27))]


def zoom(t):
    return 1.27 + .04 * ease(prog(t, 0, T_WIPE + .7))


def cam(t, p):
    z = zoom(t)
    return 540 + (p[0] - 540) * z, FLOOR + (p[1] - FLOOR) * z


# ---------------------------------------------------------------- props
def coin_small(cv, x, y, r=17, spin=0.0, a=255):
    """Same orange € coin as everywhere else; it wobbles rather than flipping so the € always shows."""
    cv.save()
    cv.rotate(28 * math.sin(spin), x, y)
    coin(cv, x, y, 1, a, r=r)
    cv.restore()


def money_bag(cv, x, y, s=1.0):
    cv.save()
    cv.translate(x, y)
    cv.scale(s, s)
    body = skia.Path()
    body.moveTo(-20, -52)
    body.cubicTo(-70, -30, -78, 40, -50, 58)
    body.cubicTo(-20, 72, 20, 72, 50, 58)
    body.cubicTo(78, 40, 70, -30, 20, -52)
    body.close()
    drop_shadow(cv, body, 6, 8, 40)
    shaded(cv, body, (214, 186, 140), (186, 156, 110), dx=-8, dy=-6)
    neck = poly([(-24, -52), (24, -52), (34, -74), (-34, -74)])
    shaded(cv, neck, (202, 172, 126), (176, 146, 100), dx=-4, dy=0)
    cv.drawRRect(skia.RRect.MakeRectXY(R(-28, -58, 28, -48), 5, 5), paint((120, 86, 54)))
    coin(cv, 0, 12, 1, 255, r=30)
    cv.restore()


def phone_screen(cv, x, y, rot=0, lit=1.0):
    cv.save()
    cv.rotate(rot, x, y)
    if lit:
        glow(cv, x, y, 80, OR, 70 * lit, mid=1)
    shaded(cv, rrp(x - 24, y - 44, x + 24, y + 44, 9), (30, 30, 30), (14, 14, 14), dx=-4, dy=-4)
    cv.drawRRect(skia.RRect.MakeRectXY(R(x - 19, y - 37, x + 19, y + 37), 5, 5), paint((246, 246, 246)))
    cv.drawCircle(x, y - 6, 12, paint(OR))
    text(cv, '€', x, y - 6, font('bold', 15), '#ffffff')
    cv.drawRRect(skia.RRect.MakeRectXY(R(x - 12, y + 14, x + 12, y + 20), 3, 3), paint((196, 196, 196)))
    cv.restore()


# ---------------------------------------------------------------- rich man
def top_hat(cv, x, y, r, tilt=-8):
    cv.save()
    cv.rotate(tilt, x, y)
    crown = poly([(x - .62 * r, y - .78 * r), (x + .62 * r, y - .78 * r), (x + .7 * r, y - 2.45 * r), (x - .7 * r, y - 2.45 * r)])
    shaded(cv, crown, (34, 34, 34), (16, 16, 16), dx=-.12 * r, dy=0)
    cv.drawOval(R(x - .7 * r, y - 2.52 * r, x + .7 * r, y - 2.38 * r), paint((51, 51, 51)))
    cv.drawRect(R(x - .63 * r, y - 1.12 * r, x + .64 * r, y - .86 * r), paint((130, 34, 48)))
    shaded(cv, op(x - 1.12 * r, y - .92 * r, x + 1.12 * r, y - .64 * r), (34, 34, 34), (16, 16, 16), dx=0, dy=-.05 * r)
    cv.drawLine(x - .5 * r, y - 2.25 * r, x - .5 * r, y - 1.25 * r, paint('#ffffff', 40, stroke=.1 * r))
    cv.restore()


def mustache(cv, x, y, r, wig=0.0):
    p = skia.Path()
    my = y + .28 * r
    for s in (-1, 1):
        p.moveTo(x, my - .02 * r)
        p.cubicTo(x + s * .2 * r, my - .14 * r, x + s * .42 * r, my - .06 * r, x + s * .5 * r, my + (.0 + wig) * r)
        p.cubicTo(x + s * .62 * r, my + .08 * r, x + s * .72 * r, my - .05 * r, x + s * .68 * r, my - .16 * r)
        p.cubicTo(x + s * .76 * r, my + .1 * r, x + s * .5 * r, my + .16 * r, x + s * .32 * r, my + .1 * r)
        p.cubicTo(x + s * .18 * r, my + .06 * r, x + s * .06 * r, my + .08 * r, x, my + .06 * r)
        p.close()
    shaded(cv, p, (150, 146, 142), (118, 114, 110), dx=0, dy=-.03 * r)


COAT, COAT_D, SATIN = (46, 48, 66), (30, 31, 44), (20, 20, 28)


def cuff(cv, elbow, hand_p, r):
    """White shirt cuff just above the wrist of a coat sleeve."""
    dx, dy = hand_p[0] - elbow[0], hand_p[1] - elbow[1]
    d = math.hypot(dx, dy) or 1
    ux, uy = dx / d, dy / d
    a = (hand_p[0] - ux * .34 * r, hand_p[1] - uy * .34 * r)
    b = (hand_p[0] - ux * .16 * r, hand_p[1] - uy * .16 * r)
    cv.drawPath(poly([a, b], False), paint((246, 246, 244), stroke=.36 * r))


def rich_man(cv, t, laugh, phone_k):
    x, r = RX, RR
    bob = math.sin(t * 13) * 5 * laugh
    hy = FLOOR - 3.75 * r + bob

    def Q(dx, dy):
        return x + dx * r, hy + dy * r

    # tails of the coat hang behind the legs
    tails = poly([Q(-1.16, 2.55), Q(-1.02, 3.45), Q(-.6, 3.3), Q(0, 2.9), Q(.6, 3.3), Q(1.02, 3.45), Q(1.16, 2.55)])
    cv.drawPath(tails, paint(COAT_D))
    # legs + shoes
    for s in (-1, 1):
        shaded(cv, rrp(x + s * .42 * r - .24 * r, FLOOR - 1.1 * r, x + s * .42 * r + .24 * r, FLOOR - .1 * r, .12 * r), (40, 40, 44),
               dx=-.06 * r, dy=0)
        sh = op(x + s * .48 * r - .36 * r, FLOOR - .26 * r, x + s * .48 * r + .36 * r, FLOOR + .03 * r)
        shaded(cv, sh, (22, 22, 22), dx=-.05 * r, dy=-.06 * r)
        cv.drawOval(R(x + s * .48 * r - .2 * r, FLOOR - .22 * r, x + s * .48 * r, FLOOR - .14 * r), paint('#ffffff', 70))
    # coat body: shoulders, then out around the belly, in to the waist
    body = skia.Path()
    body.moveTo(*Q(-.5, .74))
    body.quadTo(*Q(-.92, .76), *Q(-1.18, .95))
    body.cubicTo(*Q(-1.48, 1.12), *Q(-1.62, 1.5), *Q(-1.58, 1.9))
    body.cubicTo(*Q(-1.55, 2.4), *Q(-1.42, 2.8), *Q(-1.12, 2.95))
    body.lineTo(*Q(1.12, 2.95))
    body.cubicTo(*Q(1.42, 2.8), *Q(1.55, 2.4), *Q(1.58, 1.9))
    body.cubicTo(*Q(1.62, 1.5), *Q(1.48, 1.12), *Q(1.18, .95))
    body.quadTo(*Q(.92, .76), *Q(.5, .74))
    body.close()
    shaded(cv, body, COAT, COAT_D, dx=-.14 * r, dy=-.06 * r)
    # waistcoat belly
    bel = op(x - 1.12 * r, hy + .72 * r + bob * .3, x + 1.12 * r, FLOOR - .84 * r)
    shaded(cv, bel, (136, 36, 52), (100, 24, 38), dx=-.12 * r, dy=-.12 * r)
    # shirt front + buttons
    cv.save()
    cv.clipPath(bel, skia.ClipOp.kIntersect, True)
    cv.drawPath(poly([Q(-.34, .7), Q(.34, .7), Q(0, 1.65)]), paint((246, 246, 246)))
    cv.restore()
    for k in range(4):
        cv.drawCircle(x, hy + 1.85 * r + k * .3 * r, .06 * r, paint((57, 57, 57)))
    # watch chain
    ch = skia.Path()
    ch.moveTo(x, hy + 2.0 * r)
    ch.quadTo(x + .5 * r, hy + 2.45 * r, x + .85 * r, hy + 1.95 * r)
    cv.drawPath(ch, paint((222, 180, 84), stroke=.045 * r))
    # open coat fronts curve away over the sides of the belly
    for s in (-1, 1):
        pn = skia.Path()
        pn.moveTo(*Q(s * .62, 1.5))
        pn.cubicTo(*Q(s * .98, 1.85), *Q(s * 1.04, 2.45), *Q(s * .9, 2.95))
        pn.lineTo(*Q(s * 1.12, 2.95))
        pn.cubicTo(*Q(s * 1.42, 2.8), *Q(s * 1.55, 2.4), *Q(s * 1.58, 1.9))
        pn.cubicTo(*Q(s * 1.62, 1.5), *Q(s * 1.48, 1.12), *Q(s * 1.18, .95))
        pn.close()
        shaded(cv, pn, COAT, COAT_D, dx=-.1 * r * s, dy=-.04 * r)
        edge = skia.Path()
        edge.moveTo(*Q(s * .62, 1.5))
        edge.cubicTo(*Q(s * .98, 1.85), *Q(s * 1.04, 2.45), *Q(s * .9, 2.95))
        cv.drawPath(edge, paint(COAT_D, stroke=.05 * r))
        # two coat buttons on each front
        for by_ in (2.2, 2.55):
            bx_ = 1.07 if by_ < 2.4 else 1.05
            cv.drawCircle(*Q(s * bx_, by_), .055 * r, paint((70, 72, 92)))
        # satin peaked lapels
        lp = poly([Q(s * .3, .72), Q(s * .9, .82), Q(s * 1.12, .98), Q(s * .98, 1.08), Q(s * 1.02, 1.16),
                   Q(s * .64, 1.6), Q(s * .34, .98)])
        cv.drawPath(lp, paint(SATIN))
        cv.drawPath(poly([Q(s * 1.0, 1.2), Q(s * .66, 1.56)], False), paint('#ffffff', 45, stroke=.04 * r))
    # white pocket square on the breast
    cv.drawPath(poly([Q(-1.3, 1.36), Q(-1.06, 1.33), Q(-1.12, 1.2), Q(-1.2, 1.26)]), paint((246, 246, 244)))
    cv.drawPath(poly([Q(-1.34, 1.36), Q(-1.03, 1.33)], False), paint(COAT_D, stroke=.04 * r))
    # head (double chin first)
    cv.drawOval(R(x - .62 * r, hy + .55 * r, x + .62 * r, hy + 1.05 * r), paint(dark(RICH['skin'], .12)))
    f = dict(eyes='happy' if laugh > .4 else 'open', squint=.35, mouth=1, mopen=.75 * laugh,
             brows=((10, .05), (-6, .12)), look=(1, 0), blush=.9)
    head_group(cv, x, hy, r, RICH, f)
    mustache(cv, x, hy, r, wig=.04 * math.sin(t * 13) * laugh)
    # monocle on his right eye (screen right)
    mx, my = x + .34 * r, hy + .06 * r
    cv.drawCircle(mx, my, .23 * r, paint('#ffffff', 55))
    cv.drawCircle(mx, my, .23 * r, paint((222, 180, 84), stroke=.06 * r))
    chn = skia.Path()
    chn.moveTo(mx + .2 * r, my + .12 * r)
    chn.quadTo(mx + .55 * r, my + .9 * r, mx + .1 * r, hy + 1.2 * r)
    cv.drawPath(chn, paint((222, 180, 84), stroke=.03 * r))
    # bow tie
    bx, by = x, hy + .95 * r
    bt = poly([(bx, by), (bx - .24 * r, by - .12 * r), (bx - .24 * r, by + .12 * r)])
    bt.addPath(poly([(bx, by), (bx + .24 * r, by - .12 * r), (bx + .24 * r, by + .12 * r)]))
    cv.drawPath(bt, paint(INK))
    top_hat(cv, x - .05 * r, hy, r, tilt=-8 + 3 * math.sin(t * 13) * laugh)
    # arms in coat sleeves: left grips the money bag, right holds the phone out
    sl = (x - 1.25 * r, hy + 1.2 * r)
    el_l = (x - 1.6 * r, hy + 2.0 * r)
    hd_l = (BAG[0] + 12, BAG[1] - 66)
    kz._arm(cv, [sl, el_l, hd_l], COAT, .4 * r)
    cuff(cv, el_l, hd_l, r)
    hand(cv, hd_l[0], hd_l[1], .2 * r, RICH['skin'])
    sr = (x + 1.2 * r, hy + 1.2 * r)
    ph = lerp2((x + 1.5 * r, hy + 2.4 * r), (x + 2.1 * r, hy + 1.1 * r), phone_k)
    el_r = lerp2((x + 1.6 * r, hy + 2.0 * r), (x + 1.75 * r, hy + 1.85 * r), phone_k)
    kz._arm(cv, [sr, el_r, ph], COAT, .4 * r)
    cuff(cv, el_r, ph, r)
    return ph


# ---------------------------------------------------------------- poor man
def poor_man(cv, t, slump, drain):
    x, r = PX, PR
    f = dict(eyes='open', squint=.45, mouth=-.7, brows=((-22, -.02), (-22, -.02)), look=(-1, .3), blush=0)
    if drain > .6:
        f.update(wavy=True)
    tilt = 4 + 4 * slump
    # wallet hand position (held out toward the rich man)
    wh = lerp2((-1.15, -2.0), (-1.3, -2.25), drain)
    person(cv, x, FLOOR, r, POOR, dict(legs='stand', tilt=tilt, face=f, lift=.12 * slump))
    U = U_(x, FLOOR, r)
    hc = U((0, -3.85 + .12 * slump))
    # under-eye bags + stubble (rotated with the head tilt)
    cv.save()
    cv.rotate(tilt, hc[0], hc[1] + 1.1 * r)
    for s in (-1, 1):
        p = skia.Path()
        ex = hc[0] + s * .34 * r - .07 * r
        p.moveTo(ex - .07 * r, hc[1] + .22 * r)
        p.quadTo(ex + .03 * r, hc[1] + .3 * r, ex + .17 * r, hc[1] + .22 * r)
        cv.drawPath(p, paint((170, 130, 120), stroke=.04 * r))
    # stubble: staggered rows that follow the round jaw, clipped to the face
    cv.save()
    cv.clipPath(cp(hc[0], hc[1], .97 * r), skia.ClipOp.kIntersect, True)
    mx_, my_ = hc[0], hc[1] + .41 * r
    for row, rad in enumerate((.64, .73, .82, .91)):
        a0, a1 = math.radians(30 + row * 3), math.radians(150 - row * 3)
        n = int(6 + rad * 11)
        for k in range(n):
            a = a0 + (a1 - a0) * (k + .5 * (row % 2)) / n
            jr = rad + .02 * math.sin(k * 2.3 + row)
            x = hc[0] + math.cos(a) * jr * r
            y = hc[1] + math.sin(a) * jr * r
            if math.hypot(x - mx_, (y - my_) * 1.4) < .27 * r:
                continue
            cv.drawCircle(x, y, .02 * r, paint((96, 76, 62), 175))
    # upper lip: a short arc concentric with the face, just above the mouth
    for k in range(7):
        a = math.radians(66 + k * 8)
        cv.drawCircle(hc[0] + math.cos(a) * .29 * r, hc[1] + math.sin(a) * .29 * r, .018 * r, paint((96, 76, 62), 150))
    cv.restore()
    cv.restore()
    # frayed hem along the bottom of his top (the top ends at the waistband, y = -1.32)
    hem = skia.Path()
    hem.moveTo(*U((-.68, -1.36)))
    n = 8
    for k in range(n):
        x0_, x1_ = -.68 + k * 1.36 / n, -.68 + (k + 1) * 1.36 / n
        hem.lineTo(*U(((x0_ + x1_) / 2, -1.36 + (.17 if k % 2 == 0 else .1))))
        hem.lineTo(*U((x1_, -1.36)))
    hem.close()
    cv.drawPath(hem, paint(dark(POOR['top'], .08)))
    for (px, py, w, h, c) in [(-.5, -2.25, .32, .3, (176, 146, 104)), (.16, -1.78, .36, .28, (92, 108, 136))]:
        cv.save()
        cv.rotate(tilt * .5, *U((0, -1.0)))
        rct = R(*U((px, py)), *U((px + w, py + h)))
        cv.drawRect(rct, paint(c))
        pt = paint((57, 57, 57), 200, stroke=2)
        pt.setPathEffect(skia.DashPathEffect.Make([5, 4], 0))
        cv.drawRect(R(rct.left() + 3, rct.top() + 3, rct.right() - 3, rct.bottom() - 3), pt)
        cv.restore()
    # knee patch
    cv.drawRect(R(*U((.14, -.85)), *U((.46, -.6))), paint((150, 120, 84)))
    # arms: one hangs, the other holds an open wallet out
    arm(cv, x, FLOOR, r, POOR, 1, (.95, -1.9), (.85 + .05 * slump, -1.25))
    hp = arm(cv, x, FLOOR, r, POOR, -1, (-1.0, -1.75), wh, hand_r=0)
    # wallet
    wx, wy = hp
    cv.save()
    cv.rotate(-14 - 10 * drain, wx, wy)
    shaded(cv, rrp(wx - 40, wy - 24, wx + 40, wy + 16, 6), (110, 76, 52), (80, 54, 36), dx=-4, dy=-4)
    cv.drawRect(R(wx - 34, wy - 30, wx + 34, wy - 18), paint((80, 54, 36)))
    cv.restore()
    hand(cv, wx + 10, wy + 10, .18 * r, POOR['skin'])
    return hp


# ---------------------------------------------------------------- scenes
def scene(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(236, 232, 227), (222, 216, 209)])))
    # spotlight on the rich side, dimmer on the poor side
    glow(cv, RX, 980, 520, (255, 252, 246), 160, mid=1)
    cv.drawRect(R(l, FLOOR, rr, b), paint((210, 203, 195)))
    cv.drawRect(R(l, FLOOR, rr, FLOOR + 5), paint((192, 185, 177)))
    z = zoom(t)
    cv.save()
    cv.translate(540, FLOOR)
    cv.scale(z, z)
    cv.translate(-540, -FLOOR)
    for x, w in ((RX, 190), (PX, 120)):
        cv.drawOval(R(x - w, FLOOR - 14, x + w, FLOOR + 16), paint(INK, 40, blur=8))

    pop = eback(prog(t, 0, .5))
    phone_k = ease(prog(t, .4, .9))
    laugh = ease(prog(t, .95, 1.4))
    drain = prog(t, .95, 3.0)
    slump = ease(drain)

    # coins in flight (behind the characters' heads? no - in front, over everything)
    coins = []
    N = 9
    for i in range(N):
        t0 = 1.0 + i * .2
        k = prog(t, t0, t0 + .75)
        if 0 < k < 1:
            coins.append((i, k))
    collected = sum(1 for i in range(N) if t > 1.0 + i * .2 + .75)

    cv.save()
    cv.translate(PX, FLOOR)
    cv.scale(pop, pop)
    cv.translate(-PX, -FLOOR)
    wallet = poor_man(cv, t, slump, drain)
    cv.restore()

    cv.save()
    cv.translate(RX, FLOOR)
    cv.scale(pop, pop)
    cv.translate(-RX, -FLOOR)
    bag_s = 1 + .03 * collected + .06 * math.sin(math.pi * prog(t, 1.0 + (collected - 1) * .2 + .75, 1.0 + (collected - 1) * .2 + .95)) if collected else 1
    money_bag(cv, BAG[0], BAG[1], bag_s)
    tap = sum(math.sin(math.pi * prog(t, ts - .12, ts + .08)) for ts, _ in SENDS)
    ph = rich_man(cv, t, laugh, phone_k)
    ph = (ph[0], ph[1] + 8 * tap)
    cam_phone = (ph[0] + 4, ph[1] - 30)
    if phone_k > 0:
        phone_screen(cv, ph[0] + 4, ph[1] - 30, rot=12, lit=phone_k)
        hand(cv, ph[0], ph[1], .2 * RR, RICH['skin'])
    cv.restore()

    # a stream of payment requests fired off from his phone, each new one pushing the last up
    for j, (ts, amt) in enumerate(SENDS):
        rk = prog(t, ts, ts + .4)
        if rk <= 0:
            continue
        newer = sum(1 for ts2, _ in SENDS[j + 1:] if t >= ts2 - .22)
        rise = sum(ease(prog(t, ts2 - .22, ts2 + .1)) for ts2, _ in SENDS[j + 1:])   # make room before the next pops
        fade = 1 - prog(rise, 2.55, 2.95)
        if fade <= 0:
            continue
        bx, by = 600, 905 - 92 * rise
        sc = eback(rk) * (1 - .08 * min(rise, 2))
        cv.save()
        cv.translate(bx, by)
        cv.scale(sc, sc)
        cv.saveLayerAlpha(None, int(255 * fade))
        bub = rrp(-120, -40, 120, 40, 40)
        drop_shadow(cv, bub, 6, 10, 40)
        if newer == 0:
            cv.drawPath(poly([(-60, 30), (-95, 75), (-20, 36)]), paint('#ffffff'))
        cv.drawPath(bub, paint('#ffffff'))
        coin(cv, -80, 0, 1, 255, r=24)
        text(cv, L('Request', 'Demande'), -44, -12, font('med', 20), hexc(MUTED), anchor='l')
        text(cv, amt, -44, 14, font('bold', 28), hexc(INK), anchor='l')
        cv.restore()
        cv.restore()
    # "sent" pulse at the phone each time
    if phone_k > 0:
        for ts, _ in SENDS:
            pk = prog(t, ts - .05, ts + .4)
            if 0 < pk < 1:
                px_, py_ = cam_phone
                cv.drawCircle(px_, py_, 30 + 50 * eout(pk), paint(OR, int(200 * (1 - pk)), stroke=4))

    for i, k in coins:
        sx, sy = wallet[0], wallet[1] - 30
        ex, ey = BAG[0], BAG[1] - 70
        cx, cy = (sx + ex) / 2 + 30, 160 - 20 * (i % 3)
        e = ease(k)
        x = (1 - e) ** 2 * sx + 2 * (1 - e) * e * cx + e * e * ex
        y = (1 - e) ** 2 * sy + 2 * (1 - e) * e * cy + e * e * ey
        coin_small(cv, x, y, 19, spin=t * 9 + i, a=255 * min(1, (1 - k) * 8))

    # sweat on the poor man
    if drain > .3:
        d = (t * .8) % 1
        x, y = PX + 1.05 * PR, FLOOR - 4.0 * PR + d * 40
        p = skia.Path()
        p.moveTo(x, y - 18)
        p.quadTo(x + 13, y + 2, x, y + 10)
        p.quadTo(x - 13, y + 2, x, y - 18)
        cv.drawPath(p, paint((250, 250, 250), int(230 * (1 - d))))
        cv.drawPath(p, paint((150, 146, 142), int(230 * (1 - d)), stroke=3))
    cv.restore()


def figure(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(244, 241, 237), (232, 228, 223)])))
    k = prog(t, T_WIPE + .5, T_WIPE + 2.0)
    v = 72 * eout(k)
    cx, cy, rad_ = 540, 845, 290
    ta = eout(prog(t, T_WIPE + .3, T_WIPE + .8))
    cv.drawCircle(cx, cy, rad_, paint((214, 208, 201), int(255 * ta), stroke=30))
    if k > 0:
        p = skia.Path()
        p.addArc(R(cx - rad_, cy - rad_, cx + rad_, cy + rad_), -90, 360 * v / 100)
        cv.drawPath(p, paint(OR, stroke=30))
        ang = math.radians(-90 + 360 * v / 100)
        cv.drawCircle(cx + math.cos(ang) * rad_, cy + math.sin(ang) * rad_, 21, paint('#ffffff'))
        cv.drawCircle(cx + math.cos(ang) * rad_, cy + math.sin(ang) * rad_, 13, paint(OR))
    pk = eback(prog(t, T_WIPE + .4, T_WIPE + .9))
    if pk > 0:
        cv.save()
        cv.translate(cx, cy)
        cv.scale(pk, pk)
        f = font('bold', 230)
        s = f'{round(v)}'
        w1 = f.measureText(s)
        f2 = font('bold', 130)
        w2 = f2.measureText('%')
        x0 = -(w1 + w2) / 2
        text(cv, s, x0, 0, f, hexc(OR), anchor='l')
        text(cv, '%', x0 + w1 + 4, 38, f2, hexc(OR), anchor='l')
        cv.restore()
    la = eout(prog(t, T_WIPE + 1.6, T_WIPE + 2.2))
    BOLD = L('wealthiest person', 'la plus aisée')
    lines = L([[('of Revolut requests come from', INK)], [('the ', INK), (BOLD, INK), (' in the group.', INK)]],
              [[('des demandes Lydia viennent de', INK)], [('la personne ', INK), (BOLD, INK), (' du groupe.', INK)]])
    for i, segs in enumerate(lines):
        f = font('semi', 40)
        total = sum(font('bold' if s == BOLD else 'semi', 40).measureText(s) for s, _ in segs)
        x = 540 - total / 2
        y = 1222 + i * 56 + 12 * (1 - la)
        for s, c in segs:
            ff = font('bold' if s == BOLD else 'semi', 40)
            x += text(cv, s, x, y, ff, hexc(c), int(255 * la), anchor='l')


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, L([[("Revolut requests allow the rich", INK)],
                           [("to ", INK), ("extract wealth", OR), (" from the poor.", INK)]],
                          [[("Avec Lydia, les riches", INK)],
                           [("ponctionnent", OR), (" les pauvres.", INK)]]), y0=150, size=60, gap=80)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    wp = ease(prog(t, T_WIPE, T_WIPE + .7))
    if wp < 1:
        scene(cv, t)
    if wp > 0:
        cv.save()
        rad_ = 1350 * wp
        ox, oy = cam(T_WIPE, (BAG[0], BAG[1] - 20))
        cv.clipPath(cp(ox, oy, rad_), skia.ClipOp.kIntersect, True)
        figure(cv, t)
        cv.restore()
        if wp < 1:
            cv.drawCircle(ox, oy, rad_, paint(OR, stroke=8))
    cv.restore()


if __name__ == '__main__':
    run('rich_poor', DUR, draw)
