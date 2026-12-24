#!/usr/bin/env python3
"""G-BLG-BRACE v3 (lead amendment B13e) on an r8 round: root lug + flat end top. Replaces v2 (c), (d2), (f); adds (h);
(e) now covers lug and brace against the bogie halves (sweep) and the leg-lower. (a), (b), (d1), (g) as v2.

  (a)  [B13] alloy lower-leg volume at X < 182.6, Z > 5.8 outside the retained BTA envelope <= 0.001 mm3
  (b)  white upper X max >= 188.80 (188.40 under fallback 1, env MG_BRACE_REACH)
  (c)  CAD end gap to the Fuselage-1 skin 0.15-0.31; deposited >= 0.10
  (d1) CAD brace angle from vertical <= 59.0 deg
  (d2) every layer from the bed to Z_top (slice planes of the 0.20 + 0.12 n grid): the lug/brace exists beyond the
       cylinder face (X extent >= 0.21 beyond it, in the band |Y - Ys| <= 0.66: no dropped layer); the band's aft-most X
       advances <= 0.21 beyond the whole part's union footprint (cylinder + lug + brace) on the layer below, and
       overlap = bead width - advance >= 0.21. Measured on the trimmed CAD (B13e; bead 0.42 nominal) AND on the deposited
       plate-1 beads (v2 basis, bead width from the G-code); both must pass.
  (e)  lug and brace (beyond the cylinder, X > Xs + 1.30) >= 0.35 to every BL/BR bogie half over table -> hang
       (<= 0.5 deg steps) and to BL/BR-leg-lower
  (f)  >= 1 white bead (deposited path inside the CAD lug/brace section beyond the cylinder, deposit area >= 0.02 there)
       on every CAD layer of the trimmed lug and brace, bed to Z_top inclusive
  (g)  0 support / interface extrusion within 0.50 of the brace on the production plate-1 G-code
  (h)  deposited lug footprint beyond the cylinder face >= 0.42 on every layer from the bed to the brace merge
Controls (each must fail): r8/g as built (d2) and (f); the lug lifted 0.24 (d2); the flat top one layer higher (c);
end X 190.60 with lug + flat top (d1) and (d2).
usage: gate_brace_v3.py ROUND --ctl-g R8G --ctl-lift L --ctl-top1 T --ctl190 X [--out F] [--json F]
exit 0 = every gate passes and every control fails."""
import argparse
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as M                          # noqa: E402
import gate_brace_v2 as V2                  # noqa: E402
from n10_val_deposit import capsule         # noqa: E402

out = M._out
XS, YS, ZG = 184.875, 13.16, 7.927
BAND, LUG_BAND, BEAD, DROP_MIN, LUG_MIN, E_MIN = 0.66, 0.55, 0.42, 0.21, 0.42, 0.35
GAP_LO, GAP_HI, DEP_GAP = 0.15, 0.31, 0.10
RES = {}


def upper_stl(rd, gh):
    fs = sorted(glob.glob(str(Path(rd) / "stl" / "body" / ("%s-leg-upper__*__white.stl" % gh))))
    return trimesh.load(fs[0], force="mesh")


def section(t, z):
    s = t.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    if s is None:
        return Polygon()
    polys = []
    for ent in s.discrete:
        q = np.asarray(ent)[:, :2]
        if len(q) >= 4:
            polys.append(Polygon(q).buffer(0))
    if not polys:
        return Polygon()
    # even-odd: nested rings are holes (the spigot bore)
    polys.sort(key=lambda g: -g.area)
    U = Polygon()
    for g in polys:
        U = U.symmetric_difference(g)
    return U.buffer(0)


def cyl_face(U, ys):
    """aft X of the upper's cylinder at this section: max radius from the spigot axis of the outline away from the band"""
    pts = np.vstack([np.asarray(g.exterior.coords) for g in sh.get_parts(U) if g.geom_type == "Polygon"])
    k = (np.abs(pts[:, 1] - ys) > 0.75) & (pts[:, 0] > XS)
    r = np.hypot(pts[k, 0] - XS, pts[k, 1] - ys).max()
    return XS + r


def planes(z_top):
    """slice planes (mid-height) of the layers bed .. Z_top (layer tops ZG + 0.20 + 0.12 n <= Z_top)"""
    zs = [ZG + 0.10]
    t = ZG + 0.20
    while t + 0.12 <= z_top + 1e-6:
        zs.append(t + 0.06)
        t += 0.12
    return zs


