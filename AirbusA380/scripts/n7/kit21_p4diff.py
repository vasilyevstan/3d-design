"""N7 kit-21: describe the layer differences between two slices of one plate (the gated p4-r8-fb2 slice and its reopened
re-slice): per layer the footprint symmetric difference and, per feature/tool, the path length / volume difference and
the two-way Hausdorff distance of the paths. Lists every layer that the K-RESLICE deposit rule (c3_kit.compare_deposits,
strict, applied to the single layer) fails - the gate itself prints only the first 20 - with the feature/tool rows whose
length differs > 0.01 mm, volume > 0.001 mm3 or paths > 0.025 mm apart; zero-length stationary-prime points <= 0.001 mm3
(not position-checked by the rule, C07) are left out of the rows. usage: kit21_p4diff.py A.3mf B.3mf [PLATE] [--layers I,J] (--layers: only those layers, rows printed)"""
import sys
from pathlib import Path
import shapely as sh
sys.path[:0] = ["/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/src/scripts"]
from c3_kit import deposit_layers, plate_gcode, compare_deposits, aux_point

a_p, b_p = Path(sys.argv[1]), Path(sys.argv[2])
k = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 1
LS = {int(v) for v in sys.argv[sys.argv.index("--layers") + 1].split(",")} if "--layers" in sys.argv else set()
A, B = deposit_layers(plate_gcode(a_p, k)), deposit_layers(plate_gcode(b_p, k))
print(f"{a_p.parent.name}/{a_p.name} vs {b_p.parent.name}/{b_p.name}: layers {len(A)} / {len(B)}, same z list {[z for z, _ in A] == [z for z, _ in B]}")
tot = {}
n_diff, fl = 0, []
for i, ((za, x), (zb, y)) in enumerate(zip(A, B), 1):
    if LS and i not in LS:
        continue
    fp = lambda s: sh.union_all(sh.buffer([q.path for q in s], [q.radius for q in s], quad_segs=8)) if s else sh.Polygon()
    d = fp(x).symmetric_difference(fp(y)).area
    L, V = {}, {}
    for side, s in ((0, x), (1, y)):
        for q in s:
            f = (q.feature, q.tool)
            L.setdefault(f, [0., 0.])[side] += q.path.length
            V.setdefault(f, [0., 0.])[side] += q.volume
            tot.setdefault(f, [0., 0.])[side] += q.volume
    rows = []
    xs, ys = [q for q in x if not aux_point(q)], [q for q in y if not aux_point(q)]
    for f in sorted(L):
        dl, dv = L[f][1] - L[f][0], V[f][1] - V[f][0]
        gx = sh.GeometryCollection([q.path for q in xs if (q.feature, q.tool) == f])
        gy = sh.GeometryCollection([q.path for q in ys if (q.feature, q.tool) == f])
        if gx.is_empty and gy.is_empty:
            continue
        h = sh.hausdorff_distance(gx, gy, densify=.25) if not gx.is_empty and not gy.is_empty else float("inf")
        if abs(dl) > .01 or abs(dv) > .001 or h > .025:
            rows.append(f"{f[0]}/T{f[1]} dlen {dl:+.3f} mm dvol {dv:+.4f} mm3 hausdorff {h:.3f} mm")
    pf = compare_deposits([(za, x)], [(zb, y)])["pass_"]
    if LS or not pf:
        n_diff += 1
        fl.append(i)
        print(f"  {'passes' if pf else 'FAILED'} L{i} z {za:.3f}: footprint XOR {d:.4f} mm2 | " + ("; ".join(rows) if rows else "paths within 0.025 mm, length/volume equal"))
print(f"layers listed (--layers {sorted(LS)})" if LS else f"layers failing the deposit rule: {n_diff} {fl}")
print("whole plate volume per feature/tool that differs by > 0.001 mm3: "
      + (", ".join(f"{f[0]}/T{f[1]} {v[1]-v[0]:+.4f} mm3" for f, v in sorted(tot.items()) if abs(v[1]-v[0]) > .001) or "none"))
