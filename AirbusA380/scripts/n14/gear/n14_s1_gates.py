#!/usr/bin/env python3
"""N14 S1 CAD / deposit-model prescreen of the main-gear gates (N14-lead-ruling §5 + N14-lead-final A1-A10). Every gate prints a
GATE line, every control a CONTROL line ending in NEGATIVE CONTROL OK (fails as required) or NEGATIVE CONTROL BROKEN.
Readers (frozen at the end of S1, hashed in FREEZE.txt):
  travel  (A1 Q1 / A10): stop-to-stop vertical travel of the rod in the tube = min downward clearance rod -> tube (head on the
          floor stop) + min upward clearance rod -> cap/tube (head on the gland/cap stop); exact rays both ways (rod samples down /
          up, tube and cap samples up / down), 40k surface samples + all vertices per mesh.
  D1 chrome: gland (lowest Z of the tube at r <= OD/2) - yoke top + travel. Yoke top = max(rod flare top Z_J = highest rod vertex
          below the gland wider than DP/2 + 0.005 in X; highest fork Z within 1.5 of the axis).
  G-GLUE-SEP: gland - rod foot face (lowest rod Z at |x| > 0.5 from the axis).
  G-TRACK: bogie centreline |Y| = mean wheel-component centre Y of the table tyres + fork dy (dy = Y shift of the fork paddle/eye
          region Z < 4.5 bbox centre vs the N12 lower). G-STATION: mean wheel-centre X (table pose) vs AC 167.90 / 184.25.
  G-ATT (D3): reach_env (n14_readers) over the predicted sector endpoints (run6 deposited sectors + measured pad gain x CAD pad delta),
          stand pitch 9.70/10.25, cock +-2.381 (W T3 G-TILT), joint alpha +-(D4 seat on the CAD land pair).
  G-JOINT-SEAT (D4): pin clearance prescreen = (socket r - pin r) + d9 v1 min (-0.036) - L tan(alpha) >= 0.02; socket wall prescreen
          = CAD ray thickness from the socket wall to the next outer surface - 0.058 (d9 v2 max opening) >= 0.45.
  G-WLG-BARREL: tube section at Z 8.0/8.5/9.0/9.5, dX <= 3.05 and dX/dY <= 1.15.
  G-GAP (B): exact fcl tri-tri minimum, rear tyres (table charcoal, rotated about the eye pivot by the sector endpoint, dropped by the
          measured travel, shifted by dy) vs the P1F crop (run1 fore-body-1.stl of fore.3mf 63a3f276) >= 4.10.
  G-CLOCK (CAD): yaw between the rod foot and the boss principal X axes <= 1.00 deg; X-end flush |inset| <= 0.05.
  C1-MATCH: fork minus dy vs N12 lower <= 1e-4 both ways outside the eye bore (r <= r_bore + 0.005) and the boss zone
          (Z > 5.0 within 1.5 of the rod axis).
usage: n14_s1_gates.py S1_DIR"""
import json, math, os, sys, hashlib
from pathlib import Path
import numpy as np
import trimesh
import fcl
import manifold3d as m3
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n14_readers as RD  # noqa: E402

S1 = Path(sys.argv[1]).resolve()
RT = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
N13B = RT / "n13/gear/g8b/run6/stl/body"
E1B = RT / "n12/gear/e1/prod/stl/body"
P1F = RT / "n13/air/p1f/run1"
PARTS = S1 / "parts/stl/body"
CTL = S1 / "ctl"
BOG = dict(WR=S1 / "bA", BR=S1 / "bA", WL=S1 / "bC", BL=S1 / "bC")
HANDS = ("WR", "WL", "BR", "BL")
AX = dict(W=(167.875, 31.14), B=(184.875, 13.06))
OD = dict(W=2.85, B=2.80)
DP = dict(W=1.49, B=1.43)
PIV = dict(W=169.975, B=186.355)
AC_X = dict(W=167.90, B=184.25)
V1MIN, V2MAX = -0.036, 0.058
RELIEF = 0.10
L, RES = [], {}


def emit(s):
    L.append(s); print(s, flush=True)


def pf(ok):
    return "PASS" if ok else "FAIL"


def ctl(fails):
    return "NEGATIVE CONTROL OK" if fails else "NEGATIVE CONTROL BROKEN"


def axis(h):
    x, y = AX[h[0]]
    return x, (y if h[1] == "R" else -y)


def ld(p):
    return trimesh.load(p)


def body(d, h, part):
    return ld(Path(d) / ("%s-%s__body.stl" % (h, part)))


# ------------------------------------------------------------------ travel / D1 / glue
def _pts(m, n=40000, seed=7):
    p, _ = trimesh.sample.sample_surface(m, n, seed=seed)
    return np.vstack([p, m.vertices])


def first_hit(m, o, d):
    ri = trimesh.ray.ray_triangle.RayMeshIntersector(m)
    loc, idx, _ = ri.intersects_location(o, np.repeat([d], len(o), 0), multiple_hits=False)
    if len(loc) == 0:
        return np.inf
    return float(np.min(np.abs(loc[:, 2] - o[idx, 2])))


