"""
1-bit dither post-process (stages 5-6 of MASTER_PROMPT.md).

Multilayer EXR (Combined, Depth, Normal, Object Index) + meta.json
  -> tone curve -> world/hero-anchored ordered dither -> ID/normal/depth
     outlines (contrast-inverting) -> two-ink palette -> nearest upscale
  -> crisp (non-dithered) Space Grotesk title overlay
  -> PNG frames, MP4, GIF.

    python3 ditherpost.py EXR_DIR OUT_DIR [--name shot] [--scale 3]
        [--kicker "SHOT 001"] [--title "Lane Change"] [--subtitle "..."]
"""
import argparse
import glob
import json
import os
import subprocess

import numpy as np
import OpenEXR
from PIL import Image, ImageDraw, ImageFont

# --- Look constants (the "style bible" in code) -----------------------------
INK = (0x24, 0x22, 0x1A)      # warm near-black
PAPER = (0xE8, 0xE3, 0xCC)    # aged paper
EXPOSURE = 1.0
BLACK, WHITE, GAMMA = 0.05, 0.88, 1.1   # levels applied in display space
EDGE_NORMAL_COS = np.cos(np.radians(32))
EDGE_DEPTH_REL = 0.004
# pass-index groups (must match the scene script)
ORGANIC = (20, 40)            # silhouette only, no crease lines
HERO_MIN = 100


def bayer(n):
    m = np.array([[0, 2], [3, 1]])
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / m.size


BAYER8 = bayer(8)


def read_exr(path):
    f = OpenEXR.File(path)
    ch = {}
    for p in f.parts:
        for k, v in p.channels.items():
            ch[k] = v.pixels
    comb = ch["ViewLayer.Combined"][..., :3]
    z = ch["ViewLayer.Depth.Z"]
    n = np.stack([ch[f"ViewLayer.Normal.{c}"] for c in "XYZ"], -1)
    idx = np.rint(ch["ViewLayer.Object Index.X"]).astype(np.int32)
    return comb.astype(np.float32), z.astype(np.float32), n.astype(np.float32), idx


def tone(rgb, params=None):
    """Per-shot overrides come from meta.json "tone": exposure/black/white/gamma."""
    p = params or {}
    exposure = p.get("exposure", EXPOSURE)
    black, white, gamma = p.get("black", BLACK), p.get("white", WHITE), p.get("gamma", GAMMA)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    v = np.clip(lum * exposure, 0, None)
    v = v / (1 + 0.15 * v)                        # gentle highlight shoulder
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    v = np.clip((v - black) / (white - black), 0, 1) ** gamma
    return v


def threshold_map(h, w, ground_shift, hero_mask, hero_px):
    yy, xx = np.mgrid[0:h, 0:w]
    # world-anchored: the ground scrolls down by ground_shift px as the camera
    # rises, so index the pattern in ground coordinates
    t = BAYER8[(yy - ground_shift) % 8, xx % 8]
    if hero_mask is not None:
        hx, hy = (int(round(c)) for c in hero_px)
        th = BAYER8[(yy - hy) % 8, (xx - hx) % 8]   # hero-anchored
        t = np.where(hero_mask, th, t)
    return t


def edges(z, n, idx):
    h, w = z.shape
    e = np.zeros((h, w), bool)
    organic = (idx >= ORGANIC[0]) & (idx < ORGANIC[1])
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        zq = np.roll(z, (-dy, -dx), (0, 1))
        nq = np.roll(n, (-dy, -dx), (0, 1))
        iq = np.roll(idx, (-dy, -dx), (0, 1))
        org_q = np.roll(organic, (-dy, -dx), (0, 1))
        id_edge = (idx != iq) & ((idx > 0) | (iq > 0))
        # depth breaks: second difference, so steep-but-continuous surfaces
        # (walls seen at grazing angles) are not flagged
        zp = np.roll(z, (dy, dx), (0, 1))
        # ...and the jump must dwarf the gradient on the other side, so far
        # ground seen at a grazing angle (depth grows non-linearly) isn't inked
        depth_edge = (np.abs(zq + zp - 2 * z) > EDGE_DEPTH_REL * z) & \
                     (np.abs(zq - z) > 3.0 * np.abs(zp - z))
        crease = ((n * nq).sum(-1) < EDGE_NORMAL_COS) & ~organic & ~org_q
        crease &= (idx > 0) & (idx == iq)
        disc = id_edge | depth_edge | crease
        # draw the line on the nearer pixel (for creases: one side only)
        near = (z < zq - 1e-4) | ((np.abs(z - zq) <= 1e-4) & (dy + dx > 0))
        e |= disc & near
    e[0, :] = e[-1, :] = False
    e[:, 0] = e[:, -1] = False
    return e


