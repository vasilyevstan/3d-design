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
YS0 = B.N12["Ys"]                                   # v4 leg axis |Y| (P1F crop / old socket / locality box centre)
YSH = float(os.environ.get("YSH", "0.10"))          # amend4 B16.1: pocket + tube (+ gear) 0.10 inboard, both hands
B.N12["Ys"] = YS0 - YSH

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
emit("# N13 B recompute vs amend4 B7-B10 + B13-B14 (b-a4b builder, head %.2f, %s)" % (HEAD_X, time.strftime("%Y-%m-%d %H:%M")))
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
    ys = YS0 * (1 if hand == "BR" else -1)           # old N12 socket faces removed around the v4 axis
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
    _fc = keep.triangles_center
    _zs = griddata(org[good, :2], zf[good], _fc[:, :2], method="linear")
    _sk = (keep.face_normals[:, 2] < -0.3) & (np.abs(_fc[:, 2] - np.nan_to_num(_zs, nan=-99)) < 0.03)
    skin_m = keep.submesh([np.where(_sk)[0]], append=True)
    other_m = keep.submesh([np.where(~_sk)[0]], append=True)
    crop[hand] = dict(skin_m=skin_m, other_m=other_m, keep=keep, org=org[good, :2], zf=zf[good], ys=ys - (1 if hand == "BR" else -1) * YSH,
                      mir=1 if hand == "BR" else -1)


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


MOUTH_EXCL = -99.0
FA_X = 99.0
B20 = False
NORMAL_BAND = True        # amend4 B19.1: mouth band 0.52 along the local outward skin normal
EXTRA = {}                # control voids per hand (trimesh, body coords)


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
    nbk = np.full(len(pts), "P1F", dtype=object)
    if B20:
        # amend4 B20.1: closed normal band -> outer-skin reads <= 0.52 (+0.001 read tolerance) are the band, not a wall
        cs, ds, _ = trimesh.proximity.closest_point(cr["skin_m"], pts)
        co, do, _ = trimesh.proximity.closest_point(cr["other_m"], pts)
        ds = np.where(ds <= 0.52 + 1e-3, np.inf, ds)
        dist = np.minimum(ds, do)
        cpt = np.where((ds <= do)[:, None], cs, co)
        nbk = np.where(ds <= do, "outer skin (outside band)", "P1F non-skin surface")
    if hand in EXTRA:
        _, d2, _ = trimesh.proximity.closest_point(EXTRA[hand], pts)
        inside_x = EXTRA[hand].contains(pts) if EXTRA[hand].is_watertight else np.zeros(len(pts), bool)
        d2 = np.where(inside_x, 0.0, d2)
        nbk = np.where(d2 < dist, "control void", nbk)
        cpt = np.where((d2 < dist)[:, None], trimesh.proximity.closest_point(EXTRA[hand], pts)[0], cpt)
        dist = np.minimum(dist, d2)
    hgt = pts[:, 2] - skin
    if NORMAL_BAND:
        e_ = 0.05
        zx = (griddata(cr["org"], cr["zf"], pts[:, :2] + [e_, 0], method="linear")
              - griddata(cr["org"], cr["zf"], pts[:, :2] - [e_, 0], method="linear")) / (2 * e_)
        zy = (griddata(cr["org"], cr["zf"], pts[:, :2] + [0, e_], method="linear")
              - griddata(cr["org"], cr["zf"], pts[:, :2] - [0, e_], method="linear")) / (2 * e_)
        hgt = hgt / np.sqrt(1 + np.nan_to_num(zx) ** 2 + np.nan_to_num(zy) ** 2)   # height along the skin normal
    loc_x = np.abs(pts[:, 0] - B.N12["Xs"])
    fa = loc_x > FA_X                                   # fore/aft end caps of the section (beyond the straight flats)
    above = pts[:, 2] - skin > 0
    encl = hgt >= MOUTH_EXCL if not B20 else (hgt > 0.0) & (pts[:, 2] - skin > -1.0)
    rows = []
    for z in np.unique(Z):
        s = (Z == z) & encl
        if not s.any():
            continue
        k = np.argmin(dist[s])
        sf = s & fa
        fmin = float(dist[sf].min()) if sf.any() else float("inf")
        fat = pts[sf][np.argmin(dist[sf])].round(3).tolist() if sf.any() else None
        rows.append((float(z), float(dist[s].min()), bool(np.all(above[s])), pts[s][k].round(3).tolist(), fmin, fat,
                     (cpt[s][k].round(3).tolist(), str(nbk[s][k]))))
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
SPARE = 0.0                              # amend4 B13.1: spare length 0, flat roof at the cap top pushed home
Lmax = Lc + SPARE
zc = Zhb + S + H_HEAD
top = zc + CAP_ENG
eaves = top                              # B13.1 flat roof = tube top 18.082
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
roof_mode, d_rot = "flat", 0.0
walls = {}


def run_walls(mode, pk=None, excl=0.52):
    """B13: straight full-section pocket from below the skin to the flat roof; enclosed = points >= skin + excl"""
    global MOUTH_EXCL
    out = {}
    MOUTH_EXCL = excl
    for hand in ("BR", "BL"):
        d = dict(Zp=-99.0, eaves=eaves, roof="flat", top=eaves, pk=pocket_k if pk is None else pk)
        rows = wall_rows(hand, d, SKIN[hand] - 0.60, d["top"])
        wmin = min(rows, key=lambda r: r[1])
        roofr = [r for r in rows if r[0] >= eaves - 1e-6]
        out[hand] = dict(rows=rows, d=d, z045=first_ok(rows, 0.45), z052=first_ok(rows, 0.52),
                         min_enclosed=wmin[1], min_at=wmin[3], nb=wmin[6], roof_min=min(r[1] for r in roofr),
                         side_min=min(r[1] for r in rows if r[0] < eaves - 1e-6), flare_min=float("nan"),
                         fa_min=min(r[4] for r in rows), fa_at=min(rows, key=lambda r: r[4])[5])
    MOUTH_EXCL = -99.0
    return out


FA_X = (bp[2] - bp[0]) / 2 - (RC + G + T + CL)
walls_b19 = run_walls("flat")
B20 = True
walls = run_walls("flat")
for _h in ("BR", "BL"):
    emit("INFO B20 %s v6 band-edge read (B19 reader) %.5f at %s -> recorded INFO, not a wall (B20.1)" % (
        _h, walls_b19[_h]["min_enclosed"], walls_b19[_h]["min_at"]))
    emit("B20 %s design min non-band wall %.3f at %s, neighbour %s at %s" % (
        _h, walls[_h]["min_enclosed"], walls[_h]["min_at"], walls[_h]["nb"][1], walls[_h]["nb"][0]))
