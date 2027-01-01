#!/usr/bin/env python3
"""N15 Amendment 19 (V01, rulings/N15-lead-final.md A19.2-A19.4): CAD gates G-LAND-V and G-TRANSFER with their controls.
usage: a19_v01.py cad NEW REF --log F [--land110 RUN] [--hangtop RUN]
  NEW = the A19 build (gear/run7/run_v01), REF = run_c994. NEW and REF must carry gates_cad.json (gates_cad.py; NEW with the
  A19.3 |v| <= 0.80 sampled F4 reader).
Pinned (ruled) numbers, never read from build.json: LAND_V 0.90, LAND_BASE_Z 4.58, HANG_JOINT_Z 6.02, HANG_TOP W 6.86 / B 6.62,
VO = CHEEK 1.82 + 0.10. Land bounds ub_f / ub_h come from REF build.json (the c994 land polygons, unchanged by A19); NEW's
build.json a19 record must equal the ruled numbers and the REF land bounds, else G-LAND-V FAILs (the A12 lesson).
Zones (builder definition, disclosed): the truck alloy (split_alloy: the leg body removed) between the inner tyre faces,
|v| <= 2.00 (W tyre inner face 2.05, B 2.50; the land cheek plane is 1.82), so the outer wheel discs are not land.
  fore: u < -2.0, z >= 4.60 -> max |v| <= 0.905
  aft:  u >= ub_h[0] - 0.05, z >= 6.04 -> max |v| <= 0.905; aft max z (all z) <= HANG_TOP + 0.005
G-TRANSFER (i) 15 of 19 print STLs SHA-identical to REF; each main-unit alloy: vol(new - ref) <= 0.001, vol(ref - new) <= 15,
  vol((ref - new) - A19 boxes) <= 0.001 (all removal inside the boxes). (ii) F4 angles within +-0.004 of c994 (18.402 / 12.004,
  -4.004, table 17.246 / 10.965), designed land first, over-travel on 'over' and table on 'hang'. (iii) total dmass <= 0.10 g,
  |dCoM truck| <= 0.05 mm (3D, truck alloy + tyres), G-RETURN >= 0.888."""
import sys, json, re, argparse, math
from pathlib import Path
import numpy as np
import manifold3d as md
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import *  # noqa
import gates_cad as G

RULED = dict(land_v=0.90, land_base_z=4.58, hang_joint_z=6.02, hang_top={"W": 6.86, "B": 6.62})
VO = 1.82 + 0.10
ZONE_V = 2.00
C994 = dict(W=dict(hang=18.402, over=-4.004, table=17.246), B=dict(hang=12.004, over=-4.004, table=10.965))
UNITS = ("WR", "WL", "BR", "BL")
RHO = 1.24e-3


def cube(x0, x1, y0, y1, z0, z1): return md.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def bb(m):
    if m.is_empty(): return None
    return m.bounding_box()


def truck_of(run, name, meta):
    parts = G.load(run, name)
    leg, tr = G.split_alloy(parts["alloy"], meta["us"])
    return tr, parts


def land_read(run, ref_build, name):
    meta = ref_build["units"][name]; kind = meta["kind"]
    tr, _ = truck_of(run, name, meta)
    ubh = meta["lands"]["hang"]
    f = bb(tr ^ cube(-60, -2.0, -ZONE_V, ZONE_V, 4.60, 30))
    a = bb(tr ^ cube(ubh[0] - 0.05, 60, -ZONE_V, ZONE_V, 6.04, 30))
    az = bb(tr ^ cube(ubh[0] - 0.05, 60, -ZONE_V, ZONE_V, -5, 30))
    fv = max(abs(f[1]), abs(f[4])) if f else 0.0
    av = max(abs(a[1]), abs(a[4])) if a else 0.0
    top = az[5] if az else None
    ht = RULED["hang_top"][kind]
    return dict(fore_v=fv, aft_v=av, aft_top=top, fore_top=(f[5] if f else None), ok_v=(fv <= 0.905 and av <= 0.905),
                ok_top=(top is not None and top <= ht + 0.005), ht=ht)


