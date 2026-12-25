"""C31 Z13 PJ-T31 (R20) digital slice: the staged truck proof on ONE mono-white plate, P5 recipe and orientation.

usage: c31pjt.py OUT [geom] [slice] | OUT ctl   (default: geom slice)
  ctl = the Z6 deposited-lever CONTROL plate (OUT/pjtctl): run9 balanced truck30 x1.25 (wing, body; K 1.25, own unit frame) and
        the design wing truck with the brake pack omitted (brake_full False), same per-object truck recipe and process.
Gear (Z13, P5 per-object recipe of c31p5 = FINAL-H1, trucks upright, legs side-down, all white):
  design wing truck31 + wing leg31; design body truck31 + body leg31; the u-0 unshaped control truck (C30-centred: u_p 0, no cups,
  no MS3, no brake fill) on a third wing leg; the kappa -1.00 long wing leg (spare, R7-K); NO ladder truck.
Jig (builder interpretation of Z13 / R20, deviation D-C31-PJT-1):
  J1 deck jig, printed deck-top-down: the KIT socket void (c31geo.socket_cut, +0.22/side) for the wing and the body leg at the
     true W-B spacing 19.21 (pivot stations, both left-hand, in one line y = 0); nose prop knife-edge (0.50 land, 25 deg flanks)
     at the N-B line height (the table plane) 13.0 forward of the wing pivot = the 0 deg bearing face with the trucks (T2 = hand
     lift from it, T5); aft frame = the T3 face (stand nose-up 90 deg on it); peg holes for J3 at two T5 statics stations
     (pitch 0 and the +5 deg reference surface).
  J2 15 deg stand: fore post seat conformal to the prop tip, aft post conformal to the aft-frame bar, J1 nose-up 15 deg, trucks
     hanging free over the full travel (>= 2.0 to the stand and the table) = the 15 deg bearing face (T1).
  J3 coin ring (T5 cradle): inner O27.4 for 145 +- 5 g of weighed coins (nominal stack 40); pegs O1.6 into J1.
  card: angle card, sector r 18-32 from -10 to 75 deg, ticks every 5 deg, long ticks + numerals at -3 / 0 / 10 / 15 / 53 / 68 (C31b: body stop 7 -> 10).
Gates (each with a negative control that must FAIL): PJT-BODY (one body per object), PJT-FIT (kit socket fit), JC-T5 / JC-T1 /
JC-T3 (truck clearance in every pose over the full travel), T3-CG (stands on the aft face), T5-STAT (body reaction 1.41 N at
145 g, prop load > 0, pitch 0 and +5), PJT-CAPS (<= 0:56:00 / 8.45 g / 0 changes, FINAL-J).
"""
import c31p5 as P            # noqa: I001  first: sets C30_AID_OVERLAP before c30geo is imported; the P5 recipe
import hashlib
import json
import math
import sys

import numpy as np
import trimesh

import c30geo as G
import c30slice_lib as L
import c31geo as C

OUT = P.OUT
STAGES = [s for s in P.STAGES if s in ("geom", "slice", "ctl")] or ["geom", "slice"]
WG, BG = "Gear_L_Wing", "Gear_L_Body"
UW, UB = C.unit_info(WG), C.unit_info(BG)
O = UW["o"]
assert UB["o"] == O
GN = 9.81e-3                                     # N per g
RHO = 1.24e-3                                    # g / mm3 (PLA)
J = dict(floor=0.85, deck_t=1.6, half_w=7.5, boss_u=4.30, boss_v=(-1.44, 3.49), prop_dx=-13.0, prop_t=2.0, prop_land=0.50,
         prop_half=25.0, aft_dx=16.5, aft_t=1.6, aft_leg=1.6, aft_z0=6.0, peg_r=14.2, hole_d=1.9, hole_h=1.2, fill=0.55)
RING = dict(r_in=13.7, wall=1.0, h=3.0, peg_d=1.6, peg_h=1.0, pad_r=1.3)
COINS_G, COINS_TOL, R_BODY, STACK = 145.0, 5.0, 1.41, (35.0, 40.0, 45.0)
STAND = dict(pitch=15.0, base_t=1.2, clear=2.0, fore_dx=2.5, seat=1.2, rail_y=(6.0, 7.5))
CARD = dict(r0=18.0, r1=32.0, a0=-10.0, a1=75.0, t=0.8, emb=0.32, tick_w=0.45, marks=(-3, 0, C.CLIMB["body"], 15, 53, 68), num_h=2.6,
            outer=(C.CLIMB["body"],) if C.CLIMB["body"] > 7.0 else (),   # C31b: body stop 7 -> 10; its numeral in the outer row (r0 + 7.0, long tick from r0 + 9.0)
                                        # so it does not run into the 15 numeral 5 deg away (D-C31b-PJT-1)
            num_da={C.CLIMB["body"]: -1.0} if C.CLIMB["body"] > 7.0 else {})   # D-C31b-PJT-2 v2: the 10 deg numeral -1 deg along its row (+1 fuses the 1 to the 15 tick)
CLEAR_J1, CLEAR_J2, CLEAR_T3, T3_MARGIN = 1.0, 2.0, 2.0, 2.0
JIG_SET = {"sparse_infill_density": "15%", "wall_loops": "2", "enable_support": "0", "brim_type": "no_brim",
           "layer_height": "0.16"}