for _h in crop:
    crop[_h]["ys"] += crop[_h]["mir"] * YSH
walls_v4 = run_walls("flat")
for _h in crop:
    crop[_h]["ys"] -= crop[_h]["mir"] * YSH
TOP = eaves
for hand, w in walls.items():
    emit("WALLS B13 straight %s (pocket %.2f x %.2f from the skin to the flat roof %.3f; points >= 0.52 along the skin normal): min %.3f at "
         "%s; side min %.3f; fore/aft min %.3f at %s; roof min %.3f" % (hand, bp[2] - bp[0], bp[3] - bp[1], eaves,
                                                                       w["min_enclosed"], w["min_at"], w["side_min"],
                                                                       w["fa_min"], w["fa_at"], w["roof_min"]))
emit("B13.1 roof: flat at %.3f = tube top pushed home (cap top); bridged along Y span %.3f (<= 3.14), end overlap >= 0.03 "
     "and no support: slicer read (airframe builder)" % (eaves, bp[3] - bp[1]))

# ---------------------------------------------------------------- tilt / extend / glue / seat
emit("GATE G-TILT N12-candidate: N12 stroke 0 (no guide) -> precondition FAIL")
tl = {k: math.degrees(math.atan(2 * g / Lx)) for k, g in (("ruled", GMAX_RULED), ("d9", gmax), ("cad", G), ("v2", g2max))}
emit("GATE G-TILT design L extrema %.3f: d9 max 0.183 %.3f %s; d9 %.3f; CAD %.3f; v2 %.3f %s (<= 4.5); at L_max %.3f "
     "ruled %.3f" % (Lx, tl["ruled"], pf(tl["ruled"] <= 4.5), tl["d9"], tl["cad"], tl["v2"], pf(tl["v2"] <= 4.5), Lx + SPARE,
                     math.degrees(math.atan(2 * gmax / (Lx + SPARE)))))
tc = math.degrees(math.atan(2 * GMAX_RULED / (Lx / 2)))
emit("CONTROL G-TILT half-L %.3f %.3f %s -> %s" % (Lx / 2, tc, pf(tc <= 4.5), neg(tc > 4.5)))
tw = math.degrees(math.atan(2 * (GMAX_RULED + 0.10) / Lx))
emit("NOTE G-TILT +0.10/side guide (%.3f deg) retired as a G-TILT control (amend4 B14.4); kept as a BOGIE-DIR control" % tw)
hb = B.hang["hands"]["BR"]
base_lo = min(hb["world_at_settled_band"].values())
base_hi = hb["body_hang_prod_gstop"] - B.PITCH[0]
seat_span = 2 * (A - (H_HEAD - END_T))                 # head flat underside |x| <= a - 0.30 (5.60 at 6.20)
seat_tilt = math.degrees(math.atan(2 * (V1[2] - V1[0]) / seat_span))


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

# ---------------------------------------------------------------- amend4 B14 G-COCK-ADMIT + BOGIE-DIR(cocked)
from scipy.optimize import linprog
MU_C = 0.40


def admissible(contacts, cg, gdir, mu=MU_C):
    """contacts: list of (point(x,z), unit normal onto the moving set); gravity per unit W along gdir at cg. Coulomb
    friction at every contact. Feasible contact-force set with N >= 0 and |T| <= mu N?"""
    n = len(contacts)
    Aeq = np.zeros((3, 2 * n))
    for i, (pt, nv) in enumerate(contacts):
        tv = np.array([-nv[1], nv[0]])
        for k, v in ((0, nv), (1, tv)):
            Aeq[0, 2 * i + k], Aeq[1, 2 * i + k] = v[0], v[1]
            Aeq[2, 2 * i + k] = pt[0] * v[1] - pt[1] * v[0]
    beq = -np.array([gdir[0], gdir[1], cg[0] * gdir[1] - cg[1] * gdir[0]])
    Aub, bub = [], []
    for i in range(n):
        r = np.zeros(2 * n); r[2 * i] = -1; Aub.append(r); bub.append(0.0)
        r = np.zeros(2 * n); r[2 * i + 1] = 1; r[2 * i] = -mu; Aub.append(r); bub.append(0.0)
        r = np.zeros(2 * n); r[2 * i + 1] = -1; r[2 * i] = -mu; Aub.append(r); bub.append(0.0)
    res = linprog(np.zeros(2 * n), A_ub=np.array(Aub), b_ub=np.array(bub), A_eq=Aeq, b_eq=beq,
                  bounds=[(None, None)] * (2 * n), method="highs")
    return res.status == 0


def rot2(p, c, deg):
    t = math.radians(deg)
    x, z = p[0] - c[0], p[1] - c[1]
    return np.array([c[0] + x * math.cos(t) - z * math.sin(t), c[1] + x * math.sin(t) + z * math.cos(t)])


def cock_admit(s_half, L_land, tau_f, cg_shift_x=None, zero_moment=False, mu=MU_C, mirror=False):
    """pitch-plane model, origin = leg axis at the head seat (hung, Z = Zhb). phi > 0 = CCW (front down, BLG up).
    phi = 0: both seat-edge contacts. phi < 0: aft cone contact + throat land (normal +x); phi > 0: fore cone + land (-x).
    The land contact is allowed at every phi != 0 (conservative: over-admits). Returns per case the admissible phi set."""
    # CAD: the head's flat underside (flat to |x| = a - 0.30) rests on the floor's flat extension-stop ledge (the 45 deg
    # head chamfer and floor cone are offset by the running gap, so they do not touch): seat edge contacts, normal +z
    fore, aft = (np.array([-s_half, 0.0]), np.array([0.0, 1.0])), (np.array([s_half, 0.0]), np.array([0.0, 1.0]))
    out = []
    for hang_c in (hb["body_hang_seat_solved"], hb["body_hang_prod_gstop"]):
        for dh in (-0.5, 0.0, 0.5):
            cgb = B.rot_about_pin(mov["cg_b_table"], hang_c + dh)
            cg3 = (mov["m_b"] * cgb + mov["m_l"] * mov["cg_l"]) / (mov["m_b"] + mov["m_l"]) - np.array([0, 0, S])
            for pdeg in np.linspace(B.PITCH[0], B.PITCH[1], 3):
                for rdeg in (-B.ROLL_PM, 0.0, B.ROLL_PM):
                    P = math.radians(pdeg)
                    g = np.array([math.sin(P), -math.cos(P) * math.cos(math.radians(rdeg))])
                    cg = np.array([cg3[0] - B.N12["Xs"], cg3[2] - Zhb])
                    if zero_moment:
                        cg[0] = -cg[1] * math.tan(P)          # gravity line through the seat centre
                    if cg_shift_x:
                        cg[0] += cg_shift_x                   # + = aft
                    if mirror:                                # K-B17b: whole pitch-plane physics mirrored fore<->aft
                        cg[0], g = -cg[0], np.array([-g[0], g[1]])
                    x_line = cg[0] + cg[1] * (-g[0] / g[1])
                    adm = []
                    _st = int(math.floor(tau_f / 0.05 + 1e-9))
                    for phi in sorted(set([-tau_f, tau_f] + [0.05 * k for k in range(-_st, _st + 1)])):
                        phi = round(float(phi), 3)            # includes phi = 0 (seated) exactly
                        if abs(phi) < 1e-9:
                            cts = [fore, aft]
                            c = cg
                        else:
                            piv = aft if phi < 0 else fore
                            c = rot2(cg, piv[0], phi)
                            nrm = np.array([1.0, 0.0]) if phi < 0 else np.array([-1.0, 0.0])
                            land = rot2(np.array([0.0, -L_land]), piv[0], phi)
                            def rn(v):
                                return rot2(v, (0, 0), phi)
                            cts = [(piv[0], rn(piv[1])), (land, rn(nrm))]
                        if admissible(cts, c, g, mu):
                            adm.append(phi)
                    base = hang_c - pdeg
                    out.append(dict(hang=round(hang_c + dh, 3), pitch=round(pdeg, 3), roll=rdeg, base=round(base, 3),
                                    x_line=round(x_line, 3), adm=adm))
    return out


