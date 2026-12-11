"""
Caption pass: Space Grotesk captions over finished (dithered) shots.

Dark ink text on a paper panel across the top of the frame. The panel is
solid behind the text block, then fades to transparent below it (ombre).
The caption is NOT dithered (crisp type over the 1-bit picture).

Reads the native-res dithered frames written by ditherpost
(out/<shot>/frames/d_*.png) and writes out/<shot>/<name>_captioned.mp4
(+ a still per caption). Captions that change mid-shot ("A -> B") swap
during the shot's dissolve: A fades out over the first half of the
window, B fades in over the second half.

    python3 caption.py captions.json            # every shot in the file
    python3 caption.py captions.json --only s002_flag_brain

captions.json: {"s002_flag_brain": {"dir": "out/s002_flag_brain",
                 "captions": ["text A", "text B"], "swap": [43, 48]}, ...}
swap = first and last (1-based) output frame of the change window.
"""
import argparse
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ditherpost import INK, PAPER, _font  # noqa: E402

SCALE = 3
W, H = 1080, 1440
MARGIN_X = 72
TOP = 78
SIZE = 58
LEAD = 1.16          # line height / font size
FADE = 300           # px of ombre below the solid panel
PAD_BELOW = 34       # solid paper below the last line before the fade begins


def tokens(text):
    """Words with a bold flag. **...** marks bold spans; "GTA VI" never splits."""
    out, bold = [], False
    for w in text.replace("GTA VI", "GTA\u00a0VI").split(" "):
        b0 = bold
        if w.startswith("**"):
            w, b0, bold = w[2:], True, True
        if w.endswith("**") or "**" in w:
            w, bold = w.replace("**", ""), False
        out.append((w, b0))
    return out


def wrap(toks, fonts, width):
    space = fonts[False].getlength(" ")
    lines, cur, cw = [], [], 0.0
    for w, b in toks:
        ww = fonts[b].getlength(w)
        add = ww + (space if cur else 0)
        if cur and cw + add > width + 4:          # a few px of slack inside the margin
            lines.append(cur)
            cur, cw = [(w, b)], ww
        else:
            cur.append((w, b))
            cw += add
    if cur:
        lines.append(cur)
    return lines


def text_layer(text, font):
    """RGBA layer with just the text (ink), and the y where the text block ends."""
    fonts = {False: font, True: _font(SIZE, "Bold")}
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y = TOP
    step = round(SIZE * LEAD)
    space = font.getlength(" ")
    for ln in wrap(tokens(text), fonts, W - 2 * MARGIN_X):
        x = MARGIN_X
        for w, b in ln:
            d.text((x, y), w, font=fonts[b], fill=INK + (255,))
            x += fonts[b].getlength(w) + space
        y += step
    return lay, y - step + round(SIZE * 1.05)


def panel_layer(bottom):
    """Paper panel: solid down to `bottom` + padding, then an ease-out fade."""
    a = np.zeros(H, np.float32)
    solid = bottom + PAD_BELOW
    a[:solid] = 1.0
    u = np.clip((np.arange(H) - solid) / FADE, 0, 1)
    fade = (1 - u) ** 1.6                                          # soft tail
    a[solid:] = fade[solid:]
    alpha = (a * 255).astype(np.uint8)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., :3] = PAPER
    arr[..., 3] = alpha[:, None]
    return Image.fromarray(arr, "RGBA")


def with_alpha(layer, k):
    if k >= 1:
        return layer
    arr = np.array(layer)
    arr[..., 3] = (arr[..., 3].astype(np.float32) * max(k, 0)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def load_bits(d):
    """Dithered native frames of a shot -> list of bool arrays (True = paper)."""
    out = []
    for p in sorted(glob.glob(os.path.join(d, "frames", "d_*.png"))):
        a = np.array(Image.open(p).convert("RGB"), np.int16)
        out.append(np.abs(a - np.array(PAPER)).sum(-1) < np.abs(a - np.array(INK)).sum(-1))
    return out


def caption_weights(i, swaps, n):
    """Per-caption text opacity at output frame i (1-based). Each swap window
    fades the outgoing caption over its first half, the incoming over its second."""
    k = [0.0] * n
    cur = 0
    for j, (a0, a1) in enumerate(swaps):
        if i > a1:
            cur = j + 1
        elif i >= a0:
            u = (i - a0 + 0.5) / (a1 - a0 + 1)
            k[j] = max(0.0, 1 - 2 * u)
            k[j + 1] = max(0.0, 2 * u - 1)
            return k, -1
    k[cur] = 1.0
    return k, cur


def run(name, spec, root):
    from ditherpost import dissolve, to_rgb
    # sources: one shot ("dir") or several joined with 1-bit dissolves ("dirs" + "join")
    dirs = spec.get("dirs") or [spec["dir"]]
    bits = load_bits(os.path.join(root, dirs[0]))
    for k, d in enumerate(dirs[1:]):
        seg = load_bits(os.path.join(root, d))
        n = spec.get("join", [6] * len(dirs))[k]
        tail, bits = bits[-n:], bits[:-n]
        bits += [dissolve(tail[i], seg[i], (i + 1) / (n + 1)) for i in range(n)]
        bits += seg[n:]
    font = _font(SIZE, "Medium")
    texts = spec["captions"]
    layers = [text_layer(t, font) for t in texts]
    # one panel height for the whole clip (tallest caption): no jumping box
    panel = panel_layer(max(b for _, b in layers))
    swaps = spec.get("swaps") or ([spec["swap"]] if spec.get("swap") else [])
    out_dir = os.path.join(root, spec.get("out", dirs[0]))
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, "captioned")
    os.makedirs(tmp, exist_ok=True)
    for old in glob.glob(os.path.join(tmp, "c_*.png")):
        os.remove(old)
    stills = {}
    for i, bit in enumerate(bits, 1):
        img = Image.fromarray(to_rgb(bit, 1)).resize((W, H), Image.NEAREST).convert("RGBA")
        img.alpha_composite(panel)
        ks, key = caption_weights(i, swaps, len(layers))
        for lay, kk in zip(layers, ks):
            if kk > 0:
                img.alpha_composite(with_alpha(lay[0], kk))
        img = img.convert("RGB")
        img.save(os.path.join(tmp, f"c_{i:04d}.png"))
        if key >= 0 and key not in stills:
            stills[key] = img
    paths = bits
    for k, im in stills.items():
        im.save(os.path.join(out_dir, f"{name}_caption_{k + 1}.png"))
    mp4 = os.path.join(out_dir, f"{name}_captioned.mp4")
    # 12 fps pictures, muxed at 24 (each frame held twice), as in ditherpost
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12",
                    "-i", os.path.join(tmp, "c_%04d.png"), "-vf", "format=yuv420p",
                    "-r", "24", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                    "-tune", "grain", "-movflags", "+faststart", mp4], check=True)
    print(name, len(paths), "frames ->", mp4, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("captions")
    ap.add_argument("--only")
    a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(a.captions))     # "dir" paths are relative to it
    spec = json.load(open(a.captions))
    for name, s in spec.items():
        if a.only and name != a.only:
            continue
        run(name, s, root)


if __name__ == "__main__":
    main()