def params_ok(new_build, ref_build, name):
    a = new_build["units"][name].get("a19")
    if not a: return False, "no a19 record"
    kind = ref_build["units"][name]["kind"]; lr = ref_build["units"][name]["lands"]
    ok = (abs(a["land_v"] - RULED["land_v"]) < 1e-9 and abs(a["land_base_z"] - RULED["land_base_z"]) < 1e-9 and
          abs(a["hang_joint_z"] - RULED["hang_joint_z"]) < 1e-9 and abs(a["hang_top"] - RULED["hang_top"][kind]) < 1e-9 and
          abs(a["vo"] - VO) < 1e-9 and np.allclose(a["ub_f"], lr["over"], atol=1e-9) and np.allclose(a["ub_h"], lr["hang"], atol=1e-9))
    return ok, "a19 %s" % {k: a[k] for k in ("land_v", "land_base_z", "hang_joint_z", "hang_top")}


def land_gate(label, run, ref_build, new_build=None, emit_gate=True):
    """G-LAND-V on every main unit; returns (all ok, all ok_v, all ok_top, rows)"""
    rows = {}
    for name in UNITS:
        r = land_read(run, ref_build, name)
        pk, pt = params_ok(new_build, ref_build, name) if new_build is not None else (True, "")
        r["params_ok"] = pk; rows[name] = r
        t = "%s: fore (u<-2.0, z>=4.60) max |v| %.3f, aft (u>=%.3f, z>=6.04) max |v| %.3f (<=0.905); aft max z %.3f (<= %.2f + 0.005); fore top %.3f; %s" % (
            label, r["fore_v"], ref_build["units"][name]["lands"]["hang"][0] - 0.05, r["aft_v"], r["aft_top"], r["ht"], r["fore_top"] or -1, pt)
        r["t"] = t
        if emit_gate: gate("G-LAND-V %s" % name, r["ok_v"] and r["ok_top"] and pk, t)
    return (all(r["ok_v"] and r["ok_top"] and r["params_ok"] for r in rows.values()), all(r["ok_v"] for r in rows.values()),
            all(r["ok_top"] for r in rows.values()), rows)


def a19_boxes(ref_build, name):
    meta = ref_build["units"][name]; kind = meta["kind"]
    uf, uh = meta["lands"]["over"], meta["lands"]["hang"]
    bx = md.Manifold()
    for s in (1, -1):
        v0, v1 = sorted([s * RULED["land_v"], s * VO])
        bx += cube(uf[0] - 0.01, uf[2] + 0.01, v0, v1, RULED["land_base_z"], 7.20)
        bx += cube(uh[0] - 0.01, uh[2] + 0.01, v0, v1, RULED["hang_joint_z"], 7.20)
    bx += cube(uh[0] - 0.01, uh[2] + 0.01, -VO, VO, RULED["hang_top"][kind], 7.20)
    return bx.mirror((0, 1, 0)) if meta["hand"] == "L" else bx


def transfer_i(new, ref, ref_build, plant=None):
    P, Q = Path(new) / "stl/print", Path(ref) / "stl/print"
    names = sorted(p.name for p in Q.glob("*.stl"))
    alloy = {"%s__alloy.stl" % n for n in UNITS}
    same, diff_other = [], []
    for n in names:
        if n in alloy: continue
        (same if (P / n).exists() and sha(P / n) == sha(Q / n) else diff_other).append(n)
    rows = {}
    for name in UNITS:
        a = tm2mf(P / ("%s__alloy.stl" % name)); b = tm2mf(Q / ("%s__alloy.stl" % name))
        if plant and name in plant: a = a + plant[name]
        add = (a - b).volume(); rem_m = b - a; rem = rem_m.volume()
        out = (rem_m - a19_boxes(ref_build, name)).volume()
        rows[name] = dict(add=add, rem=rem, out=out, dm=(a.volume() - b.volume()) * RHO)
    ok = (not diff_other and len(same) == len(names) - 4 and all(r["add"] <= 0.001 and r["rem"] <= 15.0 and r["out"] <= 0.001 for r in rows.values()))
    t = "%d/%d non-alloy print STLs SHA-identical to run_c994%s; %s" % (len(same), len(names) - 4, (" DIFF %s" % diff_other) if diff_other else "", "; ".join(
        "%s add %.6f (<=0.001) removed %.3f mm3 (<=15) outside the A19 boxes %.6f (<=0.001)" % (k, v["add"], v["rem"], v["out"]) for k, v in rows.items()))
    return ok, rows, t


def mass_com(run, name, meta):
    tr, parts = truck_of(run, name, meta)
    t = tr + parts["charcoal"]
    m = mf2tm(t)
    return float(abs(t.volume()) * RHO), np.asarray(m.center_mass)


