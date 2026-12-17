"""§25.13b/c gates on the G-code of a two-object weld P4 slice (objects "<leg>~E" and "<leg>").

usage: c25_weldgate25.py P4DIR [--controls DIR ...]      (every control DIR must FAIL the weld gate)
Frames: roads are taken to the pivot frame by the layout offset (E and L share it); CAD E/L are re-split from the
slice's own STL + rotation with the layout's weld (Rc, ov, zt) by c25_weld25.split. Course z = G-code Z (course top);
CAD is sectioned at the course mid-plane.
(b) PLACEMENT: per object, least squares over Outer-wall samples of the shared courses:
      d_in(p) - w/2 = -n.t + s   (n outward normal at the nearest CAD boundary point, s = uniform contour offset),
    |t_E - t_L| <= .005 and both objects start on the first course. Control: E roads shifted .10 in x must FAIL.
(c) WELD, at every course where both objects have roads:
    1 overlap   (wE+wL)/2 - d = edge_E - edge_L in [.02, .10] at >= 95 % of the shared interface stations (.5 deg on
                r = Rc - ov/2 where the leg CAD has material; edge_E = max(r + w/2) of E roads, edge_L = min(r - w/2) of L);
    2 excess    no road sample of either object (supports included) inside the other's CAD section eroded .10, outside
                the weld ring Rc-ov-.10 <= r <= Rc+.10;
    3 connect   union of non-support roads = exactly one component per CAD island (area > .01);
    4 axial     first L course above zt backed >= 90 % (area) by E's top course inside R = Rc, E's top course is the
                course directly below it, and no course has E and L road area overlapping inside R.91 by > .005 mm2;
    5 exterior  where the leg exterior crosses Rc: |e_E - e_L| <= .03, e = median(w/2 - d_in) of Outer-wall samples
                within .20 of the crossing and >= w/2 from the cut circle.
"""
import collections, json, math, sys
from pathlib import Path
import numpy as np
import shapely as shp
from shapely.geometry import LineString, Point

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import c25_weld25 as W

SRC = HERE.with_name("paths.py").read_text().split("def to_bed")[0].replace("sweep)*r/.25", "sweep)*r/.005")
argv = sys.argv[1:]
MAIN = Path(argv[0]).resolve()
CTRLS = [Path(x).resolve() for x in argv[argv.index("--controls") + 1:]] if "--controls" in argv else []
dtype = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])


def load(D):
    ns = {}; sys.argv = [sys.argv[0], str(D)]; exec(SRC, ns)
    lay = json.loads((D / "slice/layout.json").read_text()); geo = json.loads((D / "geometry.json").read_text())
    legs = [k for k in lay if "~" not in k and "weld" in lay[k]]
    roads = collections.defaultdict(list)
    for k, f, t, z, w, x, y, X, Y, e in ns["paths"](D):
        if k is None: continue
        base = k.split("~")[0]
        if base not in legs: continue
        ox, oy, oz = lay[base]["offset"]
        roads[k].append((f, round(z, 4), w, x - ox, y - oy, X - ox, Y - oy))
    zall = sorted({r[1] for v in roads.values() for r in v})
    return lay, geo, legs, roads, zall


def cad(D, geo, lay, k):
    r = np.array(lay[k]["rot"]); p, = geo["parts"][k]
    with (D / "stl" / p["stl"]).open("rb") as f:
        f.seek(84); arr = np.fromfile(f, dtype)
    tri = np.einsum("...i,ji->...j", arr["v"].astype(float), r)
    wd = lay[k]["weld"]
    return W.split(tri, wd["Rc"], wd["ov"], wd["zt"])[:3], wd


def samples(rs, step=.05, feats=None, nosup=False):
    out = []
    for f, z, w, x, y, X, Y in rs:
        if feats and f not in feats: continue
        if nosup and f.startswith("Support"): continue
        L = math.hypot(X - x, Y - y); n = max(1, int(L / step))
        for i in range(n):
            u = (i + .5) / n; out.append((x + u * (X - x), y + u * (Y - y), w))
    return np.array(out).reshape(-1, 3)


