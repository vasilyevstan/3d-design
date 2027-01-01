#!/usr/bin/env python3
"""G-CATCH (A3.4) on G1, A5 reader fix plus the Amendment 8 pocket datum (A8.1 gear_a2.stock_pocket()).
A5: a caught stretch is backed but is not a foot; an uncaught sample goes to the ordinary A3.5 Rule 1 with real feet >= 0.40
biting >= 0.030 on the immediately prior course.
A8.1: an uncaught run on the stock-caught course 1.76 (main units) passes only if (1) bounded on both sides along its chain by
caught/backed stretches >= 0.40, (2) length <= 0.60, (3) every sample bites the deposited stock top-course bead >= 0.030 (F8),
(4) every sample's centre lies inside the deposited stock footprint of the top course or the course below it, (5) catch gap
<= 0.245. CATCH_D 0.25 and CATCH_GAP 0.245 unchanged; any other uncaught sample is an ordinary Rule-1 FAIL.
Controls (must FAIL, each on the condition named):
  A3.4  C-stock_short (stock 1.00 short; re-sliced) cond 2; C-stock130 (STOCK_TOP 1.30; re-sliced) cond 5   [WR, BR]
  A8.2  plants on the G1 lay_a3 road stream (reader-level G-code edits, WR):
        C-POCKET-FLOOR  delete the WR stock z 1.28 roads within 0.40 of the run            -> cond 4
        C-POCKET-LONG   delete WR stock top-course Top-surface roads 16246 and 16247        -> cond 2
        C-POCKET-FOOT   insert a travel in the WR loop 0.30 after the run's end              -> cond 1
        C-POCKET-BITE   move the WR stock top outer-wall road 16242 by +0.20 x               -> cond 3
        C-POCKET-OFF    stock 0.60 short at the aft end (re-sliced, ctl stock_short060)    -> cond 2 and 4  [WR, BR]
  positive: the unmodified G1 (WR, BR, BL pass by pocket, WL caught).
  A9.1  C-POCKET-BITE-W  (replaces C-POCKET-BITE) every stock top-course road within 1.0 of the run at width 0.05 -> cond 3
        only (1, 2, 4, 5 PASS); plants by rule at the stream's qualifying pocket (A9.1(3)); the min-bite source road is reported.
  positive (A9.1(4)): the unmodified stream reads PASS with every pocket listed and qualifying.
usage: catch_a5.py LAY RUN --log F [--only-base]"""
import sys, json, argparse, hashlib
from pathlib import Path
import numpy as np
import shapely as sh
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths_gear as PG  # noqa: E402
import gear_a2 as A2  # noqa: E402
from common_a380 import gate, ctl, info, LOGF  # noqa: E402

A2_SHA = hashlib.sha256(Path(A2.__file__).read_bytes()).hexdigest()[:16]
ME_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
SITE_WR = (2.85, -1.27)       # A8.0 P1 WR run (2.862, -1.187) -> (2.838, -1.360)


_SP0 = A2.stock_pocket
_RCUR = [None]


def _stock_pocket_src(pts, w, ok, s0, s1, closed, st, gap, step=0.005):
    """A9.1 report-only addition (P6): wraps gear_a2.stock_pocket (unchanged, sha above) and adds the min-bite sample's
    source road id and feature type (the best-biting stock top-course bead at the minimum-bite sample)"""
    p = _SP0(pts, w, ok, s0, s1, closed, st, gap, step)
    try:
        if st is not None and len(st.get("top_idx", [])) and _RCUR[0] is not None:
            N = len(pts); ii = np.arange(s0, s1 + 1) % N; q = pts[ii]; wq = w[ii]
            d = np.asarray(sh.distance(sh.points(q)[:, None], st["top_segs"][None, :]))
            B = 0.5 * (wq[:, None] + st["top_w"][None, :]) - d
            k = int(np.argmin(B.max(axis=1))); jj = int(np.argmax(B[k])); j = int(st["top_idx"][jj]); R = _RCUR[0]
            p["bite_src"] = dict(sample=[round(float(q[k, 0]), 3), round(float(q[k, 1]), 3)], road=j, feat=R["feats"][R["feat"][j]],
                                 w=round(float(st["top_w"][jj]), 3), bite=round(float(B[k, jj]), 3))
    except Exception as e:  # report-only
        p["bite_src"] = dict(err=str(e))
    return p


