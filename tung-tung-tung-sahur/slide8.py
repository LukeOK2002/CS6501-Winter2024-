"""Slide 8: the spice bag t-shirt. Static 1080x1440. tshirt.png is luke's earlier promo slide; its shirts
are kept, moved down a little; the text is new and the price tag is painted out. Run: python3 slide8.py"""
import os
import numpy as np
import skia
from PIL import Image
from slide import *                                   # noqa

L, Y0, LH, DROP = 84, 132, 63, 40
F, TR = font('med', 49), -1.3
LINES = ['Celebrate Ireland and Asia’s cultural', 'ties with our spice bag t-shirt! Hand', 'designed in Cork by independent',
         'tattoo artist']
HANDLE = '@billyvalentinetattoos'


def _promo():
    """The promo with its price tag painted out: cloth blended from just above to just below it."""
    a = np.asarray(Image.open(os.path.join(HERE, 'tshirt.png')).convert('RGB'), float).copy()
    x0, x1, y0, y1 = 798, 1025, 1255, 1353
    top, bot = a[y0 - 14:y0, x0:x1].mean(0), a[y1:y1 + 14, x0:x1].mean(0)
    k = np.linspace(0, 1, y1 - y0)[:, None, None]
    grain = a[y0 - (y1 - y0) - 14:y0 - 14, x0:x1]
    a[y0:y1, x0:x1] = top * (1 - k) + bot * k + grain - grain.mean(0)
    out = np.full(a.shape[:2] + (4,), 255, np.uint8)
    out[..., :3] = np.clip(np.round(a), 0, 255)
    return skia.Image.fromarray(out, colorType=skia.kRGBA_8888_ColorType)


PROMO = _promo()


def draw(cv, t=0):
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, 300 + DROP, W, H))    # leaves the old text behind
    cv.drawImage(PROMO, 0, DROP)
    cv.restore()
    for i, s in enumerate(LINES):
        w = draw_text(cv, s, L, Y0 + i * LH, F, INK, 1, TR)
    box_word(cv, HANDLE, L + w + 14, Y0 + (len(LINES) - 1) * LH, F, padx=14, pad_top=44, pad_bot=15, track=TR)


if __name__ == '__main__':
    out = os.environ.get('OUT', os.path.join(HERE, 'out'))
    os.replace(render('q', 1, draw, out_dir=out, stills='0')[0], os.path.join(out, 'tung-08-tshirt.png'))
