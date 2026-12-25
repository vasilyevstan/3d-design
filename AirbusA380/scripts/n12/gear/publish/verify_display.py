"""N11 PUBLISH (G-BLEND-CLEAN; N11 adds: the material set must be exactly the kit AMS materials, and every kit object's source_path /
source_sha256 custom properties must equal the verified kit list). Was N10 PUBLISH (no floor, no lights: any non-kit mesh/light is outside; also checks the Workbench AMS look and that the file opens in the Stand scene). Was: B14-r9d AMS display blend, step 3 (Blender -b N10-display.blend -P verify_display.py -- display-inputs.json verify-blend.json geo.npz).
Reopened headless: scenes, collections, objects (type, scene, visibility, vertex and tri counts, materials, matrix), materials,
orphan data-blocks, images and libraries; objects outside the kit list (the only allowed non-kit mesh is the named 'Display floor':
its geometry, material, location and scenes are checked against display-inputs.json and it is kept out of the kit tri totals); tri and vertex counts against the STLs (facets minus the triangles Blender's STL importer drops:
exact-repeat degenerate and duplicate, counted independently by mk_display_inputs.py); the world-space
Table tyres and Stand hang tyres go to geo.npz for verify_display_post.py (22 tyres down, theta_w from the blend)."""
import bpy, json, sys
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
CFG = json.load(open(A[0]))
EXP = {o["object"]: o for o in CFG["objects"]}
CAMS = {c["name"]: c for c in CFG["cameras"]}
LIGHTS = {l["name"] for l in CFG["lights"]}
FLOOR = {f["name"]: f for f in CFG["floor"]["objects"]}
rep = dict(file=bpy.data.filepath, blender=bpy.app.version_string, scenes=[], objects=[], materials=[], problems=[])
P = rep["problems"]

for sc in bpy.data.scenes:
    vl = sc.view_layers[0]
    rep["scenes"].append(dict(name=sc.name, camera=sc.camera.name if sc.camera else None, engine=sc.render.engine,
                              samples=sc.eevee.taa_render_samples, view_transform=sc.view_settings.view_transform,
                              res=[sc.render.resolution_x, sc.render.resolution_y], world=sc.world.name if sc.world else None,
                              filepath=sc.render.filepath, collections=[c.name for c in sc.collection.children_recursive],
                              n_objects=len(sc.objects), n_mesh=sum(1 for o in sc.objects if o.type == "MESH"),
                              cameras=sorted(o.name for o in sc.objects if o.type == "CAMERA"),
                              lights=sorted(o.name for o in sc.objects if o.type == "LIGHT"),
                              hidden=[o.name for o in sc.objects if not o.visible_get(view_layer=vl)],
                              excluded_collections=[lc.name for lc in vl.layer_collection.children if lc.exclude or lc.hide_viewport]))

