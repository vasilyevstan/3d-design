"""G-APU-OPEN deposited (N11 addendum s2-M5): each M5 pocket's deposited depth >= 0.30 over >= 70 % of its footprint, and no bridged
roof (no deposit between the skin surface and 0.30 depth on the open footprint).
Footprint = centre + s*u + t*v, |s| <= a/2, |t| <= b/2 (step 0.05). A footprint sample is OPEN to depth d when every probe point
centre + s*u + t*v - k*n (k = 0.05 .. d, step 0.05) lies outside all deposited beads (capsules of width w) on the layer that contains it.
Roof check: share of footprint samples with a deposit at a shallower probe over a void at a deeper probe (a bridge); PASS needs
open30 >= 0.70 and 0 bridged samples on the inner footprint (inset by the wall-bead half width 0.21) per pocket.
Aft-third check (INFO / control): open30 share over the aft third of the footprint (s >= a/6).
usage: g_apu_open.py GCODE3MF LINES_JSON LABEL [--expect-fail] [--k-roof]   (--k-roof: synthetic control, a 0.42 bead roof laid
over each pocket at depth 0.10 on every layer of the footprint -> must FAIL)
C10 (N11-lead-chal-air): reports every unclassified probe (between layers) and column per pocket, and the 0.21 perimeter strip
(samples, open share, bridged count) as part of the metric. --k-roof-aft: a thin 0.12 roof sheet at depth 0.10 over the AFT INNER
footprint only (s in [a/2-0.51, a/2-0.21], |t| <= b/2-0.21), which leaves open share >= 0.70 -> must FAIL the ROOF clause."""
import sys, json, math, zipfile, collections, numpy as np, shapely as sh
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux
c = math.sqrt(.5); OFF = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
def body(P): m = P - OFF[:2]; return np.c_[c*(m[:, 0]+m[:, 1]), c*(m[:, 1]-m[:, 0])]
g3, lj, lab = sys.argv[1:4]; EXPF = "--expect-fail" in sys.argv; KROOF = "--k-roof" in sys.argv; KAFT = "--k-roof-aft" in sys.argv
PK = [l for l in json.load(open(lj)) if l.get("item") == "M5"]
raw = zipfile.ZipFile(g3).read("Metadata/plate_1.gcode")
L = collections.defaultdict(list); H = {}
for i, obj, z, h, role, tool, w, e, path in moves(raw):
    if is_aux(role): continue
    zb = z - h/2 - OFF[2]
    if zb < 40.5 or zb > 45.5: continue
    B = body(path)
    if B[:, 0].max() < 339.5 or B[:, 0].min() > 345.5 or np.abs(B[:, 1]).min() > 6.5: continue
    L[round(zb, 4)].append(sh.buffer(sh.LineString(B), w/2, quad_segs=6)); H[round(zb, 4)] = h
ZS = np.array(sorted(L)); U = {zb: sh.union_all(L[zb]) for zb in ZS}
if KROOF:   # synthetic roof: a bead along X at depth 0.10 inside each pocket on every layer the footprint covers
    for p in PK:
        cc, n = np.array(p["centre"]), np.array(p["normal"])
        for zb in ZS:
            q = cc - 0.10*n
            if abs(zb - cc[2]) <= p["b"]/2*abs(p["v"][2]) + 0.1:
                y = q[1] + (zb - q[2]) * (-n[2]/n[1] if abs(n[1]) > 1e-6 else 0)   # stay on the depth-0.10 offset surface
                U[zb] = U[zb].union(sh.buffer(sh.LineString([(q[0]-p["a"]/2, y), (q[0]+p["a"]/2, y)]), 0.21))
