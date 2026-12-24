"""B11 fallback: flush closure slab for the fore body nose-bay aft of the NLG strut slot. Skin = quadratic fit of the natural belly
aft of the opening (b11 raster, X 29.25-30.6), slab bottom on the skin, 0.80 thick. Footprint X [xf(y), 29.30], |Y| <= 4.50 (overlaps the
opening edges into the skin); xf = strut aft face envelope + 0.30 (perpendicular) for |Y| > 1.955, r6 leg-door envelope + 0.33 inside."""
import numpy as np, math, trimesh, manifold3d as M, json
T8 = math.tan(math.radians(8.5)); C8 = math.cos(math.radians(8.5)); RS = 1.075
ax = lambda z: 27.196 - T8 * (19.875 - z)
B = np.load("a2/b11/belly-open.npz"); xs, ys, Z = B["xs"], B["ys"], B["Z"]; fit = (xs >= 29.25) & (xs <= 30.6)
coef = {j: np.polyfit(xs[fit], Z[fit, j], 2) for j in range(len(ys))}
def skin(x, y): return np.polyval(coef[int(np.argmin(abs(ys - y)))], x)
TH = 0.80; X1 = 29.30; W = 4.50
ztop0 = skin(27.6, 0.0) + TH
XF = ax(ztop0) + (RS + 0.30) / C8; XN = ax(ztop0) + (2.2 + 0.33) / C8; YN = 1.625 + 0.33
def slab(x0, x1, y0, y1, n=40, sink=0.0):
    gx = np.linspace(x0, x1, n); gy = np.linspace(y0, y1, max(3, int((y1-y0)/0.1)))
    GX, GY = np.meshgrid(gx, gy, indexing="ij"); zb = np.vectorize(skin)(GX, GY) - sink
    nx, ny = GX.shape; vb = np.c_[GX.ravel(), GY.ravel(), zb.ravel()]; vt = vb + [0, 0, TH + sink]
    V = np.r_[vb, vt]; idx = lambda i, j, t: t*nx*ny + i*ny + j; F = []
    for i in range(nx-1):
        for j in range(ny-1):
            a, b, c, d = idx(i, j, 0), idx(i+1, j, 0), idx(i+1, j+1, 0), idx(i, j+1, 0); F += [[a, c, b], [a, d, c]]
            a, b, c, d = idx(i, j, 1), idx(i+1, j, 1), idx(i+1, j+1, 1), idx(i, j+1, 1); F += [[a, b, c], [a, c, d]]
    ring = [(i, 0) for i in range(nx)] + [(nx-1, j) for j in range(1, ny)] + [(i, ny-1) for i in range(nx-2, -1, -1)] + [(0, j) for j in range(ny-2, 0, -1)]
    for k in range(len(ring)):
        p, q = ring[k], ring[(k+1) % len(ring)]; a, b = idx(*p, 0), idx(*q, 0); c, d = idx(*q, 1), idx(*p, 1); F += [[a, b, c], [a, c, d]]
    m = trimesh.Trimesh(V, F, process=True); m.fix_normals()
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def slab_manifold():
    S = slab(XF, X1, -W, -YN) + slab(XF, X1, YN, W) + slab(XN - 0.02, X1, -YN - 0.02, YN + 0.02)
    return S, dict(XF=XF, XN=XN, YN=YN, X1=X1, W=W, TH=TH, ztop_y0=ztop0, strut_aft_face_at_top=ax(ztop0) + RS / C8, vol=S.volume())
