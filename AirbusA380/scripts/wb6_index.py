"""§18.13i B, final aircraft mm. Physical J2 parts, not a simulator joint limit.

python -B wb6_index.py issue NEW_DIR [--variant neutral|low|wide]
All local construction is in +|WS|, including on the left. The overlay contains
complete, already-handed owners. Only the contact masks are separate *gauges*.
The original truck supplies the +17.70 flank. No change to a wheel, hinge,
station, native panel, ground stop, pin, four-bar endpoint or service article.
"""
import argparse
import math
import sys
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from option_a_four import (SEL, MIR, I, FP, md, frame, tf, rot, tr, xyz, vol, bounds, vv,
                           read, put, sha, archive, source_mesh, common, distance, union, hull,
                           bits, delta)
from option_a_installed import axes

ROOT = SEL.parent
BASE = ROOT/"run5/integrated3"
ISS = "cb555059ac2905f281551344de710b22bbdd6d4336c822d925c685221bb9ab8b"
REL = ROOT/"run6/relief"
RHASH = "2fa4962d71b2a266a536a1b33fb541acf157cd3db6aecd3612112e9ee137369c"
J, AXLES = axes()[0]["B"]
X, Y, Z = np.eye(3)
INPUT = (-3.44, 95.)
FACE = 17.70
ALPHA, RI, RO, DELTA = 62., 1.15, 2.00, 13.
Y0,Y1 = -3.08,-1.56
LANE = (-3.08,-2.13)
GOAL = .15
PROFILES = {"neutral":(-.70,.70), "low":(-3.44,-2.69), "wide":(-1.68,1.68)}


@lru_cache(None)
def source():
    if sha(BASE/"issued.json")!=ISS or sha(REL/"owners.json")!=RHASH:
        raise ValueError("unrecognised integrated3 or selected R5 owner map")
    return read(BASE/"issued.json")


@lru_cache(None)
def orig(h,n):
    a=source(); row=a["rows"]["B"+h+":"+n]
    return tf(source_mesh(*a["assets"][row["n"]]),MIR[h]@np.asarray(row["T"]))


@lru_cache(None)
def relief(h,n):
    return source_mesh(*read(REL/"owners.json")[h][n])


def dmove(h,c):
    return frame(source()["routes"]["B"+h],float(c),"truck")[:3,3]


def polar(r,a):
    q=math.radians(a)
    return r*np.array([math.cos(q),0.,math.sin(q)])


S=polar(1.,ALPHA)
V=np.cross(-Y,S)


def castpoly(points,lo,hi):
    """Local X/Z polygon extruded along y; reflected polygon is handled by FS."""
    T=np.eye(4);T[:3,:3]=np.column_stack((X,Z,-Y));T[:3,3]=J+hi*Y
    p=np.asarray(points)
    return tf(md.CrossSection([p[:,[0,2]]],md.FillRule.EvenOdd).extrude(hi-lo),T)


def wedgepts(ri,ro,a,b,step=1.):
    th=np.linspace(a,b,1+max(1,math.ceil(abs(b-a)/step)))
    return np.array([*[polar(ro,t) for t in th],*[polar(ri,t) for t in th[::-1]]])


def sector(ri,ro,a,b,lo,hi):
    return castpoly(wedgepts(ri,ro,a,b),lo,hi)


def block(c,size):
    return md.Manifold.cube(size,True).translate(c)


def web(stations):
    boxes=[block(c,s) for c,s in stations]
    return union(hull(a,b) for a,b in zip(boxes,boxes[1:]))


def stop(h,width=.78):
    # Native B leverage flank: a ruled SOURCE facet (r3.72..5.22 at -5.2°).
    # A thin rib follows the dog even beyond initial contact: +95° must still
    # have a real exclusion witness rather than an unreachable-angle assertion.
    dog=orig(h,"truck")^sector(3.70,5.24,-16.,-5.1998,-.38,.38)
    a=FACE-5.2
    pad=sector(3.714,5.228,a,a+12.,-width/2,width/2)
    rail=sector(4.28,5.06,a+10.,92.,-width/2,width/2)
    arm=web([(J+[.0,-.58,2.45],[1.16,1.35,.86]),
             (J+[2.70,-.34,2.65],[1.,1.24,.88]),
             (J+polar(4.46,33.),[.85,width,.8])])
    mask=pad+rail
    assert common(arm,orig(h,"yoke"))>.14 and common(arm,rail)>.02
    return dict(stopdog=dog,stoppad=mask,stoparm=arm,yoke=orig(h,"yoke")+mask+arm)


def plate():
    return sector(RI,RO,ALPHA-DELTA,ALPHA+DELTA,Y0,Y1)


