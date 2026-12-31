"""C35: prepare and slice one cache-free project per changed plate.

OUT is the geometry directory, with ../c33-project.3mf from af2a5e5.
Use `prepare OUT PLATE [fallback]`, then `slice OUT PLATE [fallback]`.
The counter is per plate, never reset by regenerating the project.
"""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
import trimesh

import c34slice as old
import c30slice_lib as cli
from c35wing import BASE, FORE, HANDS, TABLE, S, box, load, mesh, union, frame, sha

X=old.X
NS=X.NS3
SET="Metadata/project_settings.config"
PROFILE="Metadata/layer_heights_profile.txt"
MAIN,CFG=old.MAIN,old.CFG
WINGS={"PW-R":"R","PW-L":"L"}
PLATES=("PW-R","PW-L","PE","P1","PB-C35")
LIMITS={"PW-R":(10800,45,40),"PW-L":(10800,45,40),"PE":(17909,99.14,105),
        "P1":(45000,300,186),"PB-C35":(2700,25,0),"kit":(156600,930,1050)}
FROZEN=BASE/"Boeing747.gcode.3mf"


def read(p):
    return json.loads(p.read_text())


def project(out,plate,trial):
    assert plate in PLATES and trial in ("primary","fallback")
    return out/plate/trial


def pose(side):
    # In the R view, X runs right, s is towards the front of the bed.
    o,r=frame(side)
    r[1]*=-HANDS[side]
    assert abs(np.linalg.det(r)-1.)<1e-9
    return r,np.array([-89.25,128.+23*HANDS[side],0.])-r@o


def engine_frame(name):
    # c32p3 applied a common +2.50 mm Y to the entire C31 plate.
    # old.frame only accounts for that shift for the two wing objects.
    rot,off=old.frame(name)
    return rot,off+[0.,2.50,0.]


def register_pe(out):
    w=project(out,"PE","primary")
    src=w/"input.3mf"
    data=read(w/"recipe.json")
    assert sha(src)==data["project"]
    g=read(out/"geometry.json")
    poses={}
    with zipfile.ZipFile(src) as z:
        for o in X.plate_objects(src,1):
            name=o["name"]
            rot,off=engine_frame(name)
            bed=np.vstack([X.to_bed(X.read_part(z,c["path"],c["cid"])[0],
                                     c["T"],o["T"],o["org"]) for c in o["comps"]])
            model=np.vstack([mesh(load(out/"stl"/it["stl"])).vertices
                             for it in g["parts"][name]])@rot.T
            def error(p):
                return max(np.max(abs(f(bed,axis=0)-f(model,axis=0)-p)) for f in (np.min,np.max))
            assert error(off)<.0001 and error(old.frame(name)[1])>2.49
            print(f"GATE PE registration {name} PASS / NEGATIVE CONTROL OK: "
                  f"{error(off):.7f} mm; missing common shift {error(old.frame(name)[1]):.5f}")
            poses[name]=[rot.tolist(),off.tolist()]
    assert len(poses)==4
    data["placements"]=poses
    (w/"recipe.json").write_text(json.dumps(data,indent=1))


def paint(m,g,side):
    o,r=frame(side)
    tri=m.triangles
    center=m.triangles_center
    z=(tri-o)@r[2]
    normal=m.face_normals@r[2]
    tags=np.full(len(tri),"",dtype=object)
    tabs=[]
    for tab in g["canoe_tabs"]["Wing_"+side]:
        x=tab["te"]*S
        y=tab["yc"]*S
        etc=(abs(abs(center[:,1])-y)<tab["W"]*S*.51)&(center[:,0]>x+.30)&(center[:,0]<x+3.01*S)
        down=etc&(normal<-.4)
        start=z[down].min()
        sel=down&(z.max(1)<=start+2.+1e-5)
        assert sel.any() and np.array_equal(sel,down)
        tags[sel]=' paint_supports="4"'
        tabs.append(dict(start=float(start),end=float(start+2),x=x,y=y,width=tab["W"]*S,
                         faces=int(sel.sum())))
    # The aft-facing TE faces follow the swept blade. Do not select aft
    # walls of sockets, lamp recesses or grooves within the chord.
    vs=m.vertices
    y=abs(vs[:,1])
    bins=np.floor(y*2.).astype(int)
    trailing=np.zeros(bins.max()+1)
    np.maximum.at(trailing,bins,vs[:,0])
    rows=np.flatnonzero(trailing>0)
    te=np.interp(abs(center[:,1])*2.-.5,rows,trailing[rows])
    seam=(m.face_normals[:,0]>.52)&(center[:,0]>=te-1.)&(z.min(1)>.01)
    assert seam.any()
    tags[seam]+=' paint_seam="4"'
    return tags,dict(tabs=tabs,seam=int(seam.sum()))


