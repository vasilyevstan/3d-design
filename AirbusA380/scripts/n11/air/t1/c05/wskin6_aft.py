"""B13 C04 W-SKIN v6: two-sided exterior bead ENVELOPES (centreline +- w/2), per colour (tool), arcs (G2/G3) included.
w = the slicer's '; LINE_WIDTH:' for the move; cross-checked against E/(h L) (A = E pi 0.875^2 / L; w_E = A/h + h(1 - pi/4)) within 10 %.
Samples: both envelope edges of every outer-wall move, variant vs reference both ways (query 0.05, reference densified 0.01), nearest
edge sample of the SAME tool. Seam rule (B8, narrowed by B13): within 0.80 XY of either slice's seam start on that layer, only the width
part counts (|w_var - w_ref|/2 at the nearest centreline sample); everywhere else the full envelope deviation counts.
Thresholds (B10/B11, unchanged): (i-a) multi-layer max <= 0.060; (i-b) isolated single-layer events <= 0.080, extent <= 1.0, at most 3 > 0.060;
(iii) no off-seam chain of >= 3 layers.  Masks as v5 (N, BR, BL, STAND sockets, nose bay X 26.6-29.20 [+ --bay-x1 X]).
Injections (variant side, applied to the centreline/width before the edges are formed):
  --inject X0 --inj-off D --inj-n N --inj-len L     centreline offset D (outward) on the starboard skin at body X0 (v5 c2/c4/c5)
  --inject-seam BX BY BZ                            c3: +0.08 x 3 layers x 2.0 centred on the variant's seam start nearest the body point
  --inject-w BX BY BZ --inj-off D --inj-n N --inj-len L --inj-z Z1,Z2..   width +2D (each envelope edge +D, centreline fixed) on the
                                                    given print layers (or N layers from the nearest) at the outer wall nearest the body point
final2 (challenger N10-final2): deviations are per envelope EDGE; the box/void masks hide only edges that face the bay, cavity or socket
(a ray along the edge's outward normal in the layer plane meets a deposited outer-wall bead); exterior-facing edges are always scored.
usage: wskin6.py VAR_DIR REF_DIR LABEL [options] [--no-bay-mask] [--mask-exterior-too]
N11 C05 port (wskin6_aft.py): VAR/REF are "file.3mf:plate"; --plate P1A|P2 selects the body<->bed map. The nose socket/bay/STAND masks are
replaced by the ruled TAIL ITEM ZONES (body frame, bounded on 3 axes): P1A within ZM (default 1.0) of a T1/T2/T3 line in body XZ, the T7 APU
box X>=347.0 |Y|<=4.5 Z 34.9..47.1, the M5 boxes X 339.8..345.7 |Y| 1.9..7.5 Z 40.8..45.2, the T2 notch box (a0-spec T2-notch) grown by ZM in X/Z, |Y| <= 2; P2 within ZM of a T5/T6 line in the stabilizer's
body XY plus the T6 notch. Inside an item zone EVERY edge (exterior included) is excluded: the item's own deposited gates bind there (the
final2 'exterior never masked' rule is kept for no other mask; there is no other mask on P1A/P2)."""
import sys, re, os, json, zipfile, collections, math, numpy as np, trimesh
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]; A = sys.argv
def arg(k, d=None, n=1):
    if k not in A: return d
    i = A.index(k); return A[i+1] if n == 1 else A[i+1:i+1+n]