def truck(h):
    shoe=plate()
    # The central part of the radial root positively enters the thick +X
    # cheek of the non-spinning chassis. Never bond to an axle or the keypin.
    tang=sector(1.015,1.48,ALPHA-DELTA+1.,ALPHA+DELTA-1.,-2.32,-1.58)
    shoe=shoe+tang
    return orig(h,"truck")+shoe,shoe


def design_band(c,kind):
    # TOOLMAKER'S CAM PROFILE ONLY. Never used to place the truck, to filter
    # an angle, or to declare a state inaccessible in the operating audit.
    lo,hi=PROFILES[kind]
    f=np.interp(c,[0.,.022,.092,1.],[0.,0.,1.,1.])
    return (-3.69*(1-f)+lo*f,18.75*(1-f)+hi*f)


def crosspoints(d,low,high):
    p=wedgepts(RI,RO,ALPHA-DELTA+low,ALPHA+DELTA+high,.5)+d
    return np.column_stack((p@S,p@V))


def sweep_channel(h,kind):
    # Synthesis of a new guide only, never a cutter on an installed owner.
    # Use the swept follower to lay out two .70 mm CAD rails. Their final
    # admission is independently tested on reopened stock and is not assumed
    # equal to the synthesis band. S is monotonic on both actual routes.
    cs=np.unique(np.r_[np.linspace(0,1,193),.022,.092])
    ds=np.array([dmove(h,c) for c in cs])
    p=[Polygon(crosspoints(d,*design_band(c,kind))) for d,c in zip(ds,cs)]
    envelope=unary_union([a.union(b).convex_hull for a,b in zip(p,p[1:])])
    start=RO+.152
    end=envelope.bounds[2]-.001
    ss=np.unique(np.r_[np.arange(start,end,.045),end])
    station=ds@S+(RI+RO)*.5
    assert np.all(np.diff(station)>0.)
    yy=np.interp(ss,station,ds[:,1])
    out={}
    for sign,tag in [(1,"high"),(-1,"low")]:
        rings=[]
        for s,dy in zip(ss,yy):
            cut=envelope.intersection(LineString([(s,-20),(s,20)]))
            if cut.is_empty:raise ValueError((h,s,"no cam section"))
            b=cut.bounds; side=(b[3] if sign>0 else b[1])+sign*.001
            rr=[J+S*s+Y*(y+dy)+V*(side+sign*w) for y,w in
                [(LANE[0]-.12,0),(LANE[1]-.02,0),(LANE[1]-.02,.72),(LANE[0]-.12,.72)]]
            rings.append(rr)
        out[tag]=loft(rings)
    return out,dict(hand=h,s_axis=S,transverse=V,channel_stations=len(ss),
                    synthesis_cranks=cs,tool_profile_only=[design_band(c,kind) for c in cs],
                    min_normal_wall_not_assumed=True)


def loft(rings):
    # Strictly monotone station; each quadrilateral has an explicit common
    # diagonal. Mesh winding is checked on the actual volume.
    v=np.asarray(rings,float).reshape(-1,3)
    faces=[[0,2,1],[0,3,2]]
    for k in range(len(rings)-1):
        for i in range(4):
            j=4*k+i;l=4*k+(i+1)%4
            faces.extend([[j,l,l+4],[j,l+4,j+4]])
    n=4*(len(rings)-1)
    faces.extend([[n,n+1,n+2],[n,n+2,n+3]])
    f=np.asarray(faces,np.uint64)
    def make(q):return md.Manifold(md.Mesh64(v,np.ascontiguousarray(q)))
    m=make(f)
    if m.volume()<0:m=make(f[:,::-1])
    assert len(bits(m))==1
    return m


def seat(h,angle,sign):
    # UP form closure: full opposed radial faces; the two pads sit on opposite
    # sides of a non-spinning integral truck flank at its two *different*
    # load take-up angles. No simultaneous or first-touch area is assumed.
    a=ALPHA+angle+sign*DELTA
    first,last=sorted((a,a+sign*23.))
    return sector(RI-.025,RO+.035,first,last,
                  LANE[0]-.13,LANE[1]-.045).translate(dmove(h,1.))


