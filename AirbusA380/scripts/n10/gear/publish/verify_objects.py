"""FINAL display blend object check (Blender -b --factory-startup N10-display.blend -P verify_objects.py -- objects-manifest.json objects-verify.json).
Reopened headless, against objects-manifest.json: every object listed (0 unlisted, 0 missing), type and scenes as listed, custom properties
source_path / source_sha256 present and equal to the manifest and to the file's sha256 now, tri counts = the manifest (= the STL facets minus the
facets Blender's STL importer drops), material as listed (kit = its AMS slot material), scenes exactly Stand + Table, 0 orphan data-blocks.
Then NEGATIVE CONTROLS in memory (nothing saved): a ghost mesh, an orphan mesh, a tampered source_sha256, a swapped material, a deleted tri,
an unlisted camera; each must make the check report a problem."""
import bpy, bmesh, hashlib, json, sys

A = sys.argv[sys.argv.index("--") + 1:]
OM = json.load(open(A[0]))
LIST = {o["name"]: o for o in OM["objects"]}
_sha = {}


def sha(p):
    if p not in _sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""):
                h.update(b)
        _sha[p] = h.hexdigest()
    return _sha[p]


def orphans():
    out = []
    for attr in dir(bpy.data):
        col = getattr(bpy.data, attr, None)
        if not isinstance(col, bpy.types.bpy_prop_collection) or attr in ("batch_remove", "user_map"):
            continue
        try:
            items = list(col)
        except Exception:
            continue
        if not items or not isinstance(items[0], bpy.types.ID):
            continue
        for i in items:
            if i.users == 0 or (i.users == 1 and i.use_fake_user):
                out.append("%s:%s" % (attr, i.name))
    return out


def check():
    P, rows = [], []
    if sorted(s.name for s in bpy.data.scenes) != ["Stand", "Table"]:
        P.append("scenes %s != Stand, Table" % [s.name for s in bpy.data.scenes])
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        e = LIST.get(ob.name)
        r = dict(name=ob.name, type=ob.type, scene=sorted(s.name for s in ob.users_scene), source_path=ob.get("source_path"),
                 source_sha256=ob.get("source_sha256"))
        if ob.type == "MESH":
            ob.data.calc_loop_triangles()
            r.update(tris=len(ob.data.loop_triangles), material=[m.name for m in ob.data.materials if m])
        else:
            r.update(tris=0, material=[])
        rows.append(r)
        if e is None:
            P.append("unlisted object %s (%s)" % (ob.name, ob.type)); continue
        if r["type"] != e["type"]: P.append("type %s %s != %s" % (ob.name, r["type"], e["type"]))
        if r["scene"] != sorted(e["scene"]): P.append("scene %s %s != %s" % (ob.name, r["scene"], e["scene"]))
        if r["source_path"] != e["source_file"] or r["source_sha256"] != e["source_sha256"]:
            P.append("source props %s %s %s != manifest" % (ob.name, r["source_path"], r["source_sha256"]))
        elif sha(e["source_file"]) != e["source_sha256"]:
            P.append("source file changed %s %s" % (ob.name, e["source_file"]))
        if r["tris"] != e["tris"]: P.append("tri count %s %d != manifest %d" % (ob.name, r["tris"], e["tris"]))
        if r["material"] != ([e["material"]] if e["material"] else []): P.append("material %s %s != %s" % (ob.name, r["material"], e["material"]))
    names = {o.name for o in bpy.data.objects}
    miss = sorted(set(LIST) - names)
    if miss: P.append("listed but missing %s" % miss)
    orph = orphans()
    if orph: P.append("orphans %s" % orph)
    return P, rows, orph, miss


