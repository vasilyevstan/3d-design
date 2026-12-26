"""C31 R4 sweep / S04 gate (FINAL - C31 F3 l.642-668 binding; Z5 l.1029-1045; FINAL-C C2 / FINAL-D D2 range amendments).

Usage: PY c31sweep.py OUT [partA] [partB] [controls] [--fam wing|body] [--quick]
       Env C31_K=1.25, C31_BASE_GEO=<run4base>/geometry.json, C31_SKIN=<run>/stl (airframe STLs, Gear_*/Stand* excluded).

Frame: the LEG frame (c31geo unit frame: pivot origin, u forward, v outboard, w up). The leg + the hand's airframe skin (socket
included) are fixed; the TRUCK is the moving body: pose(theta, st) = C.rot(truck, theta).translate(-st), the exact inverse of the
c31gstop Pair pose rot_leg(leg + st, theta), so gaps are identical to the gate suite's.

Bodies: truck31 vs leg31 (+ socket + skin of BOTH hands: the unit-frame truck/leg are hand independent, the skin is per hand).
Masks (narrow, analytic, audited): the designed axial thrust bearing only, as FACE-CONFORMING layers MASK_T 0.07 deep -
  truck: material within 0.07 behind the +-v faces on |v| 0.80 in the fork zone u -2.20..+1.80 (cheek / slot inner faces);
  leg:   material within 0.07 behind the +-v faces on |v| 0.64 below Z_OS (lug + paddle faces).
  The bearing pair then reads 0.16 - |dv| + 0.14 >= 0.14 (>= the virtual 0.10 + Lipschitz); nothing without a bearing face is
  masked (a plain slab would also cut the keel / eye material that has no face on the plane: printed as INFO).
  Audit: depth <= 0.07 and removed volume <= 1.05 x 0.07 x (the +-v face area on the plane). Control 6 (whole lug) must FAIL. The pin is a hidden O1.0 wire in no mesh (no bore mask needed).
Play: 8 phi x c {0.095, 0.155} x dv {-0.16, 0, +0.16} about the centre (0, 0, dw_c): wing dw_c 0.225 (slot bottom) over the full
  range + {0.10, -0.025, -0.125} (anywhere in the slot) for theta <= +10; body dw_c 0.125.
Steps 0.25 deg; Lipschitz: the truck point radius R_T (+ play) gives dgap <= R_T * dtheta(rad); every interval with a sample below
  req + R_T*0.125deg + 0.003 is refined at 0.03 deg; the GATE uses the Lipschitz lower bound (sample - R_T * half step).
Zones (Part A, stop solids absent): gate from min theta_H - 0.5 (FINAL-D: wing -13.043 / body -11.332, from the measured G-T3L
  bands) to reach_hi = max(F3 literal 53.5 / climb+0.5 (C31b 10.5; C31 7.5), measured G-C4 max 54.2617 / 10.457 (C31 7.457)) at >= 0.020; virtual (reach_hi, CLIMB + 2.0]
  at >= 0.10; SWEEP_LO -14.5 .. gate start and CLIMB + 2 .. reach_hi + 2 INFO.
Piston: lower oleo (leg w Z_OS..z_trans) vs every truck point with |v| >= cor_hw: >= 0.185 (expected 0.24 at dv 0.16).
INFO: nominal-state (c 0, dv 0) CAD clearance vs R4's 0.25 (FINAL-C C2 text), unmasked and masked.
Part B (both families, COMMITTED stops - wing: PBW level, xbar climb, stub; body FB1: PBW level, tongue floor climb vs the leg
  tongue piece; FINAL-G1 commit): per state theta_H / theta_C = first contact going -/+ (bisection 0.01);
  the first contact must be on the stop solid (gap of the truck minus that solid > 0); over [theta_H, theta_C] gap >= 0.020 with the
  level solid excluded within 0.5 deg of theta_H, the climb solid within 0.5 deg of theta_C, the stub never.
Controls (must FAIL; each prints NEGATIVE CONTROL OK): (1) solid full-width front axle; (2) filled slot; (3) z_trans 3.80;
  body (3): test the actual F3 shoulder as well as measuring the full 3.80 sweep. Compare clean vs 3.80 at the
  wing's 55 degree detector pose only, and clean vs a sleeve down to w 2.00 in the body range at zero degrees.
  (4) cor 1.50 + lower O2.50 at dv +0.20; (5) injected 0.10 axial interference at dv +0.16 between two samples (k + 0.125);
  (6) leg mask widened to the whole lug (audit).
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402
import manifold3d as md  # noqa: E402

import c30geo as G  # noqa: E402
import c31geo as C  # noqa: E402
from c30geo import box, union  # noqa: E402

M = md.Manifold
EPS_V = 1e-6
STEP, FINE = 0.25, 0.03
REQ, REQ_V, REQ_P = 0.020, 0.10, 0.185
NOM_R4 = 0.25
SEARCH = 0.6
CS = (0.095, 0.155)
DVS = (-0.16, 0.0, 0.16)
CENTRE = {"wing": 0.225, "body": 0.125}
EXTRA_W = (0.10, -0.025, -0.125)
EXTRA_TH = 10.0
REACH_LIT = {"wing": 53.5, "body": C.CLIMB["body"] + 0.5}   # C31b: F3 literal body 7.5 -> climb + 0.5 = 10.5
TH_H_MIN = {"wing": -12.543, "body": -10.832}       # run8stop G-T3L wing; run13fbG G-T3L body (FB1 floor_v 1.56)
TH_C_MAX = {"wing": 54.2617, "body": {7.0: 7.457, 10.0: 10.457}[C.CLIMB["body"]]}   # run8stop G-C4-3D wing; body run13fbG (7.0) / C31b build/run08gstop/body2 (10.0)
HANDS = {"wing": ("Gear_L_Wing", "Gear_R_Wing"), "body": ("Gear_L_Body", "Gear_R_Body")}
MASK_T = 0.07          # bearing-layer depth per side: the axial pair then reads 2 x 0.07 = 0.14 at dv 0.16, above the virtual-zone
                       # 0.10 + Lipschitz 0.020 (a 0.03 layer reads 0.06 and fails the virtual zone on the bearing itself; run14sweep_q)
T_PLANE, L_PLANE = C.CHEEK_V0, C.LUG_W / 2           # 0.80 cheek / slot inner faces; 0.64 lug + paddle faces
T_FOOT = (-C.FORK_AFT, C.FORK_FWD, -20.0, 20.0)      # fork zone u -2.20..+1.80 (truck frame), all w
L_FOOT = (-20.0, 20.0, -20.0, C.Z_OS)                # leg below Z_OS
SLAB_T = MASK_T
SKIN_CROP = (-12.0, 12.0, -8.0, 8.0, -4.0, 14.0)
RES, FAILS, CTRL_BAD = {}, [], []
OUT = None


def r4(x):
    return None if x is None else round(float(x), 4)


def log(s):
    print(s, flush=True)
    if OUT is not None:
        with open(OUT / "progress.txt", "a") as fh:
            fh.write(time.strftime("%H:%M:%S ") + s[:300] + "\n")


def report(name, ok, line, control=False):
    if control:
        s = f"{name} -> {'FAIL' if not ok else 'PASS'}: {line}"
        if not ok:
            s += "  NEGATIVE CONTROL OK"
        else:
            s += "  NEGATIVE CONTROL BAD (control passed)"
            CTRL_BAD.append(name)
    else:
        s = f"{name} {'PASS' if ok else 'FAIL'}: {line}"
        if not ok:
            FAILS.append(name)
    log(s)
    RES[name] = dict(ok=bool(ok), line=line, control=control)
    return ok


# ------------------------------------------------------------------ geometry
def bearing_mask(body, plane, foot, t=MASK_T, inward=+1):
    """Face-conforming bearing layer: the body material within t (along v) of the +-v faces lying on |v| = plane inside foot.
    inward +1: the body lies at |v| > plane (truck cheeks); -1: at |v| < plane (leg lug). Built as (air layer next to the face,
    shifted by t into the body) ^ body ^ (the t slab), both sides."""
    u0, u1, w0, w1 = foot
    out = []
    for sg in (1, -1):
        if inward > 0:                       # air at |v| in [plane - t, plane], body beyond
            a0, a1, b0, b1 = plane - t, plane, plane, plane + t
        else:                                # air at |v| in [plane, plane + t], body inside
            a0, a1, b0, b1 = plane, plane + t, plane - t, plane
        lo, hi = (a0, a1) if sg > 0 else (-a1, -a0)
        blo, bhi = (b0, b1) if sg > 0 else (-b1, -b0)
        air = box(u0, u1, lo, hi, w0, w1) - body
        shift = sg * inward * t
        out.append(air.translate((0, shift, 0)) ^ body ^ box(u0, u1, blo, bhi, w0, w1))
    return union(out)


def truck_mask(T, t=MASK_T):
    return bearing_mask(T, T_PLANE, T_FOOT, t, +1)


def leg_mask(L, t=MASK_T):
    return bearing_mask(L, L_PLANE, L_FOOT, t, -1)


def plane_area(m, vplane, footprint):
    """Area of the +-v faces (|n_v| > 0.99) lying on |v| = vplane (+-0.002) inside footprint (u0, u1, w0, w1)."""
    t = m.to_mesh()
    V = np.asarray(t.vert_properties[:, :3], float)
    F = np.asarray(t.tri_verts, np.int64)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a)
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    n = cr / np.maximum(2 * ar[:, None], 1e-15)
    cen = (a + b + c) / 3
    u0, u1, w0, w1 = footprint
    # (the caller clips m to the footprint first, so faces straddling its edge count only their in-footprint part)
    k = (np.abs(n[:, 1]) > 0.99) & (np.abs(np.abs(cen[:, 1]) - vplane) < 0.002) & (cen[:, 0] >= u0) & (cen[:, 0] <= u1) & \
        (cen[:, 2] >= w0) & (cen[:, 2] <= w1)
    return float(ar[k].sum())


def audit(name, body, mask, thick, vplane, footprint, control=False, slab=None):
    removed = (body ^ mask).volume()
    u0, u1, w0, w1 = footprint
    # clip to the footprint before counting: a face triangle whose centroid lies outside the footprint but which extends into
    # it (the leg lug faces continue above Z_OS) was otherwise dropped whole (run16 quick: leg 19.14 counted vs 21.3 in-foot)
    area = plane_area(body ^ box(u0, u1, -vplane - 1.0, vplane + 1.0, w0, w1), vplane, footprint)
    budget = 1.05 * SLAB_T * area
    ok = thick <= SLAB_T + 1e-9 and removed <= budget
    extra = ""
    if slab is not None:                     # INFO: what a plain slab of the same depth would remove (material with no face)
        extra = f"; INFO plain {SLAB_T} slab would remove {r4((body ^ slab).volume())}"
    return report(name, ok, f"mask depth {r4(thick)} (<= {SLAB_T}); removed {r4(removed)} mm3 <= budget {r4(budget)} "
                            f"(1.05 x {SLAB_T} x face area {r4(area)} mm2 on |v| {vplane}){extra}", control=control)


def plain_slab(plane, foot, t, inward):
    u0, u1, w0, w1 = foot
    b0, b1 = (plane, plane + t) if inward > 0 else (plane - t, plane)
    return union([box(u0, u1, b0, b1, w0, w1), box(u0, u1, -b1, -b0, w0, w1)])


def load_skin(g, root):
    """Airframe skin of hand g (socket included) in the unit frame, cropped to SKIN_CROP. Returns (manifold or None, names)."""
    u = C.unit_info(g)
    X, Y, Z0, o = u["X"], u["Y"], u["Z0"], u["o"]
    u0, u1, v0, v1, w0, w1 = SKIN_CROP
    crop = box(u0, u1, v0, v1, w0, w1)
    parts, names, near = [], [], []
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    for p in sorted(Path(root).glob("*.stl")):
        if p.name.startswith(("Gear_", "Stand")):
            continue
        b = p.read_bytes()
        nt = int.from_bytes(b[80:84], "little")
        tri = np.frombuffer(b[84:84 + 50 * nt], dtype=dt)["v"].reshape(-1, 3).astype(float)
        q = G.from_aircraft_pts(tri, X, Y, Z0, o)
        lo, hi = q.min(0), q.max(0)
        if hi[0] < u0 or lo[0] > u1 or hi[1] < v0 or lo[1] > v1 or hi[2] < w0 or lo[2] > w1:
            continue
        key = np.round(q, 5)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        f = inv.reshape(-1, 3)
        if o > 0:                            # x -> -u with v = +(y - Y) is a reflection (det -1): flip the winding
            f = f[:, [0, 2, 1]]
        m = M(md.Mesh(vert_properties=np.asarray(uniq, np.float32), tri_verts=np.asarray(f, np.uint32)))
        if m.status() != md.Error.NoError or m.is_empty():
            raise SystemExit(f"skin {p.name}: not a manifold ({m.status()})")
        c = m ^ crop
        if not c.is_empty():
            parts.append(c)
            names.append(p.name)
    return (union(parts) if parts else None), names


def pose(T, th, st):
    return C.rot(T, th).translate((-st[0], -st[1], -st[2]))


def disk(fam, centre, cs=CS, dvs=DVS):
    out = []
    for c in cs:
        for k in range(8):
            ph = math.radians(45.0 * k)
            du, dw = c * math.cos(ph), centre + c * math.sin(ph)
            for dv in dvs:
                out.append((f"dwc{centre:+.3f} c{c:.3f} phi{45 * k:03d} dv{dv:+.2f}", (round(du, 6), dv, round(dw, 6))))
    return out


def grid(a, b, step=STEP, base=C.SWEEP_LO):
    """Samples on the global SWEEP_LO + n*step grid covering [a, b] (end points included)."""
    n0 = math.floor((a - base) / step + 1e-9)
    n1 = math.ceil((b - base) / step - 1e-9)
    g = [base + n * step for n in range(n0, n1 + 1)]
    g = [x for x in g if a - 1e-9 <= x <= b + 1e-9]
    if not g or g[0] > a + 1e-9:
        g.insert(0, a)
    if g[-1] < b - 1e-9:
        g.append(b)
    return g


class Sweeper:
    """One truck vs fixed bodies. req(theta) gives the gate clearance (None = INFO)."""

    def __init__(self, fam, truck, leg, *, cor_hw=C.COR_HW, z_os=C.Z_OS, z_trans=C.Z_TRANS, skins=None, label=""):
        self.fam, self.label = fam, label
        self.mT, self.mL = truck_mask(truck), leg_mask(leg)
        self.T = truck - self.mT
        self.L = leg - self.mL
        self.T_raw, self.L_raw = truck, leg
        self.piston = leg ^ box(-20, 20, -20, 20, z_os, z_trans)
        self.T_lat = truck ^ union([box(-30, 30, cor_hw, 30, -30, 30), box(-30, 30, -30, -cor_hw, -30, 30)])
        self.skins = skins or {}
        V = np.asarray(truck.to_mesh().vert_properties[:, :3], float)
        self.R = float(np.sqrt(V[:, 0] ** 2 + V[:, 2] ** 2).max()) + 0.155 + 0.35
        self.Lip = self.R * math.pi / 180.0                     # mm per degree
        self.n = 0

    def gap(self, T, th, st, other):
        self.n += 1
        P = pose(T, th, st)
        g = P.min_gap(other, SEARCH)
        if g <= 1e-9:
            v = (P ^ other).volume()
            if v > EPS_V:
                return -v
            return 0.0
        return g

    def run_state(self, st, ths, req, *, T=None, piston=True, stop_on_fail=False, sample_only=False):
        """Sample ths, refine low intervals at FINE. Returns dict with the bound min, the sample min, piston min, failures."""
        T = self.T if T is None else T
        tf = T if callable(T) else (lambda th: T)
        gs = [self.gap(tf(th), th, st, self.L) for th in ths]
        best = dict(bound=9.9, at=None, smin=9.9, sat=None, inter=None, fail=None, pmin=9.9, pat=None, pbound=9.9, samples=[])
        half = STEP / 2

        def upd(th, g, hs):
            b = g - self.Lip * hs if g > 0 else g
            if g < best["smin"]:
                best["smin"], best["sat"] = g, th
            if b < best["bound"]:
                best["bound"], best["at"] = b, th
            if g < 0 and best["inter"] is None:
                best["inter"] = (th, -g)
            rq = req(th)
            if rq is not None and b < rq and best["fail"] is None:
                best["fail"] = (th, g, b, rq)

        for i, th in enumerate(ths):
            hs = half if len(ths) > 1 else 0.0
            rq = req(th)
            thr = (rq if rq is not None else REQ) + self.Lip * half + 0.003
            if not sample_only and gs[i] < thr:
                # refine both neighbouring intervals at FINE
                lo = ths[i - 1] if i > 0 else th
                hi = ths[i + 1] if i + 1 < len(ths) else th
                lo, hi = min(lo, hi), max(lo, hi)
                fs = np.arange(lo, hi + 1e-9, FINE)
                for f in fs:
                    upd(f, self.gap(tf(f), f, st, self.L), FINE / 2)
                hs = FINE / 2
            upd(th, gs[i], hs)
            best["samples"].append((th, gs[i]))
            if stop_on_fail and best["fail"] is not None:
                return best
        if piston:
            for th in ths:
                if req(th) is None:
                    continue
                self.n += 1
                P = pose(self.T_lat, th, st)
                g = P.min_gap(self.piston, SEARCH)
                if g <= 1e-9 and (P ^ self.piston).volume() > EPS_V:
                    g = -(P ^ self.piston).volume()
                b = g - self.Lip * half
                if g < best["pmin"]:
                    best["pmin"], best["pat"] = g, th
                best["pbound"] = min(best["pbound"], b)
                if stop_on_fail and b < REQ_P:
                    break
        return best

    def skin_gap(self, states, ths):
        out = {}
        for h, S in self.skins.items():
            if S is None:
                out[h] = None
                continue
            m = 9.9
            for _, st in states:
                for th in ths:
                    self.n += 1
                    m = min(m, pose(self.T_raw, th, st).min_gap(S, 3.0))
            out[h] = m
        return out


# ------------------------------------------------------------------ zones
def zones(fam):
    lo_gate = TH_H_MIN[fam] - 0.5
    reach_hi = max(REACH_LIT[fam], TH_C_MAX[fam])
    v_hi = C.CLIMB[fam] + C.VIRTUAL
    info_hi = reach_hi + 2.0

    def req(th):
        if th < lo_gate - 1e-9:
            return None
        if th <= reach_hi + 1e-9:
            return REQ
        if th <= v_hi + 1e-9:
            return REQ_V
        return None
    return dict(lo_gate=lo_gate, reach_hi=reach_hi, v_hi=v_hi, info_hi=max(info_hi, v_hi), lo=C.SWEEP_LO), req


def run_part(SW, fam, states, ths, req, label, stop_on_fail=False, sample_only=False, T=None, piston=True):
    agg = dict(bound=9.9, at=None, st=None, smin=9.9, sat=None, pmin=9.9, pat=None, pst=None, pbound=9.9, inter=[], fails=[],
               per_th={})
    for lab, st in states:
        b = SW.run_state(st, ths, req, T=T, piston=piston, stop_on_fail=stop_on_fail, sample_only=sample_only)
        for th, g in b["samples"]:
            agg["per_th"][th] = min(agg["per_th"].get(th, 9.9), g)
        if b["smin"] < agg["smin"]:
            agg["sat"] = b["sat"]
        if b["bound"] < agg["bound"]:
            agg.update(bound=b["bound"], at=b["at"], st=lab)
        agg["smin"] = min(agg["smin"], b["smin"])
        if b["pmin"] < agg["pmin"]:
            agg.update(pmin=b["pmin"], pat=b["pat"], pst=lab)
        agg["pbound"] = min(agg["pbound"], b["pbound"])
        if b["inter"]:
            agg["inter"].append((lab, b["inter"]))
        if b["fail"]:
            agg["fails"].append((lab, b["fail"]))
        if stop_on_fail and (b["fail"] or (piston and b["pbound"] < REQ_P)):
            break
    return agg


def fmt_agg(a):
    s = (f"min gap bound {r4(a['bound'])} at th {r4(a['at'])} [{a['st']}], sample min {r4(a['smin'])}; piston lateral min "
         f"{r4(a['pmin'])} (bound {r4(a['pbound'])}) at th {r4(a['pat'])} [{a['pst']}]; interference states {len(a['inter'])}")
    if a["inter"]:
        lab, (th, v) = a["inter"][0]
        s += f" (first {lab} th {r4(th)} vol {v:.6f})"
    if a["fails"]:
        lab, (th, g, b, rq) = a["fails"][0]
        s += f"; clause fails {len(a['fails'])} (first {lab} th {r4(th)} gap {r4(g)} bound {r4(b)} < {rq})"
    return s


# ------------------------------------------------------------------ Part A
def body_f3(leg, control=False):
    """F3: inspect the post-trim solid, not the z_trans parameter or a clipped lower-oleo section."""
    # From above the paddle blend to below the first collar. Include the complete
    # turned section and the -0.64 bed flat. The reference is independent of leg31.
    zone = box(-2., 2., -2., 2., 3.59, 5.30)
    ref = (C.cyl_z(1.15, 0, 0, 3.59, 5.20, C.Q) + C.cyl_z(1.425, 0, 0, 5.20, 5.30, C.Q))
    ref = ref ^ box(-2., 2., -0.64, 2., 3.59, 5.30)
    actual = leg ^ zone
    excess, missing = (actual - ref).volume(), (ref - actual).volume()
    name = "SWEEP-CTL3 body z_trans 3.80 F3" if control else "SWEEP-F3 body"
    report(name, abs(excess) <= EPS_V and abs(missing) <= EPS_V,
           f"O2.30 -> O2.85 at w 5.20, flat -0.64; excess {excess:.7f}, missing {missing:.7f} mm3", control=control)


def part_a(fam, skins, quick=False):
    z, req = zones(fam)
    T, ti = C.truck31(fam)
    leg, li = C.leg31(HANDS[fam][0], truck=T)
    if fam == "body":
        body_f3(leg)
    SW = Sweeper(fam, T, leg, skins=skins, label="A")
    log(f"[A {fam}] R_T+play {r4(SW.R)} -> Lipschitz {r4(SW.Lip * STEP / 2)} per half step; zones {json.dumps({k: r4(v) for k, v in z.items()})}")
    # audit
    audit(f"SWEEP-MASK-T {fam}", T, SW.mT, MASK_T, T_PLANE, T_FOOT, slab=plain_slab(T_PLANE, T_FOOT, MASK_T, +1))
    audit(f"SWEEP-MASK-L {fam}", leg, SW.mL, MASK_T, L_PLANE, L_FOOT, slab=plain_slab(L_PLANE, L_FOOT, MASK_T, -1))
    ths = grid(z["lo"], z["info_hi"])
    sts = disk(fam, CENTRE[fam])
    if quick:
        sts = sts[::7]
    t0 = time.time()
    a = run_part(SW, fam, sts, ths, req, "A")
    log(f"[A {fam}] main centre {CENTRE[fam]}: {len(sts)} states x {len(ths)} th, {SW.n} evaluations, {time.time() - t0:.0f} s")
    ex = None
    if fam == "wing":
        ths2 = grid(z["lo"], EXTRA_TH)
        sts2 = [s for c in EXTRA_W for s in disk(fam, c)]
        if quick:
            sts2 = sts2[::7]
        ex = run_part(SW, fam, sts2, ths2, req, "A-extra")
        log(f"[A {fam}] extra centres {EXTRA_W} th <= {EXTRA_TH}: {len(sts2)} states; {SW.n} evaluations")
    # zone minima (INFO split): recompute per zone cheaply from the agg is not stored; report the gate result
    ok_gap = not a["fails"] and not a["inter"] and (ex is None or (not ex["fails"] and not ex["inter"]))
    report(f"SWEEP-A {fam}", ok_gap, "gate zone [" + f"{r4(z['lo_gate'])}, {r4(z['reach_hi'])}] >= {REQ}, ({r4(z['reach_hi'])}, "
           f"{r4(z['v_hi'])}] >= {REQ_V} (Lipschitz bound, no interference): main " + fmt_agg(a) +
           ("" if ex is None else "; extra centres " + fmt_agg(ex)))
    pm = min(a["pbound"], ex["pbound"] if ex else 9.9)
    report(f"SWEEP-PISTON {fam}", pm >= REQ_P, f"lower oleo (w {C.Z_OS}..{C.Z_TRANS}) vs truck |v| >= {C.COR_HW}: min "
           f"{r4(min(a['pmin'], ex['pmin'] if ex else 9.9))} (bound {r4(pm)}) >= {REQ_P} (ruled expectation 0.22-0.24)")
    # INFO zones: per-zone minima over the main disk at the sample points
    zinfo = {}
    for zn, (z0, z1) in {"below gate": (z["lo"], z["lo_gate"] - 1e-6), "reachable": (z["lo_gate"], z["reach_hi"]),
                         "virtual": (z["reach_hi"] + 1e-6, z["v_hi"]), "beyond": (z["v_hi"] + 1e-6, z["info_hi"])}.items():
        tz = [t for t in ths if z0 - 1e-9 <= t <= z1 + 1e-9]
        if not tz:
            continue
        m = min(a["per_th"][t] for t in tz)
        zinfo[zn] = (r4(tz[0]), r4(tz[-1]), r4(m))
    log(f"INFO SWEEP-A {fam} per-zone sample minima (masked): {zinfo}")
    # nominal-state INFO vs R4 0.25
    nst = (0.0, 0.0, CENTRE[fam])
    tr = [t for t in ths if z["lo_gate"] - 1e-9 <= t <= z["reach_hi"] + 1e-9]
    nm = min(SW.gap(SW.T, t, nst, SW.L) for t in tr)
    nu = min(SW.gap(SW.T_raw, t, nst, SW.L_raw) for t in tr)
    log(f"INFO SWEEP-NOM {fam}: nominal state (c 0, dv 0, dw {CENTRE[fam]}) CAD clearance over the reachable range: masked "
        f"{r4(nm)}, unmasked {r4(nu)} (R4/FINAL-C text 0.25 CAD; the unmasked value is the designed lug/cheek axial "
        f"0.16 and the piston/rail 0.40 - 1.15 design; F3 l.651 binds: >= 0.020 beyond play + 0.185 piston)")
    # skin (both hands), every 1.0 deg, all main states
    sk = SW.skin_gap(sts, grid(z["lo"], z["info_hi"], 1.0))
    skok = all(v is None or v - SW.Lip * 0.5 >= REQ for v in sk.values())
    report(f"SWEEP-SKIN {fam}", skok, "truck vs airframe skin + socket per hand (1.0 deg, bound -Lip*0.5): " +
           ", ".join(f"{h} {'no skin within crop ' + str(SKIN_CROP) if v is None else r4(v)}" for h, v in sk.items()))
    RES[f"SWEEP-A {fam} data"] = dict(main=a, extra=ex, zones=zinfo, skin=sk, n=SW.n)
    return SW, T, leg, z, req


# ------------------------------------------------------------------ controls
def ctl_sweep(name, fam, truck, leg, req, ths, sts, *, cor_hw=C.COR_HW, z_trans=C.Z_TRANS):
    SW = Sweeper(fam, truck, leg, cor_hw=cor_hw, z_trans=z_trans, label=name)
    a = run_part(SW, fam, sts, ths, req, name, stop_on_fail=True)
    bad = bool(a["fails"] or a["inter"] or a["pbound"] < REQ_P)
    report(name, not bad, fmt_agg(a) + f"; {SW.n} evaluations", control=True)


def ctl1_bar(fam):
    """The CTL1 solid front-axle bar in the UNIT frame (D-C31-SW-4, FINAL-G2 (1))."""
    _, tinf = C.truck31(fam)
    return C._cyl_y(C.AR, C.A, C.AH, -(C.DUAL + 0.3 * C.K), C.DUAL + 0.3 * C.K, C.Q).translate(
        (-tinf["u_p"], 0, -tinf["h_p"]))


CTL1R_DEG = 36.0                                                   # FINAL-G2 (3): ruled; never tuned


def ctl1r(fam, T, leg, z, req):
    """FINAL-G2 (3) CTL1r: the CTL1 unit-frame bar rigidly rotated WITH the truck about the pin axis by +36.0 deg (climb sense),
    i.e. at truck angle th it sits where the nominal bar sits at th + 36. Run on the UNCHANGED gate: ruled range lo..v_hi, the
    same play disk, steps, masks and req; no early stop, so theta / play state / volume of every interference are reported.
    Must FAIL (lead: first interference near +1.5 deg, bound about -0.74 at +9.0)."""
    ths = grid(z["lo"], z["v_hi"])
    sts = disk(fam, CENTRE[fam])
    bar_r = C.rot(ctl1_bar(fam), CTL1R_DEG)                       # pose(T', th) = rot(rot(bar, 36), th) = rot(bar, th + 36)
    Tr = union([T, bar_r])
    SWr = Sweeper(fam, Tr, leg, label="ctl1r")
    a = run_part(SWr, fam, sts, ths, req, "ctl1r", stop_on_fail=False)
    # first contact per interfering state, bisected to 0.01 deg from the range start (climb direction)
    firsts = []
    for lab, (th_i, v_i) in a["inter"]:
        st = dict(sts)[lab]
        thc, thh = first_contact(SWr, Tr, st, +1, ths[0], ths[-1])
        firsts.append((lab, r4(thh) if thh is not None else None, r4(th_i), round(v_i, 6)))
    firsts.sort(key=lambda t: (9e9 if t[1] is None else t[1]))
    bad = bool(a["fails"] or a["inter"] or a["pbound"] < REQ_P)
    pt9 = a["per_th"].get(ths[-1])
    RES[f"SWEEP-CTL1r {fam}"] = dict(agg={k: v for k, v in a.items() if k != "per_th"}, firsts=firsts, at_hi=pt9,
                                     deg=CTL1R_DEG, range=[ths[0], ths[-1]], states=len(sts), n=SWr.n)
    report(f"SWEEP-CTL1r {fam} CTL1 bar rotated rigidly +{CTL1R_DEG} deg with the truck, ruled range [{r4(ths[0])}, "
           f"{r4(ths[-1])}] x {len(sts)} play states", not bad,
           fmt_agg(a) + f"; sample min at th {r4(ths[-1])}: {r4(pt9)}; first contact (bisected 0.01) per interfering state: "
           f"{firsts[:6]}{' ...' if len(firsts) > 6 else ''} ({len(firsts)} states); {SWr.n} evaluations", control=True)


def body_ctl3(T, leg, L3, req, ths, sts):
    """C31b's low V relief, not the sleeve, hit at -14.5 deg. Keep the full sweep as measured evidence."""
    if "SWEEP-F3 body" not in RES:
        body_f3(leg)
    body_f3(L3, control=True)
    sw = Sweeper("body", T, L3, z_trans=3.80, label="ctl3")
    a = run_part(sw, "body", sts, ths[::-1], req, "ctl3", stop_on_fail=False)
    RES["SWEEP-CTL3 body measured"] = dict(agg=a, n=sw.n, states=len(sts), angles=[ths[0], ths[-1]])
    log(f"INFO SWEEP-CTL3 body 3.80 motion only, {ths[0]}..{ths[-1]} x {len(sts)}: {fmt_agg(a)}; {sw.n} evaluations")

    # Same truck, axial and radial offsets, bearing masks and contact test in
    # both halves of each pair. 55 is a detector exercise, NOT body travel.
    lab, st = disk("body", CENTRE["body"])[2]   # c .095, phi 0, dv +.16
    clean = Sweeper("body", T, leg, label="ctl3-clean")
    sleeve = C.cyl_z(1.425, 0, 0, 2., 5.21, C.Q) ^ box(-2., 2., -0.64, 2., 2., 5.21)
    low = Sweeper("body", T, leg + sleeve, label="ctl3-low")
    for tag, th, bad, fault in (("3x", 55., sw, "3.80 detector only"), ("3i", 0., low, "2.00 in range")):
        g0 = clean.gap(clean.T, th, st, clean.L)
        g1 = bad.gap(bad.T, th, st, bad.L)
        line = f"th {th} [{lab}] clean {g0:.7f}, fault {g1:.7f} (positive gap mm, negative overlap mm3)"
        report(f"SWEEP-PAIR{tag} body {fault}", g0 >= REQ, line)
        # Demand an actual intersection, not merely a small positive clearance.
        report(f"SWEEP-CTL{tag} body {fault}", not (g1 < -EPS_V), line, control=True)


