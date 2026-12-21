"""N4 C-G2 (deposited): white posts / charcoal panes at the FIRST exposed deposit on the re-sliced P1.
usage: cg2.py FAIR_DIR [--controls]
Per band layer (model layer-centre Z in [18.77, 20.37]): horizontal rays toward (12,0,zc) at 0.04 deg (<= 0.0084 mm
pitch on the OML) give the CAD OML point and in-plane normal; each ray is walked inward from +0.05 to -0.40 (in-plane
depth) through per-tool bead capsules (path buffered by its deposited half-width); the first tool met is the exposed
colour, none within 0.40 = no exposed deposit. Runs are named by the CAD pane body the ray hits (L1..R3)."""
import sys; from pathlib import Path as _P; sys.path[:0] = [str(_P(__file__).resolve().parent), str(_P(__file__).resolve().parents[1])]
import io, json, time, zipfile
import numpy as np, shapely as sh
from pathlib import Path
from c3_detail import read, ref
from c2_exposure import Mesh
from coupon_paths import parse_gcode
sys.path.insert(0, str(Path(__file__).parent))
from cg1 import load, bodies, BOX
t0 = time.time()
SILL, BROW, DEPTH, WHITE, CHAR = 18.77, 20.37, .40, 0, 1
POST = {"C": ("L1", "R1"), "L12": ("L2", "L1"), "L23": ("L3", "L2"), "R12": ("R1", "R2"), "R23": ("R2", "R3")}
fair = Path(sys.argv[1]); rec = read(fair/"body-plate"/"slices.json"); off = np.array(rec["offset"])
proj = ref(*rec["passes"][-1]["project"])[0]
opt = lambda k: sys.argv[sys.argv.index(k)+1] if k in sys.argv else None
if opt("--gcode3mf"):   # N4-F1: the packed P1 member of the all-plates file (model placed as in the gated slice)
    import hashlib
    proj = Path(opt("--gcode3mf")); print("packed", proj, "sha256", hashlib.sha256(proj.read_bytes()).hexdigest(), flush=True)
with zipfile.ZipFile(proj) as z, z.open("Metadata/plate_1.gcode") as s:
    layers, _ = parse_gcode(io.TextIOWrapper(s))
band = [L for L in layers if SILL <= L.z-L.h/2-off[2] <= BROW]
print("project", proj, "band layers", len(band), [round(L.z-L.h/2-off[2], 3) for L in band], flush=True)
S = load(fair); v1, f1 = S["1"]; v2, f2 = S["2"]
fl, comp = bodies(v2, f2)
names = {}
for sg, side in ((-1, "L"), (1, "R")):
    for i, c in enumerate(sorted([c for c, m in comp.items() if np.sign(m[1]) == sg], key=lambda c: comp[c][0])): names[c] = side+str(i+1)
k1 = (v1[f1][:, :, 0].min(1) < 13); k2 = (v2[f2][:, :, 0].min(1) < 13)
tris = np.r_[v1[f1[k1]], v2[f2[k2]]].astype(float); cid = np.r_[np.full(k1.sum(), -1), fl[k2]]
T = Mesh(tris, "cg2"); N = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
th = np.deg2rad(np.arange(-100., 100.0001, .04))

def geometry(L):
    zc = L.z-L.h/2-off[2]; c = np.array([12., 0., zc])
    a = c+30*np.c_[-np.cos(th), np.sin(th), np.zeros(len(th))]; b = np.repeat(c[None], len(th), 0)
    fr, i = T.rays(a, b); ok = (i >= 0)
    P = a+fr[:, None]*(b-a); ok &= BOX(P)
    n = N[np.maximum(i, 0)][:, :2]; n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-12)
    lab = np.array([names.get(int(cid[j]), "W") if o else "-" for j, o in zip(i, ok)])
    return zc, P[ok], n[ok], lab[ok]

def deposits(L):
    lo, hi = np.array([-1., -8.])+off[:2], np.array([12.5, 8.])+off[:2]; G = {}
    for b in L.beads:
        if b.auxiliary: continue
        x, y, X, Y = b.bbox
        if X < lo[0] or x > hi[0] or Y < lo[1] or y > hi[1]: continue
        G.setdefault(b.tool, []).append(b.path.buffer(b.radius, quad_segs=8))
    return {t: sh.union_all(g) for t, g in G.items()}

def exposed(P, n, G):
    s = np.arange(.05, -DEPTH-1e-9, -.005); Q = P[:, None, :2]+s[None, :, None]*n[:, None, :]+off[:2]
    first = np.full(len(P), len(s)); tool = np.full(len(P), -1)
    for t, g in G.items():
        sh.prepare(g); ins = sh.contains_xy(g, Q[..., 0].ravel(), Q[..., 1].ravel()).reshape(Q.shape[:2])
        k = np.where(ins.any(1), ins.argmax(1), len(s)); better = k < first; first[better] = k[better]; tool[better] = t
    return tool, np.where(tool >= 0, -s[np.minimum(first, len(s)-1)], np.nan)