def travel(tube, rod, cap, h, zg):
    pr = _pts(rod); pr = pr[pr[:, 2] > zg + 0.3]
    pt = _pts(tube); pc = _pts(cap)
    e = 1e-5
    down = min(first_hit(tube, pr + [0, 0, -e], [0, 0, -1]), first_hit(rod, pt[pt[:, 2] > zg] + [0, 0, e], [0, 0, 1])) + e
    up = min(first_hit(cap, pr + [0, 0, e], [0, 0, 1]), first_hit(tube, pr + [0, 0, e], [0, 0, 1]),
             first_hit(rod, pc + [0, 0, -e], [0, 0, -1])) - e
    up = max(up, 0.0) if up < 1e-3 else up
    return down + up, down, up


def _width(ms, h, z):
    """X-extent of the alloy section (rod + fork) at Z, points within 1.5 of the axis"""
    x, y = axis(h)
    xs = []
    for m in ms:
        sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        v = sec.vertices
        v = v[np.hypot(v[:, 0] - x, v[:, 1] - y) <= 1.5]
        if len(v):
            xs += [v[:, 0].min(), v[:, 0].max()]
    return (max(xs) - min(xs)) if xs else 0.0


def yoke(rod, fork, h, gland):
    """D1 yoke top: the strut width w0 is read at gland - 0.10; the yoke top is the highest Z below it where the alloy section
    (rod + fork, within 1.5 of the axis) is wider than w0 + 0.002 (scan 0.01 down, then bisection to 1e-4)"""
    ms = [m for m in (rod, fork) if m is not None]
    w0 = _width(ms, h, gland - 0.10)
    z = gland - 0.10
    while z > 3.0 and _width(ms, h, z) <= w0 + 0.002:
        z -= 0.01
    lo, hi = z, z + 0.01
    while hi - lo > 1e-4:
        mid = (lo + hi) / 2
        if _width(ms, h, mid) > w0 + 0.002:
            lo = mid
        else:
            hi = mid
    yf = RD.yoke_top_z(fork, h) if fork is not None else float("nan")
    return lo, w0, yf


def foot_face(rod, h):
    x, _ = axis(h)
    v = rod.vertices
    return float(v[np.abs(v[:, 0] - x) > 0.5, 2].min())


def d1(d, h, tube=None, rod=None, cap=None, fork=None, trav=None):
    tube = tube or body(d, h, "tube"); rod = rod or body(d, h, "rod"); cap = cap or body(d, h, "cap"); fork = fork or body(d, h, "fork")
    g = RD.gland_z(tube, h)
    if trav is None:
        trav = travel(tube, rod, cap, h, g)
    yt, w0, yf = yoke(rod, fork, h, g)
    return dict(gland=g, yoke=yt, zj=yt, strut_w=w0, fork_top=yf, travel=trav[0], down=trav[1], up=trav[2], static=g - yt,
                chrome=g - yt + trav[0], foot=foot_face(rod, h))


CH_LIM = dict(W=(3.45, 3.85), B=(3.55, 3.90))
DR_LIM = dict(W=(2.95, 3.40), B=(2.80, 3.20))
emit("# N14 S1 gate prescreen (CAD + d9 deposit model) %s" % __import__("time").strftime("%Y-%m-%d %H:%M"))
base = {}
for h in HANDS:
    r = d1(PARTS, h); base[h] = r
    lo, hi = CH_LIM[h[0]]
    emit("GATE G-CHROME %s (D1): gland %.3f - yoke top %.3f (alloy wider than the %.3f strut; fork top %.3f) = static %.3f + measured "
         "travel %.3f = %.3f %s [%.2f, %.2f]" % (h, r["gland"], r["yoke"], r["strut_w"], r["fork_top"], r["static"], r["travel"], r["chrome"],
                                     pf(lo <= r["chrome"] <= hi), lo, hi))
    lo, hi = DR_LIM[h[0]]
    emit("GATE G-DROP %s (Q1 travel): down %.4f + up %.4f = %.3f %s [%.2f, %.2f]" % (h, r["down"], r["up"], r["travel"],
                                                                                  pf(lo <= r["travel"] <= hi), lo, hi))
    gs = r["gland"] - r["foot"]
    emit("GATE G-GLUE-SEP %s: gland %.3f - foot face %.3f = %.3f %s (>= 0.50)" % (h, r["gland"], r["foot"], gs, pf(gs >= 0.50)))
    RES[h] = dict(d1=r, glue=gs)

# ---- chrome / drop controls (same reader)
n12 = {}
for h in ("WR", "BR"):
    t = ld(E1B / ("%s-leg-upper__fixed__white.stl" % h)); f = ld(E1B / ("%s-leg-lower__fixed__alloy.stl" % h))
    g = RD.gland_z(t, h); yt = yoke(None, f, h, g)[0]
    c = g - yt + 0.0
    lo, hi = CH_LIM[h[0]]
    emit("CONTROL G-CHROME N12 %s (static leg, travel 0): %.3f -> %s" % (h, c, ctl(not lo <= c <= hi)))
    emit("CONTROL G-DROP N12 %s zero stroke (static leg): 0.000 -> %s" % (h, ctl(not DR_LIM[h[0]][0] <= 0.0 <= DR_LIM[h[0]][1])))
