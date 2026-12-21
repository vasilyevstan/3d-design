"""Re-cut only P1 from C3. Geometry in aircraft coordinates in float64.
No wing, pylon, engine, external stab, gear, stand or pose is regenerated."""
import math
from pathlib import Path
import numpy as np
import manifold3d as md
import shapely as sh
from c2r_crown import Mesh,fs2bed,bed2fs,stored,encode
from c2_geometry import ref,read,write,save_mesh,array_mesh,solid
from c3_oml import Surface,q

def box(lo,hi):return md.Manifold.cube(np.asarray(hi)-lo).translate(lo)
def mm(v,f):
    a=md.Mesh64(np.ascontiguousarray(v,float),np.ascontiguousarray(f,"u8"))
    s=md.Manifold(a)
    if s.status()!=md.Error.NoError:raise ValueError(("input mesh",s.status()))
    return s
def arr(s):
    m=s.to_mesh64();return m.vert_properties[:,:3].copy(),m.tri_verts.copy()
def tree(s,n):v,f=arr(s);return Mesh(v[f],n)
def union(solids):return md.Manifold.batch_boolean(solids,md.OpType.Add)
def align(s,M):return s.transform(np.ascontiguousarray(np.array(M)[:3,:4],float))
def paired(m):return [m.trim_by_plane((0,sg,0),0) for sg in (-1,1)]
def ray(T,p0,p1):
    fr,i=T.rays(p0,p1)
    if (i<0).any():raise ValueError(("unobserved tool outline",p0[i<0][:3]))
    return p0+fr[:,None]*(p1-p0),T.n[i]
def side(T,xz,sg):
    a=np.c_[xz[:,0],np.full(len(xz),sg*40.),xz[:,1]];b=a.copy();b[:,1]*=-1
    return ray(T,a,b)
def tess(P,step):
    return np.vstack([np.linspace(a,b,max(1,int(np.ceil(np.linalg.norm(b-a)/step))),endpoint=False) for a,b in zip(P,np.roll(P,-1,axis=0))])
def prism(polys):return md.CrossSection([np.array(p) for p in polys],md.FillRule.EvenOdd).extrude(50).rotate((90,0,0)).translate((0,25,0))
def tube(loops):
    n=len(loops[0]);j=np.arange(n);f=[]
    for k in range(len(loops)):
        base=k*n;end=((k+1)%len(loops))*n
        f.extend(np.vstack((np.c_[base+j,base+(j+1)%n,end+(j+1)%n],np.c_[base+j,end+(j+1)%n,end+j])))
    v=np.vstack(loops);f=np.array(f)
    if np.einsum("ij,ij->",v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]]))<0:f=f[:,::-1]
    return mm(v,f)
def door(T,g):
    P,Q=[np.asarray(g[k]) for k in ("outer","inner")];sg=g["side"];ps=[[],[]]
    for i in range(len(P)):
        n=max(1,int(np.ceil(max(np.linalg.norm(A[i]-A[(i+1)%len(A)]) for A in [P,Q])/.12)))
        for rows,A in zip(ps,(P,Q)):rows.extend(np.linspace(A[i],A[(i+1)%len(A)],n,endpoint=False))
    stock=[]
    for J,d in ((0,.45),(0,-.20),(1,-.20),(1,.45)):
        p,n=side(T,np.array(ps[J]),sg);p[:,1]+=sg*d/abs(n[:,1]);stock.append(p)
    return tube(stock)
def clip_depth(b,shape,sg,d):
    # Single physical skin partition; the inward wall is a translated
    # copy. No coincident second cap placed over an uncut parent.
    cell=b^shape
    return cell-b.translate((0,-sg*d,0))

def fore_guard(s,f):
    """Constrain the NEW loft between two local guard surfaces. On real
    protected triangles both are the old supporting plane; they diverge
    over 1 mm and do not touch the new OML beyond it."""
    data=np.load(f["uncut"][0]);p=np.load(f["protected_faces"][0])["held"].any(axis=1)
    P=data["v"][data["f"][:len(p)][p]];H=Mesh(P,"held triangles")
    old=array_mesh(f["uncut"][0]);cage=box([.70,-20,-5],[3.1,20,35]);slab=old^cage
    # No tessellation changes to the signed parent; refine only the local
    # *temporary limits*, preserving every protected face supporting plane.
    slab=slab.refine_to_length(.16);v,ff=arr(slab);dt=H.points(v)[0];t=tree(s,"new OML")
    centre=np.c_[v[:,0],v[:,1]*0,v[:,2]*0+13.03];delta=v-centre;rho=np.linalg.norm(delta,axis=1)
    nz=rho>.05;uv=delta/np.maximum(rho[:,None],1e-14);ro=rho.copy()
    a=centre[nz];b=a+uv[nz]*22;fr,idx=t.rays(a,b);ro[nz]=fr*22
    if (idx<0).any():raise ValueError("unobserved protected transition")
    bl=q(dt);shift=np.zeros_like(v)
    # Interior points of the two flat end caps are never projected onto
    # the outer sheet. Scale their radius instead, preserving injectivity.
    edge=((v[:,0]>.70000001)&(v[:,0]<3.09999999))|(rho>2.)
    for z in np.unique(v[~edge,0]):
        mask=(v[:,0]==z)
        if not mask.any():continue
    hi=v.copy();lo=v.copy()
    target=(1-bl)*rho+bl*ro
    cap=(abs(v[:,0]-.70)<1e-8)|(abs(v[:,0]-3.10)<1e-8)
    hi[~cap]=centre[~cap]+uv[~cap]*(target[~cap]+.075*bl[~cap])[:,None]
    lo[~cap]=centre[~cap]+uv[~cap]*(target[~cap]-.075*bl[~cap])[:,None]
    # Ends are outside the whole measured 1-mm transition, so radial
    # caps may simply contain/enclose the finished cross-section there.
    hi[cap]=centre[cap]+delta[cap]*1.55;lo[cap]=centre[cap]+delta[cap]*.66
    fixed=dt<1e-9;hi[fixed]=v[fixed];lo[fixed]=v[fixed]
    upper,lower=mm(hi,ff),mm(lo,ff)
    result=(s-(cage-upper))+lower
    h=tree(result,"constrained body");pts=np.vstack([P.reshape(-1,3),P.mean(1)])
    err=h.points(pts)[0];w=pts[err.argmax()]
    # Replacing a protected mid-face sample by one .025 outboard cannot
    # pass a two-sided .005 surface gate.
    k=np.argmax(np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1))
    fault=h.points([P[k].mean(0)+.025*H.n[k]])[0][0]
    return result,dict(N=len(P),forward_vertices_and_centres=len(pts),max_mm=err.max(),location=w,
        transition_mm=1.,fixed_source_samples=int(fixed.sum()),injected_bulge_mm=fault)

def brow(s,w,trace,extra=.045,metric=False,asymmetric=False):
    """Cluster perimeter blend. The entire middle land is in the chord
    plane, not two overlapping pane collars. Seam between planes is real."""
    v,f=arr(s);old=v.copy();T=tree(s,"source");a,b,c=w["pane1_plane"];p=np.array(w["pane1_yz"])
    p[[0,-1],0]+=extra
    border=sh.Polygon(np.vstack([[0.,p[0,1]],p,[0.,p[-1,1]]]))
    ii=np.flatnonzero((v[:,0]>1)&(v[:,0]<13)&(v[:,2]>15)&(abs(v[:,1])<6))
    x,y,z=v[ii].T;dist=sh.distance(sh.points(abs(y),z),border)
    weight=1-q(dist/2.5)
    # Forward-facing region only; a ray on the rear fuselage at the same
    # YZ does not belong to the cockpit.
    dx=a*abs(y)+b*z+c-x
    if metric:
        # Distances in YZ alone let the lower windscreen collar trespass
        # onto the upper radome. Use the actual pane's millimetre metric.
        M=np.linalg.cholesky(np.eye(2)+np.outer([a,b],[a,b]));pts=np.c_[abs(y),z]
        poly=sh.Polygon(np.asarray(border.exterior.coords)@M);pt=sh.points(pts@M)
        dist=sh.distance(pt,poly);weight=1-q(dist/2.5)
        ext=np.flatnonzero((dist>1e-8)&(weight>0))
        lines=sh.shortest_line(pt[ext],poly);foot=sh.get_coordinates(sh.get_point(lines,-1))@np.linalg.inv(M)
        p0=np.c_[np.full(len(ext),-1.),foot];p1=p0.copy();p1[:,0]=16
        fr,j=T.rays(p0,p1)
        if j.min()<0:raise ValueError("forward rim lost its physical host")
        d0=a*foot[:,0]+b*foot[:,1]+c-(p0[:,0]+17*fr)
        if asymmetric:
            # The physical upper rim has room for the ruled 3 mm rather
            # than 2.5. C2 interpolation across the outer corners; do not
            # reduce the local physical pillar to fit the AC pitch.
            aft=q((z-19.60)/.5);weight=1-q(dist/(2.5+.5*aft))
            dx[ext]=d0+(weight[ext]+aft[ext]*(1-weight[ext]))*(dx[ext]-d0)
        else:dx[ext]=d0+weight[ext]*(dx[ext]-d0)
    v[ii,0]+=weight*dx
    loops=[];params=[]
    for j in (2,3):
        xz=np.array(trace[f"pane{j}_xz"])
        if j==2:xz[:,0]+=[.17,.17,.07,-.05,-.05,-.05,.07,.17]
        else:xz[:,0]+=[.04,.04,0,0,0,0,0,.04,.04]
        P,_=side(T,xz,1);M=np.c_[xz,np.ones(len(xz))];coef=np.linalg.lstsq(M,P[:,1],rcond=None)[0];params.append(coef);loops.append(xz)
    # Attach the side planes to their actual host; strongest weight in
    # the cell; other pane's interior is never flattened a second time.
    vv=v.copy();ix=np.flatnonzero((v[:,0]>5)&(v[:,0]<13)&(v[:,2]>16)&(abs(v[:,1])>1.8))
    P=v[ix];X=P[:,[0,2]];dist=np.array([sh.distance(sh.points(X),sh.Polygon(p)) for p in loops]).T
    nearest=dist.argmin(1);actual=dist.min(1);co=np.array(params)[nearest]
    want=np.einsum("ij,ij->i",np.c_[X,np.ones(len(P))],co)
    # The aft/sill outer cluster has room for 1mm; the narrow inner mullion
    # is assigned to the two planes in proportion to distances, no harsh
    # nearest-plane switch across it.
    u=dist[:,0]/np.maximum(dist.sum(1),1e-12);vals=np.c_[X,np.ones(len(P))]@np.array(params).T
    want=vals[:,0]*(1-q(u))+vals[:,1]*q(u)
    v[ix,1]+=np.sign(P[:,1])*(want-abs(P[:,1]))*(1-q(actual/1.00))
    surf=mm(v,f);return surf,dict(front_yz=p,plane=[a,b,c],side_xz=loops,side_planes=params,edge_outward=extra,
        perimeter_forward_blend=2.5,perimeter_side_blend=1.,max_deformation_mm=np.linalg.norm(v-old,axis=1).max())

