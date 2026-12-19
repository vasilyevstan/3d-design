"""Headless Candidate 2 presentation; NEVER a print source or interactive edit.

Blender -b HOLD.blend --python-exit-code 1 -P c2_present.py -- prepare|finish TRIALS BUILD
Blender -b C2.blend ... -- views TRIALS BUILD/views-A
The two outputs are always new. 'views' only changes the process-local copy.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


HERE=Path(__file__).resolve().parent
NOTE="FINISH ONLY — gear omitted"
DIAG="DIAGNOSTIC — DO NOT SLICE"
AMS="True four AMS"
STAND="Stand at nominal CAD seat"
FT="MERIDIAN-380-C2-exterior-finish.blend"
BT="MERIDIAN-380-C2-installed-diagnostic.blend"


def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
    with p.open("x") as f:json.dump(v,f,indent=2,allow_nan=False,default=lambda a:a.tolist())
def h(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def mesh(o):
    m=o.data;m.calc_loop_triangles();V=np.empty((len(m.vertices),3),"f4");F=np.empty((len(m.loop_triangles),3),"i4")
    m.vertices.foreach_get("co",V.ravel());m.loop_triangles.foreach_get("vertices",F.ravel())
    return V,F


def identity(o):
    v,f=mesh(o);return hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()


def source_identity(ob):
    if "signed_print_mesh" not in ob:return identity(ob)
    m=bpy.data.meshes[ob["signed_print_mesh"]];m.calc_loop_triangles()
    v=np.empty((len(m.vertices),3),"f4");f=np.empty((len(m.loop_triangles),3),"i4")
    m.vertices.foreach_get("co",v.ravel());m.loop_triangles.foreach_get("vertices",f.ravel())
    return hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()


def wm(o):
    v,f=mesh(o);M=np.array(o.matrix_world);return v@M[:3,:3].T+M[:3,3],f


def original(tr):
    rr=read(tr/"frozen.json")
    if h(bpy.data.filepath)!=rr["HOLD"][1]:raise ValueError("not the signed HOLD inspection")
    sc=next(s for s in bpy.data.scenes if s.name.startswith("01 "))
    bpy.context.window.scene=sc;bpy.context.window.view_layer=sc.view_layers["Exterior reference"];bpy.context.view_layer.update()
    obs={o["owner"]:o for o in sc.objects if o.get("group")=="Exterior reference"}
    if len(obs)!=27:raise ValueError("missing exterior owners")
    return sc,obs,rr


def prepare(tr,dst):
    _,obs,_=original(tr);pack={};audit={}
    for k,o in obs.items():
        V,F=wm(o);pack.update({k+"|v":V,k+"|f":F})
        audit[k]=dict(mesh=identity(o),matrix=list(map(list,o.matrix_world)),material=o.material_slots[0].name)
        if any(len(p.vertices)!=3 for p in o.data.polygons):raise ValueError(("not pure triangles",k))
    with (dst/"native-fs.npz").open("xb") as f:np.savez_compressed(f,**pack)
    write(dst/"before-A6.json",audit)
    print("C2 FINISH sources verified: 27 registered bed volumes/evaluated FS transforms; no gear",flush=True)


def camera(sc,collection,name,location,target,scale=None,lens=85,frame=None):
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));collection.objects.link(ob)
    ob.data.clip_start=.5;ob.data.clip_end=5000
    ob.location=location;ob.rotation_euler=(Vector(target)-Vector(location)).to_track_quat("-Z","Y").to_euler()
    if scale:ob.data.type="ORTHO";ob.data.ortho_scale=scale
    else:ob.data.type="PERSP";ob.data.lens=lens
    ob["key"]=name;ob["res"]=[1600,1000]
    if frame is not None:
        bpy.context.view_layer.update();ob.matrix_world=frame@ob.matrix_world
    return ob


def cameras(sc,display):
    C=bpy.data.collections.new("Registered evidence cameras");sc.collection.children.link(C)
    views=[("side-R",(96,400,17),(96,0,17),210),("top",(96,0,400),(96,0,17),235),
       ("front",(-400,0,17),(96,0,17),235),("q34-front-low",(-150,-160,-20),(96,0,20),None),
       ("nose",(-40,-45,22),(12,0,17),None),("wingroot-R",(70,60,40),(95,10,15),None),
       ("tail",(240,60,50),(180,0,30),None),("belly",(96,-30,-300),(96,0,10),235)]
    for mode in ("smooth","flat"):
        for n,loc,tg,ortho in views:
            camera(sc,C,"exterior-"+mode+"-"+n,loc,tg,ortho,50 if n=="q34-front-low" else 85)
    i=display.inverted()
    camera(sc,C,"glitch-gear-down-wingroot-R",(120,95,80),(90,10,40),frame=i)
    camera(sc,C,"glitch-gear-down-side-R",(60,110,42),(90,10,38),frame=i)
    camera(sc,C,"gear-up-underside",(100,-40,-160),(95,0,35),lens=60,frame=i)
    camera(sc,C,"belly-stand-hidden",(96,-30,-300),(96,0,10),235)
    camera(sc,C,"belly-stand-shown",(96,-30,-300),(96,0,10),235)
    ob=camera(sc,C,"owner-angle",(0,0,300),(0,0,0),14.77638612)
    q=Quaternion((.16201441,.31077891,-.54817649,-.75938813))
    ob.rotation_mode="QUATERNION";ob.rotation_quaternion=q
    ob.location=Vector((83.84860117,10.37678859,14.58198909))+q@Vector((0,0,300))
    ob.data.clip_end=800;ob["res"]=[1050,735]
    if len(C.objects)!=22:raise ValueError("prescribed evidence camera missing")
    sc.camera=ob


def setup(sc):
    sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=.001
    sc.unit_settings.length_unit="MILLIMETERS"
    sc.render.engine="BLENDER_WORKBENCH";sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.view_settings.view_transform="Standard"
    sh=sc.display.shading;sh.light="STUDIO";sh.color_type="MATERIAL";sh.show_shadows=False
    sh.show_cavity=False;sh.show_specular_highlight=True;sh.background_type="VIEWPORT"
    sh.background_color=(.16,.17,.19);sc.render.film_transparent=False


def norms(o):
    m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    a=np.empty((len(m.corner_normals),3),"f4");m.corner_normals.foreach_get("vector",a.ravel())
    M=np.array(o.matrix_world);return a@M[:3,:3].T


def apply_normal(o,n):
    m=o.data
    if len(m.loops)!=len(n):raise ValueError(("nontriangular face or changed topology",o.name))
    v,f=mesh(o);indices=np.empty(len(m.loops),"i4");m.loops.foreach_get("vertex_index",indices)
    if not np.array_equal(indices,f.ravel()):raise ValueError("corner order changed")
    R=np.array(o.matrix_world)[:3,:3];nl=np.array(n@R,dtype="f4")
    m.polygons.foreach_set("use_smooth",np.ones(len(m.polygons),dtype=bool))
    m.set_sharp_from_angle(angle=np.deg2rad(30.))
    # Legacy tangent-space 'short2' encoding cannot reliably retain vectors
    # on the very small / nearly collinear inherited Boolean triangles. Use
    # Blender's full-float FREE CORNER normals in the evaluated display mesh.
    a=m.attributes.new("C2 exact local corner normal","FLOAT_VECTOR","CORNER")
    a.data.foreach_set("vector",nl.ravel())
    name="C2 / display-only 30 degree corner normals"
    g=bpy.data.node_groups.get(name)
    if g is None:
        g=bpy.data.node_groups.new(name,"GeometryNodeTree")
        for side in ("INPUT","OUTPUT"):g.interface.new_socket(name="Geometry",in_out=side,socket_type="NodeSocketGeometry")
        enter=g.nodes.new("NodeGroupInput");leave=g.nodes.new("NodeGroupOutput")
        a=g.nodes.new("GeometryNodeInputNamedAttribute");a.data_type="FLOAT_VECTOR"
        a.inputs["Name"].default_value="C2 exact local corner normal"
        n=g.nodes.new("GeometryNodeSetMeshNormal");n.mode="FREE";n.domain="CORNER"
        g.links.new(enter.outputs["Geometry"],n.inputs["Mesh"]);g.links.new(a.outputs["Attribute"],n.inputs["Custom Normal"])
        g.links.new(n.outputs["Mesh"],leave.inputs["Geometry"])
    mod=o.modifiers.new(name,"NODES");mod.node_group=g;m.update()


def verify(sc,dst,tr,before,save=True):
    bpy.context.window.scene=sc;bpy.context.window.view_layer=sc.view_layers[AMS];bpy.context.view_layer.update()
    visible={o.get("owner"):o for o in bpy.context.view_layer.objects if o.type=="MESH"}
    if set(visible)!=set(before) or len(visible)!=27:raise ValueError("missing/unexpected finish volume")
    if any(sc.camera is None or k.get("key") is None for k in sc.objects if k.type=="CAMERA"):raise ValueError("camera lost")
    if any("gear" in o.get("group","").lower() for o in sc.objects if o.type=="MESH"):raise ValueError("gear in finish blend")
    normaldir=Path(sc["normal_trial"])
    pairs=np.load(normaldir/"edge-pairs.npz");ns=[];post={};proxies={}
    display=np.load(normaldir/"display-fs.npz")
    for name in pairs["names"].tolist():
        o=visible[name];b=before[name];sig=source_identity(o)
        if sig!=b["mesh"] or list(map(list,o.matrix_world))!=b["matrix"] or o.material_slots[0].name!=b["material"]:
            raise ValueError(("geometry/material/transform changed in normal stage",name))
        v,f=wm(o);dev=np.linalg.norm(v-display[name+"|v"],axis=1).max()
        if not np.array_equal(f,display[name+"|f"]) or dev>3e-5:raise ValueError(("display geometry drift",name,dev))
        ns.append(norms(o));post[name]=sig;proxies[name]=dict(display_SHA=identity(o),maximum_FS_export_roundoff_mm=dev)
    N=np.vstack(ns);p=pairs["p"];hard=pairs["hard"];cross=pairs["cross"]
    def angle(a,b):
        x,y=N[a],N[b]
        return np.degrees(np.arctan2(np.linalg.norm(np.cross(x,y),axis=1),(x*y).sum(1)))
    deg=np.maximum(angle(p[:,0],p[:,1]),angle(p[:,2],p[:,3]))
    # At reported precision Blender encodes normals in two short integers
    # per corner; explicitly report the worst read-back, never hide it.
    data=dict(owners=post,unchanged_geometry_count=len(post),angles_gt30=int(hard.sum()),
        hard_edges_with_identical_vectors=int((deg[hard]<1e-4).sum()),smooth_max_deg=deg[~hard].max(),
        smooth_cross_colour_max_deg=deg[(~hard)&cross].max(),smooth_within_0_05_deg=int((deg[~hard]<=.05).sum()),
        binary_storage="Blender custom corner normals; report raw deviations, not an angle-gate waiver",
        print_meshes_preserved_under_display=proxies,true_AMS_materials=sorted({o.material_slots[0].name for o in visible.values()}),
        cameras=sorted(o["key"] for o in sc.objects if o.type=="CAMERA"))
    if save:write(dst/"A-reopened.json",data)
    return data


def build(tr,dst):
    source,obs,reg=original(tr);before=read(dst/"before-A6.json")
    statuses={k:read(tr/(k+".json"))["status"] for k in ("A1","A2","A3","A4","A5","A7")}
    if any(v!="HELD" for v in statuses.values()):raise ValueError("accepted region requires its recast issue; not allowed to use parent")
    sc=bpy.data.scenes.new(NOTE);sc["status"]=NOTE;sc["registration"]=h(tr/"frozen.json")
    bpy.context.window.scene=sc;sc.view_layers[0].name=AMS
    skin=bpy.data.collections.new("C2 exterior — four physical AMS owners");sc.collection.children.link(skin)
    normaldir=dst/"A6-display2"
    normals=np.load(normaldir/"normals.npz");displaymesh=np.load(normaldir/"display-fs.npz")
    sc["normal_trial"]=str(normaldir)
    for k,o in obs.items():
        matrix=np.array(before[k]["matrix"]);V=displaymesh[k+"|v"];F=displaymesh[k+"|f"]
        if len(V)>len(o.data.vertices):
            me=bpy.data.meshes.new("Corner-normal carrier / "+k)
            # Keep ALL old coordinates exactly; only added corner-normal
            # samples need conversion through the registered source matrix.
            old=mesh(o)[0];vv=(V-matrix[:3,3])@np.linalg.inv(matrix[:3,:3]).T
            vv[:len(old)]=old
            me.from_pydata(vv.tolist(),[],F.tolist());me.materials.append(o.material_slots[0].material);me.update()
        else:me=o.data.copy()
        # Copy the actual transform channels. Decomposing a new float32
        # Matrix back to Euler can introduce a second 1.2e-7 rotation.
        ob=o.copy();ob.data=me;skin.objects.link(ob)
        o.data.use_fake_user=True;ob["signed_print_mesh"]=o.data.name
        ob["owner"]=k;ob["group"]="C2 exterior"
        bpy.context.view_layer.update();apply_normal(ob,normals[k])
    S=bpy.data.collections.new("Reference stand — excluded from finish layer");sc.collection.children.link(S)
    pilot=read(reg["stand_seat"][0]);display=np.array(pilot["nominal_display"]);display[2,3]+=pilot["true_CAD_airframe_seating_dz"]
    # The R96 stand local coordinates and registered FS installation, not
    # the retired 12.44-g predecessor and not a guessed ground translation.
    art=read(reg["article"][0]);r=next(r for r in art["scenes"]["01 Flight"] if r["owner"]==STAND)
    stand=next(o for s in bpy.data.scenes if s.name.startswith("03 ") for o in s.objects if o.get("owner")==STAND)
    ob=bpy.data.objects.new("R96 reference stand",stand.data.copy());S.objects.link(ob)
    ob.matrix_world=Matrix(r["T"]);ob["owner"]=STAND;ob["group"]="Stand"
    cameras(sc,Matrix(display));setup(sc);sc.render.resolution_x,sc.render.resolution_y=sc.camera["res"]
    sc.view_layers.new("Belly — stand shown")
    sc.view_layers[AMS].layer_collection.children[S.name].exclude=True
    for layer in sc.view_layers:layer.use=layer.name==AMS
    sc["item_disposition"]=json.dumps(statuses,ensure_ascii=False)
    text=bpy.data.texts.new("C2 — READ FIRST")
    text.write(NOTE+"\nNo animation, load, hinge-fit, mechanism or print qualification.\n"
               +"Geometry trials in trials1/ have individual measured stops:\n"
               +"\n".join(f"{k} {v}: "+str(read(tr/(k+".json")).get("gate","")) for k,v in statuses.items())
               +"\nDo not confuse the absence of gear in this finish view with an installed repair.\n")
    for s in list(bpy.data.scenes):
        if s!=sc:bpy.data.scenes.remove(s)
    # Explicitly unlink all inherited text/status, and purge every unreferenced
    # hardware datablock. The deliverable is not the HOLD file with 'hide' set.
    for t in list(bpy.data.texts):
        if t!=text:bpy.data.texts.remove(t)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.window.view_layer=sc.view_layers[AMS];bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active;sp.shading.color_type="MATERIAL";sp.overlay.show_overlays=False
            sp.region_3d.view_perspective="CAMERA"
    fn=dst/FT
    if fn.exists():raise FileExistsError(fn)
    bpy.ops.wm.save_as_mainfile(filepath=str(fn),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(fn))
    if len(bpy.data.scenes)!=1 or bpy.data.libraries:raise ValueError("finish not self-contained")
    m=verify(bpy.data.scenes[NOTE],dst,tr,before)
    print("A REOPEN",h(fn),len(m["owners"]),"FS owners,",len(m["cameras"]),"cameras; smooth/sharp",
          m["smooth_max_deg"],m["hard_edges_with_identical_vectors"],flush=True)


def views(tr,out):
    out.mkdir(exist_ok=False,parents=True)
    scenes={s.name:s for s in bpy.data.scenes}
    sc=next(s for s in scenes.values() if s.name==NOTE) if NOTE in scenes else next(s for s in scenes.values() if s.name.startswith("01c"))
    rows=[];keys=sorted(o["key"] for o in sc.objects if o.type=="CAMERA" and "key" in o)
    for name in keys:
        active=sc
        if NOTE not in scenes:
            prefix="03c" if name=="gear-up-underside" else "02c" if name.startswith("glitch") else "01c"
            active=next(s for s in scenes.values() if s.name.startswith(prefix))
        bpy.context.window.scene=active;layer=active.view_layers["Belly — stand shown" if name=="belly-stand-shown" else AMS]
        bpy.context.window.view_layer=layer;layer.update()
        cam=next(o for o in active.objects if o.get("key")==name);active.camera=cam;setup(active)
        flat=name.startswith("exterior-flat-")
        for o in layer.objects:
            if o.type!="MESH":continue
            for m in o.modifiers:
                if m.name.startswith("C2 / display-only"):m.show_render=m.show_viewport=not flat
            o.data.polygons.foreach_set("use_smooth",np.full(len(o.data.polygons),not flat,dtype=bool));o.data.update()
        active.display.shading.color_type="SINGLE" if name!="owner-angle" and not name.startswith("belly-stand-") else "MATERIAL"
        active.display.shading.single_color=(.62,.62,.62)
        active.render.resolution_x,active.render.resolution_y=cam["res"]
        active.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True,scene=active.name,layer=layer.name)
        rows.append(dict(key=name,scene=active.name,layer=layer.name,sha256=h(active.render.filepath)))
    if len(rows)!=22:raise ValueError("camera set incomplete")
    write(out/"rendered.json",rows)
    print("RENDERED",len(rows),"camera/view-layer outputs; no shading change saved",flush=True)


if __name__=="__main__":
    job,tr,dst=sys.argv[sys.argv.index("--")+1:]
    if not bpy.app.background:raise RuntimeError("headless only")
    {"prepare":prepare,"finish":build,"views":views}[job](Path(tr),Path(dst))
