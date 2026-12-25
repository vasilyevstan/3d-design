"""N12 R5 G-LIFT v4 (chal N12 C01): v3 + (i) the bogie ANGLE INTERVAL -7..stop+1 at 0.25 deg samples (+ stop/hang STL) at every t step,
 conservative subtracts a further 0.031 (14.1 mm lever x 0.125 deg) for unsampled angle; (ii) L1 = 5 deg off the peg axis (world vertical
 is the axis at 10 deg); (iii) K-NECK: a bump on the deposited stand neck at the closest in-between-angle bogie point must FAIL the full reader.
N11 C01 G-LIFT v3 (lead N11-lead-chal-air C01, confirmed with amendments). Lift-off along the peg axis (5 deg off world vertical)
from the centred seat, 0.05 steps through the peg tip clear + 2.0. Seat poses x {seated stop (hang), swing lo -7, swing hi stop+1}.
 PEG  - non-rib: deposited non-rib peg extremes (PEG-FIT reader) vs every deposited socket-row corner: min >= 0.10.
      - RIBS (gated separately): the full ribbed peg (all isolated peg layers incl. the tip) per side, every step >= its seated value - 0.01.
 OTHER- every aircraft point (gear meshes: all vertices + even samples at 0.10 mm spacing; deposited belly grid 0.20 off the pad seat
        patch) vs the DEPOSITED stand as exact layer slabs (outline polygon x [z-h, z], signed). No subsampling. Prefilter (lossless):
        a point is evaluated exactly at a step when its stand-cloud distance <= 1.00 (cloud coverage radius <= 0.29 < 1.00 - 0.30,
        the exact distance is never larger than the cloud distance); points with cloud distance - TMAX > 1.00 at t = 0 are dropped
        (d(p + t u) >= d(p) - t). Conservative separation = exact min - 0.15 (aircraft sample radius) - 0.025 (half step). Min >= 0.30.
Controls: L1 world-vertical lift of the ribbed peg: signed overlap > 0 required. L2 the stand moved along the closest-pair normal by
(conservative - 0.20): reads 0.190..0.210 AND the >= 0.30 clause prints FAIL. K-BUMP: 0.30 x 0.30 x 0.50 box planted on the belly at
the closest off-pad belly point not in the old every-eighth sample, protruding 0.50 toward the stand: must FAIL.
usage: g_lift_v3.py RUN --gear DIR --out DIR"""
import sys, json, time
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import cKDTree
import shapely as sh
SRC = Path(__file__).resolve().parent; argv = sys.argv[1:]
def run_part(fn, stop_marker, extra=()):
    s = (SRC / fn).read_text(); i = s.index(stop_marker); i = s.index("\n", i) + 1
    g = {"__name__": "glift_" + fn, "__file__": str(SRC / fn)}; sys.argv = [fn] + argv + list(extra)
    exec(compile(s[:i], str(SRC / fn), "exec"), g); return g
