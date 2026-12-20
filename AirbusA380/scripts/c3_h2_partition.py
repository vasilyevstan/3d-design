"""Construct one common cut graph before emitting any owner. A geometric
edge is contracted for *all* its material sheets or for none of them.
Incidence, non-flip and manufacturing coordinates are checked in the loop.
Never independently simplifiy exported STLs or weld a finished file."""
import numpy as np
import manifold3d as md
from c2_geometry import write
from c2r_crown import fs2bed
from c3_detail import arr,mm
from c3_audit import topo,weld

def alt(v,f):
    p=v[f];e=p-np.roll(p,1,axis=1)
    return np.linalg.norm(np.cross(e[:,0],e[:,1]),axis=1)/np.maximum(np.linalg.norm(e,axis=2).max(1),1e-20)
def source_faces(m,origin):
    a=m.to_mesh64();on=np.zeros(len(a.tri_verts),bool)
    for i,k in enumerate(a.run_original_id):
        if int(k)==origin and np.allclose(a.run_transform[i],np.c_[np.eye(3),np.zeros(3)].T,atol=1e-12,rtol=0):
            on[int(a.run_index[i])//3:int(a.run_index[i+1])//3]=True
    return on
def shared_keys(F,L):
    K=np.sort(F,axis=1);_,i,inv,n=np.unique(K,axis=0,return_index=True,return_inverse=True,return_counts=True)
    return int(np.sum(n==2)),i,inv,n
def make(v0,f0,q0,off,sg,cap=.0016,local=None):
    # Build unique indices across owners ONLY for choosing operations.
    # Face IDs survive, so smooth-sheet provenance is never inferred by
    # normal angle. No welding tolerance is a topology acceptance gate.
    V,ix,inv=np.unique(np.round(np.vstack(v0),11),axis=0,return_index=True,return_inverse=True)
    V=np.vstack(v0)[ix];native=V.copy();bp=fs2bed(V,off,sg).astype("f4").astype(float)
    ends=np.cumsum([0]+[len(v) for v in v0]);polys=[inv[ends[i]:ends[i+1]][f] for i,f in enumerate(f0)]
    F=np.vstack(polys);L=np.repeat(np.arange(len(f0)),[len(f) for f in f0]);Q=np.concatenate(q0)
    original=F.copy();org_owner=L.copy();org_tags=Q.copy()
    initial_shared=shared_keys(F,L)[0];steps=[];worsttravel=0.;root=np.arange(len(V));radius=np.zeros(len(V))
    # local=(inside(V)->bool mask, larger cap): a larger travel allowed only for those vertices.
    capv=np.where(local[0](V),local[1],cap) if local else np.full(len(V),cap)
    for itr in range(10):
        a=alt(bp,F);sidx=np.flatnonzero(a<.020);T=F[sidx]
        eall=np.sort(np.stack((T,np.roll(T,1,axis=1)),axis=2),axis=2);length=np.linalg.norm(V[eall[:,:,0]]-V[eall[:,:,1]],axis=2)
        i=np.arange(len(T));e=eall[i,length.argmin(1)];d=length.min(1);E=np.unique(e[(d<=np.minimum(capv[e[:,0]],capv[e[:,1]]))&(e[:,0]!=e[:,1])],axis=0)
        if len(E)==0:break
        E=E[np.argsort(np.linalg.norm(V[E[:,1]]-V[E[:,0]],axis=1))]
        incident={int(n):[] for n in np.unique(E)}
        for col in range(3):
            chosen=np.flatnonzero(np.isin(F[:,col],np.unique(E)))
            for j in chosen:incident[int(F[j,col])].append(j)
        busy=set();remap=np.arange(len(V));count=pair=0;why={}
        def reject(n):why[n]=why.get(n,0)+1
        for v1,v2 in E:
            if v1 in busy or v2 in busy:continue
            aa=np.array(incident[v1]);bb=np.array(incident[v2]);hands1=set(L[aa]);hands2=set(L[bb])
            if not (hands1<=hands2 or hands2<=hands1):reject("incomparable junction");continue
            # Keep the more constrained endpoint. If equal, choose the
            # endpoint causing least worst final triangle distortion.
            if len(hands1)>len(hands2):v1,v2=v2,v1;aa,bb=bb,aa;hands1,hands2=hands2,hands1
            union1=np.unique(np.r_[aa,bb]);ring=np.unique(F[union1]);u=set(ring)
            if u&busy:continue
            alive=True
            for sl in hands1:
                n1=F[aa[L[aa]==sl]];n2=F[bb[L[bb]==sl]];first=set(n1.ravel())-{v1,v2};second=set(n2.ravel())-{v1,v2}
                common=n1[(n1==v2).any(1)]
                if len(common)!=2 or first&second!=set(common.ravel())-{v1,v2}:alive=False;break
            if not alive:reject("nonmanifold link");continue
            vector=np.linalg.norm(V[v2]-V[v1]);span=max(radius[v2],radius[v1]+vector)
            if span>min(capv[v1],capv[v2]):reject("total vertex travel");continue
            f=F[aa];keep=~(f==v2).any(1);f=f[keep];new=np.where(f==v1,v2,f)
            if not len(new):continue
            def normal(tr):return np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
            src=normal(V[f]);end=normal(V[new]);placed=normal(bp[new]);sz=np.linalg.norm(src,axis=1)
            # Compare in the same frame (fs2bed has positive determinant).
            endbed=end[:,[0,2,1]]*np.array([1,-sg,sg])
            if ((src*end).sum(1)<=0).any() or ((endbed*placed).sum(1)<=0).any():reject("flip");continue
            if np.any(np.linalg.norm(end,axis=1)<.01*sz):reject("near collapse");continue
            remap[v1]=v2;radius[v2]=span;busy.update(u);count+=1;pair+=int(len(hands1)>1)
        if not count:steps.append(dict(round=itr,candidates=len(E),contracted=0,rejected=why));break
        root=remap[root];F=remap[F];keep=np.all(F!=np.roll(F,1,axis=1),axis=1);F=F[keep];Q=Q[keep];L=L[keep]
        worsttravel=max(worsttravel,radius.max());steps.append(dict(round=itr,candidates=len(E),contracted=count,shared=pair,rejected=why))
    # Reuse a single connectivity record for every already-imprinted
    # shared triangular face. This is not a per-slot Delaunay call.
    ncommon,first,gid,num=shared_keys(F,L)
    pairix=np.flatnonzero(num[gid]==2);canon=F[first[gid[pairix]]];fac=F[pairix]
    same=np.any((fac[:,None,:]==np.stack([np.roll(canon,i,axis=1) for i in range(3)],axis=1)).all(2),axis=1)
    # Cyclic rotations don't change winding or contact. Disagreeing
    # normals use the very same triangle in reverse.
    F[pairix]=np.where(same[:,None],canon,canon[:,::-1])
    out={};indexed={}
    for j in range(len(f0)):
        f=F[L==j];i,ids=np.unique(f,return_inverse=True);out[j+1]=(V[i],ids.reshape(-1,3),Q[L==j])
        # Exact positional coincidence across *disjoint* vertex links
        # isn't a topological join. Build the alternative index chart
        # directly from the original owner and the SAME shared edge map.
        gl=inv[ends[j]:ends[j+1]];ff=f0[j];e=np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]])
        a,b=e.T;to=root[gl];use=(to[a]==to[b])&(gl[a]!=gl[b]);aa,bb=a[use],b[use]
        from scipy.sparse.csgraph import connected_components
        from scipy.sparse import coo_matrix
        _,idx=connected_components(coo_matrix((np.ones(len(aa)),(aa,bb)),shape=(len(gl),len(gl))),directed=False)
        i,first=np.unique(idx,return_index=True);vv=V[to[first]];f=idx[ff];keep=np.all(f!=np.roll(f,1,axis=1),axis=1)
        indexed[j+1]=(vv,f[keep],q0[j][keep])
    return out,indexed,dict(initial_shared_faces=initial_shared,constructed_shared_faces=ncommon,rounds=steps,largest_travel_mm=worsttravel,
                    gate_mm=.020,most_restrictive_feature_travel_mm=cap,local_travel_mm=local[1] if local else None)
