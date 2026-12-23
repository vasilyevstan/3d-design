"""N9 L2' (ruling section 2) on top of the challenger's review-N9/l2_probe.py (unchanged, imported).
(a) per receiver (NLG, BR, BL, peg) and per ray direction: minimum wall distance, |min_cand - min_N7| <= 0.020
(b) P4 frozen shoulder: first stop and 0.020 mm2 onset |delta| <= 0.005
(c) witness coverage identical (no one-sided rays, no differing host coverage)
All-ray max |delta| is INFO.  Control: packed N7 NLG +X bearing face encroached 0.050 over the whole engaged band
(every band layer, the full tenon-bearing width), N7 vs mutated N7 -> +X dmin -0.050 must FAIL.
usage: n9_l2.py N7_3MF CAND_3MF STAND_JSON PEG_IDS U11B OUT_TXT"""
import sys, json, math
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import box
from shapely.affinity import translate
sys.path.insert(0, "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N9")
import l2_probe as L

n7, cand, stand, pegids, u11b, outp = map(Path, sys.argv[1:7])
REC = []
_fmt = L.fmt
def fmt(values, ids):
    REC.append((np.asarray(values, float).copy(), list(ids))); return _fmt(values, ids)
L.fmt = fmt
OUT = []; FAILS = []
def line(s): print(s, flush=True); OUT.append(s)

A, ls, ha, _ = L.read(n7); B, lt, hb, _ = L.read(cand); assert np.array_equal(ls, lt)
p4 = L.p4stock(n7, u11b)
REC.clear(); G = L.gears(A, B, ls, p4); recg = list(REC)
REC.clear(); PG = L.peg(A, B, ls, stand, pegids); recp = list(REC)
line("L2' N7 P1 %s vs candidate P1 %s" % (ha[:16], hb[:16]))

def perdir(vals, ids, dkey):
    a, b = vals[:, 0], vals[:, 1]; out = {}
    for d in sorted(set(dkey(i) for i in ids)):
        m = np.array([dkey(i) == d for i in ids])
        fa, fb = np.isfinite(a) & m, np.isfinite(b) & m
        out[d] = (a[fa].min() if fa.any() else np.nan, b[fb].min() if fb.any() else np.nan, int(fa.sum()), int(fb.sum()), int((m & (fa ^ fb)).sum()))
    return out
# gear records per site: wall, land_body_z, land_signed, bearing_offsets (p4) -> wall is the first fmt call of each site
sites = list(L.SITES); worst_all = 0.0; okA = okB = okC = True
k = 0
for s in sites:
    vals, ids = recg[k]; k += 4 if p4 else 3
    pd = perdir(vals, ids, lambda i: tuple(int(round(x)) for x in i[3]))
    for d, (ma, mb, na, nb, one) in pd.items():
        dd = mb-ma; ok = abs(dd) <= 0.020+1e-12 and na == nb and one == 0; okA &= abs(dd) <= 0.020+1e-12; okC &= (na == nb and one == 0)
        line("  (a) %-3s dir %-8s wall min N7 %.5f cand %.5f delta %+.5f (<=0.020) | rays N7 %d cand %d one-sided %d %s" % (s, str(d), ma, mb, dd, na, nb, one, "ok" if ok else "FAIL"))
    w = G[s]["frozen_p4_shoulder"]
    for key in ("first_stop", "stop_0p020_mm2"):
        dd = w["F1"][key]-w["N7"][key]; okB &= abs(dd) <= 0.005+1e-12
        line("  (b) %-3s %s N7 %.5f cand %.5f delta %+.5f (<=0.005)" % (s, key, w["N7"][key], w["F1"][key], dd))
    okC &= w["differing_host_coverage"] == 0 and G[s]["wall"]["one_missing"] == 0
    line("  (c) %-3s differing host coverage %d, wall one-sided %d, missing N7/cand %d/%d" % (s, w["differing_host_coverage"], G[s]["wall"]["one_missing"], G[s]["wall"]["missing_on_N7"], G[s]["wall"]["missing_on_F1"]))
    worst_all = max(worst_all, G[s]["wall"]["max_abs_delta"])
    line("  info %-3s all-ray max |delta| %.5f (beyond 0.020: %d)" % (s, G[s]["wall"]["max_abs_delta"], G[s]["wall"]["beyond_0p020"]))
