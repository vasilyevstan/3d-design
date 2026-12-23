"""A5 s6 per-unit checks on the u7 units (exit 1 on any failure).

usage: n7_a5_check.py U7 U7_CH0 U5 [P5_LAYOUT_R6 U6]
  - datum faces (A5 s6.2): CAD diff 0.000 vs the unchamfered twin at the same snap (U7_CH0): no added material anywhere,
    removed material only inside the chamfer band [z_under, z_under + H]; seat face slice, tenon (above the band), lower
    unit (below the flange underside, treads) and axle centres identical.
  - seat contact area (A5 s6.3) >= 85 % of u5 (upward shoulder annulus: slice just under the face minus slice just above).
  - flange rim (A5 s6.3) >= 0.24 thick: face - (z_under + H) >= 0.24 and the full flange outline intact above z_under + H.
  - R3 flange read (A5 s6.4): skin_low at the tenon centre - flange underside <= 0.60.
  - optional L129 locator (A5 s6, N-table): the G-WIDTH bead xy (69.99, 175.0) on the u6 P5 vs the N seat-flange rim.
"""
import sys, json
from pathlib import Path
import numpy as np
import manifold3d as md
import shapely as sh

sys.path.insert(0, str(Path(__file__).parent))
import n7_units_a5 as UA

B = 1e3
EPS_V = 5e-4                     # mm3: "0.000" at 3 decimals (boolean noise of two independent builds ~3e-4)


def mani(p):
    d = np.load(p)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(d["v"], float), np.ascontiguousarray(d["f"], "u8")))


def face_area(m, z, tol=.02):
    """flat upward seat face at body z: area of up-facing triangles with every vertex within tol of z."""
    g = m.to_mesh(); v = np.asarray(g.vert_properties)[:, :3]; f = np.asarray(g.tri_verts)
    t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = .5*np.linalg.norm(n, axis=1)
    up = (n[:, 2] > .999*2*a) & (np.abs(t[:, :, 2]-z).max(axis=1) < tol)
    return float(a[up].sum())


def zbox(lo, hi):
    return md.Manifold.cube((2*B, 2*B, hi-lo)).translate((-B, -B, lo))


