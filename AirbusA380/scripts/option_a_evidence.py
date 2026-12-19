"""Recompute the non-moving interface ledger and identify exactly what a cut would remove."""
import csv
import sys
from pathlib import Path
from option_a_pair import (np, Kit, MIR, tf, xyz, vv, vol, bounds, union, sha, read,
                           put, common, witness, source_mesh, archive)


def tris(z):
    a=z.to_mesh64()
    return np.asarray(a.vert_properties)[:,:3][a.tri_verts]


def mass(k):
    ph=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-1813d-physics.v7tLzc")
    sys.path.insert(0,str(ph))
    import geometry as geom
    import standcheck as ck
    import candidate_inputs as ci
    proof=k.src/"tip.json";prev=read(proof)
    assert f"{sha(proof)}  tip.json" in (k.src/"SHA256SUMS").read_text().splitlines()
    bp=read(k.out/"inspection/reopened.json");assert sha(bp["file"])==bp["sha256"]
    display,pitch=geom.display(np.array(prev["display"]));rho=.00126
    fixed=[(q,np.asarray(c)) for q,c in prev["only_credited_masses"].values()]
    assert len(fixed)==4 and abs(pitch-15)<.00001
    kit=ci.read(ci.KIT,ci.KIT_SHA)
    standing=geom.stl(ci.A_STAND);assert sha(ci.A_STAND)==prev["stand"]["candidate_sha256"]
    support=geom.contact(standing,shrink=.20)
    assert len(support["edge_line_mm"])==96 and np.allclose(support["edge_line_mm"],prev["stand"]["support"]["edge_line_mm"])
    sm,ctr=geom.volume_cg(standing);sp=geom.Pool("frozen stand CAD containment",rho*sm*1.00001,
            [(rho*v*1.00001,c) for v,c in geom.slabs(standing,2,1.,0.)])
    budget=prev["budgets_g"];basecells=[];nom=[];full=[]
    for z in k.saved["scenes"][0]["objects"]:
        n=z["n"]
        if z["col"]!="hull" or "GP7270" in n:continue
        path,h=k.saved["assets"][n];assert sha(path)==h
        if n in ("native Fuselage-L-1","native Fuselage-R-1"):
            wh=kit["white"][n.split("-")[1]];assert wh["src"]==h
            body=source_mesh(wh["file"],wh["sha"])
        else:body=tf(source_mesh(path,h),np.array(z["M"]))
        t=tris(body);full.append(geom.bounds(t))
        for v,c in geom.slabs(t,0,5.,.15):basecells.append((rho*v*1.00001,geom.place(c,display)))
        # Native host is byte-identical to run1; do not model an unissued pocket to suit a trial.
        p=prev["original_geometry_even_if_pockets_changed"][n]
        nom.append((rho*p["nominal_retained_mm3"],geom.place(np.asarray(p["FS_CG_mm"]),display)))
    base=geom.Pool("unweighed base P1+P2 within uncut stock",budget["P1plusP2"],basecells)
    scale=min(1.,budget["P1plusP2"]/sum(v for v,c in nom))
    nominal=[(w*scale,c) for w,c in nom]
    nose=ci.nose(kit);full=geom.bounds(full);result={}
    for name,t in (("down",0.),("up",1.)):
        state=k.state(t,t,0.,"latched");rows=[]
        for label,z in state.items():
            mesh=tris(z);v,c=geom.volume_cg(mesh);assert abs(v-vol(z))<.0001
            rows.append(dict(owner=label,volume_mm3=v,FS_CG_mm=c,FS_bounds_mm=bounds(z)))
        assert len(rows)==42 and len(nose[name]["rows"])==14
        allgear=rows+nose[name]["rows"]
        nb,mb=[np.asarray(b) for b in prev["modes"][name]["uncredited_FS_regions"]]
        nb=geom.bounds([nb,*[q["FS_bounds_mm"] for q in nose[name]["rows"]]])
        mb=geom.bounds([mb,*[q["FS_bounds_mm"] for q in rows]])
        pools=[base,ck.bound_pool("unmeasured host edits",budget["additional_host"],[nb,mb],display),
               ck.bound_pool("complete gear including missing closures",budget["all_gear"],[nb,mb],display),
               ck.bound_pool("glue and assembly",budget["pin_glue"],[full,nb,mb],display),sp]
        ref=nominal+[(rho*sm,ctr)]+[(rho*q["volume_mm3"],geom.place(np.asarray(q["FS_CG_mm"]),display)) for q in allgear]
        s=geom.stability(support,fixed,pools,ref)
        bad=geom.stability(geom.contact(standing+[60.,0,0],shrink=.20),[(1.,np.asarray(s["reference_only_cg_mm"]))],[])
        assert bad["lower_tip_deg"]<0.
        result[name]=dict(mains=rows,frozen_nose=nose[name]["rows"],bounds_and_96_edges=s,
            illustrative_only_deg=min(q["nominal_deg"] for q in s["edge_results"]),wrong_foot_only_deg=bad["lower_tip_deg"])
    put(k.out/"tip.json",dict(source_mass_and_stock_sha=sha(proof),source_reopen_sha=sha(k.out/"inspection/reopened.json"),
         pose_deg=pitch,stand_sha256=sha(ci.A_STAND),stand_solid_equivalent_g=rho*sm,budgets=budget,
         only_deposited_masses=prev["only_credited_masses"],modes=result,scale_for_illustration_only=scale))
    print("96-EDGE TIP",[(n,v["illustrative_only_deg"],v["bounds_and_96_edges"]["lower_tip_deg"]) for n,v in result.items()],
          "degrees; NEGATIVE CONTROL OK displaced footprint",flush=True)


