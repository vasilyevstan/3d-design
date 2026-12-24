"""W-SKIN v7 (S3/N11-lead-fixes.md, Amendment C05-WSKIN-2, binding). Own-CAD fidelity, whole plate, no zones/domains.
CAD = the exact staged meshes of the sliced 3MF (normal parts only; support_blocker/modifier parts excluded), placed with the full
build-item x component transforms (bed frame = G-code frame; checked: median |sd| of exterior edges is printed).
Edges: every outer-wall sample (0.10 mm along the path, G2/G3 expanded at 0.05), both envelope edges c +- n w/2 (LINE_WIDTH);
the exterior edge is the one with the larger outward signed distance to the plate CAD union (sd = max over parts, outward +).
Class: candidate edge -> closest point on the candidate CAD -> unsigned distance of that point to the N10 CAD surface; > 0.02 =
ITEM edge (scored by its item gate; listed in clusters), else N10-SKIN edge (scored here).  N10 edges are all N10-skin.
Score: window = Euclidean 3.0 in the layer plane (a superset of +-3.0 arc) on layers +-1; centres = every v6 event plus a whole-plate
sweep (candidate and N10 skin edges thinned to 1.0 mm cells per layer).  PASS iff for every window cand_out <= n10_out + 0.02,
cand_in <= n10_in + 0.02, every candidate N10-skin edge |d| <= 0.30, and no window with N10 edges but no candidate edge (missing).
Window maxima use 0.2 mm cell maxima (cells whose centre is within 3.0 + 0.1415 count: superset, both plates alike).
usage: wskin7.py P1A|P2 CAND.3mf CAND.gcode.3mf:plate N10.3mf N10.gcode.3mf:plate LABEL [--ctl K-BUMP|K-DENT|K-RUNOUT|K-ADJ|K-TIP] [--events v6.json v6.log]"""
import sys, re, json, math, zipfile, collections, time, numpy as np, igl
from scipy.spatial import cKDTree
A = sys.argv; PL, C3, CG, R3, RG, LAB = A[1:7]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
EVJ = (A[A.index("--events") + 1], A[A.index("--events") + 2]) if "--events" in A else None
T1D = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/t1/"
t0 = time.time()
def log(*a): print("[%5.0fs]" % (time.time() - t0), *a, flush=True)
# ---------------- CAD from the staged 3MF
def M34(s): v = np.array(s.split(), float); return np.r_[np.c_[v[:9].reshape(3, 3), np.zeros(3)].T[:3], [v[9:12]]] if False else (v[:9].reshape(3, 3), v[9:12])
def cad(f3):
    Z = zipfile.ZipFile(f3); mm = Z.read("3D/3dmodel.model").decode(); ms = Z.read("Metadata/model_settings.config").decode()
    sub = {m.group(1): m.group(2) for m in re.finditer(r'<part id="(\d+)" subtype="([^"]+)"', ms)}
    objs = {}
    for fn in [n for n in Z.namelist() if n.startswith("3D/Objects/")]:
        s = Z.read(fn).decode()
        for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<mesh>\s*<vertices>(.*?)</vertices>\s*<triangles>(.*?)</triangles>', s, re.S):
            V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', m.group(2)), float)
            F = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', m.group(3)), int); objs[("/" + fn, m.group(1))] = (V, F)
    items = {m.group(1): M34(m.group(2)) for m in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', mm)}
    parts = []
    for m in re.finditer(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', mm, re.S):
        Ri, ti = items[m.group(1)]
        for c in re.finditer(r'p:path="([^"]+)" objectid="(\d+)"(?:[^>]*transform="([^"]+)")?', m.group(2)):
            if sub.get(c.group(2), "normal_part") != "normal_part": continue
            V, F = objs[(c.group(1), c.group(2))]; Rc, tc = M34(c.group(3)) if c.group(3) else (np.eye(3), np.zeros(3))
            W = (V @ Rc + tc) @ Ri + ti; parts.append((c.group(2), W, F))
    return parts
PC, PR = cad(C3), cad(R3)
log("CAD parts cand %s, N10 %s" % ([(p[0], len(p[2])) for p in PC], [(p[0], len(p[2])) for p in PR]))
def sdu(parts, P):   # union signed distance, outward positive; also the closest point on the union-max part
    best = np.full(len(P), -np.inf); CP = np.zeros_like(P)
    for _, V, F in parts:
        s, _, c = igl.signed_distance(P, V, F, igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[:3] if False else _sd(P, V, F)
        k = -s > best; best[k] = -s[k]; CP[k] = c[k]
    return -best, CP
def _sd(P, V, F):
    r = igl.signed_distance(np.ascontiguousarray(P), np.ascontiguousarray(V), np.ascontiguousarray(F), sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)
    return r[0], r[1], r[2]
VR = np.concatenate([p[1] for p in PR]); FR = np.concatenate([p[2] + o for p, o in zip(PR, np.cumsum([0] + [len(p[1]) for p in PR[:-1]]))])
def dN10(P): return np.sqrt(igl.point_mesh_squared_distance(np.ascontiguousarray(P), VR, FR)[0])
# ---------------- G-code outer walls
def read(d):
    fz, kp = d.rsplit(":", 1); raw = zipfile.ZipFile(fz).read("Metadata/plate_%s.gcode" % kp).decode(errors="ignore")
    out = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; w = 0.42; tool = 0
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
        v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        if role == "outer wall" and "E" in v and float(v["E"]) > 0 and np.linalg.norm(n - xy) > 1e-9:
            if l.startswith(("G2", "G3")):
                c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy - c); cw = l.startswith("G2")
                a0 = math.atan2(*(xy - c)[::-1]); a1 = math.atan2(*(n - c)[::-1]); da = (a1 - a0) % (2 * math.pi); da = da - 2 * math.pi if cw else da
                k = max(2, int(abs(da) * r / 0.05) + 1); ang = a0 + da * np.linspace(0, 1, k); P = c + r * np.c_[np.cos(ang), np.sin(ang)]
            else: P = np.r_[[xy], [n]]
            for p0, p1 in zip(P[:-1], P[1:]):
                dd = p1 - p0; L = np.linalg.norm(dd)
                if L < 1e-9: continue
                u = dd / L; k = max(2, int(L / 0.10) + 1); s = np.linspace(0, 1, k)[:-1] if k > 2 else np.array([0.0])
                Q = p0 + dd * s[:, None]; out[z].append(np.c_[Q, np.tile([-u[1], u[0]], (len(Q), 1)), np.full(len(Q), w), np.full(len(Q), tool)])
        xy = n
    return {z: np.concatenate(v) for z, v in out.items()}
def edges(M, parts):
    Z = sorted(M); rows = []
    for z in Z: S = M[z]; rows.append(np.c_[S, np.full(len(S), z)])
    S = np.concatenate(rows); C, N, W = S[:, :2], S[:, 2:4], S[:, 4]
    E1 = np.c_[C + N * (W / 2)[:, None], S[:, 6]]; E2 = np.c_[C - N * (W / 2)[:, None], S[:, 6]]
    s1, c1 = sdu(parts, E1); s2, c2 = sdu(parts, E2); o = s1 >= s2
    E = np.where(o[:, None], E1, E2); d = np.where(o, s1, s2); CP = np.where(o[:, None], c1, c2); Nv = np.where(o[:, None], N, -N)
    return E, d, CP, Nv, S[:, 5]
MC, MR = read(CG), read(RG); log("G-code read: cand %d layers, N10 %d layers" % (len(MC), len(MR)))
EC, DC, CPC, NC, TC = edges(MC, PC); log("cand edges %d, median |d| %.4f" % (len(EC), np.median(np.abs(DC))))
ER, DR, _, NR, _ = edges(MR, PR); log("N10 edges %d, median |d| %.4f" % (len(ER), np.median(np.abs(DR))))
dn = dN10(CPC); ITEM = dn > 0.02; log("cand item edges %d (%.2f%%)" % (ITEM.sum(), 100 * ITEM.mean()))
# ---------------- body frames (for control targets and reporting), from W-SKIN v6
src = open(T1D + "c05/wskin6_aft.py").read(); cut = src.index("def bedxy"); sv = sys.argv
sys.argv = ["wskin6_aft.py", "x", "y", "z", "--plate", PL]; G = {"__name__": "wsk"}; exec(compile(src[:cut], "wskin6_aft_defs", "exec"), G); sys.argv = sv
body, L1, L2, SP2 = G["body"], G["L1"], G["L2"], G["SP2"]
def stab(side): TD = SP2["tail_detail"]["Stabilizer-" + side]; return np.array(TD["R"]), np.array(TD["t"])
def to_body(E):
    E = np.atleast_2d(np.asarray(E, float))
    if PL == "P1A": m = E - np.asarray(G["OFFA"]); cR = math.sqrt(0.5); return np.c_[cR * (m[:, 0] + m[:, 1]), cR * (m[:, 1] - m[:, 0]), m[:, 2]]
    qL = (E - stab("L")[1]) @ stab("L")[0].T; qR = (E - stab("R")[1]) @ stab("R")[0].T
    return np.where((qR[:, 1] > 0)[:, None] & (np.abs(qR[:, 2] - 42) < 15)[:, None], qR, qL)
def to_bed(b, side=None):
    if PL == "P1A":
        OF = G["OFFA"]; cR = math.sqrt(0.5); m0 = cR * (b[0] - b[1]); m1 = cR * (b[0] + b[1]); return np.array([m0, m1, b[2]]) + OF
    R_, t_ = stab(side); return b @ R_ + t_
if "--dump" in A:   # final-bound visibility (evvis.py): outer-wall edge samples of both slices in the body frame
    ER_, DR_, _, NR_, _ = ER, DR, None, NR, None   # C05-WSKIN-3: reuse the N10 edges (was recomputed), vectorised layer heights
    def _lh(E):
        zs = np.unique(E[:, 2]); h = np.diff(np.r_[0.0, zs]); return h[np.searchsorted(zs, E[:, 2])]
    np.savez_compressed(A[A.index("--dump") + 1], BC=to_body(EC), NCb=to_body(EC + np.c_[NC, np.zeros(len(NC))]) - to_body(EC), HC=_lh(EC), ITEM=ITEM, DC=DC,
                        BR=to_body(ER_), NRb=to_body(ER_ + np.c_[NR_, np.zeros(len(NR_))]) - to_body(ER_), HR=_lh(ER_), ECbed=EC, ERbed=ER_, DR=DR_)
    log("dumped"); sys.exit(0)
# ---------------- controls (move candidate exterior edges along the outward in-plane normal, then re-measure)
Z = sorted(set(EC[:, 2])); ZI = {z: i for i, z in enumerate(Z)}
if CTL:
    if CTL in ("K-BUMP", "K-DENT"): tb = to_bed(np.array([329.0, 0.0, 49.0])); off = 0.10 if CTL == "K-BUMP" else -0.10; ln = 2.0; skin_only = False
    elif CTL == "K-ADJ": tb = to_bed(np.array([332.5, 0.0, 55.6])); off = 0.10; ln = 2.0; skin_only = True
    elif CTL == "K-TIP": tb = to_bed(np.array([359.8, 71.1, 45.5]), "R"); off = 0.10; ln = 2.0; skin_only = False
    elif CTL == "K-RUNOUT":
        e = np.array(L2[[L["item"] for L in L2].index("T5R")]["pts"]); u = (e[-1] - e[-2]) / np.linalg.norm(e[-1] - e[-2])
        tb = to_bed(e[-1] + 2.0 * u, "R"); off = -0.10; ln = 1.0; skin_only = False
    zl = sorted(Z, key=lambda z: abs(z - tb[2]))[:3]
    sel = np.isin(EC[:, 2], zl) & (np.linalg.norm(EC[:, :2] - tb[:2], axis=1) <= ln / 2)
    if skin_only: sel &= ~ITEM
    if CTL == "K-ADJ" and sel.sum() == 0: sel = np.isin(EC[:, 2], zl) & (np.linalg.norm(EC[:, :2] - tb[:2], axis=1) <= 1.0) & ~ITEM
    Em = EC[sel].copy(); Em[:, :2] += off * NC[sel]; dm, cpm = sdu(PC, Em); DC = DC.copy(); DC[sel] = dm; ITEM = ITEM.copy(); ITEM[sel] = dN10(cpm) > 0.02
    if CTL in ("K-BUMP", "K-DENT", "K-TIP", "K-RUNOUT"): ITEM[sel] = False   # planted on skin: scored as skin
    CTLC = (tb, zl, int(sel.sum())); log("control %s at bed %s layers %s: %d edges moved %+.2f" % (CTL, tb.round(3).tolist(), zl, sel.sum(), off))
# ---------------- windows
def cells(E, d, keep):
    E, d = E[keep], d[keep]; key = np.c_[np.floor(E[:, :2] / 0.2).astype(np.int64), E[:, 2:3] * 1000].astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    mo = np.full(len(u), -np.inf); mi = np.full(len(u), -np.inf); np.maximum.at(mo, inv, d); np.maximum.at(mi, inv, -d)
    return (u[:, :2] + 0.5) * 0.2, u[:, 2] / 1000.0, mo, mi
cC = cells(EC, DC, ~ITEM); cR_ = cells(ER, DR, np.ones(len(ER), bool)); cA = cells(EC, DC, np.ones(len(EC), bool))
def bylayer(c):
    out = collections.defaultdict(list)
    for i, z in enumerate(c[1]): out[round(z, 3)].append(i)
    return {z: np.array(v) for z, v in out.items()}
LC, LR, LA = bylayer(cC), bylayer(cR_), bylayer(cA)
centres = []
for c in (cC, cR_):
    k1 = np.c_[np.floor(c[0] / 1.0), c[1] * 1000].astype(np.int64); _, first = np.unique(k1, axis=0, return_index=True)
    centres.append(np.c_[c[0][first], c[1][first]])
EVC = []
if EVJ:
    J = json.load(open(EVJ[0])); EVB = [(e["z"], e["body"], e["max"]) for e in J["events_big"]]
    for l in open(EVJ[1]):
        m = re.search(r"top >0.055: d ([\d.]+) layer z ([\d.]+) body \[([-\d., ]+)\]", l)
        if m: EVB.append((float(m.group(2)), [float(x) for x in m.group(3).split(",")], float(m.group(1))))
    ch = J["chain"]
    for z, b, v in EVB:
        zz = min(Z, key=lambda q: abs(q - z)); bb = to_bed(np.array(b)) if PL == "P1A" else np.array(b); EVC.append((bb[0], bb[1], zz, v, b))
    if ch[0] >= 3:
        zc = ch[1][0]; i0 = Z.index(min(Z, key=lambda q: abs(q - zc)))
        for zz in Z[max(0, i0 - int(ch[0]) - 1): i0 + 1]: EVC.append((ch[1][1], ch[1][2], zz, "chain", ch[1]))
CEN = np.concatenate(centres + ([np.array([e[:3] for e in EVC], float)] if EVC else []))
if CTL: CEN = np.r_[CEN, [[CTLC[0][0], CTLC[0][1], z] for z in CTLC[1]]]
CEN[:, 2] = [min(Z, key=lambda q: abs(q - z)) if z not in ZI else z for z in CEN[:, 2]] if len(CEN) < 5000 else CEN[:, 2]
log("windows: %d centres (%d v6 event centres)" % (len(CEN), len(EVC)))
TREES = {}
def tree(Ld, c, z):
    key = (id(c), z)
    if key not in TREES:
        idx = np.concatenate([Ld[zz] for zz in Z[max(0, ZI[z] - 1): ZI[z] + 2] if zz in Ld]) if z in ZI and any(zz in Ld for zz in Z[max(0, ZI[z] - 1): ZI[z] + 2]) else np.zeros(0, int)
        TREES[key] = (cKDTree(c[0][idx]) if len(idx) else None, idx)
    return TREES[key]
R_W = 3.0 + 0.1415
res = []
bycz = collections.defaultdict(list)
for i, (x, y, z) in enumerate(CEN):
    if z in ZI: bycz[z].append(i)
fails = []; worst = dict(out=-9, inn=-9); n_ok = 0
for z, ii in bycz.items():
    P = CEN[ii, :2]
    tc, ic = tree(LC, cC, z); tr, ir = tree(LR, cR_, z); ta, ia = tree(LA, cA, z)
    qc = tc.query_ball_point(P, R_W) if tc else [[] for _ in ii]; qr = tr.query_ball_point(P, R_W) if tr else [[] for _ in ii]
    qa = ta.query_ball_point(P, R_W) if ta else [[] for _ in ii]
    for j, k in enumerate(ii):
        co = cC[2][ic[qc[j]]].max() if len(qc[j]) else None; ci = cC[3][ic[qc[j]]].max() if len(qc[j]) else None
        ro = cR_[2][ir[qr[j]]].max() if len(qr[j]) else 0.0; ri = cR_[3][ir[qr[j]]].max() if len(qr[j]) else 0.0
        if co is None:
            if len(qr[j]) and not len(qa[j]): fails.append(dict(bed=[round(float(v), 3) for v in CEN[k]], why="missing: N10 edges, no candidate edge")); continue
            n_ok += 1; continue
        ok = co <= max(ro, 0) + 0.02 + 1e-9 and ci <= max(ri, 0) + 0.02 + 1e-9 and max(co, ci) <= 0.30
        worst["out"] = max(worst["out"], co - max(ro, 0)); worst["inn"] = max(worst["inn"], ci - max(ri, 0))
        if ok: n_ok += 1
        else: fails.append(dict(bed=[round(float(v), 3) for v in CEN[k]], cand_out=round(co, 4), cand_in=round(ci, 4), n10_out=round(ro, 4), n10_in=round(ri, 4)))
# ---------------- report
for f in fails:
    f["body"] = to_body(f["bed"])[0].round(2).tolist()
cl = []   # failing windows clustered (layer-adjacent, 2.0 in-plane)
for f in sorted(fails, key=lambda f: (f["bed"][2], f["bed"][0])):
    for c in cl:
        if abs(c["z1"] - f["bed"][2]) <= 0.25 and np.linalg.norm(np.array(c["xy"]) - f["bed"][:2]) <= 3.0: c["n"] += 1; c["z1"] = f["bed"][2]; c["worst"] = max(c["worst"], f.get("cand_out", 9) - f.get("n10_out", 0), f.get("cand_in", 9) - f.get("n10_in", 0)); c["xy"] = f["bed"][:2]; break
    else: cl.append(dict(z0=f["bed"][2], z1=f["bed"][2], xy=f["bed"][:2], n=1, body=f["body"], first=f, worst=max(f.get("cand_out", 9) - f.get("n10_out", 0), f.get("cand_in", 9) - f.get("n10_in", 0))))
for c in cl: print("FAILCLUSTER %s z %.2f-%.2f n %d body %s worst excess %.4f first %s" % (LAB, c["z0"], c["z1"], c["n"], c["body"], c["worst"], json.dumps(c["first"])))
# item-edge clusters (excluded, listed)
Ei = EC[ITEM]
if len(Ei):
    key = np.c_[np.floor(Ei[:, :2] / 3.0), np.floor(Ei[:, 2] / 3.0)].astype(np.int64); u, inv = np.unique(key, axis=0, return_inverse=True)
    import scipy.sparse.csgraph as cg, scipy.sparse as sp
    tu = cKDTree(u); pairs = tu.query_pairs(1.5, output_type="ndarray"); g = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(u), len(u)))
    nc, lab = cg.connected_components(g, directed=False); labe = lab[inv.ravel()]
    for c in range(nc):
        P = Ei[labe == c]; bb = to_body(P)
        print("ITEMEDGES %s cluster %d: %d edges, bed z %.2f-%.2f, body bbox %s..%s" % (LAB, c, len(P), P[:, 2].min(), P[:, 2].max(), bb.min(0).round(1).tolist(), bb.max(0).round(1).tolist()))
