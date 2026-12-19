"""Physical alternatives for the six closure datums (no carriage or index design).
Search on archived real pan/fixture stock; keep an old pair if no measured
matched pad, backing, return and aperture lane are better. No stock clipping.
Run: python -B -m wb7_closure_seats stage3 search1 R|L
"""
import sys
sys.dont_write_bytecode=True
import re
import numpy as np
from shapely.geometry import Polygon
from wb7_closure import (d, OWNERS, EDGES, source, base, fixtures, OUT, ROI, EPS,
                         outline, source_mesh, stage)
from wb6_relief import original
from wb5_door_gauge import spinning
from stock import post


def project(m):
    p=Polygon()
    for loop in m.project().to_polygons():
        q=Polygon(loop)
        p=p.symmetric_difference(q if q.is_valid else q.buffer(0))
    return p


def index(h):
    p,lock=source()["source_J2"]
    assert d.sha(p)==lock
    j=d.read(p)["local"][h]
    return d.union(source_mesh(*j[k]) for k in ("indexlow","indexhigh","indexweb"))


def candidate(h,e,i,spec):
    w=fixtures(h)[0][e]
    if spec is None:
        return w["seats"][i],w["fixed"]["seat-web"+str(i)]
    x,y,side=spec; c,axis,v,_=d.fr(w["card"])
    hh=d.underside(h,x,y);t=d.sheet(h)[2]
    P=np.array([x,y,hh+t+.88])
    n=v*(c[2]-P[2])+d.Z*((P-c)@v)
    n/=np.linalg.norm(n)
    r=.594 if i<2 else .535
    pad=post(P-.48*n,P,r)
    foot=P.copy();foot[:2]-=.47*n[:2];foot[2]=d.underside(h,*foot[:2])+t-.18
    pad+=d.bar(P-.40*n,foot,.33)
    stop=post(P,P+.62*n,.735 if i<2 else .605)
    hole=pilot=None
    if i<2:
        g=.08 if i==1 else 0.
        holes=[post(P+s*axis-.08*n,P+s*axis+.70*n,.374) for s in (-g,g)]
        hole=d.md.Manifold.batch_hull(holes)
        stop-=hole
        pilot=post(P-.035*n,P+.425*n,.30);pad+=pilot
    toe=P+(.59 if i<2 else .47)*side*axis+.40*n
    if e=="fore":
        upper=c+1.53*d.Z
    else:
        upper=np.array([110.74,6.60,13.18])
    kn=toe.copy();kn[2]=upper[2]
    web=d.bar(toe,kn,.255)+d.bar(kn,upper,.30)
    return dict(pad=pad,stop=stop,hole=hole,pilot=pilot,point=P,normal=n),web


def rebore(h,w,i,seat,web,option):
    """Matched seated annulus and pilot, with ≥.45 CAD wall even at the
    slotted end. Translate BOTH faces, restore the toe into its real sheet;
    do not 'fix' a thin annulus by filling its port."""
    lift,pin=option[:2]
    dx,dy=option[2:] or (0.,0.)
    c,axis,v,_=d.fr(w["card"])
    P=seat["point"].copy();P[:2]+=[dx,dy]
    P[2]+=lift+d.underside(h,*P[:2])-d.underside(h,*seat["point"][:2])
    n=v*(c[2]-P[2])+d.Z*((P-c)@v);n/=np.linalg.norm(n)
    run=.08 if i==1 else 0.
    inner=pin+.074;outer=inner+.465
    def capsule(r,a,b):
        return d.md.Manifold.batch_hull([post(P+s*axis+a*n,P+s*axis+b*n,r) for s in (-run,run)])
    hole=capsule(inner,-.08,.72)
    stop=capsule(outer,0,.62)-hole
    pilot=post(P-.035*n,P+.425*n,pin)
    land=P-.40*n;toe=P.copy();toe[:2]-=.47*n[:2]
    toe[2]=d.underside(h,*toe[:2])+d.sheet(h)[2]-.18
    pad=post(P-.48*n,P,.594)+pilot+d.bar(land,toe,.33)
    # Attach the replacement to the backed side of the original stay.
    side=w["card"]["seat_sides"][i]
    q=seat["point"]+.59*side*axis+.40*seat["normal"]
    q1=P+.59*side*axis+.40*n
    if np.linalg.norm(q-q1)>.0001:web=web+d.bar(q,q1,.255)
    return dict(pad=pad,stop=stop,hole=hole,pilot=pilot,point=P,normal=n,
                pin=pin,inner=inner,outer=outer,slot=run),web


