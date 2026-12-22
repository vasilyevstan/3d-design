"""C31 kit-level seam gates G5 / G5-sup / G12-key on the shipped P1 (fore, male, yaw -45) and P2 (aft, receiver, yaw 0) G-code and
on the PJ-S31 plate (P7: PJS_fore -45 as P1, PJS_aft 0 as P2), with the C30 measurement (proof_gates.key_measure) and its controls.

C31 rebind (Z11 / F8-LIFT (4)): the roads of each object are rotated into the aircraft frame first (installed xy = R^T (bed xy - off xy),
R = the slice_c31 layout yaw), then measured with offset (0, 0, off_z) - key_measure cuts its chords along aircraft x/y as in C30.
Gates per job (KIT = P1+P2, PJS31 = P7): G5 clearance 0.08-0.15/side on the full 6 x 81 inventory; engagement >= 18.0 and pocket
spare >= 0.60; G5-sup (support contact half-width <= 0.55, 0 overlap / butt / above-bottom, every 2.0 bin); key unbacked run <= 4.0
with both anchors; G12-key Sx, Sy >= 210 every 0.5 slab.  PJS31 also: the layer phase of each stub against its kit plate (+/-0.005).
Controls (must FAIL), self-contained on the same bytes: 0.00/side receiver (male flanks = receiver walls) and the other clearance
controls; the anchor synthetics; a 19.0 pocket; C-E2 / C-E3 / road A / road B / 3 mm bins.  C30-frame detector controls (C-E1 wide
blocker hole, G12 1.0 neck, pc-hex no-support hex) run in a K = 1.0 subprocess (c31seamctl.py) on their C30 jobs (key absolute).
usage: c31kitseam.py P1_3MF P2_3MF P7_3MF SLICE_JSON OUT_JSON
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

P1, P2, P7, SJ, OUTJ = map(Path, sys.argv[1:6])
PROOF_C30 = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_c30/build/proof6"
sys.argv = [sys.argv[0], PROOF_C30]
sys.path.insert(0, str(Path(__file__).parent))
import proof_gates as Q  # noqa: E402
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402

lay = json.loads(SJ.read_text())["layout"]


def single_mask(R, obj_name):
    m = (~P.feat_mask(R, P.SKIP_TEST)) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    if obj_name is not None and any(v == obj_name for v in R["names"].values()):
        o = [k for k, v in R["names"].items() if v == obj_name][0]
        m &= R["obj"] == o
    return m


def bed_z(R):
    m = single_mask(R, None)
    z = R["ztop"][m]
    return float(z.min() - np.median(R["h"][m][z == z.min()]))


def to_aircraft(R, sel, name):
    """rotate the roads in `sel` into the aircraft xy frame of layout[name]; returns d = (0, 0, off_z)."""
    lo = lay[name]
    Rm, off = np.array(lo["rot"]), np.array(lo["offset"])
    assert np.allclose(Rm[2], [0, 0, 1]) and np.allclose(Rm[:, 2], [0, 0, 1]), name
    Ri = Rm[:2, :2].T
    for a, b in (("x0", "y0"), ("x1", "y1")):
        xy = Ri @ np.vstack([R[a][sel] - off[0], R[b][sel] - off[1]])
        R[a] = R[a].astype(float); R[b] = R[b].astype(float)
        R[a][sel], R[b][sel] = xy[0], xy[1]
    return [0.0, 0.0, float(off[2])]


Q.model_mask = single_mask
Q.zshift = bed_z
RES = {}


LAYER = 0.24                     # C31 recipe layer height (slice_c31)
# D-C31-F8-3 / FINAL-L L-4: C-E2.  The C30 window 0.45 = 0.25 + one 0.20 layer (deleted for C31).  The C31 one-layer reading 0.49
# PASSES (half-width 0.4667 / 0.4660: top Z 0.00 does not push the scar past +/-0.55 - the C30 premise is void) and is INFO.
# C-E2a (deposited, the meaning control): the key-window support stack raised one layer.  C-E2b = 0.25 + 2L = 0.73 keeps the
# half-width clause live (lead-accepted).
Q.CE2_INFO_WIN = round(0.25 + LAYER, 2)
Q.CE2_WIN = round(0.25 + 2 * LAYER, 2)
Q.CE2_LABEL = "C-E2b = 0.25 + 2L: support two 0.24 layers closer, the first non-interface course"
KB = G.KEY_Z - G.KEY_H / 2


def COND_F(ax, ay, az):
    return (ax > G.X_CUT - 2.5) & (np.abs(ay) < 10.5) & (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6)


def obj_rows(R, name):
    """the rows of object `name` only (a plate holding both stubs - P7 - has both rotated into the aircraft frame with different
    poses, so another object's rows must not back this one); single-object plates (P1, P2: names {0: None}) are returned as is."""
    ids = [k for k, v in R["names"].items() if v == name]
    if not ids:
        return R
    keep = R["obj"] == ids[0]
    n = len(R["x0"])
    return {k: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in R.items()}


def key_support(R, d, zs):
    """FINAL-L: support rows of the male key window (aircraft x X_CUT-0.5..+19.5, |y| < 2.0, z kb-3.0..kb), the top course rows
    and its aircraft z (R = the fore object's rows)."""
    za = np.round(R["ztop"] - zs - d[2], 4)
    X = G.X_CUT
    keyw = (np.minimum(R["x0"], R["x1"]) > X - 0.5) & (np.maximum(R["x0"], R["x1"]) < X + 19.5) & \
        (np.abs(R["y0"]) < 2.0) & (np.abs(R["y1"]) < 2.0)
    sk = P.feat_mask(R, P.SUPPORT_FEATS) & keyw & (za < KB) & (za > KB - 3.0)
    zt = float(za[sk].max())
    return sk, sk & (za == zt), zt


def ub_key(R, nm, d, zs):
    """G5 key unbacked on the key-bottom band kb-0.5..+1.5 (lead lwin.py measure; the L-c / W-c control measure)."""
    m = single_mask(R, nm)
    zaa = R["ztop"] - zs - d[2]
    X = G.X_CUT
    reg = (np.minimum(R["x0"], R["x1"]) > X - 3.0) & (np.abs(R["y0"]) < 11) & (np.abs(R["y1"]) < 11) & (zaa > KB - 0.5) & \
        (zaa < KB + 1.5)
    runs = [r for r in P.unbacked_runs(R, m & reg & ~P.feat_mask(R, ("Sparse infill",))) if P.run_in(r, COND_F, d, zs)]
    return P.run_verdict(runs)


def g5win(R, nm, d, zs):
    """FINAL-L L-2 G5-WIN on the G5 key courses (key region of the fore object, model roads): for every course with support in its
    window h, W = sup_back(h) and the rule h - 0.005 <= W - 0.01 and W < 2h - 0.005 (admits a one-layer gap, never 2L); the realised
    air-gap census of every support-backed sample (0.05 spacing, width-true bite): every value must equal that course's h +/- 0.005."""
    import shapely as sh
    m = single_mask(R, nm) & ~P.feat_mask(R, ("Sparse infill",))
    sup = P.feat_mask(R, P.SUPPORT_FEATS)
    extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    z = np.round(R["ztop"], 4)
    reg = COND_F((R["x0"] + R["x1"]) / 2, (R["y0"] + R["y1"]) / 2, R["ztop"] - zs - d[2])
    t_all = m & extr & reg & ~sup
    rules, census, bad, n_c = {}, {}, [], 0
    for zc in np.unique(z[t_all]):
        t = np.flatnonzero(t_all & (z == zc))
        h = float(np.median(R["h"][t]))
        W = P.sup_back(h)
        xs = np.r_[R["x0"][t], R["x1"][t]]
        ys = np.r_[R["y0"][t], R["y1"][t]]
        inb = (np.maximum(R["x0"], R["x1"]) >= xs.min() - 1) & (np.minimum(R["x0"], R["x1"]) <= xs.max() + 1) & \
            (np.maximum(R["y0"], R["y1"]) >= ys.min() - 1) & (np.minimum(R["y0"], R["y1"]) <= ys.max() + 1) & extr
        win = inb & sup & (z < zc - 1e-4) & (z >= zc - h - W - 1e-4)
        if not win.any():
            continue
        n_c += 1
        key = f"h {round(h, 3)} W {round(W, 3)}"
        rules[key] = bool((h - 0.005 <= W - 0.01 + 1e-9) and (W < 2 * h - 0.005))
        pts, wd = [], []
        for i in t:
            L = float(np.hypot(R["x1"][i] - R["x0"][i], R["y1"][i] - R["y0"][i]))
            s = np.linspace(0.0, 1.0, max(2, int(L / 0.05) + 1))
            pts.append(np.c_[R["x0"][i] + s * (R["x1"][i] - R["x0"][i]), R["y0"][i] + s * (R["y1"][i] - R["y0"][i])])
            wi = R["w"][i] if np.isfinite(R["w"][i]) else 0.42
            wd.append(np.full(len(s), min(max(wi, 0.05), 1.2)))
        Pt, Wd = np.vstack(pts), np.concatenate(wd)
        for zl in np.unique(z[win]):
            fp = P.capsule_union(R, win & (z == zl))
            nb = int(np.sum(sh.distance(fp, sh.points(Pt)) <= Wd / 2 - P.BITE + 1e-9))
            if not nb:
                continue
            gap = round(float(zc - h - zl), 3)
            census[f"{gap:.3f}"] = census.get(f"{gap:.3f}", 0) + nb
            if abs(gap - h) > 0.005:
                bad.append(dict(course_air_z=round(float(zc - zs - d[2]), 4), h=round(h, 3), gap=gap, samples=nb))
    ok = bool(rules) and all(rules.values()) and bool(census) and not bad
    return ok, dict(courses_with_support=n_c, rule=rules, census=census, bad=bad[:6])


def win_msg(v):
    return (f"courses with support in window {v['courses_with_support']}; rule (h - 0.005 <= W - 0.01, W < 2h - 0.005) {v['rule']}; "
            f"air-gap census (gap: support-backed samples) {v['census']}; off-grid {v['bad']}")


def grid_inventory(R, name, d):
    """D-C31-F8-3: expected male working courses = the C31 0.24 layer grid of the plate (phase from every course of the whole object,
    not from the key roads found) inside the ruled band |z - KEY_Z| <= KEY_H/2 - 0.5.  C30 had (6, 81) on its 0.20 grid."""
    m = single_mask(R, name)
    zs = bed_z(R)
    zt = np.unique(np.round(R["ztop"][m] - zs - d[2], 4))
    h = float(np.median(R["h"][m]))
    ph = float(np.median(np.mod(zt - h / 2, LAYER)))     # course centres (key_measure male_courses = top - h/2)
    band = G.KEY_H / 2 - 0.5
    k = np.arange(int((G.KEY_Z - band - ph) // LAYER) - 2, int((G.KEY_Z + band - ph) // LAYER) + 3)
    zg = ph + LAYER * k
    return int(np.sum(np.abs(zg - G.KEY_Z) <= band)), round(ph, 4), round(band, 4)


def job(prefix, R1, fore, R2, aft):
    sel1 = np.ones(len(R1["x0"]), bool) if R1 is not R2 else (R1["obj"] == [k for k, v in R1["names"].items() if v == fore][0])
    d_f = to_aircraft(R1, sel1, fore)
    sel2 = np.ones(len(R2["x0"]), bool) if R1 is not R2 else (R2["obj"] == [k for k, v in R2["names"].items() if v == aft][0])
    d_a = to_aircraft(R2, sel2, aft)
    n_inv, ph_inv, band_inv = grid_inventory(R1, fore, d_f)
    Q.KEY_INV = (6, n_inv)
    Q.line("INFO", f"{prefix} G5 inventory (FINAL-L L-5, derived from the plate grid)", True, f"phase {ph_inv} L {LAYER} band +/-{band_inv} "
           f"about KEY_Z {G.KEY_Z}: count {n_inv} courses x 6 stations = {12 * n_inv} sides (C30: 6 x 81 on the 0.20 grid)")
    kf = Q.key_measure(R1, fore, None, d_f, None)
    ka = Q.key_measure(R2, None, aft, None, d_a)
    k = {**kf, **ka}
    cv = Q.clearance_verdict(k)
    res = dict(key={a: b for a, b in k.items() if a not in ("male_w", "rec", "_ctx")}, clearance=cv.pop("cl"), clearance_inventory=cv)
    Q.gate(f"{prefix} G5 key clearance 0.08-0.15/side, full 6 x {Q.KEY_INV[1]} station/course inventory ({12 * Q.KEY_INV[1]} sides)", cv["ok"], Q.clearance_msg(cv))
    spare = k["pocket_depth"] - k["male_len"]
    Q.gate(f"{prefix} G5 engagement >= 18.0, pocket spare >= 0.60", k["engagement"] >= 18.0 and spare >= 0.60,
           f"engagement {k['engagement']:.3f} male {k['male_len']:.3f} pocket {k['pocket_depth']:.3f} spare {spare:.3f}")
    Q.gate_sup(f"{prefix} G5-sup", k)
    ub = {}
    for R, nm, d, cond in ((R1, fore, d_f, lambda ax, ay, az: (ax > G.X_CUT - 2.5) & (np.abs(ay) < 10.5) &
                            (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6)),
                           (R2, aft, d_a, lambda ax, ay, az: (ax < G.X_CUT + 22) & (np.abs(ay) < 10.5) &
                            (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6))):
        zs = bed_z(R)
        Ro = obj_rows(R, nm)          # this object's rows only (P7 holds both stubs in one frame; P1/P2 unchanged)
        m = single_mask(Ro, nm)
        allr = P.unbacked_runs(Ro, m & ~P.feat_mask(Ro, ("Sparse infill",)))
        runs = [r for r in allr if P.run_in(r, cond, d, zs)]
        ub[nm] = P.run_verdict(runs)
        ub[nm]["floating_ex"] = [dict(z=round(r["z"] - zs - d[2], 4), run=r["run"], feat=r["feat"], w=r.get("w"),
                                      at=[round(r["xy"][0] - d[0] - G.X_CUT, 3), round(r["xy"][1] - d[1], 3)])
                                 for r in runs if not r["anchored_both"] or r["run"] > 4.0][:6]
    res["unbacked"] = ub
    Q.gate(f"{prefix} G5 key unbacked run <= 4.0, both anchors >= 0.03 (width-true bite)", all(v["ok"] for v in ub.values()),
           "; ".join(f"{n} worst {v['worst_run']} floating {v['n_floating']} long {v['n_long']}" for n, v in ub.items()))
    Q.gate(f"{prefix} G12-key deposited Sx, Sy >= 210 every 0.5 slab 0-18.0", k["min_Sx"] >= 210 and k["min_Sy"] >= 210,
           f"min Sx {k['min_Sx']} min Sy {k['min_Sy']}")
    # 0.00/side receiver control: male flanks = the receiver walls INTERPOLATED at each male course and station (clearance()'s
    # own interpolation).  The old exact-key copy {s: rec[s] for s in male_w if s in rec} mutated nothing on KIT, where the
    # male (P1) and receiver (P2) sit on different plates with different 0.24 phases (no common (station, z) keys);
    # identical to the old construction where the grids coincide (PJS31).
    by_st = {}
    for (st_, z_), v_ in k["rec"].items():
        by_st.setdefault(st_, []).append((z_, v_))
    mw0 = {}
    for (st_, z_) in k["male_w"]:
        if st_ not in by_st:
            continue
        rz_ = sorted(by_st[st_])
        zz_ = np.array([a for a, _ in rz_])
        if zz_.min() <= z_ <= zz_.max():
            mw0[(st_, z_)] = (float(np.interp(z_, zz_, [b[0] for _, b in rz_])), float(np.interp(z_, zz_, [b[1] for _, b in rz_])))
    Q.line("INFO", f"{prefix} G5 0.00/side receiver control construction", True, f"{len(mw0)} of {len(k['male_w'])} male (station, course) "
           f"sides set to the interpolated receiver walls")
    res["clearance_controls"] = Q.clearance_controls(prefix, k, dict(k, male_w={**k["male_w"], **mw0}))
    Q.anchor_control_lines(prefix)
    sp19 = 19.0 - k["male_len"]
    Q.control(f"{prefix} G5 19.0 pocket", not (k["engagement"] >= 18.0 and sp19 >= 0.60), f"spare {sp19:.3f}")
    res["ff6_controls"] = Q.ff6_controls(prefix, R1, kf)
    res["finall"] = finall_lines(prefix, R1, fore, d_f, k, cv, n_inv)
    return res, d_f, d_a


def finall_lines(prefix, R1, fore, d_f, k, cv, n_inv):
    """FINAL-L L-2..L-5 on the fore (male) object: G5-WIN + W-c1/W-c2, L-c1..L-c4, C-E2a, I-c1/I-c2."""
    out = {}
    Rf = obj_rows(R1, fore)
    zs = bed_z(R1)
    ok, v = g5win(Rf, fore, d_f, zs)
    out["G5-WIN"] = v
    Q.gate(f"{prefix} G5-WIN backing window sup_back(h) = max(0.21, h + 0.01) admits one layer, never two (FINAL-L L-2)", ok, win_msg(v))
    base = ub_key(Rf, fore, d_f, zs)
    Q.line("INFO", f"{prefix} G5 key-bottom band (kb -0.5..+1.5, ruled window)", base["ok"],
           f"worst {base['worst_run']} floating {base['n_floating']} long {base['n_long']}")
    for lab, w in (("W-c1 window 0.49 (admits 2L)", 0.49), ("W-c2 window 0.21 (C30 window on the 0.24 grid)", 0.21)):
        P.SUP_WIN = w
        try:
            okw, vw = g5win(Rf, fore, d_f, zs)
            vu = ub_key(Rf, fore, d_f, zs)
        finally:
            P.SUP_WIN = None
        out[lab] = dict(win=vw, key=dict(ok=vu["ok"], worst=vu["worst_run"]))
        Q.control(f"{prefix} G5-WIN {lab}", not okw, f"rule {vw['rule']}; G5 key-bottom band at this window: worst {vu['worst_run']} "
                  f"floating {vu['n_floating']} long {vu['n_long']} ({'FAIL' if not vu['ok'] else 'pass'})")
    sk, top, ztop = key_support(Rf, d_f, zs)
    X = G.X_CUT

    def mut(fn):
        R = {a: (b.copy() if isinstance(b, np.ndarray) else b) for a, b in Rf.items()}
        fn(R)
        return R

    def lat(R):
        R["y0"] = np.where(top, R["y0"] + 0.45, R["y0"]); R["y1"] = np.where(top, R["y1"] + 0.45, R["y1"])

    def trunc(R):
        R["x0"] = np.where(top, np.minimum(R["x0"], X + 12.0), R["x0"]); R["x1"] = np.where(top, np.minimum(R["x1"], X + 12.0), R["x1"])

    ctls = (("L-c1 key-window support stack one layer lower (gap 2L)", lambda R: R.__setitem__("ztop", np.where(sk, R["ztop"] - LAYER, R["ztop"]))),
            ("L-c2 top interface line deleted", lambda R: R.__setitem__("feat", np.where(top, -1, R["feat"]))),
            ("L-c3 top interface line moved +0.45 in y", lat),
            ("L-c4 top interface line cut short at X_CUT + 12", trunc))
    Q.line("INFO", f"{prefix} L-c construction", True, f"key-window support rows {int(sk.sum())}, top course air z {ztop:.4f} "
           f"(kb {KB:.4f}) rows {int(top.sum())}")
    for lab, fn in ctls:
        vc = ub_key(mut(fn), fore, d_f, zs)
        out[lab] = dict(ok=vc["ok"], worst=vc["worst_run"])
        Q.control(f"{prefix} {lab} (ruled window)", not vc["ok"], f"worst {vc['worst_run']} floating {vc['n_floating']} long {vc['n_long']}")
    m = single_mask(Rf, fore)
    c = dict(k, **Q.support_contact(mut(lambda R: R.__setitem__("ztop", np.where(sk, R["ztop"] + LAYER, R["ztop"]))), m, d_f, zs))
    out["C-E2a"] = dict(sup_ok=Q.sup_ok(c), hw=c.get("support_contact_hw"), above=c.get("support_above_bottom"))
    Q.control(f"{prefix} C-E2a key-window support stack raised one layer (+0.24, deposited top Z 0.00)", not Q.sup_ok(c), Q.sup_msg(c))
    # L-5 inventory controls: I-c1 one male course removed, I-c2 the C30 literal 81
    mc = sorted({z for z in k.get("male_courses", []) if abs(z - G.KEY_Z) <= G.KEY_H / 2 - 0.5})
    drop = mc[len(mc) // 2]
    k1 = dict(k, male_courses=[z for z in k.get("male_courses", []) if z != drop],
              male_w={a: b for a, b in k["male_w"].items() if a[1] != drop})
    v1 = Q.clearance_verdict(k1)
    v1.pop("cl", None)
    Q.control(f"{prefix} I-c1 one male course removed (z {drop:.4f}; {len(mc) - 1} courses vs {n_inv})", not v1["ok"], Q.clearance_msg(v1))
    inv0 = Q.KEY_INV
    Q.KEY_INV = (6, 81)
    try:
        v2 = Q.clearance_verdict(k)
        v2.pop("cl", None)
    finally:
        Q.KEY_INV = inv0
    Q.control(f"{prefix} I-c2 the C30 literal inventory 6 x 81", not v2["ok"], Q.clearance_msg(v2))
    out["I-c1"] = v1["ok"]
    out["I-c2"] = v2["ok"]
    return out


R1 = P.load(P1, 1)
R2 = P.load(P2, 2)
RES["KIT"], dkf, dka = job("KIT", R1, "Fuselage_Fore", R2, "Fuselage_Aft")
R7 = P.load(P7, 7)
RES["PJS31"], dpf, dpa = job("PJS31", R7, "PJS_fore", R7, "PJS_aft")
# PJ-S31 recipe = kit recipe: the stub layer grid in aircraft z must match its kit plate (same 0.24 phase, +/-0.005)


def tops(R, name, d):
    m = single_mask(R, name)
    zs = bed_z(R) if name in ("Fuselage_Fore", "Fuselage_Aft") else float(
        R["ztop"][m].min() - np.median(R["h"][m][R["ztop"][m] == R["ztop"][m].min()]))
    return np.unique(np.round(R["ztop"][m] - zs - d[2], 4))


ph = {}
for nm_k, Rk, dk, nm_s, ds in (("Fuselage_Fore", R1, dkf, "PJS_fore", dpf), ("Fuselage_Aft", R2, dka, "PJS_aft", dpa)):
    a = np.median(np.mod(tops(Rk, nm_k, dk), 0.24))
    b = np.median(np.mod(tops(R7, nm_s, ds), 0.24))
    dd = float(((b - a + 0.12) % 0.24) - 0.12)
    ph[nm_s] = dict(kit_phase=round(float(a), 4), stub_phase=round(float(b), 4), diff=round(dd, 4))
RES["pjs_phase"] = ph
Q.gate("PJS31 recipe = kit: stub 0.24 layer phase vs its kit plate within +/-0.005", all(abs(v["diff"]) <= 0.005 for v in ph.values()),
       "; ".join(f"{k} {v['diff']:+.4f}" for k, v in ph.items()))
# C30-frame detector controls (K = 1.0)
cp = subprocess.run([sys.executable, "-W", "ignore", str(Path(__file__).parent / "c31seamctl.py"), PROOF_C30],
                    capture_output=True, text=True, env={**__import__("os").environ, "C31_K": "1.0"})
ctl_lines = [s for s in cp.stdout.splitlines() if s.startswith(("CONTROL", "GATE", "INFO"))]
for s in ctl_lines:
    print(s)
RES["lines"] = Q.LINES + ctl_lines
OUTJ.parent.mkdir(parents=True, exist_ok=True)
OUTJ.write_text(json.dumps(RES, indent=1, default=str))
bad = [s_ for s_ in RES["lines"] if (s_.startswith("GATE") and ": PASS" not in s_) or (s_.startswith("CONTROL") and "NEGATIVE CONTROL OK" not in s_)]
if cp.returncode or len(ctl_lines) < 3:
    bad.append(f"c31seamctl rc {cp.returncode}: {cp.stderr[-500:]}")
print(f"KITSEAM SUMMARY: {len([s for s in RES['lines'] if s.startswith('GATE')])} gates, "
      f"{len([s for s in RES['lines'] if s.startswith('CONTROL')])} controls, bad {len(bad)}")
for b in bad:
    print("BAD:", b)
sys.exit(1 if bad else 0)
