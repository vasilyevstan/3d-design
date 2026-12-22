"""N5 wing: close the kit-11 WLG well (from the ungrooved OML), cut the WLG socket (ruling D) at X 134.30, |Y| 24.912,
land Z 14.30 (counterbore r1.50 if the OML under the land is below 14.30), scale xK. Aircraft frame (X, Y, Z) old->new.
Usage: n5_wing.py OUT"""
import sys, math, json
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md, trimesh
from c3_gear_wing import FROZEN_WING, W_BED2AIR
from c2_geometry import array_mesh, save_mesh, write
from n5_body import socket_prism, oml_zmin, K
R = Path(__file__).resolve().parents[3]
SRC = R/"n3/step6-c01/run5/parts"
X, Y, LAND = 134.30, 24.912, 14.30
CB_R = 1.50


def box(a, b):
    a = np.array(a, float); b = np.array(b, float)
    return md.Manifold.cube(tuple(b-a)).translate(tuple(a))


def load_stl(p, M=W_BED2AIR):
    tm = trimesh.load(p)
    v = np.c_[tm.vertices, np.ones(len(tm.vertices))]@M.T
    return md.Manifold(md.Mesh64(np.ascontiguousarray(v, "d"), np.ascontiguousarray(tm.faces, "u8")))


def zcol(m, x, y, top=False):
    b = (m ^ box((x-.005, y-.005, -50), (x+.005, y+.005, 80))).bounding_box()
    return b[5] if top else b[2]


PX = (132.30, 136.30); PY = (17.40, 25.15)      # kit-11 WLG channel (measured: X 132.7-135.9, Y root-25.05)


def fill_strips(w):
    """union of convex hulls over 0.25-mm Y strips: bottom = the wing lower surface sampled at X 132.30 and 136.30
    (lower surface is linear in X there to < 0.01), top = 3.8 mm above (channel roof <= 2.95 above, skin >= 4.3). New-scale frame."""
    ys = np.arange(PY[0], PY[1]+1e-9, .25); hulls = []
    zz = {(x, y): zcol(w, x, max(y, 17.47)) for x in PX for y in ys}
    for y0, y1 in zip(ys[:-1], ys[1:]):
        pts = []
        for x in PX:
            for y in (y0, y1):
                z = zz[(x, y)]; pts += [(x, y, z), (x, y, z+3.8)]
        hulls.append(md.Manifold.hull_points(pts))
    return md.Manifold.batch_boolean(hulls, md.OpType.Add) ^ box((PX[0], 17.46, 0), (PX[1], PY[1], 40)), zz


def roof_depth(w, sg):
    """max tenon depth with a 0.60 roof over the socket footprint (+0.10/side), 0.10 tip clearance."""
    hx, hy = .80+.10, 1.10+.10
    tops = [zcol(w, X+dx, sg*Y+dy, top=True) for dx in np.linspace(-hx, hx, 7) for dy in np.linspace(-hy, hy, 9)]
    return min(tops), min(tops)-.60-.10-LAND


def boss_missing(w, depth, sg=1, wall=.60):
    """socket box (+0.10/side, tip 0.10) grown by a 0.60 sphere (hull of corner spheres) minus the socket must be wing
    material above the highest lower-surface point under the grown footprint (+0.02; the mouth is open by design)."""
    hx, hy = .80+.10, 1.10+.10; z1 = LAND+depth+.10
    sp = [md.Manifold.sphere(wall, 24).translate((X+a*hx, sg*Y+b*hy, z)) for a in (-1, 1) for b in (-1, 1) for z in (LAND, z1)]
    G = md.Manifold.batch_hull(sp)
    zs = max(zcol(w, X+a*(hx+wall), sg*Y+b*(hy+wall)) for a in (-1, 0, 1) for b in (-1, 0, 1)) + .02
    S = box((X-hx, sg*Y-hy, LAND-1), (X+hx, sg*Y+hy, z1))
    return ((G ^ box((X-5, sg*Y-5, zs), (X+5, sg*Y+5, 40))) - S - w).volume()


