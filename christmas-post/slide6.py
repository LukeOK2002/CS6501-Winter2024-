"""Slide 6: children burn a straw effigy of Santa. Kurzgesagt-style, in the carousel's reds.

  KZ=<kurzgesagt-reel skill>/scripts python3 slide6.py              -> out/christmas-06-effigy.mp4 + .png
  KZ=... STILLS=0,2.5,8 python3 slide6.py /tmp/dir                  -> stills only
"""
import math, os, random, subprocess, sys
sys.path.insert(0, os.environ['KZ'])
import kz
kz.H = 1440                                             # the toolkit defaults to 1920 tall reels
kz.dark = lambda c, f=.2: kz.mix(c, (44, 6, 14), f)     # shade towards maroon, not purple
kz.INK = (50, 10, 16)
from kz import *
H = 1440
dark = kz.dark

NAME, DUR = 'christmas-06-effigy', 11.0
TITLE = ['There have even been', 'reports of children', 'burning effigies', 'of Santa.']
BG, FILL, DIM, LINE = '#3a0f13', '#66201f', '#a53a37', '#ff5f57'
CREAM, STRAW, SACK, CHAR = '#ffdccd', '#f7a184', '#dc8a78', '#2a090c'
EX = 540                                                # effigy / bonfire centre
T_THROW, T_LAND, T_HAT = 1.5, 2.3, 7.1

rs = random.Random(5)


def fire_level(t):
    return ease(prog(t, T_LAND, T_LAND + 1.7))


def flicker(t):
    return 1 + .07 * math.sin(t * 13) + .05 * math.sin(t * 23 + 1)


# ---------------------------------------------------------------- fire
def tongue(x, y, w, h, ph, t):
    h *= 1 + .12 * math.sin(t * 9 + ph) + .07 * math.sin(t * 15 + ph * 2)
    left, right = [], []
    for i in range(17):
        q = i / 16
        half = w / 2 * (1 - q) ** .9 * (1 + .9 * q) * min(1, .6 + q * 3)
        mid = x + w * .34 * q ** 1.3 * math.sin(t * 6.5 + ph - q * 3.2)
        left.append((mid - half, y - h * q))
        right.append((mid + half, y - h * q))
    return left + right[::-1]


def flames(cv, t, spec, lv, layers):
    for color, kw, kh in layers:
        p = skia.Path()
        for i, (dx, by, w, h, delay) in enumerate(spec):
            g = clamp(lv * 1.6 - delay)
            if g > .02:
                p.addPath(poly(tongue(EX + dx, by, w * kw * (.5 + .5 * g), h * kh * g, i * 1.7, t)))
        cv.drawPath(p, paint(color))


BACK = [(-150, 1190, 120, 250, .1), (152, 1190, 120, 270, .15), (-92, 1190, 160, 420, .25), (96, 1190, 160, 440, .3),
        (-44, 1190, 180, 560, .45), (46, 1190, 180, 540, .5), (0, 1190, 210, 640, .55)]
FRONT = [(-158, 1200, 80, 130, 0), (-104, 1200, 100, 200, .1), (-50, 1200, 104, 170, .05), (4, 1200, 116, 230, 0), (62, 1200, 104, 176, .08),
         (112, 1200, 100, 210, .12), (164, 1200, 80, 130, .05)]
ON_BODY = [(-150, 770, 44, 90, .85), (-96, 772, 40, 70, .75), (140, 770, 44, 96, .8), (-40, 1000, 54, 120, .5), (40, 1010, 54, 130, .45), (62, 850, 40, 90, .7), (-60, 880, 40, 84, .65)]


# ---------------------------------------------------------------- backdrop
def ridge(y, amp, ph):
    return lambda x: y + amp * math.sin(x * .0046 + ph) + amp * .4 * math.sin(x * .011 + ph * 2)


