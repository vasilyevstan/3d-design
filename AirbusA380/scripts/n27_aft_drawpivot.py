"""Installed N trial: replace the dropping aft trunnion with a drawing hinge.

Use the real, registered door skin in its closed position. The hinge
withdraws forward, the door rotates, then the hinge returns into its
alternate-angle stop before the gear moves. The old long dropping spine is
NOT simply hidden for the photo. The new journal, opposed heads, runner,
frame and returned angular key are physical solids. Positive obstructions
are rejection witnesses; a collision-free sample is not a continuous proof.

python -B n27_aft_drawpivot.py RUN39_INSTALLED INDEX23 RUN40_UPPER RUN42_NOSE NEW_DIR [--internal]
No F7 archive, slicing or production credit.
"""
import sys
from pathlib import Path

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon,box as rect

from airborne import calibrate
from n27_centre_clevis import I,X,Y,Z,box,counts,cyl,digest,geom,load,put,read,slabz,tf,turn,volume,write_mesh
from n27_lock_skin import checked
from nose_profile import compare


def allof(ms):return geom().Manifold.batch_boolean(list(ms),geom().OpType.Add)
def hull(*ms):return geom().Manifold.batch_hull(list(ms))
def mv(x):a=I.copy();a[:3,3]=x;return a
def boxpair(m):return list(m.bounding_box()) if not m.is_empty() else []
def fileset(d,rec):return {n:load([d/q,h]) for n,(q,h) in rec.items()}

def clipped_z(m,lo,hi):
    """The kernel cannot trim an empty result with an unbounded bounding box.
    Test status BEFORE emptiness: an invalid Boolean is never an empty hit.
    """
    volume(m)
    if hi<=lo:raise ValueError("inverted slab")
    if m.is_empty():return m
    bounds=m.bounding_box()
    if bounds[2]>=hi or bounds[5]<=lo:return geom().Manifold()
    q=m.trim_by_plane(Z,lo) if bounds[2]<lo else m
    volume(q)
    if q.is_empty():return q
    q=q.trim_by_plane(-Z,-hi) if bounds[5]>hi else q
    volume(q)
    return q


def clip_controls():
    empty=geom().Manifold()
    for z in (-3.,4.):
        if volume(clipped_z(box([0,0,z],[1,1,1]),0.,1.))!=0.:raise ValueError("false slab hit")
    if volume(clipped_z(empty,0.,1.))!=0.:raise ValueError("empty in slab")
    # A thin but real protrusion must not be discarded by an epsilon or bbox gate.
    v=volume(clipped_z(box([0,0,1.249],[1,1,.50]),0.,1.))
    if abs(v-.001)>1e-10:raise ValueError(("missed 1 micron exposure",v))
    bad=empty.trim_by_plane(Z,0.)
    if bad.status()!=geom().Error.NoError:
        try:clipped_z(bad,0.,1.)
        except ValueError:pass
        else:raise ValueError("invalid input treated as empty")
    print(f"NEGATIVE CONTROL OK 0.001-mm projecting tab survives slab: {v:.6f} mm³",flush=True)


def cut(m,y):
    p=Polygon()
    for q in m.rotate([90,0,0]).slice(y).to_polygons():
        if len(q)>2:p=p.symmetric_difference(Polygon(q*[1,-1]))
    return p.intersection(rect(.01,-.4,26.99,19.5)).simplify(.015,preserve_topology=True)


def advance(p,x,z,a,dx=0.,dz=0.):
    q=affinity.rotate(p,-a,(x,z)) if a else p
    return affinity.translate(q,dx,dz) if dx or dz else q


def recipe(x,z,a,d):
    return dict(x=float(x),z=float(z),angle=float(a),draw=float(d),drop=.25)


def gear_vectors(r):
    p=np.asarray(r.get("park_xyz",[0.,0.,0.]))
    return np.array([-r["draw"],0.,-r["drop"]]),p