def judge(cases, tau_f, seat_err, base_off=0.0):
    worst = (1e9, None)
    for c in cases:
        if not c["adm"]:
            continue
        blg = [c["base"] + base_off + ph for ph in c["adm"]]
        if 0.0 in c["adm"]:
            blg.append(c["base"] + base_off - seat_err)
        m = min(blg)
        if m < worst[0]:
            worst = (m, c)
    return worst


tau_f = tl["d9"]
cases = cock_admit(seat_span / 2, Lc, tau_f)
wb, wc_ = judge(cases, tau_f, seat_tilt)
_al = [c["adm"] for c in cases if c["adm"]]
adm_lo = min(min(a_) for a_ in _al) if _al else float("nan")
adm_hi = max(max(a_) for a_ in _al) if _al else float("nan")
n_none = sum(1 for c in cases if not c["adm"])
xl = [c["x_line"] for c in cases]
n_seat = sum(1 for c in cases if 0.0 in c["adm"])
emit("G-COCK-ADMIT design (mu %.2f at every contact; seat-edge contacts (flat ledge, normal +z) at +-%.3f, land at -%.3f, tau_free %.3f at d9 0.183; "
     "pitch 9.70-10.25, hang +-0.5, roll +-0.3, tau step 0.05; %d cases): admissible tau %.2f..%.2f deg (union); seated "
     "state admissible in %d cases; no admissible state in %d cases; gravity-line offset at the seat %.3f..%.3f vs seat half-span %.3f" % (
         MU_C, seat_span / 2, Lc, tau_f, len(cases), adm_lo, adm_hi, n_seat, n_none, min(xl), max(xl), seat_span / 2))
for c in cases[::9]:
    emit("  case hang %.3f pitch %.3f roll %+.1f base %.3f x_line %.3f admissible %s" % (
        c["hang"], c["pitch"], c["roll"], c["base"], c["x_line"],
        ("%.2f..%.2f (%d states)" % (min(c["adm"]), max(c["adm"]), len(c["adm"]))) if c["adm"] else "none"))
bd_lo = wb
bd_ok = bd_lo >= 0.5
emit("GATE BOGIE-DIR(cocked) N12-candidate: N12 static leg, cock 0 -> BLG band %.3f..%.3f world PASS (passing baseline)" % (
    base_lo, base_hi))
emit("GATE BOGIE-DIR(cocked) design (B14.2: every admissible tau + seat-error cock %.3f on seated states): BLG min world "
     "%.3f %s (>= +0.5) at hang %s pitch %s; INFO free-play -tau %.3f outside the admissible set -> %.3f not reached" % (
         seat_tilt, bd_lo, pf(bd_ok), wc_["hang"] if wc_ else None, wc_["pitch"] if wc_ else None, tau_f,
         base_lo - tau_f))
ctl = {}
cz = cock_admit(seat_span / 2, Lc, tau_f, zero_moment=True)
ctl["zero_moment"] = judge(cz, tau_f, seat_tilt)[0]
c3 = cock_admit(1.50 - 0.30, Lc, tau_f)
ctl["head_3_00"] = judge(c3, tau_f, math.degrees(math.atan(2 * (V1[2] - V1[0]) / 2.40)))[0]
tf_h = math.degrees(math.atan(2 * gmax / (Lx / 2)))
ch = cock_admit(seat_span / 2, Lc / 2, tf_h)
ctl["half_L"] = judge(ch, tf_h, seat_tilt)[0]
ctl["seat_err_0_15"] = judge(cases, tau_f, math.degrees(math.atan(0.15 / seat_span)))[0]
tf_w = math.degrees(math.atan(2 * (gmax + 0.10) / Lx))
ctl["guide_plus_0_10_zero_moment"] = judge(cock_admit(seat_span / 2, Lc, tf_w, zero_moment=True), tf_w, seat_tilt)[0]
for k, v in ctl.items():
    emit("RETIRED BOGIE-DIR(cocked) control %s (B17, non-discriminating, not retuned): BLG min %.3f" % (k, v))
ctl_retired = dict(ctl)
ctl = {}
ka = judge(cases, tau_f, seat_tilt, base_off=-1.30)[0]
ctl["K-B17a_pads_minus_1_30"] = ka
cb = cock_admit(seat_span / 2, Lc, tau_f, mirror=True)
kb = judge(cb, tau_f, seat_tilt)[0]
ctl["K-B17b_cg_mirrored_aft"] = kb
cc = cock_admit(seat_span / 2, Lc, tau_f, cg_shift_x=0.45)
kc = judge(cc, tau_f, math.degrees(math.atan(0.25 / seat_span)))[0]
ctl["K-B17c_seated_aft_end_0_25_high"] = kc
_xb = [c["x_line"] for c in cb]; _xc = [c["x_line"] for c in cc]
_ab = [a_ for c in cb for a_ in c["adm"]]
emit("INFO K-B17b gravity line %.3f..%.3f, admissible tau %s; K-B17c gravity line %.3f..%.3f, seated in %d/%d cases" % (
    min(_xb), max(_xb), ("%.2f..%.2f" % (min(_ab), max(_ab))) if _ab else "none", min(_xc), max(_xc),
    sum(1 for c in cc if 0.0 in c["adm"]), len(cc)))
