#!/usr/bin/env python3
"""Reconstruct mating key clearance and insertion from packed fore/wing/leg stock."""
import argparse
import json
import zipfile
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely as sh
from shapely import affinity as af
from n10_val_deposit import is_aux,moves,gear_plate
from n10_val_skin import bounds
from n10_val_cg import objects, register
from n10_val_bearing import solid


def extract(kit,plate,frames):
    with zipfile.ZipFile(kit) as f:raw=f.read(f"Metadata/plate_{plate}.gcode")
    dyn={}
    for k,(R,T,center,w) in frames.items():
        ad=int(np.argmax(abs(R[2])))
        ax=[j for j in range(3) if j!=ad]
        body=np.array([center+np.array(b) for b in (
            [-w,-w,-w],[-w,w,-w],[w,-w,-w],[w,w,-w],[-w,-w,w],[-w,w,w],[w,-w,w],[w,w,w])])
        m=body@R.T+T
        dyn[k]=(R,T,ad,ax,m.min(0)-.5,m.max(0)+.5)
    C=defaultdict(lambda:defaultdict(list));S=defaultdict(lambda:defaultdict(list))
    for _,obj,z,h,role,tool,w,e,pts in moves(raw):
        aux=is_aux(role)
        if aux and b"support" not in role.lower():continue
        lb,hb=pts.min(0),pts.max(0)
        for k,(R,T,ad,ax,lo,hi) in dyn.items():
            if z<lo[2] or z-h>hi[2] or np.any(lb>hi[:2]) or np.any(hb<lo[:2]):continue
            zs=sorted((np.array([z-h,z])-T[2])*R[2,ad])
            Q=np.c_[pts,np.full(len(pts),z)]
            Q=((Q-T)@R)[:,ax]
            cap=sh.buffer(sh.LineString(Q),w/2,quad_segs=18)
            (S if aux else C)[k][tuple(zs)].append(cap)
    join=lambda D:{k:{zz:sh.union_all(g) for zz,g in X.items()} for k,X in D.items()}
    return join(C),join(S)


def resection(C,z,ad,ctr):
    if ad==2:
        return next((g for (lo,hi),g in C.items() if lo-1e-8<=z<hi-1e-8),sh.GeometryCollection())
    # Wing sliced edge-on. Z line on each X/Z stock plane gives the actual X
    # runs; give those runs their printed Y slab thickness in body XY.
    R=[]
    for (lo,hi),g in C.items():
        s=g.intersection(sh.LineString([(ctr[0]-4,z),(ctr[0]+4,z)]))
        R.extend(sh.box(p.bounds[0],lo,p.bounds[2],hi) for p in sh.get_parts(s) if p.length>1e-6)
    return sh.union_all(R)


def comp(g,c,r=3.0):
    S=sh.box(c[0]-r,c[1]-r,c[0]+r,c[1]+r).difference(g)
    return next((h for h in sh.get_parts(S) if h.covers(sh.Point(c))),sh.Polygon())


def clean(p,c):
    q=sh.get_parts(p)
    q=[x for x in q if x.geom_type=="Polygon" and x.convex_hull.covers(sh.Point(c))]
    return sh.Polygon(max(q,key=lambda x:x.area).exterior) if q else sh.Polygon()


def evalkey(P,C,center,lands,rot=None):
    center=tuple(center)
    def pos(r):
        if rot=="180":return af.rotate(r,180,origin=center)
        if rot=="wrong-hand":return af.scale(r,1,-1,origin=center)
        return r
    def dist(r,c):
        if c.is_empty:return dict(overlap=None)
        out=r.difference(c)
        pts=sh.get_coordinates(out)
        if not len(pts):return dict(overlap=0.,gap=r.boundary.distance(c.boundary))
        d=sh.distance(sh.points(pts),c)
        k=np.argmax(d)
        return dict(overlap=float(d[k]),xy=pts[k].tolist(),overlap_area=out.area)
    res=[]
    for z,leg in P:
        g=pos(leg)
        for zz,rr in C:
            if zz<lands[0] or zz>lands[1]:continue
            if rot is None and (z-zz>.065 or zz-z>.065):continue
            r=dist(g,rr)
            res.append(dict(z=zz,leg_z=z,**r))
    return [r for r in res if r["overlap"] is not None]


