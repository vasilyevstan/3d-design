"""On-board mass and first moments from Bambu object tags and installed poses.

Use packed_balance for a single sliced kit. Legacy run() measures only the
three exterior plates and a separate stand, without any moving hardware.
"""
import sys,math,json,re,zipfile,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from coupon_paths import FIELDS

def density(z,n):
    raw=z.read(f"Metadata/plate_{n}.gcode").decode()
    match=re.search(r"^; filament_density:\s*([^\r\n]+)",raw,re.M)
    if not match:raise ValueError(f"plate {n}: filament density missing")
    values=[float(v) for v in re.split(r"[,;\s]+",match[1].strip())]
    if not values or min(values)<=0 or not np.isfinite(values).all() or len(set(values))!=1:
        raise ValueError(f"plate {n}: CG parser requires one positive material density")
    return values[0]

def objects(z,n):
    plates=ET.fromstring(z.read("Metadata/slice_info.config")).findall("plate")
    p,=[p for p in plates if p.find("metadata[@key='index']").get("value")==str(n)]
    ids={int(i.get("identify_id")):i.get("name") for i in p.findall("object")}
    if not ids or len(ids)!=len(p.findall("object")) or len(set(ids.values()))!=len(ids):
        raise ValueError(f"plate {n}: empty or duplicate object registration")
    stats={s:[0.,np.zeros(3),[]] for s in ids.values()}
    xyz=np.zeros(3);h=.20;owner=None;feat="";rel=False;z0=None;flow=1.;debt=0.
    raw=z.read(f"Metadata/plate_{n}.gcode").decode()
    solo=next(iter(ids.values())) if len(ids)==1 and "; start printing object," not in raw else None
    for l in raw.splitlines():
        if l.startswith("; start printing object, unique label id:"):owner=ids[int(l.split(":")[-1])];continue
        if l.startswith("; stop printing object"):owner=None;continue
        if l.startswith("; FEATURE:"):feat=l[10:].strip().lower();continue
        if l.startswith("; Z_HEIGHT:"):
            if z0 is None:debt=0.
            z0=float(l.partition(":")[2])
            if solo:owner=solo
            continue
        if l.startswith("; LAYER_HEIGHT:"):h=float(l.partition(":")[2]);continue
        code=l.partition(";")[0].strip();cmd=code.split(" ",1)[0]
        if cmd in ("M83","M82"):rel=cmd=="M83";continue
        if cmd=="M221":
            a=dict(FIELDS.findall(code));flow=float(a.get("S",flow*100))/100;continue
        if cmd not in ("G0","G1","G2","G3"):continue
        a={k:float(v) for k,v in FIELDS.findall(code)[1:]}
        old=xyz.copy()
        for i,k in enumerate("XYZ"):
            if k in a:xyz[i]=a[k]
        if "E" not in a:continue
        de=a["E"];recovered=min(max(de,0),debt);debt=max(0.,debt-de)
        if owner is None or any(k in feat for k in ("prime","tower","flush","purge","custom","brim","raft","support","skirt")):continue
        if de<=recovered or not any(k in a for k in "XYIJ"):continue
        if not rel or z0 is None or abs(xyz[2]-z0)>=.0025:
            raise ValueError(f"plate {n}: unsupported extrusion for {owner}: {code}")
        p=(old+xyz)/2;p[2]=z0-min(h,.2)/2
        if cmd in ("G2","G3"):
            c=old[:2]+[a["I"],a["J"]];o=old[:2]-c;t=np.arctan2(o[1],o[0]);f=xyz[:2]-c
            sign=1 if cmd=="G3" else -1;delta=sign*((sign*(np.arctan2(f[1],f[0])-t))%(2*math.pi) or 2*math.pi)
            t+=delta*recovered/de;delta*=1-recovered/de
            p[:2]=c+np.linalg.norm(o)*np.array([(math.sin(t+delta)-math.sin(t))/delta,(math.cos(t)-math.cos(t+delta))/delta])
            if recovered:old[:2]=c+np.linalg.norm(o)*np.array([math.cos(t),math.sin(t)])
        elif recovered:
            old[:2]+=(xyz[:2]-old[:2])*recovered/de
            p[:2]=(old[:2]+xyz[:2])/2
        w=(de-recovered)*flow*math.pi*(1.75/2)**2
        r=stats[owner];r[0]+=w;r[1]+=w*p
        if z0<=.201:r[2].extend([old[:2].tolist(),xyz[:2].tolist()])
    return stats