def shaped_front(yz,plane,sg):
    a,b,c=plane;sec=md.CrossSection([np.array(yz)],md.FillRule.EvenOdd)
    # Start slightly in front of the plane so the physically coincident
    # cap is cut from the same dressed hull, not a second near-coplanar lid.
    return sec.extrude(.91).transform(np.array([[a,b,1,c-.16],[sg,0,0,0],[0,1,0,0.]]))
def socket(x,z,w,h,y,c):
    p=[(-w,-h),(w,-h),(w,h-c),(w-c,h),(-w,h)]
    return md.CrossSection([[(x+i,z+j) for i,j in p]]).offset(.18,md.JoinType.Round,circular_segments=48).extrude(2*(y+.18)).rotate((90,0,0)).translate((0,y+.18,0))
def standcut(f):
    st=Path(f["windows_doors"][0]).parent/"stand.json";d=read(st)
    section=[(-3.10,-1.58),(2.25,-1.58),(3.10,-.73),(3.10,1.58),(-3.10,1.58)]
    tool=md.CrossSection([section]).extrude(11).translate((95.5,0,26))
    return align(tool,np.linalg.inv(d["display_matrix"])),ref(st)

def shared_float32(meshes,grid=None,bad=None):
    """Round a shared colour boundary once, keeping thin cut faces facing out.

    With ``grid`` every coordinate is a multiple of it. A 2**-16 mm grid keeps
    Bambu's re-centring (v - bbox centre, |v| < 256) exact, so the mesh checked
    here is the mesh packed in the 3MF."""
    from scipy.sparse import csr_matrix
    vertices,faces=zip(*meshes)
    raw=np.vstack(vertices)
    # Use the same common point keys as c3_h2_partition, not a weld of the exported meshes.
    _,first,index=np.unique(np.round(raw,11),axis=0,return_index=True,return_inverse=True)
    native=raw[first]
    offsets=np.cumsum([0]+[len(v) for v in vertices])
    triangles=np.vstack([index[start:end][f] for start,end,f in zip(offsets[:-1],offsets[1:],faces)])
    def normals(points):
        n=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
        return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
    original=normals(native[triangles])
    if grid:
        if np.abs(native).max()>=256:
            raise ValueError("grid rounding needs |v| < 256 mm")
        nearest=(np.round(native/grid)*grid).astype("f4")
    else:
        nearest=native.astype("f4")
    packed=nearest.astype(float)
    def agreement(ids):
        return np.einsum("ij,ij->i",original[ids],normals(packed[triangles[ids]]))
    cosine=agreement(slice(None))
    at_risk=np.flatnonzero(cosine<math.cos(math.radians(10)))
    if len(at_risk):
        incident=csr_matrix((np.ones(triangles.size,bool),
                             (triangles.ravel(),np.repeat(np.arange(len(triangles)),3))),
                            shape=(len(native),len(triangles)))
        # For a skinny triangle, independent nearest rounding can invert its normal.
        # Try the other corners of the same float32 cell and score the entire one-ring.
        for face in at_risk[np.argsort(cosine[at_risk])]:
            if agreement([face])[0]>=math.cos(math.radians(10)):continue
            ring=np.unique(incident[triangles[face]].indices)
            best=agreement(ring).min();choice=None
            for k in triangles[face]:
                before=packed[k].copy()
                lo=nearest[k]
                if grid:
                    hi=(lo+np.where(native[k]<lo,-grid,grid)).astype("f4")
                else:
                    hi=np.nextafter(lo,np.where(native[k]<lo,-np.inf,np.inf).astype("f4"))
                hi[lo==native[k]]=lo[lo==native[k]]
                for mask in range(1,8):
                    candidate=np.where(np.array([1,2,4])&mask,hi,lo)
                    packed[k]=candidate
                    score=agreement(ring).min()
                    if score>best:best=score;choice=k,candidate
                packed[k]=before
            if choice is not None:packed[choice[0]]=choice[1]
    invalid=np.flatnonzero(agreement(slice(None))<=0)
    if len(invalid) and bad is not None:
        bad.extend(native[triangles[invalid]].reshape(-1,3))  # report instead of raising (n2_pack_repair)
    elif len(invalid):
        raise ValueError(("one-piece export inverted or collapsed faces",len(invalid),native[triangles[invalid[0]]]))
    result=packed[index].astype("f4")
    return np.split(result,offsets[1:-1]),dict(
        nearest_flips=int((cosine<=0).sum()),adjusted_points=int(np.any(packed!=nearest,axis=1).sum()),
        max_error_mm=float(np.linalg.norm(result-raw,axis=1).max()))

def n2_pack_repair(meshes,inside,rounds=4,cap=.01):
    """Float32 packing can flip a needle or make two nearly touching faces cross. Collapse the short edges of exactly
    those faces (<= cap, their own vertices only, inside the N2 nose box) and pack again; at most `rounds` times."""
    import igl.copyleft.cgal as cg
    from scipy.spatial import cKDTree
    from c3_h2_partition import make
    log=[]
    for k in range(rounds+1):
        bad=[];packed,_=shared_float32(meshes,grid=2.**-16,bad=bad);crossed=0
        for (v,ff),pv in zip(meshes,packed):
            pairs=cg.remesh_self_intersections(np.ascontiguousarray(pv,float),np.ascontiguousarray(ff,"i8"),detect_only=True,cutoff=1000)[2]
            if len(pairs):crossed+=len(pairs);bad.extend(v[ff[np.unique(pairs)]].reshape(-1,3))
        log.append(dict(flipped_or_crossing_points=len(bad),crossing_pairs=crossed))
        if not bad or k==rounds:break
        tree=cKDTree(np.array(bad))
        near=lambda V:(tree.query(V)[0]<1e-9)&inside(V)
        V,F=zip(*meshes)
        _,indexed,c=make(V,F,[np.zeros(len(t),bool) for t in F],np.zeros(3),1,cap=.000025,local=(near,cap))
        meshes=[(x[0],x[1]) for x in indexed.values()];log[-1]["largest_travel_mm"]=c["largest_travel_mm"]
    return meshes,log

def n2_micro_fold(p,ff,inside,limit=.05):
    """Faces still crossing after packing plus welded bowtie vertices, as one box. Accepted (03:45 ruling) only
    if the box is <= limit on every axis and inside the N2 nose box."""
    import igl,igl.copyleft.cgal as cg
    from c3_audit import weld
    pairs=cg.remesh_self_intersections(np.ascontiguousarray(p,float),np.ascontiguousarray(ff,"i8"),detect_only=True,cutoff=1000)[2]
    pts=[p[ff[np.unique(pairs)]].reshape(-1,3)] if len(pairs) else []
    wv,wf=weld(p,ff);bow=~np.ravel(igl.is_vertex_manifold(np.ascontiguousarray(wf,"i8")))
    if bow.any():pts.append(wv[np.flatnonzero(bow)])
    if not pts:return None
    P=np.vstack(pts).astype(float);lo,hi=P.min(0),P.max(0)
    return dict(crossing_pairs=len(pairs),bowties=int(bow.sum()),box_mm=[lo.round(5).tolist(),hi.round(5).tolist()],
                ok=bool(np.all(hi-lo<=limit) and inside(((lo+hi)/2)[None])[0]),limit_mm=limit)

