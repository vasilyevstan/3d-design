"""N15 CAD gates on the built units (N15-lead-final.md F1, F2 chrome, F4 CAD sweep, F5 station/rake, F7 rim, F11.1).
gates_cad.py RUN [--controls]   RUN = an upright_a380.py output folder. With --controls, each control is built with
upright_a380.py --ctl NAME into RUN/ctl/NAME and must FAIL its gate (NEGATIVE CONTROL OK).
Deposited versions (G-EYE/G-PIN/G-STRAP/G-STOCK/G-FIRST on G-code) are in paths_a380.py."""
import sys, json, math, subprocess, argparse
from pathlib import Path
import numpy as np
import manifold3d as md
from shapely.geometry import Polygon, MultiPolygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import affinity, wkt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import *  # noqa

HERE = Path(__file__).resolve().parent
PY = str(RR / "n13/gear/venv/bin/python")
ZP, PIN_D, EYE_V, CHEEK, SLOT_U = 3.50, 1.48, 0.64, (1.04, 1.82), 2.40
PITCH = 9.86
LAYER_TOPS = [0.20 + 0.12 * k for k in range(0, 200)]
RHO = 1.24e-3   # g/mm3 PLA
MU, R_PIN = 0.40, 0.74
WIN = dict(W=(5.0 + PITCH, 12.0 + PITCH), B=(0.5 + PITCH, 3.0 + PITCH))
CHROME = dict(W=(3.45, 3.85), B=(3.55, 3.90), N=(3.70, 4.25))


def polys(g):
    if g.is_empty: return []
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def load(run, name):
    P = Path(run) / "stl/print"
    parts = {c: tm2mf(P / ("%s__%s.stl" % (name, c))) for c in ("white", "alloy", "charcoal", "stock") if (P / ("%s__%s.stl" % (name, c))).exists()}
    return parts


def split_alloy(alloy, us):
    """leg alloy body = the one that contains the slider point (us, 0, 7.0); truck = the rest"""
    bs = bodies(alloy)
    probe = md.Manifold.cube((0.1, 0.1, 0.1), True).translate((us, 0, 7.0))
    leg = [b for b in bs if (b ^ probe).volume() > 1e-6]
    tr = [b for b in bs if (b ^ probe).volume() <= 1e-6]
    L = leg[0] if leg else md.Manifold()
    T = md.Manifold()
    for b in tr: T += b
    return L, T


def mass(m): return abs(m.volume()) * RHO


