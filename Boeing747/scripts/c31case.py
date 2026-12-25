"""C31 Z1 case manifest (FINAL - C31 Part Z1) and gate G-MAN.

  c31case.py make RUN [--k 1.25] [--pin 1.00] [--inputs DIR ...]   write RUN/c31case.json (one immutable manifest, self-SHA)
  c31case.py gate RUN                                             G-MAN on RUN (+ its four ruled negative controls)
  c31case.py sha RUN                                              print the manifest SHA-256 (gates embed it)

The manifest body holds: route, K, pin_d, pin_len, u, v_W / v_B, slot, kappa_W, caps (route table), recipe/profile hashes, code
hashes, input STL/3MF SHAs, the R1 absolute-constant table (C31 code vs C30 1adec4f, both EVALUATED from the code) and the pin/angle
inventory.  sha256 = SHA-256 of the canonical JSON of the body (sort_keys, compact).  Gate JSONs embed it as "manifest_sha256".

G-MAN PASS needs:
  M1 self-hash: stored sha256 == sha256(body);
  M2 route caps == the ruled CAPS FINAL row of the declared route, and K == the ruled K of the route;
  M3 every absolute-constant row equal to C30 within 1e-9, except rows exempted BY NAME in EXEMPT (wire / bore / eye / slot and
     the F3 lug/gap change);
  M4 every recorded input file re-hashes to its SHA, and no input SHA belongs to the C30 run9 deliverables (stale);
  M5 every RUN/gates/*.json that names a manifest carries THIS sha256.
Controls (must FAIL): K edited without a new SHA; a stale run9 hash; B caps on route A; an unlisted changed absolute (grooves x1.25).
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BASE_COMMIT = "1adec4f"
RUN9 = CP.c30("build/run9")

ROUTES = {   # CAPS FINAL (c31-ruling.txt FINAL - C31): kit and plate caps, "h:mm" / g / changes
    "A": dict(K=1.25, kit=("43:30", 930, 1050),
              plates=dict(P1=("9:50", 270, 185), P2=("23:00", 420, 700), P3=("6:15", 128, 125), P4=("2:00", 85, 0),
                          P5=("2:10", 33, 50)),
              p4_goal_g=75, proofs={"PJ-T31": ("1:15", 15, 0), "PJ-S31": ("1:15", 30, 0)}),
    "A'": dict(K=200 / 144, kit=("45:00", 1060, 1050), p4_goal_g=95, p4_cap_g=110),
    "B1": dict(K=200 / 144, kit=("45:00", 1060, 1050), p4_goal_g=95, p4_cap_g=110),
}
# R1 absolute constants deliberately changed in C31 and exempted BY NAME (F9 R1 "wire/bore/eye/slot"; F3 AMEND 2 lug/gaps).
EXEMPT = {
    "pin_d": "F9 R1 wire: O1.0 steel wire (OD1) replaces the C30 O1.75 PLA pin",
    "eye_bore_d": "F9 R1 bore: O1.25 CAD (C30 O2.05)",
    "eye_od": "F9 R1 eye: O3.2 (C30 O4.00)",
    "wing_slot": "F9 R1 slot: obround 1.25 x 1.60 (new in C31, F4)",
    "cheek_hole_d": "F9 R1 wire: cheek hole O1.05 for the O1.0 wire (C30 teardrop O1.78)",
    "lug_w": "F3 AMEND 2: lug 1.28 +-0.04 phase-locked to the 0.16 layers (C30 1.20)",
    "axial_gap": "F3 AMEND 2: (1.60 - 1.28)/2 = 0.16 per side (C30 0.20)",
    "KEY_TOP_FLAT": "C31b ruling D-C31b-KEY1W 1: one-way seam key = centred asymmetric octagon, top flat 12.0 (C30 / C31 the symmetric hexagon: top flat = KEY_FLAT 0.8); KEY_Y back to 0.0 (the +1.5 offset key is superseded)",
    "SLEEVE_PAD_HW": "C31b ruling D-C31b-G5UB (a): sleeve_mod floor pad +-2.0 full length, modifier only (C30 / C31 none)",
}


# FINAL-N N-4 (a): the EXPECTED step table, sealed in the manifest (M6) and enforced by M7.  One row per G-RUN invocation:
# step (the G-RUN name), log (gates/<log>), runner script, required JSON relpaths under gates/, role gate | data.
def _row(step, runner, jsons, role="gate", log=None):
    return dict(step=step, log=log or f"{step}.log", runner=runner, jsons=list(jsons), role=role)


EXPECTED = [
    _row("j3fin", "c31j3fin.py", ["j3fin/out/c31j3fin.json"]),
    _row("sc", "c31sc.py", ["sc/c31_sc.json"]),
    # C31b D-C31b-Z8RUN4 (class b): c31z8b.py = c31z8 + the run4 registrations carried by identity (data/c31b_z8_carry.json)
    _row("z8", "c31z8b.py", ["z8/out/c31z8.json"]),
    _row("z9", "c31z9gate.py", ["z9/z9.json"]),
    _row("stance", "c31stance.py", ["stance/out/c31stance.json"]),
    _row("pjtg", "c31pjtg.py", ["pjtg/out/c31pjtg.json"]),
    _row("p5g", "c31p5g.py", ["p5g/out/c31p5g.json"]),
    _row("j8", "c31p5j8.py", ["j8/out/c31p5j8.json"]),
    _row("drum", "c31drum.py", ["drum/out/c31drum.json"]),
    _row("m620", "c31m620.py", ["m620/c31m620.json"]),
    _row("hostfit", "c31hostfit.py", ["hostfit/out/c31hostfit.json"]),
    _row("z11", "c31z11.py", ["z11/out/c31z11.json"]),
    _row("belly", "c31belly.py", ["belly/c31belly.json"]),
    _row("gt2s", "c31gt2.py", ["gt2s/out/c31gt2_truck_leg_nose.json"]),
    _row("gt2b", "c31gt2.py", ["gt2b/out/c31gt2_truck_leg_nose.json"]),
    _row("ghid", "c31ghidb.py", [], role="data", log="ghid_mesh.log"),
    _row("ghid", "c31ghidb_render.py", [f"ghid/out/hidb/{n}.json" for n in ("ghidb_arm", "ghidb_base", "ghidb_ctl", "ghidb_design",
                                                                             "hidb")]),
    _row("rf1", "c31rf1pair.py", [], role="data", log="rf1_mesh.log"),
    _row("rf1", "c31rf1pair_render.py", ["rf1/out/rf1pair/rf1pair.json", "rf1/out/rf1pair/rf1pair_result.json"]),
    _row("r14", "c31r14.py", ["r14/r14.json"]),
    _row("g4b", "c31g4b.py", ["g4b/g4b.json"]),
    _row("kitseam", "c31kitseam.py", ["kitseam/kitseam.json", "kitseam/predecessor/kitseam_pred.json"]),
    _row("cg", "c31cg.py", ["cg/cg.json"], role="data"),
    _row("standg", "c31standg.py", ["standg/standg.json"]),
    _row("pack", "c31pack.py", ["pack/out/pack_manifest.json"]),
    _row("g1g14", "c31g1g14.py", ["g1g14/g1g14.json"]),
    # C31b D-C31b-SURR: P3 is main's bytes (0ba9eb54); the sealed C31 P3 verdicts are carried by identity (the hash check is the gate)
    _row("p3carry", "c31p3carry.py", ["p3carry/c31p3carry.json"]),
    _row("sweep_body", "c31sweep.py", ["sweep_body/out/c31sweep.json"]),
    _row("sweep_wing", "c31sweep.py", ["sweep_wing/out/c31sweep.json"]),
    # C31b part A (climb stop 10.0): stop gates, G-HID base, hide CAD
    _row("gstop_body", "c31gstop.py", ["gstop_body/out/c31gstop_body_leaf_hida_asm_c4_t3l_t1_print.json"]),
    _row("gstop_wing", "c31gstop.py", ["gstop_wing/out/c31gstop_wing_leaf_hida_asm_c4_t3l_t1_print.json"]),
    _row("ghidbase", "c31ghidbase.py", ["ghidbase/out/ghidbase_cad.json", "ghidbase/out/legacy7/ghidbase_cad_measure.json"]),
    _row("hcad", "c31hcad.py", ["hcad/out/c31hcad.json"]),
    # C31b part B: G-KEY-1WAY
    _row("key1way", "c31key1way.py", ["key1way/key1way.json"]),
    # C31b part C / D-C31b-SURR / D-C31b-CTL: identity, settings and control-class evidence
    _row("meshid_legacy", "c31meshid.py", ["meshid_legacy/meshid.json"]),
    _row("meshid_c31b", "c31meshid.py", ["meshid_c31b/meshid.json"]),
    _row("plateident", "c31plateident.py", ["plateident/plateident.json"]),
    _row("settingsdiff", "c31settingsdiff.py", ["settingsdiff/settingsdiff.json"]),
    _row("fnscope", "c31fnscope.py", ["fnscope/p5intgap.json"]),
    _row("repointonly", "c31repointonly.py", ["repointonly/repointonly.json"]),
    _row("pred", "c31pred.py", ["pred/c31pred.json"]),
    # C31b part D: BLEND-SAVED on the installed blend + its controls (D-C31b-B5S); a control writes its JSON outside gates/
    _row("blend", "c31blendcheck.py", ["blend/blendcheck.json"]),
] + [_row(f"blend_{c}", "c31blendcheck.py", []) for c in ("c1_main", "c2_tableframe", "c3_body2201", "c4_cam_zero",
                                                          "c5_cam_yaw180", "c6_cam_shift300",
                                                          # D-C31b-KEY1W C05: B8 controls (--ctl-expect B8)
                                                          "c7_inst7", "c8_unlabelled")] + [
    # C31b (D-C31b-DOCSMODE): the worktree is the publish tree (C31 is on main), so the docs gate runs in DOCS-PUB mode on it
    # (the PRE common checks + N-11; its PUB-c4 control keeps the pre-publish sentence and must FAIL); no DOCS-PRE step
    _row("docspub", "c31docs.py", ["docspub/c31docs_pub.json"]),
]
VERDICT_KEYS = ("ok", "result", "verdict", "pass_", "pass", "all_controls_failed", "grun_verdict")
BROKEN_KEYS = ("controls_broken", "broken_controls", "controls_not_failing")
# FINAL-N N-4 fallback: the wrapper's own verdict from the step log (GATE / CONTROL / SUMMARY lines), stamped as grun_verdict
LOG_FAIL_RES = [r"^GATE\b.*?:\s+FAIL\b", r"^[A-Z0-9][A-Z0-9-]*(?: SUMMARY)?:? (?:gates? )?FAIL\b", r"SUMMARY.*?\bgates? (?:all )?FAIL\b",
                r"\bgate fails (?!none\b|0\b|\[\])", r"\(FAIL [1-9]", r"-> FAIL\s*$"]
LOG_BAD_RES = [r"NEGATIVE CONTROL BAD", r"DID NOT FAIL", r"CONTROL BROKEN", r"CHECK BROKEN", r"CONTROL[ -]INVALID", r"\(BAD\) [1-9]",
               r"= BAD [1-9]", r"\bbroken (?:controls )?(?!none\b|0\b|\[\]|controls\b)\S", r"controls not failing (?!none\b|\[\])", r"\bbad [1-9]"]


def log_verdict(text, rc):
    hits = []
    for ln in text.splitlines():
        if ln.startswith("G-RUN "):
            continue
        for r in LOG_FAIL_RES + LOG_BAD_RES:
            if re.search(r, ln):
                hits.append(ln[:160])
                break
    return ("PASS" if rc == 0 and not hits else "FAIL"), hits


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(body):
    return json.dumps(body, sort_keys=True, separators=(",", ":"), default=float).encode()


# ------------------------------------------------------------------ absolute-constant table, evaluated from the code
BUILD_NAMES = ("C31_K", "C30_S", "Z6_HW,Z6_D", "FG1_SIDE", "FG1_TOP", "FG1_RES", "FG1_OVERCUT", "CARGO_R_MM")
GEO_NAMES = ("KEY_W", "KEY_H", "KEY_FLAT", "KEY_VFLAT", "KEY_LEN", "KEY_LEAD", "KEY_ROOT", "REC_GAP", "REC_DEPTH", "REC_RELIEF",
             "VENT_D", "SLEEVE_OFF", "SLEEVE_WEB", "SLEEVE_LEN", "ENF_HW", "G7_CLEAR", "KEEL_RAISE", "KEY_FIT", "EYE_CLEAR", "KEY_Y",
             "SLEEVE_PAD_HW", "KEY_TOP_FLAT")
# C31b: constants new since C30 1adec4f; absent there = 0.0 (the centred key, no floor pad), so a change shows as a CHANGED row
GEO_NEW_ZERO = ("KEY_Y", "SLEEVE_PAD_HW")
# C31b KEY1W: KEY_TOP_FLAT absent before C31b = the symmetric top, i.e. KEY_FLAT
GEO_NEW_AS = {"KEY_TOP_FLAT": "KEY_FLAT"}


def _build_consts(src, k):
    """Exec ONLY the named top-level assignment lines of build.py source (Blender-free) with C30_Z6 on and C31_K = k."""
    ns = dict(os=os, float=float)
    env = dict(os.environ)
    os.environ["C30_Z6"] = "1"
    os.environ["C31_K"] = repr(k)
    try:
        for line in src.splitlines():
            m = re.match(r"^([A-Z0-9_,]+)=", line)
            if m and m.group(1) in BUILD_NAMES:
                exec(line, ns)
    finally:
        os.environ.clear()
        os.environ.update(env)
    S = ns["C30_S"]
    return {"groove_w": 2 * ns["Z6_HW"] * S, "groove_d": ns["Z6_D"] * S, "FG1_SIDE": ns["FG1_SIDE"], "FG1_TOP": ns["FG1_TOP"],
            "FG1_RES": ns["FG1_RES"], "FG1_OVERCUT": ns["FG1_OVERCUT"], "CARGO_R_MM": ns["CARGO_R_MM"]}


def _geo_consts(src, k):
    ns = {"__name__": "c30geo_eval"}
    env = dict(os.environ)
    os.environ["C31_K"] = repr(k)
    for n in ("C31_KEY_Z", "C31_KEY_Y", "C31_SLEEVE_PAD", "C31_SLEEVE_PAD_X1", "C31_KEY_TOP_FLAT"):
        os.environ.pop(n, None)
    sys.path.insert(0, str(HERE))
    try:
        exec(compile(src, "c30geo_eval", "exec"), ns)
    finally:
        os.environ.clear()
        os.environ.update(env)
    return {n: float(ns[n]) if n in ns else (float(ns[GEO_NEW_AS[n]]) if n in GEO_NEW_AS else 0.0) if n in GEO_NEW_ZERO or n in GEO_NEW_AS
            else float(ns[n]) for n in GEO_NAMES}


def _c31_gear_consts():
    """C31 pin / bore / eye / slot / lug as ruled (c31geo when present)."""
    try:
        sys.path.insert(0, str(HERE))
        import c31geo as G31  # noqa: E402
        return dict(pin_d=G31.PIN_D, eye_bore_d=G31.BORE_D, eye_od=G31.EYE_OD, wing_slot=list(G31.SLOT_WH),
                    cheek_hole_d=G31.CHEEK_HOLE_D, lug_w=G31.LUG_W, axial_gap=(G31.CHEEK_GAP - G31.LUG_W) / 2)
    except ImportError:
        return dict(pin_d=1.00, eye_bore_d=1.25, eye_od=3.20, wing_slot=[1.25, 1.60], cheek_hole_d=1.05, lug_w=1.28,
                    axial_gap=0.16)


C30_GEAR = dict(pin_d=1.75, eye_bore_d=2.05, eye_od=4.00, wing_slot=None, cheek_hole_d=1.78, lug_w=1.20, axial_gap=0.20)


def git_show(rel):
    return subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_COMMIT}:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def abs_table(k):
    rows = []
    b31 = _build_consts((HERE / "build.py").read_text(), k)
    b30 = _build_consts(git_show("Boeing747/scripts/build.py"), 1.0)
    g31 = _geo_consts((HERE / "c30geo.py").read_text(), k)
    g30 = _geo_consts(git_show("Boeing747/scripts/c30geo.py"), 1.0)
    for src, a, b in (("build.py", b30, b31), ("c30geo.py", g30, g31)):
        for n in a:
            rows.append(dict(name=n, source=src, c30=round(a[n], 9), c31=round(b[n], 9)))
    g = _c31_gear_consts()
    for n in C30_GEAR:
        rows.append(dict(name=n, source="c31geo.py", c30=C30_GEAR[n], c31=g[n]))
    for r in rows:
        r["status"] = ("exempt: " + EXEMPT[r["name"]]) if r["name"] in EXEMPT else ("equal" if r["c30"] == r["c31"] else "CHANGED")
    return rows


# ------------------------------------------------------------------ recipe / profile hashes
def recipe_hashes():
    sys.path.insert(0, str(HERE))
    import c30slice_lib as L  # noqa: E402
    out = {}
    for kind, name in (("machine", "Bambu Lab P2S 0.4 nozzle"), ("process", L.PROCESS_NAME), ("filament", "Bambu PLA Basic @BBL P2S")):
        out[f"{kind}:{name}"] = sha_bytes(canon(L.preset(kind, name)))
    for f in ("slice_c31.py", "c31slice_lib.py", "slice_c30.py", "c30slice_lib.py"):
        p = HERE / f
        if p.exists():
            out[f] = sha_file(p)
    return out


def code_hashes():
    """FINAL-J J-4: every script of the model (gate scripts, slicers, builders), not only the c31 ones."""
    return {p.name: sha_file(p) for p in sorted(HERE.glob("*.py"))}


# ------------------------------------------------------------------ FINAL-J J-4: constants READ from the code at seal time
_ENV_KEEP = ("C31_K", "C31_BASE_GEO")


def _exec_named(path, names, ns):
    """Exec the top-level single-line assignments of `names` in the source file (no import side effects); returns {name: value}."""
    for line in Path(path).read_text().splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s*=(?!=)", line)
        if m and any(t.strip() in names for t in m.group(1).split(",")):
            exec(line, ns)
    missing = [n for n in names if n not in ns]
    if missing:
        raise KeyError(f"{Path(path).name}: constants not found {missing}")
    return {n: ns[n] for n in names}


def _jsonable(v):
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, float):
        return round(v, 9)
    return v


def code_constants(k=1.25):
    """The ruled C31 numbers as the code holds them NOW (C31_* overrides other than K cleared, so the shipped defaults are read)."""
    env = dict(os.environ)
    for n in list(os.environ):
        if n.startswith(("C29_", "C30_", "C31_")) and n not in _ENV_KEEP:
            del os.environ[n]
    os.environ["C31_K"] = repr(k)
    try:
        sys.path.insert(0, str(HERE))
        import importlib
        import c30geo as G30  # noqa: E402
        import c31geo as G31  # noqa: E402
        G30 = importlib.reload(G30)
        G31 = importlib.reload(G31)
        g31 = {n: getattr(G31, n) for n in (
            "K", "U_P", "V_FAM", "PIN_D", "PIN_LEN", "PIN_MASS", "BORE_D", "EYE_OD", "SLOT_WH", "KAPPA_W", "CHEEK_HOLE_D", "LUG_W",
            "CHEEK_GAP", "CLIMB", "SWEEP_LO", "VIRTUAL", "OLEO_MAIN", "OLEO_NOSE", "NOSE_TRACK", "NOSE_CHAMFER0", "CUP_FILL_W_SHIP",
            "GUSSET_SHIP", "COMMITTED_STOPS", "DRUM_COLOUR", "DRUM_SHELL_R", "TABLE_Z", "DW", "DW_HANG", "C_MAX")}
        g30 = {n: getattr(G30, n) for n in ("C31_STANCE", "KEY_Z", "KEEL_RAISE", "TANDEM", "AXLE_H", "KEY_FIT", "G7_CLEAR",
                                            "EYE_CLEAR", "KEY_Y", "SLEEVE_PAD_HW", "KEY_TOP_FLAT")}
        kit = _exec_named(HERE / "c30kit.py", ("C31_SOCKETS", "C31_FIN_STRETCH", "C31_FIN_RAMP", "C31_FIN_RAMP_ZS"),
                          dict(os=os, float=float, abs=abs, G=G30))
        bld = _exec_named(HERE / "build.py", ("_C31_KB", "C31_BELLY", "C31_K", "C31_FAIR", "TAIL_DX", "TAIL_TIP_DZ", "C31_FIN_DX"),
                          dict(os=os, float=float, abs=abs))
        z8 = _exec_named(HERE / "c31z8.py", ("Z8_CROWN_REG",), {})       # FINAL-J3/J4: the pinned ref2 crown registration
        stp = _exec_named(HERE / "c31gstop.py", ("T3L_H",), {})
    finally:
        os.environ.clear()
        os.environ.update(env)
    del bld["_C31_KB"]
    out = {"c31geo": g31, "c30geo": g30, "c30kit": kit, "build": bld, "c31gstop": stp, "c31z8": z8}
    out["derived"] = dict(level_stop_deg=stp["T3L_H"][1], theta_H_window=list(stp["T3L_H"]))
    return _jsonable(out)


def route_fields(cc):
    g, g30, kit, b = cc["c31geo"], cc["c30geo"], cc["c30kit"], cc["build"]
    return dict(pin_d=g["PIN_D"], pin_len=g["PIN_LEN"], pin_len_fallback=max(float(x) for x in g["PIN_MASS"]), u=g["U_P"],
                v_W=g["V_FAM"]["wing"], v_B=g["V_FAM"]["body"], slot=g["SLOT_WH"], kappa_W=g["KAPPA_W"], stance_dz=g30["C31_STANCE"],
                belly_delta=b["C31_BELLY"], fin_tip_dz=kit["C31_FIN_STRETCH"], fin_ramp=kit["C31_FIN_RAMP"], fin_dx=b["C31_FIN_DX"], key_z=g30["KEY_Z"],
                oleo_nose=g["OLEO_NOSE"])


def inventory(k, cc=None):
    cc = cc or code_constants(k)
    g = cc["c31geo"]
    lv = cc["derived"]["level_stop_deg"]
    pm = {float(a): b for a, b in g["PIN_MASS"].items()}
    lfull = max(pm)
    return dict(
        pin_forms={f"hidden_{g['PIN_LEN']}": dict(d=g["PIN_D"], len=g["PIN_LEN"], tol_len=0.10, centred=0.10, mass_g=pm[g["PIN_LEN"]],
                                                  default=True),
                   f"full_{lfull}": dict(d=g["PIN_D"], len=lfull, mass_g=pm[lfull], default=False,
                                         note="Z6 physical-T3-only fallback, NOT an automatic T7 response (FINAL-J J-6)")},
        wire_qc=dict(d=(0.99, 1.01), straight_max=0.05, ends="deburred"),
        stops={f: dict(climb=g["CLIMB"][f], level=lv, tol=0.5) for f in ("wing", "body")},
        lever_ranges={"wing": [[0, g["CLIMB"]["wing"]], [15, g["CLIMB"]["wing"] + 15]], "body": [[0, g["CLIMB"]["body"] + 15]]},
        lever_step_deg_max=0.5,
        sweep_ranges={f: [lv, g["CLIMB"][f] + 0.5] for f in ("wing", "body")} | {"virtual_beyond_climb_deg": g["VIRTUAL"]},
        pivot=dict(u=g["U_P"], v_W=g["V_FAM"]["wing"], v_B=g["V_FAM"]["body"]),
        handling=dict(lift_pitch_deg=5, roll_deg=3, stand_deg=15, set_down_deg=5))


ROUTE_DEFAULTS = dict(route="A")
# F8-LIFT (c31-ruling.txt l.3166): the conductor ASSUMES OD1 = yes -> route A with the O1.0 steel wire; the owner may veto before printing.
ROUTE_PIN = {"A": 1.00}
OD1 = "assumed yes by the conductor (F8-LIFT; O1.0 wire, hidden 4.24 default); the owner may veto before printing"
INPUT_SUFFIX = (".stl", ".3mf", ".json", ".png", ".gcode")


def enum_inputs(spec):
    """spec: [[path, role]]; a file is itself, a folder is every INPUT_SUFFIX file below it (recursive). -> {path: role}"""
    out = {}
    for p, role in spec:
        p = Path(p)
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file() and q.suffix.lower() in INPUT_SUFFIX)
        for q in files:
            out.setdefault(str(q), role)
    return out


def make_body(k=1.25, inputs=(), route="A", pin_d=None, spec=None):
    cc = code_constants(k)
    spec = [list(s) for s in (spec or [[d, "ship"] for d in inputs])]
    body = dict(ROUTE_DEFAULTS, route=route, K=k, scale=f"1:{round(200 / k)}", base_commit=BASE_COMMIT, od1=OD1,
                caps={kk: vv for kk, vv in ROUTES[route].items() if kk != "K"}, code_constants=cc, **route_fields(cc),
                abs_table=abs_table(k), recipe_hashes=recipe_hashes(), code_hashes=code_hashes(), inventory=inventory(k, cc))
    roles = enum_inputs(spec)
    body["input_spec"] = spec
    body["expected"] = _norm(EXPECTED)                          # FINAL-N N-4 (a) / M6
    import time as _t
    body["sealed_at"] = round(_t.time(), 3)                     # FINAL-N N-4 (b) / M7: every result JSON is newer than the seal
    body["input_roles"] = roles
    body["inputs"] = {p: sha_file(p) for p in roles}
    return body


def write(run, body):
    run = Path(run)
    run.mkdir(parents=True, exist_ok=True)
    doc = dict(body=body, sha256=sha_bytes(canon(body)))
    (run / "c31case.json").write_text(json.dumps(doc, indent=1, default=float))
    return doc["sha256"]


def manifest_sha(run):
    return json.loads((Path(run) / "c31case.json").read_text())["sha256"]


def embed(run, d):
    """Gate helper: d["manifest_sha256"] = this run's manifest SHA (raises if the manifest is missing)."""
    d["manifest_sha256"] = manifest_sha(run)
    return d


