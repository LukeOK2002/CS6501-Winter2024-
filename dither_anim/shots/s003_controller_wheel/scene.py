"""
SHOT 003 — Controller to Wheel
Brief:   POV: a man's hands on a gamepad, steering a car in a video game that
         drives on the RIGHT side of the road. Push into the TV, dissolve to
         first person in a real (right-hand-drive, Irish) car on a country road,
         where the same hands pull the wheel and drift the car over to the
         right side of the road.
Format:  360x480 native -> 1080x1440, 12 fps, no titles.
Segments:
   game   42 f  PNG insert 384x216: chase cam, car on the right, simple HUD
   couch  42 f  POV: hands + gamepad, TV with the game; push into the screen
   drive  60 f  FPV in the car: hands at 10 and 2 pull right; car crosses over
Edit:    couch 1-42 | dissolve 6 | drive 1-60   (96 f = 8 s)

    python3 scene.py --seg game|couch|drive --out <exr_root> [--frames a-b]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import lib3d as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

FPS = 12
N = {"game": 42, "couch": 42, "drive": 60}


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def smooth5(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


class Limb:
    """A capsule re-posed every frame between two world points."""

    def __init__(self, name, r, mat, idx, r1=None):
        self.o = L.capsule(name, (0, 0, 0), (0, 0, 1.0), r, mat, idx, r1=r1)

    def set(self, p0, p1):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        q = d.normalized().to_track_quat("Z", "Y")
        self.o.matrix_world = (Matrix.Translation(p0) @ q.to_matrix().to_4x4()
                               @ Matrix.Diagonal((1, 1, d.length, 1)))


def roadside(y0, y1, road_w, seed_trees=True):
    """Irish country road dressing: hedgerows, trees, telephone poles, hills."""
    leaf = L.noisy("leaf", 0.07, 0.22, scale=3, detail=8, rough=0.95)
    hedge_m = L.noisy("hedge", 0.1, 0.22, scale=6, detail=8, rough=0.95)
    wood = L.noisy("pole", 0.2, 0.28, scale=10)
    for sx in (-1, 1):
        L.hedge(sx * (road_w / 2 + 1.2), sx * (road_w / 2 + 2.4), y0, y1,
                1.7 + 0.3 * (sx > 0), hedge_m)
        y = y0 + L.rng.uniform(0, 20)
        while y < y1:
            L.tree(sx * (road_w / 2 + L.rng.uniform(3.0, 7.0)), y, L.rng.uniform(2.2, 3.4),
                   L.ID_ORGANIC + int(L.rng.uniform(0, 18)), leaf)
            y += L.rng.uniform(14, 30)
    y = y0 + 8
    while y < y1:
        L.cyl("tpole", (-(road_w / 2 + 0.8), y, 3.8), 0.1, 7.6, wood, L.ID_PROP + 3, verts=10)
        L.box("xarm", (-(road_w / 2 + 0.8), y, 7.2), (1.0, 0.08, 0.08), wood, L.ID_PROP + 3)
        y += 45
    hill = L.noisy("hill", 0.2, 0.32, scale=1.5, macro=(0.8, 1.1))
    for k in range(7):
        o = L.sphere("hill", (L.rng.uniform(-260, 260), y1 + L.rng.uniform(80, 260), -25),
                     L.rng.uniform(55, 95), hill, 5, scale=(1.8, 1.0, 0.55), subdiv=4)
        L.displace(o, scale=12, strength=6)


def drive_path(t, x0, x1, t0, dur, speed):
    x = x0 + (x1 - x0) * smooth5((t - t0) / dur)
    dt = 1e-3

    def xf(tt):
        return x0 + (x1 - x0) * smooth5((tt - t0) / dur)
    dx = (xf(t + dt) - xf(t - dt)) / (2 * dt)
    yaw = -math.atan2(dx, speed)
    y_a = -math.atan2((xf(t + 2 * dt) - xf(t)) / (2 * dt), speed)
    y_b = -math.atan2((xf(t) - xf(t - 2 * dt)) / (2 * dt), speed)
    steer = math.atan(2.7 * (y_a - y_b) / (2 * dt) / speed)
    return x, speed * t, yaw, steer


# ----------------------------------------------------------------------------
def seg_game(out, frames):
    """The 'video game': chase camera, car keeps RIGHT. Plain look + HUD."""
    L.reset(31)
    cam = L.setup_render(res=(384, 216), fps=FPS, samples=24, world=0.9, lens=28)
    L.png_output("BW")
    road = L.straight_road(-30, 420, lane_w=3.6)
    roadside(-30, 420, road["width"])
    car = L.build_car(paint_value=0.75)
    L.sun((0.4, 0.5, -0.65), energy=3.5)
    speed = 24.0

    def pose(f):
        t = (f - 1) / FPS
        x = 1.8 + 0.35 * math.sin(t * 1.6)          # player weaving a bit, right lane
        dx = 0.35 * 1.6 * math.cos(t * 1.6)
        yaw = -math.atan2(dx, speed)
        y = speed * t
        L.pose_car(car, x, y, yaw=yaw, steer=yaw * 1.5, spin=y / 0.33)
        cx = 0.6 * x + 0.4 * 1.8
        cam.location = (cx, y - 8.5, 3.0)
        L.look_at(cam, (cx, y + 6, 1.0))
    L.render_loop(os.path.join(out, "game"), frames, pose)
    hud(os.path.join(out, "game"), frames)


def hud(d, frames):
    """Generic arcade HUD drawn onto the insert frames: speedo + minimap."""
    from PIL import Image, ImageDraw
    for f in frames:
        p = os.path.join(d, f"f_{f:04d}.png")
        im = Image.open(p).convert("L")
        dr = ImageDraw.Draw(im)
        w, h = im.size
        cx, cy, r = w - 34, h - 32, 24
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=20, outline=240, width=2)
        for k in range(9):
            a = math.radians(150 + k * 30)
            dr.line([cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a),
                     cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a)], fill=240, width=1)
        a = math.radians(150 + 175 + 8 * math.sin(f * 0.7))
        dr.line([cx, cy, cx + (r - 5) * math.cos(a), cy + (r - 5) * math.sin(a)], fill=255, width=2)
        mx, my, mw = 10, 10, 54
        dr.rectangle([mx, my, mx + mw, my + mw], fill=30, outline=230, width=2)
        dr.line([mx + mw / 2, my + 4, mx + mw / 2, my + mw - 4], fill=150, width=6)
        dr.polygon([(mx + mw / 2 + 2, my + mw / 2 - 5), (mx + mw / 2 - 2, my + mw / 2 + 4),
                    (mx + mw / 2 + 6, my + mw / 2 + 4)], fill=255)
        im.save(p)


# ----------------------------------------------------------------------------
def build_gamepad(mat_body, mat_detail):
    pad = L.empty("pad")
    L.box("pad_body", (0, 0, 0), (0.15, 0.065, 0.03), mat_body, 110, bevel=0.014, seg=4, parent=pad)
    for sx in (-1, 1):
        L.capsule("grip", (sx * 0.05, -0.005, -0.004), (sx * 0.068, -0.075, -0.022), 0.024,
                  mat_body, 110, parent=pad, r1=0.02)
        L.cyl("stick_base", (sx * 0.032, -0.016, 0.017), 0.013, 0.006, mat_detail, 111, parent=pad)
        L.cyl("stick", (sx * 0.032, -0.016, 0.024), 0.009, 0.01, mat_body, 112, parent=pad)
        L.box("trigger", (sx * 0.05, 0.03, 0.006), (0.035, 0.015, 0.018), mat_body, 113,
              bevel=0.005, parent=pad)
    for k, (bx, by) in enumerate(((0.052, 0.008), (0.064, -0.004), (0.04, -0.004), (0.052, -0.016))):
        L.cyl("btn", (bx, by + 0.006, 0.016), 0.0055, 0.005, mat_detail, 114, parent=pad)
    L.box("dpad_h", (-0.052, 0.002, 0.016), (0.022, 0.007, 0.004), mat_detail, 114, parent=pad)
    L.box("dpad_v", (-0.052, 0.002, 0.016), (0.007, 0.022, 0.004), mat_detail, 114, parent=pad)
    return pad


def seg_couch(out, frames):
    L.reset(32)
    cam = L.setup_render(fps=FPS, samples=48, world=0.004, lens=24)
    skin = L.principled("skin", 0.55, 0.55)
    sleeve = L.noisy("sleeve", 0.07, 0.11, scale=50)
    floor = L.brick("planks", 0.2, 0.15, 0.06, brick_w=2.2, row_h=0.16, mortar_size=0.01)
    wall = L.noisy("wall", 0.16, 0.24, scale=30)
    wood = L.noisy("wood", 0.1, 0.16, scale=12)
    black = L.principled("tv", 0.04, 0.3, coat=0.6)
    L.box("floor", (0, 1, -0.05), (8, 8, 0.1), floor, L.ID_GROUND)
    L.box("wall", (0, 3.3, 1.5), (8, 0.1, 3), wall, 2)
    L.box("cabinet", (0, 3.0, 0.25), (1.8, 0.45, 0.5), wood, 6, bevel=0.02)
    # flat TV 16:9, screen shows the game sequence
    L.box("tv", (0, 3.0, 0.98), (1.3, 0.06, 0.76), black, 41, bevel=0.01)
    L.box("tv_stand", (0, 3.0, 0.55), (0.3, 0.2, 0.1), black, 41)
    seq = os.path.join(out, "game", "f_0001.png")
    scr_mat, _ = L.image_mat("screen", seq, emit=1.4, sequence_len=N["game"])
    sw, sh = 1.24, 0.6975
    scr = L.mesh_obj("screen", [(-sw / 2, 2.965, 0.98 - sh / 2), (sw / 2, 2.965, 0.98 - sh / 2),
                                (sw / 2, 2.965, 0.98 + sh / 2), (-sw / 2, 2.965, 0.98 + sh / 2)],
                     [(0, 1, 2, 3)], scr_mat, 46)
    uv = scr.data.uv_layers.new(name="UV")
    for li, c in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = c
    glow = L.area_light((0, 2.9, 0.98), (0, -2, 0.98), sw, 70.0, size_y=sh)
    glow.visible_camera = False
    L.area_light((2.5, 0.5, 2.6), (0, 1.5, 0.4), 1.0, 1.2)
    # couch arm hints at the frame edges + knees
    fabric = L.noisy("couch", 0.16, 0.24, scale=60)
    L.box("couch_arm", (-0.62, 0.15, 0.55), (0.22, 0.9, 0.22), fabric, 12, bevel=0.06)
    jeans = L.noisy("jeans", 0.22, 0.3, scale=90)
    for sx in (-1, 1):
        L.capsule("thigh", (sx * 0.14, -0.05, 0.5), (sx * 0.16, 0.42, 0.52), 0.085, jeans, 120)
    pad = build_gamepad(L.principled("pad", 0.1, 0.35, coat=0.4), L.principled("pd", 0.4, 0.3))
    # hands: palms under the grips, thumbs on the sticks
    hands = []
    for sx in (-1, 1):
        palm = L.sphere("palm", (sx * 0.07, -0.05, -0.02), 0.042, skin, 115,
                        scale=(0.8, 1.25, 0.6), parent=pad)
        L.capsule("thumb1", (sx * 0.075, -0.045, 0.0), (sx * 0.05, -0.028, 0.02), 0.012, skin, 116,
                  parent=pad)
        L.capsule("thumb2", (sx * 0.05, -0.028, 0.02), (sx * 0.034, -0.018, 0.033), 0.011, skin, 116,
                  parent=pad)
        L.capsule("index", (sx * 0.082, -0.03, 0.0), (sx * 0.06, 0.03, 0.014), 0.011, skin, 117,
                  parent=pad)
        for k in range(3):
            L.capsule("finger", (sx * 0.085, -0.04 - k * 0.016, -0.01),
                      (sx * 0.06, -0.035 - k * 0.016, -0.04), 0.011, skin, 117, parent=pad)
        hands.append((sx, Limb("forearm", 0.038, sleeve, 118, r1=0.032)))
    eye0 = Vector((0, 0, 1.06))

    def pose(f):
        t = (f - 1) / FPS
        tilt = 0.12 * math.cos(t * 1.6)            # steering by leaning the pad
        push = ease((t - 2.2) / 1.3)
        pad.location = (0.0, 0.33, 0.8 - 0.3 * push)
        pad.rotation_euler = (-0.55, tilt, 0)
        bpy_update()
        for sx, limb in hands:
            wrist = pad.matrix_world @ Vector((sx * 0.085, -0.09, -0.035))
            elbow = Vector((sx * 0.25, 0.04, 0.6 - 0.2 * push))
            limb.set(elbow, wrist)
        cam.data.lens = 24 + 48 * push ** 1.4
        cam.location = eye0 + Vector((0.01 * math.sin(t * 2.1), 0.9 * push, -0.1 * push))
        aim = Vector((0, 2.4, 0.55)).lerp(Vector((0, 3.0, 0.98)), push)
        L.look_at(cam, aim, roll=0.015 * math.sin(t * 1.3))
    L.render_loop(os.path.join(out, "couch"), frames, pose,
                  tone={"exposure": 1.1, "black": 0.02, "white": 0.75, "gamma": 1.0})


def bpy_update():
    L.bpy.context.view_layer.update()


# ----------------------------------------------------------------------------
def build_interior(car):
    dash = L.noisy("dash", 0.05, 0.09, scale=40, rough=0.7)
    trim = L.principled("trim", 0.1, 0.6)
    head = L.noisy("headliner", 0.3, 0.36, scale=60)
    paint = L.principled("paint", 0.72, 0.3, coat=1.0, coat_rough=0.05)
    gauge = L.principled("gauge", 0.5, 0.3, emit=0.4)
    r = car
    L.box("dash", (0, 0.8, 0.8), (1.56, 0.5, 0.24), dash, 120, bevel=0.06, parent=r)
    L.box("dash_top", (0, 0.88, 0.93), (1.5, 0.3, 0.04), dash, 120, bevel=0.02, parent=r)
    L.box("binnacle", (0.37, 0.62, 0.96), (0.4, 0.16, 0.07), dash, 121, bevel=0.03, parent=r)
    for dx in (-0.08, 0.08):
        L.cyl("dial", (0.37 + dx, 0.56, 0.9), 0.055, 0.01, gauge, 122,
              rot=(math.radians(70), 0, 0), parent=r)
    L.box("bonnet", (0, 1.6, 0.9), (1.7, 1.5, 0.06), paint, 123, bevel=0.05, parent=r,
          rot=(math.radians(-4), 0, 0))
    for sx in (-1, 1):
        L.capsule("a_pillar", (sx * 0.72, 0.92, 0.98), (sx * 0.63, 0.12, 1.39), 0.045, trim, 124,
                  parent=r)
        L.box("sill", (sx * 0.8, -0.1, 0.96), (0.1, 1.9, 0.08), trim, 125, bevel=0.02, parent=r)
        L.box("door", (sx * 0.83, -0.1, 0.62), (0.06, 1.9, 0.6), dash, 126, parent=r)
        L.box("b_pillar", (sx * 0.78, -0.75, 1.2), (0.1, 0.12, 0.5), trim, 124, parent=r)
    L.box("roof", (0, -0.5, 1.42), (1.5, 1.4, 0.05), head, 127, parent=r)
    L.box("header", (0, 0.15, 1.39), (1.4, 0.12, 0.05), trim, 124, bevel=0.02, parent=r)
    L.box("mirror", (0, 0.22, 1.27), (0.24, 0.035, 0.07), trim, 128, bevel=0.015, parent=r)
    L.cyl("mirror_stem", (0, 0.2, 1.33), 0.008, 0.08, trim, 128, parent=r)
    L.box("wiper", (0.2, 0.93, 0.97), (0.55, 0.02, 0.015), trim, 129, parent=r,
          rot=(0, 0, math.radians(8)))


def build_wheel(parent, center, eye, skin, mat):
    """Steering wheel rig whose local Z points at the driver. Returns rig."""
    rig = L.empty("wheel", center, parent=parent)
    axis = (Vector(eye) - Vector(center)).normalized()
    up = Vector((0, 0, 1))
    y = (up - axis * up.dot(axis)).normalized()
    x = y.cross(axis)
    rig.rotation_euler = Matrix((x, y, axis)).transposed().to_euler()
    spin = L.empty("wheel_spin", parent=rig)
    L.bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.018,
                                       major_segments=64, minor_segments=12)
    t = L.bpy.context.active_object
    L.smooth(t)
    t.data.materials.append(mat)
    t.pass_index = 130
    t.parent = spin
    L.cyl("hub", (0, 0, 0.0), 0.055, 0.05, mat, 131, parent=spin)
    for a in (180, 0, 270):
        th = math.radians(a)
        L.capsule("spoke", (0.04 * math.cos(th), 0.04 * math.sin(th), 0),
                  (0.175 * math.cos(th), 0.175 * math.sin(th), 0), 0.014, mat, 131, parent=spin)
    # hands at ten-to-two, gripping the rim (fingers wrap over the top edge)
    for th_deg, side in ((150, -1), (30, 1)):
        th = math.radians(th_deg)
        rad = Vector((math.cos(th), math.sin(th), 0))
        tan = Vector((-math.sin(th), math.cos(th), 0))
        z = Vector((0, 0, 1))
        p = rad * 0.19
        M = Matrix((tan, rad, z)).transposed().to_4x4()
        palm = L.sphere("palm", p + z * 0.04 + rad * 0.02, 0.05, skin, 132,
                        scale=(1.05, 1.2, 0.6), parent=spin)
        palm.rotation_euler = M.to_euler()
        for k in range(4):
            off = tan * (-0.036 + 0.024 * k)
            k0 = p + z * 0.03 + rad * 0.045 + off
            k1 = p + rad * 0.04 - z * 0.006 + off
            k2 = p + rad * 0.01 - z * 0.028 + off
            L.capsule("finger_a", k0, k1, 0.0135, skin, 133, parent=spin)
            L.capsule("finger_b", k1, k2, 0.0125, skin, 133, parent=spin)
        L.capsule("thumb", p + z * 0.03 - rad * 0.022 - tan * 0.02 * side,
                  p + z * 0.024 - rad * 0.014 + tan * 0.045 * side, 0.012, skin, 134, parent=spin)
    return rig, spin


def seg_drive(out, frames):
    L.reset(33)
    cam = L.setup_render(fps=FPS, samples=40, world=1.0, lens=24, clip=(0.02, 900))
    road = L.straight_road(-30, 520, lane_w=3.4)
    roadside(-30, 520, road["width"])
    L.sun((0.35, 0.75, -0.55), energy=3.2)
    carrig = L.empty("car")
    build_interior(carrig)
    skin = L.principled("skin", 0.6, 0.5)
    sleeve = L.noisy("sleeve", 0.07, 0.11, scale=50)
    eye = Vector((0.37, -0.42, 1.22))
    wheel_c = Vector((0.37, 0.2, 0.88))
    wrig, wspin = build_wheel(carrig, wheel_c, eye, skin, L.principled("wheel", 0.05, 0.5))
    arms = [Limb("forearm", 0.034, sleeve, 135, r1=0.028) for _ in range(2)]
    speed = 20.0
    lane = 1.7

    def pose(f):
        t = (f - 1) / FPS
        x, y, yaw, steer = drive_path(t, -lane, lane, 1.1, 2.4, speed)
        carrig.location = (x, y, 0.0)
        carrig.rotation_euler = (0, 0, yaw)
        # wheel: steering ratio ~15:1 plus a deliberate "yank" as he pulls
        # right. steer > 0 means left (heading convention), so negate; a
        # negative rotation about the driver-facing axis is clockwise.
        wheel_right = -15.0 * steer + 0.5 * math.exp(-((t - 1.25) / 0.35) ** 2)
        wspin.rotation_euler = (0, 0, -wheel_right)
        bpy_update()
        M = carrig.matrix_world
        for k, th_deg in enumerate((150, 30)):
            th = math.radians(th_deg)
            hand_w = wspin.matrix_world @ (Vector((math.cos(th), math.sin(th), 0)) * 0.235
                                           + Vector((0, 0, 0.03)))
            elbow = M @ Vector((0.37 + (k * 2 - 1) * 0.36, -0.22, 0.62))
            arms[k].set(elbow, hand_w)
        # head: looks down the road, leans slightly into the turn
        lean = 8.0 * steer
        cam.location = M @ (eye + Vector((-0.04 * lean, 0, 0.004 * math.sin(t * 9))))
        L.look_at(cam, M @ Vector((0.2 - 2.0 * lean, 12.0, -0.1)))
    L.render_loop(os.path.join(out, "drive"), frames, pose,
                  tone={"exposure": 1.0, "black": 0.04, "white": 0.9, "gamma": 1.05})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seg", required=True, choices=list(N))
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default="")
    a = ap.parse_args()
    f0, f1 = (int(v) for v in a.frames.split("-")) if a.frames else (1, N[a.seg])
    {"game": seg_game, "couch": seg_couch, "drive": seg_drive}[a.seg](a.out, range(f0, f1 + 1))


if __name__ == "__main__":
    main()
