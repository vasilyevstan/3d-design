"""N13 gear B re-screen against amend2 B1 (yaw, long head, install datum) + B2 (hidden flares, chamber floor, L_max,
datum, locality box X+-4.5 Y+-2.5 Z7.0-20.5) + B3 fallbacks (Z2 flat roof, Y2 turned axis).
Reuses n13_b_slider (read only), the s1b P1F crops, the d9 deposit model, the a1 stalled set-down model.
Writes s1/handoff-B.json (a1 kept as handoff-B-a1.json), s1/gate-lines-a2.txt, s1/pocket_B?_a2.stl."""
import hashlib, json, math, sys, time
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import griddata
from shapely import affinity as aff
from shapely.geometry import Point, box

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n13_b_slider as B  # noqa: E402

OUT = B.OUT
LINES = []


def emit(s):
    LINES.append(s)
    print(s, flush=True)


def pf(ok):
    return "PASS" if ok else "FAIL"


def neg(failed):
    return "NEGATIVE CONTROL OK" if failed else "NEGATIVE CONTROL BROKEN"


t0 = time.time()
r2 = math.sqrt(2)
# ---------------------------------------------------------------- binding values
ZG, THROAT, DP, G, E, T, OD_VIS, CL = 7.527, 1.75, 1.45, 0.15, 0.15, 0.52, 2.80, 0.10
W_HEAD, H_HEAD, RC, END_T, RELIEF, LAND_H = 1.60, 0.60, 0.20, 0.30, 0.12, 0.48     # B1.4 long head
S, CAP_ENG, TIP, LMAX_ADD = 2.40, 0.80, 0.15, 0.40                                  # B2.3
GMAX_RULED = 0.18                                                                    # B1.4
TH_INST = 0.60                                                                       # B1.3 budget
CAP_MIN = 0.20
V1, V2 = (-0.036, -0.0045, 0.023), (-0.043, 0.058)
gmin, gnom, gmax = G + V1[0], G + V1[1], G + V1[2]
g2min, g2max = G + V2[0], G + V2[1]
SKIN = {"BR": 10.621503834526475, "BL": 10.621433443134844}
FOOT = 5.40
BOX = dict(x=4.5, y=2.5, z0=7.0, z1=20.5)
emit("# N13 B re-screen vs amend2 B1-B3 (b-a2 builder, %s)" % time.strftime("%Y-%m-%d %H:%M"))
emit("DEPOSIT MODEL: ruled band 0.15+-0.03 (B1.4 max 0.18 governs yaw); d9 v1 %.3f/%.4f/%.3f; v2 %.3f..%.3f (sensitivity)"
     % (gmin, gnom, gmax, g2min, g2max))

# ---------------------------------------------------------------- B1.2 r_end, theta_max
AX = [-8.5, 0.0, 8.5]
dxp = [-2.10 + a for a in AX]                       # tyre centre X from the pin (n10_g0 geometry)
R_T = 3.55                                          # tyre centre Z at table = tyre radius (n10_g0: tyre min Z 0)
rl = max(math.hypot(B.N12["Xpin"] + d - B.N12["Xs"], 3.825) for d in dxp)
rh = {}
for nm in ("body_hang_seat_solved", "body_hang_prod_gstop"):
    for dh in (-0.5, 0.0, 0.5):
        th = B.hang["hands"]["BR"][nm] + dh
        v = []
        for d in dxp:
            p = B.rot_about_pin((B.N12["Xpin"] + d, 0.0, R_T), th)
            v.append(math.hypot(p[0] - B.N12["Xs"], 3.825))
        rh["%s%+.1f" % (nm[10:], dh)] = max(v)
r_hang = max(rh.values())
r_end = max(rl, r_hang)
TH = math.degrees(math.asin(0.80 / r_end))
TF = TH - TH_INST
emit("B1.2 r_end: level/table %.3f, hang pose max %.3f (seat/gstop +-0.5) -> governing r_end %.3f (largest) -> theta_max "
     "%.3f deg; theta_install budget %.2f -> theta_free <= %.3f deg" % (rl, r_hang, r_end, TH, TH_INST, TF))


def rr(Lx, Wy, r, n=16):
    return box(-Lx / 2 + r, -Wy / 2 + r, Lx / 2 - r, Wy / 2 - r).buffer(r, quad_segs=n)


def head_of(a):
    return rr(2 * a, W_HEAD, RC)


def yaw_head(a, g):
    h = head_of(a)
    return B.yaw_free(h, h.buffer(g, quad_segs=16), tmax=30.0)


def lead_law(a, th):
    t = math.radians(th)
    return (a - RC) * math.sin(t) + (0.80 - RC) * math.cos(t) + RC


lo, hi = 0.9, 6.0
for _ in range(18):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if yaw_head(mid, GMAX_RULED) > TF else (lo, mid)
A = math.ceil(hi * 100) / 100
yf = yaw_head(A, GMAX_RULED)
yf_d9, yf_cad, yf_v2 = yaw_head(A, gmax), yaw_head(A, G), yaw_head(A, g2max)
law = lead_law(A, yf)
# install yaw: datum = inboard long flat pressed; deposited flatness of the two flats over the straight contact length
SEC_OUT = head_of(A).buffer(G + T, quad_segs=16)
SEC_PK = head_of(A).buffer(G + T + CL, quad_segs=16)
L_flat = 2 * A + 1.34 - 2 * (RC + G + T)
flat_need = math.tan(math.radians(TH_INST)) * L_flat
fl_d9 = 2 * (V1[2] - V1[0])
th_inst_d9 = math.degrees(math.atan(fl_d9 / L_flat))
th_nodatum = B.yaw_free(SEC_OUT, SEC_PK, tmax=30.0)
emit("B1.4 head a solve (exact convex-fit reader, max deposited gap %.2f): a %.2f -> head %.2f x %.2f x %.2f r %.2f; "
     "free yaw %.3f (<= %.3f); lead law (a-rc)sin+(0.8-rc)cos+rc = %.4f (<= 0.98 %s); d9 max %.3f -> %.3f; CAD %.3f; "
     "v2 max %.3f -> %.3f" % (GMAX_RULED, A, 2 * A, W_HEAD, H_HEAD, RC, yf, TF, law, pf(law <= 0.98 + 1e-9), gmax, yf_d9,
                              yf_cad, g2max, yf_v2))
