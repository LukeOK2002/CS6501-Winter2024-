"""'A scutter ban would likely require a complete overhaul of Guinness' recipe' — 5 s, 60 fps.

A normal, fully black pint is engulfed by a cartoon work cloud (hammering, sawing, bangs, sawdust)
that billows in, works for 1.5 s and puffs away (2.5 s in all); the pint is slightly paler after.

Run: python3 recipe_overhaul.py      (STILLS=1.5,2.1,3.2,4.2,5.0 for preview frames)
"""
import os, sys, math
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *     # noqa
from sim_pint import half_width

FPS_R = 60
DUR = 7.0
L = 84
TITLE = 'A scutter ban would likely require a complete overhaul of Guinness’ recipe'
T_CLOUD = (1.85, 4.35)          # cloud on screen: billows in, 1.5 s of work, dissipates
PALER = '#3A3A3A'               # the stout afterwards (was pure black)

F_T = font('med', 66)
TR_T = -2.2
TITLE_LH = 78

PX = W / 2
FLOOR = 1300
S = 1.42                        # pint scale (profile from sim_pint, 340 px tall at 1.0)
H_STOUT, H_HEAD = 292, 340
HEAD_EDGE = 326                 # head meets the rim here and domes up to H_HEAD


# ---------------------------------------------------------------- title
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


# ---------------------------------------------------------------- pint
def profile_path(h0, h1, off=0.0, dome=0.0):
    hs = np.linspace(h0, h1, 40)
    ws = (half_width(hs) + off) * S
    p = skia.Path()
    p.moveTo(PX - ws[0], FLOOR - h0 * S)
    for h, w in zip(hs, ws):
        p.lineTo(PX - w, FLOOR - h * S)
    if dome:
        p.quadTo(PX, FLOOR - (h1 + dome) * S, PX + ws[-1], FLOOR - h1 * S)
    else:
        p.lineTo(PX + ws[-1], FLOOR - h1 * S)
    for h, w in zip(hs[::-1], ws[::-1]):
        p.lineTo(PX + w, FLOOR - h * S)
    p.close()
    return p


def draw_pint(cv, t, body):
    p_in = eout(prog(t, 0.3, 0.9), 3)
    if p_in <= 0:
        return
    # little settle-wobble once the cloud clears
    k = prog(t, T_CLOUD[1] - 0.2, T_CLOUD[1] + 0.35)
    sq = 1 + 0.05 * math.sin(k * math.pi * 3) * (1 - k) if 0 < k < 1 else 1.0
    cv.save()
    cv.translate(0, (1 - p_in) * 40)
    cv.translate(PX, FLOOR)
    cv.scale(1 / math.sqrt(sq), sq)
    cv.translate(-PX, -FLOOR)
    cv.saveLayerAlpha(None, int(255 * p_in))
    cv.drawPath(profile_path(0, H_STOUT), paint(body))
    head = profile_path(H_STOUT - 1, HEAD_EDGE, dome=2 * (H_HEAD - HEAD_EDGE))   # crown proud of the rim
    cv.drawPath(head, paint(PAPER))
    cv.drawPath(head, paint(INK, stroke=4.5))
    glass = skia.Path()
    hs = np.linspace(0, HEAD_EDGE - 1, 60)          # rim just under the edge of the head
    ws = half_width(hs) * S                         # flush with the liquid
    glass.moveTo(PX - ws[-1], FLOOR - hs[-1] * S)
    for h, w in zip(hs[::-1], ws[::-1]):
        glass.lineTo(PX - w, FLOOR - h * S)
    for h, w in zip(hs, ws):
        glass.lineTo(PX + w, FLOOR - h * S)
    cv.drawPath(glass, paint(INK, stroke=3.2))
    w0 = half_width(0) * S
    cv.drawRoundRect(skia.Rect.MakeLTRB(PX - w0, FLOOR - 18, PX + w0, FLOOR), 3, 3, paint(INK, stroke=3.2))
    for off, w, al in ((-70, 9, .55), (-50, 3.5, .45)):
        q = skia.Path()
        q.moveTo(PX + off - 8, FLOOR - 395)
        q.lineTo(PX + off + 6, FLOOR - 56)
        cv.drawPath(q, paint(PAPER, al, stroke=w))
    cv.restore()
    cv.restore()


