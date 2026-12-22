"""N5 nose gear (ruling F): one alloy leg + one charcoal wheel pair; and the aft nose-door part (ruling E, white).
Aircraft frame, 1:250 mm. Leg axis through the axle (19.88, 0, 2.54), top aft by the 1.8 deg rake, shoulder on the
flat bay roof Z 15.90 (n5_body), tenon per D in the raked socket."""
import math
import numpy as np, manifold3d as md, shapely as sh
from n5_gear import box, cyl_y, cyl_z, rod, prism_xz, cs, union, SEG

AX = (19.88, 2.54)
RAKE = 1.8
ROOF = 15.90
TYRE_D, TYRE_W, TYRE_Y = 5.08, 1.82, 2.100
AXLE_D = 1.10; BORE_D = 1.20; MOUTH = 0.95          # journal: Ø1.20 bore, downward mouth 0.95 (0.15 capture on Ø1.10)
DFLAT = 0.15                                        # axle D-flat (top) keys the wheel angle in the journal
TREAD_FLAT = 0.08                                   # print flat on each tread (<= 0.08)
BOSS_R, BOSS_ZMIN, BOSS_HY = 1.65, 1.60, 1.04       # boss: R <= 1.65, Z_min >= 1.60, abs Y <= 1.25 (1.04: 0.15 to the tyre)
HUB_D, HUB_T = 2.65, .20


def axis_x(z):
    return AX[0]+(z-AX[1])*math.tan(math.radians(RAKE))


def raked_cyl(r, z0, z1, seg=64):
    """cylinder along the raked strut axis between heights z0..z1 (sheared column, horizontal end faces)."""
    m = md.Manifold.cylinder(z1-z0, r, r, seg).translate((0, 0, z0))
    t = math.tan(math.radians(RAKE))
    return m.transform(np.array([[1., 0, t, AX[0]-AX[1]*t], [0, 1, 0, 0], [0, 0, 1, 0]]))


def n5_nose_leg():
    parts = []
    # piston Ø1.18 Z 3.30-5.55, strut Ø1.50 from 5.55 to the roof shoulder
    parts.append(raked_cyl(1.18/2, 3.30, 5.60))
    parts.append(raked_cyl(1.50/2, 5.55, ROOF-.60))
    # upper shoulder collar r1.40 on the flat roof (land = roof)
    parts.append(raked_cyl(1.40, ROOF-.60, ROOF))
    # tenon 1.60 x 2.20 x 3.50, chamfer 0.40 at the inboard-forward edge (centre line: forward-left = -X,-Y by convention)
    ten = md.Manifold.cube((1.60, 2.20, 3.50)).translate((-.80, -1.10, 0))
    cham = md.Manifold.cube((.80, .80, 4.)).rotate((0, 0, 45)).translate((-.80, -1.10-.5657, -.2))
    ten = (ten-cham).rotate((0, RAKE, 0)).translate((axis_x(ROOF)+float(__import__("os").environ.get("N5_TENON_AFT", ".10")), 0, ROOF-.01))   # A2: tenon 0.10 aft (station X) of the strut axis
    parts.append(ten)
    # steering collar + taxi-lamp bar: X 17.30-21.10, Z 5.55-6.65, dY 2.30, 45 deg underside
    col = sh.Polygon([(17.30+1.10, 5.55), (21.10-1.10, 5.55), (21.10, 6.65), (17.30, 6.65)])
    parts.append(prism_xz(col, -1.15, 1.15))
    # open torque link '<': (20.4,5.60) -> apex (22.50,4.50) -> (20.4,3.35), arms 0.70 x 0.75 (Y)
    for a, b in (((20.4, 5.60), (22.50, 4.50)), ((22.50, 4.50), (20.4, 3.35))):
        d = np.subtract(b, a); n = np.array([-d[1], d[0]])/np.linalg.norm(d)*.35
        poly = sh.Polygon([tuple(a+n), tuple(b+n), tuple(b-n), tuple(a-n)]).union(sh.Point(*b).buffer(.35, quad_segs=8))
        parts.append(prism_xz(poly, -.375, .375))
    parts.append(cyl_y(20.4, 3.35, .45, -.375, .375, 24))
    # drag brace Ø0.80 (19.50,6.70) -> (16.00,11.90)
    parts.append(rod((19.50, 0, 6.70), (16.00, 0, 11.90), .40))
    # axle boss: downward C-journal, R 1.65 trimmed at Z 1.60, |Y| <= 1.04, piston joined
    boss = cyl_y(AX[0], AX[1], BOSS_R, -BOSS_HY, BOSS_HY) - box((AX[0]-3, -3, -1), (AX[0]+3, 3, BOSS_ZMIN))
    boss = boss + box((AX[0]-.55, -BOSS_HY, AX[1]), (AX[0]+.55, BOSS_HY, 3.40))
    bore = cyl_y(AX[0], AX[1], BORE_D/2, -2, 2) + box((AX[0]-MOUTH/2, -2, -1), (AX[0]+MOUTH/2, 2, AX[1]))
    flat = box((AX[0]-1, -2, AX[1]+BORE_D/2-DFLAT), (AX[0]+1, 2, AX[1]+1))           # D-flat key in the bore roof
    boss = boss-(bore-flat)
    parts.append(boss)
    leg = union(parts)
    leg = leg-(cyl_y(AX[0], AX[1], BORE_D/2, -2, 2)+box((AX[0]-MOUTH/2, -2, -1), (AX[0]+MOUTH/2, 2, AX[1])) - flat)
    return leg