A2.stock_pocket = _stock_pocket_src


def fmt_src(p):
    b = p.get("bite_src") if p else None
    if not b: return "min-bite source n/a"
    if "err" in b: return "min-bite source error %s" % b["err"]
    return "min-bite sample %s from road %d %s (w %.3f, bite %.3f)" % (tuple(b["sample"]), b["road"], b["feat"], b["w"], b["bite"])


def unit_ctx(R, lay, name):
    L = json.loads((Path(lay) / "layout.json").read_text()); U = {u["unit"]: u for u in L["units"]}
    u = U[name]; T = np.asarray(u["vols"][0]["translate"])
    stv = [v for v in u["vols"] if v["colour"] == "stock"]
    bb = np.asarray(stv[0]["bbox"]); sbox = (bb[0] - T, bb[1] - T)
    mu = R["model"] & (R["obj"] == PG.obj_of(R, u["index"]))
    return T, sbox, mu


def read_unit(R, lay, name):
    _RCUR[0] = R
    T, sbox, mu = unit_ctx(R, lay, name)
    st = A2.stock_set(R, mu, T, sbox)
    c = A2.rule1(R, mu, T, A2.CATCH_TOP, st=st, catch=True, pocket=True)
    gap = c.get("gap")
    ok = c["present"] and gap is not None and gap <= A2.CATCH_GAP + 1e-9 and not c["bad"]
    unc = c["n_unb"] - c["n_caught"]
    pk = c.get("pockets", [])
    npk = sum(p["ok"] for p in pk)
    t = ("course %.2f over the stock (top course %s): catch gap %s (<=0.245); unbacked samples %d, caught %d (%.2f %%; centreline <=0.25 of a stock top-course road); "
         "uncaught %d samples (%.3f mm) in %d runs: qualifying A8.1 pockets %d [%s]; to the ordinary Rule 1 (feet >=0.40 biting >=0.030 on the immediately prior course): runs %d, failing %d%s" % (
             A2.CATCH_TOP, None if st is None else "%.2f" % st["top"], gap, c["n_unb"], c["n_caught"], 100.0 * c["n_caught"] / max(c["n_unb"], 1),
             unc, 0.005 * unc, len(pk), npk, "; ".join("%s %s %s; %s" % (p["feat"], "POCKET" if p["ok"] else "not a pocket", A2._fmt_pocket(p), fmt_src(p)) for p in pk[:4]) + (" ... +%d" % (len(pk) - 4) if len(pk) > 4 else ""),
             len(c["runs"]), len(c["bad"]),
             (" e.g. " + "; ".join("z %.2f %s span %.3f feet %s at %s" % (r["z"], r["feat"], r["span"], r["foot"], r["xy"]) for r in c["bad"][:3])) if c["bad"] else ""))
    head = ("100 %% caught, or pocket per A8.1, %d run%s" % (npk, "" if npk == 1 else "s")) if ok else "NOT (100 % caught, or pocket per A8.1)"
    return dict(ok=ok, t=head + ": " + t, pockets=pk, st=st, T=T, mu=mu, c=c)


def site_pocket(r, xy=SITE_WR, tol=0.40):
    """the pocket-evaluated run at / containing the site (nearest run to xy within tol), or None"""
    best = None
    for p in r["pockets"]:
        a, b = np.asarray(p["xy0"]), np.asarray(p["xy1"])
        g = sh.linestrings([a, b]) if np.hypot(*(a - b)) > 1e-9 else sh.points(a)
        d = float(sh.distance(g, sh.points(xy)))
        if d <= tol and (best is None or d < best[0]): best = (d, p)
    return None if best is None else best[1]


def copyR(R):
    N = len(R["x0"])
    return {k: (v.copy() if isinstance(v, np.ndarray) and v.shape[:1] == (N,) else v) for k, v in R.items()}


def drop_roads(R, idx):
    R2 = copyR(R); R2["model"][np.asarray(idx, int)] = False; return R2


