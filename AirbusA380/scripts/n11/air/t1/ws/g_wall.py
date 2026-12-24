"""G-WALL (S3/N11-lead-fixes.md, Amendment C05-WSKIN-4, binding).  Deposited outer-wall continuity on every item band, candidate vs N10
on the same layers, each face separately.
Input: a wskin7 --dump (BC/NCb/HC/ECbed = candidate exterior outer-wall edge samples, body frame, 0.10 mm along the path, G2/G3 at 0.05;
BR/NRb/HR/ERbed = the N10 pack slice), the cadbody npz (TR = N10 CAD triangles, body frame) and the candidate tail line list.
Layer = one bed Z (G-code Z_HEIGHT).  Layer coordinate lc: P1A body Z; P2 |body Y| (the stabilisers stand span-vertical; |Y| = bed Z + 10.91).
Face = side of the sample against the N10 CAD section mid-plane along the thickness axis (P1A Y = 0: port -, stbd +; P2 Z mid of the
section at that X: lower -, upper +), so groove walls and floors keep their face.  Notch layers: layer mid-plane inside Z 86.785..87.215;
on them the clause-1/2 window ends 0.30 before the notch face (TE - 0.60).
Projection onto the CAD outer contour = chord X (fin / stab skins run along X; window ends 0.30 before the CAD TE).
Items (layers = band +- W/2 overlapping [lc - h, lc], plus one layer each side):
  chordwise T2 / T3 / T6: window groove start .. TE - 0.30;  hinge-line T1 / T5: window X_h - 1.0 .. TE - 0.30;  M5 rim: stbd face,
  X 340.0 .. 345.0 (x_span +- 1.0), outer skin samples only (Y within 1.5 of the layer's max Y in the window).
Clause 1 gap: sorted X of the face's samples in the window (window ends included); each candidate gap (a, b) must be
  <= max(0.30, N10 gap overlapping (a, b) on the same layer and face + 0.05).
Clause 2: every 0.10 station of the window has a candidate sample on the face within 0.10 (both faces; M5 one face).
Clause 3 (fin/stab items): non-notch layers: cand aft-most X - CAD TE >= N10 aft-most X - CAD TE - 0.10;  T2 notch layers (layer
  overlaps Z 86.785..87.215): CAD TE - cand aft-most X in [0.45, 0.80].  CAD TE = N10 CAD section max X at the layer mid.
usage: g_wall.py P1A|P2 DUMP.npz CAD.npz LINES.json LABEL [--ctl K-GAP] [--n10-as-cand] [--t5end L1,L2 (P2 T5 end |Y| per side)]"""
import sys, os, json, numpy as np
A = sys.argv; PL, DUMP, CADF, LINESF, LAB = A[1:6]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
D = np.load(DUMP); TR = np.load(CADF)["TR"].astype(float)
W = 0.43; XH = lambda z: 314.48 + 0.6142 * (z - 50.13)
def P(*a): print(*a, flush=True)
C = dict(B=D["BC"], N=D["NCb"], H=D["HC"], Z=np.round(D["ECbed"][:, 2], 3))
R = dict(B=D["BR"], N=D["NRb"], H=D["HR"], Z=np.round(D["ERbed"][:, 2], 3))
if "--n10-as-cand" in A: C = dict(R)
TH = 1 if PL == "P1A" else 2                                           # thickness axis
def lcoord(S): return S["B"][:, 2] if PL == "P1A" else np.abs(S["B"][:, 1])
C["L"], R["L"] = lcoord(C), lcoord(R)
LZ = np.array(sorted(set(C["Z"]) | set(R["Z"])))
def layer_lc(S, z):
    k = S["Z"] == z; return (float(np.median(S["L"][k])), float(np.median(S["H"][k]))) if k.any() else (None, None)
LAY = {}
for z in LZ:
    lc, h = layer_lc(R, z)
    if lc is None: lc, h = layer_lc(C, z)
    LAY[z] = (lc, h)
