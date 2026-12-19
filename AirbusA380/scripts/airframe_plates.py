"""Build four-colour, seam-down airframe plate trials from registered real meshes.
Not a gear kit. Every colour partition is cut from its owning connected solid;
no painting, triangle concatenation to hide islands, or slicer auto-arrangement.
"""
import sys, hashlib, json, re, subprocess, zipfile
from pathlib import Path
import numpy as np
import trimesh
import manifold3d as md
from coupon_slice import BS,PATCH,preset

def build(src,out):
    out.mkdir(exist_ok=False,parents=True)
    parts=json.loads((src/"layout.json").read_bytes())["parts"]
    def get(n):
        rec=parts[n];p=src/rec["file"];assert hashlib.sha256(p.read_bytes()).hexdigest()==rec["sha256"]
        m=trimesh.load(p);s=md.Manifold(md.Mesh64(m.vertices.copy(),m.faces.astype(np.uint64)))
        assert s.status()==md.Error.NoError and s.volume()>0,n
        return s
    plates=[dict(plate_name=name,need_arrange=False,objects=[]) for name in
            ["A380 airframe trial - seam down", "A380 airframe trial - flying surfaces","A380 airframe trial - powerplants"]]
    spec={};report={};blocked={}
    def save(p,j):(out/p).write_text(json.dumps(j,indent=2)+"\n")
    def group(n,p,solids,rot,cx,cy):
        solids={k:v for k,v in solids.items() if not v.is_empty()}
        full=md.Manifold.batch_boolean(list(solids.values()),md.OpType.Add)
        components=[v.volume() for v in full.decompose() if v.volume()>1e-6]
        if len(components)!=1:
            blocked[n]=dict(reason="disconnected assembly",component_mm3=sorted(components,reverse=True));return
        ov=sum(v.volume() for v in solids.values())-full.volume()
        assert abs(ov)<1.e-4,(n,ov)
        b=np.array(full.rotate(rot).bounding_box()).reshape(2,3);off=np.r_[np.array([cx,cy])-b.mean(axis=0)[:2],-b[0,2]]
        xy=(b+off)[:,:2];assert xy.min()>5 and xy.max()<251
        for r in report.values():
            if r["plate"]==p:
                v=np.array(r["xy"]);assert np.any((xy[0]>v[1]+4)|(v[0]>xy[1]+4)),(n,r)
        idx=len(report)+1;files={}
        for k,m in solids.items():
            v=m.rotate(rot).translate(off).to_mesh64();tm=trimesh.Trimesh(np.asarray(v.vert_properties),np.asarray(v.tri_verts),process=False)
            path=out/f"{n}-{k}.stl";tm.export(path);files[k]=hashlib.sha256(path.read_bytes()).hexdigest()
            plates[p-1]["objects"].append(dict(path=str(path),count=1,filaments=[k],assemble_index=[idx]))
        report[n]=dict(plate=p,xy=xy.tolist(),rotation=rot,offset=off.tolist(),positive_components=1,overlap=ov,sha256=files)
        spec[str(idx)]=dict(name=n,extruder=max(solids,key=lambda k:solids[k].volume()),settings={"wall_loops":"3"})
    if "APU graphite floor" in parts or "FTS_fixed_lip" in parts:
        from airframe_joins import partition
        partition(get,parts,group,out)
        save("layout.json",dict(status="R10 joined exterior plate trial; motion plates excluded",groups=report,blocked=blocked))
        save("objects.json",spec);save("plates.json",dict(plates=plates))
        print("R10 AIRFRAME PLATES",list(report),"omitted disconnected",blocked,flush=True)
        if blocked:raise ValueError("unconnected groups; do not slice incomplete exterior")
        return plates
    def prism(g): # XZ silhouette extruded in -Y
        return g.rotate((90,0,0)).project().extrude(60).rotate((-90,0,0)).translate((0,-30,0))
    body=get("Pressure body | AC34 side and AC35 plan");pane=get("Cockpit and cabin glazing | real inlays")
    body+=pane
    fin=get("Vertical stabilizer")-body
    for sign,tag in ((-1,"L"),(1,"R")):
        # Side-depth colour band: difference against an inward copy makes
        # the outer lettering flush and preserves actual foil/crown shape.
        word=get("MERIDIAN"+str(sign))
        if sign>0:word=word.translate((19.2402,0,0))
        title=prism(word)^(body-body.translate((0,-sign*.62,0)))
        dark=(pane+title).trim_by_plane((0,sign,0),0)
        half=body.trim_by_plane((0,sign,0),0)
        red=fin.trim_by_plane((0,sign,0),0)
        white=prism(get("380"+str(sign)))^(red-red.translate((0,-sign*.58,0)))
        assert white.volume()>1 and title.volume()>3
        group("Fuselage-"+tag,1,{1:(half-dark)+white,2:dark,4:red-white},(90*sign,0,0),126,80 if sign<0 else 165)
        wing=(get("Wing "+tag)+get("Fence "+tag))-body
        tail=get("Horizontal stabilizer "+tag)-body
        group("Wing-"+tag,2,{3:wing},(90*sign,0,0),64 if sign<0 else 176,84)
        group("Stabilizer-"+tag,2,{3:tail},(90*sign,0,0),64 if sign<0 else 176,123)
        for lab in ("In","Out"):
            t=lab+tag;c=get("GP7270 fan cowl "+t);fan=get("Fan plane and spinner "+t)
            lip=get("Alloy intake lip "+t);core=get("Core exhaust "+t);pylon=get("Pylon "+t)
            metal=core+pylon+lip
            if lab=="In":metal+=get("Inboard reverser sleeve "+tag)
            for j in range(16):metal+=get("Fan rib "+t+str(j))
            # Join core to the inner pylon at 12 o'clock, inside existing cowl.
            b=c.bounding_box();x=b[0];y=(b[1]+b[4])/2;z=(b[2]+b[5])/2
            metal+=md.Manifold.cube((3,.85,3.8)).translate((x+10,y-.425,z+2.10))
            # Recess all interfaces so the slicer never chooses which body owns overlap.
            group("GP7270-"+t,3,{1:c-metal-fan,2:fan-metal,3:metal},(0,-90,0),
                  75 if sign<0 else 165,82 if lab=="In" else 156)
    save("layout.json",dict(status="diagnostic plate trials; keys, bays, load paths and deposited detail not certified",
                             groups=report,blocked=blocked));save("objects.json",spec);save("plates.json",dict(plates=plates))
    print("AIRFRAME PLATES",list(report),"omitted disconnected",blocked,flush=True)
    return plates

