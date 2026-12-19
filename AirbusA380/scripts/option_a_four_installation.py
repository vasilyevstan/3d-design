"""Focused material attribution, real coupled comparison families and fixed-stock checks.
Do not use the Boolean union of foreign grounds as operating geometry or a reaction.
"""
import itertools
import sys
from option_a_four import *
from option_a_four_travel import Bench, record


def sliced_ownership(hit,features):
    remaining=hit;out={}
    for n,z in features:
        v=common(remaining,z)
        if v>1e-9:out[n]=v;remaining=remaining-z
    out["unassigned"]=vol(remaining)
    if abs(sum(out.values())-vol(hit))>.00005:raise ValueError(("overlapping attribution",out,vol(hit)))
    return out


def attach(k):
    foreign={};cuts={};host={};released={};ctrl={}
    for h in "RL":
        w,b="W"+h,"B"+h;wa,ba=k.ap["W"],k.ap["B"];bf=ba.features(h);wf=wa.features(h)
        S=k.door("door"+h+":shared-support",0.,1.)
        # A B-only saw leaves the full neighbouring frame/hinge and W stock
        # untouched. Never assume a bypass is absent merely because its name is W.
        pf=read(SEL/"B/F7"/("cuts-"+h+".json"))["proof"];N=np.asarray(pf["pre_to_FS"]);saws={}
        for rr in pf["returns"]:
            if "saw_native" in rr:saws[int(rr["case"]=="only return 0")]=tf(source_mesh(*rr["saw_native"]),N)
        assert set(saws)=={0,1}
        principal=max(k.host(h).decompose(),key=vol)
        markers=[bf["terminal-"+str(i)]^principal for i in range(2)]+[bf["ground-eye-marker-"+str(i)] for i in range(4)]
        measured=[vol(v) for v in markers];assert np.max(abs(np.array(measured[:2])-pf["lands_in_principal_mm3"]))<.00005
        cuts[h]=dict(physical_L0_L1_eye0_eye1_eye2_eye3_volumes=measured,states=[])
        for gw,gb in [(0.,0.),(.375,.75),(1.,1.)]:
            W,B=wa.mount(h,gw),ba.mount(h,gb)
            for label,idx in (("retain both",()),("only return 0",(1,)),("only return 1",(0,)),("no returns",(0,1))):
                T=union([saws[i] for i in idx]) if idx else saws[0].translate([35.,0,0])
                alone=B-T;tested=[("B only",alone),("B-only saw, actual W and door stock uncut",union([alone,W,S]))]
                result={}
                for tag,whole in tested:
                    comp=[z for z in whole.decompose() if vol(z)>1e-8]
                    f=np.array([[common(c,v)/vol(v) for v in markers] for c in comp]);ids=f.argmax(0)
                    good=min(f.max(0))>.997 and np.all(ids[2:]==ids[2]) and all((ids[i]!=ids[2])==(i in idx) for i in range(2))
                    if len(idx)==2:good=good and ids[0]!=ids[1]
                    if tag=="B only":assert good,(h,idx,ids,f)
                    result[tag]=dict(marker_components=ids,smallest_retained_fraction=min(f.max(0)),case_demonstrated=bool(good),
                                      components_mm3=[vol(c) for c in comp])
                cuts[h]["states"].append(dict(W_release=gw,B_release=gb,case=label,saw_in_W_mm3=common(W,T),saw_in_door_mm3=common(S,T),
                    removed_from_B_mm3=common(B,T),result=result))
        for gw,gb in itertools.product((0.,.5,1.),repeat=2):
            A,Z=wa.mount(h,gw),ba.mount(h,gb);Q=A^Z;F=wa.features(h,gw);G=ba.features(h,gb)
            ws=("selector","dog","flexure","passive-seat","down-stop","up-stop","rail","post","core","guide")
            bs=("carrier","dog","leaf","down-stop","up-stop","terminal-0","terminal-1","ground-return-0","ground-return-1","base")
            foreign[f"{h} W{gw} B{gb}"]=dict(common_mm3=vol(Q),in_W=sliced_ownership(Q,[(n,F[n]) for n in ws]),
                                          in_B=sliced_ownership(Q,[(n,G[n]) for n in bs]))
        for t in (0.,.125,1/3,.5625,.625,.78125,.875,1.):
            for g in (w,b):
                for n in ("drive","slave","yoke","rotor0","truck"):
                    lab=g+":"+n;record(host,lab+" / actual opened host",k.part(lab,t),k.host(h),[t])
        # Refine the coarse failed ground envelope with the actual moving
        # constituent sets. The B leaf's linear-in-release smoothstep is bounded
        # by |dv| at every material point; carrier/dog translate by g*dv. Native
        # base surgery is static. No new clearance or phase restriction.
        old=read(k.work/"B/selected.json")["hands"][h]["flex"];Q=np.array(k.specs["B"]["hands"][h]["ground_FS"])
        speed=np.linalg.norm(Q[:3,:3]@old["stroke_vec"])+FP
        wall=k.fixed("wall");names=["base","down-stop","up-stop","leaf","carrier","dog"]
        z=union([bf[key] for key in names[:3]])
        stats={"fixed material":distance(z,wall,2.)-FP}
        dyn={name:interval(lambda s,c:distance(ba.features(h,s)[name],wall,c),speed,cap=2.) for name in names[3:]}
        stats.update({name:q["lower_raw_mm"] for name,q in dyn.items()})
        errs={}
        # Compare whole issued states incl special stored fractional solids with
        # the same six actual owners, and with an outward FP clearance guard.
        contacts={}
        for s in np.linspace(0,1,17):
            f=ba.features(h,s);whole=ba.mount(h,s);members=union([f[n] for n in names])
            misses=vol(whole-members);r=distance(whole,wall,2.)
            errs[str(s)]=misses;contacts[str(s)]=r
        # The frozen whole-state fast path can differ from the constructive
        # representation; test all its discrete exceptions on their own stock.
        exceptions={str(g):distance(ba.mount(h,g),wall,2.) for g in (0.,.25,.5,.75,1.)}
        assert max(errs.values())<.00004,(h,errs)
        lower=min(min(stats.values()),min(exceptions.values())-FP)
        released[h]=dict(constituent_raw_lower_mm=stats,lower_raw_mm=lower,lower_after_005_mm=lower-.05,
                         pass_bound=lower>=.15,dynamic_bounds=dyn,whole_state_samples=contacts,
                         max_whole_outside_constructed_members_mm3=max(errs.values()),all_fast_path_exceptions=exceptions)
        # Physical clearance counterexample, not a tightened or weakened gate.
        displaced=wall.translate(np.mean(vv(bf["base"]),axis=0)-np.mean(vv(wall),axis=0))
        loss=common(displaced,bf["base"]);assert loss>.01
        ctrl[h]=dict(displaced_wall_vs_real_B_base_mm3=loss,
                     wrongly_ignoring_the_intact_other_return=(cuts[h]["states"][0]["result"]["B only"]["marker_components"].tolist()))
        print("GROUND",h,foreign[f"{h} W0.0 B0.0"]["common_mm3"],
              "isolated/with-neighbours true B cuts",sum(z["result"]["B-only saw, actual W and door stock uncut"]["case_demonstrated"] for z in cuts[h]["states"]),"/12",
              "B real release vs A wall lower after .05",released[h]["lower_after_005_mm"],flush=True)
    put(k.out/"installed-material.json",dict(issue=sha(k.out/"issued.json"),separate_grounds=foreign,physical_B_return_cuts=cuts,
        BR_BL_wall_release_refinement=released,attained_host=host,controls=ctrl,
        scope="The intended load models have no stand, foreign frame, other gear or incidental host as load sources. Hypothetically joining intersecting stock only tests for an unintended bypass after cutting B; such a union is NOT issued."))
    print("NEGATIVE CONTROL OK both B-only through-cuts & no-cut marker test, moved real A wall, independent releases.",flush=True)


