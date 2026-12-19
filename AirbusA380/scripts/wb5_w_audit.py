"""Falsify nominal sliding contact on the actual W5 issue. Writes only in W5.

Run before the final (exposed) load solve. A filled slice on each nominal
side is insufficient: each solid must also leave the opposite side empty.
"""
from wb5_w_load import *


def cut_leaf(m,f,T,ax,width):
    cutter=o.tf(box([-3,-ax.breadth/2-.12,ax.L/2-width/2],
                    [3,ax.breadth/2+.12,ax.L/2+width/2]),T)
    cutter=cutter^f["flexure"].minkowski_sum(md.Manifold.cube([.020]*3,True))
    kerf=o.common(m,cutter);leaf=o.common(cutter,f["flexure"])
    assert leaf>.01 and abs(kerf-leaf)<1e-6
    bits=[d for d in (m-cutter).decompose() if o.vol(d)>1e-6]
    parts=[dict(volume_mm3=o.vol(d),button_mm3=o.common(d,f["button"]),
                key_rail_mm3=o.common(d,f["rail"])) for d in bits]
    button=o.vol(f["button"]);rail=o.vol(f["rail"])
    assert abs(sum(d["button_mm3"] for d in parts)-button)<1e-6
    assert abs(sum(d["key_rail_mm3"] for d in parts)-rail)<1e-5
    bp=next(i for i,d in enumerate(parts) if d["button_mm3"]>button-1e-6)
    rp=next(i for i,d in enumerate(parts) if d["key_rail_mm3"]>rail-1e-5)
    return dict(kerf_width_mm=width,actual_removed_mm3=kerf,leaf_only_removed_mm3=leaf,
                components=parts,button_separates_from_key=bp!=rp)


