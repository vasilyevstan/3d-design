import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md, trimesh, json
from c3_gear_wing import FROZEN_WING, W_BED2AIR
R=Path(__file__).resolve().parents[3]
def stl(p):
    tm=trimesh.load(p);v=np.c_[tm.vertices,np.ones(len(tm.vertices))]@W_BED2AIR.T
    return md.Manifold(md.Mesh64(v.astype("d"),tm.faces.astype("u8")))
P=R/"n3/step6-c01/run5/parts"
n3=stl(P/"Wing-R-3-n3.stl");fr=stl(FROZEN_WING)
print("n3",n3.status(),np.round(n3.bounding_box(),2),n3.volume());print("frozen",fr.status(),np.round(fr.bounding_box(),2),fr.volume())
z=np.load(P/"ungrooved.npz");print({k:z[k].shape for k in z.files})
print(json.dumps(json.load(open(R/"n3/step6-c01/run5/parts.json")))[:1500])
K=1.45460
B=md.Manifold.cube((20/K,16/K,12/K)).translate((122/K,15/K,3/K))
print("frozen-n3 in box",((fr-n3)^B).volume(),"n3-frozen in box",((n3-fr)^B).volume())
d=(fr-n3)^B
for c in d.decompose():
    if c.volume()>0.01:print(" piece",round(c.volume(),3),np.round(np.array(c.bounding_box())*K,2))