def poses(r,fine=False):
    P=np.array([r["x"],0.,r["z"]]);V,park=gear_vectors(r)
    n=13 if fine else 5
    return [(f"withdraw/{i}",mv(V*f),mv(V*f)) for i,f in enumerate(np.linspace(0,1,n))]+[
        (f"rotate/{i}",mv(V)@turn(P,t),mv(V)) for i,t in enumerate(np.linspace(0,r["angle"],2*n+1)[1:])]+[
        (f"return/{i}",mv(park+(V-park)*f)@turn(P,r["angle"]),mv(park+(V-park)*f))
        for i,f in enumerate(np.linspace(1,0,n)[1:])]


def shortlist(sheet,body,imm,gear,gearup,fopen,J):
    """Rank by real registered transverse sections. No sampled candidate
    can pass the installation gate on this model-selection heuristic."""
    data=[]
    for y in (-1.38,.001,1.83):
        sk,H,na,g,U,fo=(cut(m,y) for m in (sheet,imm,body,gear,gearup,fopen))
        wall=na.boundary.buffer(.45)&H
        # Every gear angle has the same Y station in this sweep.
        rot=[advance(g,J[0],J[2],t) for t in (0.,25.,50.,75.,98.,119.15)]
        data.append((sk,wall,H,U.union(fo),rot))
    rows=[]
    for x in (15.8,16.4,17.0,17.6):
        for z in (8.5,9.1,9.7):
            for a in (-77.,-84.,-91.):
                for d in (.75,1.35,2.0):
                    hit=soft=raw=0.
                    for sk,wall,H,st,rot in data:
                        for k in (0.,.5,1.):
                            zz=advance(sk,x,z,0,-k*d,-k*.25)
                            hit=max(hit,zz.intersection(wall).area);soft=max(soft,zz.intersection(st).area)
                        for t in (a*.25,a*.5,a*.75,a):
                            zz=advance(sk,x,z,t,-d,-.25)
                            hit=max(hit,zz.intersection(wall).area);soft=max(soft,zz.intersection(st).area)
                            raw=max(raw,zz.intersection(H).area)
                        for k in (.5,0.):
                            zz=advance(sk,x,z,a,-k*d,-k*.25)
                            hit=max(hit,zz.intersection(wall).area);soft=max(soft,zz.intersection(st).area)
                        for rr in rot:soft=max(soft,zz.intersection(rr).area)
                    rows.append((max(hit,soft)*12+3*hit+soft+.09*raw+.01*d,x,z,a,d,hit,soft,raw))
    return sorted(rows)