def run(out,name,args):
    r=subprocess.run(list(map(str,args)),cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (out/(name+".log")).write_bytes(r.stdout)
    if r.returncode:raise RuntimeError(r.stdout[-2000:])

def assemble_plates(out):
    def save(p,j):(out/p).write_text(json.dumps(j,indent=2)+"\n")
    m=preset("machine","Bambu Lab P2S 0.4 nozzle");m["printer_settings_id"]=m["name"]
    p=preset("process","0.12mm High Quality @BBL P2S");p.update(print_settings_id=p["name"],curr_bed_type="Textured PEI Plate",
         wall_generator="arachne",wall_loops="3",sparse_infill_density="15%",enable_support="0",enable_prime_tower="1",brim_type="no_brim")
    save("machine.json",m);save("process.json",p)
    for i,c in enumerate(["#F3F1E9","#383C42","#A9ADB2","#CF263B"],1):
        f=preset("filament","Bambu PLA Basic @BBL P2S");f.update(filament_colour=[c],default_filament_colour=[c],filament_settings_id=[f["name"]]);save(f"f{i}.json",f)
    run(out,"assemble",[BS,"--load-settings","machine.json;process.json","--load-filaments","f1.json;f2.json;f3.json;f4.json","--load-assemble-list","plates.json","--arrange","0","--orient","0","--export-3mf",out/"assembled.3mf"])
    run(out,"name",[sys.executable,PATCH,"assembled.3mf","trial.3mf","objects.json"])

def slice_plates(out):
    assemble_plates(out)
    run(out,"slice",[BS,"--slice","0","--export-3mf",out/"Exterior-trial.3mf",out/"trial.3mf"])
    with zipfile.ZipFile(out/"Exterior-trial.3mf") as f:
        for n in f.namelist():
            if re.fullmatch(r"Metadata/plate_\d+\.gcode",n):
                s=f.read(n).decode();t=re.findall(r"^T([0-3])\s*$",s,re.M)
                print(n, [line for line in s.splitlines() if "total estimated time:" in line or "total filament weight [g]" in line], "transitions",sum(a!=b for a,b in zip(t,t[1:])))
if __name__=="__main__":
    src,out=map(lambda p:Path(p).resolve(),sys.argv[1:3]);build(src,out)
    if "--slice" in sys.argv:slice_plates(out)
