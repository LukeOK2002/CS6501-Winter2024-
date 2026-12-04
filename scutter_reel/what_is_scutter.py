"""'What is scutter?' — 1080x1440 monochrome slide animation.

Beats
  0.0  title, floor line, a pint of Guinness (in its glass)
  1.25 "Derived from the Irish word [sciodar]"   (Bunchló GC, black highlight box)
  4.6  "Excrement resulting from Guinness consumption" — glass lifts off a SOLID pint, which
       then liquefies base-first and slumps into a puddle (MPM simulation, sim_pint.py)
  9.7  "represents a sizeable portion of Ireland's carbon emissions" — a black balloon inflates
       out of the puddle and rises until its string goes taut
  14.7 "...which the government is seeking to eliminate" — a gloved hand pops it with a pin

The beat times above are animation time. The video plays the animation SPEED x faster
(1.5: 20.6 s of animation in a 13.7 s video).

Run:  python3 what_is_scutter.py            (needs pint_sim.npz from sim_pint.py)
      STILLS=2.5,7.0 python3 what_is_scutter.py   (STILLS times are animation time)
"""
import os, sys, math
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slide import *                                   # noqa
from fluid import fluid_image
from sim_pint import half_width, PINT_X

DUR = 20.6                  # animation length (s)
SPEED = 1.5                 # playback speed: the video lasts DUR / SPEED
ANIM_FPS = FPS * SPEED      # animation-time sample rate: the balloon and fragment states are
                            # precomputed at exactly the instants the video frames land on
L = 84                      # left margin
FLOOR = 1310
S_ST = 1.3                  # stage scale: sim pixels -> screen pixels (about the pint's base)
SIM = np.load(os.environ.get('PINT_SIM', os.path.join(HERE, 'pint_sim.npz')))
SIM_FPS = float(SIM['fps'])
PX, PS, PFOAM = SIM['X'], SIM['S'], SIM['foam']
T_SIM0 = float(SIM['t_start'])
T_LIQ = 6.35

# timeline
T_CAP = [1.25, 4.6, 9.7, 14.7]
T_GLASS = (4.9, 5.8)
GLASS_OFF = -0.3            # glass centre-line vs pint profile (sim px): flush, no gap
GLASS_TOP = 324.0           # rim just under the edge of the head, whose crown domes above it
T_INF = (10.15, 11.55)       # balloon inflation
T_POP = 16.8
T_HAND_IN = (15.0, 16.1)
T_JAB = 16.52

F_TITLE = font('med', 84)
F_CAP = font('med', 54)
F_GAEL = font('gael', 64)
F_LAB = font('med', 30)
F_BOXLAB = font('semi', 36)
TRACK_T = -2.6
TRACK_C = -1.4


# ============================================================== puddle surface (final state)
def _surface():
    X = PX[-1]
    sx = PINT_X + (X[:, 0] - PINT_X) * S_ST
    xs = np.arange(0, 1081, 4)
    h = np.zeros_like(xs, float)
    idx = np.clip((sx / 4).astype(int), 0, len(xs) - 1)
    np.maximum.at(h, idx, X[:, 1] * S_ST)
    k = np.ones(5) / 5
    h = np.convolve(h, k, mode='same')
    return xs, h


SURF_X, SURF_H = _surface()


def surface_y(x):
    return FLOOR - np.interp(x, SURF_X, SURF_H)


# ============================================================== balloon + string physics
R_MAX = 124.0
HF = 1.13                    # height/width of the balloon body
L_STRING = 400.0
N_ROPE = 40


def knot_offset(R, hf):
    return R * hf * 1.04 + 0.13 * R     # centre -> knot distance


