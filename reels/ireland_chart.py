"""Slide 3 - growth of (estimated) Revolut payment requests sent per year in Ireland."""
from mono import *

DUR = 11.0
# Year-end Revolut customers in Ireland (millions) - public reports:
# 2020 1.2M, 2021 ~1.7M, 2022 ~2.2M (implied by +20% to 2.7M in 2023), 2023 2.7M, 2024 3.0M, 2025 3.3M
USERS = [(2020, 1.2), (2021, 1.7), (2022, 2.2), (2023, 2.7), (2024, 3.0), (2025, 3.3)]
PER_USER = 6            # assumed payment requests sent per customer per year
DATA = [(y, u * PER_USER) for y, u in USERS]

CX0, CX1, CY0, CY1 = 170, 960, 600, 1185      # plot area (y grows downward; CY1 = baseline)
YMAX = 25


def wrap(segs, f, maxw):
    """segs: [(text, colour)] -> lines of segments, word-wrapped to maxw."""
    words = []
    for s, c in segs:
        for i, w in enumerate(s.split(' ')):
            if w:
                words.append((w, c))
    lines, cur, cw = [], [], 0
    sp = f.measureText(' ')
    for w, c in words:
        ww = f.measureText(w)
        if cur and cw + sp + ww > maxw:
            lines.append(cur)
            cur, cw = [], 0
        cur.append((w, c))
        cw += (sp if len(cur) > 1 else 0) + ww
    lines.append(cur)
    out = []
    for ln in lines:
        segs2 = []
        for i, (w, c) in enumerate(ln):
            t = w + (' ' if i < len(ln) - 1 else '')
            if segs2 and segs2[-1][1] == c:
                segs2[-1] = (segs2[-1][0] + t, c)
            else:
                segs2.append((t, c))
        out.append(segs2)
    return out


TITLE = wrap(L([("However, reports are suggesting that this practice has started to become normal ", INK),
                ("in Ireland too.", OR)],
               [("Pourtant, selon plusieurs rapports, cette pratique commence à se banaliser ", INK),
                ("en Irlande aussi.", OR)]), font('bold', 56), 900)


def mfmt(v, dec=1):
    s = f'{v:.{dec}f}'
    return (s.replace('.', ',') + NB + 'M') if FR else s + 'M'


def yv(v):
    return CY1 - (CY1 - CY0) * v / YMAX


def bar_path(x0, x1, ytop, ybase, r=10):
    rr = skia.RRect()
    r = min(r, (ybase - ytop) / 2, (x1 - x0) / 2)
    rr.setRectRadii(R(x0, ytop, x1, ybase), [skia.Point(r, r), skia.Point(r, r), skia.Point(0, 0), skia.Point(0, 0)])
    p = skia.Path()
    p.addRRect(rr)
    return p


