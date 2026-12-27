#!/usr/bin/env python3
"""N14 S1 readers D1-D4 (N14-lead-ruling §1). PREP version: not frozen, no final numbers. Pure numpy/trimesh; the pose part of
D2/D3 (Blender scenes) is in n14_pose_reader.py.

D1 chrome:  gland plane (lowest Z of the white tube at r <= OD/2) - yoke top (highest Z of the fork alloy within 1.5 of the axis)
            + measured stop-to-stop travel. CAD from body STLs; deposited via dep_* hooks (layer Z / d9 path extents).
D2 drop:    body-frame change of mid-axle Z, table pose -> stand-settled pose, from wheel-component centres (axle_centres()).
D3 attitude: atan2(dZ, dX) of the front->rear axle-centre vector (world and body) + reachable-set envelope over guide cock
            extremes, stand pitch, stop/seat sector endpoints and joint alpha with both signs (reach_env()).
D4 seat:    the rod's flat foot annulus rests on the deposited upper envelope of the boss top face; alpha_pitch / alpha_roll from
            the resting plane; pin-to-socket deposited radial clearance in the seated pose (seat()).
usage (self-test / baseline): n14_readers.py RUN_BODY_DIR   (e.g. R13/gear/g8b/run6/stl/body)"""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import ConvexHull

AXIS = dict(W=(167.875, 31.14), B=(184.875, 13.06))
OD = dict(W=2.85, B=2.80)


def _axis(hand):
    x, y = AXIS[hand[0]]
    return x, y * (1 if hand[1] == "R" else -1)


# ------------------------------------------------------------------ D1
def gland_z(tube, hand):
    x, y = _axis(hand)
    v = tube.vertices
    r = np.hypot(v[:, 0] - x, v[:, 1] - y)
    return float(v[r <= OD[hand[0]] / 2 + 1e-6, 2].min())


def yoke_top_z(fork, hand, r_max=1.5):
    x, y = _axis(hand)
    v = fork.vertices
    r = np.hypot(v[:, 0] - x, v[:, 1] - y)
    return float(v[r <= r_max, 2].max())


def chrome_cad(body_dir, hand, travel):
    body_dir = Path(body_dir)
    t = trimesh.load(body_dir / ("%s-tube__body.stl" % hand))
    f = trimesh.load(body_dir / ("%s-fork__body.stl" % hand))
    g, y = gland_z(t, hand), yoke_top_z(f, hand)
    return dict(hand=hand, gland=g, yoke_top=y, static=g - y, travel=travel, chrome=g - y + travel)


def chrome_dep(gland_layer_z, yoke_top_dep, travel):
    """deposited D1: gland = lowest deposited tube layer Z (bottom of the first layer) at r <= OD/2; yoke top from the sideways
    fork's in-layer path extents (d9 bead model) mapped to body Z. Inputs come from the S4 deposit readers (not in PREP)."""
    return gland_layer_z - yoke_top_dep + travel


# ------------------------------------------------------------------ D2 / D3 geometry
def axle_centres(tyre_mesh, n_axle=3):
    """wheel-component centres of one bogie's tyre mesh -> list of axle centres (mean of the L/R wheel pair per axle), sorted
    front (min X) to rear. tyre_mesh in any frame; returned in the same frame."""
    comps = [c for c in tyre_mesh.split(only_watertight=False) if len(c.vertices) > 20]
    cen = np.array([c.bounds.mean(0) for c in comps])            # bbox centre of a wheel = hub centre (torus/cylinder)
    order = np.argsort(cen[:, 0])
    cen = cen[order]
    xs = cen[:, 0]
    # cluster wheels by X into axles
    groups, cur = [], [0]
    for i in range(1, len(xs)):
        if xs[i] - xs[cur[-1]] < 1.0:
            cur.append(i)
        else:
            groups.append(cur); cur = [i]
    groups.append(cur)
    ax = np.array([cen[gi].mean(0) for gi in groups])
    return ax


