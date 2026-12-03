"""'A scutter ban would likely require a complete overhaul of Guinness' recipe' — 5 s animation.

An ingredients card gets edited live: fibre-rich flaked barley is struck out, roasted barley is
swapped for activated charcoal (it stays black), an anti-diarrhoeal is added, and the card is
stamped REVISED. Edit the INGREDIENTS / changes below to change the jokes.

Run: python3 recipe_overhaul.py      (STILLS=1.0,2.5 for preview frames)
"""
import os, sys, math
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa

DUR = 5.0
L = 84
TITLE = 'A scutter ban would likely require a complete overhaul of Guinness’ recipe'

INGREDIENTS = ['Water', 'Malted barley', 'Roasted barley', 'Flaked barley', 'Hops', 'Yeast', 'Nitrogen']
STRIKE = {3: (1.05, 'fibre'), 2: (1.55, None)}          # row -> (time, note)
SWAP = {2: (1.85, 'Activated charcoal')}               # row -> (time, replacement)
ADD = (2.55, 'Loperamide, 2 mg')                     # new row
STAMP_T = 3.25

F_T = font('med', 66)
F_ROW = font('med', 46)
F_NUM = font('med', 26)
F_HEAD = font('semi', 26)
F_NOTE = font('med', 28)
F_BOX = font('med', 44)
F_STAMP = font('bold', 40)
TR_T = -2.2
TR_R = -1.0

TITLE_LH = 78
ROW_H = 100


def title_lines():
    return wrap(TITLE, F_T, W - 2 * L, TR_T)


def draw_title(cv, t):
    base = 170
    for i, ln in enumerate(title_lines()):
        p = eout(prog(t, 0.05 + i * 0.09, 0.6 + i * 0.09), 4)
        y = base + i * TITLE_LH
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(0, y - 74, W, y + 22))
        draw_text(cv, ln, L, y + (1 - p) * 80, F_T, INK, 1.0, TR_T)
        cv.restore()
    return base + (len(title_lines()) - 1) * TITLE_LH


def draw_card(cv, t, top):
    # header
    hp = eout(prog(t, 0.35, 0.8))
    draw_text(cv, 'GUINNESS DRAUGHT', L, top + 30, F_HEAD, INK, hp, 2.0)
    draw_text(cv, 'INGREDIENTS', W - L, top + 30, F_HEAD, GREY, hp, 2.0, anchor='r')
    rule_y = top + 54
    line(cv, L, rule_y, lerp(L, W - L, eio(prog(t, 0.3, 0.85))), rule_y, 3, INK, cap='butt')
    rows = INGREDIENTS + [ADD[1]]
    for i, name in enumerate(rows):
        is_new = i == len(INGREDIENTS)
        y0 = rule_y + i * ROW_H
        mid = y0 + ROW_H / 2
        base = mid + 16
        if is_new:
            p = eout(prog(t, ADD[0], ADD[0] + 0.4), 3)
        else:
            p = eout(prog(t, 0.42 + i * 0.05, 0.85 + i * 0.05), 3)
        if p <= 0:
            continue
        dy = (1 - p) * 26
        # row rule
        line(cv, L, y0 + ROW_H, lerp(L, W - L, p), y0 + ROW_H, 1.6, '#CFCFCF', cap='butt')
        if is_new:
            draw_text(cv, '+', L - 2, base + dy, F_ROW, INK, p)
        else:
            draw_text(cv, f'{i + 1:02d}', L, base - 4 + dy, F_NUM, GREY, p, 0.5)
        x = L + 72
        if is_new:
            box_word(cv, name, x - 12, base + dy, F_BOX, reveal=prog(t, ADD[0] + .1, ADD[0] + .45),
                     text_a=prog(t, ADD[0] + .3, ADD[0] + .55), padx=12, pad_top=40, pad_bot=16, track=TR_R)
            continue
        struck = STRIKE.get(i)
        sp = prog(t, struck[0], struck[0] + 0.28) if struck else 0.0
        ink = INK if sp <= 0 else GREY
        tw = draw_text(cv, name, x, base + dy, F_ROW, ink, p, TR_R)
        if sp > 0:
            sy = base - 15
            line(cv, x - 6, sy, x - 6 + (tw + 12) * eio(sp), sy, 4.5, INK, cap='butt')
            if struck[1]:
                draw_text(cv, struck[1], W - L, base - 2, F_NOTE, GREY, prog(t, struck[0] + .2, struck[0] + .45),
                          -0.3, anchor='r')
        sw = SWAP.get(i)
        if sw:
            q = prog(t, sw[0], sw[0] + 0.3)
            if q > 0:
                ax = x + tw + 22
                line(cv, ax, base - 15, ax + 46 * eio(q), base - 15, 3, INK, cap='butt')
                if q >= 1:
                    hd = skia.Path()
                    hd.moveTo(ax + 50, base - 15)
                    hd.lineTo(ax + 38, base - 23)
                    hd.lineTo(ax + 38, base - 7)
                    hd.close()
                    cv.drawPath(hd, paint(INK))
                box_word(cv, sw[1], ax + 64, base, F_BOX, reveal=prog(t, sw[0] + .15, sw[0] + .5),
                         text_a=prog(t, sw[0] + .35, sw[0] + .6), padx=12, pad_top=40, pad_bot=16, track=TR_R)
    return rule_y


def draw_stamp(cv, t, cx, cy):
    p = prog(t, STAMP_T, STAMP_T + 0.22)
    if p <= 0:
        return
    s = lerp(1.7, 1.0, ein(p, 2))
    a = clamp(p * 2.5)
    cv.save()
    cv.translate(cx, cy)
    cv.rotate(-9)
    cv.scale(s, s)
    txt = 'REVISED'
    w = measure(txt, F_STAMP, 5)
    hw, hh = w / 2 + 26, 40
    cv.saveLayerAlpha(None, int(255 * a))
    cv.drawRect(skia.Rect.MakeLTRB(-hw, -hh, hw, hh), paint(PAPER))
    cv.drawRect(skia.Rect.MakeLTRB(-hw, -hh, hw, hh), paint(INK, stroke=4, join='miter'))
    cv.drawRect(skia.Rect.MakeLTRB(-hw + 8, -hh + 8, hw - 8, hh - 8), paint(INK, stroke=1.6, join='miter'))
    draw_text(cv, txt, -w / 2, 14, F_STAMP, INK, 1.0, 5)
    cv.restore()
    cv.restore()


def draw(cv, t):
    tb = draw_title(cv, t)
    top = tb + 132
    draw_card(cv, t, top)
    draw_stamp(cv, t, W - L - 150, top + 54 + 5.5 * ROW_H)


if __name__ == '__main__':
    print(render('recipe_overhaul', DUR, draw))
