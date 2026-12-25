"""C30 geometry kernel (manifold3d): 1:200 scale constants, J1 hex key + receiver + sleeve, pitching main trucks (truck30),
side-down legs with pivot eye (leg30), fixed nose gear (nose30), airframe gear-socket recut (socket30) and the sweep helpers
used by gates G6/G7. Importable from the c25 venv and from Blender (sys.path gets pylib313 for manifold3d).

Frames
  aircraft (C30, "z200"): C29 coordinates x S about the C29 origin; x aft, y starboard, z up.
  unit frame (u, v, w): origin at the pivot P (mains) or nose axle; u FORWARD (= -x), v OUTBOARD (= o*y, o = sign(y),
  nose o = +1), w up.  to_aircraft() maps unit -> aircraft.
Ruling: c30-ruling.txt Part Z (Z1, Z3, Z5) with Part X settlements X1, X2, X3, X8, X10.
"""
import json
import math
import os
import sys

# C31b: the C30 scratch pylib313 is gone; C31_PYLIB (optional) adds a manifold3d site dir (Blender's Python), else the venv's own.
if os.environ.get("C31_PYLIB"):
    sys.path.append(os.environ["C31_PYLIB"])
import manifold3d as md  # noqa: E402
import numpy as np  # noqa: E402

M, CS = md.Manifold, md.CrossSection
K = float(__import__("os").environ.get("C31_K", "1.0"))   # C31 Z1: model factor vs 1:200 (1.25 = 1:160); 1.0 reproduces C30 exactly
S = 1.766575 * K                   # C29 -> C30 (1:250 -> 1:200 about the C29 origin); C31: x K
X_CUT = 119.5 * S                  # 211.1057125 (X10)
FORE_TRIM = 0.03641                # X4: trim the fore part's lowest point
KEY_Z = float(__import__("os").environ.get("C31_KEY_Z", "33.16" if abs(K - 1.25) < 1e-9 else str(27.21 * K)))   # J1 male centre; C31 FINAL-J J-9c: 33.16 = barrel mid at the seam (control 34.0125)
# C31b D-C31b-KEY1W: the offset key (brief part B, KEY_Y +1.5) is superseded - an offset of a centrally symmetric key re-seats when
# rolled 180 deg and slid 2 x KEY_Y sideways.  The key is centred again (KEY_Y 0.0 = C30 / C31) and made one-way by its own shape:
# an asymmetric octagon with a wide top flat KEY_TOP_FLAT (below).  KEY_Y stays a knob for controls only.
KEY_Y = float(os.environ.get("C31_KEY_Y", "0.0"))
Q = 96                             # circle segments

# ---------------------------------------------------------------- generic helpers
def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def union(parts):
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return M.batch_boolean(parts, md.OpType.Add) if len(parts) > 1 else (parts[0] if parts else M())


def cyl_y(r, u, w, v0, v1, q=Q):
    """Cylinder with axis along v (unit frame y)."""
    return _cyl_y(r, u, w, v0, v1, q)


def _cyl_y(r, u, w, v0, v1, q):
    # M.cylinder is along +z from 0..h; rotate +90 about x maps +z -> -y, so build then shift.
    c = M.cylinder(v1 - v0, r, quality=q).rotate((90, 0, 0))     # occupies y in [-(h), 0]
    return c.translate((u, v1, w))


def cyl_z(r, u, v, w0, w1, q=Q):
    return M.cylinder(w1 - w0, r, quality=q).translate((u, v, w0))


def prism_y(poly_uw, v0, v1):
    """Extrude a CCW polygon in the (u, w) plane along v from v0 to v1."""
    cs = CS([np.asarray(poly_uw, float)])
    e = cs.extrude(v1 - v0)                       # polygon in xy, extruded along z
    # map (x, y, z) -> (u=x, v=z, w=y): rotate so that y->z and z->y (mirror), fix orientation via transform
    m = e.transform(((1., 0., 0., 0.), (0., 0., 1., 0.), (0., 1., 0., 0.)))   # det -1 -> manifold flips winding
    return m.translate((0, v0, 0))


def prism_x(poly_yz, x0, x1, scale_top=1.0):
    cs = CS([np.asarray(poly_yz, float)])
    e = cs.extrude(x1 - x0, scale_top=(scale_top, scale_top))
    return e.transform(((0., 0., 1., x0), (1., 0., 0., 0.), (0., 1., 0., 0.)))


def circle_pts(r, c=(0, 0), n=Q, a0=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + a0
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def ccw(p):
    p = np.asarray(p, float)
    a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if a > 0 else p[::-1]


def to_aircraft(m, x0, y0, z0, o):
    """unit (u fwd, v outboard, w up) -> aircraft (x = x0 - u, y = y0 + o v, z = z0 + w)."""
    return m.transform(((-1., 0., 0., x0), (0., float(o), 0., y0), (0., 0., 1., z0)))


def from_aircraft_pts(p, x0, y0, z0, o):
    p = np.asarray(p, float)
    return np.column_stack([x0 - p[:, 0], o * (p[:, 1] - y0), p[:, 2] - z0])


def mesh_arrays(m):
    t = m.to_mesh()
    return np.asarray(t.vert_properties[:, :3], float), np.asarray(t.tri_verts, np.int64)


def from_arrays(v, f):
    return M(md.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))


