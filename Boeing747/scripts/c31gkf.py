"""C31 FINAL-B B3 gate G-KF: forward keel x160 50-150 against the deskewed ACAP p.28 side view, with its three controls.

usage: c31gkf.py RUN [OUT_JSON]      (RUN = a C31 base build: RUN/stl/Fuselage_*.stl in C29 units, RUN/geometry.json)

Reference  ACAP p028_0.png, deskew +0.3910 deg (bicubic, fill 255); REG side nose_col 485.0, ground_row 1833.94, 21.892 px/m.
Ink mask   ink < 128, 5x5 opening, minus vertical straight lines (1x140 opening dilated 3x7).
ACAP keel  per x_m = 1.0 .. 24.0 step 0.1: column round(485 + 21.892 x_m), rows gS - 6.5 s .. gS - 1.4 s; the LAST stroke 3-14 px
           wide; h = (gS - stroke centre) / s (m above ground).
Model keel centreline min z of the Fuselage_* STL triangles at y = +-0.013, x_u = x_m / 0.353315.
Register   c = median(h / 0.353315 - keel) over x_u 4 - 20.5; n >= 25 and IQR <= 0.15.
Residual   r = keel - (h / 0.353315 - c) over x160 50-150 (x160 = x_u * 1.766575 * 1.25); excluded: x_u 21-23.5 (nose-gear seat) and
           samples > 0.40 u from the 7-sample running median of r (window clamped inside the sequence at its ends); n >= 60.
PASS       median |r| <= 0.15, max |r| <= 0.35, |mean r| <= 0.12 (C29 units).
Controls   analytic lower-lobe keel shifts of the BUILT mesh at y = 0 (sin a = -1: the keel moves by exactly -Delta/scale * dw):
           (a) ruled 49.5 -> 87.0, (b) no belly, (c) early 70 -> 115; each must FAIL at c, c - 0.08 and c + 0.05.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import glob
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

RUN = Path(sys.argv[1])
OUTJ = Path(sys.argv[2]) if len(sys.argv) > 2 else RUN / "c31_gkf.json"
PAGE = str(CP.c30("ref/pages/p028_0.png"))
UM = 0.353315                       # m per C29 unit
SB = 1.766575 * 1.25                # C29 unit -> x160 mm
DELTA = 1.70 / SB                   # 0.76993 u lower-lobe drop in the constant barrel
NS, GS, SPX = 485.0, 1833.94, 21.892
MED_MAX, MAX_MAX, BIAS_MAX = 0.15, 0.35, 0.12
ST = [float(v) for v in os.environ.get("C31_BELLY_X", "80.0,150.0,270.0,307.5").split(",")]


def wfun(x_u, st):
    if st is None:
        return 0.0
    a, b, c, d = st
    u = x_u * SB
    if u <= a or u >= d:
        return 0.0
    if u < b:
        return (1 - math.cos(math.pi * (u - a) / (b - a))) / 2
    if u <= c:
        return 1.0
    return (1 + math.cos(math.pi * (u - c) / (d - c))) / 2


def load_stl(f):
    b = open(f, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def line_z(T, x, y):
    v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]
    d = (v1[:, 1] - v2[:, 1]) * (v0[:, 0] - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (v0[:, 1] - v2[:, 1])
    m = np.abs(d) > 1e-12
    dd = np.where(m, d, 1)
    a = ((v1[:, 1] - v2[:, 1]) * (x - v2[:, 0]) + (v2[:, 0] - v1[:, 0]) * (y - v2[:, 1])) / dd
    b = ((v2[:, 1] - v0[:, 1]) * (x - v2[:, 0]) + (v0[:, 0] - v2[:, 0]) * (y - v2[:, 1])) / dd
    c = 1 - a - b
    k = m & (a >= 0) & (b >= 0) & (c >= 0)
    return a[k] * v0[k, 2] + b[k] * v1[k, 2] + c[k] * v2[k, 2]


def acap_keel():
    im = Image.open(PAGE).convert("L")
    d = np.asarray(im.rotate(0.3910, resample=Image.BICUBIC, fillcolor=255), float)
    o = nd.binary_opening(d < 128, structure=np.ones((5, 5)))
    v = nd.binary_opening(d < 128, structure=np.ones((140, 1)))
    o2 = o & ~nd.binary_dilation(v, structure=np.ones((3, 7)))
    out = {}
    r0, r1 = int(GS - 6.5 * SPX), int(GS - 1.4 * SPX)
    for i in range(10, 241):
        xm = i / 10
        col = int(round(NS + xm * SPX))
        seg = o2[r0:r1, col].astype(np.int8)
        dif = np.diff(np.r_[0, seg, 0])
        st, en = np.nonzero(dif == 1)[0], np.nonzero(dif == -1)[0] - 1
        rr = [(r0 + a, r0 + b) for a, b in zip(st, en) if 3 <= b - a + 1 <= 14]
        if rr:
            a, b = rr[-1]
            out[round(xm, 1)] = (GS - (a + b) / 2) / SPX
    return out


def evaluate(keel, ac, dkeel=lambda x: 0.0, dc=0.0):
    """keel: {x_m: model keel (u)} of the built mesh; dkeel(x_u): analytic shift (controls)."""
    nose = [ac[xm] / UM - (keel[xm] + dkeel(xm / UM)) for xm in sorted(keel) if xm in ac and 4 <= xm / UM <= 20.5]
    c = float(np.median(nose)) + dc
    q1, q3 = np.percentile(nose, [25, 75])
    rows = []
    for xm in sorted(keel):
        xu = xm / UM
        if xm not in ac or not (50 <= xu * SB <= 150) or 21 <= xu <= 23.5:
            continue
        k = keel[xm] + dkeel(xu)
        rows.append([xm, xu, xu * SB, ac[xm], k, k - (ac[xm] / UM - c)])
    r = np.array([row[5] for row in rows])
    # 7 consecutive samples, centred where possible and clamped inside the sequence at its ends (always 7 real samples; a
    # truncated end window would let two trailing stroke hits out-vote the keel)
    rm = np.array([np.median(r[min(max(0, i - 3), len(r) - 7):min(max(0, i - 3), len(r) - 7) + 7]) for i in range(len(r))])
    keep = np.abs(r - rm) <= 0.40
    rk = r[keep]
    res = dict(c=c, n_nose=len(nose), iqr=float(q3 - q1), n=int(keep.sum()), n_out=int((~keep).sum()),
               med=float(np.median(np.abs(rk))), max=float(np.abs(rk).max()), bias=float(rk.mean()),
               rows=[row + [bool(kp)] for row, kp in zip(rows, keep)])
    res["reg_ok"] = res["n_nose"] >= 25 and res["iqr"] <= 0.15
    res["ok"] = (res["reg_ok"] and res["n"] >= 60 and res["med"] <= MED_MAX and res["max"] <= MAX_MAX
                 and abs(res["bias"]) <= BIAS_MAX)
    return res


def main():
    T = np.concatenate([load_stl(f) for f in sorted(glob.glob(str(RUN / "stl" / "Fuselage_*.stl")))])
    ac = acap_keel()
    keel = {}
    for i in range(10, 241):
        xm = i / 10
        z = np.r_[line_z(T, xm / UM, 0.013), line_z(T, xm / UM, -0.013)]
        if len(z):
            keel[round(xm, 1)] = float(z.min())
    g = evaluate(keel, ac)
    fmt = lambda e: f"median {e['med']:.3f} max {e['max']:.3f} bias {e['bias']:+.3f} (n {e['n']}, out {e['n_out']}, c {e['c']:.3f})"
    print(f"G-KF registration: c {g['c']:.3f} over x_u 4-20.5, n {g['n_nose']} (>=25), IQR {g['iqr']:.3f} (<=0.15)")
    print(f"GATE G-KF blend {ST[0]:g}->{ST[1]:g}: {'PASS' if g['ok'] else 'FAIL'} {fmt(g)} "
          f"(<= {MED_MAX} / {MAX_MAX} / |{BIAS_MAX}|; n >= 60)")
    sens = {f"{dc:+.2f}": evaluate(keel, ac, dc=dc) for dc in (-0.08, 0.05)}
    for k, e in sens.items():
        print(f"INFO G-KF c{k}: {'PASS' if e['ok'] else 'FAIL'} {fmt(e)}")
    out = dict(gate=dict((k, v) for k, v in g.items()), stations=ST, sens={k: {kk: vv for kk, vv in e.items() if kk != "rows"}
                                                                           for k, e in sens.items()}, controls={})
    ctl_ok = True
    for nm, st in (("(a) ruled 49.5->87.0", (49.5, 87.0, 270.0, 307.5)), ("(b) no belly", None),
                   ("(c) early 70->115", (70.0, 115.0, 270.0, 307.5))):
        # keel lower by DELTA * w: controls move the built keel by -DELTA * (w_ctl - w_built)
        dk = (lambda st_: (lambda xu: -DELTA * (wfun(xu, st_) - wfun(xu, ST))))(st)
        es = [evaluate(keel, ac, dk, dc) for dc in (0.0, -0.08, 0.05)]
        failed = all(not e["ok"] for e in es)
        ctl_ok &= failed
        print(f"CONTROL G-KF {nm}: {'NEGATIVE CONTROL OK (gate FAILS)' if failed else 'CONTROL DID NOT FAIL'} "
              + " | ".join(f"c{dc:+.2f}: {e['med']:.3f}/{e['max']:.3f}/{e['bias']:+.3f}" for dc, e in zip((0.0, -0.08, 0.05), es)))
        out["controls"][nm] = [{kk: vv for kk, vv in e.items() if kk != "rows"} for e in es]
    print("G-KF table (x160, ACAP h m, keel u, r u, kept): " + " ".join(
        f"{row[2]:.1f}:{row[3]:.3f}/{row[4]:.3f}/{row[5]:+.3f}{'' if row[6] else '*'}" for row in g["rows"][::5]))
    OUTJ.write_text(json.dumps(out, indent=1))
    ok = g["ok"] and ctl_ok
    print(f"G-KF RESULT: {'PASS' if ok else 'FAIL'} (gate {'PASS' if g['ok'] else 'FAIL'}, controls "
          f"{'all fail' if ctl_ok else 'NOT all fail'}) -> {OUTJ}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