def controls(fam, T, leg, z, req, quick=False):
    g = HANDS[fam][0]
    ths = grid(z["lo"], z["v_hi"])
    sts = disk(fam, CENTRE[fam])
    # most-likely-first ordering for early exit: dv +0.16 first
    sts = sorted(sts, key=lambda s: -s[1][1])
    T1, _ = C.truck31(fam, solid_front_axle=True)
    if fam == "body":
        # D-C31-SW-4: on the BODY family the leg never reaches the front-axle bar inside the swept range, so control 1 cannot
        # fail by geometry. Measure that (bar alone vs leg, whole disk, whole range) and prove the detector on the body
        # geometry with the same solid bar over an extended range (must FAIL). The ruled-range line is still printed.
        bar = ctl1_bar(fam)                                     # T frame -> UNIT frame (first SW-4 coding left it in T frame)
        SWb = Sweeper(fam, T, leg, label="ctl1-bar")
        mb = min(SWb.gap(bar, th, st, SWb.L) for th in ths for _, st in sts)
        log(f"INFO SWEEP-CTL1 body applicability: solid bar alone vs body leg over the ruled range [{r4(ths[0])}, "
            f"{r4(ths[-1])}] x {len(sts)} play states: min gap {r4(mb)} (> 0 -> control 1 cannot fail on body; D-C31-SW-4)")
        RES["SWEEP-CTL1 body bar gap"] = mb
        if mb > REQ:
            log(f"SWEEP-CTL1 body solid full-width front axle -> NOT APPLICABLE on the body range (bar >= {r4(mb)} from the "
                f"leg); detector check CTL1x below must FAIL")
            # the unit-frame bar first meets the body leg between 35 and 38 deg (0.0608 / -0.0192, run21 probe) -> extend to 45
            thx = grid(z["v_hi"], 45.0)[::-1]
            ctl_sweep(f"SWEEP-CTL1x body solid full-width front axle, range extended {r4(z['v_hi'])}..45 (detector check, "
                      f"FINAL-G2 (2))", fam, T1, leg, lambda th: REQ, thx, sts)
            ctl1r(fam, T, leg, z, req)                          # FINAL-G2 (3): the gate's own body control 1
        else:
            ctl_sweep(f"SWEEP-CTL1 {fam} solid full-width front axle", fam, T1, leg, req, ths[::-1], sts)
    else:
        ctl_sweep(f"SWEEP-CTL1 {fam} solid full-width front axle", fam, T1, leg, req, ths[::-1], sts)
    T2, _ = C.truck31(fam, filled_slot=True)
    ctl_sweep(f"SWEEP-CTL2 {fam} filled slot", fam, T2, leg, req, ths, sts)
    L3, _ = C.leg31(g, truck=T, z_trans=3.80)
    if fam == "body":
        body_ctl3(T, leg, L3, req, ths, sts)
    else:
        ctl_sweep(f"SWEEP-CTL3 {fam} z_trans 3.80", fam, T, L3, req, ths[::-1], sts, z_trans=3.80)
    T4, _ = C.truck31(fam, cor_hw=1.50)
    L4, _ = C.leg31(g, truck=T4, oleo=(2.50, 2.85))
    st4 = disk(fam, CENTRE[fam], dvs=(0.20, -0.20))
    ctl_sweep(f"SWEEP-CTL4 {fam} cor 1.50 + lower O2.50 at dv +-0.20", fam, T4, L4, req, ths[::-1], st4, cor_hw=1.50)
    # (5) injected interference between two samples
    k = 20.0 if fam == "wing" else 2.0
    ts = k + STEP / 2
    needle = box(-0.005, 0.005, 6.0, 6.5, -6.2, -5.8)
    plate = C.rot(box(-0.005, 0.005, 5.24, 5.94, -6.5, -5.5), ts)
    T5, L5 = union([T, needle]), union([leg, plate])
    SW5 = Sweeper(fam, T5, L5, label="ctl5")
    w5 = grid(k - 1.0, k + 1.0)
    st0 = [s for s in disk(fam, CENTRE[fam]) if abs(s[1][0]) < 1e-9 and s[1][1] > 0.1]     # du 0, dv +0.16 (phi 90 / 270)
    a_s = run_part(SW5, fam, st0, w5, req, "ctl5s", sample_only=True, piston=False)
    a_r = run_part(SW5, fam, st0, w5, req, "ctl5r", piston=False)
    st00 = [s for s in disk(fam, CENTRE[fam]) if abs(s[1][0]) < 1e-9 and abs(s[1][1]) < 1e-9]
    a_0 = run_part(SW5, fam, st00, w5, req, "ctl5dv0", piston=False)
    bad = bool(a_r["fails"] or a_r["inter"])
    report(f"SWEEP-CTL5 {fam} injected 0.10 axial at dv +0.16, theta* {ts} (between samples {k} / {k + STEP})", not bad,
           f"sample-only: min {r4(a_s['smin'])} at th {r4(a_s['sat'])}, interference {'found' if a_s['inter'] else 'NOT found'}; "
           f"refined: min {r4(a_r['smin'])}, interference {'found ' + str([(l, r4(t), round(v, 6)) for l, (t, v) in a_r['inter']]) if a_r['inter'] else 'NOT found'}; "
           f"dv 0 states (no overlap expected): min {r4(a_0['smin'])}", control=True)
    # (6) whole-lug mask audit
    whole = box(-20, 20, -C.LUG_W / 2, C.LUG_W / 2, -20, C.Z_OS)
    audit(f"SWEEP-CTL6 {fam} leg mask widened to the whole lug", leg, whole, C.LUG_W / 2, L_PLANE, L_FOOT, control=True)


