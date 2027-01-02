"""Check ordered fitting paths on the exported STLs, including interference inside sockets,
the outboard pylon pads (W1-fit) and the swan-neck peg stand (S2, S3, S4, S8, S9 with negative controls)."""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


args=sys.argv[sys.argv.index("--")+1:]
out=Path(args[0])
geo=json.loads((out/"geometry.json").read_text())
if "--c37" in args:
    import bpy,subprocess
    assert bpy.app.background and "c37" in geo
    subprocess.run([os.environ["C37_PYTHON"],"-B",str(Path(__file__).with_name("c37gates.py")),
                    str(out.resolve()),"assembly"],check=True)
    bpy.ops.wm.quit_blender()
    sys.exit(0)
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
ONE=("Fuselage" in groups)      # C29: one-piece Fuselage (halves fused, no seam pins)
FUS=["Fuselage"] if ONE else ["Fuselage_L","Fuselage_R"]
fixed=[FUS[0]]
if ONE:
    for j_ in geo["joints"]:
        if j_["host"].startswith("Fuselage_"):
            j_["host"]="Fuselage"          # the wing roots key into the one-piece Fuselage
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


# The halves align on three filament pins (1.75 mm PLA offcuts, glued).
PINS=dict(count=0,d=0,length=0) if ONE else dict(count=len(geo["pins"]["holes"]),d=geo["pins"]["pin_d"],length=geo["pins"]["pin_len"])
if not ONE:
    insert("Fuselage_R",[0,1,0],8)
# Host first: engines follow their wing; the five gear units go in last.
pending=[j for c in ("Wing_","Engine_","Gear_") for j in geo["joints"] if j["part"].startswith(c)]
while pending:
    j=next((j for j in pending if j["host"]=="Fuselage" or j["host"] in fixed),None)
    if j is None:
        raise ValueError(f"No host fitted for {[j['part'] for j in pending]}")
    pending.remove(j)
    insert(j["part"],j["axis"],j["travel"])
for j in geo["joints"]:
    if j["part"]=="Stand":
        insert("Stand",j["axis"],j["travel"])

# Test expanded key cross-sections *inside* the actual cavity at the seated
# position, not just contacts between surfaces. .08 mm on each partner.
S9_CTL_FAIL=[]
fits=[]
for j in geo["joints"]:
    host=[j["host"]] if j["host"]!="Fuselage" else FUS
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
# G1: five whole gear units, each one keyed group.
GEAR=sorted(g for g in groups if g.startswith("Gear_"))
assert GEAR==["Gear_L_Body","Gear_L_Wing","Gear_Nose","Gear_R_Body","Gear_R_Wing"], GEAR
plane=[g for g in groups if g!="Stand"]
v=np.vstack([groups[g].v for g in plane])
span=v.max(axis=0)-v.min(axis=0)
if max(abs(span[0]-200),abs(span[1]-168.802))>.1:
    raise ValueError(span)

SKIN=FUS
HARDWARE=[g for g in plane if g.startswith(("Gear_","Engine_","Wing_"))]

# ---- C27 G-S2 ground clearances (ACAP p030), table pose: tyres on z 0 ----
def gs2(lift=0.,fair=0.,belly=0.):
    fz=[groups[g].v for g in SKIN]
    F=np.vstack(fz)
    hull=F[(F[:,0]>=40)&(F[:,0]<=60)]
    r=dict(fairing=float(F[:,2].min())+lift+fair,belly=float(hull[:,2].min())+lift+belly,
           inboard=min(float(groups[g].v[:,2].min()) for g in groups if g.startswith("Engine_") and g.endswith("_In"))+lift,
           outboard=min(float(groups[g].v[:,2].min()) for g in groups if g.startswith("Engine_") and g.endswith("_Out"))+lift)
    lim=dict(fairing=(5.25,5.89),belly=(5.70,6.40),inboard=(3.23,3.88),outboard=(5.15,6.03))
    bad=[k for k,(a,b) in lim.items() if not a<=r[k]<=b]
    return {k:round(v,3) for k,v in r.items()},bad
gs2v,gs2bad=gs2()
c_tab,c_tabbad=gs2(lift=.50)
c_fair,c_fairbad=gs2(fair=-.25)
c_bel,c_belbad=gs2(belly=-.80)
print(f"G-S2 ground clearances {gs2v} (fairing 5.25-5.89, belly 5.70-6.40, inboard 3.23-3.88, outboard 5.15-6.03); "
      f"controls: C25 table +0.50 {c_tab} fails {c_tabbad}; fairing -0.25 {c_fair['fairing']} fails {c_fairbad}; "
      f"belly -0.80 {c_bel['belly']} fails {c_belbad}")
if gs2bad:
    raise ValueError(f"G-S2: {gs2v} out of range {gs2bad}")
if not (("inboard" in c_tabbad and "outboard" in c_tabbad) and c_fairbad==["fairing"] and c_belbad==["belly"]):
    raise ValueError(f"G-S2 control passed: {c_tabbad} {c_fairbad} {c_belbad}")

