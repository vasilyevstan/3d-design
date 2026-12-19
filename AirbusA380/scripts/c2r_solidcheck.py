"""C2-R2 native freeze and independent local CGAL intersections. The
coordinate-key and zero-face audits are separate; zeros are not fed to CGAL.
"""
import sys
from pathlib import Path
import igl
import igl.copyleft.cgal as cg
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from c2r_crown import bed2fs,read,ref,write
from c2r_local import region


def exact(v,f,mask,weld):
    if weld:
        pairs=cKDTree(v).query_pairs(1e-5,output_type="ndarray")
        _,ids=connected_components(coo_matrix((np.ones(len(pairs)),pairs.T),shape=(len(v),len(v))),directed=False)
        _,first=np.unique(ids,return_index=True);v=v[first];f=ids[f]
    v=np.ascontiguousarray(v,float);f=np.ascontiguousarray(f,"i8")
    t=v[f];nz=np.any(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])!=0,axis=1)
    use=np.flatnonzero(nz);ints=cg.remesh_self_intersections(v,f[use],detect_only=True,cutoff=1000)[2]
    # Check every candidate/remote triangle pair, not just candidates
    # against themselves. Report remote historical intersections separately.
    faces=use[ints];hot=faces[mask[faces].any(1)] if len(faces) else np.empty((0,2),"i8")
    vm=igl.is_vertex_manifold(f[nz]);loc=np.intersect1d(np.unique(f[mask&nz]),np.flatnonzero(~vm))
    return dict(local_intersection_pairs=len(hot),outside_pairs=len(faces)-len(hot),local_bowtie_vertices=len(loc),
         first_intersecting_pair=None if not len(hot) else [hot[0],v[f[hot[0]]]],
         first_bowtie=None if not len(loc) else v[loc[0]],zero_faces_not_passed_to_CGAL=int((~nz).sum()))


def main(r,out):
    out.mkdir(exist_ok=False);d=r.parent;reg=read(d/"trials1/frozen.json");lay=read(reg["layout"][0])["groups"]
    base=np.load(r/"signed-native-bed.npz");new=np.load(r/"crown-reopen/changed-native-bed.npz");pp=r/"packed-crown"
    regs=[("native-parent",base,False),("native-graft",new,False),
          ("packed-parent",np.load(pp/"parent-bed.npz"),True),("packed-graft",np.load(pp/"candidate-bed.npz"),True)]
    V=np.array([[0,0,0],[1,0,0],[0,1,0],[.2,.2,-.5],[.2,.2,.5],[1.,1.,.5],[0.,-1.,0.],[-1.,0.,0.]])
    F=np.array([[0,1,2],[3,4,5],[0,6,7]])
    c=exact(V,F,np.ones(len(F),bool),False)
    if c["local_intersection_pairs"]<1 or c["local_bowtie_vertices"]!=1:raise ValueError("invalid real triangle crossing/bow-tie control")
    rows={};fixed={}
    for group,sg in (("Fuselage-L",-1),("Fuselage-R",1)):
        off=np.array(lay[group]["offset"])
        for sl in (1,2):
            name=group+f" | AMS {sl}";p=base[name+"|v"];pre=bed2fs(p.astype(float),off,sg);post=new[name+"|v"][:len(p)]
            same=(pre[:,0]<=9)|(pre[:,0]>=43.75)|(pre[:,2]<=16)
            brow=(pre[:,0]>3.45)&(pre[:,0]<9)&(pre[:,2]>=17.5)&(abs(pre[:,1])<3.7)
            moved=np.any(p!=post,axis=1)
            if moved[same|brow].any():raise ValueError(("protected original moved",name))
            fixed[name]=dict(original_vertices=len(p),fixed_original=int(same.sum()),fixed_moved=int(moved[same].sum()),
                 x_before_9=int((pre[:,0]<9).sum()),brow_vertices=int(brow.sum()),brow_moved=int(moved[brow].sum()),
                 maximum_delta_mm=float(np.linalg.norm((p-post)[same],axis=1).max()))
            for mode,data,weld in regs:
                v=data[name+"|v"].astype(float);f=data[name+"|f"]
                result=exact(v,f,region(bed2fs(v,off,sg),f,16),weld);rows[name+"/"+mode]=result
                print("CGAL/local",name,mode,result["local_intersection_pairs"],"crossings",result["local_bowtie_vertices"],"bow-tie vertices",flush=True)
    # Rehash every real fixture group; list of [path,hash] pairs is distinct
    # from a single pair. No surrogate box is used to establish source identity.
    def refs(x):
        if isinstance(x,dict):return {k:refs(v) for k,v in x.items()}
        if isinstance(x,list) and isinstance(x[0],list):return [refs(v) for v in x]
        return ref(*x)
    write(out/"exact-solid.json",dict(native_and_packed=rows,retained_fixed_native=fixed,
        protected_faces=ref(*reg["protected_faces"]),frozen_masks=refs(reg["masks"]),cut=ref(*reg["registered_cut_separate_from_legitimate_masks"]),
        negative_control=c,limits=dict(local_self_intersections=0,local_bowties=0,protected_vertex_displacement=0)))
    print("NEGATIVE CONTROL OK independent crossing and shared-vertex bow tie",c["local_intersection_pairs"],c["local_bowtie_vertices"],flush=True)


if __name__=="__main__":main(*(Path(v) for v in sys.argv[1:]))