def road_union(rs):
    g = [LineString([(x, y), (X, Y)]).buffer(w / 2, quad_segs=4) for f, z, w, x, y, X, Y in rs
         if not f.startswith("Support") and (x, y) != (X, Y)]
    return shp.unary_union(g) if g else shp.Polygon()


def signed_in(poly, pts):
    d = shp.distance(poly.boundary, shp.points(pts[:, :2]))
    ins = shp.contains_xy(poly, pts[:, 0], pts[:, 1])
    return np.where(ins, d, -d), ins


def fit_t(per):
    """per: list of (poly, samples) -> t (2,), s, n."""
    A, b = [], []
    for poly, s in per:
        if poly.is_empty or not len(s): continue
        P = shp.points(s[:, :2]); q = shp.shortest_line(P, poly.boundary)
        c = shp.get_coordinates(q).reshape(-1, 2, 2)
        v = c[:, 1] - c[:, 0]; ln = np.linalg.norm(v, axis=1); ok = ln > 1e-6
        din, ins = signed_in(poly, s)
        n = np.where(ins[:, None], v, -v) / np.maximum(ln, 1e-9)[:, None]   # outward normal
        A.append(np.c_[-n[ok], np.ones(ok.sum())]); b.append(din[ok] - s[ok, 2] / 2)
    A = np.vstack(A); b = np.concatenate(b)
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    return sol[:2], sol[2], len(b)