FAR, NEAR = ridge(850, 34, 1.0), ridge(985, 26, 3.4)
FAR_FIRES = [(118, FAR, 7.6, .8), (322, FAR, 8.7, .62), (772, FAR, 8.2, .66), (958, FAR, 7.3, .85), (872, FAR, 9.2, .5), (222, FAR, 9.0, .5)]


def hill(cv, f, top, bottom, depth=420):
    pts = [(-150, 1700)] + [(x, f(x)) for x in range(-150, W + 151, 15)] + [(W + 150, 1700)]
    y = min(p[1] for p in pts)
    cv.drawPath(poly(pts), paint(shader=lin(0, y, 0, y + depth, [top, bottom])))


def house(cv, x, f, s, c, t, k):
    y = f(x) + 8 * s
    body = rrp(x - 34 * s, y - 58 * s, x + 34 * s, y + 14, 3)
    shaded(cv, body, c, dx=-8 * s, dy=0)
    cv.drawPath(poly([(x - 44 * s, y - 55 * s), (x, y - 96 * s), (x + 44 * s, y - 55 * s)]), paint(dark(c, .45)))
    cv.drawPath(rrp(x + 14 * s, y - 98 * s, x + 26 * s, y - 66 * s, 2), paint(dark(c, .45)))
    for i in (-1, 1):
        wx = x + i * 15 * s
        glow(cv, wx, y - 32 * s, 34 * s, LINE, 60, mid=1)
        cv.drawPath(rrp(wx - 8 * s, y - 42 * s, wx + 8 * s, y - 22 * s, 3 * s), paint('#ff9c82' if (k + i) % 3 else '#c94c45'))


def far_fire(cv, t, x, f, t0, s):
    g = eback(prog(t, t0, t0 + .6))
    y = f(x) + 4
    if t < t0 - .9:
        return
    pop = eback(prog(t, t0 - .9, t0 - .4))              # the little effigy pops up, then goes up in flames
    cv.save(); cv.translate(x, y); cv.scale(s, s * pop)
    glow(cv, 0, -50, 150 * g, LINE, 150 * flicker(t + x), mid=1)
    cv.drawPath(poly([(0, 0), (0, -92)], False), paint('#1d0609', stroke=6))
    cv.drawPath(poly([(-28, -62), (28, -62)], False), paint('#d33c39', stroke=12))
    cv.drawPath(rrp(-13, -68, 13, -28, 8), paint('#d33c39'))
    cv.drawCircle(0, -78, 11, paint(CREAM)); cv.drawPath(poly([(-12, -82), (12, -82), (9, -108)]), paint('#d33c39'))
    if t > t0:
        for c, k in ((LINE, 1), ('#ffb295', .55)):
            for i, dx in enumerate((-18, 18, 0)):
                cv.drawPath(poly(tongue(dx, 4, 34 * k, (62 + 34 * (i == 2)) * k * g, i * 2 + x, t)), paint(c))
    cv.restore()


SMOKE = [(rs.uniform(-70, 70), rs.uniform(0, 1), rs.uniform(46, 100), rs.uniform(0, 6)) for _ in range(16)]
EMBERS = [(rs.uniform(-190, 190), rs.uniform(0, 1), rs.uniform(2.5, 6.5), rs.uniform(0, 6), rs.uniform(2.2, 3.8)) for _ in range(60)]


