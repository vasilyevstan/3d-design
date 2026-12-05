"""Render the transport sled (rev 24) with the delivered boat.  Does not save the blend.

Run: SLED_DIR=<dir with Sled.stl, Sled_rig.stl, sled.json> MARGARET_WORK=<render dir>
     blender -b <stage>/Margaret.blend -P sled_show.py
Writes sled-1.png (boat seated, band over the coachroof), sled-2.png (rig laid in), sled-3.png (empty sled),
sled-4.png (port profile: rig under the boat)."""
import bpy, os, json
from mathutils import Vector

SD, WORK = os.environ["SLED_DIR"], os.environ["MARGARET_WORK"]
os.makedirs(WORK, exist_ok=True)
sc = bpy.context.scene
J = json.load(open(os.path.join(SD, "sled.json")))
UP = Vector((0, 0, -J["seat_gap"]))          # sled was built 0.2 below the hull: show her resting on it
col = bpy.data.collections.new("Transport sled (separate print)"); sc.collection.children.link(col)
ink = bpy.data.objects["Upper_ink"].active_material
mast_mat = bpy.data.objects["Mast"].active_material


def imp(fn, name, mat, color):
    bpy.ops.wm.stl_import(filepath=os.path.join(SD, fn))
    o = bpy.context.selected_objects[0]; o.name = name
    for uc in list(o.users_collection):
        uc.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.clear(); o.data.materials.append(mat); o.color = color
    o.location = UP
    return o


sled = imp("Sled.stl", "Sled", ink, (0.06, 0.12, 0.28, 1))
rig = imp("Sled_rig.stl", "Sled_rig", mast_mat, (0.9, 0.9, 0.9, 1))
rub = bpy.data.materials.new("rubber"); rub.diffuse_color = (0.75, 0.35, 0.1, 1)
rub.use_nodes = True
rub.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.3, 0.08, 1)


def band(name, pts):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.7
    sp = cu.splines.new("POLY"); sp.points.add(len(pts)-1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); col.objects.link(o); o.data.materials.append(rub); o.location = UP
    return o


bands = [band("Band", J["band_pts_boat"])]
bands += [band("Keeper%d" % i, p) for i, p in enumerate(J["keeper_pts_boat"])]
RIGN = ("Mast", "Boom", "Furler", "Furler_ink", "Shrouds", "Preview_PaperSail", "Preview_PaperSail_marks", "Preview_Mainsheet_0")
boat = [o for c in sc.collection.children if c.name.startswith("Print") for o in c.all_objects]
camcol = bpy.data.collections.get("Cameras")


def cam(name, eye, target, scale):
    d = bpy.data.cameras.new(name); d.type = "ORTHO"; d.ortho_scale = scale; d.clip_start = 0.1; d.clip_end = 5000
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = Vector(eye); o.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    return o


sc.render.film_transparent = True
for ch in sc.collection.children:
    ch.hide_render = not (ch.name.startswith("Print") or ch is col)
for n in RIGN:
    o = bpy.data.objects.get(n)
    if o:
        o.hide_render = True
shots = [("sled-1", cam("s1", (260, -300, 170), (0, 0, -25), 330), (1600, 1150), True, True),
         ("sled-2", cam("s2", (200, -250, 260), (0, 0, -60), 300), (1600, 1100), False, True),
         ("sled-3", cam("s3", (200, -250, 260), (0, 0, -60), 300), (1600, 1100), False, False),
         ("sled-4", cam("s4", (0, -400, -25), (0, 0, -25), 270), (1600, 640), True, True)]
for key, c, res, show_boat, show_rig in shots:
    for o in boat:
        if o.name not in RIGN:
            o.hide_render = not show_boat
    rig.hide_render = not show_rig
    bands[0].hide_render = not show_boat
    for b in bands[1:]:
        b.hide_render = not show_rig
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(WORK, key+".png")
    bpy.ops.render.render(write_still=True)
print("SLED SHOW OK")
