"""Slide 1: 'Who, or what, is Tung Tung Tung Sahur?' 1080x1440, monochrome (scutter carousel look).

  0.0  title and subtitle on screen, the outline starts drawing itself
  2.0  the black shamrock opens, leaf by leaf, where the face should be
  3.4  he knocks the bat on his own log three times; each knock underlines a "Tung", then "Sahur"

Run:  python3 slide1.py          -> out/<name>.mp4 + .png cover
      STILLS=1.0,3.5 OUT=/tmp python3 slide1.py
"""
import os, json, math
import numpy as np
import skia
from slide import *                                   # noqa

NAME = 'tung-01-who-or-what'
DUR = 7.0
L = 84
K, OX, OY = 0.865, 214, 436                            # drawing -> page

F_TITLE = font('med', 84)
F_CAP = font('med', 54)
TRACK_T, TRACK_C = -2.6, -1.4

KNOCKS = [3.5, 3.95, 4.4]
SWING = 24.5                                          # degrees until the bat meets the log
T_LEAF = [2.0, 2.16, 2.32]
FACE = (452, 330)

STROKES = [np.array(s) for s in json.load(open(os.path.join(HERE, 'strokes.json')))['strokes']]


# ------------------------------------------------------------ order the pen works in
def _schedule():
    out = []
    for s in STROKES:
        d = np.hypot(*np.diff(s[:, :2], axis=0).T)
        n = d.sum()
        thick = np.median(s[:, 2]) > 3.4
        cy, cx = s[:, 1].mean(), s[:, 0].mean()
        if s[0, 1] > s[-1, 1]:                        # pull strokes downwards
            s = s[::-1]
            d = d[::-1]
        a = (-0.12 if thick else 0.65) + 0.8 * np.clip((cy - 80) / 1000, 0, 1) + 0.0004 * cx
        dur = 0.22 + min(0.95, n / 1100)
        out.append((s, np.r_[0, np.cumsum(d)] / max(n, 1e-6), a, dur))
    return out


PEN = _schedule()


# ------------------------------------------------------------ motion
def swing(t):
    """Bat angle: small wind-up, fast hit, springy return."""
    a = 0.0
    keys = [(KNOCKS[0] - .42, 0), (KNOCKS[0] - .16, -7), (KNOCKS[0], SWING), (KNOCKS[0] + .24, -2),
            (KNOCKS[1] - .13, -3), (KNOCKS[1], SWING), (KNOCKS[1] + .24, -2),
            (KNOCKS[2] - .13, -3), (KNOCKS[2], SWING), (KNOCKS[2] + .5, 0)]
    if t <= keys[0][0] or t >= keys[-1][0]:
        return a
    for (t0, a0), (t1, a1) in zip(keys, keys[1:]):
        if t <= t1:
            p = prog(t, t0, t1)
            p = ein(p, 2.2) if a1 == SWING else (eout(p, 2.4) if a0 == SWING else ease(p))
            return lerp(a0, a1, p)


def recoil(t):
    """How far the top of the log is knocked sideways (drawing units)."""
    x = 0.0
    for k in KNOCKS:
        u = t - k
        if u > 0:
            x += 13 * math.exp(-u * 9) * math.sin(u * 30)
    return x


def lean(y, r):
    return r * np.clip((1000 - y) / 900, 0, 1) ** 1.3


def warp(P, ang, r):
    x, y = P[:, 0].copy(), P[:, 1].copy()
    # wrist: bat and fist turn fully, the bend fades out along the forearm; the body stays put
    w = np.where(y < 450, (x < 300) * 1.0, np.clip((322 - x) / 50, 0, 1)) * (y < 720)
    w = w * w * (3 - 2 * w)
    th = np.radians(ang) * w
    px, py = 262, 588
    dx, dy = x - px, y - py
    X = px + dx * np.cos(th) - dy * np.sin(th)
    Y = py + dx * np.sin(th) + dy * np.cos(th)
    return np.c_[X + lean(Y, r), Y]


def draw_figure(cv, t):
    ang, r = swing(t), recoil(t)
    for s, u, a, dur in PEN:
        p = eout(prog(t, a, a + dur), 1.7)
        if p <= 0:
            continue
        n = int(np.searchsorted(u, p, side='right'))
        P = s[:max(n, 1)]
        if n < len(s):                                # exact pen position between two points
            k = (p - u[n - 1]) / (u[n] - u[n - 1])
            P = np.vstack([P, s[n - 1] + (s[n] - s[n - 1]) * k])
        Q = warp(P, ang, r)
        for i in range(len(Q) - 1):
            cv.drawLine(*map(float, Q[i]), *map(float, Q[i + 1]),
                        paint(INK, stroke=float(P[i, 2] + P[i + 1, 2]) / 2))