def ownership(k):
    rows=read(k.out/"motion.json")["full_pairs"];res={}
    for h in "RL":
        wb="W"+h;bb="B"+h
        for n in ("rotor0","drive","yoke","slave","mount"):
            la=wb+":mount / "+bb+":"+n;r=rows[la]
            t,b,f,s=r["hit_pose"] or [.5,.5,1.,"released"]
            hit=k.part(wb+":mount",0.,float(s=="released"))^k.part(bb+":"+n,b,float(s=="released") if n=="mount" else None)
            weight=vol(hit);rem=hit;w=k.ap["W"].features(h,float(s=="released"))
            parts={}
            # The projected portions assigned to the post/core weld belong only once in the sum.
            for key in ("rail","post","core","guide","up-stop","down-stop","selector","dog","flexure","passive-seat"):
                sub=rem^w[key];v=vol(sub)
                if v>1e-8:parts[key]=dict(mm3=v,box=bounds(sub))
                rem=rem-w[key]
            net=vol(rem)+sum(q["mm3"] for q in parts.values())-weight
            assert abs(net)<.001,(la,net)
            p=dict(pose=[t,b,f,s],measured_common_mm3=weight,partition_in_order=parts,remainder_mm3=vol(rem),arithmetic_residual=net)
            if n=="yoke":
                ff=k.ap["B"].features(h);p["in_carried_protected_lower_mm3"]=common(hit,tf(ff["protected-lower"],k.motion_matrix(bb+":yoke",b)))
                p["in_new_crown_mm3"]=common(hit,tf(ff["new-upper"],k.motion_matrix(bb+":yoke",b)))
                p["witness_back_in_B_yoke_DOWN_FS"]=archive(k.out/"witness"/(bb+"-crown-DOWN-frame.npz"),tf(hit,np.linalg.inv(k.motion_matrix(bb+":yoke",b))))
            res[la]=p
    put(k.out/"attribution.json",dict(disjoint_material=res,scope="FS mm. Non-overlapping shares ranked by the stated assignment order, not sums of overlapping welds."))
    print("W POST/CROWN actual",[(key,q["measured_common_mm3"],q.get("in_carried_protected_lower_mm3")) for key,q in res.items() if "yoke" in key],flush=True)


def visible(k):
    d=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB-integrated-12735012/run13");sys.path.insert(0,str(d/"replay"))
    import core13 as c
    import shapely
    native=c.native();f=c.checked(d,"source/wb_leg_traces_world_mm.csv");rows=[]
    for g in k.P:
        u,h=g
        cur=union(k.part(g+":"+n,0.,0. if n=="mount" else None) for n in ("mount","yoke","drive","slave"))
        for row in csv.DictReader(f.open()):
            if row["unit"][0]!=u:continue
            z=float(row["z_world_mm"]);comp=int(row["view"]!="side")
            cs=c.polys(cur.slice(z)).segmentize(.085)
            coords=shapely.get_coordinates(cs);obs=[]
            for x,y in coords:
                touches=native.ray_cast((x,y,-2.05),(x,y,31.2))
                if touches and z<touches[0].position[2]-1e-6:obs.append([x,abs(y)])
            if not obs:continue
            p=np.array(obs)[:,comp];q=np.asarray([p.min(),p.max()])
            ref=np.array([float(row["coord_min_mm"]),float(row["coord_max_mm"])])
            rows.append(dict(group=g,view=row["view"],z=z,AC_page=row["ac_page"],measured_mm=q,ref_mm=ref,
                        departure_mm=q-ref,full_scale_m=.36365*(q-ref)))
    assert len(rows)>20
    put(k.out/"visible-traces.json",dict(registered_source=str(f),sha256=sha(f),rows=rows,
        scope="Visible DOWN non-tyre strut silhouette against the issued AC source, sampled in FS mm below native OML; no new photographic or print acceptance. LH plan compared as |y|."))
    print("VISIBLE actual/reference signed sections",len(rows),flush=True)