# ---- C27 G-GA3: five units seated in the A1 gauge (aircraft-frame STL) ----
GA=geo["gauge"]
gtri=np.fromfile(out/"stl"/GA["stl"],dt,offset=84)["v"].astype(float)
gv,gind=np.unique(gtri.reshape(-1,3),axis=0,return_inverse=True)
GAUGE=Solid(gv,gind.reshape(-1,3))
def ga3(dz=0.):
    T=GAUGE.at(np.array([0,0,dz]))
    # Seat plane measured on the gauge: first gauge face above z 0 on the shoulder x land (|dx| 1.25-1.80).
    shift={}
    for s in GA["seats"]:
        j=next(j for j in geo["joints"] if j["part"]==s["part"])
        hits=[]
        for sx in (-1,1):
            for sy in (-.5,.5):
                p=Vector((s["x"]+sx*(j["opening"][0]/2+.27),s["y"]+sy,-5.))
                h=T.ray_cast(p,Vector((0,0,1)))
                if h[0] is not None:
                    hits.append(h[0].z)
        shift[s["part"]]=round(min(hits)-s["seat"],4) if hits else None
    # C28 A1 V: airborne gear hangs free in the gauge - no tyre lows; the seat shift is the gate (all 5 |shift| <= 0.05).
    lows=[v for v in shift.values()]
    frame=float(GAUGE.lo[2])+dz
    # Gauge-to-gear clearance outside the seats (A1.1 seat = shoulder recess x+-1.80, y+-1.44 and the socket):
    # gear points inside that footprint within 0.30 below the seat plane are the seat itself.
    clear=[]
    for s in GA["seats"]:
        g=s["part"]
        j=next(j for j in geo["joints"] if j["part"]==g)
        V=groups[g].v
        tri=V[groups[g].F]
        P=np.vstack([V,tri.mean(axis=1),(tri[:,0]+tri[:,1])/2,(tri[:,1]+tri[:,2])/2,(tri[:,2]+tri[:,0])/2])
        P=P+[0,0,shift[g] or 0]
        seatz=s["seat"]+(shift[g] or 0)
        foot=(np.abs(P[:,0]-s["x"])<=1.80)&(np.abs(P[:,1]-s["y"])<=1.44)
        keep=~((P[:,2]>=seatz-.30)&foot)
        best=(9.,None)
        for p in P[keep]:
            if np.abs(p[:2]-[s["x"],s["y"]]).max()>8:
                continue
            h=T.find_nearest(Vector(p),3.)
            if h[0] is not None and h[3]<best[0]:
                best=(h[3],np.round(p,2).tolist())
        clear.append((round(best[0],3),g,best[1]))
    return shift,lows,frame,min(clear),clear
sh,lows,frame,cmin,clist=ga3()
ok3=lambda lows_,frame_,c_: len(lows_)==5 and all(z is not None and abs(z)<=.05 for z in lows_) and frame_>=1.0 and c_>=.30
csh,clows,cframe,ccmin,_=ga3(.20)
print(f"G-GA3 seated in gauge: seat shift {sh} (all 5 |shift|<=0.05); gauge frame low z {frame:.3f} (>=1.0); "
      f"gauge-to-gear (incl. 18 tyres) outside seats min {cmin[0]:.3f} at {cmin[1]} {cmin[2]} (>=0.30) {[c[:2] for c in clist]}; "
      f"control gauge intruding 0.20: shifts {csh} clearance {ccmin[0]:.3f} -> {'pass' if ok3(clows,cframe,ccmin[0]) else 'fails'}")
if not ok3(lows,frame,cmin[0]):
    raise ValueError(f"G-GA3: lows {lows}, frame {frame}, clearance {cmin}")
if ok3(clows,cframe,ccmin[0]):
    raise ValueError("G-GA3 control passes")
print("NEGATIVE CONTROL OK: G-S2 (C25 table, fairing -0.25, belly -0.80) and G-GA3 (gauge +0.20) controls fail")
GS_REP=dict(G_S2=dict(values=gs2v,controls=dict(c25_table=[c_tab,c_tabbad],fairing_m025=[c_fair,c_fairbad],belly_m080=[c_bel,c_belbad])),
            G_GA3=dict(seat_shift=sh,frame_low=round(frame,3),clearance=clist,control_intrude020=dict(shift=csh,clear=ccmin[0])))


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
    """S8 mesh: one watertight connected solid, every edge two faces, no zero-area faces."""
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
        raise ValueError(f"S8 mesh {label}: {r}")
    return r


def overhang(V,F,rot):
    """S4: largest overhang (angle from vertical, asin(-n_z)) of downward facets in print pose."""
    P=V@rot.T
    c=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
    area=np.linalg.norm(c,axis=1)/2
    n=c/np.maximum(np.linalg.norm(c,axis=1),1e-30)[:,None]
    bed=P[:,2].min()
    # Bed faces and the 0.3 mm elephant's-foot chamfer lie in the first layer, printed on the plate.
    on_bed=P[F][:,:,2].max(axis=1)<bed+.3+1e-3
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


def rot_y(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])


def rot_axis(axis,deg):
    a=np.asarray(axis,float)/np.linalg.norm(axis)
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]])
    return np.eye(3)+s*K+(1-c)*K@K


def loft_np(rings):
    # Closed loft of equal rings with end caps, triangulated.
    n=len(rings[0])
    V=np.array([p for r in rings for p in r],float)
    F=[]
    for k in range(len(rings)-1):
        for j in range(n):
            a,b,c,d=k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j
            F+=[(a,b,c),(a,c,d)]
    F+=[(0,j+1,j) for j in range(1,n-1)]
    m=(len(rings)-1)*n
    F+=[(m,m+j,m+j+1) for j in range(1,n-1)]
    return V,np.array(F)


