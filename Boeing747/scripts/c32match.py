"""AM34/35. Run on the re-opened split .blend -- KIT 6118e3d.blend.
Read the actual two scenes in each file. No source file is saved here.
"""
import sys,json,hashlib
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
import numpy as np

kit,prior=map(lambda n:Path(n).resolve(),sys.argv[sys.argv.index("--")+1:][:2])
dst=kit/"views"
geo=json.loads((kit/"geometry.json").read_text())
assert not geo["c32_wing"]
palette={k:tuple(bpy.data.materials[k].diffuse_color) for k in ("Porcelain","Evergreen","Alloy","Blue black")}
poses={}
cameras={}
comparisons={}
records=[]


def gate(label,ok,fault,text):
    s=f'GATE {label} {"PASS" if ok else "FAIL"} / {"CONTROL BROKEN" if fault else "NEGATIVE CONTROL OK"}: {text}'
    print(s,flush=True)
    records.append(s)
    (kit/"matched.txt").write_text("\n".join(records)+"\n")
    assert ok and not fault


def read(sc):
    bpy.context.window.scene=sc
    sc.view_layers[0].update()
    world={}
    poses[sc.name]={}
    for o in sc.objects:
        if o.type!="MESH": continue
        name=o.name.removeprefix("Table ")
        o.color=palette[name.rsplit("_",1)[1]]
        m=np.array(o.matrix_world)
        poses[sc.name][name]=m.tolist()
        if name.startswith(("Gear_L_","Gear_R_")): continue
        v=np.empty(3*len(o.data.vertices),dtype=np.float32)
        o.data.vertices.foreach_get("co",v)
        v=np.unique(v.reshape(-1,3),axis=0)
        world[name]=v@m[:3,:3].T+m[:3,3]
    return world


def shot(sc,tag,label,axis=None,centre=None,width=None):
    key=sc.name.lower()+"-"+label
    cam=sc.camera
    if tag=="after":
        if axis is not None:
            # Aim in aircraft coordinates, then apply the actual Stand transform.
            lift=Matrix(poses[sc.name]["Fuselage_Fore_5_Alloy"])
            d=Vector(axis).normalized()
            m=Matrix.Translation(Vector(centre)+d*850)@(-d).to_track_quat("-Z","Y").to_matrix().to_4x4()
            cam.matrix_world=lift@m
            cam.data.type="ORTHO"
            cam.data.ortho_scale=width
        cameras[key]=dict(matrix=np.array(cam.matrix_world).tolist(),projection=cam.data.type,
                          lens=cam.data.lens,sensor=cam.data.sensor_width,width=cam.data.ortho_scale)
    data=cameras[key]
    cam.data.type=data["projection"]
    cam.data.lens=data["lens"]
    cam.data.sensor_fit="HORIZONTAL"
    cam.data.sensor_width=data["sensor"]
    cam.data.ortho_scale=data["width"]
    cam.data.clip_start=.1
    cam.data.clip_end=5000.
    cam.matrix_world=Matrix(data["matrix"])
    sc.render.resolution_x=2400
    sc.render.resolution_y=1400
    sc.render.resolution_percentage=100
    sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1.
    sc.render.engine="BLENDER_WORKBENCH"
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.display.render_aa="16"
    sc.view_settings.view_transform="Standard"
    sc.view_settings.look="None"
    sc.view_settings.exposure=0.
    sc.view_settings.gamma=1.
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new("Neutral")
    sc.world.color=(.068,.082,.097)
    s=sc.display.shading
    s.light="STUDIO"
    s.studio_light="paint.sl"
    s.color_type="OBJECT"
    s.background_type="WORLD"
    s.show_shadows=False
    s.show_cavity=True
    s.cavity_type="WORLD"
    s.show_object_outline=False
    s.show_specular_highlight=True
    sc.view_layers[0].update()
    assert np.max(abs(np.array(cam.matrix_world)-data["matrix"]))<.00025
    sc.render.filepath=str(dst/f"{key}-{tag}.png")
    bpy.ops.render.render(scene=sc.name,write_still=True)


for tag,src in (("after",kit/"Boeing747.blend"),("before",prior)):
    if tag=="before": bpy.ops.wm.open_mainfile(filepath=str(prior))
    assert Path(bpy.data.filepath).resolve()==src
    poses={}
    for nm in ("Stand","Table"):
        sc=bpy.data.scenes[nm]
        xyz=read(sc)
        if tag=="after": comparisons[nm]=xyz
        else:
            target=comparisons[nm]
            assert set(xyz)==set(target)
            def residual(dx):
                return max(np.linalg.norm(v+[dx,0,0]-target[n],axis=1).max() for n,v in xyz.items())
            gate("AM34 ID "+nm,residual(0)<=.005,residual(.1)<=.005,
                 f"{len(xyz)} fixed solids including nose, world XYZ Δ {residual(0):.8f}; +.1 X {residual(.1):.8f}")
        shot(sc,tag,"full")
        shot(sc,tag,"mains",(-.6,-1.,-.08),(208,-23,9),60.)
        if nm=="Table":
            shot(sc,tag,"side",(0,-1.,0),(209,-24,10),49.)
            shot(sc,tag,"shoulder",(.55,-1.,-.22),(217,-12,6),29.)
            shot(sc,tag,"nose",(-.63,-1.,-.08),(49,0,6),32.)
    (kit/("poses-"+tag+".json")).write_text(json.dumps(poses))
(kit/"matched-cameras.json").write_text(json.dumps(cameras,indent=1))
for key in cameras:
    sha=[hashlib.sha256((dst/f"{key}-{label}.png").read_bytes()).hexdigest() for label in ("before","after")]
    print(key,*sha)