P, rows, orph, miss = check()
kit = [r for r in rows if LIST.get(r["name"], {}).get("role") == "kit"]
rep = dict(file=bpy.data.filepath, blender=bpy.app.version_string, manifest=A[0], n_objects=len(rows), n_listed=len(LIST),
           unlisted=[r["name"] for r in rows if r["name"] not in LIST], missing=miss, orphans=orph,
           by_type={t: sum(1 for r in rows if r["type"] == t) for t in ("MESH", "CAMERA", "LIGHT")},
           kit_objects={s: sum(1 for r in kit if r["scene"] == [s]) for s in ("Stand", "Table")},
           non_kit=[r["name"] for r in rows if LIST.get(r["name"], {}).get("role") != "kit"],
           kit_tris={s: sum(r["tris"] for r in kit if r["scene"] == [s]) for s in ("Stand", "Table")},
           stl_facets={s: sum(LIST[r["name"]]["stl_facets"] for r in kit if r["scene"] == [s]) for s in ("Stand", "Table")},
           stl_dropped_by_importer={s: sum(LIST[r["name"]]["stl_dropped_by_importer"] for r in kit if r["scene"] == [s]) for s in ("Stand", "Table")},
           source_files_rehashed=len(_sha), problems=P, verdict="PASS" if not P else "FAIL", objects=rows)
print("VERIFY-OBJECTS", rep["verdict"], "objects", rep["n_objects"], "listed", rep["n_listed"], "unlisted", len(rep["unlisted"]), "missing", len(miss),
      "orphans", len(orph), "by type", rep["by_type"], "kit", rep["kit_objects"], "kit tris", rep["kit_tris"], "source files re-hashed", len(_sha), flush=True)
for p in P:
    print("PROBLEM", p, flush=True)

# negative controls (in memory only; the blend on disk is never saved here)
CT = []
st = bpy.data.scenes["Stand"]
kit0 = bpy.data.objects[kit[0]["name"]]


def ctl(name, plant, undo, expect):
    plant()
    p, *_ = check()
    hit = [x for x in p if expect in x]
    CT.append(dict(control=name, problems=len(p), caught=bool(hit), line=(hit[0][:160] if hit else None)))
    print("CONTROL %s: %s" % (name, ("caught -> NEGATIVE CONTROL OK (check fails as required): " + hit[0][:140]) if hit else "NOT CAUGHT"), flush=True)
    undo()


g = {}
ctl("ghost mesh", lambda: (g.__setitem__("o", bpy.data.objects.new("ghost", bpy.data.meshes.new("ghost"))), st.collection.objects.link(g["o"])),
    lambda: (bpy.data.meshes.remove(g["o"].data),), "unlisted object ghost")
ctl("orphan mesh", lambda: g.__setitem__("m", bpy.data.meshes.new("orphan-ctl")), lambda: bpy.data.meshes.remove(g["m"]), "orphans")
old = kit0["source_sha256"]
ctl("tampered source_sha256", lambda: kit0.__setitem__("source_sha256", "0" * 64), lambda: kit0.__setitem__("source_sha256", old), "source props")
mat0 = kit0.data.materials[0]
other = [m for m in bpy.data.materials if m != mat0][0]
ctl("swapped material", lambda: kit0.data.materials.__setitem__(0, other), lambda: kit0.data.materials.__setitem__(0, mat0), "material")


def deltri():
    bm = bmesh.new(); bm.from_mesh(kit0.data); bm.faces.ensure_lookup_table()
    g["bm_backup"] = kit0.data.copy()
    bmesh.ops.delete(bm, geom=[bm.faces[0]], context="FACES_ONLY"); bm.to_mesh(kit0.data); bm.free()


def undel():
    bm = bmesh.new(); bm.from_mesh(g["bm_backup"]); bm.to_mesh(kit0.data); bm.free(); bpy.data.meshes.remove(g["bm_backup"])


ctl("deleted tri", deltri, undel, "tri count")
ctl("unlisted camera", lambda: (g.__setitem__("c", bpy.data.objects.new("cam-ctl", bpy.data.cameras.new("cam-ctl"))), st.collection.objects.link(g["c"])),
    lambda: bpy.data.cameras.remove(g["c"].data), "unlisted object cam-ctl")
p2, *_ = check()
rep["controls"] = CT
rep["controls_all_caught"] = all(c["caught"] for c in CT)
rep["clean_after_controls"] = not p2
print("CONTROLS all caught:", rep["controls_all_caught"], "| clean again after undo:", rep["clean_after_controls"], flush=True)
json.dump(rep, open(A[1], "w"), indent=1)
