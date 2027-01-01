"""A13.2 G-CRADLE (1)-(4) on the packed A13 P1F stream (road table from finish_run's P1F-roads.npz, sha-checked), with
the A13.3 cradle classification. (5) is the CAD check in cradle.json (p1f_cradle.py::cad_checks).

  cradle_gate.py RUN_DIR [--plant NAME] [--out JSON]

(1) gap: every 0.10 sample of a permanent road at Z >= 0.56 whose bead overlaps a cradle road in plan by >= 0.5 w
    (sample centre inside that cradle capsule), with no permanent bead between (reading disclosed in REPORT.md): the
    highest such cradle top = bead bottom - 0.24 +- 0.005, and no cradle top in (bottom - 0.235, bottom].
    Capsule containment on a 0.02 body-plan raster (cell centres).
(2) lateral: per course, edge-to-edge air cradle capsule <-> permanent capsule >= 0.30 (exact shapely distances);
    a non-cradle road lying only partly inside the cradle section (+) 0.25 fails.
(3) trap: no permanent road on a lower course overlaps in plan a cradle road (raster screen, exact shapely confirm).
(4) every cradle road T0; P1F changes 191.
"""
import argparse, ctypes as Ct, json, sys, time
from pathlib import Path
import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
B = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "mouth"))
import mouth_lib as M          # noqa: E402
import cradle_class as CC      # noqa: E402
import finish_plants as PL     # noqa: E402

NONPART = ("Support", "Support interface", "Support transition", "Raft", "Brim", "Skirt", "Prime tower", "Custom", "Wipe")
STEP = .02; LO = np.array([5.0, -25.0]); HI = np.array([265.0, 25.0]); ZMAX = 12.0
# A15 canvas: the raster / in-bounds window must hold the whole A15 cradle (Omega X 12.0-257.3, |Y| <= 19.0, capsules
# +0.25) and every aircraft road over it; it was X 41-236 / |Y| <= 19 for the A13 Omega (45-232). No metric, threshold
# or definition change: the gate now reads the chin and rear cradles the A15.2 Omega added (disclosed).
lib = Ct.CDLL(str(B / "finish/raster.dylib"))
P_ = np.ctypeslib.ndpointer
lib.cap.argtypes = [P_(np.float64, flags="C_CONTIGUOUS"), Ct.c_int, P_(np.uint8, flags="C_CONTIGUOUS"), Ct.c_int, Ct.c_int, Ct.c_double]
NX, NY = (np.ceil((HI - LO) / STEP)).astype(int)


def stamp(a, b, rad):
    out = np.zeros((NY, NX), np.uint8)
    if len(a):
        arr = np.ascontiguousarray(np.c_[a - LO, b - LO, rad], dtype=np.float64); lib.cap(arr, len(arr), out, NX, NY, STEP)
    return out.view(bool)