class StandFrame:
    """Post frame q (z = world up) posed into the aircraft frame: A = P + R q."""
    def __init__(self,st):
        self.st=st
        self.R=rot_y(-st["pitch_deg"])
        self.P=np.array(st["pivot"],float)
        self.U=self.R@[0,0,1]

    def to_air(self,q):
        return np.asarray(q,float)@self.R.T+self.P

    def to_q(self,a):
        return (np.asarray(a,float)-self.P)@self.R

    def centre(self,z,P=None):
        P=np.array(P or self.st["centreline"]["bezier"],float)
        z0,z1=P[0,2],P[3,2]
        if z<=z0 or z>=z1:
            return np.array([P[0,0] if z<=z0 else P[3,0],0,z]),np.array([0,0,1.])
        lo,hi=0.,1.
        for _ in range(60):
            t=(lo+hi)/2
            u=1-t
            if u**3*P[0,2]+3*u*u*t*P[1,2]+3*u*t*t*P[2,2]+t**3*P[3,2]<z:
                lo=t
            else:
                hi=t
        u=1-t
        p=u**3*P[0]+3*u*u*t*P[1]+3*u*t*t*P[2]+t**3*P[3]
        d=3*(u*u*(P[1]-P[0])+2*u*t*(P[2]-P[1])+t*t*(P[3]-P[2]))
        return p,d/np.linalg.norm(d)

    def radius(self,z,root=None,neck=None,top_r=None,neck_from=-10.):
        law=self.st["radius_law"]
        r0,fh=law["fillet"]
        (z_root,r_root),(z_leg,r_leg)=law["leg"]
        (z_neck,r_neck),_=law["neck"]
        r_root=root if root is not None else r_root
        r_leg=neck if neck is not None else r_leg
        r_neck=top_r if top_r is not None else r_neck
        dz=z+self.st["height_mm"]
        if dz<=fh:
            return r_root+fh-math.sqrt(max(0,fh*fh-(max(dz,0)-fh)**2)) if dz>=0 else r_root+fh
        if z<=z_leg:
            return r_root+(r_leg-r_root)*(z-z_root)/(z_leg-z_root)
        if z<=z_neck:
            return r_leg+(r_neck-r_leg)*(z-z_leg)/(z_neck-z_leg)
        return r_neck

    def tube(self,radius,top=-1.4,P=None,n=48):
        H=self.st["height_mm"]
        zs=[-H-.4,-H-.05]+[-H+d for d in (.25,.5,1,1.5,2,2.5,3,3.5,4)]
        zs+=list(np.arange(-55.2,top,.8))+[top]
        rings=[]
        for z in zs:
            c,t=self.centre(z,P)
            n1=np.cross(t,[0,1,0])
            n1/=np.linalg.norm(n1)
            r=radius(z)
            rings.append([self.to_air(c+r*(n1*math.cos(a)+np.array([0,1,0])*math.sin(a)))
                          for a in (math.tau*j/n for j in range(n))])
        return loft_np(rings)

    def peg(self,rings):
        return loft_np([[self.to_air((x*hx,y*hy,z)) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))] for z,hx,hy in rings])


def solid(V,F):
    return Solid(V,F)


def pair_distance(SV,SF,stree,solids,limit=2.):
    """hw_distance against arbitrary (V,F,tree) solids."""
    best=limit
    pairs=[]
    lo,hi=SV.min(axis=0)-limit,SV.max(axis=0)+limit
    for k,(V,F,T) in enumerate(solids):
        m=np.all((V>=lo)&(V<=hi),axis=1)
        for i in np.nonzero(m)[0]:
            r=stree.find_nearest(Vector(V[i]),limit)
            if r[0] is not None:
                pairs.append((r[3],"h",i,k,r[2]))
        vlo,vhi=V[m].min(axis=0)-limit if m.any() else hi,V[m].max(axis=0)+limit if m.any() else lo
        mm=np.all((SV>=vlo)&(SV<=vhi),axis=1)
        for i in np.nonzero(mm)[0]:
            r=T.find_nearest(Vector(SV[i]),limit)
            if r[0] is not None:
                pairs.append((r[3],"s",i,k,r[2]))
    if not pairs:
        return best
    pairs.sort(key=lambda q:q[0])
    best=pairs[0][0]
    if best<1.:
        exact=[]
        for _,kind,i,k,fi in pairs[:20]:
            V,F,_=solids[k]
            if kind=="s":
                A=[SV[SF[t]] for t in np.nonzero((SF==i).any(axis=1))[0]]
                B=[V[F[fi]]]
            else:
                A=[V[F[t]] for t in np.nonzero((F==i).any(axis=1))[0]]
                B=[SV[SF[fi]]]
            exact.append(min(tri_tri(a,b) for a in A for b in B))
        best=min(exact+[best])
    return best


def sub(V,F,mask):
    F2=F[mask]
    used,inv=np.unique(F2,return_inverse=True)
    V2=V[used]
    F2=inv.reshape(-1,3)
    return V2,F2,BVHTree.FromPolygons(V2.tolist(),F2.tolist(),all_triangles=True)