geo = {}
outside = []
floor_rep = []
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    d = dict(name=ob.name, type=ob.type, data=ob.data.name if ob.data else None, scenes=[s.name for s in ob.users_scene],
             collections=[c.name for c in ob.users_collection], hide_viewport=ob.hide_viewport, hide_render=ob.hide_render)
    if ob.type == "MESH":
        me = ob.data
        me.calc_loop_triangles()
        d.update(verts=len(me.vertices), tris=len(me.loop_triangles), polys=len(me.polygons),
                 materials=[m.name for m in me.materials if m], mesh_users=me.users)
        e = EXP.get(ob.name)
        if e is None and ob.name in FLOOR:
            fo = FLOOR[ob.name]
            v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
            M = np.array(ob.matrix_basis)
            fl = dict(name=ob.name, scenes=d["scenes"], collections=d["collections"], verts=len(me.vertices), polys=len(me.polygons),
                      tris=len(me.loop_triangles), materials=d["materials"], kit=ob.get("kit"), location=[round(x, 6) for x in ob.location],
                      matrix_is_translation=bool(np.abs(M[:3, :3] - np.eye(3)).max() < 1e-9),
                      verts_local_match=bool(np.abs(np.sort(v, axis=0) - np.sort(np.array(CFG["floor"]["verts_local"], float), axis=0)).max() < 1e-6))
            fl["ok"] = (fl["scenes"] == fo["scenes"] and fl["collections"] == [fo["collection"]] and fl["verts"] == 4 and fl["polys"] == 1
                        and fl["materials"] == [CFG["floor"]["material"]["name"]] and fl["kit"] is False and fl["matrix_is_translation"]
                        and fl["verts_local_match"] and max(abs(a - b) for a, b in zip(ob.location, fo["location"])) < 1e-6)
            floor_rep.append(fl)
            if not fl["ok"]:
                P.append("display floor %s not as specified: %s" % (ob.name, fl))
        elif e is None:
            outside.append(ob.name)
        else:
            d.update(stl=e["stl"], stl_facets=e["stl_facets"], stl_degenerate=e["degenerate"], stl_duplicate=e["duplicate"],
                     tris_expected=e["tris_expected"], verts_expected=e["verts_expected"],
                     tri_match=len(me.loop_triangles) == e["tris_expected"] and len(me.polygons) == e["tris_expected"],
                     vert_match=len(me.vertices) == e["verts_expected"],
                     scene_ok=d["scenes"] == [e["scene"]], material_ok=d["materials"] == [e["material"]],
                     matrix_maxdiff=float(np.abs(np.array(ob.matrix_basis) - np.array(e["matrix_world"])).max()))
            d.update(source_ok=ob.get("source_path") == e["source_path"] and ob.get("source_sha256") == e["source_sha256"])
            if not d["source_ok"]:
                P.append("source sha/path %s %s %s != kit list %s" % (ob.name, ob.get("source_path"), ob.get("source_sha256"), e["source_sha256"]))
            if not d["tri_match"]:
                P.append("tri count %s %d (polys %d) != STL %d - degenerate %d - duplicate %d = %d" % (
                    ob.name, len(me.loop_triangles), len(me.polygons), e["stl_facets"], e["degenerate"], e["duplicate"], e["tris_expected"]))
            if not d["vert_match"]: P.append("vert count %s %d != STL welded %d" % (ob.name, len(me.vertices), e["verts_expected"]))
            if not d["scene_ok"]: P.append("scene %s %s != %s" % (ob.name, d["scenes"], e["scene"]))
            if not d["material_ok"]: P.append("material %s %s" % (ob.name, d["materials"]))
            if d["matrix_maxdiff"] > 1e-4: P.append("matrix %s diff %.2e" % (ob.name, d["matrix_maxdiff"]))
            tag = None
            if e["scene"] == "Table" and e["colour"] == "charcoal" and e["group"] == "gear":
                tag = "table"
            if e["scene"] == "Stand" and e["colour"] == "charcoal" and "bogie" in e["part"]:
                tag = "hang"
            if e["group"] == "stand":
                tag = "stand"
            if tag:
                v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
                M = np.array(ob.matrix_basis); v = v @ M[:3, :3].T + M[:3, 3]
                f = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", f)
                geo["%s|%s|v" % (tag, e["part"])] = v; geo["%s|%s|f" % (tag, e["part"])] = f.reshape(-1, 3)
    elif ob.type == "CAMERA":
        c = ob.data
        d.update(cam_type=c.type, lens=c.lens, ortho_scale=c.ortho_scale, shift=[c.shift_x, c.shift_y], location=list(ob.location),
                 res=list(ob.get("res", [])))
        if ob.name not in CAMS:
            outside.append(ob.name)
    elif ob.type == "LIGHT":
        d.update(light=ob.data.type, energy=ob.data.energy)
        if ob.name not in LIGHTS:
            outside.append(ob.name)
    else:
        outside.append(ob.name)
    if ob.parent or len(ob.constraints):
        P.append("parent/constraint on %s (matrix_basis != world)" % ob.name)
    if ob.hide_viewport or ob.hide_render:
        P.append("hidden object %s" % ob.name)
    if not ob.users_scene:
        P.append("object in no scene %s" % ob.name)
    rep["objects"].append(d)
missing = sorted(set(EXP) - {o.name for o in bpy.data.objects}) + sorted(set(CAMS) - {o.name for o in bpy.data.objects}) \
    + sorted(LIGHTS - {o.name for o in bpy.data.objects}) + sorted(set(FLOOR) - {o.name for o in bpy.data.objects})
for s in rep["scenes"]:
    if s["hidden"]: P.append("scene %s hidden objects %s" % (s["name"], s["hidden"]))
    if s["excluded_collections"]: P.append("scene %s excluded/hidden collections %s" % (s["name"], s["excluded_collections"]))
