"""N7 R7.5 views: side close-up of each port unit (NLG, WLG, BLG) on both scenes, world-level ortho port elevation.
usage: Blender -b --factory-startup BLEND --python-exit-code 1 -P n7_views_units.py -- RAW_DIR TAG [world-angles.json]
Cameras are created in memory (nothing is saved): world-level (horizon horizontal), looking +y from port, centred on the same
body-frame point of each unit transformed by the scene's display frame (stand: rig matrix, D15 before / D8 after; table:
identity), ortho scale 40. So both halves show the same part of the airframe; in the stand scene the airframe pitch differs
(15 vs 8 deg) and the world horizon stays horizontal, so the bogie's world angle reads directly. Writes meta-units-TAG.json."""
import sys, json
from pathlib import Path
import bpy
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--")+1:]
OUT, TAG = Path(a[0]), a[1]
WA = json.load(open(a[2])) if len(a) > 2 else None
SC, TB = bpy.data.scenes["Stand (take-off)"], bpy.data.scenes["Table (level set)"]
for s in (SC, TB): s.view_layers[0].update()
RIG = bpy.data.objects["Display rig (stand base level)"].matrix_world.copy()
UNITS = {"nlg": ((19.1, 0.0, 9.0), None), "wlg": ((134.58, -24.912, 7.5), "WL"), "blg": ((148.36, -10.528, 4.5), "BL")}
table = bpy.data.objects["Table"]
tz = max((table.matrix_world @ Vector(c)).z for c in table.bound_box)
meta = dict(tag=TAG, blend=bpy.data.filepath, table_top_z=tz, shots={})
for sc, frame, pre in ((SC, RIG, "stand"), (TB, Matrix.Identity(4), "table")):
    for u, (pb, wu) in UNITS.items():
        key = "%s-%s-side" % (pre, u)
        cd = bpy.data.cameras.new(key); cd.type = "ORTHO"; cd.ortho_scale = 40; cd.clip_start = 1; cd.clip_end = 900
        cam = bpy.data.objects.new(key, cd); sc.collection.objects.link(cam)
        c = frame @ Vector(pb)
        cam.matrix_world = Matrix.Translation((c.x, c.y-400, c.z)) @ Euler((1.5707963267948966, 0, 0)).to_matrix().to_4x4()
        sc.view_layers[0].update(); sc.camera = cam
        sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "Standard"
        sh = sc.display.shading; sh.light = "STUDIO"; sh.show_shadows = False; sh.show_cavity = False
        W, H = sc.render.resolution_x, sc.render.resolution_y
        for mode in ("ams", "grey"):
            sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"; sh.single_color = (.62, .62, .62)
            sc.render.filepath = str(OUT/("%s-%s-%s.png" % (key, TAG, mode)))
            bpy.ops.render.render(write_still=True, scene=sc.name, layer=sc.view_layers[0].name)
        px = lambda p: (lambda q: [round(q.x*W, 2), round((1-q.y)*H, 2)])(world_to_camera_view(sc, cam, Vector(p)))
        m = dict(camera=key + " (in memory)", scene=sc.name, type="ORTHO", ortho_scale=40, res=[W, H], centre_body=list(pb),
                 centre_world=list(c), table_hidden=False)
        if pre == "table":
            m["ground_z0"] = [px((c.x-60, c.y, 0.0)), px((c.x+60, c.y, 0.0))]
        if pre == "stand" and WA and TAG == "after" and wu:
            m["axles"] = {wu: [px(p["mesh_world"] if isinstance(p, dict) else p) for p in WA["bogies"][wu]["axles"]]}
            m["hline"] = True
        meta["shots"][key] = m
json.dump(meta, open(OUT/("meta-units-%s.json" % TAG), "w"), indent=1)
print("RENDERED-UNITS", TAG, len(meta["shots"])*2)