def meta(parent,k,v):
    e=next((e for e in parent.findall("metadata") if e.get("key")==k),None)
    if e is None:
        e=ET.Element("metadata",key=k)
        parent.insert(0,e)
    e.set("value",str(v))


def xml(e):
    return ET.tostring(e,encoding="utf-8",xml_declaration=True)


def model_text(v,f,tags=None):
    if tags is None:
        return old.mesh(v,f)
    verts="".join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>\n' for x,y,z in v)
    faces="".join(f'<triangle v1="{i}" v2="{j}" v3="{k}"{tag}/>\n'
                  for (i,j,k),tag in zip(f,tags,strict=True))
    return f"<mesh><vertices>{verts}</vertices><triangles>{faces}</triangles></mesh>"


def fore_blocker(g,vertices,coupon):
    # Preserve the J1 slit and all non-wing socket exclusions. No old
    # wing slab, mortises, windows, pad rings or wing gear blockers.
    G=old.G
    lower=8*S
    span=abs(vertices[:,1]).max()+1
    if coupon:
        return box([152,-span,lower],[178,span,31+TABLE])
    slab=box([-1,-span,lower],[vertices[:,0].max()+1,span,vertices[:,2].max()+1])
    slit=box([G.X_CUT+.2,G.KEY_Y-.7,lower-1],[G.X_CUT+19,G.KEY_Y+.7,G.KEY_Z-G.KEY_H/2+.35])
    tools=[slab-slit,old.B.stand(g)[0],box([-S,-15*S,0],[10*S,15*S,40*S])]
    for name,b in old.LOG["p1_blockers"]["gear_socket_bbox"].items():
        if not name.endswith("_Wing"):
            tools.append(box(np.array(b[:3])-[.3,.3,.65],np.array(b[3:])+[.3,.3,.05]))
    return union(tools)


def grid():
    # Use integer microns for ceil; floating 3.200000000000001/.2
    # must not trigger a seventeenth course.
    with zipfile.ZipFile(FROZEN) as z:
        src=z.read("Metadata/plate_1.gcode")
    assert old.sha(src).startswith("530928e7")
    tops=np.unique([round(float(v)*1000) for v in re.findall(rb"(?m)^; Z_HEIGHT: ([\d.]+)",src)])
    zb=int(np.ceil((22+TABLE+old.frame(FORE)[1][2])/.1))*100+740
    zg=int(tops[tops>=zb+3000][0])
    count=(zg-zb+199)//200
    step=(zg-zb)/(1000.*count)
    assert (zb,zg,count)==(10740,13940,16) and .1<step<=.2
    return zb/1000.,zg/1000.,count,step


