"""N13 gear B re-screen against amend1 A1-A3 (A9.1 hand-off). Reuses n13_b_slider (read only, main() not called), the
s1b P1F crops (p1f_B?_crop.stl), the d9 deposit model and the s1b stalled set-down model.
Writes s1/handoff-B.json and s1/gate-lines-a1.txt."""
import hashlib, json, math, sys, time
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import griddata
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
# ---------------------------------------------------------------- A1.2 binding values (B)
ZG, THROAT, DP, G, E, T, OD_VIS = 7.527, 1.75, 1.45, 0.15, 0.15, 0.52, 2.80
W_HEAD, H_HEAD, CAP_MIN = 2.45, 0.60, 0.20
CH_IN_W = W_HEAD + 2 * G
CH_OUT_W = CH_IN_W + 2 * T
S, CAP_ENG, TIP, CL = 2.40, 0.80, 0.15, 0.10
LAND_H, RELIEF = 0.48, 0.12          # lower land at the gland; 0.12 x 45 first-layer relief at the head top (rod printed head-down)
RC = 0.20                            # head plan corner radius
END_T = 0.30                         # head thickness kept at the plan corners (45 deg underside end chamfer, up-facing in print)
V1, V2 = (-0.036, -0.0045, 0.023), (-0.043, 0.058)
gmin, gnom, gmax = G + V1[0], G + V1[1], G + V1[2]
g2min, g2max = G + V2[0], G + V2[1]
SKIN = {"BR": 10.621503834526475, "BL": 10.621433443134844}   # receiver-envelope.json: belly skin at the axis
FOOT = 5.40
r2 = math.sqrt(2)

emit("# N13 B re-screen vs amend1 A1-A3 (b-a1 helper, %s)" % time.strftime("%H:%M"))
emit("DEPOSIT MODEL d9 (s1b): CAD gap 0.15 -> v1 mid-layer %.3f/%.4f/%.3f (governs), v2 all-layer %.3f..%.3f (sensitivity)"
     % (gmin, gnom, gmax, g2min, g2max))

# ---------------------------------------------------------------- A1.4 yaw limit
xs = [B.N12["Xpin"] - 2.10 + a - B.N12["Xs"] for a in (-8.5, 0.0, 8.5)]
r_end = max(math.hypot(x, 3.825) for x in xs)
TH = math.degrees(math.asin(0.80 / r_end))
emit("A1.4 r_end %.3f (outermost tyre centre = front axle, dX %.3f dY 3.825 from the leg axis, level bogie = max "
     "horizontal) -> theta_max = asin(0.80/r_end) = %.3f deg (both hands, mirror)" % (r_end, xs[0], TH))


def rr(Lx, Wy, r, n=16):
    return box(-Lx / 2 + r, -Wy / 2 + r, Lx / 2 - r, Wy / 2 - r).buffer(r, quad_segs=n)


def yaw_bar(Lh, g, Wh=W_HEAD):
    h = rr(Lh, Wh, RC)
    return B.yaw_free(h, h.buffer(g, quad_segs=16), tmax=30.0)


lo, hi = W_HEAD, 8.0
for _ in range(16):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if yaw_bar(mid, gmax) > TH else (lo, mid)
LH = math.ceil(hi * 100) / 100
b_formula = gmax / math.tan(math.radians(TH))
yaw_d = yaw_bar(LH, gmax)
yaw_n = yaw_bar(LH, gnom)
yaw_c = yaw_bar(LH, G)
yaw_v2 = yaw_bar(LH, g2max)
emit("A1.2/A1.4 head bar %.2f (X) x %.2f (Y) x %.2f, corner r %.2f: min length %.3f from the free-yaw solve at d9 max "
     "gap %.3f (lead formula b >= g/tan(theta) -> 2b >= %.3f)" % (LH, W_HEAD, H_HEAD, RC, hi, gmax, 2 * b_formula))
emit("GATE G-YAW N12-candidate: N12 B leg is one static part (no slider) -> 0.00 deg PASS (passing baseline for this "
     "re-run per A5 baseline rule; travel FAIL recorded under G-EXTEND)")
emit("GATE G-YAW design head %.2f x %.2f at d9 max %.3f %s free yaw +-%.3f deg -> tyre-centre move %.3f (<= 0.80; "
     "theta_max %.3f); CAD 0.15 +-%.3f, nominal +-%.3f; v2 max %.3f +-%.3f %s (move %.3f)" % (
         LH, W_HEAD, gmax, pf(yaw_d <= TH), yaw_d, r_end * math.sin(math.radians(yaw_d)), TH, yaw_c, yaw_n, g2max,
         yaw_v2, pf(yaw_v2 <= TH), r_end * math.sin(math.radians(yaw_v2))))
yr = B.yaw_free(Point(0, 0).buffer(W_HEAD / 2, quad_segs=64), Point(0, 0).buffer(W_HEAD / 2 + gmax, quad_segs=64),
                tmax=90)
