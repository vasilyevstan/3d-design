"""C08 reader (same method as sprint_c08.py) over every layer pair (z, z + 3 layers) with z in [ZA, ZB]: exterior envelope, LINE_WIDTH capsules,
arcs 0.0002, 0.005 sampling. usage: sprint_scan.py SLICED.3mf PLATE ZA ZB LABEL"""
import sys, zipfile, hashlib, math, numpy as np, shapely as sh, collections
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux, capsule
f, plate, za, zb, lab = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
raw = zipfile.ZipFile(f).read("Metadata/plate_%d.gcode" % plate)
print("INPUT %s plate_%d.gcode sha256 %s" % (f, plate, hashlib.sha256(raw).hexdigest()))
L = collections.defaultdict(list)
for i, obj, z, h, role, tool, w, e, path in moves(raw):
    if is_aux(role) or z < za - 0.01 or z > zb + 0.5: continue
    L[round(z, 3)].append(capsule(path, w))
Z = sorted(L); env = {z: sh.union_all([sh.Polygon(g.exterior) for g in getattr(u, "geoms", [u])]) for z, u in ((z, sh.union_all(L[z])) for z in Z)}
worst = (0, None)
for i, z0 in enumerate(Z):
    if z0 > zb or i + 3 >= len(Z): continue
    z1 = Z[i + 3]; lo = env[z0]; sh.prepare(lo); up = env[z1]
    P = np.vstack([[q.coords[0] for q in sh.line_interpolate_point(g.exterior, np.linspace(0, g.exterior.length, int(g.exterior.length / 0.005) + 2))] for g in getattr(up, "geoms", [up])])
    d = sh.distance(sh.points(P), lo); k = int(np.argmax(d)); a = math.degrees(math.atan(d[k] / (z1 - z0)))
    print("pair Z %.3f -> %.3f: d %.6f = %.3f deg at X %.4f Y %.4f" % (z0, z1, d[k], a, P[k, 0], P[k, 1]))
    if a > worst[0]: worst = (a, (z0, z1, d[k], P[k, 0], P[k, 1]))
a, (z0, z1, dd, x, y) = worst
print("GATE S-PRINT-C08-SCAN %s Z %.2f..%.2f: worst %.3f deg (d %.6f over %.3f) at X %.4f Y %.4f Z %.3f (<= 45.00) -> %s" % (lab, za, zb, a, dd, z1 - z0, x, y, z1, "PASS" if a <= 45.0 else "FAIL"))