def body(out,g,coupon):
    rot,off=old.frame(FORE)
    if coupon:
        crop=box([152,-40,0],[178,40,31+TABLE])
        parts=[load(out/"stl"/q["stl"])^crop for q in g["parts"][FORE]]
        # White only, including the portion of the green band below Z31.
        piece=mesh(union([m for m in parts if m.volume()>1e-7]))
        assert piece.is_volume and np.allclose(piece.bounds[:,0],[152,178])
        slots={1:(piece.vertices,piece.faces)}
    else:
        slots,_=X.kit_slots(out,FORE)
    vertices=np.vstack([v for v,f in slots.values()])
    assert abs(vertices[:,2].min()+off[2])<.00001
    height=vertices[:,2].max()+off[2]
    v=mesh(fore_blocker(g,vertices,coupon))
    slots[7]=(v.vertices,v.faces)
    zb,zg,count,step=grid()
    b,e=zb-.74,zg-.74
    # Explicit levels in object Z. Keep the two steps between, not
    # over, adjacent layer sampling points as on the C34 aft grid.
    profile=[0.,.10,b-.0125,.10,b,step,e-.0125,step,e,.24,height,.24]
    settings=dict(support_top_z_distance="0.20",
                  support_interface_top_layers="3",support_interface_spacing="0",
                  support_interface_pattern="concentric",
                  support_object_xy_distance="0.35",support_on_build_plate_only="1",
                  support_type="tree(auto)",raft_layers="2",enable_support="1")
    return slots,rot,off,settings,profile