def attitude_deg(axles):
    """D3: atan2(dZ, dX) of the front -> rear axle-centre vector; positive = rear axle lower (front-up) is NOT assumed:
    we report  +  = front-down (rear axle higher), the A1.5 'front-low' convention: angle = atan2(z_rear - z_front, x_rear - x_front)."""
    d = axles[-1] - axles[0]
    return math.degrees(math.atan2(d[2], d[0]))


def drop(mid_axle_table_body_z, mid_axle_stand_body_z):
    """D2: body-frame mid-axle Z change, table -> stand-settled (positive = axle lower on the stand)."""
    return mid_axle_table_body_z - mid_axle_stand_body_z


def reach_env(hang_endpoints, pitch=(9.70, 10.25), cock=0.0, alpha=0.0, pad_shift=0.0):
    """D3 reachable world attitude set (world = body hang - stand pitch). Enumerates every combination of: the hang endpoints
    (stop/seat sector endpoints, both), stand pitch endpoints, guide cock -/+ at the deposited gap, joint alpha -/+.
    Returns (min, max, the enumerated cases). An endpoint may be dropped only by a contact proof (caller's responsibility)."""
    cases = []
    for h, p, sc, sa in itertools.product(hang_endpoints, pitch, (-1, 1), (-1, 1)):
        w = h + pad_shift - p + sc * cock + sa * alpha
        cases.append(dict(hang=h, pitch=p, cock=sc * cock, alpha=sa * alpha, world=w))
    ws = [c["world"] for c in cases]
    return min(ws), max(ws), cases


# ------------------------------------------------------------------ D4
def seat(face_pts, r_out, r_in=0.0, centre=(0.0, 0.0)):
    """D4: rest a rigid flat annulus (r_in..r_out, centred on the rod axis) on the deposited upper envelope `face_pts` (N x 3,
    axis frame: x body X, y body Y, z along the axis, relative to the nominal Z_J). Gravity along -z through `centre`.
    The resting plane is the upper-convex-hull facet (of the points under the annulus footprint) whose XY projection contains
    the centre. Returns alpha_pitch (rotation in body XZ, deg), alpha_roll (body YZ, deg), plane height at the centre."""
    P = np.asarray(face_pts, float)
    r = np.hypot(P[:, 0] - centre[0], P[:, 1] - centre[1])
    P = P[(r <= r_out + 1e-9) & (r >= r_in - 1e-9)]
    if len(P) < 3:
        raise ValueError("seat: < 3 support points under the annulus")
    if np.ptp(P[:, 2]) < 1e-9:
        return dict(alpha_pitch=0.0, alpha_roll=0.0, z0=float(P[0, 2]), n_support=len(P))
    # upper hull: hull of the points plus a deep copy, keep facets with normal z > 0
    Q = np.r_[P, P * [1, 1, 0] + [0, 0, P[:, 2].min() - 10.0]]
    H = ConvexHull(Q)
    c = np.array(centre, float)
    best = None
    for eq, simp in zip(H.equations, H.simplices):
        n = eq[:3]
        if n[2] <= 1e-9 or np.any(simp >= len(P)):
            continue
        tri = P[simp][:, :2]
        # barycentric containment of the centre
        T = np.c_[tri[1] - tri[0], tri[2] - tri[0]]
        if abs(np.linalg.det(T)) < 1e-14:
            continue
        lam = np.linalg.solve(T, c - tri[0])
        if lam.min() >= -1e-9 and lam.sum() <= 1 + 1e-9:
            z0 = -(eq[3] + n[0] * c[0] + n[1] * c[1]) / n[2]
            if best is None or z0 > best[0]:
                best = (z0, n)
    if best is None:
        raise ValueError("seat: centre outside the support hull (rod would tip off the boss)")
    z0, n = best
    n = n / np.linalg.norm(n)
    ap = math.degrees(math.atan2(-n[0], n[2]))       # tilt in body XZ (+ = plane rises toward +X)
    ar = math.degrees(math.atan2(-n[1], n[2]))       # tilt in body YZ
    return dict(alpha_pitch=ap, alpha_roll=ar, z0=float(z0), n_support=int(len(P)))