def simulate_balloon():
    """Pre-compute balloon + string state at every video frame (substepped)."""
    sub = 24
    dt = 1.0 / ANIM_FPS / sub
    A = np.array([PINT_X, surface_y(PINT_X) + 3.0])
    nfr = int(DUR * ANIM_FPS) + 2
    k = A.copy()
    v = np.zeros(2)
    th, om = 0.0, 0.0
    rope = np.tile(A, (N_ROPE + 1, 1)).astype(float)
    rope_prev = rope.copy()
    rest = 0.0
    out = []
    released = False
    t_rel = T_INF[1]
    for fi in range(nfr):
        for s in range(sub):
            t = (fi * sub + s) * dt
            popped = t >= T_POP
            if t >= t_rel and not popped:
                released = True
                tt = t - t_rel
                calm = 1 - ease(prog(t, 15.2, 16.4))
                acc = np.array([0.0, -1400.0])                         # net buoyancy
                acc[0] += calm * (150 * math.sin(0.83 * tt) + 80 * math.sin(1.9 * tt + 1.3))
                acc -= 0.0052 * np.linalg.norm(v) * v                   # quadratic drag
                d = k - A
                dn = np.linalg.norm(d)
                if dn > L_STRING:
                    n = d / dn
                    acc -= n * (900.0 * (dn - L_STRING) + 14.0 * max(0.0, v @ n))
                v = v + acc * dt
                k = k + v * dt
                # attitude: balloon axis follows the string's top segment, lags like a pendulum
                sd = k - rope[2]
                target = math.atan2(sd[0], -sd[1]) if np.linalg.norm(sd) > 1 else 0.0
                target = clamp(target, -0.6, 0.6)
                om += (-38.0 * (th - target) - 5.0 * om) * dt
                th += om * dt
            # ----- string (PBD, verlet)
            if released:
                grav = 2600.0 if popped else 420.0
                vel = (rope - rope_prev) * (0.985 if popped else 0.96)
                rope_prev = rope.copy()
                rope = rope + vel
                rope[:, 1] += grav * dt * dt
                if not popped:
                    rest = min(L_STRING * 1.012, max(rest, np.linalg.norm(k - A) * 1.004))
                seg = rest / N_ROPE
                for _ in range(14):
                    if not popped:
                        rope[0] = k
                    rope[-1] = A
                    dv = rope[1:] - rope[:-1]
                    dl = np.linalg.norm(dv, axis=1) + 1e-9
                    corr = ((dl - seg) / dl)[:, None] * dv * 0.5
                    wa = np.ones((N_ROPE, 1))
                    wb = np.ones((N_ROPE, 1))
                    if not popped:
                        wa[0] = 0.0
                        wb[0] = 2.0
                    wb[-1] = 0.0
                    wa[-1] = 2.0
                    if popped:          # the knot end is heavier (knot + shred of rubber)
                        wa[0] = 0.35
                        wb[0] = 1.65
                    rope[:-1] += corr * wa
                    rope[1:] -= corr * wb
                    # collide with puddle / floor
                    sy = surface_y(rope[:, 0]) - 2.0
                    hit = rope[:, 1] > sy
                    rope[hit, 1] = sy[hit]
                    if popped:
                        rope_prev[hit, 0] = rope[hit, 0] * .6 + rope_prev[hit, 0] * .4
                if not popped:
                    rope[0] = k
            else:
                rope[:] = A
                rope_prev[:] = A
        out.append(dict(k=k.copy(), th=th, rope=rope.copy()))
    return out, A


BAL, ANCHOR = simulate_balloon()


def bal_state(t):
    return BAL[min(len(BAL) - 1, max(0, int(round(t * ANIM_FPS))))]


def balloon_R(t):
    p = prog(t, T_INF[0], T_INF[1])
    R = R_MAX * eout(p, 2.4)
    R *= 1 + 0.035 * math.sin(max(0, t - T_INF[1]) * 15) * math.exp(-max(0, t - T_INF[1]) * 4) * (p >= 1)
    hf = lerp(1.45, HF, ease(p))
    return R, hf


def balloon_path(R, hf):
    p = skia.Path()
    ty = -R * hf
    by = R * hf * 1.04
    p.moveTo(0, ty)
    p.cubicTo(R * 0.56, ty, R, ty * 0.58, R, -0.04 * R)
    p.cubicTo(R, by * 0.46, R * 0.36, by * 0.9, 0, by)
    p.cubicTo(-R * 0.36, by * 0.9, -R, by * 0.46, -R, -0.04 * R)
    p.cubicTo(-R, ty * 0.58, -R * 0.56, ty, 0, ty)
    p.close()
    return p


