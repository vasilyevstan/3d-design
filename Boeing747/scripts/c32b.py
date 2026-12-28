"""B1–7 on the actual installed C32 solids, with the undropped 6118e3d control."""
from pathlib import Path
import os,sys,json,hashlib
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from c32wing import BASE, TABLE, FIVE, WINGS, DROP, split, PROFILE, insert_masks, delta, JOINT, S, BREAK, rim
from c32fair import wf
import c32wing as W

targets=np.array([[25,18.36,.50],[30,19.72,.50],[34.375,20.40,.30],
                  [40,21.50,.50],[44,23.20,.50],[50,24.33,.50],[60,25.85,.50]])
LOWER_LIMIT=15.5
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
lines=[]


def check(name,ok,neg_ok,msg):
    line=f'GATE {name} {"PASS" if ok else "FAIL"} / {"NEGATIVE CONTROL OK" if not neg_ok else "CONTROL BROKEN"}: {msg}'
    print(line,flush=True)
    lines.append(line)


def edges(kit):
    ret=[]
    for name in (FIVE,*WINGS):
        m=trimesh.load(kit/"stl"/name)
        ret.append(m.vertices[m.edges_unique])
    return np.vstack(ret)


def outline(e,ys):
    """Min/max over x: extrema on an STL section occur on triangle edges."""
    y0,y1=e[:,:,1].min(axis=1),e[:,:,1].max(axis=1)
    a,b=e[:,0,:],e[:,1,:]
    answer=[]
    for y in ys:
        j=np.flatnonzero((y0<=y)&(y1>=y)&(y1>y0))
        z=a[j,2]+(b[j,2]-a[j,2])*(y-a[j,1])/(b[j,1]-a[j,1])-TABLE
        answer.append([z.min(),z.max()])
    return np.array(answer)


def fairing(old,new,sign,drift,negative_drift):
    """Audit the C31c operand and the exposed post-Boolean shell separately.
    A hidden ring vertex must be strictly inside, never missing in air.
    """
    from c32fair import rings,station_wf
    from c32shape import mesh
    r=rings().reshape(-1,3)
    r=r[(r[:,1]*sign>=20.31)&(r[:,1]*sign<=24.5)]
    amended=json.loads((new/"geometry.json").read_text())["c32_top"].get("root") is not None
    if amended:
        # AM33 limits the ring inventory to the actual visible belly.
        # Keep the complete front outline check (even above the cut).
        r=r[r[:,2]-TABLE<=18.73]
    expected=93 if amended else 201
    def audit(folder,lift=0.):
        rows=[]
        covered=[]
        for part in (5,22):
            orig=mesh(old,part)
            m=mesh(folder,part)
            if lift: m.apply_translation((0,0,lift))
            d,i=cKDTree(orig.vertices).query(r)
            v=orig.vertices[i[d<.005]]
            dist=cKDTree(m.vertices).query(v)[0]
            exposed=dist<=.005
            q=v[~exposed]
            inside=m.contains(q) if len(q) else np.zeros(0,bool)
            depth=trimesh.proximity.closest_point(m,q)[1] if len(q) else np.empty(0)
            buried=inside&(depth>.005)
            covered.extend(np.c_[q,depth,buried].tolist())
            rows.append([part,len(v),int(exposed.sum()),float(dist[exposed].max()) if exposed.any() else None,
                         int(buried.sum()),int((~buried).sum()),float(depth.min()) if len(q) else None])
        return rows,covered
    good,hidden=audit(new)
    bad,_=audit(new.parent/"b18")
    def exact(rows):
        return sum(q[1] for q in rows)==expected and all(q[2]==q[1] for q in rows)
    def intact(rows):
        return sum(q[1] for q in rows)==expected and all(q[5]==0 for q in rows)
    section=station_wf(W.upper_dz)
    x,base,now,fault,excess,local=section.T
    check(f"AM31 lower {sign}",drift<=.005,negative_drift<=.005,
          f"pitch .01 Δ {drift:.8f}; trimmed b18 Δ {negative_drift:.6f}")
    check(f"AM31 rings {sign}",exact(good),exact(bad),
          f"part/count/unchanged/Δ/buried/lost/min depth {good}; b18 {bad}")
    # After AM33, b18 buries (rather than removes) its five displaced
    # low vertices. Translate the shell off the reference belly as the
    # material-loss fault, and still report b18's containment result.
    lost=audit(new,.75)[0] if amended else bad
    check(f"AM31 fairing material {sign}",intact(good),intact(lost),
          f"lost {sum(q[5] for q in good)}; b18 lost {sum(q[5] for q in bad)}"
          +(f"; shell +.75 lost {sum(q[5] for q in lost)}" if amended else ""))
    check(f"WF {sign}",np.all(excess<=.05),np.all(fault<=base+.05),
          f"FAIR_TOP 12.3, X128:2:226 station peak {now.max():.6f} vs {base.max():.6f}; "
          f"excess per station {excess.round(6).tolist()}; installed1 untrimmed {fault.max():.6f} "
          f"Δ {max(fault-base):.6f}; max local growth {local.max():.6f}")
    (new/f"fair{sign}.json").write_text(json.dumps(dict(
        stations="X,6118e3d,current,installed1+12.3,excess,pointwise growth",
        wf=section.tolist(),rings=good,unmatched_xyz_depth_inside=hidden,trimmed=bad),indent=1))
    return base,now,fault


