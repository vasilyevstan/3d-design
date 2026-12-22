"""N6 A3 section 7 option 2: swappable bogie sets on the N5 key bar (legs unchanged = shipped P5 bytes).
Level set (table) and tilted set (stand: WR/WL 18.0, BR/BL 13.5 front-down), each a friction push-fit of the lug on the
leg's 1.40 square key bar: notch width (x) and lug thickness between the fork cheeks (y) sized for 0.02..0.06 deposited
interference per side. No glue, no lips, no clicks. P4 = 8 bogies + nose wheels (one plate, charcoal), sliced with
the N5 gear-plate settings.
Gates here: GX interference (deposited P4 bogies vs the shipped P5 legs), G7-S (stand pose: deposited notch angle,
nothing else touching), CAD G3X (walls, one body). G7-T runs through n5_c03 + n5_g7l on the shipped P1/P2/P5 + new P4.
usage: python n6opt2.py OUT [NOTCH_LEVEL NOTCH_TILT LUG_T]"""
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import manifold3d as md
import shapely as sh
import shapely.affinity as sa

import sys as _s, pathlib as _p; _h = _p.Path(__file__).resolve().parent; _s.path[:0] = [str(_h), str(_h.parent/"n5")]; _s.path.append(str(_h.parent))  # repo: scripts/n6, scripts/n5, scripts
import n5_gear as G
import n5_screen as S
from c2_geometry import save_mesh, write, array_mesh
from c3_detail import arr, box, union

R = Path(__import__("os").environ.get("A380_WORK", Path(__file__).resolve().parents[2]/"work"))  # work tree holding n5/ and n6/ build folders
N5 = R/"n5"
P5_DIR = N5/"gear/plates6/legs"            # shipped P5 (kit k14 / 193ca60)
G9 = N5/"gear/g9s"           # the shipped N5 gear kit (g9 legs/bogies + doors-t2)
GK = json.loads((G9/"gearkit.json").read_text())
HB = G.FIXED["bar"]/2
F = G.FORK["grid"]
RC = G.FIXED["notch"]/2+.05                # N5 cheek half-width in x (legs unchanged)
STOP = {"WR": 18.0, "BR": 13.5}
THICK_TOP = .40
# r1 deposited: the 18 deg slanted notch prints 0.057 tighter than CAD at its tightest station (staircase) -> WR stand set +0.02
WR_T_NOTCH = float(__import__("os").environ.get("N6_WR_T_NOTCH", "1.34"))
OUT = None


def log(msg):
    print(msg, flush=True)
    with (OUT/"opt2.log").open("a") as f:
        f.write(msg+"\n")


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh(d["v"].astype(np.float32), d["f"].astype(np.uint32)))


def rot2(phi):
    c, s = np.cos(np.deg2rad(phi)), np.sin(np.deg2rad(phi))
    return np.array([[c, -s], [s, c]])


# ---------------- geometry (bogie frame: bar centre origin, level, x aft, y outboard, z up) ----------------
def leg_keepout(h, grow):
    """the N5 leg's trimmer rod + pad (fixed mode: pad at level + 0.30), grown by `grow`, bogie-frame coordinates at
    phi = 0 (leg frame)."""
    xp, Y = GK["info"][h]["xp"], GK["info"][h]["Y"]
    p = GK["info"][h]["pad"]
    pad = box((p[0]-xp-grow, p[1]-Y-grow, p[2]-G.ZP-grow), (p[3]-xp+grow, p[4]-Y+grow, p[5]-G.ZP+grow))
    L = G.SPEC[h]["L"]
    a = (RC+.15, 0., G.YOKE_Z+.45-G.ZP)
    b = (L+.25, 0., G.BEAM_Z[1]+.70+.30-.15)
    return pad+G.rod(a, b, .425+grow)