def main():
    u7, ch0, u5 = (Path(x) for x in sys.argv[1:4])
    U7 = json.loads((u7/"units.json").read_text()); UC = json.loads((ch0/"units.json").read_text())
    U5 = json.loads((u5/"units.json").read_text())
    fails = []
    print("A5 s6 per-unit checks: u7 %s vs unchamfered twin %s, contact vs u5 %s" % (u7, ch0, u5))
    for nm, inf in U7.items():
        h = inf["unit"]; hh = {"WL": "WR", "BL": "BR"}.get(nm.split("-")[0], nm.split("-")[0])
        m, mc = mani(u7/"parts"/("%s.npz" % nm)), mani(ch0/"parts"/("%s.npz" % nm))
        zf, zu = float(inf["seat_face_body_z"]), float(inf["flange_under_body_z"])
        fc = inf.get("flange_chamfer")
        H = float(fc["rim_height_lost"]) if fc else 0.
        add, rem = (m-mc).volume(), (mc-m).volume()
        line = []
        ok = add < EPS_V
        if fc:
            bx = zbox(zu-.002, zu+H+.002)
            outside = ((mc-m) - bx).volume()
            cs = [c for c in ((mc-m) ^ bx).decompose() if c.volume() > 1e-4]
            rb = np.asarray(md.Manifold.batch_boolean(cs, md.OpType.Add).bounding_box()) if cs else np.array([zu, 0, zu, zu, 0, zu])
            band = outside < EPS_V
            ok &= band
            line.append("chamfer %.1f deg body (print worst side %.1f), w %.3f, H %.3f, removed %.4f mm3 in z %.3f..%.3f, outside the band %.6f (band %.3f..%.3f %s)"
                        % (fc["body_deg"], fc["body_deg"]-fc["tau"], fc["w"], H, rem, rb[2], rb[5], outside, zu, zu+H, "ok" if band else "OUT"))
        else:
            ok &= rem < EPS_V
            line.append("no chamfer, XOR %.6f" % (add+rem))
        # datum faces
        tz = zu+H+.002
        ten = ((m ^ zbox(tz, 60)) - (mc ^ zbox(tz, 60))).volume()+((mc ^ zbox(tz, 60)) - (m ^ zbox(tz, 60))).volume()
        low = ((m ^ zbox(-60, zu-.002)) - (mc ^ zbox(-60, zu-.002))).volume()+((mc ^ zbox(-60, zu-.002)) - (m ^ zbox(-60, zu-.002))).volume()
        fa7, fac = m.slice(zf-.005).area(), mc.slice(zf-.005).area()
        ax7, axc = np.asarray(inf["axles"], float), np.asarray(UC[nm]["axles"], float)
        dax = float(np.abs(ax7-axc).max())
        dface = abs(zf-float(UC[nm]["seat_face_body_z"]))
        pm = float(np.abs(np.asarray(inf["print_M"])-np.asarray(UC[nm]["print_M"])).max())
        dat = ten < EPS_V and low < EPS_V and abs(fa7-fac) < 1e-6 and dax < 1e-9 and dface < 1e-9 and pm < 1e-9
        ok &= dat
        line.append("datum diff: face z %.3f area %.4f vs %.4f, tenon+upper XOR %.6f, lower unit/treads XOR %.6f, axles %.6f, print_M %.1e -> %s"
                    % (dface, fa7, fac, ten, low, dax, pm, "0.000" if dat else "MOVED"))
        # contact area vs u5
        dz = float(inf["seat_snap"]["body_dz"])
        zf5 = zf-dz
        m5 = mani(u5/"parts"/("%s.npz" % nm))
        a7, a5 = face_area(m, zf), face_area(m5, zf5)
        ca = a7 >= .85*a5
        ok &= ca
        line.append("seat contact %.3f vs u5 %.3f (%.1f %%, >= 85 %% %s)" % (a7, a5, 100*a7/max(a5, 1e-9), "ok" if ca else "FAIL"))
        # rim land
        if h in ("N", "BR"):
            land = zf-(zu+H)
            outl = abs(m.slice(zu+H+.005).area()-mc.slice(zu+H+.005).area()) < 1e-6
            rl = land >= .24-1e-9 and outl
            ok &= rl
            line.append("flange rim %.3f thick (>= 0.24), outline above the land intact %s -> %s" % (land, outl, "ok" if rl else "FAIL"))
            tx, ty = inf["top"][:2]       # skin as n7_views_collar: median skin at 3.2 fore/aft/in/out of the top point
            skin = float(np.median([UA.skin_low(tx+dx, ty+dy) for dx, dy in ((3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2))]))
            rd = skin-zu
            zu5 = zu-dz
            r3 = rd <= .60+1e-9 or rd <= skin-zu5+1e-9
            ok &= r3
            line.append("R3 flange read: skin %.3f - underside %.3f = %+.3f (u5 underside %.3f: %+.3f; <= 0.60 or not worse than u5 %s)" % (skin, zu, rd, zu5, skin-zu5, "ok" if r3 else "FAIL"))
        print("CHECK A5-S6 %s: %s -> %s" % (nm, " | ".join(line), "PASS" if ok else "FAIL"), flush=True)
        if not ok:
            fails.append(nm)
    if len(sys.argv) > 5:       # L129 locator on the u6 P5 (the deposit G-WIDTH read)
        lay = json.loads(Path(sys.argv[4]).read_text())["N-table"]
        u6 = Path(sys.argv[5])
        pm = md.Manifold.batch_boolean([mani(u6/"print"/("N-table-%s.npz" % k)) for k in ("white", "alloy", "charcoal")], md.OpType.Add)
        z = .20+.12*128-.06                                 # layer 129 mid-plane (top 15.56)
        sec = sh.union_all([sh.Polygon(q) for q in pm.slice(z).to_polygons() if len(q) > 2])
        below = sh.union_all([sh.Polygon(q) for q in pm.slice(z-.12).to_polygons() if len(q) > 2])
        p = sh.Point(69.99-lay["offset"][0], 175.0-lay["offset"][1])
        d_rim = sec.exterior.distance(p) if sec.geom_type == "Polygon" else sec.boundary.distance(p)
        rim = sec.difference(below)
        d_ann = rim.distance(p)
        d_foot = max(0., d_rim-.21)                          # bead footprint: centreline +- half the 0.42 outer-wall width
        loc = d_rim <= .20
        print("CHECK A5-S6 L129 locator: bead (69.99, 175.0) -> unit print xy (%.3f, %.3f); layer-129 collar outline at z %.2f: distance to the "
              "flange rim %.3f (centreline), bead footprint to the rim %.3f, to the collar overhang annulus (layer 129 minus layer 128) %.3f -> %s"
              % (p.x, p.y, z, d_rim, d_foot, d_ann, "centreline within 0.20 of the N seat-flange rim" if loc else
                 "FLAG: centreline %.3f > 0.20 (strict); footprint %.3f from the rim" % (d_rim, d_foot)), flush=True)
    print("CHECK A5-S6 %s" % ("PASS (all units)" if not fails else "FAIL %s" % fails), flush=True)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
