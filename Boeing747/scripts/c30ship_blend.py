"""C30: shipped-kit .blend for present.py. Opens the run base .blend (C29 build frame), replaces every mesh with the shipped kit STL
(kit frame = build frame x S about the origin, so meshes are scaled by 1/S), keeps materials/collections/cameras, saves RUN/Boeing747.blend.
usage: Blender -b BASE.blend --python-exit-code 1 -P c30ship_blend.py -- RUN"""
import bpy, sys
from pathlib import Path
S = 1.766575
run = Path(sys.argv[sys.argv.index("--") + 1])
cols = {c.name: c for c in bpy.context.scene.collection.children}
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.users_collection and o.users_collection[0].name in cols:
        bpy.data.objects.remove(o, do_unlink=True)
n = 0
for p in sorted((run / "stl").glob("*.stl")):
    stem = p.stem; mat = stem.rsplit("_", 1)[1]
    if stem.startswith("Fuselage"): cn = "Fuselage"
    else: cn = next(c for c in sorted(cols, key=len, reverse=True) if stem.startswith(c + "_") or stem == c)
    bpy.ops.wm.stl_import(filepath=str(p)); o = bpy.context.selected_objects[0]; o.name = stem
    for v in o.data.vertices: v.co /= S
    for c in o.users_collection: c.objects.unlink(o)
    cols[cn].objects.link(o)
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials[mat]); n += 1
print("SHIP_BLEND", n, "objects from", run / "stl")
bpy.ops.wm.save_as_mainfile(filepath=str(run / "Boeing747.blend"))
