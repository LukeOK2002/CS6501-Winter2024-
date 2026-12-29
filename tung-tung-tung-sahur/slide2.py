"""Slide 2: An Tuncach in the medieval manuscript. 1080x1440, same look as slide 1.

  0.0  the sentence types out over the manuscript photo, all of it on screen by 3 s
  2.0  the name is underlined on the page as it is typed

The name is the manuscript's own lettering, traced by trace_name.py (name.json).

Run:  python3 slide2.py      STILLS=3,8 OUT=/tmp python3 slide2.py
"""
import os, json
import skia
from slide import *                                   # noqa

NAME = 'tung-02-an-tuncach'
DUR, COVER = 7.0, 6.4
L, Y0, LH = 84, 140, 70
F = font('med', 52)
TR = -1.4

PHOTO = skia.Image.open(os.path.join(HERE, 'manuscript.jpeg'))
PH = 936
PK = PH / PHOTO.height()
PW = PHOTO.width() * PK
PX, PY = (W - PW) / 2, 462

LETTERS = json.load(open(os.path.join(HERE, 'name.json')))
NK = 1.32                                              # lettering size
NAME_PATH = skia.Path()
NAME_PATH.setFillType(skia.PathFillType.kEvenOdd)
for q in LETTERS['paths']:
    NAME_PATH.addPoly([skia.Point(*v) for v in q], True)


# where each traced letter ends, so the name can be typed letter by letter
_spans = []
for q in sorted(LETTERS['paths'], key=lambda q: min(v[0] for v in q)):
    a, b = min(v[0] for v in q), max(v[0] for v in q)
    if _spans and a < _spans[-1][1] - 1:
        _spans[-1][1] = max(b, _spans[-1][1])
    else:
        _spans.append([a, b])


class Name:
    """'An Tuncach' on a black box that grows letter by letter."""
    n = len(_spans)

    def draw(self, cv, x, y, k):
        end = LETTERS['w'] if k >= self.n else (_spans[k - 1][1] + _spans[k][0]) / 2
        w = end * NK + (34 if k >= self.n else 26)
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(x, y - 53, x + w, y + 15))
        cv.drawRect(skia.Rect.MakeLTRB(x, y - 53, x + w, y + 15), paint(INK))
        cv.clipRect(skia.Rect.MakeLTRB(x, y - 53, x + 17 + end * NK + (17 if k >= self.n else 0), y + 15))
        cv.translate(x + 17, y + 1 - LETTERS['h'] * NK)
        cv.scale(NK, NK)
        cv.drawPath(NAME_PATH, paint(PAPER))
        cv.restore()
        return w


TEXT = [['The first records of him appear in a'], ['medieval manuscript, where he was'],
        ['identified as', Name(), ', a'], ['supernatural creature which haunted'], ['the land at night']]
T_NAME = type_time(TEXT[:2] + [TEXT[2][:2]])           # the name has just been typed


SAMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())


def draw_photo(cv, t):
    p = eout(prog(t, 0, .7), 3)
    z = 1 + .012 * ease(prog(t, 0, DUR))
    cv.save()
    cv.translate(PX + PW / 2, PY + PH / 2 + (1 - p) * 60)
    cv.rotate((1 - p) * -1.6)
    cv.scale(PK * z, PK * z)
    cv.translate(-PHOTO.width() / 2, -PHOTO.height() / 2)
    cv.drawImage(PHOTO, 0, 0, SAMP, skia.Paint(AntiAlias=True))
    q = eio(prog(t, T_NAME - .1, T_NAME + .5))         # the name on the page itself
    if q > 0:
        line(cv, 306, 1108, 306 + 252 * q, 1108, 5, INK, cap='butt')
    cv.restore()


def draw(cv, t):
    typed(cv, TEXT, t, 0, F, L, Y0, LH, TR)
    draw_photo(cv, t)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
