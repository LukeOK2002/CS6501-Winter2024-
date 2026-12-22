"""Slide 9: a joyless man leaves his family for the pub, then follows another man into a toilet stall.
Three scenes of four seconds, Kurzgesagt-style, in the carousel's reds. See kzred.py to run it."""
import math, random
from kzred import *

NAME, DUR = 'christmas-09-st-stephens', 12.0
TITLE = ['Going out on', 'St. Stephen’s Day is', 'also becoming a', 'worrying trend.']
rs = random.Random(9)
sin, cos, pi = math.sin, math.cos, math.pi


# ================================================================ people
def spec(skin, hair, style, top, **k):
    k.setdefault('pants', '#3b1014'); k.setdefault('shoes', '#1b0508')
    return dict(skin=hx(skin), hair=hair, style=style, top=top, brow=dark(hair, .4), **k)


def stubble(skin, f=.24):
    return dict(beard=True, beardc=dark(hx(skin), f))


MAN = spec('#f4b8a2', '#3a1012', 'short', '#7a2a2b', **stubble('#f4b8a2', .2))
MATE = spec('#e39a83', '#4a1a18', 'bald', '#2c0a0d', **stubble('#e39a83', .3))
REGULARS = [  # x, head y, head radius, spec, features
    (128, 742, 84, spec('#d98d77', '#5a201d', 'short', '#64201f', beard=True), dict(scar=(-.42, -.05, 70), lines=1)),
    (540, 706, 82, spec('#8e4636', '#1f0709', 'buzz', '#a13a36', **stubble('#8e4636', .4)), dict(patch=1, lines=1)),
    (950, 738, 88, spec('#f0ad97', '#c9786a', 'bald', '#7e2b2a', beard=True, beardc=hx('#d9a090')), dict(scar=(.5, .28, -60), lines=1, nose=1)),
    (262, 912, 92, spec('#eba38d', '#2a0a0d', 'buzz', '#491417', **stubble('#eba38d', .32)), dict(scar=(.44, .02, 80), lines=1, nose=1, tooth=1)),
]
WIFE = spec('#ffcdb9', '#a5302c', 'long', '#f07a6a')
SON = spec('#f7bca6', '#3a1012', 'short', '#ffb8a4')
GIRL = spec('#ffcdb9', '#7d2523', 'bun', '#d5453f')

UP = ((-.98, -2.0), (-.72, -1.3)), ((.98, -2.0), (.72, -1.3))   # arms at the sides


def weather(cv, x, y, r, sp, bags=0, scar=None, lines=0, patch=0, nose=0, tooth=0):
    """What the years have done: bags, wrinkles, scars, a flattened nose."""
    ln = dark(sp['skin'], .42)
    if bags or lines:
        for s in (-1, 1):
            ex, ey = x + s * .34 * r, y + .06 * r
            for k in range(2 if bags else 1):
                p = skia.Path(); w, d = (.15 + .03 * k) * r, (.17 + .085 * k) * r
                p.moveTo(ex - w, ey + d - .03 * r); p.quadTo(ex, ey + d + .11 * r, ex + w, ey + d - .03 * r)
                cv.drawPath(p, paint(ln, 230 if not k else 130, stroke=.045 * r))
            if bags:
                p = skia.Path(); p.addOval(R(ex - .16 * r, ey + .06 * r, ex + .16 * r, ey + .25 * r))
                cv.drawPath(p, paint('#7d2740', 80, blur=.03 * r))
    if lines:
        for k, w in ((0, .3), (1, .22)):
            p = skia.Path(); yy = y - (.5 + .13 * k) * r
            p.moveTo(x - w * r, yy); p.quadTo(x, yy - .05 * r, x + w * r, yy); cv.drawPath(p, paint(ln, 170, stroke=.035 * r))
        for s in (-1, 1):
            cv.drawPath(poly([(x + s * .2 * r, y + .24 * r), (x + s * .31 * r, y + .42 * r)], False), paint(ln, 190, stroke=.035 * r))
            for k in (-1, 1):
                cv.drawPath(poly([(x + s * .56 * r, y + (.05 + .03 * k) * r), (x + s * .68 * r, y + (.05 + .09 * k) * r)], False), paint(ln, 160, stroke=.03 * r))
    if nose:
        p = skia.Path(); p.moveTo(x - .02 * r, y + .02 * r); p.lineTo(x + .07 * r, y + .12 * r); p.lineTo(x - .02 * r, y + .24 * r); p.lineTo(x + .1 * r, y + .25 * r)
        cv.drawPath(p, paint(ln, 230, stroke=.05 * r))
    if scar:
        sx, sy, a = scar; cv.save(); cv.translate(x + sx * r, y + sy * r); cv.rotate(a)
        cv.drawPath(poly([(-.27 * r, 0), (.27 * r, 0)], False), paint('#b8322f', stroke=.055 * r))
        for k in (-.16, 0, .16):
            cv.drawPath(poly([(k * r, -.075 * r), (k * r, .075 * r)], False), paint('#b8322f', stroke=.035 * r))
        cv.restore()
    if patch:
        cv.drawPath(poly([(x - .93 * r, y - .3 * r), (x + .9 * r, y - .02 * r)], False), paint('#1b0508', stroke=.06 * r))
        cv.drawPath(rrp(x - .52 * r, y - .14 * r, x - .14 * r, y + .24 * r, .15 * r), paint('#1b0508'))
    if tooth:
        cv.drawRect(R(x + .02 * r, y + .4 * r, x + .09 * r, y + .5 * r), paint(CREAM))


