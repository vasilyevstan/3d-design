#!/usr/bin/env python3
"""N15 deposited gear gates (F1 on G1 and PJ-A15, F7 G-COLOUR / G-IDENT / G-RIM). Part of paths_a380.py.
The deposit of each unit is rebuilt from its G-code roads: per course and tool, the union of road capsules (actual E-derived
width) extruded over the course height [ztop - h, ztop] (+-0.0005 so adjacent courses fuse), then translated back to the
print frame of upright_a380.py. The CAD gate functions of gates_cad.py then run unchanged on these deposited solids.
usage: paths_gear.py LAYOUT_DIR RUN [--controls]      (LAYOUT_DIR = layout_a380.py output with G1/ and PJ-A15/ sliced)"""
import sys, re, json, math, hashlib, subprocess, argparse
from pathlib import Path
import numpy as np
import manifold3d as md
import shapely as sh
from shapely.geometry import Polygon, Point, LineString, box
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
import c30paths as P                     # noqa: E402  (747 road reader, read-only use)
import gates_cad as G                    # noqa: E402
from common_a380 import *                # noqa: E402,F401

UNITS = ("WR", "WL", "BR", "BL", "N")
TOOLC = {0: "white", 1: "charcoal", 2: "alloy"}
EPS = 0.0005
HERE = Path(__file__).resolve().parent
PY = str(RR / "n13/gear/venv/bin/python")


def load_stream(p):
    R = P.load(p)
    extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    R["model"] = ~P.feat_mask(R, P.SKIP_TEST) & extr
    R["sha"] = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return R


def obj_of(R, k):
    ids = [i for i, n in R["names"].items() if n == "assemble_%d" % k]
    return ids[0] if ids else -1


def course_solid(R, m, tool_override=None):
    """deposited solid of the roads m, per tool: {colour: Manifold}"""
    z = np.round(R["ztop"], 4)
    out = {}
    tools = R["tool"] if tool_override is None else tool_override
    for t in np.unique(tools[m]):
        pr = []
        for zc in np.unique(z[m & (tools == t)]):
            mm = m & (tools == t) & (z == zc)
            poly = P.capsule_union(R, mm)
            if poly.is_empty: continue
            h = float(np.median(R["h"][mm]))
            pr.append(prism_xy(poly, zc - h - EPS, zc + EPS))
        out[TOOLC[int(t)]] = md.Manifold.batch_boolean(pr, md.OpType.Add) if pr else md.Manifold()
    return out


def deposit(R, k, T, stock_box, mono=False):
    """unit k deposit in its print frame; charcoal split into tyres and stock by the CAD stock box (+0.10)"""
    m = R["model"] & (R["obj"] == obj_of(R, k))
    sol = course_solid(R, m)
    sol = {c: s.translate(tuple(-np.asarray(T))) for c, s in sol.items()}
    if stock_box is not None:
        lo, hi = np.asarray(stock_box[0]) - 0.10, np.asarray(stock_box[1]) + 0.10
        bx = md.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))
        key = "white" if mono else "charcoal"
        sol["stock"] = sol[key] ^ bx
        sol[key] = sol[key] - bx
    for c in ("white", "alloy", "charcoal"):
        sol.setdefault(c, md.Manifold())
    return sol