def draw_balloon(cv, c, th, R, hf):
    cv.save()
    cv.translate(c[0], c[1])
    cv.rotate(math.degrees(th))
    cv.drawPath(balloon_path(R, hf), paint(INK))
    by = R * hf * 1.04
    knot = skia.Path()
    knot.moveTo(0, by - 2)
    knot.lineTo(-0.1 * R, by + 0.13 * R)
    knot.quadTo(0, by + 0.09 * R, 0.1 * R, by + 0.13 * R)
    knot.close()
    cv.drawPath(knot, paint(INK))
    # glossy highlights (monochrome)
    cv.save()
    cv.rotate(-28)
    cv.drawOval(skia.Rect.MakeXYWH(-0.62 * R, -0.78 * R * hf, 0.34 * R, 0.62 * R),
                paint(PAPER, .22, blur=max(1.0, R * 0.07)))
    cv.drawOval(skia.Rect.MakeXYWH(-0.55 * R, -0.66 * R * hf, 0.12 * R, 0.26 * R),
                paint(PAPER, .85, blur=max(.5, R * 0.012)))
    cv.restore()
    cv.restore()


def balloon_centre(st, R, hf):
    off = knot_offset(R, hf)
    th = st['th']
    return st['k'] + np.array([math.sin(th) * off, -math.cos(th) * off])


def draw_rope(cv, pts, w=2.6):
    if len(pts) < 2:
        return
    p = skia.Path()
    p.moveTo(*pts[0])
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i] + pts[i + 1]) / 2
        p.quadTo(pts[i][0], pts[i][1], mx, my)
    p.lineTo(*pts[-1])
    cv.drawPath(p, paint(INK, stroke=w))


# ============================================================== pop fragments
HAND_ANG = -21.0            # degrees; hand reaches down from the upper right
HAND_S = 1.2
_DIR = np.array([-math.cos(math.radians(HAND_ANG)), -math.sin(math.radians(HAND_ANG))])  # tip direction
def make_fragments():
    st = bal_state(T_POP)
    R, hf = balloon_R(T_POP)
    c = balloon_centre(st, R, hf)
    rng = np.random.default_rng(11)
    frs = []
    pin_a = math.atan2(-_DIR[1], -_DIR[0])          # where the pin went in
    for i in range(16):
        a = rng.uniform(0, 2 * math.pi)
        pos = c + np.array([math.cos(a) * R * rng.uniform(.7, .98), math.sin(a) * R * hf * rng.uniform(.7, .98)])
        out = np.array([math.cos(a), math.sin(a)])
        # the tear starts at the puncture: rubber near it snaps away hardest
        near = 0.5 + 0.5 * math.cos(a - pin_a)
        spd = rng.uniform(200, 900) + 500 * near
        vel = out * spd + rng.normal(0, 120, 2) + np.array([0, -140])
        big = i < 6
        size = rng.uniform(22, 34) if big else rng.uniform(8, 16)
        m = int(rng.integers(6, 9))
        ang = np.sort(rng.uniform(0, 2 * math.pi, m))
        rad = size * rng.uniform(.45, 1.0, m)
        shape = np.stack([np.cos(ang) * rad * rng.uniform(1.4, 2.2), np.sin(ang) * rad * .7], 1)
        frs.append(dict(p=pos, v=vel, rot=rng.uniform(0, 360), w=rng.uniform(-1100, 1100), shape=shape,
                        rest=False))
    # integrate per frame
    traj = []
    dt = 1 / ANIM_FPS / 8
    for fi in range(int((DUR - T_POP) * ANIM_FPS) + 2):
        snap = []
        for f in frs:
            for _ in range(8):
                if f['rest']:
                    break
                sp = np.linalg.norm(f['v'])
                f['v'] = f['v'] + (np.array([0, 1500.0]) - 0.0045 * sp * f['v']) * dt
                f['p'] = f['p'] + f['v'] * dt
                f['w'] *= (1 - 2.5 * dt)
                f['rot'] += f['w'] * dt
                if f['p'][1] > surface_y(f['p'][0]) - 3:
                    f['p'][1] = surface_y(f['p'][0]) - 3
                    f['rest'] = True
            snap.append((f['p'].copy(), f['rot'], f['shape'], f['rest']))
        traj.append(snap)
    return traj, c, R, hf


