"""Slide 5: An Tuncach disappears and comes back as the Tunger. 1080x1440, same look as slides 1-4.

  0.0  "After that, an Tuncach disappears from the historical record," types out over the manuscript page
  1.0  his ink fades off the parchment
  2.0  "reappearing centuries later as a [Tunger]..." types out as the museum photo and its caption take over

Run:  python3 slide5.py      STILLS=2,7 OUT=/tmp python3 slide5.py
"""
import os
import skia
from slide import *                                   # noqa
from slide2 import F, TR, L, SAMP

NAME = 'tung-05-tunger'
DUR, COVER = 8.0, 7.0
Y0, LH = 140, 66
T_GONE, T2 = (1.0, 2.0), 2.0
TEXT1 = [['After that, an Tuncach disappears'], ['from the historical record,']]
TEXT2 = [['reappearing centuries later as a'], ['#Tunger', ', a good luck charm carried'], ['by English sailors']]
CAPTION = ['Tunger, courtesy of the British Museum,', '16th century']
F_IT = font('med', 32, italic=True)

PAGE, BLANK, PHOTO = (skia.Image.open(os.path.join(HERE, f)) for f in ('manuscript.jpeg', 'blank.jpeg', 'tunger.jpeg'))
PY, PH = 432, 876
PW = PH * .75
PX = (W - PW) / 2


def draw(cv, t):
    typed(cv, TEXT1, t, 0, F, L, Y0, LH, TR)
    typed(cv, TEXT2, t, T2, F, L, Y0 + 2 * LH, LH, TR, pads=(16, 49, 17))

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
