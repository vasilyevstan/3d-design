"""N15 upright gear units for the A380 1:200 (N15-lead-final.md F1-F7, F11.1).
upright_a380.py OUT [--e-b G_TOP] [--gland-w D] [--gland-b D] [--bore-w D] [--bore-b D] [--drop 1.80] [--ctl NAME]
Builds main_unit(hand) for WR WL BR BL and nose_unit() in the print frame (tyres on the bed, truck level; u fore-aft from
the pin, aft +; v transverse, starboard +; z up) and in the body frame (table pose). Writes OUT/stl/print/*.stl,
OUT/stl/body/*.stl and OUT/build.json. Gates are in gates_cad.py and paths_a380.py.
Frames: truck_body = truck_print + (Xpin, Ys, -DROP - e + g_top) ; leg_body = leg_print + (Xpin, Ys, -DROP - e).
"""
import sys, json, math, argparse
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import *  # noqa

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--drop", type=float, default=1.80)
ap.add_argument("--e-b", type=float, default=0.36, help="B leg extra length = deposited g_top (F3)")
ap.add_argument("--e-b-l", type=float, default=None, help="per-hand B L extra (F3 compensation); default = --e-b")
ap.add_argument("--gland-w", type=float, default=0.0, help="F2 fallback 1: W gland step move (body Z), -0.60..+0.60")
ap.add_argument("--gland-b", type=float, default=0.0, help="F2 fallback 1: B gland step move (body Z), -0.60..+0.60")
ap.add_argument("--bore-w", type=float, default=2.24)
ap.add_argument("--bore-b", type=float, default=2.28)
ap.add_argument("--g-hang-w", type=float, default=0.34, help="deposited bottom bearing gap estimate W (hang pose)")
ap.add_argument("--g-hang-b", type=float, default=0.36, help="deposited bottom bearing gap estimate B (hang pose)")
ap.add_argument("--ctl", default="", help="build a control variant (named in gates_cad.py)")
ap.add_argument("--over", type=float, default=-1.50, help="A2.1: over-travel stop angle, body deg (search -4.0..-8.0 in 0.50 steps)")
ap.add_argument("--dish-dm", type=float, default=0.0, help="A2.3: main dish depth change"); ap.add_argument("--dish-dn", type=float, default=0.0, help="A2.3: nose dish depth change")
ap.add_argument("--hub-dm", type=float, default=0.0, help="A2.3: main hub dia change"); ap.add_argument("--hub-dn", type=float, default=0.0, help="A2.3: nose hub dia change")
ap.add_argument("--eye-od", type=float, default=0.0, help="A2.2 fallback 1: eye OD + (0.06 steps, <=0.18)")
ap.add_argument("--strap-foot-u", type=float, default=1.22, help="A3.1: strap foot half-length in u (fallbacks 1.28, 1.34)")
ap.add_argument("--w-crown-v", type=float, default=0.45, help="A3.2: W crown narrowing half-breadth (ladder 0.45, 0.42)")
ap.add_argument("--pin-flat-z", type=float, default=2.82, help="A3.3: pin underside flat, print Z (fallback 2.84)")
ap.add_argument("--yoke-y", type=float, default=1.20, help="A3.5 nose yoke half-breadth |Y| (fallback 1.49: merged into the tyre faces)")
ap.add_argument("--n12-lengths", action="store_true", help="control: N12 leg lengths (DROP 0)")
ap.add_argument("--fbox-aft", type=float, default=-3.60, help="A9 R1: W over-travel land box aft edge u (-3.80; fallback -3.90); B keeps -3.60 (A9.3 B sha identity)")
ap.add_argument("--lamp", default="prism", choices=("prism", "hull"), help="A9 R2: N taxi lamp: the N12-era prism (lamp_pts) or the convex housing hulled to the strut")
ap.add_argument("--lamp-lx", type=float, default=None, help="A9 R2 ladder: housing breadth lx (1.85; fallbacks 1.60, 1.40)")
ap.add_argument("--door-fill-u", type=float, default=0.0, help="A9 R3: N door/strut wedge fill aft face u (0 = none; 0.85; fallback 1.10), 45 deg bottom from (NX, 10.85)")
ap.add_argument("--stay-web-z0", type=float, default=None, help="A9 R4: W side-stay crotch hull web bottom body Z (10.34; fallback 10.14), top 11.60; None = no web")
ap.add_argument("--stock-aft", type=float, default=0.0, help="A8 fallback 1 (b): stock aft end move in u (-0.06: W 3.35 -> 3.29, B 7.60 -> 7.54)")
ap.add_argument("--land-v", type=float, default=0.90, help="A19.2 V01: stop lands trimmed to |v| <= LAND_V above the base/joint")
ap.add_argument("--land-base-z", type=float, default=4.58, help="A19.2: fore (over-travel) land full-width base top (print Z)")
ap.add_argument("--hang-joint-z", type=float, default=6.02, help="A19.2: hang land posts/lintel end (print Z)")
ap.add_argument("--hang-top-w", type=float, default=6.86, help="A19.2: W hang land core top (print Z); fallback 7.00")
ap.add_argument("--hang-top-b", type=float, default=6.62, help="A19.2: B hang land core top (print Z); fallback 7.00")
ap.add_argument("--seat-relief-v", type=float, default=0.10, help="A20.2: seat relief host-section lift v (fallback 0.15)")
ap.add_argument("--seat-relief-c", type=float, default=0.12, help="A20.2: seat relief mitre offset c (fallback 0.18); 0 = no relief")
ap.add_argument("--w-tenon-dy", type=float, default=-0.059, help="A20.2: W tenon (N12 part at and above the land) Y move, R hand (L by the mirror)")
A = ap.parse_args() if __name__ == "__main__" else ap.parse_args([str(BUILD / "tmp")])
LAND_V, LAND_BASE_Z, HANG_JOINT_Z = A.land_v, A.land_base_z, A.hang_joint_z     # A19.2
HANG_TOP = {"W": A.hang_top_w, "B": A.hang_top_b}

