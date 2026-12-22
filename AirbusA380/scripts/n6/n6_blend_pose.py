"""N6 display poses for AirbusA380.blend (run after n6_scene16.py).
The scene builder keeps the airframe in its body frame and tilts the stand -15 deg under it; the renders roll the camera.
Opened in Blender that shows a level aircraft on a tilted stand. This script makes two scenes:
- "Stand (take-off)": a rig turns aircraft, legs, take-off bogie set, stand and the render cameras together so the stand
  base is level on the ground and the aircraft sits 15 deg nose-up on it (renders from the existing cameras are unchanged);
- "Table (level set)": linked duplicates of the airframe and legs, the level bogie set and the table plane, in the body frame
  (the aircraft resting level on its 22 tyres).
usage: blender -b AirbusA380.blend --python n6_blend_pose.py -- OUT.blend"""
import math
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

out = sys.argv[sys.argv.index("--")+1]
sc = bpy.data.scenes["Scene"]
C = bpy.data.collections
stand = bpy.data.objects["Stand"]
table_cols = [C["Bogies | table set (level)"], C["Table | resting plane"]]
shared = [C["Airframe"], C["Gear down (legs glued)"]]

# ---- table scene: linked duplicates in the body frame (before the stand pose moves the originals)
ts = bpy.data.scenes.new("Table (level set)")
ts.world = sc.world
ts.render.engine = sc.render.engine
ts.render.resolution_x, ts.render.resolution_y = sc.render.resolution_x, sc.render.resolution_y
ts.view_settings.view_transform = sc.view_settings.view_transform
ts.view_settings.look = sc.view_settings.look
ts.unit_settings.scale_length = sc.unit_settings.scale_length
ts.unit_settings.length_unit = sc.unit_settings.length_unit
for col in shared:
    nc = bpy.data.collections.new(col.name+" (table)")
    ts.collection.children.link(nc)
    for o in col.objects:
        d = o.copy()                      # new object, same mesh data and materials
        d.matrix_world = o.matrix_world.copy()
        nc.objects.link(d)
for col in table_cols:
    sc.collection.children.unlink(col)
    ts.collection.children.link(col)
    col.hide_viewport = False
    for o in col.objects:
        o.hide_set(False)
cc = bpy.data.collections.new("Cameras (table)")
ts.collection.children.link(cc)
for name in ("q34-low", "side", "gear-body", "gear-wing"):
    c = bpy.data.objects[name].copy()
    c.name = name+" (table)"
    cc.objects.link(c)
ts.camera = bpy.data.objects["q34-low (table)"]

# ---- stand scene: one rig, stand base level
sc.name = "Stand (take-off)"
rig = bpy.data.objects.new("Display rig (stand base level)", None)
sc.collection.objects.link(rig)
rig.matrix_world = stand.matrix_world.inverted()
for o in list(sc.objects):
    if o is rig or o.parent is not None:
        continue
    o.parent = rig
    o.matrix_parent_inverse = Matrix.Identity(4)   # world = rig @ old world
bpy.context.view_layer.update()

base_z = min((stand.matrix_world @ Vector(v)).z for v in stand.bound_box)
top_z = max((stand.matrix_world @ Vector(v)).z for v in stand.bound_box)
fus = bpy.data.objects["Fuselage-1"]
fw = [fus.matrix_world @ Vector(v) for v in fus.bound_box]
vw = [fus.matrix_world @ v.co for v in fus.data.vertices]
nose = min(vw, key=lambda p: p.x)                  # nose tip and tail-cone tip in the world (stand base level)
tail = max(vw, key=lambda p: p.x)
print("POSE stand rot", [round(a, 3) for a in stand.matrix_world.to_euler()], "base z %.3f top z %.3f" % (base_z, top_z))
print("POSE nose tip z %.1f, tail-cone tip z %.1f, pitch %.2f deg nose-up" % (nose.z, tail.z, math.degrees(math.atan2(nose.z-tail.z, tail.x-nose.x))))
print("POSE fuselage bbox x %.1f..%.1f z %.1f..%.1f" % (min(p.x for p in fw), max(p.x for p in fw), min(p.z for p in fw), max(p.z for p in fw)))

# ---- open both scenes through their camera, in print colours
centre = sum(fw, Vector())/8
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type != "VIEW_3D":
            continue
        for s in a.spaces:
            if s.type == "VIEW_3D":
                s.shading.type = "SOLID"
                s.shading.color_type = "MATERIAL"
                r = s.region_3d
                r.view_location = centre
                r.view_distance = 420
                r.view_rotation = Quaternion((0.82, 0.48, -0.15, -0.26))
                r.view_perspective = "CAMERA"          # opens through the scene camera (stand / q34-low table)
                s.shading.light = "STUDIO"
                s.shading.studio_light = "paint.sl"
for x in (sc, ts):                                     # the print-colour look of the published *-ams.png renders
    x.display.render_aa = "16"
    sh = x.display.shading
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl"
    sh.color_type = "MATERIAL"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_shadows = False
    x.view_settings.exposure = 0.0
sc.camera = bpy.data.objects["stand"]
note = bpy.data.texts.get("READ FIRST") or bpy.data.texts.new("READ FIRST")
note.clear()
note.write("MERIDIAN 380 (A380-861 shape), 1:250, N6. Inspection file; print from AirbusA380.gcode.3mf.\n"
           "Scene 'Stand (take-off)': the stand base is level on the ground and the aircraft sits 15 deg nose-up on it\n"
           "with the take-off bogie set (wing 18.0, body 13.5 deg front axle low in the body frame, close to level\n"
           "relative to the ground, as in climb photographs). Scene 'Table (level set)': the aircraft rests on all 22\n"
           "tyres with the level set. Legs are glued; the owner glues ONE bogie set once (or holds it with putty).\n")
for w in bpy.data.window_managers[0].windows:
    w.scene = sc
print("WINDOWS", [(w.scene.name) for w in bpy.data.window_managers[0].windows])
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out)