if KAFT:
    import hashlib; print("INPUT", g3, "plate_1.gcode sha256", hashlib.sha256(raw).hexdigest()[:16])
    for p in PK:
        cc, n, u, v = (np.array(p[k]) for k in ("centre", "normal", "u", "v")); a, b = p["a"], p["b"]; nadd = 0
        for s_ in np.arange(a/2-0.51, a/2-0.21+1e-9, 0.025):
            for t_ in np.arange(-(b/2-0.21), b/2-0.21+1e-9, 0.025):
                q = cc + s_*u + t_*v - 0.10*n; k = np.argmin(np.abs(ZS - q[2])); zb = ZS[k]
                if abs(zb - q[2]) <= H[zb]/2: U[zb] = U[zb].union(sh.Point(q[0], q[1]).buffer(0.06, quad_segs=4)); nadd += 1
        print("K-ROOF-AFT %s: %d roof discs (r 0.06) at depth 0.10 over s %.2f..%.2f, |t| <= %.2f" % (p["side"], nadd, a/2-0.51, a/2-0.21, b/2-0.21))
from shapely import prepared
PU = {zb: prepared.prep(U[zb]) for zb in ZS}
def filled(q):
    k = np.argmin(np.abs(ZS - q[2])); zb = ZS[k]
    if abs(zb - q[2]) > H[zb]/2 + 1e-6: return None   # between layers: unknown
    return PU[zb].contains(sh.Point(q[0], q[1]))
allok = True
for p in PK:
    cc, n, u, v = (np.array(p[k]) for k in ("centre", "normal", "u", "v")); a, b = p["a"], p["b"]
    S = np.arange(-a/2+0.025, a/2, 0.05); T = np.arange(-b/2+0.025, b/2, 0.05)
    n30 = n_all = n_aft = n30_aft = roof = n_in = 0; npr = nun = ncol0 = 0; st_n = st_open = st_roof = 0
    for s in S:
        for t in T:
            col = [filled(cc + s*u + t*v - k*n) for k in np.arange(0.05, 0.30+1e-9, 0.05)]
            npr += len(col); nun += sum(x is None for x in col)
            col = [x for x in col if x is not None]
            if not col: ncol0 += 1; continue
            n_all += 1; op = not any(col); n30 += op
            if s >= a/6: n_aft += 1; n30_aft += op
            inner = abs(s) <= a/2-0.21 and abs(t) <= b/2-0.21   # roof judged off the wall-bead band (w/2 = 0.21) where layer quantisation of the walls alternates
            br = any(col[i] and not col[j] for i in range(len(col)) for j in range(i+1, len(col)))   # deposit over a void = bridge
            if inner: n_in += 1
            else: st_n += 1; st_open += op; st_roof += br
            if inner and br: roof += 1
    sh30 = n30/max(n_all, 1); aft = n30_aft/max(n_aft, 1); rs = roof/max(n_in, 1)
    ok = sh30 >= 0.70 and rs <= 0.0 and n_all > 0; allok &= ok
    print("POCKET %s %s %.2fx%.2f: samples %d, open to 0.30: %.3f (need >= 0.70), aft third open %.3f, bridged-roof share %.3f (inner footprint %d samples, need 0) -> open %s, roof %s -> %s" % (
        lab, p["side"], a, b, n_all, sh30, aft, rs, n_in, "ok" if sh30 >= 0.70 else "FAIL", "ok" if rs <= 0 else "FAIL", "ok" if ok else "FAIL"))
    print("  METRIC %s %s: probes %d, unclassified probes (between layers) %d (%.1f%%), fully unclassified columns %d; 0.21 perimeter strip: %d samples, open %.3f, bridged %d (strip is outside the roof clause; reported)" % (
        lab, p["side"], npr, nun, 100.0*nun/max(npr, 1), ncol0, st_n, st_open/max(st_n, 1), st_roof))
tag = "CONTROL" if EXPF else "GATE"
print("%s G-APU-OPEN %s -> %s" % (tag, lab, "PASS" if allok else "FAIL"))
if EXPF: print("NEGATIVE CONTROL OK" if not allok else "NEGATIVE CONTROL BROKEN")
