import sys, math, json
sys.path.insert(0, '/root/.claude/skills/synced/4e0ea4d7-c568-4bbf-ae1d-e23fce685fc3_d1ab2ef0-75cd-4219-be4f-f884141ad564/kurzgesagt-reel/scripts')
import kz
from kz import *
kz.W, kz.H = 1080, 1440
kz.grain = lambda *a, **k: None
W, H = 1080, 1440
INK, FILL, FILL2, OR = '#161616', '#f2f0ec', '#e6e3de', '#c8571b'
DUR = 12.0
HL = ['Netherlands', 'Germany', 'Norway', 'Denmark', 'Sweden']
ORDER = {n: i for i, n in enumerate(['Netherlands', 'Germany', 'Denmark', 'Norway', 'Sweden'])}

# ---- map geometry (approx. conic: shrink lon by cos(lat))
DATA = json.load(open('europe.json'))
L0, L1, B0, B1 = -11, 33, 35, 71.5
def proj(lon, lat):
    k = math.cos(math.radians(lat)) / math.cos(math.radians(53))
    return (lon - 11) * k, -lat
xs = [proj(a, b) for _, ring in DATA for a, b in ring if L0 < a < L1 and B0 < b < B1]
mnx, mxx = min(p[0] for p in xs), max(p[0] for p in xs)
mny, mxy = min(p[1] for p in xs), max(p[1] for p in xs)
S = min(1000 / (mxx - mnx), 900 / (mxy - mny))
OX, OY = 540 - S * (mnx + mxx) / 2, 900 - S * (mny + mxy) / 2
PATHS = []
for n, ring in DATA:
    p = skia.Path()
    for i, (a, b) in enumerate(ring):
        x, y = proj(a, b); x, y = OX + S * x, OY + S * y
        (p.moveTo if i == 0 else p.lineTo)(x, y)
    p.close(); PATHS.append((n, p))

def europe(cv, t):
    a = prog(t, 5.0, 6.0)
    cv.save(); cv.clipRect(R(20, 400, 1060, 1340))
    sc = 1.04 - .04 * ease(a)
    cv.translate(540, 900); cv.scale(sc, sc); cv.translate(-540, -900)
    for n, p in PATHS:
        if n in HL:
            f = eout(prog(t, 6.4 + ORDER[n] * .35, 6.9 + ORDER[n] * .35))
            c = mix(FILL, OR, f)
            cv.drawPath(p, paint('#%02x%02x%02x' % tuple(int(v) for v in c), int(255 * a)))
        else:
            cv.drawPath(p, paint(FILL, int(255 * a)))
    for n, p in PATHS:
        cv.drawPath(p, paint(INK, int(255 * a), stroke=2.2))
    cv.restore()
    # legend
    la = eout(prog(t, 8.6, 9.3))
    if la > 0:
        y = 1380 - 20 * (1 - la)
        cv.drawRRect(skia.RRect.MakeRectXY(R(90, y - 18, 126, y + 18), 6, 6), paint(OR, int(255 * la)))
        text(cv, 'Countries where requests to split payments are most common', 140, y,
             font('med', 27), INK, int(255 * la), anchor='l')

def flag(cv, t):
    a = 1 - prog(t, 4.6, 5.4)
    if a <= 0: return
    cv.saveLayerAlpha(None, int(255 * a)); a = 1
    fw, fh = 760, 400; x0, y0 = 190, 640 - 30 * (1 - a)
    cv.save(); cv.translate(540, 840); s = 1 - .15 * (1 - a); cv.scale(s, s); cv.translate(-540, -840)
    # pole
    cv.drawRRect(skia.RRect.MakeRectXY(R(x0 - 26, y0 - 40, x0 - 8, 1330), 8, 8), paint(FILL, int(255 * a)))
    cv.drawRRect(skia.RRect.MakeRectXY(R(x0 - 26, y0 - 40, x0 - 8, 1330), 8, 8), paint(INK, int(255 * a), stroke=4))
    cv.drawCircle(x0 - 17, y0 - 52, 16, paint(INK, int(255 * a)))
    def disp(u):  # u 0..1 along flag
        return 26 * u * math.sin(u * 7 - t * 4.5) , 10 * u * math.cos(u * 7 - t * 4.5)
    N = 80
    for i in range(N):
        u0, u1 = i / N, (i + 1) / N
        d0, s0 = disp(u0); d1, s1 = disp(u1)
        shade = .5 + .5 * math.cos(((u0 + u1) / 2) * 7 - t * 4.5)
        for k in range(13):
            ya, yb = y0 + k * fh / 13, y0 + (k + 1) * fh / 13
            c = INK if k % 2 == 0 else '#ffffff'
            if k < 7 and u0 < .4: c = INK
            base = hx(c)
            cc_ = mix(base, (0, 0, 0) if c != INK else (70, 70, 70), (shade) * .18 if c != INK else shade * .5)
            col_ = '#%02x%02x%02x' % tuple(int(v) for v in cc_)
            pth = poly([(x0 + u0 * fw - .6, ya + d0 + s0 * 0), (x0 + u1 * fw + .6, ya + d1),
                        (x0 + u1 * fw + .6, yb + d1 + .6), (x0 + u0 * fw - .6, yb + d0 + .6)])
            cv.drawPath(pth, paint(col_, int(255 * a)))
    # stars 50: 9 rows alternating 6/5
    cw, ch = .4, 7 * fh / 13
    for r in range(9):
        n = 6 if r % 2 == 0 else 5
        for j in range(n):
            u = (j * 2 + (1 if r % 2 == 0 else 2)) / 12 * cw
            v = (r + 1) / 10 * ch
            d, _ = disp(u)
            cx, cy = x0 + u * fw, y0 + v + d
            pts = []
            for q in range(10):
                rr = 11 if q % 2 == 0 else 4.4
                an = -math.pi / 2 + q * math.pi / 5
                pts.append((cx + rr * math.cos(an), cy + rr * math.sin(an)))
            cv.drawPath(poly(pts), paint('#ffffff', int(255 * a)))
    # outline top/bottom edges
    for yy in (y0, y0 + fh):
        p = skia.Path()
        for i in range(N + 1):
            u = i / N; d, _ = disp(u); (p.moveTo if i == 0 else p.lineTo)(x0 + u * fw, yy + d)
        cv.drawPath(p, paint(INK, int(255 * a), stroke=4))
    d, _ = disp(1); cv.drawLine(x0 + fw, y0 + d, x0 + fw, y0 + fh + d, paint(INK, int(255 * a), stroke=4))
    cv.restore(); cv.restore()

def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    lines = [("This is largely an ", ''), ("American", 'o'), (" tradition", ''),
             ]
    L = [[("This is largely an American", INK)], [("tradition which has taken root", INK)],
         [("in ", INK), ("certain European countries.", OR)]]
    for i, segs in enumerate(L):
        aa = int(255 * eout(prog(t, .1 + i * .18, .7 + i * .18)))
        x = 90
        for s, c in segs:
            x += text(cv, s, x, 130 + i * 78, font('bold', 60), c, aa, anchor='l')
    flag(cv, t)
    europe(cv, t)

if __name__ == '__main__':
    run('american_tradition', DUR, draw)
