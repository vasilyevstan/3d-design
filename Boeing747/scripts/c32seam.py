"""AM7 FB1. Move the actual lined socket and tongue to the REC blade.

Use the existing seam faces at 39.747936, not a re-loft. End the
engagement in a perpendicular butt face at |Y|=66. The mouth extends
only to clip both tilted inserts flush with the new cut plane.
"""
from pathlib import Path
import json,sys,shutil
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
import manifold3d as mf
from c32wing import BREAK,S,FIVE,WINGS

SEAM=66.
R=Rotation.from_euler("xy",[10.,.35],degrees=True).as_matrix()
OLD=np.array([171.90982819,BREAK,24.13644695])
CENTRE=np.array([187.10,66.,29.21])


def load(path):
    m=trimesh.load(path)
    v,f=np.asarray(m.vertices),np.asarray(m.faces,dtype=np.uint64)
    a=mf.Manifold(mf.Mesh64(v,f))
    assert a.status()==mf.Error.NoError
    return a


def restore_edge(t,path):
    """The kernel removes collinear planar boundary points. Put those
    points back on their exact edges, without moving any other vertex."""
    src=trimesh.load(path)
    v=t.vertices.copy()
    f=t.faces.copy()
    for p in src.vertices[abs(src.vertices[:,1])==SEAM]:
        if (v==p).all(axis=1).any(): continue
        hits=[]
        for k in range(3):
            i,j,l=np.roll(f,-k,axis=1).T
            u=v[j]-v[i]
            a=((p-v[i])*u).sum(1)/(u*u).sum(1)
            d=np.linalg.norm(v[i]+a[:,None]*u-p,axis=1)
            for h in np.where((d<1.e-8)&(a>0.)&(a<1.))[0]:
                hits.append((h,i[h],j[h],l[h]))
        assert len(hits)==2,(p,hits)
        for h,i,j,l in hits:
            f[h]=[i,len(v),l]
            f=np.vstack((f,[len(v),j,l]))
        v=np.vstack((v,p))
    return trimesh.Trimesh(v,f,process=False)


def save(folder,geo,name,a,source=None):
    me=a.to_mesh64()
    t=trimesh.Trimesh(me.vert_properties[:,:3].astype("f"),me.tri_verts)
    if source: t=restore_edge(t,source)
    assert a.status()==mf.Error.NoError and t.is_volume,(name,a.status(),t.is_volume)
    t.export(folder/"stl"/name)
    row=next(p for group in geo["parts"].values() for p in group if p["stl"]==name)
    row["volume_mm3"]=float(t.volume)


def box(lo,hi):
    return mf.Manifold.cube(np.subtract(hi,lo)).translate(lo)


def handed(a,sign):
    return a if sign>0 else a.mirror((0,1,0))


def transplant(stub,panel):
    raw=box((162.,29.6,21.60),(181.8,BREAK,26.80))
    mortise=raw-stub
    tongue=panel.trim_by_plane((0,-1,0),-BREAK)
    # Rigid motion, with depth set by the actual deepest corner, 55.60.
    t=CENTRE-R@OLD
    dy=55.6-((mortise.to_mesh64().vert_properties[:,:3]@R.T+t)[:,1].min())
    t+=dy*R[:,1]/R[1,1]
    def transfer(m):
        lo,hi=np.array(m.bounding_box()).reshape(2,3)
        ext=box((lo[0],hi[1],lo[2]),(hi[0],hi[1]+1.,hi[2]))
        return (m+ext).transform(np.c_[R,t]).trim_by_plane((0,-1,0),-SEAM)
    return raw,transfer(mortise),transfer(tongue),t


def make(src,out,p3=None):
    out.mkdir(exist_ok=False)
    shutil.copytree(src/"stl",out/"stl")
    shutil.copyfile(src/"stand31.json",out/"stand31.json")
    geo=json.loads((src/"geometry.json").read_text())
    geo["c32_seam"]={}
    stub=load(src/"stl"/FIVE)
    for name,s in zip(WINGS,(-1,1)):
        panel=handed(load(src/"stl"/name),s)
        host=handed(stub,s)
        raw,slot,key,t=transplant(host,panel)
        centre=R@OLD+t
        m=panel.trim_by_plane((0,1,0),BREAK)
        inner=m.trim_by_plane((0,-1,0),-SEAM)
        outer=m.trim_by_plane((0,1,0),SEAM)
        body=((host+raw)+inner)-slot
        blade=outer+key
        stub=handed(body,s)
        group=name[:6]
        j=next(j for j in geo["joints"] if j["part"]==group)
        j["axis"]=(R[:,1]*[1,s,1]).tolist()
        j["center"]=((centre-R[:,1]*2*S)*[1,s,1]/S).tolist()
        geo["c32_seam"][group]=dict(y=SEAM,t=t.tolist(),R=R.tolist(),key=key.bounding_box(),slot=slot.bounding_box())
        # .60 external wall: remove only the open mouth. Test on the
        # intact bare host, not the air inside the assembled key.
        ball=mf.Manifold.sphere(.60/np.cos(np.pi/16)**2+.001,16)
        shell=(slot.minkowski_sum(ball)-slot).trim_by_plane((0,-1,0),-SEAM+.60)
        missing=shell-body
        print(group,geo["c32_seam"][group],flush=True)
        print("shell air",missing.volume(),missing.bounding_box(),"intersect",(body^blade).volume(),
              "closed",body.status(),blade.status(),flush=True)
        save(out,geo,name,handed(blade,s),src/"stl"/name)
        if p3:
            # Changing inboard triangulation can permute the kernel's
            # export order on the unmodified side of the cut. Prove
            # every oriented triangle equal before preserving P3 order.
            def faces(path):
                tri=trimesh.load(path/"stl"/name,process=False).triangles
                return sorted(min(tuple(map(tuple,np.roll(f,k,axis=0))) for k in range(3)) for f in tri)
            a,b=faces(p3),faces(out)
            bad=b.copy()
            bad[0]=tuple(reversed(bad[0]))
            assert a==b and a!=sorted(bad)
            shutil.copyfile(p3/"stl"/name,out/"stl"/name)
            print("GATE AM27 P3 faces PASS / NEGATIVE CONTROL OK:",name,len(a),"reversed face")
    save(out,geo,FIVE,stub)
    if p3:
        # Keep the seat's 142 archived triangles including its real
        # 55 nm-high land. Re-diagonalising those nearly coplanar points
        # changes the insertion result even with identical coordinates.
        prior,live=(trimesh.load(root/"stl"/FIVE) for root in (p3,out))
        def seat(mesh):
            return (abs(mesh.triangles[:,:,2]-19.49629)<.00010).all(1)
        a,b=prior.triangles[seat(prior)],live.triangles[seat(live)]
        def vertices(q):
            return set(map(tuple,q.reshape(-1,3)))
        assert len(a)==len(b)==142 and vertices(a)==vertices(b)
        shifted=b.copy()
        shifted[0,0,2]+=.01
        assert vertices(a)!=vertices(shifted)
        tri=np.concatenate((live.triangles[~seat(live)],a))
        same=trimesh.Trimesh(tri.reshape(-1,3),np.arange(3*len(tri)).reshape(-1,3))
        assert same.is_volume and abs(same.volume-live.volume)<1e-7
        same.export(out/"stl"/FIVE)
        print("GATE AM27 socket faces PASS / NEGATIVE CONTROL OK: same XYZ, restored 142 seat faces; +.01 mm")
    (out/"geometry.json").write_text(json.dumps(geo,indent=1))


if __name__=="__main__":
    make(*map(Path,sys.argv[1:]))
