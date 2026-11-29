"""Probe model extrusion (not a shaded mesh) in the final, named P2S project."""
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np


out=Path(sys.argv[1])
layout=json.loads((out/"slice/layout.json").read_text())
geo=json.loads((out/"geometry.json").read_text())
root=ET.parse(out/"slice/Metadata/slice_info.config")
ids={o.get("identify_id"):o.get("name") for o in root.findall(".//object")}
moves=re.compile(r"([XYZEIJ])(-?(?:\d+(?:\.\d*)?|\.\d+))")


def paths():
    for path in sorted((out/"slice/Metadata").glob("plate_*.gcode")):
        x=y=z=0.
        width=.42
        obj=feature=None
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


def to_bed(name,point):
    p=layout[name]
    return np.einsum("ji,i->j",np.array(p["rot"]),point)+p["offset"]


def section(name,group,center,axis,radius):
    x,y,z=to_bed(group,center)
    return dict(name=name,group=group,center=tuple(map(float,(x,y,z))),axis=axis,radius=radius)


probes=[section("wing tongue","Wing_R",[79.6,16,13.75],"y",3),
        section("inboard pylon neck","Engine_R_In",[90.9,34.247,13.3],"y",2.4),
        section("outboard pylon neck","Engine_R_Out",[112,60.286,14.55],"y",2.4),
        section("main gear oleo","Gear_R_Wing",[88.2,15.567,8.5],"x",2.2),
        section("nose gear oleo","Gear_Nose",[21.935,0,6],"x",2.2)]
by_group={}
fitprobes=[]
for j in geo["joints"]:
    axis="y" if j["part"].startswith("Engine") else "x"
    k=1 if axis=="y" else 0
    for role,group,width in (("male",j["part"],j["key"][k]),("socket",j["host"],j["opening"][k])):
        center=j["center"][:]
        if group=="Fuselage":
            group+=("_L" if center[1]<0 else "_R")
            if center[1]==0:
                center[1]=.5
        p=section(j["part"]+" "+role,group,center,axis,width/2+.75)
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
def center_bounds(pts):
    # Bounds of the strip beside the sagittal seam, where the windshield centre
    # post and the anti-glare panel face each other.
    v=pts.reshape(-1,3)
    v=v[np.abs(v[:,1])<.6]
    return [float(v[:,0].min()),float(v[:,0].max()),float(v[:,2].min()),float(v[:,2].max())] if len(v) else None
detail_slots={"Flight deck glazing":(4,),"Upper deck light":(4,),"Anti-glare panel":(4,),
              "Upper deck door perimeter":(3,),"White cheatline":(1,),"Dark upper band":(4,),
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
                          center_bounds_mm=center_bounds(pts),
                          segments=0,layers=set(),centerline_segments=0,
                          centerline_layers=set(),centerline_min_abs_y_mm=None,
                          max_line_width_mm=0.)
for group in ("Fuselage_L","Fuselage_R"):
    for feature,count in (("Flight deck glazing",3),("Upper deck light",3),
                          ("Anti-glare panel",1),("White cheatline",1),("Dark upper band",1),
                          ("Fin stripe",4),("Fin ring",1),("Upper deck door perimeter",int(group=="Fuselage_R"))):
        actual=sum(d["group"]==group and d["feature"]==feature for d in glazing.values())
        if actual!=count:
            raise ValueError(f"{group} has {actual} {feature} bodies; expected {count}")
