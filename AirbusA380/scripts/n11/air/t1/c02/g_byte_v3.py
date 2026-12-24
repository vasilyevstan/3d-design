"""N11 G-BYTE v3 (S3/N11-lead-gbyte.md + N11-lead-chal-air.md C02, BINDING).
Identity is keyed by object/part name + 3MF item ID, with world-space vertices from the FULL composed 3x4 transform (build item x
component). Baseline = the PUBLISHED N10 release (n10/publish/air/editable-3mf/* for meshes; AirbusA380.gcode.3mf kit 3a9b9d6b for
per-plate G-code), never N11 staging.
  LITERAL : every object that is not edited is world-SHA equal to the published N10 object (P1F, P2 except the stabilizers, P3);
            the N11 staging P2.3mf (item IDs 1000-1006) is also bound: every object's world vertices within 2 float32 ULP of N10.
  GCODE   : each plate's inner G-code is hashed separately against the published pack (P1F plate_1, P3 plate_4 must be identical).
  ULP     : aft colour objects 1-4 and Stabilizer-L/R: unmatched triangles are sampled both ways; every sample OUTSIDE the
            allowance boxes must lie within 2 x ULP_f32(max |body coord|) of the other mesh. Every allowance box is bounded on all
            3 axes: line items = in-plane footprint <= 0.65 AND normal depth (distance to the N10 surface) <= max cutter depth + 0.65;
            T2 notch: X >= 336.5, |Z-87| <= 0.6 AND |Y| <= N10 local half-thickness + 0.65; T7/M5 boxes are 3-axis AABBs.
  COLOUR-XOR: pairwise intersection volume of the aft colour objects N11 <= N10 + 1e-5 mm3.
usage: g_byte_v3.py LABEL [--ctl K1|K2|K3|K4|K5|K6|K6g]"""
import sys, os, json, hashlib, zipfile, math, numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tail_detail as TD, manifold3d as M, w3mf
ROOT = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"; PUB = ROOT + "n10/publish/air/"; E = PUB + "editable-3mf/"; T1 = ROOT + "n11/air/t1/"
N11 = dict(P1F=ROOT + "n10/air/a2/b15/f139c/fore.gcode.3mf", P1A=os.environ.get("GB_P1A_FILE", T1 + os.environ.get("GB_P1A", "run9") + "/aft.gcode.3mf"), P2=os.environ.get("GB_P2_FILE", T1 + "run8/a1/P2/P2.gcode.3mf"), P2S=os.environ.get("GB_P2S_FILE", T1 + "run8/a1/P2/P2.3mf"), P3=ROOT + "n10/air/a1/P3/P3.gcode.3mf")
TOT_REF = float(os.environ.get("GB_TOT_REF", "nan"))   # C05-WSKIN-2 addendum: N10-repro outside-box total (base-a0 vs the N10 pack)
N10 = dict(P1F=E + "P1F-fore-body.3mf", P1A=E + "P1A-aft-body-tail.3mf", P2=E + "P2-wings-stabs-spars.3mf", P3=E + "P3-engines-ndoors.3mf")
PLATE = dict(P1F=1, P1A=2, P2=3, P3=4)
A = sys.argv; LAB = A[1]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
L1 = json.load(open(os.environ.get("GB_LINES1", T1 + os.environ.get("GB_P1A", "run9") + "/tail-lines-p1a.json"))); L2 = json.load(open(T1 + "run8/a1/tail-lines-p2.json")); SPEC2 = json.load(open(T1 + "run8/a1/plates-spec.json"))
c = math.sqrt(.5); OFF = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
def body(W): m = W - OFF; return np.c_[c*(m[:, 0]+m[:, 1]), c*(m[:, 1]-m[:, 0]), m[:, 2]]
def ulp2(Pb): return 2.0 * np.spacing(np.abs(Pb).max(1).astype(np.float32)).astype(np.float64)
def fsha(b): return hashlib.sha256(b).hexdigest()[:16]
ok = True
# ---------------- GCODE per plate
K = zipfile.ZipFile(PUB + "AirbusA380.gcode.3mf"); print(LAB, "BASELINE pack", PUB + "AirbusA380.gcode.3mf", fsha(open(PUB + "AirbusA380.gcode.3mf", "rb").read()))
gc = {}
for s, f in N11.items():
    if s == "P2S": continue
    a = fsha(K.read("Metadata/plate_%d.gcode" % PLATE[s]))
    try: b = fsha(zipfile.ZipFile(f).read("Metadata/plate_1.gcode"))
    except KeyError: b = "no-gcode(CAD only)"
    gc[s] = (a, b)
    print(LAB, "GCODE", s, "N10 pack plate_%d" % PLATE[s], a, "N11", f.replace(ROOT, ""), b, "same" if a == b else "DIFF (re-sliced, edited plate)" if s in ("P1A", "P2") else "DIFF")
