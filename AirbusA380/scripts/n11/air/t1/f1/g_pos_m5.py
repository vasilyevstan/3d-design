"""F1 G-POS-M5 v3 (CAD, N10 vs candidate aft-body-1..4, the g_cad.py removed-surface method: candidate surface farther than 0.02 from N10).
stbd box X 340-345.5 Y 2..6 Z 41-45: centre X 342.5 +-0.3, Z 43.0 +-0.3, clearance to the stub (X 339.4) and the shroud (X 350.5) >= 1.0.
port box (mirror): F1 withdrawn -> removed points must be 0 (G-PORT-CLEAN binds the surface to 2 ULP).
usage: g_pos_m5.py N10_DIR CAND_DIR LABEL [--expect-fail]"""
import sys, numpy as np, trimesh
N10, C, LAB = sys.argv[1:4]; EF = "--expect-fail" in sys.argv
ld = lambda d: trimesh.util.concatenate([trimesh.load("%s/aft-body-%d.stl" % (d, k)) for k in (1, 2, 3, 4)])
old, new = ld(N10), ld(C)
def removed(lo, hi, n=40000):
    lo, hi = np.array(lo), np.array(hi); T = new.vertices[new.faces]; k = ((T >= lo) & (T <= hi)).all(2).any(1)
    c = new.submesh([np.nonzero(k)[0]], append=True); q, _ = trimesh.sample.sample_surface(c, n, seed=2)
    q = q[((q >= lo) & (q <= hi)).all(1)]; _, d, _ = trimesh.proximity.closest_point(old, q); return q[d > 0.02]
qs = removed([340.0, 2, 41.0], [345.5, 6, 45.0]); qp = removed([340.0, -6, 41.0], [345.5, -2, 45.0])
if len(qs):
    c = (qs.min(0) + qs.max(0)) / 2; cs, csh = qs[:, 0].min() - 339.4, 350.5 - qs[:, 0].max()
    oks = abs(c[0] - 342.5) <= 0.3 and abs(c[2] - 43.0) <= 0.3 and cs >= 1.0 and csh >= 1.0
    ts = "stbd centre X %.3f Z %.3f clr stub %.3f shroud %.3f" % (c[0], c[2], cs, csh)
else: oks, ts = False, "stbd: nothing removed"
okp = len(qp) == 0
ok = oks and okp
print("%s G-POS-M5 v3 %s: %s; port (withdrawn) removed samples %d (must be 0) (centre +-0.3, clearances >= 1.0) -> %s"
      % ("CONTROL" if EF else "GATE", LAB, ts, len(qp), "PASS" if ok else "FAIL"))
if EF: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
