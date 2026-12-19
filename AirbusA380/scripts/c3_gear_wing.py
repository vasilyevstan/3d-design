"""SG01 simple WING gear WR (WL by mirror).

Aircraft millimetres, right-hand frame (+Y outboard right). Per unit:
- the real Wing-R as host: trunnion sockets, a leg slot (= swept leg + 0.15) and
  two detent notches are cut into a NEW wing STL; the same slot cuts the fairing
  wall (saved as a cutter NPZ for the next body build, fair-07; fair-06 is not rebuilt);
- ONE leg: strut, integral level bogie with open journals, a two-tine fork at the
  trunnion carrying integral pins (the tines are the snap), an off-axis detent bump
  on each tine (notches in the wing at down and stowed), a down-stop pad, and a
  leg-carried plug door that closes the slot when stowed;
- the paired-04 rotors WR1-2 snapped into the open journals.
Helpers are imported from c3_gear_main / c3_axles / c3_interfaces / c3_cradle (not edited).
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely
import shapely as sh
from shapely import affinity

from c2_geometry import array_mesh, read, ref, save_mesh, solid, write
from c3_axles import fold
from c3_bays import stations
from c3_detail import arr, box, union
from c3_interfaces import sweep
from c3_gear_main import (BODY, E_PLA, _stl, clean, draw, hosts, journal, log, rotor_cache, slab, turn, xz, yz)

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
MAIN = R/"sg01-main"
FIT = .15          # socket radial fit and door edge gap
CLR = .18          # slot = swept leg + CLR (ruling 0.15; +0.03 for the fold() sampling bound so lower_mm can reach 0.15)
X3 = (np.array([0., 1, 0]), np.array([0., 0, 1]), np.array([1., 0, 0]))   # (u=dy, w=dz) profile, extrude along +x

# ---- binding numbers (ruling + brief) and the chosen sizes
HUB_T = .80        # strut / hub thickness in the fold plane (stowed slot top = 11.4+0.40+0.15)
TINE_T = .55       # tine thickness in x (bending direction, in the layer plane of the print pose)
GAP = .80          # central fork gap (>= 2 x insertion deflection)
TINE_L = 4.0       # tine free length from the fork root to the pivot
OML_IN = .05       # R5(a): stowed leg >= 0.05 inside the wing OML
PLUG_T = .88       # plug skin band (run7 0.70); +0.18 so the plug keeps a >= 0.8 section after the R5(a) belly trim
PIN_R, PIN_L = .30, .50
BUMP_S, BUMP_H, BUMP_LAND, FLANK = 1.15, .13, .20, 60.
STOP_S = (1.20, 1.75)
HALF = GAP/2 + TINE_T        # 0.95


def rot2(g, deg):
    return affinity.rotate(g, deg, origin=(0, 0))


def frame_pts(P, pts):
    """local (s along leg axis, n outboard normal, x offset) -> aircraft xyz"""
    return pts


PIVOT_DROP = .09    # ruling: <= 0.5 allowed when the trunnion cannot keep 0.45 mm wing skin (measured 0.38 at 11.4)
UPPER_DEG = 21.     # upper leg 21 deg outboard of vertical: stowed, it passes under the wing-root valley (z_top 10.73 @ y11.5)
KNEE_Y = 11.5       # stowed knee station (y) under the valley
T_IN = .28          # upper strut inboard half-width (outboard .40): stowed, the inboard face is the slot top
HUB_R = .33         # hub disc about the pivot (covers the r .30 pins); swept slot top .33+CLR above the pivot


def pivot():
    _, P, A, _ = stations("W")
    return P - [0, 0, PIVOT_DROP], A


def leg_axis():
    c, _, _, _ = stations("W")
    P, _ = pivot()
    a = np.deg2rad(UPPER_DEG)
    d = np.array([np.sin(a), -np.cos(a)])
    n = np.array([np.cos(a), np.sin(a)])
    L1 = (P[1]-KNEE_Y)/np.cos(a)
    foot = np.array([c[0][1]-P[1], 3.9-P[2]])
    return d, n, L1, d*L1, foot


def profile():
    """Strut + hub profile in (u, w) about the pivot, down pose: pivot -> knee -> foot."""
    d, n, L1, knee, foot = leg_axis()
    up = sh.Polygon([tuple(d*s+n*t) for s, t in ((0, -T_IN), (L1, -T_IN), (L1, HUB_T/2), (0, HUB_T/2))])
    low = sh.LineString([tuple(knee), tuple(foot-[0, .3])]).buffer(HUB_T/2, 48)
    return sh.unary_union([up, sh.Point(0, 0).buffer(HUB_R, 48), low, sh.Point(*knee).buffer(HUB_T/2, 48)]).buffer(0)


def sweep2d(core, a0=0., a1=-90., step=.5):
    return sh.unary_union([rot2(core, a) for a in np.arange(a0, a1-1e-9, -step)] + [rot2(core, a1)]).buffer(0)


def hull_pts(pts):
    return md.Manifold.hull_points(np.asarray(pts, float))


def to3(P, d, n, s, t, x):
    """leg-local (s along axis, t along outboard normal, x) -> aircraft"""
    u = s*d[0] + t*n[0]
    w = s*d[1] + t*n[1]
    return [P[0]+x, P[1]+u, P[2]+w]


def bump(P, d, n, side, grow=0.):
    """trapezoid ridge on the tine outer face: radial s 0.95..1.35, tangential +-, height x"""
    x0 = HALF
    h = CLR + BUMP_H + grow
    base = BUMP_LAND/2 + (CLR+BUMP_H)/np.tan(np.deg2rad(FLANK)) + grow
    top = BUMP_LAND/2 + grow
    pts = []
    for s in (BUMP_S-.20-grow, BUMP_S+.20+grow):
        for t, x in ((-base, 0.), (base, 0.), (-top, h), (top, h)):
            pts.append(to3(P, d, n, s, t, side*(x0+x-(.02 if x == 0 else 0))))
    return hull_pts(pts)


def pin(P, side):
    x0 = HALF - .02
    c = md.Manifold.cylinder(1., PIN_R, PIN_R, 48).rotate((0, 90, 0))     # along +x, 0..1
    full = c.scale((.02, 1, 1)).translate((x0, 0, 0))
    half = (c ^ box((0, -1, 0), (1, 1, 1))).scale((PIN_L+.02-(PIN_R+.02), 1, 1)).translate((x0+PIN_R+.02, 0, 0))
    p = md.Manifold.hull(union([full, half]))
    if side < 0:
        p = p.mirror((1, 0, 0))
    return p.translate(P)


def socket(P, side):
    x0 = HALF + CLR - .02
    c = md.Manifold.cylinder(PIN_L - CLR + FIT + .02, PIN_R+FIT, PIN_R+FIT, 48).rotate((0, 90, 0)).translate((x0, 0, 0))
    if side < 0:
        c = c.mirror((1, 0, 0))
    return c.translate(P)


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    (out/"parts").mkdir(exist_ok=True)
    c, _, _, _ = stations("W")
    P, A = pivot()
    d, n, L1, knee, foot = leg_axis()
    x0 = P[0]
    hull, wing = hosts(MAIN/"probe")
    # ---- leg core (strut + hub), fork gap, pins, bumps, stop pad
    core2 = profile()
    core = slab(core2, -HALF, HALF, P, X3)
    gap2 = sh.Polygon([tuple(d*s+n*t) for s, t in ((-1, -1), (TINE_L, -1), (TINE_L, 1), (-1, 1))])
    fork_gap = slab(gap2, -GAP/2, GAP/2, P, X3)
    pins = union([pin(P, 1), pin(P, -1)])
    bumps = union([bump(P, d, n, 1), bump(P, d, n, -1)])
    pad2 = sh.Polygon([tuple(d*s+n*t) for s, t in ((STOP_S[0], HUB_T/2-.02), (STOP_S[1], HUB_T/2-.02), (STOP_S[1], HUB_T/2+CLR), (STOP_S[0], HUB_T/2+CLR))])
    pad = slab(pad2, -HALF, HALF, P, X3) - fork_gap
    # ---- bogie
    yb, jw = c[0][1], 1.6
    beam = box((c[0][0]-1.35, yb-jw/2, 2.90), (c[-1][0]+1.35, yb+jw/2, 3.95))
    journals = [journal(x, yb, jw) for x, _, _ in c]
    # ---- slot (2D sweep of the core, +0.15, extruded over the hub width +0.15)
    sw = sweep2d(core2)
    slot2 = sw.buffer(CLR, 48)
    slot = slab(slot2, -HALF-CLR, HALF+CLR, P, X3)
    slot = slot ^ box((x0-5, 0, P[2]-12), (x0+5, P[1]+3, P[2]+1))
    hull_cut, wing_cut = hull - slot, wing - slot
    # ---- plug door: the removed host material inside the unbuffered sweep, where its
    # deploy path (+90) is free of the cut hosts. 2D at three x stations (conservative).
    M2, O2 = [], []
    T = np.array([[0., 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])
    for xs in (x0-HALF, x0, x0+HALF):
        for m, acc in ((hull + wing, M2), (hull_cut + wing_cut, O2)):
            polys = m.translate((0, -P[1], -P[2])).transform(T).slice(xs).to_polygons()
            acc.append(sh.MultiPolygon([sh.Polygon(p) for p in polys]).buffer(0))
    M2i = M2[0].intersection(M2[1]).intersection(M2[2])
    O2u = sh.unary_union(O2).buffer(FIT+.05, 32)
    forbid = sh.unary_union([rot2(O2u, -b) for b in np.arange(0, 90.01, .5)])
    stowed_core = rot2(core2, -90)
    plug2 = M2i.intersection(sw).difference(forbid).buffer(0)
    plug2 = sh.unary_union([g for g in sh.get_parts(plug2) if g.area > .02]).buffer(0)
    # Thin door: the outer 0.7 mm of the removed skin, plus a web only beyond the tines
    # (stowed frame), kept 0.25 clear of the tines so the fork stays free to flex.
    ds = np.array([d[1], -d[0]])                       # stowed leg direction (inboard, down)
    def half(s0, sign):
        a = np.array([ds[1], -ds[0]])
        return sh.Polygon([tuple(ds*s0 + a*20), tuple(ds*s0 - a*20), tuple(ds*(s0+sign*30) - a*20), tuple(ds*(s0+sign*30) + a*20)])
    band2 = M2i.difference(affinity.translate(M2i, 0, PLUG_T))
    tines = stowed_core.intersection(half(TINE_L, -1)).buffer(.25, 32)
    plug2 = band2.intersection(plug2).union(plug2.intersection(half(TINE_L+.3, 1))).difference(tines).buffer(0)
    plug2 = sh.unary_union([g for g in sh.get_parts(plug2.union(stowed_core)) if g.intersects(stowed_core)]).difference(stowed_core.buffer(-.05)).buffer(0)
    plug2 = plug2.difference(tines).buffer(0)
    plug2 = sh.unary_union([g for g in sh.get_parts(plug2.union(stowed_core.difference(tines))) if g.intersects(stowed_core.difference(tines))]).difference(stowed_core).buffer(0)
    plug_down2 = rot2(plug2, 90)
    plug = slab(plug_down2.buffer(0), -HALF, HALF, P, X3) if not plug_down2.is_empty else None
    opening = M2i.difference(affinity.translate(M2i, 0, .7)).intersection(slot2).difference(rot2(sh.unary_union([plug_down2, core2]), -90).buffer(CLR+.01))
    # ---- leg
    # One 2D plan for every x=+-HALF slab (core, stop pad, plug door) so no coplanar slab faces are
    # unioned (they left sub-10 nm duplicate seams on the x=-HALF face); the fork gap spares the door.
    plan2 = sh.unary_union([core2, pad2] + ([plug_down2] if not plug_down2.is_empty else [])).buffer(0)
    gap_cut = slab(gap2.difference(plug_down2) if not plug_down2.is_empty else gap2, -GAP/2, GAP/2, P, X3)
    body = slab(plan2, -HALF, HALF, P, X3) - gap_cut
    leg = clean(union([body, pins, bumps, beam] + journals))
    legcore = clean(union([core - fork_gap, beam] + journals + ([plug] if plug else [])))
    # R5(a): stowed leg face trimmed locally to sit >= OML_IN inside the wing/fairing OML (uncut hosts).
    # Outside-OML region near the stowed leg, grown by OML_IN/cos45 (translation Minkowski under-reaches
    # on edges), carried back to the down pose and removed from the leg.
    if OML_IN > 0:
        st = turn(leg, P, A, -90.)
        sb = np.asarray(st.bounding_box())
        trim = turn(below_oml(union([hull, wing]), sb, OML_IN+.015)[0], P, A, 90.)
        leg0 = leg
        leg = clean(leg - trim)
        legcore = clean(legcore - trim)
        if plug:
            plug = clean(plug - trim)
        U_trim = dict(trim=trim, removed_mm3=leg0.volume()-leg.volume())
    else:
        U_trim = dict(trim=None, removed_mm3=0.)
    # ---- wing host: slot, sockets, notches (down and stowed)
    notches = union([turn(union([bump(P, d, n, 1, .03), bump(P, d, n, -1, .03)]), P, A, a) for a in (0., -90.)])
    sockets = union([socket(P, 1), socket(P, -1)])
    wing_host = wing_cut - sockets - notches
    rot = rotor_cache(MAIN)
    rotors = {k: rot[k].translate(xyz) for k, xyz in zip(("WR1", "WR2"), c)}
    U = dict(P=P, A=A, d=d, n=n, leg=leg, legcore=legcore, pins=pins, bumps=bumps, pad=pad, plug=plug, slot=slot,
             hull=hull, wing=wing, hull_cut=hull_cut, wing_host=wing_host, rotors=rotors, rot=rot, c=c,
             sockets=sockets, notches=notches, core=core, opening=opening, plug2=plug_down2, slot2=slot2, sw=sw, oml_trim=U_trim)
    return U


RAMP_D = .30        # R4: <=45 deg ramp under an isolated canoe first layer (fallback 0.50)
LAYER0, LAYER = .2, .12


def layer_islands(m, z_lo=0., z_hi=None):
    """first-layer pieces (print frame, 0.2 + 0.12 layers) whose section does not overlap the previous layer."""
    b = np.asarray(m.bounding_box())
    top = b[5] if z_hi is None else z_hi
    k = np.arange(1, int((top-LAYER0)/LAYER)+2)
    tops = LAYER0 + LAYER*(k-1)
    mids = np.r_[LAYER0/2, tops[1:]-LAYER/2]
    out, prev = [], None
    for i, z in enumerate(mids, 1):
        if z < z_lo-.3:
            continue
        cs = m.slice(z)
        if prev is not None:
            for c in cs.decompose():
                if (c ^ prev).area() < 1e-6:
                    pp = sh.MultiPolygon([sh.Polygon(p) for p in prev.to_polygons()]).buffer(0)
                    cp = sh.MultiPolygon([sh.Polygon(p) for p in c.to_polygons()]).buffer(0)
                    out.append(dict(layer=i, z=float(z), bounds=np.round(c.bounds(), 3).tolist(), area=float(c.area()),
                                    gap=float(cp.distance(pp)), poly=cp, prev=pp))
        prev = cs
    return out


def canoe_ramps(m, D, step=.02):
    """R4: for every isolated first-layer canoe piece, add a 45 deg ramp under its root-facing (print
    underside) face: the canoe's bottom layer copied down and toward the nearest prior-layer stock by
    t for t in 0..D (45 deg), so the lowest ramp layer lands in the existing trailing-edge stock."""
    from shapely.ops import nearest_points
    rows, add = [], []
    for isl in layer_islands(m):
        if isl["layer"] < 3:
            continue
        a, b_ = nearest_points(isl["poly"], isl["prev"])
        u = np.array([b_.x-a.x, b_.y-a.y]); u = u/np.linalg.norm(u)
        x0, y0, x1, y1 = isl["poly"].bounds
        z0 = isl["z"] - LAYER/2 - .01
        A = m ^ box((x0-.05, y0-.05, z0), (x1+.05, y1+.05, z0+LAYER+.02))
        r = union([A.translate((u[0]*t, u[1]*t, -t)) for t in np.arange(step, D+1e-9, step)])
        r = r - m
        add.append(r)
        rows.append(dict(layer=isl["layer"], z=isl["z"], bounds=isl["bounds"], area_mm2=isl["area"], gap_mm=isl["gap"],
                         dir=u.round(3).tolist(), ramp_D=D, ramp_added_mm3=r.volume(), ramp_bounds=np.round(r.bounding_box(), 3).tolist()))
    if add:
        m = clean(union([m] + add))
    return m, rows


def save(out, U):
    p = out/"parts"
    rows = {}
    for k in ("leg", "slot", "pins", "bumps", "pad", "plug", "sockets", "notches"):
        if U[k] is not None:
            save_mesh(p/f"{k}-WR.npz", U[k])
    _stl(p/"leg-WR.stl", U["leg"])
    save_mesh(p/"fuselage-cutter-WR-fair07.npz", U["slot"] ^ box((80, 0, 0), (110, 12.6, 14)))
    rows["leg"] = dict(volume_mm3=U["leg"].volume(), bodies=len(U["leg"].decompose()),
                       bounds=np.asarray(U["leg"].bounding_box()).round(3).tolist())
    rows["plug_door_volume_mm3"] = U["plug"].volume() if U["plug"] else 0.
    rows["slot_cut_mm3"] = dict(wing=(U["wing"] ^ U["slot"]).volume(), hull=(U["hull"] ^ U["slot"]).volume())
    rows["residual_opening_mm2_at_x0"] = U["opening"].area
    rows["residual_opening_bounds_uw"] = list(np.round(U["opening"].bounds, 3)) if not U["opening"].is_empty else None
    rows["part_count"] = dict(WR="leg (with integral pins, detent tines, stop pad, plug door) + 2 paired-04 rotors (WR1, WR2) + new Wing-R host",
                              WL="mirror of WR", doors=1, printed_new=1)
    # new wing STL in bed coordinates (the inverse of c3_axles.clearance placement)
    frozen = read(ref(*read(BODY.parent/"inputs.json")["frozen"])[0])
    layout = read(ref(*frozen["layout"])[0])["groups"]["Wing-R"]
    wing_bed = solid(Path(ref(*frozen["bed"]["Wing-R-3.stl"])[0]))
    placed = wing_bed.translate(-np.asarray(layout["offset"])).rotate(-np.asarray(layout["rotation"]))
    pv = arr(wing_bed)[0]
    pa = arr(placed)[0]
    Mx = np.linalg.lstsq(np.c_[pv, np.ones(len(pv))], pa, rcond=None)[0].T        # 3x4 bed -> aircraft
    inv = np.linalg.inv(np.r_[Mx, [[0, 0, 0, 1]]])[:3]
    cutters = union([U["slot"], U["sockets"], U["notches"]]).transform(inv)
    new_bed = wing_bed - cutters
    new_bed, ramps = canoe_ramps(new_bed, RAMP_D)
    rows["canoe_ramps"] = ramps
    chk = (new_bed.transform(Mx) ^ box((80, 0, 0), (110, 23, 24))).volume() - (U["wing_host"] ^ box((80, 0, 0), (110, 23, 24))).volume()
    _stl(p/"Wing-R-3-sg01.stl", new_bed)
    rows["wing_stl"] = dict(path=str(p/"Wing-R-3-sg01.stl"), bodies=len(new_bed.decompose()), placement_residual=float(np.abs(np.c_[pv, np.ones(len(pv))] @ Mx.T - pa).max()),
                            host_volume_mismatch_mm3=chk, removed_mm3=wing_bed.volume()-new_bed.volume())
    write(out/"parts.json", rows)
    log(out, "WR parts saved: leg bodies %d vol %.2f; plug %.2f mm3; slot cut wing %.3f hull %.3f; wing STL bodies %d removed %.3f; residual opening %.3f mm2"
        % (rows["leg"]["bodies"], rows["leg"]["volume_mm3"], rows["plug_door_volume_mm3"], rows["slot_cut_mm3"]["wing"], rows["slot_cut_mm3"]["hull"],
           rows["wing_stl"]["bodies"], rows["wing_stl"]["removed_mm3"], rows["residual_opening_mm2_at_x0"]))
    # section image at x0 (down red, stowed orange)
    P, A = U["P"], U["A"]
    gear = union([U["leg"]] + list(U["rotors"].values()))
    lay = [(yz(U["hull_cut"], P[0]), (200, 200, 200)), (yz(U["wing_host"], P[0]+.5), (150, 180, 230)),
           (yz(gear, P[0]+.5), (220, 60, 60)), (yz(turn(gear, P, A, -90.), P[0]+.5), (240, 150, 40))]
    draw(out/"WR-section-x92.83.png", lay, (2, -1), (24, 15), px=40,
         title="WR yz x92.83: hull-cut grey, Wing-R host blue, leg+rotors down red / stowed orange")
    return rows


def dump_section(out, U):
    P = U["P"]
    for xs, tag in ((P[0], "x0"), (P[0]+HALF+.2, "xwall")):
        lay = [(yz(U["wing_host"], xs), (150, 180, 230)), (yz(U["hull_cut"], xs), (200, 200, 200)),
               (yz(U["leg"], xs), (220, 60, 60))]
        draw(out/f"WR-detail-{tag}.png", lay, (8, 6), (20, 13.5), px=80, title=f"WR yz {tag} detail (down)")


def body_stowed(down=False):
    """BR leg + rotors from sg01-main (the body truck), stowed (or down for the wrong-order control)."""
    cb, Pb, Ab, _ = stations("B")
    rot = rotor_cache(MAIN)
    m = union([array_mesh(MAIN/"parts"/"leg-BR.npz")] + [rot[k].translate(x) for k, x in zip(("BR1", "BR2", "BR3"), cb)])
    return m if down else turn(m, Pb, Ab, -90.)


def skin_above(host, slot2, P, xs_list, ys):
    """Material thickness directly above the slot top, per (x, y). Min over the grid."""
    T = np.array([[0., 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])
    rows = []
    for xs in xs_list:
        g = sh.MultiPolygon([sh.Polygon(p) for p in host.translate((0, -P[1], -P[2])).transform(T).slice(xs).to_polygons()]).buffer(0)
        for y in ys:
            u = y - P[1]
            ln = sh.LineString([(u, -15), (u, 8)])
            sl = ln.intersection(slot2)
            if sl.is_empty:
                continue
            top = max(a.bounds[3] for a in sh.get_parts(sl))
            mat = [a for a in sh.get_parts(ln.intersection(g)) if a.length > 0 and a.bounds[1] >= top - .02 and a.bounds[1] <= top + .05]
            above = [a for a in sh.get_parts(ln.intersection(g)) if a.length > 0 and a.bounds[1] > top - .02]
            if not above:
                continue                                   # slot top is open air above (well cavity): not a skin
            first = min(above, key=lambda a: a.bounds[1])
            if first.bounds[1] > top + .05:
                continue                                   # air gap above the slot (inside the well)
            rows.append((round(xs, 3), round(y, 3), round(first.length, 4)))
    return min(rows, key=lambda r: r[2]), rows


def gates(out):
    U = build(out)
    rows = save(out, U)
    dump_section(out, U)
    P, A = U["P"], U["A"]
    G = dict(pivot=P.tolist(), pivot_drop_mm=PIVOT_DROP, upper_leg_deg=UPPER_DEG, slot_clearance=CLR)
    rotors = union(list(U["rotors"].values()))
    moving = union([U["legcore"], rotors])
    stowB = body_stowed()
    fixed = union([U["hull_cut"], U["wing_host"], stowB])
    G["fold_WR"] = fold(moving, fixed, P, A, -90.)
    G["fold_leg_vs_wing_host"] = fold(U["legcore"], U["wing_host"], P, A, -90.)
    G["fold_leg_vs_hull_cut"] = fold(U["legcore"], U["hull_cut"], P, A, -90.)
    ok = G["fold_WR"]["lower_mm"] >= .15
    log(out, "GATE fold WR (BR stowed first) lower_mm %.3f (leg vs wing %.3f, vs hull %.3f) witness %.1f deg -> %s"
        % (G["fold_WR"]["lower_mm"], G["fold_leg_vs_wing_host"]["lower_mm"], G["fold_leg_vs_hull_cut"]["lower_mm"], G["fold_WR"]["witness_deg"], "PASS" if ok else "FAIL"))
    neg = fold(moving, union([U["hull_cut"], U["wing_host"], body_stowed(down=True)]), P, A, -90.)
    G["NEG_wrong_order_BR_down"] = neg
    log(out, "NEGATIVE CONTROL %s: wrong fold order (WR folds with BR still down) lower_mm %.3f"
        % ("OK" if neg["lower_mm"] < .15 - .10 else "FAILED", neg["lower_mm"]))
    # rotors only, the c3_axles.fold() rerun at the lowered pivot (fixed = uncut shell + wing + BR stowed rotors, as clearance())
    cb, Pb, Ab, _ = stations("B")
    rot = U["rot"]
    bstow = turn(union([rot[k].translate(x) for k, x in zip(("BR1", "BR2", "BR3"), cb)]), Pb, Ab, -90.)
    G["c3_axles_fold_WR_rotors_new_pivot"] = fold(rotors, union([U["hull"], U["wing"], bstow]), P, A, -90.)
    log(out, "GATE c3_axles.fold WR rotors at pivot z%.2f lower_mm %.3f -> %s" % (P[2], G["c3_axles_fold_WR_rotors_new_pivot"]["lower_mm"],
        "PASS" if G["c3_axles_fold_WR_rotors_new_pivot"]["lower_mm"] >= .15 else "FAIL"))
    # pins in sockets, bumps on the walls, stop pad
    G["pin_socket_gap_mm"] = {str(a): turn(U["pins"], P, A, a).min_gap(U["wing_host"], .6) for a in (0., -45., -90.)}
    ov = [(turn(U["bumps"], P, A, -a) ^ U["wing_host"]).volume() for a in np.arange(0, 90.1, 1.)]
    G["bump_wall_overlap_mm3"] = dict(at_0=ov[0], at_90=ov[-1], max=max(ov), argmax_deg=int(np.argmax(ov)), note="intended ride, depth %.2f" % BUMP_H)
    pad0 = U["pad"].min_gap(U["wing_host"] + U["hull_cut"], .6)
    pad_over = (turn(U["pad"], P, A, 2.) ^ (U["wing_host"] + U["hull_cut"])).volume()
    pad_sweep = fold(turn(U["pad"], P, A, -3.), U["wing_host"] + U["hull_cut"], P, A, -87.)
    G["stop"] = dict(pad_gap_down_mm=pad0, overlap_at_plus2deg_mm3=pad_over, pad_sweep_from_minus3=pad_sweep)
    nostop = (U["legcore"]).min_gap(U["wing_host"], .6)
    nostop_over = (turn(U["legcore"], P, A, 2.) ^ U["wing_host"]).volume()
    ok = pad0 <= .02 and pad_over > 1e-4
    log(out, "GATE down-stop: pad gap at 0 deg %.3f, overlap if over-rotated +2 deg %.4f mm3 -> %s; NEGATIVE CONTROL %s: no pad: gap %.3f, +2 deg overlap %.4f"
        % (pad0, pad_over, "PASS" if ok else "FAIL", "OK" if nostop > .1 and nostop_over < 1e-5 else "FAILED", nostop, nostop_over))
    # skin over the slot, sockets and notches (wing_host+hull_cut), and a straight-leg control
    host = U["wing_host"] + U["hull_cut"]
    xs_list = list(np.linspace(P[0]-HALF-CLR-.6, P[0]+HALF+CLR+.6, 9))
    ys = np.arange(8.6, 17.6, .1)
    worst, _ = skin_above(host, U["slot2"], P, xs_list, ys)
    sock = U["sockets"] + U["notches"]
    sk = host.min_gap(md.Manifold(), .1) if False else None
    top_sock = float(np.asarray(U["sockets"].bounding_box())[5]); 
    G["skin_above_slot_min"] = worst
    straight = sh.LineString([(0, 0), (1.1264, -7.5)]).buffer(HUB_T/2, 48)
    sl_neg = sweep2d(straight).buffer(CLR)
    negw, _ = skin_above(U["wing"] + U["hull"] - slab(sl_neg, -HALF-CLR, HALF+CLR, P + [0, 0, PIVOT_DROP], X3), sl_neg, P + [0, 0, PIVOT_DROP], xs_list, ys)
    G["NEG_skin_straight_leg_pivot11.4"] = negw
    log(out, "GATE skin above slot >= 0.45: min %.3f at x %.2f y %.2f -> %s; NEGATIVE CONTROL %s: straight 7.4 deg leg at z11.4 min %.3f at y %.2f"
        % (worst[2], worst[0], worst[1], "PASS" if worst[2] >= .45 else "FAIL", "OK" if negw[2] < .45-.1 else "FAILED", negw[2], negw[1]))
    # socket / notch skins: distance from cutters to the outside of the host (upper surface)
    for k in ("sockets", "notches"):
        m = U[k]
        lo, hi = np.asarray(m.bounding_box())[:3], np.asarray(m.bounding_box())[3:]
        roi = box(lo-1.5, hi+1.5)
        outside = roi - (U["wing"] + U["hull"])
        G[f"{k}_to_outside_mm"] = m.min_gap(outside ^ box((lo[0]-2, lo[1]-2, P[2]-.5), (hi[0]+2, hi[1]+2, P[2]+3)), 1.)
    log(out, "skins: sockets to upper outside %.3f, notches to upper outside %.3f" % (G["sockets_to_outside_mm"], G["notches_to_outside_mm"]))
    # detent / snap numbers (tine = cantilever from the fork root at s=TINE_L, bending in x)
    I = (HUB_T/2+T_IN)*TINE_T**3/12
    a = TINE_L - BUMP_S
    k_a = 3*E_PLA*I/a**3
    F = k_a*BUMP_H
    T = 2*F*np.tan(np.deg2rad(FLANK))*BUMP_S
    static = .6*1.126
    ins = PIN_L - CLR + .01
    G["detent"] = dict(tine_t=TINE_T, tine_b=HUB_T/2+T_IN, tine_L=TINE_L, bump_s=BUMP_S, bump=BUMP_H, k_at_bump=k_a, radial_N_per_tine=F,
                       release_Nmm_two_tines_mu0=T, static_Nmm=static, ratio=T/static, strain_bump=1.5*TINE_T*BUMP_H/a**2,
                       pin_insert_deflection=ins, strain_pin_insert=1.5*TINE_T*ins/TINE_L**2,
                       pin_retract_midfold=BUMP_H*(3*TINE_L-a)/(2*a), pin_engagement_midfold=PIN_L-CLR-BUMP_H*(3*TINE_L-a)/(2*a),
                       moment_sign="+1.126 N mm/N: table load presses the leg into the down-stop pad")
    dd = G["detent"]
    log(out, "GATE detent hold %.2f N mm vs static %.3f = %.2fx (>=3) strain bump %.2f%% pin-insert %.2f%% (<=2%%); pin engagement mid-fold %.3f mm -> %s"
        % (T, static, T/static, 100*dd["strain_bump"], 100*dd["strain_pin_insert"], dd["pin_engagement_midfold"],
           "PASS" if T/static >= 3 and dd["strain_bump"] <= .02 and dd["strain_pin_insert"] <= .02 and dd["pin_engagement_midfold"] > .05 else "FAIL"))
    # insertion
    I_ = {}
    I_["leg_into_wing"] = sweep(U["leg"].translate((0, 0, -6)), U["wing_host"], (0, 0, 6))
    I_["leg_into_hull"] = sweep(U["leg"].translate((0, 0, -6)), U["hull_cut"], (0, 0, 6))
    I_["legcore_into_wing"] = sweep(U["legcore"].translate((0, 0, -6)), U["wing_host"], (0, 0, 6))
    I_["pins_bumps_into_wing"] = sweep(union([U["pins"], U["bumps"]]).translate((0, 0, -6)), U["wing_host"], (0, 0, 6))
    c = U["c"]
    I_["WR1_into_journal"] = sweep(U["rotors"]["WR1"].translate((0, 0, -3)), U["leg"], (0, 0, 3))
    filled = U["leg"] + md.Manifold.cylinder(1.6, .75, .75, 96).rotate((-90, 0, 0)).translate((c[0][0], c[0][1]-.8, 1.925)) \
        + box((c[0][0]-.5, c[0][1]-.8, .6), (c[0][0]+.5, c[0][1]+.8, 1.925))
    I_["NEG_WR1_into_filled_journal"] = sweep(U["rotors"]["WR1"].translate((0, 0, -3)), filled, (0, 0, 3))
    G["insertion"] = I_
    f = lambda k: I_[k]["full_swept_intersection_mm3"]
    log(out, "insertion: leg into wing %.4f mm3 (pins+bumps alone %.4f; core alone %.4f), into hull %.4f; WR1 journal snap %.4f; NEGATIVE CONTROL %s: filled journal %.4f"
        % (f("leg_into_wing"), f("pins_bumps_into_wing"), f("legcore_into_wing"), f("leg_into_hull"), f("WR1_into_journal"),
           "OK" if f("NEG_WR1_into_filled_journal") > 5*f("WR1_into_journal")+.05 else "FAILED", f("NEG_WR1_into_filled_journal")))
    # door
    gear = union([U["leg"], rotors])
    G["door"] = dict(volume_mm3=U["plug"].volume() if U["plug"] else 0, stowed_gap_to_host=turn(U["plug"], P, A, -90.).min_gap(fixed, .6) if U["plug"] else None,
                     down_gap_to_rotors=U["plug"].min_gap(rotors, .6) if U["plug"] else None,
                     residual_opening_mm2_x0=U["opening"].area, residual_bounds_uw=list(np.round(U["opening"].bounds, 3)) if not U["opening"].is_empty else None)
    log(out, "door (leg-carried plug): stowed gap to host %.3f, down gap to rotors %.3f, residual open section %.3f mm2 at x0"
        % (G["door"]["stowed_gap_to_host"], G["door"]["down_gap_to_rotors"], G["door"]["residual_opening_mm2_x0"]))
    G["oml"] = oml_gate(out, U)
    write(out/"gates-WR.json", G)
    return U, G


RUN7_LEG = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/sg01-wing/run7/parts/leg-WR.npz")


def oml_depth(stowed, oml, n=150000):
    """min signed distance (+ inside) of the stowed part surface to the OML; vertices + area samples
    in the lowest 1.5 mm (the belly face; everything above sits in the well/slot inside the hosts)."""
    import trimesh
    tm = trimesh.Trimesh(*arr(oml), process=False)
    lt = trimesh.Trimesh(*arr(stowed), process=False)
    pts = np.r_[lt.vertices, trimesh.sample.sample_surface(lt, n, seed=1)[0]]
    pts = pts[pts[:, 2] < pts[:, 2].min() + 1.5]
    sd = trimesh.proximity.signed_distance(tm, pts)
    i = int(np.argmin(sd))
    return float(sd[i]), pts[i].round(3).tolist(), pts, sd


def thickness_up(stowed, pts):
    """material thickness straight up (+z, into the wing) from each belly point."""
    import trimesh
    lt = trimesh.Trimesh(*arr(stowed), process=False)
    o = pts + [0, 0, 1e-3]
    loc, ri, _ = lt.ray.intersects_location(o, np.tile([0., 0, 1], (len(o), 1)), multiple_hits=False)
    t = np.full(len(o), np.nan)
    t[ri] = loc[:, 2] - o[ri, 2]
    return t


def oml_gate(out, U):
    """R5(a): stowed WR leg >= 0.05 inside the OML (uncut Wing-R-3 + fairing); trimmed leg section >= 0.8."""
    from c2_geometry import array_mesh
    P, A = U["P"], U["A"]
    res = {}
    for nm, leg in (("leg", U["leg"]), ("NEG_run7_leg", array_mesh(RUN7_LEG))):
        st = turn(leg, P, A, -90.)
        b = np.asarray(st.bounding_box())
        _, (xs, ys, Zo) = below_oml(union([U["hull"], U["wing"]]), b, 0., step=.02)
        import trimesh
        lt = trimesh.Trimesh(*arr(st), process=False)
        sp, fi = trimesh.sample.sample_surface(lt, 200000, seed=1)
        pts = np.r_[lt.vertices, sp]
        down = np.r_[np.zeros(len(lt.vertices), bool), lt.face_normals[fi][:, 2] < -.7]
        ix = np.clip(np.round((pts[:, 0]-xs[0])/.02).astype(int), 0, len(xs)-1)
        iy = np.clip(np.round((pts[:, 1]-ys[0])/.02).astype(int), 0, len(ys)-1)
        zl = Zo[ix, iy]
        keep = np.isfinite(zl)
        sd = np.full(len(pts), np.inf); sd[keep] = pts[keep, 2] - zl[keep]     # + = above (inside) the lower OML
        i = int(np.argmin(sd)); d = float(sd[i]); at = pts[i].round(3).tolist()
        res[nm] = dict(min_inside_mm=d, at=at, measure="vertical depth above the lower OML (uncut fairing+Wing-R-3, first hit from below), outside the closed W well-door footprint")
        if nm == "leg":
            face = pts[(sd < OML_IN + .10) & down]        # the trimmed, down-facing belly face
            lo, hi = face.min(0), face.max(0)               # section away from the face's own edges (0.3 band = plug taper at the tines)
            face = face[(face[:, 0] > lo[0]+.3) & (face[:, 0] < hi[0]-.3) & (face[:, 1] > lo[1]+.3) & (face[:, 1] < hi[1]-.3)]
            th = thickness_up(st, face) if len(face) else np.array([np.nan])
            ok_t = th[np.isfinite(th)]
            res[nm].update(face_points=int(len(face)), section_min_mm=float(ok_t.min()) if len(ok_t) else None,
                           section_p01_mm=float(np.percentile(ok_t, 1)) if len(ok_t) else None,
                           section_min_at=face[np.isfinite(th)][int(np.argmin(ok_t))].round(3).tolist() if len(ok_t) else None,
                           trim_removed_mm3=U["oml_trim"]["removed_mm3"])
    L, N = res["leg"], res["NEG_run7_leg"]
    ok = L["min_inside_mm"] >= OML_IN and (L["section_min_mm"] or 0) >= .8
    log(out, "GATE R5a stowed WR leg inside OML: min %.3f mm (>= %.2f) at %s; trimmed-face section min %.3f mm (>= 0.8) at %s; trim removed %.3f mm3 -> %s"
        % (L["min_inside_mm"], OML_IN, L["at"], L["section_min_mm"] or -1, L["section_min_at"], L["trim_removed_mm3"], "PASS" if ok else "FAIL"))
    log(out, "NEGATIVE CONTROL %s: run7 leg stowed min inside OML %.3f mm at %s (< %.2f)"
        % ("OK" if N["min_inside_mm"] < OML_IN - .02 else "FAILED", N["min_inside_mm"], N["at"], OML_IN))
    res["ok"] = ok
    return res


# ---- WR well door (2nd door): one panel over the W well belly opening, hinged at the inboard edge
WELL = (87.55, 97.10, 4.12, 10.08)   # fair-06 opening: x ends (well end walls), y inboard wall / outboard skin edge
DOOR_T = .70
DPIN_R = .32         # door pins (>= R0.30), along x into the well end walls
DPIN_L = .55
DOOR_OPEN = -70.     # transit (BR stowed): about +x, free edge swings down; WR folds past it
FIN = dict(t=.40, slit=.30, root=5.3, h=.05, edge=.30, slant=-.20)   # R5c: mean tine .40, slit slanted .20 across the door thickness (no vertical see-through)
END_GAP = .20        # R5c: door end faces vs planar well end walls (designed seam ~0.20, <= 0.25)
NOTCH_YEND = 9.561045477817936   # run8 slit end y that set the bump/notch station
EG_NOTCH = .28       # run7/run8 end gap that sized the bump/notch pair: kept so the fair-07 notch cutter is unchanged   # closed hold: in-plane end tines, slit stops EDGE short of the free edge (tine clamped both ends, bump at mid-span), bump into end-wall notch
HINGE_IN = .45       # hinge line this far outboard of the inboard well wall
HINGE_UP = .62       # pin axis this far above the outer skin (socket r .47 keeps .15 of skin under it)


def oml_solid(wing):
    """OML = uncut fairing/body skin (no well openings; fair-06 source) + uncut Wing-R-3."""
    from c3_gear_main import BODY as B
    return union([array_mesh(B/"uncut-detailed-support.npz"), wing])


def below_oml(hosts_uncut, sb, inset, step=.04):
    """Solid between z=sb.zmin-1 and (lower OML + inset/cos(slope)) over the stowed-leg footprint:
    lower OML = first hit of a ray straight up into the uncut hosts (the well cavity is above it)."""
    import trimesh
    tm = trimesh.Trimesh(*arr(hosts_uncut ^ box((sb[0]-1, sb[1]-1, sb[2]-3), (sb[3]+1, sb[4]+1, sb[5]+3))), process=False)
    xs = np.arange(sb[0]-.4, sb[3]+.4+step, step)
    ys = np.arange(sb[1]-.4, sb[4]+.4+step, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, sb[2]-2.)]
    loc, ri, tri = tm.ray.intersects_location(o, np.tile([0., 0, 1], (len(o), 1)), multiple_hits=False)
    Z = np.full(X.size, sb[5]+1.)                  # no host above: whole column is outside
    nz = np.abs(tm.face_normals[tri][:, 2]).clip(.3, 1)
    Z[ri] = loc[:, 2] + inset/nz
    Zo = np.full(X.size, np.nan); Zo[ri] = loc[:, 2]
    # behind the closed W well door (its outer skin is the OML there): no trim
    e = .12 if inset > 0 else 0.       # trimming: also trim a 0.12 band inside the door edge
    w = (o[:, 0] > WELL[0]+e) & (o[:, 0] < WELL[1]-e) & (o[:, 1] > WELL[2]+e) & (o[:, 1] < WELL[3]-e)
    Z[w] = sb[2]-.5; Zo[w] = np.nan
    Z = Z.reshape(X.shape)
    nx, ny = X.shape
    idx = lambda i, j: i*ny + j
    top = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    bot = np.c_[X.ravel(), Y.ravel(), np.full(X.size, sb[2]-1.)]
    V = np.r_[top, bot]; nb = len(top); F = []
    for i in range(nx-1):
        for j in range(ny-1):
            a, b_, c, d = idx(i, j), idx(i+1, j), idx(i+1, j+1), idx(i, j+1)
            F += [(a, b_, c), (a, c, d), (nb+a, nb+c, nb+b_), (nb+a, nb+d, nb+c)]
    for i in range(nx-1):
        for j, s_ in ((0, 1), (ny-1, -1)):
            a, b_ = idx(i, j), idx(i+1, j)
            F += [(a, nb+a, b_), (b_, nb+a, nb+b_)] if s_ > 0 else [(a, b_, nb+a), (b_, nb+b_, nb+a)]
    for j in range(ny-1):
        for i, s_ in ((0, 1), (nx-1, -1)):
            a, b_ = idx(i, j), idx(i, j+1)
            F += [(a, b_, nb+a), (b_, nb+b_, nb+a)] if s_ > 0 else [(a, nb+a, b_), (b_, nb+a, nb+b_)]
    m = md.Manifold(md.Mesh(np.asarray(V, np.float32), np.asarray(F, np.uint32)))
    if m.volume() < 0 or m.is_empty():
        F = [(a, c, b_) for a, b_, c in F]
        m = md.Manifold(md.Mesh(np.asarray(V, np.float32), np.asarray(F, np.uint32)))
    assert not m.is_empty(), "below_oml heightfield not manifold"
    return m, (xs, ys, Zo.reshape(X.shape))


def grow(m, r, n=14):
    dirs = [np.array(d, float) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    dirs += [np.array((a, b, c))/np.sqrt(3) for a in (1, -1) for b in (1, -1) for c in (1, -1)]
    dirs += [np.array(v, float)/np.sqrt(2) for v in ((1, 1, 0), (1, -1, 0), (-1, 1, 0), (-1, -1, 0), (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1), (0, 1, 1), (0, 1, -1), (0, -1, 1), (0, -1, -1))]
    return union([m] + [m.translate(tuple(r*d)) for d in dirs[:n]])


def door_wing(U, gap=FIT, carve_hinge=True):
    """Panel = fair-06 uncut skin band over the opening, minus the hull grown by the edge gap,
    minus the hinge-edge relief (hull near the hinge grown .25, swept over the open angle)."""
    from c3_gear_main import BODY as B
    skin = array_mesh(B/"uncut-detailed-support.npz")
    x0, x1, y0, y1 = WELL
    band = skin - skin.translate((0, 0, DOOR_T))
    pnl = band ^ box((x0, y0, 3.), (x1, y1, 9.5))
    hull = U["hull"]
    yh = y0 + HINGE_IN
    zo = float(np.asarray((skin ^ box(((x0+x1)/2-.05, yh-.05, -1), ((x0+x1)/2+.05, yh+.05, 14))).bounding_box())[2])
    zh = zo + HINGE_UP
    H = np.array([0., yh, zh])
    knuckle = md.Manifold.cylinder(x1-x0, DPIN_R+.13, DPIN_R+.13, 48).rotate((0, 90, 0)).translate((x0, yh, zh)) ^ box((x0, yh-1, zo+.05), (x1, yh+1, zh+1))
    pnl = pnl + knuckle
    if gap > 0:
        # R5c: end faces cut flat at END_GAP from the planar end walls; the grown-hull trim only for the walls between them
        pnl = pnl ^ box((x0+END_GAP, y0-2, 2.), (x1-END_GAP, y1+2, 11.))
        pnl = pnl - grow(hull ^ box((x0+.001, y0-2, 2.), (x1-.001, y1+2, 11.)), gap+.13, 26)
        stow = turn(union([U["leg"]] + list(U["rotors"].values())), U["P"], U["A"], -90.)
        pnl = pnl - grow(stow ^ box((x0-1, y0-1, 2.), (x1+1, y1+1, 9.5)), gap+.03, 26)
    if carve_hinge:
        near = hull ^ box((x0+.001, yh-3, zh-3), (x1-.001, yh+3, zh+3))   # R5c: end walls are normal to the hinge axis: no relief
        g = grow(near, gap+.20, 26)
        carve = union([turn(g, H, np.array([1., 0, 0]), a) for a in np.arange(0., abs(DOOR_OPEN)+.6, .5)])
        pnl = pnl - carve
    pnl = clean(pnl)
    pnl = union([g for g in pnl.decompose() if g.volume() > .2])
    pins = md.Manifold.cylinder(x1-x0+2*DPIN_L, DPIN_R, DPIN_R, 48).rotate((0, 90, 0)).translate((x0-DPIN_L, yh, zh))
    yend = float(np.asarray(pnl.bounding_box())[4]) - FIN["edge"]      # slit stops 0.30 short of the free edge
    yb = (FIN["root"] + NOTCH_YEND)/2       # R5c: bump/notch station pinned to run8 so the fair-07 notch cutter is unchanged
    zb = float(np.asarray((skin ^ box(((x0+x1)/2-.05, yb-.05, -1), ((x0+x1)/2+.05, yb+.05, 14))).bounding_box())[2]) + DOOR_T/2
    slits, bumps, notches = [], [], []
    eg = EG_NOTCH if gap > 0 else 0.      # bump/notch sizing (unchanged cutter)
    ef = END_GAP if gap > 0 else 0.       # actual flat end-face gap
    k = FIN["slant"]/DOOR_T
    for xa, sg in ((x0+eg, 1), (x1-eg, -1)):
        xf = x0+ef if sg > 0 else x1-ef
        pts = []
        for z in (zb-1.2, zb+1.2):
            for w in (FIN["t"], FIN["t"]+FIN["slit"]):
                for yy in (FIN["root"], yend):
                    pts.append((xf+sg*(w+k*(z-zb)), yy, z))
        slits.append(hull_pts(pts))
        for gr, acc in ((0., bumps), (.03, notches)):
            h = eg + FIN["h"] + gr
            base, top = .08 + (eg+FIN["h"])/np.tan(np.deg2rad(FLANK)) + gr, .08 + gr
            pts = [(xa+.12*sg, yb+u, zb+v) for u in (-base, base) for v in (-base, base)]
            pts += [(xa-sg*h, yb+u, zb+v) for u in (-top, top) for v in (-top, top)]
            acc.append(hull_pts(pts))
    pnl = clean(pnl - union(slits))
    fins = []
    door = clean(union([pnl, pins] + fins + bumps))
    U["door_bumps"] = union(bumps)
    U["door_nobump"] = clean(union([pnl, pins]))
    U["door_fin_meta"] = dict(slant=FIN["slant"], end_gap=END_GAP, bump_z=zb, bump_y=yb, a=yb-FIN["root"], b=yend-yb, L=yend-FIN["root"], slit_end_y=yend)
    # sockets: bore r+FIT, depth pin+FIT, with a snap mouth (0.60 wide, < 0.64 pin) down to the outer skin
    sock = []
    for xa, sg in ((x0, -1), (x1, 1)):
        b = md.Manifold.cylinder(DPIN_L+FIT+.02, DPIN_R+FIT, DPIN_R+FIT, 48).rotate((0, 90, 0))
        b = b.translate((xa-.02, yh, zh)) if sg > 0 else b.mirror((1, 0, 0)).translate((xa+.02, yh, zh))
        mouth = box((min(xa, xa+sg*(DPIN_L+FIT)), yh-.30, zo-1.), (max(xa, xa+sg*(DPIN_L+FIT)), yh+.30, zh))
        sock.append(union([b, mouth]))
    return door, union(sock + notches), dict(axis=[1., 0, 0], point=H.tolist(), open_deg=DOOR_OPEN, skin_z_at_hinge=zo)


def door_gates(out, U):
    P, A = U["P"], U["A"]
    door, sockets, h = door_wing(U)
    H, X = np.array(h["point"]), np.array(h["axis"])
    hullc = U["hull_cut"] - sockets
    save_mesh(out/"parts"/"door-well-WR.npz", door)
    _stl(out/"parts"/"door-well-WR.stl", door)
    save_mesh(out/"parts"/"door-sockets-cutter-WR-fair07.npz", sockets)
    pins = md.Manifold.cylinder(40, DPIN_R+.01, DPIN_R+.01, 48).rotate((0, 90, 0)).translate((70, H[1], H[2]))
    pnl = door - pins
    gearW = union([U["leg"]] + list(U["rotors"].values()))
    cb, Pb, Ab, _ = stations("B")
    brd = body_stowed(down=True)
    brs = body_stowed()
    opened = turn(door, H, X, DOOR_OPEN)
    G = dict(bodies=len(door.decompose()), volume_mm3=door.volume(), hinge=h, pin_r=DPIN_R, door_t=DOOR_T,
             bounds=np.asarray(door.bounding_box()).round(3).tolist(), open_bounds=np.asarray(opened.bounding_box()).round(3).tolist())
    G["pins_in_sockets_gap"] = (door ^ box((0, 0, 0), (WELL[0]+.01, 30, 30))).min_gap(hullc, .6)
    G["closed_vs_hull"] = pnl.min_gap(hullc, .6)
    G["closed_vs_wing"] = door.min_gap(U["wing_host"], .6)
    G["closed_vs_WR_stowed"] = door.min_gap(turn(gearW, P, A, -90.), .6)
    G["closed_vs_BR_stowed"] = door.min_gap(brs, .6)
    G["open_sweep_vs_wing"] = fold(door, U["wing_host"], H, X, DOOR_OPEN)
    G["open_sweep_vs_WR_down"] = fold(door, gearW, H, X, DOOR_OPEN)
    G["open_sweep_vs_BR_stowed"] = fold(door, brs, H, X, DOOR_OPEN)
    G["WR_fold_vs_open_door"] = fold(gearW, opened, P, A, -90.)
    G["closed_vs_WR_down"] = door.min_gap(gearW, .6)
    G["closed_vs_BR_down"] = door.min_gap(brd, .6)
    G["NEG_open_with_BR_down"] = fold(door, brd, H, X, DOOR_OPEN)
    nb = U["door_nobump"] - pins
    G["closed_vs_hull"] = nb.min_gap(hullc, .6)
    G["bump_notch_gap_closed"] = U["door_bumps"].min_gap(hullc, .6)
    G["pins_in_sockets_gap"] = (door - nb).min_gap(hullc, .6) if False else (union([door ^ box((0, 0, 0), (WELL[0]-.005, 30, 30)), door ^ box((WELL[1]+.005, 0, 0), (200, 30, 30))]) - U["door_bumps"]).min_gap(hullc, .6)
    G["open_sweep_vs_hull"] = fold(nb, hullc, H, X, DOOR_OPEN)        # bumps excluded: their ride is the intended detent
    ride = [(turn(U["door_bumps"], H, X, -a) ^ hullc).volume() for a in np.arange(0., 70.1, 1.)]
    G["bump_ride_mm3"] = dict(at_closed=ride[0], max=max(ride), at_open=ride[-1])
    E = E_PLA
    fm = U["door_fin_meta"]
    aa, bb, LL = fm["a"], fm["b"], fm["L"]
    zz = np.linspace(-DOOR_T/2, DOOR_T/2, 2001)          # R5c: slanted tine section, width w(z) = t + slant*z/T
    ww = FIN["t"] + FIN["slant"]*zz/DOOR_T
    xbar = np.trapezoid(ww**2/2, zz)/np.trapezoid(ww, zz)
    I = np.trapezoid((ww**3)/3 - ww**2*xbar + ww*xbar**2, zz)
    cmax = max(xbar, float((ww-xbar).max()))
    k = 3*E*I*LL**3/(aa**3*bb**3)      # beam clamped at both ends, point load at a from the root
    F = k*FIN["h"]
    lever = float(np.hypot(fm["bump_y"]-H[1], U["door_fin_meta"]["bump_z"]-H[2]))
    hold = 2*F*np.tan(np.deg2rad(FLANK))*lever
    wt = door.volume()*1.24e-3*9.81e-3*float(abs(np.asarray(door.bounding_box())[[1, 4]].mean()-H[1]))
    G["closed_hold"] = dict(k_N_per_mm=k, radial_N=F, lever_mm=lever, release_Nmm_two_fins_mu0=hold, static_weight_Nmm=wt,
                            ratio=hold/max(wt, 1e-9), I_mm4=I, c_max=cmax, strain=1.5*(2*cmax)*FIN["h"]*LL*max(aa, bb)/(aa**2*bb**2), a=aa, b=bb, L=LL, slit_end_y=fm["slit_end_y"])
    G["open_tip_z_vs_wheel_bottom"] = float(np.asarray(opened.bounding_box())[2] - min(np.asarray(r.bounding_box())[2] for r in U["rotors"].values()))
    keys = ("closed_vs_hull", "closed_vs_wing", "closed_vs_WR_stowed", "closed_vs_WR_down", "closed_vs_BR_stowed", "closed_vs_BR_down")
    sweeps = ("open_sweep_vs_hull", "open_sweep_vs_wing", "open_sweep_vs_WR_down", "open_sweep_vs_BR_stowed", "WR_fold_vs_open_door")
    ch = G["closed_hold"]
    ok = ch["ratio"] >= 3 and ch["strain"] <= .02 and G["bump_ride_mm3"]["at_closed"] < 1e-6 and all(G[k] >= .15 for k in keys) and all(G[k]["lower_mm"] >= .15 for k in sweeps) and G["bodies"] == 1 and G["pins_in_sockets_gap"] >= .10
    log(out, "GATE WR well door (closed stowed and gear down; -70 only in transit with BR stowed): closed vs hull %.3f wing %.3f WR-stowed %.3f WR-down %.3f BR-stowed %.3f BR-down %.3f; open sweep 0..-70 vs hull %.3f wing %.3f WR-down %.3f BR-stowed %.3f; WR fold vs door at -70 %.3f; pin-socket %.3f; closed hold %.3f N mm vs weight %.5f (%.0fx) strain %.2f%%, bump ride max %.4f mm3 closed %.4f -> %s"
        % tuple([G[k] for k in keys] + [G[k]["lower_mm"] for k in sweeps] + [G["pins_in_sockets_gap"], ch["release_Nmm_two_fins_mu0"], ch["static_weight_Nmm"], ch["ratio"], 100*ch["strain"], G["bump_ride_mm3"]["max"], G["bump_ride_mm3"]["at_closed"], "PASS" if ok else "FAIL"]))
    log(out, "NEGATIVE CONTROL %s: opening the door with BR DOWN lower %.3f at %.1f deg"
        % ("OK" if G["NEG_open_with_BR_down"]["lower_mm"] < .05 else "FAILED", G["NEG_open_with_BR_down"]["lower_mm"], G["NEG_open_with_BR_down"]["witness_deg"]))
    G["NEG_bumps_without_notches_closed_mm3"] = (U["door_bumps"] ^ U["hull_cut"]).volume()
    log(out, "NEGATIVE CONTROL %s: closed-hold bumps without the end-wall notches overlap the shell %.4f mm3 (with notches %.4f)"
        % ("OK" if G["NEG_bumps_without_notches_closed_mm3"] > 1e-3 else "FAILED", G["NEG_bumps_without_notches_closed_mm3"], G["bump_ride_mm3"]["at_closed"]))
    # controls: no edge gap and no hinge relief -> the panel must hit the shell
    neg, _, _ = door_wing(U, gap=0., carve_hinge=False)
    G["NEG_no_gap_no_relief"] = fold(neg - pins, hullc, H, X, DOOR_OPEN)
    log(out, "NEGATIVE CONTROL %s: door without edge gap or hinge relief, open sweep vs hull lower %.3f"
        % ("OK" if G["NEG_no_gap_no_relief"]["lower_mm"] < .05 else "FAILED", G["NEG_no_gap_no_relief"]["lower_mm"]))
    G["NEG_closed_door_vs_WR_folding"] = fold(gearW, door, P, A, -90.)
    log(out, "NEGATIVE CONTROL %s: WR folding against the CLOSED door lower %.3f"
        % ("OK" if G["NEG_closed_door_vs_WR_folding"]["lower_mm"] < .05 else "FAILED", G["NEG_closed_door_vs_WR_folding"]["lower_mm"]))
    S = well_survey(out, U, door, sockets, "run9")
    C = well_survey(out, U, array_mesh(RUN8/"door-well-WR.npz"), array_mesh(RUN8/"door-sockets-cutter-WR-fair07.npz"), "run8-control")
    G["survey"], G["NEG_survey_run8"] = S, C
    w = lambda r: ", ".join("%.3f%s@(%.2f,%.2f)z%g" % (t["dia"], "s" if t["seam"] else "n", t["at"][0], t["at"][1], t["clip_z"]) for t in r["top"][:6])
    log(out, "GATE WR well upward-ray survey (all stowed triangles clipped at Z 8..13, largest clear disk, seam<=0.25 non-seam<=0.15): seam max %.3f non-seam max %.3f -> %s; top: %s"
        % (S["seam_max"], S["other_max"], "PASS" if S["ok"] else "FAIL", w(S)))
    log(out, "NEGATIVE CONTROL %s: run8 door in the same survey seam max %.3f non-seam max %.3f; top: %s"
        % ("OK" if (not C["ok"] and C["seam_max"] >= .30) else "FAILED", C["seam_max"], C["other_max"], w(C)))
    write(out/"door-WR.json", G)
    return G


LEG_POSE = (-111., 0., 0.)   # about x: upper strut flat (t vertical, n down), tines and bumps flex in the layer plane


def slice_wing(out, neg=False):
    """P2S slice of leg-WR alone (c3_gear_main.slice_body pattern): object-level supports, strict parser."""
    import json, zipfile
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    from c3_cradle import conditioned
    from c3_gear_main import deposit_gate
    dst = out/("slice-neg-nosupport" if neg else "slice")
    dst.mkdir(exist_ok=False)
    supports = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="0",
                    support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    objs = dict(leg=("leg-WR", LEG_POSE, (110., 128.)), door=("door-well-WR", (-23., 0., 0.), (150., 128.)))
    objects, spec, layout = [], {}, {}
    for i, (name, (f, rot, ctr)) in enumerate(objs.items()):
        if not (out/"parts"/(f+".npz")).exists():
            continue
        m = conditioned(array_mesh(out/"parts"/(f+".npz"))).rotate(rot)
        b = np.array(m.bounding_box()).reshape(2, 3)
        centre = np.array(ctr)
        off = np.r_[centre-b[:, :2].mean(0), -b[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(m.translate(off)))
        layout[name] = dict(rotation=list(rot), offset=off.tolist(), centre=centre.tolist(), height=float(b[1, 2]-b[0, 2]))
        objects.append(dict(path=stl[0], count=1, filaments=[1], assemble_index=[len(objects)+1]))
        spec[str(len(objects))] = dict(name=name, extruder=1, settings=dict(wall_loops="3", brim_type="outer_only", brim_width="2", enable_support="0" if neg else "1", **supports))
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 SG01 WR", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **supports)
        if neg:
            process.update(enable_support="0")
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    target = dst/"sliced.3mf"
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", target, dst/"registered.3mf"])
    cost, = plate_costs(target)[0]
    rows = deposit_gate(out, dst, "WR-NEG-nosupport" if neg else "WR")
    if neg:
        log(out, "NEGATIVE CONTROL %s: leg without supports isolated starts %d" % ("OK" if rows["isolated_starts"] >= 3 else "FAILED", rows["isolated_starts"]))
        write(out/"slice-WR-neg.json", rows)
        return rows
    rows["cost"] = cost
    rows["layout"] = layout
    log(out, "slice WR leg: %s %.2f g transitions %s; deposits %s" % (cost["time"], cost["grams"], cost["transitions"], rows["ok"]))
    write(out/"slice-WR.json", rows)
    return rows


RUN8 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/sg01-wing/run8/parts")
SURVEY_BOX = (86.9, 3.8, 97.8, 16.7)     # W well + leg slot footprint (x0, y0, x1, y1)


def well_survey(out, U, door, sockets, label, zs=(8., 9., 10., 11., 12., 13.)):
    if "survey_oml" not in U:                        # uncut OML (fair-06 skin + Wing-R) first-hit Z on a 0.025 grid
        import trimesh
        from c3_gear_main import BODY as B
        sk = union([array_mesh(B/"uncut-detailed-support.npz"), U["wing"]]) ^ box((SURVEY_BOX[0]-1, SURVEY_BOX[1]-1, -5), (SURVEY_BOX[2]+1, SURVEY_BOX[3]+1, 30))
        v, f = arr(sk)
        tm = trimesh.Trimesh(v, f, process=False)
        xs = np.arange(SURVEY_BOX[0], SURVEY_BOX[2], .025)+.0125
        ys = np.arange(SURVEY_BOX[1], SURVEY_BOX[3], .025)+.0125
        gx, gy = np.meshgrid(xs, ys, indexing="ij")
        o = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, -5.)]
        loc, ri, _ = tm.ray.intersects_location(o, np.tile([0, 0, 1.], (len(o), 1)), multiple_hits=True)
        zo = np.full(len(o), np.inf)
        np.minimum.at(zo, ri, loc[:, 2])
        U["survey_oml"] = (xs, ys, zo.reshape(gx.shape))
    res = [well_survey_z(U, door, sockets, label, z) for z in zs]
    seam = max(r["seam_max"] for r in res)
    other = max(r["other_max"] for r in res)
    top = sorted([dict(t, clip_z=r["clip_z"]) for r in res for t in r["top"]], key=lambda t: -t["dia"])
    return dict(label=label, ok=seam <= .25 and other <= .15, seam_max=seam, other_max=other, per_z=[{k: r[k] for k in ("clip_z", "seam_max", "other_max", "regions")} for r in res], top=top[:14])


def well_survey_z(U, door, sockets, label, ztop):
    """R5c: full upward-ray survey of the stowed WR well footprint. All posed triangles (fair-07-equivalent
    hull = fair-06 - slot - door sockets/notches, Wing-R host, closed door, stowed leg + rotors, stowed BR)
    are clipped to Z <= 13 and projected to XY; every clear region's largest clear disk is measured.
    A clear region is a designed door seam if it touches the door outline (within 0.05 mm)."""
    import trimesh
    from shapely.ops import unary_union
    P, A = U["P"], U["A"]
    x0, y0, x1, y1 = SURVEY_BOX
    clipbox = box((x0-1, y0-1, -5.), (x1+1, y1+1, ztop))
    gear = turn(union([U["leg"]] + list(U["rotors"].values())), P, A, -90.)
    items = dict(hull=U["hull_cut"] - sockets, wing=U["wing_host"], door=door, gear=gear, BR=body_stowed())
    polys, door_out, gear_out = [], None, None
    for k, m in items.items():
        c = m ^ clipbox
        if c.is_empty():
            continue
        v, f = arr(c)
        tri = v[f][:, :, :2]
        e1, e2 = tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]
        a2 = e1[:, 0]*e2[:, 1] - e1[:, 1]*e2[:, 0]
        tri = tri[np.abs(a2) > 1e-12]
        pp = unary_union([sh.Polygon(t) for t in tri]).buffer(0)
        polys.append(pp)
        if k == "door":
            door_out = pp
        if k == "gear":
            gear_out = pp
    blocked = unary_union(polys)
    xs, ys, zo = U["survey_oml"]
    inside = zo < ztop - .30                          # a clip only counts where it lies >= 0.30 above the local OML (through the skin)
    rects = []
    for i, x in enumerate(xs):
        col = np.r_[False, inside[i], False].astype(int)
        d = np.diff(col)
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            rects.append(sh.box(x-.0125, ys[a]-.0125, x+.0125, ys[b-1]+.0125))
    mask = unary_union(rects).buffer(0) if rects else sh.Polygon()
    free = sh.box(x0, y0, x1, y1).intersection(mask).difference(blocked)
    rows = []
    for g in sh.get_parts(free):
        if g.area < 1e-8:
            continue
        mic = shapely.maximum_inscribed_circle(g, .0005)
        cx, cy = mic.coords[0]
        r = float(mic.length)
        gb = g.buffer(.05)
        seam = bool(door_out is not None and gb.intersects(door_out.boundary) and not shapely.contains(door_out.buffer(.001), g))
        # door perimeter (to skin or to the leg-carried door) = seam; holes inside the door and leg-to-shell slot gaps are not seams
        rows.append(dict(dia=2*r, at=[round(cx, 4), round(cy, 4)], area=float(g.area), seam=bool(seam), bounds=np.round(g.bounds, 3).tolist()))
    rows.sort(key=lambda r: -r["dia"])
    seam_max = max([r["dia"] for r in rows if r["seam"]] or [0.])
    other_max = max([r["dia"] for r in rows if not r["seam"]] or [0.])
    ok = seam_max <= .25 and other_max <= .15
    res = dict(label=label, clip_z=ztop, ok=ok, seam_max=seam_max, other_max=other_max, regions=len(rows), top=rows[:8])
    return res


def slice_airframe_wing(out, stl, label):
    """R4 gate: Wing-R-3-sg01 alone with the airframe process (supports OFF, 0.12 layers, wall_loops 3),
    in its own print frame (root down, no rotation); strict starts via c3_gear_main.deposit_gate."""
    import json, zipfile
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    from c3_gear_main import deposit_gate
    import trimesh
    dst = out/f"slice-wing-{label}"
    dst.mkdir(exist_ok=False)
    t = trimesh.load(stl)
    m = md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    b = np.array(m.bounding_box()).reshape(2, 3)
    centre = np.array([128., 128.])
    off = np.r_[centre-b[:, :2].mean(0), -b[0, 2]]
    f = encode(dst/"wing.stl", *arr(m.translate(off)))
    layout = dict(wing=dict(rotation=[0., 0., 0.], offset=off.tolist(), centre=centre.tolist(), height=float(b[1, 2]-b[0, 2])))
    write(dst/"plates.json", dict(plates=[dict(plate_name=f"A380 Wing-R-3 {label}", need_arrange=False,
                                               objects=[dict(path=f[0], count=1, filaments=[1], assemble_index=[1])])]))
    write(dst/"objects.json", {"1": dict(name="wing", extruder=1, settings=dict(wall_loops="3", enable_support="0"))})
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(enable_support="0", wall_loops="3", layer_height="0.12", initial_layer_print_height="0.2")
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    target = dst/"sliced.3mf"
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", target, dst/"registered.3mf"])
    cost, = plate_costs(target)[0]
    rows = deposit_gate(out, dst, f"Wing-R-3 {label}")
    rows["cost"] = cost
    rows["layout"] = layout
    rows["mesh_to_kit_frame"] = "slice frame = mesh frame + offset %s" % np.round(off, 3).tolist()
    write(out/f"slice-wing-{label}.json", rows)
    return rows


def r4_gates(out):
    new = slice_airframe_wing(out, out/"parts"/"Wing-R-3-sg01.stl", "run8")
    neg = slice_airframe_wing(out, RUN7_LEG.parent/"Wing-R-3-sg01.stl", "NEG-run7")
    ramps = read(out/"parts.json")["canoe_ramps"]
    log(out, "GATE R4 Wing-R-3-sg01 airframe slice (supports off, 0.12, wall_loops 3): components %s strict starts %d -> %s; ramps %s"
        % (new["components"], new["isolated_starts"], "PASS" if new["ok"] else "FAIL",
           [(r["layer"], round(r["area_mm2"], 3), round(r["ramp_added_mm3"], 3), r["ramp_D"]) for r in ramps]))
    log(out, "NEGATIVE CONTROL %s: run7 wing strict starts %d %s"
        % ("OK" if new["ok"] and neg["isolated_starts"] >= 1 else "FAILED", neg["isolated_starts"], neg["isolated"][:5]))
    return new, neg


if __name__ == "__main__":
    out = Path(sys.argv[2])
    if sys.argv[1] == "door":
        U = build(out)
        door_gates(out, U)
    if sys.argv[1] == "all":
        U, G = gates(out)
        door_gates(out, U)
        slice_wing(out)
        slice_wing(out, neg=True)
        r4_gates(out)
    if sys.argv[1] == "slice":
        slice_wing(out)
    if sys.argv[1] == "slice-neg":
        slice_wing(out, neg=True)
    if sys.argv[1] == "gates":
        gates(out)
    if sys.argv[1] == "r4":
        r4_gates(out)
    if sys.argv[1] == "oml":
        U = build(out)
        oml_gate(out, U)
    if sys.argv[1] == "build":
        U = build(out)
        save(out, U)
        dump_section(out, U)