def profile(old,new,rejected):
    yz=targets[:,0]
    control=edges(old)
    actual=edges(new)
    negative=edges(rejected)
    sweep=np.linspace(25,66,821)
    def fits(a,b):
        err=a[:,0]-targets[:,1]
        upper=(abs(a[2,1]-W.target(yz[2]))<=.15 if W.FIX2 else a[2,1]<=31.30)
        return np.all(err>=-targets[:,2]) and np.all(err<=np.where(yz==60,.70,targets[:,2])) and upper and \
            np.all(a[:,1]<=b[:,1]+1e-6) and abs(a[2,0]-7-13.38)<=.30 and abs((a[2,0]-7)/6.28-2.14)<=.1
    def smooth(z,baseline):
        steps=np.diff(z,axis=0)
        deg=np.degrees(np.arctan(steps/.05))
        mid=sweep[:-1]+.025
        absolute=(mid>28.75)&((mid<39.70)|(mid>40.90))
        upper=abs(deg[absolute,1]).max()
        added=(deg[:,1]-np.degrees(np.arctan(np.diff(baseline[:,1])/.05))).max()
        ok=steps[:,0].min()>=0 and np.all(abs(steps)<=.10) and deg[:,0].max()<=LOWER_LIMIT and upper<=10 and added<=8
        if W.FIX2:
            # AM27 replaces the upper slope with S02 (also tests the
            # full 21.02..25 fillet). AM28 extends only the rim interval.
            limit=np.where(W.BLEND&(mid>=37)&(mid<=43),20.,LOWER_LIMIT)
            ok=steps[:,0].min()>=0 and np.all(abs(steps)<=.10) and np.all(deg[:,0]<=limit)
        return ok,added,upper
    def peaks(z,lo,hi):
        mask=(sweep>=lo)&(sweep<=hi)
        return np.degrees(np.arctan(np.max(abs(np.diff(z[mask],axis=0)),axis=0)/.05)).round(4).tolist()
    for sign in (-1,1):
        pre,post,bad=(outline(e,yz*sign) for e in (control,actual,negative))
        raw,trace,wrong=(outline(e,sweep*sign) for e in (control,actual,negative))
        # The exact new seam is represented by single-precision STL
        # vertices. Round the original edge/plane hits to the identical
        # precision before taking their maximum (also tested by B3).
        raw[-1]=np.float32(raw[-1]+TABLE).astype(float)-TABLE
        check(f"G-B1 {sign}",fits(post,pre) and np.max(trace[:,1]-raw[:,1])<=1e-6,fits(pre,pre) or fits(bad,pre),
              f'lower {post[:,0].round(4).tolist()} upper {post[2,1]:.5f}; exposed {post[2,0]-7:.5f} ratio {(post[2,0]-7)/6.28:.5f}; off {pre[2,0]:.5f}, B1@44 {bad[4,0]:.5f}')
        # AM9: read actual undisturbed lower skin on either side of the
        # mouth, not the local lip. Retain the entire upper outline.
        skin=trace.copy()
        band=(sweep>=30.69)&(sweep<=38.06)
        bare=actual[(rim(actual)>.5).all(1)]
        skin[band,0]=outline(bare,sign*sweep[band])[:,0]
        abrupt=np.where((sweep>=50)[:,None],raw,skin)
        ok,added,upper=smooth(skin,raw)
        neg,nadd,_=smooth(wrong,raw)
        check(f"G-B2 {sign}",ok,neg or smooth(abrupt,raw)[0],
              f'pitch .05, peak skin degrees lower/upper {peaks(skin,25,66)}; upper added {added:.5f}, outside fillet+joint {upper:.5f}, step {abs(np.diff(skin,axis=0)).max():.5f}, old 30..66 {peaks(wrong,30,66)} added {nadd:.5f}, cut {np.diff(abrupt[:,0]).max():.5f}')
        m=trimesh.load(old/"stl"/FIVE)
        points=m.vertices[insert_masks(m.vertices)[0]&(sign*m.vertices[:,1]>0)]
        lip=abs(W.lower_dz(abs(points[:,1]))+DROP).max()
        fail=abs(delta(points[:,1])+3.60).max()
        # Any triangle with a rigid mouth end has to return to the skin
        # by .50 mm. Check all endpoints of the one-ring of the mouth.
        m=trimesh.load(new/"stl"/FIVE)
        a=m.triangles
        region=(rim(a)<.0001)&(sign*a[:,:,1]>0)&(a[:,:,2]<23.06)
        reach=rim(a[region.any(axis=1)]).max()
        check(f"RIM {sign}",lip<=.4 and reach<=.50 and (skin[:,0]-trace[:,0]).max()<=.40,fail<=.4,
              f'lip {lip:.6f}, outline {max(skin[:,0]-trace[:,0]):.6f}, reach {reach:.6f}; −3.600 lip {fail:.6f}')
        # Extend into the fuselage colours at the inboard end of the ellipse.
        def lower(kit):
            meshes=[trimesh.load(kit/"stl"/FIVE),trimesh.load(next((kit/"stl").glob("Fuselage_Fore_22_*")))]
            return outline(np.vstack([m.vertices[m.edges_unique] for m in meshes]),sign*np.linspace(20.31,24.5,420))[:,0]
        drift=abs(lower(old)-lower(new)).max()
        if W.FIX2 and W.FAIR_MODE=="12.3":
            base,trim,fault=fairing(old,new,sign,drift,abs(lower(old)-lower(new.parent/"b18")).max())
        else:
            base,trim,fault,loss=wf()
            check(f"WF {sign}",drift<=.10 and np.all(trim<=base+1e-7),np.all(fault<=base+1e-7) or loss<=.10,
                  f'AM4 FB1 lower Δ {drift:.6f}, FAIR_TOP 10.647 primary loss >= {loss:.5f}; x88..103 max baseline/trim/12.3 control {base.max():.5f}/{trim.max():.5f}/{fault.max():.5f} mm')
        (new/f"sections{sign}.json").write_text(json.dumps(dict(span=sweep.tolist(),source=raw.tolist(),rec=trace.tolist(),skin=skin.tolist(),negative=wrong.tolist(),wf=[x.tolist() for x in (base,trim,fault)])))