def construct(solids,origin,off,sg,G,tag,h3=False):
    items=[solids[k] for k in range(1,5)];v0,f0=zip(*[arr(m) for m in items]);q0=[source_faces(m,origin) for m in items]
    h3log=None
    if h3:
        from c3_h3_imprint import apply
        f0,q0,h3log=apply(v0,f0,q0)
    direct,indexed,log=make(v0,f0,q0,off,sg);formed={};counts={}
    for sl,(v,f,on) in direct.items():
        # If the global geometric graph has two coincident topological
        # vertices of one owner, unglue them at the ORIGINAL non-connected
        # links; Manifold.merge is NOT permitted to fill a missing face.
        mesh=md.Mesh64(np.ascontiguousarray(v,float),np.ascontiguousarray(f,"u8"))
        m=md.Manifold(mesh)
        if m.status()!=md.Error.NoError:
            v,f,on=indexed[sl]
            m=md.Manifold(md.Mesh64(np.ascontiguousarray(v,float),np.ascontiguousarray(f,"u8")))
        if m.status()!=md.Error.NoError:
            from scipy.sparse.csgraph import connected_components
            from scipy.sparse import coo_matrix
            # Resolve only nonmanifold VERTEX links by connectivity of the
            # oriented edge fans. Four-incidence edges remain a HOLD.
            e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
            _,idx,labels,n=np.unique(e,axis=0,return_index=True,return_inverse=True,return_counts=True)
            tri=np.tile(np.arange(len(f)),3);order=np.argsort(labels);edges=e[idx];bad=np.unique(edges[n!=2])
            import igl
            ids=np.flatnonzero(~igl.is_vertex_manifold(f.astype("i8")));vs=[*v];f=f.copy()
            for i in ids:
                ii=np.flatnonzero((f==i).any(1));u=f[ii];ac={}
                for j,t in enumerate(u):
                    for x in t[t!=i]:ac.setdefault(int(x),[]).append(j)
                pairs=[a for a in ac.values() if len(a)==2]
                if not pairs:continue
                p=np.array(pairs);ncomp,groups=connected_components(coo_matrix((np.ones(len(p)),p.T),shape=(len(ii),len(ii))),directed=False)
                for g in range(1,ncomp):
                    idx=ii[groups==g];w=f[idx];w[w==i]=len(vs);f[idx]=w;vs.append(v[i])
            v=np.asarray(vs);mesh=md.Mesh64(np.ascontiguousarray(v),np.ascontiguousarray(f,"u8"));m=md.Manifold(mesh)
        if m.status()!=md.Error.NoError:
            raise ValueError(("common graph fails before export",tag,sl,m.status()))
        direct[sl]=(v,f,on);formed[sl]=m;bed=fs2bed(v,off,sg).astype("f4").astype(float)
        native=alt(v,f);packed=alt(bed,f);a=topo(bed,f);bv,bf=weld(bed,f);w=topo(bv,bf)
        counts[sl]=dict(before=len(f0[sl-1]),after=len(f),min_altitude_native_mm=native.min(),min_altitude_f32_mm=packed.min(),
                        below_limit=int((packed<.020).sum()),f32={k:a[k] for k in ("open","zero","four","crossings","bowties")},
                        welded={k:w[k] for k in ("open","zero","four","crossings","bowties")},volume_delta=m.volume()-items[sl-1].volume())
    write(G/f"H6-{tag}.json",dict(construction=log,preflight=counts,h3_pre_cut_sheets=h3log))
    print("H6 shared preflight",tag,log["constructed_shared_faces"],counts,flush=True)
    return formed,direct,counts
