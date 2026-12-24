"""Blender: build the N10 display blend from a3/blend/manifest.json.  Every part is imported in the body frame and parented to
the empty DISPLAY (body->world, +10.0 deg on the stand).  Source path and sha are stored per object (src, src_sha), so swapping
gear/stand = edit manifest + re-run.  usage: Blender -b --factory-startup -P a3_blend.py -- MANIFEST OUT.blend [PNG]"""
import bpy, sys, json, mathutils, hashlib
a = sys.argv[sys.argv.index("--")+1:]; M = json.load(open(a[0]))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.scale_length = 0.001; sc.unit_settings.length_unit = "MILLIMETERS"
root = bpy.data.objects.new("DISPLAY", None); sc.collection.objects.link(root)
root.matrix_world = mathutils.Matrix(M["body_to_world"]); root["frame"] = M["frame"]; root["inputs"] = json.dumps(M["inputs"])
mats = {}
for i, (k, h) in enumerate(M["colours"].items()):   # AMS slot materials (kit extruder order white/charcoal/alloy/red)
    m = bpy.data.materials.new("AMS%d-%s" % (i+1, k)); m["ams_slot"] = i+1; m["hex"] = h; c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; m.diffuse_color = (*[x**2.2 for x in c], 1); mats[k] = m
cols = {g: bpy.data.collections.new(g) for g in ("airframe", "gear", "stand")}
for c in cols.values(): sc.collection.children.link(c)
for p in M["parts"]:
    assert hashlib.sha256(open(p["path"], "rb").read()).hexdigest() == p["sha"], p["path"]
    bpy.ops.wm.stl_import(filepath=p["path"]); o = bpy.context.selected_objects[0]
    o.name = p["name"]; o.data.materials.clear(); o.data.materials.append(mats[p["colour"]])
    for c in o.users_collection: c.objects.unlink(o)
    cols[p["group"]].objects.link(o); o.parent = root; o["src"] = p["path"]; o["src_sha"] = p["sha"]
bpy.context.view_layer.update()
import numpy as np
zs = {g: min((o.matrix_world @ v.co).z for o in cols[g].objects for v in o.data.vertices) for g in cols}
print("min world z", {k: round(v, 3) for k, v in zs.items()})
bpy.ops.wm.save_as_mainfile(filepath=a[1])
if len(a) > 2:
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 5000; cam.location = (-260, -420, 230); tgt = mathutils.Vector((10, 0, 60))
    cam.rotation_euler = (tgt-cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 50
    sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"; sc.display.shading.show_shadows = False
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000; sc.render.filepath = a[2]; bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=a[1])
