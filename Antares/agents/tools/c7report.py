"""c7 C1 gate packet report (ruling-c7-final §2-§4, §6; dispute1-3 rulings): computes every row, every must-fail control and
every must-pass positive from the c7packet.py probe outputs ($P/work/<tag>) and writes $P/report.md / report.json.

  python3 c7packet.py probes && python3 c7report.py
"""
import json, math, re, sys, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import c7packet as K

W, P, S7, S6 = K.W, K.P, K.S7, K.S6
F, XO, DX, fx, ux = K.F, K.XO, K.DX, K.fx, K.ux
ROWS, CTLS, NOTES, DISPUTES = [], [], [], []


def row(gate, rid, value, thr, ok, note="", kind="row"):
    r = {"gate": gate, "id": rid, "value": value, "thr": thr, "ok": bool(ok), "note": note}
    ROWS.append(r) if kind == "row" else None
    return r


def ctl(gate, cid, expect, rows, note=""):
    """rows: the row dicts evaluated on the control's data (not appended to ROWS). expect FAIL: some row fails."""
    rows = rows if isinstance(rows, list) else [rows]
    failed = [r for r in rows if not r["ok"]]
    got = "FAIL" if failed else "PASS"
    shown = failed if failed else rows
    CTLS.append({"gate": gate, "id": cid, "expect": expect, "got": got, "ok": got == expect, "note": note,
                 "rows": [f"{r['id']} = {fmt(r['value'])} ({r['thr']})" for r in shown[:3]]})


def fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}" if abs(v) < 1e-3 and v != 0 else f"{v:.4f}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(fmt(x) for x in v) + "]"
    return str(v)


def lr(f):
    return {L: f(L) for L in "LR"}


pr, dump = K.pr, K.dump
try:
    C6A, T3A = pr("c6_a"), pr("t3_a")
except FileNotFoundError:                     # partial work dir (c7corner scoring): the full packet needs both
    C6A = T3A = None


# =========================================================================================== G-AX
def ax_rows(p, tag="T3", mk=True):
    R = []
    a = p["ax"]; c6 = C6A["ax"]
    for L in "LR":
        x = a[L]["rim_circle_xz"][0]
        R.append(row("G-AX", f"{L} rear axle x", x, "38.367100 ± 0.01", abs(x - 38.3671) <= 0.01, kind=tag))
        R.append(row("G-AX", f"{L} pivot x - axle", a[L]["pivot"][0] - x, "|.| ≤ 0.01", abs(a[L]["pivot"][0] - x) <= 0.01, kind=tag))
        wb = x - a[L]["front_tyre_circle_xz"][0]
        R.append(row("G-AX", f"{L} wheelbase", wb, "87.300 ± 0.01", abs(wb - 87.300) <= 0.01, kind=tag))
        fr = a[L]["front_tyre_circle_xz"][0]
        R.append(row("G-AX", f"{L} front axle x", fr, "-48.9329 ± 0.001", abs(fr + 48.9329) <= 0.001, kind=tag))
        dy = a[L]["tyre_y_centre"] - c6[L]["tyre_y_centre"]; dz = a[L]["rim_circle_xz"][1] - c6[L]["rim_circle_xz"][1]
        R.append(row("G-AX", f"{L} Δy tyre centre vs c6", dy, "|.| ≤ 0.01", abs(dy) <= 0.01, kind=tag))
        R.append(row("G-AX", f"{L} Δz axle vs c6", dz, "|.| ≤ 0.01", abs(dz) <= 0.01, kind=tag))
        R.append(row("G-AX", f"{L} tyre/rim eccentricity", a[L]["ecc"], "≤ 0.05", a[L]["ecc"] <= 0.05, kind=tag))
    return R


RIGID = [f"{L} rear {n}" for L in "LR" for n in ("tyre", "rim lip", "wheel nuts", "brake disc", "disc hat", "lug floors", "axle carrier",
                                                   "inner arch liner", "wheel tub", "wheel well", "wheelhouse web")]
BOOL = [f"{L} rear perforated wheel face" for L in "LR"]


def rigid_rows(D7, D6, names, tag):
    R = []
    for n in names:
        if n + "|BV" not in D7.files:
            continue
        A, B = D7[n + "|BV"], D6[n + "|BV"]
        same_topo = A.shape == B.shape and np.array_equal(D7[n + "|BL"], D6[n + "|BL"]) and np.array_equal(D7[n + "|BC"], D6[n + "|BC"])
        d = float(np.abs(A - B - [DX, 0, 0]).max()) if same_topo else float("inf")
        R.append(row("G-AX rigid", f"{n} base vs c6+DX", d, "≤ 1e-5, equal polygons", same_topo and d <= 1e-5, kind=tag))
        Ae, Be = D7[n + "|V"], D6[n + "|V"]
        de = float(np.abs(Ae - Be - [DX, 0, 0]).max()) if Ae.shape == Be.shape else float("inf")
        R.append(row("G-AX rigid", f"{n} evaluated vs c6+DX", de, "≤ 1e-4", de <= 1e-4, kind=tag))
    return R


def tw_row(gate, p, key, thr=1e-4, tag="row", area=False):
    t = p["tw"][key]
    v = max(t["a_to_b"], t["b_to_a"])
    R = [row(gate, f"{key} two-way", v, f"≤ {thr:g}", v <= thr, f"n {t['n']}", kind=tag)]
    if area:
        ra = abs(t["area"] - t["area_base"]) / t["area_base"]
        R.append(row(gate, f"{key} area rel", ra, "≤ 1e-4", ra <= 1e-4, kind=tag))
    return R


def open_rows(p, tag="row"):
    R = []
    for L in "LR":
        o = p["open"][L]
        for part in ("wheel spindle", "wheel race"):
            if not o.get(part):
                R.append(row("G-AX open", f"{L} {part} present", 0, "present", False, kind=tag)); continue
            x = o[part]["centre_xz"][0]
            R.append(row("G-AX open", f"{L} {part} centre x", x, "38.367100 ± 0.01", abs(x - 38.3671) <= 0.01, kind=tag))
    return R


def sec_ax():
    ax_rows(T3A)
    D7, D6 = dump("dump_t3"), dump("dump_c6")
    rigid_rows(D7, D6, RIGID, "row")
    tw = pr("tw_t3")
    for n in BOOL:
        tw_row("G-AX rigid", tw, f"{n[0]} perforated wheel face", area=True)
    open_rows(pr("o_c7"))
    # controls
    ctl("G-AX", "a: c6 itself as candidate (axle 40.115)", "FAIL", ax_rows(C6A, "c"))
    ctl("G-AX", "b: rear wheel group −0.045", "FAIL", ax_rows(pr("ax_b"), "c"))
    ctl("G-AX", "c: pivot empty left at the c6 x", "FAIL", ax_rows(pr("ax_c"), "c"))
    ctl("G-AX", "d: opening spindle left at c6 x", "FAIL", open_rows(pr("ax_d"), "c"))
    ctl("G-AX", "e: c6 with only the L wheel moved by DX", "FAIL", ax_rows(pr("ax_e"), "c"))
    ctl("G-AX", "f: rear tyre radial +0.05 (tyre not rigid)", "FAIL", rigid_rows(dump("ax_f"), D6, [f"{L} rear tyre" for L in "LR"], "c"))
    ctl("G-AX", "g: liner +3e-4 in x (evaluated)", "FAIL", rigid_rows(dump("ax_g"), D6, [f"{L} rear inner arch liner" for L in "LR"], "c"))
    ctl("G-AX", "positive: c6 vs c6 perforated face two-way", "PASS",
        [r for n in BOOL for r in tw_row("G-AX rigid", pr("tw_c6"), f"{n[0]} perforated wheel face", tag="c", area=True)])
    oc6 = pr("o_c6")
    for L in "LR":
        a, b = pr("o_c7")["open"][L], oc6["open"][L]
        for k in ("spindle x race", "race x hub plate", "race x carrier"):
            row("G-FIT open", f"{L} {k} min (c7 / opening c6 {b[k]['min']:.4f})", a[k]["min"], "≥ 0.40 running; = c6 otherwise",
                (a[k]["min"] >= 0.40 if k == "spindle x race" else abs(a[k]["min"] - b[k]["min"]) <= 1e-4) and a[k]["overlap"] == 0)
        row("G-SEAT", f"{L} spindle>carrier seat area", a["spindle>carrier"]["area"], "> 0 (seat)", a["spindle>carrier"]["area"] > 0)
        row("G-SEAT", f"{L} stem x spindle (named temporary contact)", a["stem x spindle"]["min"], "= opening c6",
            abs(a["stem x spindle"]["min"] - b["stem x spindle"]["min"]) <= 1e-4 and a["stem x spindle"]["overlap"] == b["stem x spindle"]["overlap"])
    sd = pr("seat_d")["open"]
    ctl("G-SEAT", "d: bearing (race) deleted", "FAIL", open_rows(pr("seat_d"), "c") +
        [row("G-FIT open", f"{L} race present", int(bool(sd[L].get("wheel race"))), "present", bool(sd[L].get("wheel race")), kind="c") for L in "LR"])


# =========================================================================================== G-QFACET
def sec_qfacet():
    txt = (P / "qfacet/qf_window.log").read_text()
    m = re.findall(r"== t3 exclude 0\.02\n(L over2 \d+ max ([\d.]+) n \d+)\n(R over2 \d+ max ([\d.]+) n \d+)", txt)
    jl, jr = float(m[0][1]), float(m[0][3])
    for L, j in (("L", jl), ("R", jr)):
        row("G-QFACET", f"{L} max normal jump x 48–56, z QF+0.02–29, filler disc out", j, "≤ 2° (pass-only)", j <= 2.0,
            "qfacet/qf_window.log")
    s = re.findall(r"== t3 exclude -9\nL over2 \d+ max ([\d.]+)", txt)
    NOTES.append(f"G-QFACET: with the z ≥ QF edge row included the max jump is {float(s[0]):.2f}° — the ruled crease edge at z 18.298–18.304 "
                 "(also present in T1q / T1), not a facet; the pass-only window starts at QF + 0.02. Chord error: T2 0.0028 (ruled), "
                 "no re-measure in this packet (no stations geometry identical to T1q in the window: n 332 / 331 faces, same max).")


# =========================================================================================== G-BUMPEND
BUMP = ["Rear bumper cover", "Rear bumper rubber moulding", "Rear bumper rubbing strip", "Rear groove web", "Rear groove web.001"]


def _nrm(V, T):
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); l = np.linalg.norm(c, axis=1, keepdims=True)
    return c / np.where(l == 0, 1, l), V[T].mean(1)


def bump_rows(D7, tag="row"):
    """D7: candidate dump (control dumps hold only the mutated part; the others are taken from the T3 dump)"""
    D6, DT = dump("dump_c6"), dump("dump_t3")
    get = lambda n, k: D7[n + "|" + k] if n + "|" + k in D7.files else DT[n + "|" + k]
    R = []
    worst = {"base": (0.0, ""), "ev": (0.0, ""), "jump": (0.0, "")}
    for n in BUMP:
        B6, B7 = D6[n + "|BV"], get(n, "BV")
        m = B6[:, 0] >= fx(58.0)
        if m.any():
            d = float(np.abs(B7[m] - B6[m]).max())
            worst["base"] = max(worst["base"], (d, n))
        E6, E7 = D6[n + "|V"], get(n, "V"); T6, T7 = D6[n + "|T"], get(n, "T")
        if E6.shape != E7.shape or not np.array_equal(T6, T7):
            worst["jump"] = (float("inf"), n + " topology differs"); continue
        me = E6[:, 0] >= fx(58.0)
        if me.any():
            worst["ev"] = max(worst["ev"], (float(np.abs(E7[me] - E6[me]).max()), n))
        # normal jump along the fade (design x 53.15-58): change of each neighbouring-face dihedral against c6
        N6, C6c = _nrm(E6, T6); N7, C7c = _nrm(E7, T7)
        inw = lambda C: (C[:, 0] >= fx(53.15)) & (C[:, 0] <= fx(58.0))
        m = inw(C6c) | inw(C7c)
        Ed = {}
        for i in np.nonzero(m)[0]:
            t = T7[i]
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                Ed.setdefault((min(a, b), max(a, b)), []).append(i)
        for fs in Ed.values():
            if len(fs) == 2:
                i, j = fs
                dj = abs(math.degrees(math.acos(np.clip(N7[i] @ N7[j], -1, 1))) - math.degrees(math.acos(np.clip(N6[i] @ N6[j], -1, 1))))
                if dj > worst["jump"][0]:
                    worst["jump"] = (dj, f"{n} at x {fmt(C7c[i][0])}")
    R.append(row("G-BUMPEND", "bumper parts pre-warp x ≥ 58 base vs c6", worst["base"][0], "≤ 1e-5", worst["base"][0] <= 1e-5, worst["base"][1], kind=tag))
    R.append(row("G-BUMPEND", "bumper parts x ≥ 58 evaluated vs c6", worst["ev"][0], "≤ 5e-4", worst["ev"][0] <= 5e-4, worst["ev"][1], kind=tag))
    R.append(row("G-BUMPEND", "normal jump change along the fade 53.15–58 (dihedral vs c6)", worst["jump"][0], "≤ 2°", worst["jump"][0] <= 2.0,
                 worst["jump"][1], kind=tag))
    return R


def sec_bumpend():
    bump_rows(dump("dump_t3"))
    ctl("G-BUMPEND", "a: +0.10 z at pre-warp x 58.5", "FAIL", bump_rows(dump("be_a"), "c"))
    ctl("G-BUMPEND", "b: +1e-3 z on one vertex at x 60", "FAIL", bump_rows(dump("be_b"), "c"))


# =========================================================================================== G-TRIM
def trim_rows(p, tag="row"):
    R = []
    for L in "LR":
        pa = p["pairs"]
        for t in ("rubbing strip", "strip chrome"):
            for f in ("rear rolled arch lip", "rear arch flange"):
                v = pa[f"{L} rear door {t} x {L} {f}"]
                R.append(row("G-TRIM", f"{L} {t} x {f} clearance", v["min"], "≥ 0.40 design (0.408 fin), ≥ 0.32 actual, 0 overlap",
                             v["overlap"] == 0 and v["min"] >= 0.40 * F, kind=tag))
        e = p["ext"]
        rel = ux(e[f"{L} rear door rubbing strip"]["xmax"]) - ux(e[f"{L} rear door strip chrome"]["xmax"])
        R.append(row("G-TRIM", f"{L} strip end − chrome end (design)", rel, "0.350 ± 0.01", abs(rel - 0.350) <= 0.01, kind=tag))
    return R


def sec_trim():
    trim_rows(T3A)
    ctl("G-TRIM", "a: chrome end to 27.7 design", "FAIL", trim_rows(pr("trim_a"), "c"))
    ctl("G-TRIM", "b: strip + chrome ends to 28.050 design", "FAIL", trim_rows(pr("trim_b"), "c"))
    ctl("G-TRIM", "c: strip end +0.30", "FAIL", trim_rows(pr("trim_c"), "c"))


# =========================================================================================== G-STOCK
def stock_rows(p, tag="row"):
    R = []
    for L in "LR":
        s = p["stock"]
        v = s[f"{L} roll+flange"]["min_thick"]
        R.append(row("G-STOCK", f"{L} roll+flange min stock", v, "≥ 0.45", v >= 0.45, f"at {fmt(s[f'{L} roll+flange']['at'])}", kind=tag))
        for o in ("rear rolled arch lip", "rear arch flange"):
            c = s[f"{L} {o}"]["components"]
            R.append(row("G-STOCK", f"{L} {o} components", c, "= 1", c == 1, kind=tag))
        a = s[f"{L} rear rolled arch lip > {L} rear arch flange"]["area"]
        R.append(row("G-STOCK", f"{L} roll>flange seat area", a, "> 0", a > 0, kind=tag))
    return R


