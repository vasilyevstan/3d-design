import json, numpy as np, trimesh, shapely, hashlib
from pathlib import Path
import os; O = Path(os.environ.get("SOCK_OUT", "sockets")); d = json.load(open(O/"sockets-raw.json"))
import os; D = np.load(os.environ.get("SOCK_NPZ", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz"))
def mesh(k):
    t = D[k]; m = trimesh.Trimesh(t.reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3)); m.merge_vertices(digits_vertex=5); return m
host = {"body": [mesh("Fuselage-%d" % k) for k in (1, 2, 3, 4)], "R": [mesh("Wing-R")], "L": [mesh("Wing-L")]}
out = dict(frame="N10 1:200 body frame (N9 x1.25 about the N9 origin): X aft from the nose tip, Y starboard, Z up; flight/datum attitude (no pitch). Wing sockets are in the Wing-R/L meshes in their assembled pose.",
           source="R/n10/air-prep/work/n9x125.npz (N9 8599c18 blend x1.25); extracted by work/sockets.py (0.05 sections)",
           rule="Sockets are the x1.25 N9/N7 sockets, unchanged in CAD (ruling 0, 3.6). Tenon clearance 0.10 +-0.03/side is DEPOSITED and absolute: size the tenon against the deposited socket walls (deposited wall data follows from the airframe plate slices).",
           pins=dict(WLG_pin_X=169.975, BLG_pin_X=186.355, WLG_mid_wheelbase_X=167.875, BLG_mid_wheelbase_X=184.255, BLG_visible_strut_X=184.875, NLG_axle_X=24.70,
                     note="ruling 2/3.2 (pin offset 2.10, conductor correction 13:3x: WLG pin stays 169.975). Pin Y/Z are the gear builder's; socket axes below are the leg attachment datums."),
           sockets={})
for nm, v in d.items():
    pts = np.array(v["profile_mid"]["coords"]); poly = shapely.Polygon(pts)
    hm = host["body"] if v["host"].startswith("Fuselage") else host[nm[1]]
    # skin z under the rim: rays upward at points 0.30 outside the profile
    ring = np.array(poly.buffer(0.30, join_style="mitre").exterior.coords)[:-1]
    ring = np.vstack([np.array(shapely.LineString(np.vstack([ring, ring[:1]])).interpolate(t, normalized=True).coords) for t in np.linspace(0, 1, 48, endpoint=False)])
    zs = []
    for p in ring:
        best = None
        for m in hm:
            loc, _, _ = m.ray.intersects_location([[p[0], p[1], -20]], [[0, 0, 1.]])
            if len(loc): z = loc[:, 2].min(); best = z if best is None else min(best, z)
        zs.append(best if best is not None else np.nan)
    zs = np.array(zs, float)
    rec = dict(host=v["host"], profile_xy=pts.round(4).tolist(), profile_bounds=v["profile_mid"]["bounds"], profile_rect_sides=v["profile_mid"]["rect_sides"],
               profile_area=v["profile_mid"]["area"], axis_point_at_enclosed_z=v["axis_point_at_mouth"], axis_dir=v["axis_dir"], axis_tilt_deg=v["axis_tilt_deg_from_vertical"],
               mouth_first_body_z=v["mouth_z_first_body"], fully_enclosed_from_z=v["enclosed_z"][0], roof_z=v["roof_z"],
               rim_skin_z_0p30_outside=dict(min=float(np.nanmin(zs)), max=float(np.nanmax(zs)), samples=np.c_[ring.round(3), zs.round(3)].tolist()))
    if nm != "STAND":
        z0 = v["mouth_z_first_body"] if nm != "N" else v["enclosed_z"][0]
        pr = trimesh.creation.extrude_polygon(poly, v["roof_z"]-z0); pr.apply_translation([0, 0, z0])
        pr.export(O/("socket-%s.stl" % nm)); rec["stl_kind"] = "prism of the constant profile from %.3f to the roof" % z0
        if nm == "N": rec["note"] = "below Z 19.9 the tenon column passes through the nose-gear bay (closed by N-doors, ruling 3.6); bay not included"
    elif os.environ.get("SOCK_V2"):   # B6 v2: the stand socket is the A2 +10.0 deg re-cut (stand10.prism), not a section stack
        import sys; sys.path.insert(0, "work"); import stand10, trimesh as _t
        rec = json.load(open(os.environ["SOCK_V2"]))["sockets"]["STAND"]   # v1 record kept: its profile_xy is the N9 15-deg horizontal section stand10 derives from
        pm = stand10.prism(10.0, z0=8.3-1.0); mm = pm.to_mesh(); _t.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts)).export(O/"socket-STAND.stl")
        rec["stl_kind"] = "A2 re-cut: prism of the N9 perpendicular section on the +10.0 deg axis (dX/dZ = -tan10), mouth centre (173.615, 0, 8.30), axial depth 11.895, roof perpendicular to the axis; profile_xy/axis fields below are the superseded N9 15-deg record (kept as the stand10 source)"
        rec["axis_tilt_deg"] = 10.0; rec["axis_dir"] = [-float(np.sin(np.radians(10))), 0.0, float(np.cos(np.radians(10)))]
        out["sockets"][nm] = rec; rec["stl"] = "socket-STAND.stl"; rec["stl_sha256"] = hashlib.sha256(open(O/rec["stl"], "rb").read()).hexdigest(); continue
    else:
        rec["stl_kind"] = "stack of 0.05 section slabs (inclined N9 stand socket, opening %.2f x %.2f <= 14 x 10, ruling 6)" % tuple(v["profile_mid"]["rect_sides"])
    rec["stl"] = "socket-%s.stl" % nm; rec["stl_sha256"] = hashlib.sha256(open(O/rec["stl"], "rb").read()).hexdigest()
    out["sockets"][nm] = rec
    print(nm, rec["rim_skin_z_0p30_outside"]["min"], rec["rim_skin_z_0p30_outside"]["max"], rec["stl_sha256"][:12])
json.dump(out, open(O/"sockets.json", "w"), indent=1)
