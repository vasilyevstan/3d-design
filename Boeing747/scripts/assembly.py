"""Check ordered fitting paths on the exported STLs, including interference inside sockets,
and certify the cradle stand (c18 gates G1, G2, G4, G5, G6a, G10a with negative controls)."""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


args=sys.argv[sys.argv.index("--")+1:]
out=Path(args[0])
c17=Path(args[args.index("--c17")+1]) if "--c17" in args else None
geo=json.loads((out/"geometry.json").read_text())
dt=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("attr","<u2")])


class Solid:
    def __init__(self,v,f):
        self.v,self.F=np.asarray(v,float),np.asarray(f)
        self.f=self.F.tolist()
        self.lo,self.hi=self.v.min(axis=0),self.v.max(axis=0)
        self.tree=self.at(np.zeros(3))

    def at(self,d):
        return BVHTree.FromPolygons((self.v+d).tolist(),self.f,all_triangles=True)

    def inside(self,p):
        if np.any(p<=self.lo) or np.any(p>=self.hi):
            return False
        d=Vector((.779,.471,.403)).normalized()
        pos=Vector(p)
        n=0
        while True:
            hit=self.tree.ray_cast(pos,d)[0]
            if hit is None:
                return n%2==1
            n+=1
            pos=hit+d*.00015


def load(root,meta,only=None):
    individual,groups={},{}
    for group,parts in meta["parts"].items():
        if only and group not in only:
            continue
        vs,fs=[],[]
        count=0
        for p in parts:
            tri=np.fromfile(root/"stl"/p["stl"],dt,offset=84)["v"].astype(float)
            if not np.isfinite(tri).all():
                raise ValueError(f"{group}: invalid STL coordinates")
            v,ind=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
            f=ind.reshape(-1,3)
            individual.setdefault(group,[]).append(Solid(v,f))
            vs.append(v)
            fs.append(f+count)
            count+=len(v)
        groups[group]=Solid(np.vstack(vs),np.vstack(fs))
    return individual,groups


individual,groups=load(out,geo)
fixed=["Fuselage_L"]
results=[]


def insert(group,axis,travel):
    a=groups[group]
    tests=0
    for dist in np.linspace(travel,.035,int(np.ceil(travel/.12))+1):
        d=np.array(axis)*dist
        nearby=[k for k in fixed if np.all(a.hi+d>=groups[k].lo) and np.all(a.lo+d<=groups[k].hi)]
        if not nearby:
            continue
        moving=a.at(d)
        for k in nearby:
            hits=moving.overlap(groups[k].tree)
            if hits:
                tri=a.v[a.f[hits[0][0]]]+d
                raise ValueError(f"{group} blocked by {k} at {dist:.3f} mm, near {tri.mean(axis=0)}")
        tests+=1
    results.append(dict(group=group,travel_mm=travel,max_step_mm=.12,last_gap_mm=.035,nearby_poses_checked=tests))
    fixed.append(group)


for n in ("Front","Middle","Aft"):
    insert("Dowel_"+n,[0,1,0],5.0)
insert("Fuselage_R",[0,1,0],8)
# Host first: canoes follow their wing, fan inserts follow their engine.
pending=[j for c in ("Wing_","Engine_","Gear_") for j in geo["joints"] if j["part"].startswith(c)]
while pending:
    j=next((j for j in pending if j["host"]=="Fuselage" or j["host"] in fixed),None)
    if j is None:
        raise ValueError(f"No host fitted for {[j['part'] for j in pending]}")
    pending.remove(j)
    insert(j["part"],j["axis"],j["travel"])
# G1(a): the cradle has no joint; the aircraft is set on it, nothing enters the model.
if any("Stand" in (j["part"],j["host"]) for j in geo["joints"]):
    raise ValueError("G1(a): the stand must not have a joint")

