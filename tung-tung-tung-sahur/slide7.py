"""Slide 7: Noxa creates Tung Tung Tung Sahur. 1080x1440, same look as slides 1-6.

  0.0  opening words, with the tunger and kentongan standing as slide 6 left them
  1.6  they step aside and the log man from slide 1 draws himself between them; his name is boxed
  3.6  ", an AI-generated character"
  5.2  "drawing inspiration from the tunger and kentongan": both get a label and an arrow to him
  7.6  he knocks the bat three times

Run:  python3 slide7.py      STILLS=2,9 OUT=/tmp python3 slide7.py
"""
import os
import skia
from slide import *                                   # noqa
import slide1 as man
from slide2 import F, TR, L
from slide6 import TUNGER, KENT, SLIT, pen, F_LAB, SP

NAME = 'tung-07-noxa'
DUR, COVER = 10.5, 7.2
Y0, LH = 140, 66
T_MOVE, T_AI, T_FROM = 1.6, 3.6, 5.2
START = T_MOVE + .25                                   # the man's own clock starts here
man.KNOCKS = [k - START for k in (7.6, 8.05, 8.5)]
TEXT = [(0, 'On February 28 2025, Indonesian', 0), (1, 'TikToker Noxa created', 0),
        (2, '#Tung Tung Tung Sahur', T_MOVE), (2, ', an', T_AI), (3, 'AI-generated character', T_AI + .08),
        (4, 'drawing inspiration from the', T_FROM), (4, '_tunger', T_FROM),
        (5, 'and', T_FROM + .1), (5, '_kentongan', T_FROM + .1)]
MK, MX, MY = .80, 240, 512


def draw_text_block(cv, t):
    x, row = L, 0
    for r, s, t0 in TEXT:
        if r != row:
            x, row = L, r
        y = Y0 + r * LH
        if s[0] == '#':
            x += box_word(cv, s[1:], x, y, F, reveal=prog(t, t0, t0 + .5), text_a=prog(t, t0 + .1, t0 + .35),
                          padx=14, pad_top=46, pad_bot=15, track=TR) + 1
            continue
        p = 1.0 if t0 == 0 else eout(prog(t, t0, t0 + .5))
        w = draw_text(cv, s.lstrip('_'), x, y + (1 - p) * 26, F, INK, p, TR)
        if s[0] == '_':
            q = eout(prog(t, t0 + .5, t0 + .9))
            if q > 0:
                line(cv, x, y + 17, x + w * q, y + 17, 3.6, INK, cap='butt')
        x += w + SP


def place(cv, u, big, small, fn):
    cx, top, s = (lerp(a, b, u) for a, b in zip(big, small))
    cv.save()
    cv.translate(cx, top)
    cv.scale(s, s)
    fn(cv)
    cv.restore()


def tunger(cv):
    cv.translate(-419, -112)
    pen(cv, TUNGER, 99, 0, 1)


def kentongan(cv):
    cv.translate(0, 88)
    pen(cv, KENT, 99, 0, 1)
    cv.drawPath(SLIT, paint(INK))


def arrow(cv, x0, x1, y, p):
    if p <= 0:
        return
    x = lerp(x0, x1, eout(p))
    d = 1 if x1 > x0 else -1
    cv.drawLine(x0, y, x, y, paint(INK, stroke=5))
    h = skia.Path()
    h.moveTo(x - d * 15, y - 14); h.lineTo(x, y); h.lineTo(x - d * 15, y + 14)
    cv.drawPath(h, paint(INK, min(1, p * 3), stroke=5))


def draw(cv, t):
    draw_text_block(cv, t)
    u = eio(prog(t, T_MOVE, T_MOVE + .8))
    place(cv, u, (300, 442, 1.03), (160, 690, .6), tunger)
    place(cv, u, (720, 442, 1.07), (898, 690, .6), kentongan)
    m = t - START
    cv.save()
    cv.translate(MX, MY)
    cv.scale(MK, MK)
    man.draw_figure(cv, m)
    man.draw_shamrock(cv, m)
    man.draw_impact(cv, m)
    cv.restore()
    for cx, s, d in ((160, 'Tunger', .5), (892, 'Kentongan', .7)):
        a = T_FROM + d
        w = measure(s, F_LAB, -.5) + 28
        box_word(cv, s, cx - w / 2, 1222, F_LAB, reveal=prog(t, a, a + .35), text_a=prog(t, a + .1, a + .3),
                 padx=14, pad_top=37, pad_bot=14, track=-.5)
    arrow(cv, 222, 292, 860, prog(t, T_FROM + .9, T_FROM + 1.3))
    arrow(cv, 840, 784, 860, prog(t, T_FROM + 1.1, T_FROM + 1.5))


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