# ---------------------------------------------------------------- J1 hex key (X3 / Z3)
KEY_W, KEY_H, KEY_FLAT, KEY_VFLAT = 14.0, 17.2, 0.8, 4.0
KEY_LEN, KEY_LEAD, KEY_ROOT = 18.0, 0.8, 2.0
REC_GAP, REC_DEPTH, REC_RELIEF, VENT_D = 0.10, 19.8, 0.6, 1.2
# C31b D-C31b-KEY1W: asymmetric octagon - flat top KEY_TOP_FLAT 12.0, pointed underneath (bottom flat KEY_FLAT 0.8 on the enforcer),
# 45 deg flanks, vertical flats z -2.0 .. +7.6 about KEY_Z.  Not congruent to itself under a 180 deg roll plus any translation, so the
# fore half goes in one way only.  K 1.0 (C30) and C31_KEY_TOP_FLAT=0.8 (the main C31 legacy bytes) keep the symmetric KEY_FLAT top.
KEY_TOP_FLAT = float(os.environ.get("C31_KEY_TOP_FLAT", "12.0" if abs(K - 1.25) < 1e-9 else str(KEY_FLAT)))
REC_TOP_RELIEF_HW = KEY_TOP_FLAT / 2 + 0.15        # top relief y +-6.15 (C31 +-0.55 = KEY_FLAT / 2 + 0.15), same z b-0.2 .. b+REC_RELIEF
SLEEVE_OFF, SLEEVE_WEB, SLEEVE_LEN = 1.5, 1.2, 21.6
# C31b D-C31b-G5UB (a): 100 % floor pad under the receiver floor. Bambu's ensure-vertical-shell projects the 3 pocket-floor perimeters
# (+-1.8 about the key) 5 courses down to the course just under the V tip (+-1.05) and that "Floating vertical shell" then spans the 15 %
# grid (G5 key unbacked 6.25 at KEY_Y +1.5; 3.98 at KEY_Y 0 by infill phase).  The pad is a vertical-sided 100 % block |y - KEY_Y| <=
# SLEEVE_PAD_HW from SLEEVE_PAD_DZ below the sleeve profile bottom up to where the 45 deg flank reaches the pad width.  Modifier only (no
# CAD / skin change).  Default on for the C31b offset key (K 1.25, KEY_Y != 0); 0 keeps the C30 / main C31 bytes (C31_SLEEVE_PAD=0).
# 2.0 covers the found span (+-1.79, X_CUT+1.38..+17.7) end to end; 2.4 left one floating 0.228 gap-infill sliver at the vent perimeters
# (run25/26, P2 Fuselage_Aft); trials run27 a (2.4, x<=17) / b (2.0 full) / c (2.0, x<=17) all pass; b chosen (whole span, one knob).
# D-C31b-KEY1W: the pad stays +-2.0 for the C31b key; its default follows the C31b key (K 1.25, KEY_TOP_FLAT != KEY_FLAT), not KEY_Y.
SLEEVE_PAD_HW = float(os.environ.get("C31_SLEEVE_PAD", "2.0" if abs(K - 1.25) < 1e-9 and abs(KEY_TOP_FLAT - KEY_FLAT) > 1e-9 else "0.0"))
SLEEVE_PAD_DZ = 1.2
SLEEVE_PAD_X1 = float(os.environ.get("C31_SLEEVE_PAD_X1", "0")) or None     # pad aft end, mm aft of the seam (None = sleeve length)


def hex_profile(w=KEY_W, h=KEY_H, flat=KEY_FLAT, off=0.0, top=None):
    """(y, z) octagon: 45 deg flanks, bottom flat `flat`, top flat `top` (C31b KEY_TOP_FLAT, scaled with w for other widths; the C30 /
    C31 symmetric key has top == flat), vertical flats from -(h/2 - (w/2 - flat/2)) to +(h/2 - (w/2 - top/2)) ... mitre offset (every
    edge out by `off`; flat half-widths and vertical-flat ends move by off * tan 22.5)."""
    if top is None:
        top = KEY_TOP_FLAT * w / KEY_W if abs(KEY_TOP_FLAT - KEY_FLAT) > 1e-12 else flat
    a, b, f, t = w / 2, h / 2, flat / 2, top / 2
    zf = b - (a - f)                              # bottom vertical-flat end (2.0 for the ruled key)
    zt = b - (a - t)                              # top vertical-flat end (7.6 for the C31b key; 2.0 symmetric)
    p = np.array([(-a, -zf), (-f, -b), (f, -b), (a, -zf), (a, zt), (t, b), (-t, b), (-a, zt)])
    if off:
        # mitre offset of a convex octagon with 45/90 deg corners: every edge moves out by `off`
        k = off * math.tan(math.radians(22.5))
        a2, b2, f2, zf2, t2, zt2 = a + off, b + off, f + k, zf + k, t + k, zt + k
        p = np.array([(-a2, -zf2), (-f2, -b2), (f2, -b2), (a2, -zf2), (a2, zt2), (t2, b2), (-t2, b2), (-a2, zt2)])
    return ccw(p)


def hex_vflat(w=KEY_W, h=KEY_H, flat=KEY_FLAT, top=None):
    """(bottom, top) vertical-flat ends about the key centre: (-2.0, +7.6) for the C31b key, (-2.0, +2.0) symmetric."""
    p = np.asarray(hex_profile(w, h, flat, top=top))
    za = sorted(p[np.isclose(np.abs(p[:, 0]), w / 2)][:, 1])
    return float(za[0]), float(za[-1])


def hex_section_props(w=KEY_W, h=KEY_H, top=None):
    """area and section moduli Sx (bending about the horizontal centroid axis), Sy (vertical) of the key octagon, about the CENTROID
    with the true extreme fibre (D-C31b-KEY1W: the profile is asymmetric; equal to the old h/2, w/2 form for the symmetric key)."""
    from shapely.geometry import Polygon
    p = Polygon(hex_profile(w, h, top=top))
    cx, cz = p.centroid.x, p.centroid.y
    c = np.asarray(p.exterior.coords)
    y, z = c[:, 0] - cx, c[:, 1] - cz
    a = y[:-1] * z[1:] - y[1:] * z[:-1]
    iyy = np.sum((z[:-1] ** 2 + z[:-1] * z[1:] + z[1:] ** 2) * a) / 12
    izz = np.sum((y[:-1] ** 2 + y[:-1] * y[1:] + y[1:] ** 2) * a) / 12
    return dict(area=p.area, Sx=abs(iyy) / np.abs(z).max(), Sy=abs(izz) / np.abs(y).max(), centroid_z=cz)


