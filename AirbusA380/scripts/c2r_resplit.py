"""Local connectivity repair of the signed G16 mesh, not a new loft.
Run c2r_slivers.py first. Vertex positions, the uncut OML, outline and
protected masks are not adjustable. Packed preflight uses *measured* R2
placed coordinates of the same vertices; it is not the final archive test.
"""
from collections import Counter
from pathlib import Path
import numpy as np
import shapely as sh
from c2r_crown import digest,encode,read,ref,stored,write


def area(v,f):
    a,b,c=np.moveaxis(v[f].astype(float),1,0)
    return np.cross(b-a,c-a)


def boundary(f):
    edges=Counter((int(i),int(j)) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
    return edges-Counter({(b,a):v for (a,b),v in edges.items()})


def flip(f,i,j):
    """Replace one internal diagonal; preserve the directed boundary."""
    i,j=int(i),int(j);pair=f[[i,j]].copy()
    common=set(pair[0])&set(pair[1])
    if len(common)!=2:raise ValueError(("not a shared diagonal",pair))
    a,b,c=next(np.roll(pair[0],-k) for k in range(3) if set(np.roll(pair[0],-k)[:2])==common)
    d=next(x for x in pair[1] if x not in common)
    new=np.array([[b,c,d],[c,a,d]],"i4")
    if boundary(new)!=boundary(pair):raise ValueError("oriented boundary changed in flip")
    f[[i,j]]=new
    return new


def seam(v,p,f,ix,n0):
    old=f[ix].copy();bd=boundary(old);cycle=dict(bd.keys())
    if max(bd.values())!=1 or len(cycle)!=len(bd):raise ValueError("branched exposed seam")
    order=[min(cycle)]
    while cycle[order[-1]]!=order[0]:
        i=cycle[order[-1]]
        if i in order:raise ValueError("repeated seam point")
        order.append(i)
    if len(order)!=len(bd) or np.any(v[old,2]!=0) or np.any(p[old,2]!=0):raise ValueError("not a single planar seam")
    inside=np.setdiff1d(old,order)
    if len(inside) and min(inside)<n0:raise ValueError("would erase a signed source vertex")
    xy=v[order,:2].astype(float);poly=sh.Polygon(xy)
    if not poly.is_valid:raise ValueError("seam outline self intersects")
    table={tuple(q):i for q,i in zip(xy,order)}
    tri=np.array([[table[tuple(q)] for q in t.exterior.coords[:-1]] for t in sh.constrained_delaunay_triangles(poly).geoms],"i4")
    if boundary(tri)!=bd:tri=tri[:,::-1]
    if boundary(tri)!=bd:raise ValueError("CDT dropped a seam edge")
    # The *same* edges once placed in float32: all children must be
    # strictly oriented and must cover exactly the boundary polygon.
    metrics=[]
    for vs in (v,p):
        P=sh.Polygon(vs[order,:2].astype(float));A=area(vs,tri)[:,2];sign=1 if P.exterior.is_ccw else -1
        if not P.is_valid or (sign*A<=0).any():raise ValueError("reversed centre-seam triangle")
        d=sh.union_all([sh.Polygon(q) for q in vs[tri,:2].astype(float)]).symmetric_difference(P).area
        if d or abs(.5*abs(A).sum()-P.area)>1e-12:raise ValueError(("wrong seam coverage",d))
        metrics.append(dict(area_mm2=P.area,symmetric_difference_mm2=d,minimum_twice_area=float(min(sign*A))))
    f[ix]=-1;f[ix[:len(tri)]]=tri
    return dict(boundary_vertices=order,source_range=[99902,99909],before=len(old),after=len(tri),
                generated_centroids_omitted=inside,native_and_placed=metrics)


def unsplit(v,p,f,edge,n0):
    """Undo one doubly sampled narrow cut on its *entire* incident star.
    Only redundant added points that the real 3MF welds may be omitted.
    Link condition, unchanged outer edge loop and no flipped neighbours.
    """
    a,b=map(int,edge);ix=np.flatnonzero(np.any(np.isin(f,[a,b]),axis=1));old=f[ix].copy()
    e=np.isin(old,[a,b]).sum(1)==2;dist=np.linalg.norm((v[a]-v[b]).astype(float))
    placed=np.linalg.norm((p[a]-p[b]).astype(float))
    if min(a,b)<n0 or sum(e)!=2 or not (placed<=1e-5<dist):raise ValueError(("not a generated packed collapse",a,b,dist,placed))
    link=lambda k:set(old[np.any(old==k,axis=1)].ravel())-{a,b}
    if link(a)&link(b)!=set(old[e].ravel())-{a,b}:raise ValueError("non-manifold edge contraction")
    choices=[]
    for keep,k in ((a,b),(b,a)):
        new=old.copy();new[new==k]=keep;new=new[~e]
        if boundary(old)!=boundary(new):continue
        scores=[]
        for vs in (v,p):
            A=area(vs,old[~e]);B=area(vs,new);den=np.linalg.norm(A,axis=1)*np.linalg.norm(B,axis=1)
            if np.min(den)<=0:break
            scores.append(float(np.min(np.einsum("ij,ij->i",A,B)/den)))
        if len(scores)==2 and min(scores)>0:choices.append((min(scores),keep,k,new))
    if not choices:raise ValueError(("no unflipped cut removal",edge))
    score,keep,k,new=max(choices,key=lambda a:a[0]);f[ix[~e]]=new;f[ix[e]]=-1
    return dict(kept=keep,omitted=k,native_mm=dist,placed_mm=placed,incident_faces=ix,removed=ix[e],
                min_normal_dot=score)


def repair(r,s,g):
    if s.parent!=r.parent or s==r or g.parent!=s:raise ValueError("fresh sibling only")
    lock=read(s/"baseline.json");sealed=read(ref(r/"verified.json",lock["original"][1])[0])
    for k in ("blend","archive","ledger"):ref(*lock[k])
    crown=read(ref(r/"G16/crown.json",sealed["receipts"]["G16/crown.json"])[0])
    ref(*crown["source_G"]);src=np.load(s/"signed-native-bed.npz")
    packed=np.load(r/"packed-crown/candidate-bed.npz")
    loc=read(s/"locate/located.json")
    g.mkdir(exist_ok=False);Q=g/"owners";Q.mkdir();rows={};mesh={};candidate={};placed={};pairfaces={}
    for name,row in crown["owners"].items():
        tag=Path(name).stem;group,sl=tag.rsplit("-",1);n=group+" | AMS "+sl
        orig=np.load(ref(*row["mesh"])[0]);v=orig["v"];f0=orig["f"];f=f0.copy()
        w=packed[n+"|v"];h=packed[n+"|f"];p=v.copy();p[f.ravel()]=w[h.ravel()]
        if not np.array_equal(p[f],w[h]):raise ValueError("placed coordinates not unique on source IDs")
        par=np.load(s/"locate"/(tag+".npz"))["parent"];n0=len(src[n+"|v"]);changes={}
        if tag=="Fuselage-L-1":
            # One old, already intersected source face (1136) gained a
            # second intersected child solely because of its fan diagonal.
            ids=np.array(loc[tag]["faults"]["native-graft"]["pairs"])
            k=np.unique(ids[np.isin(par[ids],[1136])])
            if len(k)!=2:raise ValueError("left parent changed")
            changes["internal_diagonal"]=dict(source=1136,ids=k,faces=flip(f,*k))
        if tag.startswith("Fuselage-R"):
            # Same folded colour-interface quadrilateral in both bodies.
            js=[60404,60456] if sl=="1" else [5238,5267]
            ix=np.array([np.flatnonzero(par==j).item() for j in js])
            after=flip(f,*ix);pairfaces[sl]=v[after];N=area(v,f0[ix[:1]])[0]
            align=area(v,after)@N
            if min(align)<=0:raise ValueError("inverted inlay split")
            changes["matched_interface"]=dict(sources=js,ids=ix,faces=after,minimum_signed_dot=float(min(align)))
        if tag=="Fuselage-R-1":
            changes["seam"]=seam(v,p,f,np.flatnonzero((par>=99902)&(par<=99909)),n0)
            zeros=np.array(loc[tag]["faults"]["packed-graft"]["zero_faces"])
            edges=[]
            for j in np.unique(par[zeros]):
                u=zeros[par[zeros]==j]
                if len(u)!=2:raise ValueError(("wrong packed zero pair",j,u))
                e=sorted(set(f0[u[0]])&set(f0[u[1]]))
                if len(e)!=2:raise ValueError("not an incident cut")
                edges.append(unsplit(v,p,f,e,n0))
            changes["omit_only_welded_generated_cuts"]=edges
        touched=np.flatnonzero((f!=f0).any(1));used=f[:,0]>=0;final=f[used];newly_unused=np.setdiff1d(np.unique(f0),np.unique(final))
        if len(newly_unused) and min(newly_unused)<n0:raise ValueError("lost an original vertex")
        keep=np.ones(len(v),bool);keep[newly_unused]=False
        remap=np.cumsum(keep,dtype="i4")-1;new=remap[final];nv=v[keep];npk=p[keep]
        if not np.array_equal(nv[remap[f0[~np.isin(np.arange(len(f0)),touched)]]],v[f0[~np.isin(np.arange(len(f0)),touched)]]):
            raise ValueError("untouched faces not bit-identical")
        art=stored(g/(tag+".npz"),nv,new);solid=encode(Q/name,nv,new)
        if not len(touched) and solid[1]!=row["stl"][1]:raise ValueError("unchanged owner STL drifted")
        mesh[name]=dict(mesh=art,stl=solid);candidate[n+"|v"]=nv;candidate[n+"|f"]=new;placed[n+"|v"]=npk;placed[n+"|f"]=new
        rows[name]=dict(source=row["mesh"],old_faces=len(f0),new_faces=len(new),touched_old_ids=touched,
             unchanged_oriented_triangles=len(f0)-len(touched),omitted_generated_IDs=newly_unused,
             source_vertices_retained=n0,maximum_retained_displacement_mm=0.,changes=changes)
        print("RESPLIT",tag,len(touched),"old faces touched;",len(f0),"->",len(new),
              "; all surviving coordinates bit-identical; omitted generated IDs",newly_unused.tolist(),flush=True)
    def oriented(t):
        return sorted(min(np.roll(x,i,axis=0).tobytes() for i in range(3)) for x in t)
    if oriented(pairfaces["1"])!=oriented(pairfaces["2"][:,::-1]):raise ValueError("white/graphite split not exactly opposed")
    for filename,val in (("native-bed.npz",candidate),("preflight-placed-bed.npz",placed)):
        with (g/filename).open("xb") as h:np.savez_compressed(h,**val)
    write(g/"surgery.json",dict(verified=ref(r/"verified.json"),localization=ref(s/"locate/located.json"),
         rows=rows,opposed_interface_triangles=2,scope="Only referenced local diagonals/cuts; no new coordinate, outline, mask or owner."))
    write(g/"crown.json",dict(crown,owners=mesh,resplit=ref(g/"surgery.json"),
            status="R&D only — local topology trial; not a release"))