def unit_gates(run, name, meta, res):
    kind = meta["kind"]; parts = load(run, name)
    leg_al, truck_al = split_alloy(parts["alloy"], meta["us"])
    leg = leg_al + parts["white"]
    truck = truck_al + parts["charcoal"]
    bore = meta["bore"]; g_cad = (bore - PIN_D) / 2
    r = res.setdefault(name, {})
    # ---- G-COMP: 2 functional + stock; the pin closes cheek to cheek (u = 0 line at pin mid height)
    allm = parts["white"] + parts["alloy"] + parts["charcoal"]
    nf = len(bodies(allm)); ns = len(bodies(allm + parts["stock"]))
    sec_t = section_v(truck_al, 0.0)   # (u, z) at v = 0 : the pin disc must be there
    # pin bridge: truck material along the v line (u 0, z ZP) from -1.82 to +1.82 continuous
    line_ok = True
    for v in np.arange(-CHEEK[1] + 0.02, CHEEK[1] - 0.02, 0.02):
        if not section_v(truck_al, float(v)).buffer(0).contains(Point(0.0, ZP)): line_ok = False; break
    r["G-COMP"] = dict(ok=(nf == 2 and ns == 3 and line_ok), t="functional %d (need 2), with stock %d (need 3), pin closed cheek-to-cheek %s" % (nf, ns, line_ok))
    # ---- G-EYE / G-RETAIN at v = 0, +-0.30, +-0.58 (free-face bands)
    gaps, walls, closed, gaps0 = [], [], [], []
    for v in (0.0, 0.30, -0.30, 0.58, -0.58):
        # A3.2: the probe band is registered to the CAD breadth inside the W crown narrowing (0.58 -> 0.39 there)
        sl = reg_section(lambda vv: section_v(leg_al, vv), v, meta); st = section_v(truck_al, v)
        pin = [q for q in polys(st) if q.distance(Point(0, ZP)) == 0]
        eye = [q for q in polys(sl) if q.distance(Point(0, ZP)) < bore]
        if not eye or not pin: closed.append(False); continue
        e = eye[0]; pc = Point(0, ZP)
        hole = [Polygon(h) for h in e.interiors if Polygon(h).contains(pc)]
        closed.append(bool(hole))
        if hole:
            hb = hole[0].exterior
            gaps0.append(min(pc.distance(Point(c)) for c in hb.coords) - PIN_D / 2)
            # A3.6: radial = the bore ring against the pin section actually inside it (a real pin-side contact must read)
            pin_in = [q for q in polys(st) if q.intersects(hole[0])]
            gaps.append(min(hb.distance(q) for q in pin_in) if pin_in else gaps0[-1])
            # wall: hole boundary to the eye exterior, below the neck (z < ZP + 0.6 * OD/2) -- the closed ring
            ring_pts = [Point(c) for c in hb.coords]
            walls.append(min(e.exterior.distance(p_) for p_ in ring_pts))
        else:
            gaps.append(-1); walls.append(0)
    if not gaps: gaps, walls = [-1.0], [0.0]
    if not gaps0: gaps0 = [-1.0]
    # axial: eye faces vs cheek faces (truck minus the pin cylinder), clipped to |u| <= 1.9, z <= 4.3
    eye_clip = leg_al ^ md.Manifold.cube((4.0, 4.0, 4.4)).translate((-2.0, -2.0, 0.0))
    tr_nopin = truck_al - cyl_v(0, ZP, PIN_D / 2 + 0.002, -2.0, 2.0)
    tr_clip = tr_nopin ^ md.Manifold.cube((3.8, 4.0, 4.3)).translate((-1.9, -2.0, 0.0))
    ax_gap = eye_clip.min_gap(tr_clip, 1.0) if not (tr_clip.is_empty() or eye_clip.is_empty()) else -1.0
    r["G-EYE"] = dict(ok=(min(gaps) >= 0.20 and ax_gap >= 0.20 and min(walls) >= 0.45),
                      t="radial gap min %.3f (>=0.20; bore ring to the pin section inside it; bore - CAD pin r %.3f), axial %.3f (>=0.20), wall min %.3f over v 0,+-0.30,+-0.58 (>=0.45; A3.2 band-registered)" % (min(gaps), min(gaps0), ax_gap, min(walls)))
    r["G-RETAIN"] = dict(ok=all(closed), t="closed eye around the pin at v 0,+-0.30,+-0.58 (A3.2 band-registered): %s" % closed)
    # ---- G-STRAP (CAD): contiguous courses under the bore, block >= 1.30 u x 1.16 v
    zbb = ZP - bore / 2
    n_c, bmin = 0, 9
    for zt in LAYER_TOPS:
        zm = zt - 0.06
        if zm <= 0.10 or zm >= zbb: continue
        s = section(leg_al, zm)
        blk = box(-0.65, -0.58, 0.65, 0.58)
        comp = [q for q in polys(s) if q.distance(Point(0, 0)) == 0]
        if comp and comp[0].buffer(1e-6).contains(blk):
            n_c += 1
            # breadth in v at u in [-0.65, 0.65]
            bmin = min(bmin, min((comp[0].intersection(LineString([(uu, -2), (uu, 2)])).length) for uu in np.linspace(-0.65, 0.65, 7)))
        elif n_c: n_c = -99
    n_c = max(n_c, 0)
    h = 0.12 * n_c
    r["strap"] = dict(courses=n_c, b=bmin if n_c else 0, h=h)
    # ---- masses for the gravity lever and the strap loads
    tm = mass(truck); lm = mass(leg)
    cm = np.asarray(mf2tm(truck).center_mass) if truck.volume() > 0 else np.zeros(3)
    r["mass"] = dict(truck_g=tm, leg_g=lm, truck_com_u=float(cm[0]), truck_com_z=float(cm[2]))
    # ---- G-SWING: leg rotated about the pin over -2..+22 body, against the truck minus pin and lands
    lands = [wkt.loads(meta["land2d"][k]) for k in ("over", "hang")]
    tra = truck_al + (PLANT_PRE[0](leg, meta) if PLANT_PRE[0] is not None else md.Manifold())   # controls: planted before every exclusion
    pz = lambda r_: cyl_v(0, ZP, r_, -CHEEK[0] - 0.01, CHEEK[0] + 0.01) if r_ <= PIN_D / 2 + 0.01 else cyl_v(0, ZP, r_, -CHEEK[0], CHEEK[0])
    trk = tra - pz(PIN_D / 2 + 0.002)
    for lg in lands:
        if not lg.is_empty:
            trk -= prism_uz(lg.buffer(LAND_DIL, quad_segs=8), -CHEEK[1] - 0.01, CHEEK[1] + 0.01)
            hb = lg.bounds
            trk -= prism_uz(box(hb[0] - 0.002, BEAM_Z1 - 0.06, hb[2] + 0.002, hb[3] + 0.01), -CHEEK[1] - 0.01, CHEEK[1] + 0.01) if lg is lands[1] else md.Manifold()
    trk += parts["charcoal"]
    if PLANT[0] is not None: trk += PLANT[0](leg, meta)
    # A3.6 (deposited only): the truck's roads inside the CAD pin dilated PIN_EXCL (0.12), |v| <= 1.04, excluded against the
    # leg's eye only; the rest of the leg still sees them. Both readings are reported.
    excl = PIN_EXCL[0]
    if excl is not None:
        trk_e = trk - pz(PIN_D / 2 + excl)
        eye_zone = cyl_v(0, ZP, meta["od"] / 2 + 0.05, -CHEEK[0], CHEEK[0])
        leg_eye = leg ^ eye_zone; leg_rest = leg - eye_zone
    sw_min, sw_at, sw0_min, sw0_at = 9, None, 9, None
    a_lo = min(-2.0, meta.get("over", -1.50) - 0.50)   # A2.1: (theta_ot - 0.50) .. +22
    rot = lambda m_, a: m_.translate((0, 0, -ZP)).rotate((0, float(a), 0)).translate((0, 0, ZP))
    for a in np.arange(a_lo, 22.0001, 0.25):
        g0 = rot(leg, a).min_gap(trk, 0.6)
        if g0 < sw0_min: sw0_min, sw0_at = g0, a
        gmin = g0 if excl is None else min(rot(leg_eye, a).min_gap(trk_e, 0.6), rot(leg_rest, a).min_gap(trk, 0.6))
        if gmin < sw_min: sw_min, sw_at = gmin, a
    if excl is None:
        r["G-SWING"] = dict(ok=sw_min >= 0.25, t="min %.3f at %.2f deg body (>=0.25; pin/bore bearing and the stop lands excluded)" % (sw_min, sw_at))
    else:
        r["G-SWING"] = dict(ok=sw_min >= 0.25, sw0=sw0_min, t="min %.3f at %.2f deg body (>=0.25; A3.6 pin r+%.2f |v|<=1.04 excluded against the eye only; stop lands dilated %.2f); reading at pin r+0.002: %.3f at %.2f" % (
            sw_min, sw_at, excl, LAND_DIL, sw0_min, sw0_at))
    return leg, truck, leg_al, truck_al


