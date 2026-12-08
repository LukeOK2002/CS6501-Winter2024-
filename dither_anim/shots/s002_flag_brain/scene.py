"""
SHOT 002 — Flag Brain
Brief:   A man sits in an armchair in a dark room, watching a CRT TV that shows
         a waving American flag. The camera pushes in on the back of his head,
         dissolves into a 3D view of his brain, and a flag is planted in it,
         unfurls and waves.
Format:  360x480 native -> 1080x1440, 12 fps, no titles.
Segments (render in this order; the room uses the tv insert as a texture):
   tv     48 f  PNG insert: flag waving against the sky (320x240, 4:3 CRT)
   room   48 f  over the shoulder, TV is the key light, slow push-in to head
   brain  72 f  brain in a void; flag drops, plants, unfurls, waves
Edit:    room 1-48 | dissolve 6 | brain 1-72   (114 f = 9.5 s)

    python3 scene.py --seg tv|room|brain --out <exr_root> [--frames a-b]
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import lib3d as L  # noqa: E402
from mathutils import Vector  # noqa: E402

FPS = 12
N = {"tv": 48, "room": 48, "brain": 72}


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# ----------------------------------------------------------------------------
def seg_tv(out, frames):
    L.reset(2)
    cam = L.setup_render(res=(320, 240), fps=FPS, samples=24, world=0.45, lens=50)
    L.png_output("BW")
    img = L.flag_image(os.path.join(out, "..", "flag.png"))
    metal = L.principled("pole", 0.75, 0.25, metallic=0.9)
    L.cyl("pole", (-0.06, 0, 0.2), 0.035, 5.0, metal, L.ID_PROP)
    L.sphere("finial", (-0.06, 0, 2.75), 0.07, metal, L.ID_PROP)
    flag = L.Flag(img, width=1.9, height=1.0)
    flag.obj.location = (0, 0, 2.6)
    L.sun((0.3, 0.8, -0.5), energy=4.0)
    cam.location = (0.92, -3.4, 2.1)
    L.look_at(cam, (0.92, 0, 2.08))

    def pose(f):
        t = (f - 1) / FPS
        flag.wave(t, amp=0.24, speed=6.0, gust=1.0 + 0.15 * math.sin(t * 1.3))
    L.render_loop(os.path.join(out, "tv"), frames, pose)


# ----------------------------------------------------------------------------
def build_man(fabric, skin, hair, shirt):
    """Seated man seen from behind (faces +Y)."""
    L.capsule("shoulders", (-0.2, -0.28, 1.02), (0.2, -0.28, 1.02), 0.1, shirt, 101)
    L.box("torso", (0, -0.25, 0.78), (0.44, 0.24, 0.5), shirt, 101, bevel=0.08)
    L.capsule("neck", (0, -0.27, 1.05), (0, -0.25, 1.17), 0.055, skin, 102)
    head = L.sphere("head", (0, -0.24, 1.27), 0.105, skin, 103, scale=(0.9, 1.05, 1.15),
                    subdiv=4)
    h = L.sphere("hair", (0, -0.255, 1.3), 0.108, hair, 104, scale=(0.93, 1.05, 1.1),
                 subdiv=5)
    L.displace(h, scale=0.02, strength=0.006)
    for sx in (-1, 1):
        L.sphere("ear", (sx * 0.097, -0.235, 1.26), 0.03, skin, 105, scale=(0.4, 0.8, 1.2))
        # arms resting on the armrests
        L.capsule("upper_arm", (sx * 0.24, -0.3, 1.0), (sx * 0.31, -0.2, 0.74), 0.06, shirt, 106)
        L.capsule("forearm", (sx * 0.31, -0.2, 0.74), (sx * 0.33, 0.12, 0.72), 0.05, shirt, 106)
        L.box("hand", (sx * 0.33, 0.2, 0.72), (0.08, 0.11, 0.05), skin, 107, bevel=0.025)
    L.box("remote", (0.34, 0.27, 0.755), (0.045, 0.16, 0.02), L.principled("rm", 0.05, 0.4), 108,
          bevel=0.008)
    # armchair
    L.box("seat", (0, 0, 0.32), (0.85, 0.8, 0.3), fabric, 11, bevel=0.06)
    L.box("back", (0, -0.43, 0.68), (0.8, 0.2, 0.75), fabric, 12, bevel=0.08)
    for sx in (-1, 1):
        L.box("arm", (sx * 0.39, 0.0, 0.58), (0.14, 0.82, 0.24), fabric, 13, bevel=0.06)
    return head


def build_room():
    floor = L.brick("planks", 0.2, 0.15, 0.06, brick_w=2.2, row_h=0.16, mortar_size=0.01,
                    noise_amt=0.15)
    wall = L.noisy("wallpaper", 0.16, 0.24, scale=30, macro=(0.85, 1.05))
    rug = L.noisy("rug", 0.32, 0.5, scale=60, detail=3)
    wood = L.noisy("wood", 0.12, 0.2, scale=12)
    plastic = L.principled("tv_body", 0.12, 0.45, coat=0.5)
    L.box("floor", (0, 0, -0.05), (10, 12, 0.1), floor, L.ID_GROUND)
    L.box("rug", (0, 0.9, 0.005), (2.4, 3.2, 0.01), rug, L.ID_GROUND)
    L.box("wall_back", (0, 3.1, 1.5), (10, 0.1, 3.0), wall, 2)
    L.box("wall_left", (-2.6, 0, 1.5), (0.1, 12, 3.0), wall, 3)
    L.box("wall_right", (2.6, 0, 1.5), (0.1, 12, 3.0), wall, 4)
    L.box("skirting", (0, 3.04, 0.06), (10, 0.03, 0.12), wood, 5)
    # cabinet + CRT
    L.box("cabinet", (0, 2.6, 0.25), (1.3, 0.45, 0.5), wood, 6, bevel=0.02)
    L.box("tv", (0, 2.62, 0.82), (0.78, 0.55, 0.62), plastic, 41, bevel=0.05)
    L.box("tv_back", (0, 2.95, 0.8), (0.5, 0.3, 0.45), plastic, 41, bevel=0.06)
    for sx in (-1, 1):
        L.capsule("antenna", (sx * 0.04, 2.75, 1.13), (sx * 0.38, 2.82, 1.62), 0.008,
                  plastic, 42)
    L.sphere("ant_base", (0, 2.75, 1.14), 0.06, plastic, 42, scale=(1.4, 1, 0.6))
    # dressing: picture frame, side table with a (switched-off) lamp
    L.box("frame", (-1.2, 3.04, 1.7), (0.6, 0.04, 0.45), wood, 7, bevel=0.01)
    L.box("picture", (-1.2, 3.02, 1.7), (0.48, 0.02, 0.33), L.noisy("pic", 0.3, 0.6, scale=4), 7)
    L.box("side_table", (1.15, 0.4, 0.3), (0.45, 0.45, 0.6), wood, 8, bevel=0.02)
    L.cyl("lamp_base", (1.15, 0.4, 0.75), 0.07, 0.3, plastic, 43)
    L.cyl("lamp_shade", (1.15, 0.4, 1.0), 0.17, 0.25, L.principled("shade", 0.5, 0.9), 44)
    L.cyl("can", (1.05, 0.5, 0.66), 0.033, 0.12, L.principled("can", 0.6, 0.2, metallic=0.9), 45)


def seg_room(out, frames):
    L.reset(3)
    cam = L.setup_render(fps=FPS, samples=48, world=0.006, lens=42)
    fabric = L.noisy("fabric", 0.18, 0.28, scale=80, detail=4)
    skin = L.principled("skin", 0.55, 0.55)
    hair = L.noisy("hair", 0.05, 0.1, scale=200, rough=0.6)
    shirt = L.noisy("shirt", 0.42, 0.5, scale=40)
    head = build_man(fabric, skin, hair, shirt)
    build_room()
    seq = os.path.join(out, "tv", "f_0001.png")
    scr_mat, _ = L.image_mat("screen", seq, emit=1.3, sequence_len=N["tv"])
    # screen: slightly bulged CRT face (subdivided + pushed out in the middle)
    sw, sh, nu, nv = 0.62, 0.465, 16, 12
    verts, faces = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu - 0.5, j / nv - 0.5
            bulge = 0.025 * (1 - (2 * u) ** 2) * (1 - (2 * v) ** 2)
            verts.append((u * sw, 2.344 - bulge, 0.84 + v * sh))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + nu + 1, a + nu + 2, a + 1))
    scr = L.mesh_obj("screen", verts, faces, scr_mat, 46)
    uv = scr.data.uv_layers.new(name="UV")
    for poly in scr.data.polygons:
        for li in poly.loop_indices:
            vi = scr.data.loops[li].vertex_index
            uv.data[li].uv = ((vi % (nu + 1)) / nu, (vi // (nu + 1)) / nv)
    # the TV's light spill (invisible emitter just in front of the screen)
    glow = L.area_light((0, 2.30, 0.84), (0, -2.0, 0.84), 0.62, 55.0, size_y=0.46)
    glow.visible_camera = False
    # faint cold moonlight from a window off-screen left, for shape on the walls
    L.area_light((-2.4, 0.5, 2.4), (0.5, 2.0, 0.6), 1.2, 3.0)
    head_c = Vector((0, -0.24, 1.27))
    cam0, tgt0 = Vector((0.36, -2.25, 1.45)), Vector((-0.04, 2.3, 0.98))
    cam1, tgt1 = Vector((0.03, -0.72, 1.33)), Vector((0.0, 0.5, 1.2))

    def pose(f):
        u = ease((f - 1) / (N["room"] - 1)) ** 1.3
        cam.location = cam0.lerp(cam1, u)
        L.look_at(cam, tgt0.lerp(tgt1, u))
    L.render_loop(os.path.join(out, "room"), frames, pose,
                  tone={"exposure": 1.1, "black": 0.02, "white": 0.75, "gamma": 1.0})


# ----------------------------------------------------------------------------
def build_brain(mat):
    parts = []
    for sx in (-1, 1):
        o = L.sphere("hemisphere", (sx * 0.355, 0, 0), 0.5, mat, 101 + (sx > 0),
                     scale=(0.72, 1.4, 0.86), subdiv=6)
        # flatten the medial face and the underside a little
        for v in o.data.vertices:
            if v.co.x * sx < -0.3:
                v.co.x = -sx * (0.3 + (abs(v.co.x) - 0.3) * 0.35)
            if v.co.z < -0.25:
                v.co.z = -0.25 + (v.co.z + 0.25) * 0.55
        tex = L.bpy.data.textures.new("gyri", "MARBLE")
        tex.marble_type = "SHARPER"
        tex.noise_basis_2 = "SIN"
        tex.noise_type = "SOFT_NOISE"
        tex.turbulence = 14.0
        tex.noise_scale = 0.11
        tex.noise_depth = 3
        d = o.modifiers.new("gyri", "DISPLACE")
        d.texture = tex
        d.texture_coords = "GLOBAL"
        d.strength = 0.11
        d.mid_level = 0.5
        parts.append(o)
    cb = L.sphere("cerebellum", (0, -0.48, -0.42), 0.34, mat, 103, scale=(1.35, 0.8, 0.6),
                  subdiv=5)
    tex = L.bpy.data.textures.new("folia", "WOOD")
    tex.wood_type = "BANDNOISE"
    tex.noise_basis_2 = "SIN"
    tex.turbulence = 2.0
    tex.noise_scale = 0.06
    d = cb.modifiers.new("folia", "DISPLACE")
    d.texture, d.texture_coords, d.strength = tex, "GLOBAL", 0.025
    stem = L.capsule("stem", (0, -0.15, -0.35), (0, -0.26, -0.8), 0.13, mat, 104, r1=0.1)
    parts += [cb, stem]
    return parts


def seg_brain(out, frames):
    L.reset(4)
    cam = L.setup_render(fps=FPS, samples=48, world=0.0, lens=50)
    tissue = L.noisy("tissue", 0.5, 0.66, scale=20, rough=0.45, macro=(0.9, 1.05))
    brain = L.empty("BrainRig")
    parts = build_brain(tissue)
    for p in parts:
        p.parent = brain
    # key: soft top light (like the TV glow from the front), plus a hard rim
    L.area_light((0.8, 3.2, 3.2), (0, 0, 0), 2.5, 260.0)
    L.area_light((-3.0, -3.0, 1.5), (0, 0, 0.2), 0.6, 140.0)
    L.point_light((2.5, -1.5, 1.8), 25.0, radius=0.05)

    img = L.flag_image(os.path.join(out, "..", "flag.png"))
    metal = L.principled("pole", 0.8, 0.25, metallic=0.9)
    rig = L.empty("FlagRig")
    pole_len = 1.7
    L.cyl("pole", (0, 0, pole_len / 2), 0.022, pole_len, metal, 110, parent=rig)
    L.sphere("finial", (0, 0, pole_len + 0.04), 0.05, metal, 110, parent=rig)
    L.capsule("tip", (0, 0, 0.0), (0, 0, -0.08), 0.022, metal, 110, parent=rig, r1=0.004)
    flag = L.Flag(img, width=0.95, height=0.5, nu=40, nv=20, idx=111, parent=rig)
    flag.obj.location = (0.02, 0, pole_len - 0.02)

    plant = Vector((0.36, 0.25, 0.42))          # point on the right hemisphere top
    t_drop, t_hit = 1.0, 1.42

    def pose(f):
        t = (f - 1) / FPS
        # flag rig: falls from above, slightly tilted, stabs in, settles upright
        if t < t_hit:
            u = max(0.0, (t - t_drop) / (t_hit - t_drop))
            z = plant.z - 0.12 + (1 - u * u) * 4.5
            rig.location = (plant.x, plant.y, z)
            rig.rotation_euler = (0.12, -0.08, -1.3)
        else:
            k = t - t_hit
            wob = math.exp(-k * 4.0) * math.sin(k * 22.0) * 0.07
            rig.location = (plant.x, plant.y, plant.z - 0.12)
            rig.rotation_euler = (0.12 * math.exp(-k * 3) + wob, -0.08 * math.exp(-k * 3) - wob * 0.5,
                                  -1.3 + 0.45 * ease(k / 2.0))
        # brain recoils on impact
        if t >= t_hit:
            k = t - t_hit
            sq = math.exp(-k * 5.0) * math.sin(k * 26.0)
            brain.scale = (1 + 0.03 * sq, 1 + 0.03 * sq, 1 - 0.05 * sq)
        else:
            brain.scale = (1, 1, 1)
        # flag: furled before impact, unfurls over ~1.2 s, then waves
        droop = 1.0 - ease((t - t_hit - 0.1) / 1.2)
        flag.wave(t, amp=0.18, speed=6.5, k=7.5, droop=droop,
                  gust=1.0 + 0.2 * math.sin(t * 1.7))
        # camera: slow orbit from behind/above (continuing the push-in) to a
        # three-quarter hero angle
        u = ease(t / 6.0)
        ang = math.radians(-160 + 115 * u)
        r = 3.9 + 0.9 * ease((t - 1.0) / 2.5)
        cam.location = (r * math.sin(-ang), r * math.cos(ang), 1.3 + 0.9 * u)
        k2 = ease((t - 1.0) / 2.5)
        L.look_at(cam, (0.3 * k2, -0.05 * k2, 0.05 + 0.8 * k2))
    L.render_loop(os.path.join(out, "brain"), frames, pose,
                  tone={"exposure": 1.0, "black": 0.03, "white": 0.85, "gamma": 1.0})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seg", required=True, choices=list(N))
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default="")
    a = ap.parse_args()
    f0, f1 = (int(v) for v in a.frames.split("-")) if a.frames else (1, N[a.seg])
    frames = range(f0, f1 + 1)
    {"tv": seg_tv, "room": seg_room, "brain": seg_brain}[a.seg](a.out, frames)


if __name__ == "__main__":
    main()
