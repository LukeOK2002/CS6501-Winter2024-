"""Slide 2 - American tradition taking root in Europe: waving flag -> map with highlighted countries."""
import json
from mono import *

DUR = 12.5
HL = ['Netherlands', 'Germany', 'Denmark', 'Norway', 'Sweden', 'Switzerland', 'Austria']
T_MAP = 4.4                       # flag starts shrinking into a badge
T_ARC = 5.5
T_LIGHT = 6.5

# ---------------------------------------------------------------- map data (LAEA, centred 10E 52N)
DATA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'europe.json')))
L0, P0 = math.radians(10), math.radians(52)


def laea(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    k = math.sqrt(2 / (1 + math.sin(P0) * math.sin(p) + math.cos(P0) * math.cos(p) * math.cos(l - L0)))
    return k * math.cos(p) * math.sin(l - L0), -k * (math.cos(P0) * math.sin(p) - math.sin(P0) * math.cos(p) * math.cos(l - L0))


BOX = [laea(lo, la) for lo, la in [(-11, 36), (-11, 60), (31, 36), (31, 71), (10, 71.5), (10, 35), (-9, 43), (28, 44)]]
mnx, mxx = min(p[0] for p in BOX), max(p[0] for p in BOX)
mny, mxy = min(p[1] for p in BOX), max(p[1] for p in BOX)
MX0, MY0, MX1, MY1 = 70, 440, 1010, 1300
S = min((MX1 - MX0) / (mxx - mnx), (MY1 - MY0) / (mxy - mny))
OX = (MX0 + MX1) / 2 - S * (mnx + mxx) / 2
OY = (MY0 + MY1) / 2 - S * (mny + mxy) / 2


def P(lon, lat):
    x, y = laea(lon, lat)
    return OX + S * x, OY + S * y


COUNTRY = {}
ALL = []
for n, ring in DATA:
    p = skia.Path()
    for i, (a, b) in enumerate(ring):
        x, y = P(a, b)
        (p.moveTo if i == 0 else p.lineTo)(x, y)
    p.close()
    ALL.append((n, p))
    if n in HL:
        COUNTRY.setdefault(n, skia.Path()).addPath(p)
LAND = skia.Path()
for _, p in ALL:
    LAND.addPath(p)

# label anchor (lon, lat) and label offset direction
LABELS = {
    'Norway': ((8.5, 61.5), (-150, -10)),
    'Sweden': ((15.5, 62.5), (150, -30)),
    'Denmark': ((9.2, 56.0), (-150, -6)),
    'Netherlands': ((5.6, 52.3), (-170, 10)),
    'Germany': ((10.4, 51.2), (175, 30)),
    'Austria': ((14.6, 47.6), (150, 46)),
    'Switzerland': ((8.2, 46.8), (-60, 110)),
}

BADGE = (175, 1005, 128, 68)      # centre x, centre y, w, h  (Atlantic, west of France)
NL = P(5.0, 52.2)


# ---------------------------------------------------------------- flag image (flat, rendered once)
FW, FH = 660, 348


def _make_flag():
    info = skia.ImageInfo.Make(FW, FH, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    c = surf.getCanvas()
    c.clear(col('#ffffff'))
    sh = FH / 13
    for k in range(13):
        if k % 2 == 0:
            c.drawRect(R(0, k * sh, FW, (k + 1) * sh + .5), paint((30, 29, 32)))
    cw, ch = FW * .4, sh * 7
    c.drawRect(R(0, 0, cw, ch), paint((74, 74, 82)))
    for r in range(9):
        n = 6 if r % 2 == 0 else 5
        for j in range(n):
            u = (j * 2 + (1 if r % 2 == 0 else 2)) / 12 * cw
            v = (r + 1) / 10 * ch
            pts = []
            for q in range(10):
                rr = 9.5 if q % 2 == 0 else 3.9
                an = -math.pi / 2 + q * math.pi / 5
                pts.append((u + rr * math.cos(an), v + rr * math.sin(an)))
            c.drawPath(poly(pts), paint('#ffffff'))
    return surf.makeImageSnapshot()


FLAG = _make_flag()
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear)


def wave(u, t, amp):
    a = amp * (.15 + .85 * u)
    return a * math.sin(u * 7.5 - t * 4.2) + a * .35 * math.sin(u * 13 - t * 6.1 + 1)


def wave_slope(u, t, amp):
    e = .004
    return (wave(u + e, t, amp) - wave(u - e, t, amp)) / (2 * e)


def flag_wavy(cv, t, x0, y0, w, h, amp, alpha=255):
    """Draw the flag image sliced into 1px columns displaced by a travelling wave, with cloth shading."""
    cv.saveLayerAlpha(None, int(alpha))
    n = max(2, int(w))
    sx = FW / n
    # soft shadow
    sp = skia.Path()
    for i in range(n + 1):
        u = i / n
        sp.lineTo(x0 + u * w, y0 + wave(u, t, amp)) if i else sp.moveTo(x0, y0 + wave(0, t, amp))
    for i in range(n, -1, -1):
        u = i / n
        sp.lineTo(x0 + u * w, y0 + h + wave(u, t, amp))
    sp.close()
    cv.save()
    cv.translate(10, 16)
    cv.drawPath(sp, paint(INK, 40, blur=16))
    cv.restore()
    for i in range(n):
        u = (i + .5) / n
        d = wave(u, t, amp)
        sl = wave_slope(u, t, amp)
        squeeze = 1 - .03 * abs(sl) / max(amp, 1)
        dst = R(x0 + i * w / n, y0 + d + h * (1 - squeeze) / 2, x0 + (i + 1) * w / n + .6, y0 + d + h * (1 + squeeze) / 2)
        cv.drawImageRect(FLAG, R(i * sx, 0, (i + 1) * sx, FH), dst, SAMP, paint())
        shade = clamp(sl / (amp * 9 + 1e-3), -1, 1) if amp > .5 else 0
        if shade > 0:
            cv.drawRect(dst, paint((0, 0, 0), int(95 * shade)))
        elif shade < 0:
            cv.drawRect(dst, paint((255, 255, 255), int(70 * -shade)))
    cv.restore()


def clouds(cv, t, a=1.0):
    for i, (cx, cy, s, v) in enumerate([(220, 520, 1.0, 9), (760, 600, 1.3, 6), (520, 1240, 1.1, 7), (930, 1150, .8, 10)]):
        x = (cx + t * v) % 1200 - 60
        p = skia.Path()
        for dx, dy, rr in [(-60, 10, 38), (-15, -14, 52), (40, 4, 42), (80, 16, 30)]:
            p.addCircle(x + dx * s, cy + dy * s, rr * s)
        p.addRRect(skia.RRect.MakeRectXY(R(x - 90 * s, cy + 4 * s, x + 105 * s, cy + 46 * s), 21 * s, 21 * s))
        p = skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)
        cv.drawPath(p, paint('#ffffff', int(200 * a)))