_RUN9_SHAS = None


STALE_DATA = REPO / "Boeing747" / "data" / "c30_run9_stale_sha256.json"   # C31b: sealed run9 SHAs + main 8caf095 superseded deliverables
# C31b C06 (D-C31b-KEY1W 6): the fallback inventory is pinned. A missing, truncated or edited file fails the seal (M4 inventory);
# the run9 block must hold exactly the 259 path/SHA pairs of the sealed C31 case 553076c3.
STALE_SHA256 = "4adf6c924a254e60d16bd9cda797f33aeaf1678109464c461cd57b1acbe95136"
STALE_PAIRS = 259
MAIN_REF = "8caf095"


def stale_inventory(path=None):
    """C31b C06: (ok, line, shas) for the pinned stale inventory at `path` (default STALE_DATA).  ok needs the file present, its
    SHA == STALE_SHA256 and its run9 block == STALE_PAIRS pairs; a live RUN9 folder still adds its files to the set."""
    path = Path(path or STALE_DATA)
    s, why = set(), []
    if not path.exists():
        why.append(f"absent ({path.name})")
    else:
        b = path.read_bytes()
        h = sha_bytes(b)
        try:
            sd = json.loads(b)
        except Exception:
            sd = {}
            why.append("unreadable JSON")
        n = len(sd.get("run9", {}))
        if h != STALE_SHA256:
            why.append(f"sha {h[:12]} != pinned {STALE_SHA256[:12]}")
        if n != STALE_PAIRS:
            why.append(f"run9 pairs {n} != {STALE_PAIRS}")
        # main 8caf095's selection, applied to the sealed relpaths: run9 stl/*.stl + top-level *.3mf (the deliverables).  The
        # other sealed run9 files (slice work presets f1-f4.json / machine.json = the unchanged recipe, gate JSONs, PNGs) were
        # never in the stale set; the run9 *.manifest.json "sha256" field values are not recoverable (folder deleted; the run9
        # pack itself is in the set) (deviation D-C31b-RUN9SET).
        s |= {v for k, v in sd.get("run9", {}).items() if re.fullmatch(r"stl/[^/]+\.stl|[^/]+\.3mf", k)}
        s |= set(sd.get("superseded_main_8caf095", {}).values())
        # C31b C06: the C30 candidate commit's packed deliverables (pack, editable kit 3MF, blend; D-C31b-C06-C30PACK).  Its K 1.0
        # stl/*.stl are not stale: the C31 stage-A base build (run01base, a K 1.0 ship input of the kit) reproduces 31 of them
        # byte for byte by design, and the K 1.25 ship STLs are held by G-SC / M3 and the kit gates.
        s |= {v for k, v in sd.get("c30_1adec4f", {}).items() if not k.endswith(".stl")}
    for p in [*RUN9.glob("stl/*.stl"), *RUN9.glob("*.3mf")]:
        s.add(sha_file(p))
    for p in RUN9.glob("**/*.manifest.json"):
        try:
            s.add(json.loads(p.read_text()).get("sha256", ""))
        except Exception:
            pass
    s.discard("")
    line = (f"stale inventory {path.name}: {'pinned ' + STALE_SHA256[:12] + ', ' + str(STALE_PAIRS) + ' run9 pairs' if not why else 'BAD ' + '; '.join(why)}"
            f", stale set {len(s)} SHAs")
    return not why, line, s


