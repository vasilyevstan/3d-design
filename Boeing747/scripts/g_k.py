"""C27 D-5.2 G-K1 (mating identity) and G-K2 (keep-out) on the proof v2 gear units, against proof v1.

Usage: python g_k.py OUT V1OUT   (both runs must hold union/<unit>.stl from gear27_mesh.py, stl/ and geometry.json)

G-K1 (D-5.0/D-5.2):
  M1  shoulder top face z = seat, x +-1.58, y +-1.22: vertical rays (0.04 grid, outside the key footprint) from seat+0.30 down;
      first hit on v2 == v1 within 0.001. The disclosed nose F1 chamfer band (bed-side 0.45) is the only exempt strip.
  M2  key top-side wall and both x-walls over z in [seat, seat+E']: horizontal rays from outside the key; every v2 hit coincides
      with the v1 hit (<= 0.001), and the top-side wall exists on v2 at every sampled point.
  v2 key (above the seat) subset of v1: volume (v2 n keybox) - v1 <= 1e-4 mm3; E' >= 1.00.
  Controls (each must fail): key bed face grown +0.10; M1 chamfered 0.30 (L_Wing, no chamfer allowed); E' = 0.80.
G-K2: new material D = v2 - v1 in the seated pose: D n host = 0, D n gauge = 0, and min distance from D's surface to the host
  and gauge surfaces >= 0.10. Control: the seat web raised to z = seat (prism x +-1.58, bed side |dy| 1.22-2.155, zw..seat).
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
import manifold3d as m3d

out, v1 = Path(sys.argv[1]), Path(sys.argv[2])
geo = json.loads((out / "geometry.json").read_text())
GEAR = ["Gear_Nose", "Gear_L_Wing", "Gear_L_Body", "Gear_R_Wing", "Gear_R_Body"]
KS = geo["key_support"]
GI = geo["gear"]
TOL = .001
fails, ctl_fail, ctl_n = [], 0, 0


def need(ok, msg):
    if not ok:
        fails.append(msg)
        print("FAIL:", msg)


def control(name, failed):
    global ctl_fail, ctl_n
    ctl_n += 1
    ctl_fail += bool(failed)
    print(f"  control {name}: {'fails' if failed else 'PASSES (bad)'}")


def man(t):
    return m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def tri(m):
    g = m.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


def box(x0, x1, y0, y1, z0, z1):
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def first_hit(t, origins, d):
    I = trimesh.ray.ray_triangle.RayMeshIntersector(t)
    loc, ri, _ = I.intersects_location(origins, np.tile(d, (len(origins), 1)), multiple_hits=True)
    best = np.full(len(origins), np.nan)
    if len(ri):
        s = ((loc - origins[ri]) @ d)
        for k, r in enumerate(ri):
            if s[k] >= 0 and (np.isnan(best[r]) or s[k] < best[r]):
                best[r] = s[k]
    return best


def m1_m2(t2, t1, g, o, chamfer_band=0.):
    gi, ks = GI[g], KS[g]
    x, y, seat = gi["x"], gi["y"], gi["seat"]
    Ep = gi["Ek"]
    # M1 grid
    xs = np.arange(-1.56, 1.561, .04)
    ys = np.arange(-1.20, 1.201, .04)
    P = np.array([(x + a, y + b, seat + .30) for a in xs for b in ys if not (abs(a) <= 1.10 and abs(b) <= 1.03)])
    band = np.array([(o * (p[1] - y)) > 1.22 - chamfer_band - 1e-9 for p in P]) if chamfer_band else np.zeros(len(P), bool)
    d = np.array([0., 0., -1.])
    h1, h2 = first_hit(t1, P, d), first_hit(t2, P, d)
    dz = np.abs(h1 - h2)
    dz = np.where(np.isnan(h1) & np.isnan(h2), 0., dz)
    dz = np.where(np.isnan(dz), 9., dz)
    m1 = float(dz[~band].max())
    # M2: top-side wall (side away from bed at -o) and x-walls, z in [seat+.02, seat+E'-.02]
    zs = np.arange(seat + .02, seat + Ep - .02 + 1e-9, .04)
    top_o = np.array([(x + a, y - o * 2.0, z) for a in np.arange(-.98, .981, .04) for z in zs])
    ht1, ht2 = first_hit(t1, top_o, np.array([0., o, 0.])), first_hit(t2, top_o, np.array([0., o, 0.]))
    top_missing = int(np.isnan(ht2).sum())
    top_dev = float(np.nanmax(np.abs(ht1 - ht2))) if (~np.isnan(ht2)).any() else 9.
    xw = 0.
    for sx in (-1, 1):
        Q = np.array([(x + sx * 2.0, y + b, z) for b in np.arange(-.94, .941, .04) for z in zs])
        q1, q2 = first_hit(t1, Q, np.array([-sx, 0., 0.])), first_hit(t2, Q, np.array([-sx, 0., 0.]))
        hit = ~np.isnan(q2)
        if hit.any():
            dd = np.abs(q1[hit] - q2[hit])
            xw = max(xw, float(np.nan_to_num(dd, nan=9.).max()))
    return m1, top_dev, top_missing, xw


def key_sub(m2, m1_, g):
    gi = GI[g]
    x, y, seat = gi["x"], gi["y"], gi["seat"]
    kb = box(x - 1.30, x + 1.30, y - 1.20, y + 1.20, seat + .001, seat + 3.5)
    extra = ((m2 ^ kb) - m1_).volume()
    k2 = tri(m2 ^ kb)
    Ep = float(k2.vertices[:, 2].max() - seat) if len(k2.vertices) else 0.
    return extra, Ep


def orient(t2, g):
    # bed side = the side the seat web reaches to |dy| 2.155 (v2) just below the shoulder (z seat-.75..seat-.70)
    if g == "Gear_Nose":
        return 1.
    gi = GI[g]
    V = t2.vertices
    m = (np.abs(V[:, 0] - gi["x"]) <= 1.6) & (V[:, 2] > gi["seat"] - 1.2) & (V[:, 2] < gi["seat"] - .3)
    dy = V[m, 1] - gi["y"]
    return 1. if dy.max() > -dy.min() else -1.


# ---- hosts and gauge in the aircraft (seated) frame ----
stl = out / "stl"
host_files = [p for p in stl.glob("*.stl") if not p.name.startswith("Gear_")]


def crop(t, c, r=5.):
    V = t.vertices[t.faces]
    m = (np.abs(V[:, :, 0] - c[0]).min(1) <= r) & (np.abs(V[:, :, 1] - c[1]).min(1) <= r) & \
        (np.abs(V[:, :, 2] - c[2]).min(1) <= r)
    return t.submesh([np.where(m)[0]], append=True) if m.any() else None


HOSTS = [trimesh.load(p, force="mesh") for p in host_files]
GAUGE = trimesh.load(stl / geo["gauge"]["stl"], force="mesh")
HOST_M = []
for t in HOSTS:
    try:
        HOST_M.append(man(t))
    except Exception:
        HOST_M.append(None)
GAUGE_M = man(GAUGE)


def keepout(Dm, g):
    gi = GI[g]
    c = (gi["x"], gi["y"], gi["seat"])
    if Dm.is_empty() or Dm.volume() < 1e-9:
        return dict(inter=0., dmin=9., near=None)
    Dt = tri(Dm)
    pts = np.vstack([Dt.vertices, trimesh.sample.sample_surface_even(Dt, 40000)[0] if Dt.area > 0 else Dt.vertices])
    pts = pts[(np.abs(pts[:, 0] - c[0]) <= 4) & (np.abs(pts[:, 1] - c[1]) <= 4) & (pts[:, 2] >= c[2] - 4)]
    inter, dmin, near = 0., 9., None
    for nm, t, mm in [(f.name, h, hm) for f, h, hm in zip(host_files, HOSTS, HOST_M)] + [("gauge", GAUGE, GAUGE_M)]:
        ct = crop(t, c)
        if ct is None or len(ct.faces) == 0:
            continue
        if mm is not None:
            inter += (Dm ^ mm).volume()
        if len(pts):
            _, dist, _ = trimesh.proximity.closest_point(ct, pts)
            k = int(np.argmin(dist))
            if dist[k] < dmin:
                dmin, near = float(dist[k]), (nm, np.round(pts[k], 3).tolist())
    return dict(inter=round(inter, 6), dmin=round(dmin, 4), near=near)


res = {}
for g in GEAR:
    t2 = trimesh.load(out / "union" / f"{g}.stl", force="mesh")
    t1 = trimesh.load(v1 / "union" / f"{g}.stl", force="mesh")
    m2_, m1_ = man(t2), man(t1)
    o = orient(t2, g)
    band = KS[g].get("shoulder_chamfer", 0.) if g == "Gear_Nose" else 0.
    M1, top_dev, top_miss, xw = m1_m2(t2, t1, g, o, band)
    extra, Ep = key_sub(m2_, m1_, g)
    D = m2_ - m1_
    ko = keepout(D, g)
    res[g] = dict(o=o, M1=round(M1, 5), M2_top=round(top_dev, 5), M2_top_missing=top_miss, M2_x=round(xw, 5),
                  key_extra=round(extra, 6), Ep=round(Ep, 4), keepout=ko, M1_exempt_band=band)
    need(M1 <= TOL, f"G-K1 {g} M1 dev {M1:.4f}")
    need(top_dev <= TOL and top_miss == 0, f"G-K1 {g} M2 top-side dev {top_dev:.4f} missing {top_miss}")
    need(xw <= TOL, f"G-K1 {g} M2 x-wall dev {xw:.4f}")
    need(extra <= 1e-4, f"G-K1 {g} v2 key not subset of v1: +{extra:.5f} mm3")
    need(Ep >= 1.00, f"G-K1 {g} E' {Ep:.3f}")
    need(ko["inter"] <= 1e-6 and ko["dmin"] >= .10, f"G-K2 {g} {ko}")
    print(f"{g[5:]}: bed {o:+.0f}, M1 {M1:.4f}{' (nose F1 band %.2f exempt)' % band if band else ''}, M2 top {top_dev:.4f} "
          f"(missing {top_miss}), M2 x {xw:.4f}, key extra {extra:.2e} mm3, E' {Ep:.3f}; G-K2 inter {ko['inter']} dmin "
          f"{ko['dmin']} at {ko['near']}")

# ---- controls on L_Wing (no chamfer allowed) and the nose ----
g = "Gear_L_Wing"
gi = GI[g]
x, y, seat = gi["x"], gi["y"], gi["seat"]
t2 = trimesh.load(out / "union" / f"{g}.stl", force="mesh")
t1 = trimesh.load(v1 / "union" / f"{g}.stl", force="mesh")
m2_, m1_ = man(t2), man(t1)
o = res[g]["o"]
# (a) key bed face grown +0.10
yb0 = y + o * .96
grow = box(x - 1.03, x + 1.03, min(yb0, yb0 + o * .10), max(yb0, yb0 + o * .10), seat, seat + gi["Ek"])
extra, _ = key_sub(m2_ + grow, m1_, g)
control(f"key bed face +0.10 -> extra {extra:.4f} mm3", extra > 1e-4)
# (b) M1 chamfered 0.30 on the bed-side edge (45 deg)
ch = .30
yb = y + o * 1.22
P = []
for xx in (x - 1.70, x + 1.70):
    for (dyy, dz) in [(.01, .01), (-ch - .01, .01), (.01, -ch - .01)]:
        P.append((xx, yb + o * dyy, seat + dz))
chm = trimesh.convex.convex_hull(np.array(P))
mch = tri(m2_ - man(chm))
M1c, *_ = m1_m2(mch, t1, g, o, 0.)
control(f"M1 chamfered 0.30 -> M1 dev {M1c:.3f}", M1c > TOL)
# (c) E' = 0.80
cutE = box(x - 2, x + 2, y - 2, y + 2, seat + .80, seat + 4)
_, Ec = key_sub(m2_ - cutE, m1_, g)
control(f"E' 0.80 -> E' {Ec:.3f}", Ec < 1.00)
# (d) G-K2: seat web raised to z = seat on every unit (each must fail)
for g in GEAR:
    gi, ks = GI[g], KS[g]
    o = res[g]["o"]
    x, y, seat = gi["x"], gi["y"], gi["seat"]
    t2 = trimesh.load(out / "union" / f"{g}.stl", force="mesh")
    t1 = trimesh.load(v1 / "union" / f"{g}.stl", force="mesh")
    y0, y1 = y + o * 1.22, y + o * 2.155
    raised = box(x - 1.58, x + 1.58, min(y0, y1), max(y0, y1), ks["zw"] - .05, seat)
    D = (man(t2) + raised) - man(t1)
    ko = keepout(D, g)
    control(f"G-K2 {g[5:]} seat web raised to seat -> inter {ko['inter']} dmin {ko['dmin']}",
            not (ko["inter"] <= 1e-6 and ko["dmin"] >= .10))

json.dump(dict(units=res, fails=fails, controls=ctl_n, controls_fail=ctl_fail), open(out / "g_k.json", "w"), indent=1,
          default=str)
if ctl_fail != ctl_n:
    print(f"G-K controls: {ctl_n - ctl_fail} PASS (bad)")
    sys.exit(2)
print(f"NEGATIVE CONTROL OK: {ctl_n} G-K controls fail")
if fails:
    print(f"G-K FAILED: {len(fails)}")
    sys.exit(1)
print("G-K1/G-K2: mating faces identical to v1, v2 key subset of v1, E' >= 1.00; new material clear of host and gauge (>=0.10)")
