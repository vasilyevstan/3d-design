"""C31 FINAL-H H4 matched render pair (stage 2, Blender): az 0 el 10 (camera ahead of the nose, 10 deg above the horizon), the
REVIEW gear crop = the G-HID crop (orthographic 20 x 20 mm centred on the Gear_L_Wing truck, 800 x 800 px, 0.025 mm px), table
pose, full airframe as occluder. Workbench STUDIO light, shadows/cavity/outline/specular OFF, AA 8, Standard view transform.

Pairs: H4 (ruled) nogus -> design; INFO nokeel -> design (keel area). For each pair: plain renders, a marked 'after' render (faces of
the after truck off the before truck's surface by > 0.003 mm in cyan) and the changed-pixel area = pixels whose RGB differs by
> 2/255 between the plain renders (px and mm2 at 0.025 mm px). Cyan px = the visible added area.

Usage: Blender -b --factory-startup --python-exit-code 1 -P c31hpair_render.py -- OUT
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(argv[0])
HD = OUT / "hpair"
META = json.loads((HD / "hpair.json").read_text())
CROP, RES = 20.0, 800
PX = CROP / RES
AZ, EL = 0, 10
TOL = 0.003
UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
s = bpy.context.scene
grey = bpy.data.materials.new("grey")
grey.diffuse_color = (0.6, 0.6, 0.6, 1.0)
cyan = bpy.data.materials.new("ADD")
cyan.diffuse_color = (0.0, 1.0, 1.0, 1.0)
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = False
sh.show_cavity = False
sh.show_object_outline = False
sh.show_specular_highlight = False
s.display.render_aa = "8"
s.view_settings.view_transform = "Standard"
s.render.film_transparent = False
s.render.resolution_x = s.render.resolution_y = RES
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = CROP
cam.data.clip_start = 0.1
cam.data.clip_end = 3000.0


def imp(path, name):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    ob.data.materials.clear()
    ob.data.materials.append(grey)
    ob.data.materials.append(cyan)
    for p in ob.data.polygons:
        p.material_index = 0
    return ob


def look(target, az, el, dist=900.0):
    d = Vector((-math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)),
                math.sin(math.radians(el))))
    cam.location = target + dist * d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def mark_added(ob, before):
    bm = bmesh.new()
    bm.from_mesh(before.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    n = 0
    vs = ob.data.vertices
    for p in ob.data.polygons:
        c = p.center
        for q in [c] + [c + 0.6 * (vs[i].co - c) for i in p.vertices]:
            hit = tree.find_nearest(q)
            if hit[0] is None or hit[3] > TOL:
                p.material_index = 1
                n += 1
                break
    return n


def scene(variant):
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    af = Path(META["airframe"])
    for f in sorted(af.glob("*.stl")):
        if f.name.startswith(UNITS) or f.name.startswith("Stand"):
            continue
        imp(f, f.stem)
    files = META["files"]
    for g in UNITS:
        imp(files[f"{g}_leg"], f"{g}_leg")
        k = variant if g == "Gear_L_Wing" else "design"
        imp(files[f"{g}_{k}"], f"{g}_truck")
    bpy.context.view_layer.update()


def render(fn):
    s.render.filepath = str(fn)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(fn))
    a = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, -1)[:, :, :3]
    bpy.data.images.remove(img)
    return a


target = Vector(META["centre"]["Gear_L_Wing"])
od = HD / "renders"
od.mkdir(parents=True, exist_ok=True)
res = {}
for before, tag in (("nogus", "H4 gusset"), ("nokeel", "INFO keel")):
    imgs = {}
    for v in (before, "design"):
        scene(v)
        look(target, AZ, EL)
        bpy.context.view_layer.update()
        imgs[v] = render(od / f"Gear_L_Wing_az{AZ:03d}_el{EL:02d}_{v}_plain.png")
    # marked 'after': cyan = faces of the design truck off the 'before' truck's surface
    scene("design")
    tb = imp(META["files"][f"Gear_L_Wing_{before}"], "before_twin")
    nmark = mark_added(bpy.data.objects["Gear_L_Wing_truck"], tb)
    bpy.data.objects.remove(tb, do_unlink=True)
    look(target, AZ, EL)
    bpy.context.view_layer.update()
    mk = render(od / f"Gear_L_Wing_az{AZ:03d}_el{EL:02d}_design_marked_vs_{before}.png")
    cyan_px = int(((mk[:, :, 0] < 0.25) & (mk[:, :, 1] > 0.6) & (mk[:, :, 2] > 0.6)).sum())
    diff = np.abs(imgs["design"] - imgs[before]).max(axis=2) > 2.0 / 255.0
    ch = int(diff.sum())
    if ch:
        ys, xs = np.nonzero(diff)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    else:
        bbox = None
    res[tag] = dict(before=before, after="design", changed_px=ch, changed_mm2=round(ch * PX * PX, 4), cyan_px=cyan_px,
                    cyan_mm2=round(cyan_px * PX * PX, 4), marked_faces=nmark, changed_bbox_px=bbox)
    print(f"H4 PAIR {tag}: Gear_L_Wing az {AZ} el {EL}, {CROP} mm crop at {PX} mm px: changed {ch} px = {ch * PX * PX:.4f} mm2 "
          f"(bbox px {bbox}); visible added (cyan) {cyan_px} px = {cyan_px * PX * PX:.4f} mm2; marked faces {nmark}", flush=True)
(HD / "hpair_result.json").write_text(json.dumps(res, indent=1))
print("c31hpair renders ->", od)