def edge_balance(base, cg, inset):
    cg=np.asarray(cg,float)
    if cg.shape!=(3,) or not np.isfinite(cg).all() or cg[2]<=0:
        raise ValueError("expected a finite centre above the support plane")
    margins=-(base.equations[:,:2]@cg[:2]+base.equations[:,2])-inset
    edge=int(margins.argmin())
    return dict(cg_mm=cg.tolist(),limiting_edge=edge,margin_mm=float(margins[edge]),
                angle_deg=math.degrees(math.atan2(margins[edge],cg[2])),
                reserve_at_35_mm=float(margins[edge]-math.tan(math.radians(35))*cg[2]))


def rigid(matrix):
    m=np.asarray(matrix,float)
    if (m.shape!=(4,4) or not np.isfinite(m).all() or not np.allclose(m[3],[0,0,0,1])
            or not np.allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1e-6)
            or np.linalg.det(m[:3,:3])<=0):
        raise ValueError("expected a proper rigid placement in mm")
    return m[:3]


def packed_balance(archive, display, stand, poses, contacts, assembly):
    """poses[table/down/flight][object] maps bed to aircraft. Stand maps its
    bed to display. Each nonprinted assembly item has g and three aircraft
    positions. Contacts are the 22 installed tyre contact centres in table XY.
    """
    with archive.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    with zipfile.ZipFile(archive) as z:
        plates=ET.fromstring(z.read("Metadata/slice_info.config")).findall("plate")
        indices=[int(p.find("metadata[@key='index']").get("value")) for p in plates]
        payloads=[p for p in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode",p)]
        if (len(indices)!=len(set(indices)) or
                sorted(payloads)!=sorted(f"Metadata/plate_{n}.gcode" for n in indices)):
            raise ValueError("slice metadata does not match the packed plates")
        items={}
        for n in indices:
            rho=density(z,n)
            for name,(w,v,feet) in objects(z,n).items():
                if name in items or not np.isfinite(w) or w<=0 or not np.isfinite(v).all():
                    raise ValueError(f"duplicate or unmeasured object: {name}")
                items[name]=dict(plate=n,g=w*rho/1000,bed_mm=(v/w).tolist())
                if name==stand["name"]:
                    points=np.asarray(feet,float)
                    if len(points)<3:raise ValueError("missing stand floor")
                    floor=np.c_[points,np.zeros(len(points)),np.ones(len(points))]@rigid(stand["bed_to_display"]).T
                    if np.max(abs(floor[:,2]))>1e-5:raise ValueError("stand floor is not on the display plane")
                    base=ConvexHull(floor[:,:2])
    if set(poses)!={"table","down","flight"} or stand["name"] not in items:
        raise ValueError("need the stand and all three aircraft states")
    plane=set(items)-{stand["name"]}
    if not plane or any(set(group)!=plane for group in poses.values()):
        raise ValueError("pose ownership mismatch: map every moving and fixed printed body exactly once")
    tf=rigid(display)
    if not np.allclose(tf[:,:3],Rotation.from_euler("y",15,degrees=True).as_matrix(),atol=1e-6):
        raise ValueError("wrong 15 degree display attitude")
    if any(not math.isfinite(a["g"]) or a["g"]<=0 for a in assembly):
        raise ValueError("invalid installed assembly mass")
    support=np.asarray(contacts,float)
    if support.shape!=(22,2) or not np.isfinite(support).all() or len(np.unique(support,axis=0))!=22:
        raise ValueError("require 22 distinct tyre contact centres")
    extra=sum(a["g"] for a in assembly)
    m=sum(items[n]["g"] for n in sorted(plane))+extra
    post=items[stand["name"]]
    stand_cg=rigid(stand["bed_to_display"])@np.r_[post["bed_mm"],1]
    result=dict(archive_sha256=digest,items=items,assembly_g=extra,aircraft_g=m,f7_load_g=1.10*m,
                stand_name=stand["name"],stand_g=post["g"],stand_cg_mm=stand_cg.tolist(),support_inset_mm=.20,
                stand_floor_mm=base.points[base.vertices].tolist(),contacts_mm=support.tolist(),poses={})
    for state,placements in poses.items():
        moment=np.zeros(3)
        for name,t in placements.items():
            part=items[name]
            p=rigid(t)@np.r_[part["bed_mm"],1]
            part[state]=p.tolist()
            moment+=part["g"]*p
        for a in assembly:
            p=np.asarray(a[state],float)
            if p.shape!=(3,) or not np.isfinite(p).all():raise ValueError(f"bad assembly position in {state}")
            moment+=a["g"]*p
        cg=moment/m
        if state=="table":
            row=edge_balance(ConvexHull(support),cg,0.)
            if row["margin_mm"]<=0:raise ValueError(f"table CG outside contact polygon: {row}")
        else:
            combined=(m*(tf@np.r_[cg,1])+post["g"]*stand_cg)/(m+post["g"])
            row=edge_balance(base,combined,.20)
            if row["angle_deg"]<35:raise ValueError(f"{state} stand stability: {row}")
            normal=base.equations[row["limiting_edge"],:2]
            bad=combined+np.r_[normal*(row["reserve_at_35_mm"]+.5),0]
            row["shifted_control_deg"]=edge_balance(base,bad,.20)["angle_deg"]
            if row["shifted_control_deg"]>=35:raise ValueError(f"{state}: displaced CG not rejected")
        result["poses"][state]=dict(aircraft_cg_mm=cg.tolist(),support=row)
    return result


def run(exterior,master,stand,out,*,seat_drop=0.):
    if out.exists():raise ValueError("use fresh report")
    lay=json.loads((exterior/"layout.json").read_bytes())["groups"]
    tf=np.array(json.loads((master/"stand.json").read_bytes())["display_matrix"]);items={}
    tf[2,3]-=seat_drop
    with zipfile.ZipFile(exterior/"Exterior-trial.3mf") as z:
        for n in (1,2,3):
            rho=density(z,n)
            for name,(w,v,feet) in objects(z,n).items():
                r=lay[name];p=Rotation.from_euler("xyz",r["rotation"],degrees=True).inv().apply(v/w-r["offset"])
                items[name]=dict(g=w*rho/1000,aircraft_cg=p.tolist(),display_cg=(tf[:3,:3]@p+tf[:3,3]).tolist(),
                                 first_layer_hull_area=ConvexHull(feet).volume if len(feet)>2 else 0)
    with zipfile.ZipFile(stand/"Stand-1.3mf") as z:
        rho=density(z,1)
        (w,v,feet),=objects(z,1).values()
    off=np.array([128-94.5,128.,0]);items["stand"]=dict(g=w*rho/1000,display_cg=(v/w-off).tolist())
    base=ConvexHull(np.array(feet)-off[:2]);m=sum(r["g"] for r in items.values())
    cg=sum(r["g"]*np.array(r["display_cg"]) for r in items.values())/m
    support_inset=.20
    tip=lambda p:edge_balance(base,p,support_inset)["angle_deg"]
    t=tip(cg);bad=tip(cg+[60,0,0]);assert bad<35
    report=dict(items=items,known_display_mass=m,known_display_cg=cg.tolist(),static_tip_estimate=t,
                support_inset_mm=support_inset,support_basis="convex hull of deposited first-layer path centres",
                shifted_CG_control=bad,status="gear, glue, final joins, socket, flex and seated up/down configurations NOT credited")
    if seat_drop:
        report["diagnostic_seat_drop_mm"]=seat_drop
    out.write_text(json.dumps(report,indent=2)+"\n")
    print("DIAGNOSTIC sliced exterior plus stand",m,cg,t,"NEGATIVE CONTROL OK displaced CG",bad,flush=True)
if __name__=="__main__":run(*(Path(s) for s in sys.argv[1:]))
