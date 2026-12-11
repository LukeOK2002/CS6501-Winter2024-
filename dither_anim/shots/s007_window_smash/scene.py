"""
SHOT 007 — Smash and Grab
Brief:   Night street. A man in a dark hoodie stands at a parked car's driver
         door, glances up and down the street, winds up and drives his elbow
         through the side window. The tempered glass bursts into glittering
         crumbs. He reaches in, pops the lock, pulls the door open (it hides
         him as he gets in), slams it, the headlights flick on and the car
         pulls out past the camera and away down the street.
Camera:  low on the road ahead of the car's front quarter, looking back along
         the driver's side; slow drift, jolt on the smash and the slam, whip
         pan to follow the car as it passes.
Light:   sodium-style street lamp pool over the car, a far lamp down the road,
         shop-window glow on the wall behind; then the car's own headlights.
Figure:  pipeline/human3d.py (Blender Studio human base mesh, CC0).
Format:  360x480 native -> 1080x1440, 12 fps, no titles. 96 frames (8 s).

Car frame: built facing +X (car-local X forward, Y left, Z up); RHD, so the
driver's door is on the -Y side. Until it drives off, car-local == world.

    python3 scene.py --out <exr_root> [--frames a-b | --frames 1,19,40]
"""
import argparse
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import lib3d as L  # noqa: E402
import human3d as H  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

bpy = L.bpy
FPS = 12
NF = 96
# beats (seconds)
T_HIT = 1.5          # elbow meets glass
T_REACH = 2.05       # hand inside, unlocking
T_PULL0, T_PULL1 = 2.95, 3.3   # pulls the door to ~25 deg, lets it swing
T_CLOSE0, T_SLAM = 4.65, 5.1
T_LIGHTS = 5.45
T_GO = 5.8
ACCEL = 4.6
HINGE = Vector((0.96, -0.89, 0.0))      # door hinge (car-local), front edge of door
DOOR_LEN = 1.27
OPEN_MAX = 58.0
# driver window pane (car-local, door closed): front-bottom, rear-bottom, rear-top, front-top
PANE = [Vector((0.94, -0.86, 0.97)), Vector((-0.29, -0.86, 0.97)),
        Vector((-0.29, -0.745, 1.45)), Vector((0.33, -0.745, 1.45))]


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def clamp01(u):
    return min(max(u, 0.0), 1.0)


# ----------------------------------------------------------------------------
# Set
# ----------------------------------------------------------------------------
def build_street():
    asphalt = L.noisy("asphalt", 0.1, 0.17, scale=30, macro=(0.8, 1.15))
    flags = L.brick("flags", 0.42, 0.36, 0.22, brick_w=0.6, row_h=0.6, mortar_size=0.008,
                    noise_amt=0.12)
    kerb_m = L.noisy("kerb", 0.45, 0.55, scale=20)
    wall = L.brick("wall", 0.3, 0.24, 0.16, brick_w=0.24, row_h=0.075, mortar_size=0.008,
                   noise_amt=0.15)
    paint = L.principled("line", 0.75, 0.6)
    dark = L.principled("shopdark", 0.03, 0.2, coat=1.0)
    glow = L.principled("shopglow", 0.5, 1.0, emit=0.35)
    iron = L.principled("post", 0.08, 0.5, metallic=0.4)
    L.box("road", (15, -4, -0.05), (120, 14, 0.1), asphalt, L.ID_GROUND)
    L.box("kerb", (15, 1.35, 0.07), (120, 0.2, 0.14), kerb_m, 1, bevel=0.02)
    L.box("pavement", (15, 3.0, 0.065), (120, 3.1, 0.13), flags, 2)
    L.box("wall", (15, 4.75, 4.5), (120, 0.4, 9.0), wall, 3)
    for k in range(-8, 16):                                    # centre-line dashes
        L.box("dash", (k * 6.0, -3.7, 0.003), (3.0, 0.12, 0.006), paint, 4)
    # shop fronts: dark glass with a faint interior glow, framed
    for x0, w in ((-5.2, 3.2), (2.6, 3.6), (9.5, 3.0), (17.0, 3.4)):
        L.box("shop_glass", (x0 + w / 2, 4.52, 1.55), (w, 0.04, 2.0), dark, 5)
        L.box("shop_glow", (x0 + w / 2, 4.62, 1.55), (w - 0.1, 0.02, 1.9), glow, 6)
        L.box("shop_sill", (x0 + w / 2, 4.45, 0.45), (w + 0.2, 0.16, 0.12), kerb_m, 7)
        L.box("shop_head", (x0 + w / 2, 4.45, 2.65), (w + 0.2, 0.16, 0.2), kerb_m, 7)
        for xm in (x0, x0 + w / 2, x0 + w):
            L.box("mullion", (xm, 4.48, 1.55), (0.07, 0.08, 2.0), iron, 8)
    # street lamps (poles on the pavement, heads over the road)
    lamps = []
    for x in (-1.6, 14.0, 29.0):
        L.cyl("lamp_post", (x, 1.75, 2.5), 0.06, 5.0, iron, 40, verts=12)
        L.box("lamp_arm", (x, 1.15, 4.95), (0.07, 1.3, 0.07), iron, 40)
        L.box("lamp_head", (x, 0.45, 4.88), (0.28, 0.5, 0.12), iron, 41, bevel=0.03)
        L.box("lamp_lens", (x, 0.45, 4.81), (0.22, 0.4, 0.02), L.principled("lens", 1.0, 0.3, emit=6.0),
              42)
        lamps.append(Vector((x, 0.45, 4.75)))
    return lamps


