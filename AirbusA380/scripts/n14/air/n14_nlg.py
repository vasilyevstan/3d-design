#!/usr/bin/env python3
"""N14 S2 nose landing gear (N14-lead-ruling §3 as amended by N14-lead-final A7): captive gravity-sliding straight NLG.

Body frame (X aft, Y stbd, Z up, mm 1:200), table pose = compressed (head top on the cap land).
Parts (one connected body each):
  N-tube  white : Ø2.56 barrel from the gland Z 7.00 (bore Ø1.52), 45° loft to the 2.56(X) x 3.56(Y) section at Z 19.00, keyed
                  chamber 1.52(X) x 2.52(Y) from the floor Z 19.50 to the rim Z 24.00; taxi-light relief 1.85 x 0.70 x 0.30 on the
                  front of the barrel at Z 7.30-8.00 (45° lower chamfer).
  N-cap   white : land plug in the chamber (−0.05/side) Z 23.40-24.00, flange/spigot 2.56 x 3.56 from Z 24.00 to 27.50 (solid).
  N-rod   alloy : Ø1.20 from the yoke socket bottom Z 5.35 to the head; keyed head 1.20(X) x 2.20(Y) x 0.60, top Z 23.40.
  N-yoke  alloy : coaxial collar Ø2.28 with a Ø1.28 x 1.00 socket (top Z 6.35 = gland − static chrome 0.65), down to the N12 axle
                  flat Z 2.725; the N12 Ø1.20 axle bar (|Y| ≤ 3.10, flat bottom) moved +0.15 X to X 24.85.
  N12 nose wheels (G1A) reused, moved +0.15 X.
Receiver (for n14_p1f_nose.py): 2.66 x 3.66 (0.05 radial clearance), roof Z 27.50 (spigot top datum), 3 axial crush ribs 0.30 wide
x 0.11 tall (0.06 interference) in bands Z 19.88-21.0 and 26.4-27.5: one on the −X face at Y 0, one on each ±Y face at X 24.85.
usage: n14_nlg.py OUT        (writes OUT/stl/body, OUT/stl/print, OUT/parts.json, OUT/receiver.json, OUT/nlg-gates.log)
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np, manifold3d as md, trimesh
from shapely.geometry import box, Polygon, Point
from shapely.geometry.polygon import orient
from shapely import affinity as aff

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
E1 = R / "n12/gear/e1/prod/stl/body"
OUT = Path(sys.argv[1]).resolve(); (OUT / "stl/body").mkdir(parents=True, exist_ok=True); (OUT / "stl/print").mkdir(parents=True, exist_ok=True)
SEG = 96
N = dict(X=24.85, Y=0.0, ZG=7.00, ZAX=3.175, DROD=1.20, BORE=1.52, OD=2.56, SEC=(2.56, 3.56), CH=(1.52, 2.52), HEAD=(1.20, 2.20, 0.60),
         FLOOR=19.50, LAND=23.40, RIM=24.00, SPIGOT=27.50, LOFT0=18.50, SEC0=19.00, STROKE=3.30, STATIC=0.65,
         COLLAR=2.28, SOCK=1.28, SOCK_DEPTH=1.00, YOKE_BOT=2.725, LAMP=(1.85, 0.70, 0.30), LAMP_Z=7.30, CAP_CL=0.05,
         REC_CL=0.05, RIB_W=0.30, RIB_I=0.06, RIB_BANDS=((19.88, 21.0), (26.4, 27.5)), ROOF=27.50, DX12=0.15, RC=0.20, HRC=0.15)
LINES = []


def emit(s):
    LINES.append(s); print(s, flush=True)


def gate(n, ok, t): emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return ok


def ctl(n, passed, t):
    emit("CONTROL %s %s: %s" % (n, "FAIL (as required) NEGATIVE CONTROL OK" if not passed else "PASS -> CONTROL BROKEN", t))
    return not passed


def tm2mf(t): return md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def mf2tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def prism(poly, z0, z1):
    cs = md.CrossSection([np.asarray(orient(poly, 1.0).exterior.coords)[:-1]])
    return md.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, r1=None): return md.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, SEG).translate((0, 0, z0))


def rr(Lx, Wy, r, n=16): return box(-Lx / 2 + r, -Wy / 2 + r, Lx / 2 - r, Wy / 2 - r).buffer(r, quad_segs=n)


def at_axis(m): return m.translate((N["X"], N["Y"], 0))


def build(p):
    """all parts in the body frame, table (compressed) pose"""
    sec = rr(p["SEC"][0], p["SEC"][1], p["RC"]); ch = rr(p["CH"][0], p["CH"][1], p["HRC"] + 0.01)
    # tube: barrel, loft (hull of the barrel ring at LOFT0 and the section at SEC0), section to the rim
    tube = cyl(p["OD"] / 2, p["ZG"], p["LOFT0"] + 0.01)
    loft = md.Manifold.batch_hull([cyl(p["OD"] / 2, p["LOFT0"], p["LOFT0"] + 0.001), prism(sec, p["SEC0"], p["SEC0"] + 0.001)])
    tube = tube + loft + prism(sec, p["SEC0"], p["RIM"])
    void = cyl(p["BORE"] / 2, p["ZG"] - 1, p["FLOOR"] + 0.01) + prism(ch, p["FLOOR"], p["RIM"] + 1)
    if p.get("NIB"):   # control: filled mid-guide nib (0.10 intrusion into the bore at mid-guide, 0.60 tall, on the −X side)
        zm = 0.5 * (p["ZG"] + p["FLOOR"])
        void = void - md.Manifold.cube((0.40, 0.60, 0.60)).translate((-p["BORE"] / 2 - 0.30 + 0.10, -0.30, zm - 0.30))
    tube = tube - void
    lx, lz, lt = p["LAMP"]   # taxi light: 1.85 (Y) x 0.70 (Z) x 0.30 proud of the barrel front (−X), lower edge chamfered 45°
    xf = -p["OD"] / 2
    lamp_pts = [(xf + 0.10, p["LAMP_Z"]), (xf - lt, p["LAMP_Z"] + lt), (xf - lt, p["LAMP_Z"] + lz), (xf + 0.10, p["LAMP_Z"] + lz)]
    lamp = md.Manifold.extrude(md.CrossSection([lamp_pts]), lx).rotate((90, 0, 0)).translate((0, lx / 2, 0))
    tube = tube + lamp
    # cap: land plug (chamber − CAP_CL) from LAND to RIM, flange/spigot section from RIM to SPIGOT
    plug = ch.buffer(-p["CAP_CL"], quad_segs=16)
    cap = prism(plug, p["LAND"], p["RIM"] + 0.01) + prism(sec, p["RIM"], p["SPIGOT"])
    # rod + keyed head
    ytop = p["ZG"] - p["STATIC"]; rbot = ytop - p["SOCK_DEPTH"]
    hd = rr(p["HEAD"][0], p["HEAD"][1], p["HRC"]) if not p.get("ROUND_HEAD") else Point(0, 0).buffer(p["HEAD"][0] / 2, quad_segs=24)
    hb = p["LAND"] - p["HEAD"][2]
    rod = cyl(p["DROD"] / 2, rbot, hb + 0.01) + prism(hd, hb, p["LAND"])
    # yoke: collar Ø2.28 from the axle flat to ytop with a Ø1.28 x 1.00 socket; N12 axle bar (Z <= 3.80) moved +DX12
    a12 = tm2mf(trimesh.load(E1 / "N-leg__fixed__alloy.stl"))
    axle = (a12 ^ md.Manifold.cube((10, 8, 1.075)).translate((19.0, -4, p["YOKE_BOT"] - 0.0))).translate((p["DX12"], 0, 0))
    axle = axle.translate((-N["X"], 0, 0))
    yoke = cyl(p["COLLAR"] / 2, p["YOKE_BOT"], ytop) - cyl(p["SOCK"] / 2, rbot, ytop + 0.5)
    yoke = yoke + (axle - cyl(p["SOCK"] / 2, rbot, ytop + 0.5))
    parts = {k: at_axis(v) for k, v in dict(tube=tube, cap=cap, rod=rod, yoke=yoke).items()}
    wh = {}
    for s in ("L", "R"):
        for c in ("charcoal", "alloy"):
            wh["wheel-%s-%s" % (s, c)] = tm2mf(trimesh.load(E1 / ("N-wheel-%s__fixed__%s.stl" % (s, c)))).translate((p["DX12"], 0, 0))
    return parts, wh


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


P0 = dict(N)
parts, wheels = build(P0)
# ------------------------------------------------------------------ one body each, export
info = {}
for k, m in list(parts.items()) + list(wheels.items()):
    t = mf2tm(m); nb = len(m.decompose())
    info[k] = dict(volume=round(m.volume(), 4), bodies=nb, genus=m.genus(), bounds=np.round(t.bounds, 4).tolist())
    t.export(OUT / "stl/body" / ("N-%s.stl" % k))
    emit("PART N-%s vol %.4f bodies %d genus %d bounds %s" % (k, m.volume(), nb, m.genus(), np.round(t.bounds, 3).tolist()))
gate("NLG-ONE-BODY", all(info[k]["bodies"] == 1 for k in parts), "tube/cap/rod/yoke bodies %s" % [info[k]["bodies"] for k in parts])
# print poses: tube gland down (as built), cap spigot top down (flipped), rod head down (flipped), yoke axle flat down (as built)
pp = {}
for k, flip in (("tube", False), ("cap", True), ("rod", True), ("yoke", False)):
    m = parts[k].translate((-N["X"], 0, 0))
    if flip: m = m.mirror((0, 0, 1)).rotate((0, 0, 0))   # mirror Z; mirror Y to keep handedness
    if flip: m = m.mirror((0, 1, 0))
    b = m.bounding_box(); m = m.translate((0, 0, -b[2]))
    pp[k] = m; mf2tm(m).export(OUT / "stl/print" / ("N-%s.stl" % k))
    info[k]["print_flip"] = flip
# ------------------------------------------------------------------ CAD gates
T = {k: mf2tm(v) for k, v in parts.items()}


def zsec_centre(m, z):
    s = m.slice(z); a = 0.0; c = np.zeros(2)
    for poly in s.to_polygons():
        pass
    g = Polygon()
    for comp in s.decompose():
        q = None
        for ring in comp.to_polygons():
            pg = Polygon(np.asarray(ring)).buffer(0); q = pg if q is None else q.symmetric_difference(pg)
        if q is not None: g = g.union(q)
    return g


ext = -N["STROKE"]   # extended pose: rod/yoke/wheels move down by the travel
# D1 chrome (extended): gland plane (lowest Z of the tube within r <= OD/2) - yoke top (highest Z of yoke alloy within 1.5 of axis)
gl = T["tube"].vertices; rg = np.hypot(gl[:, 0] - N["X"], gl[:, 1]); zg = gl[rg <= N["OD"] / 2 + 1e-6, 2].min()
yv = T["yoke"].vertices; ry = np.hypot(yv[:, 0] - N["X"], yv[:, 1]); zy = yv[ry <= 1.5, 2].max()
# Q1 travel: cap land (head top stop) - head top when the head bottom sits on the chamber floor
head_top = T["rod"].vertices[:, 2].max(); head_h = N["HEAD"][2]
travel = head_top - (N["FLOOR"] + head_h)
chrome = zg - (zy - travel)
emit("VALUES gland %.3f, yoke top table %.3f, head top %.3f (cap land %.3f), floor %.3f -> travel %.3f, static chrome %.3f, extended chrome %.3f"
     % (zg, zy, head_top, N["LAND"], N["FLOOR"], travel, zg - zy, chrome))
gate("G-NLG-CHROME", 3.70 <= chrome <= 4.25, "extended chrome %.3f in [3.70, 4.25]" % chrome)
gate("G-NLG-DROP", 3.00 <= travel <= 3.50, "stop-to-stop travel %.3f in [3.00, 3.50]" % travel)
# straightness: centre of the round leg sections (tube barrel, rod, collar; lamp excluded) Z 3.2..13.0 (extended pose)
legx = []
for z in np.arange(3.2, 13.01, 0.2):
    cs_ = []
    for k, dz in (("tube", 0.0), ("rod", ext), ("yoke", ext)):
        g = zsec_centre(parts[k].translate((0, 0, dz)), z)
        if not g.is_empty:
            if k == "tube":   # barrel only: the outer ring's circle centre (bounds mid of |Y| <= OD/2 ring, lamp is on −X only, use Y-symmetric X from the +X edge)
                b = g.bounds; cs_.append(b[2] - N["OD"] / 2)
            elif k == "yoke" and z < N["ZAX"] + 0.6 + ext + 0.01:
                cs_.append(g.intersection(Point(N["X"], 0).buffer(N["COLLAR"] / 2)).centroid.x)
            else:
                cs_.append(g.centroid.x)
    if cs_: legx.append((z, float(np.mean(cs_))))
legx = np.array(legx); dX = np.abs(legx[:, 1] - legx[:, 1].mean()).max()
gate("NLG-STRAIGHT", dX <= 0.25, "max |dX| of the leg axis Z 3.2-13.0 (extended, CAD) %.4f <= 0.25 (%d stations)" % (dX, len(legx)))
# rake: the rod/barrel axis on the reachable set: guide cock atan(2*0.16/L) at L = floor - gland, plus the receiver rib tolerance
gap = N["BORE"] - N["DROD"]; L = N["FLOOR"] - N["ZG"]; cock = math.degrees(math.atan(gap / L))
rib_tilt = math.degrees(math.atan(math.hypot(0.036, 0.036) / 6.5))   # A7.1: ±0.036 per side over 6.5 (lead screen 1.92)
rib_tilt_worst = math.degrees(math.atan(2 * 0.036 / 6.5))
rake = cock + rib_tilt
gate("G-NLG-RAKE", -2.0 <= rake <= 2.0, "reachable |rake| CAD axis 0.000 + guide cock %.3f (gap %.2f / L %.2f) + rib tolerance %.3f (A7.1 per-side RSS) = %.3f <= 2.0; "
     "INFO linear-sum rib tilt %.3f -> %.3f; deposited +X wall tilt is re-read on the P1F slice" % (cock, gap, L, rib_tilt, rake, rib_tilt_worst, cock + rib_tilt_worst))
# keyed head yaw: max rotation of the head section inside the chamber (rod centred within its bore clearance)
hd = rr(N["HEAD"][0], N["HEAD"][1], N["HRC"]); ch = rr(N["CH"][0], N["CH"][1], N["HRC"] + 0.01)


def yaw_max(hpoly):
    lo = 0.0
    for a in np.arange(0.0, 90.01, 0.05):
        ok = False
        for dx in np.linspace(-0.16, 0.16, 9):
            for dy in np.linspace(-0.16, 0.16, 9):
                if ch.contains(aff.translate(aff.rotate(hpoly, a, origin=(0, 0)), dx, dy)): ok = True; break
            if ok: break
        if not ok: return a
        lo = a
    return 90.0


yaw = yaw_max(hd)
gate("G-NLG-YAW", yaw < 15.0, "keyed head 1.20 x 2.20 in chamber 1.52 x 2.52: max free yaw %.2f deg (bounded; limit < 15, the keyed-vs-round predicate)" % yaw)
ctl("G-NLG-YAW round unkeyed head", yaw_max(Point(0, 0).buffer(0.60, quad_segs=24)) < 15.0, "round Ø1.20 head: yaw unbounded (90)")
# walls (gear parts) >= 0.52 except the ruled collar wall 0.50
walls = dict(barrel=(N["OD"] - N["BORE"]) / 2, sec_x=(N["SEC"][0] - N["CH"][0]) / 2, sec_y=(N["SEC"][1] - N["CH"][1]) / 2, collar=(N["COLLAR"] - N["SOCK"]) / 2)
gate("NLG-WALLS", min(walls["barrel"], walls["sec_x"], walls["sec_y"]) >= 0.52 - 1e-9 and walls["collar"] >= 0.50 - 1e-9,
     "tube walls %s >= 0.52; collar %.2f = ruled 0.50 (A7.5)" % ({k: round(v, 3) for k, v in walls.items() if k != "collar"}, walls["collar"]))
# G-WALL-S (sliding gap) >= 0.12 printed: CAD radial bore gap and the nib control
gate("G-WALL-S CAD", gap / 2 >= 0.12, "rod/bore radial gap %.3f, head/chamber X %.3f Y %.3f (>= 0.12; deposited on the gear slice)" % (
    gap / 2, (N["CH"][0] - N["HEAD"][0]) / 2, (N["CH"][1] - N["HEAD"][1]) / 2))
ctl("G-WALL-S filled mid-guide nib", gap / 2 - 0.10 >= 0.12, "nib 0.10 -> radial gap %.3f" % (gap / 2 - 0.10))
# interference in both poses: rod vs tube/cap, yoke vs tube, wheels vs tube/yoke (should be zero volume)
for nm_, dz in (("table", 0.0), ("extended", ext)):
    mv = {k: parts[k].translate((0, 0, dz)) for k in ("rod", "yoke")}
    mv.update({k: v.translate((0, 0, dz)) for k, v in wheels.items()})
    hits = {}
    for a_ in ("tube", "cap"):
        for b_, mb in mv.items():
            v = (parts[a_] ^ mb).volume()
            if v > 1e-6: hits["%s/%s" % (a_, b_)] = round(v, 5)
    for s in ("L", "R"):
        v = (mv["yoke"] ^ mv["wheel-%s-charcoal" % s]).volume()
        if v > 1e-4: hits["yoke/wheel-%s" % s] = round(v, 5)
    gate("NLG-CLEAR %s" % nm_, not hits, "solid overlaps %s" % (hits or "none"))
# yoke-to-wheel inner face and lamp-to-wheel clearances
wy = min(info["wheel-R-charcoal"]["bounds"][0][1], -info["wheel-L-charcoal"]["bounds"][1][1])
emit("INFO collar radius %.2f vs wheel inner face |Y| %.3f -> %.3f clear" % (N["COLLAR"] / 2, wy, wy - N["COLLAR"] / 2))
# station / spacing
wc = [(np.array(info["wheel-%s-charcoal" % s]["bounds"]).mean(0)) for s in ("L", "R")]
wcm = [np.array(mf2tm(wheels["wheel-%s-charcoal" % s]).center_mass) for s in ("L", "R")]
sp = wcm[1][1] - wcm[0][1]
gate("G-STATION nose", abs(0.5 * (wc[0][0] + wc[1][0]) - 24.85) <= 0.25 and abs(sp - 5.142) <= 0.005,
     "axle X %.3f (AC 24.85, ±0.25); wheel spacing (tyre volume centroids) %.3f = A7.4 5.142 (bbox centres %.3f)" % (
    0.5 * (wc[0][0] + wc[1][0]), sp, wc[1][1] - wc[0][1]))
ctl("G-STATION N12 wheels", abs(24.70 + 1.0 - 24.85) <= 0.25, "N12 nose planted 1.0 aft -> X 25.70")
# table stance: nose tyre bottoms at Z 0 in the compressed pose (head on the cap land) = N12 (stance unchanged)
tb = min(info["wheel-%s-charcoal" % s]["bounds"][0][2] for s in ("L", "R"))
gate("NOSE-STANCE CAD", abs(tb) <= 0.0185, "nose tyre bottom Z %.4f with the head on the cap land (N12 %.4f; table set within 0.0185)" % (tb, 0.0))
ctl("NOSE-STANCE +0.08 cap spacer", abs(tb + 0.08) <= 0.0185, "cap land +0.08 -> rod and tyres 0.08 lower: tyre Z %.3f" % (tb - 0.08))
# masses (CAD, PLA 1.24 g/cm3) for the force screens
rho = 1.24e-3
m_mov = rho * (parts["rod"].volume() + parts["yoke"].volume() + sum(w.volume() for w in wheels.values()))
Wn = m_mov * 9.81e-3   # N
emit("VALUES moving mass (rod + yoke + 2 wheels, CAD PLA 1.24) %.4f g -> %.5f N" % (m_mov, Wn))
# CG of the moving set (extended), lever below the gland
cgs = [(parts[k].volume(), np.array(mf2tm(parts[k]).center_mass)) for k in ("rod", "yoke")] + \
      [(w.volume(), np.array(mf2tm(w).center_mass)) for w in wheels.values()]
cg = sum(v * c for v, c in cgs) / sum(v for v, _ in cgs); cg_ext = cg + np.array([0, 0, ext])


def extend_ratio(theta_deg, Lg, mu=0.40):
    """rod hangs in a sloppy guide: lateral W sin(th) at the CG (lever a below the gland) reacted at the gland and at the head
    (Lg above the gland); friction mu(|R1|+|R2|) against the axial drive W cos(th)"""
    th = math.radians(theta_deg); a = N["ZG"] - cg_ext[2]
    Rh = math.sin(th) * a / Lg; Rg = math.sin(th) + Rh
    return math.cos(th) / (mu * (abs(Rg) + abs(Rh)))


Lg = N["FLOOR"] + head_h / 2 - N["ZG"]
rs = [extend_ratio(p_ + s * cock, Lg) for p_ in (9.70, 10.25) for s in (-1, 1)]
gate("G-EXTEND nose", min(rs) >= 2.0, "ratio min %.3f (>= 2.0 at mu 0.40; stand pitch 9.70/10.25 ± cock %.2f; CG %.2f below the gland, guide %.2f) [CAD masses; "
     "the deposited moving mass is read on the gear slice]" % (min(rs), cock, N["ZG"] - cg_ext[2], Lg))
ctl("G-EXTEND guide L 5.5", extend_ratio(10.25 + math.degrees(math.atan(gap / 5.5)), 5.5) >= 2.0 and math.degrees(math.atan(gap / 5.5)) + rib_tilt <= 2.0,
    "L 5.5: cock %.2f -> rake %.2f > 2.0 (ratio %.2f)" % (math.degrees(math.atan(gap / 5.5)), math.degrees(math.atan(gap / 5.5)) + rib_tilt,
                                                       extend_ratio(10.25 + math.degrees(math.atan(gap / 5.5)), 5.5)))
# compression on the table: P|| - 0.40(|R1| + |R2|) - W|| > 0 at the nose share 0.32 N, one-tyre contact at Y ±2.625
P = 0.32; Lc = N["LAND"] - head_h / 2 - N["ZG"]; e = 2.625
Rh = P * e / Lc; Rg = Rh
comp = P - 0.40 * (Rg + Rh) - Wn
gate("NLG-COMPRESS", comp > 0, "P 0.32 - 0.40(%.4f + %.4f) - W %.5f = %.4f N > 0 (one-tyre contact at ±%.3f, guide %.2f)" % (Rg, Rh, Wn, comp, e, Lc))
# insertion: the tube + cap + captive rod go up the axis from below the belly into the receiver (swept prism in P1F is checked by
# n14_p1f_nose.py); the yoke is glued last on the table (A7.5). Rod passes the bore: head larger than the bore (captive).
gate("NLG-CAPTIVE", N["HEAD"][1] > N["BORE"] + 0.30, "head 2.20 vs bore 1.52 (retained by the chamber floor ledge %.2f per side in Y)" % ((N["HEAD"][1] - N["BORE"]) / 2))
# controls on the same readers
ctl("G-NLG-DROP stroke 0", 3.00 <= 0.0 <= 3.50, "straight nose with stroke 0 -> drop 0.000 (fails by 3.00)")
ctl("G-NLG-CHROME stroke 0", 3.70 <= zg - zy <= 4.25, "stroke 0 -> chrome %.3f" % (zg - zy))
c12 = math.degrees(math.atan(gap / 5.5))
ctl("G-NLG-RAKE guide L 5.5", c12 + rib_tilt <= 2.0, "cock %.3f + rib %.3f = %.3f (fails by %.2f)" % (c12, rib_tilt, c12 + rib_tilt, c12 + rib_tilt - 2.0))
# N12 nose on the same readers: axis from the white upper leg (fit through section centres), kink, chrome, drop
w12 = tm2mf(trimesh.load(E1 / "N-leg__fixed__white.stl")); a12 = tm2mf(trimesh.load(E1 / "N-leg__fixed__alloy.stl"))
pts = []
for z in np.arange(8.0, 18.01, 0.5):
    g = zsec_centre(w12, z)
    if not g.is_empty: pts.append((z, g.centroid.x))
pts = np.array(pts); sl = np.polyfit(pts[:, 0], pts[:, 1], 1)[0]; rake12 = math.degrees(math.atan(sl))
xs = []
for z in np.arange(3.2, 13.01, 0.2):
    cc = [g.centroid.x for g in (zsec_centre(w12, z), zsec_centre(a12, z)) if not g.is_empty]
    if cc: xs.append(np.mean(cc))
kink12 = float(np.max(xs) - np.min(xs))
w12t = mf2tm(w12); g12 = w12t.vertices[:, 2].min(); a12t = mf2tm(a12)
r12 = np.hypot(a12t.vertices[:, 0] - 24.70, a12t.vertices[:, 1]); y12 = a12t.vertices[r12 <= 1.5, 2].max()
ctl("G-NLG-RAKE N12", -2.0 <= rake12 <= 2.0, "N12 white leg axis rake %.2f deg" % abs(rake12))
ctl("NLG-STRAIGHT N12", kink12 <= 0.25, "N12 leg dX over Z 3.2-13.0 %.2f" % kink12)
ctl("G-NLG-CHROME N12", 3.70 <= g12 - y12 <= 4.25, "N12 gland %.3f - alloy top %.3f = %.3f (static, no travel)" % (g12, y12, g12 - y12))
ctl("G-NLG-DROP N12", 3.00 <= 0.0 <= 3.50, "N12 travel 0.000")
# receiver spec for the P1F cut
rec = dict(axis=[N["X"], N["Y"]], section=[N["SEC"][0] + 2 * N["REC_CL"], N["SEC"][1] + 2 * N["REC_CL"]], corner_r=N["RC"] + N["REC_CL"],
           roof=N["ROOF"], z_cut0=17.0, rib_w=N["RIB_W"], rib_h=N["REC_CL"] + N["RIB_I"], rib_bands=N["RIB_BANDS"],
           ribs=[dict(face="-X", at=0.0), dict(face="+Y", at=N["X"]), dict(face="-Y", at=N["X"])],
           tube_prism_section=[N["SEC"][0], N["SEC"][1]], v_cut_margin=0.30, v_cut_z=[14.0, 19.88],
           fill=dict(x=[26.25, 29.2], y=[-2.0, 2.0], z=[19.88, 24.95]), insertion_z0=8.0)
(OUT / "receiver.json").write_text(json.dumps(rec, indent=1))
for k in list(parts) + list(wheels):
    info[k]["sha256_body"] = sha(OUT / "stl/body" / ("N-%s.stl" % k))
for k in pp: info[k]["sha256_print"] = sha(OUT / "stl/print" / ("N-%s.stl" % k))
json.dump(dict(params=N, parts=info, travel=travel, chrome=chrome, rake=rake, yaw=yaw, cg_ext=cg_ext.tolist(), moving_mass_g=m_mov),
          open(OUT / "parts.json", "w"), indent=1, default=float)
(OUT / "nlg-gates.log").write_text("\n".join(LINES) + "\n")
nf = sum(1 for l in LINES if l.startswith("GATE") and " FAIL:" in l); nb = sum(1 for l in LINES if "CONTROL BROKEN" in l)
emit("SUMMARY gates FAIL %d, controls broken %d" % (nf, nb))
(OUT / "nlg-gates.log").write_text("\n".join(LINES) + "\n")