DROP = A.drop
CTL = set(A.ctl.split(",")) if A.ctl else set()
ZP = 3.50                     # pin centre (print)
PIN_D, PIN_V = 1.48, 1.55
EYE_V = 0.64
CHEEK = (1.04, 1.82)
SLOT_U, SLOT_V = 2.40, 0.95
BEAM_Z = (1.66, 4.30)
STOCK_TOP = 1.42 if "stock130" not in CTL else 1.30   # A3.4 control: STOCK_TOP 1.30 (a three-course catch gap 0.36)
EYE_BOX_U = 0.90 if "box122" not in CTL else 1.22    # A3.1: the eye hull box stays 0.90; box122 = the rejected B122 hull (control only)
STRAP_FOOT_U = A.strap_foot_u                         # A3.1 strap foot half-length (u)
W_CROWN_V = A.w_crown_v if "crown064" not in CTL else 0.64   # A3.2: W crown pieces narrowed to |v| <= W_CROWN_V; 0.64 = no-op control
W_CROWN_Z = (4.40, 4.64)                              # A3.2: on course boundaries (0.12 grid)
W_CROWN_U = (-3.00, -0.25)
PIN_FLAT_Z = A.pin_flat_z                             # A3.3: pin underside flat (print Z)
NECK_TOP = ZP + 2.50          # eye crown / neck top <= 2.50 above the pin
TYRE_D, TYRE_W, TYRE_RR = 7.00, 2.65, 0.70
RIM_R, DISC_T, DISH_D, HUB_R = 1.45, 0.80, 0.32, 0.525
AXLE_R = 0.60
G = dict(
    W=dict(Xs=167.875, Ys=31.14, Xpin=169.975, us=-2.10, Zg=7.674, axles=[-6.35, 2.15], stub=[2.15], row=3.375,
           rs=0.75, rcol=1.20, rc=1.05, hang=18.4, aft=(-1.10, 1.70), sock="WR"),
    B=dict(Xs=184.255, Xstrut=184.875, Ys=13.16, Xpin=186.355, us=-1.48, Zg=7.927, axles=[-10.60, -2.10, 6.40],
           stub=[-2.10], row=3.825, rs=0.80, rcol=1.325, rc=1.20, hang=12.0, aft=(-0.60, 1.70), sock="BR"))
G["W"]["bore"] = A.bore_w; G["B"]["bore"] = A.bore_b
G["W"]["dgl"] = A.gland_w; G["B"]["dgl"] = A.gland_b
OVER = A.over
PITCH = 9.86                  # stand pitch, deg
WD = (math.sin(math.radians(PITCH)), -math.cos(math.radians(PITCH)))   # world down in body (u, z)


def d_hang(kind, g=None):
    """pin centre - eye centre (leg frame) when the truck hangs on the stand: pin bears on the bore in the world-down direction"""
    g = (A.g_hang_w if kind == "W" else A.g_hang_b) if g is None else g
    return (g * WD[0], g * WD[1])


def d_table(kind, hand="R"):
    """pin centre - eye centre on the table: W floats centred; B pin top on bore top (eye lowered by e)"""
    return (0.0, 0.0) if kind == "W" else (0.0, eparam(kind, hand))


def leg_in_truck(poly, a, d):
    """leg (u,z) profile, eye-centred at (0,ZP), placed in the truck frame for relative angle a (truck front-down +) with pin
    offset d (pin - eye, leg frame)"""
    return rot2(affinity.translate(poly, -d[0], -d[1]), -a, (0, ZP))


def eparam(kind, hand):
    if kind == "W": return 0.0
    if hand == "L" and A.e_b_l is not None: return A.e_b_l
    return A.e_b


# ------------------------------------------------------------------ 2D leg profile (u, z), print frame
def leg2d(p, gland_p):
    od = p["bore"] + 1.24 + A.eye_od
    eye = unary_union([circ(0, ZP, od / 2), box(-EYE_BOX_U, BEAM_Z[0], EYE_BOX_U, ZP)]).convex_hull
    zf = z_foot(eye)
    if "nofoot" not in CTL and "box122" not in CTL:     # A3.1 strap foot under the unchanged 0.90 eye hull
        eye = unary_union([eye, box(-STRAP_FOOT_U, BEAM_Z[0], STRAP_FOOT_U, zf)])
    p["z_foot"] = zf
    neck = unary_union([circ(0, ZP, 1.0), box(p["us"] - p["rs"], NECK_TOP - 0.30, p["us"] + p["rs"], NECK_TOP)]).convex_hull
    cone_h = p["rcol"] - p["rs"]
    sl = box(p["us"] - p["rs"], NECK_TOP - 0.1, p["us"] + p["rs"], gland_p - cone_h)
    cone = Polygon([(p["us"] - p["rs"], gland_p - cone_h), (p["us"] + p["rs"], gland_p - cone_h),
                    (p["us"] + p["rcol"], gland_p), (p["us"] - p["rcol"], gland_p)])
    return unary_union([eye, neck]), unary_union([eye, neck, sl, cone]), od


def z_foot(eye, half=None):
    """A3.1: lowest z at which the eye hull's half-width (both sides) reaches STRAP_FOOT_U (bisection, 1e-5)"""
    half = STRAP_FOOT_U if half is None else half
    def w(z):
        x = eye.intersection(LineString([(-5, z), (5, z)]))
        if x.is_empty: return 0.0
        b = x.bounds; return min(-b[0], b[2])
    lo, hi = BEAM_Z[0], ZP
    if w(lo) >= half: return lo
    for _ in range(40):
        m = 0.5 * (lo + hi); lo, hi = (lo, m) if w(m) >= half else (m, hi)
    return round(hi, 4)


def sweep(poly, a0, a1, step=0.1, d=(0.0, 0.0)):
    n = max(2, int(math.ceil((a1 - a0) / step)) + 1)
    return unary_union([leg_in_truck(poly, a, d) for a in np.linspace(a0, a1, n)])


