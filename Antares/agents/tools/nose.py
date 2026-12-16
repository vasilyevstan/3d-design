#!/usr/bin/env python3
"""G-face and G-crown (round 18, c2; lead L2.1 ruling R3/R4): the nose face and the bonnet crown against CRV and the
photo-side camera.

  nose.py --blend F.blend --out DIR [--targets ref/face_targets.json] [--controls --base-blend BASE.blend]

Targets: ref/face_targets.json (face_crv, face_lean, crown, nose_top_A, wheel_ref). All finished-car mm.
  face CRV   frontmost model x over |y| <= 9 (+x rays, every rendered body object) at each tabled z: within +-0.40 of the
             CRV centreline x
  face lean  photo-side: the model's front silhouette against the traced `outline` per image row, back-projected on the
             model silhouette's plane y and referenced to the front wheel (the photo hub on the rim plane against the
             x, z of the bbox centre of the model's `wheel_ref.cap`; c5 retired the centre cap (W3), so it is `L front rim lip`, whose
             bbox centre equals the c4 cap's, -48.93290, 9.45004, to 1e-5); r(z) every 0.5 over z 17.5-21.5, max |r - median r| <= 0.50; the
             median (side camera nose offset) is recorded. Below z 17.34 (bumper up to the grille start) nothing is
             judged: lead L2.1 ruling 2, the bumper top is a c6 item
  crown      top z on y 0 (downward rays) every 1 mm over x -66..-42: within +-0.30 of T(x)
  nose top A photo-side nose-top residual, roof-referenced (sunroof columns u 1640-1915 left out), |.| <= 1.0 over
             x -66..-55; the residuals against CRV, variant A and variant B are recorded over x -70..-36
  G-plan     lead L2.2 ruling: +x rays from x -120 at (+-|y|, z) over every rendered mesh except floor and glass; the
             frontmost hit, L and R averaged; x_end(z) = CRV centreline x over its face knots, dx(|y|) =
             CRV plan_setback.front_lamp (targets `plan`)
             P1 outboard setback, z {19.25, 19.98, 20.5, 21.0} x |y| {20, 22, 24}: r = x - (x_end(z) + dx(|y|)), mean r
                within +-0.50 and max r <= +1.00. It certifies the outboard setback at |y| 20-24 only, relative to the
                centre profile; it says nothing inboard of |y| 20
             P2 lamp-top line, z 21.5 (lead L2.1.4 ruling §7), |y| {12.5, 15, 18, 20, 22}: d = x - the CRV
                lamp_opening top trace x (z > 21.4); every |d| <= 0.30, spread <= 0.40 (lead L2.2-b D3). A consistency check against a
                model-dependent trace, not an absolute position
             L-R: |x(+y) - x(-y)| <= 0.01 at every probe point
--controls: the base blend must FAIL face CRV, face lean and crown; the CRV profile put through the face-lean check must
PASS (lead: max deviation 0.27 over z 17.5-21.5). G-plan: the base blend must PASS P1 and FAIL P2; --plan-neg-blend
(the c2y blend, |y| ease to 27.15) must FAIL P1 and P2; the main build with the dx table moved -0.6 must FAIL P1; the
main build against the trace moved +0.4 must FAIL P2.
Exit 0 PASS (with --controls: every control as required), 1 FAIL, 2 tool error.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import compare as C  # noqa: E402
import face as F  # noqa: E402

REF = HERE.parent.parent / "ref"
ANT = HERE.parent.parent.parent
FACE_V = np.arange(1030.0, 1350.0 + 1e-9, 1.0)
FACE_U = np.arange(250.0, 650.0 + 1e-9, 0.5)
TOP_U = np.arange(380.0, 1100.0 + 1e-9, 2.0)
TOP_V = np.arange(820.0, 1150.0 + 1e-9, 0.5)
ROOF_U = np.arange(1400.0, 2500.0 + 1e-9, 4.0)
ROOF_V = np.arange(590.0, 770.0 + 1e-9, 0.5)
SUNROOF_U = (1640, 1915)
HUB_Z = 9.28   # the photo hub height on the rim plane (variant B pivot, recorded only)


def first_hit(o, p, axis_vals, names):
    k = np.flatnonzero(o >= 0)
    if not len(k) or k[0] == 0:
        return None
    i = k[0]
    return 0.5 * (axis_vals[i - 1] + axis_vals[i]), p[i], names[o[i]]


def poly_cross(P, val, axis):
    P = np.asarray(P, float)
    a, b = P[:-1], P[1:]
    m = ((a[:, axis] - val) * (b[:, axis] - val) <= 0) & (a[:, axis] != b[:, axis])
    s = (val - a[m, axis]) / (b[m, axis] - a[m, axis])
    return a[m, 1 - axis] + (b[m, 1 - axis] - a[m, 1 - axis]) * s


def ray_plane_y(cam, uv, y0):
    r = F.rays_for(cam, np.atleast_2d(uv))
    s = (y0 - r[:, 1]) / r[:, 4]
    return r[:, :3] + r[:, 3:] * s[:, None]


def measure(blend, out, t, tag):
    cs = json.loads((REF / "cameras/photo-side.json").read_text())
    Ls = json.loads((REF / "lines/photo-side.json").read_text())["lines"]
    fc, cr = t["face_crv"], t["crown"]
    fz = np.asarray(fc["z"], float)
    fy = np.arange(-fc["y_max"], fc["y_max"] + 1e-9, 0.25)
    cx = np.asarray(cr["x"], float)
    nx_all = np.arange(-72.0, -30.0 + 1e-9, 0.5)
    g1 = np.column_stack([np.tile(FACE_U, len(FACE_V)), np.repeat(FACE_V, len(FACE_U))])
    g2 = np.column_stack([np.repeat(TOP_U, len(TOP_V)), np.tile(TOP_V, len(TOP_U))])
    g3 = np.column_stack([np.repeat(ROOF_U, len(ROOF_V)), np.tile(ROOF_V, len(ROOF_U))])
    r1, r2, r3 = F.rays_for(cs, g1), F.rays_for(cs, g2), F.rays_for(cs, g3)
    Y, Z = np.meshgrid(fy, fz)
    r4 = np.column_stack([np.full(Y.size, -120.0), Y.ravel(), Z.ravel(), np.ones(Y.size), np.zeros(Y.size), np.zeros(Y.size)])
    r5 = np.column_stack([nx_all, np.zeros_like(nx_all), np.full_like(nx_all, 100.0),
                          np.zeros_like(nx_all), np.zeros_like(nx_all), -np.ones_like(nx_all)])
    rays = np.concatenate([r1, r2, r3, r4, r5])
    wr = t["wheel_ref"]
    names, _, obj, pt = F.run_worker(blend, out, rays, tag=tag, bbox=[wr["cap"], wr["rim"]])
    bb = json.loads((Path(out) / f"worker_{tag}" / "result.json").read_text())["bbox"]
    n = np.cumsum([0, len(r1), len(r2), len(r3), len(r4), len(r5)])
    o1, p1 = obj[n[0]:n[1]].reshape(len(FACE_V), len(FACE_U)), pt[n[0]:n[1]].reshape(len(FACE_V), len(FACE_U), 3)
    o2, p2 = obj[n[1]:n[2]].reshape(len(TOP_U), len(TOP_V)), pt[n[1]:n[2]].reshape(len(TOP_U), len(TOP_V), 3)
    o3, p3 = obj[n[2]:n[3]].reshape(len(ROOF_U), len(ROOF_V)), pt[n[2]:n[3]].reshape(len(ROOF_U), len(ROOF_V), 3)
    o4, p4 = obj[n[3]:n[4]].reshape(Z.shape), pt[n[3]:n[4]].reshape(Z.shape + (3,))
    o5, p5 = obj[n[4]:n[5]], pt[n[4]:n[5]]

    rim = np.asarray(bb[wr["rim"]], float)
    cap = np.asarray(bb[wr["cap"]], float).mean(0)
    wheel = np.array([cap[0], rim.mean(0)[1], cap[2]])
    wp = np.asarray(Ls["wheel_FL_centre"]["pts"][0], float)
    fwd = float(ray_plane_y(cs, wp, wheel[1])[0][0] - wheel[0])  # + = model wheel ahead of the photo wheel

    outline = np.asarray(Ls["outline"]["pts"], float)
    outline = np.vstack([outline, outline[:1]])
    prof = []
    for i, v in enumerate(FACE_V):
        h = first_hit(o1[i], p1[i], FACE_U, names)
        if h is None:
            continue
        um, P, _ = h
        us = poly_cross(outline, v, 1)
        us = us[us < 700]
        if not len(us):
            continue
        q = ray_plane_y(cs, (float(us.min()), v), P[1])[0]
        qm = ray_plane_y(cs, (um, v), P[1])[0]
        prof.append((0.5 * (q[2] + qm[2]), float(q[0] - qm[0]) - fwd, float(q[0]) - fwd))
    prof = np.array(sorted(prof))
    PZ, RES, XPR = prof[:, 0], prof[:, 1], prof[:, 2]

    xfront = np.where(o4 >= 0, p4[..., 0], np.inf).min(1)

    s = np.flatnonzero(o5 >= 0)
    cz = np.interp(cx, nx_all[s], p5[s, 2])

    def top_resid(U, V, o, p, trace, keep):
        res = []
        for j, u in enumerate(U):
            h = first_hit(o[j], p[j], V, names)
            if h is None or not keep(u):
                continue
            vm, P, _ = h
            vs = poly_cross(trace, u, 0)
            if not len(vs):
                continue
            mmpp = C.mm_per_px(cs, float(C.project(cs, P[None])[1][0]))
            res.append((float(P[0]), float(P[2]), (float(vs.min()) - vm) * mmpp))
        return np.array(res)
    roof = top_resid(ROOF_U, ROOF_V, o3, p3, np.asarray(Ls["roof"]["pts"], float),
                     lambda u: not (SUNROOF_U[0] <= u <= SUNROOF_U[1]))
    roof = roof[(roof[:, 0] >= -10) & (roof[:, 0] <= 30)]
    roof_ref = float(np.median(roof[:, 2]))
    nose = top_resid(TOP_U, TOP_V, o2, p2, outline, lambda u: True)
    nose = nose[np.argsort(nose[:, 0])]
    k = roof_ref / (float(np.median(roof[:, 1])) - HUB_Z)
    return {"PZ": PZ, "RES": RES, "XPR": XPR, "fwd_wheel": fwd, "wheel_model": wheel.tolist(), "xfront": xfront,
            "crown_z": cz, "nose_x": nose[:, 0], "nose_A": nose[:, 2] - roof_ref,
            "nose_B": nose[:, 2] - k * (nose[:, 1] - HUB_Z), "roof_ref": roof_ref, "roof_cols": len(roof)}


def crv_face_x(z):
    cl = np.asarray(json.loads((ANT / "data/curves.json").read_text())["centreline"]["pts"], float)
    f = cl[(cl[:, 0] < -66) & (cl[:, 2] > 14) & (cl[:, 2] < 24.5)]
    f = f[np.argsort(f[:, 2])]
    return np.interp(z, f[:, 2], f[:, 0])


def lean_rows(PZ, RES, t):
    fl = t["face_lean"]
    zs = np.round(np.arange(fl["z0"], fl["z1"] + 1e-9, fl["step"]), 3)
    if PZ.min() > zs.min() or PZ.max() < zs.max():
        C.die(f"face lean: traced z {PZ.min():.2f}..{PZ.max():.2f} does not cover {zs.min()}..{zs.max()}")
    r = np.interp(zs, PZ, RES)
    med = float(np.median(r))
    dev = float(np.abs(r - med).max())
    return zs, r, med, dev


def checks(m, t):
    rows = []
    fc, cr, na = t["face_crv"], t["crown"], t["nose_top_A"]
    for z, x, xf in zip(fc["z"], fc["x"], m["xfront"]):
        rows.append((f"face CRV z {z:.1f}: frontmost x - CRV (- = model forward)", float(xf - x), f"+-{fc['tol']:.2f}", abs(xf - x) <= fc["tol"]))
    zs, r, med, dev = lean_rows(m["PZ"], m["RES"], t)
    rows.append((f"face lean: max |r(z) - median| over z {t['face_lean']['z0']}-{t['face_lean']['z1']}", dev, f"<= {t['face_lean']['tol']:.2f}",
                 dev <= t["face_lean"]["tol"]))
    rows.append(("face lean: median r (side camera nose offset)", med, "recorded", None))
    cx = np.asarray(cr["x"], float)
    d = m["crown_z"] - np.asarray(cr["T"], float)
    j = (cx >= cr["judge_x"][0]) & (cx <= cr["judge_x"][1])
    w = int(np.argmax(np.abs(d[j])))
    rows.append((f"crown: worst |z - T| over x {cr['judge_x'][0]}..{cr['judge_x'][1]} (at x {cx[j][w]:.0f})",
                 float(d[j][w]), f"+-{cr['tol']:.2f}", float(np.abs(d[j]).max()) <= cr["tol"]))
    k = (m["nose_x"] >= na["x0"]) & (m["nose_x"] <= na["x1"])
    a = m["nose_A"][k]
    wa = int(np.argmax(np.abs(a)))
    rows.append((f"nose top A: worst |residual| over x {na['x0']}..{na['x1']}", float(a[wa]), f"|.| <= {na['tol']:.1f}",
                 float(np.abs(a).max()) <= na["tol"]))
    return rows, {"lean_z": zs.tolist(), "lean_r": r.round(3).tolist(), "crown_minus_T": d.round(3).tolist()}


def recorded(m, t):
    cl = np.asarray(json.loads((ANT / "data/curves.json").read_text())["centreline"]["pts"], float)
    cl = cl[np.argsort(cl[:, 0])]
    xs = np.arange(-70.0, -36.0 + 1e-9, 1.0)
    cx = np.asarray(t["crown"]["x"], float)
    rec = []
    for x in xs:
        z = float(np.interp(x, cx, m["crown_z"])) if cx.min() <= x <= cx.max() else None
        rec.append({"x": float(x), "z_minus_crv": None if z is None else round(z - float(np.interp(x, cl[:, 0], cl[:, 2])), 3),
                    "side_A": round(float(np.interp(x, m["nose_x"], m["nose_A"])), 3),
                    "side_B": round(float(np.interp(x, m["nose_x"], m["nose_B"])), 3)})
    fz = np.round(np.arange(7.0, 24.0 + 1e-9, 0.5), 2)
    face = [{"z": float(z), "r": round(float(np.interp(z, m["PZ"], m["RES"])), 3)} for z in fz if m["PZ"].min() <= z <= m["PZ"].max()]
    return {"crown_vs_refs": rec, "face_profile_r": face, "wheel_model": m["wheel_model"], "fwd_wheel": m["fwd_wheel"],
            "roof_ref": m["roof_ref"], "roof_cols": m["roof_cols"]}


PLAN_EXCLUDE = C.EXCLUDE_DEFAULT + r"|floor|glass"


def plan_pts(t):
    p = t["plan"]
    z2 = float(p["p2"]["z"])  # lead L2.1.4 ruling §7: P2 stays at z 21.5
    return ([(float(z), float(a), "P1") for z in p["p1"]["z"] for a in p["p1"]["ay"]] +
            [(z2, float(a), "P2") for a in p["p2"]["ay"]])


def plan_measure(blend, out, t, tag):
    pts = plan_pts(t)
    P = np.array([q[:2] for q in pts])
    one, zero = np.ones(len(P)), np.zeros(len(P))
    rays = np.concatenate([np.column_stack([-120.0 * one, s * P[:, 1], P[:, 0], one, zero, zero]) for s in (1, -1)])
    names, _, obj, pt = F.run_worker(blend, out, rays, tag=f"plan_{tag}", exclude=PLAN_EXCLUDE)
    if (obj < 0).any():
        C.die(f"G-plan ({tag}): {int((obj < 0).sum())} probe rays hit nothing (fail closed)")
    n = len(P)
    return {"pts": pts, "xp": pt[:n, 0], "xm": pt[n:, 0], "hit_p": [names[i] for i in obj[:n]],
            "hit_m": [names[i] for i in obj[n:]]}


def plan_rows(pm, t, dx_shift=0.0, trace_shift=0.0):
    p = t["plan"]
    xe, dxt, tr = p["x_end"], np.asarray(p["dx"], float), p["p2"]["trace"]
    x = 0.5 * (pm["xp"] + pm["xm"])
    tab = []
    for i, (z, a, k) in enumerate(pm["pts"]):
        if k == "P1":
            ref = float(np.interp(z, xe["z"], xe["x"]) + np.interp(a, dxt[:, 0], dxt[:, 1]) + dx_shift)
        else:
            ref = float(np.interp(a, tr["ay"], tr["x"]) + trace_shift)
        tab.append({"row": k, "z": z, "ay": a, "x": round(float(x[i]), 3), "ref": round(ref, 3),
                    "r": round(float(x[i]) - ref, 3), "x_+y": round(float(pm["xp"][i]), 3),
                    "x_-y": round(float(pm["xm"][i]), 3), "hit_+y": pm["hit_p"][i], "hit_-y": pm["hit_m"][i]})
    r = np.array([q["r"] for q in tab if q["row"] == "P1"])
    d = np.array([q["r"] for q in tab if q["row"] == "P2"])
    lr = np.abs(pm["xp"] - pm["xm"])
    p1, p2 = p["p1"], p["p2"]
    z2 = [q["z"] for q in tab if q["row"] == "P2"][0]
    w = int(np.argmax(np.abs(d)))
    rows = [("G-plan P1 (outboard setback, |y| 20-24 only, relative): mean r", float(r.mean()), f"+-{p1['mean_tol']:.2f}",
             abs(float(r.mean())) <= p1["mean_tol"]),
            ("G-plan P1: max r", float(r.max()), f"<= +{p1['max']:.2f}", float(r.max()) <= p1["max"]),
            (f"G-plan P2 (lamp-top line z {z2:g}, consistency): worst d (at |y| {p2['ay'][w]:g})", float(d[w]),
             f"+-{p2['tol']:.2f}", float(np.abs(d).max()) <= p2["tol"]),
            ("G-plan P2: spread", float(np.ptp(d)), f"<= {p2['spread']:.2f}", float(np.ptp(d)) <= p2["spread"]),
            ("G-plan L-R: max |x(+y) - x(-y)| over every probe point", float(lr.max()), f"<= {p['lr_tol']:.2f}",
             float(lr.max()) <= p["lr_tol"])]
    return rows, tab


def plan_md(tab):
    return ["| row | z | \|y\| | x (L+R)/2 | reference | r | x +y | x -y | hit |", "|---|---|---|---|---|---|---|---|---|"] + [
        f"| {q['row']} | {q['z']:g} | {q['ay']:g} | {q['x']:.3f} | {q['ref']:.3f} | {q['r']:+.3f} | {q['x_+y']:.3f} | "
        f"{q['x_-y']:.3f} | {q['hit_+y']} |" for q in tab]


def fmt(rows):
    return ["| check | value | gate | verdict |", "|---|---|---|---|"] + [
        f"| {n} | {v:+.3f} | {g} | {'recorded' if ok is None else 'PASS' if ok else 'FAIL'} |" for n, v, g, ok in rows]


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="nose.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--targets", default=str(REF / "face_targets.json"))
    p.add_argument("--controls", action="store_true")
    p.add_argument("--base-blend")
    p.add_argument("--plan-neg-blend", help="G-plan negative control blend (must FAIL P1 and P2)")
    a = p.parse_args(argv)
    if a.controls and not a.base_blend:
        C.die("--controls needs --base-blend")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = json.loads(Path(a.targets).read_text())
    for key in ("face_crv", "face_lean", "crown", "nose_top_A", "wheel_ref", "plan"):
        if key not in t:
            C.die(f"targets {a.targets}: missing {key}")
    m = measure(a.blend, out, t, "main")
    rows, data = checks(m, t)
    pm = plan_measure(a.blend, out, t, "main")
    prow, ptab = plan_rows(pm, t)
    rows += prow
    data["plan"] = ptab
    failing = [r[0] for r in rows if r[3] is not None and not r[3]]
    rep = {"blend": str(Path(a.blend).resolve()), "targets": a.targets, **data, "recorded": recorded(m, t),
           "checks": [{"check": n, "value": v, "gate": g, "pass": None if ok is None else bool(ok)} for n, v, g, ok in rows]}
    md = [f"blend `{rep['blend']}`", ""] + fmt(rows) + ["", "## G-plan probe points", ""] + plan_md(ptab)
    if not a.controls:
        return C.write_report(out, "G-face / G-crown (photo-side, CRV)", rep, md, failing)
    res = []
    mb = measure(a.base_blend, out, t, "base")
    rb, _ = checks(mb, t)
    for what, pre in (("face CRV", "face CRV"), ("face lean", "face lean: max"), ("crown", "crown")):
        bad = [r[0] for r in rb if r[0].startswith(pre) and r[3] is not None and not r[3]]
        res.append({"name": f"base blend {what}", "required": "FAIL", "result": "FAIL" if bad else "PASS"})
    zs = np.round(np.arange(t["face_lean"]["z0"], t["face_lean"]["z1"] + 1e-9, t["face_lean"]["step"]), 3)
    r_crv = np.interp(zs, m["PZ"], m["XPR"]) - crv_face_x(zs)  # the photo against a model exactly on CRV
    dev = float(np.abs(r_crv - np.median(r_crv)).max())
    res.append({"name": f"CRV profile through the face-lean check (max dev {dev:.3f})", "required": "PASS",
                "result": "PASS" if dev <= t["face_lean"]["tol"] else "FAIL"})
    def verdict(rws, pre):
        return "FAIL" if any(r[0].startswith(pre) and not r[3] for r in rws) else "PASS"
    pb, _ = plan_rows(plan_measure(a.base_blend, out, t, "base"), t)
    res.append({"name": "base blend G-plan P1", "required": "PASS", "result": verdict(pb, "G-plan P1")})
    res.append({"name": "base blend G-plan P2", "required": "FAIL", "result": verdict(pb, "G-plan P2")})
    if a.plan_neg_blend:
        pn, _ = plan_rows(plan_measure(a.plan_neg_blend, out, t, "neg"), t)
        res.append({"name": f"plan-neg blend ({Path(a.plan_neg_blend).parent.name}) G-plan P1", "required": "FAIL",
                    "result": verdict(pn, "G-plan P1")})
        res.append({"name": f"plan-neg blend ({Path(a.plan_neg_blend).parent.name}) G-plan P2", "required": "FAIL",
                    "result": verdict(pn, "G-plan P2")})
    res.append({"name": "main build, dx table moved -0.6: G-plan P1", "required": "FAIL",
                "result": verdict(plan_rows(pm, t, dx_shift=-0.6)[0], "G-plan P1")})
    res.append({"name": "main build, lamp-top trace moved +0.4: G-plan P2", "required": "FAIL",
                "result": verdict(plan_rows(pm, t, trace_shift=0.4)[0], "G-plan P2")})
    for c in res:
        c["ok"] = c["result"] == c["required"]
    rep["controls"] = res
    md += ["", "## Controls", "", "| control | required | result | as required |", "|---|---|---|---|"]
    md += [f"| {c['name']} | {c['required']} | {c['result']} | {'yes' if c['ok'] else 'NO'} |" for c in res]
    return C.write_report(out, "G-face / G-crown controls", rep, md, [f"control {c['name']}" for c in res if not c["ok"]])


if __name__ == "__main__":
    sys.exit(main())
