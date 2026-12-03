"""Slide - "Not paying Revolut requests allows for more financial flexibility": a tight monthly budget that frees up
once the Revolut requests are dropped."""
from mono import *
from ireland_chart import wrap

DUR = 11.5
TITLE = wrap([("Not paying Revolut requests allows for ", INK), ("more financial flexibility.", OR)], font('bold', 56), 900)

PAY = 1900                                   # monthly take-home pay (EUR)
CATS = [('Rent', 1150, 'rent'), ('Food', 420, 'food'), ('Gym', 45, 'gym'), ('Revolut requests', 213, 'req')]
LEFT0 = PAY - sum(v for _, v, _ in CATS)     # 72
REQ = 213

T_DROP = [1.3, 1.85, 2.35, 2.85]             # each category drops into the budget
T_TIGHT = 3.7                                # "left over" + % spent appear
T_RM = 5.2                                   # requests are struck out and removed
T_FREE = T_RM + .7                           # left-over space opens up
T_BADGE = T_FREE + 1.1

# budget column
BX0, BX1, BY0, BY1 = 140, 380, 590, 1300
PX = (BY1 - BY0) / PAY
GAP = 4
ROW_X = 470
ROW_GAP = 74

GREYS = {'rent': (70, 68, 74), 'food': (118, 114, 118), 'gym': (166, 161, 162)}


def eur(v):
    return '€{:,.0f}'.format(v)


# ---------------------------------------------------------------- flat icons (centred, ~30 px)
def icon(cv, kind, x, y, a=255):
    ink = paint(INK, a)
    if kind == 'rent':
        cv.drawPath(poly([(x - 17, y - 1), (x, y - 16), (x + 17, y - 1)]), paint(INK, a, stroke=5))
        cv.drawRect(R(x - 12, y - 3, x + 12, y + 15), ink)
        cv.drawRect(R(x - 4, y + 4, x + 4, y + 15), paint((238, 235, 231), a))
    elif kind == 'food':
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 12, y - 2, x - 7, y + 17), 2, 2), ink)
        for k in range(3):
            cv.drawRect(R(x - 15 + k * 4, y - 16, x - 13 + k * 4, y - 2), ink)
        cv.drawRect(R(x - 15, y - 4, x - 4, y), ink)
        blade = skia.Path()
        blade.moveTo(x + 6, y + 17)
        blade.lineTo(x + 6, y - 16)
        blade.cubicTo(x + 18, y - 12, x + 16, y + 2, x + 11, y + 2)
        blade.lineTo(x + 11, y + 17)
        blade.close()
        cv.drawPath(blade, ink)
    elif kind == 'gym':
        cv.drawRect(R(x - 16, y - 2, x + 16, y + 2), ink)
        for s in (-1, 1):
            cv.drawRRect(skia.RRect.MakeRectXY(R(x + s * 13 - 4, y - 12, x + s * 13 + 4, y + 12), 2, 2), ink)
            cv.drawRRect(skia.RRect.MakeRectXY(R(x + s * 20 - 3, y - 8, x + s * 20 + 3, y + 8), 2, 2), ink)
    elif kind == 'req':
        coin(cv, x, y, 1.0, a, r=17)
    elif kind == 'left':
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 17, y - 11, x + 17, y + 14), 5, 5), ink)
        cv.drawRRect(skia.RRect.MakeRectXY(R(x + 3, y - 3, x + 19, y + 6), 3, 3), paint((238, 235, 231), a))
        cv.drawCircle(x + 9, y + 1.5, 2.5, ink)
        cv.drawPath(poly([(x - 14, y - 11), (x + 8, y - 19), (x + 11, y - 11)]), ink)


# ---------------------------------------------------------------- state
def state(t):
    """Animated amounts and visibility for each budget block."""
    drops = [eout(prog(t, td, td + .55)) for td in T_DROP]
    rm = prog(t, T_RM + .15, T_RM + .8)                  # requests block leaving
    grow = ease(prog(t, T_FREE, T_FREE + .9))            # left-over expands into the gap
    left = LEFT0 + REQ * grow
    return drops, rm, grow, left


def block_geom(t):
    """Top/bottom y for each category block (stacked bottom-up) and for the left-over space."""
    drops, rm, grow, left = state(t)
    y = BY1
    out = []
    for i, (name, v, kind) in enumerate(CATS):
        h = v * PX
        if kind == 'req':
            h *= (1 - grow)                              # the space it held becomes left-over
        out.append((y - h, y, drops[i]))
        y -= h
    return out, (BY0, y)


