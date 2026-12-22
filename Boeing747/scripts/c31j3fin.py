"""FINAL-J4 J4-1 (supersedes FINAL-J3 J3-2 +0.50) build-stage gates for the fin moved aft by C31_FIN_DX (1:200 frame; +0.80
installed at K 1.25).

Usage: PY c31j3fin.py NEW_BASE REF_BASE OUT [--ctl DX0_BASE]
  NEW_BASE  build.py output with C31_FIN_DX (default 0.64)              (run75base)
  REF_BASE  the run70case base (built fin)                              (run4base)
  DX0_BASE  control build with C31_FIN_DX=0 (must equal REF per-STL)    (run71ctl_dx0)
Reads fin_livery.json and the build log NEW_BASE.log (the build asserts R5c / T1 / A2.10 and prints their values).

Gates
  J3-LIV-U   every livery segment (ring, 4 stripes and the white separators, LE/TE ends) keeps its u-extent
             u = (x - LE) / chord per 0.24 layer: |u_new - u_ref| <= 0.002 (J3-2: the livery follows the fin in u).
  J3-LIV-X   absolute x of every segment end moves by C31_FIN_DX: |dx(1:200) - 0.64| <= 0.01.
  J3-R5c     fin root over keel >= 1.0 (J4-1 expects about +1.360).
  J3-T1      T1 cone fairness: cone dev and buried >= 0.3 unchanged from REF.
  J3-A2.10   stab dorsal / stab over keel / tip lower unchanged: -0.730 / +2.020 / 24.88.
Controls (must FAIL)
  CTL-DX0    the C31_FIN_DX = 0 build: J3-LIV-X reads dx 0.
  CTL-U      the new livery with the ring's aft end moved +0.005 chord on one layer: J3-LIV-U.
  CTL-R5c    the build's own c26 root 20.0 control value (< 1.0).
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

S200 = 1.766575            # C29 build unit -> 1:200 mm (c30geo S at K 1)
DX_RULED = 0.64            # 1:200 (FINAL-J4 J4-1; J3-2 0.40 superseded)
TOL_U, TOL_X = 0.002, 0.01
A210 = (-0.730, 2.020, 24.88)
LINES, BAD = [], [0, 0]


def out(s):
    print(s, flush=True); LINES.append(s)


def gate(n, ok, d):
    out(f"GATE {n}: {'PASS' if ok else 'FAIL'} {d}"); BAD[0] += 0 if ok else 1


def control(n, gate_passed, d):
    out(f"CONTROL {n}: {'PASS -> NEGATIVE CONTROL BAD' if gate_passed else 'FAIL -> NEGATIVE CONTROL OK'} {d}")
    BAD[1] += 1 if gate_passed else 0


def livery(base):
    return json.load(open(Path(base) / "fin_livery.json"))


def compare(ref, new):
    """per segment end: du (u-extent change) and dx (absolute shift, 1:200). Layers are matched by zb; segments by order."""
    du, dx, nseg, mism = [], [], 0, []
    lr = {round(L["zb"], 4): L for L in ref["layers"]}
    for L in new["layers"]:
        R = lr.get(round(L["zb"], 4))
        if R is None or len(R["segs"]) != len(L["segs"]) or [s[3] for s in R["segs"]] != [s[3] for s in L["segs"]]:
            mism.append(L["zb"]); continue
        cr, cn = R["te"] - R["le"], L["te"] - L["le"]
        for sr, sn in zip(R["segs"], L["segs"]):
            nseg += 1
            for i in (0, 1):
                du.append(abs((sn[i] - L["le"]) / cn - (sr[i] - R["le"]) / cr))
                dx.append((sn[i] - sr[i]) * S200)
    return dict(nseg=nseg, layers=len(new["layers"]), layer_mismatch=mism, du_max=max(du) if du else None,
                dx_min=min(dx) if dx else None, dx_max=max(dx) if dx else None)


def log_values(log):
    t = Path(log).read_text()
    r5 = re.search(r"R5c fin root: margin over keel ([+-][\d.]+) \(>=1.0; control c26 root 20.0 ([+-][\d.]+)\)", t)
    t1 = re.search(r"T1 cone dev ([\d.]+), end ([\d.]+), buried ([\d.]+)", t)
    a2 = re.search(r"A2.10 stab: dorsal ([+-][\d.]+) .*?stab over keel at x185 ([+-][\d.]+) .*?tip lower ([\d.]+)", t)
    dxl = re.search(r"C31 J3-2 fin dx ([+-][\d.]+) \(1:200\)", t)
    ok_exit = t.rstrip().endswith("EXIT 0")
    return dict(r5c=float(r5.group(1)) if r5 else None, r5c_ctl=float(r5.group(2)) if r5 else None,
                t1=tuple(float(g) for g in t1.groups()) if t1 else None,
                a210=tuple(float(g) for g in a2.groups()) if a2 else None,
                fin_dx=float(dxl.group(1)) if dxl else None, exit0=ok_exit)


def main():
    new, ref, od = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    ctl = Path(sys.argv[sys.argv.index("--ctl") + 1]) if "--ctl" in sys.argv else None
    od.mkdir(parents=True, exist_ok=True)
    R = {"gate": "J3-2 fin aft (build stage)", "new": str(new), "ref": str(ref), "manifest_sha256": os.environ.get("C31_CASE_SHA")}
    ln, lr = livery(new), livery(ref)
    c = compare(lr, ln)
    R["livery"] = c
    gate(f"J3-LIV-U livery segment u-extents equal run70case +-{TOL_U} ({c['nseg']} segments, {c['layers']} layers)",
         not c["layer_mismatch"] and c["du_max"] is not None and c["du_max"] <= TOL_U,
         f"max |du| {c['du_max']:.2e}; layer mismatches {c['layer_mismatch'][:5]}")
    gate(f"J3-LIV-X livery absolute x +{DX_RULED} +-{TOL_X} (1:200)",
         c["dx_min"] is not None and abs(c["dx_min"] - DX_RULED) <= TOL_X and abs(c["dx_max"] - DX_RULED) <= TOL_X,
         f"dx {c['dx_min']:.5f} .. {c['dx_max']:.5f} (1:200) = {c['dx_min'] * 1.25:.4f} .. {c['dx_max'] * 1.25:.4f} installed")
    vn, vr = log_values(new.parent / (new.name + ".log")), log_values(ref.parent / (ref.name + ".log")) \
        if (ref.parent / (ref.name + ".log")).exists() else None
    R["build_log"] = vn; R["ref_log"] = vr
    gate("J3-BUILD build exit 0 and fin dx printed +0.640 (1:200)", vn["exit0"] and vn["fin_dx"] == DX_RULED, f"exit0 {vn['exit0']} fin dx {vn['fin_dx']}")
    gate("J3-R5c fin root over keel >= 1.0 (J4 expects about +1.360)", vn["r5c"] is not None and vn["r5c"] >= 1.0, f"{vn['r5c']:+.3f}")
    t1ok = vn["t1"] is not None and vn["t1"][2] >= 0.3 and (vr is None or vr["t1"] is None or vn["t1"] == vr["t1"])
    gate("J3-T1 cone (build assert cone_ok) buried >= 0.3, values unchanged from run70case base", t1ok,
         f"dev/end/buried {vn['t1']} (ref {vr['t1'] if vr else 'n/a'})")
    gate(f"J3-A2.10 unchanged {A210}", vn["a210"] is not None and all(abs(a - b) <= 1e-3 for a, b in zip(vn["a210"], A210)), f"{vn['a210']}")
    # ---- controls
    if ctl:
        cc = compare(lr, livery(ctl))
        control("J3-LIV-X CTL-DX0 (C31_FIN_DX 0 build)", cc["dx_min"] is not None and abs(cc["dx_min"] - DX_RULED) <= TOL_X
                and abs(cc["dx_max"] - DX_RULED) <= TOL_X, f"dx {cc['dx_min']:.5f} .. {cc['dx_max']:.5f}")
        R["ctl_dx0"] = cc
    else:
        gate("J3 controls need --ctl DX0_BASE", False, "missing")
    lp = json.loads(json.dumps(ln))
    L = next(L for L in lp["layers"] if any(s[3] == "ring" for s in L["segs"]))
    s = next(s for s in L["segs"] if s[3] == "ring")
    s[1] += 0.005 * (L["te"] - L["le"])
    cp = compare(lr, lp)
    control("J3-LIV-U CTL-U ring aft end +0.005 chord on one layer", not cp["layer_mismatch"] and cp["du_max"] <= TOL_U,
            f"max |du| {cp['du_max']:.4f} at zb {L['zb']}")
    control("J3-R5c CTL-R5c c26 root 20.0 (build's own control value)", vn["r5c_ctl"] is not None and vn["r5c_ctl"] >= 1.0, f"{vn['r5c_ctl']:+.3f}")
    out(f"SUMMARY c31j3fin: gate fails {BAD[0]}, controls passing (BAD) {BAD[1]}")
    R["lines"] = LINES
    R["inputs_sha256"] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (new / "fin_livery.json", ref / "fin_livery.json")}
    (od / "c31j3fin.json").write_text(json.dumps(R, indent=1))
    sys.exit(1 if BAD[0] or BAD[1] else 0)


if __name__ == "__main__":
    main()