for h in ("WR", "BR"):
    r = d1(N13B, h)
    emit("CONTROL G-CHROME N13 run6 %s: static %.3f + travel %.3f = %.3f -> %s" % (h, r["static"], r["travel"], r["chrome"],
                                                                                 ctl(not CH_LIM[h[0]][0] <= r["chrome"] <= CH_LIM[h[0]][1])))
    emit("CONTROL G-DROP N13 run6 %s (CAD; deposited W 2.761 / B 2.400 re-read in S4): %.3f -> %s" % (
        h, r["travel"], ctl(not DR_LIM[h[0]][0] <= r["travel"] <= DR_LIM[h[0]][1])))
for nm, hs, lab in (("link020", ("WR", "BR"), "LINK_DZ 0.20"), ("linkW102", ("WR",), "W LINK_DZ +0.30 (1.02)")):
    for h in hs:
        r = d1(CTL / nm / "stl/body", h)
        emit("CONTROL G-CHROME %s %s: %.3f -> %s" % (lab, h, r["chrome"], ctl(not CH_LIM[h[0]][0] <= r["chrome"] <= CH_LIM[h[0]][1])))
for nm, h, lab in (("bzero", "WR", "zero stroke (T3 floor at the head)"), ("bzero", "BR", "zero stroke (B floor 16.682)"),
                   ("w270", "WR", "W 2.70 (N13 T3)"), ("wfloor050", "WR", "high plant W floor -0.50"),
                   ("bfloor020", "BR", "high plant B floor -0.20")):
    r = d1(CTL / nm / "stl/body", h)
    emit("CONTROL G-DROP %s %s: %.3f -> %s" % (lab, h, r["travel"], ctl(not DR_LIM[h[0]][0] <= r["travel"] <= DR_LIM[h[0]][1])))
for h in ("WR", "BR"):
    r = d1(N13B, h)
    gs = r["gland"] - r["foot"]
    emit("INFO G-GLUE-SEP N13 run6 %s (old foot, reader smoke): %.3f" % (h, gs))


# ------------------------------------------------------------------ G-TRACK / G-STATION
def wheels(h, d=None):
    d = d or BOG[h]
    comps = []
    for k in "AB":
        m = trimesh.load(Path(d) / ("stl/body/%s-bogie-%s__table__charcoal.stl" % (h, k)))
        comps += [c for c in m.split(only_watertight=False) if len(c.vertices) > 20 and c.volume > 10]
    return comps


def fork_dy(fork, h):
    ref = ld(E1B / ("%s-leg-lower__fixed__alloy.stl" % h))
    a = fork.vertices[fork.vertices[:, 2] < 4.5]; b = ref.vertices[ref.vertices[:, 2] < 4.5]
    return float((a[:, 1].min() + a[:, 1].max()) / 2 - (b[:, 1].min() + b[:, 1].max()) / 2)


TR_LIM = dict(W=(30.89, 31.39), B=(12.91, 13.41))
for h in HANDS:
    cs = wheels(h); cen = np.array([c.bounds.mean(0) for c in cs])
    dy = fork_dy(body(PARTS, h, "fork"), h)
    ty = abs(cen[:, 1].mean() + dy)
    lo, hi = TR_LIM[h[0]]
    emit("GATE G-TRACK %s: wheel centreline |Y| %.3f + fork dy %+.3f -> %.3f %s [%.2f, %.2f] (%d wheels)" % (
        h, abs(cen[:, 1].mean()), dy, ty, pf(lo <= ty <= hi), lo, hi, len(cs)))
    dyc = fork_dy(body(CTL / "nody/stl/body", h, "fork"), h)
    tc = abs(cen[:, 1].mean() + dyc)
    emit("CONTROL G-TRACK %s forks without dy (dy %+.3f): %.3f -> %s" % (h, dyc, tc, ctl(not lo <= tc <= hi)))
    sx = float(cen[:, 0].mean())
    emit("GATE G-STATION %s: table mid-axle X %.3f vs AC %.2f: %+.3f %s (|d| <= 0.25)" % (h, sx, AC_X[h[0]], sx - AC_X[h[0]],
                                                                                      pf(abs(sx - AC_X[h[0]]) <= 0.25)))
    if h[0] == "W":
        emit("CONTROL G-STATION %s planted 1.0 aft: %+.3f -> %s" % (h, sx + 1.0 - AC_X["W"], ctl(abs(sx + 1.0 - AC_X["W"]) > 0.25)))
    RES[h].update(track=ty, dy=dy, station=sx)


# ------------------------------------------------------------------ D4 seat on the land pair, G-ATT
def land_pts(fork, h, zt, half_y):
    x, y = axis(h)
    p, fi = trimesh.sample.sample_surface(fork, 300000, seed=3)
    n = fork.face_normals[fi]
    p = np.vstack([p, fork.vertices]); n = np.vstack([n, fork.vertex_normals])
    lx = np.abs(p[:, 0] - x)
    k = (n[:, 2] > 0.99) & (p[:, 2] > zt - 0.2) & (lx >= 0.70) & (lx <= 1.25) & (np.abs(p[:, 1] - y) <= half_y)
    q = p[k] - [x, y, 0]
    return q


