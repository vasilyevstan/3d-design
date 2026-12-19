"""One conforming annulus that carries the protected lip faces.
The old constrained triangles and the outer C3 rings share actual boundary
edges; no nearly coincident Boolean clamping envelopes are superposed."""
import numpy as np
from c3_oml import q
def patch(raw,reg,analytic=None,carry=None):
    from c3_detail import Mesh,array_mesh,mm,arr,tree
    data=np.load(reg["uncut"][0]);active=np.load(reg["protected_faces"][0])["held"].any(axis=1)
    H0=data["v"][data["f"][:len(active)][active]];H=Mesh(H0,"protected");T=tree(raw,"source")
    A,B=.75,3.075
    v,f=arr(raw);x=np.unique(v[:,0]);left=x[x<A-.035][-1];right=x[x>B+.035][0]
    keep=(v[f,0].max(1)<=left)|(v[f,0].min(1)>=right);fo=f[keep];used,fo=np.unique(fo,return_inverse=True);fo=fo.reshape(-1,3);v=v[used]
    slab=array_mesh(reg["uncut"][0]).trim_by_plane((1,0,0),A).trim_by_plane((-1,0,0),-B).refine_to_length(.145)
    u,g=arr(slab);cap=(abs(u[g,0]-A).max(1)<2e-8)|(abs(u[g,0]-B).max(1)<2e-8);g=g[~cap]
    ids,g=np.unique(g,return_inverse=True);u=u[ids];g=g.reshape(-1,3)
    dt=H.points(u)[0];m=np.c_[u[:,0],np.zeros(len(u)),np.full(len(u),13.03)]
    b=m+20*(u-m)/np.linalg.norm(u-m,axis=1)[:,None];dist,ii=T.rays(m,b)
    if ii.min()<0:raise ValueError("missed radial guide")
    vv=m+(b-m)*dist[:,None]
    if analytic is not None:
        # Source ray on the analytic section, not another mesh's chord.
        # The latter doubled the lateral error on the six near-tangent
        # X2.45/Z16.95 witnesses. Protected coordinates still have w=0.
        t,bt,hw=analytic.params(u[:,0]);hc=analytic.hc;d=(b-m)/20;lo=np.zeros(len(d));hi=lo+12.
        for _ in range(44):
            r=(lo+hi)/2;v0=m+r[:,None]*d;h0=(v0[:,2]-bt)/(t-bt)-hc;h0/=np.where(h0>=0,1-hc,hc)
            power=2+(analytic.nu-2)*q(h0/.15);outside=(abs(v0[:,1])/hw)**power+abs(h0)**power>1
            hi=np.where(outside,r,hi);lo=np.where(outside,lo,r)
        vv=m+d*((hi+lo)/2)[:,None]
    w=u+q(dt)[:,None]*(vv-u);w[dt<1e-9]=u[dt<1e-9]
    if carry is not None:
        w=carry(u,vv,dt<1e-9);v=carry(v,v)
    v0=np.vstack([v,w]);existing=np.vstack([fo,g+len(v)]);parts=[existing]
    def boundary(F):
        e=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]));k,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
        return k[n==1]
    es=boundary(existing)
    def loop(at):
        e=es[(abs(v0[es,0]-at)<1e-7).all(1)];i,count=np.unique(e,return_counts=True)
        if not len(i) or (count!=2).any():raise ValueError(("not a single rim",at,len(i),count.min(),count.max()))
        # Follow actual topological order (rather than a triangulation of
        # the 3-D point cloud). Angles unwrap monotonically on this ring.
        o=np.mod(np.arctan2(v0[i,1],v0[i,2]-13.03),2*np.pi);order=np.argsort(o)
        j=i[order];o=o[order];edges={tuple(t) for t in np.sort(e,axis=1)}
        if not all(tuple(sorted(t)) in edges for t in zip(j,np.roll(j,-1))):raise ValueError(("non-star-shaped rim",at))
        return np.r_[o,o[0]+2*np.pi],np.r_[j,j[0]]
    for z1,z2 in ((left,A),(B,right)):
        a,I=loop(z1);b,J=loop(z2);i=j=0;tri=[]
        while i<len(I)-1 or j<len(J)-1:
            if j==len(J)-1 or (i<len(I)-1 and a[i+1]<b[j+1]):
                tri.append([I[i],I[i+1],J[j]]);i+=1
            else:
                tri.append([I[i],J[j+1],J[j]]);j+=1
        s=np.array(tri);nn=np.cross(v0[s[:,1]]-v0[s[:,0]],v0[s[:,2]]-v0[s[:,0]])
        cy=v0[s].mean(1)[:,1:]-[0,13.03]
        if np.sum(cy*nn[:,1:])<0:s=s[:,::-1]
        parts.append(s)
    shell=mm(v0,np.vstack(parts));target=tree(shell,"conforming");P=np.vstack([H0.reshape(-1,3),H0.mean(1)])
    err=target.points(P)[0];k=np.argmax(np.linalg.norm(np.cross(H0[:,1]-H0[:,0],H0[:,2]-H0[:,0]),axis=1))
    return shell,dict(N=len(H0),forward_vertices_and_centres=len(P),max_mm=err.max(),location=P[err.argmax()],
        transition_mm=1.,fixed_source_samples=int((dt<1e-9).sum()),injected_bulge_mm=target.points([H0[k].mean(0)+.025*H.n[k]])[0][0],
        rims=[left,A,B,right],boundary_before_join=len(es),boundary_after_join=len(boundary(np.vstack(parts))))