def key_male(x0=X_CUT, zc=KEY_Z, w=KEY_W, h=KEY_H, length=KEY_LEN, neck=None, yc=None):
    """Integral male: from x0 - 0.05 (overlap into the fore butt) aft to x0 + length, + 0.8 x 45 deg lead."""
    prof = hex_profile(w, h)
    body = prism_x(prof, x0 - 0.05, x0 + length)
    sc = (min(w, h) - 2 * KEY_LEAD) / min(w, h)
    lead = prism_x(prof, x0 + length - 1e-4, x0 + length + KEY_LEAD, scale_top=sc)
    m = union([body, lead])
    if neck is not None:                          # G12 control: a 1.0 mm long neck at x0 + neck (Sx ~190)
        xs, ws = neck
        m = m - (prism_x(hex_profile(w + 2, h + 2), x0 + xs, x0 + xs + 1.0) - prism_x(hex_profile(ws[0], ws[1]), x0 + xs - .01, x0 + xs + 1.01))
    return m.translate((0, KEY_Y if yc is None else yc, zc))


def receiver_void(x0=X_CUT, zc=KEY_Z, gap=REC_GAP, depth=REC_DEPTH, vent_to_z=None, yc=None):
    yc = KEY_Y if yc is None else yc
    prof = hex_profile(off=gap)
    b = KEY_H / 2 + gap
    v = [prism_x(prof, x0 - 0.05, x0 + depth).translate((0, yc, zc)),
         box(x0 - 0.05, x0 + depth, yc - 0.55, yc + 0.55, zc - b - REC_RELIEF, zc - b + 0.2),     # relief under the bottom flat
         box(x0 - 0.05, x0 + depth, yc - REC_TOP_RELIEF_HW, yc + REC_TOP_RELIEF_HW, zc + b - 0.2, zc + b + REC_RELIEF)]   # over the top flat
    if vent_to_z is not None:                     # O1.2 vent from the pocket floor down through the belly
        v.append(cyl_z(VENT_D / 2, x0 + depth - 0.9, yc, vent_to_z - 1.0, zc - b + 0.1, q=32))
    return union(v)


def v_bottom(prof, web=SLEEVE_WEB):
    """Replace the bottom flat of an offset octagon by a 45 deg V that closes onto the web width (no ledge over the web)."""
    p = np.asarray(prof, float)
    zb = p[:, 1].min(); f = p[p[:, 1] < zb + 1e-6][:, 0].max()
    if f <= web / 2:
        return p
    from shapely.geometry import Polygon
    vee = Polygon([(-f, zb + 1e-3), (-web / 2, zb - (f - web / 2)), (web / 2, zb - (f - web / 2)), (f, zb + 1e-3)])
    u = Polygon(p).union(vee).simplify(1e-5)
    return ccw(np.asarray(u.exterior.coords)[:-1])


def sleeve_mod(x0=X_CUT, zc=KEY_Z, keel_z=None, length=SLEEVE_LEN, start=None, yc=None):
    """100 % infill modifier: receiver profile + 1.5 (mitre; 45 deg V bottom) + 1.2 web from the bottom vertex to the keel."""
    yc = KEY_Y if yc is None else yc
    s0 = x0 if start is None else start
    prof = hex_profile(off=REC_GAP + SLEEVE_OFF)
    if keel_z is not None:
        prof = v_bottom(prof)                     # Z3 "45 deg V bottom" onto the 1.2 web
    parts = [prism_x(prof, s0, x0 + length).translate((0, yc, zc))]
    if keel_z is not None:
        bz = zc - KEY_H / 2 - REC_GAP - SLEEVE_OFF
        parts.append(box(s0, x0 + length, yc - SLEEVE_WEB / 2, yc + SLEEVE_WEB / 2, keel_z, bz + 0.5))
        if SLEEVE_PAD_HW > 0:                     # D-C31b-G5UB (a) floor pad (flank reaches +-PAD at bz + PAD - flat half-width)
            fhw = _flat_hw(hex_profile(off=REC_GAP + SLEEVE_OFF))      # 1.063: bottom-flat half-width of the offset profile
            parts.append(box(s0, x0 + (SLEEVE_PAD_X1 or length), yc - SLEEVE_PAD_HW, yc + SLEEVE_PAD_HW, max(keel_z, bz - SLEEVE_PAD_DZ),
                             bz + max(0.0, SLEEVE_PAD_HW - fhw)))
    return union(parts)


def _flat_hw(prof):
    p = np.asarray(prof, float)
    zb = p[:, 1].min()
    return float(p[p[:, 1] < zb + 1e-6][:, 0].max())


def male_mod(x0=X_CUT, zc=KEY_Z, keel_z=None, yc=None):
    """100 % infill modifier: male + 2.0 root, root boss sleeve >= 1.8, 1.2 web to the inner keel skin (vertical, under the key)."""
    yc = KEY_Y if yc is None else yc
    prof = hex_profile(off=1.8)
    if keel_z is not None:
        prof = v_bottom(prof)
    parts = [prism_x(hex_profile(off=0.3), x0 - KEY_ROOT, x0 + KEY_LEN + KEY_LEAD + 0.3).translate((0, yc, zc)),
             prism_x(prof, x0 - KEY_ROOT, x0).translate((0, yc, zc))]
    if keel_z is not None:
        bz = zc - KEY_H / 2 - 1.8
        parts.append(box(x0 - KEY_ROOT, x0, yc - SLEEVE_WEB / 2, yc + SLEEVE_WEB / 2, keel_z, bz + 0.5))
    return union(parts)


def key_enforcer(x0=X_CUT, zc=KEY_Z, bed_z=0.0, yc=None):
    """Support enforcer ONLY under the male's bottom 0.8 flat (X2): x0+0.3 .. x0+18.8, y +-ENF_HW.
    C30 kit G5 trial 2: y +-0.30 (was +-0.40): Bambu expands the interface ~0.10 and its end connectors reached |y| 0.671
    (contact half-width 0.6456 > 0.60 on v3)."""
    b = KEY_H / 2
    yc = KEY_Y if yc is None else yc
    return box(x0 + 0.30, x0 + KEY_LEN + KEY_LEAD - 0.1, yc - ENF_HW, yc + ENF_HW, bed_z, zc - b + 0.02)