def door_point(car, theta_deg, p_local):
    """World position of a point given in door-hinge-local coords at angle theta."""
    R = Matrix.Rotation(math.radians(theta_deg), 4, "Z")
    return car["rig"].matrix_world @ (Matrix.Translation(HINGE) @ R @ Vector(p_local))


def build_car():
    paint = L.principled("car_paint", 0.5, 0.3, coat=1.0, coat_rough=0.04)
    glass = L.principled("car_glass", 0.0, 0.12, coat=0.3, spec=0.25)
    glass.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = 0.18
    pane_m = L.principled("door_glass", 0.0, 0.1, coat=0.4, spec=0.3)
    pane_m.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = 0.3
    tyre = L.principled("tyre", 0.03, 0.9)
    rim = L.principled("rim", 0.5, 0.3, metallic=0.8)
    trim = L.principled("trim", 0.05, 0.5)
    cabin = L.noisy("cabin", 0.06, 0.11, scale=30)
    seat_m = L.noisy("seat", 0.14, 0.2, scale=60)
    head_m = L.principled("headlamp", 0.85, 0.1, emit=0.0)
    tail_m = L.principled("taillamp", 0.12, 0.2, coat=1.0, emit=0.0)
    dash_m = L.principled("dashglow", 0.3, 0.5, emit=0.0)
    plate = L.principled("plate", 0.85, 0.4)
    idx = L.ID_HERO
    rig = L.empty("CarRig")
    body = L.box("body", (0, 0, 0.585), (4.3, 1.78, 0.73), paint, idx, bevel=0.14, seg=4, parent=rig)
    L.smooth(body)
    cuts = []
    # cabin tub, driver's door aperture, wheel arches
    cuts.append(L.box("cut_cabin", (-0.45, 0, 0.72), (2.1, 1.56, 0.8), None, 0))
    cuts.append(L.box("cut_door", (0.32, -0.8, 0.72), (1.26, 0.4, 0.62), None, 0))
    for sx in (1.35, -1.35):
        for sy in (0.82, -0.82):
            cuts.append(L.cyl("cut_arch", (sx, sy, 0.33), 0.41, 0.36, None, 0,
                              rot=(math.pi / 2, 0, 0), verts=24))
    for c in cuts:
        m = body.modifiers.new("cut", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
        c.hide_render = True
        c.hide_viewport = True
    # greenhouse: pillars, roof, glass
    for sy in (1, -1):
        L.capsule("a_pillar", (0.98, sy * 0.84, 0.93), (0.32, sy * 0.72, 1.47), 0.04, paint, idx + 2,
                  parent=rig)
        L.capsule("b_pillar", (-0.34, sy * 0.85, 0.93), (-0.34, sy * 0.72, 1.47), 0.045, paint, idx + 2,
                  parent=rig)
        L.capsule("c_pillar", (-1.58, sy * 0.84, 0.93), (-1.06, sy * 0.72, 1.47), 0.07, paint, idx + 2,
                  parent=rig)
    L.box("roof", (-0.37, 0, 1.49), (1.44, 1.5, 0.06), paint, idx + 2, bevel=0.03, parent=rig)
    L.mesh_obj("windscreen", [(0.98, -0.8, 0.95), (0.98, 0.8, 0.95), (0.32, 0.7, 1.47), (0.32, -0.7, 1.47)],
               [(0, 1, 2, 3)], glass, idx + 1, parent=rig)
    L.mesh_obj("backlight", [(-1.58, -0.8, 0.95), (-1.58, 0.8, 0.95), (-1.06, 0.7, 1.47),
                             (-1.06, -0.7, 1.47)], [(0, 1, 2, 3)], glass, idx + 1, parent=rig)
    for sy in (1, -1):
        L.mesh_obj("rear_side", [(-0.38, sy * 0.86, 0.97), (-1.56, sy * 0.86, 0.97),
                                 (-1.08, sy * 0.745, 1.45), (-0.38, sy * 0.745, 1.45)],
                   [(0, 1, 2, 3)], glass, idx + 1, parent=rig)
    L.mesh_obj("pass_window", [(0.94, 0.86, 0.97), (-0.29, 0.86, 0.97), (-0.29, 0.745, 1.45),
                               (0.33, 0.745, 1.45)], [(0, 1, 2, 3)], glass, idx + 1, parent=rig)
    # interior
    for sy in (-0.42, 0.42):
        L.box("cushion", (-0.12, sy, 0.4), (0.52, 0.5, 0.14), seat_m, idx + 10, bevel=0.04, parent=rig)
        L.box("backrest", (-0.44, sy, 0.76), (0.13, 0.5, 0.64), seat_m, idx + 10, bevel=0.04,
              parent=rig, rot=(0, -0.25, 0))
        L.box("headrest", (-0.56, sy, 1.16), (0.1, 0.28, 0.18), seat_m, idx + 10, bevel=0.03,
              parent=rig, rot=(0, -0.25, 0))
    L.box("rear_bench", (-1.2, 0, 0.42), (0.5, 1.4, 0.16), seat_m, idx + 10, bevel=0.04, parent=rig)
    L.box("rear_back", (-1.45, 0, 0.78), (0.14, 1.4, 0.6), seat_m, idx + 10, bevel=0.04, parent=rig,
          rot=(0, -0.3, 0))
    L.box("dash", (0.78, 0, 0.79), (0.42, 1.56, 0.34), cabin, idx + 11, bevel=0.05, parent=rig)
    L.box("dash_glow", (0.57, -0.42, 0.9), (0.02, 0.3, 0.08), dash_m, idx + 12, parent=rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.18, minor_radius=0.022, major_segments=32,
                                     minor_segments=8, location=(0.38, -0.42, 0.93),
                                     rotation=(0, -1.1, 0))
    sw = bpy.context.active_object
    sw.name = "steering_wheel"
    L.smooth(sw)
    L._finish(sw, trim, idx + 13, rig)
    L.capsule("column", (0.38, -0.42, 0.93), (0.62, -0.42, 0.81), 0.03, trim, idx + 13, parent=rig)
    # wheels
    wheels, front = [], []
    for sx in (1.35, -1.35):
        for sy in (0.8, -0.8):
            piv = L.empty("pivot", (sx, sy, 0.33), parent=rig)
            spin = L.empty("spin", parent=piv)
            L.cyl("tyre", (0, 0, 0), 0.33, 0.24, tyre, idx + 3, rot=(math.pi / 2, 0, 0), parent=spin)
            L.cyl("rim", (0, math.copysign(0.125, sy), 0), 0.2, 0.02, rim, idx + 8,
                  rot=(math.pi / 2, 0, 0), verts=7, parent=spin)
            wheels.append(spin)
            if sx > 0:
                front.append(piv)
    # lamps, bumpers, plate, mirrors
    for sy in (1, -1):
        L.box("headlamp", (2.12, sy * 0.62, 0.72), (0.08, 0.36, 0.14), head_m, idx + 5, bevel=0.03, seg=2,
              parent=rig)
        L.box("taillamp", (-2.14, sy * 0.62, 0.78), (0.06, 0.36, 0.13), tail_m, idx + 5, bevel=0.02,
              seg=2, parent=rig)
        L.box("mirror", (0.88, sy * 1.0, 1.03), (0.1, 0.2, 0.1), paint, idx + 4, bevel=0.03, seg=2,
              parent=rig)
    L.box("bumper_f", (2.14, 0, 0.44), (0.12, 1.6, 0.16), trim, idx + 7, bevel=0.04, seg=2, parent=rig)
    L.box("bumper_r", (-2.16, 0, 0.44), (0.12, 1.6, 0.16), trim, idx + 7, bevel=0.04, seg=2, parent=rig)
    L.box("plate_r", (-2.23, 0, 0.6), (0.02, 0.52, 0.12), plate, idx + 9, parent=rig)
    L.box("plate_f", (2.21, 0, 0.44), (0.02, 0.52, 0.12), plate, idx + 9, parent=rig)
    # the driver's door: hinged at its front edge, swings out (rear edge to -Y)
    hinge = L.empty("door_hinge", tuple(HINGE), parent=rig)
    door = L.box("door", (-0.64, 0.005, 0.68), (DOOR_LEN - 0.02, 0.09, 0.54), paint, idx + 6, bevel=0.03,
                 parent=hinge)
    L.smooth(door)
    L.box("door_handle", (-1.08, -0.05, 0.84), (0.18, 0.03, 0.04), trim, idx + 7, bevel=0.01, parent=hinge)
    L.box("door_card", (-0.64, 0.06, 0.7), (DOOR_LEN - 0.12, 0.02, 0.46), cabin, idx + 11, parent=hinge)
    pv = [p - HINGE for p in PANE]
    pane = L.mesh_obj("door_pane", [tuple(v) for v in pv], [(0, 1, 2, 3)], pane_m, idx + 14, parent=hinge)
    # headlight beams (off until T_LIGHTS)
    beams = []
    for sy in (1, -1):
        ld = bpy.data.lights.new("beam", "SPOT")
        ld.energy, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = 0.0, math.radians(55), 0.4, 0.05
        o = bpy.data.objects.new("beam", ld)
        bpy.context.scene.collection.objects.link(o)
        o.parent = rig
        o.location = (2.2, sy * 0.62, 0.72)
        o.rotation_euler = (0, math.radians(90 + 10), 0)       # -Z -> +X, tipped 10 deg down
        beams.append(o)
    return {"rig": rig, "front": front, "wheels": wheels, "hinge": hinge, "pane": pane,
            "head_m": head_m, "tail_m": tail_m, "dash_m": dash_m, "beams": beams}


def set_emit(mat, v):
    mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = v
    mat.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (1, 1, 1, 1)


# ----------------------------------------------------------------------------
# Choreography: car
# ----------------------------------------------------------------------------
def car_state(t):
    """x, y, yaw, pitch, roll, steer, spin (car rig, world)."""
    dt = max(0.0, t - T_GO)
    x = 0.5 * ACCEL * dt * dt
    v = ACCEL * dt
    yk = 5.5
    y = -0.6 * ease(x / yk)
    dy = -0.6 * (6 * (x / yk) * (1 - x / yk)) / yk if x < yk else 0.0
    yaw = math.atan(dy)
    pitch = 0.025 * math.exp(-((dt - 0.35) / 0.3) ** 2) if t > T_GO else 0.0       # squat under throttle
    roll = 0.0
    if t > T_SLAM:                                                                 # slam rocks the body
        k = t - T_SLAM
        roll += -0.018 * math.exp(-k * 6) * math.cos(k * 22)
    if T_LIGHTS + 0.15 < t < T_GO:                                                 # engine catches
        k = t - T_LIGHTS - 0.15
        roll += 0.008 * math.exp(-k * 5) * math.sin(k * 30)
    steer = -0.35 * math.sin(math.pi * clamp01(x / yk)) if t > T_GO else 0.0
    return x, y, yaw, pitch, roll, steer, x / 0.33 + 0 * v


def pose_car(car, t):
    x, y, yaw, pitch, roll, steer, spin = car_state(t)
    r = car["rig"]
    r.location = (x, y, 0)
    r.rotation_mode = "ZXY"
    # car-local X forward: pitch is about Y (nose up = negative Y-rotation), roll about X
    r.rotation_euler = (roll, -pitch, yaw)
    for p in car["front"]:
        p.rotation_euler = (0, 0, steer)
    for w in car["wheels"]:
        w.rotation_euler = (0, spin, 0)


def door_angle(t):
    if t < T_PULL0:
        return 0.0
    if t < T_PULL1:
        return 25.0 * ease((t - T_PULL0) / (T_PULL1 - T_PULL0))
    if t < T_CLOSE0:
        k = t - T_PULL1
        return OPEN_MAX - (OPEN_MAX - 25.0) * math.exp(-6.5 * k) * math.cos(8.5 * k)
    if t < T_SLAM:
        a0 = door_angle(T_CLOSE0 - 1e-6)
        u = (t - T_CLOSE0) / (T_SLAM - T_CLOSE0)
        return a0 * (1 - u ** 2.2)
    k = t - T_SLAM
    return 1.8 * math.exp(-k * 9) * abs(math.sin(k * 20))


# ----------------------------------------------------------------------------
# Choreography: man.  Poses are authored in car-local space (== world until
# the car moves), then carried by the car's matrix.
# ----------------------------------------------------------------------------
YAW_OUT = math.pi            # facing +Y (the door)
YAW_SEAT = math.pi / 2       # facing +X (car forward)


def mk(base, yaw, hips=(0, 0, 0), hips_rot=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0),
       head=(0, 0, 0), local=None, world=None, step=False):
    """A key pose. local: targets in the man's frame (about base, yawed);
    world: car-local absolute targets. Unspecified targets: relaxed stance."""
    base = Vector(base)
    R = Matrix.Rotation(yaw, 3, "Z")
    d = {"hand_l": (0.24, 0.0, 0.86), "hand_r": (-0.24, 0.0, 0.86),
         "elbow_l": (0.3, 0.6, 1.1), "elbow_r": (-0.3, 0.6, 1.1),
         "foot_l": (0.14, 0.06, 0.1), "foot_r": (-0.14, 0.06, 0.1),
         "knee_l": (0.14, -0.6, 0.5), "knee_r": (-0.14, -0.6, 0.5)}
    d.update(local or {})
    tg = {k: base + R @ Vector(v) for k, v in d.items()}
    for k, v in (world or {}).items():
        tg[k] = Vector(v)
    return {"base": base, "yaw": yaw, "hips": Vector(hips), "hips_rot": Vector(hips_rot),
            "spine": Vector(spine), "chest": Vector(chest), "neck": Vector(neck), "head": Vector(head),
            "tg": tg, "step": step}