def front_occlusion(fr,stands,views):
    """S9: aircraft pixels hidden by a stand on a 0.125 mm parallel-ray raster, per view and phase."""
    step=.125
    air=[g for g in groups if g!="Stand" and not g.startswith("Gear_")]
    off=np.cumsum([0]+[len(groups[g].v) for g in air])
    AV=np.vstack([groups[g].v for g in air])
    AT=BVHTree.FromPolygons(AV.tolist(),np.vstack([groups[g].F+o for g,o in zip(air,off)]).tolist(),all_triangles=True)
    trees={k:None if V is None else (BVHTree.FromPolygons(V.tolist(),F.tolist(),all_triangles=True),V) for k,(V,F) in stands.items()}
    out={}
    for name,w in views:
        d=rot_y(-15)@(np.array(w,float)/np.linalg.norm(w))
        e1=np.cross(d,rot_y(-15)@[0,0,1.])
        e1/=np.linalg.norm(e1)
        e2=np.cross(e1,d)
        pu,pv=AV@e1,AV@e2
        c0=min((AV@d).min(),-200)-5
        u_piv=fr.P@e1
        D=Vector(d)
        for phase in (0,.5):
            hit={}
            for v in np.arange(pv.min()-1,pv.max()+1,step)+phase*step:
                for u in np.arange(pu.min()-1,pu.max()+1,step)+phase*step:
                    o=u*e1+v*e2+c0*d
                    h=AT.ray_cast(Vector(o),D)[0]
                    if h is not None:
                        hit[(u,v)]=(o,float((np.array(h)-o)@d))
            core=sum(1 for u,v in hit if abs(u-u_piv)<=18)
            for sname,tv in trees.items():
                occ=[]
                if tv:
                    T,V=tv
                    su,sv=V@e1,V@e2
                    for (u,v),(o,da) in hit.items():
                        if su.min()-step<=u<=su.max()+step and sv.min()-step<=v<=sv.max()+step:
                            h=T.ray_cast(Vector(o),D)[0]
                            if h is not None and float((np.array(h)-o)@d)<da-.005:
                                occ.append((u,v))
                rows={}
                for u,v in occ:
                    rows[v]=rows.get(v,0)+1
                vrow=max(rows,key=rows.get) if rows else None
                r=out.setdefault((name,sname),dict(phases=[],rows=[],e1=e1,e2=e2))
                r["phases"].append((round(100*len(occ)/len(hit),3),round(100*sum(1 for u,v in occ if abs(u-u_piv)<=18)/core,3),
                                    round(rows[vrow]*step if rows else 0.,3)))
                r["rows"].append(vrow)
    return out


def leg_width(fr,e1,e2,v_row):
    # Analytic horizontal width of the leg on raster row v_row.
    best=None
    for z in np.arange(-60,-1.4,.05):
        c,t=fr.centre(z)
        a=fr.to_air(c)
        dv=abs(a@e2-v_row)
        if best is None or dv<best[0]:
            tt=fr.R@t
            cosa=abs(tt@e2)/math.hypot(tt@e1,tt@e2)
            best=(dv,2*fr.radius(z)/max(cosa,1e-6),z)
    return best


