#!/usr/bin/env python3
"""N7 A3 likeness gate, binding amendment A2 section 4 (replaces A1(a)); the R6 exposed-piston row is retained.

Datum: review-N7/a3-datum.json (critic): P1 airborne-c 14-pt DLT, P2 r04 11-pt DLT, hub centroids with
sigma_random / sigma_camera.  Model: the as-built stand gear (u5 tyre meshes -> axle centres, cross-checked
against units.json), posed on the stand by D5 (world = D5 @ body).  Each photo camera is registered to the
airframe, so it is re-expressed in the stand world as P_world = P_body @ inv(D5) and the world hubs are projected
with it (round trip against the body projection is logged).  Hubs are projected at the datum's visible wheel
face y.  Axis = SVD principal axis of the hubs, oriented fwd->aft, atan2(-dv, |du|) (datum convention).
Gated: P1 BLG and P2 RBLG / LBLG / RWLG / LWLG, |model - photo| <= max(2.0, 2 sigma_total),
sigma_total = hypot(sigma_random, sigma_camera).  Report only: P1 WLG, P3 (no DLT datum).
Controls (must FAIL = at least one gated bogie out): (a) N6 pose (n6/k16/fb4 T-posed bogies, D15);
(b) BLG 7.0; (c) BLG 13.0; (d) BLG 14.0; (e) WLG / BLG trims swapped; (f) WLG 15.0.  The 9.0 control is withdrawn.
Centroid refinement: --refine FILE {"hub": [du, dv], ...}, each |shift| <= 1.0 px, logged; default none.
usage: n7_a3gate.py [--units DIR] [--stand FILE] [--datum FILE] [--n6parts DIR] [--refine FILE] [--out DIR]
exit 0 only when the gate passes and every control fails."""
import argparse, importlib.util, itertools, json, math, sys, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
R1 = HERE.parents[1]                                       # .../n7/r1
ROOT = R1.parents[1]                                       # .../A380-C3-12735012
REVIEW = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N7")
spec = importlib.util.spec_from_file_location("n7_a3_base", str(HERE / "n7_a3.py"))
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

FLOOR, REFINE_MAX = 2.0, 1.0
GATED = ["P1.BLG", "P2.RBLG", "P2.LBLG", "P2.RWLG", "P2.LWLG"]
REPORT_ONLY = ["P1.WLG"]
UNIT = {"P1.BLG": "BL", "P1.WLG": "WL", "P2.RBLG": "BR", "P2.LBLG": "BL", "P2.RWLG": "WR", "P2.LWLG": "WL"}
RULED = dict(B=10.0, W=19.0)
TRIM_TOL, AX_TOL = 0.30, 0.05
LOG = []


def say(s):
    print(s, flush=True); LOG.append(s)


def proj(P, X):
    X = np.atleast_2d(np.asarray(X, float))
    h = np.c_[X, np.ones(len(X))] @ np.asarray(P, float).T
    if np.any(h[:, 2] <= 0):
        raise ValueError("point behind camera")
    return h[:, :2] / h[:, 2:]


def xf(M, X):
    X = np.atleast_2d(np.asarray(X, float))
    return (np.c_[X, np.ones(len(X))] @ np.asarray(M, float).T)[:, :3]


def axis(uv, aft):
    c = np.asarray(uv, float); c = c - c.mean(0)
    d = np.linalg.svd(c)[2][0]
    if d @ aft < 0:
        d = -d
    return math.degrees(math.atan2(-d[1], abs(d[0]))), math.degrees(math.atan2(-d[1], d[0])), d


def aft_dir(P, M, pivot):
    """Image direction of body +X (fwd -> aft) at the bogie pivot, through camera P applied to world = M @ body."""
    pw = xf(M, [pivot, np.add(pivot, [1., 0, 0])])
    uv = proj(P, pw)
    return uv[1] - uv[0]


