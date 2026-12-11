"""Shared monochrome + orange style for the split-payment slides (1080x1440 portrait).
Built on the kz toolkit, re-tuned for a white page: neutral shading, muted skin tones,
dark ink, and a single orange accent."""
import sys, math, os
import glob
# the kz toolkit ships with the kurzgesagt-reel skill; its install path has moved between versions
for _p in sorted(glob.glob('/root/.claude/plugins/synced/*/kurzgesagt-reel/skills/kurzgesagt-reel/scripts')) + \
        sorted(glob.glob('/root/.claude/skills/synced/*/kurzgesagt-reel/scripts')):
    if os.path.exists(os.path.join(_p, 'kz.py')):
        sys.path.insert(0, _p)
        break
import kz
from kz import *  # noqa

W, H = 1080, 1440
kz.W, kz.H = W, H

# ---------------------------------------------------------------- language (REEL_LANG=fr renders the French edition,
# where the payment app is Lydia; outputs get a _fr suffix)
FR = os.environ.get('REEL_LANG', '').lower() == 'fr'
NB = '\u00a0'                   # French typography: no-break space before : ! ? % and €


def L(en, fr):
    return fr if FR else en


def money(v, dec=2):
    """€42.50 (English) / 42,50 € (French)."""
    if FR:
        s = f'{v:,.{dec}f}'.replace(',', ' ').replace('.', ',').replace(' ', NB)
        return s + NB + '€'
    return f'€{v:,.{dec}f}'


def out_name(name):
    return name + ('_fr' if FR else '')


def run(name, dur, draw):
    kz.run(out_name(name), dur, draw)

# ---------------------------------------------------------------- palette
INK = (22, 21, 23)
OR = (200, 87, 27)          # accent
OR_D = (160, 64, 16)
OR_L = (240, 150, 96)
PAPER = (255, 255, 255)
MUTED = (120, 116, 112)



def gray(c):
    r, g, b = hx(c)
    v = int(round(.299 * r + .587 * g + .114 * b))
    return (v, v, v)


COLOR_KEYS = ('skin', 'hair', 'top', 'pants', 'shoes', 'brow', 'beardc')


def bw(spec):
    """Characters are drawn in full colour (kept as a pass-through so specs can be switched back to greyscale)."""
    return dict(spec)


SKIN_LIGHT = (247, 222, 204)
SKIN_MED = (232, 190, 158)
SKIN_TAN = (200, 148, 108)
SKIN_DEEP = (128, 84, 60)

kz.INK = INK


def _dark(c, f=.2):
    return mix(c, (26, 24, 28), f)


kz.dark = _dark
dark = _dark

_grain = kz.grain
kz.grain = lambda cv, f, a=26: _grain(cv, f, 9)

CARD = (60, 410, 1020, 1380)


def hexc(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in hx(c))


