# Cover (still): the monument photo with the title set like luke's Dior post (same numbers as christmas-post/slide0.js).
import os, skia
D = os.path.dirname(os.path.abspath(__file__))
TITLE = ['Tung Tung Tung Sahur’s', 'Irish roots']
SIZE, LEAD, LEFT, LAST, TRACK = 88, 94, 40, 1378, -0.055 * 88
photo = skia.Image.open(f'{D}/monument.jpeg')
s = skia.Surface(1080, 1440); c = s.getCanvas()
k = max(1080 / photo.width(), 1440 / photo.height()); w, h = photo.width() * k, photo.height() * k
c.drawImageRect(photo, skia.Rect.MakeXYWH((1080 - w) / 2, (1440 - h) / 2, w, h), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
c.drawRect(skia.Rect.MakeLTRB(0, 960, 1080, 1440), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear(
    [(0, 960), (0, 1440)], [skia.Color(0, 0, 0, round(a * 255)) for a in (0, .16, .42, .66)], [0, .35, .65, 1])))
face = skia.Typeface.MakeFromFile(f'{D}/fonts/LiberationSans-Regular.ttf')
f = skia.Font(face, SIZE)
f.setSubpixel(True); f.setHinting(skia.FontHinting.kNone); f.setEdging(skia.Font.Edging.kAntiAlias)
p = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=0.9)
for i, line in enumerate(TITLE):
    g = f.textToGlyphs(line); x, pos = LEFT, []
    kern = [n * SIZE / face.getUnitsPerEm() for n in face.getKerningPairAdjustments(g)] + [0]
    for adv, kn in zip(f.getWidths(g), kern):
        pos.append(skia.Point(x, LAST - (len(TITLE) - 1 - i) * LEAD)); x += adv + kn + TRACK
    print(line, round(x), [round(v, 1) for v in kern])
    assert x <= 1040, f'too wide: {line} {x}'
    b = skia.TextBlobBuilder(); b.allocRunPos(f, g, pos); c.drawTextBlob(b.make(), 0, 0, p)
s.makeImageSnapshot().save(f'{D}/out/tung-00-cover.png', skia.kPNG)
