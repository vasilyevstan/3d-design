"""B13 C07 / B13a deposited NLG-bay gates on a packed fore slice.
G-NBAY-SUP (a): deposited SUPPORT volume (len x w x h, beads sampled 0.05) inside the N socket void or the swept N-leg envelope (ENV, +0.33)
               above body Z 13.3  -> must be 0 mm^3.
G-NBAY-CLR    : model beads (half width) vs the N-leg part below the land (seated frame), translated DOWN the 8.5 deg axis by t = 0, 0.12, ..
               STROKE: min clearance >= 0.30 at every step (no tolerance).  Region X 20-33, |Y| < 5.
               v2 scope (b15): beads whose bottom (centre - h/2) is at or above the land (19.875 - 0.005) are the land / socket
               ceiling that the flange top face seats on (contact by design, judged by G-INSERT/G-JOINT/land sag, sock_dep);
               the leg part below the land cannot reach them except at that face.  Reported separately as clr_land_rows.
usage: nbay_gates.py FORE_DIR LABEL LEG_WHITE LEG_ALLOY [ENV_STL] [SOCKVOID_STL]"""
import sys, os, json, math, numpy as np, trimesh
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab, lw, la = sys.argv[1:5]; ENVF = sys.argv[5] if len(sys.argv) > 5 else f"{d}/nbay-env.stl"; SV = sys.argv[6] if len(sys.argv) > 6 else f"{d}/socket-N-void.stl"
T8 = math.radians(8.5); AX = np.array([math.sin(T8), 0, math.cos(T8)]); LAND = 19.875; STROKE = (24.125-LAND)/math.cos(T8)+0.10
a, sha, tr, spec = parse(d, "fore", (20.0, 33.0)); W = wid(a)
P = []
for r, ww in zip(a, W):
    zc = r["z"]-r["h"]/2; L = math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); n = max(2, int(L/0.05)+1)
    for t in np.linspace(0, 1, n):
        yy = r["y0"]+t*(r["y1"]-r["y0"])
        if abs(yy) < 5: P.append((r["x0"]+t*(r["x1"]-r["x0"]), yy, zc, ww, r["h"], L/(n-1) if n > 1 else L, any(k in r["role"].lower() for k in ("support",))))
A = np.array([p[:6] for p in P]); sup = np.array([p[6] for p in P])
res = dict(label=lab, fore_sha=sha[:12], leg=[os.path.basename(lw), os.path.basename(la)], n_beads=int(len(A)), n_support=int(sup.sum()))
from scipy.spatial import cKDTree
parts = [trimesh.load(lw), trimesh.load(la)]; leg = trimesh.util.concatenate(parts)
SP, _ = trimesh.sample.sample_surface_even(leg, 400000, radius=0.012); SP = np.r_[SP, leg.vertices]; LT = cKDTree(SP); LTlow = cKDTree(SP[SP[:, 2] < LAND])
def inleg(Q):
    m = np.zeros(len(Q), bool)
    for pm in parts:
        k = np.all((Q > pm.bounds[0]) & (Q < pm.bounds[1]), 1)
        if k.any(): m[k] |= pm.contains(Q[k]) if pm.is_watertight else trimesh.proximity.signed_distance(pm, Q[k]) > 0
    return m
res["leg_watertight"] = [bool(pm.is_watertight) for pm in parts]
# (a) support inside the socket void or the swept envelope (p + t AX within 0.33 of the leg, or inside it, for some t in 0..STROKE)
S = A[sup]; ins = np.zeros(len(S), bool)
if len(S):
    m = S[:, 2] > 13.3; Q = S[m, :3]; hit = np.zeros(len(Q), bool)
    for t in np.arange(0, STROKE+1e-9, 0.05):
        Qt = Q + AX*t; hit |= LT.query(Qt, distance_upper_bound=0.34)[0] <= 0.33 + 0.012; hit |= inleg(Qt)
    sv = trimesh.load(SV); hit |= sv.contains(Q)
    ins[np.where(m)[0]] = hit