ENF_HW = 0.30



# ---------------------------------------------------------------- J2 (Part Z fallback): L9 separate house joiner
# Part Z Z3 "Fallback J2: L9 joiner 13.80 x 14.80 house x 39.6 printed on a side flat (support-free), two pockets 20.4 deep (0.6 spare
# each), same gates" (A4 line 116: pockets 14.0 x 15.0 house).  House = 45 deg gable roof to an apex, flat floor, vertical walls.
# Pocket = joiner mitre-offset by J2_GAP (0.10 NORMAL on walls, floor and both roof flanks -> 14.00 x 15.04; the literal 15.0 would leave
# 0.071 normal on the roof flanks, below the G5 0.08 floor).
J2_W, J2_H, J2_LEN, J2_GAP, J2_DEPTH, J2_ROOT = 13.80, 14.80, 39.6, 0.10, 20.4, 1.8


def house_profile(w=J2_W, h=J2_H, off=0.0):
    a, b = w / 2, h / 2
    p = [(-a, -b), (a, -b), (a, b - a), (0.0, b), (-a, b - a)]
    if off:
        from shapely.geometry import Polygon
        q = Polygon(p).buffer(off, join_style=2, mitre_limit=10.0)
        p = [tuple(c) for c in np.asarray(q.exterior.coords)[:-1]]
    return ccw(np.array(p, float))


def j2_joiner(x0=X_CUT, zc=KEY_Z, neck=None):
    j = prism_x(house_profile(), x0 - J2_LEN / 2, x0 + J2_LEN / 2)
    return j.translate((0, KEY_Y, zc))


def j2_pocket(x0=X_CUT, zc=KEY_Z, side=1, depth=J2_DEPTH):
    """side +1: aft pocket x0-0.05 .. x0+depth; side -1: fore pocket x0-depth .. x0+0.05."""
    a, b = (x0 - 0.05, x0 + depth) if side > 0 else (x0 - depth, x0 + 0.05)
    return prism_x(house_profile(off=J2_GAP), a, b).translate((0, KEY_Y, zc))


def j2_sleeve(x0=X_CUT, zc=KEY_Z, keel_z=None, side=1):
    """100 % infill modifier: pocket + 1.5 (mitre; 45 deg V bottom onto the 1.2 web) + 1.2 web to the keel, depth + 1.8 root (Z3)."""
    L_ = J2_DEPTH + J2_ROOT
    a, b = (x0, x0 + L_) if side > 0 else (x0 - L_, x0)
    prof = house_profile(off=J2_GAP + SLEEVE_OFF)
    if keel_z is not None:
        prof = v_bottom(prof)
    parts = [prism_x(prof, a, b).translate((0, KEY_Y, zc))]
    if keel_z is not None:
        bz = zc + float(np.asarray(prof)[:, 1].min())
        if bz + 0.5 > keel_z:                     # the 45 deg V of the wide house floor may already reach the keel skin
            parts.append(box(a, b, KEY_Y - SLEEVE_WEB / 2, KEY_Y + SLEEVE_WEB / 2, keel_z, bz + 0.5))
    return union(parts)

# ---------------------------------------------------------------- gear table (C29 x S)
TABLE_Z = (0.555 - 1.655) * S          # -1.94323: table plane z200 (main tyre bottoms at 0 deg)
# C31 Z2 / FINAL F5: stance -1.00 physical (the airframe sits 1.00 lower on the table; every leg 1.00 shorter, h_p unchanged).
# C31_STANCE (physical, default -1.00 at K != 1, 0 = C30 bytes); the table plane rises in the installed frame.
C31_STANCE = float(os.environ.get("C31_STANCE", "-1.00" if abs(K - 1.0) > 1e-9 else "0"))
TABLE_Z = TABLE_Z - C31_STANCE
TYRE_R, TYRE_W = 2.925 * K, 2.03 * K   # O5.85 x 2.03 (C31: scaled x K)
TYRE_FLAT = 0.25 * K                   # flat DEPTH (loaded tyre); axle 2.675 above the table (C31: 3.34375, lead truckvox AH)
AXLE_H = TYRE_R - TYRE_FLAT            # 2.675
MAIN_DUAL = 2.793 * K                  # tyre centre |v|
TANDEM = 3.6835 * K                    # axle |u|
AXLE_R = 1.325 * K                     # O2.65
BEAM_HW = 1.235 * K                    # beam half width (2.47)
PIVOT_ABOVE_AXLE = 0.10                # pivot concentric with the tyre gap +-0.10 (X1)
HUB_R = 0.70 * S                       # 1.2366 hub recess radius
HUB_D = 0.424 * K
CHEEK_V0, CHEEK_V1 = 0.80, 1.70        # cheeks 0.90 thick, slot 1.60
CHEEK_R = 1.85                         # O3.70
LUG_HALF = 0.60                        # lug 1.20
EYE_CLEAR = 0.20                       # eye clearance circle R_eye + 0.20
PIN_CHANNEL_R = 0.975                  # O1.95 channel through the tyres
G7_CLEAR = 0.195                       # FINAL-F FF10 C09: nominal reserve 0.195 (the G7 gate stays 0.185)
KEEL_RAISE = 0.80                      # FINAL-F FF5 a: tyre-only stance, main keel floor wf = wt + 0.80
KEY_M = (2.06 * S / 2, 1.92 * S / 2)   # male half sizes (u, v): 1.8196 x 1.6959 (ABSOLUTE C29 fit +0.22/side)
KEY_FIT = 0.22
SHOULDER = (1.58 * S, 1.22 * S)        # 2.791 x 2.155 half sizes
SHOULDER_H = 0.67 * S                  # shoulder height below the seat (1.1836)
KEY_BELOW = 0.60 * S                   # key root below the seat (1.06)
MAIN_PIVOT_Z = TABLE_Z + AXLE_H + PIVOT_ABOVE_AXLE     # 0.8318
NOSE_AXLE_Z = TABLE_Z + AXLE_H                         # 0.7318