def run(o,source,name,edge=.045,partition_mode="conditioned",*,one_piece=False,fit_nose=False,open_mains=False,cradle=None,fair_shoulder=False,fair_crown=False,fair_skin=False,gear_cuts=(),n2_nose=False):
    if n2_nose and not (fit_nose and cradle and gear_cuts):
        raise ValueError("the N2 nose replaces the fitted bay and cradle opening with gear cuts")
    if gear_cuts and not (one_piece and open_mains):
        raise ValueError("gear cuts need the one-piece body with open main wells")
    if fit_nose and not one_piece:
        raise ValueError("the fitted bay requires the unsplit fuselage")
    H3=partition_mode.startswith("H3:")
    if fair_skin and not (H3 and fair_crown and fair_shoulder):
        raise ValueError("cheek and belly correction requires registered crown and shoulder")
    if open_mains and not (fit_nose and H3):
        raise ValueError("open wells require the registered one-piece fitted body")
    if cradle and not open_mains:
        raise ValueError("nose insert requires the fitted open-well body")
    H2=H3 or partition_mode.startswith("H2-constructed")
    if not H3 and partition_mode not in ("conditioned","shared-raw","H2-constructed","H2-constructed-inscribed","H2-constructed-connected"):
        raise ValueError("unknown physical partition construction")
    G=o/name;G.mkdir(exist_ok=False);L=read(o/"inputs.json");f=read(ref(*L["frozen"])[0]);D=Path(L["files"])/"A380-c2-build"
    verify=lambda d:{k:ref(*v) for k,v in d.items()}
    mechs=verify(f["registered_parts"]);SS=o/source;C=read(SS/"C1.json");verify(C["source"])
    w=read(ref(*f["windows_doors"])[0]);tr=read(Path(__file__).with_name("r10_sections.json"))
    raw=array_mesh(SS/"featureless.npz");print("C3 featureless",raw.num_tri(),raw.status(),raw.volume(),flush=True)
    from c3_lip_patch import patch
    improved="span" in read(SS/"spline.json")
    finalgrid="fixed_grid" in read(SS/"spline.json")
    from c3_tracks import surf
    if H2:
        browname=partition_mode.split(":")[1] if H3 else {"source8":"H2-brow2","source8-mesh2":"H2-brow3","source8-mesh3":"H2-brow4"}[source]
        B=read(o/browname/"precut.json");ref(*B["source"]);ref(*B["stock"])
        if B["source"]!=ref(SS/"C1.json"):raise ValueError("brow fitted to a different source mesh")
        guard=B["guard"];br=B["brow"];s=array_mesh(B["stock"][0])
        if H3:
            H=read(o/partition_mode.split(":")[2]/"HG.json");imprint=read(o/partition_mode.split(":")[3]/"HE.json")
            if H["source"]!=ref(o/browname/"precut.json") or not all(n in imprint["rows"] for n in ("L","R","terminal")):raise ValueError("foreign pre-cut input")
            s=array_mesh(ref(*H["selected_stock"])[0])
            # An open, single-colour coupon cannot establish E4 even
            # when its crossing pair clears. Never propagate failed
            # coupon topology to a full diagnostic or production pack.
            he_rows=[r["imprinted"][space] for r in imprint["rows"].values() for space in ("native","placed")]
            he_geometry=all(z["min_alt"]>=.020 and not any(z[k] for k in ("zero","crossings","four_after_weld")) for z in he_rows)
            use_imprint=he_geometry and imprint.get("shared_colours_void_and_relief_verified") is True
            write(G/"H-E-selection.json",dict(coupons=ref(o/partition_mode.split(":")[3]/"HE.json"),qualified=use_imprint,
                whole_body="candidate pre-cut shared sheets" if use_imprint else "H2 construction retained; no failed coupon scaled up"))
    else:
        guarded,guard=patch(raw,f,surf(SS/"spline.json") if finalgrid else None);print("LIP 1mm",guard,flush=True)
        s,br=brow(guarded,w,tr,edge,improved,finalgrid);br["actual_upper_perimeter_width_mm"]=3. if finalgrid else 2.5
    if fair_shoulder:
        from c3_shoulder import fair
        v,ff=arr(s)
        v,report=fair(v,ff)
        s=mm(v,ff)
        write(G/"shoulder.json",report)
        print("FAIRING",report,flush=True)
    if fair_crown:
        from c3_shoulder import crown
        s,report=crown(s)
        write(G/"crown.json",report)
        print("CROWN",report,flush=True)
    if fair_skin:
        from c3_shoulder import cheeks, belly
        s,cheek=cheeks(s,br["side_xz"])
        s,lower=belly(s)
        write(G/"skin.json",dict(cheeks=cheek,belly=lower))
        print("SKIN",cheek,lower,flush=True)
    s=s.as_original();origin=s.original_id()
    shaped=save_mesh(G/"uncut-detailed-support.npz",s);T=tree(s,"dressed");print("C3 physical brow",br["max_deformation_mm"],flush=True)
    def src(key):return solid(Path(ref(*next(v for k,v in f["world"].items() if k.endswith("-"+key+".stl")))[0]))
    c=solid(Path(mechs["CUT_FTS_bay"][0]));lip=solid(Path(mechs["FTS_fixed_lip"][0]))
    if improved:
        from c3_arrangement import signed_lip
        lip=signed_lip(lip,f,G)
    # Gain ONLY where every FS point is outside the .15-padded all-angle
    # wheel/leg disks, high-F yaw cylinder and lip/leaf stock. The lower
    # window of the signed cutter and its centre channel are not capped.
    j=read(Path(L["files"])/"A380-Run175-D1-3/design.json");m=j["full_NF"];J=np.array(j["source_C_L_J"][-1])
    wheel=read(D/"run2/A1/A1.json")["full_wheel_and_leg_bound"];zmin=max(13.9,m["upper_yaw_Z"]+.15);xmax=J[0]-np.sqrt((wheel["wheel"]+.16)**2-(zmin-J[2])**2)
    yinner=m["guaranteed_cylinder_radius"]+.01
    allow=box([0,yinner,zmin],[xmax,8,18])+box([0,-8,zmin],[xmax,-yinner,18])
    restore=(c^s)^allow;active=c-allow
    print("C3 AP external sidewall recovery",restore.volume(),"X≤",xmax,"Y≥",yinner,"Z≥",zmin,flush=True)
    nose={}
    if fit_nose:
        from c3_nose import fit
        active,nose=fit(s,active,lip,f["article"],G)
        print("C3 NOSE",nose,flush=True)
    save_mesh(G/"upper-restoration.npz",restore);save_mesh(G/"active-reservation.npz",active)
    A=src("APU_graphite_floor")
    if one_piece:
        # Cut the flush APU disc from the hull itself. A separately rounded
        # end face left a thin ring of collapsed facets on float32 export.
        x0,_,_,x1,_,_=A.bounding_box()
        hole=A.translate((-x0,0,0)).scale((1+.12/(x1-x0),1,1)).translate((x0,0,0))
    else:
        hole=A.translate((.12,0,0))+A
    scut,stref=standcut(f);sp=union([socket(*r) for r in [(68,10.38,2.25,.78,15.8,.52),(78,10.38,1.9,.68,15.8,.38),(172.75,21.66,1.35,.39,7.8,.23)]])
    # Generate all cosmetic tools in ordered stages for auditable recuts.
    tools={};doors=[door(T,g) for g in w["doors"]];Dcut=union(doors);tools["doors"]=save_mesh(G/"door-tools.npz",Dcut)
    # N2: the nose skin stays whole; the gear cutters carve the belly-only bay.
    host=s if n2_nose else s-active
    if not fit_nose:host+=lip
    host=(host-scut)-sp;uncutvol=host.volume();host=host-Dcut
    if H2:
        from c3_h2_transit import prepare
        if open_mains:
            from c3_bays import wells
            die=wells()
            write(G/"H5.json",dict(removed=save_mesh(G/"gear-cut.npz",die),removed_mm3=die.volume(),
                replaces=ref(*H["selected_die"]),scope="Four bottom-open main wheel wells; no sealed die."))
        elif H3:
            prior=read(o/"body8e/H5.json");die=array_mesh(ref(*H["selected_die"])[0]);prior.update(removed=H["selected_die"],removed_mm3=die.volume(),H_G=ref(o/partition_mode.split(":")[2]/"HG.json"),scope=H["selection"])
            if fit_nose:
                from c3_h2_connected_die import relieve_points
                signed=read(ref(*read(o/"H2-die-connected1/receipt.json")["source"])[0])["removed"]
                die,count=relieve_points(die,array_mesh(ref(*signed)[0]))
                prior.update(removed=save_mesh(G/"gear-cut.npz",die),removed_mm3=die.volume(),
                    signed_parent=signed,relieved_points=count,scope="Internal point relief within signed cut; no gear fit claim")
            write(G/"H5.json",prior)
        elif partition_mode.endswith(("-inscribed","-connected")):
            path=o/("H2-die-connected1" if partition_mode.endswith("-connected") else "H2-die-inscribed3")/"receipt.json"
            cert=read(path);ref(*cert["source"]);die=array_mesh(ref(*cert["constructed"])[0])
            original=read(o/"body8/H5.json");ref(*original["R96"]);src0=read(o/"H2-brow2/precut.json");ref(*src0["source"])
            from c3_h2_transit import check_inscribed
            check_inscribed(o,G,host,die,cert,original,path)
        else:die=prepare(o,G,host)
    ROOT=G/"parts";ROOT.mkdir();rows={};checks={};layout=read(f["layout"][0])["groups"]
    glyph=read(ref(*f["glyphs"])[0]);fin=array_mesh(Path(f["windows_doors"][0]).with_name("uncut-fin.npz"))
    if one_piece:
        glazing=[];numbers=[];roots=[];stabs=[]
    for sg,tag in [(-1,"L"),(1,"R")]:
        h=host.trim_by_plane((0,sg,0),0);base=h
        owner="Fuselage-"+tag;sideplane=lambda s,dy:s.trim_by_plane((0,sg,0),dy)
        wc=[prism([p]) for sign,deck,p in w["windows"] if sign==sg]
        # All through-side prisms can share one positive master; no reliance
        # on independent booleans hitting a mutually shared cap identically.
        pcs=union(wc+[prism([p]) for p in br["side_xz"]]);ug=union([prism(p) for p in glyph["MERIDIAN"+str(sg)]["loops"]])
        V=(pcs+ug)-s.translate((0,-sg*.54,0))
        front=shaped_front(br["front_yz"],br["plane"],sg);vol=V+front
        tools[tag]=dict(stations=len(wc),glyphs=len(glyph["MERIDIAN"+str(sg)]["loops"]),front_volume=(h^front).volume(),
            side_and_cabin=save_mesh(G/(tag+"-glazing-prisms.npz"),pcs),letter=save_mesh(G/(tag+"-title-prisms.npz"),ug),
            front=save_mesh(G/(tag+"-front-tool.npz"),front))
        # Reconstruct the inner stab foil from its measured station sections:
        # R10's visual STL has already had the old hull subtracted.
        def stab_root():
            rs=[]
            for y,l0,r0 in tr["stab"]:
                Z,H=np.array([[np.interp(y,[1,3.1,18,40,41.76],a) for a in [[20.80,21.04,22.72,25.12,25.30],[3.05,3,2.1,.8,.64]]]])[0]
                th=min(H,(r0-l0)*.32);a=2*np.pi*np.arange(72)/72;u=(1-np.cos(a))/2
                rs.append(np.c_[l0+(r0-l0)*u,np.full(72,sg*y),Z+th*.5*np.sin(a)*(1-.55*u)+th*.06*np.sin(np.pi*u)])
                if y>=6:break
            n=72;v=np.vstack(rs);j=np.arange(n);f0=[]
            for i in range(len(rs)-1):
                a=i*n+j;b=i*n+(j+1)%n;f0.extend(np.vstack((np.c_[a,b,b+n],np.c_[a,b+n,a+n])))
            for k,rev in ((0,True),((len(rs)-1)*n,False)):
                for j0 in range(1,n-1):f0.append([k,k+j0+1,k+j0] if rev else [k,k+j0,k+j0+1])
            ff=np.array(f0)
            if np.einsum("ij,ij->",v[ff[:,0]],np.cross(v[ff[:,1]],v[ff[:,2]]))<0:ff=ff[:,::-1]
            stab=mm(v,ff);return stab.trim_by_plane((0,-sg,0),-6)
        wing=src("Wing_"+tag);root=sideplane(wing,0).trim_by_plane((0,-sg,0),-12);root+=stab_root()
        # Keep outer flying owners byte-for-byte; cut the newly exposed
        # body side away from the real mating part, never recut P2.
        outside=solid(Path(f["bed"]["Stabilizer-"+tag+"-3.stl"][0])).translate(-np.array(layout["Stabilizer-"+tag]["offset"])).rotate([-90*sg,0,0])
        finhalf=sideplane(fin,0)-base
        numerals=glyph["380"+str(sg)]
        if one_piece and cradle:
            # Compensate the white bead at the lower bowl of the 8. The
            # deposited-path check still uses the original artwork.
            eight=numerals["loops"][numerals["word"].index("8")]
            outer,lower,upper=map(sh.Polygon,eight)
            enlarged=lower.buffer(.04,join_style="mitre")
            if not outer.contains(enlarged) or min(outer.exterior.distance(enlarged),upper.distance(enlarged))<.45:
                raise ValueError("fin counter thins the white stroke")
            eight[1]=list(enlarged.exterior.coords)[:-1]
            tools[tag]["fin_lower_counter_allowance_mm"]=.04
        ink=union([prism(p) for p in numerals["loops"]])-fin.translate((0,-sg*.45,0))
        metal=((root-(s if improved else base))-finhalf)-sp
        if one_piece:
            # Only the cutters and wing roots are handed. Never cap the fuselage at Y=0.
            glazing.append(sideplane(vol,0));numbers.append(sideplane(ink,0))
            roots.append(metal);stabs.append(outside)
            continue
        glass,white=h.split(vol);apu=A.trim_by_plane((0,sg,0),0);white=(white-hole)-outside
        digits,red=finhalf.split(ink)
        if H2:white=white-die
        owner_solids={1:white+digits,2:glass+apu,3:metal,4:red}
        conditioning={}
        if finalgrid and partition_mode=="conditioned":
            # The target is a float32 plate in bed coordinates as large as
            # 220 mm. Tiny exact construction slivers disappear on packing.
            # Use subset-of-input vertices and a bounded 40 nm simplification;
            # re-meter all eight parts, the union, real cuts and D8 afterwards.
            for sl,M in list(owner_solids.items()):
                R=M.simplify(.00004)
                conditioning[sl]=dict(before=M.num_tri(),after=R.num_tri(),delta_mm3=R.volume()-M.volume(),bounded_mm=.00004)
                owner_solids[sl]=R
        if H2:
            from c3_h2_partition import construct
            owner_solids,direct,conditioning=construct(owner_solids,origin,np.array(layout[owner]["offset"]),sg,G,tag,H3 and use_imprint)
        full=union(list(owner_solids.values()));valid=[v.volume() for v in full.decompose() if v.volume()>1e-7]
        intended=((base-hole)-outside)+apu+metal+finhalf
        if H2:intended=intended-die
        checks[tag]=dict(positive_components=sorted(valid,reverse=True),partition_overlap_mm3=sum(z.volume() for z in owner_solids.values())-full.volume(),
            missing_mm3=(intended-full).volume(),extra_mm3=(full-intended).volume(),seated_external_stab_mm3=(outside^full).volume(),
            door_tool_union_filled_mm3=(full^Dcut).volume(),window_count=len(wc),dark_components=len(glass.decompose()),
            shared_source=shaped,conditioning=conditioning)
        for slot,M in owner_solids.items():
            if M.is_empty() or M.status()!=md.Error.NoError:raise ValueError(("failed owner",tag,slot,M.status()))
            v,ff=arr(M);bed=fs2bed(v,np.array(layout[owner]["offset"]),sg);n=owner+"-"+str(slot)
            if H2:
                v,ff,on=direct[slot];bed=fs2bed(v,np.array(layout[owner]["offset"]),sg)
            else:
                mesh=M.to_mesh64();on=np.zeros(len(ff),bool)
                for i,k in enumerate(mesh.run_original_id):
                    if int(k)!=origin:continue
                    tx=np.asarray(mesh.run_transform[i]);ident=np.c_[np.eye(3),np.zeros(3)].T
                    if np.allclose(tx,ident,atol=1e-12,rtol=0):on[int(mesh.run_index[i])//3:int(mesh.run_index[i+1])//3]=True
            rows[n+".stl"]=dict(native64=stored(ROOT/(n+"-fs64.npz"),v,ff,on=on),mesh=stored(ROOT/(n+".npz"),bed.astype("f4"),ff.astype("i4")),
                                stl=encode(ROOT/(n+".stl"),bed,ff),triangles=len(ff),vol_mm3=M.volume())
        print("C3 DETAILED",tag,checks[tag],flush=True)
    if one_piece:
        from c3_audit import topo,weld
        glass,white=host.split(union(glazing))
        apu,white=white.split(hole)
        white=white-union(stabs)
        if H2:white=white-die
        digits,red=(fin-host).split(union(numbers))
        alloy=union(roots)
        if open_mains:alloy-=die
        if cradle and not n2_nose:
            seat=read(o/cradle/"cradle.json")
            original=read(ref(*seat["body"])[0])
            if (original["source_G"][1]!=H["selected_stock"][1] or original["nose"]["source"]!=nose["source"]
                    or original["nose"]["forward_cover"][1]!=nose["forward_cover"][1]):
                raise ValueError("nose insert is for different stock")
            opening=array_mesh(ref(*seat["aperture"])[0])
            for part in seat["parts"].values():ref(*part)
            original_nose=array_mesh(ref(*original["slots"]["1"]["native64"])[0])
            before=original_nose^opening
            after=white^opening
            if ((before-after).volume()+(after-before).volume()>.0001 or
                    (glass^opening).volume()>1e-7):
                raise ValueError("changed nose stock or clipped glazing")
            white-=opening
            nose["cradle"]=ref(o/cradle/"cradle.json")
            nose["opening_mm3"]=after.volume()
        if gear_cuts:
            # Hinge sockets, leg slots and well reliefs from the gear builders.
            # PATH:mirror also cuts the port-side copy of a starboard cutter.
            parts,used=[],[]
            for spec in gear_cuts:
                path,_,flag=str(spec).partition(":")
                if flag not in ("","mirror"):raise ValueError(("unknown gear cut flag",spec))
                m=array_mesh(path);parts.append(m);used.append([*ref(path),flag or "as-is"])
                if flag:parts.append(m.mirror((0,1,0)))
            cut=union(parts)
            if (glass^cut).volume()>1e-7 or (apu^cut).volume()>1e-7:raise ValueError("gear cut reaches the glazing or APU")
            walls={k:cut.min_gap(t,3.) for k,t in (("stand",scut),("spars",sp))}
            if min(walls.values())<.8:raise ValueError(("gear cut thins the stand socket or spar wall",walls))
            before=white.volume()+alloy.volume();white-=cut;alloy-=cut
            # Boolean crumbs where two openings meet (< 0.001 mm3, far below one bead) cannot print.
            # Only positive islands; internal void shells (negative volume) are kept as they are.
            pieces=white.decompose();crumbs=[c.volume() for c in pieces if 0<c.volume()<1e-3]
            if crumbs:white=md.Manifold.compose([c for c in pieces if not 0<c.volume()<1e-3])
            gear=dict(cuts=used,removed_mm3=before-white.volume()-alloy.volume(),walls_mm=walls,
                      crumbs=dict(count=len(crumbs),mm3=sum(crumbs)))
            print("C3 GEAR CUTS",gear,flush=True)
        solids=[white+digits,glass+apu,alloy,red]
        conditioning={}
        if fit_nose:
            from c3_h2_partition import make
            vertices,faces=zip(*(arr(m) for m in solids))
            tags=[np.zeros(len(t),bool) for t in faces]
            # N2 cutter needles (64 nm edges) need an 80 nm contraction; still under the 100 nm G1d match.
            _,indexed,conditioning=make(vertices,faces,tags,np.zeros(3),1,cap=.000025)
            if n2_nose:
                # make() stops after 10 rounds; repeat while the last round still contracted (at most 3 more passes).
                extra=[];busy=conditioning["rounds"][-1]["contracted"]
                while busy and len(extra)<3:
                    _,indexed,more=make(*zip(*indexed.values()),np.zeros(3),1,cap=.000025)
                    extra.append(more);busy=more["rounds"][-1]["contracted"]
                conditioning["extra_passes"]=extra
            solids=[mm(v,t) for v,t,_ in indexed.values()]
        if any(m.status()!=md.Error.NoError or m.is_empty() for m in solids):
            raise ValueError("failed one-piece colour")
        body=union(solids)
        components=[m for m in body.decompose() if m.volume()>1e-7]
        if body.status()!=md.Error.NoError or len(components)!=1:
            raise ValueError(("disconnected fuselage",body.status(),len(components)))
        if open_mains:
            from c3_bays import check_wells
            mains=check_wells(body,die,scut,sp,glass)
            print("OPEN MAIN WELLS",mains,flush=True)
        meshes=[arr(m) for m in solids]
        if fit_nose:
            from c3_nose import triangulate_rim, triangulate_patch
            conditioning["rim_diagonals"]=triangulate_rim(*meshes[0])
            if cradle:
                v,ff=meshes[0]
                conditioning["seat_diagonals"]=triangulate_patch(v,ff,(v[:,0]<27)&(v[:,2]<17))
            # The front pane and its white post share this planar cut. Two
            # adjacent slivers can share a neighbour, so revisit after a flip.
            post=min(y for y,z in br["front_yz"])
            conditioning["post_diagonals"]=[]
            for v,ff in meshes[:2]:
                on_post=(abs(abs(v[:,1])-post)<1e-7)&(v[:,0]<11)&(v[:,2]>17)
                count=0
                while changed:=triangulate_patch(v,ff,on_post):
                    count+=changed
                conditioning["post_diagonals"].append(count)
            if n2_nose:
                # T-junction slivers where the N2 bay cutter meets the skin: flip until none is left.
                v,ff=meshes[0];inbox=(v[:,0]<=26.7)&(np.abs(v[:,1])<=7.)&(v[:,2]<=17.);count=0
                while changed:=triangulate_patch(v,ff,inbox):
                    count+=changed
                conditioning["n2_diagonals"]=count
        if n2_nose:  # scratch copy of the export input for offline diagnosis
            np.savez(G/"export-input.npz",**{f"{k}{i}":x for i,(v,ff) in enumerate(meshes) for k,x in (("v",v),("f",ff))})
        if n2_nose:
            meshes,conditioning["n2_pack_repair"]=n2_pack_repair(meshes,lambda V:(V[:,0]<=26.7)&(np.abs(V[:,1])<=7.)&(V[:,2]<=17.))
        packed,rounding=shared_float32(meshes,grid=2.**-16)
        for slot,((v,ff),p,m) in enumerate(zip(meshes,packed,solids),1):
            stats=topo(p,ff)
            tests={"indexed":stats}
            if fit_nose:tests["merged"]=topo(*weld(p,ff))
            allowed=set()
            if n2_nose and slot==1 and any(r["crossings"] or r["bowties"] for r in tests.values()):
                fold=n2_micro_fold(p,ff,lambda V:(V[:,0]<=26.7)&(np.abs(V[:,1])<=7.)&(V[:,2]<=17.))
                conditioning["n2_micro_fold"]=fold;print("N2 MICRO-FOLD",fold,flush=True)
                if fold and fold["ok"]:allowed={"bowties","crossings"}
            for mode,result in tests.items():
                if any(result[k] for k in ("open","three","four","higher","duplicates","zero","bowties","crossings") if k not in allowed):
                    raise ValueError(("one-piece export topology",slot,mode,result))
            rows[str(slot)]=dict(native64=stored(ROOT/f"Fuselage-{slot}-fs64.npz",v,ff),
                                 mesh=stored(ROOT/f"Fuselage-{slot}.npz",p,ff.astype("i4")),
                                 topology=stats,triangles=len(ff),vol_mm3=m.volume(),
                                 **({"merged":tests["merged"]} if fit_nose else {}))
        checks["Fuselage"]=dict(bounds=body.bounding_box(),positive_components=len(components),
            rounding=rounding,
            window_count=sum(tools[t]["stations"] for t in ("L","R")),
            partition_overlap_mm3=sum(m.volume() for m in solids)-body.volume(),
            stand_interference_mm3=(body^scut).volume(),spar_interference_mm3=(body^sp).volume())
        write(G/"one-piece.json",dict(scope="One-piece CAD inspection; fitted bay eligible for diagnostic slicing only." if fit_nose else "CAD assembly only; not for slicing",source=ref(SS/"C1.json"),
            source_G=shaped,slots=rows,checks=checks["Fuselage"],socket=stref,mechanical=mechs,brow=br,tools=tools,
            **({"mains":mains} if open_mains else {}),
            **({"gear_cuts":gear} if gear_cuts else {}),
            **({"n2_nose":"fitted bay and cradle opening not cut; nose bay from gear cuts only"} if n2_nose else {}),
            **({"nose":nose,"conditioning":conditioning} if fit_nose else {})))
        print("C3 ONE-PIECE CAD",checks["Fuselage"],flush=True)
        return
    write(G/"geometry.json",dict(source=ref(SS/"C1.json"),source_G=shaped,floor=16.,owners=rows,protected=guard,mechanical=mechs,
        brow=br,ap=dict(added_mm3=restore.volume(),wheel_all_angle_XZ_min_mm=math.hypot(J[0]-xmax,zmin-J[2])-wheel["wheel"],
        F_yaw_xy_min_mm=yinner-m["r_max"],lower_bay_gain_mm3=(restore^box([-1,-15,-1],[25,15,zmin])).volume(),
        gain_bounds=restore.bounding_box(),centre_channel_lower_width_mm=2*yinner),socket=stref,checks=checks,tools=tools,
        **({"partition_trial":"shared as-cut meshes; no independent post-split simplification"} if partition_mode=="shared-raw" else {})))

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path);parser.add_argument("source");parser.add_argument("name")
    parser.add_argument("edge",type=float,nargs="?",default=.045)
    parser.add_argument("partition_mode",nargs="?",default="conditioned")
    parser.add_argument("--one-piece",action="store_true",help="Build one continuous CAD body in aircraft coordinates")
    parser.add_argument("--fit-nose",action="store_true",help="Fit the sliding covers to the one-piece nose bay")
    parser.add_argument("--open-mains",action="store_true",help="Replace the sealed main gear die with open wheel wells")
    parser.add_argument("--cradle",help="Cut the matched bottom-loading nose insert from this trial directory")
    parser.add_argument("--fair-shoulder",action="store_true",help="Round the upper wing-body junction before all cuts")
    parser.add_argument("--fair-crown",action="store_true",help="Fair longitudinal highlights around the fixed windshield")
    parser.add_argument("--fair-skin",action="store_true",help="Blend cheek and lower fairing transitions before cutting the glazing")
    parser.add_argument("--n2-nose",action="store_true",help="Keep the nose skin whole: skip the fitted-bay and cradle-opening cuts; the nose bay comes from --gear-cuts")
    parser.add_argument("--gear-cuts",nargs="+",default=(),metavar="NPZ[:mirror]",help="Subtract landing-gear cutters (sockets, slots, well reliefs) before colour partitioning")
    args=parser.parse_args()
    run(args.root.resolve(),args.source,args.name,args.edge,args.partition_mode,one_piece=args.one_piece,fit_nose=args.fit_nose,open_mains=args.open_mains,cradle=args.cradle,fair_shoulder=args.fair_shoulder,fair_crown=args.fair_crown,fair_skin=args.fair_skin,gear_cuts=args.gear_cuts,n2_nose=args.n2_nose)