STALE_OVERRIDE = None   # C31b C06 controls: check() reads the inventory from this path when set


def run9_shas():
    """C30 run9 deliverable SHAs (stale as ship inputs).  C31b (D-C31b-CTL-H): the run9 folder was deleted after C31 was published, so
    the set is read from the pinned data/c30_run9_stale_sha256.json (the run9 SHAs sealed in the C31 case 553076c3, main's stl/*.stl +
    *.3mf selection: 81 of 259), the main 8caf095 deliverables C31b supersedes (pack, blend) and the C30 candidate commit 1adec4f's
    packed deliverables (pack, kit 3MF, blend; not its K 1.0 STLs, which the C31 base build reproduces); a live RUN9 folder still adds its files.  C06: the seal checks the inventory itself (M4 inventory clause)."""
    global _RUN9_SHAS
    if STALE_OVERRIDE is not None:
        return stale_inventory(STALE_OVERRIDE)[2]
    if _RUN9_SHAS is None:
        _RUN9_SHAS = stale_inventory()[2]
    return _RUN9_SHAS


def _norm(x):
    return json.loads(json.dumps(x, default=float))


LAST_M7 = []
GM_OPT = {}            # C31b: G-MAN control inputs (gate --earlier JSON=PROJECT, --c5 KIT,OLD,P5DIR,CONFORMAL)