def d2_cad(rd, gh, z_top, tag, control=False):
    t = upper_stl(rd, gh)
    ys = YS if gh[1] == "R" else -YS
    band = box(185.0, ys - BAND, 193.0, ys + BAND)
    rows, prev = [], None
    for z in planes(z_top):
        U = section(t, z)
        cf = cyl_face(U, ys)
        Ub = U.intersection(band)
        xa = Ub.bounds[2] if not Ub.is_empty else -9e9
        beyond = xa - cf
        r = dict(z=round(z, 3), cyl=round(cf, 3), x_aft=round(xa, 4), beyond=round(beyond, 4))
        if prev is not None:
            r["step"] = round(xa - prev, 4)
            r["overlap"] = round(BEAD - max(r["step"], 0.0), 4)
        r["dropped"] = beyond < DROP_MIN
        rows.append(r)
        prev = U.bounds[2] if not U.is_empty else prev
    st = [r for r in rows if "step" in r]
    drop = [r["z"] for r in rows if r["dropped"]]
    ws = max(st, key=lambda r: r["step"])
    ok = not drop and all(r["step"] <= M.STEP_MAX + 1e-9 and r["overlap"] >= M.OVERLAP_MIN - 1e-9 for r in st)
    out(tag, ok, "%d layers (planes Z %.3f-%.3f, bed to Z_top %.3f): dropped (beyond cylinder < %.2f) %s; max aft advance "
        "%.4f at Z %.3f (<= %.2f), min overlap %.4f (bead %.2f; >= %.2f); min beyond-cylinder %.3f at Z %.3f" % (
            len(rows), rows[0]["z"], rows[-1]["z"], z_top, DROP_MIN, drop[:6] or "none", ws["step"], ws["z"], M.STEP_MAX,
            BEAD - max(ws["step"], 0), BEAD, M.OVERLAP_MIN, min(r["beyond"] for r in rows),
            min(rows, key=lambda r: r["beyond"])["z"]), control=control)
    return rows


def d2_dep(P, beads, gh, z_top, cyl, tag, control=False):
    """deposited: per layer (first layer .. Z_top) band aft-most X, its bead width, advance over the whole layer below"""
    nm = "%s-leg-upper" % gh
    T = np.asarray(P[nm]["maps"]["fixed"])
    assert np.allclose(T[:3, :3], np.eye(3)), "upright translation map expected"
    ox, oy, oz = T[:3, 3]
    ys = YS if gh[1] == "R" else -YS
    band = box(185.0, ys - BAND, 193.0, ys + BAND)
    rows, prev = [], None
    for (z, h) in sorted(beads[nm]):
        Zm = z - h / 2 + oz
        if Zm > z_top:
            break
        caps = [(w, capsule(np.asarray(p) + [ox, oy], w)) for w, p in beads[nm][(z, h)]]
        allfp = sh.union_all([c for _, c in caps])
        xa, wa = -9e9, None
        for w, c in caps:
            ci = c.intersection(band)
            if not ci.is_empty and ci.bounds[2] > xa:
                xa, wa = ci.bounds[2], w
        cf = cyl(Zm)
        r = dict(z=round(Zm, 3), x_aft=round(xa, 4), w=wa, beyond=round(xa - cf, 4), dropped=xa - cf < DROP_MIN)
        if prev is not None:
            r["step"] = round(xa - prev, 4)
            r["overlap"] = round((wa or 0) - max(r["step"], 0.0), 4)
        rows.append(r)
        prev = allfp.bounds[2]
    st = [r for r in rows if "step" in r]
    drop = [r["z"] for r in rows if r["dropped"]]
    ws = max(st, key=lambda r: r["step"])
    wo = min(st, key=lambda r: r["overlap"])
    ok = bool(rows) and not drop and all(r["step"] <= M.STEP_MAX + 1e-9 and r["overlap"] >= M.OVERLAP_MIN - 1e-9 for r in st)
    out(tag, ok, "%d layers (Z %.3f-%.3f): dropped %s; max aft advance %.4f at Z %.3f (<= %.2f), min overlap %.4f at Z %.3f "
        "(bead w %.2f; >= %.2f)" % (len(rows), rows[0]["z"], rows[-1]["z"], drop[:6] or "none", ws["step"], ws["z"],
                                     M.STEP_MAX, wo["overlap"], wo["z"], wo["w"] or 0, M.OVERLAP_MIN), control=control)
    return rows