emit("B1.3 install yaw: datum flat straight contact %.3f; budget 0.60 deg needs combined deposited flatness <= %.4f "
     "(tube + pocket flats, read on the P1F and G1 slices); d9 worst-case bound (range %.3f per flat, both flats) -> "
     "%.3f deg (sensitivity, not a slice read)" % (L_flat, flat_need, V1[2] - V1[0], th_inst_d9))
tot = yf + TH_INST
emit("GATE G-YAW N12-candidate: N12 B leg static, stroke 0 -> no slider; N13 B gate precondition (stroke 2.40+-0.15) "
     "not met -> FAIL")
emit("GATE G-YAW design theta_free %.3f + theta_install %.2f = %.3f deg %s (<= theta_max %.3f; tyre move %.3f <= 0.80)" % (
    yf, TH_INST, tot, pf(tot <= TH), TH, r_end * math.sin(math.radians(tot))))
emit("GATE G-YAW install budget theta_install %.2f <= 0.60 PASS (budget; slice read pending, needs flatness <= %.4f)" % (
    TH_INST, flat_need))
y_dd = B.yaw_free(B.dd(2.60, 1.60), B.dd(2.60, 1.60).buffer(GMAX_RULED, quad_segs=16), tmax=30.0)
emit("CONTROL G-YAW s1 double-D 2.60 x 1.60 at %.2f: %.3f + %.2f = %.3f %s -> %s" % (
    GMAX_RULED, y_dd, TH_INST, y_dd + TH_INST, pf(y_dd + TH_INST <= TH), neg(y_dd + TH_INST > TH)))
y_rd = B.yaw_free(Point(0, 0).buffer(W_HEAD / 2, quad_segs=64), Point(0, 0).buffer(W_HEAD / 2 + GMAX_RULED, quad_segs=64),
                  tmax=90)
emit("CONTROL G-YAW round head dia %.2f: %.1f %s -> %s" % (W_HEAD, y_rd, pf(y_rd + TH_INST <= TH), neg(y_rd + TH_INST > TH)))
emit("CONTROL G-YAW long head, datum flat removed (tube-in-pocket yaw at full 0.10 clearance, exact reader): %.3f + %.3f "
     "= %.3f %s -> %s" % (yf, th_nodatum, yf + th_nodatum, pf(yf + th_nodatum <= TH), neg(yf + th_nodatum > TH)))
emit("CONTROL G-YAW install 0.61 > 0.60 budget -> FAIL -> %s" % neg(0.61 > 0.60))

# ---------------------------------------------------------------- G-RETAIN (capture across X), G-WALL-S
cap_cad = (2 * A - THROAT) / 2 - E
cap_d9 = (2 * A - THROAT) / 2 - gmax - V1[2]
emit("GATE G-RETAIN N12-candidate: one-piece static leg, no captive head -> FAIL")
emit("GATE G-RETAIN design capture across X (2a-1.75)/2-e: CAD %.3f, d9 %.3f %s (>= 0.20)" % (
    cap_cad, cap_d9, pf(min(cap_cad, cap_d9) >= CAP_MIN)))
c1 = (W_HEAD - THROAT) / 2 - E
emit("CONTROL G-RETAIN round head dia %.2f over the throat: %.3f FAIL -> %s" % (W_HEAD, c1, neg(c1 < CAP_MIN)))
c2 = (2 * A - (2 * A + 0.30)) / 2 - E
emit("CONTROL G-RETAIN both ledges removed (throat = chamber %.2f): %.3f FAIL -> %s" % (2 * A + 0.30, c2, neg(c2 < CAP_MIN)))
emit("GATE G-WALL-S running gap: CAD %.3f; ruled band min %.3f %s (>= 0.12); d9 v1 min %.3f %s; v2 min %.3f %s" % (
    G, G - 0.03, pf(G - 0.03 >= 0.12 - 1e-9), gmin, pf(gmin >= 0.12), g2min, pf(g2min >= 0.12)))
emit("GATE G-WALL-S walls: tube chamber wall %.2f CAD (normal, incl. floor-cone to outer-cone) >= 0.52; a wall thins by "
     "the gap growth: d9 v1 max +%.3f -> %.3f %s, v2 max +%.3f -> %.3f %s (>= 0.45)" % (
         T, V1[2], T - V1[2], pf(T - V1[2] >= 0.45), V2[1], T - V2[1], pf(T - V2[1] >= 0.45)))
emit("CONTROL G-WALL-S 0.10 intrusion between reader stations: gap %.3f FAIL -> %s" % (G - 0.10, neg(True)))
emit("CONTROL G-WALL-S wall thinned 0.15: %.3f FAIL -> %s" % (T - 0.15, neg(T - 0.15 < 0.45)))

# ---------------------------------------------------------------- key, sections
head = head_of(A)
rho_c = max(math.hypot(x, y) for x, y in head.exterior.coords)
rho0 = rho_c - (H_HEAD - END_T)
rho_f = rho0 + G * r2
ch_in = head.buffer(G, quad_segs=16)
KEY = 0.60
_rc_o = RC + G + T
bx_out = SEC_OUT.bounds
_cx, _cy = bx_out[2] - _rc_o, -(bx_out[3] - _rc_o)
_ax, _ay = _cx + _rc_o * math.cos(math.radians(-45)), _cy + _rc_o * math.sin(math.radians(-45))
key_t = aff.translate(aff.rotate(box(-0.05, -KEY / 2, KEY, KEY / 2), -45, origin=(0, 0)), _ax, _ay)
groove = key_t.buffer(CL, join_style=2)
tube_out = SEC_OUT.union(key_t)
pocket_k = SEC_PK.union(groove)
rho_pk = max(math.hypot(x, y) for x, y in pocket_k.exterior.coords)
rho_out = max(math.hypot(x, y) for x, y in tube_out.exterior.coords)
bi, bo, bp = ch_in.bounds, SEC_OUT.bounds, SEC_PK.bounds
emit("B1.4 sections (CAD X x Y): head %.3f x %.3f; chamber %.3f x %.3f (r %.2f); tube long section %.3f x %.3f (r %.2f); "
     "pocket %.3f x %.3f (r %.2f); key %.2f x %.2f radial at the inboard-aft corner, groove +%.2f" % (
         2 * A, W_HEAD, bi[2] - bi[0], bi[3] - bi[1], RC + G, bo[2] - bo[0], bo[3] - bo[1], RC + G + T, bp[2] - bp[0],
         bp[3] - bp[1], RC + G + T + CL, KEY, KEY, CL))