# ------------------------------------------------------------------ Part B (wing, committed stops)
def first_contact(SW, Tfull, st, sign, start, end, coarse=1.0):
    """Moving from start toward end; returns (th_clear, th_hit) bisected to 0.01, or (end, None)."""
    a = start
    if SW.gap(Tfull, a, st, SW.L) < 0:
        return None, a
    while sign * (end - a) > 1e-9:
        b = a + sign * coarse
        if sign * (b - end) > 0:
            b = end
        if SW.gap(Tfull, b, st, SW.L) < 0:
            lo, hi = a, b
            while abs(hi - lo) > 0.01:
                m = 0.5 * (lo + hi)
                if SW.gap(Tfull, m, st, SW.L) < 0:
                    hi = m
                else:
                    lo = m
            return lo, hi
        a = b
    return end, None


def b_state(SW, Lv, Cl, fam, lab, st, agg, extra=False):
    """Part B for one play state (D-C31-SW-2 derived windows). Appends to agg; returns (lo, wL, wC, hi)."""
    Tm = SW.T
    T_noL, T_noC = Tm - Lv, Tm - Cl
    thHc, thH = first_contact(SW, Tm, st, -1, 0.0, C.SWEEP_LO - 1.0)
    thC = None
    if extra:
        hi = EXTRA_TH
    else:
        thCc, thC = first_contact(SW, Tm, st, +1, 0.0, C.CLIMB[fam] + C.VIRTUAL + 1.0)
        # the swept range ends at the last CLEAR angle (<= 0.01 before the bisected touch thC)
        hi = thCc if thC is not None else C.CLIMB[fam] + C.VIRTUAL
    # face-ID: at the contact angle the truck without that stop solid must be clear
    if thH is not None:
        agg["thH"].append(thH)
        g_id = SW.gap(T_noL, thH, st, SW.L)
        if g_id <= 0:
            agg["faceid"].append((lab, "level", r4(thH), r4(g_id)))
    else:
        agg["faceid"].append((lab, "level", None, "no contact"))
    if not extra:
        if thC is not None:
            agg["thC"].append(thC)
            g_id = SW.gap(T_noC, thC, st, SW.L)
            if g_id <= 0:
                agg["faceid"].append((lab, "climb", r4(thC), r4(g_id)))
        else:
            agg["faceid"].append((lab, "climb", None, "no contact"))
    lo = thHc if thH is not None else C.SWEEP_LO
    # D-C31-SW-2: the stop-solid exclusion windows are DERIVED per state, not a fixed 0.5 deg: the level window runs from
    # theta_H until the level stop pair itself has opened to NEED (REQ + the fine-step Lipschitz term + 0.001); the climb window
    # likewise down from theta_C. Inside a window the FULL truck must show zero interference and the truck WITHOUT that stop
    # solid must hold >= REQ (bounded); outside the windows the full truck holds >= REQ (bounded).
    need = need_b(SW)

    def win(solid, th0, sgn, lim):
        th = th0
        while sgn * (lim - th) > 0:
            th += sgn * 0.01
            if SW.gap(solid, th, st, SW.L) >= need:
                return th
        return lim
    wL = win(Lv, lo, +1, hi) if thH is not None else lo
    wC = win(Cl, hi, -1, wL) if (not extra and thC is not None) else hi
    agg["wins"].append((r4(wL - lo), r4(hi - wC) if not extra else None))

    def segs(a, z):
        return [a] + [t for t in grid(a, z) if a + 1e-9 < t < z - 1e-9] + [z] if z > a + 1e-9 else [a]
    runs = [(segs(wL, wC), Tm, REQ), (segs(lo, wL), T_noL, REQ), (segs(lo, wL), Tm, None)]
    if not extra and thC is not None:
        runs += [(segs(wC, hi), T_noC, REQ), (segs(wC, hi), Tm, None)]
    for ths, Tq, rq in runs:
        b = SW.run_state(st, ths, lambda th, rq=rq: rq, T=Tq, piston=False)
        if rq is not None and b["bound"] < agg["bound"]:
            agg.update(bound=b["bound"], at=b["at"], st=lab)
        if b["fail"]:
            agg["fails"].append((lab, b["fail"]))
        if b["inter"]:
            agg["inter"].append((lab, b["inter"]))
    return lo, wL, wC, hi