# DISPUTE-FINAL-J D2/D3 measurement hooks (NOT ruled; default off): jig infill pattern / density, ctl-truck axle enforcer
_E = __import__("os").environ
if _E.get("C31_PJT_JIGPAT"):
    JIG_SET["sparse_infill_pattern"] = _E["C31_PJT_JIGPAT"]
if _E.get("C31_PJT_CARD_T"):                    # DISPUTE c31b-pjtroads measurement hook (NOT ruled; default off): card base t
    CARD["t"] = float(_E["C31_PJT_CARD_T"])
if _E.get("C31_PJT_JIGDENS"):
    JIG_SET["sparse_infill_density"] = _E["C31_PJT_JIGDENS"]
CTL_AXENF = (dict(zip(("du", "v0", "v1", "n_axles"), [float(x) for x in _E["C31_PJT_CTLAXENF"].split(",")[:3]]
                      + [int(_E["C31_PJT_CTLAXENF"].split(",")[3])])) if _E.get("C31_PJT_CTLAXENF") else None)
PROC = dict(P.PROC, enable_prime_tower="0")
CAPS = (56 * 60, 8.45, 0)                       # FINAL-J caps: PJ-T31 <= 0:56 / 8.45 g / 0 (was 1:15:00 / 15 / 0)
# FINAL-J J-1 T4 balanced control truck (start u* -0.30, v* +0.02; iterated on the packed slice, <= 3 re-slices)
T4_UP = float(__import__("os").environ.get("C31_T4_UP", "-0.32"))     # solved: re-slice 2 (run61j/pjt3) e 0.0003
T4_V = float(__import__("os").environ.get("C31_T4_V", "-0.007"))     # solved: re-slice 2 (run61j/pjt3) w -0.0001
# FINAL-J J-2 J1 aft-opening roof: two 45 deg corner chamfers (legs J1_ROOF x J1_ROOF) from the inner leg faces to the
# crossbar top, meeting at y 0 (5.90 = the inner half-width hw - aft_leg); control 2.0 (7.80 flat roof)
J1_ROOF = float(__import__("os").environ.get("C31_J1_ROOF", "5.90"))
TRAVEL = {"wing": (C.SWEEP_LO, C.CLIMB["wing"] + C.VIRTUAL), "body": (C.SWEEP_LO, C.CLIMB["body"] + C.VIRTUAL)}
FAILS = []


def gate(name, ok, msg):
    print(f"{name}: {msg} -> {'PASS' if ok else 'FAIL'}", flush=True)
    if not ok:
        FAILS.append(name)
    return ok


def control(name, failed, msg):
    print(f"{name}: {msg} -> {'FAIL' if failed else 'PASS'} -> {'NEGATIVE CONTROL OK' if failed else 'CONTROL DID NOT FAIL'}",
          flush=True)
    if not failed:
        FAILS.append(name)


def arr(m):
    v, f = G.mesh_arrays(m)
    return np.asarray(v, float), np.asarray(f)


def nbody(m):
    return len(m.decompose())


def vol(m):
    return float(m.volume())


def mprops(m, rho=RHO):
    v, f = arr(m)
    t = trimesh.Trimesh(v, f, process=False)
    return float(t.volume) * rho, np.asarray(t.center_mass, float)


# ------------------------------------------------------------------ gear
def gear_set():
    """{name: dict(fam, g, body, tyre, ti, leg, li)} in the UNIT frame."""
    out = {}
    for fam, g in (("wing", WG), ("body", BG)):
        body, tyre, ti, ss = P.truck_set(fam, "design")
        leg, li = P.design_leg(g)
        out[fam] = dict(fam=fam, g=g, body=body, tyre=tyre, ti=ti, leg=leg, li=li, ss=ss)
    # FINAL-J J-1: the T4 control is a BALANCED specimen, pivot at its own deposited CG (u*, v* solved on the packed slice)
    body, tyre, ti = C.truck31("wing", u_p=T4_UP, v=T4_V, cups=False, ms3=False, brake_full=False, keep_parts=True,
                               stopset=None)
    leg, li = C.leg31(WG, truck=body, stopset=None)
    out["ctl"] = dict(fam="wing", g=WG, body=body, tyre=tyre, ti=ti, leg=leg, li=li, ss=None, u_p=T4_UP, v=T4_V)
    kleg, kli = C.leg31(WG, kappa=-1.00, truck=out["wing"]["body"], stopset=C.final_stopset("wing"))
    out["kappa"] = dict(fam="wing", g=WG, leg=kleg, li=kli)
    return out


def to_jig(m, u):
    """UNIT frame -> jig frame (x aircraft, y = o v, z aircraft)."""
    return G.to_aircraft(m, u["X"], 0.0, u["Z0"], O)


def truck_pose(body, fam, th, u):
    """truck at pitch th (deg, nose-up +) on the pin, hanging play (truck DW_HANG lower), jig frame."""
    return to_jig(C.rot(body, th).translate((0, 0, -C.DW_HANG[fam])), u)


# ------------------------------------------------------------------ J1
def socket_void(g, fit=None):
    u = C.unit_info(g)
    if fit is not None:
        old = G.KEY_FIT
        G.KEY_FIT = fit
        try:
            v = C.socket_cut(g)[0]
        finally:
            G.KEY_FIT = old
    else:
        v = C.socket_cut(g)[0]
    return v.translate((0, -u["Y"], 0))


def _prism_x_yz(poly_yz, x0, x1):
    """prism along x of a (y, z) polygon (exact; c30geo.prism_x frame)."""
    return G.prism_x(poly_yz, x0, x1)