def sec_stock():
    stock_rows(T3A)
    c6 = C6A["stock"]
    NOTES.append(f"G-STOCK c6 reference: L/R roll+flange {c6['L roll+flange']['min_thick']:.4f} / {c6['R roll+flange']['min_thick']:.4f}.")
    ctl("G-STOCK", "a: flange outer stations to r = AR + 0.30", "FAIL", stock_rows(pr("st_a"), "c"),
        "trivial: T3 already below 0.45")
    ctl("G-STOCK", "b: roll moved 5 off the flange (disconnected)", "FAIL", stock_rows(pr("st_b"), "c"))


# =========================================================================================== G-SEAT
def seat_rows(p, tag="row"):
    R = []
    s = p["seat"]
    for L in "LR":
        for k in ("rear inner arch liner >> rear axle carrier", "rear inner arch liner >> rear wheelhouse web",
                  "rear wheelhouse web >> rear wheel tub", "rear axle carrier >> rear wheelhouse web"):
            a = (s.get(f"{L} {k}") or {"area": 0.0})["area"]; b = C6A["seat"][f"{L} {k}"]["area"]
            R.append(row("G-SEAT", f"{L} {k} area (c6 {b:.2f})", a, "> 0 same-group seat", a > 0, kind=tag))
        for k in ("roll>flange", "flange>roll"):
            v = s.get(f"{L} {k}") or {"tris": 0, "area": 0.0}
            R.append(row("G-SEAT", f"{L} {k} tris", v["tris"], "≥ 14 and area > 0", v["tris"] >= 14 and v["area"] > 0, kind=tag))
    return R


def sec_seat():
    seat_rows(T3A)
    ctl("G-SEAT", "a: liner deleted (liner→carrier/web seats)", "FAIL", seat_rows(pr("seat_a"), "c"))
    ctl("G-SEAT", "c: liner subdivided ×2 and moved 0.5 off its seat", "FAIL", seat_rows(pr("seat_c"), "c"))
    NOTES.append("G-SEAT (b) lamp pair 14 → 12 and the 12 lamp pairs / tier totals are run in the legacy-c6 lane (rear.py 1g seat rows).")


# =========================================================================================== G-FIT / motion
WF_THR = 0.40


def fit_rows(p, tag="row"):
    R = []
    f = p["fit"]
    for L in "LR":
        for k, thr in (("rear door card x {L} rear arch flange", 0.32), ("rear door skin x {L} rear arch flange", 0.32),
                       ("rear door card x {L} rear wheel tub", 0.32), ("rear door skin x {L} rear rolled arch lip", 0.32),
                       ("rear door skin x {L} rear wheel tub", 0.32), ("rear door card x {L} rear rolled arch lip", 0.32)):
            kk = f"{L} " + k.replace("{L}", L)
            v = f[kk]
            R.append(row("G-FIT", f"{kk} clearance", v["min"], f"≥ {thr} non-landing shut, 0 overlap", v["overlap"] == 0 and v["min"] >= thr, kind=tag))
    return R


def wheelfit_rows(p, tag="row"):
    R = []
    for L in "LR":
        for k, v in p["wheelfit"].items():
            if k.startswith(L + " ") and not k.endswith("rear wheel well"):
                R.append(row("G-FIT wheel", f"{k}", v["min"], "≥ 0.40, 0 overlap", v["overlap"] == 0 and v["min"] >= WF_THR, kind=tag))
    return R


def sweep_rows(p, tag="row"):
    R = []
    for L in "LR":
        sw = p["sweep"][L]["angles"]
        worst = min(((v["min"], a, k) for a, d in sw.items() for k, v in d.items()), key=lambda t: t[0])
        ov = sum(v["overlap"] for d in sw.values() for v in d.values())
        R.append(row("G-FIT motion", f"{L} door 0–34° sweep: overlap tris / worst min", [ov, worst[0]], "0 overlap",
                     ov == 0, f"worst {worst[2]} at {worst[1]}°", kind=tag))
        piv = p["sweep"][L]["pivot"]; piv6 = pr("c6_d")["sweep"][L]["pivot"]
        dp = float(np.abs(np.array(piv) - piv6).max())
        R.append(row("G-FIT motion", f"{L} door pivot vs c6", dp, "unchanged (≤ 1e-5)", dp <= 1e-5, kind=tag))
    return R


def sec_fit():
    fit_rows(T3A); wheelfit_rows(pr("t3_d")); sweep_rows(pr("t3_d"))
    ww = {k: v["min"] for k, v in pr("t3_d")["wheelfit"].items() if k.endswith("wheel well")}
    ww6 = {k: v["min"] for k, v in pr("c6_d")["wheelfit"].items() if k.endswith("wheel well")}
    NOTES.append("G-FIT wheel: pairs with the rear wheel well are internal to the rigid wheel group (the well moves with the wheel, §2) and "
                 f"not judged; T3 {fmt(list(ww.values()))} = c6 {fmt(list(ww6.values()))}.")
    for L in "LR":
        v = T3A["rockwheel"][L]
        row("G-FIT wheel", f"{L} rocker to rear wheel", v, "≥ 0.45", v >= 0.45)
    ctl("G-FIT", "a: c6 wheel moved DX with the c6 arch (tyre in the old tub)", "FAIL", wheelfit_rows(pr("fit_a"), "c"))
    ctl("G-FIT", "b: flange out +0.12", "FAIL", fit_rows(pr("fit_b"), "c"))
    ctl("G-FIT", "e: flange out +0.08 (non-landing shut < 0.32)", "FAIL", fit_rows(pr("fit_e"), "c"))
    ctl("G-FIT", "c: 0.4 catch box in the door path at 17°", "FAIL", sweep_rows(pr("fit_c"), "c"))
    ctl("G-FIT", "ev T1 card (dispute1 1a)", "FAIL", fit_rows(pr("ev_t1"), "c"))
    ctl("G-FIT", "ev T1x card at flange |Y| − 2.60 (dispute1 1b)", "FAIL", fit_rows(pr("ev_t1x"), "c"))
    ctl("G-FIT", "ev card16: T3 with the card stations back at 16 columns (dispute1 1c)", "FAIL", fit_rows(pr("ev_card16"), "c"),
        "scratch build packet/ctl/card16 (T1z itself has the rocker change; see DISPUTE)")
    ctl("G-FIT", "positive: c6 own wheel fit (c6_d)", "PASS", wheelfit_rows(pr("c6_d"), "c") + sweep_rows(pr("c6_d"), "c"))


# =========================================================================================== G-ROCKEND / G-FLOOREND / G-SEETHRU
EDGE180 = lambda ax: ax - 11.6     # arch 180° edge (design)


def rock_rows(p, ax=K.AX7, tag="row"):
    R = []
    for L in "LR":
        v = ux(p["ext"][f"{L} rocker"]["xmax"]) - EDGE180(ax)
        R.append(row("G-ROCKEND", f"{L} rocker end − arch 180° edge (design)", v, "−0.200 ± 0.01", abs(v + 0.200) <= 0.01, kind=tag))
    return R


def floor_rows(p, ax=K.AX7, tag="row"):
    R = []
    e = p["ext"]
    cf = ux(e["Cabin floor"]["xmax"]); pan0 = ux(e["Rear floor pan"]["xmin"])
    v = cf - (ax - 11.509)   # arch edge at z 7.9 design: AX - sqrt(11.6^2 - (9.35-7.9)^2)
    v = cf - (ax - math.sqrt(11.6 ** 2 - (9.35 - 7.9) ** 2))
    R.append(row("G-FLOOREND", "cabin floor end − arch edge at z 7.9 (design)", v, "−1.291 ± 0.01", abs(v + 1.291) <= 0.01, kind=tag))
    w = pan0 - cf
    R.append(row("G-FLOOREND", "pan front edge − cabin floor end (design)", w, "−0.500 ± 0.01", abs(w + 0.500) <= 0.01, kind=tag))
    pe = ux(e["Rear floor pan"]["xmax"]) - ux(C6A["ext"]["Rear floor pan"]["xmax"])
    R.append(row("G-FLOOREND", "pan rear end vs c6", pe, "≤ 1e-5", abs(pe) <= 1e-5, kind=tag))
    return R


def nog_rows(p, tag="row"):
    return [row("G-SEETHRU", f"{L} background px through the floor (no-glass camera)", p["nog"][L]["background"], "= 0",
                p["nog"][L]["background"] == 0, f"{p['nog'][L]['rays']} rays", kind=tag) for L in "LR"]


def sec_ends():
    rock_rows(T3A)
    tw = pr("tw_t3")
    for L in "LR":
        tw_row("G-ROCKEND", tw, f"{L} rocker end cap", thr=1e-4)
        tw_row("G-REGRESS", tw, f"{L} rocker fwd of 27.0", thr=1e-5)
    floor_rows(T3A); tw_row("G-FLOOREND", tw, "Rear floor pan x>=27.6", thr=1e-4)
    nog_rows(pr("t3_b"))
    c6r = [ux(C6A["ext"][f"{L} rocker"]["xmax"]) - EDGE180(K.AX6) for L in "LR"]
    NOTES.append(f"G-ROCKEND c6 relation {c6r[0]:+.4f} / {c6r[1]:+.4f} (c6 end 29.0 vs 180° edge 29.2).")
    ctl("G-ROCKEND", "a: T1z (rocker end left at c6 29.0)", "FAIL", rock_rows(pr("ev_t1z"), tag="c"))
    ctl("G-ROCKEND", "b: rocker end +0.5 (27.786)", "FAIL", rock_rows(pr("rk_b"), tag="c"))
    ctl("G-ROCKEND", "c: rocker end cap +0.10 z (cap two-way)", "FAIL", tw_row("G-ROCKEND", pr("tw_rk_c"), "L rocker end cap", tag="c") +
        tw_row("G-ROCKEND", pr("tw_rk_c"), "R rocker end cap", tag="c"))
    ctl("G-FLOOREND", "a: T2 (cabin floor x1 28.0)", "FAIL", floor_rows(pr("ev_t2"), tag="c"))
    ctl("G-FLOOREND", "b: T2a (pan x0 27.5, overlap row)", "FAIL", floor_rows(pr("ev_t2a"), tag="c"))
    ctl("G-FLOOREND", "c: pan rear end +0.10", "FAIL", floor_rows(pr("fl_c"), tag="c") + tw_row("G-FLOOREND", pr("tw_fl_c"), "Rear floor pan x>=27.6", tag="c"))
    ctl("G-SEETHRU", "T2a (1.21 floor hole)", "FAIL", nog_rows(pr("ev_t2a"), "c"))
    ctl("G-FLOOREND", "positive: c6 vs c6 pan / rocker two-way", "PASS",
        tw_row("G-FLOOREND", pr("tw_c6"), "Rear floor pan x>=27.6", tag="c") + tw_row("G-ROCKEND", pr("tw_c6"), "L rocker end cap", tag="c"))


# =========================================================================================== G-FOLLOW + clause SF
BENCH = re.compile(r"Rear bench (back|cushion)")
# dispute3 table: derived / follower parts (judged by their own rows), the shut flange under clause SF, the bench exempt by name
FOLLOWERS = re.compile(r"[LR] (rear arch flange|quarter sliver|rear rolled arch lip)|Rear bumper (cover|rubber moulding)")
SFN = re.compile(r"[LR] rear shut flange")


def follow_rows(p, tag="row", full=True):
    R = []
    f6 = C6A["follow"]
    bad = []
    for n, (ins, band) in p["follow"].items():
        b = f6.get(n, [0, 0])
        if (ins > b[0] or band > b[1]) and not (BENCH.fullmatch(n) or FOLLOWERS.fullmatch(n) or SFN.fullmatch(n)):
            bad.append((n, ins, band, b))
    R.append(row("G-FOLLOW", "parts with inside/band count above c6 (derived/follower/SF/bench by name)", len(bad), "= 0", not bad,
                 "; ".join(f"{n} {i}/{b} vs c6 {c[0]}/{c[1]}" for n, i, b, c in bad[:4]), kind=tag))
    for L in "LR":
        k = f"{L} rear shut flange"
        ins = p["follow"].get(k, [0, 0])[0]
        R.append(row("G-FOLLOW SF", f"{L} SF1 shut flange inside count (c6 {f6[k][0]})", ins, "≤ c6", ins <= f6[k][0], kind=tag))
    if "shut" in p:
        for L in "LR":
            s, s6 = p["shut"][L], C6A["shut"][L]
            R.append(row("G-FOLLOW SF", f"{L} shut clear (c6 {s6['clear']:.4f})", s["clear"], "≥ 0.2178 (SF)", s["clear"] >= 0.2178, kind=tag))
            R.append(row("G-FOLLOW SF", f"{L} shut vertices inside the flange", s["inside_flange"], "= 0", s["inside_flange"] == 0, kind=tag))
    if "vis" in p:
        v6 = pr("c6_b")["vis"]
        for k, v in p["vis"].items():
            R.append(row("G-FOLLOW SF", f"vis {k} (c6 {v6[k]})", v, "≤ c6", v <= v6[k], kind=tag))
    return R


def sec_follow():
    follow_rows({**T3A, "vis": pr("t3_b")["vis"]})
    f6 = C6A["follow"]
    ex = [f"{n} {v[0]}/{v[1]} (c6 {f6[n][0]}/{f6[n][1]})" for n, v in T3A["follow"].items()
          if (BENCH.fullmatch(n) or FOLLOWERS.fullmatch(n) or SFN.fullmatch(n)) and (v[0] > f6[n][0] or v[1] > f6[n][1])]
    NOTES.append("G-FOLLOW counts above c6 on named parts, judged elsewhere (dispute3 table: derived / rigid follower / clause SF / bench exempt): "
                 + "; ".join(ex) + ". Shut-flange band rise 38 vs 26: reason 'crown under the fixed shut column', next item c9.")
    ctl("G-FOLLOW", "a: T2 (cabin floor)", "FAIL", follow_rows(pr("ev_t2"), "c"))
    ctl("G-FOLLOW", "b: T1z (rocker)", "FAIL", follow_rows(pr("ev_t1z"), "c"))
    ctl("G-FOLLOW SF", "c: shut flange bottom −0.60 z", "FAIL", follow_rows(pr("fo_c"), "c"))
    ctl("G-FOLLOW SF", "d2: shut flange face pushed outboard 1.30 (q34 hit)", "FAIL", follow_rows(pr("fo_d2"), "c"),
        "replaces d (+0.30), which cannot reach the q34 window")
    fd = follow_rows(pr("fo_d"), "c")
    NOTES.append("G-FOLLOW SF control d as ruled (+0.30 outboard on the shut flange): " +
                 ("FAILs its rows" if any(not r["ok"] for r in fd) else "PASSES every row — it cannot reach the q34 window (≥ 0.82 behind the quarter); "
                  "d2 (+1.30) is run in its place, see DISPUTE"))
    t2 = pr("ev_t2"); k = "Cabin floor"
    ctl("G-FOLLOW SF", "e: clause SF applied to the cabin floor in T2 (item 1)", "FAIL",
        [row("G-FOLLOW SF", f"T2 cabin floor SF1 inside (c6 {C6A['follow'][k][0]})", t2["follow"][k][0], "≤ c6",
             t2["follow"][k][0] <= C6A["follow"][k][0], kind="c")])
    ctl("G-FOLLOW", "positive: c6 vs c6", "PASS", follow_rows({**C6A, "vis": pr("c6_b")["vis"]}, "c"))


# =========================================================================================== G-CUT / D-CUT / kerf / ledge
SIDE = json.loads((K.REF / "audit_sidecar.json").read_text())["sections"]
CAMA = K.cam(K.CAM_AUD)
CC = np.array([fx(K.AX7), K.ARC_Z * F])                                  # T3 arch centre, finished xz
G = K.G; ZC7 = G["zc"]; AA = round(G["a_arch"], 3)        # candidate corner (c7geom)
FIXED = ("rear rolled arch lip", "rear arch flange", "quarter sliver", "rear quarter", "rear shut flange")
DOOR = ("rear door skin",)


