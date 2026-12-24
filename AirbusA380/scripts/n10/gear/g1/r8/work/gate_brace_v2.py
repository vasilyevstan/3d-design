#!/usr/bin/env python3
"""G-BLG-BRACE v2 (lead amendment B13b) on an r8 round; replaces mg_b13 gate-brace (v1, F2 (d) <= 44).

  (a)  [B13] alloy lower-leg volume at X < 182.6, Z > 5.8 outside the retained BTA envelope <= 0.001 mm3
  (b)  white upper X max >= REACH (188.80; 188.40 under fallback 1, env MG_BRACE_REACH)
  (c)  [B13] CAD end gap to the Fuselage-1 skin 0.15-0.23; deposited >= 0.10
  (d1) CAD brace angle from vertical <= 59.0 deg
  (d2) deposited (plate 1, upright uppers): on every brace layer the white footprint's aft-most point (body X, in the
       brace band |Y - Ys| <= 0.66) advances <= 0.21 beyond the layer below, and the bead that makes that point overlaps
       the layer below by >= 0.21 (overlap = bead width - advance); the directed overhang of the brace footprint beyond
       the layer below's footprint is printed alongside (informative)
  (e)  >= 0.35 from the brace to every BL/BR bogie half, table -> hang, every <= 0.5 deg
  (f)  [B13] white bead on the brace line on every layer below the CAD brace top
  (g)  0 support / support-interface extrusion within 0.50 of the brace (bead edge to the CAD brace) on the production
       plate-1 G-code; --sup ROUND (same round re-sliced with auto-support at 30 deg) is read the same way, informative
Controls (must fail): r7/d (= r6/d) (a), (b), (f); --ctl190 (end X 190.60) (d1), (d2); --ctl190s (the same, sliced
with auto-support 30 deg) (g); the deposited end moved 0.30 into the skin (c); the CAD end 0.30 into the skin (c).
usage: gate_brace_v2.py ROUND --ctl R7D --ctl190 CTL190 --ctl190s CTL190S [--sup GSUP] [--out FILE] [--json FILE]
exit 0 = every gate passes and every control fails."""
import argparse
import glob
import json
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mg_b13 as M                          # noqa: E402

sys.path.insert(0, "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N10")
from n10_val_deposit import moves, is_aux, capsule      # noqa: E402

out = M._out
P_BR = dict(Xs=184.875, Ys=13.16, Zg=7.927)
BAND = 0.66
RES = {}


def plate1(rd, P, names):
    """per-bead deposits of the named plate-1 parts ({part: {(z, h): [(w, path)]}}) and every support move on plate 1"""
    with zipfile.ZipFile(Path(rd) / "sliced.3mf") as f:
        raw = f.read("Metadata/plate_1.gcode")
    boxes = {k: np.asarray(P[k]["bbox"])[:, :2] for k in names}
    beads = {k: defaultdict(list) for k in names}
    supp = []
    for i, obj, z, h, role, tool, w, e, pts in moves(raw):
        if b"support" in role.lower():
            supp.append((z, h, w, pts, role.decode(errors="replace")))
            continue
        if is_aux(role):
            continue
        d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        q = (d @ ((pts[1:] + pts[:-1]) / 2)) / d.sum()
        for k, b in boxes.items():
            if np.all(q >= b[0] - .30) and np.all(q <= b[1] + .30):
                beads[k][(z, h)].append((w, pts))
                break
    return beads, supp


def brace_mesh(bi, hand):
    """the round's CAD brace (rod + skin-parallel end cut, before the spigot / Zg trims) as a trimesh in the body frame"""
    import trimesh
    skin = M.Skin()
    br, _ = M.aft_brace(P_BR, skin, root=(bi["root"][0], bi["root"][2]), end_x=bi["end"][0], gap=bi["gap_z"], mode="b13b")
    m = br.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].copy()
    f = np.asarray(m.tri_verts)
    if hand == "L":
        v[:, 1] *= -1
        f = f[:, ::-1]
    return trimesh.Trimesh(v, f, process=True)


