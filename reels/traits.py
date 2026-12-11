"""Slide - "Sending payment requests brings financial benefits but also psychological damage" + 4 traits.
Static PNG in English; the French edition is animated (the cards pop in one by one, on the narration's beats)."""
from mono import *
from ireland_chart import wrap

TITLE = wrap(L([("Sending payment requests brings financial benefits but also ", INK), ("psychological damage", OR)],
               [("Les demandes de paiement rapportent de l’argent, mais font aussi ", INK),
                ("des dégâts psychologiques.", OR)]), font('bold', 56), 900)
OR_BG = (250, 228, 212)        # pale orange icon disc


# ---------------------------------------------------------------- flat icons (centred on cx, cy, ~170 px)
def icon_trust(cv, cx, cy):
    """Broken chain link."""
    for s in (-1, 1):
        cv.save()
        cv.translate(cx + s * 40, cy + s * 8)
        cv.rotate(-35)
        link = rrp(-58, -26, 58, 26, 26)
        cv.drawPath(link, paint(OR, stroke=20))
        cv.restore()
    # gap where the link snapped
    cv.drawCircle(cx, cy, 20, paint(OR_BG))
    for a, d in ((-60, 1), (-20, 1), (120, -1), (160, -1)):
        r = math.radians(a)
        x0, y0 = cx + math.cos(r) * 26, cy + math.sin(r) * 26
        cv.drawLine(x0, y0, x0 + math.cos(r) * 20, y0 + math.sin(r) * 20, paint(INK, stroke=7))


def icon_materialism(cv, cx, cy):
    """Shopping bag with a euro sign."""
    handle = skia.Path()
    handle.moveTo(cx - 32, cy - 30)
    handle.cubicTo(cx - 32, cy - 92, cx + 32, cy - 92, cx + 32, cy - 30)
    cv.drawPath(handle, paint(INK, stroke=11))
    bag = poly([(cx - 70, cy - 40), (cx + 70, cy - 40), (cx + 80, cy + 72), (cx - 80, cy + 72)])
    cv.drawPath(bag, paint(OR))
    cv.drawPath(poly([(cx + 30, cy - 40), (cx + 70, cy - 40), (cx + 80, cy + 72), (cx + 38, cy + 72)]), paint(OR_D))
    for s in (-1, 1):
        cv.drawCircle(cx + s * 32, cy - 26, 7, paint(INK))
    text(cv, '€', cx - 4, cy + 18, font('bold', 72), '#ffffff')


def icon_individual(cv, cx, cy):
    """One person turned away from a group."""
    def figure(x, y, s, c):
        cv.drawCircle(x, y - 46 * s, 22 * s, paint(c))
        body = skia.Path()
        body.addRRect(skia.RRect.MakeRectXY(R(x - 34 * s, y - 18 * s, x + 34 * s, y + 52 * s), 30 * s, 30 * s))
        cv.save()
        cv.clipRect(R(x - 40 * s, y - 20 * s, x + 40 * s, y + 40 * s))
        cv.drawPath(body, paint(c))
        cv.restore()
    for x in (cx - 82, cx - 34):
        figure(x, cy + 14, .8, (196, 190, 184))
    figure(cx + 58, cy + 6, 1.05, OR)
    # dashed divider between the person and the group
    pt = paint(INK, stroke=5)
    pt.setPathEffect(skia.DashPathEffect.Make([10, 9], 0))
    cv.drawLine(cx + 8, cy - 70, cx + 8, cy + 62, pt)