def crown(cv, x, y, r, c, tilt=0):
    """Paper hat from a cracker."""
    cv.save(); cv.rotate(tilt, x, y)
    pts = [(x - .74 * r, y - .52 * r)]
    for k in range(5):
        xx = x + (-.74 + .37 * k) * r
        pts += [(xx, y - (1.2 if k % 2 == 0 else 1.28) * r)] + ([(xx + .185 * r, y - .88 * r)] if k < 4 else [])
    shaded(cv, poly(pts + [(x + .74 * r, y - .52 * r)]), c, dx=-.06 * r, dy=0)
    cv.restore()


def legs(cv, x, y, r, sp, walk, ph):
    for s in (-1, 1):
        a = 24 * walk * sin(ph + (0 if s > 0 else pi)); up = max(0, sin(ph + (0 if s > 0 else pi) + 1.2)) * .16 * r * walk
        cv.save(); cv.translate(x + s * .3 * r, y - 1.3 * r); cv.rotate(-a)
        shaded(cv, rrp(-.2 * r, 0, .2 * r, 1.2 * r - up, .14 * r), sp['pants'], dx=-.06 * r, dy=0)
        shaded(cv, op((s * .06 - .26) * r, 1.04 * r - up, (s * .06 + .26) * r, 1.32 * r - up), sp['shoes'], dx=-.05 * r, dy=-.05 * r)
        cv.restore()


def adult(cv, x, yf, r, sp, t, walk=0, back=False, face=None, arms=UP, held=None, feat=None, tilt=0, full=True, ph=None):
    """A grown man in a coat or jacket, standing or walking, seen from the front or from behind."""
    ph = t * 11 if ph is None else ph
    y = yf - abs(sin(ph)) * .1 * r * walk
    if full:
        ground_shadow(cv, x, yf + 2, r * 1.05, 120)
        legs(cv, x, y, r, sp, walk, ph)
        p = poly([(x - .72 * r, y - 1.9 * r), (x + .72 * r, y - 1.9 * r), (x + .86 * r, y - .72 * r), (x - .86 * r, y - .72 * r)])
        shaded(cv, p, sp['top'], dx=-.14 * r, dy=0)
        cv.drawPath(poly([(x, y - 1.5 * r), (x, y - .72 * r)], False), paint(dark(sp['top'], .5), stroke=.05 * r))
    if walk and arms is UP:
        k = .32 * walk * sin(ph)
        arms = ((-.98, -2.0), (-.8 + k, -1.35)), ((.98, -2.0), (.8 + k, -1.35))
    hc = (x, y - 3.85 * r)

    def over(c):                                        # drawn above the torso, below the hands
        if not back:
            for s in (-1, 1):                           # lapels
                q = poly([(x + s * .3 * r, y - 3.0 * r), (x + s * .54 * r, y - 2.55 * r), (x + s * .05 * r, y - 1.75 * r)])
                shaded(c, q, light(sp['top'], .12), dx=-.03 * r, dy=0)
            for k in range(2):
                c.drawCircle(x + .16 * r, y - (1.62 - .3 * k) * r, .055 * r, paint(dark(sp['top'], .6)))
        if held:
            held(c)
    keep = kz.face
    if back:
        kz.face = lambda *a: None
    s2 = {k: v for k, v in sp.items() if not (back and k == 'beard')}
    person(cv, x, y, r, s2, dict(legs=None, arms=arms, face=face or {}, held=over, tilt=tilt))
    kz.face = keep
    cv.save(); cv.rotate(tilt, hc[0], hc[1] + 1.1 * r)
    if back:
        if sp['style'] != 'bald':
            q = skia.Path(); q.addCircle(*hc, 1.03 * r)
            cv.save(); cv.clipPath(op(x - 1.3 * r, hc[1] - 1.5 * r, x + 1.3 * r, hc[1] + .62 * r), skia.ClipOp.kIntersect, True)
            shaded(cv, q, sp['hair'], dx=-.1 * r, dy=-.08 * r); cv.restore()
        else:
            for k in (0, 1):
                w = .34 - .06 * k; q = skia.Path(); yy = hc[1] + (.62 + .14 * k) * r
                q.moveTo(x - w * r, yy); q.quadTo(x, yy + .08 * r, x + w * r, yy); cv.drawPath(q, paint(dark(sp['skin'], .35), 200, stroke=.05 * r))
        shaded(cv, rrp(x - .5 * r, y - 3.05 * r, x + .5 * r, y - 2.72 * r, .14 * r), light(sp['top'], .1), dx=-.05 * r, dy=-.05 * r)
    elif feat:
        weather(cv, *hc, r, sp, **feat)
    cv.restore()