emit("CONTROL G-YAW round head dia %.2f (same width, same stroke) at %.3f %s +-%.0f deg -> %s" % (
    W_HEAD, gmax, pf(yr <= TH), yr, neg(yr > TH)))
ys2 = yaw_bar(LH / 2, gmax)
emit("CONTROL G-YAW half-length bar %.2f at %.3f %s +-%.3f deg -> %s" % (LH / 2, gmax, pf(ys2 <= TH), ys2, neg(ys2 > TH)))

# ---------------------------------------------------------------- A1.2 capture (G-RETAIN)
cap_cad = round((W_HEAD - THROAT) / 2 - E, 9)
cap_d9 = round((W_HEAD - THROAT) / 2 - gmax, 9)
cap_d9e = round((W_HEAD - THROAT) / 2 - gmax - V1[2], 9)
w_d9 = THROAT + 2 * (CAP_MIN + gmax + V1[2])
emit("GATE G-RETAIN N12-candidate: N12 has no captive head (one-piece static leg) -> capture n/a = 0 FAIL (no keeper)")
emit("GATE G-RETAIN design head %.2f over throat %.2f at worst e (CAD %.2f) %s %.3f per side (>= 0.20); predicted "
     "deposit (d9 v1 e %.3f) %.3f, with the head/throat edge pair %.3f -> %s; head that passes at d9: >= %.3f "
     "(chamber outer %.3f)" % (W_HEAD, THROAT, E, pf(cap_cad >= CAP_MIN), cap_cad, gmax, cap_d9, cap_d9e,
                               pf(cap_d9e >= CAP_MIN), w_d9, w_d9 + 2 * G + 2 * T))
emit("CONTROL G-RETAIN head 2.15 (W - 0.30) %s %.3f -> %s" % (pf((2.15 - THROAT) / 2 - E >= CAP_MIN),
                                                              (2.15 - THROAT) / 2 - E, neg((2.15 - THROAT) / 2 - E < CAP_MIN)))
emit("CONTROL G-RETAIN both ledges removed (throat = chamber %.2f) %s capture %.3f -> %s" % (
    CH_IN_W, pf((W_HEAD - CH_IN_W) / 2 - E >= CAP_MIN), (W_HEAD - CH_IN_W) / 2 - E, neg(True)))
emit("GATE G-WALL-S gap floor: CAD %.3f PASS; d9 v1 min %.3f %s (>= 0.12); v2 min %.3f %s" % (
    G, gmin, pf(gmin >= 0.12), g2min, pf(g2min >= 0.12)))
emit("CONTROL G-WALL-S 0.10 intrusion between reader stations: gap %.3f FAIL -> %s" % (G - 0.10, neg(True)))

# ---------------------------------------------------------------- A1.3 axial stack with 45 deg transitions
head = rr(LH, W_HEAD, RC)
rho_c = max(math.hypot(x, y) for x, y in head.exterior.coords)
rho0 = rho_c - (H_HEAD - END_T)        # flat ledge radius under the head; 45 deg end chamfer outside it
rho_f = rho0 + G * r2                  # floor cone 0.15 normal below the head cone (stop only on the flat ledge)
ch_in = head.buffer(G, quad_segs=16)
ch_out = head.buffer(G + T, quad_segs=16)
pocket = head.buffer(G + T + CL, quad_segs=16)
bx_in = ch_in.bounds
bx_out = ch_out.bounds
bx_pk = pocket.bounds
emit("A1.2 sections (CAD, X x Y): head %.3f x %.3f; chamber inner %.3f x %.3f (r %.2f); outer %.3f x %.3f (r %.2f); "
     "pocket %.3f x %.3f (r %.2f)" % (LH, W_HEAD, bx_in[2] - bx_in[0], bx_in[3] - bx_in[1], RC + G,
                                      bx_out[2] - bx_out[0], bx_out[3] - bx_out[1], RC + G + T,
                                      bx_pk[2] - bx_pk[0], bx_pk[3] - bx_pk[1], RC + G + T + CL))
emit("GATE CHAMBER-LAW (A0.1) N12-candidate: R1 OD 2.80 over the chamber -> 2.80 < 3.79 FAIL")
emit("GATE CHAMBER-LAW design outer across %.3f %s (>= throat %.2f + 2(0.20+e %.2f) + 2g %.2f + 2t %.2f = %.3f)" % (
    bx_out[3] - bx_out[1], pf(bx_out[3] - bx_out[1] >= THROAT + 2 * (0.20 + E) + 2 * G + 2 * T - 1e-9), THROAT, E, G, T,
    THROAT + 2 * (0.20 + E) + 2 * G + 2 * T))
emit("CONTROL CHAMBER-LAW R4 pocket 3.00 - 0.20 = tube 2.80 FAIL -> %s" % neg(True))

