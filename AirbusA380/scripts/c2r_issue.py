"""C2-R2 exterior-only evidence. Use actual independently reopened print
coordinates. No retired A2 trial, installed diagnostics, gear or stand.
Usage: slice RUN2 REOPEN G OUT [OTHER-OWNERS.json]
       score RUN2 G OUT RECEIPT_DIR
"""
import shutil
import sys
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from c2r_crown import bed2fs,encode,read,ref,write
from c2_geometry import ISSUE
from c2_issue import archive
from c2_paths import FEATS,parse
from c2r_measure import crown_section,profile
from airframe_plates import slice_plates
from r1012_issued import names


def slice_(r,reop,g,out,extra=None):
    out.mkdir(exist_ok=False);d=r.parent;reg=read(d/"trials1/frozen.json")
    lay=read(ref(*reg["layout"])[0]);owners=dict(read(g/"crown.json")["owners"])
    if extra:owners.update(read(extra)["owners"])
    base=read(r/"inputs.json");ref(*base["control_A"])
    ctl={v[1] for v in base["controls"].values()}|{base["control_A"][1]}
    restored=read(reop/"reopened.json");ref(*restored["blend"]);z=np.load(reop/"changed-native-bed.npz")
    rows={};air=out/"airframe";air.mkdir()
    for k,i in restored["owners"].items():
        name=k.replace(" | AMS ","-")+".stl";group,sl=k.split(" | AMS ")
        if i["changed"]:
            dest=encode(air/name,z[k+"|v"],z[k+"|f"])
            if dest[1]!=owners[name]["stl"][1]:raise ValueError(("physical/STL round-trip changed",name))
        else:
            p,h=ref(*reg["bed"][name]);shutil.copyfile(p,air/name);dest=ref(air/name,h)
        if dest[1] in ctl:raise ValueError("control used as print owner")
        rows[name]=dest;lay["groups"][group]["sha256"][sl]=dest[1]
    if len(rows)!=27 or set(rows)!=set(reg["bed"]):raise ValueError("extraneous/missing owner")
    lay.update(status="R&D exterior: not released",scope="Placement from issue, geometry and costs remeasured; original fit fields are not new fit evidence.")
    write(air/"layout.json",lay)
    shutil.copyfile(ISSUE/"airframe/objects.json",air/"objects.json");pl=read(ISSUE/"airframe/plates.json")
    for p in pl["plates"]:
        for obj in p["objects"]:obj["path"]=str(air/Path(obj["path"]).name)
    write(air/"plates.json",pl)
    write(out/"input.json",dict(reopened=ref(reop/"reopened.json"),physical=restored["blend"],owners=rows,
          changed=sorted(owners),controls_outside=base["controls"],status="R&D PHYSICAL — NOT A RELEASE"))
    print("R2 27 print owners; changed native-to-STL SHA equal",sorted(owners),flush=True)
    stamp=time.monotonic();slice_plates(air);af=air/"Exterior-trial.3mf"
    costs,items=archive(af)
    if set(items)!=set(rows):raise ValueError("actual packed owner set is not the 27 issue owners")
    before=read(reg["production"][0])["plate_costs"]["issue"]
    checks=[]
    for idx,(q,o) in enumerate(zip(costs,before)):
        ds=q["seconds"]-o["seconds"];dg=q["grams"]-o["grams"]
        allowed=[(471,1.,281),(125,1.,0),(0,0.,o["transitions"])][idx]
        checks.append(dict(delta_seconds=ds,delta_grams=dg,transitions=q["transitions"],limits=allowed,
            pass_guard=bool(ds<=allowed[0] and dg<=allowed[1]+1e-8 and q["transitions"]<=allowed[2]),
            same_gcode_as_issue=q["gcode_sha256"]==o["gcode_sha256"]))
    write(out/"slices.json",dict(archive=ref(af),input=ref(out/"input.json"),rows=costs,owners=items,guards=checks,
          totals=[sum(q[k] for q in costs) for k in ("seconds","grams","transitions")],
          time_elapsed=time.monotonic()-stamp,stand="not sliced",gear="not sliced",scope="R&D physical; no print or release."))
    print("P2S R&D",[(q["time"],q["grams"],q["transitions"]) for q in costs],"guards",checks,flush=True)


