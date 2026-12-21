"""C29 STL shape gates on the exported parts (aircraft frame: x aft from the nose, y span, z up).

usage: gstl_c29.py OUT [--control C28_OUT]
  G-STAB     (B5) tip TE in [197.25, 198.70]; LE sweep [40.0, 42.5] deg; quarter-chord sweep [34.5, 37.5] deg;
             root TE at |y| 9.50 in [191.8, 193.2]; upper dihedral at f 0.27 in [6.5, 7.5] deg (lower angle reported);
             span 62.75 +- 0.10; tip th >= 0.95; fin TE the aftmost point.
  G-WING-TC  (B7) t/c in [8.0, 10.5] % for |y| 42-84 on both wings; bed land >= 800 mm2 per wing.
  G-ENG      (B6) nacelle-only length (below the axis, pylon excluded) 18.8 +- 0.4; diameter in [7.10, 7.60].
The C28 build (control) must fail G-STAB (TE 199.996, 4.3 deg), G-WING-TC (13 % at y 60.286) and G-ENG (21.0).
Not measured here (reported as deviations): fan/primary steps, rib count, key/mortise fit, pylon crown, lower-contour 0.02 check.
"""
import json, math, sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union


def load(out, group):
    g = json.loads((out / "geometry.json").read_text())
    names = [group] if group in g["parts"] else [k for k in g["parts"] if k.startswith(group + "_")]
    return trimesh.util.concatenate([trimesh.load(out / "stl" / p["stl"]) for k in names for p in g["parts"][k]]), g


def section(m, y, zmin=-1e9, zmax=1e9, xmin=-1e9):
    """Union of the y = const section polygons, in (x, z)."""
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return None
    polys = []
    for e in s.discrete:
        p = e[:, [0, 2]]
        if len(p) >= 4 and p[:, 1].min() >= zmin and p[:, 1].max() <= zmax and p[:, 0].min() >= xmin:
            q = Polygon(p).buffer(0)
            if q.area > 1e-4:
                polys.append(q)
    return unary_union(polys) if polys else None


def vspan(poly, x):
    c = poly.intersection(LineString([(x, -1e3), (x, 1e3)]))
    if c.is_empty:
        return None
    zs = [z for g in getattr(c, "geoms", [c]) for _, z in g.coords]
    return min(zs), max(zs)


def gstab(out):
    m, _ = load(out, "Fuselage")
    res = {}
    sec = {}
    for side in (1, -1):
        for y in (9.50, 12.0, 30.0, 31.0):
            p = section(m, side * y, zmin=15, zmax=32, xmin=160)
            sec[side, y] = p
    for side in (1, -1):
        r, t, tip, root = sec[side, 12.0], sec[side, 30.0], sec[side, 31.0], sec[side, 9.50]
        le_r, te_r = r.bounds[0], r.bounds[2]
        le_t, te_t = t.bounds[0], t.bounds[2]
        dy = 18.0
        le_sw = math.degrees(math.atan2(le_t - le_r, dy))
        qc = lambda le, te: le + .25 * (te - le)
        qc_sw = math.degrees(math.atan2(qc(le_t, te_t) - qc(le_r, te_r), dy))
        up = lambda p, le, te: vspan(p, le + .27 * (te - le))
        ur, ut = up(r, le_r, te_r), up(t, le_t, te_t)
        dih_u = math.degrees(math.atan2(ut[1] - ur[1], dy))
        dih_l = math.degrees(math.atan2(ut[0] - ur[0], dy))
        th = max((vspan(tip, x)[1] - vspan(tip, x)[0]) for x in np.linspace(tip.bounds[0] + .05, tip.bounds[2] - .05, 60)
                 if vspan(tip, x))
        pts = m.vertices[(np.abs(m.vertices[:, 1]) > 20) & (np.sign(m.vertices[:, 1]) == side) & (m.vertices[:, 0] > 160)]
        tip_te = pts[:, 0].max()
        res[side] = dict(tip_te=tip_te, le_sweep=le_sw, qc_sweep=qc_sw, root_te=root.bounds[2], dih_upper=dih_u,
                         dih_lower=dih_l, tip_th=th)
    v = m.vertices
    span = np.abs(v[v[:, 0] > 160][:, 1]).max() * 2
    fin_te = v[np.abs(v[:, 1]) < 3][:, 0].max()
    stab_te = v[np.abs(v[:, 1]) > 5][:, 0].max()
    ok = all(197.25 <= r["tip_te"] <= 198.70 and 40.0 <= r["le_sweep"] <= 42.5 and 34.5 <= r["qc_sweep"] <= 37.5
             and 191.8 <= r["root_te"] <= 193.2 and 6.5 <= r["dih_upper"] <= 7.5 and r["tip_th"] >= .95 for r in res.values())
    ok = ok and abs(span - 62.75) <= .10 and fin_te >= stab_te
    txt = "; ".join(f"{'L' if s < 0 else 'R'}: tip TE {r['tip_te']:.3f}, LE sweep {r['le_sweep']:.2f}, c/4 sweep "
                    f"{r['qc_sweep']:.2f}, root TE {r['root_te']:.3f}, dihedral upper {r['dih_upper']:.2f} (lower "
                    f"{r['dih_lower']:.2f}), tip th {r['tip_th']:.3f}" for s, r in res.items())
    return ok, f"{txt}; span {span:.3f}; fin TE {fin_te:.3f} vs stab {stab_te:.3f}"


