"""C30 shipped-gear gates on the KIT G-code (plate 5): G5-gear, G6 (lug, stack/slot, cheek), G12-gear (lug net, oleo X8b), G12-slot,
FB4 classic walls, each with an in-kit negative control where the measurement allows, plus the proof control jobs re-read.
usage: c30kitgear.py PROJECT SLICE_JSON PROOF_DIR [OUT_JSON]  -> OUT_JSON (default <project>_gear.json); exit 1 on a failed gate or a
control that does not fail.
FF10 C07/C08: width-true anchors (+ synthetic anchor controls); FB5 road counter = own end-cap seam closure only, before/after counts
logged; FB5 controls C-b1..C-b6 on this plate (C-b5 hairpin + foreign bead, C-b6 real two-into-one deletion).
Slicer support (e.g. under the gear keels) is never a model road (feature-excluded from every model mask) and backs the model road
above it in G5-gear when its top lies within h + 0.21 below the course (support Z gap 0.20).
The measuring functions are proof_gates.py's (same print frames: P5 = proof frames); only bed offsets/object names come from the kit.
"""
import json
import sys
from pathlib import Path

PROJ, SJ, PD = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUTJ = Path(sys.argv[4]) if len(sys.argv) > 4 else PROJ.with_name(PROJ.name.replace(".gcode.3mf", "_gear.json"))
sys.argv = [sys.argv[0], str(PD)]
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402

info = json.loads((PD / "PJ-G/pjg_info.json").read_text())
i2 = json.loads((PD / "PJ-G2/pjg_info.json").read_text())
gear = json.loads(SJ.read_text())["gear"]
R = P.load(PROJ, 5)
OUT = {}


def kinfo(nm):
    k = gear[nm]
    if nm.startswith("truck_"):
        base = info["truck_wing" if "Wing" in nm else "truck_body"]
    elif nm.startswith("leg_"):
        base = i2["leg_wing_e400_thick"] if "Wing" in nm else info["leg_body_e400_thick"]
    else:
        base = info["nose_slim"]
    return dict(base, bed_offset=k["bed_offset"])


ok_all = True
sup = P.feat_mask(R, P.SUPPORT_FEATS)
Q.line("INFO", "kit P5 slicer support roads (never model roads; back G5-gear within h + 0.21)", True,
       f"{int(sup.sum())} roads, z {float(R['ztop'][sup].min()) if sup.any() else 'na'}-{float(R['ztop'][sup].max()) if sup.any() else 'na'}")
co = Q.classic_objects(PROJ)
legs = {k: v for k, v in co.items() if k.startswith("leg_")}
ok_all &= Q.gate("FB4 kit P5 every leg object wall_generator = classic", len(legs) == 4 and all(v == "classic" for v in legs.values()),
                 ", ".join(f"{k}:{v}" for k, v in legs.items()))
for nm in gear:
    inf = kinfo(nm)
    v = P.run_verdict(P.unbacked_runs(R, Q.model_mask(R, nm)))
    ok_all &= Q.gate(f"G5-gear kit {nm} unbacked <= 4.0", v["ok"], f"worst {v['worst_run']} floating {v['n_floating']}")
    OUT[nm] = dict(unbacked=v)
    if inf["kind"] == "leg":
        res = Q.leg_eye(R, nm, inf); e = Q.eye_verdict(res)
        ok_all &= Q.gate(f"G6 lug kit {nm}: bore 1.95-2.15, wall >= 0.90 with 2 roads", e["ok_bore"] and e["ok_wall"],
                         f"bore {e['bore_min']:.4f}-{e['bore_max']:.4f} wall {e['wall_min']:.4f} roads {e['roads_min']}")
        ok_all &= Q.gate(f"G12-gear lug net kit {nm} >= 2.0 mm2", e["ok_net"], f"{e['net']:.4f} mm2")
        OUT[nm]["eye"] = {k: e[k] for k in e if k != "courses"}
    if inf["kind"] in ("leg", "nose"):
        rows = Q.oleo_meas(R, nm, inf)
        ok_all &= Q.gate(f"G12-gear oleo kit {nm} >= 85 % CAD and >= 4 roads", all(r["ratio"] >= 0.85 and r["roads"] >= 4 for r in rows),
                         " ".join(f"Ø{r['d']}:{r['ratio']:.3f}/{r['roads']}" + (f"(m{r['merges']})" if r.get("merges") else "") for r in rows))
        OUT[nm]["oleo"] = rows
    if inf["kind"] == "truck":
        t = Q.truck_meas(R, nm, inf)
        ok_all &= Q.gate(f"G6 kit {nm} stack <= 3.456 / slot >= 1.40 / cheek 1.68-1.74 common + every slice",
                         t["stack"] <= 3.456 and t["slot"] >= 1.40 and 1.68 <= t["cheek_common"] <= 1.74 and t["cheek_min"] >= 1.68
                         and t["cheek_max"] <= 1.74,
                         f"stack {t['stack']:.4f} slot {t['slot']:.4f} cheek {t['cheek_common']:.4f} ({t['cheek_min']:.4f}-{t['cheek_max']:.4f})")
        OUT[nm]["truck"] = t
    if nm.startswith("leg_") and "Wing" in nm:
        sm = Q.slot_meas(R, nm, inf)
        ok_all &= Q.gate(f"G12-slot kit {nm}: deposited gap >= 0.30 every course, no fill", sm["gap_min"] >= 0.30 and sm["fill"] == 0,
                         f"gap min {sm['gap_min']} fill {sm['fill']} courses {sm['courses']}")
        sc = Q.slot_meas(R, nm, inf, shift=-0.35)
        Q.control(f"G12-slot kit {nm} tongue shifted -0.35", not (sc["gap_min"] >= 0.30 and sc["fill"] == 0), f"gap min {sc['gap_min']}")
        OUT[nm]["slot"] = sm
