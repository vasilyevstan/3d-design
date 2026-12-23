"""N9 CAD gates (Z0, K1-K4, G-ZONE at 269.50) K1-K4 + G-ZONE (Hausdorff) with negative controls.  n8_gates.py RUN_DIR"""
import sys, json, math
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/scripts")
from t1_common import *
from scipy.spatial import cKDTree
RUN = Path(sys.argv[1]); BJ = json.loads((RUN/"build.json").read_text()); V = BJ["variant"]
T2D = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/handoff/t1r2d")
OUTL = []; FAILS = []
def line(s): print(s, flush=True); OUTL.append(s)
def loadb(d): return {n: read_stl(Path(d)/(n+".stl")) for n in NAMES}
def body(t): return t.astype(np.float64)@RZ.T
R1, N6, TD = loadb(RUN/"stl"), loadb(N6STL), loadb(T2D)
ZA = 33.0; NT = 384; THR = np.radians(np.arange(NT)*360.0/NT)
PS, PN = np.array(V["port_skin"]), np.array(V["port_normal"]); PR = V["port_dia"]/2

def xsegs(tb, X):
    t = tb[(tb[..., 0].min(1) <= X) & (tb[..., 0].max(1) >= X)]; d = t[..., 0]-X; P = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = d[:, a], d[:, b]; m = (da*db < 0) | ((da == 0) & (db != 0))
        w = da/np.where(da-db == 0, 1, da-db); p = t[:, a]+(t[:, b]-t[:, a])*w[:, None]
        P.append(np.where(m[:, None], p, np.nan))
    P = np.stack(P, 1); ok = np.isfinite(P[..., 0]).sum(1) == 2
    Q = np.array([q[np.isfinite(q[:, 0])][:2] for q in P[ok]]); return Q[:, :, 1:]
def outer_r(tb, X):
    sg = xsegs(tb, X); a = sg[:, 0]; b = sg[:, 1]-sg[:, 0]; ao = a-np.array([0, ZA])
    u = np.c_[np.cos(THR), np.sin(THR)]
    den = u[:, :1]*b[None, :, 1]-u[:, 1:]*b[None, :, 0]; den = np.where(den == 0, np.nan, den)
    s = (ao[None, :, 0]*b[None, :, 1]-ao[None, :, 1]*b[None, :, 0])/den
    w = (ao[None, :, 0]*u[:, 1:]-ao[None, :, 1]*u[:, :1])/den
    s = np.where((w >= -1e-9) & (w <= 1+1e-9) & (s > 0), s, -np.inf); r = s.max(1); r[~np.isfinite(r)] = np.nan
    return r
def portdist(P):      # distance of points to the port axis line
    d = P-PS; return np.linalg.norm(d-np.outer(d@PN, PN), axis=-1)
def aft(tb, x0): return tb[(tb[..., 0] > x0).any(1)]

# ------------------------------------------------------------------ K1
def k1(T, ref, x0=269.55, x1=279.0, thr=0.02):
    a = aft(body(T["Fuselage-1"]), x0-0.6); b = aft(body(ref["Fuselage-1"]), x0-0.6); worst = (0, None)
    for X in np.arange(x0, x1, 0.10):
        ra, rb = outer_r(a, X), outer_r(b, X)
        P = np.c_[np.full(NT, X), rb*np.cos(THR), ZA+rb*np.sin(THR)]
        m = (P[:, 2] <= 40) & (portdist(P) > 0.55) & np.isfinite(ra) & np.isfinite(rb)
        d = (ra-rb)[m]
        if len(d) and np.abs(d).max() > abs(worst[0]): i = np.abs(d).argmax(); worst = (d[i], (X, np.degrees(THR[m][i])))
    return abs(worst[0]) <= thr, "max radial |d| %.4f at X %.2f theta %.1f (<=%s)" % (worst[0], *(worst[1] or (0, 0)), thr)
# ------------------------------------------------------------------ K2
r0, s0 = np.array(V["r0"]), np.array(V["s0"]); L = V["XE"]-V["X0"]; Aq = (V["rt"]-r0-s0*L)/L**2
r0s, s0s = np.array(V["r0s"]), np.array(V["s0s"]); As = (V["rt"]-r0s-s0s*L)/L**2
def rN9(t):
    u = t/L; w = 3*u*u-2*u**3; return (1-w)*(r0+s0*t+Aq*t*t)+w*(r0s+s0s*t+As*t*t)