def flag_scene(cv, t):
    l, tp, rr, b = CARD
    k = ease(prog(t, T_MAP, T_MAP + 1.1))
    # sky -> sea colour
    top = mix((232, 229, 226), (226, 223, 219), k)
    bot = mix((246, 244, 241), (226, 223, 219), k)
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [top, bot])))
    clouds(cv, t, 1 - k)
    # pole (fades out)
    pa = int(255 * (1 - prog(t, T_MAP, T_MAP + .5)))
    fx0, fy0 = 250, 640
    if pa > 0:
        pole = rrp(fx0 - 19, fy0 - 40, fx0 - 1, b + 20, 9)
        cv.saveLayerAlpha(None, pa)
        shaded(cv, pole, (96, 92, 90), (64, 60, 58), dx=-5, dy=0)
        shaded(cv, cp(fx0 - 10, fy0 - 52, 17), (70, 66, 64), (40, 38, 38), dx=-4, dy=-4)
        cv.restore()
    return k


def flag_draw(cv, t, k):
    fx0, fy0 = 250, 640
    bx, by, bw, bh = BADGE
    x0 = lerp(fx0, bx - bw / 2, k)
    y0 = lerp(fy0, by - bh / 2, k)
    w = lerp(FW, bw, k)
    h = lerp(FH, bh, k)
    amp = 26 * (1 - k)
    if k < 1:
        flag_wavy(cv, t, x0, y0, w, h, amp)
    else:
        card = rrp(x0 - 7, y0 - 7, x0 + w + 7, y0 + h + 7, 10)
        drop_shadow(cv, card, 6, 10, 45)
        cv.drawPath(card, paint('#ffffff'))
        cv.save()
        cv.clipPath(rrp(x0, y0, x0 + w, y0 + h, 5), skia.ClipOp.kIntersect, True)
        cv.drawImageRect(FLAG, R(x0, y0, x0 + w, y0 + h), SAMP)
        cv.restore()


def map_layer(cv, t):
    a = eout(prog(t, T_MAP + .3, T_MAP + 1.2))
    if a <= 0:
        return
    z = 1.08 - .08 * ease(prog(t, T_MAP + .2, T_MAP + 1.6))
    cv.save()
    cv.translate(540, 870)
    cv.scale(z, z)
    cv.translate(-540, -870)
    cv.saveLayerAlpha(None, int(255 * a))
    # graticule
    for lat in range(35, 75, 10):
        p = skia.Path()
        for i, lon in enumerate(range(-30, 50, 2)):
            (p.moveTo if i == 0 else p.lineTo)(*P(lon, lat))
        cv.drawPath(p, paint((205, 201, 196), 160, stroke=1.5))
    for lon in range(-20, 50, 10):
        p = skia.Path()
        for i, lat in enumerate(range(30, 78, 2)):
            (p.moveTo if i == 0 else p.lineTo)(*P(lon, lat))
        cv.drawPath(p, paint((205, 201, 196), 160, stroke=1.5))
    drop_shadow(cv, LAND, 7, 9, 38)
    cv.drawPath(LAND, paint((252, 251, 249)))
    for n, p in ALL:
        cv.drawPath(p, paint((206, 201, 195), stroke=1.6))
    cv.restore()
    # highlighted countries lift and turn orange one after another
    for i, n in enumerate(HL):
        k = prog(t, T_LIGHT + i * .28, T_LIGHT + i * .28 + .55)
        if k <= 0:
            continue
        e = eback(k, 2.2)
        p = COUNTRY[n]
        lift = 9 * e
        cv.save()
        cv.translate(0, 4)
        cv.drawPath(p, paint(INK, int(55 * min(1, k * 2)), blur=8))
        cv.restore()
        cv.save()
        cv.translate(0, -lift)
        c = mix((252, 251, 249), OR, eout(min(1, k * 1.6)))
        shaded(cv, p, c, mix(c, OR_D, .6), dx=-3, dy=-4)
        cv.drawPath(p, paint(mix(c, OR_D, .9), stroke=1.6))
        cv.restore()
    cv.restore()


