import sys, math
sys.path.insert(0, '/root/.claude/skills/synced/4e0ea4d7-c568-4bbf-ae1d-e23fce685fc3_d1ab2ef0-75cd-4219-be4f-f884141ad564/kurzgesagt-reel/scripts')
import kz
from kz import *
kz.W, kz.H = 1080, 1440
kz.grain = lambda *a, **k: None
W, H = 1080, 1440
INK, FILL, FILL2, OR = '#161616', '#f2f0ec', '#e6e3de', '#c8571b'
DUR = 13.0

def stroke(cv, path, c=INK, w=4, a=255):
    cv.drawPath(path, paint(c, a, stroke=w))
def sf(cv, path, f=FILL, c=INK, w=4, a=255):
    cv.drawPath(path, paint(f, a)); stroke(cv, path, c, w, a)
def arc(cv, x, y, r, s, sw, c=INK, w=4, a=255):
    p = skia.Path(); p.addArc(R(x-r, y-r, x+r, y+r), s, sw); stroke(cv, p, c, w, a)
def line(cv, x0, y0, x1, y1, c=INK, w=4, a=255):
    cv.drawLine(x0, y0, x1, y1, paint(c, a, stroke=w))

def head(cv, x, y, r, mood='smile', blink=False, hair=None):
    sf(cv, cp(x, y, r))
    if hair == 'top':
        p = skia.Path(); p.addArc(R(x-r, y-r, x+r, y+r), 200, 140); p.close(); sf(cv, p, INK)
    if blink or mood == 'sleep':
        arc(cv, x-r*.33, y-r*.02, r*.12, 20, 140, w=3.5); arc(cv, x+r*.33, y-r*.02, r*.12, 20, 140, w=3.5)
    elif mood == 'laugh':
        arc(cv, x-r*.33, y-r*.05, r*.13, 200, 140, w=3.5); arc(cv, x+r*.33, y-r*.05, r*.13, 200, 140, w=3.5)
    else:
        for s in (-1, 1): cv.drawCircle(x+s*r*.33, y-r*.05, r*.085, paint(INK))
    if mood == 'smile': arc(cv, x, y+r*.18, r*.28, 25, 130, w=3.5)
    elif mood == 'laugh':
        p = skia.Path(); p.addArc(R(x-r*.35, y+r*.05, x+r*.35, y+r*.6), 0, 180); p.close(); sf(cv, p, FILL2, w=3.5)
    elif mood == 'worried':
        line(cv, x-r*.2, y+r*.38, x+r*.2, y+r*.34, w=3.5)
        line(cv, x-r*.5, y-r*.32, x-r*.2, y-r*.38, w=3.5); line(cv, x+r*.5, y-r*.32, x+r*.2, y-r*.38, w=3.5)
    elif mood == 'sleep': line(cv, x-r*.12, y+r*.35, x+r*.12, y+r*.35, w=3.5)

def body(cv, x, ytop, w, h):
    sf(cv, rrp(x-w/2, ytop, x+w/2, ytop+h, w*.42))

def euro_pop(cv, x, y, s, a=255):
    if s <= 0: return
    glow(cv, x, y, 120*s, OR, int(70*a/255))
    sf(cv, cp(x, y, 56*s), '#ffffff', OR, 5, a)
    text(cv, '€', x, y, font('bold', 64*s), OR, a)