TIRED = dict(eyes='open', squint=.95, look=(0, .8), brows=((-14, -.02), (-14, -.02)), mouth=-.75, blush=0)


def mini_pint(cv, x, y, s=1.0, slosh=0.0):
    """Origin at the base."""
    cv.save(); cv.translate(x, y); cv.scale(s, s)
    g = poly([(-24, 0), (-34, -104), (34, -104), (24, 0)])
    cv.drawPath(g, paint(CREAM, 70))
    cv.save(); cv.clipPath(g, skia.ClipOp.kIntersect, True)
    cv.drawPath(poly([(-40, 0), (-40, -84 + slosh), (40, -84 - slosh), (40, 0)]), paint('#1d0608'))
    cv.drawPath(poly([(-40, -76 + slosh), (-40, -96 + slosh), (40, -96 - slosh), (40, -76 - slosh)]), paint(CREAM))
    cv.restore()
    cv.drawPath(poly([(20, -92), (13, -12)], False), paint('#ffffff', 90, stroke=4))
    cv.restore()


# ================================================================ scene 1: home
def gift(cv, x, y, w, h, c, rib):
    shaded(cv, rrp(x - w / 2, y - h, x + w / 2, y, 7), c, dx=-w * .09, dy=0)
    cv.drawRect(R(x - w * .09, y - h, x + w * .09, y), paint(rib))
    shaded(cv, rrp(x - w / 2 - 5, y - h - 5, x + w / 2 + 5, y - h * .74, 6), light(c, .1), dx=-w * .06, dy=-3)
    cv.drawRect(R(x - w * .09, y - h - 5, x + w * .09, y - h * .74), paint(rib))
    for s in (-1, 1):
        cv.save(); cv.translate(x, y - h - 5); cv.rotate(s * 32); cv.drawPath(op(-w * .1, -w * .34, w * .1, 0), paint(rib)); cv.restore()


def tree(cv, x, y, t):
    shaded(cv, rrp(x - 15, y - 70, x + 15, y, 4), '#5a1d1b', dx=-5, dy=0)
    glow(cv, x, y - 300, 330, LINE, 60, mid=1)
    for k, (w, top, bot) in enumerate(((172, 330, 52), (138, 440, 196), (98, 545, 330))):
        p = skia.Path(); p.moveTo(x, y - top)
        p.quadTo(x + w * .45, y - bot - 60, x + w, y - bot); p.quadTo(x, y - bot + 42, x - w, y - bot); p.quadTo(x - w * .45, y - bot - 60, x, y - top); p.close()
        shaded(cv, p, ('#8e2f2d', '#a03734', '#b2403b')[k], dx=-16, dy=-6)
    for i in range(22):
        lvl = i / 21; yy = y - 80 - 400 * lvl; xx = x + (1 - lvl) * 128 * sin(i * 2.4)
        on = .5 + .5 * sin(t * 4 + i * 1.9)
        glow(cv, xx, yy, 22, '#ffb295', 150 * on, mid=1); cv.drawCircle(xx, yy, 7, paint(mix('#ff7d6c', CREAM, on)))
    st = [(x + (38 if i % 2 == 0 else 17) * sin(i * pi / 5), y - 556 - (38 if i % 2 == 0 else 17) * cos(i * pi / 5)) for i in range(10)]
    glow(cv, x, y - 556, 100, '#ffb295', 130, mid=1); cv.drawPath(poly(st), paint(CREAM))


