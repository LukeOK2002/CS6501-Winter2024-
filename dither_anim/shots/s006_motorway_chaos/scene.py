"""
SHOT 006 — Motorway Chaos
Brief:   Two segments, third-person chase cam throughout.
   poles    A car flat out on a motorway drifts onto the lane-divider line and
            ploughs down a row of thin plastic delineator posts; they snap off
            their bases and go cartwheeling away.
   traffic  The same car weaving through traffic: clips one car's rear quarter
            (it spins out), cuts across and side-swipes another onto the hard
            shoulder, loses it, slams the concrete median barrier and scrapes
            along it in a shower of sparks.
Road:    3 lanes heading +Y, right-hand traffic. Lane centres x = -3.6 / 0 / 3.6.
         Median barrier (concrete, Jersey profile) face at x = -5.5, verge
         barrier face at x = 8.5. Delineator row on the line at x = -1.8.
Speeds:  hero 34 m/s (~120 km/h), traffic 24-27 m/s.
Format:  360x480 native -> 1080x1440, 12 fps, no titles.
Edit:    poles 1-39 | dissolve 6 (centred on 3.0 s) | traffic 1-78  (111 f = 9.25 s)

    python3 scene.py --seg poles|traffic --out <exr_root> [--frames a-b]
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
N = {"poles": 39, "traffic": 78}
DT = 1 / 240
LANE = 3.6
MEDIAN_X = -5.5          # face of the median barrier
VERGE_X = 8.5
POST_X = -1.8
VH, VT = 34.0, 24.0
HW, HL = 0.89, 2.15      # car half width / half length


# ----------------------------------------------------------------------------
# Small maths
# ----------------------------------------------------------------------------
def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def spline(keys, t):
    """Catmull-Rom through (t, v) keys, clamped at the ends."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= t <= keys[i + 1][0]:
            break
    t0, p0 = keys[max(i - 1, 0)]
    t1, p1 = keys[i]
    t2, p2 = keys[i + 1]
    t3, p3 = keys[min(i + 2, len(keys) - 1)]
    h = t2 - t1
    u = (t - t1) / h
    m1 = (p2 - p0) / (t2 - t0) * h if t2 != t0 else 0.0
    m2 = (p3 - p1) / (t3 - t1) * h if t3 != t1 else 0.0
    u2, u3 = u * u, u * u * u
    return ((2 * u3 - 3 * u2 + 1) * p1 + (u3 - 2 * u2 + u) * m1
            + (-2 * u3 + 3 * u2) * p2 + (u3 - u2) * m2)


def bump(t, t0, w):
    return math.exp(-((t - t0) / w) ** 2)


# ----------------------------------------------------------------------------
# Hero motion: x from keys, y integrated from speed, yaw = heading + slip
# ----------------------------------------------------------------------------
class Hero:
    def __init__(self, xkeys, slipkeys, speed, t_end, wall_t=None, y0=0.0, rollk=0.012):
        self.st = []
        y, spin = y0, 0.0
        t = 0.0
        prev_x = spline(xkeys, 0.0)
        while t <= t_end + 0.6:
            v = speed(t)
            x = spline(xkeys, t)
            dxdt = (spline(xkeys, t + DT) - spline(xkeys, t - DT)) / (2 * DT)
            ax = (spline(xkeys, t + 0.05) - 2 * x + spline(xkeys, t - 0.05)) / 0.0025
            slip = spline(slipkeys, t)
            yaw = -math.atan2(dxdt, v) + slip
            if wall_t is not None and t >= wall_t:
                # body pinned against the median: its leftmost corner on the face
                ext = HW * math.cos(yaw) + HL * abs(math.sin(yaw))
                xw = MEDIAN_X + ext + 0.02
                k = ease((t - wall_t) / 0.08)
                x = x + (xw - x) * k
            y += v * DT
            spin += v * DT / 0.33
            roll = max(-0.12, min(0.12, -rollk * ax))
            self.st.append((t, x, y, yaw, roll, -2.5 * (dxdt / v), spin, v))
            prev_x = x
            t += DT
        del prev_x

    def at(self, t):
        return self.st[min(max(int(round(t / DT)), 0), len(self.st) - 1)]