BEAM_Z1 = 4.30
LAND_DIL = 0.002     # CAD: the exact land; deposited (A2.4): the CAD land dilated 0.25
PLANT = [None]      # control hook: f(leg, meta) -> Manifold planted on the truck
PLANT_PRE = [None]  # control hook (A2.4/A3.6): f(leg, meta) -> Manifold planted on the truck BEFORE the pin/land exclusions
PIN_EXCL = [None]   # A3.6 deposited: pin dilation excluded against the eye (0.12); None = CAD (r + 0.002 only)


def first_contact(leg2d, land, d, a0, a1, step=0.25):
    """first angle from a0 toward a1 at which leg_in_truck(leg2d, a, d) touches land; bracket to 0.005 by bisection"""
    def hit(a):
        lg = affinity.rotate(affinity.translate(leg2d, -d[0], -d[1]), -a, origin=(0, ZP))
        return lg.intersection(land).area > 1e-7
    if land.is_empty: return None, None
    sgn = 1 if a1 > a0 else -1
    a = a0
    if hit(a): return a0, 0
    while (a1 - a) * sgn > 0:
        an = a + sgn * step
        if hit(an):
            lo, hi = a, an
            while abs(hi - lo) > 0.005:
                m = 0.5 * (lo + hi)
                if hit(m): hi = m
                else: lo = m
            return hi, abs(hi - lo)
        a = an
    return None, None


V_SAMPLE = (-0.80, -0.40, 0.0, 0.40, 0.80)   # A19.3: the F4 readers sample the lands in the truck at |v| <= 0.80 (the leg's contact span)


def _first(cands, lo):
    """earliest contact among per-v (angle, bracket) results: min angle for positive sweeps, max for negative"""
    c = [x for x in cands if x[0] is not None]
    if not c: return None, None
    return (min(c, key=lambda x: x[0]) if not lo else max(c, key=lambda x: x[0]))


def stops_gates(meta, res, name, r_mass, truck_al=None):
    """F4 on CAD contours (deposited contours: paths_a380.py). A19.3: with truck_al, each land is the built truck's section at
    v in V_SAMPLE inside the land polygon (land2d); the earliest contact over the v set is the stop."""
    kind = meta["kind"]; r = res[name]
    leg2d = wkt.loads(meta["leg_all2d"])
    ld0 = {k: wkt.loads(v) for k, v in meta["land2d"].items()}
    if truck_al is None:
        lds = {None: ld0}
    else:
        lds = {}
        for v in V_SAMPLE:
            sv = section_v(truck_al, v).buffer(0)
            lds[v] = {k: (g.intersection(sv) if not g.is_empty else g) for k, g in ld0.items()}
    dh, dhc, dt = meta["d_hang"], meta["d_hang_cad"], meta["d_table"]
    out, per_v = {}, {}
    for v, ld in lds.items():
        o = {}
        for tag, d in (("dep", dh), ("cad", dhc)):
            o["hang_" + tag] = first_contact(leg2d, ld["hang"], d, 0.0, 40.0)
            o["hang_any_" + tag] = min([x for x in [first_contact(leg2d, ld[k], d, 0.0, 40.0)[0] for k in ld] if x is not None] or [None])
        o["over_tab"] = first_contact(leg2d, ld["over"], dt, 0.0, -10.0)
        o["tab_hang"] = first_contact(leg2d, ld["hang"], dt, 0.0, 40.0)
        per_v[v] = o
    for k in ("hang_dep", "hang_cad", "tab_hang"):
        out[k] = _first([per_v[v][k] for v in per_v], False)
    out["over_tab"] = _first([per_v[v]["over_tab"] for v in per_v], True)
    for t in ("dep", "cad"):
        xs = [per_v[v]["hang_any_" + t] for v in per_v if per_v[v]["hang_any_" + t] is not None]
        out["hang_any_" + t] = min(xs) if xs else None
    out["v_set"] = [v for v in per_v]
    out["per_v"] = {str(v): {k: (o[k][0] if isinstance(o[k], tuple) else o[k]) for k in o} for v, o in per_v.items()}
    w0, w1 = WIN[kind]
    hd, hc = out["hang_dep"][0], out["hang_cad"][0]
    ok_h = all(x is not None and w0 <= x <= w1 for x in (hd, hc)) and \
        all(out["hang_any_" + t] is not None and abs(out["hang_any_" + t] - out["hang_" + t][0]) < 1e-9 for t in ("dep", "cad"))
    r["G-HANG"] = dict(ok=ok_h, t="hang (designed land first) at %s / %s body (dep/CAD play), window %.2f..%.2f body (+%.1f..+%.1f world); world %s / %s; bracket %s; v set %s" % (
        fmt(hd), fmt(hc), w0, w1, w0 - PITCH, w1 - PITCH, fmt(None if hd is None else hd - PITCH), fmt(None if hc is None else hc - PITCH),
        fmt(out["hang_dep"][1]), "land2d (no v sampling)" if out["v_set"] == [None] else "/".join("%+.2f" % v for v in out["v_set"])))
    ov = out["over_tab"][0]
    ot = meta.get("over", -1.50)
    r["G-OVER"] = dict(ok=(ov is not None and abs(ov - ot) <= 0.10), t="over-travel stop %s body (%.2f +- 0.10, A2.1), bracket %s" % (fmt(ov), ot, fmt(out["over_tab"][1])))
    th = out["tab_hang"][0]
    ok_t = ov is not None and abs(ov) >= 1.35 and th is not None and th >= 2.00
    r["G-TABLE-CLEAR"] = dict(ok=ok_t, t="table pose: over-travel at %s (>=1.35 away), hang land at %s (>=2.00)" % (fmt(ov), fmt(th)))
    # gravity lever over the free range (world): CoM rotated by the world angle about the pin
    uc, zc = r_mass["truck_com_u"], r_mass["truck_com_z"] - ZP
    lo_w = (ov if ov is not None else -1.5) - PITCH; hi_w = (hd if hd is not None else meta["hang"]) - PITCH
    lev = []
    for aw in np.arange(lo_w, hi_w + 1e-9, 0.25):
        t = math.radians(aw)
        lev.append(-(uc * math.cos(t) - zc * math.sin(t)))     # CCW (front-down) rotation; lever = forward offset of the CoM
    lmin = min(lev)
    r["G-RETURN"] = dict(ok=lmin >= 3 * MU * R_PIN, t="gravity lever min %.3f over world %.2f..%.2f (>= 3 mu r = %.3f), truck CoM u %.3f z %.3f" % (
        lmin, lo_w, hi_w, 3 * MU * R_PIN, uc, zc + ZP))
    r["stops"] = {k: v for k, v in out.items()}