def insert_travel(R, j, p):
    """split road j at point p (plate frame) and insert a travel row between the halves (a G-code travel: no extrusion, so the
    chain reader breaks the loop there)"""
    N = len(R["x0"]); R2 = {}
    for k, v in R.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (N,):
            R2[k] = np.insert(v, j + 1, np.stack([v[j], v[j]]), axis=0)
        else: R2[k] = v
    # rows: j = first half (x0 -> p), j+1 = travel (p -> p, not a model road), j+2 = second half (p -> x1)
    R2["x1"][j], R2["y1"][j] = p
    R2["x0"][j + 1], R2["y0"][j + 1], R2["x1"][j + 1], R2["y1"][j + 1] = p[0], p[1], p[0], p[1]
    R2["model"][j + 1] = False
    R2["feat"][j + 1] = -1
    R2["x0"][j + 2], R2["y0"][j + 2] = p
    return R2


def foot_plant(R, lay, base, ahead=0.30, unit="WR", xy=SITE_WR):
    """C-POCKET-FOOT: the loop point 0.30 (arc) after the pocket run's last sample, in print order; split that road"""
    T, sbox, mu = unit_ctx(R, lay, unit)
    z = np.round(R["ztop"], 4)
    idx = np.where(mu & (z == A2.CATCH_TOP))[0]
    p = site_pocket(base, xy)
    for ch in A2._chains(R, idx):
        pts, w, closed = A2._chain_pts(R, ch, T)
        d = np.hypot(pts[:, 0] - p["xy1"][0], pts[:, 1] - p["xy1"][1]); k1 = int(np.argmin(d))
        if d[k1] > 2e-3: continue
        N = len(pts); acc, k = 0.0, k1
        while acc < ahead - 1e-12:
            kn = (k + 1) % N if closed else k + 1
            if kn >= N: break
            acc += float(np.hypot(*(pts[kn] - pts[k]))); k = kn
        q = pts[k] + T[:2]
        for j in ch:
            a = np.array([R["x0"][j], R["y0"][j]]); b = np.array([R["x1"][j], R["y1"][j]])
            if float(sh.distance(sh.linestrings([a, b]), sh.points(q))) <= 1e-6 and np.hypot(*(q - a)) > 1e-4 and np.hypot(*(q - b)) > 1e-4:
                return insert_travel(R, j, (float(q[0]), float(q[1]))), dict(road=int(j), at=[round(float(q[0] - T[0]), 3), round(float(q[1] - T[1]), 3)], arc=round(acc, 3), run_end=p["xy1"])
        return None, dict(why="split point falls on a road end", at=(q - T[:2]).round(3).tolist())
    return None, dict(why="pocket run not found on a 1.76 chain")


def floor_plant(R, lay, base, unit="WR", xy=SITE_WR):
    T, sbox, mu = unit_ctx(R, lay, unit)
    st = base["st"]; z = np.round(R["ztop"], 4)
    p = site_pocket(base, xy)
    run = sh.linestrings([p["xy0"], p["xy1"]])
    ii = np.where(st["mask"] & (z == st["below"]))[0]
    segs = sh.linestrings(np.stack([np.c_[R["x0"][ii] - T[0], R["y0"][ii] - T[1]], np.c_[R["x1"][ii] - T[0], R["y1"][ii] - T[1]]], 1))
    hit = ii[np.asarray(sh.distance(segs, run)) <= 0.40 + 1e-9]
    return drop_roads(R, hit), dict(z=st["below"], ndel=int(len(hit)), roads=[int(x) for x in hit[:12]], feats=sorted(set(R["feats"][R["feat"][x]] for x in hit)))


def check_road(R, lay, j, feat, a, b, tol=0.01, unit="WR"):
    T, sbox, mu = unit_ctx(R, lay, unit)
    z = np.round(R["ztop"], 4)
    A = np.array([R["x0"][j] - T[0], R["y0"][j] - T[1]]); B = np.array([R["x1"][j] - T[0], R["y1"][j] - T[1]])
    okk = bool(mu[j] and R["feats"][R["feat"][j]] == feat and np.allclose(A, a, atol=tol) and np.allclose(B, b, atol=tol))
    return okk, "road %d %s z %.2f (%.3f,%.3f)->(%.3f,%.3f)" % (j, R["feats"][R["feat"][j]], z[j], *A, *B)


