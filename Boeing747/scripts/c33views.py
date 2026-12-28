"""Render matched diagnostic pairs in factory-startup Blender, without a live scene.
Arguments after --: BASE_MODEL_DIR INSTALLED OUT. Use the deposited stops
when available. Only pre-slice diagnostics use C32 angles for both views.
"""
from pathlib import Path
import sys,json,math
import bpy
from mathutils import Matrix,Vector

args=sys.argv[sys.argv.index("--")+1:]
old,new,out=map(Path,args[:3])
out.mkdir(parents=True,exist_ok=False)
assert bpy.app.background
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine="BLENDER_WORKBENCH"
sc.world=bpy.data.worlds.new("Neutral")
sc.world.color=(.26,.31,.36)
sh=sc.display.shading
sh.color_type="OBJECT"
sh.light="STUDIO"
sh.background_type="WORLD"
sh.show_shadows=sh.show_cavity=sh.show_object_outline=sh.show_specular_highlight=False
sc.display.render_aa="16"
sc.view_settings.view_transform="Standard"
sc.render.resolution_percentage=100
sc.render.image_settings.color_mode="RGB"
sc.render.image_settings.file_format="PNG"
cam=bpy.data.objects.new("Matched",bpy.data.cameras.new("Matched"))
sc.collection.objects.link(cam)
cam.data.type="ORTHO"
cam.data.clip_end=2000
sc.camera=cam
before=json.loads((old/"data/geometry.json").read_text())
after=json.loads((new/"geometry.json").read_text())
assert before["stand31"]==after["stand31"]
rot=Matrix.Rotation(math.radians(before["stand31"]["pitch_deg"]),4,"Y")
palette=[(.92,.90,.85,1.),(.019,.154,.094,1.),(.38,.42,.44,1.),(.018,.036,.055,1.)]
groups={}
previous=new.parent.parent/"c33-f1c/installed"
for tag,path,d in (("before",old,before),("after",new,after),
                   ("F1c",previous,json.loads((previous/"geometry.json").read_text()))):
    objects=groups[tag]=[]
    for name,parts in d["parts"].items():
        for i,p in enumerate(parts):
            bpy.ops.wm.stl_import(filepath=str(path/"stl"/p["stl"]))
            ob=bpy.context.selected_objects[0]
            mat=level=Matrix.Identity(4)
            if name in before["c32_gear"] and i>0:
                unit=d.get("c32_gear",before["c32_gear"])[name]
                mat=Matrix([*unit["stand_matrix"],[0.,0.,0.,1.]])
                if after.get("c33"):
                    level=Matrix.Translation((0.,0.,min(0.,-unit["datum"]["leg_shift"]-unit["level"]["up"])))
            objects.append((ob,name,rot@mat,palette[p["slot"]-1],level))

views={
    "04-under":((0,0,-1),(179,-24,19),63,False),
    "04-low":((-.62,-.30,-.82),(173,-23,17),98,False),
    "04-stand":((-.86,-.52,.015),(181,-27,20),100,True),
    "06-root":((0,-.18,-1),(180,-24,18),127,False),
    "06-aft":((.15,-.47,-1),(222,-25.5,21),41,False),
    "05-rear":((.91,-.37,-.19),(221,-29,19),105,False),
    "01-owner":((-.70,-.82,-.025),(203,0,24),176,True),
    "02-side":((0,-1,0),(204,-28,21),134,False),
    "03-front":((-1,0,0),(202,0,26.570959375),140,False),
    "06-lamp":((-.93,-.05,-.26),(135,-28,24),35,False),
    "07-table-front":((-1,0,0),(220,0,58),410,False),
    "07-table-low":((-.77,-.65,-.04),(220,0,47),502,False),
    "08-plan":((0,0,1),(220,0,37),735,False),
    "08-high":((-.76,-.64,.54),(220,0,43),540,False),
    "09-wide":((1,0,0),(218,-65,28),140,False),
    "09-close":((1,0,0),(218,-44,24),52,False),
    "10-cheek":((-.68,-.54,-.49),(142.5,-24,22),63,False),
    "11-fairing":((-.45,-.42,-.87),(151,-21,19),39,False),
}
if "--stop" in args:
    views={k:v for k,v in views.items() if k[:2] in ("04","06","09","10")}
for key,(angle,center,span,stand) in list(views.items()):
    if key[:2] in ("09","10","06","04","11"):
        views[key+"-R"]=((angle[0],-angle[1],angle[2]),(center[0],-center[1],center[2]),span,stand)
records={}
for k,(dirn,pivot,span,stand) in views.items():
    target=rot@Vector(pivot) if stand else Vector(pivot)
    n=Vector(dirn).normalized()
    up=Vector((-1.,0.,0.)) if abs(dirn[2])==1 else Vector((0.,0.,1.))
    right=up.cross(n).normalized()
    frame=Matrix((right,n.cross(right),n)).transposed().to_4x4()
    frame.translation=target+n*850
    cam.matrix_world=frame
    cam.data.ortho_scale=span
    sc.render.resolution_x=2000
    sc.render.resolution_y=920 if k=="03-front" else 1320 if k.startswith("04") else 1080
    records[k]=dict(ortho=span,frame=[list(row) for row in frame],size=[2000,sc.render.resolution_y],
                    pose=("stand (deposited)" if after.get("c33") else "stand (both use C32 angles)") if stand else "table",shadow=False)
    for tag in groups:
        if tag=="F1c" and not k.startswith("11-"): continue
        for group,members in groups.items():
            for ob,name,mat,col,level in members:
                ob.hide_render=group!=tag or (name=="Stand" and not stand)
                ob.matrix_world=mat if stand else level
                ob.color=(.65,.65,.65,1.) if k=="03-front" else col
        sc.render.filepath=str(out/f"{k}-{tag}.png")
        bpy.ops.render.render(write_still=True)
(out/"matched-cameras.json").write_text(json.dumps(records,indent=1))