FRAG, POP_C, POP_R, POP_HF = make_fragments()


def draw_shape(cv, pts):
    p = skia.Path()
    n = len(pts)
    # jagged-but-rounded rubber shred
    p.moveTo(*((pts[0] + pts[1]) / 2))
    for i in range(1, n + 1):
        a, b = pts[i % n], pts[(i + 1) % n]
        p.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    p.close()
    cv.drawPath(p, paint(INK))


# ============================================================== gloved hand with pin


def _contact():
    st = bal_state(T_POP)
    R, hf = balloon_R(T_POP)
    c = balloon_centre(st, R, hf)
    # walk back along the pin direction from the centre to the balloon edge (ellipse approx)
    d = -_DIR
    a, b = R, R * hf
    tt = 1 / math.sqrt((d[0] / a) ** 2 + (d[1] / b) ** 2)
    return c + d * tt * 0.985


P_CONTACT = _contact()
P_TARGET = P_CONTACT + _DIR * 10
P_HOVER = P_CONTACT - _DIR * 95
P_OFF = P_HOVER - _DIR * 820


def hand_tip(t):
    if t < T_HAND_IN[0]:
        return P_OFF
    if t < T_HAND_IN[1]:
        return P_OFF + (P_HOVER - P_OFF) * eout(prog(t, *T_HAND_IN), 4)
    if t < T_JAB:
        wob = math.sin((t - T_HAND_IN[1]) * 7) * 3
        return P_HOVER + np.array([0, wob]) - _DIR * 14 * ease(prog(t, T_HAND_IN[1] + .1, T_JAB))
    if t < T_POP:
        a = P_HOVER - _DIR * 14
        return a + (P_TARGET - a) * ein(prog(t, T_JAB, T_POP), 2.4)
    back = P_TARGET - _DIR * 70
    return P_TARGET + (back - P_TARGET) * eout(prog(t, T_POP, T_POP + .55), 3)


# ---- gloved hand: index finger arched over to meet the thumb, middle/ring/little fingers curled
# under; back of the hand, index and thumb share one glove outline. Shirt cuff + black suit sleeve.
def catmull(pts, n=10):
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.array(out)


def finger(joints, widths, n=10):
    """Finger through joint points (base ... tip centre) with a width at each joint; round tip.
    Returns (path, upper_edge, lower_edge) where 'upper' is the left side of travel."""
    c = catmull(joints, n)
    wj = np.asarray(widths, float)
    s = np.linspace(0, len(joints) - 1, len(c))
    w = np.interp(s, np.arange(len(joints)), wj) / 2
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    a, b = c + nrm * w[:, None], c - nrm * w[:, None]
    p = skia.Path()
    p.moveTo(*a[0])
    for q in a[1:]:
        p.lineTo(*q)
    r = w[-1]
    a0 = math.degrees(math.atan2(nrm[-1, 1], nrm[-1, 0]))
    p.arcTo(skia.Rect.MakeXYWH(c[-1, 0] - r, c[-1, 1] - r, 2 * r, 2 * r), a0, -180, False)
    for q in b[::-1]:
        p.lineTo(*q)
    p.close()
    return p, a, b


def blob(pts):
    c = catmull(list(pts) + [pts[0], pts[1]], 12)
    p = skia.Path()
    p.moveTo(*c[0])
    for q in c[1:]:
        p.lineTo(*q)
    p.close()
    return p


def union(paths):
    b = skia.OpBuilder()
    for q in paths:
        b.add(q, skia.PathOp.kUnion_PathOp)
    return b.resolve()


OL = 4.0


def white(cv, path, ol=OL):
    cv.drawPath(path, paint(PAPER))
    cv.drawPath(path, paint(INK, stroke=ol))


def poly(cv, pts, w=2.6):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    cv.drawPath(p, paint(INK, stroke=w))


