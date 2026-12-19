"""Re-index both real parked B catches on ONE host with both F9 units present.

Do not rotate just the leaf in the viewer: the fixed and released catches
receive the exact rigid difference of the two parked poses. Closed panel,
head, post, installed guide axis, F9 gear and the exterior remain registered.
COUPLED F9_DIRECTORY RUN40_BODY R|L EMPTY_DIRECTORY
"""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from b_installed_hinge import grid,paid_skin
from b_underbay_links import points
from f9_pair import Fixture,against,block,common,d,pinned,ref,rot,source_mesh,tf,tr,vol
from wb7_carriage import archive,put


def pose(z,dist,deg):
    p,u=map(np.asarray,(z["P"],z["u"]));return tr(-dist*u)@rot(p,u,deg)


def verts(m):return np.asarray(m.to_mesh64().vert_properties)[:,:3]
def at(v,M):return v@M[:3,:3].T+M[:3,3]
def members(m):return [v for v in m.decompose() if v.volume()>1e-8]


def brace(H,G,R,closed,opened,N):
    """Build a paid fixed strut from the COMMON bearing foot (not the moving
    catch) to real host material. Try distinct backed vertex pairs; decline
    a connection with no purchase rather than calling a floating guide fixed.
    """
    fixed=G^R;v=verts(fixed);vh=verts(H);K=cKDTree(vh)
    if common(fixed,H)>.10:return None,dict(initial_purchase=common(fixed,H),added=False)
    v=v[::max(1,len(v)//70)];dist,ii=K.query(v,k=5);ans=[]
    keep=set()
    for flat in np.argsort(dist.ravel()):
        i,j=np.unravel_index(flat,dist.shape);a,b=v[i],vh[ii[i,j]];cell=tuple(np.round(np.r_[a,b]/.38).astype(int))
        if cell in keep:continue
        keep.add(cell)
        if len(keep)>62:break
        rib=d.md.Manifold.batch_hull([block(a,[.88]*3),block(b,[.91]*3)])
        # Clear both leaf poses and preserve spring withdrawal space.
        omit=(G-R)+(R-G)+closed+opened
        crop=block((a+b)/2,np.abs(b-a)+1.85)
        n=omit^crop
        if not n.is_empty():rib-=n.minkowski_sum(block([0,0,0],[.32]*3))
        if not members(rib):continue
        if len(members(rib))!=1 or vol(rib-N)>1e-7:continue
        bond=[common(rib,h) for h in (H,fixed)]
        if min(bond)<=.10:continue
        ans.append((min(bond)-.05*dist[i,j],rib,bond))
        if min(bond)>.18:break
    if not ans:return None,dict(initial_purchase=common(fixed,H),added=False,failed_to_root=True)
    _,m,b=max(ans,key=lambda row:row[0])
    return m,dict(initial_purchase=common(fixed,H),added=True,purchases_mm3=b)


def run(root,verified,src,h,out):
    out.mkdir(exist_ok=False,parents=True);s=Fixture(root,verified,h);dd=grid(s,"whole")
    protected,nc=paid_skin(s);orig=pinned(ref(src/"fit.json"))
    if orig["inputs"]!=s.sources:raise ValueError("foreign B/W/skin register")
    rng=np.random.default_rng(42);opts={}
    for name,q in orig["panels"].items():
        L,G,R=[source_mesh(*q["files"][k]) for k in ("leaf","bearing","released")];z=q["metrics"]
        end=pose(z,z["D"],z["angle"]);inv=np.linalg.inv(end)
        leaf,guide=points(L,430,rng),points(G,205,rng)
        def distance(cost,val):return np.maximum(0.,cost-val)
        ranking=[]
        for delta in np.arange(-175.,180.,7.):
            for dx in (-2.0,-1.25,-.60,0.,.70,1.45,2.25):
                D=z["D"]+dx;angle=(z["angle"]+delta+180)%360-180
                if D<=z["lift"]+.27 or abs(angle)<8:continue
                T=pose(z,D,angle);A=T@inv;pk=at(leaf,T);gv=at(guide,A)
                gs=dd(gv,0);gd=dd(pk,0);inside=dd(gv,2);nd=dd(gv,3)
                pen=distance(.18,np.r_[gs,gd]); ex=distance(.12,inside)
                # The highest attained violation matters, not how empty
                # the rest of the plate is. Permit hidden machining only.
                floor=distance(.43,pk[:,2].min())
                blockload=0.
                for d0,a0 in ((.5*(D-z["lift"]),0),(D-z["lift"],0),(D-z["lift"],angle*.5),(D,angle)):
                    fg=dd(at(leaf,pose(z,d0,a0)),1)
                    blockload=max(blockload,distance(.16,fg.min()))
                rate=pen.max()+2*pen.mean()+ex.max()+2*floor+blockload+.35*max(0.,nd.min())+.004*abs(dx)
                ranking.append((rate,D,angle,T,A))
        candidates=[];seen=[]
        for rate,D,angle,T,A in sorted(ranking,key=lambda q:q[0]):
            if any(abs(a-angle)<13 and abs(b-D)<.99 for a,b in seen):continue
            seen.append((angle,D))
            if len(seen)>8:break
            g,r=tf(G,A),tf(R,A);open_=tf(L,T);park=[against(open_,gr) for gr in s.groups]
            guides=[against(g,gr) for gr in s.groups]
            phases=[*[(d0,0.) for d0 in np.linspace(0,D-z["lift"],7)],
                    *[(D-z["lift"],a) for a in np.linspace(0,angle,19)[1:]],
                    *[(d0,angle) for d0 in np.linspace(D-z["lift"],D,6)[1:]]]
            shapes=[tf(L,pose(z,ds,ang)) for ds,ang in phases]
            xs=[common(v,s.H) for v in shapes];ipro=int(np.argmax(xs))
            # A positive intersection LEFT in the protected stock at a
            # real configuration cannot be excused as a coarse sweep hull.
            bad=[protected(v^s.H) if size>1e-7 else 0. for v,size in zip(shapes,xs)]
            flight=[common(v,s.fl) for v in shapes];rel=[common(v,r) for v in shapes]
            closedoutside=vol(g-s.N)+vol(r-s.N)+vol(L-s.N)
            tests=[common(open_,g),common(tf(L,pose(z,D-.12,angle)),g),common(tf(L,pose(z,D-.12,angle)),r),
                   common(tf(L,pose(z,D+.12,angle)),g),*[common(tf(L,pose(z,D,angle+a)),g) for a in (-4,4)]]
            if max(tests[0],tests[2])>1e-7 or min(tests[1],*tests[3:])<.003:
                raise ValueError(("changed conjugate catch after rigid indexing",tests))
            ht=min(m.bounding_box()[2] for m in shapes);xsw=sum(x for vs in (park,guides) for _,x in vs)
            score=12*(max(flight)+max(rel)+max(bad)+xsw+closedoutside)+.15*max(xs)+2*max(0.,.4-ht)
            met=dict(original=z,draw_mm=D,park_deg=angle,from_closed=T,from_original_bearing=A,
                     park_W_B=park,fixed_W_B=guides,protected_peak_mm3=max(bad),protected_at=phases[int(np.argmax(bad))],
                     FL_peak_mm3=max(flight),release_peak_mm3=max(rel),root_initial=common(g,s.H),
                     host_peak_mm3=max(xs),host_peak_at=phases[ipro],floor_mm=ht,outside_mm3=closedoutside,
                     catch_witnesses=tests)
            candidates.append((score,met,L,g,r,open_,shapes))
        opts[name]=sorted(candidates,key=lambda row:row[0])[:4]
    best=None
    for F in opts["fore"]:
        for A in opts["aft"]:
            f,a=F[-1],A[-1]
            paths=[max(max(common(q,a[0]) for q in f),max(common(q,f[-1]) for q in a)),
                   max(max(common(q,f[0]) for q in a),max(common(q,a[-1]) for q in f))]
            cross=max(max(common(q,A[3]) for q in f),max(common(q,F[3]) for q in a),common(F[3],A[3]))
            score=F[0]+A[0]+12*(min(paths)+cross)
            if best is None or score<best[0]:best=score,F,A,paths,cross
    _,F,A,order,cross=best;host=s.H;data={};passed=min(order)<1e-7 and cross<1e-7
    for name,rec in (("fore",F),("aft",A)):
        _,z,L,G,R,pk,sweep=rec
        rib,back=brace(s.H,G,R,L,pk,s.N);z["brace"]=back
        if rib is not None:G+=rib;R+=rib
        z["root_purchase"]=common(G,s.H);z["released_host_raw_peak"]=max(common(v,R) for v in sweep)
        files={k:archive(out/(name+"-"+k+".npz"),v) for k,v in (("leaf",L),("bearing",G),("released",R))}
        data[name]=dict(metrics=z,files=files);host+=G
        passed=passed and z["root_purchase"]>=.095 and z["floor_mm"]>=.40 and max(z["released_host_raw_peak"],
            z["protected_peak_mm3"],z["FL_peak_mm3"],z["outside_mm3"],z["host_peak_mm3"])<1e-7 and min(
            gap for gap,_ in z["park_W_B"]+z["fixed_W_B"])>=.15
        print(f"B{h}/{name} captive park {z['draw_mm']:.4f} mm, {z['park_deg']:+.3f}°: root {z['root_purchase']:.5f}, "
              f"protected peak {z['protected_peak_mm3']:.6f} mm³ at {z['protected_at']}, "
              f"FL {z['FL_peak_mm3']:.6f}, parked gear {z['park_W_B']}; "
              f"NEGATIVE CONTROL OK lift caught/released {z['catch_witnesses'][1:3]}",flush=True)
    made=archive(out/"installed-common-host.npz",host);real=source_mesh(*made)
    for name,rec in (("fore",F),("aft",A)):
        data[name]["metrics"]["parked_on_assembled_host_mm3"]=common(rec[5],real)
        passed=passed and data[name]["metrics"]["parked_on_assembled_host_mm3"]<1e-7
    put(out/"fit.json",dict(source=ref(src/"fit.json"),inputs=s.sources,panels=data,common_host=made,
        paid_skin_control=nc,orders=order,other_guide_X=cross,sampled_pass=bool(passed),
        scope="One shared native host, reached catch, complementary W/B routes. No software-held panel. "
              "Positive overlaps are actual; no continuous-travel or structural/deposit acceptance."))
    return passed


if __name__=="__main__":
    sys.exit(0 if run(*(Path(v).resolve() for v in sys.argv[1:4]),sys.argv[4],Path(sys.argv[5]).resolve()) else 1)