def j1_layout(x_c0, x_c5):
    xw, xb = UW["X"], UB["X"]
    top = math.ceil((max(UW["SEAT"] + UW["Dabs"], UB["SEAT"] + UB["Dabs"]) + J["floor"]) * 100) / 100
    x_p = xw + J["prop_dx"]
    x_a = x_c0 + J["aft_dx"]
    return dict(xw=xw, xb=xb, x_p=x_p, x_a=x_a, top=top, bot=top - J["deck_t"], x_c0=x_c0, x_c5=x_c5,
                deck_x=(x_p - J["prop_t"] / 2 - 1.0, x_a))


def j1(lay, prop_shift=0.0, boss_gap=0.0, fit=None, aft_z0=None, aft_shift=0.0, holes=True, roof=None):
    hw, top, bot = J["half_w"], lay["top"], lay["bot"]
    x_a = lay["x_a"] + aft_shift
    parts = [C.box(lay["deck_x"][0], x_a, -hw, hw, bot, top)]
    for u in (UW, UB):
        y0, y1 = sorted((O * J["boss_v"][0], O * J["boss_v"][1]))
        parts.append(C.box(u["X"] - J["boss_u"], u["X"] + J["boss_u"], y0, y1, u["SEAT"], bot - boss_gap))
    # prop: plate + knife wedge (25 deg flanks, 0.50 land) to the table plane
    xp = lay["x_p"] + prop_shift
    t2, l2 = J["prop_t"] / 2, J["prop_land"] / 2
    hk = (t2 - l2) / math.tan(math.radians(J["prop_half"]))
    poly = [(xp - l2, C.TABLE_Z), (xp + l2, C.TABLE_Z), (xp + t2, C.TABLE_Z + hk), (xp + t2, bot),
            (xp - t2, bot), (xp - t2, C.TABLE_Z + hk)]
    parts.append(G.prism_y(G.ccw(poly), -hw, hw))
    z0 = J["aft_z0"] if aft_z0 is None else aft_z0
    a0 = x_a - J["aft_t"]
    parts += [C.box(a0, x_a, hw - J["aft_leg"], hw, z0, bot), C.box(a0, x_a, -hw, -hw + J["aft_leg"], z0, bot),
              C.box(a0, x_a, -hw, hw, z0, z0 + J["aft_leg"])]
    roof = J1_ROOF if roof is None else roof
    if roof and roof > 0:
        yi, zt = hw - J["aft_leg"], z0 + J["aft_leg"]          # inner leg face 5.90, crossbar top 7.60
        for sg in (1, -1):                                     # (y, z) right triangles in the opening corners, x over the frame
            tri = [(sg * yi, zt), (sg * yi, zt + roof), (sg * (yi - roof), zt)]
            tri_yz = G.ccw([(y, z) for y, z in tri])
            parts.append(C.box(a0, x_a, -hw, hw, z0, bot) ^ _prism_x_yz(tri_yz, a0, x_a))
    m = C.union(parts)
    m = m - socket_void(WG, fit) - socket_void(BG, fit)
    if holes:
        hl = [G.cyl_z(J["hole_d"] / 2, xc + s * J["peg_r"], 0.0, top - J["hole_h"], top + 1, 48)
              for xc in (lay["x_c0"], lay["x_c5"]) for s in (-1, 1)]
        m = m - C.union(hl)
    return m


# ------------------------------------------------------------------ J3 / card
def ring(r=RING):
    ro = r["r_in"] + r["wall"]
    rc = r["r_in"] + r["wall"] / 2
    m = G.cyl_z(ro, 0, 0, 0, r["h"], 192) - G.cyl_z(r["r_in"], 0, 0, -1, r["h"] + 1, 192)
    for s in (-1, 1):
        m = m + G.cyl_z(r["pad_r"], s * rc, 0, 0, r["h"], 48) + G.cyl_z(r["peg_d"] / 2, s * rc, 0, -r["peg_h"], 0.01, 48)
    return m                                              # jig-use frame: bottom face z 0 on the deck, pegs below


def card(c=CARD):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    a = np.radians(np.linspace(c["a0"], c["a1"], 120))
    outer = np.column_stack([c["r1"] * np.cos(a), c["r1"] * np.sin(a)])
    inner = np.column_stack([c["r0"] * np.cos(a[::-1]), c["r0"] * np.sin(a[::-1])])
    base = G.CS([G.ccw(np.vstack([outer, inner]))]).extrude(c["t"])
    bar = G.CS([G.ccw([(0, -1.0), (c["r0"] + 0.5, -1.0), (c["r0"] + 0.5, 0.0), (0, 0.0)])]).extrude(c["t"])  # 0 deg datum
    parts = [base, bar]
    for d in range(int(c["a0"]), int(c["a1"]) + 1, 5):
        parts.append(_tick(d, c["r1"] - 3.0, c["r1"], c))
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    for d in c["marks"]:
        out = d in c.get("outer", ())
        parts.append(_tick(d, c["r0"] + (9.0 if out else 4.5), c["r1"], c))
        tp = TextPath((0, 0), f"{d:g}".replace("-", "\u2212"), size=c["num_h"], prop=fp)
        polys = [np.asarray(p, float) for p in tp.to_polygons() if len(p) >= 3]
        ar = [0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) for q in polys]
        if ar[int(np.argmax(np.abs(ar)))] < 0:          # glyph outers CW (TrueType): flip all so holes cancel (Positive rule)
            polys = [q[::-1] for q in polys]
        cs = G.CS(polys)
        bb = cs.bounds()
        cs = cs.translate((-(bb[0] + bb[2]) / 2, -(bb[1] + bb[3]) / 2))
        r = c["r0"] + (7.0 if out else 2.2)
        dn = d + c.get("num_da", {}).get(d, 0.0)
        cs = cs.rotate(dn - 90.0).translate((r * math.cos(math.radians(dn)), r * math.sin(math.radians(dn))))
        parts.append(cs.extrude(c["emb"]).translate((0, 0, c["t"] - 0.01)))
    return C.union(parts)


