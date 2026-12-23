"""N9 final P-NOZ-W / P-NOZ-E / P-NOZ-G (N9-lead-final §2) on the packed kit-23 P1 bytes, parse/registration of
review-N9/pnoz_probe.py (imported unchanged). usage: n9f_pnoz.py P1_VIEW_3MF OUT_TXT [--exit 282.45 --xe 281.40]"""
import sys, math
import numpy as np, shapely as sh
from shapely.geometry import LineString, box, Polygon
sys.path.insert(0, "/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/review-N9")
import pnoz_probe as P
plate, outp = sys.argv[1:3]
EXIT, XE, OD, ID = 282.45, 281.40, 2.60, 1.60
rows, layers, sha, reg = P.parse(plate)
OUT = []
def line(s): print(s, flush=True); OUT.append(s)
line("P-NOZ final on packed P1 plate_1.gcode sha256 %s" % sha)
LY = []
for L, (zt, h) in sorted(layers.items()):
    zm = zt-h/2; dz = zm-33.
    cur = rows.get(L, [])
    bs = [(r, sh.buffer(LineString(r["path"]), r["width"]/2, quad_segs=48)) for r in cur if not r["aux"]]
    g = sh.union_all([b for _, b in bs]) if bs else Polygon()
    yo = math.sqrt(max((OD/2)**2-dz*dz, 0)); yi = math.sqrt(max((ID/2)**2-dz*dz, 0))
    LY.append(dict(L=L, zm=zm, dz=dz, g=g, bs=bs, yo=yo, yi=yi, ruled=abs(dz) <= OD/2-.21+1e-9))
ruled = [l for l in LY if l["ruled"]]
line("  ruled tube layers (|z-33.00|<=1.09): %d, z %.2f-%.2f" % (len(ruled), ruled[0]["zm"], ruled[-1]["zm"]))
X0, XW = 281.45, EXIT-.21
XS = np.arange(X0, XW+1e-9, .005)
def wall(g, x, l, s):
    lo, hi = (l["yi"], l["yo"]+.3) if s > 0 else (-l["yo"]-.3, -l["yi"])
    return sum(b-a for a, b in P.intervals(g, x, lo, hi))
def gate_w(mod=None, tag=""):
    worst = (9, None)
    for l in ruled:
        for s in (-1, 1):
            g = mod(l, s) if mod else l["g"]
            for x in XS:
                w = wall(g, x, l, s)
                if w < worst[0]: worst = (w, (round(l["zm"], 2), s, round(x, 3)))
    return worst[0] >= .40-1e-9, worst
def shrink(l, s):   # challenger's local barrel shrink: deposits in X 281.85-282.05 cut to 0.300 per side
    lo, hi = (l["yi"], l["yi"]+.30) if s > 0 else (-l["yi"]-.30, -l["yi"])
    win = box(281.85, -4, 282.05, 4)
    keep = sh.union(sh.difference(l["g"], win), sh.intersection(l["g"], box(281.85, lo, 282.05, hi)))
    return keep
ok, w = gate_w()
line("P-NOZ-W (barrel): %s - min per-side deposited union across the CAD wall %.5f at z %.2f side %+d X %.3f, window X %.2f-%.2f (exit-0.21), %d layers x 2 sides (>=0.40)" % (
    "PASS" if ok else "FAIL", w[0], *w[1], X0, XW, len(ruled)))
cok, cw = gate_w(shrink)
line("  control P-NOZ-W local barrel shrink (deposits X 281.85-282.05 cut to 0.300 per side) -> %s (expected FAIL) %s | min %.5f at z %.2f side %+d X %.3f" % (
    "PASS" if cok else "FAIL", "CONTROL BROKEN" if cok else "NEGATIVE CONTROL OK", cw[0], *cw[1]))
def gate_e(clip=None):
    worst = (9e9, None)
    for l in ruled:
        g = l["g"] if clip is None else sh.intersection(l["g"], box(270, -9, clip, 9))
        for s in (-1, 1):
            band = box(281.0, l["yi"], 283.5, l["yo"]) if s > 0 else box(281.0, -l["yo"], 283.5, -l["yi"])
            q = sh.intersection(g, band); ax = q.bounds[2] if not q.is_empty else float("nan")
            tip = wall(g, EXIT-.025, l, s)
            if not (ax >= worst[0]): worst = (ax, (round(l["zm"], 2), s, tip))
    return worst[0] >= EXIT-.05-1e-9, worst