gc_ok = gc["P1F"][0] == gc["P1F"][1] and gc["P3"][0] == gc["P3"][1]; ok &= gc_ok
# ---------------- world meshes
def mut_for(plate):
    if CTL == "K6" and plate == "P2S": return lambda oid, Mi: (Mi.__setitem__((slice(0, 3), slice(0, 3)), np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])) or Mi) if oid == "1003" else Mi
    if CTL == "K6g" and plate == "P2": return lambda oid, Mi: (Mi.__setitem__((slice(0, 3), slice(0, 3)), np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])) or Mi) if oid == "8" else Mi
    return None
W10 = {s: w3mf.world(f) for s, f in N10.items()}; W11 = {s: w3mf.world(f, mut_for(s)) for s, f in N11.items()}
if CTL == "K5": o = W11["P2"]["Wing-L"]; o["V"] = o["V"].copy(); o["V"][0, 0] += 1e-6
EDIT = {"P1A": ("aft-white", "aft-charcoal", "aft-alloy", "aft-red"), "P2": ("Stabilizer-L", "Stabilizer-R")}
MODIF = ("Blocker-APU", "Blocker-TAIL", "Blocker-SHROUD")   # support-blocker modifier volumes: not printed geometry (reported)
lit = {}
for s in ("P1F", "P2", "P3"):
    n10, n11 = W10[s], W11[s]
    for nm in sorted(set(n10) | set(n11)):
        if nm in EDIT.get(s, ()): continue
        a = w3mf.wsha(n10[nm]) if nm in n10 else "absent"; b = w3mf.wsha(n11[nm]) if nm in n11 else "absent"
        lit["%s %s" % (s, nm)] = (a, b, (n10.get(nm) or n11[nm])["item"], (n11.get(nm) or n10[nm])["item"])
for nm, (a, b, i0, i1) in lit.items(): print(LAB, "LITERAL", nm, "item", i0, "->", i1, a, b, "same" if a == b else "DIFF")
lit_ok = all(a == b for a, b, _, _ in lit.values()); ok &= lit_ok
# staging P2.3mf binding (IDs 1000-1006): world vertices within 2 ULP of the published N10 object
stg = {}
for nm, o in W11["P2S"].items():
    if nm in EDIT["P2"]: continue
    r = W10["P2"][nm]; d = np.abs(o["V"] - r["V"]).max(1) if o["V"].shape == r["V"].shape else np.array([np.inf])
    stg[nm] = (o["item"], float(d.max()), bool((d <= ulp2(r["V"])).all()) and np.array_equal(o["T"], r["T"]))
    print(LAB, "STAGING P2.3mf", nm, "item", o["item"], "max world vertex move %.3g mm" % d.max(), "ok" if stg[nm][2] else "MOVED")
stg_ok = all(v[2] for v in stg.values()); ok &= stg_ok
for nm in MODIF:
    a, b = W10["P1A"].get(nm), W11["P1A"].get(nm)
    print(LAB, "INFO P1A modifier", nm, "N10", a and np.round(a["V"].min(0), 3).tolist(), "N11", b and np.round(b["V"].min(0), 3).tolist(), "(support blocker, not printed)")