# ---------------------------------------------------------------- cartoon work cloud
RNG = np.random.default_rng(12)
CX, CY = PX, FLOOR - 250
PUFFS = []
for i in range(17):
    a = i / 17 * 2 * math.pi + RNG.uniform(-.15, .15)
    rx, ry = 215, 285
    PUFFS.append(dict(x=math.cos(a) * rx * RNG.uniform(.75, 1.0), y=math.sin(a) * ry * RNG.uniform(.75, 1.0),
                      r=RNG.uniform(85, 125), w=RNG.uniform(9, 15), ph=RNG.uniform(0, 6.3)))
for i in range(6):                  # fill the middle
    PUFFS.append(dict(x=RNG.uniform(-110, 110), y=RNG.uniform(-170, 170), r=RNG.uniform(110, 150),
                      w=RNG.uniform(8, 12), ph=RNG.uniform(0, 6.3)))
# interior puff edges: short arcs on the outward side of buried puffs, like a cartoonist's cloud
CURLS = []
for i, (ang, rad) in enumerate(((200, .52), (250, .48), (305, .55), (20, .5), (75, .52), (135, .5), (0, 0))):
    a = math.radians(ang + RNG.uniform(-12, 12))
    CURLS.append((math.cos(a) * 215 * rad, math.sin(a) * 285 * rad, RNG.uniform(46, 60),
                  (ang if rad else -90) - 55, 110))


T_IN, T_OUT = 0.5, 0.55             # billow in / dissipate
R2 = np.random.default_rng(5)
for p in PUFFS:                      # middle puffs appear first, the rim billows out after them
    d = min(1.0, math.hypot(p['x'] / 215, p['y'] / 285))
    p['din'] = 0.17 * d + R2.uniform(0, .03)
    p['dout'] = R2.uniform(0, .23)
POOF = [(R2.uniform(0, 2 * math.pi), R2.uniform(0, .2), R2.uniform(24, 42)) for _ in range(13)]


def puff_state(t, p):
    a, b = T_CLOUD
    gi = prog(t, a + p['din'], a + p['din'] + 0.3)
    go = prog(t, b - T_OUT + p['dout'], b - T_OUT + p['dout'] + 0.32)
    return gi, go, min(eback(gi, 1.3), 1 - ein(go, 2))


def draw_cloud(cv, t):
    a, b = T_CLOUD
    if not (a < t < b):
        return
    shake = min(eout(prog(t, a, a + T_IN), 2), 1 - prog(t, b - T_OUT, b - T_OUT + 0.2))
    jx = (math.sin(t * 71) * 5 + math.sin(t * 43) * 3) * shake
    jy = math.cos(t * 67) * 4 * shake
    cv.save()
    cv.translate(CX + jx, CY + jy)
    circles = []
    for p in PUFFS:
        gi, go, k = puff_state(t, p)
        if k <= 0:
            continue
        spread = (0.45 + 0.55 * eout(gi, 2)) * (1 + 0.3 * eout(go, 2))
        r = p['r'] * k * (1 + 0.09 * math.sin(t * p['w'] + p['ph']))
        x = p['x'] * spread + 7 * math.sin(t * p['w'] * 1.3 + p['ph'])
        y = p['y'] * spread + 7 * math.cos(t * p['w'] * 1.1 + p['ph']) - 60 * eout(go, 2)
        circles.append((x, y, r, k))
    for x, y, r, k in circles:                  # outline layer
        cv.drawCircle(x, y, r + 6 * min(1, k * 3), paint(INK))
    for x, y, r, k in circles:                  # white body on top -> one merged outline
        cv.drawCircle(x, y, r, paint(PAPER))
    ca = min(prog(t, a + 0.3, a + 0.5), 1 - prog(t, b - T_OUT, b - T_OUT + 0.15))
    for x, y, r, a0, sweep in CURLS:            # buried puff edges
        x += 7 * math.sin(t * 11 + x)
        y += 7 * math.cos(t * 9 + y)
        cv.drawArc(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), a0, sweep, False,
                   paint(INK, ca, stroke=5.5))
    cv.restore()


def draw_poof(cv, t):
    """Small dust puffs thrown off as the cloud dissipates."""
    b = T_CLOUD[1]
    for ang, d, r in POOF:
        k = prog(t, b - 0.45 + d, b + 0.1 + d)
        if 0 < k < 1:
            dist = 1 + 0.4 * eout(k, 2)
            x = CX + math.cos(ang) * 300 * dist
            y = CY + math.sin(ang) * 370 * dist - 70 * k
            rr = r * eout(min(1, k * 4), 2) * (1 - ein(k, 2))
            cv.drawCircle(x, y, rr + 5, paint(INK))
            cv.drawCircle(x, y, rr, paint(PAPER))


