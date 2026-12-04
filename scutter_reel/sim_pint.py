"""MLS-MPM simulation of a solid pint of stout liquefying into a yield-stress puddle.

Material model
  * Hencky (logarithmic-strain) hyperelasticity, von Mises plasticity (return mapping).
  * Solid phase: effectively infinite yield stress -> a stiff elastic jelly that wobbles
    when the glass is lifted off.
  * Liquid phase: low yield stress + viscosity -> Bingham-like viscoplastic fluid, which is how
    loose stool actually behaves (it flows, then stops as a puddle of finite thickness).
  * Liquefaction runs from the base upward, so the bottom gives way first and the still-solid
    top drops into it.
  * The head (foam) is a separate, lighter phase (density 0.45) so it rides on top.

Units are screen pixels and seconds, y-up from the floor line. Output: one particle state per
video frame, written to an .npz file that reel.py renders.
"""
import os, sys, time
import numpy as np
from numba import njit

FPS = 30
DX = 5.0
INV_DX = 1.0 / DX
PAD = 3
WIDTH, HEIGHT = 1080.0, 560.0
NX = int(WIDTH / DX) + 2 * PAD + 1
NY = int(HEIGHT / DX) + 2 * PAD + 1
G = 5000.0                      # px/s^2  (real gravity at this scale, slowed ~2x)
SUB = 260                       # substeps per video frame
DT = 1.0 / FPS / SUB

MU_S, LAM_S = 3.0e7, 5.0e7      # solid jelly
MU_F, LAM_F = 6.0e6, 5.0e7      # liquid (bulk modulus kept -> nearly incompressible)
TAU_S, TAU_F = 1.0e12, 1.05e5   # yield stress solid / liquid (Bingham)
ETA_F = 5000.0                  # liquid viscosity

PINT_X = 540.0
H_STOUT, H_HEAD = 292.0, 340.0  # top of stout / crown of the head (px above floor)
HEAD_DOME = 14.0                # head crown sits this far above its edges (meniscus)
PROFILE = np.array([[0, 50], [40, 53], [120, 61], [200, 70], [250, 76], [285, 79],
                    [312, 78.5], [340, 75.5]], float)


def half_width(h):
    return np.interp(h, PROFILE[:, 0], PROFILE[:, 1])


def make_particles(spacing=2.5, seed=3):
    rng = np.random.default_rng(seed)
    pts, foam = [], []
    h = spacing / 2
    while h < H_HEAD:
        w = half_width(h) - 1.0
        x = -w + spacing / 2
        while x < w:
            jx, jy = rng.uniform(-.3, .3, 2) * spacing
            top_ok = True
            if h > H_STOUT:     # domed head, crown proud of the glass rim
                dome = H_HEAD - HEAD_DOME * (x / w) ** 2
                top_ok = h < dome
            if top_ok:
                pts.append((PINT_X + x + jx, h + jy))
                foam.append(1.0 if h > H_STOUT else 0.0)
            x += spacing
        h += spacing
    return np.array(pts, float), np.array(foam, float)


@njit(cache=True, inline='always')
def svd2(a, b, c, d):
    """Closed-form SVD of [[a, b], [c, d]] = Rot(phi) diag(s0, s1) Rot(theta)."""
    E = 0.5 * (a + d)
    Fh = 0.5 * (a - d)
    Gh = 0.5 * (c + b)
    Hh = 0.5 * (c - b)
    Q = np.sqrt(E * E + Hh * Hh)
    R = np.sqrt(Fh * Fh + Gh * Gh)
    a1 = np.arctan2(Gh, Fh)
    a2 = np.arctan2(Hh, E)
    th = 0.5 * (a2 - a1)
    ph = 0.5 * (a2 + a1)
    return np.cos(ph), np.sin(ph), Q + R, Q - R, np.cos(th), np.sin(th)