def cyl_fn(rd, gh):
    t = upper_stl(rd, gh)
    ys = YS if gh[1] == "R" else -YS
    zz = np.arange(ZG + 0.05, 10.6, 0.12)
    cf = [cyl_face(section(t, z), ys) for z in zz]
    return lambda z: float(np.interp(z, zz, cf))


def f_clause(rd, P, Ly, beads, gh, z_top, tag, control=False):
    nm = "%s-leg-upper" % gh
    T = np.asarray(P[nm]["maps"]["fixed"])
    ox, oy, oz = T[:3, 3]
    t = upper_stl(rd, gh)
    ys = YS if gh[1] == "R" else -YS
    band = box(185.0, ys - BAND, 193.0, ys + BAND)
    n, miss = 0, []
    for (z, h), gp in sorted(Ly[nm].items()):
        Zm = z - h / 2 + oz
        if Zm > z_top:
            continue
        U = section(t, Zm)
        cf = cyl_face(U, ys)
        reg = U.intersection(band).intersection(box(cf + 0.05, ys - 2, 195, ys + 2))
        if reg.is_empty or reg.area < 1e-4:
            continue
        n += 1
        dep = sh.affinity.translate(gp, ox, oy).intersection(reg)
        bead = any(sh.intersects(reg, sh.LineString(np.asarray(p) + [ox, oy])) for w, p in beads[nm].get((z, h), [])
                   if len(p) >= 2)
        if dep.area < 0.02 or not bead:
            miss.append((round(Zm, 3), round(dep.area, 3)))
    out(tag, n > 0 and not miss, "white bead in the CAD lug/brace section beyond the cylinder on %d/%d layers, bed to Z_top "
        "%.3f (missing %s)" % (n - len(miss), n, z_top, miss[:6]), control=control)
    return n, miss


def h_clause(P, beads, gh, z1, cyl, tag):
    nm = "%s-leg-upper" % gh
    T = np.asarray(P[nm]["maps"]["fixed"])
    ox, oy, oz = T[:3, 3]
    ys = YS if gh[1] == "R" else -YS
    lb = box(185.0, ys - LUG_BAND, 193.0, ys + LUG_BAND)
    rows = []
    for (z, h) in sorted(beads[nm]):
        Zm = z - h / 2 + oz
        if Zm >= z1:
            break
        fp = sh.union_all([capsule(np.asarray(p) + [ox, oy], w) for w, p in beads[nm][(z, h)]]).intersection(lb)
        rows.append((round(Zm, 3), round((fp.bounds[2] if not fp.is_empty else -9e9) - cyl(Zm), 4)))
    ok = bool(rows) and all(b >= LUG_MIN for _, b in rows)
    out(tag, ok, "deposited lug beyond the cylinder per layer, bed to the merge Z %.3f: %s (>= %.2f)" % (
        z1, ", ".join("Z %.3f %.3f" % r for r in rows), LUG_MIN))
    return rows