def blend(a, b, u):
    out = {"yaw": a["yaw"] + (b["yaw"] - a["yaw"]) * u}
    for k in ("base", "hips", "hips_rot", "spine", "chest", "neck", "head"):
        out[k] = a[k].lerp(b[k], u)
    tg = {}
    for k in a["tg"]:
        if b["step"] and k in ("foot_l", "foot_r"):
            uu = clamp01(2 * u) if k == "foot_r" else clamp01(2 * u - 1)
            p = a["tg"][k].lerp(b["tg"][k], ease(uu))
            p.z += 0.09 * math.sin(math.pi * uu)
            tg[k] = p
        else:
            tg[k] = a["tg"][k].lerp(b["tg"][k], u)
    out["tg"] = tg
    return out


SEAT = Vector((-0.14, -0.42, 0.0))


def seated(head_twist=0.0, hands=None):
    hands = hands or {}
    w = {"hand_l": (0.37, -0.27, 0.97), "hand_r": (0.37, -0.57, 0.97),
         "elbow_l": (0.05, 0.05, 0.55), "elbow_r": (0.05, -0.95, 0.55),
         "foot_l": (0.6, -0.3, 0.37), "foot_r": (0.6, -0.55, 0.37),
         "knee_l": (1.5, -0.25, 1.3), "knee_r": (1.5, -0.6, 1.3)}
    w.update(hands)
    return mk(SEAT, YAW_SEAT, hips=(0, 0.02, -0.41), spine=(-0.2, 0, 0), chest=(0.06, 0, 0),
              neck=(0.08, head_twist * 0.4, 0), head=(0.1, head_twist, 0), world=w)


