"""Headless Blender: linked Stand and Table from installed C32 STLs.
With --verify on a freshly opened .blend, audit evaluated transforms,
deposited poses, cameras and mesh data against the import manifest.
"""
import bpy
import hashlib,json,math,sys
from mathutils import Matrix,Vector
from pathlib import Path
import numpy as np

args=sys.argv[sys.argv.index("--")+1:]
root=Path(args[0]).resolve()
g=json.loads((root/"geometry.json").read_text())
st=g["stand31"]
units=g["c32_gear"]
prefix="c36-" if g.get("c36") else "c33-" if g.get("c33") else "c32-"
sha=json.loads((root/"sha256.json").read_text())["installed"]
paths={p.stem:p for p in sorted((root/"stl").glob("*.stl"))}
assert all(sha[p.name]==hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values())
moving={Path(row["stl"]).stem:n for n in units for row in g["parts"][n] if row["feature"]!="Leg"}
assert len(moving)==8
view=Vector((-1.18,-1.85,.42)).normalized()
out=root/"views"
out.mkdir(exist_ok=True)


def verts(o):
    p=np.empty(3*len(o.data.vertices),dtype=np.float32)
    o.data.vertices.foreach_get("co",p)
    return p.reshape(-1,3)


def digest(o):
    h=hashlib.sha256(verts(o).tobytes())
    f=np.empty(len(o.data.loops),dtype=np.int32)
    o.data.loops.foreach_get("vertex_index",f)
    h.update(f.tobytes())
    h.update(o.data.materials[0].name.encode())
    return h.hexdigest()


def xf(o):
    a=np.array(o.matrix_world)
    return verts(o)@a[:3,:3].T+a[:3,3]


def pose(name,lift):
    if name not in moving: return lift
    return lift@Matrix([*units[moving[name]]["stand_matrix"],[0.,0.,0.,1.]])


def on_table(name):
    if (g["c32_wing"] and not g.get("c33")) or name not in moving: return Matrix.Identity(4)
    u=units[moving[name]]
    # The body bearing takes the load at the measured printed stop.
    # The wing truck still has free travel when its tyres hit the table.
    dz=min(0.,-u["datum"]["leg_shift"]-u["level"]["up"])
    return Matrix.Translation((0.,0.,dz))


def takeoff(obs):
    pv=Vector(st["pivot"])
    m=Matrix.Rotation(math.radians(st["pitch_deg"]),4,"Y")@Matrix.Translation(-pv)
    z=min((m@v.co).z for n,o in obs.items() if n.startswith("Stand_") for v in o.data.vertices)
    return Matrix.Translation((pv.x,0,-z))@m


def config(s):
    s.unit_settings.system="METRIC"
    s.unit_settings.scale_length=.001
    s.unit_settings.length_unit="MILLIMETERS"
    s.render.engine="BLENDER_WORKBENCH"
    q=s.display.shading
    q.light="STUDIO"
    q.color_type="MATERIAL"
    q.show_shadows=False
    q.show_cavity=True
    q.cavity_type="WORLD"
    q.show_object_outline=False
    q.show_specular_highlight=True
    s.display.render_aa="16"
    s.view_settings.view_transform="Standard"
    s.render.resolution_x=2400
    s.render.resolution_y=1400
    s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG"
    s.render.image_settings.color_mode="RGB"
    s.world=bpy.data.worlds.new(s.name+" background")
    s.world.color=(.068,.082,.097)
    q.background_type="WORLD"
    cam=bpy.data.objects.new(s.name+" camera",bpy.data.cameras.new(s.name+" camera"))
    s.collection.objects.link(cam)
    s.camera=cam
    cam.data.clip_end=5000
    cam.data.type="PERSP"
    cam.data.sensor_fit="HORIZONTAL"
    cam.data.lens=85.
    cam.rotation_euler=(-view).to_track_quat("-Z","Y").to_euler()
    s.view_layers[0].update()
    pts=np.vstack([xf(o) for o in s.objects if o.type=="MESH"])
    r,u,b=np.array(cam.rotation_euler.to_matrix()).T
    loc=(pts.min(0)+pts.max(0))/2+b*1300
    f=cam.data.lens/cam.data.sensor_width*s.render.resolution_x
    for _ in range(12):
        z=(loc-pts)@b
        q=((pts-loc)@np.array([r,u]).T)*f/z[:,None]
        lo,hi=q.min(0),q.max(0)
        x,y=(lo+hi)/2
        scale=max((hi-lo)/[2290,1290])
        loc+=np.median(z)*((x*r+y*u)/f+b*(scale-1.))
    cam.location=Vector(loc)
    s.render.filepath=str(out/(prefix+s.name.lower()+".png"))


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stand=bpy.context.scene
    stand.name="Stand"
    table=bpy.data.scenes.new("Table")
    mats={}
    for name,c in zip(("Porcelain","Evergreen","Alloy","Blue black"),g["colors"]):
        m=bpy.data.materials.new(name)
        m.diffuse_color=tuple(((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)
        mats[name]=m
    obs={}
    for group,rows in g["parts"].items():
        c=bpy.data.collections.new(group)
        stand.collection.children.link(c)
        if group!="Stand":
            t=bpy.data.collections.new("Table "+group)
            table.collection.children.link(t)
        for row in rows:
            p=root/"stl"/row["stl"]
            bpy.ops.wm.stl_import(filepath=str(p))
            o=bpy.context.selected_objects[0]
            o.name=o.data.name=p.stem
            o.data.materials.append(mats[p.stem.rsplit("_",1)[1]])
            o["sha256"]=sha[p.name]
            for parent in list(o.users_collection): parent.objects.unlink(o)
            c.objects.link(o)
            obs[o.name]=o
            if group!="Stand":
                cp=o.copy()
                cp.name="Table "+o.name
                cp.matrix_world=on_table(o.name)
                t.objects.link(cp)
    assert set(obs)==set(paths)
    lift=takeoff(obs)
    for n,o in obs.items(): o.matrix_world=pose(n,lift)
    (root/"blend-inputs.json").write_text(json.dumps({n:[o["sha256"],digest(o)] for n,o in obs.items()},indent=1))
    for s in (stand,table):
        config(s)
        bpy.ops.render.render(scene=s.name,write_still=True)
        s.render.filepath="//views/"+prefix+s.name.lower()+".png"
    bpy.context.window.scene=stand
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                v=area.spaces.active
                v.clip_end=5000
                v.region_3d.view_perspective="CAMERA"
                v.region_3d.view_camera_zoom=0.
                v.overlay.show_overlays=False
                v.shading.type="SOLID"
                v.shading.color_type="MATERIAL"
                v.shading.show_shadows=False
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"Boeing747.blend"))