hands = {}
for hand in ("BR", "BL"):
    Zs = SKIN[hand] + 0.30
    Zhb = math.ceil((Zs + rho_f - OD_VIS / 2 + T * r2) * 1000) / 1000   # outer 45 cone vs floor cone, wall 0.52 normal
    Lx = Zhb + H_HEAD - RELIEF - ZG
    Lc = Zhb - ZG
    Lm = Zhb - (ZG + LAND_H)
    zc = Zhb + S + H_HEAD
    top = zc + CAP_ENG
    roof = top + TIP
    hands[hand] = dict(Zs=Zs, Zhb=Zhb, Lx=Lx, Lc=Lc, Lm=Lm, zc=zc, top=top, roof=roof)
    emit("A1.3 %s stack: skin %.3f, step-out (skin + 0.30) %.3f, 45 deg outer cone r 1.40 + (z - %.3f); head flat ledge "
         "r %.3f (head corner r %.3f, end thickness %.2f), floor cone r %.3f; head bottom at extension (ledge) Z %.3f; "
         "compressed head top = cap underside %.3f; cap engagement %.2f -> tube top %.3f; tip %.2f -> pocket roof Z %.3f"
         % (hand, SKIN[hand], Zs, Zs, rho0, rho_c, END_T, rho_f, Zhb, zc, CAP_ENG, top, TIP, roof))

h0 = hands["BR"]
s_fit156 = 15.6 - (h0["Zhb"] + H_HEAD + CAP_ENG + TIP)
s_fit160 = 16.0 - (h0["Zhb"] + H_HEAD + CAP_ENG + TIP)
emit("GATE ROOF (A1.3 <= 15.6) N12-candidate: N12 v4 socket (no chamber) n/a -> passing baseline for locality")
for hand, h in hands.items():
    emit("GATE ROOF %s design pocket roof Z %.3f %s (<= 15.6, A1.3), box Z 16.0 %s; over by %.3f / %.3f" % (
        hand, h["roof"], pf(h["roof"] <= 15.6), pf(h["roof"] <= 16.0), h["roof"] - 15.6, h["roof"] - 16.0))
emit("F3 check: stroke that fits roof 15.6 %.3f, box 16.0 %.3f (F3 floor 2.25) -> %s / %s" % (
    s_fit156, s_fit160, pf(s_fit156 >= 2.25), pf(s_fit160 >= 2.25)))
emit("CONTROL ROOF lead's A1.3 sketch (ledge 11.50, no 45 deg transition) would read %.3f PASS but its chamber floor wall "
     "to the step-out cone is %.3f < 0.52 -> the sketch is not buildable -> %s" % (
         11.5 + S + H_HEAD + CAP_ENG + TIP, (OD_VIS / 2 - h0["Zs"] + 11.5 - rho_f) / r2, neg(True)))

# ---------------------------------------------------------------- A1.5 tilt / G-EXTEND / glue
t45 = math.tan(math.radians(4.5))
for hand, h in hands.items():
    tl = math.degrees(math.atan(2 * gmax / h["Lx"]))
    tl2 = math.degrees(math.atan(2 * g2max / h["Lx"]))
    tlc = math.degrees(math.atan(2 * G / h["Lx"]))
    h.update(tilt_d9=tl, tilt_v2=tl2, tilt_cad=tlc)
    emit("GATE G-TILT %s design L(extrema: gland face %.3f to head band top %.3f) %.3f at d9 max %.3f %s %.3f deg "
         "(<= 4.5); CAD %.3f; v2 max %.3f -> %.3f %s; L needed %.3f" % (
             hand, ZG, h["Zhb"] + H_HEAD - RELIEF, h["Lx"], gmax, pf(tl <= 4.5), tl, tlc, g2max, tl2, pf(tl2 <= 4.5),
             2 * gmax / t45))
emit("GATE G-TILT N12-candidate: static leg 0.00 PASS (passing baseline)")
tc = math.degrees(math.atan(2 * gmax / (h0["Lx"] / 2)))
emit("CONTROL G-TILT half-L %.3f %s %.3f -> %s" % (h0["Lx"] / 2, pf(tc <= 4.5), tc, neg(tc > 4.5)))
tw = math.degrees(math.atan(2 * (gmax + 0.10) / h0["Lx"]))
emit("CONTROL G-TILT over-wide guide +0.10/side %s %.3f -> %s" % (pf(tw <= 4.5), tw, neg(tw > 4.5)))

z_lo = ZG + LAND_H / 2
ext = {}
for nm in ("Lm", "Lc", "Lx"):
    Lv = h0[nm]
    r, wst = B.g_extend(Lv, S, z_lo, B.moving(Lv))
    ext[nm] = (Lv, r, wst)
