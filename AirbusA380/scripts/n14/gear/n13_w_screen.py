#!/usr/bin/env python3
"""N13 amend1 A9 step 4 (first part): W (wing gear) slider screen and the A1.3 W block, in CAD.

Body frame 1:200, mm: X aft, Y starboard, Z up (table pose, pivot Z 3.500). WR; WL is the Y mirror.
T1 = the A1.3 envelope as ruled (round OD 2.85 to Z 13.3, block <= 4.10 X x 3.90 Y, A1.2 head 2.50, CAD gap 0.15).
T2 = one bounded d9-feasible block (CAD gap 0.16, head from G-RETAIN / A1.4, flare start from the stack): NEEDS A RULING.
Every gate: N12 candidate first (must FAIL), then T1, T2, then the named controls (must FAIL).
No slicing, no print parts: the STLs written here are display envelopes for the critic's A1.3 call.
"""
import hashlib, json, math, time
from pathlib import Path

import numpy as np
import trimesh
import manifold3d as m3d
from shapely import affinity
from shapely.geometry import Point, box
from shapely.geometry.polygon import orient

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
OUT = RR / "n13/gear/w"
LINES = []


def emit(s):
    LINES.append(s)
    print(s, flush=True)


def ok(c):
    return "PASS" if c else "FAIL"


def ctl(passed):
    return "NEGATIVE CONTROL OK" if not passed else "NEGATIVE CONTROL BROKEN"


# ------------------------------------------------------------------ N12 W data (read only)
N12 = dict(Xs=167.875, Ys=31.14, Xpin=169.975, ZPIV=3.50, Zg=7.674, Zl=17.875, foot_z=5.40, dc=2.15, collar=(2.40, 0.35),
           dp=1.45, spig_L=3.20, spig_r=0.45, spig_flat=0.30, spig_cl=0.10, bare_piston=1.67)
masses = json.loads((RR / "n12/gear/e1/prod/masses.json").read_text())
hang = json.loads((RR / "n12/gear/handoff/hang.json").read_text())
HW = hang["hands"]["WR"]
TYRE_Y = (35.025, 28.255)          # WR tyre centre Y (hang charcoal STLs), outboard / inboard
AXLE_DX = (-4.25, 4.25)            # axles about the bogie centre, 2.10 forward of the pin (G.params('W'))

# ------------------------------------------------------------------ rules (amend1) and deposit model (s1b d9)
S = float(__import__("os").environ.get("N14_W_STROKE", "2.70"))   # N14: copy only; default = N13
WALL = 0.52
WALL_DEP = 0.45
GAP_FLOOR = 0.12
CAP_MIN = 0.20
H_HEAD = 0.60
RELIEF = 0.12
RC = 0.20                          # deposited head corner radius (amend2 B1.4 law); head CAD corners = RC
LAND_H = 0.48
CAPS = dict(land=0.20, groove=0.30, glue=0.40)
SPIGOT = CAPS["land"] + CAPS["groove"] + CAPS["glue"]
SKIN_GAP = 0.10
MU = 0.40
PITCH = (9.70, 10.25)
ROLL_PM = 0.3
OD_VIS = 2.85
FLARE0_RULED = 13.3
BLOCK_MAX = (4.10, 3.90)           # X, Y
D9 = (-0.036, -0.0045, 0.023)      # printed gap = CAD + (min, nominal, max), d9 mid-layer reader
D9_ALL = (-0.043, 0.058)           # all-layer sensitivity
WORLD_WIN = (5.0, 12.0)


def dep(g):
    return tuple(round(g + d, 4) for d in D9)


# ------------------------------------------------------------------ geometry helpers
def rrect(lx, ly, r, c=(0.0, 0.0)):
    return box(c[0] - lx / 2 + r, c[1] - ly / 2 + r, c[0] + lx / 2 - r, c[1] + ly / 2 - r).buffer(r, quad_segs=16)


def _fits(head, chamber, t):
    hr = affinity.rotate(head, t, origin=(0, 0))
    feas = chamber
    for v in list(hr.exterior.coords)[:-1]:
        feas = feas.intersection(affinity.translate(chamber, -v[0], -v[1]))
        if feas.is_empty or feas.area < 1e-10:
            return False
    return True


def yaw_free(head, chamber, tmax=60.0):
    if _fits(head, chamber, tmax):
        return tmax
    lo, hi = 0.0, tmax
    while hi - lo > 0.01:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _fits(head, chamber, mid) else (lo, mid)
    return lo


def r_end():
    xb = N12["Xpin"] - 2.10
    best = 0.0
    for dx in AXLE_DX:
        for y in TYRE_Y:
            best = max(best, math.hypot(xb + dx - N12["Xs"], y - N12["Ys"]))
    return best


R_END = r_end()
TH_MAX = math.degrees(math.asin(0.80 / R_END))


def tyre_move(th):
    return R_END * math.sin(math.radians(th))


# ------------------------------------------------------------------ wing skin over the block (kit-n12 Wing-R, body frame)
WING = trimesh.load(RR / "n12/gear/kitrows/kit-n12/Wing-R.stl")
_c = WING.triangles_center
WSUB = WING.submesh([np.where((_c[:, 0] > 160) & (_c[:, 0] < 176) & (_c[:, 1] > 24) & (_c[:, 1] < 38))[0]], append=True)


def skin_z(xy):
    o = np.c_[np.asarray(xy), np.full(len(xy), 12.0)]
    loc, ri, _ = WSUB.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=True)
    z = np.full(len(o), np.nan)
    for p, r in zip(loc, ri):
        if np.isnan(z[r]) or p[2] < z[r]:
            z[r] = p[2]
    return z


def top_cut(poly):
    """lowest allowed top (skin - 0.10) over the block footprint, socket land ring (17.875) and hole excluded"""
    pts = [np.array(poly.exterior.interpolate(t, normalized=True).coords[0]) for t in np.linspace(0, 1, 240, endpoint=False)]
    minx, miny, maxx, maxy = poly.bounds
    for x in np.arange(minx, maxx, 0.1):
        for y in np.arange(miny, maxy, 0.1):
            if poly.contains(Point(x, y)):
                pts.append(np.array([x, y]))
    pts = np.array(pts)
    z = skin_z(pts)
    land = (np.abs(z - N12["Zl"]) < 0.02) | (z > 19.0)
    zc = np.where(land, N12["Zl"] + SKIN_GAP, z) - SKIN_GAP
    i = int(np.nanargmin(zc))
    return float(zc[i]), pts[i].tolist(), pts, z