ALPHA = {}
for h in HANDS:
    r = RES[h]["d1"]
    zt = r["foot"]
    q = land_pts(body(PARTS, h, "fork"), h, zt, DP[h[0]] / 2)
    q[:, 2] -= zt
    s = RD.seat(q, 1.80, 0.0)
    ALPHA[h] = s
    emit("GATE D4 seat %s: foot face %.3f on the CAD land pair (%d top pts, Z %.4f..%.4f): alpha_pitch %.4f, alpha_roll %.4f deg, "
         "plane at centre %+.4f %s (land differential <= %s)" % (h, zt, len(q), zt + q[:, 2].min(), zt + q[:, 2].max(),
                                                                 s["alpha_pitch"], s["alpha_roll"], s["z0"],
                                                                 pf(abs(s["alpha_pitch"]) <= (0.539 if h[0] == "W" else 0.509)),
                                                                 "0.0183" if h[0] == "W" else "0.0173"))
    RES[h]["alpha"] = s
# K2: 0.070 wedge across the loaded land pair (same seat reader)
qw = land_pts(body(PARTS, "WR", "fork"), "WR", RES["WR"]["d1"]["foot"], DP["W"] / 2)
qw[:, 2] = 0.070 * (qw[:, 0] + 0.975) / 1.95
k2 = RD.seat(qw, 1.80, 0.0)["alpha_pitch"]

# sectors: run6 deposited contact sectors + gain x CAD pad delta (bA/bC vs run6 g8b pads)
RUN6 = dict(WR=(18.11, 18.62), WL=(17.73, 18.30), BR=(12.12, 12.29), BL=(11.82, 11.98))
PAD = dict(WR=(-0.516, -0.40, 0.95), WL=(-0.484, 0.0, 0.95), BR=(0.205, 0.0, -1.02), BL=(0.352, 0.45, -1.02))  # new, run6, gain
SEC = {}
for h in HANDS:
    n, o, gain = PAD[h]
    sh = -(n - o) * 0.95 if h[0] == "W" else (n - o) * gain
    SEC[h] = (RUN6[h][0] + sh, RUN6[h][1] + sh)
    emit("INFO sector %s predicted: run6 %.2f..%.2f + %+.3f (pad %+.3f vs run6 %+.3f, gain %.2f/deg) = %.3f..%.3f (centre %.3f)" % (
        h, RUN6[h][0], RUN6[h][1], sh, n, o, gain if h[0] == "B" else 0.95, SEC[h][0], SEC[h][1], sum(SEC[h]) / 2))
COCK = 2.381
for h in ("WR", "WL"):
    a = abs(ALPHA[h]["alpha_pitch"])
    lo0, hi0, _ = RD.reach_env(SEC[h], cock=COCK, alpha=0.0)
    lo, hi, cs = RD.reach_env(SEC[h], cock=COCK, alpha=a)
    ok = lo >= 5.0 and hi <= 12.0
    emit("GATE G-ATT %s (D3 reach, %d cases): no-joint %.3f..%.3f (centre %.3f; %s 8.50 +- 0.05); with alpha %.3f: %.3f..%.3f %s "
         "[5, 12]; sector %.3f..%.3f %s [17.5, 19.5]" % (h, len(cs), lo0, hi0, (lo0 + hi0) / 2,
                                                        pf(abs((lo0 + hi0) / 2 - 8.50) <= 0.05), a, lo, hi, pf(ok),
                                                        SEC[h][0], SEC[h][1], pf(17.5 <= SEC[h][0] and SEC[h][1] <= 19.5)))
    RES[h].update(att=(lo, hi), att0=(lo0, hi0), sector=SEC[h])
    if h == "WR":
        lk, hk, _ = RD.reach_env((17.698, 18.106), cock=2.308, alpha=0.935, pad_shift=0.38)
        emit("CONTROL G-ATT K1 stale run6 WR (g8b inputs): %.3f..%.3f -> %s" % (lk, hk, ctl(lk < 5.0 or hk > 12.0)))
    l2, h2, _ = RD.reach_env(SEC[h], cock=COCK, alpha=abs(k2))
    emit("CONTROL G-ATT K2 %s 0.070 wedge across the land pair: seat alpha %.3f -> %.3f..%.3f -> %s" % (h, k2, l2, h2,
                                                                                                        ctl(l2 < 5.0 or h2 > 12.0)))
    l3, h3, _ = RD.reach_env(SEC[h], cock=COCK, alpha=0.0, pad_shift=0.90)
    emit("CONTROL G-ATT K3 %s pad sector +0.90 deg (alpha 0): %.3f..%.3f -> %s" % (h, l3, h3, ctl(l3 < 5.0 or h3 > 12.0)))
    l4, h4, _ = RD.reach_env(SEC[h], cock=COCK, alpha=0.0, pad_shift=-1.00)
    emit("CONTROL G-ATT K4 %s pad sector -1.00 deg (alpha 0): %.3f..%.3f -> %s" % (h, l4, h4, ctl(l4 < 5.0 or h4 > 12.0)))
