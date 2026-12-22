"""Shape-critic fix 1 (merged into C01): tuck both N-door leaves from the 19.8 deg flare to vertical (0 deg), same hinge
line |Y| 3.60 at the OML, same X 14.0-21.2, Z_low 8.00, wall 0.85, same upper bridge and tabs. Only open_deg changes
(69 -> 90 from closed); the leaf outer face then sits at |Y| 3.60 (span 7.20, inside 6.80-7.20).

    n5_doors_tuck.py OUT      (writes OUT/N-doors.npz and OUT/tuck.json; exits 1 on any gate failure)

Gates: max|Y| of N-doors below Z 10.5 <= 3.65; outer span at Z 8.0-8.5 in 6.80-7.20; leaf lean 0-3 deg from vertical;
bridge zone (Z above the bridge floor, > 11.5) identical to g7 (sym-diff <= 1e-6 mm3; the Z > 11.5 difference of the leaf
top edges is reported); min clearance of the door below Z 10.5 and 11.0 to N-leg and N-wheels >= 0.40; to Fuselage
below Z 10.0 >= 0.40 (deviation: the real hinge rim descends to Z 10.67 aft, so the leaf's glued rim band 10.0-10.67
is reported, not gated; it is 0.137 on both g7 and the new door); one body.
Negative control: the g7 door (19.8 deg) must fail the |Y| gate."""
import sys, math, json
from pathlib import Path
import numpy as np, manifold3d as md
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import n5_nose as N
from n5_gearkit import zcol, K
from c2_geometry import array_mesh, save_mesh
from c3_detail import box

N5 = Path(__file__).resolve().parents[2]
G7 = N5/"gear/g7"


def mesh(p):
    return array_mesh(p)