def envelope(old,name,src,a,b,inboard):
    """AM19. The box follows the rigid insert (not the aircraft axes).
    Regenerate from the source so candidate edits cannot enlarge it.
    Cut against the mouth before dilating .05 in aircraft X,Y,Z.
    """
    import c32seam as F
    from c32wing import change
    from scipy.spatial import ConvexHull
    side=np.sign(src.centroid[1])
    def rec(t,panel):
        m=change(t,panel)
        return F.handed(F.mf.Manifold(F.mf.Mesh64(np.array(m.vertices),np.array(m.faces,dtype=np.uint64))),side)
    panel=rec(src,True)
    _,_,key,_=F.transplant(rec(trimesh.load(old/"stl"/FIVE),False),panel)
    corners=np.array(key.to_mesh64().vert_properties[:,:3])
    q=corners@F.R
    aligned=F.box(q.min(0),q.max(0)).transform(np.c_[F.R,np.zeros(3)]).trim_by_plane((0,-1,0),-66.005)
    env=aligned.minkowski_sum(F.box([-.05]*3,[.05]*3))
    air=(env.minkowski_sum(F.mf.Manifold.sphere(.60/np.cos(np.pi/32)**2+.001,32))-panel).volume()
    aabb=(F.box(corners.min(0)-.05,corners.max(0)+.05)-panel).volume()
    planes=ConvexHull(env.to_mesh64().vert_properties[:,:3]).equations
    def keep(x,dx=0.):
        pts=x*[1,side,1]-[dx,0,0]
        return (pts@planes[:,:3].T+planes[:,3]>1e-7).any(1)
    def same(x,y,dx=0.):
        other=y[keep(y,dx)]
        return len(x)==len(other) and cKDTree(other).query(x)[0].max()<=1e-6 and cKDTree(x).query(other)[0].max()<=1e-6
    seam=a[abs(a[:,1])==66]
    # A real perimeter point cannot be within .10 of the footprint:
    # the internal wall alone is >= .60. Add a paired cap station there
    # to both sets, then nudge it only on the candidate side.
    cap=corners[np.isclose(corners[:,1],66)]
    probe=cap[np.argmax(cap[:,0])]*[1,side,1]+[.10,0,0]
    paired=np.vstack((a,probe))
    assert same(paired,np.vstack((b,probe)))
    moved=same(paired,np.vstack((b,probe+[0,0,.01])))
    shift=same(a,b,1.)
    extra=b[~keep(b)]
    ok=(same(a,b) and len(seam)==(170 if side<0 else 165) and len(extra)==4 and
        len(inboard)==4 and not keep(inboard).any() and
        np.all(abs(abs(extra[:,1])-66)<=.005) and abs(air)<5e-7)
    check("AM19 "+name,ok,moved or shift or aabb<5e-7,
          f"seam {len(seam)}, exempt {len(extra)} on seam + {len(inboard)} inboard, tongue box +.05 +.60 air {air:.8f}; "
          f"cap probe X+.10 Z+.01 accepted={moved}, box X+1 accepted={shift}, world AABB outside {aabb:.6f}; "
          f"AM23 trimmed corners XYZ before .05 dilation {np.round(aligned.to_mesh64().vert_properties[:,:3]*[1,side,1],6).tolist()}")
    return b[keep(b)],extra