def metal(sheet,r,s):
    """One attached door + headed axle, one one-piece sliding bearing,
    and one backed, captive guide frame; no loose pin ends. Translation
    releases a real eccentric tooth from the two angular pockets.
    """
    P=np.array([r["x"],0.,r["z"]]);vx,park=gear_vectors(r)
    def journal(rad,l,h):
        lo,hi=sorted([s*l,s*h])
        return cyl(P,rad,lo,hi)
    def blk(x,y,z,dx,dy,dz):return box(P+[x,s*y,z],[dx,dy,dz])
    root=sheet^box([15.63,s*1.37,7.32],[.80,.72,1.5])
    shoulder=journal(1.13,1.08,1.82)
    shank=journal(.60,1.48,3.55)
    head=journal(1.14,3.13,3.66)
    arm=hull(root,blk(-.11,1.40,-.44,.68,.60,.77))
    internal="park_xyz" in r
    key=blk(-.16,3.39,1.17 if internal else .99,.69,.54,.84 if internal else .73)
    tied=allof([root,arm,shoulder,shank,head,key]);door=sheet+tied
    carrier=journal(1.36,2.09,2.86)-journal(.86,2.,2.94)
    shoe=blk(0.,2.475,1.59,1.34,1.40,.75)
    carriage=carrier+hull(blk(0.,2.475,1.07,.75,.69,.38),shoe)
    if internal:
        carriage-=journal(1.39,.79,2.079)+journal(1.98,2.871,3.95)
    # Do NOT use a convex hull between these end positions to subtract
    # the whole assembly: that would silently fill the rotating bore.
    land=blk(0.,2.475,1.70,2.28,2.55,1.77)
    body=hull(land,land.translate(vx))
    pocket=hull(shoe,shoe.translate(vx)).minkowski_sum(box([0,0,0],[.52,.52,.52]))
    opening=hull(blk(0.,2.475,.82,1.62,1.27,1.76),blk(0.,2.475,.82,1.62,1.27,1.76).translate(vx))
    rails=(body-pocket)-opening
    # Two distinct slot entries in the fixed reaction cheek. They fit the
    # closed/open lug and not an intermediate angle. Positive draw before
    # rotation is checked on exact engaged solids below.
    plate=blk(.06,3.395,.05,2.25,.78,3.43)
    die=journal(1.40,2.75,3.95)
    bare=plate-die
    for t in (0.,r["angle"]):
        k=tf(key,turn(P,t))
        bare-=hull(k,k.translate(vx)).minkowski_sum(box([0,0,0],[.46,.46,.46]))
    ground=rails+bare
    if internal:
        # A long freely translating bearing, indexed at BOTH ends. Its
        # forward/open catch is not the rear/closed catch teleported.
        gate2=plate.translate(park)
        body=rails+plate+gate2
        guard=box([0,0,0],[.32,.32,.32])
        circle=journal(1.145,3.125,3.665)
        ways=hull(circle,circle.translate(vx)).minkowski_sum(guard)
        blank=body-ways
        for angle,a,b in ((0.,np.zeros(3),vx),(r["angle"],park,vx)):
            k=tf(key,turn(P,angle));blank-=hull(k.translate(a),k.translate(b)).minkowski_sum(guard)
        blank-=journal(1.85,2.85,3.94).translate(vx)
        ground=blank-hull(carriage,carriage.translate(vx)).minkowski_sum(guard)
    return dict(A=door,door_hardware=tied,A_shuttle=carriage,raw_frame=ground),dict(
        panel_to_arm_purchase=volume(root^arm),arm_to_shoulder=volume(arm^shoulder),
        journal_diam_mm=1.20,sleeve_diam_mm=1.72,head_diam_mm=2.28,
        axial_plays_mm=[2.09-1.82,3.13-2.86],capture_radial_mm=1.14-.86)


def root_frame(frame,host):
    # Pick a real mounting land for each separate cheek. Keeping an
    # unrooted component as "fixed" is forbidden. No other owner is cut.
    from scipy.spatial import cKDTree
    vs=host.to_mesh64().vert_properties[:,:3];tree=cKDTree(vs);fix=[frame];bonds=[]
    for p in (q for q in frame.decompose() if volume(q)>1e-8):
        pre=volume(p^host)
        if pre>.11:bonds.append([pre,pre]);continue
        v=p.to_mesh64().vert_properties[:,:3];ds,ii=tree.query(v);opt=[]
        for i in np.argsort(ds)[:40]:
            rib=hull(box(v[i],[.87,.80,.85]),box(vs[ii[i]],[.92,.88,.90]))
            b1=volume(rib^p);b2=volume(rib^host)
            opt.append((min(b1,b2)-ds[i]*.05,b1,b2,rib))
        _,a,b,r=max(opt,key=lambda v:v[0]);fix.append(r);bonds.append([a,b])
    return allof(fix),bonds


def significant(m):return volume(m)>1e-10


