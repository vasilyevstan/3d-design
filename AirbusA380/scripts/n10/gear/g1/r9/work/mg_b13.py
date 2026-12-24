#!/usr/bin/env python3
"""N10 r8 main-gear items of lead amendment B13 + gate G-BLG-BRACE.

  F2  BLG: the alloy forward arm (b_brace) is not built; a white aft drag brace d 0.90 is added to BL/BR-leg-upper
      v5 (r8/h, B13e, MG_BRACE_MODE=b13e default): the v4 axis (57 deg) plus a bed-standing root lug (X 185.90-186.75,
      Y +-0.55, Z 7.927 -> the brace underside at the aft face, ~8.50) and a flat print-horizontal end top at the highest
      layer top (0.20 + 0.12 n) <= min skin - 0.19 over the top face (no skin-parallel cut); gate gate_brace_v3.py.
      Controls: MG_LUG_LIFT (0.24), MG_TOP_LAYERS (+1), MG_BRACE_END_X (190.60). Fallback 3: MG_BRACE_MODE=d44e.
  C02 B (r8/h, B13d 1): B-TAIL-TRIM - B lower-leg tail stock outside r 2.75 and outside the beam band (pin frame
      -1.45..+1.10 inset 0.10 -> -1.35..+1.00) is cut, except the d 0.50 stop contact patch at arm 7.78 on the tail's
      lower edge (x 7.73, z +0.88); MG_BTAIL=0 off, MG_BTAIL_ARM (K3 6.77: patch moved, stock beyond arm + 0.25 cut)
      v4 (r8/g, B13b): root (186.00, 8.55), end X 189.00 at skin - 0.225 (B13b 0.19 +-0.04; 0.225 keeps the r8/e
      >= 0.10 deposited end gap), ~57.5 deg; gate G-BLG-BRACE v2 (b >= 188.80, d1 <= 59, d2 deposited step/overlap, g support)
      v3 (r8/f): root (185.9, 8.6), end X 189.3 (MG_BRACE_MODE=anchors; file kept as mg_b13_v3_2ab20f77.py)
  C01 45 deg chamfer on the last-printed bore mouth of all four lower-leg eyes, sized to EYE_RELIEF (0.035) radial at the
      slice plane of the last deposited layer (W 0.135, B 0.075 on the CAD top); B13's literal 0.15 via MG_EYE_CH=0.15;
      plus (r8f) a 0.12 x 45 deg chamfer on the first-printed mouth = EYE_RELIEF0 (0.02) radial at the first layer's slice
      plane (r8/e BR first layer 0.0770 < 0.080); MG_EYE_RELIEF0=0 turns it off
  C03 BTA tip moved 0.10 along the governing paddle-envelope normal, inward (away from the bogie)
  C02 trim_w_tail(): W tail trim, off by default and NOT used in r8 (gate_c02_conceal.py shows that the stop contact patch
      alone exposes > 0.05 mm2, so the B13 fallback applies: the W tail is disclosed as a <= 0.75 mm2 cue)

Library use, at the END of the r8 geometry module (after lower_leg / upper_leg / BRACE are defined):
    sys.path.insert(0, "<n10>/gear/g1/r8/work"); import mg_b13; mg_b13.apply(sys.modules[__name__])
Gate:
    $PY gate_brace_v2.py ROUND --ctl R7D --ctl190 CTL190 --ctl190s CTL190_SUP30 [--sup GSUP30]   (B13b, r8/g on)
    $PY mg_b13.py gate-brace ROUND [--ctl R7D]   v1 (r8/f anchors, <= 44): kept for reference only
Env overrides: MG_EYE_RELIEF (0.035), MG_EYE_RELIEF0 (0.02; 0 = off),
MG_EYE_CH (literal chamfer on the CAD top, e.g. B13 0.15 / fallback 0.20),
MG_BTA_IN (0.10), MG_BRACE_MODE (b13b | anchors | d44), MG_BRACE_END_X (B13b fallback 188.60 / control 190.60),
MG_BRACE_GAP, MG_BRACE_REACH ((b) threshold, 188.80; 188.40 under fallback 1), G1_AIR_NPZ.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import manifold3d as md
import numpy as np

HERE = Path(__file__).resolve().parent
NR = HERE.parents[3]                                   # .../n10
AIR_NPZ = Path(os.environ.get("G1_AIR_NPZ", str(NR / "air" / "a2" / "b12" / "n10v5.npz")))

EYE_CH = os.environ.get("MG_EYE_CH")                  # C01 literal 45 deg chamfer on the CAD top (B13 0.15) - override only
# C01 r8b: the 45 deg chamfer is sized so the radial relief at the slice plane of the LAST DEPOSITED layer is EYE_RELIEF.
# r8/d (0.15 on the CAD top) deposited relief 0.05 (W, t 1.80, slice 1.70) / 0.11 (B, t 2.10, slice 2.06) and terminal
# radial_upper 0.203 / 0.263 > 0.20 (G-FIT v2); 0.035 -> upper ~0.189, BL cons ~0.09-0.11 (r6/d terminal 0.154 / 0.068).
EYE_RELIEF = float(os.environ.get("MG_EYE_RELIEF", "0.035"))
# C01 r8f: the FIRST deposited layer is the every-layer minimum (r8/d 0.081-0.086, r8/e BR 0.0770 < 0.080, upper
# 0.155-0.159; interior >= 0.096 / <= 0.154): a 45 deg chamfer on the first-printed mouth, sized to EYE_RELIEF0 radial at
# the first layer's slice plane (z 0.10; c0 0.12 < 0.26, so the second layer is untouched). Deficit 0.003 + 0.017 margin.
EYE_RELIEF0 = float(os.environ.get("MG_EYE_RELIEF0", "0.02"))
LAYER0, LAYER_H = 0.20, 0.12                           # lower-leg layer grid: first 0.20, then 0.12, sliced at mid-height
BTA_IN = float(os.environ.get("MG_BTA_IN", "0.10"))   # C03
# governing normal in the paddle frame (x = X - Xpin, z = Z - ZPIV): bogie -> BTA at the challenger's WR loaded witness
# BTA (165.4196, 5.0071) vs bogie (165.4541, 4.7594)
BTA_N = np.array([-0.0345, 0.2477]) / math.hypot(-0.0345, 0.2477)
# gap 0.225 (B13 2.2: skin - 0.19 +-0.04): at 0.19 the r8/d deposits read 0.094 < 0.10 deposited - the end face is
# skin-parallel (normal tilt 21 deg in Y), so each layer top stands h/2 cos(21) + bead overshoot = 0.081 proud of the CAD
# face. Deficit 0.006 + 0.025 margin -> +0.035 vertical: CAD ~0.207 (<= 0.23), deposited ~0.127 (>= 0.10).
# B13b (binding): root (186.00, 8.55 +-0.03), end X 189.00 +-0.20 at skin - 0.19 +-0.04 (gap 0.225 kept, see above).
BRACE_V3 = dict(root=(185.9, 8.6), end_x=189.3)                       # r8/f anchors (MG_BRACE_MODE=anchors)
BRACE_B = dict(d=0.90, root=(186.00, 8.55), end_x=189.00, gap=0.225, back=0.10, ext=0.8)
if os.environ.get("MG_BRACE_END_X"):                                  # B13b fallback 1 (188.60) and the 190.60 control
    BRACE_B["end_x"] = float(os.environ["MG_BRACE_END_X"])
if os.environ.get("MG_BRACE_GAP"):
    BRACE_B["gap"] = float(os.environ["MG_BRACE_GAP"])
BRACE_MODE = os.environ.get("MG_BRACE_MODE", "b13e")
LUG = dict(x0=185.90, x1=186.75, w=1.10, lift=float(os.environ.get("MG_LUG_LIFT", "0")))     # B13e 1.1
TOP_GAP = 0.19                                                        # B13e 1.2: Z_top <= skin - 0.19
TOP_LAYERS = int(os.environ.get("MG_TOP_LAYERS", "0"))                # control: flat top n layers higher
BTAIL = os.environ.get("MG_BTAIL", "1") == "1"                        # B13d 1 B-TAIL-TRIM
BTAIL_BAND = (-1.35, 1.00)                                            # pin-frame band -1.45..+1.10 inset 0.10
BTAIL_ARM = float(os.environ.get("MG_BTAIL_ARM", "7.78"))             # stop contact patch arm (K3 control 6.77)
BTAIL_R = 0.25                                                        # d 0.50 patch
ANGLE_D44 = 44.0                                                      # d44 mode = B13b fallback 3 (disclosed stub)
ANGLE_MAX = 59.0                                                      # G-BLG-BRACE v2 (d1)
REACH_MIN = float(os.environ.get("MG_BRACE_REACH", "188.80"))         # (b); fallback 1 re-runs it at >= 188.40
STEP_MAX, OVERLAP_MIN, SUPPORT_R = 0.21, 0.21, 0.50                   # (d2) 0.50 x 0.42 bead; (g) radius
W_TAIL = None          # C02 fallback spec, see trim_w_tail(); set only by apply(K, w_tail=...)
# r9 B14 s1.1 (A): the bogie stop-pad contact face is rotated about the pin axis by +delta (bogie frame, CCW = the bogie's
# front-down sense) so the unchanged leg tail meets it at body ~+4.0 instead of 18.1 / 12.0. New pad = convex hull of the
# r8 pad and its rotated copy (the stock between the old and new faces), W re-clipped to the aft-tyre lens circle and
# chamfer; the pad is added to the cheek slab too (W: the rotated pad sits above the r8 tail box, so the mate-layer pad
# needs cheek stock under it). Leg tail, stop_trim / stop_geo, B13d tail trim and slot sweep stay r8/h2.
# B14 ruled 14.1 / 8.0; recalibrated once at the new angle on the deposits of r9/a0 (4.17/4.20/4.14/4.14 -> target 4.0)
PAD_DELTA = dict(W=float(os.environ.get("MG_PAD_DW", "14.28")), B=float(os.environ.get("MG_PAD_DB", "8.14")))


# ------------------------------------------------------------------ small geometry helpers (same maths as the r6 module)
def _frame(z):
    z = np.asarray(z, float) / np.linalg.norm(z)
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(a, z); x /= np.linalg.norm(x)
    return x, np.cross(z, x), z


def _rod(p0, p1, r, n=48):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    x, y, z = _frame(p1 - p0)
    return md.Manifold.cylinder(float(np.linalg.norm(p1 - p0)), r, r, n).transform(np.c_[x, y, z, p0])


def _cut_above(m, p0, n, size=60.0):
    x, y, z = _frame(n)
    c = md.Manifold.cube((size, size, size), True).translate((0, 0, size / 2))
    return m - c.transform(np.c_[x, y, z, np.asarray(p0, float)])


class Skin:
    """same plane fit as the r6 Skin (N9 x1.25 airframe npz)"""
    def __init__(self, npz=AIR_NPZ):
        import trimesh
        d = np.load(npz)
        a = d["Fuselage-1"]
        self.m = {"Fuselage-1": trimesh.Trimesh(a.reshape(-1, 3), np.arange(len(a) * 3).reshape(-1, 3), process=True)}

    def z(self, host, x, y):
        loc, _, _ = self.m[host].ray.intersects_location([(x, y, 0.0)], [(0, 0, 1.0)])
        return float(np.min(loc[:, 2]))

    def plane(self, host, x, y, h=0.45):
        P = np.array([(x + i * h, y + j * h, self.z(host, x + i * h, y + j * h)) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        A = np.c_[P[:, 0] - x, P[:, 1] - y, np.ones(len(P))]
        (a, b, c), *_ = np.linalg.lstsq(A, P[:, 2], rcond=None)
        n = np.array([a, b, -1.0]); n /= np.linalg.norm(n)
        return float(c), n


# ------------------------------------------------------------------ F2: aft drag brace (R-hand body frame, Y = +Ys)
def brace_line(p, skin, root=None, end_x=None, gap=None, mode=None):
    B = BRACE_B
    mode = BRACE_MODE if mode is None else mode
    if mode == "anchors":                               # r8/f (v3) anchors
        B = dict(B, **BRACE_V3)
    root = B["root"] if root is None else root
    end_x = B["end_x"] if end_x is None else end_x
    gap = B["gap"] if gap is None else gap
    Ys = p["Ys"]
    if mode in ("d44", "d44e"):                         # fallback: 44 deg from vertical from the root up to skin - gap
        x = end_x
        for _ in range(30):
            zs, nrm = skin.plane("Fuselage-1", x, Ys)
            x = root[0] + (zs - gap - root[1]) * math.tan(math.radians(ANGLE_D44))
        end_x = x
    zs, nrm = skin.plane("Fuselage-1", end_x, Ys)
    a = np.array([root[0], Ys, root[1]], float)
    b = np.array([end_x, Ys, zs - gap], float)
    return a, b, zs, nrm, mode


def flat_top(br, skin, Ys, Zg, gap=TOP_GAP, extra=0):
    """B13e 1.2: the highest layer top Z_top = Zg + 0.20 + 0.12 n with Z_top <= min skin(X, Y) - gap over the brace's
    section at Z_top (sampled on its outline and interior); extra layers for the control. -> (Z_top, skin_min, n)"""
    from shapely.geometry import Polygon
    n = int((14.0 - Zg - LAYER0) / LAYER_H)
    while n > 0:
        zt = Zg + LAYER0 + LAYER_H * n
        cs = br.slice(zt)
        polys = [Polygon(p) for p in cs.to_polygons() if len(p) >= 3]
        if polys:
            pts = []
            for g in polys:
                pts += list(np.asarray(g.exterior.coords))
                c = np.asarray(g.centroid.coords)[0]
                pts += [c + 0.5 * (q - c) for q in np.asarray(g.exterior.coords)] + [c]
            pts = [q for q in pts if abs(q[1] - Ys) < 2.0]
            zs = min(skin.z("Fuselage-1", float(x), float(y)) for x, y in pts)
            if zt <= zs - gap + 1e-9:
                n += extra
                return Zg + LAYER0 + LAYER_H * n, zs, n
        n -= 1
    raise RuntimeError("no flat top found")


def aft_brace(p, skin, root=None, end_x=None, gap=None, d=None, mode=None, spig=None, lug=None, top_layers=None):
    """white aft drag brace, R hand body frame -> (Manifold, info). spig = (rb, depth) keeps the spigot bore clear."""
    d = BRACE_B["d"] if d is None else d
    a, b, zs, nrm, mode = brace_line(p, skin, root, end_x, gap, mode)
    v = (b - a) / np.linalg.norm(b - a)
    Xs, Ys, Zg = p["Xs"], p["Ys"], p["Zg"]
    lugtop = mode in ("b13e", "d44e")
    rod = _rod(a - BRACE_B["back"] * v, b + BRACE_B["ext"] * v, d / 2, 64)
    extra = {}
    if lugtop:
        L = dict(LUG, **(lug or {}))
        tl = TOP_LAYERS if top_layers is None else top_layers
        zt, smin, nl = flat_top(rod, skin, Ys, Zg, extra=tl)
        br = rod - md.Manifold.cube((60, 60, 60)).translate((Xs - 30, Ys - 30, zt))
        nd = np.array([v[2], 0.0, -v[0]])                    # down-aft normal of the axis in the XZ plane
        u0 = a + d / 2 * nd
        z1 = float(u0[2] + (L["x1"] - u0[0]) / v[0] * v[2])  # the brace underside at the lug's aft face
        z0 = Zg + L["lift"]
        lugm = md.Manifold.cube((L["x1"] - L["x0"], L["w"], z1 - z0)).translate((L["x0"], Ys - L["w"] / 2, z0))
        br = br + lugm
        extra = dict(lug=dict(x0=L["x0"], x1=L["x1"], y=[Ys - L["w"] / 2, Ys + L["w"] / 2], z0=z0, z1=z1, lift=L["lift"]),
                     top=dict(z_top=zt, n=nl, skin_min=smin, gap_v=smin - zt, extra_layers=tl, rule="Zg + 0.20 + 0.12 n "
                              "<= min skin - %.2f" % TOP_GAP))
    else:
        br = _cut_above(rod, b, -nrm)
    if spig is not None:
        rb, depth = spig
        br -= md.Manifold.cylinder(depth + 0.02, rb, rb, 96).translate((Xs, Ys, Zg - 0.01))
    br = br ^ md.Manifold.cube((60, 60, 60)).translate((Xs - 30, Ys - 30, Zg))
    dx, dz = float(np.hypot(*(b - a)[:2])), float((b - a)[2])
    ang = math.degrees(math.atan2(dx, dz))
    info = dict(root=a.tolist(), end=b.tolist(), skin_z=zs, normal=nrm.tolist(), d=d, gap_z=float(zs - b[2]),
                angle_deg=ang, dx=dx, dz=dz, mode=mode, x_max=float(br.bounding_box()[3]) if not br.is_empty() else None,
                volume=br.volume(), b13="B13b root (%.2f, %.2f) end X %.2f at skin-%.3f (ruled 186.00/8.55, 189.00 +-0.20, "
                "0.19 +-0.04), d 0.90, <= 59 deg" % (a[0], a[2], b[0], float(zs - b[2])), **extra)
    return br, info


# ------------------------------------------------------------------ C01 + C03 + F2 lower leg
def eye_chamfer(t):
    """(c, slice_z): 45 deg mouth chamfer size on the CAD top t giving EYE_RELIEF radial at the slice plane of the last
    deposited layer (grid 0.20 + 0.12 k, sliced at mid-height; a layer prints when its slice plane is below t)"""
    if EYE_CH is not None:
        return float(EYE_CH), None
    s0 = LAYER0 - LAYER_H / 2
    k = math.ceil((t - s0) / LAYER_H - 1e-9) - 1
    s = s0 + LAYER_H * k
    return EYE_RELIEF + (t - s), s


def lower_leg(K, orig, p, cx, cy, skin=None):
    q = dict(p)
    dz = BTA_IN / BTA_N[1] if BTA_IN else 0.0          # tip moves +z (inward); normal component = BTA_IN
    q["bta_ext"] = p.get("bta_ext", 0.0) - dz
    m, info = orig(q, cx, cy, None)                    # skin=None: the B forward alloy arm (b_brace) is never built
    t, r = p["paddle"], p["eye_d"] / 2.0
    c, s_top = eye_chamfer(t)
    if c > 0:
        cone = md.Manifold.cylinder(c + 0.06, r - 0.01, r + c + 0.05, 192).translate((cx, cy, t - c - 0.01))
        m = m - cone
    s0 = LAYER0 / 2
    c0 = EYE_RELIEF0 + s0 if EYE_RELIEF0 > 0 else 0.0
    if c0 > 0:
        cone0 = md.Manifold.cylinder(c0 + 0.06, r + c0 + 0.05, r - 0.01, 192).translate((cx, cy, -0.05))
        m = m - cone0
    info["bta"]["c03"] = dict(tip_in=BTA_IN, dz=dz, normal_xz=BTA_N.tolist(), tip_r7=[-4.60, 1.85 - p.get("bta_ext", 0.0)])
    info["eye_chamfer"] = dict(c=c, z_top=t, r_eye=r, r_mouth=r + c, centre=[cx, cy], slice_top=s_top,
                               relief_at_slice=(c - (t - s_top)) if s_top is not None else None,
                               c_first=c0, slice_first=s0, relief_first=(c0 - s0) if c0 > 0 else 0.0)
    info["b13"] = dict(b_brace_deleted=p["gear"] == "B", w_tail_trim=None)
    if p["gear"] == "W" and W_TAIL:
        m, tinfo = trim_w_tail(m, p, cx, cy, **W_TAIL)
        info["b13"]["w_tail_trim"] = tinfo
    if p["gear"] == "B" and BTAIL:
        m, tinfo = trim_b_tail(K, m, p, cx, cy)
        info["b13"]["b_tail_trim"] = tinfo
    return m, info


def b_tail_cut(K, p, arm=None):
    """B13d 1 B-TAIL-TRIM in the paddle (pin) frame x = X - Xpin, z = Z - ZPIV: the tail stock outside r 2.75 and outside
    the band BTAIL_BAND, less the d 0.50 contact patch on the tail's lower edge at arm `arm` (K3: stock beyond arm + 0.25
    is cut as well). -> (cut polygon, tail quad, patch centre, stop_geo deg)"""
    import shapely as sh
    from shapely.geometry import Polygon, Point, box
    arm = BTAIL_ARM if arm is None else arm
    deg = K.G.stop_geo(p)
    th = math.radians(deg)
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    lo, hi = -p["d"], -p["d"] + p["tail_t"]
    L = p["arm"] + p["pad_len"] + 0.40
    tail = Polygon([lo * n, L * u + lo * n, L * u + hi * n, hi * n])
    pc = math.sqrt(arm ** 2 - lo ** 2) * u + lo * n
    patch = Point(*pc).buffer(BTAIL_R, quad_segs=32)
    zone = tail.buffer(0.05, join_style="mitre").difference(Point(0, 0).buffer(2.75, quad_segs=128))
    cut = zone.difference(sh.union_all([box(-20, BTAIL_BAND[0], 20, BTAIL_BAND[1]), patch]))
    if arm + BTAIL_R < p["arm"] + p["pad_len"]:        # K3: the patch moved inboard, nothing beyond it remains
        cut = sh.union_all([cut, zone.difference(Point(0, 0).buffer(arm + BTAIL_R, quad_segs=128)).difference(patch)])
    return cut, tail, pc, deg


def trim_b_tail(K, m, p, cx, cy):
    import shapely as sh
    from shapely import affinity
    from shapely.geometry import Point
    from shapely.geometry.polygon import orient
    cut, tail, pc, deg = b_tail_cut(K, p)
    t = p["paddle"]
    for g in sh.get_parts(cut):
        if g.geom_type != "Polygon" or g.area < 1e-6:
            continue
        gp = orient(affinity.translate(affinity.scale(g, 1.0, -1.0, origin=(0, 0)), cx, cy), 1.0)   # paddle -> print XY
        rings = [list(gp.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in gp.interiors]
        m = m - md.Manifold.extrude(md.CrossSection(rings), t + 0.10).translate((0, 0, -0.05))
    kept = tail.difference(Point(0, 0).buffer(2.75, quad_segs=128)).difference(cut)
    return m, dict(area=cut.area, band=list(BTAIL_BAND), patch=dict(arm=BTAIL_ARM, centre=[float(pc[0]), float(pc[1])],
                   r=BTAIL_R), stop_geo=deg, kept_outside_r275=kept.area, cut_wkt=cut.wkt,
                   rule="B13d 1: cut outside r 2.75 and outside the pin-frame band -1.45..+1.10 inset 0.10; keep the "
                        "d 0.50 contact patch at arm %.2f" % BTAIL_ARM)


def upper_leg(K, orig, p, skin, inset, dy=0.0):
    m, info = orig(p, skin, inset, dy)
    if p["gear"] == "B" and skin is not None:
        sp = K.SPIG["B"]
        br, binfo = aft_brace(p, skin, spig=(sp["r"] + K.SPIG_CL, sp["L"] + K.SPIG_END))
        m = m + br
        info["b_aft_brace"] = binfo
    return m, info


# ------------------------------------------------------------------ C02 fallback: W tail trim (only if C02 fails)
def trim_w_tail(m, p, cx, cy, cut_xz, z0=0.0, z1=None, keep_arm=5.23, keep_z=0.88, keep_r=0.40):
    """Remove lower-leg stock inside polygon cut_xz (paddle frame: x = X - Xpin, z = Z - ZPIV; the reader's
    visible-tail witness outside r 2.75, already pulled behind the nearer tyre's deposited silhouette) between print Z
    z0..z1 (default the full paddle: the witness is visible through every layer). The B13 stop contact patch (arm keep_arm
    from the pin at paddle-frame z keep_z) is protected by a keep_r disc. Returns (manifold, info); member width is
    re-checked by the chain (>= 0.65). NOT USED in r8: gate_c02_conceal.py shows the contact patch alone is exposed
    > 0.05 mm2, so the B13 fallback (disclose <= 0.75 mm2) applies."""
    from shapely.geometry import Polygon, Point
    g = Polygon(cut_xz) if not hasattr(cut_xz, "area") else cut_xz
    z1 = p["paddle"] + 0.05 if z1 is None else z1
    keep = Point(math.sqrt(keep_arm ** 2 - keep_z ** 2), keep_z).buffer(keep_r)
    g = g.difference(keep)
    if g.is_empty:
        return m, dict(area=0.0)
    from shapely import affinity
    gp = affinity.translate(affinity.scale(g, 1.0, -1.0, origin=(0, 0)), cx, cy)     # paddle -> print XY
    cut = md.Manifold.extrude(md.CrossSection([list(gp.exterior.coords)[:-1]]), z1 - z0).translate((0, 0, z0))
    return m - cut, dict(area=g.area, z=[z0, z1], keep=[keep_arm, keep_z, keep_r])


def apply(K, w_tail=None):
    """monkey-patch the r8 geometry module K (idempotent)"""
    global W_TAIL
    if getattr(K, "_mg_b13", False):
        return K
    W_TAIL = w_tail
    o_lo, o_up = K.lower_leg, K.upper_leg
    K.BRACE["B_drag"] = BRACE_B["d"]                   # B13 2.1: B_drag moves to the upper, d 0.90

    def _lower_leg(p, cx, cy, skin=None):
        return lower_leg(K, o_lo, p, cx, cy, skin)

    def _upper_leg(p, skin, inset=K.SOCK_CL, dy=0.0):
        return upper_leg(K, o_up, p, skin, inset, dy)
    K.lower_leg, K.upper_leg, K._mg_b13 = _lower_leg, _upper_leg, True
    K._mg_orig = dict(lower_leg=o_lo, upper_leg=o_up)
    o_pad, o_bp = K.pad_poly, K.b_profiles

    def _pad_poly(p):
        return pad_rot(K, o_pad, p)

    def _b_profiles(p):
        cheek, mate, mate_top, xa = o_bp(p)          # calls the patched pad_poly through K's globals
        if not PAD_DELTA.get(p["gear"], 0.0):
            return cheek, mate, mate_top, xa
        pad = _pad_poly(p)
        cheek = cheek.union(pad)
        mate = mate.union(pad)
        mate_top = mate.difference(K.circle((0, 0), p["dam_d"] / 2))
        return cheek, mate, mate_top, xa
    K.pad_poly, K.b_profiles = _pad_poly, _b_profiles
    K._mg_orig.update(pad_poly=o_pad, b_profiles=o_bp)
    K.PAD_DELTA = dict(PAD_DELTA)
    return K


def pad_rot(K, o_pad, p, delta=None):
    """r9 B14 s1.1 (A): r8 pad + its copy rotated +delta about the pin (bogie frame), convex hull; the new stock is kept
    inside the B13d beam prism inset 0.10 (z BTAIL_BAND) and, on W, inside the aft-tyre lens circle and chamfer"""
    from shapely import affinity
    from shapely.geometry import box
    g = o_pad(p)
    dl = PAD_DELTA.get(p["gear"], 0.0) if delta is None else delta
    if not dl:
        return g
    h = g.union(affinity.rotate(g, dl, origin=(0, 0))).convex_hull.intersection(box(-30, BTAIL_BAND[0], 30, BTAIL_BAND[1]))
    if p["b1"]:
        xa = p["axles"][-1] - p["pin_off"]
        h = K.chamfer(p, h.intersection(K.circle((xa, 0), K.TYRE["d"] / 2 - p["lens_m"])))
    return g.union(h)


# ------------------------------------------------------------------ deposits / round helpers (shared by the readers)
def parts(rd):
    return {q["name"]: q for q in json.loads((Path(rd) / "parts.json").read_text())["parts"]}


def plate_no(P, name):
    return {"G1W": 1, "G1A": 2, "C1": 3}[P[name]["plate"]]


def layers_of(rd, plate, names, P=None):
    """{part: {(z, h): union}} from the round's sliced.3mf via the challenger's independent G-code reader (tools merged)"""
    sys.path.insert(0, str(Path(os.environ.get("N10_VAL", "/Users/stanvasilyev/.copilot/session-state/"
                                               "12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10"))))
    from n10_val_deposit import gear_plate
    from n10_val_bearing import solid
    P = P or parts(rd)
    sub = {k: v for k, v in P.items() if v["plate"] == plate}
    sha, L, supp, mass = gear_plate(Path(rd) / "sliced.3mf", {"G1W": 1, "G1A": 2, "C1": 3}[plate], sub)
    return sha, {k: solid(L[k]) for k in names if k in L}, L


def stl_manifold(path):
    import trimesh
    t = trimesh.load(path, force="mesh")
    return md.Manifold(md.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32))), t


# ------------------------------------------------------------------ G-BLG-BRACE
LINES, FAILS = [], [0]


def _out(tag, ok, msg, control=False):
    if control:
        s = "%s: %s -> %s" % (tag, msg, "NEGATIVE CONTROL OK (fails as required)" if not ok else "CONTROL DID NOT FAIL")
        if ok:
            FAILS[0] += 1
    else:
        s = "%s: %s -> %s" % (tag, msg, "PASS" if ok else "FAIL")
        if not ok:
            FAILS[0] += 1
    LINES.append(s); print(s, flush=True)


def _brace_pts(info, hand, step=0.05):
    a, b = np.asarray(info["root"]), np.asarray(info["end"])
    if hand == "L":
        a, b = a * [1, -1, 1], b * [1, -1, 1]
    n = max(2, int(np.linalg.norm(b - a) / step) + 1)
    return a + np.linspace(0, 1, n)[:, None] * (b - a)


def _bta_prism(info_bta, xpin, zpiv=3.50, pad=0.02):
    """retained BTA member (B13 2.1: unchanged) as a full-Y prism of its body-XZ capsule (+pad)"""
    from shapely.geometry import LineString
    from shapely.geometry.polygon import orient
    r0, t0 = info_bta["root"], info_bta["tip"]
    g = LineString([(xpin + r0[0], zpiv + r0[1]), (xpin + t0[0], zpiv + t0[1])]).buffer(info_bta["d"] / 2 + pad, quad_segs=32)
    cs = md.CrossSection([list(orient(g, 1.0).exterior.coords)[:-1]])      # CCW, else the fill rule gives an empty prism
    pr = md.Manifold.extrude(cs, 60.0).translate((0, 0, -30.0))
    pr = pr.transform(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], float))
    if not pr.volume() > 0:
        raise RuntimeError("BTA envelope prism is empty")
    return pr


def clause_a(rd, gh, P=None):
    """(a) literal box volume, and the box volume outside the retained BTA envelope (the strap/arm stock)"""
    import glob
    P = P or parts(rd)
    fs = sorted(glob.glob(str(Path(rd) / "stl" / "body" / ("%s-leg-lower__*__alloy.stl" % gh))))
    m, _ = stl_manifold(fs[0])
    box = md.Manifold.cube((100, 100, 100)).translate((182.6 - 100, -50, 5.8))
    lit = (m ^ box).volume()
    arm = (m ^ box) - _bta_prism(P["%s-leg-lower" % gh]["info"]["bta"], 186.355)
    v = arm.volume()
    return v, (arm.bounding_box() if v > 0 else None), lit


def clause_b(rd, gh):
    import glob
    fs = sorted(glob.glob(str(Path(rd) / "stl" / "body" / ("%s-leg-upper__*__white.stl" % gh))))
    _, t = stl_manifold(fs[0])
    return float(t.vertices[:, 0].max())


def cad_gap(skin, verts):
    """min distance brace -> skin; negative if any vertex is above the skin underside"""
    import trimesh
    M = skin.m["Fuselage-1"]
    pts = np.asarray(verts, float).reshape(-1, 3)
    if not len(pts):
        return 9e9, None
    _, dist, _ = trimesh.proximity.closest_point(M, pts)
    zs = np.array([skin.z("Fuselage-1", x, y) for x, y, _ in pts[:: max(1, len(pts) // 400)]])
    above = (pts[:: max(1, len(pts) // 400), 2] > zs).any()
    return (-float(dist.min()) if above else float(dist.min())), pts[int(np.argmin(dist))].tolist()


def brace_region(t, Xs):
    v = np.asarray(t.vertices)
    return v[v[:, 0] > Xs + 1.45]          # aft of the gland face (r 1.325) + 0.125: the brace only


def brace_zmax(rd, gh, Xs=184.875):
    """CAD top (body Z) of the brace on the round's white upper STL"""
    import glob
    fs = sorted(glob.glob(str(Path(rd) / "stl" / "body" / ("%s-leg-upper__*__white.stl" % gh))))
    _, t = stl_manifold(fs[0])
    return float(brace_region(t, Xs)[:, 2].max())


def dep_brace(P, Ly, gh, bi, skin, zmax, shift=None):
    """(c) deposited end gap and (f) white bead per layer on the brace line, from G1W deposits Ly (plate XY polygons).
    P/Ly are one round (maps are plate -> body); bi is the brace line (body frame, may come from another round: control).
    A layer must carry a bead when its slice plane (mid-height) lies between the root centre and the CAD brace top zmax.
    shift: body vector added to the deposited end outline before its gap is measured (control).
    -> (layers, missing layer tops, min end gap, where)"""
    import shapely as sh
    from shapely.geometry import Point
    nm = "%s-leg-upper" % gh
    M = np.asarray(P[nm]["maps"]["fixed"])
    Mi = np.linalg.inv(M)
    hand = gh[1]
    a, b = _brace_pts(bi, hand)[[0, -1]]
    cyl_c = Mi @ np.r_[184.875, (13.16 if hand == "R" else -13.16), 8.0, 1.0]
    sv = np.zeros(3) if shift is None else np.asarray(shift, float)
    miss, n, dep_gap, at = [], 0, 9e9, None
    for (z, h), gpoly in sorted(Ly[nm].items()):
        Zb = (M @ np.r_[0, 0, z - h / 2, 1.0])[2]
        if Zb < a[2] or Zb >= zmax:
            continue
        f = (Zb - a[2]) / (b[2] - a[2])            # beyond the end: along the axis extension (the cut end leans)
        pc = Mi @ np.r_[a + f * (b - a), 1.0]
        disc = Point(pc[0], pc[1]).buffer(0.45).difference(Point(cyl_c[0], cyl_c[1]).buffer(1.25))
        if disc.is_empty:
            continue
        n += 1
        if gpoly.intersection(disc).area < 0.02:
            miss.append(round(z, 3))
        if Zb > b[2] - 1.2:                         # end gap: bead outline near the end, at the layer top (prism)
            loc = gpoly.intersection(Point(pc[0], pc[1]).buffer(1.6).difference(Point(cyl_c[0], cyl_c[1]).buffer(1.45)))
            for gg in sh.get_parts(loc):
                if gg.geom_type != "Polygon" or gg.is_empty:
                    continue
                xy = np.asarray(gg.exterior.coords)[::2]
                B3 = (M @ np.c_[xy[:, 0], xy[:, 1], np.full(len(xy), z), np.ones(len(xy))].T).T[:, :3] + sv
                g_, w_ = cad_gap(skin, B3)
                if g_ < dep_gap:
                    dep_gap, at = g_, "z %.2f %s" % (z, np.round(w_, 3).tolist())
    return n, miss, dep_gap, at


def gate_brace(rd, ctl=None):
    """v1 (r8/f, B13: (b) >= 189.0, (d) <= 44, anchors 185.9/8.6 -> 189.3); superseded by gate_brace_v2.py (B13b)"""
    rd = Path(rd)
    P = parts(rd)
    skin = Skin()
    import glob
    res = {}
    for gh in ("BR", "BL"):
        hand = gh[1]
        va, bb, vl = clause_a(rd, gh, P)
        _out("G-BLG-BRACE (a) %s" % gh, va <= 0.001, "alloy lower-leg volume at X<182.6, Z>5.8 outside the retained BTA "
             "envelope = %.4f mm3 (<= 0.001; literal box incl. the BTA %.4f)" % (va, vl))
        xm = clause_b(rd, gh)
        _out("G-BLG-BRACE (b) %s" % gh, xm >= 189.0, "white upper X max %.3f (>= 189.0)" % xm)
        up = P["%s-leg-upper" % gh]
        bi = up["info"].get("b_aft_brace")
        if bi is None:
            _out("G-BLG-BRACE (c-f) %s" % gh, False, "no b_aft_brace in parts.json info")
            continue
        fs = sorted(glob.glob(str(rd / "stl" / "body" / ("%s-leg-upper__*__white.stl" % gh))))
        _, t = stl_manifold(fs[0])
        Xs = 184.875
        reg = brace_region(t, Xs)
        g, w = cad_gap(skin, reg)
        _out("G-BLG-BRACE (c) %s CAD" % gh, 0.15 <= g <= 0.23, "end gap to the Fuselage-1 skin %.3f at %s (0.15-0.23)" % (
            g, np.round(w, 3).tolist()))
        ang = bi["angle_deg"]
        _out("G-BLG-BRACE (d) %s CAD" % gh, ang <= ANGLE_D44 + 1e-9, "angle from vertical %.2f deg (dx %.3f dz %.3f; <= 44)"
             % (ang, bi["dx"], bi["dz"]))
        # (e) bogie clearance over the table -> hang sweep (relative rotation about the pin, body frame)
        pts = _brace_pts(bi, hand)
        pts = pts[pts[:, 0] > Xs + 1.30]
        emin = (9e9, None)
        import trimesh
        for half in ("A", "B"):
            nm = "%s-bogie-%s" % (gh, half)
            Mt, Mh = np.asarray(P[nm]["maps"]["table"]), np.asarray(P[nm]["maps"]["hang"])
            Rr = Mh @ np.linalg.inv(Mt)
            th = math.atan2(Rr[0, 2], Rr[0, 0])
            A2 = np.eye(2) - Rr[np.ix_([0, 2], [0, 2])]
            c = np.linalg.solve(A2, Rr[[0, 2], 3])
            for col in P[nm]["vols"]:
                f = rd / "stl" / "body" / ("%s__table__%s.stl" % (nm, col))
                tm = trimesh.load(f, force="mesh")
                for s in np.linspace(0, 1, 13):
                    a_ = -s * th
                    ca, sa = math.cos(a_), math.sin(a_)
                    q = pts.copy()                  # rotate the brace by -s*theta about the pin = bogie by +s*theta
                    x, z = q[:, 0] - c[0], q[:, 2] - c[1]
                    q[:, 0], q[:, 2] = c[0] + ca * x + sa * z, c[1] - sa * x + ca * z
                    _, dd, _ = trimesh.proximity.closest_point(tm, q)
                    k = int(np.argmin(dd))
                    if dd[k] - bi["d"] / 2 < emin[0]:
                        emin = (float(dd[k] - bi["d"] / 2), nm, col, round(float(s), 3), pts[k].round(3).tolist())
        _out("G-BLG-BRACE (e) %s" % gh, emin[0] >= 0.35, "min clearance to the bogie halves over table->hang %.3f "
             "(%s %s at sweep %.2f, brace point %s; >= 0.35)" % emin)
        res[gh] = dict(a=va, b=xm, c=g, d=ang, e=emin[0])
    # (c) deposited and (f) beads per layer, G1W
    sha, Ly, _ = layers_of(rd, "G1W", ["BR-leg-upper", "BL-leg-upper"], P)
    ZMAX = {}
    for gh in ("BR", "BL"):
        nm = "%s-leg-upper" % gh
        bi = P[nm]["info"].get("b_aft_brace")
        if bi is None or nm not in Ly:
            continue
        ZMAX[gh] = brace_zmax(rd, gh)
        n, miss, dep_gap, at = dep_brace(P, Ly, gh, bi, skin, ZMAX[gh])
        _out("G-BLG-BRACE (c) %s deposited" % gh, dep_gap >= 0.10, "deposited end gap %.3f at %s (>= 0.10)" % (
            dep_gap, at))
        _out("G-BLG-BRACE (f) %s" % gh, n > 0 and not miss, "white bead on the brace line in %d/%d layers whose slice "
             "plane is below the CAD brace top Z %.3f (missing %s)" % (n - len(miss), n, ZMAX[gh], miss[:8]))
        res.setdefault(gh, {}).update(c_dep=dep_gap, f_layers=n, f_missing=miss)
    # ---------------------------------------------------------------- controls
    if ctl:
        Pc = parts(ctl)
        _, Lyc, _ = layers_of(ctl, "G1W", ["BR-leg-upper", "BL-leg-upper"], Pc)
        for gh in ("BR", "BL"):
            va, bb, vl = clause_a(ctl, gh, Pc)
            _out("CTL r7/d (a) %s" % gh, va <= 0.001, "strap volume %.3f mm3 X %.2f-%.2f Z %.2f-%.2f (literal %.3f)" % (
                (va, bb[0], bb[3], bb[2], bb[5], vl) if bb else (va, 0, 0, 0, 0, vl)), control=True)
            xm = clause_b(ctl, gh)
            _out("CTL r7/d (b) %s" % gh, xm >= 189.0, "white upper X max %.3f" % xm, control=True)
            nm = "%s-leg-upper" % gh
            bi = P[nm]["info"].get("b_aft_brace")
            if bi is not None and gh in ZMAX and nm in Lyc:     # the r8 brace line read on the r7 deposits (no brace)
                n, miss, _, _ = dep_brace(Pc, Lyc, gh, bi, skin, ZMAX[gh])
                _out("CTL r7/d (f) %s" % gh, n > 0 and not miss, "white bead on the r8 brace line in %d/%d layers" % (
                    n - len(miss), n), control=True)
    for gh in ("BR", "BL"):                    # the deposited end outline moved 0.30 into the skin fails (c) deposited
        nm = "%s-leg-upper" % gh
        bi = P[nm]["info"].get("b_aft_brace")
        if bi is None or gh not in ZMAX:
            continue
        _, _, dg, _ = dep_brace(P, Ly, gh, bi, skin, ZMAX[gh], shift=-0.30 * np.asarray(bi["normal"], float) * (
            np.array([1, 1 if gh == "BR" else -1, 1])))
        _out("CTL %s deposited end +0.30 into the skin (c)" % gh, dg >= 0.10, "deposited end gap %.3f" % dg, control=True)
    p = dict(Xs=184.875, Ys=13.16, Zg=7.927)
    br, bi = aft_brace(p, skin, gap=BRACE_B["gap"] - 0.30, mode="anchors")
    mesh = br.to_mesh()
    g, w = cad_gap(skin, np.asarray(mesh.vert_properties)[:, :3])
    _out("CTL end +0.30 into the skin (c)", 0.15 <= g <= 0.23, "CAD end gap %.3f" % g, control=True)
    root2 = (BRACE_V3["root"][0] + 0.50, BRACE_V3["root"][1])
    _, bi2 = aft_brace(p, skin, root=root2, mode="anchors")
    _out("CTL root aft +0.50, dz %.2f < dx %.2f (d)" % (bi2["dz"], bi2["dx"]), bi2["angle_deg"] <= ANGLE_D44,
         "angle %.2f deg" % bi2["angle_deg"], control=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["gate-brace", "cad"])
    ap.add_argument("round", nargs="?")
    ap.add_argument("--ctl", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.cmd == "cad":                      # quick CAD report of the brace line for the current anchors / mode
        skin = Skin()
        for mode in ("b13b", "anchors", "d44"):
            _, bi = aft_brace(dict(Xs=184.875, Ys=13.16, Zg=7.927), skin, mode=mode)
            print(mode, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in bi.items()}))
        return
    gate_brace(a.round, a.ctl)
    print("G-BLG-BRACE: %d failure(s)" % FAILS[0])
    if a.out:
        Path(a.out).write_text("\n".join(LINES) + "\n")
    sys.exit(1 if FAILS[0] else 0)


if __name__ == "__main__":
    main()
