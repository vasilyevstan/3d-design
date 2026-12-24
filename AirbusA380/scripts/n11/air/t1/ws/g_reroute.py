"""G-REROUTE (S3/N11-lead-fixes.md, Amendment C05-WSKIN-9, binding): the outside-P decider, every v7 event.
Event = failing v7 windows linked within 3.0 mm (as evvis/pmask3); box = extent +- 3.2 mm (body frame), layers = the fail layers +- 1;
samples outside P (INSIDE-P v3 mask, both slices).  Candidate deposit vs N10 deposit, both as signed d to the N10 skin (N10 CAD, + out).
  R1 outward: cand max <= N10 box max + 0.02 AND every cand sample <= 0.08.
  R2 inward:  cand min >= N10 box min - 0.02.
  R3 path:    per layer, no cand sample > 0.21 in-plane from the N10 path (N10 samples of that layer, box + 0.5, any class);
              no contiguous N10 run (path order, steps <= 0.15) > 0.30 long without a cand sample (any class) within 0.21.
  R4: G-WALL PASS (read separately).
Controls (must FAIL): K-BUMP2 (+0.20, r 1.2, cap profile as K-OUT2', at --bump x,y[,z] [--upper]), K-DENT3 (-0.12, r 0.75, --dent),
K-MISS (0.40 mm of outer-wall samples deleted on one layer, --miss x,y,z: layer nearest z among box samples near x,y),
K-SHIFT (one layer's outer wall moved 0.25 in-plane outward over 1.0 mm, --shift x,y,z).  --n10-as-cand: must PASS.
usage: g_reroute.py DUMP.npz CAD.npz PM3.npz V7.json LABEL [--ctl NAME --at x,y,z] [--upper] [--n10-as-cand]"""
import os, sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
A = sys.argv; DUMP, CADF, PMF, V7, LAB = A[1:6]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
AT = np.array([float(x) for x in A[A.index("--at") + 1].split(",")]) if "--at" in A else None
D = np.load(DUMP); CAD = np.load(CADF); PM = np.load(PMF)
BC, NC, EC, DC0 = D["BC"].copy(), D["NCb"].copy(), D["ECbed"].copy(), D["DC"].copy(); BR, NR, ER, DR = D["BR"], D["NRb"], D["ERbed"], D["DR"]
PC, PR = PM["PC"].copy(), PM["PR"]
if "--n10-as-cand" in A: BC, NC, EC, DC0, PC = BR.copy(), NR.copy(), ER.copy(), DR.copy(), PR.copy()
TR = CAD["TR"].astype(np.float64); cR = TR.mean(1); TCa = (CAD["TR"] if "--n10-as-cand" in A else CAD["TC"]).astype(np.float64); cC = TCa.mean(1)
zs = np.unique(np.r_[EC[:, 2], ER[:, 2]])
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]
V = json.load(open(V7)); F = np.array([f["body"] for f in V["fails"]]); FZ = np.array([f["bed"][2] for f in V["fails"]])
lab = -np.ones(len(F), int); n = 0
for i in range(len(F)):
    if lab[i] >= 0: continue
    st = [i]; lab[i] = n
    while st:
        j = st.pop(); nb = np.nonzero((lab < 0) & (np.linalg.norm(F - F[j], axis=1) <= 3.0))[0]; lab[nb] = n; st += nb.tolist()
    n += 1
EV = []
for e in range(n):
    P_ = F[lab == e]; kz = np.searchsorted(zs, FZ[lab == e] - 1e-6)
    EV.append(dict(id=e, lo=P_.min(0) - 3.2, hi=P_.max(0) + 3.2, z0=zs[max(kz.min() - 1, 0)] - 1e-6, z1=zs[min(kz.max() + 1, len(zs) - 1)] + 1e-6))

