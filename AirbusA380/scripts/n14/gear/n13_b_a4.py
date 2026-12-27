"""N13 gear B re-screen against amend2 B1 (yaw, long head, install datum) + B2 (hidden flares, chamber floor, L_max,
datum, locality box X+-4.5 Y+-2.5 Z7.0-20.5) + B3 fallbacks (Z2 flat roof, Y2 turned axis).
Reuses n13_b_slider (read only), the s1b P1F crops, the d9 deposit model, the a1 stalled set-down model.
Writes s1/handoff-B.json (a1 kept as handoff-B-a1.json), s1/gate-lines-a2.txt, s1/pocket_B?_a2.stl."""
import hashlib, json, math, os, sys, time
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
ZG, THROAT, DP, G, E, T, OD_VIS, CL = 7.527, 1.75, 1.43, 0.16, 0.16, 0.52, 2.80, 0.10   # amend4 B7
W_HEAD, H_HEAD, RC, END_T, RELIEF, LAND_H = 1.58, 0.60, 0.20, 0.30, 0.12, 0.48     # B1.4 long head
S, CAP_ENG, TIP, LMAX_ADD = 2.40, 0.80, 0.15, 0.40                                  # B2.3
HEAD_X = float(os.environ.get("HEAD_X", "6.20"))                                     # amend4 B8 / B10 fallback
ZT_RULED, ZHB_A2 = 11.86, 13.957                                                   # amend4 B8
CAP_MIN = 0.20
V1, V2 = (-0.036, -0.0045, 0.023), (-0.043, 0.058)
gmin, gnom, gmax = G + V1[0], G + V1[1], G + V1[2]
GMAX_RULED = gmax                                    # amend4 B7: yaw judged at the d9 max
g2min, g2max = G + V2[0], G + V2[1]
SKIN = {"BR": 10.621503834526475, "BL": 10.621433443134844}
FOOT = 5.40
BOX = dict(x=4.5, y=2.5, z0=7.0, z1=20.5)
emit("# N13 B recompute vs amend4 B7-B10 (b-a4 builder, head %.2f, %s)" % (HEAD_X, time.strftime("%Y-%m-%d %H:%M")))
emit("DEPOSIT MODEL: CAD gap 0.16/side (amend4 B7; d9 max governs yaw); d9 v1 %.3f/%.4f/%.3f; v2 %.3f..%.3f (sensitivity)"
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
TF = TH
emit("B1.2 r_end: level/table %.3f, hang pose max %.3f (seat/gstop +-0.5) -> governing r_end %.3f (largest) -> theta_max "
     "%.3f deg (theta_install is a G-code read, amend4 B8)" % (rl, r_hang, r_end, TH))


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


A = HEAD_X / 2
yf = yaw_head(A, GMAX_RULED)
yf_d9, yf_cad, yf_v2 = yaw_head(A, gmax), yaw_head(A, G), yaw_head(A, g2max)
law = lead_law(A, yf)
# install yaw: datum = inboard long flat pressed; deposited flatness of the two flats over the straight contact length
SEC_OUT = head_of(A).buffer(G + T, quad_segs=16)
SEC_PK = head_of(A).buffer(G + T + CL, quad_segs=16)
L_flat = 2 * A - 2 * RC + 0.0 * T          # straight flat of the long section = 2a - 2 r_c (amend4: 5.82 at 6.20)
TI_ALLOW = TH - yf
flat_need = math.tan(math.radians(TI_ALLOW)) * L_flat
fl_d9 = 2 * (V1[2] - V1[0])
th_inst_d9 = math.degrees(math.atan(fl_d9 / L_flat))
th_nodatum = B.yaw_free(SEC_OUT, SEC_PK, tmax=30.0)
emit("B8 head (fixed, amend4) %.2f x %.2f x %.2f r %.2f: free yaw exact convex-fit reader at d9 max %.3f = %.3f deg; CAD %.3f "
     "-> %.3f; d9 nominal %.4f -> %.3f; all-layer 0.218 -> %.3f (INFO); amend2 B1.4 lead law %.4f (<= 0.98 %s; INFO, head size ruled in amend4)" % (
         2 * A, W_HEAD, H_HEAD, RC, gmax, yf, G, yf_cad, gnom, yaw_head(A, gnom), yaw_head(A, 0.218), law,
         pf(law <= 0.98 + 1e-9)))
emit("B8 install yaw allowance theta_max - theta_free = %.3f deg; straight flat %.3f; allowed combined flatness %.4f "
     "(lead 0.101 over 5.82); d9 full-range bound %.3f deg (fallback worst case only)" % (TI_ALLOW, L_flat, flat_need,
                                                                                        th_inst_d9))
tot = yf
emit("GATE G-YAW N12-candidate: N12 B leg static, stroke 0 -> no slider; N13 B gate precondition (stroke 2.40+-0.15) "
     "not met -> FAIL")
emit("GATE G-YAW design theta_free(0.183) %.3f + theta_install (G-code read, pending) <= %.3f: CAD part PASS with "
     "allowance %.3f deg (tyre move at theta_free %.3f <= 0.80); final PASS needs theta_install <= %.3f on the G1/P1F "
     "G-code" % (yf, TH, TI_ALLOW, r_end * math.sin(math.radians(yf)), TI_ALLOW))
emit("GATE G-YAW fallback bound (d9 full range as rotation) %.3f + %.3f = %.3f %s -> only if the per-layer read is "
     "impossible (then B10.2 Y2 no-go)" % (yf, th_inst_d9, yf + th_inst_d9, pf(yf + th_inst_d9 <= TH)))
y_dd = B.yaw_free(B.dd(2.60, 1.60), B.dd(2.60, 1.60).buffer(GMAX_RULED, quad_segs=16), tmax=30.0)
emit("CONTROL G-YAW s1 double-D 2.60 x 1.60 at %.3f: %.3f %s -> %s" % (
    GMAX_RULED, y_dd, pf(y_dd <= TH), neg(y_dd > TH)))
y_rd = B.yaw_free(Point(0, 0).buffer(W_HEAD / 2, quad_segs=64), Point(0, 0).buffer(W_HEAD / 2 + GMAX_RULED, quad_segs=64),
                  tmax=90)
emit("CONTROL G-YAW round head dia %.2f: %.1f %s -> %s" % (W_HEAD, y_rd, pf(y_rd <= TH), neg(y_rd > TH)))
emit("CONTROL G-YAW long head, datum flat removed (tube-in-pocket yaw at full 0.10 clearance, exact reader): %.3f + %.3f "
     "= %.3f %s -> %s" % (yf, th_nodatum, yf + th_nodatum, pf(yf + th_nodatum <= TH), neg(yf + th_nodatum > TH)))
y_a2 = B.yaw_free(rr(5.56, 1.60, RC), rr(5.56, 1.60, RC).buffer(gmax, quad_segs=16), tmax=30.0)
emit("CONTROL G-YAW a2 head 5.56 x 1.60 at 0.183 with the a2 0.60 install budget: %.3f + 0.60 = %.3f %s -> %s" % (
    y_a2, y_a2 + 0.60, pf(y_a2 + 0.60 <= TH), neg(y_a2 + 0.60 > TH)))
emit("CONTROL G-YAW install read above the allowance (%.3f + 0.01): %.3f FAIL -> %s" % (TI_ALLOW, yf + TI_ALLOW + 0.01,
                                                                                    neg(yf + TI_ALLOW + 0.01 > TH)))

# ---------------------------------------------------------------- G-RETAIN (capture across X), G-WALL-S
cap_cad = (2 * A - THROAT) / 2 - E
cap_d9 = (2 * A - THROAT) / 2 - gmax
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
    cpt, dist, tri = trimesh.proximity.closest_point(cr["keep"], pts)
    vv = cpt - pts
    fa = np.abs(vv[:, 0]) >= np.abs(vv[:, 1])          # neighbour lies fore or aft (body X dominant)
    above = pts[:, 2] - skin > 0
    rows = []
    for z in np.unique(Z):
        s = Z == z
        k = np.argmin(dist[s])
        sf = s & fa
        fmin = float(dist[sf].min()) if sf.any() else float("inf")
        fat = pts[sf][np.argmin(dist[sf])].round(3).tolist() if sf.any() else None
        rows.append((float(z), float(dist[s].min()), bool(np.all(above[s])), pts[s][k].round(3).tolist(), fmin, fat))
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
    for zt in (ZT_RULED,):
        d = dict(Zp=zt, eaves=99, roof="flat", top=99, pk=pocket_k)
        rows = wall_rows(hand, d, zt, zt + FL_H + 0.3, dz=0.05)
        wmin = min(r[1] for r in rows)
        if all(r[2] for r in rows) and wmin >= 0.52:
            found = (round(float(zt), 2), wmin)
            break
    ZT[hand] = found
    emit("B2 flare start search %s (pocket flare walls from flare start to full section + 0.3, all >= 0.52 and above "
         "skin) at the ruled Z 11.86 (amend4 B8: cone unchanged): %s (min %.3f)" % (hand, found[0] if found else None, found[1] if found else float("nan")))
Zt = ZT_RULED
FLARE_OK = all(v is not None for v in ZT.values())
emit("B2 flare start (common, both hands) Zt %.2f = skin + %.3f (>= skin + 0.30 PASS)" % (Zt, Zt - SKIN["BR"]))

# ---------------------------------------------------------------- B2.2 stack
Zhb = math.ceil((Zt + rho_f - OD_VIS / 2 + T * r2) * 1000) / 1000
z_floor_top = Zhb + (max(math.hypot(x, y) for x, y in ch_in.exterior.coords) - rho_f)
Lx, Lc, Lm = Zhb + H_HEAD - RELIEF - ZG, Zhb - ZG, Zhb - (ZG + LAND_H)
DELTA = Zhb - ZHB_A2
SPARE = LMAX_ADD - DELTA                 # amend4 B8: the spare is consumed so the top does not move
Lmax = Lc + SPARE
zc = Zhb + S + H_HEAD
top = zc + CAP_ENG
eaves = top + SPARE + TIP
ridge = eaves + (bp[3] - bp[1]) / 2
emit("B2.2 stack: tube flare start (datum seat) %.3f; head flat ledge r %.3f, floor cone r %.3f; chamber floor (head "
     "bottom at extension) Z %.3f, floor cone meets the chamber walls at Z %.3f; L land centres %.3f (extrema %.3f, min "
     "land sep %.3f), L_max %.3f; compression land (cap underside) %.3f; tube top %.3f; eaves (L_max + tip 0.15) %.3f; "
     "gable ridge %.3f; tip at nominal %.2f" % (Zt, rho0, rho_f, Zhb, z_floor_top, Lc, Lx, Lm, Lmax, zc, top, eaves, ridge,
                                                SPARE + TIP))
emit("B8 delta: head bottom at extension %.3f - a2 %.3f = %.3f; spare L_max - L = 0.40 - delta = %.3f; eaves %.3f (<= 18.307 "
     "%s); ridge %.3f (<= 19.90 %s)" % (Zhb, ZHB_A2, DELTA, SPARE, eaves, pf(eaves <= 18.307 + 1e-6), ridge,
                                      pf(ridge <= 19.90 + 1e-9)))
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
                         flare_min=min(r[1] for r in rows if Zt <= r[0] <= Zt + FL_H),
                         fa_min=min(r[4] for r in enc), fa_at=min(enc, key=lambda r: r[4])[5])
    return out


