"""Rev 22: renders of the one-piece propeller unit as printed (whole + half section).
Blender -b --factory-startup -P unit_views.py   (env MARGARET_OUT, UNIT_OUT)"""
import bpy, bmesh, math, os
from mathutils import Vector

OUT, DST = os.environ["MARGARET_OUT"], os.environ["UNIT_OUT"]
os.makedirs(DST, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.9, 0.92, 0.95)
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
sc.view_settings.view_transform = "Standard"


def mat(name, rgb, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = rgb+(1,); b.inputs["Roughness"].default_value = rough
    return m


ROT, PIN, CUT = mat("rotor", (0.03, 0.03, 0.03), 0.4), mat("pin", (0.85, 0.35, 0.05)), mat("bed", (0.55, 0.57, 0.6), 0.8)
bpy.ops.wm.stl_import(filepath=os.path.join(OUT, "Prop_unit-bed.stl"))
src = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(src.data)
# split the two shells: the pin is the shell that contains the axis vertex at the top (stub tip)
shells, seen = [], set()
for v in bm.verts:
    if v.index in seen:
        continue
    stack, comp = [v], []
    seen.add(v.index)
    while stack:
        u = stack.pop(); comp.append(u.index)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w.index not in seen:
                seen.add(w.index); stack.append(w)
    shells.append(set(comp))
top = max(bm.verts, key=lambda v: v.co.z).index
cx = sum(v.co.x for v in bm.verts if v.index in next(s for s in shells if top in s))/len(next(s for s in shells if top in s))
cy = sum(v.co.y for v in bm.verts if v.index in next(s for s in shells if top in s))/len(next(s for s in shells if top in s))
objs = {}
for s in shells:
    b2 = bm.copy()
    bmesh.ops.delete(b2, geom=[v for v in b2.verts if v.index not in s], context="VERTS")
    b2.transform(__import__("mathutils").Matrix.Translation((-cx, -cy, 0)))
    name = "Pin" if top in s else "Rotor"
    me = bpy.data.meshes.new(name); b2.to_mesh(me); b2.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(PIN if name == "Pin" else ROT)
    objs[name] = ob
bm.free(); bpy.data.objects.remove(src, do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.01)); bpy.context.object.data.materials.append(CUT)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(30))
fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN")); sc.collection.objects.link(fill)
fill.data.energy = 1.2; fill.rotation_euler = (math.radians(-50), 0, math.radians(200))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam


def shoot(name, loc, look, ortho=None, lens=60):
    cam.location = loc
    cam.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"; cam.data.lens = lens
    sc.render.filepath = os.path.join(DST, name+".png")
    bpy.ops.render.render(write_still=True)


shoot("unit_printed", (22, -30, 24), (0, 0, 2.8), lens=70)
# half section: keep y >= 0 of both shells, look at the cut face
for ob in objs.values():
    b = bmesh.new(); b.from_mesh(ob.data)
    geom = b.verts[:]+b.edges[:]+b.faces[:]
    r = bmesh.ops.bisect_plane(b, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
    edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(b, edges=edges)
    b.to_mesh(ob.data); b.free()
shoot("unit_section", (0, -60, 4.0), (0, 0, 4.0), ortho=11.5)
print("UNIT VIEWS OK")
