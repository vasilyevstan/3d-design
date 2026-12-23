"""N9 publish: replace Fuselage-1..4 mesh data in the repo blend (both scenes share the data) with V1b STLs (bed -> body RZ).
Keeps objects, transforms, materials (copied from the old mesh), smooth flags and modifiers. usage: -- STLDIR OUT.blend"""
import bpy, sys, math
from pathlib import Path
from mathutils import Matrix
a = sys.argv[sys.argv.index("--")+1:]; D = Path(a[0]); OUT = a[1]
RZ = Matrix.Rotation(-math.pi/4, 4, "Z")
TAB = bpy.data.scenes["Table (level set)"]; STD = bpy.data.scenes["Stand (take-off)"]
bpy.context.window.scene = TAB if bpy.context.window else None
seen = {}
for sc in (TAB, STD):
    for ob in sc.objects:
        b = ob.name.split(".")[0]
        if b in ("Fuselage-1", "Fuselage-2", "Fuselage-3", "Fuselage-4"): seen.setdefault(ob.data.name, []).append((sc.name, ob.name, b))
print("fuselage users", seen)
for dname, users in seen.items():
    n = users[0][2]; old = bpy.data.meshes[dname]
    bpy.ops.wm.stl_import(filepath=str(D/(n+".stl")))
    imp = bpy.context.selected_objects[0]; me = imp.data; me.transform(RZ)
    for m in old.materials: me.materials.append(m)
    sm = sum(p.use_smooth for p in old.polygons) > len(old.polygons)/2
    for p in me.polygons: p.use_smooth = sm
    nu = 0
    for ob in bpy.data.objects:
        if ob.data == old: ob.data = me; nu += 1
    bpy.data.objects.remove(imp); bpy.data.meshes.remove(old); me.name = dname
    print("replaced", dname, "users", nu, users, "faces", len(me.polygons), "mats", [m.name if m else None for m in me.materials], "smooth", sm, "maxX %.3f" % max(v.co.x for v in me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False, copy=False)
print("SAVED", OUT)
