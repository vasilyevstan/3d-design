"""G9-W2 (lead final F-A): WR/WL leg insertion sweep on deposited stock, recentred pose.
    n5_g9w2.py P2_3MF P5_3MF [--control-old P5_OLD_3MF]
Pose: the challenger's recentred pose (WR Y -0.06, WL Y +0.04, 0.02 forward = -X). The leg stock (P5) is raised
0 -> +0.30 in 0.02 steps into the P2 wing deposits. Two regions: shoulder (Z land-0.6 .. land+0.6) and tenon/roof
(Z land+0.6 .. land+3.5). A region "stops" the leg at the first step adding >= 0.0003 mm3 (0.015 mm2 x 0.02).
PASS: the shoulder stops first, at <= +0.16, and the tenon/roof overlap at shoulder stop + 0.06 is <= 0.005 mm3.
Controls (must FAIL): the k13 legs (P5 old); a roof-only obstruction over the tenon footprint, clear at nominal depth,
blocking the last 0.04 before the shoulder stop."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from n5_c03 import layers, stock, shift, obj_lo, HOSTS, N5, DA

STOP = .0003
POSE = {"WR": (-1, -3), "WL": (-1, 2)}    # (ix, iy) cells of 0.02: forward 0.02, Y -0.06 / +0.04


def sweep(lp_s, hq_s, lp_t, hq_t, ix, iy):
    rows = []
    for iz in range(0, 16):
        a = float((shift(lp_s, ix, iy, iz) & hq_s).sum()*DA**3)
        b = float((shift(lp_t, ix, iy, iz) & hq_t).sum()*DA**3)
        rows.append((round(iz*DA, 2), a, b))
    return rows


def judge(rows):
    def onset(k):
        prev = rows[0][k]
        if prev >= STOP:
            return 0.
        for r in rows[1:]:
            if r[k]-prev >= STOP:
                return r[0]
            prev = r[k]
        return None
    s, t = onset(1), onset(2)
    tip_at = None
    if s is not None:
        tip_at = next((r[2] for r in rows if abs(r[0]-(s+.06)) < 1e-6), rows[-1][2])
    ok = s is not None and s <= .16 + 1e-9 and (t is None or t > s) and tip_at is not None and tip_at <= .005
    return dict(shoulder_stop=s, tip_stop=t, tip_overlap_at_shoulder_plus_006=tip_at, ok=bool(ok))


def grids(h, P2, P5, WI, LE):
    x, y, z, d = HOSTS[h]
    sg = -1 if h == "WL" else 1
    leg_lay = json.loads((P5.parent/"layout.json").read_text())
    vR = np.load(N5/"wing/w6/Wing-R-n5.npz")["v"].astype(float)
    LR = np.array([[1, 0, 0], [0, 0, sg], [0, -sg, 0.]]); lt = np.array(leg_lay[h+"-leg"]["offset"])
    rr = np.array([[1, 0, 0], [0, 0, -sg], [0, 1, 0.]]); wr = rr.copy(); wr[2, 1] = sg
    HR, HT = wr, obj_lo(P2, "Wing-"+h[1])-(vR@rr.T).min(0)
    xx = np.arange(-2.6, 2.601, DA)+x+.003
    yy = np.arange(-5.5 if sg > 0 else -2.5, 2.5 if sg > 0 else 5.5, DA)+y+.007
    gs = np.array(np.meshgrid(xx, yy, np.arange(-.6, .6, DA)+z+.011, indexing="ij"))
    gt = np.array(np.meshgrid(np.arange(-1.3, 1.301, DA)+x+.003, np.arange(-1.6, 1.601, DA)+y+.007,
                              np.arange(.6, d+.45, DA)+z+.011, indexing="ij"))
    return (stock(LE, LR, lt, gs), stock(WI, HR, HT, gs), stock(LE, LR, lt, gt), stock(WI, HR, HT, gt), gt)


def main():
    a = sys.argv[1:]
    old = None
    if "--control-old" in a:
        i = a.index("--control-old"); old = Path(a[i+1]); a = a[:i]+a[i+2:]
    P2, P5 = Path(a[0]), Path(a[1])
    WI = layers(P2, zmax=32)
    res, ok, ctl = {}, True, True
    for h in ("WR", "WL"):
        lp_s, hq_s, lp_t, hq_t, gt = grids(h, P2, P5, WI, layers(P5))
        ix, iy = POSE[h]
        rows = sweep(lp_s, hq_s, lp_t, hq_t, ix, iy); j = judge(rows)
        res[h] = dict(rows=rows, **j); ok &= j["ok"]
        print("G9-W2 %s recentred (dX -0.02, dY %+.2f): shoulder stop %s, tenon/roof stop %s, tip overlap at shoulder+0.06 %s mm3 -> %s"
              % (h, iy*DA, j["shoulder_stop"], j["tip_stop"], j["tip_overlap_at_shoulder_plus_006"], "PASS" if j["ok"] else "FAIL"), flush=True)
        print("   sweep (raise, shoulder mm3, tenon/roof mm3):", [(r[0], round(r[1], 4), round(r[2], 4)) for r in rows], flush=True)
        # control: roof-only obstruction over the tenon footprint, clear at nominal, blocking the last 0.04
        s = j["shoulder_stop"] if j["shoulder_stop"] is not None else .16
        lp0 = shift(lp_t, ix, iy, 0)
        foot = lp0.any(axis=2)
        zt = gt[2][0, 0][np.flatnonzero(lp0.any(axis=(0, 1)))].max()
        obst = foot[:, :, None] & (gt[2] >= zt+s-.04+DA/2)
        jc = judge(sweep(lp_s, hq_s, lp_t, hq_t | obst, ix, iy))
        print("CONTROL G9-W2 %s roof-only obstruction at tip %.3f + %.2f: shoulder %s tip %s -> %s" % (
            h, zt, s-.04, jc["shoulder_stop"], jc["tip_stop"], "NEGATIVE CONTROL OK" if not jc["ok"] else "CONTROL PASSED (BAD)"), flush=True)
        ctl &= not jc["ok"]; res[h]["control_roof"] = jc
        if old is not None:
            lo_s, _, lo_t, _, _ = grids(h, P2, old, WI, layers(old))
            jo = judge(sweep(lo_s, hq_s, lo_t, hq_t, ix, iy))
            print("CONTROL G9-W2 %s k13 legs: shoulder %s tip %s tip overlap %s -> %s" % (
                h, jo["shoulder_stop"], jo["tip_stop"], jo["tip_overlap_at_shoulder_plus_006"], "NEGATIVE CONTROL OK" if not jo["ok"] else "CONTROL PASSED (BAD)"), flush=True)
            ctl &= not jo["ok"]; res[h]["control_k13"] = jo
    print("GATE G9-W2", "PASS" if ok else "FAIL", "| controls", "NEGATIVE CONTROL OK" if ctl else "NEGATIVE CONTROL FAILED", flush=True)
    (P5.parent/"g9w2.json").write_text(json.dumps(res, indent=1, default=float))
    sys.exit(0 if ok and ctl else 1)


if __name__ == "__main__":
    main()
