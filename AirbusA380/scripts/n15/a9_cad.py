#!/usr/bin/env python3
"""N15 Amendment 9 CAD gates on a gear run (rulings/N15-lead-final.md A9.2 R2/R4, A9.3):
  A9-IDENT    the B STLs (body + print) and the 4 stocks of RUN are sha-identical to run_b; the changed files are listed.
              Control C-A9-IDENT: the same comparison on WR print white (R4 changes it) must FAIL identity.
  G-OVH-LAMP  N white STL (print frame, u = x - NX): every down-facing facet (n_z < 0) of the lamp housing (centroid
              print z 8.90-10.10, u <= 0.05, |v| <= lx/2 + 0.05; the strut and collar are vertical or up-facing there)
              has n_z >= -0.7071 (<= 45 deg from vertical). Reports the max angle and where.
              Control C-OVH-LAMP: run_b's N white (the N12-era lamp_pts prism) must FAIL (56 deg bevel).
  G-WEB-R4    W white STLs: the exposed down-facing area of the R4 web's bottom face (facets n_z < -0.99 with centroid at
              print z zw0 + DROP +- 0.01, within 2.0 of the strut axis) <= 0.05 mm2 per side (per connected patch);
              reported per patch and in total. Control C-WEB-R4: a 0.30 x 0.30 flat-bottomed pad added at the same z next
              to the web must FAIL.
Amendment 10 (A10.1-A10.3):
  G-WEB-R4    tightened, per crescent (= per connected down-facing patch, one fore and one aft of the rod) on WR and WL:
              area <= 0.05 mm2 AND max depth <= 0.12. Depth = max distance from the patch (its boundary sampled every 0.002
              and an interior grid of 0.002) to the material of the same STL in the section 0.005 below the patch (the strut
              disc and the rod section), as rulings/a10/crescent.py (U.distance). Area, depth, depth point and bounds reported.
  C-WEB-R4-1014  (--c1014 RUN) the built zw0 10.14 W white read by this reader at its own z: must FAIL (0.0560, 0.137).
  C-WEB-R4-DEPTH RUN WR white + a flat-bottomed strip 0.20 along the hull edge x 0.08 outward (0.01 lap inward so it
              merges), bottom at the web z, centred on the fore crescent's max-depth point; unioned (manifold3d): must FAIL
              on depth alone (combined area <= 0.05, depth > 0.12), else the control is BROKEN.
  A10-IDENT   (--ident-base RUN) RUN differs from the base only in the W white leg: print/W{R,L}__white.stl and their
              airplane-frame copies body/W{R,L}-leg__white.stl, each body copy equal to its print file facet-for-facet after
              (+Xpin, +Ys, -DROP) (<= 1e-5). Control C-A10-IDENT: the same reader against run_b (R1 truck alloy, N) must FAIL.
usage: a9_cad.py RUN RUN_B --log F [--c1014 RUN_C1014] [--ident-base RUN_C1014]"""
import sys, json, hashlib, math, argparse
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import gate, ctl, info, LOGF, tm2mf, mf2tm  # noqa: E402
import shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union, nearest_points
WEB_A, WEB_D, WEB_S = 0.05, 0.12, 0.002


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ident(run, runb, files):
    out = []
    for f in files:
        a, b = sha(run / "stl" / f), sha(runb / "stl" / f)
        out.append((f, a == b, a[:12], b[:12]))
    return out


def ovh(m, meta_lamp, region=None):
    lx = meta_lamp.get("lx", meta_lamp["size"][0])
    c = m.triangles_center; n = m.face_normals; A = m.area_faces
    sel = (c[:, 2] >= 8.90) & (c[:, 2] <= 10.10) & (c[:, 0] <= 0.05) & (np.abs(c[:, 1]) <= lx / 2 + 0.05) & (n[:, 2] < -1e-6)
    if not sel.any(): return None, 0, 0.0
    idx = np.where(sel)[0]
    i = idx[np.argmin(n[idx, 2])]
    ang = math.degrees(math.asin(min(1.0, -n[i, 2])))
    bad = idx[n[idx, 2] < -0.7071]
    return (ang, [round(x, 3) for x in c[i]], round(float(A[i]), 5)), len(idx), float(A[bad].sum())


