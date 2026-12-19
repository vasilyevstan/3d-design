"""C2-R2 Blender-only I/O. Use -- parents|build|check|views RUN2 [TRIAL].
Factory-startup for build. Parents must run on the signed HOLD file. Never
open, save over or copy the Run 1 control as the basis for the new scene.
"""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
import c2_present as old

LABEL="R&D PHYSICAL — NOT A RELEASE"
FN="MERIDIAN-380-C2-exterior-RD.blend"


def parents(r):
    d=r.parent
    _,obs,f=old.original(d/"trials1");before=old.read(d/"before-A6.json")
    arrays={};meta={};materials={}
    for k,o in obs.items():
        if old.identity(o)!=before[k]["mesh"]:raise ValueError(("not the original physical parent",k))
        arrays[k+"|v"],arrays[k+"|f"]=old.mesh(o)
        mat=o.material_slots[0].material;materials[mat.name]=list(mat.diffuse_color)
        meta[k]=dict(location=list(o.location),scale=list(o.scale),rotation=list(o.rotation_euler),
            rotation_mode=o.rotation_mode,material=mat.name,matrix=before[k]["matrix"],source=before[k]["mesh"])
    stand=next(o for s in bpy.data.scenes if s.name.startswith("03 ") for o in s.objects if o.get("owner")==old.STAND)
    arrays["stand|v"],arrays["stand|f"]=old.mesh(stand)
    path=r/"signed-native-bed.npz"
    with path.open("xb") as h:np.savez_compressed(h,**arrays)
    old.write(r/"signed-native.json",dict(parent=f["HOLD"],native=[str(path),old.h(path)],owners=meta,materials=materials))
    print("R2 PARENT: 27 signed physical datablocks verified, no display mesh read",old.h(path),flush=True)


def fastmesh(name,v,f):
    v=np.ascontiguousarray(v,"f4");f=np.ascontiguousarray(f,"i4")
    m=bpy.data.meshes.new(name);m.vertices.add(len(v));m.vertices.foreach_set("co",v.ravel())
    m.loops.add(3*len(f));m.loops.foreach_set("vertex_index",f.ravel())
    m.polygons.add(len(f));m.polygons.foreach_set("loop_start",np.arange(0,3*len(f),3,dtype="i4"))
    m.update(calc_edges=True);return m


