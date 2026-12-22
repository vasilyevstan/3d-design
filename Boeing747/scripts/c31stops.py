"""C31 FINAL-C level-stop design scan (2-D, v = 0 section; the stop pair is prismatic in v).

Unit frame: pivot origin, u forward, w up. Leg pieces rotate into the truck frame by +theta (c30geo slot_void convention);
angles psi are measured FROM +w TOWARD +u (aft horizontal = -90).

Level heel (FINAL-C C2 design target): a radial bar on the leg, |v| <= LUG_W/2, lower face = the leg stop face, radial about the
pin in the HANGING-nominal state (flat-on-flat there); the truck stop face = a radial wall at psi_T, material on its -psi side.
Per state s = (du, dw) (leg offset vs the CAD datum) the bar in the truck frame is rot(+theta)(bar + (du, dw)).

Outputs per family / design: theta0 (T-highest contact), 0-deg stop-pair gap per T state, theta_H per H state, contact land
(radial extent with truck material behind the wall), the hidden check (bar inside the un-cut truck section at 0 deg in every T
state and at the climb pose in every H state), and the channel arc the bar's climb sweep needs vs the arc the section offers.
"""
import json
import math
import os
import sys

os.environ.setdefault("C31_K", "1.25")
import numpy as np  # noqa: E402
from shapely import affinity  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box as sbox  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import c31geo as C  # noqa: E402

G = C.G
A, AH, AR, TR = C.A, C.AH, C.AR, C.TR


# ------------------------------------------------------------------ play states (FINAL-C C2 / C4)
def states(fam, kind, n_du=3):
    """kind 'T' (table) or 'H' (hanging). Returns [(label, du, dw)] leg offsets vs the CAD datum."""
    out = []
    if fam == "body":
        dus = (-0.07, 0.0, 0.07)
        for c in (0.095, 0.155):
            for du in dus:
                r = math.sqrt(max(c * c - du * du, 0.0))
                dw = 0.125 - r if kind == "T" else 0.125 + r          # bore top on the pin top (T) / bottom (H)
                out.append((f"{kind} c{c:.3f} du{du:+.3f}", du, dw))
        return out
    if kind == "T":                                                  # wing: pin anywhere from the slot top to the slot bottom
        for c in (0.095, 0.155):
            for du in (-0.155, 0.0, 0.155):
                dmax = min(abs(du), c)
                r = math.sqrt(max(c * c - dmax * dmax, 0.0))
                for dw in np.linspace(-(0.125 + r), 0.225 + r, 5):
                    out.append((f"T c{c:.3f} du{du:+.3f} dw{dw:+.3f}", du if abs(du) <= c else math.copysign(c, du), float(dw)))
        return out
    for c in (0.095, 0.155):
        for du in (-0.07, 0.0, 0.07):
            r = math.sqrt(max(c * c - du * du, 0.0))
            out.append((f"H c{c:.3f} du{du:+.3f}", du, 0.225 + r))
    return out


H_NOM = {"wing": (0.0, 0.35), "body": (0.0, 0.25)}