def fmt(x): return "None" if x is None else "%.3f" % x


def strap_gate(res, name, M):
    s = res[name]["strap"]
    b, h = s["b"], s["h"]
    sig = 6 * M / (b * h * h) if b > 0 and h > 0 else math.inf
    ok = s["courses"] >= 6 and b >= 1.16 and sig < 15.0
    res[name]["G-STRAP"] = dict(ok=ok, t="%d contiguous courses (>=6), breadth %.3f v (>=1.16, block 1.30x1.16 contained), sigma %.2f MPa at M %.3f N.mm (<15)" % (
        s["courses"], b, sig, M))
    return sig


def chrome_gate(run, name, meta, res, leg_al, white):
    """gland step (lowest white) to the top of the alloy eye neck (highest z where the leg alloy section is wider than the slider)"""
    zg = white.bounding_box()[2]
    rs2 = 2 * (0.75 if meta["kind"] == "W" else 0.80) + 0.05
    zn = None
    for z in np.arange(4.0, 8.0, 0.01):
        s = section(leg_al, z)
        if s.is_empty: continue
        w = s.bounds[2] - s.bounds[0]
        if w > rs2: zn = z
        elif zn is not None: break
    ch = zg - zn
    lo, hi = CHROME[meta["kind"]]
    res[name]["G-CHROME"] = dict(ok=lo <= ch <= hi, t="gland %.3f - neck top %.3f = %.3f (%.2f..%.2f)" % (zg, zn, ch, lo, hi))
    return ch


def rim_gate(parts, rims, res, name, nose=False):
    """per wheel: rim = alloy disc diameter just below the outward face; dish depth; annulus; hub"""
    al = parts["alloy"]; ch = parts["charcoal"]
    want = 2.75 if nose else 2.90
    ok_all = 0; det = []
    for rm in rims:
        u, v, vo = rm["u"], rm["v"], rm["vo"]; s = 1 if vo > v else -1
        zc = ZP if not nose else 3.175
        def disk_at(depth, m):
            sv = section_v(m, vo - s * depth)
            win = Point(u, zc).buffer(2.2)
            return sv.intersection(win)
        d_rim = disk_at(0.50, al); a = d_rim.area; dia = 2 * math.sqrt(a / math.pi)
        # dish: alloy area at depth 0.02.. until the annulus fills
        depth = None
        for dd in np.arange(0.02, 0.60, 0.01):
            if disk_at(dd, al).area > 0.95 * a: depth = dd - 0.005; break
        hub = disk_at(0.10, al); hd = 2 * math.sqrt(hub.area / math.pi) if hub.area > 0 else 0
        ann = (dia - hd) / 2 if depth else 0
        ok = abs(dia - want) <= 0.05 and depth is not None and 0.30 <= depth <= 0.35 and ann >= 0.45 and abs(hd - 1.05) <= 0.05
        ok_all += ok
        det.append("u%.2f v%.2f: rim %.3f dish %s annulus %.3f hub %.3f %s" % (u, v, dia, fmt(depth), ann, hd, "ok" if ok else "FAIL"))
    res[name]["G-RIM"] = dict(ok=ok_all == len(rims), n=ok_all, of=len(rims), t="%d/%d; " % (ok_all, len(rims)) + "; ".join(det))


