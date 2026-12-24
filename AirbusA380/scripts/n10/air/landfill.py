"""B14a option 3: self-supporting counterbore fill under the N-socket land (white, close host).
Grown upward slab by slab (DZ) from the final fore stock: F(z+dz) = buffer(F(z) U stock(z), dz*tan(ANG)) n box - keep(z..z+dz),
so every downward face is <= ANG from vertical (45 deg -> 0.12 step per 0.12 layer) and every slab starts on stock (no isolated start).
Box: X XF..XA, |Y| <= YW, Z ZMIN (opening lip + 0.30) .. LAND. Forward end face vertical at XF.
Keep-outs: C07 envelope (r8 N-leg swept along 8.5 deg over the stroke, +0.33) as the counterbore wall at the land;
below Z LAND - 0.60 the envelope is grown by +0.07 in XY (= leg, brace r 0.455 and leg-side doors +0.40 CAD).
Env LANDFILL = "XF,ANG,WALL[,TOPBAND[,RAMP]]" (RAMP=1, f134: 45-deg tapers at the margin and legcut switches, thin-fill opening 0.20) (TOPBAND: the B12b legcut +0.45 is not taken out of the fill within TOPBAND below the land, so the counterbore wall there is the ruled C07 envelope +0.33) (WALL = counterbore wall offset from the leg; 0.33 nominal; controls K2 1.20, K3 0.10, K4 ANG 55)."""
import numpy as np, math, manifold3d as M, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
LAND = 19.875; DZ = 0.04; XA = 29.40; YW = 4.50; ZMIN = 14.90; C0 = 0.33
def sec(m, z):
    ps = m.slice(z).to_polygons(); g = Polygon()
    for c in ps:
        if len(c) > 2: g = g.symmetric_difference(Polygon(c).buffer(0))
    return g