def key_poses(S0):
    S0 = Vector(S0)
    S1 = Vector((-0.58, -1.3, 0.0))
    K = []
    idle = mk(S0, YAW_OUT, spine=(0.04, 0, 0), local={"foot_l": (0.17, 0.05, 0.1), "foot_r": (-0.15, 0.1, 0.1)})
    look_l = mk(S0, YAW_OUT, spine=(0.04, 0.1, 0), neck=(0, 0.3, 0), head=(0.05, 0.6, 0),
                local={"foot_l": (0.17, 0.05, 0.1), "foot_r": (-0.15, 0.1, 0.1)})
    look_r = mk(S0, YAW_OUT, spine=(0.04, -0.12, 0), neck=(0, -0.35, 0), head=(0.0, -0.65, 0),
                local={"foot_l": (0.17, 0.05, 0.1), "foot_r": (-0.15, 0.1, 0.1)})
    stance = {"foot_l": (0.19, -0.06, 0.1), "foot_r": (-0.19, 0.13, 0.1)}
    wind = mk(S0, YAW_OUT, hips=(0, 0.04, -0.04), spine=(0.05, -0.3, 0), chest=(0.0, -0.35, 0),
              neck=(0, 0.25, 0), head=(0.05, 0.35, 0), step=True,
              local=dict(stance, hand_r=(-0.12, -0.14, 1.34), elbow_r=(-1.0, 0.35, 1.5),
                         hand_l=(0.25, -0.2, 1.05), elbow_l=(0.6, 0.4, 0.9)))
    strike = mk(S0, YAW_OUT, hips=(0, -0.06, -0.05), spine=(0.12, 0.28, 0), chest=(0.1, 0.38, 0),
                neck=(0, -0.25, 0), head=(0.1, -0.3, 0),
                local=dict(stance, hand_r=(0.08, -0.22, 1.3), elbow_r=(-0.35, -1.3, 1.35),
                           hand_l=(0.3, 0.05, 1.0), elbow_l=(0.6, 0.5, 1.1)))
    recoil = mk(S0, YAW_OUT, hips=(0, 0.0, -0.04), spine=(0.08, 0.05, 0), chest=(0.05, 0.05, 0),
                neck=(0.1, 0, 0), head=(0.15, 0, 0),
                local=dict(stance, hand_r=(-0.2, -0.12, 1.12), elbow_r=(-0.8, 0.2, 0.9),
                           hand_l=(0.24, 0.0, 0.9)))
    reach = mk(S0, YAW_OUT, hips=(0, -0.08, -0.06), spine=(0.32, 0, 0), chest=(0.15, 0, 0),
               neck=(0.1, 0, 0), head=(0.25, 0, 0), local=dict(stance, elbow_r=(-0.9, 0.0, 1.5),
                                                               elbow_l=(0.8, 0.2, 1.2)),
               world={"hand_r": (0.52, -0.56, 0.98), "hand_l": (0.1, -0.93, 1.0)})
    unlock = mk(S0, YAW_OUT, hips=(0, -0.08, -0.06), spine=(0.32, 0, 0), chest=(0.15, 0, 0),
                neck=(0.1, 0, 0), head=(0.25, 0, 0), local=dict(stance, elbow_r=(-0.9, 0.0, 1.5),
                                                                elbow_l=(0.8, 0.2, 1.2)),
                world={"hand_r": (0.56, -0.6, 0.93), "hand_l": (0.1, -0.93, 1.0)})
    handle0 = (-0.97, -0.92, 0.84)         # outside handle, door shut (car-local)
    back = mk(S1, YAW_OUT, hips=(0, -0.03, -0.04), spine=(0.2, -0.1, 0), chest=(0.05, -0.1, 0),
              neck=(0, 0, 0), head=(0.1, -0.2, 0), step=True,
              local={"elbow_r": (-0.8, 0.3, 0.8), "foot_l": (0.16, 0.0, 0.1), "foot_r": (-0.16, 0.12, 0.1)},
              world={"hand_r": handle0})
    pulled = mk(S1 + Vector((-0.05, -0.12, 0)), YAW_OUT, hips=(0, 0.05, -0.05), spine=(0.1, -0.2, 0),
                chest=(0.0, -0.15, 0), head=(0.1, -0.3, 0), step=True,
                local={"elbow_r": (-0.8, 0.3, 0.8), "foot_l": (0.16, 0.05, 0.1), "foot_r": (-0.16, 0.2, 0.1)})
    swing = mk(S1 + Vector((-0.05, -0.12, 0)), YAW_OUT, spine=(0.05, -0.1, 0), head=(0.05, -0.3, 0),
               local={"foot_l": (0.16, 0.05, 0.1), "foot_r": (-0.16, 0.2, 0.1)})
    g1 = mk(Vector((-0.12, -1.28, 0)), 0.78 * math.pi, hips=(0, -0.04, -0.12), spine=(0.35, 0, 0),
            chest=(0.15, 0, 0), head=(0.2, 0, 0), step=True,
            world={"hand_r": (0.35, -0.86, 1.42), "hand_l": (-0.32, -0.88, 1.3),
                   "elbow_r": (0.6, -1.6, 1.4), "elbow_l": (-0.6, -1.6, 1.2),
                   "foot_r": (0.15, -0.7, 0.36), "foot_l": (-0.15, -1.32, 0.1),
                   "knee_r": (0.9, -1.6, 1.0), "knee_l": (0.3, -2.4, 0.6)})
    g2 = mk(Vector((-0.12, -0.78, 0)), 0.6 * math.pi, hips=(0, -0.02, -0.38), spine=(0.4, 0, 0),
            chest=(0.15, 0, 0), head=(0.3, 0, 0),
            world={"hand_r": (0.35, -0.86, 1.42), "hand_l": (0.3, -0.3, 0.95),
                   "elbow_r": (0.6, -1.6, 1.4), "elbow_l": (0.2, 0.3, 0.8),
                   "foot_r": (0.5, -0.55, 0.36), "foot_l": (0.05, -1.2, 0.2),
                   "knee_r": (1.5, -0.6, 1.3), "knee_l": (0.8, -1.6, 1.0)})
    sit = seated(hands={"hand_r": (0.5, -1.05, 0.9), "elbow_r": (0.1, -1.2, 0.5)})
    reach_door = seated(hands={"hand_r": (0.55, -1.25, 0.85), "elbow_r": (0.1, -1.4, 0.6)})
    reach_door["spine"] = Vector((-0.1, 0, -0.15))
    drive = seated()
    look_back = seated(head_twist=-0.7)
    K = [(0.0, idle), (0.25, idle), (0.55, look_l), (0.8, look_l), (1.0, look_r), (1.12, look_r),
         (1.36, wind), (T_HIT, strike), (T_HIT + 0.1, strike), (1.85, recoil), (T_REACH, reach),
         (2.3, unlock), (2.45, reach), (2.8, back), (T_PULL0, back), (T_PULL1, pulled),
         (3.55, swing), (3.85, g1), (4.3, g2), (4.55, sit), (T_CLOSE0, reach_door), (T_SLAM, reach_door),
         (5.35, drive), (5.6, look_back), (T_GO - 0.05, look_back), (T_GO + 0.35, drive), (99.0, drive)]
    return K


