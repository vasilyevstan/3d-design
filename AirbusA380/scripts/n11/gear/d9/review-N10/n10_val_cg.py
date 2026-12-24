#!/usr/bin/env python3
"""Recompute installed CG from packed model extrusion, excluding auxiliary stock."""
import argparse
import json
import itertools
import zipfile
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial import cKDTree
from n10_val_deposit import AREA,is_aux,moves,gear_plate
from n10_val_skin import bounds


def objects(f):
    with zipfile.ZipFile(f) as z:
        raw=ET.fromstring(z.read("3D/3dmodel.model"));raw1=ET.fromstring(z.read("3D/Objects/object_1.model"))
        raw2=ET.fromstring(z.read("Metadata/model_settings.config"))
    names={q.get("id"):next(v.get("value") for v in q if v.get("key")=="name") for q in raw2.findall("object")}
    meshes={v.get("id"):np.array([[float(e.get(k)) for k in ("x","y","z")] for e in v.findall("{*}mesh/{*}vertices/{*}vertex")])
            for v in raw1.findall("{*}resources/{*}object")}
    groups={}
    for q in raw.findall("{*}resources/{*}object"):
        sub=[]
        for r in q.findall("{*}components/{*}component"):
            p=meshes[r.get("objectid")]
            if "transform" in r.attrib:
                w=np.fromstring(r.get("transform"),sep=" ")
                p=p@w[:9].reshape(3,3)+w[9:]
            sub.append(p)
        if sub:groups[q.get("id")]=np.vstack(sub)
    out={}
    for r in raw.findall("{*}build/{*}item"):
        k=r.get("objectid");pts=groups[k]
        if "transform" in r.attrib:
            w=np.fromstring(r.get("transform"),sep=" ")
            pts=pts@w[:9].reshape(3,3)+w[9:]
        out[names[k]]=pts
    return out


def permutations():
    for pos in itertools.permutations(range(3)):
        for sig in itertools.product([-1,1],repeat=3):
            M=np.eye(3)[list(pos)]*np.asarray(sig)[:,None]
            if np.linalg.det(M)>0:yield M