# ------------------------------------------------------------------ A20.2 conformal seat relief (removal only, G1 legs)
# Socket centres (body frame, R hand): W = the P2 socket centre (167.875, 31.140); B = (184.875, 13.160). Lands as seat_mains.py.
SEAT = dict(W=dict(land=17.875, xc=167.875, yc=31.140), B=dict(land=10.320, xc=184.875, yc=13.160))
_P1W = [None]


def p1f_white_host():
    """the seat_mains.py (51a7c7ab) B/N host: P1F white = p1f/m-padp/fore.3mf object 1 in the body frame (same source, same transform)"""
    if _P1W[0] is None:
        import re, zipfile
        P1F3 = BUILD / "p1f/m-padp/fore.3mf"
        NI = json.load(open(BUILD / "p1f/nose1-a3/nose-info.json"))
        spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
        RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"]); C = np.array(NI["C"])
        z = zipfile.ZipFile(P1F3); X = z.read("3D/Objects/object_1.model").decode()
        b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % 1, X, re.S).group(1); del X
        vt = np.array([" ".join(q) for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b)])
        f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
        uv, inv = np.unique(vt, return_inverse=True)
        P = (np.array([[float(x) for x in c.split()] for c in uv]) + C - OFF) @ RB.T
        _P1W[0] = md.Manifold(md.Mesh64(vert_properties=P, tri_verts=inv[f].astype(np.uint64)))
    return _P1W[0]


def seat_host(kind):
    """A20.2 host, cropped +-8 around the socket centre, Z land - 3.0 .. land + 9.0 (the seat_mains.py crop):
    W = KIT12 Wing-R.stl + P1F white; B = P1F white"""
    s = SEAT[kind]; land, xc, yc = s["land"], s["xc"], s["yc"]
    crop = md.Manifold.cube((16, 16, 12)).translate((xc - 8, yc - 8, land - 3.0))
    h = p1f_white_host() ^ crop
    if kind == "W": h = (tm2mf(KIT12 / "Wing-R.stl") ^ crop) + h
    return h


def seat_relief(m, host, land, xc, yc, v=0.10, c=0.12, half=2.25):
    """A20.2: removal only. Per 0.02 slab z in [land - 1.00, land): section(host, min(z + 0.01 + v, land - 0.01)) offset by c
    (mitre), clipped to |x - xc|, |y - yc| <= half, extruded z .. z + 0.02; the union is subtracted from the leg."""
    bb = box(xc - half, yc - half, xc + half, yc + half); parts = []
    for z in np.round(np.arange(land - 1.00, land, 0.02), 4):
        s = section(host, min(z + 0.01 + v, land - 0.01))
        if s.is_empty: continue
        r = s.buffer(c, join_style=2).intersection(bb)
        if not r.is_empty: parts.append(prism_xy(r, z, z + 0.02))
    rel = md.Manifold.batch_boolean(parts, md.OpType.Add) if parts else md.Manifold()
    return m - rel, rel


def seat_fix(m, kind):
    """A20.2 on a body-frame R-hand upper: W tenon moved by --w-tenon-dy (the part at and above the land), then the relief"""
    s = SEAT[kind]; land = s["land"]; dy = A.w_tenon_dy if kind == "W" else 0.0
    rec = dict(v=A.seat_relief_v, c=A.seat_relief_c, tenon_dy=dy, land=land, centre=(s["xc"], s["yc"]), half=2.25, removed=0.0)
    if abs(dy) < 1e-12 and A.seat_relief_c <= 0: return m, rec
    v0 = m.volume()
    if abs(dy) > 1e-12:
        top = m.trim_by_plane((0, 0, 1), land); bot = m.trim_by_plane((0, 0, -1), -land)
        rel = seat_relief(bot, seat_host(kind), land, s["xc"], s["yc"], A.seat_relief_v, A.seat_relief_c)[1] if A.seat_relief_c > 0 else md.Manifold()
        m = top.translate((0, dy, 0)) + (bot - rel)
    else:
        m, rel = seat_relief(m, seat_host(kind), land, s["xc"], s["yc"], A.seat_relief_v, A.seat_relief_c)
    rec["removed"] = v0 - m.volume(); rec["relief_vol"] = rel.volume() if not rel.is_empty() else 0.0
    return m, rec


# ------------------------------------------------------------------ N12 white uppers, body frame
def w_upper_body(p):
    """F11.1: N12 WR upper kept at and above Z 13.30 (high door, tenon, key, shoulder, drag brace); below: a Ø2.10 white strut,
    a <= 45 deg hull ramp into the door, the collar at the gland and the side stay re-added as a coaxial rod."""
    n12 = tm2mf(KIT12 / "WR-leg-upper__fixed__white.stl")
    Xs, Ys = p["Xs"], p["Ys"]
    Zt = 13.30
    top = n12.trim_by_plane((0, 0, 1), Zt)
    sec = section(n12, Zt + 0.001)
    main = max(sec.geoms if hasattr(sec, "geoms") else [sec], key=lambda g: g.distance(Point(Xs, Ys)) == 0 and g.area or 0)
    rmax = max(math.hypot(x - Xs, y - Ys) for x, y in main.exterior.coords)
    z0 = Zt - (rmax - p["rc"]) - 0.01
    ramp = md.Manifold.batch_hull([prism_xy(main, Zt - 0.002, Zt + 0.01), cyl_z(Xs, Ys, p["rc"], z0, z0 + 0.001)])
    zg = p["Zg"] + p["dgl"]
    strut = cyl_z(Xs, Ys, p["rc"], zg, z0 + 0.01)
    collar = cyl_z(Xs, Ys, p["rcol"], zg, zg + 0.35)
    # side stay: N12 axis X 167.875, Y = 28.864 - 0.93 (Z - 11.5), r 0.53 -> coaxial rod r 0.525 from the strut axis to Z 13.6
    k = -0.93
    za = 11.5 + (Ys - 28.864) / k
    a = np.array([Xs, Ys, za]); b = np.array([Xs, 28.864 + k * (13.6 - 11.5), 13.6])
    d = b - a; L = float(np.linalg.norm(d)); d /= L
    ang = math.degrees(math.acos(d[2]))
    rod = md.Manifold.cylinder(L, 0.525, 0.525, SEG).rotate((ang, 0, 0)).translate(tuple(a))   # +X rotation tilts +Z toward -Y
    m = top + ramp + strut + collar + rod; webm = None
    if A.stay_web_z0 is not None:   # A9 R4: hull web in the stay/strut crotch (body Z zw0..zw1)
        zw0, zw1 = A.stay_web_z0, 11.60
        web = md.Manifold.batch_hull([cyl_z(Xs, Ys, p["rc"], zw0, zw1), rod.trim_by_plane((0, 0, 1), zw0).trim_by_plane((0, 0, -1), -zw1)])
        webm = dict(zw0=zw0, zw1=zw1)
        m = m + web
    m, a20 = seat_fix(m, "W")     # A20.2 (2): tenon centred (dy), then the conformal seat relief
    return m, dict(z_keep=Zt, ramp_z0=z0, ramp_rmax=rmax, ramp_deg=math.degrees(math.atan2(rmax - p["rc"], Zt - z0)),
                   gland=zg, stay=dict(a=a.tolist(), b=b.tolist(), lean=ang), stay_web=webm, a20=a20)