def backdrop(cv, t, lv):
    cv.drawRect(R(-200, -200, W + 200, H + 200), paint(shader=lin(0, 0, 0, 1000, [BG, mix(BG, '#7a2523', .55 + .25 * lv)])))
    stars(cv, t, ymax=800, a=.55, n=150)
    glow(cv, EX, 860, 640, LINE, 120 * lv * flicker(t), mid=1)
    hill(cv, FAR, '#6a1f21', '#4a1518')
    for i, (x, s) in enumerate(((44, .62), (190, .5), (428, .5), (662, .5), (1040, .6))):
        house(cv, x, FAR, s, '#561a1c', t, i)
    for x, f, t0, s in FAR_FIRES:
        far_fire(cv, t, x, f, t0, s)
    hill(cv, NEAR, '#541719', '#340d10')
    for i, (x, s) in enumerate(((92, 1.15), (985, 1.2), (276, .9), (800, .92))):
        house(cv, x, NEAR, s, '#471416', t, i + 1)
    g = op(-420, 1120, W + 420, 2100)
    cv.drawPath(g, paint(shader=lin(0, 1120, 0, 1440, [mix('#6d2122', '#8f2e2b', lv), '#2a0a0d'])))
    cv.save(); cv.clipPath(g, skia.ClipOp.kIntersect, True)
    cv.translate(EX, 1200); cv.scale(1, .3)
    glow(cv, 0, 0, 620, '#ff8a6c', 170 * lv * flicker(t), mid=1)
    cv.restore()


# ---------------------------------------------------------------- the effigy
def straw(cv, x, y, ang, n, ln, c):
    for i in range(n):
        a = math.radians(ang + (i - (n - 1) / 2) * 13)
        l = ln * (.8 + .35 * ((i * 7) % 3) / 2)
        cv.drawPath(poly([(x, y), (x + l * math.cos(a), y + l * math.sin(a))], False), paint(c if i % 2 else dark(c, .22), stroke=6))


def button(cv, x, y, r, c):
    shaded(cv, cp(x, y, r), c, dx=-2, dy=-2)
    for d in (-1, 1):
        cv.drawCircle(x + d * r * .32, y, r * .15, paint(CREAM))


def santa_hat(cv, burn):
    """Origin at the middle of the brim."""
    red = mix('#e33d3b', CHAR, burn)
    p = skia.Path()
    p.moveTo(-60, 2); p.cubicTo(-56, -70, -14, -112, 34, -106); p.cubicTo(76, -100, 98, -62, 96, -18)
    p.cubicTo(82, -46, 66, -52, 54, -48); p.lineTo(60, 2); p.close()
    shaded(cv, p, red, dx=-9, dy=-7)
    shaded(cv, rrp(-70, -16, 70, 18, 17), mix(CREAM, '#5b2a28', burn), dx=-3, dy=-7)
    shaded(cv, cp(97, -8, 19), mix(CREAM, '#5b2a28', burn), dx=-4, dy=-5)


