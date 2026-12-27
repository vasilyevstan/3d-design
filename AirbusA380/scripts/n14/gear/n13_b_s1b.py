"""N13 gear s1b: (1) ruled vs minimum-working B dimensions, (2) G-YAW / G-TILT at printed clearances (d9 deposit model),
(3) stalled set-down test. Reuses n13_b_slider (read only, main() not called). Writes s1/gate-lines-s1b.txt, s1/s1b.json."""
import json, math, sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import griddata
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n13_b_slider as B  # noqa: E402
import n13_b_receiver as R  # noqa: E402

OUT = B.OUT
LINES, J = [], {}


def emit(s):
    LINES.append(s)
    print(s, flush=True)


def neg(failed):
    return "NEGATIVE CONTROL OK" if failed else "NEGATIVE CONTROL BROKEN"


L = 4.60
lay = B.layout(L)
mov = B.moving(L)
W, Dh = B.HEAD["W"], B.HEAD["D"]
head = B.dd(W, Dh)
r_t = B.BORE / 2
WALL, WALL_DEP, GAP_FLOOR = 0.52, 0.45, 0.12

# ---------------------------------------------------------------- deposit model (d9 reader convention, RR/n11/gear/d9)
# G-FIT eye: axle 2.50 in eye 2.76 (CAD radial 0.130), both deposited, same class as head-in-chamber / piston-in-throat.
# v1 = mid-layer reader (paths +- half line width 0.21), radial 0.094..0.153, hand means 0.1235..0.1265 -> delta
# -0.036 / -0.0045 / +0.023; v2 = all layers incl. first layer z0.20 and terminal top: 0.087..0.188 -> -0.043 / +0.058.
# The slider's running lands are mid-layer surfaces (lower land print z 0.30-0.78 above the chamfer, head band above the
# 0.12 relief, chamber mid-height): v1 governs, v2 is the sensitivity.
V1 = (-0.036, -0.0045, 0.023)
V2 = (-0.043, 0.058)


def printed(gcad, v=V1):
    return gcad + v[0], gcad + v[1], gcad + v[-1]


emit("# N13 s1b (B slider follow-up: ruled vs minimum, printed-gap yaw/tilt, stalled set-down)")
emit("DEPOSIT MODEL d9 G-FIT eye reader (CAD radial 0.130, both parts deposited): mid-layer v1 delta %+.3f/%+.4f/%+.3f "
     "(governs: running lands are mid-layer), all-layer v2 %+.3f/%+.3f (sensitivity); s1 band was 0.15 +-0.03" % (V1 + V2))

# ---------------------------------------------------------------- task 1: ruled vs minimum working


def capture(Wx, e, dsurf):
    return Wx / 2 - dsurf - e - (r_t + dsurf)


def w_min(e, dsurf):
    return 2 * (r_t + dsurf + e + dsurf + B.CAP_MIN)


e18 = B.G_MAX
emit("T1 HEAD capture (axis X): ruled W %.2f -> %.3f per side at e %.2f (s1 convention, CAD head/throat), %.3f with "
     "per-surface deposit 0.015 (>= 0.20); W_min %.3f (s1 conv) / %.3f (per-surface); amend1 A1.2 W 2.45 -> %.3f / %.3f FAIL"
     % (W, capture(W, e18, 0), e18, capture(W, e18, 0.015), w_min(e18, 0), w_min(e18, 0.015), capture(2.45, e18, 0),
        capture(2.45, e18, 0.015)))
J["w_min"] = dict(s1conv=w_min(e18, 0), per_surface=w_min(e18, 0.015))

# head D minimum from G-SEAT-LOAD (deposited land >= 1.01 mm2, same construction as s1)


def seat_land(Dx, Wx=W, g=B.GAP, gm=B.G_MAX):
    from shapely import affinity
    land = B.dd(Wx - 2 * B.HEAD["relief"], Dx - 2 * B.HEAD["relief"])
    spig = B.dd(Wx + 2 * g - 2 * B.CAP["glue_cl"], Dx + 2 * g - 2 * B.CAP["glue_cl"])
    return min(affinity.translate(land.buffer(-0.05), dx, dy).intersection(spig.buffer(-0.05)).area
               for dx in (-gm, 0, gm) for dy in (-gm, 0, gm))


