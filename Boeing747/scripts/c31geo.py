"""C31 gear geometry (FINAL - C31 Z3 nose31, Z4 truck31, Z5 leg31; F2 pivot u, F3 sweep package, F7 stops, F4 wing float).

Built on c30geo (manifold3d kernel, 1:160 via C31_K = 1.25). Every length in installed mm.

Frames
  T frame (lead truckvox):  truck centre, table w = 0, u FORWARD, v OUTBOARD; axles at u = +-A, w = AH.
  unit frame (c30geo):      origin at the pin centre with the airframe at the loaded datum (mains) / the nose axle;
                            unit = T - (U_P, 0, h_p), h_p = AH - V_FAM[fam] (the pivot is BELOW the axle line by v).
  The leg datum: body bore top bears on the pin top (bore centre w' -0.125); wing slot top 0.25 (kappa_W) above the pin top.
Stops (F7, trial geometry): radial horn faces on the leg paddle (|v| <= LUG_W/2) against radial ear faces on the truck.
"""
import math
import os

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402

import c30geo as G  # noqa: E402
from c30geo import M, Q, _cyl_y, box, ccw, circle_pts, cyl_z, prism_y, to_aircraft, union  # noqa: E402,F401

K = G.K
S = G.S
# ------------------------------------------------------------------ scaled tyre / axle set (= lead truckvox at k 1.25)
TR, TW, AH, DUAL, A, AR, BHW = G.TYRE_R, G.TYRE_W, G.AXLE_H, G.MAIN_DUAL, G.TANDEM, G.AXLE_R, G.BEAM_HW
HUB_R, HUB_D = G.HUB_R, G.HUB_D
KEEL = G.KEEL_RAISE                      # 0.80 absolute: keel floor above the table
YIN, YOUT = DUAL - TW / 2, DUAL + TW / 2  # 2.2225 / 4.76
TABLE_Z = G.TABLE_Z                       # installed table plane (stance -1.00 included)

# ------------------------------------------------------------------ ruled C31 constants (Z1 manifest names)
U_P = float(os.environ.get("C31_U_P", "0.45"))            # F2: pivot forward of mid-tandem, both families
V_FAM = {"wing": 0.85, "body": 0.75}                        # pivot below the axle line
PIN_D = float(os.environ.get("C31_PIN_D", "1.00"))         # OD1 assumption: O1.0 steel wire
PIN_LEN = 4.24
PIN_MASS = {4.24: 0.0261, 9.52: 0.0587}                     # g (steel 7.85 x pi/4 x 1.0^2 x L)
BORE_D = 1.25                                               # body bore (round), CAD
EYE_OD = 3.20                                               # wall 0.975
SLOT_WH = (1.25, 1.60)                                      # wing obround slot (u width, w height)
KAPPA_W = 0.25                                              # wing slot top above the pin top at the datum
CHEEK_HOLE_D = 1.05
LUG_W = 1.28                                                # 8 x 0.16 courses (AMEND 2)
CHEEK_GAP = 1.60
CHEEK_V0, CHEEK_V1 = CHEEK_GAP / 2, CHEEK_GAP / 2 + 0.90   # 0.80 / 1.70
CHEEK_R = 1.65
BOSS_R, BOSS_V1 = 1.00, 2.12
CUP_WALL, CUP_BOSS_R = 0.88, 1.00
CUP_FLOOR = G.TYRE_FLAT + CUP_WALL                          # 1.1925 above the table (shape c31_pc_verify2)
COR_HW, COR_START = 1.55, 1.80                              # corridor |v| <= 1.55 from the pivot + 1.80 forward
RAIL_END, RAIL_R, RAIL_HH = 0.30, 0.30, 1.00                # AMEND 1: rail to A + 0.30, top corner r 0.30, |w - AH| <= 1.00
RAIL_AFT = 1.00                                             # rails start 1.00 fwd of the pivot (overlap the fork zone: one body)
FORK_AFT, FORK_FWD = 2.20, COR_START                        # fork zone (|v| <= CHEEK_V1 in the keel prism) about the pivot
BRAKE_R, BRAKE_V, BRAKE_AFT = 3.10, 2.12, 2.00              # MS3 |v| BHW..2.12; full-width aft pack u <= U_P - 2.0 (F2)
# FINAL-J J-11 + FINAL-J1 A1 drum colour (option A "drum", ruled): tyre colour = tyres + ((bf + ms3 packs, WHOLE, incl. the 0.046
# past bf's front) - union(axles, keel prism, fork, stop pieces, rails)); "ms3x" (alias "ruled") = the literal J-11 list with the
# ms3 packs excluded (G-DRUM control D-ms3x); "shell" = FINAL-J1 fallback (1), colour r >= 2.25 only, packs not excluded;
# "off" = the Porcelain drum (P5-A, G-DRUM control)
DRUM_COLOUR = os.environ.get("C31_DRUM_COLOUR", "drum")
DRUM_SHELL_R = 2.25
Z_OS, Z_TRANS = 3.28, 5.20                                  # piston start / lower->upper above the pivot (F3)
OLEO_MAIN = (2.30, 2.85)
# FINAL-J J-12a (triggered, conductor 11:45: shape lower 1.432 / upper 1.765 at 1:160 <= 1.50 / 1.80): (2.125, 2.50) -> (1.75, 2.05).
# (1.75, 2.05) FAILED the J-12a deposited-section gate (J12-OLEO, run64gates: worst 0.9363 at z 13.0 on the Ø2.05 upper: centre
# void 0.077 mm2 + bead-edge deficit) -> ruled fallback (1) (1.90, 2.25) is the shipped default.  C31_OLEO_NOSE="lo,up" selects
# the other ruled values only: "1.75,2.05" (primary, failed) or (2) "2.125,2.50" (A11).
OLEO_NOSE = tuple(float(t) for t in os.environ.get("C31_OLEO_NOSE", "1.90,2.25").split(","))
NOSE_TRACK = 5.715                                          # ACAP 36 in at 1:160
PAD_HALF = 1.00                                             # lug paddle half width (u)
EYE_CLEAR = G.EYE_CLEAR                                     # 0.20 absolute
C_MAX = 0.155                                               # deposited radial play (bore 1.30 on a 0.99 wire)
VOID_G = 0.26                                               # paddle-side void clearance >= C_MAX + 0.02 + margin
# C31b A (owner + conductor brief 2026-12-24): body-truck climb stop 7.0 -> 10.0 deg (lift-off photos 11.4 / 8.5 deg; ruling A4
# band 7-10). C31B_BODY_CLIMB selects the ruled fallbacks only (9.5, 9.0; never below 8.5). Wing unchanged.
_BODY_CLIMB = float(os.environ.get("C31B_BODY_CLIMB", "10.0"))
# C31B_LEGACY=1 admits the shipped C31 7.0 only to regenerate deleted C31 control inputs / prove the C31 bytes (never a ship build).
assert 8.5 <= _BODY_CLIMB <= 10.0 or (os.environ.get("C31B_LEGACY") == "1" and _BODY_CLIMB == 7.0), \
    "C31b A: body climb fallbacks 10.0 / 9.5 / 9.0, never below 8.5"
CLIMB = {"wing": 53.0, "body": _BODY_CLIMB}
STAND_PITCH = 15.0                                          # display stand nose-up pitch (world = airframe + 15)
# G-T1 lever world ranges: wing 0-53 and 15-68 (table / stand), body 0 .. climb + 15 (C31: 0-22; C31b: 0-25)
LEVER_RANGES = {"wing": ((0.0, 53.0), (15.0, 68.0)), "body": ((0.0, CLIMB["body"] + STAND_PITCH),)}
SWEEP_LO = -14.5                                            # FINAL-C/D: R4 sweep from min theta_H - 0.5 (>= -14.0 - 0.5)
VIRTUAL = 2.0                                               # F3: virtual +2.0 beyond climb (stop lands removed), clearance >= 0.10
# FINAL-D (cont.) E2 stop set (binding). Level: paddle back-wall (PBW, FINAL-D D2) wing; climb: flat oleo-front crossbar on the
# leaf slit (wing). Body: aft wedge arm (E1e/E2c, primary) or PBW + forward tongue (E3 body fallback 1).
PBW = {"wing": dict(tau=10.8, land=0.55, u_b=-1.405), "body": dict(tau=9.0, land=0.55, u_b=-1.320)}
PBW_BACK = -2.20                                            # material behind the wall to the fork end (u' -2.20)
XBAR = dict(u_f=1.1395, w0=4.01, w1=4.51, v0=0.155, v1=1.55, rec=0.15, slope=1.05, stub_v=(-1.55, -0.885), stub_rec=0.30)
DW = {"wing": (-0.25, 0.35), "body": (0.0, 0.25)}           # leg vertical offset vs the pin datum (slot/bore travel)
DW_HANG = {"wing": 0.35, "body": 0.25}                      # hanging (pin on the slot/bore bottom): climb stop state
LEAF_T = 0.55                                               # wing door leaf thickness (solid, try first)
LEAF_U = 3.6 * K                                            # leaf chord (C30 3.6 x K)
TL_T, TL_W = 0.55, 0.92                                     # C31c: two thicknesses, one pair of arms
NOSE_SH = (G.KEY_M[0] + 0.40, G.KEY_M[1] + 0.40)            # R8: shoulder half sizes = KEY_M + 0.40 (not smaller)
NOSE_CHAMFER0 = 0.875                                       # J-12a: PINNED (= 0.70 x 2.50 / 2, A11) so shoulder/pocket/key stay
LEG_T = ((1., 0., 0., 0.), (0., 0., -1., 0.), (0., 1., 0., LUG_W / 2))  # (u,v,w) -> (u, -w, v + 0.64): inboard flat down
NOSE_POCKET = os.environ.get("C31_NOSE_POCKET", "insertable")             # D07: airframe nose pocket; "conformal" = pre-D07 control