UNITS = {   # C29 x, y, seat, D, E (from build/run0 geometry.json gear table)
    "Gear_Nose": dict(x=21.935, y=0.0, seat=7.6987, D=2.83, E=2.67, fam="nose"),
    "Gear_L_Wing": dict(x=90.05, y=-15.567, seat=10.2781, D=1.6115, E=1.4515, fam="wing", climb=53.0),
    "Gear_R_Wing": dict(x=90.05, y=15.567, seat=10.2781, D=1.6115, E=1.4515, fam="wing", climb=53.0),
    "Gear_L_Body": dict(x=98.75, y=-5.435, seat=6.2129, D=2.83, E=2.67, fam="body", climb=7.0),
    "Gear_R_Body": dict(x=98.75, y=5.435, seat=6.2129, D=2.83, E=2.67, fam="body", climb=7.0),
}
OLEO = {  # X8b: slim primary, thick fallback (lower, upper diameters)
    ("main", "slim"): (2.00, 2.40), ("main", "thick"): (2.40, 2.80),
    ("nose", "slim"): (1.70, 2.00), ("nose", "thick"): (2.00, 2.30)}
EYES = {"e400": (4.00, 2.05), "e415": (4.15, 2.15)}      # X1 eye OD / CAD bore


# C31 Z2: seats re-derived from the belly-split skin. C31_BASE_GEO = the base build's geometry.json; its gear table
# (seat_from_skin ray casts, D, E) replaces the C29 run0 values above (unset = C30 bytes).
if os.environ.get("C31_BASE_GEO"):
    _bg = json.load(open(os.environ["C31_BASE_GEO"]))["gear"]
    for _g in UNITS:
        UNITS[_g].update(seat=float(_bg[_g]["seat"]), D=float(_bg[_g]["D"]), E=float(_bg[_g]["E"]))


def unit_info(g):
    u = dict(UNITS[g])
    o = 1 if u["y"] > 0 else (-1 if u["y"] < 0 else 1)
    x, y = u["x"] * S, u["y"] * S
    seat = u["seat"] * S
    z0 = MAIN_PIVOT_Z if u["fam"] != "nose" else NOSE_AXLE_Z
    u.update(o=o, X=x, Y=y, Z0=z0, SEAT=seat, H=seat - z0, Dabs=u["D"] * S, Eabs=u["E"] * S)
    return u


# ---------------------------------------------------------------- truck (printed UPRIGHT)
def teardrop(r, c=(0.0, 0.0), n=Q):
    """(u, w) teardrop: circle radius r + 45 deg roof, peak at r*sqrt(2) above the centre."""
    from shapely.geometry import Polygon
    circ = Polygon(circle_pts(r, c, n))
    roof = Polygon([(c[0] - r / math.sqrt(2), c[1] + r / math.sqrt(2)), (c[0] + r / math.sqrt(2), c[1] + r / math.sqrt(2)),
                    (c[0], c[1] + r * math.sqrt(2))])
    return ccw(np.asarray(circ.union(roof).exterior.coords)[:-1])


def neck_strip(top=14.0):
    return box(-1.0, 1.0, -LUG_HALF, LUG_HALF, 0.0, top)


def slot_void(climb, step=0.5, eye_r=2.0):
    """Truck-frame void at |v| <= CHEEK_V0: eye clearance circle + the lug neck swept 0 -> climb (contact at both stops)."""
    hw = CHEEK_V0
    parts = [_cyl_y(eye_r + EYE_CLEAR, 0, 0, -hw, hw, Q)]
    strip = box(-1.0, 1.0, -hw, hw, 0.0, 14.0)
    n = int(round(climb / step))
    for i in range(n + 1):
        parts.append(strip.rotate((0, i * step, 0)))
    # interior-angle hull pieces between steps (keeps the void continuous between samples)
    for i in range(n):
        parts.append(M.batch_hull([strip.rotate((0, i * step, 0)), strip.rotate((0, (i + 1) * step, 0))]))
    return union(parts)