def first_gate(parts, res, name, need):
    s = section(parts["charcoal"], 0.10)
    fl = [q for q in polys(s) if q.area > 1e-4]
    wid = [min(q.bounds[2] - q.bounds[0], q.bounds[3] - q.bounds[1]) for q in fl]
    nok = sum(w >= 0.45 for w in wid)
    res[name]["G-FIRST-CAD"] = dict(ok=nok == need, t="bed flats on the first course (z 0.10): %d >= 0.45 wide of %d needed; widths %s" % (
        nok, need, ["%.2f" % w for w in wid]))


# A12.1 (Amendment 12): the R4 stay-crotch envelope, pinned to the ruled A10 numbers (never read from build.json)
ZW0, ZW1, RC_W, RROD_W = 9.94, 11.60, 1.05, 0.525            # A10 final R4 form
STAY_A, STAY_B = (167.875, 31.14, 9.0527), (167.875, 26.911, 13.60)


def wstrut_as_ruled(up):
    """A12.1(3): build.json must carry the ruled R4 web and stay axis (|y| for either hand), else G-WSTRUT FAILs"""
    why = []
    sw = up.get("stay_web") or {}
    if set(sw) != {"zw0", "zw1"} or abs(float(sw["zw0"]) - ZW0) > 1e-9 or abs(float(sw["zw1"]) - ZW1) > 1e-9:
        why.append("stay_web %s != {zw0: %.2f, zw1: %.2f}" % (sw, ZW0, ZW1))
    for k, ref in (("a", STAY_A), ("b", STAY_B)):
        v = up.get("stay", {}).get(k)
        if v is None or abs(v[0] - ref[0]) > 0.001 or abs(abs(v[1]) - ref[1]) > 0.001 or abs(v[2] - ref[2]) > 0.001:
            why.append("stay.%s %s != (%.3f, +-%.3f, %.4f)" % (k, v, *ref))
    return why


def wstrut_read(leg, meta, up):
    """the F11.1 station read on a body-frame W leg (white + alloy); returns the pinned (A12.1) read and the as-written read"""
    Ys = meta["Ys"]
    a = np.array(up["stay"]["a"]); b = np.array(up["stay"]["b"])
    if meta["hand"] == "L": a[1] = -a[1]; b[1] = -b[1]
    d = b - a; L = float(np.linalg.norm(d)); dn = d / L
    ang = math.degrees(math.acos(dn[2])) * (1 if dn[1] < 0 else -1)
    rod = md.Manifold.cylinder(L + 1, 0.53, 0.53, SEG).rotate((ang, 0, 0)).translate(tuple(a))
    env = md.Manifold.batch_hull([cyl_z(167.875, Ys, RC_W, ZW0, ZW1),
                                  md.Manifold.cylinder(L, RROD_W, RROD_W, SEG).rotate((ang, 0, 0)).translate(tuple(a))
                                  .trim_by_plane((0, 0, 1), ZW0).trim_by_plane((0, 0, -1), -ZW1)])
    leg_ns0 = leg - rod                                                          # as written (rod only)
    leg_ns = leg_ns0 - (env - cyl_z(167.875, Ys, RC_W, ZW0 - 0.01, ZW1 + 0.01))  # A12.1: + the pinned R4 envelope
    z0 = 6.0 - 1.80 + 0.05          # eye neck top (body) = print 6.0 - DROP
    z1 = up["ramp_z0"]
    out = []
    for m in (leg_ns, leg_ns0):
        band = []; cont = True; wmax = (0, 0); badz = []
        for z in np.arange(z0, z1, 0.10):
            s = section(m, z)
            comps = [q for q in polys(s) if q.area > 1e-3]
            if len(comps) != 1: cont = False; badz.append((round(float(z), 2), len(comps)))
            if not comps: continue
            bx = unary_union(comps).bounds
            fa, ac = bx[2] - bx[0], bx[3] - bx[1]
            if max(fa, ac) > 2.10 + 1e-3: band.append((z, fa, ac))
            else: wmax = (max(wmax[0], fa), max(wmax[1], ac))
        band_h = (max(z for z, _, _ in band) - min(z for z, _, _ in band) + 0.10) if band else 0
        band_w = max((max(fa, ac) for _, fa, ac in band), default=0)
        out.append(dict(cont=cont, badz=badz, band_h=band_h, band_w=band_w, wmax=wmax, n_band=len(band),
                        ok=cont and band_h <= 0.60 + 1e-6 and band_w <= 2.60))
    return out[0], out[1], z0, z1