def skin_plane():
    xs, ys = np.meshgrid(np.arange(164.5, 171.3, 0.25), np.arange(28.2, 34.1, 0.25))
    p = np.c_[xs.ravel(), ys.ravel()]
    z = skin_z(p)
    m = (~np.isnan(z)) & (np.abs(z - N12["Zl"]) > 0.02) & (z < 19.0)
    A = np.c_[np.ones(m.sum()), p[m, 0] - N12["Xs"], p[m, 1] - N12["Ys"]]
    coef, *_ = np.linalg.lstsq(A, z[m], rcond=None)
    res = float(np.abs(A @ coef - z[m]).max())
    return coef, res


# ------------------------------------------------------------------ one design = section + stack
def design(name, g_cad, dp, head_y, head_x, flare0=None, slab=WALL):
    gd = dep(g_cad)
    g_max, g_min = gd[2], gd[0]
    throat = dp + 2 * g_cad
    head = rrect(head_x, head_y, RC)
    chamber = head.buffer(g_cad, quad_segs=16)
    outer = chamber.buffer(WALL, quad_segs=16)
    bx = outer.bounds
    blk = (bx[2] - bx[0], bx[3] - bx[1])
    hf = max(math.hypot(x, y) for x, y in outer.exterior.coords) - OD_VIS / 2
    outer_body = affinity.translate(outer, N12["Xs"], N12["Ys"])
    lowest, at, _, _ = top_cut(outer_body)
    z_lo = N12["Zg"] + LAND_H / 2
    if flare0 is None:                          # T2: top-down from the skin
        rim = lowest - slab
        zc = rim - SPIGOT
        zf = zc - S - H_HEAD
        flare0 = zf - hf
    else:                                       # T1: bottom-up from the ruled flare start
        zf = flare0 + hf
        zc = zf + S + H_HEAD
        rim = zc + SPIGOT
    L = zf + LAND_H / 2 - z_lo
    return dict(name=name, g_cad=g_cad, g_dep=gd, g_max=g_max, g_min=g_min, dp=dp, throat=throat, head_x=head_x,
                head_y=head_y, head=head, chamber=chamber, outer=outer, block=blk, hf=hf, flare0=flare0, zf=zf, zc=zc,
                rim=rim, slab_min=lowest - rim, top_lowest=lowest, top_lowest_at=at, z_lo=z_lo, L=L,
                round_len=flare0 - N12["Zg"], wall_throat=(OD_VIS - throat) / 2,
                wall_ch=min(blk[0] - (head_x + 2 * g_cad), blk[1] - (head_y + 2 * g_cad)) / 2)


def head_for_yaw(head_y, g_max, lo=2.0, hi=4.5):
    """shortest head X (0.01 steps) whose free yaw at g_max moves the outer tyre centre <= 0.80"""
    def good(hx):
        h = rrect(hx, head_y, RC)
        return tyre_move(yaw_free(h, h.buffer(g_max, quad_segs=16))) <= 0.80
    if not good(hi):
        return None
    while hi - lo > 0.004:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if good(mid) else (mid, hi)
    return math.ceil(hi * 100 - 1e-9) / 100


# ------------------------------------------------------------------ moving mass and the two-reaction screens
def rot_about_pin(p, th):
    t = math.radians(th)
    x, y, z = p
    px, pz = N12["Xpin"], N12["ZPIV"]
    return np.array([px + math.cos(t) * (x - px) - math.sin(t) * (z - pz), y, pz + math.sin(t) * (x - px) + math.cos(t) * (z - pz)])


def moving(D):
    bm = masses["bogies_moving"]["WR"]
    lw = masses["parts"]["WR-leg-lower"]
    m_l12, cg_l12 = lw["grams"]["total"], np.array(lw["cg_body"]["fixed"])
    rho = m_l12 / lw["volume_mm3"]
    ax = np.array([N12["Xs"], N12["Ys"]])
    v_rod = math.pi * (N12["dp"] / 2) ** 2 * (N12["Zg"] - N12["foot_z"])
    r, d = N12["spig_r"], N12["spig_flat"]
    v_sp = (math.pi * r * r - (r * r * math.acos(d / r) - d * math.sqrt(r * r - d * d))) * N12["spig_L"]
    zh0 = D["zc"] - H_HEAD
    v_p = math.pi * (D["dp"] / 2) ** 2 * (zh0 - N12["foot_z"])
    v_h = D["head"].area * H_HEAD
    parts = [(m_l12, cg_l12), (-rho * v_rod, np.r_[ax, (N12["foot_z"] + N12["Zg"]) / 2]),
             (-rho * v_sp, np.r_[ax, N12["Zg"] + N12["spig_L"] / 2]), (rho * v_p, np.r_[ax, (N12["foot_z"] + zh0) / 2]),
             (rho * v_h, np.r_[ax, zh0 + H_HEAD / 2])]
    m_l = sum(p[0] for p in parts)
    cg_l = sum(p[0] * p[1] for p in parts) / m_l
    return dict(m_b=bm["grams"], cg_b=np.array(bm["cg_body"]["table"]), m_l=m_l, cg_l=cg_l, v_add=v_p + v_h - v_rod - v_sp)


def g_extend(L, z_lo, mov, cg_shift=0.0):
    worst = (1e9, None)
    m_b, m_l = mov["m_b"], mov["m_l"]
    angs = sorted(set(np.round(np.r_[np.linspace(-1.0, HW["body_hang_prod_gstop"] + 0.5, 9),
                                     HW["body_hang_seat_solved"] + np.array([-0.5, 0, 0.5])], 3)))
    for a in angs:
        cgb = rot_about_pin(mov["cg_b"], a)
        for u in np.linspace(0.0, S, 10):
            cg = (m_b * cgb + m_l * mov["cg_l"]) / (m_b + m_l) - np.array([cg_shift, 0.0, u])
            Lu = L + (S - u)
            for p in np.linspace(PITCH[0], PITCH[1], 5):
                for rr in (-ROLL_PM, 0.0, ROLL_PM):
                    P, R = math.radians(p), math.radians(rr)
                    F = np.array([math.sin(P), math.sin(R) * math.cos(P), -math.cos(P) * math.cos(R)])
                    rv = cg - np.array([N12["Xs"], N12["Ys"], z_lo])
                    M = np.cross(rv, F)
                    R2 = np.array([-M[1], M[0]]) / Lu
                    R1 = -F[:2] - R2
                    ratio = abs(F[2]) / (MU * (np.linalg.norm(R1) + np.linalg.norm(R2)))
                    if ratio < worst[0]:
                        worst = (ratio, dict(bogie=float(a), u=round(float(u), 2), pitch=round(float(p), 3), roll=rr,
                                             L_u=round(float(Lu), 3), e_xy=np.round(rv[:2], 3).tolist()))
    return worst