def truck30(fam, bore=1.78, eye_r=2.0, stops=True, filled_slot=False, keep_parts=False, keel_raise=None):
    """Main truck, unit frame (pivot at origin, table plane w = -(AXLE_H + PIVOT_ABOVE_AXLE))."""
    climb = UNITS["Gear_L_Wing" if fam == "wing" else "Gear_L_Body"]["climb"]
    wa = -PIVOT_ABOVE_AXLE                       # axle line
    wt = wa - AXLE_H                             # table plane -2.775
    tyres, cores = [], []
    for su in (-1, 1):
        for sv in (-1, 1):
            c = sv * MAIN_DUAL
            v0, v1 = c - TYRE_W / 2, c + TYRE_W / 2
            t = _cyl_y(TYRE_R, su * TANDEM, wa, v0, v1, Q)
            # hub recess on the OUTER face
            vo = v1 if sv > 0 else v0
            rec = _cyl_y(HUB_R, su * TANDEM, wa, vo - HUB_D, vo + 0.01, 64) if sv > 0 else \
                _cyl_y(HUB_R, su * TANDEM, wa, vo - 0.01, vo + HUB_D, 64)
            tyres.append(t - rec - box(-10, 10, -10, 10, wt - 5, wt))     # FF5 a: the table trim applies to the TYRES only
            cores.append(_cyl_y(HUB_R, su * TANDEM, wa, v0 - .01, v1 + .01, 64) - rec)
    axles = [_cyl_y(AXLE_R, su * TANDEM, wa, -(MAIN_DUAL + 0.3), MAIN_DUAL + 0.3, Q) for su in (-1, 1)]
    tq = AXLE_R / math.sqrt(2)
    # FINAL-F FF5 a: keel floor at wf = wt + 0.80 (45 deg flanks from the axle tangents kept; floor |u| <= 1.809)
    wf = wt + (KEEL_RAISE if keel_raise is None else keel_raise)
    keel_uw = ccw([(-(TANDEM - tq), wa - tq), (-(TANDEM - tq) + (wa - tq - wf), wf), ((TANDEM - tq) - (wa - tq - wf), wf),
                   (TANDEM - tq, wa - tq), (TANDEM, wa), (TANDEM, wa + AXLE_R), (-TANDEM, wa + AXLE_R), (-TANDEM, wa)])
    beam = union([prism_y(keel_uw, -BEAM_HW, BEAM_HW)] + [_cyl_y(AXLE_R, su * TANDEM, wa, -BEAM_HW, BEAM_HW, Q) for su in (-1, 1)])
    fork_zone = prism_y(keel_uw, -CHEEK_V1, CHEEK_V1) ^ box(-2.2, 2.2, -CHEEK_V1, CHEEK_V1, wf, wa + AXLE_R + 0.01)
    cheek_uw = circle_pts(CHEEK_R, (0, 0), Q)
    cheeks = [prism_y(ccw(cheek_uw), CHEEK_V0, CHEEK_V1), prism_y(ccw(cheek_uw), -CHEEK_V1, -CHEEK_V0)]
    ears = []
    if stops:
        for su in (-1, 1):
            ears.append(box(min(su * 1.0, su * 2.0), max(su * 1.0, su * 2.0), -CHEEK_V1, CHEEK_V1, wa, 2.6))
    body = union(tyres + axles + [beam, fork_zone] + cheeks + ears)
    if not filled_slot:
        body = body - slot_void(climb, eye_r=eye_r)
    # cheek press bores (horizontal teardrop), common through-axis, and the O1.95 pin channel through the tyres
    td = teardrop(bore / 2)
    body = body - prism_y(td, -CHEEK_V1 - 0.01, CHEEK_V1 + 0.01)
    body = body - _cyl_y(PIN_CHANNEL_R, 0, 0, CHEEK_V1, MAIN_DUAL + TYRE_W / 2 + 0.1, 48) \
                - _cyl_y(PIN_CHANNEL_R, 0, 0, -(MAIN_DUAL + TYRE_W / 2 + 0.1), -CHEEK_V1, 48)
    # 0.25 tyre flats: the tyres are trimmed at the table plane above (FF5 a: tyre-only stance; nothing else reaches it)
    info = dict(table_w=wt, axle_w=wa, keel_floor_w=round(wf, 4), keel_floor_half=round((TANDEM - tq) - (wa - tq - wf), 4),
                climb=climb, bore=bore)
    if keep_parts:
        tyre_m = union(tyres) - union(cores) - box(-10, 10, -10, 10, wt - 5, wt)
        tyre_m = tyre_m - _cyl_y(PIN_CHANNEL_R, 0, 0, -6, 6, 48)
        return body, tyre_m, info
    return body, info


# ---------------------------------------------------------------- leg (printed side-down, inboard face on the bed)
def oleo_clear_start(truck, climb, r_out, web=True, step=0.5, extra=None):
    """Lowest w at which a column (|u|,|v| within r_out + G7) above the pivot clears the truck at every angle 0..climb."""
    col = cyl_z(r_out + G7_CLEAR, 0, 0, 0.0, 20.0, 64)
    if web:
        col = col + box(-(1.0 + 0.9 + G7_CLEAR), 0, -LUG_HALF - G7_CLEAR, 0.3 + G7_CLEAR, 0.0, 20.0)
    if extra is not None:
        col = col + extra
    zmax = -1e9
    n = int(round(climb / step))
    for i in range(n + 1):
        t = truck.rotate((0, -i * step, 0))        # forward-up by i*step
        x = t ^ col
        if not x.is_empty():
            zmax = max(zmax, x.bounding_box()[5])
    return zmax + G7_CLEAR


