"""Turn MPM particles into a crisp, anti-aliased liquid surface (black stout, white head)."""
import numpy as np
import skia
from scipy.ndimage import gaussian_filter

SPACING = 2.5
DENS = 1.0 / SPACING ** 2          # particles per px^2 inside the body


def splat(px, py, w, x0, y0, nx, ny):
    """Bilinear splat of weighted points onto an (ny, nx) grid with origin (x0, y0)."""
    g = np.zeros((ny + 2) * (nx + 2))
    fx, fy = px - x0, py - y0
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - ix, fy - iy
    ok = (ix >= 0) & (iy >= 0) & (ix < nx) & (iy < ny)
    ix, iy, tx, ty, w = ix[ok], iy[ok], tx[ok], ty[ok], w[ok]
    for dx, dy, ww in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)),
                       (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
        np.add.at(g, (iy + dy) * (nx + 2) + ix + dx, w * ww)
    return g.reshape(ny + 2, nx + 2)[:ny, :nx]


def aa_mask(field, thr):
    """Anti-aliased inside mask using a first-order signed-distance estimate."""
    gy, gx = np.gradient(field)
    gm = np.sqrt(gx * gx + gy * gy) + 1e-9
    return np.clip((field - thr) / gm + 0.5, 0, 1)


def fluid_image(sx, sy, foam_w, box, sigma=3.4, foam_inset=0.88, scale=1.0, floor_band=0):
    """sx, sy: particle screen coords. foam_w: 0..1 head weight per particle.
    box = (x0, y0, x1, y1) screen region. Returns (skia.Image, x0, y0)."""
    x0, y0, x1, y1 = box
    sigma = sigma * scale
    dens = DENS / scale ** 2
    nx, ny = x1 - x0, y1 - y0
    allf = gaussian_filter(splat(sx, sy, np.ones_like(sx), x0, y0, nx, ny), sigma)
    a_all = aa_mask(allf, 0.42 * dens)
    if floor_band:      # no-slip floor leaves the lowest particle rows sparse: close the gaps
        r0 = ny - floor_band
        a_all[r0:] = np.maximum(a_all[r0:], a_all[r0 - 1][None, :])
    rgba = np.zeros((ny, nx, 4), np.uint8)
    if foam_w is not None and foam_w.max() > 0.01:
        ff = gaussian_filter(splat(sx, sy, foam_w, x0, y0, nx, ny), sigma)
        a_foam = aa_mask(ff, foam_inset * dens) * a_all
    else:
        a_foam = np.zeros_like(a_all)
    # premultiplied: black body, white head
    a = (a_all * 255 + .5).astype(np.uint8)
    wv = (a_foam * 255 + .5).astype(np.uint8)
    rgba[..., 0] = wv
    rgba[..., 1] = wv
    rgba[..., 2] = wv
    rgba[..., 3] = a
    img = skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType,
                               alphaType=skia.kPremul_AlphaType)
    return img, x0, y0
