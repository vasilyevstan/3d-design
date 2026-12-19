"""Use the drawer's native sheets without dragging a post through the skin.

The plunge carrier has fixed FS/WS. Two actual equal-length crank links turn
underneath it; only their leaf ends translate. Fit all hardware, both doors,
the shared host and both installed gear trains. Coordinates are FS,+|WS|,WL.
python -B b_underbay_links.py COUPLED ATTACHED R|L NEW_DIR
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from shapely import contains_xy
from shapely.geometry import Polygon

from b_local_park import fixture, read, put, sha, d, bounds, vol, common, tf, rot, tr, against, source_mesh, HOST
from wb7_carriage import block,archive


Z=np.array([0.,0.,1.])


class Scene:
    def __init__(self,root,attached,h):
        pp,_,refs,mask,_,_,groups=fixture(root,h)
        self.src=[(str(p),sha(p)) for p in pp]
        self.H=source_mesh(*read(HOST)["hand"][h]["modified_host"]);self.N=d.air(h)
        self.fs=[read(HOST)["hand"][h]["modified_host"]]
        self.sheets={k:source_mesh(*refs[k+"-sheet"])^mask for k in ("fore","aft")}
        self.fs.extend(refs[k+"-sheet"] for k in self.sheets)
        # Add the exact material increment from the new attached B fork. It
        # is deliberately NOT a static obstacle at its DOWN position.
        from wb7_carriage import move
        src=attached/"f9-backed-body"/("B"+h)/"stop.json";self.fs.append((str(src),sha(src)))
        M=np.diag([1.,1 if h=="R" else -1,1.,1.])
        m=tf(source_mesh(*read(src)["parts"]["fork_air"]),M)
        old=source_mesh(*read(HOST)["hand"][h]["source_fork"])
        if vol(old-m)>1e-7:raise ValueError("not a material-only replacement")
        inc=m-old
        c=[s["c"] for s in read(pp[1])["states"]]
        self.groups=[groups[0],[q+inc.translate(move(h,t,"two")) for t,q in zip(c,groups[1])]]
        self.fl=self.groups[0][-1]+self.groups[1][-1]
        self.org=np.array([89.,-.2,-.4]);hi=np.array([125.,23.,20.]);p=.22;self.pitch=p
        self.ax=[np.arange(l,u,p) for l,u in zip(self.org,hi)]
        xx,yy=np.meshgrid(*self.ax[:2],indexing="ij")
        box=block((hi+self.org)/2,hi-self.org)
        def vox(m):
            arr=np.zeros((*xx.shape,len(self.ax[2])),bool);q=m^box
            if q.is_empty():return arr
            lo,hi=bounds(q);ids=np.flatnonzero((self.ax[2]>=lo[2])&(self.ax[2]<=hi[2]))
            for iz in ids:
                for ring in q.slice(float(self.ax[2][iz])).to_polygons():
                    if len(ring)<3:continue
                    a,b=ring.min(0);A,B=ring.max(0)
                    sl=np.s_[np.searchsorted(self.ax[0],a):np.searchsorted(self.ax[0],A,"right"),
                             np.searchsorted(self.ax[1],b):np.searchsorted(self.ax[1],B,"right")]
                    arr[:,:,iz][sl]^=contains_xy(Polygon(ring),xx[sl],yy[sl])
            return arr
        def dist(m):return (ndimage.distance_transform_edt(~m)-ndimage.distance_transform_edt(m)).astype("float32")*p
        hh=vox(self.H);both=hh|vox(self.fl);allg=hh.copy()
        for group in self.groups:
            for q in group:allg|=vox(q)
        self.travel=dist(both);self.park=dist(allg);self.inside=dist(~vox(self.N));self.fixed=dist(hh)

    def near(self,pts,grid):
        p=np.asarray(pts)
        return ndimage.map_coordinates(grid,((p-self.org)/self.pitch).reshape(-1,3).T,
                      order=1,mode="constant",cval=-4).reshape(p.shape[:-1])


def cylinder(p,r,lo,hi):
    return d.md.Manifold.cylinder(hi-lo,r,r,48).translate(p+[0,0,lo])


def make(scene,n,Q,D,clock,drop,yaw,separation,zc):
    Q=np.array([*Q,zc]);u=D/np.linalg.norm(D);v=np.cross(Z,u)
    span=rot([0,0,0],Z,yaw)[:3,:3]@u*separation
    P=Q-D/2+v*(np.linalg.norm(D)/2/np.tan(np.deg2rad(clock/2)))
    # Positive rotation yields the desired chord for this signed b offset:
    # starting (-r,b), ending (+r,b), rotation -clock.
    S=scene.sheets[n]
    pinR=.40;bore=.58;outer=1.055
    arms=[];car=[];legs=[];ps=[P-span/2,P+span/2];qs=[Q-span/2,Q+span/2]
    for p,q in zip(ps,qs):
        ray=S.ray_cast(p*[1,1,0]-[0,0,2],p*[1,1,0]+[0,0,19])
        if not ray:return None
        z=ray[-1].position[2]
        if z>zc-.51:return None
        stem=cylinder(p,.58,z-zc-.23,-.51)
        foot=cylinder(p,outer,-.98,-.43)
        shaft=cylinder(p,pinR,-.50,.50);cap=cylinder(p,outer,.43,.91)
        legs.append(stem+foot+shaft+cap)
        eyes=[cylinder(e,outer,-.25,.25) for e in (p,q)]
        rail=d.md.Manifold.batch_hull([cylinder(e,.42,-.25,.25) for e in (p,q)])
        arms.append((eyes[0]+eyes[1]+rail)-cylinder(p,bore,-.40,.40)-cylinder(q,bore,-.40,.40))
        car.append(cylinder(q,outer,-.91,-.43)+cylinder(q,pinR,-.50,.50)+cylinder(q,outer,.43,.93))
    top=d.md.Manifold.batch_hull([cylinder(q,.65,.47,.94) for q in qs])
    # A headed square stem prevents axial escape and prevents the slide
    # turning; the follower cannot translate horizontally through the skin.
    carriage=d.union([*car,top,block(Q+[0,0,(1.02+drop+2.25)/2],[.86,.86,drop+2.25-1.02+.32]),
                      block(Q+[0,0,drop+2.23],[1.83,1.83,.50])])
    # Lower seat under the head at DRAW, carriage top at CLOSED.
    guide=block(Q+[0,0,1.425],[2.25,2.25,.95])-block(Q+[0,0,1.425],[1.205,1.205,1.30])
    leaf=S+d.union(legs)
    if max(len(d.bits(x)) for x in [leaf,carriage,guide,*arms])!=1:return None
    def pose(t):
        a=-clock*max(0.,t-1.);shift=-min(t,1.)*drop*Z
        rel=rot(Q,Z,a)
        leafmove=shift+rel[:3,:3]@(P-Q)-(P-Q)
        return [leaf.translate(leafmove),carriage.translate(shift),
                        *[tf(m,tr(shift)@rot(q,Z,a)) for m,q in zip(arms,qs)]]
    if np.linalg.norm((rot(Q,Z,-clock)[:3,:3]-np.eye(3))@(P-Q)-D)>1.e-7:raise ValueError("four-bar chord")
    return pose,guide,qs,ps


def points(m,N,rng):
    v=d.vv(m);tri=v[m.to_mesh64().tri_verts]
    ar=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    t=tri[rng.choice(len(tri),N,p=ar/ar.sum())];w=rng.random((N,2));w[w.sum(1)>1]=1-w[w.sum(1)>1]
    return np.vstack([v[::max(1,len(v)//70)],t[:,0]+w[:,:1]*(t[:,1]-t[:,0])+w[:,1:]*(t[:,2]-t[:,0])])


def fit(S,n,seed):
    rng=np.random.default_rng(seed);sheet=S.sheets[n];pc=points(sheet,330,rng)
    lo,hi=bounds(sheet);options=[]
    # Screen both crank senses, starting from the successful OUTBOARD drawer
    # destination. Just two constraints determine link length: chord + clock.
    directions=([([a,b,0],i) for a,b in ((0,7.5),(-1.,7.1),(1.2,7.2),(2.2,6.6)) for i in (-1,1)] if n=="fore"
                else [([a,b,0],i) for a,b in ((4.6,0),(4.1,.6),(3.8,1.6),(0,6.8),(1.5,6.5)) for i in (-1,1)])
    for _ in range(23000):
        raw,sg=directions[rng.integers(len(directions))];D=np.asarray(raw);u=D/np.linalg.norm(D);v=np.cross(Z,u)
        clock=sg*rng.uniform(96.,146.);drop=rng.uniform(1.45,3.54);yaw=rng.uniform(-12.,12.)
        sep=rng.uniform(2.42,3.10);span=rot([0,0,0],Z,yaw)[:3,:3]@u*sep
        P=np.r_[rng.uniform(lo[:2]+.32,hi[:2]-.32),0]
        pp=[P-span/2,P+span/2];hits=[sheet.ray_cast(p-[0,0,2],p+[0,0,19]) for p in pp]
        if not all(hits):continue
        zc=max(x[-1].position[2] for x in hits)+rng.uniform(1.0,2.0)
        Q=P+D/2-v*(np.linalg.norm(D)/2/np.tan(np.deg2rad(clock/2)))
        Q[2]=P[2]=zc
        park=pc+D-drop*Z
        if park[:,2].min()<.41:continue
        # Disc/cap points, crank centreline and carriage spine. This is a
        # ranking field only. Final measurements use the actual curved meshes.
        q=np.stack([Q-span/2,Q+span/2]);p=np.stack([P-span/2,P+span/2])
        def ctrs(angle):
            R=rot(Q,Z,angle)[:3,:3];e=(P-Q)@R.T
            bars=q[:,None,:]+np.linspace(0,1,5)[None,:,None]*e
            return np.vstack([q,q+e,bars.reshape(-1,3)])
        gpoints=np.stack([Q+[x,y,z] for x in (-1.,1.) for y in (-1.,1.) for z in (.98,1.88)])
        pg=min(S.near(park,S.park).min()-.20,S.near(ctrs(-clock)-drop*Z,S.park).min()-.99,
               S.near(gpoints,S.park).min()-.22,S.near(q-drop*Z,S.park).min()-1.09)
        c=S.near(ctrs(0),S.travel).min()-.99
        interior=min(S.near(ctrs(0),S.inside).min()-.96,S.near(gpoints,S.inside).min()-.12)
        if min(pg,c,interior)<-.85 and len(options)>=12:continue
        path=[]
        for t in (.20,.50,.80,1.):
            a=-clock*t;R=rot(Q,Z,a)[:3,:3]
            vec=(R-np.eye(3))@(P-Q)-drop*Z
            path.append(min(S.near(pc+vec,S.travel).min()-.13,S.near(ctrs(a)-drop*Z,S.travel).min()-.99))
        val=max(0.,-pg)*4+max(0.,-c)*2+max(0.,-min(path))*4+max(0.,-interior)*3
        options.append((val+.003*drop,Q[:2].copy(),D,clock,drop,yaw,sep,zc))
    if not options:raise ValueError((n,"no hinge sites"))
    finalists=[];seen=set()
    for pars in sorted(options,key=lambda o:o[0]):
        sc,q,D,a,dr,yw,sp,zc=pars;key=tuple(np.round([*q,dr],1))
        if key in seen:continue
        built=make(S,n,q,D,a,dr,yw,sp,zc)
        if not built:continue
        seen.add(key);motion,G,_,_=built
        poses=[motion(t) for t in np.linspace(0,2,23)]
        full=[d.union(z) for z in poses];end=full[-1]
        gaps=[against(m,v) for m in (G,end) for v in S.groups]
        host=max(common(m,S.H) for m in full);flight=max(common(m,S.fl) for m in full)
        own=max(max(common(v[i],v[k]) for i in range(4) for k in range(i)) if len(v)>1 else 0. for v in poses)
        guide=max(common(m,G) for m in full);outside=vol(full[0]-S.N)+vol(G-S.N)
        rank=20*(host+flight+own+guide+outside)+sum(20*x+max(0.,.15-g) for g,x in gaps)
        finalists.append((rank,pars,motion,G,dict(whole_host_X=host,flight_X=flight,
                  self_X=own,guide_X=guide,closed_exterior_X=outside,guide_then_park_vs_W_B=gaps,
                  table_mm=min(bounds(m)[0,2] for m in full))))
        if len(finalists)>=6:break
    if not finalists:raise ValueError((n,"no fully connected crank and plunge set"))
    return sorted(finalists,key=lambda o:o[0])[:3]


def run(root,attached,h,out):
    S=Scene(root,attached,h);out.mkdir(parents=True,exist_ok=False)
    choices={k:fit(S,k,3907+i) for i,k in enumerate(("fore","aft"))}
    pairs=[]
    for f in choices["fore"]:
        for a in choices["aft"]:
            F,A=[[d.union(v[2](t)) for t in np.linspace(0,2,39)] for v in (f,a)]
            order=[max(max(common(q,A[0]) for q in F),max(common(q,F[-1]) for q in A)),
                   max(max(common(q,F[0]) for q in A),max(common(q,A[-1]) for q in F))]
            cross=max(max(common(q,a[3]) for q in F),max(common(q,f[3]) for q in A))
            pairs.append((f[0]+a[0]+20*(min(order)+cross),f,a,order,cross))
    rank,f,a,order,cross=min(pairs,key=lambda z:z[0]);rec={}
    for k,item in zip(("fore","aft"),(f,a)):
        _,pars,op,G,metrics=item;parts=op(0.)
        rec[k]=dict(parameters=pars,metrics=metrics,guide_purchase_mm3=common(S.H,G),
            parts={n:archive(out/(k+"-"+n+".npz"),m) for n,m in zip(("leaf","carrier","crank0","crank1","guide"),[*parts,G])})
        # A vertical shift alone cannot withdraw the captive crank from either
        # headed pin. Removing the heads must remove that interference.
        sc,q,D,clock,dr,yw,sp,zc=pars
        heads=parts[0]+parts[1];m=parts[2].translate([0,0,.60])
        ctl=common(m,heads);rec[k]["headed_crank_axial_escape_X"]=ctl
        if ctl<.015:raise ValueError("unretained candidate crank")
        print("B coupled plunge linkage",h,k,"gear/paths",metrics,"retained X",ctl,flush=True)
    put(out/"fit.json",dict(source=S.src,owners=S.fs,panels=rec,orders=order,moving_foreign_guide_X=cross,
            scope="Two complete hardware sets on the same host, before guide returns, parks and F7. "
                  "No load, collision-free or positive-held-open certification from a shape fit."))
    return rank<1.e-7


if __name__=="__main__":
    sys.exit(0 if run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4])) else 1)