def _tick(d, r0, r1, c):
    a = math.radians(d)
    ca, sa = math.cos(a), math.sin(a)
    h = c["tick_w"] / 2
    pts = [(r0 * ca + h * sa, r0 * sa - h * ca), (r1 * ca + h * sa, r1 * sa - h * ca), (r1 * ca - h * sa, r1 * sa + h * ca),
           (r0 * ca - h * sa, r0 * sa + h * ca)]
    return G.CS([G.ccw(pts)]).extrude(c["emb"]).translate((0, 0, c["t"] - 0.01))


# ------------------------------------------------------------------ poses
def nose_up(m, deg, pivot):
    """rotate nose-up (forward = -x goes up) by deg about the y-parallel line through pivot (x, z)."""
    return m.translate((-pivot[0], 0, -pivot[1])).rotate((0, deg, 0)).translate((pivot[0], 0, pivot[1]))


def nose_up_pts(p, deg, pivot):
    a = math.radians(deg)
    dx, dz = p[:, 0] - pivot[0], p[:, 2] - pivot[1]
    q = p.copy()
    q[:, 0] = pivot[0] + dx * math.cos(a) + dz * math.sin(a)
    q[:, 2] = pivot[1] - dx * math.sin(a) + dz * math.cos(a)
    return q


def travel(fam, step=1.0):
    a0, a1 = TRAVEL[fam]
    n = int(math.ceil((a1 - a0) / step))
    return [a0 + (a1 - a0) * i / n for i in range(n + 1)]


def truck_hull_pts(gs, key):
    """convex-hull vertices of the truck (unit frame) - every pose check uses the hull (conservative)."""
    v, f = arr(gs[key]["body"])
    return trimesh.Trimesh(v, f, process=False).convex_hull.vertices


def posed_pts(hp, fam, th, u):
    """hull points: rot(th) about the pin (C.rot = rotate((0, -th, 0))), hanging play, then the jig frame."""
    a = math.radians(-th)
    x = hp[:, 0] * math.cos(a) + hp[:, 2] * math.sin(a)
    z = -hp[:, 0] * math.sin(a) + hp[:, 2] * math.cos(a) - C.DW_HANG[fam]
    return np.column_stack([u["X"] - x, O * hp[:, 1], u["Z0"] + z])


def min_dist(pts, mesh_m):
    v, f = arr(mesh_m)
    t = trimesh.Trimesh(v, f, process=False)
    d = trimesh.proximity.signed_distance(t, pts)          # + inside
    return float(-d.max())


def clear_j1(gs, jm, keys=("wing", "body", "ctl"), step=2.0, boolean=True):
    """min distance truck hull -> J1 and boolean overlap (actual truck) over the full travel."""
    res = {}
    for k in keys:
        fam = gs[k]["fam"]
        u = UW if fam == "wing" else UB
        hp = truck_hull_pts(gs, k)
        worst = (1e9, None)
        ov = 0.0
        for th in travel(fam, step):
            d = min_dist(posed_pts(hp, fam, th, u), jm)
            if d < worst[0]:
                worst = (d, th)
            if boolean:
                ov = max(ov, vol(truck_pose(gs[k]["body"], fam, th, u) ^ jm))
        res[k] = dict(min=round(worst[0], 4), th=worst[1], overlap=round(ov, 5))
    return res


# ------------------------------------------------------------------ statics
def statics(lay, gs, jm, x_c, pitch=0.0, coins=COINS_G, stack=STACK[1], fill=J["fill"]):
    """T5: jig on the prop tip + the body truck pin; the wing truck carries its own weight (pin floats in the slot).
    Reference surface nose-up by pitch: horizontal arms after rotation about the prop tip. Returns (R_body, R_prop) N."""
    tip = (lay["x_p"], C.TABLE_Z)
    items = []
    m, cg = mprops(jm)
    items.append((m * fill, cg))
    for k in ("wing", "body"):
        u = UW if gs[k]["fam"] == "wing" else UB
        m, cg = mprops(to_jig(gs[k]["leg"], u))
        items.append((m, cg))
    rm, _ = mprops(ring())
    items.append((rm * 0.6, np.array([x_c, 0.0, lay["top"] + RING["h"] / 2])))
    items.append((coins, np.array([x_c, 0.0, lay["top"] + stack / 2])))
    pin = np.array([[UB["X"], 0.0, UB["Z0"]]])
    xs = nose_up_pts(np.array([c for _, c in items]), pitch, tip)[:, 0] - tip[0]
    xb = nose_up_pts(pin, pitch, tip)[0, 0] - tip[0]
    W = sum(mm for mm, _ in items) * GN
    rb = sum(mm * x for (mm, _), x in zip(items, xs)) * GN / xb
    return rb, W - rb