def effigy(cv, t):
    burn = .42 * ease(prog(t, 4.0, 9.5))              # coat and trousers scorch; the sack face only singes
    scorch = lambda c: mix(c, CHAR, burn)
    singe = lambda c: mix(c, '#a8453c', burn * .5)
    wood, red, trim, st = '#7a2e2a', scorch('#e33d3b'), singe(CREAM), singe(STRAW)
    sway = 1.3 * math.sin(t * 1.7) + 7 * ease(prog(t, 5.2, 9))
    shaded(cv, rrp(EX - 13, 600, EX + 13, 1180, 6), wood, dx=-6, dy=0)
    cv.save(); cv.rotate(sway, EX, 900)
    shaded(cv, rrp(EX - 205, 750, EX + 205, 770, 8), wood, dx=0, dy=-5)
    # legs
    for s in (-1, 1):
        cv.save(); cv.rotate(s * -4 + 2.5 * math.sin(t * 2.3 + s), EX + s * 34, 930)
        straw(cv, EX + s * 38, 1030, 90, 6, 40, st)
        shaded(cv, rrp(EX + s * 36 - 31, 900, EX + s * 36 + 31, 1036, 18), red, dx=-9, dy=0)
        shaded(cv, rrp(EX + s * 36 - 36, 1012, EX + s * 36 + 36, 1040, 13), trim, dx=0, dy=-6)
        cv.restore()
    # arms lashed to the crossbar
    for s in (-1, 1):
        straw(cv, EX + s * 178, 762, 0 if s > 0 else 180, 6, 44, st)
        p = poly([(EX + s * 56, 726), (EX + s * 176, 736), (EX + s * 176, 790), (EX + s * 60, 806)])
        shaded(cv, p, red, dx=-4, dy=-10)
        shaded(cv, rrp(min(EX + s * 158, EX + s * 188), 728, max(EX + s * 158, EX + s * 188), 798, 13), trim, dx=-6, dy=-4)
        cv.drawPath(poly([(EX + s * 118, 731), (EX + s * 122, 796)], False), paint(scorch('#b5695a'), stroke=8))
    # coat
    p = skia.Path()
    p.moveTo(EX - 70, 722); p.quadTo(EX, 700, EX + 70, 722)
    p.cubicTo(EX + 122, 800, EX + 122, 880, EX + 98, 948); p.lineTo(EX - 98, 948); p.cubicTo(EX - 122, 880, EX - 122, 800, EX - 70, 722); p.close()
    shaded(cv, p, red, dx=-20, dy=-8)
    cv.save(); cv.clipPath(p, skia.ClipOp.kIntersect, True)
    cv.drawRect(R(EX - 15, 700, EX + 15, 960), paint(trim))
    cv.drawRect(R(EX - 130, 858, EX + 130, 888), paint('#3a0d10'))
    cv.restore()
    cv.drawPath(rrp(EX - 25, 852, EX + 25, 894, 8), paint(scorch('#ff9c82'), stroke=8))
    shaded(cv, rrp(EX - 106, 932, EX + 106, 964, 16), trim, dx=0, dy=-7)
    # patch with stitches
    cv.save(); cv.rotate(-10, EX - 58, 815)
    cv.drawPath(rrp(EX - 80, 795, EX - 38, 835, 5), paint(scorch('#b52f31')))
    cv.drawPath(rrp(EX - 80, 795, EX - 38, 835, 5), paint(scorch(STRAW), stroke=3, cap='butt'))
    cv.restore()
    # sack head
    hy = 652
    straw(cv, EX, 712, 90, 9, 34, st)
    shaded(cv, op(EX - 66, hy - 64, EX + 66, hy + 66), singe(SACK), dx=-11, dy=-8)
    b = skia.Path()
    for x, y, r in ((-52, 14, 23), (-44, 44, 26), (-18, 62, 28), (18, 62, 28), (44, 44, 26), (52, 14, 23), (0, 46, 30)):
        b.addCircle(EX + x, hy + y, r)
    shaded(cv, b, trim, dx=-6, dy=-7)
    for s in (-1, 1):                                   # moustache
        cv.save(); cv.rotate(s * 14, EX + s * 20, hy + 22)
        shaded(cv, op(EX + s * 20 - 27, hy + 11, EX + s * 20 + 27, hy + 35), mix(trim, '#ffffff', .25 * (1 - burn)), dx=-3, dy=-5)
        cv.restore()
    mouth = [(EX - 20 + i * 8, hy + 47 + (4 if i % 2 else -3)) for i in range(6)]
    cv.drawPath(poly(mouth, False), paint('#4a1215', stroke=4))
    cv.drawCircle(EX, hy + 10, 12, paint(scorch('#ff6a60')))
    button(cv, EX + 26, hy - 13, 13, '#4a1215')
    for a, c in ((-1, 1), (1, 1)):                      # the other eye is a stitched cross
        cv.drawPath(poly([(EX - 26 - 10, hy - 13 - 10 * a), (EX - 26 + 10, hy - 13 + 10 * a)], False), paint('#4a1215', stroke=6))
    if t < T_HAT:
        cv.save(); cv.translate(EX, hy - 44); cv.rotate(-4 + 5 * prog(t, T_HAT - .5, T_HAT) * math.sin(t * 40)); santa_hat(cv, burn); cv.restore()
    else:                                               # bald sack tied with string
        straw(cv, EX, hy - 62, -90, 5, 30, st)
    cv.restore()