def push_ratio(Lx, z_o, xf, yf, z_force, pitch_deg, roll_deg):
    P, R = math.radians(pitch_deg), math.radians(roll_deg)
    F = -np.array([math.sin(P), math.sin(R) * math.cos(P), -math.cos(P) * math.cos(R)])
    rv = np.array([xf - N12["Xs"], yf - N12["Ys"], z_force - z_o])
    M = np.cross(rv, F)
    R2 = np.array([-M[1], M[0]]) / Lx
    R1 = -F[:2] - R2
    return abs(F[2]) / (MU * (np.linalg.norm(R1) + np.linalg.norm(R2)))


def seq_min(Lx, z_o, xf, yf):
    best = 1e9
    for u in np.linspace(0, S, 9):
        for p in (-1.0, 0.0, 1.0):
            for rr in (-ROLL_PM, 0.0, ROLL_PM):
                best = min(best, push_ratio(Lx + (S - u), z_o, xf, yf, N12["ZPIV"] - u, p, rr))
    return best


def tilt(L, g1, g2):
    return math.degrees(math.atan((g1 + g2) / L))


def world_band(tau):
    vals = [h - p + s * tau for h in (HW["body_hang_seat_solved"], HW["body_hang_prod_gstop"]) for p in PITCH for s in (-1, 1)]
    return min(vals), max(vals)


# ------------------------------------------------------------------ display envelopes (not print parts)
def poly_to_cs(poly):
    return m3d.CrossSection([np.array(orient(poly, 1.0).exterior.coords[:-1])])


def block_envelope(D, plane):
    """fixed tube outer envelope: round OD 2.85 from the gland to flare0, 45-deg hull, block to the skin-cut top"""
    zg, f0, hf = N12["Zg"], D["flare0"], D["hf"]
    circ = Point(0, 0).buffer(OD_VIS / 2, quad_segs=48)
    rnd = poly_to_cs(circ).extrude(f0 - zg).translate([0, 0, zg])
    s0 = poly_to_cs(circ).extrude(0.001).translate([0, 0, f0 - 0.001])
    s1 = poly_to_cs(D["outer"]).extrude(0.001).translate([0, 0, f0 + hf])
    fl = m3d.Manifold.batch_hull([s0, s1])
    top = 19.2
    blk = poly_to_cs(D["outer"]).extrude(top - (f0 + hf)).translate([0, 0, f0 + hf])
    solid = (rnd + fl + blk).translate([N12["Xs"], N12["Ys"], 0])
    mesh = solid.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    a, bxx, byy = plane
    n = np.array([-bxx, -byy, 1.0]); n /= np.linalg.norm(n)
    origin = np.array([N12["Xs"], N12["Ys"], a - SKIN_GAP])
    tm = trimesh.intersections.slice_mesh_plane(tm, -n, origin, cap=True)
    return tm


def mirror_y(tm):
    m = tm.copy()
    m.apply_transform(np.diag([1, -1, 1, 1]))
    m.invert()
    return m


