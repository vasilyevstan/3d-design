import bpy, bmesh, os, json
OUT = os.environ["MARGARET_OUT"]; XS = [float(x) for x in os.environ.get("XS", "20,70,-70").split(",")]
names = ["Lower_blue", "Lower_white", "Lower_ink", "Upper_white", "Upper_ink", "Upper_teak", "Seam_ring"]
res = {}
for n in [m for m in names if os.path.exists(os.path.join(OUT, m+".stl"))]:
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, n+".stl")); ob = bpy.context.selected_objects[0]
    for x in XS:
        bm = bmesh.new(); bm.from_mesh(ob.data)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
        res.setdefault(str(x), {})[n] = [[[e.verts[0].co.y, e.verts[0].co.z], [e.verts[1].co.y, e.verts[1].co.z]]
                                         for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        bm.free()
json.dump(res, open(os.environ["SECT_JSON"], "w"))
