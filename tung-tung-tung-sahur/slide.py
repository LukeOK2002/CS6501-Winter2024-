"""Shared helpers for the monochrome slide-style animations (1080x1440, Space Grotesk).

Visual language (from the reference carousel): white page, pure black ink, Space Grotesk with
tight tracking, black highlight boxes with white text, underlines for emphasis, and thin
leader lines with dot ends for labels.
"""
import os, subprocess
import numpy as np
import skia

W, H, FPS = 1080, 1440, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, 'fonts')
# Bunchló GC (Gaelchló, Vincent Morley) is free to use but not to redistribute, so it is not
# committed. Download bungc.zip from https://www.gaelchlo.com/bungc.html and point BUNCHLO at
# bungc.otf (default: fonts/bungc.otf).
BUNCHLO = os.environ.get('BUNCHLO', os.path.join(FONT_DIR, 'bungc.otf'))

INK = '#000000'
PAPER = '#FFFFFF'
GREY = '#8A8A8A'
LIGHT = '#E6E6E6'

_TF = {}


def typeface(k):
    if k not in _TF:
        path = {'med': os.path.join(FONT_DIR, 'SG-Medium.ttf'),
                'semi': os.path.join(FONT_DIR, 'SG-SemiBold.ttf'),
                'bold': os.path.join(FONT_DIR, 'SG-Bold.ttf'),
                'gael': BUNCHLO}[k]
        tf = skia.Typeface.MakeFromFile(path)
        if tf is None:
            raise FileNotFoundError(path)
        _TF[k] = tf
    return _TF[k]


_FC = {}


def font(k='med', size=50, italic=False):
    key = (k, round(size, 2), italic)
    if key not in _FC:
        f = skia.Font(typeface(k), size)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kAntiAlias)
        f.setHinting(skia.FontHinting.kNone)
        if italic:              # Space Grotesk has no italic: synthetic oblique
            f.setSkewX(-0.21)
        _FC[key] = f
    return _FC[key]


