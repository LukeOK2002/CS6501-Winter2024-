"""Slide - "Not paying Revolut requests allows for more financial flexibility": a tight monthly budget that frees up
once the Revolut requests are dropped."""
from mono import *
from ireland_chart import wrap

DUR = L(12.0, 9.0)       # the French edition is cut tighter
TITLE = wrap(L([("Not paying Revolut requests allows for ", INK), ("more financial flexibility.", OR)],
               [("Ne pas payer ses demandes Lydia, c’est ", INK), ("plus de liberté financière.", OR)]),
             font('bold', 56), 900)

PAY = 1900                                   # monthly take-home pay (EUR)
CATS = [(L('Rent', 'Loyer'), 700, 'rent'), (L('Food', 'Courses'), 420, 'food'), (L('Transport', 'Transports'), 150, 'bus'), (L('Entertainment', 'Sorties'), 240, 'fun'),
        (L('Gym', 'Salle de sport'), 45, 'gym'), (L('Vapes', 'Vapoteuse'), 60, 'vape'), (L('Revolut requests', 'Demandes Lydia'), 213, 'req')]     # stacked bottom-up
NREQ = len(CATS) - 1                         # the requests block sits on top of the stack
LEFT0 = PAY - sum(v for _, v, _ in CATS)     # 72
REQ = 213

T_DROP = [1.2, 1.55, 1.9, 2.25, 2.6, 2.95, 3.45]   # each category drops into the budget
T_TIGHT = 4.2                                # "left over" + % spent appear
T_RM = 5.7                                   # requests are struck out and removed
T_FREE = T_RM + .7                           # left-over space opens up
T_BADGE = T_FREE + 1.1

# budget column
BX0, BX1, BY0, BY1 = 130, 380, 545, 1205     # generous padding below the column for the badge
INSET = 12                                   # blocks sit inside the column with a white margin all round
SY0, SY1 = BY0 + INSET - 2, BY1 - INSET + 2  # stacking range (GAP/2 is trimmed off each block's ends)
PX = (SY1 - SY0) / PAY
GAP = 4
ROW_X = 466
ROW_GAP = 67
REQ_TOP = SY1 - sum(v for _, v, _ in CATS[:NREQ]) * PX - REQ * PX

# neutral ramp, darkest at the bottom; orange is kept for the requests
GREYS = {'rent': (62, 60, 66), 'food': (90, 88, 94), 'bus': (118, 115, 120), 'fun': (144, 140, 144),
         'gym': (168, 164, 165), 'vape': (192, 188, 188)}


