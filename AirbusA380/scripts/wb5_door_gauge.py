"""Independent measurements on full stock. Enclosures are NEVER CAD cutters."""
import sys
sys.dont_write_bytecode=True
from wb5_door import *
from enclose import slabs
import trimesh


@lru_cache(None)
def axle_slabs(h,n):
    j, axs=KAX["B"]; ax=axs[n]; solid=parts("B",h)[n]
    rows=[]
    for v in slabs(solid,.045):
        l,r=v[:,1].min()-.000010,v[:,1].max()+.000010
        rr=math.ceil(1000*(np.linalg.norm((v-ax)[:,[0,2]],axis=1).max()+.000010))/1000
        if rows and rr==rows[-1][2] and l<=rows[-1][1]:rows[-1][1]=max(rows[-1][1],r)
        else:rows.append([l,r,rr])
    return rows


@lru_cache(maxsize=5)
def spinning(h, n="rotor0", crank=1., lo=PITCH[0], hi=PITCH[1]):
    """Conservative all-phase tyre solid over every intervening J2 angle.
    Bound the maximum radius of all clipped vertices on each *solid* Y slab,
    not just of original vertices near its ends. Disk contains the circle;
    centre-path sagitta included. Only then apply the exact crank translation.
    """
    j, axs=KAX["B"]; ax=axs[n];rows=axle_slabs(h,n);pieces=[]
    pitch=np.linspace(lo,hi,max(2,math.ceil((hi-lo)/2.35)+1)); N=128
    slope=abs(np.deg2rad(pitch[1]-pitch[0]))
    sag=np.linalg.norm((ax-j)[[0,2]])*(1-math.cos(slope/2))+.000012
    ang=[xyz(ax,rot(j,-Y,a))[[0,2]]*[1.,-1.] for a in pitch]
    P=I.copy();P[:3,:3]=np.column_stack([X,-Z,Y])
    C=course("B",h,crank,n); assert np.allclose(C[:3,:3],np.eye(3))
    for l,r,rr in rows:
        disk=md.CrossSection.circle((rr+sag)/math.cos(np.pi/N),N)
        loops=[disk.translate(p) for p in ang]
        shape=md.CrossSection.batch_boolean([md.CrossSection.batch_hull([a,b]) for a,b in zip(loops,loops[1:])],md.OpType.Add)
        T=P.copy();T[1,3]=l
        pieces.append(tf(shape.extrude(r-l),C@T))
    return union(pieces), dict(pitch_deg=pitch,full_spin_deg=[0.,360.],slabs_Y_radius_mm=rows,
                               circle_segments=N,pitch_sagitta_guard_mm=sag,axle=ax,J2=j,crank=C)


def triangles(m):
    s=m.to_mesh64()
    return np.asarray(s.vert_properties)[np.asarray(s.tri_verts),:3]


def faces(m, upward):
    tr=triangles(m)
    n=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]); siz=np.linalg.norm(n,axis=1)
    # Panels are single-valued graphs. Exclude vertical saw/rim walls, not
    # native sloping triangles. Tiny-area triangles on the rim are included
    # whenever they are nondegenerate graphs.
    ok=n[:,2]*(1. if upward else -1.) > .05*siz
    return tr[ok]


def nearest(a,b,cap=1.):
    """Exact triangle set nearest pair for separated polygonal surfaces.
    Check both vertex/face directions and every edge/edge interior stationary
    point. Parallel segments have endpoint/face representatives. AABB pruning
    removes only pairs strictly farther than the cap. No vertex-only metric.
    """
    al,ah=a.min(1),a.max(1);bl,bh=b.min(1),b.max(1)
    sep=np.maximum(0.,np.maximum(al[:,None]-bh[None],bl[None]-ah[:,None]))
    ia,ib=np.where((sep*sep).sum(2)<=cap**2)
    if not len(ia):raise ValueError("nearest call is capped; not a contact witness")
    A,B=a[ia],b[ib];best=[cap+1.,None,None,None,None]
    def update(p,q,ix=None):
        g=np.linalg.norm(p-q,axis=1);k=np.argmin(g)
        if g[k]<best[0]:
            i=k if ix is None else ix[k]
            best[:]=[g[k],p[k],q[k],int(ia[i]),int(ib[i])]
    for v in range(3):
        update(A[:,v],trimesh.triangles.closest_point(B,A[:,v]))
        update(trimesh.triangles.closest_point(A,B[:,v]), B[:,v])
    for i in range(3):
        p=A[:,i];u=A[:,(i+1)%3]-p
        for j in range(3):
            q=B[:,j];v=B[:,(j+1)%3]-q
            n=np.cross(u,v);n2=(n*n).sum(1)
            valid=n2>1.e-28
            s=np.einsum("ij,ij->i",np.cross(q-p,v),n)/np.where(valid,n2,1.)
            t=np.einsum("ij,ij->i",np.cross(q-p,u),n)/np.where(valid,n2,1.)
            ix=np.flatnonzero(valid&(s>=0)&(s<=1)&(t>=0)&(t<=1))
            if ix.size:update(p[ix]+s[ix,None]*u[ix],q[ix]+t[ix,None]*v[ix],ix)
    assert best[0]<=cap
    return dict(raw_mm=best[0],local_point_a=best[1],local_point_b=best[2],triangle_a=best[3],
                triangle_b=best[4],candidate_pairs=len(ia))
