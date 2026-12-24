"""N10 A1: gear and stand sockets of the x1.25 N9 airframe (body frame, 1:200), as STL + JSON datums for the gear builder.
Socket geometry = the N9 (N7-derived) sockets scaled x1.25, unchanged (ruling 3.6: 'keyed glued tenons in the x1.25 N7 sockets';
clearance 0.10 +-0.03/side is a deposited gate on the tenon, absolute -> the tenon is sized by the gear builder against the
deposited socket walls; I publish the deposited walls from the airframe plate slices when they exist).
Method: horizontal sections of the host colour volumes every 0.05; enclosed holes near the socket = socket profile; at the open
mouth levels the profile is footprint - section.  Slabs stacked into a cavity solid."""
import sys, json, numpy as np, trimesh, shapely, manifold3d as M
from shapely.ops import unary_union
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
import os; D = np.load(os.environ.get("SOCK_NPZ", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz"))
def mesh(k):
    t = D[k]; m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5); return m
BODY = [mesh("Fuselage-%d" % k) for k in (1, 2, 3, 4)]
WING = {"R": [mesh("Wing-R")], "L": [mesh("Wing-L")]}
DZ = 0.05
def sec(ms, z, bb):
    ps = []
    for m in ms:
        s = m.section([0, 0, 1], [0, 0, z])
        if s is None: continue
        p, _ = s.to_planar(to_2D=np.eye(4)); ps += list(p.polygons_full)
    return unary_union(ps).intersection(shapely.box(*bb)) if ps else shapely.Polygon()

SOCK = {  # name: host, approx centre XY (1:200), search half-size, z range
    "N": (BODY, (float(os.environ.get("SOCK_NX", 25.5)), 0.0), 2.2, (10.0, 26.0)),   # B10: SOCK_NX 27.49 after the B8 move
    "BR": (BODY, (184.875, 13.16), 2.2, (6.0, 17.0)),
    "BL": (BODY, (184.875, -13.16), 2.2, (6.0, 17.0)),
    "WR": (WING["R"], (167.875, 31.14), 2.2, (13.0, 24.0)),
    "WL": (WING["L"], (167.875, -31.14), 2.2, (13.0, 24.0)),
    "STAND": (BODY, (172.0, 0.0), 8.0, (5.0, 23.0)),
}
data = {}
for nm, (ms, c, r, (z0, z1)) in SOCK.items():
    bb = (c[0]-r, c[1]-r, c[0]+r, c[1]+r)
    if nm == "STAND": bb = (160.0, -4.0, 182.0, 4.0)
    if nm == "N": bb = (c[0]-1.6, c[1]-2.0, c[0]+1.6, c[1]+2.0)    # tenon column only; the nose bay below is the N-door bay
    levels = []
    for z in np.arange(z0, z1, DZ):
        U = sec(ms, z, bb)
        hs = [shapely.Polygon(h) for g in getattr(U, "geoms", [U]) if not g.is_empty for h in g.interiors]
        hs = [h for h in hs if h.area > 0.5 and h.intersects(shapely.box(*bb).buffer(-0.05))]
        levels.append((round(float(z), 3), U, hs))
    enc = [(z, unary_union(hs)) for z, U, hs in levels if hs]
    assert enc, nm
    zlo_enc, zhi_enc = enc[0][0], enc[-1][0]
    # mouth: below the first enclosed level, the socket continues as (footprint of the lowest enclosed profile) - section
    foot = enc[0][1]
    prof = []
    for z, U, hs in levels:
        if z < zlo_enc:
            p = foot.difference(U)
            if p.area < 1e-3: continue          # below the skin: nothing of the body around it
            if U.is_empty or U.area < 1e-3: continue
            prof.append((z, p, "mouth"))
        elif z <= zhi_enc:
            if not hs: print("level without an enclosed hole (skipped)", nm, z); continue
            prof.append((z, unary_union(hs), "enclosed"))
    # the open levels below the skin where U is empty are outside the body: the mouth is the first level with body around
    zs = np.array([p[0] for p in prof])
    slabs = []
    for z, p, kind in prof:
        for g in getattr(p, "geoms", [p]):
            if g.area < 1e-3: continue
            ext = trimesh.creation.extrude_polygon(g.buffer(0), DZ*1.0001); ext.apply_translation([0, 0, z-DZ/2])
            slabs.append(ext)
    cav = trimesh.util.concatenate(slabs)
    try:
        mm = M.Manifold()
        for s in slabs: mm = mm + M.Manifold(M.Mesh(vert_properties=np.asarray(s.vertices, np.float32), tri_verts=np.asarray(s.faces, np.uint32)))
        o = mm.to_mesh(); cav = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts))
    except Exception as e:
        print("manifold union failed", nm, e)
    cav.export(OUT/("socket-%s.stl" % nm))
    # datums
    cen = np.array([[z, *np.array(p.centroid.coords[0])] for z, p, k in prof if k == "enclosed"])
    A = np.c_[np.ones(len(cen)), cen[:, 0]]
    cx, *_ = np.linalg.lstsq(A, cen[:, 1], rcond=None); cy, *_ = np.linalg.lstsq(A, cen[:, 2], rcond=None)
    ax = np.array([cx[1], cy[1], 1.0]); ax /= np.linalg.norm(ax)
    mid = [p for z, p, k in prof if k == "enclosed"][len(enc)//2]
    mrr = mid.minimum_rotated_rectangle; mc = np.array(mrr.exterior.coords)[:4]
    e = np.linalg.norm(np.diff(np.vstack([mc, mc[:1]]), axis=0), axis=1)
    areas = np.array([p.area for z, p, k in prof])
    data[nm] = dict(host="Wing-%s" % nm[1] if nm[0] == "W" else "Fuselage (all colour volumes)",
                    mouth_z_first_body=float(zs.min()), enclosed_z=[zlo_enc, zhi_enc], roof_z=float(zs.max()+DZ/2),
                    axis_point_at_mouth=[float(cx[0]+cx[1]*zlo_enc), float(cy[0]+cy[1]*zlo_enc), zlo_enc],
                    axis_dir=ax.tolist(), axis_tilt_deg_from_vertical=float(np.degrees(np.arccos(ax[2]))),
                    profile_mid=dict(z=float(enc[len(enc)//2][0]), bounds=list(mid.bounds), area=float(mid.area),
                                     rect_sides=sorted(np.round(e[:2], 3).tolist()), coords=np.round(np.array(mid.exterior.coords), 4).tolist()),
                    profile_area_range=[float(areas.min()), float(areas.max())],
                    levels=[dict(z=z, kind=k, area=round(float(p.area), 4), bounds=np.round(p.bounds, 4).tolist()) for z, p, k in prof[::4]],
                    stl="socket-%s.stl" % nm, cavity_volume=float(cav.volume) if cav.is_volume else None)
    print(nm, "z", zs.min(), zlo_enc, zhi_enc, "mid", np.round(mid.bounds, 3), "area %.3f" % mid.area, "tilt %.2f" % data[nm]["axis_tilt_deg_from_vertical"])
json.dump(data, open(OUT/"sockets-raw.json", "w"), indent=1)