# Test expanded key cross-sections *inside* the actual cavity at the seated
# position, not just contacts between surfaces. .08 mm on each partner.
fits=[]
for j in geo["joints"]:
    host=[j["host"]] if j["host"]!="Fuselage" else ["Fuselage_L","Fuselage_R"]
    center=np.array(j["center"],dtype=float)
    axis=np.array(j["axis"])
    if "probes" in j:
        points=[np.array(p) for p in j["probes"]]
    else:
        side_axes=[i for i in range(3) if axis[i]==0]
        points=[]
        for level in (-.36,0,.36):
            base=center+axis*level*j["engage"]
            if j.get("round"):
                # Round seat: probe a circle just inside the bore.
                for k in range(16):
                    p=base.copy()
                    p[side_axes[0]]+=(j["key"][0]/2+.16)*np.cos(k*np.pi/8)
                    p[side_axes[1]]+=(j["key"][1]/2+.16)*np.sin(k*np.pi/8)
                    points.append(p)
                continue
            for u in (-1,0,1):
                for v in (-1,0,1):
                    p=base.copy()
                    p[side_axes[0]]+=u*(j["key"][0]/2+.16)
                    p[side_axes[1]]+=v*(j["key"][1]/2+.16)
                    points.append(p)
    for p in points:
        if any(s.inside(p) for g in host for s in individual[g]):
            raise ValueError(f"{j['part']} interference at enlarged key section {p}")
    residual=[round((b-a)/2-.16,3) for a,b in zip(j["key"],j["opening"])]
    # A floor stop seats the part on the cavity floor (engagement = depth).
    if min(residual)<=0 or j["engage"]>j["depth"] or (j["engage"]==j["depth"] and not j.get("floor_stop")):
        raise ValueError(j)
    fits.append(dict(part=j["part"],residual_side_allowance_mm=residual,probes=len(points),
                     nominal_engagement_mm=j["engage"],depth_spare_mm=round(j["depth"]-j["engage"],3)))
# Every tire rests on the ground plane, so the kit also stands on its gear.
tires=[]
for group,ax,yc in geo["tire_contacts"]:
    v=np.vstack([s.v for s,p in zip(individual[group],geo["parts"][group]) if p["feature"]=="Tire"])
    near=v[(abs(v[:,0]-ax)<.3)&(abs(v[:,1]-yc)<.5)]
    z=float(near[:,2].min())
    if abs(z)>.02:
        raise ValueError(f"{group} tire at x {ax}, y {yc} clears the ground by {z:.3f} mm")
    tires.append(round(z,4))
plane=[g for g in groups if g!="Stand"]
v=np.vstack([groups[g].v for g in plane])
span=v.max(axis=0)-v.min(axis=0)
if max(abs(span[0]-200),abs(span[1]-168.802))>.1:
    raise ValueError(span)

SKIN=["Fuselage_L","Fuselage_R"]
HARDWARE=[g for g in plane if g.startswith(("Gear_","Engine_","Wing_"))]


def near_box(lo,hi,names,pad=0.):
    return [k for k in names if np.all(hi+pad>=groups[k].lo) and np.all(lo-pad<=groups[k].hi)]


def inside_any(p,names):
    return next((k for k in names for s in individual[k] if s.inside(p)),None)


def nearest(p,names,limit=None):
    best=math.inf
    for k in names:
        r=groups[k].tree.find_nearest(Vector(p)) if limit is None else groups[k].tree.find_nearest(Vector(p),limit)
        if r[0] is not None:
            best=min(best,r[3])
    return best


def signed(p,names):
    d=nearest(p,names)
    return -d if inside_any(p,names) else d


# Exact triangle-triangle distance (Ericson 5.1.5 and 5.1.9) for refining vertex-triangle minima.
def closest_on_tri(p,a,b,c):
    ab,ac,ap=b-a,c-a,p-a
    d1,d2=ab@ap,ac@ap
    if d1<=0 and d2<=0:
        return a
    bp=p-b
    d3,d4=ab@bp,ac@bp
    if d3>=0 and d4<=d3:
        return b
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0:
        return a+d1/(d1-d3)*ab
    cp=p-c
    d5,d6=ab@cp,ac@cp
    if d6>=0 and d5<=d6:
        return c
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0:
        return a+d2/(d2-d6)*ac
    va=d3*d6-d5*d4
    if va<=0 and d4-d3>=0 and d5-d6>=0:
        return b+(d4-d3)/((d4-d3)+(d5-d6))*(c-b)
    s=1/(va+vb+vc)
    return a+ab*vb*s+ac*vc*s


