"""c21 item 2 self-check: every roster object (newly visible cabin form) is a closed manifold mesh and intersects no
exterior body object by more than 0.01 mm^3 (exact boolean INTERSECT, bbox pre-filter).
  blender -b <blend> --factory-startup --python c21g2check.py -- <out.json> <roster.json>"""
import bpy, bmesh, sys, json, re
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as C
a = sys.argv[sys.argv.index("--") + 1:]
OUT, ROSTER = Path(a[0]).resolve(), json.loads(Path(a[1]).read_text())
EXC = re.compile(C.EXCLUDE_DEFAULT)
def walk(lc):   # evaluate the hidden cabin with its bevels: un-exclude the Interior collection for the check only
    if lc.collection.name.startswith("Interior"):
        lc.exclude = False; lc.hide_viewport = False; lc.collection.hide_viewport = False
        for o in lc.collection.objects: o.hide_viewport = False
    for ch in lc.children: walk(ch)
walk(bpy.context.view_layer.layer_collection); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def wbm(o):
    bm = bmesh.new()
    bm.from_object(o, dg)
    bm.transform(o.matrix_world); return bm


def bbox(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


body = [o for o in bpy.data.objects if o.type == "MESH" and not any(c.name.startswith("Interior") for c in o.users_collection)
        and not o.hide_render and not EXC.search(o.name) and o.name not in ROSTER]
res = {}; bad = []
for n in ROSTER:
    o = bpy.data.objects[n]; bm = wbm(o)
    nm = sum(1 for e in bm.edges if not e.is_manifold); vol = abs(bm.calc_volume()); bm.free()
    lo, hi = bbox(o); hits = []
    for b in body:
        blo, bhi = bbox(b)
        if any(lo[i] > bhi[i] or hi[i] < blo[i] for i in range(3)): continue
        tmp = bpy.data.objects.new("c21chk", o.data.copy()); tmp.matrix_world = o.matrix_world; bpy.context.scene.collection.objects.link(tmp)
        m = tmp.modifiers.new("x", "BOOLEAN"); m.operation = "INTERSECT"; m.solver = "EXACT"; m.object = b
        d2 = bpy.context.evaluated_depsgraph_get(); bm2 = bmesh.new(); bm2.from_object(tmp, d2); bm2.transform(tmp.matrix_world)
        v = abs(bm2.calc_volume()) if len(bm2.faces) else 0.0; bm2.free()
        me = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
        if v > 0.01: hits.append((b.name, round(v, 4)))
    res[n] = {"non_manifold_edges": nm, "volume": round(vol, 3), "intersections_gt_0.01": hits}
    ok = nm == 0 and not hits
    if not ok: bad.append(n)
    print(f"CHK {n}: non-manifold {nm} vol {vol:.2f} intersections {hits} -> {'ok' if ok else 'KEEP HIDDEN'}")
res["_keep_hidden"] = bad
OUT.write_text(json.dumps(res, indent=1))
print("CHK keep hidden:", bad)