# N4-F1 (final lead ruling, challenger correction): the 0.030 seam rule is WITHDRAWN (it passed a 0.020 strip and a
# 0.014 slot). Edge allowance 0.010 and the post width is the contiguous exposed-white run itself (boundary midpoint to
# midpoint). Diagnostic (not the gate): the stricter reading "one white run, and each end's non-white chord <= 0.010".
SEAM, WMIN, WMAX = .010, .45, .65

def measure(rows):
    pane = {}; posts = {k: [] for k in POST}; bridges = []; gaps = []; strict = []
    for zc, P, n, lab, tool, dep in rows:
        ch = tool == CHAR; runs = []; j = 0
        while j < len(ch):
            if ch[j]:
                e = j
                while e+1 < len(ch) and ch[e+1]: e += 1
                ll = lab[j:e+1]; ll = ll[np.char.startswith(ll, "L") | np.char.startswith(ll, "R")]
                u, cnt = np.unique(ll, return_counts=True) if len(ll) else ([], [])
                if len([c for c in cnt if c >= 3]) > 1: bridges.append((round(zc, 3), dict(zip(map(str, u), map(int, cnt)))))
                runs.append((j, e, str(u[np.argmax(cnt)]) if len(cnt) else None)); j = e+1
            else: j += 1
        byn = {}
        for s, e, nm in runs:
            if nm and (nm not in byn or e-s > byn[nm][1]-byn[nm][0]): byn[nm] = (s, e)
        for nm in byn: pane.setdefault(nm, set()).add(round(zc, 3))
        edge = lambda a, b: (P[a, :2]+P[b, :2])/2
        for key, (A, B) in POST.items():
            if key.endswith("23") and zc > 20.05: continue
            if A in byn and B in byn and byn[B][0] > byn[A][1]:
                ea, sb = byn[A][1], byn[B][0]; mid = tool[ea+1:sb]
                E = (P[ea:sb, :2]+P[ea+1:sb+1, :2])/2          # E[i]: boundary between rays ea+i and ea+i+1
                w = np.r_[False, mid == WHITE, False]; st = np.where(~w[:-1] & w[1:])[0]; en = np.where(w[:-1] & ~w[1:])[0]-1
                # edge allowance (challenger's correction, as approved): window rays within SEAM arc of the first / last
                # window ray may be non-white; every other window ray must be white; the width is the contiguous white run
                # that holds them (forgiven rays and flecks are NOT counted in the width)
                arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[ea+1:sb, :2], axis=0), axis=1))] if len(mid) else np.zeros(0)
                keep = (arc > SEAM) & (arc < arc[-1]-SEAM) if len(mid) else np.zeros(0, bool)
                if len(st):
                    ks = np.where(keep)[0]
                    hold = [r for r in range(len(st)) if len(ks) and st[r] <= ks.min() and ks.max() <= en[r]]
                    r = hold[0] if hold else int(np.argmax(en-st)); s0, e0 = st[r], en[r]
                    width = float(np.linalg.norm(E[e0+1]-E[s0]))
                    cont = bool(hold) or (not keep.any() and len(st) == 1)
                    span = (float(np.linalg.norm(E[s0]-E[0])), float(np.linalg.norm(E[-1]-E[e0+1])), len(st))
                else:
                    width, cont, span = 0., False, (np.inf, np.inf, 0)
                if not cont: gaps.append((key, round(zc, 3), np.unique(mid).tolist()))
                if span[2] != 1 or max(span[:2]) > SEAM: strict.append((key, round(zc, 3), span[2], round(span[0], 4), round(span[1], 4)))
                posts[key].append((round(zc, 3), width, cont))
            else: posts[key].append((round(zc, 3), None, False)); gaps.append((key, round(zc, 3), "missing"))
    fails = []
    for key, r in posts.items():
        w = [x for _, x, c in r if x is not None]
        if not r or any(not c for _, _, c in r) or not w or min(w) < WMIN or max(w) > WMAX:
            fails.append("post %s width %s..%s cont %d/%d" % (key, round(min(w), 3) if w else None, round(max(w), 3) if w else None,
                                                          sum(c for _, _, c in r), len(r)))
    for nm in ("L1", "L2", "L3", "R1", "R2", "R3"):
        k = len(pane.get(nm, ()))
        if k < len(rows)-1: fails.append("pane %s charcoal %d/%d" % (nm, k, len(rows)))
    if bridges: fails.append("bridges %d" % len(bridges))
    summ = {key: (round(min([x for _, x, _ in r if x is not None], default=np.nan), 3),
                  round(max([x for _, x, _ in r if x is not None], default=np.nan), 3), "%d/%d" % (sum(c for _, _, c in r), len(r)))
            for key, r in posts.items()}
    return dict(posts=summ, panes={k: len(v) for k, v in sorted(pane.items())}, bridges=bridges[:5], gaps=gaps[:8], fails=fails,
                diag_single_run_and_end_chord_le_seam=dict(rows_failing=len(strict), rows=strict[:8]))