def mono_split(sol, cad, us=None):
    """PJ-A15 (one tool): split the white deposit into the CAD colour zones (zone = CAD colour solid grown 0.30) so the
    joint gates see leg / truck / tyres; the split never adds material"""
    w = sol["white"]; out = dict(stock=sol.get("stock", md.Manifold()))
    zal = cad["alloy"]; zch = cad["charcoal"]
    grow = lambda m_: md.Manifold.batch_boolean([m_] + [m_.translate((dx, dy, dz)) for dx, dy, dz in
                                                        [(.15, 0, 0), (-.15, 0, 0), (0, .15, 0), (0, -.15, 0), (0, 0, .12), (0, 0, -.12)]], md.OpType.Add)
    if us is None or len(bodies(w)) < 2:     # nose, or a fused leg+truck deposit: zone split (a fused joint reads 0 air)
        out["alloy"] = w ^ grow(zal)
        out["charcoal"] = (w - out["alloy"]) ^ grow(zch)
        out["white"] = w - out["alloy"] - out["charcoal"]
        return out
    # N15 run4 reader fix (disclosed): the leg / truck split follows the deposit's own bodies. The leg is the deposited
    # body that holds the slider probe (us, 0, 7.0); every other body is truck. Colour zones only label inside a body, so
    # a truck sliver outside the grown zones can no longer be counted as leg white (the 0.000 PJ G-SWING artefact).
    probe = md.Manifold.cube((0.1, 0.1, 0.1), True).translate((us, 0, 7.0))
    bs = bodies(w)
    Lb = [b for b in bs if (b ^ probe).volume() > 1e-6]
    Lb = Lb[0] if Lb else md.Manifold()
    Tb = md.Manifold()
    for b in bs:
        if (b ^ probe).volume() <= 1e-6: Tb += b
    la = [b for b in bodies(Lb ^ grow(zal)) if (b ^ probe).volume() > 1e-6]
    la = la[0] if la else md.Manifold()
    out["white"] = Lb - la
    out["charcoal"] = Tb ^ grow(zch)
    out["alloy"] = la + (Tb - out["charcoal"])
    return out


# ----------------------------------------------------------------------------------------------------- G-STOCK
def stock_gate(sol, meta, res, name):
    other = sol["white"] + sol["alloy"] + sol["charcoal"]
    st = sol["stock"]
    if st.is_empty():
        res[name]["G-STOCK"] = dict(ok=False, t="no stock deposit"); return
    rest = st.min_gap(other, 1.0)
    bb = other.bounding_box(); sb = st.bounding_box()
    L = sb[3] - bb[0] + 0.2
    worst, at = 9.0, 0.0
    for d in np.arange(0.0, L + 1e-9, 0.05):
        g_ = st.translate((-float(d), 0, 0)).min_gap(other, 1.0)
        if g_ < worst: worst, at = g_, d
    res[name]["G-STOCK"] = dict(ok=worst >= 0.170 and rest >= 0.120, t="pull -u over %.2f in 0.05 steps: min deposited clearance %.3f at %.2f (>=0.170); at rest air %.3f (>=0.120; no break faces declared)" % (
        L, worst, at, rest))


# ----------------------------------------------------------------------------------------------------- G-PIN
def pin_gate(R, k, T, res, name, prior_offset=1):
    """lowest pin course: every alloy road that crosses the open slot (|v| < 1.04, |u| <= 0.74) bites >= 0.030 into the
    course immediately below (prior_offset=1; the control uses 2 = backing two courses old) over a contiguous >= 0.40 at
    each end; plus every unbacked run of the unit (C30 reader) is an anchored Bridge <= 12.60 or a held end tip"""
    o = obj_of(R, k); z = np.round(R["ztop"], 4)
    mu = R["model"] & (R["obj"] == o)
    courses = np.unique(z[mu])
    u = lambda i: 0.5 * (R["x0"][i] + R["x1"][i]) - T[0]
    sel = []
    for zc in courses:
        if zc < G.ZP - 0.80 or zc > G.ZP: continue
        idx = np.where(mu & (z == zc) & (R["tool"] == 2))[0]
        cross = [i for i in idx if abs(u(i)) <= 0.74 and min(R["y0"][i], R["y1"][i]) - T[1] < -1.04 and max(R["y0"][i], R["y1"][i]) - T[1] > 1.04]
        if cross: sel = cross; zpin = zc; break
    if not sel:
        res[name]["G-PIN"] = dict(ok=False, t="no road crosses the slot at the pin"); return
    ci = int(np.where(courses == zpin)[0][0]); zp = courses[ci - prior_offset]
    back = P.capsule_union(R, mu & (z == zp))
    feet = []
    for i in sel:
        a = np.array([R["x0"][i], R["y0"][i]]); b = np.array([R["x1"][i], R["y1"][i]]); w = R["w"][i]
        n = int(math.ceil(np.linalg.norm(b - a) / 0.005)) + 1
        s = np.linspace(0, 1, n)[:, None]; pts = a + s * (b - a)
        ok = np.asarray(sh.distance(back, sh.points(pts))) <= w / 2 - 0.030 + 1e-9
        step = np.linalg.norm(b - a) / (n - 1)
        v = pts[:, 1] - T[1]
        for side in (1, -1):
            k_ = (side * v) >= 1.04
            # contiguous backed length on this end, adjacent to the slot edge
            run = 0.0; best = 0.0
            for flag in ok[k_][::side] if side == 1 else ok[k_][::-1][::-1]:
                run = run + step if flag else 0.0; best = max(best, run)
            feet.append(best)
    minfoot = min(feet)
    # bridge rule on every unbacked run of the unit
    runs = P.unbacked_runs(R, mu)
    bad = [r for r in runs if not r.get("end_tip") and not (r["anchored_both"] and r["run"] <= 12.60 and r["feat"] == "Bridge")]
    res[name]["G-PIN"] = dict(ok=minfoot >= 0.40 and not bad, minfoot=minfoot, t="pin course z %.2f (prior %.2f): %d crossing roads, min contiguous foot with >=0.030 bite %.3f (>=0.40); unit unbacked runs %d, non-conforming %d%s" % (
        zpin, zp, len(sel), minfoot, len(runs), len(bad), (" e.g. " + "; ".join("z %.2f %s run %.3f anchored %s" % (r["z"], r["feat"], r["run"], r["anchored_both"]) for r in bad[:4])) if bad else ""))