def _ringd(tag, L):
    d = np.load(W / tag / f"ring_{L}.npz"); j = pr(tag)
    inv = {v: k[2:] for k, v in j["names_idx"].items()}
    return d["A"], d["R"], d["ID"], d["Y"], inv, j["ring"]["c"]


def kerf_out(tag, L):
    """fixed edge inside (small r), dark kerf, door skin outside: [angle, r_fixed, r_door, |y| door] (midpoint edges)."""
    A, R, ID, Y, inv, c = _ringd(tag, L); out = []
    for i, a in enumerate(A):
        nm = [inv.get(x, "") for x in ID[i]]; y = Y[i]
        ks = [k for k in range(len(R)) if nm[k] in DOOR]
        if not ks:
            out.append((a, np.nan, np.nan, np.nan)); continue
        k1 = ks[0]; ysk = y[k1]; kf = None
        for k in range(k1 - 1, -1, -1):
            if nm[k] in FIXED and y[k] >= ysk - 0.3:
                kf = k; break
        rf = (R[kf] + R[kf + 1]) / 2 if kf is not None else np.nan
        out.append((a, rf, (R[k1 - 1] + R[k1]) / 2, ysk))
    return np.array(out, float), np.asarray(c, float)


def kerf_in(tag, L):
    """door skin inside (small r), dark, fixed outside (corner and vertical scans)."""
    A, R, ID, Y, inv, c = _ringd(tag, L); out = []
    for i, a in enumerate(A):
        nm = [inv.get(x, "") for x in ID[i]]; y = Y[i]
        if nm[0] not in DOOR:
            out.append((a, np.nan, np.nan, np.nan)); continue
        k1 = 0
        while k1 + 1 < len(R) and nm[k1 + 1] in DOOR:
            k1 += 1
        ysk = y[k1]; kf = None
        for k in range(k1 + 1, len(R)):
            if nm[k] in FIXED and y[k] >= ysk - 0.3:
                kf = k; break
            if nm[k] in DOOR:
                break
        out.append((a, (R[k1] + R[k1 + 1]) / 2, (R[kf - 1] + R[kf]) / 2 if kf is not None else np.nan, ysk))
    return np.array(out, float), np.asarray(c, float)


def centreline(arc, corner, vert, dr=0.0):
    """kerf centreline polyline in finished xz, z-sorted, plus the door-skin |y| at each point."""
    P = []
    e, c = arc
    for a, rf, rd, ys in e:
        if np.isfinite(rf) and np.isfinite(rd):
            r = (rf + rd) / 2 + dr; t = math.radians(a); P.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t), ys))
    for e, c in (corner, vert):
        for a, rd, rf, ys in e:
            if np.isfinite(rf) and np.isfinite(rd):
                r = (rf + rd) / 2; t = math.radians(a); P.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t), ys))
    P = np.array(sorted(P, key=lambda p: p[1]))
    return P


def pick_dev(Pl, uv, radial):
    """back-project a pick onto y = −(model door-skin |y| there), iterating; radial (about CC) or horizontal deviation, model − photo."""
    ys = 27.5
    for _ in range(4):
        X = K.backproject(CAMA, [uv], -ys)[0]; q = np.array([X[0], X[2]])
        if radial:
            a = math.atan2(q[1] - CC[1], q[0] - CC[0])
            ang = np.arctan2(Pl[:, 1] - CC[1], Pl[:, 0] - CC[0]); rr = np.hypot(Pl[:, 0] - CC[0], Pl[:, 1] - CC[1])
            o = np.argsort(ang); rm = float(np.interp(a, ang[o], rr[o])); ys = float(np.interp(a, ang[o], Pl[o, 2]))
            dev = rm - float(np.hypot(*(q - CC)))
        else:
            xm = float(np.interp(q[1], Pl[:, 1], Pl[:, 0])); ys = float(np.interp(q[1], Pl[:, 1], Pl[:, 2]))
            dev = xm - q[0]
    return dev, q


TS = SIDE["t_shut"]["data"]
BIND = [tuple(p["pick"]) for p in TS["ruled_picks"] if tuple(p["pick"]) in {(2496, 1160), (2471, 1170), (2453, 1180), (2438, 1190)}]
UV = {tuple(p["pick"]): p["centre_uv"] for p in TS["ruled_picks"] + TS["appended_admitted"]}
UPPER = {(2521, 1150): "corner", (2530, 1130): "D", (2533, 1100): "C", (2536, 1060): "B", (2531, 1020): "upper", (2518, 990): "A"}
C0_OPEN = {"A": 3.19, "B": 1.98, "C": 1.25}


def model_cl(m, dr=0.0, L="L"):
    if m == "t3":
        return centreline(kerf_out("cut_t3k", L), kerf_in("cut_t3c", L), kerf_in("cutv_t3", L), dr)
    return centreline(kerf_out("cut_c6k", L), kerf_in("cutc_c6", L), kerf_in("cutv_c6", L), dr)


def photo_rows(Pl, tag, P6=None, targets=None):
    """targets: {pick: uv} (default the binding picks' refined centres)."""
    targets = targets or {k: UV[k] for k in BIND}
    dv = {k: pick_dev(Pl, uv, True)[0] for k, uv in targets.items()}
    a = np.abs(list(dv.values())); p95, mx = float(np.percentile(a, 95)), float(a.max())
    std = p95 <= 0.30 and mx <= 0.50
    R = [row("G-CUT", "photo kerf-centreline deviation per binding pick (model − photo, radial)", [round(v, 4) for v in dv.values()],
             "recorded", True, ", ".join(f"{k}" for k in dv), kind=tag),
         row("G-CUT", "photo row, standard p95 / max", [p95, mx], "≤ 0.30 / ≤ 0.50", std, kind="info")]
    ok = p95 <= 0.45 and mx <= 0.50
    R.append(row("G-CUT D-CUT", "photo row p95 / max (standard FAIL → pre-admitted D-CUT, OPEN bounded, next c9)" if not std else
                 "photo row p95 / max (standard)", [p95, mx], "standard ≤ 0.30/0.50, else D-CUT ≤ 0.45 / ≤ 0.50", ok if not std else True, kind=tag))
    if not std and P6 is not None:
        d6 = {k: pick_dev(P6, uv, True)[0] for k, uv in targets.items()}
        gain = [abs(d6[k]) - abs(dv[k]) for k in dv]
        R.append(row("G-CUT D-CUT", "per-pick gain over c6 |c6| − |c7| (c6 " + fmt([d6[k] for k in dv]) + ")", [round(g, 4) for g in gain],
                     "each ≥ 0.20", min(gain) >= 0.20, kind=tag))
    return R


def fixture_cl():
    """P1/P2 tangent fixture (design): cut circle Rc up to P1, straight to P2, then the old vertical return; kerf centre 0.20 inside."""
    P1, P2 = np.array([32.523506, 19.788368]), np.array([37.430642, 22.873543]); Ad = np.array([K.AX7, K.ARC_Z]); Rc = 12.33
    pts = []
    a1 = math.degrees(math.atan2(*(P1 - Ad)[::-1]))
    for a in np.arange(168.83, a1, -0.25):
        t = math.radians(a); pts.append(Ad + (Rc - 0.20) * np.array([math.cos(t), math.sin(t)]))
    d = (P2 - P1) / np.linalg.norm(P2 - P1); n = np.array([d[1], -d[0]])            # inward (toward the arch centre)
    n = n if np.dot(Ad - P1, n) > 0 else -n
    for s in np.linspace(0, 1, 60):
        pts.append(P1 + s * (P2 - P1) + 0.20 * n)
    for z in np.arange(P2[1], 30.0, 0.1):
        pts.append(np.array([P2[0] + 0.20, z]))
    P = np.array([[fx(x), z * F, 28.0] for x, z in pts])
    return P[np.argsort(P[:, 1])]


def _corner(AX, Rc):
    rc = G["rc"]; cx = 38.6 - rc
    zc = 9.35 + math.sqrt((Rc + rc) ** 2 - (AX - cx) ** 2)
    v = np.array([cx - AX, zc - 9.35]); tp = np.array([AX, 9.35]) + v / np.linalg.norm(v) * Rc
    return rc, cx, zc, tp


def rear_lo(x, AX=K.AX7, Rc=None, start=None, old=False):
    Rc = G["rc_cut"] if Rc is None else Rc
    if old:                                                   # c6 function, only AX moved: r 13.4 about (AX, 9.8), corner z 24.99
        if x <= (27.38 if start is None else start):
            return 7.2
        if x < 36.839:
            return 9.8 + math.sqrt(max(13.4 ** 2 - (x - AX) ** 2, 0))
        return 24.99 - math.sqrt(max(6.25 - (x - 36.1) ** 2, 0))
    rc, cx, zc, tp = _corner(AX, Rc)
    st = AX - Rc if start is None else start
    if x <= st:
        return 7.2
    if x < tp[0]:
        return 9.35 + math.sqrt(max(Rc ** 2 - (x - AX) ** 2, 0))
    return zc - math.sqrt(max(rc ** 2 - (x - cx) ** 2, 0))


def _slope_deg(f, x, h=1e-6):
    return math.degrees(math.atan((f(x + h) - f(x - h)) / (2 * h)))


def analytic_rows(tag, AX=K.AX7, start=None, old=False):
    f = lambda x: rear_lo(x, AX, start=start, old=old)
    Rc = G["rc_cut"]; tp = _corner(AX, Rc)[3][0]
    xt = 36.839 if old else tp
    st = (AX - Rc) if start is None else start
    R = []
    jump = f(st + 1e-9) - 7.2; lift = f(st + 0.04) - 7.2
    R.append(row("G-CUT", "(1) start jump (analytic 2.15)", jump, "= 2.15 ± 0.01", abs(jump - 2.15) <= 0.01, kind=tag))
    R.append(row("G-CUT", "(1) first-chord lift at start + 0.04 (ruled 3.142)", lift, "≤ 3.33 (c6 sampled lift)", lift <= 3.33, kind=tag))
    gap = abs(f(xt + 1e-9) - f(xt - 1e-9))
    R.append(row("G-CUT", f"(1) continuity at the tangent point x {xt:.6f}", gap, "≤ 1e-6", gap <= 1e-6, kind=tag))
    tj = abs(_slope_deg(f, xt + 1e-5) - _slope_deg(f, xt - 1e-5))
    R.append(row("G-CUT", "(1) tangent jump at the tangent point", tj, "≤ 2°", tj <= 2.0, kind=tag))
    # vertical join at x 38.6, z_c: corner slope → vertical
    sv = abs(90.0 - abs(_slope_deg(f, 38.6 - 1e-7, 1e-8)))
    R.append(row("G-CUT", "(1) tangent jump at the vertical join (x 38.6, z_c)", sv, "≤ 2°", sv <= 2.0, kind=tag))
    return R


def kerf_rows(m, tag, dr_fix=0.0):
    R = []
    for L in "LR":
        if m == "t3":
            ea, _ = kerf_out("cut_t3k", L); ec, _ = kerf_in("cut_t3c", L); ev, _ = kerf_in("cutv_t3", L)
        else:
            ea, _ = kerf_out("cut_c6k", L); ec, _ = kerf_in("cutc_c6", L); ev, _ = kerf_in("cutv_c6", L)
        wa = (ea[:, 2] - ea[:, 1] - dr_fix) / F; wc = (ec[:, 2] - ec[:, 1]) / F
        ok_v = np.isfinite(ev[:, 2]); wv = (ev[ok_v, 2] - ev[ok_v, 1]) / F
        cova = int(np.isfinite(wa).sum()); covc = int(np.isfinite(wc).sum())
        R.append(row("G-CUT kerf", f"{L} door-sector kerf, normal (design) min over {cova}/{len(wa)} angles {AA}–168.83°",
                     float(np.nanmin(wa)) if cova else float("nan"), "≥ 0.40 everywhere; full coverage",
                     cova == len(wa) and np.nanmin(wa) >= 0.40, f"at {ea[np.nanargmin(wa), 0]:.3f}°" if cova else "", kind=tag))
        R.append(row("G-CUT kerf", f"{L} door-sector kerf actual (finished) min / max", [float(np.nanmin(wa) * F), float(np.nanmax(wa) * F)] if cova else [float('nan')] * 2,
                     "0.32–0.50 (§4 door sector)", cova == len(wa) and np.nanmin(wa) * F >= 0.32 and np.nanmax(wa) * F <= 0.50, kind=tag))
        R.append(row("G-CUT kerf", f"{L} corner kerf, normal (design) min over {covc}/{len(wc)} angles", float(np.nanmin(wc)) if covc else float("nan"),
                     "≥ 0.40; full coverage", covc == len(wc) and np.nanmin(wc) >= 0.40,
                     f"at {ec[np.nanargmin(wc), 0]:.1f}° about ({G['cx']:.1f}, z_c)" if covc else "", kind=tag))
        R.append(row("G-CUT kerf", f"{L} vertical shut above z_c (design) min / max over {len(wv)} heights", [float(wv.min()), float(wv.max())],
                     "≥ 0.50 (stays 0.50)", wv.min() >= 0.50 - 1e-3, "pitch 0.002 finished; heights to the belt trim", kind=tag))
    return R


def ledge_rows(tag, extra=0.0):
    R = []
    for L in "LR":
        ec, _ = kerf_in("cut_t3c", L)
        i0 = int(np.argmin(np.abs(ec[:, 0]))); i1 = int(np.argmin(np.abs(ec[:, 0] + 1.0)))
        st = ec[i0, 2] + extra - ec[i1, 2]
        R.append(row("G-CUT ledge", f"{L} fixed-edge step at z_c (r at 0° − r at −1°, finished)", float(st), "≤ 0.11 finished, at z_c only",
                     st <= 0.11, kind=tag))
    return R