def cad(a):
    LOGF[0] = a.log; open(a.log, "w").close()
    new, ref = Path(a.new), Path(a.ref)
    nb = json.loads((new / "build.json").read_text()); rb = json.loads((ref / "build.json").read_text())
    info("a19_v01.py sha256 %s; gates_cad.py %s; upright_a380.py %s; NEW %s; REF %s" % (
        sha(__file__)[:12], sha(G.__file__)[:12], sha(Path(__file__).parent / "upright_a380.py")[:12], new, ref))
    info("G-LAND-V zones (builder definition): truck alloy between the inner tyre faces |v| <= %.2f; fore u < -2.0 z >= 4.60; aft u >= ub_h[0]-0.05 z >= 6.04; ruled numbers pinned %s" % (ZONE_V, RULED))
    ok_l, _, _, rows_new = land_gate("A19 build", new, rb, nb)
    # ---- G-TRANSFER
    ok1, r1, t1 = transfer_i(new, ref, rb)
    gn = json.loads((new / "gates_cad.json").read_text())["res"]
    lines, ok2 = [], True
    for name in UNITS:
        kind = name[0]; st = gn[name]["stops"]
        hd, hc, ov, th = st["hang_dep"][0], st["hang_cad"][0], st["over_tab"][0], st["tab_hang"][0]
        exp = C994[kind]
        first = all(st["hang_any_" + t] is not None and abs(st["hang_any_" + t] - st["hang_" + t][0]) < 1e-9 for t in ("dep", "cad"))
        okn = (abs(hd - exp["hang"]) <= 0.004 + 1e-9 and abs(hc - exp["hang"]) <= 0.004 + 1e-9 and abs(ov - exp["over"]) <= 0.004 + 1e-9
               and abs(th - exp["table"]) <= 0.004 + 1e-9 and first and gn[name]["G-HANG"]["ok"] and gn[name]["G-OVER"]["ok"] and gn[name]["G-TABLE-CLEAR"]["ok"])
        ok2 &= okn
        lines.append("%s hang %.3f/%.3f (c994 %.3f) over %.3f (%.3f) table %.3f (%.3f) designed-land-first %s v set %s" % (
            name, hd, hc, exp["hang"], ov, exp["over"], th, exp["table"], first, st.get("v_set")))
    gr = json.loads((ref / "gates_cad.json").read_text())["res"]
    dm_tot, coms, rets, ok3 = 0.0, [], [], True
    for name in UNITS:
        meta = rb["units"][name]
        mn, cn = mass_com(new, name, meta); mr, cr = mass_com(ref, name, meta)
        dm_tot += mn - mr; dc = float(np.linalg.norm(cn - cr))
        lev = float(re.search(r"gravity lever min (-?[\d.]+)", gn[name]["G-RETURN"]["t"]).group(1))
        levr = float(re.search(r"gravity lever min (-?[\d.]+)", gr[name]["G-RETURN"]["t"]).group(1))
        coms.append("%s dCoM %.4f (du %+.4f dv %+.4f dz %+.4f) G-RETURN %.3f (c994 %.3f)" % (name, dc, *(cn - cr), lev, levr))
        ok3 &= dc <= 0.05 and lev >= 0.888
    ok3 &= abs(dm_tot) <= 0.10
    gate("G-TRANSFER(i)", ok1, t1)
    gate("G-TRANSFER(ii)", ok2, "F4 angles vs c994 (+-0.004; sampled reader, v set -0.80..+0.80): " + "; ".join(lines))
    gate("G-TRANSFER(iii)", ok3, "total truck dmass %+.4f g (<=0.10); %s (dCoM <= 0.05 mm, G-RETURN >= 0.888)" % (dm_tot, "; ".join(coms)))
    gate("G-TRANSFER", ok1 and ok2 and ok3, "(i) %s (ii) %s (iii) %s -> stand chain results (S-STAND, G-LIFT CAD, world, tail-strike, seat_mains) %s from run_c994" % (
        ok1, ok2, ok3, "CARRY OVER" if ok1 and ok2 and ok3 else "do NOT carry over"))
    # ---- sampled-reader regression on c994 (INFO): the A19.3 reader reproduces the ruled c994 angles
    rr = {}
    for name in ("WR", "BR"):
        meta = rb["units"][name]; tr, _ = truck_of(ref, name, meta)
        res = {name: {}}; G.stops_gates(meta, res, name, gr[name]["mass"], truck_al=tr); st = res[name]["stops"]
        rr[name] = (st["hang_dep"][0], st["over_tab"][0], st["tab_hang"][0])
    info("A19.3 sampled F4 reader on run_c994 (regression): %s (ruled c994 W 18.402/-4.004/17.246, B 12.004/-4.004/10.965)" % {k: tuple(round(x, 3) for x in v) for k, v in rr.items()})
    # ---- controls
    _, okv, okt, rows = land_gate("run_c994", ref, rb, None, emit_gate=False)
    ctl("C-LAND-C994 (CAD)", okv and okt, "G-LAND-V on run_c994: " + " | ".join("%s |v| fore %.3f aft %.3f, aft top %.3f" % (k, v["fore_v"], v["aft_v"], v["aft_top"]) for k, v in rows.items()))
    if a.land110:
        lb = json.loads((Path(a.land110) / "build.json").read_text())
        okc, okv, okt, rows = land_gate("--land-v 1.10", a.land110, rb, None, emit_gate=False)
        ctl("C-LAND-110", okv and okt, "G-LAND-V (geometry clauses) on the --land-v 1.10 build: " + " | ".join(
            "%s |v| fore %.3f aft %.3f, aft top %.3f" % (k, v["fore_v"], v["aft_v"], v["aft_top"]) for k, v in rows.items()))
    if a.hangtop:
        okc, okv, okt, rows = land_gate("--hang-top 7.00", a.hangtop, rb, None, emit_gate=False)
        ctl("C-HANG-TOP", okt, "G-LAND-V top clause on the --hang-top-w 7.00 --hang-top-b 7.00 build: " + " | ".join(
            "%s aft top %.3f (<= %.2f + 0.005); |v| fore %.3f aft %.3f" % (k, v["aft_top"], v["ht"], v["fore_v"], v["aft_v"]) for k, v in rows.items()))
    # C-TRANSFER-BUMP: a 0.10 cube on the W beam underside (z 1.56-1.66), outside the c994 truck, planted on the A19 WR alloy
    u0 = -5.00
    bump = cube(u0, u0 + 0.10, -0.05, 0.05, 1.66 - 0.10, 1.66)
    okb, rb_, tb = transfer_i(new, ref, rb, plant={"WR": bump})
    inter = (tm2mf(Path(ref) / "stl/print/WR__alloy.stl") ^ bump).volume()
    ctl("C-TRANSFER-BUMP", okb, "0.10 cube at u %.2f..%.2f v +-0.05 z 1.56-1.66 on the WR beam underside (overlap with c994 WR alloy %.6f mm3) -> G-TRANSFER(i): %s" % (
        u0, u0 + 0.10, inter, tb))
    info("C-TRANSFER-BUMP WR add reads %.9f mm3 against the <= 0.001 clause (margin %+.1f %%)" % (rb_["WR"]["add"], 100 * (rb_["WR"]["add"] / 0.001 - 1)))
    if a.bump_b:
        s_ = a.bump_b
        bump2 = cube(u0, u0 + s_, -s_ / 2, s_ / 2, 1.66 - s_, 1.66)
        okb2, rb2, tb2 = transfer_i(new, ref, rb, plant={"WR": bump2})
        ctl("C-TRANSFER-BUMP-%.2f" % s_, okb2, "companion (builder, disclosed): %.2f cube at the same site -> add %.6f mm3 -> G-TRANSFER(i): %s" % (s_, rb2["WR"]["add"], tb2[:200]))