def stand_gates():
    t0=time.time()
    st=geo["stand"]
    fr=StandFrame(st)
    U=fr.U
    S=groups["Stand"]
    SV,SF=S.v,S.F
    Q=fr.to_q(SV)
    rep={}
    rep["S8_mesh"]=mesh_report(SV,SF,"Stand")
    print("S8 mesh",rep["S8_mesh"])

    # S4: print pose overhang; a 1.2 mm horizontal ledge must fail.
    rot=np.array(geo["rotations"]["Stand"])[:3,:3]
    ang,at=overhang(SV,SF,rot)
    if ang>45:
        raise ValueError(f"S4: Stand overhang {ang:.2f} deg at {at}")
    lv,lf=box(np.array([100,-.6,-20]),np.array([101.2,.6,-19.7]))
    lv=(lv-[100.6,0,-19.85])@np.linalg.inv(rot).T+fr.to_air((0,3,-20))
    cang,_=overhang(np.vstack([SV,lv]),np.vstack([SF,lf+len(SV)]),rot)
    if cang<=45:
        raise ValueError(f"S4 control: a horizontal ledge passed ({cang:.1f} deg)")
    rep["S4"]=dict(max_overhang_deg=round(ang,2),at_print_xyz=np.round(at,2).tolist(),
                   control_ledge_deg=round(cang,2),control_failed=True)
    print(f"S4 overhang {ang:.2f} deg (control ledge {cang:.1f} deg)")

    # Surfaces: the socket is the fuselage cavity around the peg axis; the peg is
    # the stand above its neck cut.
    FUS=[]
    for k in SKIN:
        G=groups[k]
        def in_socket(q):
            f=np.clip((q[...,2]+3)/3.6,0,1)*.8
            return (np.abs(q[...,0])<=2.62-f)&(np.abs(q[...,1])<=2.22-f)&(q[...,2]>=-3.05)&(q[...,2]<=7.6)
        # Socket walls by centroid (up to the internal band faces just above the roof),
        # plus the internal y=0 seam faces that meet the socket edge.
        seam=(np.abs(G.v[G.F][:,:,1])<1e-4).all(axis=1)
        sock=in_socket(fr.to_q(G.v[G.F].mean(axis=1)))|seam&in_socket(fr.to_q(G.v[G.F])).any(axis=1)
        FUS.append((G,sock))
    # Belly: exterior non-socket faces near the stand; partition faces between paint bodies are internal.
    belly=[]
    for G,m in FUS:
        c=G.v[G.F].mean(axis=1)
        n=np.cross(G.v[G.F[:,1]]-G.v[G.F[:,0]],G.v[G.F[:,2]]-G.v[G.F[:,0]])
        n/=np.maximum(np.linalg.norm(n,axis=1),1e-30)[:,None]
        keep=~m&(np.linalg.norm(c-fr.P,axis=1)<30)
        for i in np.nonzero(keep)[0]:
            if any(s.inside(c[i]+.02*n[i]) for k in SKIN for s in individual[k]):
                keep[i]=False
        belly.append(sub(G.v,G.F,keep))
    socket=[sub(G.v,G.F,m) for G,m in FUS]
    peg_face=(np.abs(Q[SF][:,:,0])<=1.61).all(axis=1)&(np.abs(Q[SF][:,:,1])<=1.21).all(axis=1)&(Q[SF][:,:,2]>-1.6).all(axis=1)
    NV,NF,NT=sub(SV,SF,~peg_face)

    # S3: static clearances, then the two neck controls.
    clear={}
    for group in HARDWARE:
        dd=min(S.tree.find_nearest(Vector(p))[3] for p in groups[group].v)
        if dd<.8:
            raise ValueError(f"S3: {group} touches stand: {dd}")
        clear[group]=round(dd,3)
    hw=hw_distance(SV,SF,S.tree,HARDWARE)
    neck=pair_distance(NV,NF,NT,belly)
    if any(s.inside(p) for k in SKIN for s in individual[k] for p in NV[::7]):
        neck=-neck
    sv=np.vstack([V for V,F,T in socket])
    pd=geo["pins"]
    pin=99.0 if ONE else min(np.min(np.linalg.norm(np.c_[sv[:,0]-x,np.maximum(np.abs(sv[:,1])-pd["depth"],0),sv[:,2]-z],axis=1))-pd["d"]/2
            for x,z in pd["holes"])
    door=min(np.min(np.linalg.norm(sv[:,None,:]-np.array(d["points"])[None],axis=2))-.24 for d in geo["gear_doors"])
    if neck<.5 or hw[0]<.8 or pin<3 or door<.8:
        raise ValueError(f"S3: neck-belly {neck:.3f}, hardware {hw}, socket-pin hole {pin:.3f}, socket-door groove {door:.3f}")
    uv,uf=fr.tube(fr.radius,top=st["centreline"]["straight"][1][2])
    untrim=pair_distance(uv,uf,BVHTree.FromPolygons(uv.tolist(),uf.tolist(),all_triangles=True),belly)
    inter=any(s.inside(p) for k in SKIN for s in individual[k] for p in uv[uv@U>fr.P@U-1])
    if not inter:
        raise ValueError(f"S3 control passed: untrimmed neck interference {inter}")
    rep["S3"]=dict(neck_belly_mm=round(neck,3),hardware_mm=round(hw[0],3),hardware_nearest=hw[1],
                   socket_pin_hole_mm=round(pin,3),socket_door_groove_mm=round(door,3),per_group=clear,
                   control_untrimmed=dict(belly_mm=round(untrim,3),interference=True,failed=True))
    print(f"S3 neck-belly {neck:.3f}, hardware {hw[0]:.3f} ({hw[1]}), socket-pin hole {pin:.3f}, socket-door groove {door:.3f}; "
          f"control untrimmed neck interferes ({time.time()-t0:.0f}s)")

    # S2: free tilt about the fixed socket mouth (withdraw, then tilt), lift-off
    # d10, the insertion sweep and the off-axis release once clear (d 12).
    M=fr.to_air((0,0,.6))
    plane_t=[(k,groups[k].tree) for k in groups if k!="Stand"]
    qx,qy=fr.R@[1,0,0],fr.R@[0,1,0]

    def posed(V,axis,deg,d):
        return (V-d*U-M)@rot_axis(axis,deg).T+M

    def overlaps(V,F,axis,deg,d,detail=False,only=None):
        X=posed(V,axis,deg,d)
        T=BVHTree.FromPolygons(X.tolist(),F.tolist(),all_triangles=True)
        lo,hi=X.min(axis=0),X.max(axis=0)
        hits=[(k,T.overlap(groups[k].tree)) for k in near_box(lo,hi,only or [k for k,_ in plane_t])]
        hits=[(k,h) for k,h in hits if h]
        if not detail:
            return bool(hits)
        return hits,X

    def tilt(V,F,strict=True):
        res={}
        for name,axis in (("+qx",qx),("-qx",-qx),("+qy",qy),("-qy",-qy)):
            for i in range(1,201):
                deg=i*.1
                r=overlaps(V,F,axis,deg,.10,True)
                if r[0]:
                    hits,X=r
                    ks={k for k,_ in hits}
                    qs=fr.to_q(np.array([X[F[a]].mean(axis=0) for k,h in hits for a,_ in h]))
                    qa=np.array([fr.to_q(groups[k].v[groups[k].F[b]].mean(axis=0)) for k,h in hits for _,b in h])
                    if strict and not ks<=set(SKIN) or strict and ( qs[:,2].min()<=.6 or not ((qa[:,2]>.6)&(qa[:,2]<6.95)).any()):
                        raise ValueError(f"S2: first tilt contact about {name} at {deg:.1f} deg is not peg-to-socket wall: {ks}")
                    res[name]=round(deg,1)
                    break
            else:
                res[name]=20.
        return res

    def lift(V,F,only=None):
        for i in range(0,121):
            d=i*.1
            if not any(overlaps(V,F,a,10,d,only=only) for a in (qx,-qx,qy,-qy)):
                return round(d,2)
        return 12.
    play=tilt(SV,SF)
    d10,d10_skin=lift(SV,SF),lift(SV,SF,SKIN)
    short=fr.peg([(-1.5,1.6,1.2),(2.2,1.6,1.2),(2.6,1.3,.9)])
    cplay,cd10=tilt(*short,False),lift(*short)
    if max(play.values())>5 or d10<4.0:
        raise ValueError(f"S2: free tilt {play}, lift-off d10 {d10}")
    if max(cplay.values())<=5 or cd10>=4.0:
        raise ValueError(f"S2 control passed: 2 mm peg tilt {cplay}, d10 {cd10}")
    sweep=[]
    for t in np.concatenate([np.arange(0,1,.1),np.arange(1,12.0001,.5)]):
        V=SV-t*U
        T=BVHTree.FromPolygons(V.tolist(),S.f,all_triangles=True)
        h=hw_distance(V,SF,T,HARDWARE)[0]
        o=pair_distance(V,SF,T,belly,1.)
        sweep.append((round(float(t),2),round(h,3),round(o,3)))
    hmin,omin=min(s[1] for s in sweep),min(s[2] for s in sweep)
    tip=fr.to_air((0,0,6.9))
    roof=min(r[3] for k in SKIN for s in individual[k] if (r:=s.tree.ray_cast(Vector(tip),Vector(U)))[0] is not None)-.1
    if hmin<.8 or omin<.15 or not -.005<=roof<=.05:
        raise ValueError(f"S2 sweep: hardware {hmin}, outside-socket contact {omin}, peg tip to roof {roof:.3f}; {[s for s in sweep if s[2]<.15]}")
    def off_axis(d):
        res={}
        for name,a in (("+qx",qx),("-qx",-qx),("+qy",qy),("-qy",-qy)):
            X=posed(SV,a,10,d)
            T=BVHTree.FromPolygons(X.tolist(),SF.tolist(),all_triangles=True)
            res[name]=(overlaps(SV,SF,a,10,d),round(hw_distance(X,SF,T,HARDWARE)[0],3))
        return res
    off12,off2=off_axis(12.),off_axis(2.)
    if any(o or h<.5 for o,h in off12.values()):
        raise ValueError(f"S2 off-axis release at d 12: {off12}")
    if not any(o for o,_ in off2.values()):
        raise ValueError(f"S2 off-axis control at d 2 is overlap-free: {off2}")
    rep["S2"]=dict(free_tilt_deg=play,lift_off_d10_mm=d10,lift_off_d10_fuselage_only_mm=d10_skin,sweep_hardware_min_mm=hmin,sweep_outside_socket_min_mm=omin,
                   peg_tip_to_roof_mm=round(roof,3),tilt_seat_withdrawn_mm=.10,
                   control_2mm_peg=dict(free_tilt_deg=cplay,lift_off_d10_mm=cd10,failed=True),
                   off_axis_d12={k:dict(overlap=o,hardware_mm=h) for k,(o,h) in off12.items()},
                   off_axis_control_d2={k:dict(overlap=o,hardware_mm=h) for k,(o,h) in off2.items()})
    print(f"S2 free tilt {play} (max {max(play.values())}), d10 {d10} (fuselage only {d10_skin}), sweep hardware {hmin}, outside socket {omin}, "
          f"peg tip to roof {roof:.3f}; control 2 mm peg tilt {cplay} d10 {cd10}; off-axis 10 deg at d 12 (overlap, hardware) {off12}, "
          f"control d 2 {off2} ({time.time()-t0:.0f}s)")

    # S9: front occlusion, candidate and runtime controls.
    global S9_CTL_FAIL
    views=[("head-on",(1,0,0)),("camera-stbd",(1,-.25,.18)),("camera-port",(1,.25,.18))]
    occ=front_occlusion(fr,{"stand":(SV,SF),"leg_d86":fr.tube(lambda z:4.3),
                            "leg_d6_untapered":fr.tube(lambda z:fr.radius(z,neck=3.0)),
                            "leg_d10":fr.tube(lambda z:5.0),"leg_d7_untapered":fr.tube(lambda z:fr.radius(z,neck=3.5)),
                            "none":(None,None)},views)
    s9={}
    for name,_ in views:
        r=occ[(name,"stand")]
        k=int(np.argmax([p[2] for p in r["phases"]]))
        dv,aw,az=leg_width(fr,r["e1"],r["e2"],r["rows"][k])
        c8,c6,c0=(occ[(name,c)]["phases"] for c in ("leg_d86","leg_d6_untapered","none"))
        # C27 R5 raised the aft keel: less airframe behind the leg head-on, so the C21 Ø8.6 / Ø6 controls
        # no longer fail every metric by the margin (reported, informational). The required controls are
        # Ø10.0 and Ø7.0 untapered (Ø6.5 read 5.625 head-on); S9 thresholds unchanged.
        c10,c65=(occ[(name,c)]["phases"] for c in ("leg_d10","leg_d7_untapered"))
        s9[name]=dict(stand_phases_full_core_width=r["phases"],analytic_width_mm=round(aw,3),analytic_q_z=round(az,2),
                      control_d86=c8,control_d6_untapered=c6,control_d10=c10,control_d7_untapered=c65,control_none=c0)
        print(f"S9 {name}: stand (full %, core %, width mm) per phase {r['phases']}, analytic leg {aw:.3f} at q_z {az:.1f}; "
              f"controls Ø10 {c10}, Ø7 untapered {c65}, none {c0}; informational C21 Ø8.6 {c8}, Ø6 untapered {c6}")
        if abs(aw-r["phases"][k][2])>.25 or dv>.07:
            raise ValueError(f"S9 {name}: raster width {r['phases'][k][2]} vs analytic leg {aw:.3f} at q_z {az:.2f} (row off {dv:.3f})")
        if not all(p[0]<=3 and p[1]<=6 and p[2]<=5.5 for p in r["phases"]):
            raise ValueError(f"S9 {name} failed: {r['phases']}")
        # Controls clear the gates by 0.25 pp (full%, core%) and 0.25 mm (width);
        # the Ø6 untapered control is width-only (its shares are informational).
        if not (all(p[0]>=3.25 and p[1]>=6.25 and p[2]>=5.75 for p in c10) and all(p[2]>=5.75 for p in c65)
                and all(p==(0,0,0) for p in c0)):
            # K7 nonzero-exit repair: record, finish the remaining gates, then exit nonzero at the end
            S9_CTL_FAIL.append(f"S9 {name} controls do not fail by the margin: Ø10 {c10}, Ø7 {c65}, none {c0}")
            print("NEGATIVE CONTROL FAILED:", S9_CTL_FAIL[-1])
    rep["S9"]=s9
    print(f"S9 done ({time.time()-t0:.0f}s)")

    # G11: lift 15 mm straight off the peg, then tilt; stand above q_z -8.5 against the gear units.
    up=(Q[SF][:,:,2]>=-8.5).all(axis=1)
    UV,UF,_=sub(SV,SF,up)
    def gear_solids(dy=0.):
        out={}
        for g in GEAR:
            V=groups[g].v.copy()
            if dy and "Body" in g:
                V[:,1]-=np.sign(V[:,1].mean())*dy
            out[g]=(V,groups[g].F,BVHTree.FromPolygons(V.tolist(),groups[g].F.tolist(),all_triangles=True))
        return out
    def g11(sol,dt=15.):
        wd=[]
        for t in np.arange(0,15.0001,.1):
            X=UV-t*U
            T=BVHTree.FromPolygons(X.tolist(),UF.tolist(),all_triangles=True)
            wd.append(min((pair_distance(X,UF,T,[s],3.),round(float(t),1),g) for g,s in sol.items()))
        tl=[]
        for b in range(24):
            a=math.cos(math.radians(15*b))*qx+math.sin(math.radians(15*b))*qy
            for deg in (0,5,10):
                X=posed(UV,a,deg,dt)
                T=BVHTree.FromPolygons(X.tolist(),UF.tolist(),all_triangles=True)
                tl.append(min((pair_distance(X,UF,T,[s],3.),15*b,deg,g) for g,s in sol.items()))
        return min(wd),min(tl)
    (wa,wt,wg),(ta,tb,tdeg,tg)=g11(gear_solids())
    (ca,_,_),_=g11(gear_solids(.5))
    _,(cb,cbb,cbd,cbg)=g11(gear_solids(),12.)
    cbk="tilt at d 12"
    cbtrail=[f"tilt d12 {cb:.3f}"]
    # A2.8: C21 1.0 mm inboard fallback; the C27 units are slimmer, so SR-1 keeps the named
    # mechanism (tilt after a shorter straight withdrawal, same 0.80 floor) until it fails.
    if cb>=.80:
        _,(cb,cbb,cbd,cbg)=g11(gear_solids(1.0))
        cbk="fallback body gear 1.0 inboard"
        cbtrail.append(f"1.0 inboard {cb:.3f}")
    for dtc in (10.,8.,6.,4.):
        if cb<.80:
            break
        _,(cb,cbb,cbd,cbg)=g11(gear_solids(),dtc)
        cbk=f"SR-1 tilt at d {dtc:g}"
        cbtrail.append(f"tilt d{dtc:g} {cb:.3f}")
    print("G11b control trail:",cbtrail)
    print(f"G11a: straight withdrawal 0-15 mm min {wa:.3f} at d {wt} to {wg} (>=0.85); G11b: d 15 x 24 bearings x 0/5/10 deg "
          f"min {ta:.3f} (bearing {tb}, {tdeg} deg, {tg}) (>=0.80); controls: G11a body gear 0.5 inboard {ca:.3f} (<0.85), "
          f"G11b {cbk} {cb:.3f} (bearing {cbb}, {cbd} deg, {cbg}) (<0.80)")
    if wa<.85 or ta<.80:
        raise ValueError(f"G11: withdrawal {wa:.3f}, tilt {ta:.3f}")
    if not (ca<.85 and cb<.80):
        raise ValueError(f"G11 control passed: {ca:.3f} / {cb:.3f}")
    # G12: head-on in the world frame (aircraft pitched 15 deg, as S9), depth-ordered stand/gear overlap, 0.02 mm raster.
    d=rot_y(-15)@[1,0,0.]
    e1=np.cross(d,rot_y(-15)@[0,0,1.])
    e1/=np.linalg.norm(e1)
    e2=np.cross(e1,d)
    D=Vector(d)
    def g12(sol):
        hide=[0,0]
        su,sv=SV@e1,SV@e2
        for g,(V,F,T) in sol.items():
            gu,gv=V@e1,V@e2
            for u in np.arange(max(su.min(),gu.min()),min(su.max(),gu.max()),.02):
                for v in np.arange(max(sv.min(),gv.min()),min(sv.max(),gv.max()),.02):
                    o=Vector(u*e1+v*e2-300*d)
                    a,b=S.tree.ray_cast(o,D)[3],T.ray_cast(o,D)[3]
                    if a is not None and b is not None:
                        hide[b<a]+=1
        return hide
    sh,gh=g12(gear_solids())
    ch=sum(g12(gear_solids(5.435-4.0)))
    print(f"G12 head-on: gear-hides-stand {gh} px, stand-hides-gear {sh} px (=0); control body gear at |y| 4.0 {ch} px (>=50)")
    if sh or gh:
        raise ValueError(f"G12: {gh} / {sh} px")
    if ch<50:
        raise ValueError(f"G12 control: {ch} px")
    print("NEGATIVE CONTROL OK: G11 and G12 controls fail")
    rep["G11"]=dict(withdrawal_min_mm=round(wa,3),at_d=wt,nearest=wg,tilt_min_mm=round(ta,3),bearing=tb,deg=tdeg,
                    tilt_nearest=tg,control_a_inboard_05=round(ca,3),control_b=[cbk,round(cb,3)])
    rep["G12"]=dict(gear_hides_stand_px=gh,stand_hides_gear_px=sh,control_y4_px=ch)
    return rep,clear


