"""Trace a line drawing into centre-line strokes with a width at every point, so it can be drawn on
and bent in code.   python -I trace.py drawing.jpeg strokes.json"""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects

S = 3
im = Image.open(sys.argv[1]).convert('L')
a = np.asarray(im.resize((im.width * S, im.height * S), Image.LANCZOS), float)
ink = remove_small_objects(ndi.gaussian_filter(a, 1.2) < 135, max_size=60)
dist = ndi.distance_transform_edt(ink)
sk = skeletonize(ink)
pts = set(map(tuple, np.argwhere(sk)))
N8 = [(-1, 0), (0, -1), (0, 1), (1, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def nb(p):
    out = []
    for d in N8:
        q = (p[0] + d[0], p[1] + d[1])
        if q in pts:
            # drop diagonals that merely cut a corner
            if d[0] and d[1] and ((p[0] + d[0], p[1]) in pts or (p[0], p[1] + d[1]) in pts):
                continue
            out.append(q)
    return out


NB = {p: nb(p) for p in pts}
nodes = {p for p in pts if len(NB[p]) != 2}
seen, edges = set(), []


def walk(p, q):
    path = [p, q]
    seen.add((p, q)); seen.add((q, p))
    while path[-1] not in nodes and path[-1] != path[0]:
        n = [r for r in NB[path[-1]] if r != path[-2]][0]
        seen.add((path[-1], n)); seen.add((n, path[-1]))
        path.append(n)
    return path


for p in nodes:
    for q in NB[p]:
        if (p, q) not in seen:
            edges.append(walk(p, q))
for p in pts:                                   # closed loops with no junction
    if len(NB[p]) == 2 and not any((p, q) in seen for q in NB[p]):
        edges.append(walk(p, NB[p][0]))

deg = {p: len(NB[p]) for p in nodes}
# prune spurs shorter than the local line width
edges = [e for e in edges if not (len(e) < 1.6 * max(dist[e[0]], dist[e[-1]]) + 3
                                  and 1 in (deg.get(e[0]), deg.get(e[-1])))]

# join edges that run straight on through a junction (nearby ends, opposite directions)
def tang(e, end):
    e = np.array(e, float)
    if end:
        e = e[::-1]
    k = min(len(e) - 1, 22)
    j = min(6, k - 1) if k > 1 else 0
    v = e[j] - e[k]                             # pointing out of the end
    return v / (np.linalg.norm(v) + 1e-9)


edges = [list(map(tuple, e)) for e in edges]
while True:
    ends = [(i, s, np.array(e[-1 if s else 0], float), tang(e, s)) for i, e in enumerate(edges)
            if len(e) > 1 and e[0] != e[-1] for s in (0, 1)]
    cand = []
    for x in range(len(ends)):
        for y in range(x + 1, len(ends)):
            i, s, p, u = ends[x]; j, r, q, v = ends[y]
            if i == j or np.abs(p - q).max() > 9:
                continue
            c = -(u @ v)
            if c > .72:
                cand.append((c, i, s, j, r))
    if not cand:
        break
    used, dead, new = set(), set(), []
    for c, i, s, j, r in sorted(cand, reverse=True):
        if i in used or j in used:
            continue
        used |= {i, j}
        A = edges[i] if s else edges[i][::-1]
        B = edges[j][::-1] if r else edges[j]
        new.append(A + B); dead |= {i, j}
    edges = [e for k, e in enumerate(edges) if k not in dead] + new

out = []
for e in edges:
    P = np.array(e, float)
    if len(P) < 5:
        continue
    w = np.array([dist[p] for p in e]) * 2
    closed = np.abs(P[0] - P[-1]).max() <= 2
    mode = 'wrap' if closed else 'nearest'
    if closed:
        Q = ndi.gaussian_filter1d(P, 5, axis=0, mode='wrap')
    else:                                       # reflect through the ends so they stay put
        n = min(20, len(P) - 1)
        ext = np.vstack([2 * P[0] - P[n:0:-1], P, 2 * P[-1] - P[-2:-n - 2:-1]])
        Q = ndi.gaussian_filter1d(ext, 5, axis=0)[n:n + len(P)]
    w = ndi.gaussian_filter1d(ndi.minimum_filter1d(w, 9, mode=mode), 8, mode=mode)
    idx = np.unique(np.r_[np.arange(0, len(Q), 6), len(Q) - 1])
    xy = Q[idx][:, ::-1] / S
    out.append(np.round(np.c_[xy, w[idx] / S], 2).tolist())
out.sort(key=len, reverse=True)
json.dump(dict(size=im.size, strokes=out), open(sys.argv[2], 'w'), separators=(',', ':'))
print(len(out), 'strokes', [len(s) for s in out][:20])
