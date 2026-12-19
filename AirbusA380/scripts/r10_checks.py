"""Pass/fail ledger for the *frozen* exterior criteria; never for release."""


def decisions(rep):
    g,c=rep["gates"],rep["controls"];res={}
    def row(k,status,text):res[k]={"status":status,"evidence":text}
    def cad(k,q,text):row(k,"CAD PASS" if q else "FAIL",text)
    def neg(k,q,text):row(k,"NEGATIVE CONTROL OK" if q else "CONTROL FAILED",text)
    def opened(k,text):row(k,"OPEN",text)
    mesh=g["source_mesh"];cad("layout",not mesh["not_watertight"] and not mesh["exact_zero_area_faces"],
        f"{mesh['owners']} world mesh owners; open={mesh['not_watertight']}; zero-area faces={mesh['exact_zero_area_faces']}")
    reg=g["registered_hashes"];cad("source registration",reg["registration_equal"] and all(reg["stls"].values()) and g["stand_sha_same"],
        f"{sum(reg['stls'].values())}/{len(reg['stls'])} registration STL hashes, registration.json and stand match; diagnostic inputs={reg['diagnostic']}")
    out=g["regressions"]
    err=max(abs(v) for key in ["Fence L","Fence R","Alloy intake lip InR","GP7270 fan cowl InR","Core exhaust InR"] for v in out[key])
    surf=max(abs(v) for v in out["upper_body_halfbreadth_deltas"])
    plan=max(abs(v) for a in out["outer_plan_deltas"] for v in a[1:])
    cad("regressions",max(err,surf,plan)<=.05 and abs(out["overall_xyz"][0]-200)<=.05 and abs(out["overall_xyz"][1]-219.30)<=.05,
        f"XYZ={list(map(float,out['overall_xyz']))}; protected owner bounds Δ{err:.6f}, sampled upper half-breadth Δ{surf:.6f}, outer foil plan Δ{plan:.6f} mm")
    sec=max(d["symmetry"] for d in g["S2"].values());pair=max(g["S1_pylon_mirror"].values())
    cad("S-1",max(g["S1_fin"],g["S1_finished_fin"],sec,pair)<=.02,
        f"fin {g['S1_finished_fin']:.6f}, maximum pylon section error {sec:.6f}, mirrored surface error {pair:.6f} mm")
    neg("S-1 old camber",c["S1_run7_fin"]>.02,f"run7 fin |Ymin+Ymax|={c['S1_run7_fin']:.5f} > .02 mm")
    v=g["S2"].values();pre=g["S2_actual_assembled_preview"].values()
    front=max(t["LE_delta"] for t in pre);aft=max(t["aft_delta"] for t in pre)
    w=min(t["wing_contact_mm2"] for t in v);p=min(t["cowl_contact_mm2"] for t in v)
    gap=max(max(t["wing_gap"],t["cowl_gap"]) for t in v)
    cad("S-2",front<=.35 and aft<=.01 and w>0 and p>0 and gap<=.01,
        f"preview union upper Δ front/aft={front:.5f}/{aft:.5f} mm; minimum wing/cowl contact={w:.4f}/{p:.4f} mm²; gap={gap:.4f} mm")
    front=max(t["LE_delta"] for t in c["S2_run7"].values());aft=max(t["aft_delta"] for t in c["S2_run7"].values())
    neg("S-2 old top",front>.35 or aft>.01,f"run7 grid overshoots {front:.4f}/{aft:.4f} mm against +.35/+.01")
    err=max(abs(t[1]-t[2]) for t in g["S3"]);old=max(abs(t[1]-t[2]) for t in c["S3_run7"])
    cad("S-3",err<=.30,f"y=10/18/28/40/55: max lower-skin error {err:.6f} mm; first station extrapolates the first exposed AC stroke under the fairing")
    neg("S-3 old rows",old>.30,f"run7 maximum trace error {old:.4f} mm")
    cs=g["S4"];width=[r["width"] for r in cs];offset=max(abs(r["measured_y"]-r["y"]) for r in cs)
    cad("S-4 shape",all(sum(r["wing"]==tag for r in cs)==5 for tag in "LR") and min(width)>=.9 and max(width)<=1.1 and offset<=.5,
        f"{len(cs)} integral canoes; width {min(width):.4f}..{max(width):.4f}, station error {offset:.5f}, depth {min(r['depth'] for r in cs):.3f}..{max(r['depth'] for r in cs):.3f} mm")
    neg("S-4 narrow",c["S4_narrow"]["width"]<.9,f"measured {c['S4_narrow']['width']:.3f} < .90 mm")
    opened("S-3/4 installed/path","Corrected-skin W1/B1 bay/rotor fit; perimeters, support contacts, narrow gap fill. TE-zero fallback not invoked without a slice.")
    sz=g["S5_type"];vals=[a for letters in sz["per_glyph_stroke_counter_residue_mm2"].values() for a in letters]
    cad("S-5/G-a shape",sz["passed"] and max(g["S5_parity"].values())<=.25,
        f"maximum stroke/counter opening residue {max(v[0] for v in vals):.6f}/{max(v[1] for v in vals):.6f} mm²; X parity {max(g['S5_parity'].values()):.5f} mm")
    for k,lim in [("spur",.015),("counter",.011),("size3",.015)]:
        v=sz["controls"][k];neg("G-a "+k,v>lim,f"{v:.5f} > {lim:.3f} mm²")
    neg("S-5 old parity",c["S5_parity_run7"]["MERIDIAN"]>.25,f"MERIDIAN bounds differ by {c['S5_parity_run7']['MERIDIAN']:.4f} mm")
    glyph=[v for letters in g["D12"].values() for v in letters];exp=sum(v["expected"] for v in glyph);found=sum(v["found"] for v in glyph)
    errs=sum(v["bad_hits"] for v in glyph);step=max(v["max_abs_step"] for v in glyph)
    cad("D12 own-colour normal probes",exp==found and errs==0 and g["D12_fin_core"]>=.4,
        f"{found}/{exp} found, {errs} bad; max |step|={step:.8f} mm, lateral={max(v['max_lateral'] for v in glyph):.8f} mm, normal={max(v['max_angle'] for v in glyph):.3f}°, fin core={g['D12_fin_core']:.4f} mm")
    v=c["D12_deleted"];neg("D12 missing",v["missing"]==v["expected"]>0,f"deleted colour owner: {v['missing']}/{v['expected']} missing on intact host")
    v=c["D12_mixed"];neg("D12 mixed",v[0]["bad_hits"]==v[0]["missing"]==0 and all(r["bad_hits"]>0 for r in v[1:]),
        f"0/+.64/+.81 mm: bad hits {[r['bad_hits'] for r in v]}")
    v=c["D12_run7_correspondence"];bad={k:sum(r["missing"]+r["bad_hits"] for r in a) for k,a in v.items()}
    neg("D12 run7",all(bad.values()),f"native run7 outlines and their own colour owners: failed probes {bad}")
    opened("G-a/D12 deposited","≥80% top-layer stroke medial path and ≥.24 mm normal colour stock; .10 mm stock control pending on actual G-code.")
    d=g["D13"];clear=min(r["inlay_gap"] for r in d)
    cad("S-6/D13 CAD footprint",len(d)==16 and clear>=.40,
        f"{len(d)} passenger outlines; mid-depth width {min(r['actual_mid_depth_opening'] for r in d):.4f}..{max(r['actual_mid_depth_opening'] for r in d):.4f} mm, nominal .20 mm depth (measured {min(r['side_edge_normal_depth'] for r in d):.4f}..{max(r['side_edge_normal_depth'] for r in d):.4f}); minimum inlay clearance {clear:.4f} mm")
    v=g["S6_windows"]["export"];old=c["S6_run7"]
    cad("S-6 window cap",v["main_xmax"]<=145.2 and v["cockpit"]==6,
        f"{old['cabin']} → {v['cabin']} cabin cells, {v['cockpit']} cockpit; only the aft-M5 window per side removed, main-row aft edge {v['main_xmax']:.4f} mm")
    neg("S-6 old cap",old["main_xmax"]>145.2,f"run7 main-row aft edge {old['main_xmax']:.4f} > 145.2 mm")
    opened("D13 deposited","≥.30 opening, ≥.12 inward wall deviation on ≥80% of layers, ≥.80 underlying stock; .30 groove control not sliced.")
    v=list(g["S7"].values());sill=max(t["sill_delta"] for t in v);plane=max(t["facet_plane_residual"] for t in v)
    mull=min(min(t["exposed_mullions"]) for t in v);width=min(min(t["exposed_pane_widths"]) for t in v)
    edges=max(max(t["side_2_3_trace_error"]) for t in v);s1=max(t["side_1_visible_sill_error"] for t in v)
    cad("S-7 measurable facets",all(t["count"]==3 and .45<=2*t["pillar_half"]<=.50 and t["uncut_recess_probes"]==t["face_probes"]
        and 0<=min(t["uncut_normal_recess"])<=max(t["uncut_normal_recess"])<=.08 for t in v)
        and sill<=.25 and plane<=.01 and mull>=.40 and width>=.60 and edges<=.25 and s1<=.25,
        f"6 panes, sill Δ{sill:.3f}, pillar {2*v[0]['pillar_half']:.3f}, minimum mullion/width {mull:.3f}/{width:.3f}, plane residual {plane:.8f}, uncut-skin recess {max(v[0]['uncut_normal_recess']):.6f}, visible No.1 sill {s1:.4f}, No.2/3 {v[0]['side_2_3_trace_error']} mm")
    opened("S-7 reference coverage","No.1's upper edge is occluded in AC34 Side. The measured .25 check covers the visible stroke, not an invented complete side polygon.")
    old=max(t["sill_delta"] for t in c["S7_run7"].values());neg("S-7 old sill",old>.25,f"run7 ΔZ {old:.4f} > .25 mm")
    neg("S-7 deep facet",c["S7_deep"]["recess"]>.08,f"{c['S7_deep']['recess']:.2f} > .08 mm")
    v=g["S8_protected"]
    if v:row("S-8","STOP",f"traced vertex {v['point']}: required ΔZ {v['required_delta']:.4f} mm inside padded FS lip ROI; limit .005. Retained x=2 ring delta {list(map(float,g['S8_ring2_run7_delta']))}.")
    else:
        err=max(max(abs(v) for v in r["error"]) for r in g["S8"][:5])
        angle=min(min(t) for t in g["S8_tip_angles"])
        cad("S-8",err<=.15 and angle>=80 and max(map(abs,g["S8_ring2_run7_delta"]))<=.00001,
            f"trace error {err:.5f} mm, minimum tip angle {angle:.3f}°, x=2 ring deltas {list(map(float,g['S8_ring2_run7_delta']))}")
    old=max(max(abs(v) for v in r["error"]) for r in c["S8_run7"][:5])
    neg("S-8 cone",old>.15,f"run7 largest trace residual {old:.4f} > .15 mm")
    v=g["G-d_chin"];cad("G-d no-GC chin",v["raw_ground_max_abs"]<=.10,
        f"ground-pinned AC34 side max {v['raw_ground_max_abs']:.4f} vs .10 mm; original RD1 registration gives {v['pinned_RD1_max_abs']:.4f} mm; pre-FT-S installation")
    opened("G-d installed ROIs","After installation: clipped two-sided surface distance and area vs fixed lip/seat/active CUT baselines; .02 shifted patch inside/outside controls.")
    def trace_err(rows):return max(max(abs(l-L),abs(r-R)) for _,l,r,L,R,*_ in rows)
    f=trace_err(g["S9_fin"]);h=trace_err(g["S9_stab"]);o=max(t["overlap"] for t in g["S9_stab_joint"].values());gap=max(t["gap"] for t in g["S9_stab_joint"].values())
    cad("S-9 fin/stabilizers",max(f,h)<=.5 and o<=1e-4 and gap<=.01,
        f"LE/TE max error fin {f:.5f}, H-stab {h:.5f} mm, overlap {o:.8f} mm³, seam gap {gap:.6f} mm")
    old=trace_err(c["S9_fin_run7"]);neg("S-9 old fin/root",old>.5 and c["S9_old_stab_root"]>1.0,
        f"old fin max error {old:.3f} mm, H-stab input root |Y|={c['S9_old_stab_root']:.3f} vs 1.0")
    end=g["G-b_trace"][-1];ratio=g["G-b_H_over_W"]
    cad("G-b terminal aspect",.74<=ratio<=1.35,
        f"terminal H {end['H']:.4f}, W {end['W']:.4f} mm; H/W {ratio:.4f} vs [.74,1.35]. Last-3-mm max H/W errors vs traced continuation {g['G-b_dual']['height_max_abs']:.5f}/{g['G-b_dual']['width_max_abs']:.5f} mm. Crown partly hidden; no widening.")
    a,b=c["G-b_slabs"];neg("G-b slab both ways",a>1.35 and b<.74,f"actual run7 end {a:.4f}, rotated {b:.4f}")
    v=g["G-c"];opened("G-c APU",f"D={v['diameter']:.4f} mm → {v['variant']}. Deposited disc/rim not proven; plain end if they fail.")
    neg("G-c nominal narrow rim",c["G-c_thin_rim"]<.45,f"CAD .125 < .45 mm; deposited test not credited")
    neg("G-c discontinuity arithmetic",c["G-c_bead_air_gap"]>.02,f".46 pitch minus .30 bead = {c['G-c_bead_air_gap']:.2f} air > .02 mm; actual slice pending")
    fs=list(g["S11"].values());m={k:min(r["minima"][k] for r in fs) for k in fs[0]["minima"]}
    nr=sum(sum(v==6 for v in a["rib_radius_probes"]) for a in fs)
    cad("S-11 CAD",nr==64 and m["relief"]>=.24 and m["width"]>=.40 and m["gap"]>=.30 and m["lip_setback"]>=.30 and m["face_setback"]>=.57 and m["face_stock"]>=.45,
        f"{nr}/64 ribs × 6 radii; min relief {m['relief']:.4f}, width {m['width']:.4f}, gap {m['gap']:.4f}, rib/face setback {m['lip_setback']:.4f}/{m['face_setback']:.4f}, face stock {m['face_stock']:.4f} mm")
    old=max(max(r["relief_at_radii"]) for r in c["S11_run7"].values());neg("S-11 run7 relief",old<.24,f"even the best of six radius minima only {old:.4f} < .24 mm")
    neg("S-11 hidden foot CAD only",abs(c["S11_no_foot_CAD_mm3"])<1.e-9,f"removing rib foot leaves ≈0 mm³ face engagement; NOT deposited anchoring")
    opened("S-11 deposited","Relief, ≥.40 bead width, open gaps, ≥.03 deposited overlap, zero unanchored ribs and no-foot control; no 12-rib fallback invoked.")
    units=[u["positive_components"] for u in g["engine_units"].values()]
    cad("engine source units",units==[1]*4,f"four assembled outline units have positive component counts {units}")
    neg("source orphan",c["orphan_source"]==["Pylon InL"],f"deleted manifest owner detected: {c['orphan_source']}; NOT the packed gate")
    opened("partition/S-10/caps","Final packed ownership/orphan control, seam-down keys/joints, installed struts and bays, per-plate time/grams/transitions and stand totals: integration-owned.")
    return res