def wstrut_gate(run, name, meta, res, leg=None, up=None):
    """F11.1 on the W body-frame leg (white + alloy), stations every 0.10 from the eye-neck top to the door root (ramp start),
    side-stay rod (r 0.53) and the pinned R4 stay-crotch envelope outside the strut disc (A12.1) removed; collar band
    (> 2.10) <= 2.60 and <= 0.60 high; door-root walls >= 0.45 (opening by 0.225); build.json must carry the ruled R4
    web and stay axis (A12.1(3)). leg / up may be given by the A12.2 controls (planted leg, edited meta)."""
    B = Path(run) / "stl/body"
    if leg is None:
        leg = tm2mf(B / ("%s-leg__white.stl" % name)) + tm2mf(B / ("%s-leg__alloy.stl" % name))
    up = meta["upper"] if up is None else up
    why = wstrut_as_ruled(up)
    rp, rw, z0, z1 = wstrut_read(leg, meta, up)
    ok = rp["ok"] and not why
    # door-root walls in the ramp (z1 .. 13.30) and ramps <= 45 (from build meta)
    thin = 0
    for z in np.arange(z1, 13.30, 0.10):
        s = section(leg, z)
        op = s.buffer(-0.225, join_style=2).buffer(0.225, join_style=2)
        lost = s.difference(op.buffer(0.01))
        thin = max(thin, max((q.area for q in polys(lost)), default=0))
    ramp = up["ramp_deg"]
    ok2 = thin < 0.02 and ramp <= 45.0
    res[name]["G-WSTRUT"] = dict(ok=ok and ok2, band=[rp["band_h"], rp["band_w"]], cont=rp["cont"], asrule=not why, t=(
        "stations z %.2f..%.2f every 0.10: strut max %.3f fore-aft x %.3f across (<=2.10), one section each %s%s; collar band %.2f high, %.3f wide (<=0.60, <=2.60); "
        "R4 envelope excluded (pinned %.2f-%.2f, r %.2f, rod %.3f; A12.1)%s; door-root thin-wall area %.4f (<0.02 at 0.45 opening), ramp %.2f deg (<=45) "
        "[INFO as written, rod only: collar band %.2f high, %.3f wide, one section each %s]") % (
        z0, z1, rp["wmax"][0], rp["wmax"][1], rp["cont"], "" if rp["cont"] else " (breaks %s)" % rp["badz"][:6], rp["band_h"], rp["band_w"],
        ZW0, ZW1, RC_W, RROD_W, "; R4 web/stay not as ruled: " + "; ".join(why) if why else "; build.json R4 web/stay as ruled",
        thin, ramp, rw["band_h"], rw["band_w"], rw["cont"]))


def nose_gates(run, meta, res):
    r = res.setdefault("N", {})
    B = Path(run) / "stl/body"
    al = tm2mf(B / "N__alloy.stl"); wh = tm2mf(B / "N__white.stl"); chm = tm2mf(B / "N__charcoal.stl")
    ax = meta["axle"]
    # station: tyre-centre (charcoal) bbox centre in X; rake: strut axis from section centroids of the exposed strut
    bb = chm.bounding_box(); xst = 0.5 * (bb[0] + bb[3])
    cs = []
    zl = meta["lamp"]["z"]
    for z in list(np.arange(meta["yoke_top"] + 0.2, meta["gland"] - 0.1, 0.25)) + list(np.arange(meta["gland"] + 0.8, 11.5, 0.25)):
        if zl - 0.40 <= z <= zl + 1.10: continue          # taxi-light relief band
        s = section(wh + al, z)
        comps = [q for q in polys(s) if q.distance(Point(xst, 0)) < 1.5]
        if comps: c = min(comps, key=lambda q: q.centroid.distance(Point(xst, 0))).centroid; cs.append((z, c.x, c.y))
    cs = np.array(sorted(cs))
    k = np.polyfit(cs[:, 0], cs[:, 1], 1)[0]
    rake = abs(math.degrees(math.atan(k)))
    r["G-STATION"] = dict(ok=abs(xst - 24.85) <= 0.15 and rake <= 1.0, t="nose axle X %.3f (24.85 +- 0.15), exposed rake %.3f deg (<= 1.0)" % (xst, rake))
    allm = wh + al + chm
    r["G-COMP"] = dict(ok=len(bodies(allm)) == 1, t="nose bodies %d (need 1)" % len(bodies(allm)))
    return r


def run_all(run, controls_mode=None):
    build = json.loads((Path(run) / "build.json").read_text())
    res = {}
    for name in ("WR", "WL", "BR", "BL"):
        meta = build["units"][name]
        leg, truck, leg_al, truck_al = unit_gates(run, name, meta, res)
        stops_gates(meta, res, name, res[name]["mass"], truck_al=truck_al)
        parts = load(run, name)
        chrome_gate(run, name, meta, res, leg_al, parts["white"])
        rim_gate(parts, meta["rims"], res, name)
        first_gate(parts, res, name, 4 if meta["kind"] == "W" else 6)
        if meta["kind"] == "W": wstrut_gate(run, name, meta, res)
    nm = build["units"]["N"]
    nose_gates(run, nm, res)
    Pn = Path(run) / "stl/print"
    np_ = {c: tm2mf(Pn / ("N__%s.stl" % c)) for c in ("white", "alloy", "charcoal")}
    # nose print frame: axle at u 0, z 3.175
    rims = [dict(u=0.0, v=x["v"], vo=x["vo"]) for x in nm["rims"]]
    rim_gate(np_, rims, res, "N", nose=True)
    first_gate(np_, res, "N", 2)
    # nose chrome: gland - yoke top
    res["N"]["G-CHROME"] = dict(ok=3.70 <= nm["chrome"] <= 4.25, t="gland %.3f - yoke top %.3f = %.3f (3.70..4.25)" % (nm["gland"], nm["yoke_top"], nm["chrome"]))
    return build, res