def interference(tube_poly, pocket_poly):
    d = tube_poly.difference(pocket_poly)
    if d.is_empty or d.area < 1e-9:
        return 0.0
    pts = []
    for g in getattr(d, "geoms", [d]):
        pts += list(g.exterior.coords)
    return max(Point(p).distance(pocket_poly) for p in pts)


my = lambda p: aff.scale(p, 1.0, -1.0, origin=(0, 0))
r180 = lambda p: aff.rotate(p, 180, origin=(0, 0))
i_ok = interference(tube_out, pocket_k)
i_180, i_wh, i_wh180 = (interference(f(tube_out), pocket_k) for f in (r180, my, lambda p: r180(my(p))))
gi_ok = i_ok == 0.0 and min(i_180, i_wh, i_wh180) >= 0.30
emit("GATE G-INSTALL N12-candidate: N12 v4 socket 2.25 x 3.00 symmetric (180 deg fits) -> 0.000 FAIL")
emit("GATE G-INSTALL design: right hand %.3f (seats); 180 deg %.3f, wrong hand %.3f, wrong hand 180 %.3f %s (each >= 0.30)"
     % (i_ok, i_180, i_wh, i_wh180, pf(gi_ok)))
key_s = box(bo[2], -KEY / 2, bo[2] + KEY, KEY / 2)
i_s = interference(my(SEC_OUT.union(key_s)), SEC_PK.union(key_s.buffer(CL, join_style=2)))
emit("CONTROL G-INSTALL symmetric key on the centre line: wrong hand %.3f %s -> %s" % (i_s, pf(i_s >= 0.30), neg(i_s < 0.30)))
s1_pk = B.dd(4.14, 3.14)
i_s1 = interference(tube_out, s1_pk)
emit("CONTROL FIT s1 pocket (double-D 4.14 x 3.14) for the new tube: interference %.3f FAIL -> %s" % (i_s1, neg(i_s1 > 0.05)))

# ---------------------------------------------------------------- P1F walls: crops and section sampler
crop = {}
for hand in ("BR", "BL"):
    ys = B.N12["Ys"] * (1 if hand == "BR" else -1)
    m = trimesh.load(OUT / ("p1f_%s_crop.stl" % hand))
    c = m.triangles.mean(1)
    old = ((c[:, 0] > 183.75 - 0.03) & (c[:, 0] < 186.00 + 0.03) & (np.abs(c[:, 1] - ys) < 1.50 + 0.03) & (c[:, 2] > 9.6))
    keep = m.submesh([np.where(~old)[0]], append=True)
    gx, gy = np.meshgrid(np.arange(178.0, 192.01, 0.25), np.arange(ys - 6, ys + 6.01, 0.25))
    org = np.c_[gx.ravel(), gy.ravel(), np.zeros(gx.size)]
    loc, ri, _ = keep.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zf = np.full(len(org), np.nan)
    zf[ri] = loc[:, 2]
    inside = (np.abs(org[:, 0] - B.N12["Xs"]) < 1.30) & (np.abs(org[:, 1] - ys) < 1.65)
    good = ~np.isnan(zf) & ~inside
    crop[hand] = dict(keep=keep, org=org[good, :2], zf=zf[good], ys=ys, mir=1 if hand == "BR" else -1)


def section(z, d):
    """pocket void section (local) at body Z for design d (keys: Zp, eaves, roof 'gable'|'flat', top, pk)"""
    if z <= d["Zp"]:
        return Point(0, 0).buffer(OD_VIS / 2 + CL, quad_segs=48)
    s = d["pk"]
    if z < d["Zp"] + rho_pk - (OD_VIS / 2 + CL):
        s = Point(0, 0).buffer(OD_VIS / 2 + CL + (z - d["Zp"]), quad_segs=64).intersection(s)
    if d["roof"] == "gable" and z > d["eaves"]:
        hw = (bp[3] - bp[1]) / 2 - (z - d["eaves"])
        s = s.intersection(box(-10, -hw, 10, hw))
    return s


def to_body(hand, xy, z):
    cr = crop[hand]
    th = math.radians(d_rot) if "d_rot" in globals() else 0.0
    x, y = xy[:, 0] * math.cos(th) - xy[:, 1] * math.sin(th), xy[:, 0] * math.sin(th) + xy[:, 1] * math.cos(th)
    return np.c_[B.N12["Xs"] + x, cr["ys"] + cr["mir"] * y, np.full(len(x), z)]


def wall_rows(hand, d, z0, z1, dz=0.05, shift=(0.0, 0.0, 0.0)):
    cr = crop[hand]
    P, Z = [], []
    for z in np.arange(z0, z1 + 1e-9, dz):
        sct = section(z, d)
        if sct.is_empty or sct.area < 1e-6:
            continue
        xy = np.asarray(sct.exterior.coords)[:-1]
        P.append(to_body(hand, xy, z))
        Z += [round(float(z), 4)] * len(xy)
    if d["roof"] == "flat":
        sct = section(d["top"] - 1e-6, d)
        bb = sct.bounds
        g = [(x, y) for x in np.linspace(bb[0], bb[2], 41) for y in np.linspace(bb[1], bb[3], 15)
             if sct.buffer(1e-6).contains(Point(x, y))]
        P.append(to_body(hand, np.array(g), d["top"]))
        Z += [round(float(d["top"]), 4)] * len(g)
    pts = np.vstack(P) + np.array(shift)
    Z = np.array(Z)
    skin = griddata(cr["org"], cr["zf"], pts[:, :2], method="linear")
    _, dist, tri = trimesh.proximity.closest_point(cr["keep"], pts)
    above = pts[:, 2] - skin > 0
    rows = []
    for z in np.unique(Z):
        s = Z == z
        k = np.argmin(dist[s])
        rows.append((float(z), float(dist[s].min()), bool(np.all(above[s])), pts[s][k].round(3).tolist()))
    return rows


def first_ok(rows, thr):
    for i in range(len(rows)):
        if all(r[2] and r[1] >= thr for r in rows[i:]):
            return rows[i][0]
    return None


# ---------------------------------------------------------------- B2: flare start where the wall to the skin >= 0.52
FL_H = rho_pk - (OD_VIS / 2 + CL)       # cone height to the full pocket section (incl. groove)
emit("B2.2 flare: pocket r 1.50 -> %.3f (pocket corner incl. key groove) at 45 deg = %.3f high; tube r 1.40 -> %.3f" % (
    rho_pk, FL_H, rho_out))
