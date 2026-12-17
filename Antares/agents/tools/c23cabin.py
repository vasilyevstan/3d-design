"""c23 I1 (dispute-c23 ruling 1) gate: 'Rear bench back' welded multi-use edges = 0 on its evaluated export (scripts/check_mesh,
as the packet's topology stage) and its vertex set hash (base mesh, world, rounded 1e-6) equal to the reference's.
  blender -b <blend> --factory-startup --python c23cabin.py -- <out.json> [beauty]
'beauty' = control: triangulate every n-gon of the object (BEAUTY) in memory first."""
import bpy, bmesh, sys, struct, json, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from check_mesh import check
a = sys.argv[sys.argv.index("--") + 1:]; out = Path(a[0]); o = bpy.data.objects["Rear bench back"]
if "beauty" in a[1:]:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(o.data); bm.free(); o.data.update()
W = o.matrix_world
vh = hashlib.sha256(json.dumps(sorted([round(c, 6) for c in (W @ v.co)] for v in o.data.vertices)).encode()).hexdigest()
dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
V = [W @ v.co for v in m.vertices]; buf = bytearray(80) + struct.pack("<I", len(m.loop_triangles))
for t in m.loop_triangles:
    p, q, r = (V[i] for i in t.vertices); buf += struct.pack("<12fH", 0, 0, 0, *p, *q, *r, 0)
e.to_mesh_clear(); stl = out.with_suffix(".stl"); stl.write_bytes(buf); r = check(stl); stl.unlink()
res = {"check": list(r), "multi": r[2], "verts": len(o.data.vertices), "vertex_set_sha256": vh, "pass_multi": r[2] == 0}
print("C23CABIN multi %d (%s) verts %d vset %s" % (r[2], "PASS" if r[2] == 0 else "FAIL", len(o.data.vertices), vh[:16]))
out.write_text(json.dumps(res, indent=1))
