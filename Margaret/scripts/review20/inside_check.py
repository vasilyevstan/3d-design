import bpy, bmesh, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d = os.environ["STAND_DIR"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=os.path.join(d, "Stand.stl"))
o = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(o.data)
nm = sum(1 for e in bm.edges if not e.is_manifold)
print("NONMANIFOLD", nm, "verts", len(bm.verts))
t = BVHTree.FromBMesh(bm)
dirs = [Vector(v).normalized() for v in [(0.123, 0.981, 0.149), (0.7, -0.3, 0.64), (-0.21, 0.33, -0.92), (0.91, 0.17, -0.37), (-0.6, -0.7, 0.39)]]
def par(p, D):
    o_, k = Vector(p), 0
    while True:
        h = t.ray_cast(o_, D)
        if h[0] is None: return k % 2
        k += 1; o_ = h[0]+D*1e-4
for p in [(-13.326, 0.25, -12.37), (-12.127, -1.694, -12.698)]:
    print("PT", p, [par(p, D) for D in dirs])
