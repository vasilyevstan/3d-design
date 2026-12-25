"""Dispute evidence (files/c31-dispute-kitkey.md): the G5 key unbacked run on the shipped kit P1 (Fuselage_Fore male key) and the
PJ-S31 fore stub.  Read-only on the bytes.  For every key-region run > 4.0 or floating: course (bed and aircraft z), feature, run,
anchoring, extent; the support under it (top course, air gap to the course bottom); the course area in the key window; and the
verdict with the support backing window SUP_BACK = 0.21 (C30, ruled) vs one C31 layer (0.25) as a measured option only.
usage: c31kitkey.py P1_3MF P7_3MF SLICE_JSON OUT_JSON
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

ARGS = sys.argv[1:5]
if __name__ == "__main__":
    sys.argv = [sys.argv[0], str(CP.c30("build/proof6"))]
sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402
import c30geo as G  # noqa: E402


class K:
    """same frame helpers as c31kitseam.py (copied: that module runs its jobs at import)."""
    @staticmethod
    def single_mask(R, obj_name):
        m = (~P.feat_mask(R, P.SKIP_TEST)) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
        o = [k for k, v in R["names"].items() if v == obj_name]
        return m & (R["obj"] == o[0]) if o else m

    @staticmethod
    def bed_z(R):
        m = (~P.feat_mask(R, P.SKIP_TEST)) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
        z = R["ztop"][m]
        return float(z.min() - np.median(R["h"][m][z == z.min()]))

    @staticmethod
    def to_aircraft(R, sel, name, lay):
        lo = lay[name]
        Rm, off = np.array(lo["rot"]), np.array(lo["offset"])
        Ri = Rm[:2, :2].T
        for a, b in (("x0", "y0"), ("x1", "y1")):
            xy = Ri @ np.vstack([R[a][sel] - off[0], R[b][sel] - off[1]])
            xy[1] -= G.KEY_Y                       # C31b: key frame (as c31kitseam.to_aircraft)
            R[a] = R[a].astype(float); R[b] = R[b].astype(float)
            R[a][sel], R[b][sel] = xy[0], xy[1]
        return [0.0, 0.0, float(off[2])]

rep = {}


def probe(tag, R, nm, plate, lay):
    ids = [k for k, v in R["names"].items() if v == nm]
    sel = (R["obj"] == ids[0]) if ids else np.ones(len(R["x0"]), bool)   # P1 is a single-object plate (names {0: None})
    d = K.to_aircraft(R, sel, nm, lay)
    zs = K.bed_z(R)
    cond = lambda ax, ay, az: (ax > G.X_CUT - 2.5) & (np.abs(ay) < 10.5) & (np.abs(az - G.KEY_Z) < G.KEY_H / 2 + 2.6)  # noqa: E731
    m = K.single_mask(R, nm)
    out = {}
    for back in (0.21, 0.25):
        P.SUP_BACK = back
        allr = P.unbacked_runs(R, m & ~P.feat_mask(R, ("Sparse infill",)))
        runs = [r for r in allr if P.run_in(r, cond, d, zs)]
        v = P.run_verdict(runs)
        bad = [r for r in runs if r["run"] > 4.0 or not r["anchored_both"]]
        out[f"SUP_BACK {back}"] = dict(ok=v["ok"], worst=round(v["worst_run"], 4), n_long=v["n_long"], n_floating=v["n_floating"])
        if back == 0.21:
            ex = []
            z = np.round(R["ztop"], 4)
            sup = P.feat_mask(R, P.SUPPORT_FEATS) & (R["E"] > 0)
            for r in sorted(bad, key=lambda q: -q["run"])[:4]:
                p = np.array(r["pts"], float)
                ax = p[:, 0] - d[0] - G.X_CUT
                ay = p[:, 1] - d[1]
                zc = r["z"]
                h = float(np.median(R["h"][(z == round(zc, 4)) & m]))
                # course roads of the key region at zc, and the support beneath (key xy window)
                xm, ym = (R["x0"] + R["x1"]) / 2 - d[0] - G.X_CUT, (R["y0"] + R["y1"]) / 2 - d[1]
                win = (xm > -2.5) & (xm < 20.0) & (np.abs(ym) < 10.5)
                cm = m & (z == round(zc, 4)) & win
                cu = P.capsule_union(R, cm)
                below = sup & win & (z < zc - 1e-4)
                st = float(z[below].max()) if below.any() else None
                supc = sup & win & (z == st) if st is not None else None
                su = P.capsule_union(R, supc) if supc is not None else None
                rl = sh.LineString(p) if len(p) > 1 else sh.Point(p[0])
                ex.append(dict(
                    feat=r["feat"], run=round(r["run"], 4), anchored_both=bool(r["anchored_both"]),
                    bed_ztop=round(zc, 4), aircraft_ztop=round(zc - zs - d[2], 4), layer_h=round(h, 4),
                    aircraft_bottom=round(zc - h - zs - d[2], 4),
                    key_bottom_flat=round(G.KEY_Z - G.KEY_H / 2, 4),
                    x_from_cut=[round(float(ax.min()), 3), round(float(ax.max()), 3)], y=[round(float(ay.min()), 3), round(float(ay.max()), 3)],
                    course_area_key_window=round(cu.area, 3) if not cu.is_empty else 0.0,
                    support_top_bed=st, air_gap=round(zc - h - st, 4) if st is not None else None,
                    window_needed=round(zc - h - st, 4) if st is not None else None,
                    support_top_area=round(su.area, 3) if su is not None and not su.is_empty else 0.0,
                    support_y_extent=[round(float(ym[supc].min()), 3), round(float(ym[supc].max()), 3)] if supc is not None and supc.any() else None,
                    loop_over_support_len=round(rl.intersection(su).length, 3) if su is not None and not su.is_empty and len(p) > 1 else None,
                    prev_course_backs_len=None))
            out["examples"] = ex
    P.SUP_BACK = 0.21
    rep[f"{tag} {nm}"] = out
    print(tag, nm, json.dumps(out, default=float), flush=True)


if __name__ == "__main__":
    P1, P7, SJ, OUTJ = map(Path, ARGS)
    lay = json.loads(SJ.read_text())["layout"]
    probe("KIT P1", P.load(P1, 1), "Fuselage_Fore", 1, lay)
    probe("PJS31 P7", P.load(P7, 7), "PJS_fore", 7, lay)
    OUTJ.write_text(json.dumps(rep, indent=1, default=float))
