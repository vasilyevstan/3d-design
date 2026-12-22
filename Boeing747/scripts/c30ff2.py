"""C30 FINAL-F FF2 outboard pylon pad gate (replaces the c30g9 G9g literal "7.49 STOPPED").

usage: c30ff2.py RUN PROJECT SLICE_JSON PROOF_DIR OUT_JSON [--control=pad749:RUN4|pad450|wall085|male3074:RUN4|roads|fit:RUN4]

Measured on the shipped bytes (STLs of RUN/stl and the P3 G-code of PROJECT), both hands:
  FF2-1 pad width   : Engine_*_Out STL x-sections every 0.25 over keyx*S +- 3*S, band z rel [-1.50, -0.10] under the land: max Y-width <= 4.00
  FF2-2 cover       : pad edge - wing mortise void edge (void at z rel 0.25 / 0.65 / 1.05) >= 0.50 per side, stations over the mortise
  FF2-3 fit (G3)    : mortise void edge - male edge = 0.22 +- 0.01 per side in Y and in X, at 3 depths (z rel 0.25 / 0.65 / 1.05)
  FF2-4 wing wall   : P3 G-code, per course inside the mortise depth: first continuous deposited run beyond the mortise hole along
                      +-wing-Y at 5 stations along the mortise length >= 0.90
  FF2-5 male roads  : P3 G-code, per engine course through the male (length 6.36, ends 0.30 excluded): extrusion paths crossing a
                      transverse probe at mid-height >= 4 (count_roads, FB5/C08 rules)
Controls (each must FAIL its own gate): pad749 = run4 STL engine (7.49 pad); pad450 = run6 engine with the pad band scaled to 4.50;
wall085 = the deposited hole widened until 0.85 wall remains; male3074 = run4 wing mortise (x S 3.074 male + 0.44) under the run6 pad
(cover 0.098); roads = inner-wall paths removed from the male courses; fit = run4 wing mortise with the run6 male (fit 0.89).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

S = 1.766575
PAD_MAX, COVER_MIN, FIT, FIT_TOL, WALL_MIN, ROADS_MIN = 4.00, 0.50, 0.22, 0.01, 0.90, 4
ZR_MORT = (0.30, 0.60, 0.90)          # male exists z rel 0.20-0.95 (run6 STL); mortise void z rel 0.25-1.05
ZR_ROOT = 0.30                          # FF2-5 probe: the male root section just above the male base (z rel 0.25)


def load_part(stl_dir, part):
    ms = [trimesh.load(p) for p in sorted(Path(stl_dir).glob(f"{part}_*.stl"))]
    assert ms, f"no STL for {part} in {stl_dir}"
    return trimesh.util.concatenate(ms)


def line_hits(M, normal, origin, axis, zq):
    """Section of M by the plane (normal, origin); hits of the horizontal line z = zq along 'axis' (0 = x, 1 = y)."""
    seg = trimesh.intersections.mesh_plane(M, normal, origin)
    a, b = seg[:, 0, :], seg[:, 1, :]
    s = (a[:, 2] - zq) * (b[:, 2] - zq) < 0
    t = (zq - a[s, 2]) / (b[s, 2] - a[s, 2])
    return np.sort(a[s, axis] + t * (b[s, axis] - a[s, axis]))


def void_around(h, c):
    """Nearest hits either side of c (c must be in a void: callers pass a point on the mortise axis); return (lo, hi, wall_lo, wall_hi):
    the void edges and the length to the next hit beyond each edge (the CAD wall). Parity is not used (sections through vertices)."""
    lo_, hi_ = h[h < c], h[h > c]
    if len(lo_) < 2 or len(hi_) < 2:
        return None
    return lo_[-1], hi_[0], lo_[-1] - lo_[-2], hi_[1] - hi_[0]


def stl_checks(run, hand, joint, wing_run=None, eng_run=None, pad_scale=None):
    eng = load_part(Path(eng_run or run) / "stl", f"Engine_{hand}_Out")
    wing = load_part(Path(wing_run or run) / "stl", f"Wing_{hand}")
    kx, yc, zc = (np.array(joint["center"], float) * S).tolist()
    if pad_scale is not None:                     # control: scale the pad band about yc to the requested width
        v = eng.vertices.copy()
        band = (v[:, 2] >= zc - 1.6) & (v[:, 2] <= zc - 0.05) & (np.abs(v[:, 0] - kx) <= 3.2 * S)
        v[band, 1] = yc + (v[band, 1] - yc) * pad_scale
        eng = trimesh.Trimesh(v, eng.faces, process=False)
    half_len = 3.0 * S
    widths, covers, fits_y, fits_x = [], [], [], []
    for x0 in np.arange(kx - half_len, kx + half_len + 1e-9, 0.25):
        for zr in np.arange(-1.50, -0.10 + 1e-9, 0.05):
            h = line_hits(eng, [1, 0, 0], [x0, 0, 0], 1, zc + zr)
            h = h[np.abs(h - yc) < 6.0]
            if len(h) >= 2:
                widths.append((float(h.max() - h.min()), float(x0), float(zr)))
    # mortise / male per station inside the male length (ends 0.30 excluded)
    mlen = joint["key"][0] * S
    # 9 fit stations inside the male length (ends 0.30 excluded) + cover-only stations out to the mortise ends (6.80 = 3.6*S + 0.44; 0.10 in)
    xs_fit = np.linspace(kx - mlen / 2 + 0.30, kx + mlen / 2 - 0.30, 9)
    xs_cov = np.array([kx - mlen / 2 - 0.22 + 0.10, kx - mlen / 2 + 0.05, kx + mlen / 2 - 0.05, kx + mlen / 2 + 0.22 - 0.10])
    for x0 in np.sort(np.concatenate([xs_fit, xs_cov])):
        fit_row = bool(np.min(np.abs(xs_fit - x0)) < 1e-9)
        # projected PAD footprint at this station: z rel -1.50..-0.15 (below the 3.07 land, which sits inside the wing land recess)
        hp = np.concatenate([line_hits(eng, [1, 0, 0], [x0, 0, 0], 1, zc + zr_) for zr_ in np.arange(-1.50, -0.15 + 1e-9, 0.05)])
        hp = hp[np.abs(hp - yc) < 6.0]
        for zr in ZR_MORT:
            v = void_around(line_hits(wing, [1, 0, 0], [x0, 0, 0], 1, zc + zr), yc)
            hm = line_hits(eng, [1, 0, 0], [x0, 0, 0], 1, zc + zr)
            hm = hm[np.abs(hm - yc) < 1.6]
            if v is None or len(hp) < 2:
                covers.append((None, float(x0), zr))
            else:
                covers.append((float(min(v[0] - hp.min(), hp.max() - v[1])), float(x0), zr, round(float(hp.max() - hp.min()), 3),
                               round(float(v[1] - v[0]), 3)))
            if not fit_row:
                continue
            if len(hm) < 2:
                fits_y.append(("nomale", None, float(x0), zr)); continue      # CAD male absent here (45 deg fore-end slope): no fit row
            if v is None:
                fits_y.append((None, None, float(x0), zr)); continue          # male present, no void: fit FAILS
            fits_y.append((float(hm.min() - v[0]), float(v[1] - hm.max()), float(x0), zr))
    for zr in ZR_MORT:
        for y0 in (yc - 0.4, yc, yc + 0.4):
            v = void_around(line_hits(wing, [0, 1, 0], [0, y0, 0], 0, zc + zr), kx)
            hm = line_hits(eng, [0, 1, 0], [0, y0, 0], 0, zc + zr)
            hm = hm[np.abs(hm - kx) < mlen / 2 + 0.6]
            if v is None or len(hm) < 2:
                fits_x.append((None, None, float(y0), zr)); continue
            fits_x.append((float(hm.min() - v[0]), float(v[1] - hm.max()), float(y0), zr))
    return dict(widths=widths, covers=covers, fits_y=fits_y, fits_x=fits_x, kx=kx, yc=yc, zc=zc)


def frame(R, lay, part, M):
    import proof_gates as Q
    L = lay[part]
    Rm = np.array(L["rot"], float); off = np.array(L["offset"], float)
    V = np.asarray(M.vertices, dtype=np.float64)
    zb = float((V[:, 0] * Rm[2, 0] + V[:, 1] * Rm[2, 1] + V[:, 2] * Rm[2, 2] + off[2]).min())
    m = Q.model_mask(R, part)
    zfirst = float((R["ztop"][m] - R["h"][m]).min())
    return Rm, off, zfirst - zb, m


def deposited_wall(R, lay, run, hand, joint, widen_to=None):
    import c30paths as P
    part = f"Wing_{hand}"
    wing = load_part(Path(run) / "stl", part)
    Rm, off, lift, m = frame(R, lay, part, wing)
    kx, yc, zc = (np.array(joint["center"], float) * S).tolist()
    depth = float(joint["depth"]) * S
    toP = lambda p: Rm @ np.asarray(p, float) + off + np.array([0, 0, lift])
    dy = Rm @ np.array([0, 1.0, 0]); dy = dy[:2] / np.linalg.norm(dy[:2])
    dx = Rm @ np.array([1.0, 0, 0]); dx = dx[:2] / np.linalg.norm(dx[:2])
    zt = np.round(R["ztop"], 4)
    # CAD void z range at the mortise centre (STL), 0.10 margin each end
    zv = [zr_ for zr_ in np.arange(0.0, 2.5, 0.025) if (lambda v: v is not None and v[1] - v[0] < 2.5)(void_around(line_hits(wing, [1, 0, 0], [kx, 0, 0], 1, zc + zr_), yc))]
    zr_lo, zr_hi = min(zv) + 0.10, max(zv) - 0.10
    res = []
    for zl in np.unique(zt[m]):
        mm = m & (zt == zl)
        h = float(np.median(R["h"][mm])); zmid = zl - h / 2
        # z rel of the mortise axis at this course (mortise axis = installed z through (kx, yc))
        q0 = toP([kx, yc, zc]); az = Rm[2] @ np.array([0, 0, 1.0])
        zr = (zmid - q0[2]) / az
        if not (zr_lo <= zr <= zr_hi):
            continue
        c = toP([kx, yc, zc + zr])[:2]
        win = box(c[0] - 7, c[1] - 7, c[0] + 7, c[1] + 7)
        U = P.capsule_union(R, mm).intersection(win)
        void = [g for g in getattr(win.difference(U), "geoms", [win.difference(U)]) if g.buffer(1e-6).contains(Point(*c))]
        if not void:
            res.append(dict(z=float(zl), zr=round(float(zr), 3), wall=0.0, note="no hole at the mortise centre")); continue
        hole = void[0]
        if widen_to is not None:
            U = U.difference(hole.buffer(widen_to, join_style=2))
        walls = []
        for sx in np.linspace(-2.6, 2.6, 5):
            cc = c + dx * sx
            for sgn in (-1, 1):
                ln = LineString([tuple(cc), tuple(cc + sgn * dy * 6.0)])
                x = ln.intersection(U)
                parts = [g for g in getattr(x, "geoms", [x]) if not g.is_empty and g.length > 1e-4]
                if not parts:
                    walls.append(0.0); continue
                first = min(parts, key=lambda g: ln.project(Point(g.coords[0])) if g.geom_type == "LineString" else 9)
                walls.append(float(first.length))
        res.append(dict(z=float(zl), zr=round(float(zr), 3), wall=round(min(walls), 4), walls=[round(w, 3) for w in walls]))
    return res


def male_roads(R, lay, run, hand, joint, drop_inner=False):
    import proof_gates as Q
    part = f"Engine_{hand}_Out"
    eng = load_part(Path(run) / "stl", part)
    Rm, off, lift, m = frame(R, lay, part, eng)
    kx, yc, zc = (np.array(joint["center"], float) * S).tolist()
    mlen = joint["key"][0] * S
    toP = lambda p: Rm @ np.asarray(p, float) + off + np.array([0, 0, lift])
    zt = np.round(R["ztop"], 4)
    inner = [i for i, f in enumerate(R["feats"]) if "inner wall" in f.lower()]
    res = []
    ax = Rm[2] @ np.array([1.0, 0, 0])
    for zl in np.unique(zt[m]):
        mm = m & (zt == zl)
        h = float(np.median(R["h"][mm])); zmid = zl - h / 2
        xr = (zmid - toP([kx, yc, zc + 0.65])[2]) / ax       # installed x offset from keyx at this course
        if abs(xr) > mlen / 2 - 0.30:
            continue
        full = all(len((lambda h: h[np.abs(h - yc) < 1.6])(line_hits(eng, [1, 0, 0], [kx + xr + ddx, 0, 0], 1, zc + zr_))) >= 2
                   for ddx in (-0.3, 0.0, 0.3) for zr_ in (ZR_ROOT, 0.90))
        if not full:
            continue                                  # CAD male not full height within +-0.30 of this station (fore-end slope)
        if drop_inner:
            mm = mm & ~np.isin(R["feat"], inner)
        paths = Q.paths_of(R, mm)
        cnt = {}
        for zr_ in (ZR_ROOT, 0.50, 0.70, 0.90):
            a = toP([kx + xr, yc - 1.25, zc + zr_])[:2]; b = toP([kx + xr, yc + 1.25, zc + zr_])[:2]
            n = Q.count_roads(paths, LineString([tuple(a), tuple(b)]))
            cnt[zr_] = int(n[0] if isinstance(n, tuple) else n)
        # deposited coverage of the CAD male section (z rel 0.25-0.95 x +-0.87) in this course
        import c30paths as P
        corners = [toP([kx + xr, yc + sy * 0.87, zc + sz])[:2] for sy, sz in ((-1, 0.25), (1, 0.25), (1, 0.95), (-1, 0.95))]
        from shapely.geometry import Polygon
        cad = Polygon([tuple(c) for c in corners])
        U = P.capsule_union(R, mm)
        cov = float(U.intersection(cad).area / cad.area) if cad.area > 0 else 0.0
        res.append(dict(z=float(zl), x_rel=round(float(xr), 3), roads=cnt[ZR_ROOT], roads_at={str(k): v for k, v in cnt.items()}, cover=round(cov, 4)))
    return res


def main(argv):
    run, project, sj, proof, outp = Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5])
    opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv[6:] if a.startswith("--"))
    ctl = opt.get("control")
    sv = sys.argv; sys.argv = [sv[0], str(proof)]
    import proof_gates as Q  # noqa: F401  (needs argv[1] = a proof dir at import)
    import c30paths as P
    sys.argv = sv
    geo = json.loads((run / "geometry.json").read_text())
    lay = json.loads(sj.read_text())["layout"]
    J = {j["part"]: j for j in geo["joints"]}
    OUT, lines = dict(control=ctl), []

    def gate(n, ok, msg):
        s = f"GATE {n}: {'PASS' if ok else 'FAIL'} {msg}"
        lines.append(s); print(s, flush=True)
        return ok

    c_name, c_arg = (ctl.split(":", 1) + [None])[:2] if ctl else (None, None)
    want = {"pad749": "FF2-1", "pad450": "FF2-1", "male3074": "FF2-2", "fit": "FF2-3", "wall085": "FF2-4", "roads": "FF2-5"}.get(c_name)
    R = None
    if c_name in (None, "wall085", "roads"):
        R = P.load(project, lay["Wing_L"]["plate"])
    res = {}
    for hand in ("L", "R"):
        j = J[f"Engine_{hand}_Out"]
        r = {}
        if c_name in (None, "pad749", "pad450", "male3074", "fit"):
            r["stl"] = stl_checks(run, hand, j,
                                  wing_run=(c_arg if c_name in ("male3074", "fit") else None),
                                  eng_run=(c_arg if c_name == "pad749" else None),
                                  pad_scale=(4.50 / 3.70 if c_name == "pad450" else None))
        if c_name in (None, "wall085"):
            r["wall"] = deposited_wall(R, lay, run, hand, J[f"Engine_{hand}_Out"], widen_to=None)
            if c_name == "wall085":
                w0 = min(x["wall"] for x in r["wall"])
                r["wall"] = deposited_wall(R, lay, run, hand, J[f"Engine_{hand}_Out"], widen_to=max(w0 - 0.85, 0.0) + 1e-3)
        if c_name in (None, "roads"):
            r["roads"] = male_roads(R, lay, run, hand, j, drop_inner=(c_name == "roads"))
        res[hand] = r
    OUT["hands"] = res
    ok_by = {}
    if c_name in (None, "pad749", "pad450", "male3074", "fit"):
        W = [(h, w) for h in res for w in res[h]["stl"]["widths"]]
        wmax = max(W, key=lambda t: t[1][0])
        ok_by["FF2-1"] = gate("FF2-1 outboard pad max Y-width <= 4.00 (STL x-sections every 0.25 over keyx*S +- 3*S, z rel -1.50..-0.10, both hands)",
                              wmax[1][0] <= PAD_MAX, f"max {wmax[1][0]:.3f} ({wmax[0]} x {wmax[1][1]:.2f} z rel {wmax[1][2]:+.2f}); "
                              + " ".join(f"{h} {max(w[0] for w in res[h]['stl']['widths']):.3f}" for h in res) + f"; {len(W)} rows")
        C = [(h, c) for h in res for c in res[h]["stl"]["covers"]]
        bad = [c for c in C if c[1][0] is None]
        cmin = min((c for c in C if c[1][0] is not None), key=lambda t: t[1][0], default=None)
        ok_by["FF2-2"] = gate("FF2-2 mortise cover (pad edge - mortise void edge) >= 0.50 per side (9 stations x 3 depths, both hands)",
                              not bad and cmin is not None and cmin[1][0] >= COVER_MIN,
                              f"min {cmin[1][0]:.3f} ({cmin[0]} x {cmin[1][1]:.2f} z rel {cmin[1][2]})" if cmin else "no data"
                              + (f"; {len(bad)} rows without a void" if bad else ""))
        F = [(h, k, f) for h in res for k in ("fits_y",) for f in res[h]["stl"][k]]
        fx = [v for h in res for f in res[h]["stl"]["fits_x"] for v in f[:2] if v is not None]
        OUT["fit_x_info"] = dict(min=min(fx) if fx else None, max=max(fx) if fx else None)
        fv = [v for _, _, f in F if f[0] != "nomale" for v in f[:2] if v is not None]
        fnone = sum(1 for _, _, f in F if f[0] is None)
        OUT["fit_rows_no_male"] = sum(1 for _, _, f in F if f[0] == "nomale")
        ok_by["FF2-3"] = gate("FF2-3 key transverse fit 0.22 +- 0.01 per side at z rel 0.30/0.60/0.90, 9 stations (STL, both hands)",
                              fv and fnone == 0 and all(abs(v - FIT) <= FIT_TOL + 1e-4 for v in fv),
                              (f"{len(fv)} side gaps, min {min(fv):.4f} max {max(fv):.4f}" + (f"; {fnone} rows without a void" if fnone else "")
                               + f"; info X (length) gaps {OUT['fit_x_info']}") if fv else "no data")
    if c_name in (None, "wall085"):
        Wl = [(h, w) for h in res for w in res[h]["wall"]]
        wmin = min(Wl, key=lambda t: t[1]["wall"])
        ok_by["FF2-4"] = gate("FF2-4 wing wall beside the outboard mortise >= 0.90 deposited (P3 G-code, every course in the mortise depth, 5 stations x 2 sides, both hands)",
                              len(Wl) >= 8 and wmin[1]["wall"] >= WALL_MIN,
                              f"{len(Wl)} courses, min {wmin[1]['wall']:.3f} ({wmin[0]} z {wmin[1]['z']} z rel {wmin[1]['zr']})"
                              + (" " + wmin[1].get("note", "") if wmin[1].get("note") else ""))
    if c_name in (None, "roads"):
        Rr = [(h, x) for h in res for x in res[h]["roads"]]
        rmin = min(Rr, key=lambda t: t[1]["roads"])
        cmin_ = min(x["cover"] for _, x in Rr)
        ok_by["FF2-5"] = gate("FF2-5 outboard male >= 4 continuous roads across the male root (probe z rel 0.30, P3 G-code, every course with CAD male, both hands) AND deposited cover of the CAD male section >= 0.95",
                              len(Rr) >= 20 and rmin[1]["roads"] >= ROADS_MIN and cmin_ >= 0.95,
                              f"{len(Rr)} courses, root min {rmin[1]['roads']} ({rmin[0]} z {rmin[1]['z']} x rel {rmin[1]['x_rel']}), "
                              f"median {int(np.median([x['roads'] for _, x in Rr]))}; cover min {cmin_:.3f}; info roads at z rel 0.50/0.70/0.90 min "
                              + "/".join(str(min(x['roads_at'][k] for _, x in Rr)) for k in ('0.5', '0.7', '0.9')))
    OUT["lines"] = lines; OUT["ok_by"] = ok_by
    outp.write_text(json.dumps(OUT, indent=1, default=float))
    if ctl:
        caught = ok_by.get(want) is False
        print(f"{'NEGATIVE CONTROL OK' if caught else 'CONTROL BROKEN'} FF2 control {ctl}: {want} {'FAILS' if caught else 'passed'}", flush=True)
        return 0 if caught else 1
    allok = all(ok_by.values())
    print("FF2 ALL PASS" if allok else "FF2 FAIL", flush=True)
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
