"""B14b K5 control leg: r8 N-leg white with the flange -Y fwd corner cut by a flat parallel to the key chamfer at m (default 0.90),
over the flange Z 19.0..19.95. Validation: the same maker at m 0.45 must reproduce the gear builder's r9/b m045 (removed area at Z 19.85)."""
import sys, numpy as np, trimesh, manifold3d as M, shapely, hashlib
from shapely.geometry import Polygon
src, out, m = sys.argv[1], sys.argv[2], float(sys.argv[3])
t = trimesh.load(src); t.merge_vertices()
L = M.Manifold(M.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
print("leg manifold status", L.status(), "vol", L.volume())
a = np.array([26.31, -0.30]); n = np.array([-1.0, -1.0]) / np.sqrt(2)      # outward normal of the key chamfer line, towards the corner
c0 = a + m * n; tdir = np.array([1.0, -1.0]) / np.sqrt(2)
P = [c0 - 6 * tdir, c0 + 6 * tdir, c0 + 6 * tdir + 6 * n, c0 - 6 * tdir + 6 * n]
P = np.array(P); cz = (P[1,0]-P[0,0])*(P[2,1]-P[0,1])-(P[1,1]-P[0,1])*(P[2,0]-P[0,0])
cut = M.Manifold.extrude(M.CrossSection([P[::-1] if cz < 0 else P]), 0.95).translate([0, 0, 19.0])
cut = cut ^ M.Manifold.cube([3.0, 3.0, 0.95]).translate([25.5, -2.5, 19.0])      # only the -Y forward flange corner
R = L - cut
mm = R.to_mesh(); o = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts); o.export(out)
def S(mesh, z): s = mesh.section([0, 0, 1], [0, 0, z]); return shapely.union_all([Polygon(p) for p in s.discrete])
print("m %.2f removed at Z 19.85: %.4f mm2; sha %s" % (m, S(trimesh.load(src), 19.85).difference(S(o, 19.85)).area, hashlib.sha256(open(out, 'rb').read()).hexdigest()[:8]))