def _hand_local(cv):
    """Gloved hand pinching the pin, seen from the thumb side (~1.25 units per mm). Pin tip at the
    origin, pin along +x into the hand, y down."""
    # pin
    cv.drawPath(skia.Path.Polygon([skia.Point(0, 0), skia.Point(14, -2), skia.Point(140, -2),
                                   skia.Point(140, 2), skia.Point(14, 2)], True), paint(INK))
    # curled little, ring, middle fingers (back to front): the proximal phalanx runs forward and
    # down from the knuckle, the rest folds back under the palm; they show below the thumb
    for joints, widths in (
            ([(244, -2), (218, 34), (232, 56), (246, 42)], [19, 18, 17, 16]),             # little
            ([(236, -12), (204, 30), (216, 58), (234, 40)], [22, 21, 19, 18]),            # ring
            ([(246, -36), (196, -40), (164, -20), (160, 8)], [23, 22, 21, 20])):          # middle
        white(cv, finger(joints, widths)[0])
    # front silhouette: back of the hand + index finger (arched over the pinch), then the thumb
    palm = blob([(330, -44), (284, -54), (240, -60), (220, -46), (214, -24), (210, 2),
                 (222, 26), (252, 44), (300, 50), (330, 40)])
    index, i_up, i_dn = finger([(236, -42), (180, -62), (140, -44), (116, -12)], [26, 22, 20, 18.5])
    thumb, t_up, t_dn = finger([(304, 18), (238, 38), (172, 24), (121, 9)], [46, 33, 26, 22])
    white(cv, union([palm, index, thumb]))       # one glove outline; the thumb merges into the palm
    poly(cv, [(160, 4), (164, 12), (163, 20)], 2.4)  # thumb knuckle crease
    # joint creases on the index finger
    for (x, y, a) in ((180, -74, 0), (141, -55, 35)):
        cv.save(); cv.translate(x, y); cv.rotate(a)
        poly(cv, [(-3, 0), (1, 5), (2, 10)], 2.4)
        cv.restore()
    # shirt cuff + suit sleeve
    cuff = skia.Path()
    cuff.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(318, -62, 350, 60), 7, 7))
    white(cv, cuff)
    cv.drawCircle(334, 34, 4.5, paint(INK))
    cv.drawPath(skia.Path.Polygon([skia.Point(344, -74), skia.Point(760, -100), skia.Point(760, 104),
                                   skia.Point(344, 74)], True), paint(INK))


def draw_hand(cv, tip):
    cv.save()
    cv.translate(tip[0], tip[1])
    cv.rotate(HAND_ANG)
    cv.scale(HAND_S, HAND_S)
    _hand_local(cv)
    cv.restore()


def hand_point(tip, lx, ly):
    a = math.radians(HAND_ANG)
    x, y = lx * HAND_S, ly * HAND_S
    return np.array([tip[0] + x * math.cos(a) - y * math.sin(a), tip[1] + x * math.sin(a) + y * math.cos(a)])


# ============================================================== text layers
CAPTIONS = [
    None,   # caption 0 is custom (Bunchló highlight box)
    "Excrement resulting from Guinness consumption",
    "represents a sizeable portion of Ireland’s carbon emissions",
    "…which the government is seeking to eliminate",
]
CAP_Y0 = 300
CAP_LH = 66


def draw_title(cv, t):
    words = ['What', 'is', 'scutter?']
    base = 186
    sp = measure(' ', F_TITLE) + TRACK_T
    x = L
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(0, base - 96, W, base + 26))
    pos = []
    for i, w in enumerate(words):
        p = eout(prog(t, 0.15 + i * 0.09, 0.75 + i * 0.09), 4)
        ww = measure(w, F_TITLE, TRACK_T)
        draw_text(cv, w, x, base + (1 - p) * 100, F_TITLE, INK, 1.0, TRACK_T)
        pos.append((x, ww))
        x += ww + sp
    cv.restore()
    # underline "scutter" (as in the reference slide)
    xs = pos[2][0]
    xe = xs + measure('scutter', F_TITLE, TRACK_T)
    p = eio(prog(t, 0.85, 1.35))
    if p > 0:
        line(cv, xs, base + 15, lerp(xs, xe, p), base + 15, 4.5, INK, cap='butt')