def dog(cv, x, y, s, t, sad):
    """Sitting, turned towards the door."""
    fur, d2 = '#d97a66', '#8e3a33'
    ground_shadow(cv, x, y + 2, 78 * s, 110)
    cv.save(); cv.translate(x, y); cv.scale(s, s)
    wag = (1 - sad) * 26 * sin(t * 17)
    cv.save(); cv.translate(-54, -26); cv.rotate(-38 + wag + 40 * sad); shaded(cv, rrp(-58, -9, 6, 11, 10), fur, dx=0, dy=-4); cv.restore()
    p = skia.Path(); p.moveTo(-64, 0); p.cubicTo(-78, -70, -20, -128, 22, -132); p.cubicTo(58, -110, 56, -40, 52, 0); p.close()
    shaded(cv, p, fur, dx=-10, dy=-4)
    shaded(cv, op(-66, -58, 4, 4), light(fur, .08), dx=-6, dy=-5)
    for dx in (18, 42):
        shaded(cv, rrp(dx - 11, -74, dx + 11, 2, 10), light(fur, .12), dx=-4, dy=0)
    cv.drawPath(op(8, -122, 54, -56), paint(CREAM, 200))
    cv.save(); cv.rotate(9 * sad, 30, -130)
    shaded(cv, cp(30, -158, 45), fur, dx=-7, dy=-6)
    shaded(cv, op(38, -168, 96, -124), CREAM, dx=-3, dy=-5)
    cv.drawPath(op(80, -168, 101, -151), paint('#2a090c'))
    cv.drawCircle(43, -170, 6.5, paint('#2a090c')); cv.drawCircle(45, -172.5, 2, paint('#ffffff'))
    cv.drawPath(poly([(34, -186 - 3 * sad), (50, -184 + 0 * sad - 8 * sad)], False), paint(d2, stroke=5))
    q = skia.Path(); q.moveTo(62, -134); q.quadTo(76, -128 - 10 * sad, 88, -136 + 6 * sad); cv.drawPath(q, paint('#2a090c', stroke=4))
    cv.save(); cv.translate(8, -188); cv.rotate(18 + 14 * sad); shaded(cv, rrp(-16, -4, 16, 66, 15), d2, dx=-5, dy=0); cv.restore()
    shaded(cv, rrp(-4, -122, 54, -108, 7), '#e33d3b', dx=0, dy=-3); cv.drawCircle(38, -102, 8, paint(CREAM))
    cv.restore(); cv.restore()


DOOR = (858, 806, 1042, 1262)


def door_leaf(cv, l, t_, r, b, op_, c, knob=1, swing=1.38):
    """Hinged on the left; op_ 0 = shut, 1 = wide open towards us."""
    w = (r - l) * cos(op_ * swing); k = 46 * sin(op_ * swing)
    p = poly([(l, t_), (l + w, t_ - k * .5), (l + w, b + k * .6), (l, b)])
    shaded(cv, p, c, dx=-6, dy=0)
    for a, z in ((.1, .46), (.54, .92)):
        q = [(l + w * u, lerp(t_ - k * .5 * u, b + k * .6 * u, v)) for u, v in ((.18, a), (.82, a), (.82, z), (.18, z))]
        cv.drawPath(poly(q), paint(dark(c, .3)))
    if knob:
        cv.drawCircle(l + w * .9, (t_ + b) / 2 + 20, 9, paint(CREAM))