def prepare(out,plate,trial):
    assert all("PASS / NEGATIVE CONTROL OK" in s for s in read(out/"cad-gates.json")["gates"])
    g=read(out/"geometry.json")
    if g["c35"].get("revision")=="L4":
        assert plate in WINGS and trial=="primary"
    w=project(out,plate,trial)
    w.mkdir(parents=True,exist_ok=False)
    src=out.parent/"c33-project.3mf"
    wing=plate in WINGS
    engines=plate=="PE"
    coupon=plate=="PB-C35"
    fallback=trial=="fallback"
    if fallback:
        assert plate=="PW-R" and read(project(out,plate,"primary")/"cost.json")["seconds"]>10800
    k=3 if wing or engines else 1
    objects=X.plate_objects(src,k)
    log=dict(plate=plate,trial=trial,source=sha(src))
    tags=profile=None
    if wing:
        side=WINGS[plate]
        name="Wing_"+side
        rot,off=pose(side)
        slots,_=X.kit_slots(out,name)
        m=trimesh.Trimesh(*slots[3],process=False)
        tags,log["paint"]=paint(m,g,side)
        settings=dict(brim_type="outer_only",brim_width="10",brim_object_gap="0.10",
                      wall_loops="3",sparse_infill_pattern="gyroid",sparse_infill_density="15%",
                      elefant_foot_compensation="0.15",enable_support="1",support_type="tree(manual)",
                      support_style="default",support_on_build_plate_only="1",support_top_z_distance="0.20",
                      support_interface_top_layers="2",support_filament="3",support_interface_filament="3")
        hull=sh.MultiPoint((m.vertices@rot.T+off)[:,:2]).convex_hull
        log["hull"]=hull.bounds
        assert hull.within(sh.box(10,10,246,246))
        assert abs((m.vertices@rot.T+off)[:,2].min())<1e-6
    elif engines:
        # PE is an exact subset of the archived P3 project. Do not
        # rebuild or re-centre a single engine component.
        name=None
        settings={}
    else:
        name=FORE
        slots,rot,off,settings,profile=body(out,g,coupon)
        log["grid"]=grid()
    if not engines:
        log.update(rot=rot.tolist(),offset=off.tolist(),settings=settings,profile=profile)
    objects=[o for o in objects if o["name"]==name or (engines and o["name"].startswith("Engine_"))]
    assert len(objects)==(4 if engines else 1)
    primary=objects[0]
    oid=primary["oid"]
    ids=[o["oid"] for o in objects]
    with zipfile.ZipFile(src) as z:
        files={p:z.read(p) for p in ("[Content_Types].xml","_rels/.rels","3D/_rels/3dmodel.model.rels",
                                    MAIN,CFG,SET)}
        for o in objects:
            for comp in o["comps"]:
                path=comp["path"]
                if path not in files:
                    files[path]=z.read(path)
    cfg=ET.fromstring(files[CFG])
    main=ET.fromstring(files[MAIN])
    def keep(parent,tag,key):
        for e in parent.findall(tag):
            if e.get(key) not in ids:
                parent.remove(e)
    resources=main.find(NS+"resources")
    keep(resources,NS+"object","id")
    build=main.find(NS+"build")
    keep(build,NS+"item","objectid")
    keep(cfg,"object","id")
    for item in build:
        obj=next(o for o in objects if o["oid"]==item.get("objectid"))
        t=obj["T"].copy()
        t[3]-=obj["org"]
        item.set("transform"," ".join(map(str,t.ravel())))
    obj=cfg.find(f"object[@id='{oid}']")
    comps=resources.find(f"{NS}object[@id='{oid}']/{NS}components")
    for key,value in settings.items():
        meta(obj,key,value)
    if coupon:
        meta(obj,"name",plate)
    total=0
    for i,comp in enumerate(() if engines else primary["comps"]):
        cid=comp["cid"]
        part=obj.find(f"part[@id='{cid}']")
        elem=comps.find(f"{NS}component[@objectid='{cid}']")
        slot=(3,1)[i] if wing else int(cid)
        path=comp["path"]
        pat=fr'<object id="{cid}"[^>]*>.*?</object>'
        if slot not in slots:
            if coupon:
                obj.remove(part)
                comps.remove(elem)
                old.replace(files,path,pat,lambda _: "")
            else:
                total+=int(part.find("mesh_stat").get("face_count"))
            continue
        v,f=slots[slot]
        bed=v@rot.T+off
        if slot==7:
            bed[:,2]=np.maximum(0,bed[:,2])
        local=X.from_bed(bed,comp["T"],primary["T"],primary["org"])
        assert abs(X.to_bed(local,comp["T"],primary["T"],primary["org"])-bed).max()<1e-6
        raw=model_text(local,f,tags if wing and slot==3 else None)
        old.replace(files,path,pat,lambda q:re.sub("<mesh>.*?</mesh>",raw,q,flags=re.S))
        if wing:
            part.set("subtype","normal_part")
            meta(part,"name",name+("-Alloy" if slot==3 else "-Lights"))
            meta(part,"extruder",slot)
            for e in list(part.findall("metadata")):
                if e.get("key") not in ("name","extruder","matrix"):
                    part.remove(e)
        part.find("mesh_stat").set("face_count",str(len(f)))
        total+=len(f)
    if not engines:
        obj.find("metadata[@face_count]").set("face_count",str(total))
    for index,pl in enumerate(cfg.findall("plate"),1):
        if index!=k:
            cfg.remove(pl)
            continue
        for entry in list(pl):
            if entry.tag=="model_instance":
                if X.meta(entry,"object_id") not in ids:
                    pl.remove(entry)
            elif entry.get("key","").endswith("_file"):
                pl.remove(entry)
        meta(pl,"plater_id","1")
        meta(pl,"plater_name",plate)
    for a in cfg.findall("assemble"):
        cfg.remove(a)
    files[MAIN],files[CFG]=xml(main),xml(cfg)
    # ET only retains used namespace bindings. Keep the Bambu metadata namespace.
    if b"xmlns:BambuStudio=" not in files[MAIN]:
        files[MAIN]=files[MAIN].replace(b"<model ",b'<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ',1)
    for rel in ("_rels/.rels","3D/_rels/3dmodel.model.rels"):
        files[rel]=re.sub(rb'<Relationship Target="/([^"]+)"[^>]*/>',
                          lambda m:m[0] if m[1].decode() in files else b"",files[rel])
    proc=json.loads(files[SET])
    for key in ("wipe_tower_x","wipe_tower_y"):
        proc[key]=[proc[key][k-1]]
    if wing:
        proc.update(layer_height="0.20" if fallback else "0.16",initial_layer_print_height="0.20")
    elif engines:
        assert proc["layer_height"]=="0.24" and float(proc["initial_layer_print_height"])==.20
        assert proc["enable_prime_tower"]=="1"
    else:
        # Identical process. The mono-white coupon has no AMS changes
        # and Studio omits the tower without a process override.
        proc.update(independent_support_layer_height="0",enable_prime_tower="1")
        files[PROFILE]=("object_id=1|"+";".join(f"{v:.8f}" for v in profile)+"\n").encode()
    files[SET]=json.dumps(proc,indent=2).encode()
    target=w/"input.3mf"
    with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
        for path,b in files.items():
            z.writestr(path,b)
    copies=X.plate_objects(target,1)
    assert len(copies)==len(objects)
    if engines:
        with zipfile.ZipFile(src) as a,zipfile.ZipFile(target) as b:
            oldcfg=ET.fromstring(a.read(CFG))
            for ref,got in zip(objects,copies,strict=True):
                original=oldcfg.find("object[@id='%s']"%ref["oid"])
                new=cfg.find("object[@id='%s']"%got["oid"])
                assert xml(original)==xml(new) and X.meta(new,"brim_width")=="2"
                assert ref["name"]==got["name"]
                for ca,cb in zip(ref["comps"],got["comps"],strict=True):
                    assert a.read(ca["path"])==b.read(cb["path"])
                    v,_=X.read_part(a,ca["path"],ca["cid"])
                    aa=X.to_bed(v,ca["T"],ref["T"],ref["org"])
                    bb=X.to_bed(v,cb["T"],got["T"],got["org"])
                    assert np.max(abs(aa-bb))<1.e-6
    log["project"]=sha(target)
    (w/"recipe.json").write_text(json.dumps(log,indent=1))
    if engines:
        register_pe(out)
    print(plate,log.get("paint",profile),log["project"])