# ---------------- allowance boxes (3-axis)
def nearest_line(Pb, lines, keep):
    best = np.full(len(Pb), np.inf); dmax = np.zeros(len(Pb))
    for Ln in lines:
        q = np.array(Ln["pts"]); dd = cKDTree(q[:, keep]).query(Pb[:, keep])[0]; w = dd < best; best[w] = dd[w]; dmax[w] = max(Ln.get("d", [0.45])) if "d" in Ln else 0.45
    return best, dmax
B10 = body(W10["P1A"]["aft-red"]["V"]); Z87 = B10[np.abs(B10[:, 2] - 87.0) <= 0.7]   # N10 local half-thickness at the T2 station
def half_thick(X): 
    out = np.zeros(len(X))
    for i, x in enumerate(X):
        s = Z87[np.abs(Z87[:, 0] - x) <= 0.3]; out[i] = np.abs(s[:, 1]).max() if len(s) else 0.0
    return out
def in_boxes_p1a(W, dN10):
    P = body(W); X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; m = np.zeros(len(P), bool)
    for ax in (1,):
        lines = [Ln for Ln in L1 if Ln["item"] != "M5" and Ln["depth_axis"] == ax]; keep = [i for i in range(3) if i != ax]
        fp, dm = nearest_line(P, lines, keep); m |= (fp <= 0.65) & (dN10 <= dm + 0.65)
    t2 = (X >= 336.5) & (np.abs(Z - 87.0) <= 0.6)
    if t2.any(): t2[t2] &= np.abs(Y[t2]) <= half_thick(X[t2]) + 0.65
    m |= t2
    m |= (X >= 348.0) & (np.abs(Y) <= 4.0) & (Z >= 35.4) & (Z <= 46.6)
    m |= (X >= 340.3) & (X <= 345.2) & (np.abs(Y) >= 2.4) & (np.abs(Y) <= 7.0) & (Z >= 41.3) & (Z <= 44.7)
    return m
def in_boxes_p2(Pw, nm, dN10):
    R_ = np.array(SPEC2["tail_detail"][nm]["R"]); t_ = np.array(SPEC2["tail_detail"][nm]["t"]); P = (Pw - t_) @ R_.T
    m = np.zeros(len(P), bool); sg = "R" if nm.endswith("R") else "L"
    for Ln in L2:
        if not Ln["item"].startswith(("T5" + sg, "T6" + sg)): continue
        q = np.array(Ln["pts"]); m |= (cKDTree(q[:, :2]).query(P[:, :2])[0] <= 0.65) & (dN10 <= max(Ln["d"]) + 0.65)
    for k, v in SPEC2["tail_info"].items():
        if k == "T6%s-notch" % sg: m |= (P[:, 0] >= v["x"][0] - 0.2) & (np.abs(P[:, 1] - np.mean(v["y"])) <= 0.5) & (dN10 <= 0.45 + 0.65)
    return m
def keys(t):   # world coords are re-composed from two different 3MF component/item splits -> match on a 2e-5 grid (unmatched = sampled)
    q = np.round(np.asarray(t, np.float64) * 5e4).astype(np.int64)
    s = np.sort(np.ascontiguousarray(q).reshape(-1, 3, 3).view(np.dtype((np.void, 24))).reshape(-1, 3), axis=1)
    return np.ascontiguousarray(s).view(np.dtype((np.void, 72))).ravel()
def compare(a, b, inbox):   # a = N10, b = N11 (world frame)
    ka, kb = keys(a.triangles), keys(b.triangles); ua = ~np.isin(ka, kb); ub = ~np.isin(kb, ka)
    worst = 0.0; nb1 = 0; nbad = 0; nsamp = 0; nbox = 0
    for src, dst, un, isN10 in ((a, b, ua, True), (b, a, ub, False)):
        T = src.triangles[un]
        if not len(T): continue
        sub = trimesh.Trimesh(T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3), process=False)
        P, _ = trimesh.sample.sample_surface(sub, int(max(3 * len(T), sub.area * 50)), seed=1); P = np.vstack([P, T.reshape(-1, 3)])
        d = np.concatenate([trimesh.proximity.closest_point(dst, P[i:i + 20000])[1] for i in range(0, len(P), 20000)])
        dN10 = np.zeros(len(P)) if isN10 else d
        keep = ~inbox(P, dN10); nbox += int((~keep).sum()); P, d = P[keep], d[keep]; nsamp += len(P)
        if not len(P): continue
        u2 = ulp2(body(P) if inbox.__name__ != "p2" else P); r = d / (u2 / 2)
        worst = max(worst, float(r.max())); nb1 += int((r > 1).sum()); nbad += int((d > u2).sum())
    return dict(unmatched=[int(ua.sum()), int(ub.sum())], samples=nsamp, in_boxes=nbox, worst_ulp=round(worst, 3), n_over_1ulp=nb1, n_over_2ulp=nbad)
