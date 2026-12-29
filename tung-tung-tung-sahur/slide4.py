"""Slide 4: the English chroniclers' quote. Static 1080x1440, laid out like the scutter carousel's
quote slide (scutter_reel/quote_slide.py). Run: python3 slide4.py"""
import os, re
from slide import *                                   # noqa

L, PAD, LH = 84, 60, 74
TITLE = 'Further details are provided by English chroniclers of the time'
QUOTE = ['“Iras-folk fear the tuncach,', 'a wilde beast that roams', 'the ground; he who hears',
         'his rattle-din shall surely', 'die. They say he has a', 'timber-body, hound-legs,',
         'and wildcat’s eyen”']
F_T, F_Q, F_UP = font('med', 76), font('med', 54, italic=True), font('med', 54)
TR_T, TR_Q = -2.4, -1.0


SOURCE = '— Anglo-Saxon chronicles, 10th century'


def quote_line(cv, s, x, y):
    """One line of the quote. '*words*' sit in a black box; '_word_' is upright, to stand out from the italics."""
    for part in re.findall(r'\*[^*]+\*|_[^_]+_|[^*_]+', s):
        boxed, f = part[0] == '*', F_UP if part[0] == '_' else F_Q
        part = part.strip('*_')
        x += 8 if f is F_UP else 0                    # clear the slant of the word before
        w = measure(part, f, TR_Q)
        if boxed:
            x += 0 if x == L + PAD else 14
            cv.drawRect(skia.Rect.MakeLTRB(x - 12, y - 49, x + w + 14, y + 17), paint(INK))
        draw_text(cv, part, x, y, f, PAPER if boxed else INK, 1, TR_Q)
        x += w + TR_Q + (16 if boxed else 0)


def quote_page(cv, title, ql, source, src_size=40):
    """Title, boxed italic quote (ready-broken lines) and its source."""
    tl = wrap(title, F_T, W - 2 * L, TR_T)
    assert all(measure(q, F_Q, TR_Q) <= W - 2 * L - 2 * PAD + 30 for q in ql)
    assert measure(source, font('semi', src_size), -.8) <= W - 2 * L
    for i, ln in enumerate(tl):
        draw_text(cv, ln, L, 186 + i * 88, F_T, INK, 1, TR_T)
    bottom = 186 + (len(tl) - 1) * 88 + 24
    bh = PAD * 2 + (len(ql) - 1) * LH + 54 * .95
    top = bottom + (H - 80 - bottom - bh) * .42
    cv.drawRect(skia.Rect.MakeLTRB(L, top, W - L, top + bh), paint(INK, stroke=2.5, join='miter'))
    hang = measure('“', F_Q) + TR_Q                   # the opening quote mark hangs outside the text
    for i, ln in enumerate(ql):
        quote_line(cv, ln, L + PAD - (hang if i == 0 else 0), top + PAD + 40 + i * LH)
    draw_text(cv, source, L, top + bh + 72, font('semi', src_size), INK, 1, -.8)


def draw(cv, t=0):
    quote_page(cv, TITLE, QUOTE, SOURCE)


if __name__ == '__main__':
    out = os.environ.get('OUT', os.path.join(HERE, 'out'))
    os.replace(render('q', 1, draw, out_dir=out, stills='0')[0], os.path.join(out, 'tung-04-chroniclers.png'))