def index(h,kind):
    rails,rec=sweep_channel(h,kind); stock=relief(h,"shared-support")
    ends={n:seat(h,q,sg) for n,q,sg in
          (("low",PROFILES[kind][0],-1),("high",PROFILES[kind][1],1))}
    # Recess overlapping raw guide material at the terminal only. Reintroduce
    # two complete flat lands outside the actual load take-up planes. Use a
    # strictly interior centre web to an existing purchased frame, not host
    # common or adhesive strength. Do not remove a sliver of reference skin.
    W,Ix={},{}
    for n,sg in (("low",-1),("high",1)):
        land=ends[n]; b=bounds(land); D=dmove(h,1.)
        # Clear the manufacturing-tool terminal sweep on just the fresh wall.
        pocket=sector(RI-.065,RO+.065,ALPHA-DELTA+PROFILES[kind][0],
                      ALPHA+DELTA+PROFILES[kind][1],LANE[0]-.2,LANE[1]+.2).translate(D)
        wall=rails[n]-pocket
        # Bond root on the OUTSIDE of the end lands / guides. A measured
        # nearest point in the true frame supplies the destination purchase.
        angle=ALPHA+PROFILES[kind][sg>0]+sg*(DELTA+19.)
        p=J+D+polar((RI+RO)/2,angle)+(LANE[0]-.06)*Y
        v=vv(stock);goal=v[np.argmin(np.linalg.norm(v-p,axis=1))]
        # Back the end in Y before turning towards the real support, avoiding
        # a cross-tie through the follower channel.
        w=web([(p,[.62,.65,.62]),(p-.59*Y,[.65,.66,.65]),
               (goal-.35*Y+.36*Z,[.75,.72,.72]),(goal,[.78,.78,.78])])
        W[n]=w;Ix[n]=wall+land
        rec[n]=dict(land_rail_bond_mm3=common(land,wall),frame_web_bond_mm3=common(w,stock),
                    web_land_mm3=common(w,land),weld_ends=[p,goal],rail_section_nominal_mm=.72,
                    cut_from_new_wall_only_mm3=vol(rails[n]-wall))
    jaws=union(Ix.values())
    return dict(indexlow=Ix["low"],indexhigh=Ix["high"],seatlow=ends["low"],seathigh=ends["high"],
                indexweb=union(W.values()),support=union([stock,jaws,*W.values()])),rec


def locate(h,kind):
    st=stop(h);t,f=truck(h);ind,rec=index(h,kind)
    return st|dict(truck=t,runner=f)|ind,rec


@lru_cache(None)
def load(out,h):
    j=read(Path(out)/"issue.json")
    if j["integrated3"][1]!=ISS or j["R5"][1]!=RHASH:raise ValueError("wrong parents")
    return {n:source_mesh(*q) for n,q in j["local"][h].items()}


def issue(dest,kind,builder=locate):
    out=Path(dest).resolve();out.mkdir(parents=True,exist_ok=False)
    result,rows,meas={},{},{}
    for h in "RL":
        print("ISSUING",h,kind,flush=True)
        gen,rec=builder(h,kind)
        result[h]={};metrics={}
        for n,m in gen.items():
            path=out/h/(n+".npz")
            result[h][n]=archive(path,m); q=source_mesh(*result[h][n])
            metrics[n]=dict(positive_mm3=bits(q),volume_mm3=vol(q),symmetric_roundtrip=vol(q-m)+vol(m-q))
            if n in ("truck","support","yoke"):
                base=relief(h,"shared-support") if n=="support" else orig(h,n)
                metrics[n]["delta_mm3"]=delta(q,base)
                if len(bits(q))!=1:raise ValueError((h,n,"loose components",bits(q)))
                if metrics[n]["symmetric_roundtrip"]>.00004:raise ValueError((h,n,"transfer",metrics[n]))
                lab="door"+h+":shared-support" if n=="support" else "B"+h+":"+n
                asset=archive(out/"world"/(lab.replace(":","-")+".npz"),tf(q,MIR[h]))
                rows[lab]=dict(path=asset[0],sha256=asset[1])
        meas[h]=dict(solids=metrics,guide=rec,runner_truck_bond_mm3=common(gen["runner"],orig(h,"truck")),
                     unchanged_truck_outside_addition_mm3=vol(orig(h,"truck")-gen["truck"]))
    exact={}
    for lab in source()["exact_lower"]:
        if lab in rows:continue
        q=source()["assets"][source()["rows"][lab]["n"]]
        assert sha(q[0])==q[1];exact[lab]=q
    assert len(exact)==18
    put(out/"issue.json",dict(integrated3=[BASE/"issued.json",ISS],R5=[REL/"owners.json",RHASH],kind=kind,
        physical_owner={"stoppad":"yoke","stopdog":"truck","runner":"truck","indexlow":"shared-support",
                        "indexhigh":"shared-support","indexweb":"shared-support"},local=result,
        exact_lower_STL=exact,metrology=meas,frame="canonical +|WS| FS mm; reflect ONCE",
        route=source()["routes"],generator=builder.__module__,input_domain_deg=INPUT,nominal_flank_deg=FACE,
        released=False,glue=False,slicing=False))
    put(out/"overlay.json",dict(base_issue_sha256=ISS,rows=rows))
    for h,r in meas.items():print("REOPEN",h,[(n,r["solids"][n]["positive_mm3"]) for n in ("yoke","truck","support")],
                                  "runner bond",r["runner_truck_bond_mm3"],"mm3",flush=True)
    return out


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("command",choices=["issue"]);arg.add_argument("new_dir",type=Path)
    arg.add_argument("--variant",choices=list(PROFILES),default="neutral")
    a=arg.parse_args();issue(a.new_dir,a.variant)