def solve_xc(lay, gs, jm, pitch, stack=STACK[1]):
    """coin station so that R_body = 1.41 N at 145 g (two secant steps; the statics is linear in x_c)."""
    a, b = UB["X"] - 3.0, UB["X"]
    fa = statics(lay, gs, jm, a, pitch, stack=stack)[0] - R_BODY
    fb = statics(lay, gs, jm, b, pitch, stack=stack)[0] - R_BODY
    return b - fb * (b - a) / (fb - fa)


# ------------------------------------------------------------------ J2 (15 deg stand)
def stand(lay, gs, jm, clear=None):
    """J1 posed nose-up 15 deg about the prop tip, lifted so the lowest truck point over the full travel (hull, hanging play)
    is clear + base_t above the bed. Returns (J2, lift, J1 posed in the J2 frame, pose fn for points)."""
    clear = STAND["clear"] if clear is None else clear
    tip = (lay["x_p"], C.TABLE_Z)
    lo = 1e9
    for k in ("wing", "body", "ctl"):
        fam = gs[k]["fam"]
        u = UW if fam == "wing" else UB
        hp = truck_hull_pts(gs, k)
        for th in travel(fam, 1.0):
            lo = min(lo, nose_up_pts(posed_pts(hp, fam, th, u), STAND["pitch"], tip)[:, 2].min())
    lift = STAND["base_t"] + clear - lo

    def pose(m):
        return nose_up(m, STAND["pitch"], tip).translate((0, 0, lift))

    def pose_pts(p):
        q = nose_up_pts(p, STAND["pitch"], tip)
        q[:, 2] += lift
        return q
    jp = pose(jm)
    hw = J["half_w"]
    tz = C.TABLE_Z + lift
    fore = C.box(lay["x_p"] - STAND["fore_dx"], lay["x_p"] + STAND["fore_dx"], -hw, hw, 0, tz + STAND["seat"])
    a0 = lay["x_a"] - J["aft_t"]
    z0 = J["aft_z0"]
    cs = pose_pts(np.array([[a0, 0, z0], [lay["x_a"], 0, z0]]))
    aft = C.box(min(cs[:, 0]), max(cs[:, 0]), -hw, hw, 0, max(cs[:, 2]))
    ry0, ry1 = STAND["rail_y"]
    rails = [C.box(lay["x_p"] - STAND["fore_dx"], max(cs[:, 0]), y0, y1, 0, STAND["base_t"]) for y0, y1 in ((ry0, ry1), (-ry1, -ry0))]
    j2 = C.union([fore, aft] + rails) - jp
    return j2, lift, jp, pose, pose_pts


def clear_j2(gs, j2, pose, pose_pts, step=2.0, boolean=True):
    res = {}
    for k in ("wing", "body", "ctl"):
        fam = gs[k]["fam"]
        u = UW if fam == "wing" else UB
        hp = truck_hull_pts(gs, k)
        worst, zlo, ov = (1e9, None), 1e9, 0.0
        for th in travel(fam, step):
            p = pose_pts(posed_pts(hp, fam, th, u))
            zlo = min(zlo, p[:, 2].min())
            d = min_dist(p, j2)
            if d < worst[0]:
                worst = (d, th)
            if boolean:
                ov = max(ov, vol(pose(truck_pose(gs[k]["body"], fam, th, u)) ^ j2))
        res[k] = dict(min=round(worst[0], 4), th=worst[1], bed=round(zlo, 4), overlap=round(ov, 5))
    return res


# ------------------------------------------------------------------ T3
def t3(lay, gs, jm, x_a=None, aft_z0=None, fill=J["fill"]):
    x_a = lay["x_a"] if x_a is None else x_a
    z0 = J["aft_z0"] if aft_z0 is None else aft_z0
    xmax = {}
    for k in ("wing", "body", "ctl"):
        fam = gs[k]["fam"]
        u = UW if fam == "wing" else UB
        hp = truck_hull_pts(gs, k)
        xmax[k] = max(posed_pts(hp, fam, th, u)[:, 0].max() for th in travel(fam, 1.0))
    items = [(mprops(jm)[0] * fill, mprops(jm)[1])]
    for k in ("wing", "body"):
        u = UW if gs[k]["fam"] == "wing" else UB
        items.append(mprops(to_jig(gs[k]["leg"], u)))
        th = 29.0 if gs[k]["fam"] == "wing" else 26.0              # R20 T3 hanging equilibrium ~ 29 deg relative
        items.append(mprops(truck_pose(gs[k]["body"], gs[k]["fam"], min(th, TRAVEL[gs[k]["fam"]][1]), u)))
    mt = sum(m for m, _ in items)
    cg = sum(m * c for m, c in items) / mt
    hw = J["half_w"]
    margin = min(hw - abs(cg[1]), cg[2] - z0, lay["top"] - cg[2])
    return dict(xmax={k: round(v, 4) for k, v in xmax.items()}, gap=round(x_a - max(xmax.values()), 4),
                cg=[round(float(c), 4) for c in cg], margin=round(float(margin), 4), mass=round(mt, 3))


# ------------------------------------------------------------------ fit
def fit_check(gs, jm):
    """kit socket fit: each leg (design wing / body) overlaps J1 by 0 at the seat, touches when lifted 0.01 (seat bearing),
    and the key has >= 0.20 lateral clearance (shifts +-0.20 in x and y overlap 0)."""
    res = {}
    for k in ("wing", "body"):
        u = UW if gs[k]["fam"] == "wing" else UB
        leg = to_jig(gs[k]["leg"], u)
        ov0 = vol(leg ^ jm)
        up = vol(leg.translate((0, 0, 0.01)) ^ jm)
        sh = max(vol(leg.translate((dx, dy, -0.005)) ^ jm) for dx, dy in ((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2)))
        res[k] = dict(overlap=round(ov0, 6), bearing=round(up, 6), shift020=round(sh, 6))
    return res


