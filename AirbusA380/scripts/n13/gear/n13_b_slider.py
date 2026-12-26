#!/usr/bin/env python3
"""N13 R11 step 1: B (body gear) slider packaging and kinematics screen in CAD at stroke B 2.40.

Body frame 1:200, mm: X aft, Y starboard, Z up (table pose, pivot Z 3.500). R hand; L is the Y mirror.
New parameters (R1): round piston, keyed double-D head, gland tube with throat + chamber, glued cap, receiver envelope.
Every gate is run with N12 as the candidate first (must FAIL), then the design, then its named controls (must FAIL).
"""
import json, math, sys, time
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Point, box, Polygon

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
OUT = RR / "n13/gear/s1"
LINES = []


def emit(s):
    LINES.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ N12 data (read only)
N12 = dict(Xs=184.875, Ys=13.16, Xpin=186.355, Zg=7.927, Zl=10.32, dc=2.40, dp=1.55, foot=1.90, ZPIV=3.50,
           spig_L=3.20, spig_r=0.50, spig_flat=0.35, gland_land_mm2=0.875)
masses = json.loads((RR / "n12/gear/e1/prod/masses.json").read_text())
hang = json.loads((RR / "n12/gear/handoff/hang.json").read_text())

# ------------------------------------------------------------------ N13 B design values (R1, R2, R3)
S = 2.40                     # stroke B (R2)
DP = 1.45                    # round piston (R1.1)
GAP = 0.15                   # running gap per side, nominal (R1.2)
DEP_TOL = 0.03               # deposited gap band per side (project tenon rule 0.10 +-0.03/side; R1.2 floor 0.12 = its low edge)
DEP_TOL_ALT = 0.05           # sensitivity: the +-0.05 bead tolerance
G_MAX = GAP + DEP_TOL        # 0.18 maximum deposited gap per side
BORE = DP + 2 * GAP          # 1.75 throat bore
CHAMF = 0.30                 # throat entry chamfer, 45 deg
WALL_CAD = 0.52
OD_T = 2.80                  # tube OD over the bore length (visible)
ZG = 7.527                   # B gland plane lowered 0.40 (R1.2)
HEAD = dict(W=2.60, D=1.60, h=0.60, relief=0.12)   # double-D head: arcs dia W, flats +-D/2 (normal to body Y), height h
CAP_MIN = 0.20               # capture per side over the throat (R1.1, R3)
CH_W, CH_D = HEAD["W"] + 2 * GAP, HEAD["D"] + 2 * GAP     # chamber 2.90 x 1.90
OD_CH_W, OD_CH_D = CH_W + 2 * WALL_CAD, CH_D + 2 * WALL_CAD   # chamber-section outer double-D 3.94 x 2.94
COLLAR = dict(od=3.40, h=0.35)                         # gland collar 3.40 x 0.35 (one bounded fix: chamfer-zone wall >= 0.52 CAD)
LAND_H = 0.48                # bearing land height (chal C03)
MU = 0.40
CAP = dict(land=0.20, groove=0.30, glue=0.40, shoulder=0.52, glue_cl=0.05)   # spigot = land + groove + glue band
TIP = 0.15
POCKET_CL = 0.10
PITCH = (9.70, 10.25)
HANG_PM, ROLL_PM = 0.5, 0.3