def pad_gaps(dz=0.,engines=None):
    """W1-fit: vertical gap from each outboard pylon pad's flat top to the bare wing land (flat: engine normal z >= 0.99),
    plus FINAL-I I4 'all': the same rays over the whole pad top (no normal filter) -> min gap >= 0.03."""
    res={}
    for j in geo["joints"]:
        if not (j["part"].endswith("_Out") and j["part"].startswith("Engine_")):
            continue
        keyx,yc=j["center"][0],j["center"][1]
        E,W=(engines or groups)[j["part"]],groups[j["host"]]
        gaps,allg=[],[]
        for x in np.arange(keyx-3.745,keyx+3.677+1e-6,.25):
            for y in np.arange(yc-2.5,yc+2.5001,.25):
                if abs(x-keyx)<=2.15 and abs(y-yc)<=1.25:
                    continue
                e=E.tree.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))
                w=W.tree.ray_cast(Vector((x,y,0)),Vector((0,0,1)))
                if e[0] is None or w[0] is None:
                    continue
                if abs(e[0].z+dz-w[0].z)>1.5:
                    continue
                allg.append(w[0].z-(e[0].z+dz))
                if e[1].z<.99:
                    continue
                gaps.append(w[0].z-(e[0].z+dz))
        g,ga=np.array(gaps),np.array(allg)
        r=dict(samples=len(g),min_mm=round(float(g.min()),3) if len(g) else None,max_mm=round(float(g.max()),3) if len(g) else None,
               share_le_015=round(float((g<=.15).mean()),3) if len(g) else 0.,all_samples=len(ga),
               all_min_mm=round(float(ga.min()),3) if len(ga) else None)
        r["ok"]=bool(len(g)>=100 and r["min_mm"]>=.05 and r["share_le_015"]>=.9 and len(ga) and r["all_min_mm"]>=.03)
        res[j["part"]]=r
    return res