def display_carrier(ob,master):
    """Keep the original object.data exportable. Only its modifier reads
    the on-plane corner samples; turning off the modifier shows the actual
    signed triangles. The sampler is unlinked from every scene/plate."""
    carrier=bpy.data.objects.new("Normal samples only / "+ob["owner"],ob.data)
    ob.data=master
    group=bpy.data.node_groups.new("On-plane samples / "+ob["owner"],"GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):
        group.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    get=group.nodes.new("GeometryNodeObjectInfo");get.transform_space="ORIGINAL"
    get.inputs["Object"].default_value=carrier;end=group.nodes.new("NodeGroupOutput")
    group.links.new(get.outputs["Geometry"],end.inputs["Geometry"])
    mod=ob.modifiers.new("C2 / display-only on-plane samples","NODES");mod.node_group=group
    ob.modifiers.move(len(ob.modifiers)-1,0)


def build(r,g,ledger,extra=None,dest=None,nd=None):
    dst=(dest or r)/FN
    if dst.exists():raise FileExistsError(dst)
    d=r.parent;reg=old.read(d/"trials1/frozen.json")
    parents=old.read(r/"signed-native.json");p,expected=parents["native"]
    if old.h(p)!=expected:raise ValueError("unregistered physical source")
    src=np.load(p);trial=old.read(g/"crown.json");data=dict(trial["owners"])
    if extra:data.update(old.read(extra)["owners"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.name=LABEL;sc["status"]=LABEL;sc["source"]=reg["production"][1];sc["source_ruling"]=old.h(g/"crown.json")
    layer=sc.view_layers[0];layer.name=old.AMS
    C=bpy.data.collections.new("C2 exterior / 27 physical print owners");sc.collection.children.link(C)
    mats={}
    for k,c in parents["materials"].items():
        a=mats[k]=bpy.data.materials.new(k);a.diffuse_color=c
    proxy=np.load(nd/"display-fs.npz") if nd else None
    normals=np.load(nd/"normals.npz") if nd else None
    for k,info in parents["owners"].items():
        name=k.replace(" | AMS ","-")+".stl"
        if name in data:
            p,h=data[name]["mesh"]
            if old.h(p)!=h:raise ValueError(("replaced physical owner",k))
            a=np.load(p);v,f=a["v"],a["f"]
        else:v,f=src[k+"|v"],src[k+"|f"]
        me=fastmesh("PHYSICAL / "+k,v,f);ob=bpy.data.objects.new(k,me);C.objects.link(ob)
        ob["owner"]=k;ob["group"]="C2 exterior";ob["variant"]=("R&D physical" if name in data else "signed parent")
        ob.rotation_mode=info["rotation_mode"];ob.rotation_euler=info["rotation"];ob.location=info["location"];ob.scale=info["scale"]
        me.materials.append(mats[info["material"]]);me.polygons.foreach_set("use_smooth",np.ones(len(f),bool))
        me.set_sharp_from_angle(angle=np.deg2rad(30.))
        if old.identity(ob)!=hashlib.sha256(v.astype("f4").tobytes()+f.astype("i4").tobytes()).hexdigest():
            raise ValueError(("native Blender I/O changed coordinates or winding",k))
        if nd:
            M=np.array(info["matrix"]);world=proxy[k+"|v"];ff=proxy[k+"|f"]
            if len(world)<len(v) or np.max(abs(v@M[:3,:3].T+M[:3,3]-world[:len(v)]))>.00003:raise ValueError(("different shaded source",k))
            if len(world)>len(v):
                local=(world-M[:3,3])@np.linalg.inv(M[:3,:3]).T;local[:len(v)]=v
                di=fastmesh("DISPLAY only / "+k,local,ff);di.materials.append(mats[info["material"]])
                ob.data=di
            elif not np.array_equal(f,ff):raise ValueError("unregistered display change")
            bpy.context.view_layer.update();old.apply_normal(ob,normals[k])
            if ob.data!=me:display_carrier(ob,me)
            if ob.data!=me:raise ValueError(("render carrier replaced print master",k))
    if nd:sc["normal_source"]=str(nd)
    S=bpy.data.collections.new("Reference stand — excluded from finish layer");sc.collection.children.link(S)
    stand=fastmesh("Reference stand",src["stand|v"],src["stand|f"]);ob=bpy.data.objects.new(old.STAND,stand);S.objects.link(ob)
    ob["owner"]=old.STAND;ob["group"]="Stand";stand.materials.append(mats["White"])
    art=old.read(reg["article"][0]);s=next(o for o in art["scenes"]["01 Flight"] if o["owner"]==old.STAND)
    ob.matrix_world=Matrix(s["T"])
    p=old.read(reg["stand_seat"][0]);display=np.array(p["nominal_display"]);display[2,3]+=p["true_CAD_airframe_seating_dz"]
    old.cameras(sc,Matrix(display));old.setup(sc)
    sc.view_layers.new("Belly — stand shown")
    layer.layer_collection.children[S.name].exclude=True
    for l in sc.view_layers:l.use=l.name==old.AMS
    # For opening, show the entire aircraft in true four-colour material, not
    # the 14.8-mm cropped diagnostic. Keep all 22 evidence cameras intact.
    full=old.camera(sc,sc.collection.children["Registered evidence cameras"],"full-four-colour",
                    (-180,-260,165),(94,0,20),241)
    full["res"]=[1600,1000];sc.camera=full
    sc.render.resolution_x,sc.render.resolution_y=full["res"]
    t=bpy.data.texts.new("failures.json");t.write(Path(ledger).read_text());sc["failures_sha256"]=old.h(ledger)
    bpy.data.texts.new("READ FIRST").write(LABEL+"\nAll 27 exterior objects store their actual print triangles in object.data. "
       "Four AMS materials. Disable the C2 display-only modifiers for original triangle faces. "
       "No physical print, gear, motion or release claim. See failures.json. The reference stand is on a separate layer.\n")
    bpy.context.window.view_layer=layer;bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active;sp.shading.color_type="MATERIAL";sp.overlay.show_overlays=False;sp.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    print("R2 SAVED PHYSICAL",dst,old.h(dst),flush=True)


def check(r,out):
    out.mkdir(exist_ok=False)
    if Path(bpy.data.filepath).name!=FN or bpy.data.libraries:raise ValueError("wrong or linked inspection file")
    sc=bpy.context.scene;view=sc.view_layers[old.AMS];bpy.context.window.view_layer=view;view.update()
    p=old.read(r/"signed-native.json")["owners"];obs={o.get("owner"):o for o in view.objects if o.type=="MESH"}
    if sc.name!=LABEL or set(obs)!=set(p) or len(bpy.data.scenes)!=1 or not bpy.data.texts.get("failures.json"):
        raise ValueError("inspection inventory/status mismatch")
    a={};rows={};b={};delta={}
    display=np.load(Path(sc["normal_source"])/"display-fs.npz") if "normal_source" in sc else None
    for k,o in obs.items():
        from types import SimpleNamespace
        physical=SimpleNamespace(data=bpy.data.meshes[o["signed_print_mesh"]]) if o.get("signed_print_mesh") else o
        v,f=old.mesh(physical);M=np.array(o.matrix_world);i=old.identity(physical);sig=p[k]["source"]
        if M.tolist()!=p[k]["matrix"] or o.material_slots[0].name!=p[k]["material"]:raise ValueError(("wrong registration",k))
        if o.get("variant")=="signed parent" and i!=sig:raise ValueError(("changed held owner",k))
        if o.get("variant")!="signed parent" and i==sig:raise ValueError(("control substituted",k))
        a[k+"|v"],a[k+"|f"]=v@M[:3,:3].T+M[:3,3],f
        if display is not None:
            if o.get("signed_print_mesh") or physical is not o:raise ValueError(("master hidden beneath a display replacement",k))
            evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get());vv,ff=old.mesh(evaluated)
            if not np.array_equal(ff,display[k+"|f"]):raise ValueError(("failed evaluated display triangles",k))
            error=float(np.linalg.norm(vv@M[:3,:3].T+M[:3,3]-display[k+"|v"],axis=1).max())
            if error>3e-5:raise ValueError(("evaluated shading carrier drift",k,error))
            delta[k]=error
        if o.get("variant")!="signed parent":
            b[k+"|v"],b[k+"|f"]=v,f
        rows[k]=dict(physical=i,source=sig,changed=i!=sig,verts=len(v),triangles=len(f),matrix=M.tolist())
    for name,val in (("native-fs",a),("changed-native-bed",b)):
        with (out/(name+".npz")).open("xb") as z:np.savez_compressed(z,**val)
    failure=bpy.data.texts["failures.json"].as_string()
    if hashlib.sha256(failure.encode()).hexdigest()!=sc["failures_sha256"]:raise ValueError("ledger changed")
    shade=None
    if "normal_source" in sc:
        nd=Path(sc["normal_source"]);pairs=np.load(nd/"edge-pairs.npz");names=pairs["names"].tolist()
        ns=np.vstack([old.norms(obs[k]) for k in names]);a0,b0,a1,b1=pairs["p"].T
        def diff(a,b):
            return np.degrees(np.arctan2(np.linalg.norm(np.cross(ns[a],ns[b]),axis=1),(ns[a]*ns[b]).sum(1)))
        dg=np.maximum(diff(a0,b0),diff(a1,b1));sharp=pairs["hard"];cross=pairs["cross"]
        shade=dict(smooth_max_deg=float(dg[~sharp].max()),cross_max_deg=float(dg[cross&~sharp].max()),
             sharper_than_30_equal=int((dg[sharp]<1e-4).sum()),smooth_pairs=int(sum(~sharp)),sharp_pairs=int(sum(sharp)))
        print("G-S9 READBACK",shade,flush=True)
    old.write(out/"reopened.json",dict(blend=[bpy.data.filepath,old.h(bpy.data.filepath)],owners=rows,shading=shade,
        visible_materials=sorted({o.material_slots[0].name for o in obs.values()}),cameras=sorted(o.name for o in sc.objects if o.type=="CAMERA"),
        display_only_max_FS_roundoff_mm=delta,controls_in_scene=[],ledger=sc["failures_sha256"],status=LABEL))
    print("R2 REOPEN physical / changed / unmodified",len(rows),sum(v["changed"] for v in rows.values()),
          sum(not v["changed"] for v in rows.values()),old.h(bpy.data.filepath),flush=True)


def views(r,out,keys=None):
    out.mkdir(exist_ok=False);sc=bpy.context.scene
    cams={o.get("key"):o for o in sc.objects if o.type=="CAMERA"}
    if "full-four-colour" not in cams:
        cams["full-four-colour"]=old.camera(sc,sc.collection,"full-four-colour",(-180,-260,165),(94,0,20),241)
    if keys:cams={k:cams[k] for k in keys}
    rows={};control_displays={o:o.data for o in sc.objects if o.type=="MESH" and o.get("signed_print_mesh")}
    for name,cam in sorted(cams.items()):
        l=sc.view_layers["Belly — stand shown" if name=="belly-stand-shown" else old.AMS]
        bpy.context.window.view_layer=l;l.update();sc.camera=cam;old.setup(sc)
        for layer in sc.view_layers:layer.use=layer==l
        for flat in (False,True):
            for o in l.objects:
                if o.type!="MESH":continue
                for mod in o.modifiers:
                    if mod.name.startswith("C2 / display-only"):mod.show_render=mod.show_viewport=not flat
                if o in control_displays:o.data=bpy.data.meshes[o["signed_print_mesh"]] if flat else control_displays[o]
                o.data.polygons.foreach_set("use_smooth",np.full(len(o.data.polygons),not flat,dtype=bool));o.data.update()
            sc.display.shading.color_type="MATERIAL" if name in ("owner-angle","full-four-colour") else "SINGLE"
            sc.display.shading.single_color=(.62,.62,.62);sc.render.resolution_x,sc.render.resolution_y=cam["res"]
            key=name+("-physical-flat" if flat else "-30deg");sc.render.filepath=str(out/(key+".png"))
            l.update();bpy.ops.render.render(write_still=True,scene=sc.name,layer=l.name);rows[key]=dict(
               hash=old.h(sc.render.filepath),camera=list(map(list,cam.matrix_world)),resolution=list(cam["res"]),
               projection=cam.data.type,ortho_scale=cam.data.ortho_scale,lens=cam.data.lens,
               clip=[cam.data.clip_start,cam.data.clip_end],layer=l.name,shadows=sc.display.shading.show_shadows,
               shading="actual native triangles" if flat else "evaluated 30-degree normals")
    old.write(out/"index.json",rows)


if __name__=="__main__":
    mode,*args=sys.argv[sys.argv.index("--")+1:]
    def stage(r,g,ledger,dest,*more):
        dest.mkdir(exist_ok=False);build(r,g,ledger,more[0] if more else None,dest)
    def final(r,g,ledger,nd,*more):
        build(r,g,ledger,more[0] if more else None,nd=nd)
    def wingview(r,nd):
        # Same sealed W-M meshes as the failed sliced trial; change only
        # presentation provenance. This is not a second geometry attempt.
        dest=r/"wing-inspection";dest.mkdir(exist_ok=False);q=old.read(r/"failures.json")
        q["physical_selection"]="Both R2-1G crown and W-M terminal/pylon trial physically installed for inspection only."
        q["decisions"]["W-M_wing"]="PHYSICAL TRIAL ONLY: layers 767–809 fail G-W6; P3 costs +13 s (limit +0)."
        q["A5"]["status"]=q["decisions"]["W-M_wing"];q["canonical_exterior"]=old.read(r/"reopened/reopened.json")["blend"]
        log=dest/"failures.json";old.write(log,q)
        build(r,r/"G16",log,r/"W-M-fitted/wing.json",dest,nd)
    def wingframes(r,out):views(r,out,("full-four-colour","exterior-flat-front","exterior-flat-side-R","exterior-flat-q34-front-low"))
    {"parents":parents,"stage":stage,"build":build,"final":final,"check":check,"views":views,
     "wingview":wingview,"wingframes":wingframes}[mode](*(Path(v).resolve() for v in args))
