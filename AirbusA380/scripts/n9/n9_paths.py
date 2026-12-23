"""N9 deposited gates (N9-lead-ruling section 2): P-COL'', P-NOZ, P-BORE, P-SUP, P-ISO', P-PORT, P-COST; L2' runs in l2_probe.py. Adapted from the N8: P-COL', P-NOZ, P-BORE, P-SUP, P-ISO, P-PORT, L2, P-COST.
usage: n8_paths.py SLICEDIR RUNDIR   (SLICEDIR holds R1.npz / R1nb.npz / N6.npz / N6r.npz / t1r2d.npz caches or *-sliced.3mf)"""
import sys, math, json, numpy as np
from pathlib import Path
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/scripts")
import shapely as sh
import shapely.affinity
from shapely.geometry import box
import t1_paths as P
SLD, RUN = Path(sys.argv[1]), Path(sys.argv[2]); P.SL = SLD
from t1_paths import aux_mask, sup_mask, beads, hms
parse = P.parse
V = json.loads((RUN/"build.json").read_text())["variant"]
OUT = []; FAILS = []
def line(s): print(s, flush=True); OUT.append(s)
def verdict(ok): return "PASS" if ok else "FAIL"
def gate(tag, r): line("%s: %s - %s" % (tag, verdict(r[0]), r[1])); r[0] or FAILS.append(tag)
def ctl(tag, r, want_fail=True):
    ok = (not r[0]) == want_fail
    line("  control %s -> %s (expected %s) %s | %s" % (tag, verdict(r[0]), "FAIL" if want_fail else "PASS", "NEGATIVE CONTROL OK" if ok else "CONTROL BROKEN", r[1]))
    ok or FAILS.append("ctl "+tag)
def copyd(D): return {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in D.items()}
def zmid(D): return D["ztop"]-D["h"]/2
def LZ(D):
    z = zmid(D); u, i = np.unique(D["layer"], return_index=True); return dict(zip(u.tolist(), z[i].tolist()))
def xmax(D): return np.maximum(D["p0"][:, 0], D["p1"][:, 0])
def xmin(D): return np.minimum(D["p0"][:, 0], D["p1"][:, 0])
EXIT, XE, FLOOR = V["exit"], V["XE"], V["floor"]

# ------------------------------------------------------------------ P-COL'
def pcol(D):
    s = ~aux_mask(D) & (D["tool"] == 2) & (xmax(D) >= 271.60) & (zmid(D) <= 40)
    bad = s & (xmin(D) < 280.90)
    fx = xmin(D)[s].min() if s.any() else np.nan
    return not bad.any(), "alloy-tool model extrusions with centreline X>=271.60, Z<=40: %d, forward-most centreline X %.3f, segments with centreline X<280.90: %d (=0)" % (s.sum(), fx, bad.sum())
# ------------------------------------------------------------------ P-NOZ
def pnoz(D, synth_wall=None):
    bad = []; wmin = 9; gapmax = 0; n = 0; X0, X1 = XE+0.05, EXIT-0.05
    for L, z in LZ(D).items():
        dz = z-33.0
        if abs(dz) > 1.30-0.21: continue         # layers whose tube section is at least one bead tall
        ro, ri = 1.30, 0.80
        yo = math.sqrt(max(ro*ro-dz*dz, 0)); yi = math.sqrt(max(ri*ri-dz*dz, 0))
        if synth_wall is not None:            # control: CAD wall of thickness synth_wall (deposit = CAD ring ro..ro-w)
            rw = ro-synth_wall; yw = math.sqrt(max(rw*rw-dz*dz, 0))
            g = sh.difference(box(XE, -yo, EXIT, yo), box(XE-1, -yw, EXIT+1, yw))
        else:
            s = ~aux_mask(D) & (D["layer"] == L)     # N9: any tool & (xmax(D) >= XE) & (xmin(D) <= EXIT)
            if not s.any(): bad.append((round(z, 2), "no deposit")); continue
            g = sh.union_all(beads(D, s))
        n += 1
        for sg in (1, -1):
            th = []
            for X in np.arange(X0, X1+1e-9, 0.05):
                seg = sh.linestrings([[X, sg*yi], [X, sg*(yo+0.3)]]) if yi > 0 else sh.linestrings([[X, 0], [X, sg*(yo+0.3)]])
                th.append(sh.length(sh.intersection(seg, g)))
            t = min(th); wmin = min(wmin, t)
            if t < 0.40-1e-6: bad.append((round(z, 2), "side %+d %.3f" % (sg, t)))
        wall = sh.difference(box(X0, -yo, X1, yo), box(X0, -yi, X1, yi)) if yi > 0 else box(X0, -yo, X1, yo)
        gap = sh.difference(wall, g)
        for p in getattr(gap, "geoms", [gap]):
            if p.is_empty: continue
            r = 0.0
            for rr in np.arange(0.005, 0.6, 0.005):
                if sh.buffer(p, -rr).is_empty: break
                r = rr
            gapmax = max(gapmax, 2*r)
            if 2*r > 0.10: bad.append((round(z, 2), "gap %.3f" % (2*r)))
    ok = not bad and n > 0
    return ok, "tube layers %d (X %.2f-%.2f): min side deposit %.3f (>=0.40), max ring gap %.3f (<=0.10), defects %d %s" % (n, X0, X1, wmin, gapmax, len(bad), bad[:4])