def falling_hat(cv, t):
    s = t - T_HAT
    if s < 0 or s > 1.4:
        return
    x, y = EX + 20 + 150 * s, 612 - 330 * s + 560 * s * s
    if y < 1150:
        cv.save(); cv.translate(x, y); cv.rotate(-4 + 170 * s); cv.scale(1 - .15 * s, 1 - .15 * s); santa_hat(cv, .3)
        cv.restore()


def pyre(cv):
    logs = [(-190, 1206, 130, 1120), (190, 1206, -130, 1120), (-130, 1212, 60, 1070), (130, 1212, -60, 1070), (-210, 1214, 210, 1206), (-60, 1216, 24, 1080), (70, 1216, -20, 1090)]
    for i, (x0, y0, x1, y1) in enumerate(logs):
        c = ('#7d2f2a', '#91392f', '#6d2725')[i % 3]
        cv.drawPath(poly([(EX + x0, y0 + 4), (EX + x1, y1 + 4)], False), paint(dark(c, .45), stroke=34))
        cv.drawPath(poly([(EX + x0, y0 - 3), (EX + x1, y1 - 3)], False), paint(c, stroke=26))
        cv.drawCircle(EX + x1, y1, 12, paint(STRAW)); cv.drawCircle(EX + x1, y1, 6, paint('#b5695a'))


# ---------------------------------------------------------------- children
def kid(skin, hair, style, top, scarf, **k):
    return dict(skin=hx(skin), hair=hair, style=style, top=top, pants='#4a1518', shoes='#210709', brow=dark(hair, .4), scarf=scarf, **k)


KIDS = [  # x, floor, head radius, look
    (322, 1290, 50, kid('#a8523f', '#2a0a0d', 'bun', '#f0645a', '#ffdccd'), 1.3),
    (770, 1290, 50, kid('#ffd0bd', '#c23a30', 'short', '#8f2e2f', '#ff8f7a', glasses=True), 2.6),
    (142, 1352, 62, kid('#ffc4ae', '#4a1214', 'short', '#c53a3a', '#ffb199'), 0),
    (944, 1352, 62, kid('#7c3529', '#1f0608', 'curly', '#ff8b76', '#a52b2f'), 4.1),
]


def torch(cv, x, y, ang, t, s=1.0):
    """Origin at the grip."""
    cv.save(); cv.translate(x, y); cv.rotate(ang); cv.scale(s, s)
    shaded(cv, rrp(-8, -92, 8, 34, 6), '#8a352d', dx=-4, dy=0)
    shaded(cv, rrp(-15, -112, 15, -74, 9), '#c98a78', dx=-6, dy=0)
    cv.rotate(-ang * .8, 0, -96)
    glow(cv, 0, -130, 120 * flicker(t), LINE, 170, mid=1)
    for c, k in (('#e0443f', 1), ('#ff8a6c', .7), ('#ffe3d3', .4)):
        cv.drawPath(poly(tongue(0, -92, 56 * k, 92 * k, 1, t)), paint(c))
    cv.restore()