# ---------------------------------------------------------------- N4 C: cockpit recolour (fair-09)
COCKPIT_BOX=dict(x_max=11.5,z_min=17.6)

def _oml_section(T,z,sg,x0=3.5,x1=11.6,dx=.004):
    """Side-ray section of the OML at height z on side sg: x, |y| and arc length s from the nose centreline."""
    xs=np.arange(x0,x1,dx);a=np.c_[xs,np.full(len(xs),sg*20.),np.full(len(xs),z)];b=a.copy();b[:,1]=0
    fr,i=T.rays(a,b);ok=i>=0;xs=xs[ok];y=20*(1-fr[ok])
    # Nose tip: the first hit is at |y| > 0; join the centreline with the front ray at y=0.
    q0=np.array([[-1.,0.,z]]);q1=q0.copy();q1[0,0]=16;f0,j=T.rays(q0,q1);xt=-1+17*f0[0]
    X=np.r_[xt,xs];Y=np.r_[0.,y];s=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))]
    return X,Y,s

def _pane_spec(spec,T,sg):
    """Edges per z on side sg. Posts are measured as horizontal arc length on the OML (the per-layer
    deposited width), so equal arc offsets give parallel-sided posts on every layer."""
    sill,brow,post=spec["sill"],spec["brow"],spec["post"];rk=math.tan(math.radians(spec["rake_deg"]))
    zs=np.linspace(sill-.06,brow+.06,int(round((brow-sill+.12)/spec.get("dz",.04)))+1)
    lines={k:np.array(spec[k]) for k in ("pane2_front","pane2_aft","pane3_aft")}
    def xline(L,z):  # (x at sill, x at brow) straight in side view
        return L[0]+(L[1]-L[0])*(z-sill)/(brow-sill)
    rows=[]
    for z in zs:
        X,Y,s=_oml_section(T,z,sg)
        sx=lambda x:np.interp(x,X,s);xs_=lambda v:np.interp(v,s,X)
        f2=xline(lines["pane2_front"],z);a2=xline(lines["pane2_aft"],z)
        x1=xs_(sx(f2)-post);x3=xs_(sx(a2)+post)
        rows.append((z,x1,f2,a2,x3,xline(lines["pane3_aft"],z)))
    return np.array(rows)

