"""N11 PUBLISH AirbusA380.blend (N11 kit-b16: f139c fore + T3o aft + N10 stabs, gear d9 prod, stand b10 s3c; copied from the N10 chain). Was: PUBLISH AirbusA380.blend (kit-b15G; no display floor, no lights; Workbench in the repo views AMS look; opens in the Stand scene). Was: FINAL (copy of b14-r9d build_display.py + source_path/source_sha256 custom properties on every object) AMS display blend, step 2 (Blender -b --factory-startup -P build_display.py -- display-inputs.json).
Two scenes: 'Stand' (f136j aircraft at the S-AXIS pitch on the b10 s2c stand, r9/d bogies on their +4.0 stops at the pin-seat solved
seats) and 'Table' (pitch 0, bogies flat, all 22 tyres down, no stand). Kit objects (one per STL per scene; the two scenes share the
mesh of a part that is posed differently) and the five owner cameras; nothing else (no floor, no lights, no helper meshes).
Kit materials are named per AMS slot. Orphans purged, relative paths."""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
OUT = CFG["out_blend"]
R = CFG["R"]

bpy.ops.wm.read_factory_settings(use_empty=True)
for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.worlds,
          bpy.data.collections, bpy.data.images, bpy.data.node_groups, bpy.data.textures):
    for idb in list(c):
        c.remove(idb)
for s in list(bpy.data.scenes)[1:]:
    bpy.data.scenes.remove(s)
SC = {"Stand": bpy.data.scenes[0]}
SC["Stand"].name = "Stand"
SC["Table"] = bpy.data.scenes.new("Table")


def lin(hx):
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


MAT = {}
for m in CFG["materials"]:
    mt = bpy.data.materials.new(m["name"])
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(m["hex"])
    b.inputs["Roughness"].default_value = m["roughness"]
    mt.diffuse_color = lin(m["hex"])
    mt.roughness = m["roughness"]
    mt["ams_slot"] = m["slot"]; mt["hex"] = m["hex"]; mt["filament"] = "Bambu PLA Basic"
    MAT[m["name"]] = mt

COLL = {}


def coll(scene, name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        SC[scene].collection.children.link(c)
        COLL[name] = c
    return COLL[name]


MESH = {}


def mesh_for(o):
    key = o["stl"]
    if key in MESH:
        return MESH[key]
    vl = SC["Stand"].view_layers[0]
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=os.path.join(R, key))
    new = [x for x in bpy.data.objects if x not in before]
    assert len(new) == 1, (key, new)
    me = new[0].data
    bpy.data.objects.remove(new[0], do_unlink=True)
    me.name = o["mesh"]
    me.materials.clear()
    me.materials.append(MAT[o["material"]])
    me["stl"] = key; me["sha256"] = o["sha256"]; me["stl_facets"] = o["stl_facets"]
    MESH[key] = me
    return me


for o in CFG["objects"]:
    me = mesh_for(o)
    ob = bpy.data.objects.new(o["object"], me)
    ob.matrix_world = Matrix(o["matrix_world"])
    ob["part"] = o["part"]; ob["kit_group"] = o["group"]; ob["ams_colour"] = o["colour"]; ob["stl"] = o["stl"]
    ob["kit"] = True
    ob["source_path"] = o["source_path"]; ob["source_sha256"] = o["source_sha256"]
    coll(o["scene"], "%s %s" % (o["scene"], CFG["collections"][o["group"]])).objects.link(ob)

# world: only the Workbench background colour of the repo views (no lights, no floor)
W = CFG["world"]
w = bpy.data.worlds.new(W["name"]); w.color = W["color"]

for c in CFG["cameras"]:
    cd = bpy.data.cameras.new(c["name"])
    if c["type"] == "ORTHO":
        cd.type = "ORTHO"; cd.ortho_scale = c["ortho_scale"]
    else:
        cd.type = "PERSP"; cd.lens = c["lens"]
    cd.sensor_fit = "AUTO"; cd.clip_start = 1; cd.clip_end = 20000
    cd.shift_x, cd.shift_y = c["shift"]
    co = bpy.data.objects.new(c["name"], cd)
    co.location = Vector(c["location"])
    co.rotation_euler = [math.radians(a) for a in c["rotation_euler_deg"]]
    co["res"] = c["res"]; co["render_file"] = c["file"]; co["view"] = c["key"]
    co["source_path"] = c["source_path"]; co["source_sha256"] = c["source_sha256"]; co["kit"] = False
    coll(c["scene"], "%s cameras" % c["scene"]).objects.link(co)

RD = CFG["render"]
for name, s in SC.items():
    s.world = w
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.render_aa = RD["aa"]
    sh = s.display.shading
    sh.light = "STUDIO"; sh.studio_light = RD["studio_light"]; sh.color_type = "MATERIAL"
    sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False; sh.show_specular_highlight = True
    s.view_settings.view_transform = RD["view_transform"]; s.view_settings.look = "None"; s.view_settings.exposure = 0.0
    s.render.film_transparent = False
    cam0 = [c for c in CFG["cameras"] if c["scene"] == name][0]
    s.camera = bpy.data.objects[cam0["name"]]
    s.render.resolution_x, s.render.resolution_y = cam0["res"]; s.render.resolution_percentage = 100
    s.render.filepath = "//render-%s-" % name.lower()
    s.unit_settings.system = "METRIC"; s.unit_settings.length_unit = "MILLIMETERS"; s.unit_settings.scale_length = 0.001
    s["pitch_world"] = CFG["pitch_world"] if name == "Stand" else 0.0
    for vl in s.view_layers:
        for ob in s.objects:
            ob.hide_set(False, view_layer=vl)

for ob in bpy.data.objects:
    ob.hide_viewport = False; ob.hide_render = False; ob.hide_select = False
for c in bpy.data.collections:
    c.hide_viewport = False; c.hide_render = False

for i in range(3):
    n = bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    print("PURGED", n, flush=True)
if len(bpy.data.images):
    bpy.ops.file.pack_all()
try:
    bpy.ops.file.make_paths_relative()
except Exception as e:
    print("make_paths_relative:", e)
for win in bpy.context.window_manager.windows:
    win.scene = SC[CFG["active_scene"]]
print("WINDOWS", len(bpy.context.window_manager.windows), [w.scene.name for w in bpy.context.window_manager.windows], "context scene", bpy.context.scene.name, flush=True)
bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backup next to the deliverable
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=True)
print("SAVED", OUT, "objects", len(bpy.data.objects), "meshes", len(bpy.data.meshes), "materials", [m.name for m in bpy.data.materials], flush=True)