def below(m, z):
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=[z])
    s = secs[0] if secs else None
    if s is None: return Polygon()
    return unary_union([Polygon(q.exterior.coords, [h.coords for h in q.interiors]).buffer(0) for q in s.polygons_full]).buffer(0)


def depth(P, U):
    """max distance from patch polygon P to the material U below (boundary every WEB_S + interior grid WEB_S)"""
    pts = []
    for g in (getattr(P, "geoms", None) or [P]):
        for r in [g.exterior] + list(g.interiors):
            pts.append(np.asarray(shapely.segmentize(r, WEB_S).coords))
    x0, y0, x1, y1 = P.bounds
    X, Y = np.meshgrid(np.arange(x0, x1 + WEB_S, WEB_S), np.arange(y0, y1 + WEB_S, WEB_S))
    X, Y = X.ravel(), Y.ravel(); inn = shapely.contains_xy(P, X, Y)
    pts.append(np.c_[X[inn], Y[inn]])
    Q = np.vstack(pts)
    d = shapely.distance(U, shapely.points(Q)) if not U.is_empty else np.full(len(Q), 9.0)
    i = int(np.argmax(d))
    return float(d[i]), Q[i]


def web(m, z0, axis, full=False):
    c = m.triangles_center; n = m.face_normals
    sel = (n[:, 2] < -0.99) & (np.abs(c[:, 2] - z0) <= 0.01) & (np.hypot(c[:, 0] - axis[0], c[:, 1] - axis[1]) <= 2.0)
    idx = np.where(sel)[0]
    if not len(idx): return []
    sub = m.submesh([idx], append=True)
    parts = sub.split(only_watertight=False)
    U = below(m, z0 - 0.005); out = []
    for p in parts:
        P = unary_union([Polygon(t[:, :2]).buffer(0) for t in p.triangles if Polygon(t[:, :2]).area > 1e-12]).buffer(0)
        d, q = depth(P, U)
        r = (round(float(p.area), 4), round(d, 3), [round(x, 3) for x in p.bounds[0]], [round(x, 3) for x in p.bounds[1]], [round(float(q[0]), 3), round(float(q[1]), 3)])
        out.append(r + ((P, U, q),) if full else r)
    return sorted(out, key=lambda t: -t[0])


def web_ok(P): return all(p[0] <= WEB_A + 1e-9 and p[1] <= WEB_D + 1e-9 for p in P)