for h in ("BR", "BL"):
    c = sum(SEC[h]) / 2
    emit("GATE G-STOP-SECTOR %s (predicted, deposited in S4): %.3f..%.3f %s [11.0, 13.0], centre %.3f %s (12.00 +- 0.05)" % (
        h, SEC[h][0], SEC[h][1], pf(11.0 <= SEC[h][0] and SEC[h][1] <= 13.0), c, pf(abs(c - 12.0) <= 0.05)))
    RES[h]["sector"] = SEC[h]


# ------------------------------------------------------------------ G-JOINT-SEAT (socket walls + pin clearance)
def radial_profile(m, h, zt, depth, step=0.01):
    """socket radius and outer wall thickness: rays from the socket axis outward at 72 azimuths over the socket depth"""
    x, y = axis(h)
    ri = trimesh.ray.ray_triangle.RayMeshIntersector(m)
    out = []
    for z in np.arange(zt - RELIEF - 0.02, zt - depth + 0.02, -0.05):
        for a in np.radians(np.arange(0, 360, 5)):
            d = np.array([math.cos(a), math.sin(a), 0.0])
            o = np.array([x, y, z])
            loc, _, _ = ri.intersects_location([o], [d], multiple_hits=True)
            if len(loc) < 2:
                continue
            t = np.sort(np.linalg.norm(loc - o, axis=1))
            out.append((z, math.degrees(a), t[0], t[1] - t[0]))
    return np.array(out)


def pin_r(rod, h, foot):
    x, y = axis(h)
    v = rod.vertices
    v = v[v[:, 2] < foot - 0.01]
    return float(np.hypot(v[:, 0] - x, v[:, 1] - y).max())


def plant_shift(fork, h, zt, shift):
    x, y = axis(h)
    def cyl(r, z0, z1, cx, cy):
        c = m3.Manifold.cylinder(z1 - z0, r, r, 96).translate([cx, cy, z0])
        return c
    mf = m3.Manifold(m3.Mesh(vert_properties=np.asarray(fork.vertices, np.float32), tri_verts=np.asarray(fork.faces, np.uint32)))
    fill = cyl(0.46, zt - 0.95, zt - RELIEF, x, y)
    mf = mf + fill
    sy = y + shift
    cut = cyl(0.38, zt - 0.90, zt + 0.5, x, sy) + cyl(0.43, zt - 0.60, zt - 0.30, x, sy)
    mf = mf - cut
    mm = mf.to_mesh()
    return trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)


for h in HANDS:
    f = body(PARTS, h, "fork"); rod = body(PARTS, h, "rod")
    zt = RES[h]["d1"]["foot"]
    pr = radial_profile(f, h, zt, 0.90)
    sr = float(np.median(pr[:, 2][pr[:, 0] > zt - 0.29]))
    gz = (pr[:, 0] < zt - 0.30 + 0.01) & (pr[:, 0] > zt - 0.60 - 0.01)
    wall_b = float(pr[~gz, 3].min()); wall = float(pr[:, 3].min()); wdep = wall - V2MAX
    spec = 0.52 if h[0] == "W" else 0.57
    rp = pin_r(rod, h, zt)
    a = abs(RES[h]["alpha"]["alpha_pitch"]) + abs(RES[h]["alpha"]["alpha_roll"])
    cl = RD.pin_clearance(sr + V1MIN, rp, 0.80, a)
    emit("GATE G-JOINT-SEAT %s (S1 CAD; deposited walls >= 0.45 and clearance read in S4): socket r %.4f, pin r %.4f, alpha %.3f -> "
         "clearance (d9 v1 min %.3f) %.4f %s (>= 0.02); bore wall CAD %.4f %s (A3 %.2f, +-0.005)" % (
             h, sr, rp, a, V1MIN, cl, pf(cl >= 0.02), wall_b, pf(abs(wall_b - spec) <= 0.005), spec))
    emit("GATE G-WALL %s socket incl. the amend1 M3 X-only glue slots: min wall CAD %.4f, d9 v2 prediction %.4f %s (>= 0.45; deposited "
         "read in S4 decides)" % (h, wall, wdep, pf(wdep >= 0.45)))
    RES[h].update(sock_r=sr, pin_r=rp, pin_cl=cl, sock_wall=wall, sock_wall_dep=wdep)
    prg = radial_profile(body(CTL / "fullgroove/stl/body", h, "fork"), h, zt, 0.90)
    wg = float(prg[:, 3].min()) - V2MAX
    if h[0] == "W":
        emit("CONTROL G-WALL %s full-round D0.86 groove (amend1 M3): CAD %.4f -> d9 %.4f -> %s" % (h, wg + V2MAX, wg, ctl(wg < 0.45)))
    else:
        # M3's 'd9 0.412' is W arithmetic (0.52 - 0.05 groove); on B's 0.57 wall the D0.86 full round leaves 0.52 CAD by construction.
        emit("INFO G-WALL %s full-round D0.86 groove (M3 text, W arithmetic): CAD %.4f -> d9 %.4f (cannot fail on the B 0.57 wall)" % (
            h, wg + V2MAX, wg))
        xg, yg = axis(h)
        mf = m3.Manifold(m3.Mesh(vert_properties=np.asarray(f.vertices, np.float32), tri_verts=np.asarray(f.faces, np.uint32)))
        mf = mf - m3.Manifold.cylinder(0.30, 0.48, 0.48, 96).translate([xg, yg, zt - 0.60])
        mm = mf.to_mesh(); fg = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
        wg2 = float(radial_profile(fg, h, zt, 0.90)[:, 3].min()) - V2MAX
        emit("CONTROL G-WALL %s full-round groove scaled to the M3 intent (D0.96: B bed wall 0.47 CAD as the W full round): CAD %.4f -> "
             "d9 %.4f -> %s" % (h, wg2 + V2MAX, wg2, ctl(wg2 < 0.45)))
    fc = body(CTL / "sock062/stl/body", h, "fork")
    prc = radial_profile(fc, h, zt, 0.90)
    src_ = float(np.median(prc[:, 2][prc[:, 0] > zt - 0.29]))
    clc = RD.pin_clearance(src_ + V1MIN, rp, 0.80, a)
    emit("CONTROL G-JOINT-SEAT %s socket D0.62: r %.4f -> clearance %.4f -> %s" % (h, src_, clc, ctl(clc < 0.02)))
    bed = -1.0 if h[1] == "R" else 1.0       # bed face is inboard of the rod axis
    fs = plant_shift(f, h, zt, 0.10 * bed)
    x, y = axis(h)
    ri = trimesh.ray.ray_triangle.RayMeshIntersector(fs)
    ws = []
    for z in np.arange(zt - RELIEF - 0.02, zt - 0.88, -0.05):
        o = np.array([x, y + 0.10 * bed, z])
        for a_ in np.radians(np.arange(0, 360, 5)):
            d = np.array([math.cos(a_), math.sin(a_), 0.0])
            loc, _, _ = ri.intersects_location([o], [d], multiple_hits=True)
            if len(loc) >= 2:
                t = np.sort(np.linalg.norm(loc - o, axis=1)); ws.append(t[1] - t[0])
    wsc = min(ws) - V2MAX
    emit("CONTROL G-JOINT-SEAT %s socket 0.10 toward the bed: CAD wall %.4f -> d9 %.4f -> %s" % (h, min(ws), wsc, ctl(wsc < 0.45)))


