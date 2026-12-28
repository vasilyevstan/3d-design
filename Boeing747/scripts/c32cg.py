"""C32 balance: retain c31cg registration; measure the four main units
as installed, without their removable beds and without any metal pins.
"""
import sys,os,json
from pathlib import Path
import numpy as np
import trimesh
import shapely as sh


def run(kit,p1,p3,p5,out):
    os.environ.update(C31_K="1.25",C31_BASE_GEO=str(kit/"geometry.json"))
    import c31cg as G
    import upright_paths as U
    import c31stance as C
    import c30slice_lib as L
    from c32base import BASE
    out.mkdir(exist_ok=True)
    geo=json.loads((kit/"geometry.json").read_text())
    if geo["c32_wing"]:
        sj=json.loads((p1/"air/slice_c31.json").read_text())
        original=json.loads((p3/"air/slice_c31.json").read_text())
        assert sj["bar"]==original["bar"]
    else:
        assert p1==p3==BASE/"Boeing747.gcode.3mf"
        sj=json.loads((BASE/"data/slice_c31.json").read_text())
        original=json.loads((BASE/"data/slice_c31.json").read_text())
        for k in ("argv","kit","p3","p5","pjt","slice_records","packed_plates","inputs","settings_diff_vs_ref_pack"):
            sj.pop(k,None)
        sj["layout"]={n:e for n,e in sj["layout"].items() if e["plate"] not in (5,6) or n=="nose_Gear_Nose"}
        for name in geo["c32_gear"]:
            unit=geo["c32_gear"][name]
            sj["layout"][unit["print_name"]]=dict(plate=5,archive=True,rot=np.eye(3).tolist(),
                                                 offset=unit["datum"]["offset"])
        sj["c32_wing"]=False
    lay=sj["layout"]
    assert lay["Fuselage_Fore"]==original["layout"]["Fuselage_Fore"]
    for name,entry in original["layout"].items():
        if entry["plate"]==3: assert entry==lay[name]
    src={1:p1/"air/p1.gcode.3mf",2:BASE/"Boeing747.gcode.3mf",3:p3/"air/p3.gcode.3mf",4:BASE/"Boeing747.gcode.3mf"}
    if not geo["c32_wing"]: src[1]=src[3]=p1
    rows={}
    for k,path in src.items():
        sj.setdefault("slices",{})[str(k)]=L.plate_costs(path)[k]
        if k==4: continue
        tower=sj.get("p3_recipe",{}).get("recipe")=="FB1" and k==3
        if tower:
            import c31m3f as X
            from c33bridge import stock_mask
            # The four-course stock extends past the bare panel. Verify the
            # original registration on the panel alone, then include the
            # stock for the combined object bounds in the unshifted frame.
            for name,parts in X.bed_parts(path,k).items():
                if name not in sj["bar"]: continue
                (wing,faces),=[p for label,p in parts.items() if "_stock" not in label]
                def bounds(v):
                    return np.r_[v[:,:2].min(0),v[:,:2].max(0)]-[0,2.5,0,2.5]
                assert np.max(abs(bounds(wing)-lay[name]["bounds"]))<1e-3
                lay[name]["bounds"]=bounds(np.vstack([v for v,_ in parts.values()])).tolist()
                sj["p3_objects"][name]["settings"]["enable_support"]="0"
                sj["inputs"].pop(f"P3_{name}_stock.stl")
            # Use the same endpoints and exact course masks as the release
            # test. A single base footprint also removes real .92 wing roads.
            r=G.P.load(path,k)
            remove=stock_mask(r,sj)
            selected=~G.P.feat_mask(r,G.P.SKIP_TEST)&(r["E"]>0)&(r["feat"]>=0)
        delta=G.cad_delta(path,k,k,lay)
        for n,d in G.deposits(path,k,k,lay).items():
            R=np.array(lay[n]["rot"])
            offset=np.array(lay[n]["offset"])+delta[n]
            b,m=d["b"],d["mass"]
            if tower and n.startswith("Wing_"):
                obj=next(i for i,name in r["names"].items() if name==n)
                mask=remove[selected&(r["obj"]==obj)]
                assert mask.any() and np.array_equal(delta[n],[0,2.50,0])
                b,m=b[~mask],m[~mask]
            elif n.startswith("Wing_") and "bar" in sj and not sj["bar"][n].get("enforcer"):
                tag=sj["bar"][n]
                mask=(b[:,2]<=tag["top"])&sh.contains_xy(sh.from_wkt(tag["bar"]).buffer(.15),b[:,0],b[:,1]-delta[n][1])
                assert mask.any()
                b,m=b[~mask],m[~mask]
            rows[n]=(m.sum(),np.average((b-offset)@R,axis=0,weights=m))
    meta,r=U.read(p5)
    sj["slices"]["5"]=meta["cost"]
    sj["slices"]["6"]=json.loads((p5.parent/"pjt/trial.json").read_text())["cost"]
    sj["slices"]["7"]=L.plate_costs(src[2])[7]
    (out/"slice_c31.json").write_text(json.dumps(sj,indent=1))
    nose=G.deposits(p5/"upright.gcode.3mf",1,5,lay)["nose_Gear_Nose"]
    rows["Gear_Nose"]=nose["mass"].sum(),trimesh.util.concatenate(
        [trimesh.load(kit/"stl"/p["stl"]) for p in geo["parts"]["Gear_Nose"]]).center_mass
    tyres,_=C.split_black(C.load_unit(kit,"Gear_Nose")[0])
    pts={n:tuple(m.bounds.mean(0)[:2]) for n,m in zip(("NL","NR"),sorted(tyres,key=lambda m:m.centroid[1]))}
    kap={}
    for name,p in meta["objects"].items():
        unit="Gear_"+p["hand"]+"_"+p["fam"].title()
        u=G.C.unit_info(unit)
        (leg,truck),_,local,model=U.sections(r,name,p)
        used=np.zeros(len(model),dtype=bool)
        for label,deps in (("leg",leg),("truck",truck)):
            mass,cg,m=U.mass(deps,local,model,p)
            assert not (used&m).any()
            used|=m
            pos=np.array([u["X"]-cg[0],u["Y"]+cg[1]*u["o"],u["Z0"]+p["pz"]+cg[2]])
            if label=="leg": pos[2]-=p["leg_shift"]
            rows[unit+"_"+label]=mass,pos
        assert np.array_equal(used,model)
        key=p["fam"][0].upper()+p["hand"]
        pts[key]=u["X"],u["Y"]+u["o"]*np.mean(truck[.2].bounds[1::2])
        kap[key]=geo["c32_gear"][unit]["level"]["float_mm"]
    mass=sum(m for m,c in rows.values())
    cg=sum(m*c for m,c in rows.values())/mass
    tw=min(t["level"]["down"]-t["level"]["up"] for k,t in geo["c32_gear"].items() if "Wing" in k)
    def check(x):
        q=C.summary(C.table(pts,kap,tw,.05,x,pts["BR"][1],pts["WR"][1],C.wing_tip_y(kit)))
        share=(pts["BR"][0]-x)/(pts["BR"][0]-pts["NL"][0])
        return (abs(x-210.36)<=.50 and share>=.02 and q["fails"]==0 and q["tip_max"]<=4),share,q
    ok,share,q=check(cg[0])
    # Retain a bounded LP while violating both the nose-share floor
    # and the station tolerance.
    bad,wrong,_=check(pts["BR"][0]-.5)
    msg=(f'GATE CG {"PASS" if ok else "FAIL"} / {"NEGATIVE CONTROL OK" if not bad else "CONTROL BROKEN"}: '
         f'{mass:.4f}g, CG {cg.round(5)}, nose {share*100:.5f}%, {q}; CG .5 ahead of main axle {wrong*100:.3f}%')
    print(msg,flush=True)
    (out/"cg.json").write_text(json.dumps(dict(cg=cg.tolist(),mass=mass,gate=msg,
        rows={n:dict(g=m,c=c.tolist()) for n,(m,c) in rows.items()}),indent=1))
    assert ok and not bad


if __name__=="__main__": run(*(Path(a).resolve() for a in sys.argv[1:]))
