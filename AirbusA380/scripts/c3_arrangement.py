"""Use the signed lip as supplied, not a resculpt. Compute its nonzero
winding boundary from its exact faces; carry the parent face of every
triangle. Also report the removed internal self-overlaps, not just a
zero crossing count on the new boundary."""
import numpy as np
import igl.copyleft.cgal as cg
from c2r_crown import Mesh,ref,write
from c2r_solidcheck import exact

def signed_lip(lip,regs,G):
    from c3_detail import arr,mm
    v,f=arr(lip);f=np.ascontiguousarray(f,"i8")
    u,b,j=cg.mesh_boolean(v,f,type_str="union")
    # All checks are on actual float64 export, not CGAL's transient exact
    # coordinates. The file given by the user is never changed.
    U=Mesh(u[b],"exact winding boundary");V=Mesh(v[f],"signed source")
    p=np.vstack([v,v[f].mean(1)]);d=U.points(p)[0]
    old=np.load(regs["uncut"][0]);ids=np.load(regs["protected_faces"][0])["held"].any(axis=1)
    H=Mesh(old["v"][old["f"][:len(ids)][ids]],"actual protected plane");dh=H.points(p)[0]
    T=v[f[j]];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
    dist=abs(np.einsum("ijk,ik->ij",u[b]-T[:,:1],n)).max()
    before=exact(v,f,np.ones(len(f),bool),False);after=exact(u,b,np.ones(len(b),bool),False)
    w=v[f].mean(1);near=dh<=.5;lost=~np.isin(np.arange(len(f)),j)
    if not near.any() or d[near].max()>.005 or dist>1e-10 or after["local_intersection_pairs"] or not before["local_intersection_pairs"]:
        raise ValueError(("unsafe lip regularization",d[near].max(),dist,before,after))
    # Detect a membrane that is near the registered lip but not supported
    # by its original face: a normal bulge changes this support distance.
    k=np.argmax(np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1))
    bulge=abs((u[b[k]].mean(0)+.025*n[k]-T[k,0])@n[k])
    if bulge<=.005:raise ValueError("inert mid-face control")
    # Prove the inverse registration over whole original triangles. Every
    # mapped subtriangle lies in its parent; aggregate oriented area. A
    # fully covered source face has no deleted subset (closed arrangement).
    area=lambda t:np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    A=area(v[f]);B=np.bincount(j,weights=area(u[b]),minlength=len(f))
    rad=np.linalg.norm(v[f]-w[:,None],axis=2).max(1);hd=H.points(w)[0]
    intersects=hd-rad<=.005;holes=(A-B)>1e-11
    info=dict(input=ref(*regs["registered_parts"]["FTS_fixed_lip"]),before=before,after=after,output_parent_plane_max_mm=dist,
        new_to_original_max_mm=V.points(u)[0].max(),all_input_to_boundary_max_mm=d.max(),worst=p[d.argmax()],
        registered_neighbourhood_points=int(near.sum()),registered_neighbourhood_max_mm=d[near].max(),
        conservative_protected_face_superset=int(intersects.sum()),protected_missing_facets=int((intersects&holes).sum()),
        protected_area_uncovered_mm2=np.maximum(0,(A-B)[intersects]).sum(),far_missing_input_faces=int(lost.sum()),
        area_lost_across_all_source_faces_mm2=np.maximum(0,A-B).sum(),bulge_control_mm=bulge)
    # A long parent face may TOUCH the protected skin at one end and be
    # split deep inside two overlapping folds at its other end. A bounding
    # sphere of its centroid cannot decide whether the omitted polygon
    # touches H. Compute the actual omitted polygons and their distances.
    import shapely as sh
    omitted=[];err=[]
    def polygons(geom):
        if geom.geom_type=="Polygon":
            if not geom.is_empty:yield geom
        elif hasattr(geom,"geoms"):
            for g0 in geom.geoms:yield from polygons(g0)
    for k in np.flatnonzero(holes):
        P=v[f[k]];ex=P[1]-P[0];ex/=np.linalg.norm(ex);ey=np.cross(P[1]-P[0],P[2]-P[0]);ey/=np.linalg.norm(ey);ey=np.cross(ey,ex)
        mat=np.array([ex,ey]);uv=(P-P[0])@mat.T
        covered=[sh.Polygon((u[B0]-P[0])@mat.T) for B0 in b[j==k]]
        rest=sh.Polygon(uv).difference(sh.union_all(covered))
        start=len(omitted)
        for poly in polygons(rest):
            if poly.area<1e-14:continue
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
                omitted.append(P[0]+np.asarray(tri.exterior.coords)[:3]@mat)
        got=area(np.array(omitted[start:])).sum() if len(omitted)>start else 0
        if abs(got-(A-B)[k])>1e-10:err.append([k,got,(A-B)[k],rest.area])
    if not omitted:raise ValueError("unscored deleted polygons")
    rem=np.array(omitted);removed=Mesh(rem,"actual omitted internal triangles");dst=removed.distance(H,5.)
    # CGAL face ancestry identifies a supporting PLANE. New coplanar
    # triangles can extend across the old face edges; A[k]-B[k] is NOT
    # a coverage certificate. Retain the discrepancy, independently prove
    # both point-set distances over complete triangles, using no lineage.
    info.update(ancestry_subtraction_area_mm2=area(rem).sum(),ancestry_mismatch=err,
        ancestry_polygon_nearest=dst,ancestry_qualification="diagnostic only: coplanar ancestry not an area partition")
    def cover(ts,target):
        bound=0.;cells=0;maximum=0.;first=None
        for depth in range(18):
            c0=ts.mean(1);r0=np.linalg.norm(ts-c0[:,None],axis=2).max(1)
            near=H.points(c0)[0]-r0<=.005
            if not near.any():break
            r0=r0[near];ts=ts[near];c0=c0[near];d0=target.points(c0)[0];hi=d0+r0
            ok=hi<=.005;cells+=len(ts);maximum=max(maximum,d0.max())
            if ok.any():bound=max(bound,hi[ok].max())
            ts=ts[~ok]
            if not len(ts):break
            if depth==17:first=ts[0].tolist();break
            p,q,r=ts.transpose(1,0,2);a=(p+q)/2;b1=(q+r)/2;c=(p+r)/2
            ts=np.concatenate([np.stack(i,1) for i in ((p,a,c),(a,q,b1),(c,b1,r),(a,b1,c))])
        return dict(all_boundary_upper_mm=bound,cells_examined=cells,sample_max=maximum,depth=depth,unresolved_triangle=first)
    info["whole_triangle_interval"]={k:cover(t,m) for k,t,m in (("original_to_arranged",v[f],U),("arranged_to_original",u[b],V))}
    if any(v["unresolved_triangle"] is not None or not v["cells_examined"] for v in info["whole_triangle_interval"].values()):
        write(G/"protected-arrangement-conflict.json",info)
        raise ValueError(("protected surface interval failed",info["whole_triangle_interval"]))
    with (G/"arranged-lip.npz").open("xb") as h:np.savez_compressed(h,v=u,f=b,parent=j)
    info["computed_boundary"]=ref(G/"arranged-lip.npz");write(G/"signed-lip.json",info)
    print("LIP ARRANGEMENT exact self-cross",before["local_intersection_pairs"],"to",after["local_intersection_pairs"],
        "protected two-way upper mm",[a["all_boundary_upper_mm"] for a in info["whole_triangle_interval"].values()],
        "NEGATIVE CONTROL OK original crossing / injected bulge",bulge,flush=True)
    return mm(u,b)
