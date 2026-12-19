"""Recessed B hinge: draw the actual longitudinal pintle out with its leaf
before turning it. One captive square slide, one headed pintle. Both hinges
are fitted on one host with the current F9 W and B hardware installed.

python -B b_installed_hinge.py COUPLED F9_DIRECTORY R|L NEW_DIRECTORY
The distance grids rank fits only. Decisions use the original triangle solids.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from shapely import contains_xy
from shapely.geometry import Polygon

from b_underbay_links import points
from f9_pair import Fixture, against, block, bounds, common, d, read, ref, rot, sha, tf, tr, vol
from wb7_carriage import archive, put


X,Y,Z=np.eye(3)


def grid(s,internal=False):
    s.door_obstacles()
    o=np.array([87.,.05,3.] if internal else [94.,-1.,-.6])
    hi=np.array([124.,19.,23.] if internal else [119.,20.,17.]);dx=.17
    if internal=="whole":
        o=np.array([87.,-1.,-.6]);hi=np.array([124.,22.,23.])
    axis=[np.arange(l,h,dx) for l,h in zip(o,hi)]
    xx,yy=np.meshgrid(*axis[:2],indexing="ij")
    roi=block((hi+o)/2,hi-o)
    def voxel(m):
        occ=np.zeros((*xx.shape,len(axis[2])),bool);q=m^roi
        if q.is_empty():return occ
        l,h=bounds(q);ii=np.flatnonzero((axis[2]>=l[2])&(axis[2]<=h[2]))
        for iz in ii:
            for ring in q.slice(float(axis[2][iz])).to_polygons():
                if len(ring)<3:continue
                a,b=ring.min(0);A,B=ring.max(0)
                sl=np.s_[np.searchsorted(axis[0],a):np.searchsorted(axis[0],A,"right"),
                         np.searchsorted(axis[1],b):np.searchsorted(axis[1],B,"right")]
                occ[:,:,iz][sl]^=contains_xy(Polygon(ring),xx[sl],yy[sl])
        return occ
    def edt(b):return (dx*(ndimage.distance_transform_edt(~b)-ndimage.distance_transform_edt(b))).astype(np.float32)
    native=voxel(s.N);H=voxel(s.H);park=np.zeros_like(H)
    for group in s.groups:
        for m in group:park|=voxel(m)
    NI=edt(~native);skin=H&(NI<.84)
    V=[edt(park),edt(voxel(s.fl)|skin),NI,edt(H)]
    def dist(p,i):
        return ndimage.map_coordinates(V[i],((p-o)/dx).reshape(-1,3).T,
                         order=1,mode="constant",cval=-4.,prefilter=False).reshape(p.shape[:-1])
    return dist


def basis(a):
    a=np.asarray(a);return a/np.linalg.norm(a)


def hinge(S,params):
    P,u,D,ang=(np.array(q) for q in params);s=-basis(D);l=np.linalg.norm(D)
    e=basis(X-s*(X@s));v=np.cross(s,e);T=np.eye(4);T[:3,:3]=np.column_stack((e,v,s));T[:3,3]=P
    U=np.eye(4);U[:3,:3]=np.column_stack((basis(np.cross(u,Z)),np.cross(u,basis(np.cross(u,Z))),u));U[:3,3]=P
    def rail(b,h,w,t):return tf(block([0,0,(b+h)/2],[w,t,h-b]),T)
    def disc(a,b,r):
        return tf(d.md.Manifold.cylinder(b-a,r,r,64).translate([0,0,a]),U)
    # Separate, headed solid pintle with two outboard webs integral with
    # the native panel. Do not repair a disconnected pin by picking a piece.
    pin=disc(-1.41,1.41,.45)
    pts=[]
    for sg in (-1,1):
        E=P+1.15*sg*u
        found=None
        for dy in (0,-.25,-.50,-.80,-1.15,-1.5,-1.9,-2.25):
            x,y=E[:2]+[0,dy];hit=S.ray_cast([x,y,.0],[x,y,18.])
            if len(hit)<2:continue
            z=hit[-1].position[2]
            floor=hit[0].position[2]
            foot=block([x,y,z-.19],[.52,.62,.44])
            # Only intrude into the native panel from its INSIDE surface.
            if floor+.12>z-.41 or common(foot,S)<.028:continue
            found=(E,foot);break
        if found is None:return
        washer=disc(1.02 if sg>0 else -1.50,1.50 if sg>0 else -1.02,.92)
        link=d.md.Manifold.batch_hull([disc(1.04 if sg>0 else -1.48,1.48 if sg>0 else -1.04,.47),found[1]])
        pts.extend([washer,link])
    leaf=S+d.union([pin,*pts])
    ring=disc(-.65,.65,1.265)-disc(-.82,.82,.80)
    stem=rail(.87,2.50+l,.83,.94)
    # Closed lower shoulder under the guide, deployed upper head above it.
    car=(ring+stem+rail(.99,1.38,1.61,1.68)+rail(2.28+l,2.79+l,1.64,1.70))-disc(-.72,.72,.80)
    guide=rail(1.38,2.28,2.24,2.30)-rail(1.31,2.35,1.17,1.28)
    if any(len(d.bits(m))!=1 for m in (leaf,car,guide)):return
    def at(t):
        D0=min(t,1.)*D
        return tf(leaf,tr(D0)@rot(P,u,max(t-1.,0)*ang)),car.translate(D0)
    return at,guide,(pin,ring)


def paid_skin(s):
    """A hit Z can be machined iff Z + [-.75,.75]^3 stays inside N.

    Equivalently Z ⊆ N eroded by that SAME cube. This avoids applying a
    Minkowski sum to one nonconvex union of thirty near-coincident door
    sweeps per trial. Use on the actual solids, not the ranking grid.
    """
    half=.75;box=block([0,0,0],[2*half]*3)
    window=block([106.,10.,11.],[43.,40.,38.]);l,h=bounds(window)
    native=s.N^window
    safe=d.md.Manifold(native.minkowski_difference(box).to_mesh64())
    if safe.is_empty():raise ValueError("empty B hidden stock")
    # Positive-and-negative witnesses on the actual skin. A zero from an
    # absent source or a huge, misplaced relief pocket is not a pass.
    hit=s.N.ray_cast([105.,7.,-4.],[105.,7.,28.])
    if not hit:raise ValueError("no native material for B erosion control")
    q=np.array(hit[0].position);ctrl=[]
    for z in (.14,.32,1.95):
        probe=block(q+z*Z,[.20,.22,.24])
        a=vol(probe.minkowski_sum(box)-s.N);b=vol(probe-safe)
        if (a<1.e-8)!=(b<1.e-8):raise ValueError(("protected stock predicate changed",a,b))
        ctrl.append([a,b])
    if max(z[1] for z in ctrl)<.003 or min(z[0] for z in ctrl)>1.e-8:
        raise ValueError(("skin controls do not discriminate",ctrl))
    print(f"NEGATIVE CONTROL OK B{s.h} same protected 0.75-mm cube: shallow cut fails {ctrl[0]}, deep clears {ctrl[-1]}",flush=True)
    def failed(m):
        if m.is_empty():return 0.
        a,b=bounds(m)
        if np.any(a<l+half) or np.any(b>h-half):raise ValueError(("B cut crosses local erosion window",a,b))
        return vol(m-safe)
    return failed,ctrl


def search(s,dist,n,seed,skin_check):
    rng=np.random.default_rng(seed);S=s.sheets[n];pc=points(S,240,rng)
    lo,hi=bounds(S);xp=(lo[0]+hi[0])/2;prev=read(Path(s.sources["body"][0]).parents[2]/("concealed-"+s.h)/"pivot.json")["native"][n]
    Pold=np.array(prev["p"]);scan=[]
    # A virtual centre is only a target for the *sheet* displacement. No
    # force can act there. For each draw D, solve (I-R)(P-Pvirtual)=-D⊥.
    for i in range(11000):
        u=basis([1,rng.uniform(-.082,.054),rng.uniform(-.045,.095)])
        e=basis(Y-u*(Y@u));z=np.cross(u,e)
        a=rng.uniform(100.,177.);b=np.radians(a);cs,sn=np.cos(b),np.sin(b)
        pv=Pold+e*rng.uniform(-.54,.53)+z*rng.uniform(-.45,.49)
        dep=rng.uniform(.85,3.8);out=rng.uniform(-.36,2.6);dd=dep*z-out*e
        off=np.linalg.solve([[1-cs,sn],[-sn,1-cs]],[dd@e,dd@z])
        P=pv+off[0]*e+off[1]*z
        # Place the short real pin anywhere on that axis under its sheet.
        P+=u*((rng.uniform(lo[0]+.68,hi[0]-.68)-P[0])/u[0])
        D=-dd+u*rng.uniform(-.30,.04)*(1 if n=="fore" else -1)
        s1=-basis(D);L=np.linalg.norm(D)
        eyeballs=P+np.outer(np.linspace(-1.3,1.3,5),u)
        guide=P+np.outer([1.51,2.12],s1)
        pole=P+np.outer([.97,1.32,2.26+L,2.60+L],s1)
        # Candidate radii are real; these EDT margins and sample counts
        # merely decide which candidates to fabricate for a Boolean test.
        inside=min(dist(eyeballs,2).min()-.97,dist(guide,2).min()-.98,dist(pole,2).min()-.68)
        gear=min(dist(guide,0).min()-1.09,dist(eyeballs+D,0).min()-1.04,dist(pole+D,0).min()-.78)
        if min(inside,gear)<-.56 and len(scan)>30:continue
        vals=[];floor=20
        for t in (0,.5,1.,1.18,1.37,1.57,1.78,2.):
            v=min(1.,t)*D
            M=rot(P,u,max(t-1,0.)*a)
            pp=pc@M[:3,:3].T+M[:3,3]+v
            floor=min(floor,pp[:,2].min())
            gg=dist(pp,0 if t==2 else 1).min()
            vals.append(gg-(.19 if t>0 else .03))
        grade=3*max(0.,-inside)+4*max(0.,.21-gear)+5*max(0.,.45-floor)+4*max(0.,-min(vals))
        scan.append((grade+.001*L,(P,u,D,a)))
    rows=[];sites=set()
    for _,z in sorted(scan,key=lambda k:k[0]):
        P,u,D,a=z;k=tuple(np.round(np.r_[P,D],1))
        if k in sites:continue
        trial=hinge(S,z)
        if not trial:continue
        sites.add(k);at,G,marks=trial;tt=np.unique(np.r_[np.linspace(0,1,7),np.linspace(1,2,26)])
        forms=[at(t) for t in tt]
        peak=max(max(common(A,B),common(A,G),common(B,G)) for A,B in forms)
        parts=[A+B for A,B in forms];outside=vol(parts[0]-s.N)+vol(G-s.N)
        st=[against(G,g) for g in s.groups];pk=[against(parts[-1],g) for g in s.groups]
        flight=max(common(m,s.fl) for m in parts);fg=min(m.min_gap(s.fl,.20) for m in parts)
        floor=min(bounds(m)[0,2] for m in parts)
        cuts=[m^s.H for m in parts]
        actual=max(map(vol,cuts))
        # The maximum has exactly the same zero predicate as the union.
        # The reported volume is now a PEAK removed protected volume, not
        # the volume of the expanded sweep outside the OML.
        skin=max(map(skin_check,cuts))
        rank=20*(peak+outside+flight+skin)+sum(20*x+max(0.,.15-g) for g,x in pk+st)+max(0.,.4-floor)+max(0.,.15-fg)
        rows.append((rank,z,trial,dict(self_X=peak,outside_closed=outside,guide_W_B=st,park_W_B=pk,
                    flight_X=flight,flight_gap=fg,table=floor,host_X=actual,protected_cut_peak=skin,
                    guide_purchase=common(G,s.H))))
        print(f"B{s.h} {n} real hinge {len(rows):2d}: self {peak:.5f}, protected {skin:.5f}, FLIGHT {flight:.5f} mm³",flush=True)
        if len(rows)>=12:break
    if not rows:raise ValueError((n,"no connected full hinge",len(scan),list(sites)[:2]))
    return sorted(rows,key=lambda a:a[0])[:5]


def run(root,verified,h,out):
    out.mkdir(exist_ok=False,parents=True);s=Fixture(root,verified,h);dist=grid(s)
    sc,skin_ctl=paid_skin(s)
    opts={n:search(s,dist,n,i,sc) for i,n in ((5253,"fore"),(6205,"aft"))}
    pairs=[]
    seq={}
    for n,v in opts.items():
        print("B",h,n,"best physical hinge/guide on installed gear",v[0][3],flush=True)
        for i,k in enumerate(v):seq[n,i]=[d.md.Manifold(d.union(k[2][0](t)).to_mesh64()) for t in np.linspace(0,2,43)]
    for i,f in enumerate(opts["fore"]):
        for j,a in enumerate(opts["aft"]):
            F,A=seq["fore",i],seq["aft",j]
            order=[max(max(common(q,A[0]) for q in F),max(common(q,F[-1]) for q in A)),
                   max(max(common(q,F[0]) for q in A),max(common(q,A[-1]) for q in F))]
            cross=max(max(common(q,a[2][1]) for q in F),max(common(q,f[2][1]) for q in A))
            pairs.append((f[0]+a[0]+20*(min(order)+cross),f,a,order,cross))
    _,f,a,order,cross=min(pairs,key=lambda q:q[0]);rec={}
    for name,q in (("fore",f),("aft",a)):
        _,z,(at,G,(pin,ring)),v=q
        if v["protected_cut_peak"]<=1.e-7:
            # Retain the original guarded-volume check for a finalist that
            # does not already fail this gate. A changed objective cannot
            # promote a numerically marginal protected cut to a passing one.
            B=block([0,0,0],[1.50]*3);raw=[]
            for t in np.unique(np.r_[np.linspace(0,1,7),np.linspace(1,2,26)]):
                cut=d.union(at(t))^s.H
                if vol(cut)>1.e-8:raw.append(vol(cut.minkowski_sum(B)-s.N))
            v["legacy_expanded_escape_mm3"]=max(raw,default=0.)
            if v["legacy_expanded_escape_mm3"]>1.e-7:raise ValueError(("B protected film near threshold",h,name,v))
        leaf,car=at(0.);receipts={k:archive(out/(name+"-"+k+".npz"),m) for k,m in
                                    (("leaf",leaf),("carriage",car),("guide",G))}
        # T-head must not leave the guide in *either* direction; pintle
        # must not leave the carriage axially. All three are solid faults.
        P,u,D,ang=z;s1=-basis(D)
        ctl=[common(car.translate(.23*s1),G),common(car.translate(D-.23*s1),G),
             common(leaf.translate(.61*u),ring)]
        if min(ctl)<.015:raise ValueError(("uncaptured",name,ctl))
        print(f"NEGATIVE CONTROL OK B{h} {name} trapped slide both ends and axial pintle: {ctl} mm³",flush=True)
        rec[name]=dict(parameters=z,metrics=v,owners=receipts,capture_controls=ctl)
    put(out/"hinges.json",dict(inputs=s.sources,panels=rec,orders=order,other_guide_X=cross,skin_controls=skin_ctl,
            scope="Two complete pintles/carriages on one F9 host. Search at nominal strokes, not a held-open, traffic or strength acceptance."))
    return min(order)+cross+f[0]+a[0]<1e-7


def postfit(root,verified,h,out,inward=False):
    """Draw and turn on ONE spindle, on each sheet. Include the open
    pocket, actual releasable finger, and rooted collar in the selection;
    a free end pose, or a guide copied from the other hand, is not a hold.
    """
    from f9_pair import pinned,source_mesh
    out.mkdir(exist_ok=False,parents=True);s=Fixture(root,verified,h);dd=grid(s,inward);protected,ctl=paid_skin(s)
    sign=1 if inward else -1
    prior=ref(root/"post43"/h/"result.json");base=pinned(prior)["panels"]
    rng=np.random.default_rng(34915);options={}
    for name in ("fore","aft"):
        S=s.sheets[name];pts=points(S,100,rng);low,hi=bounds(S);cent=(low+hi)/2
        # Independent fore/aft pivots on the *same* body host. The guides
        # may be offset inward above the native sheet but cannot cut skin.
        vals=[];last=base[name];x0=np.array(last["params"])
        def materials(x,y,u,rise,drop):
            hits=S.ray_cast([x,y,.0],[x,y,18.])
            if len(hits)<2:return
            P=np.array(hits[-1].position)
            e=basis(X-u*u[0]);f=np.cross(u,e)
            T=np.eye(4);T[:3,:3]=np.column_stack([e,f,u]);T[:3,3]=P
            return P,e,f,T
        def rank(v):
            x,y,kx,ky,e,d0,ang=v;u=basis([kx,ky,1.]);a=materials(x,y,u,e,d0)
            if not a:return 300.
            P,i,j,T=a
            # The lug is deliberately not allowed to thin the shaft to
            # clear adjacent gear. The full cylindrical owner comes next.
            rr=np.linspace(0,2*np.pi,8,endpoint=False);rad=np.cos(rr)[:,None]*i+np.sin(rr)[:,None]*j
            ring=lambda z,r:P+u*z+r*rad
            sleeve=np.vstack([ring(z,1.23) for z in (e,e+.82)])
            if inward and e-d0<.50:return 200.
            post=np.vstack([ring(z,.45) for z in np.linspace(sign*d0,e+.80,8)]+[ring(e+1.06+(d0 if inward else 0.),1.02)])
            top=np.vstack([ring(e+d0+1.06,1.02),sleeve,post])
            gr=dd(np.vstack([sleeve,post]),0).min();inside=dd(top,2).min();floor=99.;ob=99.
            for f0 in (0.,.16,.65,1.,1.16,1.36,1.57,1.77,2.0):
                T=tr(sign*min(f0,1)*d0*u)@rot(P,u,max(0.,f0-1)*ang)
                pf=pts@T[:3,:3].T+T[:3,3];floor=min(floor,pf[:,2].min())
                gg=dd(pf,0 if f0==2. else 1).min();ob=min(ob,gg)
            return 3*max(0.,.24-ob)+3*max(0.,.26-gr)+4*max(0.,.11-inside)+4*max(0.,.48-floor)
        lim=np.array([[low[0]+.10,hi[0]-.10],[max(low[1]+.1,5.3),hi[1]-.1],[-.65,.65],[-.63,.32],
                      [.25,5.3],[.85,3.55],[-225,225]])
        if inward:
            lim[1]=[low[1]+.14,hi[1]-.14]
            lim[2:4]=[[-.71,.66],[-.92,.17]]
            lim[4:6]=[[2.04,5.7],[.67,2.55]]
        samples=9000 if inward else 5100
        for it in range(samples):
            if it==0:v=x0.copy()
            elif it%5==1 or not vals:
                v=rng.uniform(*lim.T);v[6]=rng.choice((-1,1))*rng.uniform(82,211)
                if it%3 and not inward:v[1]=rng.uniform(hi[1]-1.70,hi[1]-.20)
            else:
                scale=.33+.75*(1.-it/samples);v=vals[rng.integers(len(vals))][1]+rng.normal(size=7)*[.64,.37,.11,.08,.51,.28,13.]*scale
                v=np.clip(v,*lim.T)
            if abs(v[-1])<55:continue
            score=rank(v)
            if score>60. or (len(vals)>=18 and score>=vals[-1][0]):continue
            if any(np.linalg.norm((v-w)/[.7,.3,.2,.17,.55,.3,13.])<.9 for _,w in vals):continue
            vals.append((score,v));vals.sort(key=lambda t:t[0]);vals=vals[:18]
        cases=[]
        for _,v in vals[:12]:
            x,y,kx,ky,e,drop,ang=v;u=basis([kx,ky,1.]);P,i,j,T=materials(x,y,u,e,drop)
            def cyl(lo,hi,rad):return tf(d.md.Manifold.cylinder(hi-lo,rad,rad,64).translate([0,0,lo]),T)
            def at(amount,turn):return tr(sign*amount*u)@rot(P,u,turn)
            # Inclined pin has an inside-only drafted foot, no hole in the
            # original leaf and no projecting flange at its outer surface.
            head=e+(0 if inward else drop)
            post=cyl(-.30,head+1.32,.45)
            cap=cyl(head+.82,head+1.32,1.02)
            stem=(post+cap)^s.N;leaf=S+stem
            if len(d.bits(leaf))!=1 or common(S,stem)<.035 or vol(cap-s.N)>1e-8:continue
            sleeve=cyl(e,e+.82,1.23)-cyl(e-.2,e+1.02,.71)
            if vol(sleeve-s.N)>1e-7:continue
            C=P+u*(e+.40);surf=d.vv(s.H^block(C,[12.,12.,12.]))
            feet=[]
            if common(sleeve,s.H)>.095:feet.append((0.,sleeve))
            for q in surf[np.argsort(np.linalg.norm(surf-C,axis=1))[:99:3]]:
                delta=q-C;delta-=u*(delta@u)
                if np.linalg.norm(delta)<.25:continue
                b=C+1.05*basis(delta);foot=d.md.Manifold.batch_hull([block(b,[.68]*3),block(q,[.77]*3)])-cyl(-.40,e+drop+2.,1.04)
                G=foot+sleeve
                if len(d.bits(G))!=1 or min(common(foot,s.H),common(foot,sleeve))<.035 or vol(G-s.N)>1e-7:continue
                feet.append((max(0,.19-dd(np.array([b,q,(b+q)/2]),0).min()),G))
            if not feet:continue
            G=min(feet,key=lambda x:x[0])[1];ts=np.unique(np.r_[np.linspace(0,1,7),np.linspace(1,2,29)])
            seq=[tf(leaf,at(min(1.,t)*drop,max(0.,t-1)*ang)) for t in ts]
            loc=max(protected(q^s.H) for q in seq);fx=max(common(q,s.fl) for q in seq)
            pk=[against(seq[-1],gg) for gg in s.groups];gg=[against(G,gr) for gr in s.groups]
            sc=25*(loc+fx)+sum(20*x+max(0,.18-g) for g,x in pk+gg)
            cases.append((sc,v.copy(),P,u,T,G,leaf,loc,fx,pk,gg))
        if not cases:raise ValueError((h,name,"no real rooted post in candidates",len(vals)))
        options[name]=[]
        for _,v,P,u,T,G,leaf,loc,fx,pk,gg in sorted(cases,key=lambda z:z[0])[:3]:
            x,y,kx,ky,e,drop,ang=v;best=[]
            def at(amount,turn):return tr(sign*amount*u)@rot(P,u,turn)
            ended=at(drop,ang);I=np.linalg.inv(ended);zc=e+1.06+(drop if inward else 0.)
            def brake(clock):
                B=T@rot([0,0,0],Z,clock)
                def land(x,y,z,sz):return tf(block([x,y,zc-sign*z],sz),B)
                lug=land(1.09,0,0,[.90,.72,.48]);L=leaf+tf(lug,I)
                # Positive close-sided radial pocket. Its bottom is flush
                # with the bottom of the lug. Two cheeks resist rotation;
                # the spring nose rests ON, not through, the moving lug.
                floor=land(1.43,0,-.50,[1.15,1.88,.52])
                cheeks=d.union([land(1.40,sg*.63,-.02,[.95,.54,.67]) for sg in (-1,1)])
                # A continuous tangential cantilever along an arc round
                # the fixed guide, deflected outward for manual release.
                R=1.94;length=3.65
                def arc(t):return B@rot([0,0,0],Z,(t-1)*length/R*180/np.pi)@np.linalg.inv(B)
                foot=tf(land(1.48,0,-.20,[1.20,.67,1.30]),arc(0))
                def arm(stroke):
                    ring=[tf(land(R+stroke*t*t*(3.-t)/2,0,.49,[.46,.11,.50]),arc(t)) for t in np.linspace(0,1,21)]
                    return d.union([d.md.Manifold.batch_hull([a,b]) for a,b in zip(ring,ring[1:])]+[
                              land(1.64+stroke,0,.46,[.86,.75,.44])])
                keep=tf(d.md.Manifold.cylinder(drop+2.,1.06,1.06,64).translate([0,0,e+.80]),T)
                # Inside parking moves the lug *up* into a roof. Its two
                # cheeks and the spring foot need real pillars all the way
                # back to the sleeve. Do not ground them at the old height.
                rises=[]
                if inward:
                    # The former pillar directly below the roof ran
                    # THROUGH the parked lug (X .173357 mm³). Support the
                    # OUTER edge of the roof and the spring foot instead.
                    # 1.82 mm inner radius vs sqrt(1.54²+.36²)=1.582.
                    # Only the bottom bracket reaches back across this
                    # radius, below the lowest lug during the draw.
                    z0=zc-(e+.38)
                    bracket=land(1.64,0,z0,[1.34,.62,.48])
                    heel=land(2.07,0,z0,[.50,.62,.48])
                    posttop=land(2.07,0,-.52,[.50,.62,.49])
                    column=d.md.Manifold.batch_hull([heel,posttop])
                    rises.extend([bracket,column,tf(bracket,arc(0)),tf(column,arc(0))])
                stat=G+(d.union([floor,cheeks,foot,*rises])-keep)
                withdrawal=.56 if inward else .42
                fix=stat+arm(0);released=stat+arm(withdrawal)
                if any(len(d.bits(m))!=1 for m in (fix,released,L)):return
                pg=[against(m,g) for m in (fix,tf(L,ended)) for g in s.groups]
                hold=[common(tf(L,at(drop-.12,ang)),k) for k in (fix,released)]
                walls=[common(tf(L,at(drop,ang+t)),fix) for t in (-4.,4.)]
                floorX=common(tf(L,at(drop+.12,ang)),fix);seated=common(tf(L,ended),fix)
                desired=hold[0]>.003 and hold[1]<1e-7 and min(walls+[floorX])>.01 and seated<1e-7
                price=sum(15*x+max(0,.15-g) for g,x in pg)+18*(vol(fix-s.N)+vol(L-s.N)+seated)+(.8 if not desired else 0)
                return price,L,fix,released,dict(phase=clock,stroke=withdrawal,beam_length=length,calculated_strain=1.5*.46*withdrawal/length**2,
                      lift_intact_released_mm3=hold,turn_escape_mm3=walls,axial_escape_mm3=floorX,seated_X=seated,
                      operative_hold=desired,gear=pg)
            for deg in np.arange(0.,360.,30.):
                q=brake(deg)
                if q is not None:best.append(q)
            if not best:continue
            sc,L,fix,released,hold=min(best,key=lambda q:q[0])
            # Draw short of the end pocket, turn, then lower to the seat.
            # A swivel drawn straight to full travel cannot pass its cheeks.
            path=[at(a,0.) for a in np.linspace(0,drop-.64,13)]+[at(drop-.64,b) for b in np.linspace(0,ang,59)]+[
                      at(dp,ang) for dp in np.linspace(drop-.64,drop,16)]
            forms=[tf(L,m) for m in path];cx=max(protected(m^s.H) for m in forms)
            sx=max(common(m,released) for m in forms);fg=min(m.min_gap(s.fl,.21) for m in forms)
            fx=max(common(m,s.fl) for m in forms);floor=min(bounds(m)[0,2] for m in forms)
            price=sc+20*(cx+sx+fx)+max(0.,.15-fg)+max(0.,.40-floor)
            options[name].append((price,L,fix,released,forms,dict(parameters=v,axis=P,direction=u,hold=hold,
                                  protected_peak_X=cx,released_operation_X=sx,flight_X=fx,flight_gap=fg,table=floor,
                                  actual_fixed_purchase_mm3=common(fix,s.H),shaft_bore_radial_gap=.26,guide_inscribed_wall=1.23*np.cos(np.pi/64)-.71)))
        if not options[name]:raise ValueError((h,name,"all fitted solid brakes disconnected",len(cases)))
    combinations=[]
    for F in options["fore"]:
        for A in options["aft"]:
            f,a=F[4],A[4]
            orders=[max(max(common(q,a[0]) for q in f),max(common(q,f[-1]) for q in a)),max(max(common(q,f[0]) for q in a),max(common(q,a[-1]) for q in f))]
            cross=max(max(common(m,A[2]) for m in f),max(common(m,F[2]) for m in a))
            combinations.append((F[0]+A[0]+20*(min(orders)+cross),F,A,orders,cross))
    _,F,A,orders,cross=min(combinations,key=lambda q:q[0]);pan={}
    host=s.H+F[2]+A[2];full=archive(out/"shared-host.npz",host);frame=source_mesh(*full)
    for name,c in (("fore",F),("aft",A)):
        L,fix,released,forms,m=c[1:];m["parked_shared_host_X"]=common(forms[-1],frame)
        # A misregistered lowered leaf at the terminal must collide with
        # the grounded stop on this exact leaf, not a surrogate cube.
        u=np.asarray(m["direction"]);pg0=common(forms[-1],fix)
        off=common(forms[-1].translate(sign*.28*u),fix)
        if off<=pg0+.018:raise ValueError(("end-cap control insensitive",h,name,pg0,off))
        print(f"NEGATIVE CONTROL OK B{h} {name} through-stop: seat {pg0:.6g}, overdraw {off:.6g} mm³",flush=True)
        print(f"B{h} {name} captive post: {m}",flush=True)
        pan[name]=dict(metrics=m,misregistered_end_control_X=off,assets={k:archive(out/(name+"-"+k+".npz"),t) for k,t in
                  (("leaf",L),("bearing",fix),("released",released))})
    put(out/"fit.json",dict(inputs=s.sources,seed=prior,panels=pan,orders=orders,foreign_guide_X=cross,common_host=full,skin_controls=ctl,
            operation="lift inward then turn" if inward else "draw outward then turn",
            scope="Two complete opening posts, rooted ears, spring heads and pockets, including the other parked leaf and both F9 units. "
                  "No manufacturing or load credit for a colliding guide, closed skin, or unproved release."))
    return False


def reindex(root,verified,h,out):
    """Keep both actual bayonet brakes; clock the grounded guide and change
    the length of the *solid* post. This moves the open sheet relative to
    the caught lug without moving the fixed end of the hold with the sheet.
    Nominal ranking only; all finalists use both installed gear units.
    """
    from f9_pair import pinned,source_mesh
    out.mkdir(exist_ok=False,parents=True);s=Fixture(root,verified,h);dd=grid(s,"whole")
    protected,ctrl=paid_skin(s)
    src=ref(verified/("body-captive-post-"+h)/"fit.json");old=pinned(src)
    # These two original outward-draw records predate the inward comparator
    # and its operation tag. Admit *only* their exact bytes. Also rebuild
    # each original post below, to check its material and travel sign.
    legacy={"R":"7e4ccc7b08711bf4c0a70db8585be7afd1af3c193e0364c84e932520f9f49ee1",
            "L":"c088cc03a8ec6ebc47deb0a062633485a4bd298d045f740c375c2b6a4af17ce4"}
    outward=(old.get("operation")=="draw outward then turn" or
             ("operation" not in old and src[1]==legacy[h]))
    if s.sources!=old["inputs"] or not outward:raise ValueError("foreign host or pair")
    rng=np.random.default_rng(358013);byname={}
    def apply(p,T):return p@T[:3,:3].T+T[:3,3]
    def dense(m):return d.md.Manifold(m.to_mesh64())
    def scale(p,q):return vol(p-q)+vol(q-p)
    for name in ("fore","aft"):
        r=old["panels"][name];z=r["metrics"];orig=r["assets"]
        S=s.sheets[name];P,u=(np.array(z[k]) for k in ("axis","direction"))
        v0=z["parameters"];e0,D0,a0=v0[4:];phase=z["hold"]["phase"]
        if not z["hold"]["operative_hold"]:raise ValueError("no loaded reference catch")
        A0,G0,R0=(source_mesh(*orig[k]) for k in ("leaf","bearing","released"))
        e=basis(X-u*u[0]);f=np.cross(u,e);U=np.eye(4);U[:3,:3]=np.column_stack([e,f,u]);U[:3,3]=P
        axis=lambda deg:rot(P,u,deg)
        place=lambda d0,theta:tr(-d0*u)@axis(theta)
        def cyl(lo,hi,r):return tf(d.md.Manifold.cylinder(hi-lo,r,r,64).translate([0,0,lo]),U)
        lug=tf(block([1.09,0.,e0+1.06],[.90,.72,.48]),U@rot([0,0,0],Z,phase))
        # Retain the actual arrested head, including the .04-mm high end
        # of the central post on the two legacy prints. The newly machined
        # straight leg joins it below the head. Moving the original head
        # AND the pocket in their seated coordinates preserves matings,
        # not just the drawing of a nominal cylinder and a separate lug.
        head0=dense((A0-S).trim_by_plane(u,float(P@u+e0+D0+.40)))
        if len(d.bits(head0))!=1:raise ValueError(("unowned original post head",name))
        def moving(eg,dp,theta,beta):
            high=eg+dp
            shaft=cyl(-.30,high+.70,.45)
            F=tr((eg-e0)*u)@axis(beta)
            head=tf(head0,np.linalg.inv(place(dp,theta))@F@place(D0,a0))
            return S+(shaft^s.N)+head
        Aold=moving(e0,D0,a0,0.)
        if scale(Aold,A0)>1e-7:raise ValueError(("old headed post does not reproduce",name,scale(Aold,A0)))
        print(f"B{h}/{name} registered full post: symmetric difference {scale(Aold,A0):.3g} mm³",flush=True)
        # A small inset in the fixed socket can disappear in a vertex
        # cloud. The reference pose/retainer control above and the final
        # B-rep checks below always use the whole actual solid.
        pc=points(S,125,rng);gc=points(G0,145,rng);lc=points(lug,35,rng)
        circle=np.array([np.cos(t)*e+np.sin(t)*f for t in np.arange(0.,2*np.pi,np.pi/6)])
        def radial(offsets,r):
            return (P+np.asarray(offsets)[:,None,None]*u+r*circle).reshape(-1,3)
        def fast(q):
            eg,dp,theta,beta,lift=q
            if dp<lift+.14 or eg<.36:return 600.
            B=tr((eg-e0)*u)@axis(beta);gu=apply(gc,B)
            D=place(dp,theta);end=apply(pc,D);fixed=dd(gu,0).min()
            internal=min(dd(gu,2).min(),dd(radial([eg+dp+.82,eg+dp+1.32],1.02),2).min())
            cap=radial([eg+.82,eg+1.32],1.02);shaft=radial(np.linspace(-dp,eg+.82,6),.45)
            gp=min(dd(end,0).min(),dd(cap,0).min(),dd(shaft,0).min(),dd(apply(lc,B),0).min())
            table=end[:,2].min(); transit=.6
            for k in (.16,.35,.55,.72,.88,1.):
                T=place(dp-lift,k*theta);coords=apply(pc,T);table=min(table,coords[:,2].min())
                transit=min(transit,dd(coords,1).min())
            # The paid lower/closed gap applies on the exact swept surface;
            # these distance cells cannot approve a contact or fund a cut.
            return (4.8*max(0.,.26-fixed)+4.8*max(0.,.26-gp)+
                    4*max(0.,.21-transit)+4*max(0.,.14-internal)+3.*max(0.,.47-table))
        options=[]
        limits=np.array([[.46,5.25],[.95,4.90],[-255.,255.],[-180.,180.],[.65,1.36]])
        for it in range(6000):
            if it==0:q=np.array([e0,D0,a0,0.,.67])
            elif it%3==0 or not options:
                q=rng.uniform(*limits.T);q[2]=rng.choice((-1,1))*rng.uniform(78.,245.)
            else:
                q=options[int(rng.integers(len(options)))][1]+rng.normal(size=5)*[.56,.54,16.,42.,.17]
                q=np.clip(q,*limits.T)
            if abs(q[2])<55. or q[1]<q[4]+.14:continue
            cost=fast(q)
            if len(options)>=18 and cost>=options[-1][0]:continue
            if any(np.linalg.norm((q-r)/[.42,.42,12.,24.,.25])<.9 for _,r in options):continue
            options.append((cost,q));options.sort(key=lambda t:t[0]);options=options[:18]
        # Include the unchanged post as an independent control/comparator.
        options.append((fast([e0,D0,a0,0.,.64]),np.array([e0,D0,a0,0.,.64])))
        chosen=[];basefault=None
        for rank,q in options:
            eg,dp,theta,beta,lift=map(float,q);Tx=tr((eg-e0)*u)@axis(beta)
            A=dense(moving(eg,dp,theta,beta));G=dense(tf(G0,Tx));R0n=dense(tf(R0,Tx))
            receipts={"sheet_purchase":common(S,cyl(-.30,eg+dp+.82,.45)),
                     "root_purchase":common(G,s.H),"guide_outside":vol(G-s.N),"closed_outside":vol(A-s.N)}
            if len(d.bits(A))!=1 or len(d.bits(G))!=1 or len(d.bits(R0n))!=1:continue
            park=tf(A,place(dp,theta))
            pa=[against(park,g) for g in s.groups];held=[against(G,g) for g in s.groups]
            tests={"seated":common(park,G),"lift_latched":common(tf(A,place(dp-.12,theta)),G),
                   "lift_released":common(tf(A,place(dp-.12,theta)),R0n),
                   "roll_stops":[common(tf(A,place(dp,theta+t)),G) for t in (-4.,4.)],
                   "floor_stop":common(tf(A,place(dp+.12,theta)),G)}
            course=[place(v,0.) for v in np.linspace(0,dp-lift,9)]+[place(dp-lift,v) for v in np.linspace(0,theta,51)[1:]]+[
                place(v,theta) for v in np.linspace(dp-lift,dp,13)[1:]]
            seq=[tf(A,T) for T in course]
            sx=max(common(v,R0n) for v in seq);fx=max(common(v,s.fl) for v in seq)
            skin=max(protected(v^s.H) for v in seq);height=min(bounds(v)[0,2] for v in seq)
            dk=[common(v,s.H) for v in seq];fg=min(v.min_gap(s.fl,.22) for v in seq)
            work=(tests["seated"]<1e-7 and tests["lift_latched"]>.003 and tests["lift_released"]<1e-7
                  and min(tests["roll_stops"]+[tests["floor_stop"]])>.01)
            price=(22*(sx+fx+skin+sum(v[1] for v in pa+held)+receipts["guide_outside"]+receipts["closed_outside"])+
                   sum(max(0.,.15-v[0]) for v in pa+held)+max(0.,.40-height)+max(0.,.15-fg)+
                   20*max(0.,.095-receipts["root_purchase"])+(3. if not work else 0.))
            mt=dict(parameters=q,release_X=sx,flight_gear_X=fx,flight_gap=fg,protected_X=skin,whole_host_X=max(dk),
                    parked_host_X=dk[-1],guide_W_B=held,park_W_B=pa,hold=tests,operative_hold=work,
                    floor=height,**receipts)
            if abs(dp-D0)+abs(eg-e0)+abs(theta-a0)+abs(beta)<1e-8:basefault=mt
            chosen.append((price,mt,A,G,R0n,seq))
        if basefault is None or max(basefault["protected_X"],basefault["parked_host_X"])<.05:
            raise ValueError(("insensitive original course",name,basefault))
        print(f"NEGATIVE CONTROL OK B{h}/{name} restored short post and clock: protected "
              f"{basefault['protected_X']:.6f}, parked host {basefault['parked_host_X']:.6f} mm³",flush=True)
        byname[name]=sorted(chosen,key=lambda z:z[0])[:5]
    best=None
    for a in byname["fore"]:
        for b in byname["aft"]:
            F,A=a[-1],b[-1]
            orders=[max(max(common(q,A[0]) for q in F),max(common(q,F[-1]) for q in A)),
                    max(max(common(q,F[0]) for q in A),max(common(q,A[-1]) for q in F))]
            cross=max(max(common(m,b[3]) for m in F),max(common(m,a[3]) for m in A),common(a[3],b[3]))
            zz=a[0]+b[0]+22*(min(orders)+cross)
            if best is None or zz<best[0]:best=zz,a,b,orders,cross
    _,f,a,orders,cross=best;host=archive(out/"both-fixed.npz",s.H+f[3]+a[3]);real=source_mesh(*host)
    results={};good=min(orders)<1e-7 and cross<1e-7
    for name,q in (("fore",f),("aft",a)):
        _,stats,A,G,R,seq=q
        stats.update(parked_common_X=common(seq[-1],real),stroke_geometry="outward draw, turn, lower into original trapped brake")
        parts={k:archive(out/(name+"-"+k+".npz"),v) for k,v in (("leaf",A),("guide",G),("released",R))}
        results[name]=dict(metrics=stats,parts=parts)
        good=good and stats["operative_hold"] and min(z[0] for z in stats["park_W_B"]+stats["guide_W_B"])>=.15 and (
                   max(stats[k] for k in ("release_X","flight_gear_X","protected_X","parked_common_X","guide_outside","closed_outside"))<1e-7
                   and stats["floor"]>=.40 and stats["root_purchase"]>=.095 and stats["flight_gap"]>=.15)
        print(f"B{h}/{name} reindexed {np.round(stats['parameters'],3)}: physical brake {stats['operative_hold']}, "
              f"protected {stats['protected_X']:.6f}, parked common {stats['parked_common_X']:.6f}, W/B {stats['park_W_B']}; "
              f"fixed W/B {stats['guide_W_B']}, release {stats['release_X']:.6f}, floor {stats['floor']:.3f}",flush=True)
    put(out/"fit.json",dict(source=src,inputs=s.sources,panels=results,orders=orders,foreign_X=cross,common_host=host,
          skin_controls=ctrl,clears_tested=bool(good),scope="Uncut shared host, full posts, two physical brakes and both F9 units. "
          "Sampled W/B course and both table-to-air poses, not a five-unit or forming/assembly/continuous-path acceptance."))
    return good


if __name__=="__main__":
    if sys.argv[1]=="--reindex":
        sys.exit(0 if reindex(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],Path(sys.argv[5])) else 1)
    post=sys.argv[1] in ("--post","--internal-post");args=sys.argv[2:] if post else sys.argv[1:]
    params=(Path(args[0]),Path(args[1]),args[2],Path(args[3]))
    sys.exit(0 if (postfit(*params,inward=sys.argv[1]=="--internal-post") if post else run(*params)) else 1)