# ---------------------------------------------------------------- tools
def outlined(cv, path, fill=PAPER, w=5):
    cv.drawPath(path, paint(fill))
    cv.drawPath(path, paint(INK, stroke=w))


def rrect(l, t, r, b, rad):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(l, t, r, b), rad, rad))
    return p


def tool_pop(t, a, b):
    """0..1 scale: pops out of the cloud, retracts before it clears."""
    if t < a or t > b:
        return 0.0
    return min(eback(prog(t, a, a + 0.2), 1.6), 1 - ein(prog(t, b - 0.18, b), 2))


def draw_hammer(cv, t):
    s = tool_pop(t, T_CLOUD[0] + 0.32, T_CLOUD[1] - 0.52)
    if s <= 0:
        return
    # pivot inside the cloud's upper left; whack cycle ~5.5 Hz (fast up, faster down)
    ph = (t * 5.5) % 1.0
    swing = -62 + 70 * (eout(ph / 0.65, 2) if ph < 0.65 else 1 - ein((ph - 0.65) / 0.35, 2))
    cv.save()
    cv.translate(CX - 130, CY - 120)
    cv.scale(1.32 * s, 1.32 * s)
    cv.rotate(-12 + swing)
    # motion arcs behind the head
    for k in (1, 2):
        cv.drawArc(skia.Rect.MakeXYWH(-250 - 18 * k, -250 - 18 * k, 500 + 36 * k, 500 + 36 * k),
                   -96, 22, False, paint(INK, .7 / k, stroke=4))
    handle = rrect(-11, -235, 11, 10, 10)
    outlined(cv, handle)
    line(cv, -2, -200, -2, -40, 3, INK)
    head = skia.Path()
    head.moveTo(-58, -280)
    head.lineTo(52, -280)
    head.lineTo(52, -230)
    head.lineTo(-58, -230)
    head.lineTo(-72, -244)
    head.lineTo(-72, -266)
    head.close()
    outlined(cv, head, '#FFFFFF', 5.5)
    cv.drawRect(skia.Rect.MakeLTRB(38, -280, 52, -230), paint(INK))     # striking face
    cv.restore()


def draw_saw(cv, t):
    s = tool_pop(t, T_CLOUD[0] + 0.42, T_CLOUD[1] - 0.56)
    if s <= 0:
        return
    stroke = 40 * math.sin(t * 2 * math.pi * 6.0)         # back and forth, 6 strokes/s
    cv.save()
    cv.translate(CX + 120, CY + 120)
    cv.rotate(18)
    cv.translate(stroke, 0)
    cv.scale(1.45 * s, 1.45 * s)
    # blade: from the handle out to the right, teeth on the lower edge
    blade = skia.Path()
    blade.moveTo(0, -38)
    blade.lineTo(270, -6)            # tapers towards the tip
    n = 15
    for i in range(n + 1):
        x = 270 - i * 270 / n
        y_top = 12 + (38 - 12) * (1 - x / 270) * 0 + 10
        blade.lineTo(x, 22 if i % 1 == 0 else 22)
        if i < n:
            blade.lineTo(x - 270 / n / 2, 34)
    blade.lineTo(0, 34)
    blade.close()
    outlined(cv, blade)
    cv.drawCircle(230, -10, 6, paint(INK, stroke=3))
    # handle (D-shape with a hole)
    h = skia.Path()
    h.moveTo(10, -52)
    h.cubicTo(-30, -56, -70, -40, -78, 0)
    h.cubicTo(-84, 34, -60, 52, -20, 50)
    h.lineTo(14, 46)
    h.close()
    outlined(cv, h)
    cv.drawPath(rrect(-58, -22, -18, 22, 14), paint(PAPER))
    cv.drawPath(rrect(-58, -22, -18, 22, 14), paint(INK, stroke=5))
    cv.restore()


