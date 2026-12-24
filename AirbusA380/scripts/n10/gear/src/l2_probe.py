#!/usr/bin/env python3
"""N9, read-only packed P1 audit: arc-aware bead capsules and frozen fit rays."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import translate

OFF=np.array([25.7949691,25.7949691])
DZ=6.62016534
P=math.sqrt(.5)
ROT=np.array([[P,-P],[P,P]])
SITES={"NLG":(20.356,0,15.9,3.5,20.3999),"BR":(147.9,10.528,8.256,3.5,148.),
       "BL":(147.9,-10.528,8.256,3.5,148.)}
WINDOWS={"NLG":(20.356,0,8),"BR":(147.9,10.528,4.2),"BL":(147.9,-10.528,4.2),
         "peg_old":(95.5,0,4),"peg":(137.9,0,7)}
NUM=re.compile(r"([XYZEIJPR])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))")
PREFIX=re.compile(r"^(G0?[0123]|G9[012]|M8[23])(?: |$)")
AUX=("support","brim","skirt","tower","purge","custom","flush","raft")
THRESH=.020


def arc(start,end,v,sgn):
    if "R" in v:
        raise ValueError("unhandled R-form extrusion arc")
    c=start+np.array([v.get("I",0),v.get("J",0)])
    a,b=start-c,end-c
    r=float(np.linalg.norm(a))
    if r<1e-10: return np.vstack([start,end])
    ta,tb=math.atan2(a[1],a[0]),math.atan2(b[1],b[0])
    da=sgn*((sgn*(tb-ta))%(2*math.pi))
    if np.linalg.norm(start-end)<1e-8: da=sgn*2*math.pi
    # Linearization chord error <= 0.00005 mm, including very small arcs.
    n=max(1,int(math.ceil(abs(da)/min(.12,2*math.acos(max(-1,1-.00005/r))))))
    tt=np.linspace(ta,ta+da,n+1)
    points=c+r*np.stack([np.cos(tt),np.sin(tt)],axis=1)
    points[0],points[-1]=start,end
    return points


def read(path,legacy=False,plate=1,bed_windows=None,stopz=17.):
    with zipfile.ZipFile(path) as z:
        raw=z.read(f"Metadata/plate_{plate}.gcode")
    groups=defaultdict(list); layers=[]
    x=np.zeros(2); tool=0; h=.12; w=.42; role=""; zh=0.; L=-1
    abs_xy=True; rel_e=True; E=0.; seq=Counter()
    for line_no,ln in enumerate(raw.decode().splitlines(),1):
        if not legacy: ln=ln.strip()
        if ln.startswith(";"):
            if ln.startswith("; Z_HEIGHT:"):
                zh=float(ln.split(":")[1]); L+=1
                if zh>stopz: break
                layers.append([zh+(DZ if bed_windows is None else 0.),h])
            elif ln.startswith("; LAYER_HEIGHT:"):
                h=float(ln.split(":")[1]); layers[L][1]=h
            elif ln.startswith("; FEATURE:"): role=ln.split(":",1)[1].strip()
            elif ln.startswith("; LINE_WIDTH:"): w=float(ln.split(":")[1])
            continue
        if ln.rstrip() in ("T0","T1","T2","T3"): tool=int(ln[1]); continue
        m=PREFIX.match(ln)
        if not m: continue
        cmd=m[1]
        if cmd in ("M82","M83"):
            rel_e=cmd=="M83"; continue
        if cmd in ("G90","G91"):
            abs_xy=cmd=="G90"; continue
        v={k:float(n) for k,n in NUM.findall(ln.split(";",1)[0])}
        if cmd=="G92":
            if "E" in v: E=v["E"]
            if not legacy:
                for j,k in enumerate("XY"):
                    if k in v: x[j]=v[k]
            continue
        arc_cmd=cmd[-1] in "23"
        if legacy and arc_cmd: continue
        nxt=np.array([v.get(k,x[j] if abs_xy else 0.) for j,k in enumerate("XY")])
        if not abs_xy: nxt=nxt+x
        e=v.get("E",0.) if rel_e or legacy else v.get("E",E)-E
        if "E" in v and not rel_e: E=v["E"]
        if L>=0 and e>0 and (np.any(x!=nxt) or (arc_cmd and ("I" in v or "J" in v))):
            if not any(k in role.lower() for k in AUX):
                frame=lambda p:p if bed_windows is not None else (p-OFF)@ROT
                ends=frame(np.stack([x,nxt]))
                for site,(cx,cy,r) in (bed_windows or WINDOWS).items():
                    # Generous arc bounding: an I/J circle can pass a box
                    # even when both endpoint positions are outside it.
                    ex=max(0.,2*math.hypot(v.get("I",0),v.get("J",0))) if arc_cmd else 0.
                    ok=np.all(ends.max(0)+ex>=[cx-r-1,cy-r-1]) and np.all(ends.min(0)-ex<=[cx+r+1,cy+r+1])
                    if not ok: continue
                    pts=frame(arc(x,nxt,v,1 if cmd[-1]=="3" else -1)) if arc_cmd else ends
                    seq[site,cmd]+=1
                    groups[site,L,tool].append((pts,w,role,cmd,line_no))
        x=nxt
    return groups,np.array(layers),hashlib.sha256(raw).hexdigest(),seq


def geom(rows,quad=8):
    if not rows: return Polygon()
    return sh.union_all(sh.buffer(np.array([LineString(r[0]) for r in rows],object),[r[1]/2 for r in rows],quad_segs=quad))


def select_radial(d):
    return {k:[r for r in rows if np.any(np.linalg.norm(r[0][[0,-1]]-WINDOWS[k[0]][:2],axis=1)<WINDOWS[k[0]][2]+1)]
            for k,rows in d.items() if k==("NLG",74,0)}


def source_diagnostic(path,legacy,aware,legacy_xor):
    with zipfile.ZipFile(path) as z:
        raw=z.read("Metadata/plate_1.gcode").decode().splitlines()
    gr=aware.get(("NLG",74,0),[])
    old={r[4]:r for r in legacy.get(("NLG",74,0),[])}
    new={r[4]:r for r in aware.get(("NLG",74,0),[])}
    cut=box(12.356,-8,28.356,8)
    ret=[]
    for k in old.keys()|new.keys():
        a,b=old.get(k),new.get(k)
        if a is not None and b is not None and np.array_equal(a[0],b[0]): continue
        ga,gb=[geom([r]) if r is not None else Polygon() for r in (a,b)]
        delta=sh.intersection(sh.symmetric_difference(ga,gb),cut).area
        if delta>.003:
            ret.append(dict(line=k,role=(b or a)[2],local_xor=delta,old=None if a is None else a[0].tolist(),
                aware=None if b is None else b[0].tolist(),gcode=raw[k-8:k+1]))
    points=[p["centroid"] for p in legacy_xor["N7_only"]["parts"][:3]]
    witness=[]
    for pos in points:
        p=Point(pos)
        cover=[]
        for r in gr:
            if not geom([r]).covers(p): continue
            k=r[4]
            cover.append(dict(line=k,role=r[2],ends=r[0][[0,-1]].tolist(),width=r[1],
                radii=np.linalg.norm(r[0][[0,-1]]-WINDOWS["NLG"][:2],axis=1).tolist(),
                gcode=raw[k-2:k],old_present=k in old))
        witness.append(dict(xy=pos,covering_paths=cover))
    return dict(feature_witnesses=witness,modal_path_differences=sorted(ret,key=lambda d:-d["local_xor"])[:12])


def cache_area(p):
    with np.load(p) as x:
        ok=(x["layer"]==74)&(x["tool"]==0)
        p0,p1,w,role=[x[k][ok] for k in ("p0","p1","w","feat")]
        names=x["feats"]
    win=np.array([20.356,0.])
    ok=((np.linalg.norm(p0-win,axis=1)<9)|(np.linalg.norm(p1-win,axis=1)<9)) & \
        np.array([not any(k in str(names[i]).lower() for k in AUX) for i in role])
    return sh.intersection(sh.union_all(sh.buffer(sh.linestrings(np.stack([p0[ok],p1[ok]],axis=1)),w[ok]/2)),
                           box(12.356,-8,28.356,8)).area


def area74(A,B):
    out={}
    cut=box(12.356,-8,28.356,8)
    a,b=[sh.intersection(geom(d.get(("NLG",74,0),[])),cut) for d in (A,B)]
    diffs=[sh.difference(a,b),sh.difference(b,a)]
    for tag,g in zip(("N7_only","F1_only"),diffs):
        parts=sorted((p for p in sh.get_parts(g) if p.area>1e-7),key=lambda p:-p.area)
        out[tag]=dict(area=g.area,bounds=g.bounds,parts=[
            dict(area=p.area,bounds=p.bounds,centroid=(p.centroid.x,p.centroid.y)) for p in parts[:10]])
    out.update(areas=[a.area,b.area],delta=b.area-a.area,xor=sum(g.area for g in diffs))
    # Canonical, direction-independent source comparison for whole contours.
    def key(r):
        a=tuple(tuple(round(float(z),6) for z in q) for q in r[0])
        return (min(a,a[::-1]),round(r[1],6),r[2],r[3])
    ar,br=[d.get(("NLG",74,0),[]) for d in (A,B)]
    ca,cb=[Counter(key(v) for v in rows) for rows in (ar,br)]
    for name,rows,d in (("N7",ar,ca-cb),("F1",br,cb-ca)):
        out[name+"_paths"]=dict(n=len(rows),role_counts=dict(Counter(r[2] for r in rows)),nonmatching=sum(d.values()),
            nearby_delta_source=[dict(line=r[4],cmd=r[3],role=r[2],width=r[1],ends=r[0][[0,-1]].tolist())
                for r in rows if key(r) in d][:35])
    return out


def solid(d,site,L):
    return geom([r for t in range(4) for r in d.get((site,L,t),[])])


def ray(gs,ls,start,vec,tmax):
    """First ray stock entry on exact bead XY union and Z slabs."""
    starts=[]
    for j,g in gs.items():
        if g.is_empty: continue
        z,h=ls[j]; vz=vec[2]
        if abs(vz)<1e-10:
            if not z-h+1e-8<start[2]<=z+1e-8: continue
            a,b=0.,tmax
        else:
            a,b=sorted(((z-h-start[2])/vz,(z-start[2])/vz))
            a,b=max(0.,a),min(tmax,b)
            if b-a<=1e-10: continue
        v=vec[:2]; p=start[:2]
        if v@v<1e-14:
            if sh.covers(g,Point(p)): starts.append(a)
        else:
            seg=LineString([p+a*v,p+b*v])
            if not sh.intersects(g,seg): continue
            c=sh.get_coordinates(sh.intersection(g,seg))
            if len(c): starts.append(float(np.min((c-p)@v/(v@v))))
    return min(starts,default=np.nan)


def lookup_wall(g,z,xy,dir,tmax=5.):
    return ray({0:g},np.array([[z+.05,.10]]),np.r_[xy,z],np.r_[dir,0.],tmax)


def fmt(values,ids):
    a,b=np.asarray(values).T
    keep=np.isfinite(a)&np.isfinite(b)
    if not keep.any(): return dict(paired=0,n=len(a))
    dd=np.where(keep,abs(a-b),-1)
    j=int(np.argmax(dd))
    def span(v): return [float(v[keep].min()),float(np.median(v[keep])),float(v[keep].max())]
    delta=b[keep]-a[keep]
    return dict(n=len(a),paired=int(keep.sum()),missing_on_N7=int((~np.isfinite(a)).sum()),
        missing_on_F1=int((~np.isfinite(b)).sum()),one_missing=int((np.isfinite(a)^np.isfinite(b)).sum()),
        N7_min_median_max=span(a),F1_min_median_max=span(b),max_abs_delta=float(dd[j]),
        beyond_0p020=int((abs(delta)>THRESH+1e-10).sum()),signed_delta_min_median_max=span(b-a),
        worst=dict(witness=ids[j],N7=float(a[j]),F1=float(b[j])))


def p4stock(n7,meta):
    p4=meta/"kit21/p4gates"
    layout=json.loads((p4/"p4-u11b-reopened/layout.json").read_text())
    units=json.loads((meta/"units/units.json").read_text())
    gj=json.loads((p4/"gjoint/gjoint.json").read_text())["res"]
    maps={site:(units[("N" if site=="NLG" else site)+"-stand"],layout[("N" if site=="NLG" else site)+"-stand"],
                gj[("N" if site=="NLG" else site)+"-stand"]) for site in SITES}
    windows={site:(loc["offset"][0],loc["offset"][1],5.) for site,(_,loc,_) in maps.items()}
    d,ls,sha,_=read(n7,plate=4,bed_windows=windows,stopz=22.)
    assert sha.startswith("f0eaf62e"),sha
    return maps,d,ls,sha


def shoulder_probe(site,xy,za,zb,land,p4):
    maps,d,ls,sha=p4
    unit,loc,gj=maps[site]
    pm=np.array(unit["print_M"])
    shift=np.array([*gj["recentre"],0.])
    mat,off=pm[:3,:3],pm[:3,3]+loc["offset"]-pm[:3,:3]@shift
    v=mat@[0.,0.,-1.]
    base=land+.42
    oo=np.c_[xy,np.full(len(xy),base)]@mat.T+off
    lo,hi=np.min(oo[:,2])+v[2]*1.09,np.max(oo[:,2])
    ii=np.flatnonzero((ls[:,0]>=lo)&(ls[:,0]-ls[:,1]<=hi))
    gs={j:geom(d.get((site,j,0),[])) for j in ii}
    for g in gs.values(): sh.prepare(g)
    zh=np.array([base-ray(gs,ls,o,v,1.09) for o in oo])
    projected= np.isfinite(zh)&(zh<base-.002)&(zh>land-.66)
    # First bearing onset along the nominal insertion direction, for shoulder
    # top stock below its search ceiling. No P4 change / re-centring in F1.
    paired=projected&np.isfinite(za)&np.isfinite(zb)
    ga,gb=(za-zh)[paired],(zb-zh)[paired]
    org=xy[paired]
    step=.025
    grid=dict(
        p4_sha256=sha,xy_shift=shift[:2].tolist(),archived_seat=gj["seat"]["dz"],
        bilateral_projected_cols=int(paired.sum()), differing_host_coverage=int((projected&(np.isfinite(za)^np.isfinite(zb))).sum()),
        bearing_offsets=fmt(np.c_[ga,gb],org.tolist()))
    for tag,Z in (("N7",za),("F1",zb)):
        live=projected&np.isfinite(Z)
        q,z,pos,u=(Z-zh)[live],Z[live],xy[live],zh[live]
        ii=np.argsort(q); j=ii[0]; n=int(math.ceil(.02/step**2))
        grid[tag]=dict(first_stop=float(q[j]),stop_0p020_mm2=float(q[ii[n-1]]),xy=pos[j].tolist(),
                       unit_z=float(u[j]),host_z=float(z[j]),
                       within_0p005_mm2=float((q<=q[j]+.005).sum()*step**2))
    return grid


def gears(A,B,ls,p4=None):
    out={}
    for site,(cx,cy,land,depth,xc) in SITES.items():
        ii=np.flatnonzero((ls[:,0]>=land-.55)&(ls[:,0]-ls[:,1]<=land+depth+.48))
        ag,bg=[{j:solid(D,site,j) for j in ii} for D in (A,B)]
        for g in [*ag.values(),*bg.values()]: sh.prepare(g)
        rows=[]; ids=[]
        for j in ii:
            top,h=ls[j]; zm=top-h/2
            if not land+.28<=zm<=land+depth-.22: continue
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                w=.70 if dx==0 else .90
                if p4:
                    section=p4[0][site][2]["tenon"]
                    wx,wy=section if isinstance(section,list) else (section["wx"],section["wy"])
                    w=(wy if dx else wx)/2-.2
                for q in np.linspace(-w,w,15):
                    c=np.array([xc-q*dy,cy+q*dx]); v=[dx,dy]
                    a,b=[lookup_wall(g[j],zm,c,v) for g in (ag,bg)]
                    rows.append((a,b)); ids.append([int(j),float(zm),c.tolist(),v])
        # Freeze the host land mask from N7: only the reference annulus
        # whose first upward hit is on the nominal flat shoulder land.
        xy=np.array([(xc+x,cy+y) for x in np.arange(-2.2,2.201,.025) for y in np.arange(-2.2,2.201,.025)])
        take=(np.linalg.norm(xy-[cx,cy],axis=1)>=.6)&(np.linalg.norm(xy-[cx,cy],axis=1)<=2.2)
        xy=xy[take]
        n=len(xy)
        def land_height(gs):
            z=np.full(n,np.nan)
            for j,g in gs.items():
                lo=ls[j,0]-ls[j,1]
                if land-.55<=lo<=land+.47:
                    sel=np.isnan(z)&sh.contains_xy(g,*xy.T)
                    z[sel]=lo
            return z
        za,zb=[land_height(g) for g in (ag,bg)]
        hit=np.abs(za-land)<=.145
        bands=dict(wall=fmt(rows,ids),land_body_z=fmt(np.c_[za[hit],zb[hit]],xy[hit].tolist()),
                   land_signed_offset_from_CAD=fmt(np.c_[za[hit]-land,zb[hit]-land],xy[hit].tolist()),
                   land_CAD_z=land,land_pitch_mm=.025)
        if p4:
            bands["frozen_p4_shoulder"]=shoulder_probe(site,xy,za,zb,land,p4)
        if site=="NLG":
            j,zm,c,v=next(row for row,ab in zip(ids,rows) if row[3]==[1,0] and abs(row[2][1])<1e-8 and all(np.isfinite(ab)) and ab[0]>.4)
            a,b=[lookup_wall(g[j],zm,c,v) for g in (ag,bg)]
            hit_x=c[0]+a
            original=ag[j]
            patch=sh.intersection(original,box(hit_x-.012,c[1]-.12,hit_x+.14,c[1]+.12))
            mutant=sh.union(original,translate(patch,xoff=-.05))
            f=lookup_wall(mutant,zm,c,v)
            bands["control"]=dict(layer=j,body_z=zm,ray_origin=c,direction=v,clip_bounds=patch.bounds,
                N7=a,F1_pristine=b,N7_perturbed=f,delta=abs(f-a),passes=bool(abs(f-a)<=THRESH))
        out[site]=bands
    return out


def peg(A,B,ls,stand,ids_file):
    d=json.loads(stand.read_text()); M=np.linalg.inv(d["D15"])
    zl,zh=d["shoulder_z_head"],d["roof_z_head"]
    K=1.45460; xc=95.5*K
    tr=lambda p:(M@np.r_[p,1.])[:3]
    sg=lambda v:M[:3,:3]@v
    expected=set(json.loads(ids_file.read_text())["ids"])
    ii=np.flatnonzero((ls[:,0]>3.3)&(ls[:,0]-ls[:,1]<17.25))
    ag,bg=[{j:solid(D,"peg",j) for j in ii} for D in (A,B)]
    for g in [*ag.values(),*bg.values()]: sh.prepare(g)
    offsets=([(0,y*K,s,0) for y in (-.7,.3,.7) for s in (-1,1)]+
             [(x*K,0,0,s) for x in (-1.9,-1.,.5,1.9) for s in (-1,1)]+[(1.9*K,-.6*K,2**-.5,-2**-.5)])
    rays=[]
    for z in np.arange(zl+1.05,zh-.72+1e-6,.12):
        for x,y,dx,dy in offsets:
            rays.append((tr([xc+x,y,z]),sg([dx,dy,0.])))
    assert len(rays)==1125
    sel=[(i,o,v) for i,(o,v) in enumerate(rays) if i in expected]
    vals=[]; names=[]
    for i,o,v in sel:
        vals.append([ray(g,ls,o,v,7*K) for g in (ag,bg)])
        names.append([i,o.tolist(),v.tolist()])
    # Stand contact is on the shoulder annulus in the head frame, not at
    # (95.5,0) in unscaled aircraft-body XY. Preserve baseline bearing rays.
    section=Polygon(np.array([[-3.1,-1.58],[2.25,-1.58],[3.1,-.73],[3.1,1.58],[-3.1,1.58]])*K)
    xy=[(x,y) for x in np.arange(-5.65,5.651,.10) for y in np.arange(-3.45,3.451,.10)
        if .025<=section.distance(Point(x,y))<=.95]
    lv=[]; li=[]
    for x,y in xy:
        o=tr([xc+x,y,zl-1.6]); v=sg([0.,0.,1.])
        l=[ray(g,ls,o,v,3.2)-1.6 for g in (ag,bg)]
        if np.isfinite(l[0]) and abs(l[0])<=1.: lv.append(l); li.append([xc+x,y])
    rv=[]; ri=[]
    for x in np.arange(-3.5,3.51,.25):
        for y in np.arange(-1.65,1.66,.25):
            if not section.buffer(-.4).covers(Point(x,y)): continue
            o=tr([xc+x,y,zh-1.8]); v=sg([0.,0.,1.])
            l=[ray(g,ls,o,v,3.6)-1.8 for g in (ag,bg)]
            if np.isfinite(l[0]): rv.append(l); ri.append([xc+x,y])
    return dict(centre_at_shoulder_body=tr([xc,0,zl]).tolist(),shoulder_head=zl,roof_head=zh,
                wall=fmt(vals,names),land_offset_head_z=fmt(lv,li),roof_offset_head_z=fmt(rv,ri))


def refine(A,B,ls,result):
    out={}
    for site in ("BR","peg"):
        if site=="BR":
            j,z,xy,dir=result["gear"][site]["wall"]["worst"]["witness"]
            o,v,ii=np.r_[xy,z],np.r_[dir,0.],[j]
        else:
            i,o,v=result["peg"]["wall"]["worst"]["witness"]
            o,v=np.array(o),np.array(v)
            lo,hi=sorted((o[2],(o+v*5)[2]))
            ii=np.flatnonzero((ls[:,0]>=lo)&(ls[:,0]-ls[:,1]<=hi))
        out[site]={}
        for quad in (8,16,32,64,128):
            ds=[]
            for d in (A,B):
                gs={j:geom([r for t in range(4) for r in d.get((site,j,t),[])],quad) for j in ii}
                ds.append(ray(gs,ls,o,v,5.))
            out[site][quad]=dict(distances=ds,delta=ds[1]-ds[0])
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("n7","f1","stand","peg_ids","output"): p.add_argument(arg,type=Path)
    p.add_argument("--diagnostic-only",action="store_true")
    p.add_argument("--builder-caches",nargs=2,type=Path)
    p.add_argument("--u11b",type=Path,help="frozen P4 layout/gear metadata, optional")
    a=p.parse_args()
    A,ls,ha,sa=read(a.n7); B,lt,hb,sb=read(a.f1)
    assert np.array_equal(ls,lt)
    Al,*_=read(a.n7,True); Bl,*_=read(a.f1,True)
    Ar,Br,Alr,Blr=map(select_radial,(A,B,Al,Bl))
    result=dict(p1_sha256=[ha,hb],layer74_body_slab=[ls[74,0]-ls[74,1],ls[74,0]],threshold_mm=THRESH,
        area74_legacy=area74(Alr,Blr),area74_arc_aware=area74(A,B),
        area74_modal_only_fix=area74(Ar,Br),area74_window_only_fix=area74(Al,Bl),
        arcs_by_roi=[{str(k):v for k,v in s.items() if k[1] in ("G2","G3")} for s in (sa,sb)])
    result["source_paths"]=[source_diagnostic(a.n7,Alr,A,result["area74_legacy"]),
                            source_diagnostic(a.f1,Blr,B,result["area74_legacy"])]
    if a.builder_caches:
        cache=[cache_area(f) for f in a.builder_caches]
        result["builder_cache_L74"]=dict(areas=cache,delta=cache[1]-cache[0])
    a.output.write_text(json.dumps(result,indent=2))
    print("L74",[(k,result[k]["areas"],result[k]["delta"],result[k]["xor"]) for k in ("area74_legacy","area74_arc_aware")],flush=True)
    if not a.diagnostic_only:
        p4=p4stock(a.n7,a.u11b) if a.u11b else None
        result["gear"]=gears(A,B,ls,p4)
        a.output.write_text(json.dumps(result,indent=2))
        result["peg"]=peg(A,B,ls,a.stand,a.peg_ids)
        result["L2_delta_mm"]={}
        for site,r in result["gear"].items():
            tests=[r["wall"]["max_abs_delta"]]
            if p4:
                w=r["frozen_p4_shoulder"]
                tests.extend(abs(w["F1"][k]-w["N7"][k]) for k in ("first_stop","stop_0p020_mm2"))
                if w["differing_host_coverage"]: tests.append(float("inf"))
            else:
                tests.append(r["land_body_z"]["max_abs_delta"])
            result["L2_delta_mm"][site]=max(tests) if not r["wall"]["one_missing"] else float("inf")
        pp=result["peg"]
        keys=("wall","land_offset_head_z","roof_offset_head_z")
        result["L2_delta_mm"]["peg"]=max(pp[k]["max_abs_delta"] if not pp[k]["one_missing"] else float("inf") for k in keys)
        if pp["wall"]["missing_on_N7"] or pp["wall"]["missing_on_F1"]:
            result["L2_delta_mm"]["peg"]=float("inf")
        result["L2_pass"]=max(result["L2_delta_mm"].values())<=THRESH
        result["borderline_capsule_refinement"]=refine(A,B,ls,result)
        a.output.write_text(json.dumps(result,indent=2))
        print("Fits and control saved.",flush=True)


if __name__=="__main__": main()