# ---------------------------------------------------------------- colour / easing
def col(c, a=1.0):
    if isinstance(c, str):
        h = c.lstrip('#')
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    else:
        r, g, b = c
    return skia.ColorSetARGB(int(max(0, min(1, a)) * 255), r, g, b)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def eio(x):     # cubic in-out
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def eout(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ein(x, p=3):
    x = clamp(x)
    return x ** p


def eback(x, s=1.4):
    x = clamp(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- paint
def paint(c=INK, a=1.0, stroke=0, cap='round', blur=0, join='round'):
    p = skia.Paint(AntiAlias=True)
    p.setColor(col(c, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap({'round': skia.Paint.kRound_Cap, 'butt': skia.Paint.kButt_Cap,
                        'square': skia.Paint.kSquare_Cap}[cap])
        p.setStrokeJoin(skia.Paint.kRound_Join if join == 'round' else skia.Paint.kMiter_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def line(cv, x0, y0, x1, y1, w=3, c=INK, a=1.0, cap='round'):
    cv.drawLine(x0, y0, x1, y1, paint(c, a, stroke=w, cap=cap))


# ---------------------------------------------------------------- text
def measure(s, f, track=0.0):
    if not s:
        return 0.0
    g = f.textToGlyphs(s)
    return float(sum(f.getWidths(g))) + track * (len(g) - 1)


def draw_text(cv, s, x, y, f, c=INK, a=1.0, track=0.0, anchor='l'):
    """Draw s with its baseline at y. Returns advance width."""
    if not s:
        return 0.0
    g = f.textToGlyphs(s)
    ws = f.getWidths(g)
    xs, cx = [], 0.0
    for w in ws:
        xs.append(cx)
        cx += w + track
    width = cx - track
    if anchor == 'c':
        x -= width / 2
    elif anchor == 'r':
        x -= width
    blob = skia.TextBlob.MakeFromPosTextH(s, [x + v for v in xs], y, f)
    if a > 0:
        cv.drawTextBlob(blob, 0, 0, paint(c, a))
    return width


def wrap(words, f, maxw, track=0.0):
    lines, cur = [], ''
    for w in words.split(' '):
        t = (cur + ' ' + w).strip()
        if cur and measure(t, f, track) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def box_word(cv, s, x, y, f, reveal=1.0, text_a=1.0, padx=14, pad_top=None, pad_bot=None,
             box=INK, ink=PAPER, track=0.0, wipe=True):
    """Black highlight box with white text (baseline y). Box wipes in left->right."""
    w = measure(s, f, track)
    sz = f.getSize()
    pt = sz * 0.86 if pad_top is None else pad_top
    pb = sz * 0.30 if pad_bot is None else pad_bot
    l, r = x, x + w + 2 * padx
    rr = lerp(l, r, eout(reveal)) if wipe else r
    if reveal > 0:
        cv.drawRect(skia.Rect.MakeLTRB(l, y - pt, rr, y + pb), paint(box, 1.0 if wipe else reveal))
    if text_a > 0:
        cv.save()
        cv.clipRect(skia.Rect.MakeLTRB(l, y - pt - 4, rr, y + pb + 4))
        draw_text(cv, s, x + padx, y, f, ink, text_a, track)
        cv.restore()
    return r - l


CPS = 52                                               # typing speed, characters a second


def _chars(rows):
    return sum(sum(len(s.lstrip('#_')) if isinstance(s, str) else s.n for s in row) + len(row) for row in rows)


def type_time(rows):
    return _chars(rows) / CPS


def typed(cv, rows, t, t0, f, x0, y0, lh, track=0.0, pads=(14, 46, 15)):
    """Type rows out from t0, one character at a time, behind a solid cursor that leaves when it is done.

    A row is a list of pieces: plain text, '#word' in a black box that grows as it is typed, '_word' underlined,
    or an object with n characters and draw(cv, x, y, k) -> width for lettering that is not a font.
    """
    left = int((t - t0) * CPS + 1e-6) + 1 if t >= t0 else 0
    if left <= 0:
        return
    done = left > _chars(rows)
    sp, cur = measure(' ', f) + 2 * track + 3, None
    for r, row in enumerate(rows):
        x, y = x0, y0 + r * lh
        for i, s in enumerate(row):
            if left <= 0:
                break
            if i and not (isinstance(s, str) and s[0] == ','):
                x += sp
            if not isinstance(s, str):
                k = min(left, s.n)
                x += s.draw(cv, x, y, k)
            else:
                word = s.lstrip('#_')
                k = min(left, len(word))
                if s[0] == '#':
                    x += box_word(cv, word[:k], x, y, f, padx=pads[0], pad_top=pads[1], pad_bot=pads[2], track=track) + 1
                else:
                    w = draw_text(cv, word[:k], x, y, f, INK, 1, track)
                    if s[0] == '_':
                        line(cv, x, y + 17, x + w, y + 17, 3.6, INK, cap='butt')
                    x += w
            left -= k + 1
            cur = (x, y)
        if left <= 0:
            break
    if cur and not done:
        line(cv, cur[0] + 7, cur[1] - 40, cur[0] + 7, cur[1] + 9, 4, INK, cap='butt')


# ---------------------------------------------------------------- labels (leader lines)
def leader(cv, pts, p, w=2.2, dot=4.5, c=INK):
    """Polyline from pts[0] (dot end) through the rest, drawn to fraction p of its length."""
    if p <= 0:
        return
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = [np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
    tot = sum(L) * clamp(p)
    cv.drawCircle(pts[0][0], pts[0][1], dot * eout(min(1, p * 4)), paint(c))
    for (a, b), l in zip(segs, L):
        if tot <= 0:
            break
        k = min(1.0, tot / l) if l > 0 else 1
        line(cv, a[0], a[1], a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, w, c, cap='butt')
        tot -= l


# ---------------------------------------------------------------- render loop
def render(name, dur, draw, out_dir=None, stills=None, fps=FPS):
    out_dir = out_dir or os.environ.get('OUT', HERE)
    os.makedirs(out_dir, exist_ok=True)
    stills = stills if stills is not None else os.environ.get('STILLS')
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    cv = surf.getCanvas()
    if stills:
        paths = []
        for ts in str(stills).split(','):
            t = float(ts)
            cv.clear(col(PAPER))
            draw(cv, t)
            pth = os.path.join(out_dir, f'st_{name}_{ts}.png')
            surf.makeImageSnapshot().save(pth)
            paths.append(pth)
        return paths
    out = os.path.join(out_dir, f'{name}.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba',
                          '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264',
                          '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                          '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    n = int(round(dur * fps))
    for fi in range(n):
        cv.clear(col(PAPER))
        draw(cv, fi / fps)
        p.stdin.write(surf.makeImageSnapshot().toarray().tobytes())
        if fi % 60 == 0:
            print(f'{name}: {fi}/{n}', flush=True)
    p.stdin.close()
    p.wait()
    return out