def b_upper_body(p):
    """N12 BR upper, spigot bore filled; gland step moved by dgl (F2 fallback 1) by translating the lower 0.40 slab and
    extruding the section at the cut."""
    n12 = tm2mf(KIT12 / "BR-leg-upper__fixed__white.stl")
    X, Y = p["Xstrut"], p["Ys"]
    m = n12 + cyl_z(X, Y, 0.66, p["Zg"] - 0.001, 11.30)
    zg = p["Zg"]; d = p["dgl"]
    if abs(d) > 1e-9:
        zc = zg + 0.40
        lower = m.trim_by_plane((0, 0, -1), -zc)
        upper = m.trim_by_plane((0, 0, 1), zc)
        sec = section(m, zc + 0.001)
        if d < 0:
            fill = prism_xy(sec, zc + d - 0.001, zc + 0.001)
            m = upper + fill + lower.translate((0, 0, d))
        else:
            m = upper + lower.translate((0, 0, d)).trim_by_plane((0, 0, -1), -zc)
    m, a20 = seat_fix(m, "B")     # A20.2 (3): the conformal seat relief (B tenon unchanged)
    return m, dict(gland=zg + d, bore_fill=(0.66, 11.30), a20=a20)


# ------------------------------------------------------------------ main unit (print frame, R hand; L = mirror v)
def tyre(u, vc, outer_sign):
    """tyre (charcoal) and wheel disc (alloy) at axle u, row centre vc; the outward face is at vc + outer_sign*W/2"""
    r = TYRE_D / 2; h = TYRE_W / 2; q = TYRE_RR
    prof = unary_union([box(0, -h, r - q, h), box(0, -h + q, r, h - q), Point(r - q, h - q).buffer(q, 32), Point(r - q, -h + q).buffer(q, 32)])
    t = md.Manifold.revolve(cs_of(prof), SEG).rotate((-90, 0, 0))     # axis z -> y
    t = t.translate((u, vc, ZP))
    vo = vc + outer_sign * h
    vi = vo - outer_sign * DISC_T
    v0, v1 = sorted([vi, vo + outer_sign * 0.01])
    disc = cyl_v(u, ZP, RIM_R, v0, v1)                      # cut from the tyre
    disc_al = cyl_v(u, ZP, RIM_R, *sorted([vi, vo]))        # alloy, flush with the outward face
    d0, d1 = sorted([vo - outer_sign * (DISH_D + A.dish_dm), vo + outer_sign * 0.02])
    dish = cyl_v(u, ZP, RIM_R, d0, d1) - cyl_v(u, ZP, HUB_R + A.hub_dm / 2, d0 - 0.1, d1 + 0.1)
    return t, disc, dish, vo, disc_al