# ---------------------------------------------------------------- face (neutral palette)
def mface(cv, x, y, r, f, sp):
    lx, ly = f.get('look', (0, 0))
    bl = f.get('blush', .55)
    if bl:
        for s in (-1, 1):
            glow(cv, x + s * .56 * r, y + .34 * r, .27 * r, (236, 120, 120), 80 * bl, mid=1)
    ex = .34 * r
    ey = y + .06 * r
    kind = f.get('eyes', 'open')
    blink = f.get('blink', 0)
    brows = f.get('brows', ((0, 0), (0, 0)))
    for i, s in enumerate((-1, 1)):
        cx = x + s * ex + lx * .07 * r
        cy = ey + ly * .07 * r
        if kind == 'happy':
            p = skia.Path()
            p.moveTo(cx - .11 * r, cy + .03 * r)
            p.quadTo(cx, cy - .13 * r, cx + .11 * r, cy + .03 * r)
            cv.drawPath(p, paint(INK, stroke=.065 * r))
        elif kind == 'closed' or blink > .8:
            p = skia.Path()
            p.moveTo(cx - .11 * r, cy)
            p.quadTo(cx, cy + .1 * r, cx + .11 * r, cy)
            cv.drawPath(p, paint(INK, stroke=.06 * r))
        else:
            sz = 1.25 if kind == 'wide' else 1.0
            sq = f.get('squint', 0)
            ow, oh = .095 * r * sz, .128 * r * sz * (1 - .45 * sq) * (1 - blink)
            cv.drawOval(R(cx - ow, cy - oh, cx + ow, cy + oh), paint(INK))
            if oh > .05 * r:
                cv.drawCircle(cx + .03 * r, cy - .045 * r, .034 * r * sz, paint('#ffffff'))
        ang, rs = brows[i]
        bx = x + s * .36 * r
        by = y - .26 * r - rs * r
        a = math.radians(ang)
        pin = (bx - s * .13 * r * math.cos(a), by + .13 * r * math.sin(a))
        pout = (bx + s * .13 * r * math.cos(a), by - .13 * r * math.sin(a))
        bc = sp.get('brow', dark(sp['hair'], .3))
        cv.drawPath(poly([pin, pout], close=False), paint(bc, stroke=.07 * r))
    my = y + .41 * r
    m = f.get('mouth', .6)
    mo = f.get('mopen', 0)
    w = .17 * r
    if mo > 0.01:
        p = skia.Path()
        p.moveTo(x - w * 1.1, my - .02 * r)
        p.cubicTo(x - w, my + .32 * r * mo, x + w, my + .32 * r * mo, x + w * 1.1, my - .02 * r)
        p.quadTo(x, my + .03 * r, x - w * 1.1, my - .02 * r)
        p.close()
        cv.save()
        cv.clipPath(p, skia.ClipOp.kIntersect, True)
        cv.drawPath(p, paint((110, 36, 44)))
        cv.drawCircle(x, my + .3 * r * mo, .13 * r, paint((236, 118, 124)))
        cv.drawRect(R(x - w, my - .05 * r, x + w, my + .03 * r), paint('#ffffff', 230))
        cv.restore()
    elif f.get('wavy'):
        p = skia.Path()
        p.moveTo(x - w, my)
        n = 4
        for k in range(n):
            x1 = x - w + (k + .5) * 2 * w / n
            x2 = x - w + (k + 1) * 2 * w / n
            p.quadTo(x1, my + (.05 if k % 2 else -.05) * r, x2, my)
        cv.drawPath(p, paint(INK, stroke=.05 * r))
    elif f.get('o'):
        cv.drawOval(R(x - .07 * r, my - .05 * r, x + .07 * r, my + .09 * r), paint((110, 36, 44)))
    else:
        if m < 0:
            w *= .85
        p = skia.Path()
        p.moveTo(x - w, my)
        p.quadTo(x, my + m * .17 * r, x + w, my)
        cv.drawPath(p, paint(INK, stroke=.058 * r))
    if sp.get('glasses'):
        for s in (-1, 1):
            cv.drawRRect(skia.RRect.MakeRectXY(R(x + s * ex - .19 * r, ey - .15 * r, x + s * ex + .19 * r, ey + .15 * r), .07 * r, .07 * r),
                         paint(INK, stroke=.045 * r))
        cv.drawPath(poly([(x - ex + .19 * r, ey - .03 * r), (x + ex - .19 * r, ey - .03 * r)], False), paint(INK, stroke=.045 * r))


kz.face = mface


# ---------------------------------------------------------------- body helpers
def U_(x, yf, r):
    return lambda p: (x + p[0] * r, yf + p[1] * r)


def arm(cv, x, yf, r, sp, s, el, hd, lift=0, hand_r=.18, sleeve=None):
    """One arm drawn on its own (so it can be layered above a table / duvet).
    s=-1 screen-left arm, s=+1 screen-right arm. el/hd in r units relative to (x, yf)."""
    U = U_(x, yf, r)
    sh = U((s * .6, -2.7 + lift))
    e, h_ = U(el), U(hd)
    kz._arm(cv, [sh, e, h_], sleeve or sp['top'], .32 * r)
    if hand_r:
        hand(cv, h_[0], h_[1], hand_r * r, sp['skin'])
    return h_


