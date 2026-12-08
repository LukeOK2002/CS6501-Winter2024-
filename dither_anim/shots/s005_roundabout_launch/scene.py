"""
SHOT 005 — Roundabout
Brief:   Third-person chase cam. A car comes at a roundabout flat out, never
         turns, hits the kerb of the grassy central mound (which works as a
         ramp), takes the chevron sign with it, flies clean over the island
         and lands hard on the far exit road: nose-first slam, bounce, sideways
         slide. Turf clods, sign debris, dust.
Physics: v = 25 m/s (90 km/h); mound edge slope 18 deg -> vz0 = 7.7 m/s,
         flight ~1.6 s, apex ~3.2 m, landing ~38 m from the kerb.
Format:  360x480 native -> 1080x1440, 12 fps, no titles. 78 frames (6.5 s).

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
NF = 78
R_ISLAND, R_RING = 9.0, 17.0
MOUND_H, KERB_H = 1.45, 0.15
V = 25.0
X_HIT = -0.9
SLOPE = math.radians(18)
Y_START = -50.0
DT = 1 / 240


def mound_z(r):
    if r > R_ISLAND:
        return 0.0
    return KERB_H + MOUND_H * (1 - (r / R_ISLAND) ** 2)


# ----------------------------------------------------------------------------
# Motion: numerically integrated once, sampled per frame
# ----------------------------------------------------------------------------
def simulate():
    st = []
    t_k = (-R_ISLAND - Y_START) / V
    vy, vz0 = V * math.cos(SLOPE), V * math.sin(SLOPE)
    tau_l = (vz0 + math.sqrt(vz0 ** 2 + 2 * 9.81 * KERB_H)) / 9.81
    t_l = t_k + tau_l
    x = -1.75
    y = Y_START
    spin = 0.0
    yaw = 0.0
    vx_air = 0.0
    speed = vy
    t = 0.0
    while t <= NF / FPS + 0.5:
        if t < t_k:                                  # approach, drifting to the middle
            u = t / t_k
            x = -1.75 + 0.85 * (u * u * (3 - 2 * u))
            dxdt = 0.85 * 6 * u * (1 - u) / t_k
            y = Y_START + V * t
            z = 0.0
            yaw = -math.atan2(dxdt, V)
            pitch = roll = 0.0
            vx_air = dxdt
            spin += V * DT / 0.33
        elif t < t_l:                                # airborne
            tau = t - t_k
            x = X_HIT + vx_air * tau
            y = -R_ISLAND + vy * tau
            z = KERB_H + vz0 * tau - 4.905 * tau * tau
            ramp = min(tau / 0.12, 1.0)
            pitch = SLOPE * ramp - math.radians(17) * tau
            roll = math.radians(7) * math.sin(min(tau / tau_l, 1) * math.pi / 2)
            yaw = -math.atan2(vx_air, V) + math.radians(4) * tau / tau_l
            spin += V * DT / 0.33 * 1.15             # wheels over-spin in the air
        else:                                        # landing, bounce, slide
            tp = t - t_l
            speed = vy * math.exp(-tp * 1.1)
            yaw_l = -math.atan2(vx_air, V) + math.radians(4)
            slide = math.radians(28) * (1 - math.exp(-tp * 2.2))
            yaw = yaw_l + slide
            # travel direction lags the body yaw (that's the slide)
            heading = yaw_l + slide * 0.35
            x += -math.sin(heading) * speed * DT
            y += math.cos(heading) * speed * DT
            bounce = 0.5 * math.sin(math.pi * tp / 0.55) if tp < 0.55 else 0.0
            z = (bounce - 0.2 * math.exp(-((tp - 0.05) / 0.05) ** 2)
                 - 0.1 * math.exp(-((tp - 0.6) / 0.06) ** 2)
                 + 0.04 * math.exp(-tp * 3) * math.sin(tp * 20))
            pitch = (math.radians(-9) * math.exp(-7 * tp) * math.cos(16 * tp)
                     + (math.radians(3) * math.sin(math.pi * tp / 0.55) if tp < 0.55 else 0.0))
            roll = math.radians(7) * math.exp(-5 * tp) * math.cos(12 * tp) \
                - math.radians(3) * (1 - math.exp(-tp * 3)) * math.exp(-tp * 0.8)
            spin += speed * DT / 0.33
        st.append((t, x, y, z, yaw, pitch, roll, spin))
        t += DT
    return st, t_k, t_l


def sample(st, t):
    i = min(int(round(t / DT)), len(st) - 1)
    return st[i]


def camera_path(st, t_l):
    """Chase camera with lag (slower in z, so the car rises out of frame
    level), plus a decaying shake after the landing."""
    rng = random.Random(5)
    shake = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(400)]
    c = None
    tg = None
    out = []
    for (t, x, y, z, yaw, pitch, roll, spin) in st:
        fwd = Vector((-math.sin(yaw), math.cos(yaw), 0))
        p = Vector((x, y, z))
        # camera barely follows the car up: it rises out of frame level
        want = Vector((p.x, p.y, 0.0)) - fwd * 6.8 + Vector((0, 0, 1.7 + 0.3 * max(z, 0.0)))
        want_t = p + fwd * 4.0 + Vector((0, 0, 0.5))
        if c is None:
            c, tg = want.copy(), want_t.copy()
        kxy, kz, kt = 1 - math.exp(-DT * 7.0), 1 - math.exp(-DT * 2.2), 1 - math.exp(-DT * 12)
        c.x += (want.x - c.x) * kxy
        c.y += (want.y - c.y) * kxy
        c.z += (want.z - c.z) * kz
        c.z = max(c.z, mound_z(math.hypot(c.x, c.y)) + 1.6)
        tg += (want_t - tg) * kt
        out.append((c.copy(), tg.copy()))
    res = []
    for i, (t, *_rest) in enumerate(st):
        cc, tt = out[i]
        if t > t_l:
            a = 0.22 * math.exp(-(t - t_l) * 3.5)
            k = int((t - t_l) * 60) % 400
            j = shake[k]
            cc = cc + Vector(j) * a
            tt = tt + Vector(j) * a * 0.6
        res.append((cc, tt))
    return res


# ----------------------------------------------------------------------------
# Set
# ----------------------------------------------------------------------------
def polar_mesh(name, r0, r1, nr, nt, zf, mat, idx):
    verts, faces = [], []
    for i in range(nr + 1):
        r = r0 + (r1 - r0) * i / nr
        for j in range(nt):
            a = 2 * math.pi * j / nt
            verts.append((r * math.cos(a), r * math.sin(a), zf(r, a)))
    for i in range(nr):
        for j in range(nt):
            a, b = i * nt + j, i * nt + (j + 1) % nt
            faces.append((a, b, b + nt, a + nt))
    o = L.mesh_obj(name, verts, faces, mat, idx)
    L.smooth(o)
    return o


def build_set():
    asphalt = L.noisy("asphalt", 0.06, 0.13, scale=60, detail=10, macro=(0.8, 1.15),
                      macro_scale=0.15, rough=0.9)
    paint = L.noisy("paint", 0.65, 0.85, scale=25, rough=0.6, macro=(0.9, 1.0))
    grass = L.noisy("grass", 0.28, 0.52, scale=10, detail=12, macro=(0.7, 1.15), macro_scale=0.35)
    kerb = L.brick("kerb", 0.62, 0.55, 0.3, brick_w=0.9, row_h=0.2, mortar_size=0.03)
    leaf = L.noisy("leaf", 0.07, 0.22, scale=3, detail=8, rough=0.95)
    shrub = L.noisy("shrub", 0.1, 0.25, scale=5, detail=8, rough=0.95)
    metal = L.principled("metal", 0.4, 0.4, metallic=0.6)

    L.box("ground", (0, 0, -0.06), (400, 400, 0.1), grass, L.ID_GROUND)
    polar_mesh("ring", R_ISLAND, R_RING, 6, 128, lambda r, a: 0.0, asphalt, L.ID_GROUND)
    polar_mesh("ring_edge", R_RING - 0.35, R_RING - 0.22, 1, 128, lambda r, a: 0.004, paint,
               L.ID_GROUND)
    polar_mesh("ring_inner", R_ISLAND + 0.2, R_ISLAND + 0.32, 1, 128, lambda r, a: 0.004, paint,
               L.ID_GROUND)
    # mound (grass) + kerb ring
    polar_mesh("mound", 0.01, R_ISLAND - 0.15, 24, 128,
               lambda r, a: mound_z(r) + 0.04 * math.sin(a * 7) * (r / R_ISLAND), grass, 5)
    kv, kf = [], []
    nt = 128
    for j in range(nt):
        a = 2 * math.pi * j / nt
        ca, sa = math.cos(a), math.sin(a)
        kv += [((R_ISLAND - 0.15) * ca, (R_ISLAND - 0.15) * sa, mound_z(R_ISLAND - 0.15)),
               (R_ISLAND * ca, R_ISLAND * sa, KERB_H), (R_ISLAND * ca, R_ISLAND * sa, 0.0)]
    for j in range(nt):
        a, b = 3 * j, 3 * ((j + 1) % nt)
        kf += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)]
    L.mesh_obj("kerb", kv, kf, kerb, 1)
    # shrubs on the mound, avoiding the car's lane of flight (x ~ 0)
    rr = random.Random(3)
    for k in range(9):
        a = rr.uniform(0, 2 * math.pi)
        r = rr.uniform(2.5, 7.0)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x) < 2.2:
            x += 3.0 * (1 if x >= 0 else -1)
        o = L.sphere("shrub", (x, y, mound_z(math.hypot(x, y)) + 0.4), rr.uniform(0.6, 1.0), shrub,
                     L.ID_ORGANIC + k, scale=(1, 1, 0.7), subdiv=4)
        L.displace(o, scale=0.25, strength=0.35)
    # four arms
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        d = Vector((math.cos(a), math.sin(a), 0))
        n = Vector((-d.y, d.x, 0))
        mid = d * (R_RING - 0.5 + 60)
        rot = (0, 0, a)
        L.box("arm", (mid.x, mid.y, -0.002), (120, 7.2, 0.1), asphalt, L.ID_GROUND, rot=rot)
        s = R_RING + 6
        while s < R_RING + 120:
            p = d * (s + 1.5)
            L.box("dash", (p.x, p.y, 0.004), (3.0, 0.12, 0.004), paint, L.ID_GROUND, rot=rot)
            s += 9
        for sx in (-1, 1):
            p = d * (R_RING + 60) + n * sx * 3.35
            L.box("edge", (p.x, p.y, 0.004), (118, 0.1, 0.004), paint, L.ID_GROUND, rot=rot)
        # give-way line across the entry half (left lane, driving on the left)
        gp = d * (R_RING + 0.6) + n * (-1.8)
        L.box("giveway", (gp.x, gp.y, 0.005), (0.3, 3.3, 0.004), paint, L.ID_GROUND, rot=rot)
        # splitter island
        sp = d * (R_RING + 5.0)
        L.box("splitter", (sp.x, sp.y, 0.06), (7.0, 0.7, 0.12), grass, 2, bevel=0.25, seg=3, rot=rot)
        # lamps and trees along the arms
        for k, s in enumerate((24, 52, 80)):
            side = 1 if (k + ang // 90) % 2 else -1
            p = d * (R_RING + s) + n * side * 5.2
            L.cyl("lamp", (p.x, p.y, 4.0), 0.09, 8.0, metal, L.ID_PROP + 1, verts=10)
            q = d * (R_RING + s) + n * side * 4.2
            L.box("lamp_head", (q.x, q.y, 7.9), (0.7, 0.3, 0.15), metal, L.ID_PROP + 2, bevel=0.05,
                  rot=rot)
        for s in range(30, 120, 17):
            for sx in (-1, 1):
                p = d * (R_RING + s + rr.uniform(-4, 4)) + n * sx * rr.uniform(9, 16)
                L.tree(p.x, p.y, rr.uniform(2.2, 3.4), L.ID_ORGANIC + rr.randint(0, 18), leaf)
    # chevron sign facing the approach (south), on the island's kerb line
    sign = {}
    board_m = L.brick("chevron", 0.9, 0.9, 0.05, brick_w=0.35, row_h=10.0, mortar_size=0.25,
                      noise_amt=0.02, offset=0.0)
    rig = L.empty("sign", (X_HIT, -R_ISLAND + 0.6, 0.0))
    board = L.box("board", (0, 0, 1.15), (1.6, 0.05, 0.6), board_m, L.ID_PROP + 5, parent=rig)
    sign["rig"], sign["board"] = rig, board
    sign["posts"] = []
    for sx in (-1, 1):
        pr = L.empty("post", (X_HIT + sx * 0.55, -R_ISLAND + 0.65, mound_z(R_ISLAND - 0.6)))
        L.cyl("postm", (0, 0, 0.45), 0.04, 0.9, metal, L.ID_PROP + 6, verts=8, parent=pr)
        sign["posts"].append(pr)
    return sign


def build_debris():
    rr = random.Random(11)
    dirt = L.noisy("dirt", 0.1, 0.25, scale=20)
    puff_m = L.noisy("dust", 0.7, 0.9, scale=6, rough=1.0)
    clods = []
    for k in range(18):
        o = L.sphere("clod", (0, 0, -50), rr.uniform(0.07, 0.16), dirt, L.ID_PROP + 20, subdiv=1)
        v = Vector((rr.uniform(-3.5, 3.5), rr.uniform(9, 19), rr.uniform(2.5, 7.5)))
        w = Vector((rr.uniform(-12, 12), rr.uniform(-12, 12), rr.uniform(-12, 12)))
        clods.append((o, v, w, rr.uniform(-0.9, 0.9)))
    puffs = []
    for k in range(10):
        o = L.sphere("puff", (0, 0, -50), 1.0, puff_m, L.ID_ORGANIC + 18, subdiv=3)
        L.displace(o, scale=0.22, strength=0.55)
        puffs.append((o, Vector((rr.choice((-1, 1)) * rr.uniform(0.7, 1.1), rr.uniform(-0.3, 2.2), 0)),
                      rr.uniform(0.22, 0.42), 0 if k < 6 else 1))
    return clods, puffs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default=f"1-{NF}")
    a = ap.parse_args()
    f0, f1 = (int(v) for v in a.frames.split("-"))
    L.reset(5)
    cam = L.setup_render(fps=FPS, samples=40, world=0.25, lens=32, clip=(0.1, 600), sky_cam=1.4)
    sign = build_set()
    clods, puffs = build_debris()
    car = L.build_car(paint_value=0.72)
    L.sun((0.45, 0.55, -0.6), energy=3.6)
    st, t_k, t_l = simulate()
    cams = camera_path(st, t_l)
    t2 = t_l + 0.55          # second touchdown

    def pose(f):
        t = (f - 1) / FPS
        _, x, y, z, yaw, pitch, roll, spin = sample(st, t)
        L.pose_car(car, x, y, z, yaw=yaw, pitch=pitch, roll=roll, spin=spin)
        cc, tt = cams[min(int(round(t / DT)), len(cams) - 1)]
        cam.location = cc
        L.look_at(cam, tt)
        # sign: hit at t_k, board cartwheels away, posts fold over
        if t >= t_k:
            tau = t - t_k
            r = sign["rig"]
            r.location = (X_HIT + 1.2 * tau, -R_ISLAND + 0.6 + 17 * tau,
                          max(mound_z(R_ISLAND - 0.6), 0.0) + 6.5 * tau - 4.905 * tau * tau)
            r.rotation_euler = (-9.0 * tau, 2.0 * tau, 1.5 * tau)
            for k, pr in enumerate(sign["posts"]):
                pr.rotation_euler = (-math.radians(80) * min(tau / 0.15, 1), 0, (k - 0.5) * 0.3)
        # turf clods from the kerb strike
        for o, v, w, ox in clods:
            if t < t_k:
                o.location = (0, 0, -50)
                continue
            tau = t - t_k
            p = Vector((X_HIT + ox, -R_ISLAND + 0.2, 0.25)) + v * tau + Vector((0, 0, -4.905 * tau * tau))
            ground = mound_z(math.hypot(p.x, p.y)) + 0.05
            if p.z < ground:
                p.z = ground
            o.location = p
            o.rotation_euler = tuple(w * tau)
        # dust puffs at the two touchdowns: swell, drift back, shrink away
        for o, off, size, which in puffs:
            t0 = t_l if which == 0 else t2
            if t < t0:
                o.location = (0, 0, -50)
                continue
            tau = t - t0
            _, lx, ly, *_r = sample(st, t0)
            # brief kick of dust: swells in 0.15 s, gone by 0.9 s
            grow = min(tau / 0.15, 1.0) * max(0.0, 1 - max(0.0, tau - 0.25) / 0.65)
            s = max(0.001, size * grow)
            o.scale = (s, s, s * 0.7)
            o.location = (lx + off.x * (1 + 0.6 * tau), ly + off.y, 0.35 * s + 0.25 * tau)
    L.render_loop(os.path.join(a.out, "launch"), range(f0, f1 + 1), pose,
                  tone={"exposure": 1.0, "black": 0.05, "white": 0.88, "gamma": 1.05})


if __name__ == "__main__":
    main()
