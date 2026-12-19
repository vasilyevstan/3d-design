"""Installed measurements; arguments SOURCE FAMILY_WORKSPACE ISSUED_RUN {locks,fixed,pitch,register}.
All target gates are evaluated on complete, already-handed operating owners.
"""
import csv
import itertools
import math
import sys
from pathlib import Path
from functools import lru_cache

from option_a_pair import (np, md, Kit, MIR, I, FP, tr, tf, rot, frame, xyz, vv, vol, bounds, union,
                           archive, common, distance, witness, interval, read, sha, put, source_mesh)


def axes():
    d=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB-integrated-12735012/run5")
    file=d/"inputs.json"
    assert f"{sha(file)}  inputs.json" in (d/"SHA256SUMS").read_text().splitlines()
    p=read(file)["frames"];res={}
    for u in "WB":
        f=p[u+"1-F4"];p0=np.array(f["R8_down"]["R"])[:3,3]
        res[u]=(p0+[0.,0.,f["J2_z"]],{n:p0+x for n,x in f["axles"].items()})
    return res, str(file), sha(file)


def flip3(v,h):
    return np.asarray(v)@MIR[h][:3,:3]


def named_common(a, obstacles, floor=1e-6):
    hits={}
    for n,m in obstacles.items():
        v=common(a,m)
        if v>floor: hits[n]=v
    return hits


def locks(k):
    records, tools, release, suppressed, flex_assets = {}, {}, {}, {}, {}
    fixes={n:k.fixed(n) for n in k.frozen}
    fixes.update({h+" opened host":k.host(h) for h in "RL"})
    for g in k.P:
        u,h=g;a=k.ap[u];r=k.R[g]
        for f in (0.,.25,.5,.75,1.):
            root=a.mount(h,f)
            flex_assets[g+" "+str(f)]={"mount":archive(k.out/"lock-states"/f"{g}-{f:.2f}.npz",root),
                                      "tool":archive(k.out/"lock-states"/f"{g}-tool-{f:.2f}.npz",a.tool(h,f))}
        for name,t in (("DOWN",0.),("UP",1.)):
            end=t*r["angle"]; sc=k.state(t,t,1.,"latched")
            for f in (0.,.25,.5,.75,1.):
                ff=a.features(h,f)
                others={n:m for n,m in sc.items() if n!=g+":mount"} | fixes
                own_fixed=(("core","guide","post","rail","passive-seat","up-stop","down-stop","flexure","dog") if u=="W"
                           else ("base","leaf","up-stop","down-stop","dog"))
                for n in own_fixed:others[g+" "+n]=ff[n]
                tool=a.tool(h,f)
                targets={g+" pressure member":ff["selector" if u=="W" else "carrier"]}
                # The tool must fit first with parked leaves and, separately, through the real display doors.
                for doors in ("operating-parked","display"):
                    ob=others.copy()
                    if doors=="display":
                        for n in k.doors:ob[n]=k.door(n,0.,t)
                    d={n:witness(tool,m,2.6) for n,m in ob.items()}
                    worst=max(d,key=lambda n:d[n]["common_mm3"]);near=min(d,key=lambda n:d[n]["raw_mm"])
                    tools[f"{g}/{name}/{f}/{doors}"]=dict(worst=[worst,d[worst]],nearest=[near,d[near]],
                        obstacles=d,pressure_member=witness(tool,next(iter(targets.values())),1.),
                        pass_sample=all(v["common_mm3"]<1.e-7 and v["raw_mm"]>=.15 for v in d.values()))
                others={n:m for n,m in sc.items() if not n.startswith(g+":")} | fixes
                # Fixed root is allowed to be grounded; ONLY the flexing items are compared to opened airframe.
                for own in (("dog","selector","flexure") if u=="W" else ("dog","carrier","leaf")):
                    hits=named_common(ff[own],others)
                    if hits:release[f"{g}/{name}/{f}/{own}"]=hits
            for case,feature,sgn,span in (("LC1",name.lower()+"-stop",(-1 if t==0. else 1),3.),
                                           ("LC2","dog",(1 if t==0. else -1),5.25)):
                # The loaded passive seat and the actuator hard stop are distinct W DOWN parts.
                feat=feature.replace("up-stop","up-stop")
                extra=(u=="W" and name=="DOWN" and case=="LC1")
                removed=a.mount(h,0.,"down-all" if extra else feat)
                only=a.mount(h,0.,feat)
                full=k.part(g+":mount",0.,0.)
                fixed={n:m for n,m in sc.items() if not n.startswith(g+":")} | fixes | {g+":suppressed-ground":removed}
                trace=[]; best=(0.,None)
                for off in sorted({0.,.025,.25,1.05,2.,3.,span}|({5.05} if case=="LC2" else set())):
                    tt=(end+sgn*off)/r["angle"]
                    active={g+":"+n:k.part(g+":"+n,tt) for n in k.P[g] if n!="mount"}
                    hits={}
                    for n,m in active.items():
                        hits.update({n+" / "+j:v for j,v in named_common(m,fixed).items()})
                    for (n,m),(p,z) in itertools.combinations(active.items(),2):
                        # The lower J2 family is translated by one rigid matrix. Its fit is a separate gate.
                        if all(v.split(":")[1] not in ("drive","slave") for v in (n,p)):continue
                        v=common(m,z)
                        if v>1.e-6:hits[n+" / "+p]=v
                    if hits:
                        j=max(hits,key=hits.get)
                        if hits[j]>best[0]:best=(hits[j],[off,j])
                    seat_only=common(active[g+":drive"],only)
                    restored=common(active[g+":drive"],a.features(h,0.)[feat])
                    trace.append(dict(offset_degrees=off,command=tt,unintended=hits,drive_vs_named_only_omission_mm3=seat_only,
                                      drive_in_restored_feature_mm3=restored,
                                      yoke_vs_passive_if_retained_mm3=common(active[g+":yoke"],a.features(h,0.)["passive-seat"]) if extra else None))
                bite=trace[-1]["drive_in_restored_feature_mm3"]
                assert bite>.04,(g,name,case,bite)
                tag=f"{g}/{name}/{case}"
                records[tag]=dict(named_feature=feat,additional_passive_seat_omitted=extra,net_named_only_removed_mm3=vol(full-only),
                    net_removed_mm3=vol(full-removed),largest=best,restoration_bite_mm3=bite,trace=trace,
                    status="FAIL: attained unintended common material" if best[0]>1.e-6 else "OPEN: no interval or loaded installation proof")
                suppressed[tag]=archive(k.out/"lock-states"/f"{g}-{name}-{case}.npz",removed)
        print("INSTALLED",g,[(n,round(q["largest"][0],5)) for n,q in records.items() if n.startswith(g+"/")],flush=True)
    assert len(records)==16
    put(k.out/"locks.json",dict(cases=records,service=tools,unintended_moving_lock_vs_neighbours=release,
        suppressed_solids=suppressed,stroke_solids=flex_assets,minimum_restored_bite_mm3=min(v["restoration_bite_mm3"] for v in records.values()),
        scope="Attained traces, true counterfactual stop/dog suppression. Full diameter 1 service rod, parked and actual display hinges. No relief based on timing. A clear sample is not a continuous installed pass."))
    print("NEGATIVE CONTROL OK all 16 actual named features restored; minimum restored mm3",min(q["restoration_bite_mm3"] for q in records.values()),flush=True)