geo = [geometry(L) for L in band]; dep = [deposits(L) for L in band]
print("tools in band", sorted({t for G in dep for t in G}), "geometry %.1fs" % (time.time()-t0), flush=True)

def run(D):
    return measure([(zc, P, n, lab)+exposed(P, n, G) for (zc, P, n, lab), G in zip(geo, D)])

res = run(dep); ok = not res["fails"]
print("C-G2 (edge allowance %.3f, width = contiguous exposed-white run, %.2f..%.2f)" % (SEAM, WMIN, WMAX), "PASS" if ok else "FAIL", json.dumps(res), flush=True)
out = dict(project=[str(proj)], band=[g[0] for g in geo], gate=res, ok=ok)
if "--controls" in sys.argv:
    # zones from the measured post R1-2 rays (white between R1 and R2)
    def post_rays(k):
        zc, P, n, lab = geo[k]; tool, _ = exposed(P, n, dep[k])
        r1 = np.where((lab == "R1") & (tool == CHAR))[0]; r2 = np.where((lab == "R2") & (tool == CHAR))[0]
        a, b = r1.max(), r2.min(); return P[a+1:b, :2], n[a+1:b], P[b:, :2][:40], n[b:][:40], P[b:, :2]
    def strip(Pp, nn, d0, d1):
        return sh.union_all([sh.LineString([p+d0*q+off[:2], p-d1*q+off[:2]]).buffer(.006) for p, q in zip(Pp, nn)])
    def swap(D, k, Z, frm, to):
        G = dict(D[k]); moved = sh.intersection(G[frm], Z); G[frm] = sh.difference(G[frm], Z)
        if to is not None: G[to] = sh.union(G[to], moved if to != "skin" else Z)
        return G
    C = {}
    D1 = [swap(dep, k, strip(*post_rays(k)[:2], .05, .60).buffer(.02), WHITE, CHAR) for k in range(len(band))]
    C["post_R12_deleted"] = run(D1)
    D2 = []
    for k in range(len(band)):
        Pp, nn = post_rays(k)[:2]; Z = strip(Pp, nn, .05, .45).buffer(.02); G = dict(dep[k])
        G[WHITE] = sh.difference(G[WHITE], Z); G[CHAR] = sh.union(G[CHAR], Z); D2.append(G)
    C["white_buried_0.45_under_charcoal_skin"] = run(D2)
    mid = len(band)//2; D3 = list(dep); Pp, nn = post_rays(mid)[:2]
    G = dict(dep[mid]); G[WHITE] = sh.difference(G[WHITE], strip(Pp, nn, .05, .45).buffer(.02)); D3[mid] = G
    C["one_course_clipped_z%.3f" % geo[mid][0]] = run(D3)
    D4 = []
    for k in range(len(band)):
        Pp, nn, Q2, n2, _ = post_rays(k); keep = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q2, axis=0), axis=1))] <= .20
        Z = strip(Q2[keep], n2[keep], .05, .95).buffer(.004); G = dict(dep[k])
        G[CHAR] = sh.difference(G[CHAR], Z); G[WHITE] = sh.union(G[WHITE], sh.intersection(Z, dep[k][CHAR])); D4.append(G)
    C["post_R12_widened_0.20_from_R2"] = run(D4)
    # seam-rule controls (04:0x): a void wider than the seam at the post edge, and a narrow void inside the post
    def void(lo_, hi_, mid_=False):
        D5 = []
        for k in range(len(band)):
            Pp, nn = post_rays(k)[:2]; a_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pp, axis=0), axis=1))]
            if mid_: a_ = a_-a_[-1]/2
            sel = (a_ >= lo_) & (a_ <= hi_); D5.append(swap(dep, k, strip(Pp[sel], nn[sel], .05, .60), WHITE, None))
        return run(D5)
    C["void_0.06_at_post_R12_edge"] = void(0., .06)
    C["void_0.02_inside_post_R12"] = void(-.01, .01, True)
    C["void_0.02_at_post_R12_edge"] = void(0., .02)
    # N4-F1: a strip / slot through BOTH tool footprints (all scanned depth), centred on the R1|post-R12 boundary, layer Z19.571
    def through(wd):
        k = int(np.argmin([abs(g[0]-19.571) for g in geo])); zc, P, n, lab = geo[k]; tool, _ = exposed(P, n, dep[k])
        a = np.where((lab == "R1") & (tool == CHAR))[0].max()
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; e = (arc[a]+arc[a+1])/2
        at = lambda s_: (np.array([np.interp(s_, arc, P[:, 0]), np.interp(s_, arc, P[:, 1])]),
                         (lambda v: v/np.linalg.norm(v))(np.array([np.interp(s_, arc, n[:, 0]), np.interp(s_, arc, n[:, 1])])))
        (p0, n0), (p1, n1) = at(e-wd/2), at(e+wd/2)
        Z = sh.Polygon([p0+.05*n0+off[:2], p1+.05*n1+off[:2], p1-.60*n1+off[:2], p0-.60*n0+off[:2]])
        D = list(dep); D[k] = {t: sh.difference(g, Z) for t, g in dep[k].items()}
        print("  control zone z %.3f width %.4f (chord %.4f) at arc %.4f" % (zc, wd, np.linalg.norm(p1-p0), e), flush=True)
        return run(D)
    C["strip_0.020_both_tools_R12_edge_z19.571"] = through(.020)
    C["slot_0.014_both_tools_R12_edge_z19.571"] = through(.014)
    for k, r in C.items():
        print("CONTROL", k, "FAIL (expected)" if r["fails"] else "PASSED - CONTROL BROKEN", r["fails"][:4], flush=True)
    out["controls"] = C; out["controls_ok"] = all(r["fails"] for r in C.values())
    print("NEGATIVE CONTROL OK" if out["controls_ok"] else "NEGATIVE CONTROL BROKEN", flush=True)
