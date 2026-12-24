"""G-NBAY-SUP(a) + G-NBAY-CLR v2 (challenger r2 item 2), deposited on both sides.
SUP(a): unchanged from nbay_gates.py v1 (deposited support inside the N socket void or the swept CAD N-leg envelope +0.33 above Z 13.3 == 0).
CLR v2: fore model beads (packed fore slice, non-support, X 20-33 |Y| < 5, bead bottom below the land - 0.005; sampled 0.02; slab = centre z +- h/2,
        half width = flow width/2) against the DEPOSITED N-leg (gear r9/b-nleg/m045 deposits.pkl, plate G1W, part N-leg: per-layer deposit
        polygons, mapped print->body by parts.json maps.fixed (pure translation), clipped to body Z <= land), leg moved DOWN the 8.5 deg axis by t
        over t = 0, 0.12, ... and the exact endpoint STROKE = (24.125-19.875)/cos 8.5 + 0.10.
        clearance per pair = sqrt(max(dxy,0)^2 + dz^2) with dxy = XY distance bead centre->deposit polygon boundary - half width (negative inside),
        dz = vertical gap between slabs (0 when overlapping); overlapping in z and dxy < 0 -> dxy. Decide on the UNROUNDED minimum >= 0.30.
Controls (separate lines, no joint OR):
  K-CLR-wall: the governing wall (fore beads of the witness layer within 1.5 of the witness) moved 0.02 toward the deposited leg -> CLR FAIL.
  K-SUP-capsule: one support capsule (0.42 x 0.12, 0.5 long) injected in the swept guard at the socket axis, Z 18.5 -> SUP FAIL.
usage: nbay_gates_v2.py FORE_DIR LABEL LEG_WHITE LEG_ALLOY LEG_RUN_DIR [--ctl]"""
import sys, os, json, math, pickle, numpy as np, trimesh, shapely
from shapely.geometry import Point
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab, lw, la, legrun = sys.argv[1:6]; CTL = "--ctl" in sys.argv
ENVF, SV = f"{d}/nbay-env.stl", f"{d}/socket-N-void.stl"
T8 = math.radians(8.5); AX = np.array([math.sin(T8), 0, math.cos(T8)]); LAND = 19.875; STROKE = (24.125-LAND)/math.cos(T8)+0.10
TS = list(np.arange(0, STROKE-1e-9, 0.12)) + [STROKE]
a, sha, tr, spec = parse(d, "fore", (20.0, 33.0)); W = wid(a)
sel = (a["x0"] > 19) & (a["x0"] < 34) & (np.abs(a["y0"]) < 6)
a, W = a[sel], W[sel]
issup = np.array(["support" in r.lower() for r in a["role"]])
def samples(rows, ww, step):
    out = []
    for r, w in zip(rows, ww):
        L = math.hypot(r["x1"]-r["x0"], r["y1"]-r["y0"]); n = max(2, int(L/step)+1); t = np.linspace(0, 1, n)
        out.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"]), np.full(n, r["z"]-r["h"]/2), np.full(n, w/2), np.full(n, r["h"]/2), np.full(n, L/(n-1))])
    return np.concatenate(out) if out else np.zeros((0, 6))
# ---------------- SUP(a) (v1 logic)
parts = [trimesh.load(lw), trimesh.load(la)]; leg = trimesh.util.concatenate(parts)
SP, _ = trimesh.sample.sample_surface_even(leg, 400000, radius=0.012); SP = np.r_[SP, leg.vertices]; LT = cKDTree(SP)
sv = trimesh.load(SV)
def inleg(Q):
    m = np.zeros(len(Q), bool)
    for pm in parts:
        k = np.all((Q > pm.bounds[0]) & (Q < pm.bounds[1]), 1)
        if k.any(): m[k] |= pm.contains(Q[k]) if pm.is_watertight else trimesh.proximity.signed_distance(pm, Q[k]) > 0
    return m
def sup_gate(S):
    S = S[np.abs(S[:, 1]) < 5]
    m = S[:, 2] > 13.3; Q = S[m, :3]; hit = np.zeros(len(Q), bool)
    for t in np.arange(0, STROKE+1e-9, 0.05):
        Qt = Q + AX*t; hit |= LT.query(Qt, distance_upper_bound=0.34)[0] <= 0.33 + 0.012; hit |= inleg(Qt)
    if len(Q): hit |= sv.contains(Q)
    Si = S[m][hit]
    return float((Si[:, 3]*2*Si[:, 4]*2*Si[:, 5]).sum()), int(hit.sum()), (Si[np.argmax(Si[:, 2]), :3].round(3).tolist() if len(Si) else None)
S0 = samples(a[issup], W[issup], 0.05)
# ---------------- deposited N-leg, body frame
pk = pickle.load(open(f"{legrun}/deposits.pkl", "rb"))
PJ = {r["name"]: r for r in json.load(open(f"{legrun}/parts.json"))["parts"]}
Mb = np.array(PJ["N-leg"]["maps"]["fixed"]); assert np.allclose(Mb[:3, :3], np.eye(3)), "N-leg map is not a pure translation"
plate = PJ["N-leg"]["plate"]; legsha = pk[plate]["sha"]
LL = []
for (z, h), g in sorted(pk[plate]["layers"]["N-leg"].items()):
    zt, zb = z + Mb[2][3], z - h + Mb[2][3]
    if zb >= LAND - 1e-6: continue
    gb = shapely.affinity.translate(g, Mb[0][3], Mb[1][3])
    bd = []
    for ring in [gb.boundary] if gb.boundary.geom_type != "MultiLineString" else list(gb.boundary.geoms):
        n = max(4, int(ring.length/0.005)); bd.append(np.array([ring.interpolate(s).coords[0] for s in np.linspace(0, ring.length, n)]))
    LL.append(dict(zc=(min(zt, LAND)+zb)/2, hh=(min(zt, LAND)-zb)/2, poly=gb, kd=cKDTree(np.concatenate(bd))))
