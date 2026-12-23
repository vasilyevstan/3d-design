"""N7 u7 views: world-frame bogie angles measured on the posed N7 blend (stand scene), with negative controls.
usage: Blender -b --factory-startup AirbusA380-N7.blend --python-exit-code 1 -P n7_views_u7_angles.py -- UNITS_DIR D5_JSON OUT.json
Axle centres = x/z mid-extent of each axle's charcoal tyre vertices in the world (posed scene: rig @ body), selected within
3.3 mm (xz) and 4.5 mm (y) of the design axle (units.json); + = front axle low (world). The front and aft tyres are the same
mesh translated, so the mid-extent bias cancels in the angle. Expected at D5: WLG +14.00 (body trim 19.0 - 5.0), BLG +5.00
(10.0 - 5.0). Controls (must FAIL the expectation): the same tyres posed at D15 and at D8 (pure re-pose of the same vertices),
and the front/aft sign reversed. Exit 1 if the D5 reading misses by > 0.05 deg or a control passes."""
import sys, json, math
from pathlib import Path
import numpy as np, bpy
from mathutils import Matrix

a = sys.argv[sys.argv.index("--")+1:]
UD, DJ, OUT = Path(a[0]), json.load(open(a[1])), Path(a[2])
UJ = json.load(open(UD/"units.json"))
sc = bpy.data.scenes["Stand (take-off)"]
sc.view_layers[0].update()
rig = bpy.data.objects["Display rig (stand base level)"]
Mr = np.array(rig.matrix_world)
D5, D15, D8 = np.array(DJ["D5"]), np.array(DJ["D15"]), np.array(DJ["D8_control"])
if np.abs(Mr-D5).max() > 1e-5:
    raise RuntimeError("posed rig is not D5")
EXP, TOL = {"W": 14.0, "B": 5.0}, 0.05


def body_verts(u):
    ob = bpy.data.objects["N7 %s-stand charcoal" % u]
    if np.abs(np.array(ob.matrix_world)-Mr).max() > 1e-6:
        raise RuntimeError("%s charcoal is not at the rig (body frame)" % u)
    me = ob.data
    v = np.empty((len(me.vertices), 3))
    me.vertices.foreach_get("co", v.ravel())
    return v


def centres(u, M):
    vb = body_verts(u)
    vw = vb @ M[:3, :3].T + M[:3, 3]
    rows = []
    for ax in UJ["%s-stand" % u]["axles"]:
        aw = M[:3, :3] @ np.array(ax) + M[:3, 3]
        sel = (np.hypot(vw[:, 0]-aw[0], vw[:, 2]-aw[2]) < 3.3) & (np.abs(vw[:, 1]-aw[1]) < 4.5)
        s = vw[sel]
        cw = np.array([(s[:, 0].min()+s[:, 0].max())/2, s[:, 1].mean(), (s[:, 2].min()+s[:, 2].max())/2])
        rows.append(dict(design_body=[round(float(x), 4) for x in ax], design_world=[round(float(x), 4) for x in aw],
                         mesh_world=[round(float(x), 4) for x in cw], n_vertices=int(sel.sum()),
                         dia_x=round(float(np.ptp(s[:, 0])), 3), dia_z=round(float(np.ptp(s[:, 2])), 3),
                         tyre_bottom_world_z=round(float(s[:, 2].min()), 4)))
    return rows


ang = lambda p, q: math.degrees(math.atan2(q[2]-p[2], q[0]-p[0]))  # p front, q aft; + = front axle low


def reading(M):
    out = {}
    for u in ("WR", "WL", "BR", "BL"):
        r = centres(u, M)
        f, b = r[0]["mesh_world"], r[-1]["mesh_world"]
        xs, zs = np.array([q["mesh_world"][0] for q in r]), np.array([q["mesh_world"][2] for q in r])
        out[u] = dict(world_front_low_deg=ang(f, b), world_fit_deg=math.degrees(math.atan(np.polyfit(xs, zs, 1)[0])),
                      design_world_deg=ang(r[0]["design_world"], r[-1]["design_world"]), axles=r)
    return out


pitch = math.degrees(math.atan2(-Mr[2][0], Mr[0][0]))
D = reading(Mr)
res = dict(source="posed N7 blend %s, scene 'Stand (take-off)', rig = D5 (%s); tyre-mesh axle centres in the world; + = front axle low"
           % (bpy.data.filepath, a[1]), pitch_deg=round(pitch, 4), expected=dict(WLG=EXP["W"], BLG=EXP["B"], tol=TOL), bogies={})
ok = True
for u, r in D.items():
    e = EXP[u[0]]
    p = abs(r["world_front_low_deg"]-e) <= TOL and abs(r["world_fit_deg"]-e) <= TOL
    ok &= p
    res["bogies"][u] = dict(world_front_low_deg=round(r["world_front_low_deg"], 3), world_fit_deg=round(r["world_fit_deg"], 3),
                            design_world_deg=round(r["design_world_deg"], 3), body_trim_deg=UJ["%s-stand" % u]["trim"],
                            expected_deg=e, delta_deg=round(r["world_front_low_deg"]-e, 3), pass_=p, axles=r["axles"])
    print("WORLD %s front-low %+.3f deg (fit %+.3f, design %+.3f, body trim %.1f) expected %+.2f -> %s" % (
        u, r["world_front_low_deg"], r["world_fit_deg"], r["design_world_deg"], UJ["%s-stand" % u]["trim"], e, "PASS" if p else "FAIL"))
n = centres("N", Mr)[0]
res["NLG_axle"] = n
res["controls"] = {}
for lab, M in (("D15 re-pose (N6 pitch 15.0)", D15), ("D8 re-pose (N7 r1 pitch 8.0)", D8)):
    C = reading(M)
    passed = [u for u, r in C.items() if abs(r["world_front_low_deg"]-EXP[u[0]]) <= TOL]
    res["controls"][lab] = dict(readings={u: round(r["world_front_low_deg"], 3) for u, r in C.items()}, passed_expectation=passed,
                                result="NEGATIVE CONTROL OK" if not passed else "CONTROL PASSED (BAD)")
    ok &= not passed
rev = {u: -r["world_front_low_deg"] for u, r in D.items()}
passed = [u for u, v in rev.items() if abs(v-EXP[u[0]]) <= TOL]
res["controls"]["sign reversed (aft-low)"] = dict(readings={u: round(v, 3) for u, v in rev.items()}, passed_expectation=passed,
                                                  result="NEGATIVE CONTROL OK" if not passed else "CONTROL PASSED (BAD)")
ok &= not passed
for lab, c in res["controls"].items():
    print("CONTROL %-28s %s -> %s" % (lab, c["readings"], c["result"]))
res["gate"] = "PASS" if ok else "FAIL"
print("NLG axle world", n["mesh_world"], "pitch %.4f" % pitch, "GATE ANGLES", res["gate"])
OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump(res, open(OUT, "w"), indent=1)
sys.exit(0 if ok else 1)