def h_p(fam):
    return AH - V_FAM[fam]


# ------------------------------------------------------------------ placement
def unit_info(g):
    """c30geo.unit_info with the C31 pivot: X 0.45 forward of mid-tandem (mains), Z0 = table + h_p; nose unchanged."""
    u = G.unit_info(g)
    if u["fam"] != "nose":
        u["X_mid"] = u["X"]
        u["X"] = u["X"] - U_P                      # u forward = -x
        u["Z0"] = TABLE_Z + h_p(u["fam"])
        u["H"] = u["SEAT"] - u["Z0"]
        u["climb"] = CLIMB[u["fam"]]
    return u


def place_unit(m, g):
    u = unit_info(g)
    return to_aircraft(m, u["X"], u["Y"], u["Z0"], u["o"])


# ------------------------------------------------------------------ small helpers
def _poly(pts):
    return ccw(np.asarray(pts, float))


def sector_pts(r0, r1, a0, a1, n=48, c=(0.0, 0.0)):
    """(u, w) annular sector; angles in degrees FROM +w TOWARD +u."""
    a = np.radians(np.linspace(a0, a1, n))
    outer = np.column_stack([c[0] + r1 * np.sin(a), c[1] + r1 * np.cos(a)])
    inner = np.column_stack([c[0] + r0 * np.sin(a[::-1]), c[1] + r0 * np.cos(a[::-1])])
    return _poly(np.vstack([outer, inner]))


def obround_pts(wd, ht, c=(0.0, 0.0), n=48):
    r = wd / 2
    h = max(ht / 2 - r, 0.0)
    a = np.linspace(0, math.pi, n)
    top = np.column_stack([c[0] + r * np.cos(a), c[1] + h + r * np.sin(a)])
    bot = np.column_stack([c[0] - r * np.cos(a), c[1] - h - r * np.sin(a)])
    return _poly(np.vstack([top, bot]))


def rot(m, th):
    """TRUCK piece into the LEG frame at truck pitch th (deg, nose-up +): truck forward-up = rotate((0, -th, 0))."""
    return m.rotate((0, -th, 0))


def rot_leg(m, th):
    """LEG piece into the TRUCK frame at truck pitch th: the inverse, rotate((0, +th, 0)) (c30geo slot_void convention;
    c31stops.place). A leg point straight up goes forward (+u) for th > 0."""
    return m.rotate((0, th, 0))


def sweep(piece, a0, a1, step=0.5, dw=0.0, du=0.0):
    """LEG piece swept into the truck frame from pitch a0 to a1 (deg): union of the poses plus the hulls between steps (convex
    pieces only); the piece is offset by (du, dw) in the leg frame first (pin play / slot travel)."""
    p = piece.translate((du, 0, dw)) if (dw or du) else piece
    n = max(1, int(math.ceil(abs(a1 - a0) / step)))
    angs = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    poses = [rot_leg(p, a) for a in angs]
    hulls = [M.batch_hull([poses[i], poses[i + 1]]) for i in range(n)]
    return union(poses + hulls)


# ------------------------------------------------------------------ leg profile pieces (leg frame = unit frame at dw 0)
def eye_outline(fam, od=EYE_OD, kappa=KAPPA_W):
    """(u, w) eye outline and bore outline for the family."""
    if fam == "wing":
        sw, sh = SLOT_WH
        top = 0.5 + kappa                          # slot top above the pin centre at the datum
        cw = top - sh / 2                          # slot centre
        bore = obround_pts(sw, sh, (0.0, cw))
        eye = obround_pts(od, sh + (od - sw), (0.0, cw))
        return eye, bore, cw
    cw = 0.5 - BORE_D / 2                          # body: bore top on the pin top -> centre -0.125
    return circle_pts(od / 2, (0.0, cw)), circle_pts(BORE_D / 2, (0.0, cw)), cw


def paddle_pieces(z_top=Z_OS + 0.30):
    hv = LUG_W / 2
    return box(-PAD_HALF, PAD_HALF, -hv, hv, 0.0, z_top)


# ------------------------------------------------------------------ TRUCK31 (Z4)
def cup_void(sv, big=20.0, r_out=None):
    """MS1 front-tyre cup (T frame), open on the INBOARD face: annulus r 1.0 .. TR - 0.88 about the front axle, floor w >= 1.1925,
    |v| from YIN to YOUT - 0.88 (3.88); inside the hub-recess radius only to YOUT - HUB_D - 0.88 (3.35) so the wall behind the
    outer hub recess stays 0.88."""
    def ann(r0, r1, v0, v1):
        a = _cyl_y(r1, A, AH, v0, v1, Q) - _cyl_y(r0, A, AH, v0 - .1, v1 + .1, 64)
        return a - box(-big, big, -big, big, -big, CUP_FLOOR)
    v_out, v_hub = YOUT - CUP_WALL, YOUT - HUB_D - CUP_WALL
    r_out = TR - CUP_WALL if r_out is None else r_out       # r_out: Z10 control "cup O6.6" (r 3.30, roof span > 6.0)
    pos = union([ann(HUB_R, r_out, YIN - 0.01, v_out), ann(CUP_BOSS_R, HUB_R + 0.001, YIN - 0.01, v_hub)])
    return pos if sv > 0 else pos.mirror((0, 1, 0))


CUP_FILL_W_SHIP = -0.90                                     # FINAL-G G4 (1) / FINAL-H H4: cup solid to unit w -0.90, all trucks
GUSSET_V0, GUSSET_V1, GUSSET_HU, GUSSET_EMB = 1.72, YIN, 0.25, 0.05   # FINAL-H H4 (|v| 1.72 .. 2.2225, u_f +-0.25, embed 0.05)
KEEL_HU, KEEL_EMB = 0.25, 0.05                              # FINAL-H H5 T1 hub keel web u_axle +-0.25, embed 0.05
GUSSET_DEG_SHIP = 50.0                                      # FINAL-H H4 fallback (2) angle, kept for FINAL-H1 H1-1 fallback (1) only
GUSSET_SHIP = False                                         # FINAL-H1 H1-1: wing stub gusset DROPPED (ship = no gusset; the stub is
#                                                            anchored by the H8 cup fill + solid aid interface). True = H1-1 fb (1).


def stub_gussets(u_f, aw, deg=None):
    """FINAL-H H4: right-triangle gusset under each wing front-axle stub, (v, w) plane, vertical leg on the tyre inner face
    |v| 2.2225, horizontal leg under the stub bottom w = aw - AR (-0.806 wing), hypotenuse at `deg` from horizontal
    (45: from (2.2225, -1.309) to (1.72, -0.806)); legs embedded 0.05 into the tyre and the stub; u_f +- 0.25. Both sides."""
    deg = GUSSET_DEG_SHIP if deg is None else deg
    wb = aw - AR                                   # stub bottom
    dv = GUSSET_V1 - GUSSET_V0
    dw = dv * math.tan(math.radians(deg))
    e = GUSSET_EMB
    k = math.tan(math.radians(deg))
    tri = [(GUSSET_V0, wb), (GUSSET_V0, wb + e), (GUSSET_V1 + e, wb + e), (GUSSET_V1 + e, wb - dw - e * k)]
    out = []
    for sv in (1, -1):
        pts = np.array([(sv * v, w) for v, w in tri])
        # (v, w) polygon extruded along u: build in (u=v, w) with prism_y then rotate v<->u
        poly = _poly(pts)
        pr = prism_y(poly, u_f - GUSSET_HU, u_f + GUSSET_HU)          # axes: (u <- v_poly, v <- u range, w)
        out.append(pr.transform(((0., 1., 0., 0.), (1., 0., 0., 0.), (0., 0., 1., 0.))))
    return union(out)


def hub_keels(u_a, aw, w_fill):
    """FINAL-H H5 T1: hub keel under every cup boss (front axle, both cups): (u, w) 45 deg teardrop on the boss circle r CUP_BOSS_R
    (apex down) + a vertical web u_a +- 0.25 down to the cup-fill top w_fill (embedded 0.05); v over the boss length inside the
    cup, |v| YIN .. YOUT - HUB_D - CUP_WALL (+0.05 into the back wall)."""
    r = CUP_BOSS_R
    circ = [(u_a + r * math.sin(t), aw - r * math.cos(t)) for t in np.radians(np.linspace(45, 315, 55))]
    apex = (u_a, aw - r * math.sqrt(2))
    td = _poly([apex] + circ)
    hu = KEEL_HU
    w_join = apex[1] + hu + 0.02                                 # teardrop half-width >= 0.25 above this
    web = _poly([(u_a - hu, w_fill - KEEL_EMB), (u_a + hu, w_fill - KEEL_EMB), (u_a + hu, w_join), (u_a - hu, w_join)])
    v0, v1 = YIN, YOUT - HUB_D - CUP_WALL + KEEL_EMB
    out = []
    for sv in (1, -1):
        lo, hi = (v0, v1) if sv > 0 else (-v1, -v0)
        out += [prism_y(td, lo, hi), prism_y(web, lo, hi)]
    return union(out)


