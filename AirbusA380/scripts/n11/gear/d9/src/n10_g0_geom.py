#!/usr/bin/env python3
"""N10 split-bogie captive-eye main gear builder (lead ruling N10 §3.1-3.3), reusable for G0 and G1.

Parametrised per gear ("W" = WLG 4-wheel, "B" = BLG 6-wheel) and hand ("R" = starboard, "L" = port).
Frames (1:200, mm):
  b-frame  bogie: origin on the pivot axis, x aft along the beam, z up normal to the beam, y starboard.
  body     leg paddle: origin on the eye centre, X aft, Z up (body frame of the aircraft).
Every part is built directly in its print frame:
  half A/B  outer tyre face on the bed:  X_p = x_b + cx,  Y_p = s*z_b + cy,  Z_p = Ztop - s*y_b   (s = side sign)
  paddle    one paddle face on the bed:   X_p = X + cx,    Y_p = -Z + cy,    Z_p = y + t/2
Wheel and bogie dims are N7 u11b x1.25 (main tyre 5.60 x 2.12 -> 7.00 x 2.65, wheelbase 6.80 -> 8.50,
wheel centres 2.70/3.06 -> 3.375/3.825 off the beam centreline, inner tyre gap 4.10 / 5.00).
"""
import math

import manifold3d as md
import numpy as np
import shapely as sh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

SEG = 128
TYRE = dict(d=7.00, w=2.65, hub=2.95)
PITCH = 10.0                                   # stand pitch, ruling §2
GEAR = dict(
    W=dict(axles=(-4.25, 4.25), ycen=3.375, cheek=1.00, paddle=1.80, arm=6.0, stop=18.5, world=8.5, dpin_x=-1.85),
    B=dict(axles=(-8.50, 0.00, 8.50), ycen=3.825, cheek=1.30, paddle=2.10, arm=7.0, stop=12.0, world=2.0, dpin_x=-3.10))
BASE = dict(pin_off=2.10, axle_d=2.50, eye_d=2.76, boss_d=4.40, relief=0.15, hole_d=2.60, hole_depth=0.90,
            tip_gap=0.30, tip_ch=0.30, dpin_d=1.20, dpin_flat=0.40, dpin_len=0.70, dpin_clr=0.05,
            dam_d=5.40, dam_depth=0.30, d=0.60, tail_t=1.20, pad_len=1.00, pad_extra=0.0, clr=0.25,
            open_deg=-25.0, closed=False, bias=0.0, eye_cut=0.0, band=(-1.45, 1.10), strut_dz=3.50, bar_w=2.0,
            piv_r=2.75, hub_r=1.70)


def params(gear, **kw):
    p = dict(BASE); p.update(GEAR[gear]); p.update(kw); p["gear"] = gear
    p["mate"] = p["relief"] + p["paddle"] / 2.0            # cheek face to the mid-plane
    p["Zc"] = TYRE["w"] + p["cheek"]                        # cheek face height in the half's print frame
    p["Zt"] = p["Zc"] + p["mate"]                           # mating face (mid-plane) height
    return p


