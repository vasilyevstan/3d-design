"""Focused, uninstalled proof checks on the two frozen 747 trial slices."""
import json
from pathlib import Path
import sys
import numpy as np
import trimesh
import upright_paths as P
from upright_paths import sh, Polygon, Point, box
import c31gt2 as Z
import c31p5g as Q
from types import SimpleNamespace


def wall(section,cz):
    for part in sh.get_parts(section):
        for loop in part.interiors:
            if Polygon(loop).contains(Point(0.,cz)):
                lower=loop.intersection(box(-3,-3,3,cz))
                return [loop.distance(part.exterior),lower.distance(part.exterior),
                        loop.bounds[1]-part.bounds[1]]
    return [0.,0.,0.]


def intact(truck,p):
    z0=2.28 if p["fam"]=="body" else 2.12
    core=box(-.5,-1.50,.5,1.50)
    return all(truck[round(z0+i*.16,2)].covers(core) for i in range(6))


def proof(root):
    meta,r=P.read(root)
    ledger={}
    travel=json.loads((root/"travel.json").read_text())
    runs=[]
    tools=sorted(set(r["tool"][r["model"]]))
    assert tools==([0,3] if meta["colour"] else [0])
    for tool in tools:
        runs+=P.P.unbacked_runs(r,r["model"]&(r["tool"]==tool))
    assert P.P.run_verdict(runs)["ok"]
    print(root,"ROAD",P.P.run_verdict(runs))
    for name,p in meta["objects"].items():
        (l,t),s,local,m=P.sections(r,name,p)
        gap=P.clearance(l,t)
        cz=p["hp"]+p["pz"]
        ax=min(a.distance(t[z].difference(box(-.80,-.93,.80,.93))) for z,a in l.items() if z<4.12)
        vp=[i*.01 for i in range(-63,64)]
        walls=np.array([wall(P.pivot(l,v),cz) for v in vp])
        v=np.abs(vp)
        net=l[min(z for z in l if z>=cz-.02)].area
        cad=Z.v0_section(P.U.pair(p["fam"],"trial")[1])
        wcad=wall(cad,p["pz"])
        closed=walls[:,0].min()>0.
        assert closed and intact(t,p) and gap[0]>0 and len(sh.get_parts(t[.2]))==4
        # A nonzero, solid embedded prism must connect the end cheeks.
        # A severed throat or cleft under the bore must fail independently.
        broken={z:q.difference(box(-.15,-.30,.15,.30)) for z,q in t.items()}
        cleft={z:q.difference(box(-.15,-1,.15,1)) if z<cz else q for z,q in l.items()}
        assert not intact(broken,p) and not wall(P.pivot(cleft),cz)[0]
        pin={z:q.intersection(box(-.80,-.93,.80,.93)) for z,q in t.items() if 1.95<z<3.41}
        assert abs(P.clearance(l,pin)[0]-gap[0])<1e-6
        assert P.clearance(l,{round(z+.48,2):q for z,q in pin.items()})[0]<1e-8
        stock=P.support(l,t,s)
        assert stock["coverage"]>.999999 and abs(stock["gap"]-.16)<1e-6 and stock["withdraw"]>0
        assert all(len(sh.get_parts(q))==1 for q in s.values())
        assert s[.2].intersection(box(-1,-.5,1,.5)).area>1.8
        assert P.support(l,t,{})["coverage"]==0
        trapped={**s,.2:s[.2].union(t[.2])}
        assert P.support(l,t,trapped)["withdraw"]==0
        patch=box(-.5,-.5,.5,.5)
        assert P.support(l,{.84:patch},{.68:patch})["withdraw"]==0
        assert P.support(l,{.84:patch},{.52:patch})["withdraw"]>0
        # One-sided extrusion failure: no centre bearing floor left.
        fl=[round(1.+i*.16,2) for i in range(4)]
        core=box(-.2,-.4,.2,.4)
        assert all(l[z].covers(core) for z in fl) and all(not cleft[z].covers(core) for z in fl)
        brace=travel[name]
        mass,cg,tm=P.mass(t,local,m,p)
        _,_,lm=P.mass(l,local,m,p)
        assert not (tm&lm).any() and not (m&~(tm|lm)).any()
        def lever(c):
            angles=np.radians([0.,25.] if p["fam"]=="body" else [0.,53.,68.,69.5,70.27])
            return (-c[0]*np.cos(angles)+c[2]*np.sin(angles)).tolist()
        assert min(lever(cg))>=1.30 and min(lever(cg)[:3])>=1.41 and min(lever([0.,0.,0.]))<1.30
        print("NEGATIVE CONTROL OK",name,"slit ring, cut pin, .48 mm raised pin, absent / trapped stock, balanced truck")
        tips=[]
        for k in runs:
            if k["anchored_both"] or r["names"][k["obj"]]!=name: continue
            mesh=trimesh.load(root/f"{name}_upright.stl")
            solid=Q.Cad([(mesh.vertices,mesh.faces)])
            ox,oy,h=p["offset"]
            o=SimpleNamespace(oids=[k["obj"]],unit=lambda x,y,z:(x-ox,y-oy,z-h))
            assert Q.scope_void(solid,k,.16)[0] is False
            tips.extend(Q.intgap_meas(r,o,[k],solid))
        result=ledger[name]=dict(gap=gap,side=ax,net=net,stock=stock,tyre_area=t[.2].area,
            pillar_1_by_096_to_v15=intact(t,p),wall_cad=wcad,wall_central=walls[v<=.4].min(axis=0).tolist(),
            at61=walls[np.isclose(v,.61)].min(axis=0).tolist(),at63=walls[np.isclose(v,.63)].min(axis=0).tolist(),
            wall_stations=dict(zip(map(str,vp),walls.tolist())),levers=lever(cg),internal_gaps=tips)
        print(name,{k:v for k,v in result.items() if k!="wall_stations"})
        print("KIT screens",name,"wall",wcad[1]>=.90,"net",net>=2.,"BEAD-INTGAP",all(k["ok"] for k in tips),
              "climb",brace["climb"],"level",brace["level_stop"])
    (root/"release.json").write_text(json.dumps(ledger,indent=2))


if __name__=="__main__":
    for root in sys.argv[1:]: proof(Path(root))
