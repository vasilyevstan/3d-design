"""G-DIFF (lead N11-lead-chal-air C08): candidate - s3a mesh XOR (stand-world, gate frame) confined to Z 54.08..pad top, <= 0.09 deep
normal to the surface (two-sided surface distance over the XOR region: dense samples of each XOR piece's boundary vs the other mesh's
surface); peg + socket region (above the cone end Z 61.08, and the peg/socket) triangle-set identical.
usage: g_diff.py S3A_WORLD CAND_WORLD LABEL [--expect-fail]"""
import sys, hashlib, numpy as np, trimesh, manifold3d as md
a_, c_, lab = sys.argv[1:4]
A = trimesh.load(a_, force="mesh"); C = trimesh.load(c_, force="mesh")
for f in (a_, c_): print("INPUT %s sha256 %s" % (f, hashlib.sha256(open(f, "rb").read()).hexdigest()))
M = lambda m: md.Manifold(md.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
mA, mC = M(A), M(C)
X1, X2 = mC - mA, mA - mC; v1, v2 = X1.volume(), X2.volume()
def tm(x):
    o = x.to_mesh(); return trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
zlo, zhi, depth = 1e9, -1e9, 0.0; where = None
def crop(m, b):
    T = m.vertices[m.faces]; k = ((T >= b[0] - 1.0) & (T <= b[1] + 1.0)).all(2).any(1)
    return m.submesh([np.nonzero(k)[0]], append=True)
def cp(m, p):
    return np.concatenate([trimesh.proximity.closest_point(m, p[i:i + 4000])[1] for i in range(0, len(p), 4000)]) if len(p) else np.zeros(0)
pq = {}
for X, other in ((X1, A), (X2, C)):
    if X.volume() < 1e-9: continue
    T = tm(X); b = T.bounds; zlo = min(zlo, b[0, 2]); zhi = max(zhi, b[1, 2])
    pts = np.vstack([T.vertices, trimesh.sample.sample_surface_even(T, 60000)[0]])
    # depth normal to the surface: each XOR point's distance to the nearer of the two original surfaces is <= half the local gap;
    # the gap itself = distance to the *other* mesh for points on this mesh's surface. Use points of the XOR piece that lie on
    # its own source surface (distance to source surface < 1e-4) and measure to the other mesh.
    src = crop(C if other is A else A, b); oth = crop(other, b)
    ds = cp(src, pts)
    on = pts[ds < 1e-4]
    if len(on):
        do = cp(oth, on); k = int(np.argmax(do))
        if do[k] > depth: depth, where = float(do[k]), on[k]
print("XOR volumes: cand-s3a %.4f mm3, s3a-cand %.4f mm3; XOR z %.3f..%.3f" % (v1, v2, zlo, zhi))
pad_top = 61.08
def tri_set(m, z0):
    T = m.vertices[m.faces]; k = T[:, :, 2].min(1) >= z0
    return set(map(lambda t: t.tobytes(), np.round(np.sort(T[k].reshape(-1, 9), axis=1), 6)))
peg_same = tri_set(A, pad_top) == tri_set(C, pad_top)
conf = (v1 + v2 < 1e-9) or (zlo >= 54.08 - 1e-3 and zhi <= pad_top + 1e-3)
ok = conf and depth <= 0.09 and peg_same
print("%s G-DIFF %s: XOR confined to Z 54.08..%.2f: %s (z %.3f..%.3f); max depth normal to surface %.4f at %s (<= 0.09); peg/socket triangles above Z %.2f identical: %s -> %s" % (
    "CONTROL" if "--expect-fail" in sys.argv else "GATE", lab, pad_top, conf, zlo, zhi, depth, None if where is None else np.round(where, 3).tolist(), pad_top, peg_same, "PASS" if ok else "FAIL"))
if "--expect-fail" in sys.argv: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
