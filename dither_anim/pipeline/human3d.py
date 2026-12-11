"""
human3d — a posable, clothed man for the dithered series.

Source mesh: "GEO-body_male_realistic" from Blender Studio's Human Base
Meshes bundle (CC0), https://download.blender.org/demo/asset-bundles/human-base-meshes/
Kept at assets/models/human_base_male.blend (just the body + eyes).

The mesh ships unrigged in an A-pose facing -Y. We:
  1. apply its multires at a chosen level,
  2. measure joint positions from the mesh itself (slice centroids, arm PCA),
  3. build an armature, skin it with bone-heat automatic weights,
  4. grow clothing as offset shells of body regions (they share the skin
     weights, so they deform with it), and delete the skin they cover,
  5. drive it with IK targets for hands and feet plus FK rotations for the
     spine, neck and head.

Usage:
    man = Human(outfit={...}, level=1)
    man.place((x, y, 0), yaw)                    # armature object transform
    man.pose(hips=(dx, dy, dz), hips_rot=(rx, ry, rz), spine=(rx, rz), chest=..., neck=..., head=...,
             hand_l=(x, y, z), hand_r=..., foot_l=..., foot_r=...,
             elbow_l=(x, y, z) ...)                # world-space targets and poles
Facing: the man faces -Y of his armature object, so yaw=0 faces -Y; yaw=pi faces +Y.
"""
import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "..", "assets", "models", "human_base_male.blend")
SRC_NAME = "GEO-body_male_realistic"
HEIGHT = 1.78


def _mat(name, base, rough=0.7, noise=None):
    import lib3d as L
    if noise:
        lo, hi, sc = noise
        return L.noisy(name, lo, hi, scale=sc, rough=rough, macro=(0.92, 1.05))
    return L.principled(name, base, rough)


def _load_body(level):
    with bpy.data.libraries.load(ASSET) as (fr, to):
        to.objects = [n for n in fr.objects if n.startswith(SRC_NAME)]
    body = None
    eyes = []
    for o in to.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.name.startswith(SRC_NAME + ".eye") or ".eye" in o.name:
            eyes.append(o)
        elif o.type == "MESH":
            body = o
    body.location = (0, 0, 0)
    bpy.context.view_layer.update()
    for m in list(body.modifiers):
        if m.type == "MULTIRES":
            m.levels = m.render_levels = level
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    for m in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    # eyes: keep world placement, unparent, then everything to 1.78 m
    for e in eyes:
        mw = e.matrix_world.copy()
        e.parent = None
        e.matrix_world = mw
    s = HEIGHT / body.dimensions.z
    for o in [body] + eyes:
        o.data = o.data.copy()
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(Matrix.Scale(s, 4))
    return body, eyes


def _co(body):
    co = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _joints(co):
    """Joint positions measured from the A-pose mesh (character's left = +X)."""
    H = co[:, 2].max()
    J = {}

    def centroid(mask):
        return Vector(co[mask].mean(0).tolist())

    def zslice(z, xsel, w=0.012):
        m = (abs(co[:, 2] - z) < w) & xsel
        return centroid(m)

    mid = abs(co[:, 0]) < 0.06
    J["hips"] = zslice(0.53 * H, mid)
    J["spine"] = zslice(0.60 * H, mid)
    J["chest"] = zslice(0.70 * H, mid)
    J["neck"] = zslice(0.825 * H, mid)
    J["head"] = zslice(0.87 * H, mid)
    J["head_top"] = Vector((J["head"].x, J["head"].y, H))
    for side, sx in (("l", 1), ("r", -1)):
        leg = (co[:, 0] * sx > 0.02) & (co[:, 0] * sx < 0.2)
        J["thigh_" + side] = zslice(0.50 * H, leg)
        J["thigh_" + side].x = sx * 0.095 * H / 1.78
        J["shin_" + side] = zslice(0.285 * H, leg)
        ank = zslice(0.05 * H, leg)
        J["foot_" + side] = ank
        toe_m = (co[:, 0] * sx > 0.02) & (co[:, 2] < 0.04 * H)
        toe = co[toe_m][np.argmin(co[toe_m][:, 1])]
        J["toe_" + side] = Vector((toe[0] * 0.8 + ank.x * 0.2, toe[1] + 0.03, 0.025))
        J["foot_" + side] = Vector((ank.x, ank.y + 0.01, ank.z + 0.02))
        # arm: PCA on the hanging arm, from the shoulder outwards
        arm_m = (co[:, 0] * sx > 0.22 * H / 1.78) & (co[:, 2] > 0.42 * H)
        pts = co[arm_m]
        c = pts.mean(0)
        u, s, vt = np.linalg.svd(pts - c)
        d = vt[0]
        if d[2] > 0:
            d = -d                               # point down the arm
        sh = Vector((sx * 0.19 * H / 1.78, J["chest"].y + 0.0, 0.815 * H))
        tip_t = ((pts - np.array(sh)) @ d).max()
        dv = Vector(d.tolist())

        def along(t):
            p = sh + dv * t
            m = arm_m & (abs((co - np.array(p)) @ d) < 0.015)
            return centroid(m) if m.sum() > 5 else p
        J["clav_" + side] = Vector((sx * 0.02, J["chest"].y + 0.01, 0.80 * H))
        J["upper_arm_" + side] = sh
        J["forearm_" + side] = along(tip_t * 0.43)
        J["hand_" + side] = along(tip_t * 0.79)
        J["hand_tip_" + side] = sh + dv * tip_t
    return J


