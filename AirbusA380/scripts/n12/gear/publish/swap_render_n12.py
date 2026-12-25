"""N12 G-VIS before/after renders on the N12 display blend (BL -b AirbusA380.blend --factory-startup -P swap_render_n12.py -- OUT SRC NAMES CAM ...).
Copied from the N11 G-VIS swap_render.py (n11/gear/renders/scripts). Opens the N12 blend in memory (never saved). Every gear kit object whose
body-frame stem (part 'WR-bogie-A-alloy' -> 'WR-bogie-A__hang__alloy' in Stand / '__table__' in Table, fixed parts '__fixed__') is in NAMES
(comma list) gets its mesh data replaced by SRC/stl/body/<stem>.stl, imported exactly as build_display.py does (bpy.ops.wm.stl_import, default
options, same material list). Object matrices are kept: the N12 display meshes are body-frame (kit rows registered onto the gear body STLs) and
the hang STLs of every gear round (r9e, d-chain, e1) are built at CAD HANG 4.0, so the swapped mesh takes the same N12 pose (stand pitch,
deposited hang, seat throw). Then runs render_views.py (next to this script) for the cameras CAM ... into OUT.
Writes OUT/swap.json: swapped meshes (old/new sha256) and, per swapped object, the world bbox centre (for the mm2 conversion)."""
import bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT, SRC, NAMES, CAMS = Path(A[0]), Path(A[1]), [n for n in A[2].split(",") if n and n != "-"], A[3:]
OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stem(ob):
    part = ob.get("part")
    if ob.type != "MESH" or ob.get("kit_group") != "gear" or not part:
        return None
    base, colour = part.rsplit("-", 1)
    sc = ob.users_scene[0].name
    ps = "fixed" if "bogie" not in base else ("hang" if sc == "Stand" else "table")
    return "%s__%s__%s" % (base, ps, colour)


rec = dict(src=str(SRC), names=NAMES, blend=bpy.data.filepath, meshes=[], objects=[])
cache = {}
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    nm = stem(ob)
    if nm is None or nm not in NAMES:
        continue
    if nm not in cache:
        f = SRC / "stl" / "body" / (nm + ".stl")
        before = set(bpy.data.objects)
        bpy.ops.wm.stl_import(filepath=str(f))
        new = [x for x in bpy.data.objects if x not in before]
        assert len(new) == 1, (f, new)
        nme = new[0].data
        bpy.data.objects.remove(new[0], do_unlink=True)
        nme.materials.clear()
        for m in ob.data.materials:
            nme.materials.append(m)
        cache[nm] = nme
        rec["meshes"].append(dict(name=nm, old_mesh=ob.data.name, old_stl=ob.data.get("stl", ""), old_sha256=ob.data.get("sha256", ""),
                                  new=str(f), new_sha256=sha(f), users=[]))
    ob.data = cache[nm]
    next(m for m in rec["meshes"] if m["name"] == nm)["users"].append(ob.name)
    M = ob.matrix_world
    bb = [M @ Vector(c) for c in ob.bound_box]
    ctr = sum(bb, Vector()) / 8
    rec["objects"].append(dict(object=ob.name, scene=[s.name for s in ob.users_scene], stl=nm, centre=list(ctr)))
missing = sorted(set(NAMES) - set(cache))
rec["missing"] = missing
assert not missing, missing
(OUT / "swap.json").write_text(json.dumps(rec, indent=1))
print("SWAP %d meshes (%d objects) from %s" % (len(cache), len(rec["objects"]), SRC), flush=True)

RV = HERE / "render_views.py"
sys.argv = [sys.argv[0], "--", str(OUT)] + CAMS
exec(compile(RV.read_text(), str(RV), "exec"), {"__name__": "__main__", "__file__": str(RV)})
