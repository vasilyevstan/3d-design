#!/usr/bin/env python3
"""Reproduce B14 gear findings directly from the three r9/c G-code members."""
import json, math, sys
from pathlib import Path
import numpy as np
from n10_val_deposit import gear_plate
from n10_val_bearing import fit
from n10_val_gear3d import bta,clip,depth_visible,first,paired,slabs
from n10_val_stance import HANDS,PINX,YL,low,rot,stance,tyre_index


def src(d):
    p={r["name"]:r for r in json.loads((d/"parts.json").read_text())["parts"]}
    f=d/"sliced.3mf"
    G={};M={};hashes=[]
    for i,k in enumerate(("G1W","G1A","C1"),1):
        x,L,_,m=gear_plate(f,i,{n:r for n,r in p.items() if r["plate"]==k})
        G.update(L);M.update(m);hashes.append(x)
    return p,G,M,hashes


def ground(ty,k,a,r,forward=0.):
    pivot=np.array([PINX[k[0]]-forward,YL[k],3.50])
    a0=[]
    for n,P in ty.items():
        if not n.endswith(k):continue
        Q=rot(P[:,:3]-pivot,a);i=np.argmin(Q[:,2]);x,y,z=Q[i]
        a0.append(dict(tyre=n,L=-x,H=-z,gnd=-x+.6*z-.4*r,layer=P[i,3],at=P[i,:3].tolist()))
    return max(a0,key=lambda p:p["H"])


def approach(ty,stop,rad,stock):
    results=[]
    O=np.array([170.,0.,0.])
    for pitch in [14.88,10.,7.,5.,4.25,4.,3.75,3.,2.,1.,.5,0.]:
        R=[]
        for n,P in ty.items():
            hand=n.split("-")[-1]
            if n.startswith("N-"):
                q=rot(P[:,:3]-O,-pitch);i=np.argmin(q[:,2])
            else:
                pivot=np.array([PINX[hand[0]],YL[hand],3.50])
                direction=math.radians(stock[hand]["stop"]["resultant_deg"])
                s=rad[hand]*np.array([math.cos(direction),0.,math.sin(direction)])
                q=rot(P[:,:3]-pivot,stop[hand]-pitch)+rot(np.array([pivot+s-O]),-pitch)
                i=np.argmin(q[:,2])
            R.append(dict(name=n,xyz=q[i].tolist(),layer=P[i,3]))
        R.sort(key=lambda t:t["xyz"][2]);z=R[0]["xyz"][2]
        xcg=[rot(np.array([[x,0,30.65]])-O,-pitch)[0,0] for x in (161.797,166.775)]
        results.append(dict(pitch=pitch,first=R[0],front_margin=[R[0]["xyz"][0]-x for x in xcg],
                            next=[(r["name"],r["xyz"][2]-z) for r in R if r["xyz"][2]-z<.30],
                            nose_drop=min(r["xyz"][2]-z for r in R if r["name"].startswith("N-"))))
    return results


def stop_control(d,tag):
    p={r["name"]:r for r in json.loads((d/"parts.json").read_text())["parts"] if r["plate"]=="G1A"}
    h,G,_,_=gear_plate(d/"sliced.3mf",2,p)
    v=json.loads((d/"g1-gates.json").read_text())["pivot"]
    a={}
    for k in HANDS:
        C=(PINX[k[0]],3.50)
        p1=slabs(G,p,k+"-leg-lower")
        pp=slabs(G,p,k+"-bogie-A")+slabs(G,p,k+"-bogie-B")
        q=paired(*clip(p1,pp,C))
        stop=v[k]["stop"];r=stop["seat_c"]
        phi=math.radians(stop["resultant_deg"])
        hit=first(q,C,r*np.array([math.cos(phi),math.sin(phi)]),0.,22.)
        a[k]=dict(hit=hit,world14_88=hit["angle"]-14.88,world10=hit["angle"]-10.)
    return dict(control=tag,sha=h,hands=a)


