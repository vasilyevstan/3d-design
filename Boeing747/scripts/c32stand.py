"""Recompute, never transplant, clearances affected by the new swept parts.
The peg, its socket and every point of the stand itself are unchanged.
"""
from pathlib import Path
import sys,json
import numpy as np
import trimesh
import c31stand as T
from c32base import BASE


def run(kit):
    data=json.loads((kit/"geometry.json").read_text())
    report=json.loads((BASE/"data/stand31.json").read_text())
    spec=data["stand31"]
    assert spec==report["stand31"]
    post=T.post(T.stand_body_q(spec["neck_cut_z"]),spec["pivot"])
    def mesh(n):
        m=trimesh.load(kit/"stl"/n)
        return T.G.from_arrays(m.vertices,m.faces)
    # Only triangles near the post can come within 10 mm. First cull
    # by the bounding box of the entire withdrawn and tilted shoulder.
    local=T.G.box(180,250,-32,32,-45,36)
    static=[]
    for group,parts in data["parts"].items():
        if group=="Stand": continue
        for row in parts:
            k=mesh(row["stl"])
            assert not k.is_empty()
            if k.bounding_box()[2]<-2: raise ValueError(row["stl"])
            q=k^local
            if not q.is_empty(): static.append(q)
    report["static_gap"]=round(min(post.min_gap(q,10.) for q in static),5)
    env={}
    for name in data["c32_gear"]:
        e,detail=T.swept_envelope(kit,data,name)
        report["sweep"][name]=detail
        report["swept_gap_minus_play"][name]=round(post.min_gap(e,10.)-T.PLAY,5)
        env[name]=e
    m0=np.asarray(report["mouth_centre"])
    report["extraction"]=[]
    obstacles=T.G.union(static+list(env.values()))
    assert not obstacles.is_empty()
    for nm,axis in (("0",None),("pitch+5",(0,1,0)),("pitch-5",(0,-1,0)),("roll+5",(1,0,0)),("roll-5",(-1,0,0))):
        R=np.eye(3) if axis is None else T.rot_about(np.zeros((1,3)),np.zeros(3),axis,T.TILT)[1]
        vec=R@T.AX
        worst=(10.,0.)
        for d in np.arange(0.,T.EXTRACT+1e-9,.05):
            moved=post.transform(T.mt(np.c_[R,m0-R@m0-d*vec]))
            worst=min(worst,(moved.min_gap(obstacles,10.),float(d)))
        row=dict(tilt=nm,min_gap=round(worst[0],5),at_d=round(worst[1],3),step=.05,bound=round(worst[0]-.025,5))
        report["extraction"].append(row)
        print(row,flush=True)
    (kit/"stand31.json").write_text(json.dumps(report,indent=1))


if __name__=="__main__": run(Path(sys.argv[1]))