def caption_anim(t, k):
    a = T_CAP[k]
    b = T_CAP[k + 1] if k + 1 < len(T_CAP) else 1e9
    pin = prog(t, a, a + 0.55)
    pout = prog(t, b - 0.34, b)
    return pin, pout


def draw_caption_lines(cv, t, k, lines, a0):
    pin, pout = caption_anim(t, k)
    if pin <= 0 or pout >= 1:
        return
    for i, ln in enumerate(lines):
        p = eout(prog(t, a0 + i * 0.08, a0 + i * 0.08 + 0.5), 3)
        y = CAP_Y0 + i * CAP_LH + (1 - p) * 30 - eio(pout) * 18
        draw_text(cv, ln, L, y, F_CAP, INK, p * (1 - pout), TRACK_C)


def draw_captions(cv, t):
    # caption 0: "Derived from the Irish word" + [sciodar]
    pin, pout = caption_anim(t, 0)
    if pin > 0 and pout < 1:
        draw_caption_lines(cv, t, 0, ["Derived from the Irish word"], T_CAP[0])
        y = CAP_Y0 + CAP_LH + 8 - eio(pout) * 18
        rv = prog(t, 1.95, 2.35)
        ta = prog(t, 2.2, 2.55)
        if rv > 0:
            cv.save()
            if pout > 0:
                cv.saveLayerAlpha(None, int(255 * (1 - pout)))
            box_word(cv, 'sciodar', L, y, F_GAEL, reveal=rv, text_a=ta, padx=16,
                     pad_top=50, pad_bot=20)
            if pout > 0:
                cv.restore()
            cv.restore()
    for k in (1, 2, 3):
        lines = wrap(CAPTIONS[k], F_CAP, (W - 2 * L) if k < 3 else 700, TRACK_C)
        draw_caption_lines(cv, t, k, lines, T_CAP[k])


# ============================================================== stage elements
def draw_floor(cv, t):
    p = eio(prog(t, 0.35, 1.1))
    if p > 0:
        cx = W / 2
        hw = (W / 2 - L) * p
        line(cv, cx - hw, FLOOR, cx + hw, FLOOR, 2.2, INK, cap='butt')


def glass_path(dy=0.0):
    hs = np.linspace(0, GLASS_TOP, 60)
    ws = (half_width(hs) + GLASS_OFF) * S_ST
    hs = hs * S_ST
    p = skia.Path()
    p.moveTo(PINT_X - ws[-1], FLOOR - hs[-1] + dy)
    for h, w in zip(hs[::-1], ws[::-1]):
        p.lineTo(PINT_X - w, FLOOR - h + dy)
    for h, w in zip(hs, ws):
        p.lineTo(PINT_X + w, FLOOR - h + dy)
    return p


def draw_glass(cv, t, intro_dy, intro_a):
    pl = prog(t, *T_GLASS)
    dy = -eio(pl) * 300 + intro_dy
    a = intro_a * (1 - ease(prog(t, T_GLASS[0] + .35, T_GLASS[1])))
    if a <= 0:
        return
    cv.saveLayerAlpha(None, int(255 * a))
    cv.drawPath(glass_path(dy), paint(INK, stroke=3.4))
    # glass base (thick bottom), lifts with the glass
    w0 = (half_width(0) + GLASS_OFF) * S_ST
    cv.drawRoundRect(skia.Rect.MakeLTRB(PINT_X - w0, FLOOR - 16 + dy, PINT_X + w0, FLOOR + dy),
                     3, 3, paint(INK, stroke=3.2))
    # reflections
    for off, w, al in ((-64, 8, .55), (-46, 3, .45)):
        p = skia.Path()
        p.moveTo(PINT_X + off - 8, FLOOR - 390 + dy)
        p.lineTo(PINT_X + off + 5, FLOOR - 52 + dy)
        cv.drawPath(p, paint(PAPER, al, stroke=w))
    cv.restore()


