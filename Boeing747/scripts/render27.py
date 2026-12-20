"""C27 D-4.2: gear unit, gauge-seated and proof-plate views rendered from the release geometry, gear and tyres Porcelain
white as printed (C28: tyres black, hubs white, as P4 prints; C27 route 4: the kit's gear plate is the all-white published proof plate).
usage: Blender -b --factory-startup -P render27.py -- OUT PROOF_DIR
  OUT/stl/Gear_*.stl + OUT/stl/Gear_Gauge.stl (aircraft frame; the gauge seats are at the aircraft seat positions),
  PROOF_DIR/Gear_*-N.stl (plate frame, the published proof plate objects; axle-root modifiers skipped).
Writes OUT/views/units.png, gauge-seated.png, proof-plate.png (Workbench, shadows off)."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, proof = Path(argv[0]), Path(argv[1])
views = out / "views"
views.mkdir(exist_ok=True)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
s = bpy.context.scene
s.render.engine = "BLENDER_WORKBENCH"
s.render.image_settings.file_format = "PNG"
s.display.shading.light = "STUDIO"
s.display.shading.color_type = "MATERIAL"
s.display.shading.show_shadows = False
s.display.shading.show_cavity = True
s.display.shading.cavity_type = "WORLD"
s.display.shading.background_type = "WORLD"
s.view_settings.view_transform = "Standard"
s.render.resolution_percentage = 100
WHITE = bpy.data.materials.new("Porcelain")
WHITE.diffuse_color = (.86, .855, .83, 1)
BLACK = bpy.data.materials.new("Blue black")          # C28: P4 tyres print in slot 4 (#243542), hubs white
BLACK.diffuse_color = (.018, .036, .052, 1)
GAUGE = bpy.data.materials.new("Gauge")
GAUGE.diffuse_color = (.80, .80, .78, 1)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
s.collection.objects.link(cam)
s.camera = cam


def load(path, mat, offset=(0, 0, 0)):
    if mat is WHITE and ("Blue black" in path.name or path.name.endswith(("-2.stl", "-3.stl"))):
        mat = BLACK
    bpy.ops.wm.stl_import(filepath=str(path))
    ob = bpy.context.selected_objects[0]
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.location = offset
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=math.radians(35))
    return ob


def clear():
    for ob in list(s.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)


def shot(name, target, eye, dist, lens, res, bg):
    s.world.color = bg
    s.render.resolution_x, s.render.resolution_y = res
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.clip_end = 2000
    cam.location = Vector(target) + Vector(eye).normalized() * dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = str(views / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    print(f"RENDER27 {name}.png")


units = ["Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Body", "Gear_R_Wing"]
stl = out / "stl"
# 1) units in a row (aircraft frame, each unit moved onto a common line, keys up)
cent = {"Gear_Nose": (22.07, 0), "Gear_L_Wing": (89.85, -15.69), "Gear_L_Body": (98.75, -5.56),
        "Gear_R_Body": (98.75, 5.56), "Gear_R_Wing": (89.85, 15.69)}
for k, u in enumerate(units):
    for p in sorted(stl.glob(u + "_*.stl")):
        load(p, WHITE, (k * 13 - cent[u][0], -cent[u][1], 0))
shot("units", (27, 0, 5), (-.35, -1, .30), 88, 50, (1600, 1000), (1, 1, 1))
# 2) gauge-seated: units in the white socket-gauge block (same frame), seen from below/side
clear()
load(stl / "Gear_Gauge.stl", GAUGE)
for u in units:
    for p in sorted(stl.glob(u + "_*.stl")):
        load(p, WHITE)
shot("gauge-seated", (62, 0, 6), (-.30, -1, -.38), 150, 50, (1600, 900), (.93, .94, .95))
# 3) proof plate (published proof objects, plate frame)
clear()
for p in sorted(proof.glob("Gear_*-[0-9].stl")):
    load(p, GAUGE if "Gauge" in p.name else WHITE)
shot("proof-plate", (121, 100, 0), (0, -.6, 1), 225, 50, (1600, 1100), (.16, .17, .18))
