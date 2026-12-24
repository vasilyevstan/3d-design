"""C05-WSKIN-3 (S3/N11-lead-fixes.md, binding): P(item) on deposits + the inside-P outward clause.
P = every outer-wall sample (candidate and N10 slices alike) within 0.45 mm IN-PLANE (bed xy, same layer frame) of a candidate
ITEM-class sample or of a candidate CAD face with dN10 > 0.02, on the item's layers +-1 (seeds from layers k-1..k+1; CAD seeds with
bed z in (z[k-2], z[k+1]]).  Inside P: candidate outward max <= N10 outward max + 0.02 and every candidate |d| <= 0.30 (outward side),
per event box.  K-INOUT (--ctl K-INOUT): +0.10 outward on candidate P samples within 0.5 mm of body (329.5, 0.85, 55.65): must FAIL.
usage: pmask.py DUMP.npz CAD.npz V7.json OUT.npz LABEL [--ctl K-INOUT|K-ITEM|K-INOUT-S] [--n10-as-cand]
INSIDE-P v2 (C05-WSKIN-7): class per candidate P sample = nearest candidate-CAD point; item-class when that point is > 0.02 from the N10 CAD.
  skin-class: outward max <= N10 P outward max + 0.02 and |d| <= 0.30;  item-class: outward vs own CAD <= 0.08.
INSIDE-P v3 (C05-WSKIN-8): skin-class samples: signed d to the N10 skin <= N10 local P outward max + 0.02 AND d to own CAD <= 0.08 AND
  |d to N10 skin| <= 0.30; item-class unchanged (own CAD <= 0.08). No inward clause in P (inward printed as INFO).
  Controls (must FAIL): K-RIM (+0.03 outward, skin-class P within 0.5 of the rim centre, moves own-CAD d and N10-skin d alike),
  K-SKIN-FID (+0.09 on own-CAD d only, same rim samples: isolates the fidelity clause), K-INOUT-S, K-ITEM; --n10-as-cand must PASS.
  Rim centre: env PM_RIM (default graft-B e0 rim [326.65,-11.59,37.75]); K-INOUT-S/K-ITEM centres: env PM_KS / PM_KI."""
import os
import sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
A = sys.argv; DUMP, CADF, V7, OUTF, LAB = A[1:6]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
D = np.load(DUMP); CAD = np.load(CADF); RP = 0.45; N10C = "--n10-as-cand" in A
BC, BR, EC, ER, DC, DR, ITEM = D["BC"], D["BR"], D["ECbed"], D["ERbed"], D["DC"].copy(), D["DR"], D["ITEM"]
# body -> bed affine per side, fitted on the sample pairs (exact rigid maps; residual printed)
sides = [("all", np.ones(len(BC), bool))] if abs(np.ptp(BC[:, 1])) < 1 or np.all(EC[:, 2] == BC[:, 2]) else [("L", BC[:, 1] < 0), ("R", BC[:, 1] >= 0)]
FIT = {}
for nm, w in sides:
    X = np.c_[BC[w], np.ones(w.sum())]; M, *_ = np.linalg.lstsq(X, EC[w, :3], rcond=None); r = np.abs(X @ M - EC[w, :3]).max(); FIT[nm] = M
    print("FIT body->bed %s %s n %d max residual %.2e" % (LAB, nm, w.sum(), r))
def tobed(B):
    if "all" in FIT: return np.c_[B, np.ones(len(B))] @ FIT["all"]
    o = np.empty((len(B), 3)); l = B[:, 1] < 0; o[l] = np.c_[B[l], np.ones(l.sum())] @ FIT["L"]; o[~l] = np.c_[B[~l], np.ones((~l).sum())] @ FIT["R"]; return o
# changed candidate CAD faces (not verbatim in N10), sampled at ~0.04, kept where dN10 > 0.02
def keys(T):
    q = np.round(T.astype(np.float64) * 5e4).astype(np.int64); s = np.sort(np.ascontiguousarray(q).view(np.dtype((np.void, 24))).reshape(-1, 3), axis=1)
    return np.ascontiguousarray(s).view(np.dtype((np.void, 72))).ravel()
