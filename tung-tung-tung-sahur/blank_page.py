"""Lift the ink off manuscript.jpeg, leaving the bare parchment.
python -I blank_page.py manuscript.jpeg blank.jpeg"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

a = np.asarray(Image.open(sys.argv[1]).convert('RGB'), float)
g = a.mean(2)
bg = ndi.zoom(ndi.median_filter(ndi.zoom(g, .25, order=1), 21), 4, order=1)
m = np.zeros_like(g, bool)
sub = np.s_[92:1108, 240:622]
m[sub] = ((g / bg < .9) | (a[..., 0] - a[..., 2] < 14))[sub]
m = ndi.binary_opening(m, np.ones((2, 2))) | (g / bg < .7) & m
m[226:304, 318:546] |= ndi.binary_closing(m[226:304, 318:546], iterations=14)
m = ndi.binary_dilation(m, iterations=5)
w = 1.0 - m
fill = np.zeros_like(a)
done = np.zeros_like(g, bool)
for s in (4, 8, 16, 32):                               # nearest clean paper, then further out
    d = ndi.gaussian_filter(w, s)
    f = np.stack([ndi.gaussian_filter(a[..., c] * w, s) for c in range(3)], 2) / np.maximum(d, 1e-6)[..., None]
    k = (d > .12) & ~done
    fill[k] = f[k]
    done |= k
grain = a - np.stack([ndi.gaussian_filter(a[..., c], 6) for c in range(3)], 2)
tile = np.concatenate([grain[:, 630:840], grain[:, 839:629:-1]], 1)
fill += np.concatenate([tile] * 3, 1)[:, :a.shape[1]] * .8             # paper texture from the bare margin
soft = ndi.gaussian_filter(m.astype(float), 1.5)[..., None]
Image.fromarray(np.clip(a * (1 - soft) + fill * soft, 0, 255).astype('uint8')).save(sys.argv[2], quality=95)
