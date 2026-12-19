"""Fit the moving hinge first against native skin AND the parked gear.
Real two headed pin, ring and native laminate. No cut based on a bounding
envelope; geometry outside the licensed opening remains protected.
"""
import sys,math
from pathlib import Path
import numpy as np
from b_door_drawslide import (Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,ray,base,cylinder,rot,tr,prism,outline)

def build(h,dest):
    dest.mkdir();b=Bench(ROOT/"run7/two",h);reg=read(HOST)["hand"][h]
    H=source_mesh(*reg["modified_host"]);fork=source_mesh(*reg["source_fork"])
    native=d.air(h);protect=(native-native.translate([0,0,.60]))^H
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h];mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
    gears=[d.union([fork.translate(move(h,c,"two")),*[b.real(c,b.centre(c),0,k) for k in ("truck","rotor0","rotor1","rotor2")]]) for c in np.linspace(0,1,13)]
    bests={}
    for n in ("fore","aft"):
        S=source_mesh(*refs[n+"-sheet"])^mask;lo,hi=bounds(S);sg=1 if n=="fore" else -1
        edge=lo[0] if sg==1 else hi[0]
        # Precompute the actual translating sheet and prune vectors that
        # cross even the unmodified outer .60 of host.
        directions=[];rows=[]
        for dy in (0.,.44,.85,1.30,1.75,2.2):
            for dp in (.75,1.05,1.45,1.85):
                D=np.array([0,dy,-dp]);ms=[S.translate(f*D) for f in np.linspace(0,1,9)]
                v=max(common(m,protect) for m in ms)
                if v<1e-8:directions.append(D)
        if not directions:raise ValueError((h,n,"zero skin-clear draw laws"))
        for D in directions:
            for y in np.arange(7.5,9.76,.42):
                for z in np.arange(7.00,9.41,.4):
                    B=np.array([edge,y,z])
                    for angle in (74.,87.,100.,116.):
                        T=lambda a:tr(D)@rot(B,[1,0,0],a)
                        parked=tf(S,T(angle));floor=bounds(parked)[0,2]
                        if floor<.395 or common(parked,protect)>1e-8:continue
                        gear=max(common(parked,g) for g in gears)
                        if gear>.005:continue
                        ss=[tf(S,T(a)) for a in np.linspace(0,angle,9)]
                        X=max(common(m,protect) for m in ss); floor=min(bounds(m)[0,2] for m in ss)
                        if X>.01 or floor<.395:continue
                        gap=min(m.min_gap(protect,.24) for m in ss)
                        rows.append((X+gear+max(0.,.18-gap),B.copy(),D.copy(),angle,floor))
        scores=[];seen=set()
        for score,B,D,angle,floor in sorted(rows,key=lambda x:x[0]):
            key=tuple(np.round(np.r_[B,D,angle],2))
            if key in seen:continue
            seen.add(key)
            if len(seen)>160:break
            for x in np.linspace(lo[0]+1.14,hi[0]-1.14,6):
                B=B.copy();B[0]=x;y,z=B[1:]
                hits=S.ray_cast([x,y,-3],[x,y,22])
                if not hits:continue
                pz=hits[0].position[2]
                if z<pz+.48:continue
                pin=cylinder(x-1.42,x+1.42,y,z,.35)
                # Centre leaf neck; two captive end cheeks ride on the
                # trolley. Keep both caps and test their full actual stock.
                pin+=cylinder(x-1.62,x-1.23,y,z,.70)+cylinder(x+1.23,x+1.62,y,z,.70)
                leaf=S+pin+block([x,y,(pz+.32+z)/2],[.54,.56,z-pz+.40])
                if len(d.bits(leaf))!=1:continue
                rings=[cylinder(x+o-.305,x+o+.305,y,z,.96)-cylinder(x+o-.34,x+o+.34,y,z,.51) for o in (-.81,.81)]
                TT=d.union(rings)
                obs=pin+TT # rotation about shaft leaves this solid unchanged.
                reach=[obs.translate(f*D) for f in np.linspace(0,1,13)]
                flight=vol(obs-native);sx=max(common(m,protect) for m in reach)
                gx=max(common(reach[-1],g) for g in gears)
                raw=score+4*sx+3*gx+4*flight
                if len(scores)>0 and raw>scores[0][0]+.02:continue
                tests=[]
                for u in np.linspace(0,2,25):
                    off=min(u,1)*D;T=tr(off)@rot(B,[1,0,0],angle*max(0.,u-1));m=tf(leaf,T);a=TT.translate(off)
                    tests.append((u,common(m,protect)+common(a,protect),common(m,a),common(m+a,gears[-1])))
                rr=raw+2*max(v[1] for v in tests)+max(v[2]+v[3] for v in tests)
                item=(rr,(B,D,angle,leaf,TT,tests,sx,gx,flight,score))
                if not scores or rr<scores[0][0]:scores=[item]
        if not scores:
            bests[n]=dict(vectors=len(directions),sheet_laws=len(rows),rejected="no connected moving hinge");continue
        rank,(B,D,angle,leaf,TT,tests,sx,gx,flight,score)=scores[0]
        assets={k:archive(dest/(n+"-"+k+".npz"),m) for k,m in (("leaf",leaf),("cheeks",TT))}
        bests[n]=dict(vectors=len(directions),sheet_laws=len(rows),solution=[B.tolist(),D.tolist(),angle],
                       hinge_protected=sx,hinge_parked=gx,hinge_outside_flight=flight,sheet_rank=score,tests=tests,assets=assets)
    put(dest/"result.json",dict(source=reg["modified_host"],panels=bests,scope="Moving terminal fit only. Free rings are NOT a rooted trolley."))
    print("B hinge fit",h,[(n,v.get("rejected"),v.get("sheet_laws"),v.get("hinge_protected"),v.get("hinge_parked"),v.get("hinge_outside_flight")) for n,v in bests.items()],flush=True)

if __name__=="__main__":
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(h,dest/h)