def tyre(yc, outer_sign):
    w, r, ch = TYRE_W/2, TYRE_D/2, .20
    prof = sh.Polygon([(0, -w), (r-ch, -w), (r, -w+ch), (r, w-ch), (r-ch, w), (0, w)])
    t = md.Manifold.revolve(cs(prof), SEG).transform(np.array([[1., 0, 0, AX[0]], [0, 0, 1, yc], [0, -1, 0, AX[1]]]))
    yo = yc+outer_sign*w
    hub = cyl_y(AX[0], AX[1], HUB_D/2, yo-HUB_T if outer_sign > 0 else yo-1, yo+1 if outer_sign > 0 else yo+HUB_T)
    return t-hub


def n5_nose_wheels():
    """wheel pair, one part: tyres Ø5.08 x 1.82 at |Y| 2.100, axle Ø1.10 with a top D-flat 0.15, tread flat 0.08."""
    parts = [tyre(TYRE_Y, 1), tyre(-TYRE_Y, -1)]
    ax = cyl_y(AX[0], AX[1], AXLE_D/2, -TYRE_Y, TYRE_Y) - box((AX[0]-1, -3, AX[1]+AXLE_D/2-DFLAT), (AX[0]+1, 3, AX[1]+1))
    parts.append(ax)
    m = union(parts)
    zlow = AX[1]-TYRE_D/2
    return m-box((AX[0]-4, -4, zlow-1), (AX[0]+4, 4, zlow+TREAD_FLAT))


def n5_nose_doors(oml_z, keep, y_hinge=3.60, x0=14.0, x1=21.2, zlow=8.00, wall=.85, open_deg=69., gap=.10):
    """aft nose doors (one white part): each door a plate hanging from the hinge line (|Y| y_hinge, Z = OML) down and
    out at `open_deg` from closed (closed = horizontal), bottom edge at zlow, aft-bottom corner R1.0. Joined by a hidden
    bridge X x0..x0+0.70 inside the open bay `keep` (new-frame manifold) eroded by `gap` (glue faces, keyed by the bay walls)."""
    parts = []
    a = math.radians(open_deg); tt = 1/math.tan(a)
    er = keep
    for d in ((0, gap, 0), (0, -gap, 0), (0, 0, -gap), (gap, 0, 0)):
        er = er ^ keep.translate(d)
    xs = np.linspace(x0, x1, 25)
    for sg in (1, -1):
        zt = np.array([oml_z(x, sg*y_hinge) for x in xs])
        zh = float(np.mean(zt))
        top = [(x, z+.05) for x, z in zip(xs, zt)]
        poly = sh.Polygon(top[::-1]+[(x0, zlow), (x1-1.0, zlow)]+[(x1, zlow+1.0)]).buffer(0)
        poly = poly.union(sh.Point(x1-1.0, zlow+1.0).buffer(1.0, quad_segs=12).intersection(sh.box(x1-1.0, zlow, x1, zlow+1.0)))
        poly = poly.intersection(sh.box(x0, zlow, x1, 30))
        m = prism_xz(poly, 0, wall)
        m = m.transform(np.array([[1., 0, 0, 0], [0, 1, -tt, y_hinge+tt*zh-wall], [0, 0, 1, 0]]))
        if sg < 0:
            m = m.mirror((0, 1, 0))
        parts.append(m)
    zb = max(oml_z(x0+.35, y) for y in np.linspace(-y_hinge, y_hinge, 9))+.10
    bridge = box((x0, -5, zb), (x0+.70, 5, zb+1.20)) ^ er
    parts.append(bridge)
    for sg in (1, -1):                                   # tabs: door tops up to the bridge, inside the eroded bay
        tab = box((x0, min(sg*(y_hinge-wall-.6), sg*y_hinge), min(oml_z(x0, sg*y_hinge), zb)-.3), (x0+.70, max(sg*(y_hinge-wall-.6), sg*y_hinge), zb+.6))
        parts.append(tab ^ (er + box((x0-1, -9, 0), (x0+1, 9, min(oml_z(x0+.35, sg*y_hinge), zb)+.05))))
    return union(parts)
