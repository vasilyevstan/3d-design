"""Retract only the offending internal part of the signed stock cut.

Work in die-cell space BEFORE constructing any owners. Each disconnected
piece of retained stock must have a face-connected route to the exterior
of the die, separately on each side of the assembly seam. No out-of-sweep
cube is ever removed from the model. Old die remains a negative control.
"""
import sys,heapq
from pathlib import Path
import numpy as np
from scipy import ndimage
import manifold3d as md
import shapely as sh
from c2_geometry import ref,read,write,array_mesh,save_mesh
from c3_detail import arr,box,union

def relieve_points(die,signed):
    """Open point-only connections inside the signed cut, never into the skin."""
    from scipy.spatial import cKDTree
    v,_=arr(die)
    pairs=cKDTree(v).query_pairs(1.e-8,output_type="ndarray")
    if not len(pairs):return die,0
    centres=np.unique(v[pairs[:,0]],axis=0)
    clearance=union([box(p-.10,p+.10) for p in centres])
    revised=die+(signed^clearance)
    if abs((revised-signed).volume())>1e-7 or abs((die-revised).volume())>1e-7:
        raise ValueError("gear relief changed the permitted cut envelope")
    return revised,len(centres)

def connect(a):
    a=a.copy();log=[];s6=ndimage.generate_binary_structure(3,1)
    for it in range(150):
        labels,n=ndimage.label(~a,structure=s6);main=labels[0,0,0]
        if n==1:return a,log
        sizes=np.bincount(labels.ravel());other=np.flatnonzero((sizes>0)&(np.arange(n+1)!=main)&(np.arange(n+1)>0))
        idx=other[sizes[other].argmax()];c=labels==idx;dist,inds=ndimage.distance_transform_edt(labels!=main,return_indices=True)
        p=np.argwhere(c);b=p[dist[c].argmin()];e=inds[:,*b]
        # A digital line, swept by a three-cell cube, only *restores*
        # retained stock. Actual three-cell (.75 mm) corridor, including
        # at a diagonal step. Never enlarge the authorized removal.
        nseg=int(np.abs(e-b).sum())*4+1
        line=np.unique(np.rint(np.linspace(b,e,nseg)).astype(int),axis=0);route=np.zeros_like(a);route[tuple(line.T)]=1
        extra=ndimage.binary_dilation(route,structure=np.ones((3,3,3),bool))&a
        if not extra.any():raise ValueError("no bridge to adjoining stock")
        a[extra]=False;log.append(dict(pocket_cells=int(c.sum()),restored_cells=int(extra.sum()),first=b,last=e))
    raise ValueError("stock connectivity did not converge")

def run(o,dest):
    dest.mkdir(exist_ok=False);prior=o/"H2-die-inscribed3/receipt.json";R=read(prior)
    m=array_mesh(ref(*R["constructed"])[0]);h=R["pitch"];lo,hi=np.reshape(m.bounding_box(),(2,3))
    lo=lo-2*h;hi=hi+2*h;shape=np.rint((hi-lo)/h).astype(int);X,Y,Z=[l+(np.arange(n)+.5)*h for l,n in zip(lo,shape)]
    x,y=np.meshgrid(X,Y,indexing="ij");K=np.zeros(shape,bool)
    for i,z in enumerate(Z):
        polys=m.slice(z).to_polygons()
        for loop in polys:K[:,:,i]^=sh.contains_xy(sh.Polygon(loop),x,y)
    if K.sum()!=R["inside_cells"]:raise ValueError(("misreconstructed die",K.sum(),R["inside_cells"]))
    orig=K.copy();logs=[]
    for it in range(15):
        before=K.sum()
        for hand,cols in (("L",Y<0),("R",Y>0)):
            kk,log=connect(K[:,cols,:]);K[:,cols,:]=kk;logs.extend([dict(hand=hand,**v) for v in log])
        # Inscribed regularization avoids diagonal-only die edges during
        # placement. Removing a die cell can reveal another stock island.
        drop=np.zeros_like(K)
        for ax in range(3):
            j,k=(ax+1)%3,(ax+2)%3;B=np.roll(K,-1,axis=j);C=np.roll(K,-1,axis=k);D=np.roll(B,-1,axis=k)
            drop|=K&D&~B&~C;drop|=np.roll((~K)&(~D)&B&C,1,axis=j)
        K[drop]=False
        if K.sum()==before:break
    counts=[ndimage.label(~K[:,cols,:])[1] for cols in (Y<0,Y>0)]
    bad=[ndimage.label(~orig[:,cols,:])[1] for cols in (Y<0,Y>0)]
    if counts!=[1,1] or min(bad)<=1 or np.any(K&~orig):raise ValueError(("stock connectivity",counts,bad))
    # Emit union of disjoint Z slices. Extrusion uses a shared grid
    # boundary; adjoining levels are composed once into the signed die.
    solids=[]
    for i,z in enumerate(Z):
        if not K[:,:,i].any():continue
        rect=[]
        for j,y in enumerate(Y):
            u=np.flatnonzero(K[:,j,i])
            for I in np.split(u,np.flatnonzero(np.diff(u)!=1)+1):
                if len(I):rect.append(sh.box(X[I[0]]-h/2,y-h/2,X[I[-1]]+h/2,y+h/2))
        loops=[]
        for p in sh.get_parts(sh.union_all(rect)):
            p=sh.orient_polygons(p);loops.extend([np.asarray(p.exterior.coords)[:-1],*[np.asarray(q.coords)[:-1] for q in p.interiors]])
        solids.append(md.CrossSection(loops,md.FillRule.NonZero).extrude(h).translate((0,0,z-h/2)))
    die=union(solids);vol=die.volume();extra=(die-m).volume()
    if abs(vol-K.sum()*h**3)>1e-6 or abs(extra)>1e-7:raise ValueError(("not a subset",vol,extra))
    rec=save_mesh(dest/"die.npz",die);write(dest/"receipt.json",dict(source=R["source"],constructed=rec,parent=ref(prior),
        constructed_mm3=vol,original_mm3=R["original_mm3"],pitch=h,inside_cells=int(K.sum()),outside_parent_mm3=extra,stock_components=counts,
        rejected_controls=bad,returned_stock_mm3=(orig.sum()-K.sum())*h**3,routes=logs,guaranteed_wall_mm=R["guaranteed_wall_mm"],
        scope="signed internal subset only; no continuous gear clearance claim"))
    print("H5 NEGATIVE CONTROL OK trapped stock",bad,"->",counts,"closed stock-connected die",vol,"outside parent mm3",extra,flush=True)
if __name__=="__main__":
    o=Path(sys.argv[1]).resolve();run(o,o/sys.argv[2])
