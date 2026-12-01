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
# --baseline-gcode DIR: once-per-design negative evidence for the new gear
# features, scored against an older build's sliced gear plate (its own layout).
BASELINE=None
if "--baseline-gcode" in sys.argv[2:]:
    BASELINE=Path(sys.argv[sys.argv.index("--baseline-gcode")+1])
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
        for line in path.open():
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


def section(name,group,center,axis,radius):
    # axis: aircraft "x"/"y" or an aircraft-frame vector; measured along its
    # projection on the bed plane.
    x,y,z=to_bed(group,center)
    vec={"x":[1,0,0],"y":[0,1,0]}[axis] if isinstance(axis,str) else axis
    d=(np.array(layout[group]["rot"])@np.array(vec,dtype=float))[:2]
    d=(d/np.linalg.norm(d)).tolist()
    return dict(name=name,group=group,center=tuple(map(float,(x,y,z))),axis=axis,dir=d,radius=radius)


probes=[section("wing tongue","Wing_R",[79.6,16,13.75],"y",3),
        section("inboard pylon neck","Engine_R_In",[90.9,34.247,13.3],"y",2.4),
        section("outboard pylon neck","Engine_R_Out",[112,60.286,14.55],"y",2.4),
        section("main gear oleo","Gear_R_Wing",[88.2,15.567,8.5],"x",2.2),
        section("nose gear oleo","Gear_Nose",[21.935,0,6],"x",2.2)]
stand=geo.get("stand")
if stand and "Stand" in layout:
    # G8: each cradle arm at its midpoint between the node and its landing.
    for name,s in (("stand fwd arm","F"),("stand aft arm","A")):
        mid=(np.array(stand["node"])+np.array(stand["landing"][s]))/2
        probes.append(section(name,"Stand",mid.round(2).tolist(),"x",3.2))
by_group={}
fitprobes=[]
for j in geo["joints"]:
    axis=j.get("slice_axis") or ("y" if j["part"].startswith("Engine") else "x")
    k=1 if axis=="y" else 0
    vec=j.get("slice_dir") or axis
    for role,group,width in (("male",j["part"],j["key"][k]),("socket",j["host"],j["opening"][k])):
        center=j["center"][:]
        if group=="Fuselage":
            group+=("_L" if center[1]<0 else "_R")
            if center[1]==0:
                center[1]=.5
        p=section(j["part"]+" "+role,group,center,vec,width/2+.75)
        p.update(role=role,joint=j["part"])
        fitprobes.append(p)
for p in probes+fitprobes:
    by_group.setdefault(p["group"],[]).append(p)
    p["layers"]={}

tools={}
tires={}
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
for name,x,y,nose in (("Gear_Nose",21.935,0,True),
                      ("Gear_L_Wing",88.2,-15.567,False),("Gear_R_Wing",88.2,15.567,False),
                      ("Gear_L_Body",96.9,-5.435,False),("Gear_R_Body",96.9,5.435,False)):
    R,sp=(1.645,1.295) if nose else (1.765,1.585)
    for ax in ([x] if nose else [x-2.08,x+2.08]):
        for side in (-1,1):
            center=to_bed(name,[ax,y+side*sp,R])
            # A count must belong to this wheel's axial slab, not its neighbor's.
            tires.setdefault(name,[]).append([center.tolist(),False,R])
# Hub inlays: alloy paths inside the 0.3 mm flush hub slab on each tire face.
hubs={}
for name,ax,yc,R in geo.get("hubs",[]):
    hubs.setdefault(name,[]).append(dict(center=to_bed(name,[ax,yc,R]).tolist(),segments=0))
# Cabin windows: own alloy paths per window and dark frame paths between neighbours.
windows={}
for side,rows in geo.get("windows",{}).items():
    group="Fuselage_"+side
    rows=sorted(rows)
    wins=[dict(c=np.array(r[:3]),n=np.array(r[3:]),segments=0) for r in rows]
    frames=[dict(c=(a["c"]+b["c"])/2,n=a["n"],segments=0) for a,b in zip(wins,wins[1:]) if b["c"][0]-a["c"][0]<1.6]
    windows[group]=dict(wins=wins,frames=frames,wx=[w["c"][0] for w in wins],fx=[f["c"][0] for f in frames])
# Fan vanes: dark extrusions crossing the r 2.10 circle, per layer between the
# backing-disc face (bed z 0.5) and the vane tops there (bed z 0.93).
FAN_R,FAN_Z=2.10,(.56,.95)
fans={g:dict(center=[(layout[g]["bounds"][0]+layout[g]["bounds"][2])/2,(layout[g]["bounds"][1]+layout[g]["bounds"][3])/2],
             layers={}) for g in layout if g.endswith("_Fan")}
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
# Gear features (torque-link arms, side braces, knee pin bosses, nose steering
# lugs): each sample row from build.py lies at one aircraft y, i.e. one bed z;
# rows within 0.011 mm of a slice plane (print_z - 0.06) are checked on that layer.
SUPPRESS="--suppress-gear-features" in sys.argv[2:]
gear_feats=geo.get("gear_features",[])
MAINS=("Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body")
LUGS={("Gear_Nose","Steering lug starboard"),("Gear_Nose","Steering lug port")}
NEW_FEATURES={(g,"Torque link pin boss") for g in MAINS}|LUGS
# The count comes from the declared build variant, never from the records present.
variant=geo.get("gear_variant","full")
if variant not in ("full","no-lugs"):
    raise ValueError(f"unknown gear_variant {variant!r}")
