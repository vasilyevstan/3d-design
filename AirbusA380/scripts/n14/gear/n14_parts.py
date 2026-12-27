#!/usr/bin/env python3
"""N14 S1 (copy of n13_parts.py; N14 parameters via env, defaults = N13 g8b run6 so the baseline reproduces).
N13 R11 step 4: main-gear parts for W (handoff-W c3759b60, T3 STLs) and B (handoff-B 6-final 2cd22d12), WL/BL mirrored.
Parts per main leg: gland tube (white), tenon cap (white), slider rod with keyed head + glue pin (alloy), fork = N12 e1
lower with the rod cut at FOOT and a pin hole (alloy, N12 print pose, r8 pads unchanged); bogies and the nose = N12 e1.
B gear moved 0.10 inboard (amend4 B16.1): B tube/cap/rod built on |Y| 13.060, B fork + bogies body STLs shifted 0.10.
usage: n14_parts.py OUT   (writes OUT/stl, OUT/stl/body, OUT/plates.json, OUT/parts.json, OUT/build.json)"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from scipy.interpolate import griddata
from shapely import affinity as aff
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient

R13 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13")
E1 = R13.parent / "n12/gear/e1/prod"
W3 = Path(os.environ.get("N14_W3", str(R13 / "gear/w/t3")))   # N14: regenerated T3 dir (n14_w_t3.py)
S1 = R13 / "gear/s1"
OUT = Path(sys.argv[1]).resolve()
(OUT / "stl/body").mkdir(parents=True, exist_ok=True)
SEG = 96

# ------------------------------------------------------------------ binding numbers
B = dict(Xs=184.875, Ys=13.060, ZG=7.527, DP=1.43, BORE=1.75, OD=2.80, COLLAR=(3.40, 0.35, 0.30), HEAD=(6.20, 1.58, 0.60),
         RC=0.20, RELIEF=0.12, LEDGE_R=2.859, FLOOR=14.282, FLOOR_R=3.086, CH=(6.52, 1.90, 0.36), SEC=(7.56, 2.94, 0.88),
         LAND=17.282, TOP=18.082, KEY=0.60, YSH=0.10, N12_Ys=13.16, STROKE=2.40)
import os as _os
B["LEDGE_R"] = float(_os.environ.get("N13_LEDGE_R", B["LEDGE_R"]))   # N13 g8b P2: seat flat 5.60 -> 5.50 = ledge r - 0.05
_E = lambda k, d: float(_os.environ.get("N14_" + k, d))
# ---- N14 parameters (env N14_<KEY>; defaults reproduce N13 g8b run6). Final numbers come from the N14 ruling, not here.
LEDGE_R_H = dict(BR=_E("LEDGE_R_BR", 2.859), BL=_E("LEDGE_R_BL", B["LEDGE_R"]))   # per-hand seat flat (run6: BR 5.60, BL 5.50)
B["FLOOR"] = _E("B_FLOOR", B["FLOOR"])           # R1 B chamber floor (N14 ruling 13.732 at stroke 2.95)
B["STROKE"] = _E("B_STROKE", B["STROKE"])
LINK_DZ_G = dict(W=_E("LINK_DZ_W", 0.20), B=_E("LINK_DZ_B", 0.20))   # R1 static bare chrome per gear
FORK_DY = dict(W=_E("FORK_DY_W", 0.0), B=_E("FORK_DY_B", 0.0))     # R2.1 N12 lower re-centre (R hand, -inboard); B adds -YSH
BOSS = int(_E("BOSS", 0))                       # R2.2 face-seated yoke boss (0 = N13 pin-in-D-stub)
BOSS_X, BOSS_Z0 = _E("BOSS_X", 2.60), _E("BOSS_Z0", 5.0)
SOCK_D = _E("SOCK_D", 0.80)                      # R2.4 socket (N13: PIN_D + 2*PIN_CL = 0.80)
SOCK_DEPTH = _E("SOCK_DEPTH", 0.90)              # N13: PIN_L + PIN_END = 0.90
SOCK_CH = _E("SOCK_CH", 0.0)                     # R2.4 mouth chamfer (N14 0.08 x 45; A3: none)
# ---- N14 final A3 (BOSS=2): two-land boss top at Z_J - FOOT_H, 0.10 relief |x| < LAND_IN, flared rod foot, groove
FOOT_W, FOOT_H, FLARE_STRAIGHT = _E("FOOT_W", 2.50), _E("FOOT_H", 0.605), 0.10   # A3 rod foot: 2.50 wide, face Z_J - 0.605
LAND_IN, RELIEF_D = _E("LAND_IN", 0.70), _E("RELIEF_D", 0.10)                     # A3 lands |x| 0.70..1.25, relief 0.10 deep
GROOVE_D, GROOVE_Z = _E("GROOVE_D", 0.0), (0.30, 0.60)                            # A3 glue groove D0.86 at depth 0.30..0.60
GROOVE_SLOT = _E("GROOVE_SLOT", 0.0)            # amend1 M3: >0 = two X-only slots within +-GROOVE_SLOT deg of +-X (40); 0 = full round
SLAB_CLIP_W = _E("SLAB_CLIP_W", 0.0)                                              # R3 W graft clipped below Z 9.80 (0 = off)
W = dict(Xs=167.875, Ys=31.14, ZG=7.674, DP=1.49, LAND=20.055, TOP=21.475, STROKE=2.70)
FOOT_SEP = 0.60                       # glue foot joint 0.60 below the gland (G-GLUE-SEP >= 0.50)
PIN_D, PIN_L, PIN_CL, PIN_END = _E("PIN_D", 0.70), _E("PIN_L", 0.80), 0.05, 0.10
CAP_CL, GROOVE, LAND_T, GLUE_T = 0.05, 0.15, 0.20, 0.10     # B cap: land 0.20, groove 0.30 tall x 0.15 inset, glue band
LINK_DZ = 0.20                                               # N13 constant; N14 uses LINK_DZ_G per gear
import os
EYE_DR = float(os.environ.get("N13_EYE_DR", "0"))            # amend5 C2: fork eye bore radius increase (+0.030, alt +0.020)
E1P = {q["name"]: q for q in json.loads((Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n12/gear/e1/prod")
                                         / "parts.json").read_text())["parts"]}


def tm2mf(t):
    return md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def mf2tm(m):
    g = m.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def prism(poly, z0, z1):
    cs = md.CrossSection([np.asarray(orient(poly, 1.0).exterior.coords)[:-1]])
    return md.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def cyl(c, r, z0, z1, r1=None):
    return md.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, SEG).translate((c[0], c[1], z0))


def rr(Lx, Wy, r, n=16):
    return box(-Lx / 2 + r, -Wy / 2 + r, Lx / 2 - r, Wy / 2 - r).buffer(r, quad_segs=n)


def xf(m, M):
    return m.transform(np.asarray(M, float)[:3, :])


def mirror_y(m):
    return m.mirror((0, 1, 0))


def foot_flare(dp, zj):
    """N14 A3 rod foot (local about the axis): the round rod (dp) at Z_J widens at 45 deg in X only to FOOT_W, then straight to
    the flat foot face at Z_J - FOOT_H; Y = dp throughout (hull of the rod circle at Z_J and the FOOT_W x dp rectangle). The
    45 deg run is (FOOT_W - dp)/2 (W 0.505, B 0.535), the straight part FOOT_H minus that (W 0.100, B 0.070). Pin D PIN_D x PIN_L
    on the face."""
    a = (FOOT_W - dp) / 2
    z_face = zj - FOOT_H
    top = md.Manifold.cylinder(0.001, dp / 2, dp / 2, SEG).translate((0, 0, zj - 0.001))
    wide = md.Manifold.cube((FOOT_W, dp, 0.001)).translate((-FOOT_W / 2, -dp / 2, zj - a))
    fl = md.Manifold.batch_hull([top, wide])
    fl += md.Manifold.cube((FOOT_W, dp, zj - a - z_face + 0.001)).translate((-FOOT_W / 2, -dp / 2, z_face))
    fl += cyl((0, 0), dp / 2, zj - 0.002, zj + 0.01)
    fl += cyl((0, 0), PIN_D / 2, z_face - PIN_L, z_face + 0.01)
    return fl


def stats(t):
    return dict(watertight=bool(t.is_watertight), volume=round(float(t.volume), 4), bodies=len(t.split(only_watertight=False)),
                bounds=np.round(t.bounds, 4).tolist())


# ------------------------------------------------------------------ B solids (R hand, body frame, local about the axis)
head = rr(B["HEAD"][0], B["HEAD"][1], B["RC"])
chamber = rr(*B["CH"])
sec_out = rr(*B["SEC"])
rc_o = B["SEC"][2]
bo = sec_out.bounds
cx_, cy_ = bo[2] - rc_o, -(bo[3] - rc_o)
ax_, ay_ = cx_ + rc_o * math.cos(math.radians(-45)), cy_ + rc_o * math.sin(math.radians(-45))
key_t = aff.translate(aff.rotate(box(-0.05, -B["KEY"] / 2, B["KEY"], B["KEY"] / 2), -45, origin=(0, 0)), ax_, ay_)
outer = sec_out.union(key_t)
FOOT_B = B["ZG"] - (LINK_DZ_G["B"] if BOSS else FOOT_SEP)     # N14 R2.3: rod down to Z_J
RIM_B = B["TOP"] - LAND_T                       # flange 0.20 on the rim
Z_ROD_TOP = B["LAND"]                            # head top at compression = cap underside
Z_HEAD_BOT = B["LAND"] - B["HEAD"][2]


def skin_height(hand):
    """belly lower skin Z over the tube outline (P1F crop, old N12 socket faces removed, interpolated across the hole)"""
    m = trimesh.load(S1 / ("p1f_%s_crop.stl" % hand))
    ys = B["N12_Ys"] * (1 if hand == "BR" else -1)
    c = m.triangles.mean(1)
    old = ((c[:, 0] > 183.72) & (c[:, 0] < 186.03) & (np.abs(c[:, 1] - ys) < 1.53) & (c[:, 2] > 9.6))
    keep = m.submesh([np.where(~old)[0]], append=True)
    gx, gy = np.meshgrid(np.arange(178.0, 192.01, 0.25), np.arange(ys - 6, ys + 6.01, 0.25))
    org = np.c_[gx.ravel(), gy.ravel(), np.zeros(gx.size)]
    loc, ri, _ = keep.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zf = np.full(len(org), np.nan)
    zf[ri] = loc[:, 2]
    inside = (np.abs(org[:, 0] - B["Xs"]) < 1.30) & (np.abs(org[:, 1] - ys) < 1.65)
    good = ~np.isnan(zf) & ~inside
    return org[good, :2], zf[good]


def above_skin(hand, Ya):
    """watertight solid from the skin surface up to Z 30 over the tube outline (+0.3), local grid 0.05"""
    pts, zf = skin_height(hand)
    xs = np.arange(-4.2, 4.2001, 0.05)
    ys = np.arange(-2.0, 2.0001, 0.05)
    X, Y = np.meshgrid(xs, ys)
    Z = griddata(pts, zf, np.c_[X.ravel() + B["Xs"], Y.ravel() + Ya], method="linear")
    Zn = griddata(pts, zf, np.c_[X.ravel() + B["Xs"], Y.ravel() + Ya], method="nearest")
    Z = np.where(np.isnan(Z), Zn, Z).reshape(X.shape)
    ny, nx = X.shape
    top = np.c_[X.ravel(), Y.ravel(), np.full(X.size, 30.0)]
    bot = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    V = np.r_[bot, top]
    idx = lambda i, j: i * nx + j
    F = []
    off = X.size
    for i in range(ny - 1):
        for j in range(nx - 1):
            a, b, c, d = idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)
            F += [[a, c, b], [a, d, c], [a + off, b + off, c + off], [a + off, c + off, d + off]]
    ring = [idx(0, j) for j in range(nx)] + [idx(i, nx - 1) for i in range(1, ny)] + \
           [idx(ny - 1, j) for j in range(nx - 2, -1, -1)] + [idx(i, 0) for i in range(ny - 2, 0, -1)]
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        F += [[a, b, b + off], [a, b + off, a + off]]
    t = trimesh.Trimesh(V, np.array(F), process=True)
    if t.volume < 0:
        t.invert()
    assert t.is_watertight, "skin heightfield not watertight"
    return tm2mf(t).translate((B["Xs"], Ya, 0)), float(np.nanmin(Z)), float(np.nanmax(Z))


def b_parts(hand="BR"):
    Ya = B["Ys"]
    ab, zmin, zmax = above_skin("BR", Ya)
    zc = B["ZG"]
    d0, h0, ch0 = B["COLLAR"]
    tube = cyl((0, 0), B["OD"] / 2, zc, zmax + 0.2)
    tube += cyl((0, 0), d0 / 2, zc, zc + h0 - ch0) + cyl((0, 0), d0 / 2, zc + h0 - ch0, zc + h0, B["OD"] / 2)
    tube = tube.translate((B["Xs"], Ya, 0))
    longp = prism(outer, zmin - 0.5, RIM_B).translate((B["Xs"], Ya, 0)) ^ ab
    tube += longp
    void = cyl((0, 0), B["BORE"] / 2, zc - 0.5, B["FLOOR"] + 0.01)
    void += cyl((0, 0), B["BORE"] / 2 + 0.30 + 0.5, zc - 0.5, zc + 0.30, B["BORE"] / 2)     # throat chamfer 0.30 x 45
    fl = cyl((0, 0), B["FLOOR_R"], B["FLOOR"], RIM_B + 1) + cyl((0, 0), B["FLOOR_R"], B["FLOOR"], RIM_B + 1,
                                                                   B["FLOOR_R"] + RIM_B + 1 - B["FLOOR"])
    void += prism(chamber, B["FLOOR"], RIM_B + 1) ^ fl
    tube -= void.translate((B["Xs"], Ya, 0))
    # cap: land (chamber - 0.05) 0.20, groove 0.30 (inset 0.15), glue band to the rim, flange 0.20 on the rim
    sp = chamber.buffer(-CAP_CL, quad_segs=16)
    cap = prism(sp, B["LAND"], B["LAND"] + LAND_T) + prism(sp.buffer(-GROOVE, quad_segs=16), B["LAND"] + LAND_T - 0.01,
                                                          B["LAND"] + LAND_T + 0.30 + 0.01)
    cap += prism(sp, B["LAND"] + LAND_T + 0.30, RIM_B + 0.01) + prism(outer, RIM_B, B["TOP"])
    cap = cap.translate((B["Xs"], Ya, 0))
    # rod: round DP from the foot to the head; head with top relief and 45 deg end chamfer outside the flat ledge
    hd = prism(head, Z_HEAD_BOT, Z_ROD_TOP - B["RELIEF"]) + prism(head.buffer(-B["RELIEF"], quad_segs=16),
                                                                  Z_ROD_TOP - B["RELIEF"] - 0.01, Z_ROD_TOP)
    hd ^= cyl((0, 0), LEDGE_R_H[hand], Z_HEAD_BOT, Z_ROD_TOP, LEDGE_R_H[hand] + B["HEAD"][2])
    if BOSS == 2:
        rod = cyl((0, 0), B["DP"] / 2, FOOT_B, Z_HEAD_BOT + 0.01) + hd + foot_flare(B["DP"], FOOT_B)
    else:
        rod = cyl((0, 0), B["DP"] / 2, FOOT_B, Z_HEAD_BOT + 0.01) + hd + cyl((0, 0), PIN_D / 2, FOOT_B - PIN_L, FOOT_B + 0.01)
    rod = rod.translate((B["Xs"], Ya, 0))
    info = dict(skin_under_outline=[round(zmin, 3), round(zmax, 3)], rim=RIM_B, foot=FOOT_B, head_bottom_compressed=Z_HEAD_BOT)
    return tube, cap, rod, info


# ------------------------------------------------------------------ W: T3 tube/cap/rod + N12 braces/door graft
def w_parts():
    tube = tm2mf(trimesh.load(W3 / "W-T3-tube__WR.stl"))
    cap = tm2mf(trimesh.load(W3 / "W-T3-cap__WR.stl"))
    rod0 = tm2mf(trimesh.load(W3 / "W-T3-rod__WR.stl"))
    foot = W["ZG"] - (LINK_DZ_G["W"] if BOSS else FOOT_SEP)      # N14 R2.3: rod down to Z_J
    rod = rod0 ^ md.Manifold.cube((20, 20, 30)).translate((W["Xs"] - 10, W["Ys"] - 10, foot))
    if BOSS == 2:
        rod += foot_flare(W["DP"], foot).translate((W["Xs"], W["Ys"], 0))
    else:
        rod += cyl((W["Xs"], W["Ys"]), PIN_D / 2, foot - PIN_L, foot + 0.01)
    up = tm2mf(trimesh.load(E1 / "stl/body/WR-leg-upper__fixed__white.stl"))
    # keep the N12 drag brace, side stay and door below the wing; drop the N12 core, shoulder and tenon
    graft = up - cyl((W["Xs"], W["Ys"]), 1.40, W["ZG"] - 1, 30)
    graft -= md.Manifold.cube((20, 20, 20)).translate((W["Xs"] - 10, W["Ys"] - 10, 16.70))
    graft -= prism(rr(3.72 + 0.02, 1.92 + 0.02, 0.37), 15.0, 30).translate((W["Xs"], W["Ys"], 0))   # W chamber kept clear
    if SLAB_CLIP_W > 0:                                                  # N14 R3: no N12 slab below Z 9.80 (round T3 barrel only)
        graft -= md.Manifold.cube((40, 40, SLAB_CLIP_W + 5)).translate((W["Xs"] - 20, W["Ys"] - 20, -5))
    tube = tube + graft
    return tube, cap, rod, dict(foot=foot)


def fork(name, foot, zg, r_old, r_new, dy):
    """N12 e1 lower (body, fixed) -> fork. N13 path (FORK_DY 0, BOSS 0, LINK_DZ 0.20): rod replaced by the new rod diameter up to
    FOOT, pin hole, links capped. N14 path: lower translated by the per-gear fork dy (R2.1), optional yoke boss to Z_J (R2.2) with
    the socket (R2.4), links capped at Z_J = ZG - LINK_DZ_G."""
    t = trimesh.load(E1 / ("stl/body/%s-leg-lower__fixed__alloy.stl" % name))
    g, sg = name[0], (1 if name[1] == "R" else -1)
    xs = W["Xs"] if g == "W" else B["Xs"]
    ldz = LINK_DZ_G[g]
    if FORK_DY[g] == 0.0 and not BOSS and ldz == 0.20 and SOCK_D == 0.80 and SOCK_CH == 0.0:   # N13 path, byte-identical
        m = tm2mf(t)
        ys = (W["Ys"] if g == "W" else B["N12_Ys"]) * sg
        m -= md.Manifold.cube((40, 40, 20)).translate((xs - 20, ys - 20, zg - LINK_DZ))
        m -= cyl((xs, ys), r_old + 0.03, 5.45, 30)
        m += cyl((xs, ys), r_new, 5.40, foot)
        m -= cyl((xs, ys), max(r_new, r_old) + 0.03, foot, 30)
        m -= cyl((xs, ys), PIN_D / 2 + PIN_CL, foot - PIN_L - PIN_END, foot + 0.01)
        yb = float(t.bounds[0][1]) if name[1] == "R" else float(t.bounds[1][1])     # N12 inboard paddle face = print bed
        keep = md.Manifold.cube((60, 20, 40)).translate((xs - 30, yb if name[1] == "R" else yb - 20, -5))
        m = m ^ keep
    else:
        # N14: the whole N12 lower moves by d (R hand dy, mirrored), the rod axis stays at the gear's Ys (B: 13.06 incl. YSH)
        d = FORK_DY[g] * sg
        t = t.copy(); t.apply_translation((0, d, 0))
        m = tm2mf(t)
        ys = (W["Ys"] if g == "W" else B["Ys"]) * sg
        zj = zg - ldz
        m -= cyl((xs, ys), r_old + 0.03, 5.45, 30)
        if BOSS == 2:
            v = t.vertices[(t.vertices[:, 2] > 1.5) & (t.vertices[:, 2] < 5.3)]
            y0, y1 = float(v[:, 1].min()), float(v[:, 1].max())                    # full paddle thickness
            zt = zj - FOOT_H                                                       # A3 land tops = foot face
            m += md.Manifold.cube((BOSS_X, y1 - y0, zt - BOSS_Z0)).translate((xs - BOSS_X / 2, y0, BOSS_Z0))
            m -= md.Manifold.cube((40, 40, 20)).translate((xs - 20, ys - 20, zt))        # everything above the lands (links too)
            m -= md.Manifold.cube((2 * LAND_IN, 20, RELIEF_D + 0.01)).translate((xs - LAND_IN, ys - 10, zt - RELIEF_D))
            m -= cyl((xs, ys), SOCK_D / 2, zt - SOCK_DEPTH, zt + 0.01)
            if GROOVE_D > 0:
                gcyl = cyl((xs, ys), GROOVE_D / 2, zt - GROOVE_Z[1], zt - GROOVE_Z[0])
                if GROOVE_SLOT > 0:
                    # bow-tie of two sectors +-GROOVE_SLOT about +X and -X (apex on the socket axis), radius well past the groove
                    a, R = math.radians(GROOVE_SLOT), 1.0
                    tris = [orient(Polygon([(0, 0), (sx_ * R, -R * math.tan(a)), (sx_ * R, R * math.tan(a))])) for sx_ in (1, -1)]
                    wedge = md.Manifold.extrude(md.CrossSection([list(t_.exterior.coords)[:-1] for t_ in tris]),
                                                GROOVE_Z[1] - GROOVE_Z[0] + 0.02).translate((xs, ys, zt - GROOVE_Z[1] - 0.01))
                    gcyl = gcyl ^ wedge
                m -= gcyl
            BOSSINFO.append(dict(name=name, x=[xs - BOSS_X / 2, xs + BOSS_X / 2], y=[round(y0, 4), round(y1, 4)], z=[BOSS_Z0, zt],
                                 lands=[[-1.25, -LAND_IN], [LAND_IN, 1.25]], relief=RELIEF_D, z_j=zj))
        elif BOSS:
            v = t.vertices[(t.vertices[:, 2] > 1.5) & (t.vertices[:, 2] < 5.3)]
            y0, y1 = float(v[:, 1].min()), float(v[:, 1].max())                    # full paddle thickness
            m += md.Manifold.cube((BOSS_X, y1 - y0, zj - BOSS_Z0)).translate((xs - BOSS_X / 2, y0, BOSS_Z0))
            BOSSINFO.append(dict(name=name, x=[xs - BOSS_X / 2, xs + BOSS_X / 2], y=[round(y0, 4), round(y1, 4)], z=[BOSS_Z0, zj]))
        else:
            m += cyl((xs, ys), r_new, 5.40, zj)
        if BOSS != 2:
          m -= md.Manifold.cube((40, 40, 20)).translate((xs - 20, ys - 20, zj))             # cut everything above Z_J
          m -= cyl((xs, ys), r_new + 0.05, zj, 30)                                          # link clear of the rod + 0.05
          m -= cyl((xs, ys), SOCK_D / 2, zj - SOCK_DEPTH, zj + 0.01)
        if BOSS != 2 and SOCK_CH > 0:
            m -= cyl((xs, ys), SOCK_D / 2, zj - SOCK_CH, zj + 0.01, SOCK_D / 2 + SOCK_CH + 0.01)
        yb = float(t.bounds[0][1]) if name[1] == "R" else float(t.bounds[1][1])     # inboard paddle face = print bed
        keep = md.Manifold.cube((60, 20, 40)).translate((xs - 30, yb if name[1] == "R" else yb - 20, -5))
        m = m ^ keep
    _dr = float(os.environ.get("N13_EYE_DR_%s" % name[:2], EYE_DR))   # amend5 C8.1: per-hand bore
    if _dr > 0:
        m = grow_eye(name, m, _dr, (0, FORK_DY[g] * sg if not (FORK_DY[g] == 0.0) else 0.0, 0))
    return m


BOSSINFO = []


def grow_eye(name, m, dr, d=(0, 0, 0)):
    """amend5 C2: enlarge the fork eye bore (print frame: eye axis vertical) by dr in radius, eye centre and paddle unchanged"""
    M = np.array(E1P["%s-leg-lower" % name]["maps"]["fixed"], float)           # N12 print -> body
    M = trimesh.transformations.translation_matrix(d) @ M                    # N14: fork translated by dy
    t = mf2tm(m); t.apply_transform(np.linalg.inv(M))
    zt = float(t.bounds[1][2])
    from shapely.ops import polygonize, unary_union
    from shapely.geometry import LineString as _L
    found = []
    for z in np.arange(0.05, zt, 0.15):
        segs = trimesh.intersections.mesh_plane(t, (0, 0, 1), (0, 0, z))
        for q in polygonize(unary_union([_L(sg[:, :2]) for sg in segs])):
            r = math.sqrt(q.area / math.pi)
            if abs(r - 1.38) < 0.01:
                found.append((q.centroid.x, q.centroid.y, r))
    if len(found) < 4:
        raise SystemExit("EYE NOT FOUND %s" % name)
    f = np.array(found)
    if np.ptp(f[:, 0]) > 0.005 or np.ptp(f[:, 1]) > 0.005:
        raise SystemExit("EYE CENTRE SCATTER %s %s" % (name, np.ptp(f, axis=0)))
    best = tuple(np.median(f, axis=0))
    cx, cy, r0 = best
    GROW.append(dict(name=name, centre_print=[round(cx, 4), round(cy, 4)], r_section=round(r0, 4), dr=dr))
    c = md.Manifold.cylinder(zt + 2, 1.38 + dr, 1.38 + dr, 192).translate((cx, cy, -1))
    return m - xf(c, M)


GROW = []


def main():
    rep = dict(parts={}, notes=[])
    bt, bc, brd, binfo = b_parts("BR")
    brd_l = b_parts("BL")[2] if LEDGE_R_H["BL"] != LEDGE_R_H["BR"] else brd     # per-hand seat flat, then mirrored
    wt, wc, wrd, winfo = w_parts()
    rep["B"], rep["W"] = binfo, winfo
    body = {}
    for g, (t, c, r) in (("W", (wt, wc, wrd)), ("B", (bt, bc, brd))):
        body["%sR-tube" % g], body["%sR-cap" % g], body["%sR-rod" % g] = t, c, r
        body["%sL-tube" % g], body["%sL-cap" % g], body["%sL-rod" % g] = mirror_y(t), mirror_y(c), mirror_y(brd_l if g == "B" else r)
    for nm in ("WR", "WL", "BR", "BL"):
        g = nm[0]
        p = W if g == "W" else B
        dy = 0.0 if g == "W" else (-B["YSH"] if nm[1] == "R" else B["YSH"])
        r_old = (1.45 if g == "W" else 1.55) / 2
        if FORK_DY[g] == 0.0 and not BOSS and LINK_DZ_G[g] == 0.20:
            body["%s-fork@n12" % nm] = fork(nm, p["ZG"] - FOOT_SEP, p["ZG"], r_old, p["DP"] / 2, dy)
            body["%s-fork" % nm] = body["%s-fork@n12" % nm].translate((0, dy, 0))
        else:                                                            # N14: built in place, dy recorded for C1-MATCH
            body["%s-fork" % nm] = fork(nm, p["ZG"] - LINK_DZ_G[g], p["ZG"], r_old, p["DP"] / 2, dy)
    rep["n14"] = dict(GROOVE_SLOT=GROOVE_SLOT, FOOT_W=FOOT_W, FOOT_H=FOOT_H, LAND_IN=LAND_IN, RELIEF_D=RELIEF_D, GROOVE_D=GROOVE_D, GROOVE_Z=GROOVE_Z,
                      SLAB_CLIP_W=SLAB_CLIP_W, PIN_L=PIN_L, LINK_DZ=LINK_DZ_G, FORK_DY=FORK_DY, BOSS=BOSS, SOCK_D=SOCK_D, SOCK_DEPTH=SOCK_DEPTH, SOCK_CH=SOCK_CH,
                      PIN_D=PIN_D, B_FLOOR=B["FLOOR"], B_STROKE=B["STROKE"], LEDGE_R=LEDGE_R_H, boss=BOSSINFO)
    return body, rep


if __name__ == "__main__":
    body, rep = main()
    out = {}
    for k, m in body.items():
        t = mf2tm(m)
        f = OUT / "stl/body" / ("%s__body.stl" % k)
        t.export(f)
        st = stats(t)
        st["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
        out[k] = st
        print(k, st)
    rep["parts"] = out
    rep["eye_grow"] = GROW
    (OUT / "body.json").write_text(json.dumps(rep, indent=1))
