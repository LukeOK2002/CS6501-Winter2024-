"""
Shared bpy toolkit for the 1-bit series: materials, primitives, hero car,
roads, trees, flag, hands, render setup and the per-frame render loop.

Every shot script does:
    import sys, os; sys.path.insert(0, <dither_anim/pipeline>)
    import lib3d as L
    L.reset(); cam = L.setup_render(...); ...build...; L.render_loop(...)

Pass-index groups (outline rules in ditherpost.py):
    0 ground/decals · 1-19 architecture · 20-39 organic (silhouette only)
    40-99 props · 100+ hero (own dither anchor when hero_px is given)
"""
import json
import math
import os
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "SpaceGrotesk-VF.ttf")
ID_GROUND, ID_KERB, ID_ARCH = 0, 1, 10
ID_ORGANIC, ID_PROP, ID_HERO = 20, 40, 100

rng = random.Random(7)


# ----------------------------------------------------------------------------
# Basics
# ----------------------------------------------------------------------------
def reset(seed=7):
    global rng
    rng = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _nodes(idblock):
    if bpy.app.version < (5, 0, 0) and hasattr(idblock, "use_nodes"):
        idblock.use_nodes = True
    return idblock.node_tree


def principled(name, base=0.5, rough=0.6, coat=0.0, coat_rough=0.05, emit=0.0,
               spec=0.5, metallic=0.0):
    m = bpy.data.materials.new(name)
    b = _nodes(m).nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (base, base, base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    if emit:
        b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def noisy(name, lo, hi, scale=8.0, detail=6.0, rough=0.85, macro=(0.85, 1.1),
          macro_scale=0.25, coords="Object"):
    """Greyscale albedo lo..hi from fractal noise x a low-frequency multiplier."""
    m = bpy.data.materials.new(name)
    nt = _nodes(m)
    n, l = nt.nodes, nt.links
    b = n.get("Principled BSDF")
    b.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    l.new(tc.outputs[coords], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.3, 0.7
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    nz2 = n.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = macro_scale
    l.new(tc.outputs[coords], nz2.inputs["Vector"])
    mr2 = n.new("ShaderNodeMapRange")
    mr2.inputs["From Min"].default_value, mr2.inputs["From Max"].default_value = 0.35, 0.65
    mr2.inputs["To Min"].default_value, mr2.inputs["To Max"].default_value = macro
    l.new(nz2.outputs["Fac"], mr2.inputs["Value"])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    l.new(mr.outputs["Result"], mul.inputs[0])
    l.new(mr2.outputs["Result"], mul.inputs[1])
    l.new(mul.outputs["Value"], b.inputs["Base Color"])
    return m


def brick(name, c1, c2, mortar, brick_w, row_h, mortar_size=0.02, rough=0.8,
          noise_amt=0.08, scale=1.0, offset=0.5):
    m = bpy.data.materials.new(name)
    nt = _nodes(m)
    n, l = nt.nodes, nt.links
    b = n.get("Principled BSDF")
    b.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (c1, c1, c1, 1)
    br.inputs["Color2"].default_value = (c2, c2, c2, 1)
    br.inputs["Mortar"].default_value = (mortar, mortar, mortar, 1)
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Brick Width"].default_value = brick_w
    br.inputs["Row Height"].default_value = row_h
    br.offset = offset
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1 - noise_amt
    mr.inputs["To Max"].default_value = 1 + noise_amt
    l.new(nz.outputs["Fac"], mr.inputs["Value"])
    mix = n.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    l.new(br.outputs["Color"], mix.inputs["A"])
    l.new(mr.outputs["Result"], mix.inputs["B"])
    l.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def image_mat(name, path, emit=0.0, rough=0.7, sequence_len=0, extension="EXTEND"):
    """Image-textured material (UV). emit>0 makes it a glowing screen.
    sequence_len>0 loads path (first frame of a numbered PNG sequence) as an
    image sequence that follows the scene frame."""
    m = bpy.data.materials.new(name)
    nt = _nodes(m)
    n, l = nt.nodes, nt.links
    b = n.get("Principled BSDF")
    b.inputs["Roughness"].default_value = rough
    tex = n.new("ShaderNodeTexImage")
    img = bpy.data.images.load(path)
    tex.image = img
    tex.extension = extension
    tex.interpolation = "Closest" if sequence_len else "Linear"
    if sequence_len:
        img.source = "SEQUENCE"
        iu = tex.image_user
        iu.frame_duration = sequence_len
        iu.frame_start = 1
        iu.frame_offset = 0
        iu.use_auto_refresh = True
        iu.use_cyclic = False
    l.new(tex.outputs["Color"], b.inputs["Base Color"])
    if emit:
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        l.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
        b.inputs["Roughness"].default_value = 0.15
    return m, tex


def _finish(o, mat, idx, parent):
    if mat:
        o.data.materials.append(mat)
    o.pass_index = idx
    if parent:
        o.parent = parent
    return o


def box(name, center, size, mat, idx, bevel=0.0, seg=3, parent=None, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, seg, "ANGLE"
    return _finish(o, mat, idx, parent)


def cyl(name, center, r, depth, mat, idx, rot=(0, 0, 0), verts=32, parent=None,
        bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth,
                                        location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    smooth(o)
    return _finish(o, mat, idx, parent)


def sphere(name, center, r, mat, idx, scale=(1, 1, 1), parent=None, subdiv=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=r,
                                          location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    smooth(o)
    return _finish(o, mat, idx, parent)


def capsule(name, p0, p1, r, mat, idx, parent=None, r1=None):
    """Tapered capsule between two points (fingers, limbs, poles)."""
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r if r1 is None else r1
    d = p1 - p0
    L = d.length
    bm_verts, faces = [], []
    seg, rings = 12, 6
    # build along +Z then orient
    prof = []
    for i in range(rings + 1):                      # bottom hemisphere
        a = -math.pi / 2 + (math.pi / 2) * i / rings
        prof.append((r * math.cos(a), r * math.sin(a)))
    for i in range(rings + 1):                      # top hemisphere
        a = (math.pi / 2) * i / rings
        prof.append((r1 * math.cos(a), L + r1 * math.sin(a)))
    for rad, z in prof:
        for j in range(seg):
            t = 2 * math.pi * j / seg
            bm_verts.append((rad * math.cos(t), rad * math.sin(t), z))
    nr = len(prof)
    for i in range(nr - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    o = mesh_obj(name, bm_verts, faces, mat, idx, parent=None)
    q = d.normalized().to_track_quat("Z", "Y") if L > 1e-6 else Euler().to_quaternion()
    o.matrix_world = Matrix.Translation(p0) @ q.to_matrix().to_4x4()
    smooth(o)
    if parent:
        mw = o.matrix_world.copy()
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
        o.matrix_world = mw
    return o


def mesh_obj(name, verts, faces, mat, idx, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return _finish(o, mat, idx, parent)


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


def import_model(path, mat, idx, rotz_deg=0.0, length=1.0, axis="Y", parent=None):
    """Import a third-party glTF/GLB as ONE mesh: parts joined, transforms
    baked (the glTF root carries the Y-up rotation, so world matrices are
    kept when un-parenting), rotated about Z, scaled so its extent along
    `axis` equals `length`, centred on its bounding box at the origin, given
    our greyscale material and pass index. Credit models in
    assets/models/CREDITS.md."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in ms:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        o.select_set(True)
    for o in new:                      # drop the glTF's empties / cameras
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.transform(Matrix.Rotation(math.radians(rotz_deg), 4, "Z"))
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mn, mx = co.min(0), co.max(0)
    ax = "XYZ".index(axis)
    s = length / (mx[ax] - mn[ax])
    c = Vector(((mn + mx) / 2).tolist())
    o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation(-c))
    o.data.update()
    o.name = os.path.splitext(os.path.basename(path))[0]
    o.data.materials.clear()
    smooth(o)
    return _finish(o, mat, idx, parent)


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
    return e


def displace(o, scale=0.4, strength=0.5, subdiv=0, coords="GLOBAL", kind="CLOUDS"):
    if subdiv:
        s = o.modifiers.new("sub", "SUBSURF")
        s.subdivision_type = "SIMPLE"
        s.levels = s.render_levels = subdiv
    tex = bpy.data.textures.new(o.name + "_tex", kind)
    if kind == "CLOUDS":
        tex.noise_scale = scale
        tex.noise_depth = 3
    d = o.modifiers.new("disp", "DISPLACE")
    d.texture = tex
    d.texture_coords = coords
    d.strength = strength
    return tex


def text3d(body, loc, size, mat, idx, rot=(0, 0, 0), extrude=0.02, align="CENTER",
           weight_font=FONT):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(weight_font, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    o = bpy.data.objects.new("txt", cu)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    o.data.materials.append(mat)
    o.pass_index = idx
    return o


def look_at(obj, target, roll=0.0):
    d = Vector(target) - obj.location
    q = d.to_track_quat("-Z", "Y")
    obj.rotation_euler = (q @ Euler((0, 0, roll)).to_quaternion()).to_euler()


# ----------------------------------------------------------------------------
# Render setup
# ----------------------------------------------------------------------------
def setup_render(res=(360, 480), fps=12, samples=32, world=0.12, lens=35.0,
                 sensor=36.0, clip=(0.05, 500.0), engine_bounces=4, sky_cam=None):
    """world: ambient/sky light strength. sky_cam: if given, the brightness of
    the sky as SEEN by the camera (lets the backdrop read as paper while the
    fill light stays low)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = engine_bounces
    sc.cycles.filter_width = 1.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    vl = sc.view_layers[0]
    vl.use_pass_normal = vl.use_pass_z = vl.use_pass_object_index = True
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format = "OPEN_EXR_MULTILAYER"
    s.color_depth = "32"
    s.exr_codec = "ZIP"
    w = bpy.data.worlds.new("world")
    bg = _nodes(w).nodes.get("Background")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = world
    if sky_cam is not None:
        nt = w.node_tree
        out = [n for n in nt.nodes if n.type == "OUTPUT_WORLD"][0]
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs["Strength"].default_value = sky_cam
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(bg.outputs["Background"], mix.inputs[1])
        nt.links.new(bg2.outputs["Background"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    sc.world = w
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit = "AUTO"
    cd.sensor_width = sensor
    cd.lens = lens
    cd.clip_start, cd.clip_end = clip
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def png_output(color_mode="BW"):
    """Switch the render output to plain 8-bit PNG (for TV/screen inserts)."""
    sc = bpy.context.scene
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    s.file_format = "PNG"
    s.color_mode = color_mode
    s.color_depth = "8"
    sc.view_settings.view_transform = "Standard"


def sun(direction, energy=4.0, angle_deg=0.8):
    d = Vector(direction).normalized()
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    o = bpy.data.objects.new("sun", ld)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
    return o


def area_light(loc, target, size, energy, shape="RECTANGLE", size_y=None):
    ld = bpy.data.lights.new("area", "AREA")
    ld.shape = shape
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.energy = energy
    o = bpy.data.objects.new("area", ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def point_light(loc, energy, radius=0.1):
    ld = bpy.data.lights.new("pt", "POINT")
    ld.energy = energy
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new("pt", ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def render_loop(out, frames, per_frame, tone=None, fmeta=None):
    """frames: iterable of frame numbers; per_frame(f) poses the scene.
    fmeta(f) -> dict merged into meta.json frames[f] (e.g. hero_px)."""
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    mp = os.path.join(out, "meta.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {"frames": {}}
    meta.update({"res": [sc.render.resolution_x, sc.render.resolution_y],
                 "fps": sc.render.fps})
    if tone:
        meta["tone"] = tone
    is_png = sc.render.image_settings.file_format == "PNG"
    for f in frames:
        sc.frame_set(f)
        per_frame(f)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(out, f"f_{f:04d}" + (".png" if is_png else ".exr"))
        bpy.ops.render.render(write_still=True)
        meta["frames"][str(f)] = fmeta(f) if fmeta else {}
        json.dump(meta, open(mp, "w"), indent=1)
        print(f"rendered {out} frame {f}", flush=True)


# ----------------------------------------------------------------------------
# Hero car (saloon from primitives).  Forward = +Y, origin on the ground.
# ----------------------------------------------------------------------------
def build_car(paint_value=0.7, idx=ID_HERO, interior=False):
    paint = principled("car_paint", paint_value, 0.35, coat=1.0, coat_rough=0.04)
    glass = principled("car_glass", 0.02, 0.05, coat=1.0, spec=1.0)
    tyre = principled("tyre", 0.03, 0.9)
    rim = principled("rim", 0.5, 0.3, metallic=0.8)
    head = principled("headlamp", 0.9, 0.1, emit=1.5)
    tail = principled("taillamp", 0.12, 0.2, coat=1.0)
    trim = principled("trim", 0.05, 0.5)
    plate = principled("plate", 0.85, 0.4)

    rig = empty("CarRig")
    body = box("body", (0, 0, 0.6), (1.78, 4.3, 0.6), paint, idx, bevel=0.2, seg=5,
               parent=rig)
    smooth(body)
    box("bonnet", (0, 1.35, 0.88), (1.5, 1.4, 0.08), paint, idx + 6, bevel=0.04,
        parent=rig)
    zb, zt = 0.88, 1.38
    v = [(-0.8, -1.5, zb), (0.8, -1.5, zb), (0.8, 0.95, zb), (-0.8, 0.95, zb),
         (-0.66, -1.12, zt), (0.66, -1.12, zt), (0.66, 0.28, zt), (-0.66, 0.28, zt)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3),
         (3, 7, 4, 0)]
    g = mesh_obj("glass", v, f, glass, idx + 1, parent=rig)
    b = g.modifiers.new("bevel", "BEVEL")
    b.width, b.segments = 0.05, 2
    box("roof", (0, -0.42, 1.4), (1.26, 1.32, 0.06), paint, idx + 2, bevel=0.05,
        parent=rig)
    wheels, front = [], []
    for sx in (-1, 1):
        for sy in (1.35, -1.35):
            piv = empty("pivot", (sx * 0.8, sy, 0.33), parent=rig)
            spin = empty("spin", parent=piv)
            w = cyl("tyre", (0, 0, 0), 0.33, 0.24, tyre, idx + 3, rot=(0, math.pi / 2, 0),
                    parent=spin)
            cyl("rim", (sx * 0.125, 0, 0), 0.2, 0.02, rim, idx + 8,
                rot=(0, math.pi / 2, 0), verts=7, parent=spin)
            wheels.append(spin)
            if sy > 0:
                front.append(piv)
    for sx in (-1, 1):
        box("mirror", (sx * 1.0, 0.72, 1.02), (0.2, 0.1, 0.1), paint, idx + 4,
            bevel=0.03, seg=2, parent=rig)
        box("headlamp", (sx * 0.62, 2.12, 0.7), (0.36, 0.08, 0.14), head, idx + 5,
            bevel=0.03, seg=2, parent=rig)
        box("taillamp", (sx * 0.62, -2.14, 0.76), (0.36, 0.06, 0.13), tail, idx + 5,
            bevel=0.02, seg=2, parent=rig)
    box("bumper_f", (0, 2.12, 0.44), (1.6, 0.12, 0.16), trim, idx + 7, bevel=0.04,
        seg=2, parent=rig)
    box("bumper_r", (0, -2.14, 0.44), (1.6, 0.12, 0.16), trim, idx + 7, bevel=0.04,
        seg=2, parent=rig)
    box("plate_r", (0, -2.21, 0.6), (0.52, 0.02, 0.12), plate, idx + 9, parent=rig)
    return {"rig": rig, "front": front, "wheels": wheels, "paint": paint}


def pose_car(car, x, y, z=0.0, yaw=0.0, pitch=0.0, roll=0.0, steer=0.0, spin=0.0):
    """yaw: heading (0 = +Y). pitch: nose up positive. roll: right side down +."""
    r = car["rig"]
    r.location = (x, y, z)
    r.rotation_mode = "ZXY"
    r.rotation_euler = (pitch, roll, yaw)
    for p in car["front"]:
        p.rotation_euler = (0, 0, steer)
    for w in car["wheels"]:
        w.rotation_euler = (-spin, 0, 0)


# ----------------------------------------------------------------------------
# Landscape pieces
# ----------------------------------------------------------------------------
def tree(x, y, r, idx, leaf, bark=None, z0=0.0, trunk=True):
    if trunk:
        bark = bark or principled("bark", 0.12, 0.9)
        cyl("trunk", (x, y, z0 + 2.5), r * 0.12, 5.0, bark, idx, verts=10)
    for k in range(rng.randint(3, 5)):
        rr = r * rng.uniform(0.55, 0.8)
        o = sphere("canopy", (x + rng.uniform(-r, r) * 0.45, y + rng.uniform(-r, r) * 0.45,
                              z0 + rng.uniform(5.5, 7.5)), rr, leaf, idx,
                   scale=(1, 1, 0.8), subdiv=4)
        displace(o, scale=rng.uniform(0.3, 0.45), strength=1.3)
    return idx


def hedge(x0, x1, y0, y1, h, mat, idx=ID_ORGANIC + 19):
    o = box("hedge", ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h), mat, idx)
    displace(o, scale=0.25, strength=0.25, subdiv=4)
    return o


def straight_road(y0, y1, lanes=2, lane_w=3.25, dash=(3.0, 6.0), edge_lines=True,
                  verge_w=30.0, asphalt=None, grass=None, x=0.0):
    """Two-lane country road along +Y centred on x; returns materials dict."""
    asphalt = asphalt or noisy("asphalt", 0.06, 0.13, scale=60, detail=10,
                               macro=(0.8, 1.15), macro_scale=0.15, rough=0.9)
    paint = noisy("road_paint", 0.6, 0.82, scale=25, rough=0.6, macro=(0.9, 1.0))
    grass = grass or noisy("grass", 0.08, 0.3, scale=14, detail=12, macro=(0.55, 1.2),
                           macro_scale=0.3)
    W = lanes * lane_w
    L, yc = y1 - y0, (y0 + y1) / 2
    box("road", (x, yc, -0.05), (W, L, 0.1), asphalt, ID_GROUND)
    if edge_lines:
        for sx in (-1, 1):
            box("edge", (x + sx * (W / 2 - 0.2), yc, 0.003), (0.1, L, 0.004), paint,
                ID_GROUND)
    y = y0
    while y < y1:
        box("dash", (x, y + dash[0] / 2, 0.003), (0.12, dash[0], 0.004), paint, ID_GROUND)
        y += dash[0] + dash[1]
    for sx in (-1, 1):
        box("verge", (x + sx * (W / 2 + verge_w / 2), yc, -0.02), (verge_w, L, 0.1), grass,
            ID_GROUND)
    return {"asphalt": asphalt, "paint": paint, "grass": grass, "width": W}


# ----------------------------------------------------------------------------
# Flag (Stars and Stripes, rendered in greyscale values)
# ----------------------------------------------------------------------------
def flag_image(path, w=950, h=500):
    """Greyscale US flag: red stripes -> dark, white -> light, canton -> darkest,
    stars -> light. Values chosen to sit in different dither bands."""
    from PIL import Image, ImageDraw
    red, white, blue, star = 70, 235, 25, 240
    im = Image.new("L", (w, h), white)
    d = ImageDraw.Draw(im)
    sh = h / 13
    for i in range(13):
        if i % 2 == 0:
            d.rectangle([0, round(i * sh), w, round((i + 1) * sh) - 1], fill=red)
    cw, ch = round(w * 0.4), round(sh * 7)
    d.rectangle([0, 0, cw, ch], fill=blue)
    R = ch / 9 / 2 * 0.62

    def star_pts(cx, cy, r):
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.38
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        return pts
    for row in range(9):
        n = 6 if row % 2 == 0 else 5
        for c in range(n):
            cx = cw / 12 * (2 * c + 1 + (0 if row % 2 == 0 else 1))
            cy = ch / 10 * (row + 1)
            d.polygon(star_pts(cx, cy, R), fill=star)
    im.save(path)
    return path


class Flag:
    """Waving cloth: a subdivided grid whose vertices are driven per frame by
    travelling waves (amplitude grows away from the pole). Deterministic."""

    def __init__(self, img_path, width=1.9, height=1.0, nu=48, nv=24, idx=ID_PROP + 10,
                 parent=None, emit=0.0):
        self.w, self.h, self.nu, self.nv = width, height, nu, nv
        verts, faces, uvs = [], [], []
        for j in range(nv + 1):
            for i in range(nu + 1):
                verts.append((i / nu * width, 0.0, -j / nv * height))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                faces.append((a, a + 1, a + nu + 2, a + nu + 1))
        mat, _ = image_mat("flag", img_path, emit=emit, rough=0.85)
        self.obj = mesh_obj("flag", verts, faces, mat, idx, parent=parent)
        uv = self.obj.data.uv_layers.new(name="UV")
        for poly in self.obj.data.polygons:
            for li in poly.loop_indices:
                vi = self.obj.data.loops[li].vertex_index
                i, j = vi % (nu + 1), vi // (nu + 1)
                uv.data[li].uv = (i / nu, 1 - j / nv)
        smooth(self.obj)
        s = self.obj.modifiers.new("solid", "SOLIDIFY")
        s.thickness = 0.004
        self.rest = np.array([v.co[:] for v in self.obj.data.vertices])

    def wave(self, t, amp=0.12, speed=5.0, k=7.0, droop=0.0, gust=1.0):
        """amp: wave height at the free edge (in flag heights); droop 0..1
        (1 = hanging limp along the pole)."""
        r = self.rest
        u = r[:, 0] / self.w
        v = -r[:, 2] / self.h
        ph = k * u - speed * t + 0.8 * v
        a = amp * self.h * gust * (0.15 + u) * (1 - droop)
        y = a * np.sin(ph) + 0.35 * a * np.sin(2.3 * ph + 1.1)
        # cloth shortens when it ripples, and sags with gravity at low wind
        x = r[:, 0] * (1 - 0.06 * gust * (1 - droop)) * (1 - 0.82 * droop)
        z = r[:, 2] - droop * u * self.w * 0.95 - 0.04 * u * self.h * (1 - droop)
        y = y + droop * 0.05 * np.sin(6 * v + t)
        co = np.stack([x, y, z], 1).astype(np.float32).ravel()
        self.obj.data.vertices.foreach_set("co", co)
        self.obj.data.update()