want={(g,f) for g in MAINS
      for f in ("Torque link upper arm","Torque link lower arm","Side brace","Torque link pin boss")}| \
     {("Gear_Nose","Torque link upper arm"),("Gear_Nose","Torque link lower arm")}| \
     (LUGS if variant=="full" else set())
gear_need=20 if variant=="full" else 18
have=[(f["group"],f["feature"]) for f in gear_feats]
if len(want)!=gear_need or len(have)!=gear_need or set(have)!=want:
    raise ValueError(f"gear features changed ({variant}: {len(have)} of {gear_need}): {sorted(set(have)^want)}")
# gear_segs: tool-3 (alloy) gear paths; gear_all: every non-support gear path;
# hub_segs: first two layers under the bed hubs, supports included.
gear_segs,gear_all,hub_segs={},{},{}
def feature_rows(f,lay=None):
    samples,feet=[],{}
    for yy,pts2,foot in f["rows"]:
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
for f in gear_feats:
    f["samples"],f["foot"]=feature_rows(f)
stand_segs={}
for group,feature,tool,z,w,x,y,X,Y,e in paths():
    if z<.33 and ((group or "").startswith("Gear_") or (not group and (feature or "").startswith("Support"))):
        hub_segs.setdefault((group or "unassigned",round(z,2)),[]).append((x,y,X,Y,w))
    if feature and feature.startswith("Support"):
        support[group or "unassigned"]=support.get(group or "unassigned",0)+1
        continue
    if not feature or feature.startswith(("Support","Custom","Prime tower")):
        continue
    if group=="Stand":
        stand_segs.setdefault(round(z,3),[]).append((x,y,X,Y,w))
    if (group or "").startswith("Gear_"):
        gear_all.setdefault((group,round(z,2)),[]).append((x,y,X,Y))
    tools.setdefault(group,set()).add(tool)
    if tool==3 and (group or "").startswith("Gear_"):
        gear_segs.setdefault((group,round(z,2)),[]).append((x,y,X,Y))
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
    if tool==3:
        for h in hubs.get(group,()):
            cx,cy,cz=h["center"]
            if abs(z-cz)<.12 and math.hypot(mx_-cx,my_-cy)<.9:
                h["segments"]+=1
    if tool==4 and group in fans and FAN_Z[0]<=z<=FAN_Z[1]:
        cx,cy=fans[group]["center"]
        d0,d1=math.hypot(x-cx,y-cy),math.hypot(X-cx,Y-cy)
        if (d0-FAN_R)*(d1-FAN_R)<=0 and d0!=d1:
            f=(FAN_R-d0)/(d1-d0)
            fans[group]["layers"].setdefault(round(z,3),[]).append(
                math.degrees(math.atan2(y+(Y-y)*f-cy,x+(X-x)*f-cx))%360)
    if group in ("Fuselage_L","Fuselage_R") and tool in (1,2,3,4):
        r=np.array(layout[group]["rot"])[:3,:3]
        offset=np.array(layout[group]["offset"])
        p0=(np.array([x,y,z])-offset) @ r
        p1=(np.array([X,Y,z])-offset) @ r
        mx,mz=(p0[0]+p1[0])/2,(p0[2]+p1[2])/2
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
    if tool==4 and "wall" in feature.lower():
        for tire in tires.get(group,[]):
            center,r=tire[0],tire[2]
            if (.15<abs(z-center[2])<.55 and
                abs(math.hypot((x+X)/2-center[0],(y+Y)/2-center[1])-r)<.49):
                tire[1]=True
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
def inside(poly,pts):
    hit=np.zeros(len(pts),bool)
    for (x0,y0),(x1,y1) in zip(poly,np.roll(poly,-1,axis=0)):
        if y0!=y1:
            hit^=((y0>pts[:,1])!=(y1>pts[:,1]))&(pts[:,0]<x0+(pts[:,1]-y0)*(x1-x0)/(y1-y0))
    return hit


def mullion_ok(record):
    return record["segments"]>=2 and len(record["layers"])>=2
def score_feature(f,samples,foot,segs_by_layer,suppress=False):
    rows={}
    for s in samples:
        rows.setdefault(s[0],[]).append(s)
    for layer,ss in rows.items():
        segs=np.array(segs_by_layer.get((f["group"],layer),[]),float).reshape(-1,4)
        if suppress and len(segs):
            # Negative control: drop this feature's own extrusion (0.05 mm
            # pieces inside its footprint); neighbours' paths stay.
            n=np.maximum(1,np.ceil(np.hypot(segs[:,2]-segs[:,0],segs[:,3]-segs[:,1])/.05)).astype(int)
            idx=np.repeat(np.arange(len(segs)),n)
            k=np.concatenate([np.arange(m) for m in n])
            a,b=segs[idx,:2],segs[idx,2:]
            t0,t1=(k/n[idx])[:,None],((k+1)/n[idx])[:,None]
            segs=np.hstack([a+(b-a)*t0,a+(b-a)*t1])
            mid=(segs[:,:2]+segs[:,2:])/2
            drop=np.zeros(len(segs),bool)
            for poly in foot[layer]:
                drop|=inside(poly,mid)
            segs=segs[~drop]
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
    return dict(group=f["group"],feature=f["feature"],samples=len(samples),
                coverage=round(covered/max(1,len(samples)),3),layers=layers)
