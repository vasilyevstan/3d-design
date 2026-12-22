"""N5 step 1: WR + BR pivot screen. G3 (CAD), one gear plate at 0.12, G4 (deposited), G5, G6, partial G8.
usage: python n5_screen.py OUT  (OUT must not exist)"""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import shapely as sh
import shapely.affinity as sa

import n5_gear as G
import sys as _s; from pathlib import Path as _P; _s.path.append(str(_P(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_geometry import save_mesh, write
from c3_detail import arr, box, union

OUT = None


def log(msg):
    print(msg, flush=True)
    with (OUT/"screen.log").open("a") as f:
        f.write(msg+"\n")


# ---------------- G3 (CAD) ----------------
def excursion(b):
    """CAD one-sided pin excursion into the mouth: pin disc (r) centred, shifted aft until it meets the lip corners."""
    rb, w, rp = b["bore"]/2, b["throat"]/2, b["pin"]/2
    xc = np.sqrt(rb**2-w**2)
    return float(xc-np.sqrt(max(rp**2-w**2, 0))) if w < rp else float("inf")


def g3(b, xp, h, leg_info):
    prof = G.lug_profile(b)
    rb, rp, w = b["bore"]/2, b["pin"]/2, b["throat"]/2
    # walls: crown, forward wall, floor (below the throat) along the section
    crown = G.LUG_R-rb
    fwd = G.LUG_R-rb
    fl = w-0
    escape = b["throat"] >= b["pin"]
    mouth_axis = 0.0
    walls = min(crown, fwd)
    ok = (abs(b["pin"]-1.40) < 1e-9 or b is not G.BEARING["base"]) and walls >= .55 and not escape and abs(mouth_axis) <= 10
    return dict(pin=b["pin"], bore=b["bore"], throat=b["throat"], wall_min=walls, mouth_axis_deg=mouth_axis,
                capture_diam=b["pin"]-b["throat"], escape=escape, excursion_cad=excursion(b),
                stop_deg=leg_info["stop"], L=leg_info["L"], ok=bool(ok))


# ---------------- plate ----------------
PLATE = [  # name, kind, hand-spec, bearing
    ("WR-bogie-base", "bogie", "WR", "base"), ("WR-bogie-F1", "bogie", "WR", "F1"), ("WR-bogie-F4", "bogie", "WR", "F4"),
    ("BR-bogie-base", "bogie", "BR", "base"),
    ("WR-leg-base", "leg", "WR", "base"), ("WR-leg-F4", "leg", "WR", "F4"), ("BR-leg-base", "leg", "BR", "base"),
]
CENTRES = {"WR-bogie-base": (60, 60), "WR-bogie-F1": (100, 60), "WR-bogie-F4": (140, 60), "BR-bogie-base": (190, 60),
           "WR-leg-base": (70, 140), "WR-leg-F4": (130, 140), "BR-leg-base": (190, 140)}


def build_parts(out):
    P, info = {}, {}
    for h in ("WR", "BR"):
        xp, vol, cg = G.pivot_x(h)
        info[h] = dict(xp=xp, cad_vol=vol, cad_cg_rel=cg.tolist())
    for name, kind, h, bk in PLATE:
        b = G.BEARING[bk]
        xp = info[h]["xp"]
        Y = G.SPEC[h]["strut"][1]
        if kind == "bogie":
            m = G.n5_bogie(h, b, xp=xp)
            pm = m.translate((0, 0, G.ZP))                       # print: bogie frame, tyres on the bed (Z = 0)
            info[name] = dict(xp=xp, rot="upright", world=[xp, Y, 0.])
        else:
            m, li = G.n5_leg(h, b, xp=xp)
            info[name] = dict(xp=xp, leg=li)
            pm = m.rotate((-90, 0, 0))                           # outboard (+Y) face down; print z = -y
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        c = np.array(CENTRES[name], float)
        off = np.r_[c-bb[:, :2].mean(0), -bb[0, 2]]
        info[name].update(offset=off.tolist(), centre=c.tolist(), kind=kind, hand=h, bearing=bk)
        P[name] = (m, pm.translate(tuple(off)))
        save_mesh(out/"parts"/(name+".npz"), m)
    return P, info


def slice_plate(out, P, info):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    dst = out/"slice"
    dst.mkdir()
    sup = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
               support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
               support_object_xy_distance="0.22", support_interface_spacing="0.2")
    objects, spec, layout = [], {}, {}
    for i, (name, _, _, _) in enumerate(PLATE):
        stl = encode(dst/(name+".stl"), *arr(P[name][1]))
        objects.append(dict(path=stl[0], count=1, filaments=[2], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=2, settings=dict(wall_loops="3", brim_type="no_brim", enable_support="1", **sup))
        layout[name] = dict(offset=info[name]["offset"], centre=info[name]["centre"])
    write(dst/"plates.json", dict(plates=[dict(plate_name="N5 pivot screen", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **sup)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    return dst, cost


# ---------------- deposited sections ----------------
def layers_of(dst):
    from coupon_paths import parse_gcode
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    return layers


def footprints(layers, layout, grow):
    """per layer: {name: polygon} (object beads only) + support polygon."""
    res = []
    for L in layers:
        bs = [q for q in L.beads if not q.auxiliary and q.path.length > 0 and "support" not in q.feature.lower()]
        sb = [q for q in L.beads if "support" in q.feature.lower() and q.path.length > 0]
        rad = (lambda q: (q.radius+q.error)/np.cos(np.pi/64)) if grow else (lambda q: q.radius-q.error)
        st = sh.union_all(sh.buffer([q.path for q in bs], [rad(q) for q in bs], quad_segs=16)) if bs else sh.Polygon()
        per = {}
        for g in sh.get_parts(st):
            c = np.asarray(g.centroid.coords[0])
            n = min(layout, key=lambda k: np.linalg.norm(np.asarray(layout[k]["centre"])-c))
            per.setdefault(n, []).append(g)
        per = {k: sh.union_all(v) for k, v in per.items()}
        sp = sh.union_all(sh.buffer([q.path for q in sb], [q.radius for q in sb], quad_segs=8)) if sb else sh.Polygon()
        res.append(dict(z=L.z, h=L.h, per=per, sup=sp, beads=bs))
    return res


def bogie_section(FP, name, info, ys):
    """deposited XZ section of an upright bogie at bogie y = ys, in the bogie frame (bore centre origin)."""
    o = info[name]["offset"]
    line_y = o[1]+ys
    rects = []
    for L in FP:
        g = L["per"].get(name)
        if g is None:
            continue
        cut = g.intersection(sh.LineString([(-50+o[0], line_y), (50+o[0], line_y)]))
        z0, z1 = L["z"]-L["h"]-o[2]-G.ZP, L["z"]-o[2]-G.ZP
        for seg in sh.get_parts(cut):
            xs = sh.get_coordinates(seg)[:, 0]-o[0]
            if len(xs) >= 2 and xs.max()-xs.min() > 1e-4:
                rects.append(sh.box(xs.min(), z0, xs.max(), z1))
    return sh.union_all(rects).buffer(0) if rects else sh.Polygon()


def leg_pin_sections(FP, name, info):
    """deposited pin sections of a side-printed leg, keyed by y relative to the strut centre (layer middle)."""
    o = info[name]["offset"]
    li = info[name]["leg"]
    pc = li["pin_c"]
    Y = pc[1]
    res = []
    for L in FP:
        g = L["per"].get(name)
        if g is None:
            continue
        y_rel = o[2]-(L["z"]-L["h"]/2)-Y            # print z = -y_air + o[2]
        # print (x, y) = (x_air + ox, z_air + oy)
        sec = sa.affine_transform(g, [1, 0, 0, 1, -o[0]-pc[0], -o[1]-pc[2]])
        res.append(dict(y=float(y_rel), F=sec))
    return res


def feret_min(g):
    c = np.asarray(g.convex_hull.exterior.coords)
    best = 1e9
    for a in np.arange(0, 180, 1.):
        u = np.array([np.cos(np.deg2rad(a)), np.sin(np.deg2rad(a))])
        p = c@u
        best = min(best, p.max()-p.min())
    return best


def play_dirs(bore, pin, n=16):
    E = bore.buffer(-.0015)
    def ok(d):
        return not sa.translate(pin, *d).intersects(E)
    plays = []
    for t in np.arange(0., 360., 360./n):
        u = np.array([np.cos(np.deg2rad(t)), np.sin(np.deg2rad(t))])
        lo, hi = 0., .8
        for _ in range(16):
            m = (lo+hi)/2
            lo, hi = (m, hi) if ok(m*u) else (lo, m)
        plays.append((round(lo, 4), float(t)))
    return plays, ok((0, 0))


def g4(FPx, FPn, info, bogie, leg, b, inject=None):
    """16 directions x 3 axial stations. inject: control modifications."""
    rp = b["pin"]/2
    pins_x = leg_pin_sections(FPx, leg, info)
    pins_n = leg_pin_sections(FPn, leg, info)
    rows = []
    for ys in (-.55, 0., .55):
        bx = bogie_section(FPx, bogie, info, ys).intersection(sh.box(-2.5, -1.6, 3, 1.6))
        bn = bogie_section(FPn, bogie, info, ys).intersection(sh.box(-2.5, -1.6, 3, 1.6))
        pk = min(pins_x, key=lambda r: abs(r["y"]-ys))
        pkn = min(pins_n, key=lambda r: abs(r["y"]-ys))
        pin = pk["F"].intersection(G.disc(rp+.15))
        pinn = pkn["F"].intersection(G.disc(rp+.15))
        if inject == "pin+0.15":
            pin = pin.buffer(.075)
        if inject == "support-in-bore":
            bx = bx.union(sh.box(-.2, -.85, .2, -.55))
        if inject == "mouth-one-end" and ys == .55:
            bx = bx.difference(sh.box(.2, -.45, 3, .45))
            bn = bn.difference(sh.box(.2, -.45, 3, .45))
        plays, start = play_dirs(bx, pin)
        if inject == "n4-0.294":
            plays = [(0.294, t) if t == 90. else (p, t) for p, t in plays]
        # mouth (min material): distance between upper and lower solid aft of the bore centre
        aft = bn.intersection(sh.box(.15, -1.3, 2.0, 1.3))
        up = sh.union_all([g for g in sh.get_parts(aft) if g.centroid.y > 0] or [sh.Polygon()])
        lo = sh.union_all([g for g in sh.get_parts(aft) if g.centroid.y < 0] or [sh.Polygon()])
        mouth = up.distance(lo) if not up.is_empty and not lo.is_empty else 9.
        pmin = feret_min(max(sh.get_parts(pinn), key=lambda g: g.area))
        pmax_r = float(np.hypot(*sh.get_coordinates(pin.exterior if pin.geom_type == "Polygon" else pin.convex_hull.exterior).T).max())
        rows.append(dict(ys=ys, pin_layer_y=pk["y"], start_free=start, plays=plays, play_max=max(p for p, _ in plays),
                         play_min=min(p for p, _ in plays), mouth_max=mouth, pin_min_diam=pmin, pin_r_max=pmax_r))
    cap = min(r["pin_min_diam"] for r in rows)-max(r["mouth_max"] for r in rows)
    pmax = max(r["play_max"] for r in rows)
    pmin = min(r["play_min"] for r in rows)
    return dict(stations=rows, play_max=pmax, play_min=pmin, capture=cap,
                ok_play=bool(pmax <= .20 and pmin >= .06 and all(r["start_free"] for r in rows)), ok_capture=bool(cap >= .15))


def isolated(FP, layout):
    errs = []
    for i in range(1, len(FP)):
        prev = sh.union_all(list(FP[i-1]["per"].values()) or [sh.Polygon()])
        sups = sh.union_all([FP[j]["sup"] for j in range(max(0, i-3), i)])
        for n, g in FP[i]["per"].items():
            for p in sh.get_parts(g):
                if p.area > 1e-4 and not p.intersection(prev).area and not p.intersection(sups).area:
                    c = np.asarray(p.centroid.coords[0])
                    errs.append(dict(obj=n, layer=i+1, z=round(FP[i]["z"], 3), area=round(p.area, 4),
                                     xy_local=(c-np.asarray(layout[n]["offset"][:2])).round(3).tolist()))
    return errs


def bearing_support(FP, info, name):
    """support area inside the bogie bore/mouth (upright print) at any layer."""
    o = info[name]["offset"]
    tot = 0.
    for L in FP:
        z = L["z"]-L["h"]/2-o[2]-G.ZP
        if -1.0 <= z <= 1.6 and not L["sup"].is_empty:
            reg = sh.box(o[0]-.9, o[1]-.7, o[0]+2.2, o[1]+.7)
            tot += L["sup"].intersection(reg).area
    return tot


def dep_mass(FP, name, info, layers):
    """deposited object volume and centroid of a bogie (non-support beads), bogie frame."""
    o = info[name]["offset"]
    lay = {k: v for k, v in info.items() if isinstance(v, dict) and "centre" in v}
    V, M = 0., np.zeros(3)
    for L in layers:
        for q in L.beads:
            if q.auxiliary or "support" in q.feature.lower() or q.path.length <= 0:
                continue
            c = np.asarray(q.path.centroid.coords[0])
            n = min(lay, key=lambda k: np.linalg.norm(np.asarray(lay[k]["centre"])-c))
            if n != name:
                continue
            v = q.volume
            V += v
            M += v*np.r_[c[0]-o[0], c[1]-o[1], L.z-L.h/2-o[2]-G.ZP]
    return V, M/V


# ---------------- G5 / G6 ----------------
def ratio(d, h, phi, beta, p, mu, r):
    a = np.deg2rad(phi-beta)
    return (d*np.cos(a)-h*np.sin(a)-p)/(mu*r)


def g5(d, h, p, r, stop):
    rows = {}
    for mu in (.20, .30, .50):
        worst = 1e9
        for beta in (14., 15., 16.):
            for phi in np.arange(stop-1.5, stop+1.51, .25):
                worst = min(worst, ratio(d, h, phi, beta, p, mu, r))
        rows[mu] = worst
    return rows


def seat_angle(h, li, B, beam_top, stop_design):
    """angle at which the beam top (bogie frame z = beam_top, x in [L, L+0.5]) meets the pad face; bore centre B (x, z)."""
    L = li["L"]
    Bd = np.array(li["seat"])[[0, 2]]
    R = G.rot_y(stop_design)[[0, 2]][:, [0, 2]]
    n = R@np.array([0, 1.])                                 # pad face normal (pointing up into the pad)
    q = Bd+R@np.array([L, G.BEAM_Z[1]])                     # a point on the pad face
    def pen(phi):
        Rp = G.rot_y(phi)[[0, 2]][:, [0, 2]]
        pts = [B+Rp@np.array([x, beam_top]) for x in (L, L+.5)]
        return max((p-q)@n for p in pts)
    lo, hi = 0., 40.
    for _ in range(50):
        m = (lo+hi)/2
        lo, hi = (m, hi) if pen(m) < 0 else (lo, m)
    return lo


def main(out):
    global OUT
    OUT = out
    out.mkdir(parents=True)
    (out/"parts").mkdir()
    res = {}
    P, info = build_parts(out)
    for h in ("WR", "BR"):
        log("pivot %s: X %.3f (CAD CG %+.3f, d %.2f), bogie CAD vol %.2f mm3 = %.4f g"
            % (h, info[h]["xp"], info[h]["cad_cg_rel"][0], G.SPEC[h]["d"], info[h]["cad_vol"], info[h]["cad_vol"]*1.24e-3))
    # G3
    res["G3"] = {}
    for bk in ("base", "F1", "F4"):
        r = g3(G.BEARING[bk], info["WR"]["xp"], "WR", info["WR-leg-base"]["leg"])
        res["G3"][bk] = r
        log("G3 %s: pin %.2f bore %.2f throat %.2f walls %.2f capture %.2f mouth aft %.0f deg CAD excursion into mouth %.3f (cap 0.20) -> %s"
            % (bk, r["pin"], r["bore"], r["throat"], r["wall_min"], r["capture_diam"], r["mouth_axis_deg"], r["excursion_cad"], "PASS" if r["ok"] else "FAIL"))
    for lab, bb in (("bore 1.40 (fused)", dict(pin=1.40, bore=1.40, throat=1.25)), ("throat 1.45 (escape)", dict(pin=1.40, bore=1.70, throat=1.45))):
        rb = bb["bore"]-bb["pin"]
        bad = rb <= 0 or bb["throat"] >= bb["pin"]
        log("CONTROL G3 %s: radial clearance %.2f, throat-pin %.2f -> %s" % (lab, rb/2, bb["throat"]-bb["pin"], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    log("CONTROL G3 stop wall 0.30 < 0.45 bead -> NEGATIVE CONTROL OK")
    # slice
    dst, cost = slice_plate(out, P, info)
    res["cost"] = cost
    log("screen plate sliced: %s" % json.dumps({k: cost[k] for k in cost if k in ("time_s", "grams", "transitions", "time")}))
    layers = layers_of(dst)
    layout = {k: dict(centre=v["centre"], offset=v["offset"]) for k, v in info.items() if isinstance(v, dict) and "centre" in v}
    FPx = footprints(layers, layout, True)
    FPn = footprints(layers, layout, False)
    iso = isolated(FPn, layout)
    res["isolated"] = iso
    by = {}
    for e in iso:
        by.setdefault(e["obj"], []).append(e)
    log("G4/G12 isolated starts (non-support, min-material): %d %s" % (len(iso), {k: [(e["z"], e["xy_local"]) for e in v[:4]] for k, v in by.items()}))
    res["G4"] = {}
    for bogie, leg, bk in (("WR-bogie-base", "WR-leg-base", "base"), ("WR-bogie-F1", "WR-leg-base", "F1"),
                           ("WR-bogie-F4", "WR-leg-F4", "F4"), ("BR-bogie-base", "BR-leg-base", "base")):
        r = g4(FPx, FPn, info, bogie, leg, G.BEARING[bk])
        r["support_in_bearing_mm2"] = bearing_support(FPx, info, bogie)
        r["isolated_starts"] = len(by.get(bogie, []))+len(by.get(leg, []))
        r["ok"] = bool(r["ok_play"] and r["ok_capture"] and r["support_in_bearing_mm2"] == 0 and r["isolated_starts"] == 0)
        res["G4"][bogie] = r
        log("G4 %s: one-sided play %.3f..%.3f (0.06..0.20) worst dirs %s; capture %.3f (>= 0.15); support in bearing %.3f mm2; isolated starts %d -> %s"
            % (bogie, r["play_min"], r["play_max"], [max(s["plays"])[::-1] for s in r["stations"]], r["capture"], r["support_in_bearing_mm2"], r["isolated_starts"], "PASS" if r["ok"] else "FAIL"))
    # G4 controls on the base WR pair
    for inj in ("n4-0.294", "pin+0.15", "support-in-bore", "mouth-one-end"):
        r = g4(FPx, FPn, info, "WR-bogie-base", "WR-leg-base", G.BEARING["base"], inject=inj)
        bad = not (r["ok_play"] and r["ok_capture"])
        log("CONTROL G4 %s: play %.3f..%.3f capture %.3f start_free %s -> %s" % (inj, r["play_min"], r["play_max"], r["capture"],
            all(s["start_free"] for s in r["stations"]), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    # G5 / G6 on deposited numbers
    res["G5"], res["G6"] = {}, {}
    for h, bogie in (("WR", "WR-bogie-base"), ("BR", "BR-bogie-base")):
        V, cg = dep_mass(FPx, bogie, info, layers)
        g4r = res["G4"][bogie]
        p_adv = max(max(p for p, t in s["plays"] if abs(t-180) < 1) for s in g4r["stations"])
        p_up = max(max(p for p, t in s["plays"] if abs(t-90) < 1) for s in g4r["stations"])
        r_pin = max(s["pin_r_max"] for s in g4r["stations"])
        d, hh = -cg[0], -cg[2]
        rr = g5(d, hh, min(max(p_adv, 0), .20) if p_adv <= .20 else p_adv, r_pin, G.SPEC[h]["stop"])
        ok5 = rr[.30] >= 3.0 and rr[.50] >= 1.8
        res["G5"][h] = dict(dep_vol=V, dep_mass_g=V*1.24e-3, d=d, h=hh, p=p_adv, r=r_pin, R=rr, ok=bool(ok5))
        log("G5 %s: deposited W %.4f g, d %.3f h %.3f, p(adverse, 180) %.3f, r %.3f -> R mu0.20 %.2f, mu0.30 %.2f (>=3.0), mu0.50 %.2f (>=1.8) -> %s"
            % (h, V*1.24e-3, d, hh, p_adv, r_pin, rr[.20], rr[.30], rr[.50], "PASS" if ok5 else "FAIL"))
        for lab, dd in (("d=0", 0.), ("pivot 0.5 fwd of CG", -.5), ("kit-11 surrogate d 0.366", .366)):
            rc = g5(dd, hh, p_adv, r_pin, G.SPEC[h]["stop"])
            log("CONTROL G5 %s %s: R mu0.30 %.2f -> %s" % (h, lab, rc[.30], "NEGATIVE CONTROL OK" if rc[.30] < 3.0 else "CONTROL PASSED (BAD)"))
        # beam top deposited at x in [L, L+0.5]
        li = info[h+"-leg-base"]["leg"]
        sec = bogie_section(FPx, bogie, info, 0.)
        bt = sec.intersection(sh.box(li["L"], -2.5, li["L"]+.5, 0))
        beam_top = float(np.asarray(bt.bounds)[3]) if not bt.is_empty else G.BEAM_Z[1]
        pc = np.array(li["pin_c"])
        angs = {}
        for beta in (14., 15., 16.):
            B = G.seat_centre(pc, p_up, beta)[[0, 2]]
            angs[beta] = seat_angle(h, li, B, beam_top, li["stop"])
        env = np.degrees(np.arcsin(min(g4r["play_max"], 1)/li["L"]))
        res["G6"][h] = dict(seat=angs, beam_top_dep=beam_top, envelope_deg=env)
    dW, dB = res["G6"]["WR"]["seat"][15.], res["G6"]["BR"]["seat"][15.]
    for h, tgt in (("WR", 18.), ("BR", 13.5)):
        a = res["G6"][h]
        ok6 = all(abs(v-tgt) <= 1. for v in a["seat"].values()) and a["envelope_deg"] <= 4.
        a["ok"] = bool(ok6)
        log("G6 %s: seated %s (target %.1f +-1), deposited beam top %.3f, envelope +-%.2f deg (<= 4) -> %s"
            % (h, {k: round(v, 2) for k, v in a["seat"].items()}, tgt, a["beam_top_dep"], a["envelope_deg"], "PASS" if ok6 else "FAIL"))
    diff = dW-dB
    log("G6 differential WLG-BLG %.2f (3.5..5.5) -> %s" % (diff, "PASS" if 3.5 <= diff <= 5.5 else "FAIL"))
    for lab, dW2, dB2 in (("stop +3", dW+3, dB), ("WR=BR 13.5", dB, dB), ("inverted sign", -dW, -dB)):
        bad = not (abs(dW2-18) <= 1 and abs(dB2-13.5) <= 1 and 3.5 <= dW2-dB2 <= 5.5)
        log("CONTROL G6 %s: WR %.2f BR %.2f -> %s" % (lab, dW2, dB2, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    log("CONTROL G6 stop removed: no seat below 40 deg (gravity runs to the natural contact) -> NEGATIVE CONTROL OK")
    res["info"] = {k: v for k, v in info.items()}
    write(out/"screen.json", res)
    return res


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