zl = np.array([L["zc"] for L in LL])
ext = shapely.union_all([L["poly"] for L in LL]).bounds
def clr(F):
    """F: fore samples (x, y, zc, hw, hh, dl). Returns rows [(t, min, witness index)] and the global minimum."""
    rows = []
    box_ = (F[:, 0] > ext[0]-1.5) & (F[:, 0] < ext[2]+1.5) & (F[:, 1] > ext[1]-1.5) & (F[:, 1] < ext[3]+1.5)
    for t in TS:
        best = (9.0, -1)
        Q = F[:, :3] + AX*t   # leg down by t == fore up by t
        for L in LL:
            k = np.where(box_ & (np.abs(Q[:, 2]-L["zc"]) < L["hh"] + F[:, 4] + 0.35))[0]
            if not len(k): continue
            dd = L["kd"].query(Q[k, :2])[0]
            ins = shapely.contains_xy(L["poly"], Q[k, 0], Q[k, 1])
            dxy = np.where(ins, -dd, dd) - F[k, 3]
            dz = np.maximum(0.0, np.abs(Q[k, 2]-L["zc"]) - L["hh"] - F[k, 4])
            c = np.where(dz > 0, np.sqrt(np.maximum(dxy, 0)**2 + dz**2), dxy)
            i = int(np.argmin(c))
            if c[i] < best[0]: best = (float(c[i]), int(k[i]))
        rows.append((float(t), best[0], best[1]))
    w = min(rows, key=lambda r: r[1])
    return rows, w
mod = ~issup & ((a["z"] - a["h"]) < LAND - 0.005) & (a["x0"] > 20) & (a["x0"] < 33)
F0 = samples(a[mod], W[mod], 0.02)
rows, w = clr(F0)
res = dict(label=lab, fore_sha=sha[:12], leg_plate=plate, leg_plate_sha=legsha[:12], leg_layers_below_land=len(LL), steps=len(rows), stroke=STROKE,
           clr_min=w[1], clr_t=w[0], clr_at=F0[w[2], :3].round(4).tolist(), rows=rows)
vol, n, at = sup_gate(S0)
res.update(sup_mm3=vol, sup_n=n, sup_at=at)
print("GATE G-NBAY-SUP(a) %s (%s): deposited support in the N socket void + swept N-leg envelope above Z 13.3: %.4f mm3 (%d samples%s) (== 0) -> %s"
      % (lab, sha[:12], vol, n, (" top %s" % at) if n else "", "PASS" if vol == 0 else "FAIL"))
print("GATE G-NBAY-CLR v2 %s: fore deposits vs DEPOSITED N-leg (%s %s, %d layers below land) over %d steps t 0..%.4f (0.12 + endpoint): min %.6f at t %.4f fore bead %s (>= 0.30, unrounded) -> %s"
      % (lab, plate, legsha[:12], len(LL), len(rows), STROKE, w[1], w[0], res["clr_at"], "PASS" if w[1] >= 0.30 else "FAIL"))
if CTL:
    # K-CLR-wall: governing wall moved 0.02 toward the leg
    t0 = w[0]; p = F0[w[2]]; Q = p[:3] + AX*t0
    Lk = min(LL, key=lambda L: abs(L["zc"]-Q[2])); nb = Lk["kd"].data[Lk["kd"].query(Q[:2])[1]]
    u = nb - Q[:2]; u = u/np.linalg.norm(u)
    if shapely.contains_xy(Lk["poly"], Q[0], Q[1]): u = -u
    F1 = F0.copy(); k = (np.abs(F0[:, 2]-p[2]) < 1e-4) & (np.hypot(F0[:, 0]-p[0], F0[:, 1]-p[1]) < 1.5)
    F1[k, :2] += 0.02*u
    r1, w1 = clr(F1)
    print("CONTROL K-CLR-wall %s: governing wall (%d samples, layer z %.3f) moved 0.02 toward the deposited leg: CLR min %.6f at t %.4f (>= 0.30) -> %s"
          % (lab, int(k.sum()), p[2]+p[4], w1[1], w1[0], "FAIL (as required) NEGATIVE CONTROL OK" if w1[1] < 0.30 else "PASS -> NEGATIVE CONTROL BROKEN"))
    # K-SUP-capsule: one support capsule in the swept guard
    c = np.array([27.49 + 0.0314*(18.5-19.875), 0.0, 18.5]); n_ = 26
    cap = np.c_[np.linspace(c[0]-0.25, c[0]+0.25, n_), np.zeros(n_), np.full(n_, c[2]), np.full(n_, 0.21), np.full(n_, 0.06), np.full(n_, 0.5/(n_-1))]
    v2, n2, at2 = sup_gate(np.r_[S0, cap])
    print("CONTROL K-SUP-capsule %s: one support capsule 0.42x0.12x0.5 injected at %s: SUP %.4f mm3 (%d samples) (== 0) -> %s"
          % (lab, c.round(3).tolist(), v2, n2, "FAIL (as required) NEGATIVE CONTROL OK" if v2 > 0 else "PASS -> NEGATIVE CONTROL BROKEN"))
    res.update(ctl_wall=dict(min=w1[1], t=w1[0], n=int(k.sum())), ctl_sup=dict(mm3=v2, n=n2))
json.dump(res, open(f"a2/b15/gates/nbay2-{lab}.json", "w"), indent=1)
