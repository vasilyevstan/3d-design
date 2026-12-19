"""Fit the *whole* parked B leaf and its operating path along with the post.
Do not prune a valid sheet location just because a disconnected pin ranks well.
The final matched pair is reopened against the same fixed host on each hand.
"""
import sys,math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from b_cover_tiltpost import (Bench,ROOT,HOST,read,sha,put,source_mesh,tf,bounds,vol,common,d,archive,block,move,prism,outline,rot,tr,openhand,moving)

def build(h,prior,out):
    out.mkdir();b=Bench(ROOT/"run7/two",h);reg=read(HOST)["hand"][h]
    H=source_mesh(*reg["modified_host"]);fork=source_mesh(*reg["source_fork"])
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h];mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
    ng=d.air(h);protect=(ng-ng.translate([0,0,.60]))^H
    _,route,parts=openhand(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8"),h)
    G=[]
    for c in np.linspace(0,1,17):
        wb=moving(h,route,parts,c);wb.pop("fork")
        G.append(d.union([*wb.values(),parts["return0"],parts["return1"],fork.translate(move(h,c,"two")),
            *[b.real(c,b.centre(c),0,k) for k in ("truck","rotor0","rotor1","rotor2")]]))
    swept=d.union(G);pan={};p=prior/h/"result.json"
    def metric(a,b,dist=.16):
        g=a.min_gap(b,dist)
        return max(0.,dist-g)**2+(4*common(a,b) if g<1e-6 else 0)
    for n,old in read(p)["panels"].items():
        S=source_mesh(*refs[n+"-sheet"])^mask;O=np.asarray(old["pivot"]);u=np.array(old["axis"])
        start=np.r_[O[:2],u[:2]/u[2],old["height"],old["drop"],old["angle"]];best=[];calls=0
        # Restrict scoring to the local crop; height range is not restricted
        # to the old cap site. Leaf and full gear are never clipped.
        l,z=bounds(S);lb,ub=[l[0]+.10,l[1]+.10,-1.,-1.,0.,.70,-225.],[z[0]-.10,z[1]-.10,1.,1.,3.,3.8,225.]
        for_start=start.copy()
        def candidate(x,details=False):
            nonlocal calls
            calls+=1
            px,py,kx,ky,H0,gap,a=x
            hit=S.ray_cast([px,py,-3],[px,py,22])
            if not hit:return 30.+.09*np.linalg.norm(x[:2]-O[:2])
            P=np.array(hit[0].position);u=np.array([kx,ky,1.]);u/=np.linalg.norm(u)
            e=np.cross([0,1,0],u);e/=np.linalg.norm(e);T=np.eye(4);T[:3,:3]=np.column_stack([e,np.cross(u,e),u]);T[:3,3]=P
            def cyl(z,Z,r):return tf(d.md.Manifold.cylinder(Z-z,r,r,48).translate([0,0,z]),T)
            sh=cyl(.30,gap+2.25+H0,.36)+cyl(gap+2.10+H0,gap+2.59+H0,.77)
            cup=cyl(.86+H0,1.84+H0,1.01)-cyl(.80+H0,1.90+H0,.55)
            reach=cyl(.30-gap,gap+2.25+H0,.36)+cyl(2.10+H0,gap+2.59+H0,.77)
            leaf=S+sh
            if len(d.bits(leaf))!=1:return 25.
            mm=lambda f:tf(leaf,tr(-min(1.,f)*gap*u)@rot(P,u,max(0.,f-1)*a))
            samples=[mm(f) for f in ([0.,.5,1.,1.25,1.5,1.75,2.] if not details else np.linspace(0,2,43))]
            parked=samples[-1];stat=metric(cup,swept);park=metric(parked,swept)
            # Seal the full pin to sheet; ignore no stock outside native.
            skin=metric(reach,protect,.04);outside=vol(leaf-ng)+vol(cup-ng)
            skinpath=max(metric(m,protect,.10) for m in samples)
            flight=max(metric(m,G[-1],.16) for m in samples)
            own=max(common(m,cup) for m in samples);table=min(bounds(m)[0,2] for m in samples)
            score=stat+park+4*skin+4*outside+2*skinpath+flight+6*own+8*max(0.,.40-table)
            if details:return P,u,gap,a,leaf,cup,reach,samples,dict(stationary_gear_X=common(cup,swept),stationary_gap=cup.min_gap(swept,.5),
                parked_gear_X=common(parked,swept),parked_gap=parked.min_gap(swept,.5),pin_skin_X=common(reach,protect),flight_outside=outside,
                leaf_skin_X=max(common(m,protect) for m in samples),operating_gear_X=max(common(m,G[-1]) for m in samples),
                own_X=own,table=table)
            if not best or score<best[0]-1e-11:best[:]=[score,x.copy()]
            return score
        # Deterministic local stencil with coupled translations and slopes.
        rng=np.random.default_rng(18031);candidate(start)
        for scale in (1.,.55,.28,.14):
            for i in range(100):
                q=best[1]+rng.normal(size=7)*[.53,.62,.22,.21,.53,.49,20.]*scale
                candidate(np.clip(q,lb,ub))
        P,u,gap,a,leaf,cup,reach,samples,metrics=candidate(best[1],True);center=P+(best[1][4]+1.4)*u
        verts=d.vv(H);ids=np.argsort(np.linalg.norm(verts-center,axis=1));roots=[]
        for q in verts[ids[:360:3]]:
            v=q-center;v-=u*(u@v)
            if np.linalg.norm(v)<.05:continue
            foot=d.md.Manifold.batch_hull([block(center+.83*v/np.linalg.norm(v),[.56]*3),block(q,[.62]*3)])
            if common(foot,cup)<.013 or common(foot,H)<.015:continue
            root=cup+foot;roots.append((metric(root,swept)+vol(root-ng)*4+common(root,reach)*8,root))
        root=min(roots,key=lambda a:a[0])[1] if roots else cup
        metrics.update(rooted_gear_X=common(root,swept),rooted_gap=root.min_gap(swept,.5),root_purchase=common(root,H),
            pin_return_X=common(root,reach))
        pan[n]=(samples,root,dict(params=best[1],fit_calls=calls,metrics=metrics,attached=bool(roots),
            assets={k:archive(out/(n+"-"+k+".npz"),v) for k,v in (("leaf",leaf),("root",root))}))
        print("B fine post",h,n,metrics,flush=True)
    f,a=pan["fore"][0],pan["aft"][0];HH=H+pan["fore"][1]+pan["aft"][1]
    orders=[max(max(common(q,a[0]) for q in f),max(common(f[-1],q) for q in a)),max(max(common(q,f[0]) for q in a),max(common(a[-1],q) for q in f))]
    for n,(samples,root,res) in pan.items():res["raw_common_host_X"]=max(common(q,HH) for q in samples)
    put(out/"result.json",dict(source=reg["modified_host"],locator=[str(p),sha(p)],panels={k:v[2] for k,v in pan.items()},
        order=orders,host=archive(out/"both-roots.npz",HH),scope="Unmachined common host; finite samples including WB8. No blanket clearance."))

if __name__=="__main__":
    prior,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(h,prior,out/h)
