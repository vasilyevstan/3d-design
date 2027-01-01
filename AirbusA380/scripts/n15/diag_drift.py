#!/usr/bin/env python3
"""Diagnostic only (no gate): where do the G-DRIFT unmatched P1F roads sit? Same matching as paths_a380.drift(), but each
unmatched road keeps role, object id, course and body XY. Prints counts by role, by course band and by body-XY cluster.
usage: diag_drift.py N15.gcode.3mf[:plate] N12.gcode.3mf[:plate] [--zmax Z]"""
import sys, re, argparse
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "mouth"))
import paths_a380 as PA  # noqa: E402
import mouth_lib as M  # noqa: E402

NUM = PA.NUM


def courses(fh, zmax=None):
    x = y = 0.0; role = ""; obj = -1; cur = []; zcur = None
    for raw in fh:
        s = raw.decode("ascii", "ignore")
        if s.startswith("; Z_HEIGHT:"):
            zn = round(float(s[11:]), 4)
            if zcur is not None and cur: yield zcur, cur
            if zmax is not None and zn > zmax + 1e-6: return
            zcur, cur = zn, []
            continue
        if s.startswith("; FEATURE:"): role = s[10:].strip(); continue
        if s.startswith("; OBJECT_ID:"): obj = int(s[12:].strip() or -1); continue
        if s[0] != "G": continue
        if s.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            q = dict(NUM.findall(s.split(";", 1)[0]))
            nx, ny = float(q.get("X", x)), float(q.get("Y", y))
            e = float(q.get("E", 0.0))
            if e > 0 and (nx != x or ny != y) and s[1] != "0" and zcur is not None:
                cur.append((x, y, nx, ny, e, role, obj))
            x, y = nx, ny
    if zcur is not None and cur: yield zcur, cur


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("n15"); ap.add_argument("n12"); ap.add_argument("--zmax", type=float)
    a = ap.parse_args()
    ga, gb = courses(PA.open_plate(a.n15), a.zmax), courses(PA.open_plate(a.n12), a.zmax)
    by_role = [Counter(), Counter()]; by_z = [Counter(), Counter()]; by_obj = [Counter(), Counter()]; cells = [Counter(), Counter()]
    tot = [Counter(), Counter()]; ebad = Counter(); ebad_ex = []
    while True:
        A_ = next(ga, None); B_ = next(gb, None)
        if A_ is None or B_ is None: break
        za, ra = A_; zb, rb = B_
        if abs(za - zb) > 1e-4: print("course z differs", za, zb); break
        ra = [r for r in ra if not r[5].startswith(PA.SKIPM)]; rb = [r for r in rb if not r[5].startswith(PA.SKIPM)]
        A = np.array([r[:5] for r in ra], float).reshape(-1, 5); B = np.array([r[:5] for r in rb], float).reshape(-1, 5)
        ma = ~PA.masked(A[:, :4], za) if len(A) else np.zeros(0, bool); mb = ~PA.masked(B[:, :4], zb) if len(B) else np.zeros(0, bool)
        ra = [r for r, k in zip(ra, ma) if k]; rb = [r for r, k in zip(rb, mb) if k]; A = A[ma]; B = B[mb]
        for side, (X, Y, RX) in enumerate(((A, B, ra), (B, A, rb))):
            for r in RX: tot[side][r[5]] += 1
            if not len(X): continue
            if not len(Y):
                hb = np.full(len(X), 9.0); eb = np.zeros(len(X))
            else:
                Yf = np.r_[Y[:, :4], Y[:, [2, 3, 0, 1]]]; Ye = np.r_[Y[:, 4], Y[:, 4]]
                ii = cKDTree(Yf).query(X[:, :4], k=min(4, len(Yf)))[1].reshape(len(X), -1)
                P = Yf[ii]
                h = np.maximum(np.hypot(P[..., 0] - X[:, None, 0], P[..., 1] - X[:, None, 1]), np.hypot(P[..., 2] - X[:, None, 2], P[..., 3] - X[:, None, 3]))
                k = h.argmin(1); hb = h[np.arange(len(X)), k]; eb = np.abs(Ye[ii[np.arange(len(X)), k]] - X[:, 4])
            bad = hb > 0.050
            if side == 0:
                for q in np.where(~bad & (eb > 0.002))[0]:
                    ebad[RX[q][5]] += 1
                    if len(ebad_ex) < 12: ebad_ex.append((za, RX[q][5], tuple(np.round(X[q, :4], 3)), round(float(X[q, 4]), 5), round(float(eb[q]), 5)))
            if not bad.any(): continue
            bodyxy = M.to_body(X[bad][:, 0:2])
            for q, bxy in zip(np.where(bad)[0], bodyxy):
                r = RX[q]
                by_role[side][r[5]] += 1; by_obj[side][r[6]] += 1
                by_z[side][round(za, 2) if za <= 1.0 else int(za)] += 1
                cells[side][(int(bxy[0] // 10) * 10, int(bxy[1] // 5) * 5)] += 1
    for side, lab in ((0, "N15"), (1, "N12")):
        print("== %s unmatched by role:" % lab, sorted(by_role[side].items(), key=lambda t: -t[1]))
        print("   %s totals by role (outside masks):" % lab, sorted(tot[side].items(), key=lambda t: -t[1])[:14])
        print("   %s unmatched by object id:" % lab, by_obj[side].most_common(12))
        print("   %s unmatched by course (<=1.0 exact, else int plate mm):" % lab, sorted(by_z[side].items())[:60])
        print("   %s unmatched by body cell (X//10, Y//5):" % lab, cells[side].most_common(25))
    print("== |dE| > 0.002 on matched N15 roads by role:", ebad.most_common(), "examples", ebad_ex)


if __name__ == "__main__":
    main()
