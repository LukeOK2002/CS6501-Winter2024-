"""Trace the hand-lettered 'An Tuncach' off manuscript.jpeg into outlines (name.json).
python -I trace_name.py manuscript.jpeg name.json"""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.measure import find_contours, label

X0, Y0, X1, Y1, S = 300, 1048, 565, 1104, 10
im = Image.open(sys.argv[1]).convert('L').crop((X0, Y0, X1, Y1))
a = np.asarray(im.resize((im.width * S, im.height * S), Image.BICUBIC), float)
bg = ndi.gaussian_filter(ndi.percentile_filter(a[::S, ::S], 85, 25), 4)
bg = np.asarray(Image.fromarray(bg).resize((a.shape[1], a.shape[0]), Image.BICUBIC))
f = ndi.gaussian_filter(a / bg, 3.0)
lab = label(f < .58)
for i, s in enumerate(ndi.find_objects(lab), 1):       # drop specks and the two quote marks
    h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
    print(i, 'x', s[1].start / S, 'y', s[0].start / S, 'w', w / S, 'h', h / S)
    if h < 13 * S:
        f[ndi.binary_dilation(lab == i, iterations=14)] = 1.0
out = []
for c in find_contours(np.pad(f, 4, constant_values=1.0), .58):
    if len(c) > 60:
        c = ndi.gaussian_filter1d(c[:-1], 5, axis=0, mode='wrap')[::5, ::-1] / S
        out.append(c)
lo = np.min([c.min(0) for c in out], 0)
hi = np.max([c.max(0) for c in out], 0)
json.dump(dict(w=round(hi[0] - lo[0], 2), h=round(hi[1] - lo[1], 2),
               paths=[np.round(c - lo, 2).tolist() for c in out]), open(sys.argv[2], 'w'), separators=(',', ':'))
print(len(out), 'outlines', hi - lo)