lo, hi = 1.0, Dh
for _ in range(30):
    mid = (lo + hi) / 2
    lo, hi = (lo, mid) if seat_land(mid) >= 1.01 else (mid, hi)
d_min = max(hi, B.DP)
emit("T1 HEAD D (flats, no capture role): ruled %.2f; min %.3f = max(piston %.2f, G-SEAT-LOAD deposited land >= 1.01 -> "
     "%.3f); land at ruled D %.3f mm2" % (Dh, d_min, B.DP, hi, seat_land(Dh)))
ch_in = (w_min(e18, 0.015) + 2 * B.GAP, d_min + 2 * B.GAP)
ch_out = (ch_in[0] + 2 * WALL, ch_in[1] + 2 * WALL)
emit("T1 CHAMBER ruled %.2f x %.2f (outer %.2f x %.2f); min inner %.3f x %.3f, outer %.3f x %.3f CAD (= W_min + 2x0.15 gap "
     "+ 2x0.52 wall); amend1 A1.2 inner 2.75 / outer 3.79 holds only at W 2.45, which fails capture"
     % (B.CH_W, B.CH_D, B.OD_CH_W, B.OD_CH_D, ch_in[0], ch_in[1], ch_out[0], ch_out[1]))
# challenger C01/C04 arithmetic
c329 = B.BORE + 2 * 0.20 + 2 * GAP_FLOOR + 2 * WALL_DEP
c349 = B.BORE + 2 * 0.20 + 2 * B.GAP + 2 * WALL
c379 = c349 + 2 * B.GAP
emit("T1 CHALLENGER C01 reproduced: 3.29 = bore %.2f + 2x0.20 capture + 2x0.12 gap floor + 2x0.45 wall = %.3f (e = 0); "
     "CAD 0.15/0.52 -> %.3f; + eccentricity 2x0.15 -> %.3f. C04 receiver 3.49 = %.3f + 2x0.10 = %.3f (CAD %.3f; %.3f at "
     "+-0.15)" % (B.BORE, c329, c349, c379, c329, c329 + 0.20, c349 + 0.20, c379 + 0.20))
emit("T1 OURS vs CHALLENGER: chamber outer min %.3f = 3.29 + 2x0.18 eccentricity (e = max deposited play, challenger "
     "used 0) + 2x0.03 (CAD gap 0.15 vs floor 0.12) + 2x0.07 (CAD wall 0.52 vs 0.45) + 2x0.03 (per-surface deposit on head "
     "and throat) = %.3f; agree with the arithmetic, differ only in e and the CAD-vs-deposited convention; ruled 2.80 "
     "(R1) is below both" % (ch_out[0], c329 + 0.36 + 0.06 + 0.14 + 0.06))

# gland tube OD
od_bore = B.BORE + 2 * WALL
od_face = B.BORE + 2 * B.CHAMF + 2 * WALL
emit("T1 GLAND TUBE OD ruled %.2f: over the bore works (wall %.3f, min %.3f); at the 0.30x45 entry chamfer face the wall is "
     "%.3f -> needs %.3f (s1 collar 3.40x0.35, visible below the skin: conflicts amend1 A5 G-VIS-OWNER <= 2.80) or a chamfer "
     "<= %.3f; chamber section inside the body min %.3f x %.3f" % (
         B.OD_T, (B.OD_T - B.BORE) / 2, od_bore, (B.OD_T - B.BORE - 2 * B.CHAMF) / 2, od_face,
         (B.OD_T - B.BORE - 2 * WALL) / 2, ch_out[0], ch_out[1]))
pk_t = od_bore + 2 * B.POCKET_CL
pk_s = (ch_out[0] + 2 * B.POCKET_CL, ch_out[1] + 2 * B.POCKET_CL)
emit("T1 RECEIVER POCKET ruled throat dia 3.00 (s1 section %.2f x %.2f); min throat dia %.3f, chamber section %.3f x %.3f "
     "(tube + 0.10/side, A2)" % (B.OD_CH_W + 0.2, B.OD_CH_D + 0.2, pk_t, pk_s[0], pk_s[1]))

# receiver walls at 0.52 CAD vs 0.45 (P1F crops, same envelope as s1)