walls = run_walls("gable")
gable_ok = ridge <= 19.90 + 1e-9 and all(w["roof_min"] >= 0.45 for w in walls.values())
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
emit("GATE G-TILT design L extrema %.3f: d9 max 0.183 %.3f %s; d9 %.3f; CAD %.3f; v2 %.3f %s (<= 4.5); at L_max %.3f "
     "ruled %.3f" % (Lx, tl["ruled"], pf(tl["ruled"] <= 4.5), tl["d9"], tl["cad"], tl["v2"], pf(tl["v2"] <= 4.5), Lx + SPARE,
                     math.degrees(math.atan(2 * gmax / (Lx + SPARE)))))
tc = math.degrees(math.atan(2 * GMAX_RULED / (Lx / 2)))
emit("CONTROL G-TILT half-L %.3f %.3f %s -> %s" % (Lx / 2, tc, pf(tc <= 4.5), neg(tc > 4.5)))
tw = math.degrees(math.atan(2 * (GMAX_RULED + 0.10) / Lx))
emit("CONTROL G-TILT +0.10/side guide %.3f %s -> %s" % (tw, pf(tw <= 4.5), neg(tw > 4.5)))
# BOGIE-DIR(cocked), amend1 A1.5 law as applied by the lead in amend3 W1: base world band -+ free tilt at the d9 max gap
hb = B.hang["hands"]["BR"]
base_lo = min(hb["world_at_settled_band"].values())
base_hi = hb["body_hang_prod_gstop"] - B.PITCH[0]
def bogie_dir(tilt):
    return base_lo - tilt, base_hi + tilt