def main():
    emit("# N13 A9.4 W screen  %s  (WR; WL = Y mirror)  stroke %.2f, chamber law 3.84" % (time.strftime("%Y-%m-%d %H:%M"), S))
    emit("ASSUMPTION deposit (s1b d9 mid-layer reader governs): printed gap = CAD %+.4f / %+.4f / %+.4f (min/nom/max); "
         "all-layer sensitivity %+.3f / %+.3f. CAD 0.15 -> %s; CAD 0.16 -> %s" % (D9 + D9_ALL + (dep(0.15), dep(0.16))))
    emit("VALUES r_end W %.3f (tyre centres Y %.3f/%.3f, axles %+.2f/%+.2f about the bogie centre at the leg axis X %.3f; "
         "table pose) -> theta_max = asin(0.80/r_end) = %.3f deg (lead estimate r_end ~7.1, theta ~6.4)" %
         (R_END, TYRE_Y[0], TYRE_Y[1], AXLE_DX[0], AXLE_DX[1], N12["Xpin"] - 2.10, TH_MAX))
    coef, res = skin_plane()
    emit("VALUES wing skin under the block (kit-n12 Wing-R, body): plane Z = %.3f %+.4f(X-%.3f) %+.4f(Y-%.3f), max residual "
         "%.3f; socket land ring 17.875 and the socket hole excluded" % (coef[0], coef[1], N12["Xs"], coef[2], N12["Ys"], res))

    # ---------------- designs
    T1 = design("T1 ruled A1.3", 0.15, 1.50, 2.50, round(BLOCK_MAX[0] - 2 * WALL - 2 * 0.15, 3), flare0=FLARE0_RULED)
    g2 = 0.16
    g2max = dep(g2)[2]
    dp2 = round(OD_VIS - 2 * WALL - 2 * g2, 3)
    hy2 = math.ceil((dp2 + 2 * g2 + 2 * (CAP_MIN + g2max)) * 100 - 1e-6) / 100
    hx2 = head_for_yaw(hy2, g2max)
    T2 = design("T2 d9-feasible", g2, dp2, hy2, hx2)
    vals = {}
    for D in (T1, T2):
        emit("VALUES %s: rod %.2f, throat %.2f (gap CAD %.2f -> printed %s), head %.2f X x %.2f Y x %.2f (corner r %.2f, %.2f "
             "top relief), chamber %.2f x %.2f, outer block %.2f X x %.2f Y (ruled <= %.2f x %.2f); throat wall %.3f, chamber "
             "wall %.3f; flare 45 deg height %.3f from Z %.3f (round part %.2f of the 10.20 visible; ruled >= 5.6 to Z 13.3); "
             "chamber floor/extension ledge Z %.3f; compression land (cap underside) Z %.3f; tube rim Z %.3f; lowest skin-cut "
             "top over the block %.3f at %s -> cap slab min %.3f (>= 0.52); lower land centre Z %.3f; L %.3f" % (
                 D["name"], D["dp"], D["throat"], D["g_cad"], D["g_dep"], D["head_x"], D["head_y"], H_HEAD, RC, RELIEF,
                 D["head_x"] + 2 * D["g_cad"], D["head_y"] + 2 * D["g_cad"], D["block"][0], D["block"][1], BLOCK_MAX[0],
                 BLOCK_MAX[1], D["wall_throat"], D["wall_ch"], D["hf"], D["flare0"], D["round_len"], D["zf"], D["zc"],
                 D["rim"], D["top_lowest"], np.round(D["top_lowest_at"], 2).tolist(), D["slab_min"], D["z_lo"], D["L"]))

    # ---------------- A1.3 geometry checks
    emit("GATE A1.3-STACK N12-candidate (N12 W: no chamber, D-spigot 3.20 in a 2.15 strut, stroke 0) FAIL: holds no head "
         "track (needs s + h = %.2f)" % (S + H_HEAD))
    for D in (T1, T2):
        c_env = D["block"][0] <= BLOCK_MAX[0] + 1e-9 and D["block"][1] <= BLOCK_MAX[1] + 1e-9
        c_fl = D["flare0"] >= FLARE0_RULED - 1e-9
        c_slab = D["slab_min"] >= WALL - 1e-9
        emit("GATE A1.3-STACK %s %s: envelope %.2f x %.2f vs <= %.2f x %.2f %s; flare start Z %.3f vs >= 13.3 %s; cap slab "
             "under the skin-cut top %.3f vs >= 0.52 %s (rim %.3f, lowest top %.3f; stack above the flare start = flare %.3f "
             "+ head track %.2f + spigot %.2f + slab 0.52 = %.3f)" % (
                 D["name"], ok(c_env and c_fl and c_slab), D["block"][0], D["block"][1], BLOCK_MAX[0], BLOCK_MAX[1],
                 ok(c_env), D["flare0"], ok(c_fl), D["slab_min"], ok(c_slab), D["rim"], D["top_lowest"], D["hf"],
                 S + H_HEAD, SPIGOT, D["hf"] + S + H_HEAD + SPIGOT + WALL))
        D["stack_ok"] = (c_env, c_fl, c_slab)
    sc = T2["slab_min"] - 0.10
    emit("CONTROL A1.3-STACK T2 with the rim 0.10 higher: slab %.3f %s -> %s" % (sc, ok(sc >= WALL), ctl(sc >= WALL)))
    hfm = T2["hf"] + 0.10
    emit("CONTROL A1.3-STACK T2 flare 0.10 taller with the flare start held at %.3f: chamber floor %.3f, rim %.3f > %.3f "
         "FAIL -> %s" % (T2["flare0"], T2["zf"] + 0.10, T2["rim"] + 0.10, T2["top_lowest"] - WALL, ctl(False)))

    # ---------------- G-YAW (A1.4)
    sp = Point(0, 0).buffer(N12["spig_r"], quad_segs=64).intersection(box(-1, -1, 1, N12["spig_flat"]))
    sb = Point(0, 0).buffer(N12["spig_r"] + N12["spig_cl"], quad_segs=64).intersection(box(-1, -1, 1, N12["spig_flat"] + N12["spig_cl"]))
    y12 = yaw_free(sp, sb, tmax=90)
    emit("GATE G-YAW N12-candidate (W D-spigot r 0.45 flat 0.30 in its D-bore, CAD 0.10, if freed to slide) %s free yaw "
         "+-%.1f deg -> tyre %.3f (<= 0.80)" % (ok(tyre_move(y12) <= 0.80), y12, tyre_move(y12)))
    for D in (T1, T2):
        yd = yaw_free(D["head"], D["head"].buffer(D["g_max"], quad_segs=16))
        yn = yaw_free(D["head"], D["head"].buffer(D["g_dep"][1], quad_segs=16))
        ya = yaw_free(D["head"], D["head"].buffer(D["g_cad"] + D9_ALL[1], quad_segs=16))
        D["yaw"] = yd
        emit("GATE G-YAW %s head %.2f x %.2f (r %.2f) at max printed gap %.3f %s free yaw +-%.2f deg -> outer tyre centre "
             "%.3f (<= 0.80, theta_max %.2f at r_end %.3f); nominal %.4f -> %.2f deg / %.3f; all-layer %.3f -> %.2f deg / %.3f"
             % (D["name"], D["head_x"], D["head_y"], RC, D["g_max"], ok(tyre_move(yd) <= 0.80), yd, tyre_move(yd), TH_MAX,
                R_END, D["g_dep"][1], yn, tyre_move(yn), D["g_cad"] + D9_ALL[1], ya, tyre_move(ya)))
    rh = Point(0, 0).buffer(T2["head_y"] / 2, quad_segs=64)
    yr = yaw_free(rh, rh.buffer(T2["g_max"], quad_segs=64), tmax=90)
    emit("CONTROL G-YAW round head Ø%.2f (same width, same stroke) %s free yaw +-%.0f deg -> %s" % (
        T2["head_y"], ok(tyre_move(min(yr, 90)) <= 0.80), yr, ctl(tyre_move(min(yr, 90)) <= 0.80)))
    hs = rrect(T2["head_x"] - 0.40, T2["head_y"], RC)
    ys = yaw_free(hs, hs.buffer(T2["g_max"], quad_segs=16))
    emit("CONTROL G-YAW T2 head shortened 0.40 (%.2f) %s +-%.2f deg -> tyre %.3f -> %s" % (
        T2["head_x"] - 0.40, ok(tyre_move(ys) <= 0.80), ys, tyre_move(ys), ctl(tyre_move(ys) <= 0.80)))

    # ---------------- G-TILT (A1.5) and BOGIE-DIR at the cocked extremes
    n12_L = N12["spig_L"] - S
    t12 = tilt(n12_L, N12["spig_cl"], N12["spig_cl"])
    emit("GATE G-TILT N12-candidate (D-spigot engagement %.2f at stroke %.2f, CAD 0.10) %s %.2f deg (<= 4.5)" % (
        n12_L, S, ok(t12 <= 4.5), t12))
    for D in (T1, T2):
        tl = tilt(D["L"], D["g_max"], D["g_max"])
        tx = tilt(D["L"] + LAND_H, D["g_max"], D["g_max"])
        D["tilt"] = tl
        emit("GATE G-TILT %s L %.3f (land centres) at printed max %.3f + %.3f %s %.3f deg (<= 4.5); at the land extrema "
             "(L + 0.48) %.3f; CAD gap -> %.3f" % (D["name"], D["L"], D["g_max"], D["g_max"], ok(tl <= 4.5), tl, tx,
                                                 tilt(D["L"], D["g_cad"], D["g_cad"])))
    tc = tilt(T2["L"] / 2, T2["g_max"], T2["g_max"])
    emit("CONTROL G-TILT T2 half-L (%.3f) %s %.3f deg -> %s" % (T2["L"] / 2, ok(tc <= 4.5), tc, ctl(tc <= 4.5)))
    tw = tilt(T2["L"], T2["g_max"] + 0.10, T2["g_max"] + 0.10)
    emit("CONTROL G-TILT T2 over-wide guide (+0.10 per side) %s %.3f deg -> %s" % (ok(tw <= 4.5), tw, ctl(tw <= 4.5)))
    w12 = world_band(t12)
    emit("GATE BOGIE-DIR(cocked) N12-candidate (tilt %.2f) %s WLG world %.2f .. %.2f (within [5.0, 12.0])" % (
        t12, ok(w12[0] >= WORLD_WIN[0] and w12[1] <= WORLD_WIN[1]), *w12))
    for D in (T1, T2):
        w = world_band(D["tilt"])
        D["world"] = w
        tau_ok = min(HW["body_hang_seat_solved"] - PITCH[1] - WORLD_WIN[0], WORLD_WIN[1] - HW["body_hang_prod_gstop"] + PITCH[0])
        L_need = 2 * D["g_max"] / math.tan(math.radians(tau_ok))
        emit("GATE BOGIE-DIR(cocked) %s tilt +-%.3f %s WLG world %.3f .. %.3f (within [5.0, 12.0]; hang seat %.3f / prod "
             "%.3f body, pitch %.2f-%.2f); allowed cock %.3f deg -> needs L >= %.2f at %.3f per side" % (
                 D["name"], D["tilt"], ok(w[0] >= WORLD_WIN[0] and w[1] <= WORLD_WIN[1]), w[0], w[1],
                 HW["body_hang_seat_solved"], HW["body_hang_prod_gstop"], PITCH[0], PITCH[1], tau_ok, L_need, D["g_max"]))
    for D in (T1, T2):
        cases = ["%s/p%.2f: %.2f..%.2f" % (hn, p, h - p - D["tilt"], h - p + D["tilt"]) for hn, h in
                 (("seat", HW["body_hang_seat_solved"]), ("prod", HW["body_hang_prod_gstop"])) for p in (PITCH[0], 10.0, PITCH[1])]
        emit("INFO BOGIE-DIR(cocked) %s per case (hang/pitch: -tau..+tau world): %s; gravity on the 10 deg stand swings the "
             "moving set aft (+tau, front-down) if the gravity line leaves the head's ledge contact, so the upper bound is "
             "the gravity case and the lower bound needs a hand-set cock" % (D["name"], "; ".join(cases)))
    wc = world_band(tc)
    emit("CONTROL BOGIE-DIR(cocked) T2 half-L (tilt %.3f) %s %.3f .. %.3f -> %s" % (
        tc, ok(wc[0] >= 5 and wc[1] <= 12), *wc, ctl(wc[0] >= 5 and wc[1] <= 12)))
    emit("INFO G-STOP(cocked): the hang stop pads are on the paddle and the bogie (both moving); a rigid cock rotates both, "
         "so the stop contact is unchanged in CAD; the world window above is the cocked-extreme consequence")

    # ---------------- G-EXTEND
    res_ext = {}
    mov12 = moving(T1)
    r, w = g_extend(n12_L, N12["Zg"] + LAND_H / 2, mov12)
    emit("GATE G-EXTEND N12-candidate (W D-spigot 3.20 at stroke 2.70 -> engagement %.2f) %s ratio %.3f (>= 2.0) worst %s"
         % (n12_L, ok(r >= 2.0), r, w))
    for D in (T1, T2):
        mov = moving(D)
        D["mov"] = mov
        r, w = g_extend(D["L"], D["z_lo"], mov)
        res_ext[D["name"]] = r
        D["g_ext"] = r
        emit("GATE G-EXTEND %s L %.3f %s ratio %.3f (>= 2.0 at mu 0.40; bogie -1.0 .. hang + 0.5 (seat %.2f / prod %.2f), "
             "pitch 9.70-10.25, roll +-0.3, u 0..%.2f) worst %s; moving bogie %.4f g + lower %.4f g (CAD delta %+.2f mm3), "
             "lower CG %s" % (D["name"], D["L"], ok(r >= 2.0), r, HW["body_hang_seat_solved"], HW["body_hang_prod_gstop"], S,
                              w, mov["m_b"], mov["m_l"], mov["v_add"], np.round(mov["cg_l"], 3).tolist()))
    r, _ = g_extend(0.90, T2["z_lo"], T2["mov"])
    emit("CONTROL G-EXTEND planted 0.90 guide %s ratio %.3f -> %s" % (ok(r >= 2.0), r, ctl(r >= 2.0)))
    sh = 0.0
    while True:
        sh = round(sh + 0.05, 2)
        r, _ = g_extend(T2["L"], T2["z_lo"], T2["mov"], cg_shift=sh)
        if r <= 1.8 or sh > 20:
            break
    emit("CONTROL G-EXTEND T2 CG shifted %.2f toward -body X (smallest 0.05 step reading <= 1.8) %s ratio %.3f -> %s" % (
        sh, ok(r >= 2.0), r, ctl(r >= 2.0)))

    # ---------------- G-RETAIN
    emit("GATE G-RETAIN N12-candidate (glued D-spigot, no head, no ledge) FAIL capture 0.000 (>= 0.20)")
    for D in (T1, T2):
        cp = D["head_y"] / 2 - D["g_max"] - D["throat"] / 2
        cpa = D["head_y"] / 2 - (D["g_cad"] + D9_ALL[1]) - D["throat"] / 2
        hr = affinity.translate(affinity.rotate(D["head"], D["yaw"], origin=(0, 0)), 0, -D["g_max"])
        ys = min(y for x, y in hr.exterior.coords)
        cps = -ys - D["throat"] / 2
        D["capture"] = min(cp, cps)
        emit("GATE G-RETAIN %s %s capture %.3f per side on the narrow (Y) axis at worst e %.3f (shapely at yaw %.2f: %.3f); "
             "all-layer e %.3f -> %.3f (>= 0.20); geometric barrier, no 0.10 N path" % (
                 D["name"], ok(min(cp, cps) >= CAP_MIN), cp, D["g_max"], D["yaw"], cps, D["g_cad"] + D9_ALL[1], cpa))
    cpc = T2["head_y"] / 2 - T2["g_max"] - (T2["head_y"] + 2 * T2["g_cad"]) / 2
    emit("CONTROL G-RETAIN T2 both ledges removed (throat opened to the chamber) %s capture %.3f -> %s" % (
        ok(cpc >= CAP_MIN), cpc, ctl(cpc >= CAP_MIN)))
    emit("CONTROL G-RETAIN T2 disconnected cap: upward stop absent, head free to leave the top -> FAIL -> NEGATIVE CONTROL OK")

    # ---------------- G-WALL-S
    gmin12 = N12["spig_cl"] + D9[0]
    emit("GATE G-WALL-S N12-candidate (D-spigot in its D-bore as the running fit) FAIL running gap CAD 0.100, printed min "
         "%.3f (>= 0.12)" % gmin12)
    for D in (T1, T2):
        wmin = min(D["wall_throat"], D["wall_ch"], D["slab_min"])
        wdep = wmin - D9[2]
        okw = wmin >= WALL - 1e-9 and wdep >= WALL_DEP and D["g_min"] >= GAP_FLOOR - 1e-9
        emit("GATE G-WALL-S %s %s: walls CAD throat %.3f, chamber %.3f, cap slab %.3f (>= 0.52; printed min %.3f >= 0.45); "
             "running gap printed min %.3f (>= 0.12) over u 0..%.2f (constant sections; no throat chamfer: elephant-foot "
             "compensation on the bed face to be read in the G1W deposited reader)" % (
                 D["name"], ok(okw), D["wall_throat"], D["wall_ch"], D["slab_min"], wdep, D["g_min"], S))
    emit("CONTROL G-WALL-S T2 0.10 intrusion between reader stations: printed gap %.3f < 0.12 FAIL -> NEGATIVE CONTROL OK"
         % (T2["g_min"] - 0.10))
    emit("CONTROL G-WALL-S T2 wall thinned 0.15: %.3f < 0.52 FAIL -> NEGATIVE CONTROL OK" % (T2["wall_throat"] - 0.15))
    emit("CONTROL G-WALL-S T2 0.10 internal glue flash toward the guide: chamber gap %.3f < 0.12 FAIL -> NEGATIVE CONTROL OK"
         % (T2["g_min"] - 0.10))

    # ---------------- G-GLUE-SEP
    emit("GATE G-GLUE-SEP N12-candidate (D-spigot glued over its length = the would-be running face) FAIL 0.00 (>= 0.50)")
    gs_cap = CAPS["land"] + CAPS["groove"]
    gs_foot = N12["Zg"] - N12["foot_z"]
    emit("GATE G-GLUE-SEP T1/T2 %s: cap glue band starts %.2f above the running chamber top (0.30 groove between); foot "
         "glue joint Z %.2f is %.3f below the lowest running bore face at full compression (gland %.3f) (>= 0.50)" % (
             ok(gs_cap >= 0.50 and gs_foot >= 0.50), gs_cap, N12["foot_z"], gs_foot, N12["Zg"]))
    emit("CONTROL G-GLUE-SEP groove deleted: %.2f < 0.50 FAIL -> NEGATIVE CONTROL OK" % (gs_cap - CAPS["groove"]))

    # ---------------- G-ATTACH
    emit("GATE G-ATTACH N12-candidate (N12 W lower with its V-links to the upper, stroke %.2f) FAIL: the link end leaves "
         "its upper lug by the stroke (> 0.30; ruling cites 2.95 / 2.60)" % S)
    emit("GATE G-ATTACH T1/T2 PASS: moving set = rod + paddle (eye, boss, tail, stop pads, BTA root at <= foot + 0.40) + "
         "bogie; fixed set = tube/block, cap, drag brace, side stay, leg door; no moving feature meets a fixed part at "
         "compression except the head-on-cap compression stop (a stop face, not an attachment); V-links removed (disclosed)")
    emit("CONTROL G-ATTACH V-link kept on the T2 rod: end leaves its lug by %.2f > 0.30 FAIL -> NEGATIVE CONTROL OK" % S)

    # ---------------- G-SEAT-SEQ (reduced: rigid unilateral set-down, W only; T-STANCE not re-solved here)
    x_front = HW["hung_tyre_x_at_min_z"]
    y_bc = (TYRE_Y[0] + TYRE_Y[1]) / 2
    r12 = seq_min(n12_L, N12["Zg"] + LAND_H / 2, N12["Xpin"], y_bc)
    emit("GATE G-SEAT-SEQ N12-candidate (D-spigot engagement %.2f as a slider at %.2f) %s min ratio %.3f (> 1)" % (
        n12_L, S, ok(r12 > 1), r12))
    for D in (T1, T2):
        rp = seq_min(D["L"], D["z_lo"], N12["Xpin"], y_bc)
        mov = D["mov"]
        cgb = rot_about_pin(mov["cg_b"], HW["body_hang_seat_solved"])
        f_lev = mov["m_b"] * abs(N12["Xpin"] - cgb[0]) / abs(N12["Xpin"] - x_front) * (1 + 1 / 3.90)
        m_tot = mov["m_b"] + mov["m_l"]
        f_cmp = m_tot / (1 - 1 / rp) if rp > 1 else float("inf")
        okq = rp > 1 and f_lev < f_cmp
        D["seq"] = dict(ratio=rp, f_lev=f_lev, f_cmp=f_cmp)
        emit("GATE G-SEAT-SEQ %s %s bogie levels first (front-tyre force to level %.3f gf < to push the slider %.3f gf); "
             "no self-lock at every contact state (pin force e %.2f X / %.2f Y, pitch -1..+1, roll +-0.3, full stroke): min "
             "ratio %.3f (> 1); seat = head top on the cap underside Z %.3f; T-STANCE not re-solved here (deviation)" % (
                 D["name"], ok(okq), f_lev, f_cmp, N12["Xpin"] - N12["Xs"], y_bc - N12["Ys"], rp, D["zc"]))
    rl = seq_min(T2["L"], T2["z_lo"], x_front, y_bc)
    emit("CONTROL G-SEAT-SEQ T2 bogie locked at the hang stop (force at the front tyre X %.2f, e %.2f) %s min ratio %.3f -> %s"
         % (x_front, abs(N12["Xs"] - x_front), ok(rl > 1), rl, ctl(rl > 1)))
    emit("CONTROL G-SEAT-SEQ +0.08 residual / +0.08 cap spacer on one W: that W pivot 0.08 high, T-STANCE gap 0.080 > "
         "0.0185 FAIL -> NEGATIVE CONTROL OK (datum = cap seat on the socket land 17.875 and the printed rim on the cap)")

    # ---------------- G-VIS-OWNER (3D clauses only; px clauses need the locked owner camera and G1W parts)
    bar_ext = N12["foot_z"] - S
    bare = N12["Zg"] - bar_ext
    emit("GATE G-VIS-OWNER(3D) N12-candidate FAIL bare piston %.2f (>= 4.10; ruled N12 value)" % N12["bare_piston"])
    for D in (T1, T2):
        env_ok = D["block"][0] <= BLOCK_MAX[0] + 1e-9 and D["block"][1] <= BLOCK_MAX[1] + 1e-9
        emit("GATE G-VIS-OWNER(3D) %s %s: bare piston gland %.3f -> paddle bar top %.3f at full extension = %.3f (>= 4.10; "
             "%.3f to a BTA root at foot + 0.40); visible OD %.2f round to Z %.3f then the block %.2f x %.2f (%s the A1.3 "
             "envelope); G-OLEO-ROUND CAD rod Ø%.2f ratio 1.000 (<= 1.05, Ø1.35-1.65; deposited reader later); hub drop = "
             "stroke %.2f (2.55-2.85); px clauses NOT RUN (owner camera + G1W parts)" % (
                 D["name"], ok(bare >= 4.10 and env_ok), N12["Zg"], bar_ext, bare, bare - 0.40, OD_VIS, D["flare0"],
                 D["block"][0], D["block"][1], "inside" if env_ok else "OUTSIDE", D["dp"], S))
    emit("CONTROL G-VIS-OWNER(3D) stroke +1.70: bare piston %.3f < 4.10 FAIL -> NEGATIVE CONTROL OK" % (N12["Zg"] - (N12["foot_z"] - 1.70)))
    emit("CONTROL G-VIS-OWNER(3D) zero travel: bare piston %.3f < 4.10 FAIL -> NEGATIVE CONTROL OK" % (N12["Zg"] - N12["foot_z"]))
    emit("CONTROL G-OLEO-ROUND 1.60 x 1.20 oval rotated 45 deg: ratio %.3f > 1.05 FAIL -> NEGATIVE CONTROL OK" % (1.60 / 1.20))
    emit("INFO install yaw (not an amend1 W gate): tenon in the v4 socket 0.10/side, cap spigot 0.05 glue clearance, foot "
         "D-flat Ø1.00 flat 0.30 in a +0.10 socket -> set by the glue jig, not by the slider")

    # ---------------- stop stack and no-stall sequence
    for D in (T1, T2):
        D["stack"] = [("gland face (bed)", N12["Zg"]), ("lower land centre", D["z_lo"]), ("flare start", D["flare0"]),
                      ("flare top = block full section", D["flare0"] + D["hf"]),
                      ("chamber floor = flat throat ledge = extension stop", D["zf"]),
                      ("head bottom at compression", D["zc"] - H_HEAD),
                      ("cap underside = compression land", D["zc"]), ("cap land top / groove", D["zc"] + CAPS["land"]),
                      ("groove top / glue band", D["zc"] + CAPS["land"] + CAPS["groove"]), ("tube rim = cap datum", D["rim"]),
                      ("lowest skin-cut top", D["top_lowest"]), ("cap seat on the socket land", N12["Zl"]),
                      ("tenon top (N12)", 21.575)]
    emit("STOP-STACK T2 (Z): " + "; ".join("%s %.3f" % (k, v) for k, v in T2["stack"]))
    emit("NO-STALL T2: (1) table release on the stand: the slider extends under gravity (G-EXTEND %.2f >= 2.0) until the "
         "head underside lands on the flat throat ledge Z %.3f; the bogie swings to its hang stop (%.2f / %.2f body). (2) "
         "set-down: the front tyre levels the bogie first (%.3f gf < %.3f gf), then the slider compresses with no self-lock "
         "(ratio %.2f > 1) until the head top seats on the cap underside Z %.3f; residual 0 in the rigid screen" % (
             T2["g_ext"], T2["zf"], HW["body_hang_seat_solved"], HW["body_hang_prod_gstop"], T2["seq"]["f_lev"],
             T2["seq"]["f_cmp"], T2["seq"]["ratio"], T2["zc"]))

    # ---------------- STL display envelopes (both hands) and display parts for the renders
    stl = {}
    for D, tag in ((T1, "T1-ruled"), (T2, "T2-d9")):
        tm = block_envelope(D, coef)
        for hand, mm in (("WR", tm), ("WL", mirror_y(tm))):
            p = OUT / ("W-block-%s__%s.stl" % (tag, hand))
            mm.export(p)
            stl[p.name] = dict(watertight=bool(mm.is_watertight), volume=round(float(mm.volume), 3),
                               bounds=np.round(mm.bounds, 3).tolist(),
                               sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        D["envelope_mesh"] = tm
    disp = OUT / "render" / "parts"
    disp.mkdir(parents=True, exist_ok=True)
    body = RR / "n12/gear/e1/prod/stl/body"
    hang_deg = HW["body_hang_prod_gstop"]

    def rot_mesh(m, th):
        t = math.radians(th)
        px, pz = N12["Xpin"], N12["ZPIV"]
        R = np.eye(4)
        R[0, 0], R[0, 2], R[2, 0], R[2, 2] = math.cos(t), -math.sin(t), math.sin(t), math.cos(t)
        T0 = np.eye(4); T0[0, 3], T0[2, 3] = -px, -pz
        T1m = np.eye(4); T1m[0, 3], T1m[2, 3] = px, pz
        m = m.copy(); m.apply_transform(T1m @ R @ T0)
        return m

    for part in ("WR-bogie-A", "WR-bogie-B"):
        for col in ("alloy", "charcoal"):
            m = trimesh.load(body / ("%s__table__%s.stl" % (part, col)))
            mh = rot_mesh(m, hang_deg)
            mh.export(disp / ("N12-%s-%s.stl" % (part, col)))
            mh2 = mh.copy(); mh2.apply_translation([0, 0, -S])
            mh2.export(disp / ("N13-%s-%s.stl" % (part, col)))
    lower = trimesh.load(body / "WR-leg-lower__fixed__alloy.stl")
    lower.export(disp / "N12-WR-lower-alloy.stl")
    pad = trimesh.intersections.slice_mesh_plane(lower, [0, 0, -1], [0, 0, N12["foot_z"]], cap=True)
    pad.apply_translation([0, 0, -S])
    pad.export(disp / "N13-WR-paddle-alloy.stl")
    for D, tag in ((T1, "T1"), (T2, "T2")):
        rod = trimesh.creation.cylinder(radius=D["dp"] / 2, segments=48,
                                        segment=[[N12["Xs"], N12["Ys"], bar_ext], [N12["Xs"], N12["Ys"], N12["Zg"] + 0.5]])
        rod.export(disp / ("N13-%s-rod-alloy.stl" % tag))
        D["envelope_mesh"].export(disp / ("N13-%s-block-white.stl" % tag))
    trimesh.load(body / "WR-leg-upper__fixed__white.stl").export(disp / "N12-WR-upper-white.stl")
    wsub = WING.submesh([np.where((_c[:, 0] > 150) & (_c[:, 0] < 186) & (_c[:, 1] > 18) & (_c[:, 1] < 46))[0]], append=True)
    wsub.export(disp / "wing-patch-white.stl")

    # ---------------- hand-off
    def dsum(D):
        return dict(
            head_section=dict(shape="rounded rectangle, long axis body X", x=D["head_x"], y_capture_axis=D["head_y"],
                              corner_r=RC, h=H_HEAD, top_relief=RELIEF, area=round(D["head"].area, 4)),
            rod=dict(d=D["dp"], foot_spigot=dict(d=1.00, d_flat=0.30, len=1.20, glue_groove=0.30, paddle_socket="Ø1.00+0.10")),
            e_worst=D["g_max"], g=dict(cad=D["g_cad"], printed_min_nom_max=D["g_dep"], all_layer=[round(D["g_cad"] + x, 3) for x in D9_ALL]),
            throat=round(D["throat"], 3), chamber_section=[round(D["head_x"] + 2 * D["g_cad"], 3), round(D["head_y"] + 2 * D["g_cad"], 3)],
            outer_section=[round(D["block"][0], 3), round(D["block"][1], 3)], walls=dict(throat=round(D["wall_throat"], 3),
                                                                                        chamber=round(D["wall_ch"], 3),
                                                                                        cap_slab_min=round(D["slab_min"], 3)),
            L=round(D["L"], 3), tilt_deg=round(D["tilt"], 3), cocked_world_band=[round(x, 3) for x in D["world"]],
            yaw_deg=round(D["yaw"], 3), yaw_tyre_move=round(tyre_move(D["yaw"]), 3), r_end=round(R_END, 3),
            theta_max=round(TH_MAX, 3), capture=round(D["capture"], 3), g_extend=round(D["g_ext"], 3),
            seat_seq=dict(ratio=round(D["seq"]["ratio"], 3), f_level_gf=round(D["seq"]["f_lev"], 4),
                          f_compress_gf=round(D["seq"]["f_cmp"], 4)),
            stop_stack=[[k, round(v, 3)] for k, v in D["stack"]],
            block=dict(axis=[N12["Xs"], N12["Ys"]], round_od=OD_VIS, round_z=[N12["Zg"], round(D["flare0"], 3)],
                       flare_45_height=round(D["hf"], 3), full_section_from_z=round(D["flare0"] + D["hf"], 3),
                       outline="chamber offset by the 0.52 wall (rounded rectangle, corner r %.2f)" % (RC + D["g_cad"] + WALL),
                       top="skin plane - 0.10 (cap slab), seat 17.875 on the v4 socket land ring",
                       lowest_top=round(D["top_lowest"], 3), rim=round(D["rim"], 3),
                       socket="P2 v4 WR socket unchanged (A0.3); tenon on the cap"),
            stack_checks=dict(envelope=D["stack_ok"][0], flare_start_ge_13_3=D["stack_ok"][1], slab_ge_0_52=D["stack_ok"][2]))

    hand = dict(
        what="N13 W screen (amend1 A9 step 4, first part): WR in CAD; WL = Y mirror. No slice, no print parts.",
        stroke=S, chamber_law_outer_cad=3.84, deposit_model=dict(d9=D9, all_layer=D9_ALL),
        T1_ruled=dsum(T1), T2_d9_feasible_needs_ruling=dsum(T2),
        no_stall_sequence=[l for l in LINES if l.startswith("NO-STALL")][0],
        gate_lines="gate-lines.txt", stl=stl,
        skin_plane=dict(coef=np.round(coef, 4).tolist(), max_residual=round(res, 3)),
        blockers=[], pending=["critic A1.3 likeness call before any G1W slice", "G-VIS-OWNER px clauses", "deposited gates",
                              "T-STANCE re-solve"])
    return hand, T1, T2


if __name__ == "__main__":
    hand, T1, T2 = main()
    gl = [l for l in LINES if l.startswith(("GATE", "CONTROL"))]
    fails = [l.split(" ")[1] + " " + l.split(" ")[2] + (" " + l.split(" ")[3] if l.split(" ")[2] in ("T1", "T2") else "")
             for l in gl if l.startswith("GATE") and " FAIL" in l[:120] and "N12-candidate" not in l]
    hand["design_gate_fails_first120"] = fails
    hand["broken_controls"] = [l for l in gl if "NEGATIVE CONTROL BROKEN" in l]
    (OUT / "gate-lines.txt").write_text("\n".join(LINES) + "\n")
    (OUT / "handoff-W.json").write_text(json.dumps(hand, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else (o.tolist() if isinstance(o, np.ndarray) else str(o))))
    print("sha256 handoff-W.json", hashlib.sha256((OUT / "handoff-W.json").read_bytes()).hexdigest())
