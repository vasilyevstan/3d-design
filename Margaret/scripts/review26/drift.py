import bpy, bmesh, os, json
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    bpy.ops.wm.stl_import(filepath=p); o = bpy.context.selected_objects[0]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); return bm
SEAM = json.load(open("yacht-build/v7u/stats.json")).get("seam") or 2.5
out = {}
for n, zmax in (("Lower_blue", 99), ("Lower_white", 99), ("Lower_ink", 99), ("Upper_white", 4.6)):
    a = load("yacht-build/v7t/%s.stl" % n); b = load("yacht-build/v7u/%s.stl" % n)
    ta = BVHTree.FromBMesh(a); tb = BVHTree.FromBMesh(b)
    m = 0; where = None
    for bm, t in ((b, ta), (a, tb)):
        for v in bm.verts:
            if v.co.z > zmax: continue
            d = t.find_nearest(v.co)[3]
            if d > m: m, where = d, tuple(round(c, 2) for c in v.co)
    out[n] = (round(m, 4), where)
print("DRIFT", out)
