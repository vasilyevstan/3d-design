"""B6 D1: socket key chamfer leg L (N9 x1.25 = 0.573 -> 0.88) on the 5 gear sockets. Material is ADDED in the keyed corner:
prism with section {x' >= -0.3, y' >= -0.3, x'+y' <= L} (local corner frame, x'/y' along the socket walls into the socket), swept along
the socket axis from 1.0 below the first mouth level to roof+0.3, clipped by the local convex hull of the host body (skin), unioned into
the colour volume that holds the existing chamfer. Body frame (N10 1:200)."""
import json, numpy as np, trimesh, manifold3d as M
from shapely.geometry import Polygon
S = json.load(open(__import__("os").environ.get("CHAMFER_SOCK", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air/sockets/v1/sockets.json")))["sockets"]   # v1 datums (pre-chamfer, pre-B8 N move); chamfer is applied before nlg_move
def corner(k):
    s = S[k]; P = np.array(s["profile_xy"]); x0, y0, x1, y1 = s["profile_bounds"]; c = np.array([(x0+x1)/2, (y0+y1)/2])
    best = None
    for a, b in zip(P[:-1], P[1:]):
        d = b-a
        if abs(abs(d[0])-abs(d[1])) < .05*max(np.linalg.norm(d), 1e-9) and np.linalg.norm(d) > .05:   # 45 deg chamfer edge piece
            m = (a+b)/2; cs = np.array([[x, y] for x in (x0, x1) for y in (y0, y1)]); cc = cs[np.argmin(np.linalg.norm(cs-m, axis=1))]
            best = cc if best is None else best
    ex = np.array([np.sign(c[0]-best[0]), 0.]); ey = np.array([0., np.sign(c[1]-best[1])])
    # existing leg from the profile: min over profile points of (x'+y')
    loc = np.c_[(P-best)@ex, (P-best)@ey]; leg0 = float(loc.sum(1).min())
    return best, ex, ey, leg0
DRIFT = {}   # k -> (corner_z0, d(xy)/dz) measured from the host hole (set by measure_drift)
def measure_drift(k, mesh):
    """Fit the keyed-corner position of the actual socket hole vs body z (host section interiors), fully walled range."""
    s = S[k]; cn, ex, ey, _ = corner(k); zs = np.linspace(s["fully_enclosed_from_z"]+.15, s["roof_z"]-.15, 7); rows = []
    for z in zs:
        sec = mesh.section([0, 0, 1], [0, 0, z]); best = None
        for p in sec.to_planar(to_2D=np.eye(4))[0].polygons_full:
            for h in p.interiors:
                H = Polygon(h)
                if abs(H.area-s["profile_area"]) < .3 and np.hypot(*(np.array(H.centroid.coords[0])-np.array(s["axis_point_at_enclosed_z"][:2]))) < 1.0: best = H.bounds
        assert best is not None, (k, z)
        rows.append([best[0] if ex[0] > 0 else best[2], best[1] if ey[1] > 0 else best[3]])
    rows = np.array(rows); A = np.c_[zs, np.ones_like(zs)]; fx = np.linalg.lstsq(A, rows[:, 0], rcond=None)[0]; fy = np.linalg.lstsq(A, rows[:, 1], rcond=None)[0]
    res = float(np.abs(np.c_[A@fx, A@fy]-rows).max())
    DRIFT[k] = (np.array([fx[1], fy[1]]), np.array([fx[0], fy[0]])); return dict(slope_xy_per_mm=[float(fx[0]), float(fy[0])], fit_resid=res,
        corner_at_enclosed_z=[float(fx[0]*s["fully_enclosed_from_z"]+fx[1]), float(fy[0]*s["fully_enclosed_from_z"]+fy[1])])
def cz(k, z):
    c0, d = DRIFT[k]; return c0+d*z
def prism(k, L):
    s = S[k]; _, ex, ey, leg0 = corner(k)
    tri2 = np.array([-.3*ex-.3*ey, (L+.3)*ex-.3*ey, -.3*ex+(L+.3)*ey])
    z0 = s["fully_enclosed_from_z"] if "bay" in s.get("note", "") else s["mouth_first_body_z"]-1.0   # N: below 19.9 the column is in the NLG bay (no walls) -> no fill
    z1 = s["roof_z"]+0.3
    pts = []
    for z in (z0, z1):
        pts += [np.r_[p+cz(k, z), z] for p in tri2]
    cn = cz(k, s["fully_enclosed_from_z"])
    return M.Manifold.hull_points(np.array(pts)), dict(corner=cn.tolist(), ex=ex.tolist(), ey=ey.tolist(), leg_before=leg0, leg=L, z=[z0, z1])
def profile_prism(k, z0, z1):
    s = S[k]; c0 = corner(k)[0]
    xy = np.array(Polygon(s["profile_xy"]).buffer(0.01, join_style="mitre").exterior.coords[:-1])-c0
    return M.Manifold.hull_points(np.vstack([np.c_[xy+cz(k, z), np.full(len(xy), z)] for z in (z0, z1)]))
def stock(vols, k, L, info):
    """Material behind the chamfer face: per body-z section, all volumes' sections plus the socket profile (fills the socket hole) -> distance from the
    chamfer hypotenuse to the boundary of that union (= nearest air other than the socket itself). Fully walled z range only."""
    from shapely.ops import unary_union
    from shapely.geometry import LineString
    s = S[k]; c0 = corner(k)[0]; ex, ey = np.array(info["ex"]), np.array(info["ey"])
    ms = []
    for t in vols.values():
        m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5); ms.append(m)
    rows = []
    for z in np.linspace(*info["stock_z"], 12):
        cc = cz(k, z); polys = [Polygon(np.array(s["profile_xy"])-c0+cc).buffer(0.005)]
        for m in ms:
            sec = m.section([0, 0, 1], [0, 0, z])
            if sec is not None: polys += list(sec.to_planar(to_2D=np.eye(4))[0].polygons_full)
        U = unary_union([p.buffer(0) for p in polys])
        hyp = LineString([cc+ex*L, cc+ey*L]); rows.append((float(z), float(U.boundary.distance(hyp))))
    return min(r[1] for r in rows), rows
def to_man(tri):
    m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(len(tri)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5)
    return M.Manifold(M.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def tri_of(man):
    mm = man.to_mesh(); v = np.asarray(mm.vert_properties)[:, :3].astype(np.float64); return v[np.asarray(mm.tri_verts)]
def apply(vols, socks, L):
    """vols: {key: tri (n,3,3)} body frame. Adds the leg-L chamfer fill to the host volume; returns (vols, info)."""
    allv = np.concatenate([t.reshape(-1, 3) for t in vols.values()]); info = {}
    mans = {}
    for key, t in vols.items():
        m = to_man(t); mans[key] = m if m.status() == M.Error.NoError and m.volume() > 0 else None
    for k in socks:
        cj, exj, eyj, lj = corner(k); e = exj+eyj
        zm = (S[k]["fully_enclosed_from_z"]+S[k]["roof_z"])/2; q = cj+(lj/3)*e
        probe = M.Manifold.cube([.05, .05, .05], True).translate([q[0], q[1], zm])
        host = [key for key, m in mans.items() if m is not None and (m ^ probe).volume() > 1e-6]
        assert len(host) == 1, (k, host); host = host[0]
        hmesh = trimesh.Trimesh(vols[host].reshape(-1, 3), np.arange(len(vols[host])*3).reshape(-1, 3)); hmesh.merge_vertices(digits_vertex=5)
        drift = measure_drift(k, hmesh)
        pr, inf = prism(k, L); cn = np.array(inf["corner"]); inf["hole_drift"] = drift
        w = (np.abs(allv[:, 0]-cn[0]) < 6) & (np.abs(allv[:, 1]-cn[1]) < 6) & (allv[:, 2] > inf["z"][0]-4) & (allv[:, 2] < inf["z"][1]+4)
        hull = M.Manifold.hull_points(allv[w]); add = pr ^ hull ^ profile_prism(k, *inf["z"])   # only the socket's own corner void, inside the skin
        for key, m in mans.items():            # never paint over another colour volume
            if key == host: continue
            if m is not None: add = add - m
            else:
                v = vols[key].reshape(-1, 3); bb = add.bounding_box()
                assert not ((v >= np.array(bb[:3])-.5) & (v <= np.array(bb[3:])+.5)).all(1).any(), ("non-manifold volume near chamfer", key)
        v0 = mans[host].volume(); new = mans[host]+add; assert new.status() == M.Error.NoError
        mans[host] = new; vols = dict(vols); vols[host] = tri_of(new)
        inf["stock_z"] = [S[k]["fully_enclosed_from_z"]+.05, S[k]["roof_z"]-.05]
        inf["min_stock"], inf["stock_rows"] = stock(vols, k, L, inf)
        inf.update(host=str(host), added_mm3=float(new.volume()-v0), probe=[float(q[0]), float(q[1]), zm], added_area_mm2_per_mm=float((new.volume()-v0)/(S[k]['roof_z']-max(inf['z'][0], S[k]['mouth_first_body_z'])))); info[k] = inf
    return vols, info
