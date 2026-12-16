"""Per-object hashes (rear.py worker convention: transform, materials, visibility, modifiers, evaluated mesh, material, tris).
Optional control: shift one object's mesh vertices by +0.05 in y (in memory) before hashing."""
import bpy, sys, json, hashlib, re
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; out, pert = a[0], (a[1] if len(a) > 1 else "")
hx = lambda b: hashlib.sha256(b).hexdigest()[:16]
if pert:
    o = bpy.data.objects[pert]; assert o.type == "MESH"
    o.data = o.data.copy()
    for v in o.data.vertices:
        v.co.y += 0.05
    o.data.update()
dg = bpy.context.evaluated_depsgraph_get(); H = {}
for o in bpy.context.scene.objects:
    h = {"transform": hx(repr([round(x, 6) for r in o.matrix_world for x in r]).encode()),
         "materials": hx(repr([(sl.material.name, [round(c, 5) for c in sl.material.diffuse_color]) if sl.material
                               else None for sl in o.material_slots]).encode()),
         "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport), sorted(c.name for c in o.users_collection))).encode()),
         "modifiers": len(getattr(o, "modifiers", []))}
    if o.type == "MESH":
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
        vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        h["mesh"] = hx(np.round(co.reshape(-1, 3), 5).tobytes() + vi.tobytes())
        h["material"] = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else None
        h["tris"] = len(me.loop_triangles); e.to_mesh_clear()
    H[o.name] = h
json.dump({"perturbed": pert, "hashes": H}, open(out, "w"), indent=0)