# ------------------------------------------------------------------ G-CLOCK (CAD) + control
def end_yaw(m, h, z0, z1, xe, tol=0.08):
    """area-weighted azimuth (deg, folded to +-90 about +X) of the X-end faces (|n_x| > 0.95) within tol of x = Xs +- xe, Z0..Z1"""
    x, _ = axis(h)
    c = m.triangles_center; n = m.face_normals; a = m.area_faces
    k = (np.abs(n[:, 0]) > 0.95) & (c[:, 2] > z0) & (c[:, 2] < z1) & (np.abs(np.abs(c[:, 0] - x) - xe) < tol)
    nn = n[k] * np.sign(n[k][:, :1])
    v = (nn * a[k, None]).sum(0)
    return math.degrees(math.atan2(v[1], v[0])), int(k.sum())


def rotz(m, h, deg):
    x, y = axis(h)
    T = trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1], [x, y, 0])
    mm = m.copy(); mm.apply_transform(T); return mm


for h in HANDS:
    rod = body(PARTS, h, "rod"); f = body(PARTS, h, "fork")
    zt = RES[h]["d1"]["foot"]
    x, _ = axis(h)
    ya, na = end_yaw(rod, h, zt, zt + 0.10, 1.25)
    yb, nb = end_yaw(f, h, 5.0, zt, 1.30)
    yaw = abs(ya - yb)
    rv = rod.vertices[(rod.vertices[:, 2] <= zt + 0.10 + 1e-6) & (rod.vertices[:, 2] >= zt - 1e-6)]
    fv = f.vertices[(f.vertices[:, 2] <= zt + 1e-6) & (f.vertices[:, 2] >= 5.0) & (np.abs(f.vertices[:, 0] - x) <= 1.31)]
    ins = (fv[:, 0].max() - rv[:, 0].max(), rv[:, 0].min() - fv[:, 0].min())
    emit("GATE G-CLOCK %s (CAD; fixture read on the deposited pair in S4): foot X-end faces %.3f deg (%d), boss X-end faces %.3f deg "
         "(%d): yaw %.3f deg %s (<= 1.00); INFO foot X-end insets %.4f / %.4f (design (2.60 - 2.50)/2 = 0.05 each, centred)" % (
             h, ya, na, yb, nb, yaw, pf(yaw <= 1.0), ins[0], ins[1]))
    yc, _ = end_yaw(rotz(f, h, 2.0), h, 5.0, zt, 1.30)
    emit("CONTROL G-CLOCK %s fork clocked 2.0 deg: %.3f -> %s" % (h, abs(ya - yc), ctl(abs(ya - yc) > 1.0)))
    RES[h]["clock"] = yaw


# ------------------------------------------------------------------ G-WLG-BARREL
def barrel(t, h):
    out = []
    x, y = axis(h)
    for z in (8.0, 8.5, 9.0, 9.5):
        s = t.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        pl, _ = s.to_planar(to_2D=np.eye(4))
        pol = max(pl.polygons_full, key=lambda p: p.area)
        bx = pol.bounds
        out.append((z, bx[2] - bx[0], bx[3] - bx[1]))
    return out