def dining(cv, t):
    ty = 1080
    # waiter (right) with card machine
    wx = 900; tap = prog(t, 2.2, 3.0)
    body(cv, wx, 760, 150, 420); head(cv, wx, 690, 62, 'smile', hair='top')
    # card machine held out
    mx = 770 - 30*ease(prog(t, 1.2, 2.0)); my = 820
    line(cv, wx-50, 830, mx+40, my+40, w=4)
    sf(cv, rrp(mx-45, my-60, mx+45, my+80, 14), '#ffffff')
    sf(cv, rrp(mx-30, my-45, mx+30, my, 6), FILL2, w=3)
    for i in range(3):
        for j in range(2): cv.drawCircle(mx-18+i*18, my+25+j*24, 5, paint(INK))
    # diners behind table
    seats = [(200, 'laugh', None), (380, 'smile', 'top')]
    for i, (x, m, hr) in enumerate(seats):
        bob = math.sin(t*5+i)*4 if m == 'laugh' else 0
        body(cv, x, 880+bob, 150, 260); head(cv, x, 815+bob, 60, m, hair=hr)
    # payer stands, reaches with phone
    px = 560; rise = ease(prog(t, .6, 1.5))
    bodytop = 880 - 90*rise
    body(cv, px, bodytop, 160, 300+90*rise)
    head(cv, px, bodytop-68, 64, 'smile', blink=(2.6 < t < 2.8) or t > 3.2, hair='top')
    reach = ease(prog(t, 1.5, 2.6)) - .25*eback(prog(t, 3.0, 3.5))*0
    hx_, hy_ = lerp(px+40, mx-30, reach*.9), lerp(bodytop+120, my+10, reach)
    knock = math.sin(prog(t, 2.6, 3.0)*math.pi)*14
    line(cv, px+50, bodytop+60, hx_-10+knock, hy_+10, w=4)
    cx, cy = hx_+knock, hy_
    sf(cv, rrp(cx-26, cy-48, cx+26, cy+48, 10), INK, INK)
    cv.drawRRect(skia.RRect.MakeRectXY(R(cx-20, cy-40, cx+20, cy+38), 6, 6), paint('#ffffff'))
    # contactless waves
    if 2.5 < t < 3.4:
        for k in range(3):
            a = int(255*clamp(1-abs(prog(t, 2.5, 3.4)*3-k-.5)))
            arc(cv, mx-35, my-10, 22+k*16, 210, 100, OR, 4, a)
    # table
    sf(cv, rrp(110, ty, 980, ty+26, 8))
    line(cv, 170, ty+26, 170, 1330); line(cv, 920, ty+26, 920, 1330)
    # glasses & plates
    for gx in (220, 400, 600):
        sf(cv, op(gx-55, ty-14, gx+55, ty+6), '#ffffff', w=3)
        p = poly([(gx+60, ty-80), (gx+92, ty-80), (gx+86, ty-2), (gx+66, ty-2)]); sf(cv, p, '#ffffff', w=3)
        cv.drawRect(R(gx+68, ty-55, gx+84, ty-4), paint(FILL2))
    line(cv, 60, 1330, 1020, 1330, w=3)
    # euro pop
    pe = prog(t, 3.0, 3.6)
    euro_pop(cv, mx-10, 560 - 40*eout(pe), eback(pe), int(255*(1-prog(t, 5.6, 6.1))))