def seg_seg(p1,q1,p2,q2):
    d1,d2,r=q1-p1,q2-p2,p1-p2
    a,e,f=d1@d1,d2@d2,d2@r
    if a<=1e-12 and e<=1e-12:
        return float(np.linalg.norm(r))
    if a<=1e-12:
        s,t=0.,np.clip(f/e,0,1)
    else:
        c=d1@r
        if e<=1e-12:
            s,t=np.clip(-c/a,0,1),0.
        else:
            b=d1@d2
            den=a*e-b*b
            s=np.clip((b*f-c*e)/den,0,1) if den>1e-15 else 0.
            t=(b*s+f)/e
            if t<0:
                s,t=np.clip(-c/a,0,1),0.
            elif t>1:
                s,t=np.clip((b-c)/a,0,1),1.
    return float(np.linalg.norm(p1+d1*s-(p2+d2*t)))


def tri_tri(A,B):
    m=min(np.linalg.norm(p-closest_on_tri(p,*B)) for p in A)
    m=min(m,min(np.linalg.norm(p-closest_on_tri(p,*A)) for p in B))
    return min(m,min(seg_seg(A[i],A[(i+1)%3],B[j],B[(j+1)%3]) for i in range(3) for j in range(3)))


def hw_distance(SV,SF,stree,names,limit=2.):
    """Two-sided vertex-to-triangle minimum between the moved stand and hardware;
    refined by exact triangle-triangle distance on the 20 closest pairs when < 1.0."""
    lo,hi=SV.min(axis=0)-limit,SV.max(axis=0)+limit
    pairs=[]
    for k in near_box(lo+limit,hi-limit,names,limit):
        G=groups[k]
        m=np.all((SV>=G.lo-limit)&(SV<=G.hi+limit),axis=1)
        for i in np.nonzero(m)[0]:
            r=G.tree.find_nearest(Vector(SV[i]),limit)
            if r[0] is not None:
                pairs.append((r[3],"s",i,k,r[2]))
        m=np.all((G.v>=lo)&(G.v<=hi),axis=1)
        for i in np.nonzero(m)[0]:
            r=stree.find_nearest(Vector(G.v[i]),limit)
            if r[0] is not None:
                pairs.append((r[3],"h",i,k,r[2]))
    if not pairs:
        return limit,None
    pairs.sort(key=lambda q:q[0])
    best,who=pairs[0][0],pairs[0][3]
    if best<1.:
        exact=[]
        for _,kind,i,k,fi in pairs[:20]:
            G=groups[k]
            if kind=="s":
                A=[SV[SF[t]] for t in np.nonzero((SF==i).any(axis=1))[0]]
                B=[G.v[G.F[fi]]]
            else:
                A=[G.v[G.F[t]] for t in np.nonzero((G.F==i).any(axis=1))[0]]
                B=[SV[SF[fi]]]
            exact.append((min(tri_tri(a,b) for a in A for b in B),k))
        best,who=min(exact+[(best,who)])
    return best,who


def mesh_report(V,F,label):
    """G10(a): one watertight connected solid, every edge two faces, no zero-area faces."""
    e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1)
    _,cnt=np.unique(e,axis=0,return_counts=True)
    bad=int((cnt!=2).sum())
    area=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
    parent=np.arange(len(V))

    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for a,b in e:
        ra,rb=root(a),root(b)
        if ra!=rb:
            parent[ra]=rb
    comps=len({root(i) for i in np.unique(F)})
    r=dict(components=comps,non_two_face_edges=bad,min_face_area_mm2=float(area.min()),
           zero_area_faces=int((area<1e-10).sum()))
    if comps!=1 or bad or r["zero_area_faces"]:
        raise ValueError(f"G10(a) {label}: {r}")
    return r


