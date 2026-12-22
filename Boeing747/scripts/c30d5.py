"""C30 Z6/D5 evidence-gated shape measurements against ACAP p.28 at 1:200 (change only where |dev| > threshold; log either way).
 - tail cone C29-x 185-194.25 (side view): model keel - ACAP lowest stroke, minus the FD2 belly-depth keel trend (linear fit over the
   clean keel windows 13-22 / 45-56 m, as c30g2h); threshold 0.50 mm.  Also reported raw (table-registered).
 - belly fairing width C29-x 98 (front view, table-registered = G10 camera): model front-silhouette half-width (fuselage + fairing) minus
   the ACAP lower-body outline half-width at matched heights where the fairing is visible below the wing-root line; threshold 0.50 mm.
 - nacelle max OD (threshold 0.40 vs 13.46) and outboard pylon pad width (<= 4.00 with deposited wall >= 0.90 around the key).
usage: c30d5.py RUN OUT_JSON
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).parent))
import c30g2h as H  # noqa: E402

S = 1.766575
REF = H.REF


def front_drawing():
    a = np.array(Image.open(REF).convert("L")) < 128
    o = nd.binary_opening(a, structure=np.ones((5, 5)))
    sx = 1501 / 68.63; sy = sx * 33.8658 / 34.1823
    g, c = 2507.5, 1160.5           # front-view ground-line stroke centre (rows 2506-2509), centreline (cols 1159-1162)

    def outline(h):
        r = int(round(g - h * sy))
        row = o[r, int(c) - 150:int(c) + 151]
        ix = np.nonzero(row)[0]
        runs, s = [], [ix[0]]
        for i in ix[1:]:
            if i - s[-1] <= 1:
                s.append(i)
            else:
                runs.append((s[0], s[-1])); s = [i]
        runs.append((s[0], s[-1]))
        xs = [((a_ + b_) / 2 - 150) / sx for a_, b_ in runs]
        return xs
    return outline


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    R = {}
    g = json.loads((run / "g2h.json").read_text()) if (run / "g2h.json").exists() else None
    table = g["table"] if g else -1.9432
    m = H.fuselage(run)
    D = H.drawing()
    # keel trend (same windows/method as c30g2h)
    xs = np.arange(2.0, 69.0, 0.5)
    up, dn = H.silhouettes(m, xs / H.K)
    dn_m = (dn - table) * H.K
    d_low = np.array([min([h for h, w in D["at"](x)], default=np.nan) for x in xs])
    kd = dn_m - d_low
    kw = ((xs >= 13.0) & (xs <= 22.0)) | ((xs >= 45.0) & (xs <= 56.0))
    dk = kd[kw]; ok = np.isfinite(dk) & (np.abs(dk - np.nanmedian(dk)) < 0.5)
    ks, ki = np.linalg.lstsq(np.vstack([xs[kw][ok], np.ones(ok.sum())]).T, dk[ok], rcond=None)[0]
    cone = (xs >= 185 * S * H.K) & (xs <= 67.85)   # cone proper; x >= 67.9 m is the APU exhaust (Fuselage_Aft_4/5), ACAP strokes there are the exhaust lip / ambiguous -> reported separately
    raw = kd[cone] / H.K
    res = (kd[cone] - (ks * xs[cone] + ki)) / H.K
    apu = (xs >= 67.9) & (xs <= 68.25)
    R["apu_zone_note"] = dict(x_m=xs[apu].tolist(), residual_mm=np.round((kd[apu] - (ks * xs[apu] + ki)) / H.K, 3).tolist(),
                              note="model lowest point here is the APU exhaust nozzle (Aft_4/5); ACAP lowest stroke curves into the exhaust lip; stroke identity ambiguous, not a cone deviation; disclosed, no change")
    R["tail_cone"] = dict(x_m=xs[cone].tolist(), raw_mm=np.round(raw, 3).tolist(), residual_mm=np.round(res, 3).tolist(),
                          trend_mm_per_m=round(float(ks / H.K), 4), max_abs_residual=round(float(np.nanmax(np.abs(res))), 3),
                          change=bool(np.nanmax(np.abs(res)) > 0.50))
    print(f"D5 tail cone C29-x 185-194 ({xs[cone][0]:.1f}-{xs[cone][-1]:.1f} m): raw keel dev {np.nanmin(raw):+.2f}..{np.nanmax(raw):+.2f} mm "
          f"(table-registered, includes FD2 belly depth); residual after the belly-depth keel trend {np.nanmin(res):+.3f}..{np.nanmax(res):+.3f} mm "
          f"-> |dev| max {np.nanmax(np.abs(res)):.3f} {'> 0.50 CHANGE' if np.nanmax(np.abs(res)) > .5 else '<= 0.50 NO CHANGE'}")
    # belly fairing front view
    ol = front_drawing()
    tm = m
    rows = []
    for h in np.arange(2.4, 3.01, 0.2):
        z = table + h / H.K
        sec = tm.section([0, 0, 1], [0, 0, z])
        v = sec.vertices
        v = v[(v[:, 0] > 98 * S - 40) & (v[:, 0] < 98 * S + 40)]
        mw = float(np.abs(v[:, 1]).max()) * H.K if len(v) else 0.0
        # ACAP strokes at |y| 1.0-2.3 m are the body-gear legs, 5.4-5.5 the wing-gear tyres, >= 4.8 at h >= 3.2 the wing lower line:
        # the lower-body outline is the outermost stroke in |y| 2.5-4.6 on each side, averaged L/R
        L = [abs(x) for x in ol(h) if -4.6 <= x <= -2.5]; Rr = [x for x in ol(h) if 2.5 <= x <= 4.6]
        aw = (max(L) + max(Rr)) / 2 if L and Rr else np.nan
        rows.append(dict(h_m=round(h, 2), model_half_m=round(mw, 3), acap_half_m=round(float(aw), 3), dev_mm=round((mw - aw) / H.K, 3)))
    R["belly_fairing"] = dict(rows=rows, max_dev_mm=max(r["dev_mm"] for r in rows),
                              change=bool(max(r["dev_mm"] for r in rows) > 0.50), note="h 3.4-3.6 m (model max width) hidden behind the wing-root line in ACAP")
    print("D5 belly fairing (front view, table-registered): " + "; ".join(f"h {r['h_m']} model {r['model_half_m']} ACAP {r['acap_half_m']} dev {r['dev_mm']:+.2f} mm" for r in rows)
          + f" -> max {R['belly_fairing']['max_dev_mm']:+.2f} {'CHANGE' if R['belly_fairing']['change'] else 'NO CHANGE (inside ACAP)'}")
    # nacelle OD and pad
    od = {}
    for f in sorted({p.split("/")[-1].rsplit("_", 2)[0] for p in glob.glob(str(run / "stl" / "Engine_*_1_*.stl"))}):
        e = trimesh.util.concatenate([trimesh.load(p) for p in glob.glob(str(run / "stl" / f"{f}_*.stl"))])
        x0 = e.bounds[0][0]
        lx = []
        for x in np.arange(x0 + 0.05, e.bounds[1][0], 0.1):
            s_ = e.section([1, 0, 0], [x, 0, 0])
            if s_ is not None and np.ptp(s_.vertices[:, 1]) > 5.0:
                lx.append(x)
        R.setdefault("nacelle_len", {})[f] = round(max(lx) - min(lx) + 0.1, 2) if lx else None
        best = 0
        for x in np.arange(x0 + 1, x0 + 15, 0.25):
            s_ = e.section([1, 0, 0], [x, 0, 0])
            if s_ is None:
                continue
            v = s_.vertices
            best = max(best, float(np.ptp(v[:, 1])))
        od[f] = round(best, 3)
    R["nacelle_OD"] = od
    print(f"D5/X8e nacelle max OD (y extent of cowl sections, first 15 mm): {od} vs 13.46 +-0.40; length (sections wider than 5.0) {R['nacelle_len']} vs 33.21")
    json.dump(R, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
