"""dispute7 §2 P-B coupon export (Blender worker): every body/accent mesh meeting a box, clipped to the box by an EXACT
boolean, one STL per object (wheel_slice_probe naming <group>--<colour>--<volume>.stl, colour by compare.palette_category).
  Blender -b <blend> -P c7d7slice.py -- <job.json>
job: {"out", "box": [x0, x1, y0, y1, z0, z1], "fin": null | {"min", "max", "like": object name},
      "free": null | {"site": [x, y, z], "inner": 0.3, "outer": 0.5}}
fin: control (a), a body-colour box added before clipping. free: control (b), every object minus the cube site +- outer, plus
the part inside the cube site +- inner (the site cut free with a (outer - inner) gap)."""
import bpy, bmesh, json, re, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as C

job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
out = Path(job["out"]); (out / "stl").mkdir(parents=True, exist_ok=True)
x0, x1, y0, y1, z0, z1 = job["box"]


def cube(name, lo, hi):
    vs = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]),
          (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.hide_render = True
    return ob


def world_copy(o, dg):
    ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev); me.transform(o.matrix_world)
    ob = bpy.data.objects.new("d7 " + o.name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def boolean(ob, cutter, op):
    m = ob.modifiers.new("d7", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = cutter
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); ev.to_mesh_clear(); ob.modifiers.remove(m)
    return bm


def meets(o):
    from mathutils import Vector
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (max(p.x for p in b) >= x0 and min(p.x for p in b) <= x1 and max(p.y for p in b) >= y0 and min(p.y for p in b) <= y1
            and max(p.z for p in b) >= z0 and min(p.z for p in b) <= z1)


dg = bpy.context.evaluated_depsgraph_get()
src = [o for o in sorted(bpy.context.scene.objects, key=lambda o: o.name)
       if o.type == "MESH" and not o.hide_render and meets(o) and "shadow" not in o.name.lower()
       and not any("not for print" in c.name.lower() for c in o.users_collection)]
clip = cube("d7 clip", (x0, y0, z0), (x1, y1, z1))
fin = None
if job.get("fin"):
    fin = cube("synthetic fin", job["fin"]["min"], job["fin"]["max"]); fin.hide_render = False
    fin.data.materials.append(bpy.data.objects[job["fin"]["like"]].material_slots[0].material)
    src.append(fin)
fr = job.get("free")
if fr:
    s = fr["site"]
    c_in = cube("d7 in", [v - fr["inner"] for v in s], [v + fr["inner"] for v in s])
    c_out = cube("d7 out", [v - fr["outer"] for v in s], [v + fr["outer"] for v in s])
res = {"objects": [], "box": job["box"]}
for o in src:
    m = o.material_slots[0].material if o.material_slots else None
    colour = C.palette_category(m.name if m else "") or "green"
    pieces = []
    w = world_copy(o, dg) if o is not fin else o
    bm = boolean(w, clip, "INTERSECT")
    if fr:
        tmp = bpy.data.meshes.new("d7 tmp"); bm.to_mesh(tmp); bm.free()
        t = bpy.data.objects.new("d7 tmp " + o.name, tmp); bpy.context.scene.collection.objects.link(t)
        pieces = [("out", boolean(t, c_out, "DIFFERENCE")), ("in", boolean(t, c_in, "INTERSECT"))]
    else:
        pieces = [("", bm)]
    for tag, b in pieces:
        bmesh.ops.triangulate(b, faces=b.faces)
        tris = [[tuple(v.co) for v in f.verts] for f in b.faces]; b.free()
        if not tris:
            continue
        vol = re.sub(r"[^A-Za-z0-9]+", "-", o.name + (" " + tag if tag else "")).strip("-")
        path = out / "stl" / f"d7--{colour}--{vol}.stl"
        with path.open("wb") as f:
            f.write(bytes(80) + struct.pack("<I", len(tris)))
            for t3 in tris:
                f.write(struct.pack("<12fH", 0, 0, 0, *t3[0], *t3[1], *t3[2], 0))
        res["objects"].append({"name": o.name + (" " + tag if tag else ""), "colour": colour, "file": str(path.relative_to(out)),
                               "faces": len(tris), "material": m.name if m else None})
(out / "export.json").write_text(json.dumps(res, indent=1))
print("exported", len(res["objects"]))