def top_roads_near(R, lay, base, unit, xy, feat, dmax):
    """stock top-course roads of role `feat` within dmax of the pocket run (unit frame), nearest first"""
    T, sbox, mu = unit_ctx(R, lay, unit)
    st = base["st"]; z = np.round(R["ztop"], 4); p = site_pocket(base, xy)
    run = sh.linestrings([p["xy0"], p["xy1"]]) if np.hypot(*(np.subtract(p["xy0"], p["xy1"]))) > 1e-9 else sh.points(p["xy0"])
    ii = np.where(st["mask"] & (z == st["top"]))[0]
    ii = np.array([j for j in ii if R["feats"][R["feat"][j]] == feat], int)
    if not len(ii): return []
    segs = sh.linestrings(np.stack([np.c_[R["x0"][ii] - T[0], R["y0"][ii] - T[1]], np.c_[R["x1"][ii] - T[0], R["y1"][ii] - T[1]]], 1))
    d = np.asarray(sh.distance(segs, run)); o = np.argsort(d)
    return [(int(ii[k]), float(d[k])) for k in o if d[k] <= dmax + 1e-9]


def biting_roads(R, lay, base, unit, xy):
    """every stock top-course road that bites any sample of the pocket run by >= 0.030 (F8), with its bite"""
    T, sbox, mu = unit_ctx(R, lay, unit)
    st = base["st"]; z = np.round(R["ztop"], 4); p = site_pocket(base, xy)
    a, b = np.asarray(p["xy0"]), np.asarray(p["xy1"]); n = max(2, int(np.ceil(np.hypot(*(b - a)) / 0.005)) + 1)
    q = sh.points(np.c_[np.linspace(a[0], b[0], n), np.linspace(a[1], b[1], n)])
    ii = np.where(st["mask"] & (z == st["top"]))[0]
    segs = sh.linestrings(np.stack([np.c_[R["x0"][ii] - T[0], R["y0"][ii] - T[1]], np.c_[R["x1"][ii] - T[0], R["y1"][ii] - T[1]]], 1))
    wq = float(np.median(R["w"][mu & (z == A2.CATCH_TOP)]))
    d = np.asarray(sh.distance(q[:, None], segs[None, :]))
    bite = (0.5 * (wq + R["w"][ii][None, :]) - d).max(axis=0)
    return [(int(ii[k]), R["feats"][R["feat"][ii[k]]], round(float(bite[k]), 3)) for k in np.argsort(-bite) if bite[k] >= A2.P.BITE - 1e-9]


def move_away(R, lay, unit, xy, roads, dist=0.20):
    """shift each road by dist along its in-plane normal, away from the pocket site (plate frame copy)"""
    T, sbox, mu = unit_ctx(R, lay, unit); R2 = copyR(R); s = np.asarray(xy) + T[:2]
    for j in roads:
        a = np.array([R["x0"][j], R["y0"][j]]); b = np.array([R["x1"][j], R["y1"][j]]); t = b - a
        nrm = np.array([-t[1], t[0]]) / max(np.hypot(*t), 1e-12)
        if np.dot(0.5 * (a + b) - s, nrm) < 0: nrm = -nrm
        R2["x0"][j] += dist * nrm[0]; R2["y0"][j] += dist * nrm[1]; R2["x1"][j] += dist * nrm[0]; R2["y1"][j] += dist * nrm[1]
    return R2


def bitew_plant(R, lay, base, unit, xy, wnew=0.05, dmax=1.0):
    """A9.1 C-POCKET-BITE-W: every stock top-course road (any feature) whose centreline lies within 1.0 of any run sample gets
    deposited width 0.05 (E re-scaled); centrelines, the z 1.28 course, travel and order unchanged"""
    T, sbox, mu = unit_ctx(R, lay, unit)
    st = base["st"]; z = np.round(R["ztop"], 4); p = site_pocket(base, xy)
    a, b = np.asarray(p["xy0"]), np.asarray(p["xy1"])
    run = sh.linestrings([a, b]) if np.hypot(*(b - a)) > 1e-9 else sh.points(a)
    ii = np.where(st["mask"] & (z == st["top"]))[0]
    segs = sh.linestrings(np.stack([np.c_[R["x0"][ii] - T[0], R["y0"][ii] - T[1]], np.c_[R["x1"][ii] - T[0], R["y1"][ii] - T[1]]], 1))
    sel = ii[np.asarray(sh.distance(segs, run)) <= dmax + 1e-9]
    R2 = copyR(R); N = len(R["x0"]); rows = []
    for j in sel:
        w0 = float(R["w"][j]); f = wnew / w0 if np.isfinite(w0) and w0 > 0 else 0.0
        rows.append((int(j), R["feats"][R["feat"][j]], round(w0, 3)))
        R2["w"][j] = wnew
        for k in ("e", "E", "de", "dE", "epm"):
            if k in R2 and isinstance(R2[k], np.ndarray) and R2[k].shape[:1] == (N,): R2[k][j] = R2[k][j] * f
    return R2, rows