def m7(doc, run, listing=None, logs=None):
    """FINAL-N N-4 (b)/(d) M7 on RUN/gates: listing {relpath: Path} of the result JSONs (default: every *.json under gates/ except
    gman_ctl/ and gman.json); logs {log name: Path} overrides.  -> (fails, lines)"""
    body, stored = doc["body"], doc["sha256"]
    G = Path(run) / "gates"
    if listing is None:
        listing = {str(p.relative_to(G)): p for p in gate_jsons_of(run)}
    logs = logs or {}
    exp = body.get("expected")
    fails, lines = [], []
    if not exp:
        return ["M7 no sealed EXPECTED table (N-4 (a))"], ["M7 no EXPECTED table"]
    t_seal = body.get("sealed_at") or (Path(run) / "c31case.json").stat().st_mtime
    want = {}
    for row in exp:
        for j in row["jsons"]:
            want[j] = row
    bad = []
    for row in exp:
        lp = logs.get(row["log"], G / row["log"])
        if not Path(lp).exists():
            bad.append((row["log"], "log missing"))
        else:
            tail = [l_ for l_ in Path(lp).read_text(errors="replace").splitlines() if l_.strip()]
            last = tail[-1] if tail else ""
            if not re.match(rf"^G-RUN {re.escape(row['step'])}: rc 0;.*changed during run \[\];", last):
                bad.append((row["log"], f"log does not end 'G-RUN {row['step']}: rc 0 ... changed during run []': {last[:90]!r}"))
        for j in row["jsons"]:
            top, base = j.split("/")[0], j.rsplit("/", 1)[-1]
            n_same = sum(1 for r in listing if r.split("/")[0] == top and r.rsplit("/", 1)[-1] == base)
            if j not in listing:
                bad.append((j, "required JSON missing"))
                continue
            if n_same != 1:
                bad.append((j, f"present {n_same} times"))
            pth = Path(listing[j])
            try:
                d = json.loads(pth.read_text())
            except Exception:
                bad.append((j, "unreadable"))
                continue
            if not isinstance(d, dict):
                bad.append((j, "not a dict"))
                continue
            if d.get("manifest_sha256") != stored:
                bad.append((j, "not stamped with this manifest"))
            if d.get("gate_rc") != 0:
                bad.append((j, f"gate_rc {d.get('gate_rc')}"))
            if pth.stat().st_mtime <= t_seal:
                bad.append((j, "older than the seal"))
            for kk in VERDICT_KEYS:
                if kk not in d or (kk == "grun_verdict" and row["role"] == "data"):
                    continue
                v = d[kk]
                okv = (v is True or v == "PASS") if not isinstance(v, dict) else all(x is True or x == "PASS" for x in v.values())
                if not okv:
                    bad.append((j, f"{kk} = {str(v)[:40]}"))
            for kk in BROKEN_KEYS:
                if kk in d and d[kk]:
                    bad.append((j, f"{kk} = {str(d[kk])[:40]}"))
            if row["role"] == "gate" and "grun_verdict" not in d:
                bad.append((j, "no wrapper verdict (grun_verdict)"))
    global LAST_M7
    stray = sorted(r for r, p in listing.items() if r not in want and _stamped(p))
    for r in stray:
        bad.append((r, "stamped JSON outside EXPECTED"))
    lines.append(f"M7 EXPECTED rows {len(exp)} ({sum(r['role'] == 'gate' for r in exp)} gate / {sum(r['role'] == 'data' for r in exp)} "
                 f"data), required JSONs {len(want)}, listed {len(listing)}: problems {len(bad)} {bad[:4]}")
    LAST_M7 = bad
    if bad:
        fails.append(f"M7 {bad[:4]}")
    return fails, lines


