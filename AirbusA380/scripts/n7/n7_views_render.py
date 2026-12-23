"""N7 R7 views: render the matched before/after shots (Workbench, studio light, shadows OFF, AMS colours and grey).
usage: Blender -b --factory-startup BLEND --python-exit-code 1 -P n7_views_render.py -- RAW_DIR TAG [world-angles.json]
BLEND = published N6 AirbusA380.blend (TAG before) or views/n7-r1-scene.blend (TAG after). Nothing is saved.
Shots use the published cameras; 'gear-nose (table)' is created in memory for the published file (the published gear-nose
rig-local matrix in the table frame, as gear-body/gear-wing (table) are). The table is hidden for a table close-up when the
camera sits below the table top (published cameras are at body z -0.109). Writes RAW_DIR/meta-TAG.json for the overlays."""
import sys, json
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--")+1:]
OUT, TAG = Path(a[0]), a[1]; OUT.mkdir(parents=True, exist_ok=True)
WA = json.load(open(a[2])) if len(a) > 2 else None
SC, TB = bpy.data.scenes["Stand (take-off)"], bpy.data.scenes["Table (level set)"]
for s in (SC, TB): s.view_layers[0].update()
if "gear-nose (table)" not in bpy.data.objects:
    rig, src = bpy.data.objects["Display rig (stand base level)"], bpy.data.objects["gear-nose"]
    cam = bpy.data.objects.new("gear-nose (table)", src.data.copy())
    bpy.data.collections["Cameras (table)"].objects.link(cam)
    cam.matrix_world = rig.matrix_world.inverted() @ src.matrix_world
    TB.view_layers[0].update()
SHOTS = [("stand-side", SC, "stand-side"), ("stand-nlg", SC, "gear-nose"), ("stand-wlg", SC, "gear-wing"), ("stand-blg", SC, "gear-body"),
         ("table-side", TB, "side (table)"), ("table-nlg", TB, "gear-nose (table)"), ("table-wlg", TB, "gear-wing (table)"),
         ("table-blg", TB, "gear-body (table)")]
table = bpy.data.objects["Table"]
tz = max((table.matrix_world @ Vector(c)).z for c in table.bound_box)
meta = dict(tag=TAG, blend=bpy.data.filepath, table_top_z=tz, shots={})
for key, sc, cname in SHOTS:
    cam = bpy.data.objects[cname]; sc.camera = cam
    hide_table = sc is TB and cam.matrix_world.translation.z < tz
    table.hide_render = hide_table
    sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "Standard"
    sh = sc.display.shading; sh.light = "STUDIO"; sh.show_shadows = False; sh.show_cavity = False
    W, H = sc.render.resolution_x, sc.render.resolution_y
    for mode in ("ams", "grey"):
        sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"; sh.single_color = (.62, .62, .62)
        sc.render.filepath = str(OUT/("%s-%s-%s.png" % (key, TAG, mode)))
        bpy.ops.render.render(write_still=True, scene=sc.name, layer=sc.view_layers[0].name)
    px = lambda p: (lambda q: [round(q.x*W, 2), round((1-q.y)*H, 2)])(world_to_camera_view(sc, cam, Vector(p)))
    c = cam.matrix_world.translation
    m = dict(camera=cname, scene=sc.name, type=cam.data.type, ortho_scale=cam.data.ortho_scale, lens=cam.data.lens, res=[W, H],
             cam_world=[list(r) for r in cam.matrix_world], table_hidden=hide_table, parent=cam.parent.name if cam.parent else None)
    if key.endswith("side"):
        m["ground_z0"] = [px((c.x-150, c.y+600, 0.0)), px((c.x+150, c.y+600, 0.0))]
    if key == "stand-side" and WA:
        m["axles"] = {u: [px(r["mesh_world"]) for r in b["axles"]] for u, b in WA["bogies"].items()}
        m["nlg"] = px(WA["NLG_axle"]["mesh_world"])
    meta["shots"][key] = m
    table.hide_render = False
json.dump(meta, open(OUT/("meta-%s.json" % TAG), "w"), indent=1)
print("RENDERED", TAG, len(SHOTS)*2)