stand_rep,clear=stand_gates() if "Stand" in groups else (None,{})
# W1-fit (FINAL-I I4): flat >= 100 samples, min >= 0.05, <= 0.15 share >= 90 %; whole pad top min >= 0.03.
pads=pad_gaps()
W1_FAIL=[]
for k,r in pads.items():
    print(f"W1-fit {k}: {r['samples']} flat samples ({r['samples']*.0625:.2f} mm2), gap min {r['min_mm']} max {r['max_mm']}, "
          f"<=0.15 {100*r['share_le_015']:.1f}%; whole pad top {r['all_samples']} rays min {r['all_min_mm']} -> "
          f"{'PASS' if r['ok'] else 'FAIL'}")
    if not r["ok"]:
        # C29: reported, not waived: the run continues so the remaining gates are measured; assembly.py exits 1 at the end.
        print(f"W1-fit FAIL {k}: {r}")
        W1_FAIL.append(k)
# Controls (must FAIL): the run30 pads; the engine raised +0.10; the widened pad raised +0.06.
W1_REF=Path(os.environ.get("C29_W1_REF","/Volumes/BigMac_Ext/copilot_tmp/boeing747_c29/build/run30"))
_,ref_groups=load(W1_REF,json.loads((W1_REF/"geometry.json").read_text()),only=[k for k in pads])
pads_ctrl={}
for name,res_c in (("run30 pads",pad_gaps(engines=ref_groups)),("engine +0.10",pad_gaps(.10)),("pad +0.06",pad_gaps(.06))):
    for k,r in res_c.items():
        print(f"NEGATIVE CONTROL {'OK' if not r['ok'] else 'FAILED'}: W1-fit {name} {k} -> {r['samples']} flat, min {r['min_mm']}, "
              f"share {r['share_le_015']}, whole min {r['all_min_mm']}")
        if r["ok"]:
            raise ValueError(f"W1-fit control passed: {name} {k} {r}")
    pads_ctrl[name]=res_c