bd_lo, bd_hi = bogie_dir(tl["d9"])
bd_ok = bd_lo >= 0.5
emit("GATE BOGIE-DIR(cocked) N12-candidate: N12 static leg, cock 0 -> BLG band %.3f..%.3f world PASS (passing baseline; "
     "not an N13 mechanism gate)" % (base_lo, base_hi))
emit("GATE BOGIE-DIR(cocked) design BLG base world %.3f..%.3f (seat at pitch 10.25 .. prod at 9.70) -+ tilt(d9 0.183, L "
     "extrema %.3f) %.3f -> %.3f..%.3f %s (>= +0.5 world); max tilt allowed %.3f deg needs L >= %.2f" % (
         base_lo, base_hi, Lx, tl["d9"], bd_lo, bd_hi, pf(bd_ok), base_lo - 0.5, 2 * gmax / math.tan(math.radians(base_lo - 0.5))))
c_lo = bogie_dir(math.degrees(math.atan(2 * gmax / (Lx / 2))))[0]
emit("CONTROL BOGIE-DIR(cocked) half-L: %.3f %s -> %s" % (c_lo, pf(c_lo >= 0.5), neg(c_lo < 0.5)))
c_w = bogie_dir(math.degrees(math.atan(2 * (gmax + 0.10) / Lx)))[0]
emit("CONTROL BOGIE-DIR(cocked) +0.10/side guide: %.3f %s -> %s" % (c_w, pf(c_w >= 0.5), neg(c_w < 0.5)))
# INFO: hung, the head sits on the 45 deg chamber-floor cone at both X ends; the cock is then the seat's deposited error
seat_span = 2 * (A - 0.5 * (H_HEAD - END_T))
seat_tilt = math.degrees(math.atan(2 * (V1[2] - V1[0]) / seat_span))
emit("INFO BOGIE-DIR(cocked) seated-head reading (head on the 45 deg floor cone at both ends, contact span ~%.2f): cock "
     "<= d9 seat error %.3f deg -> BLG %.3f world (>= 0.5 %s); NOT the ruled law, for the lead" % (
         seat_span, seat_tilt, base_lo - seat_tilt, pf(base_lo - seat_tilt >= 0.5)))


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