# ======================================================================================================== G-G1-LOCAL
# A19.3: every G1 road outside the land zones (dilated 0.50 in u and v, z >= 4.25) matches lay_c with H <= 0.002 (the A6
# reader: point-sampled two-way Hausdorff, samples every <= 0.05 incl. both ends, nearest same-course centreline of any role
# in the other stream). Land zones (builder definition, disclosed): per main unit the c994 land footprints, fore u ub_f[0]..ub_f[2]
# and hang u ub_h[0]..ub_h[2], |v| <= CHEEK 1.82 (the c994 land width), dilated 0.50 in u and v; z >= 4.25 (a course holds
# z >= 4.25 when ztop > 4.25). A road is "in the zone" when it touches a zone box on such a course (the A6 mask convention:
# a road is masked when it touches a box whose Z range holds the course). Every extruding road counts (model, prime tower,
# custom purge), i.e. nothing is exempt besides the zones.
CHEEK_V = 1.82
ZDIL = 0.50
H_LIM = 0.002


def g1_roads(p):
    import paths_gear as PG
    R = PG.load_stream(p)
    m = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0) & (R["E"] > 0)
    return R, m


def zone_boxes(lay, ref_build, dil=ZDIL):
    """plate-frame (x0, y0, x1, y1) boxes of the dilated land zones of the 4 main units"""
    U = {u["unit"]: u for u in json.loads((Path(lay) / "layout.json").read_text())["units"]}
    out = []
    for name in UNITS:
        T = np.asarray(U[name]["vols"][0]["translate"]); ln = ref_build["units"][name]["lands"]
        for k in ("over", "hang"):
            ub = ln[k]
            out.append((name, k, (ub[0] - dil + T[0], -CHEEK_V - dil + T[1], ub[2] + dil + T[0], CHEEK_V + dil + T[1])))
    return out