# ----------------------------------------------------------------------------------------------------- G-COLOUR
def colour_gate(R, k, T, cad, res, name, seam=0.25):
    o = obj_of(R, k); z = np.round(R["ztop"], 4)
    mu = R["model"] & (R["obj"] == o)
    want = dict(white=0, charcoal=1, alloy=2, stock=1)
    vol = {c: [0.0, 0.0] for c in want}
    ix = np.where(mu)[0]
    L = np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"])
    W = np.clip(np.where(np.isfinite(R["w"]), R["w"], .42), .05, 1.2)
    for zc in np.unique(z[ix]):
        ii = ix[z[ix] == zc]
        zm = zc - 0.5 * float(np.median(R["h"][ii]))
        secs = {c: G.section(cad[c], zm) for c in want if c in cad}
        mx = 0.5 * (R["x0"][ii] + R["x1"][ii]) - T[0]; my = 0.5 * (R["y0"][ii] + R["y1"][ii]) - T[1]
        pts = sh.points(np.c_[mx, my])
        for c, s in secs.items():
            if s.is_empty: continue
            others = sh.union_all([secs[d] for d in secs if d != c and not secs[d].is_empty])
            inside = sh.contains(s.buffer(0.02), pts)
            if not others.is_empty:
                inside &= np.asarray(sh.distance(others, pts)) > seam
            sel = ii[inside]
            v = L[sel] * W[sel] * R["h"][sel]
            vol[c][0] += float(v.sum()); vol[c][1] += float(v[R["tool"][sel] == want[c]].sum())
    fr = {c: (a[1] / a[0] if a[0] > 0 else None) for c, a in vol.items()}
    slot4 = int((mu & (R["tool"] == 3)).sum())
    ok = all(f is not None and f >= 0.99 for c, f in fr.items() if c != "stock" or vol[c][0] > 0) and slot4 == 0
    res.setdefault(name, {})["G-COLOUR"] = dict(ok=ok, fr=fr, t="deposited bead volume in the intended tool (seam mask %.2f): %s; slot-4 roads %d" % (
        seam, ", ".join("%s %s of %.2f mm3" % (c, "n/a" if f is None else "%.4f" % f, vol[c][0]) for c, f in fr.items()), slot4))


