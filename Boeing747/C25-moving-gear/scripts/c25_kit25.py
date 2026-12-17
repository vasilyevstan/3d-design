"""§25 kit geometry: run262 leg stock + pedestal P25 + blind bore (G1/G2), Run333 trucks (SHA).
usage: c25_kit25.py OUT [--column R] [--frustum-top R]
Run from the session files root (relative c25-run262 / c25-run333)."""
import sys,json,hashlib,shutil,math
from pathlib import Path
import numpy as np,trimesh as tm
import manifold3d as mf
import igl
S=Path(__file__).parent
sys.path.insert(0,str(S))
from c25_u21 import check
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
arg=lambda k,d:float(sys.argv[sys.argv.index(k)+1]) if k in sys.argv else d
COL=arg("--column",.300);TOP=arg("--frustum-top",.800)
RING=arg("--relief-ring",.46)   # §25.10c: r_rel(u)=max(0,R_ped(u)-RING) under the bore; 0 disables
RELIEF="--no-relief" not in sys.argv
SRC=Path("c25-run262");R333=Path("c25-run333")
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
save=lambda f,v:Path(f).write_text(json.dumps(v,indent=1,default=float))
PARTS={"Wing":["Keyedoleo0","Seatingshoulder1","Oleo2","Gland3","Piston","Link","Eye","Dragbrace4","Sidebrace5","Sidebracerod6","Boss","Door12","Doorweb7","Doorweb8"],
       "Body":["Keyedoleo0","Seatingshoulder1","Oleo2","Gland3","Piston","Link","Eye","Dragbrace4","Sidebrace5","Sidebracerod6","Boss","Door13","Doorweb7","Doorweb8","Steeringcollar9"]}
U_OPEN,U_FLOOR,U_EYE,U_BED=.275,-.355,-.275,-2.155
N=256
log=[]
def say(*a):
    s=" ".join(str(x) for x in a);print(s,flush=True);log.append(s)
def to_m(m):return mf.Manifold(mf.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32)))
def to_t(M):
    g=M.to_mesh();return tm.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False)
def revolve(profile,n=N,phase=0.):
    """Closed solid of revolution about +y (=u). profile: [(r,u)...] CCW closed, r>=0; r==0 points are poles."""
    V=[];F=[];idx=[]
    ang=phase+np.arange(n)*2*np.pi/n
    for r,u in profile:
        if r==0:idx.append([len(V)]*n);V.append([0,u,0])
        else:
            idx.append(list(range(len(V),len(V)+n)))
            V+=[[r*math.cos(a),u,r*math.sin(a)] for a in ang]
    P=len(profile)
    for i in range(P):
        a,b=idx[i],idx[(i+1)%P]
        for j in range(n):
            k=(j+1)%n
            for t in ((a[j],b[j],b[k]),(a[j],b[k],a[k])):
                if len(set(t))==3:F.append(t)
    m=tm.Trimesh(np.array(V),np.array(F),process=True)
    if m.volume<0:m.invert()
    assert m.is_volume,profile
    return m
def eye_bore(eye):
    """The eye's own bore polygon (vertices at R.400) -> angles, to reuse exactly."""
    v=eye.vertices;r=np.hypot(v[:,0],v[:,2])
    sel=np.isclose(r,.4,atol=1e-5)&np.isclose(v[:,1],U_EYE,atol=1e-6)
    a=np.sort(np.arctan2(v[sel,2],v[sel,0]))
    assert len(a)>=40,len(a)
    return a
def bore_prism(angles,u0,u1):
    pts=np.column_stack([.4*np.cos(angles),.4*np.sin(angles)])
    import shapely
    poly=shapely.Polygon(pts)
    p=tm.creation.extrude_polygon(poly,u1-u0)   # along +z in (x,y)
    # map (x,y,z)->(x, u0+z, y): local x=x, u=z+u0, local z=y
    T=np.array([[1,0,0,0],[0,0,1,u0],[0,1,0,0],[0,0,0,1]],float)
    p.apply_transform(T)
    if p.volume<0:p.invert()
    assert p.is_volume
    return p
