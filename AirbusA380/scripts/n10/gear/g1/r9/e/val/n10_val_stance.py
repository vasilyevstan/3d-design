#!/usr/bin/env python3
"""Independent raw-packed tyre reconstruction and first-contact/stance model."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
import shapely as sh
from scipy.spatial import ConvexHull
from scipy.optimize import linprog, minimize_scalar
from n10_val_deposit import gear_plate

HANDS=("WR","WL","BR","BL")
PINX={"W":169.975,"B":186.355}
CENTERS={"W":np.array([163.625,172.125]),"B":np.array([175.755,184.255,192.755])}
YL={"WR":31.64,"WL":-31.64,"BR":13.76,"BL":-13.76}
MUP,MUT=.40,.60


def points(layers,mat):
    p=[]; tag=[]
    for (z,h,t),g in layers.items():
        if t!=1:continue
        x=sh.get_coordinates(g.boundary)
        if len(x)==0:continue
        for u in (z-h,z):
            p.append(np.c_[x,np.full(len(x),u)])
            tag.append(np.full(len(x),z))
    out=np.concatenate(p)@mat[:3,:3].T+mat[:3,3]
    return out,np.concatenate(tag)


def tyre_index(geo,P):
    result={}
    for k,l in geo.items():
        if "-bogie-" not in k and "N-wheel-" not in k:continue
        main="-bogie-" in k
        p,t=points(l,np.asarray(P[k]["maps"]["table" if main else "fixed"]))
        t=t[:,None]
        if not main:
            ids=ConvexHull(p).vertices;result[k]=np.c_[p,t][ids];continue
        c=CENTERS[k[0]]
        idx=np.argmin(abs(p[:,0,None]-c),axis=1)
        for n,xc in enumerate(c):
            select=(idx==n)&(np.hypot(p[:,0]-xc,p[:,2]-3.50)<3.8)&(p[:,2]<2.5)
            a=p[select];r=t[select]
            ix=ConvexHull(a).vertices
            result[f"{k[-1]}{n}-{k[:2]}"]=np.c_[a,r][ix]
    assert len(result)==22,result.keys()
    return result


def rot(p,a):
    c,s=np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))
    x,y,z=p.T
    return np.c_[c*x-s*z,y,s*x+c*z]


def low(ty,gh,theta,dz=0.,roll=0.):
    piv=np.array([PINX[gh[0]],YL[gh],3.5+dz])
    ret=[]
    for ti,p in ty.items():
        if not ti.endswith(gh):continue
        q=rot(p[:,:3]-piv,theta);off=q[:,2]+roll*q[:,1]
        i=np.argmin(off)
        ret.append(dict(tyre=ti,xyz=p[i,:3].tolist(),layer=float(p[i,3]),L=-q[i,0],H=-off[i],y=q[i,1]))
    return sorted(ret,key=lambda r:-r["H"])


def settled(ty,gh,stop,beta=0.,roll=0.,lock=False):
    hi=stop-beta
    if lock:return hi,low(ty,gh,hi,roll=roll)[0]["H"]
    a=minimize_scalar(lambda th:low(ty,gh,th,roll=roll)[0]["H"],
                      bounds=(-min(4.+beta,14.),hi),method="bounded",options={"xatol":1e-8}).x
    return a,low(ty,gh,a,roll=roll)[0]["H"]


def stance(ty,stops,rad,xcg,lock=None):
    """Body equilibrium with separate zero-load radial float for unweighted trucks.

    All bearings on their upper extreme is a hard lower bound on body's pin height.
    For a nonbinding main constraint solve its needed vertical float; don't hold it
    at the loaded extreme and assign it an unbalanced positive/negative force.
    """
    qn=np.concatenate([p[:,:3] for k,p in ty.items() if k.startswith("N-")])
    xcg=float(xcg);T=0.;R=0.
    for _ in range(10):
        B={k:settled(ty,k,stops[k],T,R,lock==k) for k in HANDS}
        A=[[-1,-(xcg-PINX[k[0]]),-YL[k]] for k in HANDS]
        b=[-(B[k][1]-rad[k]-3.5) for k in HANDS]
        for p in qn:
            A.append([-1,-(xcg-p[0]),-p[1]]);b.append(p[2])
        lp=linprog([1,0,0],A_ub=A,b_ub=b,bounds=[(None,None),(-.06,.06),(-.06,.06)],method="highs")
        z,t,R=lp.x;T=math.degrees(math.atan(t))
    w=-lp.ineqlin.marginals
    rows={}; supports={}
    for k,(a,H) in B.items():
        hp=z+3.5+t*(xcg-PINX[k[0]])+R*YL[k]
        delta=H-hp
        # If the axle lies in the clearance interior, the table can
        # support the bogie's own weight without a loaded upper bearing.
        used=np.clip(delta,-rad[k],rad[k])
        for p in low(ty,k,a,roll=R):
            rows[p["tyre"]]=dict(gap=hp+used-p["H"],alpha=a+T,**{j:p[j] for j in ("xyz","layer")})
        supports[k]=dict(tool="upward loaded" if abs(rad[k]-delta)<1e-6 else "radial float",
                         required_bogie_shift=delta,actual_bogie_shift=used,radial=rad[k],pin_load_fraction=w[list(HANDS).index(k)])
    for k,p in ty.items():
        if not k.startswith("N-"):continue
        d=z+t*(xcg-p[:,0])+R*p[:,1]+p[:,2];i=np.argmin(d)
        rows[k]=dict(gap=d[i],alpha=0.,xyz=p[i,:3].tolist(),layer=float(p[i,3]))
    return dict(pitch=T,roll=math.degrees(math.atan(R)),nose=w[4:].sum(),treads=rows,
                supports=supports,gap=max(d["gap"] for d in rows.values()))


def transition(ty,stops,rad,G,mg,betas=(0,5,10)):
    conv={}
    for beta in betas:
        first=[]
        for gh in HANDS:
            a=stops[gh]-beta
            gp=low(ty,gh,a)[0]
            stopdir=math.radians(G[gh]["stop"]["resultant_deg"]-beta)
            dh=rad[gh]*math.sin(stopdir)
            height=3.50+(170.-PINX[gh[0]])*math.sin(math.radians(beta))+dh-gp["H"]
            threshold=gp["L"]-MUT*gp["H"]-MUP*G[gh]["fit"]["eye_r_max"]
            b,h=G[gh]["R"]["b"],G[gh]["R"]["h"]
            ang,hmin=settled(ty,gh,stops[gh],beta)
            target=[]
            for x in np.linspace(a,ang+.005,400):
                q=low(ty,gh,x)[0]
                d=q["L"]-MUT*q["H"]-MUP*G[gh]["fit"]["eye_r_max"]*math.hypot(1,MUT)
                e=b*math.cos(math.radians(x))-h*math.sin(math.radians(x))+rad[gh]+MUP*G[gh]["fit"]["eye_r_max"]
                target.append(dict(theta=x,drive=d,normal_grams=mg[gh]*e/d if d>0 else None,**q))
            worst=min(target,key=lambda r:r["drive"])
            first.append(dict(hand=gh,height=height,GND=threshold,contact=gp,most_adverse=worst,
                              ideal_settled_world=ang,controls={str(dz):ctl(ty,gh,a,G,dz) for dz in (4.,6.,6.5,7.)}))
        for k,p in ty.items():
            if k.startswith("N-"):
                h=rot(p[:,:3]-[170.,0.,0.],-beta)[:,2].min()
                first.append(dict(hand=k,height=h))
        first.sort(key=lambda t:t["height"])
        h0=first[0]["height"]
        for q in first:q["after_first_drop"]=q["height"]-h0
        conv[beta]=first
    return conv


def ctl(ty,gh,a,G,dz):
    q=low(ty,gh,a,dz=dz)[0]
    return q["L"]-MUT*q["H"]-MUP*G[gh]["fit"]["eye_r_max"]


def run(a):
    p={r["name"]:r for r in json.loads((a.gear/"parts.json").read_text())["parts"] if r["plate"]=="G1A"}
    h,L,S,e=gear_plate(a.kit,a.plate,p,a.gear/"sliced.3mf",2)
    ty=tyre_index(L,p)
    G=json.loads((a.gear/"g1-gates.json").read_text())["pivot"]
    C=json.loads((a.gear/"centred-seat.json").read_text())
    stops={k:G[k]["stop"]["hang"] for k in HANDS}
    rad={k:C[k]["seat_c"] for k in HANDS}
    mg={k:float(sum(v[0] for n,v in e.items() if n.startswith(k+"-bogie-"))) for k in HANDS}
    mass_moment={k:sum((np.r_[v[0],np.asarray(p[n]["maps"]["table"])[:3,:3]@v[1:]+
          np.asarray(p[n]["maps"]["table"])[:3,3]*v[0]] for n,v in e.items() if n.startswith(k+"-bogie-")),start=np.zeros(4)).tolist()
          for k in HANDS}
    result=dict(sha=h,mass=mg,moment=mass_moment,stops=stops,rad=rad,
                transitions=transition(ty,stops,rad,G,mg),
                equilibrium={str(x):stance(ty,stops,rad,x) for x in (161.797,166.775)},
                control=stance(ty,stops,rad,161.797,lock="WR"),
                tyre_hull_counts={k:len(v) for k,v in ty.items()})
    a.out.write_text(json.dumps(result,indent=2,default=lambda v:float(v)))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("kit","gear","out"):p.add_argument(k,type=Path)
    p.add_argument("--plate",type=int,default=6)
    run(p.parse_args())