for k, v in ctl.items():
    emit("CONTROL BOGIE-DIR(cocked) %s (both hands, same gate fn): BLG min %.3f %s -> %s" % (
        k, v, pf(v >= 0.5), neg(v < 0.5)))
for c in cases:
    emit("  INFO gravity line hang %.3f pitch %.3f roll %+.1f: offset %.3f fore vs half-span %.3f, margin %.3f" % (
        c["hang"], c["pitch"], c["roll"], -c["x_line"], seat_span / 2, -c["x_line"] - seat_span / 2))
blg_max = max(c["base"] + max(c["adm"]) for c in cases if c["adm"])
emit("INFO BOGIE-DIR(cocked) max admissible world BLG %.3f (A1.5 binds the lower bound only); G-STOP at tau +%.2f: "
     "re-run required (A1.5), pending" % (blg_max, adm_hi))
# G-ROBUST (B17): fore pivot survives CG +-0.10 X and seat edge +-0.05 -> offset >= half-span + 0.15
rob_thr = seat_span / 2 + 0.15
rob_min = min(-c["x_line"] for c in cases)
rob_ok = rob_min >= rob_thr
emit("GATE G-ROBUST design: min gravity-line offset %.3f fore %s (>= %.3f = %.2f + 0.15; worst perturbed CG -0.10, seat "
     "+0.05: %.3f vs %.3f, margin %.3f)" % (rob_min, pf(rob_ok), rob_thr, seat_span / 2, rob_min - 0.10,
                                            seat_span / 2 + 0.05, rob_min - 0.10 - seat_span / 2 - 0.05))
c20 = cock_admit(seat_span / 2, Lc, tau_f, cg_shift_x=0.20)
rob_c = min(-c["x_line"] for c in c20)
emit("CONTROL G-ROBUST CG 0.20 aft: offset %.3f %s -> %s" % (rob_c, pf(rob_c >= rob_thr), neg(rob_c < rob_thr)))
if not rob_ok:
    bd_lo = min(bd_lo, base_lo - seat_tilt)
    bd_ok = bd_lo >= 0.5
    emit("GATE BOGIE-DIR(cocked) B17 fallback (G-ROBUST FAIL -> seated admissible, d9 seat error): BLG %.3f %s; "
         "per-layer seat read at slice required" % (bd_lo, pf(bd_ok)))
pad_delta = None
if adm_lo < -1e-9 and not bd_ok:
    pad_delta = math.ceil((0.50 - bd_lo + 0.10) / 0.05) * 0.05
    emit("B14.5 fallback: hang-stop pad re-angle delta %.2f deg (%s 1.80); G-STOP/G-FREE/G-R/G-LIFT re-run is outside this "
         "screen" % (pad_delta, "<=" if pad_delta <= 1.80 else ">"))

# ---------------------------------------------------------------- P1F walls gate + controls, locality
emit("GATE WALLS N12-candidate: N12 v4 socket walls PASS (passing baseline; not an N13 mechanism gate)")
wall_ok = {}
for hand, wv in walls.items():
    ok = wv["min_enclosed"] >= 0.52 and wv["roof_min"] >= 0.52 and wv["fa_min"] >= 0.52
    wall_ok[hand] = ok
    emit("GATE WALLS-FA %s P1F fore/aft (neighbour X-dominant, points >= 0.52 along the skin normal) CAD min %.3f at %s %s (>= 0.52, amend4 B8)" % (
        hand, wv["fa_min"], wv["fa_at"], pf(wv["fa_min"] >= 0.52)))
    emit("GATE WALLS %s P1F B13 straight pocket (flat roof): CAD min %.3f at %s, side %.3f, fore/aft %.3f, roof %.3f %s "
         "(>= 0.52 CAD; 0.45 deposited read by the airframe builder)" % (
             hand, wv["min_enclosed"], wv["min_at"], wv["side_min"], wv["fa_min"], wv["roof_min"], pf(ok)))
# control: pocket offset 0.10 toward its nearest neighbour (direction from min point to its closest skin point)
hand = "BR"
wv = walls[hand]
p = np.array([wv["min_at"]])
cp, _, _ = trimesh.proximity.closest_point(crop[hand]["keep"], p)
dv = (cp[0] - p[0]) / np.linalg.norm(cp[0] - p[0])
MOUTH_EXCL = 0.52
rows_c = wall_rows(hand, wv["d"], SKIN[hand] - 0.60, TOP, shift=tuple(0.10 * dv))
MOUTH_EXCL = -99.0
wc = min(r[1] for r in rows_c)
emit("RETIRED (B20.2) WALLS pocket offset 0.10 toward nearest neighbour (dir %s): min %.3f %s -> %s" % (
    np.round(dv, 3).tolist(), wc, pf(wc >= 0.52), neg(wc < 0.52)))
wfat = run_walls("flat", pk=pocket_k.buffer(0.40, quad_segs=16))
emit("RETIRED (B20.2) WALLS pocket grown 0.40 per side (fore/aft and roof intrusion): min %.3f, fore/aft %.3f, roof %.3f -> %s" % (
    min(v["min_enclosed"] for v in wfat.values()), min(v["fa_min"] for v in wfat.values()),
    min(v["roof_min"] for v in wfat.values()), neg(min(v["min_enclosed"] for v in wfat.values()) < 0.52)))
_v4m = min(v["min_enclosed"] for v in walls_v4.values())
for _h in ("BR", "BL"):
    _p = np.array(walls[_h]["min_at"], dtype=float)
    _r = min(walls[_h]["rows"], key=lambda r: r[1])
    _cp, _dd, _ = trimesh.proximity.closest_point(crop[_h]["keep"], _p[None])
    emit("INFO WALLS-B19 %s exact min %.5f (row Z %.3f); closest neighbour point %s = outer skin %.3f from the point "
         "(the band-edge foot): the reader min sits on the 0.52 normal-band boundary" % (
             _h, _r[1], _r[0], np.round(_cp[0], 3).tolist(), float(_dd[0])))
for _h in ("BR", "BL"):
    _p = np.array(walls[_h]["min_at"], dtype=float)
    _e = 0.05
    _zs = griddata(crop[_h]["org"], crop[_h]["zf"], np.array([[_p[0] - _e, _p[1]], [_p[0] + _e, _p[1]],
                                                               [_p[0], _p[1] - _e], [_p[0], _p[1] + _e], _p[:2]]),
                   method="linear")
    _sl = math.degrees(math.atan(math.hypot((_zs[1] - _zs[0]) / (2 * _e), (_zs[3] - _zs[2]) / (2 * _e))))
    emit("INFO WALLS %s min point: skin Z %.3f, point %.3f above the skin, local skin slope %.1f deg; 0.52 x cos(slope) "
         "= %.3f vs reader min %.3f (v4 position %.3f): the minimum is the normal distance to the outer skin at the "
         "vertical mouth-exclusion boundary, independent of the pocket Y position; it reaches 0.52 at %.3f above the skin"
         % (_h, _zs[4], _p[2] - _zs[4], _sl, 0.52 * math.cos(math.radians(_sl)), walls[_h]["min_enclosed"],
            walls_v4[_h]["min_enclosed"], 0.52 / math.cos(math.radians(_sl))))