def trim(ax):
    a = np.asarray(ax, float)
    return math.degrees(math.atan2(a[-1, 2] - a[0, 2], a[-1, 0] - a[0, 0]))


def retrim(ax, P, d):
    """Rotate axle centres about pivot P in the body x-z plane by d deg (+ raises the aft axle = more trim)."""
    a = np.asarray(ax, float).copy(); c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    dx, dz = a[:, 0] - P[0], a[:, 2] - P[2]
    a[:, 0] = P[0] + c * dx - s * dz; a[:, 2] = P[2] + s * dx + c * dz
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=str(R1 / "units/u5"))
    ap.add_argument("--stand", default=str(R1 / "stand/d5.json"))
    ap.add_argument("--datum", default=str(REVIEW / "a3-datum.json"))
    ap.add_argument("--n6parts", default=str(ROOT / "n6/k16/fb4/parts"))
    ap.add_argument("--refine", default=None)
    ap.add_argument("--out", default=str(R1 / "a3"))
    ap.add_argument("--progress", default=str(R1 / "progress.log"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    D = json.loads(Path(a.datum).read_text())
    st = json.loads(Path(a.stand).read_text())
    M5, M15 = np.array(st["D5"], float), np.array(st["D15"], float)
    units = Path(a.units); uj = json.loads((units / "units.json").read_text())
    fails, report = [], {}

    # ---- 1. datum integrity (no re-fit): DLT round trip, gated set, photo axes, sigma / tol ----
    if sorted(D["gate_rule"]["gated_bogies"]) != sorted(GATED) or D["gate_rule"]["report_only_bogies"] != REPORT_ONLY:
        fails.append("datum gated set differs from A2 s4")
    cams, integ = {}, {}
    for ph in ("P1", "P2"):
        pd = D["photos"][ph]; P = np.array(pd["dlt"]["matrix_3x4"], float); cams[ph] = P
        X = np.array([l["model_xyz_mm"] for l in pd["landmarks"]], float)
        U = np.array([l["image_uv_px"] for l in pd["landmarks"]], float)
        PU = np.array([l["projected_uv_px"] for l in pd["landmarks"]], float)
        uv = proj(P, X)
        rms = float(np.sqrt(np.mean(np.sum((uv - U) ** 2, 1))))
        dproj = float(np.abs(uv - PU).max())
        ok = abs(rms - pd["dlt"]["fit_rms_px"]) <= .01 and dproj <= .02
        integ[ph] = dict(n=len(X), rms_px=rms, datum_rms_px=pd["dlt"]["fit_rms_px"], max_dev_from_datum_projection_px=dproj,
                         uses_gear_pivots=pd["dlt"]["uses_gear_pivots"], ok=bool(ok))
        say("A3 datum %s: %d-pt DLT re-projected, RMS %.4f px (datum %.4f), max |proj - datum proj| %.4f px, gear pivots used: %s (fixed, not re-fitted) -> %s"
            % (ph, len(X), rms, pd["dlt"]["fit_rms_px"], dproj, pd["dlt"]["uses_gear_pivots"], "ok" if ok else "MISMATCH"))
        if not ok:
            fails.append("%s DLT does not reproduce datum" % ph)
    report["datum_integrity"] = integ

    # ---- 2. refinement (<= 1.0 px per centroid, logged) ----
    ref = json.loads(Path(a.refine).read_text()) if a.refine else {}
    reflog = []
    for ph in ("P1", "P2"):
        for bg, bd in D["photos"][ph]["bogies"].items():
            for h, hd in bd["hubs"].items():
                du, dv = ref.get(h, [0.0, 0.0]); s = math.hypot(du, dv)
                reflog.append(dict(photo=ph, bogie=bg, hub=h, datum_uv=hd["uv_px"], used_uv=[hd["uv_px"][0] + du, hd["uv_px"][1] + dv],
                                   shift_px=s, applied=bool(s > 0), within_limit=bool(s <= REFINE_MAX)))
                if s > REFINE_MAX:
                    fails.append("refinement %s %.3f px > %.1f" % (h, s, REFINE_MAX))
    say("A3 centroid refinement: %s" % ("none applied; all %d datum centroids used as published (shift 0.000 px each, limit %.1f)"
                                         % (len(reflog), REFINE_MAX) if not ref else
                                         "; ".join("%s %+.3f/%+.3f px" % (r["hub"], r["used_uv"][0] - r["datum_uv"][0], r["used_uv"][1] - r["datum_uv"][1])
                                                   for r in reflog if r["applied"])))
    report["refinement_log"] = reflog
    used = {(r["photo"], r["bogie"]): {} for r in reflog}
    for r in reflog:
        used[(r["photo"], r["bogie"])][r["hub"]] = r["used_uv"]

    photo = {}
    for ph in ("P1", "P2"):
        for bg, bd in D["photos"][ph]["bogies"].items():
            key = "%s.%s" % (ph, bg); P = cams[ph]
            hubs = np.array(list(used[(ph, bg)].values()), float)
            aft = aft_dir(P, np.eye(4), bd["model_pivot_u1_mm"])
            ang, sgn, d = axis(hubs, aft)
            dat = np.array([hd["uv_px"] for hd in bd["hubs"].values()], float)
            ang0 = axis(dat, aft)[0]
            st_ = math.hypot(bd["sigma_random_deg"], bd["sigma_camera_deg"])
            tol = max(FLOOR, 2 * st_)
            if abs(ang0 - bd["photo_axis_deg"]) > .01 or abs(tol - bd["tolerance_deg"]) > .002:
                fails.append("%s datum axis/tol not reproduced" % key)
            # +-1.0 px refinement envelope (report only): every hub shifted +-1 px perpendicular to the axis
            nrm = np.array([-d[1], d[0]])
            env = [axis(dat + np.outer(sg, nrm), aft)[0] for sg in itertools.product((-REFINE_MAX, REFINE_MAX), repeat=len(dat))]
            photo[key] = dict(axis_deg=ang, axis_signed_deg=sgn, datum_axis_deg=bd["photo_axis_deg"], sigma_random_deg=bd["sigma_random_deg"],
                              sigma_camera_deg=bd["sigma_camera_deg"], sigma_total_deg=st_, tol_deg=tol, hubs_uv=hubs.tolist(),
                              hub_names=list(bd["hubs"].keys()), y_face_mm=bd["y_face_mm"], pivot=bd["model_pivot_u1_mm"],
                              envelope_1px_deg=[min(env), max(env)], gated=key in GATED,
                              reconstructed_3d_trim_deg=bd.get("reconstructed_3d_trim_deg"))
            say("A3 photo %s: axis %.3f deg (datum %.3f), sigma_r %.3f sigma_c %.3f -> sigma_total %.3f, tol %.3f%s"
                % (key, ang, bd["photo_axis_deg"], bd["sigma_random_deg"], bd["sigma_camera_deg"], st_, tol, "" if key in GATED else " (report only)"))

    # ---- 3. as-built model axles (u5 tyre meshes) vs units.json, trims vs ruling ----
    AX, model = {}, {}
    for u in ("BR", "BL", "WR", "WL"):
        j = uj["%s-stand" % u]; side = 1 if u[1] == "R" else -1
        v = B.load(units / "parts" / ("%s-stand-charcoal.npz" % u))[0]
        wc = B.wheel_centres(v, side)
        aj = np.array(j["axles"], float)
        if len(wc) != len(aj):
            fails.append("%s-stand: %d mesh wheels vs %d axles" % (u, len(wc), len(aj))); AX[u] = aj; continue
        am = np.c_[wc[:, 0], aj[:, 1], wc[:, 2]]
        dev = float(np.max(np.hypot(am[:, 0] - aj[:, 0], am[:, 2] - aj[:, 2])))
        tm, tj = trim(am), float(j["trim"])
        ok = dev <= AX_TOL and abs(tm - RULED[u[0]]) <= TRIM_TOL
        if not ok:
            fails.append("%s-stand mesh axles dev %.3f / trim %.2f vs ruled %.1f" % (u, dev, tm, RULED[u[0]]))
        AX[u] = am
        model[u] = dict(axles_mesh=am.tolist(), axles_units_json=aj.tolist(), max_dev_mm=dev, trim_mesh_deg=tm, trim_units_json=tj,
                        P=j["P"], outboard_face_y_mesh=float(wc[0, 1]), ok=bool(ok))
        say("A3 model %s-stand: %d axles from tyre mesh, max |mesh - units.json| %.4f mm, body trim %.3f deg (units.json %.1f, ruled %.1f +-%.1f), outboard face y %.3f -> %s"
            % (u, len(am), dev, tm, tj, RULED[u[0]], TRIM_TOL, wc[0, 1], "ok" if ok else "OUT"))
    report["model_axles"] = model
    PV = {u: np.array(uj["%s-stand" % u]["P"], float) for u in AX}

    def evaluate(axles, M):
        rows, ok = {}, True
        for key, pdat in photo.items():
            ph = key.split(".")[0]; P = cams[ph]; u = UNIT[key]
            ax = np.asarray(axles[u], float)
            hubs = np.c_[ax[:, 0], np.full(len(ax), pdat["y_face_mm"]), ax[:, 2]]
            Pw = P @ np.linalg.inv(M)
            uvw = proj(Pw, xf(M, hubs)); uvb = proj(P, hubs)
            rt = float(np.abs(uvw - uvb).max())
            aft = aft_dir(Pw, M, pdat["pivot"])
            ang = axis(uvw, aft)[0]
            ph_hubs = np.array(pdat["hubs_uv"]); o = np.argsort(ph_hubs @ aft)
            mo = uvw[np.argsort(uvw @ aft)]
            hub_px = np.linalg.norm(mo - ph_hubs[o], axis=1)
            au = aft / np.linalg.norm(aft); off = (mo - ph_hubs[o]).mean(0)
            pxmm = float(np.linalg.norm(mo[-1] - mo[0]) / np.linalg.norm(ax[-1] - ax[0]))
            r = ang - pdat["axis_deg"]; passed = abs(r) <= pdat["tol_deg"]
            rows[key] = dict(unit=u, body_trim_deg=trim(ax), model_deg=ang, photo_deg=pdat["axis_deg"], residual_deg=r, tol_deg=pdat["tol_deg"],
                             margin_deg=pdat["tol_deg"] - abs(r), gated=pdat["gated"], passed=bool(passed), world_roundtrip_px=rt,
                             model_uv=uvw.tolist(), hub_residual_px=hub_px.tolist(), offset_aft_px=float(off @ au),
                             offset_perp_px=float(off @ np.array([-au[1], au[0]])), offset_aft_mm=float(off @ au) / pxmm)
            if pdat["gated"]:
                ok &= passed
        return bool(ok), rows

    # ---- 4. the gate: N7 u5 on the D5 stand ----
    okG, rows = evaluate(AX, M5)
    rt = max(r["world_roundtrip_px"] for r in rows.values())
    if rt > 1e-6:
        fails.append("world/body projection round trip %.2e px" % rt)
    crit = D["verification_summary"]["target_BLG10_WLG19"]["gated_bogies"]
    for key, r in rows.items():
        c = crit.get(key.replace(".", "_"))
        r["critic_model_deg"] = c["model_axis_deg"] if c else None
        e = photo[key]["envelope_1px_deg"]
        r["robust_to_1px_refinement"] = bool(all((abs(r["model_deg"] - x) <= r["tol_deg"]) == r["passed"] for x in e))
        say("A3 N7 %s (%s, body trim %.2f): model %.3f deg vs photo %.3f -> residual %+.3f, tol %.3f (sigma_t %.3f), margin %.3f, hub px %s, critic model %s -> %s"
            % (key, r["unit"], r["body_trim_deg"], r["model_deg"], r["photo_deg"], r["residual_deg"], r["tol_deg"], photo[key]["sigma_total_deg"],
               r["margin_deg"], "/".join("%.1f" % x for x in r["hub_residual_px"]),
               "%.3f" % c["model_axis_deg"] if c else "-",
               ("ok" if r["passed"] else "OUT") if r["gated"] else "REPORT ONLY (%s)" % ("ok" if r["passed"] else "out")))
    say("A3 world round trip: P_world = P_body @ inv(D5) on world = D5 @ body hubs, max |world - body| %.2e px (A3 is display-pose invariant by construction; pose is A1's gate)" % rt)
    say("A3 P3 (ap2, A6-EER): REPORT ONLY, no DLT datum in a3-datum.json; lead's corroborating 10.5 +-2.0 deg vs model BLG body trim %.2f deg (|d| %.2f)"
        % (model["BL"]["trim_mesh_deg"], abs(model["BL"]["trim_mesh_deg"] - 10.5)))
    for key, r in rows.items():
        e = photo[key]["envelope_1px_deg"]
        say("A3 +-1.0 px refinement envelope %s: photo axis %.3f..%.3f -> verdict %s" % (
            key, e[0], e[1], "unchanged" if r["robust_to_1px_refinement"] else "COULD FLIP"))

    # ---- 5. R6 exposed piston (row retained; P1 camera) ----
    pist = {}
    for name in ("WL", "BL"):
        j = uj["%s-stand" % name]; kind = name[0]
        tyres = B.load(units / "parts" / ("%s-stand-charcoal.npz" % name))[0]
        white = B.load(units / "parts" / ("%s-stand-white.npz" % name)); alloy = B.load(units / "parts" / ("%s-stand-alloy.npz" % name))
        wc = B.wheel_centres(tyres, -1)
        gl = B.exposed_from_mesh(white, alloy, np.array(j["P"], float), j["u"], kind)
        pist[name] = dict(passed=False, len_mm_dlt=float("nan"), note="gland/lug not found") if gl is None else \
            B.piston_check(cams["P1"], cams["P1"], np.array(j["P"], float), j["u"], gl[0], gl[1], kind, -1, wc)
    okP = pist["WL"]["passed"] and pist["BL"]["passed"]
    say("A3 R6 exposed piston (P1 camera): WLG %.3f mm vs 2.87 +-0.30 %s; BLG %.3f mm vs 2.80-4.50 +-0.30 %s"
        % (pist["WL"]["len_mm_dlt"], "ok" if pist["WL"]["passed"] else "OUT", pist["BL"]["len_mm_dlt"], "ok" if pist["BL"]["passed"] else "OUT"))

    gate_ok = okG and okP and not fails
    say("GATE A3 MATCHED VIEW (A2 s4) %s: %s; piston WLG %.3f / BLG %.3f mm%s" % (
        "PASS" if gate_ok else "FAIL",
        ", ".join("%s %+.2f/%.2f" % (k, rows[k]["residual_deg"], rows[k]["tol_deg"]) for k in GATED),
        pist["WL"]["len_mm_dlt"], pist["BL"]["len_mm_dlt"], ("; shortfall: %s" % fails) if fails else ""))

    # ---- 6. controls (must FAIL) ----
    ctl, bad = {}, []
    n6 = {}
    for u in ("BR", "BL", "WR", "WL"):
        v = B.load(Path(a.n6parts) / ("%s-bogie-T-posed.npz" % u))[0]
        wc = B.wheel_centres(v, 1 if u[1] == "R" else -1)
        n6[u] = np.c_[wc[:, 0], np.full(len(wc), PV[u][1]), wc[:, 2]]
        say("A3 N6 control %s-bogie-T-posed: %d axles x %s z %s, body trim %.2f deg (u5 pivot x %.3f)" % (
            u, len(wc), "/".join("%.3f" % x for x in wc[:, 0]), "/".join("%.3f" % z for z in wc[:, 2]), trim(n6[u]), PV[u][0]))
    cases = [("(a) N6 pose (k16 fb4 T-posed bogies, D15)", n6, M15)]
    for tag, tW, tB in (("(b) BLG 7.0 (-3)", 19.0, 7.0), ("(c) BLG 13.0 (+3)", 19.0, 13.0), ("(d) BLG 14.0 (old ruling)", 19.0, 14.0),
                        ("(e) WLG/BLG trims swapped (WLG 10.0, BLG 19.0)", 10.0, 19.0), ("(f) WLG 15.0 (-4)", 15.0, 10.0)):
        axc = {u: retrim(AX[u], PV[u], (tW if u[0] == "W" else tB) - trim(AX[u])) for u in AX}
        cases.append((tag, axc, M5))
    for tag, axc, M in cases:
        okc, rc = evaluate(axc, M)
        outs = [k for k in GATED if not rc[k]["passed"]]
        tr = "WLG %.2f / BLG %.2f" % (trim(axc["WL"]), trim(axc["BL"]))
        msg = "body trims %s; %s; out: %s" % (tr, ", ".join("%s %+.2f/%.2f" % (k, rc[k]["residual_deg"], rc[k]["tol_deg"]) for k in GATED),
                                              ", ".join(outs) if outs else "none")
        # report only: could an adverse <= 1.0 px refinement of every hub make this control pass?
        best = {}
        for k in GATED:
            e0, e1 = photo[k]["envelope_1px_deg"]; m = rc[k]["model_deg"]
            best[k] = 0.0 if e0 <= m <= e1 else min(abs(m - e0), abs(m - e1))
        could = all(best[k] <= rc[k]["tol_deg"] for k in GATED)
        ctl[tag] = dict(body_trims=tr, rows=rc, out=outs, passes=okc, min_abs_residual_1px_deg=best, could_pass_with_1px_refinement=bool(could))
        if okc:
            bad.append(tag); say("CONTROL A3 %s PASSED (control failed): %s" % (tag, msg))
        else:
            say("NEGATIVE CONTROL OK A3 %s FAILS: %s" % (tag, msg))
    if n6:
        ctl["(a) N6 pose (k16 fb4 T-posed bogies, D15)"]["n6_axles"] = {u: x.tolist() for u, x in n6.items()}
    for tag, c in ctl.items():
        say("A3 control robustness (report only) %s: adverse +-1.0 px refinement min |residual| %s -> %s" % (
            tag, ", ".join("%s %.2f" % (k, v) for k, v in c["min_abs_residual_1px_deg"].items()),
            "could PASS" if c["could_pass_with_1px_refinement"] else "still fails"))

    report.update(ruling="N7-lead-amendment-A2.md s4 (replaces A1(a)); R6 piston row retained", datum=str(a.datum), units=str(units),
                  stand=str(a.stand), photo=photo, gate=dict(rows=rows, angles_pass=okG, piston=pist, piston_pass=okP, pass_=gate_ok,
                                                              fails=fails), controls=ctl, controls_passing=bad, log=LOG,
                  rule="|model - photo| <= max(2.0, 2 sigma_total), sigma_total = hypot(sigma_random, sigma_camera)")
    (out / "a3-a2.json").write_text(json.dumps(report, indent=1, default=float))
    write_md(out / "report-a3-a2.md", report, rows, photo, ctl, pist, gate_ok, bad, fails, integ, model)
    with open(a.progress, "a") as fh:
        hm = time.strftime("%H:%M")
        fh.write("a3 %s A3-A2 gate %s: %s\n" % (hm, "PASS" if gate_ok else "FAIL", "; ".join(
            "%s %+.2f/%.2f%s" % (k, r["residual_deg"], r["tol_deg"], "" if r["gated"] else " report-only") for k, r in rows.items())))
        for tag in ctl:
            fh.write("a3 %s %s A3 %s: out %s\n" % (hm, "CONTROL PASSED (BAD)" if ctl[tag]["passes"] else "NEGATIVE CONTROL OK", tag,
                                                   ", ".join(ctl[tag]["out"]) or "none"))
    if not gate_ok or bad:
        say("A3 FAIL reasons: %s; controls passing: %s" % (fails or ([] if gate_ok else ["gate"]), bad))
        sys.exit(1)


def write_md(path, rep, rows, photo, ctl, pist, gate_ok, bad, fails, integ, model):
    L = ["# N7 A3 likeness gate per amendment A2 s4 (u5 stand gear at D5)", "",
         "Generated by `src/scripts/n7_a3gate.py`; JSON `a3/a3-a2.json`. Datum `review-N7/a3-datum.json` (critic), no re-fit; "
         "units `%s`; stand `%s`." % (rep["units"], rep["stand"]), "",
         "**Verdict: GATE A3 %s; controls passing: %s.**" % ("PASS" if gate_ok else "FAIL", ", ".join(bad) if bad else "none (all 6 fail as required)"), "",
         "Rule: per gated bogie |model projected axis − photo axis| ≤ max(2.0°, 2σ_total), σ_total = √(σ_random² + σ_camera²) from the datum. "
         "Gated: P1 BLG, P2 RBLG / LBLG / RWLG / LWLG. Report only: P1 WLG, P3.", "",
         "## Datum integrity", "", "| Photo | DLT pts | RMS re-projected (datum) px | max dev from datum projection px | gear pivots | ok |", "|---|---|---|---|---|---|"]
    for ph, d in integ.items():
        L.append("| %s | %d | %.4f (%.4f) | %.4f | %s | %s |" % (ph, d["n"], d["rms_px"], d["datum_rms_px"], d["max_dev_from_datum_projection_px"],
                                                       "yes, fixed (not re-fitted)" if d["uses_gear_pivots"] else "no", d["ok"]))
    L += ["", "## Model (as built, u5 tyre meshes)", "", "| Unit | body trim (mesh) | units.json | max axle dev mm | ok |", "|---|---|---|---|---|"]
    for u, m in model.items():
        L.append("| %s-stand | %.3f | %.1f | %.4f | %s |" % (u, m["trim_mesh_deg"], m["trim_units_json"], m["max_dev_mm"], m["ok"]))
    L += ["", "Posed on the stand by D5 (world = D5 @ body); each camera re-expressed as P_body @ inv(D5). World-vs-body round trip "
          "≤ %.1e px. A3 is invariant to the display pose by construction (the camera is registered to the airframe); pose is gated by A1." %
          max(r["world_roundtrip_px"] for r in rows.values()), "",
          "## Per bogie", "", "| Bogie | unit | model ° | photo ° | residual ° | σ_r | σ_c | σ_total | tol ° | margin ° | hub Δ px | critic model ° | ±1 px envelope (photo °) | result |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in rows.items():
        p = photo[k]
        L.append("| %s | %s | %.3f | %.3f | %+.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %s | %s | %.2f..%.2f (%s) | %s |" % (
            k, r["unit"], r["model_deg"], r["photo_deg"], r["residual_deg"], p["sigma_random_deg"], p["sigma_camera_deg"], p["sigma_total_deg"],
            r["tol_deg"], r["margin_deg"], "/".join("%.1f" % x for x in r["hub_residual_px"]),
            "%.3f" % r["critic_model_deg"] if r["critic_model_deg"] is not None else "–", p["envelope_1px_deg"][0], p["envelope_1px_deg"][1],
            "verdict unchanged" if r["robust_to_1px_refinement"] else "could flip",
            ("PASS" if r["passed"] else "OUT") if r["gated"] else "report only (%s)" % ("in" if r["passed"] else "out")))
    L += ["", "- **P3** (`ap2`, A6-EER): report only. The datum file has no P3 DLT and the builder takes no new photo measurement; "
          "lead's corroborating 10.5 ± 2.0° vs model BLG body trim %.2f°." % model["BL"]["trim_mesh_deg"],
          "- Tolerances from the datum σ are 2.00 (P1 BLG, P2 BLG) and %.2f / %.2f (P2 RWLG / LWLG), tighter than the amendment's expected ~2.4 / ~3.0; "
          "the gate uses the datum file as ruled." % (photo["P2.RWLG"]["tol_deg"], photo["P2.LWLG"]["tol_deg"]),
          "- N6 control trims are measured from the N6 `k16/fb4` T-posed tyre meshes (%s); the critic's round trip used BLG 13.57 / WLG 18.19. "
          "Both fail on P2 RBLG / LBLG." % ctl[next(iter(ctl))]["body_trims"],
          "- The ±1 px envelope (adverse pattern, every hub ±1 px perpendicular) moves a photo axis by up to about ±2.1°, the size of the tolerance. "
          "Under it controls (c) and (f) could pass and most gated verdicts could flip, so a refinement is not a free parameter; none is applied, "
          "and the datum σ_random already carries the 0.5–1.1 px centroid noise.",
          "- Hub position (report only, not gated by A3): mean model − photo offset along the fwd→aft image axis / perpendicular, px (≈ mm along): %s. "
          "Both BLG views put the model hubs aft of the photo hubs." % "; ".join(
              "%s %+.1f / %+.1f (%+.2f)" % (k, r["offset_aft_px"], r["offset_perp_px"], r["offset_aft_mm"]) for k, r in rows.items()), "",
          "## Centroid refinement log (≤ 1.0 px each)", ""]
    ap_ = [r for r in rep["refinement_log"] if r["applied"]]
    if not ap_:
        L.append("None applied: all %d datum centroids used as published (shift 0.000 px each). The ±1 px column above is the worst case "
                 "a permitted refinement could move each photo axis (every hub ±1 px perpendicular), report only." % len(rep["refinement_log"]))
    else:
        L += ["| hub | datum uv | used uv | shift px |", "|---|---|---|---|"] + [
            "| %s | %s | %s | %.3f |" % (r["hub"], r["datum_uv"], r["used_uv"], r["shift_px"]) for r in ap_]
    L += ["", "## Controls (must FAIL: at least one gated bogie out)", "", "| Control | body trims | gated residuals (°/tol) | out | result | adverse ±1 px refinement (report only) |", "|---|---|---|---|---|---|"]
    for tag, c in ctl.items():
        L.append("| %s | %s | %s | %s | %s | %s |" % (tag, c["body_trims"], ", ".join("%s %+.2f/%.2f" % (k, c["rows"][k]["residual_deg"], c["rows"][k]["tol_deg"]) for k in GATED),
                                               ", ".join(c["out"]) or "none", "CONTROL PASSED (BAD)" if c["passes"] else "NEGATIVE CONTROL OK",
                                               "could pass" if c["could_pass_with_1px_refinement"] else "still fails"))
    L += ["", "The 9.0° control is withdrawn (A2 s4.3).", "",
          "## R6 exposed piston (row retained, P1 camera)", "",
          "WLG %.3f mm (2.87 ± 0.30): %s; BLG %.3f mm (2.80–4.50 ± 0.30): %s." % (
              pist["WL"]["len_mm_dlt"], "ok" if pist["WL"]["passed"] else "OUT", pist["BL"]["len_mm_dlt"], "ok" if pist["BL"]["passed"] else "OUT")]
    if fails:
        L += ["", "## Shortfalls", ""] + ["- %s" % f for f in fails]
    L += ["", "## Log", "", "```"] + rep["log"] + ["```", ""]
    path.write_text("\n".join(L))


if __name__ == "__main__":
    main()
