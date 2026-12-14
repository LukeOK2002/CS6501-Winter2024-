"""80s CRT TV filter for rendered slides.

    python3 crt.py in.mp4 out.mp4        # video: adds channel-change static at the start
    python3 crt.py in.png out.png        # still

Effects: horizontal softness, bloom/glow, RGB colour fringing, aperture-grille
(vertical RGB stripes), faint scanlines, line wobble, flicker, grain, vignette.
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1440, 30
rng = np.random.default_rng(7)

# aperture grille: 6px period, R R G G B B columns
cols = np.arange(W) % 6
GRILLE = np.full((1, W, 3), 0.42, np.float32)
for c in range(3):
    GRILLE[0, cols // 2 == c, c] = 1.0
SCAN = (0.9 + 0.1 * (np.arange(H) % 3 != 2)).astype(np.float32)[:, None, None]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = (1 - 0.45 * (((xx / W - .5) * 1.6) ** 2 + ((yy / H - .5) * 1.3) ** 2)).clip(0, 1)[..., None]


def hblur(a, r):
    """box blur along x (radius r) via cumulative sum"""
    p = np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode='edge')
    c = np.cumsum(p, axis=1, dtype=np.float32)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def crt(frame, t, intro=False):
    img = frame.astype(np.float32) / 255.0
    # line wobble: each row shifted by a slow sine plus an occasional tracking band
    shift = 1.6 * np.sin(yy[:, 0] * 0.021 + t * 4.0)
    band = (t * 260) % (H + 400) - 200
    shift += 6 * np.exp(-((yy[:, 0] - band) / 26) ** 2) * (0.5 + 0.5 * np.sin(t * 13))
    idx = (np.arange(W)[None, :] - shift[:, None]).round().astype(int).clip(0, W - 1)
    img = np.take_along_axis(img, idx[..., None].repeat(3, 2), axis=1)
    # colour fringing
    img[..., 0] = np.roll(img[..., 0], 3, axis=1)
    img[..., 2] = np.roll(img[..., 2], -3, axis=1)
    # softness
    img = hblur(img, 2)
    # bloom
    small = Image.fromarray((img * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    glow = np.asarray(small.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR), np.float32) / 255.0
    img = img + 0.75 * glow
    # tube
    img = img * GRILLE * SCAN * 1.55
    img *= VIGNETTE
    img *= 1 + 0.025 * np.sin(t * 57)  # flicker
    img += rng.normal(0, 0.025, (H, W, 1)).astype(np.float32)
    if intro is not False:  # channel change: static, then picture rolls into place
        k = intro
        noise = rng.random((H // 3, W // 3, 1)).astype(np.float32).repeat(3, 0).repeat(3, 1)
        roll = int((1 - k) ** 2 * H * 0.6)
        img = np.roll(img, -roll, axis=0)
        img = img * k + noise * (1 - k) * 0.9
    return (img.clip(0, 1) * 255).astype(np.uint8)


def video(src, dst):
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100', '-shortest',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = n / FPS
        intro = min(1.0, t / 0.35) if t < 0.35 else False
        enc.stdin.write(crt(np.frombuffer(buf, np.uint8).reshape(H, W, 3), t, intro).tobytes())
        n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    print(f'wrote {dst} ({n} frames)')


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    if src.endswith('.mp4'):
        video(src, dst)
    else:
        Image.fromarray(crt(np.asarray(Image.open(src).convert('RGB')), 1.3)).save(dst)
        print(f'wrote {dst}')
