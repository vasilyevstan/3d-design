"""N11 G-VIS before/after renders (Blender -b --factory-startup baseline/AirbusA380.blend -P swap_render.py -- OUT SRC NAMES CAM ...).
Opens the published N10 blend in memory (never saved), replaces the mesh data of every kit mesh whose me["stl"] is
.../stl/body/<name>.stl for <name> in NAMES (comma list, '-' = none) by the STL SRC/stl/body/<name>.stl imported exactly as
publish/build_display.py does (bpy.ops.wm.stl_import, default options, same material list); object matrices are kept.
Then runs the published render_views.py (copied next to this script) for the cameras CAM ... into OUT.
Writes OUT/swap.json: swapped meshes (old/new sha256) and, per swapped object, the world bbox centre (for the mm2 conversion)."""
import bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT, SRC, NAMES, CAMS = Path(A[0]), Path(A[1]), [n.split("=")[0] for n in A[2].split(",") if n and n != "-"], A[3:]
OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

rec = dict(src=str(SRC), names=NAMES, meshes=[], objects=[])
done = set()
for me in list(bpy.data.meshes):
    key = me.get("stl", ""); MAP = dict(x.split("=") for x in A[2].split(",") if "=" in x)
    nm = Path(key).stem
    if nm not in MAP:
        continue
    f = Path(MAP[nm])
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(f))
    new = [x for x in bpy.data.objects if x not in before]
    assert len(new) == 1, (f, new)
    nme = new[0].data
    bpy.data.objects.remove(new[0], do_unlink=True)
    nme.materials.clear()
    for m in me.materials:
        nme.materials.append(m)
    users = [o for o in bpy.data.objects if o.data == me]
    for o in users:
        o.data = nme
        M = o.matrix_world
        bb = [M @ Vector(c) for c in o.bound_box]
        ctr = sum(bb, Vector()) / 8
        rec["objects"].append(dict(object=o.name, scene=[s.name for s in o.users_scene], stl=nm, centre=list(ctr),
                                   scale=list(M.to_scale())))
    rec["meshes"].append(dict(name=nm, old_stl=key, old_sha256=me.get("sha256", ""), new=str(f), new_sha256=sha(f),
                              users=[o.name for o in users]))
    done.add(nm)
missing = sorted(set(NAMES) - done)
rec["missing"] = missing
assert not missing, missing
(OUT / "swap.json").write_text(json.dumps(rec, indent=1))
print("SWAP %d meshes from %s" % (len(done), SRC), flush=True)

RV = HERE / "render_views.py"
sys.argv = [sys.argv[0], "--", str(OUT)] + CAMS
exec(compile(RV.read_text(), str(RV), "exec"), {"__name__": "__main__", "__file__": str(RV)})