(Path(opt("--out")) if opt("--out") else fair/"body-plate"/"cg2.json").write_text(json.dumps(out, indent=1, default=str))
print("t %.1fs" % (time.time()-t0))
if "--dump" in sys.argv:
    for k in range(len(band)):
        zc, P, n, lab = geo[k]; tool, d = exposed(P, n, dep[k])
        for A, B in (("L1", "R1"), ("R1", "R2"), ("R2", "R3")):
            ia = np.where((lab == A))[0]; ib = np.where(lab == B)[0]
            if not len(ia) or not len(ib): continue
            a, b = (ia.max(), ib.min()) if ia.max() < ib.min() else (ib.max(), ia.min())
            s = slice(max(a-25, 0), b+26)
            seq = "".join({0: "w", 1: "c", -1: "."}.get(int(t), "?") for t in tool[s])
            cad = "".join("W" if l == "W" else ("c" if l != "-" else "-") for l in lab[s])
            print("z %.3f %s|%s cad  %s" % (zc, A, B, cad)); print("z %.3f %s|%s dep  %s  cadw %.3f" % (zc, A, B, seq, np.linalg.norm(P[b, :2]-P[a, :2])))
            print("          depth", " ".join("%.2f" % x for x in d[s][20:-20]))
if "--rle" in sys.argv:
    import itertools
    for k in range(len(band)):
        zc, P, n, lab = geo[k]; tool, d = exposed(P, n, dep[k])
        for side in ("R",):
            m = np.char.startswith(lab, side) | ((lab == "W") & (np.sign(P[:, 1]) == (1 if side == "R" else -1)))
            idx = np.where(m)[0]; s = 0; out = []
            cadc = [("c%s" % l[1]) if l != "W" else "W" for l in lab[idx]]; dd = [(int(t)) for t in tool[idx]]
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[idx, :2], axis=0), axis=1))]
            def rle(seq):
                r = []; i = 0
                for key, g in itertools.groupby(range(len(seq)), key=lambda j: seq[j]):
                    g = list(g); r.append("%s:%.2f-%.2f" % (key, arc[g[0]], arc[g[-1]]))
                return " ".join(r)
            print("z %.3f %s CAD %s" % (zc, side, rle(cadc))); print("z %.3f %s DEP %s" % (zc, side, rle(dd)))
if "--dzfit" in sys.argv:
    for k in (0, 6, 12):
        L = band[k]; G = dep[k]; allg = sh.union_all(list(G.values()))
        for dz in (-.2, -.1, 0, .06, .1, .15, .2, .25):
            L2 = type(L)(L.z+dz, L.h); zc, P, n, lab = geometry(L2)
            tool, d = exposed(P, n, {0: allg}); m = (np.abs(P[:, 1]) < 2.5)
            cadb = np.where(np.diff((lab != "W").astype(int)) != 0)[0]
            print("layer %.3f dz %+.2f depth median %.3f  (|y|<2.5)  none %d" % (geo[k][0], dz, np.nanmedian(d[m]), int(np.isnan(d[m]).sum())), flush=True)