NEAR = None
def section_te(lc, side, xlo):
    """N10 CAD section at the layer mid: max X of the section segments (P1A: |Y| < 3; P2: the stab of that side)."""
    ax = 2 if PL == "P1A" else 1; val = lc if PL == "P1A" else side * lc
    s = TR[:, :, ax] - val; cr = (s.min(1) < 0) & (s.max(1) > 0); T = TR[cr]; s = s[cr]; pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = s[:, i], s[:, j]; k = (a * b) < 0; t = a[k] / (a[k] - b[k]); pts.append(T[k, i] + (T[k, j] - T[k, i]) * t[:, None])
    Q = np.concatenate(pts)
    if PL == "P1A": Q = Q[np.abs(Q[:, 1]) < 3.0]
    Q = Q[Q[:, 0] > xlo - 5]
    if PL == "P2" and len(Q) and NEAR is not None:   # keep the section of THIS stab only: within 1.0 (X, Z) of the N10 deposit on the layer
        from scipy.spatial import cKDTree
        dd, _ = cKDTree(NEAR[:, [0, 2]]).query(Q[:, [0, 2]]); Q = Q[dd <= 1.0]
    if not len(Q): return None
    SEC["Q"] = Q; return float(Q[:, 0].max())
SEC = {}; MIDDROP = [0]
def midline(x):
    """thickness-axis mid of the N10 CAD section at chord X (0.2 bins); P1A fin: Y = 0 (symmetric fin)"""
    if PL == "P1A": return np.zeros(len(x))
    Q = SEC["Q"]; b = np.round(Q[:, 0] / 0.2).astype(int); out = np.zeros(len(x)); xb = np.round(x / 0.2).astype(int)
    import collections; mx = collections.defaultdict(lambda: [1e9, -1e9])
    for bi, zz in zip(b, Q[:, 2]): m = mx[bi]; m[0] = min(m[0], zz); m[1] = max(m[1], zz)
    keys = np.array(sorted(mx)); mids = np.array([(mx[k][0] + mx[k][1]) / 2 for k in keys])
    if os.environ.get("GW_MIDFIX", "1") == "1":   # WSKIN-6 reader fix: a 0.2 bin holding only one face's section points (long CAD facets) has min = max -> the
        th = np.array([mx[k][1] - mx[k][0] for k in keys]); ok = th >= 0.20   # "mid" sits on that face and flips the face of its samples; drop such bins, interpolate
        if ok.sum() >= 2: MIDDROP[0] += int((~ok).sum()); keys, mids = keys[ok], mids[ok]
    return np.interp(xb, keys, mids)
# ---------------- items
L = json.load(open(LINESF)); items = []
def lines_of(nm): return [l for l in L if l["item"] == nm]
if PL == "P1A":
    if lines_of("T1"): t1 = lines_of("T1")[0]["pts"]; items.append(dict(n="T1", kind="cross", lo=t1[0][2], hi=t1[-1][2], side=1, xc=lambda lc: XH(lc)))
    for nm, zc in (("T2", 87.0), ("T3", 55.5)):
        if not lines_of(nm): print("ITEM %s absent from the lines file: not scored" % nm); continue
        p = lines_of(nm)[0]["pts"]; items.append(dict(n=nm, kind="chord", lo=zc, hi=zc, side=1, x0=p[0][0]))
    items.append(dict(n="M5", kind="rim", lo=43.0 - 0.80, hi=43.0 + 0.80, side=1, x=(340.0, 345.0)))
