"""1-bit dither for video frames.

Ordered dither against a blue-noise threshold mask: it looks like error diffusion (an organic
stipple rather than a Bayer cross-hatch) but every screen position has a fixed threshold, so
static areas stay perfectly still from frame to frame instead of crawling.
"""
import numpy as np
import skia
from scipy.ndimage import binary_erosion

_MASK = {}


def blue_noise(n=64, sigma=1.5, seed=7):
    """n x n threshold mask in (0, 1) by void-and-cluster (Ulichney 1993) on a torus."""
    key = (n, sigma, seed)
    if key in _MASK:
        return _MASK[key]
    rng = np.random.default_rng(seed)
    d = np.minimum(np.arange(n), n - np.arange(n))
    g = np.exp(-d ** 2 / (2 * sigma ** 2))
    K = np.outer(g, g)                                   # Gaussian centred on (0, 0), wrapping

    def kern(i, j):
        return np.roll(np.roll(K, i, 0), j, 1)

    N = n * n
    ones = N // 10
    B = np.zeros((n, n), bool)
    B.flat[rng.choice(N, ones, replace=False)] = True
    E = np.real(np.fft.ifft2(np.fft.fft2(B.astype(float)) * np.fft.fft2(K)))
    for _ in range(4 * N):                               # relax: move the tightest cluster to the largest void
        c = divmod(int(np.argmax(np.where(B, E, -np.inf))), n)
        B[c] = False
        E -= kern(*c)
        v = divmod(int(np.argmin(np.where(B, np.inf, E))), n)
        B[v] = True
        E += kern(*v)
        if v == c:
            break
    rank = np.zeros((n, n), int)
    Bc, Ec = B.copy(), E.copy()
    for r in range(ones - 1, -1, -1):                    # ranks below the prototype: remove clusters
        c = divmod(int(np.argmax(np.where(Bc, Ec, -np.inf))), n)
        Bc[c] = False
        Ec -= kern(*c)
        rank[c] = r
    Bc, Ec = B.copy(), E.copy()
    for r in range(ones, N):                             # ranks above: fill voids
        v = divmod(int(np.argmin(np.where(Bc, np.inf, Ec))), n)
        Bc[v] = True
        Ec += kern(*v)
        rank[v] = r
    _MASK[key] = (rank + 0.5) / N
    return _MASK[key]


def dither_surface(surf, dot=2, lo=0.50, hi=0.96, ink=0.16, rim=2):
    """Dither a (greyscale) skia surface to black and white dots of `dot` px. Tones below `lo`
    go solid black and above `hi` solid white, so ink lines and the paper stay clean and only
    true mid-tones break into dots. ink > 0 also shades the inside of large black shapes as a
    dark stipple of that tone, keeping a solid rim of `rim` dots and every thin line solid."""
    a = surf.makeImageSnapshot().toarray()[..., :3].astype(np.float32).mean(-1) / 255.0
    h, w = a.shape
    s = a.reshape(h // dot, dot, w // dot, dot).mean((1, 3))
    s = np.clip((s - lo) / (hi - lo), 0, 1)
    if ink > 0:
        inner = binary_erosion(s < 0.02, iterations=rim, border_value=1)
        s = np.where(inner, np.maximum(s, ink), s)
    m = blue_noise()
    thr = np.tile(m, (s.shape[0] // m.shape[0] + 1, s.shape[1] // m.shape[1] + 1))[:s.shape[0], :s.shape[1]]
    on = np.repeat(np.repeat(s > thr, dot, 0), dot, 1)
    rgba = np.empty((h, w, 4), np.uint8)
    rgba[..., :3] = np.where(on[..., None], 255, 0)
    rgba[..., 3] = 255
    return skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)