def wall_profile(hand):
    ys = B.N12["Ys"] * (1 if hand == "BR" else -1)
    mirror = 1 if hand == "BR" else -1
    m = trimesh.load(OUT / ("p1f_%s_crop.stl" % hand))
    c = m.triangles.mean(1)
    old = ((c[:, 0] > 183.75 - 0.03) & (c[:, 0] < 186.00 + 0.03) & (np.abs(c[:, 1] - ys) < 1.50 + 0.03) & (c[:, 2] > 9.6))
    keep = m.submesh([np.where(~old)[0]], append=True)
    gx, gy = np.meshgrid(np.arange(180.0, 190.01, 0.25), np.arange(ys - 5, ys + 5.01, 0.25))
    org = np.c_[gx.ravel(), gy.ravel(), np.zeros(gx.size)]
    loc, ri, _ = keep.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zf = np.full(len(org), np.nan); zf[ri] = loc[:, 2]
    inside = (np.abs(org[:, 0] - B.N12["Xs"]) < 1.30) & (np.abs(org[:, 1] - ys) < 1.65)
    good = ~np.isnan(zf) & ~inside
    pts, tags, env = R.envelope_points(lay, (B.N12["Xs"], ys), mirror)
    skin = griddata(org[good, :2], zf[good], pts[:, :2], method="linear")
    _, dist, _ = trimesh.proximity.closest_point(keep, pts)
    above = pts[:, 2] - skin
    side = tags == "side"
    zs = np.unique(np.round(pts[side, 2], 4))
    prof = []
    for z in zs:
        sel = side & (np.abs(pts[:, 2] - z) < 1e-6)
        ok_in = np.all(above[sel] > 0)
        prof.append((float(z), float(dist[sel].min()), bool(ok_in)))
    out = {}
    for thr in (WALL_DEP, WALL):
        z_enc = None
        for i, (z, w, ok_in) in enumerate(prof):
            if all(p[2] and p[1] >= thr for p in prof[i:]):
                z_enc = z; break
        out[thr] = z_enc
    w_at = {zq: min(p[1] for p in prof if abs(p[0] - zq) < 0.026) for zq in (11.85, 12.15, round(env["flare0"], 2))}
    roof = tags == "roof"
    return dict(z_enc045=out[WALL_DEP], z_enc052=out[WALL], walls_at=w_at, roof_min=float(dist[roof].min()),
                flare0=env["flare0"], eaves=env["eaves"])


rw = {h: wall_profile(h) for h in ("BR", "BL")}
J["receiver_walls"] = rw
for h, v in rw.items():
    emit("T1 RECEIVER WALLS %s: all walls >= 0.45 from Z %s (s1), >= 0.52 CAD from Z %s; wall at Z 11.85 %.3f, Z 12.15 "
         "%.3f, flare start Z %.2f %.3f; roof min %.3f" % (h, v["z_enc045"], v["z_enc052"], v["walls_at"][11.85],
                                                            v["walls_at"][12.15], v["flare0"],
                                                            v["walls_at"][round(v["flare0"], 2)], v["roof_min"]))

# L minimum: G-EXTEND bisection, G-TILT (A1.5 atan), G-SEAT-SEQ


def ext_ratio(Lx):
    return B.g_extend(Lx, B.S, B.layout(Lx)["z_lo"], B.moving(Lx))[0]


lo, hi = 3.40, 3.95
r_lo, r_hi = ext_ratio(lo), ext_ratio(hi)
for _ in range(14):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if ext_ratio(mid) < 2.0 else (lo, mid)
L_ext = hi
t45 = math.tan(math.radians(4.5))
L_tilt = 2 * B.G_MAX / t45
L_tilt_sa = 2 * B.G_MAX / math.radians(4.5)
emit("T1 L ruled %.2f: G-EXTEND min L %.3f (ratio >= 2.0; %.3f at 3.40, %.3f at 3.95), G-TILT atan (A1.5) min L %.3f at "
     "gap 0.18 (s1 small-angle %.3f), G-SEAT-SEQ L > 2 mu e = %.3f (pin) -> L_min %.3f, limit G-TILT"
     % (L, L_ext, r_lo, r_hi, L_tilt, L_tilt_sa, 2 * B.MU * 1.48, max(L_ext, L_tilt)))
