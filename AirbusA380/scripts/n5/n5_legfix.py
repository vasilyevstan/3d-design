"""N5 lead-final fixes on the legs (P5 only): gear/g8 -> gear/g9.
    n5_legfix.py SRC_GK OUT_GK
F-A: WR/WL tenon tip face moved 0.15 toward the land (tenon 3.10 -> 2.95 above the shoulder; section, key, land,
     shoulder, side stay unchanged): leg minus the slab above tip-0.15 over the tenon footprint.
F-B: nose leg +0.14 along the raked strut axis: a 0.14 slab inserted in the shoulder collar (cut Z ROOF-0.30); in the
     aircraft frame the shoulder/land/tenon stay on the roof and everything below the cut moves 0.14 down the axis.
     The nose-wheel part (P4, bytes unchanged) is translated with it in the assembly frame only."""
import sys, json, math, shutil
from pathlib import Path
import numpy as np, manifold3d as md
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import n5_gear as G
import n5_nose as N

TIP_CUT, NOSE_ADD = .15, .14


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh(d["v"].astype(np.float32), d["f"].astype(np.uint32)))


def save(m, p):
    me = m.to_mesh()
    np.savez(p, v=np.asarray(me.vert_properties)[:, :3].astype(np.float64), f=np.asarray(me.tri_verts).astype(np.int64))


def box(lo, hi):
    return md.Manifold.cube(tuple(np.subtract(hi, lo))).translate(tuple(lo))


def main(src, out):
    shutil.copytree(src, out)
    P = out/"parts"; info = {}
    S = G.SPEC["WR"]
    for h, sg in (("WR", 1), ("WL", -1)):
        leg = load(P/f"{h}-leg.npz")
        bb = leg.bounding_box(); top = bb[5]
        X, Y = S["strut"][0], sg*S["strut"][1]
        cut = box((X-1.5, Y-1.8, top-TIP_CUT), (X+1.5, Y+1.8, top+1))
        new = leg-cut
        info[h] = dict(top_old=top, top_new=new.bounding_box()[5], removed_mm3=leg.volume()-new.volume(),
                       bodies=len(new.decompose()), x_extent=(bb[0], bb[3]))
        save(new, P/f"{h}-leg.npz")
    leg = load(P/"N-leg.npz")
    zc = N.ROOF-.30; t = math.tan(math.radians(N.RAKE)); c = math.cos(math.radians(N.RAKE))
    dz = NOSE_ADD*c; dx = -NOSE_ADD*math.sin(math.radians(N.RAKE))   # down the axis: axis x grows with z (top aft)
    big = 100.
    up = leg ^ box((-big, -big, zc), (big, big, big))
    lo = leg ^ box((-big, -big, -big), (big, big, zc))
    sec = leg.slice(zc)
    slab = md.Manifold.extrude(sec, dz+.004).translate((0, 0, zc-dz-.002))
    # shear the slab so it follows the raked axis (x = x(zc) + (z - zc) tan)
    slab = slab.transform(np.array([[1., 0, t, -zc*t], [0, 1, 0, 0], [0, 0, 1, 0]]))
    new = G.union([up, slab, lo.translate((dx, 0, -dz))]) if hasattr(G, "union") else up+slab+lo.translate((dx, 0, -dz))
    info["N"] = dict(cut_z=zc, slab_axis=NOSE_ADD, dz=dz, dx=dx, vol_old=leg.volume(), vol_new=new.volume(),
                     bodies=len(new.decompose()), zmin_old=leg.bounding_box()[2], zmin_new=new.bounding_box()[2],
                     section_area=sec.area())
    save(new, P/"N-leg.npz")
    wh = load(P/"N-wheels.npz").translate((dx, 0, -dz))
    save(wh, P/"N-wheels.npz")
    (out/"legfix.json").write_text(json.dumps(info, indent=1, default=float))
    ok = all(v["bodies"] == 1 for v in info.values()) and all(abs(info[h]["top_old"]-info[h]["top_new"]-TIP_CUT) < 1e-3 for h in ("WR", "WL"))
    print("LEGFIX", json.dumps(info, default=float))
    print("GATE legfix build (one body each, WR/WL top -0.150, N +0.14 slab):", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
