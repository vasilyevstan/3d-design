import bpy, sys, json, hashlib, numpy as np
OUT = sys.argv[sys.argv.index("--") + 1]
D = {}
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get("vertex_index", lv)
    h = hashlib.sha256(co.astype("<f8").tobytes()); h.update(lv.tobytes()); h.update(np.array(o.matrix_world).astype("<f8").tobytes())
    h.update(",".join(m.name for m in me.materials if m).encode()); D[o.name] = h.hexdigest()
rows = [dict(name=o.name, type=o.type, scene=sorted(s.name for s in o.users_scene), source_path=o.get("source_path"), source_sha256=o.get("source_sha256")) for o in bpy.data.objects]
json.dump(dict(digest=D, rows=rows), open(OUT, "w"))