def build(h,pans,selected,collars=None,tangs=False):
    old,baseframe=fixtures(h);ix=index(h)
    assert d.vol((baseframe+ix)-base(h)[1]["shared-support"])<1e-6
    assert d.vol(base(h)[1]["shared-support"]-(baseframe+ix))<1e-6
    fixed=[original(h)[2]];parts={};zones={}
    for e,w in old.items():
        moving={n:m for n,m in w["moving"].items() if not n.startswith("seat")}
        fx={n:m for n,m in w["fixed"].items() if not n.startswith("seat")}
        moving["sheet"]=pans[e];seats=[]
        if tangs and e=="fore":
            # The inherited turned fore tangs measured only .390 in Z. Keep
            # their actual .465-wide span, axis, mouth, bore, head, and full
            # positive root; symmetrically build their depth to .490.
            _,_,_,T=d.fr(w["card"])
            for i,sg in enumerate((-1,1)):
                for side in (-1,1):
                    ly=sg*(w["card"]["a"]-.17)
                    pad=d.tf(d.box([ly,side*.61,-1.03],[-sg*.20,side*1.075,-.54]),T)
                    moving["jaw"+str(i)]+=pad
        for i,spec in enumerate(selected[e]):
            q,web=candidate(h,e,i,spec)
            if collars and i<2 and collars[e][i] is not None:
                q,web=rebore(h,w,i,q,web,collars[e][i])
            moving["seat"+str(i)]=q["pad"];fx["seat"+str(i)]=q["stop"]
            fx["seat-web"+str(i)]=web;seats.append(q)
        fixed.extend(fx.values())
        zones[e]=dict(w,moving=moving,fixed=fx,seats=seats)
        parts[e+"-leaf"]=d.union(moving.values())
    frame=d.union(fixed)
    parts["shared-support"]=frame+ix
    return parts,zones,frame


def collars(src,sub,h):
    assert re.fullmatch("collars[1-9][0-9]*",sub) and h in ("L","R")
    root=OUT/sub/h;root.mkdir(exist_ok=False,parents=True)
    p={e:source_mesh(*d.read(stage(src)/"gauges.json")["two"][h][e+"-sheet"]) for e in EDGES}
    H=source_mesh(*d.read(stage(src)/"owners.json")["two"][h]["host"])
    sel=d.read(stage(src)/"selected-seats.json")[h]["selected"]
    opts={e:[None,None] for e in EDGES};records=[]
    for e,i in [(e,i) for e in EDGES for i in (0,1)]:
        s,z,_=build(h,p,sel,opts);w=z[e];other="fore" if e=="aft" else "aft"
        sk="seat"+str(i);wk="seat-web"+str(i)
        rest=d.union([original(h)[2],index(h),*z[other]["fixed"].values(),
                      *[m for n,m in w["fixed"].items() if n not in (sk,wk)]])
        body=lambda a,skip:d.union([d.bend(a,.135),*[m for n,m in a["moving"].items() if n not in ("catch",skip)]])
        M=[d.localmat(w,t) for t in np.linspace(0,1,65)]
        u=body(w,sk);v=body(z[other],None)
        moving=[d.tf(u,m) for m in M]+[d.tf(v,d.localmat(z[other],t)) for t in np.linspace(0,1,65)]
        tr=[]
        shifts=[(0.,0.)]
        if (e,i)==("aft",1):
            shifts += [(.15,0),(-.15,0),(0,.14),(0,-.14),(.19,.12),(-.19,-.12)]
        for dx,dy in shifts:
            for lift,pin in [(a,b) for a in (0.,.12,.24,.38,.55,-.12) for b in (.30,.27,.25,.24)]:
                opt=[lift,pin,dx,dy]
                q,web=rebore(h,w,i,w["seats"][i],w["fixed"][wk],opt)
                fx=q["stop"]+web;pad=q["pad"];row=dict(option=opt)
                tr.append(row)
                row["closed"]=max(d.common(pad,fx+rest),d.common(fx,s[other+"-leaf"]),
                                  d.common(fx,u),d.common(pad,H))
                if row["closed"]>EPS:continue
                row["root"]=d.common(pad,p[e]);row["back"]=d.common(web,q["stop"])
                if row["root"]<.02 or row["back"]<.02:continue
                row["fixed_in_released_arc"]=max(d.common(b,fx) for b in moving)
                if row["fixed_in_released_arc"]>EPS:continue
                obs=rest+fx;ms=[d.tf(pad,m) for m in M]
                row["moving_in_released_arc"]=max(d.common(m,obs) for m in ms)
                if row["moving_in_released_arc"]>EPS:continue
                row["opposite_leaf_min"]=min(d.distance(m,v,.17) for m in ms[::4] for v in moving[65::4])
                if row["opposite_leaf_min"]<.1501:continue
                opts[e][i]=opt;break
            if opts[e][i] is not None:break
        records.append(dict(edge=e,index=i,trials=tr))
        print("WALL DATUM",h,e,i,opts[e][i],len(tr),flush=True)
    d.put(root/"selected.json",dict(source_stage=src,hand=h,selected=opts,trials=records))


