"""Probe model extrusion (not a shaded mesh) in the final, named P2S project."""
import bisect
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.optimize import linprog
from scipy.spatial import cKDTree


out=Path(sys.argv[1])
layout=json.loads((out/"slice/layout.json").read_text())
geo=json.loads((out/"geometry.json").read_text())
# C27 R5e: APU axis height from the build (21.90; c21-c26 19.70).
APU_Z=geo.get("apu_z",19.70)
# --float-baseline DIR: once-per-design W1 evidence, the c18 slice's floating wing land.
FLOAT=None
if "--float-baseline" in sys.argv[2:]:
    FLOAT=Path(sys.argv[sys.argv.index("--float-baseline")+1])
# --rb-baseline DIR: optional RB-anchor negative control on an earlier slice (c20 run2, ribs without the hub flare).
RB_BASE=None
if "--rb-baseline" in sys.argv[2:]:
    RB_BASE=Path(sys.argv[sys.argv.index("--rb-baseline")+1])
def slice_names(d):
    root=ET.parse(d/"slice/Metadata/slice_info.config")
    ids={o.get("identify_id"):o.get("name") for o in root.findall(".//object")}
    # Bambu omits object labels on a plate holding a single object (the stand).
    sole={}
    for plate in root.findall("plate"):
        objects=plate.findall("object")
        if len(objects)==1:
            sole[plate.find("metadata[@key='index']").get("value")]=objects[0].get("name")
    return ids,sole
moves=re.compile(r"([XYZEIJ])(-?(?:\d+(?:\.\d*)?|\.\d+))")


def paths(d=out,plates=None):
    ids,sole=slice_names(d)
    for path in sorted((d/"slice/Metadata").glob("plate_*.gcode")):
        plate=re.search(r"plate_(\d+)",path.name).group(1)
        if plates is not None and int(plate) not in plates:
            continue
        x=y=z=0.
        width=.42
        feature=None
        obj=sole.get(plate)
        tool=1
        # paths.line: G-code line of the move being yielded (P1 worst-sample report).
        for paths.line,line in enumerate(path.open(),1):
            if line.startswith("; start printing object, unique label id:"):
                obj=ids[line.split(":")[-1].strip()]
            elif line.startswith("; stop printing object"):
                obj=None
            elif line.startswith("; FEATURE:"):
                feature=line[10:].strip()
            elif line.startswith("; LINE_WIDTH:"):
                width=float(line.split(":")[-1])
            elif re.fullmatch(r"\s*T[0-3]\s*",line):
                tool=int(line.strip()[1:])+1
            elif line.startswith(("G0 ","G1 ","G2 ","G3 ")):
                a=dict((k,float(v)) for k,v in moves.findall(line.partition(";")[0]))
                X,Y,Z=a.get("X",x),a.get("Y",y),a.get("Z",z)
                if (obj or (feature or "").startswith("Support")) and a.get("E",0)>0 and ("X" in a or "Y" in a):
                    if line.startswith(("G2 ","G3 ")) and "I" in a and "J" in a:
                        cx,cy=x+a["I"],y+a["J"]
                        r=math.hypot(x-cx,y-cy)
                        t=math.atan2(y-cy,x-cx)
                        direction=1 if line.startswith("G3") else -1
                        sweep=direction*((direction*(math.atan2(Y-cy,X-cx)-t))%math.tau)
                        n=max(1,math.ceil(abs(sweep)*r/.25))
                        for k in range(1,n+1):
                            u=t+sweep*k/n
                            nx,ny=cx+r*math.cos(u),cy+r*math.sin(u)
                            yield obj,feature,tool,Z,width,x,y,nx,ny,a["E"]/n
                            x,y=nx,ny
                    else:
                        yield obj,feature,tool,Z,width,x,y,X,Y,a["E"]
                x,y,z=X,Y,Z


def to_bed(name,point,lay=None):
    p=(lay or layout)[name]
    return np.einsum("ji,i->j",np.array(p["rot"]),point)+p["offset"]


# C27 D-3 route (4): no gear units on the kit plates; the gear plate is the published proof plate. Gear key (male) fit
# probes are measured on that plate's deposited walls in its own layout (OUT/gearplate/slice -> the proof Metadata).
ROUTE4=not any(g.startswith("Gear_") for g in layout)
GP=None
if ROUTE4:
    _pd=Path(next((a.split("=",1)[1] for a in sys.argv[2:] if a.startswith("--proof-slice=")),out/"proof"))
    GP=out/"gearplate"
    (GP/"slice"/"Metadata").mkdir(parents=True,exist_ok=True)
    for f_ in ("plate_1.gcode","slice_info.config"):
        q_=GP/"slice"/"Metadata"/f_
        if q_.is_symlink() or q_.exists():
            q_.unlink()
        q_.symlink_to(_pd/"Metadata"/f_)
    GP_LAYOUT=json.loads((_pd/"layout.json").read_text())


def section(name,group,center,axis,radius,lay=None):
    # axis: aircraft "x"/"y" or an aircraft-frame vector; measured along its
    # projection on the bed plane.
    lay=lay or layout
    x,y,z=to_bed(group,center,lay)
    vec={"x":[1,0,0],"y":[0,1,0]}[axis] if isinstance(axis,str) else axis
    d=(np.array(lay[group]["rot"])@np.array(vec,dtype=float))[:2]
    d=(d/np.linalg.norm(d)).tolist()
    return dict(name=name,group=group,center=tuple(map(float,(x,y,z))),axis=axis,dir=d,radius=radius)


probes=[section("wing tongue","Wing_R",[77.85,16,12.10],"y",3),
        section("inboard pylon neck","Engine_R_In",[90.9,34.247,12.645],"y",2.4),
        section("outboard pylon neck","Engine_R_Out",[112,60.286,15.252],"y",2.4)]
stand=geo.get("stand")
if stand and "Stand" in layout:
    th=math.radians(stand["pitch_deg"])
    UP=np.array([-math.sin(th),0,math.cos(th)])
    neck=np.array(stand["pivot"])+4*np.array([math.sin(th),0,-math.cos(th)])
    probes.append(section("stand neck","Stand",neck.tolist(),"x",3.2))
by_group={}
fitprobes=[]
gp_probes=[]
for j in geo["joints"]:
    axis=j.get("slice_axis") or ("y" if j["part"].startswith("Engine") else "x")
    k=1 if axis=="y" else 0
    vec=j.get("slice_dir") or axis
    # S1: the stand key is also sectioned near the mouth and the roof.
    stations=[(j["part"],j["center"])]
    if j["part"]=="Stand":
        stations+=[(f"Stand q{qz}",(np.array(stand["pivot"])+qz*UP).round(4).tolist()) for qz in (1.5,5.5)]
    for name,c in stations:
        for role,group,width in (("male",j["part"],j["key"][k]),("socket",j["host"],j["opening"][k])):
            center=list(c)
            if group=="Fuselage":
                group+=("_L" if center[1]<0 else "_R")
                if center[1]==0:
                    center[1]=.5
            if group not in layout:      # C27 D-3 route (4): gear units are on the proof v2 plate, not the kit
                ks_=geo.get("key_support",{}).get(group,{})
                if role=="male" and ks_.get("v")=="v2":
                    # D-5.1(b): the tapered v2 key is shorter on its centreline layers (45 deg bed-side face); the x-walls
                    # are unchanged (G-K1), so the male section is taken at seat + 0.30, inside the engaged length there.
                    center[2]=ks_["seat"]+.30
                p=section(name+" "+role,group,center,vec,width/2+.75,GP_LAYOUT)
                p.update(role=role,joint=name,layers={})
                gp_probes.append(p)
                continue
            p=section(name+" "+role,group,center,vec,width/2+.75)
            p.update(role=role,joint=name)
            fitprobes.append(p)
for p in probes+fitprobes:
    by_group.setdefault(p["group"],[]).append(p)
    p["layers"]={}

tools={}
checks=[]
moments={}
support={}
ink={}
glazing={}
dtype=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("a","<u2")])
detail_slots={"Flight deck glazing":(3,),"Upper deck light":(4,),"Anti-glare panel":(4,),
              "White cheatline":(1,),"Dark upper band":(4,),
              "Fin stripe":(2,4),"Fin ring":(4,)}
for group in ("Fuselage_L","Fuselage_R"):
    for part in geo["parts"][group]:
        feature=part.get("feature")
        if part["slot"] not in detail_slots.get(feature,()):
            continue
        pts=np.fromfile(out/"stl"/part["stl"],dtype,offset=84)["v"].reshape(-1,3,3)
        index=sum(1 for g in glazing if g.startswith(group+":") and glazing[g]["feature"]==feature)+1
        key=f"{group}:{feature}:{index}"
        glazing[key]=dict(group=group,feature=feature,
                          slot=part["slot"],
                          bounds_mm=[float(pts[:,:,0].min()),float(pts[:,:,0].max()),
                                     float(pts[:,:,2].min()),float(pts[:,:,2].max())],
                          y_bounds_mm=[float(pts[:,:,1].min()),float(pts[:,:,1].max())],
                          segments=0,layers=set(),centerline_segments=0,
                          centerline_layers=set(),centerline_min_abs_y_mm=None,
                          max_line_width_mm=0.)
for group in ("Fuselage_L","Fuselage_R"):
    for feature,count in (("Flight deck glazing",3),("Upper deck light",3),
                          ("Anti-glare panel",1),("White cheatline",1),("Dark upper band",1),
                          ("Fin stripe",4),("Fin ring",1)):
        actual=sum(d["group"]==group and d["feature"]==feature for d in glazing.values())
        if actual!=count:
            raise ValueError(f"{group} has {actual} {feature} bodies; expected {count}")
mullions={}
def edge_samples(tris,step=.02):
    # Points every <=0.02 mm along every triangle edge: the closest approach of
    # two neighbouring panes lies on their rims and side walls.
    out=[]
    for a,b in ((0,1),(1,2),(2,0)):
        p,q=tris[:,a].astype(float),tris[:,b].astype(float)
        n=int(np.ceil(np.linalg.norm(q-p,axis=1).max()/step))+1
        t=np.linspace(0,1,n)[None,:,None]
        out.append((p[:,None]+(q-p)[:,None]*t).reshape(-1,3))
    return np.unique(np.vstack(out).round(4),axis=0)
pane_points={}
for group in ("Fuselage_L","Fuselage_R"):
    for part in geo["parts"][group]:
        if part.get("feature")=="Flight deck glazing" and part["slot"]==3:
            pane_points.setdefault(group,[]).append(
                edge_samples(np.fromfile(out/"stl"/part["stl"],dtype,offset=84)["v"]))
def clearance(a,b):
    d,i=cKDTree(b).query(a)
    k=int(d.argmin())
    return float(d[k]),a[k]-b[i[k]]
controls=[]
def narrowing_control(name,a,b,gap,floor):
    # Negative control: the same 3D gate must reject this post narrowed to 0.40 mm.
    _,v=clearance(a,b)
    if clearance(a,b+v/np.linalg.norm(v)*(gap-.40))[0]>=floor:
        raise ValueError(f"{name}: 3D clearance gate passes a 0.40 mm post")
    controls.append(name)
strip_report,nose_segs={},{}
for group in ("Fuselage_L","Fuselage_R"):
    panes=sorted((d for d in glazing.values()
                  if d["group"]==group and d["feature"]=="Flight deck glazing"),
                 key=lambda d:d["bounds_mm"][0])
    clouds=sorted(pane_points[group],key=lambda p:p[:,0].min())
    for i,((a,b),(ca,cb)) in enumerate(zip(zip(panes,panes[1:]),zip(clouds,clouds[1:])),1):
        # Leaning posts overlap in x, so the post is the panes' true 3D clearance.
        ta,tb=cKDTree(ca),cKDTree(cb)
        gap=clearance(ca,cb)[0]
        if gap<.50:
            raise ValueError(f"{group} cockpit mullion is too narrow in the mesh: {gap:.3f} mm")
        key=f"{group}:cockpit-mullion:{i}"
        narrowing_control(key,ca,cb,gap,.50)
        lo=np.minimum(ca.min(axis=0),cb.min(axis=0))
        hi=np.maximum(ca.max(axis=0),cb.max(axis=0))
        mullions[key]=dict(group=group,mesh_gap_mm=gap,trees=(ta,tb),reach=gap+.25,lo=lo,hi=hi,
                           segments=0,layers=set())
for group in ("Fuselage_L","Fuselage_R"):
    for part in geo["parts"][group]:
        if part["slot"] not in (3,4) or part["volume_mm3"]>400:
            continue
        pts=np.fromfile(out/"stl"/part["stl"],dtype,offset=84)["v"].reshape(-1,3)
        lo,hi=pts.min(axis=0),pts.max(axis=0)
        if not (hi[0]<35 or 130<lo[0]<144):
            continue
        bed=np.einsum("...i,ji->...j",pts,np.array(layout[group]["rot"]))+layout[group]["offset"]
        low=bed.min(axis=0)
        high=bed.max(axis=0)
        low[2]=high[2]-.65
        ink.setdefault(group,[]).append([part["stl"],part["slot"],low,high,False])
# Cabin windows: own alloy paths per window and dark frame paths between neighbours.
windows={}
for side,rows in geo.get("windows",{}).items():
    group="Fuselage_"+side
    rows=sorted(rows)
    wins=[dict(c=np.array(r[:3]),n=np.array(r[3:]),segments=0) for r in rows]
    frames=[dict(c=(a["c"]+b["c"])/2,n=a["n"],segments=0) for a,b in zip(wins,wins[1:]) if b["c"][0]-a["c"][0]<1.6]
    windows[group]=dict(wins=wins,frames=frames,wx=[w["c"][0] for w in wins],fx=[f["c"][0] for f in frames])
# Engraved lines: walls inside the groove depth where the skin faces up on the bed.
grooves=[]
for k,g in enumerate(geo.get("grooves",[])):
    for row in g["points"]:
        c,n,depth=np.array(row[:3]),np.array(row[3:6]),row[6]
        group=g["group"]
        if group=="Fuselage":
            if abs(c[1])<1:
                continue
            group+="_L" if c[1]<0 else "_R"
        if group not in layout or depth<.2:
            continue
        nb=np.array(layout[group]["rot"])@n
        if nb[2]<.98:
            continue
        b=to_bed(group,c)
        grooves.append(dict(groove=k,feature=g["feature"],group=group,bed=b.tolist(),depth=depth,seen=False))
groove_index={}
for q in grooves:
    groove_index.setdefault(q["group"],{}).setdefault((round(q["bed"][0]),round(q["bed"][1])),[]).append(q)
SUPPRESS="--suppress-features" in sys.argv[2:]
stand_segs={}
raw_segs={}
fus_segs={}
PIN_XZ=[tuple(h) for h in geo["pins"]["holes"]]
door_wins={}
for side,rows in geo.get("door_windows",{}).items():
    door_wins["Fuselage_"+side]=[dict(c=np.array(r[:3]),n=np.array(r[3:]),segments=0,pts=[]) for r in rows]
tail_segs={}
sock_segs={}
first_area={}
gseg={}
for group,feature,tool,z,w,x,y,X,Y,e in paths():
    if group and z<=1.5 and feature and not feature.startswith(("Support","Custom","Prime tower","Brim","Skirt")):
        first_area[(group,round(z,2))]=first_area.get((group,round(z,2)),0)+math.hypot(X-x,Y-y)*w
    if (group or "").startswith("Gear_") and feature and not feature.startswith(("Custom","Prime tower")):
        gseg.setdefault(group,{}).setdefault(round(z,2),[]).append((x,y,X,Y,w,tool,feature.startswith("Support"),e,paths.line))
    if feature and feature.startswith("Support"):
        support[group or "unassigned"]=support.get(group or "unassigned",0)+1
        continue
    if not feature or feature.startswith(("Support","Custom","Prime tower")):
        continue
    if group=="Stand":
        stand_segs.setdefault(round(z,3),[]).append((x,y,X,Y,w,"wall" in feature.lower()))
    tools.setdefault(group,set()).add(tool)
    if (group or "").startswith("Engine_") or ((group or "").startswith("Wing_") and z<.40):
        raw_segs.setdefault(group,[]).append((z,tool,x,y,X,Y,w))
    mx_,my_=(x+X)/2,(y+Y)/2
    if "wall" in feature.lower() and group in groove_index:
        # Distance to the segment itself: a long straight wall beside a groove
        # has its midpoint far from the probes it runs past.
        dx,dy=X-x,Y-y
        L2=dx*dx+dy*dy
        n=max(1,math.ceil(math.sqrt(L2)/.5))
        keys={(round(x+dx*k/n)+i,round(y+dy*k/n)+j) for k in range(n+1) for i in (-1,0,1) for j in (-1,0,1)}
        for key in keys:
            for q in groove_index[group].get(key,()):
                bx,by,bz=q["bed"]
                if q["seen"] or not bz-q["depth"]+.03<=z<=bz-.12:
                    continue
                t=0 if L2==0 else min(1,max(0,((bx-x)*dx+(by-y)*dy)/L2))
                if math.hypot(x+t*dx-bx,y+t*dy-by)<.6:
                    q["seen"]=True
    if group in ("Fuselage_L","Fuselage_R") and tool in (1,2,3,4):
        r=np.array(layout[group]["rot"])[:3,:3]
        offset=np.array(layout[group]["offset"])
        p0=(np.array([x,y,z])-offset) @ r
        p1=(np.array([X,Y,z])-offset) @ r
        mx,mz=(p0[0]+p1[0])/2,(p0[2]+p1[2])/2
        if (mz<12 and (13<mx<26 or 82<mx<105)) or (z<3.2 and any(abs(mx-a)<2.6 and abs(mz-b)<2.6 for a,b in PIN_XZ)):
            fus_segs.setdefault(group,[]).append((round(z,3),tool,feature,*p0,*p1,w))
        if tool==3:
            for dw in door_wins.get(group,()):
                mid=(p0+p1)/2
                if abs(mid[0]-dw["c"][0])<.6 and abs(mid[2]-dw["c"][2])<.75 and -.85<=(mid-dw["c"])@dw["n"]<=.15:
                    dw["segments"]+=1
                    dw["pts"].append((*p0,*p1,w))
        if max(p0[0],p1[0])>186:
            tail_segs.setdefault(group,[]).append((round(z,3),tool,feature,*p0,*p1,w))
        if abs(mx-96.2)<6 and mz<12:
            sock_segs.setdefault(group,[]).append((round(z,3),tool,feature,*p0,*p1,w))
        if mx<17.5 and mz>20.5:
            if tool in (3,4) or (tool==1 and feature in ("Outer wall","Overhang wall")):
                nose_segs.setdefault((group,tool),[]).append((round(z,2),*p0,*p1))
            if tool==1:
                nose_segs.setdefault((group,"skin"),[]).append((round(z,2),*p0,*p1))
        if tool in (3,4) and group in windows:
            W=windows[group]
            mid=(p0+p1)/2
            items,xs_,dx_,dz_,lo_=(W["wins"],W["wx"],.3,.4,-.85) if tool==3 else (W["frames"],W["fx"],.2,.35,-.7)
            for i in range(bisect.bisect_left(xs_,mx-dx_),bisect.bisect_right(xs_,mx+dx_)):
                it=items[i]
                if abs(mz-it["c"][2])<dz_ and lo_<=(mid-it["c"])@it["n"]<=.15:
                    it["segments"]+=1
        for detail in glazing.values():
            if detail["group"]!=group or detail["slot"]!=tool:
                continue
            x0,x1,z0,z1=detail["bounds_mm"]
            if x0+.08<=mx<=x1-.08 and z0+.08<=mz<=z1-.08:
                detail["segments"]+=1
                detail["layers"].add(round(z,3))
                detail["max_line_width_mm"]=max(detail["max_line_width_mm"],w)
                if detail["feature"] in ("Anti-glare panel","Flight deck glazing"):
                    distance=abs((p0[1]+p1[1])/2)
                    prior=detail["centerline_min_abs_y_mm"]
                    detail["centerline_min_abs_y_mm"]=distance if prior is None else min(prior,distance)
                    if distance<.6:
                        detail["centerline_segments"]+=1
                        detail["centerline_layers"].add(round(z,3))
        if group in ("Fuselage_L","Fuselage_R") and tool==1 and \
                feature in ("Outer wall","Overhang wall"):
            mid=(p0+p1)/2
            # The negative-control run drops these porcelain paths (below).
            for gap in mullions.values():
                if not SUPPRESS and gap["group"]==group and (gap["lo"]<=mid).all() and (mid<=gap["hi"]).all() and \
                        all(t.query(mid)[0]<=gap["reach"] for t in gap["trees"]):
                    gap["segments"]+=1
                    gap["layers"].add(round(z,3))
    m=moments.setdefault(group,[0.,0.,0.,0.])
    m[0]+=e
    m[1]+=e*(x+X)/2
    m[2]+=e*(y+Y)/2
    m[3]+=e*(z-(.10 if z<.21 else .06))
    for rec in ink.get(group,()):
        _,slot,lo,hi,seen=rec
        if not seen and slot==tool and lo[0]<=(x+X)/2<=hi[0] and lo[1]<=(y+Y)/2<=hi[1] and lo[2]<=z<=hi[2]+.12:
            rec[4]=True
    if "wall" not in feature.lower():
        continue
    for p in by_group.get(group,()):
        px,py,pz=p["center"]
        if abs(z-pz)>.17 or (p.get("role") and feature not in ("Outer wall","Overhang wall")):
            continue
        cx,cy=p["dir"]
        s0,t0=(x-px)*cx+(y-py)*cy,(y-py)*cx-(x-px)*cy
        s1,t1=(X-px)*cx+(Y-py)*cy,(Y-py)*cx-(X-px)*cy
        if min(t0,t1)<=0<max(t0,t1):
            d=s0+(s1-s0)*(-t0)/(t1-t0)
            if abs(d)<p["radius"]:
                p["layers"].setdefault(z,[]).append([round(d,3),feature,round(w,3)])
def fill_probes(seq,probes):
    for group,feature,tool,z,w,x,y,X,Y,e in seq:
        if not feature or "wall" not in feature.lower():
            continue
        for p in probes:
            if p["group"]!=group:
                continue
            px,py,pz=p["center"]
            if abs(z-pz)>.17 or (p.get("role") and feature not in ("Outer wall","Overhang wall")):
                continue
            cx,cy=p["dir"]
            s0,t0=(x-px)*cx+(y-py)*cy,(y-py)*cx-(x-px)*cy
            s1,t1=(X-px)*cx+(Y-py)*cy,(Y-py)*cx-(X-px)*cy
            if min(t0,t1)<=0<max(t0,t1):
                d=s0+(s1-s0)*(-t0)/(t1-t0)
                if abs(d)<p["radius"]:
                    p["layers"].setdefault(z,[]).append([round(d,3),feature,round(w,3)])
GP_MOM={}
if ROUTE4:
    _gp=list(paths(GP))
    fill_probes(_gp,gp_probes)
    fitprobes+=gp_probes
    # The flying aircraft carries the five gear units from the gear plate: their deposited moments (proof layout) join
    # the S6 CG and mass; the socket gauge stays on the bench.
    for group,feature,tool,z,w,x,y,X,Y,e in _gp:
        if group and group.startswith("Gear_") and group!="Gear_Gauge" and e>0:
            m=GP_MOM.setdefault(group,[0.,0.,0.,0.])
            m[0]+=e
            m[1]+=e*(x+X)/2
            m[2]+=e*(y+Y)/2
            m[3]+=e*(z-(.10 if z<.21 else .06))
    del _gp
def inside(poly,pts):
    hit=np.zeros(len(pts),bool)
    for (x0,y0),(x1,y1) in zip(poly,np.roll(poly,-1,axis=0)):
        if y0!=y1:
            hit^=((y0>pts[:,1])!=(y1>pts[:,1]))&(pts[:,0]<x0+(pts[:,1]-y0)*(x1-x0)/(y1-y0))
    return hit


