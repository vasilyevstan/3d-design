"""B14a option 3: self-supporting counterbore fill under the N-socket land (white, close host).
Grown upward slab by slab (DZ) from the final fore stock: F(z+dz) = buffer(F(z) U stock(z), dz*tan(ANG)) n box - keep(z..z+dz),
so every downward face is <= ANG from vertical (45 deg -> 0.12 step per 0.12 layer) and every slab starts on stock (no isolated start).
Box: X XF..XA, |Y| <= YW, Z ZMIN (opening lip + 0.30) .. LAND. Forward end face vertical at XF.
Keep-outs: C07 envelope (r8 N-leg swept along 8.5 deg over the stroke, +0.33) as the counterbore wall at the land;
below Z LAND - 0.60 the envelope is grown by +0.07 in XY (= leg, brace r 0.455 and leg-side doors +0.40 CAD).
Env LANDFILL = "XF,ANG,WALL[,TOPBAND]" (TOPBAND: the B12b legcut +0.45 is not taken out of the fill within TOPBAND below the land, so the counterbore wall there is the ruled C07 envelope +0.33) (WALL = counterbore wall offset from the leg; 0.33 nominal; controls K2 1.20, K3 0.10, K4 ANG 55)."""
import numpy as np, math, manifold3d as M, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
LAND = 19.875; DZ = 0.04; XA = 29.40; YW = 4.50; ZMIN = 14.90; C0 = 0.33
def sec(m, z):
    ps = m.slice(z).to_polygons(); g = Polygon()
    for c in ps:
        if len(c) > 2: g = g.symmetric_difference(Polygon(c).buffer(0))
    return g
def build(U, ENV, spec):
    v = [float(t) for t in spec.split(",")]; xf, ang, wall = v[:3]
    st = math.tan(math.radians(ang)) * DZ
    B = box(xf, -YW, XA, YW)
    crop = M.Manifold.cube([XA - xf + 2, 2 * YW + 2, LAND - ZMIN + 2]).translate([xf - 1, -YW - 1, ZMIN - 1])
    Uc = U ^ crop; Ec = ENV ^ crop
    F = Polygon(); slabs = []; zs = np.arange(ZMIN, LAND - 1e-9, DZ); dlow = wall - C0 + 0.07; dtop = wall - C0
    for z in zs:
        zt = min(z + DZ, LAND)
        S = sec(Uc, z + 0.001)
        e = unary_union([sec(Ec, z + 0.001), sec(Ec, zt - 0.001)])
        d = dtop if z >= LAND - 0.60 else dlow
        keep = e.buffer(d, resolution=16) if d > 0 else (e.buffer(d, resolution=16) if d < 0 else e)
        G = unary_union([F, S]).buffer(st, resolution=16).intersection(B).difference(keep)
        F = G.difference(S).buffer(0)
        Fs = F.buffer(-0.005).buffer(0.005)   # drop slivers
        top = zt + (0.002 if zt >= LAND - 1e-9 else 0.0005)
        for poly in getattr(Fs, "geoms", [Fs]):
            if poly.is_empty or poly.area < 1e-4: continue
            rings = [np.asarray(poly.exterior.coords)[:-1].tolist()] + [np.asarray(r.coords)[:-1].tolist() for r in poly.interiors]
            slabs.append(M.Manifold.extrude(M.CrossSection(rings, M.FillRule.EvenOdd), top - z + 0.0005).translate([0, 0, z - 0.0005]))
    FILL = M.Manifold.batch_boolean(slabs, M.OpType.Add) if slabs else M.Manifold()
    if wall >= C0: FILL = FILL - ENV
    info = dict(spec=spec, xf=xf, ang=ang, wall=wall, zmin=ZMIN, dz=DZ, step=st, vol=FILL.volume(), bounds=list(FILL.bounding_box()),
                land_section_area=sec(FILL, LAND - 0.01).area)
    return FILL, info
