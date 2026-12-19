"""Independent face (not vertex) normal-distance proof from native triangles.
Extrude each old skin triangle ±.10 *its own normal*. Intersection against
either registered lip solid catches an edge crossing with no contained vertex.
"""
import sys, json, hashlib
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh

def scan(F,V,face):
    a=V[face];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
    lips=[]
    for dz,expected in [(0.,'1b59dc88601f530701373858561da9ae4e22d36da98d274cf93cd6e42bdd3483'),
                        (.30,'7eb860f1da8377ebd3054bb273f80903d24f4260d443a77d621b6a7ce3615870')]:
        p=F/f'aircraft-run7/FS-skin1/dz{dz:.2f}/fixed_lip.stl'
        assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
        m=trimesh.load(p);lips.append(md.Manifold(md.Mesh64(m.vertices.copy(),m.faces.astype('uint64'))))
    result=np.zeros((len(a),2),dtype=bool)
    for i,m in enumerate(lips):
        bounds=np.array(m.bounding_box()).reshape(2,3)
        mask=np.all((a.max(axis=1)+.1*abs(n)>=bounds[0]) & (a.min(axis=1)-.1*abs(n)<=bounds[1]),axis=1)
        for k in np.flatnonzero(mask):
            prism=md.Manifold.hull_points(np.vstack([a[k]+.1*n[k],a[k]-.1*n[k]]))
            if prism.is_empty():raise ValueError(('degenerate prism',k))
            # min_gap with positive search radius includes tangencies; zero
            # is an ordinary intersection of closed volumes, not a penetration.
            result[k,i]=prism.min_gap(m,.000002)<1e-9
    return result
def audit(F,D):
    old=np.load(D/'source-correspondence.npz');new=np.load(D/'installation/uncut-pressure-body.npz')
    V=old['v'];N=new['v'];face=new['f'][:int(old['front_faces'])]
    held=scan(F,V,face);diff=np.linalg.norm(N-V,axis=1)
    ds=diff[face].max(axis=1)
    W=[]
    for j in range(2):
        ids=np.where(held[:,j])[0];k=ids[ds[ids].argmax()]
        W.append(dict(dz=[0,.30][j],held_faces=len(ids),moved_faces=int((ds[ids]>1e-9).sum()),
                      maximum_mm=float(ds[k]),face=int(k),vertices=V[face[k]].tolist(),
                      exactly_unchanged=bool(np.all(ds[ids]<=1e-12))))
    np.savez_compressed(D/'protected-face-ids.npz',held=held)
    (D/'faceguard.json').write_text(json.dumps(W,indent=2)+'\n');print('NATIVE GUARD',W,flush=True)
    return held
if __name__=='__main__':audit(*(Path(p) for p in sys.argv[1:]))