def main(a):
    p={r["name"]:r for r in json.loads((a.gear/"parts.json").read_text())["parts"] if r["plate"]=="G1W"}
    E=gear_plate(a.kit,5,p,a.gear/"sliced.3mf",1)[1]
    deps=json.loads(a.sockets.read_text())["sockets"]
    F,T=bounds(a.fore,"fore")
    Rf={};Rw={};src=np.load(a.base)
    wing=objects(a.wings)
    for k in ("BR","BL","N","WR","WL"):
        t=deps[k];cx=(np.array(t["profile_bounds"])[:2]+np.array(t["profile_bounds"])[2:])/2
        land=(19.875 if k=="N" else p[k+"-leg-upper"]["info"]["land"])
        spot=np.r_[cx,(land+t["roof_z"])/2]
        if k.startswith("W"):
            part="Wing-"+k[1]
            e,R,U=register(wing[part],src[part])
            Rw[k]=(R.T,U,spot,4.)
        else:Rf[k]=(F.T,T,spot,4.0)
    a0,S0=extract(a.kit,1,Rf)
    a1,S1=extract(a.kit,3,Rw)
    out={}
    for k,(R,T,c,_) in (Rf|Rw).items():
        d=deps[k];nm="N-leg" if k=="N" else k+"-leg-upper"
        M=np.asarray(p[nm]["maps"]["fixed"]);land=19.875 if k=="N" else p[nm]["info"]["land"]
        xyz=c.copy()
        C=(a0|a1)[k];S=(S0|S1).get(k,{})
        cad=sh.Polygon(d["profile_xy"])
        ad=int(np.argmax(abs(R[2])));top=d["roof_z"]
        tol=(land+.23,top-.24)
        zspan=np.arange(land,top+.13,.03)
        caps={}
        for zz in zspan:
            host=resection(C,zz,ad,xyz)
            caps[zz]=comp(host,xyz[:2],3.0)
        P=[]
        for (z,h),g in solid(E[nm]).items():
            gz=M[2,3]+z-h/2
            if gz<land+.23:continue
            q=clean(af.affine_transform(g,(M[0,0],M[0,1],M[1,0],M[1,1],M[0,3],M[1,3])),xyz[:2])
            if not q.is_empty:P.append((gz,q))
        # Match profile bounds and measured printed cavity centre separately:
        # the keyed chamfer is part of the footprint, not its centroid.
        use=[(z,r) for z,r in caps.items() if tol[0]<z<tol[1] and not r.is_empty and r.area<12]
        bb=np.median([r.bounds for z,r in use],axis=0)
        fixed=np.array([(bb[0]+bb[2])/2,(bb[1]+bb[3])/2])
        clr=evalkey(P,use,fixed,tol)
        key_results={lab:evalkey(P,use,fixed,tol,lab) for lab in ("wrong-hand","180")}
        key={lab:max(rs,key=lambda r:r["overlap"]) for lab,rs in key_results.items()}
        key_stable={lab:min([max((r["overlap"] for r in vals if r["z"]==z),default=0.) for z,r in use])
                    for lab,vals in key_results.items()}
        colliding=[r for r in clr if r["overlap"]>1e-4]
        mins=min((r["gap"] for r in clr if "gap" in r),default=None)
        male=np.median([q.bounds for z,q in P if z<top-.3],axis=0)
        support=[];inside_support={}
        for z in zspan:
            sg=resection(S,z,ad,xyz)
            v=sg.intersection(cad)
            if v.area>.001:
                inside_support[round(z,3)]=v
                pt=v.representative_point()
                support.append(dict(z=z,area=v.area,at=[pt.x,pt.y,z]))
        clearance={}
        if k.startswith("W"):
            H={}
            for d0 in np.arange(.12,5.25,.12):
                q=[]
                for zz,g in inside_support.items():
                    z1=round(zz-d0,3)
                    if z1 not in H:H[z1]=resection(C,z1,ad,xyz)
                    ov=H[z1].intersection(g)
                    if ov.area>.01:
                        w=ov.representative_point()
                        q.append(dict(body=[w.x,w.y,z1],source_z=zz,area=ov.area))
                if q:clearance[str(round(d0,3))]=max(q,key=lambda k:k["area"])
        bottom=use[0][1]
        mouth=None
        if k!="N":
            shs=[]
            for (z,h),g in solid(E[nm]).items():
                gz=M[2,3]+z
                if land-.75<gz<land+.01:
                    shs.append(af.affine_transform(g,(M[0,0],M[0,1],M[1,0],M[1,1],M[0,3],M[1,3])))
            SH=clean(sh.union_all(shs),xyz[:2])
            subs=bottom.difference(SH)
            mouth=dict(uncovered_area=subs.area if not subs.is_empty else 0.,
                       gap=None if not subs.is_empty else SH.exterior.distance(bottom.exterior))
        # A CAD socket profile is not a pass mask. Independently test if actual
        # deposited host/support material intrudes into the solid male in the
        # installed position and as it translates vertically to seat.
        seats=[]
        for drop in (0.,.12,.24,.48,.96,1.92,2.88,3.84):
            xs=[];ss=[]
            for z,g in P:
                z-=drop
                if z<land-.30:continue
                for zz in (z-.050,z,z+.050):
                    for house,outside in ((C,xs),(S,ss)):
                        q=resection(house,zz,ad,xyz).intersection(g)
                        if q.area>.00001:
                            pt=q.representative_point()
                            mp=np.array([pt.x,pt.y,zz])@R.T+T
                            outside.append(dict(area=q.area,body=[pt.x,pt.y,zz],print_xyz=mp.tolist()))
            seats.append(dict(drop=drop,model=max(xs,key=lambda w:w["area"],default=None),
                              support=max(ss,key=lambda w:w["area"],default=None)))
        out[k]=dict(receiver_bounds=bb.tolist(),tip_body=max(z for z,g in P)+.06,
                    first_closed_under_roof=next((float(z) for z in reversed(zspan) if caps[z].is_empty),None),
                    male_bounds=male.tolist(),orthogonal_sides=(np.r_[male[:2]-bb[:2],bb[2:]-male[2:]]).tolist(),
                    evaluated_open_z=[use[0][0],use[-1][0]],min_local_play=mins,
                    collisions=sorted(colliding,key=lambda x:-x["overlap"])[:10],keys=key,key_stable=key_stable,
                    max_cavity_support=max(support,key=lambda x:x["area"]) if support else None,
                    support_sample_count=len(support),mouth=mouth,direct_seats=seats,
                    approximate_axial_support_extraction=clearance)
    a.out.write_text(json.dumps(out,indent=2,default=lambda v:float(v)))


if __name__=="__main__":
    q=argparse.ArgumentParser()
    for k in ("kit","base","gear","fore","wings","sockets","out"):q.add_argument(k,type=Path)
    main(q.parse_args())