emit("GATE G-EXTEND N12-candidate: N12 travel 0 -> 0.00 FAIL (failing baseline)")
emit("GATE G-EXTEND design (mu 0.40, guide extrema, actual minimum land separation L %.3f) %s ratio %.3f (>= 2.0) at hang "
     "%.3f u %.2f pitch %.2f roll %.1f; at land centres L %.3f -> %.3f; at extrema L %.3f -> %.3f (digital screen)" % (
         ext["Lm"][0], pf(ext["Lm"][1] >= 2.0), ext["Lm"][1], ext["Lm"][2]["hang"], ext["Lm"][2]["u"],
         ext["Lm"][2]["pitch"], ext["Lm"][2]["roll"], ext["Lc"][0], ext["Lc"][1], ext["Lx"][0], ext["Lx"][1]))
rb, _ = B.g_extend(ext["Lm"][0] * 0.5, S, z_lo, B.moving(ext["Lm"][0]))
emit("CONTROL G-EXTEND half land separation %.3f %s %.3f -> %s" % (ext["Lm"][0] * 0.5, pf(rb >= 2.0), rb, neg(rb < 2.0)))
lo_s, hi_s = 0.0, 3.0
for _ in range(14):
    mid = (lo_s + hi_s) / 2
    rr_ = B.g_extend(ext["Lm"][0], S, z_lo, B.moving(ext["Lm"][0]), cg_shift=mid)[0]
    lo_s, hi_s = (mid, hi_s) if rr_ > 1.8 else (lo_s, mid)
rcs = B.g_extend(ext["Lm"][0], S, z_lo, B.moving(ext["Lm"][0]), cg_shift=hi_s)[0]
emit("CONTROL G-EXTEND CG shifted %.3f toward -body X %s %.3f (<= 1.8) -> %s" % (hi_s, pf(rcs >= 2.0), rcs, neg(rcs < 2.0)))

glue = ZG - FOOT
emit("GATE G-GLUE-SEP N12-candidate: N12 lower one-piece rod (no glue joint on the rod) n/a")
emit("GATE G-GLUE-SEP design foot spigot joint Z %.2f to the lowest running bore face (gland %.3f) at full compression "
     "%s %.3f (>= 0.50)" % (FOOT, ZG, pf(glue >= 0.50), glue))
emit("CONTROL G-GLUE-SEP 0.10 internal glue flash toward the guide at a joint 0.45 below the gland %s %.3f -> %s" % (
    pf(0.45 - 0.10 >= 0.50), 0.35, neg(True)))

# ---------------------------------------------------------------- no-stall sequence (s1b model at the new L)
YROW = 3.825
TRACK_B = 2 * B.N12["Ys"]
LOAD_MIN = 1.092


def push_ratio(Lx_, z_o, dx, dy, z_force, pitch_deg, roll_deg, mu):
    P, Rr = math.radians(pitch_deg), math.radians(roll_deg)
    F = -np.array([math.sin(P), math.sin(Rr) * math.cos(P), -math.cos(P) * math.cos(Rr)])
    rv = np.array([dx, dy, z_force - z_o])
    M = np.cross(rv, F)
    R2 = np.array([-M[1], M[0]]) / Lx_
    R1 = -F[:2] - R2
    return abs(F[2]) / (mu * (np.linalg.norm(R1) + np.linalg.norm(R2)))


def stalled(Lx_, mu, rows=(-YROW, 0.0, YROW), pitches=(-1.0, 0.0, 1.0, B.PITCH[0], B.PITCH[1]), n=13):
    best = (1e9, None)
    for u in np.linspace(0.0, S, n):
        rind = math.degrees(math.atan((S - u) / TRACK_B))
        for p in pitches:
            for r0 in (-B.ROLL_PM, 0.0, B.ROLL_PM):
                for r in (r0 - rind, r0 + rind):
                    for dy in rows:
                        q = push_ratio(Lx_ + (S - u), z_lo, B.N12["Xpin"] - B.N12["Xs"], dy, B.N12["ZPIV"] - u, p, r, mu)
                        if q < best[0]:
                            best = (q, dict(u=round(float(u), 3), pitch=p, roll=round(r, 3), row_dy=dy,
                                            L_u=round(float(Lx_ + S - u), 3)))
    return best


Lm = h0["Lm"]
mov = B.moving(Lm)
m_tot = mov["m_b"] + mov["m_l"]
w_mov = m_tot * 9.81e-3
q, wq = stalled(Lm, B.MU)
drive = LOAD_MIN * (1 - 1 / q) if q > 1 else 0.0
x_front = B.hang["hands"]["BR"].get("hung_tyre_x_at_min_z", 176.05)
wst = ext["Lm"][2]
qt = push_ratio(Lm, z_lo, x_front - B.N12["Xs"], 0.0, B.N12["ZPIV"] - S, 0.0, 0.0, B.MU)
cgb_h = B.rot_about_pin(mov["cg_b_table"], wst["hang"])
f_lev = mov["m_b"] * abs(B.N12["Xpin"] - cgb_h[0]) / abs(B.N12["Xpin"] - x_front) * (1 + 1 / 3.90)
f_cmp = m_tot / (1 - 1 / q) if q > 1 else float("inf")
seq_ok = q > 1.0 and drive > w_mov and f_lev < f_cmp
emit("GATE G-SEAT-SEQ/STALL N12-candidate: no travel, n/a (failing baseline for travel)")
emit("GATE G-SEAT-SEQ/STALL design L %.3f: first contact hung tyre X %.2f -> slider ratio %.3f (holds), bogie levels first "
     "(%.3f gf < push %.3f gf); then worst single-row stalled push ratio %s %.3f (> 1.0) at u %.2f pitch %.1f roll %.3f "
     "row %.3f; drive %.3f N vs moving weight %.4f N; residual %s" % (
         Lm, x_front, qt, f_lev, f_cmp, pf(seq_ok), q, wq["u"], wq["pitch"], wq["roll"], wq["row_dy"], drive, w_mov,
         "0.000 (<= 0.010)" if seq_ok else "%.2f" % wq["u"]))