def sec_cut():
    analytic_rows("row")
    f2 = analytic_rows("info", K.AX7 + 0.5)
    s0, s1 = K.AX7 - G["rc_cut"], K.AX7 + 0.5 - G["rc_cut"]
    row("G-CUT", "(2) AX[1] +0.5 in memory: start moves", s1 - s0, "+0.500 ± 0.001", abs(s1 - s0 - 0.5) <= 0.001)
    tj = [r for r in f2 if "tangent jump" in r["id"]]
    row("G-CUT", "(2) AX[1] +0.5: corner re-solved, tangent jumps", [r["value"] for r in tj], "each ≤ 2°", all(r["ok"] for r in tj))
    kerf_rows("t3", "row")
    ledge_rows("row")
    P7, P6 = model_cl("t3"), model_cl("c6")
    photo_rows(P7, "row", P6)
    # OPEN corner / vertical picks (recorded; B and C ≤ c6 + 0.10 except where the ruled corner moves the edge)
    zc_f, zc6_f = ZC7 * F, 24.99 * F
    for pk, lab in UPPER.items():
        d7, q = pick_dev(P7, UV[pk], False); d6, _ = pick_dev(P6, UV[pk], False)
        moved = q[1] <= zc6_f + 1e-9
        fr = f" (C0 frozen c6 {C0_OPEN[lab]:+.2f})" if lab in C0_OPEN else ""
        if lab in ("B", "C") and not moved:
            row("G-CUT OPEN c9", f"{lab} {pk} horizontal kerf-centre deviation c7 (c6 {d6:+.4f}{fr})", d7, "≤ |c6| + 0.10", abs(d7) <= abs(d6) + 0.10,
                f"z {q[1]:.3f} above the c6 corner top {zc6_f:.3f}: edge not moved")
        else:
            row("G-CUT OPEN c9", f"{lab} {pk} horizontal kerf-centre deviation c7 (c6 {d6:+.4f}{fr})", d7, "recorded (OPEN to c9)", True,
                f"z {q[1]:.3f}" + (": inside the moved corner, recorded at measured c7 value" if moved else ""), kind="row")
    for pk in [tuple(p["pick"]) for p in TS["appended_admitted"]]:
        d7, q = pick_dev(P7, UV[pk], True)
        row("G-CUT", f"appended pick {pk} (diagnostic, pending co-sign)", d7, "recorded", True)
    # controls
    ctl("G-CUT", "a: start left at 27.38 with the new Rc (6.022 jump)", "FAIL", analytic_rows("c", start=27.38))
    ob = [r for r in analytic_rows("c", start=27.38, old=True) if "continuity" in r["id"] or "tangent jump at the tangent" in r["id"]]
    ctl("G-CUT", "b: old r 13.4 / z 9.8 function, only AX moved (continuity / tangency rows)", "FAIL", ob)
    miss = [r for r in ob if "continuity" in r["id"]][0]["value"]
    NOTES.append(f"G-CUT control b: the old function with only AX moved misses at 36.839 by {miss:.4f} (ruled 0.416; corner centre z 24.99, "
                 "circle r 13.4 about (AX7, 9.8)); it FAILs the continuity row either way.")
    ctl("G-CUT", "c: c6 as candidate (photo row)", "FAIL", photo_rows(P6, "c", P6))
    ctl("G-CUT", "c: c6 as candidate (kerf rows)", "FAIL", kerf_rows("c6", "c"))
    tr = json.loads((K.REF / "lines/photo-side.json").read_text())["lines"]["shut_door_RL_rear"]["pts"]
    tr = np.array(tr); o = np.argsort(tr[:, 1])
    wrong = {k: [float(np.interp(UV[k][1], tr[o, 1], tr[o, 0])), UV[k][1]] for k in BIND}
    ctl("G-CUT", "d: retired shut_door_RL_rear trace as the target", "FAIL", photo_rows(P7, "c", P6, wrong))
    ctl("G-CUT", "e: cut +0.20 design radial (+0.204 finished centreline)", "FAIL", photo_rows(model_cl("t3", 0.20 * F), "c", P6))
    fr = photo_rows(fixture_cl(), "c", P6)
    ctl("G-CUT", "f: P1/P2 tangent fixture (standard row)", "FAIL", [r for r in fr if "standard" in r["id"]] and
        [dict(r, ok=r["value"][0] <= 0.30 and r["value"][1] <= 0.50) for r in fr if "standard" in r["id"]])
    ctl("G-CUT", "f: P1/P2 tangent fixture (D-CUT)", "FAIL", [r for r in fr if r["gate"] == "G-CUT D-CUT"])
    # g: z-subtracted 0.40 sliver: normal gap at 165° = R − |p − c| for p on the circle shifted down 0.40
    Rd = K.AR + 0.33; t = math.radians(165.0)
    g = Rd + 0.40 - math.hypot((Rd + 0.40) * math.cos(t), (Rd + 0.40) * math.sin(t) - 0.40)
    ctl("G-CUT kerf", "g: z-subtracted (not normal) 0.40 offset", "FAIL",
        [row("G-CUT kerf", "normal kerf at 165° (design)", g, "≥ 0.40", g >= 0.40, kind="c")])
    ctl("G-CUT ledge", "0.25 step at z_c", "FAIL", ledge_rows("c", extra=0.25 * F - 0.10 * F))
    ctl("G-CUT", "positive: ruled T3 analytic function", "PASS", analytic_rows("c"))


# =========================================================================================== G-RING
RG, RQ = ("rear rolled arch lip", "rear arch flange"), ("rear quarter", "quarter sliver")
SECT = {"fore taper": (168.83, 177.995), "door": (AA, 168.83), "quarter": (50.42, AA), "aft taper": (41.25, 50.42)}


def ring_runs(tag, L):
    """per angle: [(label, r0, r1)] finished, midpoint edges; label G (lip/flange owned, at the skin |y|), Q (quarter skin),
    S (door skin), D (dark: no hit or recessed > 0.5 behind the skin), O:<name> (other)."""
    A, R, ID, Y, inv, c = _ringd(tag, L); h = (R[1] - R[0]) / 2; out = []
    for i, a in enumerate(A):
        nm = [inv.get(x, "") for x in ID[i]]; y = Y[i]
        sk = [y[k] for k in range(len(R)) if nm[k] in DOOR + RQ]; ref = float(np.median(sk)) if sk else 28.0
        lab = []
        for k in range(len(R)):
            n = nm[k]
            lab.append("D" if n == "" or not (y[k] >= ref - 0.5) else "S" if n in DOOR else "G" if n in RG else "Q" if n in RQ else "O:" + n)
        rr, s0 = [], 0
        for k in range(1, len(R) + 1):
            if k == len(R) or lab[k] != lab[s0]:
                rr.append([lab[s0], R[s0] - h, (R[k] - h) if k < len(R) else R[-1] + h]); s0 = k
        out.append((float(a), rr))
    return out


def sector_of(a):
    for k, (a0, a1) in SECT.items():
        if a0 - 1e-6 <= a <= a1 + 1e-6 and not (k == "quarter" and a > 101.617 - 1e-6 and False):
            return k
    return None


def judge_angle(a, rr, sec):
    """returns (band, kerf, ok_seq, why). Leading dark = the opening."""
    r = [x for x in rr]
    while r and r[0][0] == "D":
        r = r[1:]
    seq = [x[0] for x in r]
    if not seq or seq[0] != "G":
        return None, None, False, "no lip-owned band first"
    band = r[0][2] - r[0][1]; inner = r[0][1]
    if sec == "door":
        j = 1
        if len(seq) > 1 and seq[1] == "Q":               # quarter skin contiguous with the lip: same green band (boundary angle)
            band += r[1][2] - r[1][1]; j = 2
        if len(seq) < j + 2 or seq[j] != "D" or seq[j + 1] != "S":
            return band, None, False, "not band→kerf→door skin: " + ",".join(seq[:5])
        kerf = r[j][2] - r[j][1]
        return band, kerf, True, ""
    if len(seq) < 2 or seq[1] != "Q":
        return band, None, False, "band not followed directly by the quarter skin: " + ",".join(seq[:4])
    # a second dark line after the quarter skin, closed by another surface before the ray end (an open end is beyond the section)
    if len(seq) > 3 and seq[2] == "D":
        return band, r[2][2] - r[2][1], False, f"second dark line {r[2][1]:.2f}–{r[2][2]:.2f} after a {r[1][2]-r[1][1]:.2f} quarter strip, then {seq[3]}"
    return band, None, True, ""


def ring_rows(src, tag="row", label=""):
    """src: {L: runs} (runs from ring_runs, possibly synthetically edited)."""
    R = []
    for L in "LR":
        res = {k: [] for k in ("door", "quarter")}
        for a, rr in src[L]:
            sec = sector_of(a)
            if sec in res:
                res[sec].append((a,) + judge_angle(a, rr, sec) + (rr,))
        for sec, lst in res.items():
            n = len(lst); bad = [x for x in lst if not x[3]]
            R.append(row("G-RING", f"{L} {sec} sector sequence ({'band→kerf→door skin' if sec == 'door' else 'band→quarter skin, no 2nd dark line'}) {label}",
                         f"{n - len(bad)}/{n}", "all angles", not bad,
                         (f"{len(bad)} bad, {bad[0][0]:.3f}–{bad[-1][0]:.3f}°: {bad[0][4]}" if bad else ""), kind=tag))
            bw = [x[1] for x in lst if x[1] is not None]
            R.append(row("G-RING", f"{L} {sec} band width min / max (finished)", [min(bw), max(bw)] if bw else [float("nan")] * 2, "0.45–1.20 at every angle",
                         len(bw) == n and n > 0 and min(bw) >= 0.45 and max(bw) <= 1.20, kind=tag))
            if sec == "door":
                kw = [x[2] for x in lst if x[2] is not None]
                R.append(row("G-RING", f"{L} door kerf width min / max (finished, ring pitch 0.02)", [min(kw), max(kw)] if kw else [float("nan")] * 2,
                             "0.32–0.50 normal", len(kw) == n and min(kw) >= 0.32 - 1e-9 and max(kw) <= 0.50 + 1e-9, kind=tag))
            # lip inner consistency: inner = (AR + 0.33 − band/F)·F ± 0.02 design
            dev = [abs(x[5][[i for i, y in enumerate(x[5]) if y[0] != "D"][0]][1] - ((K.AR + 0.33) * F - x[1])) / F for x in lst if x[1] is not None]
            R.append(row("G-RING", f"{L} {sec} lip inner vs AR + 0.33 − band (design) max |Δ|", max(dev) if dev else float("nan"), "≤ 0.02",
                         bool(dev) and max(dev) <= 0.02 + 1e-9, kind=tag))
    return R


def sec_ring():
    T = {L: ring_runs("t3_b", L) for L in "LR"}
    ring_rows(T)
    rw = SIDE["ring_width"]["data"]["angles"]
    for L in "LR":
        for ang in ("90", "120"):
            a = float(ang); rr = min(T[L], key=lambda x: abs(x[0] - a))[1]
            b = judge_angle(a, rr, sector_of(a))[0]; ph = rw[ang]["width_finished_mm"]
            row("G-RING photo tie", f"{L} {ang}° photo band {ph:.2f} vs model {b:.3f} (finished)", ph - b, "|Δ| > 0.30 → OPEN (aperture item)", True,
                "within 0.30: no OPEN" if abs(ph - b) <= 0.30 else "OPEN, destination the aperture item (c9)")
    NOTES.append("G-RING photo tie: 140° and 160° are EXCLUDED in the sidecar (no readable lip outer edge); no difference computed there.")
    # controls
    ctl("G-RING", "a: c6 (second band at 120°)", "FAIL", ring_rows({L: ring_runs("c6_b", L) for L in "LR"}, "c"))

    def edit(fn):
        out = {}
        for L in "LR":
            out[L] = [(a, fn(a, [list(x) for x in rr])) for a, rr in T[L]]
        return out

    def two_ridges(a, rr):                            # door sector at 120°: band replaced by two 0.55 ridges with a 0.04 dark between
        if abs(a - 120.25) < 1e-6:
            i = [k for k, x in enumerate(rr) if x[0] == "G"][0]; r0 = rr[i][1]
            rr[i:i + 1] = [["G", r0, r0 + 0.55], ["D", r0 + 0.55, r0 + 0.59], ["G", r0 + 0.59, r0 + 1.14]]
            rr[i + 3][1] = r0 + 1.14
        return rr
    ctl("G-RING", "b: two ridges totalling 1.10 at 120°", "FAIL", ring_rows(edit(two_ridges), "c"))
    C = {L: ring_runs("ring_c", L) for L in "LR"}
    ctl("G-RING", "c: roll deleted (paint mimic: ownership, not colour)", "FAIL", ring_rows(C, "c"))

    def ridge(a, rr):                                 # a 0.45 ridge (owned, at skin |y|) added outside the band at 85° and 142.5°
        if abs(a - 85.25) < 1e-6 or abs(a - 142.25) < 1e-6:
            i = [k for k, x in enumerate(rr) if x[0] == "G"][0]; r1 = rr[i][2]
            rr[i + 1:i + 1] = [["D", r1, r1 + 0.05], ["G", r1 + 0.05, r1 + 0.50]]
            rr[i + 3][1] = max(rr[i + 3][1], r1 + 0.50)
        return rr
    ctl("G-RING", "d: 0.45 ridges added at 85° and 142.5°", "FAIL", ring_rows(edit(ridge), "c"))
    ctl("G-RING", "e: flange outer face left flush at r 12.9", "FAIL", ring_rows({L: ring_runs("ring_e", L) for L in "LR"}, "c"))

    def dark_in_band(a, rr):                          # 0.60 dark kerf injected inside the band, door sector
        if AA <= a <= 168.83:
            i = [k for k, x in enumerate(rr) if x[0] == "G"][0]; r0, r1 = rr[i][1], rr[i][2]; m = (r0 + r1) / 2
            rr[i:i + 1] = [["G", r0, m - 0.30], ["D", m - 0.30, m + 0.30], ["G", m + 0.30, r1]]
        return rr
    ctl("G-RING", "f: 0.60 dark kerf injected inside the band (door sector)", "FAIL", ring_rows(edit(dark_in_band), "c"))
    NOTES.append("G-RING method: widths are read on section rays cast along y (first hit with sectional ownership, radial = normal for the "
                 "concentric lip/kerf), not on actual-camera rays; the actual-camera read is G-SIDE / G-CUT. See DISPUTE.")


# =========================================================================================== G-SIDE (audited)
import matcher as MT
from matplotlib.path import Path as MPath

MMPX = 0.05164377519326518                       # audited photo-side views mm/px at the car (C0 receipt)
SIDE_WHEEL = re.compile(r"(tyre|rim lip|perforated wheel face|brake disc|lug floors|wheel nuts|disc hat)")
SIDE_WELL = re.compile(r"(wheel tub|inner arch liner|wheel well|wheelhouse web|floor pan|Boot floor|Cabin floor)")
CC = (38.3671, 9.5372)                           # T3 arch centre, finished (sidecar)
SIDE_SECTORS = [("aft lower", -90.0, 45.0), ("aft taper", 45.0, 51.25), ("quarter", 51.25, 101.25),
                ("door", 101.25, 168.75), ("fore taper", 168.75, 180.0), ("fore lower", 180.0, 270.0)]


def side_cls(tag):
    """camid (audited camera) class map: 0 background, 1 body, 2 wheel, 3 well / interior seen through the opening."""
    d = np.load(W / tag / "camid_aud.npz"); nm = json.loads((W / tag / "probe.json").read_text())["names_idx"]
    cls = np.zeros(d["ID"].shape, np.int8)
    for n, i in nm.items():
        cls[d["ID"] == i] = 0 if n == "" else 2 if SIDE_WHEEL.search(n) else 3 if SIDE_WELL.search(n) else 1
    return cls, [int(x) for x in d["box"]]


def side_contours(m, box):
    import contourpy
    from scipy.ndimage import binary_fill_holes
    z = np.pad(binary_fill_holes(m).astype(float), 1)
    out = []
    for L in contourpy.contour_generator(z=z).lines(0.5):
        if len(L) < 3:
            continue
        c = np.column_stack([L[:, 0] - 0.5 + box[0], L[:, 1] - 0.5 + box[2]])
        on = (c[:, 0] < box[0] + 1.5) | (c[:, 0] > box[1] - 1.5) | (c[:, 1] < box[2] + 1.5) | (c[:, 1] > box[3] - 1.5)
        run = []                                   # split at the camid box border (crop, not an edge)
        for p, o in zip(c, on):
            if o:
                if len(run) > 2:
                    out.append(np.array(run))
                run = []
            else:
                run.append(p)
        if len(run) > 2:
            out.append(np.array(run))
    return out


def side_angle(uv):
    X = K.backproject(K.cam(K.CAM_AUD), np.atleast_2d(np.asarray(uv, float)), -27.5)
    a = np.degrees(np.arctan2(X[:, 2] - CC[1], X[:, 0] - CC[0]))
    return np.where(a < -90, a + 360, a)


def side_sector(a):
    return next((n for n, a0, a1 in SIDE_SECTORS if a0 <= a < a1), "fore lower" if a >= 180 else "aft lower")


SIDE_QUAD = K.project(K.cam(K.CAM_AUD), np.array([[25, -27.5, -1], [52, -27.5, -1], [52, -27.5, 22], [25, -27.5, 22]], float))
SIDE_QP = MPath(SIDE_QUAD)


def side_body_stations():
    tr = json.loads((K.REF / "lines/photo-side.json").read_text())["lines"]["outline"]["pts"]
    secs = [(n, (lambda n: lambda u, v: SIDE_QP.contains_point((u, v)) and side_sector(side_angle([u, v])[0]) == n)(n))
            for n, _, _ in SIDE_SECTORS] + [("complement", lambda u, v: True)]
    st = MT.stations("photo-side/outline", tr, 4.0, "body", 1, secs)
    st["stations"] = [s for s in st["stations"] if s["sector"] != "complement"]
    st["sectors"] = [n for n, _, _ in SIDE_SECTORS if any(s["sector"] == n for s in st["stations"])]
    return st, np.asarray(tr, float)