def search(src,sub,h):
    assert re.fullmatch("search[1-9][0-9]*",sub) and h in ("L","R")
    root=OUT/sub/h;root.mkdir(exist_ok=False,parents=True)
    maps=d.read(stage(src)/"gauges.json")["one"][h]
    pans={e:source_mesh(*maps[e+"-sheet"]) for e in EDGES}
    old,frame=fixtures(h); ac=outline(h,"one")
    # Two distinct stations, independent of the conductor's actual path.
    # This union costs conservatism but does not miss ANY vertical phase at
    # these XY crossings. An upper roof stay is tested in 3D below instead.
    covers=[spinning(h,"rotor"+str(i),0.,9.,11.)[0].translate((x,y,0.))
            for i in range(3) for x,y in ((3.60,-.95),(3.50,-.90))]
    wheels=project(d.union(covers))
    H=source_mesh(*d.read(stage(src)/"owners.json")["one"][h]["host"])
    outside=d.box([94,.2,-1],[115,15,28])-d.air(h)
    sts={e:[None]*3 for e in EDGES};ledger=[]
    # Between axle stations at the actual crossing, not through the tyres.
    spots={"fore":[(102.55,5.84),(102.78,6.12),(103.12,6.84),(102.53,7.04),
                   (103.05,5.86),(107.18,6.05),(107.38,6.80),(106.98,7.10),
                   (101.95,6.26),(102.34,6.54),(103.32,7.03),(107.12,5.66)],
           "aft":[(108.60,6.49),(108.73,6.85),(108.89,7.10),(108.80,5.95),
                  (111.59,6.05),(111.45,7.29),(111.67,7.17),(111.59,5.56),
                  (108.92,7.41),(108.62,7.21),(111.62,6.69),(111.78,7.02)]}
    ix=index(h);tie=original(h)[2]
    for e,i in [("aft",0),("fore",2),("fore",0),("aft",2),("fore",1),("aft",1)]:
        s,z,_=build(h,pans,sts);w=z[e];other="fore" if e=="aft" else "aft"
        sk="seat"+str(i);wk="seat-web"+str(i)
        rest=d.union([*z[other]["fixed"].values(),tie,ix,*[m for n,m in w["fixed"].items() if n not in (sk,wk)]])
        body=lambda zone,skip: d.union([d.bend(zone,.135),*[m for n,m in zone["moving"].items() if n not in ("catch",skip)]])
        ur=body(w,sk);vr=body(z[other],None)
        transforms=[d.localmat(w,t) for t in np.linspace(0,1,33)]
        mv=[d.tf(ur,M) for M in transforms]
        mv+= [d.tf(vr,d.localmat(z[other],t)) for t in np.linspace(0,1,33)]
        bb=d.box([94,1,0],[114,14,12.46])
        prev=w["seats"][i];initial=wheels.distance(project((prev["stop"]+w["fixed"][wk])^bb))
        opts=[]
        for x,y in spots[e]:
            for side in (-1.,1.):
                spec=[x,y,side];q,web=candidate(h,e,i,spec);g=q["stop"]+web
                gap=wheels.distance(project(g^bb))
                if gap<.15 or gap<initial+.005:continue
                opts.append((-min(gap,.50),np.linalg.norm(np.array([x,y])-prev["point"][:2]),spec,gap))
        trials=[];sel=None
        for _,_,spec,gap in sorted(opts):
            q,web=candidate(h,e,i,spec);g=q["stop"]+web;pad=q["pad"]
            ar=d.common(pad.translate(.004*q["normal"]),q["stop"])/.004
            pts=[q["point"] if u==i else a["point"] for u,a in enumerate(w["seats"])]
            a,b=np.array(pts)[1:,:2]-np.array(pts)[0,:2];atlas=abs(a[0]*b[1]-a[1]*b[0])/2
            chk=dict(s=spec,lane=gap,area=ar,triangle=atlas,root=d.common(pad,pans[e]),
                     purchase=d.common(web,rest),closed=d.common(pad,rest+g),
                     offplan=(project(pad+g)-ac).area,skin=d.distance(g,outside,1.),
                     host_moving=d.common(pad,H))
            trials.append(chk)
            if (ar<.50 or atlas<1.10 or chk["root"]<.02 or chk["purchase"]<.02 or
                chk["closed"]>EPS or chk["offplan"]>1e-7 or chk["skin"]<.601 or chk["host_moving"]>EPS):
                continue
            chk["fixed_interference"]=max(d.common(q0,g) for q0 in mv)
            if chk["fixed_interference"]>EPS:continue
            obs=rest+g; moving=[d.tf(pad,M) for M in transforms]
            chk["moving_interference"]=max(d.common(q0,obs) for q0 in moving)
            if chk["moving_interference"]>EPS:continue
            if min(d.distance(m,v,.21) for m in moving for v in mv[33:])<.1501:continue
            sts[e][i]=spec;sel=chk;break
        ledger.append(dict(edge=e,index=i,previous_lower_column_plan_gap=initial,
                           finite_xy_side_trials=2*len(spots[e]),shortlist=len(opts),
                           trials=trials,selected=sel))
        print("SEAT SEARCH",h,e,i,initial,None if sel is None else (sel["s"],sel["lane"]),flush=True)
    d.put(root/"selected.json",dict(source_issue=source()["source_J2"],stage=src,hand=h,selected=sts,
          trials=ledger,scope="Finite datum choices, not a global impossibility proof. Actual whole support and both leaves required for operating clearance."))


if __name__=="__main__":
    (collars if sys.argv[2].startswith("collars") else search)(*sys.argv[1:])