# ------------------------------------------------------------------ print frames
def j1_print(jm):
    return jm.rotate((180, 0, 0))                     # deck top on the bed


def ring_print(r):
    return r.rotate((180, 0, 0))                      # ring top on the bed, pegs up


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gs = gear_set()
    for k in ("wing", "body", "ctl"):
        w = gs[k]["body"]
        gate(f"PJT-BODY truck {k}", nbody(w) == 1, f"bodies {nbody(w)}")
    for k in ("wing", "body", "ctl", "kappa"):
        gate(f"PJT-BODY leg {k}", nbody(gs[k]["leg"]) == 1, f"bodies {nbody(gs[k]['leg'])}")
    # statics-driven layout (two passes: J1 mass depends on the deck length)
    lay = j1_layout(UB["X"] - 0.3, UB["X"] - 4.5)
    for _ in range(3):
        jm = j1(lay)
        x0 = solve_xc(lay, gs, jm, 0.0)
        x5 = solve_xc(lay, gs, jm, 5.0)
        lay = j1_layout(round(x0, 3), round(x5, 3))
    jm = j1(lay)
    print("J1 layout", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in lay.items()}, flush=True)
    gate("PJT-BODY J1", nbody(jm) == 1, f"bodies {nbody(jm)}")
    control("PJT-BODY-c J1 body boss 0.30 short of the deck", nbody(j1(lay, boss_gap=0.30)) > 1,
            f"bodies {nbody(j1(lay, boss_gap=0.30))} (must be > 1)")
    # fit
    ft = fit_check(gs, jm)
    ok = all(r["overlap"] == 0 and r["bearing"] > 0 and r["shift020"] == 0 for r in ft.values())
    gate("PJT-FIT kit socket (+0.22/side) seat bearing, key lateral clearance >= 0.20", ok, json.dumps(ft))
    ftc = fit_check(gs, j1(lay, fit=0.0))
    control("PJT-FIT-c socket at KEY_FIT 0", any(r["shift020"] > 0 for r in ftc.values()), json.dumps(ftc))
    # JC-T5 (J1 frame, full travel)
    c1 = clear_j1(gs, jm)
    gate(f"JC-T5 trucks vs J1 over the full travel (hull >= {CLEAR_J1}, overlap 0)",
         all(r["min"] >= CLEAR_J1 and r["overlap"] == 0 for r in c1.values()), json.dumps(c1))
    c1c = clear_j1(gs, j1(lay, prop_shift=4.5), keys=("wing", "ctl"))
    control("JC-T5-c prop 4.5 aft", any(r["min"] < CLEAR_J1 or r["overlap"] > 0 for r in c1c.values()), json.dumps(c1c))
    # T5 statics
    st = {}
    for pitch, xc, tag in ((0.0, lay["x_c0"], "pitch 0 station 0"), (5.0, lay["x_c5"], "pitch +5 station 5")):
        rb, rp = statics(lay, gs, jm, xc, pitch)
        box_ = [statics(lay, gs, jm, xc, pitch, coins=cg_, stack=s_, fill=f_)
                for cg_ in (COINS_G - COINS_TOL, COINS_G + COINS_TOL) for s_ in (STACK[0], STACK[2]) for f_ in (0.3, 1.0)]
        st[tag] = dict(R_body=round(rb, 4), R_prop=round(rp, 4), R_body_range=[round(min(b for b, _ in box_), 4),
                       round(max(b for b, _ in box_), 4)], R_prop_min=round(min(p for _, p in box_), 4), x_c=xc)
        gate(f"T5-STAT {tag}", abs(rb - R_BODY) <= 0.005 and min(p for _, p in box_) > 0.01,
             f"R_body {rb:.4f} N (1.41 +- 0.005), R_prop {rp:.4f}; over 140-150 g / stack 35-45 / J1 fill 0.3-1.0: "
             f"R_body {st[tag]['R_body_range']} R_prop min {st[tag]['R_prop_min']} (> 0.01) x_c {xc}")
    rb, rp = statics(lay, gs, jm, lay["x_c0"], 5.0)
    control("T5-STAT-c station 0 on the +5 deg surface", abs(rb - R_BODY) > 0.005 or rp <= 0.01,
            f"R_body {rb:.4f} R_prop {rp:.4f}")
    # J2 15 deg stand
    j2, lift, jp, pose, pose_pts = stand(lay, gs, jm)
    gate("PJT-BODY J2", nbody(j2) == 1, f"bodies {nbody(j2)}")
    c2 = clear_j2(gs, j2, pose, pose_pts)
    gate(f"JC-T1 15 deg stand: trucks vs J2 >= {CLEAR_J2} and bed >= {CLEAR_J2} over the full travel",
         all(r["min"] >= CLEAR_J2 and r["bed"] >= CLEAR_J2 and r["overlap"] == 0 for r in c2.values()),
         json.dumps(c2) + f" lift {lift:.4f}")
    j2c, _, _, posec, pose_ptsc = stand(lay, gs, jm, clear=-0.5)
    c2c = clear_j2(gs, j2c, posec, pose_ptsc, boolean=False)
    control("JC-T1-c stand lift 2.5 lower", any(r["min"] < CLEAR_J2 or r["bed"] < CLEAR_J2 for r in c2c.values()),
            json.dumps(c2c))
    # stand stability: CG of the posed assembly between the two seats
    items = [(mprops(jm)[0] * J["fill"], mprops(jm)[1])]
    for k in ("wing", "body"):
        u = UW if gs[k]["fam"] == "wing" else UB
        items.append(mprops(to_jig(gs[k]["leg"], u)))
        items.append(mprops(truck_pose(gs[k]["body"], gs[k]["fam"], C.CLIMB[gs[k]["fam"]], u)))
    cgp = pose_pts(np.array([sum(m * c for m, c in items) / sum(m for m, _ in items)]))[0]
    a0x = pose_pts(np.array([[lay["x_a"], 0, J["aft_z0"]]]))[0, 0]
    gate("J2-STAB CG between the prop seat and the aft post", lay["x_p"] + 1.0 < cgp[0] < a0x - 1.0,
         f"CG x {cgp[0]:.3f} in ({lay['x_p'] + 1.0:.3f}, {a0x - 1.0:.3f})")
    # T3
    t3r = t3(lay, gs, jm)
    gate(f"JC-T3 nose-up 90 deg on the aft face: trucks >= {CLEAR_T3} from the floor", t3r["gap"] >= CLEAR_T3, json.dumps(t3r))
    gate(f"T3-CG CG inside the aft face by >= {T3_MARGIN}", t3r["margin"] >= T3_MARGIN, f"margin {t3r['margin']} cg {t3r['cg']}")
    t3c = t3(lay, gs, jm, x_a=lay["x_a"] - 6.0)
    control("JC-T3-c aft face 6.0 forward", t3c["gap"] < CLEAR_T3, f"gap {t3c['gap']}")
    t3d = t3(lay, gs, j1(lay, aft_z0=lay["bot"] - J["aft_leg"]), aft_z0=lay["bot"] - J["aft_leg"])
    control("T3-CG-c aft frame cut to the deck (z0 = deck - 1.6)", t3d["margin"] < T3_MARGIN, f"margin {t3d['margin']}")
    # J3, card
    rg, cd = ring(), card()
    gate("PJT-BODY J3", nbody(rg) == 1, f"bodies {nbody(rg)}")
    gate("PJT-BODY card", nbody(cd) == 1, f"bodies {nbody(cd)}")
    geo = dict(layout=lay, J=J, ring=RING, stand=dict(STAND, lift=lift), card=CARD, statics=st, clear_j1=c1, clear_j2=c2,
               t3=t3r, fit=ft, coins=dict(g=COINS_G, tol=COINS_TOL, R_body=R_BODY, stack=STACK),
               units={g: {k: v for k, v in C.unit_info(g).items() if isinstance(v, (int, float, str))} for g in (WG, BG)},
               travel=TRAVEL, fails=FAILS)
    (OUT / "pjt_geom.json").write_text(json.dumps(geo, indent=1, default=float))
    for nm, m in (("J1", jm), ("J2", j2), ("J3", rg), ("card", cd), ("J1_posed15", jp)):
        v, f = arr(m)
        L.write_stl(OUT / f"pjt_{nm}.stl", v, f)
    if "slice" in STAGES:
        if FAILS:
            print(f"GEOMETRY FAILS {FAILS}: not slicing", flush=True)
            return 1
        slice_plate(gs, jm, j2, rg, cd, lay)
    print(f"PJT SUMMARY fails {len(FAILS)} {FAILS}", flush=True)
    return 1 if FAILS else 0