def e_clause(rd, P, gh, bi, tag):
    hand = gh[1]
    t = upper_stl(rd, gh)
    sm, _ = trimesh.sample.sample_surface_even(t, 20000, seed=1) if hasattr(trimesh.sample, "sample_surface_even") else \
        trimesh.sample.sample_surface(t, 20000)
    pts = np.vstack([t.vertices, sm])
    pts = pts[pts[:, 0] > XS + 1.30]
    low = trimesh.load(Path(rd) / "stl" / "body" / ("%s-leg-lower__fixed__alloy.stl" % gh), force="mesh")
    _, dl, _ = trimesh.proximity.closest_point(low, pts)
    kl = int(np.argmin(dl))
    emin = (float(dl[kl]), "%s-leg-lower" % gh, "alloy", 0.0, pts[kl].round(3).tolist())
    nsweep = 0
    for half in ("A", "B"):
        nm = "%s-bogie-%s" % (gh, half)
        Mt, Mh = np.asarray(P[nm]["maps"]["table"]), np.asarray(P[nm]["maps"]["hang"])
        Rr = Mh @ np.linalg.inv(Mt)
        th = math.atan2(Rr[0, 2], Rr[0, 0])
        A2 = np.eye(2) - Rr[np.ix_([0, 2], [0, 2])]
        c = np.linalg.solve(A2, Rr[[0, 2], 3])
        n = max(13, int(math.ceil(abs(math.degrees(th)) / 0.5)) + 1)
        nsweep = max(nsweep, n)
        for col in P[nm]["vols"]:
            tm = trimesh.load(Path(rd) / "stl" / "body" / ("%s__table__%s.stl" % (nm, col)), force="mesh")
            for s in np.linspace(0, 1, n):
                a_ = -s * th
                ca, sa = math.cos(a_), math.sin(a_)
                q = pts.copy()
                x, z = q[:, 0] - c[0], q[:, 2] - c[1]
                q[:, 0], q[:, 2] = c[0] + ca * x + sa * z, c[1] - sa * x + ca * z
                k = np.linalg.norm(q - tm.bounding_box.centroid, axis=1) < (np.linalg.norm(tm.extents) / 2 + 2.0)
                if not k.any():
                    continue
                _, dd, _ = trimesh.proximity.closest_point(tm, q[k])
                j = int(np.argmin(dd))
                if dd[j] < emin[0]:
                    emin = (float(dd[j]), nm, col, round(float(s * math.degrees(th)), 2), pts[k][j].round(3).tolist())
    out(tag, emin[0] >= E_MIN, "lug + brace surface beyond the cylinder (%d pts) min clearance %.3f to %s %s at %.2f deg "
        "(point %s); bogie halves table -> hang in %d steps (<= 0.5 deg) and the leg-lower; lug/brace to leg-lower %.3f "
        "(>= %.2f)" % ((len(pts),) + emin + (nsweep, float(dl[kl]), E_MIN)))
    return emin[0]


def brace_mesh3(bi, hand):
    skin = M.Skin()
    br, _ = M.aft_brace(V2.P_BR, skin, root=(bi["root"][0], bi["root"][2]), end_x=bi["end"][0], gap=bi["gap_z"],
                        mode=bi["mode"], lug=dict(lift=bi.get("lug", {}).get("lift", 0.0)),
                        top_layers=bi.get("top", {}).get("extra_layers", 0))
    m = br.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].copy()
    f = np.asarray(m.tri_verts)
    if hand == "L":
        v[:, 1] *= -1
        f = f[:, ::-1]
    return trimesh.Trimesh(v, f, process=True)