def wheel_blank(u, w, v0, v1, *, nose=False, aft_body=False):
    """Symmetric shoulder roll, fading to the full-width loaded flat.

    The main inner face retains 0.60 radial stock outside the hollow cup.
    Limit the mass removed high up on a moving wheel for the 9.52 pin.
    The fixed nose can take the deeper roll. No change at the bed.
    """
    shoulder = ([(0., .42), (.10, .19), (.30, .055), (.58, 0.)] if nose else
                [(0., .28), (.08, .116), (.21, .03), (.45, 0.)])
    rings = [(v0 + d, cut) for d, cut in shoulder] + [(v1 - d, cut) for d, cut in reversed(shoulder)]
    a = np.arange(Q) * (2 * math.pi / Q)
    start, rise = (.58, .78) if nose else (.20, .24)
    fade = np.clip((AH + TR * np.sin(a) - start) / rise, 0., 1.)
    if aft_body:
        # The rear body tyre screens the insertion channel (S2b).
        # Keep both shoulders fuller over the crown, not at the sidewall.
        fade *= 1. - .5 * np.clip((np.sin(a) - .80) / .20, 0., 1.)
    xyz, faces = [], []
    for j, (v, cut) in enumerate(rings):
        radius = TR - cut * fade
        xyz.extend(zip(u + radius * np.cos(a), np.full(Q, v), w + radius * np.sin(a)))
        if j:
            for i in range(Q):
                k, n = (j - 1) * Q + i, (j - 1) * Q + (i + 1) % Q
                faces.extend([(k, k + Q, n + Q), (k, n + Q, n)])
    end = (len(rings) - 1) * Q
    for i in range(1, Q - 1):
        faces.extend([(0, i, i + 1), (end, end + i + 1, end + i)])
    return M(G.md.Mesh64(np.asarray(xyz, float), np.asarray(faces, np.uint64)))


def hub_recess(u, w, vo, sv, *, nose=False):
    """Recess with an integral centre boss. Ramp its lower edge
    at 45 degrees so its first upright courses grow out of the back wall."""
    v = abs(vo)
    floor = v - HUB_D
    recess = _cyl_y(HUB_R, u, w, floor, v + .01, 64)
    r, tip = (.80, v + .02) if nose else (.64, floor + .46)
    boss = _cyl_y(r, u, w, floor - .04, tip, 48)
    ramp = G.prism_x(_poly([(floor - .06, w - r - .06), (v + .04, w - r + HUB_D + .04),
                            (v + .04, w + 1), (floor - .06, w + 1)]), u - 1, u + 1)
    recess = recess - (boss ^ ramp)
    return recess if sv > 0 else recess.mirror((0, 1, 0))


def truck31(fam, u_p=None, v=None, *, cups=True, corridor=True, rails=True, ms3=True, brake_full=True, stops=False,
            filled_slot=False, th_level=None, th_climb=None, solid_front_axle=False, cor_hw=None, rail_end=None,
            keep_parts=False, eye_od=EYE_OD, slot_mask_lug=False, stopset=None, eye_fwd_trim=0.0, base_ch=None, cup_r_out=None,
            cup_fill_w="ship", stub_gusset=None, hub_keel=True, gusset_deg=None, stub_flat=None, drum_colour=None):
    """Main truck in the UNIT frame (pivot origin). Returns (body, info) or (body, tyres, info) with keep_parts.
    FINAL-H H8.1 shipped print geometry (defaults): cup fill to unit w -0.90 on all 4 trucks (cup_fill_w None = off, control),
    wing front-stub gussets: FINAL-H1 H1-1 DROPPED (stub_gusset None = GUSSET_SHIP and wing = off; True = H1-1 fallback (1) at
    GUSSET_DEG_SHIP 50), hub keels on every
    cup boss (hub_keel False = the H5 T1 control). Gussets and keels are WHITE (cut from the tyre colour volume)."""
    if isinstance(cup_fill_w, str):
        cup_fill_w = CUP_FILL_W_SHIP
    if stub_gusset is None:
        stub_gusset = GUSSET_SHIP and fam == "wing"           # FINAL-H1 H1-1
    gusset_deg = GUSSET_DEG_SHIP if gusset_deg is None else gusset_deg
    u_p = U_P if u_p is None else u_p
    v_f = V_FAM[fam] if v is None else v
    hp = AH - v_f
    # void over the extended R4 range + the virtual +2.0 (FINAL-D E2: VOID_G 0.26 everywhere but the stop solids, which are
    # ADDED after the void cut; stops=True / stopset adds them, see stop_parts)
    th_lo = SWEEP_LO if th_level is None else th_level
    th_hi = CLIMB[fam] + VIRTUAL if th_climb is None else th_climb
    cor_hw = COR_HW if cor_hw is None else cor_hw
    rail_end = RAIL_END if rail_end is None else rail_end
    big = 20.0
    # ---- T frame (table w 0, mid-tandem u 0)
    tyres, cores = [], []
    for su in (-1, 1):
        for sv in (-1, 1):
            c = sv * DUAL
            v0, v1 = c - TW / 2, c + TW / 2
            t = wheel_blank(su * A, AH, v0, v1, aft_body=fam == "body" and su < 0)
            vo = v1 if sv > 0 else v0
            rec = hub_recess(su * A, AH, vo, sv)
            t = t - rec
            if cups and su > 0:                    # MS1: front tyres hollow, open inboard, walls 0.88, hub boss r 1.0
                cv = cup_void(sv, r_out=cup_r_out)
                if cup_fill_w is not None:         # FINAL-G G4 Z10-AX fallback (1): cup solid up to UNIT w cup_fill_w (-0.90)
                    cv = cv - box(-big, big, -big, big, -big, cup_fill_w + hp)
                t = t - cv
            tyres.append(t - box(-big, big, -big, big, -big, 0.0))     # tyre-only stance: table trim on the tyres only
            cores.append(_cyl_y(HUB_R, su * A, AH, v0 - .01, v1 + .01, 64) - rec)
    parts = list(tyres)
    drum_colour = DRUM_COLOUR if drum_colour is None else drum_colour
    drum_excl = []                                  # FINAL-J J-11: structure the Charcoal drum colour excludes
    # axles: rear full width; front between the tyres (+0.05 into each tyre boss) unless the control asks for a solid axle
    parts.append(_cyl_y(AR, -A, AH, -(DUAL + 0.3 * K), DUAL + 0.3 * K, Q))
    parts.append(_cyl_y(AR, A, AH, -(DUAL + 0.3 * K), DUAL + 0.3 * K, Q) if not cups else
                 _cyl_y(AR, A, AH, -(YIN + 0.05), YIN + 0.05, Q))
    drum_excl += parts[-2:]
    # keel / beam: c30 chamfered prism, floor KEEL above the table, 45 deg flanks from the axle tangents
    tq = AR / math.sqrt(2)
    wf = KEEL
    keel_uw = ccw([(-(A - tq), AH - tq), (-(A - tq) + (AH - tq - wf), wf), ((A - tq) - (AH - tq - wf), wf),
                   (A - tq, AH - tq), (A, AH), (A, AH + AR), (-A, AH + AR), (-A, AH)])
    floor_half = (A - tq) - (AH - tq - wf)
    parts.append(prism_y(keel_uw, -BHW, BHW))
    fork = prism_y(keel_uw, -CHEEK_V1, CHEEK_V1) ^ box(u_p - FORK_AFT, u_p + FORK_FWD, -CHEEK_V1, CHEEK_V1, wf, AH + AR + .01)
    parts.append(fork)
    drum_excl += [parts[-2], fork]
    if ms3:
        br = _cyl_y(BRAKE_R, -A, AH, BHW - 0.01, BRAKE_V, Q) + _cyl_y(BRAKE_R, -A, AH, -BRAKE_V, -(BHW - 0.01), Q)
        parts.append(br - box(-big, big, -big, big, -big, KEEL))
        ms3_m = parts[-1]
        if drum_colour in ("ruled", "ms3x"):
            drum_excl.append(parts[-1])             # J-11 literal list: "ms3 packs" excluded (control D-ms3x)
    else:
        ms3_m = None
    bf = None
    if brake_full:
        bf = _cyl_y(BRAKE_R, -A, AH, -BRAKE_V, BRAKE_V, Q) ^ box(-big, u_p - BRAKE_AFT, -big, big, KEEL, big)
        parts.append(bf)
    body = union(parts)
    if corridor:
        body = body - box(u_p + COR_START, big, -cor_hw, cor_hw, -big, big)
    if rails and corridor:
        x0, x1 = u_p + RAIL_AFT, A + rail_end
        w0, w1 = AH - RAIL_HH, AH + RAIL_HH
        r = RAIL_R
        a = np.linspace(0, math.pi / 2, 12)
        corner = np.column_stack([x1 - r + r * np.cos(a), w1 - r + r * np.sin(a)])
        prof = _poly(np.vstack([[(x0, w0), (x1, w0)], corner, [(x0, w1)]]))
        rl = [prism_y(prof, cor_hw, YIN + 0.05), prism_y(prof, -(YIN + 0.05), -cor_hw)]
        body = union([body] + rl)
        drum_excl += rl
    if solid_front_axle:
        # sweep control 1 (ruling l.656): the front axle bar re-added ACROSS the corridor (full width, after the corridor cut);
        # the C31 corridor through the front axle is what lets the lower oleo pass at climb. (C31 deviation D-C31-SW-3: the
        # first coding extended the bar into the cups BEFORE the corridor cut, which the corridor then removed -> control passed.)
        body = union([body, _cyl_y(AR, A, AH, -(DUAL + 0.3 * K), DUAL + 0.3 * K, Q)])
    # cheeks + bosses about the pivot
    pc = (u_p, hp)
    ch = _poly(circle_pts(CHEEK_R, pc, Q))
    body = union([body, prism_y(ch, CHEEK_V0, CHEEK_V1), prism_y(ch, -CHEEK_V1, -CHEEK_V0),
                  _cyl_y(BOSS_R, u_p, hp, CHEEK_V1 - 0.01, BOSS_V1, 64), _cyl_y(BOSS_R, u_p, hp, -BOSS_V1, -(CHEEK_V1 - 0.01), 64)])
    # ---- unit frame from here
    body = body.translate((-u_p, 0, -hp))
    tyre_u = [t.translate((-u_p, 0, -hp)) for t in tyres]
    core_u = [c.translate((-u_p, 0, -hp)) for c in cores]
    if not filled_slot:
        body = body - slot_void(fam, th_lo, th_hi, eye_od=eye_od, mask_lug=slot_mask_lug, eye_fwd_trim=eye_fwd_trim)
    # FINAL-F F2(1): BODY base-truck fork channel (the u 1.526-1.800 sliver), in the shipped truck AND the no-stop twin; the
    # G-HID-a envelope() stays un-cut (base_ch=False). base_ch: None = family default, False = off (controls), dict = overrides.
    if base_ch is None:
        base_ch = fam == "body" and not filled_slot
    if base_ch:
        body = body - base_channel(fam, **(base_ch if isinstance(base_ch, dict) else {}))
    sp = {}
    if stops or stopset:
        sp = stop_parts(fam, stopset if stopset is not None else default_stopset(fam), u_p=u_p)
        for k in sp.get("cut", []):
            body = body - k
        add = [sp[kk] for kk in ("level", "climb", "stub", "floor") if sp.get(kk) is not None]
        if add:
            body = union([body] + add)
        drum_excl_u = list(add)                      # stop pieces (unit frame)
    else:
        drum_excl_u = []
        for k in sp.get("cut_after", []):
            body = body - k
    # FINAL-H H4 / H5 T1 print geometry (unit frame), white, fused; added after every cut (none of the cuts reaches them)
    print_aid = []
    aw = v_f                                       # axle line, unit w
    if stub_flat and cups and corridor:
        # FINAL-H H4 fallback (1) (builder's (b)): front-axle stub bottom flattened to unit w (aw - AR) + stub_flat, |v| cor_hw ..
        # the stub's own +0.05 into the cup; the tyres (cup fill, walls) are excluded from the cut
        uf = A - u_p
        cut = union([box(uf - AR - 0.01, uf + AR + 0.01, cor_hw - 0.001, YIN + 0.05 + 0.001, -big, aw - AR + stub_flat),
                     box(uf - AR - 0.01, uf + AR + 0.01, -(YIN + 0.05 + 0.001), -(cor_hw - 0.001), -big, aw - AR + stub_flat)])
        body = body - (cut - union(tyre_u))
    if stub_gusset and cups and corridor:
        print_aid += [stub_gussets(A - u_p, aw, deg=gusset_deg)]
    if hub_keel and cups:
        print_aid += [hub_keels(A - u_p, aw, cup_fill_w if cup_fill_w is not None else CUP_FLOOR - hp)]
    if print_aid:
        body = union([body] + print_aid)
    # cheek hole (CAD 1.05) through cheeks + bosses only (hidden pin, no tyre channel)
    body = body - _cyl_y(CHEEK_HOLE_D / 2, 0, 0, -(BOSS_V1 + 0.01), BOSS_V1 + 0.01, 48)
    info = dict(fam=fam, u_p=u_p, v=v_f, h_p=round(hp, 4), table_w=round(-hp, 4), axle_w=round(v_f, 4),
                keel_floor_w=round(wf - hp, 4), keel_floor_half=round(floor_half, 4), keel_floor_u0=round(-u_p, 4),
                climb=th_hi, level=th_lo, axles_u=[round(A - u_p, 4), round(-A - u_p, 4)], cups=cups, corridor=corridor,
                rails=rails, ms3=ms3, brake_full=brake_full, stops=bool(stops or stopset), cor_hw=cor_hw, rail_end=rail_end, cup_fill_w=cup_fill_w,
                stub_gusset=bool(stub_gusset and cups and corridor), hub_keel=bool(hub_keel and cups), gusset_deg=gusset_deg,
                stub_flat=stub_flat if (stub_flat and cups and corridor) else None, stop_parts=sp)
    info["drum_colour"] = drum_colour if bf is not None else None
    if keep_parts:
        tyre_m = union(tyre_u) - union(core_u + print_aid)
        if bf is not None and drum_colour in ("ruled", "ms3x", "drum", "shell"):
            # FINAL-J J-11 / FINAL-J1 A1: the rear brake drum joins the tyre (Charcoal) colour; geometry unchanged
            dr = bf if (ms3_m is None or drum_colour in ("ruled", "ms3x")) else union([bf, ms3_m])   # packs WHOLE (A1)
            if drum_colour == "shell":                # FINAL-J1 fallback (1): outer shell r >= 2.25 only
                dr = dr - _cyl_y(DRUM_SHELL_R, -A, AH, -BRAKE_V - 0.01, BRAKE_V + 0.01, Q)
            dr = dr - union(drum_excl)
            dr = dr.translate((-u_p, 0, -hp))
            if drum_excl_u:
                dr = dr - union(drum_excl_u)
            info["drum_colour_vol"] = round(float((dr ^ body).volume()), 4)
            tyre_m = union([tyre_m, dr])
        tyre_m = tyre_m ^ body                       # tyres as finally cut (cups, table trim)
        return body, tyre_m, info
    return body, info


