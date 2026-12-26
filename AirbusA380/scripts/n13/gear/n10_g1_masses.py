"""N10 G1: deposited masses and CGs per part in the 1:200 body frame, for the airframe builder's N-CG.

usage: n10_g1_masses.py ROUND OUT_JSON
Reads ROUND/deposits.pkl (written by n10_g1_gates.py from ROUND/sliced.3mf), ROUND/parts.json, ROUND/gates.log.
"""
import json
import math
import pickle
import re
import sys
from pathlib import Path

import numpy as np

RHO = 1.26e-3          # g/mm3: Bambu PLA Basic 1.26 g/cm3, the density the slicer uses for its grams
out = Path(sys.argv[1]).resolve()
dst = Path(sys.argv[2]).resolve()
J = json.loads((out / "parts.json").read_text())
P = {r["name"]: r for r in J["parts"]}
plates = json.loads((out / "plates.json").read_text())["plates"]
col = {}
for pl in plates:
    for o in pl["objects"]:
        c = o["path"].rsplit("__", 1)[-1].replace(".stl", "")
        for f in o["filaments"]:
            col[f - 1] = c
D = pickle.loads((out / "deposits.pkl").read_bytes())
log = (out / "gates.log").read_text()
hang_meas = {g: float(v) for g, v in re.findall(r"^GATE G-STOP (\w\w) \w+ hang seat ([\d.]+) deg body", log, re.M)}
gr = {g: dict(b=float(b), h=float(h)) for g, b, h in re.findall(r"^GATE G-R (\w\w) pin [\d.]+ \w+ b ([-\d.]+) h ([-\d.]+)", log, re.M)}


def apply(M, p):
    M = np.asarray(M, float)
    return (M[:3, :3] @ p + M[:3, 3]).tolist()


parts, ctl = {}, {}
for plate, d in D.items():
    for n, tools in d["mass"].items():
        v = sum(x[0] for x in tools.values())
        mom = sum(np.asarray(x[1]) for x in tools.values())
        cgp = mom / v
        r = P[n]
        g = {col.get(t, "T%d" % t): round(x[0] * RHO, 4) for t, x in sorted(tools.items())}
        rec = dict(plate=plate, kind=r["kind"], grams=dict(g, total=round(v * RHO, 4)), volume_mm3=round(v, 3),
                   cg_print=[round(c, 4) for c in cgp.tolist()],
                   cg_body={pose: [round(c, 4) for c in apply(M, cgp)] for pose, M in r["maps"].items()},
                   moving=(r["kind"] == "bogie_half"))
        (ctl if n.startswith("CTL") else parts)[n] = rec

bogies = {}
for gh in ("WR", "WL", "BR", "BL"):
    A, B = parts[gh + "-bogie-A"], parts[gh + "-bogie-B"]
    gear = gh[0]
    ruled = J["hang"][gear]
    MA_t, MA_h = (np.asarray(P[gh + "-bogie-A"]["maps"][k], float) for k in ("table", "hang"))
    Rr = MA_h @ np.linalg.inv(MA_t)                 # body-frame rigid motion table -> ruled hang (rotation about the pin axis)
    th_r = math.degrees(math.atan2(Rr[0, 2], Rr[0, 0]))
    R2 = Rr[np.ix_([0, 2], [0, 2])]; t2 = Rr[[0, 2], 3]
    pin_xz = np.linalg.solve(np.eye(2) - R2, t2)
    mA, mB = A["grams"]["total"], B["grams"]["total"]
    cg = {}
    for pose in ("table", "hang"):
        cg[pose] = ((np.array(A["cg_body"][pose]) * mA + np.array(B["cg_body"][pose]) * mB) / (mA + mB))
    th_m = hang_meas.get(gh)
    if th_m is not None:
        th = math.radians(math.copysign(th_m, th_r))
        Rm = np.array([[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]])
        q = cg["table"][[0, 2]] - pin_xz
        xz = Rm @ q + pin_xz
        cg["hang_measured"] = np.array([xz[0], cg["table"][1], xz[1]])
    rel = cg["table"][[0, 2]] - pin_xz
    bogies[gh] = dict(parts=[gh + "-bogie-A", gh + "-bogie-B"], grams=round(mA + mB, 4),
                      grams_by_colour={k: round(A["grams"].get(k, 0) + B["grams"].get(k, 0), 4)
                                       for k in sorted(set(A["grams"]) | set(B["grams"])) if k != "total"},
                      pin_body_xz=[round(c, 4) for c in pin_xz.tolist()],
                      hang_ruled_deg_body=ruled, hang_measured_deg_body=th_m,
                      map_rotation_deg=round(th_r, 3),
                      cg_body={k: [round(c, 4) for c in v.tolist()] for k, v in
                               (("table", cg["table"]), ("hang_ruled", cg["hang"]),
                                ("hang_measured", cg.get("hang_measured", cg["hang"])))},
                      cg_rel_pin_table_body_xz=[round(c, 4) for c in rel.tolist()],
                      g_r_gate_b_h_pin=gr.get(gh))

fixed = {n: r for n, r in parts.items() if not r["moving"]}
tot = lambda rs: round(sum(r["grams"]["total"] for r in rs), 4)
plates_out = {}
for plate, d in D.items():
    st = d["stats"]
    plates_out[plate] = dict(gcode_sha256=d["sha"], slicer=st,
                             parts_deposited_g=tot([r for n, r in {**parts, **ctl}.items() if r["plate"] == plate]))
res = dict(
    round=out.name, units="grams, mm; 1:200 body frame (X aft, Y starboard, Z up, datum attitude), as in assembly-ready.ok",
    method="deposited G-code extrusion per tool (E x filament area) x %.2f g/cm3; CG = extrusion-volume-weighted path midpoints "
           "(z = layer mid); print -> body via the parts.json pose maps. Excludes prime tower, flush, wipe, support, brim and skirt paths (slice reader role filter)." % (RHO * 1e3),
    parts=parts,
    bogies_moving=bogies,
    totals=dict(model_parts_g=tot(parts.values()), fixed_g=tot(fixed.values()), moving_bogies_g=tot(
        [r for r in parts.values() if r["moving"]]),
        cg_fixed_body=[round(c, 4) for c in (sum(np.array(r["cg_body"]["fixed"]) * r["grams"]["total"] for r in fixed.values())
                                             / sum(r["grams"]["total"] for r in fixed.values())).tolist()]),
    controls_plate_C1=ctl,
    plates=plates_out)
dst.write_text(json.dumps(res, indent=1))
print("masses ->", dst)
for gh, b in bogies.items():
    print(gh, b["grams"], "g; hang", b["hang_measured_deg_body"], "cg table", b["cg_body"]["table"], "rel pin", b["cg_rel_pin_table_body_xz"],
          "map rot", b["map_rotation_deg"])
print("totals", res["totals"])
for n in ("WR-leg-upper", "WR-leg-lower", "N-leg", "N-wheel-R", "WL-leg-lower"):
    print(n, parts[n]["grams"], parts[n]["cg_body"])
