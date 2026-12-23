"""quick look: Blender -b --factory-startup -P n7_look.py -- UNITS_DIR STATE OUT.png [view]"""
import sys, math
from pathlib import Path
import numpy as np, bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--")+1:]
U, STATE, OUT = Path(a[0]), a[1], a[2]
VIEW = a[3] if len(a) > 3 else "side"
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = dict(white=(0.95, 0.94, 0.9, 1), alloy=(0.66, 0.68, 0.70, 1), charcoal=(0.2, 0.21, 0.23, 1), air=(0.8, 0.85, 0.95, 0.35))


def mat(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = COL[n]
    return m


def add(p, n, M=None):
    d = np.load(p)
    v, f = d["v"].astype(float), d["f"].astype(int)
    me = bpy.data.meshes.new(p.stem)
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new(p.stem, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat(n))
    return ob


for p in sorted(U.glob("*-%s-*.npz" % STATE)):
    k = p.stem.split("-")[-1]
    if k in COL:
        add(p, k)
if VIEW != "noair":
    for p in sorted((R/"n5/gear/g9s/air").glob("*.npz")):
        if p.stem.startswith(("Fuselage", "Wing")):
            add(p, "air")
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
if VIEW in ("side", "noair"):
    cam.location = (85, -200, 8); cam.rotation_euler = (math.pi/2, 0, 0); cam.data.ortho_scale = 160
elif VIEW == "mains":
    cam.location = (142, -200, 6); cam.rotation_euler = (math.pi/2, 0, 0); cam.data.ortho_scale = 34
elif VIEW == "nose":
    cam.location = (19, -200, 8); cam.rotation_euler = (math.pi/2, 0, 0); cam.data.ortho_scale = 24
elif VIEW == "front":
    cam.location = (-100, 0, 6); cam.rotation_euler = (math.pi/2, 0, -math.pi/2); cam.data.ortho_scale = 70
elif VIEW == "q34":
    cam.data.type = "PERSP"; cam.location = (115, -40, -6); cam.rotation_euler = (math.radians(95), 0, math.radians(-50)); cam.data.lens = 35
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_shadows = False
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