def man_state(K, t, car):
    for i in range(len(K) - 1):
        t0, a = K[i]
        t1, b = K[i + 1]
        if t0 <= t < t1:
            st = blend(a, b, ease((t - t0) / (t1 - t0)))
            break
    else:
        st = K[-1][1]
        st = blend(st, st, 0.0)
    th = door_angle(t)
    # the right hand rides the door handle while he pulls it open
    if T_PULL0 - 0.12 <= t < T_PULL1 + 0.05:
        st["tg"]["hand_r"] = door_point(car, th, (-1.08 - 0.0, -0.07, 0.84)) - Vector((0, 0, 0))
        st["tg"]["hand_r"] = car["rig"].matrix_world.inverted() @ st["tg"]["hand_r"]
    # and the door's inside while he hauls it shut
    if T_CLOSE0 - 0.1 <= t < T_SLAM + 0.08:
        p = door_point(car, th, (-0.55, 0.1, 0.86))
        st["tg"]["hand_r"] = car["rig"].matrix_world.inverted() @ p
    return st


def apply_man(man, st, car):
    M = car["rig"].matrix_world
    yaw_c = car["rig"].rotation_euler.z
    man.base = M @ st["base"]
    man.yaw = st["yaw"] + yaw_c
    tg = {k: M @ v for k, v in st["tg"].items()}
    man.pose(hips=tuple(st["hips"]), hips_rot=tuple(st["hips_rot"]), spine=tuple(st["spine"]),
             chest=tuple(st["chest"]), neck=tuple(st["neck"]), head=tuple(st["head"]), **tg)