def mullion_ok(record):
    return record["segments"]>=2 and len(record["layers"])>=2
# Cockpit gates on the deposited paths (aircraft frame), split into <=0.05 mm
# pieces; geometry from build.py's "cockpit" export.
def nose_pieces(group,tool):
    s=np.array(nose_segs.get((group,tool),[]),float).reshape(-1,7)
    n=np.maximum(1,np.ceil(np.linalg.norm(s[:,4:]-s[:,1:4],axis=1)/.05)).astype(int)
    i=np.repeat(np.arange(len(s)),n)
    t=((np.concatenate([np.arange(m) for m in n]+[[]])+.5)/n[i])[:,None]
    return s[i,0],s[i,1:4]+(s[i,4:]-s[i,1:4])*t
def plane_layer(group,p):
    # Print layer whose slice plane holds this aircraft point: the 0.20 first
    # layer is sliced at 0.10, later 0.12 layers at print z - 0.06.
    bz=float(to_bed(group,p)[2])
    if abs(bz-.10)<=.011:
        return .2
    k=round((bz-.14)/.12)
    return round(.2+.12*k,2) if k>=1 and abs(bz-(.14+.12*k))<=.011 else None
def near(P,S,r):
    return cKDTree(P).query(S)[0]<=r if len(P) else np.zeros(len(S),bool)