def bedroom(cv, t):
    t0 = t - 6.5
    # window with sun
    sf(cv, rrp(640, 640, 960, 900, 12), '#ffffff')
    sun = eout(prog(t0, .3, 1.8))
    cv.save(); cv.clipPath(rrp(640, 640, 960, 900, 12), doAntiAlias=True)
    glow(cv, 720, 960-210*sun, 90, OR, 50)
    sf(cv, cp(720, 960-210*sun, 38), '#ffffff', OR, 4)
    cv.restore()
    line(cv, 800, 640, 800, 900, w=3); line(cv, 640, 770, 960, 770, w=3)
    # bed
    by = 1080
    sf(cv, rrp(110, 900, 140, 1300, 10)); sf(cv, rrp(110, by, 900, by+120, 16))
    sf(cv, rrp(150, 950, 340, 1030, 30), '#ffffff')
    wake = prog(t0, 2.2, 2.6)
    sit = ease(prog(t0, 3.2, 3.9))
    hxp, hyp = lerp(250, 300, sit), lerp(950, 860, sit)
    # duvet bump
    p = skia.Path(); p.moveTo(250, by); p.cubicTo(330, 960, 760, 990, 880, by); p.close(); sf(cv, p, FILL2)
    mood = 'sleep' if wake <= 0 else ('worried')
    if sit > 0:
        body(cv, hxp+10, hyp+55, 140, 170-170*(1-sit))
        p = skia.Path(); p.moveTo(250, by); p.cubicTo(330, 960, 760, 990, 880, by); p.close(); sf(cv, p, FILL2)
    head(cv, hxp, hyp, 58, mood, hair='top')
    if wake <= 0:
        for k in range(3):
            z = (t0*0.8 + k/3) % 1
            text(cv, 'z', 340+z*60+k*4, 860-z*120, font('bold', 30+z*14), INK, int(255*math.sin(z*math.pi)))
    # nightstand + phone
    sf(cv, rrp(930, 1000, 1040, 1300, 8))
    buzz = (math.sin(t0*70)*5 if 1.4 < t0 < 3.2 else 0)
    lit = prog(t0, 1.4, 1.6)
    ph = 985
    if lit: glow(cv, 985, ph, 110, OR, int(80*lit))
    sf(cv, rrp(950+buzz, ph-12, 1020+buzz, ph+2, 5), OR if lit else INK, INK, 3)
    # notification card
    pc = eback(prog(t0, 1.7, 2.3))
    if pc > 0:
        cv.save(); cv.translate(540, 530); cv.scale(pc, pc)
        sf(cv, rrp(-330, -70, 330, 70, 28), '#ffffff', INK, 4)
        sf(cv, cp(-255, 0, 40), '#ffffff', OR, 5); text(cv, '€', -255, 0, font('bold', 46), OR)
        text(cv, 'Payment request', -195, -22, font('semi', 32), INK, anchor='l')
        w = text(cv, 'Your share of last night: ', -195, 24, font('med', 26), '#666666', anchor='l')
        text(cv, '€42.50', -195+w, 24, font('bold', 26), OR, anchor='l')
        text(cv, 'now', 300, -22, font('med', 22), '#888888', anchor='r')
        cv.restore()
    # sweat drop
    if t0 > 3.6:
        d = prog(t0, 3.6, 4.6)
        p = skia.Path(); x, y = hxp+62, hyp-30+d*30
        p.moveTo(x, y-18); p.quadTo(x+14, y+4, x, y+10); p.quadTo(x-14, y+4, x, y-18)
        sf(cv, p, '#ffffff', OR, 3.5, int(255*(1-d*.3)))

def draw(cv, t, fi):
    cv.clear(col('#ffffff'))
    a = int(255*eout(prog(t, .1, .7)))
    text(cv, "We've all been there.", 90, 130, font('bold', 78), INK, a, anchor='l')
    lines = ["Your friend pays for a round of drinks", "or a meal, and then the next morning",
             "the notification comes in."]
    for i, s in enumerate(lines):
        aa = int(255*eout(prog(t, .4+i*.15, 1.0+i*.15)))
        if i == 2:
            f = font('med', 40); w = text(cv, 'the notification', 90, 225+i*56, f, OR, aa, anchor='l')
            text(cv, ' comes in.', 90+w, 225+i*56, f, INK, aa, anchor='l')
        else:
            text(cv, s, 90, 225+i*56, font('med', 40), INK, aa, anchor='l')
    # scenes with circle wipe at 6.2-7.0
    cv.save(); cv.clipRect(R(0, 400, W, H))
    wp = ease(prog(t, 6.1, 6.9))
    if wp < 1:
        dining(cv, t)
    if wp > 0:
        cv.save(); p = cp(985, 985, 1500*wp); cv.clipPath(p, doAntiAlias=True)
        cv.drawRect(R(0, 400, W, H), paint('#ffffff')); bedroom(cv, t); cv.restore()
    cv.restore()

if __name__ == '__main__':
    run('weve_all_been_there', DUR, draw)