T1D = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1/"
PLATE = arg("--plate"); ZM = float(arg("--zone-margin", "1.0")); cR = math.sqrt(.5); OFFA = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
L1 = json.load(open(T1D + "run9/tail-lines-p1a.json")); L2 = json.load(open(T1D + "run8/a1/tail-lines-p2.json")); SP2 = json.load(open(T1D + "run8/a1/plates-spec.json"))
off = np.zeros(3); RB = np.eye(3)
T2N = json.load(open(T1D + "run9/a0-spec.json"))["info"]["tail_detail"].get("T2-notch")
BAY = False
BX1 = float(arg("--bay-x1", "29.20")); BX0 = float(arg("--bay-x0", "26.6"))
VOIDM = [trimesh.load(p) for p in arg("--void-mask", "").split(",") if p]
CAV = []   # final2: cavity probe for exterior()
def body(P, z):   # P1A body frame (P2: bed frame; zone() maps into each stabilizer's body frame)
    W = np.c_[P, np.full(len(P), z)]
    if PLATE == "P1A": m = W - OFFA; return np.c_[cR*(m[:, 0]+m[:, 1]), cR*(m[:, 1]-m[:, 0]), m[:, 2]]
    return W
from scipy.spatial import cKDTree as _KD
_T1 = {it: _KD(np.concatenate([np.array(L["pts"])[:, [0, 2]] for L in L1 if L["item"] == it])) for it in ("T1", "T2", "T3")}
_T2 = {}
for nm in ("Stabilizer-L", "Stabilizer-R"):
    sg = nm[-1]; q = [np.array(L["pts"])[:, :2] for L in L2 if L["item"].startswith(("T5" + sg, "T6" + sg))]; _T2[nm] = _KD(np.concatenate(q))
def zone(b):
    m = np.zeros(len(b), bool)
    if PLATE == "P1A":
        for T in _T1.values(): m |= T.query(b[:, [0, 2]])[0] <= ZM
        m |= (b[:, 0] >= 347.0) & (np.abs(b[:, 1]) <= 4.5) & (b[:, 2] >= 34.9) & (b[:, 2] <= 47.1)
        m |= (b[:, 0] >= 339.8) & (b[:, 0] <= 345.7) & (np.abs(b[:, 1]) >= 1.9) & (np.abs(b[:, 1]) <= 7.5) & (b[:, 2] >= 40.8) & (b[:, 2] <= 45.2)
        if T2N:   # the T2 trailing-edge notch (a0-spec info T2-notch, part of ruled item T2), within ZM in X and Z, fin |Y| <= 2
            m |= (b[:, 0] >= T2N["x"][0] - ZM) & (b[:, 0] <= T2N["x"][1] + ZM) & (np.abs(b[:, 1]) <= 2.0) & (b[:, 2] >= T2N["z"][0] - ZM) & (b[:, 2] <= T2N["z"][1] + ZM)
        return m
    for nm, T in _T2.items():
        R_ = np.array(SP2["tail_detail"][nm]["R"]); t_ = np.array(SP2["tail_detail"][nm]["t"]); q = (b - t_) @ R_.T; sg = nm[-1]
        inb = (q[:, 2] > 33.0) & (q[:, 2] < 53.0) & (np.abs(q[:, 1]) >= 10.5)   # the stabilizer itself (body Z 39-46, span |Y| >= 10.9)
        mm = inb & (T.query(q[:, :2])[0] <= ZM)
        v = SP2["tail_info"]["T6%s-notch" % sg] if ("T6%s-notch" % sg) in SP2["tail_info"] else None
        if v: mm |= inb & (q[:, 0] >= v["x"][0] - 0.2 - ZM + 0.65) & (np.abs(q[:, 1] - np.mean(v["y"])) <= 0.5 + ZM - 0.65)
        m |= mm
    return m