def tm(o): return trimesh.Trimesh(o["V"], o["T"], process=False)
rep = {}; mod = {}
for k, nm in enumerate(EDIT["P1A"], 1):
    a, b = tm(W10["P1A"][nm]), tm(W11["P1A"][nm])
    if CTL in ("K1", "K2", "K3"):
        v = b.vertices.copy(); vn = b.vertex_normals.copy(); Pb = body(v)
        if CTL == "K1" and k == 4: w = ~in_boxes_p1a(v, np.zeros(len(v))); v[w] += 0.01 * np.array([c, -c, 0])   # +0.01 body X
        if CTL == "K2" and k == 1: w = (Pb[:, 0] >= 300) & (Pb[:, 0] <= 310) & (Pb[:, 2] <= 30); v[w] += 1e-4 * vn[w]; print(LAB, "K2 moved", int(w.sum()))
        if CTL == "K3" and k == 4:
            q = np.array([Ln for Ln in L1 if Ln["item"] == "T1"][0]["pts"]); t1d = cKDTree(q[:, [0, 2]]).query(Pb[:, [0, 2]])[0]
            w = (~in_boxes_p1a(v, np.zeros(len(v)))) & (t1d <= 0.65 + 1.0) & (Pb[:, 2] > 90.5) & (Pb[:, 2] < 118.5); v[w] += 1e-4 * vn[w]; print(LAB, "K3 moved", int(w.sum()))
        b = trimesh.Trimesh(v, b.faces, process=False)
    mod[k] = b; f = lambda P, dN: in_boxes_p1a(P, dN); f.__name__ = "p1a"
    r = compare(a, b, f); rep[nm] = r; print(LAB, "ULP P1A", nm, r, flush=True)
for nm in EDIT["P2"]:
    a, b = tm(W10["P2"][nm]), tm(W11["P2"][nm]); f = lambda P, dN, nm=nm: in_boxes_p2(P, nm, dN); f.__name__ = "p2"
    r = compare(a, b, f); rep[nm] = r; print(LAB, "ULP P2", nm, r, flush=True)
ulp_ok = all(r["n_over_2ulp"] == 0 for r in rep.values()); ok &= ulp_ok
mm = {k: TD.to_man(mod[k].triangles) for k in (1, 2, 3, 4)}; m10 = {k: TD.to_man(tm(W10["P1A"][nm]).triangles) for k, nm in enumerate(EDIT["P1A"], 1)}
if CTL == "K4":
    p = (np.array([320.0, 0.0, 70.0]) @ np.array([[c, -c, 0], [c, c, 0], [0, 0, 1]]).T * 0)  # placeholder
    Pw = np.array([[c*320.0 + 0.0, 0, 0]])
    # body (320, 0, 70) -> world: m0 = c(xb - yb), m1 = c(xb + yb)
    wx = c * (320.0 - 0.0) + OFF[0]; wy = c * (320.0 + 0.0) + OFF[1]; wz = 70.0 + OFF[2]
    cube = M.Manifold.cube([0.05, 0.05, 0.05]).translate([wx - 0.025, wy - 0.025, wz - 0.025]); i0 = (mm[1] ^ mm[4]).volume(); v0w = mm[1].volume(); mm[1] = mm[1] + cube
    print(LAB, "K4 debug: white vol %.6f -> %.6f; white&red %.7f -> %.7f; cube&red %.7f; cube&white(before) %.7f; white contains pt %s" % (v0w, mm[1].volume(), i0, (mm[1] ^ mm[4]).volume(), (cube ^ mm[4]).volume(), (cube ^ (mm[1] - cube)).volume(), bool(mod[1].contains([[wx, wy, wz]])[0])), flush=True)
    print(LAB, "K4 cube inside red:", bool(mod[4].contains([[wx, wy, wz]])[0]), "added", round(cube.volume(), 7))
