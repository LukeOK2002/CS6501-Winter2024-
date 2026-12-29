"""Slide 7: Noxa creates Tung Tung Tung Sahur. 1080x1440, same look as slides 1-6.

  0.0  opening words over an empty DALL·E prompt screen
  0.7  the prompt types itself in; Generate is pressed at 3.2
  1.0  the rest of the sentence arrives in three parts, all of it readable by 4 s
  3.4  the image forms out of noise, step by step

Run:  python3 slide7.py      STILLS=2,9 OUT=/tmp python3 slide7.py
"""
import os
import numpy as np
import skia
from PIL import Image, ImageFilter
from slide import *                                   # noqa
from slide2 import F, TR, L

NAME = 'tung-07-noxa'
DUR, COVER = 10.0, 9.5
Y0, LH = 140, 66
SP = measure(' ', F) + 2 * TR + 3
T_TYPE, T_CLICK, T_GEN, T_NAME, T_AI, T_FROM = (.7, 2.9), 3.2, (3.4, 6.4), 1.0, 2.0, 3.2
PROMPT = 'draw a pentungan sahur with a face and legs'
TEXT = [(0, 'On February 28 2025, Indonesian', 0), (1, 'TikToker Noxa created', 0),
        (2, '#Tung Tung Tung Sahur', T_NAME), (2, 'using an AI', T_AI), (3, 'image model,', T_AI + .08),
        (3, 'drawing inspiration', T_FROM), (4, 'from', T_FROM + .08), (4, '_tunger', T_FROM + .08),
        (4, 'folklore', T_FROM + .08)]
F_UI, F_HEAD, F_BTN = font('med', 29), font('semi', 36), font('semi', 27)

FIELD = skia.Rect.MakeLTRB(L, 522, W - L, 594)
BTN = skia.Rect.MakeLTRB(W - L - 168, 530, W - L - 8, 586)
SZ = 792
IX, IY = (W - SZ) // 2, 612

FULL = Image.open(os.path.join(HERE, 'noxa.jpeg')).convert('RGB').resize((SZ, SZ), Image.LANCZOS)
STEPS = 16
_rng = np.random.default_rng(3)


def _step(k):
    """The picture after k of STEPS denoising steps: coarse shapes first, detail last."""
    q = k / STEPS
    if k >= STEPS:
        a = np.asarray(FULL, float)
    else:
        a = np.asarray(FULL.filter(ImageFilter.GaussianBlur(70 * (1 - q) ** 2.2 + .5)), float)
        g = 0.0
        for cell, amp in ((16, .5), (4, .8)):          # coarse and fine noise
            n = SZ // cell + 1
            g = g + amp * np.repeat(np.repeat(_rng.normal(0, 1, (n, n, 3)), cell, 0), cell, 1)[:SZ, :SZ]
        m = q ** .8
        a = (128 + (a - 128) * m) + g * 78 * (1 - q) ** 1.5
    out = np.full((SZ, SZ, 4), 255, np.uint8)
    out[..., :3] = np.clip(a, 0, 255)
    return skia.Image.fromarray(out, colorType=skia.kRGBA_8888_ColorType)


FRAMES = [_step(k) for k in range(STEPS + 1)]


def draw_text_block(cv, t):
    x, row = L, 0
    for r, s, t0 in TEXT:
        if r != row:
            x, row = L, r
        y = Y0 + r * LH
        if s[0] == '#':
            x += box_word(cv, s[1:], x, y, F, reveal=prog(t, t0, t0 + .5), text_a=prog(t, t0 + .1, t0 + .35),
                          padx=14, pad_top=46, pad_bot=15, track=TR) + SP - 4
            continue
        p = 1.0 if t0 == 0 else eout(prog(t, t0, t0 + .5))
        w = draw_text(cv, s.lstrip('_'), x, y + (1 - p) * 26, F, INK, p, TR)
        if s[0] == '_':
            q = eout(prog(t, t0 + .5, t0 + .9))
            if q > 0:
                line(cv, x, y + 17, x + w * q, y + 17, 3.6, INK, cap='butt')
        x += w + SP


def draw_screen(cv, t):
    draw_text(cv, 'DALL·E', L, 505, F_HEAD, INK, 1, -.5)
    if T_GEN[0] <= t < T_GEN[1]:
        draw_text(cv, 'Generating' + '.' * (1 + int((t - T_GEN[0]) * 3) % 3), W - L - 172, 505, F_UI, GREY, 1, -.4)
    # the prompt field
    cv.drawRoundRect(FIELD, 14, 14, paint(INK, stroke=3))
    n = int(round(len(PROMPT) * prog(t, *T_TYPE)))
    x, y = L + 24, 568
    if n == 0:
        draw_text(cv, 'Describe an image', x + 6, y, F_UI, '#A8A8A8', 1, -.5)
    w = draw_text(cv, PROMPT[:n], x, y, F_UI, INK, 1, -.5) if n else 0
    typing = T_TYPE[0] <= t <= T_TYPE[1]
    if t < T_CLICK and (typing or int(t * 2.4) % 2 == 0):
        line(cv, x + w + 3, 543, x + w + 3, 574, 2.6, INK, cap='butt')
    # Generate: outlined until there is a prompt, pressed at T_CLICK
    k = 1 - .07 * max(0, 1 - abs(t - T_CLICK) / .12)
    cv.save()
    cv.translate(BTN.centerX(), BTN.centerY()); cv.scale(k, k); cv.translate(-BTN.centerX(), -BTN.centerY())
    cv.drawRoundRect(BTN, 10, 10, paint(INK if n else '#BDBDBD'))
    draw_text(cv, 'Generate', BTN.centerX(), 567, F_BTN, PAPER, 1, -.4, anchor='c')
    cv.restore()
    # the picture
    box = skia.Rect.MakeXYWH(IX, IY, SZ, SZ)
    rr = skia.RRect.MakeRectXY(box, 14, 14)
    cv.save()
    cv.clipRRect(rr, True)
    if t < T_GEN[0]:
        cv.drawRect(box, paint('#F1F1F1'))
    else:
        f = STEPS * prog(t, *T_GEN)
        i = int(f)
        cv.drawImage(FRAMES[i], IX, IY)
        if i < STEPS:                                   # short dissolve into the next step
            a = ease(prog(f - i, .45, 1))
            cv.drawImage(FRAMES[i + 1], IX, IY, skia.SamplingOptions(), skia.Paint(Alphaf=a))
    cv.restore()
    if t < T_GEN[0] + .3:
        cv.drawRRect(rr, paint(INK, 1 - prog(t, T_GEN[0], T_GEN[0] + .3), stroke=3))


def draw(cv, t):
    draw_text_block(cv, t)
    draw_screen(cv, t)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills=str(COVER))[0], os.path.join(out, NAME + '.png'))
