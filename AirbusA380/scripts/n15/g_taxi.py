#!/usr/bin/env python3
"""N15 A5 taxi-light gate G-TAXI (F5 line 211 / A5 row / A9 R2 "the A5 taxi-light gate stays (>= 0.30 x 0.30 deposited on
the lens)"). Implemented late (after A9), disclosed in REPORT.md.

Reader (deposited, G1 white T0 roads of unit N, translated back to the upright_a380.py print frame u = body X - NX, v = Y):
- lens courses: every white course whose deposited band [ztop - h, ztop] has its mid-height inside the CAD lens face
  print z [zl + lt, zl + lz] + DROP (9.575-9.975 for the R2 housing);
- strut reference u_ref(v): the deposited strut front at the same v, median over the strut-only courses whose mid-height lies
  in [lens top + 0.10, lens top + 0.70] (the white strut above the housing, no door/brace there);
- depth(v) = u_ref(v) - u_front(v), u_front = the most forward (min u) deposit at v on the lens course;
- width = the longest contiguous v run (step 0.005) with depth >= 0.30, restricted to |v| where the strut reference exists.
GATE G-TAXI: every lens course has width >= 0.30 and the max depth over that run >= 0.30 (both thresholds 0.30, F5).
Controls (must FAIL): C-TAXI-D020 the lens courses cut back to depth 0.20 (u >= u_ref - 0.20 kept); C-TAXI-NONE the lamp
removed (lens courses clipped to the reference strut section). INFO: the same reader on the CAD white mesh sections.
usage: g_taxi.py LAYOUT_DIR RUN --log LOG"""
import sys, json, argparse
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString, box, Polygon
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/Boeing747/scripts")
import paths_gear as PG                 # noqa: E402
import gear_a2 as A2                    # noqa: E402
from common_a380 import *               # noqa: E402,F401
import common_a380 as C                 # noqa: E402

DMIN, WMIN, STEP = 0.30, 0.30, 0.005
DROP = 1.80


def front_u(poly, v, u0=-4.0, u1=0.5):
    g = poly.intersection(LineString([(u0, v), (u1, v)]))
    if g.is_empty: return None
    return float(g.bounds[0])


def profile(poly, ref, vs):
    """depth(v) = ref(v) - front(v) on the v samples where both exist"""
    d = np.full(len(vs), np.nan)
    for i, v in enumerate(vs):
        if np.isnan(ref[i]): continue
        f = front_u(poly, v)
        if f is not None: d[i] = ref[i] - f
    return d


def run_width(d, vs):
    ok = np.nan_to_num(d, nan=-9) >= DMIN - 1e-9
    best, cur, i0, bi = 0, 0, 0, (0, -1)
    for i, o in enumerate(ok):
        if o:
            if cur == 0: i0 = i
            cur += 1
            if cur > best: best, bi = cur, (i0, i)
        else: cur = 0
    if best == 0: return 0.0, 0.0, None
    w = (bi[1] - bi[0]) * STEP
    return w, float(np.nanmax(d[bi[0]:bi[1] + 1])), (float(vs[bi[0]]), float(vs[bi[1]]))


def read(courses_lens, ref, vs):
    out = []
    for zc, h, poly in courses_lens:
        d = profile(poly, ref, vs)
        w, dm, span = run_width(d, vs)
        c = len(vs) // 2
        out.append(dict(z=zc, h=h, width=w, dmax_run=dm, span=span, d0=float(d[c]) if not np.isnan(d[c]) else None,
                        dmax=float(np.nanmax(d)) if np.any(~np.isnan(d)) else None, ok=w >= WMIN - 1e-9 and dm >= DMIN - 1e-9))
    return out