def pin_clearance(sock_r_dep, pin_r, pin_len, alpha_deg, offset=0.0):
    """D4 functional: deposited radial clearance between the pin (rigid with the seated rod, tilted by alpha about the foot
    face) and the socket, worst over the pin length. offset = socket-to-rod axis offset in the seated pose. Must be >= 0.02."""
    return sock_r_dep - pin_r - offset - pin_len * math.tan(math.radians(abs(alpha_deg)))


def annulus_face(r_out, r_in=0.0, step=0.01, z=0.0):
    xs = np.arange(-r_out, r_out + 1e-9, step)
    X, Y = np.meshgrid(xs, xs)
    R = np.hypot(X, Y)
    m = (R <= r_out) & (R >= r_in)
    return np.c_[X[m], Y[m], np.full(m.sum(), z)]


# ------------------------------------------------------------------ self-test / N13 baseline
def main():
    out = []
    emit = lambda s: (out.append(s), print(s, flush=True))
    if len(sys.argv) > 1:
        bd = Path(sys.argv[1])
        for h, tr in (("WR", 2.70), ("WL", 2.70), ("BR", 2.40), ("BL", 2.40)):
            c = chrome_cad(bd, h, tr)
            emit("BASELINE D1 %s: gland %.3f, yoke top %.3f, static chrome %.3f, + travel %.2f -> extended %.3f" % (
                h, c["gland"], c["yoke_top"], c["static"], tr, c["chrome"]))
    # D3 baseline: N13 g8b WR WLG with the C15 fork error (g8b wlg.py inputs, hang seat 17.698 / prod 18.106, pad +0.38,
    # T3 tau 2.308, alpha 0.935) -> 4.585 .. 12.029
    lo, hi, _ = reach_env((17.698, 18.106), cock=2.308, alpha=0.935, pad_shift=0.38)
    emit("BASELINE D3 WR (g8b inputs, seat/prod endpoints): %.3f .. %.3f (expected 4.585 .. 12.029) %s" % (
        lo, hi, "REPRODUCED" if abs(lo - 4.585) < 5e-4 and abs(hi - 12.029) < 5e-4 else "MISMATCH"))
    lo, hi, _ = reach_env((17.698, 18.106), cock=2.308, alpha=0.477)
    emit("BASELINE D3 WL (g8b inputs): %.3f .. %.3f (expected 4.663 .. 11.191) %s" % (
        lo, hi, "REPRODUCED" if abs(lo - 4.663) < 5e-4 and abs(hi - 11.191) < 5e-4 else "MISMATCH"))
    # D4 self-test: flat face -> 0; 0.05 edge lift over the 1.49 face span -> atan(0.05/1.49) = 1.92 deg (K2)
    f = annulus_face(0.745, 0.32)
    s0 = seat(f, 0.745, 0.32)
    emit("SELFTEST D4 flat boss face: alpha_pitch %.3f, alpha_roll %.3f (expected 0)" % (s0["alpha_pitch"], s0["alpha_roll"]))
    g = f.copy()
    g[:, 2] = np.where(g[:, 0] >= 0.73, 0.05, 0.0)                                   # K2: 0.05 step on the +X rim band
    s1 = seat(g, 0.745, 0.32)
    emit("SELFTEST D4 K2 0.05 rim-band lift at +X: alpha_pitch %.3f, roll %.3f deg (expected ~atan(0.05/1.49) = %.3f)" % (
        s1["alpha_pitch"], s1["alpha_roll"], math.degrees(math.atan(0.05 / 1.49))))
    g2 = f.copy(); g2[:, 2] = np.where(g2[:, 0] > 0.70, 0.05 * (g2[:, 0] - 0.70) / 0.045, 0.0)
    s2 = seat(g2, 0.745, 0.32)
    emit("INFO D4 ramp lift 0.70..0.745 (single lifted rim point): alpha_pitch %.3f (support pts %d)" % (
        s2["alpha_pitch"], s2["n_support"]))
    emit("SELFTEST D4 pin clearance: socket r 0.38 dep, pin r 0.32, L 0.80, alpha 0 -> %.3f; alpha 1.92 -> %.3f" % (
        pin_clearance(0.38, 0.32, 0.80, 0.0), pin_clearance(0.38, 0.32, 0.80, 1.92)))
    return out


if __name__ == "__main__":
    main()