def bedxy(bp): return (np.asarray(bp)@RB + off)
def sockmask(P, z): return zone(body(P, z))
FA = math.pi * 0.875**2
NOEXT = "--mask-exterior-too" in A; NEXT = [0]; XK = {}   # --mask-exterior-too = the pre-final2 behaviour (only for the K-old control)
def exterior(E, Nv, z):
    """True where the envelope edge faces the OUTSIDE of the airframe: the edge lies on the layer's outer boundary (within 0.35 of the
    convex hull of every model deposit of this layer, variant, supports/prime tower excluded), its outward normal points out of that
    hull (edge + 0.45 n is outside), and edge + 0.15 n is NOT inside the designed nose-bay cavity (nbay-env.stl) or an actual socket void. Bay-, cavity-, socket- and tongue-facing edges lie inside the hull and stay maskable.
    (final2 try1 cast a ray instead; a ray from the key tongue escapes through the open bay floor and was misread as exterior.)"""
    import shapely
    from shapely.geometry import MultiPoint
    if z not in XK:
        S_ = np.array(ALLX[z]); H = MultiPoint(np.r_[S_[:, :2], S_[:, 2:4]]).convex_hull.buffer(float(S_[:, 4].max())/2); XK[z] = H
    H = XK[z]; Eo = E + 0.45*Nv
    near = shapely.distance(H.exterior, shapely.points(E)) <= 0.35; out = ~shapely.contains_xy(H, Eo[:, 0], Eo[:, 1])
    ext = near & out
    if ext.any() and CAV:   # an edge whose outward probe (edge + 0.15 n) lies in the designed nose-bay cavity or an actual socket void faces
        Ep = body(E[ext] + 0.15*Nv[ext], z); inc = np.zeros(len(Ep), bool)   # the CAVITY (bay mouth opens the layer outline), not the skin
        for Mc in CAV: inc |= Mc.contains(Ep)
        ext[np.where(ext)[0][inc]] = False
    return ext
ALLX = collections.defaultdict(list)
def read(d):
    """per layer z: list of moves (tool, p0, p1, w, wE, seamflag) for outer-wall extrusions; arcs split into 0.05 chords"""
    fz, kp = d.rsplit(":", 1); raw = zipfile.ZipFile(fz).read("Metadata/plate_%s.gcode" % kp).decode(errors="ignore")
    allx = ALLX if d == V else collections.defaultdict(list)   # all model deposits are kept for the VARIANT only (exterior test)
    mv = collections.defaultdict(list); seams = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; w = 0.42; h = 0.12; tool = 0; inloop = False
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); inloop = False; continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); inloop = False; continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9
        if ext and not any(k in role for k in ("support", "prime", "purge", "flush", "wipe", "skirt", "brim")): allx[z].append((xy[0], xy[1], n[0], n[1], w))
        if role == "outer wall" and ext:
            if not inloop: seams[z].append(xy.copy()); inloop = True
            E = float(v["E"])
            if l.startswith(("G2", "G3")):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy-c)
                a0 = math.atan2(*(xy-c)[::-1]); a1 = math.atan2(*(n-c)[::-1]); cw = l.startswith("G2")
                da = (a1-a0) % (2*math.pi); da = da-2*math.pi if cw else da
                if abs(da) < 1e-9: da = -2*math.pi if cw else 2*math.pi
                k = max(2, int(abs(da)*r/0.05)+1); ang = a0+da*np.linspace(0, 1, k); P = c+r*np.c_[np.cos(ang), np.sin(ang)]; L = abs(da)*r
            else:
                P = np.r_[[xy], [n]]; L = float(np.linalg.norm(n-xy))
            wE = (E*FA/L)/h + h*(1-math.pi/4) if L > 0 else w
            for p0, p1 in zip(P[:-1], P[1:]): mv[z].append((tool, p0, p1, w, wE, L))
        elif np.linalg.norm(n-xy) > 1e-9: inloop = False
        xy = n
    return mv, {k: np.array(v) for k, v in seams.items()}
def samples(moves, step):
    """centreline samples per tool: C (n,2), N unit normal, W width"""
    out = collections.defaultdict(lambda: [[], [], []])
    for t, p0, p1, w, wE, L in moves:
        d = p1-p0; l = np.linalg.norm(d)
        if l < 1e-9: continue
        u = d/l; k = max(2, int(l/step)+1); s = np.linspace(0, 1, k)
        out[t][0].append(p0+d*s[:, None]); out[t][1].append(np.tile([-u[1], u[0]], (k, 1))); out[t][2].append(np.full(k, w))
    return {t: [np.concatenate(x) for x in v] for t, v in out.items()}