def side_tyre_stations():
    """Photo RL tyre silhouette against the asphalt: strongest dark-to-light radial step about the photo hub
    (wheel_RL_centre), image angle 70-125° (down = 90°), r 160-215 px, gradient ≥ 8 after a σ1 blur; frozen to P/side."""
    fz = P / "side/tyre_stations.json"
    if fz.exists():
        return json.loads(fz.read_text())
    from PIL import Image
    from scipy.ndimage import map_coordinates, gaussian_filter
    im = gaussian_filter(np.asarray(Image.open(K.REF / "photos/photo-side.png").convert("L"), float), 1.0)
    hub = np.asarray(json.loads((K.REF / "lines/photo-side.json").read_text())["lines"]["wheel_RL_centre"]["pts"][0], float)
    R = np.arange(160, 215, 0.25); picks = []
    for a in np.arange(70.0, 125.01, 2.5):
        t = math.radians(a); u = hub[0] + R * math.cos(t); v = hub[1] + R * math.sin(t)
        g = np.gradient(map_coordinates(im, [v, u], order=1), 0.25); k = int(np.argmax(g))
        picks.append({"deg_img": float(a), "r_px": float(R[k]), "uv": [float(u[k]), float(v[k])], "grad": float(g[k]),
                      "readable": bool(g[k] >= 8.0)})
    o = {"method": side_tyre_stations.__doc__, "hub_uv": hub.tolist(), "picks": picks,
         "status": "builder-extracted (C1 packet), diagnostic-grade; co-sign pending (DISPUTE)"}
    o["sha256"] = K.jh(o["picks"]); fz.parent.mkdir(parents=True, exist_ok=True); fz.write_text(json.dumps(o, indent=1))
    return o


def side_measure(cls, box, edits=None):
    """All G-SIDE values for one class map. edits(name, edges) may alter the model edges (synthetic controls)."""
    st, tr = side_body_stations()
    body = side_contours(cls == 1, box)
    tyre_all = side_contours(cls == 2, box)
    bg = np.pad(cls == 0, 3)
    tyre = []
    for c in tyre_all:                               # tyre silhouette = wheel boundary against the background only
        iu = np.clip(np.round(c[:, 0] - box[0]).astype(int), 0, cls.shape[1] - 1) + 3
        iv = np.clip(np.round(c[:, 1] - box[2]).astype(int), 0, cls.shape[0] - 1) + 3
        nb = np.zeros(len(c), bool)
        for du in (-2, 0, 2):
            for dv in (-2, 0, 2):
                nb |= bg[iv + dv, iu + du]
        run = []
        for p, o in zip(c, nb):
            if o:
                run.append(p)
            else:
                if len(run) > 2:
                    tyre.append(np.array(run))
                run = []
        if len(run) > 2:
            tyre.append(np.array(run))
    if edits:
        body, tyre = edits(body, tyre)
    V = {}
    res = MT.match(st, [MT.edge(1, "body", c) for c in body], MMPX)
    tp = MT.densify(tr, 0.5)[0]
    bp = np.vstack([MT.densify(c, 0.5)[0] for c in body]) if body else np.zeros((0, 2))
    inq = SIDE_QP.contains_points(bp) if len(bp) else np.zeros(0, bool)
    bsec = np.array([side_sector(a) for a in side_angle(bp[inq])]) if inq.any() else np.zeros(0)
    d2 = cKDTree(tp).query(bp[inq])[0] * MMPX if inq.any() else np.zeros(0)

    def stat(d):
        d = np.asarray([x for x in d if x is not None], float)
        return (float(np.percentile(d, 95)), float(d.max()), len(d)) if len(d) else (None, None, 0)
    V["body p->m"] = stat([r["d_mm"] for r in res])
    V["body m->p"] = stat(d2)
    V["body status"] = {k: sum(r["status"] == k for r in res) for k in ("matched", "displaced", "ambiguous", "wrong-edge", "missing")}
    for sec in st["sectors"]:
        R = [r for r in res if r["sector"] == sec]
        V[f"sec {sec} p->m"] = stat([r["d_mm"] for r in R])
        V[f"sec {sec} m->p"] = stat(d2[bsec == sec]) if len(bsec) else (None, None, 0)
        V[f"sec {sec} unmatched"] = sum(r["status"] != "matched" for r in R)
        V[f"sec {sec} n"] = len(R)
    # tyre
    ty = side_tyre_stations(); tk = [p for p in ty["picks"] if p["readable"]]
    hub = np.asarray(ty["hub_uv"])
    tst = {"stations": [], "sectors": ["tyre"]}
    for p in tk:
        n = (np.asarray(p["uv"]) - hub); n /= np.linalg.norm(n)
        tst["stations"].append({"id": f"tyre:{p['deg_img']}", "uv": p["uv"], "n": n.tolist(), "t": [-n[1], n[0]], "sector": "tyre",
                                "family": "tyre", "edge_id": 2, "mandatory": True, "diagnostic": False})
    tres = MT.match(tst, [MT.edge(2, "tyre", c) for c in tyre], MMPX)
    V["tyre p->m"] = stat([r["d_mm"] for r in tres]); V["tyre unmatched"] = sum(r["status"] != "matched" for r in tres)
    tpp = np.vstack([MT.densify(c, 0.5)[0] for c in tyre]) if tyre else np.zeros((0, 2))
    if len(tpp):
        ang = np.degrees(np.arctan2(tpp[:, 1] - hub[1], tpp[:, 0] - hub[0]))
        sel = (ang >= min(p["deg_img"] for p in tk)) & (ang <= max(p["deg_img"] for p in tk))
        pl = np.array([p["uv"] for p in tk])
        V["tyre m->p"] = stat(cKDTree(MT.densify(pl, 0.5)[0]).query(tpp[sel])[0] * MMPX) if sel.any() else (None, None, 0)
    else:
        V["tyre m->p"] = (None, None, 0)
    rim = np.argwhere(cls == 2)
    V["hub"] = None
    if len(rim):                                     # wheel (tyre + rim) silhouette centre: horizontal mid of the wheel extent at hub row
        vv = int(round(hub[1] - box[2])); row_ = np.where(cls[vv] == 2)[0]
        cols = np.where((cls == 2).any(0))[0]
        if len(row_):
            V["hub"] = float(abs((row_.min() + row_.max()) / 2 + box[0] + 0.5 - hub[0]) * MMPX)
    return V, res


def side_complement(mask_png):
    """Outside the regional quad: trace -> full views silhouette (compare.py one-sided, line-map drops) and back."""
    import compare as C
    cs, _ = C._contours(C._load_mask(mask_png))
    me = json.loads((K.REF / "line_map.json").read_text())["lines"]["photo-side/outline"]
    tr = np.asarray(json.loads((K.REF / "lines/photo-side.json").read_text())["lines"]["outline"]["pts"], float)

    def keep(b):
        k = np.ones(len(b), bool)
        for dbx in me["drop"]:
            k &= ~((b[:, 0] >= dbx["u"][0]) & (b[:, 0] <= dbx["u"][1]) & (b[:, 1] >= dbx["v"][0]) & (b[:, 1] <= dbx["v"][1]))
        return k
    glob = C.match_dist([(c, True, None) for c in cs], tr, True, True, keep=keep)   # the outline trace is closed
    b = C.densify(tr, 0.5, True); b = b[keep(b)]
    mu = np.vstack([C.densify_carry(c, np.zeros((len(c), 3)), 0.1, True)[0] for c in cs])
    out = ~SIDE_QP.contains_points(b)
    d1 = cKDTree(mu).query(b[out])[0] * MMPX
    m = np.vstack([C.densify(c, 0.5, True) for c in cs]); m = m[keep(m) & ~SIDE_QP.contains_points(m)]
    m = m[(m[:, 0] >= b[:, 0].min()) & (m[:, 0] <= b[:, 0].max())]   # model samples within the trace's extent
    d2 = cKDTree(b).query(m)[0] * MMPX
    return {"global": (glob["p95"] * MMPX, glob["max"] * MMPX, glob["samples"]),
            "p->m": (float(np.percentile(d1, 95)), float(d1.max()), len(d1)), "m->p": (float(np.percentile(d2, 95)), float(d2.max()), len(d2))}


def side_rows(V, B, tag="row"):
    """V candidate, B c6 audited (same protocol). Improvement ≥ 0.50 only where c6's regional p95 ≥ 0.50."""
    R = []
    eps = 1e-9

    def imp(rid, k, i):
        c, b = V[k][i], B[k][i]
        if c is None or b is None:
            R.append(row("G-SIDE", rid, c, "NOT JUDGED: no finite distance", False, kind=tag)); return
        if i == 0 and b >= 0.50:
            R.append(row("G-SIDE", rid, c, f"≤ c6 {b:.4f} − 0.50 (c6 ≥ 0.50)", c <= b - 0.50 + eps, f"gain {b - c:.4f}", kind=tag))
        else:
            R.append(row("G-SIDE", rid, c, f"≤ c6 {b:.4f} (no worse)", c <= b + eps, kind=tag))
    imp("regional body photo→model p95 (matcher)", "body p->m", 0)
    imp("regional body photo→model max", "body p->m", 1)
    imp("regional body model→photo p95", "body m->p", 0)
    imp("regional body model→photo max", "body m->p", 1)
    for k in [k for k in B if k.startswith("sec ") and k.endswith("p->m")]:
        s = k[4:-5]
        if k not in V:
            R.append(row("G-SIDE", f"sector {s}", None, "NOT JUDGED: sector absent", False, kind=tag)); continue
        for i, nm in ((0, "p95"), (1, "max")):
            c, b = V[k][i], B[k][i]
            R.append(row("G-SIDE", f"sector {s} photo→model {nm}", c, f"≤ c6 {fmt(b)} (no worse)",
                         c is not None and b is not None and c <= b + eps, kind=tag))
            c, b = V[f"sec {s} m->p"][i], B[f"sec {s} m->p"][i]
            R.append(row("G-SIDE", f"sector {s} model→photo {nm}", c, f"≤ c6 {fmt(b)} (no worse)",
                         c is not None and b is not None and c <= b + eps, kind=tag))
        c, b = V[f"sec {s} unmatched"], B[f"sec {s} unmatched"]
        R.append(row("G-SIDE", f"sector {s} unmatched stations (of {V[f'sec {s} n']})", c, f"≤ c6 {b}", c <= b, kind=tag))
    imp("tyre silhouette photo→model p95", "tyre p->m", 0)
    imp("tyre silhouette photo→model max", "tyre p->m", 1)
    imp("tyre silhouette model→photo p95", "tyre m->p", 0)
    imp("tyre silhouette model→photo max", "tyre m->p", 1)
    R.append(row("G-SIDE", "tyre stations unmatched", V["tyre unmatched"], f"≤ c6 {B['tyre unmatched']}", V["tyre unmatched"] <= B["tyre unmatched"], kind=tag))
    c, b = V["hub"], B["hub"]
    R.append(row("G-SIDE", "wheel silhouette centre u vs photo hub (mm)", c,
                 f"≤ c6 {b:.4f} − 0.50" if b >= 0.50 else f"≤ c6 {b:.4f}", c is not None and c <= (b - 0.50 if b >= 0.50 else b) + eps, kind=tag))
    return R


def sec_side():
    c6v, c6res = side_measure(*side_cls("c6_c"))
    t3v, t3res = side_measure(*side_cls("t3_c"))
    side_rows(t3v, c6v)
    comp6 = side_complement(S7 / "c0/repro/views/raw/mask_photo-side.png")
    comp3 = side_complement(P / f"side/{'t3' if K.CAND == 't3' else K.CAND}_views/raw/mask_photo-side.png")
    g = comp6["global"]
    row("G-SIDE", "reproduction: c6 audited global outline p95 / max (mm)", [g[0], g[1]], "1.667947426 / 2.307854061 ± 1e-6",
        abs(g[0] - 1.667947426) <= 1e-6 and abs(g[1] - 2.307854061) <= 1e-6)
    for k, nm in (("p->m", "photo→model"), ("m->p", "model→photo")):
        for i, s in ((0, "p95"), (1, "max")):
            row("G-SIDE", f"complement {nm} {s}", comp3[k][i], f"≤ c6 {comp6[k][i]:.4f}", comp3[k][i] <= comp6[k][i] + 1e-9)
    row("G-SIDE", "T3 global outline p95 / max (recorded; the old one-sided global row is split into regional + complement)",
        [comp3["global"][0], comp3["global"][1]], "recorded", True)
    NOTES.append(f"G-SIDE c6 audited regional (C1 receipt, same protocol): body photo→model p95 {c6v['body p->m'][0]:.4f} / max "
                 f"{c6v['body p->m'][1]:.4f}; model→photo {c6v['body m->p'][0]:.4f} / {c6v['body m->p'][1]:.4f}; tyre {c6v['tyre p->m']}; "
                 f"hub {c6v['hub']:.4f}. Station status c6 {c6v['body status']}, T3 {t3v['body status']}. The c6 regional p95 is ≥ 0.50, so the "
                 f"improvement ≥ 0.50 rule applies to the p95 rows. C0 recorded no regional value (DISPUTE).")
    # controls
    ctl("G-SIDE", "a: tyre-only synthetic move with the old arch (side_a = c6 + wheel ΔX)", "FAIL", side_rows(side_measure(*side_cls("side_a"))[0], c6v, "c"))
    ctl("G-SIDE", "b: 0.60 local radial dent on one flank, 140–160° (side_b = T3 + dent)", "FAIL", side_rows(side_measure(*side_cls("side_b"))[0], c6v, "c"))
    sb = side_measure(*side_cls("side_b"))[0]
    ctl("G-SIDE", "b′: the same 0.60 dent judged no-worse against T3 itself (discrimination: c6 base rows above already fail on T3)", "FAIL",
        [r for r in side_rows(sb, t3v, "c") if "− 0.50" not in r["thr"]])
    cls3, box3 = side_cls("t3_c")

    def drop_sector(body, tyre, s="quarter"):
        out = []
        for c in body:
            a = side_angle(c); k = np.array([SIDE_QP.contains_point(p) and side_sector(x) == s for p, x in zip(c, a)])
            run = []
            for p, o in zip(c, k):
                if o:
                    if len(run) > 2: out.append(np.array(run))
                    run = []
                else:
                    run.append(p)
            if len(run) > 2: out.append(np.array(run))
        return out, tyre
    ctl("G-SIDE", "c: quarter sector missing from the model edge (T3)", "FAIL", side_rows(side_measure(cls3, box3, drop_sector)[0], c6v, "c"))

    def drift(body, tyre):
        """correspondence drifts: the T3 body edge inside the quad slides along the outline, ramping 0 → 40 px tangentially."""
        out = []
        for c in body:
            c = c.copy(); inq = SIDE_QP.contains_points(c)
            if inq.any():
                s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
                t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
                ramp = np.where(inq, (s - s[inq].min()) / max(np.ptp(s[inq]), 1e-9), 0) * 40.0
                n = np.stack([-t[:, 1], t[:, 0]], 1)
                c = c + n * (ramp[:, None] * 0.5) + t * ramp[:, None]
            out.append(c)
        return out, tyre
    ctl("G-SIDE", "d: drifting correspondence (T3 edge ramps 0→40 px along and 0→20 px across the region)", "FAIL",
        side_rows(side_measure(cls3, box3, drift)[0], c6v, "c"))
    vv = side_rows(t3v, t3v, "c")
    ctl("G-SIDE", "positive: identical profile, no-worse rows of T3 against itself", "PASS",
        [r for r in vv if "c6 " in r["thr"] and "− 0.50" not in r["thr"]])
    SIDEV["c6"], SIDEV["t3"] = c6v, t3v


SIDEV = {}


# =========================================================================================== G-REGRESS (roster)
REWR_WHOLE = re.compile(r"[LR] (rear door skin|rear door card|quarter sliver|rear arch flange|rear rolled arch lip|rear door rubbing strip|rear door strip chrome)")
REWR_PART = re.compile(r"[LR] rear quarter|[LR] rocker|Rear floor pan|Cabin floor|" + "|".join(re.escape(b) for b in BUMP))
RIGID_RX = re.compile("|".join(re.escape(n) for n in RIGID + BOOL))