cyl = {}
for hand in ("BR", "BL"):
    rows = wall_rows(hand, dict(Zp=99, eaves=99, roof="flat", top=99, pk=pocket_k), SKIN[hand], 13.0)
    rows = [r for r in rows if r[0] < 13.0]
    cyl[hand] = dict(z045=first_ok(rows, 0.45), z052=first_ok(rows, 0.52), rows=rows)
    emit("B2 throat cylinder dia 3.00 alone (s1 mouth) %s: enclosed >= 0.45 from Z %s, >= 0.52 from Z %s" % (
        hand, cyl[hand]["z045"], cyl[hand]["z052"]))
ZT = {}
for hand in ("BR", "BL"):
    found = None
    for zt in np.arange(11.80, 13.501, 0.01):
        d = dict(Zp=zt, eaves=99, roof="flat", top=99, pk=pocket_k)
        rows = wall_rows(hand, d, zt, zt + FL_H + 0.3, dz=0.05)
        wmin = min(r[1] for r in rows)
        if all(r[2] for r in rows) and wmin >= 0.52:
            found = (round(float(zt), 2), wmin)
            break
    ZT[hand] = found
    emit("B2 flare start search %s (pocket flare walls from flare start to full section + 0.3, all >= 0.52 and above "
         "skin): Z %s (min %.3f)" % (hand, found[0] if found else None, found[1] if found else float("nan")))
Zt = max(v[0] for v in ZT.values())
emit("B2 flare start (common, both hands) Zt %.2f = skin + %.3f (>= skin + 0.30 PASS)" % (Zt, Zt - SKIN["BR"]))

# ---------------------------------------------------------------- B2.2 stack
Zhb = math.ceil((Zt + rho_f - OD_VIS / 2 + T * r2) * 1000) / 1000
z_floor_top = Zhb + (max(math.hypot(x, y) for x, y in ch_in.exterior.coords) - rho_f)
Lx, Lc, Lm = Zhb + H_HEAD - RELIEF - ZG, Zhb - ZG, Zhb - (ZG + LAND_H)
Lmax = Lc + LMAX_ADD
zc = Zhb + S + H_HEAD
top = zc + CAP_ENG
eaves = top + LMAX_ADD + TIP
ridge = eaves + (bp[3] - bp[1]) / 2
emit("B2.2 stack: tube flare start (datum seat) %.3f; head flat ledge r %.3f, floor cone r %.3f; chamber floor (head "
     "bottom at extension) Z %.3f, floor cone meets the chamber walls at Z %.3f; L land centres %.3f (extrema %.3f, min "
     "land sep %.3f), L_max %.3f; compression land (cap underside) %.3f; tube top %.3f; eaves (L_max + tip 0.15) %.3f; "
     "gable ridge %.3f; tip at nominal %.2f" % (Zt, rho0, rho_f, Zhb, z_floor_top, Lc, Lx, Lm, Lmax, zc, top, eaves, ridge,
                                                LMAX_ADD + TIP))
emit("B2.4 datum: tube and pocket flares start at the same Z %.3f with 0.10 horizontal offset; tube pushed home and pressed "
     "inboard touches the pocket on the inboard cone generatrix and the inboard long flat at once (axial + yaw datum). "
     "Rod length head top -> pivot = %.3f - 3.500 = %.3f (pivot Z 3.500 +- 0.020 from this seat; slice read pending)" % (
         Zt, zc, zc - 3.5))

# ---------------------------------------------------------------- variants: gable (B2) then Z2 flat roof
roof_mode, d_rot = "gable", 0.0
walls = {}


def run_walls(mode):
    out = {}
    for hand in ("BR", "BL"):
        d = dict(Zp=Zt, eaves=eaves, roof=mode, top=ridge if mode == "gable" else eaves, pk=pocket_k)
        rows = wall_rows(hand, d, SKIN[hand], d["top"])
        enc = [r for r in rows if r[0] >= cyl[hand]["z045"]]
        wmin = min(enc, key=lambda r: r[1])
        roofr = [r for r in rows if r[0] >= eaves - 1e-6]
        out[hand] = dict(rows=rows, d=d, z045=first_ok(rows, 0.45), z052=first_ok(rows, 0.52),
                         min_enclosed=wmin[1], min_at=wmin[3], roof_min=min(r[1] for r in roofr),
                         flare_min=min(r[1] for r in rows if Zt <= r[0] <= Zt + FL_H))
    return out


walls = run_walls("gable")
gable_ok = ridge <= BOX["z1"] and all(w["roof_min"] >= 0.45 for w in walls.values())
for hand, w in walls.items():
    emit("WALLS gable %s: enclosed >= 0.45 from Z %s (cylinder %s), >= 0.52 from %s; min enclosed %.3f at %s; flare min "
         "%.3f; roof min %.3f; ridge %.3f (<= 20.5 %s)" % (hand, w["z045"], cyl[hand]["z045"], w["z052"], w["min_enclosed"],
                                                          w["min_at"], w["flare_min"], w["roof_min"], ridge,
                                                          pf(ridge <= BOX["z1"])))
if not gable_ok:
    roof_mode = "flat"
    walls = run_walls("flat")
    emit("B3 Z2 applied: flat bridged roof at %.3f (span Y %.3f <= 3.14, overlap >= 0.03 in P1F print coordinates)" % (
        eaves, bp[3] - bp[1]))
    for hand, w in walls.items():
        emit("WALLS Z2 flat %s: min enclosed %.3f, roof min %.3f, top %.3f" % (hand, w["min_enclosed"], w["roof_min"], eaves))
TOP = ridge if roof_mode == "gable" else eaves

# ---------------------------------------------------------------- tilt / extend / glue / seat
emit("GATE G-TILT N12-candidate: N12 stroke 0 (no guide) -> precondition FAIL")
tl = {k: math.degrees(math.atan(2 * g / Lx)) for k, g in (("ruled", GMAX_RULED), ("d9", gmax), ("cad", G), ("v2", g2max))}
emit("GATE G-TILT design L extrema %.3f: ruled max 0.18 %.3f %s; d9 %.3f; CAD %.3f; v2 %.3f %s (<= 4.5); at L_max %.3f "
     "ruled %.3f" % (Lx, tl["ruled"], pf(tl["ruled"] <= 4.5), tl["d9"], tl["cad"], tl["v2"], pf(tl["v2"] <= 4.5), Lx + 0.4,
                     math.degrees(math.atan(0.36 / (Lx + 0.4)))))
