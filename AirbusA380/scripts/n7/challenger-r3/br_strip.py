#!/usr/bin/env python3
"""After A14: measure the connected BR socket-edge stock and candidate C3."""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode=True
import numpy as np
from scipy import ndimage as ndi
from r3_stock import Probe,parse,plate_bytes,intervals,m
from r3_full import Full,NAMES,patch_grid,evaluate

X=147.67928
IN21=Path("u11b/kit21/out/AirbusA380.gcode.3mf")
IN20=Path("u10/kit20/out/AirbusA380.gcode.3mf")
OUT=Path(__file__).with_name("br-strip-and-c3.json")


def fval(x):
    return float(x) if np.isfinite(x) else None


def save(d):
    OUT.write_text(json.dumps(d,indent=2,allow_nan=False)+"\n")


def fields(f,xy):
    out={k:[] for k in ("val","w","h")}
    for i in range(0,len(xy),24000):
        v=f.measure(xy[i:i+24000])
        for k in out: out[k].append(v[k])
    return {k:np.concatenate(v) for k,v in out.items()}


def connected(v,mode,ff,delta,xy,shape,start,dx,dy):
    b=v["val"]>.6
    if mode=="packed_first_hit_9p94":
        b&=np.abs(v["h"]-9.94016534)<.005
    lab,_=ndi.label(b.reshape(shape),structure=ndi.generate_binary_structure(2,2))
    ident=lab[start]
    if not ident:
        # Choose the high step on the same transverse line.
        index=np.argmin(np.sum((xy-np.array([X,9.36475]))**2,axis=1))
        ident=lab.ravel()[index]
    if not ident:
        nearest=np.argmin(np.where(b,np.sum((xy-[X,9.36475])**2,axis=1),np.inf))
        ident=lab.ravel()[nearest]
    assert ident
    u=(lab==ident)
    i=np.flatnonzero(u)
    boundary=any(z.any() for z in (u[0],u[-1],u[:,0],u[:,-1]))
    edt=ndi.distance_transform_edt(u,sampling=(dy,dx))
    i0=np.argmax(edt)
    center=xy[i0]+delta
    radius=float(edt.ravel()[i0])
    offsets=np.arange(-.028,.0281,.00025)
    hx,hy=np.meshgrid(offsets,offsets)
    localq=center+np.c_[hx.ravel(),hy.ravel()]
    hv=fields(ff,localq)
    hi=hv["val"]>.6
    if mode=="packed_first_hit_9p94":
        hi&=np.abs(hv["h"]-9.94016534)<.005
    dist=np.linalg.norm(localq-center,axis=1)
    nearest=float(np.min(dist[~hi]))
    inside=float(np.max(dist[hi&(dist<nearest)]))
    return dict(points=int(u.sum()),xy_min=(xy[i].min(0)+delta).tolist(),
                xy_max=(xy[i].max(0)+delta).tolist(),roi_boundary_touched=boundary,
                edt_radius_mm=radius,disc_center_local_xy=center.tolist(),
                disc_sampled_lower_radius_mm=inside,first_non_over_cap_radius_mm=nearest),u.ravel()


