#!/usr/bin/env python3
"""Reproduce the packed closed-eye / pin stock, including axial extremes."""
import argparse
import json
import math
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely as sh
from shapely import affinity
from shapely.ops import nearest_points
from scipy.optimize import minimize
from n10_val_deposit import gear_plate

HANDS=("WR","WL","BR","BL")


def solid(g):
    gg=defaultdict(list)
    for (z,h,t),p in g.items():gg[z,h].append(p)
    return {k:sh.union_all(v) for k,v in sorted(gg.items())}


def hole(g,c):
    for p in sh.get_parts(g):
        if p.geom_type!="Polygon":continue
        for r in p.interiors:
            p0=sh.Polygon(r)
            if p0.covers(sh.Point(c)):return p0,p
    return None,None


def pin(g,c):
    for p in sh.get_parts(g):
        if p.covers(sh.Point(c)) and p.area<8:return p
    return None


def radii(p,c):
    t=sh.get_coordinates(p.exterior)-c
    return p.exterior.distance(sh.Point(c)),np.hypot(*t.T).max()


def top(g,q):
    return max(z for z,h in g if g[z,h].covers(sh.Point(q)))


def fit(allg,p,Pn,A,B,world,eg=None):
    E,a,b=map(lambda k:solid(allg[k]),(Pn,A,B))
    cen=np.asarray(p[Pn]["t"])
    eyes={k:hole(g,cen) for k,g in E.items()}
    ec=np.array([list(r.centroid.coords)[0] for r,_ in eyes.values() if r is not None]).mean(0)
    ac=np.asarray(p[A]["t"])
    def slab(g,k):
        u=np.asarray(p[k]["t"]);d=p[k]["info"]["s"]
        span=6.35 if k.startswith("W") else 10.60
        return (top(g,u+[0,-d*1.95]),top(g,u+[-span+1.,0.]))
    A0,A1=slab(a,A);B0,B1=slab(b,B)
    t=max(z for z,h in E);play=A1-A0+B1-B0-t
    pins={k:pin(g,ac) for k,g in a.items() if k[0]>A0+.001}
    pc=np.array([list(g.centroid.coords)[0] for g in pins.values() if g is not None]).mean(0)
    P={k:radii(g,pc) for k,g in pins.items() if g is not None}
    Q={k:radii(g,ec) for k,(g,_) in eyes.items() if g is not None}
    groups={}
    for s in (0.,play/2,play):
        rows=[]
        for (z,h),(rin,rout) in Q.items():
            u0=z-h+s+A0;u1=z+s+A0
            cand=[(k,w) for k,w in P.items() if min(u1,k[0])-max(u0,k[0]-k[1])>.0100001]
            if not cand:continue
            hi=max(cand,key=lambda q:q[1][1])
            lo=min(cand,key=lambda q:q[1][0])
            rows.append(dict(z=z,pin_z=hi[0][0],radial_cons=rin-hi[1][1],radial_upper=rout-lo[1][0],
                             interior=z>=.36 and z<=t-.12+1e-6))
        groups[str(round(s,4))]=rows
    C=[(z,r.exterior.distance(g.exterior) if r else None) for (z,h),(r,g) in eyes.items()]
    bias={}
    reachable=None
    if eg is not None:
        be=[];vol=0
        M=np.asarray(p[A]["maps"]["table"])
        pb=M[:3,:3]@np.r_[pc,A0]+M[:3,3]
        for k in (A,B):
            v=eg[k];m=np.asarray(p[k]["maps"]["table"])
            be.append((m[:3,:3]@v[1:]+m[:3,3]*v[0]))
            vol+=v[0]
        Cg=np.sum(be,axis=0)/vol
        b,h=(pb-Cg)[[0,2]]
        rr=max(rout for (z,hl),(rin,rout) in Q.items() if z>=.36 and z<=t-.12+1e-6)
        gap=max(x["radial_upper"] for x in groups[str(round(play/2,4))] if x["interior"])
        def fac(a,b):
            a=math.radians(a)
            return (b*math.cos(a)-h*math.sin(a)-gap)/(.4*rr)
        bias=dict(mass=vol,cg=Cg.tolist(),pin=pb.tolist(),b=b,h=h,
                  r_max=rr,p=gap,hang=fac(world,b),level=fac(0.,b),control=fac(world,0.))
        # If the radial bound falls near or below the specification, check exact
        # containment and boundary-to-boundary play on the actual angular sweep.
        me=np.asarray(p[Pn]["maps"]["fixed"])[np.ix_([0,2],[0,1])]
        ma=np.asarray(p[A]["maps"]["table"])[np.ix_([0,2],[0,1])]
        ex=lambda g,c,m: affinity.affine_transform(g,[*m.ravel(),*(-m@c)])
        hi=18.5 if A[0]=="W" else 12.0
        for s in np.linspace(0,play,7):
            for (z,h),(rin,rout) in Q.items():
                u0=z-h+s+A0;u1=z+s+A0
                cand=[(k,w) for k,w in P.items()
                      if min(u1,k[0])-max(u0,k[0]-k[1])>.0100001 and rin-w[1]<.093]
                if not cand:continue
                E0=ex(eyes[z,h][0],ec,me)
                for k,r in cand:
                    A0g=ex(pins[k],pc,ma)
                    for th in np.r_[np.arange(-3,hi,.20),hi]:
                        Ah=affinity.rotate(A0g,th,origin=(0,0))
                        ds=E0.boundary.distance(Ah.boundary) if E0.covers(Ah) else -Ah.difference(E0).area
                        if reachable is None or ds<reachable[0]:
                            reachable=(ds,z,k[0],s,th,E0,Ah)
        if reachable:
            ds,z,zp,s,th,E0,Ah=reachable
            ep,ap=nearest_points(E0.exterior,Ah.exterior)
            bias.update(exact_min=dict(gap=ds,eye_z=z,pin_z=zp,angle=th,axial_shift=s,
                                      eye_print_xy=(me.T@np.array(ep.coords[0])+ec).tolist()))
            if A.startswith("BL-"):
                check=[]
                for (e_z,e_h),(rin,rout) in Q.items():
                    e0=ex(eyes[e_z,e_h][0],ec,me)
                    for ppz,pw in P.items():
                        if min(e_z+s+A0,ppz[0])-max(e_z-e_h+s+A0,ppz[0]-ppz[1])>.0100001:
                            a0=affinity.rotate(ex(pins[ppz],pc,ma),th,origin=(0,0))
                            check.append((e0,a0))
                def cost(x):
                    return -min(e0.boundary.distance(a0.boundary) if e0.covers(a0) else
                                -a0.difference(e0).area for e0,aa in check
                                for a0 in (affinity.translate(aa,*x),))
                opt=minimize(cost,np.zeros(2),method="Powell",bounds=[(-.08,.08),(-.08,.08)],
                             options={"xtol":.00001,"ftol":.00001})
                bias["best_recenter_for_BL_witness"]=dict(translation=opt.x.tolist(),gap=-opt.fun)
    return dict(paddle_t=t,closed=len(Q),layers=len(E),axial_play=play,axial_side=play/2,
                eye_center=ec.tolist(),pin_center=pc.tolist(),wall=C,bands=groups,bias=bias)