def draw_spanner(cv, t):
    s = tool_pop(t, T_CLOUD[0] + 0.37, T_CLOUD[1] - 0.6)
    if s <= 0:
        return
    turn = 22 * math.sin(t * 2 * math.pi * 4.2)          # ratcheting back and forth
    cv.save()
    cv.translate(CX - 150, CY + 90)
    cv.rotate(-98 + turn)
    cv.scale(1.3 * s, 1.3 * s)
    ops = skia.OpBuilder()
    ops.add(rrect(-15, -215, 15, 20, 15), skia.PathOp.kUnion_PathOp)
    head = skia.Path()
    head.addCircle(0, -232, 44)
    ops.add(head, skia.PathOp.kUnion_PathOp)
    jaw = skia.Path()
    jaw.addRect(skia.Rect.MakeLTRB(-17, -300, 17, -228))
    ops.add(jaw, skia.PathOp.kDifference_PathOp)
    outlined(cv, ops.resolve(), PAPER, 5)
    cv.drawPath(rrect(-5, -170, 5, -40, 5), paint(INK))
    cv.restore()


def star_path(r1, r2, n=8, rot=0.0):
    p = skia.Path()
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = rot + i * math.pi / n
        (p.moveTo if i == 0 else p.lineTo)(math.cos(a) * r, math.sin(a) * r)
    p.close()
    return p


BANGS = [(T_CLOUD[0] + 0.45 + 0.11 * i, RNG.uniform(0, 2 * math.pi), RNG.uniform(.8, 1.15))
         for i in range(13)]
DEBRIS = [(RNG.uniform(T_CLOUD[0] + .4, T_CLOUD[1] - .65), RNG.uniform(0, 2 * math.pi),
           RNG.uniform(500, 900), RNG.uniform(7, 14), RNG.uniform(0, 360)) for _ in range(50)]


def draw_effects(cv, t):
    if not (T_CLOUD[0] < t < T_CLOUD[1] + 0.6):
        return
    # comic impact stars on the cloud's rim
    for t0, a, sz in BANGS:
        k = prog(t, t0, t0 + 0.1)
        if 0 < k < 1:
            x = CX + math.cos(a) * 250
            y = CY + math.sin(a) * 320
            cv.save()
            cv.translate(x, y)
            cv.scale(sz * eout(k, 2) * 1.75, sz * eout(k, 2) * 1.75)
            outlined(cv, star_path(52, 24, 9, a), PAPER, 5)
            cv.drawPath(star_path(24, 11, 7, a + .3), paint(INK))
            cv.restore()
    # sawdust / bits flung out of the cloud
    for t0, a, v, sz, rot in DEBRIS:
        sz *= 1.5
        dt = t - t0
        if dt <= 0 or dt > 0.6:
            continue
        x = CX + math.cos(a) * (200 + v * dt)
        y = CY + math.sin(a) * (240 + v * dt) + 900 * dt * dt
        cv.save()
        cv.translate(x, y)
        cv.rotate(rot + dt * 720)
        cv.drawRect(skia.Rect.MakeXYWH(-sz / 2, -sz / 3, sz, sz * .66), paint(INK, 1 - dt / 0.6))
        cv.restore()


def draw_sparkles(cv, t):
    for (x, y, t0, sz) in ((PX + 120, FLOOR - 470, T_CLOUD[1] + .05, 26), (PX - 115, FLOOR - 300, T_CLOUD[1] + .18, 20),
                           (PX + 100, FLOOR - 150, T_CLOUD[1] + .3, 16)):
        k = prog(t, t0, t0 + 0.45)
        if 0 < k < 1:
            s = math.sin(k * math.pi)
            cv.save()
            cv.translate(x, y)
            cv.scale(s, s)
            cv.drawPath(star_path(sz, sz * .22, 4, 0), paint(INK))
            cv.restore()


# ---------------------------------------------------------------- frame
def draw(cv, t):
    draw_title(cv, t)
    p = eio(prog(t, 0.35, 1.0))
    if p > 0:
        hw = (W / 2 - L) * p
        line(cv, W / 2 - hw, FLOOR, W / 2 + hw, FLOOR, 2.2, INK, cap='butt')
    body = INK if t < sum(T_CLOUD) / 2 else PALER          # swapped while hidden in the cloud
    draw_pint(cv, t, body)
    draw_hammer(cv, t)          # tools sit behind the cloud's edge, poking out of it
    draw_saw(cv, t)
    draw_spanner(cv, t)
    draw_cloud(cv, t)
    draw_poof(cv, t)
    draw_effects(cv, t)
    draw_sparkles(cv, t)


if __name__ == '__main__':
    print(render('recipe_overhaul', DUR, draw, fps=FPS_R))