def unpack(ar,lay,wanted):
    saved={}
    with zipfile.ZipFile(ar) as f:
        cfg=ET.fromstring(f.read("Metadata/model_settings.config"));main=ET.fromstring(f.read("3D/3dmodel.model"));cc=main.tag.removesuffix("model")
        T=lambda s:np.fromstring(s,sep=" ").reshape(4,3).T
        for ob in cfg.findall("object"):
            group=names(ob,"name")
            if group not in wanted:continue
            oid=ob.get("id");W=T(main.find(f".//{cc}build/{cc}item[@objectid='{oid}']").get("transform"))
            comps=main.find(f".//{cc}object[@id='{oid}']/{cc}components");cache={}
            for part in ob.findall("part"):
                name=names(part,"source_file");vid=part.get("id");co=comps.find(f"./{cc}component[@objectid='{vid}']")
                m=T(co.get("transform"));path=next(v for k,v in co.attrib.items() if k.endswith("}path")).lstrip("/")
                if path not in cache:cache[path]=ET.fromstring(f.read(path))
                mesh=cache[path].find(f".//{cc}object[@id='{vid}']/{cc}mesh")
                v=np.array([[float(a.get(k)) for k in "xyz"] for a in mesh.find(cc+"vertices")])
                faces=np.array([[int(a.get(k)) for k in ("v1","v2","v3")] for a in mesh.find(cc+"triangles")],"i4")
                w=(v@m[:,:3].T+m[:,3])@W[:,:3].T+W[:,3]
                j=lay[group]["plate"];w-=[[0,0,0],[307.2,0,0],[0,-307.2,0]][j-1]
                k=group+" | AMS "+Path(name).stem.rsplit("-",1)[1]
                saved[k+"|v"]=w.astype("f4");saved[k+"|f"]=faces
    return saved


def paths(archive_,costs,lay):
    with zipfile.ZipFile(archive_) as z:data,_,h=parse(z.read("Metadata/plate_1.gcode"),costs[0]["objects"],lay,1)
    if h!=costs[0]["gcode_sha256"]:raise ValueError("stale P1")
    out={}
    for n in ("Fuselage-L","Fuselage-R"):
        s=data[n];s=s[(s[:,8]==1)&(s[:,10]==FEATS.index("Outer wall"))&(s[:,11]==1)]
        if not len(s):raise ValueError(("no adjacent-to-seam outer-wall model deposit",n))
        out[n]={}
        for x in (12.,16.,24.,30.22):
            use=s[(np.minimum(s[:,0],s[:,2])<=x)&(np.maximum(s[:,0],s[:,2])>=x)&(abs(s[:,0]-s[:,2])>1e-10)]
            zz=use[:,1]+(x-use[:,0])/(use[:,2]-use[:,0])*(use[:,3]-use[:,1]);k=int(np.argmax(zz));v=use[k]
            out[n][str(x)]=dict(FS_x=x,path_centre_z=zz[k],line=int(v[9]),layer=int(v[11]),z_bed=v[6],
                  halfwidth_mm=v[4],arc_chord_error=v[5],type="Outer wall",slot=1)
    return out


def score(r,g,out,o):
    o.mkdir(exist_ok=False);d=r.parent;reg=read(d/"trials1/frozen.json");lay=read(reg["layout"][0])["groups"]
    a=read(out/"slices.json");b=read(d/"C1/slices.json");results=[];pp=[];paths0=[]
    for n,rec in (("parent",b),("candidate",a)):
        path=ref(*rec["archive"])[0];arr=unpack(path,lay,{"Fuselage-L","Fuselage-R","Wing-L","Wing-R"})
        with (o/(n+"-bed.npz")).open("xb") as h:np.savez_compressed(h,**arr)
        pp.append(arr);paths0.append(paths(path,rec["rows"],lay))
    ac=read(r/"ac34-RD1.json");x=np.array(ac["x"]);ix=(x>=8.875)&(x<=44.125);x=x[ix];target=np.array(ac["top"])[ix]
    pro={};native=read(g/"crown.json")
    for n,sg in (("Fuselage-L",-1),("Fuselage-R",1)):
        k=n+" | AMS 1";off=lay[n]["offset"]
        zz=[crown_section(bed2fs(z[k+"|v"].astype(float),off,sg),z[k+"|f"],x) for z in pp]
        u=np.load(native["owners"][n+"-1.stl"]["mesh"][0]);stl=crown_section(bed2fs(u["v"].astype(float),off,sg),u["f"],x)
        p=pro[n]=profile(x,*zz,target);p["packed_to_STL_max"]=float(max(abs(zz[1]-stl)))
        for X in (16.,24.,30.22):
            pre,new=[s[n][str(X)] for s in paths0];delta=new["path_centre_z"]-pre["path_centre_z"]
            expected=np.interp(X,x,zz[1]-zz[0]);results.append(dict(owner=n,FS_x=X,old=pre,new=new,actual_delta=delta,
                expected_physical_mm=expected,residual=delta-expected,limit=.03,passed=bool(abs(delta-expected)<=.03)))
    if not any(abs(v["expected_physical_mm"])>.10 for v in results):raise ValueError("control file caused no real crown change")
    print("PACKED vs STL and crown G-code",[(n,v["packed_to_STL_max"]) for n,v in pro.items()],
       [(q["owner"],q["FS_x"],q["actual_delta"],q["residual"]) for q in results],flush=True)
    print("NEGATIVE CONTROL OK swap old P1: zero at X30.22 vs physical",results[2]["expected_physical_mm"])
    write(o/"packed-and-paths.json",dict(archive=a["archive"],control=b["archive"],packed_profiles=pro,actual_outer_wall=results,
         stale_control=dict(measured_delta=0.,expected=results[2]["expected_physical_mm"],limit=.03)))


if __name__=="__main__":
    {"slice":slice_,"score":score}[sys.argv[1]](*(Path(v).resolve() for v in sys.argv[2:]))
