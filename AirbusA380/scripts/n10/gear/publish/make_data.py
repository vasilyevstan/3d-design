"""PUBLISH data/ (stand-env python): n10-gear-gate-lines.txt (r9e gate lines, verbatim), n10-gear-masses.json (r9e, verbatim),
n10-gear-g2-stand-s2c-gate-lines.txt (b10 s2c stand world gates with the r9d/r9e main-gear seats, verbatim),
n10-gear-totals.json (kit-b15G gear + stand + P0 plates, kit totals vs caps, r9e prod plate shas),
n10-gear-render-manifest.json (AirbusA380.blend, display verify + controls, render look, cameras, every view and board with sha256).
Run after render_views.py and make_boards.py. Usage: make_data.py PUBLISH_GEAR_DIR"""
import hashlib, json, re, shutil, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = json.loads((HERE / "inputs.json").read_text()); R = Path(IN["R"])
P = Path(sys.argv[1]); D = P / "data"; D.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
J = lambda n: json.loads((HERE / n).read_text())
E = R / "gear/g1/r9/e"
src = {"n10-gear-gate-lines.txt": E / "gate-lines.txt", "n10-gear-masses.json": E / "masses.json",
       "n10-gear-g2-stand-s2c-gate-lines.txt": R / "air/b10/gates-s2c-r9d/gate-lines-world.txt"}
for n, s in src.items():
    shutil.copy2(s, D / n); assert sha(D / n) == sha(s)

T = json.loads((R / "air/a3/kit-b15G-totals.json").read_text())
gear = [dict(p) for p in T["plates"] if p["slot"] in ("G1W", "G1A", "C1", "STAND", "P0")]
for p in gear:
    p["src"] = p["src"].replace(str(R) + "/", "")
    p["costed"] = p["slot"] != "C1"
cost = [p for p in gear if p["costed"]]
RS = json.loads((E / "r9e-shas.json").read_text())
json.dump({"kit": "kit-b15G", "kit_gcode3mf": T["out"], "kit_sha256": T["out_sha256"], "source": "air/a3/kit-b15G-totals.json",
           "source_sha256": sha(R / "air/a3/kit-b15G-totals.json"),
           "gear_round": "r9e prod (gear/g1/r9/e/prod): G1W re-sliced on r9e (N-leg tenon shear); G1A and C1 equal r9d (identical gcode sha256)",
           "plates": gear,
           "gear_stand_p0_costed": {"time_h": round(sum(p["time_h"] for p in cost), 3), "grams": round(sum(p["grams"] for p in cost), 2),
                                    "changes": sum(p["changes"] for p in cost)},
           "c1_uncosted": [p for p in gear if p["slot"] == "C1"][0] | {"note": "G1 control coupons; outside the cap totals"},
           "kit_totals": T["totals"], "kit_caps": T["caps"], "kit_left_for_pending": T["left_for_pending"],
           "r9e_prod_sliced": {"file": "gear/g1/r9/e/r9e-shas.json", "plates": RS["plates"], "totals": RS["totals"]}},
          open(D / "n10-gear-totals.json", "w"), indent=1)

DV, OV, SC = J("display-verify.json"), J("objects-verify.json"), J("source-check.json")
RC = J("render-cams.json")
ctl = [l.strip() for l in (HERE / "run_controls.log").read_text().splitlines() if re.match(r"^(CONTROL|PROBLEM|RESULT|ALL)", l.strip())]
blend = P / "AirbusA380.blend"
assert sha(blend) == DV["sha256"], "blend changed since display-verify"
views = sorted(p for p in (P / "views").rglob("*.png"))
json.dump({"written": time.strftime("%Y-%m-%d %H:%M"), "blend": {"file": "AirbusA380.blend", "sha256": DV["sha256"], "size_bytes": DV["size_bytes"],
           "blender": DV["blender"], "scenes": [s["name"] for s in DV["scenes"]], "window_scene": DV["window_scenes"], "objects": DV["id_counts"],
           "kit_mesh_objects": DV["kit_mesh_objects"], "tris": DV["total_tris"], "stl_facets": DV["total_stl_facets"],
           "importer_dropped_degenerate_facets": DV["total_stl_dropped"], "materials": [m["name"] for m in DV["materials"]],
           "orphans": DV["orphans"], "floor_or_helpers": DV["floor"], "problems": DV["problems"], "verdict": DV["verdict"],
           "table": DV["table_tyres"], "stand_theta_w": DV["stand_theta_w"], "stand_base": DV["stand_base"]},
           "ship_set": IN["ship_set"], "pitch_world": IN["pitch_world"], "pitch_source": IN.get("pitch_source"),
           "source_check": {k: SC[k] for k in ("n_sources", "by_list", "all_ok")},
           "objects_verify": {k: v for k, v in OV.items() if k != "objects"},
           "planted_controls": ctl,
           "look": {"engine": "BLENDER_WORKBENCH", "aa": "16", "world": 0.93, "light": "STUDIO", "cavity": "BOTH", "shadows": False,
                    "ams": {"color_type": "MATERIAL", "studio_light": "paint.sl", "exposure": 0.0},
                    "grey": {"color_type": "SINGLE", "single_color": 0.5, "studio_light": "rim.sl", "exposure": 0.65},
                    "view_transform": "AgX", "res": "1600x1000 (plan, belly-down 1600x1600)",
                    "camera_mapping": "repo present.py camera p -> (k x, k y, k z), k = 363.65/200 (N10 1:200 length / repo frame); ortho scale x k; owner cameras from gear/owner/final/cams.json"},
           "cameras": RC, "files": [{"file": str(v.relative_to(P)), "sha256": sha(v)} for v in views]},
          open(D / "n10-gear-render-manifest.json", "w"), indent=1)
print("DATA", sorted(p.name for p in D.iterdir()), "views+boards", len(views))
