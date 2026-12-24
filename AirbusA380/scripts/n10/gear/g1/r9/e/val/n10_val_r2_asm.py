#!/usr/bin/env python3
"""Reconstruct nominated assembly intersections from actual bead slabs."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af
from n10_val_r2_gear import src
from n10_val_gear3d import first,paired,shift,slabs
from n10_val_bearing import solid
from n10_val_stance import HANDS,PINX,stance,tyre_index


def tube_joint(upper,lower):
    V=0.; at=[]; peak=0.
    for z,h,u in upper:
        if z-h>=max(g.bounds[3] for _,_,g,_ in lower):continue
        x1,_,x2,_=u.bounds
        n=max(1,int(np.ceil(h/.005)))
        for zz in np.linspace(z-h+h/(2*n),z-h/(2*n),n):
            line=sh.LineString([(x1-.01,zz),(x2+.01,zz)])
            for lo,hi,b,Z in lower:
                if not b.bounds[1]<=zz<=b.bounds[3]:continue
                v=b.intersection(line)
                for d in sh.get_parts(v):
                    if d.geom_type!="LineString" or d.length<1e-8:continue
                    xx,_,XX,_=d.bounds
                    h0=u.intersection(sh.box(xx,lo,XX,hi));volume=h0.area*h/n
                    V+=volume
                    if h0.area>peak:
                        w=h0.representative_point();at=[w.x,w.y,zz,Z,z]
                        peak=h0.area
    return dict(V=V,witness=at,peak_area=peak)


def run(d):
    p,G,_,sha=src(d);o={}
    v=json.loads((d/"g1-gates.json").read_text())["pivot"]
    for k in HANDS:
        ln=k+"-leg-lower";up=k+"-leg-upper"
        leg=slabs(G,p,ln);med=np.array(p[up]["maps"]["fixed"])[:3,3]
        U=[(z+med[2],h,af.translate(g,*med[:2])) for (z,h),g in solid(G[up]).items() if not g.is_empty]
        o[k]=dict(gland=tube_joint(U,leg))
        C=(PINX[k[0]],3.50)
        A=v[k]["stop"]; th=A["hang"]; n=np.deg2rad(A["resultant_deg"])
        both=[]
        for j in "AB":
            b=slabs(G,p,k+"-bogie-"+j)
            both+=b
            for tag,ang,s in (("nominal",4.,[0.,0.]),("loaded",th,np.array([np.cos(n),np.sin(n)])*A["seat_c"])):
                pol=[]
                for yl,yh,Q,z in b:
                    r=shift(Q,ang,*C,s)
                    for l,h,P,L in leg:
                        v0=min(yh,h)-max(yl,l)
                        if v0<1e-7:continue
                        q=r.intersection(P)
                        for t in sh.get_parts(q):
                            if t.area<1e-7:continue
                            w=t.representative_point()
                            pol.append([t.area*v0,w.x,(max(l,yl)+min(h,yh))/2,w.y,L,z])
                stop0=[w for w in pol if w[1]-C[0]>=3.]
                rest=[w for w in pol if w[1]-C[0]<3.]
                o[k][tag+j]=dict(stopV=sum(w[0] for w in stop0),otherV=sum(w[0] for w in rest),
                                 stop=max(stop0,default=[]),elsewhere=max(rest,default=[]))
        pin=sh.box(C[0]-2.75,C[1]-2.75,C[0]+2.75,C[1]+2.75)
        rear=sh.box(C[0]+3.,C[1]-2.,C[0]+11.,C[1]+3.)
        def qps(region):
            def clips(q):
                return [(l,h,g.intersection(region),z) for l,h,g,z in q if g.intersects(region)]
            return paired(clips(leg),clips(both))
        P=qps(pin);S=qps(rear);direction=np.array([np.cos(n),np.sin(n)])
        def maxplay(theta,direction=direction):
            seen=list(dict.fromkeys(r[1] for r in P));ix={g:i for i,g in enumerate(seen)}
            g=np.array([r[0] for r in P]);i=[ix[r[1]] for r in P]
            q=[shift(p,theta,*C,[0.,0.]) for p in seen]
            def hit(r):
                l=np.array([af.translate(p,*(r*direction)) for p in q])[i]
                return sh.area(sh.intersection(l,g)).max(initial=0.)>1e-6
            a,b=0.,.21
            for _ in range(13):
                mid=(a+b)/2
                if hit(mid):b=mid
                else:a=mid
            return a
        h=None;r=None;ang=th
        for _ in range(4):
            r=maxplay(ang)
            h=first(S,C,r*direction,0.,7.)
            if h is None:break
            ang=h["angle"]
        o[k]["coupled"]=dict(contact=h,permitted_radial=r,nominal_seat_radial=A["seat_c"],
                              upward_radial=maxplay(0.,np.array([0.,1.])))
    k1={k:o[k]["coupled"]["contact"]["angle"] for k in HANDS}
    ty=tyre_index(G,p)
    rr={k:o[k]["coupled"]["upward_radial"] for k in HANDS}
    return dict(sha=sha,hands=o,stance_exact_radial={str(x):stance(ty,k1,rr,x) for x in (161.797,166.775)})


if __name__=="__main__":
    d,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(run(d),indent=2,default=float))