def overhang(V,F,rot):
    """G6(a): largest overhang (angle from vertical, asin(-n_z)) of downward facets in print pose."""
    P=V@rot.T
    c=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
    area=np.linalg.norm(c,axis=1)/2
    n=c/np.maximum(np.linalg.norm(c,axis=1),1e-30)[:,None]
    bed=P[:,2].min()
    on_bed=(P[F][:,:,2].max(axis=1)<bed+1e-3)&(n[:,2]<-.999)
    m=(area>=.01)&(n[:,2]<0)&~on_bed
    ang=np.degrees(np.arcsin(np.clip(-n[m,2],0,1)))
    i=int(np.argmax(ang))
    return float(ang[i]),P[F[np.nonzero(m)[0][i]]].mean(axis=0)


def box(lo,hi):
    x0,y0,z0=lo
    x1,y1,z1=hi
    v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],float)
    f=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return v,f


def belly(grp,ind):
    """G1(c): first belly hit from below along the old socket band; smooth means no cavity."""
    ys=[s*(.25+.5*k) for k in range(6) for s in (1,-1)]
    xs=np.arange(90,104.0001,.5)
    zmax,d2max,where=-math.inf,0.,None
    for y in ys:
        z=[]
        for x in xs:
            hits=[h[0].z for k in SKIN for s in ind[k]
                  if (h:=s.tree.ray_cast(Vector((x,y,-20)),Vector((0,0,1))))[0] is not None]
            if not hits:
                raise ValueError(f"G1(c): no belly at x {x}, y {y}")
            z.append(min(hits))
        z=np.array(z)
        d2=np.abs(z[2:]-2*z[1:-1]+z[:-2])
        zmax=max(zmax,float(z.max()))
        if d2.max()>d2max:
            d2max,where=float(d2.max()),(float(xs[1+int(np.argmax(d2))]),y)
    return dict(first_hit_max_z=round(zmax,3),second_difference_max=round(d2max,4),worst_at=where,
                ok=bool(zmax<=6.5 and d2max<=.10))