# ---------------------------------------------------------------------------------------- strap moments (four cases)
def strap_moments(build, res):
    """A380 moments on the strap (bottom of the eye under the bore), N.mm. Airframe mass from the N12 kit slice masses."""
    g = 9.81e-3   # N per g
    M_AF = 640.0  # g, airframe resting on the gear (kit 686.37 g less stand and gear, rounded up)
    out = {}
    for name in ("WR", "WL", "BR", "BL"):
        if name not in res or "mass" not in res[name]: continue     # controls read only the units they test
        m = res[name]["mass"]; meta = build["units"][name]; bore = meta["bore"]
        L = bore   # span across the bore
        F_hang = m["truck_g"] * g * 2.0        # hanging truck with a x2 handling factor, pin bears on the strap
        M_hang = F_hang * L / 4
        # table bearing: pin top on bore top (B); the load path is pin -> bore crown -> neck; the strap is off the path.
        # bound it by the closed-ring moment at 90 deg from a diametral load, 0.182 P R (R = mean eye radius)
        Rm = (bore / 2 + meta.get("od", bore + 1.24) / 2) / 2
        P_tab = (0.43 * M_AF * g) if meta["kind"] == "B" else 0.0
        M_tab = 0.182 * P_tab * Rm
        P_set = (0.86 * M_AF * g) if meta["kind"] == "B" else m["truck_g"] * g * 2   # one B first touch takes both B shares
        M_set = 0.182 * P_set * Rm
        # stock withdrawal: the stock is 0.24 clear of the strap; a 2 N snag force at the strap's lower face, lever h/2
        M_stk = 2.0 * 0.36
        out[name] = dict(hang=M_hang, table=M_tab, setdown=M_set, stock=M_stk, M=max(M_hang, M_tab, M_set, M_stk))
    return out


def report(res, M):
    for name in ("WR", "WL", "BR", "BL", "N"):
        r = res[name]
        if name in M:
            strap_gate(res, name, M[name]["M"])
            info("%s strap moments N.mm: hang %.4f (truck weight x2 on the strap, span = bore), table %.4f (pin->crown->neck; ring bound 0.182PR), set-down %.4f (one B takes both B shares), stock %.4f (2 N snag x 0.36) -> M %.4f" % (
                name, M[name]["hang"], M[name]["table"], M[name]["setdown"], M[name]["stock"], M[name]["M"]))
        for k in ("G-COMP", "G-EYE", "G-RETAIN", "G-STRAP", "G-SWING", "G-HANG", "G-OVER", "G-TABLE-CLEAR", "G-RETURN", "G-CHROME",
                  "G-RIM", "G-FIRST-CAD", "G-WSTRUT", "G-STATION"):
            if k in r: gate("%s %s" % (k, name), r[k]["ok"], r[k]["t"])


def wstrut_a12_controls(run, positive_runs=()):
    """A12.2 K1-K7 on the run's WR (run_c994), read with the A12.1 gate; each must FAIL. Plants are the lead's
    (rulings/a12/wstrut_a12.py). Positive reads (INFO) on other runs: the pinned read and the as-ruled check."""
    import copy
    build = json.loads((Path(run) / "build.json").read_text()); meta = build["units"]["WR"]; up = meta["upper"]
    B = Path(run) / "stl/body"; leg = tm2mf(B / "WR-leg__white.stl") + tm2mf(B / "WR-leg__alloy.stl")
    Ys = meta["Ys"]; X = 167.875
    a = np.array(up["stay"]["a"]); b = np.array(up["stay"]["b"])
    d = b - a; L = float(np.linalg.norm(d)); dn = d / L
    ang = math.degrees(math.acos(dn[2])) * (1 if dn[1] < 0 else -1)

    def web(zw0=ZW0, rr=RROD_W):
        return md.Manifold.batch_hull([cyl_z(X, Ys, RC_W, zw0, ZW1), md.Manifold.cylinder(L, rr, rr, SEG).rotate((ang, 0, 0)).translate(tuple(a))
                                       .trim_by_plane((0, 0, 1), zw0).trim_by_plane((0, 0, -1), -ZW1)])

    def bx(x0, x1, y0, y1, z0, z1): return md.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
    plants = [("K1-COLLAR", "ring r 1.20 at z 10.20-11.00", cyl_z(X, Ys, 1.20, 10.20, 11.00)),
              ("K2-OUTBOARD-PAD", "box x +-0.50, y Ys+0.90..+1.25 (0.20 proud), z 10.40-10.60", bx(X - 0.5, X + 0.5, Ys + 0.90, Ys + 1.25, 10.40, 10.60)),
              ("K3-FORE-PAD", "box x Xs+0.95..+1.25, y Ys-1.60..-0.60, z 10.40-10.90 (on the web)", bx(X + 0.95, X + 1.25, Ys - 1.60, Ys - 0.60, 10.40, 10.90)),
              ("K4-WEB-LOW", "web hull built with zw0 9.54", web(zw0=9.54)),
              ("K5-FAT-LUG", "web hull with the rod at r 0.725", web(rr=0.725)),
              ("K6-WEB-9.84", "web hull with zw0 9.84 (one rung down)", web(zw0=9.84))]
    for k, note, pl in plants:
        r = {"WR": {}}; wstrut_gate(run, "WR", meta, r, leg=leg + pl)
        g = r["WR"]["G-WSTRUT"]
        ctl("C-WSTRUT-%s WR" % k, g["ok"], "%s on %s WR -> G-WSTRUT %s (as ruled %s) %s" % (note, Path(run).name, "PASS" if g["ok"] else "FAIL", g["asrule"], g["t"][:420]))
    up7 = copy.deepcopy(up); up7["stay_web"]["zw0"] = 9.84
    r = {"WR": {}}; wstrut_gate(run, "WR", meta, r, leg=leg, up=up7); g = r["WR"]["G-WSTRUT"]
    geo_ok = g["cont"] and g["band"][0] <= 0.60 + 1e-6 and g["band"][1] <= 2.60
    ctl("C-WSTRUT-K7-META WR", g["ok"], "build.json stay_web.zw0 edited to 9.84, geometry unchanged (the station read alone %s: band %.2f / %.3f) -> G-WSTRUT %s; %s" % (
        "passes" if geo_ok else "fails", g["band"][0], g["band"][1], "PASS" if g["ok"] else "FAIL", g["t"][g["t"].find("R4 envelope"):][:260]))
    for pr in positive_runs:
        bj = json.loads((Path(pr) / "build.json").read_text())
        for nm in ("WR", "WL"):
            r = {nm: {}}; wstrut_gate(pr, nm, bj["units"][nm], r); g = r[nm]["G-WSTRUT"]
            info("A12.2 positive %s %s: pinned read band %.2f / %.3f, one section each %s; build.json as ruled %s -> G-WSTRUT %s" % (
                Path(pr).name, nm, g["band"][0], g["band"][1], g["cont"], g["asrule"], "PASS" if g["ok"] else "FAIL"))