def box_blur(a, r=2):
    k = 2 * r + 1
    p = np.pad(a, r, mode="edge")
    c = p.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def process_frame(path, fmeta, tone_params=None):
    """fmeta keys (all optional): cam_shift_px (world-anchored ground scroll,
    0 = screen-space dither for free cameras), hero_px (hero-anchored dither)."""
    rgb, z, n, idx = read_exr(path)
    v = tone(rgb, tone_params)
    h, w = v.shape
    hero_px = fmeta.get("hero_px")
    hero = (idx >= HERO_MIN) if hero_px else None
    thr = threshold_map(h, w, fmeta.get("cam_shift_px", 0), hero, hero_px)
    bit = v > thr
    e = edges(z, n, idx)
    # contrast-inverting outlines: paper lines over dark areas, ink over light
    local = box_blur(v, 2)
    bit = np.where(e, local < 0.4, bit)
    return bit, v


def to_rgb(bit, scale):
    pal = np.array([INK, PAPER], np.uint8)
    img = pal[bit.astype(np.uint8)]
    if scale > 1:
        img = img.repeat(scale, 0).repeat(scale, 1)
    return img


FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets",
                    "fonts", "SpaceGrotesk-VF.ttf")


def _font(size, weight):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(weight)
    return f


def _tracked(draw, xy, text, font, tracking, **kw):
    """Draw text with letter-spacing (PIL has no native tracking)."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, **kw)
        x += font.getlength(ch) + tracking
    return x


def make_overlay(W, H, kicker="", title="", subtitle=""):
    """Typography layer: Space Grotesk, top-left, NOT dithered. Sizes scale
    with output width (designed at 1080 px). Paper text, ink stroke, so it
    stays legible over any dither."""
    k = W / 1080
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ink, paper = INK + (255,), PAPER + (255,)
    x, y = round(72 * k), round(84 * k)
    sw = max(2, round(5 * k))
    if kicker:
        f = _font(round(30 * k), "Medium")
        _tracked(d, (x, y), kicker.upper(), f, 5 * k, fill=paper,
                 stroke_width=sw, stroke_fill=ink)
        y += round(48 * k)
    if title:
        f = _font(round(84 * k), "Bold")
        d.text((x, y), title, font=f, fill=paper, stroke_width=round(sw * 1.4),
               stroke_fill=ink)
        y += round(100 * k)
    if subtitle:
        f = _font(round(34 * k), "Regular")
        d.text((x, y), subtitle, font=f, fill=paper, stroke_width=sw,
               stroke_fill=ink)
    return ov


BAYER16 = bayer(16)


def dissolve(a, b, p):
    """1-bit cross-dissolve: each pixel switches from a to b when the ordered
    threshold drops below progress p (0..1). Stays on-style (no greys)."""
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    return np.where(BAYER16[yy % 16, xx % 16] < p, b, a)


def render_segment(exr_dir, frames=None):
    meta = json.load(open(os.path.join(exr_dir, "meta.json")))
    paths = sorted(glob.glob(os.path.join(exr_dir, "f_*.exr")))
    out = []
    for p in paths:
        f = int(os.path.basename(p)[2:6])
        if frames and not (frames[0] <= f <= frames[1]):
            continue
        bit, v = process_frame(p, meta["frames"].get(str(f), {}), meta.get("tone"))
        out.append((f, bit, v))
    return meta, out


def encode(bits, out_dir, name, fps, scale, overlay=None, stills=()):
    """bits: list of 2-D bool arrays (native res). Writes PNG frames, MP4, GIF."""
    frames_dir = os.path.join(out_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    for old in glob.glob(os.path.join(frames_dir, "d_*.png")):
        os.remove(old)
    for i, bit in enumerate(bits, 1):
        Image.fromarray(to_rgb(bit, 1)).save(os.path.join(frames_dir, f"d_{i:04d}.png"))
    H, W = (d * scale for d in bits[0].shape)
    ov_path = os.path.join(out_dir, f"{name}_overlay.png")
    if overlay:
        overlay.save(ov_path)
    for i in stills:
        img = Image.fromarray(to_rgb(bits[i], scale)).convert("RGBA")
        if overlay:
            img.alpha_composite(overlay)
        img.convert("RGB").save(os.path.join(out_dir, f"{name}_still_{i + 1:03d}.png"))
    src = os.path.join(frames_dir, "d_%04d.png")
    ins = ["-framerate", str(fps), "-i", src] + (["-i", ov_path] if overlay else [])
    vf = f"[0:v]scale={W}:{H}:flags=neighbor" + \
         ("[b];[b][1:v]overlay=0:0" if overlay else "") + ",format=yuv420p"
    # -r 24 output: each 12 fps frame is held twice, which plays smoothly
    # everywhere (some players stutter on 12 fps streams)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", vf,
                    "-r", str(max(24, fps)), "-c:v", "libx264", "-preset", "slow",
                    "-crf", "12", "-tune", "grain", "-movflags", "+faststart",
                    os.path.join(out_dir, f"{name}.mp4")], check=True)
    gw, gh = W * 2 // 3, H * 2 // 3
    g = f"[0:v]scale={gw}:{gh}:flags=neighbor"
    if overlay:
        g += f"[b];[1:v]scale={gw}:{gh}:flags=lanczos[o];[b][o]overlay=0:0"
    g += (",split[a][c];[a]palettegen=max_colors=%d:reserve_transparent=0[p];"
          "[c][p]paletteuse=dither=none" % (16 if overlay else 2))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", g,
                    "-loop", "0", os.path.join(out_dir, f"{name}.gif")], check=True)


def run_edit(edit_path, root, out_dir, scale, overlay=None):
    """edit.json:
    {"name": "s002_x", "segments": [{"exr": "room", "frames": [1, 48]}, ...],
     "dissolve": [6, ...]}   # frames of overlap between segment i and i+1
    Segment "exr" paths are relative to ROOT (the shot's EXR directory)."""
    ed = json.load(open(edit_path))
    segs = []
    fps = 12
    for sg in ed["segments"]:
        meta, fr = render_segment(os.path.join(root, sg["exr"]), sg.get("frames"))
        fps = meta.get("fps", fps)
        segs.append([b for _, b, _ in fr])
        print(f"segment {sg['exr']}: {len(fr)} frames", flush=True)
    bits = list(segs[0])
    for k, seg in enumerate(segs[1:]):
        n = ed.get("dissolve", [0] * len(segs))[k]
        if n:
            tail = bits[-n:]
            bits = bits[:-n]
            for i in range(n):
                bits.append(dissolve(tail[i], seg[i], (i + 1) / (n + 1)))
        bits.extend(seg[n:])
    stills = [0, len(bits) // 2, len(bits) - 1]
    encode(bits, out_dir, ed["name"], fps, scale, overlay, stills)
    return bits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exr_dir", help="EXR dir (or, with --edit, the root of segment dirs)")
    ap.add_argument("out_dir")
    ap.add_argument("--name", default="shot")
    ap.add_argument("--edit", help="edit.json describing segments + dissolves")
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--kicker", default="", help="small tracked caps line")
    ap.add_argument("--title", default="", help="headline")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    if a.edit:
        ed = json.load(open(a.edit))
        first = os.path.join(a.exr_dir, ed["segments"][0]["exr"], "meta.json")
        res = json.load(open(first))["res"]
    else:
        res = json.load(open(os.path.join(a.exr_dir, "meta.json")))["res"]
    W, H = (r * a.scale for r in res)
    overlay = None
    if a.kicker or a.title or a.subtitle:
        overlay = make_overlay(W, H, a.kicker, a.title, a.subtitle)
    if a.edit:
        run_edit(a.edit, a.exr_dir, a.out_dir, a.scale, overlay)
        return
    meta, fr = render_segment(a.exr_dir)
    for f, bit, v in fr:
        if f in (fr[0][0], 60):
            Image.fromarray((v * 255).astype(np.uint8)).save(
                os.path.join(a.out_dir, f"{a.name}_tone_f{f}.png"))
    if a.no_video:
        bits = [b for _, b, _ in fr]
        for i in {0, len(bits) // 2}:
            img = Image.fromarray(to_rgb(bits[i], a.scale)).convert("RGBA")
            if overlay:
                img.alpha_composite(overlay)
            img.convert("RGB").save(os.path.join(a.out_dir, f"{a.name}_still_{i + 1:03d}.png"))
        return
    encode([b for _, b, _ in fr], a.out_dir, a.name, meta.get("fps", 24), a.scale,
           overlay, stills=[0, len(fr) // 2])


if __name__ == "__main__":
    main()
