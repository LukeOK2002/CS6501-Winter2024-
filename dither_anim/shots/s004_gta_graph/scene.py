"""
SHOT 004 — The Spike
Brief:   A 3D line graph drawn across a gridded floor: reported incidents of
         driving on the wrong side of the road, flat through the early 90s,
         then a spike after the first GTA launched (Nov 1997). The camera
         tracks the drawing head at line height, then cranes up and back to
         reveal the spike towering over the baseline.
Data:    ILLUSTRATIVE ONLY (generated below), not real statistics.
Format:  360x480 native -> 1080x1440, 12 fps, no titles (year labels and an
         unlabelled marker post at the launch date are part of the set).
Frames:  84 (7 s)

    python3 scene.py --out <exr_root> [--frames a-b]
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import lib3d as L  # noqa: E402
from mathutils import Vector  # noqa: E402

FPS = 12
NF = 84
Y0, Y1 = 1990.0, 2006.0
X_PER_YEAR = 1.0
LAUNCH = 1997.87            # GTA (Europe), late November 1997


def data():
    """Quarterly index, baseline ~1. Purely illustrative."""
    r = random.Random(1997)
    pts = []
    q = 0
    while True:
        yr = Y0 + q / 4
        if yr > Y1 + 1e-6:
            break
        v = 1.0 + 0.08 * math.sin(yr * 2.1) + r.uniform(-0.09, 0.09) - 0.01 * (yr - Y0)
        if yr > LAUNCH:
            k = yr - LAUNCH
            v += 4.4 * (1 - math.exp(-k / 0.55)) - 0.35 * max(0, k - 2.2) * 0.5
            v += r.uniform(-0.35, 0.35) * min(1, k * 2)
            v += 1.1 * math.exp(-((yr - 2001.9) / 0.5) ** 2)     # second wave
        pts.append((yr, max(0.3, v)))
        q += 1
    return pts


DATA = data()


def xs(yr):
    return (yr - Y0) * X_PER_YEAR


def interp(x):
    """Height of the line at floor coordinate x."""
    pts = [(xs(a), b) for a, b in DATA]
    if x <= pts[0][0]:
        return pts[0][1]
    for (xa, va), (xb, vb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            u = (x - xa) / (xb - xa)
            return va + (vb - va) * u
    return pts[-1][1]


def line_points(head_x):
    pts = [(xs(a), b) for a, b in DATA if xs(a) < head_x]
    pts.append((head_x, interp(head_x)))
    return pts


def build_line(head_x, wall_mat, rail_mat, old=None):
    """Curtain wall (floor -> value) + a square rail along the top."""
    for o in old or []:
        L.bpy.data.objects.remove(o, do_unlink=True)
    pts = line_points(max(head_x, 0.05))
    th, tw = 0.05, 0.05              # wall thickness, rail half-width
    v, f = [], []
    for x, h in pts:
        v += [(x, -th, 0), (x, -th, h), (x, th, h), (x, th, 0)]
    n = len(pts)
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3)]
    f += [(0, 1, 2, 3), (4 * (n - 1) + 3, 4 * (n - 1) + 2, 4 * (n - 1) + 1, 4 * (n - 1))]
    wall = L.mesh_obj("curtain", v, f, wall_mat, 41)
    rv, rf = [], []
    for x, h in pts:
        rv += [(x, -tw, h - tw), (x, -tw, h + tw), (x, tw, h + tw), (x, tw, h - tw)]
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        for k in range(4):
            rf.append((a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4))
    rf += [(3, 2, 1, 0), (4 * (n - 1), 4 * (n - 1) + 1, 4 * (n - 1) + 2, 4 * (n - 1) + 3)]
    rail = L.mesh_obj("rail", rv, rf, rail_mat, 101)
    head = L.sphere("head", (pts[-1][0], 0, pts[-1][1]), 0.11, rail_mat, 102, subdiv=3)
    return [wall, rail, head]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default=f"1-{NF}")
    a = ap.parse_args()
    f0, f1 = (int(v) for v in a.frames.split("-"))

    L.reset(4)
    cam = L.setup_render(fps=FPS, samples=40, world=0.1, lens=35, clip=(0.05, 300))
    floor = L.brick("grid_floor", 0.82, 0.82, 0.25, brick_w=1.0, row_h=1.0, mortar_size=0.025,
                    noise_amt=0.04, offset=0.0)
    back = L.brick("grid_wall", 0.5, 0.5, 0.12, brick_w=400.0, row_h=1.0, mortar_size=0.03,
                   noise_amt=0.04, offset=0.0)
    wall_mat = L.principled("curtain", 0.03, 0.6)
    rail_mat = L.principled("rail", 0.88, 0.25, coat=0.6)
    label_mat = L.principled("label", 0.08, 0.6)
    post_mat = L.principled("post", 0.85, 0.3, emit=0.6)
    W = xs(Y1)
    L.box("floor", (W / 2, 0, -0.05), (W + 60, 60, 0.1), floor, L.ID_GROUND)
    bw = L.box("backwall", (W / 2, 3.0, 4.5), (W + 60, 0.1, 9.0), back, 2)
    bw.visible_shadow = False        # the low back sun must reach the floor
    # axis + year ticks and labels on the floor in front of the line
    L.box("axis", (W / 2, -0.55, 0.01), (W + 0.4, 0.06, 0.02), label_mat, 3)
    for yr in range(int(Y0), int(Y1) + 1):
        x = xs(yr)
        L.box("tick", (x, -0.55, 0.01), (0.05, 0.4 if yr % 2 == 0 else 0.2, 0.02), label_mat, 3)
        if yr % 2 == 0:
            L.text3d(str(yr), (x, -1.25, 0.005), 0.5, label_mat, 4, extrude=0.01)
    # launch marker: a tall slim post with a cap, unlabelled
    xl = xs(LAUNCH)
    L.cyl("marker", (xl, -0.35, 3.75), 0.05, 7.5, post_mat, 42, verts=12)
    L.sphere("marker_cap", (xl, -0.35, 7.55), 0.09, post_mat, 42)
    L.box("marker_foot", (xl, -0.35, 0.02), (0.4, 0.4, 0.04), label_mat, 43, bevel=0.02)
    # backlight: sun behind the graph, shadows run toward the camera
    L.sun((0.35, -0.75, -0.5), energy=4.0, angle_deg=1.0)

    line = []
    t_draw0, t_draw1 = 0.4, 4.9
    def pose(f):
        nonlocal line
        t = (f - 1) / FPS
        u = min(max((t - t_draw0) / (t_draw1 - t_draw0), 0.0), 1.0)
        u = u * u * (3 - 2 * u) * 0.25 + u * 0.75        # mostly linear, soft ends
        hx = u * W
        line = build_line(hx, wall_mat, rail_mat, line)
        hz = interp(hx)
        # tracking shot at line height, then crane up and back for the reveal
        track_c = Vector((hx - 2.2, -8.5, 1.7 + 0.45 * hz))
        track_t = Vector((hx + 1.2, 0.5, 0.3 + 0.55 * hz))
        rev = (t - 4.6) / 2.0
        rev = min(max(rev, 0.0), 1.0)
        rev = rev * rev * (3 - 2 * rev)
        end_c = Vector((W * 0.5 + 3.0, -17.0, 6.5))
        end_t = Vector((W * 0.5, 0.0, 1.8))
        cam.data.lens = 35 - 9 * rev
        cam.location = track_c.lerp(end_c, rev)
        L.look_at(cam, track_t.lerp(end_t, rev))
    L.render_loop(os.path.join(a.out, "graph"), range(f0, f1 + 1), pose,
                  tone={"exposure": 1.0, "black": 0.04, "white": 0.9, "gamma": 1.0})


if __name__ == "__main__":
    main()