TC, TR = CAD["TC"].astype(np.float64), CAD["TR"].astype(np.float64); un = ~np.isin(keys(TC), keys(TR)); T = TC[un]
sub = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False)
S, _ = trimesh.sample.sample_surface_even(sub, int(sub.area / 0.04 ** 2) + 100, radius=0.02, seed=1); S = np.vstack([S, T.reshape(-1, 3)])
# distance to the N10 CAD: only N10 triangles near the changed set
lo, hi = S.min(0) - 1, S.max(0) + 1; cR = TR.mean(1); keep = np.all((cR >= lo) & (cR <= hi), axis=1); mR = trimesh.Trimesh(TR[keep].reshape(-1, 3), np.arange(keep.sum() * 3).reshape(-1, 3), process=False)
d = np.concatenate([trimesh.proximity.closest_point(mR, S[i:i + 50000])[1] for i in range(0, len(S), 50000)]); Q = tobed(S[d > 0.02])
print("CAD %s: %d unmatched candidate faces, %d samples, %d with dN10 > 0.02" % (LAB, un.sum(), len(S), len(Q)))
zs = np.unique(np.r_[EC[:, 2], ER[:, 2]]); kq = np.searchsorted(zs, Q[:, 2])   # CAD point z in (zs[k-1], zs[k]] -> layer k
SI = EC[ITEM, :3]; ki = np.searchsorted(zs, SI[:, 2])
def pmask(E):
    k = np.searchsorted(zs, E[:, 2]); out = np.zeros(len(E), bool); dist = np.full(len(E), np.inf)
    for L in np.unique(k):
        w = np.nonzero(k == L)[0]
        seeds = np.r_[SI[(ki >= L - 1) & (ki <= L + 1), :2], Q[(kq >= L - 1) & (kq <= L + 2), :2]]   # (z[k-2], z[k+1]] = layers k-1..k+1 by top
        if not len(seeds): continue
        dd = cKDTree(seeds).query(E[w, :2], distance_upper_bound=RP + 1e-9)[0]; out[w] = dd <= RP; dist[w] = dd
    return out, dist
PCm, dc = pmask(EC); PRm, dr = pmask(ER)
qd = np.full(len(EC), np.inf); kk = np.searchsorted(zs, EC[:, 2])
for L in np.unique(kk[PCm]):   # P width from the item CAD faces alone (ruled <= 0.45 in-plane + 1 layer)
    w = np.nonzero(PCm & (kk == L))[0]; s = Q[(kq >= L - 1) & (kq <= L + 2), :2]
    if len(s): qd[w] = cKDTree(s).query(EC[w, :2])[0]
print("P %s: candidate %d of %d samples, N10 %d of %d; max in-plane seed distance %.3f; P width from item CAD faces: max %.3f, p99 %.3f (samples seeded only by ITEM edges with no CAD face within 0.45 +-1 layer: %d)" % (
    LAB, PCm.sum(), len(EC), PRm.sum(), len(ER), dc[PCm].max(), np.nanmax(np.where(np.isfinite(qd[PCm]), qd[PCm], np.nan)), np.nanpercentile(np.where(np.isfinite(qd[PCm]), qd[PCm], np.nan), 99), int((~np.isfinite(qd[PCm]) | (qd[PCm] > RP)).sum())))
# conservative clamp: P is also limited to <= 0.45 in-plane from a sampled item CAD face (+-1 layer); the N10 slice likewise
def qdist(E):
    k = np.searchsorted(zs, E[:, 2]); o = np.full(len(E), np.inf)
    for L in np.unique(k):
        w = np.nonzero(k == L)[0]; s = Q[(kq >= L - 1) & (kq <= L + 2), :2]
        if len(s): o[w] = cKDTree(s).query(E[w, :2])[0]
    return o
