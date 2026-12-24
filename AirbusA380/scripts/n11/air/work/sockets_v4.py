"""B10 G1 sockets v4: v3 datums (incl. the B8 N move) unchanged; profile polygon/area/bounds/rect sides and prism STLs from the
airframe with key chamfer leg 1.20 (a2/b10/c120 fore + a2/b10 wings), re-extracted by sockets.py + sockets_final.py (a2/b10/sockets_raw)."""
import json, hashlib, shutil, numpy as np, trimesh, shapely, time
from pathlib import Path
O = Path("a2/b10/sockets_v4"); v3 = json.load(open("sockets/sockets.json")); raw = json.load(open("a2/b10/sockets_raw/sockets.json"))["sockets"]
ch = json.load(open("a2/b10/c120/a0-spec.json"))["info"]["chamfer"]; ch.update(json.load(open("a2/b10/plates-spec.json"))["chamfer"])
out = json.loads(json.dumps(v3)); out["version"] = "v4 (B10 G1, %s)" % time.strftime("%H:%M")
out["rule"] = v3["rule"]+" | v4 (amendment B10 G1): socket key chamfer leg 1.20 on N, BR, BL, WR, WL (was 0.88); datums unchanged from v3. Gear tenons = v4 profile inset 0.10."
out["source"] = "a2/b10/c120 (fore: i260d70 modifier + chamfer 1.20 + B8 N move) and a2/b10/P2 (wings + chamfer 1.20); profiles re-extracted (0.05 sections)"
for k in ("N", "BR", "BL", "WR", "WL"):
    r = out["sockets"][k]; n = raw[k]; c = ch[k]; a_v3 = r["profile_area"]
    for f in ("profile_xy", "profile_bounds", "profile_rect_sides", "profile_area"): r[f] = n[f]
    z0 = r["fully_enclosed_from_z"] if k == "N" else r["mouth_first_body_z"]
    pr = trimesh.creation.extrude_polygon(shapely.Polygon(r["profile_xy"]), r["roof_z"]-z0); pr.apply_translation([0, 0, z0]); pr.export(O/("socket-%s.stl" % k))
    r["stl_kind"] = "prism of the constant v4 profile from %.3f to the roof %.3f" % (z0, r["roof_z"])
    kc = r["key_chamfer"]; kc.update(leg=1.20, leg_v3=0.88, area_removed_vs_v3=round(a_v3-n["profile_area"], 4), area_removed_vs_v3_expected=round((1.2**2-0.88**2)/2, 4),
        fill_mm3_v4=round(c["added_mm3"], 4), min_stock_to_air_cad=round(c["min_stock"], 3) if k != "N" else "see N-STOCK (deposited, moved socket)")
    r["stl_sha256"] = hashlib.sha256(open(O/r["stl"], "rb").read()).hexdigest()
    r["v4"] = dict(chamfer_leg=1.20, profile_area_v3=round(a_v3, 4))
shutil.copy("sockets/socket-STAND.stl", O/"socket-STAND.stl"); shutil.copy("a2/b10/sockets_raw/sockets-raw.json", O/"sockets-raw.json")
json.dump(out, open(O/"sockets.json", "w"), indent=1)
for k, r in out["sockets"].items(): print(k, r["stl_sha256"][:12], r.get("key_chamfer", {}).get("area_removed_vs_v3"), r["profile_bounds"] if "profile_bounds" in r else "")