# ----------------------------------------------------------------------------
# Glass: tempered pane bursts into crumbs
# ----------------------------------------------------------------------------
class Crumbs:
    def __init__(self, impact, n=750, seed=11):
        rng = np.random.default_rng(seed)
        a, b, c, d = [np.array(p) for p in PANE]
        # uniform samples over the quad (two triangles weighted by area)
        def tri(p, q, r, m):
            u, v = rng.random(m), rng.random(m)
            f = u + v > 1
            u[f], v[f] = 1 - u[f], 1 - v[f]
            return p + np.outer(u, q - p) + np.outer(v, r - p)
        a1 = np.linalg.norm(np.cross(b - a, c - a)) / 2
        a2 = np.linalg.norm(np.cross(c - a, d - a)) / 2
        n1 = int(n * a1 / (a1 + a2))
        P = np.vstack([tri(a, b, c, n1), tri(a, c, d, n - n1)])
        imp = np.array(impact)
        dist = np.linalg.norm(P - imp, axis=1)
        f = np.exp(-dist / 0.22)
        inward = rng.random(n) < 0.72
        radial = P - imp
        radial[:, 1] = 0
        radial /= np.maximum(np.linalg.norm(radial, axis=1, keepdims=True), 1e-3)
        V = np.zeros((n, 3))
        V += radial * (0.3 + 1.6 * f)[:, None] * rng.uniform(0.4, 1.0, n)[:, None]
        V[:, 1] += np.where(inward, rng.uniform(0.6, 1.4, n) + 3.2 * f, -(rng.uniform(0.1, 0.6, n) + 1.4 * f))
        V[:, 2] += rng.uniform(-0.2, 0.6, n) + 1.0 * f
        self.P0, self.V, self.inward = P, V, inward
        self.size = rng.uniform(0.014, 0.032, n) * np.where(dist < 0.15, 1.3, 1.0)
        self.axis = rng.normal(size=(n, 3))
        self.axis /= np.linalg.norm(self.axis, axis=1, keepdims=True)
        self.w = rng.uniform(8, 25, n)
        self.phase = rng.uniform(0, 6.3, n)
        self.floor = np.where(inward, 0.44, 0.012)
        self.jit = rng.uniform(0.7, 1.3, (n, 8, 3))
        mat = L.principled("crumb", 0.85, 0.08, coat=1.0, spec=1.0, emit=0.5)
        self.objs = []
        for name, sel in (("crumbs_in", inward), ("crumbs_out", ~inward)):
            ids = np.nonzero(sel)[0]
            verts, faces = [], []
            for k, _ in enumerate(ids):
                o = 8 * k
                verts += [(0, 0, 0)] * 8
                faces += [(o, o + 1, o + 3, o + 2), (o + 4, o + 6, o + 7, o + 5), (o, o + 4, o + 5, o + 1),
                          (o + 2, o + 3, o + 7, o + 6), (o, o + 2, o + 6, o + 4), (o + 1, o + 5, o + 7, o + 3)]
            ob = L.mesh_obj(name, verts, faces, mat, 98)
            ob.hide_render = True
            self.objs.append((ob, ids))
        self.corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * 0.5

    def update(self, t):
        dt = t - T_HIT
        for ob, ids in self.objs:
            ob.hide_render = dt < 0 or (ob.name.startswith("crumbs_in") and t > T_SLAM)
        if dt < 0:
            return
        g = np.array([0, 0, -9.8])
        P = self.P0 + self.V * dt + 0.5 * g * dt * dt
        # when a crumb reaches its floor, it stops there (with a little skid)
        vz, z0, fl = self.V[:, 2], self.P0[:, 2], self.floor
        disc = vz * vz + 2 * 9.8 * (z0 - fl)
        t_land = (vz + np.sqrt(np.maximum(disc, 0))) / 9.8
        landed = dt > t_land
        tl = np.minimum(dt, t_land)
        Pl = self.P0 + self.V * tl[:, None] + 0.5 * g * tl[:, None] ** 2
        skid = np.minimum(dt - t_land, 0.15)[:, None] * self.V * np.array([0.25, 0.25, 0])
        P = np.where(landed[:, None], Pl + np.where(landed[:, None], skid, 0), P)
        P[:, 2] = np.maximum(P[:, 2], self.floor)
        ang = np.where(landed, self.w * t_land, self.w * dt) + self.phase
        for ob, ids in self.objs:
            n = len(ids)
            ax = self.axis[ids]
            c, s = np.cos(ang[ids]), np.sin(ang[ids])
            K = np.zeros((n, 3, 3))
            K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -ax[:, 2], ax[:, 1], -ax[:, 0]
            K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = ax[:, 2], -ax[:, 1], ax[:, 0]
            R = np.eye(3)[None] + s[:, None, None] * K + (1 - c)[:, None, None] * (K @ K)
            loc = self.corners[None] * self.jit[ids] * self.size[ids][:, None, None]
            if True:
                flat = landed[ids]
                loc[flat] *= np.array([1.0, 1.0, 0.5])
            pts = np.einsum("nij,nkj->nki", R, loc) + P[ids][:, None, :]
            ob.data.vertices.foreach_set("co", pts.reshape(-1).astype(np.float32))
            ob.data.update()


