"""§25.16d two-pose assembled scene of the whole kit (headless; opens the C21 Boeing747.blend read-only, saves elsewhere).
usage: Blender -b C21/Boeing747.blend -P c25_kitscene25.py -- GEOMSTL OUTDIR
- Removes the 4 main C21 Gear_* units; adds the §25 legs (Leg_*.stl, white) at the trunnion TT and the Run333 letter-C
  trucks (Pin-union, blue-black) parented to a pitch-Y pivot empty at TT (the truck pivot axis = aircraft y).
- Truck pitch sign per unit is chosen by fit to the C21 fixed truck (tyre vertex chamfer), so the stand pose matches C21.
- Scene "Stand (Wing 47 / Body 9)": C21 takeoff display + stand. Scene "Table level (0)": pitch 0, stand hidden,
  aircraft lowered so the lowest main tyre touches z 0.
- Renders (Workbench, shadows off): the C21 assembled camera, a port side orthographic and a gear close-up, same cameras in
  both poses."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector, kdtree
from pathlib import Path
assert bpy.app.background
argv = sys.argv[sys.argv.index("--") + 1:]
G, OUT = Path(argv[0]), Path(argv[1]); OUT.mkdir(parents=True, exist_ok=True); (OUT / "views").mkdir(exist_ok=True)
TT = {"Wing": (90.05, 15.567, 1.155), "Body": (98.75, 5.435, 1.155)}
ANG = {"Wing": 47.0, "Body": 9.0}
s = bpy.context.scene; s.name = "Stand (Wing 47 / Body 9)"
disp = bpy.data.objects["Takeoff display"]
rep = {}

def verts(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices])

def chamfer(a, b):
    kd = kdtree.KDTree(len(b))
    for i, p in enumerate(b): kd.insert(p, i)
    kd.balance()
    return float(np.mean([kd.find(p)[2] for p in a[::max(1, len(a) // 4000)]]))

def load(p, name, mat, parent):
    bpy.ops.wm.stl_import(filepath=str(p)); o = bpy.context.object; o.name = name
    for c in list(o.users_collection): c.objects.unlink(o)
    s.collection.objects.link(o) if not parent.users_collection else parent.users_collection[0].objects.link(o)
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials[mat])
    o.parent = parent; o.matrix_parent_inverse.identity()
    return o

for hand in "LR":
    for fam in ("Wing", "Body"):
        unit = f"Gear_{hand}_{fam}"
        olds = [o for o in bpy.data.objects if o.name.startswith(unit + "_")]
        c21leg = np.vstack([verts(o) for o in olds if "Blue black" not in o.name])
        c21tyre = np.vstack([verts(o) for o in olds if "Blue black" in o.name])
        # disp-local frame of the C21 meshes (they are parented to the takeoff display with identity local transform)
        inv = np.array(disp.matrix_world.inverted())
        tol = lambda P: (np.c_[P, np.ones(len(P))] @ inv.T)[:, :3]
        c21leg, c21tyre = tol(c21leg), tol(c21tyre)
        coll = olds[0].users_collection[0]
        for o in olds: bpy.data.objects.remove(o, do_unlink=True)
        coll.name = f"{unit} (C25 kit)"
        y = -TT[fam][1] if hand == "L" else TT[fam][1]
        piv = Vector((TT[fam][0], y, TT[fam][2]))
        root = bpy.data.objects.new(f"{unit} trunnion", None); coll.objects.link(root)
        root.parent = disp; root.location = piv; root.empty_display_size = 1
        leg = load(G / f"Leg_{hand}_{fam}.stl", f"Leg_{hand}_{fam} (P4, white)", "Porcelain", root)
        pitch = bpy.data.objects.new(f"{unit} truck pitch Y", None); coll.objects.link(pitch)
        pitch.parent = root; pitch.empty_display_size = .6; pitch.lock_rotation = (True, False, True)
        tname = f"Gear_{'' if hand == 'L' else 'R_'}{fam}_C_Pin-union.stl"
        truck = load(G / tname, f"Truck_{hand}_{fam}_C (P5, blue-black)", "Blue black", pitch)
        bpy.context.view_layer.update()
        legfit = chamfer(tol(verts(leg)), c21leg)
        best = None
        for sg in (1, -1):
            pitch.rotation_euler.y = math.radians(sg * ANG[fam]); bpy.context.view_layer.update()
            d = chamfer(c21tyre, tol(verts(truck)))
            if best is None or d < best[1]: best = (sg, d)
        pitch.rotation_euler.y = math.radians(best[0] * ANG[fam]); pitch["stand_deg"] = best[0] * ANG[fam]
        rep[unit] = dict(pivot=list(piv), leg_to_c21_mean=round(legfit, 3), truck_sign=best[0],
                         truck_to_c21_tyre_mean=round(best[1], 3), truck_stl=tname)
        print("UNIT", unit, rep[unit])

def cams(scn):
    out = {}
    out["assembled"] = bpy.data.objects["Camera - assembled"]
    for nm, loc, rot, ortho in (("port-side", (95, -260, 6), (math.radians(90), 0, 0), 60),
                                ("gear-closeup", (70, -60, -25), (math.radians(105), 0, math.radians(-40)), None)):
        cd = bpy.data.cameras.new(nm); cam = bpy.data.objects.new("Camera - " + nm, cd); scn.collection.objects.link(cam)
        cam.location = loc; cam.rotation_euler = rot
        if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
        else: cd.lens = 60
        out[nm] = cam
    return out

def render(scn, tag, cm):
    scn.display.shading.show_shadows = False
    for nm, cam in cm.items():
        scn.camera = cam; scn.render.filepath = str(OUT / "views" / f"{tag}-{nm}.png")
        bpy.ops.render.render(write_still=True, scene=scn.name)

def frame(scn, cm):
    """Matched cameras per pose: same direction and scale, centred on that pose's aircraft (stand excluded)."""
    bpy.context.view_layer.update()
    P = np.vstack([verts(o) for o in scn.objects if o.type == "MESH" and not o.name.startswith("Stand_")])
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    ps = cm["port-side"]; ps.location = (c[0], c[1] - 400, c[2]); ps.data.ortho_scale = (hi[0] - lo[0]) * 1.08
    G = np.array([o.matrix_world.translation for o in scn.objects if o.name.endswith(" trunnion") or " trunnion." in o.name])
    g = G.mean(0); gc = cm["gear-closeup"]
    gc.location = Vector(g) + Vector((38, -62, -16)); gc.data.lens = 50
    gc.rotation_euler = (Vector(g) - gc.location).to_track_quat("-Z", "Y").to_euler()