def in_zone_mask(R, m, boxes, zmin=4.25):
    import shapely as sh
    idx = np.where(m & (R["ztop"] > zmin + 1e-9))[0]
    hit = np.zeros(len(R["x0"]), bool)
    if not len(idx): return hit
    ls = sh.linestrings(np.stack([np.c_[R["x0"][idx], R["y0"][idx]], np.c_[R["x1"][idx], R["y1"][idx]]], 1))
    for _, _, b in boxes:
        hit[idx[sh.intersects(ls, sh.box(*b))]] = True
    return hit


def samp05(x0, y0, x1, y1):
    L = np.hypot(x1 - x0, y1 - y0)
    n = np.maximum(2, np.ceil(L / 0.05).astype(np.int64) + 1)
    own = np.repeat(np.arange(len(x0)), n); st = np.cumsum(n) - n
    t = (np.arange(int(n.sum())) - np.repeat(st, n)) / np.repeat(n - 1, n)
    return own, np.c_[x0[own] + t * (x1[own] - x0[own]), y0[own] + t * (y1[own] - y0[own])]


def hdir_course(RA, iA, RB, iB):
    """per-road directed point-sampled Hausdorff of roads iA (stream A) to all roads iB of the same course (stream B)"""
    import shapely as sh
    from shapely import STRtree
    if not len(iA): return np.zeros(0)
    if not len(iB): return np.full(len(iA), 1e9)
    tr = STRtree(sh.linestrings(np.stack([np.c_[RB["x0"][iB], RB["y0"][iB]], np.c_[RB["x1"][iB], RB["y1"][iB]]], 1)))
    own, Pp = samp05(RA["x0"][iA], RA["y0"][iA], RA["x1"][iA], RA["y1"][iA])
    ii, d = tr.query_nearest(sh.points(Pp), return_distance=True, all_matches=False)
    dd = np.full(len(Pp), 1e9); dd[ii[0]] = d
    h = np.zeros(len(iA)); np.maximum.at(h, own, dd)
    return h


def local_read(RA, mA, RB, mB, boxes):
    """two-way read outside the zones; returns dict"""
    zA, zB = np.round(RA["ztop"], 4), np.round(RB["ztop"], 4)
    inA, inB = in_zone_mask(RA, mA, boxes), in_zone_mask(RB, mB, boxes)
    over, hmax, n_out, n_in, exact_diff = [], 0.0, [0, 0], [int((mA & inA).sum()), int((mB & inB).sum())], [0, 0]
    courses = sorted(set(zA[mA]) | set(zB[mB]))
    for z in courses:
        a_all = np.where(mA & (zA == z))[0]; b_all = np.where(mB & (zB == z))[0]
        for side, (RX, xi, xin, RY, yi) in enumerate(((RA, a_all, inA, RB, b_all), (RB, b_all, inB, RA, a_all))):
            xo = xi[~xin[xi]]
            n_out[side] += len(xo)
            h = hdir_course(RX, xo, RY, yi)
            if len(h): hmax = max(hmax, float(h.max()))
            for j in np.where(h > H_LIM)[0]:
                r = xo[j]
                over.append(("A->B" if side == 0 else "B->A", float(z), RX["feats"][RX["feat"][r]], int(RX["obj"][r]), int(RX["tool"][r]),
                             round(float(RX["x0"][r]), 3), round(float(RX["y0"][r]), 3), round(float(h[j]), 4), int(RX["line"][r])))
            # INFO: exact road tuples (x0 y0 x1 y1 E tool) outside the zone not found identically in the other stream
            key = lambda R_, ii: set(zip(*(np.round(R_[k][ii], 5) for k in ("x0", "y0", "x1", "y1", "E")), R_["tool"][ii]))
            ky = key(RY, yi)
            exact_diff[side] += sum(1 for t in zip(*(np.round(RX[k][xo], 5) for k in ("x0", "y0", "x1", "y1", "E")), RX["tool"][xo]) if t not in ky)
    return dict(over=over, hmax=hmax, n_out=n_out, n_in=n_in, courses=len(courses), exact_diff=exact_diff,
                ca=len(set(zA[mA])), cb=len(set(zB[mB])))