def build(U, ENV, spec, LEGCUT=None):
    v = [float(t) for t in spec.split(",")]; xf, ang, wall = v[:3]
    tb = v[3] if len(v) > 3 else 0.0; ramp = len(v) > 4 and v[4] > 0   # f134: RAMP=1
    RAMP_H = 0.12
    st = math.tan(math.radians(ang)) * DZ
    B = box(xf, -YW, XA, YW)
    _xc = min(xf, float(os.environ["LANDFILL_XF_LOW"].split(",")[0])) if os.environ.get("LANDFILL_XF_LOW") else xf
    crop = M.Manifold.cube([XA - _xc + 2, 2 * YW + 2, LAND - ZMIN + 2]).translate([_xc - 1, -YW - 1, ZMIN - 1])
    Uc = U ^ crop; Ec = ENV ^ crop
    LCc = (LEGCUT ^ crop) if (ramp and LEGCUT is not None and wall >= C0) else None
    zb = LAND - tb
    F = Polygon(); slabs = []; zs = np.arange(ZMIN, LAND - 1e-9, DZ); dlow = wall - C0 + 0.07; dtop = wall - C0
    for z in zs:
        zt = min(z + DZ, LAND)
        S = sec(Uc, z + 0.001)
        e = unary_union([sec(Ec, z + 0.001), sec(Ec, zt - 0.001)])
        if ramp:   # f134: brace/door margin +0.07 tapers to the land wall over RAMP_H (no ledge at LAND-0.60)
            fr = min(1.0, max(0.0, (zt - (LAND - 0.60 - RAMP_H)) / RAMP_H)); d = dlow + (dtop - dlow) * fr
        else:
            d = dtop if z >= LAND - 0.60 else dlow
        wl = [float(t) for t in os.environ.get("LANDFILL_WALL_LOW", "0,0").split(",")]   # f136 (B14d CLR): +wl[0] wall below Z wl[1] (land layer keeps +0.33)
        if zt <= wl[1] + 1e-9: d = d + wl[0]
        wc = os.environ.get("LANDFILL_WALL_LOCAL")   # f136 (B14d CLR fix, local): x0,x1,y0,y1,add - counterbore wall +add inside that XY box, all Z
        if wc:
            keep_loc = unary_union([e.buffer(d + q[4], resolution=16).intersection(box(q[0], q[2], q[1], q[3]))
                                    for q in ([float(t) for t in b_.split(",")] for b_ in wc.split(";"))])   # f136i: several boxes, ';'-separated
        keep = e.buffer(d, resolution=16) if d > 0 else (e.buffer(d, resolution=16) if d < 0 else e)
        if wc: keep = keep.union(keep_loc)
        if LCc is not None and zt <= zb + 1e-9:
            # f134: B12b legcut (+0.45) as a keep-out below the top band, shrunk linearly by up to 0.12 over RAMP_H so the wall
            # steps from +0.45 to the +0.33 envelope at 45 deg instead of a 0.12 ledge at LAND - TOPBAND
            sh = min(1.0, max(0.0, (zt - (zb - RAMP_H)) / RAMP_H)) * 0.12
            lc = unary_union([sec(LCc, z + 0.001), sec(LCc, zt - 0.001)])
            if not lc.is_empty: keep = keep.union(lc.buffer(-sh, resolution=16) if sh > 0 else lc)
        xl = os.environ.get("LANDFILL_XF_LOW")   # f136 (B14d (d) tip): fill box front moved forward below Z xl[1] (< 19.28) so the wedge tip is blunt; above unchanged
        if xl and len(xl.split(",")) > 2:   # f136g/h: front recedes at 45 deg from XF_LOW (at z1 - 0.30) back to XF at z1 (no abrupt clip)
            x_lo, z1 = float(xl.split(",")[0]), float(xl.split(",")[1])
            xz = min(xf, max(x_lo, x_lo + (zt - (z1 - (xf - x_lo)))))
            Bz = box(xz, -YW, XA, YW)
        else:
            Bz = box(float(xl.split(",")[0]), -YW, XA, YW) if (xl and zt <= float(xl.split(",")[1]) + 1e-9) else B
        G = unary_union([F, S]).buffer(st, resolution=16).intersection(Bz).difference(keep)
        F = G.difference(S).buffer(0)
        if ramp:   # f134: drop fill that is thin together with the stock (< 0.40 wide): the slicer drops it and re-starts it over air
            ro = float(__import__("os").environ.get("LANDFILL_OPEN", "0.20"))   # f135: tip radius (opening) of fill + stock
            oz = [float(t) for t in os.environ.get("LANDFILL_OPEN_Z", "-1e9,1e9").split(",")]   # f136 (B14d): larger opening only in Z band (< 19.28)
            if not (oz[0] <= zt <= oz[1]): ro = 0.20
            F = F.intersection(unary_union([F, S]).buffer(-ro, resolution=16).buffer(ro, resolution=16)).buffer(0)
        Fs = F.buffer(-0.005).buffer(0.005)   # drop slivers
        top = zt + (0.002 if zt >= LAND - 1e-9 else 0.0005)
        for poly in getattr(Fs, "geoms", [Fs]):
            if poly.is_empty or poly.area < 1e-4: continue
            rings = [np.asarray(poly.exterior.coords)[:-1].tolist()] + [np.asarray(r.coords)[:-1].tolist() for r in poly.interiors]
            slabs.append((z, M.Manifold.extrude(M.CrossSection(rings, M.FillRule.EvenOdd), top - z + 0.0005).translate([0, 0, z - 0.0005])))
    if os.environ.get("LANDFILL_XF_LOW") and os.environ.get("LANDFILL_ABOVE_ORIG"):   # f136i (B14d): fill at z >= z1 is exactly the f134 fill (XF_LOW only adds below z1)
        z1 = float(os.environ["LANDFILL_XF_LOW"].split(",")[1]); _save = {k: os.environ.pop(k) for k in ("LANDFILL_XF_LOW", "LANDFILL_ABOVE_ORIG")}
        try:
            _orig = build.__wrapped_slabs__(U, ENV, spec, LEGCUT)
        finally:
            os.environ.update(_save)
        slabs = [t for t in slabs if t[0] < z1 - 1e-9] + [t for t in _orig if t[0] >= z1 - 1e-9]
    if getattr(build, "_want_slabs", False): return slabs
    slabs = [t[1] for t in slabs]
    FILL = M.Manifold.batch_boolean(slabs, M.OpType.Add) if slabs else M.Manifold()
    if wall >= C0: FILL = FILL - ENV
    info = dict(spec=spec, xf=xf, ang=ang, wall=wall, zmin=ZMIN, dz=DZ, step=st, vol=FILL.volume(), bounds=list(FILL.bounding_box()),
                land_section_area=sec(FILL, LAND - 0.01).area)
    return FILL, info


def _slabs(U, ENV, spec, LEGCUT=None):
    build._want_slabs = True
    try:
        return build(U, ENV, spec, LEGCUT)
    finally:
        build._want_slabs = False


build.__wrapped_slabs__ = _slabs
