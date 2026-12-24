"""Deposited s3a vs s3c per-layer XOR: union of bead capsules (declared widths), perimeter/exterior roles vs all model roles."""
import sys, zipfile, hashlib, numpy as np, collections, shapely as sh
sys.path.insert(0, "../work"); from dep_read import moves, is_aux
def layers(f):
    raw = zipfile.ZipFile(f).read("Metadata/plate_1.gcode"); print("INPUT", f, "plate_1.gcode sha256", hashlib.sha256(raw).hexdigest()[:16])
    L = collections.defaultdict(list); R = collections.defaultdict(set)
    for i, obj, z, h, role, tool, w, e, path in moves(raw):
        if is_aux(role): continue
        L[round(z, 3)].append(sh.buffer(sh.LineString(path[:, :2] if path.shape[1] > 2 else path), w / 2, quad_segs=6)); R[round(z, 3)].add(role)
    return L, R
a, ra = layers(sys.argv[1]); c, rc = layers(sys.argv[2])
rows = []
for z in sorted(set(a) | set(c)):
    ua = sh.union_all(a.get(z, [])); uc = sh.union_all(c.get(z, [])); x = sh.symmetric_difference(ua, uc)
    hd = ua.hausdorff_distance(uc) if not ua.is_empty and not uc.is_empty else float("nan")
    rows.append((z, ua.area, uc.area, x.area, hd))
for lo, hi, nm in ((0, 54.0, "Z < 54.08"), (54.0, 61.3, "Z 54.08-61.22 band"), (61.3, 99, "Z > 61.22 peg/socket")):
    r = [q for q in rows if lo <= q[0] < hi]; w = max(r, key=lambda q: q[3])
    print("%s: %d layers; outline-union XOR max %.4f mm2 at Z %.2f (areas %.3f / %.3f), Hausdorff max %.4f mm; layers with XOR > 0.01 mm2: %d"
          % (nm, len(r), w[3], w[0], w[1], w[2], max(q[4] for q in r), sum(q[3] > 0.01 for q in r)))