def seam_read(RA, mA, RB, mB):
    ow = RA["feats"].index("Outer wall")
    def starts(R, m, o, z, t):
        i = np.where(m & (R["obj"] == o) & (np.round(R["ztop"], 4) == z) & (R["feat"] == ow) & (R["tool"] == t))[0]
        out, pe = set(), None
        for k in i:
            st = (round(float(R["x0"][k]), 3), round(float(R["y0"][k]), 3))
            if pe is None or math.hypot(st[0] - pe[0], st[1] - pe[1]) > 1e-3: out.add(st)
            pe = (float(R["x1"][k]), float(R["y1"][k]))
        return out
    res = {}
    zs = sorted(set(np.round(RA["ztop"][mA], 4)) & set(np.round(RB["ztop"][mB], 4)))
    for o in sorted(set(RA["obj"][mA]) - {0}):
        nd = nt = 0
        for z in [z for z in zs if z <= 4.25]:
            for t in (0, 1, 2):
                a_, b_ = starts(RA, mA, o, z, t), starts(RB, mB, o, z, t)
                if a_ or b_:
                    nt += 1; nd += a_ != b_
        res[RA["names"].get(o)] = "%d/%d course-tool loops with moved starts" % (nd, nt)
    return res


def local(a):
    LOGF[0] = a.log; open(a.log, "w").close()
    rb = json.loads((Path(a.ref_run) / "build.json").read_text())
    ga, gb = Path(a.new_lay) / "G1/G1.gcode.3mf", Path(a.ref_lay) / "G1/G1.gcode.3mf"
    info("a19_v01.py local sha256 %s; NEW %s (%s) REF %s (%s)" % (sha(__file__)[:12], ga, sha(ga)[:8], gb, sha(gb)[:8]))
    boxes = zone_boxes(a.new_lay, rb)
    info("G-G1-LOCAL zones (builder definition): c994 land footprints u ub_f / ub_h, |v| <= %.2f, dilated %.2f in u and v, courses ztop > 4.25; "
         "a road touching a zone box is in the zone (A6 mask convention); every extruding road counts. Plate-frame boxes: %s" % (
             CHEEK_V, ZDIL, "; ".join("%s %s x %.3f..%.3f y %.3f..%.3f" % (n, k, b[0], b[2], b[1], b[3]) for n, k, b in boxes)))
    RA, mA = g1_roads(ga); RB, mB = g1_roads(gb)
    r = local_read(RA, mA, RB, mB, boxes)
    t = ("two-way point-sampled H outside the zones: max %.4f (<= %.3f), roads over %d; roads read A->B %d / B->A %d; in-zone roads %d / %d; "
         "courses %d / %d (union %d); INFO exact (x0 y0 x1 y1 E tool) road tuples outside the zones not in the other stream %d / %d" % (
             r["hmax"], H_LIM, len(r["over"]), r["n_out"][0], r["n_out"][1], r["n_in"][0], r["n_in"][1], r["ca"], r["cb"], r["courses"], r["exact_diff"][0], r["exact_diff"][1]))
    ok = not r["over"] and r["ca"] == r["cb"]
    gate("G-G1-LOCAL", ok, t)
    for row in r["over"][:40]: info("G-G1-LOCAL over: %s" % (row,))
    if len(r["over"]) > 40: info("G-G1-LOCAL over: ... %d more" % (len(r["over"]) - 40))
    if ok: info("G-G1-LOCAL PASS -> every deposited G1 gate outside the zones carries over from lay_c (A19.3)")
    # S-G1-SELF: lay_c against itself reads 0
    rs = local_read(RB, mB, RB, mB, boxes)
    ctl_ok = rs["hmax"] <= 1e-9 and not rs["over"]
    emit("SANITY S-G1-SELF %s: lay_c vs lay_c max H %.3g (<= 1e-9), over %d" % ("PASS" if ctl_ok else "FAIL", rs["hmax"], len(rs["over"])))
    # cause read (INFO): wall-loop starts (seams) per object, courses outside the zone height (ztop <= 4.25) where they differ
    from collections import Counter
    info("G-G1-LOCAL over-roads by object %s, by role %s, by tool %s, course z %.2f..%.2f" % (
        dict(Counter(RA["names"].get(o[3]) for o in r["over"])), dict(Counter(o[2] for o in r["over"])), dict(Counter(o[4] for o in r["over"])),
        min([o[1] for o in r["over"]] or [0]), max([o[1] for o in r["over"]] or [0])))
    info("G-G1-LOCAL seam read (courses ztop <= 4.25, Outer wall loop starts per object and tool): %s" % seam_read(RA, mA, RB, mB))
    # C-G1-LOCAL: on lay_c, one Outer wall road at z 2.00 moved 0.010 in u (= plate x); the most v-directed one of unit WR
    zB = np.round(RB["ztop"], 4)
    ow = [i for i, f in enumerate(RB["feats"]) if f == "Outer wall"]
    import paths_gear as PG
    kWR = PG.obj_of(RB, 1)
    cand = np.where(mB & (zB == 2.0) & np.isin(RB["feat"], ow) & (RB["obj"] == kWR))[0]
    L = np.hypot(RB["x1"][cand] - RB["x0"][cand], RB["y1"][cand] - RB["y0"][cand])
    sc = np.abs(RB["y1"][cand] - RB["y0"][cand]) * (L >= 0.3)
    j = cand[int(np.argmax(sc))]
    RP = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in RB.items()}
    RP["x0"][j] += 0.010; RP["x1"][j] += 0.010
    rc = local_read(RP, mB, RB, mB, boxes)
    ctl("C-G1-LOCAL", not rc["over"] and rc["ca"] == rc["cb"],
        "lay_c with one WR Outer wall road at z 2.00 (line %d, (%.3f, %.3f)->(%.3f, %.3f), L %.3f) moved +0.010 in u -> max H %.4f (<= %.3f), roads over %d" % (
            int(RB["line"][j]), RB["x0"][j], RB["y0"][j], RB["x1"][j], RB["y1"][j], float(np.hypot(RB["x1"][j] - RB["x0"][j], RB["y1"][j] - RB["y0"][j])),
            rc["hmax"], H_LIM, len(rc["over"])))