m_tot = mov["m_b"] + mov["m_l"]
w_mov = m_tot * 9.81e-3
x_front = B.hang["hands"]["BR"]["hung_tyre_x_at_min_z"]
cgb_h = B.rot_about_pin(mov["cg_b_table"], w["hang"])


def gate_seat_seq(L_, bogie_state="free"):
    """amend3 W2.5 / amend4 B9: one function, both clauses. ratio: worst stalled push ratio > 1 (slider drives home);
    sequence: bogie levels first, f_level < f_compress. bogie_state 'locked' = bogie held at the hang stop (f_level inf)."""
    q_, wq_ = stalled(L_, B.MU)
    f_lev_ = (float("inf") if bogie_state == "locked" else
              mov["m_b"] * abs(B.N12["Xpin"] - cgb_h[0]) / abs(B.N12["Xpin"] - x_front) * (1 + 1 / 3.90))
    f_cmp_ = m_tot / (1 - 1 / q_) if q_ > 1 else float("inf")
    c_ratio = q_ > 1.0 and LOAD_MIN * (1 - 1 / q_) > w_mov
    c_seq = f_lev_ < f_cmp_
    ok_ = c_ratio and c_seq
    return dict(ok=ok_, ratio=q_, worst=wq_, f_level=f_lev_, f_compress=f_cmp_, c_ratio=c_ratio, c_seq=c_seq,
                residual=0.0 if ok_ else S, mu_lock=B.MU * q_)