@njit(cache=True)
def step(x, v, C, F, mass, vol, mu, lam, tauy, eta, gm, gv, dt):
    n = x.shape[0]
    nx, ny = gm.shape
    gm[:, :] = 0.0
    gv[:, :, :] = 0.0
    for p in range(n):
        gx = x[p, 0] * INV_DX + PAD
        gy = x[p, 1] * INV_DX + PAD
        bx = int(gx - 0.5)
        by = int(gy - 0.5)
        fx0 = gx - bx
        fy0 = gy - by
        wx = (0.5 * (1.5 - fx0) ** 2, 0.75 - (fx0 - 1.0) ** 2, 0.5 * (fx0 - 0.5) ** 2)
        wy = (0.5 * (1.5 - fy0) ** 2, 0.75 - (fy0 - 1.0) ** 2, 0.5 * (fy0 - 0.5) ** 2)
        # Hencky stress (Kirchhoff) via SVD
        uc, us, s0, s1, vc, vs = svd2(F[p, 0, 0], F[p, 0, 1], F[p, 1, 0], F[p, 1, 1])
        e0 = np.log(max(s0, 1e-6))
        e1 = np.log(max(s1, 1e-6))
        tr = e0 + e1
        t0 = 2 * mu[p] * e0 + lam[p] * tr
        t1 = 2 * mu[p] * e1 + lam[p] * tr
        # U = [[uc, -us], [us, uc]];  tau = U diag(t0, t1) U^T
        k00 = uc * uc * t0 + us * us * t1
        k01 = uc * us * t0 - us * uc * t1
        k11 = us * us * t0 + uc * uc * t1
        # viscous stress
        k00 += eta[p] * 2 * C[p, 0, 0]
        k11 += eta[p] * 2 * C[p, 1, 1]
        k01 += eta[p] * (C[p, 0, 1] + C[p, 1, 0])
        sc = -dt * vol[p] * 4 * INV_DX * INV_DX
        a00 = sc * k00 + mass[p] * C[p, 0, 0]
        a01 = sc * k01 + mass[p] * C[p, 0, 1]
        a10 = sc * k01 + mass[p] * C[p, 1, 0]
        a11 = sc * k11 + mass[p] * C[p, 1, 1]
        for i in range(3):
            for j in range(3):
                w = wx[i] * wy[j]
                dpx = (i - fx0) * DX
                dpy = (j - fy0) * DX
                gi = bx + i
                gj = by + j
                gv[gi, gj, 0] += w * (mass[p] * v[p, 0] + a00 * dpx + a01 * dpy)
                gv[gi, gj, 1] += w * (mass[p] * v[p, 1] + a10 * dpx + a11 * dpy)
                gm[gi, gj] += w * mass[p]
    for i in range(nx):
        for j in range(ny):
            m = gm[i, j]
            if m > 0:
                vx = gv[i, j, 0] / m
                vy = gv[i, j, 1] / m - dt * G
                if j <= PAD:            # floor: no-slip
                    vx = 0.0
                    if vy < 0:
                        vy = 0.0
                if i <= PAD and vx < 0:
                    vx = 0.0
                if i >= nx - PAD - 1 and vx > 0:
                    vx = 0.0
                if j >= ny - PAD - 1 and vy > 0:
                    vy = 0.0
                gv[i, j, 0] = vx
                gv[i, j, 1] = vy
    for p in range(n):
        gx = x[p, 0] * INV_DX + PAD
        gy = x[p, 1] * INV_DX + PAD
        bx = int(gx - 0.5)
        by = int(gy - 0.5)
        fx0 = gx - bx
        fy0 = gy - by
        wx = (0.5 * (1.5 - fx0) ** 2, 0.75 - (fx0 - 1.0) ** 2, 0.5 * (fx0 - 0.5) ** 2)
        wy = (0.5 * (1.5 - fy0) ** 2, 0.75 - (fy0 - 1.0) ** 2, 0.5 * (fy0 - 0.5) ** 2)
        nvx = 0.0
        nvy = 0.0
        c00 = 0.0
        c01 = 0.0
        c10 = 0.0
        c11 = 0.0
        for i in range(3):
            for j in range(3):
                w = wx[i] * wy[j]
                dpx = (i - fx0) * DX
                dpy = (j - fy0) * DX
                gvx = gv[bx + i, by + j, 0]
                gvy = gv[bx + i, by + j, 1]
                nvx += w * gvx
                nvy += w * gvy
                c00 += 4 * INV_DX * INV_DX * w * gvx * dpx
                c01 += 4 * INV_DX * INV_DX * w * gvx * dpy
                c10 += 4 * INV_DX * INV_DX * w * gvy * dpx
                c11 += 4 * INV_DX * INV_DX * w * gvy * dpy
        v[p, 0] = nvx
        v[p, 1] = nvy
        C[p, 0, 0] = c00
        C[p, 0, 1] = c01
        C[p, 1, 0] = c10
        C[p, 1, 1] = c11
        x[p, 0] = min(max(x[p, 0] + dt * nvx, 0.5), WIDTH - 0.5)
        x[p, 1] = min(max(x[p, 1] + dt * nvy, 0.0), HEIGHT - 0.5)
        # F update
        f00 = (1 + dt * c00) * F[p, 0, 0] + dt * c01 * F[p, 1, 0]
        f01 = (1 + dt * c00) * F[p, 0, 1] + dt * c01 * F[p, 1, 1]
        f10 = dt * c10 * F[p, 0, 0] + (1 + dt * c11) * F[p, 1, 0]
        f11 = dt * c10 * F[p, 0, 1] + (1 + dt * c11) * F[p, 1, 1]
        F[p, 0, 0] = f00
        F[p, 0, 1] = f01
        F[p, 1, 0] = f10
        F[p, 1, 1] = f11
        # von Mises return mapping in Hencky strain
        if tauy[p] < 1e11:
            uc, us, s0, s1, vc, vs = svd2(F[p, 0, 0], F[p, 0, 1], F[p, 1, 0], F[p, 1, 1])
            e0 = np.log(max(s0, 1e-6))
            e1 = np.log(max(s1, 1e-6))
            m = 0.5 * (e0 + e1)
            d0 = e0 - m
            d1 = e1 - m
            nrm = np.sqrt(d0 * d0 + d1 * d1)
            lim = tauy[p] / (2 * mu[p])
            if nrm > lim:
                k = lim / nrm
                e0 = m + d0 * k
                e1 = m + d1 * k
                q0 = np.exp(e0)
                q1 = np.exp(e1)
                # F = U diag(q0, q1) Vt,  U = Rot(phi), Vt = Rot(theta)
                F[p, 0, 0] = uc * q0 * vc - us * q1 * vs
                F[p, 0, 1] = -uc * q0 * vs - us * q1 * vc
                F[p, 1, 0] = us * q0 * vc + uc * q1 * vs
                F[p, 1, 1] = -us * q0 * vs + uc * q1 * vc