class Traffic:
    """A car cruising in its lane; after a hit at th it takes a lateral shove
    (decaying), a yaw spin (decaying) and brakes."""
    def __init__(self, x, y0, v, th=None, push=0.0, yaw=0.0, brake=0.0, kp=2.2, ky=2.5):
        self.x, self.y0, self.v, self.th = x, y0, v, th
        self.push, self.yaw, self.brake, self.kp, self.ky = push, yaw, brake, kp, ky

    def at(self, t):
        if self.th is None or t < self.th:
            return self.x, self.y0 + self.v * t, 0.0, 0.0
        tau = t - self.th
        yh = self.y0 + self.v * self.th
        # speed decays from v toward v*(1-brake) with time constant 0.8 s
        vf = self.v * (1 - self.brake)
        y = yh + vf * tau + (self.v - vf) * 0.8 * (1 - math.exp(-tau / 0.8))
        x = self.x + self.push / self.kp * (1 - math.exp(-self.kp * tau))
        yaw = self.yaw * (1 - math.exp(-self.ky * tau)) + 0.06 * math.sin(tau * 9) * math.exp(-tau * 3)
        roll = 0.08 * math.sin(tau * 14) * math.exp(-tau * 4) * (1 if self.push > 0 else -1)
        return x, y, yaw, roll


# ----------------------------------------------------------------------------
# Set
# ----------------------------------------------------------------------------
JERSEY = [(0.0, 0.0), (0.0, 0.08), (0.06, 0.3), (0.2, 0.82), (0.26, 0.82)]   # (inset, z) from face


def barrier(name, x_face, side, y0, y1, mat, idx):
    """Jersey barrier extruded along Y. side = +1 if the face looks to +X."""
    prof = JERSEY + [(0.62, 0.82), (0.62, 0.0)]
    v, f = [], []
    for y in (y0, y1):
        for (d, z) in prof:
            v.append((x_face - side * d, y, z))
    n = len(prof)
    for i in range(n - 1):
        a, b = i, i + 1
        f.append((a, b, b + n, a + n) if side > 0 else (a + n, b + n, b, a))
    f.append(tuple(range(n))[::-1] if side > 0 else tuple(range(n)))
    f.append(tuple(range(n, 2 * n)) if side > 0 else tuple(range(n, 2 * n))[::-1])
    o = L.mesh_obj(name, v, f, mat, idx)
    return o


def build_lorry(paint, idx):
    rig = L.empty("LorryRig")
    trailer = L.principled("trailer", paint, 0.5)
    cabm = L.principled("cab", max(paint - 0.2, 0.05), 0.35, coat=0.8)
    dark = L.principled("chassis", 0.04, 0.8)
    glass = L.principled("cabglass", 0.02, 0.05, coat=1.0)
    tyre = L.principled("ltyre", 0.03, 0.9)
    L.box("trailer", (0, -1.6, 2.35), (2.5, 10.4, 2.7), trailer, idx, bevel=0.04, parent=rig)
    L.box("cab", (0, 5.0, 1.75), (2.45, 2.1, 2.5), cabm, idx + 1, bevel=0.12, parent=rig)
    L.box("windscreen", (0, 6.02, 2.3), (2.2, 0.06, 0.9), glass, idx + 2, parent=rig)
    L.box("chassis", (0, 0.5, 0.75), (2.2, 13.0, 0.4), dark, idx + 3, parent=rig)
    L.box("rearbar", (0, -6.85, 0.7), (2.4, 0.1, 0.18), dark, idx + 3, parent=rig)
    for sy in (5.0, 2.2, -4.2, -5.5):
        for sx in (-1, 1):
            L.cyl("lwheel", (sx * 1.05, sy, 0.5), 0.5, 0.35, tyre, idx + 4, rot=(0, math.pi / 2, 0),
                  parent=rig)
    return rig


