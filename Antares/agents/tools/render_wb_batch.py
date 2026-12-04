"""Batch of Workbench views of the saved Antares scene in one Blender session.

Usage: Blender -b Antares/Antares.blend -P render_wb_batch.py -- <views.json> <out_dir> [clip ...]
views.json: [{"name": "a_pillar", "aim": [x, y, z], "az": 40, "el": 12, "dist": 300, "width": 45, "res": [1400, 860]}, ...]
   (aim/dist/width are design units, like render_cam.py), or an explicit camera in FINAL mm from fit_cam.py:
   {"name": "m_c1c312", "loc": [x, y, z], "yaw": -155.3, "pitch": -0.9, "lens": 75.4, "res": [w, h]}
Each view is rendered once per clip value (default: 0.01 and 1.0) as <name>_c<clip>.png.
"""
import json
import os
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
views = json.loads(Path(a[0]).read_text())
out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
clips = [float(c) for c in a[2:]] or [0.01, 1.0]
scene = bpy.context.scene
S, X0 = scene.get("antares_scale", 1.0), scene.get("antares_shift_x", 0.0)
cam = scene.camera
cam.data.type = "PERSP"; cam.data.sensor_width = 36
scene.frame_set(1)
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_percentage = 100
scene.display.render_aa = "OFF"
sh = scene.display.shading
sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = False; sh.show_shadows = False
sh.show_object_outline = False
scene.view_settings.view_transform = "Standard"
bg = os.environ.get("RENDER_BG")  # e.g. "0.55,0.57,0.6": linear world colour behind the model
if bg:
    scene.world.color = [float(c) for c in bg.split(",")]
    for o in bpy.data.objects:
        if o.name.startswith("Shadow floor"):
            o.hide_render = True
if os.environ.get("RENDER_ALPHA"):  # transparent film: the alpha channel is the exact silhouette (for overlays)
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    for o in bpy.data.objects:
        if o.name.startswith("Shadow floor"):
            o.hide_render = True


def hub(name):
    o = bpy.data.objects[name]
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(pts, Vector()) / 8


for v in views:
    if "loc" in v:
        # explicit camera in final mm (from fit_cam.py): looks along (cos p cos y, cos p sin y, sin p)
        yr, pr = radians(v["yaw"]), radians(v["pitch"])
        look = Vector((cos(pr) * cos(yr), cos(pr) * sin(yr), sin(pr)))
        cam.location = Vector(v["loc"])
        cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = v["lens"]
    else:
        ax, ay, az_ = v["aim"]
        aim = Vector((S * ax + X0, S * ay, S * az_))
        dist, width = v.get("dist", 300) * S, v.get("width", 45) * S
        azr, elr = radians(v["az"]), radians(v["el"])
        sx = v.get("side", -1 if aim.x < 0 else 1)
        cam.location = aim + Vector((sx * cos(elr) * cos(azr), sin(azr) * cos(elr), sin(elr))) * dist
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 36 * dist / width
    scene.render.resolution_x, scene.render.resolution_y = v.get("res", [1400, 860])
    bpy.context.view_layer.update()
    side = "L" if cam.location.y < 0 else "R"
    pts = {}
    for key, nm in (("fw", f"{side} front perforated wheel face"), ("rw", f"{side} rear perforated wheel face")):
        p = world_to_camera_view(scene, cam, hub(nm))
        pts[key] = [round(p.x * scene.render.resolution_x, 1), round((1 - p.y) * scene.render.resolution_y, 1)]
    print("WB-POINTS", v["name"], json.dumps(pts))
    for c in clips:
        cam.data.clip_start, cam.data.clip_end = c, 2000
        scene.render.filepath = str(out / f"{v['name']}_c{c:g}.png")
        bpy.ops.render.render(write_still=True)
        print("WB-RENDER", scene.render.filepath)
