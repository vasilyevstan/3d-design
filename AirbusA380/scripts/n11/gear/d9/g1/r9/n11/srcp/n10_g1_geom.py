#!/usr/bin/env python3
"""N10 G1 gear geometry (ruling N10 §2-§3.6, amendment B1). Body frame 1:200: X aft, Y starboard, Z up (table pose).

Parts: 4 split bogies (G0 builder + B1 W stop), 4 main legs as F-L pairs (alloy lower printed flat with the eye
vertical, white upper printed upright on the gland face, keyed D-spigot), NLG printed whole upright (two colour
volumes), 2 NLG wheels. Tenons are the delivered socket profiles (air/sockets/sockets.json) inset 0.10/side.
"""
import json
import math, os, json
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

HERE = Path(__file__).resolve().parent
R = HERE.parents[3]
sys.path.insert(0, str(R / "src"))
import n10_g0_geom as G                    # noqa: E402

SEG = 96
TYRE = G.TYRE
# N11 item hooks: R11/items/g*.py build(parts, cfg) registers callables in HOOKS (env N11_ITEMS=g1,g2,... loads them at the
# end of this module). No hook registered (or HOOKS_ON[0] False, used for the C1 controls) = N10 r9/e geometry, byte-identical.
HOOKS = {}
HOOKS_ON = [True]


def hook(name):
    return HOOKS.get(name) if HOOKS_ON[0] else None