t0 = time.time()
S = run_part("g2_gates_b10_sock.py", "PC, KC = corners(RW)")
W = run_part("g2_gates_b10_world.py", "SC = stand_cloud(SL); T = cKDTree(SC)", ["--tip-min", "18", "--mass-g", "30"])
print("INFO loaded %.0fs: stand cloud %d pts, %d stand layers, gear %s" % (time.time() - t0, len(W["SC"]), len(W["SL"]), W["A"].gear), flush=True)
LINES = []
def log(s): print(s, flush=True); LINES.append(s)
seat_s = W["seat_s"]; dz_s = float(seat_s["dz"]); Rsw = W["Rsw"]
d_s_ax = np.array([0.0, 0.0, 1.0]); d_w_ax = d_s_ax @ Rsw; d_w_v = np.array([0.0, 0.0, 1.0]); d_s_v = d_w_v @ Rsw.T
P0 = S["pose_pts"](S["PC"], S["PITCH"], 0.0, dz_s); KC = S["KC"]; PEG = S["PEG_NR"]
pb = np.array([g.bounds for _, _, g in S["PEGL"]]); PEGALL = dict(minx=pb[:, 0].min(), miny=pb[:, 1].min(), maxx=pb[:, 2].max(), maxy=pb[:, 3].max(), top=S["PEG"]["top"])
t_clear = PEG["top"] - P0[:, 2].min(); T = np.round(np.arange(0.0, t_clear + 2.0 + 1e-9, 0.05), 4); T = np.unique(np.r_[T, t_clear + 2.0]); TMAX = float(T[-1])   # chal-final C01: exact endpoint t = clear + 2.0 included
SIDES = ["front", "rear", "+y", "-y"]
def peg_sweep(d_s, peg): return [(S["peg_gaps"](P0 + t * d_s, KC, peg), t) for t in T]
nr = peg_sweep(d_s_ax, PEG); nrm = min((min(g), t, int(np.argmin(g))) for g, t in nr)
rb = peg_sweep(d_s_ax, PEGALL); seat0 = rb[0][0]
worst = min(((g[k] - seat0[k]), t, k) for g, t in rb for k in range(4) if np.isfinite(g[k]) and np.isfinite(seat0[k]))
ok_nr = nrm[0] >= 0.10; ok_rb = worst[0] >= -0.01
log("GATE G-LIFT-PEG non-rib: %d steps of 0.05 + exact endpoint, to %.4f (clear %.4f + 2.0): min %.3f at t %.2f (%s) -> >= 0.10 -> %s" % (len(T), TMAX, t_clear, nrm[0], nrm[1], SIDES[nrm[2]], "PASS" if ok_nr else "FAIL"))
log("GATE G-LIFT-RIBS: ribbed peg (all %d isolated layers, extremes X %.3f..%.3f Y %.3f..%.3f) seated per side %s; worst step change %+.4f at t %.2f (%s) -> >= -0.01 -> %s" % (
    len(S["PEGL"]), PEGALL["minx"], PEGALL["maxx"], PEGALL["miny"], PEGALL["maxy"], [round(x, 4) for x in seat0], worst[0], worst[1], SIDES[worst[2]], "PASS" if ok_rb else "FAIL"))
# ---------------------------------------------------------------- dense aircraft clouds (body frame)
parts = W["parts"]; AH = W["AH"]; HM = W["HM"]; off_c = np.array([0.0, 0.0, dz_s]) @ Rsw
def dense(paths):
    out = []
    for p in paths:
        m = trimesh.load(p, force="mesh"); n = int(min(400000, max(2000, m.area / 0.01)))
        out.append(np.vstack([m.vertices, trimesh.sample.sample_surface_even(m, n, seed=1)[0]]))
    return np.vstack(out)
CL = {}
for nm, (kind, g, paths) in parts.items():
    if kind == "fixed": CL[nm] = {"stop": dense(paths)}; continue
    xpin = W["W_PIN"] if g == "W" else W["B_PIN"]; ah = AH[nm][0]; tb = dense(paths)
    CL[nm] = {"stop": dense([Path(str(p).replace("__table__", "__hang__")) for p in paths])}
    for al in np.unique(np.r_[np.arange(-7.0, ah + 1.0 + 1e-9, 0.25), ah + 1.0]): CL[nm]["a%+.2f" % al] = W["bogie_rot"](tb, xpin, float(al))