def stand_gates():
    t0=time.time()
    st=geo["stand"]
    th=math.radians(st["pitch_deg"])
    U=np.array([-math.sin(th),0,math.cos(th)])
    S=groups["Stand"]
    SV,SF=S.v,S.F
    rep={}
    rep["G10a"]=mesh_report(SV,SF,"Stand")

    # G6(a): print pose overhang; a 1.2 mm horizontal ledge must fail.
    rot=np.array(geo["rotations"]["Stand"])[:3,:3]
    ang,at=overhang(SV,SF,rot)
    if ang>49:
        raise ValueError(f"G6(a): Stand overhang {ang:.2f} deg at {at}")
    lv,lf=box(np.array([100,-.6,-20]),np.array([101.2,.6,-19.7]))
    lv=(lv-[100.6,0,-19.85])@np.linalg.inv(rot).T+np.array(st["node"])+[0,10,8]
    cang,_=overhang(np.vstack([SV,lv]),np.vstack([SF,lf+len(SV)]),rot)
    if cang<=49:
        raise ValueError(f"G6(a) control: a horizontal ledge passed ({cang:.1f} deg)")
    rep["G6a"]=dict(max_overhang_deg=round(ang,2),at_print_xyz=np.round(at,2).tolist(),
                    control_ledge_deg=round(cang,2),control_failed=True)

    # Match every exported land and witness to its Stand STL vertex (export == mesh).
    kd=KDTree(len(SV))
    for i,p in enumerate(SV):
        kd.insert(Vector(p),i)
    kd.balance()

    def match(points):
        idx=[]
        for p in points:
            co,i,d=kd.find(Vector(p))
            if d>.01:
                raise ValueError(f"G2: exported point {p} is {d:.4f} from the Stand mesh")
            idx.append(i)
        return np.array(idx)
    lands=np.array([l[:3] for l in st["lands"]],float)
    wit=st["witness"]
    li=match(lands)
    wi=match([w[:3] for w in wit])
    wcls=np.array([w[3] for w in wit])
    top=np.concatenate([li,wi])
    bounds=dict(feather=(.05,.50),margin=(.10,.50),seam=(.30,.50),wall=(.10,.50))

    def g2(V,check):
        fails=[]
        g=np.array([signed(V[i],SKIN) for i in li])
        if np.abs(g).max()>.02:
            fails.append(("land",float(np.abs(g).max())))
        per={"land":(round(float(g.min()),4),round(float(g.max()),4))}
        gw=np.array([signed(V[i],SKIN) for i in wi])
        for c,(a,b) in bounds.items():
            m=wcls==c
            if m.any():
                per[c]=(round(float(gw[m].min()),4),round(float(gw[m].max()),4))
                if gw[m].min()<a or gw[m].max()>b:
                    fails.append((c,per[c]))
        pen=0.
        for i in check:
            k=inside_any(V[i],plane)
            if k:
                pen=min(pen,-nearest(V[i],[k]))
        if pen<-.02:
            fails.append(("penetration",round(pen,4)))
        return fails,per,round(pen,4)
    fails,per,pen=g2(SV,range(len(SV)))
    if fails:
        raise ValueError(f"G2 failed: {fails}")
    # Control (i): 0.30 proud patch on the F lands.
    fx=(lands[:,0]>=78.25)&(lands[:,0]<=78.75)&(np.abs(lands[:,1])>=2.25)&(np.abs(lands[:,1])<=3.0)
    patch=li[fx]
    if len(patch)==0:
        raise ValueError("G2 control (i): empty patch")
    V1=SV.copy()
    V1[patch,2]+=.30
    f1,_,p1=g2(V1,patch)
    if not any(k=="penetration" for k,_ in f1):
        raise ValueError(f"G2 control (i) passed: {f1}")
    # Control (ii): F top replaced by a flat deck at its mean height.
    Ftop=np.unique(top[SV[top,0]<=81])
    V2=SV.copy()
    V2[Ftop,2]=SV[li[lands[:,0]<=81],2].mean()
    f2,_,_=g2(V2,Ftop)
    if not any(k=="land" for k,_ in f2):
        raise ValueError(f"G2 control (ii) passed: {f2}")
    rep["G2"]=dict(lands=len(li),witness={c:int((wcls==c).sum()) for c in bounds},signed_mm=per,
                   min_stand_vertex_mm=pen,control_proud_patch=dict(vertices=int(len(patch)),penetration_mm=p1,failed=True),
                   control_flat_deck=dict(failed=True,fails=[k for k,_ in f2]))
    print("G2",rep["G2"]["signed_mm"],"min vertex",pen,f"({time.time()-t0:.0f}s)")

    # G1(b): aircraft lifted 0.10 along U: no overlap, no containment either way.
    d=.10*U
    Vs=SV-d
    stree=BVHTree.FromPolygons(Vs.tolist(),S.f,all_triangles=True)
    lo,hi=Vs.min(axis=0),Vs.max(axis=0)
    hit=[k for k in near_box(lo,hi,plane) if stree.overlap(groups[k].tree)]
    cand=near_box(lo,hi,plane)
    inn=[i for i in range(len(Vs)) if inside_any(Vs[i],cand)]
    rev=[k for k in plane for s in individual[k] if S.inside(s.v[0]+d)]
    if hit or inn or rev:
        raise ValueError(f"G1(b): overlap {hit}, stand vertices inside {len(inn)}, inside stand {rev}")
    # Control: a 2x2x3 peg on the A top at (117, 0) must fail.
    a_top=SV[top][np.argmin(np.hypot(SV[top,0]-117,SV[top,1]))]
    pv,pf=box(a_top+[-1,-1,-.5],a_top+[1,1,2.5])
    pv=pv-d
    ptree=BVHTree.FromPolygons(pv.tolist(),pf.tolist(),all_triangles=True)
    pk=[k for k in near_box(pv.min(axis=0),pv.max(axis=0),plane) if ptree.overlap(groups[k].tree)]
    pin=[p for p in pv if inside_any(p,plane)]
    if not (pk or pin):
        raise ValueError("G1(b) control: a peg into the belly passed")
    rep["G1"]=dict(stand_joint=False,lift_mm=.10,overlap=[],contained=0,control_peg=dict(overlaps=pk,failed=True))
    rep["G1"]["belly"]=belly(groups,individual)
    if not rep["G1"]["belly"]["ok"]:
        raise ValueError(f"G1(c): {rep['G1']['belly']}")
    if c17:
        cgeo=json.loads((c17/"geometry.json").read_text())
        cind,cgrp=load(c17,cgeo,SKIN)
        cb=belly(cgrp,cind)
        if cb["ok"]:
            raise ValueError(f"G1(c) control: the c17 socket belly passed {cb}")
        rep["G1"]["control_c17_belly"]=dict(cb,failed=True)
    print("G1",rep["G1"]["belly"],"c17",rep["G1"].get("control_c17_belly"),f"({time.time()-t0:.0f}s)")

    # G5: static hardware clearance (unchanged).
    clear={}
    for group in HARDWARE:
        dd=min(S.tree.find_nearest(Vector(p))[3] for p in groups[group].v)
        if dd<.8:
            raise ValueError(f"{group} touches stand: {dd}")
        clear[group]=round(dd,3)

    # G4: lift-off / put-on sweeps until certified separation.
    zmin=min(groups[k].lo[2] for k in plane)
    ts=np.concatenate([np.arange(0,2,.1),np.arange(2,30.0001,.25)])

    def sweep(name,M,start,legs,hw_only=False,skin=True,stop_on_fail=False):
        MV,MF=M.v,M.F

        def disp(t):
            dd=np.array(start,float)
            rem=t
            for vec,L in legs:
                s=rem if L is None else min(rem,L)
                dd=dd+np.array(vec)*s
                rem-=s
                if rem<=1e-12:
                    break
            return dd

        def hw_at(t):
            dd=disp(t)
            V=MV-dd
            tr=BVHTree.FromPolygons(V.tolist(),M.f,all_triangles=True)
            return hw_distance(V,MF,tr,HARDWARE),V,tr,dd
        res=dict(path=name,hardware_min_mm=math.inf,skin_margin_min_mm=None,stop_t=None,fail=None)
        smargin=math.inf
        for t in ts:
            (h,who),V,tr,dd=hw_at(t)
            if V[:,2].max()<=zmin-.8:
                res["stop_t"]=round(float(t),2)
                break
            names=HARDWARE if (hw_only or t<.1) else plane
            lo,hi=V.min(axis=0),V.max(axis=0)
            bad=[k for k in near_box(lo,hi,names) if tr.overlap(groups[k].tree)]
            bad+=[f"stand in {k}" for k in names for s in individual[k] if s.inside(MV[0]-dd)]
            bad+=[f"{k} in stand" for k in names for s in individual[k] if M.inside(s.v[0]+dd)]
            tf,tmin=t,t
            if h<1.:
                first=None
                for t2 in np.arange(max(0,t-.25),t+.2501,.05):
                    h2,w2=hw_at(t2)[0]
                    if h2<.8 and first is None:
                        first=t2
                    if h2<h:
                        h,who,tmin=h2,w2,t2
                if first is not None:
                    tf=first
            if h<res["hardware_min_mm"]:
                res["hardware_min_mm"],res["hardware_min_t"],res["hardware_nearest"]=h,round(float(tmin),2),who
            if t<=2:
                res["hardware_min_first_2mm"]=round(min(res.get("hardware_min_first_2mm",math.inf),h),3)
            fail_t=t if bad else math.inf
            if h<.8:
                bad.append(f"hardware {who} {h:.3f} at t {tmin:.2f}")
                fail_t=min(fail_t,tf)
            if skin and not hw_only and t>=.1:
                need=min(.25*t,.20)
                for i in top:
                    r=nearest(V[i],SKIN,.25)
                    smargin=min(smargin,r-need)
                    if r<need:
                        bad.append(f"skin {r:.3f}<{need:.3f} at {np.round(MV[i],2)}")
                        fail_t=min(fail_t,t)
                        break
            if bad and res["fail"] is None:
                res["fail"]=dict(t=round(float(fail_t),2),why=bad[:3])
                if stop_on_fail:
                    return res
        if res["stop_t"] is None and res["fail"] is None:
            res["fail"]=dict(t=30,why=["no certified separation by t 30"])
        res["hardware_min_mm"]=round(res["hardware_min_mm"],3)
        if smargin<math.inf:
            res["skin_margin_min_mm"]=round(smargin,3)
        return res
    s10,c10=math.sin(math.radians(10)),math.cos(math.radians(10))
    N10=[-.4226,0,.9063]
    paths=[("up",[0,0,0],[(U,None)],{}),
           ("aft10",[0,0,0],[([-.0872,0,.9962],None)],{}),
           ("port10",[0,0,0],[(U*c10-np.array([0,s10,0]),None)],{}),
           ("stbd10",[0,0,0],[(U*c10+np.array([0,s10,0]),None)],{}),
           ("up12-nose10",[0,0,0],[(U,12.),(N10,None)],{})]
    paths+=[(f"up from {n}",o,[(U,None)],dict(hw_only=True)) for n,o in
            (("x+0.30",[.3,0,0]),("x-0.30",[-.3,0,0]),("y+0.30",[0,.3,0]),("y-0.30",[0,-.3,0]))]
    sweeps=[]
    for name,start,legs,kw in paths:
        r=sweep(name,S,start,legs,**kw)
        sweeps.append(r)
        print("G4",r,f"({time.time()-t0:.0f}s)")
    fails=[r for r in sweeps if r["fail"]]
    if fails:
        raise ValueError(f"G4 failed: {fails}")
    nose=sweep("nose10 from seat (report)",S,[0,0,0],[(N10,None)],skin=False)
    # Control: a 1.0 x 1.0 x 0.3 plate on the stand 1.0 above the Gear_R_Body forward tyre top.
    tv=np.vstack([s.v for s,p in zip(individual["Gear_R_Body"],geo["parts"]["Gear_R_Body"]) if p["feature"]=="Tire"])
    ax,yc=min((c[1],c[2]) for c in geo["tire_contacts"] if c[0]=="Gear_R_Body")
    tyre=tv[(abs(tv[:,0]-ax)<1.5)&(abs(tv[:,1]-yc)<.5)]
    tp=tyre[np.argmax(tyre[:,2])]
    pv,pf=box(tp+[-.5,-.5,1.],tp+[.5,.5,1.3])
    P=Solid(np.vstack([SV,pv]),np.vstack([SF,pf+len(SV)]))
    static=hw_distance(P.v,P.F,P.tree,HARDWARE)
    if static[0]<.8:
        raise ValueError(f"G4 control plate violates G5 statically: {static}")
    ctrl=sweep("control plate up",P,[0,0,0],[(U,None)],stop_on_fail=True)
    if not ctrl["fail"]:
        raise ValueError(f"G4 control passed: {ctrl}")
    rep["G5"]=dict(stand_to_hardware_mm=clear)
    rep["G4"]=dict(paths=sweeps,nose10_from_seat_report=nose,
                   control_plate=dict(tyre_top=np.round(tp,3).tolist(),static_mm=round(static[0],3),
                                      fail=ctrl["fail"],failed=True))
    print("G4 control",ctrl["fail"],"nose10",nose["hardware_min_mm"],f"({time.time()-t0:.0f}s)")
    return rep,clear