def gates(d, P, label):
    lo = d ^ box((0, -20, -5), (40, 20, 10.5))
    lo11 = d ^ box((0, -20, -5), (40, 20, 11.0))
    lo10 = d ^ box((0, -20, -5), (40, 20, 10.0))
    bb = lo.bounding_box()
    ymax = max(abs(bb[1]), abs(bb[4]))
    v = lo.to_mesh().vert_properties[:, :3]
    band = np.asarray([p for z in (8.05, 8.25, 8.45) for poly in lo.slice(z).to_polygons() for p in poly])
    span = band[:, 1].max()-band[:, 1].min()
    # lean of the outer face: |Y| of outer-most vertices vs Z on the right leaf (Z 8.2 .. 10.4)
    zs = np.linspace(8.3, 10.3, 9)
    yo = [np.asarray([p for poly in (lo ^ box((0, 0, -5), (40, 20, 20))).slice(z).to_polygons() for p in poly])[:, 1].max() for z in zs]
    lean = math.degrees(math.atan(abs(np.polyfit(zs, yo, 1)[0])))
    cl = {k: lo.min_gap(P[k], 2.0) for k in ("N-leg", "N-wheels")}
    cl["Fuselage_below_10_0"] = lo10.min_gap(P["Fuselage"], 2.0)
    cl10_5_body = lo.min_gap(P["Fuselage"], 2.0)          # reported: the leaf's own glued hinge rim (hinge Z 10.67 aft)
    cl11 = {k: lo11.min_gap(P[k], 2.0) for k in ("N-leg", "N-wheels")}
    rec = dict(max_abs_y_below_10_5=round(ymax, 4), outer_span_z8_8_5=round(float(span), 4), lean_deg=round(lean, 2),
               clear_below_10_5={k: round(x, 3) for k, x in cl.items()}, clear_below_11_0={k: round(x, 3) for k, x in cl11.items()},
               fuselage_below_10_5_reported=round(cl10_5_body, 3),
               bodies=len(d.decompose()), volume=round(d.volume(), 3))
    rec["pass_"] = bool(ymax <= 3.65 and 6.80 <= span <= 7.20 + 1e-6 and lean <= 3. and min(cl.values()) >= .40
                        and min(cl11.values()) >= .40 and rec["bodies"] == 1)
    print(f"TUCK {label}", "PASS" if rec["pass_"] else "FAIL", rec, flush=True)
    return rec


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    body = N5/"body/fb14"
    s = mesh(body/"oml-old.npz").scale((K,)*3)
    keep = mesh(body/"aft-nose-keep-old.npz").scale((K,)*3)
    old = mesh(G7/"parts/N-doors.npz")
    rebuilt = N.n5_nose_doors(lambda x, y: zcol(s, x, y), keep)                       # 69 deg: must reproduce g7
    rep = (rebuilt ^ old).volume(), rebuilt.volume(), old.volume()
    assert abs(rep[1]-rep[2]) < 1e-3 and abs(rep[0]-rep[2]) < 1e-3, ("g7 door not reproduced", rep)
    new = N.n5_nose_doors(lambda x, y: zcol(s, x, y), keep, open_deg=90.)
    # C01 joint: the g7 bridge meets the leaf tops / tabs only in a <= 0.05 mm band (bay rib at |Y| 2.0-2.4 tops at
    # Z 11.93), so the deposited door is 3 bodies. A hidden crossbar inside the eroded bay, X 14.0-14.7, |Y| <= 3.3,
    # Z 11.44-11.80 (3 layers under the bridge floor): lands on both leaf tops and carries the bridge's middle strip.
    er = keep
    for dd in ((0, .10, 0), (0, -.10, 0), (0, 0, -.10), (.10, 0, 0)):
        er = er ^ keep.translate(dd)
    bar = box((14.0, -3.3, 11.44), (14.70, 3.3, 11.80)) ^ er
    leaf_overlap = (bar ^ new).volume()
    new = new + bar
    print(f"TUCK crossbar {bar.volume():.4f} mm3 (overlap with leaves/tabs {leaf_overlap:.4f} mm3), bbox {np.round(bar.bounding_box(), 3).tolist()}", flush=True)
    up = box((0, -20, 11.5), (40, 20, 30))
    sym115 = ((new ^ up) - (old ^ up)).volume()+((old ^ up) - (new ^ up)).volume()
    zb = max(zcol(s, 14.35, y) for y in np.linspace(-3.6, 3.6, 9))+.10    # n5_nose_doors bridge floor
    zleaf = zcol(s, 14.0, 3.60)+.05+1e-3                                   # leaf top edge (hinge OML + 0.05) at X 14.0
    zb = max(zb, zleaf)                                                    # bridge zone above every leaf top
    up = box((0, -20, zb), (40, 20, 30))
    sym = ((new ^ up) - (old ^ up)).volume()+((old ^ up) - (new ^ up)).volume()
    print(f"TUCK bridge zone Z>{zb:.3f}: sym-diff {sym:.2e} mm3; Z>11.5 incl. leaf top edges {sym115:.4f} mm3 (leaf only)", flush=True)
    P = {"N-leg": mesh(G7/"parts/N-leg.npz"), "N-wheels": mesh(G7/"parts/N-wheels.npz"),
         "Fuselage": md.Manifold.batch_boolean([mesh(G7/f"air/Fuselage-{k}.npz") for k in (1, 2, 3, 4)], md.OpType.Add)}
    g_new = gates(new, P, "new (0 deg)")
    bar_gap = {k: round(bar.min_gap(P[k], 2.0), 3) for k in ("N-leg", "N-wheels")}
    g_new["crossbar_clearance"] = bar_gap
    g_new["pass_"] = g_new["pass_"] and min(bar_gap.values()) >= .40
    print("TUCK crossbar clearance", bar_gap, flush=True)
    g_old = gates(old, P, "control g7 (19.8 deg)")
    ok_ctl = not g_old["pass_"] and g_old["max_abs_y_below_10_5"] > 3.65
    print(f"TUCK bridge sym-diff vs g7 {sym:.2e} mm3 ({'unchanged' if sym <= 1e-6 else 'CHANGED'}); g7 rebuild check {rep[0]:.4f}/{rep[2]:.4f} mm3 | "
          + ("NEGATIVE CONTROL OK" if ok_ctl else "NEGATIVE CONTROL FAILED") + f": g7 door |Y| {g_old['max_abs_y_below_10_5']} > 3.65 FAIL", flush=True)
    save_mesh(out/"N-doors.npz", new)
    ok = g_new["pass_"] and ok_ctl and sym <= 1e-6
    (out/"tuck.json").write_text(json.dumps(dict(new=g_new, control=g_old, upper_symdiff_mm3=sym, z115_symdiff_mm3=sym115, bridge_floor_z=zb, open_deg=90., pass_=ok), indent=1))
    print("TUCK GATE", "PASS" if ok else "FAIL", flush=True)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(Path(sys.argv[1]).resolve()) else 1)