def need_b(SW):
    return REQ + SW.Lip * FINE / 2 + 0.001


def new_agg():
    return dict(bound=9.9, at=None, st=None, fails=[], inter=[], faceid=[], thH=[], thC=[], wins=[])


# ------------------------------------------------------------------ J-5 witnesses (FINAL-J J-5, C23)
WIT_LOW, WIT_C, WIT_DV, WIT_BUMP = 0.10, 0.125, (-0.12, -0.08, -0.04, 0.04, 0.08, 0.12), 0.03


def merge_agg(agg, a):
    if a["bound"] < agg["bound"]:
        agg.update(bound=a["bound"], at=a["at"], st=a["st"])
    for k in ("fails", "inter", "faceid", "thH", "thC", "wins"):
        agg[k] += a[k]


def parse_lab(lab):
    p = lab.split()
    return float(p[0][3:]), float(p[1][1:]), int(p[2][3:]), float(p[3][2:])


def wit_state(dwc, c, phi, dv):
    ph = math.radians(phi)
    return (f"dwc{dwc:+.3f} c{c:.3f} phi{phi:03d} dv{dv:+.2f} W",
            (round(c * math.cos(ph), 6), dv, round(dwc + c * math.sin(ph), 6)))


def to_tm(Mf):
    import trimesh
    m = Mf.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties[:, :3], float), np.asarray(m.tri_verts), process=False)