gear_report=[score_feature(f,f["samples"],f["foot"],gear_segs,SUPPRESS) for f in gear_feats]
baseline_report=None
if BASELINE:
    # The new features' windows (this geometry) against the baseline build's
    # alloy gear paths, placed with the baseline's own plate layout: each must
    # score below the 0.6 coverage gate, i.e. the gate sees the new detail.
    base_layout=json.loads((BASELINE/"slice/layout.json").read_text())
    new=[f for f in gear_feats if (f["group"],f["feature"]) in NEW_FEATURES]
    base_segs={}
    for group,feature,tool,z,w,x,y,X,Y,e in paths(BASELINE,{base_layout[f["group"]]["plate"] for f in gear_feats}):
        if tool==3 and (group or "").startswith("Gear_") and feature and \
                not feature.startswith(("Support","Custom","Prime tower")):
            base_segs.setdefault((group,round(z,2)),[]).append((x,y,X,Y))
    baseline_report=[]
    for f in new:
        samples,foot=feature_rows(f,base_layout)
        r=score_feature(f,samples,foot,base_segs)
        r["baseline"]=str(BASELINE)
        baseline_report.append(r)
        print("BASELINE:",r["group"],r["feature"],r["coverage"],len(r["layers"]),"layers",r["samples"],"samples")
    if len(baseline_report)!=len(NEW_FEATURES&want) or any(not r["samples"] for r in baseline_report):
        raise ValueError(f"baseline run scored {len(baseline_report)} new features: {baseline_report}")
    alive=[r for r in baseline_report if r["coverage"]>=.6]
    if alive:
        raise ValueError(f"New gear features already pass in the baseline G-code {BASELINE}: {alive}")
    # Mapping check: the pre-existing features must still be found in the
    # baseline paths, otherwise the scores above prove nothing.
    ref=[score_feature(f,*feature_rows(f,base_layout),base_segs) for f in gear_feats
         if (f["group"],f["feature"]) not in NEW_FEATURES]
    lost=[(r["group"],r["feature"],r["coverage"]) for r in ref if r["coverage"]<.6]
    if not ref or lost:
        raise ValueError(f"Baseline mapping check: existing gear features not found in {BASELINE}: {lost}")
    print(f"BASELINE: mapping check {len(ref)} existing features found, min coverage {min(r['coverage'] for r in ref)}")
    baseline_report.append(dict(mapping_check_existing_features=len(ref),min_coverage=min(r["coverage"] for r in ref)))
# Cockpit gates on the deposited paths (aircraft frame), split into <=0.05 mm
# pieces as in the gear control; geometry from build.py's "cockpit" export.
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
    alive=[r for r in gear_report if r["coverage"]>=.6]
    for r in gear_report:
        print("SUPPRESSED:",r["group"],r["feature"],r["coverage"],len(r["layers"]),"layers")
    if alive or len(gear_report)!=gear_need or any(not r["samples"] for r in gear_report):
        raise ValueError(f"Gear feature gate passes with the feature's own paths removed: {alive} "
                         f"({len(gear_report)} of {gear_need} features scored)")
    alive=[k for k,r in mullions.items() if mullion_ok(r)]
    if alive or not mullions:
        raise ValueError(f"Cockpit post gate passes with its porcelain paths removed: {alive}")
    print(f"NEGATIVE CONTROL OK: all {len(gear_report)} gear features and {len(mullions)} cockpit mullions "
          f"fail when their own paths are removed; {len(controls)} posts narrowed to 0.40 mm fail the 3D gate; "
          f"6 cockpit posts, 6 panes and 2 sill strips failed their controls above")
    sys.exit(0)
weak=[r for r in gear_report if r["coverage"]<.6 or not r["samples"] or
      (r["group"]=="Gear_Nose" and len(r["layers"])<4) or
      (r["feature"]=="Torque link pin boss" and len(r["layers"])<3)]
if weak:
    raise ValueError(f"Gear features lost in G-code: {weak}")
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
missing=[(g,c) for g,ls in tires.items() for c,seen,_ in ls if not seen]
if missing:
    raise ValueError(f"Missing tire wall: {missing}")
for g,parts in geo["parts"].items():
    if tools.get(g)!=set(p["slot"] for p in parts):
        raise ValueError(f"Material discrepancy: {g} {tools.get(g)}")
if any(g.startswith(("Fuselage","Wing_","Engine_","Stand")) for g in support):
    raise ValueError(f"Support under a mating host: {support}")
if any(not r[-1] for ls in ink.values() for r in ls):
    raise ValueError(f"Lost exposed detail: {[r[0] for ls in ink.values() for r in ls if not r[-1]]}")
detail={"gear_features":gear_report}
for g,hs in hubs.items():
    if any(h["segments"]<3 for h in hs):
        raise ValueError(f"{g}: hub inlay lost in G-code: {hs}")
detail["hubs"]={g:[h["segments"] for h in hs] for g,hs in hubs.items()}
# Hub cones: the bed-face hubs keep their recess clear of every path (bead
# width included, supports too) on the first layers.
def hub_clearance(c,segs):
    s=np.array(segs,float).reshape(-1,5)
    if not len(s):
        return 9.
    a,d=s[:,:2],s[:,2:4]-s[:,:2]
    L2=(d*d).sum(1)
    t=np.clip(((c-a)*d).sum(1)/np.where(L2>0,L2,1),0,1)
    return float((np.linalg.norm(a+d*t[:,None]-c,axis=1)-s[:,4]/2).min())
bed_hubs=[(g,np.array(h["center"][:2])) for g,hs in hubs.items() for h in hs if h["center"][2]<.5]
if len(bed_hubs)!=9:
    raise ValueError(f"expected 9 bed hubs, found {len(bed_hubs)}")