def slice_plate(gs, jm, j2, rg, cd, lay):
    w = OUT / "pjt"
    w.mkdir(exist_ok=False)
    pl = P.Plate(w, "C31 747 1:160 - PJ-T31 truck proof (mono white; P5 recipe; jig)", 1)
    S = P.WHITE_SLOT
    fl = P.var_flags("design")
    for k in ("wing", "body", "ctl"):
        d = gs[k]
        fam, ti = d["fam"], d["ti"]
        tt = (0.0, 0.0, -ti["table_w"])
        aid = [(mn, m.translate(tt), sub) for mn, m, sub in C.gear_aid("truck", ti, d["body"],
                                                                         axle_enf=CTL_AXENF if k == "ctl" else None)]
        allw = P.union2((d["body"] - d["tyre"]).translate(tt), d["tyre"].translate(tt))
        tset = {**P.GEAR_SET, **P.AID_SET, **G.FG2_GEAR_SET, **(P.AID_DENSE if fl.get("aid_dense") else {}),
                **(P.TRUCK_NARROW if fl.get("truck_narrow0") else {})}
        info = {kk: vv for kk, vv in ti.items() if kk not in ("stop_parts",)}
        pl.add(f"truck_{k}", {S: allw}, tset, aid, kind="truck",
               extra=dict(fam=fam, unit_to_print=list(tt), ti=info, role=k, white_bodies=nbody(allw)))
    for k in ("wing", "body", "ctl", "kappa"):
        d = gs[k]
        pl.add(f"leg_{k}", {S: d["leg"].transform(C.LEG_T)},
               dict(P.GEAR_SET, **P.LEG_EXTRA, **(P.LEG_H7 if fl.get("leg_h7") else {})), kind="leg",
               extra=dict(fam=d["fam"], li=d["li"], leg_t=C.LEG_T, role=k))
    pl.add("J1_deck_jig", {S: j1_print(jm)}, JIG_SET, kind="jig", extra=dict(frame="jig rotate (180,0,0)"))
    pl.add("J2_stand15", {S: j2}, JIG_SET, kind="jig", extra=dict(frame="J2"))
    pl.add("J3_coin_ring", {S: ring_print(rg)}, JIG_SET, kind="jig", extra=dict(frame="ring rotate (180,0,0)"))
    # DISPUTE c31b-pjtroads measurement hook (NOT ruled; default off): per-object settings for the angle card only (JSON dict)
    card_set = dict(JIG_SET, **json.loads(_E["C31_PJT_CARDSET"])) if _E.get("C31_PJT_CARDSET") else JIG_SET
    pl.add("angle_card", {S: cd}, card_set, kind="jig", extra=dict(frame="card"))
    project = w / "C31_PJT31.gcode.3mf"
    spec, objs = {}, []
    for i, s in enumerate(pl.spec_local, 1):
        spec[str(i)] = s
    L.PROCESS_NAME = P.PROCESS
    L.build_project(w, [dict(plate_name=pl.name, need_arrange=False, objects=pl.objects)], spec, PROC, project)
    costs = L.plate_costs(project)
    c = costs[1]
    sha = hashlib.sha256(project.read_bytes()).hexdigest()
    info = dict(recipe=dict(process=P.PROCESS, proc=PROC, gear_set=P.GEAR_SET, leg_extra=P.LEG_EXTRA, leg_h7=P.LEG_H7,
                            aid_set=P.AID_SET, aid_dense=P.AID_DENSE, truck_narrow=P.TRUCK_NARROW, jig_set=JIG_SET,
                            mono=True), objects=pl.info, costs=costs, project=str(project), sha256=sha, layout=lay)
    (w / "pjt_info.json").write_text(json.dumps(info, indent=1, default=str))
    ok = c["seconds"] <= CAPS[0] and c["grams"] <= CAPS[1] and c["changes"] <= CAPS[2]
    gate("PJT-CAPS", ok, f"{c['hms']} {c['grams']} g changes {c['changes']} layers {c['layers']} (caps {CAPS[0] // 3600}:{CAPS[0] % 3600 // 60:02d}:00 / {CAPS[1]} / {CAPS[2]}) "
         f"slots {c['slots']} sha {sha}")