cm = cams(s)
frame(s, cm)
render(s, "stand", cm)

# table pose: a full copy of the scene
bpy.ops.scene.new(type="FULL_COPY"); t = bpy.context.scene; t.name = "Table level (0)"
td = next(o for o in t.objects if o.name.startswith("Takeoff display"))
td.rotation_euler = (0, 0, 0)
for o in t.objects:
    if o.name.startswith("Stand_"): o.hide_render = True; o.hide_viewport = True
    if " truck pitch Y" in o.name: o.rotation_euler.y = 0
bpy.context.view_layer.update()
tyres = [o for o in t.objects if o.name.startswith("Truck_")]
zmin = min(verts(o)[:, 2].min() for o in tyres)
td.location.z -= zmin; bpy.context.view_layer.update()
nose = [o for o in t.objects if o.name.startswith("Gear_Nose_") and "Blue black" in o.name]
noz = min(verts(o)[:, 2].min() for o in nose)
mains = {o.name.split(" ")[0]: round(float(verts(o)[:, 2].min()), 3) for o in tyres}
rep["table"] = dict(main_tyre_zmin=mains, nose_tyre_zmin=round(float(noz), 3), lowered=round(float(zmin), 3))
print("TABLE", rep["table"])
tc = {k: next(o for o in t.objects if o.name.startswith(v.name)) for k, v in cm.items()}
frame(t, tc)
render(t, "table", tc)
try:
    bpy.context.window.scene = s
except Exception:
    pass
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Boeing747-C25-kit.blend"))
(OUT / "scene25.json").write_text(json.dumps(rep, indent=1))
print("SCENE25 DONE")