def reg_cls(n):
    return "rigid" if RIGID_RX.fullmatch(n) else "rewritten" if REWR_WHOLE.fullmatch(n) else "partial" if REWR_PART.fullmatch(n) else "protected"


def _same(D6, D7, n, tol=1e-5):
    a, b = D6[n + "|BV"], D7[n + "|BV"]
    if a.shape != b.shape or any(not np.array_equal(D6[n + s], D7[n + s]) for s in ("|BL", "|BC", "|BM", "|MN", "|T")):
        return float("inf")
    e6, e7 = D6[n + "|V"], D7[n + "|V"]
    if e6.shape != e7.shape:
        return float("inf")
    return max(float(np.abs(a - b).max()) if len(a) else 0.0, float(np.abs(e6 - e7).max()) if len(e6) else 0.0)


def _p2tri(P, V, T):
    """min distance of points P to triangle mesh (V, T); brute force, small meshes."""
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    out = np.empty(len(P))
    for k, p in enumerate(P):
        ab, ac, ap = B - A, C - A, p - A
        n = np.cross(ab, ac); nn = (n * n).sum(1); deg = nn <= 1e-24; nn[deg] = 1e-30
        t = (ap * n).sum(1) / nn
        q = p - t[:, None] * n
        # barycentric inside test
        v0, v1, v2 = ab, ac, q - A
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01; den[den == 0] = 1e-30
        bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den
        inside = (bv >= 0) & (bw >= 0) & (bv + bw <= 1) & ~deg  # zero-area triangles: edges only
        dist = np.where(inside, np.abs(t) * np.sqrt(nn), np.inf)
        for s0, s1 in ((A, B), (B, C), (C, A)):
            e = s1 - s0; ee = (e * e).sum(1); ee[ee == 0] = 1e-30
            u = np.clip(((p - s0) * e).sum(1) / ee, 0, 1)
            dist = np.minimum(dist, np.linalg.norm(p - (s0 + u[:, None] * e), axis=1))
        out[k] = dist.min()
    return out


def reg_rows(D7, tag="row", base=None):
    """D7: candidate dump (control dumps carry only their mutated objects; the rest come from T3)."""
    D6, DT = dump("dump_c6"), dump("dump_t3")
    names = sorted({k.rsplit("|", 1)[0] for k in D6.files})
    src = lambda n: D7 if n + "|BV" in D7.files else DT
    R = []
    off = [n for n in names if reg_cls(n) == "protected" and _same(D6, src(n), n) > 0.0]
    worst = max([(_same(D6, src(n), n), n) for n in names if reg_cls(n) == "protected"])
    R.append(row("G-REGRESS", f"protected objects ({sum(reg_cls(n) == 'protected' for n in names)}) base+evaluated vs c6, equal polygons/diagonals/materials",
                 worst[0], "≤ 1e-5", worst[0] <= 1e-5, f"worst {worst[1]}; changed {off[:4]}", kind=tag))
    # partial objects: the protected part
    for n in ("L rocker", "R rocker", "Cabin floor", "Rear floor pan"):
        a, b = D6[n + "|BV"], src(n)[n + "|BV"]
        lim = {"L rocker": fx(27.0), "R rocker": fx(27.0), "Cabin floor": fx(27.0), "Rear floor pan": fx(27.6)}[n]
        keep = (a[:, 0] < lim) if "floor pan" not in n else (a[:, 0] >= lim)
        topo = all(np.array_equal(D6[n + s], src(n)[n + s]) for s in ("|BL", "|BC", "|BM", "|MN", "|T"))
        d = float(np.abs(a[keep] - b[keep]).max()) if topo and a.shape == b.shape else float("inf")
        where = f"x < {lim:.3f}" if "floor pan" not in n else f"x ≥ {lim:.3f}"
        R.append(row("G-REGRESS", f"{n} protected part ({where} fin) base vs c6, equal polygons", d, "≤ 1e-5", d <= 1e-5,
                     f"{int(keep.sum())}/{len(a)} verts", kind=tag))
    for n in BUMP:
        a, b = D6[n + "|BV"], src(n)[n + "|BV"]
        T6, T7 = D6[n + "|T"], src(n)[n + "|T"]
        E6 = D6[n + "|V"]
        keep = np.nonzero(E6[:, 0] >= fx(58.0))[0]
        ft6 = np.all(np.isin(T6, keep), 1)
        same_t = T6.shape == T7.shape and np.array_equal(T6[ft6], T7[ft6]) and np.array_equal(D6[n + "|BL"], src(n)[n + "|BL"])
        R.append(row("G-REGRESS", f"{n} x ≥ 58 pre-warp: identical polygons and diagonals", int(same_t), "= 1", same_t,
                     f"{int(ft6.sum())} tris", kind=tag))
    return R


def reg_strip_rows(D7, tag="row"):
    """rewritten strip / chrome: off the end the surface stays c6's (vertex-to-surface, both ways)."""
    D6 = dump("dump_c6"); R = []
    for L in "LR":
        for t in ("rubbing strip", "strip chrome"):
            n = f"{L} rear door {t}"
            V6, T6, V7, T7 = D6[n + "|V"], D6[n + "|T"], D7[n + "|V"], D7[n + "|T"]
            x1 = min(V6[:, 0].max(), V7[:, 0].max()) - 0.5
            a = _p2tri(V7[V7[:, 0] < x1], V6, T6); b = _p2tri(V6[V6[:, 0] < x1], V7, T7)
            v = float(max(a.max(), b.max()))
            R.append(row("G-REGRESS", f"{n} forward of its end −0.5 (x < {x1:.3f} fin) two-way vertex-to-surface vs c6", v, "≤ 1e-4", v <= 1e-4, kind=tag))
    return R


def reg_tw_rows(p, tag="row"):
    R = []
    keys = [f"{L} {k}" for L in "LR" for k in ("skin above 24.99", "card above 24.99", "quarter x<48", "quarter x<48 z>=crown band",
                                                 "quarter E7a x48-57.08 z>=19", "quarter flap envelope", "rocker end cap", "rocker fwd of 27.0")]
    for k in keys + ["Rear floor pan x>=27.6"]:
        if k.endswith("rocker end cap"):
            continue   # G-ROCKEND judges the cap (translated profile)
        R += tw_row("G-REGRESS", p, k, tag=tag)
    return R


def _cid(tag, cam):
    d = np.load(W / tag / f"camid_{cam}.npz"); nm = json.loads((W / tag / "probe.json").read_text())["names_idx"]
    inv = np.array([""] * (max(nm.values()) + 2), dtype=object)
    for n, i in nm.items():
        inv[i] = n
    I = d["ID"].copy(); I[I < 0] = len(inv) - 1
    return inv[I], d["Z"], [int(x) for x in d["box"]]


def reg_xor_rows(t7="t3_c", t6="c6_c", tag="row", mut=None):
    R = []
    for cam in ("aud", "leg"):
        N6, Z6, b6 = _cid(t6, cam); N7, Z7, b7 = _cid(t7, cam)
        if mut:
            N7 = mut(N7)
        assert b6 == b7
        patch = np.vectorize(lambda n: n != "" and reg_cls(n) != "protected")
        P = patch(N6) | patch(N7)
        x = int(((N6 != N7) & ~P).sum())
        R.append(row("G-REGRESS", f"ID-XOR outside the patch projections ({cam} camera)", x, "= 0 px", x == 0, f"{int((~P).sum())} px judged", kind=tag))
        for L in "LR":
            for o in ("rear door skin", "rear door card"):
                n = f"{L} {o}"
                h6 = (N6 == n) & (Z6 >= 24.99 * F); h7 = (N7 == n) & (Z7 >= 24.99 * F)
                xs = int((h6 ^ h7).sum())
                R.append(row("G-REGRESS", f"{n} silhouette ID-XOR above z 24.99 design ({cam})", xs, "= 0 px", xs == 0, kind=tag))
    return R


def sec_regress():
    D7 = dump("dump_t3")
    D6 = dump("dump_c6")
    names = sorted({k.rsplit("|", 1)[0] for k in D6.files})
    stray = [n for n in names if reg_cls(n) == "protected" and _same(D6, D7, n) > 1e-5]
    row("G-REGRESS", "changed objects outside the rigid/rewritten roster", len(stray), "= 0", not stray, ", ".join(stray))
    rig = [n for n in names if reg_cls(n) == "rigid"]
    row("G-REGRESS", "rigid-moved objects (judged in G-AX rigid)", len(rig), f"= {len(RIGID) + len(BOOL)}", len(rig) == len(RIGID) + len(BOOL))
    reg_rows(D7)
    reg_strip_rows(D7)
    TW = pr("tw_t3")
    reg_tw_rows(TW)
    reg_xor_rows()
    NOTES.append("G-REGRESS: the rear quarter x < 48 is protected by §6, but the moved arch cuts it (two-way 0.979 L/R); "
                 "the crown band above the cut, the E7a and flap-envelope regions and the door skin/card above z 24.99 are re-chorded "
                 "(0.017 / 0.030 / 0.003 / 0.033 / 0.093). Reported FAIL as measured (DISPUTE R1).")
    T = lambda k: max(TW["tw"][k]["a_to_b"], TW["tw"][k]["b_to_a"])
    def rel(p, keys, gate="G-REGRESS"):
        """no-worse against T3: the control's region two-way exceeds T3's own value by > 1e-4."""
        return [row(gate, f"{k} two-way vs T3 {T(k):.5f}", max(p["tw"][k]["a_to_b"], p["tw"][k]["b_to_a"]), "≤ T3 + 1e-4",
                    max(p["tw"][k]["a_to_b"], p["tw"][k]["b_to_a"]) <= T(k) + 1e-4, kind="c") for k in keys]
    ctl("G-REGRESS", "a: +0.10 z on the hidden rear floor (x > 30 design)", "FAIL", reg_rows(dump("reg_a"), "c") + reg_tw_rows(pr("tw_t3"), "c")[-1:])
    ctl("G-REGRESS", "b: +0.10 on a protected face in the R rear quarter (x 44–46, z 24–27) [as ruled, absolute]", "FAIL", reg_tw_rows(pr("tw_reg_b"), "c"))
    ctl("G-REGRESS", "b′: same, judged no-worse against T3 (discriminating)", "FAIL", rel(pr("tw_reg_b"), ["R quarter x<48 z>=crown band"]))
    ctl("G-REGRESS", "c: retriangulated protected face (bumper cover x 66)", "FAIL", reg_rows(dump("reg_c"), "c"))
    ctl("G-REGRESS", "d: +0.50 on the bumper max plus a rebake", "FAIL", reg_rows(dump("reg_d"), "c") + bump_rows(dump("reg_d"), "c"))
    ctl("G-REGRESS", "e: +0.10 on the flap envelope [as ruled, absolute]", "FAIL", reg_tw_rows(pr("tw_reg_e"), "c"))
    ctl("G-REGRESS", "e′: same, judged no-worse against T3 (discriminating)", "FAIL", rel(pr("tw_reg_e"), ["R quarter flap envelope"]))
    ctl("G-REGRESS", "skin: +0.10 on the R door skin at (x 33, z 27 design) [dispute1 §1, absolute]", "FAIL", reg_tw_rows(pr("tw_reg_skin"), "c"))
    ctl("G-REGRESS", "skin′: same, judged no-worse against T3 (discriminating)", "FAIL", rel(pr("tw_reg_skin"), ["R skin above 24.99"]))
    def grow(N, n="Boot floor"):
        from scipy.ndimage import binary_dilation
        N = N.copy(); g = binary_dilation(N == n); N[g & (N == "")] = n; return N
    ctl("G-REGRESS", "xor: synthetic 1 px growth of a protected object (Boot floor) into background in the T3 map", "FAIL",
        reg_xor_rows(mut=grow, tag="c")[:1] + reg_xor_rows(mut=grow, tag="c")[5:6])
    ctl("G-REGRESS", "positive: c6 ID map against itself (XOR rows)", "PASS", reg_xor_rows("c6_c", "c6_c", "c"))
    NOTES.append("G-REGRESS controls b, e and skin as ruled fail on rows T3 already fails (absolute ≤ 1e-4); b′, e′, skin′ judge the same "
                 "mutations no-worse against T3 + 1e-4 so the control is discriminating.")


# =========================================================================================== G-TOPO / LENGTH
TOPO7, TOPO6 = (K.S7 / "t3/topology" if K.CAND == "t3" else P / "topology"), K.S6 / "t10e/topology"


def stl_load(p):
    d = Path(p).read_bytes(); n = int.from_bytes(d[80:84], "little")
    return np.frombuffer(d[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3).astype(float)


def stl_stats(F):
    """check_mesh.py semantics (weld 1e-4) plus tiny (area < 1e-10), components and the collapsed triangles' centroids."""
    K_ = np.round(F / 1e-4).astype(np.int64).reshape(-1, 3)
    _, vid = np.unique(K_, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    col = (vid[:, 0] == vid[:, 1]) | (vid[:, 1] == vid[:, 2]) | (vid[:, 0] == vid[:, 2])
    area = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1) / 2
    G = vid[~col]
    e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]])
    und = np.sort(e, 1)
    u, inv, cnt = np.unique(und, axis=0, return_inverse=True, return_counts=True)
    fwd = np.bincount(inv, weights=(e[:, 0] < e[:, 1]).astype(float), minlength=len(u))
    flipped = int(((cnt == 2) & ((fwd == 2) | (fwd == 0))).sum())
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nv = int(vid.max()) + 1
    m = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv))
    used = np.unique(G)
    nc, lab = connected_components(m, directed=False)
    comps = len(np.unique(lab[used]))
    return {"triangles": len(F), "open": int((cnt == 1).sum()), "multi": int((cnt > 2).sum()), "flipped": flipped,
            "collapsed": int(col.sum()), "tiny": int((area < 1e-10).sum()), "components": comps, "colC": F[col].mean(1)}


def topo_obj(d, n):
    man = json.loads((d / "manifest.json").read_text())
    return stl_load(d / "stl" / man["objects"][n]["file"])


def curl_rows(st, L, st6, tag="row"):
    R = []
    C = st["colC"]
    below = int((C[:, 2] < 29.0).sum()) if len(C) else 0
    R.append(row("G-TOPO §4a", f"{L} rear door skin collapsed below z 29.0 finished", below, "= 0", below == 0,
                 f"zmin {C[:, 2].min():.3f}" if len(C) else "", kind=tag))
    b2 = int((C[:, 2] < 24.99 * F).sum()) if len(C) else 0
    R.append(row("G-TOPO §4a", f"{L} rear door skin collapsed below z 24.99 design", b2, "= 0", b2 == 0, kind=tag))
    per = lambda CC: np.unique(np.round(CC[:, 0], 2), return_counts=True)[1].max() if len(CC) else 0
    m6, m7 = int(per(st6["colC"])), int(per(C))
    if K.CAND != "t3":
        m6 = 3   # dispute6 §6: per column ≤ 3 (c6 max), both sides
    R.append(row("G-TOPO §4a", f"{L} rear door skin collapsed per column (c6 max {m6})", m7, "≤ c6 max", m7 <= m6, kind=tag))
    if K.CAND == "t3":
        cap = {"L": 110, "R": 108}[L]
        R.append(row("G-TOPO §4a", f"{L} rear door skin collapsed total (c6 {st6['collapsed']})", st["collapsed"], f"≤ {cap} (OPEN to c9)",
                     st["collapsed"] <= cap, kind=tag))
    else:   # dispute6 §6: cap = round(c6 collapsed · counted columns / c6 columns) on the actual counted columns
        cols = len(np.unique(np.round(C[:, 0], 2))) if len(C) else 0
        cols6 = 31                 # the ruled c6 column count (dispute6 §6 / ruling §4a formula round(66·cols/31), round(64·cols/31))
        c6n = {"L": 66, "R": 64}[L]
        cap = int(round(c6n * cols / cols6))
        R.append(row("G-TOPO §6", f"{L} rear door skin collapsed total vs formula round({c6n}·cols/{cols6}), counted cols {cols} (unique x @0.01)",
                     st["collapsed"], f"≤ {cap}", st["collapsed"] <= cap, f"c6 measured {st6['collapsed']} collapsed", kind=tag))
    return R


