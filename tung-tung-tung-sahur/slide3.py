"""Slide 3: the Tuncach monument. 1080x1440, same look as slides 1 and 2.

  0.0  first part of the sentence, the photo and its italic caption
  2.2  "was both venerated and feared,"
  4.2  "with stone carvings honouring him in prominent sites"
  5.3  a white line picks out his frame and eyes in the stone, then fades

Run:  python3 slide3.py      STILLS=3,7 OUT=/tmp python3 slide3.py
"""
import os
import skia
from slide import *                                   # noqa
from slide2 import draw_name, F, TR, L, Y0, LH, SAMP

NAME = 'tung-03-monument'
DUR, COVER = 9.5, 5.2
F_IT = font('med', 34, italic=True)
T2, T3, T_LINE, T_FADE = 2.2, 4.2, 5.3, (8.6, 9.2)
TEXT = [(0, 'It is thought that', 0), (0, None, 0),
        (1, 'was both venerated and feared,', T2), (1, 'with', T3),
        (2, 'stone carvings honouring him in', T3 + .08), (3, 'prominent sites', T3 + .16)]

PHOTO = skia.Image.open(os.path.join(HERE, 'monument.jpeg'))
PY, PH = 392, 944
PK = PH / PHOTO.height()
PW = PHOTO.width() * PK
PX = (W - PW) / 2


def _poly(pts):
    p = skia.Path()
    p.addPoly([skia.Point(*q) for q in pts], True)
    return p


def _oval(cx, cy, rx, ry, rot):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry))
    m = skia.Matrix()
    m.setRotate(rot)
    m.postTranslate(cx, cy)
    p.transform(m)
    return p


LINES = [(_poly([(301, 222), (553, 215), (581, 640), (606, 1040), (340, 1042), (317, 640)]), 0, 1.5),
         (_oval(371, 365, 42, 26, 4), 1.2, .55), (_oval(501, 362, 46, 28, 2), 1.4, .55)]


def draw_lines(cv, t):
    a = 1 - ease(prog(t, *T_FADE))
    for path, t0, d in LINES:
        p = eio(prog(t, T_LINE + t0, T_LINE + t0 + d))
        if p <= 0 or a <= 0:
            continue
        m = skia.PathMeasure(path, False)
        seg = skia.Path()
        m.getSegment(0, m.getLength() * p, seg, True)
        cv.drawPath(seg, paint(INK, .55 * a, stroke=12, blur=4))
        cv.drawPath(seg, paint(PAPER, a, stroke=6))


def draw(cv, t):
    x, row = L, 0
    sp = measure(' ', F) + 2 * TR + 3
    for r, s, t0 in TEXT:
        if r != row:
            x, row = L, r
        y = Y0 + r * LH
        if s is None:
            x += 3 + draw_name(cv, x, y, 1, 1, INK, PAPER)
            continue
        p = 1.0 if t0 == 0 else eout(prog(t, t0, t0 + .5))
        x += draw_text(cv, s, x, y + (1 - p) * 26, F, INK, p, TR) + sp
    p = eout(prog(t, 0, .7))
    z = 1 + .03 * ease(prog(t, 0, DUR))                # slow push in, inside a fixed frame
    cv.save()
    cv.translate(0, (1 - p) * 24)
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(PX, PY, PW, PH), True)
    cv.translate(PX + PW / 2, PY + PH * .4)
    cv.scale(PK * z, PK * z)
    cv.translate(-PHOTO.width() / 2, -PHOTO.height() * .4)
    cv.drawImage(PHOTO, 0, 0, SAMP)
    draw_lines(cv, t)
    cv.restore()
    draw_text(cv, 'Tuncach monument in Kilkenny', PX, PY + PH + 44, F_IT, INK, 1, -.6)
    cv.restore()


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