def c_cad(rd, gh, skin):
    t = upper_stl(rd, gh)
    return M.cad_gap(skin, M.brace_region(t, XS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--ctl-g", required=True)
    ap.add_argument("--ctl-lift", required=True)
    ap.add_argument("--ctl-top1", required=True)
    ap.add_argument("--ctl190", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    V2.brace_mesh = brace_mesh3
    rd = Path(a.round)
    P = M.parts(rd)
    skin = M.Skin()
    up = ["BR-leg-upper", "BL-leg-upper"]
    beads, supp = V2.plate1(rd, P, up)
    sha, Ly, _ = M.layers_of(rd, "G1W", up, P)
    for gh in ("BR", "BL"):
        r = RES.setdefault(gh, {})
        nm = "%s-leg-upper" % gh
        bi = P[nm]["info"]["b_aft_brace"]
        zt, z1 = bi["top"]["z_top"], bi["lug"]["z1"]
        va, bb, vl = M.clause_a(rd, gh, P)
        out("G-BLG-BRACE v3 (a) %s" % gh, va <= 0.001, "alloy lower-leg volume at X<182.6, Z>5.8 outside the retained BTA "
            "envelope = %.4f mm3 (<= 0.001; literal box incl. the BTA %.4f)" % (va, vl))
        xm = M.clause_b(rd, gh)
        out("G-BLG-BRACE v3 (b) %s" % gh, xm >= M.REACH_MIN, "white upper X max %.3f (>= %.2f)" % (xm, M.REACH_MIN))
        g, w = c_cad(rd, gh, skin)
        out("G-BLG-BRACE v3 (c) %s CAD" % gh, GAP_LO <= g <= GAP_HI, "end gap to the Fuselage-1 skin %.3f at %s (%.2f-%.2f; "
            "flat top Z_top %.3f = layer %d top, vertical gap to the lowest skin over the top face %.3f)" % (
                g, np.round(w, 3).tolist(), GAP_LO, GAP_HI, zt, bi["top"]["n"], bi["top"]["gap_v"]))
        out("G-BLG-BRACE v3 (d1) %s CAD" % gh, bi["angle_deg"] <= M.ANGLE_MAX + 1e-9, "angle from vertical %.2f deg (root "
            "(%.3f, %.3f), end (%.3f, %.3f); <= %.1f)" % (bi["angle_deg"], bi["root"][0], bi["root"][2], bi["end"][0],
                                                         bi["end"][2], M.ANGLE_MAX))
        cyl = cyl_fn(rd, gh)
        r["d2_cad"] = d2_cad(rd, gh, zt, "G-BLG-BRACE v3 (d2) %s trimmed CAD" % gh)
        r["d2_dep"] = d2_dep(P, beads, gh, zt, cyl, "G-BLG-BRACE v3 (d2) %s deposited" % gh)
        zmax = M.brace_zmax(rd, gh)
        _, _, dep_gap, at = M.dep_brace(P, Ly, gh, bi, skin, zmax)
        out("G-BLG-BRACE v3 (c) %s deposited" % gh, dep_gap >= DEP_GAP, "deposited end gap %.3f at %s (>= %.2f)" % (
            dep_gap, at, DEP_GAP))
        r["f"] = f_clause(rd, P, Ly, beads, gh, zt, "G-BLG-BRACE v3 (f) %s" % gh)
        r["h"] = h_clause(P, beads, gh, z1, cyl, "G-BLG-BRACE v3 (h) %s lug" % gh)
        r["e"] = e_clause(rd, P, gh, bi, "G-BLG-BRACE v3 (e) %s" % gh)
        r["g"] = V2.g_clause(P, supp, gh, bi, "G-BLG-BRACE v3 (g) %s production plate 1" % gh,
                             note="; production process enable_support 0")
        r.update(a=va, b=xm, c_cad=g, c_dep=dep_gap, d1=bi["angle_deg"], z_top=zt, lug=bi["lug"], top=bi["top"])
    # ---- controls
    for lab, crd, clauses in (("r8/g as built (no lug, skin-parallel cut)", a.ctl_g, "d2f"),
                              ("lug lifted 0.24", a.ctl_lift, "d2"),
                              ("flat top one layer higher", a.ctl_top1, "c"),
                              ("end X 190.60 (lug + flat top)", a.ctl190, "d1d2")):
        Pc = M.parts(crd)
        bc, _ = V2.plate1(crd, Pc, up) if ("d2" in clauses or "f" in clauses) else (None, None)
        Lyc = M.layers_of(crd, "G1W", up, Pc)[1] if "f" in clauses else None
        for gh in ("BR", "BL"):
            bi = Pc["%s-leg-upper" % gh]["info"]["b_aft_brace"]
            zt = bi["top"]["z_top"] if "top" in bi else M.brace_zmax(crd, gh)
            if "d1" in clauses:
                out("CTL %s (d1) %s" % (lab, gh), bi["angle_deg"] <= M.ANGLE_MAX + 1e-9, "angle from vertical %.2f deg" %
                    bi["angle_deg"], control=True)
            if "d2" in clauses:
                cyl = cyl_fn(crd, gh)
                RES.setdefault("ctl", {})["%s %s d2 cad" % (lab, gh)] = d2_cad(crd, gh, zt, "CTL %s (d2) %s trimmed CAD" % (
                    lab, gh), control=True)
                RES["ctl"]["%s %s d2 dep" % (lab, gh)] = d2_dep(Pc, bc, gh, zt, cyl, "CTL %s (d2) %s deposited" % (lab, gh),
                                                                control=True)
            if "f" in clauses:
                f_clause(crd, Pc, Lyc, bc, gh, zt, "CTL %s (f) %s" % (lab, gh), control=True)
            if "c" in clauses:
                g, w = c_cad(crd, gh, skin)
                out("CTL %s (c) %s CAD" % (lab, gh), GAP_LO <= g <= GAP_HI, "end gap %.3f (Z_top %.3f, vertical %.3f)" % (
                    g, zt, bi["top"]["gap_v"]), control=True)
    print("G-BLG-BRACE v3: %d failure(s)" % M.FAILS[0])
    if a.out:
        Path(a.out).write_text("\n".join(M.LINES) + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps(RES, indent=1, default=float))
    sys.exit(1 if M.FAILS[0] else 0)


if __name__ == "__main__":
    main()