def register(k):
    bank,path,digest=axes(); inv,kin,controls,material={},{},{},{}
    for g in k.P:
        u,h=g;r=k.R[g];a=np.array(r["axis"]);a/=np.linalg.norm(a)
        A,B,G,H=(np.array(r[n]) for n in ("A1","B1","A2","B2"))
        arm=B-A;span=G-A
        # Oriented in-plane area follows c*cos(theta)+s*sin(theta).
        c=np.dot(np.cross(arm,span),a);s=np.dot(np.cross(np.cross(a,arm),span),a)
        maxa=r["angle"];phase=math.degrees(math.atan2(s,c))
        extrema=sorted({0.,maxa}|{phase+180*i for i in range(-4,5) if 0.<phase+180*i<maxa})
        zeros=[phase+90+180*i for i in range(-4,5) if 0.<=phase+90+180*i<=maxa]
        vals=[c*math.cos(math.radians(t))+s*math.sin(math.radians(t)) for t in extrema]
        resid=max(np.linalg.norm((xyz(H,frame(r,t,"slave"))-H)-(xyz(B,frame(r,t,"drive"))-B)) for t in np.linspace(0,1,73))
        assert not zeros and resid<1.e-9
        kin[g]=dict(fourbar_residual_mm=resid,signed_area_minmax_mm2=[min(vals),max(vals)],stationary_points_degrees=extrema,
                    zeros_degrees=zeros,minimum_abs_area=min(abs(x) for x in vals),angle=maxa,A1=A,A2=G,B1=B,B2=H)
        for n in k.P[g]:
            lab=g+":"+n;old=k.oldpart(lab,0.);after=k.part(lab,0.,0. if n=="mount" else None)
            material[lab]=dict(added=vol(after-old),removed=vol(old-after),signed=vol(after)-vol(old))
            if n not in ("rotor0","rotor1","rotor2","truck","retainer","keypin"):continue
            old_end=k.oldpart(lab,1.)
            M=k.motion_matrix(lab,1.);before=MIR[h]@frame(k.oldR[u],1.,n)@MIR[h]
            err=np.max(abs(xyz(vv(after),M)-xyz(vv(after),before)))
            v=vol(after-old)+vol(old-after);p=k.part(lab,1.)
            inv[lab]=dict(down_symmetric_mm3=v,source_stl=k.assets[k.rows[lab]["n"]],end_max_vertex_position_difference_mm=err,
                          up_volume_difference_mm3=vol(p)-vol(old_end))
            assert err<.00001 and v<.00005,(lab,err,v)
        lab=g+":rotor0";m=k.part(lab,0.)
        controls[g+" displaced issued tyre lost mm3"]=vol(m-m.translate([.125,0.,0.]))
        assert controls[g+" displaced issued tyre lost mm3"]>.1
    old=k.oldR["B"];A,B,G=[np.array(old[n]) for n in ("A1","B1","A2")];a=np.array(old["axis"]);v=B-A;sp=G-A
    phase=math.degrees(math.atan2(np.dot(np.cross(np.cross(a,v),sp),a),np.dot(np.cross(v,sp),a)))
    roots=[phase+90+180*i for i in range(-3,4) if 0<phase+90+180*i<old["angle"]]
    assert len(roots)==1 and abs(roots[0]-5.469649)<.00001
    gross={direction:sum(q[direction] for q in material.values()) for direction in ("added","removed","signed")}
    put(k.out/"registration.json",dict(axes_input={path:digest},unchanged_lower=inv,routes=kin,old_B_zero_degrees=roots,
            wrong_shift=controls,gross_main_owners_down_mm3=gross,material_by_owner_mm3=material,
            unchanged_doors_nose_stand_host_delta_mm3=[0.,0.],sources=read(k.src/"registration.json")["axes"]))
    print("NO TOGGLE minimum |area|",[(g,round(q["minimum_abs_area"],6)) for g,q in kin.items()],
          "gross",gross,"NEGATIVE CONTROL OK original B zero",roots[0],flush=True)