def identity(old,new,d):
    def vertices(folder,name):
        return trimesh.load(folder/"stl"/name).vertices
    def dist(a,b):
        assert len(a)==len(b)
        if not len(a): return 0.
        return max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
    hashes={p.name:[sha(p),sha(new/"stl"/p.name)] for p in sorted((old/"stl").glob("*.stl"))}
    changed={n for n,(a,b) in hashes.items() if a!=b}
    allowed={*WINGS,FIVE}
    allowed.update(n for n in hashes if n.startswith(("Gear_L_","Gear_R_")) or
                   n.startswith("Fuselage_Fore_") and int(n.split("_")[2]) in (1,2,3,4,19,22))
    errors=[]
    joint_corners=[]
    for name in WINGS:
        a,b=(vertices(k,name) for k in (old,new))
        src=trimesh.load(old/"stl"/name)
        plane=66.*np.sign(src.centroid[1])
        # Demand both the original vertex set strictly outboard and the
        # full set including the exact interpolated edge/plane crossings.
        errors.append(dist(a[abs(a[:,1])>66],b[abs(b[:,1])>66]))
        cut=split(src,[plane]).reshape(-1,3).astype("f")
        a=np.unique(cut[abs(cut[:,1])>=66],axis=0)
        inboard=b[abs(b[:,1])<66]
        b=b[abs(b[:,1])>=66]
        if "c32_seam" in d:
            b,more=envelope(old,name,src,a,b,inboard)
            joint_corners.append(more.tolist())
        errors.append(dist(a,b))
        if name==WINGS[0]:
            wrong=b.copy()
            wrong[abs(abs(b[:,1])-70)<1.,2]+=.05
            ctl=dist(a,wrong)
    for name in changed:
        if name.startswith("Fuselage_Fore_"):
            a,b=(vertices(k,name) for k in (old,new))
            # Seam at x=263.8821. Also demand all original points within
            # 10.88 mm of it; strip cuts can add collinear vertices there.
            errors.append(cKDTree(b).query(a[a[:,0]>=253])[0].max(initial=0.))
            for selector in (lambda v:abs(v[:,1])<=20.31,lambda v:v[:,0]>=263.88):
                errors.append(dist(a[selector(a)],b[selector(b)]))
    orig=json.loads((old/"geometry.json").read_text())
    panes=sum(len(q) for k in ("windows","door_windows") for q in d[k].values())
    same=all(orig[k]==d[k] for k in ("colors","scale","windows","door_windows"))
    check("G-B3",same and panes==163 and not(changed-allowed) and max(errors)<=1e-6 and
          all("PASS / NEGATIVE CONTROL OK" in ln for ln in lines if "GATE AM19" in ln),ctl<=1e-6,
          f'{len(hashes)-len(changed)} SHA identical; {panes} panes; outboard/seam/socket worst {max(errors):.8f}; nudge {ctl:.5f}; changed {sorted(changed)}; additional FB1 key corners at 66 {joint_corners}')
    (new/"identity.json").write_text(json.dumps(hashes,indent=1))