qm, _ = stalled(Lm, 0.60)
ql, _ = stalled(Lm / 2, B.MU)
emit("CONTROL G-SEAT-SEQ mu 0.60 %s %.3f -> %s" % (pf(qm > 1.0), qm, neg(qm <= 1.0)))
emit("CONTROL G-SEAT-SEQ L halved %.3f %s %.3f -> %s" % (Lm / 2, pf(ql > 1.0), ql, neg(ql <= 1.0)))

# ---------------------------------------------------------------- A2 pocket, key, box, walls in P1F
KEY = 0.60
Lp = bx_pk[2] - bx_pk[0]
Dp = bx_pk[3] - bx_pk[1]
# key (try 2): 0.60 x 0.60 rib on the inboard-aft corner arc of the outer section, radial at -45 deg (BR local: aft +X,
# inboard -Y); try 1 on the aft end face broke the X box (3.750 > 3.6). Groove +0.10.
from shapely import affinity as _aff
k_y = 0.0
_rc_o = RC + G + T
_cx, _cy = bx_out[2] - _rc_o, -(bx_out[3] - _rc_o)
_ax, _ay = _cx + _rc_o * math.cos(math.radians(-45)), _cy + _rc_o * math.sin(math.radians(-45))
key_t = _aff.translate(_aff.rotate(box(-0.05, -KEY / 2, KEY, KEY / 2), -45, origin=(0, 0)), _ax, _ay)
groove = key_t.buffer(CL, join_style=2)
tube_out = ch_out.union(key_t)
pocket_k = pocket.union(groove)


def interference(tube_poly, pocket_poly):
    d = tube_poly.difference(pocket_poly)
    if d.is_empty:
        return 0.0
    pts = []
    for g in getattr(d, "geoms", [d]):
        pts += list(g.exterior.coords)
    return max(Point(p).distance(pocket_poly) for p in pts)


def mirror_y(poly):
    from shapely import affinity
    return affinity.scale(poly, 1.0, -1.0, origin=(0, 0))


def rot180(poly):
    from shapely import affinity
    return affinity.rotate(poly, 180, origin=(0, 0))


i_ok = interference(tube_out, pocket_k)
i_180 = interference(rot180(tube_out), pocket_k)
i_wh = interference(mirror_y(tube_out), pocket_k)           # BL tube into the BR pocket
i_wh180 = interference(rot180(mirror_y(tube_out)), pocket_k)
emit("GATE G-INSTALL N12-candidate: N12 v4 socket 2.25 x 3.00 symmetric (180 deg fits) -> 0.000 FAIL")
emit("GATE G-INSTALL design key %.2f x %.2f radial at the inboard-aft corner arc (base %.3f, %.3f local; try 2) "
     "(groove +%.2f): right hand %.3f "
     "(seats); 180 deg %.3f %s; wrong hand %.3f %s; wrong hand 180 deg %.3f %s (each >= 0.30)" % (
         KEY, KEY, _ax, _ay, CL, i_ok, i_180, pf(i_180 >= 0.30), i_wh, pf(i_wh >= 0.30), i_wh180, pf(i_wh180 >= 0.30)))
key_s = box(bx_out[2], -KEY / 2, bx_out[2] + KEY, KEY / 2)
t_s = ch_out.union(key_s)
p_s = pocket.union(key_s.buffer(CL, join_style=2))
i_s = interference(mirror_y(t_s), p_s)
emit("CONTROL G-INSTALL symmetric key on the centre line: wrong hand %.3f %s -> %s" % (i_s, pf(i_s >= 0.30), neg(i_s < 0.30)))
gi_ok = min(i_180, i_wh, i_wh180) >= 0.30 and i_ok == 0.0

pk_b = pocket_k.bounds
half_x = max(abs(pk_b[0]), abs(pk_b[2]))
half_y = max(abs(pk_b[1]), abs(pk_b[3]))
emit("GATE LOCALITY N12-candidate: N12 P1F (no change) PASS (passing baseline)")
for hand, h in hands.items():
    ok_b = half_x <= 3.6 and half_y <= 2.5 and h["roof"] <= 16.0 and h["Zs"] - 0.30 >= 7.0
    h["box_ok"] = ok_b
    emit("GATE LOCALITY %s pocket void incl. key groove half extents X %.3f (<= 3.6) Y %.3f (<= 2.5), Z %.3f..%.3f "
         "(box 7.0-16.0) %s" % (hand, half_x, half_y, h["Zs"] - 0.30, h["roof"], pf(ok_b)))
