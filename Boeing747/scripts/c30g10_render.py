"""C30 G10 renders: import the shipped kit STLs (installed frame), colour by filename suffix, render each camera of cams.json
(OpenCV pinhole fitted to a reference photo: f px, R, t, principal point at the image centre) with Workbench, shadows OFF.
usage: Blender -b --factory-startup --python-exit-code 1 -P c30g10_render.py -- RUN CAMS_JSON OUTDIR
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
run, cams, out = Path(a[0]), json.loads(Path(a[1]).read_text()), Path(a[2])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
COL = {"Porcelain": "F3F1E9", "Evergreen": "267156", "Alloy": "A6ACB0", "Blue black": "243542"}
mats = {}
for n, c in COL.items():
    m = bpy.data.materials.new(n)
    m.diffuse_color = tuple(((int(c[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)) + (1,)
    mats[n] = m
objs = {}
for p in sorted((run / "stl").glob("*.stl")):
    bpy.ops.wm.stl_import(filepath=str(p))
    o = bpy.context.selected_objects[0]
    o.name = p.stem
    o.data.materials.clear(); o.data.materials.append(mats[p.stem.rsplit("_", 1)[1]])
    objs[p.stem] = o
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = False
sh.show_specular_highlight = False; sh.background_type = "WORLD"
s.world = bpy.data.worlds.new("W"); s.world.color = (1, 1, 1)
s.render.film_transparent = True
s.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cd); s.collection.objects.link(co); s.camera = co
for c in cams:
    for n, o in objs.items():
        o.hide_render = any(n.startswith(h) for h in c.get("hide", []))
    W, H = c["W"], c["H"]
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cd.lens = c["f"] * 36.0 / W
    cd.shift_x = -(c.get("cx", W / 2) - W / 2) / W
    cd.shift_y = (c.get("cy", H / 2) - H / 2) / W
    cd.clip_start, cd.clip_end = 1.0, 1e5
    R = Matrix(c["R"]); t = c["t"]
    Rb = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))) @ R           # OpenCV -> Blender camera axes
    Rw = Rb.transposed()
    loc = -(R.transposed() @ Vector(t))
    co.matrix_world = Matrix.Translation(loc) @ Rw.to_4x4()
    s.render.filepath = str(out / (c["name"] + "_model.png"))
    bpy.ops.render.render(write_still=True)
    print("RENDER", c["name"], W, H, "lens", round(cd.lens, 2))
