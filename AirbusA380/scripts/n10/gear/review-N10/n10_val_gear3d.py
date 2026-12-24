#!/usr/bin/env python3
"""Use same-depth stock for support stops and depth-resolved side concealment."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
import shapely as sh
from shapely import affinity as af
from n10_val_bearing import solid
from n10_val_deposit import gear_plate
from n10_val_stance import HANDS,PINX,CENTERS,YL


def slabs(G,p,k):
    maps=p[k]["maps"]
    m=np.asarray(maps["table"] if "table" in maps else maps["fixed"])
    T=[m[0,0],m[0,1],m[2,0],m[2,1],m[0,3],m[2,3]]
    out=[]
    for (z,h),g in solid(G[k]).items():
        yy=sorted(m[1,2]*np.array([z-h,z])+m[1,3])
        out.append((*yy,af.affine_transform(g,T),z))
    return out


def shift(g,ang,x0,z0,seat):
    return af.translate(af.rotate(g,ang,origin=(x0,z0)),*seat)


def clip(pad,bog,center,rad=1.90):
    x,z=center
    c=sh.box(x-7,z-5,x+11,z+9).difference(sh.Point(x,z).buffer(rad,quad_segs=48))
    def csl(a):
        return [(lo,hi,p.intersection(c),Z) for lo,hi,p,Z in a if p.intersects(c)]
    return csl(pad),csl(bog)


def paired(pad,bog,eps=.002):
    out=[]
    for l,h,g,z in pad:
        for ll,hh,gg,zz in bog:
            if min(h,hh)-max(l,ll)>eps:
                out.append((g,gg,(max(l,ll)+min(h,hh))/2,z,zz))
    return out


def first(pairs,center,seat,start,end,limit=.000001):
    # Relative on-slab displacement found on the continuous angular sweep.
    gs=list(dict.fromkeys(r[1] for r in pairs))
    j={g:i for i,g in enumerate(gs)}
    inds=[j[r[1]] for r in pairs]
    P=np.asarray([r[0] for r in pairs],object)
    def hit(a):
        bg=np.asarray([shift(g,a,*center,seat) for g in gs],object)[inds]
        ix=sh.intersection(bg,P)
        areas=sh.area(ix);k=np.argmax(areas)
        return (areas[k]>limit,k,ix[k])
    if not len(gs):return None
    if hit(start)[0]:return dict(angle=start,collision_at_start=True)
    angles=np.linspace(start,end,round(abs(end-start)/.30)+1)
    for l,h in zip(angles,angles[1:]):
        if not hit(h)[0]:continue
        for _ in range(10):
            m=(l+h)/2
            if hit(m)[0]:h=m
            else:l=m
        _,idx,gg=hit(h)
        q=gg.representative_point()
        return dict(angle=h,y=pairs[idx][2],xz=[q.x,q.y],leg_z=pairs[idx][-2],bogie_z=pairs[idx][-1])
    return None


def depth_visible(pad,bog,center,pose,seat,cam,hand):
    sx,sz=cam
    side=1 if hand=="R" else -1
    def mask(lo,hi,g,below=0.,n=4):
        ys=np.linspace(lo,hi,n)
        return sh.union_all([af.translate(g,-sx*y,-sz*y) for y in ys])
    if pose:bog=[(l,h,shift(g,pose,*center,seat),z) for l,h,g,z in bog]
    else:bog=[(l,h,af.translate(g,*seat),z) for l,h,g,z in bog]
    # To match the legacy gate, also build the ideal CAD tyre shadows.
    projected=sh.union_all([mask(l,h,g) for l,h,g,z in bog])
    proj_ideal=projected
    extras=[]
    handname=("W" if center[0]<180 else "B")+hand
    ym=YL[handname]
    for x in CENTERS[handname[0]]:
        p=shift(sh.Point(x,3.5).buffer(3.50,quad_segs=48),pose,*center,seat)
        for sign in (-1,1):
            yy=ym+sign*(2.905 if handname[0]=="W" else 3.125)
            extras.append(mask(yy-1.325,yy+1.325,p,n=10))
    proj_ideal=sh.union_all([projected,*extras])
    mut_p=[]
    for l,h,g,z in pad:
        g=g.intersection(sh.box(center[0]+2.7,-10,center[0]+14,16))
        if not g.is_empty:mut_p.append((l,h,g,z))
    if not mut_p:return dict(area=0.,legacy=0.)
    legacy=sh.union_all([mask(l,h,g) for l,h,g,z in mut_p]).difference(proj_ideal).area
    vis=[]
    for lo,hi,g,z in mut_p:
        yc=side*(hi if side>0 else lo)-.001
        nears=[]
        for l,h,q,k in bog:
            if side*(h if side>0 else l)<=yc:continue
            a,b=(max(l,side*yc),h) if side>0 else (l,min(h,side*yc))
            if b<=a:continue
            nears.append(mask(a,b,q))
        T=mask(lo,hi,g).difference(sh.union_all(nears))
        if T.area>0:vis.append((T,lo,hi,z))
    U=sh.union_all([r[0] for r in vis])
    W=max(vis,key=lambda v:v[0].area) if vis else None
    witnesses=[]
    def depths(groups,u,v):
        ans=[]
        if abs(sx)+abs(sz)<1e-8:
            return [(side*(h if side>0 else l),z) for l,h,g,z in groups if g.covers(sh.Point(u,v))]
        for l,h,g,z in groups:
            a=sh.LineString([(u+sx*l,v+sz*l),(u+sx*h,v+sz*h)])
            q=a.intersection(g)
            if q.is_empty:continue
            coords=sh.get_coordinates(q)
            dd=(coords-[u,v])@np.array([sx,sz])/(sx*sx+sz*sz)
            ans.append((max(side*dd),z))
        return ans
    if not U.is_empty:
        pieces=[g for g in sh.get_parts(U) if g.area>.0004]
        for u,v in [tuple(q.representative_point().coords[0]) for q in sorted(pieces,key=lambda x:-x.area)[:7]]:
            dp=depths(mut_p,u,v)
            if not dp:continue
            (d0,lz)=max(dp)
            db=depths(bog,u,v)
            d1,dz=max(db) if db else (None,None)
            df=depths(pad,u,v)
            # Check not hidden by a closer, unclassified slab of the leg itself.
            if d1 is not None and d1>=d0-.0005:continue
            if df and max(df)[0]>d0+.003:continue
            y=side*d0
            witnesses.append(dict(body=[u+sx*y,y,v+sz*y],leg_print_z=lz,
                                  nearest_bogie_Y=None if d1 is None else side*d1,bogie_print_z=dz,
                                  depth_margin=None if d1 is None else d0-d1))
    return dict(area=U.area,legacy=legacy,worst=None if W is None else dict(
        bounds=W[0].bounds,yp=[W[1],W[2]],leg_z=W[3],patch_area=W[0].area),ray_witness=witnesses[:4])


def bta(pad,bog,C,ext,hang,rad,ph):
    a=sh.Point(C[0]-4.60,C[1]+1.85-ext).buffer(1.6,quad_segs=48)
    B=[(l,h,g.intersection(a),z) for l,h,g,z in pad if z<=.700001 and g.intersects(a)]
    # Crop rigid bogie outlines well beyond all possible nearest sections.
    L=sh.box(C[0]-9,C[1]-3,C[0]+2,C[1]+6)
    Bg=[(l,h,g.intersection(L),z) for l,h,g,z in bog if g.intersects(L)]
    ans={}
    for mode in ("centre","loaded","reachable"):
        W=None
        for ang in np.r_[np.arange(0,hang,.25),hang]:
            if mode=="centre":seat=np.zeros(2)
            elif mode=="loaded":seat=rad*np.array([0.,1.])
            else:
                # Full directional envelope of current axial radial play; the
                # separately measured stop ray is explicitly checked too.
                phi=np.deg2rad(ph)
                seat=rad*np.array([np.cos(phi),np.sin(phi)])
                if ang<.001:seat=rad*np.array([0.,1.])
            for l,h,g,z in Bg:
                T=shift(g,ang,*C,seat)
                for ll,hh,gg,zz in B:
                    dy=max(ll-h,l-hh,0.)
                    if W is not None and dy>W[0]:continue
                    dxz=T.distance(gg)
                    d=math.hypot(dy,dxz)
                    if W is None or d<W[0]:W=(d,ang,dy,dxz,z,zz,T,gg,max(l,ll),min(h,hh),seat)
        if W:
            d,ang,dy,dxz,bz,pz,T,gg,yl,yh,st=W
            from shapely.ops import nearest_points
            v,w=nearest_points(T,gg);yy=(yl+yh)/2
            ans[mode]=dict(gap=d,theta=ang,dy=dy,dxz=dxz,leg_z=pz,bogie_z=bz,
                           leg_xyz=[w.x,yy,w.y],bogie_xyz=[v.x,yy,v.y],seat=st.tolist())
    return ans


def run(a):
    p={r["name"]:r for r in json.loads((a.gear/"parts.json").read_text())["parts"]}
    def layers(pp,pl,op):
        return gear_plate(a.kit,pp,{k:v for k,v in p.items() if v["plate"]==pl},a.gear/"sliced.3mf",op)[1]
    G=layers(5,"G1W",1)|layers(6,"G1A",2)|layers(8,"C1",3)
    B=json.loads((a.gear/"g1-gates.json").read_text())["pivot"]
    report={}
    for k in HANDS:
        hand=k[1];t=k[0];C=(PINX[t],3.50)
        S0=slabs(G,p,k+"-leg-lower");S1=slabs(G,p,k+"-bogie-A");S2=slabs(G,p,k+"-bogie-B")
        # Restrict first-contact search to the same axial slabs. Journal itself
        # is deliberately excised so that its bearing is not reported as a stop.
        pad,bog=clip(S0,S1+S2,C);pa=paired(pad,bog);cal=B[k]
        rad=cal["stop"]["seat_c"];phi=cal["stop"]["resultant_deg"]
        rule=18.5 if t=="W" else 12.
        centers=[rad*np.array([math.cos(math.radians(phi+f)),math.sin(math.radians(phi+f))]) for f in range(-30,31,10)]
        sweep=[first(pa,C,c,0,rule+5) for c in centers]
        q=rad*np.array([-.173648,.984808])
        free=[first(pa,C,c,0,-8) for c in ([0.,0.],*centers[3:4],q)]
        record=dict(sector=sweep,free=free,side={},owner={})
        record["bta"]=bta(S0,S1+S2,C,0.,cal["stop"]["hang"],rad,phi)
        if hand=="R":
            for name in ("stop","free"):
                AX=slabs(G,p,f"CTL-{name}-{t}")
                Pn,Bn=clip(S0,AX+S2,C);pair=paired(Pn,Bn)
                cr=first(pair,C,centers[3] if name=="stop" else q,0,rule+5 if name=="stop" else -8)
                record[name+"_control"]=cr
        if k=="WR":
            record["bta_control"]=bta(slabs(G,p,"CTL-bta-W"),S1+S2,C,.4,cal["stop"]["hang"],rad,phi)
        for name,(cam,sgn) in {"side":((0.,0.),1),"owner":((.169/.966,.196/.966),1)}.items():
            for pose,angle,seat in (("table",0.,q),("hang",cal["stop"]["hang"],centers[3])):
                cdir=cam if hand=="R" else (-cam[0],-cam[1])
                rr=depth_visible(S0,S1+S2,C,angle,seat,cdir,hand)
                record[name][pose]=rr
        if hand=="R" and t=="B":
            # Lateral extension anchored to a real deposited tail slab. Test
            # several candidate centers (all still inside the declared tyre shadow).
            alternatives=[]
            for l,h,g,z in S0[::3]:
                for x in np.linspace(C[0]+3.,C[0]+4.2,9):
                    for zz in np.linspace(C[1]+.3,C[1]+1.7,8):
                        bump=sh.Point(x,zz).buffer(.25,quad_segs=24)
                        if g.intersection(bump).area<.095:continue
                        test=[(h,YL[k]+5.10,bump,z)]
                        s=depth_visible(test,S1+S2,C,0.,q,(0.,0.),hand)
                        if s["legacy"]>1e-4 or s["area"]<.14:continue
                        o=depth_visible(test,S1+S2,C,0.,q,(.169/.966,.196/.966),hand)
                        alternatives.append(dict(x=x,z=zz,y=[h,YL[k]+5.10],print_z=z,side=s,owner=o))
                        if o["legacy"]<=1e-4:break
                    if alternatives and alternatives[-1]["owner"]["legacy"]<=1e-4:break
                if alternatives and alternatives[-1]["owner"]["legacy"]<=1e-4:break
            record["foremost_stop_control"]=sorted(alternatives,key=lambda a:a["owner"]["legacy"])[:1]
        report[k]=record
    a.out.write_text(json.dumps(report,indent=2,default=lambda v:float(v)))


if __name__=="__main__":
    q=argparse.ArgumentParser()
    for k in ("kit","gear","out"):q.add_argument(k,type=Path)
    run(q.parse_args())