def main():
    p = argparse.ArgumentParser(); p.add_argument("run"); p.add_argument("--plant"); p.add_argument("--out")
    p.add_argument("--cradle", default=str(B / "p1f/a13-cradle"))
    p.add_argument("--baseline", help="unplanted G-CRADLE JSON of the same slice (C-FIN-GAP36 verdict baseline; default slice 1, 2569)")
    x = p.parse_args(); run = Path(x.run).resolve(); t0 = time.time()
    st = json.loads((run / "P1F-stream.json").read_text()); rj = json.loads((run / "run.json").read_text())
    tot = json.loads((Path(rj["kit"]).parent / "kit-n15-totals.json").read_text())["plates"][0]
    assert st["sha"] == tot["gcode_sha256"], "stream is not the packed P1F member"
    with np.load(run / "P1F-roads.npz") as h: r = {k: h[k] for k in h.files}
    C = CC.Cradle(x.cradle)
    roles = np.array(st["roles"], dtype="U32")
    plant = x.plant or "NONE"; note = {}
    if plant in ("C-CRADLE-LAT", "C-CRADLE-TRAP", "C-CRADLE-T1", "C-CRADLE-UNDER"):
        r, note = PL.apply("NONE", r, st, C)
    else:
        r, note = PL.apply(plant, r, st, C)
    flag = r["cradle_flag"].astype(bool)
    z = np.round(r["run_z"], 5); h = r["h"]; w = r["width"]; role = roles[r["role"]]
    # ---- planted sites that need the lateral geometry / tops
    if plant in ("C-CRADLE-LAT", "C-CRADLE-TRAP", "C-CRADLE-T1"):
        isc, top = PL.classify(r, C)
    a = M.to_body(np.c_[r["x0"], r["y0"]]); b = M.to_body(np.c_[r["x1"], r["y1"]])
    perm = ~flag & ~np.isin(role, NONPART) & (r["e"] > 0)
    inb = (np.minimum(a, b) >= LO + 1).all(1) & (np.maximum(a, b) <= HI - 1).all(1) & (z <= ZMAX)
    cr = np.flatnonzero(flag)
    res = dict(plant=plant, note=note)
    if plant == "C-CRADLE-T1":
        i = int(cr[len(cr) // 2]); r["tool"] = r["tool"].copy(); r["tool"][i] = 1; note.update(site_rows=1, row=i, rule="tool of one cradle road set to T1")
    if plant == "C-CRADLE-TRAP":
        tops = np.flatnonzero(flag & top & (z >= .44) & (np.hypot(*(b - a).T) >= 5.0))
        i = int(tops[np.argmax(z[tops])]) if len(tops) else None
        if i is None: res["broken"] = "no cradle top road >= 5 mm"; note.update(site_rows=0)
        else:
            d = (b[i] - a[i]) / np.linalg.norm(b[i] - a[i]); a2 = a[i]; b2 = a[i] + 5.0 * d
            pa, pb = M.to_plate(np.array([a2, b2]))
            new = {k: r[k][[i]].copy() for k in r}
            new["x0"][:], new["y0"][:], new["x1"][:], new["y1"][:] = pa[0], pa[1], pb[0], pb[1]
            new["z"] = new["z"] - .12; new["run_z"] = new["run_z"] - .12; new["cradle_flag"][:] = False
            new["role"][:] = list(st["roles"]).index("Outer wall"); new["e"] = new["e"] * 5.0 / max(1e-9, np.linalg.norm(b[i] - a[i]))
            r = PL.concat(r, new); note.update(site_rows=1, row=i, top=float(z[i]), rule="5 mm permanent-role road planted 0.12 below a cradle top road")
    if plant == "C-CRADLE-LAT":
        pass  # applied after the lateral analysis below
    if plant == "C-CRADLE-UNDER":
        # A14.3: on course 25 (top 3.08) move every cradle road with any point within 3.0 of body (114.6, -11.2) by 0.30
        # towards Y = 0 (the course-27 site, G-code line 336675)
        site = np.array([114.6, -11.2]); top25 = round(0.20 + 0.12 * 24, 5)
        cand = np.flatnonzero(flag & (np.abs(z - top25) < 2e-3))
        d = shapely.distance(shapely.points(site), shapely.linestrings(np.stack([a[cand], b[cand]], 1)))
        sel = cand[d <= 3.0]
        if not len(sel): res["broken"] = "no course-25 cradle road within 3.0 of the site"; note.update(site_rows=0)
        else:
            r = {k: v.copy() for k, v in r.items()}
            for q in sel:
                sgn = -np.sign(0.5 * (a[q, 1] + b[q, 1])) or 1.0
                pa, pb = M.to_plate(np.array([a[q] + [0, .30 * sgn], b[q] + [0, .30 * sgn]]))
                r["x0"][q], r["y0"][q], r["x1"][q], r["y1"][q] = pa[0], pa[1], pb[0], pb[1]
            ln = np.flatnonzero(r["line"] == 336675)
            note.update(site_rows=int(len(sel)), top=top25, moved=0.30, site_line_rows=ln.tolist(),
                        site_line_z=[float(z[i]) for i in ln], site_line_role=[str(role[i]) for i in ln],
                        rule="course-25 cradle roads within 3.0 of body (114.6,-11.2) moved 0.30 towards Y=0")
            a = M.to_body(np.c_[r["x0"], r["y0"]]); b = M.to_body(np.c_[r["x1"], r["y1"]])
    # recompute derived arrays after plants
    flag = r["cradle_flag"].astype(bool); z = np.round(r["run_z"], 5); h = r["h"]; w = r["width"]; role = roles[r["role"]]
    a = M.to_body(np.c_[r["x0"], r["y0"]]); b = M.to_body(np.c_[r["x1"], r["y1"]])
    perm = ~flag & ~np.isin(role, NONPART) & (r["e"] > 0)
    inb = (np.minimum(a, b) >= LO + 1).all(1) & (np.maximum(a, b) <= HI - 1).all(1) & (z <= ZMAX)
    cr = np.flatnonzero(flag)
    zs = sorted(set(np.unique(z[cr]).tolist()))

    def lateral(flag, a, b):
        worst = (np.inf, None); bad = []; partial = []
        for zz in zs:
            kc = np.flatnonzero(flag & (z == zz)); kp = np.flatnonzero(~flag & inb & (z == zz) & ~np.isin(role, ("Brim", "Skirt")) & (r["e"] > 0))
            ka = np.flatnonzero(perm & inb & (z == zz))          # permanent (aircraft) capsules for the air check
            if not len(kc) or not len(kp): continue
            gc = shapely.linestrings(np.stack([a[kc], b[kc]], 1))
            kq = kp; kp = ka
            gp = shapely.linestrings(np.stack([a[kp], b[kp]], 1)) if len(kp) else None
            ii = jj = np.array([], int)
            if gp is not None:
                tree = shapely.STRtree(gp); ii, jj = tree.query(gc, predicate="dwithin", distance=.30 + .5 * (w[kc].max() + w[kp].max()))
            if len(ii):
                d = shapely.distance(gc[ii], gp[jj]) - .5 * (w[kc][ii] + w[kp][jj])
                m = int(np.argmin(d))
                if d[m] < worst[0]: worst = (float(d[m]), dict(z=zz, cradle_row=int(kc[ii[m]]), other_row=int(kp[jj[m]]), other_role=str(role[kp[jj[m]]])))
                for q in np.flatnonzero(d < .30): bad.append((zz, int(kc[ii[q]]), int(kp[jj[q]]), round(float(d[q]), 3), str(role[kp[jj[q]]])))
            # partly inside section (+) 0.25 (non-cradle roads)
            k = C.course_index(zz)
            if k is None or C.buf[k] is None: continue
            kp = kq                                              # every non-cradle road (brim/skirt: A13.3 brim split)
            g = C.bufg[k]; hit = kp[shapely.intersects(g, shapely.linestrings(np.stack([a[kp], b[kp]], 1)))]
            for i in hit:
                L = np.linalg.norm(b[i] - a[i]); n = max(1, int(np.ceil(L / .05))); t = np.linspace(0, 1, n + 1)
                P = a[i] + t[:, None] * (b[i] - a[i]); ins = shapely.contains_xy(g, P[:, 0], P[:, 1])
                if ins.any() and not ins.all(): partial.append((zz, int(i), str(role[i]), int(ins.sum()), int(len(ins))))
        return worst, bad, partial

    if plant == "C-CRADLE-LAT":
        worst, _, _ = lateral(flag, a, b)
        if worst[1] is None: res["broken"] = "no cradle/permanent pair found"; note.update(site_rows=0)
        else:
            i, j = worst[1]["cradle_row"], worst[1]["other_row"]
            gi = shapely.LineString([a[i], b[i]]); gj = shapely.LineString([a[j], b[j]])
            from shapely.ops import nearest_points
            pi_, pj = nearest_points(gi, gj); dvec = np.array(pj.coords[0]) - np.array(pi_.coords[0]); dvec /= np.linalg.norm(dvec)
            L = gi.length; s = gi.project(pi_); s0, s1 = max(0., min(s - 2.5, L - 5.0)), min(L, max(s - 2.5, 0.) + 5.0)
            from shapely.ops import substring
            piece = np.asarray(substring(gi, s0, s1).coords)[[0, -1]] + .40 * dvec
            keep_rest = [(0., s0), (s1, L)]
            new = {k: [] for k in r}
            for (u0, u1), pts in [((s0, s1), piece)] + [((u0, u1), np.asarray(substring(gi, u0, u1).coords)[[0, -1]]) for u0, u1 in keep_rest if u1 - u0 > .01]:
                pp = M.to_plate(pts)
                for k in r: new[k].append(r[k][i])
                new["x0"][-1], new["y0"][-1], new["x1"][-1], new["y1"][-1] = pp[0][0], pp[0][1], pp[1][0], pp[1][1]
                new["e"][-1] = r["e"][i] * (u1 - u0) / max(L, 1e-9)
            mask = np.ones(len(r["x0"]), bool); mask[i] = False
            r = PL.concat(PL.take(r, mask), new)
            note.update(site_rows=1, row=int(i), moved_len=float(s1 - s0), toward=dvec.tolist(), air_before=worst[0], z=worst[1]["z"],
                        rule="one 5 mm cradle road moved 0.40 towards the aircraft on its course")
            flag = r["cradle_flag"].astype(bool); z = np.round(r["run_z"], 5); h = r["h"]; w = r["width"]; role = roles[r["role"]]
            a = M.to_body(np.c_[r["x0"], r["y0"]]); b = M.to_body(np.c_[r["x1"], r["y1"]])
            perm = ~flag & ~np.isin(role, NONPART) & (r["e"] > 0)
            inb = (np.minimum(a, b) >= LO + 1).all(1) & (np.maximum(a, b) <= HI - 1).all(1) & (z <= ZMAX)
            cr = np.flatnonzero(flag)

    # ---------------- (2)
    worst, bad, partial = lateral(flag, a, b)
    res["2"] = dict(min_edge_air=worst[0], at=worst[1], n_bad=len(bad), bad=bad[:20], n_partial=len(partial), partial=partial[:20],
                    ok=bool(worst[0] >= .30 and not partial))
    # ---------------- (1) and (3): ascending courses
    Hc = np.full((NY, NX), -np.inf, np.float32); Hp = np.full((NY, NX), -np.inf, np.float32)
    zl = sorted(set(np.unique(z[(flag | perm) & inb]).tolist()))
    n1 = 0; bad1 = []; dev = []; trap_cells = []; ztopmax = max(zs) + .24 + .12 + 1e-6; n_lit_backed = 0; c2_all = []
    for zz in zl:
        kc = np.flatnonzero(flag & (z == zz)); kp = np.flatnonzero(perm & inb & (z == zz))
        if zz >= .56 - 1e-6 and len(kp):
            L = np.linalg.norm(b[kp] - a[kp], axis=1); ns = np.maximum(1, np.ceil(L / .10).astype(int))
            idx = np.repeat(np.arange(len(kp)), ns + 1); t = np.concatenate([np.arange(n + 1) / n for n in ns])
            P = a[kp][idx] + t[:, None] * (b[kp][idx] - a[kp][idx])
            ij = np.floor((P - LO) / STEP).astype(int); ok = (ij[:, 0] >= 0) & (ij[:, 0] < NX) & (ij[:, 1] >= 0) & (ij[:, 1] < NY)
            hc = np.full(len(P), -np.inf, np.float32); hp = hc.copy()
            hc[ok] = Hc[ij[ok, 1], ij[ok, 0]]; hp[ok] = Hp[ij[ok, 1], ij[ok, 0]]
            over = np.isfinite(hc) & (hc > hp + 1e-6)
            n_lit_backed += int((np.isfinite(hc) & ~(hc > hp + 1e-6)).sum())
            # clause 2, unconditional and exact: sample point inside a cradle capsule whose top lies in (bottom-0.235, bottom]
            botall = zz - h[kp][idx]
            kc2 = np.flatnonzero(flag & (z <= zz - h[kp].min() + 1e-6) & (z > zz - h[kp].max() - .235 + 1e-6))
            if len(kc2):
                tr2 = shapely.STRtree(shapely.linestrings(np.stack([a[kc2], b[kc2]], 1)))
                pts = shapely.points(P)
                ii, jj = tr2.query(pts, predicate="dwithin", distance=.5 * float(w[kc2].max()) + 1e-6)
                if len(ii):
                    dd = shapely.distance(pts[ii], shapely.linestrings(np.stack([a[kc2[jj]], b[kc2[jj]]], 1)))
                    zt = z[kc2[jj]]; bt = botall[ii]
                    m2 = (dd <= .5 * w[kc2[jj]] + 1e-9) & (zt <= bt + 1e-6) & (zt > bt - .235 + 1e-6)
                    for q in np.flatnonzero(m2):
                        c2_all.append((zz, int(kp[idx[ii[q]]]), int(kc2[jj[q]]), round(float(bt[q] - zt[q]), 4),
                                       round(float(.5 * w[kc2[jj[q]]] - dd[q]), 4), str(role[kp[idx[ii[q]]]]), np.round(P[ii[q]], 3).tolist()))
            if over.any():
                bot = zz - h[kp][idx][over]; gap = bot - hc[over]; n1 += int(over.sum())
                badm = (np.abs(gap - .24) > .005 + 1e-6) | (gap < .235 - 1e-6)
                dev.append((float(gap.min()), float(gap.max())))
                for q in np.flatnonzero(badm):
                    bad1.append((zz, int(kp[idx[over][q]]), round(float(gap[q]), 4), str(role[kp[idx[over][q]]]), P[over][q].tolist()))
        # (3) trap screen: cradle capsules at this course over permanent capsules of lower courses
        if len(kc):
            mc = stamp(a[kc], b[kc], w[kc] / 2)
            hitcells = mc & np.isfinite(Hp)
            if hitcells.any(): trap_cells.append((zz, int(hitcells.sum()), kc))
            Hc[mc] = np.maximum(Hc[mc], zz)
        if len(kp):
            mp = stamp(a[kp], b[kp], w[kp] / 2); Hp[mp] = np.maximum(Hp[mp], zz)
        if zz > ZMAX: break
    gmin = min((d[0] for d in dev), default=None); gmax = max((d[1] for d in dev), default=None)
    # exact confirm of the raster-off samples (the raster decides "over cradle, no permanent bead between" at 0.02 cell
    # centres): exact capsule containment of the sample point in lower permanent capsules and in cradle capsules.
    raster_bad = len(bad1); backed = 0; conf = []
    if bad1:
        Pb = np.array([t[4] for t in bad1]); Zb = np.array([t[0] for t in bad1]); Hb = np.array([h[t[1]] for t in bad1])
        pts = shapely.points(Pb)
        for lab, sel in (("perm", perm & inb), ("cradle", flag)):
            ids = np.flatnonzero(sel)
            tree = shapely.STRtree(shapely.linestrings(np.stack([a[ids], b[ids]], 1)))
            ii, jj = tree.query(pts, predicate="dwithin", distance=.5 * float(w[ids].max()) + 1e-6)
            L = shapely.linestrings(np.stack([a[ids[jj]], b[ids[jj]]], 1))
            inside = shapely.distance(pts[ii], L) <= .5 * w[ids[jj]] + 1e-9
            ztop = np.full(len(Pb), -np.inf)
            zj = z[ids[jj]]; below = zj < Zb[ii] - 1e-6
            m = inside & below
            np.maximum.at(ztop, ii[m], zj[m])
            if lab == "perm": Hp_x = ztop
            else: Hc_x = ztop
        for q, t in enumerate(bad1):
            if not np.isfinite(Hc_x[q]) or Hp_x[q] >= Hc_x[q] - 1e-6: backed += 1; continue
            g = (Zb[q] - Hb[q]) - Hc_x[q]
            if abs(g - .24) > .005 + 1e-6 or g < .235 - 1e-6:
                conf.append((t[0], t[1], round(float(g), 4), t[3], np.round(Pb[q], 2).tolist(), float(Hp_x[q]) if np.isfinite(Hp_x[q]) else None))
    bad1 = conf
    c1 = [t for t in bad1 if abs(t[2] - .24) > .005 + 1e-6]
    import collections as _co
    res["1"] = dict(samples=n1, gap_min=gmin, gap_max=gmax, raster_off=raster_bad, exact_model_backed=backed, n_bad=len(bad1),
                    clause1_off=len(c1), clause1_gaps=sorted(_co.Counter(t[2] for t in c1).items()),
                    clause2_unconditional=len(c2_all), clause2_sites=c2_all[:40],
                    info_literal_population_model_backed=n_lit_backed,
                    bad=bad1[:40], bad_all=bad1, ok=bool(n1 > 0 and not bad1 and not c2_all))
    # ---------------- A14.3 INFO: abutment statistics (lead intrude_a14 method, per permanent road and j-1 / j-2)
    if plant == "NONE":
        omb = C.omega.buffer(.6); shapely.prepare(omb)
        ctop = {round(float(t), 3): np.flatnonzero(flag & (np.abs(z - t) < 2e-3)) for t in np.unique(z[flag])}
        ALL = []; aworst = (-1.0, None); cin = 0
        for zz in sorted(set(np.unique(z[perm & (z >= .55)]).tolist())):
            kp = np.flatnonzero(perm & (z == zz))
            L = shapely.linestrings(np.stack([a[kp], b[kp]], 1)); kp = kp[shapely.intersects(omb, L)]
            if not len(kp): continue
            L = shapely.linestrings(np.stack([a[kp], b[kp]], 1)); bot = round(zz - float(np.median(h[kp])), 3)
            for dk, tt in ((1, bot), (2, round(bot - .12, 3))):
                ids = ctop.get(tt)
                if ids is None or not len(ids): continue
                U = shapely.union_all(shapely.buffer(shapely.linestrings(np.stack([a[ids], b[ids]], 1)), w[ids] / 2))
                d = shapely.distance(L, U); intr = w[kp] / 2 - d
                for q in np.flatnonzero(intr > 0):
                    ALL.append(float(intr[q])); cin += int(d[q] <= 0)
                    if intr[q] > aworst[0]: aworst = (float(intr[q]), dict(z=zz, dk=dk, line=int(r["line"][kp[q]]), role=str(role[kp[q]]),
                                                                          at=np.round(0.5 * (a[kp[q]] + b[kp[q]]), 2).tolist()))
        A = np.array(ALL) if ALL else np.zeros(1)
        res["abut_info"] = dict(n=len(ALL), p50=float(np.percentile(A, 50)), p95=float(np.percentile(A, 95)), p99=float(np.percentile(A, 99)),
                                max=float(A.max()), worst=aworst[1], gt005=int((A > .05).sum()), gt010=int((A > .10).sum()),
                                ge_half_w=int((A >= .209).sum()), centreline_over=cin)
    # exact confirm of trap cells
    traps = []
    if trap_cells:
        pl = np.flatnonzero(perm & inb)
        gp = shapely.buffer(shapely.linestrings(np.stack([a[pl], b[pl]], 1)), w[pl] / 2, quad_segs=8); tree = shapely.STRtree(gp)
        for zz, ncell, kc in trap_cells:
            gc = shapely.buffer(shapely.linestrings(np.stack([a[kc], b[kc]], 1)), w[kc] / 2, quad_segs=8)
            ii, jj = tree.query(gc, predicate="intersects")
            sel = z[pl[jj]] < zz - 1e-6
            if sel.any():
                ar = shapely.area(shapely.intersection(gc[ii[sel]], gp[jj[sel]]))
                for q in np.flatnonzero(ar > 1e-4)[:20]:
                    traps.append((zz, int(kc[ii[sel][q]]), int(pl[jj[sel][q]]), float(z[pl[jj[sel][q]]]), round(float(ar[q]), 4)))
    res["3"] = dict(screen_courses=len(trap_cells), screen_cells=sum(t[1] for t in trap_cells), n_traps=len(traps), traps=traps[:20], ok=not traps)
    tools = np.unique(r["tool"][flag]).tolist()
    res["4"] = dict(cradle_tools=tools, changes=st["ledger"]["f13_changes"], ok=bool(tools == [0] and st["ledger"]["f13_changes"] == 191))
    res["cradle_rows"] = int(flag.sum()); res["seconds"] = round(time.time() - t0, 1)
    ok = all(res[k]["ok"] for k in "1234")
    lines = [f"G-CRADLE (1) gap [{plant}]: {n1} centreline samples over cradle, first deposition (raster); gap {gmin if gmin is None else round(gmin, 4)}..{gmax if gmax is None else round(gmax, 4)}; "
             f"{raster_bad} raster-off, {backed} exact model-backed; clause 1 (top = bottom - 0.24 +- 0.005): {len(c1)} off {res['1']['clause1_gaps'][:4]}; "
             f"clause 2 (no cradle top in (bottom-0.235, bottom], every sample): {len(c2_all)} -> {'PASS' if res['1']['ok'] else 'FAIL'}",
             f"G-CRADLE (2) lateral [{plant}]: min edge air {worst[0]:.3f} (>= 0.30) at {worst[1]}; {len(bad)} pairs < 0.30; {len(partial)} roads partly inside section(+)0.25 -> {'PASS' if res['2']['ok'] else 'FAIL'}",
             f"G-CRADLE (3) trap [{plant}]: {len(traps)} permanent roads below an overlapping cradle road (screen {res['3']['screen_cells']} cells) -> {'PASS' if res['3']['ok'] else 'FAIL'}",
             f"G-CRADLE (4) colour [{plant}]: cradle tools {tools}, P1F changes {st['ledger']['f13_changes']} (191) -> {'PASS' if res['4']['ok'] else 'FAIL'}"]
    if "abut_info" in res:
        ab = res["abut_info"]
        lines.append(f"G-CRADLE (1) INFO abutment (A14.3, per road vs cradle j-1/j-2): n {ab['n']}, p50 {ab['p50']:.4f}, p95 {ab['p95']:.4f}, p99 {ab['p99']:.4f}, "
                     f"max {ab['max']:.4f} at {ab['worst']}; >0.05 {ab['gt005']}, >0.10 {ab['gt010']}, >=w/2 {ab['ge_half_w']}, centreline over {ab['centreline_over']}")
    if res.get("broken"): lines.append(f"CONTROL {plant} BROKEN: {res['broken']}")
    # A14 control verdicts. The unplanted slice already fails (1) clause 1 with 2588 samples at gaps 0.36/0.48/0.60/0.72
    # (s1.json), so a (1) control counts only if it fails at its own planted signature:
    #   C-CRADLE-UNDER: clause 2 sites > 0 (baseline 0); C-FIN-GAP12: clause-1 offs at gap 0.12 (baseline 0);
    #   C-FIN-GAP36: clause-1 offs at gap 0.36 above the baseline 2569 by >= 10x.
    g1 = dict(res["1"]["clause1_gaps"])
    b36 = dict(json.loads(Path(x.baseline).read_text())["1"]["clause1_gaps"]).get(0.36, 0) if x.baseline else 2569
    need = {"C-CRADLE-UNDER": ("(1) clause 2", len(c2_all) > 0 and not res["1"]["ok"]),
            "C-FIN-GAP12": ("(1) clause 1 at gap 0.12", g1.get(0.12, 0) > 0 and not res["1"]["ok"]),
            "C-FIN-GAP36": (f"(1) clause 1 at gap 0.36 >= 10x baseline {b36}", g1.get(0.36, 0) >= 10 * b36 and not res["1"]["ok"]),
            "C-CRADLE-LAT": ("(2)", not res["2"]["ok"]), "C-CRADLE-TRAP": ("(3)", not res["3"]["ok"]),
            "C-CRADLE-T1": ("(4)", not res["4"]["ok"])}
    if plant in need:
        what, failed = need[plant]
        res["control"] = dict(must_fail=what, failed=bool(failed and not res.get("broken")))
        lines.append(f"{'NEGATIVE CONTROL OK' if res['control']['failed'] else 'NEGATIVE CONTROL BROKEN'} {plant}: must fail {what}")
    res["lines"] = lines; res["ok"] = ok
    print("\n".join(lines)); print("PLANT", json.dumps(note, default=float)[:400])
    out = Path(x.out) if x.out else run / f"g-cradle-{plant}.json"
    out.write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