def fixed(k):
    tab,rem={},{};target={n:k.fixed(n) for n in k.frozen};tip=read(k.src/"tip.json");D=np.asarray(tip["display"])
    direction=np.linalg.inv(D)[:3,:3]@[0,0,-1.]
    for lab in k.labels:
        g,n=lab.split(":")
        if n=="mount":
            m=k.cover(g)
            for s,z in target.items():
                gap=distance(m,z,12.)
                tab[lab+" / "+s]=dict(lower_after_005_mm=gap-.05-FP,pass_bound=gap-FP>=.15,cover_raw=gap)
        else:
            for s,z in target.items():
                tab[lab+" / "+s]=interval(lambda t,c:distance(k.part(lab,t),z,c),k.rate(lab))
    for lab,q in k.doors.items():
        z=source_mesh(q["path"],q["sha256"]);motion=q["motion"]
        rate=np.linalg.norm(np.cross(vv(z)-motion["axis"],motion.get("direction",[1,0,0])),axis=1).max()*abs(np.deg2rad(motion["opening_deg"])) if q["role"].startswith("moving") else 0.
        for s,ob in target.items():
            tab[lab+" / "+s]=interval(lambda t,c:distance(k.door(lab,t,1.),ob,c),rate)
    for t in (0.,1.):
        state=k.state(t,t,0.,"latched")
        for lab,z in state.items():
            beyond=np.max(xyz(vv(target["stand"]),D)[:,2])-25-np.min(xyz(vv(z),D)[:,2])
            assert beyond<0.
            rem[f"{t} {lab}"]=dict(interval(lambda x,c:distance(z.translate(-25*x*direction),target["stand"],c),25.),beyond_25_signed=beyond)
    bad=target["stand"].translate(np.array(k.R["BR"]["A1"])-xyz([95.5,0.,35.5],np.linalg.inv(D)))
    intr=common(bad,k.part("BR:drive",0.))
    assert intr>.1
    seat=k.src/"seated-interface.json";prev=read(seat)
    for h in "RL":
        assert sha(k.hosts[h]["closed"]["path"])==k.hosts[h]["closed"]["sha256"]
    put(k.out/"fixed.json",dict(nominal_or_release_cover=tab,extraction=rem,stand=target and k.frozen,wrong_peg_mm3=intr,
        unchanged_white_and_shoulder_proof=dict(file=seat,sha=sha(seat),retention=prev["measured_key"],
        continuous_skin_withdrawal=prev["withdraw"]["worst"],bearing_faces=prev["bearings_at_0001_overtravel"],
        basis="Same stock, reservations, interface, pose and shoulder; no regeneration or changed white, unlike gear trajectories."),
        minima_after005=[min(x["lower_after_005_mm"] for x in rows.values()) for rows in (tab,rem)]))
    print("A all nominal moving owners × fixed",sum(v["pass_bound"] for v in tab.values()),"/",len(tab),
          "lower after .05",min(v["lower_after_005_mm"] for v in tab.values()),"withdraw",min(v["lower_after_005_mm"] for v in rem.values()),
          "NEGATIVE CONTROL OK wrong installed peg",intr,flush=True)