def k2(T):
    tb = np.concatenate([aft(body(T[n]), 278.5) for n in ("Fuselage-1", "Fuselage-2", "Fuselage-3")]); worst = (0, 0, 0)
    for X in np.arange(279.025, 281.40, 0.05):
        t = X-V["X0"]; rq = rN9(t); r = outer_r(tb, X); d = r-rq; i = np.nanargmax(np.abs(d))
        if abs(d[i]) > abs(worst[0]): worst = (d[i], X, i*360/NT)
    return abs(worst[0]) <= 0.02, "white+alloy max |r - r_N9| %.4f at X %.3f theta %.1f (<=0.02)" % worst
# ------------------------------------------------------------------ K3 / K4 helpers
def tri_n(t):
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(n, axis=1); return n/np.maximum(a, 1e-30)[:, None], a/2
SLIV = 1e-3   # N8 measurement fix (disclosed): float32-export slivers (altitude < 1 um) have undefined normals; excluded from K3/K4
def alt(t):
    _, a = tri_n(t); L = np.max([np.linalg.norm(t[:, i]-t[:, (i+1) % 3], axis=1) for i in range(3)], axis=0); return 2*a/np.maximum(L, 1e-30)
def outer_faces(tb, x0, x1, tol=0.03):
    c = tb.mean(1); m = (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 2] <= 40); t = tb[m]; c = c[m]
    th = np.mod(np.arctan2(c[:, 2]-ZA, c[:, 1]), 2*np.pi); rc = np.hypot(c[:, 1], c[:, 2]-ZA)
    Xs = np.arange(x0, x1+0.05, 0.05); G = np.array([outer_r(tb, min(max(X, x0+1e-4), x1-1e-4)) for X in Xs])
    ix = np.clip(np.round((c[:, 0]-x0)/0.05).astype(int), 0, len(Xs)-1); it = np.round(th/(2*np.pi/NT)).astype(int) % NT
    rr = G[ix, it]; keep = np.isfinite(rr) & (rc >= rr-tol) & (alt(t) >= SLIV)
    return t[keep]
