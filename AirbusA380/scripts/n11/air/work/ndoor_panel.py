"""B11 option (b): P3 N-doors + hidden side rails + flush aft panel, body frame. Strut 8.5 deg, X 27.196 at land Z 19.875, r 1.075;
gear r6 leg-side doors |Y| 0.975-1.625, a 0-2.2 aft of the axis (perpendicular). Panel fore edge = envelope + 0.30 (perpendicular)."""
import numpy as np, trimesh, manifold3d as M, json, sys, math
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10"
out = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else "notch"
T8 = math.tan(math.radians(8.5)); C8 = math.cos(math.radians(8.5)); RS = 1.075; LAND = 19.875; XL = 27.196
ax = lambda z: XL - T8 * (LAND - z)
B = np.load("a2/b11/belly-c120.npz"); xs, ys, Z = B["xs"], B["ys"], B["Z"]
fit = (xs >= 29.25) & (xs <= 30.6)
coef = {j: np.polyfit(xs[fit], Z[fit, j], 2) for j in range(len(ys))}
def skin(x, y):
    j = np.argmin(abs(ys - y)); return np.polyval(coef[j], x)
X1 = 29.08; W = 4.44 - 0.10; TH = 0.80   # deep opening edge 4.44 (G-NDOOR raster)
ztop0 = skin(27.6, 0.0) + TH
XF = ax(ztop0) + (RS + 0.30) / C8
XN = ax(ztop0) + (2.2 + 0.33) / C8; YN = 1.625 + 0.33
if mode == "plain": XN, YN = XF, 0.0
def xf(y): return XN if abs(y) <= YN else XF
# heightfield slab over the footprint
gx = np.linspace(XF, X1, 60); gy = np.unique(np.r_[np.linspace(-W, W, 89), [-YN, YN, -YN-1e-3, YN+1e-3]])
gy = gy[(gy >= -W) & (gy <= W)]
def slab(x0, x1, y0, y1, n=40):
    gx = np.linspace(x0, x1, n); gy = np.linspace(y0, y1, max(3, int((y1-y0)/0.1)))
    GX, GY = np.meshgrid(gx, gy, indexing="ij"); zb = np.vectorize(skin)(GX, GY)
    nx, ny = GX.shape; vb = np.c_[GX.ravel(), GY.ravel(), zb.ravel()]; vt = vb + [0, 0, TH]
    V = np.r_[vb, vt]; idx = lambda i, j, t: t*nx*ny + i*ny + j; F = []
    for i in range(nx-1):
        for j in range(ny-1):
            a, b, c, d = idx(i, j, 0), idx(i+1, j, 0), idx(i+1, j+1, 0), idx(i, j+1, 0)
            F += [[a, c, b], [a, d, c]]
            a, b, c, d = idx(i, j, 1), idx(i+1, j, 1), idx(i+1, j+1, 1), idx(i, j+1, 1)
            F += [[a, b, c], [a, c, d]]
    ring = [(i, 0) for i in range(nx)] + [(nx-1, j) for j in range(1, ny)] + [(i, ny-1) for i in range(nx-2, -1, -1)] + [(0, j) for j in range(ny-2, 0, -1)]
    for k in range(len(ring)):
        p, q = ring[k], ring[(k+1) % len(ring)]
        a, b = idx(*p, 0), idx(*q, 0); c, d = idx(*q, 1), idx(*p, 1); F += [[a, b, c], [a, c, d]]
    m = trimesh.Trimesh(V, F, process=True); m.fix_normals()
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
P = slab(XF, X1, -W, -YN) + slab(XF, X1, YN, W) + slab(XN, X1, -YN, YN) if YN > 0 else slab(XF, X1, -W, W)
rails = M.Manifold()
for s in (-1, 1):
    y0 = 3.44 if s > 0 else -3.80
    rails += M.Manifold.cube([XF + 0.40 - 26.2, 0.36, 1.30]).translate([26.2, y0, 13.0])
D = np.load(R + "/air-prep/work/n9x125.npz", allow_pickle=True)["N-doors"]
dm = trimesh.Trimesh(D.reshape(-1, 3), np.arange(len(D)*3).reshape(-1, 3)); dm.merge_vertices(digits_vertex=5)
dm.update_faces(dm.nondegenerate_faces()); dm.remove_unreferenced_vertices()
big = max(dm.split(only_watertight=False), key=lambda m: abs(m.volume))
Dm = M.Manifold(M.Mesh(vert_properties=np.asarray(big.vertices, np.float32), tri_verts=np.asarray(big.faces, np.uint32)))
assert Dm.status() == M.Error.NoError, Dm.status()
U = Dm + rails + P
mm = U.to_mesh(); V = np.asarray(mm.vert_properties)[:, :3].astype(float); F = np.asarray(mm.tri_verts)
nb = len(U.decompose())
info = dict(mode=mode, XF=XF, XN=XN, YN=YN, X1=X1, W=W, TH=TH, ztop_y0=ztop0, strut_aft_face_at_top=ax(ztop0)+RS/C8,
            bodies=nb, vol_old=Dm.volume(), vol_new=U.volume(), panel_vol=P.volume(), rails_vol=(rails).volume())
np.savez(out + ".npz", tri=V[F]); json.dump(info, open(out + ".json", "w"), indent=1); print(json.dumps(info))
assert nb == 1, nb