def run(out, t_start=4.9, t_liq=6.35, dur=6.0):
    x, foam = make_particles()
    n = len(x)
    rng = np.random.default_rng(7)
    sp = 2.5
    vol = np.full(n, sp * sp)
    rho = np.where(foam > 0, 0.45, 1.0)
    mass = vol * rho
    v = np.zeros((n, 2))
    C = np.zeros((n, 2, 2))
    F = np.tile(np.eye(2), (n, 1, 1))
    h0 = x[:, 1].copy()
    tl = t_liq + 0.42 * (h0 / H_HEAD) + rng.uniform(0, .05, n)   # base liquefies first
    gm = np.zeros((NX, NY))
    gv = np.zeros((NX, NY, 2))
    frames = int(dur * FPS)
    X = np.zeros((frames + 1, n, 2), np.float32)
    S = np.zeros((frames + 1, n), np.float32)
    X[0] = x
    t0 = time.time()
    for f in range(frames):
        for k in range(SUB):
            t = t_start + (f * SUB + k) * DT
            s = np.clip((t - tl) / 0.22, 0, 1)
            s = s * s * (3 - 2 * s)
            mu = MU_S + (MU_F - MU_S) * s
            lam = LAM_S + (LAM_F - LAM_S) * s
            tauy = np.where(s <= 0, TAU_S, np.exp(np.log(4e6) + (np.log(TAU_F) - np.log(4e6)) * s))
            eta = ETA_F * s
            step(x, v, C, F, mass, vol, mu, lam, tauy, eta, gm, gv, DT)
        X[f + 1] = x
        S[f + 1] = s
        if f % 15 == 0:
            print(f'frame {f}/{frames}  vmax={np.abs(v).max():.0f}  {time.time() - t0:.1f}s', flush=True)
    np.savez_compressed(out, X=X, S=S, foam=foam.astype(np.float32), t_start=t_start, fps=FPS)
    print('saved', out, n, 'particles')


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'pint_sim.npz')