def eur(v):
    return money(v, 0)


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
    elif kind == 'bus':
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 15, y - 17, x + 15, y + 12), 6, 6), ink)
        pale = paint((238, 235, 231), a)
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 11, y - 12, x + 11, y - 1), 2, 2), pale)
        cv.drawRect(R(x - .8, y - 12, x + .8, y - 1), ink)
        for s in (-1, 1):
            cv.drawCircle(x + s * 8, y + 5, 2.6, pale)
            cv.drawRRect(skia.RRect.MakeRectXY(R(x + s * 9 - 4, y + 10, x + s * 9 + 4, y + 17), 2, 2), ink)
    elif kind == 'fun':                                  # clapperboard
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 16, y - 4, x + 16, y + 16), 3, 3), ink)
        cv.save()
        cv.rotate(-16, x - 16, y - 6)
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 16, y - 14, x + 16, y - 6), 2, 2), ink)
        for k in range(3):
            cv.drawPath(poly([(x - 10 + k * 10, y - 14), (x - 5 + k * 10, y - 14), (x - 9 + k * 10, y - 6),
                              (x - 14 + k * 10, y - 6)]), paint((238, 235, 231), a))
        cv.restore()
        for k in range(3):
            cv.drawPath(poly([(x - 10 + k * 10, y - 4), (x - 5 + k * 10, y - 4), (x - 9 + k * 10, y + 2),
                              (x - 14 + k * 10, y + 2)]), paint((238, 235, 231), a))
    elif kind == 'vape':
        for cx_, cy_, rr_ in ((x + 9, y - 13, 6), (x + 15, y - 7, 5), (x + 4, y - 18, 4.5), (x + 13, y - 16, 4)):
            cv.drawCircle(cx_, cy_, rr_, paint((178, 174, 172), a))
        cv.save()
        cv.rotate(-40, x, y)
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 5, y - 9, x + 5, y + 20), 4, 4), ink)
        cv.drawRRect(skia.RRect.MakeRectXY(R(x - 3, y - 16, x + 3, y - 8), 2, 2), ink)
        cv.drawCircle(x, y + 10, 2.4, paint(OR, a))
        cv.restore()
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
    y = SY1
    out = []
    for i, (name, v, kind) in enumerate(CATS):
        h = v * PX
        if kind == 'req':
            h *= (1 - grow)                              # the space it held becomes left-over
        out.append((y - h, y, drops[i]))
        y -= h
    return out, (SY0, y)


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
        free_ = rrp(BX0 + INSET, fy0 + GAP / 2, BX1 - INSET, fy1 - (GAP / 2 if t > T_DROP[-1] else 0),
                    min(10, max(1, (fy1 - fy0) / 2 - GAP)))
        cv.clipPath(free_, skia.ClipOp.kIntersect, True)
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
        r = rrp(BX0 + INSET, top + GAP / 2 + off, BX1 - INSET, y1 - GAP / 2 + off, min(10, max(1, h / 2 - GAP)))
        shaded(cv, r, c, dark(c, .25), dx=-6, dy=0)
        cv.restore()
    cv.restore()
    # the requests block: highlighted, then struck out and carried away
    y0, y1, d = blocks[NREQ]
    if d > 0 and rm < 1:
        h = REQ * PX
        top = REQ_TOP
        off = -(BY1 - BY0) * .6 * (1 - d)
        cv.save()
        if rm <= 0:                                       # stays inside the column until it is removed
            cv.clipPath(col, skia.ClipOp.kIntersect, True)
        e = ease(rm)
        cx, cy = (BX0 + BX1) / 2, top + h / 2
        cv.translate(cx - 330 * e, cy + off + 40 * e)
        cv.rotate(-12 * e)
        sc = 1 - .3 * e
        cv.scale(sc, sc)
        cv.saveLayerAlpha(None, int(255 * min(1, d * 2) * (1 - prog(rm, .4, 1))))
        r = rrp(BX0 + INSET - cx, -h / 2 + GAP / 2, BX1 - INSET - cx, h / 2 - GAP / 2, 10)
        pulse = math.sin(math.pi * prog(t, T_DROP[NREQ] + .5, T_DROP[NREQ] + 1.2))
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
    items.append(('left', L('Left over', 'Reste'), left, 'left', (fy0 + fy1) / 2, la, (fy0 + fy1) / 2))
    for i in range(NREQ, -1, -1):
        name, v, kind = CATS[i]
        y0, y1, d = blocks[i]
        a = min(1, d * 1.6)
        if kind == 'req':
            a *= 1 - prog(t, T_RM + .5, T_RM + 1.0)
            anchor = REQ_TOP + REQ * PX / 2
        else:
            anchor = y1 - v * PX / 2
        items.append((kind, name, v * min(1, d * 1.15), kind, anchor, a, anchor))
    # spread labels so they never overlap: closest fit to each block's centre with a minimum gap between
    # rows (pool-adjacent-violators); a fading row hands its gap over smoothly
    gaps = [ROW_GAP * (items[i][5] + items[i + 1][5]) / 2 for i in range(len(items) - 1)]
    cum = [0]
    for g in gaps:
        cum.append(cum[-1] + g)
    pools = []                                           # [mean target, count]
    for it, c in zip(items, cum):
        pools.append([it[4] - c, 1])
        while len(pools) > 1 and pools[-2][0] > pools[-1][0]:
            (m1, n1), (m2, n2) = pools.pop(), pools.pop()
            pools.append([(m1 * n1 + m2 * n2) / (n1 + n2), n1 + n2])
    zs = [m for m, n in pools for _ in range(n)]
    ys = [z + c for z, c in zip(zs, cum)]
    ys[0] = max(ys[0], 556)                              # keep the top row clear of the % pill
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gaps[i - 1])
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
        cv.drawCircle(ROW_X + 26, y, 27, paint((250, 228, 212) if hl else (238, 235, 231)))
        icon(cv, kind, ROW_X + 26, y)
        fn = font('bold' if hl else 'semi', 30)
        text(cv, label, ROW_X + 68, y, fn, hexc(INK), anchor='l')
        fa = font('bold', 31)
        text(cv, eur(amt), 975, y, fa, hexc(OR if (hl or (kind == 'left' and grow > 0)) else INK), anchor='r')
        if hl:
            sk = eout(prog(t, T_RM - .2, T_RM + .3))
            if sk > 0:
                w = fn.measureText(label) + 20
                x0 = ROW_X + 58
                cv.drawLine(x0, y + 1, x0 + w * sk, y + 1, paint(INK, stroke=4))
                cv.drawLine(975 - fa.measureText(eur(amt)) - 6, y + 1,
                            975 - fa.measureText(eur(amt)) - 6 + (fa.measureText(eur(amt)) + 12) * sk, y + 1,
                            paint(INK, stroke=4))
        cv.restore()


def header_card(cv, t):
    # % of pay spent, top right
    sa = eout(prog(t, T_TIGHT + .2, T_TIGHT + .7))
    if sa > 0:
        _, _, grow, left = state(t)
        pct = 100 * (PAY - left) / PAY
        f = font('bold', 30)
        s = L(f'{pct:.0f}% of pay spent', f'{pct:.0f}{NB}% du salaire dépensé')
        tw = f.measureText(s)
        x1, y = 980, 478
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
    s1, s2 = '+' + eur(REQ), L(' freed up every month', ' libérés chaque mois')
    w = f1.measureText(s1) + f2.measureText(s2)
    cx, cy = 540, 1298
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