def _stamped(p):
    try:
        d = json.loads(Path(p).read_text())
    except Exception:
        return False
    return isinstance(d, dict) and "manifest_sha256" in d


def check(doc, run=None, gate_jsons=(), listing=None, logs=None, do_m7=True):
    body, stored = doc["body"], doc["sha256"]
    fails, lines = [], []
    real = sha_bytes(canon(body))
    lines.append(f"M1 self-hash stored {stored[:12]} computed {real[:12]}")
    if real != stored:
        fails.append("M1 body edited without a new SHA")
    rt = ROUTES.get(body.get("route"))
    want = {kk: vv for kk, vv in rt.items() if kk != "K"} if rt else None
    caps_ok = rt is not None and _norm(body["caps"]) == _norm(want)
    lines.append(f"M2 route {body.get('route')} K {body.get('K')} (ruled {rt['K'] if rt else None}) caps kit {body['caps'].get('kit')} "
                 f"(ruled {want.get('kit') if want else None}) -> {'OK' if caps_ok else 'MISMATCH'}")
    if not caps_ok:
        fails.append("M2 caps differ from the ruled route row")
    if rt is None or abs(body["K"] - rt["K"]) > 1e-9:
        fails.append("M2 K is not the ruled K of the route")
    rp = ROUTE_PIN.get(body.get("route"))
    pin_ok = rp is None or (abs(float(body.get("pin_d", -1)) - rp) < 1e-9
                            and abs(float(body.get("code_constants", {}).get("c31geo", {}).get("PIN_D", -1)) - rp) < 1e-9)
    lines.append(f"M2 route {body.get('route')} pin O{body.get('pin_d')} (ruled O{rp}; OD1 {body.get('od1', 'not recorded')!r}) -> "
                 f"{'OK' if pin_ok and body.get('od1') == OD1 else 'MISMATCH'}")
    if not pin_ok:
        fails.append(f"M2 route {body.get('route')} pin O{body.get('pin_d')} is not the ruled O{rp}")
    if rp is not None and body.get("od1") != OD1:
        fails.append("M2 route A without the recorded OD1 assumption")
    ch = [r for r in body["abs_table"] if r["status"] == "CHANGED" or (r["c30"] != r["c31"] and r["name"] not in EXEMPT)]
    ex = [r["name"] for r in body["abs_table"] if r["name"] in EXEMPT]
    lines.append(f"M3 absolute table {len(body['abs_table'])} rows: equal {sum(r['c30'] == r['c31'] for r in body['abs_table'])}, "
                 f"exempt by name {ex}, unlisted changes {[(r['name'], r['c30'], r['c31']) for r in ch]}")
    if ch:
        fails.append(f"M3 unlisted changed absolute {[r['name'] for r in ch]}")
    # M4: every recorded input re-hashes; the declared input folders are fully covered (no input-hash field removed); no run9 bytes
    ins = body.get("inputs", {})
    bad, stale = [], []
    for p, s in ins.items():
        if not Path(p).exists() or sha_file(p) != s:
            bad.append(p)
        if s in run9_shas() and body.get("input_roles", {}).get(p, "ship") == "ship":   # run9 bytes may only be CONTROL inputs
            stale.append(Path(p).name)
    spec = body.get("input_spec")
    uncovered = []
    if spec is None:
        fails.append("M4 no input_spec (pre-J-4 manifest)")
    else:
        roles_now = enum_inputs(spec)
        uncovered = sorted(set(roles_now) - set(ins))
    nship = sum(1 for r in body.get("input_roles", {}).values() if r == "ship")
    lines.append(f"M4 inputs {len(ins)} ({nship} ship): re-hash mismatches {len(bad)}, uncovered (hash field missing) "
                 f"{len(uncovered)}, run9 (stale) hashes {len(stale)}")
    if bad:
        fails.append(f"M4 input re-hash mismatch {bad[:3]}")
    if uncovered:
        fails.append(f"M4 input without its hash field {uncovered[:3]}")
    if stale:
        fails.append(f"M4 stale run9 input {stale[:3]}")
    inv_ok, inv_line, _ = stale_inventory(STALE_OVERRIDE)
    lines.append("M4 " + inv_line)
    if not inv_ok:
        fails.append("M4 " + inv_line)
    # M6: manifest constants == the code constants NOW (read, never typed); derived route fields and inventory likewise
    k = body["K"]
    cc = code_constants(k)
    diffs = []
    if _norm(body.get("code_constants")) != _norm(cc):
        a, b = _norm(body.get("code_constants") or {}), _norm(cc)
        for mod in sorted(set(a) | set(b)):
            for n in sorted(set(a.get(mod, {})) | set(b.get(mod, {}))):
                if a.get(mod, {}).get(n) != b.get(mod, {}).get(n):
                    diffs.append(f"{mod}.{n} manifest {a.get(mod, {}).get(n)} code {b.get(mod, {}).get(n)}")
    rf = _norm(route_fields(cc))
    for n, v in rf.items():
        if _norm(body.get(n)) != v:
            diffs.append(f"{n} manifest {body.get(n)} code {v}")
    inv = _norm(inventory(k, cc))
    if _norm(body.get("inventory")) != inv:
        a = _norm(body.get("inventory") or {})
        for n in sorted(set(a) | set(inv)):
            if a.get(n) != inv.get(n):
                diffs.append(f"inventory.{n} manifest {a.get(n)} code {inv.get(n)}")
    if _norm(body.get("expected")) != _norm(EXPECTED):
        diffs.append("expected (N-4 step table) manifest " + ("missing" if body.get("expected") is None else "differs") + " vs the code")
    if _norm(body.get("code_hashes")) != _norm(code_hashes()):
        a, b = body.get("code_hashes", {}), code_hashes()
        diffs.append(f"code_hashes differ {sorted(n for n in set(a) | set(b) if a.get(n) != b.get(n))[:4]}")
    lines.append(f"M6 code constants {sum(len(v) for v in cc.values())} + route fields {len(rf)} + inventory + {len(code_hashes())} "
                 f"code hashes vs the code now: differences {diffs[:4]}")
    if diffs:
        fails.append(f"M6 manifest value differs from the code {diffs[:3]}")
    # M5: every gate JSON carries THIS sha AND its own input re-hash block, every entry of which is a sealed input of the same role
    gj_bad = []
    for gp in gate_jsons:
        try:
            g = json.loads(Path(gp).read_text())
        except Exception:
            gj_bad.append((Path(gp).name, "unreadable"))
            continue
        if not isinstance(g, dict):
            gj_bad.append((Path(gp).name, "not a gate dict"))
            continue
        if g.get("manifest_sha256") != stored:
            gj_bad.append((Path(gp).name, f"manifest {str(g.get('manifest_sha256'))[:12]}"))
            continue
        rh = g.get("inputs_rehash")
        if not isinstance(rh, dict) or not rh.get("ship"):
            gj_bad.append((Path(gp).name, "no input re-hash block"))
            continue
        for role in ("ship", "control"):
            for p, s in (rh.get(role) or {}).items():
                src = rh.get("staged", {}).get(p, p)
                if ins.get(src) != s or body.get("input_roles", {}).get(src) != role:
                    gj_bad.append((Path(gp).name, f"{role} input not sealed as {role}: {Path(p).name}"))
                    break
        for n, s in (rh.get("code") or {}).items():
            if body.get("code_hashes", {}).get(n) != s:
                gj_bad.append((Path(gp).name, f"code {n} not the sealed bytes"))
                break
    lines.append(f"M5 gate JSONs checked {len(gate_jsons)}: bad {gj_bad[:4]}")
    if gj_bad:
        fails.append(f"M5 gate JSON without this manifest / input re-hash {gj_bad[:3]}")
    if run is not None and do_m7:
        f7, l7 = m7(doc, run, listing, logs)
        lines += l7
        fails += f7
    return (not fails), lines, fails