def main_unit(kind, hand="R"):
    p = G[kind]; e = eparam(kind, hand)
    gland_body = p["Zg"] + p["dgl"]
    gland_p = gland_body + DROP + e
    core, leg_all, od = leg2d(p, gland_p)
    # ---- leg (alloy): eye + neck slab, slider, cone; white upper
    bore = circ(0, ZP, p["bore"] / 2)
    eyeneck = core.difference(bore)
    if "eye_fill" in CTL: eyeneck = core
    if "eye_slit" in CTL: eyeneck = eyeneck.difference(box(-0.05, ZP, 0.05, ZP + 5))
    leg_al = prism_uz(eyeneck, -EYE_V, EYE_V)
    if kind == "W" and "nocrown" not in CTL and W_CROWN_V < EYE_V + 0.01 - 1e-9:   # A3.2: hidden local narrowing of the W crown
        for s_ in (1, -1):
            v0, v1 = sorted([s_ * W_CROWN_V, s_ * (EYE_V + 0.01)])
            leg_al -= md.Manifold.cube((W_CROWN_U[1] - W_CROWN_U[0], v1 - v0, W_CROWN_Z[1] - W_CROWN_Z[0])).translate((W_CROWN_U[0], v0, W_CROWN_Z[0]))
    if kind == "W" and "crown_slot" in CTL:   # A3.2 control: a planted enclosed 0.12 slot in the narrowed band (void rule)
        leg_al -= md.Manifold.cube((0.40, 0.12, W_CROWN_Z[1] - W_CROWN_Z[0] - 0.08)).translate((-1.30, -0.06, W_CROWN_Z[0] + 0.04))
    zbb = ZP - p["bore"] / 2
    if "strap_b100" in CTL:
        for s_ in (1, -1): leg_al -= md.Manifold.cube((4, 0.20, zbb)).translate((-2, *sorted([s_ * 0.50, s_ * 0.70])[:1], 0))
    if "strap5" in CTL: leg_al -= md.Manifold.cube((4, 2, BEAM_Z[0] + 0.12)).translate((-2, -1, 0))
    cone_h = p["rcol"] - p["rs"]
    leg_al += cyl_z(p["us"], 0, p["rs"], NECK_TOP - 0.10, gland_p - cone_h + 0.001)
    leg_al += cyl_z(p["us"], 0, p["rs"], gland_p - cone_h, gland_p, r1=p["rcol"])
    up_body, upinfo = (w_upper_body if kind == "W" else b_upper_body)(p)
    if kind == "W" and "ligament032" in CTL:   # a 0.32 wall hanging off the door root
        up_body += md.Manifold.cube((1.0, 0.32, 0.6)).translate((p["Xs"] - 2.6, p["Ys"] - 0.16, 12.0))
    if kind == "W" and "spindle_gap" in CTL:
        up_body -= md.Manifold.cube((6, 6, 0.13)).translate((p["Xs"] - 3, p["Ys"] - 3, 10.0))
    if kind == "W" and "n12_slab" in CTL:
        up_body = tm2mf(KIT12 / "WR-leg-upper__fixed__white.stl")
    xs = p["Xs"] if kind == "W" else p["Xstrut"]
    leg_wh = up_body.translate((-p["Xpin"], -p["Ys"], DROP + e)).trim_by_plane((0, 0, 1), gland_p)
    # ---- truck (alloy)
    ax = p["axles"]; u0, u1 = min(ax) - 0.90, max(ax) + 0.90
    beam = prism_xy(box(u0, -CHEEK[1], u1, CHEEK[1]), *BEAM_Z) if False else \
        md.Manifold.cube((u1 - u0, 2 * CHEEK[1], BEAM_Z[1] - BEAM_Z[0])).translate((u0, -CHEEK[1], BEAM_Z[0]))
    slot = md.Manifold.cube((2 * SLOT_U, 2 * CHEEK[0], 20)).translate((-SLOT_U, -CHEEK[0], -5))
    truck = beam - slot
    pin_r = PIN_D / 2
    pin = cyl_v(0, ZP, pin_r, -PIN_V, PIN_V)
    if "noflat" not in CTL:     # A3.3: 0.06 underside flat (sagitta) at PIN_FLAT_Z; the 2.84 course then holds no pin
        pin = pin.trim_by_plane((0, 0, 1), PIN_FLAT_Z)
    if "pin_bump" in CTL:       # A3.6 control: a real 0.15 bump on the pin underside (r 0.74 -> 0.89), inside the eye width
        pin += md.Manifold.cube((0.40, 2 * EYE_V - 0.10, 0.89 - (ZP - PIN_FLAT_Z) + 0.02)).translate((-0.20, -EYE_V + 0.05, ZP - 0.89))
    if "pin_sever" in CTL: pin = cyl_v(0, ZP, pin_r, -PIN_V, 0.90)      # one root cut: pin floats on one side
    if "pin_clip" in CTL: pin = cyl_v(0, ZP, pin_r, -PIN_V, CHEEK[0] + 0.005)   # one foot clipped to the cheek face
    if "pin_clip" in CTL or "pin_sever" in CTL:   # the clipped/severed foot leaves its socket empty in the cheek
        truck -= cyl_v(0, ZP, pin_r, CHEEK[0] + 0.005, PIN_V)
    truck += pin
    # lands (F4): boxes minus the exact sweep over the free range and the 0.25 dilated sweep away from the designed contact
    hang = p["hang"]
    over = OVER
    if "planted_stop" in CTL: hang = (12.50 if kind == "W" else 3.50) + PITCH
    if "table_contact" in CTL: over = 0.0
    dh, dt = d_hang(kind), d_table(kind, hand)
    dhc = d_hang(kind, (p["bore"] - PIN_D) / 2)          # CAD play extreme
    sw_h = unary_union([sweep(leg_all, over, hang, d=dh), sweep(leg_all, over, hang, d=dhc)])
    sw_t = sweep(leg_all, over, hang, d=dt)
    dil_t = sweep(leg_all.buffer(0.25, quad_segs=8), over + 5.0, hang - 7.0, d=dt)
    dil_h = unary_union([sweep(leg_all.buffer(0.25, quad_segs=8), over + 5.0, hang - 7.0, d=dd) for dd in (dh, dhc)])
    fbox = box(-3.60, BEAM_Z[1] - 0.05, -1.20, 6.60)
    abox = box(p["aft"][0], NECK_TOP - 0.50, p["aft"][1], 7.00)
    lands = {}
    dtc = (0.0, 0.0) if kind == "W" else (0.0, (p["bore"] - PIN_D) / 2)   # table play extreme, CAD gap
    sw_h0 = unary_union([sweep(leg_all, 0.0, hang, d=dh), sweep(leg_all, 0.0, hang, d=dhc)])
    # the over-travel stop bears only on the vertical slider face above the neck (z >= 6.05): vertical bearing play then
    # slides along the face instead of moving the stop angle; the sloped neck is kept 0.15 clear of the land
    leg_low = leg_all.intersection(box(-6, 0, 6, NECK_TOP + 0.05)).buffer(0.15, quad_segs=8)
    sw_low = unary_union([sweep(leg_low, over - 1.0, hang, d=dd) for dd in (dt, dh, dhc)])
    fbox = box(A.fbox_aft if kind == "W" else -3.60, BEAM_Z[1] - 0.05, -1.20, 6.90)   # A9 R1: W only (B sha-identical, A9.3)
    for nm, bx_, ex in (("over", fbox, unary_union([sw_t, sw_h0, sw_low])), ("hang", abox, unary_union([sw_h, sweep(leg_all, over, 3.0, d=dt)]))):
        g = bx_.difference(ex).difference(dil_t if nm == "over" else dil_h)
        g = max(g.geoms, key=lambda q: q.area) if hasattr(g, "geoms") else g
        lands[nm] = g
    if "no_hang_land" in CTL: lands["hang"] = Polygon()
    for nm, g in lands.items():
        if g.is_empty: continue
        truck += prism_uz(g, -CHEEK[1], CHEEK[1])
    # cheek humps carrying the hang land (cheek band only, never inside |v| < 1.04)
    ah = box(p["aft"][0], BEAM_Z[1] - 0.05, p["aft"][1], 7.00)
    if not lands["hang"].is_empty:
        hb = lands["hang"].bounds
        hump = box(hb[0], BEAM_Z[1] - 0.05, hb[2], hb[3])
        for s in (1, -1):
            v0, v1 = sorted([s * CHEEK[0], s * CHEEK[1]])
            truck += prism_uz(hump, v0, v1)
    # A19 (F4 conformance): the lands bear only at |v| <= 0.80; trim everything outside |v| <= LAND_V above the base/joint,
    # and lower the hang land to its contact + 0.26/0.28
    # (builder guard, recorded deviation: an empty land - the no_hang_land control - has no bounds, so its trims are skipped)
    ub_f = lands["over"].bounds if not lands["over"].is_empty else None
    ub_h = lands["hang"].bounds if not lands["hang"].is_empty else None
    VO = CHEEK[1] + 0.10
    for s in (1, -1):
        v0, v1 = sorted([s * LAND_V, s * VO])
        if ub_f is not None: truck -= prism_uz(box(ub_f[0] - 0.01, LAND_BASE_Z, ub_f[2] + 0.01, 7.20), v0, v1)
        if ub_h is not None: truck -= prism_uz(box(ub_h[0] - 0.01, HANG_JOINT_Z, ub_h[2] + 0.01, 7.20), v0, v1)
    if ub_h is not None: truck -= prism_uz(box(ub_h[0] - 0.01, HANG_TOP[kind], ub_h[2] + 0.01, 7.20), -VO, VO)
    a19 = dict(land_v=LAND_V, land_base_z=LAND_BASE_Z, hang_joint_z=HANG_JOINT_Z, hang_top=HANG_TOP[kind], vo=VO, ub_f=ub_f, ub_h=ub_h)
    # axles and wheels
    tyres = md.Manifold(); alloy_w = md.Manifold(); rims = []
    for ua in ax:
        stub = ua in p["stub"] and "through_axle" not in CTL
        for s in (1, -1):
            vc = s * p["row"]
            t, disc, dish, vo, disc_al = tyre(ua, vc, s)
            v_in = s * CHEEK[0] if stub else 0.0
            a0, a1 = sorted([v_in, vo - s * (DISH_D + A.dish_dm)])
            axl = cyl_v(ua, ZP, AXLE_R, a0, a1)
            dsc = disc_al - dish
            if "dishless" in CTL and ua == ax[0] and s == 1: dsc = disc_al
            if "flush325" in CTL: dsc = cyl_v(ua, ZP, 1.625, *sorted([vo - s * DISC_T, vo]))
            tyres += t - disc - axl
            if "flush325" in CTL: tyres -= dsc
            alloy_w += dsc + axl
            rims.append(dict(u=ua, v=vc, vo=vo, stub=stub))
    if "through_axle" in CTL:
        for ua in p["stub"]: alloy_w += cyl_v(ua, ZP, AXLE_R, -1.5, 1.5)
    truck += alloy_w
    # ---- stock (F1): Z 0..1.42 under the beam and strap, |v| <= 1.82, pulled forward (-u); grip 1.0 past the front tyre
    su0 = min(ax) - TYRE_D / 2 - 1.0
    s_aft = u1 + 0.30 + A.stock_aft     # A8 (b): aft end moved by --stock-aft (0 = the A3 stock)
    stock = md.Manifold.cube((s_aft - su0, 2 * CHEEK[1], STOCK_TOP)).translate((su0, -CHEEK[1], 0))
    if "stock_short" in CTL:    # A3.4 control: the stock shortened 1.00 at the beam's aft end
        stock = md.Manifold.cube((s_aft - 1.00 - su0, 2 * CHEEK[1], STOCK_TOP)).translate((su0, -CHEEK[1], 0))
    if "stock_short060" in CTL:   # A8.2 C-POCKET-OFF: the stock 0.60 short at the aft end, so the beam end overhangs the stock end
        stock = md.Manifold.cube((s_aft - 0.60 - su0, 2 * CHEEK[1], STOCK_TOP)).translate((su0, -CHEEK[1], 0))
    if "stock_obstacle" in CTL:   # a 0.30 post rising from the stock into the beam at mid-pull
        stock += md.Manifold.cube((0.30, 0.60, 0.40)).translate((0.5 * (su0 + u1), -0.30, STOCK_TOP - 0.05))
    if "tyre_lift" in CTL:   # first tyre lifted 0.24 off the bed (its bed flat removed)
        tyres -= md.Manifold.cube((TYRE_D, TYRE_W + 0.2, 0.24)).translate((ax[0] - TYRE_D / 2, p["row"] - TYRE_W / 2 - 0.1, -0.001))
    if "through_axle" in CTL: pass
    parts = dict(white=leg_wh, alloy=leg_al + truck, charcoal=tyres, stock=stock)
    if hand == "L":
        parts = {k: v.mirror((0, 1, 0)) for k, v in parts.items()}
    meta = dict(kind=kind, hand=hand, e=e, z_foot=p.get("z_foot"), strap_foot_u=STRAP_FOOT_U if "nofoot" not in CTL and "box122" not in CTL else None,
                eye_box_u=EYE_BOX_U, w_crown=dict(v=W_CROWN_V, z=W_CROWN_Z, u=W_CROWN_U) if kind == "W" and "nocrown" not in CTL else None,
                pin_flat_z=PIN_FLAT_Z if "noflat" not in CTL else None, stock_top=STOCK_TOP, gland_body=gland_body, gland_print=gland_p, od=od, bore=p["bore"],
                chrome=gland_p - NECK_TOP, neck_top=NECK_TOP, beam=(u0, u1), lands={k: (list(v.bounds) if not v.is_empty else None) for k, v in lands.items()},
                stock=(su0, s_aft), rims=rims, axle_z=ZP, fbox_aft=(A.fbox_aft if kind == "W" else -3.60), upper=upinfo, Xpin=p["Xpin"], Ys=p["Ys"] * (1 if hand == "R" else -1), us=p["us"],
                truck_alloy=truck, leg_alloy=leg_al, d_table_cad=dtc, d_hang=dh, d_hang_cad=dhc, d_table=dt, hang=hang, over=over, leg_all2d=leg_all.wkt, core2d=core.wkt, land2d={k: v.wkt for k, v in lands.items()}, a19=a19)
    return parts, meta