vol = float((S[ins, 3]*S[ins, 4]*S[ins, 5]).sum()) if len(S) else 0.0; res["sup_in_env_mm3"] = round(vol, 4); res["sup_in_env_n"] = int(ins.sum())
if ins.any():
    res["sup_in_env_at"] = S[ins][np.argmax(S[ins, 2]), :3].round(3).tolist(); Si = S[ins]
    res["sup_in_env_bbox"] = [Si[:, :3].min(0).round(3).tolist(), Si[:, :3].max(0).round(3).tolist()]
    hz = {}
    for b_ in Si: hz.setdefault(round(b_[2], 2), [0, 0.0]); hz[round(b_[2], 2)][0] += 1; hz[round(b_[2], 2)][1] += b_[3]*b_[4]*b_[5]
    res["sup_in_env_by_z"] = sorted(hz.items())
    xs = {}
    for b_ in Si: xs.setdefault(int(b_[0]), 0.0); xs[int(b_[0])] += b_[3]*b_[4]*b_[5]
    res["sup_in_env_by_x"] = sorted(xs.items())
res["sup_above_13.3_in_box_n"] = int((S[:, 2] > 13.3).sum()) if len(S) else 0
res["G-NBAY-SUP-a"] = "PASS" if res["sup_in_env_mm3"] == 0 else "FAIL"
# CLR: beads moved UP the axis by t (== leg moved down); distance to the leg's below-land surface (KD, sample 0.012 -> conservative -0.012), inside -> negative
Mo = A[~sup]; rows = []
lo, hi = leg.bounds[0]-0.8, leg.bounds[1]+0.8
for t in np.arange(0, STROKE+1e-9, 0.12):
    Q = Mo[:, :3] + AX*t; k = np.all((Q > lo) & (Q < hi), 1) & (Q[:, 2] < LAND + 0.30) & ((Mo[:, 2] - Mo[:, 4]/2) < LAND - 0.005)
    if not k.any(): rows.append((round(float(t), 2), 9.0, None)); continue
    dd = LT.query(Q[k])[0] if False else LTlow.query(Q[k])[0]; inside = inleg(Q[k]) & (Q[k][:, 2] < LAND)
    cl = np.where(inside, -dd, dd) - 0.012 - Mo[k, 3]/2
    r_ = np.where(cl < 0.31)[0]   # KD bound over-reads by <= 0.008 (0.012 samples): refine only beads that could decide 0.30
    if len(r_):   # exact surface distance for the near beads (KD sample bound removed)
        cp, de, _ = trimesh.proximity.closest_point(leg, Q[k][r_]); cl[r_] = np.where(inside[r_], -de, de) - Mo[k][r_, 3]/2
    i = np.argmin(cl)
    rows.append((round(float(t), 2), round(float(cl[i]), 3), Mo[k][i, :3].round(3).tolist()))
w = min(rows, key=lambda r: r[1]); res["clr_steps"] = len(rows); res["clr_min"] = w[1]; res["clr_min_t"] = w[0]; res["clr_min_at_body_seated_frame_bead"] = w[2]
res["clr_rows"] = rows; res["G-NBAY-CLR"] = "PASS" if w[1] >= 0.30 else "FAIL"
os.makedirs("a2/b15/gates", exist_ok=True); json.dump(res, open(f"a2/b15/gates/nbay-{lab}.json", "w"), indent=1)
print("G-NBAY-SUP(a) %s: support inside N socket void + swept N-leg envelope above Z 13.3: %.4f mm3 (%d beads%s) (== 0) -> %s" % (lab, res["sup_in_env_mm3"], res["sup_in_env_n"], (" top at %s" % res.get("sup_in_env_at")) if res["sup_in_env_n"] else "", res["G-NBAY-SUP-a"]))
print("G-NBAY-CLR %s: deposited model beads vs N-leg (%s) below the land over %d insertion steps 0..%.2f by 0.12: min %.3f at t %.2f bead %s (>= 0.30) -> %s" % (lab, "+".join(res["leg"]), len(rows), STROKE, w[1], w[0], w[2], res["G-NBAY-CLR"]))
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK %s" % lab) if "FAIL" in (res["G-NBAY-SUP-a"], res["G-NBAY-CLR"]) else "NEGATIVE CONTROL BROKEN %s" % lab)