if CTL in ("K-SPREAD", "K-PIECE"):   # tiles cut out of the white (object 1) next to an adjacent colour object and added to that object
    wt = mod[1]; Pw = wt.vertices; Nw = wt.vertex_normals; dn = np.zeros(len(Pw)); okb = ~in_boxes_p1a(Pw, dn)
    near = {}
    for j in (2, 3, 4):
        Q_ = Pw[okb][::7]; d = np.concatenate([trimesh.proximity.closest_point(mod[j], Q_[i_:i_ + 500])[1] for i_ in range(0, len(Q_), 500)]) if len(Q_) else np.zeros(0)   # white vertices on the j interface (chunked: trimesh memory limit)
        near[j] = np.flatnonzero(okb)[::7][d < 2e-3]
    picks = []; tree_pts = []
    th = 0.0036 if CTL == "K-SPREAD" else 0.02; want = 200 if CTL == "K-SPREAD" else 1
    rng = np.random.default_rng(7); order = [(j, i) for j in (2, 3, 4) for i in rng.permutation(near[j])]
    order = sorted(order, key=lambda t: rng.random())
    for j, i in order:
        if len(picks) >= want: break
        p = Pw[i]
        if tree_pts and np.min(np.linalg.norm(np.array(tree_pts) - p, axis=1)) < 2.0: continue
        n = Nw[i] / np.linalg.norm(Nw[i]); z = np.array([0, 0, 1.]) if abs(n[2]) < .9 else np.array([1., 0, 0]); u = np.cross(n, z); u /= np.linalg.norm(u); v = np.cross(n, u)
        R4 = np.eye(4); R4[:3, 0] = u; R4[:3, 1] = v; R4[:3, 2] = n; R4[:3, 3] = p - n * (0.03 + th)   # thin axis along the white's normal, 0.03 under its surface
        tile = M.Manifold.cube([0.05, 0.05, th]).translate([-0.025, -0.025, 0]).transform(R4[:3, :4].tolist())
        tile = tile ^ mm[1]
        if abs(tile.volume() - 0.05 * 0.05 * th) > 0.02 * 0.05 * 0.05 * th: continue   # must be wholly inside the white
        if (tile ^ mm[j]).volume() > 0: continue
        mm[j] = mm[j] + tile; picks.append((j, round(tile.volume(), 9), body(p[None])[0].round(2).tolist())); tree_pts.append(p)
    print(LAB, CTL, "planted %d tiles (target %d), per-object" % (len(picks), want), {j: sum(1 for q in picks if q[0] == j) for j in (2, 3, 4)}, "vol each", sorted(set(q[1] for q in picks))[:3], "total %.4g" % sum(q[1] for q in picks), "first", picks[:3], flush=True)
xor = {}
for i in (1, 2, 3, 4):
    for j in range(i + 1, 5):
        o0 = m10[i] ^ m10[j]; o1 = mm[i] ^ mm[j]; v0 = o0.volume(); v1 = o1.volume(); nw = o1 - o0; vin = vout = 0.0; wout = None; npc = 0
        for comp in nw.decompose():   # F1: classify each new-overlap component by its centroid against the 3-axis allowance boxes (ruled C02)
            vc = comp.volume()
            if vc <= 0: continue
            o = comp.to_mesh(); V = np.asarray(o.vert_properties)[:, :3]; cen = V.mean(0)[None, :]
            if in_boxes_p1a(cen, np.zeros(1))[0]: vin += vc
            else:
                vout += vc; npc += 1
                if wout is None or vc > wout[0]: wout = (vc, body(cen)[0].round(2).tolist())
        xor["%d-%d" % (i, j)] = (v0, v1, v1 - v0, vout, vin, wout, npc)