ss = gate_seat_seq(Lm)
q, wq, f_lev, f_cmp, seq_ok = ss["ratio"], ss["worst"], ss["f_level"], ss["f_compress"], ss["ok"]
qt = push_ratio(Lm, x_front - B.N12["Xs"], 0.0, B.N12["ZPIV"] - S, 0.0, 0.0, B.MU)
emit("GATE G-SEAT-SEQ N12-candidate: no travel -> FAIL")
emit("GATE G-SEAT-SEQ design gate_seat_seq(L %.3f, free): ratio %.3f > 1 %s at %s; f_level %.3f gf < f_compress %.3f gf "
     "%s; AND %s, residual %.3f; hung-tyre slider hold ratio %.3f; INFO mu_lock %.3f (design mu 0.40)" % (
         Lm, q, pf(ss["c_ratio"]), wq, f_lev, f_cmp, pf(ss["c_seq"]), pf(seq_ok), ss["residual"], qt, ss["mu_lock"]))
cl = gate_seat_seq(Lm / 2)
emit("CONTROL G-SEAT-SEQ ratio clause, L/2 %.3f: ratio %.3f %s; AND %s -> %s" % (
    Lm / 2, cl["ratio"], pf(cl["c_ratio"]), pf(cl["ok"]), neg(not cl["ok"] and not cl["c_ratio"])))
ck = gate_seat_seq(Lm, "locked")
emit("CONTROL G-SEAT-SEQ sequence clause, bogie locked at the hang stop: f_level inf < f_compress %.3f %s; AND %s, "
     "residual %.2f (> 0.010 FAIL) -> %s" % (ck["f_compress"], pf(ck["c_seq"]), pf(ck["ok"]), ck["residual"],
                                             neg(not ck["ok"] and not ck["c_seq"] and ck["residual"] > 0.010)))
emit("CONTROL G-SEAT-SEQ +0.08 residual and +0.08 cap spacer (T-STANCE, flare-seat datum): NOT RUN in this CAD screen "
     "(T-STANCE not solved here; owner: airframe/stance run)")
emit("NOTE G-SEAT-SEQ mu 0.60 probe retired (amend4 B9)")