def slot_void(fam, th_lo, th_hi, eye_od=EYE_OD, mask_lug=False, eye_fwd_trim=0.0):
    """|v| <= CHEEK_V0 void in the truck frame (leg pieces swept with rot_leg, +theta = leg forward):
    - eye envelope: the eye hull over du +-(EYE_CLEAR + C_MAX) and the slot/bore travel dw, SWEPT over [th_lo, th_hi] (the wing
      eye is an obround and the body eye circle is off the pin, so the envelope changes with angle);
    - the paddle with VOID_G clearance on every side, all dw, swept [th_lo, th_hi].
    The E2 stop solids are added AFTER this cut (truck31 stop_parts); the body arm pocket/slot are extra cuts."""
    hv = CHEEK_V0
    dlo, dhi = DW[fam]
    eye, _, cw = eye_outline(fam, od=eye_od)
    e = np.asarray(eye)
    ex = prism_y(_poly(e), -hv, hv)
    ec = EYE_CLEAR + C_MAX
    eye_hull = M.batch_hull([ex.translate((du, 0, dw)) for du in (-ec, ec) for dw in (dlo - ec, dhi + ec)])
    parts = [sweep(eye_hull, th_lo, th_hi)]
    z_top = Z_OS + 0.30
    big = box(-PAD_HALF - VOID_G, PAD_HALF + VOID_G, -hv, hv, dlo, z_top + dhi + VOID_G)
    parts.append(sweep(big, th_lo, th_hi))
    v = union(parts)
    if eye_fwd_trim:                                 # G-ASM control (3): the void's forward boundary moved aft (band narrowed)
        v = v ^ v.translate((-eye_fwd_trim, 0, 0))
    return v


# ------------------------------------------------------------------ FINAL-D (cont.) E2 stop set
_ENV = {}


def envelope(fam, u_p=None):
    """Un-cut truck envelope (FINAL-D D7 / E4 G-HID-a): truck31 with corridor=False and the slot filled, all else equal."""
    key = (fam, U_P if u_p is None else u_p)
    if key not in _ENV:
        _ENV[key] = truck31(fam, u_p=u_p, corridor=False, filled_slot=True, base_ch=False)[0]
    return _ENV[key]


def beam_top(fam):
    return AH + AR - h_p(fam)                      # unit frame (2.50625 wing / 2.40625 body)


def rot_pt(u, w, th):
    """Leg-frame point into the truck frame at pitch th (rot_leg on a point)."""
    t = math.radians(th)
    return math.cos(t) * u + math.sin(t) * w, -math.sin(t) * u + math.cos(t) * w


def pbw_solid(fam, u_b=None, tau=None, land=None, top=0.0, u_back=PBW_BACK, hv=CHEEK_V0):
    """PBW wall (FINAL-D D2): plane face from (u_b, w_a) to (u_b - (w_b - w_a) tan tau, w_b), top aft, material aft of it to u_back,
    w_a = beam top - land, w_b = beam top + top (top > 0 only for the D5(f) control), |v| <= CHEEK_V0."""
    d = PBW[fam]
    u_b = d["u_b"] if u_b is None else u_b
    tau = d["tau"] if tau is None else tau
    land = d["land"] if land is None else land
    wb = beam_top(fam) + top
    wa = beam_top(fam) - land
    du = (wb - wa) * math.tan(math.radians(tau))
    return prism_y(_poly([(u_back, wa), (u_b, wa), (u_b - du, wb), (u_back, wb)]), -hv, hv)


def _halfspace_v(v_edge, w_edge, slope, toward):
    """Half-space w' >= w_edge - slope * |v - v_edge| on the side away from the edge (toward = +1: material at v >= v_edge rises
    toward -v; toward = -1: material at v <= v_edge rises toward +v); a prism along u."""
    if toward > 0:
        pts = [(v_edge - 3.0, w_edge + 3.0 * slope), (v_edge + 5.0, w_edge - 5.0 * slope), (v_edge + 5.0, 40.0), (v_edge - 3.0, 40.0)]
    else:
        pts = [(v_edge - 5.0, w_edge - 5.0 * slope), (v_edge + 3.0, w_edge + 3.0 * slope), (v_edge + 3.0, 40.0), (v_edge - 5.0, 40.0)]
    return G.prism_x(ccw(np.asarray(pts, float)), -30.0, 30.0)


