"""Slide 3 (French edition) - Lydia's growth in France: users it has announced, Sept. 2016 to May 2024.
Plotted on a true time axis (the announcements are unevenly spaced), with every announcement marked."""
from mono import *
from ireland_chart import wrap

DUR = 7.5
# Users announced by Lydia (all services; the vast majority in France), millions:
#   Sept. 2016 0.5 (iGen / TechCrunch, card launch) - Mar. 2018 1 (Moneyvox) - Jun. 2019 2 (VivaTech, via Meilleurtaux)
#   Jan. 2020 3 (Lydia press release / TechCrunch) - Dec. 2020 4 (Global Venturing) - Dec. 2021 5.5 (TechCrunch)
#   May 2024 8 (Sumeria launch: Maddyness, FinYear, TechCrunch)
DATA = [(2016 + 8.5 / 12, .5), (2018 + 2.5 / 12, 1), (2019 + 5.5 / 12, 2), (2020 + .5 / 12, 3), (2020 + 11.5 / 12, 4),
        (2021 + 11.5 / 12, 5.5), (2024 + 4.5 / 12, 8)]
LABELLED = {0, 3, 5, 6}                       # selective direct labels: start, 2020, 2021, latest
X0Y, X1Y = 2016, 2025
CX0, CX1, CY0, CY1 = 170, 965, 600, 1185      # plot area (CY1 = baseline)
YMAX = 9
T_LINE0, T_LINE1 = 1.0, 4.0                   # the line is drawn over these seconds, at constant speed in time
T_BADGE, T_NOTE = 4.5, 5.0

TITLE = wrap([("En France, Lydia est devenue ", INK), ("un réflexe.", OR)], font('bold', 60), 900)


def xv(yr):
    return CX0 + (CX1 - CX0) * (yr - X0Y) / (X1Y - X0Y)


def yv(v):
    return CY1 - (CY1 - CY0) * v / YMAX


def mfmt(v):
    s = f'{v:.1f}'.rstrip('0').rstrip('.').replace('.', ',')
    return s + NB + 'M'


PTS = [(xv(y), yv(v)) for y, v in DATA]


def line_path():
    p = skia.Path()
    p.moveTo(*PTS[0])
    for q in PTS[1:]:
        p.lineTo(*q)
    return p


LINE = line_path()
_M = skia.PathMeasure(LINE, False)
LEN = _M.getLength()


def year_at(t):
    """The line is drawn left to right at constant speed along the time axis."""
    return lerp(DATA[0][0], DATA[-1][0], ease(prog(t, T_LINE0, T_LINE1)))


def chart(cv, t):
    l, tp, rr, b = CARD
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(240, 237, 233), (230, 226, 221)])))
    ha = eout(prog(t, .3, .9))
    text(cv, 'Utilisateurs de Lydia, en millions', 110, 488, font('bold', 34), hexc(INK), int(255 * ha), anchor='l')

    # recessive grid + y labels
    ga = eout(prog(t, .5, 1.1))
    for v in range(0, 9, 2):
        y = yv(v)
        w = (CX1 - CX0) * ease(prog(t, .4 + v * .02, 1.0 + v * .02))
        if w < 2:
            continue
        cv.drawLine(CX0, y, CX0 + w, y, paint((70, 68, 66), stroke=2.5) if v == 0 else paint((196, 191, 185), stroke=1.5))
        text(cv, mfmt(v) if v else '0', CX0 - 20, y, font('med', 24), hexc(MUTED), int(255 * ga), anchor='r')
    for yr in range(X0Y, X1Y):
        x = xv(yr + .5)
        text(cv, str(yr), x, CY1 + 36, font('semi' if yr == 2024 else 'med', 24),
             hexc(INK if yr == 2024 else MUTED), int(255 * ga))
        cv.drawLine(xv(yr), CY1, xv(yr), CY1 + 10, paint((150, 146, 142), int(255 * ga), stroke=1.5))

    yr_now = year_at(t)
    if t < T_LINE0:
        return
    # how far along the polyline the pen is
    xs = xv(yr_now)
    seg = skia.Path()
    lo, hi = 0.0, LEN                       # binary search the arc length whose x matches the current year
    for _ in range(30):
        mid = (lo + hi) / 2
        pos, _t = _M.getPosTan(mid)
        lo, hi = (mid, hi) if pos.x() < xs else (lo, mid)
    _M.getSegment(0, hi, seg, True)
    tip, _t = _M.getPosTan(hi)

    # soft area under the drawn part
    area = skia.Path(seg)
    area.lineTo(tip.x(), CY1)
    area.lineTo(PTS[0][0], CY1)
    area.close()
    cv.drawPath(area, paint(shader=lin(0, CY0, 0, CY1, [mix((236, 232, 228), OR, .26), mix((232, 228, 223), OR, .04)])))
    cv.drawLine(CX0, CY1, CX1, CY1, paint((70, 68, 66), stroke=2.5))     # baseline stays on top of the fill
    cv.drawPath(seg, paint(OR, stroke=5))

    # markers (2px surface ring) + selective labels, as the pen passes each announcement
    for i, ((yr, v), (x, y)) in enumerate(zip(DATA, PTS)):
        if yr > yr_now + 1e-6:
            continue
        k = eback(prog(t, T_LINE0 + (T_LINE1 - T_LINE0) * (yr - DATA[0][0]) / (DATA[-1][0] - DATA[0][0]) - .02,
                       T_LINE0 + (T_LINE1 - T_LINE0) * (yr - DATA[0][0]) / (DATA[-1][0] - DATA[0][0]) + .3)) \
            if i else eback(prog(t, T_LINE0, T_LINE0 + .3))
        last = i == len(DATA) - 1
        r = (11 if last else 8) * k
        cv.drawCircle(x, y, r + 3, paint((240, 237, 233)))
        cv.drawCircle(x, y, r, paint(OR if last else (64, 63, 68)))
        if i in LABELLED:
            la = int(255 * min(1, max(0, k)))
            f = font('bold', 40) if last else font('semi', 27)
            dy = -40 if last else -30
            text(cv, mfmt(v), x - (14 if last else 0), y + dy, f, hexc(INK), la)
    if t < T_LINE1:
        cv.drawCircle(tip.x(), tip.y(), 7, paint(OR))

    # headline badge
    bk = prog(t, T_BADGE, T_BADGE + .55)
    if bk > 0:
        s1 = '×16'
        s2 = ' en huit ans'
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
        cv.drawCircle(10, 0, 18, paint(OR))
        cv.drawPath(poly([(10, -10), (19, 1), (13, 1), (13, 10), (7, 10), (7, 1), (1, 1)]), paint('#ffffff'))
        text(cv, s1, 40, 0, f1, hexc(INK), anchor='l')
        text(cv, s2, 40 + w1, 2, f2, hexc(INK), anchor='l')
        cv.restore()

    na = eout(prog(t, T_NOTE, T_NOTE + .6))
    note = [f'Utilisateurs annoncés par Lydia (tous services), de septembre 2016 à mai 2024.',
            f'Sources{NB}: TechCrunch, Moneyvox, Meilleurtaux, Maddyness.']
    for i, s in enumerate(note):
        text(cv, s, 110, 1290 + i * 34, font('med', 21), hexc(MUTED), int(255 * na), anchor='l')


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, TITLE, y0=136, size=60, gap=80)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    chart(cv, t)
    cv.restore()


if __name__ == '__main__':
    if not FR:
        sys.exit('france_chart.py is the French edition only: run it with REEL_LANG=fr')
    run('france_lydia', DUR, draw)
