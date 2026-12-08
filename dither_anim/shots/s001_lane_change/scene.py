"""
Shot 001 - "Lane Change"
Top-down view of a car driving in the left lane that veers into the right lane.

Stage 2-4 of the pipeline (see MASTER_PROMPT.md): build the scene in Blender
(bpy), light it in greyscale and render the data passes to multilayer EXR.

    python3 scene.py --out /path/to/exr_dir [--frames 1-144] [--samples 48]
                     [--res 360x480] [--ground-width 27] [--lead 6]

Writes   <out>/f_0001.exr ...  and  <out>/meta.json  (per-frame camera pixel
shift + hero screen position, consumed by the dither post-process so the
dither pattern stays locked to the world / to the hero object).
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# ----------------------------------------------------------------------------
# Shot spec (mirrors the SHOT SPEC block in MASTER_PROMPT.md)
# ----------------------------------------------------------------------------
# Series default: 1080x1440 delivery = 360x480 native x3 (see MASTER_PROMPT)
RES_X, RES_Y = 360, 480          # native 1-bit resolution
FPS = 24
DURATION_S = 6.0
N_FRAMES = int(DURATION_S * FPS)  # 144
GROUND_WIDTH_M = 27.0             # metres of ground visible across the frame
CAM_HEIGHT = 80.0                 # long lens, high camera: near-orthographic
PX_M = GROUND_WIDTH_M / RES_X     # metres per pixel on the ground plane
CAR_SPEED = 11.0                  # m/s (~40 km/h)
LANE = 1.75                       # lane centre offset from road centre
CAM_LEAD = 6.0                    # camera looks ahead (keeps car below title)

# Pass-index groups (drive the outline rules in the post-process)
ID_GROUND, ID_KERB = 0, 1
ID_HOUSE = 10
ID_ORGANIC = 20                   # 20..39 silhouette-only (trees, hedges)
ID_PROP = 40                      # lamps, drains, covers
ID_CAR = 100                      # 100+ hero hard-surface

rng = random.Random(1)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def use_nodes(idblock):
    if bpy.app.version < (5, 0, 0) and hasattr(idblock, "use_nodes"):
        try:
            idblock.use_nodes = True
        except Exception:
            pass


def mat_principled(name, base=0.5, rough=0.6, coat=0.0, coat_rough=0.05,
                   emit=0.0, spec=0.5, metallic=0.0):
    m = bpy.data.materials.new(name)
    use_nodes(m)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (base, base, base, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def mat_noisy(name, lo, hi, scale=8.0, detail=6.0, rough=0.85, coords="Object",
              macro=(0.85, 1.1), macro_scale=0.25):
    """Greyscale albedo varying between lo..hi via fractal noise, with an
    extra low-frequency multiplier so large areas never read as flat."""
    m = bpy.data.materials.new(name)
    use_nodes(m)
    nt = m.node_tree
    n = nt.nodes
    l = nt.links
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.6
    l.new(tc.outputs[coords], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = lo
    mr.inputs["To Max"].default_value = hi
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    nz2 = n.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = macro_scale
    nz2.inputs["Detail"].default_value = 2.0
    l.new(tc.outputs[coords], nz2.inputs["Vector"])
    mr2 = n.new("ShaderNodeMapRange")
    mr2.inputs["From Min"].default_value = 0.35
    mr2.inputs["From Max"].default_value = 0.65
    mr2.inputs["To Min"].default_value = macro[0]
    mr2.inputs["To Max"].default_value = macro[1]
    l.new(nz2.outputs["Fac"], mr2.inputs["Value"])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    l.new(mr.outputs["Result"], mul.inputs[0])
    l.new(mr2.outputs["Result"], mul.inputs[1])
    l.new(mul.outputs["Value"], bsdf.inputs["Base Color"])
    return m


def mat_brick(name, c1, c2, mortar, scale, brick_w, row_h, mortar_size=0.02,
              rough=0.8, noise_amt=0.08):
    m = bpy.data.materials.new(name)
    use_nodes(m)
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (c1, c1, c1, 1)
    br.inputs["Color2"].default_value = (c2, c2, c2, 1)
    br.inputs["Mortar"].default_value = (mortar, mortar, mortar, 1)
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Brick Width"].default_value = brick_w
    br.inputs["Row Height"].default_value = row_h
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1 - noise_amt
    mr.inputs["To Max"].default_value = 1 + noise_amt
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    mul = n.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    l.new(br.outputs["Color"], mul.inputs["A"])
    l.new(mr.outputs["Result"], mul.inputs["B"])
    l.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    return m


def box(name, center, size, mat, idx, bevel=0.0, seg=3, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = seg
        b.limit_method = "ANGLE"
    o.data.materials.append(mat)
    o.pass_index = idx
    if parent:
        o.parent = parent
    return o


def mesh_obj(name, verts, faces, mat, idx, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    o.pass_index = idx
    if parent:
        o.parent = parent
    return o


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


# ----------------------------------------------------------------------------
# Environment
# ----------------------------------------------------------------------------
Y0, Y1 = -40.0, 120.0
YL = Y1 - Y0
YC = (Y0 + Y1) / 2


def build_street():
    asphalt = mat_noisy("asphalt", 0.06, 0.13, scale=60, detail=10,
                        macro=(0.8, 1.15), macro_scale=0.15, rough=0.9)
    patch = mat_noisy("tar_patch", 0.045, 0.07, scale=40, rough=0.7)
    paint = mat_noisy("road_paint", 0.55, 0.8, scale=25, rough=0.6,
                      macro=(0.9, 1.0))
    kerb = mat_brick("kerb", 0.5, 0.46, 0.25, 1.0, 1.0, 0.16, 0.012)
    paving = mat_brick("paving", 0.55, 0.47, 0.18, 1.0, 0.6, 0.6, 0.05,
                       noise_amt=0.12)
    grass = mat_noisy("grass", 0.08, 0.3, scale=14, detail=12,
                      macro=(0.55, 1.2), macro_scale=0.3)
    gravel = mat_noisy("gravel", 0.45, 0.62, scale=120, detail=4)
    iron = mat_brick("iron_grate", 0.05, 0.05, 0.3, 1.0, 0.06, 0.4, 0.3)
    cover = mat_noisy("cover", 0.2, 0.28, scale=200, rough=0.5)

    # road slab
    box("road", (0, YC, -0.05), (7.0, YL, 0.1), asphalt, ID_GROUND)
    # tar repair patches
    for _ in range(9):
        w, h = rng.uniform(0.8, 2.6), rng.uniform(1.0, 4.0)
        x = rng.uniform(-3.0, 3.0)
        box("patch", (x, rng.uniform(Y0, Y1), 0.0015), (w, h, 0.003), patch,
            ID_GROUND)
    # edge lines and centre dashes (Irish-style broken centre line)
    for sx in (-1, 1):
        box("edge_line", (sx * 3.25, YC, 0.003), (0.1, YL, 0.004), paint,
            ID_GROUND)
    y = Y0
    while y < Y1:
        box("dash", (0, y, 0.003), (0.12, 3.0, 0.004), paint, ID_GROUND)
        y += 9.0
    # manhole covers
    for yy in (8.0, 47.0, 83.0):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=0.01,
                                            location=(rng.choice((-1.6, 1.4)), yy, 0.003))
        o = bpy.context.active_object
        o.data.materials.append(cover)
        o.pass_index = ID_PROP
    # kerbs, pavements, verges
    for sx in (-1, 1):
        box("kerb", (sx * 3.575, YC, 0.065), (0.15, YL, 0.13), kerb, ID_KERB,
            bevel=0.02, seg=2)
        box("pavement", (sx * 4.65, YC, 0.06), (2.0, YL, 0.12), paving,
            ID_GROUND)
        box("verge", (sx * 18, YC, 0.0), (24.7, YL, 0.1), grass, ID_GROUND)
        # gully grates along the kerb
        y = Y0 + rng.uniform(0, 10)
        while y < Y1:
            box("gully", (sx * 3.32, y, 0.006), (0.35, 0.5, 0.01), iron,
                ID_PROP)
            y += rng.uniform(16, 24)
    return gravel


def tree(x, y, r, idx, mat):
    """A canopy built from a few displaced spheres."""
    parts = []
    for k in range(rng.randint(3, 5)):
        rr = r * rng.uniform(0.55, 0.8)
        ox, oy = rng.uniform(-r * 0.45, r * 0.45), rng.uniform(-r * 0.45, r * 0.45)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=rr,
                                              location=(x + ox, y + oy,
                                                        rng.uniform(5.5, 7.5)))
        o = bpy.context.active_object
        o.scale = (1, 1, 0.75)
        tex = bpy.data.textures.new("leaf", "CLOUDS")
        tex.noise_scale = rng.uniform(0.3, 0.45)
        tex.noise_depth = 3
        d = o.modifiers.new("disp", "DISPLACE")
        d.texture = tex
        d.texture_coords = "GLOBAL"
        d.strength = 1.4
        smooth(o)
        o.data.materials.append(mat)
        o.pass_index = idx
        parts.append(o)
    return parts


def house(x, y, depth, length, side, roof_mat, wall_mat, chimney):
    """Gable house; ridge runs parallel to the street."""
    eave, ridge = 5.6, 8.4
    hx, hy = depth / 2, length / 2
    box("walls", (x, y, eave / 2), (depth, length, eave), wall_mat, ID_HOUSE)
    o = 0.35  # overhang
    v = [(x - hx - o, y - hy - o, eave - 0.2), (x + hx + o, y - hy - o, eave - 0.2),
         (x + hx + o, y + hy + o, eave - 0.2), (x - hx - o, y + hy + o, eave - 0.2),
         (x, y - hy - o, ridge), (x, y + hy + o, ridge)]
    f = [(0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)]
    r = mesh_obj("roof", v, f, roof_mat, ID_HOUSE + 1)
    sol = r.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.12
    if chimney:
        cy = y + rng.uniform(-hy * 0.6, hy * 0.6)
        box("chimney", (x - side * 0.9, cy, ridge), (0.7, 1.1, 2.0), wall_mat,
            ID_HOUSE + 2, bevel=0.03, seg=1)
        box("pot", (x - side * 0.9, cy, ridge + 1.1), (0.5, 0.9, 0.25),
            roof_mat, ID_HOUSE + 2)


def build_dressing(gravel):
    leaf = mat_noisy("leaf", 0.07, 0.24, scale=3, detail=8, rough=0.95,
                     macro=(0.85, 1.1))
    hedge_m = mat_noisy("hedge", 0.12, 0.24, scale=6, detail=8, rough=0.95)
    roof_m = mat_brick("roof_tiles", 0.2, 0.16, 0.04, 1.0, 0.32, 0.3, 0.06,
                       noise_amt=0.15)
    wall_m = mat_noisy("render", 0.6, 0.72, scale=4, rough=0.9)
    metal = mat_principled("lamp_metal", 0.3, 0.4, metallic=0.6)
    lamp_glass = mat_principled("lamp_glass", 0.9, 0.2, emit=0.0)

    tree_id = ID_ORGANIC
    for sx in (-1, 1):
        # plots: each has a hedge with a gap for the driveway, a house, maybe trees
        y = Y0
        while y < Y1:
            plot = rng.uniform(11, 15)
            cy = y + plot / 2
            drive_y = cy + rng.uniform(-plot * 0.25, plot * 0.25)
            # hedge split around a 3m driveway gap
            gap0, gap1 = drive_y - 1.6, drive_y + 1.6
            for a, b in ((y + 0.3, gap0), (gap1, y + plot - 0.3)):
                if b - a > 0.8:
                    bpy.ops.mesh.primitive_cube_add(size=1,
                                                    location=(sx * 6.3, (a + b) / 2, 0.6))
                    h = bpy.context.active_object
                    h.scale = (0.9, b - a, 1.2)
                    bpy.ops.object.transform_apply(scale=True)
                    sub = h.modifiers.new("sub", "SUBSURF")
                    sub.subdivision_type = "SIMPLE"
                    sub.levels = sub.render_levels = 4
                    tex = bpy.data.textures.new("hedge", "CLOUDS")
                    tex.noise_scale = 0.25
                    d = h.modifiers.new("disp", "DISPLACE")
                    d.texture = tex
                    d.texture_coords = "GLOBAL"
                    d.strength = 0.25
                    h.data.materials.append(hedge_m)
                    h.pass_index = ID_ORGANIC + 19
            box("drive", (sx * 8.6, drive_y, 0.055), (5.9, 3.0, 0.01), gravel,
                ID_GROUND)
            house(sx * 15.0, cy, 7.0, plot - 2.5, sx, roof_m, wall_m,
                  chimney=rng.random() < 0.7)
            if rng.random() < 0.75:
                tx = sx * rng.uniform(8.0, 9.5)
                ty = cy + (plot * 0.3 if drive_y < cy else -plot * 0.3)
                tree(tx, ty, rng.uniform(2.0, 3.0), tree_id, leaf)
                tree_id = ID_ORGANIC + ((tree_id - ID_ORGANIC + 1) % 18)
            y += plot
        # street lamps on the pavement, arm reaching over the road
        y = Y0 + (5 if sx < 0 else 17)
        while y < Y1:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=7.0,
                                                location=(sx * 5.3, y, 3.5))
            p = bpy.context.active_object
            p.data.materials.append(metal)
            p.pass_index = ID_PROP + 1
            box("arm", (sx * 4.65, y, 7.0), (1.4, 0.1, 0.1), metal, ID_PROP + 1)
            box("lamp", (sx * 3.95, y, 6.92), (0.7, 0.32, 0.18), lamp_glass,
                ID_PROP + 2, bevel=0.06, seg=2)
            y += 24.0


# ----------------------------------------------------------------------------
# Hero: car
# ----------------------------------------------------------------------------
def build_car():
    paint = mat_principled("car_paint", 0.7, 0.35, coat=1.0, coat_rough=0.04)
    glass = mat_principled("car_glass", 0.02, 0.05, coat=1.0, coat_rough=0.0,
                           spec=1.0)
    tyre = mat_principled("tyre", 0.03, 0.9)
    head = mat_principled("headlamp", 0.9, 0.1, emit=1.5)
    tail = mat_principled("taillamp", 0.12, 0.2, coat=1.0)
    trim = mat_principled("trim", 0.05, 0.5)

    rig = bpy.data.objects.new("CarRig", None)
    bpy.context.collection.objects.link(rig)

    # lower body
    body = box("body", (0, 0, 0.58), (1.78, 4.3, 0.62), paint, ID_CAR,
               bevel=0.2, seg=5, parent=rig)
    smooth(body)
    # bonnet bulge + boot lid give the body a readable silhouette from above
    box("bonnet", (0, 1.35, 0.86), (1.5, 1.4, 0.08), paint, ID_CAR + 6,
        bevel=0.04, seg=3, parent=rig)
    # greenhouse (glass), tapered
    zb, zt = 0.86, 1.36
    v = [(-0.8, -1.5, zb), (0.8, -1.5, zb), (0.8, 0.95, zb), (-0.8, 0.95, zb),
         (-0.66, -1.12, zt), (0.66, -1.12, zt), (0.66, 0.28, zt), (-0.66, 0.28, zt)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3),
         (3, 7, 4, 0)]
    g = mesh_obj("glass", v, f, glass, ID_CAR + 1, parent=rig)
    b = g.modifiers.new("bevel", "BEVEL")
    b.width, b.segments = 0.05, 2
    # roof panel over the glass, leaves windscreen / rear screen / side glass
    box("roof", (0, -0.42, 1.38), (1.26, 1.32, 0.06), paint, ID_CAR + 2,
        bevel=0.05, seg=3, parent=rig)
    # wheels
    pivots = []
    for sx in (-1, 1):
        for sy, front in ((1.35, True), (-1.35, False)):
            piv = bpy.data.objects.new("pivot", None)
            bpy.context.collection.objects.link(piv)
            piv.parent = rig
            piv.location = (sx * 0.8, sy, 0.33)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.33, depth=0.24,
                                                rotation=(0, math.pi / 2, 0),
                                                location=(0, 0, 0))
            w = bpy.context.active_object
            w.data.materials.append(tyre)
            w.pass_index = ID_CAR + 3
            w.parent = piv
            if front:
                pivots.append(piv)
    # mirrors
    for sx in (-1, 1):
        box("mirror", (sx * 1.0, 0.72, 1.0), (0.2, 0.1, 0.1), paint, ID_CAR + 4,
            bevel=0.03, seg=2, parent=rig)
    # lamps
    for sx in (-1, 1):
        box("headlamp", (sx * 0.62, 2.12, 0.68), (0.36, 0.08, 0.14), head,
            ID_CAR + 5, bevel=0.03, seg=2, parent=rig)
        box("taillamp", (sx * 0.66, -2.14, 0.74), (0.32, 0.06, 0.12), tail,
            ID_CAR + 5, bevel=0.02, seg=2, parent=rig)
    box("bumper_f", (0, 2.12, 0.42), (1.6, 0.12, 0.16), trim, ID_CAR + 7,
        bevel=0.04, seg=2, parent=rig)
    box("bumper_r", (0, -2.14, 0.42), (1.6, 0.12, 0.16), trim, ID_CAR + 7,
        bevel=0.04, seg=2, parent=rig)
    return rig, pivots


# ----------------------------------------------------------------------------
# Motion
# ----------------------------------------------------------------------------
def smoothstep5(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def car_x(t):
    """Left lane -> veer right with a small overshoot, then settle."""
    x = -LANE + 2 * LANE * smoothstep5((t - 1.6) / 2.0)
    bump = math.exp(-((t - 3.45) / 0.6) ** 2) * 0.3
    settle = smoothstep5((t - 3.4) / 1.2)
    return x + bump * (1 - 0.3 * settle)


def car_state(t):
    y = CAR_SPEED * t
    x = car_x(t)
    dt = 1e-3
    dx = (car_x(t + dt) - car_x(t - dt)) / (2 * dt)
    yaw = -math.atan2(dx, CAR_SPEED)       # +Z rotation turns +Y towards -X
    # steering angle from path curvature (bicycle model, wheelbase 2.7m)
    yaw2 = -math.atan2((car_x(t + 2 * dt) - car_x(t)) / (2 * dt), CAR_SPEED)
    yaw0 = -math.atan2((car_x(t) - car_x(t - 2 * dt)) / (2 * dt), CAR_SPEED)
    curv = (yaw2 - yaw0) / (2 * dt) / CAR_SPEED
    steer = math.atan(2.7 * curv)
    return x, y, yaw, steer


# ----------------------------------------------------------------------------
# Scene / render settings
# ----------------------------------------------------------------------------
def setup_render(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.filter_width = 1.0
    sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, N_FRAMES
    vl = sc.view_layers[0]
    vl.use_pass_normal = True
    vl.use_pass_z = True
    vl.use_pass_object_index = True
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format = "OPEN_EXR_MULTILAYER"
    s.color_depth = "32"
    s.exr_codec = "ZIP"

    # world: dim, neutral sky fill so shadows stay readable but dark
    w = bpy.data.worlds.new("world")
    use_nodes(w)
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 0.12
    sc.world = w

    # key light: low late-afternoon sun, shadows fall to screen lower-right
    sun_d = Vector((0.62, -0.42, -0.62)).normalized()
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = 4.0
    ld.angle = math.radians(0.8)
    sun = bpy.data.objects.new("sun", ld)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (-sun_d).to_track_quat("Z", "Y").to_euler()

    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0
    cd.lens = 36.0 * CAM_HEIGHT / GROUND_WIDTH_M
    cd.clip_start, cd.clip_end = 1.0, 200.0
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def main():
    global RES_X, RES_Y, GROUND_WIDTH_M, PX_M, CAM_LEAD
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default=f"1-{N_FRAMES}")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--res", default=f"{RES_X}x{RES_Y}")
    ap.add_argument("--ground-width", type=float, default=GROUND_WIDTH_M)
    ap.add_argument("--lead", type=float, default=CAM_LEAD)
    a = ap.parse_args(argv)
    RES_X, RES_Y = (int(v) for v in a.res.split("x"))
    GROUND_WIDTH_M, CAM_LEAD = a.ground_width, a.lead
    PX_M = GROUND_WIDTH_M / RES_X
    f0, f1 = (int(v) for v in a.frames.split("-"))
    os.makedirs(a.out, exist_ok=True)

    reset()
    cam = setup_render(a.samples)
    gravel = build_street()
    build_dressing(gravel)
    rig, steer_pivots = build_car()

    meta = {"res": [RES_X, RES_Y], "fps": FPS, "frames": {}}
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        x, y, yaw, steer = car_state(t)
        rig.location = (x, y, 0)
        rig.rotation_euler = (0, 0, yaw)
        for p in steer_pivots:
            p.rotation_euler = (0, 0, -steer)
        # camera follows the car, snapped to whole ground pixels so the
        # world-anchored dither shift is an exact integer
        shift_px = round((y + CAM_LEAD) / PX_M)
        cam.location = (0, shift_px * PX_M, CAM_HEIGHT)
        cam.rotation_euler = (0, 0, 0)
        sc.frame_set(f)
        bpy.context.view_layer.update()
        u = world_to_camera_view(sc, cam, rig.matrix_world.translation + Vector((0, 0, 1.0)))
        meta["frames"][f] = {"cam_shift_px": shift_px,
                             "hero_px": [u.x * RES_X, (1 - u.y) * RES_Y],
                             "hero_yaw": yaw}
        sc.render.filepath = os.path.join(a.out, f"f_{f:04d}.exr")
        bpy.ops.render.render(write_still=True)
        print(f"rendered frame {f}", flush=True)
        mp = os.path.join(a.out, "meta.json")
        old = json.load(open(mp)) if os.path.exists(mp) else {"frames": {}}
        old["frames"].update({str(k): v for k, v in meta["frames"].items()})
        old.update({"res": meta["res"], "fps": FPS})
        json.dump(old, open(mp, "w"), indent=1)


if __name__ == "__main__":
    main()