# ----------------------------------------------------------------------------
def build_man():
    hood = L.noisy("hoodie", 0.08, 0.14, scale=60, rough=0.9)
    jeans = L.noisy("jeans", 0.26, 0.34, scale=90, rough=0.85)
    man = H.Human(outfit={"mats": {"top": hood, "bottom": jeans,
                                   "shoes": L.principled("trainers", 0.8, 0.5),
                                   "hair": L.noisy("hair", 0.03, 0.08, scale=300, rough=0.6)},
                          "sleeve": 0.97, "belt": 0.565, "collar": 0.83},
                  level=1, skin=0.55)
    man.place((0.4, -1.22, 0.0), YAW_OUT)
    return man


def calibrate(man, car):
    """Slide his stance so the elbow lands on the pane at T_HIT."""
    S0 = Vector((0.4, -1.22, 0.0))
    for _ in range(3):
        K = key_poses(S0)
        apply_man(man, man_state(K, T_HIT, car), car)
        e = man.joint("forearm_r")
        y_pane = -0.86 + (e.z - 0.97) * (0.115 / 0.48)
        S0.y += (y_pane + 0.03) - e.y
    K = key_poses(S0)
    apply_man(man, man_state(K, T_HIT, car), car)
    e = man.joint("forearm_r")
    print("calibrated stance", tuple(round(v, 3) for v in S0), "elbow", tuple(round(v, 3) for v in e))
    return K, e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default=f"1-{NF}")
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    if "," in a.frames or "-" not in a.frames:
        frames = [int(v) for v in a.frames.split(",")]
    else:
        f0, f1 = (int(v) for v in a.frames.split("-"))
        frames = range(f0, f1 + 1)
    L.reset(7)
    cam = L.setup_render(fps=FPS, samples=a.samples, world=0.015, lens=46, clip=(0.05, 200))
    bpy.context.view_layer.pass_alpha_threshold = 0.5
    lamps = build_street()
    car = build_car()
    parked = L.build_car(paint_value=0.25, idx=60)
    L.pose_car(parked, -6.4, 0.1, yaw=-math.pi / 2)
    man = build_man()
    pose_car(car, 0.0)
    bpy.context.view_layer.update()
    K, impact = calibrate(man, car)
    crumbs = Crumbs(impact)
    # lamps: hard downward pools
    for k, p in enumerate(lamps):
        ld = bpy.data.lights.new("streetlamp", "SPOT")
        ld.energy = 2200.0 if k == 0 else 1600.0
        ld.spot_size, ld.spot_blend, ld.shadow_soft_size = math.radians(95), 0.55, 0.08
        o = bpy.data.objects.new("streetlamp", ld)
        bpy.context.scene.collection.objects.link(o)
        o.location = p
        L.look_at(o, (p.x + 0.9, -0.8, 0.0))
    L.area_light((4.0, 3.0, 1.6), (4.0, 0.0, 1.0), 3.0, 30.0)          # shop-window spill
    flash = L.point_light(impact + Vector((0, -0.05, 0)), 0.0, radius=0.05)
    rng = random.Random(5)
    jolt = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) for _ in range(64)]
    cam0 = Vector((4.5, -3.3, 1.55))
    tgt0 = Vector((0.2, -0.95, 1.02))
    tgt1 = Vector((0.05, -0.95, 0.95))

    def pose(f):
        t = (f - 1) / FPS
        pose_car(car, t)
        car["hinge"].rotation_euler = (0, 0, math.radians(door_angle(t)))
        car["pane"].hide_render = t >= T_HIT
        bpy.context.view_layer.update()
        apply_man(man, man_state(K, t, car), car)
        crumbs.update(t)
        flash.data.energy = 900.0 * math.exp(-(t - T_HIT) / 0.06) if t >= T_HIT else 0.0
        on = t >= T_LIGHTS
        flick = 1.0 if t > T_LIGHTS + 0.17 else (0.35 if on else 0.0)
        set_emit(car["head_m"], 8.0 * flick)
        set_emit(car["tail_m"], 3.0 * flick)
        set_emit(car["dash_m"], 1.5 * flick)
        for b in car["beams"]:
            b.data.energy = 700.0 * flick
        # camera: slow handheld drift; jolts on the smash and the slam; whip pan after the car
        drift = Vector((0.04 * math.sin(t * 0.9), 0.03 * math.sin(t * 0.7 + 1), 0.02 * math.sin(t * 1.3)))
        c = cam0 + drift + Vector((-0.25, 0.1, 0)) * ease(t / 4.0)
        for t0, amp in ((T_HIT, 0.035), (T_SLAM, 0.03)):
            if t >= t0:
                k = t - t0
                c = c + jolt[int(k * 24 + t0 * 7) % 64] * amp * math.exp(-k * 8)
        tg = tgt0.lerp(tgt1, ease((t - 3.2) / 1.2))
        if t > T_GO:
            cp = Vector(car["rig"].location) + Vector((0.5, 0, 0.75))
            tg = tg.lerp(cp, ease((t - T_GO) / 0.45))
        cam.location = c
        L.look_at(cam, tg)
    L.render_loop(os.path.join(a.out, "street"), frames, pose,
                  tone={"exposure": 1.2, "black": 0.02, "white": 0.75, "gamma": 1.0})


if __name__ == "__main__":
    main()
