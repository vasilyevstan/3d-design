"""B12: clearance cutter for the r6 straight NLG below the land: every airframe point within 0.30 of the leg (white + alloy, fixed pose,
body frame) at Z <= 19.875 is removed (layered offset: per 0.05 slab, union of the leg sections within +-0.30 in Z, buffered 0.30)."""
import numpy as np, trimesh, manifold3d as M, os
from shapely.ops import unary_union
from shapely.geometry import Polygon
LAND = 19.875; C = float(os.environ.get("NLG_LEGCUT_C", "0.30")); DZ = 0.05
def cutter(paths, z0=10.0):
    L = trimesh.util.concatenate([trimesh.load(p) for p in paths])
    cache = {}
    def sec(z):
        k = round(z, 3)
        if k not in cache:
            s = L.section([0, 0, 1], [0, 0, z]); polys = []
            if s is not None:
                for e in s.discrete:
                    if len(e) > 3: polys.append(Polygon(np.asarray(e)[:, :2]).buffer(0))
            cache[k] = unary_union(polys) if polys else None
        return cache[k]
    slabs = []
    for z in np.arange(z0, LAND, DZ):
        zt = min(z + DZ, LAND)
        g = [sec(zz) for zz in np.arange(z - C, zt + C + 1e-9, 0.05) if zz <= LAND + C]
        g = [x for x in g if x is not None and not x.is_empty]
        if not g: continue
        u = unary_union(g).buffer(C, resolution=16)
        for poly in getattr(u, "geoms", [u]):
            rings = [np.asarray(poly.exterior.coords)[:-1].tolist()] + [np.asarray(r.coords)[:-1].tolist() for r in poly.interiors]
            cs = M.CrossSection(rings, M.FillRule.EvenOdd)
            slabs.append(M.Manifold.extrude(cs, zt - z + (0.002 if zt < LAND else 0.0)).translate([0, 0, z]))
    return M.Manifold.batch_boolean(slabs, M.OpType.Add)