# ------------------------------------------------------------------ nose unit (body frame first, print = body + (-24.85, 0, DROP))
NX = 24.85 if "nose_x2520" not in CTL else 25.20
NOSE = dict(tyre_d=6.35, tyre_w=2.275, row=2.625, rr=0.60, rim_r=1.375, axle_r=0.60, rs=0.56, rcol=1.00, strut_r=0.85,
            chrome=4.00, land=19.875, ten=(2.05, 2.80), key=0.60, ten_top=24.10, shoulder=(2.85, 3.60, 0.60),
            lamp=(1.85, 0.70, 0.30))


def nose_unit():
    q = NOSE
    zt = -DROP                          # table, body Z
    zax = zt + q["tyre_d"] / 2          # axle body Z (1.375)
    # tyres + wheels
    tyres = md.Manifold(); alloy = md.Manifold(); rims = []
    for s in (1, -1):
        r = q["tyre_d"] / 2; h = q["tyre_w"] / 2; rq = q["rr"]
        prof = unary_union([box(0, -h, r - rq, h), box(0, -h + rq, r, h - rq), Point(r - rq, h - rq).buffer(rq, 32), Point(r - rq, -h + rq).buffer(rq, 32)])
        t = md.Manifold.revolve(cs_of(prof), SEG).rotate((-90, 0, 0)).translate((NX, s * q["row"], zax))
        vo = s * (q["row"] + h)
        disc = cyl_v(NX, zax, q["rim_r"], *sorted([vo - s * DISC_T, vo + s * 0.01]))
        disc_al = cyl_v(NX, zax, q["rim_r"], *sorted([vo - s * DISC_T, vo]))
        dish = cyl_v(NX, zax, q["rim_r"], *sorted([vo - s * (DISH_D + A.dish_dn), vo + s * 0.02])) - cyl_v(NX, zax, HUB_R + A.hub_dn / 2, -9, 9)
        if "dishless_n" in CTL and s == 1: dish = md.Manifold()
        axl = cyl_v(NX, zax, q["axle_r"], *sorted([0.0, vo - s * (DISH_D + A.dish_dn)]))
        tyres += t - disc - axl
        alloy += (disc_al - dish) + axl
        rims.append(dict(u=0.0, v=s * q["row"], vo=vo, stub=False))
    # yoke (alloy): rounded block over the axle between the tyres, |Y| <= 1.20, up to the axle + 1.20
    ytop = zax + 1.20
    if "yoke105" in CTL:   # A3.5 control: the r 1.05 yoke (first course an island 2.04 above the bed)
        yk = unary_union([circ(NX, zax, 1.05), box(NX - 0.85, zax, NX + 0.85, ytop)])
    else:                  # A3.5: hull from the axle to the yoke box; the yoke bottom is the axle bottom
        yk = unary_union([circ(NX, zax, q["axle_r"]), box(NX - 0.85, zax + 0.25, NX + 0.85, ytop)]).convex_hull
    alloy += prism_uz(yk, -A.yoke_y, A.yoke_y)
    gl = ytop + q["chrome"]
    cone_h = q["rcol"] - q["rs"]
    alloy += cyl_z(NX, 0, q["rs"], ytop - 0.05, gl - cone_h + 0.001) + cyl_z(NX, 0, q["rs"], gl - cone_h, gl, r1=q["rcol"])
    # white: gland collar, strut Ø1.70 to the shoulder, shoulder flange, tenon with the key chamfer, lamp, doors, drag brace
    wh = cyl_z(NX, 0, q["rcol"], gl, gl + 0.60) + cyl_z(NX, 0, q["strut_r"], gl + 0.55, q["land"] - q["shoulder"][2] + 0.01)
    sx, sy, sh = q["shoulder"]
    sh_poly = box(NX - sx / 2, -sy / 2, NX + sx / 2, sy / 2)
    zs0 = q["land"] - sh
    flare0 = zs0 - (math.hypot(sx / 2, sy / 2) - q["strut_r"])
    wh += md.Manifold.batch_hull([cyl_z(NX, 0, q["strut_r"], flare0, flare0 + 0.001), prism_xy(sh_poly, zs0, q["land"])])
    tx, ty = q["ten"]; k = q["key"]
    tpoly = Polygon([(NX - tx / 2 + k, -ty / 2), (NX + tx / 2, -ty / 2), (NX + tx / 2, ty / 2), (NX - tx / 2, ty / 2), (NX - tx / 2, -ty / 2 + k)])
    if "key180" in CTL:
        from shapely import affinity as af
        tpoly = af.rotate(tpoly, 180, origin=(NX, 0))
    wh += prism_xy(tpoly, q["land"] - 0.01, q["ten_top"])
    lx, lz, lt = q["lamp"]; zl = gl + 0.90; xf = NX - q["strut_r"]
    lamp_pts = [(xf + 0.15, zl), (xf - lt, zl + lt), (xf - lt, zl + lz + lt * 0), (xf + 0.15, zl + lz)]
    lamp_pts = [(xf + 0.15, zl - 0.0), (xf - lt, zl + lt), (xf - lt, zl + lz), (xf + 0.15, zl + lz)]
    if A.lamp == "hull":   # A9 R2: convex lamp housing, lens hulled to the strut (no ears, no wedge)
        if A.lamp_lx is not None: lx = A.lamp_lx
        face = prism_uz(Polygon([(xf - lt, zl + lt), (xf - lt + 0.001, zl + lt), (xf - lt + 0.001, zl + lz), (xf - lt, zl + lz)]), -lx / 2, lx / 2)
        wh += md.Manifold.batch_hull([face, cyl_z(NX, 0, q["strut_r"], zl - 0.35, zl + lz)])
    else:
        wh += prism_uz(Polygon(lamp_pts), -lx / 2, lx / 2)
    # leg doors |Y| 0.80-1.625, aft of the strut, Z 11.70-18.45, lower aft corner chamfered 45 deg
    dpoly = Polygon([(NX - 0.30, 11.70), (NX + 0.50, 11.70), (NX + 2.40, 13.60), (NX + 2.40, 18.45), (NX - 0.30, 18.45)])
    for s in (1, -1):
        dr = prism_uz(dpoly, *sorted([s * 0.80, s * 1.625]))
        dr = dr.trim_by_plane((0, -s / math.sqrt(2), 1 / math.sqrt(2)), (11.70 - 0.80) / math.sqrt(2))   # 45 deg door root in Y
        wh += dr
    if A.door_fill_u > 0:   # A9 R3: white aft fill between the door inner faces, 45 deg bottom, top at the door top 18.45
        uf = A.door_fill_u
        wh += prism_uz(Polygon([(NX, 10.85), (NX + uf, 10.85 + uf), (NX + uf, 18.45), (NX, 18.45)]), -0.81, 0.81)
    # forward drag brace (|Y| <= 0.425): from the strut front at Z 12.6-13.6 to the N12 top pad X 18.5-19.8 at Z 19.2-19.65
    br = Polygon([(NX - 0.60, 12.60), (NX - 0.60, 13.80), (19.80, 19.65), (18.50, 19.65), (18.50, 19.20)])
    wh += prism_uz(br, -0.425, 0.425)
    if "raked" in CTL:   # control: the N12 raked white leg (8.5 deg)
        wh = tm2mf(KIT12 / "N-leg__fixed__white.stl")
    parts = dict(white=wh, alloy=alloy, charcoal=tyres)
    meta = dict(axle=(NX, 0.0, zax), yoke_top=ytop, yoke=("r1.05" if "yoke105" in CTL else "hull(axle r %.2f, box +-0.85 from axle+0.25)" % q["axle_r"]) + " |Y|<=%.2f" % A.yoke_y, gland=gl, chrome=gl - ytop, land=q["land"], tenon=list(tpoly.bounds),
                tenon_poly=tpoly.wkt, ten_top=q["ten_top"], shoulder=list(sh_poly.bounds), lamp=dict(z=zl, size=q["lamp"], mode=A.lamp, lx=lx, lt=lt, lz=lz, xf=xf, strut_r=q["strut_r"], gl=gl, rcol=q["rcol"]), rims=rims, door_fill_u=A.door_fill_u, axle_z=zax + DROP,
                flare0=flare0, door=list(dpoly.bounds), brace=br.wkt)
    return parts, meta