vals, ids = recp[0]
pd = perdir(vals, ids, lambda i: tuple(round(x, 3) for x in i[2]))
for d, (ma, mb, na, nb, one) in pd.items():
    dd = mb-ma; okA &= abs(dd) <= 0.020+1e-12; okC &= (na == nb and one == 0)
    line("  (a) peg dir %s wall min N7 %.5f cand %.5f delta %+.5f (<=0.020) | rays %d/%d one-sided %d" % (str(d), ma, mb, dd, na, nb, one))
for key in ("land_offset_head_z", "roof_offset_head_z"):
    r = PG[key]; okC &= r.get("one_missing", 0) == 0
    line("  info peg %s max |delta| %.5f paired %d one-sided %d" % (key, r.get("max_abs_delta", float("nan")), r.get("paired", 0), r.get("one_missing", 0)))
okC &= PG["wall"]["missing_on_N7"] == PG["wall"]["missing_on_F1"] and PG["wall"]["one_missing"] == 0
line("  info peg all-ray wall max |delta| %.5f (beyond 0.020: %d)" % (PG["wall"]["max_abs_delta"], PG["wall"]["beyond_0p020"]))
ok = okA and okB and okC
line("L2': %s - (a) per-direction wall minimum %s, (b) shoulder first stop/onset %s, (c) witness coverage %s" % (
    "PASS" if ok else "FAIL", "pass" if okA else "FAIL", "pass" if okB else "FAIL", "pass" if okC else "FAIL"))

# ---------------- control: NLG +X bearing face of packed N7 encroached 0.050 over the whole engaged band
cx, cy, land, depth, xc = L.SITES["NLG"]
ii = np.flatnonzero((ls[:, 0] >= land-.55) & (ls[:, 0]-ls[:, 1] <= land+depth+.48))
ag = {j: L.solid(A, "NLG", j) for j in ii}; mg = dict(ag)
sec = p4[0]["NLG"][2]["tenon"]; wx, wy = sec if isinstance(sec, list) else (sec["wx"], sec["wy"]); w = wy/2-.2
nmut = 0
vals, ids = recg[0]
for j in ii:
    top, h = ls[j]; zm = top-h/2
    if not land+.28 <= zm <= land+depth-.22: continue
    hx = [vals[n, 0] for n, i in enumerate(ids) if i[0] == j and i[3] == [1, 0] and np.isfinite(vals[n, 0])]
    if not hx: continue
    hit_x = xc+min(hx)
    patch = sh.intersection(ag[j], box(hit_x-.012, cy-w-.25, hit_x+.14, cy+w+.25))
    mg[j] = sh.union(ag[j], translate(patch, xoff=-.05)); nmut += 1
mins = []
for g in (ag, mg):
    for x in g.values(): sh.prepare(x)
    m = np.inf
    for n, i in enumerate(ids):
        if i[3] != [1, 0]: continue
        j, zm, c, v = i; m = min(m, L.lookup_wall(g[j], zm, c, v))
    mins.append(m)
dd = mins[1]-mins[0]; cok = abs(dd) > 0.020
line("  control L2' N7 NLG +X face encroached 0.050 over the whole engaged band (%d layers): +X wall min N7 %.5f mutant %.5f delta %+.5f -> %s (expected FAIL) %s" % (
    nmut, mins[0], mins[1], dd, "FAIL" if cok else "PASS", "NEGATIVE CONTROL OK" if cok else "CONTROL BROKEN"))
outp.write_text("\n".join(OUT)+"\n")