def leg30(g, eye="e400", oleo="slim", truck=None, eye_override=None, one_road=False, trim=True, leaf="FB1-0.50"):
    """Main leg in unit frame: eye at the pivot, neck to the oleo start, oleo lower/upper, shoulder, key; inboard flat."""
    u = unit_info(g)
    fam = u["fam"]
    od, bore = EYES[eye] if eye_override is None else eye_override
    er = od / 2
    lo_d, up_d = OLEO[("main", oleo)]
    H = u["H"]
    if truck is None:
        truck, _ = truck30(fam, eye_r=er)
    z_os = oleo_clear_start(truck, u["climb"], up_d / 2)
    z_top_sh = H
    z_sh = H - SHOULDER_H
    z_split = z_os + 0.40 * (z_sh - z_os)
    parts = []
    eye_m = _cyl_y(er, 0, 0, -LUG_HALF, LUG_HALF, Q)
    flat_w = -(AXLE_H + PIVOT_ABOVE_AXLE) + 0.80                 # eye bottom >= 0.80 above the table (X1)
    eye_m = eye_m - box(-5, 5, -5, 5, -5, flat_w)
    parts.append(eye_m)
    parts.append(box(-1.0, 1.0, -LUG_HALF, LUG_HALF, 0.0, z_os + 0.3))
    parts.append(cyl_z(lo_d / 2, 0, 0, z_os, z_split + 0.01, Q))
    parts.append(cyl_z(up_d / 2, 0, 0, z_split, z_sh + 0.01, Q))
    # oleo-to-neck transition (45 deg) so the neck shoulder prints without a ledge
    parts.append(M.batch_hull([box(-1.0, 1.0, -LUG_HALF, LUG_HALF, z_os - 0.01, z_os),
                               cyl_z(lo_d / 2, 0, 0, z_os + 0.30, z_os + 0.31, Q)]))
    # torque-link relief web 0.90 x 0.90, aft of the lower oleo, bed side
    parts.append(box(-(lo_d / 2 + 0.90), -lo_d / 2 + 0.2, -LUG_HALF, -LUG_HALF + 0.90, z_os, z_split))
    door = None
    if fam == "wing":
        # leaf door >= 0.80 thick on the bed plane, forward of the upper oleo, bottom clears the 53 deg truck sweep
        dz0 = oleo_clear_start(truck, u["climb"], 0.0, web=False,
                               extra=box(0.0, 3.6 + G7_CLEAR, -LUG_HALF - G7_CLEAR, -LUG_HALF + 0.80 + G7_CLEAR, 0.0, 20.0))
        dz0 = max(dz0, z_os)
        if leaf == "LEAF-FUSED":                  # proof3 leaf (named negative control only)
            door = box(0.0, 3.6, -LUG_HALF, -LUG_HALF + 0.80, dz0, z_sh - 0.4)
            parts.append(door)
        elif leaf in ("FB1-0.50", "FB1-0.70", "F-B1.2"):
            # FINAL-B FB1: upper leaf fused to the outer cylinder; lower tongue stands off the piston by a vertical slot
            up_leaf = box(0.0, 3.6, -LUG_HALF, -LUG_HALF + 0.80, z_split, z_sh - 0.4)
            parts.append(up_leaf)
            door = up_leaf
            if leaf != "F-B1.2":
                slot = 0.50 if leaf == "FB1-0.50" else 0.70
                tongue = box(lo_d / 2 + slot, 3.6, -LUG_HALF, -LUG_HALF + 0.80, dz0, z_split + 0.01)
                parts.append(tongue)
                door = union([up_leaf, tongue])
        # leaf == "none": F-B1.3 no wing leaf
    parts.append(box(-SHOULDER[0], SHOULDER[0], -SHOULDER[1], SHOULDER[1], z_sh, z_top_sh))
    parts.append(box(-KEY_M[0], KEY_M[0], -KEY_M[1], KEY_M[1], H - KEY_BELOW, H + u["Eabs"]))
    leg = union(parts)
    leg = leg - _cyl_y(bore / 2, 0, 0, -2, 2, 64)
    if one_road:                                   # G6/G12 control: a one-road eye (wall 0.60: one classic road; 0.45 is dropped by classic)
        leg = leg - ((_cyl_y(er + 1, 0, 0, -1, 1, Q) - _cyl_y(bore / 2 + 0.60, 0, 0, -1.1, 1.1, 64))
                     ^ box(-5, 5, -1, 1, -5, 0.0))         # parenthesised: '-' binds before '^' (old control was a fragment)
    if trim:
        leg = leg - box(-10, 10, -10, -LUG_HALF, -10, 40)
    info = dict(eye_od=od, bore=bore, eye_flat_w=flat_w, eye_bottom_above_table=round(flat_w + AXLE_H + PIVOT_ABOVE_AXLE, 4),
                oleo=(lo_d, up_d), z_os=round(z_os, 4), z_split=round(z_split, 4), z_sh=round(z_sh, 4), H=round(H, 4),
                key_top=round(H + u["Eabs"], 4), door_w0=None if door is None else round(door.bounding_box()[2], 4), leaf=leaf if door is not None else None,
                dz0=None if door is None else round(dz0, 4),
                inboard_flat=(lo_d / 2 - LUG_HALF, up_d / 2 - LUG_HALF))
    return leg, info


def nose30(oleo="slim", extend=True, nose_flush=True):
    """Fixed nose gear, unit frame at the axle (table w = -AXLE_H when extend, i.e. +0.883 leg vs C29 x S)."""
    u = unit_info("Gear_Nose")
    lo_d, up_d = OLEO[("nose", oleo)]
    dz = 0.0 if extend else -(NOSE_AXLE_Z - (1.055 * S))         # control: C29 x S axle height (-0.883)
    H = u["SEAT"] - (u["Z0"] + dz)
    dual = 1.869 * S                                               # 3.3017 tyre centre |v|
    wt = -AXLE_H
    parts, cores = [], []
    for sv in (-1, 1):
        c = sv * dual
        v0, v1 = c - TYRE_W / 2, c + TYRE_W / 2
        t = _cyl_y(TYRE_R, 0, 0, v0, v1, Q)
        vo = v1 if sv > 0 else v0
        rec = _cyl_y(HUB_R, 0, 0, vo - HUB_D, vo + .01, 64) if sv > 0 else _cyl_y(HUB_R, 0, 0, vo - .01, vo + HUB_D, 64)
        parts.append(t - rec)
        cores.append(_cyl_y(HUB_R, 0, 0, v0 - .01, v1 + .01, 64) - rec)
    tyres = union(parts)
    axle = _cyl_y(AXLE_R, 0, 0, -dual, dual, Q)
    z_sh = H - SHOULDER_H
    z_split = 0.40 * z_sh
    w_ol = (-AXLE_R if nose_flush else wt)        # FINAL-F FF5 b: lower oleo starts flush with the axle bottom (1.350 above the table)
    leg = [cyl_z(lo_d / 2, 0, 0, w_ol, z_split + .01, Q), cyl_z(up_d / 2, 0, 0, z_split, z_sh + .01, Q),
           # 45 deg chamfer under the shoulder (upright print, support-free)
           M.batch_hull([box(-SHOULDER[0], SHOULDER[0], -SHOULDER[1], SHOULDER[1], z_sh, z_sh + .01),
                         box(-up_d / 2 * .7, up_d / 2 * .7, -up_d / 2 * .7, up_d / 2 * .7,
                             z_sh - (SHOULDER[0] - up_d / 2 * .7), z_sh - (SHOULDER[0] - up_d / 2 * .7) + .01)]),
           box(-SHOULDER[0], SHOULDER[0], -SHOULDER[1], SHOULDER[1], z_sh, H),
           box(-KEY_M[0], KEY_M[0], -KEY_M[1], KEY_M[1], H - KEY_BELOW, H + u["Eabs"])]
    tyres = tyres - box(-10, 10, -10, 10, wt - 5, wt)          # FF5: the table trim applies to the tyres only
    m = union([tyres, axle] + leg)
    if not nose_flush:                                         # control (run4 stance): the piston land is trimmed with the tyres
        m = m - box(-10, 10, -10, 10, wt - 5, wt)
    tyre_m = tyres - union(cores) - box(-10, 10, -10, 10, wt - 5, wt)
    info = dict(oleo=(lo_d, up_d), H=round(H, 4), table_w=wt, extend=extend, z_sh=round(z_sh, 4), dual=round(dual, 4),
                oleo_floor_w=round(w_ol, 4))
    return m, tyre_m, info