def pocket_hosts(m,u,l,ix,sub,J,C,L,travel):
    """Local opposed stow pockets that include both concentric and hanging
    wheel positions. Circumscribed gauge at every spin, sampled stops plus
    a paid angular bound. Never claim this alone covers the full fault bank.
    """
    from n27_centre_clevis import xroll
    # Full tyre circumcircle, actual lateral limits. The positive gauge
    # includes unrestricted spin, 11° cock, .305 axial translation, the
    # observed .449 hanging stroke and .355 compression. Add .150 running
    # and .056 indexed latched play in addition, not in place of these.
    V=np.asarray(l["twin_wheel"].to_mesh64().vert_properties)[:,:3]-L
    radius=float(np.linalg.norm(V[:,[0,2]],axis=1).max());ym=float(abs(V[:,1]).max())
    sphere=geom().Manifold.sphere(max(np.linalg.norm(V,axis=1))+.025,80)
    poseset=[]
    for angle in (115.2,116.7,118.2,119.7):
        B=turn(J,angle)
        poseset.append(tf(sphere.translate(C),B))
    radius_arm=np.linalg.norm(C-J);sag=radius_arm*(1-np.cos(np.deg2rad(.75)))
    pad=.150+.056+.004+sag
    v=geom().Manifold.batch_hull(poseset)
    # Bounding the rotor by a sphere allows *any* orientation; use an
    # isotropic allowance here for the C/L/side translations after folding.
    gauge=v.minkowski_sum(geom().Manifold.sphere(np.hypot(travel,.305)+pad+.008,48))
    outside=box([13.,0,9.],[45.,25.,32.])-m["native"]
    protected=allof([m["guard"],m["pawlF"],m["camL"],m["camR"],u["O1-fixed"],
        *[load([sub/(k+".npz"),ix[k]["npz_sha"]]) for k in ("guideAL","guideAR","guideFL","guideFR","seatAL","seatAR","seatFL","seatFR")]])
    W=l["twin_wheel"]; wc=W.translate(C-L);B=turn(J,119.15)
    out={};info={}
    for k in ("hardL","hardR"):
        orig=m[k];rem=orig^gauge;wall=rem.min_gap(outside,4.);owners=volume(rem^protected)
        # If the full ball crosses a permanent guide or paid skin, use
        # the distinct honest endpoint-pair pocket, not a false float pass.
        choice="conservative sphere / recorded displacement budget"
        if wall<.60 or owners>1e-7:
            cover=[]
            for h in (-1,1):
                rim=cyl(C,(radius+.002)/np.cos(np.pi/360),*sorted([h*.625,h*(ym+.002)]))
                for ang in (118.90,119.40):
                    for zz in (0.,-travel,.355):
                        cover.append(tf(rim.translate(zz*Z),turn(J,ang)))
            q=geom().Manifold.batch_hull(cover).minkowski_sum(geom().Manifold.sphere(.22,48))
            rem=orig^q;wall=rem.min_gap(outside,4.);owners=volume(rem^protected)
            choice="level C/L/hanging envelope only; not cock/side-play acceptance"
        world=[tf(wc,B),tf(wc.translate(-travel*Z),B)]
        before=[volume(x^orig) for x in world]
        legal=wall>=.60 and owners<=1e-7 and volume(rem)>1e-6
        dst=orig-rem if legal else orig;out[k]=dst
        after=[volume(x^dst) for x in world]
        info[k]=dict(variant=choice,applied=bool(legal),stock_or_attempt_mm3=volume(rem),
            wall_mm=wall,protected_intersection_mm3=owners,before_C_hanging_mm3=before,after_C_hanging_mm3=after)
        if legal and (min(before)<.1 or max(after)>1e-7):raise ValueError(("stow pocket control",info[k]))
    return out,info


def target_recipes():
    # Solve the PARKED transformation at the actual bonded shelf, rather
    # than forcing the hinge back to its flight station at both angles.
    anchor=np.array([15.68,0,7.34]);rows=[]
    for x,z in ((18.00,9.90),(18.45,10.05),(18.85,10.12),(19.20,10.30)):
        for a,gx,gz in ((-100.,15.4,7.86),(-105.,15.55,7.98),(-109.,15.55,8.06),
                        (-111.,15.28,7.98),(-113.,15.15,7.88)):
            pos=np.array([x,0.,z]);Q=turn(pos,a)
            park=np.array([gx,0,gz])-(Q[:3,:3]@anchor+Q[:3,3])
            v=park*(1+1.00/abs(park[0]))
            rows.append(dict(x=x,z=z,angle=a,draw=-v[0],drop=-v[2],park_xyz=park.tolist(),
                             parked_anchor=[gx,0,gz]))
    return rows


