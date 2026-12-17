"""§25.13a two-object weld split (pivot frame: pedestal axis x = y = 0, bed at z = -2.155, eye -.275..+.275).

E = leg ∩ cyl(Rc, z -2.155-eps .. zt);  L = leg - cyl(Rc - ov, z -2.155-eps .. zt).
zt on a slice-layer boundary (bed .2 + .12 k) - nearest to +.29 inside +.26..+.32, else reported.
Sliver test per course (CAD sections at every course mid-plane): no piece of E or L created by the cut narrower than .30
(opening by .15 removes it) beyond the leg's own thin features. Union check |dV| <= .001.
"""
import numpy as np, manifold3d as m3, shapely as shp
from shapely.geometry import Polygon
import trimesh as tm

BED = -2.155
LAYERS = [.2] + [.2 + .12 * k for k in range(1, 40)]   # bed course tops (0.12 mm High Quality, first layer .2)


def boundary(target=.29, lo=.26, hi=.32):
    b = [z + BED for z in LAYERS]
    near = min(b, key=lambda z: abs(z - target))
    inr = [z for z in b if lo - 1e-9 <= z <= hi + 1e-9]
    return (min(inr, key=lambda z: abs(z - target)) if inr else near), bool(inr), near


def man(v, f):
    x = m3.Manifold(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
    assert x.status() == m3.Error.NoError, x.status(); return x


def mesh(x):
    mm = x.to_mesh(); return np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts)


def cyl(R, z0, z1, n=256, lugs=None):
    c = m3.Manifold.cylinder(z1 - z0, R, R, n).translate((0, 0, z0))
    return c


def split(tri, Rc=.95, ov=.04, zt=None, lugs=None):
    """tri: (n,3,3) pivot-frame triangles. lugs: (count, depth, width) radial lugs on E's outer boundary (inside L only)."""
    t = tm.Trimesh(tri.reshape(-1, 3).astype(float), np.arange(len(tri) * 3).reshape(-1, 3), process=True)
    leg = man(t.vertices, t.faces)
    if zt is None: zt, _, _ = boundary()
    cE = cyl(Rc, BED - .01, zt)
    if lugs:
        n_, dep, wid = lugs
        for i in range(n_):
            a = 360 / n_ * i + 90 / n_
            lug = m3.Manifold.cube((dep + .05, wid, zt - BED + .01)).translate((Rc - .05, -wid / 2, BED - .01)).rotate((0, 0, a))
            cE = cE + lug
    cL = cyl(Rc - ov, BED - .01, zt)
    if lugs:   # L keeps its .04 overlap outside the lugs; inside the lugs L is cut back to the lug - ov
        n_, dep, wid = lugs
        for i in range(n_):
            a = 360 / n_ * i + 90 / n_
            cL = cL + m3.Manifold.cube((dep + .05, wid - 2 * ov, zt - BED + .01)).translate((Rc - .05 - ov, -(wid - 2 * ov) / 2, BED - .01)).rotate((0, 0, a))
    E = leg ^ cE; L = leg - cL
    dv = (E + L).volume() - leg.volume()
    info = dict(Rc=Rc, ov=ov, zt=zt, leg=leg.volume(), E=E.volume(), L=L.volume(), union_dV=dv, E_genus=E.genus(), L_genus=L.genus(),
                E_zmin=E.bounding_box()[2], L_zmin=L.bounding_box()[2], overlap=(E ^ L).volume(),
                E_parts=len(E.decompose()), L_parts=len(L.decompose()), union_parts=len((E + L).decompose()))
    return leg, E, L, info


def section(x, z):
    s = x.slice(z)
    polys = [Polygon(p) for p in s.to_polygons()]
    if not polys: return Polygon()
    u = Polygon()
    for p in sorted(polys, key=lambda p: -abs(p.area)):
        u = u.symmetric_difference(p.buffer(0))
    return u


def slivers(leg, E, L, Rc, ov, zt, w=.30):
    """courses (mid-planes) where a cut-created region of E or L is narrower than w."""
    bad = []
    for top in LAYERS:
        z = top + BED - (.1 if top == .2 else .06)
        if z > zt + .2: break
        lg = section(leg, z)
        thin_leg = lg.difference(lg.buffer(-w / 2, quad_segs=16).buffer(w / 2, quad_segs=16))
        ring = shp.Point(0, 0).buffer(Rc + .02, 256).difference(shp.Point(0, 0).buffer(Rc - ov - .02, 256))
        for name, x in (("E", E), ("L", L)):
            s = section(x, z)
            if s.is_empty: continue
            thin = s.difference(s.buffer(-w / 2, quad_segs=16).buffer(w / 2, quad_segs=16))
            cut = thin.difference(thin_leg.buffer(.01)).intersection(ring)
            # a sliver is a cut-created STRIP (residue filling >= .6 of its min rectangle and >= .30 long) or a whole piece
            # narrower than .30; tapers where the cut circle crosses a straight side (fill .08-.24) are corners, not regions.
            for c in shp.get_parts(cut):
                if c.area < 5e-4: continue
                xy = np.array(shp.minimum_rotated_rectangle(c).exterior.coords); d = sorted(np.hypot(*np.diff(xy, axis=0).T)[:2])
                fill = c.area / max(d[0] * d[1], 1e-12)
                if fill >= .6 and d[1] >= .30: bad.append((round(top, 2), name, "strip", round(c.area, 4), round(d[0], 3), round(d[1], 3)))
            for pc in shp.get_parts(s):
                if pc.area > 1e-4 and pc.buffer(-w / 2).is_empty and not any(pc.symmetric_difference(q).area < 1e-4 for q in shp.get_parts(lg)):
                    bad.append((round(top, 2), name, "piece", round(pc.area, 4)))
    return bad
