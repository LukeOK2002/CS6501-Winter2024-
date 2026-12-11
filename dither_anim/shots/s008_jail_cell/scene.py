"""
SHOT 008 — The Cell
Brief:   A man sits on the concrete bench at the back of a jail cell, facing
         the camera, elbows on his knees, head down. The barred door (hinged
         on the left, opening out toward us) swings shut and slams; the
         corridor light throws the bars' shadows across him. After the clang
         he slowly lifts his head and stares down the lens.
Camera:  in the corridor, static (a jolt on the slam, then a very slow push).
Light:   hard corridor lamp behind/above the camera (bar shadows), a dim bulb
         in the cell, a small barred window high on the back wall.
Figure:  pipeline/human3d.py (Blender Studio human base mesh, CC0), rigged
         and clothed in a prison jumpsuit.
Format:  360x480 native -> 1080x1440, 12 fps, no titles. 60 frames (5 s).

    python3 scene.py --out <exr_root> [--frames a-b]
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import lib3d as L  # noqa: E402
import human3d as H  # noqa: E402
from mathutils import Vector  # noqa: E402

FPS = 12
NF = 60
CELL_W, CELL_D, CELL_H = 2.6, 3.0, 2.8
DOOR_W = 0.9
HINGE_X = -0.45
T_SWING, T_SLAM = 1.0, 1.75
OPEN_DEG = -105.0


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def bars_panel(name, x0, x1, z0, z1, mat, idx, parent=None, pitch=0.125, r=0.018, rails=(0.12, 1.05, 2.0)):
    """Vertical round bars between x0..x1 (local, at y=0) plus flat rails."""
    n = max(2, int(round((x1 - x0) / pitch)))
    objs = []
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        objs.append(L.cyl(name + "_bar", (x, 0, (z0 + z1) / 2), r, z1 - z0, mat, idx, verts=10,
                          parent=parent))
    for zr in rails:
        objs.append(L.box(name + "_rail", ((x0 + x1) / 2, 0, zr), (x1 - x0 + 0.04, 0.05, 0.06), mat, idx,
                          bevel=0.006, parent=parent))
    return objs


def build_cell():
    block = L.brick("block", 0.36, 0.32, 0.24, brick_w=0.4, row_h=0.2, mortar_size=0.012,
                    noise_amt=0.1)
    floor = L.noisy("concrete", 0.2, 0.3, scale=14, macro=(0.8, 1.1))
    ceil = L.noisy("ceiling", 0.4, 0.5, scale=10)
    bench_m = L.noisy("bench", 0.34, 0.42, scale=18)
    steel = L.principled("steel", 0.55, 0.35, metallic=0.8)
    iron = L.principled("iron", 0.05, 0.65, metallic=0.2)
    W, D, Hh = CELL_W, CELL_D, CELL_H
    L.box("floor", (0, D / 2 - 2.0, -0.05), (8, D + 6, 0.1), floor, L.ID_GROUND)
    L.box("ceiling", (0, D / 2 - 2.0, Hh + 0.05), (8, D + 6, 0.1), ceil, 9)
    L.box("back", (0, D + 0.1, Hh / 2), (W + 0.4, 0.2, Hh), block, 2)
    for sx in (-1, 1):
        L.box("side", (sx * (W / 2 + 0.1), D / 2, Hh / 2), (0.2, D, Hh), block, 3)
        # corridor walls flanking the cell front
        L.box("front_wall", (sx * (W / 2 + 1.2), 0, Hh / 2), (2.0, 0.3, Hh), block, 4)
    L.box("lintel", (0, 0, Hh - 0.15), (W, 0.3, 0.3), block, 4)
    # bench along the back wall, on two blocks
    L.box("bench", (0, D - 0.25, 0.42), (2.1, 0.52, 0.08), bench_m, 5, bevel=0.01)
    for sx in (-1, 1):
        L.box("bench_leg", (sx * 0.8, D - 0.25, 0.19), (0.12, 0.45, 0.38), bench_m, 5)
    # steel toilet in the right corner
    L.cyl("toilet", (0.95, D - 0.35, 0.22), 0.2, 0.44, steel, 41, verts=24)
    L.cyl("toilet_rim", (0.95, D - 0.38, 0.45), 0.21, 0.04, steel, 41, verts=24)
    L.box("toilet_back", (0.95, D - 0.08, 0.55), (0.42, 0.16, 0.5), steel, 41, bevel=0.02)
    # small barred window high on the back wall
    win = L.empty("window", (-0.55, D, 2.25))
    L.box("win_sill", (0, -0.12, -0.24), (0.62, 0.1, 0.04), block, 6, parent=win)
    sky = L.principled("night", 0.6, 1.0, emit=0.5)
    L.box("win_glow", (0, 0.06, 0), (0.56, 0.02, 0.42), sky, 7, parent=win)
    for k in range(4):
        L.cyl("win_bar", (-0.21 + 0.14 * k, -0.02, 0), 0.014, 0.44, iron, 43, verts=8, parent=win)
    # fixed bar sections either side of the door
    bars_panel("fixed_l", -W / 2, HINGE_X - 0.05, 0.0, Hh - 0.3, iron, 44)
    bars_panel("fixed_r", HINGE_X + DOOR_W + 0.05, W / 2, 0.0, Hh - 0.3, iron, 44)
    for x in (HINGE_X - 0.04, HINGE_X + DOOR_W + 0.04):
        L.box("jamb", (x, 0, (Hh - 0.3) / 2), (0.06, 0.08, Hh - 0.3), iron, 45)
    L.box("lock_strike", (HINGE_X + DOOR_W + 0.08, -0.02, 1.0), (0.1, 0.12, 0.22), iron, 46, bevel=0.01)
    # the door: a pivot at the hinge
    hinge = L.empty("door_hinge", (HINGE_X, 0, 0))
    bars_panel("door", 0.04, DOOR_W - 0.04, 0.03, Hh - 0.33, iron, 47, parent=hinge,
               rails=(0.1, 0.8, 1.62, 2.3))
    L.box("door_stile_a", (0.02, 0, (Hh - 0.3) / 2), (0.05, 0.06, Hh - 0.33), iron, 47, parent=hinge)
    L.box("door_stile_b", (DOOR_W - 0.02, 0, (Hh - 0.3) / 2), (0.05, 0.06, Hh - 0.33), iron, 47,
          parent=hinge)
    L.box("door_lock", (DOOR_W - 0.07, -0.05, 1.1), (0.18, 0.08, 0.26), iron, 48, bevel=0.012,
          parent=hinge)
    L.box("door_slot", (DOOR_W * 0.5, 0, 0.8), (0.28, 0.06, 0.1), iron, 48, bevel=0.01, parent=hinge)
    return hinge


def build_man():
    suit = L.noisy("jumpsuit", 0.6, 0.7, scale=40, rough=0.85)
    man = H.Human(outfit={"mats": {"top": suit, "bottom": suit,
                                   "shoes": L.principled("slipons", 0.08, 0.6),
                                   "hair": L.noisy("hair", 0.03, 0.08, scale=300, rough=0.6)},
                          "sleeve": 0.42, "belt": 0.56},
                  level=1, skin=0.5)
    man.place((0.0, CELL_D - 0.38, 0.0), 0.0)
    return man


def door_angle(t):
    if t < T_SWING:
        return OPEN_DEG
    if t < T_SLAM:
        u = (t - T_SWING) / (T_SLAM - T_SWING)
        return OPEN_DEG * (1 - u ** 2.2)                       # accelerating shut
    k = t - T_SLAM
    return -5.0 * math.exp(-k * 6.0) * abs(math.sin(k * 18.0))   # rebound and settle


def man_pose(man, t):
    base = man.base
    # slumped forward, elbows on knees, hands loosely clasped; head down until
    # after the slam (a flinch on the clang), then it lifts to the lens
    flinch = math.exp(-((t - T_SLAM - 0.12) / 0.1) ** 2)
    lift = ease((t - 2.55) / 1.5)
    breath = 0.015 * math.sin(t * 2 * math.pi / 3.6)
    spine = (0.42 - 0.05 * lift - 0.04 * flinch, 0.0, 0.0)
    chest = (0.26 - 0.04 * lift + breath, 0.0, 0.0)
    neck = (0.15 - 0.42 * lift, 0.0, 0.0)
    head = (0.38 - 0.62 * lift - 0.12 * flinch, 0.0, 0.0)
    fy = base.y - 0.36
    man.pose(hips=(0, 0.1, -0.30), spine=spine, chest=chest, neck=neck, head=head,
             foot_l=Vector((0.2, fy, 0.09)), foot_r=Vector((-0.2, fy, 0.09)),
             knee_l=Vector((0.45, base.y - 2.0, 1.2)), knee_r=Vector((-0.45, base.y - 2.0, 1.2)))
    # arms hang from wherever the lean put the shoulders
    tgt = {}
    for side, sx in (("l", 1), ("r", -1)):
        sh = man.joint("upper_arm_" + side)
        tgt["hand_" + side] = sh + Vector((-sx * 0.15, -0.3, -0.42 + 0.02 * flinch))
        tgt["elbow_" + side] = sh + Vector((sx * 0.5, 0.2, -0.7))
    man.pose(hips=(0, 0.1, -0.30), spine=spine, chest=chest, neck=neck, head=head, **tgt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default=f"1-{NF}")
    a = ap.parse_args()
    f0, f1 = (int(v) for v in a.frames.split("-"))
    L.reset(8)
    cam = L.setup_render(fps=FPS, samples=48, world=0.02, lens=36, clip=(0.05, 60))
    hinge = build_cell()
    man = build_man()
    # light: hard corridor lamp up behind the camera (casts the bar shadows)
    sd = L.bpy.data.lights.new("corridor", "SPOT")
    sd.energy, sd.spot_size, sd.spot_blend, sd.shadow_soft_size = 900.0, math.radians(34), 0.45, 0.04
    lamp = L.bpy.data.objects.new("corridor", sd)
    L.bpy.context.scene.collection.objects.link(lamp)
    lamp.location = (0.7, -2.3, 2.65)
    L.look_at(lamp, (0.0, CELL_D - 0.45, 0.85))
    L.point_light((0.2, CELL_D * 0.5, CELL_H - 0.25), 10.0, radius=0.06)      # dim cell bulb
    L.box("bulb_cage", (0.2, CELL_D * 0.5, CELL_H - 0.12), (0.16, 0.16, 0.16),
          L.principled("cage", 0.1, 0.5), 49, bevel=0.02)
    L.area_light((-0.55, CELL_D + 0.6, 2.25), (0.0, 1.0, 0.6), 0.5, 40.0)    # window spill
    rng = random.Random(4)
    jolt = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) for _ in range(64)]
    cam0 = Vector((0.187, -1.55, 1.22))
    tgt = Vector((0.0, CELL_D - 0.4, 0.98))

    def pose(f):
        t = (f - 1) / FPS
        hinge.rotation_euler = (0, 0, math.radians(door_angle(t)))
        man_pose(man, t)
        push = 0.25 * ease((t - 2.2) / 2.8)
        c = cam0 + (tgt - cam0).normalized() * push
        if t >= T_SLAM:
            k = t - T_SLAM
            c = c + jolt[int(k * 24) % 64] * 0.03 * math.exp(-k * 7)
        cam.location = c
        L.look_at(cam, tgt)
    L.render_loop(os.path.join(a.out, "cell"), range(f0, f1 + 1), pose,
                  tone={"exposure": 1.1, "black": 0.03, "white": 0.8, "gamma": 1.0})


if __name__ == "__main__":
    main()