def rigid(old,new,H,wings,seats):
    err=[]
    spreads=[]
    seam=json.loads((new/"geometry.json").read_text()).get("c32_seam")
    for name in [FIVE,*WINGS]:
        m,k=[H.load(root/"stl"/name) for root in (old,new)]
        sk,slot,key=insert_masks(m.vertices)
        for mask,motion in ([(sk,-DROP),(slot,JOINT)] if name==FIVE else [(key,JOINT)]):
            if seam and mask is not sk: continue
            points=m.vertices[mask]
            assert len(points)>0
            err.append(cKDTree(k.vertices).query(points+[0,0,motion])[0].max())
            spreads.append(np.ptp(delta(points[:,1])))
        if name==FIVE:
            stub=H.kern(k.vertices,k.faces)
            orig=H.kern(m.vertices,m.faces)
    r=.60/np.cos(np.pi/16)**2+.001
    ball=H.md.Manifold.sphere(r,16)
    air=[]
    ctrl=[]
    for sign,hand in ((-1,"L"),(1,"R")):
        # Recover the actual void from the original lined mortise, not
        # the pre-liner rectangular cutter. Exempt the open end only.
        y1,y2=sorted((sign*13.45*S,sign*18.5*S))
        raw=H.G.box(73.38*S,82.32*S,y1,y2,10.98*S,13.3*S)
        if seam:
            import c32seam as F
            from c32wing import change
            def rec(path,panel):
                m=change(H.load(path),panel)
                return F.handed(H.md.Manifold(H.md.Mesh64(np.array(m.vertices),np.array(m.faces,dtype=np.uint64))),sign)
            wing=WINGS[int(sign>0)]
            _,sl,key,_=F.transplant(rec(old/"stl"/FIVE,False),rec(old/"stl"/wing,True))
            # Registered STL wall stock must be measured from the actual
            # float32 faces, not from a double-precision void a few microns
            # inside the solid. Check every transformed void corner first.
            sm=F.handed(sl,sign).to_mesh64()
            err.append(cKDTree(H.load(new/"stl"/FIVE).vertices).query(sm.vert_properties)[0].max())
            slot=H.kern(sm.vert_properties,sm.tri_verts)
            blade=F.load(new/"stl"/wing)
            actual=F.handed(blade,sign).trim_by_plane((0,-1,0),-66)
            shift=seam[wing[:6]]
            a=key.to_mesh64().vert_properties
            b=actual.to_mesh64().vert_properties
            err.append(cKDTree(b).query(a)[0].max())
            air.append(H.vol(slot^stub))
            d=np.array(shift["R"])[:,1]
            key=F.handed(key,sign)
            sweep=key.hull()+key.translate(d*[1,sign,1]*12)
            inter=(sweep.hull()^stub).volume()
            bad=(key.translate((0,0,.50))^stub).volume()
            check("FB1 insertion "+hand,abs(inter)<.0000005 and abs((blade^stub).volume())<.0000005,
                  bad<.0000005,f'swept {inter:.8f}, seated {(blade^stub).volume():.8f}; +.50 {bad:.6f}')
        else:
            slot=(raw-orig).translate((0,0,JOINT))
        wall=(slot.minkowski_sum(ball)-slot).trim_by_plane((0,-sign,0),-(66 if seam else BREAK)+.60)
        air.append(H.vol(wall-stub))
        name=f"Gear_{hand}_Wing"
        socket=H.C.socket_cut(name)[0]
        wall=(socket.minkowski_sum(ball)-socket).trim_by_plane((0,0,1),H.seat_z(name)+.60)
        air.append(H.vol(wall-stub))
        ctrl.append(H.vol(wall-orig))
    check("G-B4r",max(err)<=.005 and max(air)<5e-7 and all(seats(v) and v["wall_air"]<5e-7 for v in wings),
          min(spreads)<=.010 or min(ctrl)<5e-7,
          f'Δ errors socket/slot/L+R tongue {np.round(err,8).tolist()}, .60 stock air {np.round(air,8).tolist()}; nonrigid spreads {np.round(spreads,5).tolist()}, dropped in old {np.round(ctrl,5).tolist()}')