TOPO_ROSTER = None


def topo_rows(d7=TOPO7, over=None, tag="row"):
    """over: {name: STL triangles} replacing the export's (synthetic controls); d7 may carry a rewritten manifest."""
    over = over or {}
    man7 = json.loads((d7 / "manifest.json").read_text()); man6 = json.loads((TOPO6 / "manifest.json").read_text())
    T7 = json.loads((TOPO7 / "topology.json").read_text())["rows"]; T6 = json.loads((TOPO6 / "topology.json").read_text())["rows"]
    R = []
    sha = hashlib.sha256(K.T3.read_bytes()).hexdigest() if not hasattr(topo_rows, "sha") else topo_rows.sha
    topo_rows.sha = sha
    R.append(row("G-TOPO", "export made from the candidate blend (manifest blend sha256)", man7["blend_sha256"][:12], f"= {sha[:12]}",
                 man7["blend_sha256"] == sha, kind=tag))
    sz = man7["bbox"][1][0] - man7["bbox"][0][0]
    R.append(row("G-TOPO", "length", sz, "150.000 ± 0.001", abs(sz - 150.0) <= 0.001, kind=tag))
    names = sorted(man7["objects"])
    R.append(row("G-TOPO", "objects exported (c6 count)", len(names), f"= {len(man6['objects'])}", set(names) == set(man6["objects"]), kind=tag))
    op = sum(T7[n]["open"] + T7[n]["flipped"] for n in names if n not in over)
    worst = {"rew": [], "rig": [], "prot": []}
    for n in names:
        c = reg_cls(n)
        if n in over or c != "protected":
            st = stl_stats(over[n] if n in over else topo_obj(d7, n))
            st6 = stl_stats(topo_obj(TOPO6, n))
            op += (st["open"] + st["flipped"]) if n in over else 0
            if c == "rigid":
                bad = [k for k in ("triangles", "multi", "collapsed", "tiny", "components") if st[k] != st6[k]]
                if bad: worst["rig"].append(f"{n}: {bad}")
            elif c in ("rewritten", "partial"):
                bad = [f"{k} {st[k]}" for k in ("multi", "tiny") if st[k]]
                if st["components"] != st6["components"]:
                    bad.append(f"components {st['components']} (c6 {st6['components']})")
                if "rear door skin" in n:
                    R.extend(curl_rows(st, n[0], st6, tag))
                elif st["collapsed"]:
                    bad.append(f"collapsed {st['collapsed']}")
                R.append(row("G-TOPO", f"{n} ({c}): multi, collapsed outside §4a, tiny = 0; components = c6 {st6['components']}",
                             ", ".join(bad) or "clean", "clean", not bad, f"c6 tiny {st6['tiny']}" if st6["tiny"] else "", kind=tag))
            else:   # protected object given a synthetic override
                worst["prot"].append(f"{n}: STL changed")
        elif man7["objects"][n]["sha256"] != man6["objects"][n]["sha256"]:
            worst["prot"].append(n)
        elif man7["objects"][n]["sha256"] != hashlib.sha256((d7 / "stl" / man7["objects"][n]["file"]).read_bytes()).hexdigest() if d7 != TOPO7 else False:
            worst["prot"].append(f"{n}: STL not the exported file")
    R.append(row("G-TOPO", "open + flipped edges, all objects", op, "= 0", op == 0, kind=tag))
    R.append(row("G-TOPO", "rigid-moved objects with counts unequal to c6", len(worst["rig"]), "= 0", not worst["rig"], "; ".join(worst["rig"])[:300], kind=tag))
    R.append(row("G-TOPO", "protected objects not byte-exact to c6's export", len(worst["prot"]), "= 0", not worst["prot"],
                 "; ".join(worst["prot"])[:300], kind=tag))
    return R


def sec_topo():
    FLG = lambda R: [r for r in R if "L rear arch flange" in r["id"] or r["id"].startswith("open")]
    import hashlib as _h
    globals()["hashlib"] = _h
    topo_rows()
    NOTES.append("G-TOPO protected byte-exact: L/R rolled rear quarter differ from c6 by 1.9e-6 on 6 / 2 vertices (float rounding at "
                 "x 57.3–58.0); within G-REGRESS's 1e-5. Reported FAIL as measured (DISPUTE T2).")
    sk = lambda L: topo_obj(TOPO7, f"{L} rear door skin")
    fl = topo_obj(TOPO7, "L rear arch flange")
    def tri(*v): return np.array([v], float)
    ctl("G-TOPO", "a: one collapsed triangle on the L rear arch flange", "FAIL",
        FLG(topo_rows(over={"L rear arch flange": np.concatenate([fl, tri(fl[0][0], fl[0][1], fl[0][0] + 2e-5)])}, tag="c")))
    ctl("G-TOPO", "b: one tiny triangle (area 5e-11, corners unwelded) on the flange", "FAIL",
        FLG(topo_rows(over={"L rear arch flange": np.concatenate([fl, tri([0, 0, 0], [1, 0, 0], [0.5, 1e-10, 0]) + fl[0][0]])}, tag="c")))
    t = fl[0]; nrm = np.cross(t[1] - t[0], t[2] - t[0]); ap = (t[0] + t[1]) / 2 + 0.5 * nrm / np.linalg.norm(nrm)
    ctl("G-TOPO", "c: a multi-use edge (closed fin on the flange's first edge)", "FAIL",
        FLG(topo_rows(over={"L rear arch flange": np.concatenate([fl, tri(t[1], t[0], ap), tri(t[0], t[1], ap)])}, tag="c")))
    tet = np.array([[[0, 0, 0], [0, 1, 0], [1, 0, 0]], [[0, 0, 0], [1, 0, 0], [0, 0, 1]], [[0, 0, 0], [0, 0, 1], [0, 1, 0]],
                    [[1, 0, 0], [0, 1, 0], [0, 0, 1]]], float)
    ctl("G-TOPO", "d: a re-seated but disconnected closed solid in the flange (tetra 3 mm off)", "FAIL",
        FLG(topo_rows(over={"L rear arch flange": np.concatenate([fl, tet + fl.reshape(-1, 3).min(0) - [0, 3, 0]])}, tag="c")))
    stale = W / "topo_stale"
    if not stale.exists():
        stale.mkdir(parents=True)
        (stale / "stl").symlink_to(TOPO7 / "stl")
    m = json.loads((TOPO7 / "manifest.json").read_text()); m["blend_sha256"] = json.loads((TOPO6 / "manifest.json").read_text())["blend_sha256"]
    (stale / "manifest.json").write_text(json.dumps(m))
    ctl("G-TOPO", "e: stale export (c6's export under the candidate's identity)", "FAIL", topo_rows(stale, tag="c")[:1])
    s = sk("L"); C = s.mean(1)
    i20 = int(np.argmin(np.abs(C[:, 2] - 20 * F)))
    ctl("G-TOPO §4a", "a: one collapsed triangle injected in the L skin at z 20 design", "FAIL",
        curl_rows(stl_stats(np.concatenate([s, tri(s[i20][0], s[i20][1], s[i20][0].copy())])), "L", stl_stats(topo_obj(TOPO6, "L rear door skin")), "c"))
    cc = stl_stats(s)["colC"]
    u, cnt = np.unique(np.round(cc[:, 0], 2), return_counts=True)
    p = cc[np.round(cc[:, 0], 2) == u[np.argmax(cnt)]][0]
    nx = 1 if K.CAND == "t3" else 4 - int(cnt.max())   # dispute6 §6: the fullest column made a 4-collapse column
    ctl("G-TOPO §4a", f"b: {nx} extra collapsed triangle(s) in the fullest curl column (L skin, x {p[0]:.2f}, z {p[2]:.2f}) -> {int(cnt.max()) + nx}", "FAIL",
        curl_rows(stl_stats(np.concatenate([s] + [tri(p, p, p + [0, 1e-3 * (k + 1), 0]) for k in range(nx)])), "L",
                  stl_stats(topo_obj(TOPO6, "L rear door skin")), "c"))


# =========================================================================================== Print screen (P2S, 0.4 nozzle)
PX_L = 0.02


def _fill(segs, x0, y0, nx, ny):
    img = np.zeros((ny, nx), bool)
    xa, ya, xb, yb = segs.T
    for j in range(ny):
        y = y0 + (j + 0.5) * PX_L
        m = ((ya <= y) & (yb > y)) | ((yb <= y) & (ya > y))
        if not m.any():
            continue
        t = (y - ya[m]) / (yb[m] - ya[m]); xs = np.sort(xa[m] + t * (xb[m] - xa[m]))
        for a, b in zip(xs[0::2], xs[1::2]):
            i0 = int(np.ceil((a - x0) / PX_L - 0.5)); i1 = int(np.floor((b - x0) / PX_L - 0.5))
            if i1 >= i0:
                img[j, max(i0, 0):min(i1 + 1, nx)] = True
    return img


_LAYERS = {}


def layer_stack(L, ctl_objs=False):
    k = (L, ctl_objs)
    if k not in _LAYERS:
        d = np.load(W / "prn/layers.npz"); Z = pr("prn")["layers"]["z"]
        yr = (-32.0, -15.0) if L == "L" else (15.0, 32.0)
        nx, ny = int(60 / PX_L), int((yr[1] - yr[0]) / PX_L)
        U = []
        for zi in range(len(Z)):
            img = np.zeros((ny, nx), bool)
            for key in d.files:
                n, i = key.split("|")
                if int(i) == zi and (n.startswith(L + " ") or (ctl_objs and n.startswith("CTL"))):
                    img |= _fill(d[key], 0.0, yr[0], nx, ny)
            U.append(img)
        _LAYERS[k] = (Z, U, yr)
    return _LAYERS[k]


def island_rows(L, step, z0, ctl_objs=False, extra=None, tag="row"):
    """layer XY screen in the band: a component with no overlap with the layer below is a free island; an unsupported
    region (beyond 0.20 = half the nozzle of the layer below) whose attached length is < half its extent is a one-ended strand."""
    from scipy import ndimage as nd
    Z, U, yr = layer_stack(L, ctl_objs)
    idx = [i for i, z in enumerate(Z) if abs((z - z0) / step - round((z - z0) / step)) < 1e-6 and 13.38 <= z <= 16.5 + 1e-6]
    isl, strand, n_un = [], [], 0
    for a, b in zip(idx[:-1], idx[1:]):
        cur, prev = U[b], U[a]
        if extra and b in extra:
            cur = cur | extra[b]
        lab, n = nd.label(cur, structure=np.ones((3, 3)))
        if n:
            ov = nd.sum(prev, lab, range(1, n + 1))
            for c in np.nonzero(ov == 0)[0]:
                ys, xs = np.nonzero(lab == c + 1)
                isl.append(f"z {Z[b]:.2f} at ({xs.mean() * PX_L:.2f}, {yr[0] + ys.mean() * PX_L:.2f}) area {len(xs) * PX_L ** 2:.3f}")
        sup = nd.binary_dilation(prev, iterations=int(0.20 / PX_L)) & cur
        un = cur & ~nd.binary_dilation(prev, iterations=int(0.20 / PX_L))
        ring = nd.binary_dilation(sup)
        l2, n2 = nd.label(un, structure=np.ones((3, 3)))
        for c, sl in enumerate(nd.find_objects(l2)):
            ext = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * PX_L
            if ext < 0.8:
                continue
            n_un += 1
            m = l2[sl] == c + 1
            contact = (m & ring[sl]).sum() * PX_L
            if contact < 0.5 * ext:
                strand.append(f"z {Z[b]:.2f} at ({sl[1].start * PX_L:.2f}, {yr[0] + sl[0].start * PX_L:.2f}) extent {ext:.2f} attached {contact:.2f}")
    R = [row("Print", f"{L} layer {step:.2f}: free islands in band z 13.50–16.50", len(isl), "= 0", not isl, "; ".join(isl[:3]), kind=tag),
         row("Print", f"{L} layer {step:.2f}: one-ended strands (unsupported, attached < ½ extent)", len(strand), "= 0", not strand,
             "; ".join(strand[:3]) or f"{n_un} overhang regions ≥ 0.8, all attached along their length", kind=tag)]
    return R


PRN_CLS = {"free 0.60": 0.60, "integral 0.45": 0.45}


def thick_rows(p, tag="row", keys=None):
    R = []
    for k, v in p["thick"].items():
        if keys is not None and k not in keys:
            continue
        if keys is None and k.startswith("CTL"):
            continue
        cl = re.search(r"\((free 0\.60|integral 0\.45)\)", k)
        thr = PRN_CLS[cl.group(1)] if cl else (0.45 if "integral" in k else 0.60)
        c6 = pr("prn_c6")["thick"].get(k, {}).get("min")
        R.append(row("Print", f"{k} min normal to the section (c6 {fmt(c6) if c6 is not None else '—'})", v["min"], f"≥ {thr:.2f}",
                     v["min"] >= thr - 1e-9, f"at {fmt(v['at'])}" if v.get("at") else "", kind=tag))
    return R


def sec_print():
    p = pr("prn")
    thick_rows(p)
    NOTES.append("Print: no pillar in the screened scope (rear door heel, card, strip/chrome ends, corner, tub roof); the 0.70 pillar row is NOT JUDGED.")
    for L in "LR":
        for step, z0 in ((0.12, 13.38), (0.08, 13.42)):
            island_rows(L, step, z0)
    D7 = dump("dump_t3")
    cf, pan = D7["Cabin floor|BV"], D7["Rear floor pan|BV"]
    ov = cf[:, 0].max() - pan[:, 0].min()
    same = list(D7["Cabin floor|MN"]) == list(D7["Rear floor pan|MN"])
    row("Print", "cabin floor × pan overlap, same colour group (fused joint)", ov, "> 0 and same group", ov > 0 and same, f"group {D7['Cabin floor|MN'][0]}")
    th = min(np.ptp(cf[:, 2]), np.ptp(pan[:, 2]))
    row("Print", "cabin floor / pan wall (z thickness)", float(th), "≥ 0.60", th >= 0.60)
    f7, f6 = T3A["follow"], C6A["follow"]
    for n in ("Rear bench back", "Rear bench cushion"):
        same = list(D7[n + "|MN"]) == list(D7["L rear wheel tub|MN"])
        row("Print", f"{n} × tub overlap verts (c6 {f6[n][0]}, T3 {f7[n][0]}): fused same group", int(same), "= 1 (fused)", same,
            "inherited c6 condition, recorded (dispute2 item 8)")
    NOTES.append(f"Print: bench overlap counts measured by the G-FOLLOW sweep: back {f6['Rear bench back']} → {f7['Rear bench back']}, "
                 f"cushion {f6['Rear bench cushion']} → {f7['Rear bench cushion']} (inside, band); the ruling quotes 8→18 and 0→4 vertices from T2b.")
    # controls
    ctl("Print", "a: a 0.50 free wall (CTL box)", "FAIL", [dict(r, ok=r["value"] >= 0.60) for r in thick_rows(p, "c", ["CTL free wall 0.50"])])
    ctl("Print", "b: a 0.50 integral detail (CTL box)", "PASS", [dict(r, ok=r["value"] >= 0.45) for r in thick_rows(p, "c", ["CTL integral 0.50"])])
    ctl("Print", "c: a 0.30 heel (CTL box, free)", "FAIL", [dict(r, ok=r["value"] >= 0.60) for r in thick_rows(p, "c", ["CTL heel 0.30"])])
    ctl("Print", "d: an unsupported 0.45 island (CTL box at y −30.5, z 15.2)", "FAIL",
        island_rows("L", 0.12, 13.38, True, tag="c")[:1] + island_rows("L", 0.08, 13.42, True, tag="c")[:1])
    Z, U, yr = layer_stack("L")
    b = int(np.argmin(np.abs(np.array(Z) - 15.06)))
    st = np.zeros_like(U[b]); col = int(20.0 / PX_L)
    rows_ = np.nonzero(U[b][:, col])[0]; j0 = rows_.min()
    st[max(j0 - int(2.0 / PX_L), 0):j0 + 1, col:col + int(0.45 / PX_L)] = True
    ctl("Print", "e: one-ended strand (0.45 × 2.0 cantilever off the L skin at x 20, z 15.06)", "FAIL",
        island_rows("L", 0.12, 13.38, extra={b: st}, tag="c")[1:2])
    ctl("Print", "positive: the T3 layer stack with the CTL island excluded", "PASS", island_rows("L", 0.12, 13.38, tag="c"))


