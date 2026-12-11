"""
SHOT 011 (3D) — the Tíogar Ceilteach tee as a hollow 3D shirt, turning.

The garment is the human3d top shell (sleeves posed out at ~45 deg like the
product photos), baked to a static mesh with the body removed: a hollow
shell with an open collar, cuffs and hem. Loosened into a relaxed tee, given
fabric thickness. The user's front photo is projected onto the front faces
and the back photo onto the back faces (planar, aligned on the torso), so the
print sits where it does on the real shirt. Rendered NOT dithered with a
transparent film and a shadow-catcher wall; make.py composites it onto
paper with the caption and footnote.

    python3 tee3d.py --out <png_dir> [--frames a-b | 1,40,60] [--samples 48]
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import lib3d as L  # noqa: E402
import human3d as H  # noqa: E402
from mathutils import Vector  # noqa: E402
import bmesh  # noqa: E402  (needs bpy loaded first)

bpy = L.bpy
sys.path.insert(0, HERE)
from make import angle, FPS, NF  # noqa: E402

IMG = {"front": os.path.join(ROOT, "assets", "images", "tee_front.webp"),
       "back": os.path.join(ROOT, "assets", "images", "tee_back.webp")}
# torso of the garment in the 1500x2000 photos: side seams (x) and collar top / hem (y)
PHOTO = {"front": (355, 1144, 291, 1712), "back": (351, 1150, 288, 1714)}
RES = (810, 1080)            # rendered, then upscaled to 1080x1440 in make.py


def build_shirt():
    fabric = L.principled("tmp", 0.9, 0.9)
    man = H.Human(outfit={"mats": {"top": fabric}, "sleeve": 0.4, "belt": 0.505, "collar": 0.815},
                  level=1, skin=0.5)
    man.place((0, 0, 0), 0.0)
    tg = {}
    for s, sx in (("l", 1), ("r", -1)):
        sh = man.joint("upper_arm_" + s)
        tg["hand_" + s] = sh + Vector((sx * 0.6 * math.cos(0.8), 0.0, -0.6 * math.sin(0.8)))
        tg["elbow_" + s] = sh + Vector((sx * 0.3, 0.5, -0.3))
    man.pose(**tg)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    src = man.parts["top"]
    me = bpy.data.meshes.new_from_object(src.evaluated_get(dg))
    shirt = bpy.data.objects.new("tee", me)
    bpy.context.scene.collection.objects.link(shirt)
    for o in list(bpy.data.objects):
        if o is not shirt and o.type in ("MESH", "ARMATURE", "EMPTY"):
            bpy.data.objects.remove(o, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(me)
    # a boxier, longer tee: extend the hem straight down with a slight flare
    zmin = min(v.co.z for v in bm.verts)
    hem = [e for e in bm.edges if e.is_boundary and all(v.co.z < zmin + 0.04 for v in e.verts)]
    for step in range(3):
        r = bmesh.ops.extrude_edge_only(bm, edges=hem)
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        for v in nv:
            v.co.z -= 0.035
            v.co.x *= 1.012
            v.co.y = v.co.y * 1.01 + 0.0
        hem = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge) and g.is_boundary]
    # loosen: relax the anatomy out of the shell, then puff it out a little
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(50):
        bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in inner:
        v.co += v.normal * 0.016
    # boxy cut: straighten the torso sides below the armpits to the chest width
    co = np.array([v.co[:] for v in bm.verts])
    zs = co[:, 2]
    z_lo, z_hi = zs.min(), zs.max()
    torso = np.abs(co[:, 0]) < 0.26
    z_arm = z_lo + 0.62 * (z_hi - z_lo)
    chest = torso & (np.abs(zs - z_arm) < 0.03)
    w_chest = np.abs(co[chest, 0]).max()
    bins = np.linspace(z_lo, z_arm, 24)
    for v in bm.verts:
        if v.co.z < z_arm and abs(v.co.x) < 0.26:
            k = np.searchsorted(bins, v.co.z)
            sel = torso & (np.abs(zs - v.co.z) < 0.02)
            hw = np.abs(co[sel, 0]).max() if sel.any() else w_chest
            v.co.x *= 1 + (w_chest / max(hw, 1e-3) - 1) * 0.9
    # smooth every open edge (collar, cuffs, hem) along itself: clean curves
    loops = [v for v in bm.verts if v.is_boundary]
    for _ in range(40):
        new = {}
        for v in loops:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                new[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
        for v, c in new.items():
            v.co = c
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    # centre on the torso
    co = np.array([v.co[:] for v in me.vertices])
    c = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, np.median(co[:, 1]), (co[:, 2].min() + co[:, 2].max()) / 2))
    for v in me.vertices:
        v.co -= c
    return shirt


def project_uvs(shirt):
    me = shirt.data
    co = np.array([v.co[:] for v in me.vertices])
    band = (np.abs(co[:, 2] - (co[:, 2].min() + 0.3 * np.ptp(co[:, 2]))) < 0.03) & (np.abs(co[:, 0]) < 0.3)
    xl, xr = co[band, 0].min(), co[band, 0].max()           # torso sides, below the sleeves
    ztop = co[np.abs(co[:, 0]) < 0.12, 2].max()              # shoulder line by the collar
    zhem = co[:, 2].min()
    uv = me.uv_layers.new(name="photo")
    me.materials.clear()
    for k in ("front", "back"):
        me.materials.append(fabric_mat(k))
    for p in me.polygons:
        side = "front" if p.normal.y < 0 else "back"
        p.material_index = 0 if side == "front" else 1
        x0, x1, y0, y1 = PHOTO[side]
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            fx = (v.x - xl) / (xr - xl)
            fx = min(max(fx, 0.03), 0.97)       # side seams: stay on plain fabric, not the photo's outline
            if side == "back":
                fx = 1 - fx                                   # seen from behind
            px = x0 + fx * (x1 - x0)
            py = y0 + (ztop - v.z) / (ztop - zhem) * (y1 - y0)
            uv.data[li].uv = (px / 1500, 1 - py / 2000)
    print("torso", round(xl, 3), round(xr, 3), "z", round(zhem, 3), round(ztop, 3))


def fabric_mat(side):
    m = bpy.data.materials.new("tee_" + side)
    nt = m.node_tree
    n = nt.nodes
    b = n.get("Principled BSDF")
    b.inputs["Roughness"].default_value = 0.95
    if "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = 0.4
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(IMG[side])
    tex.extension = "CLIP"
    uvn = n.new("ShaderNodeUVMap")
    uvn.uv_map = "photo"
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    cloth = (0.93, 0.93, 0.92, 1)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = cloth
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Factor"])
    nt.links.new(tex.outputs["Color"], mix.inputs["B"])
    # inside of the shirt: plain, a touch darker
    geo = n.new("ShaderNodeNewGeometry")
    mix2 = n.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    nt.links.new(geo.outputs["Backfacing"], mix2.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], mix2.inputs["A"])
    mix2.inputs["B"].default_value = (0.78, 0.78, 0.77, 1)
    nt.links.new(mix2.outputs["Result"], b.inputs["Base Color"])
    return m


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
    L.reset(3)
    cam = L.setup_render(res=RES, fps=FPS, samples=a.samples, world=0.22, lens=128, clip=(0.1, 50))
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    vl = sc.view_layers[0]
    vl.use_pass_normal = vl.use_pass_z = vl.use_pass_object_index = False
    s = sc.render.image_settings
    if hasattr(s, "media_type"):
        s.media_type = "IMAGE"
    s.file_format = "PNG"
    s.color_mode = "RGBA"
    s.color_depth = "8"
    shirt = build_shirt()
    project_uvs(shirt)
    so = shirt.modifiers.new("cloth", "SOLIDIFY")
    so.thickness, so.offset = 0.004, -1.0
    pivot = L.empty("pivot")
    shirt.parent = pivot
    L.area_light((-1.8, -3.0, 1.8), (0, 0, 0), 1.6, 160.0)       # soft key, front-left high
    L.area_light((2.4, -2.0, 0.2), (0, 0, 0), 2.0, 45.0)          # fill
    L.area_light((0.0, 2.0, 2.2), (0, 0, 0.3), 1.0, 70.0)         # back/top rim
    cam.location = (0, -5.2, 0.05)
    L.look_at(cam, (0, 0, 0.05))
    cam.data.shift_y = 0.09

    def pose(f):
        t = (f - 1) / FPS
        sway = 7.0 * math.sin(t * 2 * math.pi / 4.2)
        pivot.rotation_euler = (math.radians(1.5 * math.sin(t * 2 * math.pi / 3.3)), 0,
                                math.radians(angle(t) + sway))
        pivot.location = (0, 0, 0.012 * math.sin(t * 2 * math.pi / 3.1))
    os.makedirs(a.out, exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        pose(f)
        sc.render.filepath = os.path.join(a.out, f"r_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", f, flush=True)


if __name__ == "__main__":
    main()
