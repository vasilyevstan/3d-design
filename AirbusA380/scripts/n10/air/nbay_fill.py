"""B13 C07: design out the trapped NLG-bay support.
ENV  = N-leg clearance envelope: the N-leg (white + alloy; r7/d + ideal + r8 when given - union, frozen outer surface) swept DOWN along
       the 8.5 deg socket axis over the full insertion stroke (0..S), offset +0.33 (per 0.05 Z slab: union of the swept sections within
       +-0.33 in Z, XY buffer 0.33), Z from the closure top to ZTOP.
FILL = solid white X 27.578 -> 29.22, |Y| <= 4.50, from the closure top (skin + 0.80 - 0.02) to the bay roof 19.635 (+0.02 into it), minus ENV.
Cut  = ENV is removed from every airframe volume above the closure top (the remaining void is exactly the leg's own insertion path)."""
import numpy as np, math, trimesh, manifold3d as M, os, sys
from shapely.ops import unary_union
from shapely.geometry import Polygon
sys.path.insert(0, os.path.dirname(__file__))
import ndoor_close as NC
T8 = math.radians(8.5); AX = np.array([math.sin(T8), 0.0, math.cos(T8)])   # socket axis, up (X grows with Z)
C = 0.33; DZ = 0.05; ROOF = 19.635; X0 = 27.578; X1 = 29.22; W = 4.50
LEGTOP = 24.125; LAND = 19.875
STROKE = float(os.environ.get("NBAY_STROKE", "%.3f" % ((LEGTOP - LAND) / math.cos(T8) + 0.10)))   # full tenon stroke + 0.10
def envelope(paths, z0, z1):
    L = trimesh.util.concatenate([trimesh.load(p) for p in paths]); cache = {}
    def sec(z):
        k = round(z, 2)
        if k not in cache:
            s = L.section([0, 0, 1], [0, 0, k]); polys = []
            if s is not None:
                for e in s.discrete:
                    if len(e) > 3: polys.append(Polygon(np.asarray(e)[:, :2]).buffer(0))
            cache[k] = unary_union(polys) if polys else None
        return cache[k]
    from shapely import affinity
    def swept(z):   # region at height z occupied by the leg at some t in [0, STROKE]: leg point p, moved to p - t AX, lands at z => p_z = z + t cos
        g = []
        for t in np.arange(0.0, STROKE + 1e-9, 0.05):
            s = sec(z + t * AX[2])
            if s is not None and not s.is_empty: g.append(affinity.translate(s, xoff=-t * AX[0]))
        return unary_union(g) if g else None
    sw = {}
    slabs = []
    for z in np.arange(z0, z1, DZ):
        zt = min(z + DZ, z1)
        g = []
        for zz in np.arange(z - C, zt + C + 1e-9, 0.05):
            k = round(zz, 2)
            if k not in sw: sw[k] = swept(k)
            if sw[k] is not None and not sw[k].is_empty: g.append(sw[k])
        if not g: continue
        u = unary_union(g).buffer(C, resolution=16)
        for poly in getattr(u, "geoms", [u]):
            rings = [np.asarray(poly.exterior.coords)[:-1].tolist()] + [np.asarray(r.coords)[:-1].tolist() for r in poly.interiors]
            slabs.append(M.Manifold.extrude(M.CrossSection(rings, M.FillRule.EvenOdd), zt - z + 0.002).translate([0, 0, z]))
    return M.Manifold.batch_boolean(slabs, M.OpType.Add)
def fill_solid():
    nx, ny = 30, 91; gx = np.linspace(X0, X1, nx); gy = np.linspace(-W, W, ny)
    GX, GY = np.meshgrid(gx, gy, indexing="ij"); zb = np.vectorize(NC.skin)(GX, GY) + NC.TH - 0.02
    V = np.r_[np.c_[GX.ravel(), GY.ravel(), zb.ravel()], np.c_[GX.ravel(), GY.ravel(), np.full(GX.size, ROOF + 0.02)]]
    idx = lambda i, j, t: t*nx*ny + i*ny + j; F = []
    for i in range(nx-1):
        for j in range(ny-1):
            a, b, c, d = idx(i, j, 0), idx(i+1, j, 0), idx(i+1, j+1, 0), idx(i, j+1, 0); F += [[a, c, b], [a, d, c]]
            a, b, c, d = idx(i, j, 1), idx(i+1, j, 1), idx(i+1, j+1, 1), idx(i, j+1, 1); F += [[a, b, c], [a, c, d]]
    ring = [(i, 0) for i in range(nx)] + [(nx-1, j) for j in range(1, ny)] + [(i, ny-1) for i in range(nx-2, -1, -1)] + [(0, j) for j in range(ny-2, 0, -1)]
    for k in range(len(ring)):
        p, q = ring[k], ring[(k+1) % len(ring)]; a, b = idx(*p, 0), idx(*q, 0); c, d = idx(*q, 1), idx(*p, 1); F += [[a, b, c], [a, c, d]]
    m = trimesh.Trimesh(V, F, process=True); m.fix_normals()
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def build(paths):
    ztop = float(NC.ztop0)   # closure top at Y 0 (13.13); the fill bottom follows skin + 0.80
    zc = float(np.vectorize(NC.skin)(np.array([X0, X1]), np.array([0.0, 0.0])).min() + NC.TH)
    ENV = envelope(paths, zc - 0.02, LAND + 0.40)
    FILL = fill_solid() - ENV
    info = dict(env_paths=paths, stroke=STROKE, C=C, env_vol=ENV.volume(), env_bounds=list(ENV.bounding_box()), fill_vol=FILL.volume(),
                fill_box_vol=fill_solid().volume(), closure_top_y0=ztop, env_z0=zc - 0.02)
    return FILL, ENV, info