def gate_jsons_of(run):
    g = Path(run) / "gates"
    if not g.exists():
        return []
    return sorted(p for p in g.rglob("*.json") if "gman_ctl" not in p.parts and p.name != "gman.json")


def gate(run):
    run = Path(run)
    doc = json.loads((run / "c31case.json").read_text())
    gjs = gate_jsons_of(run)
    ok, lines, fails = check(doc, run, gjs)
    print(f"G-MAN manifest {doc['sha256']}")
    for l_ in lines:
        print("  " + l_)
    print(f"G-MAN {'PASS' if ok else 'FAIL'} {fails}")
    res = dict(gate="G-MAN", ok=ok, fails=fails, lines=lines, manifest_sha256=doc["sha256"], controls={})
    cdir = run / "gates" / "gman_ctl"
    cdir.mkdir(parents=True, exist_ok=True)
    all_ctl = True
    # control 1: K edited without a new SHA
    c1 = copy.deepcopy(doc)
    c1["body"]["K"] = round(200 / 144, 6)
    # control 2: a stale run9 hash (run9 archive recorded as the input, re-signed so M1 passes)
    c2 = copy.deepcopy(doc)
    r9s = sorted(RUN9.glob("*.3mf"))
    if r9s:
        r9 = r9s[0]
    else:   # C31b (D-C31b-CTL-H c): live predecessor - main 8caf095's shipped pack (superseded by C31b) recorded as the input
        r9 = cdir / "main_8caf095_Boeing747.gcode.3mf"
        r9.write_bytes(subprocess.run(["git", "-C", str(REPO), "show", f"{MAIN_REF}:Boeing747/Boeing747.gcode.3mf"],
                                      capture_output=True, check=True).stdout)
    c2["body"]["inputs"] = {str(r9): sha_file(r9)}
    c2["sha256"] = sha_bytes(canon(c2["body"]))
    # control 3: route-B caps on route A (re-signed)
    c3 = copy.deepcopy(doc)
    c3["body"]["caps"] = {kk: vv for kk, vv in ROUTES["B1"].items() if kk != "K"}
    c3["sha256"] = sha_bytes(canon(c3["body"]))
    # control 4: unlisted changed absolute, grooves x1.25 -> 0.531 (re-signed; evaluated from a patched build.py source)
    c4 = copy.deepcopy(doc)
    src = (HERE / "build.py").read_text().replace("Z6_HW,Z6_D=.2125/C30_S,.35/C30_S", "Z6_HW,Z6_D=.2125*C31_K/C30_S,.35/C30_S")
    assert src != (HERE / "build.py").read_text()
    b = _build_consts(src, doc["body"]["K"])
    for r in c4["body"]["abs_table"]:
        if r["name"] == "groove_w":
            r["c31"] = round(b["groove_w"], 9)
            r["status"] = "equal" if r["c31"] == r["c30"] else "CHANGED"
    c4["sha256"] = sha_bytes(canon(c4["body"]))
    for name, c in (("K edited without a new SHA (1.25 -> 1.388889)", c1), (f"stale run9 hash ({r9.name})", c2),
                    ("route-B1 caps on route A (45:00 / 1060 / 1050)", c3),
                    (f"unlisted changed absolute: grooves x1.25 (groove_w {b['groove_w']:.4f})", c4)):
        okc, lc, fc = check(c, run, gjs)
        print(f"G-MAN control [{name}]: {'PASS' if okc else 'FAIL'} {fc}")
        if okc:
            all_ctl = False
            print("  CONTROL DID NOT FAIL")
        else:
            print("NEGATIVE CONTROL OK")
        res["controls"][name] = dict(ok=okc, fails=fc)
    # C31b C06 controls (D-C31b-KEY1W 6), each must FAIL M4: the inventory absent; truncated to 258 run9 pairs; an actual older C30
    # pack (the C30 candidate commit 1adec4f's Boeing747.gcode.3mf, read with git show) recorded as a ship input (re-signed)
    global STALE_OVERRIDE
    c6t = cdir / "c06_truncated_258.json"
    sd6 = json.loads(STALE_DATA.read_text())
    sd6["run9"] = dict(list(sd6["run9"].items())[:STALE_PAIRS - 1])
    c6t.write_text(json.dumps(sd6, indent=1) + "\n")
    c6p = cdir / "c30_1adec4f_Boeing747.gcode.3mf"
    c6p.write_bytes(subprocess.run(["git", "-C", str(REPO), "show", "1adec4f:Boeing747/Boeing747.gcode.3mf"],
                                   capture_output=True, check=True).stdout)
    c6 = copy.deepcopy(doc)
    c6["body"]["inputs"] = dict(c6["body"]["inputs"], **{str(c6p): sha_file(c6p)})
    c6["body"]["input_roles"] = dict(c6["body"].get("input_roles", {}), **{str(c6p): "ship"})
    c6["sha256"] = sha_bytes(canon(c6["body"]))
    for name, c, ov in (("C06-c1 stale inventory absent", doc, cdir / "c06_absent.json"),
                        (f"C06-c2 stale inventory truncated to {STALE_PAIRS - 1} run9 pairs", doc, c6t),
                        (f"C06-c3 older C30 pack 1adec4f ({sha_file(c6p)[:12]}) as a ship input (re-signed)", c6, None)):
        STALE_OVERRIDE = ov
        try:
            okc, lc, fc = check(c, run, gjs)
        finally:
            STALE_OVERRIDE = None
        print(f"G-MAN control [{name}]: {'PASS' if okc else 'FAIL'} {fc}")
        print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
        all_ctl &= not okc
        res["controls"][name] = dict(ok=okc, fails=fc)
    c6t.unlink()
    c6p.unlink()
    # M5 control: a gate JSON carrying a foreign manifest SHA must FAIL
    fake = cdir / "foreign_gate.json"
    fake.write_text(json.dumps(dict(gate="X", manifest_sha256="0" * 64)))
    okc, lc, fc = check(doc, run, [*gjs, fake])
    fake.unlink()
    print(f"G-MAN control [gate JSON with a foreign manifest SHA]: {'PASS' if okc else 'FAIL'} {fc}")
    print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
    all_ctl &= not okc
    res["controls"]["foreign gate JSON"] = dict(ok=okc, fails=fc)
    # FINAL-J J-4 (e): an earlier valid case reintroduced - run42p5g2/c31p5g.json with its own correct hashes, (e1) as written and
    # (e2) stamped with THIS manifest SHA and an input block of its own (correct) hashes
    # C31b (D-C31b-CTL-H c): the C31 run42p5g2 / run42p5 scratch is deleted; --earlier JSON=PROJECT names an earlier valid case
    # of this cycle (default: the C31 files under C31_SCRATCH)
    old, old_prj = (Path(x) for x in GM_OPT.get("earlier", f"{CP.c31('build/run42p5g2/c31p5g.json')}="
                                                           f"{CP.c31('build/run42p5/design/C31_P5_gear.gcode.3mf')}").split("="))
    e1 = cdir / f"e1_{old.parent.name}_c31p5g.json"
    e1.write_text(old.read_text())
    e2d = json.loads(old.read_text())
    e2d["manifest_sha256"] = doc["sha256"]
    e2d["inputs_rehash"] = {"ship": {str(old_prj): sha_file(old_prj)}, "control": {}, "code": {}}
    e2 = cdir / f"e2_{old.parent.name}_stamped.json"
    e2.write_text(json.dumps(e2d))
    # (f) an input-hash field removed: (f1) one sealed input dropped from the manifest (re-signed); (f2) a gate JSON whose input
    # re-hash block was removed
    f1 = copy.deepcopy(doc)
    drop = next(p for p, r in f1["body"]["input_roles"].items() if r == "ship" and p.endswith(".3mf"))
    del f1["body"]["inputs"][drop]
    f1["sha256"] = sha_bytes(canon(f1["body"]))
    f2 = None
    if gjs:
        f2d = json.loads(gjs[0].read_text())
        f2d.pop("inputs_rehash", None)
        f2 = cdir / f"f2_{gjs[0].name}"
        f2.write_text(json.dumps(f2d))
    # (g) a manifest constant edited against the code value: the level stop -3.0 -> -2.5 (re-signed)
    g1 = copy.deepcopy(doc)
    g1["body"]["inventory"]["stops"]["wing"]["level"] = -2.5
    g1["sha256"] = sha_bytes(canon(g1["body"]))
    # (h) F8-LIFT 2: a route-A manifest with O1.75 pins (route field + sealed code constant, re-signed) must FAIL
    h1 = copy.deepcopy(doc)
    h1["body"]["pin_d"] = 1.75
    h1["body"]["code_constants"]["c31geo"]["PIN_D"] = 1.75
    h1["sha256"] = sha_bytes(canon(h1["body"]))
    for name, c, extra in (("(h) route A manifest with O1.75 pins (pin_d + c31geo.PIN_D, re-signed)", h1, []),
                           (f"(e1) earlier valid case {old.parent.name}/{old.name} reintroduced as written", doc, [e1]),
                           (f"(e2) {old.parent.name} JSON stamped with this SHA + its own correct input hash ({old_prj.name} "
                            f"{sha_file(old_prj)[:12]})", doc, [e2]),
                           (f"(f1) input-hash field removed from the manifest ({Path(drop).name}, re-signed)", f1, []),
                           ("(f2) input re-hash block removed from a gate JSON", doc, [f2] if f2 else []),
                           ("(g) level stop -3.0 edited to -2.5 against the code value (re-signed)", g1, [])):
        okc, lc, fc = check(c, run, [*gjs, *extra])
        print(f"G-MAN control [{name}]: {'PASS' if okc else 'FAIL'} {fc}")
        print("NEGATIVE CONTROL OK" if not okc else "  CONTROL DID NOT FAIL")
        all_ctl &= not okc
        res["controls"][name] = dict(ok=okc, fails=fc)
    for p in (e1, e2, f2):
        if p:
            p.unlink()
    # FINAL-N N-4 M7 controls GM-c1..c7 (each must FAIL M7)
    G = run / "gates"
    base = {str(p.relative_to(G)): p for p in gjs}
    ok_m7, l_m7, f_m7 = check(doc, run, gjs)
    gm = []
    gm.append(("GM-c1 0 result JSONs", {}, None))
    st = "stance/out/c31stance.json"
    gm.append(("GM-c2 stance JSON deleted", {k: v for k, v in base.items() if k != st}, None))
    def _mut(rel, tag, fn):
        d = json.loads(Path(base[rel]).read_text()) if rel in base else {}
        fn(d)
        q = cdir / f"{tag}_{Path(rel).name}"
        q.write_text(json.dumps(d))
        return dict(base, **{rel: q}), q
    tmp = []
    l3, q3 = _mut("j8/out/c31p5j8.json", "gmc3", lambda d: d.update(gate_rc=9)); tmp.append(q3)
    gm.append(("GM-c3 gate_rc 9 (j8)", l3, None))
    l4, q4 = _mut(st, "gmc4", lambda d: d.update(gate_rc=0, ok=False)); tmp.append(q4)
    gm.append(("GM-c4 gate_rc 0 with ok False (stance)", l4, None))
    l6, q6 = _mut("gt2s/out/c31gt2_truck_leg_nose.json", "gmc6", lambda d: d.update(controls_broken=["x"])); tmp.append(q6)
    gm.append(("GM-c6 controls_broken ['x'] (gt2s)", l6, None))
    q7 = cdir / "gmc7_extra_stamped.json"
    q7.write_text(Path(base[st]).read_text() if st in base else json.dumps(dict(manifest_sha256=doc["sha256"])))
    tmp.append(q7)
    gm.append(("GM-c7 an extra stamped JSON (stance/out/extra_stamped.json)", dict(base, **{"stance/out/extra_stamped.json": q7}), None))
    # GM-c5: c31hostfit run through the wrapper on the run4a host as the kit under test: must exit 1 AND fail M7
    B_ = CP.c31("build")
    # C31b: --c5 KIT,OLD,P5DIR,CONFORMAL (default the C31 run4a / run65p5 / run58kit scratch; C31b: the F rebuild run07k_4a etc.)
    c5k, c5o, c5p, c5c = GM_OPT.get("c5", f"{B_ / 'run4a'},{B_ / 'run4a'},{B_ / 'run65p5/design'},{B_ / 'run58kit'}").split(",")
    c5 = cdir / "gm_c5"
    if c5.exists():
        import shutil
        shutil.rmtree(c5)
    c5.mkdir(parents=True)
    rc5 = run_gate(run, c5, "hostfit", [sys.executable, "-W", "ignore", str(HERE / "c31hostfit.py"), str(c5 / "hostfit" / "out"),
                                        "--kit", c5k, "--old", c5o, "--p5", c5p, "--conformal", c5c])
    j5 = c5 / "hostfit" / "out" / "c31hostfit.json"
    gm.append((f"GM-c5 hostfit on the run4a host (wrapper rc {rc5}; must be 1)",
               dict(base, **{"hostfit/out/c31hostfit.json": j5}) if j5.exists() else {k: v for k, v in base.items()
                                                                                       if k != "hostfit/out/c31hostfit.json"},
               {"hostfit.log": c5 / "hostfit.log"}))
    res["m7"] = dict(ok=ok_m7, lines=[x for x in l_m7 if x.startswith("M7")])
    for name, lst, lg in gm:
        okc, lc, fc = check(doc, run, [Path(v) for v in lst.values()], listing=lst, logs=lg)
        m7f = [f for f in fc if f.startswith("M7")]
        okc_m7 = not m7f
        if name.startswith("GM-c5"):
            okc_m7 = okc_m7 or rc5 != 1          # GM-c5 must ALSO exit 1
        print(f"G-MAN control [{name}]: {'PASS' if okc_m7 else 'FAIL'} {m7f[:1]}")
        print("NEGATIVE CONTROL OK" if not okc_m7 else "  CONTROL DID NOT FAIL")
        all_ctl &= not okc_m7
        res["controls"][name] = dict(ok=okc_m7, fails=m7f)
    for q in tmp:
        q.unlink()
    res["all_controls_failed"] = all_ctl
    (run / "gates").mkdir(exist_ok=True)
    (run / "gates" / "gman.json").write_text(json.dumps(res, indent=1, default=float))
    return ok and all_ctl