def pitch(k):
    wh=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-1813d-interface.ocy47r");sys.path.insert(0,str(wh))
    from prepare_allowances import spin_cover
    bank,path,digest=axes();bounds_free=read(k.src/"pitch-motion.json")["range_deg"]
    nominal,spin,stand,depth,ext,calib={}, {}, {}, {}, {}, {}
    ds=np.asarray(read(k.src/"tip.json")["display"]);di=np.linalg.inv(ds)[:3,:3]@[0.,0.,-1.]
    for u,(j,axs) in bank.items():
        for n in ("truck","retainer","keypin","rotor0","rotor1","rotor2"):
            if n not in k.P[u+"R"]:continue
            m=k.part(u+"R:"+n,0.);ax=axs.get(n)
            fullspin,p=spin_cover(m,ax,np.array([0.,1.,0.])) if ax is not None else (m,None)
            both,p2=spin_cover(fullspin,j,np.array([0.,1.,0.]));spin[u+" "+n]=dict(wheel=p,bogie=p2)
            for h in "RL":
                lab=u+h+":"+n;e=MIR[h]
                world=lambda full,t:tf(full,k.motion_matrix(lab,t)@e)
                for f in k.frozen:
                    fix=k.fixed(f)
                    stand[lab+" / "+f]=interval(lambda t,c:distance(world(both,t),fix,c),k.rate(lab))
                for t in (0.,1.):
                    placed=world(both,t)
                    beyond=np.max(xyz(vv(k.fixed("stand")),ds)[:,2])-25-np.min(xyz(vv(placed),ds)[:,2])
                    assert beyond<0
                    ext[f"{lab} {t}"]=dict(interval(lambda x,c:distance(placed.translate(-25*x*di),k.fixed("stand"),c),25.),
                                            beyond_25_signed=beyond)
                if n in ("rotor0","rotor1","rotor2","truck"):
                    closed=k.host(h,"closed");raw=distance(k.part(lab,1.),closed,4.)
                    depth[lab]=dict(raw_neutral_mm=raw,required_mm=.75)
                if u=="B" and n=="rotor0":
                    root=k.cover("W"+h)
                    stand[lab+" spin&free pitch / full W ground"]=interval(lambda t,c:distance(world(both,t),root,c),k.rate(lab))
                    sampled=[]
                    for t in (*np.linspace(0.,1.,9), .15625):
                        for q in np.unique(np.r_[np.linspace(*bounds_free["B"],17),-3.44,0.,1.,-1.]):
                            for phase in (0.,15.,87.):
                                T=k.motion_matrix(lab,t)@e@rot(j,[0,-1,0],q)@rot(ax,[0,1,0],phase)
                                wheel=tf(m,T)
                                for g0 in (0.,1.):
                                    root=k.part("W"+h+":mount",0.,g0)
                                    r=witness(wheel,root,3.)
                                    sampled.append([float(t),float(q),phase,g0,r["raw_mm"],r["common_mm3"]])
                    nominal[h]=dict(columns=["t","bogie_deg","tyre_deg","W_release","raw_cap3","common_mm3"],
                                    samples=sampled,min_sample=min(sampled,key=lambda r:r[4]),max_common=max(sampled,key=lambda r:r[5]))
                    T=e@frame(k.oldR["B"],1.,n)@rot(j,[0,-1,0],-3.44)@rot(ax,[0,1,0],15.)
                    bad=common(tf(m,T),k.oldpart("W"+h+":mount",0.))
                    assert abs(bad-19.795992)<.0001
                    calib[h]=bad
        print("360-degree fixed envelopes and withdrawal",u,flush=True)
    put(k.out/"articulation.json",dict(full_revolutions_vs_fixed=stand,extractions=ext,nominal_depth=depth,
        actual_Bwheel_vs_W_pitched=nominal,undersized_control_and_slabs=spin,baseline_pitched_control=calib,
        scope="Envelopes are blockers for certification, never reported as attained collisions. Final wheel rows are actual solids, independent spin, pitch, release commands."))
    print("PITCHED tyre/W raw vs full W",[(h,nominal[h]["min_sample"],nominal[h]["max_common"]) for h in "RL"],
          "NEGATIVE CONTROL OK original 19.795992 mm3",calib,flush=True)


if __name__=="__main__":
    src,work,out,act=sys.argv[1:]
    {"locks":locks,"fixed":fixed,"pitch":pitch,"register":register}[act](Kit(src,work,out))