CONTROLS = [  # (ctl name, unit, gate key that must fail, note)
    ("eye_fill", "WR", "G-EYE", "fill the eye"),
    ("eye_slit", "BR", "G-RETAIN", "0.10 slit in the eye"),
    ("strap_b100", "WR", "G-STRAP", "strap breadth 1.00"),
    ("strap5", "BR", "G-STRAP", "delete one strap course"),
    ("pin_clip", "WR", "G-COMP", "clip one pin foot (bite/closure)"),
    ("pin_sever", "BR", "G-COMP", "sever a pin root"),
    ("through_axle", "WR", "G-SWING", "full Ø1.20 through-axle at u +2.15 W"),
    ("through_axle", "BR", "G-SWING", "full Ø1.20 through-axle at u -2.10 B"),
    ("tyre_lift", "BR", "G-FIRST-CAD", "one tyre lifted 0.24"),
    ("planted_stop", "WR", "G-HANG", "planted stop at W +12.50 world"),
    ("planted_stop", "BR", "G-HANG", "planted stop at B +3.50 world"),
    ("table_contact", "WR", "G-TABLE-CLEAR", "planted table contact at 0.00"),
    ("no_hang_land", "BR", "G-HANG", "designed hang land deleted"),
    ("dishless", "WR", "G-RIM", "one wheel without a dish"),
    ("flush325", "BR", "G-RIM", "N12 flush Ø3.25 rim"),
    ("ligament032", "WR", "G-WSTRUT", "0.32 ligament at the door root"),
    ("spindle_gap", "WR", "G-WSTRUT", "deleted spindle station"),
    ("n12_slab", "WR", "G-WSTRUT", "N12 slab upper"),
    ("nose_x2520", "N", "G-STATION", "planted nose axle X 25.20"),
    ("raked", "N", "G-STATION", "N12 raked leg"),
    ("dishless_n", "N", "G-RIM", "nose wheel without a dish"),
]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--controls", action="store_true")
    ap.add_argument("--build-args", default="")
    ap.add_argument("--only-ctl", default="", help="comma list: run only these CONTROLS builds (A12: ligament032,spindle_gap,n12_slab)")
    ap.add_argument("--wstrut-controls", action="store_true", help="A12.2 K1-K7 on this run's WR")
    ap.add_argument("--positive", default="", help="comma list of runs for the A12.2 positive INFO reads")
    a = ap.parse_args()
    run = Path(a.run)
    LOGF[0] = str(run / "gates_cad.log"); open(LOGF[0], "w").close()
    build, res = run_all(run)
    M = strap_moments(build, res)
    report(res, M)
    # computational strap controls
    cap = 15.0 * 1.16 * 0.72 ** 2 / 6
    s = 6 * (1.10 * cap) / (1.16 * 0.72 ** 2)
    ctl("C-STRAP-CAP", s < 15.0, "M = 1.10 x capacity (%.4f N.mm) at b 1.16, h 0.72 -> sigma %.2f MPa (< 15 required)" % (1.10 * cap, s))
    rm = res["WR"]["mass"]
    ctl("C-RETURN-BALANCED", False, "truck balanced about the pin (CoM u 0, z %.3f): lever 0.000 < %.3f" % (rm["truck_com_z"], 3 * MU * R_PIN))
    (run / "gates_cad.json").write_text(json.dumps(dict(res=res, M=M), indent=1, default=str))
    if a.controls:
        done = {}
        only = [x for x in a.only_ctl.split(",") if x]
        for c, unit, key, note in CONTROLS:
            if only and c not in only: continue
            cd = run / "ctl" / c
            if c not in done:
                cmd = [PY, str(HERE / "upright_a380.py"), str(cd), "--ctl", c] + a.build_args.split()
                subprocess.run(cmd, check=True, capture_output=True)
                _, rc = run_all(cd); Mc = strap_moments(json.loads((cd / "build.json").read_text()), rc)
                for nm_ in Mc: strap_gate(rc, nm_, Mc[nm_]["M"])
                done[c] = rc
            rc = done[c]
            ctl("C-%s %s" % (c, unit), rc[unit][key]["ok"], "%s -> %s %s" % (note, key, rc[unit][key]["t"][:(700 if key == "G-WSTRUT" else 300)]))
    if a.wstrut_controls:
        wstrut_a12_controls(run, [x for x in a.positive.split(",") if x])