n0c, n0r = PCm.sum(), PRm.sum(); PCm &= qd <= RP; PRm &= qdist(ER) <= RP
print("P %s clamp to <= 0.45 from the CAD faces: candidate %d -> %d, N10 %d -> %d" % (LAB, n0c, PCm.sum(), n0r, PRm.sum()))
TCm = trimesh.Trimesh(TC.reshape(-1, 3), np.arange(len(TC) * 3).reshape(-1, 3), process=False)
if N10C:   # sanity: the N10 slice read as the candidate (its own CAD = N10 CAD), P = the N10 P mask
    BC, DC, PCm = BR.copy(), DR.copy(), PRm.copy(); TCm = trimesh.Trimesh(TR.reshape(-1, 3), np.arange(len(TR) * 3).reshape(-1, 3), process=False)
cls = np.zeros(len(BC), bool); dIt = np.full(len(BC), np.inf); dN = np.full(len(BC), np.nan); wP = np.nonzero(PCm)[0]
if len(wP):
    cp, _, _ = trimesh.proximity.closest_point(TCm, BC[wP]); lo2, hi2 = BC[wP].min(0) - 2, BC[wP].max(0) + 2
    k2 = np.all((cR >= lo2) & (cR <= hi2), axis=1); mR2 = trimesh.Trimesh(TR[k2].reshape(-1, 3), np.arange(k2.sum() * 3).reshape(-1, 3), process=False)
    dcp = trimesh.proximity.closest_point(mR2, cp)[1]; cls[wP] = dcp > 0.02
    c2, _, tri = trimesh.proximity.closest_point(mR2, BC[wP]); dN[wP] = np.einsum("ij,ij->i", BC[wP] - c2, mR2.face_normals[tri])   # signed d to the N10 skin (+ out)
    Sb = S[d > 0.02]
    if len(Sb): dIt[wP] = cKDTree(Sb).query(BC[wP])[0]
print("CLASS %s: P samples %d, item-class %d, skin-class %d" % (LAB, len(wP), cls[wP].sum(), (~cls[wP]).sum()))
def near(mask, c0, tag):
    c0 = np.array(c0, float); w = mask & (np.linalg.norm(BC - c0, axis=1) <= 0.5)
    if not w.any():
        cand = np.nonzero(mask)[0]; j = cand[np.argmin(np.linalg.norm(BC[cand] - c0, axis=1))]; print("%s: none within 0.5 of %s; moved to the nearest at %s (%.3f away)" % (tag, c0.tolist(), np.round(BC[j], 3).tolist(), np.linalg.norm(BC[j] - c0)))
        c0 = BC[j]; w = mask & (np.linalg.norm(BC - c0, axis=1) <= 0.5)
    return w
ev = lambda k, dflt: [float(x) for x in os.environ.get(k, dflt).split(",")]
if CTL == "K-RIM":
    w = near(PCm & ~cls, ev("PM_RIM", "326.65,-11.59,37.75"), "K-RIM"); RH = float(os.environ.get("PM_RIM_H", "0.03")); DC[w] += RH; dN[w] += RH; print("K-RIM moved %d skin-class P samples %+.2f outward (own CAD and N10 skin)" % (w.sum(), RH))
if CTL == "K-SKIN-FID":
    w = near(PCm & ~cls, ev("PM_RIM", "326.65,-11.59,37.75"), "K-SKIN-FID"); DC[w] += 0.09; print("K-SKIN-FID moved %d skin-class P samples +0.09 vs own CAD only" % w.sum())
if CTL == "K-ITEM":
    w = near(PCm & cls, ev("PM_KI", "326.97,0.69,55.53"), "K-ITEM"); DC[w] += 0.10; dN[w] += 0.10; print("K-ITEM moved %d item-class P samples +0.10 outward" % w.sum())
if CTL == "K-INOUT-S":
    c0 = np.array(ev("PM_KS", "329.5,0.85,55.65")); w = PCm & ~cls & (np.linalg.norm(BC - c0, axis=1) <= 0.5); print("K-INOUT-S skin-class P samples within 0.5 of %s: %d" % (c0.tolist(), w.sum()))
    if not w.any():
        cand = np.nonzero(PCm & ~cls & np.all((BC >= c0 - [5.2, 4.0, 3.3]) & (BC <= c0 + [5.2, 4.0, 3.3]), axis=1))[0]
        if not len(cand): cand = np.nonzero(PCm & ~cls)[0]
        j = cand[np.argmin(np.linalg.norm(BC[cand] - c0, axis=1))]; c0 = BC[j]; w = PCm & ~cls & (np.linalg.norm(BC - c0, axis=1) <= 0.5)
        print("K-INOUT-S moved to nearest skin-class P cluster in the T3 box at %s: %d samples" % (np.round(c0, 3).tolist(), w.sum()))
    DC[w] += 0.10; dN[w] += 0.10