def pedestal(angles,col=COL,top=TOP):
    u_cone=U_EYE-(top-col)          # 45 deg: radial drop = axial length
    prof=[(0,U_BED),(col,U_BED),(col,u_cone),(top,U_EYE),(0,U_EYE)]
    solid=revolve(prof)
    hole=bore_prism(angles,U_FLOOR,U_EYE+.08)
    M=to_m(solid)-to_m(hole)
    if RELIEF:
        # inverted 45 deg cone, coaxial, open to the bore: r=R_ped(u)-RING, apex where R_ped=RING
        u_apex=u_cone+(RING-col); r_fl=col+(U_FLOOR-u_cone)-RING
        cone=revolve([(0,u_apex),(r_fl,U_FLOOR),(r_fl,U_FLOOR+.02),(0,U_FLOOR+.02)])
        M=M-to_m(cone)
        prof=prof+[("relief",dict(apex=u_apex,r_floor=r_fl,ring=RING))]
    ped=to_t(M)
    assert ped.is_volume
    return ped,prof,u_cone
def leg(fam,eye_only=False):
    ms=[tm.load(SRC/f"L_{fam}"/f"leg-{p}.stl") for p in PARTS[fam]]
    eye=ms[PARTS[fam].index("Eye")]
    ang=eye_bore(eye)
    stock=to_t(mf.Manifold.batch_boolean([to_m(m) for m in ms],mf.OpType.Add))
    ped,prof,u_cone=pedestal(ang)
    M=to_m(stock)+to_m(ped)
    final=to_t(M)
    ov=to_t(to_m(stock)^to_m(ped)).volume
    return dict(stock=stock,ped=ped,final=final,overlap=ov,eye=eye,angles=ang,prof=prof,u_cone=u_cone,parts=ms)
DOORC={}
def samples_leg(m,fam):
    # interior points: oleo, door centre, column, eye ring
    pts=[[0,0,5.0 if fam=="Wing" else 3.0],DOORC[fam],[0,-1.5,0],[0,0,.63],[0,0,-.63],[.63,0,0]]
    return np.array(pts)
def hausdorff(A,B,mask_a=None,mask_b=None,n=60000,seed=1):
    """two-sided max surface distance between A and B restricted to masks (callables on points)."""
    rng=np.random.default_rng(seed)
    res=[]
    for X,Y,mk in ((A,B,mask_a),(B,A,mask_b)):
        p,_=tm.sample.sample_surface(X,n,seed=int(rng.integers(1<<30)))
        p=np.vstack([p,X.vertices,X.triangles_center])
        if mk is not None:p=p[mk(p)]
        d,_,_=igl.point_mesh_squared_distance(p,Y.vertices,Y.faces)
        res.append(float(np.sqrt(d.max())) if len(d) else 0.)
    return max(res),res
