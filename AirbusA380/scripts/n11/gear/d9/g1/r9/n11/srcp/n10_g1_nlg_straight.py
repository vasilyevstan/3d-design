#!/usr/bin/env python3
"""r8 G-NLG-STRAIGHT (B8 sec 2, re-based per B13 s1.1) with controls c1 (r4 knee leg), c2 (straight strut in the old socket + old wall)
and the B13 (c) control (r7/d Ø2.15 leg against the r8 allowed set).
usage: n10_g1_nlg_straight.py OUT   (OUT = built + sliced + gated r6 folder)"""
import json, math, sys, os
from pathlib import Path
import numpy as np, manifold3d as md, trimesh, shapely as sh
from shapely import affinity
from shapely.geometry import Polygon, Point, box, LineString
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3] / "src"))
import n10_g1_geom as K
import n10_g1_gates as GT
G1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g1"); RA = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/air")
out = Path(sys.argv[1]).resolve()
N = K.NOSE; A = np.array([N["X"], 0.0, N["Z"]]); u = K.nose_axis(); ZL = N["Zl"]
RES, LINES = {}, []
def gate(n, ok, t):
    l = "GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t); LINES.append(l); print(l, flush=True); return ok
def ctl(n, passed, t):
    l = "CONTROL %s %s: %s" % (n, "NEGATIVE CONTROL OK (fails as required)" if not passed else "CONTROL BROKEN (passes)", t)
    LINES.append(l); print(l, flush=True)
def man(fn):
    t = trimesh.load(fn, process=True)
    return md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
def leg_cad(parts_dir):
    P = json.loads((parts_dir / "parts.json").read_text())["parts"]
    r = next(x for x in P if x["name"] == "N-leg")
    m = None
    for col, v in r["vols"].items():
        fn = v["body"]["fixed"]
        mm = man(fn); m = mm if m is None else m + mm
    return m
def air_crop(npz, key="Fuselage-1"):
    d = np.load(npz); a = d[key]
    c = a.mean(axis=1); k = (c[:, 0] > 16) & (c[:, 0] < 38) & (np.abs(c[:, 1]) < 10) & (c[:, 2] > 6) & (c[:, 2] < 28)
    t = trimesh.Trimesh(a.reshape(-1, 3), np.arange(len(a) * 3).reshape(-1, 3), process=False); t.merge_vertices(digits_vertex=5)
    M = md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    assert str(M.status()).endswith("NoError"), M.status()
    return M ^ md.Manifold.cube((20, 18, 20)).translate((17, -9, 7))
def sec(M, z):
    g = Polygon()
    for c in M.slice(z).decompose():
        q = None
        for r in c.to_polygons():
            if len(r) > 2:
                p = Polygon(np.asarray(r)).buffer(0); q = p if q is None else q.symmetric_difference(p)
        if q is not None:
            g = g.union(q)
    return g
def lip_curve(M, xs):
    """belly bay-opening plane: per X, the skin underside Z just outside the opening edge (first ray hit beside the opening)"""
    t = M.to_mesh(); tm = trimesh.Trimesh(np.asarray(t.vert_properties)[:, :3], np.asarray(t.tri_verts), process=False)
    zs = []
    for x in xs:
        ys = np.arange(0.0, 6.0, 0.05)
        loc, idx, _ = tm.ray.intersects_location(np.c_[np.full_like(ys, x), ys, np.zeros_like(ys)], np.tile([0, 0, 1.0], (len(ys), 1)))
        zf = np.full(len(ys), np.inf)
        for i, z in zip(idx, loc[:, 2]):
            zf[i] = min(zf[i], z)
        inside = zf > 15.0                       # rays through the opening reach the bay roof
        if not inside.any():
            zs.append(float(np.min(zf))); continue
        j = int(np.argmax(~inside & (ys > ys[inside].max())))   # first skin hit outboard of the opening
        zs.append(float(zf[j]))
    return np.array(zs)
def below_lip(xs, zl):
    pts = [(xs[0] - 5, -10)] + [(x, z) for x, z in zip(xs, zl)] + [(xs[-1] + 5, zl[-1]), (xs[-1] + 5, -10)]
    pts = [(xs[0] - 5, zl[0])] + pts[1:]
    pg = sh.geometry.polygon.orient(Polygon([(pts[-1][0], -10), (pts[0][0], -10)] + pts[:-1]).buffer(0), 1.0)
    # extrude the (X, Z) region along Y
    m = md.Manifold.extrude(md.CrossSection([np.asarray(pg.exterior.coords)[:-1]]), 20.0).translate((0, 0, -10))
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float).dot(np.eye(4))[:3] if False else
                       np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], float))
def cyl_env(r, s0=-2.0, s1=40.0):
    return K.rod(A + s0 * u, A + s1 * u, r, 96)