def draw_kid(cv, t, i, lv):
    x, yf, r, sp, ph = KIDS[i]
    side = 1 if x < EX else -1                          # towards the fire
    joy = ease(prog(t, T_LAND + .5 + .12 * i, T_LAND + 1.1 + .12 * i))
    hop = abs(math.sin(t * 5.2 + ph)) * joy * (0 if i == 1 and t > 5 else 1) * (.55 if t > 6 else 1)
    y = yf - hop * r * .55
    ground_shadow(cv, x, yf + 2, r * (1.05 - .25 * hop), 130)
    gasp = prog(t, T_THROW + .2, T_LAND) * (1 - joy)
    f = dict(eyes='happy' if joy > .6 else ('wide' if gasp > .3 else 'open'), look=(side * 1.0, -.9), mouth=.7, blush=1,
             mopen=max(.95 * joy * (.8 + .2 * math.sin(t * 9 + ph)), .5 * gasp), brows=((-6 * joy, .05 + .08 * joy),) * 2, blushc=(255, 80, 80))
    wave = .22 * math.sin(t * 10.4 + ph)
    rest = [((-.98, -2.0), (-.72, -1.3)), ((.98, -2.0), (.72, -1.3))]
    up = [((-1.12, -3.0), (-1.28 + wave, -4.45)), ((1.12, -3.0), (1.28 + wave, -4.45))]
    arms = [tuple(lerp2(a, b, joy) for a, b in zip(rest[k], up[k])) for k in (0, 1)]
    held = None
    if i == 2:                                          # throws the torch, then cheers
        ready = ((1.12, -2.35), (1.3, -3.1 + .05 * math.sin(t * 3)))
        wind, out = ((.95, -3.2), (.35, -4.75)), ((1.25, -3.1), (2.0, -3.5))
        a, b = ease(prog(t, T_THROW - .5, T_THROW - .12)), eout(prog(t, T_THROW - .12, T_THROW + .1))
        pose = tuple(lerp2(lerp2(ready[k], wind[k], a), out[k], b) for k in (0, 1))
        arms[1] = tuple(lerp2(pose[k], up[1][k], joy) for k in (0, 1))
        if t < T_THROW:
            hd = (x + arms[1][1][0] * r, y + arms[1][1][1] * r)
            held = lambda c: torch(c, hd[0], hd[1], 10 - 45 * a + 80 * b, t)
    if i == 1:                                          # toasts a marshmallow
        m = ease(prog(t, 4.9, 5.6))
        grip = ((-.95, -2.0), (-1.05, -2.45 + .05 * math.sin(t * 3)))
        arms[0] = tuple(lerp2(arms[0][k], grip[k], m) for k in (0, 1))
        arms[1] = tuple(lerp2(arms[1][k], ((.98, -2.0), (.72, -1.3))[k], m) for k in (0, 1))
        if m > .05:
            hx_, hy_ = x + arms[0][1][0] * r, y + arms[0][1][1] * r
            tip = (hx_ - 108 * m, hy_ - 62 * m)

            def held(c):
                c.drawPath(poly([(hx_ + 24, hy_ + 14), tip], False), paint('#c98a78', stroke=7))
                c.save(); c.translate(*tip); c.rotate(30)
                shaded(c, rrp(-21, -17, 17, 17, 9), mix('#fff0e8', '#c97a62', .7 * prog(t, 6.5, 10)), dx=-6, dy=-5)
                c.restore()
    person(cv, x, y, r, sp, dict(arms=arms, face=f, held=held, tilt=side * 3 + 4 * joy * math.sin(t * 5.2 + ph)))
    # scarf
    shaded(cv, rrp(x - .62 * r, y - 2.98 * r, x + .62 * r, y - 2.62 * r, .17 * r), sp['scarf'], dx=-.05 * r, dy=-.08 * r)
    shaded(cv, rrp(x - side * .3 * r - .15 * r, y - 2.75 * r, x - side * .3 * r + .15 * r, y - 1.95 * r, .08 * r), sp['scarf'], dx=-.05 * r, dy=0)


# ---------------------------------------------------------------- frame
def title(cv):
    f = font('bold', 84)
    for i, s in enumerate(TITLE):
        assert f.measureText(s) <= 920, s
        cv.drawString(s, 80, 178 + i * 84 * 1.09, f, paint(LINE))


