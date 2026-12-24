import numpy as np, trimesh, shapely, sys
from shapely.ops import unary_union
D = np.load("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz")
def mesh(k):
    t = D[k]; m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5); return m
body = [mesh("Fuselage-%d" % k) for k in (1, 2, 3, 4)]
wr = [mesh("Wing-R")]
def sec(ms, z, bb):
    ps = []
    for m in ms:
        s = m.section([0, 0, 1], [0, 0, z])
        if s is None: continue
        p, T = s.to_planar(to_2D=np.eye(4))
        for q in p.polygons_full: ps.append(q)
    U = unary_union(ps).intersection(shapely.box(*bb)) if ps else shapely.Polygon()
    return U
for nm, ms, c in (("STAND", body, (186.0, 0)),):
    r = 12 if nm != "STAND" else 30
    bb = (c[0]-r, c[1]-r, c[0]+r, c[1]+r)
    print("==", nm)
    for z in np.arange(-5, 40, 0.5):
        U = sec(ms, z, bb)
        if U.is_empty: continue
        holes = [h for g in getattr(U, "geoms", [U]) for h in g.interiors]
        hs = [shapely.Polygon(h) for h in holes if shapely.Polygon(h).area > 0.5]
        # also concavity: bbox-region minus U near centre
        print(round(z, 2), "area %.1f" % U.area, [(np.round(h.bounds, 2).tolist(), round(h.area, 2)) for h in hs][:4])
