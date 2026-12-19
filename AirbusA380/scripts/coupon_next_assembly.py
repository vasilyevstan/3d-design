"""Reassemble packed, transformed triangles; never substitute a root-only fixture for N1."""
import hashlib,json,sys,zipfile,math
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import manifold3d as md
from coupon_joints import _pose,_box

T18="f98fa7dc591b134fbe675525d270aff41f631bf8c2b5ea682f3f731376ef63a0"
def packed(p,i):
    a=p/f"slice{i}.3mf";sha=hashlib.sha256(a.read_bytes()).hexdigest()
    spec=next(iter(json.loads((p/"manifest.json").read_text()).values()))
    with zipfile.ZipFile(a) as z:
        root=ET.fromstring(z.read("3D/3dmodel.model"));cfg=ET.fromstring(z.read("Metadata/model_settings.config"))
        item,=root.findall("{*}build/{*}item");oid=item.get("objectid");solid={}
        for c in root.findall(f"{{*}}resources/{{*}}object[@id='{oid}']/{{*}}components/{{*}}component"):
            part=cfg.find(f"object[@id='{oid}']/part[@id='{c.get('objectid')}']")
            src=part.find("metadata[@key='source_file']").get("value")
            label=next(k for k,v in spec["parts"].items() if Path(v).name==src)
            path=next(v.lstrip("/") for k,v in c.attrib.items() if k.endswith("}path"))
            o=ET.fromstring(z.read(path)).find(f"{{*}}resources/{{*}}object[@id='{c.get('objectid')}']/{{*}}mesh")
            v=np.array([[float(el.get(t)) for t in "xyz"] for el in o.findall("{*}vertices/{*}vertex")])
            f=np.array([[int(el.get(t)) for t in ("v1","v2","v3")] for el in o.findall("{*}triangles/{*}triangle")])
            for el in [c,item]:
                m=np.fromstring(el.get("transform","1 0 0 0 1 0 0 0 1 0 0 0"),sep=" ")
                v=v@m[:9].reshape(3,3)+m[9:]
            v-=np.array([*spec["center"],0]);v,idx=np.unique(v,axis=0,return_inverse=True)
            mesh=md.Mesh64(v,np.asarray(idx[f],dtype=np.uint64));mesh.merge()
            obj=md.Manifold(mesh)
            if obj.status()!=md.Error.NoError:raise ValueError((label,obj.status()))
            solid[label]=obj
    return sha,spec,solid

def nose(t18,p,i):
    frozen,ts,t=packed(t18,1);assert frozen==T18
    sha,s,b=packed(p,i);h=s["trial_root_z"];seat=s["stop"]["neutral_to_contact_deg_about_axis"];e=s["trial_seated_tread_offset_x"]
    m=ts["mortise"];z=m["z"];top=m["top"]
    t["fork"]=t["fork"].translate((-11,0,z-m["thick"]))
    t["keeper"]=t["keeper"].translate((-18,0,-top)).rotate((180,0,0))
    t["crosspin"]=t["crosspin"].translate((-25,0,-.4)).rotate((0,0,90)).translate((0,0,z))
    rise=s.get("root_rise",0);truck={k:v.mirror((1,0,0)).translate((e,0,-rise)) for k,v in t.items()}
    # Remove only breakaway stems, behind the actual shoe/bearing faces.
    moving=_pose(b["strut"],h,seat).trim_by_plane((0,0,1),top-rise)
    cap=b["cassette"]
    if "pawl" in s:
        xx,yy,zz=s["pawl"]["reach_face_mm"]
        cap-=_box(xx-.3,xx+.3,yy-.50,yy,0,zz-.00001)
    assembly={**truck,"strut":moving}
    baseline={k:(v^cap).volume() for k,v in assembly.items()}
    bonded={k:(v^moving).volume() for k,v in truck.items()}
    # Entire intact truck, pin, keeper, fork and moved strut vs stationary cassette,
    # not just the two stop faces. Positive local Y is overtravel into down stop.
    unit=md.Manifold.batch_boolean(list(assembly.values()),md.OpType.Add)
    ledger=[]
    for angle in [j*.25 for j in range(-64,33)]:
        ledger.append([angle,(_pose(unit,h,angle)^cap).volume()])
    first=lambda sign:next((abs(deg) for deg,v in sorted(ledger,key=lambda row:abs(row[0])) if deg*sign>0 and v>1e-6),None)
    ans=dict(t18=frozen,root=sha,root_status="trial registration; no assumed airframe station",baseline=baseline,
             truck_vs_moving=bonded,poses_deg_overlap_mm3=ledger,first_seat_deg=first(1),first_fold_deg=first(-1),
             actions_Nmm=dict(weight_into_stop=-e*1.962,handling_plusX=-(h+rise)*.1962,handling_minusX=(h+rise)*.1962))
    print(p.name,i,"down",baseline,"moving",bonded,"first contacts",first(1),first(-1),flush=True)
    (p/f"assembled_n1_{i}.json").write_text(json.dumps(ans,indent=2)+"\n")

def maintruck(p,i):
    sha,s,b=packed(p,i);m=s["pitch_trial"];z=m["z"]
    forks=b["fork"].translate((-17,0,z-m["thickness"]))+b["keeper"].translate((-25,0,-z-m["height"])).rotate((180,0,0))
    rotor=[b[w["body"]] for w in s["wheels"]];rows=[]
    for j in range(round(4*m["sweep_deg"][0]),round(4*m["sweep_deg"][1])+1):
        th=j/4;h=_pose(b["host"],z,th)
        wheels=[_pose(v,z,th) for v in rotor]
        rows.append([th,(h^forks).volume(),sum((v^forks).volume() for v in wheels),min(v.min_gap(forks,1) for v in wheels)])
    result=dict(sha=sha,rows_theta_host_clash_rotor_clash_rotor_gap=rows,first_clash=next((r for r in sorted(rows,key=lambda a:abs(a[0])) if max(r[1:3])>1e-6),None))
    print(p.name,i,"neutral",next(r for r in rows if not r[0]),"first clash",result["first_clash"],flush=True)
    (p/f"pitch_assembly{i}.json").write_text(json.dumps(result,indent=1)+"\n")
if __name__=="__main__":
    for i in (1,2):
        if sys.argv[1]=="nose":nose(Path(sys.argv[2]),Path(sys.argv[3]),i)
        else:maintruck(Path(sys.argv[2]),i)