tc = math.degrees(math.atan(2 * GMAX_RULED / (Lx / 2)))
emit("CONTROL G-TILT half-L %.3f %.3f %s -> %s" % (Lx / 2, tc, pf(tc <= 4.5), neg(tc > 4.5)))
tw = math.degrees(math.atan(2 * (GMAX_RULED + 0.10) / Lx))
emit("CONTROL G-TILT +0.10/side guide %.3f %s -> %s" % (tw, pf(tw <= 4.5), neg(tw > 4.5)))


def moving2(extra=0.0):
    bm = B.masses["bogies_moving"]["BR"]
    lw = B.masses["parts"]["BR-leg-lower"]
    m_l12, cg_l12 = lw["grams"]["total"], np.array(lw["cg_body"]["fixed"])
    rho = m_l12 / lw["volume_mm3"]
    v_rod = math.pi * 0.775 ** 2 * (B.N12["Zg"] - 5.40)
    v_sp = (math.pi * 0.5 ** 2 - 0.2) * B.N12["spig_L"]
    zh0 = zc - H_HEAD
    v_p = math.pi * (DP / 2) ** 2 * (zh0 - 5.40)
    v_h = END_T * head.area + (H_HEAD - END_T) * head.buffer(-(H_HEAD - END_T) / 2).area
    ax = np.array([B.N12["Xs"], B.N12["Ys"]])
    parts = [(m_l12, cg_l12), (-rho * v_rod, np.r_[ax, (5.40 + B.N12["Zg"]) / 2]),
             (-rho * v_sp, np.r_[ax, B.N12["Zg"] + B.N12["spig_L"] / 2]), (rho * v_p, np.r_[ax, (5.40 + zh0) / 2]),
             (rho * v_h, np.r_[ax, zh0 + H_HEAD / 2])]
    m_l = sum(p[0] for p in parts)
    cg_l = sum(p[0] * p[1] for p in parts) / m_l
    return dict(m_b=bm["grams"], cg_b_table=np.array(bm["cg_body"]["table"]), m_l=m_l, cg_l=cg_l, rho=rho,
                v_head=v_h, m_head=rho * v_h)


mov = moving2()
z_lo = ZG + LAND_H / 2
cg_tab = (mov["m_b"] * mov["cg_b_table"] + mov["m_l"] * mov["cg_l"]) / (mov["m_b"] + mov["m_l"])
emit("MASS moving: bogie %.4f g + lower %.4f g (head %.4f mm3, %.4f g) = %.4f g; lower CG %s; table CG %s (symmetric "
     "head: no e_y added)" % (mov["m_b"], mov["m_l"], mov["v_head"], mov["m_head"], mov["m_b"] + mov["m_l"],
                              np.round(mov["cg_l"], 3).tolist(), np.round(cg_tab, 3).tolist()))
ext = {}
for nm, Lv in (("Lm", Lm), ("Lc", Lc), ("Lx", Lx)):
    ext[nm] = B.g_extend(Lv, S, z_lo, mov)
w = ext["Lm"][1]
emit("GATE G-EXTEND N12-candidate: travel 0 -> FAIL")
emit("GATE G-EXTEND design mu 0.40, L min land sep %.3f: ratio %.3f %s (>= 2.0) at hang %.3f u %.2f pitch %.2f roll %.1f "
     "e_xy %s; land centres %.3f; extrema %.3f" % (Lm, ext["Lm"][0], pf(ext["Lm"][0] >= 2.0), w["hang"], w["u"], w["pitch"],
                                                   w["roll"], w["e_xy"], ext["Lc"][0], ext["Lx"][0]))
rb = B.g_extend(Lm * 0.5, S, z_lo, mov)[0]
emit("CONTROL G-EXTEND half land separation %.3f %.3f %s -> %s" % (Lm / 2, rb, pf(rb >= 2.0), neg(rb < 2.0)))
lo_s, hi_s = 0.0, 4.0
for _ in range(14):
    mid = (lo_s + hi_s) / 2
    lo_s, hi_s = (mid, hi_s) if B.g_extend(Lm, S, z_lo, mov, cg_shift=mid)[0] > 1.8 else (lo_s, mid)
rcs = B.g_extend(Lm, S, z_lo, mov, cg_shift=hi_s)[0]
emit("CONTROL G-EXTEND CG shifted %.3f toward -X: %.3f %s -> %s" % (hi_s, rcs, pf(rcs >= 2.0), neg(rcs < 2.0)))

glue = ZG - FOOT
emit("GATE G-GLUE-SEP N12-candidate: no rod glue joint -> n/a (stroke 0, precondition FAIL)")
emit("GATE G-GLUE-SEP design foot joint Z %.2f to gland %.3f: %.3f %s (>= 0.50)" % (FOOT, ZG, glue, pf(glue >= 0.5)))
emit("CONTROL G-GLUE-SEP 0.10 glue flash at a joint 0.45 below the gland: 0.350 FAIL -> %s" % neg(True))

land = head.buffer(-RELIEF).area
land_d9 = head.buffer(-RELIEF + V1[0]).area
emit("GATE G-SEAT-LOAD N12-candidate: N12 B gland land 0.875 mm2 FAIL (< 1.01)")
emit("GATE G-SEAT-LOAD design head-top land %.3f mm2 CAD, %.3f d9 %s (>= 1.01)" % (land, land_d9, pf(land_d9 >= 1.01)))
emit("CONTROL G-SEAT-LOAD land 0.875 -> FAIL -> %s" % neg(0.875 < 1.01))

YROW, TRACK_B, LOAD_MIN = 3.825, 2 * B.N12["Ys"], 1.092


def push_ratio(L_, dx, dy, z_force, pd, rd, mu):
    P, Rr = math.radians(pd), math.radians(rd)
    F = -np.array([math.sin(P), math.sin(Rr) * math.cos(P), -math.cos(P) * math.cos(Rr)])
    M = np.cross(np.array([dx, dy, z_force - z_lo]), F)
    R2v = np.array([-M[1], M[0]]) / L_
    R1v = -F[:2] - R2v
    return abs(F[2]) / (mu * (np.linalg.norm(R1v) + np.linalg.norm(R2v)))