skin_abs = float(np.abs(DC[~ITEM]).max())
evrows = []
for x, y, z, v, b in EVC:
    hit = [f for f in fails if abs(f["bed"][2] - z) < 1e-6 and abs(f["bed"][0] - x) < 1e-3 and abs(f["bed"][1] - y) < 1e-3]
    evrows.append((z, b, v, "FAIL" if hit else "PASS", hit[0] if hit else None))
for r in evrows: print("V6EVENT %s z %.2f v6 %s %s -> %s %s" % (LAB, r[0], r[1], r[2], r[3], json.dumps(r[4]) if r[4] else ""))
ok = not fails
txt = ("W-SKIN v7 %s (%s): own-CAD fidelity, %d windows (%d v6 event centres), cand edges %d (N10-skin %d, item %d excluded in %s clusters), "
       "N10 edges %d; median |d| cand %.4f N10 %.4f; worst excess out %+.4f in %+.4f (limit +0.02); max |d| skin %.4f (limit 0.30); failing windows %d in %d clusters"
       % (LAB, PL, len(CEN), len(EVC), len(EC), (~ITEM).sum(), ITEM.sum(), nc if len(Ei) else 0, len(ER), np.median(np.abs(DC)), np.median(np.abs(DR)), worst["out"], worst["inn"], skin_abs, len(fails), len(cl)))
if CTL: print("CONTROL %s %s -> %s" % (CTL, txt, "PASS" if ok else "FAIL (as required)")); print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
else: print("GATE %s -> %s" % (txt, "PASS" if ok else "FAIL"))
json.dump(dict(fails=fails, clusters=[{k: v for k, v in c.items() if k != "first"} for c in cl]), open(T1D + "ws/r/v7-%s%s.json" % (LAB, "-" + CTL if CTL else ""), "w"), indent=0, default=float)
log("done")