# r6: pinned copy of sockets v4 (B10-G1 key 1.20, B8 N axis X 27.490) in r6/pin; G1_SOCK_DIR=r6/pin/v3 for the 0.88 control
SOCK_DIR = Path(os.environ.get("G1_SOCK_DIR", str(HERE.parent / "pin")))
SOCKETS = json.loads((SOCK_DIR / "sockets.json").read_text())["sockets"]
DEP_FORE = json.loads((SOCK_DIR / "deposited-fore.json").read_text())
DEP_WING = json.loads((SOCK_DIR / "deposited-wings.json").read_text())
# r6: airframe meshes with the B8 bay (aft wall 29.20) and the v4 sockets
AIR_NPZ = Path(os.environ.get("G1_AIR_NPZ", str(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10") / "air" / "a2" / "b10" / "n10v4.npz")))
FLANGE_M = float(os.environ.get("G1_FLANGE_M", "0.30"))     # r6 B10-G2: flange = deposited mouth outline + 0.30
FLANGE_CH = 0.10                                              # flange lower edge chamfer
DOOR_XMAX = 28.87                                             # r6d: N leg-side door aft limit (bay aft wall 29.20 - 0.33)
NOSE_STRAIGHT = os.environ.get("G1_NOSE_KNEE", "0") != "1"    # r6 B8: one straight strut on the 8.5 deg axis
ZPIV = 3.50
LEG = dict(
    W=dict(Xs=167.875, Ys=31.14, Xpin=169.975, Zg=7.674, Zl=17.875, dc=2.15, dp=1.45, z_ax=0.40, sdx=-2.10,
           foot=1.90, sock="WR"),
    B=dict(Xs=184.875, Ys=13.16, Xpin=186.355, Zg=7.927, Zl=10.32, dc=2.40, dp=1.55, z_ax=0.45, sdx=-1.48,
           foot=1.90, sock="BR"))
COLLAR_R, COLLAR_H = 1.60, 0.75
SOCK_CL, TIP_GAP = 0.10, 0.30
# r5 (B6 D1 mouth coverage): leg shoulder footprint = hull(socket mouth outline + SHOULDER_M, r4 collar disc), top trimmed
# SKIN_GAP under the N9 skin wherever the skin is below the land (shoulder only; the tenon is untouched)
SHOULDER_M, SKIN_GAP = 0.30, 0.10   # r5b: 0.25 -> 0.30 (W mouth 0.191 deposited, Y-quantised wing socket)
# r5 likeness (critic toy cue): tyre shoulder round, main 530 mm section -> r 0.70, nose 455 mm -> r 0.60 (same ratio)
TYRE_RR, NOSE_RR = 0.70, 0.60
BOSS_IN = float(os.environ.get("G1_BOSS_IN", "0.06"))   # r6: B pivot boss arc below the trimmed beam face
STUB_IN_BAND = os.environ.get("G1_STUB_IN_BAND", "1") == "1"   # r5 (B6 D2 fallback, B only): stub inside the beam band
SPIG = dict(W=dict(r=0.45, flat=0.30, L=3.20), B=dict(r=0.50, flat=0.35, L=3.20))
SPIG_CL, SPIG_END = 0.10, 0.10
LINK_W, LINK_T, BTA_D = 0.70, 0.94, 0.70
LINK_CAP_DZ = float(os.environ.get("G1_LINK_CAP_DZ", "0.20"))   # r9/d: link cap top below the gland plane
# r9/d rod-top trim (conductor ruling): the B strut rod's sub-bead top ridge (lower print layer 1.16-1.28) is cut back
# ROD_RIDGE_DZ below the gland plane, same fix class as the link cap
ROD_RIDGE_Z = {"B": 1.16}
ROD_RIDGE_DZ = float(os.environ.get("G1_ROD_RIDGE_DZ", "0.20"))
BRACE = dict(W_drag=0.94, W_stay=1.06, B_drag=0.94)
END_GAP = 0.20
R4W_D = 0.78                               # W stop: paddle-tail lower face / pad top offset below the pin line (G0 d 0.60)
R4W = dict(pad_arc=0.0, pad_xc=None, pad_x0=5.10)   # r4 attempt 2: pad starts at x 5.10 (deposited contact arm >= 5.20)       # pad top: 0 = inclined flat (pad_inc), >0 = convex arc of that radius, apex x pad_xc
# r8 B13 s1.1: N strut Ø2.15 -> Ø1.70 (r 0.85) on the unchanged 8.5 deg axis; gland (the Ø2.50 collar at Z 7.2-8.0) -> Ø2.00
NOSE = dict(X=24.70, Z=3.175, rake=8.5, rake_up=1.5, knee=(11.20, 12.60), wheel_d=6.35, wheel_w=2.275, wheel_y=2.625, hub=2.80, cyl=1.70, pis=1.12,
            s_gland=3.41, collar=(3.785, 5.285, 2.00), lamp=dict(s0=4.254, W=1.875, H=0.6875, D=0.625, a_out=-1.875, a_in=-0.70),
            Zl=19.875, axle_d=1.20, axle_zp=0.45, foot_w=2.60, stub=3.10)
# r8 B13 s1.2 torque link (alloy, plane Y=0, aft; (s, n) along / aft of the axis) and s1.3 forward drag brace (white)
# t 0.95 (B13 says 0.70): 0.70 gives only 0.387 mm2 at n >= 0.60 at s 2.0 / 3.8, failing G-NLG-TLINK >= 0.50
NTL = dict(low=(1.05, 0.0), apex=(3.05, 1.40), up=(4.28, 0.0), w=0.80, t=0.95, s_max=4.33)
NBR = dict(s=8.0, deg=38.0, d=0.85, gap=0.19)
NTL.update(json.loads(os.environ.get("G1_NTL", "{}")))    # controls only (e.g. {"apex": [2.55, 1.40]})
NBR.update(json.loads(os.environ.get("G1_NBR", "{}")))    # controls only (e.g. {"gap": -0.11} / {"deg": 50})
# r8 B13 s1.1 doors: outer face |Y| 1.625 kept, inner face 0.80 (fused 0.05 into r 0.85) -> 0.825 thick
NDOOR = dict(y_in=0.80, y_out=1.625)
# r8 B13a s1: N flange = full B10 flange (no auto clip) hull discs r PUSH_R about every challenger-method mouth point with
# m < 0.30 and the two witnesses; flare start solved so every flare face is <= 45 deg from body vertical
B13A = json.loads((HERE / "n10_g1_b13a.json").read_text()) if (HERE / "n10_g1_b13a.json").exists() else None
FLARE_MAX_DEG = float(os.environ.get("G1_FLARE_DEG", "45.0"))
FLARE_Z0 = os.environ.get("G1_FLARE_Z0")      # control: force the flare start (e.g. 18.50 must fail the 45 deg gate)
NOSE_ZOFF = NOSE["Z"] - NOSE["axle_zp"]    # body Z of the NLG print bed


def to_cs(g):
    return G.to_cs(g)


def slab(g, z0, z1):
    return G.slab(g, z0, z1)


def circle(c, r, n=SEG):
    return Point(c).buffer(r, quad_segs=n // 4)


def frame(z):
    z = np.asarray(z, float) / np.linalg.norm(z)
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(a, z); x /= np.linalg.norm(x)
    return x, np.cross(z, x), z


def rod(p0, p1, r, n=48):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    x, y, z = frame(p1 - p0)
    return md.Manifold.cylinder(L, r, r, n).transform(np.c_[x, y, z, p0])


def cut_above(m, p0, n, size=60.0):
    """remove the part of m on the +n side of the plane through p0"""
    x, y, z = frame(n)
    c = md.Manifold.cube((size, size, size), True).translate((0, 0, size / 2))
    return m - c.transform(np.c_[x, y, z, np.asarray(p0, float)])


def bed_clip(m):
    return m ^ md.Manifold.cube((2000, 2000, 500)).translate((-1000, -1000, 0))


def affine(m, M):
    return m.transform(np.asarray(M, float)[:3, :4])


# ------------------------------------------------------------------ skin (N9 x1.25 airframe)
class Skin:
    def __init__(self):
        import trimesh
        d = np.load(AIR_NPZ)
        self.m = {}
        for k in ("Wing-R", "Wing-L", "Fuselage-1"):
            a = d[k]
            self.m[k] = trimesh.Trimesh(a.reshape(-1, 3), np.arange(len(a) * 3).reshape(-1, 3), process=True)

    def z(self, host, x, y):
        loc, _, _ = self.m[host].ray.intersects_location([(x, y, 0.0)], [(0, 0, 1.0)])
        return float(np.min(loc[:, 2]))

    def plane(self, host, x, y, h=0.45):
        """skin Z at (x, y) and the outward (downward) unit normal of the local plane fit"""
        P = [(x + i * h, y + j * h, self.z(host, x + i * h, y + j * h)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        P = np.array(P)
        A = np.c_[P[:, 0] - x, P[:, 1] - y, np.ones(len(P))]
        (a, b, c), *_ = np.linalg.lstsq(A, P[:, 2], rcond=None)
        n = np.array([a, b, -1.0]); n /= np.linalg.norm(n)     # pointing down/out of the skin underside
        return float(c), n


# ------------------------------------------------------------------ bogie (G0 conventions, B1 W stop)
def params(gear, **kw):
    ex = dict(b1=(gear == "W"), pad_x0=4.40, pad_x1=5.30, pad_inc=4.0, lens_m=0.20, bta_ext=0.0,
              lens_lo=-1.0, lens_hi=None, pad_arc=0.0, pad_xc=None, ch_r=None,
              # r6 B10-G3: BLG beam lower face 0.15 up (CAD -1.30) outside the pivot round and the axle bosses
              beam_lo=(None if gear == "W" else float(os.environ.get("G1_BEAM_LO", "-1.30"))))
    if gear == "W":
        # r4 (B1 option a): contact moved to the lens tip, d 0.80; lens over the gated poses -1..20 deg (hang band 17.5-19.5)
        ex.update(dict(dict(pad_x0=4.60, pad_x1=5.70, lens_hi=20.0, ch_r=3.00), **R4W))
        ex.update(json.loads(os.environ.get("R4W_OVR", "{}")))
        kw.setdefault("d", R4W_D)
    for k in list(kw):
        if k in ex:
            ex[k] = kw.pop(k)
    p = G.params(gear, **kw)
    p.update(ex); p.update(LEG[gear])
    return p


def lens(p):
    xa = p["axles"][-1] - p["pin_off"]
    Rl = TYRE["d"] / 2 - p["lens_m"]
    g = None
    lo = p["lens_lo"]
    hi = p["lens_hi"] if p["lens_hi"] is not None else G.stop_geo(p) + 1.5
    for a in list(np.arange(lo, hi, 0.5)) + [hi]:
        t = math.radians(a)
        c = circle((xa * math.cos(t), xa * math.sin(t)), Rl)
        g = c if g is None else g.intersection(c)
    return g


def chamfer(p, g):
    """B1 beam-tail chamfer: 45 deg flat across the lower-aft corner, ch_r from the aft axle (tyre disc r 3.50)"""
    if not p.get("ch_r"):
        return g
    xa = p["axles"][-1] - p["pin_off"]
    n = np.array([math.sqrt(0.5), -math.sqrt(0.5)]); t = np.array([n[1] * -1, n[0]])
    c = np.array([xa, 0.0]) + p["ch_r"] * n
    half = Polygon([c + 20 * t, c - 20 * t, c - 20 * t - 20 * n, c + 20 * t - 20 * n])
    return g.intersection(half)


def paddle_outline(p):
    th = math.radians(G.stop_geo(p))
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    lo, hi = -p["d"], -p["d"] + p["tail_t"]
    L = 6.2 if p["b1"] else p["arm"] + p["pad_len"] + 0.40
    tail = Polygon([lo * n, L * u + lo * n, L * u + hi * n, hi * n])
    if p["b1"]:
        tail = tail.intersection(lens(p))
    boss = circle((0, 0), p["boss_d"] / 2)
    bar = LineString([(0, 0), (p["sdx"], p["foot"])]).buffer(0.80, cap_style="round")
    return sh.union_all([tail, boss, bar])


def paddle_profile(p):
    g = paddle_outline(p).difference(circle((0, 0), p["eye_d"] / 2))
    if p["eye_cut"] > 0:
        g = g.difference(box(-p["eye_cut"] / 2, -10, p["eye_cut"] / 2, 0))
    return g


def pad_poly(p):
    d = p["d"]
    if p["b1"]:
        x0, x1 = p["pad_x0"], p["pad_x1"]
        top1 = -d + p["pad_extra"]
        top0 = top1 - (x1 - x0) * math.tan(math.radians(p["pad_inc"]))
        q = Polygon([(x0, -d - 1.10), (x1, -d - 1.10), (x1, top1), (x0, top0)])
        if p.get("pad_arc", 0.0) > 0:
            rho, xc = p["pad_arc"], p["pad_xc"]
            xs = np.linspace(x0, x1, 61)
            zt = [top1 - rho + math.sqrt(max(rho * rho - (x - xc) ** 2, 0.0)) - max(abs(x - xc) - rho, 0.0) for x in xs]
            q = Polygon([(x0, -d - 1.10), (x1, -d - 1.10)] + list(zip(xs[::-1], zt[::-1])))
        xa = p["axles"][-1] - p["pin_off"]
        return chamfer(p, q.intersection(circle((xa, 0), TYRE["d"] / 2 - p["lens_m"])))
    return box(p["arm"], -d - 1.10, p["arm"] + p["pad_len"], -d + p["pad_extra"])


def b_profiles(p):
    xa = [a - p["pin_off"] for a in p["axles"]]
    zlo, zhi = p["band"]
    if not p["b1"] and p.get("beam_lo") is not None:
        zlo = p["beam_lo"]          # geometry only: the gated band (p["band"]) is unchanged
    d, c = p["d"], p["clr"]
    if p["b1"]:
        x_end = p["pad_x1"] + 0.40
        tb = box(min(xa[-1], 0.0), -d - 1.10, x_end, -d + 0.40)
        tb = chamfer(p, tb.intersection(sh.union_all([box(-30, -30, xa[-1], 30), circle((xa[-1], 0), TYRE["d"] / 2 - p["lens_m"])])))
    else:
        x_end = p["arm"] + p["pad_len"] + 0.20
        tb = box(min(xa[-1], 0.0), -d - 1.10, x_end, -d + 0.40)
        if STUB_IN_BAND:
            # r5 B6 D2 fallback: below the band the stub lives only inside the aft tyre disc (r 3.50 - lens_m)
            tb = tb.intersection(sh.union_all([box(-30, zlo, 30, 30), circle((xa[-1], 0), TYRE["d"] / 2 - p["lens_m"])]))
    pivc = circle((0, 0), p["piv_r"])
    if not p["b1"] and p.get("beam_lo") is not None and BOSS_IN > 0:
        # r6 B10-G3 (2nd step): below the trimmed beam face the pivot boss arc is CAD r piv_r - BOSS_IN, so its deposited
        # edge (measured overshoot ~0.06-0.07 at -32 deg) stays inside the ruled pivot round r 2.75 (+0.05)
        pivc = pivc.intersection(box(-30, zlo, 30, 30)).union(circle((0, 0), p["piv_r"] - BOSS_IN))
    cheek = sh.union_all([box(xa[0], zlo, xa[-1], zhi), pivc, tb] +
                         [circle((x, 0), p["hub_r"]) for x in xa])
    po = paddle_outline(p)
    if p["closed"]:
        slot = sh.union_all([affinity.rotate(po.buffer(0.02), -a, origin=(0, 0))
                             for a in np.arange(0.0, G.stop_geo(p) + 1e-6, 0.25)])
    else:
        po = po.buffer(c)
        sweep = [affinity.rotate(po, -a, origin=(0, 0)) for a in np.arange(p["open_deg"], G.stop_geo(p) + 1e-6, 0.5)]
        xp0, xp1 = (p["pad_x0"], p["pad_x1"]) if p["b1"] else (p["arm"], p["arm"] + p["pad_len"])
        top = [box(0.0, -d, x_end + 3, 12), box(0.0, -d - c, xp0, 12), box(xp1, -d - c, x_end + 3, 12)]
        slot = sh.union_all(sweep + top)
    mate = sh.union_all([cheek.difference(slot), pad_poly(p).intersection(cheek.buffer(0.3))])
    mate_top = mate.difference(circle((0, 0), p["dam_d"] / 2))
    return cheek, mate, mate_top, xa


def half(p, which, s, cx, cy):
    """bogie half, print frame (outer tyre face on the bed). Returns {alloy, charcoal}."""
    cheek, mate, mate_top, xa = b_profiles(p)
    W, Zc, Zt = TYRE["w"], p["Zc"], p["Zt"]
    T = lambda g: G.to_print_b(g, s, cx, cy)
    m = slab(T(cheek), W - 0.001, Zc)
    m += slab(T(mate), Zc - 0.001, Zt - p["dam_depth"])
    m += slab(T(mate_top), Zt - p["dam_depth"] - 0.001, Zt)
    Rt = TYRE["d"] / 2
    x_edge = xa[-1] + Rt * 0.985
    H = 40.0
    q = Polygon([(cx + x_edge, W - 0.01), (cx + 80, W - 0.01), (cx + 80, W + 30), (cx + x_edge + 30.01, W + 30)])
    m -= md.Manifold.extrude(to_cs(q), H).rotate((90, 0, 0)).translate((0, cy + H / 2, 0))
    dp = (p["dpin_x"] - p["pin_off"], -0.55)
    if which == "A":
        top = Zc + 2 * p["mate"] + p["hole_depth"] - p["tip_gap"]
        m += G.cyl((cx, cy), p["axle_d"] / 2, Zc - 0.001, top - p["tip_ch"])
        m += G.cyl((cx, cy), p["axle_d"] / 2, top - p["tip_ch"] - 0.001, top, p["axle_d"] / 2 - p["tip_ch"])
        m += slab(T(G.dshape(dp, p["dpin_d"], p["dpin_flat"])), Zt - 0.001, Zt + p["dpin_len"])
    else:
        m -= G.cyl((cx, cy), p["hole_d"] / 2, Zc - p["hole_depth"], Zc + 0.5)
        m -= slab(T(G.dshape(dp, p["dpin_d"] + 2 * p["dpin_clr"], p["dpin_flat"] + p["dpin_clr"])),
                  Zt - p["dpin_len"] - 0.15, Zt + 0.5)
    tyres = hubs = envs = None
    hw = hook("main_wheel")                     # N11 G1: (alloy rim solid, alloy envelope cut from the tyre) per axle
    for x in xa:
        t = rtyre((x + cx, cy), Rt, W, TYRE_RR)
        if hw:
            hd, he = hw((x + cx, cy))
        else:
            hd = he = G.cyl((x + cx, cy), TYRE["hub"] / 2, 0.0, 0.44)
        tyres = t if tyres is None else tyres + t
        hubs = hd if hubs is None else hubs + hd
        envs = he if envs is None else envs + he
    hb = hook("brake")                          # N11 M2: alloy brake discs on the braked axles (cheek band, coaxial)
    if hb:
        bd = hb(p, xa, cx, cy)
        if bd is not None:
            m += bd
    beam = m - tyres
    return dict(alloy=beam + hubs, charcoal=tyres - envs)


# ------------------------------------------------------------------ main legs, F-L
def lower_map(p, cx, cy):
    """R-hand lower-leg print frame -> body: X = Xp - cx + Xpin, Y = Zp + Ym - t/2, Z = -(Yp - cy) + ZPIV"""
    t = p["paddle"]
    Ym = p["Ys"] + t / 2 - p["z_ax"]
    return np.array([[1, 0, 0, -cx + p["Xpin"]], [0, 0, 1, Ym - t / 2], [0, -1, 0, cy + ZPIV], [0, 0, 0, 1]], float), Ym


def lower_leg(p, cx, cy, skin=None):
    """alloy lower leg, R hand, print frame (bed = inboard paddle face, eye axis vertical)."""
    t, zax, sdx = p["paddle"], p["z_ax"], p["sdx"]
    P = lambda x, z: (x + cx, -z + cy)
    g = affinity.translate(affinity.scale(paddle_profile(p), 1.0, -1.0, origin=(0, 0)), cx, cy)
    m = slab(g, 0.0, t)
    Zg_rel = p["Zg"] - ZPIV
    rp = p["dp"] / 2
    rodm = rod((sdx + cx, -p["foot"] + cy, zax), (sdx + cx, -Zg_rel + cy, zax), rp, 64)
    zr = ROD_RIDGE_Z.get(p["gear"])
    if zr is not None and ROD_RIDGE_DZ > 0:
        # the ridge's end bead overshot the gland plane by ~0.097 into the upper's gland annulus; only the rod above print
        # z zr within ROD_RIDGE_DZ of the gland plane is removed (spigot, tenon and seating datum unchanged)
        rodm -= md.Manifold.cube((2 * rp + 2.0, ROD_RIDGE_DZ + 1.0, 5.0)).translate((sdx + cx - rp - 1.0, -Zg_rel + cy - 1.0, zr))
    m += rodm
    sp = SPIG[p["gear"]]
    spg = rod((sdx + cx, -Zg_rel + 0.001 + cy, zax), (sdx + cx, -(Zg_rel + sp["L"]) + cy, zax), sp["r"], 48)
    spg -= md.Manifold.cube((4, sp["L"] + 1, 2)).translate((sdx + cx - 2, -(Zg_rel + sp["L"]) + cy - 0.5, zax + sp["flat"]))
    m += spg
    up = (sdx - rp + 0.10, Zg_rel - 0.25)
    lo_ = (sdx - rp + 0.10, p["foot"] + 0.55)
    hl = hook("mlink")                           # N11 M1: callable(p) -> dict(a=apex offset from sdx, w=link width, boss=apex boss dia)
    if hl:
        m1 = hl(p)
        apex = (sdx - m1["a"], (up[1] + lo_[1]) / 2)
        if "w_lo" in m1:                         # M1-v2: two buffered segments (upper arm w, lower arm w_lo with its round cap at lo)
            links = LineString([P(*up), P(*apex)]).buffer(m1["w"] / 2, cap_style="round", join_style="round").union(
                LineString([P(*apex), P(*lo_)]).buffer(m1["w_lo"] / 2, cap_style="round", join_style="round"))
        else:
            links = LineString([P(*up), P(*apex), P(*lo_)]).buffer(m1["w"] / 2, cap_style="round", join_style="round")
        links = links.union(Point(P(*apex)).buffer(m1["boss"] / 2, quad_segs=24))
    else:
        m1 = None
        apex = (sdx - 1.55, (up[1] + lo_[1]) / 2)
        links = LineString([P(*up), P(*apex), P(*lo_)]).buffer(LINK_W / 2, cap_style="round", join_style="round")
    # r9/c ASM fix: the round upper cap reached Zg_rel + 0.10 into the upper's gland face; cut it flush at the gland plane
    # r9/d (challenger r2): the flush cut still deposits 0.0025-0.0047 mm3 into the printed gland face (bead end-cap);
    # the external link cap alone is cut LINK_CAP_DZ below the gland plane (strut, spigot and upper leg unchanged)
    links = links.intersection(box(-1e3, -(Zg_rel - LINK_CAP_DZ) + cy, 1e3, 1e3))
    m += slab(links, 0.0, LINK_T)
    tip = (-4.60, 1.85 - p["bta_ext"])
    root = (sdx - rp + 0.15, Zg_rel - 0.95)
    hb = hook("bta")                             # N11 G6: stepped BTA (print frame, same root/tip)
    if hb:
        bta_m, bta_info = hb(P, root, tip, slab)
        m += bta_m
    else:
        m += slab(LineString([P(*root), P(*tip)]).buffer(BTA_D / 2, cap_style="round"), 0.0, BTA_D)
        bta_info = None
    info = dict(Zg_rel=Zg_rel, links=dict(up=up, apex=apex, lo=lo_), bta=dict(root=root, tip=tip, d=BTA_D))
    if bta_info:
        info["bta"]["n11_g6"] = bta_info
    if m1:
        info["links"]["n11_m1"] = dict(m1, sdx=sdx, cx=cx, cy=cy, cut_z=Zg_rel - LINK_CAP_DZ, t=LINK_T)
    if p["gear"] == "B" and skin is not None:
        M, Ym = lower_map(p, cx, cy)
        Minv = np.linalg.inv(M)
        # drag brace strap in the body XZ plane at the bed layer: piston -> knee -> belly end
        root_b = (p["Xs"] - rp + 0.20, 6.0)
        knee = (182.20, 8.84)
        Ybr = Ym - t / 2 + BRACE["B_drag"] / 2
        zs, nrm = skin.plane("Fuselage-1", 180.50, Ybr)
        end = (180.50, zs - END_GAP)
        v = np.subtract(end, knee); v = v / np.linalg.norm(v)
        endx = (end[0] + 0.8 * v[0], end[1] + 0.8 * v[1])
        pts = [Minv @ np.array([x, Ym - t / 2, z, 1.0]) for (x, z) in (root_b, knee, endx)]
        strap = LineString([(q[0], q[1]) for q in pts]).buffer(BRACE["B_drag"] / 2, cap_style="flat", join_style="round")
        br = slab(strap, 0.0, BRACE["B_drag"])
        pe = Minv @ np.array([end[0], Ybr, end[1], 1.0])
        ne = Minv[:3, :3] @ (-nrm)
        br = cut_above(br, pe[:3], ne)
        m += br
        info["b_brace"] = dict(root=root_b, knee=knee, end=(end[0], Ybr, end[1]), skin_z=zs, normal=nrm.tolist())
    return bed_clip(m), info


def socket_poly(name):
    return Polygon(SOCKETS[name]["profile_xy"]).buffer(0)


def rtyre(c, Rt, W, rr, n=16):
    """tyre with both shoulders rounded rr (revolved (r, z) profile), outer face on z = 0, axis vertical at c"""
    pts = [(0.0, 0.0)]
    pts += [(Rt - rr + rr * math.cos(a), rr + rr * math.sin(a)) for a in np.linspace(-math.pi / 2, 0.0, n + 1)]
    pts += [(Rt - rr + rr * math.cos(a), W - rr + rr * math.sin(a)) for a in np.linspace(0.0, math.pi / 2, n + 1)]
    pts += [(0.0, W)]
    return md.Manifold.revolve(md.CrossSection([pts]), 128).translate((c[0], c[1], 0.0))


def mouth_outline(name):
    """B10-G2: deposited socket-mouth outline at the mouth layer (sockets v4) in the R-hand body frame, united with the
    mirrored L-hand mouth (the L legs are mirrors) and the CAD profile"""
    def fore(s):
        d = DEP_FORE[s]; c = d["centre"]; z0 = d["z_walled"][0]
        l = min((l for l in d["layers"] if l["xp"] and l["xn"] and l["yp"] and l["yn"] and l["z"] >= z0 - 1e-6),
                key=lambda l: l["z"])
        return box(c[0] - l["xn"], c[1] - l["yn"], c[0] + l["xp"], c[1] + l["yp"])

    def wing(s):
        d = DEP_WING[s]; cy0, cy1 = sorted(d["cad_y"])
        return sh.union_all([box(l["xn"], l["body_y"] - 0.06, l["xp"], l["body_y"] + 0.06) for l in d["layers"]
                             if l["open_x"] and l["open_x"] > 0 and cy0 - 0.3 <= l["body_y"] <= cy1 + 0.3])
    mir = lambda g: affinity.scale(g, 1.0, -1.0, origin=(0, 0))
    g = {"N": [fore("N")], "BR": [fore("BR"), mir(fore("BL"))], "WR": [wing("WR"), mir(wing("WL"))]}[name]
    return sh.union_all(g + [socket_poly(name)])


def shoulder_fp(name, centre):
    """r6 B10-G2 flange footprint: convex hull of the deposited mouth outline (+ CAD profile) offset FLANGE_M all round"""
    return mouth_outline(name).buffer(FLANGE_M, join_style="round").convex_hull


def skin_cut(skin, host, F, prof, ztop, zbot, gap=SKIN_GAP, step=0.05):
    """columns from (skin - gap) up wherever the skin over the shoulder footprint (outside the mouth) is below ztop"""
    x0, y0, x1, y1 = F.bounds
    X, Y = np.meshgrid(np.arange(x0 - step / 2, x1 + step, step), np.arange(y0 - step / 2, y1 + step, step))
    X, Y = X.ravel(), Y.ravel()
    k = sh.contains_xy(F.buffer(step), X, Y) & ~sh.contains_xy(prof.buffer(0.02), X, Y)
    X, Y = X[k], Y[k]
    loc, idx, _ = skin.m[host].ray.intersects_location(np.c_[X, Y, np.zeros_like(X)], np.tile([0, 0, 1.0], (len(X), 1)))
    # stock intervals along each upward ray (enter, exit); the first interval reaching above the shoulder bottom
    # whose underside is below the land is cut from (underside - gap) up (N: skips the closed bay doors)
    o = np.lexsort((loc[:, 2], idx)); ii, zz = idx[o], loc[o, 2]
    zmin = np.full(len(X), np.inf)
    for i in np.unique(ii):
        h = zz[ii == i]
        for k in range(0, len(h), 2):
            ex = h[k + 1] if k + 1 < len(h) else np.inf
            if ex > zbot:
                zmin[i] = h[k]
                break
    cols = [md.Manifold.cube((step + 0.002, step + 0.002, ztop + 1.0 - (z - gap))).translate(
            (x - step / 2 - 0.001, y - step / 2 - 0.001, z - gap)) for x, y, z in zip(X, Y, zmin) if z < ztop - 1e-6]
    gaps = np.where(zmin < ztop - 1e-6, gap, zmin - ztop)
    info = dict(cells=int(len(X)), cut_cells=len(cols), skin_min=float(np.min(zmin)), gap=gap, step=step,
                seat_gap=float(np.min(gaps)))   # CAD shoulder-top-to-stock gap at the nominal pose (the leg rises this much to seat)
    return (md.Manifold.batch_boolean(cols, md.OpType.Add) if cols else None), info


def n_flange_fp(centre):
    """r8 B13a: full B10 N flange (no clip) + hull of discs PUSH_R about the low-margin mouth points and both witnesses"""
    Fs = shoulder_fp("N", centre)
    if B13A is None:
        return Fs, None
    pts = [tuple(p) for p in B13A["low_points"]] + [tuple(p) for p in B13A["witnesses"]]
    ext = sh.MultiPoint(pts).buffer(B13A["push_r"], quad_segs=16)
    F = sh.union_all([Fs, ext]).convex_hull
    if NFLAT_M is not None:
        F = n_flat_cut(F, float(NFLAT_M))
    return F, Fs


# r9/b B14b: N flange -Y forward corner -> vertical flat parallel to the keyed opening's 45 deg key chamfer, offset
# G1_NFLAT_M outward along the chamfer normal from the opening edge (kit-b14 P1F = f125 fore challenger-method mouth,
# body Z 19.935, mouth chamfer included: edge A -> B of mouth_wkt). Unset = the 19:21 (r8/b) flange.
NFLAT_M = os.environ.get("G1_NFLAT_M")
NFLAT_A = (26.3361070012904, -0.3253625104367989)
NFLAT_B = (27.484998833295187, -1.4742543424415842)


def n_flat_halfplane(m, size=50.0):
    (ax, ay), (bx, by) = NFLAT_A, NFLAT_B
    L = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / L, (by - ay) / L
    nx, ny = dy, -dx                      # outward chamfer normal (-X, -Y), away from the opening
    px, py = ax + m * nx, ay + m * ny
    return Polygon([(px - size * dx, py - size * dy), (px + size * dx, py + size * dy),
                    (px + size * dx - size * nx, py + size * dy - size * ny),
                    (px - size * dx - size * nx, py - size * dy - size * ny)])


def n_flat_cut(F, m):
    """keep the flange on the opening side of the flat n.(p - A) <= m; only the -Y forward corner is removed"""
    cut = F.difference(n_flat_halfplane(m))
    assert cut.is_empty or (cut.bounds[3] < 0.0 and cut.bounds[0] < NFLAT_A[0]), cut.bounds
    return F.intersection(n_flat_halfplane(m))


def flare_z0(Fb, rc, z_top, base, n=SEG):
    """lowest-cost flare start: every hull face from the strut disc (polygon n, r rc) at z0 to the flange underside Fb at
    z_top is <= FLARE_MAX_DEG from vertical, i.e. max_v |v - c(z0)| - rc cos(pi/n) <= (z_top - z0) tan(FLARE_MAX_DEG)"""
    V = np.asarray(Fb.exterior.coords)
    k = math.tan(math.radians(FLARE_MAX_DEG))
    rin = rc * math.cos(math.pi / n)
    z0 = z_top - 1.0
    for _ in range(60):
        c = np.asarray(base(z0))
        need = (np.max(np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])) - rin) / k
        z0 = z_top - need - 0.01
    return z0


def shoulder(name, centre, rc, Zl, skin, host, base=None):
    """shoulder solid (body frame): hull of the strut disc (r rc, 45 deg) and the footprint slab Zl-COLLAR_H..Zl,
    minus the skin cut. base(z) -> strut-axis point at height z (leaned NLG); default vertical at centre.
    r8 (B13a): N = full B10 flange + B13a push, no skin clip, flare start solved for <= 45 deg faces"""
    if name == "N":
        Fs, F10 = n_flange_fp(centre)
        Fb = Fs.buffer(-FLANGE_CH, join_style="mitre")
        # hull base disc strictly inside the raked 128-gon strut, so no horizontal sliver faces at the flare start
        rb = rc * math.cos(math.pi / G.SEG) - 0.003
        z0 = float(FLARE_Z0) if FLARE_Z0 else flare_z0(Fb, rb, Zl - COLLAR_H - 0.001, base, n=G.SEG)
        rmax = max(math.hypot(x - centre[0], y - centre[1]) for x, y in Fs.exterior.coords)
    else:
        Fs = shoulder_fp(name, centre)
        rmax = max(math.hypot(x - centre[0], y - centre[1]) for x, y in Fs.exterior.coords)
        z0 = Zl - COLLAR_H - (rmax - rc)
        rb = rc
    bx, by = (base(z0) if base else centre)
    m = md.Manifold.hull(G.cyl((bx, by), rb, z0, z0 + 0.001) +
                         slab(Fs.buffer(-FLANGE_CH, join_style="mitre"), Zl - COLLAR_H - 0.001, Zl) +
                         slab(Fs, Zl - COLLAR_H + FLANGE_CH, Zl))
    if name == "N":
        ci = dict(no_clip=True, b10_wkt=F10.wkt if F10 is not None else None, push_r=B13A and B13A["push_r"],
                  flare_deg=FLARE_MAX_DEG, flare_forced=FLARE_Z0)
    else:
        cut, ci = skin_cut(skin, host, Fs, socket_poly(name), Zl, z0 - SKIN_GAP)
        if cut is not None:
            m -= cut
    ci.update(footprint=[round(v, 4) for v in Fs.bounds], rmax=rmax, z0=z0, wkt=Fs.wkt)
    return m, z0, ci


def tenon(name, z0, z1, inset):
    g = socket_poly(name).buffer(-inset, join_style="mitre")
    return slab(g, z0, z1), g


def upper_leg(p, skin, inset=SOCK_CL, dy=0.0):
    """white upper leg, R hand, body frame; printed upright on the gland face"""
    Xs, Ys, Zg, Zl = p["Xs"], p["Ys"], p["Zg"], p["Zl"]
    rc = p["dc"] / 2
    shm, zc0, shinfo = shoulder(p["sock"], (Xs, Ys), rc, Zl, skin, "Wing-R" if p["gear"] == "W" else "Fuselage-1")
    m = G.cyl((Xs, Ys), rc, Zg, zc0 + 0.001)
    m += shm
    m += G.cyl((Xs, Ys), rc + 0.125, Zg, Zg + 0.35)
    roof = SOCKETS[p["sock"]]["roof_z"]
    ten, tg = tenon(p["sock"], Zl - 0.001, roof - TIP_GAP, inset)
    if dy:
        # centre the tenon on the deposited (layer-quantised) wing socket walls
        from shapely import affinity as _af
        ten, tg = ten.translate((0, dy, 0)), _af.translate(tg, 0, dy)
    m += ten
    info = dict(tenon=dict(z0=Zl, z1=roof - TIP_GAP, inset=inset, dy=dy, bounds=tg.bounds), land=Zl, roof=roof,
                shoulder=shinfo)
    if p["gear"] == "W":
        zs, nrm = skin.plane("Wing-R", 163.0, Ys)
        a = np.array([Xs - 0.3, Ys, 11.5]); b = np.array([163.0, Ys, zs - END_GAP])
        v = (b - a) / np.linalg.norm(b - a)
        m += cut_above(rod(a, b + 0.8 * v, BRACE["W_drag"] / 2), b, -nrm)
        hk = hook("wknuckle")                    # N11 M3: callable(a, b, r) -> (coaxial knee knuckle at mid-span, info)
        if hk:
            kd, kd_info = hk(a, b, BRACE["W_drag"] / 2, skin)
            m += kd
        zs2, n2 = skin.plane("Wing-R", Xs, 25.0)
        a2 = np.array([Xs, Ys - 0.3, 9.375]); b2 = np.array([Xs, 25.0, zs2 - END_GAP])
        v2 = (b2 - a2) / np.linalg.norm(b2 - a2)
        m += cut_above(rod(a2, b2 + 0.8 * v2, BRACE["W_stay"] / 2), b2, -n2)
        if hk:
            ks, ks_info = hk(a2, b2, BRACE["W_stay"] / 2, skin)
            m += ks
        hdr = hook("wdoor")                      # N11 G2: WLG leg door (R-hand body frame; L is the mirror)
        if hdr:
            door_m, door_info = hdr(Zg)
            m += door_m
        else:
            m += md.Manifold.cube((5.0, 1.0, 17.75 - Zg)).translate((165.6, 31.815, Zg))
            door_info = dict(X=(165.6, 170.6), Y=(31.815, 32.815), Z=(Zg, 17.75))
        info.update(drag=dict(a=a.tolist(), end=b.tolist(), skin_z=zs, n=nrm.tolist(),
                              lean_deg=math.degrees(math.acos(v[2]))),
                    stay=dict(a=a2.tolist(), end=b2.tolist(), skin_z=zs2, n=n2.tolist(),
                              lean_deg=math.degrees(math.acos(v2[2]))),
                    door=door_info)
        if hk:
            info["n11_m3"] = dict(drag=kd_info, stay=ks_info)
    sp = SPIG[p["gear"]]
    rb = sp["r"] + SPIG_CL
    bore = G.cyl((Xs, Ys), rb, Zg - 0.01, Zg + sp["L"] + SPIG_END)
    bore -= md.Manifold.cube((4, 2, sp["L"] + 1)).translate((Xs - 2, Ys + sp["flat"] + SPIG_CL, Zg - 0.5))
    m -= bore
    info["bore"] = dict(r=rb, flat=sp["flat"] + SPIG_CL, depth=sp["L"] + SPIG_END)
    return m, info


# ------------------------------------------------------------------ NLG, whole, body frame (printed upright)
NOSE_ITEMS = {}                            # r6: named visible NLG items (G-NLG-STRAIGHT (c))


def nose_axis():
    r = math.radians(NOSE["rake"])
    return np.array([math.sin(r), 0.0, math.cos(r)])


# r9/e B14h s2: the N tenon above Z_L NTEN_Z0 (19.935) is sheared onto the ruled 8.5 deg stroke, x' = x + k (z - Z0) with
# k = the B13 axis x/z = tan 8.5 deg (0.1494510; B14h 0.14945); y, z and every horizontal section unchanged; nothing at or
# below Z0 moves. Env overrides are for controls only (G1_NTEN_Z0=19.80 start, G1_NTEN_K=0.0875 5.0 deg, G1_NTEN_SHEAR=0).
NTEN_Z0 = float(os.environ.get("G1_NTEN_Z0", "19.935"))
NTEN_K = os.environ.get("G1_NTEN_K")
NTEN_SHEAR = os.environ.get("G1_NTEN_SHEAR", "1") == "1"


def n_tenon_shear(ten):
    if not NTEN_SHEAR:
        return ten, None
    u = nose_axis()
    k = float(NTEN_K) if NTEN_K else float(u[0] / u[2])
    big = 200.0
    lo = ten ^ md.Manifold.cube((big, big, big)).translate((-big / 2, -big / 2, NTEN_Z0 - big))
    hi = ten ^ md.Manifold.cube((big, big, big)).translate((-big / 2, -big / 2, NTEN_Z0))
    hi = hi.transform(np.array([[1.0, 0.0, k, -k * NTEN_Z0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]]))
    out = hi if lo.is_empty() else lo + hi
    b = ten.bounding_box()
    return out, dict(z0=NTEN_Z0, k=k, deg=math.degrees(math.atan(k)), tip_dx=k * (b[5] - NTEN_Z0),
                     vol_before=ten.volume(), vol_after=out.volume(), genus=out.genus())


def nose_leg(inset=SOCK_CL, skin=None):
    """returns {alloy, white} body-frame volumes; print = body - (0, 0, NOSE_ZOFF) shifted on the plate"""
    N = NOSE
    A = np.array([N["X"], 0.0, N["Z"]])
    u = nose_axis()
    # r6 (B8): one straight strut on the 8.5 deg body axis from the axle centre to the land (Z 19.875, X 27.196); the
    # r4/r5 knee is gone. Collar, lamp bar, doors and shoulder base follow the 8.5 deg axis; tenon = v4 socket profile inset
    P = lambda s: A + s * u
    ra = N["axle_d"] / 2
    stub = N["stub"]
    ax = rod((N["X"], -stub, N["Z"]), (N["X"], stub, N["Z"]), ra, 48)
    foot = md.Manifold.cube((1.50, N["foot_w"], 1.20)).translate((N["X"] - 0.75, -N["foot_w"] / 2, NOSE_ZOFF))
    sg = N["s_gland"]
    pis = rod(P(0.30), P(sg), N["pis"] / 2, 64)
    alloy = ax + foot + pis
    socket = SOCKETS["N"]
    Zl, roof = N["Zl"], socket["roof_z"]
    s_l = (Zl - N["Z"]) / u[2]
    rc = N["cyl"] / 2
    NOSE_ITEMS.clear()
    NOSE_ITEMS.update(axle=ax + foot, piston=pis)
    gl = rod(P(sg), P(sg + 0.30), rc + 0.12, 64)
    white = gl
    c0, c1, cd = N["collar"]
    rcl = cd / 2
    # steering collar with a 45 deg underside cone
    x, y, z = frame(u)
    cone = md.Manifold.cylinder(rcl - rc, rc, rcl, SEG).transform(np.c_[x, y, z, P(c0)])
    col = cone + rod(P(c0 + rcl - rc - 0.001), P(c1), rcl, SEG)
    white += col
    Mb = np.array([[u[2], 0, u[0], N["X"]], [0, 1, 0, 0], [-u[0], 0, u[2], N["Z"]], [0, 0, 0, 1]])   # a, s -> X, Z ; w -> Y
    NCTX = dict(N=N, u=u, P=P, Mb=Mb, sg=sg, rc=rc, rcl=rcl, c0=c0, c1=c1, frame=frame, rod=rod, to_cs=to_cs, slab=slab)
    n11_info = {}
    hcl = hook("nlg_collar")                     # N11 G4: steering barrels on the collar (white)
    if hcl:
        ext, n11_info["g4"] = hcl(NCTX)
        white += ext
        col = col + ext
    # taxi lamp bar on the forward face, r8: outer face kept at a -1.875 (X 23.525 at Z 8), chamfer slope kept, inner face
    # extended to a -0.70 (0.15 into the r 0.85 cylinder) and clipped at the gland bottom s_gland
    L = N["lamp"]
    k_ch = 0.80 / 0.95                                             # r7 chamfer (-0.925, 3.454) -> (-1.875, 4.254), ds/da
    a_ch = L["a_out"] + (L["s0"] - sg) / k_ch                      # chamfer meets s = s_gland here
    prof = Polygon([(L["a_in"], sg), (a_ch, sg), (L["a_out"], L["s0"]), (L["a_out"], L["s0"] + L["H"]),
                    (L["a_in"], L["s0"] + L["H"])])
    prof = sh.geometry.polygon.orient(prof, 1.0)
    bar = md.Manifold.extrude(to_cs(prof), L["W"])                 # (a, s, w)
    Mb = np.array([[u[2], 0, u[0], N["X"]], [0, 1, 0, 0], [-u[0], 0, u[2], N["Z"]], [0, 0, 0, 1]])   # a, s -> X, Z ; w -> Y
    Mb2 = Mb @ np.array([[1, 0, 0, 0], [0, 0, 1, -L["W"] / 2], [0, 1, 0, 0], [0, 0, 0, 1]])
    lamp = bar.transform(Mb2[:3])
    hlp = hook("nlg_lamp")                       # N11 G3: lamp bar replaces the N10 wedge (white)
    if hlp:
        lamp, n11_info["g3"] = hlp(NCTX)
        if NCTX.get("alloy_add") is not None:    # N11 G3 addendum: alloy lens-pocket floors (cut from the white below)
            alloy = alloy + NCTX.pop("alloy_add")
    white += lamp
    # r8 B13 s1.2 torque link: two 0.80 x 0.70 arms in the plane Y=0 on the aft side (a = n > 0), alloy, apex hinge round
    lo, ap, up = (np.array(NTL[k_][::-1], float) for k_ in ("low", "apex", "up"))   # (n, s)
    def arm(p0, p1, w):
        d_ = (p1 - p0) / np.linalg.norm(p1 - p0); q = np.array([-d_[1], d_[0]]) * w / 2
        return Polygon([p0 + q, p1 + q, p1 - q, p0 - q])
    htl = hook("nlg_tlink")                      # N11 G5: dict(w=arm width, boss=callable(NCTX, ap) -> (boss, boss_env, info))
    tw = htl.get("w", NTL["w"]) if htl else NTL["w"]
    tl2 = sh.union_all([arm(lo, ap, tw), arm(ap, up, tw), Point(ap).buffer(tw / 2, quad_segs=16)])
    tl2 = tl2.intersection(box(-5, 0, 5, NTL["s_max"]))
    tl2 = sh.geometry.polygon.orient(tl2, 1.0)
    Mt = Mb @ np.array([[1, 0, 0, 0], [0, 0, 1, -NTL["t"] / 2], [0, 1, 0, 0], [0, 0, 0, 1]])
    tlink = md.Manifold.extrude(to_cs(tl2), NTL["t"]).transform(Mt[:3])
    Mte = Mb @ np.array([[1, 0, 0, 0], [0, 0, 1, -NTL["t"] / 2 - 0.03], [0, 1, 0, 0], [0, 0, 0, 1]])
    tl2e = sh.geometry.polygon.orient(tl2.buffer(0.03, quad_segs=8), 1.0)
    tlink_env = md.Manifold.extrude(to_cs(tl2e), NTL["t"] + 0.06).transform(Mte[:3])
    if htl and htl.get("boss"):
        boss, boss_env, n11_info["g5"] = htl["boss"](NCTX, ap)
        tlink = tlink + boss
        tlink_env = tlink_env + boss_env
    if htl:
        n11_info.setdefault("g5", {})["w"] = tw
    alloy = alloy + tlink
    NOSE_ITEMS.update(tlink=tlink, tlink_env=tlink_env)   # G-NLG-STRAIGHT (c) only
    # shoulder flange (B10-G2: deposited mouth + 0.30, 0.10 chamfer) on the 8.5 deg axis, 45 deg flare, bay-trimmed
    skin = skin or Skin()
    cN = (float(P(s_l)[0]), 0.0)
    shm, zsh0, shinfo = shoulder("N", cN, rc, Zl, skin, "Fuselage-1",
                                 base=lambda z: (float(P((z - N["Z"]) / u[2])[0]), 0.0))
    strut = rod(P(sg), P((zsh0 - N["Z"]) / u[2] + 0.25), rc, 64)   # r8: +0.25 so the tilted top cap sits inside the flare
    white += strut + shm
    ten, tg = tenon("N", Zl - 0.001, roof - TIP_GAP, inset)
    ten, nsh = n_tenon_shear(ten)
    white += ten
    # leg-side door pair on the 8.5 deg axis: aft of the strut, s 8.0-15.0, 45 deg lower edge; r8 B13: outer face |Y| 1.625
    # kept, inner face 0.80 (0.825 thick)
    doors = None
    for sgn in (-1, 1):
        prof = sh.geometry.polygon.orient(Polygon([(0.0, 8.0), (2.2, 10.2), (2.2, 15.0), (0.0, 15.0)]), 1.0)
        tdr = NDOOR["y_out"] - NDOOR["y_in"]
        d = md.Manifold.extrude(to_cs(prof), tdr)                  # (a, s, e)
        y0 = NDOOR["y_in"] if sgn > 0 else -NDOOR["y_out"]
        Md = Mb @ np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0], [0, 0, 0, 1]])
        dd = d.transform(Md[:3])
        doors = dd if doors is None else doors + dd
    # r6d: hidden top-aft door corner (above Z 16.19, inside the bay) trimmed to X <= 28.87 = B8 bay aft wall 29.20 - 0.33
    doors = doors - md.Manifold.cube((10.0, 10.0, 40.0)).translate((DOOR_XMAX, -5.0, -5.0))
    white += doors
    # r8 B13 s1.3 forward drag brace, white Ø0.85: from the axis at s 8.0 (inside the cylinder), forward-up in Y=0 at 38 deg
    # from body vertical; end cut parallel to the first airframe surface the line meets, 0.19 off it along its normal
    th = math.radians(NBR["deg"])
    dv = np.array([-math.sin(th), 0.0, math.cos(th)])
    br0 = P(NBR["s"])
    mesh = skin.m["Fuselage-1"]
    loc, _, it = mesh.ray.intersects_location([br0 + 0.9 * dv], [dv])
    j = int(np.argmin(np.linalg.norm(loc - br0, axis=1)))
    H = loc[j]
    nf = np.asarray(mesh.face_normals[it[j]], float)
    nf = nf if nf @ dv < 0 else -nf
    E = H + NBR["gap"] * nf
    brace = cut_above(rod(br0, H + 1.0 * dv, NBR["d"] / 2, 48), E, -nf)
    white += brace
    NOSE_ITEMS.update(gland=gl, collar=col, lamp=lamp, doors=doors, strut=strut, shoulder=shm, tenon=ten, brace=brace,
                      brace_env=rod(br0, H + 1.0 * dv, 0.455, 48))                     # G-NLG-STRAIGHT (c) only
    white = white - alloy
    keep = [c for c in white.decompose() if c.volume() > 1e-4]      # drop zero-volume boolean slivers
    white = keep[0]
    for c in keep[1:]:
        white += c
    x_straight = float(A[0] + (Zl - N["Z"]) * math.tan(math.radians(N["rake"])))
    sock_x = float(socket["axis_point_at_enclosed_z"][0])
    info = dict(axle=A.tolist(), rake_body_deg=N["rake"], straight=True, s_land=s_l, strut_r=rc,
                strut_top=P(s_l).tolist(), strut_axis_x_at_land=float(P(s_l)[0]),
                tenon=dict(bounds=tg.bounds, z0=Zl, z1=roof - TIP_GAP, inset=inset, shear=nsh), shoulder=shinfo,
                tenon_offset_x=float(tg.centroid.x - P(s_l)[0]),
                straight_8p5_axis_x_at_land=x_straight, socket_axis_x=sock_x,
                socket_offset_x=x_straight - sock_x,
                doors=dict(a=(0.0, 2.2), s=(8.0, 15.0), y0=NDOOR["y_in"], t=NDOOR["y_out"] - NDOOR["y_in"], axis="8.5 deg",
                           x_max=DOOR_XMAX),
                tlink=dict(NTL, wkt=tl2.wkt),
                brace=dict(NBR, root=br0.tolist(), dir=dv.tolist(), hit=H.tolist(), normal=nf.tolist(), end_plane=E.tolist()),
                lamp=dict(a_in=L["a_in"], a_out=L["a_out"], a_ch=a_ch, s=(sg, L["s0"] + L["H"])))
    if n11_info:
        info["n11"] = n11_info
    return dict(alloy=alloy, white=white), info


def nose_wheel(side, flat=0.0):
    """print frame: outer face on the bed, axis vertical, (0,0) = axle centre. starboard: x=X, y=Z-Zax, z=3.7625-Y;
    port: x=X, y=-(Z-Zax), z=Y+3.7625. The bore keys on the axle's bed flat (0.45 below the axis, body -Z)."""
    N = NOSE
    Rw, Ww = N["wheel_d"] / 2, N["wheel_w"]
    t = rtyre((0, 0), Rw, Ww, NOSE_RR)
    if flat > 0:
        t -= md.Manifold.cube((2 * Rw + 2, 2 * Rw, Ww + 2)).translate((-Rw - 1, -Rw - 2 * Rw + flat, -1))
    hub = G.cyl((0, 0), N["hub"] / 2, 0.0, 0.44)
    env = hub
    hn = hook("nose_wheel") if flat == 0 else None   # N11 G1: (alloy rim solid, envelope cut from the tyre)
    if hn:
        hub, env = hn((0, 0))
    ra = N["axle_d"] / 2 + 0.05
    fl = (N["axle_zp"]) + 0.05
    hole = circle((0, 0), ra).intersection(box(-2, -fl, 2, 2) if side > 0 else box(-2, -2, 2, fl))
    bore = slab(hole, 0.56, Ww + 0.5)
    return dict(charcoal=(t - env) - bore, alloy=hub - bore)

# r8: B13 main-gear parts from the mg helper (README_mg.md s1), appended unchanged
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/gear/g1/r9/work")
import mg_b13 as _mg                                    # noqa: E402
_mg.apply(_sys.modules[__name__])                        # optional: w_tail=dict(cut_xz=[...]) (C02 fallback only)
# N11: item modules (R11/items) named in env N11_ITEMS (e.g. "g1,g2") register their hooks; unset/empty = N10 geometry
if os.environ.get("N11_ITEMS", "").strip():
    _sys.path.insert(0, str(R))
    import items as _items                              # noqa: E402
    N11_ITEMS = _items.load(_sys.modules[__name__], os.environ["N11_ITEMS"])