def register(Q,P):
    tar=np.unique(Q.round(6),axis=0)
    source=np.unique(P.reshape(-1,3).round(6),axis=0)
    tests=source[::max(1,len(source)//2200)]
    tree=cKDTree(tar);best=(1000,None,None)
    for R in permutations():
        q=source@R
        lo=q.min(0);hi=q.max(0);a=tar.min(0);b=tar.max(0)
        if abs((b-a)-(hi-lo)).max()>.8:continue
        off=((a-lo)+(b-hi))/2
        cand=tests@R
        for _ in range(4):
            dist,idx=tree.query(cand+off)
            off=np.median(tar[idx]-cand,axis=0)
        score=np.percentile(tree.query(cand+off)[0],95)
        if score<best[0]:best=(score,R,off)
    if best[1] is not None:return best
    sig=np.einsum("ni,ni->n",np.cross(P[:,0],P[:,1]),P[:,2])/6
    return (None,None,np.sum(sig[:,None]*P.sum(1)/4,axis=0)/sig.sum())


def plate(path,i,models,trans,rho=1.26):
    with zipfile.ZipFile(path) as f:raw=f.read(f"Metadata/plate_{i}.gcode")
    keys=list(models);W=np.array([[models[k].min(0),models[k].max(0)] for k in keys])
    eout=defaultdict(lambda:np.zeros(4));tools=defaultdict(lambda:np.zeros(4))
    cache=[]
    def accumulate(C):
        x=np.array(C)
        if len(keys)==1:ids=np.zeros(len(x),int)
        else:
            xy=x[:,None,:2]
            d=np.maximum(0,np.maximum(W[None,:,0,:2]-xy,xy-W[None,:,1,:2]))
            ids=np.argmin((d*d).sum(axis=2),axis=1)
        for j,k in enumerate(keys):
            s=x[ids==j]
            if not len(s):continue
            R,U=trans[k]
            Q=np.broadcast_to(U,s[:,:3].shape) if R is None else (s[:,:3]-U)@R
            v=s[:,3]*AREA*rho/1000
            eout[k]+=np.r_[v.sum(),v@Q]
            for t in (0,1,2,3):
                tools[k][t]+=v[s[:,4]==t].sum()
    for _,obj,z,h,role,tool,w,e,pts in moves(raw):
        if is_aux(role) or b"tower" in role.lower() or b"flush" in role.lower() or b"purge" in role.lower():continue
        if len(pts)==2:xy=(pts[0]+pts[1])*.5
        else:
            dd=np.hypot(*np.diff(pts,axis=0).T)
            xy=dd@((pts[1:]+pts[:-1])*.5)/dd.sum()
        cache.append((*xy,z-h/2,e,tool))
        if len(cache)>=65536:accumulate(cache);cache=[]
    if cache:accumulate(cache)
    return dict(eout),dict(tools)


def run(a):
    result={};W={};tools={}
    def process(p,i,k,s):
        R,U=bounds(s,k)
        return plate(p,i,{k:np.zeros((2,3))},{k:(R.T,U)})
    for i,k,s in ((1,"fore",a.fore),(2,"aft",a.aft)):
        m,t=process(a.kit,i,k,s);W.update(m);tools.update(t)
    src=np.load(a.base)
    for i,s in ((3,a.p2),(4,a.p3)):
        mods=objects(s);reg={}
        for k,Q in mods.items():
            mesh=np.concatenate([src[j] for j in src.files if j==k or (j.startswith(k+"-") and j[len(k)+1:].isdigit())])
            e,R,U=register(Q,mesh);reg[k]=(R.T if R is not None else None,U);result[k]=e
        m,t=plate(a.kit,i,mods,reg);W.update(m);tools.update(t)
    p={r["name"]:r for r in json.loads((a.gear/"parts.json").read_text())["parts"]}
    gear={}
    for n,pl,op in ((5,"G1W",1),(6,"G1A",2)):
        sel={k:v for k,v in p.items() if v["plate"]==pl}
        _,__,___,stock=gear_plate(a.kit,n,sel,a.gear/"sliced.3mf",op)
        for k,v in stock.items():
            if "pin" in k.lower():continue
            maps=p[k]["maps"]
            M=np.asarray(maps["table"] if "table" in maps else maps["fixed"])
            gear[k]=np.r_[v[0],M[:3,:3]@v[1:]+M[:3,3]*v[0]]
    A=sum(W.values());G=sum(gear.values())
    base=A+G
    ctr,ct=process(a.control,1,"fore",a.control.parent/"a0-spec.json")
    ctrl=base-W["fore"]+ctr["fore"]
    wc=A+1.50*G
    wcx=wc[1]/wc[0]+.05*(ctrl[1]/ctrl[0]-base[1]/base[0])
    def summary(v):
        return dict(grams=v[0],cg=(v[1:]/v[0]).tolist())
    def share(x):
        out=[]
        for f in (0,.5,1.):
            m=169.975+f*(186.355-169.975)-.4*1.38
            out.append((m-x)/(m-24.85))
        return out
    ans=dict(airframe={k:summary(v) for k,v in W.items()},gear={k:summary(v) for k,v in gear.items()},
             airframe_total=summary(A),gear_total=summary(G),installed=summary(base),control=summary(ctrl),
             x_wc=wcx,registration=result,ship_share=share(base[1]/base[0]),wc_share=share(wcx),stress_share=share(166.775),
             control_share=share(ctrl[1]/ctrl[0]),fore_control=summary(ctr["fore"]),
             tool_masses={k:v.tolist() for k,v in tools.items()},fore_control_tools=ct["fore"].tolist())
    a.out.write_text(json.dumps(ans,indent=2,default=lambda v:float(v)))


if __name__=="__main__":
    q=argparse.ArgumentParser()
    for k in ("kit","base","fore","aft","p2","p3","gear","control","out"):q.add_argument(k,type=Path)
    run(q.parse_args())