def main():
    with zipfile.ZipFile(m.GJ.P1F) as z:
        _,_,ob=m.groups(z)
        tr=m.tx(ob["Fuselage"][2].get("transform"))[:3,3]
    rawhost=plate_bytes(IN21,1)
    assert rawhost==plate_bytes(IN20,1)
    host,air=parse(rawhost,22),m.UA9.air_tris()
    probes=[]
    hashes={}
    for base,tag,kit in [("u11b","kit21",IN21),("u10","kit20",IN20)]:
        g=Path(base)/tag/"p4gates"
        a=SimpleNamespace(units=Path("u11b/units"),source_units=Path(base)/"units",
                          seats=g/"gjoint/seats.json",gjoint_log=g/"gjoint.log",
                          layout=g/("p4-"+base+"-reopened")/"layout.json",
                          outer_band=.30,window_depth=1.,full=True,xy_step=.005,cap=.6)
        raw=plate_bytes(kit,4)
        hashes[tag]=hashlib.sha256(raw).hexdigest()
        gear=parse(raw)
        p=Probe(a,"BR-stand",gear,host,tr,air)
        probes.append((a,p,Full(a,p,"BR-stand",intervals),gear))
    a,p,f,gear=probes[0]
    _,p0,f0,_=probes[1]
    delta=p.shift-p0.shift
    print("Both packed files parsed.",flush=True)

    ys=np.array([9.34,9.344,9.34425,9.345,9.35,9.355,9.36,9.36475,9.365,9.36525,9.37])
    q=np.c_[np.full(len(ys),X),ys]
    ref=q+delta
    d=f.measure(q)
    d0=f0.measure(ref)
    wc=intervals(p.white,q,np.full(len(q),6.5),np.full(len(q),12.0))
    hc=intervals(p.host,q+p.shift,np.full(len(q),7),np.full(len(q),13.))
    ac=m.UA9.hits(p.air,q)
    fy=f.info["u11"]["fit"]
    local=[]
    for i,r in enumerate(q):
        c=[]
        for w in wc[i]:
            code,frac=f.classify(np.array([[*r,*w]]))
            c.append(dict(z=w,cls=NAMES[code[0]],coverage=frac[0].tolist()))
        u,v=r+p.shift-np.asarray(fy["c"])
        belly=float(np.asarray(fy["coef"])@[1,u,v,u*u,u*v,v*v,u**3,u*u*v,u*v*v,v**3])
        local.append(dict(local_xy=r.tolist(),installed_xy=(r+p.shift).tolist(),
                     radius=float(np.linalg.norm(r+p.shift-f.socket)),
                     kit21={k:fval(d[k][i]) for k in ("val","w","h")},
                     kit20_aligned={"xy":ref[i].tolist(),**{k:fval(d0[k][i]) for k in ("val","w","h")}},
                     white=c,p1_intervals=hc[i],p1_cad_hits=ac[i],fitted_uncut_belly_z=belly))
    c3={}
    for u,sign in [("BR-stand",1),("BL-stand",-1)]:
        ff=f if sign>0 else Full(a,Probe(a,u,gear,host,tr,air),u,intervals)
        c=np.array([147.09,sign*9.85])
        qq,shape=patch_grid(c,.005,.05)
        rr=evaluate(a,ff,qq,shape)
        dd=evaluate(a,ff,qq,shape,drop=.45,patch=c)
        c3[u]=dict(center=c.tolist(),domain_columns=rr["domain_columns"],
                   pristine_max=rr["max"],pristine_verdict=rr["verdict"],moved=dd["mutated"],
                   mutant_blocks=dd["blockers"],mutant_stable_max=dd["stable_max"],mutant_verdict=dd["verdict"])
    artifact=dict(p4_sha256=hashes,p1_sha256=hashlib.sha256(rawhost).hexdigest(),
                  kit21_shift=p.shift.tolist(),kit20_shift=p0.shift.tolist(),local_lines=local,c3=c3)
    save(artifact)
    print("Local cross-section and proposed C3 saved.",flush=True)

    dx,dy=.002,.001
    xs=np.arange(147.02,148.58+dx/2,dx)
    ys=np.arange(9.30,9.90+dy/2,dy)
    xx,yy=np.meshgrid(xs,ys)
    xy=np.c_[xx.ravel(),yy.ravel()]
    shape=xx.shape
    start=np.unravel_index(np.argmin(np.sum((xy-[X,9.355])**2,axis=1)),shape)
    D=fields(f,xy)
    print("Kit-21 ROI measured.",flush=True)
    D0=fields(f0,xy+delta)
    print("Kit-20 ROI measured.",flush=True)
    regions={}
    for key in ("all_over_cap","packed_first_hit_9p94"):
        l,A=connected(D,key,f,np.zeros(2),xy,shape,start,dx,dy)
        r,B=connected(D0,key,f0,delta,xy,shape,start,dx,dy)
        common=A&B
        regions[key]=dict(kit21=l,kit20_at_aligned_installed_xy=r,
                          aligned_membership_difference=int(np.count_nonzero(A^B)),
                          common_columns=int(common.sum()),
                          common_host_bottom_max_diff=float(np.max(np.abs(D["h"][common]-D0["h"][common]))),
                          common_flange_bottom_max_diff=float(np.max(np.abs(D["w"][common]-D0["w"][common]))))
    artifact["roi"]=dict(dx=dx,dy=dy,lo=[xs[0],ys[0]],hi=[xs[-1],ys[-1]],regions=regions)
    save(artifact)
    print(json.dumps(regions,indent=2),flush=True)


if __name__=="__main__":
    main()