if CTL == "K-INOUT":
    w = PCm & (np.linalg.norm(BC - np.array([329.5, 0.85, 55.65]), axis=1) <= 0.5); DC[w] += 0.10; print("K-INOUT moved %d candidate P samples +0.10 outward" % w.sum())
# events (as evvis): failing v7 windows linked within 3.0 mm, box +-3.2
V = json.load(open(V7)); F = np.array([f["body"] for f in V["fails"]]); lab = -np.ones(len(F), int); n = 0
for i in range(len(F)):
    if lab[i] >= 0: continue
    st = [i]; lab[i] = n
    while st:
        j = st.pop(); nb = np.nonzero((lab < 0) & (np.linalg.norm(F - F[j], axis=1) <= 3.0))[0]; lab[nb] = n; st += nb.tolist()
    n += 1
rows = []; allok = True
for e in range(n):
    P_ = F[lab == e]; lo, hi = P_.min(0) - 3.2, P_.max(0) + 3.2
    bc = PCm & np.all((BC >= lo) & (BC <= hi), axis=1); br = PRm & np.all((BR >= lo) & (BR <= hi), axis=1)
    if not bc.any(): rows.append((e, None)); print("INSIDE-P %s e%d: no P samples in the box (all outside P)" % (LAB, e)); continue
    ro = float(DR[br].max()) if br.any() else 0.0; bs, bi = bc & ~cls, bc & cls
    so = float(dN[bs].max()) if bs.any() else -9.0; sf = float(DC[bs].max()) if bs.any() else -9.0; sa = float(np.abs(dN[bs]).max()) if bs.any() else 0.0
    io = float(DC[bi].max()) if bi.any() else -9.0; mi = float(DC[bc].min())
    c1, c2, c3 = so <= ro + 0.02, sf <= 0.08, sa <= 0.30; oks = c1 and c2 and c3; oki = io <= 0.08; ok = oks and oki; allok &= ok
    rows.append((e, dict(skin_out=so, item_out=io, n10_out=ro, n_skin=int(bs.sum()), n_item=int(bi.sum()), ok=ok)))
    print("INSIDE-P v3 %s e%d box %s..%s: skin-class %d: max d to N10 skin %+.4f vs N10 %+.4f + 0.02 -> %s; max d own CAD %+.4f vs 0.08 -> %s; max |d N10 skin| %.4f vs 0.30 -> %s | item-class %d max out (own CAD) %+.4f vs 0.08 -> %s | INFO inward min %+.4f | STATUS %s" % (
        LAB, e, np.round(lo, 1).tolist(), np.round(hi, 1).tolist(), bs.sum(), so, ro, "ok" if c1 else "FAIL", sf, "ok" if c2 else "FAIL", sa, "ok" if c3 else "FAIL", bi.sum(), io, "ok" if oki else "FAIL", mi, "PASS" if ok else "FAIL"))
    for nm, m in (("skin", bs), ("item", bi)):
        key = dN if nm == "skin" else DC
        for j in np.nonzero(m)[0][np.argsort(-key[m])[:3]]:
            print("   window class %s body %s: dist to item CAD face %.3f, signed d to N10 skin %+.4f, d own CAD %+.4f" % (nm, np.round(BC[j], 2).tolist(), dIt[j], dN[j], DC[j]))
txt = "INSIDE-P v3 outward clause %s: %d events -> %s" % (LAB, n, "PASS" if allok else "FAIL")
if CTL: print("CONTROL %s %s" % (CTL, txt)); print("NEGATIVE CONTROL OK" if not allok else "NEGATIVE CONTROL BROKEN")
else: print("GATE " + txt)
if not CTL: np.savez_compressed(OUTF, PC=PCm, PR=PRm, Q=Q)
