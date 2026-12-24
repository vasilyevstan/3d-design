"""b15 copy of the challenger's n10_val_bay.py (S/review-N10) with ALONG_AXIS=1: the tree is pulled out along the 8.5 deg N socket axis
(body X shifts -dz*tan 8.5 per dz down) instead of straight down. ALONG_AXIS=0 reproduces the original."""
#!/usr/bin/env python3
"""Reconstruct the packed NLG bay support tree; test straight-out removal."""
import argparse
import json
import zipfile
from pathlib import Path
from collections import defaultdict,deque
import numpy as np
import shapely as sh
from n10_val_skin import bounds
from n10_val_deposit import moves


import os, math, shapely.affinity
AXIS=os.environ.get("ALONG_AXIS","1")=="1"; TAN8=math.tan(math.radians(8.5))
def run(kit,fspec):
    rb,off=bounds(fspec,"fore")
    K=defaultdict(list);M=defaultdict(list)
    with zipfile.ZipFile(kit) as f:raw=f.read("Metadata/plate_1.gcode")
    # Crop well beyond the intended ceiling tree, not at the width of the slot.
    W=sh.box(20.,-7.5,34.,7.5)
    S=sh.box(23.,-2.25,28.90,2.25)
    bb=sh.get_coordinates(W.exterior)@rb[:2,:2]+off[:2]
    bl,bh=bb.min(0)-.7,bb.max(0)+.7
    for ln,obj,z,h,role,tool,w,e,pts in moves(raw):
        bz=z-off[2]
        if not (8.35<bz<20.5):continue
        role=role.lower()
        if np.any(pts.min(0)>bh) or np.any(pts.max(0)<bl):continue
        if b"support" not in role and any(s in role for s in (b"custom",b"wipe",b"brim",b"skirt",b"prime")):continue
        q=(pts-off[:2])@rb[:2,:2].T
        cap=sh.buffer(sh.LineString(q),w/2,quad_segs=12)&W
        if cap.is_empty:continue
        (K if b"support" in role else M)[round(z,3)].append(cap)
    model={z:sh.union_all(g) for z,g in M.items()}
    supp={z:list(g for g in sh.get_parts(sh.union_all(v)) if g.geom_type=="Polygon" and g.area>.005) for z,v in K.items()}
    zkeys=sorted(supp);idx={z:j for j,z in enumerate(zkeys)}
    roots=[]
    for z in reversed(zkeys):
        if z+(-off[2])<19.35:break
        roots += [(z,j) for j,g in enumerate(supp[z]) if g.intersection(S).area>.35]
    for comp0 in roots[:]:
        if all(comp0[0]!=z or comp0[1]!=j for z,j in roots):raise AssertionError
    def graph(roots,cut=-1,gap=.008):
        seen=set();todo=deque(roots)
        while todo:
            z,j=todo.popleft()
            if (z,j) in seen or z<cut:continue
            seen.add((z,j))
            u=idx[z]
            for ux in (u-1,u+1):
                if 0<=ux<len(zkeys) and abs(zkeys[ux]-z)<=.121:
                    z1=zkeys[ux]
                    for j1,v in enumerate(supp[z1]):
                        if (z1,j1) not in seen and supp[z][j].buffer(gap).intersection(v).area>.003:todo.append((z1,j1))
        return seen
    todo=set(roots);all_trees=[]
    levels=[round(z,3) for z in sorted(model)]
    while todo:
        seed=sorted(todo,reverse=True)[0]
        frontier=graph([seed],cut=4.5)
        todo-=frontier
        near=defaultdict(list)
        for z,j in frontier:near[z].append(supp[z][j])
        tree={z:sh.union_all(g) for z,g in sorted(near.items())}
        tab=[dict(z=z,zb=z-off[2],area=g.area,body_bounds=g.bounds,pieces=len(sh.get_parts(g))) for z,g in tree.items()]
        drop={}
        for n in range(1,52):
            dz=round(n*.12,3);v=[]
            for z,g in tree.items():
                z1=round(z-dz,3)
                if z1 not in model:continue
                q=sh.affinity.translate(g,-dz*TAN8,0).intersection(model[z1]) if AXIS else g.intersection(model[z1])
                if q.area>.00001:
                    p=q.representative_point()
                    v.append(dict(source_z=z,target_z=z1,target_body=[p.x,p.y,z1-off[2]],collision_area=q.area))
            if v:drop[str(dz)]=max(v,key=lambda x:x["collision_area"])
        gap=[]
        for z,g in tree.items():
            for zz in (round(z+.12,3),round(z+.24,3),round(z+.36,3)):
                if zz not in model:continue
                q=g.intersection(model[zz])
                if q.area>.25:
                    P=q.representative_point()
                    gap.append(dict(clearance=round(zz-z-.12,3),source_z=z,model_z=zz,
                                    body=[P.x,P.y,z-off[2]],xy_overlap=q.area))
        all_trees.append(dict(seed=seed,n=len(tree),sections=tab,extraction=drop,roof=sorted(gap,key=lambda x:x["clearance"])[:15],
                              cut_body_z=4.5-off[2]))
    return all_trees


if __name__=="__main__":
    q=argparse.ArgumentParser()
    for k in ("kit","spec","out"):q.add_argument(k,type=Path)
    a=q.parse_args()
    a.out.write_text(json.dumps(run(a.kit,a.spec),indent=2))