def bogie(h, notch, lug_t, tilt=0.):
    Sp = G.SPEC[h]
    xp = GK["info"][h]["xp"]
    xs = np.array(Sp["axles"])-xp
    parts = []
    for xa, off in zip(xs, Sp["off"]):
        for s in (1, -1):
            parts.append(G.tyre(xa, s*off, G.AXZ, s))
        parts.append(G.cyl_y(xa, G.AXZ, Sp["axle_d"]/2, -max(Sp["off"]), max(Sp["off"])))
    aft = max(Sp["L"]+.65, xs.max()+.55) if tilt == 0 else xs.max()+.55
    parts.append(box((xs.min()-.55, -.50, G.BEAM_Z[0]), (aft, .50, G.BEAM_Z[1])))
    outer = sh.union_all([G.disc(G.LUG_R), sh.box(-G.LUG_R, G.BEAM_Z[1]-.4, G.LUG_R, 0)])
    nt = sa.rotate(sh.box(-notch/2, -HB, notch/2, 3), -tilt, origin=(0, 0))
    lug = outer.difference(nt)
    # interference thickness only up to leg-frame z = bar top + THICK_TOP (the BR cuff bottom sits at bar centre + 1.30;
    # above the band the lug stays the N5 1.40, 0.08 clear of the cheeks)
    band = sa.rotate(sh.box(-5, -5, 5, HB+THICK_TOP), -tilt, origin=(0, 0))
    # above leg-frame z = bar centre + 1.15 the lug narrows to 1.10 (BR cuff underside corner at y 0.78, z 1.30:
    # N5 1.40 lug leaves 0.12 there; 1.10 leaves >= 0.23)
    mid = sa.rotate(sh.box(-5, -5, 5, 1.15), -tilt, origin=(0, 0))
    parts.append(G.prism_xz(lug, -.55, .55))
    parts.append(G.prism_xz(lug.intersection(mid), -G.LUG_T/2, G.LUG_T/2))
    parts.append(G.prism_xz(lug.intersection(band), -lug_t/2, lug_t/2))
    m = union(parts)
    if tilt:
        # stand set: the beam must clear the leg's rod/pad (they sit 0.30 over the LEVEL beam). Deepen the beam under the
        # keep-out (stand-only part, below the beam) and cut the keep-out (rod/pad grown 0.20) rotated into the bogie frame.
        L = Sp["L"]
        m = m+box((L-1.2, -.50, -2.60), (min(aft, L+1.6), .50, G.BEAM_Z[0]+.01))
        ko = leg_keepout(h, .20).transform(np.c_[G.rot_y(-tilt), np.zeros(3)])
        m = m-ko
    return m


def world(m, h, tilt=0., left=False):
    xp, Y = GK["info"][h]["xp"], GK["info"][h]["Y"]
    w = m.transform(np.c_[G.rot_y(tilt), np.array([xp, Y, G.ZP])])
    return w.mirror((0, 1, 0)) if left else w


# ---------------- plate ----------------
PLATE = {  # name: (hand, tilted, left, centre)
    "WR-bogie": ("WR", False, False, (70, 80)), "WL-bogie": ("WR", False, True, (70, 150)),
    "BR-bogie": ("BR", False, False, (140, 80)), "BL-bogie": ("BR", False, True, (140, 150)),
    "WR-bogie-T": ("WR", True, False, (60, 215)), "WL-bogie-T": ("WR", True, True, (105, 215)),
    "BR-bogie-T": ("BR", True, False, (155, 215)), "BL-bogie-T": ("BR", True, True, (210, 215)),
}
SUP = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
           support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
           support_object_xy_distance="0.22", support_interface_spacing="0.2")