def draw_pint_fluid(cv, t, intro_dy, intro_a):
    if t < T_SIM0:
        X = PX[0]
    else:
        # the sim is stored at SIM_FPS; blend neighbouring frames so sped-up playback stays smooth
        f = min(len(PX) - 1.0, (t - T_SIM0) * SIM_FPS)
        i = int(f)
        k = f - i
        X = PX[i] if k < 1e-6 or i + 1 >= len(PX) else PX[i] * (1 - k) + PX[i + 1] * k
    fade = ease(prog(t, T_LIQ + 1.0, T_LIQ + 2.6))
    fw = PFOAM * (1 - fade)
    # mirror particles touching the floor so the surface field doesn't thin out at the base
    Y = X[:, 1].astype(float)
    m = Y < 7.0
    Xs = np.concatenate([X[:, 0], X[m, 0]]).astype(float)
    Ys = np.concatenate([Y, -Y[m]])
    fw = np.concatenate([fw, fw[m]])
    sx = PINT_X + (Xs - PINT_X) * S_ST
    sy = FLOOR - Ys * S_ST
    img, x0, y0 = fluid_image(sx, sy, fw, (0, FLOOR - 480, W, FLOOR + 1), scale=S_ST,
                              floor_band=15)
    pt = skia.Paint(AntiAlias=True)
    pt.setAlphaf(intro_a)
    cv.drawImage(img, x0, y0 + intro_dy, skia.SamplingOptions(), pt)


def draw_labels_pint(cv, t):
    # "A pint of Guinness" (slide-3 style), gone once it starts to melt
    p = prog(t, 1.35, 2.0)
    out = prog(t, T_LIQ - 0.1, T_LIQ + 0.25)
    if p > 0 and out < 1:
        cv.saveLayerAlpha(None, int(255 * (1 - out)))
        ax, ay = PINT_X - (half_width(170) + GLASS_OFF) * S_ST, FLOOR - 170 * S_ST
        ly = FLOOR - 300
        leader(cv, [(ax, ay), (ax - 70, ly), (ax - 122, ly)], eio(p))
        draw_text(cv, 'A pint of Guinness', ax - 134, ly + 10, F_LAB, INK, prog(t, 1.7, 2.1), -0.6,
                  anchor='r')
        cv.restore()
    # "Scutter" black box once the puddle has formed
    p = prog(t, 8.55, 9.1)
    if p > 0:
        ax = 742
        ay = surface_y(ax) + 6
        ly = FLOOR - 178
        leader(cv, [(ax, ay), (782, ly), (814, ly)], eio(p))
        box_word(cv, 'Scutter', 814, ly + 12, F_BOXLAB, reveal=prog(t, 8.9, 9.25), text_a=prog(t, 9.05, 9.35),
                 padx=16, pad_top=37, pad_bot=15, track=-0.5)


def draw_bubbles(cv, t):
    """Gas being captured into the balloon while it inflates."""
    if not (T_INF[0] - .1 < t < T_INF[1] + .2):
        return
    rng = np.random.default_rng(5)
    for i in range(11):
        t0 = T_INF[0] + rng.uniform(-.05, 1.15)
        life = rng.uniform(.35, .55)
        p = prog(t, t0, t0 + life)
        if p <= 0 or p >= 1:
            continue
        sx = PINT_X + rng.uniform(-90, 90)
        sy = surface_y(sx) + 2
        x = lerp(sx, ANCHOR[0], ein(p, 1.6))
        y = lerp(sy, ANCHOR[1] - 4, ein(p, 1.6)) - 18 * math.sin(p * math.pi)
        r = rng.uniform(4, 8) * (1 - p ** 3)
        cv.drawCircle(x, y, r, paint(PAPER))
        cv.drawCircle(x, y, r, paint(INK, stroke=2))