def verify():
    records=[]
    def gate(name,good,bad,ev):
        line=f'GATE BLEND {name} {"PASS" if good else "FAIL"} / {"CONTROL BROKEN" if bad else "NEGATIVE CONTROL OK"}: {ev}'
        records.append(line)
        print(line,flush=True)
    stand,table=[bpy.data.scenes[n] for n in ("Stand","Table")]
    s={o.name:o for o in stand.objects if o.type=="MESH"}
    t={o.name[6:]:o for o in table.objects if o.type=="MESH"}
    inputs=json.loads((root/"blend-inputs.json").read_text())
    manifest={n:[o["sha256"],digest(o)] for n,o in s.items()}
    def linked(objs):
        return (set(objs)=={n for n in paths if not n.startswith("Stand_")} and
                all(s[n].data==o.data for n,o in objs.items()))
    gate("meshes",linked(t) and inputs==manifest and all(sha[paths[n].name]==v[0] for n,v in manifest.items()),
         linked(dict(list(t.items())[1:])),f"{len(s)} SHA + mesh digests; {len(t)} linked; removed part")
    lift=takeoff(s)
    for sc,items in ((stand,s),(table,t)):
        bpy.context.window.scene=sc
        sc.view_layers[0].update()
        def delta(fault):
            return max(np.max(abs(np.array(o.matrix_world)-np.array(
                (Matrix.Identity(4) if fault else on_table(n)) if sc==table else
                lift if fault and n in moving else pose(n,lift)))) for n,o in items.items())
        if sc==stand:
            gate("Stand stop",delta(False)<.0002,delta(True)<.0002,f'deposited transform Δ {delta(False):.8f}, level trucks {delta(True):.4f}')
        else:
            z=min(xf(o)[:,2].min() for o in items.values())
            dz=min(on_table(n).translation.z for n in moving)
            fault=abs(z+1.429040625+.1)<.0001 if g["c32_wing"] and not g.get("c33") else delta(True)<1e-5
            gate("Table",delta(False)<1e-5 and abs(z+1.429040625-dz)<.0001,fault,
                 f'deposited Δ {delta(False):.8f}, bottom {z:.7f}; CAD level Δ {delta(True):.8f}')
        pts=np.vstack([xf(o) for o in items.values()])
        cam=sc.camera
        assert np.max(abs(np.array(cam.matrix_world)-np.array(cam.matrix_basis)))<.0001
        def edge(dx):
            a=np.array(cam.matrix_world.inverted())
            q=pts@a[:3,:3].T+a[:3,3]
            z=-q[:,2]
            assert min(z)>cam.data.clip_start and max(z)<cam.data.clip_end
            uv=(q[:,:2]-[dx,0])/z[:,None]*cam.data.lens/cam.data.sensor_width*sc.render.resolution_x
            return np.min([sc.render.resolution_x/2,sc.render.resolution_y/2]-abs(uv))
        gate(sc.name+" frame",edge(0)>=12,edge(100)>=12,f'margin {edge(0):.2f}px, +100 {edge(100):.2f}')
    views=[a.spaces.active.region_3d.view_perspective for b in bpy.data.screens for a in b.areas if a.type=="VIEW_3D"]
    assert views and set(views)=={"CAMERA"}
    (root/"blend-check.txt").write_text("\n".join(records)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in ln for ln in records)


if "--verify" in args:
    assert bpy.context.scene.name=="Stand" and len(bpy.data.scenes)==2
    verify()
else:
    build()