def d2_steps(P, beads, gh, bi, zmax):
    """(d2): per layer aft-most body X of the white footprint in the brace band, its bead width, advance and overlap"""
    nm = "%s-leg-upper" % gh
    T = np.asarray(P[nm]["maps"]["fixed"])
    assert np.allclose(T[:3, :3], np.eye(3)), "upright translation map expected"
    ox, oy, oz = T[:3, 3]
    Ys = bi["root"][1] * (1 if gh[1] == "R" else -1)
    band = box(185.0, Ys - BAND, 193.0, Ys + BAND)
    rows = []
    prev = None
    for (z, h) in sorted(beads[nm]):
        Zb = z - h / 2 + oz
        caps = [(w, capsule(np.asarray(p) + [ox, oy], w)) for w, p in beads[nm][(z, h)]]
        allfp = sh.union_all([c for _, c in caps])
        xa, wa = -9e9, None
        for w, c in caps:
            ci = c.intersection(band)
            if not ci.is_empty and ci.bounds[2] > xa:
                xa, wa = ci.bounds[2], w
        fp = allfp.intersection(band)
        if Zb >= bi["root"][2] - 0.6 and Zb <= zmax + 0.12 and wa is not None and prev is not None and xa > 186.30:
            step = xa - prev[0]
            ov = wa - max(step, 0.0)
            # directed overhang of this layer's brace footprint (aft of the leg, X > 186.25) beyond the layer below
            reg = fp.intersection(box(186.25, Ys - BAND, 193.0, Ys + BAND))
            dov = 0.0
            if not reg.is_empty:
                bd = sh.segmentize(reg.boundary, 0.02)
                pts = sh.points(sh.get_coordinates(bd))
                dd = sh.distance(pts, prev[1])
                dov = float(np.max(dd)) if len(dd) else 0.0
            rows.append(dict(z=round(z, 3), Zb=round(Zb, 3), x_aft=round(xa, 4), w=wa, step=round(step, 4),
                             overlap=round(ov, 4), overhang=round(dov, 4)))
        prev = (xa, allfp)
    return rows


def d2_clause(P, beads, gh, bi, zmax, tag, control=False):
    rows = d2_steps(P, beads, gh, bi, zmax)
    if not rows:
        out(tag, False, "no brace layers read", control=control)
        return rows
    ws = max(rows, key=lambda r: r["step"])
    wo = min(rows, key=lambda r: r["overlap"])
    wh = max(rows, key=lambda r: r["overhang"])
    ok = all(r["step"] <= M.STEP_MAX + 1e-9 and r["overlap"] >= M.OVERLAP_MIN - 1e-9 for r in rows)
    out(tag, ok, "%d brace layers (body Z %.3f-%.3f): max aft advance %.4f at Z %.3f (<= %.2f), min overlap %.4f at Z %.3f "
        "(bead w %.2f; >= %.2f); directed overhang max %.4f at Z %.3f (informative)" % (
            len(rows), rows[0]["Zb"], rows[-1]["Zb"], ws["step"], ws["Zb"], M.STEP_MAX, wo["overlap"], wo["Zb"], wo["w"],
            M.OVERLAP_MIN, wh["overhang"], wh["Zb"]), control=control)
    return rows


def g_clause(P, supp, gh, bi, tag, control=False, note=""):
    """support / support-interface moves within 0.50 (bead edge) of the CAD brace"""
    import trimesh
    nm = "%s-leg-upper" % gh
    T = np.asarray(P[nm]["maps"]["fixed"])
    ox, oy, oz = T[:3, 3]
    bm = brace_mesh(bi, gh[1])
    lo, hi = bm.bounds[0] - 1.6, bm.bounds[1] + 1.6
    near, dmin, at, n_box = 0, 9e9, None, 0
    for z, h, w, pts, role in supp:
        p = np.asarray(sh.get_coordinates(sh.segmentize(sh.LineString(pts), 0.10)))
        q = np.c_[p[:, 0] + ox, p[:, 1] + oy, np.full(len(p), z - h / 2 + oz)]
        k = np.all((q >= lo) & (q <= hi), axis=1)
        if not k.any():
            continue
        n_box += 1
        _, dd, _ = trimesh.proximity.closest_point(bm, q[k])
        inside = bm.contains(q[k]) if bm.is_watertight else np.zeros(k.sum(), bool)
        dd = np.where(inside, 0.0, dd) - w / 2
        j = int(np.argmin(dd))
        if dd[j] < dmin:
            dmin, at = float(dd[j]), (role, np.round(q[k][j], 3).tolist())
        if dd[j] <= M.SUPPORT_R:
            near += 1
    out(tag, near == 0, "%d support / interface moves on plate 1, %d near the brace box; %d within %.2f of the brace "
        "(closest %.3f%s)%s" % (len(supp), n_box, near, M.SUPPORT_R, dmin if dmin < 9e8 else float("nan"),
                                (" %s at %s" % at) if at else "", note), control=control)
    return dict(n_supp=len(supp), near=near, dmin=dmin)