def run(ref,sub,upper,lower,out,internal=False):
    out.mkdir(parents=True,exist_ok=False);(out/"mesh").mkdir()
    clip_controls()
    bd=checked([ref/"manifest.json","62393cfa033d2d2a7203c39ab60963e9a25fc9f891af2a50ce1e2bd4f78ba54d"])
    b=read(bd);m=fileset(ref,b["inputs"])
    p=read(checked([upper/"package.json","18e5c2d49de17ac76d8683f40a4cadc537fe2784004fc00db6ef4e5d4b9f25f9"]))
    n=read(checked([lower/"fit.json","af60c6a36dda458d5d8ef640bebd9ae099859653022d7836c4cb2c1cfb029bda"]))
    if p["source"][1]!=digest(bd) or n["upper"][1]!=digest(upper/"package.json"):
        raise ValueError("foreign wheel, upper or closure package")
    u=fileset(upper,p["assets"]);l=fileset(lower,n["assets"])
    H=allof([m["hardL"],m["hardR"]]);fixed=u["O1-fixed"];g=l["leg"];w=l["twin_wheel"]
    C,L,J=map(np.asarray,(b["C"],b["L"],b["J"]));B=turn(J,119.15);wc=w.translate(C-L)
    ix=read(checked([sub/"article.json","d6ada6c86570d42f02c2275eb45a55f8cc87a8ed8659ba1bfb102332d1b0bcd7"]))["files"]
    sh={}
    for k in ("A","F"):
        rec=ix[k+"skin"];nom=load([sub/(k+"skin.npz"),rec["npz_sha"]])
        sh[k]=m[k]^nom
        if volume(nom-sh[k])>5e-6 or len(counts(sh[k]))!=1:raise ValueError(("foreign panel skin",k))
    table=checked([ref.parents[1]/"A380-N27-seat.jdxX7R/overlay/seated21/series/native_O.npz",b["lineage"]["flight_table"]])
    with np.load(table,allow_pickle=False) as t:
        names=list(t["owner_names"]);M=t["active_local_to_FS_mm"]
        fm=M[214,names.index("F")]
        if M.shape[0]!=1812 or np.linalg.norm(fm-I)<1.:raise ValueError("not a forward door in the open phase")
    fopen=tf(m["F"],fm);up=tf(g+wc,B);leg=g+w
    obs=allof([fixed,m["guard"],m["pawlF"],m["camL"],m["camR"]])
    # ONLY retire aft hardware when a real replacement assembly is saved.
    # F, its original latch & cams, both halves, and the complete leg remain.
    cuts={}
    if internal:
        pc,cuts=pocket_hosts(m,u,l,ix,sub,J,C,L,n["first_contacts"]["hanging"][0]);m.update(pc);H=allof(pc.values())
        print(f"N stowed-wheel host pockets: {cuts}",flush=True)
    trials=[]
    recipes=[(r,[]) for r in target_recipes()] if internal else [
        (recipe(x,z,a,d),metrics) for _,x,z,a,d,*metrics in shortlist(sh["A"],m["native"],H,leg,up,fopen,J)[:5]]
    for r,metrics in recipes:
        for s in (-1,1):
            ms,dim=metal(sh["A"],r,s);own=ms["A"];gr=ms["raw_frame"];sc=ms["A_shuttle"]
            hit=volume((gr+sc+own)^fixed)+volume((gr+sc+own)^up)
            sweep=max(volume(tf(own,Q)^up) for _,Q,_ in poses(r)[::3])
            outside=volume(gr-m["native"])+volume(sc-m["native"])
            if internal:
                Q,S=poses(r)[-1][1:];hw=ms["door_hardware"]
                exposed=(tf(hw,Q)+tf(sc,S)+gr)-m["native"]
                exp=volume(exposed);low=clipped_z(exposed,0.,7.15)
                ht=volume(low);ext0=volume(hw-m["native"])
                face=max(volume(tf(sh["A"],P)^H) for _,P,_ in poses(r)[::4])
                downhit=volume(tf(own,Q)^leg);middle=volume((tf(own,Q)+tf(sc,S)+gr)^fixed)
                error=50*(exp+ext0+outside)+200*ht+2*downhit+3*face+hit+middle+sweep
                trial_metrics=[exp,ht,face,downhit,hit,middle,sweep]
            else:error=15*outside+hit+sweep+4*max(metrics[:2]);trial_metrics=metrics
            trials.append((error,r,s,ms,dim,trial_metrics))
    _,r,s,ms,dim,metrics=min(trials,key=lambda v:v[0]);gr,bonds=root_frame(ms.pop("raw_frame"),m["hardL" if s<0 else "hardR"])
    ms["A_frame"]=gr
    if internal:
        ms.update({k:m[k] for k in ("hardL","hardR")})
    asset={k:write_mesh(out,k,v) for k,v in ms.items()};ms=fileset(out,asset);frame=ms["A_frame"]
    # Reopen the issued geometry; all witnesses below use these owners.
    A,hw,shuttle=[ms[k] for k in ("A","door_hardware","A_shuttle")]
    E=box([13.,0,9.],[45.,25.,32.])-m["native"]
    path=poses(r,True);down,park=path[-1][1:]
    legacy_d={k:tf(m[k],np.array(b["down_curtain"].get(k,I))) for k in ("A","F","bridge","pawlA","pawlF","camL","camR")}
    def profile(hardware,whole=False):
        owners={"strut":g}
        for k,o in hardware.items():
            if not significant(o) or o.bounding_box()[2]>7.15:continue
            e=clipped_z(o if whole else o-m["native"],.0,7.15)
            if significant(e):owners[k]=e
        return compare(calibrate(),owners)
    old=profile({"bridge":legacy_d["bridge"]})
    parked={"A_hardware":tf(hw,down),"A_shuttle":tf(shuttle,park),"A_frame":frame,"O1_fixed":fixed,
            "F_non_sheet":m["F"]-sh["F"],**{k:m[k] for k in ("pawlF","camL","camR","guard")}}
    # A cutout is not an occluder. Report a conservative ALL-mechanism
    # silhouette without discarding hardware behind a hypothetical solid OML.
    # The independent guard is the skin-thickness keepout, not a moving fitting.
    omp=profile(parked);raw={k:v for k,v in parked.items() if k!="guard"}
    comp=profile(raw,whole=True);old_uncut=profile({"bridge":legacy_d["bridge"]},whole=True)
    nband=lambda c:sum(q["passed"] for q in c["bands"])
    if nband(old)!=6 or old["passed"] or old_uncut["passed"]:raise ValueError("original deployed bridge falsely fits")
    print(f"NEGATIVE CONTROL OK old bridge: {nband(old)}/15. New complete N-L4 "
          f"{nband(comp)}/15, caps {comp['dx_mm']:.5f}/{comp['width_mm']:.5f}/{comp['asymmetry_mm']:.5f}; "
          "upper three 1.99 mm DESIGN LIMITS, not observations",flush=True)
    peaks={};shell_hits=[]
    def mark(key,stage,a,c):
        h=a^c;v=volume(h)
        if key not in peaks or v>peaks[key]["mm3"]:
            peaks[key]=dict(mm3=v,stage=stage,bounds=boxpair(h) if v>1e-9 else [])
        return h,v
    for name,Q,S in path:
        actual=tf(A,Q);sk=tf(sh["A"],Q);sl=tf(shuttle,S)
        for key,c in (("locked gear",up),("fixed O1",fixed),("forward panel open",fopen),
                      ("remaining forward hardware",obs),("track",frame),("shuttle",sl)):
            mark("door/"+key,name,actual,c)
        for label,mvpart in (("door",actual),("sheet",sk),("shuttle",sl)):
            h,v=mark(label+"/native halves",name,mvpart,H)
            if v>1e-7:
                depth=h.min_gap(E,3.)
                shell_hits.append(dict(owner=label,stage=name,mm3=v,remaining_wall_mm=depth,xyz=boxpair(h)))
        for key,v in (("track",frame),("locked gear",up),("fixed O1",fixed),("F open",fopen)):
            mark("shuttle/"+key,name,sl,v)
    parkedsolid=tf(A,down)+tf(shuttle,park)+frame
    for a0 in np.linspace(0,119.15,61):
        Q=turn(J,a0);gear=tf(g+(w if a0==0 else wc),Q)
        mark("parked door/operating leg",f"gear/{a0:.5f}",tf(A,down),gear)
        mark("parked structure/operating leg",f"gear/{a0:.5f}",tf(shuttle,park)+frame,gear)
    mark("parked/closed forward door","down",parkedsolid,m["F"])
    for name,owner in (("strut",tf(g,B)),("wheel",tf(wc,B))):
        for k,c in (("A",A),("shuttle",shuttle),("frame",frame),("F",m["F"]),("hardL",m["hardL"]),
                    ("hardR",m["hardR"]),("fixed O1",fixed)):
            mark("flight/"+name+"/"+k,"flight",owner,c)
    lost=volume(sh["A"]-A);thin=min((v["remaining_wall_mm"] for v in shell_hits),default=None)
    depthworst=min(shell_hits,key=lambda q:q["remaining_wall_mm"],default=None)
    problem=max(peaks.items(),key=lambda z:z[1]["mm3"])
    if lost>1.e-7 or min(dim["arm_to_shoulder"],dim["panel_to_arm_purchase"])<.05:
        raise ValueError(("lost sheet or arm",lost,dim))
    blocks=[k for k,q in peaks.items() if q["mm3"]>1e-7]
    print(f"N parked draw hinge x,z={r['x']:.3f},{r['z']:.3f} {s:+d}; {r['draw']:.2f} mm forward, "
          f"{r['drop']:.2f} down, {r['angle']:.1f}° swing then return; attached buys "
          f"{dim['panel_to_arm_purchase']:.5f}/{dim['arm_to_shoulder']:.5f} mm³; "
          f"material lost from retained skin {lost:.9g}",flush=True)
    print(f"N installed obstruction {problem}; worst wall {depthworst}; "
          f"actual parked angle through gear {peaks['parked door/operating leg']}",flush=True)
    # Wrong assembly and weak-retention controls on actual material.
    kick=volume(tf(A,turn(np.array([r['x'],0,r['z']]),35.))^frame)
    nohead=cyl(np.array([r["x"],0,r["z"]]),.86,-4.5,4.5)
    far=slabz(hw,-1,22).trim_by_plane(s*Y,3.18)-nohead
    if volume(far)<.10:raise ValueError("no captive axle-head material")
    print(f"NEGATIVE CONTROL OK omit the outer capture flange: remove {volume(far):.6f} mm³ beyond bore; "
          f"wrong +35° turn {kick:.6f} mm³ ({'blocks' if kick>1.e-7 else 'FAIL: no block'}; not a lock qualification)",flush=True)
    put(out/"fit.json",dict(source=[str(bd),digest(bd)],indexed=ix["Askin"]["npz_sha"],upper=n["upper"],
        lower=[str(lower/"fit.json"),digest(lower/"fit.json")],forward_table=[str(table),digest(table)],assets=asset,
        selected=r,hand=s,dimensions=dim,wheel_pockets=cuts,component_counts={k:len(counts(v)) for k,v in ms.items()},
        frame_to_host_bonds=bonds,candidates=[dict(r=q[1],hand=q[2],section_scores=q[5],rank=q[0]) for q in trials],
        old_profile=old,old_unclipped_profile=old_uncut,registered_profile=comp,exterior_only_diagnostic=omp,
        above_band_or_unclipped_min_z_mm={k:v.bounding_box()[2] for k,v in raw.items()},
        panel_loss_mm3=lost,peaks=peaks,
        worst_wall=depthworst,wall_witnesses=shell_hits,blocked=blocks,key_wrong_order_mm3=kick,
        removed_flange_mm3=volume(far),qualifies=False,scope="CAD-only. Contacts here are forbidden collisions, "
        "not swept or lock qualification. No pass inferred from finite no-hit samples, positive latch unaudited, "
        "no historical or live F7, no settled journal play, no structural, deposition or five-unit credit."))
    return 1 if blocks or not comp["passed"] else 2


if __name__=="__main__":
    args=sys.argv[1:];internal=args[-1:]==["--internal"]
    if internal:args=args[:-1]
    sys.exit(run(*(Path(s).resolve() for s in args),internal=internal))
