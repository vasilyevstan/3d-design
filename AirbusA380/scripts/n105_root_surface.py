"""Rebuild the inner lip roof and its three planar returns on the actual host.

The exterior radome and lip facets need not have the same station tessellation.
Leave both intact. On the inner side put back a finite section of the original
body; regenerate the FRONT and SIDE cavity walls from the remaining oriented
boundary. There is no vertex-weld-only fix and no second overlapping skin.
"""
from collections import Counter

import numpy as np
import shapely
from shapely.geometry import LineString

from n66_registered_drawer import geom, glass, volume
from n104_lip_root import meshdata


def unpaired(f):
    e=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    k=np.sort(e,axis=1);_,idx,c=np.unique(k,axis=0,return_index=True,return_counts=True)
    if np.any(c>2):raise ValueError(("overlaid local facets",dict(zip(*np.unique(c[c>2],return_counts=True)))))
    return e[idx[c==1],::-1]


def cap(v,ef,lines,ax):
    ids=np.unique(lines);axes=((1,2),(2,0))[ax];xy=v[:,axes]
    points=xy[lines];index={tuple(xy[i]):i for i in ids}
    if len(index)!=len(ids):raise ValueError(("different vertices project to same plane point",ax))
    # Collinear boundary vertices are constraints, not disposable STL noise.
    # Never infer material on the wrong side of an internal hole.
    segs=shapely.get_parts(shapely.node(shapely.multilinestrings(points)))
    polys=shapely.get_parts(shapely.polygonize(segs))
    ns=np.unique(shapely.get_coordinates(segs),axis=0);new=[];splits={}
    for q in ns:
        if tuple(q) not in index:
            w=v[lines[0,0]].copy();w[list(axes)]=q
            index[tuple(q)]=len(v)+len(new);new.append(w)
    if new:v=np.vstack([v,new])
    for (ia,ib),(a,b) in zip(lines,points):
        vs=b-a;vv=ns-a;ll=np.linalg.norm(vs);cs=vv@vs/(ll*ll)
        ds=abs(vv[:,0]*vs[1]-vv[:,1]*vs[0])/ll
        # Numerical predicate only for noded intersection points; their
        # coordinates are not snapped, and endpoints remain exact.
        use=np.flatnonzero((cs>1e-12)&(cs<1-1e-12)&(ds<8e-13))
        if len(use):
            ii=use[np.argsort(cs[use])]
            extra=[index[tuple(ns[i])] for i in ii]
            splits[ia,ib]=extra;splits[ib,ia]=extra[::-1]
    if splits:
        made=[]
        for tri in ef:
            e=[(tri[i],tri[(i+1)%3]) for i in range(3)]
            changed=[i for i,k in enumerate(e) if k in splits]
            if not changed:made.append(tri);continue
            if len(changed)==1:
                i=changed[0];a,b=e[i];q=tri[(i+2)%3];chain=[a,*splits[a,b],b]
                made.extend([a0,b0,q] for a0,b0 in zip(chain,chain[1:]))
            else:
                c=len(v);v=np.vstack([v,v[tri].mean(0)])
                for a,b in e:
                    chain=[a,*splits.get((a,b),[]),b]
                    made.extend([a0,b0,c] for a0,b0 in zip(chain,chain[1:]))
        ef=np.array(made)
    tris=[]
    for poly in polys:
        x,y=poly.representative_point().coords[0];a,b=points[:,0],points[:,1]
        z=(b[:,0]-a[:,0])*(y-a[:,1])-(x-a[:,0])*(b[:,1]-a[:,1])
        winding=int(np.sum((a[:,1]<=y)&(b[:,1]>y)&(z>0))-np.sum((a[:,1]>y)&(b[:,1]<=y)&(z<0)))
        if not winding:continue
        if abs(winding)!=1:raise ValueError(("doubled cap",ax,winding))
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)):
            q=list(t.exterior.coords)[:3];j=[index[p] for p in q]
            if t.exterior.is_ccw!=(winding>0):j=j[::-1]
            tris.append(j)
    if not tris:raise ValueError(("unfilled planar return",ax,len(lines)))
    return v,np.vstack([ef,np.array(tris)]),len(tris)


def end_section(v,f,roof,stop):
    """Split only the actual top facets at the end of the inward root ramp.
    Preserve adjoining surfaces by splitting their common edge, not by
    changing their plane or introducing a cap into the closed airframe.
    """
    cuts={};new=[]
    for tri in f[roof]:
        for i,j in zip(tri,np.roll(tri,-1)):
            k=tuple(sorted((i,j)));a,b=v[k[0]],v[k[1]]
            if k not in cuts and (a[0]-stop)*(b[0]-stop)<0:
                w=a+(b-a)*((stop-a[0])/(b[0]-a[0]));w[0]=stop
                cuts[k]=len(v)+len(new);new.append(w)
    if not new:raise ValueError("the clearance plane misses the inner roof")
    v=np.vstack([v,new]);out=[]
    for tri in f:
        e=[cuts.get(tuple(sorted((tri[j],tri[(j+1)%3])))) for j in range(3)]
        if e.count(None)==3:out.append(tri);continue
        if e.count(None)==2:
            i=next(i for i,j in enumerate(e) if j is not None);a,b,c=np.roll(tri,-i);q=e[i]
            out.extend(([a,q,c],[q,b,c]));continue
        i=e.index(None);a,b,c=np.roll(tri,-i);q=e[(i+1)%3];w=e[(i+2)%3]
        out.extend(([c,w,q],[a,b,q],[a,q,w]))
    return v,np.array(out)