def strut_secs(M, items, z0, z1, step=0.5):
    X = M
    for it in items:
        X = X - it
    rows = []
    for z in np.arange(z0, z1 + 1e-6, step):
        g = sec(X, z)
        pa = A + (z - A[2]) / u[2] * u
        q = [p for p in sh.get_parts(g) if p.distance(Point(pa[0], pa[1])) < 0.6]
        if q:
            c = sh.union_all(q).centroid; rows.append((z, c.x, c.y))
    return np.array(rows)
def strut_secs_perp(M, items, z0, z1, step=0.5):
    """sections perpendicular to the ruled 8.5 deg axis at the stations where the axis crosses Z = z0, z0+0.5, ...;
    a coaxial step (gland ring, collar cone) cut square stays centred, unlike a horizontal cut through a tilted step"""
    X = M
    for it in items:
        X = X - it
    a_ = math.atan2(u[0], u[2])
    Mr = X.translate(tuple(-A)).rotate((0.0, -math.degrees(a_), 0.0))
    ca, sa = math.cos(a_), math.sin(a_)
    rows = []
    for z in np.arange(z0, z1 + 1e-6, step):
        h = (z - A[2]) / u[2]
        g = sec(Mr, h)
        q = [p for p in sh.get_parts(g) if p.distance(Point(0.0, 0.0)) < 0.6]
        if q:
            c = sh.union_all(q).centroid
            x_, y_, z_ = c.x, c.y, h                     # rotated frame -> body: rotate +a about Y, then + A
            P3 = A + np.array([x_ * ca + z_ * sa, y_, -x_ * sa + z_ * ca])
            rows.append((P3[2], P3[0], P3[1]))
    return np.array(rows)
def line_fit(rows):
    Z = rows[:, 0]; Am = np.c_[Z, np.ones_like(Z)]
    (ax, bx), *_ = np.linalg.lstsq(Am, rows[:, 1], rcond=None); (ay, by), *_ = np.linalg.lstsq(Am, rows[:, 2], rcond=None)
    dev = np.hypot(rows[:, 1] - (ax * Z + bx), rows[:, 2] - (ay * Z + by)) * math.cos(math.atan(math.hypot(ax, ay)))
    rake = math.degrees(math.atan(ax))
    d = np.array([ax, ay, 1.0]); d /= np.linalg.norm(d); p0 = np.array([bx, by, 0.0])
    w = A - p0; dist = float(np.linalg.norm(w - w.dot(d) * d))
    return dict(dev=float(dev.max()), rake=rake, axle_dist=dist, x_land=float(ax * ZL + bx), n=len(rows), z=[float(Z[0]), float(Z[-1])])
def r4_items():
    """r4 named items: axle+foot, collar, lamp (on the 8.5 axis), doors on the 1.5 deg upper axis"""
    it = []
    rU = math.radians(N["rake_up"]); uU = np.array([math.sin(rU), 0.0, math.cos(rU)])
    for k in ("axle", "collar", "lamp", "piston", "gland"):
        it.append(K.NOSE_ITEMS[k])
    rc = N["cyl"] / 2
    MbU = np.array([[uU[2], 0, uU[0], N["X"]], [0, 1, 0, 0], [-uU[0], 0, uU[2], N["Z"]], [0, 0, 0, 1]])
    for sgn in (-1, 1):
        prof = sh.geometry.polygon.orient(Polygon([(0.0, 8.0), (2.2, 10.2), (2.2, 15.0), (0.0, 15.0)]), 1.0)
        d = md.Manifold.extrude(K.to_cs(prof), 0.65)
        y0 = (rc - 0.10) if sgn > 0 else -(rc - 0.10) - 0.65
        Md = MbU @ np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0], [0, 0, 0, 1]])
        it.append(d.transform(Md[:3]))
    return it

