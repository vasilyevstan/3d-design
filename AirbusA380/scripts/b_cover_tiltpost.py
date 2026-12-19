"""Re-site both B turntable sleeves along oblique axes into free fixed stock.
Rebuild each real native cover from its own sheet; do not combine cut hosts.
"""
import sys,math
from pathlib import Path
import numpy as np
from b_cover_turntable import (Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,prism,outline,rot,tr,openhand,moving)

def build(h,prior,out):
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
    swept=d.union(G);pan={};p=prior/h/"result.json"
    for n,old in read(p)["panels"].items():
        S=source_mesh(*refs[n+"-sheet"])^mask;O=np.asarray(old["pivot"]);seeds=[]
        for dx in (-.65,-.26,0.,.26,.55):
            for dy in (-.76,-.38,0.,.32,.60):
                x,y=O[:2]+[dx,dy];hit=S.ray_cast([x,y,-3],[x,y,22])
                if not hit:continue
                P=np.array(hit[0].position)
                for outward in (.15,.38,.62,.86):
                    for along in (-.24,0,.24):
                        u=np.array([along,outward,1.] if n=="fore" else [outward,along,1.]);u/=np.linalg.norm(u)
                        v=np.cross([0,1,0],u);v/=np.linalg.norm(v);w=np.cross(u,v)
                        T=np.eye(4);T[:3,:3]=np.column_stack([v,w,u]);T[:3,3]=P
                        def tube(z,Z,r,T=T):
                            return tf(d.md.Manifold.cylinder(Z-z,r,r,48).translate([0,0,z]),T)
                        for height in (.0,.58,1.14):
                            for drop in (1.,1.68,2.38):
                                sh=tube(.32,drop+2.25+height,.36)+tube(drop+2.10+height,drop+2.59+height,.77)
                                cup=tube(.86+height,1.84+height,1.01)-tube(.80+height,1.90+height,.55)
                                pk=sh.translate(-u*drop);reach=tube(.32-drop,drop+2.25+height,.36)+tube(2.10+height,drop+2.59+height,.77)
                                # Pin must cross the actual skin band via the
                                # licensed hole, even when its bearing is higher.
                                pg=common(pk,swept);cg=common(cup,swept);sx=common(reach,protect);fl=vol(sh+cup-ng)
                                sc=6*(pg+cg)+8*(sx+fl)+max(0.,.18-(pk+cup).min_gap(swept,.18))
                                seeds.append((sc,(P,u,height,drop,sh,cup,reach),[pg,cg,sx,fl]))
        best=[]
        for sc,(P,u,height,drop,sh,cup,reach),init in sorted(seeds,key=lambda z:z[0])[:65]:
            leaf=S+sh
            if len(d.bits(leaf))!=1:continue
            for ang in (-172,-142,-110,-85,85,110,142,172,180):
                park=tf(leaf,tr(-drop*u)@rot(P,u,ang));pg=common(park,swept);ps=common(park,protect)
                floor=bounds(park)[0,2];score=sc+pg*5+ps*6+max(0.,.4-floor)*12
                if len(best)>7 and score>best[-1][0]:continue
                states=[tf(leaf,tr(-drop*u)@rot(P,u,f*ang)) for f in np.linspace(0,1,19)]
                states.extend(leaf.translate(-f*drop*u) for f in np.linspace(0,1,9))
                sx=max(common(m,protect) for m in states);fx=max(common(m,G[-1]) for m in states)
                own=max(common(m,cup) for m in states);floor=min(bounds(m)[0,2] for m in states)
                vals=dict(parked_pin=init[0],fixed_cup=init[1],pin_skin=init[2],flight_outside=init[3],parked_gear=pg,
                    parked_skin=ps,full_skin=sx,flight_gear=fx,own_cup=own,table=floor)
                score+=sx*8+fx*5+own*8+max(0.,.4-floor)*15
                best.append((score,(P,u,height,drop,ang,leaf,cup,reach),vals));best.sort(key=lambda z:z[0]);best=best[:8]
        if not best:raise ValueError((h,n,"no connected oblique post"))
        pan[n]=best
    pairs=[]
    for A in pan["fore"]:
        for B in pan["aft"]:
            def at(e,t):
                P,u,height,drop,ang,leaf,cup,reach=e
                return tf(leaf,tr(-min(1,t)*drop*u)@rot(P,u,max(0,t-1)*ang))
            samples=np.linspace(0,2,17);f,a=A[1],B[1]
            seq=[max(max(common(at(f,t),at(a,0)) for t in samples),max(common(at(f,2),at(a,t)) for t in samples)),
                 max(max(common(at(a,t),at(f,0)) for t in samples),max(common(at(a,2),at(f,t)) for t in samples))]
            pairs.append((A[0]+B[0]+min(seq)*6,A,B,seq))
    _,A,B,seq=min(pairs,key=lambda q:q[0]);result={};fixed=[]
    for n,(_,e,score) in (("fore",A),("aft",B)):
        P,u,height,drop,ang,leaf,cup,reach=e;center=P+(1.4+height)*u
        verts=d.vv(H);ids=np.argsort(np.linalg.norm(verts-center,axis=1));roots=[]
        for q in verts[ids[:360:3]]:
            v=q-center;v-=u*(u@v)
            if np.linalg.norm(v)<.05:continue
            a=center+.83*v/np.linalg.norm(v)
            foot=d.md.Manifold.batch_hull([block(a,[.56]*3),block(q,[.62]*3)])
            if common(foot,cup)<.013 or common(foot,H)<.015:continue
            root=cup+foot;xx=common(root,reach)
            roots.append((common(root,swept)*5+vol(root-ng)*4+xx*8,root))
        root=min(roots,key=lambda a:a[0])[1] if roots else cup;fixed.append(root)
        score.update(purchase=common(root,H),rooted_gear=common(root,swept),pin_crosses_return=common(root,reach))
        result[n]=dict(pivot=P,axis=u,height=height,drop=drop,angle=ang,metrics=score,attached=bool(roots),
            assets={k:archive(out/(n+"-"+k+".npz"),v) for k,v in (("leaf",leaf),("root",root))})
    HH=H+d.union(fixed)
    put(out/"result.json",dict(source=reg["modified_host"],locator=[str(p),sha(p)],panels=result,order=seq,
        host=archive(out/"both-roots.npz",HH),scope="Unmachined common host; no masked pass, no full range or load credit."))
    print("B inclined posts",h,{n:r["metrics"] for n,r in result.items()},"orders",seq,flush=True)

if __name__=="__main__":
    prior,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(h,prior,out/h)
