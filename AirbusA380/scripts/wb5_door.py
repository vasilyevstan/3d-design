"""Run5 B fore-door component only. Coupon Python, -B; mm in run4 local +|WS|.

`issue` creates ONLY the previously nonexistent run5/doors. All reference geometry
is read-only. `trial` is an in-memory fit probe. No change of the independent
gear commands, AC cut, host, aft zone or aft moving stock.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-OptionA-Correction.jt2deM")
D4, OUT = ROOT/"run4/doors", ROOT/"run5/doors"
sys.path.insert(0, str(D4))
from design import (np, md, Kit, I, MIR, X, Y, Z, math, rot, tf, xyz, read, put, sha,
                    archive, loadrow, vol, bits, vv, bounds, union, common, distance,
                    localmat, box, bar, fr, one_zone, build, sheet, underside, outline,
                    kit, principal, mover, parts, KAX, course, NAMES, SRC, AC, lru_cache)
from fittings import projection
from passage import air, footprint

BASE = "inset-cheeks"
TAG = "native-pan-outboard-returns"
SCENE4 = "795bd49336b151075ce91f4e019f53d2f60030a9a3b9963ae16584e9f1c1738c"
GEAR4 = "c861ccd16bc559efaa9871a3429df43d3c342aac21ce6f09598fb0e062b3ee54"
PITCH = (-3.44, 95.)
E = 1.e-7


@lru_cache(None)
def source():
    assert sha(D4/"scene.json") == SCENE4 and sha(D4.parent/"issued.json") == GEAR4
    j = read(D4/"scene.json")
    for p, h in j["immutable_dependencies"].items():
        assert sha(p) == h, p
    return j


@lru_cache(None)
def old(h, n):
    a = next(a for a in source()["assets"] if a["hand"] == h and a["name"] == n)
    return loadrow(a)


@lru_cache(None)
def native(h, e="fore"):
    return loadrow(read(D4/h/"geometry.json")["leaves"][e]["sheet"])


def mesh_with(m, verts):
    p = m.to_mesh64()
    a = md.Manifold(md.Mesh64(np.array(verts, dtype=float, order="C", copy=True), np.array(p.tri_verts, dtype=np.uint64, order="C", copy=True)))
    assert a.status() == md.Error.NoError and len(bits(a)) == 1
    return a


@lru_cache(None)
def formed(h):
    """Keep the original hand's *entire* lower surface and perimeter. Form a
    gradually deeper outer sill where the belly turns up, rather than a constant
    vertical extrusion. Neither a wheel sweep nor an aperture cutter is used.
    """
    m = native(h)
    v = vv(m).copy()
    t = sheet(h)[2]
    z0 = np.array([underside(h, float(x), float(y)) for x, y, z in v])
    f = (v[:, 2]-z0)/t
    assert f.min() > -1.e-4 and f.max() < 1.0001
    f[f < .0001] = 0.
    f[f > .9999] = 1.
    # Positive depth at every vertex; no removal of a native exterior triangle.
    # Certified after reconstruction using separated lower/upper solid gauges.
    y = v[:, 1]
    t1 = np.interp(y, [3., 4.5, 6., 6.8, 7.5, 8.15, 8.75, 9.18, 9.65, 10.],
                    [.624, .628, .644, .652, .665, .690, .726, .752, t, t])
    v[:, 2] += f * (t1-t)
    return mesh_with(m, v)


def bend(j, travel):
    tip, w = j["catch"], j["moving"]["catch"]
    def warp(v):
        x = np.clip((v[:, 2]-tip["bottom"])/tip["L"], 0., 1.)
        return v-travel*(x*x*(3-2*x))[:, None]*tip["e"]
    return w.refine_to_length(.22).warp_batch(warp)


def long_card(h):
    return dict(c=[102.68, 8.66, 9.56], e=-X, a=2.88, angle=-95.,
                seats=[[100.63, 8.19], [104.92, 8.16], [102.53, 9.11]],
                seat_sides=[1., -1., -1.], catch=[103.86, 7.99],
                anchor=[99.82, 7.55], node=[99.60, 6.57, 15.77],
                high=True, turned=False, seat_height=.90)


def fore_card(h):
    p = dict(build(h, BASE)[1]["fore"]["card"])
    p.update(jaw_route=[p["c"][1]-8.22, 1.10], roof_lane=[8.15,10.25],
             seats=[[101.06,9.12],[104.50,9.20],[107.32,8.17]], seat_sides=[-1.,1.,-1.],
             catch=[104.16,7.88], sill=True)
    return p


def rim_zone(h,d):
    j = one_zone(h,BASE,"fore",formed(h),d)
    if not d.get("sill"): return j
    c,e,v,T=fr(d)
    assert np.allclose(e,-Y)
    # The leaf carries the complete sprung strip + integral tooth. Its keeper
    # faces outboard, not into the wheel bay. A real four-leg dogleg takes
    # both the keeper and the third seat into the original purchased bridge.
    x,y=d["catch"]
    F=np.eye(4); F[1,1]=-1.; F[1,3]=2*y
    tip=j["catch"]
    for k in ("strip","tooth","lip"):tip[k]=tf(tip[k],F)
    tip["e"]=-e
    j["moving"]["catch"]=tip["strip"]+tip["tooth"]; j["fixed"]["keeper"]=tip["lip"]
    def elbow(toe, reach, knee, track):
        land=toe+reach*X
        upper=land.copy();upper[2]=max(land[2]+.32,knee)
        side=upper.copy();side[1]=track
        crest=side.copy();crest[2]=c[2]+1.53
        end=np.array([c[0],track,crest[2]])
        path=[toe,land,upper,side,crest,end]
        return union(bar(a,b,.29 if i==4 else .249) for i,(a,b) in enumerate(zip(path,path[1:])) if np.linalg.norm(a-b)>1.e-6)
    toe=np.array([x,y+.88,tip["bottom"]+tip["L"]-.27])
    j["fixed"]["keeper-web"]=elbow(toe,.30,11.02,8.10)
    q=j["seats"][2]
    toe=q["point"]+.47*d["seat_sides"][2]*e+.40*q["normal"]
    j["fixed"]["seat-web2"]=elbow(toe,.52,10.48,8.11)
    return j


def assemble(h, extra=None):
    prev, zones, tie, plan = build(h, BASE)
    for n in NAMES:
        assert vol(prev[n]-old(h,n)) + vol(old(h,n)-prev[n]) < 1.e-6, (h,n)
    d = fore_card(h) if extra is None or extra.get("sill", True) else long_card(h)
    if extra: d.update(extra)
    j = rim_zone(h,d)
    # Original trim, two separate purchased feet, aft zone and interzone tie.
    # Retain exact aft owner bytes when issuing; no reconstructed replacement.
    aft = zones["aft"]
    fix = union([*j["fixed"].values(), *aft["fixed"].values(), tie])
    bodies = {"fore-leaf":union(j["moving"].values()), "aft-leaf":old(h,"aft-leaf"), "shared-support":fix}
    return bodies, dict(fore=j, aft=aft), tie, plan


def trial(h, extra=None):
    s, zones, tie, plan = assemble(h,extra)
    j, a = zones["fore"], zones["aft"]
    seat, fixed = s["fore-leaf"], s["shared-support"]
    arc = np.linspace(0, 1, 25)
    rel = union([bend(j,.135), *[m for k,m in j["moving"].items() if k != "catch"]])
    zparts = [(k, v) for k,v in j["fixed"].items()]
    rim = box([60,-3,-5], [135,33,35])-air(h)
    print("FIT",h, "components", {k:list(map(vol,bits(v))) for k,v in s.items()},
          "land",common(j["pad"],principal(h)), "frame native",distance(fixed,rim,2.),
          "outside plan",[(k,round((projection(v)-outline(h)).area,5)) for k,v in s.items()],flush=True)
    moving = j["moving"]
    for u,n,t,ph,sp,f in (("B","rotor0",1.,45.,0.,0.),("B","rotor0",1.,55.,0.,0.),
                            ("B","rotor0",1.,0.,0.,0.),("B","rotor0",1.,90.,87.,0.),
                            ("B","rotor2",0.,45.,87.,1.),("B","yoke",.125,0.,0.,1.),
                            ("W","rotor1",.875,0.,271.,1.),("W","drive",.125,0.,0.,1.)):
        wheel=mover(u,h,n,t,ph,sp); m=tf(seat,localmat(j,f))
        print(u,n,t,ph,"leaf; frame; fore-fixed; fore HW",
              np.round([common(m,wheel),common(fixed,wheel),common(union(j["fixed"].values()),wheel),
                        common(tf(union(v for k,v in moving.items() if k!="sheet"),localmat(j,f)),wheel)],5).tolist())
    ar=[(round(float(f),3), common(tf(rel,localmat(j,f)),fixed)) for f in arc]
    hit=max(ar,key=lambda x:x[1]);M=localmat(j,hit[0]);act=tf(rel,M)
    print("REL worst",hit, [(k,round(common(act,m),5)) for k,m in zparts if common(act,m)>E])
    for nm in ("seat0","seat1","seat2","jaw-root","catch","sheet","jaw0","jaw1"):
        m=bend(j,.135) if nm=="catch" else moving[nm]
        print("  ",nm, "bonds to sheet",round(common(m,formed(h)),6),"frame contact",[(k,round(common(tf(m,M),v),5)) for k,v in zparts if common(tf(m,M),v)>E])
    cap=max(common(tf(moving["catch"],localmat(j,f)),j["catch"]["lip"]) for f in np.linspace(0,.35,45))
    print("catch bite",cap,"3 seat face contact", [common(q["pad"].translate(.004*q["normal"]),q["stop"])/.004 for q in j["seats"]])
    print("other",max((common(tf(seat,localmat(j,f)),tf(s["aft-leaf"],localmat(a,g))),f,g) for f in arc[::2] for g in arc[::2]),
          "OML crossing",max(((footprint(air(h),tf(seat,localmat(j,f)))-outline(h)).area,f) for f in arc),
          "host 0/1",[(f,common(tf(seat,localmat(j,f)),principal(h))) for f in (0.,1.)],flush=True)


def copy_checked(file, p, digest):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f: f.write(Path(file).read_bytes())
    assert sha(p)==digest
    return str(p),digest


def issue():
    if OUT.exists():raise FileExistsError(f"refusing to alter an existing issue: {OUT}")
    base=source(); oldrows={(a["hand"],a["name"]):a for a in base["assets"]}
    allh={h:assemble(h) for h in "RL"}; A=[]; sources={}
    keys=lambda q:"door"+q["hand"]+":"+q["name"]
    # Check before creating the first output: never leave a substituted stock
    # behind merely in order to have an apparently complete interchange file.
    for h,(S,z,tie,p) in allh.items():
        for n,m in S.items():
            assert m.status()==md.Error.NoError and len(m.decompose())==len(bits(m))==1,(h,n)
            assert (projection(m)-outline(h)).area<1.e-7
        ob=S["shared-support"]
        assert common(z["fore"]["pad"]^ob,principal(h))>1.68 and common(z["aft"]["pad"]^ob,principal(h))>1.44
        for e,q in z.items():
            leaf=S[e+"-leaf"]
            rest=union(v for k,v in q["moving"].items() if k!="catch")
            assert common(leaf,ob)<E and common(rest,q["moving"]["catch"])>.02
            for stroke in (.11,.135,.22):
                rel=rest+bend(q,stroke)
                assert max(common(tf(rel,localmat(q,f)),ob) for f in np.linspace(0,1,129))<E
        front=mover("B",h,"rotor0",1.,45.,0.)
        assert .728<common(front,old(h,"fore-leaf"))<.731 and .417<common(front,S["fore-leaf"])<.420
        assert common(front,ob)<E
    deps={str(f):sha(f) for f in [D4/"scene.json",D4.parent/"issued.json",AC,ROOT/"run3/replay/option_a_pair.py",
            *[D4.parent/u/n for u in "BW" for n in ("adapter.py","selected.json")],
            *[D4/n for n in ("stock.py","design.py","fittings.py")],*[D4/h/"geometry.json" for h in "RL"]]}
    OUT.mkdir(exist_ok=False)
    for h,(S,z,tie,p) in allh.items():
        g4=read(D4/h/"geometry.json"); g={}
        sources[h]=dict(g4["source"],article=TAG,description="Original registered slab below; run5 fore backing depth varies. Same native faces, rim and seam.")
        for n in NAMES:
            a=oldrows[h,n]; m=S[n]; out=OUT/h/(n+".npz")
            deps[a["path"]]=a["sha256"]
            f,d=copy_checked(a["path"],out,a["sha256"]) if n=="aft-leaf" else archive(out,m)
            moved=n!="shared-support"; e=n.split("-")[0]
            row=dict(a,path=f,sha256=d,article=TAG,volume_reloaded=vol(m),bounds=bounds(m),components=list(map(vol,bits(m))))
            if moved:
                # The pivot line is unchanged, but never silently preserve stale
                # matrices if a future builder edits the physical hinge card.
                q=z[e]; mm=q["motion"]; F=MIR[h]; O=F@localmat(q,1.); down=F@localmat(q,a["down_fraction"])
                row.update(motion=mm, flight=F,down=down,open=O,
                           transforms=dict(flight=F,down=down,open=O,open_down=O,open_flight=O))
                skpath=OUT/h/"measurement"/(e+"-sheet.npz")
                s4=g4["leaves"][e]["sheet"];deps[s4["path"]]=s4["sha256"]
                fn,dg=archive(skpath,formed(h)) if e=="fore" else copy_checked(s4["path"],skpath,s4["sha256"])
                g[e]=dict(g4["leaves"][e],construction=q["card"],motion=mm,
                          seats=[dict(point=v["point"],normal=v["normal"]) for v in q["seats"]],
                          sheet=dict(path=fn,sha256=dg,role="measurement attribution only; already in the issued owner"))
            A.append(row)
        put(OUT/h/"geometry.json",dict(hand=h,design=TAG,variant=base["default_variant"],source=sources[h],leaves=g,
                                       assets=[a for a in A if a["hand"]==h]))
    k=Kit(SRC,ROOT/"compound4",ROOT/"run3");k.doors={keys(q):q for q in A}
    for label,q in k.doors.items():
        for t,f,key in ((1.,0.,"flight"),(0.,0.,"down"),(1.,1.,"open_flight"),(0.,1.,"open_down")):
            assert np.max(abs(k.door_matrix(label,f,t)-q["transforms"][key]))<1.e-12
            assert abs(vol(k.door(label,f,t))-q["volume_reloaded"])<1.e-6
    assert len(A)==len(set(q["id"] for q in A))==6
    put(OUT/"scene.json",dict(base,article=TAG,assets=A,hand_sources=sources,immutable_dependencies=deps,
        status="HOLD: real six-part diagnostic. Closed fore native skin still meets B front tyre at FLIGHT; no installation, print, pitch restriction or expanded aperture authorized."))
    print("ISSUED 6/6 one body each; 24 Kit.door endpoint placements; exact aft bytes. ",
          OUT/"scene.json",sha(OUT/"scene.json"),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="trial":
        for side in sys.argv[2:] or ("R","L"): trial(side)
    elif sys.argv[1]=="issue": issue()
    else: raise SystemExit("use trial [R L] or issue")
