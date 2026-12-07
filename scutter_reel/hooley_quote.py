"""'Homebrewing leaders have spoken out ...' — static 1080x1440 quote slide with a dithered portrait.

The portrait is not in the repo: put the photo at photos/hooley_homebrew.png (or pass a path).
Run: python3 hooley_quote.py [photo.png]  ->  hooley_homebrew_quote.png
"""
import os, sys
import numpy as np
import skia
from PIL import Image, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

L = 84
TITLE = 'Homebrewing leaders have spoken out in support of the so-called ‘scutter extremists’'
Q_PLAIN = ('In the past I have defended the right of the scutter extremists to engage in armed struggle. '
           'I did so because there was no alternative for those who would not bend the knee, however, ')
Q_UNDER = 'I am not, nor ever have been a member of the Scutter Defence Forces'
NAME, HANDLE = 'Fianna F\u00e1il insider', ''   # anonymous source: no handle

F_T = font('med', 66)
TR_T, TITLE_LH = -2.2, 76
F_Q = font('med', 40, italic=True)
TR_Q, Q_LH = -0.8, 54
Q_PAD = 44
F_NAME = font('semi', 34)
F_HANDLE = font('med', 28)

PHOTO_W = 620                   # portrait width on the slide; it bleeds off the bottom and right edges
PHOTO_DROP = 80                 # px of jumper cropped off the bottom, to clear the quote box
DOT = 2                         # dither dot size, slide px


# ---------------------------------------------------------------- portrait
def dithered(path, width, dot=DOT):
    """Greyscale, local contrast to bring out the cable knit, then Atkinson dither at `dot` px."""
    im = Image.open(path).convert('RGB')
    g = ImageOps.grayscale(im)
    gw = width // dot
    gh = round(g.height * gw / g.width)
    g = g.resize((gw, gh), Image.LANCZOS)
    g = g.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=0))
    a = np.asarray(g, np.float32) / 255.0
    white = a > 0.93                                  # the cut-out background stays clean paper
    # tone curve: navy knit a dark grey that keeps its cables, the grey jumper a mid-tone
    a = np.interp(a, [0, 0.12, 0.18, 0.24, 0.30, 0.45, 0.58, 0.76, 0.92, 1],
                     [0, 0.02, 0.10, 0.20, 0.36, 0.44, 0.50, 0.64, 0.86, 1])
    out = np.zeros_like(a, dtype=bool)
    e = a.copy()
    h, w = e.shape
    for y in range(h):
        for x in range(w):
            old = e[y, x]
            new = 1.0 if old >= 0.5 else 0.0
            out[y, x] = new > 0.5
            err = (old - new) / 8.0                   # Atkinson: 6/8 of the error, spread wide
            for dx, dy in ((1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and yy < h:
                    e[yy, xx] += err
    out |= white
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = np.where(out[..., None], 255, 0)
    rgba[..., 3] = 255
    rgba = np.repeat(np.repeat(rgba, dot, 0), dot, 1)            # chunky square dots
    return skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType)


# ---------------------------------------------------------------- quote layout
def quote_words():
    """[(word, underlined)] with the curly quotes attached to the first and last words."""
    ws = [(w, False) for w in Q_PLAIN.split()] + [(w, True) for w in Q_UNDER.split()]
    ws[0] = ('“' + ws[0][0], ws[0][1])
    ws[-1] = (ws[-1][0] + '”', ws[-1][1])
    return ws


def quote_layout(maxw):
    sp = measure(' ', F_Q) + TR_Q
    lines, cur, x = [], [], 0.0
    for w, u in quote_words():
        ww = measure(w, F_Q, TR_Q)
        if cur and x + sp + ww > maxw:
            lines.append(cur)
            cur, x = [], 0.0
        if cur:
            x += sp
        cur.append((w, u, x, ww))
        x += ww
    lines.append(cur)
    return lines


def draw(cv, photo):
    tl = wrap(TITLE, F_T, W - 2 * L, TR_T)
    for i, ln in enumerate(tl):
        draw_text(cv, ln, L, 160 + i * TITLE_LH, F_T, INK, 1.0, TR_T)
    # portrait, bottom right, bleeding off the edges
    cv.drawImage(photo, W - photo.width(), H - photo.height() + PHOTO_DROP)
    # the quote box
    inner = W - 2 * L - 2 * Q_PAD
    ql = quote_layout(inner)
    top = 160 + (len(tl) - 1) * TITLE_LH + 72
    bh = 2 * Q_PAD + (len(ql) - 1) * Q_LH + 40 * 0.95
    box = skia.Rect.MakeLTRB(L, top, W - L, top + bh)
    cv.drawRect(box, paint(PAPER))
    cv.drawRect(box, paint(INK, stroke=2.5, join='miter'))
    y = top + Q_PAD + 40 * 0.74
    hang = measure('“', F_Q) + TR_Q              # hanging punctuation for the opening quote
    for i, ln in enumerate(ql):
        x0 = L + Q_PAD - (hang if i == 0 else 0)
        for w, u, x, ww in ln:
            draw_text(cv, w, x0 + x, y, F_Q, INK, 1.0, TR_Q)
        # underline the denial: one rule per line, from its first underlined word to its last
        us = [(x, ww, w) for w, u, x, ww in ln if u]
        if us:
            xa = us[0][0]
            xb = us[-1][0] + us[-1][1]
            if us[-1][2].endswith('”'):
                xb -= measure('”', F_Q) + TR_Q
            line(cv, x0 + xa - 2, y + 9, x0 + xb + 2, y + 9, 2.6, INK, cap='butt')
        y += Q_LH
    # attribution, under the box on the left
    ya = top + bh + 64
    draw_text(cv, '— ' + NAME, L, ya, F_NAME, INK, 1.0, -0.8)
    if HANDLE:
        draw_text(cv, HANDLE, L + measure('— ', F_NAME, -0.8), ya + 40, F_HANDLE, GREY, 1.0, -0.4)
    return box


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'photos', 'hooley_homebrew.png')
    photo = dithered(src, PHOTO_W)
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    cv = surf.getCanvas()
    cv.clear(col(PAPER))
    draw(cv, photo)
    out = os.path.join(os.environ.get('OUT', HERE), 'hooley_homebrew_quote.png')
    surf.makeImageSnapshot().save(out)
    print(out)