def gate(D, shiftE=0.0, label=None):
    lay, geo, legs, roads, zall = load(D)
    prev = {z: (zall[i - 1] if i else 0.0) for i, z in enumerate(zall)}
    res = {}; allok = True
    for k in legs:
        (leg, E, L), wd = cad(D, geo, lay, k)
        Rc, ov, zt = wd["Rc"], wd["ov"], wd["zt"]; oz = lay[k]["offset"][2]
        rE = [(f, z, w, x + shiftE, y, X + shiftE, Y) for f, z, w, x, y, X, Y in roads[k + "~E"]]; rL = roads[k]
        bz = lambda rs: {z: [r for r in rs if r[1] == z] for z in sorted({r[1] for r in rs})}
        cE, cL = bz(rE), bz(rL)
        shared = sorted(set(cE) & set(cL))
        mid = lambda z: z - (z - prev[z]) / 2 - oz
        # ---- (b) placement ----
        perE, perL = [], []
        for z in shared:
            perE.append((W.section(E, mid(z)), samples(cE[z], feats={"Outer wall"})))
            perL.append((W.section(L, mid(z)), samples(cL[z], feats={"Outer wall"})))
        tE, sE, nE = fit_t(perE); tL, sL, nL = fit_t(perL)
        dt = float(np.linalg.norm(tE - tL)); first = min(zall)
        place_ok = dt <= .005 and min(cE) == first and min(cL) == first
        # ---- (c) weld ----
        th = np.radians(np.arange(0, 360, .5)); rs_ = Rc - ov / 2
        st_tot = st_ok = 0; ov_vals = []; excess = []; conn_bad = []; dbl = []; ext = []
        for z in shared:
            m = mid(z); sLeg, sE_, sL_ = W.section(leg, m), W.section(E, m), W.section(L, m)
            # 1 overlap at interface stations
            stn = shp.contains_xy(sLeg, rs_ * np.cos(th), rs_ * np.sin(th))
            if stn.any():
                pe = samples([r for r in cE[z] if not r[0].startswith("Support")], .01)
                pl = samples([r for r in cL[z] if not r[0].startswith("Support")], .01)
                re_, ae = np.hypot(pe[:, 0], pe[:, 1]), np.arctan2(pe[:, 1], pe[:, 0])
                rl_, al = np.hypot(pl[:, 0], pl[:, 1]), np.arctan2(pl[:, 1], pl[:, 0])
                for t_ in th[stn]:
                    de = np.abs((ae - t_ + np.pi) % (2 * np.pi) - np.pi) * re_
                    dl = np.abs((al - t_ + np.pi) % (2 * np.pi) - np.pi) * rl_
                    me = (de <= .02) & (re_ >= Rc - .7) & (re_ <= Rc + .15)
                    ml = (dl <= .02) & (rl_ >= Rc - ov - .15) & (rl_ <= Rc + .7)
                    st_tot += 1
                    if not me.any() or not ml.any(): ov_vals.append(-9.0); continue
                    o = float((re_[me] + pe[me, 2] / 2).max() - (rl_[ml] - pl[ml, 2] / 2).min()); ov_vals.append(o)
                    st_ok += .02 <= o <= .10
            # 2 excess (supports included)
            for name, mine, other in (("E", cE[z], sL_), ("L", cL[z], sE_)):
                if other.is_empty: continue
                er = other.buffer(-.10)
                if er.is_empty: continue
                s = samples(mine, .02)
                r_ = np.hypot(s[:, 0], s[:, 1]); ring = (r_ >= Rc - ov - .10) & (r_ <= Rc + .10)
                inn = shp.contains_xy(er, s[:, 0], s[:, 1]) & ~ring
                if inn.any(): excess.append((z, name, int(inn.sum())))
            # 3 connectivity
            U = road_union(cE[z] + cL[z]); comps = [c for c in shp.get_parts(U) if c.area > 1e-4]
            isl = [c for c in shp.get_parts(sLeg) if c.area > .01]
            per_isl = [sum(c.intersects(i) for c in comps) for i in isl]
            per_cmp = [sum(c.intersects(i) for i in isl) for c in comps]
            if any(n != 1 for n in per_isl) or any(n != 1 for n in per_cmp): conn_bad.append((z, per_isl, per_cmp))
            # 4b double fill inside R.91
            a = road_union(cE[z]).intersection(road_union(cL[z])).intersection(Point(0, 0).buffer(.91, 256)).area
            if a > .005: dbl.append((z, round(a, 4)))
            # 5 exterior step
            ring_c = Point(0, 0).buffer(Rc, 512).exterior
            J = [p for p in shp.get_parts(sLeg.exterior.intersection(ring_c) if sLeg.geom_type == "Polygon" else
                                           shp.unary_union([g.exterior for g in shp.get_parts(sLeg)]).intersection(ring_c))]
            J = [j for j in J if not j.is_empty and j.geom_type == "Point"]
            for j in J:
                jx, jy = j.x, j.y; ee = []
                for rs__ in (cE[z], cL[z]):
                    s = samples(rs__, .01, feats={"Outer wall"})
                    if not len(s): ee.append(None); continue
                    near = np.hypot(s[:, 0] - jx, s[:, 1] - jy) <= .20
                    away = np.abs(np.hypot(s[:, 0], s[:, 1]) - Rc) >= s[:, 2] / 2
                    s = s[near & away]
                    if not len(s): ee.append(None); continue
                    din, _ = signed_in(sLeg, s); ee.append(float(np.median(s[:, 2] / 2 - din)))
                step = abs(ee[0] - ee[1]) if None not in ee else 9.0
                ext.append((z, round(jx, 3), round(jy, 3), None if ee[0] is None else round(ee[0], 4), None if ee[1] is None else round(ee[1], 4), round(step, 4)))
        # 4a axial backing
        ztb = zt + oz; Ltop = [z for z in sorted(cL) if z > ztb + 1e-6]; Eabove = [z for z in sorted(cE) if z <= ztb + 1e-6]
        zl = Ltop[0] if Ltop else None; ze = max(cE)
        ax_ok = False; back = 0.0
        if zl is not None:
            A_ = road_union(cL[zl]).intersection(Point(0, 0).buffer(Rc, 256)); B_ = road_union(cE[ze])
            back = A_.intersection(B_).area / A_.area if A_.area > 0 else 0.0
            ax_ok = back >= .90 and prev[zl] == ze and len(Eabove) == len(cE)
        frac = st_ok / st_tot if st_tot else 0.0
        ok1 = st_tot > 0 and frac >= .95; ok2 = not excess; ok3 = not conn_bad; ok4 = ax_ok and not dbl
        ok5 = bool(ext) and all(e[-1] <= .03 for e in ext)
        weld_ok = ok1 and ok2 and ok3 and ok4 and ok5
        ovv = np.array([v for v in ov_vals if v > -9]) if ov_vals else np.array([0.])
        r = dict(place=dict(ok=bool(place_ok), tE=tE.tolist(), tL=tL.tolist(), dt=dt, sE=sE, sL=sL, n=(nE, nL), first=(min(cE), min(cL), first)),
                 overlap=dict(ok=bool(ok1), frac=frac, stations=st_tot, q=np.quantile(ovv, [0, .05, .5, .95, 1]).round(4).tolist() if len(ovv) else None,
                              missing=sum(v == -9 for v in ov_vals)),
                 excess=dict(ok=ok2, hits=excess[:12], n=len(excess)), connect=dict(ok=ok3, bad=conn_bad[:8], n=len(conn_bad)),
                 axial=dict(ok=bool(ok4), first_L=zl, E_top=ze, backed=back, double=dbl[:8]),
                 exterior=dict(ok=bool(ok5), worst=max((e[-1] for e in ext), default=None), n=len(ext), rows=sorted(ext, key=lambda e: -e[-1])[:6]),
                 weld_ok=bool(weld_ok), shared=len(shared), Rc=Rc, ov=ov, zt=zt)
        res[k] = r; allok &= weld_ok and place_ok
        tag = label or D.name
        print(f"[{tag}] {k}: PLACEMENT {'PASS' if place_ok else 'FAIL'} |tE-tL| {dt:.4f} (<=.005) tE {np.round(tE, 4).tolist()} tL {np.round(tL, 4).tolist()} "
              f"first course E {min(cE)} L {min(cL)}")
        print(f"[{tag}] {k}: WELD {'PASS' if weld_ok else 'FAIL'} over {len(shared)} shared courses | overlap {'PASS' if ok1 else 'FAIL'} "
              f"{frac:.3f} of {st_tot} stations in [.02,.10] (>=.95) q0/5/50/95/100 {r['overlap']['q']} missing {r['overlap']['missing']} | "
              f"excess {'PASS' if ok2 else 'FAIL'} {excess[:3]} | connect {'PASS' if ok3 else 'FAIL'} {conn_bad[:2]} | axial {'PASS' if ok4 else 'FAIL'} "
              f"first L {zl} E top {ze} backed {back:.3f} (>=.90) double {dbl[:3]} | exterior {'PASS' if ok5 else 'FAIL'} worst {r['exterior']['worst']} (<=.03) n {len(ext)}")
    return allok, res


ok, res = gate(MAIN)
out = dict(main=res)
okc, rc = gate(MAIN, shiftE=.10, label=MAIN.name + " E+.10x (placement control)")
pc = all(not v["place"]["ok"] for v in rc.values())
assert pc, "placement control passed"
print(f"NEGATIVE CONTROL OK placement: E shifted .10 -> |tE-tL| {[round(v['place']['dt'], 4) for v in rc.values()]} > .005 FAIL")
out["control_shift"] = rc
for C in CTRLS:
    okc, rc = gate(C)
    wf = all(not v["weld_ok"] for v in rc.values())
    out[C.name] = rc
    assert wf, f"weld control {C.name} passed"
    print(f"NEGATIVE CONTROL OK weld: {C.name} FAILS on every leg ({', '.join(k + ':' + '/'.join(g for g in ('overlap', 'excess', 'connect', 'axial', 'exterior') if not v[g]['ok']) for k, v in rc.items())})")
print(f"WELD25 {'PASS' if ok else 'FAIL'} {MAIN}")
(MAIN / "weld25.json").write_text(json.dumps(out, indent=1, default=float))
sys.exit(0 if ok else 1)