def draw(cv, t, fi):
    lv = fire_level(t)
    z = 1 + .035 * prog(t, 0, 4.4) + .055 * ease(prog(t, 4.4, 6.0)) - .075 * ease(prog(t, 6.5, 8.0))
    kick = max(0, 1 - (t - T_LAND) / .5) ** 2 if t > T_LAND else 0
    cv.save()
    cv.translate(EX + 7 * kick * math.sin(t * 70), 800 + 9 * kick * math.cos(t * 60)); cv.scale(z, z); cv.translate(-EX, -800)
    backdrop(cv, t, lv)
    for dx, p0, r, ph in SMOKE:
        p = (p0 + t * .16) % 1
        a = 60 * lv * math.sin(math.pi * p)
        cv.drawCircle(EX + dx + 60 * p * math.sin(ph + p * 4), 780 - 420 * p, r * (.5 + p), paint('#2a090c', a, blur=16))
    glow(cv, EX, 930, 430 * flicker(t), '#ff8a6c', 190 * lv, mid=1)
    flames(cv, t, BACK, lv, (('#c23532', 1, 1), ('#ec504a', .78, .84), ('#ff8468', .5, .62)))
    effigy(cv, t)
    flames(cv, t, ON_BODY, ease(prog(t, 3.2, 6.5)), (('#e2443f', 1, 1), ('#ff9a7c', .62, .7), ('#ffe3d3', .3, .42)))
    falling_hat(cv, t)
    pyre(cv)
    if T_THROW <= t < T_LAND:
        p = (t - T_THROW) / (T_LAND - T_THROW)
        x0, y0 = 142 + 2.0 * 62, 1352 - 3.5 * 62
        torch(cv, lerp(x0, EX - 10, p), lerp(y0, 1130, p) - 330 * 4 * p * (1 - p) * .5, 45 + 400 * p, t)
    if t >= T_LAND:
        s = t - T_LAND
        glow(cv, EX, 1130, 200 + 900 * s, '#ff9a7c', 230 * max(0, 1 - s / .45), mid=1)
    flames(cv, t, FRONT, lv, (('#d63d39', 1, 1), ('#ff6a5c', .76, .8), ('#ffa587', .52, .58), ('#ffe3d3', .28, .34)))
    for dx, p0, r, ph, life in EMBERS:
        p = (p0 + t / life) % 1
        cv.drawCircle(EX + dx * (.5 + .9 * p) + 34 * math.sin(p * 8 + ph), 1130 - 640 * p, r * (1 - .7 * p), paint('#ffb295', 255 * lv * (1 - p) ** .6))
    for i in range(4):
        draw_kid(cv, t, i, lv)
    cv.restore()
    vignette(cv, 110, cy=800)
    # keep the sky behind the headline calm
    cv.drawRect(R(0, 0, W, 560), paint(shader=lin(0, 0, 0, 560, [(BG, 255), (BG, 215), (BG, 0)], [0, .72, 1])))
    title(cv)


def frames(times, sink):
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    cv = surf.getCanvas()
    for fi in times:
        draw(cv, fi / FPS, fi)
        grain(cv, fi, 14)
        sink(fi, surf.makeImageSnapshot())


def encode(part):
    """One quarter of the video, so four can render side by side."""
    n = int(DUR * FPS)
    lo, hi = n * part // 4, n * (part + 1) // 4
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', f'/tmp/effigy-{part}.mp4'], stdin=subprocess.PIPE)
    frames(range(lo, hi), lambda _, im: p.stdin.write(im.tobytes()))
    p.stdin.close()
    if p.wait():
        raise SystemExit('ffmpeg failed')


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        frames([round(float(s) * FPS) for s in os.environ['STILLS'].split(',')], lambda fi, im: im.save(f'{sys.argv[1]}/six-{fi:03d}.png'))
    elif len(sys.argv) > 1:
        encode(int(sys.argv[1]))
    else:
        jobs = [subprocess.Popen([sys.executable, __file__, str(i)]) for i in range(4)]
        if any([j.wait() for j in jobs]):
            raise SystemExit('render failed')
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', NAME)
        open('/tmp/effigy.txt', 'w').write(''.join(f"file '/tmp/effigy-{i}.mp4'\n" for i in range(4)))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/effigy.txt', '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
                        '-shortest', '-c:v', 'copy', '-c:a', 'aac', '-movflags', '+faststart', out + '.mp4'], check=True)
        frames([round(5.0 * FPS)], lambda _, im: im.save(out + '.png'))
        print(out + '.mp4')
