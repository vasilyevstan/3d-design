"""N6 close-ups of the main gear on the stand (stand set, tilted) and on the table (table set, level), same camera.
usage: Blender -b SCENE.blend --python-exit-code 1 -P n6_closeups.py -- OUT_DIR  (no mesh changes; Workbench, shadows off)"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector

out = Path(sys.argv[sys.argv.index("--")+1]); out.mkdir(parents=True, exist_ok=True)
s = bpy.context.scene
C = {c.name: c for c in bpy.data.collections}
LEV = [k for k in C if k.startswith("Bogies | table")][0]
TIL = [k for k in C if k.startswith("Bogies | stand")][0]
pts = [o.matrix_world @ Vector(c) for n in ("WR-bogie-T", "BR-bogie-T") for o in [bpy.data.objects[n]] for c in o.bound_box]
ctr = sum(pts, Vector()) / len(pts)
cams = {"gear-closeup-side": (ctr + Vector((0, -170, -2)), 85), "gear-closeup-q34": (ctr + Vector((-110, -130, -10)), 85)}
for name, (loc, lens) in cams.items():
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 8000
    c = bpy.data.objects.new(name, cd); s.collection.objects.link(c)
    c.location = loc; c.rotation_euler = (ctr - loc).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = 1600, 1000
    for state, show in (("stand-set", ("Airframe", "Gear down (legs glued)", TIL)), ("table-set", ("Airframe", "Gear down (legs glued)", LEV))):
        for k, coll in C.items():
            coll.hide_render = k not in show and k != "Cameras"
        for mode in ("ams", "grey"):
            sh = s.display.shading
            sh.color_type = "MATERIAL" if mode == "ams" else "SINGLE"; sh.single_color = (.5, .5, .5)
            sh.studio_light = "paint.sl" if mode == "ams" else "rim.sl"; sh.show_shadows = False
            s.view_settings.exposure = 0. if mode == "ams" else .65
            s.render.filepath = str(out/f"{name}-{state}-{mode}.png")
            bpy.ops.render.render(write_still=True)
print("CLOSEUPS done", ctr[:])