def e_clause(rd, P, gh, bi, tag):
    import trimesh
    hand = gh[1]
    pts = M._brace_pts(bi, hand)
    pts = pts[pts[:, 0] > 184.875 + 1.30]
    emin = (9e9, None)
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
                _, dd, _ = trimesh.proximity.closest_point(tm, q)
                k = int(np.argmin(dd))
                if dd[k] - bi["d"] / 2 < emin[0]:
                    emin = (float(dd[k] - bi["d"] / 2), nm, col, round(float(s * math.degrees(th)), 2),
                            pts[k].round(3).tolist())
    out(tag, emin[0] >= 0.35, "min clearance to the bogie halves over table -> hang in %d steps (<= 0.5 deg) %.3f "
        "(%s %s at %.2f deg, brace point %s; >= 0.35)" % ((nsweep,) + emin))
    return emin[0]


def main():
    global out
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--ctl", required=True)
    ap.add_argument("--ctl190", required=True)
    ap.add_argument("--ctl190s", required=True)
    ap.add_argument("--sup", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    rd = Path(a.round)
    P = M.parts(rd)
    skin = M.Skin()
    up = ["BR-leg-upper", "BL-leg-upper"]
    beads, supp = plate1(rd, P, up)
    sha, Ly, _ = M.layers_of(rd, "G1W", up, P)
    for gh in ("BR", "BL"):
        r = RES.setdefault(gh, {})
        nm = "%s-leg-upper" % gh
        bi = P[nm]["info"].get("b_aft_brace")
        va, bb, vl = M.clause_a(rd, gh, P)
        out("G-BLG-BRACE v2 (a) %s" % gh, va <= 0.001, "alloy lower-leg volume at X<182.6, Z>5.8 outside the retained BTA "
            "envelope = %.4f mm3 (<= 0.001; literal box incl. the BTA %.4f)" % (va, vl))
        xm = M.clause_b(rd, gh)
        out("G-BLG-BRACE v2 (b) %s" % gh, xm >= M.REACH_MIN, "white upper X max %.3f (>= %.2f)" % (xm, M.REACH_MIN))
        if bi is None:
            out("G-BLG-BRACE v2 (c-g) %s" % gh, False, "no b_aft_brace in parts.json info")
            continue
        fs = sorted(glob.glob(str(rd / "stl" / "body" / ("%s-leg-upper__*__white.stl" % gh))))
        _, t = M.stl_manifold(fs[0])
        g, w = M.cad_gap(skin, M.brace_region(t, 184.875))
        out("G-BLG-BRACE v2 (c) %s CAD" % gh, 0.15 <= g <= 0.23, "end gap to the Fuselage-1 skin %.3f at %s (0.15-0.23; "
            "end at skin - %.3f, X %.3f Z %.3f)" % (g, np.round(w, 3).tolist(), bi["gap_z"], bi["end"][0], bi["end"][2]))
        out("G-BLG-BRACE v2 (d1) %s CAD" % gh, bi["angle_deg"] <= M.ANGLE_MAX + 1e-9, "angle from vertical %.2f deg (root "
            "(%.3f, %.3f), end (%.3f, %.3f), dx %.3f dz %.3f, length %.3f, CAD step 0.12 tan = %.3f; <= %.1f)" % (
                bi["angle_deg"], bi["root"][0], bi["root"][2], bi["end"][0], bi["end"][2], bi["dx"], bi["dz"],
                math.hypot(bi["dx"], bi["dz"]), 0.12 * math.tan(math.radians(bi["angle_deg"])), M.ANGLE_MAX))
        zmax = M.brace_zmax(rd, gh)
        r["d2"] = d2_clause(P, beads, gh, bi, zmax, "G-BLG-BRACE v2 (d2) %s deposited" % gh)
        r["e"] = e_clause(rd, P, gh, bi, "G-BLG-BRACE v2 (e) %s" % gh)
        n, miss, dep_gap, at = M.dep_brace(P, Ly, gh, bi, skin, zmax)
        out("G-BLG-BRACE v2 (c) %s deposited" % gh, dep_gap >= 0.10, "deposited end gap %.3f at %s (>= 0.10)" % (dep_gap, at))
        out("G-BLG-BRACE v2 (f) %s" % gh, n > 0 and not miss, "white bead on the brace line in %d/%d layers whose slice "
            "plane is below the CAD brace top Z %.3f (missing %s)" % (n - len(miss), n, zmax, miss[:8]))
        r["g"] = g_clause(P, supp, gh, bi, "G-BLG-BRACE v2 (g) %s production plate 1" % gh,
                          note="; production process enable_support 0")
        r.update(a=va, b=xm, c_cad=g, d1=bi["angle_deg"], c_dep=dep_gap, f=(n - len(miss), n), zmax=zmax,
                 end=bi["end"], root=bi["root"], gap=bi["gap_z"])
        # deposited end 0.30 into the skin (kept control of (c))
        _, _, dg, _ = M.dep_brace(P, Ly, gh, bi, skin, zmax, shift=-0.30 * np.asarray(bi["normal"], float) * (
            np.array([1, 1 if gh == "BR" else -1, 1])))
        out("CTL %s deposited end +0.30 into the skin (c)" % gh, dg >= 0.10, "deposited end gap %.3f" % dg, control=True)
    if a.sup:                                   # the same round re-sliced with auto-support 30 deg (informative)
        _gate_out = out

        def out(tag, ok, msg, control=False):   # informative: printed, never counted as a gate or control
            s = "%s: %s -> %s" % (tag, msg, "none generated" if ok else "support generated (informative, not a gate)")
            M.LINES.append(s)
            print(s, flush=True)
        Ps = M.parts(a.sup)
        _, supp_s = plate1(a.sup, Ps, up)
        for gh in ("BR", "BL"):
            bi = Ps["%s-leg-upper" % gh]["info"]["b_aft_brace"]
            RES[gh]["g_sup30"] = g_clause(Ps, supp_s, gh, bi, "INFO G-BLG-BRACE v2 (g) %s auto-support 30 deg re-slice" % gh,
                                          note="; informative, the gear plate does not use auto-support")
        out = _gate_out
    # ---- controls
    Pc = M.parts(a.ctl)
    _, Lyc, _ = M.layers_of(a.ctl, "G1W", up, Pc)
    for gh in ("BR", "BL"):
        va, bb, vl = M.clause_a(a.ctl, gh, Pc)
        out("CTL r7/d (a) %s" % gh, va <= 0.001, "strap volume %.3f mm3 X %.2f-%.2f Z %.2f-%.2f (literal %.3f)" % (
            (va, bb[0], bb[3], bb[2], bb[5], vl) if bb else (va, 0, 0, 0, 0, vl)), control=True)
        xm = M.clause_b(a.ctl, gh)
        out("CTL r7/d (b) %s" % gh, xm >= M.REACH_MIN, "white upper X max %.3f (>= %.2f)" % (xm, M.REACH_MIN), control=True)
        nm = "%s-leg-upper" % gh
        bi = P[nm]["info"]["b_aft_brace"]
        n, miss, _, _ = M.dep_brace(Pc, Lyc, gh, bi, skin, RES[gh]["zmax"])
        out("CTL r7/d (f) %s" % gh, n > 0 and not miss, "white bead on the r8/g brace line in %d/%d layers" % (
            n - len(miss), n), control=True)
    P9 = M.parts(a.ctl190)
    beads9, _ = plate1(a.ctl190, P9, up)
    P9s = M.parts(a.ctl190s)
    _, supp9s = plate1(a.ctl190s, P9s, up)
    for gh in ("BR", "BL"):
        bi9 = P9["%s-leg-upper" % gh]["info"]["b_aft_brace"]
        out("CTL end X 190.60 (d1) %s" % gh, bi9["angle_deg"] <= M.ANGLE_MAX + 1e-9, "angle from vertical %.2f deg "
            "(end (%.3f, %.3f), CAD step %.3f)" % (bi9["angle_deg"], bi9["end"][0], bi9["end"][2],
                                                   0.12 * math.tan(math.radians(bi9["angle_deg"]))), control=True)
        RES[gh]["ctl190_d2"] = d2_clause(P9, beads9, gh, bi9, M.brace_zmax(a.ctl190, gh), "CTL end X 190.60 (d2) %s "
                                         "deposited" % gh, control=True)
        bi9s = P9s["%s-leg-upper" % gh]["info"]["b_aft_brace"]
        RES[gh]["ctl190_g"] = g_clause(P9s, supp9s, gh, bi9s, "CTL end X 190.60 (g) %s auto-support 30 deg" % gh,
                                       control=True)
    p = dict(P_BR)
    br, bi = M.aft_brace(p, skin, gap=M.BRACE_B["gap"] - 0.30)
    g, w = M.cad_gap(skin, np.asarray(br.to_mesh().vert_properties)[:, :3])
    out("CTL end 0.30 into the skin (c)", 0.15 <= g <= 0.23, "CAD end gap %.3f" % g, control=True)
    print("G-BLG-BRACE v2: %d failure(s)" % M.FAILS[0])
    if a.out:
        Path(a.out).write_text("\n".join(M.LINES) + "\n")
    if a.json:
        Path(a.json).write_text(json.dumps(RES, indent=1, default=float))
    sys.exit(1 if M.FAILS[0] else 0)


if __name__ == "__main__":
    main()