# ----------------------------------------------------------------------------------------------------- G-IDENT
def ident_gate(RA, RB, k, TA, TB, res, name):
    """per unit: G1 vs PJ-A15 deposited outline (all tools) per course, two-sided Hausdorff; filament per matched outer-wall
    road (outer walls matched by nearest midpoint, same course) |dE| <= 0.002"""
    oa, ob = obj_of(RA, k), obj_of(RB, k)
    za, zb = np.round(RA["ztop"], 4), np.round(RB["ztop"], 4)
    ma = RA["model"] & (RA["obj"] == oa); mb = RB["model"] & (RB["obj"] == ob)
    hmax, at, demax, nm = 0.0, None, 0.0, 0
    for zc in np.unique(za[ma]):
        A = P.capsule_union(RA, ma & (za == zc)); B = P.capsule_union(RB, mb & (zb == zc))
        A = sh.affinity.translate(A, -TA[0], -TA[1]); B = sh.affinity.translate(B, -TB[0], -TB[1])
        if A.is_empty or B.is_empty:
            hmax, at = 9.0, zc; continue
        hd = float(sh.hausdorff_distance(A.boundary, B.boundary, densify=0.1))
        if hd > hmax: hmax, at = hd, zc
    ow_a = P.feat_mask(RA, ("Outer wall",)) & ma; ow_b = P.feat_mask(RB, ("Outer wall",)) & mb
    for zc in np.unique(za[ow_a]):
        ia = np.where(ow_a & (za == zc))[0]; ib = np.where(ow_b & (zb == zc))[0]
        if not len(ib): continue
        ca = np.c_[0.5 * (RA["x0"][ia] + RA["x1"][ia]) - TA[0], 0.5 * (RA["y0"][ia] + RA["y1"][ia]) - TA[1]]
        cb = np.c_[0.5 * (RB["x0"][ib] + RB["x1"][ib]) - TB[0], 0.5 * (RB["y0"][ib] + RB["y1"][ib]) - TB[1]]
        from scipy.spatial import cKDTree
        d, j = cKDTree(cb).query(ca)
        mt = d <= 0.050
        nm += int(mt.sum())
        if mt.any():
            de = np.abs(RA["E"][ia[mt]] - RB["E"][ib[j[mt]]])
            demax = max(demax, float(de.max()))
    res[name]["G-IDENT"] = dict(ok=hmax <= 0.050 and demax <= 0.002, t="G1 vs PJ-A15 per-course deposited outline two-sided Hausdorff max %.3f at z %s (<=0.050); matched outer-wall roads %d, max |dE| %.4f mm filament (<=0.002)" % (
        hmax, at, nm, demax))


# ----------------------------------------------------------------------------------------------------- driver
def cad_parts(run, name):
    Pp = Path(run) / "stl/print"
    return {c: tm2mf(Pp / ("%s__%s.stl" % (name, c))) for c in ("white", "alloy", "charcoal", "stock") if (Pp / ("%s__%s.stl" % (name, c))).exists()}


def unit_set(stream, layout, run, mono=False, units=UNITS):
    R = load_stream(stream)
    lay = json.loads((Path(layout) / "layout.json").read_text())
    U = {u["unit"]: u for u in lay["units"]}
    build = json.loads((Path(run) / "build.json").read_text())
    dep = {}
    for name in units:
        u = U[name]; T = np.asarray(u["vols"][0]["translate"])
        st = [v for v in u["vols"] if v["colour"] == "stock"]
        sbox = None
        if st:
            bb = np.asarray(st[0]["bbox"]); sbox = (bb[0] - T, bb[1] - T)
        sol = deposit(R, u["index"], T, sbox, mono=mono)
        if mono:
            sol = mono_split(sol, cad_parts(run, name), build["units"][name].get("us") if name != "N" else None)
        dep[name] = dict(sol=sol, T=T, k=u["index"], sbox=sbox)
    return R, dep, build