mullions={}
panel_gaps={}
for group in ("Fuselage_L","Fuselage_R"):
    panes=sorted((d for d in glazing.values()
                  if d["group"]==group and d["feature"]=="Flight deck glazing"),
                 key=lambda d:d["bounds_mm"][0])
    panel=next(d for d in glazing.values()
               if d["group"]==group and d["feature"]=="Anti-glare panel")
    pc,wc=panel["center_bounds_mm"],panes[0]["center_bounds_mm"]
    gap=wc[0]-pc[1]
    if gap<.5:
        raise ValueError(f"{group} anti-glare panel is too close to the front pane: {gap:.3f} mm")
    # The frame climbs the nose between the panel's aft edge and the pane sill.
    panel_gaps[group]=dict(group=group,gap_mm=gap,x=[pc[1],wc[0]],
                           z=[min(pc[3],wc[2])-.3,max(pc[3],wc[2])+.3],
                           segments=0,layers=set())
    for i,(a,b) in enumerate(zip(panes,panes[1:]),1):
        gap=b["bounds_mm"][0]-a["bounds_mm"][1]
        if gap<.50:
            raise ValueError(f"{group} cockpit mullion is too narrow in the mesh: {gap:.3f} mm")
        key=f"{group}:cockpit-mullion:{i}"
        mullions[key]=dict(group=group,mesh_gap_mm=gap,
                           x=[a["bounds_mm"][1],b["bounds_mm"][0]],
                           z=[max(a["bounds_mm"][2],b["bounds_mm"][2]),
                              min(a["bounds_mm"][3],b["bounds_mm"][3])],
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
for name,x,y,seat,nose in (("Gear_Nose",21.935,0,8.1,True),
                           ("Gear_L_Wing",88.2,-15.567,11.75,False),("Gear_R_Wing",88.2,15.567,11.75,False),
                           ("Gear_L_Body",96.9,-5.435,7.9,False),("Gear_R_Body",96.9,5.435,7.9,False)):
    for ax in ([x] if nose else [x-2.04,x+2.04]):
        for side in (-1,1):
            yc=y+side*(1.12 if nose else 1.36)
            center=to_bed(name,[ax,yc,1.44 if nose else 1.8])
            # A count must belong to this wheel's axial slab, not its neighbor's.
            tires.setdefault(name,[]).append([center.tolist(),False])
for group,feature,tool,z,w,x,y,X,Y,e in paths():
    if feature and feature.startswith("Support"):
        support[group or "unassigned"]=support.get(group or "unassigned",0)+1
        continue
    if not feature or feature.startswith(("Support","Custom","Prime tower")):
        continue
    tools.setdefault(group,set()).add(tool)
    if group in ("Fuselage_L","Fuselage_R") and tool in (1,2,3,4):
        r=np.array(layout[group]["rot"])[:3,:3]
        offset=np.array(layout[group]["offset"])
        p0=(np.array([x,y,z])-offset) @ r
        p1=(np.array([X,Y,z])-offset) @ r
        mx,mz=(p0[0]+p1[0])/2,(p0[2]+p1[2])/2
        for detail in glazing.values():
            if detail["group"]!=group or detail["slot"]!=tool:
                continue
            x0,x1,z0,z1=detail["bounds_mm"]
            if x0+.08<=mx<=x1-.08 and z0+.08<=mz<=z1-.08:
                detail["segments"]+=1
                detail["layers"].add(round(z,3))
                detail["max_line_width_mm"]=max(detail["max_line_width_mm"],w)
                if detail["feature"]=="Anti-glare panel":
                    distance=abs((p0[1]+p1[1])/2)
                    prior=detail["centerline_min_abs_y_mm"]
                    detail["centerline_min_abs_y_mm"]=distance if prior is None else min(prior,distance)
                    if distance<.6:
                        detail["centerline_segments"]+=1
                        detail["centerline_layers"].add(round(z,3))
        if group in ("Fuselage_L","Fuselage_R") and tool==1 and \
                feature in ("Outer wall","Overhang wall"):
            for gap in mullions.values():
                if gap["group"]==group and gap["x"][0]+.04<=mx<=gap["x"][1]-.04 and \
                        gap["z"][0]+.04<=mz<=gap["z"][1]-.04:
                    gap["segments"]+=1
                    gap["layers"].add(round(z,3))
            gap=panel_gaps[group]
            if gap["x"][0]+.04<=mx<=gap["x"][1]-.04 and \
                    gap["z"][0]+.04<=mz<=gap["z"][1]-.04:
                gap["segments"]+=1
                gap["layers"].add(round(z,3))
    m=moments.setdefault(group,[0.,0.,0.,0.])
    m[0]+=e
    m[1]+=e*(x+X)/2
    m[2]+=e*(y+Y)/2
    m[3]+=e*(z-(.10 if z<.21 else .06))
    if tool==4 and "wall" in feature.lower():
        for tire in tires.get(group,[]):
            center=tire[0]
            r=1.44 if group=="Gear_Nose" else 1.80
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
        u,v,U,V,pu,pv=(x,y,X,Y,px,py) if p["axis"]=="y" else (y,x,Y,X,py,px)
        if min(u,U)<=pu<max(u,U):
            d=v+(V-v)*(pu-u)/(U-u)-pv
            if abs(d)<p["radius"]:
                p["layers"].setdefault(z,[]).append([round(d,3),feature,round(w,3)])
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
    fits.setdefault(p["joint"],{})[p["role"]]=dict(edges_mm=interval,plate_axis=p["axis"],layer_mm=h)
for j,f in fits.items():
    a,b=f["male"]["edges_mm"]
    c,d=f["socket"]["edges_mm"]
    f["section_clearance_per_side_mm"]=round(((d-c)-(b-a))/2,3)
    if f["section_clearance_per_side_mm"]<=.10:
        raise ValueError(f"{j} lacks printed clearance: {f}")
missing=[(g,c) for g,ls in tires.items() for c,seen in ls if not seen]
if missing:
    raise ValueError(f"Missing tire wall: {missing}")
for g,parts in geo["parts"].items():
    if tools.get(g)!=set(p["slot"] for p in parts):
        raise ValueError(f"Material discrepancy: {g} {tools.get(g)}")
if any(g.startswith(("Fuselage","Wing_","Engine_","Stand")) for g in support):
    raise ValueError(f"Support under a mating host: {support}")
if any(not r[-1] for ls in ink.values() for r in ls):
    raise ValueError(f"Lost exposed detail: {[r[0] for ls in ink.values() for r in ls if not r[-1]]}")
glazing_report={}
for group in ("Fuselage_L","Fuselage_R"):
    glazing_report[group]={}
    for feature in ("Flight deck glazing","Upper deck light","Anti-glare panel",
                    "Upper deck door perimeter","White cheatline","Dark upper band","Fin stripe","Fin ring"):
        parts=sorted((d for d in glazing.values()
                      if d["group"]==group and d["feature"]==feature),
                     key=lambda d:d["bounds_mm"][0])
        for part in parts:
            min_segments=8 if part["slot"]==4 else 2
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
            part.pop("center_bounds_mm",None)
            part["max_line_width_mm"]=round(part["max_line_width_mm"],3)
        if feature=="Flight deck glazing":
            gaps=[]
            for a,b in zip(parts,parts[1:]):
                gap=b["bounds_mm"][0]-a["bounds_mm"][1]
                record=mullions[f"{group}:cockpit-mullion:{len(gaps)+1}"]
                if record["segments"]<2 or len(record["layers"])<2:
                    raise ValueError(f"{group} cockpit mullion has no continuous porcelain toolpath: {record}")
                gaps.append(dict(mesh_gap_mm=round(gap,3),
                                 porcelain_wall_segments=record["segments"],
                                 layers=len(record["layers"])))
            glazing_report[group]["cockpit_mullions"]=gaps
        glazing_report[group][feature]=parts
    gap=panel_gaps[group]
    if gap["segments"]<2 or len(gap["layers"])<2:
        raise ValueError(f"{group} lacks a sliced porcelain frame between anti-glare panel and front pane: {gap}")
    gap["layers"]=len(gap["layers"])
    gap["gap_mm"]=round(gap["gap_mm"],3)
    gap["x"]=[round(v,3) for v in gap["x"]]
    gap["z"]=[round(v,3) for v in gap["z"]]
    glazing_report[group]["anti_glare_front_pane_frame"]=gap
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
if "Stand" in moments:
    cp,cs=center(plane),center(list(moments))
    theta=np.arange(64)*math.tau/64
    base=np.array([96+39.4*np.cos(theta),20*np.sin(theta)]).T
    edges=np.roll(base,-1,axis=0)-base
    delta=cs[:2]-base
    margins=(edges[:,0]*delta[:,1]-edges[:,1]*delta[:,0])/np.linalg.norm(edges,axis=1)
    margin=float(margins.min())
    rear=float((cp[0]-73)/43)
    mass=json.loads((out/"mass.json").read_text())["objects"]
    grams=sum(mass[g]["total_g"] for g in plane)
    force=grams*.00981*max(rear,1-rear)
    # Conservative hollow elliptical post: only a 1 mm outer shell carries load.
    area=math.pi*(2.7*3.25-1.7*2.25)
    inertia=math.pi*(3.25*2.7**3-2.25*1.7**3)/4
    stress=force/area+force*6.5*2.7/inertia
    if not (0<rear<1 and margin>2 and abs(cp[1])+2<4.63):
        raise ValueError("Insufficient cradle or tip margin")
    metrics=dict(aircraft_g=round(grams,2),stand_g=mass["Stand"]["total_g"],
                 aircraft_cg_mm=cp.round(3).tolist(),combined_cg_mm=cs.round(3).tolist(),
                 rear_load_fraction=round(rear,3),base_edge_margin_mm=round(margin,2),
                 margin_with_2mm_uncertainty=round(margin-2,2),tip_angle_deg=round(math.degrees(math.atan2(margin,cs[2]+12)),1),
                 neck_static_stress_estimate_MPa=round(stress,4))
report=dict(structural_sections=checks,tires_with_distinct_dark_wall=sum(map(len,tires.values())),
            tools={k:sorted(v) for k,v in tools.items()},exposed_details=[r[0] for ls in ink.values() for r in ls],
            glazing=glazing_report,section_fits=fits,support_segments=support,stand=metrics)
(out/"paths.json").write_text(json.dumps(report,indent=2)+"\n")
print("PATHS:",[(p["name"],len(p["wall_crossings"])) for p in checks],report["tires_with_distinct_dark_wall"],"tires")