def build_motorway(y0, y1, posts=False):
    rr = random.Random(6)
    asphalt = L.noisy("asphalt", 0.06, 0.14, scale=60, detail=10, macro=(0.8, 1.15),
                      macro_scale=0.12, rough=0.9)
    paint = L.noisy("paint", 0.7, 0.88, scale=25, rough=0.6, macro=(0.9, 1.0))
    yellow = L.noisy("yellow", 0.3, 0.38, scale=25, rough=0.6, macro=(0.9, 1.0))
    grass = L.noisy("grass", 0.28, 0.5, scale=10, detail=12, macro=(0.7, 1.15), macro_scale=0.3)
    concrete = L.brick("concrete", 0.66, 0.6, 0.3, brick_w=100.0, row_h=6.0, mortar_size=0.03,
                       noise_amt=0.1)
    leaf = L.noisy("leaf", 0.07, 0.22, scale=3, detail=8, rough=0.95)
    metal = L.principled("metal", 0.45, 0.4, metallic=0.6)
    L.box("ground", (0, (y0 + y1) / 2, -0.06), (600, y1 - y0 + 400, 0.1), grass, L.ID_GROUND)
    L.box("carriageway", ((MEDIAN_X + VERGE_X) / 2, (y0 + y1) / 2, -0.004),
          (VERGE_X - MEDIAN_X, y1 - y0, 0.01), asphalt, L.ID_GROUND)
    # opposite carriageway beyond the median (empty, gives depth)
    L.box("carriageway_b", (MEDIAN_X - 1.3 - 7.5, (y0 + y1) / 2, -0.004), (15, y1 - y0, 0.01),
          asphalt, L.ID_GROUND)
    barrier("median_a", MEDIAN_X, 1, y0, y1, concrete, 2)
    barrier("median_b", MEDIAN_X - 1.3, -1, y0, y1, concrete, 2)
    L.box("median_top", (MEDIAN_X - 0.65, (y0 + y1) / 2, 0.81), (0.85, y1 - y0, 0.02), concrete, 2)
    barrier("verge", VERGE_X, -1, y0, y1, concrete, 3)
    # markings
    L.box("edge_l", (-5.25, (y0 + y1) / 2, 0.003), (0.2, y1 - y0, 0.004), paint, L.ID_GROUND)
    L.box("edge_r", (5.45, (y0 + y1) / 2, 0.003), (0.2, y1 - y0, 0.004), paint, L.ID_GROUND)
    for lx in (-1.8, 1.8):
        if posts and lx == POST_X:
            for dx in (-0.14, 0.14):
                L.box("dbl", (lx + dx, (y0 + y1) / 2, 0.003), (0.12, y1 - y0, 0.004), yellow,
                      L.ID_GROUND)
            continue
        y = y0
        while y < y1:
            L.box("dash", (lx, y + 1.5, 0.003), (0.13, 3.0, 0.004), paint, L.ID_GROUND)
            y += 12.0
    # median lamp columns, twin arms
    y = y0 + 10
    k = 0
    while y < y1:
        xm = MEDIAN_X - 0.65
        L.cyl("lamp", (xm, y, 5.5), 0.11, 11.0, metal, L.ID_PROP + 1, verts=10)
        for sx in (-1, 1):
            L.box("arm", (xm + sx * 1.2, y, 10.9), (2.4, 0.1, 0.1), metal, L.ID_PROP + 1)
            L.box("head", (xm + sx * 2.3, y, 10.8), (0.7, 0.3, 0.15), metal, L.ID_PROP + 2,
                  bevel=0.04)
        y += 45.0
        k += 1
    # overhead gantry with blank sign boards
    gy = 215.0
    gm = L.principled("gantry", 0.5, 0.5, metallic=0.5)
    sign = L.brick("signface", 0.2, 0.2, 0.75, brick_w=100, row_h=100, mortar_size=0.06,
                   noise_amt=0.02)
    for gx in (MEDIAN_X - 0.4, VERGE_X + 0.6):
        L.box("gantry_leg", (gx, gy, 3.6), (0.45, 0.45, 7.2), gm, L.ID_PROP + 3)
    L.box("gantry_beam", ((MEDIAN_X + VERGE_X) / 2, gy, 7.0), (VERGE_X - MEDIAN_X + 1.4, 0.6, 0.8),
          gm, L.ID_PROP + 3)
    for sx, w in ((-2.6, 5.0), (3.4, 4.2)):
        L.box("sign", (sx, gy - 0.4, 5.9), (w, 0.12, 2.0), sign, L.ID_PROP + 4, bevel=0.04)
    # embankments and trees beyond both barriers
    for side in (-1, 1):
        xb = VERGE_X + 4 if side > 0 else MEDIAN_X - 18
        emb = L.box("embank", (xb + side * 18, (y0 + y1) / 2, 1.2), (36, y1 - y0 + 200, 2.4), grass, 5,
                    rot=(0, side * math.radians(-6), 0))
        del emb
        y = y0
        while y < y1 + 80:
            x = xb + side * rr.uniform(4, 30)
            L.tree(x, y, rr.uniform(2.2, 3.6), L.ID_ORGANIC + rr.randint(0, 18), leaf, z0=2.0)
            y += rr.uniform(9, 20)