def xbar_solid(fam="wing", u_f=None, w0=None, w1=None, v0=None, v1=None, rec=None, slope=None, th=None, dw=None, clip=True,
               lift=0.0, face_off=0.0, side=1):
    """Wing climb crossbar (E2(b)): truck solid whose face is the plane u_leg = u_f (normal +u of the leg frame) in the CAD-nominal
    hanging pose (th 53, leg up by dw 0.35); the face band is leg-datum w0..w1 (r 4.36-4.86 above the pin); below the band the
    material steps back by rec (gusset); the underside is the 45+ deg plane w' >= w'(P1) - slope (v - v0) rising toward the slit
    edge, so it grows off the +v rail wall (self-supporting, anchored on the rail); clipped to the un-cut envelope (hidden).
    side = -1 builds the recessed mirror stub (v stub_v, face u_f + stub_rec, plane rising toward +v)."""
    X = XBAR
    u_f = X["u_f"] if u_f is None else u_f
    w0 = X["w0"] if w0 is None else w0
    w1 = X["w1"] if w1 is None else w1
    rec = X["rec"] if rec is None else rec
    slope = X["slope"] if slope is None else slope
    th = CLIMB[fam] if th is None else th
    dw = DW_HANG[fam] if dw is None else dw
    if side > 0:
        va = X["v0"] if v0 is None else v0
        vb = X["v1"] if v1 is None else v1
        uf = u_f + face_off
    else:
        va, vb = X["stub_v"]
        uf = u_f + X["stub_rec"] + face_off
    big = 8.0
    face = box(uf, uf + big, va, vb, w0, w1)
    gus = box(uf + rec, uf + big, va, vb, w0 - big, w0 + 1e-3)
    sol = rot_leg(union([face, gus]).translate((0, 0, dw)), th)
    p1 = rot_pt(uf, w0 + dw, th)
    sol = sol ^ _halfspace_v(va if side > 0 else vb, p1[1], slope, side)
    if clip:
        sol = sol ^ envelope(fam)
    if lift:
        sol = sol.translate((0, 0, lift))
    return sol


# ---- body: aft wedge arm (E1e / E2c, primary)
ARM = dict(p0=(0.0, -0.25), phi_l=-97.0, phi_u=-87.0, r_a=3.4, r_b=4.4, r_o=4.45, r_root=1.2, t_root=0.75, r_blend=3.2,
           psi_c=-79.607, psi_l=-105.94, s=0.30, clear=0.06, dw_f=0.125, wall_depth_l=30.0, wall_depth_c=25.0)
# psi_c / psi_l: 3-D solve on the slotted mesh (c31armsolve.py, build/run8stop/body): H-nominal climb 7.004, T min 0.250


def _dirv(phi):
    p = math.radians(phi)
    return np.array([math.sin(p), math.cos(p)])


def arm_poly(a=None):
    """Leg-frame (u, w) arm outline: lower face on the radial line phi_l through the H-nominal pin p0, upper face phi_u, r_a..r_o;
    a 0.75 root from r_root blending into the upper face at r_blend (printable width on the side-down leg)."""
    a = dict(ARM, **(a or {}))
    p0 = np.array(a["p0"])
    dl, du_ = _dirv(a["phi_l"]), _dirv(a["phi_u"])
    nl = np.array([-dl[1], dl[0]])
    if nl[1] < 0:
        nl = -nl
    pts = [p0 + a["r_root"] * dl, p0 + a["r_o"] * dl, p0 + a["r_o"] * du_, p0 + a["r_blend"] * du_,
           p0 + a["r_root"] * dl + a["t_root"] * nl]
    from shapely.geometry import MultiPoint
    hull = MultiPoint([tuple(x) for x in pts]).convex_hull
    return np.asarray(hull.exterior.coords)[:-1]


def arm_piece(a=None, hv=LUG_W / 2):
    return prism_y(_poly(arm_poly(a)), -hv, hv)


def _sector(r0, r1, psi0, psi1, n=40):
    return sector_pts(r0, r1, psi0, psi1, n)


def arm_walls(fam, a=None):
    """Level wall (material below the radial line psi_l) and climb wall (material above psi_c), r_a..r_b, |v| <= CHEEK_V0, about the
    pivot (truck origin), clipped to the envelope."""
    a = dict(ARM, **(a or {}))
    hv = CHEEK_V0
    env = envelope(fam)
    lvl = clm = None
    if a.get("psi_l") is not None:
        lvl = prism_y(_sector(a["r_a"], a["r_b"], a["psi_l"] - a["wall_depth_l"], a["psi_l"]), -hv, hv) ^ env
    if a.get("psi_c") is not None:
        clm = prism_y(_sector(a["r_a"], a["r_b"], a["psi_c"], a["psi_c"] + a["wall_depth_c"]), -hv, hv) ^ env
        clm = clm ^ box(-50, 50, -50, 50, -50, beam_top(fam))       # E4 G-HID-a: nothing above the beam top (contact w ~0.7)
    return lvl, clm


def arm_pocket(fam, a=None):
    """Arm swept with VOID_G (2-D buffer) over SWEEP_LO..climb + VIRTUAL, both bore positions; |v| <= CHEEK_V0."""
    from shapely.geometry import Polygon as _P
    a = dict(ARM, **(a or {}))
    pg = np.asarray(_P(arm_poly(a)).buffer(VOID_G, 16).exterior.coords)[:-1]
    pc = prism_y(_poly(pg), -CHEEK_V0, CHEEK_V0)
    lo, hi = SWEEP_LO, CLIMB[fam] + VIRTUAL
    return union([sweep(pc, lo, hi, dw=d) for d in DW[fam]])


def arm_slot(fam, a=None, s=None, top=12.0):
    """Assembly slot (E1e): the arm's vertical drop channel at the u offset s (leg dw_f, pin centred), + the slide s -> 0 at the
    final height, each grown by 'clear'; |v| <= CHEEK_V0. With s > 0 the climb wall survives over the arm's outer s - clear."""
    from shapely.geometry import MultiPoint, Polygon as _P
    a = dict(ARM, **(a or {}))
    s = a["s"] if s is None else s
    P = arm_poly(a) + np.array([0.0, a["dw_f"]])
    drop = MultiPoint([tuple(x) for x in np.vstack([P + [s, 0.0], P + [s, top]])]).convex_hull.buffer(a["clear"], 16)
    slide = MultiPoint([tuple(x) for x in np.vstack([P + [s, 0.0], P])]).convex_hull.buffer(a["clear"], 16)
    out = []
    for g in (drop, slide):
        out.append(prism_y(_poly(np.asarray(g.exterior.coords)[:-1]), -CHEEK_V0, CHEEK_V0))
    if a.get("eye_channel", True):
        out.append(eye_channel(fam, a, s=s, top=top))
    return union(out)


def eye_channel(fam, a=None, s=None, top=12.0):
    """Trial 2 (G-ASM body): the EYE's drop channel at the same u offset s as the arm (the G-ASM path drops the whole leg at s, then
    slides -s). Eye outline + paddle (leg frame, dw_f) swept vertically at u offset s, grown by 'clear'; |v| <= CHEEK_V0."""
    from shapely.geometry import MultiPoint
    a = dict(ARM, **(a or {}))
    s = a["s"] if s is None else s
    eye = np.asarray(eye_outline(fam)[0])
    pad = np.array([(-PAD_HALF, 0.0), (PAD_HALF, 0.0), (PAD_HALF, Z_OS + 0.30), (-PAD_HALF, Z_OS + 0.30)])
    Pp = np.vstack([eye, pad]) + np.array([s, a["dw_f"]])
    g = MultiPoint([tuple(x) for x in np.vstack([Pp, Pp + [0.0, top]])]).convex_hull.buffer(a["clear"], 16)
    return prism_y(_poly(np.asarray(g.exterior.coords)[:-1]), -CHEEK_V0, CHEEK_V0)


# ---- body: E3 fallbacks 1/2 (FINAL-D cont.): forward TONGUE climb stop on a restored corridor floor (+ PBW or the aft land)
TONGUE = dict(r_root=1.0, r_a=3.4, r_b=4.4, w_b=0.0, t=0.75, floor_v=0.80, th=CLIMB["body"], dw=0.25, off=0.0)   # C31b: th = body climb (was 7.0)
# leg frame: flat bottom face w_b (normal -w; the tongue spans the pivot height 0..0.75 so the floor is the lower front axle), r_root..r_b, |v| <= LUG_W/2; the floor carries the
# contact over r_a..r_b; floor = the half-space under the tongue bottom in the H-nominal hanging pose (dw 0.25) at th = CLIMB body (C31 7.00, C31b 10.00), |v| <=
# floor_v, clipped to the un-cut envelope (the front axle between the inner tyres); off > 0 lowers it (controls).


def tongue_piece(t=None, hv=LUG_W / 2):
    t = dict(TONGUE, **(t or {}))
    return box(t["r_root"], t["r_b"], -hv, hv, t["w_b"], t["w_b"] + t["t"])


def tongue_floor(fam, t=None):
    t = dict(TONGUE, **(t or {}))
    big = 12.0
    fl = box(t["r_a"], t["r_a"] + big, -t["floor_v"], t["floor_v"], t["w_b"] - big, t["w_b"] - t["off"])
    return rot_leg(fl.translate((0, 0, t["dw"])), t["th"]) ^ envelope(fam)


