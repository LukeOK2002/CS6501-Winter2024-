"""Static closing slide - "Use the money saved from declining Revolut requests to buy one of our new T-shirts!"
The T-shirt photo (assets/tshirt_back.png, a transparent cut-out) sits on the card with an orange price sticker and a
"Link in bio" call to action."""
import numpy as np
from PIL import Image
from mono import *
from ireland_chart import wrap

TITLE = wrap(L([("Use the money saved from declining Revolut requests to buy ", INK), ("one of our new T-shirts!", OR)],
               [("Avec l’argent économisé en refusant les demandes Lydia, offre-toi ", INK),
                (f"un de nos nouveaux T-shirts{NB}!", OR)]),
             font('bold', 56), 910)
PRICE = money(17.99)
HERE = os.path.dirname(os.path.abspath(__file__))

PH = 1110                   # photo height on the slide (its bottom runs off the card, below the print)
PCX = 430                   # photo centre x
PTOP = 438                  # top of the hat
STICKER = (842, 640, 122)   # centre x, centre y, radius


def photo(cv):
    im = Image.open(os.path.join(HERE, 'assets', 'tshirt_back.png')).convert('RGBA')
    w = round(im.width * PH / im.height)
    im = im.resize((w, PH), Image.LANCZOS)
    img = skia.Image.fromarray(np.ascontiguousarray(np.array(im)), colorType=skia.kRGBA_8888_ColorType,
                               alphaType=skia.kUnpremul_AlphaType)
    x0 = PCX - w / 2
    # soft contact shadow so the cut-out sits on the card rather than floating
    sh = skia.Paint()
    sh.setImageFilter(skia.ImageFilters.DropShadowOnly(10, 14, 18, 18, skia.Color4f(0, 0, 0, .22), None))
    cv.drawImage(img, x0, PTOP, skia.SamplingOptions(skia.FilterMode.kLinear), sh)
    cv.drawImage(img, x0, PTOP, skia.SamplingOptions(skia.FilterMode.kLinear))


def sticker(cv):
    x, y, r = STICKER
    n = 18
    p = skia.Path()
    for k in range(n * 2 + 1):                     # scalloped price badge
        a = math.pi * 2 * k / (n * 2) - math.pi / 2
        rr = r if k % 2 == 0 else r * .9
        px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
        if k == 0:
            p.moveTo(px, py)
        else:
            mid = math.pi * 2 * (k - .5) / (n * 2) - math.pi / 2
            p.quadTo(x + math.cos(mid) * r * 1.02, y + math.sin(mid) * r * 1.02, px, py)
    p.close()
    cv.save()
    cv.rotate(-12, x, y)
    drop_shadow(cv, p, 10, 14, 60)
    shaded(cv, p, OR, OR_D, dx=-6, dy=-6)
    cv.drawCircle(x, y, r * .79, paint((255, 214, 180), 150, stroke=3.5))
    text(cv, PRICE, x, y + 2, font('bold', 50), '#ffffff')
    cv.restore()


def link_in_bio(cv):
    f = font('bold', 34)
    s = L('Link in bio', 'Lien en bio')
    tw = f.measureText(s)
    x1, y = 984, 1316
    w = tw + 120
    pill = rrp(x1 - w, y - 38, x1, y + 38, 38)
    drop_shadow(cv, pill, 6, 12, 45)
    cv.drawPath(pill, paint(INK))
    # small orange disc with an arrow pointing up to the profile bio
    cx = x1 - w + 44
    cv.drawCircle(cx, y, 22, paint(OR))
    cv.drawPath(poly([(cx, y - 12), (cx + 10, y - 1), (cx + 4, y - 1), (cx + 4, y + 11), (cx - 4, y + 11),
                      (cx - 4, y - 1), (cx - 10, y - 1)]), paint('#ffffff'))
    text(cv, s, cx + 34, y + 1, f, '#ffffff', anchor='l')


def draw(cv):
    cv.clear(col('#ffffff'))
    header_lines(cv, 10, TITLE, y0=128, size=56, gap=74)
    l, tp, rr, b = CARD
    cv.save()
    cv.clipPath(card_path(), skia.ClipOp.kIntersect, True)
    cv.drawRect(R(l, tp, rr, b), paint(shader=lin(0, tp, 0, b, [(240, 237, 233), (230, 226, 221)])))
    glow(cv, PCX, 900, 420, (255, 250, 244), 200, mid=1)
    photo(cv)
    cv.restore()
    sticker(cv)
    link_in_bio(cv)


if __name__ == '__main__':
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    draw(surf.getCanvas())
    surf.makeImageSnapshot().save(os.path.join(HERE, out_name('tshirt_promo') + '.png'), skia.kPNG)