def main(old,new,rejected):
    os.environ["C31_K"]="1.25"
    os.environ["C31_BASE_GEO"]=str(new.resolve()/"geometry.json")
    import c31hostfit as H
    import c31stance as Q
    import c31stand as T
    profile(old,new,rejected)
    if W.FIX2:
        from c32shape import shape
        shape(old,new,new.parent/"installed1",check)
    hosts,d=H.host_bodies(new)
    before,_=H.host_bodies(old)
    identity(old,new,d)
    def solid(file):
        m=H.load(file)
        k=H.kern(m.vertices,m.faces)
        # Legacy truck whites have a tangent rail/boss edge. Require the
        # manifold kernel to disambiguate it with no material gain or loss.
        assert k.status()==H.md.Error.NoError and abs(k.volume()-m.volume)<1e-6 and k.volume()>0
        return k
    def fit(folder,side,h):
        name=f"Gear_{side}_Wing"
        leg=solid(next((folder/"stl").glob(f"{name}_1*")))
        return H.measure(name,leg,h)
    def seats(v):
        return v["static"]<.0000005 and v["insert"]<.0000005 and abs(v["contact"]/8.3983-1)<=.01 and v["seat_plane_ok"]
    wings=[fit(new,k,hosts) for k in "LR"]
    rigid(old,new,H,wings,seats)
    wrong=fit(old,"L",hosts)
    no_skin=fit(new,"L",before)
    check("G-B4",all(seats(q) for q in wings),seats(wrong),
          f'insert/static {[ (q["insert"],q["static"]) for q in wings ]} contacts {[q["contact"] for q in wings]}; old leg {wrong["static"]:.5f} mm3')
    base=Q.read_kit(new)
    pts=Q.supports(base)
    def status(short):
        kap={k:base[g]["kappa"] for k,g in zip(("BL","BR","WL","WR"),Q.MAINS)}
        if not short:
            for k in ("WL","WR"): kap[k]-=DROP
        travel=min(base[g]["T_cad"] for g in Q.MAINS[2:])-Q.TW_DEP
        return Q.summary(Q.table(pts,kap,travel,.05,210.36,pts["BR"][1],pts["WR"][1],Q.wing_tip_y(new)))
    good,bad=status(True),status(False)
    flats=[z for x in base.values() for z in x["flats"]]
    check("G-B5",not Q.mesh_checks(base) and len(flats)==18 and max(map(abs,flats))<=.02 and not good["fails"] and good["tip_max"]<=4,
          bad["fails"]==0,f'loaded {len(flats)} flats max {max(map(abs,flats))}, {good}; wrong length {bad["fails"]}/32 fail')
    # The lower door outline is frozen by AM4. Bound its vertical residual
    # by deducting the entire crown movement plus the projected WF trim.
    samples=[q for q in d["fg1"]["samples"] if q["t"] is not None and
             20.31<abs(q["p"][1])*d["scale"]<66 and
             (q["group"].startswith("Wing_") or 129<q["p"][0]*d["scale"]<252)]
    residual=min(q["t"]-q["share"]*q["d"]-(3.65+wf()[0].max() if q["group"]=="Fuselage" else 0.) for q in samples)
    air=max(q["wall_air"] for q in wings)
    check("G-B6",air<=1e-3 and residual>=.6,no_skin["wall_air"]<=1e-3,
          f'{len(samples)} FG1 stations residual bound {residual:.5f}; .45 socket envelope air {air:.6f} mm3, dropped socket in old host {no_skin["wall_air"]:.6f}')
    spec=d["stand31"]
    neck=T.post(T.stand_body_q(spec["neck_cut_z"]),spec["pivot"])
    stand=solid(next((new/"stl").glob("Stand*")))
    def clearance(folder,hb,dz):
        parts=[m for _,_,m in hb]+[solid(f) for f in (folder/"stl").glob("Gear*")]
        dist=min(neck.min_gap(m.translate((0,0,dz)),5) for m in parts)
        intr=sum(H.vol(stand^m.translate((0,0,dz))) for m in parts)
        return dist,intr
    a,b,c=clearance(old,before,0),clearance(new,hosts,0),clearance(new,hosts,-.5)
    check("G-B7",b[0]>=a[0]-1e-6 and b[1]<=a[1]+1e-6,c[0]>=a[0]-1e-6 and c[1]<=a[1]+1e-6,
          f'neck min/interference old {a}, new {b}, lowered {c}')
    (new/"gates.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in line for line in lines)


if __name__=="__main__": main(*map(Path,sys.argv[1:]))