ok, e = gate_e()
line("P-NOZ-E (exit reach): %s - aft-most deposited stock in the CAD wall band, worst layer/side X %.4f at z %.2f side %+d (tip stock at X %.3f: %.3f) (>= exit-0.05 = %.2f)" % (
    "PASS" if ok else "FAIL", e[0], e[1][0], e[1][1], EXIT-.025, e[1][2], EXIT-.05))
cok, ce = gate_e(282.30)
line("  control P-NOZ-E stock behind X 282.30 removed -> %s (expected FAIL) %s | aft-most X %.4f at z %.2f side %+d, tip stock %.3f" % (
    "PASS" if cok else "FAIL", "CONTROL BROKEN" if cok else "NEGATIVE CONTROL OK", ce[0], ce[1][0], ce[1][1], ce[1][2]))
idx = {l["L"]: n for n, l in enumerate(LY)}
def gaps(l, g):
    X1 = EXIT-.05
    wb = box(X0, -l["yo"], X1, l["yo"])
    if l["yi"]: wb = sh.difference(wb, box(X0, -l["yi"], X1, l["yi"]))
    out = []
    for p in sh.get_parts(sh.difference(wb, g)):
        if p.is_empty or p.area < 1e-12: continue
        r = 0.
        for rr in np.arange(.005, .6, .005):
            if sh.buffer(p, -rr).is_empty: break
            r = rr
        if r: out.append((2*r, p))
    return out
def gate_g(mod=None):
    worst = []; nenc = 0; ok = True; enc = []
    for l in ruled:
        g = mod(l) if mod else l["g"]
        for d, p in gaps(l, g):
            if d <= .10+1e-9: continue
            x0, y0, x1, y1 = p.bounds
            skin = sh.distance(p, sh.difference(box(270, -9, 290, 9), sh.buffer(Polygon(), 0)).boundary) if False else None
            dskin = min(l["yo"]-y1, y0+l["yo"])
            dbore = min(abs(y0-l["yi"]) if y0 >= 0 else 9, abs(-l["yi"]-y1) if y1 <= 0 else 9, 9) if l["yi"] else 9
            if l["yi"] and y0 < l["yi"] and y1 > -l["yi"] and not (y0 >= 0 or y1 <= 0): dbore = 0.
            dexit = EXIT-x1; i1 = dskin >= .05 and dbore >= .05 and dexit >= .05 and x1 < EXIT-.05-1e-6
            fp = sh.buffer(p, -.025)
            n = idx[l["L"]]; unc = []
            for m in (n+1, n-1):
                unc.append(sh.difference(fp, LY[m]["g"]).area if 0 <= m < len(LY) else 9.)
            i23 = all(u <= .01 for u in unc)
            single = i23
            e = i1 and i23 and single
            rec = dict(z=round(l["zm"], 2), d=d, area=p.area, bounds=tuple(round(v, 3) for v in p.bounds), dskin=dskin, dbore=dbore, dexit=dexit, above=unc[0], below=unc[1], enclosed=e)
            (enc if e else worst).append(rec); ok &= e
    return ok, worst, enc
def fmtg(r): return "z %.2f O%.3f area %.3f mm2 bounds %s, to skin %.3f bore %.3f exit %.3f, uncovered above %.4f below %.4f mm2" % (
    r["z"], r["d"], r["area"], r["bounds"], r["dskin"], r["dbore"], r["dexit"], r["above"], r["below"])
ok, op, en = gate_g()
line("P-NOZ-G (open gap): %s - open gaps O>0.10: %d; enclosed voids (disclosed): %d%s" % ("PASS" if ok else "FAIL", len(op), len(en), "".join("\n    enclosed: "+fmtg(r) for r in en)+"".join("\n    OPEN: "+fmtg(r) for r in op)))
zc = min(ruled, key=lambda l: abs(l["zm"]-31.96))
def delbead(l):
    if l is not zc: return l["g"]
    win = box(281.60, -4, 281.90, 4)
    cands = [(r, b) for r, b in l["bs"] if not sh.intersection(b, win).is_empty and np.mean(np.array(r["path"])[:, 1]) > 0]
    r, b = max(cands, key=lambda rb: sh.intersection(rb[1], win).centroid.y)
    return sh.difference(l["g"], sh.intersection(b, win))
cok, op, en = gate_g(delbead)
line("  control P-NOZ-G +Y outer bead deleted at z %.2f over X 281.60-281.90 -> %s (expected FAIL) %s%s" % (zc["zm"], "PASS" if cok else "FAIL",
    "CONTROL BROKEN" if cok else "NEGATIVE CONTROL OK", "".join(" | OPEN: "+fmtg(r) for r in op)))
open(outp, "w").write("\n".join(OUT)+"\n")
