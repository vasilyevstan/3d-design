"""Clamped Ritz thin plate of the vector residual in the (axial mm,girth mm)
chart. The operator minimizes integral (r_xx²+2r_xs²+r_ss²) dx ds.
No Laplacian averaging of vertices, ring resampling, or render-normal edits.
"""
import numpy as np
from scipy import sparse as sp, linalg as la, optimize as opt
from numpy.polynomial.legendre import legvander
from r1012a_radome import save


def operators(x,arc):
    nx=len(x);ny=96;N=nx*ny
    c=np.arange(N).reshape(nx,ny)
    l=np.roll(c,1,1);r=np.roll(c,-1,1)
    ds=np.diff(arc,axis=1);hl=np.roll(ds,1,1);hr=ds
    def op(cols,vals):
        return sp.coo_matrix((np.concatenate([v.ravel() for v in vals]),
                (np.tile(c.ravel(),len(cols)),np.concatenate([k.ravel() for k in cols]))),shape=(N,N)).tocsr()
    Dss=op([l,c,r],[2/(hl*(hl+hr)),-2/(hl*hr),2/(hr*(hl+hr))])
    Ds=op([l,c,r],[-hr/(hl*(hl+hr)),(hr-hl)/(hl*hr),hl/(hr*(hl+hr))])
    h=np.diff(x);hlx=np.r_[h[0],h];hrx=np.r_[h,h[-1]]
    def xxop(a,b,d):
        return sp.kron(sp.diags([a[1:],b,d[:-1]],[-1,0,1],shape=(nx,nx)),sp.eye(ny),format="csr")
    Dx=xxop(-hrx/(hlx*(hlx+hrx)),(hrx-hlx)/(hlx*hrx),hlx/(hrx*(hlx+hrx)))
    Dxx=xxop(2/(hlx*(hlx+hrx)),-2/(hlx*hrx),2/(hrx*(hlx+hrx)))
    area=(hlx+hrx)[:,None]*(hl+hr)/4
    area[(x<.4-1e-7)|(x>=2)]=0
    W=sp.diags(np.sqrt(area.ravel()))
    return sp.vstack([W@Dxx,np.sqrt(2)*W@Dx@Ds,W@Dss],format="csr")


def fair(p,width,out):
    v,arc,d,w,_=p.solve_metric(width)
    # Keep the actual direct-held end jets and the original keel quintic.
    # Unguarded sectors are clamped to stock at x=2; there is no invented
    # held derivative at the nearest OTHER meridian's end.
    end=np.where(p.direct,p.b,2.)
    u=np.clip((p.pos-.4)/(end-.4),0,1)
    phi=(64*(u*(1-u))**3)[:,:,None]*legvander(2*u-1,6)
    phi[:,48]=0.
    ix=np.arange(w.size).reshape(w.shape)
    k=phi.shape[2];col=p.j[:,None]*k+np.arange(k)
    P=sp.coo_matrix((phi.ravel(),(np.broadcast_to(ix[:,:,None],phi.shape).ravel(),
              np.broadcast_to(col[None,:,:],phi.shape).ravel())),shape=(w.size,96*k)).tocsr()
    P.eliminate_zeros()
    B=sp.diags(w.ravel())@P
    active=(np.asarray(abs(B).max(axis=0).toarray()).ravel()>1e-5)
    B=B[:,active]
    E=operators(p.xx,arc);A=E@B
    base=p.R*(w*p.release(False))[:,:,None]
    U=base.reshape(-1,2)
    H=(A.T@A).toarray();scale=1/np.maximum(np.sqrt(H.diagonal()),1e-11)
    H=scale[:,None]*H*scale[None,:]+1e-9*np.eye(len(scale))
    cf=la.cho_factor(H)
    z0=la.cho_solve(cf,-scale[:,None]*(A.T@(E@U)))
    BS=B@sp.diags(scale)
    # Convex trace constraint, via supporting planes to a Euclidean disc.
    # Include the adjacent half-cell so an internal chart diagonal cannot
    # jump across the upper boundary. A 0.010 budget covers reference/chord
    # error; the acceptance gate still uses ALL finished upper vertices.
    upper=(np.maximum(p.T[:,:,1],p.T[:,:,1]+base[:,:,1])>=13.3717536926-.115).ravel()
    target=.14
    z=z0.copy();planes=[];history=[]
    for it in range(45):
        residual=U+BS@z;norm=np.linalg.norm(residual,axis=1)
        mx=float(norm[upper].max());history.append(mx)
        if mx<=target+.00008:break
        # Add each meridian's worst violating sample (both vector components
        # are solved together); retain old inequalities, no moving goalposts.
        bad=np.flatnonzero(upper&(norm>target+.000015))
        for j in np.unique(bad%96):
            ids=bad[bad%96==j];i=ids[np.argmax(norm[ids])]
            direction=residual[i]/norm[i]
            vec=BS.getrow(i).toarray().ravel()
            planes.append((direction[0]*vec,direction[1]*vec,target-U[i]@direction))
        Y,Z,b=map(np.asarray,zip(*planes))
        HY=la.cho_solve(cf,Y.T);HZ=la.cho_solve(cf,Z.T)
        K=Y@HY+Z@HZ;d=Y@z0[:,0]+Z@z0[:,1]-b
        scl=1/np.maximum(np.sqrt(np.diag(K)),1e-12)
        K=scl[:,None]*K*scl[None,:];d=scl*d
        def loss(a):
            ka=K@a
            return .5*a@ka-a@d,ka-d
        res=opt.minimize(loss,np.zeros(len(d)),jac=True,method="L-BFGS-B",
              bounds=[(0,None)]*len(d),options=dict(ftol=1e-15,gtol=4e-9,maxiter=3000,maxcor=25))
        m=res.x*scl;z=z0-np.stack([HY@m,HZ@m],axis=1)
    else: raise ValueError(("upper constrained Ritz solve did not converge",history))
    co=np.zeros((96*k,2));co[active]=scale[:,None]*z
    amp=(P@co).reshape(p.R.shape)
    # Iterate the evaluation of both the quintic window and the fairing
    # extension to the FINAL physical, piecewise-linear girth metric.
    release=p.release(False)
    for it in range(80):
        arc=p.metric(v);ds=p.distances(arc)
        from r1012a_radome import q5
        w=1-q5(ds/width);cor=w[:,:,None]*amp
        nv=p.vertices(w*release,cor)
        err=np.linalg.norm(nv-v,axis=1).max();v=nv
        if err<2e-12:break
    else:raise ValueError(("fallback physical arc fixed point",err))
    np.savez_compressed(out/"ritz.npz",coef=co.reshape(96,k,2),end=end)
    save(out/"fairing.json",dict(operator="physical Hessian thin-plate (biharmonic), nonuniform dx/ds quadrature, clamped Ritz",
       basis="quintic girth weight times 64 t³(1-t)³ P0..P6; direct guard jets, x=.40 and keel exact; free spans end at x=2",
       variables=len(scale)*2,vector_support_planes=len(planes),upper_constraint_mm=target,iterations_max_upper=history,
       primary_bending_energy=float(np.square(E@U).sum()),unconstrained_bending_energy=float(np.square(E@(U+BS@z0)).sum()),
       constrained_bending_energy=float(np.square(E@(U+BS@z)).sum()),final_physical_arc_iteration_mm=err))
    return v,arc,ds,w,it+1,cor