ANG = sorted({k for v in CL.values() for k in v if k != "stop"}, key=lambda k: float(k[1:]))
A_ALLOW = 0.031
from shapely.geometry import Polygon
padP = Polygon(S["B"]["pad"]); import os; BELLY_F = os.environ.get("GL_BELLY", str(S["RUN"] / "belly-dep.npz")); R_BEL = float(os.environ.get("GL_R", "0.15")); R_GEAR = 0.15
bd = np.load(BELLY_F); BXm, BYm = np.meshgrid(bd["GX"], bd["GY"], indexing="ij"); okb = ~np.isnan(bd["zb"])
BELLY = np.c_[BXm[okb], BYm[okb], bd["zb"][okb]]; NGRID = len(BELLY)
if "side" in bd.files: BELLY = np.vstack([BELLY, bd["side"]])
onpad = sh.contains_xy(padP.buffer(0.5), *S["pose_pts"](BELLY, S["PITCH"], 0.0, dz_s)[:, :2].T)
BEL = BELLY[~onpad]; ISGRID = (np.arange(len(BELLY)) < NGRID)[~onpad]
log("INFO belly file %s gsha %s: %d grid + %d side samples; cover radius belly %.3f, gear %.3f, axis half-step 0.025" % (BELLY_F, str(bd["gsha"])[:16], NGRID, len(BELLY) - NGRID, R_BEL, R_GEAR))
log("INFO clouds: gear %d parts, %d pts (stop variant); belly %d off-pad of %d" % (len(CL), sum(len(v["stop"]) for v in CL.values()), len(BEL), len(BELLY)))
SL = W["SL"]; ZT = np.array([z for z, h, p in SL]); HH = np.array([h for z, h, p in SL]); POLY = [p for z, h, p in SL]
for p in POLY: sh.prepare(p)
SC = W["SC"]
def exact(q, shift):
    """signed distance of points q to the deposited stand slabs translated by shift"""
    q = q - shift; best = np.full(len(q), np.inf); zl, zh = q[:, 2].min() - 1.0, q[:, 2].max() + 1.0
    for j in np.nonzero((ZT >= zl) & (ZT - HH <= zh))[0]:
        dz = np.maximum(np.maximum(ZT[j] - HH[j] - q[:, 2], q[:, 2] - ZT[j]), 0.0); k = dz < 1.0
        if not k.any(): continue
        pts = sh.points(q[k, :2]); dxy = sh.distance(POLY[j], pts); d = np.hypot(dxy, dz[k])
        ins = (dxy == 0) & (dz[k] == 0)
        if ins.any():
            pin = pts[ins]; db = sh.distance(POLY[j].boundary, pin); dzi = np.minimum(q[k, 2][ins] - (ZT[j] - HH[j]), ZT[j] - q[k, 2][ins]); d[ins] = -np.minimum(db, dzi)
        best[k] = np.minimum(best[k], d)
    return best

# ---- N12 v4b lossless segment pre-filter (see mk_v4b.py)
from scipy.ndimage import minimum_filter as _minf, maximum_filter as _maxf
FSTAT = [0, 0]
_U = d_w_ax / np.linalg.norm(d_w_ax); _E1 = np.cross(_U, [1.0, 0.0, 0.0]) if abs(_U[0]) < 0.9 else np.cross(_U, [0.0, 1.0, 0.0]); _E1 /= np.linalg.norm(_E1); _E2 = np.cross(_U, _E1)
_CELL, _RR, _KD = 0.5, 1.0, 3
def seg_grid(S_):
    a, b, c = S_ @ _E1, S_ @ _E2, S_ @ _U
    a0, b0 = a.min() - (_KD + 1) * _CELL, b.min() - (_KD + 1) * _CELL
    ia = np.floor((a - a0) / _CELL).astype(int); ib = np.floor((b - b0) / _CELL).astype(int)
    na, nb = ia.max() + _KD + 2, ib.max() + _KD + 2
    cmn = np.full((na, nb), np.inf); cmx = np.full((na, nb), -np.inf)
    np.minimum.at(cmn, (ia, ib), c); np.maximum.at(cmx, (ia, ib), c)
    sz = 2 * _KD + 1
    return a0, b0, _minf(cmn, size=sz, mode="constant", cval=np.inf), _maxf(cmx, size=sz, mode="constant", cval=-np.inf)