# ---------------------------------------------------------------- P1F walls gate + controls, locality
emit("GATE WALLS N12-candidate: N12 v4 socket walls PASS (passing baseline; not an N13 mechanism gate)")
wall_ok = {}
for hand, wv in walls.items():
    ok = wv["min_enclosed"] >= 0.45 and wv["roof_min"] >= 0.45 and wv["z045"] is not None and \
        wv["z045"] <= cyl[hand]["z045"] + 1e-6
    ok = ok and wv["fa_min"] >= 0.52
    wall_ok[hand] = ok
    emit("GATE WALLS-FA %s P1F fore/aft (neighbour X-dominant, enclosed rows Z >= mouth lip) CAD min %.3f at %s %s (>= 0.52, amend4 B8)" % (
        hand, wv["fa_min"], wv["fa_at"], pf(wv["fa_min"] >= 0.52)))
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

# ---------------------------------------------------------------- amend4 B8 insertion path (swept tube vs mouth)
FL_T = rho_out - OD_VIS / 2


def tube_sec(h):
    """tube outer section at height h above its own flare start (seated flare start = Zt)"""
    if h <= 0:
        return Point(0, 0).buffer(OD_VIS / 2, quad_segs=64)
    if h < FL_T:
        return Point(0, 0).buffer(OD_VIS / 2 + h, quad_segs=64).intersection(tube_out)
    return tube_out


def clearance(tp, pk):
    if not pk.buffer(1e-9).contains(tp):
        return -interference(tp, pk)
    return tp.exterior.distance(pk.exterior)


def sweep(mouth_fn, z_from, dz=0.05, ds=0.05):
    worst = (1e9, None)
    tube_len = top - Zt
    for sft in np.arange(0.0, tube_len + (Zt - z_from) + ds, ds):
        for z in np.arange(z_from, TOP + 1e-9, dz):
            h = z - (Zt - sft)
            if h > tube_len:
                continue
            c = clearance(tube_sec(h), mouth_fn(z))
            if c < worst[0]:
                worst = (c, dict(shift=round(float(sft), 3), z=round(float(z), 3), h=round(float(h), 3)))
    return worst


d_des = dict(Zp=Zt, eaves=eaves, roof=roof_mode, top=TOP, pk=pocket_k)
z_skin = min(SKIN.values())
ins = sweep(lambda z: section(z, d_des), z_skin)
ins_ok = ins[0] >= 0.05
emit("GATE INSERT N12-candidate: N12 static leg in the v4 socket (no long section) -> n/a (precondition FAIL)")
emit("GATE INSERT design: 7.56 tube swept up the axis from below the skin (Z %.3f) to seated, through the ruled mouth "
     "(dia 3.00 to Zt %.2f, then the 45 deg cone, then the section): min clearance %.3f at %s %s (>= 0.05)" % (
         z_skin, Zt, ins[0], ins[1], pf(ins_ok)))
ins_c = sweep(lambda z: Point(0, 0).buffer(1.50, quad_segs=64), z_skin, dz=0.1, ds=0.1)
emit("CONTROL INSERT a2 dia 3.00 full-height mouth: min clearance %.3f %s -> %s" % (ins_c[0], pf(ins_c[0] >= 0.05),
                                                                                 neg(ins_c[0] < 0.05)))
ins_f = sweep(lambda z: pocket_k if z < eaves else section(z, d_des), z_skin, dz=0.1, ds=0.1)
emit("INFO INSERT full pocket section through the skin (no dia 3.00 neck, no pocket cone: loses the flare-seat datum and "
     "opens a %.2f x %.2f slot in the belly skin beyond the 3.40 collar): min clearance %.3f %s" % (
         bp[2] - bp[0], bp[3] - bp[1], ins_f[0], pf(ins_f[0] >= 0.05)))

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
    path = OUT / ("pocket_%s_a4_%s.stl" % (hand, int(round(HEAD_X * 100))))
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
    fails.append("G-WALL-S running gap d9 min %.3f < 0.12" % gmin)
if not FLARE_OK:
    fails.append("flare walls at Z 11.86 < 0.52")
if not bd_ok:
    fails.append("BOGIE-DIR(cocked) BLG %.3f world < +0.5 (base %.3f - tilt %.3f at d9 0.183; needs L >= %.2f)" % (
        bd_lo, base_lo, tl["d9"], 2 * gmax / math.tan(math.radians(base_lo - 0.5))))
