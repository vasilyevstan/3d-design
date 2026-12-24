"""B8 §1: NLG socket axis +DX (25.431 -> 27.490) and nose-bay aft wall to X WALL. Applied after the B6 chamfer, body frame.
socket: the actual post-chamfer void (window above the land Z 19.875 minus all volumes) is filled into the host (white) and re-cut
translated by +DX: section, depth, chamfer, drift and land unchanged.  bay: the bay's own YZ air section at X XS (forward of the
door lug at X 26.0-26.5) restricted to Z <= 19.875, extruded from XS to WALL and removed from every volume (the belly opening's aft
edge moves with it)."""
import numpy as np, trimesh, manifold3d as M, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
LAND = 19.875
def to_man(t):
    m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5)
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def tri_of(man):
    mm = man.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(np.float64); return v[np.asarray(mm.tri_verts)]
def apply(vols, dx=2.059, wall=29.20, xs=25.6, x0=26.55):
    mans = {k: to_man(t) for k, t in vols.items() if len(t)}
    for k, m in mans.items(): assert m.status() == M.Error.NoError, k
    U = M.Manifold.batch_boolean(list(mans.values()), M.OpType.Add); info = {}
    W = M.Manifold.cube([2.9, 3.5, 4.875]).translate([23.9, -1.75, 19.9])        # X 23.9-26.8, |Y| 1.75, Z 19.9 (fully enclosed) - 24.775
    v1 = W - U
    foot = v1.slice(19.95)                                                          # socket section just above 19.9, extended down through the land
    void = v1 + M.Manifold.extrude(foot, 0.04).translate([0, 0, LAND - 0.01])
    vv = void.volume(); bb = void.bounding_box()
    assert 24 < vv < 32 and bb[5] < 24.6 and bb[0] > 24.1 and bb[3] < 26.7 and abs(bb[1]) < 1.55, ("socket void", vv, bb)
    info["old_void_mm3"] = vv; info["old_void_bounds"] = list(bb)
    # bay YZ air section at X = xs (Z 10..LAND, |Y| <= 6)
    cs = U.rotate([0, -90, 0]).slice(xs).to_polygons()     # rotate([0,-90,0]): (x,y,z) -> (-z, y, x); slice at new z = xs
    def back(c): c = np.asarray(c); return np.c_[c[:, 1], -c[:, 0]]   # -> (y, z)
    rings = [Polygon(back(c)) for c in cs if len(c) > 2]
    solid = Polygon()
    # even-odd -> shapely via symmetric difference
    for r in rings: solid = solid.symmetric_difference(r.buffer(0))
    air = box(-6, 10.0, 6, LAND).difference(solid)
    air = max(getattr(air, "geoms", [air]), key=lambda g: g.intersection(box(-.5, 15, .5, 19)).area)   # the bay component
    if os.environ.get("NLG_BAYCLIP", "1") == "1":   # B11: B8 extruded the outside air under the belly too (0.34 recess, |Y| 4.45-6); clip to the opening
        from shapely.geometry import LineString
        segs = LineString([(0, 14.0), (6, 14.0)]).intersection(solid)
        w = min(g.bounds[0] for g in getattr(segs, "geoms", [segs]) if not g.is_empty); w = min(w, float(os.environ.get("NLG_BAYCLIP_W", "4.44")))   # deep-opening edge at the belly
        air = air.intersection(box(-w, 10.0, w, LAND)); info["bay_clip_halfwidth"] = w
        air = max(getattr(air, "geoms", [air]), key=lambda g: g.intersection(box(-.5, 15, .5, 19)).area)
    info["bay_section_at_x"] = xs; info["bay_section_area"] = air.area; info["bay_section_bounds_yz"] = list(air.bounds)
    from shapely.geometry.polygon import orient
    ring = np.asarray(orient(air.simplify(0.002), 1.0).exterior.coords)[:-1]
    ex = M.Manifold.extrude(M.CrossSection([ring.tolist()]), wall-x0)
    mm = ex.to_mesh(); V = np.asarray(mm.vert_properties)[:, :3]; V = np.c_[V[:, 2]+x0, V[:, 0], V[:, 1]]   # (y,z,w) -> (x,y,z), cyclic: keeps orientation
    cut = M.Manifold(M.Mesh(vert_properties=V.astype(np.float32), tri_verts=np.asarray(mm.tri_verts).astype(np.uint32)))
    assert cut.status() == M.Error.NoError and cut.volume() > 0, (ex.volume(), cut.status(), air.area)
    info["bay_cut_bounds"] = list(cut.bounding_box())
    # host of the socket: the volume touching the void's walls
    host = max(mans, key=lambda k: (mans[k] ^ M.Manifold.cube([3.5, 4.2, 5.2]).translate([23.6, -2.1, LAND])).volume())
    newvoid = void.translate([dx, 0, 0])
    CLOSE = None; close_host = None
    LEGCUT = None
    if os.environ.get("NLG_LEGCUT"):   # B12: clear the r6 straight NLG + 0.30 below the land (remnant lug/strip from the old bay)
        import legcut
        LEGCUT = legcut.cutter(os.environ["NLG_LEGCUT"].split(","), float(os.environ.get("NLG_LEGCUT_Z0", "10.0")))
        info["legcut"] = dict(paths=os.environ["NLG_LEGCUT"], vol=LEGCUT.volume(), bounds=list(LEGCUT.bounding_box()))
    if os.environ.get("NLG_CLOSE"):   # B11 fallback: close the belly skin aft of the strut + leg-door slot (0.80 thick, flush), B8 cavity kept above
        import ndoor_close
        CLOSE, cinfo = ndoor_close.slab_manifold()
        info["close"] = cinfo
        close_host = min(mans, key=lambda k: (mans[k] ^ M.Manifold.cube([0.6, 1.0, 0.6]).translate([29.5, -0.5, 11.9])).volume() * -1)
        info["close_host"] = str(close_host)
    FILL = ENV = None
    if os.environ.get("NBAY_FILL"):   # B13 C07: fill the hidden cavity above the closure (white, close host) minus the swept N-leg envelope +0.33
        import nbay_fill
        FILL, ENV, finfo = nbay_fill.build(os.environ["NBAY_FILL"].split(","))
        info["nbay_fill"] = finfo; globals()["LAST_ENV"] = ENV; globals()["LAST_FILL"] = FILL
    out = {}
    for k, m in mans.items():
        v0 = m.volume()
        if k == host: m = (m + (void ^ M.Manifold.cube([10, 10, 10]).translate([20, -5, LAND]))) - newvoid
        else: m = m - newvoid
        m = m - cut; assert m.status() == M.Error.NoError, k
        if CLOSE is not None and k == close_host: m = m + CLOSE; assert m.status() == M.Error.NoError, k
        if FILL is not None and k == close_host: m = m + FILL; assert m.status() == M.Error.NoError, k
        if ENV is not None: m = m - (ENV ^ M.Manifold.cube([40, 20, 30]).translate([10, -10, LAND - 30])); assert m.status() == M.Error.NoError, k   # b15 fix: sweep cut only below the land (Z <= 19.875); land, tenon and socket unchanged
        if LEGCUT is not None: m = m - LEGCUT; assert m.status() == M.Error.NoError, k
        out[k] = tri_of(m); info["vol_%s_delta" % k] = m.volume()-v0
    if os.environ.get("LANDFILL") and ENV is not None:   # B14a option 3: 45 deg self-supporting counterbore fill under the land
        import landfill
        U2 = M.Manifold.batch_boolean([to_man(t) for t in out.values()], M.OpType.Add)
        LF, linfo = landfill.build(U2, ENV, os.environ["LANDFILL"])
        tb = float(os.environ["LANDFILL"].split(",")[3]) if len(os.environ["LANDFILL"].split(",")) > 3 else 0.0
        if LEGCUT is not None and linfo['wall'] >= landfill.C0: LF = LF - (LEGCUT ^ M.Manifold.cube([40, 20, 30]).translate([10, -10, LAND - tb - 30]))
        linfo['legcut_topband'] = tb
        linfo['vol_final'] = LF.volume(); info["landfill"] = linfo; globals()["LAST_LANDFILL"] = LF
        m = to_man(out[close_host]) + LF; assert m.status() == M.Error.NoError; out[close_host] = tri_of(m)
    info.update(host=str(host), dx=dx, wall=wall, new_void_bounds=list(newvoid.bounding_box()))
    vols = dict(vols); vols.update(out)
    return vols, info, newvoid
