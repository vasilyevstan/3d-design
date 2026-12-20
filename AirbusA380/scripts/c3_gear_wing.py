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


# ---------------------------------------------------------------- N3 W03 groove coupon (step 1)
# Root-down foil slab of the published Wing-R-3-sg01 (bed frame: x = X_air + 78.8, y = 97.9874 - Z_air,
# z = Y_air - 12), air Y 54-68. Grooves on the upper skin (low bed y) cut along the local surface
# normal, so the CAD depth is the normal depth.
CPN_Z = (42., 56.)
CPN_W, CPN_D = (.30, .40, .50), (.15, .30, .35)          # 0.35: extra depth row (A1-9 floor is 0.30)
CPN_TRENCH = .70
GROOVE_MIN, GROOVE_MAX, GROOVE_DEPTH = .30, .50, .30     # A1-9 gate (original W03: >= 0.30 wide, >= 0.25 deep)
WING_PUB = R/"sg01-wing/run9/parts/Wing-R-3-sg01.stl"
WMAX_FROM = .15    # upper width bound read at depths 0.15-0.30: the outer-wall bead rounds the groove mouth (r ~0.21)


def _sec(m, z):
    return sh.union_all([sh.Polygon(p).buffer(0) for p in m.slice(z).to_polygons()])


def _xy_plane():
    return np.array([1., 0, 0]), np.array([0., 0, 1]), np.array([0., -1, 0])     # (u=x, v=z) profile, extrude along -y


def _upper(poly, x):
    """nominal upper-skin point (min y) of a bed section at x, and the inward unit normal."""
    def yt(xx):
        g = sh.LineString([(xx, -1e3), (xx, 1e3)]).intersection(poly)
        return g.bounds[1]
    y, ya, yb = yt(x), yt(x-.2), yt(x+.2)
    t = np.array([.4, yb-ya]); t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    n = n if n[1] > 0 else -n
    return np.array([x, y]), t, n