ALAND = dict(phi=-44.0, r_a=2.4, r_b=2.9, t=0.45, theta0=-6.5, psi_t=-56.076, depth=30.0)   # run5gear scan3 (gap 0.2689, th_H [-13.25, -9.87])


def drop_channel(fam, polys, s, dw_f=0.125, clear=0.06, top=12.0, hv=CHEEK_V0):
    """E3 body fallbacks: the leg pieces' (leg-frame (u, w) polygons) vertical drop at the u offset s from the final height up, plus
    the slide s -> 0 at the final height, each grown by 'clear'; |v| <= hv. One convex hull per piece (no hull across pieces)."""
    from shapely.geometry import MultiPoint
    out = []
    for P in polys:
        P = np.asarray(P, float) + np.array([0.0, dw_f])
        for pts in (np.vstack([P + [s, 0.0], P + [s, top]]), np.vstack([P + [s, 0.0], P])):
            g = MultiPoint([tuple(x) for x in pts]).convex_hull.buffer(clear, 16)
            out.append(prism_y(_poly(np.asarray(g.exterior.coords)[:-1]), -hv, hv))
    return union(out)


BASE_CH = dict(s=0.40, clear=0.06)                          # FINAL-F F2(1): drop_channel(body, [eye, paddle], s 0.40, clear 0.06)


def base_channel(fam, s=None, clear=None, hv=CHEEK_V0, w_max=None, fwd=None):
    """FINAL-F F2(1) body base channel: the eye + paddle vertical drop at u offset s and the slide s -> 0 (clear 0.06), |v| <= hv.
    Control options (G-HID-base): hv 1.00 (widened); w_max 2.30 (stopped at w 2.30: a skin left); fwd = (u1, hv) a box run
    forward to u1 at |v| <= hv over the channel's w span (0.30 forward of COR_START at |v| <= 1.70)."""
    s = BASE_CH["s"] if s is None else s
    clear = BASE_CH["clear"] if clear is None else clear
    ch = drop_channel(fam, fb_leg_polys(fam, {}), s, clear=clear, hv=hv)
    if w_max is not None:
        ch = ch ^ box(-20.0, 20.0, -5.0, 5.0, -20.0, w_max)
    if fwd is not None:
        ch = union([ch, box(1.50, fwd[0], -fwd[1], fwd[1], 1.20, 2.41)])
    return ch


def fb_leg_polys(fam, ss):
    """Leg-frame (u, w) outlines that pass |v| <= CHEEK_V0 on the drop: eye, paddle, tongue (and the aft-land bar)."""
    eye = np.asarray(eye_outline(fam)[0])
    pad = np.array([(-PAD_HALF, 0.0), (PAD_HALF, 0.0), (PAD_HALF, Z_OS + 0.30), (-PAD_HALF, Z_OS + 0.30)])
    out = [eye, pad]
    if ss.get("tongue") is not None:
        t = dict(TONGUE, **ss["tongue"])
        out.append(np.array([(t["r_root"], t["w_b"]), (t["r_b"], t["w_b"]), (t["r_b"], t["w_b"] + t["t"]),
                             (t["r_root"], t["w_b"] + t["t"])]))
    if ss.get("aland") is not None:
        out.append(aland_bar(ss["aland"]))
    return out


def aland_bar(a=None):
    """Leg heel bar of the builder's scan3 aft land (c31stops.heel_bar): lower face = the radial line phi through the H-nominal pin
    (0, -0.25), r 0..r_b + 0.05, thickness t toward +psi."""
    a = dict(ALAND, **(a or {}))
    p0 = np.array([0.0, -0.25])
    p = math.radians(a["phi"])
    d, n = np.array([math.sin(p), math.cos(p)]), np.array([math.cos(p), -math.sin(p)])
    b = p0 + d * (a["r_b"] + 0.05)
    return np.array([p0, b, b + n * a["t"], p0 + n * a["t"]])


def aland_wall(fam, a=None):
    a = dict(ALAND, **(a or {}))
    sec = _sector(a["r_a"], a["r_b"], a["psi_t"] - a["depth"], a["psi_t"])
    return prism_y(sec, -CHEEK_V0, CHEEK_V0) ^ envelope(fam)


def aland_pocket(fam, a=None):
    from shapely.geometry import Polygon as _P
    pg = np.asarray(_P(aland_bar(a)).buffer(VOID_G, 16).exterior.coords)[:-1]
    pc = prism_y(_poly(pg), -CHEEK_V0, CHEEK_V0)
    return union([sweep(pc, SWEEP_LO, CLIMB[fam] + VIRTUAL, dw=d) for d in DW[fam]])


def default_stopset(fam):
    if fam == "wing":
        return {"pbw": {}, "xbar": {}, "stub": {}}
    # FINAL-F F2(2): FB1 (PBW level + forward tongue climb, off 0.005); FINAL-G G3: restored floor |v| <= 1.56 (spans the corridor,
    # merges with the front-axle stubs |v| 1.55-2.27 -> one connected body; the tongue stays |v| <= LUG_W / 2 = 0.64)
    return {"pbw": {}, "tongue": {"off": 0.005, "floor_v": 1.56}}


# FINAL-D E6 "commit": a family's stop set goes into the shipped gear only after every E4 gate passed and every control failed.
# wing: build/run8stop c31gstop_wing_leaf_hida_asm_c4_t3l_t1_print.log (all PASS, 19 controls OK).
# body (FINAL-F FB1 + FINAL-G floor_v 1.56, FINAL-G1 G1-4): build/run13fbG c31gstop_body_all.log (all PASS, controls FAIL) +
#   c31ghidb_render*.log; build/run15g1 c31ghidb_render_g1.log (G-HID-base-px PASS on the G1 basis, S2c per truck 17; S2c-c 29,
#   S2c-c1 L 29 / union 47 -> NEGATIVE CONTROL OK).
COMMITTED_STOPS = {"wing": True, "body": True}


def final_stopset(fam):
    return default_stopset(fam) if COMMITTED_STOPS[fam] else None


def stop_parts(fam, ss, u_p=None):
    """E2 stop solids for truck31: {'level', 'climb', 'stub', 'floor'} added after the void cut; 'cut' before, 'cut_after' after."""
    out = {"cut": [], "cut_after": []}
    if "pbw" in ss and ss["pbw"] is not None:
        out["level"] = pbw_solid(fam, **ss["pbw"])
    if "xbar" in ss and ss["xbar"] is not None:
        out["climb"] = xbar_solid(fam, **ss["xbar"])
    if "stub" in ss and ss["stub"] is not None:
        out["stub"] = xbar_solid(fam, side=-1, **ss["stub"])
    if ss.get("tongue") is not None and ss["tongue"].get("floor", True):      # floor False: G-C4-3D control (3)
        out["floor"] = tongue_floor(fam, ss["tongue"])
    if ss.get("aland") is not None:
        out["cut"].append(aland_pocket(fam, ss["aland"]))
        if ss["aland"].get("wall", True):                                        # wall False: G-T3L control (d)
            out["level"] = aland_wall(fam, ss["aland"])
    if ss.get("channel") is not None:
        ch = ss["channel"]
        out["slot_solid"] = drop_channel(fam, fb_leg_polys(fam, ss), ch.get("s", 0.40), clear=ch.get("clear", 0.06))
        out["cut_after"].append(out["slot_solid"])
    if "arm" in ss and ss["arm"] is not None:
        a = ss["arm"]
        out["cut"].append(arm_pocket(fam, a))
        lvl, clm = arm_walls(fam, a)
        out["level"], out["climb"] = lvl, clm
        if a.get("slot", True):
            out["slot_solid"] = arm_slot(fam, a)
            out["cut_after"].append(out["slot_solid"])
    return out


def leg_stop_parts(fam, ss):
    out = []
    if fam == "body" and ss.get("arm") is not None:
        out.append(arm_piece(ss["arm"]))
    if fam == "body" and ss.get("tongue") is not None:
        out.append(tongue_piece(ss["tongue"]))
    if fam == "body" and ss.get("aland") is not None:
        out.append(prism_y(_poly(aland_bar(ss["aland"])), -LUG_W / 2, LUG_W / 2))
    return out


# C31c: fixed-leg furniture. Keep the complete piston, swept fork, lands,
# locating shoulder and key. Like the lug, each stay starts on the bed.
def main_stays(fam, hv, z_sh, torque_link):
    wing = fam == "wing"
    a, b = (6.05, 10.95) if wing else (5.84, 9.13)
    knee = (-2.92, (a + b) / 2)
    parts = [cyl_z(1.94, 0, 0, z - .46, z + .46, Q) for z in (a, b)]
    if torque_link:
        for z in (a, b):
            parts.append(M.batch_hull([_cyl_y(TL_W / 2, -1.34, z, -hv, 2 * TL_T - hv, 32),
                                       _cyl_y(TL_W / 2, *knee, -hv, 2 * TL_T - hv, 32)]))
        parts.append(_cyl_y(.56, *knee, -hv, 1.02, 40))
    if wing:
        # Drag stay to the aft edge of the mounting block, not a floating rib.
        parts.append(M.batch_hull([_cyl_y(.48, -1.03, 13.15, -hv, .39, 32),
                                   _cyl_y(.48, -2.94, z_sh + .13, -hv, .39, 32)]))
    return parts