# ---- r6 CAD leg + named items (rebuilt with the production geometry code)
skin = K.Skin()
K.nose_leg(K.SOCK_CL, skin)
IT = dict(K.NOSE_ITEMS)
named = [IT[k] for k in ("axle", "collar", "lamp", "doors", "piston", "gland")]
leg6 = leg_cad(out)
leg4 = leg_cad(G1 / "r4")
info = json.loads((out / "parts.json").read_text())
ni = next(x for x in info["parts"] if x["name"] == "N-leg")["info"]
zflare = ni["shoulder"]["z0"]
zhub = N["Z"] + N["hub"] / 2
# (a) straightness
z0a = math.ceil(zhub / 0.5) * 0.5 if abs(zhub / 0.5 - round(zhub / 0.5)) > 1e-9 else zhub
# coaxial rings (steering collar, gland) stay in the section (their centroid is on the axis if they are coaxial);
# only the off-axis named items (taxi lamp bar, leg-side doors) are removed
_core = cyl_env(N["cyl"] / 2 + 0.002) + IT["collar"] + IT["gland"]
# the lamp bar and door roots are embedded 0.15 / 0.10 into the strut: only their parts outside the strut cylinder are removed
rows6 = strut_secs_perp(leg6, [IT["lamp"] - _core, IT["doors"] - _core, IT["brace_env"] - _core, IT["tlink_env"] - _core], zhub + 0.025, zflare - 0.05)
# B13 s1.1: exclude s <= 4.4 (torque-link band) and the drag-brace root band s 8.0 +-0.60
_s = (rows6[:, 0] - A[2]) / u[2]
rows6 = rows6[(_s > 4.4) & ~((_s >= 7.4) & (_s <= 8.6))]
f6 = line_fit(rows6); RES["a"] = f6; RES["a_rows"] = rows6.tolist()
oka = f6["dev"] <= 0.05 and abs(f6["rake"] - 8.5) <= 0.1 and f6["axle_dist"] <= 0.05
gate("G-NLG-STRAIGHT (a) N-leg", oka, "CAD strut section centroids (sections square to the ruled 8.5 deg axis at its Z stations every 0.5), %d sections Z %.3f..%.3f (hub top %.3f .. flare start %.2f; the "
     "shoulder flare above is a hull, no strut section; B13: s <= 4.4 torque-link band and s 7.4-8.6 brace-root band excluded; leg minus the off-axis items lamp bar + doors + brace + torque link outside the r %.2f strut core and the coaxial collar/gland, which are kept): max deviation from "
     "one fitted line %.4f (<= 0.05), rake %.3f deg (8.5 +-0.1), line to axle centre %.4f (<= 0.05)" % (
         f6["n"], f6["z"][0], f6["z"][1], zhub, zflare, N["cyl"] / 2, f6["dev"], f6["rake"], f6["axle_dist"]))
rows4 = strut_secs_perp(leg4, r4_items()[2:3] + r4_items()[-2:], zhub + 0.025, 17.0)
f4 = line_fit(rows4); RES["c1_a"] = f4
ctl("G-NLG-STRAIGHT (a) c1 r4 knee leg", f4["dev"] <= 0.05 and abs(f4["rake"] - 8.5) <= 0.1 and f4["axle_dist"] <= 0.05,
    "max deviation %.4f, rake %.3f, axle %.4f (%d sections Z %.2f..%.2f)" % (f4["dev"], f4["rake"], f4["axle_dist"], f4["n"], *f4["z"]))
# (b) axis at the land, CAD and deposited
P, args, D, layers, mass, meta = GT.load(out)
Mb = np.array(P["N-leg"]["maps"]["fixed"])
rc = N["cyl"] / 2
drows = []
for (z, h), g in sorted(layers["N-leg"].items()):
    Zb = z - h / 2 + Mb[2][3]
    if not (zhub + 0.2 <= Zb <= zflare - 0.1):
        continue
    gb = affinity.affine_transform(g, [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3], Mb[1][3]])
    pa = A + (Zb - A[2]) / u[2] * u
    itsec = sh.union_all([sec(IT[k], Zb) for k in ("collar", "lamp", "doors", "brace_env", "tlink_env")]).buffer(0.15)
    pts = []
    for q in sh.get_parts(gb):
        for ring in [q.exterior]:
            for t in np.arange(0, ring.length, 0.02):
                p = ring.interpolate(t)
                r_ = math.hypot((p.x - pa[0]) * math.cos(math.radians(8.5)), p.y - pa[1])
                if abs(r_ - rc) < 0.15 and not itsec.contains(p):
                    pts.append((p.x, p.y))
    if len(pts) < 20:
        continue
    Pt = np.array(pts); Am = np.c_[2 * Pt, np.ones(len(Pt))]; bb = (Pt ** 2).sum(1)
    (cx, cy, cc), *_ = np.linalg.lstsq(Am, bb, rcond=None)
    drows.append((Zb, cx, cy))
fd = line_fit(np.array(drows)); RES["b_dep"] = fd
okb = abs(f6["x_land"] - 27.196) <= 0.05 and abs(fd["x_land"] - 27.196) <= 0.05
gate("G-NLG-STRAIGHT (b) N-leg axis at the land", okb, "strut axis at Z 19.875: CAD %.4f, deposited %.4f (circle fits to the strut wall on %d layers "
     "Z %.2f..%.2f, rake %.3f) vs 27.196 +-0.05; G-JOINT/G-INSERT/G-JOINT-KEY N on sockets v4: see the main gate lines" % (
         f6["x_land"], fd["x_land"], fd["n"], fd["z"][0], fd["z"][1], fd["rake"]))