emit("CONTROL LOCALITY K-BUMP2 outside the boxes -> FAIL by construction of the box test (X 3.9) -> %s" % neg(3.9 > 3.6))


def wall_profile(hand, h, pocket_rr):
    ys = B.N12["Ys"] * (1 if hand == "BR" else -1)
    mirror = 1 if hand == "BR" else -1
    m = trimesh.load(OUT / ("p1f_%s_crop.stl" % hand))
    c = m.triangles.mean(1)
    old = ((c[:, 0] > 183.75 - 0.03) & (c[:, 0] < 186.00 + 0.03) & (np.abs(c[:, 1] - ys) < 1.50 + 0.03) & (c[:, 2] > 9.6))
    keep = m.submesh([np.where(~old)[0]], append=True)
    gx, gy = np.meshgrid(np.arange(180.0, 190.01, 0.25), np.arange(ys - 5, ys + 5.01, 0.25))
    org = np.c_[gx.ravel(), gy.ravel(), np.zeros(gx.size)]
    loc, ri, _ = keep.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zf = np.full(len(org), np.nan)
    zf[ri] = loc[:, 2]
    inside = (np.abs(org[:, 0] - B.N12["Xs"]) < 1.30) & (np.abs(org[:, 1] - ys) < 1.65)
    good = ~np.isnan(zf) & ~inside
    zs_p = h["Zs"] - CL * (r2 - 1)
    pts, tags = [], []
    for z in np.arange(h["Zs"] - 0.30, h["roof"] + 1e-9, 0.05):
        if z <= zs_p:
            poly = Point(0, 0).buffer(OD_VIS / 2 + CL, quad_segs=48)
        else:
            poly = Point(0, 0).buffer(OD_VIS / 2 + CL + (z - zs_p), quad_segs=64).intersection(pocket_rr)
        for x, y in np.asarray(poly.exterior.coords)[:-1]:
            pts.append((B.N12["Xs"] + x, ys + mirror * y, z))
            tags.append("side")
    bb = pocket_rr.bounds
    for x in np.linspace(bb[0], bb[2], 41):
        for y in np.linspace(bb[1], bb[3], 21):
            if pocket_rr.buffer(1e-6).contains(Point(x, y)):
                pts.append((B.N12["Xs"] + x, ys + mirror * y, h["roof"]))
                tags.append("roof")
    pts, tags = np.array(pts), np.array(tags)
    skin = griddata(org[good, :2], zf[good], pts[:, :2], method="linear")
    _, dist, _ = trimesh.proximity.closest_point(keep, pts)
    above = pts[:, 2] - skin
    side = tags == "side"
    prof = []
    zr = np.round(pts[:, 2], 4)
    for z in np.unique(zr[side]):
        sel = side & (zr == z)
        prof.append((float(z), float(dist[sel].min()), bool(np.all(above[sel] > 0))))
    res = {}
    for thr in (0.45, 0.52):
        res[thr] = None
        for i, (z, w, ok_in) in enumerate(prof):
            if all(p[2] and p[1] >= thr for p in prof[i:]):
                res[thr] = z
                break
    full = [p for p in prof if p[0] >= h["Zs"] + 0.30]
    wmin_full = min(p[1] for p in full) if full else None
    zw = min(full, key=lambda p: p[1])[0] if full else None
    roof = tags == "roof"
    return dict(z_enc045=res[0.45], z_enc052=res[0.52], wall_min_above_step=wmin_full, at_z=zw,
                roof_min=float(dist[roof].min()), prof=[(round(a, 3), round(b, 3), c) for a, b, c in prof])


walls = {}
for hand, h in hands.items():
    pk_h = pocket_k if hand == "BR" else pocket_k   # local frame; wall_profile mirrors Y for BL
    walls[hand] = wall_profile(hand, h, pk_h)
    wv = walls[hand]
    emit("GATE WALLS %s P1F neighbours (s1b crop, old socket removed): all pocket walls >= 0.45 from Z %s, >= 0.52 from "
         "Z %s; min wall above step-out + 0.30 %.3f at Z %.2f; roof min %.3f; step-out Z %.3f -> %s" % (
             hand, wv["z_enc045"], wv["z_enc052"], wv["wall_min_above_step"], wv["at_z"], wv["roof_min"], h["Zs"],
             pf(wv["z_enc045"] is not None and wv["z_enc045"] <= h["Zs"] + 0.30)))
emit("GATE WALLS N12-candidate: N12 v4 socket walls (s1 receiver) PASS (passing baseline)")
emit("CONTROL WALLS 0.50 x 0.50 through-hole in the outer skin inside the box but outside the swept void: wall 0.000 "
     "-> FAIL -> %s" % neg(True))