def build_posts(y0, y1, spacing):
    white = L.principled("post", 0.92, 0.35, coat=0.4)
    band = L.principled("band", 0.05, 0.3)
    base_m = L.principled("postbase", 0.05, 0.8)
    posts = []
    y = y0
    while y <= y1:
        L.cyl("postbase", (POST_X, y, 0.025), 0.17, 0.05, base_m, L.ID_PROP + 7, verts=12)
        piv = L.empty("post", (POST_X, y, 0.6))
        L.cyl("postm", (0, 0, 0), 0.075, 1.1, white, L.ID_PROP + 5, verts=12, parent=piv)
        for bz in (0.2, 0.4):
            L.cyl("postband", (0, 0, bz), 0.079, 0.1, band, L.ID_PROP + 6, verts=12, parent=piv)
        L.sphere("postcap", (0, 0, 0.55), 0.075, white, L.ID_PROP + 5, parent=piv, subdiv=2)
        posts.append(piv)
        y += spacing
    return posts


def add_car(paint, idx):
    c = L.build_car(paint_value=paint, idx=idx)
    return c


def chase_camera(hero, t_end, back=7.0, up=1.9, side=1.2, look=5.0, k=6.0, shakes=(),
                 side_fn=None, up_fn=None):
    """Lagged chase cam aligned with the road (not the car's yaw, so a spin
    reads as a spin), with decaying shakes at impact times."""
    rng = random.Random(9)
    jit = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) for _ in range(800)]
    c = tg = None
    res = []
    for (t, x, y, yaw, roll, steer, spin, v) in hero.st:
        sd = side_fn(t) if side_fn else side
        uu = up_fn(t) if up_fn else up
        want = Vector((x + sd, y - back, uu))
        want_t = Vector((x + 0.3 * sd, y + look, 0.6))
        if c is None:
            c, tg = want.copy(), want_t.copy()
        a = 1 - math.exp(-DT * k)
        c.x += (want.x - c.x) * a * 0.7
        c.y += (want.y - c.y) * a
        c.z += (want.z - c.z) * a
        tg += (want_t - tg) * (1 - math.exp(-DT * 10))
        cc, tt = c.copy(), tg.copy()
        for (ts, amp) in shakes:
            if t >= ts:
                e = amp * math.exp(-(t - ts) * 5.0)
                j = jit[int((t - ts) * 60) % 800]
                cc += j * e
                tt += j * e * 0.5
        res.append((cc, tt))
    return res


def setup(seg):
    L.reset(6)
    cam = L.setup_render(fps=FPS, samples=40, world=0.25, lens=30, clip=(0.1, 900), sky_cam=1.4)
    L.sun((0.42, 0.45, -0.6), energy=3.8, angle_deg=1.0)
    return cam


def pose_traffic(cars, t):
    for c, tr in cars:
        x, y, yaw, roll = tr.at(t)
        L.pose_car(c, x, y, 0, yaw=yaw, roll=roll, spin=(tr.y0 + tr.v * t) / 0.33)


