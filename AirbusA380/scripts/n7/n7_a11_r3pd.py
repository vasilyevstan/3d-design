"""A11 s1 R3-P-D v2 (binding, replaces the A10 s4.2 coverage clause). Re-gate of existing bytes only (no re-slice).

Column set C = the v1 CAD-valid rays (n7_u10_insert.r3pd_unit construction, unchanged) + every 0.02 column in the band
0.30 wide outside the CAD seat footprint (u9members/<unit>-seat.npz), minus band columns within 0.10 of the CAD XY
footprint of any other member (u9members links/brace/bta/stay + leg/tenon/key = full-unit mesh present below the flange
underside or above the seat face in that column); v1 ins/above/bore exclusions kept.
Window per column: white (T0) from zu - 1.00 to skin + 0.10 (zu = CAD flange underside as seated, hinge-tilted).
Classes: paired (white in window, P1 within skin + 0.50 above it; R3 = first P1 above - bottom of the lowest white
interval; white touching the window bottom reads >= 1.00), empty (no white in window, R3 = 0), host-missing (white, no P1).
Pass per hand: paired max <= 0.60, host-missing = 0, presence (paired / CAD-valid rays) >= 50 %, core guard (CAD-valid
rays >= 0.25 inside the CAD outline with CAD thickness >= 0.32: >= 98 % paired; 0/0 is not >= 98 % -> fail-closed) with
the A11 one-time fallback (every failing core column empty, CAD thickness < 0.36, <= 0.25 from a paired column).
Controls (stock mutants on the given bytes): L1 lower<dz>, L2 lower0.40, L3 ring, L4 nolip; L5 = run on u9 bytes."""
import sys, json, os, math, argparse
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
import n7_u10_insert as I

GT, UA9, C = I.GT, I.UA9, I.C
FG = I.FG
BAND, WDEEP, MEMCLR, CAP, PRES, CORE, CORE_IN, CORE_T, FB_T, FB_D = .30, 1.00, .10, .60, .50, .98, .25, .32, .36, .25
LOG = None