def seg_keep(w, G):
    a0, b0, cmn, cmx = G
    ia = np.floor((w @ _E1 - a0) / _CELL).astype(int); ib = np.floor((w @ _E2 - b0) / _CELL).astype(int); c = w @ _U
    inside = (ia >= 0) & (ib >= 0) & (ia < cmn.shape[0]) & (ib < cmn.shape[1])
    k = np.zeros(len(w), bool); ii = np.nonzero(inside)[0]
    k[ii] = (cmx[ia[ii], ib[ii]] >= c[ii] - _RR) & (cmn[ia[ii], ib[ii]] <= c[ii] + TMAX + _RR)
    return k
def sweep(shift=np.zeros(3), extra=None, vars_=None):
    global SC, POLY
    tree = cKDTree(SC + shift); best = (np.inf,); bc = {}
    GRID = seg_grid(SC + shift); _tp = time.time()
    for kpose, th in W["POSES"]:
        print("PROGRESS sweep pose %s start %.0fs filter kept %d/%d" % (kpose, time.time() - _tp, FSTAT[1], FSTAT[0]), flush=True)
        for var in (vars_ or ["stop"] + ANG):
            P, lab = [], []
            for nm, v in CL.items():
                if var in v: P.append(v[var]); lab += [nm] * len(v[var])
            if var == "stop":
                P.append(BEL); lab += ["belly"] * len(BEL)
                if extra is not None: P.append(extra); lab += ["K-BUMP"] * len(extra)
            if not P: continue
            w = W["b2w"](np.vstack(P), HM, th) + off_c; lab = np.array(lab)
            kf = seg_keep(w, GRID); w, lab = w[kf], lab[kf]; FSTAT[0] += len(kf); FSTAT[1] += int(kf.sum())
            if not len(w): continue
            d0 = tree.query(w, workers=-1, distance_upper_bound=TMAX + 1.0 + 0.5)[0]; keep = d0 <= TMAX + 1.0 + 0.5   # lossless: d(p+tu) >= d(p) - t
            w, lab = w[keep], lab[keep]
            if not len(w): continue
            nxt = d0[keep] - 1.0   # N12 v4 lossless skip: the cloud distance is 1-Lipschitz, dc(p + t' u) >= dc(p + t u) - |t' - t|
            for t in T:
                ck = np.nonzero(nxt <= t + 1e-9)[0]
                if not len(ck): continue
                q = w[ck] + t * d_w_ax; dc = tree.query(q, workers=-1)[0]; c = dc <= 1.0
                nxt[ck[~c]] = t + dc[~c] - 1.0
                if not c.any(): continue
                q = q[c]; lc = lab[ck[c]]
                de = exact(q, shift)
                for cl, mk in (("belly", lc == "belly"), ("K-BUMP", lc == "K-BUMP"), ("gear", (lc != "belly") & (lc != "K-BUMP"))):
                    if mk.any():
                        v = float(de[mk].min()); bc[cl] = min(bc.get(cl, np.inf), v)
                m = int(np.argmin(de))
                if de[m] < best[0]:
                    qi = q[m]; best = (float(de[m]), float(t), lc[m], var, kpose, round(th, 3), qi.round(3))
    return best + (bc,)
RCL = {"belly": R_BEL, "K-BUMP": R_BEL, "gear": R_GEAR}
def consv(o): return min(v - RCL[k] - (A_ALLOW if k == "gear" else 0.0) for k, v in o[7].items()) - 0.025
ob = sweep(); cons = consv(ob); ok_o = cons >= 0.30
log("GATE G-LIFT-OTHER: every aircraft point vs the deposited stand slabs over %d poses x {stop (hang STLs) + %d bogie angles %s..%s at 0.25} x %d steps: exact min %.3f (%s, %s, %s pitch %.3f, t %.2f, at %s); conservative %.3f (gear: - 0.15 cover - 0.031 angle - 0.025 t) -> >= 0.30 -> %s" % (
    len(W["POSES"]), len(ANG), ANG[0], ANG[-1], len(T), ob[0], ob[2], ob[3], ob[4], ob[5], ob[1], ob[6].tolist(), cons, "PASS" if ok_o else "FAIL"))