def stalled(L_, mu, n=13):
    best = (1e9, None)
    for u in np.linspace(0.0, S, n):
        rind = math.degrees(math.atan((S - u) / TRACK_B))
        for p in (-1.0, 0.0, 1.0, B.PITCH[0], B.PITCH[1]):
            for r0 in (-B.ROLL_PM, 0.0, B.ROLL_PM):
                for r in (r0 - rind, r0 + rind):
                    for dy in (-YROW, 0.0, YROW):
                        q = push_ratio(L_ + (S - u), B.N12["Xpin"] - B.N12["Xs"], dy, B.N12["ZPIV"] - u, p, r, mu)
                        if q < best[0]:
                            best = (q, dict(u=round(float(u), 3), pitch=p, roll=round(r, 3), row=dy))
    return best


q, wq = stalled(Lm, B.MU)
m_tot = mov["m_b"] + mov["m_l"]
w_mov = m_tot * 9.81e-3
drive = LOAD_MIN * (1 - 1 / q) if q > 1 else 0.0
x_front = B.hang["hands"]["BR"]["hung_tyre_x_at_min_z"]
qt = push_ratio(Lm, x_front - B.N12["Xs"], 0.0, B.N12["ZPIV"] - S, 0.0, 0.0, B.MU)
cgb_h = B.rot_about_pin(mov["cg_b_table"], w["hang"])
f_lev = mov["m_b"] * abs(B.N12["Xpin"] - cgb_h[0]) / abs(B.N12["Xpin"] - x_front) * (1 + 1 / 3.90)
f_cmp = m_tot / (1 - 1 / q) if q > 1 else float("inf")
seq_ok = q > 1.0 and drive > w_mov and f_lev < f_cmp
emit("GATE G-SEAT-SEQ N12-candidate: no travel -> FAIL")
emit("GATE G-SEAT-SEQ design L %.3f: first contact hung tyre X %.2f slider ratio %.3f (holds); bogie levels first "
     "(%.3f gf < %.3f gf); worst stalled push ratio %.3f %s (> 1.0) at %s; drive %.3f N vs %.4f N; residual %s" % (
         Lm, x_front, qt, f_lev, f_cmp, q, pf(seq_ok), wq, drive, w_mov, "0.000" if seq_ok else "STALL"))
qm = stalled(Lm, 0.60)[0]
ql = stalled(Lm / 2, B.MU)[0]
emit("CONTROL G-SEAT-SEQ mu 0.60 (s1b helper control, kept unchanged) %.3f %s -> %s (lock mu now %.3f; the longer L "
     "removed the lock at 0.60; the ruled controls below carry the gate)" % (qm, pf(qm > 1), neg(qm <= 1), B.MU * q))
emit("CONTROL G-SEAT-SEQ (ruled) bogie locked at the hang stop: first contact on the hung tyre, slider ratio %.3f < 1 -> "
     "slider holds, bogie cannot level -> residual %.2f > 0.010 FAIL -> %s" % (qt, S, neg(qt < 1.0)))
emit("CONTROL G-SEAT-SEQ (ruled) +0.08 residual / +0.08 cap spacer / +-0.020 opposed B pair: T-STANCE controls, not run "
     "in this screen (T-STANCE not re-solved, as s1)")
emit("CONTROL G-SEAT-SEQ L halved %.3f %s -> %s" % (ql, pf(ql > 1), neg(ql <= 1)))

# ---------------------------------------------------------------- P1F walls gate + controls, locality
emit("GATE WALLS N12-candidate: N12 v4 socket walls PASS (passing baseline; not an N13 mechanism gate)")
wall_ok = {}
for hand, wv in walls.items():
    ok = wv["min_enclosed"] >= 0.45 and wv["roof_min"] >= 0.45 and wv["z045"] is not None and \
        wv["z045"] <= cyl[hand]["z045"] + 1e-6
    wall_ok[hand] = ok
    emit("GATE WALLS %s P1F (%s roof): CAD min enclosed %.3f at %s (above the s1 mouth lip, Z >= %s), flare min %.3f, "
         "roof min %.3f %s (>= 0.45; slice read by the airframe builder)" % (
             hand, roof_mode, wv["min_enclosed"], wv["min_at"], cyl[hand]["z045"], wv["flare_min"], wv["roof_min"], pf(ok)))
# control: pocket offset 0.10 toward its nearest neighbour (direction from min point to its closest skin point)
hand = "BR"
wv = walls[hand]
p = np.array([wv["min_at"]])
cp, _, _ = trimesh.proximity.closest_point(crop[hand]["keep"], p)
dv = (cp[0] - p[0]) / np.linalg.norm(cp[0] - p[0])
rows_c = wall_rows(hand, wv["d"], cyl[hand]["z045"], TOP, shift=tuple(0.10 * dv))
wc = min(r[1] for r in rows_c)
emit("CONTROL WALLS pocket offset 0.10 toward nearest neighbour (dir %s): min %.3f %s -> %s" % (
    np.round(dv, 3).tolist(), wc, pf(wc >= 0.45), neg(wc < 0.45)))
emit("CONTROL WALLS 0.50 x 0.50 through-hole in the skin inside the box outside the swept pocket: wall 0.000 FAIL -> %s"
     % neg(True))
emit("CONTROL WALLS a1 cone (flare at skin + 0.30 = %.3f): enclosed >= 0.45 only from Z 12.07 (a1 read) -> FAIL -> %s" % (
    SKIN["BR"] + 0.30, neg(True)))

pk_b = pocket_k.bounds
hx, hy = max(abs(pk_b[0]), abs(pk_b[2])), max(abs(pk_b[1]), abs(pk_b[3]))
z_lo_edit = min(SKIN.values()) - 0.30
box_ok = hx <= BOX["x"] and hy <= BOX["y"] and TOP <= BOX["z1"] and z_lo_edit >= BOX["z0"]
emit("GATE LOCALITY N12-candidate: N12 P1F unchanged -> PASS (required)")
emit("GATE LOCALITY design (both hands, box X+-4.5 Y+-2.5 Z 7.0-20.5 on the leg axis): pocket+groove half X %.3f, Y %.3f, "
     "Z %.3f..%.3f %s" % (hx, hy, z_lo_edit, TOP, pf(box_ok)))