def budget_column(cv, t):
    drops, rm, grow, left = state(t)
    blocks, (fy0, fy1) = block_geom(t)
    ca = eout(prog(t, .9, 1.4))
    if ca <= 0:
        return blocks, (fy0, fy1)
    col = rrp(BX0, BY0, BX1, BY1, 18)
    cv.saveLayerAlpha(None, int(255 * ca))
    cv.drawPath(col, paint('#ffffff'))
    # free space: soft diagonal hatching
    if fy1 - fy0 > 1:
        cv.save()
        cv.clipPath(col, skia.ClipOp.kIntersect, True)
        cv.clipRect(R(BX0, fy0, BX1, fy1 - (GAP / 2 if t > T_DROP[-1] else 0)))
        for k in range(-20, 40):
            x = BX0 + k * 16
            cv.drawLine(x, BY1, x + (BY1 - BY0), BY0, paint((214, 209, 203), stroke=2))
        if grow > 0:                                      # freed space glows faintly orange
            cv.drawRect(R(BX0, fy0, BX1, fy1), paint(OR_L, int(40 * grow)))
        cv.restore()
    cv.restore()
    # blocks
    cv.save()
    cv.clipPath(col, skia.ClipOp.kIntersect, True)
    for i, ((y0, y1, d), (name, v, kind)) in enumerate(zip(blocks, CATS)):
        if d <= 0:
            continue
        off = -(BY1 - BY0) * .6 * (1 - d)
        if kind == 'req':
            continue                                      # drawn on top, outside the clip, so it can leave
        h = v * PX
        top = y1 - h
        c = GREYS[kind]
        cv.saveLayerAlpha(None, int(255 * min(1, d * 2)))
        r = rrp(BX0 + 8, top + GAP / 2 + off, BX1 - 8, y1 - GAP / 2 + off, min(10, max(1, h / 2 - GAP)))
        shaded(cv, r, c, dark(c, .25), dx=-6, dy=0)
        cv.restore()
    cv.restore()
    # the requests block: highlighted, then struck out and carried away
    y0, y1, d = blocks[3]
    if d > 0 and rm < 1:
        h = REQ * PX
        top = BY1 - sum(v for _, v, _ in CATS[:3]) * PX - h
        off = -(BY1 - BY0) * .6 * (1 - d)
        cv.save()
        e = ease(rm)
        cx, cy = (BX0 + BX1) / 2, top + h / 2
        cv.translate(cx - 330 * e, cy + off + 40 * e)
        cv.rotate(-12 * e)
        sc = 1 - .3 * e
        cv.scale(sc, sc)
        cv.saveLayerAlpha(None, int(255 * min(1, d * 2) * (1 - prog(rm, .4, 1))))
        r = rrp(BX0 + 8 - cx, -h / 2 + GAP / 2, BX1 - 8 - cx, h / 2 - GAP / 2, 10)
        pulse = math.sin(math.pi * prog(t, T_DROP[3] + .5, T_DROP[3] + 1.2))
        if pulse > 0:
            glow(cv, 0, 0, 170, OR, int(90 * pulse), mid=1)
        shaded(cv, r, OR, OR_D, dx=-6, dy=0)
        text(cv, eur(REQ), 0, 0, font('bold', 34), '#ffffff')
        # strike-out cross before it leaves
        xk = prog(t, T_RM - .35, T_RM + .05)
        if xk > 0:
            for s in (-1, 1):
                L = 50 * eout(xk)
                cv.drawLine(-L, -s * L * .55, L, s * L * .55, paint(INK, stroke=9))
        cv.restore()
        cv.restore()
    # column outline on top
    cv.saveLayerAlpha(None, int(255 * ca))
    cv.drawPath(col, paint((60, 58, 62), stroke=4))
    cv.restore()
    return blocks, (fy0, fy1)