def closest_pair(A, B, seed=5):
    """Closest points between Manifolds A (posed truck) and B (leg): surface samples of B inside A's box (+0.4) projected onto A,
    coarse (30k) then dense (400k, kept within 0.6 of the coarse hit). Returns (p on B, q on A, distance)."""
    import trimesh
    ta, tb = to_tm(A), to_tm(B)
    lo, hi = ta.bounds[0] - 0.4, ta.bounds[1] + 0.4
    best = None
    for n, keep in ((30000, None), (400000, 0.6)):
        pts, _ = trimesh.sample.sample_surface(tb, n, seed=seed)
        pts = pts[np.all((pts >= lo) & (pts <= hi), axis=1)]
        if keep is not None:
            pts = pts[np.linalg.norm(pts - best[0], axis=1) <= keep]
        q, d, _ = trimesh.proximity.closest_point(ta, pts)
        i = int(np.argmin(d))
        if best is None or d[i] < best[2]:
            best = (pts[i], q[i], float(d[i]))
    return best


def b_stop_solids(sp):
    Lv = sp["level"]
    Cl = sp["climb"] if sp.get("climb") is not None else sp["floor"]
    return Lv, Cl, ("xbar" if sp.get("climb") is not None else "tongue floor")


def part_b(fam, skins, quick=False):
    ss = C.default_stopset(fam)
    assert C.COMMITTED_STOPS[fam], f"{fam} stops not committed"
    Tf, ti = C.truck31(fam, stopset=ss)
    sp = ti["stop_parts"]
    leg, li = C.leg31(HANDS[fam][0], truck=Tf, stopset=ss)
    SW = Sweeper(fam, Tf, leg, label="B")
    # stop solids in the truck: wing PBW level + xbar climb (+ stub, never excluded); body FB1 PBW level + the restored tongue
    # floor (climb; the leg's tongue piece lands on it). The leg-side stop pieces (body tongue) are never excluded.
    Lv, Cl, cname = b_stop_solids(sp)
    lsp = C.leg_stop_parts(fam, ss)
    log(f"[B {fam}] stopset {json.dumps(ss)}; truck pieces level {r4(Lv.volume())} climb ({cname}) {r4(Cl.volume())} stub "
        f"{r4(sp['stub'].volume()) if sp.get('stub') is not None else None} mm3; leg stop pieces "
        f"{[r4(x.volume()) for x in lsp] or 'none'} (never excluded)")
    sts = disk(fam, CENTRE[fam]) + ([s for c in EXTRA_W for s in disk(fam, c)] if fam == "wing" else [])
    if quick:
        sts = sts[::9]
    agg = new_agg()
    per = {}
    for lab, st in sts:
        a = new_agg()
        b_state(SW, Lv, Cl, fam, lab, st, a, extra=not lab.startswith(f"dwc{CENTRE[fam]:+.3f}"))
        per[lab] = a["bound"]
        merge_agg(agg, a)
    need = need_b(SW)
    ok = not agg["fails"] and not agg["inter"] and not agg["faceid"]
    wl = [w[0] for w in agg["wins"]]
    wc = [w[1] for w in agg["wins"] if w[1] is not None]
    line = (f"{len(sts)} states; theta_H {r4(min(agg['thH']))}..{r4(max(agg['thH']))}, theta_C {r4(min(agg['thC']))}.."
            f"{r4(max(agg['thC']))}; min gap bound over [theta_H, theta_C] (stop solid excluded only while its own pair is "
            f"< {r4(need)}: level window {r4(min(wl))}..{r4(max(wl))} deg, climb window {r4(min(wc))}..{r4(max(wc))} deg; full truck "
            f"interference-checked inside the windows; stub and leg stop pieces never excluded) {r4(agg['bound'])} at th "
            f"{r4(agg['at'])} [{agg['st']}] >= {REQ}; interference {len(agg['inter'])}; face-ID misses {agg['faceid'][:3]}; "
            f"{SW.n} evaluations")
    if agg["fails"]:
        lab, (th, g, bb, rq) = agg["fails"][0]
        line += f"; fails {len(agg['fails'])} (first {lab} th {r4(th)} gap {r4(g)} bound {r4(bb)})"
    report(f"SWEEP-B {fam} (committed stops)", ok, line)
    RES[f"SWEEP-B {fam} data"] = dict(thH=[r4(x) for x in agg["thH"]], thC=[r4(x) for x in agg["thC"]], bound=r4(agg["bound"]),
                                      windows=agg["wins"], per_state={k: r4(v) for k, v in per.items()})
    part_b_witness(SW, Lv, Cl, fam, sp, lsp, per)
    # B-CTL1: the climb solid NOT excluded over the last CLEAR degree before theta_C -> must fail (the window is load-bearing;
    # clear angles only, so the failure is the clearance rule, not the bisection overshoot)
    lab, st = [s for s in sts if s[0].startswith(f"dwc{CENTRE[fam]:+.3f}")][0]
    thCc, thC = first_contact(SW, SW.T, st, +1, 0.0, C.CLIMB[fam] + C.VIRTUAL + 1.0)
    bc = SW.run_state(st, grid(thCc - 1.0, thCc) + [thCc], lambda th: REQ, T=SW.T, piston=False)
    report(f"SWEEP-B-CTL1 {fam} climb solid not excluded", not (bc["fail"] or bc["inter"]),
           f"[{lab}] clear angles up to {r4(thCc)} (touch {r4(thC)}): min bound {r4(bc['bound'])} at th {r4(bc['at'])}",
           control=True)
    # B-CTL2: a NON-stop interference hidden INSIDE the level window must still be caught: the CTL5 truck needle (v 6.0-6.5)
    # plus a leg plate rotated to theta* = middle of that state's level window, at du 0 dv +0.16 (needle/plate overlap 0.10 there)
    st2 = [s for s in disk(fam, CENTRE[fam]) if abs(s[1][0]) < 1e-9 and s[1][1] > 0.1][0]
    a2 = new_agg()
    lo, wL, wC, hi = b_state(SW, Lv, Cl, fam, st2[0], st2[1], a2)
    ts = 0.5 * (lo + wL)
    needle = box(-0.005, 0.005, 6.0, 6.5, -6.2, -5.8)
    plate = C.rot(box(-0.005, 0.005, 5.24, 5.94, -6.5, -5.5), ts)
    SW2 = Sweeper(fam, union([Tf, needle]), union([leg, plate]), label="BC2")
    a3 = new_agg()
    b_state(SW2, Lv, Cl, fam, st2[0], st2[1], a3)
    report(f"SWEEP-B-CTL2 {fam} non-stop 0.10 interference inside the level window (theta* {r4(ts)}, window {r4(lo)}..{r4(wL)})",
           not (a3["fails"] or a3["inter"]),
           f"[{st2[0]}] fails {[(l, r4(f[0]), r4(f[1])) for l, f in a3['fails']][:2]} interference "
           f"{[(l, r4(t), round(v, 6)) for l, (t, v) in a3['inter']][:2]}", control=True)


