"""c15 R4 validity: non-manifold edges, degenerate faces and self-intersecting triangle pairs for the named objects.
  blender -b <blend> --python c15valid.py -- "<name>,<name>,..." """
import bpy, sys, bmesh
from mathutils.bvhtree import BVHTree
names = sys.argv[sys.argv.index("--") + 1].split(",")
for n in names:
    o = bpy.data.objects[n]; bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold); deg = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    T = [[v.index for v in f.verts] for f in bm.faces]; V = [v.co.copy() for v in bm.verts]
    bv = BVHTree.FromPolygons(V, T, epsilon=0.0)
    si = sum(1 for i, j in bv.overlap(bv) if i < j and not (set(T[i]) & set(T[j])))
    print("C15VALID %-26s nonmanifold %d degenerate %d SI %d" % (n, nm, deg, si))