def rows(cv, t, blocks, free):
    drops, rm, grow, left = state(t)
    la = eout(prog(t, T_TIGHT, T_TIGHT + .5))
    items = []        # top-to-bottom: (key, label, amount, kind, desired y, alpha, anchor y)
    fy0, fy1 = free
    items.append(('left', 'Left over', left, 'left', (fy0 + fy1) / 2, la, (fy0 + fy1) / 2))
    for i in range(3, -1, -1):
        name, v, kind = CATS[i]
        y0, y1, d = blocks[i]
        a = min(1, d * 1.6)
        if kind == 'req':
            a *= 1 - prog(t, T_RM + .5, T_RM + 1.0)
            anchor = BY1 - sum(vv for _, vv, _ in CATS[:3]) * PX - REQ * PX / 2
        else:
            anchor = y1 - v * PX / 2
        items.append((kind, name, v * min(1, d * 1.15), kind, anchor, a, anchor))
    # spread labels so they never overlap (gap shrinks with a fading row)
    ys = [it[4] for it in items]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - ROW_GAP * max(items[i + 1][5], items[i][5]))
    ys[0] = max(ys[0], 560)
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + ROW_GAP * min(1, max(items[i - 1][5], items[i][5])))
    for (key, label, amt, kind, _, a, anchor), y in zip(items, ys):
        if a <= 0.01:
            continue
        hl = kind == 'req'
        cv.saveLayerAlpha(None, int(255 * a))
        # leader from the column to the row
        lp = skia.Path()
        lp.moveTo(BX1 + 8, anchor)
        lp.lineTo(BX1 + 34, anchor)
        lp.lineTo(ROW_X - 14, y)
        cv.drawPath(lp, paint(OR if hl else (150, 146, 142), stroke=2.5))
        cv.drawCircle(BX1 + 8, anchor, 4.5, paint(OR if hl else (150, 146, 142)))
        # icon disc, name, amount
        cv.drawCircle(ROW_X + 26, y, 28, paint((250, 228, 212) if hl else (238, 235, 231)))
        icon(cv, kind, ROW_X + 26, y)
        fn = font('bold' if hl else 'semi', 31)
        text(cv, label, ROW_X + 70, y, fn, hexc(INK), anchor='l')
        fa = font('bold', 32)
        text(cv, eur(amt), 975, y, fa, hexc(OR if (hl or (kind == 'left' and grow > 0)) else INK), anchor='r')
        if hl:
            sk = eout(prog(t, T_RM - .2, T_RM + .3))
            if sk > 0:
                w = fn.measureText(label) + 20
                x0 = ROW_X + 60
                cv.drawLine(x0, y + 1, x0 + w * sk, y + 1, paint(INK, stroke=4))
                cv.drawLine(975 - fa.measureText(eur(amt)) - 6, y + 1,
                            975 - fa.measureText(eur(amt)) - 6 + (fa.measureText(eur(amt)) + 12) * sk, y + 1,
                            paint(INK, stroke=4))
        cv.restore()


def header_card(cv, t):
    a = eout(prog(t, .6, 1.1))
    sw = prog(t, T_FREE + .3, T_FREE + .8)
    out_, in_ = eout(prog(sw, 0, .45)), eout(prog(sw, .55, 1))
    if out_ < 1:
        text(cv, 'A tight monthly budget', 100, 470 - 10 * out_, font('semi', 32), hexc(INK), int(255 * a * (1 - out_)), anchor='l')
    if in_ > 0:
        text(cv, 'The same budget, without requests', 100, 480 - 10 * in_, font('semi', 32), hexc(INK), int(255 * in_), anchor='l')
    text(cv, 'Take-home pay ' + eur(PAY), 100, 514, font('med', 26), hexc(MUTED), int(255 * a), anchor='l')
    # % of pay spent, top right
    sa = eout(prog(t, T_TIGHT + .2, T_TIGHT + .7))
    if sa > 0:
        _, _, grow, left = state(t)
        pct = 100 * (PAY - left) / PAY
        f = font('bold', 30)
        s = f'{pct:.0f}% of pay spent'
        tw = f.measureText(s)
        x1, y = 980, 492
        pill = rrp(x1 - tw - 44, y - 30, x1, y + 30, 30)
        cv.saveLayerAlpha(None, int(255 * sa))
        drop_shadow(cv, pill, 4, 8, 35)
        cv.drawPath(pill, paint('#ffffff'))
        text(cv, s, x1 - 22 - tw / 2, y, f, hexc(INK))
        cv.restore()


def badge(cv, t):
    k = prog(t, T_BADGE, T_BADGE + .5)
    if k <= 0:
        return
    e = eback(k)
    f1, f2 = font('bold', 40), font('med', 28)
    s1, s2 = '+' + eur(REQ), ' freed up every month'
    w = f1.measureText(s1) + f2.measureText(s2)
    cx, cy = 540, 1338
    cv.save()
    cv.translate(cx, cy)
    cv.scale(e, e)
    pill = rrp(-w / 2 - 34, -36, w / 2 + 34, 36, 36)
    drop_shadow(cv, pill, 6, 10, 40)
    cv.drawPath(pill, paint(OR))
    x = -w / 2
    x += text(cv, s1, x, 0, f1, '#ffffff', anchor='l')
    text(cv, s2, x, 2, f2, '#ffffff', anchor='l')
    cv.restore()


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, TITLE, y0=128, size=56, gap=74)
    l, tp, rr, b = CARD
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(240, 237, 233), (230, 226, 221)])))
    header_card(cv, t)
    blocks, free = budget_column(cv, t)
    rows(cv, t, blocks, free)
    cv.restore()
    badge(cv, t)


if __name__ == '__main__':
    run('budget_flexibility', DUR, draw)