def part_b_witness(SW, Lv, Cl, fam, sp, lsp, per):
    """J-5: every SWEEP-B state with bound < 0.10 re-evaluated at axial dv +-0.04/+-0.08/+-0.12 (its own c and radial c 0.125,
    same dw centre and phi) and at c 0.125 on its own dv; the gate stays >= 0.020 (same Part B clauses).
    Control (must FAIL): FINAL-J3 J3-5 WIT-CTL3 (witctl3); the old 0.03 bump control is retired."""
    low = sorted(k for k, b in per.items() if b < WIT_LOW)
    locs = set()
    for lab in low:
        dwc, c, phi, dv = parse_lab(lab)
        for cc in (c, WIT_C):
            for d in WIT_DV:
                locs.add((dwc, cc, phi, d))
        locs.add((dwc, WIT_C, phi, dv))
    wsts = [wit_state(*k) for k in sorted(locs)]
    log(f"[B-WIT {fam}] {len(low)} of {len(per)} SWEEP-B states have bound < {WIT_LOW}; {len(wsts)} witness states")
    wagg, wper = new_agg(), {}
    for lab, st in wsts:
        a = new_agg()
        rng = b_state(SW, Lv, Cl, fam, lab, st, a, extra=not lab.startswith(f"dwc{CENTRE[fam]:+.3f}"))
        wper[lab] = (a["bound"], a["at"], st, rng)
        merge_agg(wagg, a)
    ok = bool(wsts) and not wagg["fails"] and not wagg["inter"] and not wagg["faceid"] and wagg["bound"] >= REQ
    line = (f"{len(wsts)} witness states (from {len(low)} states with bound < {WIT_LOW}); min gap bound {r4(wagg['bound'])} at th "
            f"{r4(wagg['at'])} [{wagg['st']}] >= {REQ}; interference {len(wagg['inter'])}; face-ID misses {wagg['faceid'][:3]}; "
            f"fails {len(wagg['fails'])}" + (f" (first {wagg['fails'][0][0]} th {r4(wagg['fails'][0][1][0])} bound "
                                               f"{r4(wagg['fails'][0][1][2])})" if wagg["fails"] else ""))
    report(f"SWEEP-B-WIT {fam} J-5 witnesses dv +-0.04/0.08/0.12, c 0.125", ok, line)
    RES[f"SWEEP-B-WIT {fam} data"] = {k: [r4(v[0]), r4(v[1])] for k, v in wper.items()}
    # ---- FINAL-J3 J3-5: the old 0.03 bump control is RETIRED (it cannot close the 0.15-0.22 non-stop clearances; at the worst
    # non-stop pair it merges into the level-stop face). WIT-CTL3 replaces it.
    log(f"INFO SWEEP-B-WIT-CTL {fam} (0.03 bump on the worst non-stop face) RETIRED as non-discriminating (FINAL-J3 J3-5); "
        f"replaced by SWEEP-B-WIT-CTL3")
    witctl3(SW, Lv, Cl, fam, sp, lsp, per, wper)