# ------------------------------------------------------------------ P-BORE
def pbore(D, x0=None, x1=None):
    x0 = x0 or FLOOR+0.05; x1 = x1 or EXIT; intr = []
    for L, z in LZ(D).items():
        dz = z-33.0
        if abs(dz) >= 0.65: continue
        r = math.sqrt(0.65**2-dz*dz); s = (D["layer"] == L) & (xmax(D) >= x0) & (xmin(D) <= x1)
        if s.any():
            hit = sh.intersects(beads(D, s), box(x0, -r, x1, r))
            if hit.any(): intr.append((round(z, 2), sorted(set(str(D["feats"][f]) for f in D["feat"][s][hit]))[:2]))
    return not intr, "deposits of any tool incl. support inside D1.30 X %.2f-%.2f: %d layers %s (=0)" % (x0, x1, len(intr), intr[:3])
# ------------------------------------------------------------------ P-SUP
def contacts(D, x0=266.5):
    m, s = ~aux_mask(D), sup_mask(D); cells = set()
    Ls = sorted(set(D["layer"][s & (xmax(D) >= x0)].tolist()))
    zz = LZ(D)
    for L in Ls:
        a = s & (D["layer"] == L) & (xmax(D) >= x0)
        ga = sh.union_all(beads(D, a))
        for k in (1, 2, 3):           # support top z distance 0.24 = 2 layers: model sits 1-3 layers above the support top
            b = m & (D["layer"] == L+k) & (xmax(D) >= x0)
            if not b.any(): continue
            c = sh.intersection(ga, sh.union_all(beads(D, b)))
            if sh.is_empty(c) or c.area < 1e-6: continue
            x_0, y_0, x_1, y_1 = c.bounds
            gx, gy = np.meshgrid(np.arange(math.floor(x_0/.2)*.2+.1, x_1+.2, .2), np.arange(math.floor(y_0/.2)*.2+.1, y_1+.2, .2))
            ins = sh.contains_xy(c, gx.ravel(), gy.ravel())
            for X, Y in zip(gx.ravel()[ins], gy.ravel()[ins]):
                if X >= x0: cells.add((round(X, 1), round(Y, 1), round(zz[L+k], 2)))
    return cells
def psup(D, A):
    cB, cA = contacts(D), contacts(A)
    da = (len(cB)-len(cA))*0.04
    noz = [c for c in cB if c[0] >= 280.90 and math.hypot(c[1], c[2]-33.0) <= 1.40]
    ok = da <= 2.0 and not noz
    return ok, "support-contact cells X>=266.5: %d vs N6 %d -> new-N6 %.2f mm2 (<=2.0); contact cells X>=280.90 r<=1.40: %d %s (=0)" % (len(cB), len(cA), da, len(noz), noz[:3])
# ------------------------------------------------------------------ P-ISO
def gapshift(g, xg=None, d=0.12):     # control: the tube starts d aft of the dome end -> gap XE..XE+d, tube translated +d
    xg = XE if xg is None else xg
    if g.is_empty: return g
    return sh.union(sh.intersection(g, box(-1e3, -1e3, xg, 1e3)), sh.affinity.translate(sh.intersection(g, box(xg, -1e3, 1e3, 1e3)), xoff=d))