def _round_top(poly,r,ztop):
    import shapely.geometry as sg_
    P=sh.Polygon(poly);Rr=P.buffer(-r,join_style="round").buffer(r,join_style="round",quad_segs=16)
    lo=P.intersection(sg_.box(-50,-50,50,ztop-2.05*r))
    return lo.union(Rr).buffer(0)

def _oml_polar(T,z,sg,dth=.05):
    """Horizontal OML section at z on side sg from polar rays toward (12,0,z): ordered points from the nose
    centreline outwards, arc s and the in-plane outward normal."""
    th=np.deg2rad(np.arange(0.,100.0001,dth));c=np.array([12.,0.,z])
    a=c+30*np.c_[-np.cos(th),sg*np.sin(th),np.zeros(len(th))];b=np.repeat(c[None],len(th),0)
    fr,i=T.rays(a,b);ok=i>=0;P=(a+fr[:,None]*(b-a))[ok][:,:2]
    P=P[np.r_[True,np.linalg.norm(np.diff(P,axis=0),axis=1)>1e-7]]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    t=np.gradient(P,s,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];n=np.c_[t[:,1],-t[:,0]]
    n*=np.sign(((P-c[:2])*n).sum(1))[:,None];return P,s,n

def cockpit_tools_normal(spec,T,sg):
    """N4 C t2 (03:5x): pane tools whose side walls follow the in-plane OML normal on every horizontal row, so the
    colour boundary is perpendicular to the skin in each printed layer. t1's Y-projection walls met the side skin
    at ~40 deg and shifted every deposited boundary ~0.2 along the skin (C-G2 FAIL: posts 0.56-0.73, voids at the
    acute pane-1 corner). Rows every dz; each pane = ruled loft of ribbons [OML+0.3 n, OML-D n] between arc limits."""
    sill,brow,post,ch=spec["sill"],spec["brow"],spec["post"],spec["centre_half"];D=spec.get("depth_h",1.4);dz=spec.get("dz",.04)
    xl=lambda L,z:L[0]+(L[1]-L[0])*(z-sill)/(brow-sill)
    zs=np.unique(np.round(np.r_[np.arange(sill,brow,dz),np.arange(brow-.08,brow,.01),brow],5))
    rows={1:[],2:[],3:[]};prof=[]
    for z in zs:
        P,s,n=_oml_polar(T,z,sg);X=np.maximum.accumulate(P[:,0]);Y=np.maximum.accumulate(np.abs(P[:,1]))
        sx=lambda x:float(np.interp(x,X,s));sy=lambda y:float(np.interp(y,Y,s))
        f2,a2=sx(xl(spec["pane2_front"],z)),sx(xl(spec["pane2_aft"],z));a3=sx(xl(spec["pane3_aft"],z))
        prof.append((z,P,s,n,f2-post/2,a2+post/2));rows[1].append((z,sy(ch),f2-post));rows[2].append((z,f2,a2))
        rows[3].append((z,float(np.interp(a2+post,s,X)),xl(spec["pane3_aft"],z),X.copy(),s.copy()))
    # pane 3 top corners R0.30 in the SIDE VIEW (x, z) as t1 (arc-space rounding ate the top: the aft edge leans
    # 61 deg in arc-z near the brow), then each row's x limits back to arc on that row
    r=spec["pane3_top_r"];p3=sh.Polygon([(a,z) for z,a,b,_,_ in rows[3]]+[(b,z) for z,a,b,_,_ in rows[3][::-1]])
    p3=_round_top(np.array(p3.exterior.coords)[:-1],r,brow);lim3=[]
    for z,a,b,X,s in rows[3]:
        seg=p3.intersection(sh.LineString([(a-1,z),(b+1,z)]))
        if seg.is_empty or seg.length<.05:continue
        xa,xb=np.array(seg.bounds)[[0,2]];lim3.append((z,float(np.interp(xa,X,s)),float(np.interp(xb,X,s))))
    rows[3]=lim3
    tools={};info={}
    Z={round(z,5):(P,s,n,c12,c23) for z,P,s,n,c12,c23 in prof}
    for k,R in rows.items():
        N=40;V=[];nd=[]
        for z,sa,sb in R:
            P,s,n,c12,c23=Z[round(z,5)];ss=np.linspace(sa,sb,N)
            at=lambda u:np.c_[np.interp(u,s,P[:,0]),np.interp(u,s,P[:,1])];p=at(ss)
            def nrm(u):
                # chord tangent over +/-0.15 mm: facet-to-facet normal jitter folded the 1.4 inner offset
                u=np.atleast_1d(u);t=at(u+.15)-at(u-.15);t/=np.linalg.norm(t,axis=1)[:,None];q=np.c_[t[:,1],-t[:,0]]
                return q*np.sign(((at(u)-np.array([12.,0.]))*q).sum(1))[:,None]
            q=nrm(ss)
            # 03:5x: both walls of a post run along the normal at the POST CENTRE (parallel walls: constant 0.50 strip
            # to depth D, white post stays joined to the white body; per-edge normals converged under the windshield
            # corner and merged panes 1+2 under the post). Centre post: walls parallel to the centreline.
            # centre post (04:0x): the in-plane normal at |y| 0.25 leans 13-17 deg from -x; x-parallel walls deposited the
            # centre post 0.66-0.67. Walls follow the edge normal; the tool is clipped at |y| >= 0.10 below (~0.58 deep).
            d0={1:nrm(sa)[0],2:nrm(c12)[0],3:nrm(c23)[0]}[k]
            d1={1:nrm(c12)[0],2:nrm(c23)[0],3:q[-1]}[k]
            q[0],q[-1]=d0,d1
            # floor: the chord between the two wall feet (the 1.4 offset curve folds at the windshield corner; the
            # chord is deeper than D everywhere on a convex skin)
            inner=np.linspace(p[0]-D*q[0],p[-1]-D*q[-1],N);ring=np.r_[p+.3*q,inner[::-1]]
            if not sh.Polygon(ring).is_valid:
                # narrow rows (pane-3 rounded top): the two wall directions cross inside D; use one mean direction
                m_=d0+d1;m_/=np.linalg.norm(m_);q[0]=q[-1]=m_
                inner=np.linspace(p[0]-D*q[0],p[-1]-D*q[-1],N);ring=np.r_[p+.3*q,inner[::-1]];info.setdefault("mean_wall_rows",[]).append((k,round(float(z),3)))
            if not sh.LinearRing(ring).is_ccw:ring=np.r_[(p+.3*q)[::-1],inner]  # caps assume CCW; reversed = same faces
            if not sh.Polygon(ring).is_valid:raise ValueError(("pane ribbon folds",sg,k,z))
            if not sh.LinearRing(ring).is_ccw:raise ValueError(("pane ring not CCW",sg,k,z))
            V.append(np.c_[ring,np.full(2*N,z)])
        V=np.array(V);nr=len(V);M=2*N;idx=lambda i,j:i*M+(j%M);F=[]
        for i in range(nr-1):
            for j in range(M):F+=[(idx(i,j),idx(i,j+1),idx(i+1,j+1)),(idx(i,j),idx(i+1,j+1),idx(i+1,j))]
        for j in range(N-1):
            o,o1,i1,i0=j,j+1,M-2-j,M-1-j
            F+=[(idx(0,o),idx(0,i0),idx(0,i1)),(idx(0,o),idx(0,i1),idx(0,o1))]
            F+=[(idx(nr-1,o),idx(nr-1,i1),idx(nr-1,i0)),(idx(nr-1,o),idx(nr-1,o1),idx(nr-1,i1))]
        v=V.reshape(-1,3);f=np.array(F,dtype=np.int64);Tt=v[f]
        if np.einsum("ij,ij->i",Tt[:,0],np.cross(Tt[:,1],Tt[:,2])).sum()<0:f=f[:,::-1]
        tools[k]=mm(v,f) if k!=1 else mm(v,f).trim_by_plane((0.,float(sg),0.),.10)
        info[k]=dict(rows=nr,z=[float(R[0][0]),float(R[-1][0])],arc_sill=[round(R[0][1],4),round(R[0][2],4)],
                     arc_top=[round(R[-1][1],4),round(R[-1][2],4)],depth_h=D)
    return tools,info,np.array([(z,a,b) for z,a,b in rows[2]])