def run(a):
    p={r["name"]:r for r in json.loads((a.gear/"parts.json").read_text())["parts"]}
    def layer(pp,pl,op):
        return gear_plate(a.kit,pp,{k:v for k,v in p.items() if v["plate"]==pl},a.gear/"sliced.3mf",op)
    H0,L0,S0,E0=layer(5,"G1W",1)
    H1,L1,S1,E1=layer(6,"G1A",2)
    H2,L2,S2,E2=layer(8,"C1",3)
    L=L0|L1|L2
    groups={k:fit(L,p,k+"-leg-lower",k+"-bogie-A",k+"-bogie-B",8.5 if k[0]=="W" else 2,E1) for k in HANDS}
    groups["fit-control"]=fit(L,p,"CTL-fit-W","WR-bogie-A","WR-bogie-B",8.5)
    eg=solid(L["CTL-cap-W"])
    cx=p["CTL-cap-W"]["t"]
    groups["cap-control"]=dict(closed=[z for (z,h),g in eg.items() if hole(g,cx)[0] is not None],layers=len(eg))
    groups["support_in_bogies_or_lower_legs"]={k:len(v) for k,v in (S0|S1).items()
        if "-leg-lower" in k or "-bogie-" in k}
    groups["hashes"]=[H0,H1,H2]
    a.out.write_text(json.dumps(groups,indent=2,default=lambda x:float(x)))


if __name__=="__main__":
    q=argparse.ArgumentParser()
    for k in ("kit","gear","out"):q.add_argument(k,type=Path)
    run(q.parse_args())
