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


def wrap(text, font, width):
    lines, cur = [], ""
    for w in text.replace("GTA VI", "GTA\u00a0VI").split(" "):     # never split "GTA VI"
        t = (cur + " " + w).strip()
        if font.getlength(t) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_layer(text, font):
    """RGBA layer with just the text (ink), and the y where the text block ends."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y = TOP
    step = round(SIZE * LEAD)
    for ln in wrap(text, font, W - 2 * MARGIN_X):
        d.text((MARGIN_X, y), ln, font=font, fill=INK + (255,))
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


def run(name, spec, root):
    src = os.path.join(root, spec["dir"], "frames")
    paths = sorted(glob.glob(os.path.join(src, "d_*.png")))
    font = _font(SIZE, "Medium")
    texts = spec["captions"]
    layers = [text_layer(t, font) for t in texts]
    # one panel height for the whole shot (tallest caption): no jumping box
    panel = panel_layer(max(b for _, b in layers))
    swap = spec.get("swap")
    tmp = os.path.join(root, spec["dir"], "captioned")
    os.makedirs(tmp, exist_ok=True)
    for old in glob.glob(os.path.join(tmp, "c_*.png")):
        os.remove(old)
    stills = {}
    for i, p in enumerate(paths, 1):
        img = Image.open(p).convert("RGB").resize((W, H), Image.NEAREST).convert("RGBA")
        img.alpha_composite(panel)
        if len(layers) == 1 or not swap:
            img.alpha_composite(layers[0][0])
            key = 0
        else:
            a0, a1 = swap
            u = (i - a0 + 0.5) / (a1 - a0 + 1)            # 0..1 across the window
            ka = 1.0 if i < a0 else max(0.0, 1 - 2 * u) if i <= a1 else 0.0
            kb = 0.0 if i < a0 else max(0.0, 2 * u - 1) if i <= a1 else 1.0
            if ka > 0:
                img.alpha_composite(with_alpha(layers[0][0], ka))
            if kb > 0:
                img.alpha_composite(with_alpha(layers[1][0], kb))
            key = 0 if i < a0 else (1 if i > a1 else -1)
        img = img.convert("RGB")
        img.save(os.path.join(tmp, f"c_{i:04d}.png"))
        if key >= 0 and (key not in stills or i == len(paths) // 2):
            stills[key] = img
    out_dir = os.path.join(root, spec["dir"])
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