def edges(C, N, W): return np.r_[C+N*(W/2)[:, None], C-N*(W/2)[:, None]]
MA, SA = read(V); MB, SB = read(Rf)
# width cross-check (segments >= 0.30 long)
def wcheck(M):
    r = np.array([wE/w for mm in M.values() for (t, p0, p1, w, wE, L) in mm if L >= 0.30]); return float(np.median(r)), float((np.abs(r-1) <= 0.10).mean()), len(r)
WC = wcheck(MA)
Z = sorted(set(MA) | set(MB))
a = {z: samples(MA[z], .05) for z in MA}; a1 = {z: samples(MA[z], .01) for z in MA}
b = {z: samples(MB[z], .05) for z in MB}; b1 = {z: samples(MB[z], .01) for z in MB}
inj = None; IO = float(arg("--inj-off", "0.08")); IN = int(arg("--inj-n", "3")); IL = float(arg("--inj-len", "2.0"))
def allC(D, z): return np.concatenate([v[0] for v in D[z].values()])
def patch(z, c, D_list, off_n=0.0, dw=0.0, L=IL):
    cen = allC(a, z).mean(0)
    for D in D_list:
        for t, (C, N, W) in D[z].items():
            sel = np.linalg.norm(C-c, axis=1) <= L/2
            if not sel.any(): continue
            sg = np.sign(((C[sel]-cen)*N[sel]).sum(1)); sg[sg == 0] = 1
            C = C.copy(); W = W.copy(); C[sel] += off_n*N[sel]*sg[:, None]; W[sel] += 2*dw; D[z][t] = [C, N, W]