def measure(h):
    b=Bench(h);a=b.a;G=b.G;Y=b.Y;blade=b.blade;drive=b.P["drive"];M=o.MIR[h]
    issued=o.read(OUT/"selected.json")["hands"][h]
    Y0=o.tf(o.source_mesh(*issued["parts"]["yoke"]),M)
    assert skin(Y0,Y)<.00004
    pairs={"stop":(G,Y0),"cam-stop":(drive,G),"cam-dog":(drive,blade),
           "guide-plus":(blade,G),"guide-minus":(blade,G),"fork-toe":(Y0,blade),
           "cross-front":(blade,G),"cross-rear":(blade,G),"fork-anvil":(G,Y0)}
    faces={}
    for n,(first,second) in pairs.items():
        tiles=b.tiles[n];T=tiles[0][2];p=sh.union_all([t[1] for t in tiles])
        first=o.tf(first,np.linalg.inv(T));second=o.tf(second,np.linalg.inv(T))
        sections=[]
        for e in (.000025,.0001,.001):  # same depth set as the pressure generator
            left,right=lk.polys(first.slice(-e)),lk.polys(second.slice(e))
            left_into_right,right_into_left=lk.polys(first.slice(e)),lk.polys(second.slice(-e))
            measured=p&left&right
            clear=measured-(left_into_right|right_into_left)
            sections.append(dict(depth_mm=e,apparent_two_positive_sections_mm2=measured.area,
                first_also_into_second_mm2=(p&left_into_right).area,
                second_also_into_first_mm2=(p&right_into_left).area,
                actual_opposed_exposed_mm2=clear.area))
        faces[n]=dict(nominal_mm2=p.area,sections=sections,
                      below_floor_even_at_largest_apparent_section=max(z["actual_opposed_exposed_mm2"] for z in sections)<.50)
    unavailable=sorted(n for n,g in faces.items() if g["below_floor_even_at_largest_apparent_section"])
    assert unavailable==["cam-stop","fork-toe"] and min(z["actual_opposed_exposed_mm2"] for z in faces["fork-anvil"]["sections"])>.50
    assert faces["fork-toe"]["nominal_mm2"]>.50  # positive-only contact is the false-positive control
    raw=o.source_mesh(*issued["parts"]["yoke"]);toe=a.features(h)["cross-toe"]
    mark=raw^toe
    over=dict(full_mm3=o.vol(mark),original_yoke_owns_mm3=o.common(mark,a.src.parts(h)["yoke"]),
              added_strike_owns_mm3=o.common(mark,a.features(h)["strike"]),
              after_physical_toe_removal_mm3=o.common(mark,a.mount(h,0.,"cross-toe")))
    t=M@a.H;U=np.linalg.inv(t);native=o.tf(raw,U);leg=o.tf(a.src.parts(h)["yoke"],U)
    strike=a.local_stock()["strike"];x,y,z=a.x0,a.y,a.lug_top
    over["inset_solid_checks"]=[]
    for e in (0.,.002,.005,.01,.02):
        test=box([x+e,y-a.width/2+e,z-a.bite+e],[x+a.side-e,y+a.width/2-e,a.gt+.85-e])
        over["inset_solid_checks"].append(dict(shave_each_face_mm=e,remaining_true_common_mm3=o.common(native,test),
                 original_yoke_mm3=o.common(leg,test),new_strike_mm3=o.common(strike,test)))
    assert over["inset_solid_checks"][-1]["remaining_true_common_mm3"]>.001 and over["after_physical_toe_removal_mm3"]<1e-7
    tests={}
    for src,ax,p in (("current",a.fold,a),("run4",a.ax,a.src)):
        T=M@a.D@ax.G
        for g in (0.,.375,1.):
            f=p.features(h,g);native=p.mount(h,g)
            if src=="current":
                raw=o.source_mesh(*issued["mounts"][f"{g:g}/"]);assert skin(raw,native)<.00004
            else:raw=native  # run4's own immutable issued mount
            tests[f"{src}/{g:g}"]=[cut_leaf(raw,f,T,ax,w) for w in (.06,.10,.18)]
            if src=="current" and g==1.:
                for omit in ("cross-toe","cross-guide"):
                    tests[f"{src}/1/no-{omit}"]=[cut_leaf(p.mount(h,g,omit),f,T,ax,w) for w in (.06,.10,.18)]
    assert not any(d["button_separates_from_key"] for d in tests["current/1"])
    assert all(d["button_separates_from_key"] for n in ("run4/1","current/1/no-cross-toe","current/1/no-cross-guide") for d in tests[n])
    out=dict(tag=TAG,hand=h,adapter_sha=o.sha(OUT/"adapter.py"),geometry_sha=o.sha(OUT/h/"geometry.json"),
             selection_sha=o.sha(OUT/"selected.json"),section_sha=o.sha(OUT/h/"sections.json"),
             nominal_loads_sha=o.sha(OUT/h/"loads.json"),active_area_floor_mm2=.50,actual_face_exposure=faces,
             sides_test="Intersect real occupied seats on -eps/+eps AND subtract the opposite-side occupancy of both entire physical owners. No projected imaginary planar bearing.",
             inadequate_exposed_faces=unavailable,seated_yoke_toe_interference=over,mid_leaf_severs=tests,
             independent_parametric_g=True,independent_released_mesh_motion=False,
             distinction="run4 has other tangent contacts at g=0 and .375; at g=1 only W5 still attaches the full button to the rail after all three actual leaf-only kerfs.",
             cap_roles=sorted(unavailable+["cross-front","cross-rear"]),
             why_also_disable_auxiliary_cheeks="They independently back the invalid front toe; with no input, do not introduce a self-equilibrated guide preload. The rear anvil and original passive seat remain available.",
             disposition="HOLD: geometry unchanged. No operational or compatible seated-load pass; re-solve every signed row without the buried front face.")
    o.put(OUT/h/"contact-audit.json",out)
    print("GATE FAIL",h,"seated toe/yoke",over["full_mm3"],"mm3; true exposed toe",
          faces["fork-toe"]["sections"][0]["actual_opposed_exposed_mm2"],"vs 0.50 mm2; mid-leaf sever at full release still one body.")
    print("NEGATIVE CONTROL OK",h,"true run4 release and physical toe or jaw removal each give two bodies; 0.02 mm inset still overlaps",
          over["inset_solid_checks"][-1]["remaining_true_common_mm3"],"mm3; positive section alone falsely claims",faces["fork-toe"]["nominal_mm2"],"mm2.")


if __name__=="__main__":
    hand=sys.argv[1];assert hand in ("R","L");measure(hand)