# ----------------------------------------------------------------------------
# Segment 1: delineator posts
# ----------------------------------------------------------------------------
def seg_poles(out, frames):
    cam = setup("poles")
    build_motorway(-60, 520, posts=True)
    posts = build_posts(8.0, 190.0, 2.4)
    hero_c = add_car(0.74, L.ID_HERO)
    t_end = N["poles"] / FPS
    hero = Hero([(0, 0.0), (0.35, 0.05), (0.85, -1.45), (1.15, -1.85), (1.8, -1.95),
                 (2.5, -1.65), (3.4, -1.8)],
                [(0, 0.0), (1.0, 0.0), (1.6, 0.04), (2.4, -0.04), (3.4, 0.02)],
                lambda t: VH, t_end)
    # traffic: one in the right lane being passed, a lorry ahead, a car in the
    # fast lane beyond the posts pulling away
    traffic = [(add_car(0.32, 50), Traffic(LANE, 34.0, VT)),
               (add_car(0.5, 60), Traffic(-LANE, 62.0, 30.0))]
    lorry = build_lorry(0.82, 80)
    lorry_tr = Traffic(LANE, 95.0, 22.0)

    # hit times: front bumper reaches the post while the body overlaps the line
    rr = random.Random(21)
    hits = []
    for p in posts:
        py = p.location.y
        th = None
        for (t, x, y, *_r) in hero.st:
            if y + HL >= py - 0.05 and abs(x - POST_X) < HW + 0.05:
                th = t
                break
            if y + HL > py + 0.5:
                break
        if th is None:
            hits.append(None)
            continue
        _, hx, *_r = hero.at(th)
        side = 1.0 if POST_X > hx else -1.0
        if abs(POST_X - hx) < 0.25:
            side = rr.choice((-1.0, 1.0))
        vel = Vector((side * rr.uniform(3.5, 8.0), VH * rr.uniform(0.55, 0.9), rr.uniform(2.5, 6.0)))
        w = Vector((rr.uniform(-1, 1) * 9, rr.uniform(-1, 1) * 9, rr.uniform(-1, 1) * 4))
        hits.append((th, vel, w, p.location.copy()))
    cams = chase_camera(hero, t_end, back=6.0, up=1.45, side=-1.9, look=7.0,
                        shakes=[(h[0], 0.03) for h in hits if h][::3])

    def post_pose(p, h, t):
        if h is None or t < h[0]:
            return
        th, vel, w, p0 = h
        tau = t - th
        kd = 2.2                                   # light plastic, lots of drag
        dxy = (1 - math.exp(-kd * tau)) / kd
        z = p0.z + vel.z * tau - 4.905 * tau * tau
        tl = (vel.z + math.sqrt(vel.z ** 2 + 2 * 9.81 * (p0.z - 0.06))) / 9.81
        if tau < tl:
            p.location = (p0.x + vel.x * dxy, p0.y + vel.y * dxy, z)
            p.rotation_euler = (w.x * tau, w.y * tau, w.z * tau)
        else:
            # down: lying on the road, sliding to a stop
            dl = (1 - math.exp(-kd * tl)) / kd
            ts = tau - tl
            slide = 0.35 * (1 - math.exp(-3 * ts))
            vx = vel.x * math.exp(-kd * tl)
            vy = vel.y * math.exp(-kd * tl)
            p.location = (p0.x + vel.x * dl + vx * slide, p0.y + vel.y * dl + vy * slide, 0.06)
            p.rotation_euler = (math.pi / 2, 0, w.z * tl + ts * 0.5 * w.z)

    def pose(f):
        t = (f - 1) / FPS
        _, x, y, yaw, roll, steer, spin, v = hero.at(t)
        L.pose_car(hero_c, x, y, 0, yaw=yaw, roll=roll, steer=steer, spin=spin)
        pose_traffic(traffic, t)
        lx, ly, *_r = lorry_tr.at(t)
        lorry.location = (lx, ly, 0)
        for p, h in zip(posts, hits):
            post_pose(p, h, t)
        cc, tt = cams[min(int(round(t / DT)), len(cams) - 1)]
        cam.location = cc
        L.look_at(cam, tt)
    L.render_loop(os.path.join(out, "poles"), frames, pose,
                  tone={"exposure": 1.0, "black": 0.05, "white": 0.88, "gamma": 1.05})


# ----------------------------------------------------------------------------
# Segment 2: through traffic, two hits, into the median
# ----------------------------------------------------------------------------
T_A, T_B, T_W = 1.5, 2.7, 3.9


def traffic_hero():
    def speed(t):
        v = VH - 1.5 * ease((t - T_A) / 0.15) - 2.0 * ease((t - T_B) / 0.15)
        if t >= T_W:
            tau = t - T_W
            v = 12.0 + (v - 6.0 - 12.0) * math.exp(-tau / 1.2)
        return v
    xk = [(0, 0.0), (0.9, 0.0), (1.25, -0.9), (T_A, -1.66), (1.8, -2.6), (2.1, -2.3),
          (2.4, -0.6), (T_B, 1.92), (3.0, 0.9), (3.4, -1.9), (T_W, -4.2), (4.4, -4.3),
          (6.8, -4.3)]
    sk = [(0, 0.0), (T_A, 0.0), (T_A + 0.15, -0.14), (1.95, 0.06), (2.3, 0.0), (T_B, 0.0),
          (T_B + 0.15, 0.2), (3.15, -0.1), (3.5, 0.12), (T_W, 0.3), (T_W + 0.25, -0.16),
          (4.6, 0.24), (5.2, 0.14), (6.0, 0.3), (6.8, 0.36)]
    return Hero(xk, sk, speed, N["traffic"] / FPS, wall_t=T_W, rollk=0.01)