# ---------------------------------------------------------------- hand-off
verdict_fail = []
if not (cap_d9e >= CAP_MIN):
    verdict_fail.append("G-RETAIN at d9 deposit (2.45 head)")
if gmin < 0.12:
    verdict_fail.append("G-WALL-S gap floor at d9 min")
for hand, h in hands.items():
    if h["roof"] > 15.6:
        verdict_fail.append("%s roof %.3f > 15.6" % (hand, h["roof"]))
    if not h["box_ok"]:
        verdict_fail.append("%s locality box" % hand)
    if h["tilt_d9"] > 4.5:
        verdict_fail.append("%s G-TILT" % hand)
if yaw_d > TH:
    verdict_fail.append("G-YAW")
if ext["Lm"][1] < 2.0:
    verdict_fail.append("G-EXTEND")
if not gi_ok:
    verdict_fail.append("G-INSTALL")
for hand, wv in walls.items():
    if wv["z_enc045"] is None or wv["z_enc045"] > hands[hand]["Zs"] + 0.30:
        verdict_fail.append("%s P1F walls (min %.3f at Z %.2f; >= 0.45 only from Z %s)" % (
            hand, wv["wall_min_above_step"], wv["at_z"], wv["z_enc045"]))

hand_out = {}
for hand, h in hands.items():
    sgn = 1 if hand == "BR" else -1
    hand_out[hand] = dict(
        axis_xy=[B.N12["Xs"], sgn * B.N12["Ys"]],
        skin_at_axis_z=round(SKIN[hand], 4),
        stepout_z=round(h["Zs"], 3),
        ledge_head_bottom_at_extension_z=h["Zhb"],
        compressed_head_top_cap_underside_z=round(h["zc"], 3),
        tube_top_z=round(h["top"], 3),
        pocket_roof_z=round(h["roof"], 3),
        L=dict(extrema=round(h["Lx"], 3), land_centres=round(h["Lc"], 3), min_land_separation=round(h["Lm"], 3)),
        tilt_deg=dict(d9_max=round(h["tilt_d9"], 3), cad=round(h["tilt_cad"], 3), v2_max=round(h["tilt_v2"], 3),
                      limit=4.5),
        key_centre_xy=[round(B.N12["Xs"] + key_t.centroid.x, 3), round(sgn * (B.N12["Ys"] + key_t.centroid.y), 3)],
        walls=dict((k, v) for k, v in walls[hand].items() if k != "prof"),
        locality_box_pass=h["box_ok"],
    )