def home(cv, t):
    floor = 1236
    cv.drawRect(R(-100, 0, W + 100, floor), paint(shader=lin(0, 420, 0, floor, ['#6b2323', '#a8433d'])))
    for i in range(13):
        cv.drawRect(R(i * 92 - 40, 0, i * 92 + 4, floor), paint('#ffb295', 14))
    cv.drawRect(R(-100, floor, W + 100, 1600), paint(shader=lin(0, floor, 0, 1440, ['#6d2422', '#30090d'])))
    cv.drawRect(R(-100, floor - 18, W + 100, floor + 4), paint('#5a1a1b'))
    # window with a night sky
    shaded(cv, rrp(478, 590, 742, 850, 10), '#d98472', dx=-6, dy=-4)
    cv.save(); cv.clipPath(rrp(494, 606, 726, 834, 5), skia.ClipOp.kIntersect, True)
    cv.drawRect(R(480, 600, 740, 840), paint('#230709')); cv.drawCircle(672, 660, 27, paint(CREAM)); glow(cv, 672, 660, 90, CREAM, 70, mid=1)
    for i in range(12):
        cv.drawCircle(500 + (i * 67) % 226, 612 + (i * 41) % 130, 2.2, paint(CREAM, 180))
    cv.drawPath(poly([(480, 840), (480, 790), (560, 760), (640, 800), (740, 770), (740, 840)]), paint('#4a1518')); cv.restore()
    cv.drawRect(R(605, 600, 615, 840), paint('#d98472')); cv.drawRect(R(490, 712, 730, 722), paint('#d98472'))
    # paper chain
    for i in range(27):
        u = i / 26; xx = 330 + 780 * u; yy = 538 + 50 * abs(sin(u * pi * 2)) ** .9
        cv.drawCircle(xx, yy, 15, paint(('#ff7d6c', CREAM, '#d5453f')[i % 3], stroke=7))
    # doorway
    l, tp, r, b = DOOR
    out = ease(prog(t, 1.75, 2.35))
    shaded(cv, rrp(l - 20, tp - 20, r + 20, b, 8), '#7d2b2a', dx=-6, dy=-4)
    cv.save(); cv.clipRect(R(l, tp, r, b), skia.ClipOp.kIntersect, True)
    cv.drawRect(R(l, tp, r, b), paint(shader=lin(0, tp, 0, b, ['#1d0608', '#4a1518'])))
    for i in range(10):
        cv.drawCircle(l + (i * 53) % 184, tp + 12 + (i * 37) % 150, 2, paint(CREAM, 170))
    cv.drawPath(poly([(l, b), (l + 60, b - 120), (r - 50, b - 120), (r, b)]), paint('#6d2422'))
    gone = prog(t, 2.95, 3.9)
    if t >= 2.95:
        adult(cv, 950, lerp(1278, 1190, gone), 90 * lerp(.96, .62, gone), MAN, t, walk=1, back=True)
    cv.restore()
    if out < .5:
        door_leaf(cv, *DOOR, out, '#c9574d', swing=2.05)
    tree(cv, 172, 1262, t)
    # sofa and family
    shaded(cv, rrp(276, 960, 716, 1210, 46), '#8a302e', dx=-14, dy=-8)
    sad = ease(prog(t, 1.9, 2.7))
    look = (lerp(.8, 1, sad), lerp(-.35, .1, sad))
    for x, r, sp, c, d in ((398, 66, WIFE, '#ff8f7d', 0), (532, 50, SON, CREAM, .25), (618, 43, GIRL, '#d5453f', .4)):
        yf = 1330 if r > 60 else 1300
        s = ease(prog(t, 1.9 + d, 2.6 + d))
        f = dict(eyes='open', look=look, mouth=lerp(.8, -.7, s), blush=.8, brows=((-16 * s, .06),) * 2, blushc=(255, 90, 90))
        wave = ((.95, -2.2), (.62, -1.55))
        if sp is GIRL:
            wave = lerp2((1.05, -2.3), (1.0, -2.2), s), lerp2((1.45 + .15 * sin(t * 12), -3.3), (.7, -1.5), s)
        person(cv, x, yf, r, sp, dict(legs='sit', arms=(((-.95, -2.2), (-.5, -1.5)), wave), face=f))
        crown(cv, x, yf - 3.85 * r, r, c, -5)
    shaded(cv, rrp(250, 1070, 316, 1262, 28), '#a13b37', dx=-9, dy=-6)
    shaded(cv, rrp(684, 1070, 746, 1262, 28), '#a13b37', dx=-9, dy=-6)
    for g in ((92, 1318, 116, 92, '#e2564e', CREAM), (214, 1334, 98, 70, CREAM, '#d5453f'), (140, 1378, 132, 62, '#b93a37', '#ffb295')):
        gift(cv, *g)
    # him
    if t < 2.95:
        go = ease(prog(t, 1.35, 2.75)); w = min(prog(t, 1.35, 1.6), 1 - .6 * prog(t, 2.6, 2.95))
        sigh = sin(pi * prog(t, .35, 1.25))
        f = dict(TIRED, squint=min(1.3, .95 + .35 * sigh), look=(.9 * go, .8 - .5 * go))
        x = lerp(800, 950, go); y = lerp(1322, 1278, go)
        adult(cv, x, y, lerp(92, 88, go), MAN, t, walk=w if t > 1.35 else 0, face=f, back=t > 2.6, feat=dict(bags=1), tilt=2.5 * sigh)
    if out >= .5:
        door_leaf(cv, *DOOR, out, '#c9574d', swing=2.05)
    dog(cv, 672, 1402, .98, t, sad)
    glow(cv, 172, 1000, 620, '#ff9a7c', 46, mid=1)