def gwing(out):
    oks, txt = [], []
    for w in ("Wing_L", "Wing_R"):
        m, _ = load(out, w)
        s = 1 if m.vertices[:, 1].mean() > 0 else -1
        tcs = []
        for y in np.arange(42.0, 84.01, 2.0):
            p = section(m, s * y)
            if p is None:
                continue
            c = p.bounds[2] - p.bounds[0]
            th = max((lambda v: v[1] - v[0])(vspan(p, x)) for x in np.linspace(p.bounds[0] + .05, p.bounds[2] - .05, 120)
                     if vspan(p, x))
            tcs.append((y, 100 * th / c))
        pm = m.copy()
        R = np.eye(4); R[:3, :3] = np.array(json.loads((out / "geometry.json").read_text())["rotations"][w])[:3, :3]
        pm.apply_transform(R)                          # print orientation
        lo = pm.vertices[:, 2].min()
        f = pm.triangles_center[:, 2] < lo + 1e-3
        land = pm.area_faces[f & (pm.face_normals[:, 2] < -.99)].sum()
        bad = [(float(round(y, 1)), float(round(t, 2))) for y, t in tcs if not 8.0 <= t <= 10.5]
        oks.append(not bad and land >= 800)
        t60 = min(tcs, key=lambda a: abs(a[0] - 60.286))
        txt.append(f"{w}: t/c {min(t for _, t in tcs):.2f}-{max(t for _, t in tcs):.2f} % over y 42-84 (y {t60[0]:.0f}: "
                   f"{t60[1]:.2f}), out of window {bad[:4]}, bed land {land:.0f} mm2")
    return all(oks), "; ".join(txt)


def geng(out):
    oks, txt = [], []
    g = json.loads((out / "geometry.json").read_text())
    for e, (lip, ya, za) in g["engines"].items():
        m, _ = load(out, e)
        v = m.vertices
        rr = np.hypot(v[:, 1] - ya, v[:, 2] - za)
        below = v[(v[:, 2] < za + .3) & (rr < 4.5)]
        length = below[:, 0].max() - below[:, 0].min()
        dia = 2 * rr[(v[:, 2] < za + .3)].max()
        ok = abs(length - 18.8) <= .4 and 7.10 <= dia <= 7.60
        oks.append(ok)
        txt.append(f"{e} nacelle {length:.2f} dia {dia:.2f}")
    return all(oks), "; ".join(txt)


def run(out):
    return {"G-STAB": gstab(out), "G-WING-TC": gwing(out), "G-ENG": geng(out)}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    ctl = Path(sys.argv[sys.argv.index("--control") + 1]) if "--control" in sys.argv else None
    r = run(out)
    for k, (ok, t) in r.items():
        print(f"{k} {'PASS' if ok else 'FAIL'}: {t}")
    fail = [k for k, (ok, _) in r.items() if not ok]
    if ctl:
        c = run(ctl)
        for k, (ok, t) in c.items():
            print(f"  control C28 {k}: {'passes (BAD)' if ok else 'fails'}: {t}")
        if any(ok for ok, _ in c.values()):
            fail.append("control")
        else:
            print("NEGATIVE CONTROL OK: the C28 build fails G-STAB, G-WING-TC and G-ENG")
    sys.exit(1 if fail else 0)