def labels(cv, t):
    z = 1.0
    for i, n in enumerate(HL):
        k = eout(prog(t, T_LIGHT + .35 + i * .28, T_LIGHT + .85 + i * .28))
        if k <= 0:
            continue
        (lon, lat), (dx, dy) = LABELS[n]
        ax, ay = P(lon, lat)
        ay -= 9
        f = font('semi', 26)
        if dx == 0 and dy == 0:
            text(cv, n, ax, ay, f, '#ffffff', int(255 * k))
            continue
        lx, ly = ax + dx, ay + dy
        tw = f.measureText(n)
        cx = lx - tw / 2 if dx < 0 else lx + tw / 2
        pill = rrp(cx - tw / 2 - 16, ly - 22, cx + tw / 2 + 16, ly + 22, 22)
        cv.saveLayerAlpha(None, int(255 * k))
        ex = lx + (8 if dx < 0 else -8)
        cv.drawLine(ax, ay, ex, ly, paint(INK, stroke=2.5))
        cv.drawCircle(ax, ay, 6, paint('#ffffff'))
        cv.drawCircle(ax, ay, 4, paint(INK))
        drop_shadow(cv, pill, 4, 6, 35)
        cv.drawPath(pill, paint('#ffffff'))
        text(cv, n, cx, ly, f, hexc(INK))
        cv.restore()


def arc(cv, t):
    k = prog(t, T_ARC, T_ARC + 1.0)
    fade = 1 - prog(t, T_LIGHT + .25, T_LIGHT + .8)
    if k <= 0 or fade <= 0:
        return
    cv.saveLayerAlpha(None, int(255 * fade))
    bx, by, bw, bh = BADGE
    sx, sy = bx + bw / 2 + 10, by - 10
    ex, ey = NL
    p = skia.Path()
    p.moveTo(sx, sy)
    p.quadTo((sx + ex) / 2 - 40, min(sy, ey) - 230, ex, ey)
    m = skia.PathMeasure(p, False)
    L = m.getLength()
    seg = skia.Path()
    m.getSegment(0, L * ease(k), seg, True)
    pt = paint(OR, stroke=5)
    pt.setPathEffect(skia.DashPathEffect.Make([14, 12], -t * 40))
    cv.drawPath(seg, pt)
    pos, tan = m.getPosTan(L * ease(k))
    cv.drawCircle(pos.x(), pos.y(), 9, paint(OR))
    land = prog(t, T_ARC + 1.0, T_ARC + 1.7)
    if land > 0:
        cv.drawCircle(ex, ey, 10 + 50 * eout(land), paint(OR, int(220 * (1 - land)), stroke=4))
    cv.restore()


def legend(cv, t):
    k = eout(prog(t, T_LIGHT + 2.4, T_LIGHT + 3.0))
    if k <= 0:
        return
    f = font('med', 27)
    s = 'Countries where requests to split payments are most common'
    tw = f.measureText(s)
    x0, y = 92, 1330 + 16 * (1 - k)
    pill = rrp(x0 - 22, y - 30, x0 + 52 + tw + 22, y + 30, 30)
    cv.saveLayerAlpha(None, int(255 * k))
    drop_shadow(cv, pill, 5, 8, 35)
    cv.drawPath(pill, paint('#ffffff'))
    cv.drawRRect(skia.RRect.MakeRectXY(R(x0, y - 15, x0 + 30, y + 15), 7, 7), paint(OR))
    text(cv, s, x0 + 48, y, f, hexc(INK), anchor='l')
    cv.restore()


def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, [[("This is largely an ", INK), ("American", INK)],
                         [("tradition which has taken root", INK)],
                         [("in ", INK), ("certain European countries.", OR)]], y0=128, size=58, gap=76)
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    k = flag_scene(cv, t)
    map_layer(cv, t)
    arc(cv, t)
    flag_draw(cv, t, k)
    labels(cv, t)
    legend(cv, t)
    cv.restore()


if __name__ == '__main__':
    run('american_tradition', DUR, draw)