def fmt(P): return [dict(area=p[0], depth=p[1], min=p[2], max=p[3], deep_pt=p[4]) for p in P]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("runb"); ap.add_argument("--log")
    ap.add_argument("--c1014", default=None); ap.add_argument("--ident-base", default=None)
    a = ap.parse_args(); run = Path(a.run).resolve(); runb = Path(a.runb).resolve()
    if a.log: LOGF[0] = a.log; open(a.log, "w").close()
    bj = json.loads((run / "build.json").read_text()); bjb = json.loads((runb / "build.json").read_text())
    info("a9_cad.py sha256 %s; run %s; base %s; args %s" % (sha(__file__)[:16], run.name, runb.name,
                                                       {k: bj["args"].get(k) for k in ("fbox_aft", "lamp", "lamp_lx", "door_fill_u", "stay_web_z0", "stock_aft")}))
    allf = sorted(str(p.relative_to(runb / "stl")) for p in (runb / "stl").rglob("*.stl"))
    want = [f for f in allf if Path(f).name.startswith(("BR", "BL")) or "__stock" in f]
    res = ident(run, runb, want)
    other = ident(run, runb, [f for f in allf if f not in want])
    gate("A9-IDENT", all(r[1] for r in res), "B STLs + stocks sha-identical to %s: %d/%d %s; changed (A9 items): %s; unchanged others %s" % (
        runb.name, sum(r[1] for r in res), len(res), [r[0] for r in res if not r[1]], ["%s %s->%s" % (r[0], r[3], r[2]) for r in other if not r[1]],
        [r[0] for r in other if r[1]]))
    cc = ident(run, runb, ["print/WR__white.stl"])
    ctl("C-A9-IDENT", all(r[1] for r in cc), "identity reader on print/WR__white.stl (R4 web): %s" % cc)
    # G-OVH-LAMP
    lampm = bj["units"]["N"]["lamp"]
    mN = trimesh.load(run / "stl/print/N__white.stl", force="mesh")
    r, nf, badA = ovh(mN, lampm)
    gate("G-OVH-LAMP", r is not None and r[0] <= 45.0 + 1e-6, "N lamp housing (mode %s, lx %s): %d down-facing facets, max %.2f deg from vertical at %s (facet %.5f mm2); area > 45 deg %.4f mm2 (need <= 45.00)" % (
        lampm.get("mode", "prism"), lampm.get("lx", lampm["size"][0]), nf, r[0] if r else -1, r[1] if r else None, r[2] if r else 0, badA))
    mNb = trimesh.load(runb / "stl/print/N__white.stl", force="mesh")
    rb, nfb, badAb = ovh(mNb, bjb["units"]["N"]["lamp"])
    ctl("C-OVH-LAMP", rb is not None and rb[0] <= 45.0 + 1e-6, "%s N white (N12-era lamp_pts prism): %d down-facing facets, max %.2f deg at %s; area > 45 deg %.4f mm2" % (
        runb.name, nfb, rb[0] if rb else -1, rb[1] if rb else None, badAb))
    # G-WEB-R4 (A10.1(3): per crescent, area <= 0.05 and depth <= 0.12)
    sw = bj["units"]["WR"]["upper"].get("stay_web")
    if not sw:
        gate("G-WEB-R4", False, "no stay_web in build meta (R4 not built)")
    else:
        z0 = sw["zw0"] + bj["args"]["drop"]; ok = True; rows = []
        for u in ("WR", "WL"):
            mu = bj["units"][u]
            axis = (mu["us"], 0.0)
            m = trimesh.load(run / ("stl/print/%s__white.stl" % u), force="mesh")
            P = web(m, z0, axis); rows.append((u, P))
            ok &= web_ok(P)
            mb = trimesh.load(runb / ("stl/print/%s__white.stl" % u), force="mesh")
            info("G-WEB-R4 %s base %s at z %.2f: %s" % (u, runb.name, z0, fmt(web(mb, z0, axis))))
        gate("G-WEB-R4", ok, "R4 web bottom (zw0 %.2f body, print z %.2f), per crescent on WR and WL: %s (need each area <= %.2f mm2 and depth <= %.2f)" % (
            sw["zw0"], z0, "; ".join("%s %s" % (u, fmt(P)) for u, P in rows), WEB_A, WEB_D))
        mu = bj["units"]["WR"]; m = trimesh.load(runb / "stl/print/WR__white.stl", force="mesh")   # base without a web: 0 patches
        cx_, cy_ = mu["us"], 1.50
        pad = trimesh.creation.box(extents=(0.30, 0.30, 0.20)); pad.apply_translation((cx_, cy_, z0 + 0.10))
        Pc = web(trimesh.util.concatenate([m, pad]), z0, (mu["us"], 0.0))
        ctl("C-WEB-R4", web_ok(Pc), "%s WR white (no web, 0 patches) + a 0.30 x 0.30 flat-bottomed pad at (%.3f, %.3f, %.2f), 1.50 from the strut axis: patches %s" % (runb.name, cx_, cy_, z0, fmt(Pc[:3])))
        # C-WEB-R4-DEPTH: strip 0.20 along the hull edge x 0.08 outward at the fore crescent's max-depth point
        m = trimesh.load(run / "stl/print/WR__white.stl", force="mesh")
        Pf = web(m, z0, (mu["us"], 0.0), full=True)
        fore = min(Pf, key=lambda t: (t[2][0] + t[3][0]) / 2)
        Pp, U, q = fore[5]
        a_, b_ = nearest_points(U, Point(q))
        nv = np.array([q[0] - a_.x, q[1] - a_.y]); nv /= np.linalg.norm(nv); tv = np.array([-nv[1], nv[0]])
        L, W0, W1, H = 0.20, -0.01, 0.08, 0.12
        cs = [q + s_ * L / 2 * tv + w * nv for s_, w in ((-1, W0), (1, W0), (1, W1), (-1, W1))]
        strip = trimesh.creation.extrude_polygon(Polygon(cs), H); strip.apply_translation((0, 0, z0))
        mm = mf2tm(tm2mf(m) + tm2mf(strip))
        Pd = web(mm, z0, (mu["us"], 0.0))
        fd = min(Pd, key=lambda t: (t[2][0] + t[3][0]) / 2)
        dep_only = fd[0] <= WEB_A + 1e-9 and fd[1] > WEB_D + 1e-9 and not web_ok(Pd)
        ctl("C-WEB-R4-DEPTH", not dep_only, "%s WR white + strip %.2f along the hull edge x %.2f outward (+%.2f lap), z %.2f-%.2f, at the fore crescent's max-depth point %s (crescent area %.4f depth %.3f, edge normal %s): "
            "fore patch area %.4f (<= %.2f: %s), depth %.3f (> %.2f: %s); fails on depth alone %s; all patches %s" % (
                run.name, L, W1, -W0, z0, z0 + H, fore[4], fore[0], fore[1], [round(x, 3) for x in nv], fd[0], WEB_A, fd[0] <= WEB_A + 1e-9,
                fd[1], WEB_D, fd[1] > WEB_D + 1e-9, dep_only, fmt(Pd)))
        if a.c1014:
            r14 = Path(a.c1014).resolve(); b14 = json.loads((r14 / "build.json").read_text())
            z14 = b14["units"]["WR"]["upper"]["stay_web"]["zw0"] + b14["args"]["drop"]; rr = []
            for u in ("WR", "WL"):
                m14 = trimesh.load(r14 / ("stl/print/%s__white.stl" % u), force="mesh")
                rr.append((u, web(m14, z14, (b14["units"][u]["us"], 0.0))))
            ctl("C-WEB-R4-1014", all(web_ok(P) for _, P in rr), "%s W white (zw0 %.2f, print z %.2f, sha WR %s) read by this reader: %s" % (
                r14.name, z14 - b14["args"]["drop"], z14, sha(r14 / "stl/print/WR__white.stl")[:12], "; ".join("%s %s" % (u, fmt(P)) for u, P in rr)))
    if a.ident_base:
        def a10_ident(base):
            base = Path(base).resolve(); bb = json.loads((base / "build.json").read_text())
            fl = sorted(str(p.relative_to(base / "stl")) for p in (base / "stl").rglob("*.stl"))
            fl2 = sorted(str(p.relative_to(run / "stl")) for p in (run / "stl").rglob("*.stl"))
            ch = [f for f in fl if sha(run / "stl" / f) != sha(base / "stl" / f)]
            allow = {"print/WR__white.stl", "print/WL__white.stl", "body/WR-leg__white.stl", "body/WL-leg__white.stl"}
            tw = {}
            for u in ("WR", "WL"):
                pa = trimesh.load(run / ("stl/print/%s__white.stl" % u), force="mesh", process=False)
                pb = trimesh.load(run / ("stl/body/%s-leg__white.stl" % u), force="mesh", process=False)
                mu_ = bj["units"][u]; t = np.array([-mu_["Xpin"], -mu_["Ys"], bj["args"]["drop"]])
                tw[u] = float(np.abs(pa.triangles - (pb.triangles + t)).max()) if pa.triangles.shape == pb.triangles.shape else 9.0
            ok_ = fl == fl2 and set(ch) <= allow and {"print/WR__white.stl", "print/WL__white.stl"} <= set(ch) and all(v <= 1e-5 for v in tw.values())
            return ok_, base.name, len(fl), ch, tw
        ok_, bn, nf_, ch, tw = a10_ident(a.ident_base)
        gate("A10-IDENT", ok_, "%s vs %s: %d STLs, changed %s (allowed: print/W{R,L}__white + their airplane-frame copies body/W{R,L}-leg__white); body copy = print file + (Xpin, Ys, -DROP) facet-for-facet, max diff %s (<= 1e-5); %d unchanged sha-identical" % (
            run.name, bn, nf_, ch, {k: "%.1e" % v for k, v in tw.items()}, nf_ - len(ch)))
        ok_, bn, nf_, ch, tw = a10_ident(runb)
        ctl("C-A10-IDENT", ok_, "the same reader against %s: changed %s" % (bn, ch))