# =========================================================================================== legacy-c6 lane
LEG_OK = ("PASS", "OPEN, bounded", "SHOWN")


def _short(v, n=160):
    t = json.dumps(v, default=str)
    return t if len(t) <= n else t[:n] + "…"


def tw_rows(tw, tag="T3"):
    c6 = json.loads((S6 / "packet_f/run/report.json").read_text())["rows"]["3.turn-width"]["value"]
    R = []
    for y in ("0.0", "12.0", "-12.0", "22.0", "-22.0"):
        v = tw.get(y)
        d = None if v is None else abs(v - c6[y])
        R.append(row("LEGACY", f"turn-width equality y {y}: |c7 - c6|", d, f"≤ 1e-4 (c6 {c6[y]:.6f}; dispute1 §6)",
                     d is not None and d <= 1e-4, kind=tag))
    return R


def sec_legacy():
    import rear
    L = P / "legacy"
    j = json.loads((L / "report.json").read_text())
    c6 = json.loads((S6 / "packet_f/run/report.json").read_text())["rows"]
    for k, r in j["rows"].items():
        st = r["status"]
        if k == "legacy.turn-width 0.68-0.72":
            NOTES.append(f"legacy '{k}' ({st}) is removed by dispute1 §6 (not a target); recorded only, not judged.")
            continue
        s6 = (c6.get(k) or {}).get("status")
        ok = st in LEG_OK or (s6 is not None and st == s6)
        note = f"{r['kind']}; c6 {s6 or '—'} → {K.CAND.upper()} {st}" + ("" if st in LEG_OK or not ok else " (inherited)")
        rr = row("LEGACY", k, _short(r["value"]), r["rule"][:140], ok, note)
        rr["c6_value"] = _short((c6.get(k) or {}).get("value")) if k in c6 else None
        if st not in LEG_OK:
            rr["shown"] = (f"{st} (= c6 {s6}; kept status, not in the c6 RESULT)" if ok else f"**{st}**")
            if st.startswith("NOT"):
                NOTES.append(f"legacy row '{k}' {st} on T3 (c6 {s6}); inherited, not in the c6 RESULT")
    tw = j["rows"]["3.turn-width"]["value"]
    tw_rows(tw)
    row("LEGACY", "legacy-c6 lane RESULT (rear.py --profile legacy-c6)", j["result"], "PASS", j["result"] == "PASS",
        f"{len(j['bad'])} bad rows")
    for i, c in enumerate(j["controls"], 1):
        got = "FAIL" if any(v == "FAIL" for v in c["rows"].values()) else (
            "NOT JUDGED" if any(v == "NOT JUDGED" for v in c["rows"].values()) else "PASS")
        CTLS.append({"gate": "LEGACY", "id": f"#{i} {c['control']}", "expect": c["expected"], "got": got, "ok": bool(c["ok"]),
                     "note": str(c.get("note") or "")[:200], "rows": [f"{k} = {v}" for k, v in list(c["rows"].items())[:3]]})
    for c in j.get("retired_controls") or []:
        NOTES.append(f"legacy retired control (c6 receipt): {c['control']}: {c['reason']}")
    # turn-width equality: +0.05 turn-in on the T3 lid sections (synthetic arc through the T3 deck/face lines)
    run = rear.Run(L / "cand")
    S = rear.crease_all(run)
    syn = {}
    for y in rear.TURN_Y:
        r0 = (tw[str(y)] + 0.05) / math.radians(50.0)
        syn[str(y)] = rear.crease_section(rear.synth_profile(S[y], y, "arc", r0))
    tw2 = {k: (v["turn"] if v["ok"] else None) for k, v in syn.items()}
    ctl("LEGACY", "turn-width equality: lid at a +0.05 turn-in (synthetic arc on the T3 deck/face lines)", "FAIL",
        tw_rows(tw2, "ctl"), note="turn " + _short({k: round(v, 4) if v else v for k, v in tw2.items()}))
    ctl("LEGACY", "turn-width equality positive: c6 (T10e packet) turn widths", "PASS",
        tw_rows(c6["3.turn-width"]["value"], "ctl"))


def sec_d6():
    if K.CAND == "t3":
        return
    import c7d6rows
    c7d6rows.run(sys.modules[__name__])


def sec_d4():
    if K.CAND == "t3":
        return
    import c7d4rows
    c7d4rows.run(sys.modules[__name__])


SECTIONS = [sec_ax, sec_qfacet, sec_bumpend, sec_trim, sec_stock, sec_seat, sec_fit, sec_ends, sec_follow, sec_cut, sec_ring, sec_side, sec_regress, sec_topo, sec_print, sec_legacy, sec_d6, sec_d4]


STATIC_DISPUTES = [
    "G-STOCK: L/R roll+flange min stock 0.3364 < 0.45 at (27.19, ±27.48, 14.34) - FAIL as built.",
    "G-CUT kerf: chord sag of the door-sector / corner kerf 0.3902 / 0.3921 < 0.40 (full coverage) - FAIL; D-CUT per-pick gain "
    "[0.4985, 0.3101, 0.1776, 0.0621] vs ≥ 0.20 each - picks 3 and 4 FAIL (ruling §7 (iii): no new shape without a ruling).",
    "G-RING: quarter sector sequence 84/103 (19 angles 92.25–101.25° show a second dark line 13.31–14.29 after a 1.20 quarter strip); "
    "lip-inner vs AR + 0.33 − band 0.0577 > 0.02 - FAIL (ruling §7 (ii) bounded sector fallback is the lead's call).",
    "G-SIDE: regional body p95 gain 0.4652 < 0.50; door / fore-taper / fore-lower sectors worse than c6 (fore-flank T3 ≈ 2.4 mm forward "
    "of the trace). C0 recorded no regional c6 value (c6 re-measured here); tyre picks are builder-extracted and need co-sign; the body "
    "class definition is the builder's; the matcher leaves unmatched stations even on c6; control a fails only by arithmetic; control b "
    "does not discriminate against c6, so b′ (judged against T3) was added.",
    "G-REGRESS R1: the moved arch re-chords protected regions: quarter x < 48 two-way 0.979, crown band 0.0171, E7a 0.0296, flap "
    "0.0025/0.0030, skin above 24.99 0.0330, card above 24.99 0.0929 (all ≤ 1e-4) - FAIL.",
    "G-REGRESS R2: strip / chrome stations forward of end −0.5 are re-spaced linearly along the strip (up to 0.511 in x): two-way "
    "3.49e-4 / 4.19e-4 (L), 3.77e-4 / 4.43e-4 (R) > 1e-4 - FAIL.",
    "G-REGRESS R3: L rear door skin silhouette ID-XOR above z 24.99 design 1 px (both lanes) > 0 - FAIL.",
    "G-TOPO T1: the curl column formula round(66 × cols / 31) gives neither 110 nor 108 at 59 columns; judged on the stated 110 / 108 (PASS).",
    "G-TOPO T2: L/R rolled rear quarter export not byte-exact to c6 (float drift 1.9e-6, inside the 1e-5 G-REGRESS tolerance) - FAIL as ruled.",
    "G-TOPO T3: L/R rear door skin tiny 6 - inherited from c6 (also 6), but the rewritten-object row requires clean - FAIL.",
    "Print: corner fixed green group min 0.2871 / 0.2879 < 0.60 (c6 0.2074) - FAIL. Bench counts measured back 10→16, cushion 0→4 "
    "(the ruling quotes 8→18 / 0→4); the one-ended-strand definition is the builder's; the pillar row is NOT JUDGED (no pillar in scope).",
    "LEGACY: RESULT FAIL - 12 bad rows (1d.a L / E7a 1d.a forward 0.00667; 1d.i R normal jump 17.03° > 2°; 1g.roster; 1h.others-no-grow "
    "skin collapsed 110/66, 108/64; 1g.non-roster/equal-hash (E7b); E7c 1g.xor 18993 px; sharp-legality R rear quarter 15 new ≤ 30° edges; "
    "D4-1 / dispute5 geometry identity; legacy.roster). Most follow from c7 rewriting the rear-wheel region the c6 hash rows freeze; "
    "1d.i R and sharp-legality are real changes on the R rear quarter.",
    "LEGACY controls #72 (sanity, must PASS) got FAIL: the cand's sharp-legality row already fails on T3, so the sanity check cannot "
    "pass; #96 (E7c 2 px run) is NOT JUDGED: no isolated run site exists on T3's XOR map (18993 px).",
    "Methods recorded: QFACET is pass-only (stations dropped); fo_d → d2; card16; control b 0.4085; the ring ray method; union_thick; the "
    "BUMPEND station shift; the ring_e j fix; trivial controls; the C0 frozen B/C method difference; turn-width equality judged on "
    "y 0, ±12, ±22 against the c6 T10e packet values; legacy 'turn-width 0.68-0.72' removed (dispute1 §6).",
]


def _static():
    return STATIC_DISPUTES if K.CAND == "t3" else []


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_report():
    here = Path(__file__).resolve().parent
    files = {f"{K.CAND.upper()} blend": S7 / K.CAND / "Exterior-study.blend", "c6 blend (T10e)": S6 / "t10e/Exterior-study.blend",
             "B0 blend": S6 / "b0/Exterior-study.blend", f"{K.CAND.upper()} build.py": S7 / K.CAND / "build.py",
             **{t: here / t for t in ("c7report.py", "c7packet.py", "c7probe.py", "rear.py", "compare.py", "lanes.py", "matcher.py")}}
    sh = {k: _sha(v) for k, v in files.items() if Path(v).exists()}
    leg = json.loads((P / "legacy/report.json").read_text())
    nr, nc = sum(r["ok"] for r in ROWS), sum(c["ok"] for c in CTLS)
    res = "PASS" if nr == len(ROWS) and nc == len(CTLS) else "FAIL"
    L = [f"# c7 C1 gate packet — {K.CAND.upper()} vs c6 (T10e)", "",
         ("Spec: ruling-c7-final §2–§4, §6; dispute1 (incl. addendum 6–7), dispute2, dispute3"
          + ("" if K.CAND == "t3" else ", dispute4, dispute5, dispute6 (§2–§8)") + ". A FAIL is reported as measured."), "",
         "## Commands", "", "```",
         f"cd Antares/agents/tools; TMPDIR={K.S}/tmp_int python3 c7packet.py probes",
         f"TMPDIR={K.S}/tmp_int {leg['command']}",
         f"TMPDIR={K.S}/tmp_int python3 c7report.py", "```", "", "## Hashes (sha256)", ""]
    L += [f"- {k}: `{v}`" for k, v in sh.items()]
    L += ["", "## Rows", "", "| gate | row | value | threshold | result | note |", "|---|---|---|---|---|---|"]
    esc = lambda t: str(t).replace("|", "/").replace("\n", " ")
    for r in ROWS:
        L.append(f"| {r['gate']} | {esc(r['id'])} | {esc(fmt(r['value']))} | {esc(r['thr'])} | {r.get('shown') or ('PASS' if r['ok'] else '**FAIL**')} | {esc(r['note'])} |")
    L += ["", "## Controls", "", "| gate | control | expected | got | result | rows |", "|---|---|---|---|---|---|"]
    for c in CTLS:
        v = (f"{'FAILED' if c['got'] == 'FAIL' else 'PASSED'} as required" if c["ok"] else f"**MISBEHAVED** (got {c['got']})")
        L.append(f"| {c['gate']} | {esc(c['id'])} | {c['expect']} | {c['got']} | {v} | {esc('; '.join(c['rows']))} {esc(c['note'])} |")
    L += ["", "## NOT JUDGED", ""] + [f"- {n}" for n in NOTES if "NOT JUDGED" in n or "NOT SHOWN" in n] + (
        ["- LEGACY control #96 (E7c 2 px run): NOT JUDGED, no run site on T3."] if K.CAND == "t3" else [])
    L += ["", "## Notes", ""] + [f"- {n}" for n in NOTES if "NOT JUDGED" not in n and "NOT SHOWN" not in n]
    L += ["", "## DISPUTE items", ""] + [f"{i}. {d}" for i, d in enumerate(_static() + DISPUTES, 1)]
    prior = {}
    for tag in ("t3", "t4"):
        pj = S7 / ("packet" if tag == "t3" else f"packet_{tag}") / "report.json"
        if tag != K.CAND and pj.exists():
            prior[tag] = {(r["gate"], r["id"]): r for r in json.loads(pj.read_text())["rows"]}
    L += ["", "## FAIL rows (INHERITED = same value and FAIL on T3; c6 value shown where the row exists on c6)", "",
          "| gate | row | value | cap | T4 | T3 | c6 | class |", "|---|---|---|---|---|---|---|---|"]
    seen = set()
    for r in ROWS:
        if r["ok"] or (r["gate"], r["id"]) in seen:
            continue
        seen.add((r["gate"], r["id"]))
        pv = {t: prior[t].get((r["gate"], r["id"])) for t in prior}
        cur = fmt(r["value"])
        same3 = pv.get("t3") is not None and fmt(pv["t3"]["value"]) == cur and not pv["t3"]["ok"]
        same4 = pv.get("t4") is not None and fmt(pv["t4"]["value"]) == cur and not pv["t4"]["ok"]
        c6v = r.get("c6_value")
        same6 = c6v is not None and fmt(c6v) == cur
        cls = "INHERITED (= T3)" if same3 else "INHERITED (= c6)" if same6 else "NEW vs T3" + (" (= T4)" if same4 else "")
        r["class"] = cls
        sv = lambda t: esc(fmt(pv[t]["value"])) + ("" if pv[t]["ok"] else " F") if pv.get(t) else "—"
        L.append(f"| {r['gate']} | {esc(r['id'])} | {esc(cur)} | {esc(r['thr'])} | {sv('t4')} | {sv('t3')} | "
                 f"{esc(fmt(c6v)) if c6v is not None else '—'} | {cls} |")
    L += ["", f"CONTROLS {nc}/{len(CTLS)}", f"ROWS {nr}/{len(ROWS)}", f"RESULT: {res}", ""]
    (P / "report.md").write_text("\n".join(L))
    (P / "report.json").write_text(json.dumps({"rows": ROWS, "controls": CTLS, "notes": NOTES,
                                               "disputes": _static() + DISPUTES, "hashes": sh,
                                               "result": res, "rows_ok": [nr, len(ROWS)], "controls_ok": [nc, len(CTLS)]},
                                              indent=1, default=str))
    print(f"CONTROLS {nc}/{len(CTLS)}\nROWS {nr}/{len(ROWS)}\nRESULT: {res}")


def main():
    for s in SECTIONS:
        s()
    for r in ROWS:
        print(f"{'PASS' if r['ok'] else 'FAIL'}  {r['gate']:14s} {r['id']} = {fmt(r['value'])}  ({r['thr']}) {r['note']}")
    for c in CTLS:
        print(f"{'ok ' if c['ok'] else 'BAD'} {c['gate']:14s} {c['id']}: expect {c['expect']} got {c['got']}  {c['rows'][:2]}")
    write_report()


if __name__ == "__main__":
    main()