if __name__=="__main__":
    (out/"stl").mkdir()
    geo=dict(colors=["F3F1E9","267156","A6ACB0","243542"],parts={},rotations={},legs={})
    union={};ident={}
    ROT={"L":[[1,0,0],[0,0,-1],[0,1,0]],"R":[[1,0,0],[0,0,1],[0,-1,0]]}
    for fam in ("Wing","Body"):
        L=leg(fam)
        d=L["parts"][[i for i,p in enumerate(PARTS[fam]) if p.startswith("Door1")][0]]
        DOORC[fam]=list(d.center_mass)
        say(f"{fam}: stock {L['stock'].volume:.4f} pedestal {L['ped'].volume:.4f} overlap {L['overlap']:.4f} final {L['final'].volume:.4f} "
            f"(additive {L['stock'].volume+L['ped'].volume-L['overlap']:.4f}) bore N={len(L['angles'])} profile {L['prof']}")
        assert abs(L['stock'].volume+L['ped'].volume-L['overlap']-L['final'].volume)<1e-4
        for hand in "LR":
            k=f"Leg_{hand}_{fam}"
            m=L["final"].copy()
            if hand=="R":
                m.apply_transform(np.diag([1,-1,1,1]))
                if m.volume<0:m.invert()
            f=out/"stl"/(k+".stl");m.export(f)
            test=tm.load(f)
            pts=samples_leg(m,fam)*([1,-1,1] if hand=="R" else 1)
            union[k]=check(test,m.volume,pts)
            # §25.10c relief CAD gate: per bed course (layers .2+.12n) the frustum section under the bore is ONE ring of width
            # R_ped-r_rel >= .40 (design .46), relief open to the bore, column solid below the apex; control ring .38 must FAIL.
            sg=1 if hand=="L" else -1
            def relief_gate(mesh,ring_expect=None):
                res=[]
                for zb in np.arange(.2,2.49,.12):
                    mid=zb-.06;u=(mid-2.155)*sg
                    if not (-.775<mid-2.155<-.355):continue
                    sec=tm.intersections.mesh_plane(mesh,[0,sg,0],[0,u,0])
                    import shapely as shp
                    poly=shp.build_area(shp.node(shp.multilinestrings(sec[:,:,[0,2]].round(7))))
                    near=poly.intersection(shp.Point(0,0).buffer(1.0,256))
                    ring=[g for g in shp.get_parts(near) if g.distance(shp.Point(0,0))<.9]
                    R_ped=COL+(mid-2.155-(U_EYE-(TOP-COL)))
                    inner=[shp.Polygon(r_) for g in ring for r_ in g.interiors if shp.Polygon(r_).covers(shp.Point(0,0))]
                    rin=max((shp.Point(0,0).hausdorff_distance(i.exterior) for i in inner),default=0.)
                    rout=min(shp.Point(0,0).distance(g.exterior) for g in ring) if ring else 0
                    res.append(dict(z=round(float(zb),2),mid=round(float(mid),3),R_ped=round(R_ped,4),r_in=round(rin,4),width=round(R_ped-rin,4),open=bool(inner)))
                return res
            rg=relief_gate(test)
            ok=all(r_["width"]>=.40-1e-9 for r_ in rg if r_["open"]) and any(r_["open"] for r_ in rg) if RELIEF else None
            union[k]["relief"]=dict(courses=rg,ok=ok)
            if RELIEF and RING>=.40: assert ok,(k,rg)
            if RELIEF and RING<.40: assert not ok; say("NEGATIVE CONTROL OK relief ring",RING,"< .40 fails the relief gate")
            say("G6-relief CAD",k,"ok",ok,[(r_["z"],r_["r_in"],r_["width"]) for r_ in rg])
            say("G1",k,{q:union[k][q] for q in ("ok","volume","delta","edges","intersections","shells","watertight")})
            assert union[k]["ok"],(k,union[k])
            geo["parts"][k]=[dict(slot=1,stl=f.name,volume_mm3=float(test.volume))]
            geo["rotations"][k]=ROT[hand]
            geo["legs"][k]=dict(fam=fam,hand=hand,pivot=[0,0,0],axis_u="y",u_open=U_OPEN*(1 if hand=="L" else -1),relief=RELIEF,relief_ring=RING,
                                u_floor=U_FLOOR*(1 if hand=="L" else -1),u_bed=U_BED*(1 if hand=="L" else -1),column=COL,top=TOP,u_cone=L["u_cone"],sha=sha(f))
        # G1 control: concatenated eye + pedestal (no union) must fail.
        cat=tm.util.concatenate([L["eye"],L["ped"]])
        c=check(cat,L["eye"].volume+L["ped"].volume,np.array([[0,-1.5,0],[.63,0,0]]))
        say("G1 control",fam,"concatenated eye+pedestal ok",c["ok"],"shells",c["shells"],"intersections",c["intersections"],"edges",c["edges"])
        assert not c["ok"]
        # G2 identity: final vs stock outside {u<-.275, r<.80} U bore.
        def outside(p,tol=2e-4):
            r=np.hypot(p[:,0],p[:,2]);u=p[:,1]
            mod=((u<U_EYE+tol)&(r<TOP+tol))|((r<.4+tol)&(u>U_FLOOR-tol)&(u<U_OPEN+tol))
            return ~mod
        h,two=hausdorff(L["final"],L["stock"],outside,outside)
        ident[fam]=dict(stock_hausdorff=h,sides=two)
        say(f"G2 {fam}: leg vs run262 union outside pedestal/bore Hausdorff {h:.2e} (<=1e-4) sides {two}")
        assert h<=1e-4
        # key/shoulder/door vs C21 Gear unit (aircraft frame)
        C21=Path("/Users/stanvasilyev/projects/pet/3d_design/Boeing747")
        cg=json.loads((C21/"data/geometry.json").read_text())
        g21=cg["gear"][f"Gear_L_{fam}"]
        T=np.array([g21["x"],g21["y"],1.155])
        door=next(p for p in PARTS[fam] if p.startswith("Door1"))
        cmesh=tm.util.concatenate([tm.load(C21/"stl"/p["stl"]) for p in cg["parts"][f"Gear_L_{fam}"] if p["slot"]==1])
        seat=[L["parts"][PARTS[fam].index(q)].copy() for q in ("Keyedoleo0","Seatingshoulder1",door)]
        for q in seat:q.apply_translation(T)
        def g2b(kmesh):
            """key/shoulder/door surfaces exterior in both models; literal and web-covered split."""
            p,_=tm.sample.sample_surface(kmesh,400000,seed=3);p=np.vstack([p,kmesh.vertices])
            on=np.zeros(len(p),bool)
            for q in seat:
                on|=np.sqrt(igl.point_mesh_squared_distance(p,q.vertices,q.faces)[0])<1e-6
            p=p[on];d=np.sqrt(igl.point_mesh_squared_distance(p,cmesh.vertices,cmesh.faces)[0])
            covered=np.abs(igl.winding_number(cmesh.vertices,cmesh.faces,p))>.5
            c,_=tm.sample.sample_surface(cmesh,400000,seed=4);c=np.vstack([c,cmesh.vertices])
            onc=np.zeros(len(c),bool)
            for q in seat:onc|=np.sqrt(igl.point_mesh_squared_distance(c,q.vertices,q.faces)[0])<1e-6
            c=c[onc];e=np.sqrt(igl.point_mesh_squared_distance(c,kmesh.vertices,kmesh.faces)[0])
            cov2=np.abs(igl.winding_number(kmesh.vertices,kmesh.faces,c))>.5
            lit=max(d.max(),e.max())
            ext=max(d[~covered].max(),e[~cov2].max())
            cb=(p[covered&(d>1e-4)]-T) if (covered&(d>1e-4)).any() else np.zeros((0,3))
            return dict(literal=float(lit),exterior=float(ext),kit_samples=int(len(p)),web_covered=int((covered&(d>1e-4)).sum()),
                        c21_covered=int((cov2&(e>1e-4)).sum()),covered_box=[cb.min(0).tolist(),cb.max(0).tolist()] if len(cb) else None)
        kit=L["final"].copy();kit.apply_translation(T)
        r2=g2b(kit);h2=r2["exterior"]
        # control: shoulder +.050 (vertices of the shoulder block moved up)
        parts=[q.copy() for q in L["parts"]];parts[PARTS[fam].index("Seatingshoulder1")].apply_translation([0,0,.05])
        bad=to_t(mf.Manifold.batch_boolean([to_m(q) for q in parts]+[to_m(L["ped"])],mf.OpType.Add));bad.apply_translation(T)
        r3=g2b(bad);h3=r3["exterior"]
        ident[fam].update(c21=r2,control_shoulder_050=r3)
        say(f"G2 {fam}: key/shoulder/door vs C21 Gear_L_{fam}: exterior-in-both Hausdorff {h2:.2e} (<=1e-4); literal {r2['literal']:.4f}; "
            f"kit shoulder samples covered by C21 web {r2['web_covered']}/{r2['kit_samples']} at {r2['covered_box']}; control shoulder +.050 -> {h3:.4f} (fail)")
        assert h2<=1e-4 and h3>1e-4,(h2,h3)
    # Trucks: Run333 B/C/D pins + carriers, byte copies, SHA == Run333 SHA21.
    lines=dict(reversed(l.split("  ",1)) for l in (R333/"SHA21").read_text().splitlines())
    g333=json.loads((R333/"coupon/geometry.json").read_text())
    trucks={}
    for k,v in g333["parts"].items():
        if k.endswith("_Eye") or not (k[-1] in "BCD" or k[-5] in "BCD"):continue
        for r in v:
            src=R333/"coupon/stl"/r["stl"];dst=out/"stl"/r["stl"]
            shutil.copyfile(src,dst)
            want=lines["coupon/stl/"+r["stl"]]
            assert sha(dst)==want==sha(src),k
            trucks[k]=dict(stl=r["stl"],sha=want)
    pins=[k for k in trucks if k.endswith("_Pin")]
    assert len(pins)==12 and len(trucks)==24,(len(pins),len(trucks))
    say(f"G2 trucks: {len(pins)} pins + {len(trucks)-len(pins)} carriers byte-identical to Run333 SHA21")
    geo["trucks"]=trucks
    save(out/"geometry.json",geo);save(out/"union25.json",union);save(out/"ident25.json",ident)
    (out/"geom25.log").write_text("\n".join(log)+"\n")
    print("GEOMETRY OK")