# ------------------------------------------------------------ shamrock
def leaf():
    """One heart-shaped leaflet, its point at the origin, growing towards -y."""
    p = skia.Path()
    p.moveTo(0, 0)
    p.cubicTo(-14, -26, -58, -40, -56, -78)
    p.cubicTo(-54, -110, -14, -114, 0, -88)
    p.cubicTo(14, -114, 54, -110, 56, -78)
    p.cubicTo(58, -40, 14, -26, 0, 0)
    p.close()
    return p


LEAF = leaf()


def draw_shamrock(cv, t):
    if t < T_LEAF[0]:
        return
    r = recoil(t)
    cv.save()
    cv.translate(FACE[0] + float(lean(np.array(FACE[1]), r)), FACE[1])
    cv.rotate(-5 + r * 0.7)
    cv.scale(0.97, 1.03)
    g = eout(prog(t, T_LEAF[0], T_LEAF[0] + .4))      # stem
    stem = skia.Path()
    stem.moveTo(-4, -2)
    stem.cubicTo(-5, 34, -3, 66, 7, 98)
    stem.lineTo(20, 93)
    stem.cubicTo(9, 62, 6, 32, 5, -2)
    stem.close()
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(-60, -6, 60, -6 + 100 * g))
    cv.drawPath(stem, paint(INK))
    cv.restore()
    for t0, a in zip(T_LEAF, (-108, 0, 108)):
        s = eback(prog(t, t0, t0 + .42), 2.0)
        if t <= t0 or s <= 0:
            continue
        cv.save()
        cv.rotate(a)
        cv.scale(s, s)
        cv.drawPath(LEAF, paint(INK))
        cv.drawLine(0, -20, 0, -70, paint(PAPER, stroke=2.6))
        cv.restore()
    cv.restore()


def draw_impact(cv, t):
    for k in KNOCKS:
        p = prog(t, k, k + .26)
        if 0 < p < 1:
            e = eout(p, 2.5)
            for a in (-128, -100, -72):                # up and away from the point of contact
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                r0, r1 = 26 + 40 * e, 44 + 62 * e
                x, y = 306, 158
                cv.drawLine(x + c * r0, y + s * r0, x + c * r1, y + s * r1,
                            paint(INK, stroke=6 * (1 - p) + .6))


# ------------------------------------------------------------ text
def draw_title(cv, t):
    draw_text(cv, 'Who, or what, is', L, 178, F_TITLE, INK, 1, TRACK_T)
    y = 278
    words = ['Tung', 'Tung', 'Tung', 'Sahur']
    adv = measure(' ', F_TITLE) + 2 * TRACK_T
    draw_text(cv, 'Tung Tung Tung Sahur?', L, y, F_TITLE, INK, 1, TRACK_T)
    ends, x = [], L
    for w in words:
        x += measure(w, F_TITLE, TRACK_T)
        ends.append(x)
        x += adv
    starts = [L] + [e - 2 for e in ends[:-1]]                           # one continuous rule, a word at a time
    times = KNOCKS + [KNOCKS[2] + .2]
    for x0, x1, t0 in zip(starts, ends, times):
        p = eout(prog(t, t0, t0 + .24))
        if p > 0:
            line(cv, x0, y + 25, lerp(x0, x1, p), y + 25, 4.5, INK, cap='butt')


def draw_sub(cv):
    draw_text(cv, 'The brain rot character has an', L, 384, F_CAP, INK, 1, TRACK_C)
    y = 456
    w = draw_text(cv, 'origin in', L, y, F_CAP, INK, 1, TRACK_C)
    box_word(cv, 'Irish folklore', L + w + 13, y, F_CAP, padx=16, pad_top=50, pad_bot=19, track=TRACK_C)


def draw(cv, t):
    draw_title(cv, t)
    draw_sub(cv)
    cv.save()
    cv.translate(OX, OY)
    cv.scale(K, K)
    draw_figure(cv, t)
    draw_shamrock(cv, t)
    draw_impact(cv, t)
    cv.restore()


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        st = render(NAME, DUR, draw, out_dir=out, stills=str(DUR))[0]
        os.replace(st, os.path.join(out, NAME + '.png'))