# ====================================================================================================== G-LAND-V-DEP
# A19.3: alloy roads of the truck in the G-LAND-V zones (courses ztop >= 4.70 fore / >= 6.14 aft): max(|v_c| + w/2) <= 0.95,
# and no truck alloy road above HANG_TOP + 0.06 in the aft zone. Zones as the CAD gate (u < -2.0 fore, u >= ub_h[0] - 0.05 aft,
# |v| <= 2.00). Truck vs leg (both alloy, one tool): each road sample is assigned to the nearer of the CAD truck-alloy and
# leg sections at the course mid-height (split_alloy; print frame = plate - T). Only truck samples are judged; leg samples
# in the zone are counted (INFO).
def dep_read(lay, run, ref_build, label):
    import paths_gear as PG
    import shapely as sh
    R, m = g1_roads(Path(lay) / "G1/G1.gcode.3mf")
    U = {u["unit"]: u for u in json.loads((Path(lay) / "layout.json").read_text())["units"]}
    rbuild = json.loads((Path(run) / "build.json").read_text())
    z = np.round(R["ztop"], 4); rows = {}
    for name in UNITS:
        meta = ref_build["units"][name]; kind = meta["kind"]; ht = RULED["hang_top"][kind]
        T = np.asarray(U[name]["vols"][0]["translate"]); k = PG.obj_of(R, U[name]["index"])
        parts = G.load(run, name); leg, tr = G.split_alloy(parts["alloy"], rbuild["units"][name]["us"])
        ubh0 = meta["lands"]["hang"][0] - 0.05
        mm = m & (R["obj"] == k) & (R["tool"] == 2) & (z >= 4.70 - 1e-6)
        best = dict(fore=(0.0, None), aft=(0.0, None)); aft_top = None; nleg = 0; ntr = 0; seccache = {}
        for i in np.where(mm)[0]:
            zc = float(z[i]); h = float(R["h"][i]); zm = zc - h / 2
            if zm not in seccache: seccache[zm] = (section(tr, zm), section(leg, zm))
            st, sl = seccache[zm]
            own, Pp = samp05(R["x0"][i:i + 1], R["y0"][i:i + 1], R["x1"][i:i + 1], R["y1"][i:i + 1])
            Pp = Pp - T[:2]; u, v = Pp[:, 0], Pp[:, 1]
            fz = (u < -2.0) & (np.abs(v) <= ZONE_V) & (zc >= 4.70 - 1e-6)
            az = (u >= ubh0) & (np.abs(v) <= ZONE_V)
            sel = fz | az
            if not sel.any(): continue
            pts = sh.points(Pp[sel])
            dt = sh.distance(st, pts) if not st.is_empty else np.full(sel.sum(), 1e9)
            dl = sh.distance(sl, pts) if not sl.is_empty else np.full(sel.sum(), 1e9)
            ist = dt <= dl
            nleg += int((~ist).sum()); ntr += int(ist.sum())
            w2 = float(R["w"][i]) / 2
            for lab, zmask in (("fore", fz[sel] & ist), ("aft", az[sel] & ist & (zc >= 6.14 - 1e-6))):
                if zmask.any():
                    vv = float(np.abs(v[sel][zmask]).max()) + w2
                    if vv > best[lab][0]: best[lab] = (vv, (zc, int(R["line"][i]), round(w2 * 2, 3)))
            if (az[sel] & ist).any(): aft_top = zc if aft_top is None else max(aft_top, zc)
        okv = best["fore"][0] <= 0.95 + 1e-9 and best["aft"][0] <= 0.95 + 1e-9
        okt = aft_top is not None and aft_top <= ht + 0.06 + 1e-6
        rows[name] = dict(fore=best["fore"], aft=best["aft"], aft_top=aft_top, ht=ht, okv=okv, okt=okt, nleg=nleg, ntr=ntr,
                          t="%s: fore max(|v_c|+w/2) %.3f at %s, aft %.3f at %s (<= 0.95); aft truck-alloy top course %.2f (<= %.2f + 0.06); samples truck %d / leg %d" % (
                              label, best["fore"][0], best["fore"][1], best["aft"][0], best["aft"][1], aft_top if aft_top is not None else -1, ht, ntr, nleg))
    return rows