log("INFO G-LIFT-OTHER per class: exact min %s; conservative = min(class min - class cover radius) - 0.025 axis half-step" % {k: round(v, 3) for k, v in ob[7].items()})
ok = ok_nr and ok_rb and ok_o
log("GATE G-LIFT v3 -> %s" % ("PASS" if ok else "FAIL"))
# ---------------------------------------------------------------- controls
_c5 = np.cos(np.radians(5.0)); _s5 = np.sin(np.radians(5.0)); d_s_v = np.array([_s5, 0.0, _c5])   # N12: 5 deg off the peg axis (pitch plane)
l1 = peg_sweep(d_s_v, PEGALL); l1m = min((min(g), t, int(np.argmin(g))) for g, t in l1)
log("CONTROL G-LIFT-L1: 5-deg-off-axis lift (%.2f deg off the axis), ribbed peg: signed min %.3f at t %.2f (%s): signed overlap %s -> %s" % (
    np.degrees(np.arccos(d_s_v[2])), l1m[0], l1m[1], SIDES[l1m[2]], l1m[0] < 0, "FAIL (as required) NEGATIVE CONTROL OK" if l1m[0] < 0 else "NEGATIVE CONTROL BROKEN"))
# closest stand point to the gate's closest aircraft point (in the shifted-back frame) -> normal
tree = cKDTree(SC); _, i = tree.query(ob[6]); n = ob[6] - SC[i]; n = n / np.linalg.norm(n); sft = n * (cons - 0.20)
ob2 = sweep(shift=sft); cons2 = consv(ob2); cl2 = cons2 >= 0.30
log("CONTROL G-LIFT-L2: stand moved %.3f along %s: conservative reads %.3f (target 0.190..0.210: %s) at %s %s; >= 0.30 clause -> %s -> %s" % (
    cons - 0.20, n.round(3).tolist(), cons2, 0.190 <= cons2 <= 0.210, ob2[2], ob2[3], "PASS" if cl2 else "FAIL",
    "NEGATIVE CONTROL OK" if (not cl2 and 0.190 <= cons2 <= 0.210) else "NEGATIVE CONTROL BROKEN"))
# K-BUMP: closest off-pad belly point NOT in the old every-eighth sample
th0 = W["POSES"][0][1]; wb = W["b2w"](BEL, HM, th0) + off_c
db = np.array([min(tree.query(wb + t * d_w_ax, workers=-1)[0][j] for t in T[:1]) for j in range(0)]) if False else tree.query(wb, workers=-1)[0]
old = np.zeros(len(BEL), bool); old[::8] = True; old |= ~ISGRID
j = int(np.argmin(np.where(old, np.inf, db))); c0 = BEL[j]
g = np.stack(np.meshgrid(np.linspace(-0.15, 0.15, 7), np.linspace(-0.15, 0.15, 7), np.linspace(-0.50, 0.0, 11), indexing="ij"), -1).reshape(-1, 3)
sk = (np.abs(np.abs(g[:, 0]) - 0.15) < 1e-9) | (np.abs(np.abs(g[:, 1]) - 0.15) < 1e-9) | (np.abs(g[:, 2] + 0.50) < 1e-9)
BUMP = c0 + g[sk]
ob3 = sweep(extra=BUMP); cons3 = consv(ob3); cl3 = cons3 >= 0.30
log("CONTROL G-LIFT-K-BUMP: 0.30 x 0.30 x 0.50 bump at belly %s (index %d, not in the every-eighth sample; belly-stand cloud distance at seat %.3f): conservative %.3f at %s %s t %.2f -> %s -> %s" % (
    c0.round(3).tolist(), j, db[j], cons3, ob3[2], ob3[3], ob3[1], "PASS" if cl3 else "FAIL", "NEGATIVE CONTROL OK" if not cl3 else "NEGATIVE CONTROL BROKEN"))