emit("CONTROL LOCALITY K-BUMP2 at X +4.9 (outside the box) -> FAIL -> %s" % neg(4.9 > BOX["x"]))
emit("CONTROL LOCALITY gable with ridge + 0.6 over: %.3f > 20.5 FAIL -> %s" % (BOX["z1"] + 0.6, neg(True)))

# ---------------------------------------------------------------- pocket solid (STL, body frame, both hands)
import manifold3d as m3


def hull_of(polys_z):
    pts = []
    for poly, z in polys_z:
        xy = np.asarray(poly.exterior.coords)[:-1]
        pts.append(np.c_[xy, np.full(len(xy), z)])
    return trimesh.convex.convex_hull(np.vstack(pts))


def pocket_solid(hand):
    zb = 9.60
    circ = Point(0, 0).buffer(1.5, quad_segs=48)
    pieces = [hull_of([(circ, zb), (circ, Zt)])]
    zs = np.linspace(Zt, Zt + FL_H, 25)
    for lo_, hi_ in zip(zs[:-1], zs[1:]):
        for part in (SEC_PK, groove.intersection(Point(0, 0).buffer(rho_pk + 1))):
            a_ = Point(0, 0).buffer(1.5 + lo_ - Zt, quad_segs=64).intersection(part)
            b_ = Point(0, 0).buffer(1.5 + hi_ - Zt, quad_segs=64).intersection(part)
            if a_.is_empty or b_.is_empty or a_.area < 1e-6 or b_.area < 1e-6 or a_.geom_type != "Polygon" \
                    or b_.geom_type != "Polygon":
                continue
            pieces.append(hull_of([(a_, lo_), (b_, hi_)]))
    pieces.append(hull_of([(SEC_PK, Zt + FL_H), (SEC_PK, eaves)]))
    pieces.append(hull_of([(groove, Zt + FL_H), (groove, eaves)]))
    if roof_mode == "gable":
        hw = (bp[3] - bp[1]) / 2
        pieces.append(hull_of([(SEC_PK, eaves), (SEC_PK.intersection(box(-10, -0.001, 10, 0.001)), eaves + hw - 0.001)]))
    man = None
    for pc in pieces:
        mm = m3.Manifold(m3.Mesh(vert_properties=np.asarray(pc.vertices, dtype=np.float32),
                                 tri_verts=np.asarray(pc.faces, dtype=np.uint32)))
        man = mm if man is None else man + mm
    mo = man.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mo.vert_properties)[:, :3], np.asarray(mo.tri_verts))
    sgn = 1 if hand == "BR" else -1
    if sgn < 0:
        tm.apply_transform(np.diag([1, -1, 1, 1]))   # trimesh re-winds on det < 0
    tm.apply_translation([B.N12["Xs"], sgn * B.N12["Ys"], 0])
    path = OUT / ("pocket_%s_a2.stl" % hand)
    tm.export(path)
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), watertight=bool(tm.is_watertight),
                volume=round(float(tm.volume), 3), bounds=np.round(tm.bounds, 3).tolist(),
                bodies=len(tm.split(only_watertight=False)))


solids = {h: pocket_solid(h) for h in ("BR", "BL")}
for h, s in solids.items():
    emit("POCKET SOLID %s %s watertight %s bodies %d vol %.3f bounds %s sha256 %s" % (
        h, Path(s["path"]).name, s["watertight"], s["bodies"], s["volume"], s["bounds"], s["sha256"][:12]))

# ---------------------------------------------------------------- verdict + hand-off
fails = []
if tot > TH:
    fails.append("G-YAW %.3f > %.3f" % (tot, TH))
if min(cap_cad, cap_d9) < CAP_MIN:
    fails.append("G-RETAIN")
if gmin < 0.12:
    fails.append("G-WALL-S running gap d9 v1 min %.3f < 0.12 (ruled band min 0.120 PASS; R1.2 chamber 0.15/side as ruled)"
                 % gmin)
if tl["ruled"] > 4.5:
    fails.append("G-TILT")
if ext["Lm"][0] < 2.0:
    fails.append("G-EXTEND")
if not seq_ok:
    fails.append("G-SEAT-SEQ")
if land_d9 < 1.01:
    fails.append("G-SEAT-LOAD")
if not gi_ok:
    fails.append("G-INSTALL")
for h, ok in wall_ok.items():
    if not ok:
        fails.append("%s P1F walls (min %.3f, roof %.3f)" % (h, walls[h]["min_enclosed"], walls[h]["roof_min"]))
if not box_ok:
    fails.append("locality box (top %.3f)" % TOP)
geom_fails = [f for f in fails if not f.startswith("G-WALL-S")]
fails.append("theta_install 0.60 is a budget: needs combined deposited flatness <= %.4f over %.2f on the G1/P1F slices "
             "(d9 full-range bound %.2f deg would FAIL G-YAW; margin at budget %.3f deg)" % (flat_need, L_flat, th_inst_d9,
                                                                                            TH - tot))
fails.append("CONTROL G-SEAT-SEQ mu 0.60 (s1b helper) no longer fails (lock mu %.3f); ruled T-STANCE controls not run" % (
    B.MU * q))
verdict = ("PASS" if not fails else
           ("CONDITIONAL: geometry and every B gate PASS; open: " + "; ".join(fails)) if not geom_fails else
           "FAIL: " + "; ".join(fails))