def nose_stays():
    # Upright build: flared feet under the bands. The two arms splay
    # around the barrel, staying inside the Z3 exposed limit in both axes.
    parts = []
    for z in (7.10, 12.35):
        parts.extend([M.batch_hull([cyl_z(1.10, 0, 0, z - .71, z - .70, Q),
                                    cyl_z(1.68, 0, 0, z, z + .01, Q)]),
                      cyl_z(1.68, 0, 0, z, z + .83, Q)])
    for side in (-1, 1):
        knee = cyl_z(.47, -1.23, side * 1.23, 9.72, 10.30, 32)
        for z in (7.22, 12.40):
            root = cyl_z(.47, -.74, side * .74, z, z + .54, 32)
            parts.append(M.batch_hull([root, knee]))
    return parts


# ------------------------------------------------------------------ LEG31 (Z5)
def leg31(g, *, eye_od=EYE_OD, kappa=KAPPA_W, v=None, oleo=OLEO_MAIN, z_trans=Z_TRANS, leaf="solid", truck=None,
          one_road=False, trim=True, waist=0.0, bore_oval=0.0, torque_link=True, leaf_drop=0.0, stopset=None):
    """Main leg, unit frame (pin datum at the origin). Prints side-down (LEG_T)."""
    u = unit_info(g)
    fam = u["fam"]
    H = u["H"] if v is None else u["SEAT"] - (TABLE_Z + AH - v)
    hv = LUG_W / 2
    lo_r, up_r = oleo[0] / 2 - waist / 2, oleo[1] / 2
    eye, bore, cw = eye_outline(fam, od=eye_od, kappa=kappa)
    parts = [prism_y(_poly(eye), -hv, hv)]
    parts.append(paddle_pieces())
    lp = leg_stop_parts(fam, stopset) if stopset else []
    parts += lp
    z_sh = H - G.SHOULDER_H
    parts.append(M.batch_hull([box(-PAD_HALF, PAD_HALF, -hv, hv, Z_OS - 0.01, Z_OS),
                               cyl_z(lo_r, 0, 0, Z_OS + 0.30, Z_OS + 0.31, Q)]))
    parts.append(cyl_z(lo_r, 0, 0, Z_OS, z_trans + 0.01, Q))
    parts.append(cyl_z(up_r, 0, 0, z_trans, z_sh + 0.01, Q))
    parts.extend(main_stays(fam, hv, z_sh, torque_link))
    door, dz0, dw0 = None, None, None
    if fam == "wing" and leaf != "none":
        t = truck if truck is not None else truck31(fam)[0]
        dz0 = leaf_floor(t, fam)
        if leaf == "solid":
            dw0 = dz0 - leaf_drop                    # leaf_drop > 0: FINAL-E F2 threshold control (floor at dz0 - 0.10)
        elif leaf == "unslotted":                    # control: unslotted leaf run down into the swept beam (beam top - 0.20 at
            #                                          the pivot); the C30 'down to the piston start' leaf (Z_OS) clears the
            #                                          C31 truck by 0.264 and no longer collides (deviation D-C31-gt2-1)
            dw0 = (AH + AR - h_p(fam)) - 0.20
        # Retain the swept column and sill, but rake the forward edge up
        # to a broad upper panel with a clipped leading corner.
        top = z_sh - 0.4 * K
        door = prism_y(_poly([(0., dw0), (2.18, dw0), (2.84, dw0 + 1.14),
                              (3.16, 10.70), (LEAF_U, 11.65), (LEAF_U, top - 1.84),
                              (3.32, top), (0., top)]), -hv, -hv + LEAF_T)
        parts.append(door)
    parts.append(box(-G.SHOULDER[0], G.SHOULDER[0], -G.SHOULDER[1], G.SHOULDER[1], z_sh, H))
    parts.append(box(-G.KEY_M[0], G.KEY_M[0], -G.KEY_M[1], G.KEY_M[1], H - G.KEY_BELOW, H + u["Eabs"]))
    leg = union(parts)
    b = np.asarray(bore)
    if bore_oval:                                    # control: bore oval +bore_oval in u
        b = b * np.array([1.0 + bore_oval / (BORE_D if fam == "body" else SLOT_WH[0]), 1.0]) + np.array([0, cw * 0])
    leg = leg - prism_y(_poly(b), -hv - 0.1, hv + 0.1)
    if one_road:                                     # control: one-road eye (wall 0.45 around the lower half of the bore)
        from shapely.geometry import Polygon as _P
        cut = _P(np.asarray(eye)).buffer(0.30, 32).difference(_P(np.asarray(b)).buffer(0.45, 64))
        cut = cut.intersection(_P([(-5, -5), (5, -5), (5, cw), (-5, cw)]))
        for pg in (cut.geoms if hasattr(cut, "geoms") else [cut]):
            leg = leg - prism_y(_poly(np.asarray(pg.exterior.coords)[:-1]), -hv - 0.1, hv + 0.1)
    if trim:
        leg = leg - box(-10, 10, -10, -hv, -10, 60)
    e = np.asarray(eye)
    info = dict(fam=fam, eye_od=eye_od, bore=(BORE_D if fam == "body" else list(SLOT_WH)), kappa=(kappa if fam == "wing" else None),
                eye_centre_w=round(cw, 4), eye_bottom_w=round(float(e[:, 1].min()), 4),
                oleo=(round(2 * lo_r, 4), oleo[1]), z_os=Z_OS, z_trans=z_trans, z_sh=round(z_sh, 4), H=round(H, 4),
                key_top=round(H + u["Eabs"], 4), leaf=(leaf if door is not None else None),
                leaf_floor=None if dz0 is None else round(dz0, 4), leaf_t=LEAF_T if door is not None else None,
                door_w0=None if dw0 is None else round(dw0, 4),
                lug=LUG_W, leg_stops=(sorted(stopset) if stopset else None), torque_link=torque_link)
    return leg, info


_LZ = {}


def leaf_floor(truck, fam, step=0.5):
    """Lowest w' at which the wing leaf column clears the truck at every angle 0..climb+2 and every dw (+ G7_CLEAR)."""
    return max(leaf_zmax(truck, fam, step) + G.G7_CLEAR, Z_OS + 0.30)


def leaf_zmax(truck, fam, step=0.5):
    """Highest truck w' inside the G7-expanded leaf column over the full sweep SWEEP_LO..climb+VIRTUAL and every dw."""
    key = (id(truck), round(truck.volume(), 6), fam, step)
    if key in _LZ:
        return _LZ[key]
    hv = LUG_W / 2
    col = box(-G.G7_CLEAR, LEAF_U + G.G7_CLEAR, -hv - G.G7_CLEAR, -hv + LEAF_T + G.G7_CLEAR, Z_OS, 40.0)
    zmax = -1e9
    th0, th1 = SWEEP_LO, CLIMB[fam] + VIRTUAL               # full sweep incl. the nose-down range (was 0..climb + 2)
    n = int(math.ceil((th1 - th0) / step))
    for dw in DW[fam]:
        for i in range(n + 1):
            t = rot(truck, th0 + (th1 - th0) * i / n).translate((0, 0, -dw))   # leg up by dw == truck down by dw
            x = t ^ col
            if not x.is_empty():
                zmax = max(zmax, x.bounding_box()[5])
    _LZ[key] = zmax
    return zmax


# ------------------------------------------------------------------ NOSE31 (Z3)
def nose31(track=NOSE_TRACK, shoulder=NOSE_SH, recessed=True, foot=0.0, oleo=OLEO_NOSE, oleo_chamfer=0.0):
    """Fixed nose gear in the unit frame at the axle. Shoulder (KEY_M + 0.40) + 45 deg chamfer sit ABOVE the seat
    (recessed in the skin); only the upper oleo is exposed below the seat. Returns (m, tyres, info)."""
    u = unit_info("Gear_Nose")
    lo_r, up_r = oleo[0] / 2, oleo[1] / 2
    H = u["SEAT"] - u["Z0"]
    dual = track / 2
    wt = -AH
    tyres, cores = [], []
    for sv in (-1, 1):
        c = sv * dual
        v0, v1 = c - TW / 2, c + TW / 2
        t = wheel_blank(0, 0, v0, v1, nose=True)
        vo = v1 if sv > 0 else v0
        rec = hub_recess(0, 0, vo, sv, nose=True)
        tyres.append(t - rec)
        cores.append(_cyl_y(HUB_R, 0, 0, v0 - .01, v1 + .01, 64) - rec)
    tyres = union(tyres) - box(-10, 10, -10, 10, wt - 5, wt)
    axle = _cyl_y(AR, 0, 0, -dual, dual, Q)
    sx, sy = shoulder
    c0 = NOSE_CHAMFER0
    if recessed:
        z_c0 = H                                     # chamfer starts at the seat (>= 0.05 above the skin over the footprint)
        z_sb = z_c0 + (sx - c0)                      # 45 deg on the u faces
        z_st = z_sb + G.SHOULDER_H                   # bearing face (pocket roof)
        z_up_top = z_c0
    else:                                            # control: the C30 collar under the seat (unrecessed)
        z_st = H
        z_sb = H - G.SHOULDER_H
        z_c0 = z_sb - (sx - c0)
        z_up_top = z_c0
    z_split = 0.40 * z_up_top
    w_ol = -AR if foot <= 0 else wt                  # oleo flush at the axle bottom; control: run down to the table (white foot)
    ch = oleo_chamfer if foot <= 0 else 0.0          # FINAL-H H5 T3 fallback (1): 45 deg chamfer ch x ch on the oleo-floor edge
    lo_oleo = cyl_z(lo_r, 0, 0, w_ol, z_split + .01, Q) if ch <= 0 else \
        union([cyl_z(lo_r, 0, 0, w_ol + ch, z_split + .01, Q),
               M.batch_hull([cyl_z(lo_r - ch, 0, 0, w_ol, w_ol + 0.001, Q), cyl_z(lo_r, 0, 0, w_ol + ch - 0.001, w_ol + ch, Q)])])
    leg = [lo_oleo, cyl_z(up_r, 0, 0, z_split, z_up_top + 0.4, Q),
           M.batch_hull([box(-c0, c0, -c0, c0, z_c0, z_c0 + .01), box(-sx, sx, -sy, sy, z_sb, z_sb + .01)]),
           box(-sx, sx, -sy, sy, z_sb, z_st),
           box(-G.KEY_M[0], G.KEY_M[0], -G.KEY_M[1], G.KEY_M[1], z_st - G.KEY_BELOW, z_st + u["Eabs"])]
    if foot > 0:
        leg.append(cyl_z(foot / 2 + lo_r, 0, 0, wt, wt + 0.30, Q))
    m = union([tyres, axle] + leg + nose_stays())
    tyre_m = tyres - union(cores)
    info = dict(track=round(track, 4), dual=round(dual, 4), oleo=list(oleo), H=round(H, 4), seat_rel=round(H, 4),
                chamfer_w=round(z_c0, 4), shoulder_bottom_w=round(z_sb, 4), bearing_w=round(z_st, 4),
                shoulder=[round(sx, 4), round(sy, 4)], key_m=[round(G.KEY_M[0], 4), round(G.KEY_M[1], 4)],
                recessed=recessed, table_w=round(wt, 4), oleo_floor_w=round(w_ol, 4), foot=foot, oleo_chamfer=ch)
    return m, tyre_m, info