def pr(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if LOG:
        LOG.write(s+"\n"); LOG.flush()


def fp_all(T):
    t2 = T[:, :, :2]; a = 0.5*np.abs((t2[:, 1, 0]-t2[:, 0, 0])*(t2[:, 2, 1]-t2[:, 0, 1])-(t2[:, 2, 0]-t2[:, 0, 0])*(t2[:, 1, 1]-t2[:, 0, 1]))
    t2 = t2[a > 1e-10]
    return sh.union_all(sh.buffer(sh.polygons(np.concatenate([t2, t2[:, :1]], 1)), 1e-5)).buffer(-1e-5)


def lowest(F, X, Y, lo, hi, step=.04, refine=4):
    """lowest occupied z of F in [lo, hi] per column (samples above hi masked); (z, saturated at lo)"""
    if len(X) == 0:
        return np.zeros(0), np.zeros(0, bool)
    n = int(np.ceil(np.max(hi-lo)/step))+1
    occ = I.evalcols(F, X, Y, lo, n, step)
    occ &= (lo[:, None]+step*np.arange(n)[None, :]) <= hi[:, None]+1e-9
    has = occ.any(1); k = np.argmax(occ, 1); sat = has & (k == 0)
    b = lo+k*step; a = np.where(k == 0, b, b-step)
    for _ in range(refine):
        mid = (a+b)/2; v = F(np.stack([X, Y, mid], -1)); a, b = np.where(v, a, mid), np.where(v, mid, b)
    return np.where(has, np.where(k == 0, b, (a+b)/2), np.inf), sat


def r3pd2_unit(un, units, p4, gjlog, seats, HS, airT, mut=""):
    inf = json.loads((units/"units.json").read_text())[un]
    lay = json.loads((p4/"layout.json").read_text())
    UL = C.layers(p4/"sliced.3mf")
    absoff = float(seats["absolute_offset"][un])
    g = I.gj_sides(gjlog, un)
    sx, sy = round((g["xp"]-g["xm"])/2/FG)*FG, round((g["yp"]-g["ym"])/2/FG)*FG
    h = un.split("-")[0]; land = C.HOSTS[h][2]
    hg = inf.get("u9_hinge", {"flange_dz": 0., "beta": 0., "hinge": 99.})
    fdz = hg["flange_dz"]; t = math.tan(math.radians(hg["beta"])); hy = hg["hinge"]
    zf = inf["seat_face_body_z"]+absoff+fdz; zu = inf["flange_under_body_z"]+absoff+fdz
    WT = GT.tris(GT.mload(units/"parts"/("%s-white.npz" % un), absoff))
    FT = GT.tris(GT.mload(units/"parts"/("%s.npz" % un), absoff))
    poly = GT.footprint(GT.tris(GT.mload(units/"u9members"/("%s-seat.npz" % un), absoff)))
    inner = poly.buffer(-.005); ring = inner.exterior
    so = sh.line_interpolate_point(ring, np.arange(0, ring.length, .02))
    P_out = np.c_[sh.get_x(so), sh.get_y(so)]
    x0, y0, x1, y1 = inner.bounds
    xs = np.arange(math.floor(x0/.02)*.02+.01, x1, .02); ys = np.arange(math.floor(y0/.02)*.02+.01, y1, .02)
    Xg, Yg = np.meshgrid(xs, ys); pg = np.c_[Xg.ravel(), Yg.ravel()]; pg = pg[sh.contains_xy(inner, pg[:, 0], pg[:, 1])]
    pts1 = np.vstack([P_out, pg]); per1 = np.r_[np.ones(len(P_out), bool), np.zeros(len(pg), bool)]
    # outer band columns (0.02 grid, same alignment), outside the CAD seat footprint, within BAND of it
    bp = poly.buffer(BAND, quad_segs=16); bx0, by0, bx1, by1 = bp.bounds
    xs = np.arange(math.floor(bx0/.02)*.02+.01, bx1, .02); ys = np.arange(math.floor(by0/.02)*.02+.01, by1, .02)
    Xg, Yg = np.meshgrid(xs, ys); pb = np.c_[Xg.ravel(), Yg.ravel()]
    pb = pb[sh.contains_xy(bp, pb[:, 0], pb[:, 1]) & ~sh.contains_xy(poly, pb[:, 0], pb[:, 1])]
    pts = np.vstack([pts1, pb]); isb = np.r_[np.zeros(len(pts1), bool), np.ones(len(pb), bool)]
    per = np.r_[per1, np.zeros(len(pb), bool)]
    lo, hi = np.r_[np.asarray(bp.bounds[:2])-1, zu-4], np.r_[np.asarray(bp.bounds[2:])+1, zf+6]
    A = UA9.crop(airT-np.array([sx, sy, 0.]), lo, hi)
    UT = UA9.crop(WT, lo, hi); UF = UA9.crop(FT, lo, hi)
    sh_ = t*np.maximum(np.abs(pts[:, 1])-hy, 0.)
    zul, ztl = zu+sh_, zf+sh_
    skin = np.full(len(pts), np.inf)
    for q, hq in enumerate(UA9.hits(A, pts)):
        zz = [z for z, s_ in hq if z >= zul[q]-.3]
        if zz:
            skin[q] = zz[0]

    def scan(T):
        und = np.full(len(pts), np.inf); ins = np.zeros(len(pts), bool); above = np.zeros(len(pts), bool); thk = np.full(len(pts), np.nan)
        memw = np.zeros(len(pts), bool)
        for q, hq in enumerate(UA9.hits(T, pts)):
            e_ = None
            for z, s_ in hq:
                if s_ < 0 and e_ is None:
                    e_ = z
                elif s_ > 0 and e_ is not None:
                    memw[q] |= (e_ < zul[q]-.02) and (z > zul[q]-WDEEP); e_ = None
            depth = 0; ent = None
            for z, s_ in hq:
                if z < zul[q]-.02:
                    depth += (1 if s_ < 0 else -1); continue
                if depth > 0 and ent is None:
                    ins[q] = True; break
                if ent is None and s_ < 0:
                    ent = z
            und[q] = ent if ent is not None else np.inf
            above[q] = any(z > ztl[q]+.05 for z, s_ in hq)
            zz_ = [z for z, s_ in hq if z >= zul[q]-.02]
            if len(zz_) >= 2:
                thk[q] = zz_[1]-zz_[0]
        return und, ins, above, thk, memw
    und, ins, above, thk, memw = scan(UT)
    _, insF, aboveF, _, _ = scan(UF)
    CLIT = bool(os.environ.get("A11_CLIT"))   # INFO variant: literal C (member exclusion also on v1 rays; white members inside the deep window)
    bore = (skin-ztl) > 1.0
    keep1 = ~isb & np.isfinite(und) & ~ins & ~above & ~bore & np.isfinite(skin)
    # other members: u9members other than the seat (links, brace, bta, stay) + leg/tenon/key columns (full-unit mesh
    # continuous through the flange underside, or present above the seat face)
    mem = []
    for f in sorted((units/"u9members").glob("%s-*.npz" % un)):
        if f.stem.endswith("-seat"):
            continue
        mem.append(fp_all(GT.tris(GT.mload(f, absoff))))
    flag = insF | aboveF | (memw if CLIT else False)
    if flag.any():
        mem.append(sh.union_all(sh.box(pts[flag, 0]-.01, pts[flag, 1]-.01, pts[flag, 0]+.01, pts[flag, 1]+.01)))
    MZ = sh.union_all(mem).buffer(MEMCLR, quad_segs=16) if mem else sh.Polygon()
    sh.prepare(MZ)
    nearm = sh.contains_xy(MZ, pts[:, 0], pts[:, 1])
    keepB = isb & ~ins & ~above & ~bore & np.isfinite(skin) & ~nearm
    if os.environ.get("A11_PROBE"):   # INFO: why a column is (not) in the member zone
        for pq in os.environ["A11_PROBE"].split(";"):
            xy = np.array([float(v) for v in pq.split(",")]); sg = np.sign(pts[0, 1]) if len(pts) else 1.
            if np.sign(xy[1]) != np.sign(np.median(pts[:, 1])):
                continue
            i = int(np.argmin(np.linalg.norm(pts[:, :2]-xy, axis=1))); P0 = sh.Point(pts[i, 0], pts[i, 1])
            nm = len(mem) - (1 if flag.any() else 0)
            dm = min((g.distance(P0) for g in mem[:nm]), default=np.inf)
            def dset(m):
                return float(np.min(np.linalg.norm(pts[m, :2]-pts[i, :2], axis=1))) if m.any() else np.inf
            pr("INFO PROBE %s col %s keep1 %s nearm %s | dist: member footprints %.3f, insF col %.3f, aboveF col %.3f, memw col %.3f (zone = within %.2f of these, flagged cols as 0.02 boxes)"
               % (un, np.round(pts[i, :2], 3).tolist(), bool(keep1[i]), bool(nearm[i]), dm, dset(insF), dset(aboveF), dset(memw), MEMCLR))
    if CLIT:
        ex_v1 = int((keep1 & nearm).sum()); keep1 = keep1 & ~nearm
    keep = keep1 | keepB
    ex = dict(band_total=int(isb.sum()), band_near_member=int((isb & nearm).sum()), band_ins=int((isb & ins).sum()), band_above=int((isb & above).sum()),
              band_bore=int((isb & bore).sum()), band_noskin=int((isb & ~np.isfinite(skin)).sum()), v1_near_member_info=int((keep1 & nearm).sum()) if not CLIT else ex_v1, clit=CLIT, memw_cols=int(memw.sum()))
    P = pts[keep]; bk = isb[keep]; k1 = keep1[keep]; perk = per[keep]; thkk = thk[keep]
    zlo = zul[keep]-WDEEP; zhi = skin[keep]+.1
    PM = np.array(inf["print_M"], float); off = np.array(lay[un]["offset"], float)
    v = np.load(units/f"parts/{un}.npz")["v"].astype(float)
    Uw = I.StockT(UL, PM[:3, :3], PM[:3, 3]+off, v.min(0)-.3, v.max(0)+.3, tools=(0,))
    dzs = np.array([0., 0., absoff])
    sh.prepare(poly)
    if mut.startswith("lower"):       # L1/L2: all white stock lowered by dz (only C columns are measured)
        dz = float(mut[5:])
        Wf = lambda Q: Uw(Q-dzs+np.array([0., 0., dz]))
        mdesc = "all white (T0) stock lowered %.3f (no re-slice)" % dz
    elif mut == "ring":               # L3: white ring 0.42 wide over the 0.30 outer band, bottom at zu - 0.25
        rg = poly.buffer(BAND, quad_segs=16).difference(poly.buffer(BAND-.42, quad_segs=16)); sh.prepare(rg)
        def Wf(Q, rg=rg):
            Q = np.asarray(Q, float); zq = zu+t*np.maximum(np.abs(Q[..., 1])-hy, 0.)
            return Uw(Q-dzs) | (sh.contains_xy(rg, Q[..., 0], Q[..., 1]) & (Q[..., 2] >= zq-.25) & (Q[..., 2] <= zq+(zf-zu)))
        mdesc = "white ring 0.42 wide (outline -0.12..+0.30), z from zu-0.25 to the seat face, added to the deposited stock"
    elif mut == "nolip":              # L4: all white inside the CAD seat footprint deleted
        def Wf(Q):
            Q = np.asarray(Q, float); return Uw(Q-dzs) & ~sh.contains_xy(poly, Q[..., 0], Q[..., 1])
        mdesc = "all white (T0) stock inside the CAD seat footprint deleted"
    else:
        Wf = lambda Q: Uw(Q-dzs); mdesc = "none"
    H = I.host_stock(h, (P[:, 0].min()+sx-1, P[:, 1].min()+sy-1, zlo.min()-1), (P[:, 0].max()+sx+1, P[:, 1].max()+sy+1, zf+2), HS)
    wb, sat = lowest(Wf, P[:, 0], P[:, 1], zlo, zhi)
    pw = np.isfinite(wb)
    hb = np.full(len(P), np.inf)
    if pw.any():
        hb[pw], _ = lowest(H, P[pw, 0]+sx, P[pw, 1]+sy, wb[pw], skin[keep][pw]+.5)
    paired = pw & np.isfinite(hb); empty = ~pw; hmiss = pw & ~np.isfinite(hb)
    r3 = np.where(paired, np.maximum(hb-wb, 0.), np.nan)
    r3 = np.where(paired & sat, np.maximum(r3, WDEEP), r3)
    edge = np.array([poly.exterior.distance(sh.Point(*q)) for q in P])
    pm = float(np.nanmax(r3)) if paired.any() else float("nan")
    kmax = int(np.nanargmax(np.where(paired, r3, -9))) if paired.any() else None
    pbm = float(np.nanmax(np.where(paired & bk, r3, np.nan))) if (paired & bk).any() else float("nan")
    pvm = float(np.nanmax(np.where(paired & k1, r3, np.nan))) if (paired & k1).any() else float("nan")
    pres = float(paired[k1].mean()) if k1.any() else float("nan")
    core = k1 & (edge >= CORE_IN) & (thkk >= CORE_T)
    corefr = float(paired[core].mean()) if core.any() else float("nan")
    corefail = core & ~paired
    fb = None
    if core.any() and not corefr >= CORE and corefail.any():
        pp = P[paired]
        dpp = np.sqrt(((P[corefail][:, None, :]-pp[None, :, :])**2).sum(-1)).min(1) if len(pp) else np.full(int(corefail.sum()), np.inf)
        okc = empty[corefail] & (thkk[corefail] < FB_T) & (dpp <= FB_D)
        fb = dict(n=int(corefail.sum()), ok=bool(okc.all()), cols=[dict(at=P[i].round(3).tolist(), cls="empty" if empty[i] else ("host-missing" if hmiss[i] else "paired"),
                  thk=round(float(thkk[i]), 3), d_paired=round(float(d_), 3)) for i, d_ in zip(np.where(corefail)[0], dpp)])
    coreok = (core.any() and corefr >= CORE) or (fb is not None and fb["ok"])
    pct = lambda m: np.nanpercentile(thkk[m], [10, 50, 90]).round(3).tolist() if np.isfinite(thkk[m]).any() else None
    r = dict(unit=un, mutant=mut, mutant_desc=mdesc, shift=[sx, sy], absolute_offset=absoff, zu=zu, zf=zf, n_v1_rays=int(len(pts1)), n_v1_valid=int(keep1.sum()),
             n_band_valid=int(keepB.sum()), C=int(keep.sum()), excl=ex, paired=int(paired.sum()), paired_v1=int((paired & k1).sum()), paired_band=int((paired & bk).sum()),
             empty=int(empty.sum()), empty_v1=int((empty & k1).sum()), empty_band=int((empty & bk).sum()), empty_thk_p10_50_90=pct(empty & k1),
             host_missing=int(hmiss.sum()), host_missing_at=P[hmiss][:5].round(3).tolist(), saturated=int((paired & sat).sum()),
             paired_max=pm, paired_max_at=P[kmax].round(3).tolist() if kmax is not None else None, paired_max_band=bool(bk[kmax]) if kmax is not None else None,
             paired_max_in_band=pbm, paired_max_v1=pvm, presence=pres, core_n=int(core.sum()), core_paired_frac=corefr, core_fallback=fb,
             core_edge_max=float(edge[k1].max()) if k1.any() else float("nan"), core_thk_max=float(np.nanmax(thkk[k1])) if np.isfinite(thkk[k1]).any() else float("nan"),
             n_edge_ge=int((k1 & (edge >= CORE_IN)).sum()), n_thk_ge=int((k1 & (thkk >= CORE_T)).sum()))
    r["pred"] = dict(max=bool(paired.any() and pm <= CAP), host_missing=r["host_missing"] == 0, presence=bool(pres >= PRES), core=bool(coreok))
    r["pass"] = all(r["pred"].values())
    return r


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("--units"); ap.add_argument("--p4"); ap.add_argument("--gjlog"); ap.add_argument("--seats")
    ap.add_argument("--only", default="BR-stand,BL-stand"); ap.add_argument("--out"); ap.add_argument("--tag", default="GATE")
    ap.add_argument("--log"); ap.add_argument("--mutant", default=""); ap.add_argument("--label", default="")
    ap.add_argument("--expect", default="pass", help="pass | fail:<predicate> (control: must fail on that predicate)")
    a = ap.parse_args()
    LOG = open(a.log, "a") if a.log else None
    HS = I.p1_setup(); airT = UA9.air_tris()
    seats = json.loads(Path(a.seats).read_text())
    out = {}; gok = True; cok = True
    for un in a.only.split(","):
        r = r3pd2_unit(un, Path(a.units), Path(a.p4), Path(a.gjlog), seats, HS, airT, a.mutant); out[un] = r
        fails = [k for k, v in r["pred"].items() if not v]
        fb = r["core_fallback"]
        pr("%s R3-P-D v2 %s %s %s: paired max %.3f at %s (%s; <= 0.60) [v1-ray max %.3f, band max %.3f]; |C| %d (v1 CAD-valid %d of %d + band %d of %d; band excluded: near member %d, ins %d, above %d, bore %d, no skin %d); "
           "paired %d (v1 %d, band %d), empty %d (v1 %d, band %d; v1 CAD thickness p10/p50/p90 %s), host-missing %d %s, saturated %d; presence %d/%d = %.1f %% (>= 50 %%); "
           "core guard %d rays (>= 0.25 inside, CAD thk >= 0.32; v1 rays >= 0.25 inside %d, thk >= 0.32 %d; max edge dist %.3f, max thk %.3f) paired %s (>= 98 %%)%s -> %s%s"
           % (a.tag, a.label, un, "PASS" if r["pass"] else "FAIL", r["paired_max"], r["paired_max_at"], "band" if r["paired_max_band"] else "v1 ray", r["paired_max_v1"], r["paired_max_in_band"],
              r["C"], r["n_v1_valid"], r["n_v1_rays"], r["n_band_valid"], r["excl"]["band_total"], r["excl"]["band_near_member"], r["excl"]["band_ins"], r["excl"]["band_above"],
              r["excl"]["band_bore"], r["excl"]["band_noskin"], r["paired"], r["paired_v1"], r["paired_band"], r["empty"], r["empty_v1"], r["empty_band"], r["empty_thk_p10_50_90"],
              r["host_missing"], r["host_missing_at"] if r["host_missing"] else "", r["saturated"], r["paired_v1"], r["n_v1_valid"], 100*r["presence"],
              r["core_n"], r["n_edge_ge"], r["n_thk_ge"], r["core_edge_max"], r["core_thk_max"],
              "nan (0/0: not >= 98 %, fail-closed)" if r["core_n"] == 0 else "%.1f %%" % (100*r["core_paired_frac"]),
              "" if fb is None else "; fallback (one time): %d failing cols, %s" % (fb["n"], "all empty/thk<0.36/<=0.25 from paired -> PASS" if fb["ok"] else "-> FAIL " + json.dumps(fb["cols"][:8])),
              "PASS" if r["pass"] else "FAIL on " + ",".join(fails), "" if a.mutant == "" else " | mutant: " + r["mutant_desc"]))
        if a.expect.startswith("fail"):
            want = a.expect.split(":")[1]
            good = (not r["pass"]) and (want in fails)
            if want == "maxband":
                good = (not r["pass"]) and r["paired_max_in_band"] > CAP
            pr("NEGATIVE CONTROL R3-P-D v2 %s %s (%s): must FAIL on %s; fails on %s%s -> %s"
               % (a.label, un, r["mutant_desc"] if a.mutant else "bytes", "max > 0.60 in band columns" if want == "maxband" else want, fails or "nothing",
                  " (band max %.3f)" % r["paired_max_in_band"] if want == "maxband" else "", "NEGATIVE CONTROL OK (fails as required)" if good else "NEGATIVE CONTROL BAD (PASSED or wrong predicate)"))
            cok &= good
        gok &= r["pass"]
    Path(a.out).write_text(json.dumps(out, indent=1, default=float))
    pr("%s R3-P-D v2 %s overall %s (exit %d)%s" % (a.tag, a.label, "PASS" if gok else "FAIL", 0 if gok else 1,
       ("; NEGATIVE CONTROL %s" % ("OK (gate fails on the named predicate)" if cok else "BAD")) if a.expect.startswith("fail") else ""))
    sys.exit(0 if gok else 1)


if __name__ == "__main__":
    main()