WIT3_MARGIN, WIT3_STOP = 0.010, 0.10


def _min_dist(pts, meshes):
    """min distance from points to a list of Manifolds (0 if any point is inside one)."""
    import trimesh
    best = 9.9
    for m in meshes:
        tm = to_tm(m)
        if len(tm.faces) == 0:
            continue
        sd = trimesh.proximity.signed_distance(tm, pts)          # > 0 inside
        if (sd > 0).any():
            return 0.0
        best = min(best, float(np.min(-sd)))
    return best


def witctl3(SW, Lv, Cl, fam, sp, lsp, per, wper):
    """FINAL-J3 J3-5 WIT-CTL3 (must FAIL): the worst non-stop face pair inside a witnessed state - the dv -0.08 witness whose
    out-of-window non-stop sample min is lowest, its pair at MID range (half-way between the stop windows, the builder's option 3;
    ruled for the body: d 0.22 -> h 0.210) - gets a local bump of height h = d - 0.010 on the leg face, present ONLY in that
    dv -0.08 witness geometry. FAIL = witness bound < 0.020. Validity: the bump >= 0.10 from every stop face (leg stop pieces in the
    leg frame; truck level / climb / stub solids posed at the pair angle, and the truck partner point), and the dv 0 result of the same
    (dwc, c, phi) state is unchanged (evaluated through the same path, which carries the bump only in the dv -0.08 witness)."""
    import trimesh
    name = f"SWEEP-B-WIT-CTL3 {fam} bump h = d - {WIT3_MARGIN} on the worst non-stop pair, dv -0.08 witness only"
    c8 = [(lab, v) for lab, v in wper.items() if " dv-0.08 " in lab + " "]
    if not c8:
        report(name, True, "INVALID: no dv -0.08 witness exists (no SWEEP-B state below 0.10)", control=True)
        return
    stops = [Lv, Cl] + ([sp["stub"]] if sp.get("stub") is not None else [])
    T_ns = SW.T - union(stops)
    L_ns = SW.L - union(lsp) if lsp else SW.L
    best = None
    for lab, (b, at, st, rng) in c8:
        if rng[2] - rng[1] < 0.02:
            continue
        r = SW.run_state(st, grid(rng[1], rng[2]), lambda th: REQ, T=T_ns, piston=False)
        if best is None or r["smin"] < best[1]["smin"]:
            best = (lab, r, st)
    if best is None:
        report(name, True, "INVALID: no dv -0.08 witness has an out-of-window range", control=True)
        return
    lab, r, st = best
    rng = wper[lab][3]
    th = round(0.5 * (rng[1] + rng[2]), 4)
    p, q, d = closest_pair(pose(T_ns, th, st), L_ns)
    n = (q - p) / max(np.linalg.norm(q - p), 1e-9)
    h = d - WIT3_MARGIN
    rb = 0.15
    ctr = p + n * (h - rb)
    bump = M.sphere(rb, 48).translate((float(ctr[0]), float(ctr[1]), float(ctr[2])))
    # validity 1: >= 0.10 from every stop face
    bpts, _ = trimesh.sample.sample_surface(to_tm(bump), 4000, seed=7)
    d_leg = _min_dist(bpts, list(lsp)) if lsp else 9.9
    d_trk = _min_dist(bpts, [pose(s, th, st) for s in stops])
    d_q = _min_dist(np.asarray([q]), [pose(s, th, st) for s in stops])
    v1 = min(d_leg, d_trk, d_q) >= WIT3_STOP
    # the control: the bumped leg ONLY in the dv -0.08 witness geometry
    SWb = Sweeper(fam, SW.T_raw, SW.L_raw, label="WITCTL3")
    SWb.T, SWb.L = SW.T, union([SW.L, bump])
    gap0, gapb = SW.gap(T_ns, th, st, L_ns), SW.gap(T_ns, th, st, union([L_ns, bump]))
    a = new_agg()
    b_state(SWb, Lv, Cl, fam, lab, st, a, extra=not lab.startswith(f"dwc{CENTRE[fam]:+.3f}"))
    # validity 2: the dv 0 state of the same (dwc, c, phi) through the same selector (bump only when the state is the dv -0.08 witness)
    dwc, c, phi, _ = parse_lab(lab)
    lab0, st0 = wit_state(dwc, c, phi, 0.0)
    lab0 = lab0[:-2]                                                   # nominal label (no " W")
    a0 = new_agg()
    b_state(SWb if lab0 == lab else SW, Lv, Cl, fam, lab0, st0, a0, extra=not lab0.startswith(f"dwc{CENTRE[fam]:+.3f}"))
    ref0 = per.get(lab0)
    v2 = ref0 is not None and abs(a0["bound"] - ref0) < 1e-6 and a0["bound"] >= REQ and not a0["fails"] and not a0["inter"]
    det = bool(a["fails"] or a["inter"] or a["faceid"] or a["bound"] < REQ)
    line = (f"[{lab}] mid-range th {th} non-stop pair d {r4(d)} (leg {np.round(p, 3).tolist()} -> truck {np.round(q, 3).tolist()}); "
            f"bump h {r4(h)} (pair gap {r4(gap0)} -> {r4(gapb)}); witness bound {r4(a['bound'])} at th {r4(a['at'])} (< {REQ} "
            f"required), fails {len(a['fails'])}, interference {len(a['inter'])}, face-ID {len(a['faceid'])}; validity: stop-face "
            f"distance leg {r4(d_leg)} truck {r4(d_trk)} partner {r4(d_q)} (>= {WIT3_STOP}) {'ok' if v1 else 'OUT'}; dv 0 [{lab0}] bound "
            f"{r4(a0['bound'])} vs gate {r4(ref0) if ref0 is not None else None} {'unchanged, PASS' if v2 else 'CHANGED/FAIL'}")
    RES[name + " data"] = dict(state=lab, th=th, d=r4(d), h=r4(h), bound=r4(a["bound"]), fails=len(a["fails"]),
                               inter=len(a["inter"]), d_leg=r4(d_leg), d_trk=r4(d_trk), d_q=r4(d_q), valid_stop=v1,
                               dv0_state=lab0, dv0_bound=r4(a0["bound"]), dv0_gate=ref0, valid_dv0=v2)
    if not (v1 and v2):
        log(f"{name} -> INVALID: {line}")
        CTRL_BAD.append(name + " INVALID")
        RES[name] = dict(ok=None, line="INVALID: " + line, control=True)
        return
    report(name, not det, line, control=True)


