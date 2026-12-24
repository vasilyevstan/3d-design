"""C05-WSKIN-3 (S3/N11-lead-fixes.md, binding): P(item) on deposits + the inside-P outward clause.
P = every outer-wall sample (candidate and N10 slices alike) within 0.45 mm IN-PLANE (bed xy, same layer frame) of a candidate
ITEM-class sample or of a candidate CAD face with dN10 > 0.02, on the item's layers +-1 (seeds from layers k-1..k+1; CAD seeds with
bed z in (z[k-2], z[k+1]]).  Inside P: candidate outward max <= N10 outward max + 0.02 and every candidate |d| <= 0.30 (outward side),
per event box.  K-INOUT (--ctl K-INOUT): +0.10 outward on candidate P samples within 0.5 mm of body (329.5, 0.85, 55.65): must FAIL.
usage: pmask.py DUMP.npz CAD.npz V7.json OUT.npz LABEL [--ctl K-INOUT]"""
import sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
A = sys.argv; DUMP, CADF, V7, OUTF, LAB = A[1:6]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
D = np.load(DUMP); CAD = np.load(CADF); RP = 0.45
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
    co, ro = float(DC[bc].max()), float(DR[br].max()) if br.any() else 0.0; mi = float(DC[bc].min()); ok = co <= ro + 0.02 and co <= 0.30
    allok &= ok; rows.append((e, dict(cand_out=co, n10_out=ro, cand_in_min=mi, n=int(bc.sum()), ok=ok)))
    print("INSIDE-P %s e%d box %s..%s: P samples %d; candidate outward max %+.4f vs N10 %+.4f + 0.02 (|d| <= 0.30); inward min %+.4f (the item as printed: item gates + critic look) -> %s" % (
        LAB, e, np.round(lo, 1).tolist(), np.round(hi, 1).tolist(), bc.sum(), co, ro, mi, "PASS" if ok else "FAIL"))
txt = "INSIDE-P outward clause %s: %d events -> %s" % (LAB, n, "PASS" if allok else "FAIL")
if CTL: print("CONTROL %s %s" % (CTL, txt)); print("NEGATIVE CONTROL OK" if not allok else "NEGATIVE CONTROL BROKEN")
else: print("GATE " + txt)
if not CTL: np.savez_compressed(OUTF, PC=PCm, PR=PRm, Q=Q)
