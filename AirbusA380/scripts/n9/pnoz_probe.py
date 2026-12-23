#!/usr/bin/env python3
"""P-NOZ read-only forensic audit of packed P1; all lengths in mm, body frame."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box
from l2_probe import arc, NUM, PREFIX, AUX

P1="Metadata/plate_1.gcode"
P=math.sqrt(.5)
ROT=np.array([[P,-P],[P,P]])


def parse(file,registration_file=None):
    with zipfile.ZipFile(file) as z:
        raw=z.read(P1)
        item=re.search(r'<item [^>]+transform="([^"]+)"',z.read("3D/3dmodel.model").decode())
    if item is None and registration_file is not None:
        with zipfile.ZipFile(registration_file) as z:
            if z.read(P1)!=raw:
                raise ValueError("registration source does not have identical packed P1 bytes")
            item=re.search(r'<item [^>]+transform="([^"]+)"',z.read("3D/3dmodel.model").decode())
    reg=np.array(item[1].split(),float)
    if not np.allclose(reg[:9],np.eye(3).ravel()): raise ValueError(f"unhandled registration {reg}")
    xyoff=reg[9:11]; zoff=reg[11]
    h=.12; w=.42; xy=np.zeros(2); E=0.; t=0; L=-1; abs_xy=True; rel_e=True
    zt=0.; f=0.; role=""; out=defaultdict(list); layers={}
    zlo,zhi=31.35,34.68
    for k,line in enumerate(raw.decode().splitlines(),1):
        line=line.strip()
        if line.startswith(";"):
            if line.startswith("; Z_HEIGHT:"):
                zt=float(line.split(":")[1])-zoff; L+=1
                if zt>zhi: break
                if zt>=zlo: layers[L]=[zt,h]
            elif line.startswith("; LAYER_HEIGHT:"):
                h=float(line.split(":")[1])
                if L in layers: layers[L][1]=h
            elif line.startswith("; LINE_WIDTH:"): w=float(line.split(":")[1])
            elif line.startswith("; FEATURE:"): role=line.split(":",1)[1].strip()
            continue
        if re.fullmatch("T[0-3]",line): t=int(line[1]); continue
        m=PREFIX.match(line)
        if not m: continue
        cmd=m[1]
        if cmd in ("M82","M83"): rel_e=cmd=="M83"; continue
        if cmd in ("G90","G91"): abs_xy=cmd=="G90"; continue
        stripped=line.split(";",1)[0]
        v={a:float(b) for a,b in NUM.findall(stripped)}
        if cmd=="G92":
            if "E" in v: E=v["E"]
            for j,a in enumerate("XY"):
                if a in v: xy[j]=v[a]
            continue
        ff=re.search(r"\bF([.\d]+)",stripped)
        if ff: f=float(ff[1])
        nxt=np.array([v.get(a,xy[j] if abs_xy else 0.) for j,a in enumerate("XY")])
        if not abs_xy: nxt=nxt+xy
        e=v.get("E",0.) if rel_e else v.get("E",E)-E
        if "E" in v and not rel_e: E=v["E"]
        if L in layers and e>0 and (np.any(nxt!=xy) or cmd[-1] in "23"):
            if cmd[-1] in "23": path=arc(xy,nxt,v,1 if cmd[-1]=="3" else -1)
            else: path=np.stack((xy,nxt))
            path=(path-xyoff)@ROT
            if not (path[:,0].max()<277.5 or path[:,0].min()>283.8 or path[:,1].min()>4 or path[:,1].max()<-4):
                length=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
                if length>0:
                    ew=e*(math.pi*1.75**2/4)/length/h+(1-math.pi/4)*h
                    out[L].append(dict(line=k,raw=line,tool=t,role=role,width=w,eflow_width=ew,speed=f/60,
                                       path=path.tolist(),h=h,aux=any(a in role.lower() for a in AUX)))
        xy=nxt
    return out,layers,hashlib.sha256(raw).hexdigest(),reg.tolist()


def intervals(geom,x,y0=-4.,y1=4.):
    if geom.is_empty: return []
    inter=sh.intersection(geom,LineString([(x,y0),(x,y1)]))
    out=[]
    for part in sh.get_parts(inter):
        if part.geom_type=="LineString" and part.length>1e-8:
            ys=sh.get_coordinates(part)[:,1]
            out.append((float(ys.min()),float(ys.max())))
    return sorted(out)


def section(beads,union,x,yi,yo,side):
    if side>0: bounds=[0.,4.]; clip=[yi,yo+.3]
    else: bounds=[-4.,0.]; clip=[-yo-.3,-yi]
    u=intervals(union,x,*bounds)
    gd=intervals(union,x,*clip)
    lst=[]
    for r,g in beads:
        cuts=intervals(g,x,*bounds)
        if not cuts: continue
        path=LineString(r["path"])
        hit=sh.intersection(path,LineString([(x,-4),(x,4)]))
        if hit.is_empty:
            near=sh.shortest_line(path,LineString([(x,-4),(x,4)]))
            yc=float(sh.get_coordinates(near)[0,1]); cap=True
        else:
            yc=float(sh.get_coordinates(hit)[:,1].mean()); cap=False
        lst.append(dict(**{k:r[k] for k in ("line","raw","tool","role","width","eflow_width","speed","aux","path")},
                        yc=yc,cap=cap,intervals=cuts))
    return dict(x=float(x),union=u,full=sum(b-a for a,b in u),ruled_union=gd,ruled=sum(b-a for a,b in gd),beads=lst)


def separated_controls(row):
    s=row["-1"]["station"]
    assert len(s["beads"])==1 and not s["beads"][0]["cap"]
    a=s["beads"][0]
    path=LineString(a["path"])
    g=sh.buffer(path,a["width"]/2,quad_segs=48)
    window=box(281.85,-4,282.05,0)
    thin=sh.union(sh.difference(g,window),sh.intersection(sh.buffer(path,.15,quad_segs=48),window))
    clipped=sh.intersection(g,box(281,-4,282.30,0))
    lo,hi=-row["cad_outer"]-.3,-row["cad_inner"]
    out={}
    for k,q in (("as_is",g),("narrow_only_inside_281p85_to_282p05",thin),("outlet_only_clip_after_282p30",clipped)):
        out[k]=[sum(b-a for a,b in intervals(q,x,lo,hi)) for x in (281.95,282.40)]
    return dict(z=row["zm"],signed_side=-1,stations=[281.95,282.40],stock_readings=out)


def audit(args):
    rows,layers,sha,reg=parse(args.plate)
    X0=args.xe+.05; X1=args.exit-.05
    gg=np.arange(X0,X1+1e-9,.05)
    xx=np.unique(np.r_[gg,np.arange(X0,X1+1e-9,.005),args.station])
    out=dict(sha=sha,reg=reg,ro=args.od/2,ri=args.id/2,xe=args.xe,exit=args.exit,station=args.station,
             quad_segments=args.quad,layers=[])
    bore=[]; gapmax=(0,None)
    for L,(zt,h) in layers.items():
        zm=zt-h/2; dz=zm-33.; zo=abs(dz)
        current=rows.get(L,[])
        bs=[(r,sh.buffer(LineString(r["path"]),r["width"]/2,quad_segs=args.quad)) for r in current if not r["aux"]]
        g=sh.union_all([b for _,b in bs]) if bs else Polygon()
        allg=sh.union_all([g,*[sh.buffer(LineString(r["path"]),r["width"]/2,quad_segs=args.quad) for r in current if r["aux"]]])
        yo=math.sqrt(max((args.od/2)**2-dz*dz,0))
        yi=math.sqrt(max((args.id/2)**2-dz*dz,0))
        inside=bool(zo<=args.od/2-.21)
        if zo<.65:
            by=math.sqrt(.65**2-dz**2)
            intg=sh.intersection(allg,box(args.floor+.05,-by,args.exit,by))
            if not intg.is_empty:
                bore.append(dict(z=zm,y_required=by,xy_area=intg.area,bounds=intg.bounds))
        if not (31.7-1e-6<=zm<=34.3+1e-6): continue
        rec=dict(layer=L,zm=zm,zt=zt,h=h,cad_inner=yi,cad_outer=yo,cad_side=yo-yi,ruled_layer=inside)
        for side in (-1,1):
            lo,hi=(yi,yo+.3) if side>0 else (-yo-.3,-yi)
            grid_min=min(gg,key=lambda x:sum(b-a for a,b in intervals(g,x,lo,hi)))
            dense_min=min(xx,key=lambda x:sum(b-a for a,b in intervals(g,x,lo,hi)))
            rec[str(side)]=dict(station=section(bs,g,args.station,yi,yo,side),
                grid_min=section(bs,g,grid_min,yi,yo,side),dense_min=section(bs,g,dense_min,yi,yo,side))
        if inside:
            w=box(X0,-yo,X1,yo)
            if yi: w=sh.difference(w,box(X0,-yi,X1,yi))
            gap=sh.difference(w,g)
            # Match the binding gate's 0.005 mm erosion (diameter in 0.010 mm steps).
            gaps=[]
            for p in sh.get_parts(gap):
                if p.is_empty or p.area<1e-12: continue
                r=0.
                for rr in np.arange(.005,.6,.005):
                    if sh.buffer(p,-rr).is_empty: break
                    r=rr
                if r:
                    inc=sh.maximum_inscribed_circle(p,tolerance=.00015)
                    gaps.append(dict(diameter_rounded_down=2*r,diameter=2*inc.length,bounds=p.bounds,
                        area=p.area,centre=sh.get_coordinates(inc)[0].tolist()))
            rec["gaps"]=sorted(gaps,key=lambda p:-p["diameter_rounded_down"])
            if gaps:
                q=rec["gaps"][0]
                if q["diameter_rounded_down"]>gapmax[0]: gapmax=(q["diameter_rounded_down"],dict(z=zm,**q))
        out["layers"].append(rec)
    out["bore130_hits"]=bore
    out["max_ring_gap"]=gapmax
    out["grid_wall_min"]=min(( (row[s]["grid_min"]["ruled"],row["zm"],s,row[s]["grid_min"]["x"])
                               for row in out["layers"] if row["ruled_layer"] for s in ("-1","1")),default=None)
    out["dense_wall_min"]=min(( (row[s]["dense_min"]["ruled"],row["zm"],s,row[s]["dense_min"]["x"])
                                for row in out["layers"] if row["ruled_layer"] for s in ("-1","1")),default=None)
    if sha.startswith("c4ae8e63") and args.station==281.95:
        out["separated_controls"]=separated_controls(next(r for r in out["layers"] if 33.039<r["zm"]<33.041))
    args.output.write_text(json.dumps(out,indent=2))
    print(json.dumps({k:out[k] for k in ("sha","grid_wall_min","dense_wall_min","max_ring_gap","bore130_hits")}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plate",type=Path); p.add_argument("output",type=Path)
    p.add_argument("--od",type=float,default=2.60); p.add_argument("--id",type=float,default=1.60)
    p.add_argument("--station",type=float,default=281.95); p.add_argument("--exit",type=float,default=282.45)
    p.add_argument("--xe",type=float,default=281.40); p.add_argument("--floor",type=float,default=280.20)
    p.add_argument("--quad",type=int,default=48)
    audit(p.parse_args())