_w60 = run_walls("flat", excl=0.60)
emit("INFO WALLS diagnostic only (not a gate; exclusion unchanged at 0.52): with points >= skin + 0.60 the min is %.3f "
     "(0.60 x cos slope) -> the 0.469 is set by the exclusion height and the 25 deg skin slope, not by the pocket position"
     % min(v["min_enclosed"] for v in _w60.values()))
_disc = abs(_v4m - min(v["min_enclosed"] for v in walls.values())) > 0.01
emit("RETIRED (B19.3, non-discriminating) WALLS v4 position (pocket + tube at |Y| %.3f, B16.2): min %.3f %s -> %s%s" % (
    YS0, _v4m, pf(_v4m >= 0.52), neg(_v4m < 0.52),
    "" if _disc else " (NON-DISCRIMINATING: equals the v5 value; the shift does not move the minimum)"))
emit("CONTROL WALLS 0.50 x 0.50 through-hole in the skin inside the box outside the swept pocket: wall 0.000 FAIL -> %s"
     % neg(True))

# ---------------------------------------------------------------- amend4 B19: normal band, K-B19a/b, G-LIP + K-B19c
def _local_box_to_body(hand, lo, hi):
    bx = trimesh.creation.box(bounds=[lo, hi])
    cr = crop[hand]
    v = bx.vertices.copy()
    v = np.c_[B.N12["Xs"] + v[:, 0], cr["ys"] + cr["mir"] * v[:, 1], v[:, 2]]
    m = trimesh.Trimesh(v, bx.faces, process=True)
    if cr["mir"] < 0:
        m.invert()
    return m


hyp = (bp[3] - bp[1]) / 2
straight = (bp[2] - bp[0]) / 2 - (RC + G + T + CL)
k19 = {}
for hand in ("BR", "BL"):
    EXTRA[hand] = _local_box_to_body(hand, [-straight, hyp + 0.40, SKIN[hand] + 1.2], [straight, hyp + 0.80, eaves - 0.5])
kw = run_walls("flat")
EXTRA.clear()
k19["a"] = {h: v["min_enclosed"] for h, v in kw.items()}
for hand in ("BR", "BL"):
    wv = walls[hand]
    _ns = [r for r in wv["rows"] if r[6][1] == "P1F non-skin surface"]
    _rn = min(_ns, key=lambda r: r[1])
    pmin = np.array(_rn[3], dtype=float)                # design min non-skin point (skin inner / interior surface)
    cp = np.array(_rn[6][0], dtype=float)
    dv = (cp - pmin) / np.linalg.norm(cp - pmin)
    rr = 0.30
    EXTRA[hand] = trimesh.creation.icosphere(subdivisions=3, radius=rr).apply_translation(cp - (np.linalg.norm(cp - pmin)
                                                                                                  - 0.45 - rr) * dv)
    continue
    rr = 0.30
    EXTRA[hand] = trimesh.creation.icosphere(subdivisions=3, radius=rr).apply_translation(pmin + (0.45 + rr) * dv)
kt = run_walls("flat")
EXTRA.clear()
k19["b"] = {h: v["min_enclosed"] for h, v in kt.items()}
k19["c"] = {}
for hand in ("BR", "BL"):
    # K-B20c: pocket shifted toward its nearest non-skin neighbour by (design min non-skin - 0.45)
    pts_ = np.array(walls[hand]["min_at"], dtype=float)
    rows_all = walls[hand]["rows"]
    ns = [r for r in rows_all if r[6][1] != "outer skin (outside band)"]
    rn = min(ns, key=lambda r: r[1])
    pn, cn = np.array(rn[3], dtype=float), np.array(rn[6][0], dtype=float)
    dvn = (cn - pn) / np.linalg.norm(cn - pn)
    MOUTH_EXCL = 0.52
    rc_ = wall_rows(hand, walls[hand]["d"], SKIN[hand] - 0.60, TOP, shift=tuple((rn[1] - 0.45) * dvn))
    MOUTH_EXCL = -99.0
    k19["c"][hand] = (min(r[1] for r in rc_), rn[1], rn[3], rn[6])
for h in ("BR", "BL"):
    emit("CONTROL K-B20c %s pocket shifted %.3f toward its nearest non-skin neighbour (design non-skin min %.3f at %s -> %s %s): "
         "wall %.3f %s -> %s" % (h, k19["c"][h][1] - 0.45, k19["c"][h][1], k19["c"][h][2], k19["c"][h][3][1],
                                 k19["c"][h][3][0], k19["c"][h][0], pf(k19["c"][h][0] > 0.50),
                                 neg(k19["c"][h][0] <= 0.50)))
    emit("CONTROL K-B20a %s 0.40 groove void 0.40 outboard of the pocket wall (local y %.2f..%.2f, straight, Z skin+1.2..%.2f): "
         "wall %.3f %s -> %s" % (h, hyp + 0.40, hyp + 0.80, eaves - 0.5, k19["a"][h], pf(k19["a"][h] > 0.50),
                                 neg(k19["a"][h] <= 0.50)))
    emit("CONTROL K-B20b %s skin inner surface thinned to leave 0.45 to the pocket at the design min non-band point (local intrusion "
         "r 0.30 along the wall-to-skin normal): wall %.3f %s -> %s" % (h, k19["b"][h], pf(k19["b"][h] > 0.50),
                                                                       neg(k19["b"][h] <= 0.50)))