# ---------------------------------------------------------------- FINAL-F FF5 c: removable print aid (slicer support, no geometry)
AID_OVERLAP = float(__import__("os").environ.get("C30_AID_OVERLAP", "0.12"))  # FF5 c deviation #46: enforcer top one 0.12 course INTO the floor (CLI marks overhangs at the layer slice plane; 0.0 gave 0 support on PJ-G proof7)
AID_BLOCK_GAP = 0.05         # blocker keeps this clear of the enforcer column footprint


def gear_aid(kind, info, body=None):
    """[(name, manifold, subtype)] in the UNIT frame of truck30/nose30: one enforcer exactly under the keel floor
    (mains 0.80 tall: |u| <= keel_floor_half, |v| <= CHEEK_V1) or the nose oleo floor (1.35 tall, r = lower oleo),
    and one blocker = the part bbox (+1) minus the floor column (+AID_BLOCK_GAP), covering tyres, cheeks, slot, eye,
    pin channels and the legs above."""
    wt = info["table_w"]
    if kind == "truck":
        wf, fh = info["keel_floor_w"], info["keel_floor_half"]
        enf = box(-fh, fh, -CHEEK_V1, CHEEK_V1, wt, wf + AID_OVERLAP)
        col = box(-fh - AID_BLOCK_GAP, fh + AID_BLOCK_GAP, -CHEEK_V1 - AID_BLOCK_GAP, CHEEK_V1 + AID_BLOCK_GAP, wt - 2,
                  wf + max(AID_OVERLAP, 0.0) + 0.02)
    else:
        wf, r = info["oleo_floor_w"], info["oleo"][0] / 2
        enf = cyl_z(r, 0, 0, wt, wf + AID_OVERLAP, Q)
        col = cyl_z(r + AID_BLOCK_GAP, 0, 0, wt - 2, wf + max(AID_OVERLAP, 0.0) + 0.02, Q)
    bb = body.bounding_box()
    blk = box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, wt - 0.5, bb[5] + 1) - col
    return [("aid_enf", enf, "support_enforcer"), ("aid_blk", blk, "support_blocker")]


AID_SET = {"enable_support": "1", "support_type": "normal(manual)", "support_on_build_plate_only": "1",
           "support_top_z_distance": "0.12", "support_bottom_z_distance": "0.12", "support_interface_top_layers": "2",
           "support_filament": "1", "support_interface_filament": "1",
           # deviation #48: the CLI's auto first-layer expansion (2 mm) put the support base under the tyre treads (2.30 mm2 contact on
           # PJ-G proof7 first slice); 0 keeps the base inside the support column (FF5 d contact 0 mm2)
           "raft_first_layer_expansion": "0"}

# FINAL-G FG2 d fallback (P5): the run6 v5 kit trucks/nose carried an isolated 0.291 mm Arachne inner-wall extrusion (0.31 wide) with a
# 0.03 unbacked terminal tip whose own strand is < 0.40 long -> (iii) fails, real floating -> inner-wall line width 0.42 on the trucks
# and the nose (object-level override = the ruled modifier). C30_FG2_IWW="" reproduces the pre-fallback recipe (control).
import os as _os  # noqa: E402
FG2_GEAR_IWW = _os.environ.get("C30_FG2_IWW", "0.42")
FG2_GEAR_SET = {"inner_wall_line_width": FG2_GEAR_IWW} if FG2_GEAR_IWW else {}


# ---------------------------------------------------------------- airframe socket recut (Z1 / X10)
def socket_cut(g, trimmed=True):
    """Aircraft-frame socket void for gear unit g at ABSOLUTE size: key + 0.22/side (inboard side trimmed with the key),
    shoulder recess + 0.22, and the refill solid for the old scaled C29 void (x S)."""
    u = unit_info(g)
    kx, ky = KEY_M
    v_lo = -LUG_HALF if (trimmed and u["fam"] != "nose") else -ky
    key_v = box(-kx - KEY_FIT, kx + KEY_FIT, v_lo - KEY_FIT, ky + KEY_FIT, u["H"] - KEY_BELOW - 0.5, u["H"] + u["Dabs"])
    shv_lo = -LUG_HALF if (trimmed and u["fam"] != "nose") else -SHOULDER[1]
    sh = box(-SHOULDER[0] - KEY_FIT, SHOULDER[0] + KEY_FIT, shv_lo - KEY_FIT, SHOULDER[1] + KEY_FIT, u["H"] - 4.5 * S, u["H"])
    void = to_aircraft(union([key_v, sh]), u["X"], u["Y"], u["Z0"], u["o"])
    # old scaled C29 void: socket +-1.25 x +-1.18 (x, y) from seat - 4.5 to seat + D, shoulder seat +-1.8 x +-1.44
    sx, sy, sd = 1.25 * S, 1.18 * S, u["Dabs"]
    old = union([box(u["X"] - sx, u["X"] + sx, u["Y"] - sy, u["Y"] + sy, u["SEAT"] - 4.5 * S, u["SEAT"] + sd),
                 box(u["X"] - 1.8 * S, u["X"] + 1.8 * S, u["Y"] - 1.44 * S, u["Y"] + 1.44 * S, u["SEAT"] - 4.5 * S, u["SEAT"])])
    refill = box(u["X"] - sx, u["X"] + sx, u["Y"] - sy, u["Y"] + sy, u["SEAT"], u["SEAT"] + sd)
    return void, old, refill


def place_unit(m, g):
    u = unit_info(g)
    return to_aircraft(m, u["X"], u["Y"], u["Z0"], u["o"])
