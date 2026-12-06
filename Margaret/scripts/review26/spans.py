import bpy, bmesh, os, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B = os.environ.get("MARGARET_OUT", "yacht-build/v7t")
bpy.ops.wm.read_factory_settings(use_empty=True)
trees = []
for n in ["Upper_white", "Upper_ink", "Window_ink", "Upper_teak"]:
    bpy.ops.wm.stl_import(filepath=os.path.join(B, n+".stl"))
    o = bpy.context.selected_objects[0]; bm = bmesh.new(); bm.from_mesh(o.data); trees.append(BVHTree.FromBMesh(bm))
zmin = min(v.co.z for o in bpy.data.objects for v in o.data.vertices)
up = Vector((0, 0, 1))
def first(o):
    best = None
    for t in trees:
        loc, n, i, d = t.ray_cast(o, up, 60)
        if loc is not None and (best is None or d < best): best = d
    return best
def thick(z0):
    # thickness of the solid starting at z0 going up (union over parts)
    z = z0; 
    for _ in range(20):
        nxt = None
        for t in trees:
            loc, n, i, d = t.ray_cast(Vector((X, Y, z+1e-4)), up, 30)
            if loc is not None and n.z > 0 and (nxt is None or d < nxt): nxt = d   # exit face
        if nxt is None: return None
        z = z+1e-4+nxt
        # re-enter immediately (coincident colour part)?
        ent = None
        for t in trees:
            loc, n, i, d = t.ray_cast(Vector((X, Y, z-1e-3)), up, 0.03)
            if loc is not None and n.z < 0: ent = d
        if ent is None: return z-z0
    return z-z0
out = {}
for X in range(-90, 96, 10):
    row = []
    for k in range(0, 61):
        Y = k*0.5
        d = first(Vector((X, Y, zmin+0.3)))
        if d is None: row.append(None); continue
        zc = zmin+0.3+d; row.append((Y, round(zc-zmin, 2), round(thick(zc) or -1, 2)))
    # free span: consecutive y where ceiling > 4 mm above the seam and the ceiling is thin
    runs, cur = [], []
    for r in row:
        if r and r[1] > 4.0 and 0 < r[2] < 1.3: cur.append(r[0])
        else:
            if cur: runs.append((cur[0], cur[-1])); cur = []
    if cur: runs.append((cur[0], cur[-1]))
    edge = max((r[0] for r in row if r), default=0)
    out[X] = {"half_width": edge, "thin_runs_y": runs, "centre": row[0]}
for X, v in out.items(): print("SPAN", X, v)
