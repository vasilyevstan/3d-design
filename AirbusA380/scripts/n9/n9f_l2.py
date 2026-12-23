"""N9 final L2'(c') on packed kit-23 P1 (review-N9/l2_probe.py unchanged, imported).
(c'): per site and bearing direction, every candidate-only witness ray (cand finite, N7 nan) >= N7 dir minimum - 0.020.
N7-only rays are INFO. Control: packed N7 + one 0.42 bead on an NLG +X ray with no N7 stock, 0.05 nearer than the NLG +X min.
usage: n9f_l2.py N7_3MF CAND_3MF STAND_JSON PEG_IDS U11B OUT_TXT"""
import sys
from pathlib import Path
import numpy as np, shapely as sh
from shapely.geometry import Polygon
sys.path.insert(0, "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N9")
import l2_probe as L
n7, cand, stand, pegids, u11b, outp = map(Path, sys.argv[1:7])
REC = []; _fmt = L.fmt
def fmt(v, ids): REC.append((np.asarray(v, float).copy(), list(ids))); return _fmt(v, ids)
L.fmt = fmt
OUT = []
def line(s): print(s, flush=True); OUT.append(s)
A, ls, ha, _ = L.read(n7); B, lt, hb, _ = L.read(cand); assert np.array_equal(ls, lt)
p4 = L.p4stock(n7, u11b)
REC.clear(); G = L.gears(A, B, ls, p4); recg = list(REC)
REC.clear(); PG = L.peg(A, B, ls, stand, pegids); recp = list(REC)
line("L2'(c') N7 P1 %s vs candidate P1 %s" % (ha[:16], hb[:16]))
def cprime(vals, ids, dkey, name):
    a, b = vals[:, 0], vals[:, 1]; ok = True
    for d in sorted(set(dkey(i) for i in ids)):
        m = np.array([dkey(i) == d for i in ids]); fa = np.isfinite(a) & m
        mn = a[fa].min() if fa.any() else np.nan
        co = m & np.isfinite(b) & ~np.isfinite(a); lo = m & np.isfinite(a) & ~np.isfinite(b)
        worst = b[co].min() if co.any() else np.nan
        good = (not co.any()) or worst >= mn-0.020-1e-12; ok &= bool(good)
        line("  (c') %-4s dir %-22s N7 min %.5f | candidate-only rays %d, nearest %s (>= %.5f) %s | N7-only rays %d (INFO)" % (
            name, str(d), mn, int(co.sum()), "%.5f" % worst if co.any() else "-", mn-0.020, "ok" if good else "FAIL", int(lo.sum())))
    return ok
ok = True; k = 0; nlg = None
for s in L.SITES:
    vals, ids = recg[k]; k += 4 if p4 else 3
    if s == "NLG": nlg = (vals, ids)
    ok &= cprime(vals, ids, lambda i: tuple(int(round(x)) for x in i[3]), s)
vals, ids = recp[0]
ok &= cprime(vals, ids, lambda i: tuple(round(x, 3) for x in i[2]), "peg")
line("L2'(c'): %s - candidate-only witnesses never nearer than the N7 per-direction minimum - 0.020 (NLG, BR, BL, peg)" % ("PASS" if ok else "FAIL"))
# control
vals, ids = nlg; a = vals[:, 0]
px = [n for n, i in enumerate(ids) if i[3] == [1, 0]]
mn = min(a[n] for n in px if np.isfinite(a[n]))
free = [n for n in px if not np.isfinite(a[n])]
if free:
    n = free[len(free)//2]; how = "ray with no N7 stock"
else:
    n = max(px, key=lambda n: a[n]); how = "NO nan ray: farthest N7 ray used"
j, zm, c, v = ids[n]; c = np.array(c); d = mn-0.05
p0 = c+np.array([d, 0.]); bead = Polygon([(p0[0], p0[1]-.21), (p0[0]+.42, p0[1]-.21), (p0[0]+.42, p0[1]+.21), (p0[0], p0[1]+.21)])
g = L.solid(A, "NLG", j); mg = sh.union(g, bead)
f = L.lookup_wall(mg, zm, c, v)
mv = vals.copy(); mv[:, 1] = vals[:, 0]; mv[n, 1] = f
if not free: mv[n, 0] = np.nan
cok = not cprime(mv, ids, lambda i: tuple(int(round(x)) for x in i[3]), "NLG*")
line("  control L2'(c') packed N7 + 0.42 bead on NLG +X %s (layer %d z %.3f origin %s), placed 0.05 nearer than +X min %.5f: reads %.5f -> %s (expected FAIL) %s" % (
    how, j, zm, np.round(c, 3).tolist(), mn, f, "FAIL" if cok else "PASS", "NEGATIVE CONTROL OK" if cok else "CONTROL BROKEN"))
outp.write_text("\n".join(OUT)+"\n")
