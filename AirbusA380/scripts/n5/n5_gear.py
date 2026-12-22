"""N5 (1:250) main gear: n5_bogie(), n5_leg() for WR/BR (right hand; left = mirror Y), per N5-lead-ruling C/D/E.

Frames: aircraft X aft, Y starboard, Z up, table Z = 0. Bogie frame: origin at the bore centre, level, x aft, z up.
Pivot convention: +phi = front axle low (gravity side, onto the stop); front-up = negative phi.
"""
import numpy as np
import manifold3d as md
import shapely as sh
import sys as _s; from pathlib import Path as _P; _s.path.append(str(_P(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c3_detail import arr, box, union

K = 1.45460
SEG = 96
ZP = 4.20            # bore centre at level on the table (pin on bore bottom)
AXZ = -1.40          # axle Z 2.80
BEAM_Z = (-2.00, -0.80)
TYRE_R, TYRE_W, TYRE_CH = 2.80, 2.12, .22
HUB_D, HUB_T = 2.90, .20
LUG_T, LUG_R = 1.40, 1.45
YOKE_Z = 5.85        # crotch underside (>= lug top 5.65 + 0.15)
SPEC = dict(
    WR=dict(strut=(134.30, 24.912), dstrut=1.88, axles=[130.90, 137.70], off=[2.70, 2.70], d=1.05, stop=18.0, L=3.0,
            shoulder=14.30, axle_d=1.10, tenon=3.10),   # tenon 3.10: 0.60 boss wall under the sloped wing skin (n5_wing)
    BR=dict(strut=(147.90, 10.528), dstrut=1.90, axles=[140.604, 147.404, 154.204], off=[3.06, 3.10, 3.06], d=1.00,
            stop=13.5, L=4.0, shoulder=8.256, axle_d=1.10, tenon=3.50),  # BR shoulder = land Z from n5_body (OML min under r1.50 + 0.30)
)
# bearing variants (ruling C and fallbacks F1, F4); throat = pin - 0.15 capture
BEARING = dict(base=dict(pin=1.40, bore=1.70, throat=1.25), F1=dict(pin=1.40, bore=1.65, throat=1.25),
               F4=dict(pin=1.20, bore=1.50, throat=1.05))
# fork (leg printed on its side, bed = outboard cheek face): faces on the 0.20/0.12 layer grid (deviation D1)
# FLOOR (ruling J): FIXED LEVEL bogies. Square key bar 1.40 integral on the leg, up-open notch 1.50 in the lug,
# glued at phi = 0 (two colours kept: a one-body alloy+charcoal unit breaks the 0-colour-change gear cap; ruling F rejects it).
FIXED = dict(bar=1.40, notch=1.50)
FORK = dict(ruled=dict(inner=.85, out_bed=1.35, out_top=1.35), grid=dict(inner=.78, out_bed=1.34, out_top=1.26))


def disc(r, c=(0, 0), q=32):
    return sh.Point(*c).buffer(r, quad_segs=q)


def cs(poly):
    polys = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    cont = []
    for p in polys:
        cont.append(np.asarray(p.exterior.coords)[:-1][::1 if p.exterior.is_ccw else -1])
        for i in p.interiors:
            cont.append(np.asarray(i.coords)[:-1][::-1 if i.is_ccw else 1])
    return md.CrossSection(cont, md.FillRule.EvenOdd)


def prism_xz(poly, y0, y1):
    """extrude an (x, z) polygon over y0..y1 (det +1 map)."""
    m = md.Manifold.extrude(cs(poly), y1-y0)
    return m.transform(np.array([[1., 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]]))


def cyl_y(x, z, r, y0, y1, seg=SEG):
    m = md.Manifold.cylinder(y1-y0, r, r, seg)
    return m.transform(np.array([[1., 0, 0, x], [0, 0, 1, y0], [0, -1, 0, z]]))


def cyl_z(x, y, r, z0, z1, seg=SEG):
    return md.Manifold.cylinder(z1-z0, r, r, seg).translate((x, y, z0))


def rod(a, b, r, seg=24):
    s = md.Manifold.sphere(r, seg)
    return md.Manifold.batch_hull([s.translate(tuple(a)), s.translate(tuple(b))])


def rot_y(phi):
    """rotation for +phi = front (−x) low: x' = x cos − z sin, z' = x sin + z cos."""
    c, s = np.cos(np.deg2rad(phi)), np.sin(np.deg2rad(phi))
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def pose(m, phi, centre):
    R = rot_y(phi)
    return m.transform(np.c_[R, np.asarray(centre, float)])


def tyre(xa, yc, z, outer_sign):
    w, r, ch = TYRE_W/2, TYRE_R, TYRE_CH
    prof = sh.Polygon([(0, -w), (r-ch, -w), (r, -w+ch), (r, w-ch), (r-ch, w), (0, w)])
    t = md.Manifold.revolve(cs(prof), SEG)          # axis Z, profile y -> z
    t = t.transform(np.array([[1., 0, 0, xa], [0, 0, 1, yc], [0, -1, 0, z]]))
    yo = yc+outer_sign*w
    hub = cyl_y(xa, z, HUB_D/2, yo-HUB_T if outer_sign > 0 else yo-1, yo+1 if outer_sign > 0 else yo+HUB_T)
    return t - hub


def lug_profile(b):
    """(x, z) lug section about the bore centre: R1.45 boss to the beam, bore, aft mouth: horizontal throat of
    width `throat` from the bore to the lip, upper wall flaring 45 deg up beyond the throat, floor below."""
    rb, w = b["bore"]/2, b["throat"]/2
    outer = sh.union_all([disc(LUG_R), sh.box(-LUG_R, BEAM_Z[1]-.4, LUG_R, 0)])
    xl = np.sqrt(rb**2-w**2)
    mouth = sh.Polygon([(0, -w), (6, -w), (6, w+6-xl), (xl, w), (0, w)])
    return outer.difference(disc(rb)).difference(mouth)


def lug_profile_fixed(fx=FIXED):
    """(x, z) lug section, bar centre origin: R1.45 boss to the beam, square notch open upward, floor at -bar/2."""
    outer = sh.union_all([disc(LUG_R), sh.box(-LUG_R, BEAM_Z[1]-.4, LUG_R, 0)])
    w = fx["notch"]/2
    return outer.difference(sh.box(-w, -fx["bar"]/2, w, 3))


def n5_bogie(h, b=BEARING["base"], beam_hw=.50, xp=None, fixed=None):
    """bogie in its own frame (bore centre origin). Axle x relative to the pivot xp."""
    S = SPEC[h]
    xs = np.array(S["axles"])-xp
    parts = []
    for xa, off in zip(xs, S["off"]):
        for s in (1, -1):
            parts.append(tyre(xa, s*off, AXZ, s))
        parts.append(cyl_y(xa, AXZ, S["axle_d"]/2, -max(S["off"]), max(S["off"])))
    aft = max(S["L"]+.65, xs.max()+.55)
    parts.append(box((xs.min()-.55, -beam_hw, BEAM_Z[0]), (aft, beam_hw, BEAM_Z[1])))
    parts.append(prism_xz(lug_profile(b) if fixed is None else lug_profile_fixed(fixed), -LUG_T/2, LUG_T/2))
    return union(parts)


def mass_props(m):
    v, f = arr(m)
    t = v[f]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))/6
    return vol.sum(), (vol[:, None]*(t.sum(1)/4)).sum(0)/vol.sum()


def pivot_x(h, b=BEARING["base"], d=None):
    """pivot X = bogie CAD CG + d (CG of the finished bogie, iterated: the lug/beam move with the pivot)."""
    S = SPEC[h]
    d = S["d"] if d is None else d
    xp = float(np.mean(S["axles"]))+d
    for _ in range(4):
        m = n5_bogie(h, b, xp=xp)
        _, cg = mass_props(m)
        xp_new = xp+cg[0]+d
        if abs(xp_new-xp) < 1e-4:
            break
        xp = xp_new
    m = n5_bogie(h, b, xp=xp)
    vol, cg = mass_props(m)
    return xp, vol, cg


def seat_centre(pin_c, c, beta=15.):
    """gravity-seated bore centre: pin centre + c along gravity (body frame, nose-up beta)."""
    g = np.array([np.sin(np.deg2rad(beta)), 0, -np.cos(np.deg2rad(beta))])
    return np.asarray(pin_c, float)+c*g


def n5_leg(h, b=BEARING["base"], xp=None, fork="grid", door_y=None, stop=None, c_seat=None, fixed=None):
    """right-hand leg in aircraft frame: strut, yoke, cheeks, integral pin, trimmer rod + pad (the one stop),
    WR door + side stay, BR cuff, tenon. Returns (leg, info)."""
    S = SPEC[h]
    X, Y = S["strut"]
    F = FORK[fork]
    rp, rb = b["pin"]/2, b["bore"]/2
    c0 = rb-rp
    if fixed is None:
        pin_c = np.array([xp, Y, ZP-c0])
        parts = [cyl_y(xp, ZP-c0, rp, Y-F["inner"]-.02, Y+F["inner"]+.02)]
        # cheeks: column around the pin up to the yoke, bottom arc r = rp + 0.05
        rc = rp+.05
        ch = sh.union_all([disc(rc, (xp, ZP-c0)), sh.box(xp-rc, ZP-c0, xp+rc, YOKE_Z+.3)])
    else:                                              # square key bar, centre = bogie frame origin at level
        c0 = 0.
        hb = fixed["bar"]/2
        pin_c = np.array([xp, Y, ZP])
        parts = [prism_xz(sh.box(xp-hb, ZP-hb, xp+hb, ZP+hb), Y-F["inner"]-.02, Y+F["inner"]+.02)]
        rc = fixed["notch"]/2+.05
        ch = sh.box(xp-rc, ZP-hb-.05, xp+rc, YOKE_Z+.3)
    parts += [prism_xz(ch, Y+F["inner"], Y+F["out_bed"]), prism_xz(ch, Y-F["out_top"], Y-F["inner"])]
    # yoke (crotch) above the lug
    rs = S["dstrut"]/2
    yk = box((min(X-rs, xp-rc), Y-F["out_top"], YOKE_Z), (xp+rc+.35, Y+F["out_bed"], YOKE_Z+.75))
    parts.append(yk)
    parts.append(cyl_z(X, Y, rs, YOKE_Z+.2, S["shoulder"]))
    # trimmer rod + pad: pad face = beam top at the gravity-seated stop
    stop = S["stop"] if stop is None else stop
    B = seat_centre(pin_c, c0 if c_seat is None else c_seat)
    if fixed is not None:                              # no stop: the trimmer rod ends on the beam-side pad at level + 0.30
        stop, B = 0., pin_c+np.array([0, 0, .30])
    L = S["L"]
    padb = box((L, -.45, BEAM_Z[1]), (L+.50, .45, BEAM_Z[1]+.70))
    pad = pose(padb, stop, (B[0], Y, B[2]))
    top = rot_y(stop)@np.array([L+.25, 0, BEAM_Z[1]+.70])+np.array([B[0], Y, B[2]])
    parts += [pad, rod((xp+rc+.15, Y, YOKE_Z+.45), top-np.array([0, 0, .15]), .425)]
    if h == "BR":
        cuff = cyl_z(X, Y, 1.20, 5.50, 6.70) - box((xp-2.5, Y-F["inner"], 0), (xp+2.5, Y+F["inner"], YOKE_Z))
        parts.append(cuff)
    if h == "WR":
        dy = (25.452, 26.252) if door_y is None else door_y
        door = sh.Polygon([(132.5, 7.3), (133.0, 6.8), (136.0, 6.8), (136.5, 7.3), (136.5, 14.3), (132.5, 14.3)])
        parts.append(prism_xz(door, *dy))
        if dy[0] > Y+rs-.3:                            # ruled door barely touches the strut: two links
            for z in (8.0, 12.5):
                parts.append(box((X-.4, Y, z), (X+.4, dy[0]+.05, z+.6)))
        parts.append(rod((X, 24.9, 7.5), (X, 19.5, 13.0), .425))
        parts.append(cyl_z(X, 19.5, .80, 11.9, 13.05))          # glued pad: trimmed to the n5 wing skin at assembly
    # tenon 1.60 (X) x 2.20 (Y) x 3.50 with a 0.40 x 45 deg chamfer at the inboard-forward edge (inboard = -Y)
    zt = S["shoulder"]
    # A2 (conductor variant): the 0.10 station shift is on the LEG side - tenon centre 0.10 AFT of the strut, so the
    # tenon pushed against the socket aft wall (glue datum) puts the strut on the ruled station. Chamfer stays 0.40
    # (A2 0.65 socket fill failed the fb14 topology gate -> announced fallback).
    TO = float(__import__("os").environ.get("N5_TENON_AFT", ".10"))
    ten = prism_xz(sh.box(X-.80+TO, zt-.01, X+.80+TO, zt+S.get("tenon", 3.50)), Y-1.10, Y+1.10)
    cham = md.Manifold.cube((.80, .80, 5.)).rotate((0, 0, 45)).translate((X-.80+TO, Y-1.10-.5657, zt-.5))
    ten = ten - cham
    parts.append(ten)
    if h == "BR":
        # socket collar seats on the land. N5 G9 deposited: the P1 counterbore (r1.50) wall deposits up to 0.148 inside
        # CAD at the INBOARD rim only -> inboard half r1.30, outboard half r1.40 (kit value; also keeps the print-pose
        # bed datum so the tenon Y faces stay on the same layer boundaries).
        col = cyl_z(X, Y, 1.40, 7.75, zt) ^ box((X-2, Y, 7.7), (X+2, Y+2, zt+.01))
        parts.append(col + cyl_z(X, Y, 1.30, 7.75, zt))
        parts.append(cyl_z(X, Y, S["dstrut"]/2, 6.60, 7.80))
    else:
        parts.append(box((132.5, dy[0], 13.6), (136.5, Y+rs, zt)))        # door top land / shoulder plate
    leg = union(parts)
    return leg, dict(pin_c=pin_c.tolist(), seat=B.tolist(), c0=c0, stop=stop, L=L, fork=F)


def mirror_y(m):
    return m.mirror((0, 1, 0))
