"""c13 roster hash: per object transform, materials, visibility, evaluated vertices (exact float32 bytes), loop order, faces,
corner normals (rounded 1e-6), material. Optional control: shift one object's mesh by +dx in x before hashing.
  blender -b <blend> --python c13hash.py -- <out.json> [object dx]"""
import bpy, sys, json, hashlib
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]
hx = lambda b: hashlib.sha256(b).hexdigest()[:16]
if len(a) > 2:
    o = bpy.data.objects[a[1]]; o.data = o.data.copy()
    for v in o.data.vertices: v.co.x += float(a[2])
    o.data.update()
dg = bpy.context.evaluated_depsgraph_get(); H = {}
for o in bpy.context.scene.objects:
    h = {"transform": hx(np.array(o.matrix_world, dtype=np.float64).tobytes()),
         "materials": hx(repr([(sl.material.name, [round(c, 6) for c in sl.material.diffuse_color]) if sl.material else None
                               for sl in o.material_slots]).encode()),
         "visibility": hx(repr((bool(o.hide_render), bool(o.hide_viewport), sorted(c.name for c in o.users_collection))).encode())}
    if o.type == "MESH":
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
        vi = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", vi)
        ls = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get("loop_start", ls)
        cn = np.array([c.vector[:] for c in me.corner_normals], dtype=np.float64).reshape(-1)
        h["verts"] = hx(co.tobytes()); h["faces"] = hx(vi.tobytes() + ls.tobytes())
        h["normals"] = hx(np.round(cn, 6).tobytes())
        h["material"] = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else None
        h["nv"] = len(me.vertices); e.to_mesh_clear()
    H[o.name] = h
json.dump({"control": a[1:], "hashes": H}, open(out, "w"), indent=0)