def visible_coupled(d,m):
    p={r["name"]:r for r in json.loads((d/"parts.json").read_text())["parts"] if r["plate"]=="G1A"}
    h,G,_,_=gear_plate(d/"sliced.3mf",2,p)
    v=json.loads((d/"g1-gates.json").read_text())["pivot"]
    o={}
    for k in ("WR","WL"):
        C=(PINX[k[0]],3.50)
        leg=slabs(G,p,k+"-leg-lower")
        bog=slabs(G,p,k+"-bogie-A")+slabs(G,p,k+"-bogie-B")
        f=v[k]["stop"];z=m["hands"][k]["coupled"]
        phi=math.radians(f["resultant_deg"]);r=z["permitted_radial"]
        s=r*np.array([math.cos(phi),math.sin(phi)])
        ca=(.169/.966,.196/.966)
        if k.endswith("L"):ca=tuple(-q for q in ca)
        o[k]=depth_visible(leg,bog,C,z["contact"]["angle"],s,ca,k[1])
    return dict(sha=h,hands=o)


def go(d,out):
    p,G,M,sha=src(d)
    ty=tyre_index(G,p)
    v=json.loads((d/"g1-gates.json").read_text())["pivot"]
    cc=json.loads((d/"centred-seat.json").read_text())
    P={};stop={};rad={}
    for k in HANDS:
        C=(PINX[k[0]],3.50)
        leg=slabs(G,p,k+"-leg-lower")
        A=slabs(G,p,k+"-bogie-A"); B=slabs(G,p,k+"-bogie-B")
        Q=paired(*clip(leg,A+B,C))
        f=v[k]["stop"];r=rad[k]=cc[k]["seat_c"]
        phi=f["resultant_deg"]
        seat=lambda ang:r*np.array([math.cos(math.radians(ang)),math.sin(math.radians(ang))])
        sweep=[first(Q,C,seat(phi+x),0.,7.) for x in range(-30,31,10)]
        stop[k]=sweep[3]["angle"]
        R=P[k]=dict(stop=sweep)
        R["bearing"]=fit(G,p,k+"-leg-lower",k+"-bogie-A",k+"-bogie-B",-11,M)["bias"]
        R["bta"]=bta(leg,A+B,C,0,stop[k],r,phi)
        ca=(.169/.966,.196/.966)
        if k.endswith("L"):ca=tuple(-q for q in ca)
        R["visible"]={tag:depth_visible(leg,A+B,C,a,s,ca,k[1])
                      for tag,a,s in (("table",0,seat(100)),("hang",stop[k],seat(phi)))}
        aa=stop[k]-14.88
        lo=low(ty,k,aa)
        x0=min(x["xyz"][0] for x in lo);x1=max(x["xyz"][0] for x in lo)
        R["rear_drop"]=(max(x["H"] for x in lo if x["xyz"][0]>x1-3.)-
                        max(x["H"] for x in lo if x["xyz"][0]<x0+3.))
        R["world"]=aa
        rdep=v[k]["fit"]["eye_r_max"]
        R["ground"]=ground(ty,k,stop[k],rdep)
        if k.startswith("B"):R["ground_ctl_forward_6"]=ground(ty,k,stop[k],rdep,6.)
        R["first_at_14_88"]=lo[0]
    o=dict(sha=sha,hands=P,stance={str(x):stance(ty,stop,rad,x) for x in (161.797,166.775)},
           lock=stance(ty,stop,rad,161.797,lock="WR"),approach=approach(ty,stop,rad,v))
    out.write_text(json.dumps(o,indent=2,default=float))


if __name__=="__main__":
    if sys.argv[1]=="control":
        _,_,d,tag,out=sys.argv
        Path(out).write_text(json.dumps(stop_control(Path(d),tag),indent=2,default=float))
    elif sys.argv[1]=="visible":
        _,_,d,metrics,out=sys.argv
        measurement=visible_coupled(Path(d),json.loads(Path(metrics).read_text()))
        Path(out).write_text(json.dumps(measurement,indent=2,default=float))
    elif sys.argv[1]=="approach":
        _,_,d,metrics,out=sys.argv
        d=Path(d); m=json.loads(Path(metrics).read_text())
        p={r["name"]:r for r in json.loads((d/"parts.json").read_text())["parts"] if r["plate"]=="G1A"}
        _,G,_,_=gear_plate(d/"sliced.3mf",2,p)
        stock=json.loads((d/"g1-gates.json").read_text())["pivot"]
        stop={k:m["hands"][k]["stop"][3]["angle"] for k in HANDS}
        rad={k:stock[k]["stop"]["seat_c"] for k in HANDS}
        Path(out).write_text(json.dumps(approach(tyre_index(G,p),stop,rad,stock),indent=2,default=float))
    else:
        go(*map(Path,sys.argv[1:]))