def wing_n5(n3, sg=1):
    """old-frame n3 wing, returns (wing_new_scale, report, socket_tool). sg=+1 right wing."""
    rep = {}
    w0 = n3.scale((K,)*3)
    fill, zz = fill_strips(w0)
    rep["fill_new_mm3"] = fill.volume()
    w = w0 + fill
    comps = w.decompose()
    rep["enclosed_voids_closed_mm3"] = -sum(c.volume() for c in comps if c.volume() < 0)
    w = max(comps, key=lambda c: c.volume())          # the outer shell alone: the kit-11 channel's side pockets are filled
    rep["bodies_after_fill"] = len(w.decompose())
    rep["void_mm3"] = w0.volume() + fill.volume() - w.volume()    # overlap only; enclosed voids show below
    rep["channel_void_mm3"] = -sum(c.volume() for c in w.decompose() if c.volume() < 0)
    ztop, dmax = roof_depth(w, sg)
    depth = min(3.50, math.floor(dmax/.05)*.05)
    while depth > 2.0 and boss_missing(w, depth, sg) > 1e-3:      # normal-distance wall 0.60 on the sloped skin
        depth = round(depth-.05, 2)
    rep["socket"] = dict(X=X, Y=sg*Y, land_Z=LAND, top_min_over_footprint=ztop, depth_max_for_roof_0_60=dmax, tenon_depth=depth)
    zlo, zhi = oml_zmin(w, X, sg*Y, CB_R)
    rep["socket"]["oml_disk"] = [zlo, zhi]
    T = socket_prism(LAND, depth, sg, xc=X, yc=sg*Y)
    if zlo < LAND:
        T = T + md.Manifold.cylinder(LAND-zlo+1.0, CB_R, CB_R, 64).translate((X, sg*Y, zlo-1.0))
    wn = w - T
    rep["socket_tool_mm3"] = T.volume()
    rep["bodies"] = len(wn.decompose())
    rep["volume_new_mm3"] = wn.volume()
    return wn, rep, T, w0


def surface_dev(m, T=None):
    """G10-wing: lower-surface Z over the channel vs the line between X 132.40 and 136.20 at each Y (no socket columns)."""
    dev = 0.; worst = None
    for y in np.arange(17.6, 25.3, .25):
        za, zb = zcol(m, 132.20, y), zcol(m, 136.40, y)
        for x in np.arange(132.3, 136.31, .2):
            if T is not None and abs(x-X) < 1.6 and abs(y-Y) < 1.6:
                continue
            d = abs(zcol(m, x, y) - (za+(zb-za)*(x-132.20)/4.20))
            if d > dev:
                dev, worst = d, (round(x, 2), round(y, 2))
    return dev, worst


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    n3 = load_stl(SRC/"Wing-R-3-n3.stl")
    w, rep, T, w0 = wing_n5(n3)
    dev, worst = surface_dev(w, T); dev0, worst0 = surface_dev(w0)
    rep["G10_wing"] = dict(dev_new=dev, at=worst, dev_kit11=dev0, at_kit11=worst0)
    s = rep["socket"]
    rep["boss_missing_mm3"] = boss_missing(w + T, s["tenon_depth"])
    rep["boss_missing_depth_3_50_mm3"] = boss_missing(w + T, 3.50)
    save_mesh(out/"Wing-R-n5.npz", w)
    m = w.to_mesh()
    trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts).export(out/"Wing-R-n5-air.stl")
    write(out/"wing-n5.json", rep)
    ok = dev <= .02 and rep["channel_void_mm3"] < 1e-3 and rep["bodies"] == 1 and rep["boss_missing_mm3"] < 1e-3
    print("GATE G10-wing kit-11 WLG channel closed flush: max |dZ| lower surface vs local line %.4f at %s (<= 0.02), enclosed void %.4f mm3, bodies %d, "
          "boss (0.60 wall/roof) missing %.4f mm3 -> %s" % (dev, worst, rep["channel_void_mm3"], rep["bodies"], rep["boss_missing_mm3"], "PASS" if ok else "FAIL"))
    c = dev0 > .5
    print("CONTROL G10-wing kit-11 Wing-R: max |dZ| %.3f at %s -> %s" % (dev0, worst0, "NEGATIVE CONTROL OK" if c else "CONTROL FAILED"))
    print("socket", json.dumps(s))
    print(json.dumps({k: v for k, v in rep.items() if k != "socket"}))
    c2 = rep["boss_missing_depth_3_50_mm3"] > .01
    print("CONTROL G9-wing-boss ruled 3.50 tenon in this wing: wall deficit %.4f mm3 -> %s" % (rep["boss_missing_depth_3_50_mm3"], "NEGATIVE CONTROL OK" if c2 else "CONTROL FAILED"))
    sys.exit(0 if ok and c and c2 else 1)


if __name__ == "__main__":
    main(sys.argv[1])