# ------------------------------------------------------------------ airframe sockets
def socket_cut(g, nose_info=None):
    """Aircraft-frame socket void (C31 pivot station / recessed nose), the C29 void to refill (x S, at the ORIGINAL station)
    and the refill solid; key + 0.22/side absolute as C30."""
    u = unit_info(g)
    kx, ky = G.KEY_M
    F = G.KEY_FIT
    if u["fam"] == "nose":
        ni = nose_info if nose_info is not None else nose31()[2]
        sx, sy = ni["shoulder"]
        z_c0, z_sb, z_st = ni["chamfer_w"], ni["shoulder_bottom_w"], ni["bearing_w"]
        c0 = NOSE_CHAMFER0
        up_r = OLEO_NOSE[1] / 2
        if NOSE_POCKET == "conformal":     # pre-D07 pocket (control): collar/chamfer-conformal = an undercut, not insertable
            parts = [cyl_z(up_r + F, 0, 0, u["H"] - 4.5 * S, z_c0 + 0.5, Q),
                     M.batch_hull([box(-c0 - F, c0 + F, -c0 - F, c0 + F, z_c0 - F, z_c0 - F + .01),
                                   box(-sx - F, sx + F, -sy - F, sy + F, z_sb - F, z_sb - F + .01)]),
                     box(-sx - F, sx + F, -sy - F, sy + F, z_sb - F, z_st),
                     box(-kx - F, kx + F, -ky - F, ky + F, z_st - G.KEY_BELOW - 0.5, z_st + u["Dabs"])]
        else:                              # D07 G-HOSTFIT: the conformal pocket's mouth (chamfer foot c0 + F) is narrower than
            # the shoulder (sx + F), so the leg cannot enter from below. Insertable pocket = the conformal void swept straight
            # down: the shoulder footprint (+F) from below the skin to the bearing face, plus the key (every other piece lies
            # inside that footprint: up_r + F 1.245 (J-12a; A11 1.47), c0 + F 1.095 (corner 1.55), key 2.49 x 2.34 < 2.89 x 2.74).
            parts = [box(-sx - F, sx + F, -sy - F, sy + F, u["H"] - 4.5 * S, z_st),
                     box(-kx - F, kx + F, -ky - F, ky + F, z_st - G.KEY_BELOW - 0.5, z_st + u["Dabs"])]
        void = to_aircraft(union(parts), u["X"], u["Y"], u["Z0"], u["o"])
        X0 = u["X"]
    else:
        hv = LUG_W / 2
        key_v = box(-kx - F, kx + F, -hv - F, ky + F, u["H"] - G.KEY_BELOW - 0.5, u["H"] + u["Dabs"])
        sh = box(-G.SHOULDER[0] - F, G.SHOULDER[0] + F, -hv - F, G.SHOULDER[1] + F, u["H"] - 4.5 * S, u["H"])
        void = to_aircraft(union([key_v, sh]), u["X"], u["Y"], u["Z0"], u["o"])
        X0 = u["X_mid"]
    sx, sy, sd = 1.25 * S, 1.18 * S, u["Dabs"]
    old = union([box(X0 - sx, X0 + sx, u["Y"] - sy, u["Y"] + sy, u["SEAT"] - 4.5 * S, u["SEAT"] + sd),
                 box(X0 - 1.8 * S, X0 + 1.8 * S, u["Y"] - 1.44 * S, u["Y"] + 1.44 * S, u["SEAT"] - 4.5 * S, u["SEAT"])])
    refill = box(X0 - sx, X0 + sx, u["Y"] - sy, u["Y"] + sy, u["SEAT"], u["SEAT"] + sd)
    return void, old, refill


# ------------------------------------------------------------------ print aid (FINAL-F FF5 c, C31 frames)
def gear_aid(kind, info, body, axle_enf=None):
    """[(name, manifold, subtype)] in the UNIT frame: truck = enforcer under the keel floor (centred on mid-tandem) and under
    the brake-pack floor; nose = under the oleo floor. Blocker = bbox minus the enforcer columns."""
    wt = info["table_w"]
    big = 30.0
    if kind == "truck":
        wf, fh, u0 = info["keel_floor_w"], info["keel_floor_half"], info["keel_floor_u0"]
        enf = box(u0 - fh, u0 + fh, -BHW, BHW, wt, wf + G.AID_OVERLAP)
        if info.get("brake_full", True):
            ua = -A - U_P
            dz = AH - KEEL
            half = math.sqrt(max(BRAKE_R ** 2 - dz ** 2, 0.0))
            enf = enf + box(ua - half, ua + half, -BRAKE_V, BRAKE_V, wt, wf + G.AID_OVERLAP)
        colm = enf_column(enf, wt, wf)
        if axle_enf:                           # FINAL-G G4 Z10-AX fallback (2): enforcer under the axle bar / stubs only
            wa = float(info["axle_w"]) - AR    # stub bottom (unit w)
            ae = union([box(ua - axle_enf["du"], ua + axle_enf["du"], sg * axle_enf["v0"] if sg > 0 else -axle_enf["v1"],
                            sg * axle_enf["v1"] if sg > 0 else -axle_enf["v0"], wt, wa + G.AID_OVERLAP)
                        for ua in info["axles_u"][:axle_enf.get("n_axles", 2)] for sg in (1, -1)])
            enf = enf + ae
            colm = colm + enf_column(ae, wt, wa)
    else:
        wf, r = info["oleo_floor_w"], info["oleo"][0] / 2
        enf = cyl_z(r, 0, 0, wt, wf + G.AID_OVERLAP, Q)
        colm = cyl_z(r + G.AID_BLOCK_GAP, 0, 0, wt - 2, wf + max(G.AID_OVERLAP, 0.0) + 0.02, Q)
    bb = body.bounding_box()
    blk = box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, wt - 0.5, bb[5] + 1) - colm
    return [("aid_enf", enf, "support_enforcer"), ("aid_blk", blk, "support_blocker")]


def enf_column(enf, wt, wf):
    """Enforcer footprint grown by AID_BLOCK_GAP (2-D offset via an xy-scaled Minkowski box sum approximation)."""
    g = G.AID_BLOCK_GAP
    pieces = [enf.translate((du, dv, 0)) for du in (-g, g) for dv in (-g, g)]
    col = union(pieces)
    lo, hi = wt - 2, wf + max(G.AID_OVERLAP, 0.0) + 0.02
    bb = col.bounding_box()
    return col.scale((1, 1, (hi - lo) / (bb[5] - bb[2]))).translate((0, 0, lo - bb[2] * (hi - lo) / (bb[5] - bb[2])))


# ------------------------------------------------------------------ CAD lever (G-T1 design check; the deposited gate is c31gates)
def mass_props(m, rho=1.24e-3):
    import trimesh
    v, f = G.mesh_arrays(m)
    t = trimesh.Trimesh(v, f, process=False)
    return float(t.volume) * rho, np.asarray(t.center_mass, float)


def lever(m_g, cg, pin_len=PIN_LEN, ranges=((0.0, 53.0), (15.0, 68.0), (0.0, 22.0)), step=0.25, pin=True):
    """L = min over the world range of e cos th + w sin th, CG in the unit frame (pivot origin), pin mass at the pivot."""
    pm = PIN_MASS[pin_len] if pin else 0.0
    mt = m_g + pm
    e = -cg[0] * m_g / mt
    w = cg[2] * m_g / mt
    out = {}
    for a0, a1 in ranges:
        n = int(round((a1 - a0) / step))
        out[f"{a0:g}-{a1:g}"] = min(e * math.cos(math.radians(a0 + (a1 - a0) * i / n)) +
                                     w * math.sin(math.radians(a0 + (a1 - a0) * i / n)) for i in range(n + 1))
    return dict(m=round(mt, 4), e=round(e, 4), w=round(w, 4), L={k: round(v, 4) for k, v in out.items()})