def _sealed_index(body):
    return body["inputs"], body.get("input_roles", {}), {s: p for p, s in body["inputs"].items()}


def run_gate(case, gates, name, cmd, declared=(), skip=()):
    """FINAL-J J-4 gate wrapper: refuse unsealed inputs, run the gate with C31_CASE_SHA, re-hash its inputs after the run and embed
    {manifest_sha256, inputs_rehash{ship, control, staged, code}} in every JSON the gate wrote under GATES/NAME."""
    import time
    case, gates = Path(case), Path(gates)
    doc = json.loads((case / "c31case.json").read_text())
    body = doc["body"]
    if sha_bytes(canon(body)) != doc["sha256"]:
        print("G-RUN REFUSED: manifest self-hash broken")
        return 3
    ins, roles, by_sha = _sealed_index(body)
    od = gates / name
    od.mkdir(parents=True, exist_ok=True)
    cand = []
    skip = {str(Path(p)) for p in skip}
    for t in cmd[1:]:
        for v in ([t] + ([t.split("=", 1)[1]] if t.startswith("--") and "=" in t else [])):
            if v.startswith("/") and Path(v).exists() and str(Path(v)) not in skip:
                cand.append(Path(v))
    cand += [Path(p) for p in declared]
    if os.environ.get("C31_BASE_GEO"):
        cand.append(Path(os.environ["C31_BASE_GEO"]))
    rec = {"ship": {}, "control": {}, "staged": {}, "code": {}}
    refused = []
    scripts = [Path(t) for t in cmd if t.endswith(".py")]
    for sp in scripts:
        sp = sp if sp.is_absolute() else HERE / sp
        s = sha_file(sp)
        if body["code_hashes"].get(sp.name) != s:
            refused.append(f"script {sp.name} not the sealed bytes")
        rec["code"][sp.name] = s
    files = []
    for c in cand:
        if str(c).startswith(str(od)) and c.is_dir():
            continue
        if c.is_dir():
            files += [q for q in sorted(c.rglob("*")) if q.is_file() and q.suffix.lower() in INPUT_SUFFIX]
        else:
            files.append(c)
    for f in files:
        if f.suffix == ".py":
            continue
        s = sha_file(f)
        p = str(f)
        if p in ins:
            if ins[p] != s:
                refused.append(f"{f.name} differs from its sealed hash")
            rec[roles.get(p, "ship")][p] = s
        elif str(f).startswith(str(gates)) and s in by_sha:          # staged copy of a sealed input (same bytes)
            src = by_sha[s]
            rec["staged"][p] = src
            rec[roles.get(src, "ship")][p] = s
        else:
            refused.append(f"unsealed input {p}")
    if refused:
        print(f"G-RUN {name} REFUSED: {refused[:5]}")
        (od / "grun_refused.txt").write_text("\n".join(refused))
        return 3
    env = dict(os.environ, C31_CASE_SHA=doc["sha256"])
    t0 = time.time()
    with open(gates / f"{name}.log", "w") as lg:
        rc = subprocess.run(cmd, env=env, stdout=lg, stderr=subprocess.STDOUT, cwd=str(HERE)).returncode
    after = []
    for role in ("ship", "control"):
        for p, s in rec[role].items():
            if sha_file(p) != s:
                after.append(p)
    gv, ghits = log_verdict((gates / f"{name}.log").read_text(errors="replace"), rc)     # FINAL-N N-4 fallback verdict
    stamped = []
    for j in sorted(od.rglob("*.json")):
        if j.stat().st_mtime < t0 - 1:
            continue
        try:
            d = json.loads(j.read_text())
        except Exception:
            continue
        if not isinstance(d, dict):
            d = {"gate_payload": d}
        d["manifest_sha256"] = doc["sha256"]
        d["inputs_rehash"] = dict(rec, changed_during_run=after)
        d["gate_cmd"] = [str(x) for x in cmd]
        d["gate_rc"] = rc
        d["grun_verdict"] = gv
        d["grun_log_fails"] = ghits[:20]
        j.write_text(json.dumps(d, indent=1, default=float))
        stamped.append(j.name)
    with open(gates / f"{name}.log", "a") as lg:
        lg.write(f"\nG-RUN {name}: rc {rc}; inputs ship {len(rec['ship'])} control {len(rec['control'])} staged {len(rec['staged'])} "
                 f"code {len(rec['code'])}; changed during run {after}; stamped {stamped}; log verdict {gv} {ghits[:3]}\n")
    print(f"G-RUN {name}: rc {rc}; inputs ship {len(rec['ship'])} / control {len(rec['control'])} / staged {len(rec['staged'])}; "
          f"changed {len(after)}; stamped {len(stamped)} JSON; log verdict {gv}")
    if after:
        return 4
    return rc if rc else (0 if gv == "PASS" else 5)