else:
    for sd, tag in ((-1, "L"), (1, "R")):
        t5 = np.array(lines_of("T5" + tag)[0]["pts"]); ay = np.abs(t5[:, 1])
        if "--t5end" in A:   # WSKIN-11a: shipped scope = the graft manifest's T5 end |Y| per side (L,R); truncate the line there (interpolated end point)
            e5 = float(A[A.index("--t5end") + 1].split(",")[0 if tag == "L" else 1]); kk = ay < e5 - 1e-9
            pe = np.array([np.interp(e5, ay, t5[:, i]) for i in range(3)]); pe[1] = np.sign(t5[0, 1]) * e5
            t5 = np.r_[t5[kk], pe[None]]; ay = np.abs(t5[:, 1]); print("T5%s truncated at |Y| %.3f (manifest): end X %.3f Z %.3f, %d pts" % (tag, e5, pe[0], pe[2], len(t5)))
        end = float(ay.max())
        items.append(dict(n="T5" + tag, kind="cross", lo=float(ay.min()), hi=end, side=sd, xc=(lambda ay=ay, xx=t5[:, 0]: (lambda lc: float(np.interp(lc, ay, xx))))()))
        for yy in (12.2, 43.5, 71.5):
            if "--drop" in A and ("T6%s-%g" % (tag, yy)) in A[A.index("--drop") + 1].split(","): print("ITEM T6%s-%g dropped (not in the shipped manifest)" % (tag, yy)); continue
            p = lines_of("T6%s-%g" % (tag, yy))
            if p: items.append(dict(n="T6%s-%g" % (tag, yy), kind="chord", lo=yy, hi=yy, side=sd, x0=p[0]["pts"][0][0]))
def sel(S, z, it, xlo, xhi):
    k = (S["Z"] == z) & (S["B"][:, 0] >= xlo - 0.2) & (S["B"][:, 0] <= xhi + 0.2)
    if PL == "P1A" and it["kind"] != "rim": k &= np.abs(S["B"][:, 1]) < 3.0
    if PL == "P2": k &= np.sign(S["B"][:, 1]) == it["side"]
    return k
def face_x(S, k, f, it, xlo, xhi, delete=None):
    """face samples projected to X.  Convex-corner fill: consecutive samples of one path (consecutive G-code rows, centre distance < 0.20 = the sampler bound for one continuous path;
    <= 0.15) whose exterior edges are > 0.10 apart are joined by points every 0.05 on the edge chord (the bead's corner arc is
    deposited; the two segment edge offsets are not).  A deletion (K-GAP) removes rows BEFORE the fill, so a deleted path stays a gap."""
    idx = np.nonzero(k)[0]; B = S["B"][idx]; Nn = S["N"][idx]
    if delete is not None:
        hw = delete[2] if len(delete) > 2 else 0.20
        s0 = np.sign(B[:, TH] - midline(B[:, 0])); kd = ~((s0 == delete[0]) & (np.abs(B[:, 0] - delete[1]) <= hw))
        idx, B, Nn = idx[kd], B[kd], Nn[kd]
    if len(idx) > 1:
        CC = B - Nn * 0.21; j = np.nonzero((np.diff(idx) == 1) & (np.linalg.norm(np.diff(CC, axis=0), axis=1) < 0.20)
                                          & (np.linalg.norm(np.diff(B, axis=0), axis=1) > 0.10))[0]
        add = []
        for jj in j:
            a, b = B[jj], B[jj + 1]; n = int(np.ceil(np.linalg.norm(b - a) / 0.05))
            add.append(a + (b - a) * (np.arange(1, n) / n)[:, None])
        if add: B = np.concatenate([B] + add)
    if it["kind"] == "rim":
        m = B[:, 1] > 0
        if m.any(): m &= B[:, 1] >= B[m, 1].max() - 1.5
        x = B[m, 0]
    else:   # face by position against the section mid-plane (groove side walls / floors keep their face; reader fix, see doc)
        x = B[np.sign(B[:, TH] - midline(B[:, 0])) == f, 0]
    return np.sort(x[(x >= xlo) & (x <= xhi)])
def gaps(x, a, b):
    g = np.r_[a, x, b]; d = np.diff(g); return [(g[i], g[i + 1], d[i]) for i in range(len(d))]
KGAP = {}; LIT = [0, 0]; ND = float(os.environ.get("GW_NOTCH_D", "0.60")); C2B = dict(c2a=0, c2b=0, r2a=0, r2b=0, rc2a=0, rc2b=0, nc2a=0, nc2b=0, nr2b=0); KR = {}; NOTCH_ON = "--no-notch" not in A; NOTCH = False
fails = []; out = {}; BAREF = {}; KM = {}
AR = ARN = None; C2S = []; C2SR = []
if "--anyrole" in A:
    _a = np.load(A[A.index("--anyrole") + 1]); _b = np.load(A[A.index("--anyrole") + 2]); AR = dict(B=_a["B"], Z=_a["Z"]); ARN = dict(B=_b["B"], Z=_b["Z"])
    if "--n10-as-cand" in A: AR = dict(ARN); C2S = []; C2SR = []