def slice_one(out,plate,trial):
    w=project(out,plate,trial)
    if read(out/"geometry.json")["c35"].get("revision")=="L4":
        assert plate in WINGS and trial=="primary"
        assert len(list(out.glob("*/*/slice.pid")))<2
        assert all("PASS / NEGATIVE CONTROL OK" in s for s in read(out/"cad-gates.json")["gates"])
        old_recipe=read(out.parent/"run3"/plate/trial/"recipe.json")
        recipe=read(w/"recipe.json")
        assert all(recipe[k]==old_recipe[k] for k in ("settings","rot","offset","profile","source"))
    assert sha(w/"input.3mf")==read(w/"recipe.json")["project"]
    jobs=list(w.parent.glob("*/slice.pid"))
    assert len(jobs)<2 and not (w/"slice.pid").exists()
    assert len(list(out.glob("*/*/slice.pid")))<6
    if trial=="fallback":
        assert not list(out.glob("*/fallback/slice.pid"))
    dest=w/"sliced.3mf"
    tmp=out.parent/"tmp"
    tmp.mkdir(exist_ok=True)
    cli.TMP=tmp
    system_tmp=Path(os.environ.get("TMPDIR",tmp))
    env=dict(os.environ,TMPDIR=str(tmp)+"/",TEMP=str(tmp),TMP=str(tmp))
    args=[cli.BS,"--slice","1","--export-3mf",str(dest),str(w/"input.3mf")]
    proc=subprocess.Popen(args,cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
    (w/"slice.pid").write_text(str(proc.pid))
    try:
        data=proc.communicate(timeout=2700)[0]
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for loc in {tmp,system_tmp}:
            cli.TMP=loc
            cli.clean_tmp(proc.pid)
    (w/"slice.log").write_bytes(data)
    if proc.returncode or not dest.exists():
        raise RuntimeError(data[-1800:].decode(errors="replace"))
    row=cli.plate_costs(dest)[1]
    row["seeded"]=row["changes"]+int(sum(v>0 for v in row["slots"])>1)
    row["archive"]=sha(dest)
    (w/"cost.json").write_text(json.dumps(row,indent=1))
    print(plate,row,flush=True)


if __name__=="__main__":
    cmd,out,plate,*opt=sys.argv[1:]
    {"prepare":prepare,"slice":slice_one}[cmd](Path(out).resolve(),plate,*(opt or ["primary"]))