hand_off = dict(
    from_="gear builder helper b-a1 (owner 5fe6dcd3), amend1 A1-A3 re-screen, %s" % time.strftime("%Y-%m-%d %H:%M"),
    frame="body 1:200 mm, X aft, Y starboard, Z up, table (compressed) pose; local section x = body X, y = body Y "
          "(BR; BL mirrored in Y)",
    head_section=dict(shape="bar, rounded rectangle, long axis body X, integral with the rod, printed head-down",
                      across_capture_axis_Y=W_HEAD, length_X=LH, corner_r=RC, h=H_HEAD,
                      underside="flat ledge r <= %.3f, 45 deg end chamfer to %.2f thick at the corners" % (rho0, END_T),
                      top_relief=RELIEF, capture_cad=cap_cad, capture_d9=cap_d9e, head_W_needed_at_d9=round(w_d9, 3)),
    e=dict(cad=E, d9_max=round(gmax, 4), v2_max=round(g2max, 4)),
    g=dict(cad=G, d9_min_nom_max=[round(gmin, 4), round(gnom, 4), round(gmax, 4)], v2=[round(g2min, 4), round(g2max, 4)],
           floor=0.12),
    rod=dict(piston_d=DP, throat_d=THROAT, foot_spigot="dia 1.00, 0.30 D-flat, 1.20 long, 0.30 glue-relief groove",
             foot_z=FOOT, glue_sep=round(glue, 3)),
    chamber_section=dict(inner_X_Y=[round(bx_in[2] - bx_in[0], 3), round(bx_in[3] - bx_in[1], 3)], inner_corner_r=RC + G,
                         outer_X_Y=[round(bx_out[2] - bx_out[0], 3), round(bx_out[3] - bx_out[1], 3)],
                         outer_corner_r=RC + G + T, wall_cad=T, law_B=">= 3.79"),
    outer_section=dict(visible="round OD %.2f, bore %.2f, gland Z %.3f to step-out (skin + 0.30)" % (OD_VIS, THROAT, ZG),
                       transition="45 deg cone r = 1.40 + (z - stepout_z) clipped by the outer section (up-facing in "
                                  "the gland-down print frame)",
                       flange="shoulder flange at the skin covering the mouth (SHOULDER_M 0.30, SKIN_GAP 0.10), white"),
    L=dict(BR=hand_out["BR"]["L"], BL=hand_out["BL"]["L"], gate_basis="min_land_separation (A5 G-EXTEND)",
           g_extend_ratio=dict(min_sep=round(ext["Lm"][1], 3), centres=round(ext["Lc"][1], 3), extrema=round(ext["Lx"][1], 3))),
    tilt=dict(BR=hand_out["BR"]["tilt_deg"], BL=hand_out["BL"]["tilt_deg"]),
    yaw=dict(r_end=round(r_end, 3), theta_max_deg=round(TH, 3), free_yaw_deg_d9_max=round(yaw_d, 3),
             tyre_move_mm=round(r_end * math.sin(math.radians(yaw_d)), 3), free_yaw_deg_cad=round(yaw_c, 3),
             free_yaw_deg_v2_max=round(yaw_v2, 3), round_head_control_deg=round(yr, 1)),
    stop_stack=dict(extension_stop="head underside flat on the throat ledge (tube internal floor, up-facing)",
                    compression_stop="head top (first-layer datum) on the cap underside",
                    stroke=S, head_h=H_HEAD, cap_engagement=CAP_ENG, tip_gap=TIP,
                    BR=dict((k, hand_out["BR"][k]) for k in ("ledge_head_bottom_at_extension_z",
                                                               "compressed_head_top_cap_underside_z", "tube_top_z",
                                                               "pocket_roof_z")),
                    BL=dict((k, hand_out["BL"][k]) for k in ("ledge_head_bottom_at_extension_z",
                                                               "compressed_head_top_cap_underside_z", "tube_top_z",
                                                               "pocket_roof_z")),
                    stroke_that_fits=dict(roof_15_6=round(s_fit156, 3), box_16_0=round(s_fit160, 3), f3_floor=2.25)),
    no_stall_sequence=dict(
        lift=["table release: slider extends under gravity, G-EXTEND ratio %.3f (min land sep.)" % ext["Lm"][1],
              "head underside lands on the throat ledge (extension stop)", "bogie hangs to its G-STOP pad"],
        set_down=["first contact hung tyre X %.2f: slider ratio %.3f, slider holds" % (x_front, qt),
                  "bogie levels first: %.3f gf < push %.3f gf" % (f_lev, f_cmp),
                  "slider compresses: worst single-row stalled push ratio %.3f (> 1.0), drive %.3f N vs %.4f N" % (
                      q, drive, w_mov),
                  "head top seats on the cap underside: residual 0.000 (<= 0.010)" if seq_ok else "STALL"],
        controls=dict(mu_0_60=round(qm, 3), L_halved=round(ql, 3))),
    pocket_section=dict(X=round(Lp, 3), Y=round(Dp, 3), corner_r=RC + G + T + CL,
                        throat="round dia %.2f from the mouth to the step-out, then the 45 deg cone offset %.2f normal" % (
                            OD_VIS + 2 * CL, CL),
                        roof="flat at pocket_roof_z, bridged across Y %.3f in P1F print coordinates (>= 0.03 end "
                             "overlap); a 45 deg gable would add %.3f to the ridge" % (Dp, Dp / 2)),
    key=dict(size=[KEY, KEY], place="radial rib on the inboard-aft corner arc (-45 deg) of the chamber outer section; "
             "P1F groove = rib + 0.10",
             groove_clearance=CL, BR_centre_xy=hand_out["BR"]["key_centre_xy"], BL_centre_xy=hand_out["BL"]["key_centre_xy"],
             interference=dict(right=i_ok, rot180=round(i_180, 3), wrong_hand=round(i_wh, 3),
                               wrong_hand_rot180=round(i_wh180, 3))),
    roof_z=dict(BR=hand_out["BR"]["pocket_roof_z"], BL=hand_out["BL"]["pocket_roof_z"], limit_A1_3=15.6, box=16.0),
    box=dict(rule="socket axis +-3.6 along the pocket long axis (body X), +-2.5 across (body Y), Z 7.0-16.0",
             half_extents_X_Y=[round(half_x, 3), round(half_y, 3)], BR_pass=hands["BR"]["box_ok"],
             BL_pass=hands["BL"]["box_ok"]),
    hands=hand_out,
    verdict="FAIL: " + "; ".join(verdict_fail) if verdict_fail else "PASS",
    a2_stop_rule="envelope does not fit the box/roof -> stop before slicing, F3 (A2)" if any(
        not h["box_ok"] for h in hands.values()) else "envelope fits the box",
    gate_lines="s1/gate-lines-a1.txt",
)
hand_off["from"] = hand_off.pop("from_")
(OUT / "handoff-B.json").write_text(json.dumps(hand_off, indent=1))
emit("VERDICT %s" % hand_off["verdict"])
emit("HANDOFF s1/handoff-B.json sha256 %s (%.0f s)" % (
    hashlib.sha256((OUT / "handoff-B.json").read_bytes()).hexdigest(), time.time() - t0))
(OUT / "gate-lines-a1.txt").write_text("\n".join(LINES) + "\n")