sl, sr = TD.to_man(tm(W11["P2"]["Stabilizer-L"]).triangles), TD.to_man(tm(W11["P2"]["Stabilizer-R"]).triangles); vs = (sl ^ sr).volume()
print(LAB, "COLOUR-XOR Stabilizer-L x Stabilizer-R %.3g mm3 (outside-box, counted in the total)" % vs)
NP = sum(v[6] for v in xor.values()) + (1 if vs > 0 else 0); BIG = max([v[5][0] for v in xor.values() if v[5]] + [vs, 0.0]); TOT = sum(v[3] for v in xor.values()) + vs
tot_ok = TOT <= TOT_REF + 1.0e-3 if TOT_REF == TOT_REF else True; pc_ok = BIG <= 1.0e-5
print(LAB, "COLOUR-CLAUSE outside-box pieces %d, largest %.3g mm3 (per-piece cap 1.0e-5: %s), total %.4g mm3 (cap N10-repro %s + 1.0e-3 = %s: %s)" % (NP, BIG, "ok" if pc_ok else "OVER", TOT, "%.4g" % TOT_REF, "%.4g" % (TOT_REF + 1e-3), "ok" if tot_ok else "OVER"))
ok &= tot_ok and pc_ok
xbad = {k: v for k, v in xor.items() if v[2] > 1e-5 or (v[5] is not None and v[5][0] > 1e-5)}   # ruled: delta <= 1e-5; added (F1 rev2): every NEW overlap component outside the allowance boxes <= 1e-5 (total outside reported; ULP-level seam slivers)   # F1/C02 K4 fix: also the NEW overlap volume (N11 overlap minus N10 overlap) OUTSIDE the allowance boxes <= 1e-5
print(LAB, "COLOUR-NEW overlap inside the allowance boxes (reported) mm3:", {k: "%.3g" % v[4] for k, v in xor.items()}, "; largest outside component:", {k: v[5] for k, v in xor.items() if v[5]})
print(LAB, "COLOUR-NEW overlap OUTSIDE the allowance boxes (N11 overlap minus N10 overlap) mm3:", {k: "%.3g" % v[3] for k, v in xor.items()})
print(LAB, "COLOUR-XOR (N10 published, N11, delta) mm3:", {k: tuple("%.3g" % x for x in v[:3]) for k, v in xor.items()}); ok &= not xbad
worst = max(r["worst_ulp"] for r in rep.values()); n1 = sum(r["n_over_1ulp"] for r in rep.values())
txt = ("G-BYTE v3 %s: baseline published N10; G-code P1F %s P3 %s; literal %d objects %s; staging P2.3mf %d objects %s; ULP branch worst %.3f ULP (cap 2), samples > 1 ULP %d, > 2 ULP %d; COLOUR-XOR max delta %.3g mm3, largest new-overlap component outside the boxes %.3g mm3 (cap 1e-5) %s"
       % (LAB, "same" if gc["P1F"][0] == gc["P1F"][1] else "DIFF", "same" if gc["P3"][0] == gc["P3"][1] else "DIFF", len(lit), "all world-SHA equal" if lit_ok else "SHA DIFF",
          len(stg), "bound" if stg_ok else "MOVED", worst, n1, sum(r["n_over_2ulp"] for r in rep.values()), max(v[2] for v in xor.values()), max((v[5][0] if v[5] else 0.0) for v in xor.values()), "ok" if not xbad else "OVER") + "; colour clause pieces %d largest %.3g total %.4g vs cap %.4g -> %s" % (NP, BIG, TOT, TOT_REF + 1e-3, "ok" if (tot_ok and pc_ok) else ("TOTAL OVER" if not tot_ok else "") + (" PIECE OVER" if not pc_ok else "")))
if CTL:
    print("CONTROL %s %s -> %s" % (CTL, txt, "PASS" if ok else "FAIL")); print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"); sys.exit(0 if not ok else 1)
print("GATE %s -> %s" % (txt, "PASS" if ok else "FAIL")); sys.exit(0 if ok else 1)
