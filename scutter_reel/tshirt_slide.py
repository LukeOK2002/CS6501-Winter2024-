"""'Support the scutter extremists with our new t-shirt' -- static 1080x1440 slide.

Run: python3 tshirt_slide.py  ->  tshirt_slide.png   (shirt image: tshirt_mockup.png, transparent background)
"""
import os, sys
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

L = 84
TITLE = 'Support the scutter extremists with our new t-shirt, available from the link in our bio'
F_T = font('med', 66)
TR_T, TITLE_LH = -2.2, 76
SHIRT_W = 900                    # shirt width on the slide


def draw(cv):
    tl = wrap(TITLE, F_T, W - 2 * L, TR_T)
    for i, ln in enumerate(tl):
        draw_text(cv, ln, L, 160 + i * TITLE_LH, F_T, INK, 1.0, TR_T)
    top = 160 + (len(tl) - 1) * TITLE_LH + 80
    img = skia.Image.open(os.path.join(HERE, 'tshirt_mockup.png'))
    h = img.height() * SHIRT_W / img.width()
    y = top + (H - 40 - top - h) / 2                 # centred in the space under the title
    cv.drawImageRect(img, skia.Rect.MakeXYWH((W - SHIRT_W) / 2, y, SHIRT_W, h),
                     skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))


if __name__ == '__main__':
    surf = skia.Surface(W, H)
    cv = surf.getCanvas()
    cv.clear(col(PAPER))
    draw(cv)
    out = os.path.join(os.environ.get('OUT', HERE), 'tshirt_slide.png')
    surf.makeImageSnapshot().save(out)
    print(out)
