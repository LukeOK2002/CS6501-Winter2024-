"""'According to a source within Fianna Fáil' — static 1080x1440 quote slide.

Space Grotesk ships no italic, so the quote uses a synthetic oblique (skewed Medium).
Run: python3 quote_slide.py  ->  fianna_fail_quote.png
"""
import os, sys
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

L = 84
TITLE = 'According to a source within Fianna Fáil'
QUOTE = ('“There’s been a real push to eliminate scutter, the fact we’ve had to come to '
         'this point is a national embarrassment”')

F_T = font('med', 76)
F_Q = font('med', 54, italic=True)
TR_T = -2.4
TR_Q = -1.0
ATTRIB = '\u2014 Fianna F\u00e1il insider'
F_NAME = font('semi', 40)


def layout():
    tl = wrap(TITLE, F_T, W - 2 * L, TR_T)
    pad = 60
    ql = wrap(QUOTE, F_Q, W - 2 * L - 2 * pad, TR_Q)
    return tl, ql, pad


def draw(cv, t=99.0):
    tl, ql, pad = layout()
    base = 186
    for i, ln in enumerate(tl):
        draw_text(cv, ln, L, base + i * 88, F_T, INK, 1.0, TR_T)
    title_bottom = base + (len(tl) - 1) * 88 + 24
    lh = 74
    bh = pad * 2 + (len(ql) - 1) * lh + 54 * 0.95
    top = title_bottom + (H - 80 - title_bottom - bh) * 0.42
    box = skia.Rect.MakeLTRB(L, top, W - L, top + bh)
    cv.drawRect(box, paint(PAPER))
    cv.drawRect(box, paint(INK, stroke=2.5, join='miter'))
    y = top + pad + 54 * 0.74
    hang = measure('\u201c', F_Q) + TR_Q          # hanging punctuation for the opening quote
    for i, ln in enumerate(ql):
        draw_text(cv, ln, L + pad - (hang if i == 0 else 0), y, F_Q, INK, 1.0, TR_Q)
        y += lh
    draw_text(cv, ATTRIB, L, top + bh + 72, F_NAME, INK, 1.0, -0.8)    # attribution, under the box


if __name__ == '__main__':
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    cv = surf.getCanvas()
    cv.clear(col(PAPER))
    draw(cv)
    out = os.path.join(os.environ.get('OUT', HERE), 'fianna_fail_quote.png')
    surf.makeImageSnapshot().save(out)
    print(out)
