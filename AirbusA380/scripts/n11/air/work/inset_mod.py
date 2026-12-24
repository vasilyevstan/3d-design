"""B5 inset ballast modifier: (fore-body interior offset inward by R) ∩ X 6-100, body frame.
Per horizontal body section (= bed layer; the fore is only yawed on the bed) the union of all colour volumes is offset by -R (round join),
then intersected with the sections within +-R in Z (vertical erosion), extruded as slabs and unioned. The resulting set is a subset of the
3D erosion by a ball of radius R... conservative: a point kept is >= R from the skin horizontally on every section within +-R of its Z.
usage: inset_mod.py SRC_DIR OUT_STL R [STEP]"""
import sys, numpy as np, trimesh, manifold3d as M
src, out, R = sys.argv[1], sys.argv[2], float(sys.argv[3]); ST = float(sys.argv[4]) if len(sys.argv) > 4 else 0.10
def man(p):
    m = trimesh.load(p); m.merge_vertices(digits_vertex=5)
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
VOL = [man(f"{src}/fore-body-{k}.stl") for k in (1, 2, 3)]
body = M.Manifold.batch_boolean(VOL, M.OpType.Add)
NW = M.Manifold.batch_boolean(VOL[1:], M.OpType.Add)     # non-white colour volumes: their boundaries carry walls too -> keep R from them
box = M.Manifold.cube([94.0, 200.0, 200.0]).translate([6.0, -100.0, -50.0])
B = body ^ box if hasattr(body, "__xor__") else body.intersect(box) if hasattr(body, "intersect") else None
B = M.Manifold.batch_boolean([body, M.Manifold.cube([94.0 + 2*R + 2, 200.0, 200.0]).translate([6.0 - R - 1, -100.0, -50.0])], M.OpType.Intersect)
lo, hi = np.array(B.bounding_box()[:3]), np.array(B.bounding_box()[3:])
zs = np.arange(lo[2] + ST/2, hi[2], ST)
E = [M.CrossSection.batch_boolean([B.slice(float(z)).offset(-R, M.JoinType.Round), NW.slice(float(z)).offset(R, M.JoinType.Round)], M.OpType.Subtract) for z in zs]
k = int(round(R/ST)); slabs = []
for i, z in enumerate(zs):
    cs = E[max(0, i-k)]
    for j in range(max(0, i-k)+1, min(len(zs), i+k+1)): cs = M.CrossSection.batch_boolean([cs, E[j]], M.OpType.Intersect)
    if i-k < 0 or i+k >= len(zs) or cs.area() < 1e-6: continue
    slabs.append(cs.extrude(ST).translate([0, 0, float(z - ST/2)]))
mod = M.Manifold.batch_boolean(slabs, M.OpType.Add)
mod = M.Manifold.batch_boolean([mod, M.Manifold.cube([94.0, 200.0, 200.0]).translate([6.0, -100.0, -50.0])], M.OpType.Intersect)
mm = mod.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3]; f = np.asarray(mm.tri_verts)
t = trimesh.Trimesh(v, f); t.export(out)
# verification: distance from modifier surface samples to the union skin (KD over 3M skin samples, spacing ~0.03 -> reported value is an upper bound by <= ~0.03)
from scipy.spatial import cKDTree
bm = B.to_mesh(); sk = trimesh.Trimesh(np.asarray(bm.vert_properties)[:, :3], np.asarray(bm.tri_verts))
skin = np.r_[sk.sample(3000000), trimesh.util.concatenate([trimesh.load(f"{src}/fore-body-{k}.stl") for k in (2, 3)]).sample(1000000)]   # + colour-volume boundaries; smp = np.r_[t.sample(200000), v]
smp = np.r_[t.sample(200000), v]
smp = smp[(smp[:, 0] > 6.05) & (smp[:, 0] < 99.95)]          # the X 6 / X 100 end caps are clip planes, not skin offsets
d = cKDTree(skin).query(smp)[0]
print("INSET-MOD R %.2f step %.2f: volume %.1f mm3, bounds %s..%s, watertight %s, comps %d, faces %d, min distance to skin %.3f (target >= %.2f)" % (
    R, ST, t.volume, np.round(t.bounds[0], 2).tolist(), np.round(t.bounds[1], 2).tolist(), t.is_watertight, len(t.split(only_watertight=False)), len(f), d.min(), R))