UNITS = [("W", "R"), ("W", "L"), ("B", "R"), ("B", "L")]


def body_from_print(meta, m, which):
    """table pose (centred-on-pin print -> body): leg_body = print + (Xpin, Ys, -DROP - e); truck_body = print + (Xpin, Ys, -DROP)"""
    if which == "leg": return m.translate((meta["Xpin"], meta["Ys"], -DROP - meta["e"]))
    return m.translate((meta["Xpin"], meta["Ys"], -DROP))


if __name__ == "__main__":
    OUT = Path(A.out); (OUT / "stl/print").mkdir(parents=True, exist_ok=True); (OUT / "stl/body").mkdir(parents=True, exist_ok=True)
    build = dict(args=vars(A), units={})
    for kind, hand in UNITS:
        name = kind + hand
        parts, meta = main_unit(kind, hand)
        for c, m in parts.items():
            save(m, OUT / "stl/print" / ("%s__%s.stl" % (name, c)))
        # body frame, table pose: split leg/truck
        leg_al = meta.pop("leg_alloy"); tr_al = meta.pop("truck_alloy")
        if hand == "L": leg_al = leg_al.mirror((0, 1, 0)); tr_al = tr_al.mirror((0, 1, 0))
        save(body_from_print(meta, parts["white"], "leg"), OUT / "stl/body" / ("%s-leg__white.stl" % name))
        save(body_from_print(meta, leg_al, "leg"), OUT / "stl/body" / ("%s-leg__alloy.stl" % name))
        save(body_from_print(meta, tr_al, "truck"), OUT / "stl/body" / ("%s-truck__alloy.stl" % name))
        save(body_from_print(meta, parts["charcoal"], "truck"), OUT / "stl/body" / ("%s-truck__charcoal.stl" % name))
        nb = {c: len(bodies(m)) for c, m in parts.items()}
        allm = parts["white"] + parts["alloy"] + parts["charcoal"]
        meta["bodies_per_colour"] = nb; meta["bodies_functional"] = len(bodies(allm)); meta["bodies_with_stock"] = len(bodies(allm + parts["stock"]))
        build["units"][name] = meta
        info("UNIT %s e %.3f gland_print %.3f chrome %.3f bodies %s functional %d (+stock %d) lands %s" % (
            name, meta["e"], meta["gland_print"], meta["chrome"], nb, meta["bodies_functional"], meta["bodies_with_stock"], meta["lands"]))
    parts, meta = nose_unit()
    for c, m in parts.items():
        save(m.translate((-NX, 0, DROP)), OUT / "stl/print" / ("N__%s.stl" % c))
        save(m, OUT / "stl/body" / ("N__%s.stl" % c))
    allm = parts["white"] + parts["alloy"] + parts["charcoal"]
    meta["bodies_functional"] = len(bodies(allm)); meta["bodies_per_colour"] = {c: len(bodies(m)) for c, m in parts.items()}
    build["units"]["N"] = meta
    info("UNIT N axle %s gland %.3f chrome %.3f bodies %d" % (meta["axle"], meta["gland"], meta["chrome"], meta["bodies_functional"]))
    (OUT / "build.json").write_text(json.dumps(build, indent=1, default=str))
