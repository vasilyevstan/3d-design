import bpy, bmesh, os, json
from mathutils import Vector
OUT = os.environ["MARGARET_OUT"]; ZS = [float(z) for z in os.environ.get("ZS", "1.0,2.0,3.0,3.9").split(",")]
names = ["Lower_blue", "Lower_white", "Lower_ink", "Upper_white", "Seam_ring"]
res = {}
for n in names:
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, n+".stl")); ob = bpy.context.selected_objects[0]
    for z in ZS:
        bm = bmesh.new(); bm.from_mesh(ob.data)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
        segs = [[list(e.verts[0].co.xy), list(e.verts[1].co.xy)] for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        res.setdefault(str(z), {})[n] = segs; bm.free()
json.dump(res, open(os.environ["SECT_JSON"], "w"))