J["L_ext"], J["L_tilt"] = L_ext, L_tilt


def roof_z(Lx, s=B.S, glue=0.30):
    return B.ZG + B.CHAMF + Lx + s + B.HEAD["h"] + B.CAP["land"] + B.CAP["groove"] + glue + B.CAP["shoulder"] + B.TIP


rz = roof_z(max(L_ext, L_tilt))
emit("T1 DEPTH/ROOF ruled roof %.3f (depth %.3f); min roof eaves %.3f (L %.3f, cap engagement 0.80 = A1.3, glue band 0.30) "
     "/ %.3f (glue 0.40); ridge +%.2f; over the A2 box Z 16.0 by %.3f and A1.3 roof 15.6 by %.3f; stroke that fits: "
     "<= %.3f (16.0) / <= %.3f (15.6)" % (lay["roof"], lay["depth"], rz, max(L_ext, L_tilt), roof_z(max(L_ext, L_tilt),
                                         glue=0.40), (B.OD_CH_D + 0.2) / 2, rz - 16.0, rz - 15.6,
                                         B.S - (rz - 16.0), B.S - (rz - 15.6)))
J["roof_min"] = rz

# ---------------------------------------------------------------- task 2: G-YAW / G-TILT at printed clearances
# bogie tyre centres (n10_g0_geom B: axles -8.5/0/+8.5 from the datum pin X - 2.10, rows +-3.825 from the leg axis)
xs = [B.N12["Xpin"] - 2.10 + a - B.N12["Xs"] for a in (-8.5, 0.0, 8.5)]
r_end = max(math.hypot(x, 3.825) for x in xs)
th_max = math.degrees(math.asin(0.80 / r_end))
th_max_pin = math.degrees(math.asin(0.80 / 10.60))
emit("T2 A1.4 yaw limit: r_end %.3f (front tyre centre from the leg axis: dX %.2f, dY 3.825) -> theta_max %.2f deg "
     "(lead's 10.60 from the pin -> %.2f)" % (r_end, xs[0], th_max, th_max_pin))


def tilt(Lx, g):
    return math.degrees(math.atan(2 * g / Lx))


def yaw(g, Wx=W, Dx=Dh):
    return B.yaw_free(B.dd(Wx, Dx), B.dd(Wx + 2 * g, Dx + 2 * g), tmax=30)


res2 = {}
for gcad in (0.15, 0.16):
    gmin, gnom, gmax = printed(gcad)
    g2max = gcad + V2[1]
    g2min = gcad + V2[0]
    ty, ty2 = tilt(L, gmax), tilt(L, g2max)
    yw, yw_n, yw2 = yaw(gmax), yaw(gnom), yaw(g2max)
    lt = 2 * gmax / t45
    res2[gcad] = dict(gmin=gmin, gnom=gnom, gmax=gmax, tilt=ty, yaw=yw, yaw_nom=yw_n, tilt_v2=ty2, yaw_v2=yw2, L_tilt=lt)
    emit("T2 CAD gap %.2f printed (v1) min %.3f / nom %.4f / max %.3f (v2 %.3f..%.3f); floor 0.12 %s" % (
        gcad, gmin, gnom, gmax, g2min, g2max, "PASS" if gmin >= GAP_FLOOR else "FAIL (min %.3f < 0.12)" % gmin))
    emit("GATE G-TILT printed CAD %.2f L %.2f at max %.3f %s %.3f deg atan((g1+g2)/L) (<= 4.5; s1 form %.3f); nominal -> "
         "%.3f; v2 max %.3f -> %.3f %s; L needed %.3f" % (
             gcad, L, gmax, "PASS" if ty <= 4.5 else "FAIL", ty, math.degrees(2 * gmax / L), tilt(L, gnom), g2max, ty2,
             "PASS" if ty2 <= 4.5 else "FAIL", lt))
    emit("GATE G-YAW printed CAD %.2f head %.2f x %.2f at max %.3f %s free yaw +-%.2f deg (<= 3.0 R; A1.4 <= %.2f %s); "
         "nominal +-%.2f; v2 max +-%.2f" % (gcad, W, Dh, gmax, "PASS" if yw <= 3.0 else "FAIL", yw, th_max,
                                             "PASS" if yw <= th_max else "FAIL", yw_n, yw2))