cone_report=[]
for g,c in bed_hubs:
    for l,floor in (((.2,.08),(.32,.04)) if g!="Gear_Nose" else ((.2,.04),)):
        v=hub_clearance(c,hub_segs.get((g,l),[])+hub_segs.get(("unassigned",l),[]))
        cone_report.append((g,l,round(v,3)))
        if v<floor:
            raise ValueError(f"{g} hub cone filled on layer {l}: clearance {v:.3f} < {floor} (see F6)")
g,c=next((g,c) for g,c in bed_hubs if g!="Gear_Nose")
if hub_clearance(c,hub_segs.get((g,.2),[])+[(c[0]+.21,c[1]-1,c[0]+.21,c[1]+1,.42)])>=.08:
    raise ValueError("cone gate passes with a 0.42 support bead 0.21 from the hub centre")
detail["hub_cones"]=cone_report
# Open bay: no path between the tyres on three planes inboard of the door,
# while the alloy piston shows there; a keel bead injected on 1.16 must fail.
PLANE={.735:1.52,1.095:1.16,1.575:.68}
PISTON={.135:2.12,.015:2.24,-.105:2.36}
def pieces(segs):
    s=np.array(segs,float).reshape(-1,4)
    n=np.maximum(1,np.ceil(np.hypot(*(s[:,2:]-s[:,:2]).T)/.05)).astype(int)
    i=np.repeat(np.arange(len(s)),n)
    t=((np.concatenate([np.arange(m) for m in n]+[[]])+.5)/n[i])[:,None]
    return s[i,:2]+(s[i,2:]-s[i,:2])*t
def bay_hits(g,l,S,extra=()):
    return near(pieces(gear_all.get((g,l),[])+list(extra)),S,.20).any()
bay_report={}
for g in ("Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body"):
    H=[h for h in geo["hubs"] if h[0]==g]
    x,y=np.mean([h[1] for h in H]),np.mean([h[2] for h in H])
    o=np.sign(y)
    for d,l in PLANE.items():
        if plane_layer(g,[x,y+o*d,3.])!=l:
            raise ValueError(f"{g}: bay plane offset {d} is not print layer {l}")
        S=np.array([to_bed(g,[x+dx,y+o*d,zz])[:2] for dx in (-.18,0,.18) for zz in np.arange(2.45,3.96,.15)])
        if bay_hits(g,l,S):
            raise ValueError(f"{g}: gear bay filled on layer {l}")
    ok=0
    for d,l in PISTON.items():
        if plane_layer(g,[x,y+o*d,3.])!=l:
            raise ValueError(f"{g}: piston plane offset {d} is not print layer {l}")
        S=np.array([to_bed(g,[x,y+o*d,zz])[:2] for zz in np.arange(2.6,4.21,.2)])
        ok+=near(pieces(gear_segs.get((g,l),[])),S,.25).mean()>=.8
    if ok<2:
        raise ValueError(f"{g}: piston not visible in the open bay ({ok}/3 layers)")
    a,b=to_bed(g,[x,y+o*1.095,2.45])[:2],to_bed(g,[x,y+o*1.095,3.60])[:2]
    S=np.array([to_bed(g,[x+dx,y+o*1.095,zz])[:2] for dx in (-.18,0,.18) for zz in np.arange(2.45,3.96,.15)])
    if not bay_hits(g,1.16,S,[(*a,*b)]):
        raise ValueError(f"{g}: open-bay gate passes with an injected keel bead")
    bay_report[g]=dict(open_planes=sorted(PLANE.values()),piston_layers=int(ok))
detail["open_bay"]=bay_report
# Gear doors (aircraft-frame STL vertices): the small high body door and the
# raked wing door; the c16 body door and a 5-degree wing door must fail.
def door_ok(wing,v,vol,xl):
    lo,hi=v.min(0),v.max(0)
    sp=hi-lo
    if wing:
        aft=v[v[:,0]>=xl-.5]
        return bool(abs(sp[0]-4.05)<=.05 and abs(lo[2]-4.00)<=.05 and sp[2]>=7.0 and len(aft)
                    and aft[:,2].min()>=7.50 and vol>=10.35)
    return bool(abs(sp[0]-3.13)<=.05 and abs(sp[2]-1.40)<=.05 and lo[2]>=4.60 and vol>=1.75)
def slab(poly,t=.5):
    P=np.array(poly,float)
    area=abs(np.dot(P[:,0],np.roll(P[:,1],-1))-np.dot(P[:,1],np.roll(P[:,0],-1)))/2
    return np.array([(px,yy,pz) for px,pz in P for yy in (0,t)]),area*t
door_report={}
for g in ("Gear_L_Wing","Gear_R_Wing","Gear_L_Body","Gear_R_Body"):
    wing="Wing" in g
    H=[h for h in geo["hubs"] if h[0]==g]
    xl=float(np.mean([h[1] for h in H]))
    door=[p for p in geo["parts"][g] if p.get("feature")=="Gear door"]
    if len(door)!=1:
        raise ValueError(f"{g}: {len(door)} gear doors")
    v=np.fromfile(out/"stl"/door[0]["stl"],dtype,offset=84)["v"].reshape(-1,3).astype(float)
    if not door_ok(wing,v,door[0]["volume_mm3"],xl):
        raise ValueError(f"{g}: gear door shape {np.ptp(v,0).round(3)} z {v[:,2].min():.3f} "
                         f"vol {door[0]['volume_mm3']}")
    dt=float(v[:,2].max())
    if wing:
        ctl=slab([(xl-3.85,4.00),(xl-.45,4.32),(xl+.20,dt),(xl-3.50,dt)])
    else:
        ctl=slab([(xl-1.7,4.05),(xl-1.4,3.75),(xl+1.2,3.75),(xl+1.5,4.05),(xl+1.5,6.09),(xl-1.7,6.09)])
        ctl=(ctl[0],3.4381)
    if door_ok(wing,*ctl,xl):
        raise ValueError(f"{g}: door gate passes its control door")
    door_report[g]=dict(span_mm=np.ptp(v,0).round(3).tolist(),z_min_mm=round(float(v[:,2].min()),3),
                        volume_mm3=door[0]["volume_mm3"])
