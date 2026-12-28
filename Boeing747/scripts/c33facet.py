"""Extract the two AM2 section polygons once, before the Blender build."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from c33cut import release
from c32base import BASE
from c33root import S,SEAM,from_json


def main(reference):
    model=Path(__file__).resolve().parents[1]
    expected=json.loads(release("data/sha256.json"))["installed"]
    src=from_json(reference)
    _,le,te,*_=src.row(SEAM)
    data=dict(commit="5a2a2c6",y=66.,x=[le*S,te*S],hands={})
    for side,s in zip("LR",(-1,1)):
        name=f"Wing_{side}_1_Alloy.stl"
        file=BASE/"stl"/name
        digest=hashlib.sha256(file.read_bytes()).hexdigest()
        assert digest==expected[name]
        m=trimesh.load(file)
        seg=trimesh.intersections.mesh_plane(m,[0,1,0],[0,s*66,0])[:,:,[0,2]]
        # Each segment of the unmodified cut is retained, including vertical
        # notch walls. Bridge only the three upper groove cuts in the chart:
        # the common native cutters, not phi, produce the recesses.
        p=np.unique(seg.reshape(-1,2),axis=0)
        f=np.clip((p[:,0]/S-le)/(te-le),0.,1.)
        upper,lower=[np.array([S*src.root_skin(x/S,SEAM,t,k)
                              for (x,z),t in zip(p,f)]) for k in ("upper","lower")]
        u=p[:,1]-upper
        b=p[:,1]-lower
        lo=abs(b)<.01
        hi=(u>-.09)&~lo
        notch=(~lo)&(~hi)&(f<.99999)
        idx=np.where(notch)[0]
        groups=np.split(idx,np.where(np.diff(f[idx])>.02)[0]+1)
        assert len(groups)==3
        cuts=[[f[g].min(),f[g].max(),p[g,1].min()] for g in groups]
        rec=dict(name=name,sha256=digest,segments=seg.tolist(),grooves=cuts)
        for key,mask in (("upper",hi),("lower",lo)):
            rows=np.c_[f[mask],p[mask,1]]
            if key=="upper": rows=np.vstack(([0,p[0,1]],rows))
            assert rows[0,0]<1e-6 and rows[-1,0]>.999999
            rows[0,0]=0.
            rows[-1,0]=1.
            rec[key]=rows[np.r_[True,np.diff(rows[:,0])>1.e-12]].tolist()
            rec[key+"_f"]=f[mask|(notch if key=="upper" else False)].tolist()
        data["hands"][side]=rec
        print(side,digest,len(seg),"edges",cuts)
    (model/"data/c33-y66-facet.json").write_text(json.dumps(data,indent=1)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