def circle(c, r):
    return Point(c).buffer(r, quad_segs=SEG // 4)


def to_cs(g):
    rings = []
    for q in sh.get_parts(g):
        if q.is_empty or q.area < 1e-9:
            continue
        rings.append(np.asarray(q.exterior.coords)[:-1])
        rings += [np.asarray(i.coords)[:-1] for i in q.interiors]
    return md.CrossSection(rings, md.FillRule.EvenOdd)


def slab(g, z0, z1):
    return md.Manifold.extrude(to_cs(g), z1 - z0).translate((0, 0, z0))


def cyl(c, r0, z0, z1, r1=None):
    return md.Manifold.cylinder(z1 - z0, r0, r0 if r1 is None else r1, SEG).translate((c[0], c[1], z0))


def stop_geo(p):
    """CAD stop angle: the ruled deposited hanging stop plus a trim measured on the deposited hang seat."""
    return p["stop"] + p.get("stop_trim", 0.0)


def paddle_outline(p):
    """Leg paddle outline in the body frame: eye boss, the tail to the stop pad and the dog-leg to the strut foot."""
    th = math.radians(stop_geo(p))
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    L = p["arm"] + p["pad_len"] + 0.40
    lo, hi = -p["d"], -p["d"] + p["tail_t"]
    tail = Polygon([lo * n, L * u + lo * n, L * u + hi * n, hi * n])
    boss = circle((0, 0), p["boss_d"] / 2)
    bar = LineString([(0, 0), (-p["pin_off"], p["strut_dz"]), (-p["pin_off"], p["strut_dz"] + 1.5)]).buffer(
        p["bar_w"] / 2, cap_style="flat", join_style="round")
    return sh.union_all([tail, boss, bar])


def paddle_profile(p):
    g = paddle_outline(p).difference(circle((0, 0), p["eye_d"] / 2))
    if p["eye_cut"] > 0:                                   # control: eye cut open downward
        g = g.difference(box(-p["eye_cut"] / 2, -10, p["eye_cut"] / 2, 0))
    return g


def b_profiles(p):
    """(cheek, mating-lower, mating-top) profiles of one bogie half in the b-frame."""
    xa = [a - p["pin_off"] for a in p["axles"]]
    zlo, zhi = p["band"]
    x_end = p["arm"] + p["pad_len"] + 0.20
    parts = [box(xa[0], zlo, xa[-1], zhi), circle((0, 0), p["piv_r"]),
             box(min(xa[-1], 0.0), -p["d"] - 1.10, x_end, -p["d"] + 0.40)]
    parts += [circle((x, 0), p["hub_r"]) for x in xa]
    if p["bias"] > 0:                                      # forward mass bias: beam nose inside the band, behind the front tyre
        parts.append(box(xa[0] - 2.6 * p["bias"], zlo, xa[0], zhi))
    cheek = sh.union_all(parts)
    po = paddle_outline(p)
    if p["closed"]:                                        # control: slot closed at level
        sweep = [affinity.rotate(po.buffer(0.02), -a, origin=(0, 0)) for a in np.arange(0.0, stop_geo(p) + 1e-6, 0.25)]
        slot = sh.union_all(sweep)
    else:
        po = po.buffer(p["clr"])
        sweep = [affinity.rotate(po, -a, origin=(0, 0)) for a in np.arange(p["open_deg"], stop_geo(p) + 1e-6, 0.5)]
        d, c = p["d"], p["clr"]
        top = [box(0.0, -d, x_end + 3, 12), box(0.0, -d - c, p["arm"], 12),
               box(p["arm"] + p["pad_len"], -d - c, x_end + 3, 12)]     # aft slot top open
        slot = sh.union_all(sweep + top)
    mate = cheek.difference(slot)
    pad = box(p["arm"], -p["d"] - 1.10, p["arm"] + p["pad_len"], -p["d"] + p["pad_extra"]).intersection(
        cheek.buffer(0.3))
    mate = sh.union_all([mate, pad])
    mate_top = mate.difference(circle((0, 0), p["dam_d"] / 2))
    return cheek, mate, mate_top, xa


def dshape(c, d, flat):
    return circle(c, d / 2).difference(box(c[0] + flat, c[1] - d, c[0] + d, c[1] + d))


def to_print_b(g, s, cx, cy):
    return affinity.translate(affinity.scale(g, 1.0, s, origin=(0, 0)), cx, cy)


def half(p, which, s, cx, cy):
    """Bogie half in its print frame. which 'A' carries the integral axle and the D-pin; 'B' the blind hole."""
    cheek, mate, mate_top, xa = b_profiles(p)
    W, Zc, Zt = TYRE["w"], p["Zc"], p["Zt"]
    T = lambda g: to_print_b(g, s, cx, cy)
    m = slab(T(cheek), W - 0.001, Zc)
    m += slab(T(mate), Zc - 0.001, Zt - p["dam_depth"])
    m += slab(T(mate_top), Zt - p["dam_depth"] - 0.001, Zt)
    # print-side 45 deg relief under any beam stock beyond the last tyre (no cantilever off the tyre tread)
    R = TYRE["d"] / 2
    x_edge = xa[-1] + R * 0.985
    H = 40.0
    q = Polygon([(cx + x_edge, W - 0.01), (cx + 80, W - 0.01), (cx + 80, W + 30), (cx + x_edge + 30.01, W + 30)])
    cut = md.Manifold.extrude(to_cs(q), H).rotate((90, 0, 0)).translate((0, cy + H / 2, 0))
    m -= cut
    for x in xa:
        m += cyl((x + cx, cy), R, 0.0, W + 0.001)
    dp = (p["dpin_x"] - p["pin_off"], -0.55)
    if which == "A":
        top = Zc + 2 * p["mate"] + p["hole_depth"] - p["tip_gap"]
        m += cyl((cx, cy), p["axle_d"] / 2, Zc - 0.001, top - p["tip_ch"])
        m += cyl((cx, cy), p["axle_d"] / 2, top - p["tip_ch"] - 0.001, top, p["axle_d"] / 2 - p["tip_ch"])
        m += slab(T(dshape(dp, p["dpin_d"], p["dpin_flat"])), Zt - 0.001, Zt + p["dpin_len"])
    else:
        m -= cyl((cx, cy), p["hole_d"] / 2, Zc - p["hole_depth"], Zc + 0.5)
        m -= slab(T(dshape(dp, p["dpin_d"] + 2 * p["dpin_clr"], p["dpin_flat"] + p["dpin_clr"])),
                  Zt - p["dpin_len"] - 0.15, Zt + 0.5)
    return m


def paddle(p, cx, cy):
    g = affinity.translate(affinity.scale(paddle_profile(p), 1.0, -1.0, origin=(0, 0)), cx, cy)
    return slab(g, 0.0, p["paddle"])


def side_signs(hand):
    """Half A is the outboard half: +y for the starboard (R) gear, -y for port (L)."""
    sA = 1 if hand == "R" else -1
    return sA, -sA


def mesh_out(m, path):
    import trimesh
    q = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
    t.export(path)
    return t