# WSKIN-11 (a) R3 final scope: item CAD faces = candidate CAD triangles absent from N10 CAD; items = face clusters linked <= 1.0 mm;
# D_item = largest dN10 (unsigned distance of the item's face vertices to the N10 CAD surface).  Skip a removed-volume N10 sample only if it lies
# <= D_item + 0.10 (3D) from that item's CAD faces; every other removed-volume sample FAILs R3.
ITEMS = []
if "--n10-as-cand" not in A:
    ch = cKDTree(cR).query(cC)[0] > 1e-4; IF = TCa[ch]
    if len(IF):
        cI = IF.mean(1); il = -np.ones(len(IF), int); tI = cKDTree(cI); ni = 0
        for i0 in range(len(IF)):
            if il[i0] >= 0: continue
            st = [i0]; il[i0] = ni
            while st:
                j = st.pop(); nb = [k for k in tI.query_ball_point(cI[j], 1.0) if il[k] < 0]
                for k in nb: il[k] = ni
                st += nb
            ni += 1
        for it in range(ni):
            Fi = IF[il == it]; vv = Fi.reshape(-1, 3); kk = np.all((cR >= vv.min(0) - 3) & (cR <= vv.max(0) + 3), axis=1)
            mR = trimesh.Trimesh(TR[kk].reshape(-1, 3), np.arange(kk.sum() * 3).reshape(-1, 3), process=False)
            Dm = float(trimesh.proximity.closest_point(mR, vv)[1].max())
            mI = trimesh.Trimesh(vv, np.arange(len(vv)).reshape(-1, 3), process=False)
            ITEMS.append(dict(n=len(Fi), lo=vv.min(0), hi=vv.max(0), D=Dm, m=mI))
    print("R3 items (WSKIN-11): %d changed CAD faces in %d items; " % (int(ch.sum()), len(ITEMS)) + "; ".join("item%d %d faces X %.2f-%.2f D_item %.3f" % (k, it["n"], it["lo"][0], it["hi"][0], it["D"]) for k, it in enumerate(ITEMS)))
def item_skip(q):
    """per sample: (skip?, min distance to an item face, that item's D)"""
    best = np.full(len(q), np.inf); bD = np.zeros(len(q)); ok = np.zeros(len(q), bool)
    for it in ITEMS:
        nr = np.all((q >= it["lo"] - it["D"] - 0.2) & (q <= it["hi"] + it["D"] + 0.2), axis=1)
        if not nr.any(): continue
        d = np.full(len(q), np.inf); d[nr] = trimesh.proximity.closest_point(it["m"], q[nr])[1]
        ok |= d <= it["D"] + 0.10; b = d < best; best[b] = d[b]; bD[b] = it["D"]
    return ok, best, bD
STRICT = "--fail-layers" in A   # INFO reading: only the failing windows' layers +-1 (default: the whole +-3.2 box, as the lead's WSKIN-9 table)
def inbox(B, Eb, e, m=0.0):
    w = np.all((B >= e["lo"] - m) & (B <= e["hi"] + m), axis=1)
    return w & (Eb[:, 2] >= e["z0"]) & (Eb[:, 2] <= e["z1"]) if STRICT else w
# signed d to the N10 skin for candidate samples in any event box (+0.5)
anyb = np.zeros(len(BC), bool)
for e in EV: anyb |= inbox(BC, EC, e, 0.5)
dN = np.full(len(BC), np.nan); w = np.nonzero(anyb)[0]
if len(w):
    lo, hi = BC[w].min(0) - 2, BC[w].max(0) + 2; k = np.all((cR >= lo) & (cR <= hi), axis=1)
    m = trimesh.Trimesh(TR[k].reshape(-1, 3), np.arange(k.sum() * 3).reshape(-1, 3), process=False)
    for i in range(0, len(w), 50000):
        ww = w[i:i + 50000]; c, _, t = trimesh.proximity.closest_point(m, BC[ww]); dN[ww] = np.einsum("ij,ij->i", BC[ww] - c, m.face_normals[t])