def cockpit_tools(spec,T,U,sg):
    """Six charcoal tools: prisms of the pane outlines, limited to a skin of depth >= spec['depth'] by the
    OML translated inward along each pane's mean normal."""
    sill,brow=spec["sill"],spec["brow"];E=_pane_spec(spec,T,sg);z=E[:,0]
    band=(z>=sill)&(z<=brow);zb=z[band];e=E[band]
    p1=[(2.5,sill)]+[(x,zz) for zz,x in zip(zb,e[:,1])]+[(2.5,brow)]
    p2=[(spec["pane2_front"][0],sill),(spec["pane2_aft"][0],sill),(spec["pane2_aft"][1],brow),(spec["pane2_front"][1],brow)]
    p3=[(x,zz) for zz,x in zip(zb,e[:,4])]+[(spec["pane3_aft"][1],brow),(spec["pane3_aft"][0],sill)]
    p3=list(np.array(sh.Polygon(p3).buffer(0).exterior.coords)[:-1])
    p3=_round_top(p3,spec["pane3_top_r"],brow)
    polys={1:sh.Polygon(p1).buffer(0),2:sh.Polygon(p2).buffer(0),3:p3}
    tools={};info={}
    for k,P in polys.items():
        from shapely.geometry.polygon import orient as _or;P=_or(P,1.0);xz=np.array(P.exterior.coords)[:-1]
        # t1: near-duplicate outline vertices (5e-7 apart) made 1.18-long needle strips that flip in float32
        keep=[0]
        for j in range(1,len(xz)):
            if np.linalg.norm(xz[j]-xz[keep[-1]])>=2e-3:keep.append(j)
        if np.linalg.norm(xz[keep[-1]]-xz[0])<2e-3:keep.pop()
        xz=xz[keep];P=sh.Polygon(xz)
        tool=prism([xz]).trim_by_plane((0,sg,0),0)
        if k==1:
            yz=np.array([(sg*spec["centre_half"],sill),(sg*12.,sill),(sg*12.,brow),(sg*spec["centre_half"],brow)])
            if sg<0:yz=yz[::-1]
            px=md.CrossSection([yz]).extrude(14.).transform(np.array([[0,0,1,-1.],[1,0,0,0],[0,1,0,0.]]))
            tool=tool^px
        # mean outward normal over the pane (rays along the pane's view direction)
        c=np.array(P.representative_point().coords[0]);bx=P.bounds
        g=np.array([(x,zz) for x in np.linspace(bx[0],bx[2],15) for zz in np.linspace(bx[1],bx[3],9) if P.contains(sh.Point(x,zz))])
        if k==1:
            # pane 1 front: rays along +x at |y| from the centre post outwards
            ys=np.linspace(spec["centre_half"]+.05,3.6,14);zz=np.linspace(sill+.05,brow-.05,7)
            a=np.array([(-1.,sg*yy,z0) for yy in ys for z0 in zz]);b=a.copy();b[:,0]=16
        else:
            a=np.c_[g[:,0],np.full(len(g),sg*20.),g[:,1]];b=a.copy();b[:,1]=0
        fr,i=T.rays(a,b);hit=a+fr[:,None]*(b-a);n=T.n[i[i>=0]];hit=hit[i>=0]
        if k==1:
            keep=[(sh.Polygon(xz).buffer(1e-6).contains(sh.Point(h[0],h[2]))) for h in hit];n=n[keep]
        n=n/np.linalg.norm(n,axis=1)[:,None];m=n.mean(0);m/=np.linalg.norm(m);cmin=float((n@m).min())
        d=spec["depth"]/max(cmin,.3)
        if spec.get("floor","plane")=="plane":
            # 03:3x: a flat floor per pane (normal m) at depth >= spec depth under every sampled pane point; a translated OML
            # floor made thousands of sub-1e-5 slivers in the exact split that cross after float32 packing.
            # every OML point of the pane (side rays over the XZ outline, plus the front rays for pane 1), inside the outline
            gg=np.array([(x,zz) for x in np.linspace(bx[0],bx[2],60) for zz in np.linspace(bx[1],bx[3],25)])
            a2=np.c_[gg[:,0],np.full(len(gg),sg*20.),gg[:,1]];b2=a2.copy();b2[:,1]=0
            f2,i2=T.rays(a2,b2);h2=(a2+f2[:,None]*(b2-a2))[i2>=0]
            H=np.vstack([hit,h2]);Pb=sh.Polygon(xz).buffer(.02)
            H=H[[Pb.contains(sh.Point(h[0],h[2])) and abs(h[1])>=(spec["centre_half"] if k==1 else 0)-.02 for h in H]]
            sv=H@m;c0=float(sv.min()-d-spec.get("floor_margin",.2))
            tools[k]=tool.trim_by_plane(tuple(m),c0)
            info[k]=dict(polygon_xz=np.round(xz,4).tolist(),mean_normal=np.round(m,4).tolist(),min_cos=cmin,floor_offset=c0,
                         floor_depth_min=float((sv.min()-c0)*cmin),floor_depth_max=float(sv.max()-c0))
        else:
            crop=U^box([1.,-9,15.5],[13.5,9,23.])
            tools[k]=tool-crop.translate(tuple(-d*m))
            info[k]=dict(polygon_xz=np.round(xz,4).tolist(),mean_normal=np.round(m,4).tolist(),min_cos=cmin,translate_mm=d)
    return tools,info,E