if __name__ == "__main__":
    cmd, run = sys.argv[1], Path(sys.argv[2])
    if cmd == "make":
        a = sys.argv[3:]
        k = float(a[a.index("--k") + 1]) if "--k" in a else 1.25
        spec = [[a[i + 1], {"--inputs": "ship", "--control": "control"}[x]] for i, x in enumerate(a)
                if x in ("--inputs", "--control")]     # command-line order: the first entry naming a file decides its role
        s = write(run, make_body(k, spec=spec))
        print(f"c31case: wrote {run / 'c31case.json'} sha256 {s}")
    elif cmd == "gate":
        a = sys.argv[3:]
        GM_OPT.update({x[2:]: a[i + 1] for i, x in enumerate(a) if x in ("--earlier", "--c5")})
        sys.exit(0 if gate(run) else 1)
    elif cmd == "sha":
        print(manifest_sha(run))
    elif cmd == "run":
        a = sys.argv[3:]
        k = a.index("--")
        head, gcmd = a[:k], a[k + 1:]
        gates, name = Path(head[0]), head[1]
        decl = [head[i + 1] for i, x in enumerate(head) if x == "--in"]
        skp = [head[i + 1] for i, x in enumerate(head) if x == "--skip"]
        sys.exit(run_gate(run, gates, name, gcmd, decl, skp))