# ================================================================ scene 2: pub
BOTTLES = [(rs.uniform(.75, 1.15), rs.choice(['#d5453f', '#8f2e2f', '#ff8f7a', '#5a1a1b', '#e8a08c'])) for _ in range(40)]


def pub(cv, t):
    s = t - 4
    cv.translate(0, 64)
    cv.drawRect(R(-100, 0, W + 100, 1500), paint(shader=lin(0, 400, 0, 1200, ['#3d1012', '#541a1a'])))
    for i in range(10):                                 # panelling
        cv.drawPath(rrp(i * 120 - 48, 860, i * 120 + 56, 1200, 6), paint('#451416'))
    for row, y in enumerate((610, 760)):
        shaded(cv, rrp(-40, y, W + 40, y + 16, 4), '#8a352d', dx=0, dy=-5)
        for i in range(20):
            k, c = BOTTLES[row * 20 + i]; x = 20 + i * 56
            shaded(cv, rrp(x - 13, y - 62 * k, x + 13, y, 6), c, dx=-5, dy=0); cv.drawPath(rrp(x - 5, y - 92 * k, x + 5, y - 56 * k, 3), paint(dark(c, .2)))
    for x in (238, 842):                                # lamps
        a = 1.6 * sin(t * 1.3 + x)
        cv.save(); cv.rotate(a, x, 380)
        cv.drawPath(poly([(x, 380), (x, 520)], False), paint('#1b0508', stroke=6))
        glow(cv, x, 575, 330, '#ff9a7c', 120, mid=1)
        shaded(cv, poly([(x - 26, 515), (x + 26, 515), (x + 66, 572), (x - 66, 572)]), '#d5453f', dx=-8, dy=0)
        cv.drawPath(op(x - 27, 560, x + 27, 590), paint('#fff0e8')); cv.restore()
    nudge = ease(prog(t, 5.7, 6.1)) * (1 - ease(prog(t, 6.9, 7.3)))      # the mate tips his head towards the gents
    for i, (x, hy, r, sp, feat) in enumerate(REGULARS):
        b = 5 * sin(s * 2.1 + i * 1.7); yf = hy + 3.85 * r + b
        laugh = (.5 + .5 * sin(s * 9 + i)) * (1 if i in (0, 3) else 0) * prog(math.sin(s * 1.6 + i), .1, .6)
        f = dict(eyes='open', squint=.75, look=((540 - x) / 420, .5), brows=((17, -.05), (17, -.05)), mouth=.25 if i % 2 else -.45, blush=.5, blushc=(200, 50, 50), mopen=.75 * laugh)
        lift = ease(prog(math.sin(s * 1.5 + i * 2), .55, .95)) * .5
        side = 1 if x < 540 else -1
        hnd = (side * -.72, -2.05 - lift)
        arms = [((-.98, -2.1), hnd), ((.98, -2.1), (.62, -1.5))] if side > 0 else [((-.98, -2.1), (-.62, -1.5)), ((.98, -2.1), hnd)]
        adult(cv, x, yf, r, sp, t, full=False, face=f, arms=arms, feat=dict(feat, tooth=laugh > .3 and feat.get('tooth', 0)), tilt=side * 5 + 2 * sin(s * 2 + i),
              held=lambda c, X=x + hnd[0] * r, Y=yf + hnd[1] * r: mini_pint(c, X, Y + 46, .95, 7 * sin(s * 6)))
    # the man, out of place in the middle
    r = 92; yf = 964 + 3.85 * r
    f = dict(TIRED, look=(1.0 * nudge, .8 - .9 * nudge), mouth=-.7)
    adult(cv, 528, yf, r, MAN, t, full=False, face=f, feat=dict(bags=1), arms=(((-.95, -2.0), (-.3, -1.72)), ((.95, -2.0), (.3, -1.72))),
          held=lambda c: mini_pint(c, 528, 1192, 1.12, 1.5 * sin(s * 3)))
    # his new friend
    x, hy = 806, 916; yf = hy + 3.85 * r
    thumb = lerp2((.62, -1.6), (1.12, -3.05 + .1 * sin(t * 10)), nudge)
    f = dict(eyes='open', squint=.6, look=(-1, 0), brows=((16, -.04), (4, .08 + .06 * nudge)), mouth=.55, blush=.4, blushc=(200, 50, 50))
    adult(cv, x, yf, r, MATE, t, full=False, face=f, feat=dict(scar=(-.46, .06, 78), lines=1, nose=1), tilt=-3 + 11 * nudge, arms=(((-.98, -2.1), (-.6, -1.5)), (lerp2((.98, -2.1), (1.3, -2.2), nudge), thumb)))
    if nudge > .3:
        hx_, hy_ = x + thumb[0] * r, yf + thumb[1] * r
        cv.drawPath(poly([(hx_, hy_), (hx_ + 30, hy_ - 12)], False), paint(MATE['skin'], stroke=15))
    # table
    shaded(cv, rrp(-60, 1186, W + 60, 1236, 14), '#a5443a', dx=0, dy=-16)
    cv.drawRect(R(-60, 1232, W + 60, 1500), paint(shader=lin(0, 1232, 0, 1440, ['#5a1d1b', '#2a080b'])))
    for x, k in ((92, 1.0), (398, .9), (690, 1.0), (1000, .95)):
        mini_pint(cv, x, 1214, k, 2 * sin(s * 2 + x))
    for i in range(7):                                  # stale air
        u = (s * .07 + i * .37) % 1
        cv.drawCircle((i * 217) % W + 60 * sin(u * 6 + i), 900 - 420 * u, 90 + 60 * u, paint('#ffb295', 15 * sin(pi * u), blur=30))