for h in ("WR", "WL"):
    b = barrel(body(PARTS, h, "tube"), h)
    ok = all(dx <= 3.05 and dx / dy <= 1.15 for _, dx, dy in b)
    emit("GATE G-WLG-BARREL %s: %s %s (dX <= 3.05, dX/dY <= 1.15)" % (
        h, "; ".join("Z %.1f dX %.3f dY %.3f r %.3f" % (z, dx, dy, dx / dy) for z, dx, dy in b), pf(ok)))
    RES[h]["barrel"] = b
    for lab, t in (("N13 run6 %s tube" % h, body(N13B, h, "tube")), ("N14 without the R3 slab clip", body(CTL / "noclip/stl/body", h, "tube"))):
        b = barrel(t, h)
        okc = all(dx <= 3.05 and dx / dy <= 1.15 for _, dx, dy in b)
        emit("CONTROL G-WLG-BARREL %s: max dX %.3f, max dX/dY %.3f -> %s" % (lab, max(q[1] for q in b), max(q[1] / q[2] for q in b),
                                                                         ctl(not okc)))


# ------------------------------------------------------------------ G-GAP (B) exact fcl
p1f_3mf = hashlib.sha256((P1F / "fore.3mf").read_bytes()).hexdigest()
p1f_s1 = hashlib.sha256((RT / "n13/air/p1f/s1/fore.3mf").read_bytes()).hexdigest()
fore = ld(P1F / "fore-body-1.stl")
v = fore.triangles
fore = fore.submesh([np.flatnonzero((v[:, :, 0].min(1) < 200) & (v[:, :, 0].max(1) > 186) & (np.abs(v[:, :, 1]).min(1) < 20)
                                    & (np.abs(v[:, :, 1]).max(1) > 8) & (v[:, :, 2].min(1) < 20))], append=True)
emit("INFO G-GAP P1F: run1/fore.3mf %s, s1/fore.3mf %s (ruling 63a3f276: %s); crop X 186-200, |Y| 8-20, Z < 20: %d tris" % (
    p1f_3mf[:12], p1f_s1[:12], pf(p1f_3mf.startswith("63a3f276") and p1f_s1.startswith("63a3f276")), len(fore.faces)))


def bvh(m):
    b = fcl.BVHModel(); b.beginModel(len(m.vertices), len(m.faces))
    b.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int32)); b.endModel()
    return fcl.CollisionObject(b, fcl.Transform())


FO = bvh(fore)


def gap(h, ang, drop, dy, d=None):
    cs = [c for c in wheels(h, d) if c.bounds.mean(0)[0] > PIV["B"] + 2.0]
    m = trimesh.util.concatenate(cs)
    a = math.radians(ang); C = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    piv = np.array([PIV["B"], 0.0, 3.5])
    vv = (m.vertices - piv) @ C.T + piv - [0, 0, drop] + [0, dy, 0]
    mm = trimesh.Trimesh(vv, m.faces, process=False)
    r = fcl.DistanceResult(); fcl.distance(bvh(mm), FO, fcl.DistanceRequest(enable_nearest_points=True), r)
    return r.min_distance, len(cs)


for h in ("BR", "BL"):
    r = RES[h]
    vals = [gap(h, a, r["d1"]["travel"], r["dy"]) for a in SEC[h]]
    g = min(x[0] for x in vals)
    emit("GATE G-GAP %s (exact fcl, %d rear tyres, sector %.3f/%.3f, drop = travel %.3f, dy %+.3f): %.4f / %.4f -> %.4f %s (>= 4.10)" % (
        h, vals[0][1], SEC[h][0], SEC[h][1], r["d1"]["travel"], r["dy"], vals[0][0], vals[1][0], g, pf(g >= 4.10)))
    r["gap"] = g
    # control: N13 run6 (g8b run6 bogies, stroke 2.40, no dy, run6 sector)
    n13d = RT / "n13/gear/g8b" / {"BR": "b0", "BL": "bB"}[h]
    gc = min(gap(h, a, 2.40, 0.0, n13d)[0] for a in RUN6[h])
    emit("CONTROL G-GAP N13 run6 %s (stroke 2.40, no dy, run6 sector): %.4f -> %s" % (h, gc, ctl(gc < 4.10)))


# ------------------------------------------------------------------ C1-MATCH
EYE = dict(W=(169.975, 3.50), B=(186.355, 3.50)); R0 = 1.38
DRB = dict(WR=0.0, WL=0.0, BR=0.0, BL=0.020)


