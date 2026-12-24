"""B6 D1 sockets v2: v1 datums (axis, mouth, enclosed, roof, rim, pins) unchanged; profile polygon/area/bounds and cavity STLs from the
chamfered airframe (key chamfer leg 0.573 -> 0.88); STAND = the A2 +10 deg re-cut. Inputs: a2/b6/sockets_v1.json, a2/b6/sockets_v2/ (raw re-extraction),
a2/b6/c88/a0-spec.json + a2/b6/plates-spec.json (chamfer records)."""
import json, hashlib, shutil, numpy as np, trimesh, shapely
from pathlib import Path
O = Path("a2/b6/sockets_v2"); v1 = json.load(open("a2/b6/sockets_v1.json")); v2 = json.load(open(O/"sockets.json"))
ch = json.load(open("a2/b6/c88/a0-spec.json"))["info"]["chamfer"]; ch.update(json.load(open("a2/b6/plates-spec.json"))["chamfer"])
out = dict(v1); out["version"] = "v2 (B6 D1, %s)" % __import__("time").strftime("%H:%M")
out["rule"] = v1["rule"]+" | v2 (amendment B6 D1): socket key chamfer leg 0.88 on N, BR, BL, WR, WL (was 0.573); nothing else changes. Gear tenons = new socket profile inset 0.10 (gear builder)."
out["source"] = "a2/b6/c88 (fore, B5 inset-2.60 70 % modifier + chamfer) and a2/b6/P2 (wings + chamfer); profiles re-extracted by work/sockets.py (0.05 sections); datums kept from v1"
for k in ("N", "BR", "BL", "WR", "WL"):
    r = dict(v1["sockets"][k]); n = v2["sockets"][k]; c = ch[k]
    for f in ("profile_xy", "profile_bounds", "profile_rect_sides", "profile_area"): r[f] = n[f]
    z0 = r["fully_enclosed_from_z"] if k == "N" else r["mouth_first_body_z"]
    pr = trimesh.creation.extrude_polygon(shapely.Polygon(r["profile_xy"]), r["roof_z"]-z0); pr.apply_translation([0, 0, z0]); pr.export(O/("socket-%s.stl" % k))
    r["stl_kind"] = "prism of the constant v2 profile from %.3f to the v1 roof %.3f" % (z0, r["roof_z"])
    r["key_chamfer"] = dict(leg=c["leg"], leg_v1=round(c["leg_before"], 4), corner_xy_at_enclosed_z=c["corner"], wall_dirs=[c["ex"], c["ey"]],
                            host_volume=c.get("host_part", "fore white (Fuselage-1)"), fill_z=c["z"], fill_mm3=round(c["added_mm3"], 4),
                            profile_area_v1=v1["sockets"][k]["profile_area"], area_removed=round(v1["sockets"][k]["profile_area"]-n["profile_area"], 4),
                            area_removed_expected=round((0.88**2-0.573**2)/2, 4), min_stock_to_air=round(c["min_stock"], 3),
                            measured_hole_corner_drift_per_mm_z=c["hole_drift"]["slope_xy_per_mm"])
    if k == "N": r["note"] = r.get("note", "")+" | v2: the measured hole walls drift +0.0314 X per mm Z (1.80 deg; the v1 axis_dir 0.71 deg is a centroid fit); the chamfer fill follows the measured walls."
    r["stl_sha256"] = hashlib.sha256(open(O/r["stl"], "rb").read()).hexdigest(); out["sockets"][k] = r
out["sockets"]["STAND"] = v2["sockets"]["STAND"]
json.dump(out, open(O/"sockets.json", "w"), indent=1)
for k, r in out["sockets"].items(): print(k, r["stl_sha256"][:12], r.get("key_chamfer", {}).get("area_removed"), r.get("key_chamfer", {}).get("min_stock_to_air"))