def families(k):
    wmod=pure_module(SEL/"W/native.py","four_crossed_mated_families");a=Bench(k);rows={}
    ts=[0.,.125,.3125,.5,.625,.78125,.875,1.];bs=sorted({*ts,1/3,.15625})
    for tag in wmod.FAMILIES:
        z=wmod.Article(k.parent,tag);table=rows[tag]={}
        for h in "RL":
            v=table[h]={};p=z.parts(h);r=z.route(h);D=p["drive"];sl=p["slave"];Y=p["yoke"]
            err=max(np.linalg.norm((xyz(r["B1"],frame(r,t,"drive"))-r["B1"])-(xyz(r["B2"],frame(r,t,"slave"))-r["B2"])) for t in ts)
            assert err<1e-9 and all(len(bits(p[n]))==1 for n in ("drive","slave","mount","yoke"))
            for tw in ts:
                dr=tf(D,frame(r,tw,"drive"));ss=tf(sl,frame(r,tw,"slave"));yy=tf(Y,frame(r,tw,"yoke"))
                for nm,m,ob in (("drive/opened host",dr,k.host(h)),("slave/opened host",ss,k.host(h)),("slave/yoke",ss,yy),
                                 ("W drive/B seated ground",dr,k.part("B"+h+":mount",0.,0.))):
                    record(v,nm,m,ob,[tw])
                for deg,phase in ((-3.44,87.),(0.,0.),(17.5,37.)):
                    record(v,"drive/own front tyre",dr,a.real("W",h,"rotor0",tw,deg,phase),[tw,deg,phase])
                for tb in bs:
                    for deg,sp in ((-3.44,87.),(0.,0.),(45.,0.),(95.,11.)):
                        record(v,"W drive/selected B front",dr,a.real("B",h,"rotor0",tb,deg,sp),[tw,tb,deg,sp])
                    record(v,"W yoke/selected B drive",yy,k.part("B"+h+":drive",tb),[tw,tb])
            v["joint_mismatch_mm"]=err
            if tag==k.ap["W"].variant():
                for n in ("drive","slave","yoke","mount"):
                    m=k.part("W"+h+":"+n,0.);assert vol(m-p[n])+vol(p[n]-m)<.00004
        print("MATED TRIAL / NEW B",tag,[(h,round(table[h]["W drive/selected B front"]["max_common_mm3"],4),
              round(table[h]["drive/opened host"]["max_common_mm3"],4)) for h in "RL"],flush=True)
    assert len(rows)==15 and all(row[h]["drive/opened host"]["max_common_mm3"]>.1 for h in "RL" for row in rows.values())
    put(k.out/"matched-family-screen.json",dict(issue=sha(k.out/"issued.json"),selected=k.ap["W"].variant(),both_actual_hands=rows,
        scope="15 connected W joint pairs on both selected B mechanisms, not web-only. All 15 hit the real opened host at an attained sample. No Cartesian search of every mount, B course or articulation; zero at these points is not continuous clearance."))
    print("NEGATIVE CONTROL OK restored actual opened stock rejects every finite-family operating W drive; no unbounded no-go.",flush=True)