def dep(a):
    LOGF[0] = a.log; open(a.log, "w").close()
    rb = json.loads((Path(a.ref_run) / "build.json").read_text())
    info("a19_v01.py dep sha256 %s; G-LAND-V-DEP on %s (%s) with CAD %s; C-LAND-C994 (dep) on %s / %s" % (
        sha(__file__)[:12], a.new_lay, sha(Path(a.new_lay) / "G1/G1.gcode.3mf")[:8], a.new_run, a.ref_lay, a.ref_run))
    rows = dep_read(a.new_lay, a.new_run, rb, "A19 G1")
    for n, r in rows.items(): gate("G-LAND-V-DEP %s" % n, r["okv"] and r["okt"], r["t"])
    rc = dep_read(a.ref_lay, a.ref_run, rb, "lay_c")
    ctl("C-LAND-C994 (dep)", all(r["okv"] and r["okt"] for r in rc.values()), "G-LAND-V-DEP on lay_c / run_c994: " + " | ".join(r["t"] for r in rc.values()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
    c = sp.add_parser("cad"); c.add_argument("new"); c.add_argument("ref"); c.add_argument("--log", required=True)
    c.add_argument("--land110"); c.add_argument("--hangtop"); c.add_argument("--bump-b", type=float, default=None)
    l_ = sp.add_parser("local"); l_.add_argument("new_lay"); l_.add_argument("ref_lay"); l_.add_argument("ref_run"); l_.add_argument("--log", required=True)
    d_ = sp.add_parser("dep"); d_.add_argument("new_lay"); d_.add_argument("new_run"); d_.add_argument("ref_lay"); d_.add_argument("ref_run")
    d_.add_argument("--log", required=True)
    a = ap.parse_args()
    if a.cmd == "cad": cad(a)
    elif a.cmd == "local": local(a)
    elif a.cmd == "dep": dep(a)
