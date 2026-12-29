"""Slide 5: An Tuncach disappears and comes back as the Tunger. 1080x1440, same look as slides 1-4.

  0.0  "After that, An Tuncach disappears from the historical record," over the manuscript page
  1.4  his ink fades off the parchment
  3.8  "reappearing centuries later as a [Tunger]": the museum photo and its caption take over
  6.0  "a good luck charm carried by English sailors"

Run:  python3 slide5.py      STILLS=2,7 OUT=/tmp python3 slide5.py
"""
import os
import skia
from slide import *                                   # noqa
from slide2 import draw_name, F, TR, L, SAMP

NAME = 'tung-05-tunger'
DUR, COVER = 10.0, 9.0
Y0, LH = 140, 66
T_GONE, T2, T_BOX, T3 = (1.4, 2.9), 3.8, 4.4, 6.0
NAME_BOX, TUNGER = object(), object()
TEXT = [(0, 'After that,', 0), (0, NAME_BOX, 0), (0, 'disappears', 0), (1, 'from the historical record,', 0),
        (2, 'reappearing centuries later as a', T2), (3, TUNGER, T_BOX), (3, ', a good luck charm carried', T3),
        (4, 'by English sailors', T3 + .08)]
CAPTION = ['Tunger, courtesy of the British Museum,', '16th century']
F_IT = font('med', 32, italic=True)

PAGE, BLANK, PHOTO = (skia.Image.open(os.path.join(HERE, f)) for f in ('manuscript.jpeg', 'blank.jpeg', 'tunger.jpeg'))
PY, PH = 432, 876
PW = PH * .75
PX = (W - PW) / 2


def draw(cv, t):
    x, row = L, 0
    sp = measure(' ', F) + 2 * TR + 3
    for r, s, t0 in TEXT:
        if r != row:
            x, row = L, r
        y = Y0 + r * LH
        if s is NAME_BOX:
            x += 3 + draw_name(cv, x, y, 1, 1, INK, PAPER) + sp - 5
        elif s is TUNGER:
            x += 3 + box_word(cv, 'Tunger', x, y, F, reveal=prog(t, t0, t0 + .35), text_a=prog(t, t0 + .1, t0 + .3),
                              padx=16, pad_top=49, pad_bot=17, track=TR)
        else:
            p = 1.0 if t0 == 0 else eout(prog(t, t0, t0 + .5))
            x += draw_text(cv, s, x, y + (1 - p) * 26, F, INK, p, TR) + sp

    def picture(img, a, z):
        if a <= 0:
            return
        cv.save()
        cv.translate(PX + PW / 2, PY + PH / 2)
        cv.scale(z * PH / img.height(), z * PH / img.height())
        cv.drawImage(img, -img.width() / 2, -img.height() / 2, SAMP, skia.Paint(AntiAlias=True, Alphaf=a))
        cv.restore()

    swap = ease(prog(t, T2, T2 + .8))
    cv.save()
    cv.clipRect(skia.Rect.MakeXYWH(PX, PY, PW, PH), True)
    if swap < 1:
        picture(PAGE, 1, 1)
        picture(BLANK, ease(prog(t, *T_GONE)), 1)
    picture(PHOTO, swap, 1 + .04 * ease(prog(t, T2, DUR)))
    cv.restore()
    for i, s in enumerate(CAPTION):
        draw_text(cv, s, PX, PY + PH + 42 + i * 40, F_IT, INK, swap, -.6)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
