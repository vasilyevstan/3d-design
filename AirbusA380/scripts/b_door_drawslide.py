"""Pair of oblique plungers carrying longitudinal hinges. Rank operating
geometry before routing both fixed roots in one host. No enlarged aperture.
"""
import sys,math
from pathlib import Path
import numpy as np
from b_door_split_sill import (Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,ray,base,cylinder,rot)
from wb7_closure import outline,prism,protected
from wb7_carriage import tr

def build(h,out,skew=False,inboard=False,above=False):
    p=read(HOST)["hand"][h];H=source_mesh(*p["modified_host"]);fork=source_mesh(*p["source_fork"])
    b=Bench(ROOT/"run7/two",h);area=outline(h,"two");roi=prism(area.buffer(-.188,quad_segs=12))
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h];closed=base(h)[0]["closed"]
    gear=[d.union([fork.translate(move(h,c,"two")),*[b.real(c,b.centre(c),0,k)
            for k in ("truck","rotor0","rotor1","rotor2")]]) for c in np.linspace(0,1,13)]
    native=d.air(h);protected_skin=(native-native.translate([0,0,.60]))^H
    parts={};dies=[];results={};out.mkdir()
    def rod(P,Q,r):
        diff=Q-P;D=np.linalg.norm(diff);z=diff/D
        x=np.cross([1,0,0],z);x/=np.linalg.norm(x);y=np.cross(z,x)
        T=np.eye(4);T[:3,:3]=np.column_stack([x,y,z]);T[:3,3]=P
        return tf(d.md.Manifold.cylinder(D,r,r,48),T)
    for n in ("fore","aft"):
        skin=source_mesh(*refs[n+"-sheet"])^roi;lo,hi=bounds(skin)
        sg=1 if n=="fore" else -1;edge=lo[0] if sg==1 else hi[0]
        frozen=H.trim_by_plane([1,0,0],lo[0]-3).trim_by_plane([-1,0,0],-hi[0]-3)
        candidates=[]
        xsites=(1.34,2.02,2.72) if above else ((1.45,2.05,2.65) if inboard else ((.72,1.12,1.5) if skew else (1.05,1.75,2.55)))
        for near in xsites:
            x=edge+sg*near
            for y in ((7.0,7.55,8.10) if inboard else (8.15,8.65,9.15)):
                hits=skin.ray_cast([x,y,-3],[x,y,22])
                if not hits:continue
                pz=hits[0].position[2]
                for lift in ((.85,1.35) if above else ((1.6,2.20) if inboard else ((1.15,1.65) if skew else (.95,1.45)))):
                    B=np.array([x,y,pz+lift]);Z=B[2]
                    ring=cylinder(x-.30,x+.30,y,Z,.95)-cylinder(x-.36,x+.36,y,Z,.49)
                    leaf=skin+ring+block([x,y,pz+lift*.5],[.60,.65,lift+.10])
                    leaf=leaf-cylinder(x-.38,x+.38,y,Z,.49)
                    if len(d.bits(leaf))!=1:continue
                    for dx,dp,dy in ([(0,dp,dy) for dp in (.95,1.35,1.65) for dy in (.55,1.20,1.9)] if above else
                                     [(dx,dp,dy) for dx in (1.6,2.6,3.3) for dp,dy in ((1.15,1.35),(1.45,1.65),(1.15,2.15))]
                                     if inboard else [(dx,dp,dy) for dx in (.55,1.45,2.35) for dp,dy in ((.95,.7),(1.35,1.15),(1.15,1.90))]
                                     if skew else [(0,dp,dy) for dp,dy in ((1.2,.65),(1.6,.65),(1.45,1.2),(1.2,1.7),(1.5,2.1))]):
                        travel=np.array([sg*dx,dy,-dp]);D=np.linalg.norm(travel);v=travel/D
                        # Axis is displaced longitudinally from the ring.
                        # Its sleeve sits up and inboard from the pivot, never
                        # on an edge guessed from the landing gear centreline.
                        spread=1.23 if skew else .90
                        A=B-[sg*spread,0,0] if not above else np.array([edge-sg*1.14,y-.25,Z+2.55])
                        xp=x-spread*sg if not above else x+.98*sg
                        pin=(cylinder(min(xp,x-.67*sg)-.16,max(xp,x-.67*sg)+.16,y,Z,.34) if above
                             else cylinder(min(xp,x+.50*sg)-.15,max(xp,x+.50*sg)+.15,y,Z,.34))
                        head=cylinder(x+.61*sg-.21,x+.61*sg+.21,y,Z,.74)
                        shaft=rod(A-v*(D+2.55),A+.18*v,.39)
                        tail=rod(A-v*(D+2.64),A-v*(D+2.18),.75)
                        carriage=shaft+tail+pin+head+rod(A-v*.40,A+.23*v,.52)
                        if above:
                            # Elbow crosses the jamb OVER the OML, and the
                            # drop descends INSIDE the actual licensed hole.
                            P=np.array([xp,y,Z+2.40]);Q=np.array([xp,y,Z])
                            carriage=carriage+rod(A,P,.42)+rod(P,Q,.42)+block(P,[.66]*3)+cylinder(x-.67*sg-.21,x-.67*sg+.21,y,Z,.74)
                        fixed=rod(A-v*2.00,A-v*.80,.99)-rod(A-v*2.06,A-v*.74,.55)
                        if len(d.bits(carriage))!=1:continue
                        ts=np.linspace(0,2,11)
                        def state(u):
                            offset=min(u,1)*travel;K=tr(offset)@rot(B,[1,0,0],max(0.,u-1)*90.)
                            return carriage.translate(offset),tf(leaf,K)
                        pairs=[state(u) for u in ts];parking=sum(pairs[-1][1:],pairs[-1][0])
                        vals=dict(own=max(common(a,m)+common(a,fixed)+common(m,fixed) for a,m in pairs),
                            bare_host=max(common(tf(skin,tr(min(u,1)*travel)@rot(B,[1,0,0],max(0.,u-1)*90)),frozen) for u in ts),
                            moving_host=max(common(a+m,frozen) for a,m in pairs),
                            moving_gear=max(common(a+m,gear[-1]) for a,m in pairs),
                            parked=max(common(parking,g) for g in gear),fixed_gear=max(common(fixed,g) for g in gear),
                            fixed_outside=vol(fixed-native),floor=min(min(bounds(a)[0,2],bounds(m)[0,2]) for a,m in pairs))
                        rank=sum(vals[k] for k in ("own","bare_host","moving_gear","parked","fixed_gear","fixed_outside"))+max(0.,.4-vals["floor"])+.07*vals["moving_host"]
                        if skew:rank+=100*vals["fixed_gear"]+10*max(0.,.4-vals["floor"])+2*vals["parked"]
                        if inboard or above:
                            vals["protected_skin"]=max(common(a+m,protected_skin) for a,m in pairs)
                            rank+=10*vals["protected_skin"]+3*vals["bare_host"]
                        candidates.append((rank,(B,travel,A),vals,(leaf,carriage,fixed,skin)))
        if not candidates:raise ValueError((h,n,"no connected candidate"))
        score,(B,travel,A),v,(leaf,car,fixed,skin)=min(candidates,key=lambda x:x[0])
        sets=[]
        for u in np.linspace(0,2,37):
            off=min(u,1)*travel;R=tr(off)@rot(B,[1,0,0],max(0.,u-1)*90)
            sets.append((car.translate(off),tf(leaf,R)))
        # Route each fixed foot to an actual host triangle; rank purchases
        # outside the complete sampled gear passage, not only endpoints.
        direction=travel/np.linalg.norm(travel);P=A-direction*1.35
        verts= d.vv(frozen);eligible=verts[(verts[:,2]>P[2]-.1)&(np.linalg.norm(verts-P,axis=1)<4.0)]
        roots=[]
        for idx in np.argsort(np.linalg.norm(eligible-P,axis=1))[::max(1,len(eligible)//48 or 1)][:48]:
            q=eligible[idx];side=q-P;side-=np.dot(side,direction)*direction
            if np.linalg.norm(side)<.1:continue
            p0=P+.76*side/np.linalg.norm(side);r=rod(p0,q,.44);bond=common(r,H)
            if bond<.02 or common(r,fixed)<.015:continue
            roots.append((max(common(r,g) for g in gear)+vol(r-native)+1e-4*np.linalg.norm(q-P),r))
        if not roots:
            results[n]=dict(trials=len(candidates),rejected="unrooted",metrics=v,B=B.tolist(),travel=travel.tolist());continue
        root=min(roots,key=lambda pair:pair[0])[1]
        whole=fixed+root;parts[n]=(sets,whole);assets={}
        for key,m in (("carriage",car),("leaf",leaf),("rooted",whole)):assets[key]=archive(out/(n+"-"+key+".npz"),m)
        results[n]=dict(trials=len(candidates),B=B.tolist(),travel=travel.tolist(),metrics=v,assets=assets,rooted_gear=max(common(whole,g) for g in gear),
                        connection=common(root,fixed),purchase=common(root,H),components=len(d.bits(whole)))
    HH=H+d.union([s for pairs,s in parts.values()]) if parts else H
    for n,(pairs,s) in parts.items():
        other=[p for name,(p,_) in parts.items() if name!=n]
        results[n].update(common_host=max(common(a+m,HH) for a,m in pairs),other_parked=max(
            (common(a+m,u[-1][0]+u[-1][1]) for u in other for a,m in pairs),default=0.))
    put(out/"result.json",dict(hand=h,source=p["modified_host"],panels=results,host=archive(out/"host.npz",HH),
        connected_host=len(d.bits(HH)),scope="Shared rooted host, raw contacts. No skin cut, cam assumption, lock/load or continuous passage credit."))
    print("B PLUNGERS",h,[(n,r.get("rejected"),r["metrics"],r.get("rooted_gear"),r.get("common_host")) for n,r in results.items()],flush=True)

if __name__=="__main__":
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(h,dest/h,any(k in sys.argv[2:] for k in ("skew","inboard","above")),"inboard" in sys.argv[2:],"above" in sys.argv[2:])