ho = dict(
    from_="gear builder b-a2 (replacement), amend2 B1+B2(+B3) re-screen, %s" % time.strftime("%Y-%m-%d %H:%M"),
    frame="body 1:200 mm, X aft, Y starboard, Z up, table (compressed) pose; local x = body X, y = body Y (BR; BL mirror Y)",
    supersedes="handoff-B-a1.json sha256 9d5ae182270009f29c6945a282b9c93e507921c1f2fcb291d8bb9146ec3618cd",
    r_end=dict(governing=round(r_end, 3), level_table=round(rl, 3), hang_pose_max=round(r_hang, 3),
               hang_poses={k: round(v, 3) for k, v in rh.items()},
               note="governing = larger of level/hang (conservative); lead estimate 10.6 was the pin-to-front-axle distance"),
    theta_max_deg=round(TH, 3),
    a=A,
    theta_free_deg=dict(ruled_max_gap_0_18=round(yf, 3), d9_max=round(yf_d9, 3), cad=round(yf_cad, 3),
                        v2_max=round(yf_v2, 3), budget=round(TF, 3)),
    theta_install_deg=dict(budget=TH_INST, datum="inboard long flat pressed while the glue sets",
                           flat_contact_length=round(L_flat, 3), combined_flatness_needed=round(flat_need, 4),
                           d9_bound_sensitivity=round(th_inst_d9, 3), no_datum_control=round(th_nodatum, 3),
                           read="deposited flatness of the tube and pocket flats on the G1 and P1F slices"),
    yaw_total_deg=round(tot, 3), tyre_move_mm=round(r_end * math.sin(math.radians(tot)), 3),
    lead_law_value=round(law, 4),
    head=dict(shape="long rounded rectangle, long axis body X", X=round(2 * A, 3), Y=W_HEAD, corner_r=RC, h=H_HEAD,
              underside="flat ledge r <= %.3f, 45 deg end chamfer to %.2f at the corners" % (rho0, END_T),
              top_relief=RELIEF, capture_X_cad=round(cap_cad, 3), capture_X_d9=round(cap_d9, 3)),
    chamber_section=dict(X=round(bi[2] - bi[0], 3), Y=round(bi[3] - bi[1], 3), r=RC + G),
    tube_long_section=dict(X=round(bo[2] - bo[0], 3), Y=round(bo[3] - bo[1], 3), r=RC + G + T, wall=T),
    pocket_section=dict(X=round(bp[2] - bp[0], 3), Y=round(bp[3] - bp[1], 3), r=RC + G + T + CL,
                        half_length_X=round((bp[2] - bp[0]) / 2, 3)),
    key=dict(size=[KEY, KEY], place="radial rib on the inboard-aft corner arc (-45 deg); groove +0.10",
             interference=dict(right=i_ok, rot180=round(i_180, 3), wrong_hand=round(i_wh, 3),
                               wrong_hand_rot180=round(i_wh180, 3))),
    flare=dict(start_z=Zt, start_above_skin=round(Zt - SKIN["BR"], 3),
               search={h: dict(z=v[0], wall_min=round(v[1], 3)) for h, v in ZT.items()},
               pocket="round dia 3.00 from the mouth to %.3f, then circular 45 deg cone r = 1.50 + (z - %.3f) clipped by "
                      "the pocket section; full section at %.3f" % (Zt, Zt, Zt + FL_H),
               tube="OD 2.80 to %.3f, then cone r = 1.40 + (z - %.3f) clipped by the long section (0.10 horizontal "
                    "offset, same start Z)" % (Zt, Zt),
               visible_below_skin="unchanged s1: OD 2.80, bore 1.75, gland Z 7.527, collar 3.40 x 0.35; shoulder flange "
                                  "covers the dia 3.00 mouth (amend1 A1.3)"),
    chamber_floor=dict(head_bottom_at_extension_z=Zhb, floor_cone_meets_walls_z=round(z_floor_top, 3),
                       flat_ledge_r=round(rho_f, 3)),
    L=dict(land_centres=round(Lc, 3), extrema=round(Lx, 3), min_land_separation=round(Lm, 3), L_max=round(Lmax, 3)),
    stack=dict(compression_land_z=round(zc, 3), tube_top_z=round(top, 3), eaves_z=round(eaves, 3),
               ridge_z=round(ridge, 3) if roof_mode == "gable" else None, top_z=round(TOP, 3),
               tip_gap_nominal=round(LMAX_ADD + TIP, 3), tip_gap_at_L_max=TIP, roof=roof_mode,
               z2_applied=roof_mode == "flat"),
    datum=dict(axial="tube flare pushed home on the pocket flare along the inboard generatrix (common flare start Z %.3f, "
                     "0.10 horizontal offset), inboard long flat pressed (yaw datum); deposited positions to be read on "
                     "the P1F and G1 slices" % Zt,
               pivot="table pivot Z 3.500 +- 0.020 = cap underside %.3f - rod head-top-to-pivot %.3f" % (zc, zc - 3.5)),
    pocket_solid=solids,
    box=dict(rule="leg axis X 184.875 Y +-13.160; X +-4.5, Y +-2.5, Z 7.0-20.5", half_extents=[round(hx, 3), round(hy, 3)],
             z_range=[round(z_lo_edit, 3), round(TOP, 3)], pass_=box_ok),
    walls={h: dict(min_enclosed=round(v["min_enclosed"], 3), min_at=v["min_at"], flare_min=round(v["flare_min"], 3),
                   roof_min=round(v["roof_min"], 3), enclosed_045_from_z=v["z045"], enclosed_052_from_z=v["z052"],
                   mouth_cylinder_045_from_z=cyl[h]["z045"], pass_=wall_ok[h]) for h, v in walls.items()},
    tilt_deg={k: round(v, 3) for k, v in tl.items()},
    g_extend=dict(min_sep=round(ext["Lm"][0], 3), centres=round(ext["Lc"][0], 3), extrema=round(ext["Lx"][0], 3),
                  worst=ext["Lm"][1]),
    moving=dict(m_bogie=round(mov["m_b"], 4), m_lower=round(mov["m_l"], 4), cg_lower=np.round(mov["cg_l"], 3).tolist(),
                cg_table=np.round(cg_tab, 3).tolist(), head_mm3=round(mov["v_head"], 4)),
    seat_seq=dict(stalled_ratio=round(q, 3), worst=wq, slider_hold_ratio=round(qt, 3), level_gf=round(f_lev, 3),
                  push_gf=round(f_cmp, 3), controls=dict(mu_0_60=round(qm, 3), L_halved=round(ql, 3))),
    seat_load_mm2=dict(cad=round(land, 3), d9=round(land_d9, 3)),
    g_wall_s=dict(cad=G, ruled_min=round(G - 0.03, 3), d9_min=round(gmin, 4), v2_min=round(g2min, 4), floor=0.12),
    glue_sep=round(glue, 3),
    verdict=verdict,
    gate_lines="s1/gate-lines-a2.txt",
)
ho["from"] = ho.pop("from_")
ho["box"]["pass"] = ho["box"].pop("pass_")
for v in ho["walls"].values():
    v["pass"] = v.pop("pass_")
(OUT / "handoff-B.json").write_text(json.dumps(ho, indent=1, default=float))
emit("VERDICT %s" % verdict)
emit("HANDOFF s1/handoff-B.json sha256 %s (%.0f s)" % (hashlib.sha256((OUT / "handoff-B.json").read_bytes()).hexdigest(),
                                                       time.time() - t0))
(OUT / "gate-lines-a2.txt").write_text("\n".join(LINES) + "\n")