detail["gear_doors"]=door_report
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
detail["fan_vanes"]={}
for g,f in fans.items():
    per_layer=[]
    for z,angles in sorted(f["layers"].items()):
        a=sorted(angles)
        gaps=[(a[(i+1)%len(a)]-a[i])%360 for i in range(len(a))]
        per_layer.append((z,sum(1 for gap in gaps if gap>8) or 1))
    runs=[(z0,z1) for (z0,c0),(z1,c1) in zip(per_layer,per_layer[1:]) if c0==c1==12 and z1-z0<.2]
    if not runs:
        raise ValueError(f"{g}: no two consecutive layers with 12 separate vanes at r {FAN_R}: {per_layer}")
    detail["fan_vanes"][g]=dict(vane_clusters=12,per_layer=per_layer)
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
def center(names):
    mass=sum(moments[g][0] for g in names)
    cg=np.zeros(3)
    for g in names:
        m=moments[g]
        bed=np.array(m[1:])/m[0]-layout[g]["offset"]
        cg+=np.array(layout[g]["rot"]).T @ bed *m[0]/mass
    return cg
plane=[g for g in moments if g!="Stand"]
metrics={}
if "Stand" in moments and stand:
    cp,cs=center(plane),center(list(moments))
    th=math.radians(stand["pitch_deg"])
    # Aircraft frame -> post frame (z up through the post axis, origin at the pivot).
    to_post=np.array([[math.cos(th),0,math.sin(th)],[0,1,0],[-math.sin(th),0,math.cos(th)]])
    lp,ls=to_post@(cp-stand["pivot"]),to_post@(cs-stand["pivot"])
    offset=float(math.hypot(lp[0],lp[1]))
    a_,b_=stand["base_semi_axes_mm"]
    theta=np.arange(128)*math.tau/128
    base=np.array([a_*np.cos(theta),b_*np.sin(theta)]).T
    edges=np.roll(base,-1,axis=0)-base
    delta=ls[:2]-base
    margin=float(((edges[:,0]*delta[:,1]-edges[:,1]*delta[:,0])/np.linalg.norm(edges,axis=1)).min())
    height=float(ls[2]-stand["base_bottom_mm"])
    mass=json.loads((out/"mass.json").read_text())["objects"]
    grams=sum(mass[g]["total_g"] for g in plane)
    force=grams*.00981
    # Arm bending REPORT: hollow tube (outer r, minus the thinner printed wall
    # stack across the G8 arm sections: outer bead edge to inner bead edge, so
    # bead overlap is not double-counted), lever = arm span + 2 mm placement.
    walls=[]
    for p in checks:
        if p["name"] in ("stand fwd arm","stand aft arm"):
            for neg in (True,False):
                s=sorted((abs(d),w) for d,feat,w in p["wall_crossings"] if (d<0)==neg)
                if s:
                    walls.append((len(s),s[-1][0]-s[0][0]+(s[-1][1]+s[0][1])/2))
    ro=stand["arm_radius_mm"]
    # A side whose loop seam gap happens to sit on the probe line shows one
    # crossing fewer; only complete stacks (the full loop count) are used.
    full=max(n for n,_ in walls)
    nwall,wall=min((s for s in walls if s[0]==full),key=lambda s:s[1])
    ri=max(0.,ro-wall)
    lever=stand["arm_span_mm"]+2
    stress=force/(math.pi*(ro*ro-ri*ri))+force*lever*ro/(math.pi*(ro**4-ri**4)/4)
    tip=math.degrees(math.atan2(margin,height))
    if offset>.5 or margin<25 or tip<35 or mass["Stand"]["total_g"]>18:
        raise ValueError(f"Stand: CG {offset:.2f} mm off the post axis, base margin {margin:.1f} mm, "
                         f"tip {tip:.1f} deg, {mass['Stand']['total_g']} g")
    metrics=dict(aircraft_g=round(grams,2),stand_g=mass["Stand"]["total_g"],pitch_deg=stand["pitch_deg"],
                 aircraft_cg_mm=cp.round(3).tolist(),combined_cg_mm=cs.round(3).tolist(),
                 aircraft_cg_offset_from_post_axis_mm=round(offset,3),
                 base_edge_margin_mm=round(margin,2),combined_cg_height_mm=round(height,2),
                 tip_angle_deg=round(math.degrees(math.atan2(margin,height)),1),
                 arm_static_stress_estimate_MPa=round(stress,4),
                 arm_stress_model=dict(r_outer_mm=ro,r_inner_mm=round(ri,3),walls_per_side=nwall,
                                       wall_mm=round(wall,3),lever_mm=round(lever,2),load_N=round(force,4),
                                       incomplete_sides_excluded=sum(n<full for n,_ in walls)))
    # ---- Stand print checks on the Stand plate's own extrusions ----
    pivot_bed=to_bed("Stand",stand["pivot"])
    def q_of(p):
        # Print/post frame q (q_x, y, q_z) about the pivot; print = q + constant.
        return to_bed("Stand",p)-pivot_bed
    node_q=q_of(stand["node"])
    zs=sorted(stand_segs)
    S={z:np.array(stand_segs[z],float) for z in zs}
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
    # G6(b): printed y-extent of each arm at fixed print heights, on the
    # extrusion component within its axis +-2.3 in q_x (beads rasterised at
    # their full line width at 0.05 mm, so no centreline adjustment is added).
    PXA=.05
    def arm_section(s,qz):
        qL=q_of(stand["landing"][s])
        ax=node_q[0]+(qz-node_q[2])*(qL[0]-node_q[0])/(qL[2]-node_q[2])
        z=min(zs,key=lambda z:abs(z-.06-(pivot_bed[2]+qz)))
        cx,cy=pivot_bed[0]+ax,pivot_bed[1]+node_q[1]
        seg=S[z]
        seg=seg[(np.minimum(seg[:,0],seg[:,2])<=cx+2.8)&(np.maximum(seg[:,0],seg[:,2])>=cx-2.8)]
        if not len(seg):
            raise ValueError(f"G6(b): no Stand extrusion near the {s} arm at q_z {qz}")
        x0=cx-2.8
        y0=min(seg[:,1].min(),seg[:,3].min())-.5
        shape=(int(5.6/PXA)+1,int((max(seg[:,1].max(),seg[:,3].max())+.5-y0)/PXA)+1)
        img=raster(seg,PXA,x0,y0,shape)
        xc=x0+(np.arange(shape[0])+.5)*PXA
        yc=y0+(np.arange(shape[1])+.5)*PXA
        img&=(np.abs(xc-cx)<=2.3)[:,None]
        lab,nlab=ndimage.label(img,EIGHT)
        if not nlab:
            raise ValueError(f"G6(b): no extrusion within the {s} arm window at q_z {qz}")
        I,J=np.nonzero(lab)
        k=lab[I,J][np.argmin(np.hypot(xc[I]-cx,yc[J]-cy))]
        comp=lab==k
        def extent(m):
            j=np.nonzero(m.any(0))[0]
            return float((j.max()-j.min()+1)*PXA) if len(j) else 0.
        ctl=extent(comp&(np.abs(yc-cy)<=1.4)[None,:])
        return dict(strap=s,q_z=qz,layer_z=z,axis_q_x=round(float(ax),3),
                    y_extent_mm=round(extent(comp),3),diam_2p8_control_mm=round(ctl,3))
    g6b=[arm_section(s,qz) for s,heights in (("F",(-30,-20,-12)),("A",(-30,-20,-14))) for qz in heights]
    thin=[r for r in g6b if r["y_extent_mm"]<3.2]
    if thin:
        raise ValueError(f"G6(b): printed arm thinner than 3.2 mm: {thin}")
    if any(r["diam_2p8_control_mm"]>=3.2 for r in g6b):
        raise ValueError(f"G6(b) passes a 2.8 mm arm (control): {g6b}")
    # G10(c): every extrusion component (8-connected, 0.1 mm px) must rest on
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
        raise ValueError(f"G10(c): {len(new_islands)} unsupported Stand islands in G-code: {new_islands[:10]}")
    # Control: remove the A arm (print x beyond the node) on the 3 layers below
    # the A strap's first printed layer; that layer must then report an island.
    a_low=to_bed("Stand",[stand["a_ramp"]["x0"],0.,stand["apex"]["A"]])[2]
    first=next(i for i,z in enumerate(zs) if z-.06>=a_low)
    cut=set(zs[first-3:first])
    node_x=pivot_bed[0]+node_q[0]
    def drop_a_arm(z,b,img):
        if z in cut:
            img=img.copy()
            img[(X0+(b[0]+np.arange(img.shape[0])+.5)*PXI)>node_x,:]=False
        return img
    ctl_islands=islands(zs[first-4:first+2],drop_a_arm)
    if not any(r["layer_z"]==zs[first] and r["print_xy"][0]>node_x for r in ctl_islands):
        raise ValueError(f"G10(c) control: removing the A arm under the A strap leaves no island: {ctl_islands}")
    metrics["print"]=dict(arm_y_extent=g6b,islands=dict(layers=len(zs),new_islands=0,
                          control=dict(removed_layers_z=sorted(cut),a_strap_first_layer_z=zs[first],
                                       islands=ctl_islands)))
    print("STAND PRINT:",f"arm y-extent F {[r['y_extent_mm'] for r in g6b if r['strap']=='F']}",
          f"A {[r['y_extent_mm'] for r in g6b if r['strap']=='A']} (>=3.2; 2.8 control "
          f"{max(r['diam_2p8_control_mm'] for r in g6b)} fails); islands 0 in {len(zs)} layers "
          f"(control: {len(ctl_islands)} at z {sorted({r['layer_z'] for r in ctl_islands})})")
    # ---- G3 hold LP: rigid aircraft on the exported bearing lands, 8-facet
    # friction pyramids, G-code CG and weight (scipy HiGHS). ----
    lands=np.array(stand["lands"],float).reshape(-1,6)
    HP,HM=lands[:,:3],lands[:,3:]/np.linalg.norm(lands[:,3:],axis=1)[:,None]
    if not len(HP) or (HM[:,2]<=0).any():
        raise ValueError("G3: stand lands missing or with outward normals")
    CG,W=cp,grams*9.81e-3
    TIP,NOSE=np.array([126.6,84.4,16.95]),np.array([2.,0,15.])
    def grav(pitch,roll=0.):
        p,r=math.radians(pitch),math.radians(roll)
        return np.array([math.sin(p),math.cos(p)*math.sin(r),-math.cos(p)*math.cos(r)])
    def hold_lp(P,M,loads,mu=0.,var=None,K=8):
        # Contact normal and tangent multipliers balance the loads (force and
        # moment about the CG); var=(dir,point) maximises an extra load there.
        n=len(P)
        A=[np.vstack([M.T,np.cross(P-CG,M).T])]
        if mu:
            a=np.cross(M,np.where(np.abs(M[:,2:3])<.9,[[0,0,1.]],[[1.,0,0]]))
            a/=np.linalg.norm(a,axis=1)[:,None]
            b=np.cross(M,a)
            ang=2*np.pi*np.arange(K)/K
            T=(np.cos(ang)[None,:,None]*a[:,None]+np.sin(ang)[None,:,None]*b[:,None]).reshape(-1,3)
            A.append(np.vstack([T.T,np.cross(np.repeat(P,K,axis=0)-CG,T).T]))
        rhs=np.zeros(6)
        for f,p in loads:
            rhs-=np.r_[f,np.cross(p-CG,f)]
        Aeq=np.hstack(A)
        c=np.zeros(Aeq.shape[1])
        if var is not None:
            f,p=var
            Aeq=np.hstack([Aeq,np.r_[f,np.cross(p-CG,f)][:,None]])
            c=np.r_[c,-1.]
        Aub=bub=None
        if mu:
            i=np.arange(n)
            Aub=sparse.coo_matrix((np.r_[np.full(n,-mu),np.ones(n*K)],
                                   (np.r_[i,np.repeat(i,K)],np.r_[i,n+np.arange(n*K)])),
                                  shape=(n,Aeq.shape[1])).tocsr()
            bub=np.zeros(n)
        bounds=[(0,None)]*Aeq.shape[1]
        if var is not None:
            bounds[-1]=(0,5.)
        r=linprog(c,A_ub=Aub,b_ub=bub,A_eq=Aeq,b_eq=rhs,bounds=bounds,method="highs")
        if var is None:
            return r.status==0
        return -r.fun if r.status==0 else None
    def crit(f,lo,hi,it):
        if not f(lo):
            return None
        for _ in range(it):
            mid=(lo+hi)/2
            lo,hi=(mid,hi) if f(mid) else (lo,mid)
        return round(lo,2)
    def mu_req(P,M):
        g=W*grav(15)
        if hold_lp(P,M,[(g,CG)]):
            return 0.
        if not hold_lp(P,M,[(g,CG)],mu=1.):
            return math.inf
        lo,hi=0.,1.
        for _ in range(9):
            mid=(lo+hi)/2
            lo,hi=(lo,mid) if hold_lp(P,M,[(g,CG)],mu=mid) else (mid,hi)
        return round(hi,3)
    def loads15(P,M,mu):
        g=W*grav(15)
        tips=[hold_lp(P,M,[(g,CG)],mu=mu,var=(grav(15),TIP*np.array([1,s,1]))) for s in (1,-1)]
        return tips,hold_lp(P,M,[(g,CG)],mu=mu,var=(np.array([0,1.,0]),NOSE))
    def rnd(v,k=4):
        return None if v is None else (v if isinstance(v,str) or math.isinf(v) else round(v,k))
    asb_mu=mu_req(HP,HM)
    asb_tips,asb_nose=loads15(HP,HM,.15)
    sb=np.array(stand["setback"],int)
    sb_mu=mu_req(HP[sb],HM[sb])
    sb_tips,sb_nose=loads15(HP[sb],HM[sb],.15)
    y5=np.abs(HP[:,1])<=5
    ctl_mu=mu_req(HP[y5],HM[y5])
    if ctl_mu<=.10:
        raise ValueError(f"G3 control: lands |y|<=5 ({y5.sum()}) still hold at mu {ctl_mu}")
    fails=[]
    if asb_mu>.10:
        fails.append(f"as-built mu_req {asb_mu} > 0.10")
    if any(t is None or t<.065 for t in asb_tips):
        fails.append(f"as-built tips {asb_tips} < 0.065 N")
    # Nose lateral is gated at 0.11 N on the build's exact skin normals (c18 G3
    # ruling; the 0.12 N estimate came from smoothed probe normals and no strap
    # footprint changes it). The physical nose-nudge check confirms it.
    if asb_nose is None or asb_nose<.11:
        fails.append(f"as-built nose lateral {asb_nose} < 0.11 N")
    if sb_mu>.15:
        fails.append(f"setback mu_req {sb_mu} > 0.15")
    if any(t is None or t<.055 for t in sb_tips):
        fails.append(f"setback tips {sb_tips} < 0.055 N")
    hold=dict(lands=len(HP),cg_mm=CG.round(3).tolist(),weight_N=round(W,4),
              as_built=dict(mu_req_15deg=rnd(asb_mu,3),tips_N_mu015=[rnd(t) for t in asb_tips],
                            nose_lateral_N_mu015=rnd(asb_nose)),
              setback=dict(lands=len(sb),mu_req_15deg=rnd(sb_mu,3),tips_N_mu015=[rnd(t) for t in sb_tips],
                           nose_lateral_N_mu015=rnd(sb_nose)),
              control_abs_y_le_5=dict(lands=int(y5.sum()),mu_req_15deg=rnd(ctl_mu,3),fails=True))
    # REPORTS (not gated).
    hold["frictionless_pitch_deg"]=crit(lambda t:hold_lp(HP,HM,[(W*grav(t),CG)]),0,60,12)
    for mu in (.15,.30):
        hold[f"critical_pitch_deg_mu{mu:.2f}"]=crit(lambda t:hold_lp(HP,HM,[(W*grav(t),CG)],mu=mu),0,80,12)
        hold[f"roll_off_deg_mu{mu:.2f}"]=crit(lambda r:hold_lp(HP,HM,[(W*grav(15,r),CG)],mu=mu),0,89,12)
    onF=(HP[:,0]>=stand["straps"]["F"]["x"][0]-1e-6)&(HP[:,0]<=stand["straps"]["F"]["x"][1]+1e-6)
    area={}
    for s,m in (("F",onF),("A",~onF)):
        xs=np.unique(HP[m,0].round(4))
        ys=np.unique(HP[m,1].round(4))
        dx=float(np.diff(xs).min()) if len(xs)>1 else 0.
        dy=float(np.diff(ys).min()) if len(ys)>1 else 0.
        area[s]=dict(lands=int(m.sum()),plan_area_mm2=round(m.sum()*dx*dy,2),pitch_mm=[round(dx,3),round(dy,3)])
    hold["land_area"]=area
    nl=lambda mu:hold_lp(HP,HM,[(W*grav(15),CG)],mu=mu,var=(np.array([0,1.,0]),NOSE))
    for mu in (.20,.30):
        hold[f"nose_lateral_N_mu{mu:.2f}"]=rnd(nl(mu))
    lo,hi=.15,1.
    if (nl(hi) or 0)<.12:
        hold["mu_for_nose_lateral_0p12N"]=None
    else:
        for _ in range(10):
            mid=(lo+hi)/2
            lo,hi=(lo,mid) if (nl(mid) or 0)>=.12 else (mid,hi)
        hold["mu_for_nose_lateral_0p12N"]=round(hi,3)
    # +-0.12 sensitivity: one group of lands raised 0.12 in z, the aircraft
    # re-seated by a linearised 4-DOF LP (drop along world-up U plus small
    # rotations about the CG; horizontal position held by friction) minimising
    # CG height; active lands are those within 0.02 of contact.
    U=np.array([-math.sin(th),0,math.cos(th)])
    Aseat=np.c_[(HM*U).sum(1),np.cross(HP-CG,HM)]
    port=HP[:,1]<0
    sens=[]
    for name,sel in (("F +0.12",onF),("A +0.12",~onF),("port +0.12",port),("starboard +0.12",~port),
                     ("F-port & A-starboard +0.12",onF==port),("F-starboard & A-port +0.12",onF!=port)):
        delta=np.where(sel,.12,0.)
        r=linprog([1.,0,0,0],A_ub=-Aseat,b_ub=-delta*HM[:,2],bounds=[(None,None)]*4,method="highs")
        rec=dict(case=name)
        if r.status!=0:
            rec["seat"]={2:"infeasible",3:"unbounded"}.get(r.status,r.message)
        else:
            act=(Aseat*r.x).sum(1)-delta*HM[:,2]<=.02
            m=mu_req(HP[act],HM[act])
            rec.update(seat="ok",cg_rise_mm=round(float(r.x[0]),4),rotation_mrad=(r.x[1:]*1e3).round(3).tolist(),
                       active_F=int((act&onF).sum()),active_A=int((act&~onF).sum()),
                       mu_req_15deg="infeasible (>1)" if math.isinf(m) else m)
        sens.append(rec)
    hold["sensitivity_0p12"]=sens
    metrics["hold"]=hold
    print("STAND HOLD:",f"as-built mu_req {asb_mu} (<=0.10), tips {rnd(asb_tips[0])}/{rnd(asb_tips[1])} N (>=0.065), "
          f"nose lateral {rnd(asb_nose)} N (>=0.11; mu0.20 {hold['nose_lateral_N_mu0.20']}, mu0.30 "
          f"{hold['nose_lateral_N_mu0.30']}, 0.12 N at mu {hold['mu_for_nose_lateral_0p12N']}); setback mu_req {sb_mu} (<=0.15), tips "
          f"{rnd(sb_tips[0])}/{rnd(sb_tips[1])} N (>=0.055); control |y|<=5 mu_req {ctl_mu} fails; "
          f"pitch frictionless {hold['frictionless_pitch_deg']}, mu0.15 {hold['critical_pitch_deg_mu0.15']}, "
          f"mu0.30 {hold['critical_pitch_deg_mu0.30']} deg; roll-off mu0.15 {hold['roll_off_deg_mu0.15']} deg; "
          f"sensitivity mu_req {[s.get('mu_req_15deg',s['seat']) for s in sens]}")
    if fails:
        raise ValueError(f"G3 hold LP fails: {fails}")
