"""C2-R2: topological defects on the actual native/serialized owners and
material-section probes on the ruled 96 meridians. No display normals.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from c2r_crown import Graft,Mesh,bed2fs,decode,read,ref,write
from c2_geometry import radii


def norm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-30)
def angle(v,w):
    a,b=norm(v),norm(w)
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),(a*b).sum(-1)))


def region(fs,f,floor):
    t=fs[f];lo,hi=t.min(1),t.max(1)
    return ((hi[:,0]>=9-1e-5)&(lo[:,0]<=43.75+1e-5)&(hi[:,2]>=floor-1e-5))


def defects(v,f,local,tol):
    if tol:
        pairs=cKDTree(v).query_pairs(tol,output_type="ndarray")
        _,ids=connected_components(coo_matrix((np.ones(len(pairs)),pairs.T),shape=(len(v),len(v))),directed=False)
        _,keep=np.unique(ids,return_index=True);u=v[keep];z=ids[f]
    else:u=v;z=f
    e=np.vstack((z[:,[0,1]],z[:,[1,2]],z[:,[2,0]]))
    E,k,n=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True)
    forward=np.bincount(k,weights=e[:,0]<e[:,1]);loc=np.bincount(k,weights=np.tile(local,3))>0
    mis=(n==2)&(forward!=1);bad=(n!=2)|mis
    t=u[z];area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);zero=np.all(area==0,axis=1)
    def ek(j):
        return tuple(sorted(tuple(r) for r in np.rint(u[E[j]]*1e5).astype("i8")))
    def fk(j):
        return tuple(sorted(tuple(r) for r in np.rint(t[j]*1e5).astype("i8")))
    def row(flag):
        sel=loc==flag;faces=local==flag
        bj=np.flatnonzero(bad&sel);j=np.flatnonzero(zero&faces)
        return dict(open=int(np.sum((n==1)&sel)),three=int(np.sum((n==3)&sel)),four=int(np.sum((n==4)&sel)),
          higher=int(np.sum((n>4)&sel)),orientation=int((mis&sel).sum()),zero_faces=len(j),
          edge_witness=None if not len(bj) else [int(n[bj[0]]),u[E[bj[0]]]],
          face_witness=None if not len(j) else t[j[0]])
    return dict(local=row(True),remote=row(False)),{(ek(int(j)),int(n[j]),bool(mis[j])) for j in np.flatnonzero(~loc&bad)},{
        fk(j) for j in np.flatnonzero(~local&zero)}


def topo(r,g,out,packed=None,baseline=None,welded_native=False):
    out.mkdir(exist_ok=False);reg=read(r.parent/"trials1/frozen.json");lay=read(reg["layout"][0])["groups"]
    src=np.load(r/"signed-native-bed.npz");gg=read(g/"crown.json");rows={}
    cand=np.load(packed) if packed else None
    if packed:
        base=np.load(baseline or packed.with_name("parent-bed.npz"))
    for name,row in gg["owners"].items():
        group,sl=Path(name).stem.rsplit("-",1);n=group+" | AMS "+sl;sg=1 if group.endswith("R") else -1
        old=(base[n+"|v"],base[n+"|f"]) if packed else (src[n+"|v"],src[n+"|f"])
        z=np.load(ref(*row["mesh"])[0]);new=(cand[n+"|v"],cand[n+"|f"]) if packed else (z["v"],z["f"])
        objs={}
        modes=[("reopened native / 1e-5",1e-5)] if welded_native else (
            [("placed 3MF float32",1e-5)] if packed else [("native indexed",0),("serialized STL",1e-5)])
        for mode,tol in modes:
            v,f=old;V,F=new
            if mode=="serialized STL":v,f=decode(ref(*reg["bed"][name])[0]);V,F=decode(ref(*row["stl"])[0])
            v,V=[a.astype("f4").astype(float) for a in (v,V)]
            m=region(bed2fs(v,lay[group]["offset"],sg),f,gg["floor"])
            M=region(bed2fs(V,lay[group]["offset"],sg),F,gg["floor"])
            # Conservative ROI includes every moved face, boundary and recut;
            # tag the actual moved-vertex/incident subset separately below.
            a,ae,az=defects(v,f,m,tol);b,be,bz=defects(V,F,M,tol)
            j=int(np.flatnonzero(M)[len(np.flatnonzero(M))//2])
            c,_,_=defects(V,np.vstack([F,F[j]]),np.r_[M,True],tol)
            bad=sum(b["local"][k] for k in ("open","three","four","higher","zero_faces","orientation"))
            if c["local"]["three"]<=b["local"]["three"]: # use a verified clean-area source face
                fs=bed2fs(V,lay[group]["offset"],sg);t=fs[F];ids=np.flatnonzero(M&(t[:,:,2].min(1)>(25 if sl=="1" else 24))&
                     (t[:,:,0].min(1)>30)&(t[:,:,0].max(1)<40))
                j=int(ids[len(ids)//3]);c,_,_=defects(V,np.vstack([F,F[j]]),np.r_[M,True],tol)
            if c["local"]["three"]<=b["local"]["three"]:raise ValueError(("duplicate control inert",name,j))
            actual=None
            if mode=="native indexed":
                # The builder retains old IDs and appends on-face refinements.
                moved=np.ones(len(V),bool);moved[:len(v)]=np.any(V[:len(v)]!=v,axis=1)
                fs=bed2fs(V,lay[group]["offset"],sg)
                moved&=(fs[:,0]>=9-1e-6)&(fs[:,0]<=43.75+1e-6)&(fs[:,2]>=gg["floor"]-1e-5)
                actual=defects(V,F,np.any(moved[F],axis=1)&M,0)[0]["local"]
            oldcoords={s[0] for s in ae};newcoords={s[0] for s in be}
            objs[mode]=dict(parent=a,candidate=b,remote_new_bad_edges=len(newcoords-oldcoords),remote_new_zero_faces=len(bz-az),
              remote_changed_incidence_or_orientation_signatures=len(be-ae),
              remote_added_example=next(iter(be-ae),None),local_defect_count=bad,incident_subset=actual,
              duplicate_control=dict(face=j,three_before=b["local"]["three"],three_after=c["local"]["three"]),
              qualification="Incidence/orientation/zero area; a defect disproves G-T1. No positive bow-tie or self-intersection claim.")
            print("G-T1",name,mode,"local faults",bad,"new remote edges/zero",len(newcoords-oldcoords),len(bz-az),
                  "NEGATIVE CONTROL OK duplicate three-way",b["local"]["three"],"->",c["local"]["three"],flush=True)
        rows[name]=objs
    write(out/"topology.json",rows)


def sample_ring(mesh,aim):
    # Each ray lies at exactly one X and comes from the same material
    # meridian. Work in a full host, or both *actual* halves together.
    mid=np.zeros_like(aim);mid[:,:,0]=aim[:,:,0];mid[:,:,2]=(.5*(aim[:,0,2]+aim[:,48,2]))[:,None]
    delta=aim-mid;start=mid+norm(delta)*55;stop=mid
    t,i=mesh.rays(start.reshape(-1,3),stop.reshape(-1,3));hit=i.reshape(aim.shape[:2])>=0
    t=np.where(i>=0,t,0.)
    v=start+t.reshape(*hit.shape,1)*(stop-start);return v,hit


def dihedral(v):
    a,b=v[:-1],v[1:];ar=np.roll(a,1,axis=1);bf=np.roll(b,-1,axis=1)
    l=norm(np.cross(a-ar,b-ar));r=norm(np.cross(bf-a,b-a))
    deg=angle(l,r)
    # Both cross products point inward for this XYZ ring ordering.
    # Determine the convex sign from the two incident face interiors.
    sign=np.sign(np.sum(r*(ar-a),axis=-1))
    return deg*sign


def meridians(r,g,out,actual=None):
    out.mkdir(exist_ok=False);d=r.parent;reg=read(d/"trials1/frozen.json");z=read(g/"crown.json")
    G=Graft(d,z["floor"]);x=np.arange(70,354)/8;P,T=G.param(x);a=np.arange(96)*2*np.pi/96
    pr=radii(P,x,a);trial=radii(T,x,a);A,w=G(pr.reshape(-1,3));aim=A.reshape(pr.shape)
    t=np.load(ref(*z["source_G"])[0]);old=np.load(ref(*reg["uncut"])[0])
    M=Mesh(t["v"][t["f"]],"new physical host before recutting");parent=Mesh(old["v"][old["f"]],"parent host")
    lay=read(reg["layout"][0])["groups"];tri=[];orig=[]
    src=np.load(r/"signed-native-bed.npz")
    actual_base=np.load(d/"native-fs.npz") if actual else None
    dat=np.load(actual) if actual else None
    for name,row in z["owners"].items():
        group,slot=Path(name).stem.rsplit("-",1);k=group+" | AMS "+slot;sg=1 if group.endswith("R") else -1
        u=np.load(row["mesh"][0]);off=lay[group]["offset"]
        tri.append(dat[k+"|v"][dat[k+"|f"]] if dat is not None else bed2fs(u["v"].astype(float),off,sg)[u["f"]])
        orig.append(actual_base[k+"|v"][actual_base[k+"|f"]] if actual_base is not None
                    else bed2fs(src[k+"|v"].astype(float),off,sg)[src[k+"|f"]])
    mats=Mesh(np.vstack(tri),"physical cut owners");held=Mesh(np.vstack(orig),"physical parent")
    rows={};core=(x[:-1]>=12)&(x[1:]<=36.25);weight=w.reshape(len(x),96)
    # Actual source ellipse chords and registered trial rings, not smoothed normals.
    pref,pok=sample_ring(parent,pr);pd,td=dihedral(pref),dihedral(trial)
    for key,m,base in (("uncut_host",M,parent),("physical_owners",mats,held)):
        V,hit=sample_ring(m,aim);B,h0=sample_ring(base,pr)
        disp=np.linalg.norm(V-aim,axis=2);near=hit&(disp<.006)
        # A registered hole or recess is not a missing generator invented
        # from a loft. Report excluded cells; do not certify the surface there.
        axial=angle(V[1:-1]-V[:-2],V[2:]-V[1:-1]);band=(weight[1:-1]>0)&near[:-2]&near[1:-1]&near[2:]
        ang=dihedral(V)
        same=near[:-1]&near[1:]&np.roll(near[:-1],1,axis=1)&np.roll(near[1:],-1,axis=1)
        used=same&(weight[:-1]>0)&(weight[1:]>0)
        lower=np.where(core[:,None],td,np.minimum(pd,td));upper=np.where(core[:,None],td,np.maximum(pd,td))
        excess=np.maximum(lower-ang,ang-upper);mask=used&(excess>.25)
        def worst(q,mask,xs):
            if not np.any(mask):return None
            i,j=np.unravel_index(np.where(mask,q,-np.inf).argmax(),mask.shape)
            return dict(x=float(xs[i]),meridian=int(j),value=float(q[i,j]))
        joins={}
        for x0 in (9,43.75):
            i=np.where(x==x0)[0][0];valid=np.all(hit[i-1:i+2],axis=0)&h0[i]
            t=angle(V[i]-V[i-1],V[i+1]-V[i]);q=np.linalg.norm(V[i]-B[i],axis=1)
            joins[str(x0)]=dict(valid=int(valid.sum()),missing=np.flatnonzero(~valid),maximum_step_tangent_deg=float(t[valid].max()),
                 worst_meridian=int(np.where(valid,t,-np.inf).argmax()),position_delta_max_on_ray=float(q[valid].max()),
                 tangent_by_meridian=[float(v) if h else None for v,h in zip(t,valid)],
                 position_delta_by_meridian=[float(v) if h else None for v,h in zip(q,valid)])
        # Fault one existing section, measure both adjacent triangles as usual.
        ctrl=V.copy();i=np.where(x==22)[0][0];j=3;axis=norm(ctrl[i,j]-np.array([22.,0.,(P[i,0]+P[i,1])/2]));ctrl[i,j]+=.02*axis
        cd=dihedral(ctrl);ce=np.maximum(lower-cd,cd-upper)
        if not ce[i,j]>.25:raise ValueError(("bump control inert",key,ce[i,j]))
        rows[key]=dict(joins=joins,axial_worst=worst(axial,band,x[1:-1]),circumferential_worst_deviation=worst(excess,used,x[:-1]),
            active_cells=int(used.sum()),cells_excluded_due_to_cut_or_missing=int(((weight[:-1]>0)&~same).sum()),
            angular_failures=int(mask.sum()),concave=int((used&(ang<0)).sum()),
            bump_control=dict(x=22.,meridian=j,old=float(ang[i,j]),new=float(cd[i,j]),distance_outside_reference_deg=float(ce[i,j]),limit=.25))
        with (out/(key+".npz")).open("xb") as h:np.savez_compressed(h,x=x,xyz=V,physical_hit=hit,near_uncut=near,angular=ang,axial=axial)
        print("G-F JOIN",key,[(k,v["maximum_step_tangent_deg"],v["valid"]) for k,v in joins.items()],
              "AXIAL",rows[key]["axial_worst"],"CIRC",rows[key]["circumferential_worst_deviation"],
              "NEGATIVE CONTROL OK .020 radial",ce[i,j],flush=True)
    write(out/"meridians.json",rows)


if __name__=="__main__":
    def native_weld(r,g,out):
        topo(r,g,out,r/"reopened/changed-native-bed.npz",r/"signed-native-bed.npz",True)
    {"topo":topo,"sections":meridians,"native-weld":native_weld}[sys.argv[1]](*(Path(v) for v in sys.argv[2:]))
