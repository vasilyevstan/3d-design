"""B14i f138: key-tongue trim = the 8.5 deg swept envelope of the COMPLETE N-leg (all slabs, white + alloy, body frame), offset by OFF
(CAD, +0.10 production / -0.10 K-trim-short), intersected with the box X 27.6..29.4, |Y| <= 0.45, Z 13.0..14.0.
Swept section at body height z = U_{zl >= z} section(leg, zl) translated by -(zl - z) tan(8.5) in X (the leg withdraws along -AX).
Built as 0.02 slabs; each slab = union of the swept sections at its bottom and top z (conservative for the band), then offset."""
import numpy as np, trimesh, math, manifold3d as M
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
import shapely.affinity as AF
TN = math.tan(math.radians(8.5)); BOX = (27.6, -0.45, 29.4, 0.45); Z0, Z1 = 13.0, 14.0
def _polys(sec):
    if sec is None: return []
    p2, T = sec.to_2D(to_2D=np.eye(4)); out = []
    for pg in p2.polygons_full: out.append(pg)
    return out
def build(stls, off, dzl=0.01, dz=0.02):
    leg = trimesh.util.concatenate([trimesh.load(s) for s in stls]); zt = leg.bounds[1][2]
    clipX = box(BOX[0] - 0.6 - abs(off), BOX[1] - 0.6 - abs(off), BOX[2] + (zt - Z0) * TN + 0.8, BOX[3] + 0.6 + abs(off))
    secs = []
    for zl in np.arange(Z0, zt + 1e-9, dzl):
        ps = [p.intersection(clipX) for p in _polys(leg.section([0, 0, 1], [0, 0, zl])) if p.is_valid or True]
        ps = [p.buffer(0) for p in ps if not p.is_empty]
        if ps: secs.append((zl, unary_union(ps)))
    def swept(z):
        g = [AF.translate(s, -(zl - z) * TN, 0) for zl, s in secs if zl >= z - 1e-9]
        return unary_union(g) if g else Polygon()
    B = box(*BOX); parts = []; info = dict(off=off, slabs=[])
    for za in np.arange(Z0, Z1 - 1e-9, dz):
        zb = za + dz; s = unary_union([swept(za), swept(zb)])
        s = s.buffer(off, join_style=2 if off < 0 else 1, quad_segs=16) if off else s
        c = s.intersection(B)
        if c.is_empty or c.area < 1e-8: continue
        geoms = [c] if isinstance(c, Polygon) else [g for g in getattr(c, "geoms", []) if isinstance(g, Polygon)]
        for g in geoms:
            ex = trimesh.creation.extrude_polygon(g, dz + 0.002); ex.apply_translation([0, 0, za - 0.001])
            parts.append(M.Manifold(M.Mesh(vert_properties=np.asarray(ex.vertices, np.float32), tri_verts=np.asarray(ex.faces, np.uint32))))
        info["slabs"].append([round(za, 3), round(c.bounds[0], 4), round(c.bounds[2], 4), round(c.area, 5)])
    T = M.Manifold.batch_boolean(parts, M.OpType.Add) if parts else M.Manifold()
    info["vol"] = T.volume(); info["bounds"] = [float(v) for v in T.bounding_box()] if parts else None
    info["nose_x_min"] = min(s[1] for s in info["slabs"]) if info["slabs"] else None
    return T, info
if __name__ == "__main__":
    import sys, json
    T, info = build(sys.argv[1].split(","), float(sys.argv[2]))
    print(json.dumps({k: v for k, v in info.items() if k != "slabs"})); print(info["slabs"][::10])