def recolour_cockpit(src,dst,spec=None,pocket=None,tag="fair-09"):
    """Re-partition Fuselage-1 (white) / Fuselage-2 (charcoal) inside X<11.5, Z>17.6 only (N4 C).
    The union of the four slots and every vertex outside the box are unchanged. Optional `pocket`
    (manifold, interior nose-bay roof relief, N4 A4) is subtracted from Fuselage-1 only."""
    import shutil,json
    src=Path(src);dst=Path(dst)
    if spec is None:spec=read(Path(__file__).with_name("r10_sections.json"))["pane_n4"]
    g=read(src/"one-piece.json");dst.mkdir(exist_ok=False);(dst/"parts").mkdir()
    V={};Fc={}
    for k,r in g["slots"].items():
        with np.load(ref(*r["mesh"])[0]) as z:V[k]=z["v"].copy();Fc[k]=z["f"].copy()
    # t1 (03:2x): Manifold's mesh constructor collapses CGAL's near-degenerate faces into 342 self-intersections and the
    # manifold union leaves back-to-back sheets that cross in float32. All three cuts are CGAL exact booleans on arrays;
    # Manifold is used only to build the tools.
    import igl.copyleft.cgal as cg
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    def comps(v,f):
        _,inv=np.unique(v,axis=0,return_inverse=True);inv=inv.ravel();Fi=inv[f];n=inv.max()+1;e=np.r_[Fi[:,[0,1]],Fi[:,[1,2]]]
        return connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1][Fi[:,0]]
    def svol(v,f):T=v[f];return float(np.einsum("ij,ij->i",T[:,0],np.cross(T[:,1],T[:,2])).sum()/6)
    v1,f1=V["1"].astype(float),Fc["1"].astype("i8");v2,f2=V["2"].astype(float),Fc["2"].astype("i8")
    lab=comps(v2,f2);T2=v2[f2];inb=np.array([((T2[lab==c][:,:,0].max()<COCKPIT_BOX["x_max"]) and (T2[lab==c][:,:,2].min()>COCKPIT_BOX["z_min"])) for c in range(lab.max()+1)])
    oldf=inb[lab]
    if inb.sum()!=6:raise ValueError(("expected six published cockpit panes",int(inb.sum())))
    used,PF=np.unique(f2[oldf],return_inverse=True);PV=v2[used];PF=PF.reshape(-1,3)
    # t1 (03:45): a CGAL union keeps sub-micron cracks where the float32-packed interface triangulations differ (old
    # pane walls x 8.40 / 9.22 / 10.25, old sill 18.46); packing folds them into four-edges and crossings. The published
    # interfaces are vertex-identical, so cancel every face whose three vertices are shared and whose centroid lies on
    # the other body's surface (1e-5), weld by exact position, and require a closed 2-manifold.
    import igl
    allv=np.vstack([v1,PV]);uv,inv=np.unique(allv,axis=0,return_inverse=True);inv=inv.ravel();A=inv[f1];B=inv[PF+len(v1)]
    sa=np.zeros(len(uv),bool);sa[np.unique(A)]=True;sb=np.zeros(len(uv),bool);sb[np.unique(B)]=True;sv=sa&sb
    cA=np.where(sv[A].all(1))[0];cB=np.where(sv[B].all(1))[0];lo=PV.min(0)-.5;hi=PV.max(0)+.5
    near=((uv[A]>=lo)&(uv[A]<=hi)).all(2).all(1)
    dA=igl.point_mesh_squared_distance(uv[A[cA]].mean(1),uv,B)[0]**.5;dB=igl.point_mesh_squared_distance(uv[B[cB]].mean(1),uv,A[near])[0]**.5
    kA=np.ones(len(A),bool);kA[cA[dA<1e-5]]=False;kB=np.ones(len(B),bool);kB[cB[dB<1e-5]]=False
    Ff=np.vstack([A[kA],B[kB]]);e=np.r_[Ff[:,[0,1]],Ff[:,[1,2]],Ff[:,[2,0]]]
    _,cnt=np.unique(np.sort(e,1),axis=0,return_counts=True)
    if (cnt!=2).any() or len(np.unique(e,axis=0))!=len(e):raise ValueError(("pane re-merge not a closed 2-manifold",np.bincount(cnt).tolist()))
    usedu,uf=np.unique(Ff,return_inverse=True);uv=uv[usedu];uf=uf.reshape(-1,3).astype("i8")
    dv=svol(uv,uf)-svol(v1,f1)-svol(PV,PF);print("re-merge face-cancel union tri",len(uf),"cancelled",int((~kA).sum()),int((~kB).sum()),"dvol",dv,flush=True)
    if abs(dv)>1e-3:raise ValueError(("pane re-merge changed volume",dv))  # C-G1 union gate is 0.001
    U=mm(uv,uf)  # tools only (crop for the depth floor)
    T=Mesh(uv[uf],"cockpit OML")
    tools={};info={};edges={}
    for sg,side in ((-1,"L"),(1,"R")):
        t,i,E=(cockpit_tools_normal(spec,T,sg) if spec.get("walls")=="normal" else cockpit_tools(spec,T,U,sg));info[side]=i;edges[side]=np.round(E,4).tolist()
        for k,m in t.items():tools[side+str(k)]=m
    cut=union(list(tools.values()))
    bb=cut.bounding_box()
    if bb[3]>=COCKPIT_BOX["x_max"] or bb[2]<=COCKPIT_BOX["z_min"]:raise ValueError(("cockpit tool leaves the recolour box",bb))
    cv,cf=arr(cut);cf=cf.astype("i8")
    Cv,Cf,_=cg.mesh_boolean(uv,uf,cv,cf,"intersection");Wv,Wf,_=cg.mesh_boolean(uv,uf,cv,cf,"minus")
    if pocket is not None:
        pv_,pf_=arr(pocket);Wv,Wf,_=cg.mesh_boolean(Wv,Wf,pv_,pf_.astype("i8"),"minus")
    nC=int(comps(Cv,Cf).max()+1);volC=svol(Cv,Cf)
    print("split C tri",len(Cf),"bodies",nC,"vol",round(volC,4),"W tri",len(Wf),"dvol",svol(Cv,Cf)+svol(Wv,Wf)-svol(uv,uf),flush=True)
    keep=~oldf;usedr,RF=np.unique(f2[keep],return_inverse=True);RV=v2[usedr];RF=RF.reshape(-1,3)
    meshes=[(Wv,Wf),(np.vstack([RV,Cv]),np.vstack([RF,Cf+len(RV)]))]
    meshes=[(a,b.astype("u8")) for a,b in meshes]
    inbox_v=lambda V:(V[:,0]<COCKPIT_BOX["x_max"])&(V[:,2]>COCKPIT_BOX["z_min"])
    if pocket is not None:
        pb=np.array(pocket.bounding_box());lo,hi=pb[:3]-.2,pb[3:]+.2
        inbox_v=lambda V,f=inbox_v:f(V)|np.all((V>=lo)&(V<=hi),axis=1)
    np.savez(dst/"pre-pack.npz",v0=meshes[0][0],f0=meshes[0][1],v1=meshes[1][0],f1=meshes[1][1])
    bad=[];shared_float32(meshes,grid=2.**-16,bad=bad);bad=np.array(bad).reshape(-1,3)
    if len(bad):print("pre-pack flips",len(bad),"inbox",int(inbox_v(bad).sum()),"bbox",np.round(bad.min(0),3),np.round(bad.max(0),3),flush=True)
    meshes,repair=n2_pack_repair(meshes,inbox_v,rounds=6,cap=spec.get("repair_cap",.05));print("pack repair",repair,flush=True)
    packed,rounding=shared_float32(meshes,grid=2.**-16)
    from c3_audit import topo,weld
    rows=dict(g["slots"])
    for slot,((v6,ff),p) in zip(("1","2"),zip(meshes,packed)):
        st=topo(p,ff);mg=topo(*weld(p,ff))
        for mode,res in (("indexed",st),("merged",mg)):
            if any(res[k] for k in ("open","three","four","higher","duplicates","zero","bowties","crossings")):
                raise ValueError(("recolour topology",slot,mode,{k:res[k] for k in ("open","three","four","higher","duplicates","zero","bowties","crossings")}))
        rows[slot]=dict(native64=stored(dst/"parts"/f"Fuselage-{slot}-fs64.npz",v6,ff),
                        mesh=stored(dst/"parts"/f"Fuselage-{slot}.npz",p,ff.astype("i4")),
                        topology=st,triangles=len(ff),vol_mm3=svol(v6,ff),merged=mg)
    for slot in ("3","4"):
        for key in ("native64","mesh"):
            pth=Path(g["slots"][slot][key][0]);shutil.copyfile(pth,dst/"parts"/pth.name)
            rows[slot]=dict(rows[slot]);rows[slot][key]=ref(dst/"parts"/pth.name,g["slots"][slot][key][1])
    out=dict(g);out["slots"]=rows;out["source_fair"]=ref(src/"one-piece.json")
    out["cockpit_n4"]=dict(spec=spec,box=COCKPIT_BOX,tools=info,edges_z_x1_f2_a2_x3_a3=edges,rounding=rounding,
        pack_repair=repair,charcoal_bodies=nC,charcoal_mm3=volC,old_charcoal_mm3=svol(PV,PF),
        pocket=None if pocket is None else dict(bounds=pocket.bounding_box()))
    write(dst/"one-piece.json",out)
    print("RECOLOUR",tag,"charcoal bodies",nC,"vol",round(volC,4),"old",round(svol(PV,PF),4),flush=True)
    return out
