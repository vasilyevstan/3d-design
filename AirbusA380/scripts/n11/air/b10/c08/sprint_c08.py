"""C08 S-PRINT reconciliation reader (lead N11-lead-chal-air.md C08). One reader on plate G-code:
moves G0-G3, arcs expanded at chord error <= 0.0002 (dep_read.arc), travel/wipe/support/aux excluded; bead capsules round caps,
width = the slicer-declared '; LINE_WIDTH:' of the feature; unioned per layer in bed XY. d = max over the upper-layer union boundary,
densified at <= 0.005, of the exact distance to the lower-layer union (0 inside). angle = atan(d / dz). Gate d <= 0.360 (45.00 deg).
usage: sprint_c08.py SLICED.3mf PLATE ZLOW ZHIGH LABEL [--expect-fail]"""
import sys, zipfile, hashlib, math, numpy as np, shapely as sh
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux, capsule
f, plate, zl, zh, lab = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
raw = zipfile.ZipFile(f).read("Metadata/plate_%d.gcode" % plate)
print("INPUT %s plate_%d.gcode sha256 %s" % (f, plate, hashlib.sha256(raw).hexdigest()))
L = {zl: [], zh: []}; widths = {zl: set(), zh: set()}
for i, obj, z, h, role, tool, w, e, path in moves(raw):
    if is_aux(role) or b"travel" in role.lower(): continue
    for zz in L:
        if abs(z - zz) < 1e-3: L[zz].append(capsule(path, w)); widths[zz].add((role.decode(), w))
U = {zz: sh.union_all(v) for zz, v in L.items()}
for zz in U: print("layer Z %.3f: %d beads, area %.3f mm2, widths %s" % (zz, len(L[zz]), U[zz].area, sorted(widths[zz])))
# exterior rule (S-PRINT, as N10): the outer envelope. Interior rings are sparse-infill cells (internal, not printed-skin overhang);
# they are reported as INFO with the same distance reader.
def env(u): return sh.union_all([sh.Polygon(g.exterior) for g in getattr(u, "geoms", [u])])
lo = env(U[zl]); sh.prepare(lo); B = sh.MultiLineString([g.exterior for g in getattr(U[zh], "geoms", [U[zh]])])
loF = U[zl]; sh.prepare(loF); BI = [r for g in getattr(U[zh], "geoms", [U[zh]]) for r in g.interiors]
if BI:
    Pi = np.vstack([[q.coords[0] for q in sh.line_interpolate_point(r, np.linspace(0, r.length, max(2, int(r.length/0.005)+1)))] for r in map(sh.LineString, BI)])
    di = sh.distance(sh.points(Pi), loF); ki = int(np.argmax(di))
    print("INFO interior rings (infill cells) %d: max d %.4f at X %.4f Y %.4f (internal, not gated)" % (len(BI), di[ki], Pi[ki, 0], Pi[ki, 1]))
pts = []
for g in B.geoms:
    n = max(2, int(math.ceil(g.length / 0.005)) + 1)
    pts.append(np.array(sh.line_interpolate_point(g, np.linspace(0, g.length, n)).tolist() and [p.coords[0] for p in sh.line_interpolate_point(g, np.linspace(0, g.length, n))]))
P = np.vstack(pts); d = sh.distance(sh.points(P), lo)
k = int(np.argmax(d)); dz = zh - zl; ang = math.degrees(math.atan(d[k] / dz))
ok = d[k] <= 0.360
print("boundary points %d (spacing <= 0.005)" % len(P))
tag = "CONTROL" if "--expect-fail" in sys.argv else "GATE"
print("%s S-PRINT-C08 %s: max outward d %.6f over dz %.3f = %.3f deg at bed X %.4f Y %.4f Z %.2f (<= 0.360 / 45.00) -> %s" % (
    tag, lab, d[k], dz, ang, P[k, 0], P[k, 1], zh, "PASS" if ok else "FAIL"))
if tag == "CONTROL": print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