if outside: P.append("objects outside the kit list: %s" % outside)
if missing: P.append("kit objects missing: %s" % missing)

for m in bpy.data.materials:
    rep["materials"].append(dict(name=m.name, users=m.users, slot=m.get("ams_slot"), hex=m.get("hex"),
                                 base_color=list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value) if m.node_tree else None))
want = sorted(m["name"] for m in CFG["materials"])
have = sorted(m.name for m in bpy.data.materials)
rep["material_set"] = dict(expected=want, found=have, n=len(have), ok=have == want and all(n.startswith("AMS") for n in have))
if not rep["material_set"]["ok"]:
    P.append("material set %d %s != kit AMS set %d %s" % (len(have), have, len(want), want))
orph, idcount = [], {}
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
    idcount[attr] = len(items)
    for i in items:
        if i.users == 0 or (i.users == 1 and i.use_fake_user):
            orph.append("%s:%s (users %d fake %s)" % (attr, i.name, i.users, i.use_fake_user))
if orph: P.append("orphan data-blocks: %s" % orph)
rep.update(id_counts=idcount, orphans=orph, outside=outside, floor=floor_rep, missing=missing, images=len(bpy.data.images), libraries=len(bpy.data.libraries),
           n_mesh_objects=sum(1 for o in bpy.data.objects if o.type == "MESH"), n_meshes=len(bpy.data.meshes),
           kit_objects_expected=len(EXP), tri_mismatch=[o["name"] for o in rep["objects"] if o.get("tri_match") is False],
           total_tris={s: sum(o["tris"] for o in rep["objects"] if o["type"] == "MESH" and o["name"] in EXP and o["scenes"] == [s]) for s in ("Stand", "Table")},
           kit_mesh_objects={s: sum(1 for o in rep["objects"] if o["type"] == "MESH" and o["name"] in EXP and o["scenes"] == [s]) for s in ("Stand", "Table")},
           total_stl_facets={s: sum(e["stl_facets"] for e in EXP.values() if e["scene"] == s) for s in ("Stand", "Table")},
           total_stl_dropped={s: sum(e["degenerate"] + e["duplicate"] for e in EXP.values() if e["scene"] == s) for s in ("Stand", "Table")},
           vert_mismatch=[o["name"] for o in rep["objects"] if o.get("vert_match") is False],
           source_mismatch=[o["name"] for o in rep["objects"] if o.get("source_ok") is False])
# matrices are read as matrix_basis (no parents/constraints, checked): the runtime matrix_world of objects in the
# non-active scene is not evaluated on a headless load
# publish: the file must open in the Stand scene (window scene + context scene), every scene Workbench in the AMS look
wins = [w.scene.name for w in bpy.context.window_manager.windows]
rep["window_scenes"] = wins; rep["context_scene"] = bpy.context.scene.name
if bpy.context.scene.name != CFG.get("active_scene", "Stand") or any(s != CFG.get("active_scene", "Stand") for s in wins):
    P.append("active scene %s windows %s != %s" % (bpy.context.scene.name, wins, CFG.get("active_scene", "Stand")))
for s in bpy.data.scenes:
    sh = s.display.shading
    look = (s.render.engine, sh.color_type, sh.light, sh.studio_light, sh.show_shadows, sh.show_cavity, s.view_settings.view_transform)
    if look != ("BLENDER_WORKBENCH", "MATERIAL", "STUDIO", CFG["render"]["studio_light"], False, True, CFG["render"]["view_transform"]):
        P.append("scene %s render look %s" % (s.name, look))
if sorted(s.name for s in bpy.data.scenes) != ["Stand", "Table"]:
    P.append("scenes %s" % [s.name for s in bpy.data.scenes])
json.dump(rep, open(A[1], "w"), indent=1)
np.savez_compressed(A[2], **geo)
print("VERIFY scenes", [s["name"] for s in rep["scenes"]], "objects", len(bpy.data.objects), "mesh", rep["n_mesh_objects"], "outside", len(outside),
      "display floor", [(f["name"], f["scenes"], f["ok"]) for f in floor_rep],
      "orphans", len(orph), "tri mismatches", len(rep["tri_mismatch"]), "problems", len(P), flush=True)
for p in P:
    print("PROBLEM", p, flush=True)