BONES = [  # name, head joint, tail joint, parent
    ("hips", "hips", "spine", None),
    ("spine", "spine", "chest", "hips"),
    ("chest", "chest", "neck", "spine"),
    ("neck", "neck", "head", "chest"),
    ("head", "head", "head_top", "neck"),
]
for _s in ("l", "r"):
    BONES += [
        ("clav_" + _s, "clav_" + _s, "upper_arm_" + _s, "chest"),
        ("upper_arm_" + _s, "upper_arm_" + _s, "forearm_" + _s, "clav_" + _s),
        ("forearm_" + _s, "forearm_" + _s, "hand_" + _s, "upper_arm_" + _s),
        ("hand_" + _s, "hand_" + _s, "hand_tip_" + _s, "forearm_" + _s),
        ("thigh_" + _s, "thigh_" + _s, "shin_" + _s, "hips"),
        ("shin_" + _s, "shin_" + _s, "foot_" + _s, "thigh_" + _s),
        ("foot_" + _s, "foot_" + _s, "toe_" + _s, "shin_" + _s),
    ]


def _armature(J):
    ad = bpy.data.armatures.new("ManRig")
    arm = bpy.data.objects.new("ManRig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones
    # the rest legs are almost dead straight, which leaves the IK solver free
    # to bend a knee backwards (then the pole twists the leg 180 deg to bring
    # it forward). A small forward pre-bend at the knee fixes the bend direction.
    J = dict(J)
    for s_ in ("l", "r"):
        J["shin_" + s_] = J["shin_" + s_] + Vector((0, -0.035, 0))
    for name, h, t, par in BONES:
        b = eb.new(name)
        b.head, b.tail = J[h], J[t]
        if par:
            b.parent = eb[par]
            b.use_connect = name.startswith(("forearm", "hand", "shin", "foot", "upper_arm"))
        # rolls so local X is the hinge axis (world X) for limbs and spine
        if name.startswith(("thigh", "shin")):
            # Z axis BEHIND the leg: with the IK pole angle at -90 deg the knee
            # then bends toward its pole with no thigh twist (a Z-forward roll
            # needs the leg twisted 180 deg to bend forward)
            b.align_roll(Vector((0, 1, 0)))
        elif name.startswith(("upper_arm", "forearm", "hand", "clav", "foot")):
            b.align_roll(Vector((0, 0, 1)))
        else:
            b.align_roll(Vector((0, -1, 0)))
    # thigh heads are not connected to hips tail: fine
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def _skin(body, arm):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    if len(body.vertex_groups) < len(BONES) - 2:
        raise RuntimeError("bone heat weighting failed")


def _regions(co, J, outfit, armish=None):
    """Boolean masks per clothing piece over the body's vertices."""
    H = co[:, 2].max()
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    masks = {}
    # arm parameter along each arm (0 at shoulder, 1 at wrist)
    arm_t = np.full(len(co), -1.0)
    arm_side = np.zeros(len(co), int)
    for side, sx in (("l", 1), ("r", -1)):
        sh = np.array(J["upper_arm_" + side])
        wr = np.array(J["hand_" + side])
        d = wr - sh
        t = (co - sh) @ d / (d @ d)
        perp = np.linalg.norm((co - sh) - np.outer(t, d), axis=1)
        on = (x * sx > 0.13 * H / 1.78) & (t > -0.15) & (t < 1.45) & (perp < 0.1 * H / 1.78)
        arm_t = np.where(on, t, arm_t)
        arm_side = np.where(on, sx, arm_side)
    is_arm = arm_t > -0.5
    sleeve_frac = outfit.get("sleeve", 0.97)
    beyond = np.zeros(len(co), bool)          # past the cuff plane, however far off-axis
    for side, sx in (("l", 1), ("r", -1)):
        sh = np.array(J["upper_arm_" + side])
        d = np.array(J["hand_" + side]) - sh
        t = (co - sh) @ d / (d @ d)
        perp = np.linalg.norm((co - sh) - np.outer(t, d), axis=1)
        beyond |= (x * sx > 0.13 * H / 1.78) & (t >= sleeve_frac) & (t < 1.6) & (perp < 0.16 * H / 1.78)
    if armish is not None:
        beyond &= armish                       # only skin that moves with the arm
    core = (np.abs(x) < 0.27 * H / 1.78) & ~is_arm
    belt = outfit.get("belt", 0.565) * H
    top = outfit.get("collar", 0.81) * H
    sleeve = outfit.get("sleeve", 0.97)          # fraction of the way to the wrist
    collar = top + np.maximum(0.0, np.abs(x) - 0.06) * 1.1       # rises over the shoulders
    band = (z < collar) & ~(is_arm & (arm_t >= sleeve)) & ~beyond
    torso = band & (z > belt - 0.02 * H)
    masks["top"] = torso | (is_arm & (arm_t < sleeve))
    # generous version: the shell is grown past the hems, then cut by planes
    masks["top_cut"] = (band & (z > belt - 0.06 * H)) | (is_arm & (arm_t < sleeve + 0.12))
    masks["top_cut"] &= ~(~is_arm & (np.abs(x) > 0.3 * H / 1.78) & (z < belt))   # never the hands
    masks["sleeve_t"] = sleeve
    masks["belt_z"] = belt
    masks["collar_z"] = top
    masks["arm"] = is_arm
    masks["arm_t"], masks["arm_side"] = arm_t, arm_side
    hem = outfit.get("hem", 0.07) * H
    masks["bottom"] = core & (z <= belt + 0.01 * H) & (z > hem)
    masks["bottom_cut"] = core & (z <= belt + 0.01 * H) & (z > hem - 0.03 * H)
    masks["hem_z"] = hem
    masks["shoes"] = core & (z <= hem + 0.012 * H)
    # anatomy that cloth hides outright (never left as skin under a shell)
    masks["groin"] = (np.abs(x) < 0.085) & (z > 0.44 * H) & (z < 0.56 * H) & (y < 0.03)
    belly = (np.abs(x) < 0.03) & (z > 0.57 * H) & (z < 0.59 * H)
    masks["groin_y"] = float(y[belly].min()) + 0.012 if belly.any() else -0.1
    masks["groin_soft"] = (np.abs(x) < 0.11) & (z > 0.42 * H) & (z < 0.58 * H) & (y < 0.04)
    head_c = np.array(J["head"])
    # scalp: everything above the hairline, plus the back and sides of the
    # head down to the nape / above the ears
    hair = (z > 0.962 * H) | ((y > head_c[1] + 0.045) & (z > 0.885 * H)) \
        | ((abs(x) > 0.055) & (y > head_c[1] + 0.0) & (z > 0.93 * H))
    masks["hair"] = hair & (abs(x) < 0.12)
    return masks


def _dominant_groups(bm, body):
    """Per bmesh vert: the name of its strongest deform group."""
    dl = bm.verts.layers.deform.active
    names = {vg.index: vg.name for vg in body.vertex_groups}
    out = {}
    for v in bm.verts:
        d = v[dl] if dl is not None else {}
        out[v] = names[max(d.keys(), key=lambda k: d[k])] if len(d) else ""
    return out


def _plane_cut(bm, body, point, normal, groups):
    """Bisect the faces owned by `groups` with a plane and delete the part on
    the +normal side: a straight hem instead of a jagged edge-loop."""
    point, normal = Vector(point), Vector(normal).normalized()
    dom = _dominant_groups(bm, body)

    def owned(f):
        return sum(dom.get(v, "").startswith(groups) for v in f.verts) * 2 > len(f.verts)
    faces = [f for f in bm.faces if owned(f)]
    if not faces:
        return
    verts = list({v for f in faces for v in f.verts})
    edges = list({e for f in faces for e in f.edges})
    bmesh.ops.bisect_plane(bm, geom=verts + edges + faces, plane_co=point, plane_no=normal, dist=1e-6)
    dom = _dominant_groups(bm, body)
    kill = [f for f in bm.faces if owned(f) and (f.calc_center_median() - point).dot(normal) > 1e-6]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")


def _shell(body, mask, name, offset, mat, idx, arm, noise_amp=0.0, smooth=0, relax=0,
           fill_box=None, pinned=None, sleeve_info=None, cuts=(), flatten=None):
    """Duplicate the faces whose verts are all in mask, push them out along
    the normals, keep skin weights, add the armature modifier."""
    me = body.data.copy()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for vg in body.vertex_groups:
        o.vertex_groups.new(name=vg.name)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    pin = bm.verts.layers.int.new("pin")
    if pinned is not None:
        for v in bm.verts:
            v[pin] = int(pinned[v.index])
    flat = bm.verts.layers.int.new("flat")
    if flatten is not None:
        for v in bm.verts:
            v[flat] = int(flatten[0][v.index])
    if sleeve_info is not None:
        # sleeves follow the upper arm: blend weights from the shoulder's
        # (chest/clavicle) toward upper_arm over the first quarter of the arm
        arm_t, arm_side = sleeve_info
        dl = bm.verts.layers.deform.verify()
        gi = {sx: body.vertex_groups["upper_arm_" + s].index for s, sx in (("l", 1), ("r", -1))}
        for v in bm.verts:
            t = arm_t[v.index]
            if t < -0.5:
                continue
            w = min(max((t - 0.0) / 0.3, 0.0), 1.0)
            w = w * w * (3 - 2 * w)
            if w <= 0:
                continue
            d = v[dl]
            fa = gi[int(arm_side[v.index])]
            if t < 0.95:
                for k in list(d.keys()):
                    if k != fa and not body.vertex_groups[k].name.startswith(("forearm", "hand")):
                        d[k] = d[k] * (1 - w)
                d[fa] = d.get(fa, 0.0) * (1 - w) + w
    kill = [f for f in bm.faces if not all(mask[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    if flatten is not None:
        # cloth hides anatomy: nothing in the region may stand proud of the belly
        fmask, ymin = flatten
        for v in bm.verts:
            if v[flat] and v.co.y < ymin:
                v.co.y = ymin
    for point, normal, groups in cuts:
        _plane_cut(bm, body, point, normal, groups)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.edges.index_update()
    # close small interior holes (e.g. where anatomy was masked out), keep the
    # real openings (waist, cuffs, collar)
    if fill_box is not None:
        seen = set()
        for e in [e for e in bm.edges if e.is_boundary]:
            if e.index in seen:
                continue
            loop, stack = [], [e]
            while stack:
                f = stack.pop()
                if f.index in seen:
                    continue
                seen.add(f.index)
                loop.append(f)
                for v in f.verts:
                    stack += [g for g in v.link_edges if g.is_boundary and g.index not in seen]
            c = sum((v.co for f in loop for v in f.verts), Vector()) / (2 * len(loop))
            (x0, x1), (y0, y1), (z0, z1) = fill_box
            if x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z < z1:
                bmesh.ops.holes_fill(bm, edges=loop, sides=0)
    bm.edges.index_update()
    # cloth hides anatomy: relax the rest shape (boundary pinned), then push
    # out along the relaxed normals
    inner = [v for v in bm.verts if not v.is_boundary and not v[pin]
             and not any(n[pin] for e in v.link_edges for n in e.verts)]
    for _ in range(relax):
        bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True,
                              use_axis_z=True)
    bm.normal_update()
    rng = np.random.default_rng(len(name))
    for v in bm.verts:
        v.co += v.normal * (offset + noise_amp * rng.random())
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o.pass_index = idx
    o.parent = arm
    mod = o.modifiers.new("arm", "ARMATURE")
    mod.object = arm
    if smooth:
        # cloth hides anatomy: smooth the deformed shell
        sm = o.modifiers.new("drape", "SMOOTH")
        sm.factor, sm.iterations = 1.0, smooth
    return o


def _delete_covered(body, mask):
    me = body.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    kill = [f for f in bm.faces if all(mask[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()


class Human:
    def __init__(self, outfit=None, level=1, idx=120, skin=0.55):
        import lib3d as L
        outfit = outfit or {}
        body, eyes = _load_body(level)
        co = _co(body)
        J = _joints(co)
        self.J = J
        arm = _armature(J)
        _skin(body, arm)
        self.arm, self.body = arm, body
        armish = np.zeros(len(co), bool)
        gname = {vg.index: vg.name for vg in body.vertex_groups}
        for v in body.data.vertices:
            if len(v.groups):
                g = max(v.groups, key=lambda e: e.weight)
                armish[v.index] = gname[g.group].startswith(("upper_arm", "forearm", "hand"))
        masks = _regions(co, J, outfit, armish)
        mats = outfit.get("mats", {})
        self.parts = {}
        spec = [("top", 0.028, 0.0), ("bottom", 0.022, 0.0), ("shoes", 0.02, 0.0),
                ("hair", 0.007, 0.004)]
        for k, (key, off, na) in enumerate(spec):
            m = mats.get(key)
            if m is None:
                continue
            cuts, flatten = [], None
            shell_mask = masks[key]
            torso_groups = ("hips", "spine", "chest", "thigh")
            if key == "top":
                shell_mask = masks["top_cut"]
                for s_ in ("l", "r"):
                    sh, wr = J["upper_arm_" + s_], J["hand_" + s_]
                    cuts.append((sh + (wr - sh) * masks["sleeve_t"], wr - sh,
                                 ("upper_arm_" + s_, "forearm_" + s_, "hand_" + s_)))
                cuts.append(((0, 0, masks["belt_z"] - 0.02 * HEIGHT), (0, 0, -1), torso_groups))
            elif key == "bottom":
                shell_mask = masks["bottom_cut"] | masks["groin"]
                cuts.append(((0, 0, masks["hem_z"]), (0, 0, -1), ("shin", "foot")))
                flatten = (masks["groin_soft"], masks["groin_y"])
            self.parts[key] = _shell(body, shell_mask, "man_" + key, off, m, idx + 2 + k, arm, na,
                                     cuts=cuts, flatten=flatten,
                                     smooth={"top": 2, "bottom": 2, "shoes": 2, "hair": 2}[key],
                                     relax={"top": 10, "bottom": 6, "shoes": 6, "hair": 4}[key],
                                     fill_box=((-0.12, 0.12), (-0.2, 0.08), (0.7, 1.05))
                                     if key == "bottom" else None,
                                     pinned=masks["arm"],
                                     sleeve_info=None
                                     if key == "top" else None)
        cover = np.zeros(len(co), bool)
        for key in ("top", "bottom", "shoes"):
            if key in self.parts:
                cover |= masks[key]
        # keep a 1-ring of skin under shell edges (no gaps): erode the cover mask
        cover = self._erode(body, cover)
        if "bottom" in self.parts:
            cover |= masks["groin"]
        _delete_covered(body, cover)
        skin_m = outfit.get("skin_mat") or L.principled("skin", skin, 0.55)
        body.data.materials.clear()
        body.data.materials.append(skin_m)
        for p in body.data.polygons:
            p.use_smooth = True
        body.pass_index = idx
        eye_m = L.principled("eye", 0.08, 0.2, coat=1.0)
        hb = arm.data.bones["head"]
        for e in eyes:
            e.data.materials.clear()
            e.data.materials.append(eye_m)
            e.pass_index = idx + 1
            mw = e.matrix_world.copy()
            e.parent = arm
            e.parent_type = "BONE"
            e.parent_bone = "head"
            bpy.context.view_layer.update()
            e.matrix_world = mw
        del hb
        self.eyes = eyes
        self._ik()

    def _erode(self, body, mask):
        me = body.data
        bad = np.zeros(len(mask), bool)
        for e in me.edges:
            a, b = e.vertices
            if mask[a] != mask[b]:
                bad[a] = bad[b] = True
        return mask & ~bad

    def _ik(self):
        import lib3d as L
        arm = self.arm
        self.targets = {}
        bpy.context.view_layer.update()
        for side in ("l", "r"):
            for limb, bone, chain, pole_bone in (("hand", "forearm_" + side, 2, "upper_arm_" + side),
                                                 ("foot", "shin_" + side, 2, "thigh_" + side)):
                t = L.empty(f"{limb}_{side}_target")
                p = L.empty(f"{limb}_{side}_pole")
                pb = arm.pose.bones[bone]
                c = pb.constraints.new("IK")
                c.target = t
                c.pole_target = p
                c.chain_count = chain
                # mirrored per side (measured: these give zero thigh / upper-arm twist)
                c.pole_angle = math.radians((180 if side == "l" else 0) if limb == "hand"
                                            else (-85 if side == "l" else -95))
                self.targets[f"{limb}_{side}"] = t
                self.targets[f"{'elbow' if limb == 'hand' else 'knee'}_{side}"] = p
                c.influence = 1.0
        self.reset_targets()

    def reset_targets(self):
        """Put IK targets on the rest pose (arms hanging, feet planted)."""
        mw = self.arm.matrix_world
        J = self.J
        for side, sx in (("l", 1), ("r", -1)):
            self.targets["hand_" + side].location = mw @ J["hand_" + side]
            self.targets["elbow_" + side].location = mw @ (J["forearm_" + side] + Vector((0, 0.5, 0)))
            self.targets["foot_" + side].location = mw @ J["foot_" + side]
            self.targets["knee_" + side].location = mw @ (J["shin_" + side] + Vector((0, -0.5, 0)))

    def place(self, loc, yaw=0.0):
        self.base = Vector(loc)
        self.yaw = yaw
        self.arm.location = loc
        self.arm.rotation_euler = (0, 0, yaw)
        bpy.context.view_layer.update()

    def joint(self, bone, tail=False):
        """World position of a bone's head (or tail) in the evaluated pose."""
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = self.arm.evaluated_get(dg)
        pb = ev.pose.bones[bone]
        return ev.matrix_world @ (pb.tail if tail else pb.head)

    def local(self, p):
        """Armature-local point -> world (to author targets relative to the man)."""
        return self.arm.matrix_world @ Vector(p)

    def pose(self, hips=(0, 0, 0), hips_rot=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0),
             neck=(0, 0, 0), head=(0, 0, 0), feet_rot=None, **targets):
        """hips: offset (armature-local metres). *_rot / spine...: euler in the
        bone's local frame (X = bend forward(+)/back, Y = twist, Z = side lean).
        targets: hand_l/hand_r/foot_l/foot_r and elbow_*/knee_* pole positions
        in WORLD space."""
        pb = self.arm.pose.bones
        # body translation moves the whole rig (IK targets are world-space,
        # so planted hands/feet stay put)
        base = getattr(self, "base", Vector((0, 0, 0)))
        yaw = getattr(self, "yaw", 0.0)
        self.arm.location = base + Matrix.Rotation(yaw, 3, "Z") @ Vector(hips)
        self.arm.rotation_euler = (0, 0, yaw)
        for n, r in (("hips", hips_rot), ("spine", spine), ("chest", chest), ("neck", neck),
                     ("head", head)):
            pb[n].rotation_mode = "XYZ"
            pb[n].rotation_euler = r
        if feet_rot:
            for s in ("l", "r"):
                pb["foot_" + s].rotation_mode = "XYZ"
                pb["foot_" + s].rotation_euler = feet_rot
        for k, v in targets.items():
            self.targets[k].location = v
        bpy.context.view_layer.update()