stand_rep,clear=stand_gates() if "Stand" in groups else (None,{})
for x in np.arange(144,157,.1):
    z=max((h[0].z for s in individual["Fuselage_R"] if
           (h:=s.tree.ray_cast(Vector((x,.035,60)),Vector((0,0,-1))))[0] is not None),default=0.)
    if z>24.95:
        break
else:
    raise ValueError("Could not locate fin rising above the crown")
print("FIN",round(x,2),round(x/2,2),"%")
if not 147<=x<=152:
    raise ValueError(f"Fin root outside reference range: {x}")
report=dict(aircraft_xyz_mm=span.round(3).tolist(),fin_crown_station_mm=round(x,2),
            assembly=results,combined_fit_sections=fits,stand_to_hardware_mm=clear,
            stand_gates=stand_rep,tire_ground_z_mm=tires)
(out/"assembly.json").write_text(json.dumps(report,indent=2,default=lambda o:o.tolist() if hasattr(o,"tolist") else str(o))+"\n")
print("ASSEMBLY:",len(results),"paths;",len(fits),"fit sections;",len(tires),"tires on the ground (max",
      max(map(abs,tires)),"mm);","nearest gear/engine/wing to stand",min(clear.values(),default=None),"mm;",
      "stand gates G1 G2 G4 G5 G6a G10a pass with controls" if stand_rep else "no stand")