# (c) nothing below the belly lip
AIR6 = air_crop(K.AIR_NPZ)
xs = np.arange(21.0, 31.01, 0.25)
zl6 = lip_curve(AIR6, xs); RES["lip"] = dict(x=xs.tolist(), z=zl6.tolist())
BL = below_lip(xs, zl6)
def vol_out(leg, items, r):
    X = (leg ^ BL) - cyl_env(r)
    for it in items:
        X = X - it
    parts = sorted([(c.volume(), [round(v, 2) for v in c.bounding_box()]) for c in X.decompose()], reverse=True)
    return X.volume(), parts[:3]
named8 = named + [IT["tlink_env"], IT["brace_env"]]
v6, p6 = vol_out(leg6, named8, 0.85 + 0.03)
RES["c"] = dict(v=v6, parts=p6)
gate("G-NLG-STRAIGHT (c) N-leg", v6 <= 0.001, "leg stock below the belly lip (lip Z %.2f..%.2f over X %.1f..%.1f) outside the strut cylinder "
     "r 0.88 (0.85 + 0.03) on the 8.5 deg axis and the named items (axle+foot, piston, gland, steering collar, taxi lamp bar, leg-side doors, torque-link envelope +0.03, brace envelope r 0.455): %.5f mm3 "
     "(<= 0.001) %s" % (zl6.min(), zl6.max(), xs[0], xs[-1], v6, p6))
v4, p4 = vol_out(leg4, r4_items(), 1.075 + 0.03)
RES["c1_c"] = dict(v=v4, parts=p4)
ctl("G-NLG-STRAIGHT (c) c1 r4 knee leg", v4 <= 0.001, "%.4f mm3 below the lip outside r 1.105 and the r4 items %s" % (v4, p4))
v7, p7 = vol_out(leg_cad(G1 / "r7" / "d"), named8, 0.85 + 0.03)
RES["c3_c"] = dict(v=v7, parts=p7)
ctl("G-NLG-STRAIGHT (c) c3 r7/d dia 2.15 leg vs the r8 allowed set (r 0.88 + r8 items)", v7 <= 0.001, "%.4f mm3 (> 0.001 must fail) %s" % (v7, p7))
# (d) bay clearance, deposited leg layers vs the airframe sections (bay walls and roof), lip .. land
def bay_clear(Lay, Mb, M, dx=0.0, zlo=None):
    worst = (9.0, None)
    rows = []
    for (z, h), g in sorted(Lay.items()):
        Zb = z - h / 2 + Mb[2][3]
        if Zb < zlo or Zb > ZL - 0.02:
            continue
        gb = affinity.affine_transform(g, [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3] + dx, Mb[1][3]])
        a = sec(M, Zb).intersection(box(18, -8, 36, 8))
        if a.is_empty:
            continue
        d = gb.distance(a) if not gb.intersects(a) else -gb.intersection(a).area ** 0.5
        pp = sh.ops.nearest_points(gb, a) if d > 0 else (gb.intersection(a).centroid,) * 2
        loc = (round(Zb, 3), round(pp[0].x, 3), round(pp[0].y, 3), round(pp[1].x, 3), round(pp[1].y, 3))
        if d < worst[0]:
            worst = (d, loc)
        rows.append((Zb, d, loc[1:]))
    return worst, rows
zlo_d = float(np.min(zl6))
w6, r6r = bay_clear(layers["N-leg"], Mb, AIR6, 0.0, zlo_d)
RES["d"] = dict(worst=w6, rows=r6r)
# per-region detail: aft wall (X > 28.6), neck sides (|y| > 1.5), lug (X < 26.7)
gate("G-NLG-STRAIGHT (d) N-leg", w6[0] >= 0.30, "deposited leg layers Z %.2f..%.3f vs the %s airframe sections (bay walls, neck, door lug, roof): "
     "min clearance %.3f (>= 0.30) at Z %s leg (%s, %s) -> stock (%s, %s); negative = overlap (sqrt of area)" % (
         zlo_d, ZL, K.AIR_NPZ.stem, w6[0], *(w6[1] if w6[1] else (None,) * 5)))
AIR_OLD = air_crop(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10") / "air-prep" / "work" / "n9x125.npz")
wo, _ = bay_clear(layers["N-leg"], Mb, AIR_OLD, -2.059, zlo_d)
RES["c2_d"] = dict(worst=wo)
ctl("G-NLG-STRAIGHT (d) c2 straight strut in the old socket (dX -2.059) + old wall (n9x125)", wo[0] >= 0.30,
    "min clearance %.3f at %s" % (wo[0], wo[1]))
(out / "nlg-straight.json").write_text(json.dumps(RES, indent=1, default=str))
(out / "nlg-straight.txt").write_text("\n".join(LINES) + "\n")
nbad = sum((" FAIL:" in l and l.startswith("GATE")) or "CONTROL BROKEN" in l for l in LINES)
print("nlg-straight failures: %d" % nbad); sys.exit(1 if nbad else 0)