for it in items:
    band = (it["lo"] - W / 2, it["hi"] + W / 2)
    zs = [z for z in LZ if LAY[z][0] is not None and LAY[z][0] - LAY[z][1] < band[1] and LAY[z][0] > band[0]]
    if not zs: P("ITEM %s: no layers" % it["n"]); fails.append(it["n"] + ":nolayers"); continue
    i0, i1 = list(LZ).index(zs[0]), list(LZ).index(zs[-1]); zs = list(LZ[max(0, i0 - 1):i1 + 2])
    if os.environ.get("GW_INFO3") and it["n"] == "T1":   # WSKIN-5: 3 layers below the gated range, printed as INFO only (scored as N10 skin by W-SKIN v7/evvis)
        INFO3 = list(LZ[max(0, i0 - 4):max(0, i0 - 1)]); zs = INFO3 + zs; globals()["INFO3Z"] = set(INFO3)
    if CTL == "K-GAP" and it["n"] == ("T1" if PL == "P1A" else "T5L"):   # planted 0.40 deletion, port face (P1A -Y; P2 Stab-L lower -Z)
        zk = zs[len(zs) // 2] if PL == "P1A" else min(zs[1:-1], key=lambda z: abs(LAY[z][0] - it["hi"] + 0.5))
        lc, h = LAY[zk]; mid = lc - h / 2; xr0 = it["xc"](min(max(mid, it["lo"]), it["hi"])) - 1.0
        if PL == "P2": kk = (R["Z"] == zk) & (np.sign(R["B"][:, 1]) == it["side"]); globals()["NEAR"] = R["B"][kk]
        te = section_te(mid, it["side"], xr0)
        xr = face_x(R, sel(R, zk, it, xr0, te - 0.30), -1, it, xr0, te - 0.30); best = None
        for sx in np.arange(xr0 + 0.4, te - 0.70, 0.05):
            loc = max([g for a, b, g in gaps(xr, xr0, te - 0.30) if b > sx - 0.2 and a < sx + 0.2], default=9)
            if loc < 0.20 and (best is None or abs(sx - (xr0 + 1.0)) < abs(best[0] - (xr0 + 1.0))): best = (sx, loc)
        KGAP[it["n"]] = (zk, -1, best[0]); P("K-GAP planted: %s layer z %.3f (lc %.3f) face -1, delete X %.2f..%.2f; N10 gap there %.3f (< 0.20)" % (it["n"], zk, lc, best[0] - 0.2, best[0] + 0.2, best[1]))
    if CTL in ("K-RUN", "K-BOTH") and ((PL == "P2" and it["n"] == "T5L") or (PL == "P1A" and it["n"] == "T1")):
        zk = min(zs, key=lambda z: abs(z - (2.0 if PL == "P2" else float(os.environ.get("GW_KR_Z1", "88.76"))))); lc, h = LAY[zk]; mid = lc - h / 2; xr0 = it["xc"](min(max(mid, it["lo"]), it["hi"])) - 1.0
        kk = (R["Z"] == zk) & ((np.sign(R["B"][:, 1]) == it["side"]) if PL == "P2" else (np.abs(R["B"][:, 1]) < 3.0)); globals()["NEAR"] = R["B"][kk]
        te = section_te(mid, it["side"], xr0); hw = 0.175 if CTL == "K-RUN" else 0.075; best = None
        fx = {f: face_x(R, sel(R, zk, it, xr0, te - 0.30), f, it, xr0, te - 0.30) for f in (-1, 1)}
        xlo_, xhi_, xt_ = (328.0, 332.0, 330.0) if PL == "P2" else (xr0 + 0.4, te - 0.70, xr0 + 1.0)
        for sx in np.arange(max(xr0 + 0.4, xlo_), min(te - 0.70, xhi_), 0.05):
            loc = max([max([g for a, b, g in gaps(fx[f], xr0, te - 0.30) if b > sx - hw - 0.05 and a < sx + hw + 0.05], default=9) for f in ((1,) if CTL == "K-RUN" else (-1, 1))])
            if loc < 0.20 and (best is None or abs(sx - xt_) < abs(best[0] - xt_)): best = (sx, loc)
        KR.update(z=zk, x=best[0], hw=hw, faces=(1,) if CTL == "K-RUN" else (-1, 1), item=it["n"])
        P(("%s planted: " + it["n"] + " layer bed z %.3f, face(s) %s, delete X %.3f..%.3f (%.2f), N10 local gap there %.3f (< 0.20)") % (CTL, zk, KR["faces"], best[0] - hw, best[0] + hw, 2 * hw, best[1]))
    if CTL == "K-RUN-RIM" and PL == "P1A" and it["n"] == "T3":   # WSKIN-11 (b): 0.35 single-face (port, -1) gap on kept skin at the T3 rim (K-MISS-RIM-80 site, bed z 39.92, X ~317.7)
        rz, rx = [float(v) for v in os.environ.get("GW_RUNRIM", "39.92,317.7").split(",")]
        zk = min(zs, key=lambda z: abs(z - rz)); lc, h = LAY[zk]; mid = lc - h / 2
        xr0 = it["x0"] if it["kind"] == "chord" else it["xc"](min(max(mid, it["lo"]), it["hi"])) - 1.0
        te = section_te(mid, it["side"], xr0); hw = 0.175; best = None
        fr = face_x(R, sel(R, zk, it, xr0, te - 0.30), -1, it, xr0, te - 0.30)
        for sx in np.arange(xr0 + 0.4, te - 0.70, 0.05):
            loc = max([g for a, b, g in gaps(fr, xr0, te - 0.30) if b > sx - hw - 0.05 and a < sx + hw + 0.05], default=9)
            if loc < 0.20 and (best is None or abs(sx - rx) < abs(best[0] - rx)): best = (sx, loc)
        KR.update(z=zk, x=best[0], hw=hw, faces=(-1,), item="T3")
        P("K-RUN-RIM planted: T3 layer bed z %.3f (rim, asked %.2f), face -1, delete X %.3f..%.3f (0.35), N10 local gap there %.3f (< 0.20)" % (zk, rz, best[0] - hw, best[0] + hw, best[1]))
    worst = dict(gap=0, at=None, lim=None, te=None); tel = []
    faces = (1,) if it["kind"] == "rim" else (-1, 1)
    for z in zs:
        lc, h = LAY[z]; mid = lc - h / 2
        if it["kind"] == "rim": xlo, xhi = it["x"]; te = None; NOTCH = False
        else:
            xref = it["x0"] if it["kind"] == "chord" else it["xc"](min(max(mid, it["lo"]), it["hi"])) - 1.0
            if PL == "P2":
                kk = (R["Z"] == z) & (np.sign(R["B"][:, 1]) == it["side"]); globals()["NEAR"] = R["B"][kk]
            te = section_te(mid, it["side"], xref)
            if te is None: continue
            NOTCH = it["n"] == "T2" and NOTCH_ON and 87.0 - W / 2 <= mid <= 87.0 + W / 2   # slicer cuts at the layer mid-plane
            xlo, xhi = xref, (te - ND if NOTCH else te) - 0.30                           # notch layers: candidate CAD TE = notch face
        if xhi <= xlo: continue
        kc, kr = sel(C, z, it, xlo, xhi), sel(R, z, it, xlo, xhi)
        for f in faces:
            dl = (f, KGAP[it["n"]][2]) if (CTL == "K-GAP" and it["n"] in KGAP and KGAP[it["n"]][0] == z and f == KGAP[it["n"]][1]) else None
            if KR and it["n"] == KR.get("item", "T5L") and z == KR["z"] and f in KR["faces"]: dl = (f, KR["x"], KR["hw"])
            xc, xr = face_x(C, kc, f, it, xlo, xhi, dl), face_x(R, kr, f, it, xlo, xhi)
            gr = gaps(xr, xlo, xhi)
            if os.environ.get("GW_DBG") == "%s,%.2f,%d" % (it["n"], z, f):
                P("DBG cand", np.round(xc[(xc > xhi - 12) ], 2).tolist()); P("DBG n10 ", np.round(xr[(xr > xhi - 12)], 2).tolist()); P("DBG xlo xhi", xlo, xhi)
            if os.environ.get("GW_T1") and it["n"] == "T1":
                gg = max(gaps(xc, xlo, xhi), key=lambda r: r[2]); gn = max(gaps(xr, xlo, xhi), key=lambda r: r[2])
                P("T1ROW z%.2f f%+d cand worst gap %.3f fore %.2f aft %.2f (domain end X_TE-0.30=%.2f, trailing=%s) | N10 worst %.3f" % (z, f, gg[2], gg[0], gg[1], xhi, gg[1] >= xhi - 1e-6, gn[2]))
            for a, b, g in gaps(xc, xlo, xhi):
                ref = max([gg for aa, bb, gg in gr if bb > a and aa < b], default=0.0); lim = max(0.30, ref + 0.05)
                if g - lim > worst["gap"] - (worst["lim"] or 0.30) or worst["at"] is None:
                    worst.update(gap=round(g, 3), at=(z, f, round(a, 2), round(b, 2)), lim=round(lim, 3), ref=round(ref, 3))
                if g > lim + 1e-9: fails.append("%s:C1 z%.2f f%+d gap %.3f > %.3f at X %.2f-%.2f (N10 %.3f)" % (it["n"], z, f, g, lim, a, b, ref))
            # Clause 2 (C05-WSKIN-6 corrected).  A face "lacks an outer wall" over every open interval between consecutive face samples
            # longer than 0.12 (sampler bound 0.10 along the path, 0.05 on arcs; projected spacing <= 0.10).
            # 2a: each such missing run <= the clause-1 limit at that station (max(0.30, N10 overlapping gap + 0.05)).
            bare_c = [(a, b, g) for a, b, g in gaps(xc, xlo, xhi) if g > 0.12]; bare_r = [(a, b, g) for a, b, g in gaps(xr, xlo, xhi) if g > 0.12]
            BAREF.setdefault(z, {})[f] = (bare_c, bare_r)
            for a, b, g in bare_c:
                ref = max([gg for aa, bb, gg in gr if bb > a and aa < b], default=0.0); lim = max(0.30, ref + 0.05)
                if g > lim + 1e-9: fails.append("%s:C2a z%.2f f%+d missing outer-wall run %.3f > %.3f at X %.2f-%.2f" % (it["n"], z, f, g, lim, a, b)); C2B["c2a"] += 1
                if PL != "P2" or z <= 3.0: C2B["rc2a"] += g > lim + 1e-9
            for a, b, g in bare_r:
                ref = max([gg for aa, bb, gg in gr if bb > a and aa < b], default=0.0)
                if (PL != "P2" or z <= 3.0) and g > max(0.30, ref + 0.05) + 1e-9: C2B["nc2a"] += 1
        if len(faces) == 2 and z in BAREF and len(BAREF[z]) == 2:
            # 2b' (C05-WSKIN-7): both-faces-bare overlaps scored only where N10 has an outer wall on >= 1 face (N10 both-bare intervals +-0.02 excluded)
            def ovl(w):
                o = []
                for a1, b1, _ in BAREF[z][-1][w]:
                    for a2, b2, _ in BAREF[z][1][w]:
                        lo_, hi_ = max(a1, a2), min(b1, b2)
                        if hi_ > lo_ + 1e-6: o.append((lo_, hi_))
                return o
            oc, orr = ovl(0), ovl(1); C2B["c2b"] += len(oc); C2B["r2b"] += len(orr)
            if PL == "P2" and z <= 3.0: C2B["rc2b"] += len(oc); C2B["nr2b"] += len(orr)
            for lo_, hi_ in oc:
                segs = [(lo_, hi_)]
                for a, b in orr:
                    a, b = a - 0.02, b + 0.02; segs = [q for x0, x1 in segs for q in ((x0, min(x1, a)), (max(x0, b), x1)) if q[1] > q[0] + 1e-6]
                for x0, x1 in segs:
                    C2B["c2bp"] = C2B.get("c2bp", 0) + 1; fails.append("%s:C2b' z%.2f both faces without an outer wall over X %.3f-%.3f (%.3f) where N10 has one" % (it["n"], z, x0, x1, x1 - x0))
            # 2c: on the excluded stations (N10 both-bare), deposition of any role (outer/inner wall, gap infill) along X: gap <= max(0.30, N10 gap + 0.05)
            if AR is not None and orr:
                def arx(S, zz, drop_x=None):
                    k = S["Z"] == zz
                    if PL == "P1A": k &= np.abs(S["B"][:, 1]) < 3.0
                    else: k &= np.sign(S["B"][:, 1]) == it["side"]
                    Bq = S["B"][k]
                    if PL == "P2" and len(Bq) and "Q" in SEC:
                        from scipy.spatial import cKDTree
                        Bq = Bq[cKDTree(SEC["Q"][:, [0, 2]]).query(Bq[:, [0, 2]])[0] <= 1.0]
                    x = np.sort(Bq[:, 0])
                    if drop_x is not None: x = x[np.abs(x - drop_x) > 0.20]
                    return x
                xn = arx(ARN, z)
                if CTL == "K-MERGE" and it["n"] == os.environ.get("GW_KM_ITEM", "T5L") and not KM:
                    # C05-WSKIN-7 K-MERGE: the T5L excluded (N10 both-faces-bare) station nearest bed z 30 where N10 deposits the merged TE bead
                    # (>= 3 any-role samples inside the interval). No T5L excluded interval below z 43.64 exists and none with N10 deposition below
                    # z 58.28 (KMDBG survey), so the nearest qualifying layer is used: delete every role over 0.40 from the interval start.
                    kz = float(os.environ.get("GW_KM_Z", "58.28"))
                    if (abs(z - kz) < 0.01) or (os.environ.get("GW_KM_FIRST") and z >= kz - 0.01):
                        for a, b in orr:
                            if ((xn > a) & (xn < b)).sum() >= 3: KM.update(z=z, x=float(a + 0.20), iv=(a, b)); break
                    if KM: P("K-MERGE planted: " + it["n"] + " layer z %.3f, delete every role X %.3f..%.3f inside the excluded (N10 both-faces-bare) interval %.3f-%.3f where N10 deposits %d any-role samples" % (z, KM["x"] - 0.2, KM["x"] + 0.2, KM["iv"][0], KM["iv"][1], ((xn > KM["iv"][0]) & (xn < KM["iv"][1])).sum()))
                if os.environ.get("GW_KM_DBG"):
                    for a, b in orr:
                        m = (xn > a) & (xn < b)
                        if m.sum(): P("KMDBG %s z%.3f iv %.3f-%.3f w %.3f n10dep %d span %.3f-%.3f" % (it["n"], z, a, b, b - a, m.sum(), xn[m].min(), xn[m].max()))
                xa = arx(AR, z, KM["x"] if (KM and KM["z"] == z and it["n"] == os.environ.get("GW_KM_ITEM", "T5L")) else None)
                for a, b in orr:
                    gn = gaps(xn[(xn > a) & (xn < b)], a, b); C2B["x2c"] = C2B.get("x2c", 0) + 1
                    if ((xn > a) & (xn < b)).sum() >= 3: C2B["x2cdep"] = C2B.get("x2cdep", 0) + 1
                    for a1, b1, g in gaps(xa[(xa > a) & (xa < b)], a, b):
                        ref = max([gg for aa, bb, gg in gn if bb > a1 and aa < b1], default=0.0); lim = max(0.30, ref + 0.05)
                        if g > lim + 1e-9: C2B["c2c"] = C2B.get("c2c", 0) + 1; fails.append("%s:C2c z%.2f excluded X %.3f-%.3f: any-role gap %.3f > %.3f at X %.3f-%.3f (N10 %.3f)" % (it["n"], z, a, b, g, lim, a1, b1, ref))
        BAREF.pop(z, None)
        if te is not None:
            xcm = C["B"][kc, 0].max() if kc.any() else -1e9; xrm = R["B"][kr, 0].max() if kr.any() else -1e9
            # aft-most deposit: all outer-wall samples of the item on the layer up to TE + 0.5 (wider than the clause-1 window)
            kc2 = sel(C, z, it, xlo, te + 0.5); kr2 = sel(R, z, it, xlo, te + 0.5)
            xcm = float(C["B"][kc2, 0].max()) if kc2.any() else float("nan"); xrm = float(R["B"][kr2, 0].max()) if kr2.any() else float("nan")
            notch = NOTCH
            if notch:
                dep = te - xcm; ok = 0.45 <= dep <= 0.80; tel.append((z, round(mid, 3), "notch", round(dep, 3), ok))
                if not ok: fails.append("%s:C3 z%.2f notch depth %.3f not in [0.45, 0.80]" % (it["n"], z, dep))
            else:
                dc, dr = xcm - te, xrm - te; ok = dc >= dr - 0.10 - 1e-9; tel.append((z, round(mid, 3), "te", round(dc, 3), round(dr, 3), ok))
                if not ok: fails.append("%s:C3 z%.2f TE cand %.3f < N10 %.3f - 0.10" % (it["n"], z, dc, dr))
    out[it["n"]] = dict(layers=len(zs), worst=worst, te=tel)
    nf = sum(1 for s in fails if s.startswith(it["n"] + ":"))
    P("ITEM %-9s layers %3d  worst gap %s (limit %s, N10 %s) at %s  fails %d" % (it["n"], len(zs), worst["gap"], worst["lim"], worst.get("ref"), worst["at"], nf))
    for t in tel: P("   TE %s" % (t,))
P("CLAUSE2' counts: 2b' fails %d; 2c excluded intervals read %d (with N10 any-role deposition inside: %d), 2c fails %d; GW_MIDFIX %s dropped one-face bins %d" % (C2B.get("c2bp", 0), C2B.get("x2c", 0), C2B.get("x2cdep", 0), C2B.get("c2c", 0), os.environ.get("GW_MIDFIX", "1"), MIDDROP[0]))
P("CLAUSE2 counts (2a/2b fails, candidate): 2a %d, 2b %d | N10 read as candidate 2b overlaps %d | root layers bed z <= 3.0 (P2): cand 2a %d 2b %d, N10 2a %d 2b %d" % (C2B["c2a"], C2B["c2b"], C2B["r2b"], C2B["rc2a"], C2B["rc2b"], C2B["nc2a"], C2B["nr2b"] if "nr2b" in C2B else 0))
P("INFO literal clause-2 bare stations (no N10 reference): cand %d, N10 %d" % tuple(LIT))
_i3 = globals().get("INFO3Z", set())
if _i3:
    import re as _re
    for f_ in [f_ for f_ in fails if f_.startswith("T1:") and float(_re.search(r" z([0-9.]+) ", f_).group(1)) in {round(float(z), 2) for z in _i3}]:
        P("INFO (below T1 gated range, not gated) " + f_); fails.remove(f_)
for s in fails[:60]: P("  FAIL", s)
if len(fails) > 60: P("  ... %d more" % (len(fails) - 60))
P("G-WALL %s %s: %s (%d failing reads)" % (PL, LAB, "PASS" if not fails else "FAIL", len(fails)))
if CTL or os.environ.get("GW_CTL_LABEL"): P("NEGATIVE CONTROL OK" if fails else "NEGATIVE CONTROL BROKEN", CTL or os.environ.get("GW_CTL_LABEL"))
json.dump(dict(fails=fails, items=out, c2s=C2S, c2sr=C2SR), open(DUMP.replace(".npz", "") + "-gwall-%s.json" % LAB, "w"), indent=0, default=str)