print("G-REROUTE %s: %d events, %d cand samples in boxes; d to N10 skin vs own-CAD DC: max |diff| %.4f (outside P)" % (LAB, len(EV), len(w), np.nanmax(np.abs(dN[w] - DC0[w])[~PC[w]]) if len(w) else 0))
keep = np.ones(len(BC), bool); PLANT = None
# ---------------- controls (planted on outside-P candidate samples, in domain)
if CTL:
    cand = np.nonzero(anyb & ~PC)[0]
    if CTL in ("K-BUMP2", "K-DENT3", "K-R1LOC"):
        sel = cand
        if CTL == "K-R1LOC":   # >= 2.0 mm from the N10 maximum of the event box containing AT (base ~ 0)
            for e_ in EV:
                if np.all((AT >= e_["lo"]) & (AT <= e_["hi"])):
                    rr_ = inbox(BR, ER, e_) & ~PR; nmx = BR[rr_][np.argmax(DR[rr_])]; sel = sel[np.linalg.norm(BC[sel] - nmx, axis=1) >= 2.0 + 0.75]
                    sel = sel[np.abs(dN[sel]) <= 0.02]; print("K-R1LOC: N10 box max %+.4f at %s; plant >= 2.0 (+r) from it on base |d| <= 0.02" % (DR[rr_].max(), np.round(nmx, 3).tolist()))
        if "--upper" in A: sel = cand[unit(NC[cand])[:, 2] > 0.5]
        dd = np.linalg.norm(BC[sel][:, :len(AT)] - AT, axis=1); cen = BC[sel[np.argmin(dd)]]
        R, H = {"K-BUMP2": (1.2, 0.20), "K-DENT3": (0.75, -0.12), "K-R1LOC": (0.75, 0.10)}[CTL]
        r = np.linalg.norm(BC - cen, axis=1); hit = (r < R) & ~PC; h = H * np.sqrt(np.clip(1 - (r[hit] / R) ** 2, 0, 1))
        BC[hit] += unit(NC[hit]) * h[:, None]; dN[hit] += h; DC0[hit] += h
        PLANT = cen; print("CONTROL %s planted: centre %s (asked %s), %d outside-P samples moved, peak %+.3f, inside-P moved 0" % (CTL, np.round(cen, 3).tolist(), AT.tolist(), hit.sum(), H))
    elif CTL in ("K-MISS", "K-SHIFT", "K-MISS-RIM", "K-MISS-80", "K-MISS-RIM-80"):
        PS = np.r_[BC[PC], BR[PR]]; tP = cKDTree(PS); dPc = tP.query(BC[cand])[0]
        if CTL in ("K-MISS", "K-MISS-80"): cand = cand[dPc >= 0.5 + (0.40 if CTL.endswith("-80") else 0.25)]   # kept skin, >= 0.5 from any cut (P edge) over the whole 0.40 hole
        if CTL in ("K-MISS-RIM", "K-MISS-RIM-80"):   # kept skin 0.10-0.45 from the cut edge: distance to the nearest candidate ITEM-class deposit / changed CAD = P seeds
            S_ = np.r_[BC[D["ITEM"]]] if "ITEM" in D.files else PS; dI = cKDTree(S_).query(BC[cand])[0]; cand = cand[(dI >= 0.10) & (dI <= 0.45)]
            print("K-MISS-RIM: %d outside-P candidate samples 0.10-0.45 from the item deposit" % len(cand))
        j0 = cand[np.argmin(np.linalg.norm(BC[cand] - AT, axis=1))]; z = EC[j0, 2]
        if CTL.endswith("-80"):   # WSKIN-11: the full 0.80 must be deleted on one contiguous outer-wall run (steps <= 0.15); nearest such centre to --at
            fnd = False
            for j_ in cand[np.argsort(np.linalg.norm(BC[cand] - AT, axis=1))]:
                ly_ = np.nonzero(EC[:, 2] == EC[j_, 2])[0]; st_ = np.linalg.norm(np.diff(BC[ly_], axis=0), axis=1); s_ = np.r_[0, np.cumsum(np.where(st_ <= 0.15, st_, 1e3))]
                s0_ = s_[np.searchsorted(ly_, j_)]
                opts = []
                for sg in ((0.0,) if CTL == "K-MISS-80" else (+1.0, -1.0)):   # RIM: the hole starts at the rim sample (0.10-0.45 from the cut) and runs 0.80 AWAY from the cut
                    h_ = np.abs(s_ - s0_ - sg * 0.40) <= 0.40
                    if s_[h_].max() - s_[h_].min() < 0.75: continue
                    if CTL == "K-MISS-80": opts.append((0, sg)); continue
                    dh = cKDTree(S_).query(BC[ly_[h_]])[0]   # distance of the deleted wall to the item deposit: must grow away from the cut, all on kept skin
                    if dh[np.argmax(np.abs(s_[h_] - s0_))] > 0.60 and DC0[ly_[h_]].max() <= 0.02: opts.append((-dh.mean(), sg))
                if opts: j0 = j_; z = EC[j0, 2]; fnd = True; RIMSG = min(opts)[1]; break
            print("%s: rim/centre sample chosen %.3f from --at with a contiguous >= 0.75 run: %s" % (CTL, np.linalg.norm(BC[j0] - AT), fnd))
        lay = np.nonzero((EC[:, 2] == z))[0]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(BC[lay], axis=0), axis=1) * (np.linalg.norm(np.diff(BC[lay], axis=0), axis=1) <= 0.15) + 1e3 * (np.linalg.norm(np.diff(BC[lay], axis=0), axis=1) > 0.15))]
        s0 = s[np.searchsorted(lay, j0)]; L = (0.80 if CTL.endswith("-80") else float(os.environ.get("KMISS_L", "0.40"))) if CTL.startswith("K-MISS") else 1.0; hit = lay[np.abs(s - s0 - (globals().get("RIMSG", 0.0) * L / 2)) <= L / 2]
        if CTL.startswith("K-MISS"): keep[hit] = False
        else:
            nn = unit(NC[hit]); BC[hit] += nn * 0.25; dN[hit] += 0.25; DC0[hit] += 0.25
        PLANT = BC[j0] if CTL == "K-SHIFT" else D["BC"][j0] if "--n10-as-cand" not in A else BC[j0]; print("CONTROL %s planted: layer bed z %.2f at %s, %d samples over %.2f mm (%s)" % (CTL, z, np.round(BC[j0], 3).tolist(), len(hit), L, "deleted" if CTL.startswith("K-MISS") else "moved 0.25 in-plane outward"))