def judge(name, unit, r, need, site=True, xy=SITE_WR, only=False):
    """control verdict: the gate must FAIL and, on the planted run, every condition in `need` must FAIL; only=True (A9.1
    C-POCKET-BITE-W isolation): every other condition must PASS on the planted run"""
    p = site_pocket(r, xy) if site else None
    if site:
        cond_fail = p is not None and all(not p["c"][k] for k in need)
        if only and p is not None:
            others = [k for k in ("c1", "c2", "c3", "c4", "c5") if k not in need]
            iso = all(p["c"][k] for k in others)
            info("%s %s isolation: conditions %s on the planted run: %s -> %s; %s" % (name, unit, "+".join(k[1:] for k in others),
                 " ".join("(%s) %s" % (k[1:], "PASS" if p["c"][k] else "FAIL") for k in others), "isolated" if iso else "NOT isolated", fmt_src(p)))
            cond_fail = cond_fail and iso
        where = ("planted run %s" % A2._fmt_pocket(p)) if p else "NO planted run found at the site"
    else:
        pk = r["pockets"]; nq = [p_ for p_ in pk if not p_["ok"]]
        cond_fail = bool(nq) and all(all(not p_["c"][k] for k in need) for p_ in nq)     # every non-qualifying run fails the named condition(s)
        where = "uncaught runs %d: %s" % (len(pk), "; ".join(A2._fmt_pocket(p_) for p_ in pk[:3]))
    passed = r["ok"] or not cond_fail
    ctl("%s %s" % (name, unit), passed, "G-CATCH (A8.1) %s; required: condition %s FAIL%s -> %s; %s | %s" % (
        "PASS" if r["ok"] else "FAIL", "+".join(k[1:] for k in need), " and every other condition PASS" if only else "", "met" if cond_fail else "NOT met", where, r["t"][:900]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("lay"); ap.add_argument("run"); ap.add_argument("--log"); ap.add_argument("--only-base", action="store_true")
    a = ap.parse_args()
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    lay = Path(a.lay)
    R = PG.load_stream(str(lay / "G1/G1.gcode.3mf"))
    info("A8 G-CATCH read: stream %s sha %s; gear_a2.py sha %s (stock_pocket A8.1), catch_a5.py sha %s; CATCH_D %.2f, CATCH_GAP %.3f, pocket length <= %.2f, feet >= %.2f, bite >= %.3f" % (
        lay / "G1/G1.gcode.3mf", R["sha"][:16], A2_SHA, ME_SHA, A2.CATCH_D, A2.CATCH_GAP, A2.POCKET_LEN, A2.POCKET_FOOT, A2.P.BITE))
    base = {n: read_unit(R, lay, n) for n in ("WR", "WL", "BR", "BL")}
    for n in ("WR", "WL", "BR", "BL"):
        gate("G-CATCH[G1] %s" % n, base[n]["ok"], base[n]["t"] + "; G-STOCK unchanged (see G-STOCK); physical NOT PASS until the G1 print shows the stock pulled cleanly and no tag > 0.20 under the beam aft end")
    for n in ("WR", "WL", "BR", "BL"):
        for p in base[n]["pockets"]:
            info("A8.1 pocket %s: %s %s" % (n, "QUALIFIES" if p["ok"] else "does NOT qualify", A2._fmt_pocket(p)))
    if a.only_base: return
    # ---------------- A3.4 controls (unchanged), re-sliced streams, now read with the pocket datum
    for c, need in (("stock_short", ("c2",)), ("stock130", ("c5",))):
        lc = lay / "ctl" / c
        if not (lc / "G1/G1.gcode.3mf").exists():
            info("C-%s: control stream missing -> CONTROL NOT RUN" % c); continue
        Rc = PG.load_stream(str(lc / "G1/G1.gcode.3mf"))
        for n in ("WR", "BR"):
            judge("C-%s" % c, n, read_unit(Rc, lc, n), need, site=False)
        del Rc
    # ---------------- A8.2 plants on the G1 road stream at the pocket site
    # lay_a3: the ruling's WR site and road ids. A8 fallback (b) (gear/run6): the WR site has no pocket, so the same plants are
    # built by the same rules at the pocket that exists (rule-selected roads; the rules reproduce the ruling's ids on lay_a3).
    unit, xy = "WR", SITE_WR
    if site_pocket(base["WR"]) is None:
        q = [(n, p) for n in ("WR", "WL", "BR", "BL") for p in base[n]["pockets"] if p["ok"]]
        if q:
            unit, p0 = q[0]; xy = tuple(0.5 * (np.asarray(p0["xy0"]) + np.asarray(p0["xy1"])))
            info("A8.2 plants: no WR pocket at %s on this G1; the plants are built at the %s pocket %s (%d qualifying pocket%s on this G1) by the same rules" % (
                SITE_WR, unit, A2._fmt_pocket(p0), len(q), "" if len(q) == 1 else "s"))
        else: unit = None
    b = base[unit] if unit else None
    if unit is None or site_pocket(b, xy) is None:
        info("A8.2 plants: no pocket run on this G1 (100 %% caught on every main unit) -> every plant NO SITE")
        for nm in ("C-POCKET-FLOOR", "C-POCKET-LONG", "C-POCKET-FOOT", "C-POCKET-BITE"): ctl(nm, True, "NO SITE")
    else:
        U = unit
        R2, d = floor_plant(R, lay, b, U, xy)
        info("C-POCKET-FLOOR plant: deleted %d %s stock z %.2f roads within 0.40 of the run (%s) %s" % (d["ndel"], U, d["z"], d["feats"], d["roads"]))
        if d["ndel"]: judge("C-POCKET-FLOOR", U, read_unit(R2, lay, U), ("c4",), xy=xy)
        else: ctl("C-POCKET-FLOOR " + U, True, "NO SITE (no z 1.28 road within 0.40)")
        del R2
        # C-POCKET-LONG: the stock top-course Top-surface roads within 0.40 of the run (the hatch ends next to the pocket)
        tl = top_roads_near(R, lay, b, U, xy, "Top surface", 0.40)
        info("C-POCKET-LONG rule (stock top-course Top-surface roads within 0.40 of the run): %s" % [(j, round(dd, 3)) for j, dd in tl])
        if U == "WR" and xy == SITE_WR:
            ok1, t1 = check_road(R, lay, 16246, "Top surface", (2.923, -0.770), (2.301, -1.393)); ok2, t2 = check_road(R, lay, 16247, "Top surface", (1.743, -1.393), (2.923, -0.213))
            info("C-POCKET-LONG plant: delete %s; %s (identity %s; rule selects %s: %s)" % (t1, t2, ok1 and ok2, sorted(j for j, _ in tl), sorted(j for j, _ in tl) == [16246, 16247]))
            longs = [16246, 16247] if ok1 and ok2 else []
        else:
            longs = [j for j, _ in tl]
            info("C-POCKET-LONG plant: delete %s" % "; ".join(check_road(R, lay, j, R["feats"][R["feat"][j]], (0, 0), (0, 0), unit=U)[1] for j in longs))
        if longs: judge("C-POCKET-LONG", U, read_unit(drop_roads(R, longs), lay, U), ("c2",), xy=xy)
        else: ctl("C-POCKET-LONG " + U, True, "NO SITE (no top-course Top-surface road within 0.40 / ids do not match)")
        R2, d = foot_plant(R, lay, b, unit=U, xy=xy)
        info("C-POCKET-FOOT plant: %s" % d)
        if R2 is not None: judge("C-POCKET-FOOT", U, read_unit(R2, lay, U), ("c1",), xy=xy)
        else: ctl("C-POCKET-FOOT " + U, True, "NO SITE (%s)" % d)
        del R2
        # C-POCKET-BITE: the stock top-course Outer-wall road nearest the run, moved 0.20 away from it (lay_a3: 16242 +0.20 x)
        tw = top_roads_near(R, lay, b, U, xy, "Outer wall", 0.60)
        if U == "WR" and xy == SITE_WR:
            ok3, t3 = check_road(R, lay, 16242, "Outer wall", (3.140, 0.0), (3.140, -1.610))
            info("C-POCKET-BITE plant: move %s by +0.20 x (identity %s; rule selects %s)" % (t3, ok3, tw[:1]))
            R2 = None
            if ok3: R2 = copyR(R); R2["x0"][16242] += 0.20; R2["x1"][16242] += 0.20
        else:
            R2 = move_away(R, lay, U, xy, [tw[0][0]]) if tw else None
            info("C-POCKET-BITE plant: move %s by 0.20 away from the run" % (check_road(R, lay, tw[0][0], "Outer wall", (0, 0), (0, 0), unit=U)[1] if tw else "NO SITE"))
        if R2 is not None:
            r2 = read_unit(R2, lay, U); p2 = site_pocket(r2, xy)
            info("SUPERSEDED (A9.1) C-POCKET-BITE %s: G-CATCH %s; planted run %s; %s" % (U, "PASS" if r2["ok"] else "FAIL", A2._fmt_pocket(p2) if p2 else "not found", fmt_src(p2)))
            del R2
        # A9.1 C-POCKET-BITE-W (replaces C-POCKET-BITE): every stock top-course road within 1.0 of the run at width 0.05
        R2, rows = bitew_plant(R, lay, b, U, xy)
        info("C-POCKET-BITE-W plant (A9.1): %d stock top-course roads within 1.0 of the run set to width 0.05 (E re-scaled): %s" % (len(rows), rows))
        if rows: judge("C-POCKET-BITE-W", U, read_unit(R2, lay, U), ("c3",), xy=xy, only=True)
        else: ctl("C-POCKET-BITE-W " + U, True, "NO SITE (no stock top-course road within 1.0)")
        del R2
        # INFO (not a ruled control): every top-course road that bites the run moved 0.20 away -> condition 3 must FAIL
        br = biting_roads(R, lay, b, U, xy)
        R2 = move_away(R, lay, U, xy, [j for j, _, _ in br])
        r2 = read_unit(R2, lay, U); p2 = site_pocket(r2, xy)
        info("INFO C-POCKET-BITE-ALL (not a ruled control): the %d stock top-course roads biting the run %s moved 0.20 away -> G-CATCH %s; planted run %s; condition 3 %s" % (
            len(br), br, "PASS" if r2["ok"] else "FAIL", A2._fmt_pocket(p2) if p2 else "not found", ("FAILS" if not p2["c"]["c3"] else "passes") if p2 else "n/a"))
        del R2
    # ---------------- C-POCKET-OFF (re-sliced: stock 0.60 short at the aft end)
    lc = lay / "ctl" / "stock_short060"
    if not (lc / "G1/G1.gcode.3mf").exists():
        info("C-POCKET-OFF: control stream missing -> CONTROL NOT RUN")
    else:
        Rc = PG.load_stream(str(lc / "G1/G1.gcode.3mf"))
        for n in ("WR", "BR"):
            judge("C-POCKET-OFF", n, read_unit(Rc, lc, n), ("c2", "c4"), site=False)
    posok = all(base[n]["ok"] and all(p["ok"] for p in base[n]["pockets"]) for n in ("WR", "WL", "BR", "BL"))
    info("%s A9.1(4) positive control: the unmodified stream reads PASS with every pocket listed and qualifying -> %s" % (
        "POSITIVE CONTROL OK:" if posok else "POSITIVE CONTROL FAIL:", ", ".join("%s %s (runs %d, qualifying pockets %d)" % (
            n, "PASS" if base[n]["ok"] else "FAIL", len(base[n]["pockets"]), sum(p["ok"] for p in base[n]["pockets"])) for n in ("WR", "WL", "BR", "BL"))))


if __name__ == "__main__":
    main()
