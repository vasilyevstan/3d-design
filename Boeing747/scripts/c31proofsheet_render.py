"""C31 J-14 owner proof sheet figure: the PJ-T31 plate parts (from the sliced job folder's p1_*.stl, i.e. the exact objects placed
on the plate) rendered in Workbench (shadows OFF), with each part's projected centre written to JSON for the labels.

usage: Blender -b --factory-startup --python-exit-code 1 -P c31proofsheet_render.py -- PJT_DIR OUT_PNG
Then: PY c31proofsheet_label.py OUT_PNG (draws the labels from OUT_PNG.json)."""
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
pjt, out = Path(a[0]), Path(a[1])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
COL = {"truck": (0.93, 0.92, 0.88, 1), "leg": (0.80, 0.80, 0.76, 1), "J": (0.55, 0.62, 0.68, 1), "angle": (0.65, 0.72, 0.62, 1)}
objs = {}
for p in sorted(pjt.glob("p1_*-1.stl")):
    bpy.ops.wm.stl_import(filepath=str(p))
    o = bpy.context.selected_objects[0]
    key = p.stem[3:-2]
    o.name = key
    k = "truck" if key.startswith("truck") else "leg" if key.startswith("leg") else "J" if key.startswith("J") else "angle"
    o.color = COL[k]
    objs[key] = o
pts = [o.matrix_world @ Vector(c) for o in objs.values() for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr = (lo + hi) / 2
bpy.ops.object.camera_add(location=(ctr.x, ctr.y - 120, ctr.z + 260))
cam = bpy.context.object
d = ctr - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) * 1.40
cam.data.shift_y = -0.07
sc = bpy.context.scene
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_shadows = False
sc.display.shading.show_cavity = True
sc.display.shading.show_object_outline = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("w") if sc.world is None else sc.world
sc.world.color = (0.93, 0.93, 0.93)
sc.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
lab = {}
for k, o in objs.items():
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(bb, Vector()) / 8
    top = Vector((c.x, c.y, max(p.z for p in bb)))
    v = world_to_camera_view(sc, cam, top)
    lab[k] = [v.x * sc.render.resolution_x, (1 - v.y) * sc.render.resolution_y]
Path(str(out) + ".json").write_text(json.dumps(lab, indent=1))
print("PROOFSHEET render", out, len(objs), "objects", sorted(objs))