def draw_balloon_layer(cv, t):
    if t < T_INF[0]:
        return
    st = bal_state(t)
    if t < T_POP:
        R, hf = balloon_R(t)
        if t >= T_INF[1]:
            draw_rope(cv, st['rope'])
        c = balloon_centre(st, R, hf)
        draw_balloon(cv, c, st['th'], R, hf)
        # label
        p = prog(t, 12.9, 13.5)
        if p > 0:
            ax = c[0] - R * 0.985
            ay = c[1] + 8
            leader(cv, [(ax, ay), (ax - 54, ay - 46), (ax - 92, ay - 46)], eio(p))
            xr = ax - 104
            f = F_LAB
            w = draw_text(cv, 'CO₂ + CH₄', xr, ay - 46 + 10, f, INK, prog(t, 13.25, 13.6), -0.4,
                          anchor='r')
    else:
        # string + knot fall
        rope = st['rope']
        draw_rope(cv, rope)
        k = rope[0]
        d = rope[0] - rope[1]
        ang = math.degrees(math.atan2(d[1], d[0])) - 90
        cv.save()
        cv.translate(k[0], k[1])
        cv.rotate(ang + 180)
        knot = skia.Path()
        knot.moveTo(0, 0)
        knot.lineTo(-11, 18)
        knot.lineTo(-4, 15)
        knot.lineTo(-7, 30)
        knot.lineTo(3, 20)
        knot.lineTo(9, 27)
        knot.lineTo(11, 16)
        knot.close()
        cv.drawPath(knot, paint(INK))
        cv.restore()
        # fragments
        fi = min(len(FRAG) - 1, int(round((t - T_POP) * ANIM_FPS)))
        for pos, rot, shape, rest in FRAG[fi]:
            cv.save()
            cv.translate(pos[0], pos[1])
            if rest:                    # landed: lies flat on the surface
                cv.translate(0, 3)
                cv.scale(1, 0.32)
            cv.rotate(rot)
            draw_shape(cv, shape)
            cv.restore()
        # burst lines + ring
        e = eout(prog(t, T_POP, T_POP + .32), 2.5)
        if e < 1:
            c = POP_C
            n = 16
            for i in range(n):
                a = i / n * 2 * math.pi + .1
                r1 = POP_R * (1.02 + .55 * e)
                r2 = POP_R * (1.22 + .95 * e)
                ca, sa = math.cos(a), math.sin(a) * POP_HF
                line(cv, c[0] + ca * r1, c[1] + sa * r1, c[0] + ca * r2, c[1] + sa * r2,
                     6 * (1 - e) + 1, INK, 1 - e * e)
            rr = POP_R * (0.9 + 1.0 * e)
            cv.drawOval(skia.Rect.MakeLTRB(c[0] - rr, c[1] - rr * POP_HF, c[0] + rr, c[1] + rr * POP_HF),
                        paint(INK, (1 - e) * .5, stroke=3 * (1 - e) + .5))


def draw_hand_layer(cv, t):
    if t < T_HAND_IN[0]:
        return
    tip = hand_tip(t)
    draw_hand(cv, tip)
    p = prog(t, 16.05, 16.6)
    if p > 0:
        a = hand_point(hand_tip(16.3), 246, 63)
        b = np.array([a[0], a[1] + 128])
        a_now = hand_point(tip, 246, 63)
        leader(cv, [tuple(a_now), tuple(b)], eio(p))
        draw_text(cv, 'Government', min(b[0] + 70, W - L), b[1] + 38, F_LAB, INK, prog(t, 16.35, 16.7), -0.6,
                  anchor='r')


def shake(t):
    if t < T_POP:
        return 0.0, 0.0
    k = math.exp(-(t - T_POP) * 14)
    return 7 * k * math.sin((t - T_POP) * 95), 5 * k * math.cos((t - T_POP) * 120)


# ============================================================== frame
def draw(cv, t):
    draw_title(cv, t)
    draw_captions(cv, t)
    sx, sy = shake(t)
    cv.save()
    cv.translate(sx, sy)
    draw_floor(cv, t)
    ip = eout(prog(t, 0.55, 1.35), 3)
    intro_dy = (1 - ip) * 40
    if ip > 0:
        draw_pint_fluid(cv, t, intro_dy, ip)
        draw_glass(cv, t, intro_dy, ip)
    draw_labels_pint(cv, t)
    draw_bubbles(cv, t)
    draw_balloon_layer(cv, t)
    draw_hand_layer(cv, t)
    cv.restore()


def draw_video(cv, tv):
    draw(cv, tv * SPEED)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render('what_is_scutter', DUR, draw))
    else:
        print(render('what_is_scutter', DUR / SPEED, draw_video))