report=dict(structural_sections=checks,tires_with_distinct_dark_wall=sum(map(len,tires.values())),
            tools={k:sorted(v) for k,v in tools.items()},exposed_details=[r[0] for ls in ink.values() for r in ls],
            glazing=glazing_report,section_fits=fits,support_segments=support,stand=metrics,details=detail)
if baseline_report is not None:
    report["baseline_new_features"]=baseline_report
(out/"paths.json").write_text(json.dumps(report,indent=2)+"\n")
print("PATHS:",[(p["name"],len(p["wall_crossings"])) for p in checks],report["tires_with_distinct_dark_wall"],"tires")
print("DETAILS:",{g:(w["windows"],w["runs"]) for g,w in detail["windows"].items()},
      {g:v["vane_clusters"] for g,v in detail["fan_vanes"].items()},
      sum(d["with_walls"] for d in detail["grooves"]),"/",sum(d["probes"] for d in detail["grooves"]),"groove probes")
print("STAND:",{k:v for k,v in metrics.items() if k not in ("hold","print")})
print("GEAR:",[(r["group"][5:],r["feature"],r["coverage"],len(r["layers"])) for r in gear_report])
print("CONES:",cone_report)
print("BAY:",bay_report,"DOORS:",door_report)
print("STRIP:",strip_report)