def slice_ctl():
    """Z6 controls that need their own deposited roads (c31pjtg.py): run9 x1.25 balanced trucks, brake-omitted wing truck."""
    w = OUT / "pjtctl"
    w.mkdir(parents=True, exist_ok=False)
    pl = P.Plate(w, "C31 747 1:160 - Z6 lever controls (mono white; P5 truck recipe)", 1)
    S = P.WHITE_SLOT
    fl = P.var_flags("design")
    tset = {**P.GEAR_SET, **P.AID_SET, **G.FG2_GEAR_SET, **(P.AID_DENSE if fl.get("aid_dense") else {}),
            **(P.TRUCK_NARROW if fl.get("truck_narrow0") else {})}
    kw = dict(cup_fill_w=P.CUP_FILL_W if fl.get("cupfill") else None)
    rows = []
    for fam in ("wing", "body"):
        b, t, i = G.truck30(fam, keep_parts=True)
        rows.append((f"truck_run9x125_{fam}", fam, b, t, dict(i, fam=fam, climb=C.CLIMB[fam]), None, "run9 x1.25 balanced"))
    b, t, i = C.truck31("wing", keep_parts=True, stopset=C.final_stopset("wing"), brake_full=False, **kw)
    rows.append(("truck_nobrake_wing", "wing", b, t, i, "aid", "brake omitted"))
    for nm, fam, b, t, i, aidf, role in rows:
        tt = (0.0, 0.0, -i["table_w"])
        aid = [(mn, m.translate(tt), su) for mn, m, su in C.gear_aid("truck", i, b)] if aidf else []
        allw = P.union2((b - t).translate(tt), t.translate(tt))
        mg, cg = mprops(b)
        lv = C.lever(mg, cg, ranges=C.LEVER_RANGES[fam])   # C31b: body 0-25
        print(f"INFO CTL-CAD {nm}: bodies {nbody(allw)} CAD lever {lv}", flush=True)
        info = {kk: vv for kk, vv in i.items() if kk not in ("stop_parts",) and isinstance(vv, (int, float, str, bool, list))}
        pl.add(nm, {S: allw}, tset, aid, kind="truck",
               extra=dict(fam=fam, unit_to_print=list(tt), ti=info, role=role, white_bodies=nbody(allw)))
    project = w / "C31_PJT31_Z6ctl.gcode.3mf"
    spec = {str(i): s_ for i, s_ in enumerate(pl.spec_local, 1)}
    L.PROCESS_NAME = P.PROCESS
    L.build_project(w, [dict(plate_name=pl.name, need_arrange=False, objects=pl.objects)], spec, PROC, project)
    costs = L.plate_costs(project)
    sha = hashlib.sha256(project.read_bytes()).hexdigest()
    (w / "pjtctl_info.json").write_text(json.dumps(dict(objects=pl.info, costs=costs, project=str(project), sha256=sha),
                                                   indent=1, default=str))
    print(f"INFO PJT-CTL plate {costs[1]['hms']} {costs[1]['grams']} g sha {sha}", flush=True)
    return 0


if __name__ == "__main__":
    if STAGES == ["ctl"]:
        sys.exit(slice_ctl())
    sys.exit(main())