def c1pts(m, h, seed, yc, zt, zone, n=150000):
    """surface samples + vertices outside the eye bore and the approved boss zone. zone 'r15': Z > 5.0 within 1.5 of (Xs, yc)
    (ruling §5 text); zone 'ruled': the R2.2/A3 boss prism (Z > 5.0, |x - Xs| <= 1.30, full paddle Y) plus everything above the
    boss top Z > zt (the ruled link cut)"""
    p, fi = trimesh.sample.sample_surface(m, n, seed=seed)
    nn = m.face_normals[fi]
    p = np.vstack([p, m.vertices]); nn = np.vstack([nn, m.vertex_normals])
    ex, ez = EYE[h[0]]
    x, _ = axis(h)
    bore = np.hypot(p[:, 0] - ex, p[:, 2] - ez) <= R0 + DRB[h] + 0.005
    if zone == "r15":
        boss = (p[:, 2] > 5.0) & (np.hypot(p[:, 0] - x, p[:, 1] - yc) <= 1.5)
    elif zone == "m2":                         # amend1 M2: ruled A3 boss prism X Xs +-1.30, full paddle Y, Z 5.0..foot top, grown 0.005
        # + the ruled cut above the land tops (R2.2/A3 'everything above the lands, links too'), grown 0.005: the N12 lower above Z zt
        # does not exist on the N14 fork by ruling; the M2-accepted 3e-6..1.3e-5 were read with this cut excluded (disclosed)
        boss = ((p[:, 2] >= 5.0 - 0.005) & (p[:, 2] <= zt + 0.005) & (np.abs(p[:, 0] - x) <= 1.30 + 0.005)) | (p[:, 2] >= zt - 0.005)
    else:
        boss = ((p[:, 2] >= 5.0 - 1e-3) & (np.abs(p[:, 0] - x) <= 1.30 + 1e-3)) | (p[:, 2] > zt - 1e-3)
    k = ~bore & ~boss
    return p[k], nn[k]


def dmax(pts, mesh):
    d = trimesh.proximity.closest_point(mesh, pts)[1]
    return float(d.max()), pts[int(np.argmax(d))]


for h in HANDS:
    f = body(PARTS, h, "fork"); dy = RES[h]["dy"]; zt = RES[h]["d1"]["foot"]
    f0 = f.copy(); f0.apply_translation([0, -dy, 0])
    ref = ld(E1B / ("%s-leg-lower__fixed__alloy.stl" % h))
    yc = axis(h)[1] - dy                       # rod axis in the dy-removed (N12) frame
    for zone, lab in (("m2", "amend1 M2 zone: A3 boss prism Xs +-1.30, full paddle Y, Z 5.0..%.3f, + ruled cut above the lands, grown 0.005" % zt),
                      ("ruled", "pre-amend S1 zone: boss prism + link cut above the boss top %.3f (superseded by M2)" % zt)):
        pf_, nf_ = c1pts(f0, h, 1, yc, zt, zone)
        pr_, nr_ = c1pts(ref, h, 2, yc, zt, zone)
        (a, pa), (b, pb_) = dmax(pf_, ref), dmax(pr_, f0)
        tag = "GATE" if zone == "m2" else "INFO"
        emit(tag + " C1-MATCH %s [%s] fork (dy %+.3f removed) vs N12 lower outside bore r <= %.3f: %.3e / %.3e %s (<= 1e-4); worst at "
             "%s / %s" % (h, lab, dy, R0 + DRB[h] + 0.005, a, b, pf(max(a, b) <= 1e-4), np.round(pa, 3).tolist(), np.round(pb_, 3).tolist()))
        RES[h]["c1_" + zone] = max(a, b)
        if zone == "m2":
            c = dmax(pf_ + [0.05, 0, 0], ref)[0]
            emit("CONTROL C1-MATCH %s 0.05 shift: %.3e -> %s" % (h, c, ctl(c > 1e-4)))
            i0 = int(np.argmin(pf_[:, 2] + 10 * (np.abs(nf_[:, 0]) < 0.9)))
            sel = np.linalg.norm(pf_ - pf_[i0], axis=1) <= 0.30
            pb = pf_.copy(); pb[sel] += 0.03 * nf_[sel]
            cb = dmax(pb, ref)[0]
            emit("CONTROL C1-MATCH %s 0.03 side-face bump (%d pts at %s): %.3e -> %s" % (h, int(sel.sum()), np.round(pf_[i0], 2).tolist(),
                                                                                       cb, ctl(cb > 1e-4)))
            # M2 control: 0.03 bump on the paddle face (|n_y| > 0.9) 0.05 outside the prism (x = Xs + 1.35..1.39), Z 5.3..5.7
            x_, _ = axis(h)
            dx = pf_[:, 0] - x_
            selm = (np.abs(nf_[:, 1]) > 0.9) & (dx >= 1.35) & (dx <= 1.39) & (pf_[:, 2] >= 5.3) & (pf_[:, 2] <= 5.7)
            pm = pf_.copy(); pm[selm] += 0.03 * nf_[selm]
            cm = dmax(pm, ref)[0] if selm.any() else 0.0
            emit("CONTROL C1-MATCH %s M2 0.03 paddle-face bump 0.05 outside the prism (%d pts): %.3e -> %s" % (h, int(selm.sum()), cm,
                                                                                                         ctl(cm > 1e-4)))

(S1 / "gate-lines-s1.txt").write_text("\n".join(L) + "\n")
(S1 / "s1-gates.json").write_text(json.dumps(RES, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
import re
nf = sum(1 for s in L if s.startswith("GATE") and re.search(r"\bFAIL\b", s))
nb = sum(1 for s in L if "NEGATIVE CONTROL BROKEN" in s)
emit("SUMMARY gate lines with FAIL: %d; broken controls: %d" % (nf, nb))