def build(out, notch_l, notch_t, lug_t):
    P, info = {}, {}
    (out/"parts").mkdir(parents=True)
    for name, (h, tl, left, c) in PLATE.items():
        nt = (WR_T_NOTCH if h == "WR" else notch_t) if tl else notch_l
        m = bogie(h, nt, lug_t, STOP[h] if tl else 0.)
        assert len(m.decompose()) == 1, (name, len(m.decompose()))
        pw = world(m, h, 0., left)                       # print frame: level, treads on Z 0 (as N5)
        P[name] = pw
        save_mesh(out/"parts"/(name+".npz"), pw)
        save_mesh(out/"parts"/(name+"-posed.npz"), world(m, h, STOP[h] if tl else 0., left))
        info[name] = dict(hand=h, tilted=tl, left=left, centre=c, stop=STOP[h] if tl else 0., notch=nt, lug_t=lug_t,
                          vol=float(G.mass_props(m)[0]))
    P["N-wheels"] = load(G9/"parts/N-wheels.npz")
    info["N-wheels"] = dict(centre=(200, 115))
    return P, info


def slice_p4(out, P, info):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    dst = out/"bogies"
    dst.mkdir()
    objects, objs, layout = [], {}, {}
    for i, name in enumerate(list(PLATE)+["N-wheels"]):
        pm = P[name]
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        c = info[name]["centre"]
        off = np.r_[np.asarray(c, float)-bb[:, :2].mean(0), -bb[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(pm.translate(tuple(off))))
        objects.append(dict(path=stl[0], count=1, filaments=[2], assemble_index=[i+1]))
        objs[str(i+1)] = dict(name=name, extruder=2, settings=dict(wall_loops="3", brim_type="no_brim", enable_support="1", **SUP))
        layout[name] = dict(rot=[0, 0, 0], offset=off.tolist(), centre=list(c), bbox=(bb+off).tolist())
        info[name]["offset"] = off.tolist()
    write(dst/"plates.json", dict(plates=[dict(plate_name="N6 gear bogies (level + stand sets)", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", objs)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **SUP)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    return dst, cost


# ---------------- deposited measurement ----------------
def layers(p3):
    return S.layers_of(p3.parent) if p3.name == "sliced.3mf" else None


def bogie_sec(FP, name, info, ys):
    """deposited xz section of a printed (level, upright) bogie at bogie y = ys, bogie frame (bar centre origin)."""
    o = info[name]["offset"]
    sgn = -1 if info[name].get("left") else 1
    xp, Y = GK["info"][info[name]["hand"]]["xp"], GK["info"][info[name]["hand"]]["Y"]
    ox, oy = o[0]+xp, o[1]+sgn*Y
    line_y = oy+sgn*ys
    rects = []
    for L in FP:
        g = L["per"].get(name)
        if g is None:
            continue
        cut = g.intersection(sh.LineString([(ox-30, line_y), (ox+30, line_y)]))
        z0, z1 = L["z"]-L["h"]-o[2]-G.ZP, L["z"]-o[2]-G.ZP
        for seg in sh.get_parts(cut):
            xs = sh.get_coordinates(seg)[:, 0]-ox
            if len(xs) >= 2 and xs.max()-xs.min() > 1e-4:
                rects.append(sh.box(xs.min(), z0, xs.max(), z1))
    return sh.union_all(rects).buffer(0) if rects else sh.Polygon()


def lug_y(FP, name, info, xr, zr):
    """deposited lug y extent (bogie frame, outboard +) over the x window xr and z window zr (bogie frame)."""
    o = info[name]["offset"]
    sgn = -1 if info[name].get("left") else 1
    xp, Y = GK["info"][info[name]["hand"]]["xp"], GK["info"][info[name]["hand"]]["Y"]
    ox, oy = o[0]+xp, o[1]+sgn*Y
    lo, hi = [], []
    for L in FP:
        zc = L["z"]-L["h"]/2-o[2]-G.ZP
        if not zr[0] <= zc <= zr[1]:
            continue
        g = L["per"].get(name)
        if g is None:
            continue
        win = g.intersection(sh.box(ox+xr[0], oy-1.2, ox+xr[1], oy+1.2))
        for p in sh.get_parts(win):
            b = p.bounds
            if b[1] < oy < b[3]:                       # the lug (straddles the centre plane)
                lo.append(b[1]-oy); hi.append(b[3]-oy)
    if not lo:
        return None
    ts = [h_-l_ for l_, h_ in zip(lo, hi)]
    return dict(t_min=float(min(ts)), t_max=float(max(ts)), n=len(lo), ts=ts)


def leg_measure(FP, lay, name, h, left):
    """shipped P5 leg: bar x width per slab (|y| <= 0.70 about the strut plane), fork gap (cheek inner faces) in y."""
    o = lay[name]["offset"]
    xp, Y = GK["info"][h]["xp"], GK["info"][h]["Y"]
    sg = -1 if left else 1
    rows, cheek = [], []
    for L in FP:
        g = L["per"].get(name)
        if g is None:
            continue
        zt, zb = L["z"], L["z"]-L["h"]
        # print z = -sg*y_air + o2  ->  y_air = sg*(o2 - z); relative to the strut plane, outboard +: y_rel = (o2 - z) - Y
        y_hi, y_lo = (o[2]-zb)-Y, (o[2]-zt)-Y
        # print (x, y) = (x_air + o0, sg*z_air + o1)
        sec = sa.affine_transform(g, [1, 0, 0, sg, -o[0]-xp, -sg*(o[1])-G.ZP])
        bar = sec.intersection(sh.box(-HB-.3, -HB-.3, HB+.3, HB+.02))
        if abs((y_lo+y_hi)/2) <= G.LUG_T/2 and not bar.is_empty:      # bar between the cheeks only
            b = bar.bounds
            rows.append(dict(y=(y_lo+y_hi)/2, w=b[2]-b[0], x0=b[0], x1=b[2], bot=b[1]))
        probe = sec.intersection(sh.box(-RC+.02, HB+.15, RC-.02, HB+.55))     # cheek region above the bar
        if probe.area > .05:
            cheek.append((y_lo, y_hi))
    inner = [c for c in cheek if c[1] <= 0.] , [c for c in cheek if c[0] >= 0.]
    gap_lo = max(c[1] for c in inner[0]) if inner[0] else None
    gap_hi = min(c[0] for c in inner[1]) if inner[1] else None
    return dict(rows=rows, gap=(gap_lo, gap_hi), w_max=max(r["w"] for r in rows), w_min=min(r["w"] for r in rows),
                x0_min=min(r["x0"] for r in rows), x1_max=max(r["x1"] for r in rows))


def notch_rows(FP, name, info, tilt, z_band=(-HB+.10, HB-.02)):
    """deposited notch (leg frame = bogie section rotated by +tilt): free horizontal width around x = 0 per 0.02 z,
    plus wall points for the axis angle fit."""
    out = []
    for ys in np.arange(-.60, .601, .12):
        sec = bogie_sec(FP, name, info, ys)
        if sec.is_empty:
            continue
        sec = sa.rotate(sec, tilt, origin=(0, 0))
        for z in np.arange(z_band[0], z_band[1]+1e-9, .02):
            if sec.contains(sh.Point(0, z)):      # floor/overhang row: not a wall-to-wall width
                continue
            cut = sec.intersection(sh.LineString([(-3, z), (3, z)]))
            xs = [p for g in sh.get_parts(cut) for p in sh.get_coordinates(g)[:, 0]]
            left = max([x for x in xs if x < 0] or [-3]); right = min([x for x in xs if x > 0] or [3])
            out.append((ys, z, left, right))
    return np.array(out)


def axis_angle(rows):
    """angle (deg) of the deposited notch axis in the leg frame: least-squares slope of the wall mid-line x(z)."""
    mid = (rows[:, 2]+rows[:, 3])/2
    a = np.polyfit(rows[:, 1], mid, 1)[0]
    return float(np.degrees(np.arctan(a)))


def stand_aircraft():
    D = np.array(json.loads((R/"roof-stand-05/stand.json").read_text())["display"], float)
    D[:3, 3] *= G.K
    inv = np.linalg.inv(D)
    d = np.load(N5/"stand/s7/stand.npz")
    v = d["v"].astype(float)@inv[:3, :3].T+inv[:3, 3]
    return md.Manifold(md.Mesh(v.astype(np.float32), d["f"].astype(np.uint32)))


def g7s_clear(out, info):
    """stand pose, tilted sets seated on the shipped legs: nothing but the key (bar in notch, lug between cheeks) touches.
    leg (minus the key zone) >= 0.15, airframe (fuselage, wings, engines) >= 0.50, stand >= 0.50."""
    air = [load(f) for f in sorted((G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))]
    stand = stand_aircraft()
    res, allok = {}, True
    def gaps(b, leg, key):
        return dict(leg=b.min_gap(leg-key, 2.), air=min(b.min_gap(a, 2.) for a in air), stand=b.min_gap(stand, 2.))
    for name, (h, tl, left, _) in PLATE.items():
        b = load(out/"parts"/(name+"-posed.npz"))
        leg = load(G9/"parts"/(name[:2]+"-leg.npz"))
        xp, Y = GK["info"][h]["xp"], GK["info"][h]["Y"]*(-1 if left else 1)
        # key zone = exactly the leg's bar and the two cheeks (the intended contacts), grown 0.03; yoke, cuff, rod, pad,
        # strut and door stay in the check. Left legs are mirrored (bed cheek inboard).
        sg = -1 if left else 1
        cz = (G.ZP-HB-.05-.03, G.YOKE_Z+.01)
        yb = sorted((Y+sg*(F["inner"]-.03), Y+sg*(F["out_bed"]+.03))); yt = sorted((Y-sg*(F["out_top"]+.03), Y-sg*(F["inner"]-.03)))
        key = (box((xp-HB-.03, Y-F["inner"]-.05, G.ZP-HB-.03), (xp+HB+.03, Y+F["inner"]+.05, G.ZP+HB+.03))
               + box((xp-RC-.03, yb[0], cz[0]), (xp+RC+.03, yb[1], cz[1])) + box((xp-RC-.03, yt[0], cz[0]), (xp+RC+.03, yt[1], cz[1])))
        g = gaps(b, leg, key)
        if not tl:
            g["stand"] = None              # level (table) set: no stand
        ok = g["leg"] >= .15 and g["air"] >= .50 and (not tl or g["stand"] >= .50)
        allok &= ok
        res[name] = dict(g, ok=bool(ok))
        log("G7-S clearance %s at %.1f deg on the shipped leg (%s set): leg (outside the key) %.3f (>= 0.15), airframe %.3f (>= 0.50), stand %s (>= 0.50) -> %s"
            % (name, STOP[h] if tl else 0., "stand" if tl else "table", g["leg"], g["air"], "n/a" if g["stand"] is None else "%.3f" % g["stand"], "PASS" if ok else "FAIL"))
        if name == "WR-bogie-T":
            # control: inject a 0.05 interference contact between the bogie beam and the leg pad (secondary rod/beam contact)
            p = GK["info"][h]["pad"]
            inj = b+box((p[0]+.1, p[1]+.1, p[2]-.6), (p[3]-.1, p[4]-.1, p[2]+.05))
            gc = gaps(inj, leg, key)
            bad = not (gc["leg"] >= .15 and gc["air"] >= .50 and gc["stand"] >= .50)
            log("CONTROL G7-S injected 0.05 beam/pad contact on WR-bogie-T: leg gap %.3f -> %s" % (gc["leg"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
            # control: the tilted set without the keep-out cut (rod/pad not cleared)
            raw = world(bogie(h, info[name]["notch"], info[name]["lug_t"], 0.), h, STOP[h], left)
            gr = gaps(raw, leg, key)
            bad = gr["leg"] < .15
            log("CONTROL G7-S level-notch bogie forced to 18.0 (no keep-out): leg gap %.3f -> %s" % (gr["leg"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    res["ok"] = bool(allok)
    return res


def main(out, notch_l, notch_t, lug_t):
    global OUT
    OUT = out
    reuse = (out/"info.json").exists()
    out.mkdir(parents=True, exist_ok=reuse)
    res = dict(params=dict(notch_level=notch_l, notch_tilt=notch_t, lug_t=lug_t))
    log("OPT2 params: notch level %.3f, notch tilted %.3f, lug thickness %.3f (bar 1.40, fork gap CAD %.2f)" % (notch_l, notch_t, lug_t, 2*F["inner"]))
    if not reuse:
        P, info = build(out, notch_l, notch_t, lug_t)
    # ---- G3X CAD
    for h in ("WR", "BR"):
        for tl in (0., STOP[h]):
            n = (WR_T_NOTCH if h == "WR" else notch_t) if tl else notch_l
            wall = np.sqrt(G.LUG_R**2-HB**2)-n/2
            log("G3X %s tilt %.1f: notch %.3f, wall at bar top %.3f (>= 0.45), lug %.3f, one body -> %s" % (h, tl, n, wall, lug_t, "PASS" if wall >= .45 else "FAIL"))
    # ---- slice P4
    if reuse:
        info = json.loads((out/"info.json").read_text()); dst = out/"bogies"; cost = info.pop("_cost")
    else:
        dst, cost = slice_p4(out, P, info)
        write(out/"info.json", dict(info, _cost=cost))
    res["cost"] = cost
    ok13 = cost["seconds"] <= 3*3600 and cost["grams"] <= 10 and cost["transitions"] == 0
    log("GATE G13 gear plate bogies (8 bogies + nose wheels): %s %.2f g %d colour changes (caps 3 h / 10 g / 0) -> %s"
        % (cost["time"], cost["grams"], cost["transitions"], "PASS" if ok13 else "FAIL"))
    lay4 = json.loads((dst/"layout.json").read_text())
    LB = S.layers_of(dst)
    FBx, FBn = S.footprints(LB, lay4, True), S.footprints(LB, lay4, False)
    iso = S.isolated(FBn, lay4)
    log("P4 isolated starts (non-support, min-material): %d %s" % (len(iso), [(e["obj"], e["z"], e["xy_local"]) for e in iso[:8]]))
    res["isolated"] = iso
    # ---- shipped P5 legs
    lay5 = json.loads((P5_DIR/"layout.json").read_text())
    LL = S.layers_of(P5_DIR)
    FLx, FLn = S.footprints(LL, lay5, True), S.footprints(LL, lay5, False)
    legs = {}
    for nm, h, left in (("WR-leg", "WR", False), ("WL-leg", "WR", True), ("BR-leg", "BR", False), ("BL-leg", "BR", True)):
        mx, mn = leg_measure(FLx, lay5, nm, h, left), leg_measure(FLn, lay5, nm, h, left)
        legs[nm] = dict(bar_w_max=mx["w_max"], bar_w_min=mn["w_min"], gap=mx["gap"], slabs=len(mx["rows"]))
        log("P5 %s (shipped bytes): bar x width %.3f..%.3f over %d slabs; fork gap faces y %s -> %.3f" % (
            nm, mn["w_min"], mx["w_max"], len(mx["rows"]), np.round(mx["gap"], 3).tolist(),
            (mx["gap"][1]-mx["gap"][0]) if None not in mx["gap"] else -1))
    res["legs"] = legs
    # ---- GX interference per side, both axes
    res["GX"] = {}
    allok = True
    for name, (h, tl, left, _) in PLATE.items():
        leg = ("W" if h[0] == "W" else "B")+("L" if left else "R")+"-leg"
        lg = legs[leg]
        tilt = STOP[h] if tl else 0.
        rx, rn = notch_rows(FBx, name, info, tilt), notch_rows(FBn, name, info, tilt)
        nw_min = float((rx[:, 3]-rx[:, 2]).min()); nw_max = float((rn[:, 3]-rn[:, 2]).max())
        ix_lo = (lg["bar_w_min"]-nw_max)/2; ix_hi = (lg["bar_w_max"]-nw_min)/2
        # y: lug (deposited, xy-plane) in the strips the cheeks overlap: x in [notch/2, RC] above the bar, z 0.75..1.15
        yx = lug_y(FBx, name, info, (-RC, RC), (HB+.05, HB+.33))     # lug between the cheeks, above the bar
        yn = lug_y(FBn, name, info, (-RC, RC), (HB+.05, HB+.33))
        gap = lg["gap"][1]-lg["gap"][0]
        iy_lo = (yn["t_min"]-gap)/2; iy_hi = (yx["t_max"]-gap)/2
        ang = axis_angle(rx)
        # fit statistic (disclosed): a rigid bar/fork must pass the TIGHTEST deposited station and grips there. Per side:
        # tightest-station interference certified 0.02..0.06 (low bound from the shrunk footprints, high bound from the
        # grown ones), and the bar/lug in interference (shrunk bound > 0) over >= 50 % of the measured stations.
        kx = {(r[0], round(r[1], 3)): r[3]-r[2] for r in rx}; kn = {(r[0], round(r[1], 3)): r[3]-r[2] for r in rn}
        both = sorted(set(kx) & set(kn))
        ix_lo = max((lg["bar_w_min"]-kn[k])/2 for k in both); ix_hi = max((lg["bar_w_max"]-kx[k])/2 for k in both)
        fx = float(np.mean([(lg["bar_w_min"]-kn[k]) > 0 for k in both]))
        iy_lo = (max(yn["ts"])-gap)/2; iy_hi = (max(yx["ts"])-gap)/2
        fy = float(np.mean([(t-gap) > 0 for t in yn["ts"]]))
        ok = .02 <= ix_lo and ix_hi <= .06 and .02 <= iy_lo and iy_hi <= .06 and fx >= .5 and fy >= .5
        allok &= ok
        res["GX"][name] = dict(notch_min=nw_min, notch_max=nw_max, ix=(ix_lo, ix_hi), lug=(yn["t_min"], yx["t_max"]), gap=gap, iy=(iy_lo, iy_hi), fx=fx, fy=fy,
                               axis_deg=ang, ok=bool(ok))
        log("GX %s on %s: notch deposited %.3f..%.3f vs bar %.3f..%.3f -> notch stations %.3f..%.3f; lug %.3f..%.3f vs fork gap %.3f -> "
            "y interference per side %.3f..%.3f (tightest station, each 0.02..0.06); stations in interference x %.0f%% y %.0f%% (>= 50%%) -> %s" % (name, leg, nw_min, nw_max, lg["bar_w_min"], lg["bar_w_max"], ix_lo, ix_hi,
            yn["t_min"], yx["t_max"], gap, iy_lo, iy_hi, 100*fx, 100*fy, "PASS" if ok else "FAIL"))
    # control: the N5 published bogie (notch 1.50, lug 1.40) on the same legs, from the shipped P4 bytes
    P4N5 = N5/"gear/plates4/bogies"
    lay4o = json.loads((P4N5/"layout.json").read_text())
    LO = S.layers_of(P4N5)
    FOx, FOn = S.footprints(LO, lay4o, True), S.footprints(LO, lay4o, False)
    info_o = {k: dict(offset=v["offset"], hand=("WR" if k[0] == "W" else "BR"), left=k[1] == "L", notch=1.50) for k, v in lay4o.items() if k != "N-wheels"}
    for name in ("WR-bogie", "BR-bogie"):
        lg = legs[name[:2]+"-leg"]
        rx, rn = notch_rows(FOx, name, info_o, 0.), notch_rows(FOn, name, info_o, 0.)
        nw_min, nw_max = float((rx[:, 3]-rx[:, 2]).min()), float((rn[:, 3]-rn[:, 2]).max())
        yx = lug_y(FOx, name, info_o, (-RC, RC), (HB+.05, HB+.33))
        yn = lug_y(FOn, name, info_o, (-RC, RC), (HB+.05, HB+.33))
        gap = lg["gap"][1]-lg["gap"][0]
        kx = {(r[0], round(r[1], 3)): r[3]-r[2] for r in rx}; kn = {(r[0], round(r[1], 3)): r[3]-r[2] for r in rn}
        both = sorted(set(kx) & set(kn))
        ix = (max((lg["bar_w_min"]-kn[k])/2 for k in both), max((lg["bar_w_max"]-kx[k])/2 for k in both))
        iy = ((max(yn["ts"])-gap)/2, (max(yx["ts"])-gap)/2) if yx and yn else (-9, -9)
        bad = not (.02 <= ix[0] and ix[1] <= .06 and .02 <= iy[0] and iy[1] <= .06)
        log("CONTROL GX N5 published %s (notch 1.50, lug 1.40, shipped P4 bytes): x interference %.3f..%.3f, y %.3f..%.3f (max(0,.) = %.3f / %.3f) -> %s"
            % (name, *ix, *iy, max(0, ix[1]), max(0, iy[1]), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
        res.setdefault("GX_control", {})[name] = dict(ix=ix, iy=iy, failed=bool(bad))
    # tight control: the level WR deposits with the notch narrowed 0.10 (synthetic, applied to the measured width)
    g = res["GX"]["WR-bogie"]
    ixt = (g["ix"][0]+.05, g["ix"][1]+.05)     # notch 0.10 narrower: both bounds +0.05 per side
    log("CONTROL GX tight notch -0.10 (synthetic on the WR level deposits): x interference %.3f..%.3f -> %s" % (*ixt, "NEGATIVE CONTROL OK" if ixt[1] > .06 else "CONTROL PASSED (BAD)"))
    # ---- G7-S (stand set): deposited notch axis angle = seated bogie angle (bar square in the pressed notch)
    res["G7S"] = {}
    ang = {n: res["GX"][n]["axis_deg"]+(STOP[PLATE[n][0]] if PLATE[n][1] else 0.) for n in PLATE}
    for n in ("WR-bogie-T", "WL-bogie-T", "BR-bogie-T", "BL-bogie-T"):
        h = PLATE[n][0]
        # rows were measured in the leg frame (section rotated by +tilt): the residual axis angle is the error
        seat = STOP[h]+res["GX"][n]["axis_deg"]     # bar squares the notch: residual notch axis angle adds to the stop
        res["G7S"][n] = dict(seat=seat)
    for side in ("R", "L"):
        w, b = res["G7S"][f"W{side}-bogie-T"]["seat"], res["G7S"][f"B{side}-bogie-T"]["seat"]
        ok = abs(w-18) <= 1 and abs(b-13.5) <= 1 and 3.5 <= w-b <= 5.5
        res["G7S"]["ok_"+side] = bool(ok)
        log("G7-S seat angles (deposited notch axis, leg frame) %s side: WLG %.2f (18.0+-1) BLG %.2f (13.5+-1) differential %.2f (3.5..5.5) -> %s"
            % (side, w, b, w-b, "PASS" if ok else "FAIL"))
    for lab, w, b in (("notch rotated +4.70 deg (pad +0.30 analogue)", res["G7S"]["WR-bogie-T"]["seat"]+4.70, res["G7S"]["BR-bogie-T"]["seat"]),
                      ("WR set at the BR angle 13.5", res["G7S"]["BR-bogie-T"]["seat"], res["G7S"]["BR-bogie-T"]["seat"])):
        bad = not (abs(w-18) <= 1 and abs(b-13.5) <= 1 and 3.5 <= w-b <= 5.5)
        log("CONTROL G7-S %s: WLG %.2f BLG %.2f -> %s" % (lab, w, b, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    res["G7S_clear"] = g7s_clear(out, info)
    res["info"] = info
    (out/"opt2.json").write_text(json.dumps(res, indent=1, default=lambda a: a.tolist() if hasattr(a, "tolist") else str(a)))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    main(Path(a[0]).resolve(), *(float(x) for x in a[1:4]) if len(a) >= 4 else (1.32, 1.32, 1.64))