def chart(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(240, 237, 233), (230, 226, 221)])))
    # chart title
    ha = eout(prog(t, .4, 1.0))
    text(cv, L('Growth of Revolut payment requests in Ireland', 'Croissance des demandes de paiement en Irlande'), 110, 488, font('bold', 34), hexc(INK),
         int(255 * ha), anchor='l')

    # grid + y labels
    ga = eout(prog(t, .7, 1.4))
    for v in range(0, YMAX + 1, 5):
        y = yv(v)
        w = (CX1 - CX0) * ease(prog(t, .6 + v * .01, 1.3 + v * .01))
        if w < 2:
            continue
        if v == 0:
            cv.drawLine(CX0, y, CX0 + w, y, paint((70, 68, 66), stroke=2.5))
        else:
            cv.drawLine(CX0, y, CX0 + w, y, paint((196, 191, 185), stroke=1.5))
        text(cv, mfmt(v, 0) if v else '0', CX0 - 20, y, font('med', 24), hexc(MUTED), int(255 * ga), anchor='r')

    n = len(DATA)
    slot = (CX1 - CX0) / n
    bw = slot * .56
    tops = []
    for i, (yr, v) in enumerate(DATA):
        cx = CX0 + slot * (i + .5)
        k = prog(t, 1.4 + i * .42, 2.25 + i * .42)
        g = ease(k)                      # no overshoot: the bar never shows a value it doesn't have
        h = v * g
        last = i == n - 1
        if k > 0:
            p = bar_path(cx - bw / 2, cx + bw / 2, yv(h), CY1)
            c = OR if last else (64, 63, 68)
            shaded(cv, p, c, OR_D if last else (44, 43, 48), dx=-7, dy=0)
            # value label (ink, counts up)
            va = eout(prog(t, 1.6 + i * .42, 2.2 + i * .42))
            text(cv, mfmt(h), cx, yv(h) - 30, font('bold' if last else 'semi', 30 if last else 27),
                 hexc(INK), int(255 * va))
        text(cv, str(yr), cx, CY1 + 36, font('semi' if last else 'med', 26), hexc(INK if last else MUTED),
             int(255 * ga))
        tops.append((cx, yv(v)))

    # trend line over the bar tops
    tk = prog(t, 4.3, 5.4)
    if tk > 0:
        p = skia.Path()
        p.moveTo(tops[0][0], tops[0][1] - 62)
        for x, y in tops[1:]:
            p.lineTo(x, y - 62)
        m = skia.PathMeasure(p, False)
        seg = skia.Path()
        m.getSegment(0, m.getLength() * ease(tk), seg, True)
        pt = paint(OR, stroke=4)
        pt.setPathEffect(skia.DashPathEffect.Make([12, 10], 0))
        cv.drawPath(seg, pt)
        pos, tan = m.getPosTan(m.getLength() * ease(tk))
        cv.drawCircle(pos.x(), pos.y(), 7, paint(OR))
        # arrow head at the end
        if tk >= 1:
            ang = math.atan2(tan.y(), tan.x())
            ex, ey = pos.x() + math.cos(ang) * 4, pos.y() + math.sin(ang) * 4
            ah = poly([(ex + math.cos(ang) * 16, ey + math.sin(ang) * 16),
                       (ex + math.cos(ang + 2.4) * 14, ey + math.sin(ang + 2.4) * 14),
                       (ex + math.cos(ang - 2.4) * 14, ey + math.sin(ang - 2.4) * 14)])
            cv.drawPath(ah, paint(OR))

    # headline badge
    bk = prog(t, 5.3, 5.85)
    if bk > 0:
        mult = DATA[-1][1] / DATA[0][1]
        s1 = f'{mult:.2f}×'.replace('.00', '')
        s1 = s1.replace('.', ',') if FR else s1
        s2 = L(' more requests than in 2020', ' plus de demandes qu’en 2020')
        f1, f2 = font('bold', 34), font('med', 26)
        w1, w2 = f1.measureText(s1), f2.measureText(s2)
        bx, by = 200, 652
        e = eback(bk)
        cv.save()
        cv.translate(bx, by)
        cv.scale(e, e)
        pill = rrp(-22, -36, w1 + w2 + 22 + 46, 36, 36)
        drop_shadow(cv, pill, 6, 10, 40)
        cv.drawPath(pill, paint('#ffffff'))
        # small up-arrow icon
        cv.drawCircle(10, 0, 18, paint(OR))
        cv.drawPath(poly([(10, -10), (19, 1), (13, 1), (13, 10), (7, 10), (7, 1), (1, 1)]), paint('#ffffff'))
        text(cv, s1, 40, 0, f1, hexc(INK), anchor='l')
        text(cv, s2, 40 + w1, 2, f2, hexc(INK), anchor='l')
        cv.restore()

    # method note
    na = eout(prog(t, 5.8, 6.4))
    note = L([f'Estimate: Revolut’s year-end Irish customers × ~{PER_USER} requests per customer per year.',
              'Customer figures: Revolut, via RTÉ, The Irish Times and the Business Post.'],
             [f'Estimation{NB}: clients Revolut irlandais en fin d’année × ~{PER_USER} demandes par client et par an.',
              'Nombre de clients{NB}: Revolut, via RTÉ, The Irish Times et le Business Post.'.replace('{NB}', NB)])
    for i, s in enumerate(note):
        text(cv, s, 110, 1290 + i * 34, font('med', L(21, 19)), hexc(MUTED), int(255 * na), anchor='l')


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, TITLE, y0=128, size=56, gap=74)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    chart(cv, t)
    cv.restore()


if __name__ == '__main__':
    run('ireland_requests', DUR, draw)