def service(k):
    sys.path.insert(0,"/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-1813d-physics.v7tLzc")
    import candidate_inputs as ci
    kit=ci.read(ci.KIT,ci.KIT_SHA)
    roi=md.Manifold.cube([64.99,56.,34.]).translate([65.01,-28.,-2.]);outside={}
    for z in k.saved["scenes"][0]["objects"]:
        if z["col"]!="hull":continue
        n=z["n"];src=k.saved["assets"][n]
        if n in ("native Fuselage-L-1","native Fuselage-R-1"):
            q=kit["white"][n.split("-")[1]];assert q["src"]==src[1];m=source_mesh(q["file"],q["sha"])
        else:m=tf(source_mesh(*src),np.array(z["M"]))
        rem=m-roi
        if not rem.is_empty():outside[n]=rem
    result={};actual={};nc={}
    for g in k.P:
        u,h=g;a=k.ap[u]; f=a.features(h);end=a.features(h,1.)
        if u=="B":
            tool=hull(a.tool(h,0.,True),a.tool(h,1.,True))
            old=read(k.work/"B/selected.json")["hands"][h]["flex"];Q=np.array(k.specs["B"]["hands"][h]["ground_FS"])
            dv=Q[:3,:3]@old["stroke_vec"]
            fixed=[("base",f["base"]),("down-stop",f["down-stop"]),("up-stop",f["up-stop"]),
                   ("dog",hull(f["dog"],end["dog"])),("leaf",hull(f["leaf"],f["leaf"].translate(dv)))]
        else:
            tool=hull(a.tool(h,0.,.5/np.cos(np.pi/96)),a.tool(h,1.,.5/np.cos(np.pi/96)))
            j=read(k.work/"W/selection.json")["actuator"];dv=MIR[h][:3,:3]@j["stroke_vector"]
            thick=read(SEL/"W"/("ground-travel-"+h+".json"))["whole_flex_guard_mm"]
            flex=hull(f["flexure"],f["flexure"].translate(dv)).minkowski_sum(md.Manifold.cube([2*thick]*3,True))
            fixed=[(n,f[n]) for n in ("core","guide","up-stop","down-stop","rail","post","passive-seat")]
            fixed += [("flexure",flex),("dog",hull(f["dog"],end["dog"]))]
        for t,doorpos in itertools.product((0.,1.),(0.,1.)):
            ob={n:k.cover(n[:2]) if n.endswith(":mount") else k.part(n,t) for n in k.labels if n!=g+":mount"}
            ob.update({n:k.door(n,doorpos,t) for n in k.doors});ob.update({n:k.fixed(n) for n in k.frozen})
            ob.update(outside);ob.update({s+" opened stock":k.host(s) for s in "RL"})
            ob.update({g+"/"+n:m for n,m in fixed})
            checks={n:witness(tool,m,2.6) for n,m in ob.items()}
            near=min(checks,key=lambda n:checks[n]["raw_mm"]);worst=max(checks,key=lambda n:checks[n]["common_mm3"])
            case=f"{g}/{t}/{doorpos}";result[case]=dict(near=[near,checks[near]],worst=[worst,checks[worst]],all=checks)
            top={}
            # Confirm the full-pin hits against complete *actual* neighbours, not
            # merely against a convex actuator envelope. Neutral pitch here.
            bad=[n for n,res in checks.items() if res["raw_mm"]<.15]
            for s in (0.,.25,.5,.75,1.):
                rod=a.tool(h,s)
                for n in bad:
                    for ng in ((0.,.5,1.) if n.endswith(":mount") else (s,)):
                        if n.endswith(":mount"):m=k.ap[n[0]].mount(n[1],ng)
                        elif n.startswith(g+"/"):m=a.features(h,s)[n.split("/")[1]]
                        else:m=ob[n]
                        record(top,n,rod,m,[s,ng],cap=.5)
            actual[case]=top
        # A real corridor, not an axis: run each pin through an offset witness
        # whose centreline it misses but whose diameter it cannot clear.
        rod=a.tool(h,.5);V=vv(rod);C=V.mean(0);_,_,vh=np.linalg.svd(V-C,full_matrices=False)
        axis=vh[0];rad=vh[1];point=C+.42*rad
        test=md.Manifold.sphere(.06,24).translate(point)
        hit=common(test,rod);assert hit>.0005 and np.linalg.norm(np.cross(point-C,axis))>.4
        nc[g]=dict(off_centre_positive_mm3=hit,axis_distance_mm=np.linalg.norm(np.cross(point-C,axis)))
    put(k.out/"service.json",dict(issue=sha(k.out/"issued.json"),capsule_endpoints=result,
        confirmed_on_real_rods_and_actual_states=actual,negative_point_rod=nc,retained_exterior=len(outside),
        scope="Full native Ø1 straight tool at parked and displayed endpoints incl both neighbouring ground releases; non-actuator material only. Enclosure hits alone not called attained. No insertion or installed lock pass."))
    print("SERVICE true pin obstructions",[(n,round(max((v['max_common_mm3'] for v in row.values()),default=0.),5)) for n,row in actual.items()],
          "NEGATIVE CONTROL OK off-axis stock catches Ø1, not a point.",flush=True)

if __name__=="__main__":
    k=Four(sys.argv[1]);{"attach":attach,"families":families,"service":service}[sys.argv[2]](k)