def iso(D, x0=266.5, gap=False):
    m, s = ~aux_mask(D), sup_mask(D); out = []; zz = LZ(D)
    for L in sorted(set(D["layer"][m & (xmax(D) >= x0)].tolist())):
        a = m & (D["layer"] == L) & (xmax(D) >= x0)
        b = (m | s) & (D["layer"] == L-1) & (xmax(D) >= x0-1)
        ga = sh.union_all(beads(D, a)); gb = sh.union_all(beads(D, b)) if b.any() else sh.Polygon()
        if gap and zz[L] <= 40: ga, gb = gapshift(ga), gapshift(gb)     # control acts on the tail cone only
        for p in sh.get_parts(ga):
            if sh.area(sh.intersection(p, gb)) < 0.01:
                c = sh.centroid(p)
                if c.x >= x0:
                    bx = p.bounds
                    lip = zz[L] <= 31.94 and bx[0] >= XE-1e-6 and bx[2] <= EXIT+1e-6 and abs(bx[1]) <= 0.60 and abs(bx[3]) <= 0.60 and (bx[3]-bx[1]) <= 0.60
                    out.append((L, zz[L], c.x, c.y, sh.area(p), lip))
    return out
def piso(D, A, gap=False):
    iB, iA = iso(D, gap=gap), iso(A)
    new = [b for b in iB if not any(abs(a[1]-b[1]) < 0.13 and math.hypot(a[2]-b[2], a[3]-b[3]) < 1.0 for a in iA)]
    ex = [b for b in new if b[5]]; new = [b for b in new if not b[5]]
    return not new, "isolated starts X>=266.5: candidate %d vs N6 %d; new non-exempt %d %s (=0); exempt bottom-lip islands (z<=31.94, X %.2f-exit, |Y|<=0.60, width<=0.60): %d %s" % (
        len(iB), len(iA), len(new), [(round(b[1], 2), round(b[2], 2), round(b[3], 2), round(b[4], 3)) for b in new[:4]], XE, len(ex), [(round(b[1], 2), round(b[2], 2), round(b[3], 2), round(b[4], 3)) for b in ex[:4]])
# ------------------------------------------------------------------ P-PORT (A5 section 4, on the ruled port: diameter, inset 0.10, depth 0.30, floor 0.50)
S0, N0, PR = np.array(V["port_skin"]), np.array(V["port_normal"]), V["port_dia"]/2
def pport(D, dia=None, need_span=None):
    rP = (dia or 2*PR)/2; need_span = need_span if need_span is not None else 1.00*(2*rP)/1.45
    n = N0/np.linalg.norm(N0); opn = []; lay = []; nfl = []; flr = []
    xs = np.arange(S0[0]-1.6, S0[0]+1.6, 0.02); ys = np.arange(S0[1]-1.6, S0[1]+1.6, 0.02); GX, GY = np.meshgrid(xs, ys)
    for L, z in LZ(D).items():
        if abs(z-S0[2]) > 1.0: continue
        P3 = np.c_[GX.ravel(), GY.ravel(), np.full(GX.size, z)]; v = P3-S0
        depth = -(v@n); rad = np.linalg.norm(v-np.outer(v@n, n), axis=1)
        rim = (rad <= rP) & (np.abs(depth) <= 0.02)
        if not rim.any(): continue
        rp = P3[rim][:, :2]; chord = np.max(np.linalg.norm(rp[:, None]-rp[None], axis=2))
        if chord < 0.45: continue
        lay.append(z)
        s = (D["layer"] == L) & (xmax(D) >= S0[0]-2) & (xmin(D) <= S0[0]+2)
        g = sh.union_all(beads(D, s)) if s.any() else sh.Polygon()
        reg = (rad <= rP-0.10) & (depth >= 0) & (depth <= 1.0)
        cov = sh.contains_xy(g, P3[reg, 0], P3[reg, 1]) if not g.is_empty else np.zeros(reg.sum(), bool)
        dmin = depth[reg][cov].min() if cov.any() else 9.0
        if dmin >= 0.30: opn.append(z)
        hasfl = ((rad <= rP-0.10) & (np.abs(depth-V["port_d"]) <= 0.05)).any()
        if hasfl: nfl.append(z)
        if hasfl and 0.40 <= dmin <= 0.60: flr.append(z)
    span = (max(opn)-min(opn)+0.12) if opn else 0.0
    ok = len(lay) > 0 and len(opn) == len(lay) and span >= need_span-1e-9 and len(nfl) > 0 and len(flr) == len(nfl)
    return ok, "port D%.2f: layers with chord >=0.45: %d; open to >=0.30 (inset 0.10): %d, span %.2f (>=%.2f); floor at depth %.2f+-0.10 in %d/%d floor layers" % (
        2*rP, len(lay), len(opn), span, need_span, V["port_d"], len(flr), len(nfl))