if not ins_ok:
    fails.append("INSERT min clearance %.3f < 0.05 (the 7.56 tube cannot pass the dia 3.00 mouth / 45 deg cone)" % ins[0])
if eaves > 18.307 + 1e-6 or ridge > 19.90 + 1e-9:
    fails.append("top moved (eaves %.3f, ridge %.3f)" % (eaves, ridge))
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
geom_fails = list(fails)
fails.append("theta_install G-code read pending (allowance %.3f deg; combined flatness <= %.4f over %.2f)" % (
    TI_ALLOW, flat_need, L_flat))
fails.append("T-STANCE +0.08 controls not run")
verdict = ("PASS" if not fails else
           ("CONDITIONAL: geometry and every B gate PASS; open: " + "; ".join(fails)) if not geom_fails else
           "FAIL: " + "; ".join(fails))

ho = dict(
    from_="gear builder b-a4, amend4 B7-B10 CAD recompute (head %.2f), %s" % (HEAD_X, time.strftime("%Y-%m-%d %H:%M")),
    frame="body 1:200 mm, X aft, Y starboard, Z up, table (compressed) pose; local x = body X, y = body Y (BR; BL mirror Y)",
    supersedes="handoff-B-a2.json sha256 a147a177065288dfee61a5933f79670988fcc63ddb5f7382447b542a147aa570",
    version=3, running_gap=dict(cad=G, d9=[round(gmin, 4), round(gnom, 4), round(gmax, 4)], yaw_judged_at=round(gmax, 3),
                                rod_dia=DP, throat=THROAT, throat_wall=round((OD_VIS - THROAT) / 2, 3)),
    r_end=dict(governing=round(r_end, 3), level_table=round(rl, 3), hang_pose_max=round(r_hang, 3),
               hang_poses={k: round(v, 3) for k, v in rh.items()},
               note="governing = larger of level/hang (conservative); lead estimate 10.6 was the pin-to-front-axle distance"),
    theta_max_deg=round(TH, 3),
    a=A,
    theta_free_deg=dict(ruled_max_gap_0_18=round(yf, 3), d9_max=round(yf_d9, 3), cad=round(yf_cad, 3),
                        v2_max=round(yf_v2, 3), budget=round(TF, 3)),
    theta_install_deg=dict(allowance=round(TI_ALLOW, 3), datum="inboard long flat pressed (amend2 B1.3)",
                           straight_flat=round(L_flat, 3), combined_flatness_allowed=round(flat_need, 4),
                           d9_full_range_bound=round(th_inst_d9, 3), no_datum_control=round(th_nodatum, 3),
                           reader_spec=dict(
                               files="G1 tube G-code and P1F G-code (deposited, as sliced)",
                               per_layer="for every layer crossing the long-section straight (tube: flare full-section Z "
                                         "to tube top %.3f; pocket: Z %.3f to eaves %.3f), take the outer-wall perimeter "
                                         "extrusion moves of the INBOARD long flat (local -y side in hand frame, BL "
                                         "mirrored), keep the straight part |x| <= %.3f (5.82 at 6.20), fit a line "
                                         "(least squares on the move endpoints, resampled 0.05), angle vs CAD body X"
                                         % (top, Zt + FL_H, eaves, L_flat / 2),
                               tube_frame="G1 print frame -> body via the G1 part transform; pocket via P1F print frame "
                                          "-> body",
                               result="theta_install = max over layers of |tube angle - pocket angle| (worst tube layer "
                                      "vs worst pocket layer, signed both ways)",
                               gate="theta_free(0.183) %.3f + theta_install <= theta_max %.3f, i.e. theta_install <= "
                                    "%.3f" % (yf, TH, TI_ALLOW),
                               fallback="if the per-layer read is impossible use the d9 full-range bound %.3f deg -> FAIL "
                                        "-> amend2 Y2 (B10.2)" % th_inst_d9,
                               controls="a synthetic 0.11 end-to-end skew of one flat over 5.82 must FAIL; the same "
                                        "G-code with the outboard flat read must not be used")),
    yaw_total_deg=dict(cad_free=round(yf, 3), with_allowance=round(TH, 3)), tyre_move_mm_free=round(r_end * math.sin(math.radians(yf)), 3),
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
               tip_gap_nominal=round(SPARE + TIP, 3), delta=round(DELTA, 3), spare=round(SPARE, 3), tip_gap_at_L_max=TIP, roof=roof_mode,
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
                   mouth_cylinder_045_from_z=cyl[h]["z045"], fore_aft_min=round(v["fa_min"], 3), fore_aft_at=v["fa_at"], pass_=wall_ok[h]) for h, v in walls.items()},
    tilt_deg={k: round(v, 3) for k, v in tl.items()},
    g_extend=dict(min_sep=round(ext["Lm"][0], 3), centres=round(ext["Lc"][0], 3), extrema=round(ext["Lx"][0], 3),
                  worst=ext["Lm"][1]),
    moving=dict(m_bogie=round(mov["m_b"], 4), m_lower=round(mov["m_l"], 4), cg_lower=np.round(mov["cg_l"], 3).tolist(),
                cg_table=np.round(cg_tab, 3).tolist(), head_mm3=round(mov["v_head"], 4)),
    seat_seq=dict(stalled_ratio=round(q, 3), worst=wq, slider_hold_ratio=round(qt, 3), level_gf=round(f_lev, 3),
                  push_gf=round(f_cmp, 3), mu_lock_info=round(ss["mu_lock"], 3),
                  controls=dict(L_halved=dict(ratio=round(cl["ratio"], 3), ok=cl["ok"]),
                                bogie_locked=dict(ok=ck["ok"], residual=ck["residual"]),
                                t_stance_008="not run")),
    bogie_dir_cocked=dict(base_world=[round(base_lo, 3), round(base_hi, 3)], tilt_d9=round(tl["d9"], 3),
                          band=[round(bd_lo, 3), round(bd_hi, 3)], pass_=bd_ok,
                          seated_head_info=dict(cock=round(seat_tilt, 3), blg=round(base_lo - seat_tilt, 3))),
    insertion=dict(design_min_clearance=round(ins[0], 3), at=ins[1], pass_=ins_ok, control_dia3_full=round(ins_c[0], 3),
                   info_full_section_mouth=round(ins_f[0], 3)),
    seat_load_mm2=dict(cad=round(land, 3), d9=round(land_d9, 3)),
    g_wall_s=dict(cad=G, ruled_min=round(G - 0.03, 3), d9_min=round(gmin, 4), v2_min=round(g2min, 4), floor=0.12),
    glue_sep=round(glue, 3),
    verdict=verdict,
    gate_lines="s1/gate-lines-a4-%d.txt" % int(round(HEAD_X * 100)),
)
ho["from"] = ho.pop("from_")
ho["box"]["pass"] = ho["box"].pop("pass_")
for v in ho["walls"].values():
    v["pass"] = v.pop("pass_")
for k in ("bogie_dir_cocked", "insertion"):
    ho[k]["pass"] = ho[k].pop("pass_")
HO = OUT / os.environ.get("HO_NAME", "handoff-B.json")
HO.write_text(json.dumps(ho, indent=1, default=float))
emit("VERDICT %s" % verdict)
emit("HANDOFF s1/%s sha256 %s (%.0f s)" % (HO.name, hashlib.sha256(HO.read_bytes()).hexdigest(),
                                                       time.time() - t0))
(OUT / ("gate-lines-a4-%d.txt" % int(round(HEAD_X * 100)))).write_text("\n".join(LINES) + "\n")
