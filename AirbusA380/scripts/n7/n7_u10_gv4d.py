"""A10 s4.4 G-V4-D (post-STOP u10p, no geometry change): the NLG lamp on deposited P4 white (T0) bead stock.
Stock: packed P4 beads (capsule reconstruction, n7_u10_insert.StockT, tools=(0,)) in the N-stand CAD body frame, sampled on a
0.01 grid in the leg frame of the CAD G-V4 (a = (u_z, 0, -u_x) aft, y lateral, s along the leg axis from P; forward = -a).
Lamp = 3D connected component (26-neighbour) of white stock forward of the D1.50 barrel (a < 0, r > 0.75) in s 4.0..5.5 that
is attached to the barrel band (has stock at r <= 0.80).
Face = that component's stock >= 0.40 proud (proud = -a - 0.75, the CAD G-V4 definition, |y| <= 0.80); its footprint on the
(y, s) face plane is 2D-connected (8-neighbour) and its transverse width = longest contiguous y run of the footprint at one s,
centre to centre.
PASS: a lamp with a face whose connected footprint is >= 0.45 wide across (transverse) and >= 0.40 proud.
Controls (stock mutations of the same deposited grid, each must FAIL): K-SPUR the challenger's 0.06 (y) x 0.08 (s) integral spur
to the CAD tip (a -1.50) after removing the stock forward of a -1.001; K-CUT the stock forward of a -1.001 removed (CAD 0.251
proud); K-FLOAT the lamp detached by a 0.04 slab at a -1.10..-1.06 (connectivity).
usage: n7_u10_gv4d.py --units DIR --p4 DIR[,DIR] --labels L[,L] --out JSON
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).parent))
import n5_c03 as C
from n7_u10_insert import StockT

H = .01
WMIN, PMIN, RB = .45, .40, .75
ST = np.ones((3, 3, 3), bool)


def runs_max(m1):
    """longest run of True in a 1D bool array"""
    if not m1.any():
        return 0
    d = np.diff(np.r_[0, m1.astype(int), 0]); s0 = np.where(d == 1)[0]; e0 = np.where(d == -1)[0]
    return int((e0-s0).max())


def judge(occ, X, Y, S):
    r = np.hypot(X, Y)
    cand = occ & (X < 0) & (r > RB) & (S >= 4.0-1e-9) & (S <= 5.5+1e-9)
    lab, n = ndi.label(cand, ST)
    att = np.zeros(n+1, bool); att[np.unique(lab[cand & (r <= .80)])] = True; att[0] = False
    proud = -X-RB
    best = None
    sl = ndi.find_objects(lab)
    for c in range(1, n+1):
        o = sl[c-1]
        m = lab[o] == c
        if m.sum() < 20 and not att[c]:
            continue
        Xo, Yo, Po = X[o], Y[o], proud[o]
        mp = m & (np.abs(Yo) <= .80)
        pr_ = float(Po[mp].max()) if mp.any() else -9.
        face = m & (Po >= PMIN-1e-9) & (np.abs(Yo) <= .80)
        fw, fs, fa, fvox = 0., 0., 0., 0
        if face.any():
            fp = face.any(0)                       # (ny, ns) footprint on the face plane
            l2, n2 = ndi.label(fp, np.ones((3, 3), bool))
            for k in range(1, n2+1):
                f2 = l2 == k
                w = max(runs_max(f2[:, j]) for j in np.where(f2.any(0))[0])
                w = (w-1)*H if w else 0.
                if w > fw:
                    js = np.where(f2.any(0))[0]
                    fw, fs, fa, fvox = w, (js.max()-js.min())*H, f2.sum()*H*H, int(f2.sum())
        rec = dict(comp=c, vox=int(m.sum()), attached=bool(att[c]), proud=round(pr_, 4), face_width=round(fw, 4), face_along=round(fs, 4),
                   face_area=round(fa, 4))
        ok = rec["attached"] and pr_ >= PMIN-1e-9 and fw >= WMIN-1e-9
        rec["pass"] = bool(ok)
        key = (ok, pr_ >= PMIN-1e-9 and fw >= WMIN-1e-9, rec["attached"], fw, pr_)
        if best is None or key > best[0]:
            best = (key, rec)
    if best is None:
        return dict(pass_=False, n=0, rec=None, why="no white stock forward of the D1.50 barrel")
    rec = best[1]
    why = []
    if not rec["attached"]:
        why.append("not attached to the barrel (connectivity)")
    if rec["proud"] < PMIN-1e-9:
        why.append("proud %.3f < 0.40" % rec["proud"])
    if rec["face_width"] < WMIN-1e-9:
        why.append("face width %.3f < 0.45" % rec["face_width"])
    return dict(pass_=rec["pass"], n=n, rec=rec, why="; ".join(why) or "all predicates pass")


def line(tag, what, j):
    r = j["rec"] or {}
    return ("%s G-V4-D %s: %s -> %s (components %d; lamp comp %s vox %s attached %s; proud %s (>= 0.40, CAD def -a - 0.75 at |y| <= 0.80); "
            "face >= 0.40 proud: connected width across %s (>= 0.45, centre to centre at 0.01), along the leg %s, area %s mm2)"
            % (tag, what, j["why"], "PASS" if j["pass_"] else "FAIL", j["n"], r.get("comp"), r.get("vox"), r.get("attached"), r.get("proud"),
               r.get("face_width"), r.get("face_along"), r.get("face_area")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units"); ap.add_argument("--p4"); ap.add_argument("--labels"); ap.add_argument("--out")
    a = ap.parse_args()
    units = Path(a.units)
    inf = json.loads((units/"units.json").read_text())["N-stand"]
    P, u = np.asarray(inf["P"], float), np.asarray(inf["u"], float)
    R = np.c_[np.array([u[2], 0, -u[0]]), np.array([0, 1., 0]), u]
    xs = np.round(np.arange(-1.90, 1e-9, H), 4); ys = np.round(np.arange(-1.10, 1.10+1e-9, H), 4); ss = np.round(np.arange(3.90, 5.60+1e-9, H), 4)
    X, Y, S = np.meshgrid(xs, ys, ss, indexing="ij")
    B = P+np.stack([X, Y, S], -1)@R.T
    v = np.load(units/"parts/N-stand.npz")["v"].astype(float)
    PM = np.array(inf["print_M"], float)
    out, allok, ctlok = {}, True, True
    for lab_, p4 in zip(a.labels.split(","), a.p4.split(",")):
        p4 = Path(p4)
        lay = json.loads((p4/"layout.json").read_text())
        UL = C.layers(p4/"sliced.3mf")
        Uw = StockT(UL, PM[:3, :3], PM[:3, 3]+np.array(lay["N-stand"]["offset"], float), v.min(0)-.3, v.max(0)+.3, tools=(0,))
        occ = np.zeros(X.shape, bool)
        for i in range(X.shape[0]):
            occ[i] = Uw(B[i])
        print("INFO %s N-stand white stock voxels in the leg-frame box: %d (grid %s at 0.01)" % (lab_, int(occ.sum()), list(X.shape)), flush=True)
        if not occ.any():
            print("GATE G-V4-D %s ERROR: no white stock in the box (frame)" % lab_, flush=True); sys.exit(2)
        g = judge(occ, X, Y, S); print(line("GATE", "%s N lamp (deposited P4 white)" % lab_, g), flush=True)
        allok &= g["pass_"]
        win = (S >= 4.0-1e-9) & (S <= 5.5+1e-9)
        cut = occ & ~(win & (X < -1.001))
        rec = g["rec"] or {}
        fr = occ & win & (X <= -RB-PMIN) & (np.abs(Y) <= .8)
        yc = float(np.median(Y[fr])) if fr.any() else 0.; sc = float(np.median(S[fr])) if fr.any() else 4.95
        spur = cut | (win & (X >= -1.50-1e-9) & (X < -1.001) & (np.abs(Y-yc) <= .03+1e-9) & (np.abs(S-sc) <= .04+1e-9))
        flo = occ & ~(win & (X > -1.10) & (X < -1.06))
        res = dict(gate=g)
        for name, desc, m in (("K-SPUR", "challenger 0.06 (y) x 0.08 (s) integral spur to a -1.50 at y %.2f s %.2f, stock forward of a -1.001 removed" % (yc, sc), spur),
                              ("K-CUT", "stock forward of a -1.001 removed (lamp cut, CAD 0.251 proud)", cut),
                              ("K-FLOAT", "lamp detached by a 0.04 slab at a -1.10..-1.06", flo)):
            j = judge(m, X, Y, S); res[name] = j
            ok = not j["pass_"]; ctlok &= ok
            print(line("NEGATIVE CONTROL", "%s %s (%s)" % (lab_, name, desc), j) + (" -> NEGATIVE CONTROL OK (fails as required)" if ok else " -> NEGATIVE CONTROL BAD (control passed)"), flush=True)
        out[lab_] = res
    Path(a.out).write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print("GATE G-V4-D overall %s; controls %s" % ("PASS" if allok else "FAIL", "all FAIL as required" if ctlok else "a control PASSED (BAD)"), flush=True)
    sys.exit(0 if (allok and ctlok) else 1)


if __name__ == "__main__":
    main()