def icon_greed(cv, cx, cy):
    """A face with euro signs for eyes and a hungry grin."""
    cv.drawCircle(cx, cy, 86, paint(OR_D))
    cv.drawCircle(cx - 5, cy - 5, 82, paint(OR))
    for s_ in (-1, 1):
        ex, ey = cx + s_ * 32 - 4, cy - 18
        cv.drawCircle(ex, ey, 25, paint('#ffffff'))
        text(cv, '€', ex - 1, ey, font('bold', 36), hexc(INK))
        # eager brows
        cv.drawLine(ex - 20, ey - 40 + s_ * 6, ex + 20, ey - 40 - s_ * 6, paint(INK, stroke=8))
    m = skia.Path()
    m.moveTo(cx - 46, cy + 22)
    m.cubicTo(cx - 36, cy + 70, cx + 28, cy + 70, cx + 38, cy + 22)
    m.close()
    cv.drawPath(m, paint(INK))
    cv.save()
    cv.clipPath(m, skia.ClipOp.kIntersect, True)
    cv.drawRect(R(cx - 50, cy + 18, cx + 42, cy + 32), paint('#ffffff'))
    cv.drawCircle(cx - 4, cy + 66, 20, paint((236, 118, 124)))
    cv.restore()
    # drool
    d = skia.Path()
    d.moveTo(cx + 22, cy + 46)
    d.quadTo(cx + 34, cy + 66, cx + 26, cy + 76)
    d.quadTo(cx + 16, cy + 66, cx + 22, cy + 46)
    cv.drawPath(d, paint((170, 214, 240)))


TRAITS = [(L('Reduced trust', 'Moins de confiance'), icon_trust), (L('Materialism', 'Matérialisme'), icon_materialism),
          (L('Individualistic mindset', 'Individualisme'), icon_individual), (L('Greediness', 'Cupidité'), icon_greed)]


DUR = 6.5
T_TILES = [2.3, 3.1, 3.9, 4.8]           # French edition: each card pops in as it is named


def draw(cv, t=10.0):
    cv.clear(col('#ffffff'))
    header_lines(cv, t, TITLE, y0=128, size=56, gap=74)
    l, tp, rr, b = CARD
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(240, 237, 233), (230, 226, 221)])))
    cv.restore()
    gap = 28
    tw, th = (rr - l - 3 * gap) / 2, (b - tp - 3 * gap) / 2
    for i, (name, fn) in enumerate(TRAITS):
        x0 = l + gap + (i % 2) * (tw + gap)
        y0 = tp + gap + (i // 2) * (th + gap)
        k = prog(t, T_TILES[i], T_TILES[i] + .45)
        if k < 1:                                 # faint placeholder until the card lands
            cv.drawPath(rrp(x0, y0, x0 + tw, y0 + th, 30), paint('#ffffff', 90))
        if k <= 0:
            continue
        anim = k < 1
        if anim:
            s_, a_ = eback(k), eout(min(1, k * 2.5))
            cv.save()
            cv.translate(x0 + tw / 2, y0 + th / 2)
            cv.scale(.6 + .4 * s_, .6 + .4 * s_)
            cv.translate(-(x0 + tw / 2), -(y0 + th / 2))
            cv.saveLayerAlpha(None, int(255 * a_))
        tile = rrp(x0, y0, x0 + tw, y0 + th, 30)
        drop_shadow(cv, tile, 6, 12, 30)
        cv.drawPath(tile, paint('#ffffff'))
        cx, cy = x0 + tw / 2, y0 + th * .42
        cv.drawCircle(cx, cy, 128, paint(OR_BG))
        fn(cv, cx, cy)
        f = font('bold', 36)
        words = name.split(' ')
        lines = [name] if f.measureText(name) < tw - 60 else [' '.join(words[:-1]), words[-1]]
        ly = y0 + th - 78 - 22 * (len(lines) - 1)
        for j, ln in enumerate(lines):
            text(cv, ln, cx, ly + j * 44, f, hexc(INK))
        if anim:
            cv.restore()
            cv.restore()


if __name__ == '__main__':
    if FR:
        run('psychological_damage', DUR, lambda cv, t, fi: draw(cv, t))
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    draw(surf.getCanvas())
    surf.makeImageSnapshot().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), out_name('psychological_damage') + '.png'),
                                  skia.kPNG)