def collar(cv, x, yf, r, c='#ffffff', lift=0):
    """Small shirt collar points at the neckline."""
    U = U_(x, yf, r)
    for s in (-1, 1):
        cv.drawPath(poly([U((s * .02, -2.86 + lift)), U((s * .3, -2.98 + lift)), U((s * .2, -2.62 + lift))]), paint(c))


def waiter_vest(cv, x, yf, r, lift=0):
    """White shirt front, dark waistcoat lapels and a bow tie, drawn over the torso."""
    U = U_(x, yf, r)
    cv.drawPath(poly([U((-.3, -2.92 + lift)), U((.3, -2.92 + lift)), U((.06, -1.6)), U((-.06, -1.6))]), paint('#F7F5F2'))
    for k in range(3):
        cv.drawCircle(*U((0, -2.35 + lift * .5 + k * .32)), .035 * r, paint('#bdb7b0'))
    # bow tie
    cx, cy = U((0, -2.84 + lift))
    bt = skia.Path()
    bt.moveTo(cx, cy)
    bt.lineTo(cx - .2 * r, cy - .1 * r)
    bt.lineTo(cx - .2 * r, cy + .1 * r)
    bt.close()
    bt.moveTo(cx, cy)
    bt.lineTo(cx + .2 * r, cy - .1 * r)
    bt.lineTo(cx + .2 * r, cy + .1 * r)
    bt.close()
    cv.drawPath(bt, paint(INK))
    cv.drawCircle(cx, cy, .05 * r, paint(INK))


# ---------------------------------------------------------------- text block
def header_lines(cv, t, lines, y0=130, size=60, gap=78, x=90, t0=.1, stagger=.18, weight='bold'):
    """lines: list of [(text, colour), ...]."""
    for i, segs in enumerate(lines):
        k = eout(prog(t, t0 + i * stagger, t0 + .6 + i * stagger))
        aa = int(255 * k)
        xx = x
        yy = y0 + i * gap + 14 * (1 - k)
        for s, c in segs:
            xx += text(cv, s, xx, yy, font(weight, size), hexc(c), aa, anchor='l')


def card_path():
    return rrp(*CARD, 38)


def coin(cv, x, y, s, a=255, r=46):
    """Orange euro coin with soft glow."""
    if s <= 0.001 or a <= 0:
        return
    rr = r * s
    glow(cv, x, y, rr * 2.6, OR, int(60 * a / 255), mid=1)
    cv.saveLayerAlpha(None, int(a))
    shaded(cv, cp(x, y, rr), OR, OR_D, dx=-rr * .1, dy=-rr * .1)
    cv.drawCircle(x, y, rr * .78, paint((255, 210, 170), 90, stroke=rr * .06))
    text(cv, '€', x - rr * .02, y, font('bold', 62 * s * r / 46), '#ffffff')
    cv.restore()


def drop_shadow(cv, path, dy=8, blur=10, a=40):
    cv.save()
    cv.translate(0, dy)
    cv.drawPath(path, paint(INK, a, blur=blur))
    cv.restore()


def notification(cv, cx, cy, k, amount=None, w=760):
    """Phone-style notification banner centred at (cx, cy); k = pop progress (eback)."""
    if k <= 0:
        return
    cv.save()
    cv.translate(cx, cy)
    cv.scale(k, k)
    h = 150
    card = rrp(-w / 2, -h / 2, w / 2, h / 2, 34)
    drop_shadow(cv, card, 14, 22, 55)
    cv.drawPath(card, paint('#ffffff'))
    coin(cv, -w / 2 + 82, 0, 1.0, 255, r=44)
    amount = amount or money(42.5)
    text(cv, L('Payment request', 'Demande de paiement'), -w / 2 + 150, -26, font('bold', 34), hexc(INK), anchor='l')
    text(cv, L('now', 'maintenant'), w / 2 - 34, -26, font('med', 24), hexc(MUTED), anchor='r')
    f = font('med', 28)
    ww = text(cv, L('Your share of last night: ', f'Ta part d’hier soir{NB}: '), -w / 2 + 150, 26, f, '#55524f', anchor='l')
    text(cv, amount, -w / 2 + 150 + ww, 26, font('bold', 28), hexc(OR), anchor='l')
    cv.restore()
