"""B14h gate 2: the f137 G-code inside body X 17.5..29.5, |Y| <= 2.5, Z <= 19.995 equals f136j's with 0 changed moves.
Every extruding move (all roles incl. support; arcs expanded) with any point in the box is keyed by (layer Z, h, role, tool, width,
E rounded 1e-5, polyline rounded 1e-4) in body frame; the two multisets must be equal. Also the whole-plate count of layers Z <= 19.995.
Control (must FAIL): the same comparison with one in-box move's E bumped by 1 % in the variant.
usage: land_diff.py VAR.gcode.3mf REF.gcode.3mf SPEC.json [plate]"""
import sys, json, zipfile, hashlib, collections, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from dep_read import moves
A = sys.argv; V, Rf, SP = A[1:4]; PL = A[A.index("--plate")+1] if "--plate" in A else "1"
ZLO = float(A[A.index("--zmin")+1]) if "--zmin" in A else -1e9; ZHI = float(A[A.index("--zmax")+1]) if "--zmax" in A else 19.995
pl = json.load(open(SP))["place"]["fore"]; R, T = np.asarray(pl["bed_rot_body_to_bed"]), np.asarray(pl["bed_offset"])
def keys(arch):
    raw = zipfile.ZipFile(arch).read("Metadata/plate_%s.gcode" % PL); C = collections.Counter(); n = 0
    for i, obj, z, h, role, tool, w, e, pts in moves(raw):
        zz = z - T[2]
        if zz > ZHI + 1e-6 or zz < ZLO - 1e-6: continue
        P = (pts - T[:2]) @ R[:2, :2].T
        if not ((P[:, 0] >= 17.5) & (P[:, 0] <= 29.5) & (np.abs(P[:, 1]) <= 2.5)).any(): continue
        C[(round(zz, 4), h, role, tool, w, round(e, 5), tuple(np.round(P, 4).ravel()))] += 1; n += 1
    return C, n, hashlib.sha256(raw).hexdigest()
cv, nv, sv = keys(V); cr, nr, sr = keys(Rf)
d1 = cv - cr; d2 = cr - cv; ch = sum(d1.values()) + sum(d2.values())
zs = sorted({k[0] for k in list(d1) + list(d2)})
print("GATE LAND-UNCHANGED %s: %s (%s) vs %s (%s) in body X 17.5..29.5 |Y|<=2.5 Z %s..%s: %d vs %d moves, changed %d (only-var %d, only-ref %d) layers %s" % (
    "PASS" if ch == 0 else "FAIL", Path(V).parent.name, sv[:12], Path(Rf).parent.name, sr[:12], ZLO if ZLO > -1e8 else "-", ZHI, nv, nr, ch, sum(d1.values()), sum(d2.values()), zs[:8]))
k = next(iter(cv)); cc = cv.copy(); cc[k] -= 1; cc[k[:5] + (round(k[5] * 1.01, 5),) + k[6:]] += 1
c2 = sum((cc - cr).values()) + sum((cr - cc).values())
print("CONTROL LAND-UNCHANGED-E+1%%: one in-box move (Z %.4f) E x1.01 -> changed %d -> %s" % (k[0], c2, "FAIL (as required) NEGATIVE CONTROL OK" if c2 else "MISSED"))
sys.exit(0 if ch == 0 and c2 else 1)
