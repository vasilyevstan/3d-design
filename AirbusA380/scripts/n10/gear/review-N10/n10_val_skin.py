#!/usr/bin/env python3
"""Body X cross-sections against the N9x125 archive; independent of builder W-SKIN."""
import argparse
import json
import zipfile
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely as sh
import trimesh
from n10_val_deposit import moves


def cross(tri,x,axis,along):
    p=tri[:, :,axis]>=x
    cand=np.flatnonzero(p.sum(1)%3)
    tr=tri[cand];p=p[cand];u=[];ids=[]
    for j in range(3):
        j2=(j+1)%3;s=p[:,j]!=p[:,j2]
        a=tr[s,j];b=tr[s,j2]
        u.append((a+(b-a)*((x-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None])[:,along])
        ids.append(cand[s])
    ids=np.concatenate(ids)
    return np.concatenate(u)[np.argsort(ids,kind="stable")].reshape(-1,2,2)


def radial(edges,origin,dirs):
    a=edges[:,0]-origin
    b=edges[:,1]-edges[:,0]
    cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
    if not len(a):return np.full(len(dirs),np.nan)
    n=cross(a,b)
    den=cross(dirs[:,None],b)
    with np.errstate(divide="ignore",invalid="ignore"):
        t=n/den
        s=cross(a,dirs[:,None])/den
    good=(s>=-1e-10)&(s<=1+1e-10)&np.isfinite(t)&(t>=0)
    rr=np.max(np.where(good,t,-np.inf),axis=1)
    rr[~np.isfinite(rr)]=np.nan
    return rr


def mask(x,p):
    y,z=p.T
    return (((x>21.5)&(x<30.2)&(abs(y)<6.65)&(z<20.25)) |
            ((x>174)&(x<197)&((abs(y)>9)&(abs(y)<17))&(z<19.1)) |
            ((x>164)&(x<181)&(abs(y)<4.5)&(z<23)) |
            (abs(x-263.584)<1.50))


def cad(n9,fore,aft):
    A=np.concatenate([n9[f"Fuselage-{i}"] for i in range(1,5)]).astype(np.float32)
    B=[np.concatenate([trimesh.load(p,process=False).triangles for p in paths]).astype(np.float32) for paths in (fore,aft)]
    theta=np.deg2rad(np.arange(360)+.17)
    d=np.c_[np.cos(theta),np.sin(theta)]
    xs=np.unique(np.r_[np.arange(.017,363,.20),np.arange(24.017,32,.05),np.arange(262.017,265,.05)])
    ext=defaultdict(list);missing=defaultdict(int);cnt=defaultdict(int)
    ax=A[:,:,0].min(1);aX=A[:,:,0].max(1)
    bx=[m[:,:,0].min(1) for m in B];bX=[m[:,:,0].max(1) for m in B]
    for j in range(0,len(xs),30):
        X=xs[j:j+30];lo,hi=X[[0,-1]]
        a=A[(aX>=lo)&(ax<=hi)];b=[m[(v>=lo)&(u<=hi)] for m,u,v in zip(B,bx,bX)]
        for x in X:
            i=int(x>263.584);g="fore" if not i else "aft"
            sa=cross(a,x,0,[1,2]);sb=cross(b[i],x,0,[1,2])
            if not len(sa):continue
            o=np.array([0,(sa[...,1].max()+sa[...,1].min())/2])
            u,v=radial(sa,o,d),radial(sb,o,d)
            p=o+u[:,None]*d
            y,z=p.T
            m=mask(x,p)
            f=np.isfinite(u)&np.isfinite(v)
            groups=np.full(len(p),g,dtype=object)
            groups[m]="intended-mask"
            groups[(x>26.55)&(x<29.18)&(abs(y)>4.45)&(abs(y)<5.90)&(z<16)]="old-b11-visible-recess"
            for name in set(groups):
                q=groups==name;cnt[name]+=int((q&f).sum());missing[name]+=int((q&np.isfinite(u)&~f).sum())
                hit=np.flatnonzero(q&f&(abs(v-u)>.008))
                for t in hit:
                    ext[name].append([float(v[t]-u[t]),float(x),*p[t].tolist(),float(v[t]),float(u[t])])
    return {k:dict(finite=cnt[k],one_sided=missing[k],above008=len(ext[k]),
                   above05=sum(abs(t[0])>.05 for t in ext[k]),
                   xyz_extent=(np.c_[np.min(np.array(ext[k])[:,1:4],axis=0),
                                     np.max(np.array(ext[k])[:,1:4],axis=0)].tolist() if ext[k] else []),
                   x_clusters=sorted(set(round(t[1],1) for t in ext[k])),
                   worst=sorted(ext[k],key=lambda t:-abs(t[0]))[:20]) for k in sorted(cnt)}


def bounds(spec,which):
    S=json.loads(spec.read_text())["place"][which]
    return np.asarray(S["bed_rot_body_to_bed"]),np.asarray(S["bed_offset"])


def support(kit,fspec):
    rb,off=bounds(fspec,"fore")
    K=defaultdict(list);M=defaultdict(list)
    with zipfile.ZipFile(kit) as f:raw=f.read("Metadata/plate_1.gcode")
    for ln,obj,z,h,role,tool,w,e,pts in moves(raw):
        bz=z-off[2]
        if bz>20.3 or bz<8.30:continue
        role=role.lower()
        if b"support" not in role and role not in (b"outer wall",b"inner wall",b"bridge",b"internal bridge"):continue
        mid=(pts[len(pts)//2]-off[:2])@rb[:2,:2].T
        if not (20<mid[0]<33.5 and abs(mid[1])<8.4):continue
        q=(pts-off[:2])@rb[:2,:2].T
        cap=sh.buffer(sh.LineString(q),w/2,quad_segs=12)
        if b"support" in role:K[z,h].append(cap)
        else:M[z,h].append(cap)
    box=sh.box(20,-8.4,33.5,8.4)
    base=sh.box(22.,-6.5,30.5,6.5)
    s={k:sh.intersection(sh.union_all(g),box) for k,g in K.items()}
    m={k:sh.intersection(sh.union_all(g),box) for k,g in M.items()}
    # From floor-facing boundary of closure upward, list real thread stock and throat.
    tab={}
    for z,h in sorted(s):
        p=s[z,h];q=m.get((z,h),sh.GeometryCollection())
        if p.is_empty:continue
        row=dict(z=z,zbody=z-off[2],body_bounds=p.bounds,area=p.area,parts=len(sh.get_parts(p)),
                 areas=[x.area for x in sh.get_parts(p)],model_overlap=p.intersection(q).area)
        # Aperture within closure outline: restrict to the designed strut slot rather
        # than treating the open outside the aircraft as egress.
        if 12.35<z-off[2]<13.55:
            slot=sh.box(25.,-2.4,30.5,2.4).difference(q)
            row.update(slot_area=slot.area,slot_bounds=slot.bounds,slot_support_area=p.intersection(slot).area,
                       slot_parts=[dict(area=x.area,bounds=x.bounds) for x in sh.get_parts(slot)])
        tab[str(z)]=row
    return tab


def main(a):
    src=np.load(a.base)
    out={
        "cad":cad(src,sorted(a.fore.parent.glob("fore-body-*.stl")),sorted(a.aft.parent.glob("aft-body-*.stl"))),
        "support":support(a.kit,a.fore),
    }
    a.out.write_text(json.dumps(out,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("kit","base","fore","aft","out"):p.add_argument(k,type=Path)
    main(p.parse_args())
