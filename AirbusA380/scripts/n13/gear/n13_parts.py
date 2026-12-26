#!/usr/bin/env python3
"""N13 R11 step 4: main-gear parts for W (handoff-W c3759b60, T3 STLs) and B (handoff-B 6-final 2cd22d12), WL/BL mirrored.
Parts per main leg: gland tube (white), tenon cap (white), slider rod with keyed head + glue pin (alloy), fork = N12 e1
lower with the rod cut at FOOT and a pin hole (alloy, N12 print pose, r8 pads unchanged); bogies and the nose = N12 e1.
B gear moved 0.10 inboard (amend4 B16.1): B tube/cap/rod built on |Y| 13.060, B fork + bogies body STLs shifted 0.10.
usage: n13_parts.py OUT   (writes OUT/stl, OUT/stl/body, OUT/plates.json, OUT/parts.json, OUT/build.json)"""
import hashlib
import json
import math
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from scipy.interpolate import griddata
from shapely import affinity as aff
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient

R13 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13")
E1 = R13.parent / "n12/gear/e1/prod"
W3 = R13 / "gear/w/t3"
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
W = dict(Xs=167.875, Ys=31.14, ZG=7.674, DP=1.49, LAND=20.055, TOP=21.475, STROKE=2.70)
FOOT_SEP = 0.60                       # glue foot joint 0.60 below the gland (G-GLUE-SEP >= 0.50)
PIN_D, PIN_L, PIN_CL, PIN_END = 0.70, 0.80, 0.05, 0.10
CAP_CL, GROOVE, LAND_T, GLUE_T = 0.05, 0.15, 0.20, 0.10     # B cap: land 0.20, groove 0.30 tall x 0.15 inset, glue band
LINK_DZ = 0.20                                               # fork link cap below the gland plane (N12 r9/d rule)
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
FOOT_B = B["ZG"] - FOOT_SEP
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


def b_parts():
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
    hd ^= cyl((0, 0), B["LEDGE_R"], Z_HEAD_BOT, Z_ROD_TOP, B["LEDGE_R"] + B["HEAD"][2])
    rod = cyl((0, 0), B["DP"] / 2, FOOT_B, Z_HEAD_BOT + 0.01) + hd + cyl((0, 0), PIN_D / 2, FOOT_B - PIN_L, FOOT_B + 0.01)
    rod = rod.translate((B["Xs"], Ya, 0))
    info = dict(skin_under_outline=[round(zmin, 3), round(zmax, 3)], rim=RIM_B, foot=FOOT_B, head_bottom_compressed=Z_HEAD_BOT)
    return tube, cap, rod, info


# ------------------------------------------------------------------ W: T3 tube/cap/rod + N12 braces/door graft
def w_parts():
    tube = tm2mf(trimesh.load(W3 / "W-T3-tube__WR.stl"))
    cap = tm2mf(trimesh.load(W3 / "W-T3-cap__WR.stl"))
    rod0 = tm2mf(trimesh.load(W3 / "W-T3-rod__WR.stl"))
    foot = W["ZG"] - FOOT_SEP
    rod = rod0 ^ md.Manifold.cube((20, 20, 30)).translate((W["Xs"] - 10, W["Ys"] - 10, foot))
    rod += cyl((W["Xs"], W["Ys"]), PIN_D / 2, foot - PIN_L, foot + 0.01)
    up = tm2mf(trimesh.load(E1 / "stl/body/WR-leg-upper__fixed__white.stl"))
    # keep the N12 drag brace, side stay and door below the wing; drop the N12 core, shoulder and tenon
    graft = up - cyl((W["Xs"], W["Ys"]), 1.40, W["ZG"] - 1, 30)
    graft -= md.Manifold.cube((20, 20, 20)).translate((W["Xs"] - 10, W["Ys"] - 10, 16.70))
    graft -= prism(rr(3.72 + 0.02, 1.92 + 0.02, 0.37), 15.0, 30).translate((W["Xs"], W["Ys"], 0))   # W chamber kept clear
    tube = tube + graft
    return tube, cap, rod, dict(foot=foot)


def fork(name, foot, zg, r_old, r_new, dy):
    """N12 e1 lower (body, fixed) -> fork: rod replaced by the new rod diameter up to FOOT, pin hole, links capped"""
    t = trimesh.load(E1 / ("stl/body/%s-leg-lower__fixed__alloy.stl" % name))
    m = tm2mf(t)
    ys = W["Ys"] if name[0] == "W" else B["N12_Ys"]
    ys *= 1 if name[1] == "R" else -1
    xs = W["Xs"] if name[0] == "W" else B["Xs"]
    m -= md.Manifold.cube((40, 40, 20)).translate((xs - 20, ys - 20, zg - LINK_DZ))
    m -= cyl((xs, ys), r_old + 0.03, 5.45, 30)
    m += cyl((xs, ys), r_new, 5.40, foot)
    m -= cyl((xs, ys), max(r_new, r_old) + 0.03, foot, 30)
    m -= cyl((xs, ys), PIN_D / 2 + PIN_CL, foot - PIN_L - PIN_END, foot + 0.01)
    yb = float(t.bounds[0][1]) if name[1] == "R" else float(t.bounds[1][1])     # N12 inboard paddle face = print bed
    keep = md.Manifold.cube((60, 20, 40)).translate((xs - 30, yb if name[1] == "R" else yb - 20, -5))
    m = m ^ keep
    _dr = float(os.environ.get("N13_EYE_DR_%s" % name[:2], EYE_DR))   # amend5 C8.1: per-hand bore
    if _dr > 0:
        m = grow_eye(name, m, _dr)
    return m


def grow_eye(name, m, dr):
    """amend5 C2: enlarge the fork eye bore (print frame: eye axis vertical) by dr in radius, eye centre and paddle unchanged"""
    M = np.array(E1P["%s-leg-lower" % name]["maps"]["fixed"], float)           # N12 print -> body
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
    bt, bc, brd, binfo = b_parts()
    wt, wc, wrd, winfo = w_parts()
    rep["B"], rep["W"] = binfo, winfo
    body = {}
    for g, (t, c, r) in (("W", (wt, wc, wrd)), ("B", (bt, bc, brd))):
        body["%sR-tube" % g], body["%sR-cap" % g], body["%sR-rod" % g] = t, c, r
        body["%sL-tube" % g], body["%sL-cap" % g], body["%sL-rod" % g] = mirror_y(t), mirror_y(c), mirror_y(r)
    for nm in ("WR", "WL", "BR", "BL"):
        g = nm[0]
        p = W if g == "W" else B
        dy = 0.0 if g == "W" else (-B["YSH"] if nm[1] == "R" else B["YSH"])
        r_old = (1.45 if g == "W" else 1.55) / 2
        body["%s-fork@n12" % nm] = fork(nm, p["ZG"] - FOOT_SEP, p["ZG"], r_old, p["DP"] / 2, dy)
        body["%s-fork" % nm] = body["%s-fork@n12" % nm].translate((0, dy, 0))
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