def run_unit_gates(tag, R, dep, build, run, res, units=UNITS, mono=False, rim=True, hooks=None):
    """A2: G-COMP/G-EYE gaps/G-RETAIN/G-SWING on the unedited deposit (G-SWING lands dilated 0.25); G-EYE wall and G-STRAP on
    the net section; G-STOP-AIR; G-PIN from the CAD course; G-RIM merged (G1 only)."""
    import gear_a2 as A2
    hooks = hooks or {}
    orig = G.load; od = G.LAND_DIL; ope = G.PIN_EXCL[0]; opp = G.PLANT_PRE[0]; opl = G.PLANT[0]
    G.load = lambda run_, name: dep[name]["sol"]
    G.LAND_DIL = 0.25
    G.PIN_EXCL[0] = hooks.get("pin_excl", 0.12)        # A3.6: deposit G-SWING excludes the pin at CAD r + 0.12 (|v| <= 1.04) vs the eye only
    if "plant_pre" in hooks: G.PLANT_PRE[0] = hooks["plant_pre"]
    if "plant" in hooks: G.PLANT[0] = hooks["plant"]
    lay_units = hooks.get("lay_units") or {}
    try:
        for name in units:
            meta = build["units"][name]; sol = dep[name]["sol"]; r = res.setdefault(name, {})
            k = dep[name]["k"]; T = dep[name]["T"]
            mu = R["model"] & (R["obj"] == obj_of(R, k))
            if name != "N":
                G.unit_gates(run, name, meta, res)
                ok_w, wmin, tw = A2.eye_net(sol, meta)
                e = r["G-EYE"]; e["t"] = e["t"].split(", wall min")[0] + "; " + tw
                gaps_ok = "radial gap min" in e["t"] and all(float(x) >= 0.20 for x in re.findall(r"(?:radial gap min|axial) (-?[\d.]+)", e["t"]))
                e["ok"] = gaps_ok and ok_w
                cad = cad_parts(run, name)
                ok_s, det = A2.stop_air(R, mu, T, cad, meta)
                r["G-STOP-AIR"] = dict(ok=ok_s, det=det, t="merged-tool deposited air (>=0.20) over-travel %.3f at z %s (%d courses), hang %.3f at z %s (%d courses); stop %.2f body" % (
                    det["over"]["air"], det["over"]["at"], det["over"]["n"], det["hang"]["air"], det["hang"]["at"], det["hang"]["n"], meta.get("over", -1.5)))
                stock_gate(sol, meta, res, name)
                ok_p, rows, z1 = A2.pin_net(R, mu, T, mono, drop_roads=hooks.get("pin_drop", {}).get(name))
                # A3.3-A3.5: slot course, F1 first-course set (Rule 1, incl. the stock catch), unit-wide G-SAG, W ledge
                a3 = A2.a3_unit(R, mu, T, meta, name, stock_box=dep[name].get("sbox"))
                r["a3"] = {k_: dict(ok=v_["ok"], t=v_["t"]) for k_, v_ in a3.items() if isinstance(v_, dict) and "t" in v_}
                ok_slot = a3["slot"]["ok"]; ok_r1 = a3["rule1"]["ok"]
                r["G-PIN"] = dict(ok=ok_p and ok_slot and ok_r1, rows=rows, t="first pin course from CAD z %.2f; courses %s (crossing roads, min foot with >=0.030 bite incl. turning roads, >=0.40); SLOT %s: %s; RULE1 %s: %s" % (
                    z1, ", ".join("z %.2f n %d foot %.3f" % (x["z"], x["n"], x["foot"]) for x in rows), "PASS" if ok_slot else "FAIL", a3["slot"]["t"], "PASS" if ok_r1 else "FAIL", a3["rule1"]["t"]))
                r["G-CATCH"] = dict(ok=a3["catch"]["ok"], t=a3["catch"]["t"] + "; G-STOCK unchanged (see G-STOCK); physical NOT PASS until the PJ-A15 print shows the stock pulled cleanly")
                r["G-SAG"] = dict(ok=a3["sag"]["ok"], islands=a3["sag"]["det"]["islands"], t=a3["sag"]["t"] + " || " + a3["sag_immediate_info"]["t"])
                ok_xy, wxy, txy = A2.eye_xy_voids(R, mu, T, plant=hooks.get("xy_plant", {}).get(name))
                r["G-EYE"]["ok"] = r["G-EYE"]["ok"] and ok_xy
                r["G-EYE"]["t"] += "; " + txy
                if "ledge" in a3:
                    r["G-EYE"]["ok"] = r["G-EYE"]["ok"] and a3["ledge"]["ok"]
                    r["G-EYE"]["t"] += "; LEDGE %s: %s" % ("PASS" if a3["ledge"]["ok"] else "FAIL", a3["ledge"]["t"])
                if rim:
                    ok_r, det_r, tr = A2.rim_merged(sol, meta["rims"]); r["G-RIM"] = dict(ok=ok_r, det=det_r, t=tr)
                G.first_gate(sol, res, name, 4 if meta["kind"] == "W" else 6)
            else:
                allm = sol["white"] + sol["alloy"] + sol["charcoal"]
                r["G-COMP"] = dict(ok=len(bodies(allm)) == 1, t="nose bodies %d (need 1)" % len(bodies(allm)))
                if rim:
                    rims = [dict(u=0.0, v=x["v"], vo=x["vo"]) for x in meta["rims"]]
                    ok_r, det_r, tr = A2.rim_merged(sol, rims, nose=True); r["G-RIM"] = dict(ok=ok_r, det=det_r, t=tr)
                G.first_gate(sol, res, "N", 2)
                a3 = A2.a3_unit(R, mu, T, meta, name)
                r["a3"] = {k_: dict(ok=v_["ok"], t=v_["t"]) for k_, v_ in a3.items() if isinstance(v_, dict) and "t" in v_}
                if not mono:
                    r["G-PIN"] = dict(ok=a3["rule1"]["ok"], t="nose (no pin): RULE1 %s: %s" % ("PASS" if a3["rule1"]["ok"] else "FAIL", a3["rule1"]["t"]))
                else:
                    # A4.2 scope: Rule 1 for N binds on G1 (the delivered nose); PJ-A15 N is held to G-SAG (F9 (2)): the axle bead's
                    # run reaching > 1.20 must be anchored by backed samples at both ends (fallback: a lost backed end -> DISPUTE)
                    fa = A2.first_axle_courses(R, mu, T, meta, nose=True)
                    zy = fa.get("yoke")
                    bead = [x for x in a3["sag"]["det"]["report"] if zy is not None and abs(x["z"] - zy) < 1e-4 and abs(x["xy"][0]) <= 0.85 and abs(x["xy"][1]) < 1.4875 + 0.1]
                    bead_ok = bool(bead) and all(x["both"] and x["ok"] for x in bead)
                    r["G-PIN"] = dict(ok=True, rule1_info_ok=a3["rule1"]["ok"], bead_ok=bead_ok,
                                      t="nose (no pin), PJ-A15: A4.2 scope - Rule 1 for N binds on G1; here INFO (RULE1 %s: %s); PJ N held to G-SAG: axle bead course %s runs reaching >0.80 %s -> both ends backed %s%s" % (
                                          "pass" if a3["rule1"]["ok"] else "fail", a3["rule1"]["t"], zy, [(x["reach"], x["length"], x["both"], x["xy"]) for x in bead], bead_ok,
                                          "" if bead_ok else " (A4.2 fallback: the PJ bead lost a backed end -> DISPUTE)"))
                r["G-SAG"] = dict(ok=a3["sag"]["ok"], islands=a3["sag"]["det"]["islands"], dabs=a3["sag"]["det"]["dabs"], t=a3["sag"]["t"] + " || " + a3["sag_immediate_info"]["t"])
        M = G.strap_moments(build, res)
        for name in M:
            k = dep[name]["k"]; T = dep[name]["T"]; mu = R["model"] & (R["obj"] == obj_of(R, k))
            ok_s, st, ts = A2.strap_net(R, mu, T, build["units"][name], M[name]["M"], ctl_course_edit=hooks.get("strap_edit", {}).get(name))
            res[name]["strap"] = st
            res[name]["G-STRAP"] = dict(ok=ok_s, t=ts)
    finally:
        G.load = orig; G.LAND_DIL = od; G.PIN_EXCL[0] = ope; G.PLANT_PRE[0] = opp; G.PLANT[0] = opl
    return res