# FF10 C08 FB5 counter: before/after over every lug / oleo ray of this plate, then the counter controls on this plate
OUT["FB5_counts"] = Q.count_summary("KIT P5 FB5")
fc = Q.fb5_controls(R, "leg_Gear_L_Body", kinfo("leg_Gear_L_Body"))
for kk, v in fc.items():
    Q.line("CONTROL", f"KIT P5 FB5 {kk}", v["ok"], (Q.FB5_LAB[kk] if v["ok"] else "CONTROL GAVE WRONG COUNT ") + v["msg"])
OUT["fb5_controls"] = fc
Q.anchor_control_lines("KIT P5")
# in-kit controls on the kit G-code itself
ci = json.loads((PD / "PJ-G-ctl/pjg_info.json").read_text())       # Z5 G6/G12 controls (same measuring functions)
RC = P.load(PD / "PJ-G-ctl/C30_PJ-G_controls.gcode.3mf")
for nm, lab in (("ctl_eye390", "G6 Ø3.90/2.15 eye"), ("ctl_oneroad", "G6 one-road eye")):
    inf = dict(ci[nm]); inf["eye_od"] = inf.get("eye_od", 3.90)
    e = Q.eye_verdict(Q.leg_eye(RC, nm, inf))
    Q.control(lab, not (e["ok_bore"] and e["ok_wall"]), f"bore {e['bore_min']:.4f}-{e['bore_max']:.4f} wall {e['wall_min']:.4f} roads {e['roads_min']}")
    if nm == "ctl_oneroad":
        Q.control("G12-gear thin one-road eye net section", not e["ok_net"], f"{e['net']:.4f} mm2")
t = Q.truck_meas(RC, "ctl_comb_1.85", ci["ctl_comb_1.85"])
Q.control("G6 cheek CAD 1.85", not (1.68 <= t["cheek_common"] <= 1.74 and t["cheek_min"] >= 1.68 and t["cheek_max"] <= 1.74),
          f"common {t['cheek_common']:.4f} per-slice {t['cheek_min']:.4f}-{t['cheek_max']:.4f}")
t = Q.truck_meas(RC, "ctl_filled", ci["ctl_filled"])
Q.control("G6 filled slot", not (t["slot"] >= 1.40), f"slot {t['slot']:.4f}")
t = Q.truck_meas(RC, "ctl_lug2", ci["ctl_lug2"])
Q.control("G6 2.0 lug (stack 4.20)", not (t["stack"] <= 3.456), f"stack {t['stack']:.4f}")
R3 = P.load(PD.parent / "proof3/PJ-G/C30_PJ-G_gear.gcode.3mf")
i3 = json.loads((PD.parent / "proof3/PJ-G/pjg_info.json").read_text())["leg_wing_e400_thick"]
i3 = dict(i3, dz0=i2["leg_wing_e400_thick"]["dz0"], leaf="LEAF-FUSED")
s3 = Q.slot_meas(R3, "leg_wing_e400_thick", i3)
Q.control("G12-slot fused wing-thick leg (proof3)", not (s3["gap_min"] >= 0.30 and s3["fill"] == 0), f"gap min {s3['gap_min']} fill {s3['fill']}")
inf = kinfo("leg_Gear_L_Body"); inf_t = dict(inf, oleo=[x + 0.6 for x in inf["oleo"]])
rows = Q.oleo_meas(R, "leg_Gear_L_Body", inf_t)
Q.control("G12-gear kit oleo vs CAD +0.6 (deposits short of CAD)", not all(r["ratio"] >= 0.85 and r["roads"] >= 4 for r in rows),
          " ".join(f"Ø{r['d']}:{r['ratio']:.3f}/{r['roads']}" for r in rows))
R1 = P.load(Q.CHAL / "pc-gear/sliced.3mf")
v = P.run_verdict(P.unbacked_runs(R1, ~P.feat_mask(R1, P.SKIP_TEST)))
Q.control("G5-gear E1b side-down truck (pc-gear)", not v["ok"], f"worst run {v['worst_run']} floating {v['n_floating']}")
co_a = Q.classic_objects(PD.parent / "proof/PJ-G/C30_PJ-G_gear.gcode.3mf")
Q.control("FB4 Arachne slice (proof/PJ-G)", not all(v == "classic" for k, v in co_a.items() if k.startswith("leg")), str(set(co_a.values())))
OUTJ.write_text(json.dumps(dict(ok=ok_all, res=OUT, lines=Q.LINES), indent=1, default=str))
bad = [s_ for s_ in Q.LINES if (s_.startswith("GATE") and ": PASS" not in s_) or (s_.startswith("CONTROL") and "NEGATIVE CONTROL OK" not in s_)]
sys.exit(0 if ok_all and not bad else 1)
