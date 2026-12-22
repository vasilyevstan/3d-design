"""C30 kit-level seam gates for Part Z fallback J2 (house joiner on P4, pockets in P1 fore / P2 aft), from shipped G-code:
  G5  clearance 0.08-0.15 normal per side on every working course (walls horizontal; roof flanks horizontal / sqrt 2),
      engagement >= 18.0 per side and pocket spare >= 0.60, zero support in the pocket windows and on the joiner,
      unbacked run <= 4.0 with both anchors (pocket windows, joiner)
  G12-key  joiner deposited Sx, Sy >= 210 on every 0.5 slab |x - X_CUT| <= 18.0 (weakest of 5 planes)
Every gate has a negative control that must FAIL.
usage: c30kitj2.py PROJECT SLICE_JSON J1_PROJECT(v4) OUT_JSON
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

PROJ, SJ, PJ1, OUTJ = map(Path, sys.argv[1:5])
sys.argv = [sys.argv[0], str(OUTJ.parent)]
sys.path.insert(0, str(Path(__file__).parent))
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402

X, KZ = G.X_CUT, G.KEY_Z
HW, HH = G.J2_W / 2, G.J2_H / 2
ZWALL = KZ + HH - HW                     # joiner wall-top z
ZCORNER = ZWALL + G.J2_GAP * (math.sqrt(2) - 1)   # pocket wall-top corner z (mitre offset)
ZFLOOR, ZAPEX = KZ - HH, KZ + HH
lay = json.loads(SJ.read_text())["layout"]
SEG = lambda R: (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
res = {}
EFC = 0.0


def body_mask(R):
    return ~P.feat_mask(R, P.SKIP_TEST) & SEG(R)


def bed_z(R, m):
    z = R["ztop"][m]
    return float(z.min() - np.median(R["h"][m][z == z.min()]))


# ---------------------------------------------------------------- pockets (P1 fore side -1, P2 aft side +1)
def pocket(R, d, side):
    m = body_mask(R); zs = bed_z(R, m)
    st = [X + side * s for s in (1, 4, 8, 12, 16, 19)]
    voids, depth = {}, None
    for zc in np.unique(np.round(R["ztop"][m], 4)):
        mm = m & (np.round(R["ztop"], 4) == zc)
        h = float(np.median(R["h"][mm])); za = zc - zs - d[2]; zm = za - h / 2
        if zm < ZFLOOR - 1.0 or zm > ZAPEX + 1.0:
            continue
        U = P.capsule_union(R, mm)
        for xs in st:
            bx = xs + d[0]
            v = Q.void_at(Q.chord(U, (bx, d[1] - 12), (bx, d[1] + 12), None), 12.0, 24.0)
            if v:
                voids[(round(side * (xs - X), 2), round(zm, 4))] = (v[0] - 12, v[1] - 12)
        if abs(zm - KZ) < 0.15 and depth is None:
            p0 = (d[0] + X - side * 1.0, d[1] + 0.0); p1 = (d[0] + X + side * 25.0, d[1])
            v = Q.void_at(Q.chord(U, p0, p1, None), 1.0 + 5.0, 26.0)
            depth = round(v[1] - 1.0, 4) if v else 0.0
    return voids, depth, zs


# ---------------------------------------------------------------- joiner on P4 (bed = R p + off; R = [[1,0,0],[0,0,-1],[0,1,0]])
J = lay["Joiner"]; assert np.allclose(J["rot"], [[1, 0, 0], [0, 0, -1], [0, 1, 0]]); off = J["offset"]
R4 = P.load(PROJ, 4)
oj = [k for k, v in R4["names"].items() if v == "Joiner"]
mJ = body_mask(R4) & ((R4["obj"] == oj[0]) if oj else (np.minimum(R4["y0"], R4["y1"]) > off[1] - ZAPEX - 2) &
                       (np.maximum(R4["y0"], R4["y1"]) < off[1] - ZFLOOR + 2) & (np.abs((R4["x0"] + R4["x1"]) / 2 - off[0] - X) < 21))
zs4 = bed_z(R4, mJ)
jl = []                                   # (y0, y1, U) per joiner layer: body y band
for zc in np.unique(np.round(R4["ztop"][mJ], 4)):
    mm = mJ & (np.round(R4["ztop"], 4) == zc)
    h = float(np.median(R4["h"][mm])); bz = zc - zs4
    jl.append((bz - h - off[2], bz - off[2], P.capsule_union(R4, mm)))
# first (bed) layer = joiner -y face: the slicer insets its contour by elephant-foot compensation; the measured inset (first-layer z
# extent vs the second layer at mid-joiner) is restored on that layer only, so the face reads where the squished bead lands
_zi0 = [t for t in (lambda U: [(off[1] - (-60 + b), off[1] - (-60 + a)) for a, b in Q.chord(U, (off[0] + X + 5, -60), (off[0] + X + 5, 200), None)])(jl[0][2])]
_zi1 = [t for t in (lambda U: [(off[1] - (-60 + b), off[1] - (-60 + a)) for a, b in Q.chord(U, (off[0] + X + 5, -60), (off[0] + X + 5, 200), None)])(jl[1][2])]
EFC = round(max(0.0, min(a for a, b in _zi0) - min(a for a, b in _zi1)), 4)
res["efc_first_layer_inset"] = EFC


def joiner_zint(U, xs):
    """body-z solid intervals of a joiner layer at body x = xs (chord along bed y)."""
    bx = xs + off[0]
    zi = [(off[1] - (-60 + b), off[1] - (-60 + a)) for a, b in Q.chord(U, (bx, -60), (bx, 200), None)]
    if U is jl[0][2] and zi:                      # restore the elephant-foot inset at the two outer ends of the bed layer
        lo, hi = min(a for a, b in zi), max(b for a, b in zi)
        zi = [(a - EFC if a == lo else a, b + EFC if b == hi else b) for a, b in zi]
    return zi


def joiner_flank(xs):
    """outer flank curve: (y_mid, z_top) per layer -> y-extent at z by interpolation of the deposited edge."""
    pts = []
    for y0, y1, U in jl:
        zi = joiner_zint(U, xs)
        zi = [t for t in zi if t[1] > ZFLOOR - 1 and t[0] < ZAPEX + 1]
        if zi:
            pts.append(((y0 + y1) / 2, min(t[0] for t in zi), max(t[1] for t in zi), y0, y1))
    return pts


def joiner_y_at(pts, z):
    """deposited joiner y-extent at body z: walls = outermost layer band edge; roof = interpolated layer-mid edge."""
    inside = [p for p in pts if p[1] <= z <= p[2]]
    if not inside:
        return None
    lo, hi = min(p[3] for p in inside), max(p[4] for p in inside)
    if z > ZCORNER:                       # roof: deposited edge passes through the layer mid where z_top crosses z
        ys = sorted(pts); yv = np.array([p[0] for p in ys]); zt = np.array([p[2] for p in ys])
        L = yv < 0; Rr = yv > 0
        def cross(yy, zz):
            o = np.argsort(zz)
            return float(np.interp(z, zz[o], yy[o]))
        lo = cross(yv[L], zt[L]) if L.sum() > 1 else lo
        hi = cross(yv[Rr], zt[Rr]) if Rr.sum() > 1 else hi
    return lo, hi


def clearance(voids, side, jy=None):
    out = []
    flank_cache = {}
    for (s, zm), (vy0, vy1) in voids.items():
        if zm < ZFLOOR + 0.5 or zm > ZAPEX - 0.5 or ZWALL < zm < ZCORNER:
            continue
        xs = X + side * s
        if jy is None:
            if s not in flank_cache:
                flank_cache[s] = joiner_flank(xs)
            j = joiner_y_at(flank_cache[s], zm)
        else:
            j = jy(s, zm)
        if j is None:
            continue
        f = 1 / math.sqrt(2) if zm > ZCORNER else 1.0
        out.append((s, zm, round((j[0] - vy0) * f, 4), round((vy1 - j[1]) * f, 4)))
    return out


def joiner_len():
    """deposited joiner length along x at body y ~ 0, z = KEY_Z (layer containing y 0)."""
    for y0, y1, U in jl:
        if y0 <= 0 <= y1:
            by = off[1] - KZ
            segs = Q.chord(U, (off[0] + X - 25, by), (off[0] + X + 25, by), None)
            segs = [(a - 25, b - 25) for a, b in segs]
            return round(max(b for a, b in segs) - min(a for a, b in segs), 4), segs
    return 0.0, []


def section(xs, clip=None):
    rects = []
    for y0, y1, U in jl:
        for a, b in joiner_zint(U, xs):
            r = (y0, y1, a, b)
            if clip:
                r = (max(r[0], -clip), min(r[1], clip), max(r[2], KZ - clip), min(r[3], KZ + clip))
            if r[1] > r[0] and r[3] > r[2]:
                rects.append(r)
    return Q.sect_props(rects)


d_f = lay["Fuselage_Fore"]["offset"]; d_a = lay["Fuselage_Aft"]["offset"]
for nm in ("Fuselage_Fore", "Fuselage_Aft"):
    assert np.allclose(lay[nm]["rot"], np.eye(3)), nm
R1 = P.load(PROJ, 1); R2 = P.load(PROJ, 2)
vf, depf, zs1 = pocket(R1, d_f, -1)
va, depa, zs2 = pocket(R2, d_a, +1)
cf = clearance(vf, -1); ca = clearance(va, +1)
allc = [c for r in cf + ca for c in r[2:]]
res["clearance"] = dict(fore=cf, aft=ca)
Q.gate("KIT-J2 G5 clearance 0.08-0.15 normal/side every working course (fore + aft pockets)",
       bool(allc) and min(allc) >= 0.08 and max(allc) <= 0.15,
       f"n={len(allc)} (fore {len(cf)}, aft {len(ca)} courses x stations) min {min(allc):.4f} max {max(allc):.4f}")
L, lsegs = joiner_len()
eng = min(L / 2, depf, depa); spare = min(depf, depa) - L / 2
res.update(joiner_len=L, joiner_segs=lsegs, pocket_depth_fore=depf, pocket_depth_aft=depa, engagement=eng, spare=spare)
Q.gate("KIT-J2 G5 engagement >= 18.0 per side, pocket spare >= 0.60 (both pockets)", eng >= 18.0 and spare >= 0.60,
       f"joiner {L:.3f} (outer extent of the y~0 layer) pockets fore {depf:.3f} aft {depa:.3f} engagement {eng:.3f} spare {spare:.3f}")
# support: none in the pocket windows / on the joiner
SUP = ("Support", "Support interface", "Support transition")


def support_in(R, d, zs, x0, x1, ywin=8.0, zlo=ZFLOOR - 0.6, zhi=ZAPEX + 0.6):
    s = P.feat_mask(R, SUP)
    ax = (R["x0"] + R["x1"]) / 2 - d[0]; ay = (R["y0"] + R["y1"]) / 2 - d[1]; az = R["ztop"] - zs - d[2]
    return int((s & (ax > x0) & (ax < x1) & (np.abs(ay) < ywin) & (az > zlo) & (az < zhi)).sum())


sJ = P.feat_mask(R4, SUP)
jx = (R4["x0"] + R4["x1"]) / 2 - off[0]; jyb = (R4["y0"] + R4["y1"]) / 2
jbox = sJ & (np.abs(jx - X) < G.J2_LEN / 2 + 1) & (jyb > off[1] - ZAPEX - 1) & (jyb < off[1] - ZFLOOR + 1)
ns = dict(P1_fore_pocket=support_in(R1, d_f, zs1, X - G.J2_DEPTH - 1, X + 0.5),
          P2_aft_pocket=support_in(R2, d_a, zs2, X - 0.5, X + G.J2_DEPTH + 1), P4_joiner=int(jbox.sum()))
res["support"] = ns
Q.gate("KIT-J2 G5 zero support roads in both pocket windows and on the joiner", all(v == 0 for v in ns.values()),
       " ".join(f"{k} {v}" for k, v in ns.items()))
# unbacked
ub = {}
for R, nm, d, zs, cond in ((R1, "P1_fore_pocket", d_f, zs1, lambda ax, ay, az: (ax > X - G.J2_DEPTH - 3) & (ax < X + 0.5)),
                           (R2, "P2_aft_pocket", d_a, zs2, lambda ax, ay, az: (ax > X - 0.5) & (ax < X + G.J2_DEPTH + 3))):
    m = body_mask(R)
    allr = P.unbacked_runs(R, m & ~P.feat_mask(R, ("Sparse infill",)))
    runs = [r for r in allr if bool(cond(r["xy"][0] - d[0], r["xy"][1] - d[1], r["z"] - zs - d[2])) and
            abs(r["xy"][1] - d[1]) < HW + 2.6 and ZFLOOR - 2.6 < r["z"] - zs - d[2] < ZAPEX + 2.6]
    ub[nm] = P.run_verdict(runs)
ub["P4_joiner"] = P.run_verdict(P.unbacked_runs(R4, mJ & ~P.feat_mask(R4, ("Sparse infill",))))
res["unbacked"] = ub
Q.gate("KIT-J2 G5 unbacked run <= 4.0, both anchors (pocket windows, joiner)", all(v["ok"] for v in ub.values()),
       "; ".join(f"{n} worst {v['worst_run']} floating {v['n_floating']} long {v['n_long']}" for n, v in ub.items()))
# G12-key
slabs = {}
for k in range(-36, 36):
    pl = [section(xs) for xs in np.linspace(X + k * 0.5 + 0.02, X + k * 0.5 + 0.48, 5)]
    slabs[k] = min(pl, key=lambda t: min(t[0], t[1]))
mSx = min(v[0] for v in slabs.values()); mSy = min(v[1] for v in slabs.values())
res["g12"] = dict(min_Sx=round(mSx, 2), min_Sy=round(mSy, 2), slabs={k: [round(a, 2) for a in v] for k, v in slabs.items()})
Q.gate("KIT-J2 G12-key joiner deposited Sx, Sy >= 210 every 0.5 slab |x-X_CUT| <= 18.0", mSx >= 210 and mSy >= 210,
       f"min Sx {mSx:.1f} min Sy {mSy:.1f} (A {min(v[2] for v in slabs.values()):.1f})")

# ---------------------------------------------------------------- controls (same predicates)
c0 = [c for side, vv in ((-1, vf), (1, va)) for r in clearance(vv, side, jy=lambda s, zm, vv=vv: vv[(s, zm)]) for c in r[2:]]
Q.control("KIT-J2 G5 0.00/side (joiner faces on the shipped pocket walls)", not (c0 and min(c0) >= 0.08 and max(c0) <= 0.15),
          f"n={len(c0)} min {min(c0):.4f} max {max(c0):.4f}")
c3 = [c for side, vv in ((-1, vf), (1, va)) for r in clearance(vv, side, jy=lambda s, zm, vv=vv: (vv[(s, zm)][0] + 0.30, vv[(s, zm)][1] - 0.30))
      for c in r[2:]]
Q.control("KIT-J2 G5 0.30/side loose joiner (faces 0.30 inside the shipped walls)", not (c3 and min(c3) >= 0.08 and max(c3) <= 0.15),
          f"n={len(c3)} min {min(c3):.4f} max {max(c3):.4f}")
sp19 = 19.0 - L / 2
Q.control("KIT-J2 G5 19.0 pocket", not (min(L / 2, 19.0) >= 18.0 and sp19 >= 0.60), f"spare {sp19:.3f}")
R1c = P.load(PJ1, 1); lc = json.loads((PJ1.parent / "slice_c30_v4.json").read_text())["layout"] if (PJ1.parent / "slice_c30_v4.json").exists() else lay
dc = lc["Fuselage_Fore"]["offset"]; mc = body_mask(R1c)
nsc = support_in(R1c, dc, bed_z(R1c, mc), X - 0.5, X + 19.5, zlo=G.KEY_Z - G.KEY_H / 2 - 1.0, zhi=G.KEY_Z + G.KEY_H / 2 + 0.6)
# same predicate, window placed on the J1 v4 male key (supported key) instead of the J2 pocket
Q.control("KIT-J2 G5 zero-support predicate on the J1 v4 P1 key window (supported key)", not (nsc == 0), f"support roads {nsc}")
R2c = P.load(Q.CHAL / "pc-hex/sliced.3mf")
v = P.run_verdict(P.unbacked_runs(R2c, ~P.feat_mask(R2c, P.SKIP_TEST)))
Q.control("KIT-J2 G5 unbacked: no-support hex (pc-hex)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
cn = [section(xs, clip=0.5) for xs in np.linspace(X + 15 + 0.02, X + 15 + 0.48, 5)]
cn = min(cn, key=lambda t: min(t[0], t[1]))
Q.control("KIT-J2 G12-key 1.0 neck at X+15 (deposits clipped to 1.0 x 1.0)", not (cn[0] >= 210 and cn[1] >= 210),
          f"Sx {cn[0]:.2f} Sy {cn[1]:.2f}")
res["lines"] = Q.LINES
OUTJ.write_text(json.dumps(res, indent=1, default=str))