# ------------------------------------------------------------------ L2 socket readings
SOCK = {"BLG-R": (147.9, 10.528, 4.2), "BLG-L": (147.9, -10.528, 4.2), "NLG": (20.356, 0.0, 8.0), "peg": (95.5, 0.0, 4.0)}
def l2_read(D):
    m = ~aux_mask(D); R = {}
    for k, (cx, cy, r) in SOCK.items():
        s = m & (np.hypot(D["p0"][:, 0]-cx, D["p0"][:, 1]-cy) < r+1) | m & (np.hypot(D["p1"][:, 0]-cx, D["p1"][:, 1]-cy) < r+1)
        for L in np.unique(D["layer"][s]):
            q = s & (D["layer"] == L)
            for t in np.unique(D["tool"][q]):
                g = sh.intersection(sh.union_all(beads(D, q & (D["tool"] == t))), box(cx-r, cy-r, cx+r, cy+r))
                if g.is_empty: continue
                # land area, and socket-wall reading = distance from the socket centre to the nearest deposit
                R[(k, int(L), int(t))] = (g.area, sh.distance(sh.Point(cx, cy), g))
    return R
def l2(D, A):
    a, b = l2_read(A), l2_read(D); keys = set(a) | set(b); worst = (0, None)
    for k in keys:
        if k not in a or k not in b: worst = (np.inf, k); break
        d = max(abs(a[k][0]-b[k][0]), abs(a[k][1]-b[k][1]))
        if d > worst[0]: worst = (d, k)
    return worst[0] <= 0.005, "socket windows %s: %d layer/tool readings (land area, wall distance); worst |d| %.4f at %s (<=0.005)" % (
        list(SOCK), len(keys), worst[0], worst[1])
# ------------------------------------------------------------------ P-COST
def pcost(D, A, dg=None):
    dt = hms(D["time"])-hms(A["time"]); g = float(D["grams"])-float(A["grams"]) if dg is None else dg; dc = int(D["changes"])-int(A["changes"])
    ok = dt <= 1800 and g <= 5.50+1e-9 and dc <= 14
    sg = "-" if dt < 0 else "+"; adt = abs(int(dt))
    return ok, "P1 %s / %.2f g / %d changes vs N6 %s / %.2f g / %d -> %s%d:%02d:%02d, %+.2f g, %+d changes (caps +0:30:00, +5.50 g, +14)" % (
        D["time"], float(D["grams"]) if dg is None else float(A["grams"])+dg, int(D["changes"]), A["time"], float(A["grams"]), int(A["changes"]), sg, adt//3600, adt%3600//60, adt%60, g, dc)

if __name__ == "__main__":
    B, Bn, A, T = parse("R1"), parse("R1nb"), parse("N6"), parse("t1r2d")
    line("N9 deposited gates: candidate = %s (exit %.2f, floor %.2f, X_c %.2f), base N6 P1 own slice" % ((SLD/"R1-sliced.3mf").resolve(), EXIT, FLOOR, V["Xc"]))
    gate("P-COL''", pcol(B)); ctl("P-COL'' t1r2d slice", pcol(T))
    gate("P-NOZ", pnoz(B)); ctl("P-NOZ CAD wall 0.30", pnoz(B, synth_wall=0.30))
    gate("P-BORE", pbore(B)); ctl("P-BORE t1r2d slice", pbore(T))
    gate("P-SUP", psup(B, A)); ctl("P-SUP candidate sliced without P1-Blocker-APU", psup(Bn, A))
    gate("P-ISO'", piso(B, A))
    ctl("P-ISO' tube started 0.12 aft (deposits at X>=%.2f translated +0.12 in every layer, gap X %.2f-%.2f)" % (XE, XE, XE+0.12), piso(B, A, gap=True))
    gate("P-PORT", pport(B, need_span=0.59)); ctl("P-PORT N6 slice (no port)", pport(A, need_span=0.59))
    gate("P-COST", pcost(B, A)); ctl("P-COST fixture +5.51 g", pcost(B, A, dg=5.51))
    line("  info no-blocker slice: %s / %.2f g / %d changes" % (Bn["time"], float(Bn["grams"]), int(Bn["changes"])))
    line("DEPOSITED N9: %s" % ("ALL PASS" if not FAILS else "FAIL "+", ".join(FAILS)))
    if not any(f.startswith("ctl ") for f in FAILS): line("NEGATIVE CONTROL OK (all deposited controls)")
    (RUN/"gates_deposited.txt").write_text("\n".join(OUT)+"\n")