KEYS = ("G-COMP", "G-EYE", "G-RETAIN", "G-STRAP", "G-STOP-AIR", "G-PIN", "G-CATCH", "G-SAG", "G-SWING", "G-STOCK", "G-FIRST-CAD", "G-RIM", "G-COLOUR", "G-IDENT")


def report(tag, res, units=UNITS):
    ok = True
    for name in units:
        for k in KEYS:
            if k in res[name]:
                kk = "G-FIRST" if k == "G-FIRST-CAD" else k
                ok &= gate("%s[%s] %s" % (kk, tag, name), res[name][k]["ok"], res[name][k]["t"][:2600])
    return ok


def slice_control(run_ctl, out):
    subprocess.run([PY, str(HERE / "layout_a380.py"), str(run_ctl), str(out)], check=True, capture_output=True)
    subprocess.run([PY, str(HERE / "slice_a380.py"), str(out), "G1"], check=True, capture_output=True)
    return out / "G1/G1.gcode.3mf"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run"); ap.add_argument("--controls", action="store_true")
    ap.add_argument("--log", default=None)
    ap.add_argument("--colour-controls", action="store_true", help="only the in-stream colour/source controls (no CT re-slice loop)")
    ap.add_argument("--skip-gates", action="store_true", help="load both streams, skip the gate reads (use with --colour-controls and --log)")
    a = ap.parse_args()
    lay, run = Path(a.layout).resolve(), Path(a.run).resolve()
    LOGF[0] = a.log or str(lay / "paths-gear.log"); open(LOGF[0], "w").close()
    resA, resB = {}, {}
    RA, depA, build = unit_set(lay / "G1/G1.gcode.3mf", lay, run)
    info("G1 stream %s sha %s" % (lay / "G1/G1.gcode.3mf", RA["sha"][:16]))
    if not a.skip_gates:
        run_unit_gates("G1", RA, depA, build, run, resA)
        for name in UNITS:
            colour_gate(RA, depA[name]["k"], depA[name]["T"], cad_parts(run, name), resA, name)
    RB, depB, _ = unit_set(lay / "PJ-A15/PJ-A15.gcode.3mf", lay, run, mono=True)
    info("PJ-A15 stream sha %s; joint gates on the one-tool deposit split into CAD colour zones (+0.15/0.12 growth)" % RB["sha"][:16])
    if not a.skip_gates:
        run_unit_gates("PJ-A15", RB, depB, build, run, resB, mono=True, rim=False)
    tools_pj = sorted(set(int(t) for t in np.unique(RB["tool"][RB["model"]])))
    import gear_a2 as A2
    for name in (() if a.skip_gates else UNITS):
        ok_i, di, ti = A2.ident_net(RA, RB, depA[name]["k"], depB[name]["k"], depA[name]["T"], depB[name]["T"], cad_parts(run, name), build["units"][name],
                                    "N" if name == "N" else "M", hub=A2.hub_info(build, name))
        resA[name]["G-IDENT"] = dict(ok=ok_i, det=di, t=ti)
    if not a.skip_gates: report("G1", resA); report("PJ-A15", resB)
    # PJ-A15 source identity: the same placed STL files
    lay_j = json.loads((lay / "layout.json").read_text())
    pa = json.loads((lay / "G1/plates.json").read_text())["plates"][0]["objects"]; pb = json.loads((lay / "PJ-A15/plates.json").read_text())["plates"][0]["objects"]
    hs = lambda ol: [sha(o["path"]) for o in ol]
    same = hs(pa) == hs(pb)
    gate("G-PJ-SOURCE", same and tools_pj == [0], "PJ-A15 loads the same %d placed STL files as G1 (SHA-256 identical: %s); tools used %s (one tool required)" % (len(pa), same, tools_pj))
    if not a.skip_gates: (lay / "paths-gear.json").write_text(json.dumps(dict(G1=resA, PJ=resB), indent=1, default=str))
    if a.controls or a.colour_controls:
        cdir = lay / "ctl"
        # shifted PJ-A15 source (hash identity fails)
        sd = cdir / "pjshift"; subprocess.run([PY, str(HERE / "layout_a380.py"), str(run), str(sd), "--shift-pj", "0.049"], check=True, capture_output=True)
        pa2 = json.loads((sd / "G1/plates.json").read_text())["plates"][0]["objects"]; pb2 = json.loads((sd / "PJ-A15/plates.json").read_text())["plates"][0]["objects"]
        ctl("C-PJ-SHIFT0.049", hs(pa2) == hs(pb2), "PJ-A15 built from STLs shifted 0.049 in X: hashes identical %s" % (hs(pa2) == hs(pb2)))
        # mono-white production: the PJ-A15 stream read as production
        resM = {}
        for name in UNITS:
            colour_gate(RB, depB[name]["k"], depB[name]["T"], cad_parts(run, name), resM, name)
        ctl("C-MONO-WHITE", all(resM[n]["G-COLOUR"]["ok"] for n in UNITS), "mono-white stream as production: " + "; ".join("%s %s" % (n, resM[n]["G-COLOUR"]["t"][:140]) for n in ("WR", "N")))
        # one hub on the wrong tool: every alloy road of the WR first wheel (r <= 1.50 of its axle, between its inner face v and
        # outer face vo) re-tooled to charcoal. (Construction fix 20:55: the first construction took only r 0.60 / |v-vo| 0.60,
        # i.e. the outer boss face, which lies almost wholly inside the 0.25 seam mask -> 0.9926; that is not "one hub".)
        hub = build["units"]["WR"]["rims"][0]; T = depA["WR"]["T"]; k = depA["WR"]["k"]
        R2 = dict(RA); R2["tool"] = RA["tool"].copy()
        xm = 0.5 * (RA["x0"] + RA["x1"]) - T[0]; ym = 0.5 * (RA["y0"] + RA["y1"]) - T[1]; zm = RA["ztop"]
        lo, hi = sorted((abs(hub["v"]) - 0.05, abs(hub["vo"]) + 0.05))
        sel = RA["model"] & (RA["obj"] == obj_of(RA, k)) & (RA["tool"] == 2) & (np.hypot(xm - hub["u"], zm - G.ZP) <= 1.50) & \
            (np.sign(ym) == np.sign(hub["v"])) & (np.abs(ym) >= lo) & (np.abs(ym) <= hi)
        R2["tool"][sel] = 1
        resH = {}; colour_gate(R2, k, T, cad_parts(run, "WR"), resH, "WR")
        ctl("C-HUB-WRONG-TOOL", resH["WR"]["G-COLOUR"]["ok"], "%d WR hub roads on charcoal: %s" % (int(sel.sum()), resH["WR"]["G-COLOUR"]["t"][:200]))
        # slot 4: one WR alloy road on tool 4
        R3 = dict(RA); R3["tool"] = RA["tool"].copy(); i4 = np.where(RA["model"] & (RA["obj"] == obj_of(RA, k)) & (RA["tool"] == 2))[0][0]; R3["tool"][i4] = 3
        resS = {}; colour_gate(R3, k, T, cad_parts(run, "WR"), resS, "WR")
        ctl("C-SLOT4", resS["WR"]["G-COLOUR"]["ok"], resS["WR"]["G-COLOUR"]["t"][-60:])
        # backing two courses old (G-PIN)
        resP = {"WR": {}}; pin_gate(RA, k, T, resP, "WR", prior_offset=2)
        ctl("C-PIN-BACK2OLD", resP["WR"]["G-PIN"]["ok"], resP["WR"]["G-PIN"]["t"][:200])
    if a.controls:
        cdir = lay / "ctl"
        # geometric controls: re-sliced CAD control builds through the same deposited reader
        CT = [("eye_fill", "WR", "G-EYE"), ("eye_slit", "BR", "G-RETAIN"), ("strap_b100", "WR", "G-STRAP"), ("strap5", "BR", "G-STRAP"),
              ("pin_clip", "WR", "G-PIN"), ("pin_sever", "BR", "G-COMP"), ("through_axle", "WR", "G-SWING"), ("through_axle", "BR", "G-SWING"),
              ("stock_obstacle", "WR", "G-STOCK"), ("tyre_lift", "BR", "G-FIRST-CAD"), ("dishless", "WR", "G-RIM"), ("flush325", "BR", "G-RIM"),
              ("dishless_n", "N", "G-RIM")]
        done = {}
        for c, unit, key in CT:
            if c not in done:
                rc_dir = run / "ctl" / c
                if not (rc_dir / "build.json").exists():
                    args = json.loads((run / "build.json").read_text())["args"]
                    # the candidate's every build argument (A3: strap foot, crown, pin flat, yoke too), plus the control flag
                    cmd = [PY, str(HERE / "upright_a380.py"), str(rc_dir), "--ctl", c]
                    for k_, v_ in args.items():
                        if k_ in ("out", "ctl") or v_ is None or v_ is False: continue
                        cmd += ["--" + k_.replace("_", "-")] + ([] if v_ is True else [str(v_)])
                    subprocess.run(cmd, check=True, capture_output=True)
                s = slice_control(rc_dir, cdir / c)
                Rc, depc, bc = unit_set(s, cdir / c, rc_dir)
                rcr = {}
                run_unit_gates("ctl-" + c, Rc, depc, bc, rc_dir, rcr)
                done[c] = rcr
            v = done[c][unit].get(key, dict(ok=False, t="gate not evaluated (counts as fail)"))
            ctl("C-%s %s" % (c, unit), v["ok"], "%s deposited -> %s" % (key, v["t"][:260]))