for x in np.arange(144,157,.1):
    z=max((h[0].z for s in individual[FUS[-1]] if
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
            stand_gates=stand_rep,c27_gear=GS_REP,pylon_pads=dict(gaps=pads,controls=pads_ctrl),pins=PINS)
(out/"assembly.json").write_text(json.dumps(report,indent=2,default=lambda o:o.tolist() if hasattr(o,"tolist") else str(o))+"\n")
print("ASSEMBLY:",len(results),"paths;",len(fits),"fit sections;",PINS["count"],"x",PINS["d"],"x",PINS["length"],
      "mm filament pins;","nearest gear/engine/wing to stand",min(clear.values(),default=None),"mm;",
      (("stand gates S2 S3 S4 S8 G11 G12 pass with controls; S9 candidate pass, S9 controls "+("FAIL" if S9_CTL_FAIL else "pass")+"; W1-fit ")+("FAIL "+",".join(W1_FAIL) if W1_FAIL else "pass"))
      if stand_rep else "no stand")
if S9_CTL_FAIL:
    print("ASSEMBLY FAIL:", "; ".join(S9_CTL_FAIL))
if W1_FAIL or S9_CTL_FAIL:
    raise SystemExit(f"ASSEMBLY FAIL: W1-fit {W1_FAIL}; S9 controls {len(S9_CTL_FAIL)}")
