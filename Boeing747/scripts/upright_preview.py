"""Headless Blender: original installed legs and actual upright trial STLs, same cameras."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Matrix,Vector

root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
base=Path(__file__).resolve().parents[1]
meta=json.loads((root/"trial.json").read_text())
out=root/"preview"
out.mkdir(exist_ok=True)
stl=base/"stl"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_WORKBENCH"
s=scene.display.shading
s.light="STUDIO"
s.color_type="OBJECT"
s.show_shadows=False
s.show_cavity=False
s.show_object_outline=False
s.show_specular_highlight=False
s.background_type="WORLD"
scene.world=bpy.data.worlds.new("Soft grey")
scene.world.color=(.23,.27,.31)
scene.display.render_aa="16"
scene.view_settings.view_transform="Standard"
scene.render.resolution_x=1600
scene.render.resolution_y=870
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
cam=bpy.data.objects.new("Matched",bpy.data.cameras.new("Matched"))
scene.collection.objects.link(cam)
cam.data.type="ORTHO"
cam.data.ortho_scale=57.
cam.data.clip_end=1500.
scene.camera=cam
colours=[(.905,.883,.815,1.),(.019,.154,.094,1.),(.38,.42,.44,1.),(.018,.036,.055,1.)]


def add(path,slot,mat=None):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob=bpy.context.selected_objects[0]
    ob.color=colours[slot-1]
    if mat is not None: ob.matrix_world=mat
    return ob


data=json.loads((base/"data"/"geometry.json").read_text())
for group,rows in data["parts"].items():
    if group.startswith(("Wing_","Fuselage_","Engine_","Gear_Nose")):
        for row in rows: add(stl/row["stl"],row["slot"])
old,new=[],[]
for name,p in meta["objects"].items():
    gear=f'Gear_{p["hand"]}_{p["fam"].title()}'
    for row in data["parts"][gear]:
        old.append(add(stl/row["stl"],row["slot"]))
    center=(217.6116015625,12.00166890625) if p["fam"]=="body" else (198.4000984375,34.37534128125)
    x,y=center
    if p["hand"]=="L": y=-y
    ox,oy,hp=p["offset"]
    for part in ("truck","upright","dark"):
        path=root/f"{name}_{part}.stl"
        if not path.exists(): continue
        z=-1.429040625-(p["leg_shift"] if part=="upright" else 0.)
        m=Matrix.Translation((x,y,z)) @ Matrix.Rotation(math.pi,4,"Z") @ Matrix.Translation((-ox,-oy,0.))
        new.append(add(path,4 if part=="dark" else 1,m))
for view,az,el in (("side",0,-2),("oblique",31,-6)):
    a,b=map(math.radians,(az,el))
    target=Vector((208.5,-23.,10.0))
    cam.location=target+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*500
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    for after in (False,True):
        for ob in old: ob.hide_render=after
        for ob in new: ob.hide_render=not after
        scene.render.filepath=str(out/(view+("-trial.png" if after else "-stock.png")))
        bpy.ops.render.render(write_still=True)
