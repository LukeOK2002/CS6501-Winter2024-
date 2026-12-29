"""Slide 2: An Tuncach in the medieval manuscript. 1080x1440, same look as slide 1.

  0.0  first half of the sentence and the manuscript photo
  2.5  "where he was identified as [An Tuncach]"; the name is underlined on the page
  5.0  "a supernatural creature which haunted the land at night"
  6.6  night falls down the slide; only the eyes stay lit, and blink

The name is the manuscript's own lettering, traced by trace_name.py (name.json).

Run:  python3 slide2.py      STILLS=3,8 OUT=/tmp python3 slide2.py
"""
import os, json
import skia
from slide import *                                   # noqa

NAME = 'tung-02-an-tuncach'
DUR, COVER = 10.0, 6.4
L, Y0, LH = 84, 140, 70
F = font('med', 52)
TR = -1.4
T2, T_BOX, T3, T_NIGHT = 2.5, 3.1, 5.0, (6.6, 7.7)
BLINKS = [8.35, 8.62, 9.5]

PHOTO = skia.Image.open(os.path.join(HERE, 'manuscript.jpeg'))
PH = 936
PK = PH / PHOTO.height()
PW = PHOTO.width() * PK
PX, PY = (W - PW) / 2, 462

# (line, text, time it arrives); None is the Gaelic box
TEXT = [(0, 'The first records of him appear in a', 0), (1, 'medieval manuscript,', 0),
        (1, 'where he was', T2), (2, 'identified as', T2 + .1), (2, None, T_BOX),
        (2, ', a', T3), (3, 'supernatural creature which haunted', T3 + .08), (4, 'the land at night', T3 + .16)]


LETTERS = json.load(open(os.path.join(HERE, 'name.json')))
NK = 1.32                                              # lettering size
NAME_PATH = skia.Path()
NAME_PATH.setFillType(skia.PathFillType.kEvenOdd)
for q in LETTERS['paths']:
    NAME_PATH.addPoly([skia.Point(*v) for v in q], True)


def draw_name(cv, x, y, p, a, ink, paper):
    """'An Tuncach' on a box that wipes in from the left; returns the box width."""
    w = LETTERS['w'] * NK + 34
    if p > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(x, y - 53, x + w * eout(p), y + 15))
        cv.drawRect(skia.Rect.MakeLTRB(x, y - 53, x + w, y + 15), paint(ink))
        cv.translate(x + 17, y + 1 - LETTERS['h'] * NK)
        cv.scale(NK, NK)
        cv.drawPath(NAME_PATH, paint(paper, a))
        cv.restore()
    return w


def draw_words(cv, t, ink, paper):
    x, row = L, 0
    sp = measure(' ', F) + 2 * TR
    for r, s, t0 in TEXT:
        if r != row:
            x, row = L, r
        y = Y0 + r * LH
        if s is None:
            p = prog(t, t0, t0 + .35)
            x += 3 + draw_name(cv, x, y, p, prog(t, t0 + .1, t0 + .3), ink, paper)
            continue
        p = 1.0 if t0 == 0 else eout(prog(t, t0, t0 + .5))
        x += draw_text(cv, s, x, y + (1 - p) * 26, F, ink, p, TR) + sp + 3


def eye_path():
    p = skia.Path()
    for m in (lambda x: x, lambda x: 862.5 - x):       # the right eye mirrors the left
        p.moveTo(m(322), 256)
        p.cubicTo(m(348), 246, m(368), 238, m(388), 250)
        p.cubicTo(m(402), 260, m(407), 276, m(410), 294)
        p.cubicTo(m(385), 298, m(352), 292, m(338), 268)
        p.close()
    return p


EYES = eye_path()
DIM = skia.ColorFilters.Matrix([.21, 0, 0, 0, 0, 0, .21, 0, 0, 0, 0, 0, .23, 0, 0, 0, 0, 0, 1, 0])
SAMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())


def lid(t):
    """1 = eyes open, 0 = shut."""
    o = 1.0
    for b in BLINKS:
        o = min(o, abs(t - b) / .1)
    return ease(o)


def draw_photo(cv, t, night):
    p = eout(prog(t, 0, .7), 3)
    z = 1 + .012 * ease(prog(t, 0, DUR))
    cv.save()
    cv.translate(PX + PW / 2, PY + PH / 2 + (1 - p) * 60)
    cv.rotate((1 - p) * -1.6)
    cv.scale(PK * z, PK * z)
    cv.translate(-PHOTO.width() / 2, -PHOTO.height() / 2)
    pt = skia.Paint(AntiAlias=True)
    if night:
        pt.setColorFilter(DIM)
    cv.drawImage(PHOTO, 0, 0, SAMP, pt)
    q = eio(prog(t, T_BOX + .15, T_BOX + .75))         # the name on the page itself
    if q > 0 and not night:
        line(cv, 306, 1108, 306 + 252 * q, 1108, 5, INK, cap='butt')
    if night:
        o = lid(t)
        if o > .03:
            cv.save()
            cv.translate(0, 268); cv.scale(1, o); cv.translate(0, -268)
            cv.drawPath(EYES, paint('#F3E3B8', .5, blur=16))
            cv.clipPath(EYES, True)
            cv.translate(0, 268); cv.scale(1, 1 / o); cv.translate(0, -268)
            glow = skia.Paint(AntiAlias=True)
            glow.setColorFilter(skia.ColorFilters.Matrix([1.25, 0, 0, 0, 0, 0, 1.2, 0, 0, 0, 0, 0, 1.05, 0, 0,
                                                          0, 0, 0, 1, 0]))
            cv.drawImage(PHOTO, 0, 0, SAMP, glow)
            cv.restore()
    cv.restore()


def draw(cv, t):
    edge = H * eio(prog(t, *T_NIGHT))
    if edge < H:
        draw_words(cv, t, INK, PAPER)
        draw_photo(cv, t, False)
    if edge > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(0, 0, W, edge))
        cv.clear(col(INK))
        draw_words(cv, t, PAPER, INK)
        draw_photo(cv, t, True)
        cv.restore()


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