def final_witnesses(k):
    from option_a_design_deltas import gauge
    from option_a_installed import axes
    from option_a_pair import rot,distance
    ph=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-1813d-physics.v7tLzc");sys.path.insert(0,str(ph))
    import candidate_inputs as ci
    s=read(k.out/"articulation.json");jj,axs=axes()[0]["B"]
    wheel=k.part("BR:rotor0",0.);details={}
    def at(h,t,q,s):
        return tf(wheel,k.motion_matrix("B"+h+":rotor0",t)@MIR[h]@rot(jj,[0,-1,0],q)@rot(axs["rotor0"],[0,1,0],s))
    for h in "RL":
        t,q,phase,g,_,v=s["actual_Bwheel_vs_W_pitched"][h]["max_common"]
        z=at(h,t,q,phase);m=k.part("W"+h+":mount",0.,g);hit=m^z;rem=hit;parts={}
        f=k.ap["W"].features(h,g)
        for n,b in (("shared core+guide weld",f["core"]^f["guide"]),("only core",f["core"]),("only guide",f["guide"]),("selector",f["selector"])):
            parts[n]=common(rem,b);rem=rem-b
        parts["remainder"]=vol(rem)
        assert abs(sum(parts.values())-v)<.000003 and abs(vol(hit)-v)<1.e-6
        details[h]=dict(t=t,pitch=q,spin=phase,release=g,common_mm3=vol(hit),necessary_stock_at_015_mm3=vol(gauge(m,z)),
                box_FS=bounds(hit),non_overlapping_material=parts,actual_witness=archive(k.out/"witness"/(h+"-pitched-tyre-W.npz"),hit))
    c=read(k.out/"restricted-pitch.json")["attained"]["BR:rotor0 / A wall"]["min_gap"]
    z=at("R",*c[:3]);gap=distance(z,k.fixed("wall"),.6);assert abs(gap-c[4])<1.e-7 and gap<.15
    kit=ci.read(ci.KIT,ci.KIT_SHA);tip=read(k.out/"tip.json");fixed_sources={str(ci.A_STAND):tip["stand_sha256"],str(ci.KIT):ci.KIT_SHA,
        kit["nose"]["path"]:kit["nose"]["sha256"]}
    for q in kit["white"].values():fixed_sources[q["file"]]=q["sha"]
    for m in tip["modes"].values():
        for q in m["frozen_nose"]:fixed_sources[q["file"]]=q["sha256"]
    for p,s0 in fixed_sources.items():assert sha(p)==s0,p
    # Exact published network of the frozen mechanism, including the two
    # stocks in the original book replaced by the actual registered whites.
    for sc in k.saved["scenes"][:1]:
        for z in sc["objects"]:
            if z["col"]!="hull":continue
            p,s0=k.saved["assets"][z["n"]];assert sha(p)==s0;fixed_sources[p]=s0
    put(k.out/"pitch-witness.json",dict(issued_sha=sha(k.out/"issued.json"),actual_pitched_tyres=details,
        fixed_wall_attained=dict(hand="R",command_pitch_deg_spin_deg=c[:3],raw_mm=gap,after005_mm=gap-.05,raw_shortfall_mm=.15-gap),
        extra_frozen_native_sources=fixed_sources,source_book_comparison=sha(k.out/"inspection/reopened.json"),
        scope="Weld is counted only once; no new housing cut approved. Wall miss is an attained distance between actual solids, not a spin-envelope assertion."))
    print("PITCHED shared weld and 0.15 stock",[(h,details[h]["non_overlapping_material"],details[h]["necessary_stock_at_015_mm3"]) for h in "RL"],
          "FIXED A wall actual after .05",gap-.05,"frozen source digests",len(fixed_sources),flush=True)


if __name__=="__main__":
    src,work,out,act=sys.argv[1:]
    {"mass":mass,"ownership":ownership,"visible":visible,"final-witnesses":final_witnesses}[act](Kit(src,work,out))
