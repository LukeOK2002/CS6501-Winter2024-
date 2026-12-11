"""
SHOT 011 — Tíogar Ceilteach tee (NOT dithered: product shot)
Brief:   The tee hangs on paper, gently swaying. Top caption (series style):
         "Reverse your subconscious Americanisation by wearing our Tíogar
         Ceilteach* tee". At 2 s an italic footnote fades in at the bottom:
         "*For the Americanised, that means Celtic Tiger btw". The tee flips
         around (a 3D turn about its vertical axis) to show the back print,
         holds, and turns back to the front.
Format:  1080x1440, 12 fps pictures muxed at 24 (series standard), 10 s.
Art:     assets/images/tee_front.webp, tee_back.webp (supplied by the user).

    python3 make.py [--out out/s011_tee]
"""
import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import caption as C  # noqa: E402
from ditherpost import INK, PAPER, _font  # noqa: E402

W, H = 1080, 1440
FPS = 12
DUR = 10.0
NF = int(DUR * FPS)
CAPTION = "Reverse your subconscious Americanisation by wearing our Tíogar Ceilteach* tee"
FOOTNOTE = "*For the Americanised, that means Celtic Tiger btw"
T_NOTE = 2.0                  # footnote starts fading in
NOTE_FADE = 0.6
# turns: (start, end, from_angle, to_angle) in degrees; 0 = front, 180 = back
TURNS = [(3.45, 4.65, 0.0, 180.0), (7.45, 8.65, 180.0, 360.0)]   # no frame lands edge-on
SHIRT_W = 860                 # on-screen width of the tee
CENTER = (W / 2, 850)
FOCAL = 2600.0                # px; perspective strength of the turn


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def angle(t):
    a = 0.0
    for t0, t1, a0, a1 in TURNS:
        if t >= t0:
            a = a0 + (a1 - a0) * ease((t - t0) / (t1 - t0))
    return a


def load(name):
    im = Image.open(os.path.join(ROOT, "assets", "images", f"tee_{name}.webp")).convert("RGBA")
    a = np.array(im)[..., 3]
    ys, xs = np.nonzero(a > 8)
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    s = SHIRT_W / im.width
    return im.resize((SHIRT_W, round(im.height * s)), Image.LANCZOS)


def persp_coeffs(dst, src):
    """PIL PERSPECTIVE coefficients mapping output points dst -> input src."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(b, float)).tolist()


def turned(img, deg, cx, cy):
    """Image of the flat tee rotated `deg` about its vertical axis, seen in
    perspective, placed with its centre at (cx, cy). Returns (layer, width_px)."""
    th = math.radians(deg)
    w, h = img.size
    pts = []
    for sx in (-1, 1):                      # left, right edges of the garment
        x = sx * w / 2 * math.cos(th)
        z = sx * w / 2 * math.sin(th)
        k = FOCAL / (FOCAL + z)
        pts.append((cx + x * k, h / 2 * k))
    (xl, hl), (xr, hr) = pts
    if xr < xl:                             # seeing the far side: mirror so we map correctly
        (xl, hl), (xr, hr) = (xr, hr), (xl, hl)
    dst = [(xl, cy - hl), (xr, cy - hr), (xr, cy + hr), (xl, cy + hl)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    if abs(xr - xl) < 2:
        return Image.new("RGBA", (W, H), (0, 0, 0, 0)), 0.0
    c = persp_coeffs(dst, src)
    lay = img.transform((W, H), Image.PERSPECTIVE, c, Image.BICUBIC)
    return lay, abs(xr - xl)


def shade(layer, k):
    """Darken the tee as it turns edge-on (lambert-ish), keeps alpha."""
    if k >= 0.999:
        return layer
    arr = np.array(layer).astype(np.float32)
    arr[..., :3] *= k
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def oblique(layer, slant=0.21):
    """Synthetic italic (Space Grotesk has no italic): shear about the baseline."""
    w, h = layer.size
    return layer.transform((w, h), Image.AFFINE, (1, slant, -slant * h * 0.8, 0, 1, 0), Image.BICUBIC)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "s011_tee"))
    ap.add_argument("--renders", help="dir of 3D renders r_####.png (tee3d.py); else the 2D card turn")
    a = ap.parse_args()
    fr_dir = os.path.join(a.out, "frames")
    os.makedirs(fr_dir, exist_ok=True)
    front, back = load("front"), load("back")
    # caption: same look as the series captions
    font = _font(C.SIZE, "Medium")
    cap, bottom = C.text_layer(CAPTION, font)
    panel = C.panel_layer(bottom)
    # footnote: italic, bottom-left, smaller
    nf = _font(40, "Regular")
    note = Image.new("RGBA", (W, 90), (0, 0, 0, 0))
    ImageDraw.Draw(note).text((C.MARGIN_X, 20), FOOTNOTE, font=nf, fill=INK + (255,))
    note = oblique(note)
    note_y = H - 128
    # backdrop: paper with a soft vignette
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / W, (yy - H * 0.58) / H)
    bg = np.array(PAPER, np.float32)[None, None] * (1.0 - 0.22 * np.clip(r - 0.15, 0, 1) ** 1.4)[..., None]
    bg = Image.fromarray(bg.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    for f in range(1, NF + 1):
        t = (f - 1) / FPS
        deg = angle(t)
        # idle life: a slow hanging sway and bob
        sway = 1.6 * math.sin(t * 2 * math.pi / 4.2)
        bob = 6 * math.sin(t * 2 * math.pi / 3.1)
        d = deg % 360
        img = back if 90 < d < 270 else front
        cx, cy = CENTER[0], CENTER[1] + bob
        if a.renders:
            lay = Image.open(os.path.join(a.renders, f"r_{f:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
            al = np.array(lay)[..., 3]
            xs = np.nonzero(al.max(0) > 20)[0]
            wpx = (xs.max() - xs.min()) * 0.8 if len(xs) else 0
            ys = np.nonzero(al.max(1) > 20)[0]
            hem_y = ys.max() if len(ys) else CENTER[1] + 420
        else:
            lay, wpx = turned(img, deg, cx, cy)
            lay = lay.rotate(sway, resample=Image.BICUBIC, center=(cx, cy - 380))
            lay = shade(lay, 0.72 + 0.28 * abs(math.cos(math.radians(deg))))
            hem_y = CENTER[1] + 418
        frame = bg.copy()
        # contact shadow on the paper, narrows with the turn
        sh = Image.new("L", (W, H), 0)
        sw = max(wpx, 60) * 0.42
        ImageDraw.Draw(sh).ellipse((cx - sw, hem_y + 10, cx + sw, hem_y + 42), fill=70)
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        frame.paste(Image.new("RGBA", (W, H), INK + (255,)), (0, 0), sh)
        frame.alpha_composite(lay)
        frame.alpha_composite(panel)
        frame.alpha_composite(cap)
        k = min(max((t - T_NOTE) / NOTE_FADE, 0.0), 1.0)
        if k > 0:
            frame.alpha_composite(C.with_alpha(note, k * k * (3 - 2 * k)), (0, note_y))
        frame.convert("RGB").save(os.path.join(fr_dir, f"t_{f:04d}.png"))
    mp4 = os.path.join(a.out, "s011_tee.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(fr_dir, "t_%04d.png"), "-vf", "format=yuv420p", "-r", "24",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-movflags", "+faststart", mp4],
                   check=True)
    print("wrote", mp4)


if __name__ == "__main__":
    main()