# ---------------- score
allok = True; evok = {}
for e in EV:
    c = inbox(BC, EC, e) & ~PC & keep; r = inbox(BR, ER, e) & ~PR
    if not c.any() and not r.any(): print("GREROUTE %s e%d: no outside-P samples" % (LAB, e["id"])); continue
    co, ci = (np.nanmax(dN[c]), np.nanmin(dN[c])) if c.any() else (-9, 9); ro, ri = (DR[r].max(), DR[r].min()) if r.any() else (-9, 9)
    # R1-loc (WSKIN-10): every cand sample d <= max(0.08, N10 max within 1.0 in-plane on layers +-1 + 0.02)
    nloc = 0; worst_loc = (-9, 0, 0)
    if c.any():
        ci_ = np.nonzero(c)[0]; rs_ = np.nonzero(inbox(BR, ER, e, 1.5))[0]; kc_ = np.searchsorted(zs, EC[ci_, 2]); kr_ = np.searchsorted(zs, ER[rs_, 2])
        for L_ in np.unique(kc_):
            a_ = ci_[kc_ == L_]; b_ = rs_[np.abs(kr_ - L_) <= 1]
            if len(b_):
                nb_ = cKDTree(BR[b_][:, :2] if False else BR[b_]).query_ball_point(BC[a_], 1.0)   # body frame; layer filter above, 1.0 ball ~ in-plane +-1 layer
                lm = np.array([max(DR[b_][q].max() + 0.02, 0.08) if q else 0.08 for q in nb_])
            else: lm = np.full(len(a_), 0.08)
            ex_ = dN[a_] - lm; nloc += int((ex_ > 1e-9).sum()); j_ = np.argmax(ex_)
            if ex_[j_] > worst_loc[0]: worst_loc = (float(ex_[j_]), float(dN[a_][j_]), float(lm[j_]))
    r1 = co <= ro + 0.02 + 1e-9 and nloc == 0; r2 = ci >= ri - 0.02 - 1e-9
    off = 0; runmax = 0.0; nrun = 0; info_ret = []; info_rmax = [0.0]; excl_in = [0]; excl_out = [0]; excl_dP = []; excl_sd = []; excl_fd = []; excl_D = []
    cs = inbox(BC, EC, e, 0.5) & keep; rs = inbox(BR, ER, e, 0.5)
    for z in np.unique(EC[c, 2]) if c.any() else []:
        q = c & (EC[:, 2] == z); ref = rs & (ER[:, 2] == z)
        if ref.any(): off += int((cKDTree(BR[ref]).query(BC[q])[0] > 0.21).sum())
        else: off += int(q.sum())
    for z in np.unique(ER[r, 2]):
        li = np.nonzero(r & (ER[:, 2] == z))[0]; cc = cs & (EC[:, 2] == z)
        miss = cKDTree(BC[cc]).query(BR[li])[0] > 0.21 if cc.any() else np.ones(len(li), bool)
        if miss.any():   # WSKIN-10 exclusion: N10 sample in the removed volume (signed d to the candidate CAD > +0.02) AND inside P; outside P -> FAIL
            q = BR[li[miss]]; k_ = np.all((cC >= q.min(0) - 2) & (cC <= q.max(0) + 2), axis=1)
            mC = trimesh.Trimesh(TCa[k_].reshape(-1, 3), np.arange(k_.sum() * 3).reshape(-1, 3), process=False); cp_, _, tr_ = trimesh.proximity.closest_point(mC, q)
            sd_ = np.einsum("ij,ij->i", q - cp_, mC.face_normals[tr_]); rem = sd_ > 0.02; inP = np.zeros(len(q), bool); idist = np.full(len(q), np.inf); iD = np.zeros(len(q))
            if rem.any(): inP[rem], idist[rem], iD[rem] = item_skip(q[rem])   # WSKIN-11: "inP" now = within D_item + 0.10 of that item's CAD faces
            if (rem & inP).any(): excl_fd.append(float(idist[rem & inP].max())); excl_D.append(float(iD[rem & inP].max()))
            excl_in[0] += int((rem & inP).sum()); excl_out[0] += int((rem & ~inP).sum())
            if (rem & ~inP).any(): excl_dP.append(float(np.min([idist[rem & ~inP].max(), 99]))); excl_sd.append(float(sd_[rem & ~inP].max()))
            mm_ = np.nonzero(miss)[0]; miss[mm_[rem & inP]] = False
        run = 0.0
        if miss.any():   # INFO: is the missing N10 wall on skin the candidate CAD still has (<= 0.02), or on skin the item CAD removed?
            q = BR[li[miss]]; k_ = np.all((cC >= q.min(0) - 2) & (cC <= q.max(0) + 2), axis=1)
            mC = trimesh.Trimesh(TCa[k_].reshape(-1, 3), np.arange(k_.sum() * 3).reshape(-1, 3), process=False); dq = trimesh.proximity.closest_point(mC, q)[1]
            ret = np.zeros(len(li), bool); ret[np.nonzero(miss)[0]] = dq <= 0.02; info_ret.append((z, int(miss.sum()), int((dq <= 0.02).sum()), float(dq.max())))
            rr = 0.0
            for a in range(len(li)):
                st = np.linalg.norm(BR[li[a]] - BR[li[a - 1]]) if a else 9
                rr = (rr + st if (a and ret[a] and ret[a - 1] and st <= 0.15) else 0.0) if ret[a] else 0.0; info_rmax[0] = max(info_rmax[0], rr)
        for a in range(len(li)):
            st = np.linalg.norm(BR[li[a]] - BR[li[a - 1]]) if a else 9
            if miss[a]: run = (run + st if (a and miss[a - 1] and st <= 0.15) else 0.0)
            else: run = 0.0
            if miss[a] and run > 0.30 and not (a and miss[a - 1] and run - st > 0.30): nrun += 1
            runmax = max(runmax, run if miss[a] else 0)
    r3 = off == 0 and nrun == 0 and excl_out[0] == 0
    print("   R3 scope e%d (WSKIN-11): N10 samples excluded (removed volume & <= D_item + 0.10 of item faces) %d (max distance to an item face %.3f, D_item %.3f); removed-volume samples beyond D_item + 0.10 %d%s" % (e["id"], excl_in[0], max(excl_fd) if excl_fd else 0, max(excl_D) if excl_D else 0, excl_out[0], " (max distance to item face %.3f, max depth below cand CAD %.3f) -> FAIL" % (max(excl_dP), max(excl_sd)) if excl_out[0] else ""))
    ok = r1 and r2 and r3; allok &= ok; evok[e["id"]] = (ok, np.all((PLANT >= e["lo"]) & (PLANT <= e["hi"])) if PLANT is not None else False)
    print("GREROUTE %s e%d box %s..%s bed z %.2f-%.2f%s: cand %d / N10 %d outside-P | R1 out %+.4f vs N10 %+.4f + 0.02, R1-loc over %d (worst d %+.4f vs limit %+.4f) -> %s | R2 in %+.4f vs N10 %+.4f - 0.02 -> %s | R3 off-path > 0.21: %d, N10 runs > 0.30 missing: %d (longest %.3f) -> %s => %s" % (
        LAB, e["id"], np.round(e["lo"], 2).tolist(), np.round(e["hi"], 2).tolist(), (EC[c, 2].min() if c.any() else 0), (EC[c, 2].max() if c.any() else 0), "" if not STRICT else " (fail layers +-1)", c.sum(), r.sum(), co, ro, nloc, worst_loc[1], worst_loc[2], "ok" if r1 else "FAIL", ci, ri, "ok" if r2 else "FAIL", off, nrun, runmax, "ok" if r3 else "FAIL", "PASS" if ok else "FAIL"))
    if info_ret: print("   R3 INFO e%d: missing N10 samples %d, of them on skin the candidate CAD keeps (<= 0.02) %d; longest missing run on kept skin %.3f; max N10-to-cand-CAD %.3f" % (e["id"], sum(x[1] for x in info_ret), sum(x[2] for x in info_ret), info_rmax[0], max(x[3] for x in info_ret)))
    if not r1 and co > 0.08 and co <= ro + 0.02 + 1e-9: print("   R1 note e%d: only the absolute 0.08 clause fails; N10 itself reaches %+.4f here" % (e["id"], ro))
tag = CTL or ("N10-as-cand" if "--n10-as-cand" in A else "cand")
tag += "-faillayers" if STRICT else ""
print("GATE G-REROUTE %s [%s]: %s" % (LAB, tag, "PASS" if allok else "FAIL"))
if CTL:
    pe = [k for k, v in evok.items() if v[1]]; pf = [k for k in pe if not evok[k][0]]
    print("%s judged on the planted event(s) %s: %s" % (CTL, pe, "FAIL OK (NEGATIVE CONTROL OK)" if pf else "PASSED -> CONTROL BROKEN"))