def coupon_geometry(slab):
    """predeclared groove list (bed frame) and the grooved coupon."""
    sec = {z: _sec(slab, z) for z in (CPN_Z[0]+.05, CPN_Z[1]-.05)}
    (le0, _, te0, _), (le1, _, te1, _) = [s.bounds for s in sec.values()]
    z0, z1 = CPN_Z[0]+.05, CPN_Z[1]-.05
    LE = lambda z: le0 + (le1-le0)*(z-z0)/(z1-z0)
    TE = lambda z: te0 + (te1-te0)*(z-z0)/(z1-z0)
    xf = lambda f, z: LE(z) + f*(TE(z)-LE(z))
    G, cuts = [], []
    # spanwise: constant chord fraction lines, print z 1.0 .. 13.0
    # run1 lesson: 1.0 mm groove pitch left 0.5 mm lands that the outer wall rounded off (not a wing
    # condition). Run2: three rows in z, >= 2.4 mm lands, like an isolated seam line on the wing.
    span = [(w, d) for w in CPN_W for d in CPN_D] + [(CPN_TRENCH, .30)]
    rows_z = [(43.0, 46.6), (47.2, 50.8), (51.4, 55.0)]
    slots = [(rows_z[i//4], (.10, .20, .30, .40)[i % 4]) for i in range(len(span))]
    for (w, d), ((za, zb), f) in zip(span, slots):
        G.append(dict(kind="span", w=w, d=d, f=float(f), z=[za, zb], name=f"S{w:.2f}x{d:.2f}"))
        for zs in np.arange(za, zb-1e-9, 1.):
            ze = min(zs+1., zb)
            # run2 lesson: a flat cap is normal to the slanted line, so a 0.01 overrun left a
            # 0.1 mm-wide notch in the groove at every 1 mm piece joint. Overrun 1.0, then clip in z.
            line = sh.LineString([(xf(f, zs-1.), zs-1.), (xf(f, ze+1.), ze+1.)])
            strip = line.buffer(w/2, cap_style="flat") & sh.box(0, zs, 400, ze)
            zm = (zs+ze)/2
            ps, _, n = _upper(_sec(slab, zm), xf(f, zm))
            loc = slab ^ box((xf(f, zm)-2, 0, zs-.1), (xf(f, zm)+2, 200, ze+.1))
            # run3 lesson: a band = loc - shifted loc shares the skin faces with the slab and some
            # pieces did not cut. Cut with a prism that overruns 1.0 into the air instead.
            reach = box((-1e3, ps[1]-1., -1e3), (1e3, ps[1]+d+.40, 1e3))
            cuts.append((slab_xy(strip) ^ reach) - loc.translate((d*n[0], d*n[1], 0)))
    # chordwise: constant-z bands, column A (centre on a layer boundary), column B (centre mid-layer)
    chord = [(w, d) for w in CPN_W for d in CPN_D] + [(CPN_TRENCH, .30)]
    for col, (fa, fb), ph in (("A", (.48, .60), 0.), ("B", (.65, .77), -.06)):
        for k, (w, d) in enumerate(chord):
            zc = CPN_Z[0] + LAYER0 + LAYER*(9 + 10*k) + ph          # print z = 0.2 + 0.12 j (boundary) or -0.06 (mid)
            xa, xb = xf(fa, zc), xf(fb, zc)
            G.append(dict(kind="chord", w=w, d=d, phase=col, zc=zc, x=[xa, xb], name=f"C{col}{w:.2f}x{d:.2f}"))
            sec_c = _sec(slab, zc)
            for xs in np.arange(xa, xb-1e-9, .5):
                xe = min(xs+.5, xb)
                ps, _, n = _upper(sec_c, (xs+xe)/2)
                loc = slab ^ box((xs-1, 0, zc-w/2-.5), (xe+1, 200, zc+w/2+.5))
                cuts.append(box((xs-.001, ps[1]-1., zc-w/2), (xe+.001, ps[1]+d+.40, zc+w/2)) - loc.translate((d*n[0], d*n[1], 0)))
    return G, union(cuts), dict(LE=[le0, le1], TE=[te0, te1], z=[z0, z1])


def slab_xy(poly):
    return slab(poly, 0., 60., np.array([0., 110, 0]), _xy_plane())


def _layers(dst):
    from coupon_paths import parse_gcode
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    off = np.asarray(read(dst/"layout.json")["wing"]["offset"])
    out = []
    for L in layers:
        b = [q for q in L.beads if not q.auxiliary and q.path.length > 0]
        F = sh.union_all(sh.buffer([q.path for q in b], [q.radius-q.error for q in b], quad_segs=8)) if b else sh.Polygon()
        out.append(dict(z=L.z, h=L.h, zb=L.z-L.h-off[2], zt=L.z-off[2], F=affinity.translate(F, -off[0], -off[1])))
    return out


def _free_depth(F, p, n, dmax=.60):
    """distance along the inward normal from the nominal surface point p to the first bead."""
    seg = sh.LineString([p + .005*n, p + dmax*n])
    hit = seg.intersection(F)
    if hit.is_empty:
        return dmax
    pts = np.asarray([c for g in getattr(hit, "geoms", [hit]) for c in g.coords])
    return float(((pts - p) @ n).min())


def measure_grooves(G, slab, layers, depths=np.arange(.02, .3001, .02)):
    rows = []
    secs = {}
    def sec(z):
        k = round(z, 3)
        if k not in secs:
            secs[k] = _sec(slab, z)
        return secs[k]
    lim = slab.bounding_box()
    for g in G:
        samples = []
        if g["kind"] == "span":
            if "_xc" not in g:
                (le0, le1), (te0, te1), (z0, z1) = g["_geo"]
            for L in layers:
                zm = (L["zb"]+L["zt"])/2
                if not (g["z"][0]+.3 <= zm <= g["z"][1]-.3):
                    continue
                if "_xc" in g:                     # N3 wing: piecewise-linear planform (xc, dx/dz) at print z
                    xc, dxdz = g["_xc"](zm)
                else:
                    lez = le0 + (le1-le0)*(zm-z0)/(z1-z0); tez = te0 + (te1-te0)*(zm-z0)/(z1-z0)
                    xc = lez + g["f"]*(tez-lez)
                    dxdz = ((le1-le0) + g["f"]*((te1-te0)-(le1-le0)))/(z1-z0)
                cphi = 1/np.sqrt(1+dxdz**2)
                p, t, n = _upper(sec(zm), xc)
                ws, us = [], []
                for dd in depths:
                    q = p + dd*n
                    line = sh.LineString([q-1.2*t, q+1.2*t]).intersection(sec(zm))
                    free = line.difference(L["F"])
                    best, ub = 0., (0., 0.)
                    for s in getattr(free, "geoms", [free]):
                        if s.is_empty:
                            continue
                        a = np.asarray(s.coords)
                        u = (a - p) @ t
                        if u.min() - 1e-6 <= 0 <= u.max() + 1e-6 or abs(u).min() < g["w"]/(2*cphi):
                            if (u.max()-u.min())*cphi > best:
                                best, ub = (u.max()-u.min())*cphi, (float(u.min()), float(u.max()))
                    ws.append(best); us.append(ub)
                ws = np.array(ws)
                wmin = float(ws.min()); wmax = float(ws[depths >= WMAX_FROM - 1e-9].max())
                ok_d = ws >= GROOVE_MIN - 1e-9
                depth = float(depths[np.argmin(ok_d)] - .02) if not ok_d.all() else float(depths[-1])
                # deeper than 0.30: free depth at the centre line
                dfree = _free_depth(L["F"], p, n)
                samples.append(dict(z=round(zm, 3), width_min=wmin, width_max=wmax, depth_free_centre=dfree,
                                    depth_ok_to=depth, w_by_depth=np.round(ws, 3).tolist(), u_by_depth=us, cphi=float(cphi)))
        else:
            zc, w = g["zc"], g["w"]
            near = [L for L in layers if L["zt"] > zc-.75 and L["zb"] < zc+.75]
            for xs in np.arange(g["x"][0]+.3, g["x"][1]-.3+1e-9, .25):
                prof = []
                for L in near:
                    p, t, n = _upper(sec((L["zb"]+L["zt"])/2), xs)
                    prof.append((L["zb"], L["zt"], _free_depth(L["F"], p, n)))
                def run(D):
                    best, cur, a, iv = 0., None, None, (zc, zc)
                    for zb, zt, df in prof:
                        if df >= D - 1e-9:
                            a = zb if cur is None else a
                            cur = zt
                            if a <= zc <= cur or abs((a+cur)/2-zc) < w:
                                if cur-a > best:
                                    best, iv = cur-a, (float(a), float(cur))
                        else:
                            cur = None
                    return best, iv
                rr = [run(D) for D in depths]
                wd = np.array([r_[0] for r_ in rr])
                wmax_ = float(wd[depths >= WMAX_FROM - 1e-9].max())
                ok_d = wd >= GROOVE_MIN - 1e-9
                depth = float(depths[np.argmin(ok_d)] - .02) if not ok_d.all() else float(depths[-1])
                inband = [df for zb, zt, df in prof if zb >= zc-w/2-.06 and zt <= zc+w/2+.06]
                samples.append(dict(x=round(float(xs), 3), width_min=float(wd.min()), width_max=wmax_,
                                    depth_free_centre=float(max(inband) if inband else 0.), depth_ok_to=depth,
                                    z_by_depth=[r_[1] for r_ in rr]))
        W0 = min(s["width_min"] for s in samples); W1 = max(s["width_max"] for s in samples)
        D0 = min(s["depth_free_centre"] for s in samples)
        orig = [s["width_min"] >= .30 - 1e-9 and s["depth_free_centre"] >= .25 for s in samples]
        a1 = [GROOVE_MIN - 1e-9 <= s["width_min"] and s["width_max"] <= GROOVE_MAX + 1e-9 and s["depth_free_centre"] >= GROOVE_DEPTH - 1e-9
              for s in samples]
        rows.append(dict({k: v for k, v in g.items() if not k.startswith("_")}, samples=len(samples), width_min=W0, width_max=W1,
                         depth_min=D0, pass_original=float(np.mean(orig)), pass_A1=float(np.mean(a1)),
                         worst=[s for s, o in zip(samples, a1) if not o][:3], all=samples))
    return rows


def coupon(out):
    out.mkdir(parents=True, exist_ok=True)
    wing = solid(WING_PUB)
    slab0 = clean(wing ^ box((0, 0, CPN_Z[0]), (400, 400, CPN_Z[1])))
    G, cut, geo = coupon_geometry(slab0)
    for g in G:
        g["_geo"] = (geo["LE"], geo["TE"], geo["z"])
    cpn = clean(slab0 - cut)
    # core under every groove (bed y thickness below the groove floor)
    cores = []
    for g in G:
        if g["kind"] == "span":
            zm = sum(g["z"])/2
            le = geo["LE"][0] + (geo["LE"][1]-geo["LE"][0])*(zm-geo["z"][0])/(geo["z"][1]-geo["z"][0])
            te = geo["TE"][0] + (geo["TE"][1]-geo["TE"][0])*(zm-geo["z"][0])/(geo["z"][1]-geo["z"][0])
            x, z = le + g["f"]*(te-le), zm
        else:
            x, z = sum(g["x"])/2, g["zc"]
        s = _sec(cpn, z)
        seg = sh.LineString([(x, -1e3), (x, 1e3)]).intersection(s)
        cores.append(seg.length)
        g["core_mm"] = round(seg.length, 3)
    (out/"parts").mkdir(exist_ok=True)
    _stl(out/"parts"/"coupon.stl", cpn)
    _stl(out/"parts"/"coupon-filled.stl", slab0)
    write(out/"grooves-predeclared.json", dict(frame="bed: x = X_air + 78.8, y = 97.9874 - Z_air, z = Y_air - 12; print z = bed z - 42",
                                               gate=dict(width=[GROOVE_MIN, GROOVE_MAX], normal_depth_min=GROOVE_DEPTH, samples_le_mm=.5,
                                                         width_min_over_depth=[.02, .30], width_max_over_depth=[WMAX_FROM, .30],
                                                         spanwise_samples="every layer (0.12)", chordwise_samples="every 0.25 mm"),
                                               grooves=[{k: v for k, v in g.items() if not k.startswith("_")} for g in G], geo=geo))
    log(out, "coupon: slab %.2f mm3 -> grooved %.2f mm3 (bodies %d); %d grooves; core min %.3f"
        % (slab0.volume(), cpn.volume(), len(cpn.decompose()), len(G), min(cores)))
    res = {}
    for label, stl in (("coupon", out/"parts"/"coupon.stl"), ("filled", out/"parts"/"coupon-filled.stl")):
        r = slice_airframe_wing(out, stl, label)
        L = _layers(out/f"slice-wing-{label}")
        res[label] = dict(slice=r, grooves=measure_grooves(G, slab0, L))
    write(out/"coupon.json", res)
    for g in res["coupon"]["grooves"]:
        log(out, "COUPON %-14s %s w %.2f d %.2f: width %.3f..%.3f depth_min %.3f samples %d -> original %s, A1-9 %s"
            % (g["name"], g["kind"], g["w"], g["d"], g["width_min"], g["width_max"], g["depth_min"], g["samples"],
               "PASS" if g["pass_original"] == 1 else "FAIL(%.0f%%)" % (100*g["pass_original"]),
               "PASS" if g["pass_A1"] == 1 else "FAIL(%.0f%%)" % (100*g["pass_A1"])))
    for g in res["filled"]["grooves"]:
        log(out, "CONTROL filled %-14s width %.3f depth %.3f -> A1-9 %s" % (g["name"], g["width_min"], g["depth_min"],
                                                                            "PASS" if g["pass_A1"] == 1 else "FAIL"))
    return res


# ---------------------------------------------------------------- N3 step 4: wing W01 -> W02 -> W06 -> W04 -> W03
# The published P2 wing (sg01-wing/run9) is kept triangle for triangle at Y <= 20 (root, spar sockets, gear
# slot, sockets, notches). Outboard of Y = 20 the wing is re-lofted from r10_exterior.flying()/foil() with
# the ruled changes and stitched to the published mesh along its own Y = 20 section (no boolean at the seam).
import math
WOFF = np.array([78.80000305175781, 97.98742514848709, -12.0])     # layout["Wing-R"] offset, rotation (90, 0, 0)
W_SEAM, W_STEP, W_N = 20., .5, 144
W_K = [(40., 14.59), (55., 16.45), (70.67, 17.93), (85., 19.15)]   # W01 Z_bot targets; tip 20.90 at Y_span-0.29
W_TIP_ZBOT = 20.90
W_TE, W_TE_Y = .48, (40., 55.)  # W06: thickness term tte*s (half up, half down), full from Y55, smoothstep from Y40
W_CANOE = [(1.80, 1.50), (1.65, 1.40), (1.50, 1.25), (1.35, 1.10), (1.15, .95)]   # W04 (W, drop)
W_TIP_D = .55                   # W04 canoe tip diameter (>= 0.50) in both axes, hemispherical end
W_FENCE = [(130.30, 0.), (136.5, 3.80), (139.7, 3.80), (138.8, 0.), (139.3, -2.50), (136.8, -2.50)]  # A1-7 (X, Z-Zm)
W_GROOVE, W_CORE = (.40, .35), .75
W_SLAT = [(20.5, 37.8), (43.3, 68.0), (73.2, 96.0)]                 # 13-15 %c, broken at the pylons (critic S-3 map)
W_HINGE = (20.05, 98.2)                     # 74-76 %c; starts 0.05 off the Y20 seam (no coplanar cut at the stitch)
W_BREAKS = [32.5, 53.5, 71.5, 80.5, 88.8]
WING_V = {"w1": {}, "c-tip080": dict(tip_th=.80, grooves=False, canoes=False, fence=False),
          "c-te020": dict(te=.20, grooves=False), "c-groove": dict(hinge_fill=(60., 65.), trench=(43.3, 68.0)),
          "c-fence550": dict(fence_top=5.50, grooves=False),
          # one toolpath control wing (regions do not interact): thin TE 0.20, top blade +5.50, hinge filled Y60-65,
          # break Y53.5 filled, slat Y43.3-68.0 cut as a 0.70 trench; grooves on the w1 predeclared routes
          "c-paths": dict(te=.20, fence_top=5.50, hinge_fill=(60., 65.), skip=["break-53.5"], trench=(43.3, 68.0), routes="w1")}


def w_air(b):
    b = np.asarray(b, float)
    return np.c_[b[:, 0]-WOFF[0], b[:, 2]-WOFF[2], WOFF[1]-b[:, 1]]


def w_bed(a):
    a = np.asarray(a, float)
    return np.c_[a[:, 0]+WOFF[0], WOFF[1]-a[:, 2], a[:, 1]+WOFF[2]]


def w_foil(le, te, z, th, tte=0., n=W_N):
    """r10_exterior.foil() (sign +1) at n samples (X, Z). W06 adds tte*s to the thickness, half up and half
    down, so the trailing edge becomes a vertical face of height tte (two points)."""
    j = np.arange(n)
    a = TAU*j/n
    s = (1-np.cos(a))/2
    v = th*.5*np.sin(a)*(1-.55*s) + th*.06*np.sin(np.pi*s) + np.where(j < n//2, 1., -1.)*tte*s/2
    P = np.c_[le+(te-le)*s, z+v]
    k = n//2
    return np.r_[P[:k], [[te, z+tte/2], [te, z-tte/2]], P[k+1:]]


TAU = 2*math.pi


class WingN3:
    def __init__(self, v):
        self.v = dict(WING_V[v])
        TR = json.loads((Path(__file__).parent/"r10_sections.json").read_text())
        ou = json.loads((Path(__file__).parents[1]/"data/reference.json").read_text())["outer_wing_stations_model_mm"]["rows"]
        raw = WING_PUB.read_bytes()
        n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
        self.rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
        self.span = float(self.rec["v"][:, :, 2].max()) - WOFF[2]
        tip = self.span-.29
        wr = [[5, 48.69, 99.97, 13., 7.1], [10, 52.84, 101.31, 13.3, 6.6], [18, 59.48, 103.44, 13.4, 5.9],
              [28, 67.69, 106.13, 13.5, 5.6], [40, 77.48, 110.44, 13.95, 4.9],
              *[[y, l, r, 14.4+(y-55)*.075, 3.85-(y-55)*.054] for y, l, r in ou], [tip, 130.3, 139.9, 17.72, .80]]
        tg = {y: z for y, z, _ in TR["wing_lower"]}
        for row in wr:
            if row[0] in tg:
                row[3] = tg[row[0]]-w_foil(row[1], row[2], 0., row[4], 0., 72)[:, 1].min()
        self.wr = np.array(wr, float)
        self.zb_old_rows = np.array([r[3]+w_foil(r[1], r[2], 0., r[4], 0., 72)[:, 1].min() for r in wr])
        self.TR = TR
        self.tip = tip
        th = self.wr[:, 4].copy()
        th[-1] = self.v.get("tip_th", 3.85-(tip-55)*.054)            # A1-6: continuing linear taper 1.04 -> 0.914
        self.th_rows = th
        from scipy.interpolate import CubicHermiteSpline, CubicSpline
        ky = [k[0] for k in W_K]+[tip]
        S = CubicSpline(ky, [k[1] for k in W_K]+[W_TIP_ZBOT], bc_type="natural")
        i = int(np.searchsorted(self.wr[:, 0], W_SEAM))
        s0 = (self.zb_old_rows[i]-self.zb_old_rows[i-1])/(self.wr[i, 0]-self.wr[i-1, 0])
        H = CubicHermiteSpline([W_SEAM, 40.], [self.zb_old(W_SEAM), float(S(40.))], [s0, float(S(40., 1))])
        self.S, self.H, self.s0 = S, H, s0

    def zb_old(self, Y):
        return np.interp(Y, self.wr[:, 0], self.zb_old_rows)

    def zbot(self, Y):
        Y = np.asarray(Y, float)
        return np.where(Y < 40., self.H(Y), self.S(Y))

    def te(self, Y):
        t = np.clip((Y-W_TE_Y[0])/(W_TE_Y[1]-W_TE_Y[0]), 0., 1.)
        return max(.01, self.v.get("te", W_TE)*t*t*(3-2*t))

    def ring(self, Y):
        """new section at Y: (n+1, 2) X, Z and its parameters."""
        l, r = np.interp(Y, self.wr[:, 0], self.wr[:, 1]), np.interp(Y, self.wr[:, 0], self.wr[:, 2])
        th = np.interp(Y, self.wr[:, 0], self.th_rows)
        tte = self.te(Y)
        P = w_foil(l, r, 0., th, tte)
        z = float(self.zbot(Y))-P[:, 1].min()
        return P+[0., z], dict(l=float(l), r=float(r), th=float(th), tte=tte, z=z)

    def stations(self):
        ys = set(np.round(np.arange(W_SEAM+W_STEP, self.tip-.05, W_STEP), 6).tolist())
        ys |= {float(y) for y in self.wr[:, 0] if W_SEAM < y < self.tip}
        ys |= {self.span-.58}
        return sorted(ys)+[self.tip]

    # -- mesh
    def published(self):
        V, inv = np.unique(self.rec["v"].reshape(-1, 3), axis=0, return_inverse=True)
        return V.astype(np.float64), inv.reshape(-1, 3)

    def foil_wing(self):
        """the published mesh below bed z = Y20-12, stitched to the new loft out to the tip ring (closed)."""
        V, F = self.published()
        zc = W_SEAM+WOFF[2]
        s = np.sign(V[:, 2]-zc)
        S_ = s[F]
        keep = (S_ <= 0).all(1)
        cross = ~keep & ~(S_ >= 0).all(1)
        V = list(V)
        cache = {}

        def cut(i, j):
            key = (min(i, j), max(i, j))
            if key not in cache:
                a, b = V[key[0]], V[key[1]]
                p = a+(zc-a[2])/(b[2]-a[2])*(b-a)
                p[2] = zc
                cache[key] = len(V)
                V.append(p)
            return cache[key]
        out = [F[keep]]
        for f, sg in zip(F[cross], S_[cross]):
            poly = []
            for k in range(3):
                if sg[k] <= 0:
                    poly.append(f[k])
                if sg[k]*sg[(k+1) % 3] < 0:
                    poly.append(cut(f[k], f[(k+1) % 3]))
            out.append(np.array([[poly[0], poly[k], poly[k+1]] for k in range(1, len(poly)-1)]))
        F = np.vstack(out)
        V = np.array(V)
        # boundary loop of the kept part (directed half-edges without a twin)
        he = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
        hs = set(map(tuple, he))
        bnd = [e for e in map(tuple, he) if (e[1], e[0]) not in hs]
        nxt = dict(bnd)
        if len(nxt) != len(bnd):
            raise ValueError("non-simple seam loop")
        loop = [bnd[0][0]]
        while True:
            q = nxt[loop[-1]]
            if q == loop[0]:
                break
            loop.append(q)
        if len(loop) != len(bnd):
            raise ValueError(("seam has several loops", len(loop), len(bnd)))
        A = w_air(V[loop])[:, [0, 2]]
        k0 = int(np.argmin(A[:, 0]))
        loop = loop[k0:]+loop[:k0]
        A = w_air(V[loop])[:, [0, 2]]
        if A[1, 1] < A[-1, 1]:                     # walk LE -> upper first, like the foil rings
            loop = [loop[0]]+loop[1:][::-1]
        rings = []
        ys = self.stations()
        for y in ys:
            P, _ = self.ring(y)
            rings.append(w_bed(np.c_[P[:, 0], np.full(len(P), y), P[:, 1]]))
        n = len(rings[0])
        base = len(V)
        V = np.vstack([V]+rings)
        new = []

        def tpar(P):
            d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
            return d/d[-1]
        tl, tr = tpar(V[loop]), tpar(V[base:base+n])
        i = j = 0
        L, Rr = loop, list(range(base, base+n))
        M = len(L)
        while i < M or j < n:
            if j >= n or (i < M and tl[i+1] <= tr[j+1]):
                new.append((L[i], Rr[j % n], L[(i+1) % M]))
                i += 1
            else:
                new.append((L[i % M], Rr[j], Rr[(j+1) % n]))
                j += 1
        for k in range(len(rings)-1):
            a0, b0 = base+k*n, base+(k+1)*n
            for t in range(n):
                t1 = (t+1) % n
                new.append((a0+t, b0+t, a0+t1))
                new.append((a0+t1, b0+t, b0+t1))
        c = len(V)
        last = base+(len(rings)-1)*n
        V = np.vstack([V, V[last:last+n].mean(0)])
        for t in range(n):
            new.append((c, last+(t+1) % n, last+t))
        new = np.array(new)
        nh = set(map(tuple, np.r_[new[:, [0, 1]], new[:, [1, 2]], new[:, [2, 0]]]))
        if nh & hs:                                 # a shared directed edge: the new faces face inward, flip them
            new = new[:, ::-1]
        F = np.vstack([F, new])
        used = np.unique(F)
        remap = -np.ones(len(V), int)
        remap[used] = np.arange(len(used))
        V, F = V[used], remap[F]
        m = md.Manifold(md.Mesh64(np.ascontiguousarray(V), np.ascontiguousarray(F, dtype=np.uint64)))
        if m.status() != md.Error.NoError or len(m.decompose()) != 1:
            raise ValueError(("stitched wing", m.status(), len(m.decompose())))
        return m, dict(seam_loop=len(L), rings=len(rings), ring_points=n, stations=[ys[0], ys[-1]])

    def lower_z(self, y, x):
        P, q = self.ring(y)
        k = (len(P))//2
        lo = P[k:]                                  # TE lower -> LE (x decreasing)
        xx = min(q["r"]-.035, max(q["l"]+.035, x))
        return float(np.interp(xx, lo[::-1, 0], lo[::-1, 1]))

    def canoes(self):
        out, rows = [], []
        a = np.linspace(0, TAU, 32, endpoint=False)
        sched = [(0, .04), (.08, .51), (.22, .91), (.40, 1), (.57, .98), (.70, .80), (.84, .52), (.95, .23)]
        for rec, (W, D) in zip(self.TR["canoes"], W_CANOE):
            y = rec["y"]
            l, r = np.interp(y, self.wr[:, 0], self.wr[:, 1]), np.interp(y, self.wr[:, 0], self.wr[:, 2])
            start, end = r-.33*(r-l), rec["tip_x"]
            fm = W_TIP_D/min(W, 2*.59/.90*D)
            rho = W_TIP_D/2
            xc = end-rho
            uc = (xc-start)/(end-start)
            pts = [(u, max(f, fm) if u > .5 else f) for u, f in sched if u < uc-1e-6]+[(uc, fm)]
            pts = [(start+u*(end-start), f) for u, f in pts]
            pts += [(xc+rho*math.sin(math.radians(t)), fm*math.cos(math.radians(t))) for t in (30, 55, 75, 88)]
            rings = []
            for x, f in pts:
                base = self.lower_z(y, x)
                zc = base-.31/.90*D*f
                rings.append(np.c_[np.full(32, x), y+W/2*f*np.cos(a), zc+.59/.90*D*f*np.sin(a)])
            out.append(w_tube(rings))
            rows.append(dict(y=y, W=W, drop=D, start=start, end=end, te=float(r), tip_ring_x=xc, tip_frac=fm,
                             tip_d=[W*fm, 2*.59/.90*D*fm]))
        return out, rows

    def fence(self):
        P, q = self.ring(self.tip)
        zm = (P[:, 1].min()+P[:, 1].max())/2
        pts = [(x, zm+(dz if dz <= 0 else (self.v.get("fence_top", 3.80) if dz > 3 else dz))) for x, dz in W_FENCE]
        b = w_bed(np.c_[[p[0] for p in pts], np.zeros(len(pts)), [p[1] for p in pts]])[:, :2]
        if sh.Polygon(b).exterior.is_ccw is False:
            b = b[::-1]
        z0, z1 = self.span-.58+WOFF[2], self.span+WOFF[2]
        m = md.Manifold.extrude(md.CrossSection([b]), z1-z0).translate((0, 0, z0))
        return m, dict(Zm=zm, outline=pts, y=[self.span-.58, self.span], tip_section=dict(zmin=float(P[:, 1].min()), zmax=float(P[:, 1].max())))

    def groove_routes(self):
        """predeclared segments: route ends where the core under the groove would drop below 0.75."""
        w, d = W_GROOVE
        segs = []
        def core(y, f):
            P, q = self.ring(y)
            x = q["l"]+f*(q["r"]-q["l"])
            k = len(P)//2
            up, lo = P[:k+1], P[k+1:]
            return float(np.interp(x, up[:, 0], up[:, 1])-np.interp(x, lo[::-1, 0], lo[::-1, 1]))-d
        for name, f, routes in (("slat", .14, W_SLAT), ("hinge", .75, [W_HINGE])):
            for a, b in routes:
                ys = np.arange(a, b+1e-9, .25)
                ok = [core(y, f) >= W_CORE+.02 for y in ys]
                if not ok[0]:
                    continue
                bb = ys[np.argmin(ok)-1] if not all(ok) else b
                segs.append(dict(name=f"{name}-{a:g}", kind="span", f=f, Y=[a, float(bb)], declared_end=b,
                                 core_end=bool(bb < b), w=w, d=d))
        for y in W_BREAKS:
            P, q = self.ring(y)
            k = len(P)//2
            up, lo = P[:k+1], P[k+1:]
            x0 = q["l"]+.75*(q["r"]-q["l"])
            xs = np.arange(x0, q["r"], .05)
            t = np.interp(xs, up[:, 0], up[:, 1])-np.interp(xs, lo[::-1, 0], lo[::-1, 1])-d
            x1 = float(xs[np.argmin(t >= W_CORE+.02)-1]) if not (t >= W_CORE+.02).all() else float(xs[-1])
            segs.append(dict(name=f"break-{y:g}", kind="chord", Y=y, x=[float(x0), x1], w=w, d=d))
        return segs

    def groove_cutter(self, g, fill=None, width=None):
        w, d = width or g["w"], g["d"]
        if g["kind"] == "span":
            ys = [y for y in self.stations() if g["Y"][0] < y < g["Y"][1]]
            ys = [g["Y"][0]]+ys+[g["Y"][1]]
            rings = []
            for y in ys:
                P, q = self.ring(y)
                k = len(P)//2
                up = P[:k+1]
                xc = lambda yy: np.interp(yy, self.wr[:, 0], self.wr[:, 1])+g["f"]*(np.interp(yy, self.wr[:, 0], self.wr[:, 2])-np.interp(yy, self.wr[:, 0], self.wr[:, 1]))
                x = float(xc(y))
                sl = (xc(y+.05)-xc(y-.05))/.1
                hw = w/2*math.sqrt(1+sl*sl)
                xs = np.linspace(x-hw, x+hw, 9)
                zs = np.interp(xs, up[:, 0], up[:, 1])
                z0, za, zb = (np.interp([x, x-.2, x+.2], up[:, 0], up[:, 1]))
                tng = np.array([.4, zb-za]); tng /= np.linalg.norm(tng)
                nrm = np.array([tng[1], -tng[0]])
                nrm = nrm if nrm[1] < 0 else -nrm              # inward (down)
                outer = np.c_[xs, zs]-.40*nrm
                floor = np.c_[xs, zs]+d*nrm
                sec = np.vstack([outer, floor[::-1]])
                rings.append(np.c_[sec[:, 0], np.full(len(sec), y), sec[:, 1]])
            cut = w_tube(rings, apex=False)
        else:
            rings = []
            for y in (g["Y"]-w/2, g["Y"]+w/2):
                P, q = self.ring(y)
                k = len(P)//2
                up = P[:k+1]
                xs = np.arange(g["x"][0], g["x"][1]+1e-9, .1)
                zs = np.interp(xs, up[:, 0], up[:, 1])
                dz = np.gradient(zs, xs)
                nrm = np.c_[dz, -np.ones_like(dz)]/np.sqrt(1+dz*dz)[:, None]    # inward (down)
                outer = np.c_[xs, zs]-.40*nrm
                floor = np.c_[xs, zs]+d*nrm
                sec = np.vstack([outer, floor[::-1]])
                rings.append(np.c_[sec[:, 0], np.full(len(sec), y), sec[:, 1]])
            cut = w_tube(rings, apex=False)
        if fill:
            cut = cut - box((-1e3, -1e3, fill[0]+WOFF[2]), (1e3, 1e3, fill[1]+WOFF[2]))
        return cut

    def build(self, out):
        out.mkdir(parents=True, exist_ok=False)
        log(out, "N3 wing variant %s %s" % (out.name, self.v))
        foil, info = self.foil_wing()
        parts = [foil]
        rows = dict(variant=self.v, stitch=info, span=self.span, tip=self.tip)
        if self.v.get("canoes", True):
            can, rows["canoes"] = self.canoes()
            parts += can
        if self.v.get("fence", True):
            fen, rows["fence"] = self.fence()
            parts.append(fen)
        wing = clean(union(parts))
        ungrooved = wing
        segs = self.groove_routes() if "routes" not in self.v else read(self.routes)["segments"]
        rows["grooves"] = segs
        write(out/"grooves-predeclared.json", dict(frame="aircraft (X, Y, Z); bed = (X+78.8, 97.9874-Z, Y-12)",
                                                   gate=dict(width=[GROOVE_MIN, GROOVE_MAX], normal_depth_min=GROOVE_DEPTH, samples_le_mm=.5),
                                                   breaks=dict(pylons=[[37.8, 43.3], [68.0, 73.2]], core_lt_0_75="route ends"),
                                                   segments=segs, variant=self.v))
        if self.v.get("grooves", True):
            cuts = []
            for g in segs:
                if g["name"] in self.v.get("skip", []):
                    continue
                fill = self.v.get("hinge_fill") if g["name"].startswith("hinge") else None
                width = .70 if (self.v.get("trench") and g["kind"] == "span" and g["Y"][0] == self.v["trench"][0]) else None
                cuts.append(self.groove_cutter(g, fill, width))
            wing = clean(wing-union(cuts))
        wing, ramps = canoe_ramps(wing, RAMP_D)
        rows["canoe_ramps"] = [{k: v for k, v in r_.items()} for r_ in ramps]
        rows["bodies"] = len(wing.decompose())
        rows["volume_mm3"] = wing.volume()
        (out/"parts").mkdir()
        _stl(out/"parts"/"Wing-R-3-n3.stl", wing)
        save_mesh(out/"parts"/"foil.npz", foil)
        save_mesh(out/"parts"/"ungrooved.npz", ungrooved)
        write(out/"parts.json", rows)
        log(out, "built: stitch %s; bodies %d; volume %.2f (published %.2f); ramps %s" % (
            info, rows["bodies"], wing.volume(), solid(WING_PUB).volume(),
            [(r_["layer"], round(r_["area_mm2"], 3), round(r_["ramp_added_mm3"], 3)) for r_ in ramps]))
        return wing, foil, ungrooved, rows


def w_tube(rings, apex=True):
    """closed loft through air-frame rings (list of (n, 3)), fan caps at both ends, in the bed frame."""
    n = len(rings[0])
    V = np.vstack(rings)
    F = []
    for k in range(len(rings)-1):
        a0, b0 = k*n, (k+1)*n
        for t in range(n):
            t1 = (t+1) % n
            F += [(a0+t, b0+t, a0+t1), (a0+t1, b0+t, b0+t1)]
    c0, c1 = len(V), len(V)+1
    V = np.vstack([V, rings[0].mean(0), rings[-1].mean(0)])
    last = (len(rings)-1)*n
    for t in range(n):
        F += [(c0, t, (t+1) % n), (c1, last+(t+1) % n, last+t)]
    F = np.array(F)
    Vb = w_bed(V)
    tri = Vb[F]
    vol = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()/6
    if vol < 0:
        F = F[:, ::-1]
    m = md.Manifold(md.Mesh64(np.ascontiguousarray(Vb), np.ascontiguousarray(F, dtype=np.uint64)))
    if m.status() != md.Error.NoError:
        raise ValueError(("loft", m.status()))
    return m


FROZEN_WING = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-R1012a-12735012/issue1/airframe/Wing-R-3.stl")
W_BED2AIR = np.array([[1., 0, 0, -WOFF[0]], [0, 0, 1, -WOFF[2]], [0, -1, 0, WOFF[1]]])
W_AIR2BED = np.array([[1., 0, 0, WOFF[0]], [0, 0, -1, WOFF[1]], [0, 1, 0, WOFF[2]]])


def w_sec(m, Y):
    """section of a bed-frame wing at aircraft Y, as a shapely polygon in aircraft (X, Z)."""
    ps = []
    for p in m.slice(Y+WOFF[2]).to_polygons():
        ps.append(sh.Polygon(np.c_[p[:, 0]-WOFF[0], WOFF[1]-p[:, 1]]).buffer(0))
    return sh.union_all(ps) if ps else sh.Polygon()


def w_secx(m, X):
    """section at aircraft X, as a shapely polygon in aircraft (Y, Z)."""
    T = np.array([[0., 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])        # (bx, by, bz) -> (by, bz, bx)
    ps = [sh.Polygon(np.c_[p[:, 1]-WOFF[2], WOFF[1]-p[:, 0]]).buffer(0) for p in m.transform(T).slice(X+WOFF[0]).to_polygons()]
    return sh.union_all(ps) if ps else sh.Polygon()


def w_vline(P, x, lo=-1e3, hi=1e3):
    g = sh.LineString([(x, lo), (x, hi)]).intersection(P)
    return [tuple(np.asarray(s.coords)[:, 1]) for s in getattr(g, "geoms", [g]) if not s.is_empty]


def w_foil_z(m, W, Y):
    """foil Z_bot / Z_top / Z_mid over the front 60 % chord (canoes and the slat groove do not reach Z extremes there)."""
    l, r = float(np.interp(Y, W.wr[:, 0], W.wr[:, 1])), float(np.interp(Y, W.wr[:, 0], W.wr[:, 2]))
    P = w_sec(m, Y) & sh.box(l-1, -1e3, l+.6*(r-l), 1e3)
    b = P.bounds
    return dict(Y=float(Y), zbot=b[1], ztop=b[3], zmid=(b[1]+b[3])/2, le=b[0])


def w_profile(m, W, ys, foil=None, tip_from=109.):
    rows = []
    for y in ys:
        rows.append(w_foil_z(foil if (foil is not None and y > tip_from) else m, W, y))
    return rows


def w_dihedral(rows, key, y0=40.):
    Y = np.array([r["Y"] for r in rows]); Z = np.array([r[key] for r in rows])
    k = Y >= y0-1e-9
    d = np.degrees(np.arctan(np.diff(Z[k])/np.diff(Y[k])))
    return d, Y[k][:-1]


def w_tri_set(path, below):
    raw = Path(path).read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    v = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"]
    return v


def w_byte_gate(new_v, pub_v, zc=W_SEAM+WOFF[2]):
    def key(t):
        k = [tuple(t[i]) for i in range(3)]
        j = k.index(min(k))
        return tuple(k[j:]+k[:j])
    pub = {key(t) for t in pub_v if (t[:, 2] < zc).all()}
    new = {key(t) for t in new_v if (t[:, 2] < zc).all()}
    pv = {tuple(p) for p in pub_v.reshape(-1, 3)}
    nv = {tuple(p) for p in new_v.reshape(-1, 3) if p[2] < zc}
    return dict(published_below=len(pub), new_below=len(new), missing=len(pub-new), extra=len(new-pub),
                new_vertices_below=len(nv-pv), ok=(pub == new and not (nv-pv)))


def n3_wing_cad_gates(out):
    """W01/W02/W06/W04/W03 CAD gates and the byte gate on out/run (w1), each with its control."""
    res = {}
    W = WingN3("w1")
    new = solid(out/"parts/Wing-R-3-n3.stl")
    foil = array_mesh(out/"parts/foil.npz")
    pub = solid(WING_PUB)
    # --- byte gate (Y <= 20) and its control
    nv, pv = w_tri_set(out/"parts/Wing-R-3-n3.stl", 0), W.rec["v"]
    g = w_byte_gate(nv, pv)
    nv2 = nv.copy()
    k = int(np.flatnonzero((nv2[:, :, 2] < 7.).all(1))[100])
    nv2[k, 0, 0] += 1e-3
    c = w_byte_gate(nv2, pv)
    res["byte"] = dict(gate=g, control_moved_vertex=c)
    log(out, "GATE W01-bytes Y<=20: published tris %d, new tris %d, missing %d, extra %d, new verts below %d -> %s"
        % (g["published_below"], g["new_below"], g["missing"], g["extra"], g["new_vertices_below"], "PASS" if g["ok"] else "FAIL"))
    log(out, "CONTROL W01-bytes one Y<20 vertex moved 1e-3: missing %d, extra %d, new verts below %d -> %s"
        % (c["missing"], c["extra"], c["new_vertices_below"], "NEGATIVE CONTROL OK" if not c["ok"] else "CONTROL PASSED (BAD)"))
    # --- gear cutters re-applied remove nothing; control: the same cutters on the frozen ungeared wing
    P9 = R/"sg01-wing/run9/parts"
    cut = union([array_mesh(P9/f"{k}-WR.npz") for k in ("slot", "sockets", "notches")]).transform(W_AIR2BED)
    rem = new.volume()-(new-cut).volume()
    fro = solid(FROZEN_WING)
    remc = fro.volume()-(fro-cut).volume()
    res["gear_cutters"] = dict(removed_new_mm3=rem, removed_frozen_control_mm3=remc)
    log(out, "GATE gear-cutters re-applied to the N3 wing remove %.4f mm3 (<= 0.001) -> %s" % (rem, "PASS" if abs(rem) <= 1e-3 else "FAIL"))
    log(out, "CONTROL gear-cutters on the frozen ungeared Wing-R-3 remove %.3f mm3 (> 0.1) -> %s" % (remc, "NEGATIVE CONTROL OK" if remc > .1 else "CONTROL PASSED (BAD)"))
    # --- W01 stations, dihedral bands, dZ_top >= 0
    TIPM = W.tip-1e-3                                   # the tip ring is the loft's end cap plane: measure 0.001 inboard
    st = [40., 55., 70.67, 85., TIPM]
    ys = np.unique(np.r_[np.arange(20., W.tip-.01, .5), st])
    ysp = ys[ys < W.span-.60]                           # published wing: stop at its fence (no foil-only mesh)
    tgt = [z for _, z in W_K]+[W_TIP_ZBOT]
    foilm = foil
    def w01(m, foilx, label, Wx, yy=ys):
        rows = w_profile(m, Wx, yy, foilx)
        zs = {r["Y"]: r for r in rows}
        dst = [(y, zs[y]["zbot"], zs[y]["zbot"]-t) for y, t in zip(st, tgt) if y in zs]
        db, _ = w_dihedral(rows, "zbot"); dm, _ = w_dihedral(rows, "zmid")
        dzt = np.diff([r["ztop"] for r in rows if r["Y"] >= 20.])
        yy = np.asarray(yy)
        ok = dict(stations=all(abs(d) <= .20 for _, _, d in dst), zbot_band=bool(db.min() >= 3.5 and db.max() <= 9.),
                  zmid_band=bool(dm.min() >= 2.5 and dm.max() <= 7.5), ztop_mono=bool(dzt.min() >= 0.))
        r_ = dict(stations=dst, zbot_dihedral=[float(db.min()), float(db.max())], zmid_dihedral=[float(dm.min()), float(dm.max())],
                  dztop_min=float(dzt.min()), dztop_min_at=float(yy[np.argmin(dzt)]), tip=rows[-1], ok=ok, all_ok=all(ok.values()), profile=rows)
        log(out, "%s W01 %s: Z_bot stations dZ %s; Z_bot dihedral %.2f..%.2f (3.5-9.0); Z_mid dihedral %.2f..%.2f (2.5-7.5); "
            "min dZ_top/0.5 %.4f at Y%.1f (>= 0); tip Z_mid %.3f Z_top %.3f -> %s" % (
                "GATE" if label == "new" else "CONTROL", label, [round(d, 3) for _, _, d in dst], db.min(), db.max(), dm.min(), dm.max(),
                dzt.min(), yy[np.argmin(dzt)], rows[-1]["zmid"], rows[-1]["ztop"],
                ("PASS" if r_["all_ok"] else "FAIL") if label == "new" else ("NEGATIVE CONTROL OK" if not r_["all_ok"] else "CONTROL PASSED (BAD)")))
        return r_
    res["W01"] = w01(new, foilm, "new", W)
    ys_pub = ys
    res["W01_control_published"] = w01(pub, None, "published (to Y%.2f, its fence root)" % ysp[-1], W, ysp)
    Wt = WingN3("c-tip080")
    res["W01_control_tip080"] = w01(Wt.foil_wing()[0], None, "tip-th-0.80", Wt)
    # --- W02 fence (CAD)
    def fence_cad(m, Wx, zm, label):
        P = w_sec(m, Wx.span-.15)
        b = P.bounds
        up, dn = b[3]-zm, zm-b[1]
        r_ = dict(le=b[0], te=b[2], top=b[3], bottom=b[1], up=up, down=dn, ratio=up/dn, zm=zm)
        ok = abs(up-3.80) <= .15 and abs(dn-2.50) <= .15 and 1.4 <= up/dn <= 1.6 and abs(b[0]-130.30) <= .05
        r_["ok"] = ok
        log(out, "%s W02 fence %s: LE X %.3f (130.30 +-0.05), up %.3f (3.80 +-0.15), down %.3f (2.50 +-0.15), ratio %.3f (1.4-1.6) about Zm %.3f -> %s" % (
            "GATE" if label == "new" else "CONTROL", label, b[0], up, dn, up/dn, zm,
            ("PASS" if ok else "FAIL") if label == "new" else ("NEGATIVE CONTROL OK" if not ok else "CONTROL PASSED (BAD)")))
        return r_
    zm_new = res["W01"]["tip"]["zmid"]
    res["W02"] = fence_cad(new, W, zm_new, "new")
    Pp = w_sec(pub, W.span-.58-.05).bounds
    res["W02_control_published"] = fence_cad(pub, W, (Pp[1]+Pp[3])/2, "published")
    # --- W06 TE (CAD)
    cy = [(c["y"]-c["W"]/2-.1, c["y"]+c["W"]/2+.1) for c in read(out/"parts.json")["canoes"]]
    def te_cad(m, Wx, label):
        rows = []
        for y in np.arange(55., Wx.span-.6, 1.):
            if any(a <= y <= b for a, b in cy):
                continue
            r = float(np.interp(y, Wx.wr[:, 0], Wx.wr[:, 2]))
            P = w_sec(m, y)
            tex = P.bounds[2]
            seg = w_vline(P, tex-.001)
            t = max(s[-1] for s in seg)-min(s[0] for s in seg) if seg else 0.
            rows.append(dict(Y=float(y), te_x=tex, te_x_err=tex-r, t=abs(t)))
        t = [abs(r_["t"]) for r_ in rows]; e = [abs(r_["te_x_err"]) for r_ in rows]
        ok = min(t) >= .45 and max(t) <= .50 and max(e) <= .05
        log(out, "%s W06 TE %s: %d sections Y55-%.1f, TE thickness %.3f..%.3f (0.45-0.50), |TE X - plan| max %.4f (<= 0.05) -> %s" % (
            "GATE" if label == "new" else "CONTROL", label, len(rows), rows[-1]["Y"], min(t), max(t), max(e),
            ("PASS" if ok else "FAIL") if label == "new" else ("NEGATIVE CONTROL OK" if not ok else "CONTROL PASSED (BAD)")))
        return dict(rows=rows, t=[min(t), max(t)], te_x_err_max=max(e), ok=ok)
    res["W06"] = te_cad(new, W, "new")
    res["W06_control_published"] = te_cad(pub, W, "published")
    Wc = WingN3("c-te020")
    res["W06_control_te020"] = te_cad(Wc.foil_wing()[0], Wc, "te-0.20")
    # --- W04 canoes (CAD)
    rows = []
    ung = array_mesh(out/"parts/ungrooved.npz")         # canoes before the 0.30 start ramps and the grooves
    for c, (Wd, D) in zip(read(out/"parts.json")["canoes"], W_CANOE):
        x = c["start"]+.4*(c["end"]-c["start"])
        box_ = sh.box(c["y"]-1.5, -1e3, c["y"]+1.5, 1e3)
        P = (w_secx(ung, x) - w_secx(foil, x)) & box_
        base = W.lower_z(c["y"], x)
        bb = max(sh.get_parts(P), key=lambda q: q.area).bounds
        Pt = w_secx(new, c["tip_ring_x"]) & sh.box(c["y"]-1.5, -1e3, c["y"]+1.5, 1e3)
        tb = Pt.bounds
        rows.append(dict(y=c["y"], W=bb[2]-bb[0], drop=base-bb[1], tip_dY=tb[2]-tb[0], tip_dZ=tb[3]-tb[1], x=x, tip_x=c["tip_ring_x"]))
    ok = all(abs(r_["W"]-Wd) <= .10 and abs(r_["drop"]-D) <= .10 and min(r_["tip_dY"], r_["tip_dZ"]) >= .50 for r_, (Wd, D) in zip(rows, W_CANOE))
    res["W04"] = dict(rows=rows, ok=ok)
    log(out, "GATE W04 canoes (W, drop, tip dY x dZ): %s vs %s (+-0.10, tips >= 0.50) -> %s" % (
        [(round(r_["W"], 3), round(r_["drop"], 3), round(r_["tip_dY"], 3), round(r_["tip_dZ"], 3)) for r_ in rows], W_CANOE, "PASS" if ok else "FAIL"))
    # --- W03 core under every groove (CAD)
    segs = read(out/"grooves-predeclared.json")["segments"]
    core = []
    for g in segs:
        if g["kind"] == "span":
            for y in np.arange(g["Y"][0]+.05, g["Y"][1], .5):
                l, r = float(np.interp(y, W.wr[:, 0], W.wr[:, 1])), float(np.interp(y, W.wr[:, 0], W.wr[:, 2]))
                seg = w_vline(w_sec(new, y), l+g["f"]*(r-l))
                core.append((g["name"], float(y), min(abs(s[-1]-s[0]) for s in seg) if len(seg) == 1 else max(abs(s[-1]-s[0]) for s in seg)))
        else:
            P = w_sec(new, g["Y"])
            for x in np.arange(g["x"][0], g["x"][1]+1e-9, .25):
                seg = w_vline(P, x)
                core.append((g["name"], float(x), max(abs(s[-1]-s[0]) for s in seg)))
    cmin = min(core, key=lambda t: t[2])
    res["W03_core"] = dict(min=cmin, n=len(core))
    log(out, "GATE W03 core under every groove: min %.3f at %s (%d samples; >= 0.75) -> %s" % (cmin[2], cmin[:2], len(core), "PASS" if cmin[2] >= .75 else "FAIL"))
    nb = len(new.decompose())
    log(out, "GATE wing one body: %d -> %s" % (nb, "PASS" if nb == 1 else "FAIL"))
    res["bodies"] = nb
    write(out/"cad-gates.json", json.loads(json.dumps(res, default=lambda a: a.tolist() if hasattr(a, "tolist") else str(a)).replace("NaN", "null")))
    return res


def w_overlap_w(a, b):
    """width of the shared region (>= 2r where the intersection still holds a disc of radius r)."""
    i = a.intersection(b)
    if i.is_empty or i.area < 1e-9:
        return 0., 0.
    lo, hi = 0., .5
    for _ in range(14):
        mid = (lo+hi)/2
        if i.buffer(-mid/2).is_empty:
            hi = mid
        else:
            lo = mid
    return lo, i.area


def w_paths(out, dst, W, canoes, label, fence_ref=None):
    """A1-7 fence, A1-8 TE, W04 canoe tips from one wing slice (deposits in the bed/mesh frame)."""
    Ls = _layers(dst)
    for L in Ls:
        L["Y"] = (L["zb"]+L["zt"])/2-WOFF[2]
    res = {}
    # A1-8 TE
    excl = [(c["y"]-c["W"]/2-.45, c["y"]+c["W"]/2+.1) for c in canoes]
    fence0 = W.span-.58
    rows = []
    for L in Ls:
        Y = L["Y"]
        if Y < 55. or Y >= fence0-.12 or any(a <= Y <= b for a, b in excl):
            continue
        teb = float(np.interp(Y, W.wr[:, 0], W.wr[:, 2]))+WOFF[0]
        parts = list(sh.get_parts(L["F"]))
        if not parts:
            rows.append(dict(Y=Y, reach=9., sec=0.)); continue
        F = max(parts, key=lambda q: q.area)
        reach = teb-F.bounds[2]
        g = sh.LineString([(teb-.10, -1e3), (teb-.10, 1e3)]).intersection(F)
        secl = g.length
        rows.append(dict(Y=round(Y, 3), reach=float(reach), sec=float(secl), ok=bool(reach <= .10 and secl >= .45)))
    frac = float(np.mean([r_["ok"] for r_ in rows]))
    res["W06"] = dict(layers=len(rows), pass_fraction=frac, reach_max=max(r_["reach"] for r_ in rows),
                      sec_min=min(r_["sec"] for r_ in rows), worst=sorted(rows, key=lambda r_: r_["sec"])[:5], ok=frac >= .95)
    # A1-7 fence (layers from the slab root to the span)
    fl = [i for i, L in enumerate(Ls) if L["zt"] > fence0+WOFF[2]+1e-3]
    i0 = fl[0]
    F0, Fp = Ls[i0]["F"], Ls[i0-1]["F"]
    d = F0.difference(Fp)
    pts = [c for g in sh.get_parts(d) for c in np.asarray(g.exterior.coords)] if not d.is_empty else []
    reach = max((sh.Point(c).distance(Fp) for c in pts), default=0.)
    per, conn = [], []
    for i in fl:
        cad = w_cad_sec(W, (Ls[i]["zb"]+Ls[i]["zt"])/2) if fence_ref is None else fence_ref((Ls[i]["zb"]+Ls[i]["zt"])/2)
        filled = sh.union_all([sh.Polygon(g.exterior) for g in sh.get_parts(Ls[i]["F"])])
        per.append(float(cad.intersection(filled).area/cad.area) if cad.area else 1.)
        for q in sh.get_parts(Ls[i]["F"]):
            w_, a_ = w_overlap_w(q, Ls[i-1]["F"])
            conn.append(dict(layer=i+1, Y=round(Ls[i]["Y"], 3), area=float(q.area), overlap_w=w_, overlap_area=a_))
    nlay = len([i for i in fl if Ls[i]["zb"] < W.span+WOFF[2]-1e-3])
    res["W02"] = dict(first_layer=i0+1, reach=float(reach), perimeter_cover_min=min(per), connect_min=min(c["overlap_w"] for c in conn),
                      pieces=len(conn), layers=nlay, deposited_thickness_Y=float(sum(Ls[i]["h"] for i in fl)), conn=conn)
    # W04 canoe tips, deposited
    tips = []
    for c in canoes:
        xb = c["tip_ring_x"]+WOFF[0]
        dz, ny = 0., 0.
        for L in Ls:
            if abs(L["Y"]-c["y"]) > .6:
                continue
            g = sh.LineString([(xb, 0), (xb, 200)]).intersection(L["F"])
            segs = [np.asarray(s.coords)[:, 1] for s in getattr(g, "geoms", [g]) if not s.is_empty]
            segs = [s_ for s_ in segs if s_.max() > WOFF[1]-c.get("zc_tip", 1e3)-2.]
            if segs:
                dz = max(dz, max(s_.max()-s_.min() for s_ in segs))
                ny += L["h"]
        tips.append(dict(y=c["y"], tip_x=c["tip_ring_x"], dZ=float(dz), dY=float(ny)))
    res["W04_tips"] = tips
    return res, Ls


def w_cad_sec(W, zb):
    return sh.union_all([sh.Polygon(p).buffer(0) for p in W._mesh.slice(zb).to_polygons()])


def w03_tools(segs, W):
    """W03 groove list (bed frame of the single-wing slice) and the junction rule (shared by the single-wing and packed gates)."""
    def G_of(segs, skip=()):
        G = []
        for g in segs:
            if g["kind"] == "span":
                def xc(zm, f=g["f"]):
                    y = zm-WOFF[2]
                    l = lambda yy: np.interp(yy, W.wr[:, 0], W.wr[:, 1]); r = lambda yy: np.interp(yy, W.wr[:, 0], W.wr[:, 2])
                    x = lambda yy: l(yy)+f*(r(yy)-l(yy))
                    return float(x(y))+WOFF[0], float((x(y+.05)-x(y-.05))/.1)
                G.append(dict(name=g["name"], kind="span", w=g["w"], d=g["d"], f=g["f"], z=[g["Y"][0]+WOFF[2], g["Y"][1]+WOFF[2]], _xc=xc))
            else:
                G.append(dict(name=g["name"], kind="chord", w=g["w"], d=g["d"], zc=g["Y"]+WOFF[2], x=[g["x"][0]+WOFF[0], g["x"][1]+WOFF[0]]))
        return G
    Gd = G_of(segs)
    depths_ = np.arange(.02, .3001, .02)
    def junctions(gr, shift=0., G=None):
        """declared T-junctions (a break groove meeting the hinge groove). C02 (N3-final challenger): only the intersecting
        route's own branch contribution is exempt. Span (hinge) samples count as junction samples only inside the
        break's own band |z - zc| <= w_b/2; there the free segment is clipped at the hinge's nominal edge on the
        branch side only, and the width read from the opposite (non-branch) flank to that edge must stay <= 0.50
        at depths >= 0.15 (both flanks are branch only where the break crosses). Break (chord) samples within
        (w_h + w_b)/2 of the hinge centre: at each depth the free z-run is clipped only where it lies inside the
        hinge-branch envelope projected at that sample (outside the break's own band); the remaining own width
        through the break centre must stay <= 0.50 at depths >= 0.15. Width >= 0.30 and
        depth >= 0.30 hold for every sample. shift moves the declared junctions (control)."""
        G = Gd if G is None else G
        spans = [g for g in Gd if g["kind"] == "span"]; chords = [g for g in Gd if g["kind"] == "chord"]
        dsel = depths_ >= WMAX_FROM - 1e-9
        for g, row in zip(G, gr):
            ok, nj, own_max = [], 0, 0.
            for smp in row["all"]:
                upper = smp["width_max"] <= GROOVE_MAX+1e-9
                if g["kind"] == "span":
                    xc = g["_xc"](smp["z"])[0]
                    js = [c for c in chords if abs(smp["z"]-c["zc"]-shift) <= c["w"]/2 and c["x"][0]-g["w"]/2 <= xc <= c["x"][1]+g["w"]/2]
                    j = bool(js)
                    if j:
                        hw = g["w"]/2/smp["cphi"]
                        cross = any(c["x"][0] < xc-g["w"]/2 and c["x"][1] > xc+g["w"]/2 for c in js)
                        aft = any((c["x"][0]+c["x"][1])/2 > xc for c in js); fwd = any((c["x"][0]+c["x"][1])/2 < xc for c in js)
                        own = []
                        for (ua, ub), on in zip(smp["u_by_depth"], dsel):
                            if not on or cross:
                                continue
                            ub = min(ub, hw) if aft else ub; ua = max(ua, -hw) if fwd else ua
                            own.append(max(ub-ua, 0.)*smp["cphi"])
                        smp["width_own"] = max(own, default=0.)
                        own_max = max(own_max, smp["width_own"])
                        upper = cross or smp["width_own"] <= GROOVE_MAX+1e-9
                else:
                    js = [sp for sp in spans if sp["z"][0] <= g["zc"] <= sp["z"][1] and abs(smp["x"]-sp["_xc"](g["zc"])[0]-shift) <= (sp["w"]+g["w"])/2]
                    j = bool(js)
                    if j:
                        # C02 chord side (challenger re-check): at each depth, clip only the part of the break's free z-run
                        # that lies inside the hinge-branch envelope projected at this sample, i.e. the z where the
                        # hinge's nominal band (xc(z) +- w_h/2 normal) covers the sample x, outside the break's own
                        # nominal band; the own width (the remaining piece through the break centre) must stay <= 0.50.
                        own = []
                        for (a_, b_), on in zip(smp["z_by_depth"], dsel):
                            if not on:
                                continue
                            st = .002
                            zz = np.arange(a_, b_+1e-9, st)
                            if len(zz) < 2:
                                own.append(0.); continue
                            inE = np.zeros(len(zz), bool)
                            for sp in js:
                                xd = np.array([sp["_xc"](z_) for z_ in zz])
                                inE |= (np.abs(smp["x"]-xd[:, 0]-shift) <= sp["w"]/2*np.sqrt(1+xd[:, 1]**2)) & (zz >= sp["z"][0]) & (zz <= sp["z"][1])
                            keep = ~(inE & (np.abs(zz-g["zc"]) > g["w"]/2))
                            i0 = int(np.argmin(np.abs(zz-g["zc"])))
                            lo_, hi_ = i0, i0
                            while lo_ > 0 and keep[lo_-1]: lo_ -= 1
                            while hi_ < len(zz)-1 and keep[hi_+1]: hi_ += 1
                            # conservative ends: the run end itself, or one grid step into the clipped part
                            top = b_ if hi_ == len(zz)-1 else zz[hi_]+st
                            bot = a_ if lo_ == 0 else zz[lo_]-st
                            own.append(float(top-bot) if keep[i0] else 0.)
                        smp["width_own"] = max(own, default=0.)
                        own_max = max(own_max, smp["width_own"])
                        upper = smp["width_own"] <= GROOVE_MAX+1e-9
                nj += j
                ok.append(smp["width_min"] >= GROOVE_MIN-1e-9 and upper and smp["depth_free_centre"] >= GROOVE_DEPTH-1e-9)
            row["junction_samples"] = nj
            row["junction_own_width_max"] = own_max
            row["pass_A1_junction"] = float(np.mean(ok)) if ok else 1.
            row["junction_worst"] = [smp for smp, o in zip(row["all"], ok) if not o][:3]
        return gr
    return Gd, junctions, depths_


def n3_wing_paths(out, ctrl):
    """slice the w1 wing (out) and the toolpath control wing (ctrl), then the A1-7/A1-8/A1-9/W04 path gates."""
    W = WingN3("w1")
    W._mesh = solid(out/"parts/Wing-R-3-n3.stl")
    canoes = read(out/"parts.json")["canoes"]
    res = {}
    if not (out/"slice-wing-n3.json").exists():
        slice_airframe_wing(out, out/"parts/Wing-R-3-n3.stl", "n3")
    s = read(out/"slice-wing-n3.json")
    res["slice"] = {k: s[k] for k in ("cost", "isolated_starts", "isolated", "components", "ok")}
    log(out, "GATE wing strict deposits: components %s, isolated starts %d -> %s" % (s["components"], s["isolated_starts"], "PASS" if s["ok"] else "FAIL"))
    neg = read(R/"sg01-wing/run9/slice-wing-NEG-run7.json")
    log(out, "CONTROL W04 run7 wing with no canoe ramp (same deposit gate): isolated %d %s -> %s" % (
        neg["isolated_starts"], neg["isolated"], "NEGATIVE CONTROL OK" if neg["isolated_starts"] > 0 else "CONTROL PASSED (BAD)"))
    pubc = read(R/"sg01-wing/run9/slice-wing-run8.json")["cost"]
    res["cost"] = dict(new=s["cost"], published=pubc, d_s=s["cost"]["seconds"]-pubc["seconds"], d_g=s["cost"]["grams"]-pubc["grams"])
    d_s, d_g = 2*res["cost"]["d_s"], 2*res["cost"]["d_g"]
    log(out, "GATE P2 cost (2 wings = 2 x single-wing delta): %+d s (%+.1f min), %+.2f g (caps +900 s, +1.0 g; 0 colour changes, transitions %d) -> %s" % (
        d_s, d_s/60, d_g, s["cost"]["transitions"], "PASS" if d_s <= 900 and d_g <= 1.0 and s["cost"]["transitions"] == 0 else "FAIL"))
    new, Ls = w_paths(out, out/"slice-wing-n3", W, canoes, "n3")
    # published wing (TE control, fence reach reference)
    Wp = WingN3("w1"); Wp._mesh = solid(WING_PUB)
    pub, _ = w_paths(out, R/"sg01-wing/run9/slice-wing-run8", Wp, canoes, "published")
    # control wing
    Wc = WingN3("c-paths"); Wc._mesh = solid(ctrl/"parts/Wing-R-3-n3.stl")
    if not (ctrl/"slice-wing-c-paths.json").exists():
        slice_airframe_wing(ctrl, ctrl/"parts/Wing-R-3-n3.stl", "c-paths")
    cp, Lc = w_paths(ctrl, ctrl/"slice-wing-c-paths", Wc, canoes, "c-paths")
    res.update(new=new, published=pub, control=cp)
    f = lambda r_, lab, gate: "%s W06 TE paths %s: %d layers Y>=55 (canoes/fence excluded), %.1f %% reach <= 0.10 with section >= 0.45 at TE-0.10 (min section %.3f, max reach %.3f) (>= 95 %%) -> %s" % (
        "GATE" if gate else "CONTROL", lab, r_["W06"]["layers"], 100*r_["W06"]["pass_fraction"], r_["W06"]["sec_min"], r_["W06"]["reach_max"],
        ("PASS" if r_["W06"]["ok"] else "FAIL") if gate else ("NEGATIVE CONTROL OK" if not r_["W06"]["ok"] else "CONTROL PASSED (BAD)"))
    log(out, f(new, "n3", True)); log(out, f(pub, "published", False)); log(out, f(cp, "thin TE 0.20", False))
    lim = pub["W02"]["reach"]+.80
    fz = new["W02"]
    ok = fz["perimeter_cover_min"] >= .98 and fz["connect_min"] >= .03 and fz["reach"] <= lim and s["isolated_starts"] == 0 and fz["deposited_thickness_Y"] >= .45
    log(out, "GATE W02 fence paths: %d layers, isolated starts %d, closed perimeter covers >= %.1f %% of CAD (>= 98 %%), every piece overlaps the layer below by width >= %.3f (>= 0.03), "
        "first-layer reach %.3f (<= published %.3f + 0.80 = %.3f), deposited thickness %.2f (>= 0.45) -> %s" % (
            fz["layers"], s["isolated_starts"], 100*fz["perimeter_cover_min"], fz["connect_min"], fz["reach"], pub["W02"]["reach"], lim, fz["deposited_thickness_Y"], "PASS" if ok else "FAIL"))
    log(out, "CONTROL W02 fence top blade +5.50: first-layer reach %.3f (limit %.3f) -> %s" % (
        cp["W02"]["reach"], lim, "NEGATIVE CONTROL OK" if cp["W02"]["reach"] > lim else "CONTROL PASSED (BAD)"))
    t = new["W04_tips"]
    ok = all(min(q["dZ"], q["dY"]) >= .45 for q in t)
    log(out, "GATE W04 canoe tips deposited (dZ, dY at the tip ring): %s (>= 0.45) -> %s" % ([(round(q["dZ"], 3), round(q["dY"], 3)) for q in t], "PASS" if ok else "FAIL"))
    # A1-9 grooves on the final paths, 100 % of samples
    segs = read(out/"grooves-predeclared.json")["segments"]
    ung = array_mesh(out/"parts/ungrooved.npz")
    Gd, junctions, depths_ = w03_tools(segs, W)
    gr = measure_grooves(Gd, ung, Ls)
    gc = measure_grooves(Gd, ung, Lc)
    junctions(gr); junctions(gc)
    gsh = junctions([dict(g, all=list(g["all"])) for g in gr], 2.0)
    res["W03"] = [{k: v for k, v in g.items() if k != "all"} for g in gr]
    res["W03_control"] = [{k: v for k, v in g.items() if k != "all"} for g in gc]
    res["W03_control_junction_shift_2"] = [{k: v for k, v in g.items() if k != "all"} for g in gsh]
    allok = all(g["pass_A1_junction"] == 1 for g in gr)
    for g in gr:
        log(out, "GATE W03 %s: %d samples (%d at declared junctions: branch side clipped, own-flank width <= %.3f; width >= 0.30 and depth kept), width %.3f..%.3f (0.30-0.50), "
            "depth >= %.3f (>= 0.30), %.1f %% of samples pass (100 %%; %.1f %% without the junction exemption) -> %s" % (
            g["name"], g["samples"], g["junction_samples"], g["junction_own_width_max"], g["width_min"], g["width_max"], g["depth_min"], 100*g["pass_A1_junction"], 100*g["pass_A1"],
            "PASS" if g["pass_A1_junction"] == 1 else "FAIL"))
    c, sgn, base, tr = w03_trench(Gd, junctions, ung, Ls)
    res["W03_control_nonbranch_trench"] = dict(break_=c["name"], flank=sgn, base=base["pass_A1_junction"], trench=tr["pass_A1_junction"],
                                               own=tr["junction_own_width_max"])
    log(out, "CONTROL W03 0.30 trench on the non-branch flank of the hinge at %s (window +-0.15): untouched %.1f %% pass (own width %.3f), trenched %.1f %% pass "
        "(own width %.3f) -> %s" % (c["name"], 100*base["pass_A1_junction"], base["junction_own_width_max"], 100*tr["pass_A1_junction"],
                                    tr["junction_own_width_max"], "NEGATIVE CONTROL OK" if tr["pass_A1_junction"] < 1 else "CONTROL PASSED (BAD)"))
    bad = [g for g in gsh if g["pass_A1_junction"] < 1]
    log(out, "CONTROL W03 declared junctions shifted 2.0: grooves below 100 %%: %s -> %s" % (
        ", ".join("%s %.1f %%" % (g["name"], 100*g["pass_A1_junction"]) for g in bad) or "none",
        "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    for g in gc:
        if g["name"] in ("hinge-20.05", "break-53.5", "slat-43.3"):
            log(out, "CONTROL W03 %s (%s): %d samples, width %.3f..%.3f, depth >= %.3f, %.1f %% pass -> %s" % (
                g["name"], {"hinge-20.05": "filled Y60-65", "break-53.5": "filled", "slat-43.3": "0.70 trench"}[g["name"]], g["samples"],
                g["width_min"], g["width_max"], g["depth_min"], 100*g["pass_A1_junction"], "NEGATIVE CONTROL OK" if g["pass_A1_junction"] < 1 else "CONTROL PASSED (BAD)"))
    res["W03_ok"] = allok
    write(out/"path-gates.json", json.loads(json.dumps(res, default=lambda a: a.tolist() if hasattr(a, "tolist") else str(a)).replace("NaN", "null")))
    return res


def w_secy(m_air, Y):
    """section of an aircraft-frame manifold at aircraft Y, as a shapely polygon in (X, Z)."""
    T = np.array([[1., 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])
    ps = [sh.Polygon(p).buffer(0) for p in m_air.transform(T).slice(Y).to_polygons()]
    return sh.union_all(ps) if ps else sh.Polygon()


def n3_wing_sockets(src, eng, out):
    """P3: the pylon sockets of airframe_joins (key interface + 0.18, plus the vertical entry sweep of the
    crown) re-cut in the N3 wing from the N3 engines; gates: overlap >= 0.20 with no gap, as-cut 0, skin."""
    import shutil
    from c3_engines import eng_T, load as eload
    out.mkdir(parents=True, exist_ok=False)
    (out/"parts").mkdir()
    for f in ("foil.npz", "ungrooved.npz"):
        shutil.copyfile(src/"parts"/f, out/"parts"/f)
    shutil.copyfile(src/"grooves-predeclared.json", out/"grooves-predeclared.json")
    rows = read(src/"parts.json")
    wing = solid(src/"parts/Wing-R-3-n3.stl")
    wair = wing.transform(W_BED2AIR)
    oml = array_mesh(src/"parts/ungrooved.npz").transform(W_BED2AIR)
    _runs = __import__("c3_gear_pose").RUNS
    old_eng = R/_runs.get("engines_pub", _runs["engines"])      # the published pylons (P0: the published junction)
    tools, res = [], {}
    pyl = {}
    for lab in ("In", "Out"):
        name = lab+"R"
        T = eng_T(name)
        za = eload(eng/f"GP7270-{name}-1.stl").transform(T).bounding_box()[5]+.10
        P = eload(eng/f"GP7270-{name}-3.stl").transform(T).trim_by_plane((0, 0, 1), za)
        P0 = eload(old_eng/f"GP7270-{name}-3.stl").transform(T).trim_by_plane((0, 0, 1), za)
        b = P.bounding_box()
        zlo = float(np.nanmin([min((min(t) for t in w_vline(w_secy(oml, y), x)), default=np.nan)
                               for y in np.linspace(b[1], b[4], 5) for x in np.arange(b[0], b[3], .25)]))
        near = P.trim_by_plane((0, 0, 1), zlo-.40)
        inter = near ^ wair
        tool = inter.minkowski_sum(md.Manifold.sphere(.18, 32)) + near.minkowski_sum(md.Manifold.cylinder(5.18, .18, .18, 32).translate((0, 0, -5.)))
        tools.append(tool.transform(W_AIR2BED))
        pyl[lab] = (P, P0, b)
        res[name] = dict(za=za, zlo_oml=zlo, key_mm3=inter.volume(), socket_mm3=tool.volume())
        log(out, "P3 socket %s: key interface %.3f mm3, socket tool %.3f mm3 (OML low %.3f)" % (name, inter.volume(), tool.volume(), zlo))
    new = clean(wing-union(tools))
    nair = new.transform(W_BED2AIR)
    from c3_engines import junction
    pub_air = solid(WING_PUB).transform(W_BED2AIR)
    def skin(Wair, P, cols):
        """per column: wing material directly above the pylon top (seat gap, skin thickness)."""
        out_, secs = [], {}
        for x, y in cols:
            k = round(y, 4)
            if k not in secs:
                secs[k] = (w_secy(Wair, y), w_secy(P, y))
            Sw, Sp = secs[k]
            tp = [max(t) for t in w_vline(Sp, x)]
            ab = [t for t in w_vline(Sw, x) if tp and min(t) >= max(tp)-1e-6]
            a = min(ab, key=min) if ab else None
            out_.append((min(a)-max(tp), max(a)-min(a)) if a else (np.nan, np.nan))
        return np.array(out_)
    for lab, (P, P0, b) in pyl.items():
        name = lab+"R"
        b0 = P0.bounding_box()      # one column grid for both pylons (the N3c neck moves the bbox off the published grid)
        bb = (min(b[0], b0[0]), min(b[1], b0[1]), 0., max(b[3], b0[3]), max(b[4], b0[4]), 0.)
        Jn, J0 = junction(P, pub_air, oml, bb=bb), junction(P0, pub_air, oml, bb=bb)
        kn = {(round(x, 3), round(y, 3)): i for i, (x, y) in enumerate(Jn[:, :2])}
        J0 = J0[[(round(x, 3), round(y, 3)) in kn for x, y in J0[:, :2]]]
        Jn = Jn[[kn[(round(x, 3), round(y, 3))] for x, y in J0[:, :2]]]
        on = J0[:, 2] > J0[:, 3]                            # the published junction: published pylon in the published wing
        pen0, pen = J0[on, 2]-J0[on, 3], Jn[on, 2]-Jn[on, 4]
        penc = J0[on, 2]-J0[on, 4]                          # control: the published pylon under the N3 wing
        core = pen0 >= .20                                  # where the published pylon reached >= 0.20 into the wing
        need = np.where(core, .20, 1e-9)
        cols = [tuple(c) for c in Jn[on, :2]]
        sk, sk0 = skin(nair, P, cols), skin(pub_air, P0, cols)
        thin = (sk[:, 1] < .45) & ~(sk0[:, 1] < .45)
        asc, asc0 = (P ^ nair).volume(), (P ^ wair).volume()
        r_ = res[name]
        r_.update(junction_columns=int(on.sum()), engagement_published=[float(pen0.min()), float(pen0.max())],
                  engagement=[float(pen.min()), float(pen.max())], engagement_minus_published_min=float((pen-pen0).min()),
                  short_columns=int((pen < need).sum()), gap_columns=int((pen <= 0).sum()),
                  control_old_pylon=dict(engagement=[float(penc.min()), float(penc.max())], gap_columns=int((penc <= 0).sum())),
                  as_cut_mm3=asc, unsocketed_control_mm3=asc0, seat_gap=[float(np.nanmin(sk[:, 0])), float(np.nanmax(sk[:, 0]))],
                  skin_min=float(np.nanmin(sk[:, 1])), skin_min_published=float(np.nanmin(sk0[:, 1])), new_thin_columns=int(thin.sum()))
        ok = r_["short_columns"] == 0 and r_["gap_columns"] == 0 and pen.max() >= .20
        r_["core_columns"] = int(core.sum())
        log(out, "GATE P3 %s pylon-wing overlap on the published junction (%d columns, %d core where published >= 0.20): engagement into the "
            "N3 lower OML %.3f..%.3f, core min %.3f (>= 0.20), new - published >= %.3f (published %.3f..%.3f), core columns < 0.20: %d, "
            "gap columns (<= 0) %d -> %s" % (
                name, on.sum(), core.sum(), pen.min(), pen.max(), pen[core].min(), r_["engagement_minus_published_min"], pen0.min(), pen0.max(),
                r_["short_columns"], r_["gap_columns"], "PASS" if ok else "FAIL"))
        log(out, "CONTROL P3 %s published pylon under the N3 wing: engagement %.3f..%.3f, gap columns %d of %d -> %s" % (
            name, penc.min(), penc.max(), r_["control_old_pylon"]["gap_columns"], on.sum(),
            "NEGATIVE CONTROL OK" if (penc < need).any() or (penc <= 0).any() else "CONTROL DID NOT FAIL (pylon unchanged, |dZ| <= 0.05)"))
        log(out, "GATE P3 %s socket: pylon in the socketed wing %.6f mm3 (0), seat clearance %.3f..%.3f, skin over the pylon >= %.3f "
            "(published %.3f), columns newly under 0.45: %d -> %s" % (
                name, asc, r_["seat_gap"][0], r_["seat_gap"][1], r_["skin_min"], r_["skin_min_published"], r_["new_thin_columns"],
                "PASS" if asc < 1e-5 and r_["new_thin_columns"] == 0 and r_["seat_gap"][0] >= .18-1e-3 else "FAIL"))
        log(out, "CONTROL P3 %s pylon in the unsocketed N3 wing: %.3f mm3 -> %s" % (name, asc0, "NEGATIVE CONTROL OK" if asc0 > .01 else "CONTROL PASSED (BAD)"))
        if lab == "Out":                                    # skin control: the socket cut for the pylon raised 0.40
            Pc = P.translate((0, 0, .40))
            nearc = Pc.trim_by_plane((0, 0, 1), res[name]["zlo_oml"]-.40)
            toolc = (nearc ^ wair).minkowski_sum(md.Manifold.sphere(.18, 32)) + nearc.minkowski_sum(md.Manifold.cylinder(5.18, .18, .18, 32).translate((0, 0, -5.)))
            skc = skin(wair-toolc, Pc, cols)
            thc = int(((skc[:, 1] < .45) & ~(sk0[:, 1] < .45)).sum())
            r_["skin_control_raised_0_40"] = dict(skin_min=float(np.nanmin(skc[:, 1])), new_thin_columns=thc)
            log(out, "CONTROL P3 %s socket for the pylon raised 0.40: skin >= %.3f, columns newly under 0.45: %d -> %s" % (
                name, np.nanmin(skc[:, 1]), thc, "NEGATIVE CONTROL OK" if thc > 0 else "CONTROL PASSED (BAD)"))
    rows["sockets"] = res
    rows["bodies"] = len(new.decompose())
    rows["volume_mm3"] = new.volume()
    rows["engines"] = str(eng)
    _stl(out/"parts"/"Wing-R-3-n3.stl", new)
    write(out/"parts.json", json.loads(json.dumps(rows, default=float)))
    log(out, "socketed wing: bodies %d, volume %.2f (unsocketed %.2f)" % (rows["bodies"], new.volume(), wing.volume()))


# ---------------------------------------------------------------- N3 step 3: WR pitch beam, G5 stow budget first
# The ruled WR pitch axis (X92.33 / Y17.53 / Z3.00, direction +Y) and the published fold (pose-11): the bogie
# (published beam clipped at Z3.95 + WR1/WR2) is pitched about the new axis and shifted by the seat/journal
# error, then folded -90 deg about the frozen wing pivot against the fixed stock (fuselage, Wing-R-3, BR
# stowed, well door open -70 as published) with c3_axles.fold (continuous, certified sampling bound). G5 needs lower_mm >= 0.15.
WR_O = np.array([92.3278, 17.5264, 3.00])
POSE11 = R/"pose-11"


def wr_stock():
    roi = box((84., 8., -1.), (101., 26., 15.))
    h = read(R/"sg01-wing/run9/door-WR.json")["hinge"]       # published well-door hinge; the door is at -70 during the fold
    # the WR well door closes after extension, so it opens before the fold: fixed = body + wing + BR stowed first
    fixed = union([array_mesh(POSE11/"air"/f"{n}.npz") ^ roi for n in ("Fuselage-1", "Fuselage-2", "Fuselage-3", "Fuselage-4", "Wing-R-3")]
                  + [array_mesh(POSE11/"stowed"/f"{n}.npz") ^ roi for n in ("BR-leg", "BR1", "BR2", "BR3")]
                  + [turn(array_mesh(POSE11/"down/WR-door.npz"), np.array(h["point"]), np.array(h["axis"]), h["open_deg"])])
    leg = array_mesh(POSE11/"down/WR-leg.npz")
    clip = box((86., 14., -1.), (99., 20., 3.95))
    bog = union([leg ^ clip, array_mesh(POSE11/"down/WR1.npz"), array_mesh(POSE11/"down/WR2.npz")])
    return fixed, leg - clip, bog


def wr_pitch(m, deg, d=(0., 0.)):
    from scipy.spatial.transform import Rotation as Rot
    r = Rot.from_rotvec(np.deg2rad(deg)*np.array([0., 1., 0.])).as_matrix()
    return m.transform(np.c_[r, WR_O-r@WR_O]).translate((d[0], 0., d[1]))


def n3_wr_g5_budget(out):
    """G5 stow budget at the ruled WR axis: baseline (published), index error +-0.5 deg with zero play, and the
    largest seat/journal shift (8 directions in the x-z plane) that keeps lower_mm >= 0.15 with +-0.5 deg."""
    import time
    out.mkdir(parents=True, exist_ok=False)
    t0 = time.time()
    fixed, upper, bog = wr_stock()
    P, A = np.array(read(R/"sg01-wing/run9/gates-WR.json")["pivot"]), np.array([1., 0., 0.])
    def g5(deg, d=(0., 0.)):
        f = fold(wr_pitch(bog, deg, d), fixed, P, A, -90.)
        return dict(deg=deg, d=list(d), lower_mm=float(f["lower_mm"]), sample_mm=float(f["sample_mm"]), witness_deg=float(f["witness_deg"]))
    rows = dict(axis=dict(point=WR_O.tolist(), direction=[0., 1., 0.]), fold_pivot=P.tolist(), fold_axis=A.tolist(),
                stock="pose-11 (kit-09): Fuselage-1..4 + Wing-R-3 (frozen at Y<=20) + BR stowed (leg + rotors) + WR well door open -70 (published hinge), ROI x84-101 y8-26 z-1..15",
                bogie="published leg-WR clipped at Z<=3.95 (beam + journals) + WR1 + WR2")
    rows["baseline"] = g5(0.)
    rows["upper_leg_alone"] = dict(lower_mm=float(fold(upper, fixed, P, A, -90.)["lower_mm"]))
    log(out, "N3 WR G5 budget: baseline (published, 0 deg, no shift) lower %.4f (sample %.4f at %.1f deg); upper leg alone %.4f [%.0f s]" % (
        rows["baseline"]["lower_mm"], rows["baseline"]["sample_mm"], rows["baseline"]["witness_deg"], rows["upper_leg_alone"]["lower_mm"], time.time()-t0))
    rows["index"] = [g5(s) for s in (-.5, .5)]
    log(out, "N3 WR G5 index error, zero play: -0.5 deg lower %.4f, +0.5 deg lower %.4f (>= 0.15) [%.0f s]" % (
        rows["index"][0]["lower_mm"], rows["index"][1]["lower_mm"], time.time()-t0))
    sh_ = []
    for r_ in (.05, .201):
        for t in np.arange(0., 360., 45.):
            d = (r_*np.cos(np.deg2rad(t)), r_*np.sin(np.deg2rad(t)))
            for s in (-.5, .5):
                sh_.append(dict(g5(s, d), r=r_, dir_deg=float(t)))
        w = min((x for x in sh_ if x["r"] == r_), key=lambda x: x["lower_mm"])
        log(out, "N3 WR G5 shift %.3f (8 dirs x +-0.5 deg): worst lower %.4f at dir %.0f deg, %+.1f deg [%.0f s]" % (r_, w["lower_mm"], w["dir_deg"], w["deg"], time.time()-t0))
    rows["shifts"] = sh_
    write(out/"g5-budget.json", rows)
    return rows


if __name__ == "__main__" and sys.argv[1] == "n3-wr-g5":
    n3_wr_g5_budget(Path(sys.argv[2]))
    sys.exit(0)

def n3_hinge_local(src, out, y0=93.6, y1=95.1, d=.45):
    """kit-10c C01: the packed LEFT hinge groove printed 0.207-0.213 wide at 0.30 depth over |Y| 93.74-94.94 (the
    right one 0.328). Local symmetric deeper trough: the hinge route's own cutter (same chord fraction, width 0.40)
    re-cut over Y y0..y1 with normal depth d (0.35 elsewhere), on the run3b wing (everything else byte-identical;
    the left wing is the kit mirror of this one). Gates: change confined to the trough box, core >= 0.75 (cadgates)."""
    import shutil
    out.mkdir(parents=True, exist_ok=False)
    (out/"parts").mkdir()
    for f in ("foil.npz", "ungrooved.npz"):
        shutil.copyfile(src/"parts"/f, out/"parts"/f)
    pre = read(src/"grooves-predeclared.json")
    g = next(s for s in pre["segments"] if s["name"].startswith("hinge"))
    loc = dict(g, name="hinge-local", Y=[y0, y1], d=d)
    pre["hinge_local"] = dict(loc, note="C01 local deeper trough, both wings (mirror)")
    write(out/"grooves-predeclared.json", pre)
    rows = read(src/"parts.json"); rows["hinge_local"] = pre["hinge_local"]
    W = WingN3("w1")
    old = solid(src/"parts/Wing-R-3-n3.stl")
    cut = W.groove_cutter(loc)
    new = clean(old - cut)
    rem = old.volume()-new.volume()
    # change confined to the trough: the symmetric difference lies inside the cutter's box grown 0.05
    bb = np.asarray(cut.bounding_box()); bb[:3] -= .05; bb[3:] += .05
    outside = ((old ^ box(bb[:3], bb[3:])).volume(), (new ^ box(bb[:3], bb[3:])).volume())
    d_out = abs((old.volume()-outside[0])-(new.volume()-outside[1]))
    rows["volume_mm3"], rows["bodies"] = new.volume(), len(new.decompose())
    _stl(out/"parts"/"Wing-R-3-n3.stl", new)
    write(out/"parts.json", rows)
    log(out, "C01 local hinge trough Y %.2f-%.2f d %.2f (route d %.2f, w %.2f): removed %.4f mm3, volume change outside the trough box %.2e mm3 (<= 1e-6), bodies %d -> %s" % (
        y0, y1, d, g["d"], g["w"], rem, d_out, rows["bodies"], "PASS" if d_out <= 1e-6 and rows["bodies"] == 1 and rem > 0 else "FAIL"))


def w03_trench(Gd, junctions, ung, Ls, width=.30):
    """C02 control: a trench `width` wide, 0-0.35 deep, on the NON-branch flank of the hinge inside one declared
    junction window (layers within 0.15 of the break centre), cut from the deposited footprint. Must fail."""
    hinge = next(g for g in Gd if g["kind"] == "span" and g["name"].startswith("hinge"))
    c = next(c for c in Gd if c["kind"] == "chord" and hinge["z"][0] <= c["zc"] <= hinge["z"][1]
             and c["x"][0]-hinge["w"]/2 <= hinge["_xc"](c["zc"])[0] <= c["x"][1]+hinge["w"]/2)
    side = -1 if (c["x"][0]+c["x"][1])/2 > hinge["_xc"](c["zc"])[0] else 1
    near = [L for L in Ls if abs((L["zb"]+L["zt"])/2-c["zc"]) <= .6]
    cut = []
    for L in near:
        zm = (L["zb"]+L["zt"])/2
        if abs(zm-c["zc"]) <= .15:
            xc, dxdz = hinge["_xc"](zm); cphi = 1/np.sqrt(1+dxdz**2)
            pp, t, n = _upper(_sec(ung, zm), xc)
            hw = hinge["w"]/2/cphi
            u0, u1 = sorted([side*hw, side*(hw+width/cphi)])
            L = dict(L, F=L["F"].difference(sh.Polygon([pp+u0*t-.1*n, pp+u1*t-.1*n, pp+u1*t+.35*n, pp+u0*t+.35*n])))
        cut.append(L)
    h = dict(hinge, z=[c["zc"]-.9, c["zc"]+.9])
    base = junctions(measure_grooves([h], ung, near), G=[h])[0]
    tr = junctions(measure_grooves([h], ung, cut), G=[h])[0]
    return c, side, base, tr


def w03_chord_trench(Gd, junctions, ung, Ls, name="break-32.5", width=.20, depth=.50, span=(.20, .80)):
    """C02 chord-side control (challenger re-check): at the break's first junction sample, a `width`-wide strip of
    footprint removed to normal depth `depth` on the courses whose centres lie span[0]..span[1] from the crossing on the
    side AWAY from the hinge branch. Must fail the break's own-width (<= 0.50) junction test."""
    hinge = next(g for g in Gd if g["kind"] == "span" and g["name"].startswith("hinge"))
    c = next(g for g in Gd if g["name"] == name)
    xc, dxdz = hinge["_xc"](c["zc"])
    xs = next(x for x in np.arange(c["x"][0]+.3, c["x"][1]-.3+1e-9, .25) if abs(x-xc) <= (hinge["w"]+c["w"])/2)
    away = -np.sign(dxdz*(xs-xc))            # the hinge band reaches this sample on the +sign(dxdz*(xs-xc)) side
    near = [L for L in Ls if abs((L["zb"]+L["zt"])/2-c["zc"]) <= 1.]
    cut, nc = [], 0
    for L in near:
        zm = (L["zb"]+L["zt"])/2
        if span[0]-1e-9 <= away*(zm-c["zc"]) <= span[1]+1e-9:
            pp, t, n = _upper(_sec(ung, zm), xs)
            L = dict(L, F=L["F"].difference(sh.Polygon([pp-width/2*t-.1*n, pp+width/2*t-.1*n, pp+width/2*t+depth*n, pp-width/2*t+depth*n])))
            nc += 1
        cut.append(L)
    base = junctions(measure_grooves([c], ung, near), G=[c])[0]
    tr = junctions(measure_grooves([c], ung, cut), G=[c])[0]
    return c, float(xs), float(away), nc, base, tr


def _packed_layers(proj, plate, mapxy):
    """plate G-code layers of one packed wing in the Wing-R STL frame: beads whose path lies in the wing's bed box."""
    from coupon_paths import parse_gcode
    with zipfile.ZipFile(proj) as z, z.open(f"Metadata/plate_{plate}.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    xa, ya, xb, yb = mapxy["box"]
    out = []
    for L in layers:
        b = [q for q in L.beads if not q.auxiliary and q.path.length > 0]
        b = [q for q in b if xa <= q.path.bounds[0] and q.path.bounds[2] <= xb and ya <= q.path.bounds[1] and q.path.bounds[3] <= yb]
        F = sh.union_all(sh.buffer([q.path for q in b], [q.radius-q.error for q in b], quad_segs=8)) if b else sh.Polygon()
        out.append(dict(z=L.z, h=L.h, zb=L.z-L.h, zt=L.z, F=mapxy["f"](F), n=len(b)))
    return out


def n3_packed_w03(proj, wing, out):
    """C01/C02: W03 on BOTH packed wings of the packed project's plate_2.gcode (not a single-wing trial or mirror).
    Wing-R bed = its STL frame; Wing-L bed = (x-112, 168-y, z) of Wing-R, so left paths map into the right
    stencil as (X+112, 168-Y, Z)."""
    out.mkdir(parents=True, exist_ok=True)
    W = WingN3("w1")
    segs = read(wing/"grooves-predeclared.json")["segments"]
    ung = array_mesh(wing/"parts/ungrooved.npz")
    Gd, junctions, depths_ = w03_tools(segs, W)
    lo, hi = np.asarray(ung.bounding_box()[:3]), np.asarray(ung.bounding_box()[3:])
    frames = dict(R=dict(box=(lo[0]-1, lo[1]-1, hi[0]+1, hi[1]+1), f=lambda F: F),
                  L=dict(box=(lo[0]-113, 168-hi[1]-1, hi[0]-111, 168-lo[1]+1),
                         f=lambda F: affinity.affine_transform(F, [1, 0, 0, -1, 112, 168])))
    res, allok = {}, True
    for side, fr in frames.items():
        Ls = _packed_layers(proj, 2, fr)
        # registration: deposited footprint outside the CAD section (mid-span layer)
        k = min(range(len(Ls)), key=lambda i: abs(Ls[i]["zt"]-50.))
        sec = _sec(ung, (Ls[k]["zb"]+Ls[k]["zt"])/2)
        reg = Ls[k]["F"].difference(sec.buffer(.05)).area/max(Ls[k]["F"].area, 1e-9)
        gr = junctions(measure_grooves(Gd, ung, Ls))
        band = [s_ for g in gr if g["name"].startswith("hinge") for s_ in g["all"] if 93.6 <= s_["z"]-WOFF[2] <= 95.1]
        res[side] = dict(registration_outside=reg, beads=int(sum(L["n"] for L in Ls)), band_width_min=min((s_["width_min"] for s_ in band), default=np.nan),
                         band_depth_min=min((s_["depth_free_centre"] for s_ in band), default=np.nan), band_samples=len(band),
                         grooves=[{q: v for q, v in g.items() if q != "all"} for g in gr])
        log(out, "packed P2 Wing-%s (%s sha256 %s): %d beads, registration: %.4f of the layer-%d footprint outside the CAD section + 0.05" % (
            side, proj.name, __import__("hashlib").sha256(proj.read_bytes()).hexdigest()[:16], res[side]["beads"], reg, k))
        for g in gr:
            ok = g["pass_A1_junction"] == 1
            allok &= ok
            log(out, "GATE W03 packed Wing-%s %s: %d samples (%d at junctions, own-flank width <= %.3f), width %.3f..%.3f, depth >= %.3f, %.1f %% pass -> %s" % (
                side, g["name"], g["samples"], g["junction_samples"], g["junction_own_width_max"], g["width_min"], g["width_max"], g["depth_min"],
                100*g["pass_A1_junction"], "PASS" if ok else "FAIL"))
        log(out, "GATE W03 packed Wing-%s hinge in |Y| 93.6-95.1 (C01 band): %d samples, width >= %.3f (>= 0.30), depth >= %.3f (>= 0.30) -> %s" % (
            side, len(band), res[side]["band_width_min"], res[side]["band_depth_min"],
            "PASS" if band and res[side]["band_width_min"] >= .30-1e-9 and res[side]["band_depth_min"] >= .30-1e-9 else "FAIL"))
        c, sgn, base, tr = w03_trench(Gd, junctions, ung, Ls)
        res[side]["trench_control"] = dict(break_=c["name"], flank=sgn, base=base["pass_A1_junction"], trench=tr["pass_A1_junction"],
                                           own=tr["junction_own_width_max"], base_own=base["junction_own_width_max"])
        log(out, "CONTROL W03 packed Wing-%s 0.30 trench on the non-branch flank of the hinge at %s (window +-0.15): untouched %.1f %% pass (own width %.3f), "
            "trenched %.1f %% pass (own width %.3f) -> %s" % (side, c["name"], 100*base["pass_A1_junction"], base["junction_own_width_max"],
            100*tr["pass_A1_junction"], tr["junction_own_width_max"], "NEGATIVE CONTROL OK" if tr["pass_A1_junction"] < 1 else "CONTROL PASSED (BAD)"))
        # C02 chord-side control (challenger re-check): 0.20 strip on the side away from the hinge branch at break-32.5
        c, xs, away, nc, base, tr = w03_chord_trench(Gd, junctions, ung, Ls)
        w0 = next(s_ for s_ in base["all"] if abs(s_["x"]-xs) < 1e-3); w1 = next(s_ for s_ in tr["all"] if abs(s_["x"]-xs) < 1e-3)
        res[side]["chord_trench_control"] = dict(break_=c["name"], x=xs, away=away, courses=nc, base=base["pass_A1_junction"], trench=tr["pass_A1_junction"],
                                                 first_width=[w0["width_max"], w1["width_max"]], first_own=[w0.get("width_own"), w1.get("width_own")])
        log(out, "CONTROL W03 packed Wing-%s %s chord side: 0.20 strip to depth 0.50 at registered X%.2f on %d courses %+.2f..%+.2f from the crossing "
            "(away from the hinge branch): first junction sample width %.3f -> %.3f, own width %.3f -> %.3f (<= 0.50); untouched %.1f %% pass, "
            "stripped %.1f %% pass -> %s" % (side, c["name"], xs, nc, away*.2, away*.8, w0["width_max"], w1["width_max"], w0.get("width_own", np.nan),
            w1.get("width_own", np.nan), 100*base["pass_A1_junction"], 100*tr["pass_A1_junction"],
            "NEGATIVE CONTROL OK" if tr["pass_A1_junction"] < 1 and base["pass_A1_junction"] == 1 else "CONTROL PASSED (BAD)"))
        allok &= base["pass_A1_junction"] == 1
        # kept controls on the packed deposits: hinge partially filled (air Y60-65) and the slat cut as a 0.70 trench
        hinge = next(g for g in Gd if g["kind"] == "span" and g["name"].startswith("hinge"))
        slat = next(g for g in Gd if g["name"] == "slat-43.3")
        Lf, Lt = [], []
        for L in Ls:
            zm = (L["zb"]+L["zt"])/2
            Lf.append(dict(L, F=L["F"].union(_sec(ung, zm))) if 60. <= zm-WOFF[2] <= 65. else L)
            if slat["z"][0] <= zm <= slat["z"][1]:
                xc, dxdz = slat["_xc"](zm); cphi = 1/np.sqrt(1+dxdz**2)
                pp, t, n = _upper(_sec(ung, zm), xc)
                u = .35/cphi
                L = dict(L, F=L["F"].difference(sh.Polygon([pp-u*t-.1*n, pp+u*t-.1*n, pp+u*t+.35*n, pp-u*t+.35*n])))
            Lt.append(L)
        gf = next(g for g in junctions(measure_grooves([hinge], ung, Lf), G=[hinge]))
        gt = next(g for g in junctions(measure_grooves([slat], ung, Lt), G=[slat]))
        res[side]["fill_control"] = gf["pass_A1_junction"]; res[side]["slat_trench_control"] = gt["pass_A1_junction"]
        for g, lab in ((gf, "filled Y60-65"), (gt, "0.70 trench")):
            log(out, "CONTROL W03 packed Wing-%s %s (%s): %d samples, width %.3f..%.3f, depth >= %.3f, %.1f %% pass -> %s" % (
                side, g["name"], lab, g["samples"], g["width_min"], g["width_max"], g["depth_min"], 100*g["pass_A1_junction"],
                "NEGATIVE CONTROL OK" if g["pass_A1_junction"] < 1 else "CONTROL PASSED (BAD)"))
    sha = __import__("hashlib").sha256(proj.read_bytes()).hexdigest()
    log(out, "GATE W03 packed P2 (both wings, %s sha256 %s): %s" % (proj, sha, "PASS" if allok else "FAIL"))
    res["ok"], res["project"], res["project_sha256"] = allok, str(proj), sha
    write(out/"packed-w03.json", json.loads(json.dumps(res, default=lambda a: a.tolist() if hasattr(a, "tolist") else str(a)).replace("NaN", "null")))
    return res


if __name__ == "__main__" and sys.argv[1] == "n3-packed-w03":
    n3_packed_w03(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    sys.exit(0)


if __name__ == "__main__" and sys.argv[1] == "n3-hinge-local":
    n3_hinge_local(Path(sys.argv[2]), Path(sys.argv[3]))
    sys.exit(0)


if __name__ == "__main__" and sys.argv[1].startswith("n3-wing"):
    out = Path(sys.argv[2])
    if sys.argv[1] == "n3-wing-sockets":
        n3_wing_sockets(Path(sys.argv[3]), Path(sys.argv[4]), out)
    if sys.argv[1] == "n3-wing-cad":
        Wn = WingN3(sys.argv[3])
        Wn.routes = Path(sys.argv[4]) if len(sys.argv) > 4 else None      # control wings reuse the w1 predeclared routes
        Wn.build(out)
    if sys.argv[1] == "n3-wing-cadgates":
        n3_wing_cad_gates(out)
    if sys.argv[1] == "n3-wing-slice":
        slice_airframe_wing(out, out/"parts/Wing-R-3-n3.stl", sys.argv[3])
    if sys.argv[1] == "n3-wing-paths":
        n3_wing_paths(out, Path(sys.argv[3]))
    sys.exit(0)

if __name__ == "__main__":
    out = Path(sys.argv[2])
    if sys.argv[1] == "coupon":
        coupon(out)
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