def fmt(rows):
    return "; ".join("z %.3f: width %.3f (v %s) depth max %.3f, d(v0) %s" % (
        r["z"], r["width"], "-" if r["span"] is None else "%.3f..%.3f" % r["span"], r["dmax_run"],
        "-" if r["d0"] is None else "%.3f" % r["d0"]) for r in rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("layout"); ap.add_argument("run"); ap.add_argument("--log", required=True)
    a = ap.parse_args()
    lay, run = Path(a.layout).resolve(), Path(a.run).resolve()
    C.LOGF[0] = a.log; open(a.log, "w").close()
    build = json.loads((run / "build.json").read_text())
    L = build["units"]["N"]["lamp"]
    z_lo, z_hi = L["z"] + L["lt"] + DROP, L["z"] + L["lz"] + DROP
    info("G-TAXI CAD lens: mode %s, lx %.2f, lz %.2f, lt %.2f, xf body %.3f (u %.3f), lens face print z %.3f..%.3f, lens u %.3f"
         % (L["mode"], L["lx"], L["lz"], L["lt"], L["xf"], L["xf"] - 24.85, z_lo, z_hi, L["xf"] - L["lt"] - 24.85))
    g1 = lay / "G1/G1.gcode.3mf"
    R = PG.load_stream(g1)
    lj = json.loads((lay / "layout.json").read_text()); U = {u["unit"]: u for u in lj["units"]}
    k = U["N"]["index"]; T = np.asarray(U["N"]["vols"][0]["translate"])
    info("G1 stream %s sha %s; unit N object %d, translate %s" % (g1, R["sha"][:16], k, T.tolist()))
    mu = R["model"] & (R["obj"] == PG.obj_of(R, k)) & (R["tool"] == 0)
    z, zs = A2.courses(R, mu)
    band = []
    for zc in zs:
        h = A2.course_h(R, mu, z, zc); band.append((float(zc), h, float(zc) - h / 2))
    lens = [(zc, h) for zc, h, m in band if z_lo <= m <= z_hi]
    refc = [(zc, h) for zc, h, m in band if z_hi + 0.10 <= m <= z_hi + 0.70]
    info("G-TAXI lens courses (mid in %.3f..%.3f): %s; strut-reference courses: %s" % (
        z_lo, z_hi, ", ".join("%.3f(h %.2f)" % c for c in lens), ", ".join("%.3f" % c[0] for c in refc)))
    vs = np.round(np.arange(-1.20, 1.20 + STEP / 2, STEP), 4)
    refs = []
    for zc, h in refc:
        p = A2.merged_course(R, mu, z, zc, T)
        refs.append([np.nan if (f := front_u(p, v)) is None else f for v in vs])
    refs = np.asarray(refs, float)
    ref = np.nanmedian(refs, axis=0) if len(refs) else np.full(len(vs), np.nan)
    ref[np.sum(~np.isnan(refs), axis=0) < max(1, len(refs) // 2 + 1)] = np.nan
    vr = vs[~np.isnan(ref)]
    info("G-TAXI deposited strut reference: front u(v0) %.4f (CAD %.4f), defined on v %.3f..%.3f" % (
        ref[len(vs) // 2], L["xf"] - 24.85, vr.min(), vr.max()))
    LC = [(zc, h, A2.merged_course(R, mu, z, zc, T)) for zc, h in lens]
    rows = read(LC, ref, vs)
    ok = len(rows) > 0 and all(r["ok"] for r in rows)
    gate("G-TAXI", ok, "G1 N white deposit, %d lens courses: %s (need width >= %.2f with depth >= %.2f on every lens course)"
         % (len(rows), fmt(rows), WMIN, DMIN))
    # controls on the deposit
    cut = []
    for zc, h, p in LC:
        keep = [box(-4, v - STEP / 2, ref[i] - 0.20, v + STEP / 2) for i, v in enumerate(vs) if not np.isnan(ref[i])]
        cut.append((zc, h, p.difference(unary_union(keep))))
    rc = read(cut, ref, vs)
    ctl("C-TAXI-D020", len(rc) > 0 and all(r["ok"] for r in rc), "lens courses cut back to depth 0.20 from the deposited strut "
        "reference: " + fmt(rc))
    strut = A2.merged_course(R, mu, z, refc[len(refc) // 2][0], T) if refc else Polygon()
    rn = read([(zc, h, p.intersection(strut)) for zc, h, p in LC], ref, vs)
    ctl("C-TAXI-NONE", len(rn) > 0 and all(r["ok"] for r in rn), "lamp removed (lens courses clipped to the deposited strut "
        "section at z %.3f): " % (refc[len(refc) // 2][0] if refc else -1) + fmt(rn))
    # INFO: same reader on the CAD mesh sections at the course mid-heights
    import trimesh
    mesh = trimesh.load(run / "stl/print/N__white.stl", force="mesh")

    def sect(zm):
        s = mesh.section(plane_origin=(0, 0, zm), plane_normal=(0, 0, 1))
        if s is None: return Polygon()
        p2, _ = s.to_planar(to_2D=np.eye(4), normal=(0, 0, 1), check=False)
        return unary_union([Polygon(pg.exterior, pg.interiors).buffer(0) for pg in p2.polygons_full])
    cref = np.asarray([[np.nan if (f := front_u(sect(zc - h / 2), v)) is None else f for v in vs] for zc, h in refc], float)
    cr = np.nanmedian(cref, axis=0); cr[np.sum(~np.isnan(cref), axis=0) < max(1, len(cref) // 2 + 1)] = np.nan
    rcad = read([(zc, h, sect(zc - h / 2)) for zc, h in lens], cr, vs)
    info("G-TAXI CAD (same reader on the run print-frame N__white.stl sections at the lens course mid-heights): " + fmt(rcad))
    Path(a.log).with_suffix(".json").write_text(json.dumps(dict(gate=ok, rows=rows, d020=rc, none=rn, cad=rcad,
                                                                stream=R["sha"]), indent=1, default=str))
    print("EXIT-OK")


if __name__ == "__main__":
    main()
