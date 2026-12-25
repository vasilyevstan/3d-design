"""F8-LIFT P3 dispute evidence (D-C31-F8-1): attribute the P3B-CURL regression of the C31-mesh P3 slice.

usage: c31f8curl.py OUT TRIAL_DIR [ARCH_DIR]
  TRIAL_DIR: c31p3brim --meshes run (input_brim.3mf + p3brim.gcode.3mf); ARCH_DIR: the FINAL-I primary run on the surrogate
  meshes (default build/run55p3i).  Same code as P3B-CURL (c31p3brim.curl_measure / curl_verdict).
Zone = bed xy where the C31 wing CAD and the surrogate wing CAD differ (first-hit z from below differs by > 0.10, or one side
has no material), dilated 1.0 mm.  Prints every long / floating 0.68 / 0.92 run with its zone, the CURL verdict with the zone
runs removed (both slices), and the CAD first-hit depth of the zone (the C31 engine-key mortise roofs).
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely import geometry as sg
from shapely.ops import unary_union

sys.argv = [sys.argv[0], sys.argv[1]] + sys.argv[2:]
OUTD = Path(sys.argv[1])
TRIAL = Path(sys.argv[2])
ARCHD = Path(sys.argv[3]) if len(sys.argv) > 3 else CP.c31("build/run55p3i")
sys.argv = [sys.argv[0], str(OUTD / "_p3b"), "--stages=gate"]
import c31p3brim as B  # noqa: E402
import c31m3f as X  # noqa: E402
import c30paths as P  # noqa: E402


def wing_mesh(prj, nm):
    d = X.bed_parts(prj, 3)[nm]
    return trimesh.util.concatenate([trimesh.Trimesh(v, f) for v, f in d.values()])


def first_hit(m, xs, ys):
    o = np.c_[xs, ys, np.full(len(xs), -1.0)]
    d = np.tile([0, 0, 1.0], (len(xs), 1))
    loc, ir, _ = m.ray.intersects_location(o, d, multiple_hits=True)
    z = np.full(len(xs), np.nan)
    for p, i in zip(loc, ir):
        if np.isnan(z[i]) or p[2] < z[i]:
            z[i] = p[2]
    return z


def main():
    OUTD.mkdir(parents=True, exist_ok=True)
    zones, cad = {}, {}
    for w in B.WINGS:
        mt, ma = wing_mesh(TRIAL / "input_brim.3mf", w), wing_mesh(ARCHD / "input_brim.3mf", w)
        lo, hi = mt.bounds[0], mt.bounds[1]
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0], 0.25), np.arange(lo[1], hi[1], 0.25))
        xs, ys = gx.ravel(), gy.ravel()
        zt, za = first_hit(mt, xs, ys), first_hit(ma, xs, ys)
        diff = (np.isnan(zt) != np.isnan(za)) | (np.abs(np.nan_to_num(zt, nan=99) - np.nan_to_num(za, nan=99)) > 0.10)
        diff &= (np.nan_to_num(zt, nan=0) < 1.2) | (np.nan_to_num(za, nan=0) < 1.2)     # courses <= 0.92 only see z_under < 1.2
        pts = [sg.Point(x, y).buffer(0.125 * 1.42, 4) for x, y in zip(xs[diff], ys[diff])]
        zone = unary_union(pts).buffer(1.0) if pts else sg.Polygon()
        zones[w] = zone
        comps = list(zone.geoms) if hasattr(zone, "geoms") else [zone]
        cad[w] = []
        for c in comps:
            if c.is_empty:
                continue
            inside = np.array([c.contains(sg.Point(x, y)) for x, y in zip(xs[diff], ys[diff])])
            cad[w].append(dict(bounds=[round(v, 2) for v in c.bounds], area=round(c.area, 2),
                               c31_first_hit=[round(float(np.nanmin(zt[diff][inside])), 3) if np.any(~np.isnan(zt[diff][inside])) else None,
                                              round(float(np.nanmax(zt[diff][inside])), 3) if np.any(~np.isnan(zt[diff][inside])) else None],
                               surr_first_hit=[round(float(np.nanmin(za[diff][inside])), 3) if np.any(~np.isnan(za[diff][inside])) else None,
                                               round(float(np.nanmax(za[diff][inside])), 3) if np.any(~np.isnan(za[diff][inside])) else None]))
    rep = dict(trial=str(TRIAL), archive=str(ARCHD), zones=cad)
    for tag, gc in (("trial", TRIAL / "p3brim.gcode.3mf"), ("archive", ARCHD / "p3brim.gcode.3mf"),
                    ("surrogate_0171a29a", B.ARCH)):
        R = P.load(str(gc), 3)
        S = B.wing_set(R)
        m = B.curl_measure(S)
        inv = {o: w for w, o in S["_wid"].items()}
        rows, kept = [], {}
        for zc, mm in m.items():
            for r in mm["runs"]:
                p = np.array(r.get("pts") or [r["xy"]], float)
                inz = bool(any(zones[inv[r["obj"]]].contains(sg.Point(*q[:2])) for q in p[:: max(1, len(p) // 40)]))
                if r["run"] > 4.0 or not r["anchored_both"]:
                    rows.append(dict(course=zc, wing=inv[r["obj"]], feat=r.get("feat"), run=round(r["run"], 3),
                                     anchored_both=bool(r["anchored_both"]), end_tip=bool(r.get("end_tip")),
                                     xy=[round(float(v), 2) for v in r["xy"][:2]], in_zone=inz))
            # FINAL-K K-1/K-2: the whole-run drop (old l.82 'if not inz: keep.append(r)') is DELETED - it removed the 0.92 LE
            # outer wall from CURL.  Per-sample clipping (c31p3brim.clip_runs): out-of-zone length, samples and full-run anchoring.
            keep = B.clip_runs(mm["runs"], lambda r: zones[inv[r["obj"]]])
            v = P.run_verdict(keep)
            prev = mm["_prev"]
            hw = {w: round(B._hang(prev[w], [r for r in keep if r["obj"] == o]), 4) for w, o in S["_wid"].items()}
            m2 = dict(mm, n_long=v["n_long"], worst_run=v["worst_run"], n_floating=v["n_floating"], worst_floating=v["worst_floating"],
                      n_end_tip=v["n_end_tip"], hang=max(hw.values()), hang_by_wing=hw,
                      floating=[(r["feat"], r["run"], r["xy"]) for r in v["floating_examples"]])
            ok_all, txt_all = B.curl_verdict(mm, zc)
            ok_ex, txt_ex = B.curl_verdict(m2, zc)
            kept[f"{zc:.2f}"] = dict(all=dict(ok=ok_all, numbers=B.curl_tuple(mm), txt=txt_all),
                                     zone_excluded=dict(ok=ok_ex, numbers=B.curl_tuple(m2), txt=txt_ex))
        # pocket-roof comparison: every course z <= 2.2 (both the C31 roofs 0.2-1.3 and the surrogate roofs 1.1-1.96), roads whose
        # midpoint lies in the zone; unbacked_runs / run_verdict exactly as CURL
        import shapely as shp
        z = np.round(S["ztop"], 4)
        mx, my = (S["x0"] + S["x1"]) / 2, (S["y0"] + S["y1"]) / 2
        inz = np.zeros(len(z), bool)
        for w, o in S["_wid"].items():
            sel = S["obj"] == o
            inz[sel] = shp.contains_xy(zones[w], mx[sel], my[sel])
        tm = np.isin(S["obj"], list(S["_wid"].values())) & ~P.feat_mask(S, P.SKIP_TEST) & (z > 0) & (z <= 2.2) & inz
        zr = P.unbacked_runs(S, tm)
        zv = P.run_verdict(zr)
        per = {}
        for r in zr:
            k = f"{r['z']:.2f}"
            d = per.setdefault(k, dict(n_long=0, n_floating=0, worst=0.0, worst_floating=0.0))
            d["n_long"] += r["run"] > 4.0
            d["n_floating"] += not r["anchored_both"]
            d["worst"] = round(max(d["worst"], r["run"]), 3)
            if not r["anchored_both"]:
                d["worst_floating"] = round(max(d["worst_floating"], r["run"]), 3)
        zsum = dict(n_runs=zv["n_runs"], n_long=zv["n_long"], worst_run=round(zv["worst_run"], 3), n_floating=zv["n_floating"],
                    worst_floating=round(zv["worst_floating"], 3), n_end_tip=zv["n_end_tip"], per_course=per)
        print(f"  POCKET zone, all courses <= 2.2: n_long {zsum['n_long']} worst {zsum['worst_run']} n_floating {zsum['n_floating']} "
              f"worst floating {zsum['worst_floating']} tips {zsum['n_end_tip']}; per course {per}")
        rep[tag] = dict(gcode=str(gc), sha=B.sha(gc), curl=kept, long_or_floating_runs=rows, pocket_zone=zsum)
        print(f"== {tag} {B.sha(gc)[:12]}")
        for zc, d in kept.items():
            print(f"  course {zc}: all {d['all']['numbers']} {'PASS' if d['all']['ok'] else 'FAIL'};"
                  f" zone runs removed {d['zone_excluded']['numbers']} {'PASS' if d['zone_excluded']['ok'] else 'FAIL'}")
        for r in rows:
            if r["in_zone"]:
                print(f"    zone run {r}")
    for w, z in cad.items():
        print(f"ZONE {w}: {z}")
    (OUTD / "c31f8curl.json").write_text(json.dumps(rep, indent=1, default=float))


if __name__ == "__main__":
    main()