# K-NECK (chal C01): bump on the deposited stand at the closest gear point among the IN-BETWEEN angles (not -7, stop, stop+1)
ends = {ANG[0], ANG[-1]}
mid = [a for a in ANG if a not in ends]
tree0 = cKDTree(SC); bestm = (np.inf,)
from scipy.ndimage import maximum_filter as _mxf
_VX0 = SC.min(0) - 8.0; _vi = np.floor((SC - _VX0) / 1.0).astype(int); _VOX = np.zeros(tuple(_vi.max(0) + 9), bool); _VOX[_vi[:, 0], _vi[:, 1], _vi[:, 2]] = True
_VOX = _mxf(_VOX, size=13, mode="constant", cval=False); _KN = [0, 0]
for kpose, th in W["POSES"]:
    for var in mid:
        for nm, v in CL.items():
            if var not in v: continue
            w = W["b2w"](v[var], HM, th) + off_c
            vi = np.floor((w - _VX0) / 1.0).astype(int); okv = np.all((vi >= 0) & (vi < np.array(_VOX.shape)), axis=1)
            okv[okv] = _VOX[vi[okv, 0], vi[okv, 1], vi[okv, 2]]; w = w[okv]; _KN[0] += len(okv); _KN[1] += len(w)
            if not len(w): continue
            d, i = tree0.query(w, workers=-1, distance_upper_bound=5.0)
            k = int(np.argmin(d))
            if d[k] < bestm[0]: bestm = (float(d[k]), nm, var, kpose, w[k].copy(), SC[i[k]].copy())
assert np.isfinite(bestm[0]), "K-NECK search bound 5.0 found nothing"; print("INFO K-NECK search done: voxel filter kept %d/%d gear points" % (_KN[1], _KN[0]), flush=True)
dmin, nmb, varb, kpb, qa, qs = bestm
nb = (qa - qs) / np.linalg.norm(qa - qs); hgt = dmin - 0.05   # bump reaches to 0.05 of that gear point (exact read < 0.30 by construction)
from shapely.geometry import Point as _Pt
POLY0, SC0 = list(POLY), SC
bz0, bz1 = min(qs[2], qs[2] + nb[2] * hgt) - 0.6, max(qs[2], qs[2] + nb[2] * hgt) + 0.6
bump_xy = sh.union_all([_Pt(*(qs[:2] + nb[:2] * f * hgt)).buffer(0.6) for f in np.linspace(0, 1, 9)])
for jj in np.nonzero((ZT >= bz0) & (ZT <= bz1))[0]: POLY[jj] = POLY[jj].union(bump_xy); sh.prepare(POLY[jj])
c_b = sh.get_coordinates(sh.segmentize(bump_xy.boundary, 0.1)); zz_b = ZT[(ZT >= bz0) & (ZT <= bz1)]
SC = np.vstack([SC0] + [np.c_[c_b, np.full(len(c_b), z_)] for z_ in zz_b])
end3 = sweep(vars_=["stop", ANG[0], ANG[-1]]); c3e = consv(end3)
ob4 = sweep(); cons4 = consv(ob4); cl4 = cons4 >= 0.30
POLY[:] = POLY0; SC = SC0
log("CONTROL G-LIFT-K-NECK: stand-neck bump (r 0.6 column, %.3f toward the gear, layers z %.2f..%.2f) at %s toward %s %s (pose %s; closest in-between angle, seat distance %.3f): endpoints-only reader {stop, %s, %s} conservative %.3f (%s, INFO); full angle reader conservative %.3f at %s %s t %.2f -> %s -> %s" % (
    hgt, bz0, bz1, qs.round(3).tolist(), nmb, varb, kpb, dmin, ANG[0], ANG[-1], c3e, "PASS" if c3e >= 0.30 else "FAIL", cons4, ob4[2], ob4[3], ob4[1], "PASS" if cl4 else "FAIL", "NEGATIVE CONTROL OK" if not cl4 else "NEGATIVE CONTROL BROKEN"))
out = Path(W["OUT"]); (out / "gate-lines-glift-v4d.txt").write_text("\n".join(LINES) + "\n")
print("EXIT", 0 if ok else 1)