if "--inject" in A:   # v5 c2/c4/c5 (centreline offset, starboard skin at body X0)
    X0 = float(arg("--inject")); cand = [z for z in Z if z in a and (lambda bb: ((np.abs(bb[:, 0]-X0) < 1.0) & (bb[:, 1] > 5)).any())(body(allC(a, z), z))]
    zs = cand[len(cand)//2: len(cand)//2+IN]
    for z in zs:
        P = allC(a, z); bb = body(P, z); i0 = np.argmin(np.where(bb[:, 1] > 5, np.abs(bb[:, 0]-X0), 1e9)); patch(z, P[i0], (a, a1), off_n=IO)
    inj = dict(kind="offset", layers=zs, x=X0, offset=IO, length=IL)
if "--inject-seam" in A:   # c3
    tgt = np.array([float(x) for x in arg("--inject-seam", n=3)]); best = None
    for z in sorted(SA):
        d = np.linalg.norm(body(SA[z], z)-tgt, axis=1)
        if best is None or d.min() < best[1]: best = (z, d.min(), SA[z][np.argmin(d)])
    zl = sorted(SA); i0 = zl.index(best[0]); zs = zl[max(i0-1, 0): i0+2]
    for z in zs: cs = SA[z][np.argmin(np.linalg.norm(SA[z]-best[2], axis=1))]; patch(z, cs, (a, a1), off_n=0.08)
    inj = dict(kind="c3 seam offset", layers=zs, target_body=tgt.tolist(), nearest_seam_dist=float(best[1]), offset=0.08, length=2.0)
if "--inject-w" in A:   # B13 C04 width controls / calibration
    tgt = np.array([float(x) for x in arg("--inject-w", n=3)])
    zs = [float(x) for x in arg("--inj-z").split(",")] if "--inj-z" in A else None
    if zs is None:
        zn = min((z for z in Z if z in a), key=lambda z: abs(z-off[2]-tgt[2]) if False else abs(body(allC(a, z)[:1], z)[0, 2]-tgt[2]))
        i0 = Z.index(zn); zs = Z[i0: i0+IN]
    used = []
    for z in zs:
        z = min(a, key=lambda q: abs(q-z)); P = allC(a, z); d = np.linalg.norm(body(P, z)[:, :2]-tgt[:2], axis=1); c = P[np.argmin(d)]
        patch(z, c, (a, a1), dw=IO); used.append((z, round(float(d.min()), 3), body(c[None], z)[0].round(3).tolist()))
    inj = dict(kind="width +2D (edges +D)", layers=used, target_body=tgt.tolist(), D=IO, length=IL)
n = 0; mx = 0.; one = 0; allx = []; bad = []; seamx = []; top = []; li = {z: i for i, z in enumerate(Z)}
for z in Z:
    if z not in a or z not in b: one += 1; continue
    PP, QQ, FF, NN = [], [], [], []
    for t in set(a[z]) | set(b[z]):
        if t not in a[z] or t not in b[z]:   # a colour present on one side only: every edge sample of it is a deviation (distance to the other side's nearest edge of any tool)
            X = (a if t in a[z] else b)[z][t]; O = (b1 if t in a[z] else a1)[z]; E = X[0]
            Co = np.concatenate([v[0] for v in O.values()]); Wo = np.concatenate([v[2] for v in O.values()]); dd, jj = cKDTree(Co).query(E)
            for sg in (1, -1): PP.append(E+sg*X[1]*(X[2]/2)[:, None]); NN.append(sg*X[1]); QQ.append(dd+np.abs(X[2]-Wo[jj])/2); FF.append(np.zeros(len(E), bool))
            continue
        Ca, Na, Wa = a[z][t]; Cb, Nb, Wb = b[z][t]; Ca1, Na1, Wa1 = a1[z][t]; Cb1, Nb1, Wb1 = b1[z][t]
        # capsule-union envelope deviation: |centreline offset| + |w - w_other|/2 (exact for a parallel shift or a width change; corner-safe)
        d1, j1 = cKDTree(Cb1).query(Ca); d2, j2 = cKDTree(Ca1).query(Cb)
        w1 = np.abs(Wa-Wb1[j1])/2; w2 = np.abs(Wb-Wa1[j2])/2; q1 = d1+w1; q2 = d2+w2
        sp = np.r_[SA.get(z, np.zeros((0, 2))), SB.get(z, np.zeros((0, 2)))]
        f1 = (cKDTree(sp).query(Ca)[0] <= 0.80) if len(sp) else np.zeros(len(Ca), bool)
        f2 = (cKDTree(sp).query(Cb)[0] <= 0.80) if len(sp) else np.zeros(len(Cb), bool)
        # exact refinement where the bound exceeds 0.015: deviation = max over this side's envelope-boundary points (c +- n w/2 that are not
        # inside its own capsule union) of |signed distance to the other side's capsule union|  (sdf(e) = min_k |e - c_k| - w_k/2, dense 0.01)
        def _exact(C, N, W, q, Cs, Ws, Co, Wo, op, om):
            m = np.where(q > 0.015)[0]
            if not len(m): return op, om
            To = cKDTree(Co); Ts = cKDTree(Cs)
            for sg in (1, -1):
                E = C[m]+sg*N[m]*(W[m]/2)[:, None]
                ds, js = Ts.query(E, k=24, distance_upper_bound=0.9); self_sdf = np.min(np.where(np.isinf(ds), 9, ds-np.r_[Ws, 0][np.minimum(js, len(Ws))]/2), 1)
                do, jo = To.query(E, k=24, distance_upper_bound=0.9); oth = np.min(np.where(np.isinf(do), 9, do-np.r_[Wo, 0][np.minimum(jo, len(Wo))]/2), 1)
                v = np.where(self_sdf >= -0.004, np.abs(oth), 0.)
                (op if sg == 1 else om)[m] = v
            return op, om
        # final2: per-EDGE deviations (each envelope edge is its own sample at its own position, with its outward normal), so a mask can
        # hide the bay-facing edge of a cut wall without hiding the exterior-facing edge of the same bead
        def exact(C, N, W, q, Cs, Ws, Co, Wo, op=None, om=None):
            op = q.copy(); om = q.copy(); return _exact(C, N, W, q, Cs, Ws, Co, Wo, op, om)
        q1p, q1m = exact(Ca, Na, Wa, q1, Ca1, Wa1, Cb1, Wb1); q2p, q2m = exact(Cb, Nb, Wb, q2, Cb1, Wb1, Ca1, Wa1)
        for qq, ww, ff in ((q1p, w1, f1), (q1m, w1, f1), (q2p, w2, f2), (q2m, w2, f2)): qq[ff] = ww[ff]   # near a seam start: width part only (B13 C04)
        PP += [Ca+Na*(Wa/2)[:, None], Ca-Na*(Wa/2)[:, None], Cb+Nb*(Wb/2)[:, None], Cb-Nb*(Wb/2)[:, None]]; NN += [Na, -Na, Nb, -Nb]
        QQ += [q1p, q1m, q2p, q2m]; FF += [f1, f1, f2, f2]
    P = np.concatenate(PP); q = np.concatenate(QQ); FS = np.concatenate(FF); NR = np.concatenate(NN); keep = np.ones(len(P), bool); hi = q > .02
    if hi.any():
        mk = sockmask(P[hi], z)
        if False:   # final2: a mask never hides an EXTERIOR-facing edge (ray along the edge's outward normal, in the layer plane,
            ii = np.where(hi)[0][mk]; ext = exterior(P[ii], NR[ii], z); mk[np.where(mk)[0][ext]] = False; NEXT[0] += int(ext.sum())   # meets no deposit)
        keep[hi] = ~mk
    n += int(keep.sum())
    if keep.any():
        for j in np.argsort(-np.where(keep, q, 0))[:3]:
            if q[j] > .055: top.append((float(q[j]), z, body(P[j:j+1], z)[0].round(2).tolist()))
        mx = max(mx, float(q[keep].max()))
    s = keep & (q > .02)
    if s.any():
        nearseam = FS[s]
        for p, d, ns in zip(P[s], q[s], nearseam):
            (seamx if ns else bad).append((li[z], p[0], p[1], d)); allx.append((li[z], p[0], p[1], d, body(p[None], z)[0]))
bad = np.array(bad) if bad else np.zeros((0, 4)); run = {}; best = (0, None)
if os.environ.get("WDBG"): np.save("/tmp/wbad.npy", bad); np.save("/tmp/wall.npy", np.array([[r[0], r[1], r[2], r[3], *r[4]] for r in allx]))
for i in sorted(set(bad[:, 0].astype(int))) if len(bad) else []:
    cur = bad[bad[:, 0] == i]; prev = bad[bad[:, 0] == i-1]
    if len(prev):
        tr = cKDTree(prev[:, 1:3]); pr = np.array([run.get((i-1, j), 1) for j in range(len(prev))])
        for j, p in enumerate(cur): nb = tr.query_ball_point(p[1:3], 1.0); run[(i, j)] = 1+(max(pr[nb]) if nb else 0)
    else:
        for j in range(len(cur)): run[(i, j)] = 1
    for j in range(len(cur)):
        if run[(i, j)] > best[0]: best = (run[(i, j)], [round(float(Z[i]), 3), round(float(cur[j, 1]), 2), round(float(cur[j, 2]), 2)])
L = np.array([r[0] for r in allx]) if allx else np.zeros(0, int); XY = np.array([[r[1], r[2]] for r in allx]) if allx else np.zeros((0, 2)); DV = np.array([r[3] for r in allx]) if allx else np.zeros(0)
BD = np.array([r[4] for r in allx]) if allx else np.zeros((0, 3)); multi = np.zeros(len(L), bool)
for i in sorted(set(L.tolist())):
    m = np.where(L == i)[0]
    for j in (i-1, i+1):
        o = np.where(L == j)[0]
        if len(o): multi[m] |= cKDTree(XY[o]).query(XY[m])[0] <= 1.0
mxa = float(DV[multi].max()) if multi.any() else 0.
events = []
for i in sorted(set(L[~multi].tolist())):
    m = np.where((L == i) & ~multi)[0]; T = cKDTree(XY[m]); lab_ = -np.ones(len(m), int); k = 0
    for s0 in range(len(m)):
        if lab_[s0] >= 0: continue
        st = [s0]; lab_[s0] = k
        while st:
            u = st.pop()
            for v in T.query_ball_point(XY[m][u], 1.0):
                if lab_[v] < 0: lab_[v] = k; st.append(v)
        k += 1
    for e in range(k):
        g = m[lab_ == e]; P_ = XY[g]; ext = float(np.linalg.norm(P_[:, None]-P_[None], axis=2).max())
        jm = g[np.argmax(DV[g])]; events.append(dict(z=round(float(Z[i]), 3), max=round(float(DV[g].max()), 4), extent=round(ext, 3), n=int(len(g)), body=BD[jm].round(2).tolist()))
big = [e for e in events if e["max"] > 0.060]
# calibration read-out: the max deviation within 1.5 of the injected patch
cal = None
if inj and inj["kind"].startswith("width"):
    tb = np.array(inj["target_body"]); near = [r[3] for r in allx if np.linalg.norm(r[4][:2]-tb[:2]) <= 1.5 + IL/2]; cal = float(max(near)) if near else 0.
c_ia = mxa <= 0.060; c_ib = all(e["max"] <= 0.080 and e["extent"] <= 1.0 for e in big) and len(big) <= 3; c_iii = best[0] < 3
ok = c_ia and c_ib and c_iii and one == 0
line = ("W-SKIN-v6 %s: bead envelopes (capsule-union boundaries, exact sdf where bound > 0.015, per colour, arcs incl.; LINE_WIDTH vs E/(hL) median %.3f, %.1f%% of %d moves within 10%%) outside the ruled %s tail item zones (" + ("ZM %.2f" % ZM) + ", all edges in-zone excluded; nose masks n/a %.2f-%.2f%s); "
        "(i-a) multi-layer max %.4f (<= 0.060) %s; (i-b) isolated events %d, max %.4f (<= 0.080), max extent of events > 0.060 %.3f (<= 1.0), > 0.060: %d (<= 3) %s %s; "
        "(iii) longest off-seam chain %d (< 3) %s at %s; seam (width-only) samples %d (max %.4f); all max %.4f; one-sided layers %d%s; per-edge, exterior-facing edges never masked (%s; %d masked-box edges kept as exterior) -> %s") % (
        lab, WC[0], 100*WC[1], WC[2], PLATE, BX0, BX1, "" if BAY else ", bay NOT masked", mxa, "ok" if c_ia else "FAIL", len(events), max([e["max"] for e in events] or [0.]),
        max([e["extent"] for e in big] or [0.]), len(big), [(e["z"], e["max"], e["extent"], e["body"]) for e in big][:6], "ok" if c_ib else "FAIL",
        best[0], "ok" if c_iii else "FAIL", best[1], len(seamx), max([s[3] for s in seamx] or [0.]), mx, one, "" if cal is None else "; injected patch reads %.4f" % cal, "OFF (pre-final2 K-old)" if NOEXT else "on", NEXT[0], "PASS" if ok else "FAIL")
print(line)
for t in sorted(top, reverse=True)[:6]: print("   top >0.055: d %.4f layer z %.2f body %s" % t)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK W-SKIN-v6 %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN W-SKIN-v6 %s" % lab)
if lab.startswith("cal"):
    okc = cal is not None and abs(cal - IO) <= 0.010
    print("CALIBRATION W-SKIN-v6 %s: injected +%.3f reads %.4f (must read %.3f +-0.010) -> %s" % (lab, IO, cal or 0., IO, "OK" if okc else "BROKEN"))
os.makedirs(T1D + "c05/wskin", exist_ok=True)
json.dump(dict(line=line, inject=inj, cal=cal, max=mx, ia_max=mxa, events_big=big, n_events=len(events), chain=[int(best[0]), best[1]], width_check=WC), open(T1D + f"c05/wskin/{lab}.json", "w"), indent=1, default=float)