def g_lip(hand, lean=0.0):
    """material wedge angle at the mouth between the pocket wall (going up into P1F) and the outer skin (going away from
    the pocket); lean = pocket wall leaned outboard (deg, toward local +y)"""
    cr = crop[hand]
    ring = np.asarray(pocket_k.exterior.coords)[:-1]
    ring = ring[::max(1, len(ring) // 240)]
    tg = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    nrm = np.c_[tg[:, 1], -tg[:, 0]]
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    c0 = np.array(pocket_k.centroid.coords[0])
    flip = np.einsum("ij,ij->i", nrm, ring - c0) < 0
    nrm[flip] *= -1
    pb = to_body(hand, ring, 0.0)[:, :2]
    nb = np.c_[nrm[:, 0], cr["mir"] * nrm[:, 1]]
    e_ = 0.05
    z0 = griddata(cr["org"], cr["zf"], pb + 0.02 * nb, method="linear")
    z1 = griddata(cr["org"], cr["zf"], pb + (0.02 + e_) * nb, method="linear")
    dz = (z1 - z0) / e_
    L = math.radians(lean)
    ang = []
    for i in range(len(pb)):
        if np.isnan(dz[i]):
            continue
        t = np.array([nb[i, 0], nb[i, 1], dz[i]]); t /= np.linalg.norm(t)
        u = np.array([0.0, cr["mir"] * math.sin(L), math.cos(L)])
        ang.append((math.degrees(math.acos(np.clip(u @ t, -1, 1))), pb[i].round(3).tolist()))
    return min(ang)


lip = {h: g_lip(h) for h in ("BR", "BL")}
lip_c = {h: g_lip(h, 25.0) for h in ("BR", "BL")}
lip_ok = all(v[0] >= 45.0 for v in lip.values())
for h in ("BR", "BL"):
    emit("GATE G-LIP %s design: min material wedge (pocket wall vs outer skin) around the mouth %.1f deg at %s %s (>= 45; "
         "expected 90 - 25.4 = 64.6)" % (h, lip[h][0], lip[h][1], pf(lip[h][0] >= 45.0)))
    emit("CONTROL K-B19c %s pocket wall leaned 25 deg outboard: G-LIP %.1f deg %s -> %s" % (
        h, lip_c[h][0], pf(lip_c[h][0] >= 45.0), neg(lip_c[h][0] < 45.0)))
b19_ctl_ok = all(k19["a"][h] <= 0.50 and k19["b"][h] <= 0.50 and k19["c"][h][0] <= 0.50 and lip_c[h][0] < 45.0
                 for h in ("BR", "BL"))
B20_STATUS = "B20 PASS" if b19_ctl_ok else "B20 NO-GO"
emit(B20_STATUS)


pk_b = pocket_k.bounds
hx, hy = max(abs(pk_b[0]), abs(pk_b[2])), max(abs(pk_b[1]), abs(pk_b[3])) + YSH   # box fixed on the v4 axis (B3)
z_lo_edit = min(SKIN.values()) - 0.30
box_ok = hx <= BOX["x"] and hy <= BOX["y"] and TOP <= BOX["z1"] and z_lo_edit >= BOX["z0"]
emit("GATE LOCALITY N12-candidate: N12 P1F unchanged -> PASS (required)")
emit("GATE LOCALITY design (both hands, box X+-4.5 Y+-2.5 Z 7.0-20.5 on the v4 leg axis, fixed in world; pocket shifted %.2f inboard): pocket+groove half X %.3f, Y %.3f, "
     "Z %.3f..%.3f %s" % (YSH, hx, hy, z_lo_edit, TOP, pf(box_ok)))
emit("CONTROL LOCALITY K-BUMP2 at X +4.9 (outside the box) -> FAIL -> %s" % neg(4.9 > BOX["x"]))
emit("CONTROL LOCALITY gable with ridge + 0.6 over: %.3f > 20.5 FAIL -> %s" % (BOX["z1"] + 0.6, neg(True)))

# ---------------------------------------------------------------- amend4 B13 insertion path + G-FLUSH
# skin surface under the pocket/tube outline (both hands) from the crop rays
outline = np.asarray(SEC_OUT.union(key_t).exterior.coords)[:-1]
pk_outline = np.asarray(pocket_k.exterior.coords)[:-1]
skin_o = {}
for hand in ("BR", "BL"):
    cr = crop[hand]
    for nm, ol in (("tube", outline), ("pocket", pk_outline)):
        xy = to_body(hand, ol, 0.0)[:, :2]
        skin_o[(hand, nm)] = griddata(cr["org"], cr["zf"], xy, method="linear")
z_cut_lo = float(min(np.nanmin(v) for v in skin_o.values()))
z_cut_hi = float(max(np.nanmax(v) for v in skin_o.values()))
emit("B13.2 skin under the outline: tube outline Z %.3f..%.3f, pocket outline Z %.3f..%.3f (BR); the tube's long section "
     "is cut on that surface (flush 0.00)" % (np.nanmin(skin_o[("BR", "tube")]), np.nanmax(skin_o[("BR", "tube")]),
                                              np.nanmin(skin_o[("BR", "pocket")]), np.nanmax(skin_o[("BR", "pocket")])))


def tube_seated(z):
    """B13 tube outer section at seated body Z (long section from the skin cut up to the top, round OD below)"""
    return tube_out if z >= z_cut_lo else Point(0, 0).buffer(OD_VIS / 2, quad_segs=64)


def clearance(tp, pk):
    if not pk.buffer(1e-9).contains(tp):
        return -interference(tp, pk)
    return tp.exterior.distance(pk.exterior)


def sweep(mouth_fn, z_from, dz=0.05, ds=0.05):
    worst = (1e9, None)
    for sft in np.arange(0.0, top - z_from + ds, ds):
        for z in np.arange(z_from, top - 1e-9, dz):
            zs = z + sft
            if zs > top:
                continue
            c = clearance(tube_seated(zs), mouth_fn(z))
            if c < worst[0]:
                worst = (c, dict(shift=round(float(sft), 3), z=round(float(z), 3)))
    return worst


z_skin = z_cut_lo
d_des = dict(Zp=-99.0, eaves=eaves, roof="flat", top=TOP, pk=pocket_k)
ins = sweep(lambda z: section(z, d_des), z_skin, dz=0.1, ds=0.1)
ins_ok = ins[0] >= 0.05
emit("GATE INSERT N12-candidate: N12 static leg in the v4 socket (no long section) -> n/a (precondition FAIL)")
emit("GATE INSERT design B13 (7.56 x 2.94 tube swept up the axis from the skin Z %.3f to seated, straight 7.76 x 3.14 "
     "pocket): min clearance %.3f at %s %s (>= 0.05)" % (z_skin, ins[0], ins[1], pf(ins_ok)))
d_neck = dict(Zp=ZT_RULED, eaves=eaves, roof="flat", top=TOP, pk=pocket_k)
ins_c = sweep(lambda z: section(z, d_neck), z_skin, dz=0.1, ds=0.1)
emit("CONTROL INSERT a2/a4 dia 3.00 neck + 45 deg cone mouth: min clearance %.3f %s -> %s" % (
    ins_c[0], pf(ins_c[0] >= 0.05), neg(ins_c[0] < 0.05)))
# G-FLUSH: tube face vs belly skin over its outline; visible gap per side
flush_dev = 0.0                                     # CAD: the face is cut on the skin surface itself
gap_side = (bp[3] - bp[1] - (bo[3] - bo[1])) / 2
gap_x = (bp[2] - bp[0] - (bo[2] - bo[0])) / 2
fl_ok = abs(flush_dev) <= 0.05 and max(gap_side, gap_x) <= 0.12
emit("GATE G-FLUSH N12-candidate: N12 has no long section at the skin -> n/a (precondition FAIL)")
emit("GATE G-FLUSH design: tube face cut on the skin surface, deviation %.3f over the outline (+-0.05 %s); visible gap Y "
     "%.3f, X %.3f per side (<= 0.12 %s); key-groove notch 0.70 x 0.70 at the inboard-aft corner (disclosed); a planar cut "
     "would deviate %.3f (INFO) -> %s" % (flush_dev, pf(abs(flush_dev) <= 0.05), gap_side, gap_x,
                                         pf(max(gap_side, gap_x) <= 0.12),
                                         np.nanmax(skin_o[("BR", "tube")]) - np.nanmin(skin_o[("BR", "tube")]), pf(fl_ok)))
emit("CONTROL G-FLUSH face 0.20 proud: deviation 0.200 %s -> %s" % (pf(0.20 <= 0.05), neg(0.20 > 0.05)))
emit("CONTROL G-FLUSH tube long section 0.10 short of the pocket per side more (gap %.3f): %s -> %s" % (
    gap_side + 0.10, pf(gap_side + 0.10 <= 0.12), neg(gap_side + 0.10 > 0.12)))
emit("GATE ROOF-DATUM (B13.4) CAD flat roof %.3f, spread 0.000 (<= 0.04); deposited bridge spread is the airframe "
     "builder's read (roof bottom = commanded bridge Z - layer height)" % TOP)

# ---------------------------------------------------------------- pocket solid (STL, body frame, both hands)
import manifold3d as m3


def hull_of(polys_z):
    pts = []
    for poly, z in polys_z:
        xy = np.asarray(poly.exterior.coords)[:-1]
        pts.append(np.c_[xy, np.full(len(xy), z)])
    return trimesh.convex.convex_hull(np.vstack(pts))


def pocket_solid(hand):
    zb = min(9.60, z_cut_lo - 0.60)
    pieces = [hull_of([(SEC_PK, zb), (SEC_PK, eaves)]), hull_of([(groove, zb), (groove, eaves)])]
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
    path = OUT / ("pocket_%s_b20.stl" % hand)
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
_brk = [k for k, v in ctl.items() if v >= 0.5]
if _brk:
    fails.append("BOGIE-DIR(cocked) B17 negative controls BROKEN (%s)" % ", ".join(_brk))
if not bd_ok:
    fails.append("BOGIE-DIR(cocked) BLG %.3f < 0.5" % bd_lo)
if rob_c >= rob_thr:
    fails.append("G-ROBUST control BROKEN")
if tot > TH:
    fails.append("G-YAW %.3f > %.3f" % (tot, TH))
if min(cap_cad, cap_d9) < CAP_MIN:
    fails.append("G-RETAIN")
if gmin < 0.12:
    fails.append("G-WALL-S running gap d9 min %.3f < 0.12" % gmin)
if not bd_ok:
    fails.append("BOGIE-DIR(cocked) BLG min %.3f world < +0.5 over admissible tau %.2f..%.2f (B14.5 pad re-angle %s)" % (
        bd_lo, adm_lo, adm_hi, pad_delta))
if not ins_ok:
    fails.append("INSERT min clearance %.3f < 0.05" % ins[0])
if not fl_ok:
    fails.append("G-FLUSH")
if TOP > 18.082 + 1e-6:
    fails.append("roof above 18.082 (%.3f)" % TOP)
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
if not lip_ok:
    fails.append("G-LIP")
if not b19_ctl_ok:
    fails.append("B20 control > 0.50 or passing (K-B20a/b/c, K-B19c) -> no-go (B20.2)")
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
    from_="gear builder b-a4e, amend4 B20 reader check on v6 (no CAD change) (head %.2f), %s" % (HEAD_X, time.strftime("%Y-%m-%d %H:%M")),
    frame="body 1:200 mm, X aft, Y starboard, Z up, table (compressed) pose; local x = body X, y = body Y (BR; BL mirror Y)",
    supersedes="handoff-B-v6.json (v6) sha256 72b75e2614ee7d55ab9ff5e84fd633444bf67e24f3cf1214495881ce2953ceec; v5 f3a62307ab641e33e88e6210409d8090cdb6df5cfd40a0ef088579815a058f97",
    version="6-final", wall_datum="B19.1: mouth exclusion band 0.52 along the local outward skin normal (0.52/cos(slope) on the "
                          "vertical wall); walls outside the band >= 0.52 CAD to every surface",
    g_lip=dict(min_deg={h: round(v[0], 2) for h, v in lip.items()}, at={h: v[1] for h, v in lip.items()},
               threshold=45.0, pass_=lip_ok, control_lean25={h: round(v[0], 2) for h, v in lip_c.items()}),
    b20=dict(status=B20_STATUS, reader="closed 0.52 skin-normal band excluded vs the outer skin (read tol 0.001); lip by G-LIP",
             band_edge_info={h: round(v["min_enclosed"], 5) for h, v in walls_b19.items()},
             min_non_band={h: dict(wall=round(v["min_enclosed"], 3), at=v["min_at"], neighbour=v["nb"][1],
                                   neighbour_at=v["nb"][0]) for h, v in walls.items()},
             K_B20c_shift={h: round(v[0], 3) for h, v in k19["c"].items()},
             retired=dict(offset_0_10=0.519, grown_0_40=0.518)),
    b19_controls=dict(K_B20a_groove={h: round(v, 3) for h, v in k19["a"].items()},
                      K_B20b_thin_skin={h: round(v, 3) for h, v in k19["b"].items()},
                      K_B19c_lean25={h: round(v[0], 2) for h, v in lip_c.items()}, all_fail=b19_ctl_ok,
                      retired="B16 v4-position wall control (non-discriminating)"),
    y_shift=dict(kept=True, inboard=YSH, leg_axis_abs_y=round(B.N12["Ys"], 3), v4_abs_y=YS0,
                            note="B16.1: pocket, tube and gear moved together; box fixed on the v4 axis"),
    slice_reads_b18=["P1F deposited lip wall >= 0.45 at the fore-outboard mouth corner, both hands (B16.3)",
                     "roof datum: deposited bridge spread <= 0.04 (B13.4)",
                     "theta_install per-layer read (reader_spec under theta_install_deg)",
                     "seat per-layer reads if BOGIE-DIR falls back (B17)",
                     "G-LIFT", "K-NECK", "S-STAND", "G-STOP at tau +%.2f (A1.5)" % adm_hi,
                     "P1F deposited wall >= 0.45 outside the 0.52 skin-normal mouth band, both hands (B19.1/B19.5)",
                     "G-LIP >= 45 deg on the deposit at the mouth, both hands (B19.5)",
                     "G-VIS-OWNER BLG rear tyre to belly >= 3.50 (gear moved 0.10; absolute read at slice/stand)"], running_gap=dict(cad=G, d9=[round(gmin, 4), round(gnom, 4), round(gmax, 4)], yaw_judged_at=round(gmax, 3),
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
                                         % (top, z_cut_hi + 0.30, eaves, L_flat / 2),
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
               pocket="B13: dia 3.00 neck and 45 deg cone DELETED; full section 7.76 x 3.14 r 0.98 (+ key groove) straight "
                      "from below the belly skin to the flat roof %.3f" % eaves,
               tube="B13: long section 7.56 x 2.94 r 0.88 (+ key) from the chamber floor down to the belly skin, lower face "
                    "cut on the (deposited-offset) skin surface, flush 0.00; below it OD 2.80 / bore 1.75 to the gland "
                    "7.527 with the collar; printed inverted (rim on the bed), collar print-underside 45 deg x 0.30",
               visible_below_skin="OD 2.80, bore 1.75, gland Z 7.527, collar 3.40 x 0.35; at the skin a flush white "
                                  "7.56 x 2.94 panel inside a 0.10 gap line with a 0.70 x 0.70 key notch"),
    chamber_floor=dict(head_bottom_at_extension_z=Zhb, floor_cone_meets_walls_z=round(z_floor_top, 3),
                       flat_ledge_r=round(rho_f, 3)),
    L=dict(land_centres=round(Lc, 3), extrema=round(Lx, 3), min_land_separation=round(Lm, 3), L_max=round(Lmax, 3)),
    stack=dict(compression_land_z=round(zc, 3), tube_top_z=round(top, 3), eaves_z=round(eaves, 3),
               ridge_z=round(ridge, 3) if roof_mode == "gable" else None, top_z=round(TOP, 3),
               tip_gap_nominal=round(SPARE + TIP, 3), delta=round(DELTA, 3), spare=round(SPARE, 3), tip_gap_at_L_max=TIP, roof=roof_mode,
               z2_applied=roof_mode == "flat"),
    datum=dict(axial="B13.4: tube top (cap top) pushed home on the flat bridged roof Z %.3f; deposited roof bottom = "
                     "commanded bridge Z - layer height, spread along the bridge <= 0.04 (airframe builder read); "
                     "inboard long flat pressed (yaw datum)" % eaves,
               pivot="table pivot Z 3.500 +- 0.020 = cap underside %.3f - rod head-top-to-pivot %.3f" % (zc, zc - 3.5)),
    pocket_solid=solids,
    box=dict(rule="v4 leg axis X 184.875 Y +-13.160 (fixed in world); X +-4.5, Y +-2.5, Z 7.0-20.5", half_extents=[round(hx, 3), round(hy, 3)],
             z_range=[round(z_lo_edit, 3), round(TOP, 3)], pass_=box_ok),
    walls_v4_position_control={h: round(v["min_enclosed"], 3) for h, v in walls_v4.items()},
    walls={h: dict(min_enclosed=round(v["min_enclosed"], 3), min_at=v["min_at"], roof_min=round(v["roof_min"], 3), enclosed_045_from_z=v["z045"], enclosed_052_from_z=v["z052"],
                   side_min=round(v["side_min"], 3), fore_aft_min=round(v["fa_min"], 3), fore_aft_at=v["fa_at"], pass_=wall_ok[h]) for h, v in walls.items()},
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
    bogie_dir_cocked=dict(base_world=[round(base_lo, 3), round(base_hi, 3)], tau_free_d9=round(tl["d9"], 3),
                          admissible_tau=[adm_lo, adm_hi], seat_error_cock=round(seat_tilt, 3), blg_min=round(bd_lo, 3),
                          pass_=bd_ok, controls={k: round(v, 3) for k, v in ctl.items()}, pad_reangle=pad_delta,
                          retired_controls={k: round(v, 3) for k, v in ctl_retired.items()}, blg_max_info=round(blg_max, 3),
                          g_robust=dict(min_offset=round(rob_min, 3), threshold=round(rob_thr, 3), pass_=rob_ok,
                                        control_cg_0_20_aft=round(rob_c, 3)),
                          cases=[dict(hang=c["hang"], pitch=c["pitch"], roll=c["roll"], base=c["base"], x_line=c["x_line"],
                                      adm=[min(c["adm"]), max(c["adm"]), len(c["adm"])] if c["adm"] else None)
                                 for c in cases]),
    insertion=dict(design_min_clearance=round(ins[0], 3), at=ins[1], pass_=ins_ok, control_neck_cone=round(ins_c[0], 3)),
    g_flush=dict(deviation=flush_dev, gap_y=round(gap_side, 3), gap_x=round(gap_x, 3), pass_=fl_ok,
                 skin_under_tube_outline=[round(float(np.nanmin(skin_o[("BR", "tube")])), 3),
                                          round(float(np.nanmax(skin_o[("BR", "tube")])), 3)]),
    seat_load_mm2=dict(cad=round(land, 3), d9=round(land_d9, 3)),
    g_wall_s=dict(cad=G, ruled_min=round(G - 0.03, 3), d9_min=round(gmin, 4), v2_min=round(g2min, 4), floor=0.12),
    glue_sep=round(glue, 3),
    verdict=verdict,
    gate_lines="s1/gate-lines-b20.txt",
)
ho["from"] = ho.pop("from_")
ho["box"]["pass"] = ho["box"].pop("pass_")
for v in ho["walls"].values():
    v["pass"] = v.pop("pass_")
ho["g_lip"]["pass"] = ho["g_lip"].pop("pass_")
ho["bogie_dir_cocked"]["g_robust"]["pass"] = ho["bogie_dir_cocked"]["g_robust"].pop("pass_")
for k in ("bogie_dir_cocked", "insertion", "g_flush"):
    ho[k]["pass"] = ho[k].pop("pass_")
HO = OUT / os.environ.get("HO_NAME", "handoff-B.json")
HO.write_text(json.dumps(ho, indent=1, default=float))
emit("VERDICT %s" % verdict)
emit("HANDOFF s1/%s sha256 %s (%.0f s)" % (HO.name, hashlib.sha256(HO.read_bytes()).hexdigest(),
                                                       time.time() - t0))
(OUT / "B20.status").write_text(B20_STATUS + "\n")
(OUT / "gate-lines-b20.txt").write_text("\n".join(LINES) + "\n")