def formed(H,lip,N):
    v,f=meshdata(H);f=f.astype(int);lv,_=meshdata(lip)
    l=lv[lv[:,0]==lv[:,0].min()];l=l[np.argsort(l[:,1])]
    root=(abs(v[:,0]-1.89)<1e-6)&(abs(v[:,1])<2.751)&(abs(v[:,2]-np.interp(v[:,1],l[:,1],l[:,2]))<.016)
    v=v.copy();x,c=np.unique(v[root,0],return_counts=True);x=x[c.argmax()]
    # Normalize only the coordinate of the one identified CAD plane, a
    # sub-ULP rigid-chart residual. This is not a proximity vertex merge.
    dx=abs(v[:,0]-x);front=dx<1e-11
    v[front,0]=x
    walls=(0.,-2.75,2.75)
    for y in walls:
        near=abs(v[:,1]-y)<1.e-11;v[near,1]=y
    p=v[f];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    v,f=end_section(v,f,root[f].any(1)&(p[:,:,0].min(1)>=x)&(p[:,:,0].max(1)>x)&(n[:,2]>0),2.17)
    root=np.pad(root,(0,len(v)-len(root)));front=v[:,0]==x
    p=v[f];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    mask=root[f]
    rx=mask.any(1)&front[f].all(1)
    ry=[mask.any(1)&(p[:,:,1]==y).all(1) for y in walls]
    keep=~(rx|np.any(ry,axis=0))
    roof=keep&(p[:,:,0].min(1)>=x)&(p[:,:,0].max(1)>x)&(n[:,2]>0)&mask.any(1)
    # 0.53 of positive root at the old wedge (falls to zero at the next
    # real upper roof station); do not change any original outer triangle.
    originals=np.flatnonzero(root);mp=np.arange(len(v));uniq={}
    for i in originals:mp[i]=uniq.setdefault(tuple(v[i]),i)
    ef=mp[f[keep]];ii=np.unique(ef[mask[keep]&roof[keep,None]])
    extr=np.arange(len(v));extr[ii]=np.arange(len(v),len(v)+len(ii))
    raised=v[ii].copy();raised[:,2]+=.53
    ef=np.where(mask[keep]&roof[keep,None],extr[ef],ef);vv=np.vstack([v,raised])

    edges=unpaired(ef);X=edges[(vv[edges,0]==x).all(1)]
    # At common boundaries of the front and transverse planes, reconstruct
    # the FRONT return first. Close the oriented boundary on each exact
    # line, retaining any intermediate boundary vertex for the SIDE return.
    X=X[~np.any([(vv[X,1]==y).all(1) for y in walls],axis=0)]
    d=Counter(X[:,0]);d.subtract(X[:,1]);more=[]
    known=np.unique(edges)
    for y in walls:
        js=[i for i in known if vv[i,0]==x and vv[i,1]==y]
        js.sort(key=lambda i:vv[i,2])
        run=0
        for j,k in zip(js,js[1:]):
            run-=d[j]
            if run:
                if abs(run)!=1:raise ValueError(("duplicate cap boundary",y,run))
                more.append([j,k] if run>0 else [k,j])
        if js and run-d[js[-1]]:raise ValueError(("unclosed return",y,dict(d)))
    if more:X=np.vstack([X,more])
    vv,ef,cx=cap(vv,ef,X,0)
    counts={}
    for y in walls:
        ed=unpaired(ef);s=ed[(vv[ed,1]==y).all(1)]
        if not len(s):continue
        vv,ef,cy=cap(vv,ef,s,1);counts[str(y)]=cy
    rem=unpaired(ef)
    if len(rem):raise ValueError(("residual open lines",len(rem),vv[rem[:6]].tolist()))
    # Tuple-level exact dedup only on the newly paired root, never on a
    # coincident edge elsewhere in the incoming diagnostic assembly.
    m=glass(geom().Manifold(geom().Mesh64(vv,ef.astype("u8"))))
    if m.is_empty():raise ValueError("unclosed rebuilt solid")
    # Subtracting two nearly coincident full airframes with an initially
    # non-manifold boundary is not a robust material ledger. The exact gain
    # here is the vertical swept prism of each ACTUAL raised triangle.
    # Their XY interiors are disjoint, and the exposed outer faces stay put.
    wedge=[]
    for i in np.flatnonzero(roof):
        a=p[i];b=a.copy();b[mask[i],2]+=.53
        wedge.append(geom().Manifold.hull_points(np.vstack([a,b])))
    g=glass(geom().Manifold.batch_boolean(wedge,geom().OpType.Add))
    accounting=float(m.volume()-H.volume()-g.volume())
    return m,g,dict(x0=x,raised_ridge=len(ii),new_frontal_return_facets=cx,new_side_return_facets=counts,
            root_height_mm=.53,extrinsic_upper_station=float(p[roof,:,0].max()),stock_mm3=volume(g),
            signed_volume_residual_mm3=accounting,actual_new_outside_mm3=volume(g-N))
