import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md, json
from c2_geometry import ref,read,array_mesh
K=1.45460
R=Path(__file__).resolve().parents[3]
g=read(R/"fair-09/one-piece.json")
S={k:array_mesh(r["native64"][0]) for k,r in g["slots"].items()}
for k,m in S.items():print("slot",k,m.status(),round(m.volume(),2),np.round(m.bounding_box(),2))
s=array_mesh(R/"fair-08n/uncut-detailed-support.npz");print("s",s.status(),s.volume())
cuts=[]
for p,_,fl in g["gear_cuts"]["cuts"]:
    m=array_mesh(p);print(Path(p).name,fl,np.round(m.bounding_box(),3),round(m.volume(),2));cuts.append(m)
    if fl=="mirror":cuts.append(m.mirror((0,1,0)))
die=array_mesh(R/"fair-08n/gear-cut.npz");print("die",np.round(die.bounding_box(),3),die.volume())
U=md.Manifold.batch_boolean(list(S.values()),md.OpType.Add)
C=md.Manifold.batch_boolean(cuts+[die],md.OpType.Add)
void=(C^s)-U;print("void in s",void.volume(),len(void.decompose()))
out=C-s;print("C outside s",out.volume())
# nose cutter section
n=cuts[0]
for xn in (14,15,16,17,18,19,20,21,22):
    x=xn/K;sl=n.slice((1,0,0),x) if False else None
    b=(n^md.Manifold.cube((0.02,40,80)).translate((x,-20,0))).bounding_box()
    sb=(s^md.Manifold.cube((0.02,4,80)).translate((x,-2,0))).bounding_box()
    print("nose X new",xn,"cut Z new",np.round(np.array(b)[[2,5]]*K,3),"Y",np.round(np.array(b)[[1,4]]*K,3),"OML Zmin new",round(sb[2]*K,3))
# belly at BLG
for yy in (9.0,10.528,12.0):
    x=147.90/K;y=yy/K
    b=(s^md.Manifold.cube((0.02,0.02,80)).translate((x,y,0))).bounding_box()
    print("belly at X147.90 |Y|",yy,"Z new",round(b[2]*K,3))
for xn in (150,154,158):
    for yy in (6.4,8.6):
        b=(s^md.Manifold.cube((0.02,0.02,80)).translate((xn/K,yy/K,0))).bounding_box();print("BR3",xn,yy,round(b[2]*K,3))
