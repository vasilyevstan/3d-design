#!/usr/bin/env python3
"""Packed Bambu XY deposition reader (copy of challenger review-N10/n10_val_deposit.py, unmodified logic)."""
import math
import re
import hashlib
import zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import shapely as sh

NUM=re.compile(rb"([XYIJEZ])\s*(-?\d*\.?\d+)")
NUM_T=re.compile(rb"^\s*T([0-9]+)\s*(?:;.*)?$")
AREA=math.pi*(1.75/2)**2


def arc(start,end,v,sgn,tol=.0002):
    p=np.asarray(start);q=np.asarray(end);c=p+[v.get(b"I",0),v.get(b"J",0)]
    r=np.linalg.norm(p-c)
    if r<1e-7:return np.array([p,q])
    a,b=(math.atan2(*(w-c)[::-1]) for w in (p,q))
    sweep=((b-a)*sgn)%(2*math.pi)
    if np.linalg.norm(q-p)<1e-8:sweep=2*math.pi
    step=2*math.acos(max(-1,min(1,1-tol/r)))
    th=np.linspace(a,a+sgn*sweep,max(2,math.ceil(sweep/step)+1))
    xy=c+r*np.c_[np.cos(th),np.sin(th)];xy[-1]=q
    return xy


def moves(raw):
    """Yield (line, object mark, ztop, thickness, role, tool, width, E, XY polyline)."""
    tool=0;z=h=w=eabs=0.;xy=(0.,0.);mode=True;absxy=True;role=b"";obj=None
    mark=b"; start printing object, unique label id:"
    for i,line in enumerate(raw.splitlines(),1):
        if line.startswith(b";"):
            if line.startswith(b"; Z_HEIGHT:"): z=float(line.split(b":",1)[1])
            elif line.startswith(b"; LAYER_HEIGHT:"): h=float(line.split(b":",1)[1])
            elif line.startswith(b"; LINE_WIDTH:"): w=float(line.split(b":",1)[1])
            elif line.startswith(b"; FEATURE:"): role=line.split(b":",1)[1].strip()
            elif line.startswith(mark): obj=int(line[len(mark):].strip())
            elif line.startswith(b"; stop printing object"): obj=None
            continue
        st=line.strip()
        if st.startswith(b"T"):
            m=NUM_T.match(line)
            if m and int(m[1])<16:tool=int(m[1])
        cmd=st.partition(b" ")[0]
        if cmd in (b"M82",b"M83"):mode=cmd==b"M83";continue
        if cmd in (b"G90",b"G91"):absxy=cmd==b"G90";continue
        if cmd not in (b"G0",b"G1",b"G2",b"G3",b"G92"):continue
        v={k:float(n) for k,n in NUM.findall(st.split(b";",1)[0])}
        if cmd==b"G92":
            if b"E" in v:eabs=v[b"E"]
            if b"X" in v or b"Y" in v:xy=(v.get(b"X",xy[0]),v.get(b"Y",xy[1]))
            continue
        out=tuple(v.get(k,xy[j] if absxy else 0)+(0 if absxy else xy[j]) for j,k in enumerate((b"X",b"Y")))
        e=v.get(b"E",0) if mode else v.get(b"E",eabs)-eabs
        if b"E" in v and not mode:eabs=v[b"E"]
        curve=cmd in (b"G2",b"G3") and (b"I" in v or b"J" in v)
        if z>0 and w>0 and h>0 and e>0 and (curve or out!=xy):
            path=arc(xy,out,v,1 if cmd==b"G3" else -1) if curve else np.array([xy,out])
            if np.linalg.norm(np.diff(path,axis=0),axis=1).sum()>1e-7:
                yield i,obj,z,h,role,tool,w,e,path
        xy=out


def is_aux(role):
    return any(s in role.lower() for s in (b"prime",b"skirt",b"brim",b"support",b"wipe",b"custom"))


def capsule(xy,w):
    return sh.buffer(sh.LineString(xy),w/2,quad_segs=32)


def gear_plate(archive,plate,parts,source=None,old_plate=None):
    with zipfile.ZipFile(archive) as f:raw=f.read(f"Metadata/plate_{plate}.gcode")
    if source:
        with zipfile.ZipFile(source) as f:assert raw==f.read(f"Metadata/plate_{old_plate}.gcode")
    boxes={k:np.asarray(p["bbox"])[:,:2] for k,p in parts.items()}
    layers=defaultdict(lambda:defaultdict(list)); mass=defaultdict(lambda:np.zeros(4))
    supp=defaultdict(lambda:defaultdict(list))
    for i,obj,z,h,role,tool,w,e,pts in moves(raw):
        d=np.linalg.norm(np.diff(pts,axis=0),axis=1)
        q=(d@((pts[1:]+pts[:-1])/2))/d.sum()
        for k,b in boxes.items():
            if np.all(q>=b[0]-.30) and np.all(q<=b[1]+.30):
                if b"support" in role.lower():supp[k][z,h].append(capsule(pts,w))
                if is_aux(role):break
                layers[k][z,h,tool].append(capsule(pts,w))
                v=AREA*e*1.24/1000
                mass[k]+=v*np.array([1.,*q,z-h/2])
                break
    return (hashlib.sha256(raw).hexdigest(),
            {k:{kk:sh.union_all(g) for kk,g in v.items()} for k,v in layers.items()},
            {k:{kk:sh.union_all(g) for kk,g in v.items()} for k,v in supp.items()},dict(mass))