def traffic_plan(hero):
    """Struck cars placed so the contacts land exactly at T_A / T_B."""
    _, xa, ya, *_r = hero.at(T_A)
    _, xb, yb, *_r = hero.at(T_B)
    car_a = Traffic(0.0, ya + 3.8 - VT * T_A, VT, th=T_A, push=4.4, yaw=0.75, brake=0.45)
    car_b = Traffic(LANE + 0.28, yb + 0.9 - 25.0 * T_B, 25.0, th=T_B - 0.04, push=3.6, yaw=0.5, brake=0.35,
                    kp=1.4)
    car_c = Traffic(-LANE, 42.0, 27.5)
    car_d = Traffic(LANE, -45.0, 23.0)
    lorry_tr = Traffic(0.0, 78.0, 22.0)
    return car_a, car_b, car_c, car_d, lorry_tr


def _rect(x, y, yaw, hw, hl, cy=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    pts = []
    for (u, v) in ((-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)):
        v += cy
        pts.append((x + u * c - v * s, y + u * s + v * c))
    return pts


def _overlap(a, b):
    """Penetration depth of two convex quads (SAT); <= 0 means apart."""
    depth = 1e9
    for poly in (a, b):
        for i in range(4):
            x0, y0 = poly[i]
            x1, y1 = poly[(i + 1) % 4]
            nx, ny = y0 - y1, x1 - x0
            ln = math.hypot(nx, ny)
            nx, ny = nx / ln, ny / ln
            pa = [px * nx + py * ny for px, py in a]
            pb = [px * nx + py * ny for px, py in b]
            depth = min(depth, min(max(pa), max(pb)) - max(min(pa), min(pb)))
    return depth


def cam_side(t):        # left of the hero past the spun car, out right for the scrape
    return -1.3 + 4.3 * ease((t - 2.9) / 1.5)


def cam_up(t):
    return 2.4 - 0.6 * ease((t - T_W - 0.3) / 1.8)


def traffic_camera(hero, t_end):
    return chase_camera(hero, t_end, back=7.5, up=2.4, look=6.0, k=5.0,
                        shakes=[(T_A, 0.12), (T_B, 0.14), (T_W, 0.25)],
                        side_fn=cam_side, up_fn=cam_up)


def check_traffic():
    hero = traffic_hero()
    cars = traffic_plan(hero)
    names = "ABCDL"
    cams = traffic_camera(hero, N["traffic"] / FPS)
    t = 0.0
    while t <= N["traffic"] / FPS:
        _, x, y, yaw, *_r = hero.at(t)
        h = _rect(x, y, yaw, HW, HL)
        for n, tr in zip(names, cars):
            cx, cy, cyaw, _ = tr.at(t)
            r = _rect(cx, cy, cyaw, 1.25, 6.5, 0.5) if n == "L" else _rect(cx, cy, cyaw, HW, HL)
            d = _overlap(h, r)
            if d > -0.05:
                print(f"t={t:5.2f} hero~{n} depth {d:+.2f}  hero ({x:.2f},{y:.1f}) car ({cx:.2f},{cy:.1f})")
        cc = cams[min(int(round(t / DT)), len(cams) - 1)][0]
        cp = _rect(cc.x, cc.y, 0.0, 0.5, 0.5)
        for n, tr in zip(names, cars):
            cx, cy, cyaw, _ = tr.at(t)
            r = _rect(cx, cy, cyaw, 1.25, 6.5, 0.5) if n == "L" else _rect(cx, cy, cyaw, HW, HL)
            if _overlap(cp, r) > 0 and cc.z < (4.2 if n == "L" else 2.0):
                print(f"t={t:5.2f} CAMERA near {n}  cam ({cc.x:.2f},{cc.y:.1f},{cc.z:.1f})")
        if cc.x - 0.3 < MEDIAN_X:
            print(f"t={t:5.2f} CAMERA in median wall")
        rects = [(n, tr.at(t)) for n, tr in zip(names, cars)]
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                (na, (ax, ay, ayaw, _)), (nb, (bx, by, byaw, _)) = rects[i], rects[j]
                ra = _rect(ax, ay, ayaw, 1.25, 6.5, 0.5) if na == "L" else _rect(ax, ay, ayaw, HW, HL)
                rb = _rect(bx, by, byaw, 1.25, 6.5, 0.5) if nb == "L" else _rect(bx, by, byaw, HW, HL)
                if _overlap(ra, rb) > -0.05:
                    print(f"t={t:5.2f} {na}~{nb} overlap")
        t += 1 / 48


def seg_traffic(out, frames):
    cam = setup("traffic")
    build_motorway(-60, 520)
    hero_c = add_car(0.74, L.ID_HERO)
    t_end = N["traffic"] / FPS
    hero = traffic_hero()
    # place the struck cars so the contacts land exactly at T_A / T_B
    _, xa, ya, *_r = hero.at(T_A)
    _, xb, yb, *_r = hero.at(T_B)
    car_a, car_b, car_c, car_d, lorry_tr = traffic_plan(hero)
    traffic = [(add_car(0.3, 50), car_a), (add_car(0.5, 60), car_b), (add_car(0.2, 70), car_c),
               (add_car(0.58, 75), car_d)]
    lorry = build_lorry(0.82, 80)
    print("contact check  A: hero (%.2f, %.2f)  car (%.2f, %.2f)" % (xa, ya, *car_a.at(T_A)[:2]))
    print("               B: hero (%.2f, %.2f)  car (%.2f, %.2f)" % (xb, yb, *car_b.at(T_B)[:2]))

    # debris shards at the two car hits and the wall strike; sparks along the wall
    rr = random.Random(33)
    shard_m = [L.principled("shard_d", 0.06, 0.4, coat=0.8), L.principled("shard_l", 0.8, 0.3)]
    shards = []
    for k in range(30):
        ev = (T_A, T_B, T_W)[k % 3]
        s = rr.uniform(0.05, 0.13)
        o = L.box("shard", (0, 0, -50), (s, s * rr.uniform(0.3, 1.0), 0.02), shard_m[k % 2],
                  L.ID_PROP + 20)
        v = Vector((rr.uniform(-4, 4), rr.uniform(-6, 6), rr.uniform(1.5, 5.5)))
        w = Vector((rr.uniform(-20, 20), rr.uniform(-20, 20), rr.uniform(-20, 20)))
        shards.append((o, ev, v, w))
    spark_m = L.principled("spark", 1.0, 0.3, emit=12.0)
    sparks = []
    for k in range(170):
        o = L.box("spark", (0, 0, -50), (0.06, 0.6, 0.06), spark_m, 0)
        sparks.append((o, T_W + 2.3 * rr.random() ** 1.4,
                       Vector((rr.uniform(0.3, 3.0), rr.uniform(-10, -3), rr.uniform(0.5, 4.0))),
                       rr.uniform(0.2, 0.42), rr.uniform(-0.9, 1.0)))
    contact = {T_A: (xa + 0.6, ya + HL - 0.3), T_B: (xb + 0.85, yb + 0.9)}
    # impact sparks at the two car hits: metal on metal at the hero's struck
    # corner (front-right for A, right flank for B); a sharp burst that tails
    # off over the ~0.3 s the panels grind
    bursts = []
    for ev, (u, v), n, dur in ((T_A, (HW - 0.05, HL - 0.25), 150, 0.3),
                              (T_B, (HW, 0.6), 170, 0.4)):
        for k in range(n):
            o = L.box("spark", (0, 0, -50), (0.08, 0.85, 0.08), spark_m, 99)
            bursts.append((o, ev + dur * rr.random() ** 2, (u, v + rr.uniform(-0.5, 0.3)),
                           Vector((rr.uniform(-4.0, 6.0), rr.uniform(-14, -3), rr.uniform(1.0, 6.5))),
                           rr.uniform(0.35, 0.7)))
    # a hard flash at each contact lights the panels for a couple of frames
    flashes = [(L.point_light((0, 0, -50), 0.0, radius=0.05), ev, (u, v))
               for ev, (u, v) in ((T_A, (HW + 0.1, HL - 0.25)), (T_B, (HW + 0.1, 0.6)))]

    cams = traffic_camera(hero, t_end)

    def pose(f):
        t = (f - 1) / FPS
        _, x, y, yaw, roll, steer, spin, v = hero.at(t)
        # impact jolts on the body
        roll += 0.06 * bump(t, T_A + 0.05, 0.08) - 0.08 * bump(t, T_B + 0.05, 0.08) \
            + 0.1 * bump(t, T_W + 0.05, 0.1)
        pitch = -0.03 * bump(t, T_W + 0.05, 0.1)
        L.pose_car(hero_c, x, y, 0, yaw=yaw, pitch=pitch, roll=roll, steer=steer, spin=spin)
        pose_traffic(traffic, t)
        lx, ly, *_r = lorry_tr.at(t)
        lorry.location = (lx, ly, 0)
        for o, ev, v0, w in shards:
            if t < ev or t > ev + 1.6:
                o.location = (0, 0, -50)
                continue
            tau = t - ev
            _, hx, hy, *_r = hero.at(ev)
            if ev in contact:
                px, py = contact[ev]
            else:
                px, py = MEDIAN_X + 0.2, hy + HL
            vy0 = v0.y + 22.0
            z = 0.6 + v0.z * tau - 4.905 * tau * tau
            o.location = (px + v0.x * tau, py + vy0 * tau, max(z, 0.02))
            o.rotation_euler = tuple(w * tau) if z > 0.02 else (0, 0, w.z)
        # sparks: spawned at the scraping contact (front-left corner on the
        # wall), thrown back and up, short-lived; emission cuts out as it slows
        for o, ts, v0, life, along in sparks:
            if t < ts or t > ts + life:
                o.location = (0, 0, -50)
                continue
            tau = t - ts
            _, sx, sy, syaw, *_r = hero.at(ts)
            fy = sy + HL * along
            vh = hero.at(ts)[7]
            p = Vector((MEDIAN_X + 0.05, fy, 0.35)) + Vector((v0.x, vh * 0.75 + v0.y, v0.z)) * tau
            p.z -= 4.905 * tau * tau
            p.z = max(p.z, 0.02)
            o.location = p
            vel = Vector((v0.x, vh * 0.75 + v0.y, v0.z - 9.81 * tau))
            o.rotation_euler = (math.atan2(vel.z, vel.y), 0, -math.atan2(vel.x, vel.y))
        for lo, ev, (u, v) in flashes:
            _, sx, sy, syaw, *_r = hero.at(ev)
            c, sn = math.cos(syaw), math.sin(syaw)
            lo.location = (sx + u * c - v * sn, sy + u * sn + v * c, 0.6)
            lo.data.energy = 2500.0 * math.exp(-(t - ev) / 0.1) if t >= ev else 0.0
        for o, ts, (u, v), v0, life in bursts:
            if t < ts or t > ts + life:
                o.location = (0, 0, -50)
                continue
            tau = t - ts
            _, sx, sy, syaw, _r, _s, _w, vh = hero.at(ts)
            c, sn = math.cos(syaw), math.sin(syaw)
            org = Vector((sx + u * c - v * sn, sy + u * sn + v * c, 0.55))
            vel0 = Vector((v0.x, vh * 0.8 + v0.y, v0.z))
            p = org + vel0 * tau
            p.z = max(p.z - 4.905 * tau * tau, 0.02)
            o.location = p
            vel = Vector((vel0.x, vel0.y, vel0.z - 9.81 * tau))
            o.rotation_euler = (math.atan2(vel.z, vel.y), 0, -math.atan2(vel.x, vel.y))
        cc, tt = cams[min(int(round(t / DT)), len(cams) - 1)]
        cam.location = cc
        L.look_at(cam, tt)
    L.render_loop(os.path.join(out, "traffic"), frames, pose,
                  tone={"exposure": 1.0, "black": 0.05, "white": 0.88, "gamma": 1.05})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seg", required=True, choices=list(N) + ["check"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", default="")
    a = ap.parse_args()
    if a.seg == "check":
        check_traffic()
        return
    f0, f1 = (int(v) for v in a.frames.split("-")) if a.frames else (1, N[a.seg])
    {"poles": seg_poles, "traffic": seg_traffic}[a.seg](a.out, range(f0, f1 + 1))


if __name__ == "__main__":
    main()
