"""Make src/g_lift_v4b.py from g_lift_v4.py: add a LOSSLESS segment pre-filter in sweep().
A point p is evaluated by the loop only where the stand-cloud distance dc(p + t u) <= 1.0 for some t in T. The filter drops p only
if NO stand-cloud point s has perpendicular (to u) distance <= 1.0 from p AND axial coordinate in [c_p - 1.0, c_p + TMAX + 1.0];
then dc(p + t u) > 1.0 for every t in [0, TMAX] and the loop would never call exact() for p (identical result). Grid: 0.5 mm cells in
the plane normal to u, per-cell min/max axial coordinate, dilated by 3 cells (>= floor(1.0/0.5)+1), points outside the padded grid dropped.
Also prints a progress line per pose (timing only)."""
from pathlib import Path
src = Path(__file__).parent / "src/g_lift_v4.py"; dst = Path(__file__).parent / "src/g_lift_v4b.py"
s = src.read_text()
import re as _re
m = _re.search(r"( +)d0 = tree\.query\(w, workers=-1, distance_upper_bound", s); assert m and len(_re.findall(r"d0 = tree\.query\(w,", s)) == 1
ind = m.group(1)
s = s[:m.start()] + ind + "kf = seg_keep(w, GRID); w, lab = w[kf], lab[kf]; FSTAT[0] += len(kf); FSTAT[1] += int(kf.sum())\n" + ind + "if not len(w): continue\n" + s[m.start():]
old_tree = "    tree = cKDTree(SC + shift); best = (np.inf,); bc = {}\n"
assert s.count(old_tree) == 1
s = s.replace(old_tree, old_tree + "    GRID = seg_grid(SC + shift); _tp = time.time()\n")
old_pose = "    for kpose, th in W[\"POSES\"]:\n        for var in (vars_ or [\"stop\"] + ANG):\n"
assert s.count(old_pose) == 1
s = s.replace(old_pose, "    for kpose, th in W[\"POSES\"]:\n        print(\"PROGRESS sweep pose %s start %.0fs filter kept %d/%d\" % (kpose, time.time() - _tp, FSTAT[1], FSTAT[0]), flush=True)\n        for var in (vars_ or [\"stop\"] + ANG):\n")
helper = '''
# ---- N12 v4b lossless segment pre-filter (see mk_v4b.py)
from scipy.ndimage import minimum_filter as _minf, maximum_filter as _maxf
FSTAT = [0, 0]
_U = d_w_ax / np.linalg.norm(d_w_ax); _E1 = np.cross(_U, [1.0, 0.0, 0.0]) if abs(_U[0]) < 0.9 else np.cross(_U, [0.0, 1.0, 0.0]); _E1 /= np.linalg.norm(_E1); _E2 = np.cross(_U, _E1)
_CELL, _RR, _KD = 0.5, 1.0, 3
def seg_grid(S_):
    a, b, c = S_ @ _E1, S_ @ _E2, S_ @ _U
    a0, b0 = a.min() - (_KD + 1) * _CELL, b.min() - (_KD + 1) * _CELL
    ia = np.floor((a - a0) / _CELL).astype(int); ib = np.floor((b - b0) / _CELL).astype(int)
    na, nb = ia.max() + _KD + 2, ib.max() + _KD + 2
    cmn = np.full((na, nb), np.inf); cmx = np.full((na, nb), -np.inf)
    np.minimum.at(cmn, (ia, ib), c); np.maximum.at(cmx, (ia, ib), c)
    sz = 2 * _KD + 1
    return a0, b0, _minf(cmn, size=sz, mode="constant", cval=np.inf), _maxf(cmx, size=sz, mode="constant", cval=-np.inf)
def seg_keep(w, G):
    a0, b0, cmn, cmx = G
    ia = np.floor((w @ _E1 - a0) / _CELL).astype(int); ib = np.floor((w @ _E2 - b0) / _CELL).astype(int); c = w @ _U
    inside = (ia >= 0) & (ib >= 0) & (ia < cmn.shape[0]) & (ib < cmn.shape[1])
    k = np.zeros(len(w), bool); ii = np.nonzero(inside)[0]
    k[ii] = (cmx[ia[ii], ib[ii]] >= c[ii] - _RR) & (cmn[ia[ii], ib[ii]] <= c[ii] + TMAX + _RR)
    return k
'''
anchor = "def sweep(shift=np.zeros(3), extra=None, vars_=None):\n"
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor)
assert "import time" in s or "time." in s
s = s.replace("gate-lines-glift-v4.txt", "gate-lines-glift-v4b.txt")
o = "d, i = tree0.query(w, workers=-1)"; assert s.count(o) == 1
s = s.replace(o, "d, i = tree0.query(w, workers=-1, distance_upper_bound=15.0)")   # bump placement search only (S-STAND min 4.41 < 15): same argmin
dst.write_text(s); print("wrote", dst)
