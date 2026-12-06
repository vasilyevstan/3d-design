# Rev 27: how the seam ring joins the halves. Lower hull with the ring seated, upper hull lifted straight up.
# MARGARET_OUT=<build dir> RING_OUT=<png dir> blender -b --factory-startup -P review27/ring_show.py
import bpy, os
from mathutils import Vector
B = os.environ["MARGARET_OUT"]; OUT = os.environ["RING_OUT"]; os.makedirs(OUT, exist_ok=True)
LIFT = float(os.environ.get("RING_LIFT", "22"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.93, 0.94, 0.96)
sc.view_settings.view_transform = "Standard"
COL = {"white": (0.92, 0.91, 0.86), "blue": (0.008, 0.07, 0.34), "black": (0.012, 0.012, 0.012),
       "teak": (0.52, 0.25, 0.09), "ring": (0.95, 0.80, 0.10)}
PARTS = [("Lower_blue_strut" if os.path.exists(os.path.join(B, "Lower_blue_strut.stl")) else "Lower_blue", "blue", 0),
         ("Lower_white", "white", 0), ("Lower_ink", "black", 0), ("Seam_ring", "ring", 0),
         ("Upper_white", "white", 1), ("Upper_ink", "black", 1), ("Window_ink", "black", 1), ("Upper_teak", "teak", 1)]
mats = {}
for k, c in COL.items():
    m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.55
    mats[k] = m
for n, c, up in PARTS:
    if not os.path.exists(os.path.join(B, n+".stl")):
        continue
    bpy.ops.wm.stl_import(filepath=os.path.join(B, n+".stl"))
    o = bpy.context.selected_objects[0]; o.data.materials.append(mats[c]); o.location.z += LIFT*up
    for p in o.data.polygons: p.use_smooth = False
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (0.7, 0.2, 0.9)
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); sc.collection.objects.link(fill)
fill.data.energy = 1.2; fill.rotation_euler = (-0.9, 0.4, -2.4)


def shot(name, eye, target, scale, res):
    d = bpy.data.cameras.new(name); d.type = "ORTHO"; d.ortho_scale = scale; d.clip_end = 5000
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = Vector(eye); o.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name+".png"); bpy.ops.render.render(write_still=True)


shot("ring-exploded", (230, -300, 130), (0, 0, 14), 225, (1600, 1100))
shot("ring-bow-closeup", (150, -110, 80), (70, -8, 3), 46, (1400, 1000))
shot("ring-stern-closeup", (-150, -110, 80), (-68, -8, 3), 46, (1400, 1000))
print("RING SHOW OK")