# ================================================================ scene 3: the gents
STALL = (560, 838)
T_SHUT = 10.62


def gents(cv, t):
    flick = .55 if (10.95 < t < 11.02 or 11.12 < t < 11.17 or 8.5 < t < 8.56) else 1
    floor, top, gap = 1160, 610, 1066
    cv.drawRect(R(-100, 0, W + 100, floor), paint(shader=lin(0, 440, 0, floor, ['#5b1c1d', '#90393a'])))
    for y in range(470, floor, 58):
        for x in range(-60 + (29 if (y // 58) % 2 else 0), W + 60, 58):
            cv.drawPath(rrp(x + 2, y + 2, x + 56, y + 56, 5), paint('#ffb295', 13 + 9 * ((x * 7 + y * 3) % 5 == 0)))
    cv.drawRect(R(-100, floor, W + 100, 1500), paint(shader=lin(0, floor, 0, 1440, ['#6d2726', '#2a080b'])))
    for k in range(-6, 14):
        cv.drawPath(poly([(540 + (k - 4) * 110, floor), (540 + (k - 4) * 210, 1440)], False), paint('#2a080b', 70, stroke=3))
    # mirror and basins
    for x in (120, 330):
        shaded(cv, rrp(x - 78, 700, x + 78, 880, 12), '#d98472', dx=-4, dy=-4); cv.drawPath(rrp(x - 68, 710, x + 68, 870, 7), paint(shader=lin(x - 68, 710, x + 68, 870, ['#a9524b', '#6b2526'])))
        cv.drawPath(poly([(x - 40, 800), (x + 6, 740)], False), paint('#ffffff', 40, stroke=9))
        shaded(cv, rrp(x - 62, 948, x + 62, 1000, 24), CREAM, dx=-5, dy=-7); shaded(cv, rrp(x - 15, 994, x + 15, 1080, 6), '#d9a090', dx=-5, dy=0)
        cv.drawPath(poly([(x, 950), (x, 924), (x + 16, 924)], False), paint('#d9a090', stroke=9))
    # tube light
    glow(cv, 540, 545, 520, '#ffc9b5', 105 * flick, mid=1)
    shaded(cv, rrp(330, 520, 750, 546, 8), '#7d2b2a', dx=0, dy=-5); cv.drawPath(rrp(350, 540, 730, 556, 8), paint(mix('#a5443a', '#fff0e8', flick)))
    # inside the open stall
    l, r = STALL
    cv.drawRect(R(l, top, r, floor), paint(shader=lin(0, top, 0, floor, ['#3d1113', '#551a1b'])))
    shaded(cv, rrp(660, 846, 740, 952, 12), CREAM, dx=-6, dy=-5); shaded(cv, op(642, 950, 758, 1010), CREAM, dx=-5, dy=-6)
    shaded(cv, poly([(668, 996), (732, 996), (724, floor), (676, floor)]), '#e8b3a2', dx=-6, dy=0)
    # who is where: each man walks across, turns, and steps in
    acts = [(MATE, 300, 8.0, 8.95, 9.45, 52, dict(scar=(-.46, .06, 78), lines=1, nose=1), dict(eyes='open', squint=.6, look=(.8, 0), brows=((16, -.04),) * 2, mouth=.5, blush=.4)),
            (MAN, 20, 8.35, 9.75, 10.3, -52, dict(bags=1), dict(TIRED, look=(.7, .3)))]
    def walker(i, inside):
        sp, x0, a, b, c, off, feat, f = acts[i]
        if (t >= b) != inside:
            return
        p, q = prog(t, a, b), ease(prog(t, b, c))
        x = lerp(x0, 699, p) + off * q
        w = 1 if t < c else 0
        adult(cv, x, lerp(1262, 1150, q), 86 * lerp(1, .87, q), sp, t, walk=w, back=inside, face=f, feat=feat, ph=t * 11 + i)
    for i in (0, 1):
        walker(i, True)
    # stall fronts over them, open along the bottom
    panel = '#b04a43'
    for a, b in ((470, l), (r, 900), (1176, 1240)):
        shaded(cv, rrp(a, top - 14, b, gap + 30, 4), dark(panel, .16), dx=-6, dy=0)
    shaded(cv, rrp(900, top + 6, 1176, gap, 5), panel, dx=-8, dy=0)
    for y in (700, 1000):
        cv.drawPath(rrp(896, y, 912, y + 30, 3), paint(CREAM, 160))
    shaded(cv, rrp(462, top - 34, W + 60, top - 8, 5), '#7d2b2a', dx=0, dy=-6)
    for x in (478, 852, 886):
        cv.drawRect(R(x, gap + 28, x + 12, floor + 4), paint('#e8b3a2'))
    shut = ein(prog(t, T_SHUT - .32, T_SHUT)); op_ = 1 - shut
    door_leaf(cv, l, top + 6, r, gap, op_, panel, knob=0)
    if op_ < .05:
        lock = prog(t, T_SHUT + .2, T_SHUT + .3)
        cv.drawPath(rrp(r - 62, 824, r - 16, 850, 12), paint('#2a080b')); cv.drawPath(rrp(r - 57, 829, r - 21, 845, 8), paint(mix(CREAM, '#ff3b38', lock)))
        glow(cv, r - 39, 837, 60, '#ff3b38', 130 * lock, mid=1)
    for i in (0, 1):
        walker(i, False)
    cv.drawRect(R(-100, 0, W + 100, 1500), paint('#1b0508', 120 * (1 - flick)))


# ================================================================ frame
def subtitle_in(cv, t):
    """Two lines at the foot of the picture, with "not" underlined as it lands."""
    a = eout(prog(t, 8.35, 8.85))
    if a <= 0:
        return
    cv.drawRect(R(0, 1170, W, H), paint(shader=lin(0, 1170, 0, H, [('#1b0508', 0), ('#1b0508', 215 * a), ('#1b0508', 235 * a)], [0, .45, 1])))
    f = font('semi', 58)
    for i, s in enumerate(('This is not how you should be', 'spending your Christmas.')):
        w = f.measureText(s); assert w <= 960, s
        x, y = W / 2 - w / 2, 1316 + 74 * i + 24 * (1 - a)
        cv.drawString(s, x, y, f, paint('#ffffff', 255 * a))
        if not i:
            x0 = x + f.measureText('This is '); x1 = x0 + f.measureText('not')
            u = ease(prog(t, 8.95, 9.3))
            if u:
                cv.drawPath(poly([(x0, y + 15), (lerp(x0, x1, u), y + 15)], False), paint(LINE, stroke=8))


def shot(cv, scene, t, a, cx, cy, amount=.05):
    """A scene with a slow push-in."""
    z = 1.0 + amount * prog(t, a, a + 4.3)
    cv.save(); cv.translate(cx, cy); cv.scale(z, z); cv.translate(-cx, -cy); scene(cv, t); cv.restore()


def wipe(cv, t, at, x, y, scene):
    """The next scene opens from a growing circle."""
    r = 1500 * ease(prog(t, at - .3, at + .4))
    if r <= 0:
        return
    cv.save(); cv.clipPath(cp(x, y, r), skia.ClipOp.kIntersect, True); scene(); cv.restore()
    if t < at + .4:
        cv.drawCircle(x, y, r, paint(LINE, stroke=9))


def draw(cv, t, fi):
    if t < 4.4:
        shot(cv, home, t, 0, 800, 1150, .06)
    if t < 8.4:
        wipe(cv, t, 4, 950, 1030, lambda: shot(cv, pub, t, 4, 560, 960, .06))
    k = max(0, 1 - (t - T_SHUT) / .35) ** 2 if t >= T_SHUT else 0
    cv.save(); cv.translate(8 * k * sin(t * 80), 0)
    wipe(cv, t, 8, 806, 900, lambda: shot(cv, gents, t, 8, 699, 900, .05))
    cv.restore()
    vignette(cv, 120, cy=860)
    title(cv, TITLE)
    subtitle_in(cv, t)


if __name__ == '__main__':
    main(NAME, DUR, draw, 6.4)