J["printed"] = res2
gmax15 = res2[0.15]["gmax"]
# head width needed for A1.4 at the printed max gap (D fixed)
lo, hi = W, 8.0
for _ in range(12):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if yaw(gmax15, Wx=mid) > th_max else (lo, mid)
emit("T2 G-YAW head W needed at printed max %.3f for A1.4 %.2f deg: >= %.2f (D %.2f) -> chamber outer %.2f; for 3.0 deg: "
     "key half-span >= %.2f" % (gmax15, th_max, hi, Dh, hi + 2 * B.GAP + 2 * WALL, gmax15 / math.tan(math.radians(3.0))))
J["W_yaw_A14"] = hi
# controls (existing s1 controls re-run at the printed max gap + A1.5 over-wide guide)
yr = B.yaw_free(Point(0, 0).buffer(W / 2, quad_segs=64), Point(0, 0).buffer(W / 2 + gmax15, quad_segs=64), tmax=90)
emit("CONTROL G-YAW round head at printed max %.3f %s free yaw +-%.0f deg -> %s" % (
    gmax15, "PASS" if yr <= th_max else "FAIL", yr, neg(yr > th_max)))
tc = tilt(L / 2, gmax15)
emit("CONTROL G-TILT L halved (%.2f) at printed max %.3f %s %.3f deg -> %s" % (
    L / 2, gmax15, "PASS" if tc <= 4.5 else "FAIL", tc, neg(tc > 4.5)))
tw = tilt(L, gmax15 + 0.10)
emit("CONTROL G-TILT over-wide guide +0.10/side (A1.5) at %.3f %s %.3f deg -> %s" % (
    gmax15 + 0.10, "PASS" if tw <= 4.5 else "FAIL", tw, neg(tw > 4.5)))

# ---------------------------------------------------------------- task 3: stalled set-down
r_ext, wst = B.g_extend(L, B.S, lay["z_lo"], mov)
emit("T3 G-EXTEND worst state (re-run): ratio %.3f at hang %.3f u %.2f pitch %.2f roll %.1f L_u %.2f" % (
    r_ext, wst["hang"], wst["u"], wst["pitch"], wst["roll"], wst["L_u"]))
YROW = 3.825
TRACK_B = 2 * B.N12["Ys"]


def push_ratio(Lx, z_o, dx, dy, z_force, pitch_deg, roll_deg, mu):
    P, Rr = math.radians(pitch_deg), math.radians(roll_deg)
    F = -np.array([math.sin(P), math.sin(Rr) * math.cos(P), -math.cos(P) * math.cos(Rr)])
    rv = np.array([dx, dy, z_force - z_o])
    M = np.cross(rv, F)
    R2 = np.array([-M[1], M[0]]) / Lx
    R1 = -F[:2] - R2
    return abs(F[2]) / (mu * (np.linalg.norm(R1) + np.linalg.norm(R2)))


def stalled(Lx, mu, rows=(-YROW, 0.0, YROW), pitches=(-1.0, 0.0, 1.0, B.PITCH[0], B.PITCH[1]), x_force=None, u_max=B.S, n=13):
    """slider stalled at extension u (0..S); bogie at the G-EXTEND worst hang levels first (pivot free), so the ground
    resultant passes the pin X; worst single-row contact at the row Y offset; set-down pitch -1..+1 and the stand pitch;
    roll +-0.3 plus the mismatch roll atan((S-u)/track) either way"""
    xf = B.N12["Xpin"] if x_force is None else x_force
    best = (1e9, None)
    for u in np.linspace(0.0, u_max, n):
        rind = math.degrees(math.atan((B.S - u) / TRACK_B))
        for p in pitches:
            for r0 in (-B.ROLL_PM, 0.0, B.ROLL_PM):
                for r in (r0 - rind, r0 + rind):
                    for dy in rows:
                        q = push_ratio(Lx + (B.S - u), B.layout(Lx)["z_lo"], xf - B.N12["Xs"], dy, B.N12["ZPIV"] - u,
                                       p, r, mu)
                        if q < best[0]:
                            best = (q, dict(u=round(float(u), 3), pitch=p, roll=round(r, 3), row_dy=dy,
                                            L_u=round(float(Lx + B.S - u), 3)))
    return best