# ------------------------------------------------------------------ 2-D truck section at v = 0 (no voids)
def circle(c, r, n=180):
    return Point(c).buffer(r, resolution=n // 4)


def truck_section(fam, u_p=C.U_P):
    v_f = C.V_FAM[fam]
    hp = AH - v_f
    tq = AR / math.sqrt(2)
    wf = C.KEEL
    keel = Polygon([(-(A - tq), AH - tq), (-(A - tq) + (AH - tq - wf), wf), ((A - tq) - (AH - tq - wf), wf),
                    (A - tq, AH - tq), (A, AH), (A, AH + AR), (-A, AH + AR), (-A, AH)])
    parts = [keel, circle((-A, AH), AR), circle((A, AH), AR)]
    brake = circle((-A, AH), C.BRAKE_R).intersection(sbox(-50, wf, u_p - C.BRAKE_AFT, 50))
    parts.append(brake)
    sec = unary_union(parts).difference(sbox(u_p + C.COR_START, -50, 50, 50))
    sec = affinity.translate(sec, -u_p, -hp)
    tyres = unary_union([circle((-A - u_p, AH - hp), TR), circle((A - u_p, AH - hp), TR)])
    return sec, tyres, dict(hp=hp, floor_w=wf - hp, rear_axle=(-A - u_p, AH - hp))


def rot_leg(g, th):
    """Leg piece into the truck frame at truck pitch th (deg): manifold rotate((0, th, 0)) on (u, w)."""
    t = math.radians(th)
    c, s = math.cos(t), math.sin(t)
    return affinity.affine_transform(g, [c, s, -s, c, 0, 0])


def place(g, du, dw, th):
    return rot_leg(affinity.translate(g, du, dw), th)


def dirv(psi):
    p = math.radians(psi)
    return np.array([math.sin(p), math.cos(p)])


def tang(psi):
    p = math.radians(psi)
    return np.array([math.cos(p), -math.sin(p)])          # +psi direction


# ------------------------------------------------------------------ heel bar and wall
def heel_bar(fam, phi_l, r_o, t=0.60):
    """Leg-frame bar: lower face = radial line at phi_l through the H-nominal pin centre, thickness t toward +psi."""
    p0 = np.array([0.0, -H_NOM[fam][1]])
    d, n = dirv(phi_l), tang(phi_l)
    a, b = p0, p0 + d * r_o
    return Polygon([tuple(a), tuple(b), tuple(b + n * t), tuple(a + n * t)]), (a, b)


def wall_region(psi_t, r_a, r_b, depth=45.0):
    """Annular sector r_a..r_b between psi_t - depth and psi_t (the truck side of the stop face)."""
    a = np.radians(np.linspace(psi_t - depth, psi_t, 40))
    outer = [(r_b * math.sin(x), r_b * math.cos(x)) for x in a]
    inner = [(r_a * math.sin(x), r_a * math.cos(x)) for x in a[::-1]]
    return Polygon(outer + inner)


def contact_angle(bar, wall, du, dw, lo=-40.0, hi=0.0, tol=0.005):
    """Largest theta <= hi (going negative) at which the placed bar touches the wall; None if no contact down to lo."""
    if place(bar, du, dw, hi).intersects(wall):
        return hi
    if not place(bar, du, dw, lo).intersects(wall):
        return None
    a, b = lo, hi
    while b - a > tol:
        m = 0.5 * (a + b)
        if place(bar, du, dw, m).intersects(wall):
            a = m
        else:
            b = m
    return 0.5 * (a + b)


def design(fam, phi_l, r_a, r_b, theta0=-3.5, t=0.60, r_o=None, verbose=False):
    """Set psi_T so the T-highest contact is theta0; evaluate the T gaps, theta_H, land, hidden and arc budget."""
    r_o = r_b + 0.05 if r_o is None else r_o
    bar, (fa, fb) = heel_bar(fam, phi_l, r_o, t)
    sec, tyres, si = truck_section(fam)
    psi_t = phi_l - 8.0
    for _ in range(4):
        wall = wall_region(psi_t, r_a, r_b)
        th = [contact_angle(bar, wall, du, dw) for _, du, dw in states(fam, "T")]
        thmax = max(x for x in th if x is not None)
        psi_t += theta0 - thmax
    wall = wall_region(psi_t, r_a, r_b)
    tst = states(fam, "T")
    gaps = [(lab, place(bar, du, dw, 0.0).distance(wall)) for lab, du, dw in tst]
    th_t = [contact_angle(bar, wall, du, dw) for _, du, dw in tst]
    hst = states(fam, "H")
    th_h = [(lab, contact_angle(bar, wall, du, dw)) for lab, du, dw in hst]
    # land: wall must be truck material over r_a..r_b, >= 0.20 thick behind the face
    behind = wall_region(psi_t, r_a, r_b, depth=math.degrees(0.20 / r_b))
    land_in = behind.intersection(sec).area / behind.area
    # hidden: bar (beyond the eye, r >= 1.9) inside the un-cut section at 0 deg (T) and at the climb pose (H)
    clip = Point(0, 0).buffer(1.9)
    climb = C.CLIMB[fam]
    hid0 = max(place(bar, du, dw, 0.0).difference(clip).difference(sec).area for _, du, dw in tst)
    out_air = []
    for th_air in (climb - 1.0, climb, climb + 1.0):
        for lab, du, dw in hst:
            g = place(bar, du, dw, th_air).difference(clip)
            ex = g.difference(sec)
            side = ex.difference(tyres)
            out_air.append((th_air, lab, ex.area, side.area, (g.difference(sec).bounds if not ex.is_empty else None)))
    air_max = max(x[2] for x in out_air)
    air_side = max(x[3] for x in out_air)
    # arc budget at r_b: section arc on the circle r_b (contiguous around the bar) vs the arc needed
    psis = np.arange(-180.0, 0.01, 0.1)
    inside = [sec.contains(Point(r_b * math.sin(math.radians(p)), r_b * math.cos(math.radians(p)))) for p in psis]
    run, best, cur = [], None, None
    for p, ins in zip(psis, inside):
        if ins:
            cur = (cur[0], p) if cur else (p, p)
        else:
            if cur:
                run.append(cur)
            cur = None
    if cur:
        run.append(cur)
    for r0 in run:
        if r0[0] <= phi_l <= r0[1]:
            best = r0
    h_max_dw = max(dw for _, du, dw in hst)
    up_face = phi_l + math.degrees(t / r_b)
    need_hi = up_face + math.degrees((h_max_dw - H_NOM[fam][1]) / r_b) + climb + 2.0
    res = dict(fam=fam, phi_l=phi_l, r_a=r_a, r_b=r_b, t=t, theta0=theta0, psi_t=round(psi_t, 3),
               delta=round(phi_l - psi_t, 3), gap0_min=round(min(g for _, g in gaps), 4),
               gap0_worst=min(gaps, key=lambda x: x[1])[0], thT_max=round(max(x for x in th_t if x is not None), 3),
               thH=[(lab, None if v is None else round(v, 3)) for lab, v in th_h],
               thH_range=(round(min(v for _, v in th_h if v is not None), 3), round(max(v for _, v in th_h if v is not None), 3)),
               land_r=(r_a, r_b), land_area=round((r_b - r_a) * C.LUG_W, 3), land_in_section=round(land_in, 3),
               hidden0_out_area=round(hid0, 4), air_out_area=round(air_max, 4), air_side_visible_area=round(air_side, 4),
               section_arc_at_rb=None if best is None else (round(best[0], 1), round(best[1], 1)),
               arc_needed_hi=round(need_hi, 1), wall_psi_floor_ok=bool(land_in > 0.98))
    res["pass_T"] = res["gap0_min"] >= 0.20
    res["pass_H"] = all(v is not None and -14.0 <= v <= -3.0 for _, v in th_h)
    res["pass_area"] = res["land_area"] >= 0.6 and res["land_in_section"] > 0.98
    res["hidden_0"] = res["hidden0_out_area"] < 1e-4
    res["hidden_air"] = res["air_out_area"] < 1e-4
    return res


def required_ra(d, r_b, theta0=-3.5, gap=0.20):
    """Closed form: faces parallel in H-nominal, the T-highest face offset d toward the wall; contact first at r_b."""
    delta = abs(theta0) + math.degrees(math.asin(d / r_b))
    return (gap + d) / math.sin(math.radians(delta)), delta


if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else None
    rows = []
    print("closed form (faces parallel in H-nom; d = T-highest normal offset): r_a needed for gap 0.20 CAD, land >= 0.47")
    for fam, d in (("wing", 0.645), ("body", 0.29)):
        for rb in (3.4, 3.9, 4.0, 4.4, 4.6, 4.8, 5.0, 5.2):
            ra, de = required_ra(d, rb)
            print(f"  {fam} d {d:.3f} r_b {rb:.2f}: delta {de:6.2f}  r_a >= {ra:.3f}  land {rb - ra:+.3f}  area {(rb - ra) * C.LUG_W:+.3f}")
    grid = {"wing": [(-90, 4.0, 4.6), (-96, 4.47, 5.0), (-100, 4.47, 5.0), (-104, 4.47, 5.0), (-100, 3.4, 4.0),
                     (-100, 3.82, 4.4), (-100, 4.6, 5.2), (-96, 4.0, 4.6)],
            "body": [(-90, 3.4, 4.0), (-96, 3.87, 4.4), (-100, 3.87, 4.4), (-104, 3.87, 4.4), (-100, 3.4, 3.9)]}
    for fam, g in grid.items():
        for phi, ra, rb in g:
            r = design(fam, phi, ra, rb)
            rows.append(r)
            print(f"{fam} phi_l {phi:6.1f} land r {ra:.2f}-{rb:.2f}: psi_T {r['psi_t']:8.2f} delta {r['delta']:6.2f} | "
                  f"T gap0 min {r['gap0_min']:.3f} ({'PASS' if r['pass_T'] else 'FAIL'}) | theta_H {r['thH_range']} "
                  f"({'PASS' if r['pass_H'] else 'FAIL'}) | land {r['land_area']:.3f} mm2 in-section {r['land_in_section']:.2f} "
                  f"({'PASS' if r['pass_area'] else 'FAIL'}) | hidden 0deg out {r['hidden0_out_area']:.3f} | air out "
                  f"{r['air_out_area']:.3f} side-visible {r['air_side_visible_area']:.3f} | arc@rb {r['section_arc_at_rb']} need hi "
                  f"{r['arc_needed_hi']}")
    if out_path:
        with open(out_path, "w") as f:
            json.dump(rows, f, indent=1, default=str)


# ------------------------------------------------------------------ C4 climb stop (2-D scan, v = 0 section)
def contact_up(bar, wall, du, dw, lo=0.0, hi=80.0, tol=0.005, step=0.5):
    """Smallest theta >= lo (truck nose-up) at which the placed bar touches the wall (stepped, then bisected); None if none."""
    if place(bar, du, dw, lo).intersects(wall):
        return lo
    a = lo
    while a < hi:
        b = min(a + step, hi)
        if place(bar, du, dw, b).intersects(wall):
            while b - a > tol:
                m = 0.5 * (a + b)
                if place(bar, du, dw, m).intersects(wall):
                    b = m
                else:
                    a = m
            return 0.5 * (a + b)
        a = b
    return None


def climb_bar(fam, phi_c, r_a, r_b, t=0.50):
    """Leg-frame radial bar: LEADING (+psi) face on the radial line phi_c through the H-nominal pin centre, r_a..r_b,
    thickness t toward -psi (flat-on-flat with a radial truck wall in the CAD-nominal hanging state)."""
    p0 = np.array([0.0, -H_NOM[fam][1]])
    d, n = dirv(phi_c), tang(phi_c)
    a, b = p0 + d * r_a, p0 + d * r_b
    return Polygon([tuple(a), tuple(b), tuple(b - n * t), tuple(a - n * t)])


def climb_wall(psi_t, r_a, r_b, depth=25.0):
    a = np.radians(np.linspace(psi_t, psi_t + depth, 40))
    outer = [(r_b * math.sin(x), r_b * math.cos(x)) for x in a]
    inner = [(r_a * math.sin(x), r_a * math.cos(x)) for x in a[::-1]]
    return Polygon(outer + inner)


def climb_design(fam, phi_c, r_a, r_b, t=0.50, target=None, th_low=-14.5):
    """psi_T set so the CAD-nominal hanging state (c 0.125, du 0) touches at exactly CLIMB; then theta_c per H state,
    the [52, 54] / [6, 8] band (+-1.0) and the +-1.5 band, the wall inside the un-cut section (hidden) or in the corridor,
    and the bar inside section / tyres over its travel [th_low, climb] (2-D side projection)."""
    climb = C.CLIMB[fam] if target is None else target
    bar = climb_bar(fam, phi_c, r_a, r_b, t)
    sec, tyres, si = truck_section(fam)
    nom = (0.0, 0.225 + 0.125) if fam == "wing" else (0.0, 0.125 + 0.125)
    psi_t = phi_c + climb
    for _ in range(5):
        wall = climb_wall(psi_t, r_a - 0.05, r_b + 0.05)
        th = contact_up(bar, wall, nom[0], nom[1])
        if th is None:
            return None
        psi_t += th - climb
    wall = climb_wall(psi_t, r_a - 0.05, r_b + 0.05)
    th_n = contact_up(bar, wall, *nom)
    if th_n is None:
        return None
    hst = states(fam, "H")
    th_h = [(lab, contact_up(bar, wall, du, dw)) for lab, du, dw in hst]
    vals = [v for _, v in th_h if v is not None]
    behind = climb_wall(psi_t, r_a, r_b, depth=math.degrees(0.25 / r_b))
    wall_in_sec = behind.intersection(sec).area / behind.area
    wall_side_vis = behind.difference(sec).difference(tyres).area
    # bar visibility over its travel (side projection): outside section and outside the tyre discs
    vis, out = 0.0, 0.0
    for th_p in list(np.arange(th_low, climb + 0.01, 2.5)) + [0.0, climb]:
        for lab, du, dw in (states(fam, "T") if abs(th_p) < 1e-9 else hst):
            g = place(bar, du, dw, th_p)
            ex = g.difference(sec)
            out = max(out, ex.area)
            vis = max(vis, ex.difference(tyres).area)
    res = dict(fam=fam, phi_c=phi_c, r_a=r_a, r_b=r_b, t=t, psi_t=round(psi_t, 3), th_nom=round(th_n, 3),
               thH=[(lab, None if v is None else round(v, 3)) for lab, v in th_h],
               band=(round(min(vals), 3), round(max(vals), 3)) if vals else None,
               land_area_lug=round((r_b - r_a) * C.LUG_W, 3), wall_in_section=round(wall_in_sec, 3),
               wall_side_visible=round(wall_side_vis, 4), bar_out_area=round(out, 4), bar_side_visible=round(vis, 4),
               wall_centroid=tuple(round(x, 3) for x in behind.centroid.coords[0]))
    lo1, hi1 = climb - 1.0, climb + 1.0
    res["pass_band_1"] = bool(vals) and len(vals) == len(th_h) and lo1 <= min(vals) and max(vals) <= hi1
    res["pass_band_15"] = bool(vals) and len(vals) == len(th_h) and climb - 1.5 <= min(vals) and max(vals) <= climb + 1.5
    return res