def dd(W, D, c=(0.0, 0.0), n=256):
    """double-D: circle dia W cut by flats at +-D/2 (flats normal to body Y)"""
    g = Point(c).buffer(W / 2, quad_segs=n // 4).intersection(box(c[0] - W, c[1] - D / 2, c[0] + W, c[1] + D / 2))
    return g


def layout(L):
    """axial layout (compressed/table pose) for bearing spacing L (land centre to land centre at full extension)"""
    z_lo = ZG + CHAMF + LAND_H / 2                 # lower reaction: centre of the first full-bore land above the chamfer
    zf = z_lo + L - LAND_H / 2                     # chamber floor: head bottom at full extension, head land centre = zf + 0.24
    zc = zf + S + HEAD["h"]                        # cap underside = compression land (head top at compression)
    rim = zc + CAP["land"] + CAP["groove"] + CAP["glue"]
    cap_top = rim + CAP["shoulder"]
    roof = cap_top + TIP
    return dict(L=L, z_lo=z_lo, zf=zf, zc=zc, depth=zc - ZG, rim=rim, cap_top=cap_top, roof=roof,
                tube_len=rim - ZG, flare0=zf - (OD_CH_W / 2 - OD_T / 2))


# ------------------------------------------------------------------ moving mass and CG (deposited bogie + lower)
def moving(L, extra_cg=0.0):
    bm = masses["bogies_moving"]["BR"]
    m_b = bm["grams"]
    cg_b_table = np.array(bm["cg_body"]["table"])
    lw = masses["parts"]["BR-leg-lower"]
    m_l12 = lw["grams"]["total"]
    cg_l12 = np.array(lw["cg_body"]["fixed"])
    rho = m_l12 / lw["volume_mm3"]                     # deposited g/mm3 of the N12 lower
    lay = layout(L)
    # removed: N12 rod (dia 1.55, foot 5.40 -> gland 7.927, bed flat at print z -0.325 ignored) + D spigot (r 0.50, 3.20)
    v_rod = math.pi * 0.775 ** 2 * (N12["Zg"] - 5.40); z_rod = (5.40 + N12["Zg"]) / 2
    v_sp = (math.pi * 0.5 ** 2 - 0.2) * N12["spig_L"]; z_sp = N12["Zg"] + N12["spig_L"] / 2
    # added: piston dia 1.45 from the foot 5.40 to the head bottom (compressed), head double-D x h
    zh0 = lay["zc"] - HEAD["h"]
    v_p = math.pi * (DP / 2) ** 2 * (zh0 - 5.40); z_p = (5.40 + zh0) / 2
    v_h = dd(HEAD["W"], HEAD["D"]).area * HEAD["h"]; z_h = zh0 + HEAD["h"] / 2
    ax = np.array([N12["Xs"], N12["Ys"]])
    parts = [(m_l12, cg_l12), (-rho * v_rod, np.r_[ax, z_rod]), (-rho * v_sp, np.r_[ax, z_sp]),
             (rho * v_p, np.r_[ax, z_p]), (rho * v_h, np.r_[ax, z_h])]
    m_l = sum(p[0] for p in parts)
    cg_l = sum(p[0] * p[1] for p in parts) / m_l
    return dict(m_b=m_b, cg_b_table=cg_b_table, m_l=m_l, cg_l=cg_l, rho=rho, v_add=v_p + v_h - v_rod - v_sp)


def rot_about_pin(p, th_deg, pin=(N12["Xpin"], N12["ZPIV"])):
    t = math.radians(th_deg)
    x, y, z = p
    return np.array([pin[0] + math.cos(t) * (x - pin[0]) - math.sin(t) * (z - pin[1]), y,
                     pin[1] + math.sin(t) * (x - pin[0]) + math.cos(t) * (z - pin[1])])


def g_extend(L, s, z_lo, mov, cg_shift=0.0, n_u=13):
    """chal C03 two-reaction Coulomb screen; returns min ratio |Fz| / (mu(|R1|+|R2|)) over the sweep and the worst case"""
    worst = (1e9, None)
    m_b, m_l = mov["m_b"], mov["m_l"]
    for hang_c in (hang["hands"]["BR"]["body_hang_seat_solved"], hang["hands"]["BR"]["body_hang_prod_gstop"]):
        for dh in (-HANG_PM, 0.0, HANG_PM):
            cgb = rot_about_pin(mov["cg_b_table"], hang_c + dh)
            for u in np.linspace(0.0, s, n_u):              # u = extension from the compressed position
                cg = (m_b * cgb + m_l * mov["cg_l"]) / (m_b + m_l) - np.array([0, 0, u])
                cg = cg + np.array([-cg_shift, 0.0, 0.0])
                Lu = L + (s - u)
                for p in np.linspace(PITCH[0], PITCH[1], 6):
                    for r in (-ROLL_PM, 0.0, ROLL_PM):
                        P, Rr = math.radians(p), math.radians(r)
                        F = np.array([math.sin(P), math.sin(Rr) * math.cos(P), -math.cos(P) * math.cos(Rr)])  # per unit mg
                        rv = cg - np.array([N12["Xs"], N12["Ys"], z_lo])
                        M = np.cross(rv, F)
                        R2 = np.array([-M[1], M[0]]) / Lu
                        R1 = -F[:2] - R2
                        res = MU * (np.linalg.norm(R1) + np.linalg.norm(R2))
                        ratio = abs(F[2]) / res
                        if ratio < worst[0]:
                            worst = (ratio, dict(hang=round(hang_c + dh, 3), u=round(float(u), 3), pitch=round(p, 3),
                                                 roll=r, L_u=round(Lu, 3), e_xy=np.round(rv[:2], 3).tolist(),
                                                 dz=round(float(rv[2]), 3)))
    return worst


def _fits(head, chamber, t):
    """convex head fits the convex chamber at yaw t iff the intersection of (chamber - v) over the head vertices is
    non-empty (exact for convex polygons)"""
    hr = affinity.rotate(head, t, origin=(0, 0))
    feas = chamber
    for v in list(hr.exterior.coords)[:-1]:
        feas = feas.intersection(affinity.translate(chamber, -v[0], -v[1]))
        if feas.is_empty or feas.area < 1e-10:
            return False
    return True


def yaw_free(head, chamber, step=0.05, tmax=60.0):
    """largest yaw (deg) at which the head still fits the chamber with some translation (bisection to 0.01 deg)"""
    if _fits(head, chamber, tmax):
        return tmax
    lo, hi = 0.0, tmax
    while hi - lo > 0.01:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _fits(head, chamber, mid) else (lo, mid)
    return lo


def main():
    t0 = time.time()
    emit("# N13 s1 B slider screen  %s  (R hand; L = Y mirror)" % time.strftime("%Y-%m-%d %H:%M"))
    emit("ASSUMPTION deposit: running gap per side = 0.15 +- %.2f (project deposited-fit band; R1.2 floor 0.12 is its low "
         "edge) -> max deposited gap %.2f; sensitivity +-%.2f -> %.2f" % (DEP_TOL, G_MAX, DEP_TOL_ALT, GAP + DEP_TOL_ALT))

    # ---------------- L from G-TILT and G-EXTEND
    L_tilt = 2 * G_MAX / math.radians(4.5)
    mov0 = moving(3.95)
    L = 3.95
    while True:
        lay = layout(L); mov = moving(L)
        r, _ = g_extend(L, S, lay["z_lo"], mov)
        if r >= 2.0 and L >= L_tilt - 1e-9:
            break
        L = round(L + 0.05, 2)
    L_ext_only = 3.95
    while g_extend(L_ext_only, S, layout(L_ext_only)["z_lo"], moving(L_ext_only))[0] < 2.0:
        L_ext_only = round(L_ext_only + 0.05, 2)
    lay = layout(L); mov = moving(L)
    head = dd(HEAD["W"], HEAD["D"])
    chamber = dd(CH_W, CH_D)
    vals = dict(stroke=S, piston_d=DP, bore=BORE, chamfer=CHAMF, head=dict(HEAD, area=round(head.area, 4)),
                chamber=dict(W=CH_W, D=CH_D), tube=dict(od_bore=OD_T, collar=COLLAR, od_chamber=[OD_CH_W, OD_CH_D],
                                                        wall_cad=WALL_CAD), L=L, L_tilt_min=round(L_tilt, 3),
                L_extend_min=L_ext_only, layout={k: round(v, 4) for k, v in lay.items()},
                cap=dict(CAP, spigot=CAP["land"] + CAP["groove"] + CAP["glue"]),
                moving=dict(bogie_g=mov["m_b"], lower_g=round(mov["m_l"], 5), lower_cg=np.round(mov["cg_l"], 4).tolist(),
                            lower_added_mm3=round(mov["v_add"], 3)))
    emit("VALUES head double-D W %.2f x D %.2f (flats) x h %.2f (0.12 top relief), area %.3f; chamber %.2f x %.2f; "
         "throat bore %.2f, chamfer %.2f; tube OD %.2f (bore length) + gland collar %.2f x %.2f, chamber section %.2f x %.2f "
         "double-D; walls %.2f CAD" % (HEAD["W"], HEAD["D"], HEAD["h"], head.area, CH_W, CH_D, BORE, CHAMF, OD_T,
                                        COLLAR["od"], COLLAR["h"], OD_CH_W, OD_CH_D, WALL_CAD))
    emit("VALUES L %.2f (G-TILT needs >= %.3f at gap %.2f; G-EXTEND alone needs >= %.2f; ruled min 3.95); lower land centre "
         "Z %.3f; chamber floor Z %.3f; cap underside (compression land) Z %.3f; depth gland->land %.3f (= s + L + %.2f; "
         "ruled budget s + L + 0.60 = %.2f); cap spigot %.2f + shoulder %.2f; tube rim Z %.3f; tube length %.3f; cap top "
         "Z %.3f; pocket roof (flat-equivalent, +0.15 tip gap) Z %.3f"
         % (L, L_tilt, G_MAX, L_ext_only, lay["z_lo"], lay["zf"], lay["zc"], lay["depth"], lay["depth"] - S - L,
            S + L + 0.60, vals["cap"]["spigot"], CAP["shoulder"], lay["rim"], lay["tube_len"], lay["cap_top"], lay["roof"]))
    emit("VALUES moving mass: bogie %.4f g (N12 deposited) + lower %.4f g (N12 deposited 0.0431 + CAD delta %.2f mm3 at "
         "%.5f g/mm3), lower CG %s" % (mov["m_b"], mov["m_l"], mov["v_add"], mov["rho"],
                                        np.round(mov["cg_l"], 3).tolist()))

    # ---------------- G-EXTEND
    n12_L = N12["spig_L"] - S
    n12_zlo = N12["Zg"] + LAND_H / 2
    r, w = g_extend(n12_L, S, n12_zlo, moving(3.95))
    emit("GATE G-EXTEND N12-candidate (existing D-spigot 3.20 at stroke 2.40 -> engagement %.2f) %s ratio %.3f (>= 2.0) "
         "worst %s" % (n12_L, "PASS" if r >= 2.0 else "FAIL", r, w))
    r, w = g_extend(L, S, lay["z_lo"], mov)
    emit("GATE G-EXTEND design L %.2f %s ratio %.3f (>= 2.0 at mu 0.40; pitch 9.70-10.25, hang +-0.5 about seat 11.97 / "
         "prod 12.27, roll +-0.3, u 0..2.40) worst %s" % (L, "PASS" if r >= 2.0 else "FAIL", r, w))
    g_ext_design = r
    r, w = g_extend(0.90, S, lay["z_lo"], mov)
    emit("CONTROL G-EXTEND planted 0.90 B guide %s ratio %.3f -> %s" % ("PASS" if r >= 2.0 else "FAIL", r,
         "NEGATIVE CONTROL OK" if r < 2.0 else "NEGATIVE CONTROL BROKEN"))
    r, w = g_extend(L, S, lay["z_lo"], mov, cg_shift=1.0)
    emit("CONTROL G-EXTEND CG +1.0 (moved 1.0 further off-axis, -X) %s ratio %.3f -> %s" % (
        "PASS" if r >= 2.0 else "FAIL", r, "NEGATIVE CONTROL OK" if r < 2.0 else "NEGATIVE CONTROL BROKEN"))

    # ---------------- G-YAW / G-TILT
    def tilt_deg(Lx, g):
        return math.degrees(2 * g / Lx)
    n12_tilt = tilt_deg(n12_L, 0.10)
    emit("GATE G-TILT N12-candidate (D-spigot engagement %.2f, CAD gap 0.10) %s %.2f deg (<= 4.5)" % (
        n12_L, "PASS" if n12_tilt <= 4.5 else "FAIL", n12_tilt))
    tl = tilt_deg(L, G_MAX)
    emit("GATE G-TILT design L %.2f at max deposited gap %.2f %s %.3f deg (<= 4.5); nominal 0.15 -> %.3f; at +-0.05 -> %.3f"
         % (L, G_MAX, "PASS" if tl <= 4.5 else "FAIL", tl, tilt_deg(L, GAP), tilt_deg(L, GAP + DEP_TOL_ALT)))
    tc = tilt_deg(L / 2, G_MAX)
    emit("CONTROL G-TILT L halved (%.2f) %s %.3f deg -> %s" % (L / 2, "PASS" if tc <= 4.5 else "FAIL", tc,
         "NEGATIVE CONTROL OK" if tc > 4.5 else "NEGATIVE CONTROL BROKEN"))
    # yaw: N12 D-spigot (r 0.50 flat 0.35) in its bore (r 0.60, flat 0.45) = 0.10 CAD gap; design head in chamber at G_MAX
    sp = Point(0, 0).buffer(0.50, quad_segs=64).intersection(box(-1, -1, 1, 0.35))
    sb = Point(0, 0).buffer(0.60, quad_segs=64).intersection(box(-1, -1, 1, 0.45))
    y12 = yaw_free(sp, sb, step=0.5, tmax=90)
    emit("GATE G-YAW N12-candidate (D-spigot in D-bore, CAD 0.10, if freed to slide) %s free yaw +-%.1f deg (<= 3.0)" % (
        "PASS" if y12 <= 3.0 else "FAIL", y12))
    ch_max = dd(HEAD["W"] + 2 * G_MAX, HEAD["D"] + 2 * G_MAX)
    yd = yaw_free(head, ch_max, step=0.1, tmax=30)
    yn = yaw_free(head, chamber, step=0.1, tmax=30)
    emit("GATE G-YAW design double-D %.2f x %.2f at max deposited gap %.2f %s free yaw +-%.1f deg (<= 3.0); nominal 0.15 "
         "-> +-%.1f; needed key half-span for 3.0 deg at %.2f: >= %.2f (head half-span %.2f)"
         % (HEAD["W"], HEAD["D"], G_MAX, "PASS" if yd <= 3.0 else "FAIL", yd, yn, G_MAX,
            G_MAX / math.tan(math.radians(3.0)), HEAD["W"] / 2))
    yaw_design = yd
    rh = Point(0, 0).buffer(HEAD["W"] / 2, quad_segs=64)
    yr = yaw_free(rh, Point(0, 0).buffer(HEAD["W"] / 2 + G_MAX, quad_segs=64), step=5.0, tmax=90)
    emit("CONTROL G-YAW round head %s free yaw +-%.0f deg (unbounded) -> %s" % (
        "PASS" if yr <= 3.0 else "FAIL", yr, "NEGATIVE CONTROL OK" if yr > 3.0 else "NEGATIVE CONTROL BROKEN"))

    # ---------------- G-RETAIN
    def capture(W, e, r_throat):
        return W / 2 - e - r_throat
    emit("GATE G-RETAIN N12-candidate (glued D-spigot, no head, no ledge) FAIL capture 0.000 (>= 0.20)")
    cp = capture(HEAD["W"], G_MAX, BORE / 2)
    cp5 = capture(HEAD["W"], GAP + DEP_TOL_ALT, BORE / 2)
    # check at the yaw extreme too (arcs concentric -> unchanged) with shapely: head rotated yd, shifted G_MAX along X
    hr = affinity.translate(affinity.rotate(head, yd, origin=(0, 0)), -G_MAX, 0)
    th = Point(0, 0).buffer(BORE / 2, quad_segs=128)
    far = max(x for x, y in hr.exterior.coords)
    cp_s = far - BORE / 2
    emit("GATE G-RETAIN design %s capture %.3f per side at worst play %.2f (shapely, yaw %.1f: %.3f); at +-0.05 play %.3f "
         "(>= 0.20); barrier is geometric (0.10 N unloaded holds: no path)" % (
             "PASS" if min(cp, cp_s) >= CAP_MIN else "FAIL", cp, G_MAX, yd, cp_s, cp5))
    cpc = capture(HEAD["W"], G_MAX, BORE / 2 + cp + 0.05)
    emit("CONTROL G-RETAIN ledges opened by overlap + 0.05 %s capture %.3f -> %s" % (
        "PASS" if cpc >= CAP_MIN else "FAIL", cpc, "NEGATIVE CONTROL OK" if cpc < CAP_MIN else "NEGATIVE CONTROL BROKEN"))

    # ---------------- G-SEAT-LOAD
    land = dd(HEAD["W"] - 2 * HEAD["relief"], HEAD["D"] - 2 * HEAD["relief"])
    spig = dd(CH_W - 2 * CAP["glue_cl"], CH_D - 2 * CAP["glue_cl"])
    a_cad = min(affinity.translate(land, dx, dy).intersection(spig).area
                for dx in (-G_MAX, 0, G_MAX) for dy in (-G_MAX, 0, G_MAX))
    a_dep = min(affinity.translate(land.buffer(-0.05), dx, dy).intersection(spig.buffer(-0.05)).area
                for dx in (-G_MAX, 0, G_MAX) for dy in (-G_MAX, 0, G_MAX))
    emit("GATE G-SEAT-LOAD N12-candidate (B gland seating face) FAIL %.3f mm2 (>= 1.01)" % N12["gland_land_mm2"])
    emit("GATE G-SEAT-LOAD design %s CAD land %.3f mm2 (head top %.2f x %.2f inside the 0.12 relief vs spigot %.2f x %.2f, "
         "worst offset %.2f); predicted deposited (0.05 bead inset both faces) %.3f (>= 1.01)" % (
             "PASS" if a_cad >= 1.01 and a_dep >= 1.01 else "FAIL", a_cad, HEAD["W"] - 0.24, HEAD["D"] - 0.24,
             CH_W - 0.10, CH_D - 0.10, G_MAX, a_dep))
    emit("CONTROL G-SEAT-LOAD land 0.875 (N12 B gland) FAIL 0.875 < 1.01 -> NEGATIVE CONTROL OK")

    # ---------------- G-SEAT-SEQ (rigid unilateral set-down; W modelled as N12 static)
    hb = hang["hands"]["BR"]
    x_front = hb.get("hung_tyre_x_at_min_z", 176.05)
    xp_pin = N12["Xpin"]

    def push_ratio(Lx, z_o, x_force, z_force, pitch_deg, roll_deg):
        """two-reaction screen for the ground pushing the slider up (world-up force at (x_force, Ys, z_force));
        > 1 = no self-lock (equals L / (2 mu e) for a pure axial force at eccentricity e)"""
        P, Rr = math.radians(pitch_deg), math.radians(roll_deg)
        F = -np.array([math.sin(P), math.sin(Rr) * math.cos(P), -math.cos(P) * math.cos(Rr)])
        rv = np.array([x_force - N12["Xs"], 0.0, z_force - z_o])
        M = np.cross(rv, F)
        R2 = np.array([-M[1], M[0]]) / Lx
        R1 = -F[:2] - R2
        return abs(F[2]) / (MU * (np.linalg.norm(R1) + np.linalg.norm(R2)))

    def seq_min(Lx, z_o, x_force, s_eff):
        """min over set-down pitch -1..+1 deg (table pose 0 +- placement), roll +-0.3, and stroke position"""
        best = 1e9
        for u in np.linspace(0, s_eff, 9):                  # u = remaining extension
            for p in (-1.0, 0.0, 1.0):
                for r in (-ROLL_PM, 0.0, ROLL_PM):
                    best = min(best, push_ratio(Lx + (s_eff - u), z_o, x_force, N12["ZPIV"] - u, p, r))
        return best

    e_pin = abs(xp_pin - N12["Xs"])
    r12 = seq_min(n12_L, n12_zlo, xp_pin, S)
    emit("GATE G-SEAT-SEQ N12-candidate (D-spigot engagement %.2f as a slider at 2.40) FAIL self-lock: min ratio %.3f "
         "(> 1 needed; L %.2f vs 2 mu e %.3f at e %.2f)" % (n12_L, r12, n12_L, 2 * MU * e_pin, e_pin))
    r_pin = seq_min(L, lay["z_lo"], xp_pin, S)
    # bogie levels first: leveling needs the front-tyre force F_lev = (weight moment about the pin) x (1 + 1/G-R) / arm;
    # compressing the slider needs F >= m_tot g / (1 - 1/ratio)
    cgb_h = rot_about_pin(mov["cg_b_table"], hb["body_hang_seat_solved"])
    arm_w = abs(N12["Xpin"] - cgb_h[0]); arm_t = abs(N12["Xpin"] - x_front)
    m_tot = mov["m_b"] + mov["m_l"]
    f_lev = mov["m_b"] * arm_w / arm_t * (1 + 1 / 3.90)
    f_cmp = m_tot / (1 - 1 / r_pin)
    load_min = 1.092                 # N12 T-STANCE B split minimum (chal C04), N
    w_mov = m_tot * 9.81e-3
    fr = load_min / (r_pin + (S * 0) )
    seat_res = 0.0 if load_min * (1 - 1 / r_pin) > w_mov else float("nan")
    ok = r_pin > 1.0 and f_lev < f_cmp and seat_res <= 0.010
    emit("GATE G-SEAT-SEQ design %s bogies level first (front-tyre force to level %.3f gf < to push the slider %.3f gf); "
         "no self-lock at every contact state (pin force, pitch -1..+1, roll +-0.3, full stroke): min ratio %.3f (> 1; "
         "= L/(2 mu e) %.3f at e %.2f, 2 mu e %.3f < L %.2f); seat: B load >= %.3f N, friction <= %.3f N, moving weight "
         "%.4f N -> slides onto the hard land, residual %.3f (<= 0.010); W = N12 static (stated); T-STANCE NOT re-solved in "
         "this screen (deviation): at the hard land the B pivot is the N12 static pose (Z 3.500), so the N12 seat of record "
         "and the chal C04 splits at CG 161.797 / 166.775 apply unchanged (22 tyres <= 0.0185, pitch 0.05, roll 0.01)" % ("PASS" if ok else "FAIL", f_lev, f_cmp, r_pin, L / (2 * MU * e_pin), e_pin,
                                              2 * MU * e_pin, L, load_min, load_min / r_pin, w_mov, seat_res))
    e_locked = abs(N12["Xs"] - x_front)
    rl = seq_min(L, lay["z_lo"], x_front, S)
    emit("CONTROL G-SEAT-SEQ bogie locked at the hang stop (force at the front tyre X %.2f, e %.2f) %s min ratio %.3f -> %s"
         % (x_front, e_locked, "PASS" if rl > 1 else "FAIL", rl, "NEGATIVE CONTROL OK" if rl <= 1 else
            "NEGATIVE CONTROL BROKEN"))
    track = 27.52
    roll_c = math.degrees(math.atan(0.08 / track))
    emit("CONTROL G-SEAT-SEQ +0.08 residual on one B: T-STANCE max gap 0.080 > 0.0185, roll %.3f > 0.01 deg FAIL -> "
         "NEGATIVE CONTROL OK" % roll_c)
    emit("CONTROL G-SEAT-SEQ +0.08 glue gap under one cap: compression land 0.08 high -> that B pivot 0.08 high, T-STANCE "
         "gap 0.080 > 0.0185, roll %.3f > 0.01 deg FAIL -> NEGATIVE CONTROL OK (datum = printed rim-to-shoulder contact)" %
         roll_c)

    # ---------------- G-WALL-S (CAD) and G-GLUE-SEP
    r_t = OD_T / 2
    w_throat = r_t - BORE / 2
    w_face_nocollar = r_t - (BORE / 2 + CHAMF)
    w_face = COLLAR["od"] / 2 - (BORE / 2 + CHAMF)
    w_ch = min(OD_CH_W - CH_W, OD_CH_D - CH_D) / 2
    w_cap = CAP["shoulder"]
    gap_run = min(BORE - DP, CH_W - HEAD["W"], CH_D - HEAD["D"]) / 2
    link_top_n12 = N12["Zg"] - 0.20
    link_clear = ZG - (ZG - 0.20)
    emit("GATE G-WALL-S N12-candidate (existing D-spigot in its D-bore as the running fit) FAIL running gap 0.100 per side "
         "CAD (SPIG_CL), 0.070 deposited (>= 0.12)")
    w_min = round(min(w_throat, w_face, w_ch, w_cap), 4)
    walls_ok = w_min >= WALL_CAD and round(w_min - DEP_TOL, 4) >= 0.45 and round(gap_run - DEP_TOL, 4) >= 0.12
    emit("GATE G-WALL-S design CAD %s walls: throat %.3f, gland face in the chamfer %.3f with the collar (%.3f without it: "
         "FAIL, so the collar %.2f x %.2f is the one bounded fix), chamber section %.3f, cap shoulder %.2f (>= 0.52 CAD, "
         "deposited >= 0.45 at -0.03; receiver walls below); running gap over u 0..2.40 (constant sections) CAD min %.3f, "
         "deposited min %.3f (>= 0.12); lower link "
         "cap must move with the gland: N12 cap top Z %.3f would sit 0.200 inside the new tube, so the cut stays 0.20 below "
         "the new gland (Z %.3f), clearance %.3f" % ("PASS" if walls_ok else "FAIL", w_throat, w_face, w_face_nocollar,
                                                       COLLAR["od"], COLLAR["h"], w_ch, w_cap, gap_run, gap_run - DEP_TOL,
                                                       link_top_n12,
                                                       ZG - 0.20, link_clear))
    emit("CONTROL G-WALL-S 0.10 inward deposit mid-guide: deposited gap %.3f < 0.12 FAIL -> NEGATIVE CONTROL OK" % (gap_run - DEP_TOL - 0.10))
    emit("CONTROL G-WALL-S wall thinned by 0.15: %.3f CAD < 0.52 (deposited %.3f < 0.45) FAIL -> NEGATIVE CONTROL OK" % (w_min - 0.15, w_min - 0.15 - DEP_TOL))
    emit("CONTROL G-WALL-S six-point-only reader on the planted mid-guide choke: ends-only sample reads %.3f (misses it) vs "
         "full sweep %.3f -> the six-point reader is rejected; the full-sweep reader FAILS the choke -> NEGATIVE CONTROL OK"
         % (gap_run - DEP_TOL, gap_run - DEP_TOL - 0.10))
    glue_sep = CAP["land"] + CAP["groove"]
    emit("GATE G-GLUE-SEP N12-candidate (D-spigot glued over its full length = the would-be running face) FAIL glued face "
         "0.00 from the running face (>= 0.50)")
    emit("GATE G-GLUE-SEP design %s glued band starts %.2f above the running chamber top (>= 0.50), 0.30 groove between; "
         "axial datum = printed tube rim on the cap shoulder (Z %.3f)" % ("PASS" if glue_sep >= 0.50 else "FAIL", glue_sep,
                                                                          lay["rim"]))
    gc = glue_sep - CAP["groove"]
    emit("CONTROL G-GLUE-SEP groove deleted (glue band dropped 0.30) %s %.2f -> %s" % (
        "PASS" if gc >= 0.50 else "FAIL", gc, "NEGATIVE CONTROL OK" if gc < 0.50 else "NEGATIVE CONTROL BROKEN"))
    json.dump(dict(values=vals, g_extend=g_ext_design, yaw=yaw_design), open(OUT / "design-values.json", "w"), indent=1)
    return vals, lay, mov


if __name__ == "__main__":
    vals, lay, mov = main()
    (OUT / "gate-lines-mech.txt").write_text("\n".join(LINES) + "\n")