def edges_dihedral(t):
    v, inv = np.unique(np.round(t.reshape(-1, 3), 6), axis=0, return_inverse=True); f = inv.reshape(-1, 3); n, _ = tri_n(t)
    e = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]; fi = np.tile(np.arange(len(f)), 3)
    es = np.sort(e, 1); key = es[:, 0]*(len(v)+1)+es[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    a, b = fi[o][:-1][same], fi[o][1:][same]; mid = v[es[o][:-1][same]].mean(1)
    return mid, np.degrees(np.arccos(np.clip((n[a]*n[b]).sum(1), -1, 1)))
def k3(T, thr=5.0):
    f3 = aft(body(T["Fuselage-3"]), 280.0); f3 = f3[f3.mean(1)[:, 0] >= 280.90]   # alloy = the nozzle tip part only (F3 THS-root fairing faces are unchanged N6/t1r2d, not tail-cone skin)
    tb = np.concatenate([aft(body(T["Fuselage-1"]), 268.0), f3]); tb = tb[tb.mean(1)[:, 2] <= 40.5]
    sk = outer_faces(tb, 268.50, 281.40); nn, _ = tri_n(sk); cc = sk.mean(1)
    sk = sk[~((np.abs(cc[:, 0]-281.00) < 0.01) & (np.abs(nn[:, 0]) > 0.99))]   # internal white/alloy X 281.00 interface faces
    kv = np.round(sk.astype(np.float64), 4); o = np.lexsort((kv[..., 2], kv[..., 1], kv[..., 0]), axis=1)
    kv = np.take_along_axis(kv, o[..., None], 1).reshape(len(sk), 9)
    _, inv, cnt = np.unique(kv, axis=0, return_inverse=True, return_counts=True)
    sk = sk[cnt[inv.ravel()] == 1]   # coincident F1/F3 contact faces (colour-object interfaces) are internal, not skin
    mid, d = edges_dihedral(sk)
    ex = (portdist(mid) <= PR+0.10) | (np.abs(mid[:, 0]-281.40) <= 0.05)
    ok = ~ex; bad = ok & (d > thr); n6 = (d > 6) & ok
    i = np.argmax(np.where(ok, d, -1)); bm = mid[bad]
    reg = "regions: X269.5 plane %d, X279 seam %d, dome X279.05-281.35 %d, other %d" % ((np.abs(bm[:, 0]-269.5) < 0.02).sum(), (np.abs(bm[:, 0]-279.0) < 0.02).sum(),
        ((bm[:, 0] > 279.02) & (bm[:, 0] < 281.35)).sum(), ((np.abs(bm[:, 0]-269.5) >= 0.02) & (np.abs(bm[:, 0]-279.0) >= 0.02) & ~((bm[:, 0] > 279.02) & (bm[:, 0] < 281.35))).sum())
    global LASTBAD; LASTBAD = (bm, d[bad])
    return bad.sum() == 0, reg+"; "+ "outer-skin edges %d, max dihedral %.2f deg at X %.3f Y %.3f Z %.3f; >5 deg: %d, >6 deg: %d (<=5 deg, 0 edges)" % (
        ok.sum(), d[i], *mid[i], bad.sum(), n6.sum())
def k4(T):
    tb = np.concatenate([body(T[n]) for n in NAMES]); c = tb.mean(1); m = (c[:, 0] >= 280.80) & (c[:, 0] <= 282.60) & (c[:, 2] <= 40); t = tb[m]   # Z<=40: tail cone (fin-tip cap Z 96.69, unchanged N6, excluded - disclosed)
    c = c[m]
    n, a = tri_n(t); rc = np.hypot(c[:, 1], c[:, 2]-ZA)
    k = (alt(t) >= SLIV) & (np.abs(n[:, 2]) > 0.98) & (np.abs(rc-1.30) > 0.02) & (rc > 0.80+0.02)
    # exposed: drop faces that coincide with a face of another object (shared contact) - none expected horizontal here
    return a[k].sum() == 0.0, "exposed |nz|>0.98 area off r1.30 cyl outside bore %.4f mm2 (%d faces%s) (=0.00)" % (
        a[k].sum(), k.sum(), (", e.g. X %.3f Z %.3f" % (c[k][0, 0], c[k][0, 2])) if k.any() else "")
# ------------------------------------------------------------------ G-ZONE
def win_pts(tb, sel): v = np.unique(tb.reshape(-1, 3), axis=0); return v[sel(v)]
EPS = 1e-3      # open window: the X 266.50 cut plane itself is the zone boundary (its step face belongs to K1/K3)
SELS = [("X<231.90 vs N6", lambda v: v[:, 0] < 231.90, "N6"),
        ("231.90<=X<269.50 vs t1r2d", lambda v: (v[:, 0] >= 231.90) & (v[:, 0] < 269.50-EPS), "TD"),
        ("fin X>=269.50 Z>40 vs t1r2d", lambda v: (v[:, 0] >= 269.50) & (v[:, 2] > 40), "TD")]
def pt_tri(P, T):   # P (n,3), T (n,k,3,3) -> min distance over k
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; p = P[:, None, :]
    ab, ac, ap = b-a, c-a, p-a; nrm = np.cross(ab, ac); nn = np.maximum((nrm*nrm).sum(-1), 1e-30)
    # barycentric projection, clamp by checking inside; otherwise distance to edges
    u = np.cross(ap, ac); v = np.cross(ab, ap)
    bu = (u*nrm).sum(-1)/nn; bv = (v*nrm).sum(-1)/nn; inside = (bu >= 0) & (bv >= 0) & (bu+bv <= 1)
    dplane = np.abs((ap*nrm).sum(-1))/np.sqrt(nn)
    def seg(p, x, y):
        d = y-x; t = np.clip(((p-x)*d).sum(-1)/np.maximum((d*d).sum(-1), 1e-30), 0, 1); return np.linalg.norm(p-(x+d*t[..., None]), axis=-1)
    de = np.minimum(np.minimum(seg(p, a, b), seg(p, b, c)), seg(p, c, a))
    return np.where(inside, dplane, de).min(1)
def hd1(A, TB):    # max over A of distance to surface TB
    if len(A) == 0: return 0.0
    tv = np.unique(TB.reshape(-1, 3), axis=0); d0 = cKDTree(tv).query(A)[0]; m = d0 > 1e-7
    if not m.any(): return float(d0.max())
    c = TB.mean(1); kk = min(48, len(c)); _, idx = cKDTree(c).query(A[m], k=kk)
    out = []
    for s in range(0, m.sum(), 20000): out.append(pt_tri(A[m][s:s+20000], TB[idx[s:s+20000]]))
    return float(np.concatenate(out).max())
def hd(A, Bv, TA=None, TB=None):
    if len(A) == 0 and len(Bv) == 0: return 0.0
    if len(A) == 0 or len(Bv) == 0: return np.inf
    return max(hd1(A, TB), hd1(Bv, TA))
def gzone(T):
    worst = (0, ""); 
    for n in NAMES:
        tb = body(T[n])
        for lab, sel, rk in SELS:
            ref = body((N6 if rk == "N6" else TD)[n])
            ta = tb[sel(tb.mean(1)) | sel(tb[:, 0]) | sel(tb[:, 1]) | sel(tb[:, 2])]; tr = ref[sel(ref.mean(1)) | sel(ref[:, 0]) | sel(ref[:, 1]) | sel(ref[:, 2])]
            h = hd(win_pts(tb, sel), win_pts(ref, sel), ta, tr)
            if h > worst[0]: worst = (h, "%s %s" % (n, lab))
    return worst[0] <= 0.005, "max vertex Hausdorff %.5f (%s) (<=0.005)" % (worst[0], worst[1] or "all windows")
def bump(T, X0, amt=0.02, r=0.30, ymax=2.0):
    b = dict(T); tb = body(T["Fuselage-1"]); m = (np.abs(tb[..., 0]-X0) < 1.0) & (np.abs(tb[..., 1]) < ymax) & (tb[..., 2] <= 40)
    p = tb[m][tb[m][:, 2].argmax()]; w = np.clip(1-np.linalg.norm(tb-p, axis=-1)/r, 0, 1); tb[..., 2] += amt*w
    b["Fuselage-1"] = (tb@RZ).astype(np.float32); return b

def g(tag, r):
    line("%s: %s - %s" % (tag, "PASS" if r[0] else "FAIL", r[1])); r[0] or FAILS.append(tag)
def cl(tag, r, want_fail=True):
    ok = (not r[0]) == want_fail
    line("  control %s -> %s (expected %s) %s | %s" % (tag, "PASS" if r[0] else "FAIL", "FAIL" if want_fail else "PASS",
                                                        "NEGATIVE CONTROL OK" if ok else "CONTROL BROKEN", r[1])); ok or FAILS.append("ctl "+tag)
R1F1 = loadb(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n8/t2/r1f1/stl"))
RT133 = loadb(RUN.parent/"ctl/k2_rt133/stl")
line("N9 CAD gates on %s" % RUN)
z0 = k1(TD, N6, 268.50, 270.55, 0.005); line("Z0 pre-check t1r2d vs N6 X 268.50-270.50: %s - %s" % ("PASS" if z0[0] else "FAIL", z0[1])); z0[0] or FAILS.append("Z0")
g("K1 cone is N6 X 269.50-279.00", k1(R1, N6)); cl("K1 N6 side +0.03 radial bump at X 272", k1(R1, bump(N6, 272.0, 0.03)))
g("K2 dome r_N9 (white+alloy)", k2(R1)); cl("K2 same dome built with r_end 1.33", k2(RT133))
g("K3 no creases (F1+F3 skin X 268.50-281.40)", k3(R1)); cl("K3 R1-F1 dome (sigma 0)", k3(R1F1))
line("  info K3 measure on N6 itself: %s" % k3(N6)[1]); line("  info K4 measure on N6 itself: %s" % k4(N6)[1])
g("K4 no shelf", k4(R1)); cl("K4 t1r2d", k4(TD))
g("G-ZONE", gzone(R1))
cl("G-ZONE bump 0.02 X 100", gzone(bump(R1, 100.0))); cl("G-ZONE bump 0.02 X 268.5", gzone(bump(R1, 268.5)))
cl("G-ZONE bump 0.02 X 275", gzone(bump(R1, 275.0)), want_fail=False)
line("CAD GATES %s%s" % ("ALL PASS" if not FAILS else "FAIL: ", ", ".join(FAILS)))
(RUN/"gates_cad.txt").write_text("\n".join(OUTL)+"\n")