# ------------------------------------------------------------------ main
def main():
    global OUT
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    OUT = Path(args[0])
    OUT.mkdir(parents=True, exist_ok=True)
    stages = args[1:] or ["partA", "controls", "partB"]
    fams = ["wing", "body"]
    for a in sys.argv[1:]:
        if a.startswith("--fam="):
            fams = [a.split("=", 1)[1]]
    quick = "--quick" in sys.argv
    root = os.environ.get("C31_SKIN", str(CP.c31("build/run4a/stl")))
    log(f"c31sweep stages {stages} fams {fams} quick {quick} skin {root}")
    t0 = time.time()
    for fam in fams:
        skins = {}
        for g in HANDS[fam]:
            s, names = load_skin(g, root)
            skins[g] = s
            log(f"[skin {g}] {len(names)} STL(s) within crop: {names[:6]}{'...' if len(names) > 6 else ''}; "
                f"volume {r4(s.volume()) if s is not None else 0}")
        SW = T = leg = z = req = None
        if "partA" in stages or "controls" in stages:
            if "partA" in stages:
                SW, T, leg, z, req = part_a(fam, skins, quick)
            else:
                z, req = zones(fam)
                T, _ = C.truck31(fam)
                leg, _ = C.leg31(HANDS[fam][0], truck=T)
        if "ctl1r" in stages:
            if z is None:
                z, req = zones(fam)
                T, _ = C.truck31(fam)
                leg, _ = C.leg31(HANDS[fam][0], truck=T)
            ctl1r(fam, T, leg, z, req)
        if "controls" in stages:
            controls(fam, T, leg, z, req, quick)
        if "partB" in stages:
            part_b(fam, skins, quick)
        log(f"[{fam}] done at {time.time() - t0:.0f} s")
    log(f"c31sweep: gate FAILS {FAILS or 'none'}; controls passing (BAD) {CTRL_BAD or 'none'}; {time.time() - t0:.0f} s")
    (OUT / "c31sweep.json").write_text(json.dumps(RES, indent=1, default=str))
    return 0 if not FAILS and not CTRL_BAD else 1


if __name__ == "__main__":
    sys.exit(main())