cockpit={}
for group in ("Fuselage_L","Fuselage_R"):
    ck=geo["cockpit"][group]
    LP,PP=nose_pieces(group,1)
    LD,PD=nose_pieces(group,4)
    LG,PG=nose_pieces(group,3)
    posts,regions=[],[]
    # G1': the 0.52 porcelain strip between the alloy panes' sills and the
    # visor reaches the outer skin as tool-1 paths (any non-support feature):
    # midline samples within 0.45 (0.60 on the first layer), coverage >= 0.90
    # and no uncovered run longer than 0.30 mm. Control: removing the paths
    # within 0.55 of mid-No.1 (|y| 1.31-1.69, clear of every post) must fail there.
    S=np.array(ck["strip"],float)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=1))]
    bz=np.array([to_bed(group,p)[2] for p in S])
    lay=np.where(bz<=.20,.2,np.round(.2+.12*np.ceil((bz-.20)/.12-1e-9),2))
    LS,PS=nose_pieces(group,"skin")
    def strip_cover(keep):
        hit=np.zeros(len(S),bool)
        for l in np.unique(lay):
            m=lay==l
            hit[m]=near(PS[keep&(np.abs(LS-l)<.005)],S[m],.60 if l==.2 else .45)
        gaps,i=[],0
        while i<len(S):
            if hit[i]:
                i+=1
                continue
            j=i
            while j+1<len(S) and not hit[j+1]:
                j+=1
            gaps.append((arc[j]-arc[i],arc[i],arc[j]))
            i=j+1
        return hit.mean(),max(gaps,default=(0.,0.,0.))
    cov,gap=strip_cover(np.ones(len(PS),bool))
    if cov<.90 or gap[0]>.30:
        raise ValueError(f"{group} sill strip lost in G-code: coverage {cov:.2f}, gap {gap}")
    win=(np.abs(S[:,1])>=1.31)&(np.abs(S[:,1])<=1.69)
    if win.sum()<6:
        raise ValueError(f"{group} strip control window has {win.sum()} samples")
    ccov,cgap=strip_cover(~near(S[win],PS,.55))
    lo,hi=arc[win].min(),arc[win].max()
    if not (cgap[0]>.30 and cgap[1]<=hi and cgap[2]>=lo):
        raise ValueError(f"{group} strip gate does not fail at the control window: {ccov:.2f} {cgap}")
    strip_report[group]=dict(samples=len(S),coverage=round(float(cov),3),gap_mm=round(float(gap[0]),3),
                             control_gap_mm=round(float(cgap[0]),3))
    # G2: porcelain outer wall on the outer skin across each post, on every
    # layer whose slice plane crosses it (rows from the geometry, not from paths).
    for name,post in zip(("centre","No.1/No.2","No.2/No.3"),ck["posts"]):
        rows=[(plane_layer(group,r[0]),np.array(r)) for r in post["rows"]]
        rows=[(l,S) for l,S in rows if l is not None]
        own=inside(np.array(post["foot"])[:,:2],np.c_[PP[:,0],np.abs(PP[:,1])])
        def score(keep):
            hits=[near(PP[keep&(np.abs(LP-l)<.005)],S,.60 if l==.2 else .45) for l,S in rows]
            return float(np.concatenate(hits).mean()),all(h.any() for h in hits)
        need=.90 if name=="centre" else .80
        cov,every=score(np.ones(len(PP),bool))
        ctl,_=score(~own)
        rec=dict(post=name,layers=sorted({l for l,_ in rows}),coverage=round(cov,3),own_paths_removed=round(ctl,3))
        if not rows or cov<need or not every:
            raise ValueError(f"{group} {name} post lacks porcelain on the skin: {rec}")
        if ctl>=need:
            raise ValueError(f"{group} {name} post gate passes with its own paths removed: {rec}")
        posts.append(rec)
    # G3: alloy paths at each pane's interior samples (>=0.35 inside its edges,
    # radius 0.30, so only its own footprint can cover them) and dark paths
    # along the visor tail.
    for name,reg in zip(("No.1","No.2","No.3","visor tail"),ck["regions"]):
        S,foot=np.array(reg["samples"]),np.array(reg["foot"])
        ax=[0,2] if reg["axes"]=="xz" else [0,1]
        own=inside(foot,np.abs(PD[:,ax]))
        if name=="visor tail":
            x0=S[:,0].min()
            hit=own&near(S,PD,.45)
            bins=len({int((x-x0)//.1) for x in PD[hit,0]})/math.ceil((S[:,0].max()-x0)/.1)
            rec=dict(region=name,samples=len(S),x_bins=round(bins,3),layers=len(set(LD[hit])))
            if len(S)<20 or bins<.8 or rec["layers"]<2:
                raise ValueError(f"{group} anti-glare tail lacks dark paths: {rec}")
        else:
            own=inside(foot,np.abs(PG[:,ax]))
            def score(keep):
                if not keep.any():
                    return 0.,0
                d,i=cKDTree(PG[keep]).query(S)
                return float((d<=.30).mean()),len(set(LG[keep][i[d<=.30]]))
            cov,layers=score(np.ones(len(PG),bool))
            ctl,_=score(~own)
            rec=dict(region=name,samples=len(S),coverage=round(cov,3),layers=layers,own_paths_removed=round(ctl,3))
            if len(S)<(3 if name=="No.3" else 10) or cov<.6 or layers<2:
                raise ValueError(f"{group} {name} pane lacks its own alloy paths: {rec}")
            if ctl>=.6:
                raise ValueError(f"{group} {name} pane gate passes with its own paths removed: {rec}")
        regions.append(rec)
    cockpit[group]=dict(posts=posts,dark_regions=regions)
if SUPPRESS:
    alive=[k for k,r in mullions.items() if mullion_ok(r)]
    if alive or not mullions:
        raise ValueError(f"Cockpit post gate passes with its porcelain paths removed: {alive}")
    print(f"NEGATIVE CONTROL OK: all {len(mullions)} cockpit mullions "
          f"fail when their own paths are removed; {len(controls)} posts narrowed to 0.40 mm fail the 3D gate; "
          f"6 cockpit posts, 6 panes and 2 sill strips failed their controls above")
    sys.exit(0)
for p in probes:
    layers=p.pop("layers")
    if not layers:
        raise ValueError(f"No walls at {p}")
    h=min(layers,key=lambda z:abs(z-p["center"][2]))
    cuts=sorted(layers[h])
    p.update(layer=h,wall_crossings=cuts)
    if len(cuts)<2:
        raise ValueError(f"Insufficient extrusion at {p}")
    checks.append(p)
fits={}
for p in fitprobes:
    layers=p.pop("layers")
    if not layers:
        raise ValueError(f"No sliced joint perimeter at {p}")
    h=min(layers,key=lambda z:abs(z-p["center"][2]))
    cuts=layers[h]
    sign=1 if p["role"]=="socket" else -1
    neg=[d+sign*w/2 for d,_,w in cuts if d<0]
    pos=[d-sign*w/2 for d,_,w in cuts if d>0]
    if not neg or not pos:
        raise ValueError(f"Incomplete perimeter {p}: {cuts}")
    interval=[max(neg),min(pos)] if sign==1 else [min(neg),max(pos)]
    fits.setdefault(p["joint"],{})[p["role"]]=dict(edges_mm=interval,plate_dir=[round(c,4) for c in p["dir"]],layer_mm=h)
for j,f in fits.items():
    a,b=f["male"]["edges_mm"]
    c,d=f["socket"]["edges_mm"]
    f["section_clearance_per_side_mm"]=round(((d-c)-(b-a))/2,3)
    if f["section_clearance_per_side_mm"]<=.10:
        raise ValueError(f"{j} lacks printed clearance: {f}")
for g,parts in geo["parts"].items():
    if g not in layout:     # C27 D-3 route (4): gear units printed all white on the published proof plate (gear27 route-4 gate)
        continue
    if tools.get(g)!=set(p["slot"] for p in parts):
        raise ValueError(f"Material discrepancy: {g} {tools.get(g)}")
if any(g.startswith(("Fuselage","Wing_","Engine_","Stand")) for g in support):
    raise ValueError(f"Support under a mating host: {support}")
if any(not r[-1] for ls in ink.values() for r in ls):
    raise ValueError(f"Lost exposed detail: {[r[0] for ls in ink.values() for r in ls if not r[-1]]}")
detail={}
# ---- C27 gear gates on the deposited paths: gear27_gcode.py (G-R3..G-R7, G-S3, G-S4) ----
# The C21 P0-P6 bead / positioner / tool gates below belong to the retired C21 gear; run them only with --c21-gear.
import subprocess
gear_detail={}
# C27 D-3 route (4): no gear units on the kit plates -> the gear plate is the published proof plate (identity + its gates).
r27=subprocess.run([sys.executable,str(Path(__file__).with_name("gear27_gcode.py")),str(out),"kit"]+
                   (["--route4"] if ROUTE4 else [])+(["--suppress-gear27"] if SUPPRESS else []),capture_output=True,text=True)
print(r27.stdout.rstrip())
if r27.returncode:
    raise ValueError(f"C27 gear gates (gear27_gcode.py kit) failed: {r27.stderr.strip()[-600:]}")
gear_detail["gear27"]=json.loads((out/"gear27_kit.json").read_text())["report"]
# C28: P4 proof-gate fails (gear28_proof.log) are carried to the end so the kit gates still run; paths.py exits 1 on them.
P4_FAILS=gear_detail["gear27"].get("proof_fails",[])
if "--c21-gear" in sys.argv[2:]:
    # ---- c21 gear gates P0-P7 on the deposited paths (bed frame, 0.015 mm raster) ----
    # Each extrusion is rasterised at its own width (EDT from the sampled
    # centreline); supports kept separate. Designed bodies come from slicing the
    # unit's own STLs at each layer's slice plane.
    SUPPRESS_GEAR="--suppress-gear-features" in sys.argv[2:]
    GEAR=sorted(g for g in layout if g.startswith("Gear_"))
    PX=.015
    EIGHT=np.ones((3,3),bool)
    GLOG=geo["gear"]
    class Grid:
        def __init__(s,g):
            b=layout[g]["bounds"]
            s.x0,s.y0=b[0]-.8,b[1]-.8
            s.shape=(int((b[2]-b[0]+1.6)/PX)+1,int((b[3]-b[1]+1.6)/PX)+1)
            ii,jj=np.indices(s.shape)
            s.cx,s.cy=s.x0+(ii+.5)*PX,s.y0+(jj+.5)*PX
        def ij(s,P):
            P=np.atleast_2d(np.asarray(P,float))
            return (np.clip(((P[:,0]-s.x0)/PX).astype(int),0,s.shape[0]-1),
                    np.clip(((P[:,1]-s.y0)/PX).astype(int),0,s.shape[1]-1))
        def draw(s,segs):
            m=np.zeros(s.shape,bool)
            a=np.asarray(segs,float).reshape(-1,5)
            if not len(a):
                return m
            n=np.maximum(1,np.ceil(np.hypot(a[:,2]-a[:,0],a[:,3]-a[:,1])/(PX/2))).astype(int)
            i=np.repeat(np.arange(len(a)),n+1)
            t=np.concatenate([np.arange(k+1)/k for k in n])[:,None]
            P=a[i,:2]+(a[i,2:4]-a[i,:2])*t
            I,J=s.ij(P)
            seed=np.zeros(s.shape,bool)
            seed[I,J]=True
            rad=np.zeros(s.shape)
            np.maximum.at(rad,(I,J),a[i,4]/2)
            d,(ii,jj)=ndimage.distance_transform_edt(~seed,return_indices=True)
            return d*PX<=rad[ii,jj]+PX/2
        def disc(s,c,r):
            return np.hypot(s.cx-c[0],s.cy-c[1])<=r
    def slice_plane(l):
        return .10 if l<.25 else round(l-.06,2)
    def layer_at(Ls,bz):
        return min(Ls,key=lambda l:abs(slice_plane(l)-bz))
    def ac(g,P):
        return (np.atleast_2d(np.asarray(P,float))-layout[g]["offset"])@np.array(layout[g]["rot"])
    G={}
    for g in GEAR:
        grid=Grid(g)
        L={}
        for l,segs in sorted(gseg.get(g,{}).items()):
            S=np.array(segs,float)
            rec=dict(sup=grid.draw(S[S[:,6]==1,:5]))
            for t in (1,3,4):
                rec[t]=grid.draw(S[(S[:,6]==0)&(S[:,5]==t),:5])
            rec["model"]=rec[1]|rec[3]|rec[4]
            rec["e_sup"]=float(S[S[:,6]==1,7].sum())
            L[l]=rec
        tris={}
        for p in geo["parts"][g]:
            v=np.fromfile(out/"stl"/p["stl"],dtype,offset=84)["v"].astype(float)
            tris[p["stl"]]=(p["slot"],p.get("feature",""),np.einsum("ji,nkj->nki",np.array(layout[g]["rot"]).T,v)+layout[g]["offset"])
        G[g]=dict(grid=grid,L=L,tris=tris,Ls=sorted(L))
    _solid_cache={}
    def solid(g,l,which=None):
        # Even-odd fill of each STL's section at layer l's slice plane (bed xy).
        key=(g,l,which)
        if key in _solid_cache:
            return _solid_cache[key]
        grid,zc=G[g]["grid"],slice_plane(l)
        m=np.zeros(grid.shape,bool)
        for name,(slot,feat,T) in G[g]["tris"].items():
            if which and not which(name,slot,feat):
                continue
            z=T[:,:,2]-zc
            z[z==0]=1e-9
            cross=(z.min(1)<0)&(z.max(1)>0)
            segs=[]
            for t,zz in zip(T[cross],z[cross]):
                pts=[t[a]+(t[b]-t[a])*(zz[a]/(zz[a]-zz[b])) for a,b in ((0,1),(1,2),(2,0)) if (zz[a]<0)!=(zz[b]<0)]
                segs.append([*pts[0][:2],*pts[1][:2]])
            segs=np.array(segs).reshape(-1,4)
            if not len(segs):
                continue
            sub=np.zeros(grid.shape,bool)
            ys=grid.y0+(np.arange(grid.shape[1])+.5)*PX
            y0,y1=segs[:,1],segs[:,3]
            lo,hi=np.minimum(y0,y1),np.maximum(y0,y1)
            for j in np.nonzero((ys>=lo.min())&(ys<=hi.max()))[0]:
                yj=ys[j]
                k=(lo<=yj)&(hi>yj)
                if not k.any():
                    continue
                xs=np.sort(segs[k,0]+(yj-y0[k])*(segs[k,2]-segs[k,0])/(y1[k]-y0[k]))
                for a,b in zip(xs[0::2],xs[1::2]):
                    sub[max(0,int((a-grid.x0)/PX+.5)):max(0,int((b-grid.x0)/PX+.5)),j]=True
            m|=sub
        _solid_cache[key]=m
        return m
    gear_detail={}
    # P0 connectivity: per-layer 8-connected deposit islands linked to the next
    # layer where their overlap is >= 0.03 wide; one component per unit; every
    # island overlaps the layer below (model, or support one or two layers below).
    def connect(g,edit=None):
        Ls=G[g]["Ls"]
        labs,nodes,parent=[],[],{}
        def find(a):
            while parent[a]!=a:
                parent[a]=parent[parent[a]]
                a=parent[a]
            return a
        prev=None
        loose=[]
        for k,l in enumerate(Ls):
            m=G[g]["L"][l]["model"]
            if edit:
                m=edit(l,m)
            lab,n=ndimage.label(m,EIGHT)
            labs.append(lab)
            for q in range(1,n+1):
                parent[(k,q)]=(k,q)
            if prev is not None:
                pm,plab=prev
                # support_top_z_distance 0.12: a supported start sits one layer above its support.
                below=pm|G[g]["L"][Ls[k-1]]["sup"]|(G[g]["L"][Ls[k-2]]["sup"] if k>1 else False)
                held=np.bincount(lab[(lab>0)&below],minlength=n+1)
                for q in range(1,n+1):
                    if not held[q]:
                        I,J=np.nonzero(lab==q)
                        A=ac(g,[G[g]["grid"].cx[I,J].mean(),G[g]["grid"].cy[I,J].mean(),slice_plane(l)])[0]
                        loose.append((l,int(len(I)),A.round(2).tolist()))
                inter=(lab>0)&(plab>0)
                if inter.any():
                    d=ndimage.distance_transform_edt(inter)*PX
                    ok=d>=.0225
                    for a,b in set(zip(plab[ok].tolist(),lab[ok].tolist())):
                        ra,rb=find((k-1,a)),find((k,b))
                        if ra!=rb:
                            parent[ra]=rb
            prev=(m,lab)
        comps={}
        for q in parent:
            comps.setdefault(find(q),[]).append(q)
        return labs,find,comps,loose
    def at(g,P_ac):
        # aircraft point -> (layer index, pixel)
        b=to_bed(g,P_ac)
        Ls=G[g]["Ls"]
        l=layer_at(Ls,b[2])
        I,J=G[g]["grid"].ij(b[:2])
        return Ls.index(l),int(I[0]),int(J[0])
    def comp_of(labs,find,k,i,j,r=4):
        sub=labs[k][max(0,i-r):i+r+1,max(0,j-r):j+r+1]
        q=sub[sub>0]
        return find((k,int(np.bincount(q).argmax()))) if len(q) else None
    LAND={"Gear_Nose":6,"Wing":27,"Body":13}
    tires=[t for t in geo["tire_contacts"]]
    roots={}
    for f in geo["gear_features"]:
        if "root" in f["feature"]:
            ys=np.array([r[0] for r in f["rows"]])
            xz=np.array([np.mean(r[1],axis=0) for r in f["rows"]])
            kx=np.polyfit(ys,xz[:,0],1)
            s=np.sign(ys.mean())
            roots[f["feature"]]=dict(group=f["group"],s=s,line=lambda yy,kx=kx,z=float(xz[:,1].mean()):(np.polyval(kx,yy),yy,z),
                                     ys=(s*.20,s*1.62))
    def root_edit(g,names,r=.45,ylo=.60,yhi=1.40):
        def edit(l,m):
            out_=m.copy()
            for n in names:
                R=roots[n]
                # aircraft y of this layer: any point on the plane maps to one y.
                yy=float(ac(g,[*layout[g]["bounds"][:2],slice_plane(l)])[0][1])
                if ylo<=abs(yy)<=yhi:
                    c=to_bed(g,R["line"](yy))
                    out_&=~G[g]["grid"].disc(c[:2],r)
            return out_
        return edit
    def layer_y(g,l):
        return float(ac(g,[*layout[g]["bounds"][:2],slice_plane(l)])[0][1])
    p0={}
    for g in GEAR:
        labs,find,comps,loose=connect(g)
        lg=GLOG[g]
        key=at(g,[lg["x"],lg["y"],lg["seat"]+lg["E"]/2])
        root=comp_of(labs,find,*key)
        big=sorted((len(v) for v in comps.values()),reverse=True)
        ty=[]
        for t in tires:
            if t[0]!=g:
                continue
            k,i,j=at(g,t[1:4])
            lab=labs[k]
            c=to_bed(g,t[1:4])
            m=G[g]["L"][G[g]["Ls"][k]][4]&G[g]["grid"].disc(c[:2],lg["R"])&(lab>0)
            qs=set(lab[m].tolist())
            ty.append(bool(qs) and all(find((k,q))==root for q in qs))
        ends=[]
        for f in geo["gear_features"]:
            if f["group"]==g and f["feature"]=="Tilt positioner":
                r=f["rows"][len(f["rows"])//2]
                for a,b in (r[1][0],r[1][-1]):
                    k,i,j=at(g,[a,r[0],b])
                    ends.append(comp_of(labs,find,k,i,j,2)==root)
        for n,R in roots.items():
            if R["group"]==g:
                for yy in (R["s"]*.30,R["s"]*1.55):
                    k,i,j=at(g,R["line"](yy))
                    ends.append(comp_of(labs,find,k,i,j,2)==root)
        land=first_area.get((g,.2),0)
        need=LAND.get(g,LAND["Wing" if "Wing" in g else "Body"])
        rec=dict(components=len(comps),largest_nodes=big[:3],tyres_in_key=f"{sum(ty)}/{len(ty)}",ends_joined=f"{sum(ends)}/{len(ends)}",
                 first_layer_mm2=round(land,2),land_min=need,unsupported_starts=loose[:5])
        p0[g]=rec
        if len(comps)!=1 or root is None or not all(ty) or not all(ends) or land<need or loose:
            raise ValueError(f"P0 {g}: deposits not one rooted print: {rec}")
        print(f"P0 {g}: 1 component ({big[0]} islands), tyres {rec['tyres_in_key']}, ends {rec['ends_joined']}, "
              f"first layer {land:.2f} mm2 >= {need}, unsupported starts 0")
    if sum(int(r["tyres_in_key"].split("/")[0]) for r in p0.values())!=18:
        raise ValueError(f"P0: axle-tyre joins {[r['tyres_in_key'] for r in p0.values()]} != 18")
    # Controls: sever the front axle neck of Gear_L_Body (disc r1.0, all layers
    # between the tyre inner faces); delete both roots of the starboard nose panel
    # (trial P5 kept) or, with the panels dropped (§7 item 1), sever the nose axle.
    def sever(g,front=True):
        lg=GLOG[g]
        hub=(max if front else min)((h for h in geo["hubs"] if h[0]==g),key=lambda h:h[1])
        inner=min(abs(t[2]-lg["y"]) for t in tires if t[0]==g)-.575
        ctr=to_bed(g,[hub[1],lg["y"],hub[3]])[:2]
        return lambda l,m:m&~G[g]["grid"].disc(ctr,1.0) if abs(layer_y(g,l)-lg["y"])<inner else m
    g="Gear_L_Body"
    c1=len(connect(g,sever(g))[2])
    SB=[n for n in roots if n.endswith("starboard")]
    c2=len(connect("Gear_Nose",root_edit("Gear_Nose",SB) if SB else sever("Gear_Nose"))[2])
    n2="starboard nose roots deleted" if SB else "nose axle neck severed (aft panels dropped)"
    if c1<2 or c2<2:
        raise ValueError(f"P0 controls pass: axle severed {c1} comps, {n2} {c2} comps")
    print(f"P0 control: {g} front axle neck severed -> {c1} components; {n2} -> {c2} components")
    gear_detail["P0"]=dict(units=p0,control={"axle_severed_components":c1,n2:c2})
    # P1: c19 coverage (own slot's tool, 0.25 reach, >= 0.60) plus the deposited
    # chord (below) >= 0.45 at every core station.
    gear_feats=geo["gear_features"]
    MAINS=("Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body")
    want={(g,f) for g in MAINS for f in ("Torque link upper arm","Torque link lower arm","Side brace","Torque link pin boss",
                                           "Piston","Tilt positioner","Drag brace")}| \
         {("Gear_L_Body","Steering collar"),("Gear_R_Body","Steering collar")}| \
         {("Gear_Nose",f) for f in ("Torque link upper arm","Torque link lower arm","Steering lug starboard","Steering lug port",
                                    "Piston","Drag brace","Taxi light housing")}
    AFT=geo.get("gear_variant")=="full"
    if AFT:
        want|={("Gear_Nose",f"Aft door root {r} {s}") for r in ("R1","R2") for s in ("port","starboard")}
    NF=41 if AFT else 37
    have=[(f["group"],f["feature"]) for f in gear_feats]
    if len(want)!=NF or len(have)!=NF or set(have)!=want:
        raise ValueError(f"gear features changed ({len(have)} of {NF}): {sorted(set(have)^want)}")
    def feature_rows(f,lay=None):
        samples,feet=[],{}
        for yy,pts2,foot in f["rows"]:
            if not len(pts2):
                continue
            pts=np.array([to_bed(f["group"],[a,yy,b],lay) for a,b in pts2])
            if np.ptp(pts[:,2])>.005:
                raise ValueError(f"{f['group']} {f['feature']}: sample row is not level on the bed")
            bz=float(pts[:,2].mean())
            k=round((bz-.14)/.12)
            if k<1 or abs(bz-(.14+.12*k))>.011:
                continue
            layer=round(.2+.12*k,2)
            feet.setdefault(layer,[]).append(np.array([to_bed(f["group"],[a,yy,b],lay)[:2] for a,b in foot]))
            samples+=[[layer,p[0],p[1],False] for p in pts]
        return samples,feet
    def score_feature(f,samples,foot,suppress=False):
        rows={}
        for s in samples:
            rows.setdefault(s[0],[]).append(s)
        g=f["group"]
        for layer,ss in rows.items():
            segs=own_segs(g,layer,f["slot"])[:,:4]
            if suppress:
                segs=drop_in(segs,foot[layer])
            if not len(segs):
                continue
            a,d=segs[:,:2],segs[:,2:]-segs[:,:2]
            L2=(d*d).sum(1)
            for s in ss:
                p=np.array(s[1:3])
                t=np.clip(((p-a)*d).sum(1)/np.where(L2==0,1,L2),0,1)
                s[3]=bool((np.hypot(*(a+d*t[:,None]-p).T)<.25).any())
        covered=sum(s[3] for s in samples)
        layers=sorted(l for l,ss in rows.items() if sum(s[3] for s in ss)*2>=len(ss))
        return dict(group=f["group"],feature=f["feature"],slot=f["slot"],samples=len(samples),
                    coverage=round(covered/max(1,len(samples)),3),layers=layers)
    def own_segs(g,layer,slot,src=None):
        # Own object, own slot, no supports: x, y, X, Y, WIDTH, G-code line.
        return np.array([[*s[:5],s[8]] for s in (src or gseg)[g].get(layer,[]) if s[5]==slot and not s[6]],float).reshape(-1,6)
    def drop_in(segs,polys,keep=None,step=.05):
        # Split into <= step pieces; drop pieces whose midpoint is inside the foot (and keep(mid) is False).
        if not len(segs):
            return segs
        n=np.maximum(1,np.ceil(np.hypot(segs[:,2]-segs[:,0],segs[:,3]-segs[:,1])/step)).astype(int)
        idx=np.repeat(np.arange(len(segs)),n)
        k=np.concatenate([np.arange(m) for m in n])
        a,b=segs[idx,:2],segs[idx,2:4]
        t0,t1=(k/n[idx])[:,None],((k+1)/n[idx])[:,None]
        out=np.hstack([a+(b-a)*t0,a+(b-a)*t1,segs[idx,4:]])
        mid=(out[:,:2]+out[:,2:4])/2
        drop=np.zeros(len(out),bool)
        for poly in polys:
            drop|=inside(poly,mid)
        if keep is not None:
            drop&=~keep(mid)
        return out[~drop]
    # P1 chord (C4): own-object, own-slot G-code bead capsules (segment +- WIDTH/2,
    # supports excluded). At 0.01 mm stations over the central 20-80 % of each
    # feature's designed axis, a transverse line in the layer plane, normal to the
    # axis; the chord is the union interval containing the axis point (gaps merge
    # only <= 0.010; uncovered = 0). Core: round features' layers whose slice plane
    # is within 0.13 of the centre plane; prismatic features, every layer.
    def chords(P,nv,S):
        # P (m,2) stations, nv (2,) transverse unit, S (k,6) capsules -> chord (m,), nearest line (m,)
        out=np.zeros(len(P))
        line=np.zeros(len(P),int)
        if not len(S):
            return out,line
        A,B,r=S[:,:2],S[:,2:4],S[:,4]/2
        D=B-A
        Ln=np.hypot(*D.T)
        e=D/np.where(Ln>0,Ln,1)[:,None]
        e[Ln==0]=[1,0]
        ep=np.c_[-e[:,1],e[:,0]]
        for q,p in enumerate(P):
            lo=np.full(len(S),np.inf)
            hi=np.full(len(S),-np.inf)
            for C in (A,B):
                dd=p-C
                bb=dd@nv
                disc=bb*bb-((dd*dd).sum(1)-r*r)
                ok=disc>=0
                sq=np.sqrt(np.where(ok,disc,0))
                lo=np.where(ok,np.minimum(lo,-bb-sq),lo)
                hi=np.where(ok,np.maximum(hi,-bb+sq),hi)
            u0,v0=((p-A)*e).sum(1),((p-A)*ep).sum(1)
            cu,cv=e@nv,ep@nv
            rl,rh=np.full(len(S),-np.inf),np.full(len(S),np.inf)
            for c0,cc,mn,mx in ((u0,cu,0,Ln),(v0,cv,-r,r)):
                small=np.abs(cc)<1e-12
                ccs=np.where(small,1,cc)
                t1,t2=(mn-c0)/ccs,(mx-c0)/ccs
                rl=np.where(small,np.where((c0>=mn)&(c0<=mx),rl,np.inf),np.maximum(rl,np.minimum(t1,t2)))
                rh=np.where(small,np.where((c0>=mn)&(c0<=mx),rh,-np.inf),np.minimum(rh,np.maximum(t1,t2)))
            ok=rl<=rh
            lo=np.where(ok,np.minimum(lo,rl),lo)
            hi=np.where(ok,np.maximum(hi,rh),hi)
            k=np.nonzero(lo<=hi)[0]
            dist=np.hypot(*(A+D*np.clip(((p-A)*D).sum(1)/np.where(Ln>0,Ln*Ln,1),0,1)[:,None]-p).T)
            line[q]=int(S[np.argmin(dist),5])
            if not len(k):
                continue
            iv=sorted(zip(lo[k],hi[k]))
            cl,ch=iv[0]
            for a_,b_ in iv[1:]+[(np.inf,np.inf)]:
                if a_<=ch+.010:
                    ch=max(ch,b_)
                    continue
                if cl<=0<=ch:
                    out[q]=ch-cl
                    break
                cl,ch=a_,b_
        return out,line
    def seg_dist(p,S):
        A,B=S[:,:2],S[:,2:4]
        D=B-A
        L2=(D*D).sum(1)
        t=np.clip(((p-A)*D).sum(1)/np.where(L2>0,L2,1),0,1)
        return np.hypot(*(A+D*t[:,None]-p).T)
    def join_cap(f,layer,p,nv,S,edit,o,d,L,src=None):
        # §8.1: a core station is a join cap (reported, not gated) only if (a) along its
        # transverse line the own-slot deposits around it lie only inside bead end caps
        # (axial projection outside [A,B], < w/2 from the end); (b) each cap tip is <= 0.05
        # from a same-layer, same-unit deposit outside the feature's own bead set; (c) each
        # cap tip is inside an own-slot capsule on layer k-1 or k+1.
        g=f["group"]
        if not len(S):
            return None
        A,B,r=S[:,:2],S[:,2:4],S[:,4]/2
        D=B-A
        Ln=np.hypot(*D.T)
        e=D/np.where(Ln>0,Ln,1)[:,None]
        ss=np.arange(-.4,.4001,.002)
        cov=[]
        for s_ in ss:
            q=p+s_*nv
            cov.append(np.nonzero(seg_dist(q,S)<=r)[0])
        i0=int(np.argmin(np.abs(ss)))
        if not len(cov[i0]):
            return None
        lo=hi=i0
        while lo>0 and len(cov[lo-1]):
            lo-=1
        while hi<len(ss)-1 and len(cov[hi+1]):
            hi+=1
        caps=set()
        for i in range(lo,hi+1):
            q=p+ss[i]*nv
            for j in cov[i]:
                u=float((q-A[j])@e[j])
                if Ln[j]>0 and -r[j]<u<0:
                    caps.add((j,0))
                elif Ln[j]>0 and Ln[j]<u<Ln[j]+r[j]:
                    caps.add((j,1))
                else:
                    return None
        # own bead set: own-slot beads inside the feature foot (all own-slot beads when no foot is known: stricter)
        mine=np.zeros(len(S),bool) if "foot" in f else np.ones(len(S),bool)
        for poly in f.get("foot",{}).get(layer,[]):
            mine|=inside(poly,(A+B)/2)
        other=[x for x in (src or gseg)[g].get(layer,[]) if not x[6] and x[5]!=f["slot"]]
        other=np.array([x[:5] for x in other],float).reshape(-1,5)
        other=np.vstack([other,S[~mine,:5]])
        adj=[]
        for dl in (-.12,.12):
            l2=round(layer+dl,2)
            S2=own_segs(g,l2,f["slot"],src)
            if edit is not None:
                S2=edit(l2,S2,o,d,L)
            adj.append(S2)
        adj=np.vstack(adj) if any(len(a_) for a_ in adj) else np.zeros((0,6))
        out=[]
        for j,end in sorted(caps):
            tip=(B[j]+e[j]*r[j]) if end else (A[j]-e[j]*r[j])
            keep=np.ones(len(other),bool)
            if not mine[j]:
                keep[len(other)-int((~mine).sum())+int((~mine[:j]).sum())]=False
            db=float((seg_dist(tip,other[keep])-other[keep,4]/2).min()) if keep.any() else 9.
            dc=float((seg_dist(tip,adj)-adj[:,4]/2).min()) if len(adj) else 9.
            if db>.05 or dc>0:
                return None
            out.append(dict(line=int(S[j,5]),end="start" if end==0 else "end",tip=np.round(tip,3).tolist(),
                            foreign=round(db,3),adjacent=round(dc,3),t=round(float(((A[j] if end==0 else B[j])-o)@d),3),w=round(float(S[j,4]),4)))
        return out
    def chord_feature(f,ax,edit=None,src=None,lay=None):
        g=f["group"]
        recs=[]
        seen=set()
        if ax.get("kind")=="oblique":
            # A rod crossing the layers: 0.01 stations on its 3-D free axis (20-80 %); each
            # station is chorded in every layer whose slice plane is within 0.13 of it.
            A,B=(np.asarray(to_bed(g,p_,lay),float) for p_ in ax["axis3"])
            L3=float(np.linalg.norm(B-A))
            Q=A+np.arange(.2*L3,.8*L3+1e-9,.01)[:,None]*(B-A)/L3 if L3>=.01 else np.zeros((0,3))
            d=(B-A)[:2]/max(np.hypot(*(B-A)[:2]),1e-9)
            nv=np.array([-d[1],d[0]])
            per={}
            for q in Q:
                for k in range(round((q[2]-.14)/.12)-2,round((q[2]-.14)/.12)+3):
                    layer=round(.2+.12*k,2)
                    if k>=0 and abs(slice_plane(layer)-q[2])<=.13:
                        per.setdefault(layer,[]).append(q[:2])
            for layer,P in per.items():
                P=np.array(P)
                S=own_segs(g,layer,f["slot"],src)
                if edit:
                    S=edit(layer,S,A[:2],d,L3)
                c,ln=chords(P,nv,S)
                recs+=[(float(v),True,layer,p_,int(l_),join_cap(f,layer,p_,nv,S,edit,A[:2],d,L3,src) if v<.4499 else None)
                       for p_,v,l_ in zip(P,c,ln)]
        for yy,a0,b0,a1,b1 in ([] if ax.get("kind")=="oblique" else ax["axis"]):
            P0,P1=to_bed(g,[a0,yy,b0],lay),to_bed(g,[a1,yy,b1],lay)
            bz=float(P0[2])
            k=round((bz-.14)/.12)
            if k<1 or abs(bz-(.14+.12*k))>.011:
                continue
            layer=round(.2+.12*k,2)
            if layer in seen:
                continue
            seen.add(layer)
            if ax["kind"]=="round":
                zc=float(to_bed(g,[(a0+a1)/2,ax["y0"],(b0+b1)/2],lay)[2])
                core=abs(slice_plane(layer)-zc)<=.13
            else:
                core=True
            d=(P1-P0)[:2]
            Lx=float(np.hypot(*d))
            d=d/Lx
            nv=np.array([-d[1],d[0]])
            T=np.arange(.2*Lx,.8*Lx+1e-9,.01)
            P=P0[:2]+T[:,None]*d
            S=own_segs(g,layer,f["slot"],src)
            if edit:
                S=edit(layer,S,P0[:2],d,Lx)
            if len(S):
                near=np.hypot(*(((S[:,:2]+S[:,2:4])/2)-(P0[:2]+P1[:2])/2).T)<=Lx/2+S[:,4]+np.hypot(S[:,2]-S[:,0],S[:,3]-S[:,1])/2+1.5
                S=S[near]
            c,ln=chords(P,nv,S)
            for t,p,v,l_ in zip(T,P,c,ln):
                recs.append((float(v),core,layer,p,int(l_),join_cap(f,layer,p,nv,S,edit,P0[:2],d,Lx,src) if core and v<.4499 else None))
        jc=[r for r in recs if r[1] and r[5]]
        core=[r for r in recs if r[1] and not r[5]]
        shoulder=[r[0] for r in recs if not r[1]]
        res=dict(group=g,feature=f["feature"],kind=ax["kind"],core_samples=len(core),layers=sorted({r[2] for r in core}),
                 free=ax.get("kind")!="oblique" or float(np.linalg.norm(np.subtract(*ax["axis3"])))>=.01,
                 shoulder_min=round(min(shoulder),3) if shoulder else None,
                 join_caps=[dict(chord=round(r[0],4),layer=r[2],bed=np.round([*r[3],slice_plane(r[2])],3).tolist(),caps=r[5]) for r in jc])
        if core:
            w=min(core,key=lambda r:r[0])
            bed=[*w[3],slice_plane(w[2])]
            res.update(min=round(w[0],4),median=round(float(np.median([r[0] for r in core])),3),n_thin=sum(r[0]<.4499 for r in core),
                       worst=dict(bed=np.round(bed,3).tolist(),aircraft=ac(g,bed)[0].round(3).tolist() if lay is None else
                                  ((np.array(bed)-lay[g]["offset"])@np.array(lay[g]["rot"])).round(3).tolist(),line=w[4]))
        else:
            res.update(min=0.,median=0.,worst=None)
        return res
    AXES={(f["group"],f["feature"],i):f for i,f in enumerate(gear_feats)}
    def p1_line(r):
        w=r["worst"]
        if not r["free"]:
            return f"  P1 {r['group']} {r['feature']} ({r['kind']}): no free length (joined to the oleo and shoulder at both ends), chord not gated"
        return (f"  P1 {r['group']} {r['feature']} ({r['kind']}, {len(r['layers'])} core layers, {r['core_samples']} samples): "
                f"min {r['min']:.4f} median {r['median']:.3f} (<0.4499: {r.get('n_thin',0)}) worst bed {w['bed'] if w else None} aircraft {w['aircraft'] if w else None} "
                f"G-code L{w['line'] if w else None}; shoulder min {r['shoulder_min']}"
                +"".join(f"; join-cap (report only) chord {j['chord']:.4f} Z{j['layer']:.2f} bed {j['bed']} "
                         +", ".join(f"L{c['line']} {c['end']} cap w {c['w']} tip {c['tip']} {c['foreign']:+.3f} from foreign, "
                                    f"{c['adjacent']:+.3f} in layer k+-1" for c in j['caps']) for j in r["join_caps"]))
    for f in gear_feats:
        f["samples"],f["foot"]=feature_rows(f)
        if not f.get("axis"):
            raise ValueError(f"{f['group']} {f['feature']}: no designed axis for the P1 chord")
    gear_report=[score_feature(f,[list(s) for s in f["samples"]],f["foot"],SUPPRESS_GEAR) for f in gear_feats]
    chord_report=[chord_feature(f,f,(lambda l,S,o,d,L,f=f:drop_in(S,f["foot"].get(l,[]))) if SUPPRESS_GEAR else None)
                  for f in gear_feats]
    if SUPPRESS_GEAR:
        alive=[r for r in gear_report if r["coverage"]>=.6]
        for r,c in zip(gear_report,chord_report):
            print("SUPPRESSED:",r["group"],r["feature"],r["coverage"],len(r["layers"]),"layers, chord min",c["min"])
        if alive or len(gear_report)!=NF or any(not r["samples"] for r in gear_report) or any(c["min"]>=.4499 for c in chord_report):
            raise ValueError(f"Gear feature gate passes with the feature's own paths removed: {alive}")
        print(f"NEGATIVE CONTROL OK: all {len(gear_report)} gear features fail when their own paths are removed "
              f"(coverage and P1 chord: max chord min {max(c['min'] for c in chord_report):.3f} < 0.4499)")
        sys.exit(0)
    weak=[r for r in gear_report if r["coverage"]<.6 or not r["samples"] or
          (r["group"]=="Gear_Nose" and len(r["layers"])<(2 if "root" in r["feature"] else 4)) or
          (r["feature"]=="Torque link pin boss" and len(r["layers"])<3)]
    # A brace stub joined at both ends (body side brace: oleo below, shoulder above) has no free length to chord.
    thin=[c for c in chord_report if c["free"] and (not c["core_samples"] or c["min"]<.4499)]
    for c in sorted(chord_report,key=lambda c:c["min"]):
        print(p1_line(c))
    if weak or thin:
        raise ValueError(f"P1 gear features lost or thinner than 0.45 in G-code: {weak} {[(c['group'],c['feature'],c['min']) for c in thin]}")
    print(f"P1 {len(gear_report)} gear features: coverage min {min(r['coverage'] for r in gear_report)}; chord at "
          f"{sum(c['core_samples'] for c in chord_report)} core stations min {min(c['min'] for c in chord_report if c['free']):.4f} mm (>= 0.4499)")
    # Controls (each must fail): a positioner's core as a 0.35 rail; the rail 0.05
    # beside a foreign same-slot bead (both on the worst rod, Gear_L_Wing); a patchy
    # core (0.35 over 0.10 of the length) on Gear_L_Body (on the shorter wing rod a
    # 10 % patch is healed by the neighbouring bead caps).
    lw=next(f for f in gear_feats if f["group"]=="Gear_L_Wing" and f["feature"]=="Tilt positioner")
    lb=next(f for f in gear_feats if f["group"]=="Gear_L_Body" and f["feature"]=="Tilt positioner")
    def rail(mode,lf):
        def edit(l,S,o,d,L):
            foot=lf["foot"].get(l,[])
            nv=np.array([-d[1],d[0]])
            if mode=="patch":
                # every own-slot piece in the slab t0..t1 within 1.0 of the axis (the island skin lies outside the foot)
                t0,t1=.45*L,.55*L
                S=drop_in(S,[np.array([o+t0*d-nv,o+t1*d-nv,o+t1*d+nv,o+t0*d+nv])])
            else:
                t0,t1=0.,L
                S=drop_in(S,foot)
            add=[[*(o+t0*d),*(o+t1*d),.35,0]]
            if mode=="foreign":
                off=.175+.05+.21
                add.append([*(o+t0*d+off*nv),*(o+t1*d+off*nv),.42,0])
            return np.vstack([S,np.array(add,float)])
        return edit
    ctl1={}
    for mode,lf in (("rail",lw),("foreign",lw),("patch",lb)):
        r=chord_feature(lf,lf,rail(mode,lf))
        ctl1[mode]=r["min"]
        if r["min"]>=.4499:
            raise ValueError(f"P1 {mode} control passes: {r['min']}")
    print(f"P1 controls: Gear_L_Wing positioner core as a 0.35 rail -> {ctl1['rail']:.4f}; 0.35 rail 0.05 beside a foreign "
          f"0.42 bead -> {ctl1['foreign']:.4f}; Gear_L_Body patchy core (0.35 over 0.10 of the length) -> {ctl1['patch']:.4f} (each < 0.4499: fail)")
    # Join-cap controls on the Gear_L_Wing positioner's join-cap layer (each must fail):
    # J1 the run truncated 0.30 short of the join (cap in air); J2 a 0.10 break mid-core
    # (two facing caps in air); J3 a 0.35 neck 0.10 long starting w/2 + 0.05 from the cap tip.
    cw=next(c for c in chord_report if c["group"]=="Gear_L_Wing" and c["feature"]=="Tilt positioner")
    if not cw["join_caps"]:
        raise ValueError("P1 join-cap controls: no join-cap station on the Gear_L_Wing positioner")
    jl=cw["join_caps"][0]["layer"]
    cap0=cw["join_caps"][0]["caps"][0]
    def clip(u0,u1,neck=False):
        # remove own deposits u0..u1 from the cap start, measured away from the join
        def edit(l,S,o,d,L):
            if l!=jl:
                return S
            nv=np.array([-d[1],d[0]])
            tA=cap0["t"]
            sg=1 if (np.array(cap0["tip"])-o)@d<tA else -1
            a,b=sorted((tA+sg*u0,tA+sg*u1))
            S=drop_in(S,[np.array([o+a*d-.6*nv,o+b*d-.6*nv,o+b*d+.6*nv,o+a*d+.6*nv])],step=.005)
            if neck:
                S=np.vstack([S,np.array([[*(o+(a+r0)*d),*(o+(b-r0)*d),.35,0]],float)])
                jctl["neck"]=float(chords(np.array([o+(tA+sg*.10)*d]),nv,S)[0][0])
            return S
        return edit
    r0=cap0["w"]/2
    def jmid(l,S,o,d,L):
        if l!=jl:
            return S
        nv=np.array([-d[1],d[0]])
        a,b=.5*L-.05-r0,.5*L+.05+r0
        return drop_in(S,[np.array([o+a*d-.6*nv,o+b*d-.6*nv,o+b*d+.6*nv,o+a*d+.6*nv])],step=.005)
    jctl={"neck":None}
    for name,ed in (("J1",clip(-5,.30)),("J2",jmid),("J3",clip(.05-r0,.15+r0,neck=True))):
        r=chord_feature(lw,lw,ed)
        jctl[name]=dict(min=r["min"],join_caps=len(r["join_caps"]),line=r["worst"]["line"] if r["worst"] else None)
        if r["min"]>=.4499:
            raise ValueError(f"P1 join-cap control {name} passes: {r['min']} {r['join_caps']}")
    ctl1["join_cap"]=jctl
    print(f"P1 join-cap controls on Gear_L_Wing Z{jl:.2f} (cap L{cap0['line']} {cap0['end']}, tip {cap0['tip']}): "
          f"J1 run 0.30 short of the join (cap in air) -> {jctl['J1']['min']:.4f}; J2 0.10 mid-core break -> {jctl['J2']['min']:.4f}; "
          f"J3 0.35 neck 0.10 long at w/2+0.05 from the cap tip -> {jctl['J3']['min']:.4f} (neck centre chord {jctl['neck']:.4f}) (each < 0.4499: fail)")
    # --p1-baseline DIR: the same chord on an earlier slice's G-code (run2: 0.420 wing positioner, 0.446 taxi housing) must fail.
    P1_BASE=None
    if "--p1-baseline" in sys.argv[2:]:
        P1_BASE=Path(sys.argv[sys.argv.index("--p1-baseline")+1])
        lay_b=json.loads((P1_BASE/"slice/layout.json").read_text())
        feats_b=json.loads((P1_BASE/"geometry.json").read_text())["gear_features"]
        gs_b={}
        for group,feature,tool,z,w,x,y,X,Y,e in paths(P1_BASE,{1}):
            if (group or "").startswith("Gear_") and feature and not feature.startswith(("Custom","Prime tower")):
                gs_b.setdefault(group,{}).setdefault(round(z,2),[]).append((x,y,X,Y,w,tool,feature.startswith("Support"),e,paths.line))
        base=[]
        for fb,f in zip(feats_b,gear_feats):
            if (fb["group"],fb["feature"])!=(f["group"],f["feature"]):
                raise ValueError("P1 baseline feature list differs")
            base.append(chord_feature(fb,f,src=gs_b,lay=lay_b))
        bad=[c for c in base if c["free"] and c["min"]<.4499]
        for c in sorted(bad,key=lambda c:c["min"]):
            print("  baseline"+p1_line(c))
        need={"Tilt positioner","Taxi light housing"}
        if not need<={c["feature"] for c in bad}:
            raise ValueError(f"P1 baseline control passes: {[(c['group'],c['feature'],c['min']) for c in bad]}")
        print(f"NEGATIVE CONTROL OK: P1 on {P1_BASE} G-code fails: "+", ".join(f"{c['group'][5:]} {c['feature']} {c['min']:.3f} L{c['worst']['line']}" for c in bad))
    gear_detail["P1"]=dict(features=gear_report,chord=chord_report,controls=ctl1)
    # C2w (§8.3): nominal gear outer-wall width witness on plate 1. Above the first layer
    # the modal gear "Outer wall" LINE_WIDTH must be 0.459992 with no tag at the global
    # 0.419992; narrower Arachne tags are reported (feature widths are gated by P1).
    def c2w(d):
        ids,_=slice_names(d)
        obj=feat=None
        z=0.
        tags={}
        for line in (d/"slice/Metadata/plate_1.gcode").open():
            if line.startswith("; start printing object, unique label id:"):
                obj=ids[line.split(":")[-1].strip()]
            elif line.startswith("; stop printing object"):
                obj=None
            elif line.startswith("; FEATURE:"):
                feat=line[10:].strip()
            elif line.startswith("; Z_HEIGHT:"):
                z=float(line.split(":")[-1])
            elif line.startswith("; LINE_WIDTH:") and (obj or "").startswith("Gear_") and feat=="Outer wall" and z>.21:
                w=round(float(line.split(":")[-1]),6)
                tags[w]=tags.get(w,0)+1
        mode=max(tags,key=tags.get)
        thin=[w for w in tags if w<.45]
        return dict(tags=sum(tags.values()),mode=mode,mode_n=tags[mode],nominal_042=tags.get(.419992,0),
                    arachne_lt045=sum(tags[w] for w in thin),arachne_min=min(thin) if thin else None)
    def c2w_ok(r):
        return r["mode"]==.459992 and r["nominal_042"]==0
    c2=c2w(out)
    if not c2w_ok(c2):
        raise ValueError(f"C2w fails: {c2}")
    print(f"C2w gear outer wall above layer 1: modal width {c2['mode']:.6f} ({c2['mode_n']} of {c2['tags']} tags; need 0.459992), "
          f"{c2['nominal_042']} tags at 0.419992 (need 0); Arachne tags < 0.45: {c2['arachne_lt045']}, min {c2['arachne_min']:.6f} "
          f"(report only; feature widths gated by P1)")
    if P1_BASE:
        c2b=c2w(P1_BASE)
        if c2w_ok(c2b):
            raise ValueError(f"C2w baseline control passes: {c2b}")
        print(f"NEGATIVE CONTROL OK: C2w on {P1_BASE} G-code fails: modal {c2b['mode']:.6f} ({c2b['mode_n']} tags), "
              f"{c2b['nominal_042']} tags at 0.419992")
    gear_detail["C2w"]=dict(c2,baseline=c2b if P1_BASE else None)
    # P1h: top-face hubs on their top alloy layer. With the dish (trial) it must
    # be open with its cap deposited; with the solid face (§7 item 3) alloy must
    # cover >= 0.80 of r <= 0.74, and the same layer with the r0.30-0.74 annulus
    # removed (the dish) must fail.
    p1h=[]
    DISH=any(h[5]=="dish" for h in geo["hubs"])
    for h in geo["hubs"]:
        if h[5]=="bed":
            continue
        g=h[0]
        c=to_bed(g,h[1:4])
        grid=G[g]["grid"]
        r=np.hypot(grid.cx-c[0],grid.cy-c[1])
        top=max(l for l in G[g]["Ls"] if (G[g]["L"][l][3]&(r<=.80)).any())
        a3=G[g]["L"][top][3]
        ann=(r>=.30)&(r<=.74)
        if DISH:
            cov,cap=float(a3[ann].mean()),float(a3[r<=.20].mean())
            p1h.append((g,round(float(h[2]),3),top,round(cov,3),round(cap,3)))
            if cov>.50 or cap<.50:
                raise ValueError(f"P1h {g} hub dish not open on its top layer {top}: annulus {cov:.2f}, cap {cap:.2f}")
            if float((a3|ann)[ann].mean())<=.50:
                raise ValueError("P1h filled-dish control passes")
        else:
            face=r<=.74
            cov,ctl=float(a3[face].mean()),float((a3&~ann)[face].mean())
            p1h.append((g,round(float(h[2]),3),top,round(cov,3),round(ctl,3)))
            if cov<.80:
                raise ValueError(f"P1h {g} solid hub face not deposited on its top layer {top}: {cov:.2f}")
            if ctl>=.80:
                raise ValueError(f"P1h dish-annulus control passes: {ctl:.2f}")
    if DISH:
        print(f"P1h {len(p1h)} dish hubs: annulus alloy max {max(p[3] for p in p1h)} (<= 0.50), cap min {min(p[4] for p in p1h)}; "
              f"filled-dish control 1.000 fails (G7 measures the bed cone, unchanged)")
    else:
        print(f"P1h {len(p1h)} solid top-face hubs (dish dropped, §7 item 3): alloy r<=0.74 min {min(p[3] for p in p1h)} (>= 0.80); "
              f"control dish annulus r0.30-0.74 removed max {max(p[4] for p in p1h)} (< 0.80) fails")
    gear_detail["P1h"]=p1h
    # P2 / P4: the gap between each main unit's port and starboard tyres. Mask =
    # pixels inside the axle discs (radius = actual tyre edge on the nearest tyre
    # layer, less 0.10) that are > 0.25 from any designed body section (axle,
    # beam, piston, links, braces, positioner). Inter-tyre gaps for supports also
    # include the fore-aft gap between each side's two tyres on the tyre layers.
    p2,p4_={},{}
    FIL=math.pi*(1.75/2)**2*1.24e-3
    def tyre_delete(g,t,w=.575):
        # Edit removing tyre t's own deposits: tool-4 pixels within its envelope + 0.10.
        c=to_bed(g,t[1:4])
        R=GLOG[g]["R"]+.10
        def edit(l,m):
            if abs(layer_y(g,l)-t[2])>w+.10:
                return m
            return m&~(G[g]["L"][l][4]&G[g]["grid"].disc(c[:2],R))
        return edit
    def piston_layers(g):
        f=next(f for f in gear_feats if f["group"]==g and f["feature"]=="Piston")
        r=score_feature(f,[list(s) for s in f["samples"]],f["foot"])
        return r["layers"]
    for g in MAINS:
        lg=GLOG[g]
        grid=G[g]["grid"]
        Ls=G[g]["Ls"]
        TT=[t for t in tires if t[0]==g]
        inner=min(abs(t[2]-lg["y"]) for t in TT)-.575
        axles=sorted({(t[1],t[3]) for t in TT})
        edge={}
        for ax in axles:
            tl=[t for t in TT if (t[1],t[3])==ax]
            rs=[]
            for t in tl:
                k,i,j=at(g,t[1:4])
                c=to_bed(g,t[1:4])[:2]
                m=G[g]["L"][Ls[k]][4]&grid.disc(c,2.2)
                rs.append(float(np.hypot(grid.cx[m]-c[0],grid.cy[m]-c[1]).max()) if m.any() else 0.)
            edge[ax]=min(rs)
        def gap_mask(l,which="lr"):
            yy=layer_y(g,l)
            m=np.zeros(grid.shape,bool)
            if which=="lr" and abs(yy-lg["y"])<inner-.05:
                for ax,R in edge.items():
                    m|=grid.disc(to_bed(g,[ax[0],yy,ax[1]])[:2],R-.10)
            if which=="fa" and abs(yy-lg["y"])>=inner+.05:
                (xa,za),(xb,zb)=axles
                A,B=to_bed(g,[xa,yy,za])[:2],to_bed(g,[xb,yy,zb])[:2]
                R=min(edge.values())
                d=B-A
                tt=np.clip(((grid.cx-A[0])*d[0]+(grid.cy-A[1])*d[1])/(d@d),0,1)
                cap=np.hypot(grid.cx-A[0]-tt*d[0],grid.cy-A[1]-tt*d[1])<=R-.10
                m|=cap&~grid.disc(A,R+.10)&~grid.disc(B,R+.10)
            if m.any():
                body=solid(g,l)
                m&=ndimage.distance_transform_edt(~body)*PX>.25
            return m
        pl=[l for l in piston_layers(g) if abs(layer_y(g,l)-lg["y"])<inner-.05]
        clear=[]
        for l in pl:
            m=gap_mask(l)
            rec=G[g]["L"][l]
            clear.append((l,int(m.sum()),int((m&(rec["model"]|rec["sup"])).sum())))
        ok=sum(1 for _,n,hit in clear if n and not hit)
        if any(v<=0 for v in edge.values()) or not pl or ok*3<2*len(pl):
            raise ValueError(f"P2 {g}: inter-tyre gap filled: {clear}, tyre edges {edge}")
        # Controls: keel bead across the gap on every piston layer; one wheel deleted.
        keel=0
        for l,n,_ in clear:
            m=gap_mask(l)
            I,J=np.nonzero(m)
            if not len(I):
                continue
            a,b=np.argmin(grid.cx[m]),np.argmax(grid.cx[m])
            bead=grid.draw([[grid.cx[m][a],grid.cy[m][a],grid.cx[m][b],grid.cy[m][b],.42]])
            keel+=bool((m&bead).any())
        if (len(pl)-keel)*3>=2*len(pl):
            raise ValueError(f"P2 {g}: keel-bead control passes")
        # One tyre's own deposits deleted (its tool-4 envelope + 0.10) must fail P2 and P0.
        t0=next(t for t in TT if (t[1],t[3])==axles[0])
        dele=tyre_delete(g,t0)
        k,i,j=at(g,t0[1:4])
        c=to_bed(g,t0[1:4])[:2]
        m=dele(Ls[k],G[g]["L"][Ls[k]][4])&grid.disc(c,2.2)
        e_del=float(np.hypot(grid.cx[m]-c[0],grid.cy[m]-c[1]).max()) if m.any() else 0.
        labs_d,find_d,comps_d,_=connect(g,dele)
        root_d=comp_of(labs_d,find_d,*at(g,[lg["x"],lg["y"],lg["seat"]+lg["E"]/2]))
        md=dele(Ls[k],G[g]["L"][Ls[k]][4])&grid.disc(c,lg["R"])&(labs_d[k]>0)
        p0_tyre=bool(md.any()) and all(find_d((k,q))==root_d for q in set(labs_d[k][md].tolist()))
        if e_del>0 or p0_tyre:
            raise ValueError(f"P2 {g}: one-tyre deletion control passes (edge {e_del:.3f}, P0 tyre joined {p0_tyre})")
        p2[g]=dict(piston_layers=len(pl),clear_layers=ok,mask_px=[n for _,n,_ in clear],tyre_edge_mm={str(k):round(v,3) for k,v in edge.items()},
                   keel_control_hit_layers=keel,one_tyre_deleted=dict(edge=e_del,p0_tyre_joined=p0_tyre))
        print(f"P2 {g}: inter-tyre gap clear on {ok}/{len(pl)} piston layers (>= 2/3), tyre edges "
              f"{[round(v,3) for v in edge.values()]}; keel bead hits {keel}/{len(pl)}; one tyre's deposits deleted -> tyre edge {e_del:.3f}, P0 tyre joined {p0_tyre}: fail")
    # P4a-e (C5): supports on all five units, bead-aware rasters as P0.
    # a: every 3-D support component (adjacent-layer overlap >= 0.03 wide) reaches
    #    layer 1; b: no support under a tyre (support k vs tool 4 at k+1/k+2: 0 px);
    # c: same-layer support to tyre bead edge >= 0.10; d: support resting on a
    #    bed-side tyre at k-1/k-2 <= 0.30 mm2 per unit; e: below every support
    #    pixel no model deposit, except P4d pixels. Also support mass <= run2 +
    #    0.010 g and the run2 component count; top interface mm2 per tool reported.
    RUN2_SUP={"Gear_L_Wing":(.071,1),"Gear_R_Wing":(.071,1),"Gear_L_Body":(.071,1),"Gear_R_Body":(.071,1),"Gear_Nose":(.055,1)}
    def tyre_layers(g):
        Ls=G[g]["Ls"]
        k4=[k for k,l in enumerate(Ls) if G[g]["L"][l][4].any()]
        gaps=[i for i in range(1,len(k4)) if k4[i]>k4[i-1]+1]
        return k4[:gaps[0]] if gaps else k4,k4[gaps[0]:] if gaps else []
    def p4(g,sup=None,model=None):
        Ls=G[g]["Ls"]
        L=G[g]["L"]
        n=len(Ls)
        S=[(sup or {}).get(k,L[l]["sup"]) for k,l in enumerate(Ls)]
        M=[(model or {}).get(k,L[l]["model"]) for k,l in enumerate(Ls)]
        T=[L[l][4] for l in Ls]
        bed,far=tyre_layers(g)
        labs,parent=[],{}
        def find(a):
            while parent[a]!=a:
                parent[a]=parent[parent[a]]
                a=parent[a]
            return a
        for k in range(n):
            lab,q=ndimage.label(S[k],EIGHT)
            labs.append(lab)
            for i in range(1,q+1):
                parent[(k,i)]=(k,i)
            if k:
                both=(lab>0)&(labs[k-1]>0)
                if both.any():
                    ok=ndimage.distance_transform_edt(both)*PX>=.0225
                    for a_,b_ in set(zip(lab[ok].tolist(),labs[k-1][ok].tolist())):
                        ra,rb=find((k,a_)),find((k-1,b_))
                        if ra!=rb:
                            parent[ra]=rb
        comps={}
        for q in parent:
            comps.setdefault(find(q),[]).append(q)
        floating=[(Ls[min(c)[0]],len(c)) for c in comps.values() if min(c)[0]>0]
        under=sum(int((S[k]&T[k+dk]).sum()) for k in range(n) for dk in (1,2) if k+dk<n)
        lat=9.
        for k in range(n):
            if S[k].any() and T[k].any():
                lat=min(lat,float((ndimage.distance_transform_edt(~T[k])*PX)[S[k]].min()))
        rest=np.zeros(G[g]["grid"].shape,bool)
        rest_px=0
        rest_far=0
        for k in range(n):
            c=S[k]&((T[k-1] if k>=1 else False)|(T[k-2] if k>=2 else False))
            if c.any():
                rest|=c
                rest_px+=int(c.sum())
                if k-1 in far or k-2 in far:
                    rest_far+=int(c.sum())
        # P4e raw report: a support pixel with model deposits anywhere below it in its column
        # is blocked unless its support column runs unbroken down to a P4d resting pixel.
        # P4e1 bond (§8.2): blocked non-tyre pixels at dk = k - (highest model layer) = 1
        # (0 px), dk = 2 (EDT depth inside the model below <= 0.060, <= 0.10 mm2 per unit).
        below=np.zeros(G[g]["grid"].shape,bool)
        cont=np.zeros(G[g]["grid"].shape,bool)
        hi=np.full(G[g]["grid"].shape,-1)
        hi4=np.full(G[g]["grid"].shape,-1)
        ext=dk1=dk2=0
        dep2=0.
        loc2=[]
        for k in range(n):
            rk=S[k]&((T[k-1] if k>=1 else False)|(T[k-2] if k>=2 else False))
            cont=(cont&S[k])|rk
            b=S[k]&below&~cont
            ext+=int(b.sum())
            if b.any():
                b=b&(hi4!=hi)
                dk1+=int((b&(hi==k-1)).sum())
                b2=b&(hi==k-2)
                if b2.any():
                    dk2+=int(b2.sum())
                    dep2=max(dep2,float((ndimage.distance_transform_edt(below)*PX)[b2].max()))
                    I,J=np.nonzero(b2)
                    loc2.append((round(slice_plane(Ls[k]),2),round(int(b2.sum())*PX*PX,3),
                                 ac(g,[[G[g]["grid"].cx[I[0],J[0]],G[g]["grid"].cy[I[0],J[0]],slice_plane(Ls[k])]])[0].round(2).tolist()))
            hi[M[k]]=k
            hi4[T[k]]=k
            below|=M[k]
        top={}
        for k in range(n-2):
            for t in (1,3,4):
                top[t]=top.get(t,0)+int((S[k]&(L[Ls[k+1]][t]|L[Ls[k+2]][t])).sum())
        mass=sum(L[l]["e_sup"] for l in Ls)*FIL
        return dict(components=len(comps),floating=floating,under_tyre_px=under,lateral_mm=round(lat,3),
                    rest_mm2=round(rest_px*PX*PX,3),rest_far_px=rest_far,column_blocked_px=ext,
                    bond_dk1_px=dk1,bond_dk2_mm2=round(dk2*PX*PX,3),bond_dk2_depth=round(dep2,3),bond_dk2_at=loc2,
                    top_interface_mm2={t:round(v*PX*PX,2) for t,v in top.items()},support_g=round(mass,4))
    def p4_ok(g,r):
        m0,c0=RUN2_SUP[g]
        return dict(a=not r["floating"],b=r["under_tyre_px"]==0,c=r["lateral_mm"]>=.10,
                    d=r["rest_mm2"]<=.30 and r["rest_far_px"]==0,
                    e1=r["bond_dk1_px"]==0 and r["bond_dk2_mm2"]<=.10 and r["bond_dk2_depth"]<=.060,
                    mass=r["support_g"]<=m0+.010 and r["components"]==c0)
    # P4e2 peel path (§8.2): each support extrusion capsule (+- w/2 + PX/2) touching a
    # blocked pixel on layer k needs a bearing (every 15 deg) and a shift t <= 0.50
    # (0.015 steps) whose intermediate shifts all clear the model on layer k and whose
    # final position has no model on any layer below k.
    def capsule_px(grid,x,y,X,Y,w):
        r=w/2
        i0=max(0,int((min(x,X)-r-grid.x0)/PX)-1); i1=min(grid.shape[0],int((max(x,X)+r-grid.x0)/PX)+2)
        j0=max(0,int((min(y,Y)-r-grid.y0)/PX)-1); j1=min(grid.shape[1],int((max(y,Y)+r-grid.y0)/PX)+2)
        cx,cy=grid.cx[i0:i1,j0:j1],grid.cy[i0:i1,j0:j1]
        dx,dy=X-x,Y-y
        L2=dx*dx+dy*dy
        t=np.clip(((cx-x)*dx+(cy-y)*dy)/L2,0,1) if L2>0 else 0*cx
        I,J=np.nonzero(np.hypot(cx-x-t*dx,cy-y-t*dy)<=r+PX/2)
        return I+i0,J+j0
    def peel(g,model=None,only=None):
        Ls,L,grid=G[g]["Ls"],G[g]["L"],G[g]["grid"]
        n=len(Ls)
        S=[L[l]["sup"] for l in Ls]
        M=[(model or {}).get(k,L[l]["model"]) for k,l in enumerate(Ls)]
        T=[L[l][4] for l in Ls]
        below=np.zeros(grid.shape,bool)
        cont=np.zeros(grid.shape,bool)
        sh=np.array(grid.shape)-1
        beads,fails,worst=[],[],0.
        for k in range(n):
            rk=S[k]&((T[k-1] if k>=1 else False)|(T[k-2] if k>=2 else False))
            cont=(cont&S[k])|rk
            b=S[k]&below&~cont
            if b.any():
                for x,y,X,Y,w,tool,sp,e,ln in gseg[g][Ls[k]]:
                    if not sp or (only and (k,ln)!=only):
                        continue
                    I,J=capsule_px(grid,x,y,X,Y,w)
                    if not b[I,J].any():
                        continue
                    beads.append((k,ln,x,y,X,Y,w))
                    found=None
                    live=set(range(24))
                    for tt in np.arange(.015,.5001,.015):
                        for th in sorted(live):
                            di=int(round(tt*math.cos(math.radians(15*th))/PX))
                            dj=int(round(tt*math.sin(math.radians(15*th))/PX))
                            I2,J2=np.clip(I+di,0,sh[0]),np.clip(J+dj,0,sh[1])
                            if M[k][I2,J2].any():
                                live.discard(th)
                            elif not below[I2,J2].any():
                                found=(round(float(tt),3),15*th)
                                break
                        if found or not live:
                            break
                    if found:
                        worst=max(worst,found[0])
                    else:
                        zb=slice_plane(Ls[k])
                        fails.append((ln,round(zb,2),ac(g,[[(x+X)/2,(y+Y)/2,zb]])[0].round(2).tolist()))
            below|=M[k]
        return dict(beads=len(beads),released=len(beads)-len(fails),max_shift=round(worst,3),fails=fails,bead_list=beads)
    for g in GEAR:
        grid=G[g]["grid"]
        Ls=G[g]["Ls"]
        L=G[g]["L"]
        r=p4(g)
        pe=peel(g)
        r["peel"]={q:pe[q] for q in ("beads","released","max_shift","fails")}
        ok=p4_ok(g,r)
        ok["e2"]=pe["released"]==pe["beads"]
        p4_[g]=dict(r,gates=ok)
        if not all(ok.values()):
            raise ValueError(f"P4 {g}: {[k for k,v in ok.items() if not v]} fail: {r}")
        bed,far=tyre_layers(g)
        sk=[k for k,l in enumerate(Ls) if L[l]["sup"].any()]
        ctl={}
        # a: isolated support bead mid-air (grid corner, mid layer)
        km=len(Ls)//2
        x0,y0=grid.x0+.3,grid.y0+.3
        bead=grid.draw([[x0,y0,x0+1.,y0,.42]])
        ctl["a"]=p4(g,sup={km:L[Ls[km]]["sup"]|bead})
        # b: 1 mm2 patch under the far tyre (two layers below its first layer)
        kf=far[0] if far else bed[0]
        I,J=np.nonzero(L[Ls[kf]][4])
        c=np.array([grid.cx[I[len(I)//2],J[len(I)//2]],grid.cy[I[len(I)//2],J[len(I)//2]]])
        patch=(np.abs(grid.cx-c[0])<=.5)&(np.abs(grid.cy-c[1])<=.5)
        ctl["b"]=p4(g,sup={kf-2:L[Ls[kf-2]]["sup"]|(patch&L[Ls[kf]][4])})
        # c: a support bead 0.05 from a tyre (same layer)
        kt=bed[len(bed)//2]
        dT=ndimage.distance_transform_edt(~L[Ls[kt]][4])*PX
        I,J=np.nonzero((dT>.04)&(dT<.06))
        c=np.array([grid.cx[I[0],J[0]],grid.cy[I[0],J[0]]])
        ctl["c"]=p4(g,sup={kt:L[Ls[kt]]["sup"]|((dT>=.05)&(dT<=.47)&grid.disc(c,.5))})
        # d: 0.5 mm2 patch on the top of the bed-side tyre
        kb=bed[-1]
        inn=ndimage.distance_transform_edt(L[Ls[kb]][4])*PX
        I,J=np.nonzero(inn>=.45)
        c=np.array([grid.cx[I[0],J[0]],grid.cy[I[0],J[0]]])
        ctl["d"]=p4(g,sup={kb+2:L[Ls[kb+2]]["sup"]|grid.disc(c,math.sqrt(.5/math.pi))})
        # e: a 1 mm2 white bead two layers under a support column
        ks=next(k for k in sk if k>=3)
        I,J=np.nonzero(L[Ls[ks]]["sup"])
        c=np.array([grid.cx[I[len(I)//2],J[len(I)//2]],grid.cy[I[len(I)//2],J[len(I)//2]]])
        wb=(np.abs(grid.cx-c[0])<=.5)&(np.abs(grid.cy-c[1])<=.5)
        ctl["e3"]=p4(g,model={ks-2:L[Ls[ks-2]]["model"]|wb})
        ctl["e3dk1"]=p4(g,model={ks-1:L[Ls[ks-1]]["model"]|wb})
        # e1/e2/e3 on the longest grazing support bead: own-layer trap ring, dk4 ledge, dk2 footprint
        kb_,lb,x,y,X,Y,w=max(pe["bead_list"],key=lambda q:math.hypot(q[4]-q[2],q[5]-q[3]))
        I,J=capsule_px(grid,x,y,X,Y,w)
        cap=np.zeros(grid.shape,bool)
        cap[I,J]=True
        dist=ndimage.distance_transform_edt(~cap)*PX
        trap=peel(g,model={kb_:L[Ls[kb_]]["model"]|((dist>0)&(dist<=.20))},only=(kb_,lb))
        ledge=peel(g,model={kb_-4:L[Ls[kb_-4]]["model"]|(dist<=.65)},only=(kb_,lb))
        ctl["e3cap"]=p4(g,model={kb_-2:L[Ls[kb_-2]]["model"]|cap})
        fails={k:not p4_ok(g,ctl[k])[k] for k in "abcd"}
        fails["e3dk1"]=ctl["e3dk1"]["bond_dk1_px"]>0
        fails["e3"]=ctl["e3"]["bond_dk2_depth"]>.060
        fails["e3cap"]=ctl["e3cap"]["bond_dk2_depth"]>.060
        fails["e1trap"]=trap["beads"]==1 and trap["released"]==0
        fails["e2ledge"]=ledge["beads"]==1 and ledge["released"]==0
        p4_[g]["controls"]={k:{q:v[q] for q in ("floating","under_tyre_px","lateral_mm","rest_mm2","column_blocked_px","bond_dk1_px","bond_dk2_mm2","bond_dk2_depth")} for k,v in ctl.items()}
        p4_[g]["controls"]["e1trap"]={q:trap[q] for q in ("beads","released")}
        p4_[g]["controls"]["e2ledge"]={q:ledge[q] for q in ("beads","released")}
        if not all(fails.values()):
            raise ValueError(f"P4 {g}: controls pass: {[k for k,v in fails.items() if not v]}")
        ti=r["top_interface_mm2"]
        print(f"P4 {g}: a {r['components']} support component(s), 0 floating; b under-tyre 0 px; c lateral {r['lateral_mm']:.3f} (>= 0.10); "
              f"d resting on the bed-side tyre {r['rest_mm2']:.3f} mm2 (<= 0.30, far tyre 0 px); "
              f"e1 bond dk1 {r['bond_dk1_px']} px, dk2 {r['bond_dk2_mm2']:.3f} mm2 (<= 0.10) depth {r['bond_dk2_depth']:.3f} (<= 0.060) at {r['bond_dk2_at']}; "
              f"e2 peel released {pe['released']}/{pe['beads']} beads, max shift {pe['max_shift']:.3f} (<= 0.50), fails {pe['fails']}; "
              f"raw column-below report {r['column_blocked_px']} px; "
              f"support {r['support_g']:.3f} g (run2 {RUN2_SUP[g][0]:.3f} + 0.010); top interface white/alloy/tyre "
              f"{ti.get(1,0)}/{ti.get(3,0)}/{ti.get(4,0)} mm2")
        print(f"  P4 {g} controls fail: a mid-air bead floating {ctl['a']['floating'][:1]}; b far-tyre patch {ctl['b']['under_tyre_px']} px; "
              f"c bead 0.05 from a tyre {ctl['c']['lateral_mm']:.3f}; d tyre-top patch {ctl['d']['rest_mm2']:.3f} mm2; "
              f"e3 1 mm2 white dk2 under a column depth {ctl['e3']['bond_dk2_depth']:.3f} (> 0.060), same at dk1 {ctl['e3dk1']['bond_dk1_px']} px (> 0), "
              f"bead L{lb} z{slice_plane(Ls[kb_]):.2f} footprint at dk2 depth {ctl['e3cap']['bond_dk2_depth']:.3f}; "
              f"e1 trap ring 0.015-0.20 released {trap['released']}/{trap['beads']}; e2 ledge 0.65 at dk4 released {ledge['released']}/{ledge['beads']}")
    p4=p4_
    gear_detail["P2"],gear_detail["P4"]=p2,p4
    # P3: c19 hub-cone gate on the 9 bed-face hubs (supports included), plus the
    # alloy inlay at every hub.
    def hub_clearance(c,segs):
        s=np.array(segs,float).reshape(-1,5)
        if not len(s):
            return 9.
        a,d=s[:,:2],s[:,2:4]-s[:,:2]
        L2=(d*d).sum(1)
        t=np.clip(((c-a)*d).sum(1)/np.where(L2>0,L2,1),0,1)
        return float((np.linalg.norm(a+d*t[:,None]-c,axis=1)-s[:,4]/2).min())
    bed_hubs=[(h[0],to_bed(h[0],h[1:4])) for h in geo["hubs"] if h[5]=="bed"]
    if len(bed_hubs)!=9 or any(c[2]>.5 for _,c in bed_hubs):
        raise ValueError(f"expected 9 bed hubs on the bed, found {[(g,c.round(2).tolist()) for g,c in bed_hubs]}")
    cone_report=[]
    for g,c in bed_hubs:
        for l,floor in (((.2,.08),(.32,.04)) if g!="Gear_Nose" else ((.2,.04),)):
            v=hub_clearance(c[:2],[s[:5] for s in gseg[g].get(l,[])])
            cone_report.append((g,l,round(v,3)))
            if v<floor:
                raise ValueError(f"{g} hub cone filled on layer {l}: clearance {v:.3f} < {floor}")
    inlay=[]
    for h in geo["hubs"]:
        g=h[0]
        c=to_bed(g,h[1:4])
        n=sum(1 for l in G[g]["Ls"] if abs(slice_plane(l)-c[2])<.30 for s in gseg[g][l]
              if s[5]==3 and not s[6] and math.hypot((s[0]+s[2])/2-c[0],(s[1]+s[3])/2-c[1])<.9)
        inlay.append(n)
        if n<3:
            raise ValueError(f"{g}: hub inlay lost in G-code at {h}")
    g,c=next((g,c) for g,c in bed_hubs if g!="Gear_Nose")
    ctl=hub_clearance(c[:2],[s[:5] for s in gseg[g].get(.2,[])]+[(c[0]+.21,c[1]-1,c[0]+.21,c[1]+1,.42)])
    if ctl>=.08:
        raise ValueError("cone gate passes with a 0.42 support bead 0.21 from the hub centre")
    print(f"P3 hub cones: min clearance mains {min(v for g,l,v in cone_report if g!='Gear_Nose')} (>= .08/.04), nose "
          f"{min(v for g,l,v in cone_report if g=='Gear_Nose')} (>= .04); inlay segments min {min(inlay)}; 0.42 bead control {ctl:.3f}")
    gear_detail["P3"]=dict(cones=cone_report,inlay_segments=inlay,control=round(ctl,3))
    # P5: starboard (far) nose aft panel, its first two layers.
    # Retired when trial P5 failed and the panels were dropped (§7 item 1).
    if AFT:
        g="Gear_Nose"
        Ls=G[g]["Ls"]
        grid=G[g]["grid"]
        pan=[l for l in Ls if 1.42<=layer_y(g,l)<=1.87]
        lo2=pan[:2]
        def p5(edit=None):
            worst=[]
            for l in lo2:
                k=Ls.index(l)
                prev=Ls[k-1]
                pm=G[g]["L"][prev]["model"]
                if edit:
                    pm=edit(prev,pm)
                S=np.array([s[:4] for s in gseg[g][l] if not s[6]],float).reshape(-1,4)
                n=np.maximum(1,np.ceil(np.hypot(S[:,2]-S[:,0],S[:,3]-S[:,1])/.05)).astype(int)
                i=np.repeat(np.arange(len(S)),n+1)
                t=np.concatenate([np.arange(m+1)/m for m in n])[:,None]
                P=S[i,:2]+(S[i,2:]-S[i,:2])*t
                A=ac(g,np.c_[P,np.full(len(P),slice_plane(l))])
                P=P[(A[:,0]>=22.0)&(A[:,0]<=24.0)]
                I,J=np.nonzero(pm)
                if not len(I):
                    worst.append(9.)
                    continue
                d,_=cKDTree(np.c_[grid.cx[I,J],grid.cy[I,J]]).query(P)
                worst.append(float(d.max()) if len(d) else 9.)
            return worst
        w5=p5()
        rl=[]
        for n in SB:
            R=roots[n]
            miss=[l for l in Ls if .20<=layer_y(g,l)<=1.62 and not
                  (G[g]["L"][l]["model"]&grid.disc(to_bed(g,R["line"](layer_y(g,l)))[:2],.20)).any()]
            rl.append((n,len([l for l in Ls if .20<=layer_y(g,l)<=1.62]),miss))
        if len(lo2)<2 or max(w5)>.80 or any(m for _,_,m in rl):
            raise ValueError(f"P5 starboard nose panel: first-layer reach {w5}, roots {rl}")
        ctl5={}
        for name,names in (("R1",[n for n in SB if "R1" in n]),("R2",[n for n in SB if "R2" in n]),("both",SB)):
            ctl5[name]=[round(v,3) for v in p5(root_edit(g,names,ylo=.20,yhi=1.87))]
            if max(ctl5[name])<=.80:
                raise ValueError(f"P5 control {name} deleted passes: {ctl5[name]}")
        bz=[round(slice_plane(l),2) for l in lo2]
        print(f"P5 starboard nose panel layers {lo2} (planes {bz}): max reach {max(w5):.3f} (<= 0.80); roots deposited on "
              f"{[f'{n.split()[3]} {c}/{c}' for n,c,_ in rl]} layers; controls R1 {max(ctl5['R1'])}, R2 {max(ctl5['R2'])}, both {max(ctl5['both'])} fail")
        gear_detail["P5"]=dict(layers=lo2,reach=w5,roots=[(n,c) for n,c,_ in rl],controls=ctl5)
    else:
        print("P5 retired: nose aft panels and roots dropped (§7 item 1, trial P5 failed on run1 G-code); P0 nose control = axle severed")
        gear_detail["P5"]="retired (trial failed, §7 item 1)"
    # P6: colours (supports excluded). Expected bodies (C8): every STL body of the
    # unit (geo parts) and every hub (geo hubs, alloy r0.79 discs). Inside each
    # body's section (eroded by 0.25, or 0.4 of its inscribed radius if thinner) the deposits are nonempty (>= 0.05 mm2
    # summed) and >= 0.95 its slot's tool, except where a body of another slot
    # overlaps it (overlap witness: excluded mm2 and the tool deposited there);
    # tool-4 deposits stay within the tyres (dilated 0.25).
    p6={}
    ER=int(.25/PX)
    def hub_bodies(g,drop=None):
        out={}
        for n,h in enumerate(hh for hh in geo["hubs"] if hh[0]==g):
            c=to_bed(g,h[1:4])
            # hub body: face-0.30 .. face+0.20 along its side s; geo y is face-0.15*s
            def section(l,c=c,y=h[2],s=h[4]):
                if not -.15<=s*(layer_y(g,l)-y)<=.35:
                    return np.zeros(G[g]["grid"].shape,bool)
                return G[g]["grid"].disc(c[:2],.79-.25)
            out[f"hub {n+1} ({h[5]}, x {h[1]:.2f} y {h[2]:.2f})"]=(3,section,c,h[2])
        return out
    def p6_unit(g,drop_hub=None):
        grid=G[g]["grid"]
        stat={}
        bad4=0
        hubs=hub_bodies(g)
        for name,(slot,feat,T) in G[g]["tris"].items():
            stat[name]=[0,0,0,{}]
        for name in hubs:
            stat[name]=[0,0,0,{}]
        for k,l in enumerate(G[g]["Ls"]):
            rec=G[g]["L"][l]
            if k%2==0:
                tyre=solid(g,l,lambda n,s,f:s==4)
                bad4+=int((rec[4]&~ndimage.binary_dilation(tyre,iterations=ER)).sum())
                for name,(slot,feat,T) in G[g]["tris"].items():
                    body=solid(g,l,lambda n,s,f,name=name:n==name)
                    # erode by 0.25, or by 0.4 of the inscribed radius for thin bodies (taxi light 0.50)
                    dt=ndimage.distance_transform_edt(body)*PX
                    core=dt>min(ER*PX,.4*dt.max()) if body.any() else body
                    others=np.zeros_like(core)
                    for o in G[g]["tris"]:
                        if o!=name and G[g]["tris"][o][0]!=slot:
                            others|=solid(g,l,lambda n,s,f,o=o:n==o)
                    excl=core&~others
                    dep=excl&rec["model"]
                    st=stat[name]
                    st[0]+=int(dep.sum())
                    st[1]+=int((dep&rec[slot]).sum())
                    ov=core&others&rec["model"]
                    st[2]+=int(ov.sum())
                    for t in (1,3,4):
                        st[3][t]=st[3].get(t,0)+int((ov&rec[t]).sum())
            for name,(slot,section,c,y) in hubs.items():
                core=section(l)
                if not core.any():
                    continue
                model,own=rec["model"],rec[slot]
                if name==drop_hub:
                    gone=grid.disc(c[:2],.79+.10)
                    model,own=model&~gone,own&~gone
                dep=core&model
                stat[name][0]+=int(dep.sum())
                stat[name][1]+=int((dep&own).sum())
        res={}
        for name,(a,b,ov,ot) in stat.items():
            res[name]=dict(mm2=round(a*PX*PX,3),own=round(b/a,4) if a else 0.,overlap_mm2=round(ov*PX*PX,3),
                           overlap_tool={t:round(v*PX*PX,3) for t,v in ot.items() if v})
        ok=all(r["mm2"]>=.05 and r["own"]>=.95 for r in res.values()) and bad4<=50
        return res,bad4,ok
    for g in GEAR:
        res,bad4,ok=p6_unit(g)
        p6[g]=dict(bodies=res,tool4_outside_tyres_px=bad4)
        if not ok:
            raise ValueError(f"P6 {g}: colour bodies absent or not printed in their own tool: {p6[g]}")
        print(f"P6 {g}: {len(res)} expected bodies nonempty (min {min(r['mm2'] for r in res.values()):.2f} mm2 >= 0.05), own-tool "
              f"min {min(r['own'] for r in res.values())} (>= 0.95); tool-4 px outside the tyres {bad4}")
        for name,r in res.items():
            print(f"  P6 {name}: {r['mm2']:.2f} mm2, own {r['own']}, overlap witness {r['overlap_mm2']:.2f} mm2 by tool {r['overlap_tool']}")
    g="Gear_L_Wing"
    hn=next(iter(hub_bodies(g)))
    res,_,ok=p6_unit(g,hn)
    if ok:
        raise ValueError("P6 suppressed-hub control passes")
    print(f"P6 control: {g} {hn} suppressed -> {res[hn]['mm2']:.3f} mm2 (< 0.05): fail")
    # Control: one L_Wing tyre re-tooled to 3.
    g="Gear_L_Wing"
    name=next(n for n,(s,f,T) in G[g]["tris"].items() if s==4)
    a=b=0
    for l in G[g]["Ls"][::2]:
        rec=G[g]["L"][l]
        core=ndimage.binary_erosion(solid(g,l,lambda n,s,f:n==name),iterations=int(.25/PX))
        dep=core&rec["model"]
        a+=int(dep.sum())
        b+=int((dep&(rec[4]&~core)).sum())
    if a and b/a>=.95:
        raise ValueError("P6 re-tooled tyre control passes")
    print(f"P6 control: {name} re-tooled to 3 -> own-tool fraction {b/max(a,1):.3f} (< 0.95)")
    gear_detail["P6"]=p6
# P7: plate assignment and per-plate transitions.
def plate_gear(path):
    import zipfile
    z=zipfile.ZipFile(path)
    root_=ET.fromstring(z.read("Metadata/model_settings.config"))
    names={o.get("id"):o.find("metadata[@key='name']").get("value") for o in root_.findall("object")}
    per={}
    for p in root_.findall("plate"):
        k=int(p.find("metadata[@key='plater_id']").get("value"))
        per[k]=sorted(names[i.find("metadata[@key='object_id']").get("value")] for i in p.findall("model_instance"))
    return per
per=plate_gear(out/"Boeing747-P2S.3mf")
on1=[n for n in per.get(1,[]) if n.startswith("Gear_")]
trans={}
for p in sorted((out/"slice/Metadata").glob("plate_*.gcode")):
    T=re.findall(r"(?m)^\s*T([0-3])\s*$",p.read_text())
    trans[int(re.search(r"plate_(\d+)",p.name).group(1))]=sum(a!=b for a,b in zip(T,T[1:]))
caps={1:281,2:141,3:0}
NG=0 if ROUTE4 else 5     # C27 D-3 route (4): the gear units leave plate 1 (gear plate = published proof plate)
if len(on1)!=NG or any(n.startswith("Gear_") for k,v in per.items() if k!=1 for n in v) or any(trans[k]>caps[k] for k in trans):
    raise ValueError(f"P7 plates: gear on P1 {on1}, transitions {trans}")
# Control: plate 1 without gear (the c20 3MF via --p7-baseline, else the
# same plate map with the gear removed) must fail. Route (4): the run13 (2b) kit 3MF with 5 gear units on plate 1 must fail.
ctl_per={k:[n for n in v if not n.startswith("Gear_")] for k,v in per.items()}
if "--p7-baseline" in sys.argv[2:]:
    ctl_per=plate_gear(Path(sys.argv[sys.argv.index("--p7-baseline")+1]))
elif ROUTE4:
    ctl_per=plate_gear(out/"proof"/"Boeing747-C28-P4-gear.3mf")   # C28: the P4 project (5 gear units on its plate 1)
c20n=len([n for n in ctl_per.get(1,[]) if n.startswith("Gear_")])
if c20n==NG:
    raise ValueError("P7 control passes")
print(f"P7 plate 1 holds {len(on1)} Gear_ units {on1}; transitions {trans} within {caps}; control "
      f"{'baseline 3MF' if '--p7-baseline' in sys.argv[2:] else 'P4 project 3MF' if ROUTE4 else 'gear removed'}: {c20n} gear -> fails")
gear_detail["P7"]=dict(plate1_gear=on1,transitions=trans,c20_control_gear=c20n)
detail["gear_gcode"]=gear_detail
# ---- c19 G-code gates on the fuselage halves (aircraft frame) and first layers ----
def plane_of(z):
    return round(z-(.10 if z<.25 else .06),2)
def tail_samples(rows,step=.02):
    # Centreline samples (x, z, width, tool, outer-wall) of aircraft-frame segments.
    out_=[]
    for z_,tool,feat,x0,y0,z0,x1,y1,z1,w in rows:
        n=max(1,math.ceil(math.hypot(x1-x0,z1-z0)/step))
        t=np.arange(n+1)/n
        out_.append(np.column_stack([x0+(x1-x0)*t,z0+(z1-z0)*t,np.full(n+1,w),np.full(n+1,tool),
                                     np.full(n+1,feat=="Outer wall")]))
    return np.vstack(out_) if out_ else np.zeros((0,5))
TS={}
for g,rows in tail_segs.items():
    by={}
    for r in rows:
        by.setdefault(plane_of(r[0]),[]).append(r)
    TS[g]={p:tail_samples(v) for p,v in by.items()}
def bore_void(s,x0,zc=None):
    # Width-aware z-coverage on the line x=x0: any bead covering zc closes the
    # void; otherwise the gap between the wall beads (porcelain or the dark
    # nozzle) below and above zc.
    zc=APU_Z if zc is None else zc
    s=s[(np.abs(s[:,0]-x0)<s[:,2]/2)&(np.abs(s[:,1]-zc)<2)]
    h=np.sqrt(np.maximum(0,(s[:,2]/2)**2-(s[:,0]-x0)**2))
    lo,hi=s[:,1]-h,s[:,1]+h
    if ((lo<=zc)&(hi>=zc)).any():
        return 0.
    one=np.isin(s[:,3],(1,4))
    below,above=hi[one&(hi<zc)],lo[one&(lo>zc)]
    return float(above.min()-below.max()) if len(below) and len(above) else None
T2X={.10:np.arange(193.4,193.91,.1),.26:np.arange(193.4,194.11,.1)}
T2REACH={.10:193.70,.26:193.95}
def rim_reach(s):
    r=s[np.isin(s[:,3],(1,4))&(np.abs(s[:,1]-APU_Z)<=1.2)]
    return {side:(round(float(r[m,0].max()),3) if m.any() else None)
            for side,m in (("above",r[:,1]>=APU_Z+.3),("below",r[:,1]<=APU_Z-.3))}
def bore_floor(s):
    # Floor face beads only: centre within 0.30 of the bore axis, face x 193.10-193.40;
    # every one must be dark (slot 4).
    e=s[:,0]+s[:,2]/2
    f=s[(np.abs(s[:,1]-APU_Z)<=.30)&(e>=193.10)&(e<=193.40)]
    if not len(f):
        return None
    return int(4 if (f[:,3]==4).all() else f[f[:,3]!=4,3].min()),round(float((f[:,0]+f[:,2]/2).max()),3)
def t2(ts):
    # 28 witnesses (plane 0.10 x 193.4-193.9, plane 0.26 x 193.4-194.1, both
    # halves), rim reach above/below the bore and the slot-4 floor. None fails.
    void={g:{p:{round(float(x),1):bore_void(ts[g][p],x) for x in T2X[p]} for p in T2X} for g in ts}
    reach={g:{p:rim_reach(ts[g][p]) for p in T2X} for g in ts}
    floor={g:{p:bore_floor(ts[g][p]) for p in T2X} for g in ts}
    ok=(all(v is not None and v>=.45 for g in void for p in void[g] for v in void[g][p].values()) and
        all(v is not None and v>=T2REACH[p] for g in reach for p in reach[g] for v in reach[g][p].values()) and
        all(f is not None and f[0]==4 and 193.10<=f[1]<=193.40 for g in floor for f in floor[g].values()))
    return ok,void,reach,floor
def edit_ts(fn):
    return {g:{p:fn(g,p,s) for p,s in ts_.items()} for g,ts_ in TS.items()}
t2_ok,t2_void,t2_reach,t2_floor=t2(TS)
if not t2_ok:
    raise ValueError(f"T2-gcode: APU bore void {t2_void}, rim reach {t2_reach}, floor {t2_floor}")
def fill_line(slot):
    return edit_ts(lambda g,p,s:np.vstack([s,np.column_stack([np.linspace(193.2,194.2,51),np.full(51,APU_Z),
                                                              np.full(51,.42),np.full(51,slot),np.zeros(51)])]) if p in T2X else s)
ctl={"strip":edit_ts(lambda g,p,s:s[~(np.isin(s[:,3],(1,4))&(s[:,0]>193.54)&(np.abs(s[:,1]-APU_Z)<=1.2))] if p in T2X else s),
     "fill":fill_line(1),"foreign fill":fill_line(4),
     "no plug":edit_ts(lambda g,p,s:s[~((s[:,3]==4)&(s[:,0]>=192.25)&(s[:,0]<=193.30)&(np.abs(s[:,1]-APU_Z)<=.5))])}
ctl={k:t2(v) for k,v in ctl.items()}
if any(c[0] for c in ctl.values()):
    raise ValueError(f"T2-gcode controls pass: {[k for k,c in ctl.items() if c[0]]}")
st=ctl["strip"]
short={p:round(max(T2REACH[p]-(v or 0) for g in st[2] for v in st[2][g][p].values()),3) for p in T2X}
none_x=sorted({x for g in st[1] for p in st[1][g] for x,v in st[1][g][p].items() if v is None})
assert short[.10]>=.16 and short[.26]>=.41 and none_x and min(none_x)<=193.9, (short,none_x)
for k in ("fill","foreign fill"):
    assert all(v==0 for g in ctl[k][1] for p in ctl[k][1][g] for v in ctl[k][1][g][p].values()), k
assert all(f is None for g in ctl["no plug"][3] for f in ctl["no plug"][3][g].values())
p38={g:{round(x,1):bore_void(TS[g][.38],x) for x in (193.5,193.8,194.1)} for g in TS if .38 in TS[g]}
print(f"T2-gcode: 28 bore voids (>=0.45) min {min(v for g in t2_void for p in t2_void[g] for v in t2_void[g][p].values()):.3f} "
      f"{ {g:{p:{x:round(v,3) for x,v in d.items()} for p,d in t2_void[g].items()} for g in t2_void} }")
print(f"T2-gcode: rim reach (0.10 >=193.70, 0.26 >=193.95) {t2_reach}; floor (slot 4, 193.10-193.40) {t2_floor}; "
      f"plane 0.38 report {p38}")
print(f"T2-gcode controls: strip reach short by {short} with None at x {none_x}; fill void 0, floor "
      f"{ctl['fill'][3]['Fuselage_L']}; foreign fill void 0; no plug (plug beads deleted) floor {ctl['no plug'][3]['Fuselage_L']}")
# T2(d): the dark nozzle annulus (mesh section of "APU nozzle" in each plane
# |y| <= 0.95, 0.02 raster) is >= 90 % slot-4 beads and <= 5 % slot-1 beads.
def mesh_section(tris,y0,x0,z0,shape,px=.02):
    t=tris[(tris[:,:,1].min(1)<y0)&(tris[:,:,1].max(1)>y0)].astype(float)
    segs=[]
    for tr in t:
        pts=[]
        for a,b in ((0,1),(1,2),(2,0)):
            if (tr[a,1]-y0)*(tr[b,1]-y0)<0:
                u=(y0-tr[a,1])/(tr[b,1]-tr[a,1])
                pts.append(tr[a,[0,2]]+(tr[b,[0,2]]-tr[a,[0,2]])*u)
        if len(pts)==2:
            segs.append((*pts[0],*pts[1]))
    S=np.array(segs).reshape(-1,4)
    gx,gz=np.meshgrid(x0+(np.arange(shape[0])+.5)*px,z0+(np.arange(shape[1])+.5)*px,indexing="ij")
    hit=np.zeros(shape,bool)
    for ax,az,bx,bz in S:
        if az!=bz:
            m=((az>gz)!=(bz>gz))&(gx<ax+(gz-az)*(bx-ax)/(bz-az))
            hit^=m
    return hit,gx,gz
NOZ={}
for g in TS:
    part=[q for q in geo["parts"][g] if q.get("feature")=="APU nozzle"]
    if len(part)!=1:
        raise ValueError(f"{g}: {len(part)} APU nozzle bodies")
    tris=np.fromfile(out/"stl"/part[0]["stl"],dtype,offset=84)["v"]
    sg=-1 if g.endswith("L") else 1
    NOZ[g]={p:mesh_section(tris,sg*p,193.0,17.3,(140,250)) for p in TS[g] if p<=.95}
def t2d(ts,efc=.15):
    # First layer: the slicer insets the outline by the 0.15 elephant's-foot
    # compensation, so plane 0.10 is scored on the section eroded by 0.15.
    cov={}
    for g in NOZ:
        for p,(m,gx,gz) in NOZ[g].items():
            if p==.10 and efc:
                m=ndimage.distance_transform_edt(m)*.02>efc
            s=ts[g][p]
            P=np.c_[gx[m],gz[m]]
            c={}
            for k in (1,4):
                b=s[s[:,3]==k]
                if not len(b) or not len(P):
                    c[k]=0.
                    continue
                d,i=cKDTree(b[:,:2]).query(P)
                c[k]=float((d<=b[i,2]/2+.01).mean())
            cov[(g,p)]=(int(m.sum()),round(c[4],3),round(c[1],3))
    return all(n>0 and a>=.90 and b<=.05 for n,a,b in cov.values()),cov
t2d_ok,t2d_cov=t2d(TS)
if not t2d_ok:
    raise ValueError(f"T2(d)-gcode: nozzle annulus coverage (pixels, slot 4, slot 1) {t2d_cov}")
nozzle_beads=lambda s:(s[:,3]==4)&(s[:,0]>=193.25)&(np.abs(s[:,1]-APU_Z)<=1.30+s[:,2]/2)
c_rel=edit_ts(lambda g,p,s:np.where(nozzle_beads(s)[:,None]&(np.arange(5)==3),1,s))
c_noz=edit_ts(lambda g,p,s:s[~nozzle_beads(s)])
t2d_rel,t2d_del,t2_del=t2d(c_rel),t2d(c_noz),t2(c_noz)
t2d_raw={k:v for k,v in t2d(TS,0)[1].items() if k[1]==.10}
if t2d_rel[0] or t2d_del[0] or t2_del[0]:
    raise ValueError(f"T2(d) controls pass: relabel {t2d_rel[0]}, delete {t2d_del[0]}, delete reach {t2_del[0]}")
print(f"T2(d)-gcode: nozzle annulus slot-4 coverage min {min(v[1] for v in t2d_cov.values()):.3f} (>=0.90), slot-1 max "
      f"{max(v[2] for v in t2d_cov.values()):.3f} (<=0.05) on {len(t2d_cov)} plane sections {t2d_cov} (plane 0.10 section eroded by the 0.15 elephant's-foot inset; uneroded {t2d_raw}); controls: nozzle beads "
      f"relabelled slot 1 -> slot-4 min {min(v[1] for v in t2d_rel[1].values()):.3f} slot-1 max {max(v[2] for v in t2d_rel[1].values()):.3f}; "
      f"nozzle beads deleted -> slot-4 min {min(v[1] for v in t2d_del[1].values()):.3f}, reach {t2_del[2]}")
# T4(b)/(c): band tail ends. Fin stripes (z >= 37) are outside the cone region (z < 30).
BAND_END={2:190.8,4:192.45}
def t4(ts):
    pres={g:{k:bool(any(((s[:,3]==k)&(s[:,4]==1)&(s[:,0]>=e-.5)&(s[:,0]<=e)).any() for p,s in ts[g].items() if p>=.62))
             for k,e in BAND_END.items()} for g in ts}
    aft=[]
    for g in ts:
        for p,s in ts[g].items():
            c=s[s[:,1]<30]
            plug=(c[:,0]>=192.25)&(c[:,0]<=193.30)&(p<=.5)&(np.abs(c[:,1]-APU_Z)<=.5)
            # the dark APU nozzle footprint (P7) only
            plug|=(c[:,0]>=193.20)&(np.abs(c[:,1]-APU_Z)<=1.30+c[:,2]/2)
            bad=((c[:,3]==2)&(c[:,0]>191.1))|((c[:,3]==4)&(c[:,0]>192.7)&~plug)
            if bad.any():
                aft.append((g,p,round(float(c[bad,0].max()),3),int(c[bad,3].max())))
    return all(v for g in pres for v in pres[g].values()) and not aft,pres,aft
t4_ok,t4_pres,t4_aft=t4(TS)
if not t4_ok:
    raise ValueError(f"T4 G-code: band ends presence {t4_pres}, aft paths {t4_aft[:10]}")
c_del=t4(edit_ts(lambda g,p,s:s[~(np.isin(s[:,3],(2,4))&(s[:,0]>189))]))
c_inj=t4(edit_ts(lambda g,p,s:np.vstack([s,[[193.0,18.3,.42,2,1]]]) if p==1.46 else s))
dark=np.column_stack([np.linspace(192.6,193.1,26),np.full(26,18.3),np.full(26,.42),np.full(26,4),np.zeros(26)])
c_dark=t4(edit_ts(lambda g,p,s:np.vstack([s,dark]) if p==.26 else s))
if c_del[0] or c_inj[0] or c_dark[0]:
    raise ValueError(f"T4 G-code controls pass: deleted {c_del[0]}, injected {c_inj[0]}, dark {c_dark[0]}")
print(f"T4(b/c)-gcode: outer-wall ends {t4_pres}, aft paths {len(t4_aft)}; controls deleted ends {c_del[1]}, "
      f"injected slot-2 at x 193.0 {c_inj[2][:2]}, injected dark x 192.6-193.1 z 18.3 {c_dark[2][:2]}")
# D1-gcode: stab upper outer wall recess in the elevator split slot.
# C27 R7/A2.11 datum re-registration: the split moved from 188.35-191.20 (forward of the 0.70-chord hinge groove) to the hinge
# line 191.25-193.20 (y 16.5). The 16.10/16.94 reference planes must stay clear of the hinge groove (x 191.06 / 191.46, half-width
# 0.30 + bead): stations 192.00/192.30/192.60, all >=0.54 aft of the hinge and >=0.60 from the split end (c26 kept 0.60).
# Threshold 0.15, planes and control unchanged. Fraction-mapped stations 191.83 read 0.11 because the hinge flank lowers the 16.94 reference.
D1X=(192.00,192.30,192.60)
def stab_top(s,x0):
    s=s[(s[:,4]==1)&(np.abs(s[:,0]-x0)<.03)]
    return float(s[:,1].max()) if len(s) else None
def d1(top):
    rec={}
    for g in top:
        for x0 in D1X:
            a,b=top[g][(16.10,x0)],top[g][(16.94,x0)]
            for p in (16.34,16.46,16.58,16.70):
                rec[(g,p,x0)]=round(a+(p-16.10)/.84*(b-a)-top[g][(p,x0)],3)
    gate=[v for (g,p,x0),v in rec.items() if p in (16.46,16.58)]
    return min(gate)>=.15,rec
D1P=(16.10,16.34,16.46,16.58,16.70,16.94)
top={g:{(p,x0):stab_top(TS[g][p],x0) for p in D1P for x0 in D1X} for g in TS}
if any(v is None for t in top.values() for v in t.values()):
    raise ValueError(f"D1-gcode: stab outer wall missing: {top}")
d1_ok,d1_rec=d1(top)
if not d1_ok:
    raise ValueError(f"D1-gcode: elevator split recess < 0.15: {d1_rec}")
ref={g:{k:(v if k[0] not in (16.46,16.58) else top[g][(16.10,k[1])]+(k[0]-16.10)/.84*(top[g][(16.94,k[1])]-top[g][(16.10,k[1])]))
        for k,v in t.items()} for g,t in top.items()}
d1_ctl=d1(ref)
if d1_ctl[0]:
    raise ValueError(f"D1-gcode control passes: {d1_ctl}")
print(f"D1-gcode: split recess min {min(v for (g,p,x),v in d1_rec.items() if p in (16.46,16.58)):.3f} "
      f"on planes 16.46/16.58 at x {D1X} (>=0.15) "
      f"{[v for (g,p,x),v in d1_rec.items() if p in (16.46,16.58)]}; report 16.34/16.70 "
      f"{[v for (g,p,x),v in d1_rec.items() if p in (16.34,16.70)]}; control at reference "
      f"{[d1_ctl[1][k] for k in d1_ctl[1] if k[1] in (16.46,16.58)]}")
# W1-gcode: first-layer area and ratio per object.
def first_layer(area):
    res={}
    for g in {k[0] for k in area}:
        zs_=sorted(z for (h,z) in area if h==g)
        a0=area[(g,zs_[0])] if zs_[0]<.25 else 0.
        res[g]=dict(first_mm2=round(a0,1),max_mm2=round(max(area[(g,z)] for z in zs_),1),
                    ratio=round(a0/max(area[(g,z)] for z in zs_),3))
    return res
def w1(res):
    return all(g in res and res[g]["first_mm2"]>=700 for g in ("Wing_L","Wing_R")) and all(r["ratio"]>=.40 for r in res.values())
w1_res=first_layer(first_area)
if not w1(w1_res):
    raise ValueError(f"W1-gcode: wing first layer: {w1_res}")
w1_ctl=first_layer({k:v for k,v in first_area.items() if not (k[0] in ("Wing_L","Wing_R") and k[1]<.92)})
if w1(w1_ctl):
    raise ValueError(f"W1-gcode control passes: {w1_ctl}")
print(f"W1-gcode: wings first layer {[w1_res[g]['first_mm2'] for g in ('Wing_L','Wing_R')]} mm2 (>=700), min ratio "
      f"{min(r['ratio'] for r in w1_res.values())} ({min(w1_res,key=lambda g:w1_res[g]['ratio'])}) (>=0.40); "
      f"control wing layers < Z 0.92 deleted {[w1_ctl[g]['first_mm2'] for g in ('Wing_L','Wing_R')]}")
float_report=None
if FLOAT:
    area={}
    for g,feature,tool,z,w,x,y,X,Y,e in paths(FLOAT):
        if g and z<=1.5 and feature and not feature.startswith(("Support","Custom","Prime tower","Brim","Skirt")):
            area[(g,round(z,2))]=area.get((g,round(z,2)),0)+math.hypot(X-x,Y-y)*w
    float_report=first_layer(area)
    if w1(float_report):
        raise ValueError(f"W1 float baseline {FLOAT} passes: {float_report}")
    print(f"W1 float baseline {FLOAT}: wings {[float_report[g]['first_mm2'] for g in ('Wing_L','Wing_R')]} mm2, ratios "
          f"{[float_report[g]['ratio'] for g in ('Wing_L','Wing_R')]}: fails as required")
detail["tail_gcode"]=dict(T2=dict(void_mm={g:{str(p):v for p,v in d.items()} for g,d in t2_void.items()},
                                  rim_reach={g:{str(p):v for p,v in d.items()} for g,d in t2_reach.items()},
                                  floor={g:{str(p):v for p,v in d.items()} for g,d in t2_floor.items()},plane_038_report=p38),
                          T4=dict(ends=t4_pres,aft=t4_aft),D1={f"{g} {p} {x}":v for (g,p,x),v in d1_rec.items()})
detail["first_layer"]=dict(objects=w1_res,float_baseline=float_report)
# ---- c20 G-code gates: integral fans (FN), canoe tabs (CT), filament-pin
# holes (PN), engraved gear doors (GD) and passenger-door windows (DW) ----
def seg_pts(S,step=.02):
    # Centreline samples (x, y, w, tool) of bed segments (z, tool, x, y, X, Y, w).
    S=np.array(S,float).reshape(-1,7)
    n=np.maximum(1,np.ceil(np.hypot(S[:,4]-S[:,2],S[:,5]-S[:,3])/step)).astype(int)
    i=np.repeat(np.arange(len(S)),n+1)
    t=(np.arange((n+1).sum())-np.repeat(np.cumsum(n+1)-(n+1),n+1))/np.repeat(n,n+1)
    return np.c_[S[i,2]+(S[i,4]-S[i,2])*t,S[i,3]+(S[i,5]-S[i,3])*t,S[i,6],S[i,1]]
def covered_by(P,Q):
    # Grid/sample points P (k,2) inside any bead of samples Q (x, y, w, ...).
    if not len(Q) or not len(P):
        return np.zeros(len(P),bool)
    d,i=cKDTree(Q[:,:2]).query(P)
    return d<=Q[i,2]/2+.01
def by_plane(rows):
    out_={}
    for r in rows:
        out_.setdefault(plane_of(r[0]),[]).append(r)
    return out_
# FN: spinner column, fan-face bridge and open intake on all four engines.
RIBBED=geo.get("fan_ribs",[])
FACE_OF=lambda g:3.14 if g in RIBBED else 2.90
def fn(eng):
    rec={}
    for g,(lip,ey,ez) in geo["engines"].items():
        a=to_bed(g,[lip,ey,ez])
        FACE=FACE_OF(g)
        planes=by_plane(eng[g])
        col,prev,foot,face,bad_ends,intake,loops_out=[],None,0.,None,[],[],[]
        g0=np.arange(-1.2,1.2001,.02)
        GX,GY=np.meshgrid(g0,g0,indexing="ij")
        G=np.c_[GX.ravel(),GY.ravel()]
        for p in sorted(planes):
            t=round(p-a[2],2)
            S=np.array(planes[p],float)
            Q=seg_pts(S)
            Q[:,:2]-=a[:2]
            r=np.hypot(Q[:,0],Q[:,1])
            if .10-.005<=t<=2.78+.005:
                sp=Q[(Q[:,3]==3)&(r<=1.1)]
                img=covered_by(G,sp)&(np.hypot(G[:,0],G[:,1])<=1.1)
                near_=bool(len(sp)) and float((np.hypot(sp[:,0],sp[:,1])-sp[:,2]/2).min())<=.45
                over=prev is None or bool((img&prev).any())
                col.append((t,near_,over))
                prev=img
                if abs(t-.10)<.005:
                    m=(S[:,1]==3)&(np.hypot(S[:,2]-a[0],S[:,3]-a[1])<=1.1)&(np.hypot(S[:,4]-a[0],S[:,5]-a[1])<=1.1)
                    foot=float((np.hypot(S[m,4]-S[m,2],S[m,5]-S[m,3])*S[m,6]).sum())
            if .8-.005<=t<=2.8+.005:
                hit=(r+Q[:,2]/2>1.1)&(r-Q[:,2]/2<2.55)
                if hit.any():
                    intake.append((t,int(hit.sum())))
            if abs(t-FACE)<.005:
                ann=np.arange(-2.6,2.6001,.02)
                AX,AY=np.meshgrid(ann,ann,indexing="ij")
                A=np.c_[AX.ravel(),AY.ravel()]
                A=A[(np.hypot(A[:,0],A[:,1])>=1.0)&(np.hypot(A[:,0],A[:,1])<=2.6)]
                face=float(covered_by(A,Q[Q[:,3]==4]).mean())
                # The slicer lays the face as concentric wall loops (short arcs at
                # constant r) plus a bridge across the middle. Loops are anchored if
                # they chain, bead-overlapping, out to the wall (r >= 2.55); a bridge
                # end is anchored at r <= 1.05, r >= 2.55 or on an anchored loop.
                segs=[]
                for z_,tool,x0,y0,x1,y1,w in S[S[:,1]==4]:
                    r0,r1=math.hypot(x0-a[0],y0-a[1]),math.hypot(x1-a[0],y1-a[1])
                    rm=math.hypot((x0+x1)/2-a[0],(y0+y1)/2-a[1])
                    if max(r0,r1,rm)<1.0 or min(r0,r1,rm)>2.6:
                        continue
                    segs.append((r0,r1,rm,math.hypot(x1-x0,y1-y0),w))
                arcs=[q for q in segs if abs(q[0]-q[1])<=.05 and abs(q[2]-q[0])<=.05 and q[3]<=1.0]
                loops={}
                for q in arcs:
                    loops.setdefault(round(q[2]*20)/20,[]).append(q[4])
                anchored,edge=[],2.55
                for R in sorted(loops,reverse=True):
                    w=max(loops[R])
                    if R+w/2>=edge-.01:
                        anchored.append((R,w))
                        edge=R-w/2
                    else:
                        break
                def held(q,w):
                    return q<=1.05 or q>=2.55 or any(abs(q-R)<=(W+w)/2 for R,W in anchored)
                for q in segs:
                    if any(q is x for x in arcs):
                        if not any(abs(q[2]-R)<=.05 for R,_ in anchored):
                            bad_ends.append((round(q[0],2),round(q[1],2),round(q[3],2),"loop"))
                    elif q[3]>5.0 or not (held(q[0],q[4]) and held(q[1],q[4])):
                        bad_ends.append((round(q[0],2),round(q[1],2),round(q[3],2)))
                loops_out=[round(R,2) for R,_ in anchored]
        planes_ok=len(col)>=22 and all(n_ and o for _,n_,o in col)
        rec[g]=dict(column_planes=len(col),column_ok=planes_ok,foot_mm2=round(foot,3),face=None if face is None else round(face,3),
                    loops=loops_out,
                    bad_ends=bad_ends[:6],n_bad_ends=len(bad_ends),intake_hits=intake[:6])
    ok=all(r["column_ok"] and r["foot_mm2"]>=.55 and r["face"] is not None and r["face"]>=.90 and not r["n_bad_ends"]
           and not r["intake_hits"] for r in rec.values())
    return ok,rec
ENG={g:v for g,v in raw_segs.items() if g.startswith("Engine_")}
fn_ok,fn_rec=fn(ENG)
if not fn_ok:
    raise ValueError(f"FN-gcode: {fn_rec}")
def eng_edit(fun):
    out_={}
    for g,rows in ENG.items():
        lip,ey,ez=geo["engines"][g]
        a=to_bed(g,[lip,ey,ez])
        out_[g]=fun(g,a,rows)
    return out_
c_spin=fn(eng_edit(lambda g,a,rows:[r for r in rows if not (r[1]==3 and round(plane_of(r[0])-a[2],2) in (.10,.26,.38)
                                                                and math.hypot(r[2]-a[0],r[3]-a[1])<=1.1)]))
c_free=fn(eng_edit(lambda g,a,rows:rows+[(a[2]+FACE_OF(g)+.06,4,a[0]+1.8-5.5,a[1],a[0]+1.8,a[1],.42)]))
c_ring=fn(eng_edit(lambda g,a,rows:rows+[(a[2]+1.5+.06,1,a[0]+1.8*math.cos(k*math.tau/36),a[1]+1.8*math.sin(k*math.tau/36),
                                           a[0]+1.8*math.cos((k+1)*math.tau/36),a[1]+1.8*math.sin((k+1)*math.tau/36),.42)
                                          for k in range(36)]))
def drop_loop(g,a,rows):
    R=fn_rec[g]["loops"][1]
    return [r for r in rows if not (r[1]==4 and abs(plane_of(r[0])-a[2]-FACE_OF(g))<.005 and
                                    all(abs(math.hypot(u-a[0],v-a[1])-R)<=.05 for u,v in ((r[2],r[3]),(r[4],r[5]))))]
c_loop=fn(eng_edit(drop_loop))
if c_spin[0] or c_free[0] or c_ring[0] or c_loop[0]:
    raise ValueError(f"FN controls pass: spinner {c_spin[0]}, free end {c_free[0]}, ring {c_ring[0]}, loop {c_loop[0]}")
assert all(not r["column_ok"] or r["foot_mm2"]==0 for r in c_spin[1].values())
assert all(r["n_bad_ends"] for r in c_free[1].values()) and all(r["intake_hits"] for r in c_ring[1].values())
print(f"FN-gcode: spinner column {[(g[7:],r['column_planes'],r['column_ok']) for g,r in fn_rec.items()]}, foot (>=0.55 mm2) "
      f"{[r['foot_mm2'] for r in fn_rec.values()]}; face plane {[FACE_OF(g) for g in fn_rec]} slot-4 annulus r1.0-2.6 (>=0.90) "
      f"{[r['face'] for r in fn_rec.values()]}, anchored wall loops r {[r['loops'] for r in fn_rec.values()]}, bad bridge ends {[r['n_bad_ends'] for r in fn_rec.values()]}; open intake hits "
      f"{[len(r['intake_hits']) for r in fn_rec.values()]}; controls: spinner layers 0.10/0.26/0.38 deleted foot "
      f"{[r['foot_mm2'] for r in c_spin[1].values()]} column {[r['column_ok'] for r in c_spin[1].values()]}, "
      f"5.5 mm free-end segment bad ends {[r['n_bad_ends'] for r in c_free[1].values()]}, r1.8 ring at lip+1.5 intake hits "
      f"{[len(r['intake_hits']) for r in c_ring[1].values()]}, second wall loop deleted bad ends {[r['n_bad_ends'] for r in c_loop[1].values()]}")
# Trial A ribs: 12 slot-4 clusters on rib planes 2.90/3.02, each spanning r 1.1-2.55 (anchored both ends).
def rb(eng):
    rec={}
    for g in RIBBED:
        lip,ey,ez=geo["engines"][g]
        a=to_bed(g,[lip,ey,ez])
        planes=by_plane(eng[g])
        for t in (2.90,3.02):
            Q=seg_pts(sum((v for p,v in planes.items() if abs(p-a[2]-t)<.005),[]))
            Q=Q[Q[:,3]==4] if len(Q) else Q
            n=0
            for i in range(12):
                cov=[]
                for r in np.arange(1.1,2.5501,.05):
                    A=math.radians(i*30+6*(r-1.05)/1.35)
                    P=[to_bed(g,[lip+t,ey+r*math.cos(A)-d*math.sin(A),ez+r*math.sin(A)+d*math.cos(A)])[:2]
                       for d in np.linspace(-.25,.25,11)]
                    cov.append(bool(covered_by(np.array(P),Q).any()))
                n+=all(cov)
            rec[(g,t)]=n
    return all(v==12 for v in rec.values()) and len(rec)==2*len(RIBBED),rec
if RIBBED:
    rb_ok,rb_rec=rb(ENG)
    rb_del=rb(eng_edit(lambda g,a,rows:[r for r in rows if not (r[1]==4 and round(plane_of(r[0])-a[2],2) in (2.90,3.02))]))
    if not rb_ok or rb_del[0]:
        raise ValueError(f"RB-gcode: ribs {rb_rec}, control {rb_del[1]}")
    print(f"RB-gcode: anchored rib clusters (12 per plane) {rb_rec}; control ribs deleted {rb_del[1]}")
    def rib_lines(g,lay,lip,ey,ez,t):
        out_=[]
        for i in range(12):
            P=[]
            for r in np.linspace(.8,2.85,206):
                A=math.radians(i*30+6*(r-1.05)/1.35)
                P.append(to_bed(g,[lip+t,ey+r*math.cos(A),ez+r*math.sin(A)],lay)[:2])
            out_.append(np.array(P))
        return out_
    def rib_samples(S,lines,a,step=.005):
        # Slot-4 samples (x, y, w) of a plane split by nearest prescribed rib centreline (<= 0.4).
        Q=seg_pts([r for r in S if r[1]==4],step) if any(r[1]==4 for r in S) else np.zeros((0,4))
        D=np.array([cKDTree(L).query(Q[:,:2])[0] for L in lines]) if len(Q) else np.zeros((12,0))
        k=D.argmin(0) if len(Q) else np.zeros(0,int)
        return [Q[(k==i)&(D.min(0)<=.4)][:,:3] for i in range(12)]
    def seg_dist(P,S):
        # Exact XY distance from points P (n,2) to segments S (m, x0 y0 x1 y1 w): (n,m).
        A,B=S[None,:,0:2],S[None,:,2:4]
        AB=B-A
        L=np.maximum((AB**2).sum(-1),1e-12)
        t=np.clip(((P[:,None,:]-A)*AB).sum(-1)/L,0,1)
        return np.linalg.norm(P[:,None,:]-(A+AB*t[...,None]),axis=-1)
    def end_overlap(R,sup,a,inner,clip=0.):
        # (w_rib+w_sup)/2 - d for the rib's end extrusion (within 0.25 of its path end).
        if not len(R) or not len(sup):
            return -9.
        r=np.hypot(R[:,0]-a[0],R[:,1]-a[1])
        e=R[r.argmin() if inner else r.argmax()]
        if clip:
            R=R[np.hypot(R[:,0]-e[0],R[:,1]-e[1])>=clip]
            r=np.hypot(R[:,0]-a[0],R[:,1]-a[1])
            e=R[r.argmin() if inner else r.argmax()]
        E=R[np.hypot(R[:,0]-e[0],R[:,1]-e[1])<=.25]
        return float(((E[:,2][:,None]+sup[None,:,4])/2-seg_dist(E[:,:2],sup)).max())
    def rb_anchor(eng,lay,engines,clip=0.):
        rec={}
        for g in eng:
            lip,ey,ez=engines[g]
            a=to_bed(g,[lip,ey,ez],lay)
            planes=by_plane(eng[g])
            pl=lambda t:sum((v for q,v in planes.items() if abs(q-a[2]-t)<.005),[])
            sup=np.array([r[2:7] for r in pl(2.78)],float).reshape(-1,5)
            R90=rib_samples(pl(2.90),rib_lines(g,lay,lip,ey,ez,2.90),a)
            R02=rib_samples(pl(3.02),rib_lines(g,lay,lip,ey,ez,3.02),a)
            seg90=[np.array([r[2:7] for r in pl(2.90) if r[1]==4],float).reshape(-1,5)]
            res=[]
            for i in range(12):
                # The 2.90 rib beneath: its own slot-4 segments (those within 0.4 of rib i).
                S90=seg90[0]
                if len(S90) and len(R90[i]):
                    mid=(S90[:,0:2]+S90[:,2:4])/2
                    S90=S90[cKDTree(R90[i][:,:2]).query(mid)[0]<=.3]
                res.append((end_overlap(R90[i],sup,a,True,clip),end_overlap(R90[i],sup,a,False),
                            end_overlap(R02[i],S90,a,True),end_overlap(R02[i],S90,a,False)))
            rec[g]=np.array(res)
        return rec
    def rb_sep(eng):
        rec={}
        for g in RIBBED:
            lip,ey,ez=geo["engines"][g]
            a=to_bed(g,[lip,ey,ez])
            planes=by_plane(eng[g])
            for t in (2.90,3.02):
                Q=seg_pts(sum((v for p,v in planes.items() if abs(p-a[2]-t)<.005),[]))
                Q=Q[Q[:,3]==4] if len(Q) else Q
                ang=np.arange(1440)*.25
                pts=lambda A_:np.array([to_bed(g,[lip+t,ey+2.10*math.cos(math.radians(A)),ez+2.10*math.sin(math.radians(A))])[:2]
                                        for A in A_])
                occ=covered_by(pts(ang),Q)
                runs=int((occ&~np.roll(occ,1)).sum()) or int(occ.all())
                gaps=int(covered_by(pts([i*30+15+6*(2.10-1.05)/1.35 for i in range(12)]),Q).sum())
                rec[(g,t)]=(runs,gaps)
        return all(v==(12,0) for v in rec.values()),rec
    anc=rb_anchor(ENG,layout,geo["engines"])
    anc_ok=all((v>=.03).all() for v in anc.values())
    sep_ok,sep_rec=rb_sep(ENG)
    clip=rb_anchor(ENG,layout,geo["engines"],clip=.10)
    clip12=rb_anchor(ENG,layout,geo["engines"],clip=.12)
    sep_del=rb_sep(eng_edit(lambda g,a,rows:[r for r in rows if not (r[1]==4 and round(plane_of(r[0])-a[2],2) in (2.90,3.02))]))
    def fill(g,a,rows):
        add=[]
        for t in (2.90,3.02):
            for R in (1.0,1.35,1.70,2.05,2.40,2.6):
                add+=[(a[2]+t+.06,4,a[0]+R*math.cos(k*math.tau/72),a[1]+R*math.sin(k*math.tau/72),
                       a[0]+R*math.cos((k+1)*math.tau/72),a[1]+R*math.sin((k+1)*math.tau/72),.42) for k in range(72)]
        return rows+add
    sep_fill=rb_sep(eng_edit(fill))
    base=None
    if RB_BASE:
        blay=json.loads((RB_BASE/"slice/layout.json").read_text())
        bgeo=json.loads((RB_BASE/"geometry.json").read_text())
        beng={}
        for g_,feature,tool,z,w,x,y,X,Y,e in paths(RB_BASE,{2}):
            if (g_ or "").startswith("Engine_") and feature and not feature.startswith(("Support","Custom","Prime tower")):
                beng.setdefault(g_,[]).append((z,tool,x,y,X,Y,w))
        base=rb_anchor(beng,blay,bgeo["engines"])
    mm=lambda rec,j:{g[7:]:(round(float(v[:,j].min()),3),round(float(v[:,j].max()),3)) for g,v in rec.items()}
    ctl_ok=(not sep_del[0] and all(v[0]==0 for v in sep_del[1].values()) and not sep_fill[0]
            and all(v==(1,12) for v in sep_fill[1].values()) and max(float(v[:,0].max()) for v in clip12.values())<=-.02 and all(float(v[:,0].max())<0 for v in clip.values())
            and (base is None or (sorted(base)==sorted(RIBBED) and all(v.shape==(12,4) for v in base.values())
                                  and all(float(v[:,0].max())<=.03-.049 for v in base.values()))))
    print(f"RB-anchor: rib end overlap with lip+2.78 beads (>=0.030, 96/96) inner {mm(anc,0)} outer {mm(anc,1)}; "
          f"3.02 on the 2.90 rib inner {mm(anc,2)} outer {mm(anc,3)}; "
          f"ends passing {sum(int((v[:,:2]>=.03).sum()) for v in anc.values())}/96 and {sum(int((v[:,2:]>=.03).sum()) for v in anc.values())}/96")
    print(f"RB-sep: r2.10 cyclic cut (clusters, occupied gap sites) {sep_rec}")
    print(f"RB controls: inner foot clipped 0.12 inner {mm(clip12,0)} (max of 48 <=-0.020); clipped 0.10 sign-loss inner {mm(clip,0)} (all 48 < 0); ribs deleted {sep_del[1]}; "
          f"filled slot-4 annulus r1.0-2.6 {sep_fill[1]}; run2 baseline {RB_BASE} inner "
          f"{'not run (optional --rb-baseline)' if base is None else mm(base,0)}{'' if base is None else ' (4 engines x 12, every inner <=-0.019)'}")
    if not (anc_ok and sep_ok and ctl_ok):
        raise ValueError(f"RB-anchor/RB-sep failed: anchor {anc_ok} sep {sep_ok} controls {ctl_ok} baseline {base is not None}")
detail["fans"]=dict(FN=fn_rec)
# CT: canoe tabs on planes 0.10/0.26, >= 0.45 wide at TE+1/+2/+2.6 and bead-connected to the wing.
def tab_frame(g,tab):
    o,es=np.array(tab["origin"]),np.array(tab["e_span"])
    return lambda x,s_:to_bed(g,o+np.array([x,0,0])+es*s_)
def ct(wings):
    rec={}
    for g,tabs in geo["canoe_tabs"].items():
        planes=by_plane(wings.get(g,[]))
        for tab in tabs:
            F=tab_frame(g,tab)
            te=tab["te"]
            for p in (.10,.26):
                Q=seg_pts(planes.get(p,[]))
                Q=Q[np.hypot(Q[:,0]-F(te+1,0)[0],Q[:,1]-F(te+1,0)[1])<6] if len(Q) else Q
                widths=[]
                for dx in (1,2,2.6):
                    ss=np.arange(-1.5,1.5001,.01)
                    P=np.array([F(te+dx,v)[:2] for v in ss])
                    # Deposited width: covered length across the tab section (the
                    # slicer may leave an unfilled seam between the two wall beads).
                    hw=.45*tab["W"]+(.32-.45*tab["W"])*dx/3+.1
                    c=covered_by(P,Q)&(np.abs(ss)<=hw)
                    widths.append(round(float(c.sum()*.01),3))
                # Bead-connected: material within |s| <= 0.35 at every station TE-1 .. TE+2.6.
                ss=np.arange(-.35,.3501,.05)
                conn=all(covered_by(np.array([F(x,v)[:2] for v in ss]),Q).any() for x in np.arange(te-1,te+2.6001,.05))
                rec[(g,tab["yc"],p)]=(widths,conn)
    ok=len(rec)==16 and all(min(w)>=.45 and c for w,c in rec.values())
    return ok,rec
WNG={g:v for g,v in raw_segs.items() if g.startswith("Wing_")}
ct_ok,ct_rec=ct(WNG)
if not ct_ok:
    raise ValueError(f"CT-gcode: canoe tabs {ct_rec}")
def tab_region(g,r,x_lo,x_hi):
    air=(np.array([(r[2]+r[4])/2,(r[3]+r[5])/2,r[0]])-layout[g]["offset"])@np.array(layout[g]["rot"])
    for tab in geo["canoe_tabs"][g]:
        sv=(air-np.array(tab["origin"]))@np.array(tab["e_span"])
        if tab["te"]+x_lo<=air[0]<=tab["te"]+x_hi and abs(sv)<=1.5:
            return True
    return False
c_p26=ct({g:[r for r in rows if not (plane_of(r[0])==.26 and tab_region(g,r,-.5,4))] for g,rows in WNG.items()})
c_neck=ct({g:[r for r in rows if not tab_region(g,r,-1,.5)] for g,rows in WNG.items()})
if c_p26[0] or c_neck[0]:
    raise ValueError(f"CT controls pass: plane 0.26 deleted {c_p26[0]}, neck deleted {c_neck[0]}")
print(f"CT-gcode: {sum(min(w)>=.45 and c for w,c in ct_rec.values())}/16 tab-planes (8 tabs x 0.10/0.26), min width "
      f"{min(min(w) for w,_ in ct_rec.values()):.3f} (>=0.45), connected {sum(c for _,c in ct_rec.values())}/16; controls: "
      f"plane 0.26 tab paths deleted {sum(min(w)>=.45 and c for w,c in c_p26[1].values())}/16, neck TE-1..TE+0.5 deleted "
      f"connected {sum(c for _,c in c_neck[1].values())}/16")
detail["canoe_tabs"]={f"{g} {y} {p}":v for (g,y,p),v in ct_rec.items()}
# CR (Trial B): canoe relief grooves void in the first layer, solid beside them, closed by plane 0.26.
def cr(wings):
    rec={}
    for g,tabs in geo["canoe_tabs"].items():
        planes=by_plane(wings.get(g,[]))
        Q1,Q2=seg_pts(planes.get(.10,[])),seg_pts(planes.get(.26,[]))
        for tab in tabs:
            if "xa" not in tab:
                continue
            F=tab_frame(g,tab)
            xs=[tab["xa"]+.5+(tab["xb"]-tab["xa"]-.5)*f for f in (1/3,2/3)]
            at=lambda v:np.array([F(x,v)[:2] for x in xs])
            rec[(g,tab["yc"])]=dict(void=int((~covered_by(np.vstack([at(-.5),at(.5)]),Q1)).sum()),
                                     solid=int(covered_by(np.vstack([at(0),at(-1),at(1)]),Q1).sum()),
                                     roof=int(covered_by(np.vstack([at(-.5),at(.5)]),Q2).sum()))
    ok=bool(rec) and all(r["void"]==4 and r["solid"]==6 and r["roof"]==4 for r in rec.values())
    return ok,rec
if any("xa" in t for ts_ in geo["canoe_tabs"].values() for t in ts_):
    cr_ok,cr_rec=cr(WNG)
    def fill_grooves(g,rows):
        add=[]
        for tab in geo["canoe_tabs"][g]:
            if "xa" in tab:
                F=tab_frame(g,tab)
                for v in (-.5,.5):
                    a_,b_=F(tab["xa"]+.5,v),F(tab["xb"],v)
                    add.append((.20,1,a_[0],a_[1],b_[0],b_[1],.5))
        return rows+add
    cr_ctl=cr({g:fill_grooves(g,rows) for g,rows in WNG.items()})
    if not cr_ok or cr_ctl[0]:
        raise ValueError(f"CR-gcode: {cr_rec}; control {cr_ctl[1]}")
    print(f"CR-gcode: {sum(r['void'] for r in cr_rec.values())}/{4*len(cr_rec)} first-layer groove voids, solid "
          f"{sum(r['solid'] for r in cr_rec.values())}/{6*len(cr_rec)} at yc and yc+-1.0, plane 0.26 roof "
          f"{sum(r['roof'] for r in cr_rec.values())}/{4*len(cr_rec)}; control grooves filled "
          f"{sum(r['void'] for r in cr_ctl[1].values())}/{4*len(cr_rec)} voids")
# PN: Ø2.05 pin holes in the split faces (fuselage planes = |y|).
FS={g:{p:tail_samples(v) for p,v in by_plane(rows).items()} for g,rows in fus_segs.items()}
PN=geo["pins"]
def pn(fs,shrink=0.,pin=PN["pin_len"]):
    rec,depth={},{}
    for g in fs:
        for hx,hz in PN["holes"]:
            radii=[]
            for p in np.round(np.arange(.38,2.301,.12),2):
                s=fs[g].get(p,np.zeros((0,5)))
                d=np.hypot(s[:,0]-hx,s[:,1]-hz)-s[:,2]/2-shrink
                radii.append(round(float(d.min()),3) if len(d) else None)
            roof=None
            for p in sorted(fs[g]):
                s=fs[g][p]
                if p>2.0 and len(s) and (np.hypot(s[:,0]-hx,s[:,1]-hz)<=s[:,2]/2).any():
                    roof=round(p-.06,2)
                    break
            rec[(g,hx)]=radii
            depth[(g,hx)]=roof
    axial={hx:(None if None in (depth[("Fuselage_L",hx)],depth[("Fuselage_R",hx)]) else
               round(depth[("Fuselage_L",hx)]+depth[("Fuselage_R",hx)]-pin,3)) for hx,_ in PN["holes"]}
    engage={hx:(None if axial[hx] is None else round(pin-max(depth[("Fuselage_L",hx)],depth[("Fuselage_R",hx)]),3))
            for hx,_ in PN["holes"]}
    ok=(len(rec)==6 and all(r is not None and .95<=r<=1.05 for v in rec.values() for r in v)
        and all(a is not None and a>=.15 for a in axial.values()) and all(e>=2.0 for e in engage.values() if e is not None))
    return ok,rec,depth,axial,engage
pn_ok,pn_rec,pn_depth,pn_axial,pn_eng=pn(FS)
if not pn_ok:
    raise ValueError(f"PN-gcode: radii {pn_rec}, roof depth {pn_depth}, axial {pn_axial}, engagement {pn_eng}")
c_small=pn(FS,.15)
c_long=pn(FS,pin=5.3)
if c_small[0] or c_long[0]:
    raise ValueError(f"PN controls pass: Ø1.75-equivalent {c_small[0]}, 5.3 pin {c_long[0]}")
print(f"PN-gcode: 6/6 holes, void radius {min(min(v) for v in pn_rec.values()):.3f}-{max(max(v) for v in pn_rec.values()):.3f} "
      f"on planes 0.38-2.30 (0.95-1.05); roof depth {[(g[-1],h,d) for (g,h),d in pn_depth.items()]}; axial space "
      f"{pn_axial} (>=0.15, pin {PN['pin_len']}); engagement {pn_eng} (>=2.0); controls: beads 0.15 inward (Ø1.75 hole) "
      f"radius min {min(min(v) for v in c_small[1].values()):.3f}, 5.3 pin axial {c_long[3]}")
detail["pins"]=dict(void_radius={f"{g} {h}":v for (g,h),v in pn_rec.items()},
                    roof_depth={f"{g} {h}":v for (g,h),v in pn_depth.items()},axial=pn_axial,engagement=pn_eng)
# GD: engraved gear-door grooves recessed >= 0.12 at their transverse legs.
GD_PLANES={"Nose":(.26,.38,.50),"Body":(3.74,4.46,5.18),"Wing":(7.82,8.54,9.26)}
def lowest(s,x0):
    m=np.abs(s[:,0]-x0)<=.1
    return float((s[m,1]-s[m,2]/2).min()) if m.any() else None
def gd(fs,inject=False):
    rec={}
    doors=geo["gear_doors"]
    for d in doors:
        kind=d["name"].split()[0]
        halves=("Fuselage_L","Fuselage_R") if d["y"]==0 else ("Fuselage_L" if d["y"]<0 else "Fuselage_R",)
        for g in halves:
            for p in GD_PLANES[kind]:
                s=fs[g].get(p,np.zeros((0,5)))
                s=s[s[:,1]<12]
                for x0 in (d["x"]-d["hx"],d["x"]+d["hx"]):
                    ref=[lowest(s,x0-.8),lowest(s,x0+.8)]
                    if None in ref:
                        rec[(d["name"],d["x"],g,p,round(x0,2))]=None
                        continue
                    # A side reference on the stand-socket chamfer (>0.15 off the
                    # other side) is not skin; the skin side is used alone.
                    zr=sum(ref)/2 if abs(ref[0]-ref[1])<=.15 else min(ref)
                    ss=np.vstack([s,[[x0+dx,zr+.21,.42,1,0] for dx in np.arange(-.3,.301,.02)]]) if inject else s
                    lo=lowest(ss,x0)
                    rec[(d["name"],d["x"],g,p,round(x0,2))]=None if lo is None else round(lo-zr,3)
    ok=len(rec)==sum(6*(2 if d["y"]==0 else 1) for d in doors) and all(v is not None and v>=.12 for v in rec.values())
    return ok,rec
gd_ok,gd_rec=gd(FS)
if not gd_ok:
    raise ValueError(f"GD-gcode: groove recess {gd_rec}")
c_bead=gd(FS,True)
if c_bead[0] or any(v is not None and v>=.05 for v in c_bead[1].values()):
    raise ValueError(f"GD control: injected 0.42 bead still recessed {c_bead[1]}")
gd_min={}
for (n,x,g,p,x0),v in gd_rec.items():
    k=f"{n.split()[0]} {x}"
    gd_min[k]=min(gd_min.get(k,9),v)
print(f"GD-gcode: {len(gd_rec)} leg witnesses, groove recess min {min(gd_rec.values()):.3f} (>=0.12) per door {gd_min}; "
      f"control 0.42 bead along each groove centre max recess {max(v for v in c_bead[1].values() if v is not None):.3f} (<0.05)")
detail["gear_doors"]={f"{n} {x} {g} {p} {x0}":v for (n,x,g,p,x0),v in gd_rec.items()}
# DW: one alloy window per passenger door, edge >= 0.6 from the door groove.
def dw(shift=0.,drop=False):
    seen,edge=0,9.
    for g,ws in door_wins.items():
        side=g[-1]
        for w_,outline in zip(ws,geo["door_window_outlines"][side]):
            O=np.array(outline,float)
            O=np.vstack([a+(b-a)*t for a,b in zip(O,np.roll(O,-1,0)) for t in np.arange(0,1,.1)])
            if drop or w_["segments"]<2:
                continue
            seen+=1
            S=np.array(w_["pts"],float)
            P=np.vstack([S[:,:3]+(S[:,3:6]-S[:,:3])*t for t in np.linspace(0,1,6)])+[shift,0,0]
            W=np.tile(S[:,6],6)
            d,_=cKDTree(O).query(P)
            edge=min(edge,float((d-W/2-.24).min()))
    return seen,edge
dw_n,dw_edge=dw()
if dw_n!=10 or dw_edge<.6:
    raise ValueError(f"DW-gcode: {dw_n}/10 door windows, edge {dw_edge:.3f}")
c_shift,c_drop=dw(1.0),dw(drop=True)
if c_shift[1]>=.6 or c_drop[0]:
    raise ValueError(f"DW controls pass: shift {c_shift}, deleted {c_drop}")
print(f"DW-gcode: {dw_n}/10 door windows in slot 3, edge to door groove {dw_edge:.3f} (>=0.6); controls: +1.0 x shift "
      f"{c_shift[1]:.3f}, slot-3 paths deleted {c_drop[0]}/10")
detail["door_windows"]=dict(seen=dw_n,edge_mm=round(dw_edge,3))
detail["windows"]={}
for g,W in windows.items():
    seen=[w["segments"]>=2 for w in W["wins"]]
    framed=[f["segments"]>=1 for f in W["frames"]]
    runs,cur=[],1
    for a,b in zip(W["wins"],W["wins"][1:]):
        if b["c"][0]-a["c"][0]<1.6:
            cur+=1
        else:
            runs.append(cur)
            cur=1
    runs.append(cur)
    if not all(seen) or not all(framed):
        raise ValueError(f"{g}: windows {sum(seen)}/{len(seen)}, frames {sum(framed)}/{len(framed)} in G-code")
    detail["windows"][g]=dict(windows=len(seen),dark_frames=len(framed),runs=runs)
by_groove={}
for q in grooves:
    by_groove.setdefault((q["groove"],q["feature"],q["group"]),[]).append(q["seen"])
# The upper-deck and cargo doors are engraved outlines, not coloured frames.
logged={g["feature"] for g in geo.get("grooves",[])}
missing={"Upper deck door outline","Cargo door outline"}-logged
if missing:
    raise ValueError(f"Door outlines not engraved: {sorted(missing)}")
if any(part.get("feature")=="Upper deck door perimeter" for parts in geo["parts"].values() for part in parts):
    raise ValueError("Sub-minimum inlaid door perimeter is back")
detail["grooves"]=[dict(feature=f,group=g,probes=len(v),with_walls=sum(v)) for (k,f,g),v in sorted(by_groove.items())]
weak=[d for d in detail["grooves"] if d["with_walls"]<max(1,.6*d["probes"])]
if weak:
    raise ValueError(f"Engraved lines without groove walls in G-code: {weak}")
glazing_report={}
for group in ("Fuselage_L","Fuselage_R"):
    glazing_report[group]={"negative_controls_3d":[c for c in controls if c.startswith(group)],
                           "sill_strip":strip_report[group],**cockpit[group]}
    for feature in ("Flight deck glazing","Upper deck light","Anti-glare panel",
                    "White cheatline","Dark upper band","Fin stripe","Fin ring"):
        parts=sorted((d for d in glazing.values()
                      if d["group"]==group and d["feature"]==feature),
                     key=lambda d:d["bounds_mm"][0])
        for part in parts:
            min_segments=8 if part["slot"]==4 or feature=="Flight deck glazing" else 2
            if part["segments"]<min_segments or len(part["layers"])<2:
                raise ValueError(f"{part['feature']} lacks distinct sliced paths: {part}")
            y0,y1=part["y_bounds_mm"]
            if feature=="Anti-glare panel" and \
                    ((group=="Fuselage_L" and y1<-.08) or (group=="Fuselage_R" and y0>.08)):
                raise ValueError(f"{group} anti-glare panel does not meet the fuselage center seam: {part}")
            if feature=="Anti-glare panel" and \
                    (part["centerline_segments"]<4 or len(part["centerline_layers"])<2):
                raise ValueError(f"{group} anti-glare panel has no continuous centerline toolpath: {part}")
            part["layers"]=len(part["layers"])
            part["centerline_layers"]=len(part["centerline_layers"])
            if part["centerline_min_abs_y_mm"] is not None:
                part["centerline_min_abs_y_mm"]=round(part["centerline_min_abs_y_mm"],3)
            part["bounds_mm"]=[round(v,3) for v in part["bounds_mm"]]
            part["y_bounds_mm"]=[round(v,3) for v in part["y_bounds_mm"]]
            part["max_line_width_mm"]=round(part["max_line_width_mm"],3)
        if feature=="Flight deck glazing":
            gaps=[]
            for a,b in zip(parts,parts[1:]):
                record=mullions[f"{group}:cockpit-mullion:{len(gaps)+1}"]
                if not mullion_ok(record):
                    raise ValueError(f"{group} cockpit mullion has no continuous porcelain toolpath: "
                                     f"{record['mesh_gap_mm']:.3f} mm, {record['segments']} segments")
                gaps.append(dict(mesh_gap_mm=round(record["mesh_gap_mm"],3),
                                 porcelain_wall_segments=record["segments"],
                                 layers=len(record["layers"])))
            glazing_report[group]["cockpit_mullions"]=gaps
        glazing_report[group][feature]=parts
if ROUTE4:
    assert sorted(GP_MOM)==["Gear_L_Body","Gear_L_Wing","Gear_Nose","Gear_R_Body","Gear_R_Wing"], sorted(GP_MOM)
    moments.update(GP_MOM)
def center(names):
    mass=sum(moments[g][0] for g in names)
    cg=np.zeros(3)
    for g in names:
        m=moments[g]
        lay_=GP_LAYOUT if g in GP_MOM else layout
        bed=np.array(m[1:])/m[0]-lay_[g]["offset"]
        cg+=np.array(lay_[g]["rot"]).T @ bed *m[0]/mass
    return cg
plane=[g for g in moments if g!="Stand"]
metrics={}
if "Stand" in moments and stand:
    cp,cs=center(plane),center(list(moments))
    th=math.radians(stand["pitch_deg"])
    # Aircraft frame -> post frame q (z up through the peg axis, origin at the pivot).
    to_post=np.array([[math.cos(th),0,math.sin(th)],[0,1,0],[-math.sin(th),0,math.cos(th)]])
    lp,ls=to_post@(cp-stand["pivot"]),to_post@(cs-stand["pivot"])
    offset=float(math.hypot(lp[0],lp[1]))
    theta=np.arange(128)*math.tau/128
    def tip_of(a_,b_):
        # S6: contact ellipse after the 0.3 bottom bevel.
        base=np.array([(a_-.3)*np.cos(theta),(b_-.3)*np.sin(theta)]).T
        edges=np.roll(base,-1,axis=0)-base
        delta=ls[:2]-base
        m=float(((edges[:,0]*delta[:,1]-edges[:,1]*delta[:,0])/np.linalg.norm(edges,axis=1)).min())
        return m,math.degrees(math.atan2(m,ls[2]-stand["base_bottom_mm"]))
    a_,b_=stand["base_semi_axes_mm"]
    margin,tip=tip_of(a_,b_)
    height=float(ls[2]-stand["base_bottom_mm"])
    mass=json.loads((out/"mass.json").read_text())["objects"]
    if ROUTE4:
        # Gear grams from their extrusion at the kit's own g per mm of filament (published proof: 2.31 g incl. gauge).
        _gpm=sum(mass[g]["total_g"] for g in plane if g in mass)/sum(moments[g][0] for g in plane if g in mass)
        for g in GP_MOM:
            mass[g]=dict(total_g=round(moments[g][0]*_gpm,3))
        print(f"S6 route 4: gear units from the gear plate {sum(mass[g]['total_g'] for g in GP_MOM):.2f} g, CG in the proof layout")
    grams=sum(mass[g]["total_g"] for g in plane)
    W=grams*.00981
    stand_mass_ok=lambda g_:g_<=18
    if offset>.5 or margin<25 or tip<35 or not stand_mass_ok(mass["Stand"]["total_g"]):
        raise ValueError(f"S6 Stand: CG {offset:.2f} mm off the peg axis (qx {lp[0]:.3f} qy {lp[1]:.3f}; aircraft CG {cp.round(3).tolist()}, pivot {stand['pivot']}), base margin {margin:.1f} mm, "
                         f"tip {tip:.1f} deg, {mass['Stand']['total_g']} g")
    ctl_tip=tip_of(a_,40)[1]
    if ctl_tip>=35:
        raise ValueError(f"S6 control: b 40 still tips at {ctl_tip:.1f} deg")
    # A2.8 synthetic stand mass control (same <=18 g check).
    if stand_mass_ok(18.10):
        raise ValueError("S6 mass control passes")
    print("S6 control: synthetic 18.10 g stand -> fails (>18 g)")
    print(f"S6 stand: CG offset {offset:.3f} (qx {lp[0]:+.3f} qy {lp[1]:+.3f}; aircraft CG x {cp[0]:.3f}) (<=0.5), margin {margin:.2f} (>=25), tip {tip:.2f} deg (>=35), "
          f"CG height {height:.2f}, Stand {mass['Stand']['total_g']} g (<=18); control b 40 tip {ctl_tip:.2f}")
    # ---- Stand print checks on the Stand plate's own extrusions ----
    pivot_bed=to_bed("Stand",stand["pivot"])
    zs=sorted(stand_segs)
    S={z:np.array(stand_segs[z],float) for z in zs}
    wall_feat={z:S[z][S[z][:,5]==1] for z in zs}
    def layer_at(qz):
        return min(zs,key=lambda z:abs(z-.06-(pivot_bed[2]+qz)))
    # Centreline and radius law from stand_info.
    P=np.array(stand["centreline"]["bezier"],float)
    t=np.linspace(0,1,2001)[:,None]
    bez=(1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]
    top=np.array(stand["centreline"]["straight"],float)
    cl=np.vstack([bez,np.linspace(top[0],top[1],60)[1:]])
    def radius(qz,law=stand["radius_law"]):
        if qz<=-56:
            return law["fillet"][0]-math.sqrt(max(0,16-(qz+60-4)**2))
        pts=law["leg"]+law["neck"]
        return float(np.interp(qz,[p[0] for p in pts],[p[1] for p in pts]))
    def qx_at(qz):
        return float(np.interp(qz,cl[:,2],cl[:,0]))
    # S5: printed y-width of the leg and its wall stacks.
    s5=[]
    for key,d in stand["diameters"].items():
        qz=float(key)
        z=layer_at(qz)
        cx,cy=pivot_bed[0]+qx_at(qz),pivot_bed[1]
        s=S[z]
        s=s[(np.minimum(s[:,0],s[:,2])<=cx+d)&(np.maximum(s[:,0],s[:,2])>=cx-d)]
        width=float(np.maximum(s[:,1],s[:,3]).max()+s[:,4].max()/2-(np.minimum(s[:,1],s[:,3]).min()-s[:,4].max()/2))
        # Wall stacks crossed at cx and cx +- 0.15 (median per side): a single
        # line can fall in an aligned seam's gap between loop start and end.
        per=[]
        for xx in (cx-.15,cx,cx+.15):
            f=wall_feat[z]
            f=f[(np.minimum(f[:,0],f[:,2])<=xx)&(np.maximum(f[:,0],f[:,2])>=xx)&(f[:,0]!=f[:,2])]
            yc=f[:,1]+(xx-f[:,0])/(f[:,2]-f[:,0])*(f[:,3]-f[:,1])
            sd=[]
            for side in (yc>cy,yc<cy):
                y_,w_=np.abs(yc[side]-cy),f[side,4]
                sd.append((int(side.sum()),float(y_.max()-y_.min()+(w_[y_.argmax()]+w_[y_.argmin()])/2) if side.any() else 0.))
            per.append(sd)
        sides=[sorted((p[k] for p in per),key=lambda v:v[0])[1] for k in (0,1)]
        s5.append(dict(q_z=qz,layer_z=z,y_width_mm=round(width,3),diameter_mm=d,crossings=[n for n,_ in sides],
                       wall_mm=[round(w,3) for _,w in sides]))
    bad=[r for r in s5 if abs(r["y_width_mm"]-r["diameter_mm"])>.25 or min(r["crossings"])<2]
    if bad:
        raise ValueError(f"S5 printed leg: {bad}")
    neck=next(r for r in s5 if r["q_z"]==-5)
    s5_ctl=abs(neck["y_width_mm"]-3.6)
    if s5_ctl<=.25:
        raise ValueError(f"S5 control: a 3.6 neck matches the print ({neck})")
    print(f"S5 leg y-width {[(r['q_z'],r['y_width_mm'],r['diameter_mm']) for r in s5]} (within 0.25), crossings "
          f"{[r['crossings'] for r in s5]}; control Ø3.6 neck off by {s5_ctl:.3f}")
    # S7: leg stress along the centreline, moment about the vertical load line
    # through the peg axis; annulus = r minus the thinnest complete wall stack.
    full=max(max(r["crossings"]) for r in s5)
    wall=min(w for r in s5 for n,w in zip(r["crossings"],r["wall_mm"]) if n==full)
    def stress(qx,qz,r):
        ri=max(0.,r-wall)
        A=math.pi*(r*r-ri*ri)
        Z=math.pi*(r**4-ri**4)/(4*r)
        return W*abs(qx)/Z+W/A,W*abs(qx)/Z
    sig=[(*stress(c[0],c[2],radius(c[2])),c[2]) for c in cl if c[2]>=-60]
    smax=max(sig)
    ctl_sig=stress(40,0,2.2)[0]
    if smax[0]>2.0 or ctl_sig<=2.0:
        raise ValueError(f"S7 leg stress {smax} MPa (control {ctl_sig})")
    # Advisory: 0.12 N lateral nudge at the nose (bending + torsion about each section).
    nose=to_post@(np.array([0.,0.,stand["pivot"][2]])-stand["pivot"])
    nudge=[]
    for c in cl[cl[:,2]>=-60]:
        r=radius(c[2])
        ri=max(0.,r-wall)
        I=math.pi*(r**4-ri**4)/4
        sb=.12*abs(nose[2]-c[2])*r/I
        tau=.12*abs(nose[0]-c[0])*r/(2*I)
        nudge.append((math.sqrt((sb+stress(c[0],c[2],r)[0])**2+3*tau*tau),sb,tau,c[2]))
    nmax=max(nudge)
    print(f"S7 leg stress max {smax[0]:.3f} MPa (bending {smax[1]:.3f}) at q_z {smax[2]:.1f} (<=2.0), wall {wall:.3f}, "
          f"W {W:.4f} N; control Ø4.4 at 40 {ctl_sig:.3f}; advisory 0.12 N nose nudge von Mises {nmax[0]:.3f} "
          f"(bending {nmax[1]:.3f}, torsion {nmax[2]:.3f}) at q_z {nmax[3]:.1f}")
    metrics=dict(aircraft_g=round(grams,2),stand_g=mass["Stand"]["total_g"],pitch_deg=stand["pitch_deg"],
                 aircraft_cg_mm=cp.round(3).tolist(),combined_cg_mm=cs.round(3).tolist(),
                 aircraft_cg_offset_from_peg_axis_mm=round(offset,3),
                 base_edge_margin_mm=round(margin,2),combined_cg_height_mm=round(height,2),
                 tip_angle_deg=round(tip,2),tip_control_b40_deg=round(ctl_tip,2),
                 leg_stress_MPa=round(float(smax[0]),4),leg_bending_MPa=round(float(smax[1]),4),leg_stress_q_z=round(float(smax[2]),2),
                 leg_stress_control_MPa=round(ctl_sig,4),wall_mm=round(wall,3),load_N=round(W,4),
                 nose_nudge_advisory=dict(force_N=.12,von_mises_MPa=round(float(nmax[0]),4),bending_MPa=round(float(nmax[1]),4),
                                          torsion_MPa=round(float(nmax[2]),4),q_z=round(float(nmax[3]),2)),
                 leg_print=s5)
    # S1: the key in the fuselage layer axis (y). No fuselage path may enter the
    # key footprint on planes <= 1.34; material is present on plane 1.46.
    hw=0.
    for z in zs:
        if 1.5<=z-.06-pivot_bed[2]<=5.5:
            s=S[z]
            hw=max(hw,float((np.abs(np.r_[s[:,1],s[:,3]]-pivot_bed[1])+np.r_[s[:,4],s[:,4]]/2).max()))
    intr,roof={},{}
    for g,rows in sock_segs.items():
        for z_,tool,feat,x0,y0,z0,x1,y1,z1,w in rows:
            n=max(1,math.ceil(math.hypot(x1-x0,z1-z0)/.05))
            u=np.arange(n+1)/n
            q=to_post@(np.array([x0+(x1-x0)*u,np.zeros(n+1),z0+(z1-z0)*u])-np.array(stand["pivot"])[:,None])
            p=plane_of(z_)
            if p<=1.34 and ((np.abs(q[0])<1.6+w/2)&(q[2]>1-w/2)&(q[2]<6.5+w/2)).any():
                intr[(g,p)]=intr.get((g,p),0)+1
            if abs(p-1.46)<.01 and ((np.abs(q[0])<1.6)&(q[2]>1)&(q[2]<6.5)).any():
                roof[g]=True
    y_clear=1.40-hw
    s1=dict(stations={j:f["section_clearance_per_side_mm"] for j,f in fits.items() if j.startswith("Stand")},
            y_half_width_mm=round(hw,3),y_clearance_mm=round(y_clear,3),intrusions=intr,roof_1_46=roof,
            note="socket y wall = layer top 1.40 (0.2 + 10 x 0.12); 0.12 layer quantisation")
    if (len(s1["stations"])!=3 or not all(.15<=v<=.25 for v in s1["stations"].values()) or intr
            or set(roof)!={"Fuselage_L","Fuselage_R"} or not .15<=y_clear<=.25):
        raise ValueError(f"S1 fit: {s1}")
    s1_ctl=dict(x=max(v-.20 for v in s1["stations"].values()),y=round(y_clear-.20,3))
    if any(v>=.15 for v in s1_ctl.values()):
        raise ValueError(f"S1 control passes: {s1_ctl}")
    s1["control_widened_0p20"]=s1_ctl
    metrics["fit"]=s1
    print(f"S1 x clearance per side {s1['stations']} (0.15-0.25), y half-width {hw:.3f} -> clearance {y_clear:.3f} "
          f"(0.12 layer quantisation), no slot paths on planes <=1.34, plane 1.46 roof {sorted(roof)}; "
          f"control widened 0.20: x {s1_ctl['x']:.3f}, y {s1_ctl['y']:.3f}")
    def raster(segs,px,x0,y0,shape):
        # Bead footprint: centreline samples every px/2, each widened to its
        # own line width; pixel (i,j) covers x0+i*px, y0+j*px.
        img=np.zeros(shape,bool)
        if not len(segs):
            return img
        n=np.maximum(1,np.ceil(np.hypot(segs[:,2]-segs[:,0],segs[:,3]-segs[:,1])/(px/2))).astype(int)
        cnt=n+1
        i=np.repeat(np.arange(len(segs)),cnt)
        t=(np.arange(cnt.sum())-np.repeat(np.cumsum(cnt)-cnt,cnt))/np.repeat(n,cnt)
        ci=np.floor((segs[i,0]+(segs[i,2]-segs[i,0])*t-x0)/px).astype(int)
        cj=np.floor((segs[i,1]+(segs[i,3]-segs[i,1])*t-y0)/px).astype(int)
        R=np.round(segs[i,4]/2/px*4)/4
        ok=(ci>=0)&(ci<shape[0])&(cj>=0)&(cj<shape[1])
        for r in np.unique(R[ok]):
            m=ok&(R==r)
            c=np.zeros(shape,bool)
            c[ci[m],cj[m]]=True
            k=int(math.ceil(r))
            a,b=np.mgrid[-k:k+1,-k:k+1]
            img|=ndimage.binary_dilation(c,a*a+b*b<=r*r)
        return img
    EIGHT=np.ones((3,3),bool)
    # S8: every extrusion component (8-connected, 0.1 mm px) must rest on
    # the previous layer's footprint grown by 1 px; the first layer is exempt.
    PXI=.1
    X0,Y0=layout["Stand"]["bounds"][0]-2,layout["Stand"]["bounds"][1]-2
    def box(z):
        s=S[z]
        w=s[:,4].max()
        return (int((min(s[:,0].min(),s[:,2].min())-w-X0)/PXI)-2,int((min(s[:,1].min(),s[:,3].min())-w-Y0)/PXI)-2,
                int((max(s[:,0].max(),s[:,2].max())+w-X0)/PXI)+3,int((max(s[:,1].max(),s[:,3].max())+w-Y0)/PXI)+3)
    def islands(layers,edit=None):
        found,prev=[],None
        for z in layers:
            b=box(z)
            img=raster(S[z],PXI,X0+b[0]*PXI,Y0+b[1]*PXI,(b[2]-b[0],b[3]-b[1]))
            if edit:
                img=edit(z,b,img)
            if prev is not None:
                pb,pimg=prev
                u=(min(b[0],pb[0]),min(b[1],pb[1]),max(b[2],pb[2]),max(b[3],pb[3]))
                cur=np.zeros((u[2]-u[0],u[3]-u[1]),bool)
                cur[b[0]-u[0]:b[2]-u[0],b[1]-u[1]:b[3]-u[1]]=img
                below=np.zeros_like(cur)
                below[pb[0]-u[0]:pb[2]-u[0],pb[1]-u[1]:pb[3]-u[1]]=pimg
                below=ndimage.binary_dilation(below,EIGHT)
                lab,nlab=ndimage.label(cur,EIGHT)
                held=np.bincount(lab[cur&below],minlength=nlab+1)
                for k in range(1,nlab+1):
                    if not held[k]:
                        I,J=np.nonzero(lab==k)
                        x,y=X0+(u[0]+I.mean()+.5)*PXI,Y0+(u[1]+J.mean()+.5)*PXI
                        found.append(dict(layer_z=z,pixels=int(len(I)),print_xy=[round(x,2),round(y,2)],
                                          q_x=round(x-pivot_bed[0],2),q_z=round(z-pivot_bed[2],2)))
            prev=(b,img)
        return found
    new_islands=islands(zs)
    if new_islands:
        raise ValueError(f"S8: {len(new_islands)} unsupported Stand islands in G-code: {new_islands[:10]}")
    # Control: delete 3 leg layers at q_z -30; the next layer must report an island.
    k=zs.index(layer_at(-30))
    cut=set(zs[k:k+3])
    ctl_islands=islands(zs[k-1:k+5],lambda z,b,img:np.zeros_like(img) if z in cut else img)
    if not any(r["layer_z"]==zs[k+3] for r in ctl_islands):
        raise ValueError(f"S8 control: deleting leg layers {sorted(cut)} leaves no island: {ctl_islands}")
    metrics["print"]=dict(islands=dict(layers=len(zs),new_islands=0,
                          control=dict(removed_layers_z=sorted(cut),islands=ctl_islands)))
    print(f"S8 one part: islands 0 in {len(zs)} layers (control: layers {sorted(cut)} deleted -> "
          f"{len(ctl_islands)} island(s) at z {sorted({r['layer_z'] for r in ctl_islands})})")
report=dict(structural_sections=checks,
            tools={k:sorted(v) for k,v in tools.items()},exposed_details=[r[0] for ls in ink.values() for r in ls],
            glazing=glazing_report,section_fits=fits,support_segments=support,stand=metrics,details=detail)
(out/"paths.json").write_text(json.dumps(report,indent=2)+"\n")
print("PATHS:",[(p["name"],len(p["wall_crossings"])) for p in checks])
print("DETAILS:",{g:(w["windows"],w["runs"]) for g,w in detail["windows"].items()},
      sum(d["with_walls"] for d in detail["grooves"]),"/",sum(d["probes"] for d in detail["grooves"]),"groove probes")
print("STAND:",{k:v for k,v in metrics.items() if k not in ("print","leg_print","fit")})
print("STRIP:",strip_report)
if P4_FAILS:
    raise SystemExit(f"PATHS: kit gates done; P4 proof gate fails carried from gear28_proof.log: {P4_FAILS}")
