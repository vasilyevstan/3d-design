"""Make pictures of the assembled export geometry; exploded poses are not saved."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view


if not bpy.app.background:
    raise RuntimeError("Render the saved aircraft in a separate background Blender.")
out=Path(sys.argv[sys.argv.index("--")+1])
views=out/"views"
views.mkdir(exist_ok=True)
s=bpy.context.scene
s.render.engine="BLENDER_WORKBENCH"
s.render.image_settings.file_format="PNG"
s.display.shading.light="STUDIO"
s.display.shading.color_type="MATERIAL"
s.display.shading.show_shadows=True
s.display.shading.show_cavity=True
s.display.shading.cavity_type="WORLD"
s.display.shading.cavity_ridge_factor=.7
s.display.shading.cavity_valley_factor=.8
s.display.shading.show_specular_highlight=True
s.display.shading.background_type="WORLD"
s.world.color=(.068,.082,.097)
s.view_settings.view_transform="Standard"
s.render.resolution_percentage=100
def physical_color(m):
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=m.diffuse_color
    shader.inputs["Roughness"].default_value=.55


for material in bpy.data.materials:
    if material.name in ("Porcelain","Evergreen","Alloy","Blue black"):
        physical_color(material)
cam=bpy.data.objects.get("Camera - assembled")
if cam is None:
    cam=bpy.data.objects.new("Camera - assembled",bpy.data.cameras.new("Product orthographic"))
    s.collection.objects.link(cam)
for ob in list(s.objects):
    if ob.type=="CAMERA" and ob.name.startswith("Camera - assembled."):
        bpy.data.objects.remove(ob,do_unlink=True)
camera_data=cam.data
s.camera=cam
camera_data.type="ORTHO"
camera_data.clip_end=1600
stand=bpy.data.collections.get("Stand")


def shot(name,target,eye,width,aspect=(1200,820),up=None):
    s.render.resolution_x,s.render.resolution_y=aspect
    cam.location=Vector(target)+Vector(eye).normalized()*470
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    if up is not None:
        cam.rotation_euler.rotate_axis("Z",math.radians(up))
    camera_data.ortho_scale=width
    s.render.filepath=str(views/(name+".png"))
    bpy.ops.render.render(write_still=True)


shot("assembled",(98,0,17),(-1.28,-1.7,.76),235)
s.render.filepath="//views/assembled.png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_distance=245
            space.region_3d.view_location=(97,0,15)
            space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            space.shading.color_type="MATERIAL"
            space.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Boeing747.blend"))
if stand:
    stand.hide_render=True
shot("profile",(100,0,27),(0,-1,0),214,(1350,505))
shot("plan",(100,0,12),(0,0,1),214,(1200,1020))
shot("front",(80,0,25),(-1,0,0),183,(1300,520))
if "--draft" not in sys.argv:
    shot("flight-deck",(23,0,19),(-.78,-1.2,.43),65)
    shot("flight-deck-starboard",(28,0,24),(-.65,1,.2),45)
    shot("powerplants",(92,-43,12),(-1.0,-.8,-.25),79)
    shot("running-gear",(85,-2,7),(-.44,-.8,-.39),73)
    if stand:
        stand.hide_render=False
        shot("cradle",(96,0,1),(-.6,-1.1,-.04),90)
        for col in s.collection.children:
            col.hide_render=(col!=stand)
        shot("stand",(96,0,-2),(-.75,-1.4,.74),102)
        for col in s.collection.children:
            col.hide_render=False
    # This photographic set is used only for the cover, never saved in the kit.
    bpy.ops.mesh.primitive_plane_add(size=1900,location=(98,0,-12.04))
    floor=bpy.context.object
    floor.data.materials.append(bpy.data.materials.new("Photographic ground"))
    floor.data.materials[0].diffuse_color=(.10,.13,.16,1)
    physical_color(floor.data.materials[0])
    lights=[]
    for location,power,size in (((-75,-130,220),730000,175),((140,180,180),900000,145),
                                ((-120,40,65),240000,110)):
        lamp=bpy.data.lights.new("Softbox","AREA")
        lamp.energy=power*.62
        lamp.shape="DISK"
        lamp.size=size
        ob=bpy.data.objects.new("Softbox",lamp)
        s.collection.objects.link(ob)
        ob.location=location
        ob.rotation_euler=(Vector((91,0,10))-ob.location).to_track_quat("-Z","Y").to_euler()
        lights.append(ob)
    s.render.engine="CYCLES"
    s.cycles.samples=20
    s.cycles.use_denoising=True
    s.world.color=(.32,.32,.32)
    s.view_settings.view_transform="AgX"
    shot("cover",(95,0,15),(-1.18,-1.85,.64),233,(1420,860))
    for ob in lights+[floor]:
        bpy.data.objects.remove(ob,do_unlink=True)
    s.render.engine="BLENDER_WORKBENCH"
    s.world.color=(.068,.082,.097)
    s.view_settings.view_transform="Standard"
    offsets={}
    for col in s.collection.children:
        n=col.name
        if n=="Stand":
            d=(0,0,-18)
        elif n.startswith(("Wing_","Engine_","Gear_")):
            sg=-1 if "_L" in n else 1 if "_R" in n else 0
            d=(0,sg*(25 if not n.startswith("Gear_") else 14),-18 if not n.startswith("Wing_") else 0)
        elif n.startswith("Fuselage_"):
            d=(0,-6 if n.endswith("_L") else 6,5)
        else:
            d=(0,0,0)
        for obj in col.objects:
            obj.location+=Vector(d)
        offsets[n]=Vector(d)
    shot("assembly",(95,0,8),(-1.05,-1.5,.87),260,(1360,960))
    labels=[]
    for text,group,point in (("1  Fuselage and three loose keys","Fuselage_L",(47,-5,18)),
                             ("2  Wing panel","Wing_L",(90,-39,15)),
                             ("3  Engine and pylon","Engine_L_Out",(98,-60,10)),
                             ("4  Nose gear","Gear_Nose",(22,0,3)),
                             ("5  Wing and body bogies","Gear_R_Body",(97,5,4)),
                             ("6  Lift-off cradle","Stand",(92,-12,-10))):
        pos=world_to_camera_view(s,cam,Vector(point)+offsets[group])
        labels.append([text,round(pos.x*1360),round((1-pos.y)*960)])
    (out/"assembly-labels.json").write_text(json.dumps(labels))
