"""G-CORE deposited (N11 s4): on every P1A/P2 layer crossing a T1-T6 groove, the deposited section across the groove is one connected
piece with width >= 0.45.
Probe: at each groove line point on the layer, a probe line along the groove depth axis (P1A: body Y; P2: body Z mapped to the bed) through
the point; the deposited interval (union of bead capsules, all roles but aux) nearest the point is the section across the groove.
PASS: width >= 0.45 at every probe (width = deposited length along the probe inside the one connected piece that holds it), and that interval belongs to the layer's largest connected polygon (no island).
Control K-DEEP: both groove floors cut 0.10 deeper in the parsed stock (a strip of the groove's CAD width removed from the deposits at
depth d .. d+0.10 on both sides) -> must FAIL.
usage: g_core.py P1A GCODE3MF LINES_JSON LABEL [--expect-fail] [--k-deep]
       g_core.py P2  GCODE3MF LINES_JSON LABEL PLATES_SPEC [--expect-fail] [--k-deep]"""
import sys, json, math, zipfile, collections, numpy as np, shapely as sh
sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
from dep_read import moves, is_aux
A = sys.argv; plate, g3, lj, lab = A[1:5]; EXPF = "--expect-fail" in A; KD = "--k-deep" in A
LN = [l for l in json.load(open(lj)) if "pts" in l and l["side"] == "+"]
c = math.sqrt(.5); OFF = np.array([-86.51286869302052, -86.51284171903748, -16.090604782104492])
if plate == "P1A":
    def to_bed(P):   # body -> bed (inverse of body(): body XY = c(mx+my), c(my-mx))
        bx, by = P[:, 0], P[:, 1]; mx = c*(bx-by); my = c*(bx+by); return np.c_[mx+OFF[0], my+OFF[1], P[:, 2]+OFF[2]]
    def ndir(l): return np.array([c*-1.0, c*1.0])   # body +Y in bed xy
    def line_bed(l): return to_bed(np.array(l["pts"], float))
else:
    spec = json.load(open(A[5]))["tail_detail"]
    def nm_of(l): return "Stabilizer-L" if l["item"][2] == "L" else "Stabilizer-R"
    T5 = {l["item"][2]: np.array(l["pts"], float) for l in LN if l["item"].startswith("T5")}
    def line_bed(l):
        R = np.array(spec[nm_of(l)]["R"]); t = np.array(spec[nm_of(l)]["t"]); Pb = np.array(l["pts"], float)
        if l["item"].startswith("T6"):   # chordwise T6 carries a z placeholder: put it on the stab at that span (T5's z(|Y|), the stab dihedral)
            q = T5[l["item"][2]]; Pb[:, 2] = np.interp(np.abs(Pb[:, 1]), np.abs(q[:, 1]), q[:, 2])
        return Pb@R+t
    def ndir(l):
        R = np.array(spec[nm_of(l)]["R"]); v = np.array([0, 0, 1.0])@R; v = v[:2]; return v/np.linalg.norm(v)
# check the P1A inverse once
if plate == "P1A":
    q = to_bed(np.array([[340.0, 1.0, 50.0]])); m = q[0, :2]-OFF[:2]; assert abs(c*(m[0]+m[1])-340) < 1e-9 and abs(c*(m[1]-m[0])-1) < 1e-9
PB = [(l, line_bed(l)) for l in LN]
bb = np.vstack([p for _, p in PB]); lo, hi = bb.min(0)-3, bb.max(0)+3
raw = zipfile.ZipFile(g3).read("Metadata/plate_1.gcode")
L = collections.defaultdict(list); H = {}
for i, obj, z, h, role, tool, w, e, path in moves(raw):
    if is_aux(role): continue
    zl = z - 0.06   # layer key = the layer top (Z_HEIGHT) less half the nominal 0.12 layer: thick bridge moves (h 0.4) stay on their own layer
    if zl < lo[2] or zl > hi[2]: continue
    if path[:, 0].max() < lo[0] or path[:, 0].min() > hi[0] or path[:, 1].max() < lo[1] or path[:, 1].min() > hi[1]: continue
    L[round(zl, 4)].append(sh.buffer(sh.LineString(path), w/2, quad_segs=6)); H[round(zl, 4)] = h
ZS = np.array(sorted(L)); print("layers in groove box", len(ZS))
res = collections.defaultdict(list); bad = []
UC = {}
for l, P in PB:
    n = ndir(l); d = np.array(l["d"]) if "d" in l else np.full(len(P), 0.3); W = 0.43
    for k, q0 in enumerate(P):
        for zl in ZS[np.abs(ZS-q0[2]) <= W/2]:   # every layer that crosses the groove (groove width W across the layers)
          q = q0
          if zl not in UC: UC[zl] = sh.union_all(L[zl])
          U = UC[zl]
          if KD:   # cut both groove floors 0.10 deeper locally (strip W along the groove tangent, depth d..d+0.10 on both faces)
              tg = (P[min(k+1, len(P)-1)]-P[max(k-1, 0)])[:2]; tg = tg/max(np.linalg.norm(tg), 1e-9)
              pr = U.intersection(sh.LineString([q[:2]-3*n, q[:2]+3*n]))
              segs = [g for g in getattr(pr, "geoms", [pr]) if not g.is_empty and g.length > 0]
              if segs:
                  g = min(segs, key=lambda g: g.distance(sh.Point(q[:2]))); a0, a1 = np.array(g.coords[0]), np.array(g.coords[-1])
                  for e_ in (a0, a1):
                      inn = (a1 if e_ is a0 else a0)-e_; inn = inn/max(np.linalg.norm(inn), 1e-9)
                      cen = e_+inn*0.05
                      U = U.difference(sh.LineString([cen-tg*W/2, cen+tg*W/2]).buffer(0.05, cap_style="flat"))
          pr = U.intersection(sh.LineString([q[:2]-3*n, q[:2]+3*n]))
          segs = [g for g in getattr(pr, "geoms", [pr]) if not g.is_empty and g.length > 0]
          if not segs: res[l["item"]].append(0.0); bad.append((l["item"], round(float(zl), 3), 0.0, "no deposit")); continue
          g = min(segs, key=lambda g: g.distance(sh.Point(q[:2]))); wdt = g.length
          near = [p for p in getattr(U, "geoms", [U]) if p.distance(sh.Point(q[:2])) <= 1.0]
          pc = min(getattr(U, "geoms", [U]), key=lambda p: p.distance(g))   # the connected piece holding the nearest interval
          wdt = sum(x.length for x in segs if pc.buffer(1e-6).contains(x))   # material across the groove within that one piece (bead seams inside it are not breaks)
          island = len(near) != 1   # the section around the groove must be one connected piece
          res[l["item"]].append(wdt)
          if wdt < 0.45 or island: bad.append((l["item"], round(float(zl), 3), round(wdt, 3), "island" if island else "thin"))
ok = len(bad) == 0 and sum(len(v) for v in res.values()) > 0
for it, v in sorted(res.items()): print("CORE %s %s %s: probes %d, min width %.3f, median %.3f" % (lab, plate, it, len(v), min(v), float(np.median(v))))
tag = "CONTROL" if EXPF else "GATE"
print("%s G-CORE %s %s: probes %d, failing %d (first %s) -> %s" % (tag, plate, lab, sum(len(v) for v in res.values()), len(bad), bad[:3], "PASS" if ok else "FAIL"))
if EXPF: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
