"""Both covers on vertical drop-and-swing posts. Screen real common-host
stock, both associated WB8 rockers and the attached native sheets together.
No pin extends across the aperture from a remote external slider.
"""
import sys,math
from pathlib import Path
import numpy as np
from b_hinge_passage import (Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,prism,outline,rot,tr)
from b_root_passage import openhand
from kincheck import moving

def build(h,out):
    out.mkdir();b=Bench(ROOT/"run7/two",h);reg=read(HOST)["hand"][h]
    H=source_mesh(*reg["modified_host"]);fork=source_mesh(*reg["source_fork"])
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h];mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
    ng=d.air(h);protect=(ng-ng.translate([0,0,.60]))^H
    _,route,parts=openhand(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8"),h)
    G=[]
    for c in np.linspace(0,1,13):
        wb=moving(h,route,parts,c);wb.pop("fork")
        G.append(d.union([*wb.values(),parts["return0"],parts["return1"],fork.translate(move(h,c,"two")),
             *[b.real(c,b.centre(c),0,k) for k in ("truck","rotor0","rotor1","rotor2")]]))
    swept=d.union(G);pan={}
    def cyl(P,z,Z,r):
        return d.md.Manifold.cylinder(Z-z,r,r,64).translate(P+[0,0,z])
    for n in ("fore","aft"):
        S=source_mesh(*refs[n+"-sheet"])^mask;lo,hi=bounds(S);seeds=[]
        for x in np.linspace(lo[0]+.26,hi[0]-.26,16):
            for y in np.linspace(lo[1]+.28,hi[1]-.28,13):
                hits=S.ray_cast([x,y,-3],[x,y,22])
                if not hits:continue
                P=np.array([x,y,hits[0].position[2]])
                for drop in (1.05,1.65,2.25,2.95):
                    # The shoe locates the vertical journal all the way to
                    # its attached panel. The head cannot go through the bore.
                    sh=cyl(P,.12,drop+2.25,.36)+cyl(P,drop+2.10,drop+2.59,.77)
                    cup=cyl(P,.86,1.84,.99)-cyl(P,.80,1.90,.53)
                    if len(d.bits(sh+S))!=1:continue
                    shpk=sh.translate([0,0,-drop]); gx=common(cup+shpk,swept)
                    reach=sh+shpk+d.md.Manifold.batch_hull([sh,shpk])
                    # Use exact split-cylinder sweep (the headed pin does not
                    # occupy a conical interpolation between cap and shaft).
                    reach=cyl(P,.12-drop,drop+2.25,.36)+cyl(P,2.10,drop+2.59,.77)
                    sx=common(reach,protect);fl=vol(sh+cup-ng);gap=(cup+shpk).min_gap(swept,.24)
                    seeds.append((3*gx+8*sx+3*fl+max(0.,.18-gap),P,drop,sh,cup,reach,gx,sx,fl))
        best=[];allowed=0
        for base,P,drop,sh,cup,reach,gx,sx,fl in sorted(seeds,key=lambda q:q[0])[:100]:
            leaf=S+sh
            trans=lambda f,a:tr([0,0,-drop*f])@rot(P,[0,0,1],a)
            for a in (-155,-115,-85,-65,65,85,115,155,180):
                parked=tf(leaf,trans(1,a))
                pg=common(parked,swept);ps=common(parked,protect);floor=bounds(parked)[0,2]
                rank=base+pg*3+ps*6+max(0.,.4-floor)*3
                if len(best)>10 and rank>best[-1][0]:continue
                sample=[tf(leaf,trans(1,f*a)) for f in np.linspace(0,1,15)]
                sample+=[tf(leaf,trans(f,0)) for f in np.linspace(0,1,7)]
                mx=max(common(o,protect) for o in sample);fx=max(common(o,G[-1]) for o in sample)
                own=max(common(o,cup) for o in sample);rank+=6*mx+3*fx+own*4
                allowed+=1
                best.append((rank,(P,drop,a,leaf,cup,reach),dict(fixed_plus_parked_pin=gx,pin_skin=sx,flight_outside=fl,
                      parked_gear=pg,parked_skin=ps,full_skin=mx,flight_gear=fx,own_cup=own,table=floor)))
                best.sort(key=lambda q:q[0]);best=best[:12]
        if not best:raise ValueError((h,n,"no connected post"))
        pan[n]=best
    options=[]
    for A in pan["fore"]:
        for B in pan["aft"]:
            f,a=A[1],B[1]
            def at(e,t):
                P,drop,angle,leaf,cup,reach=e
                return tf(leaf,tr([0,0,-min(t,1)*drop])@rot(P,[0,0,1],max(0,t-1)*angle))
            samples=np.linspace(0,2,15)
            seq=[max(max(common(at(f,t),at(a,0)) for t in samples),max(common(at(f,2),at(a,t)) for t in samples)),
                 max(max(common(at(a,t),at(f,0)) for t in samples),max(common(at(a,2),at(f,t)) for t in samples))]
            options.append((A[0]+B[0]+4*min(seq),A,B,seq))
    _,A,B,seq=min(options,key=lambda q:q[0]);records={}
    for n,(_,e,score) in (("fore",A),("aft",B)):
        P,drop,angle,leaf,cup,reach=e
        near=sorted(d.vv(H),key=lambda q:np.linalg.norm(q-(P+[0,0,1.50])))
        roots=[]
        for q in near[:200:3]:
            v=q[:2]-P[:2];ln=np.linalg.norm(v)
            if ln<1e-5:continue
            start=P+np.r_[.81*v/ln,1.42]
            bridge=d.md.Manifold.batch_hull([block(start,[.56]*3),block(q,[.62]*3)])-cyl(P,.78,1.92,.53)
            if common(bridge,cup)<.013 or common(bridge,H)<.015:continue
            root=cup+bridge
            roots.append((common(root,swept)*4+vol(root-ng)*3+common(bridge,reach)*4,root))
        root=min(roots,key=lambda q:q[0])[1] if roots else cup
        score.update(purchase=common(root,H),rooted_gear=common(root,swept),pin_crosses_return=common(root,reach))
        records[n]=dict(pivot=P,drop=drop,angle=angle,metrics=score,sleeve_rooted=bool(roots),
                        assets={k:archive(out/(n+"-"+k+".npz"),v) for k,v in (("leaf",leaf),("root",root))})
    put(out/"result.json",dict(source=reg["modified_host"],panels=records,order=seq,
        scope="One raw uncut host, both doors and actual sampled WB8 stock; no print, installed lock or continuous sweep credit."))
    print("B turntable",h,[(k,v["metrics"]) for k,v in records.items()],"pair order",seq,flush=True)

if __name__=="__main__":
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(h,dest/h)
