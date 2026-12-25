"""PUBLISH (no display floor allowed). Was: B14-r9d AMS display blend, step 4 (stand-env python): geometry checks on the reopened blend's world-space meshes (geo.npz).
Table: every tyre (charcoal gear components) bottom on the floor (lowest tyre z), 22 tyres, max gap <= 0.15 mm.
Stand: theta_w per bogie from the blend's posed hang tyres (axle-centre line, as prep_pose.py) = pose.json theta_w (+-0.01);
stand base on z 0. Display floor: exactly the specified non-kit floor object(s), each 0.01 mm below that scene's floor reference
(stand base z / lowest table tyre z), as the render pipeline. Merges into display-verify.json with the Blender report and the blend sha256."""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np, trimesh

OUT = Path(__file__).resolve().parent
rep = json.loads((OUT / "verify-blend.json").read_text())
G = np.load(OUT / "display-geo.npz")
POSE = json.loads((OUT / "pose.json").read_text())
CFG = json.loads((OUT / "display-inputs.json").read_text())
parts = sorted({k.split("|")[1] for k in G.files if k.startswith("table|")})
rows = []
for p in parts:
    m = trimesh.Trimesh(G["table|%s|v" % p], G["table|%s|f" % p], process=False)
    for c in m.split(only_watertight=False):
        rows.append(dict(part=p, x=[round(float(c.bounds[0][0]), 2), round(float(c.bounds[1][0]), 2)], bottom_z=float(c.bounds[0][2])))
zf = min(r["bottom_z"] for r in rows)
gap = max(r["bottom_z"] for r in rows) - zf
table = dict(tyres=len(rows), floor_z=round(zf, 4), max_gap_mm=round(gap, 4), ok=len(rows) == 22 and gap <= 0.15 and abs(zf) <= 0.01)
th = {}
for gh in ("WR", "WL", "BR", "BL"):
    comps = []
    for half in ("A", "B"):
        k = "hang|%s-bogie-%s-charcoal" % (gh, half)
        m = trimesh.Trimesh(G[k + "|v"], G[k + "|f"], process=False)
        for c in m.split(only_watertight=False):
            if len(c.faces) < 50:
                continue
            comps.append(dict(c=(c.bounds[0] + c.bounds[1]) / 2, zmin=float(c.bounds[0][2])))
    comps.sort(key=lambda d: d["c"][0])
    groups = [[comps[0]]]
    for d in comps[1:]:
        (groups[-1].append(d) if d["c"][0] - groups[-1][-1]["c"][0] < 2.0 else groups.append([d]))
    cf = np.mean([d["c"] for d in groups[0]], 0); cr = np.mean([d["c"] for d in groups[-1]], 0)
    tw = math.degrees(math.atan2(cr[2] - cf[2], cr[0] - cf[0]))
    drop = np.mean([d["zmin"] for d in groups[0]]) - np.mean([d["zmin"] for d in groups[-1]])
    ref = POSE["theta"][gh]["theta_w_axle"]
    th[gh] = dict(theta_w_blend=round(tw, 3), theta_w_pose=ref, delta=round(tw - ref, 4), drop=round(float(drop), 3), axles=len(groups),
                  tyres=len(comps), ok=abs(tw - ref) <= 0.01)
SP = [o["part"] for o in CFG["objects"] if o["group"] == "stand"][0]
sv = G["stand|%s|v" % SP]
stand = dict(part=SP, base_zmin=round(float(sv[:, 2].min()), 4), ok=abs(float(sv[:, 2].min())) <= 0.01)
fref = {"Stand": float(sv[:, 2].min()), "Table": zf}
fl = rep.get("floor") or []
fchk = []
for f in fl:
    for s in f["scenes"]:
        fchk.append(dict(object=f["name"], scene=s, floor_z=f["location"][2], ref_z=round(fref[s], 6), offset=round(f["location"][2] - fref[s], 6),
                         ok=f["ok"] and abs(f["location"][2] - fref[s] + 0.01) <= 0.001))
floor = dict(objects=[f["name"] for f in fl], checks=fchk, ok=len(fl) == 0 and len(CFG["floor"]["objects"]) == 0)  # publish: no display floor at all
blend = Path(CFG["out_blend"])
h = hashlib.sha256(blend.read_bytes()).hexdigest()
rep.update(sha256=h, size_bytes=blend.stat().st_size, table_tyres=table, table_tyre_rows=rows, stand_theta_w=th, stand_base=stand, floor_check=floor)
ok = not rep["problems"] and not rep["outside"] and not rep["orphans"] and not rep["tri_mismatch"] and not rep["vert_mismatch"] and table["ok"] and all(v["ok"] for v in th.values()) and stand["ok"] and floor["ok"]
rep["verdict"] = "PASS" if ok else "FAIL"
ms = rep["material_set"]
ghosts = [n for n in rep["outside"]]
hidden = [p for p in rep["problems"] if p.startswith(("hidden object", "scene ")) and "hidden" in p]
tri_eq = not rep["tri_mismatch"] and rep["total_tris"] == {s: rep["total_stl_facets"][s] - rep["total_stl_dropped"][s] for s in ("Stand", "Table")}
clean = not ghosts and not hidden and ms["ok"] and not rep["orphans"] and tri_eq and not rep["source_mismatch"]
rep["g_blend_clean"] = dict(ghosts=len(ghosts), hidden=len(hidden), ams_materials=ms["n"], ams_materials_expected=len(ms["expected"]),
                            orphans=len(rep["orphans"]), tri_counts_match_stls=tri_eq, source_mismatch=len(rep["source_mismatch"]),
                            verdict="PASS" if clean else "FAIL")
ok = ok and clean
rep["verdict"] = "PASS" if ok else "FAIL"
print("G-BLEND-CLEAN: ghosts %d, hidden meshes %d, AMS materials %d (kit set %d: %s), display floor none, orphans %d, tri counts = STL facets - importer-dropped %s %s, source sha/path mismatches %d -> %s" % (
    len(ghosts), len(hidden), ms["n"], len(ms["expected"]), ", ".join(ms["found"]), len(rep["orphans"]), rep["total_tris"], tri_eq,
    len(rep["source_mismatch"]), rep["g_blend_clean"]["verdict"]))
(OUT / "display-verify.json").write_text(json.dumps(rep, indent=1))
print("TABLE tyres %d floor z %.4f max gap %.4f -> %s" % (table["tyres"], zf, gap, "ALL DOWN" if table["ok"] else "NOT OK"))
print("STAND theta_w from blend:", {g: (v["theta_w_blend"], v["delta"]) for g, v in th.items()}, "stand base z", stand["base_zmin"])
print("DISPLAY FLOOR", [(c["object"], c["scene"], c["floor_z"], "ref %.4f" % c["ref_z"], c["ok"]) for c in fchk], "->", "OK" if floor["ok"] else "NOT OK")
print("objects outside kit list (besides the display floor)", len(rep["outside"]), "| orphans", len(rep["orphans"]), "| tri mismatches", len(rep["tri_mismatch"]),
      "| vert mismatches", len(rep["vert_mismatch"]), "| tris", rep["total_tris"], "= STL facets", rep["total_stl_facets"],
      "- importer-dropped degenerate/duplicate", rep["total_stl_dropped"], "| problems", rep["problems"])
print("BLEND", blend, "sha256", h, "->", rep["verdict"])
sys.exit(0 if ok else 1)