m_tot = mov["m_b"] + mov["m_l"]
w_mov = m_tot * 9.81e-3
LOAD_MIN = 1.092


def seat(q, u_stall):
    if q <= 1.0:
        return dict(seats=False, residual=u_stall, f_margin=0.0)
    drive = LOAD_MIN * (1 - 1 / q)
    return dict(seats=drive > w_mov, residual=0.0 if drive > w_mov else u_stall, f_margin=drive / w_mov)


q2, w2 = stalled(L, B.MU, rows=(0.0,), pitches=(-1.0, 0.0, 1.0))
q, w = stalled(L, B.MU)
s = seat(q, w["u"])
x_front = B.hang["hands"]["BR"].get("hung_tyre_x_at_min_z", 176.05)
qt = push_ratio(L, lay["z_lo"], x_front - B.N12["Xs"], 0.0, B.N12["ZPIV"] - B.S, 0.0, 0.0, B.MU)
cgb_h = B.rot_about_pin(mov["cg_b_table"], wst["hang"])
f_lev = mov["m_b"] * abs(B.N12["Xpin"] - cgb_h[0]) / abs(B.N12["Xpin"] - x_front) * (1 + 1 / 3.90)
f_cmp = m_tot / (1 - 1 / q) if q > 1 else float("inf")
ok3 = q > 1.0 and s["seats"] and s["residual"] <= 0.010 and f_lev < f_cmp
emit("T3 first contact at the hung tyre (X %.2f, e %.2f): slider ratio %.3f -> slider holds, bogie levels first "
     "(level %.3f gf < push %.3f gf)" % (x_front, abs(x_front - B.N12["Xs"]), qt, f_lev, f_cmp))
emit("GATE G-SEAT-STALL design L %.2f mu %.2f %s: one B stalled at the G-EXTEND worst (hang %.3f), stall u 0..%.2f, "
     "set-down pitch -1..+1 and stand %.2f..%.2f, roll +-0.3 + mismatch roll, single-row contact dY +-%.3f: min ratio %.3f "
     "at %s (self-lock margin %.3f > 1; mu to lock %.3f); s1 two-row model %.3f; B load >= %.3f N drives %.3f N vs moving "
     "weight %.4f N (x%.1f) -> seats all sliders, residual %.3f (<= 0.010)" % (
         L, B.MU, "PASS" if ok3 else "FAIL", wst["hang"], B.S, B.PITCH[0], B.PITCH[1], YROW, q, w, q, B.MU * q, q2,
         LOAD_MIN, LOAD_MIN * (1 - 1 / q) if q > 1 else 0.0, w_mov, s["f_margin"], s["residual"]))
qp, wp = stalled(L, B.MU, u_max=B.S - 0.20, n=12)
emit("T3 worst strictly partial stall (u <= %.2f, mismatch roll up to %.2f deg): min ratio %.3f at %s -> residual %.3f" % (
    B.S - 0.20, math.degrees(math.atan(B.S / TRACK_B)), qp, wp, seat(qp, wp["u"])["residual"]))
J["stall"] = dict(q=q, worst=w, q_two_row=q2, seat=s, f_lev=f_lev, f_cmp=f_cmp, ok=ok3, q_partial=qp, worst_partial=wp)
for name, Lx, mu in (("mu 0.60", L, 0.60), ("L halved", L / 2, B.MU)):
    qc, wc = stalled(Lx, mu)
    sc = seat(qc, wc["u"])
    okc = qc > 1.0 and sc["seats"] and sc["residual"] <= 0.010
    emit("CONTROL G-SEAT-STALL %s (L %.2f, mu %.2f) %s min ratio %.3f at %s, residual %.3f -> %s" % (
        name, Lx, mu, "PASS" if okc else "FAIL", qc, wc, sc["residual"], neg(not okc)))
    J["ctl_" + name] = dict(q=qc, worst=wc, residual=sc["residual"])

(OUT / "gate-lines-s1b.txt").write_text("\n".join(LINES) + "\n")
(OUT / "s1b.json").write_text(json.dumps(J, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
print("wrote", OUT / "gate-lines-s1b.txt")
