"""Antares exterior study, Stage 1: plain closed body in final millimetres.

Coordinates: nose toward -x (front bumper x = -75, rear bumper x = +75), y = 0 mirror plane (left side -y), z = 0 ground.
1 Blender unit = 1 mm. Reads the reference curve network Antares/data/curves.json and writes
Antares/Exterior-study.blend and the measured model lines Antares/data/exterior_lines.json.

Method (747 style loft): one continuous skin lofted from x-rings. Each ring is the section of a straight-ended body S0
built from the network rails (centreline, underside, plan, sill, rubbing-strip level, shoulder, belt, glass, roof):
  lower side  : bottom -> sill -> widest level (plan_halfwidth)
  upper side  : widest level -> shoulder edge (shut lines / belt)
  top         : heightfield T(x, w) = smooth-max(lower deck H, greenhouse G), G = smooth-min(roof/windscreen/backlight, side glass)
The plan corners come from the plan rail (plan_halfwidth) scaling each section's width near the ends, so every
x-section stays at its x and the bonnet front edge stays straight and level lamp to lamp. Wheel wells, the open cabin and the window
apertures are Boolean cuts of the closed solid; shut lines and lamp/grille outlines are 0.32 x 0.22 mm grooves only.

Run: blender -b --factory-startup --python-exit-code 1 -P Antares/scripts/exterior.py
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
CURVES = os.path.join(ANT, 'data', 'curves.json')
LINES_OUT = os.path.join(ANT, 'data', 'exterior_lines.json')
BLEND_OUT = os.path.join(ANT, 'Exterior-study.blend')
NET = json.load(open(CURVES))

# ------------------------------------------------------------------------------------------------ factory hardpoints
S = 150.0 / 4744.0
AXLE_F, AXLE_R = -48.978, 38.322          # factory wheelbase 2761 on the side-photo wheel centres
WHEEL_Z = 9.264                           # measured static wheel-centre height (side photo, 293 mm)
TYRE_R = 305.7 * S                        # 205/50 R16 outer radius
TYRE_W = 205 * S
RIM_R = 203.2 * S                         # 16 in rim
TRACK_HALF = (1477 + 1476) / 4.0 * S
W_MAX = 1760 / 2.0 * S                    # factory width
GROOVE_W, GROOVE_D = 0.32, 0.22


def pts(name):
    return np.asarray(NET[name]['pts'], float)


# ------------------------------------------------------------------------------------------------ small numeric tools
def pchip(xk, yk):
    """Monotone cubic (Fritsch-Carlson) through (xk, yk); returns f(x) clamped to the end values."""
    xk = np.asarray(xk, float); yk = np.asarray(yk, float)
    o = np.argsort(xk); xk, yk = xk[o], yk[o]
    h = np.diff(xk); d = np.diff(yk) / h
    m = np.zeros_like(yk)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xk) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        x = np.clip(np.asarray(x, float), xk[0], xk[-1])
        i = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2)
        t = (x - xk[i]) / h[i]
        h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
        return h00 * yk[i] + h10 * h[i] * m[i] + h01 * yk[i + 1] + h11 * h[i] * m[i + 1]
    return f


def smooth_curve(xk, yk, lo, hi, sigma, step=0.05):
    """Resample on [lo, hi] and Gaussian-smooth (removes photo trace noise; the ends are held)."""
    x = np.arange(lo, hi + step / 2, step)
    y = np.interp(x, xk, yk)
    n = int(3 * sigma / step)
    if n > 0:
        k = np.exp(-0.5 * (np.arange(-n, n + 1) * step / sigma) ** 2); k /= k.sum()
        n = min(n, len(y) - 1)
        yp = np.concatenate([2 * y[0] - y[n:0:-1], y, 2 * y[-1] - y[-2:-n - 2:-1]])   # odd reflection holds value and slope
        y = np.convolve(yp, k, 'valid')
    return x, y


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return a * h + b * (1 - h) + k * h * (1 - h)


def smin(a, b, k):
    return -smax(-a, -b, k)


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ rails from the network
CL = pts('centreline')
X_EDGE, Z_EDGE = (float(v) for v in np.asarray(NET['bonnet_front_edge']['pts'])[0, [0, 2]])   # bonnet front edge
X_WS, X_BL = -31.1, 49.9              # windscreen base and backlight base on the centreline (side photo)
X_BOOT_EDGE = 70.8                    # deck rear corner (side photo, x 70.8 z ~28.6); the rear face drops vertically from it
# piecewise smoothing: the bonnet nose, bonnet, cabin, deck and rear face are smoothed separately so the edges stay put
_segs = [(-75.0, X_EDGE, 0.0), (X_EDGE, X_WS, 2.0), (X_WS, X_BL, 2.0), (X_BL, X_BOOT_EDGE, 0.8), (X_BOOT_EDGE, 75.0, 0.0)]   # sigma: zebra-smooth panels (trace noise is curvature noise)
_cx, _cz = [], []
for lo, hi, sg in _segs:
    m = (CL[:, 0] >= lo - 1e-6) & (CL[:, 0] <= hi + 1e-6)
    xs, zs = smooth_curve(CL[m, 0], CL[m, 2], lo, hi, sg)
    _cx.append(xs); _cz.append(zs)
CX, CZ = np.concatenate(_cx), np.concatenate(_cz)
_o = np.argsort(CX, kind='stable'); CX, CZ = CX[_o], CZ[_o]


def zC(x):
    return np.interp(x, CX, CZ)


UND = pts('underside')
zB = pchip(UND[:, 0], UND[:, 2])

# cabin profile (windscreen - roof - backlight), extended below the cowl/deck so G sinks under H outside the cabin
_m = (CX >= X_WS) & (CX <= X_BL)
CABX = np.concatenate([[X_WS - 12.0], CX[_m], [X_BL + 12.0]])
CABZ = np.concatenate([[CZ[_m][0] - 0.62 * 12.0], CZ[_m], [CZ[_m][-1] - 0.55 * 12.0]])


def zCab(x):
    return np.interp(x, CABX, CABZ)


# lower deck centre height: bonnet and boot lid from the centreline; under the greenhouse a straight bridge (hidden)
def zH(x):
    x = np.asarray(x, float)
    bridge = np.interp(x, [X_WS, X_BL], [zC(X_WS), zC(X_BL)])
    return np.where((x > X_WS) & (x < X_BL), bridge, zC(x))


BELT = pts('belt_L')
SHUT_B = pts('shut_bonnet')
SHUT_K = pts('shut_boot')
# shoulder edge z_e(x): bonnet shut (wing top) -> belt -> boot side shut; x sorted
_bf = np.array(NET['shut_bonnet']['shoulder']) if 'shoulder' in NET['shut_bonnet'] else SHUT_B[SHUT_B[:, 1] < -20][:, [0, 2]]
_bk = SHUT_K[(SHUT_K[:, 1] < -20)][:, [0, 2]]
_sh = np.vstack([_bf[_bf[:, 0] < -33.0], [[-31.5, 27.2]], BELT[:, [0, 2]], [[45.0, 30.5]], _bk[(_bk[:, 0] > 50) & (_bk[:, 1] > 27.0)]])
_sh = _sh[np.argsort(_sh[:, 0])]
_shx, _shz = smooth_curve(_sh[:, 0], _sh[:, 1], X_EDGE, 72.0, 1.5)
zBeltL = np.interp  # alias for readability


def zE(x):
    x = np.asarray(x, float)
    z = np.interp(x, _shx, _shz)
    # along the greenhouse the traced belt is the glass base (the dark glass starts there in the side photo), which
    # lies on the door-top crown at |y| = W_GLASS; the shoulder edge sits where that crown puts it
    a = 1.0 - (W_GLASS / wE(x)) ** 2
    hc = zH(x)
    zg = (z - hc * a) / (1.0 - a)
    cab = smoothstep(X_WS - 1, X_WS + 3, x) * (1 - smoothstep(40.0, 45.0, x))   # side glass x range (dlo)
    z = z * (1 - cab) + zg * cab
    return np.minimum(z, hc - 0.02)


def zBelt(x):
    return np.interp(x, BELT[:, 0], BELT[:, 2])


# half-width rails (S0, straight-ended body)
def wE(x):           # inner edge of the shoulder = bonnet / door-top / boot shut region
    return np.interp(x, [-75, -60, -33, 45, 60, 75], [24.0, 24.2, 24.6, 24.6, 23.0, 22.6])


W_GLASS = 23.6       # glass base (front34 triangulation of the belt)
K_GLASS = 4.1        # tumblehome: belt |y| 23.6 -> roof rail |y| 20.2 over 14 mm height (front34 + side photo)
ROOF_P = 3.0         # roof cross-section exponent (flatter top than a parabola, same centre and dlo pin; front34 roof tangent)
ROOF_CROWN = 2.4     # roof centre minus roof at |y| = 20 (rear photo roof edge 1.0 mm lower at |y| 11.4)
A_PILLAR = 2.2      # UNKNOWN: A-pillar surface width (front34 reading, smallest assumption)
Z_M = 15.3           # widest level (rubbing strip, side photo)
# body side section above the widest level: rear photo outline, |y| averaged left/right, normalised to its maximum
# (z 16: 25.69 plate-scaled); the arch lip (front34 triangulation |y| 27.3 at z ~20) is the cross-check
SEC_Z = np.array([13.0, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30])
SEC_F = np.array([24.81, 25.25, 25.50, 25.69, 25.59, 25.31, 24.89, 24.81, 24.82, 24.80, 24.75, 24.66, 24.57, 24.43,
                  24.17, 23.70, 23.06, 22.20]) / 25.69
DOOR_TOP = 1.0       # UNKNOWN: door-top shut above the daylight opening (frame 1.0 - 0.16 = 0.84 >= 0.70 print floor)
SH_R = 1.6           # UNKNOWN: shoulder rounding height (smallest radius that keeps the skin smooth)


def zSill(x):
    s = pts('sill_L')
    return np.interp(x, s[:, 0], s[:, 2])


# plan corner map (plan_halfwidth front and rear setbacks)
PL = pts('plan_halfwidth')
_pf = PL[PL[:, 0] < -49]; _pr = PL[PL[:, 0] > 60]
_PV = pts('plan_halfwidth_valance'); _PV = _PV[np.abs(_PV[:, 1]) > 1.0]; _PV = _PV[np.argsort(_PV[:, 0])]
X_PF = float(_pf[:, 0].max())       # behind this the front plan is full width
# The plan rail scales each section's width (a loft of the sections along the plan rail, monotonic: no folds).
# Front: flat face lamp to lamp (|y| <= 10.2 at x -75), rounding to the full width at x -66; rear likewise.
_pf = _pf[_pf[:, 1] > 1.0]; _pr = _pr[_pr[:, 1] > 1.0]
_WPF = pchip(_pf[:, 0], _pf[:, 1])
_WPR = pchip(_pr[:, 0], _pr[:, 1])


_WPV = pchip(_PV[:, 0], np.abs(_PV[:, 1]))
Z_VAL = (12.0, 13.6)  # valance step (lower bumper under the upper bumper, front34_master + side_photo)


def plan_scale(x, z=None):
    x = np.asarray(x, float)
    f = np.ones_like(x)
    mf = x < X_PF; mr = x > 60.0
    f[mf] = np.minimum(_WPF(x[mf]) / W_MAX, 1.0)
    f[mr] = np.minimum(_WPR(x[mr]) / W_MAX, 1.0)
    if z is not None:
        z = np.asarray(z, float)
        fl = f.copy(); fl[mf] = np.minimum(_WPV(np.maximum(x[mf], _PV[:, 0].min())) / W_MAX, f[mf])
        s = smoothstep(Z_VAL[0], Z_VAL[1], z)
        f = fl + (f - fl) * s
    return f


# ------------------------------------------------------------------------------------------------ top heightfield
def wrapF(w):   # no extra plan sweep: with the roof crown alone the skin already meets the side-glass front edge
    return 0.0 * np.asarray(w)          # (side photo dlo at |y| 21-22); a 2.8 sweep put the pillar 3 mm under it


def wrapR(w):   # no plan sweep at the rear either: the dlo rear edge (side photo) needs the side glass up to it
    return 0.0 * np.asarray(w)


# roof crown pinned by the daylight opening: the cabin surface at the dlo top (side photo z, front34 triangulated |y|)
# stands RAIL_FRAME above it, so the window frame / drip rail exists all along the opening
RAIL_FRAME = 0.9     # UNKNOWN: frame above the daylight opening (>= 0.70 print floor + smin blend 0.2)


def _dlo_top():
    D = pts('dlo_L'); D = np.vstack([D, D[:1]])
    xs_, cz, cy = [], [], []
    for x in np.arange(D[:, 0].min() + 0.3, D[:, 0].max() - 0.3, 0.25):
        best = None
        for a, b in zip(D[:-1], D[1:]):
            if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
                t = (x - a[0]) / (b[0] - a[0]); q = a + t * (b - a)
                if best is None or q[2] > best[2]: best = q
        if best is not None: xs_.append(x); cz.append(best[2]); cy.append(abs(best[1]))
    xs_, cz, cy = map(np.array, (xs_, cz, cy))
    c = (zCab(xs_) - (cz + RAIL_FRAME)) / (cy / 20.0) ** ROOF_P
    m = cz > 34.0                      # the roof part of the opening (above the A/C-pillar lower ends)
    return xs_[m], np.clip(c[m], 0.5, ROOF_CROWN)


_CRX, _CRC = _dlo_top()
_CRX, _CRC = smooth_curve(_CRX, _CRC, _CRX[0], _CRX[-1], 1.0)


def crown(x):        # held constant beyond the opening (smallest assumption)
    return np.interp(x, _CRX, _CRC)


def G(x, w):
    x = np.asarray(x, float); w = np.asarray(w, float)
    t = smoothstep(0.0, 20.0, x)
    xs = x - wrapF(w) * (1 - t) + wrapR(w) * t
    cab = zCab(xs) - crown(x) * (w / 20.0) ** ROOF_P
    side = zBelt(x) + (W_GLASS - w) * K_GLASS
    return smin(cab, side, 0.9)


def H(x, w):
    x = np.asarray(x, float); w = np.asarray(w, float)
    hc, ze, we = zH(x), zE(x), wE(x)
    crown = np.maximum(hc - ze, 0.0)
    return hc - crown * np.clip(w / we, 0, 1) ** 2


def T(x, w):
    x = np.asarray(x, float)
    h = H(x, w)
    g = G(x, w)
    cabin = smoothstep(X_WS - 8, X_WS - 2, x) * (1 - smoothstep(X_BL + 2, X_BL + 10, x))
    return np.where(cabin > 0, smax(h, np.where(cabin > 0, g, -1e3), 0.7), h)


# ------------------------------------------------------------------------------------------------ rings
NA, NB, NC, ND = 12, 32, 22, 104   # NB 32: the valance step (Z_VAL) gets >= 3 rows at every station
_FAN_K = 1.0 - 0.003 * 1.45 ** np.arange(0, 16)
_FAN_K = np.concatenate([_FAN_K[_FAN_K > 0.12], [0.06, 0.02]])   # graded: fine steps at the outer edge, where the set-back is steep


def half_section(x, top=T, inner=None):
    """Points (w, z) from the bottom centre round the left side to the top centre."""
    we = float(wE(x)); zt0 = float(top(x, np.array([0.0]))[0])
    zb = float(zB(x))
    zte = float(top(x, np.array([we]))[0])
    zm = min(Z_M, zte - 1.2)
    zb = min(zb, zm - 1.2)
    Wm = W_MAX
    Wb = Wm - 1.8
    # A: bottom flat
    A = np.column_stack([np.linspace(0, Wb, NA, endpoint=False), np.full(NA, zb)])
    # B: lower side, superellipse quadrant bottom -> widest level
    th = np.linspace(0, np.pi / 2, NB, endpoint=False)
    p = 2.6
    B = np.column_stack([Wb + (Wm - Wb) * np.sin(th) ** (2 / p), zm - (zm - zb) * np.cos(th) ** (2 / p)])
    # C: upper side widest -> shoulder edge: the rear photo section (tumblehome) w(z) = W_MAX f(z), rounded into the
    # shoulder edge over the top SH_R mm
    th = np.linspace(0, np.pi / 2, NC, endpoint=False)
    zc = zm + (zte - zm) * np.sin(th)
    wt = Wm * np.minimum(1.0, np.interp(zc, SEC_Z, SEC_F) / np.interp(Z_M, SEC_Z, SEC_F))
    r = min(SH_R, 0.6 * (zte - zm))
    q = np.clip((zte - zc) / r, 0, 1)
    Cc = np.column_stack([we + (wt - we) * np.sqrt(1 - (1 - q) ** 2), zc])
    # D: top heightfield, sampled by a weighted arc length
    wd = np.linspace(we, 0, 1200)
    zd = top(x, wd)
    s = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(wd) ** 2 + (1.0 * np.diff(zd)) ** 2))])
    u = np.linspace(0, s[-1], ND)
    D = np.column_stack([np.interp(u, s, wd), np.interp(u, s, zd)])
    D[-1, 0] = 0.0
    return np.vstack([A, B, Cc, D])


def full_ring(x, half):
    """Closed ring: bottom centre -> left (-y) -> top centre -> right (+y) -> back (centre points not duplicated)."""
    L = [(x, -w, z) for w, z in half]
    Rr = [(x, w, z) for w, z in half[1:-1][::-1]]
    return np.array(L + Rr)


def stations():
    segs = [(-75.0, -69.0, 0.08), (-69.0, -60.0, 0.2), (-60.0, -33.0, 0.4), (-33.0, -10.0, 0.25), (-10.0, 26.0, 0.5),
            (26.0, 52.0, 0.25), (52.0, 69.5, 0.4), (69.5, 70.7, 0.08),
            (70.7, 71.1, 0.02), (71.1, 75.0, 0.08)]
    xs = np.concatenate([np.arange(a, b, s) for a, b, s in segs] + [[75.0]])
    return xs


def loft_mesh(rings):
    """Faces between consecutive closed rings and an n-gon cap at each end (triangulated later)."""
    n = len(rings[0])
    V = np.vstack(rings)
    F = [list(range(n - 1, -1, -1))]
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        F.extend([(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)])
    F.append(list(range((len(rings) - 1) * n, len(rings) * n)))
    return V, F


# ------------------------------------------------------------------------------------------------ Blender side
def run():
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001; sc.unit_settings.length_unit = 'MILLIMETERS'

    def mk_mesh(name, V, F, coll=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(f) for f in F])
        me.validate(); me.update()
        ob = bpy.data.objects.new(name, me)
        (coll or sc.collection).objects.link(ob)
        return ob

    def tri_caps(ob):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        big = [f for f in bm.faces if len(f.verts) > 4]
        bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='BEAUTY')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free()

    def material(name, rgb, rough=0.45, metal=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        m.diffuse_color = (*rgb, 1)
        return m

    M_BODY = material('body_green', (0.012, 0.035, 0.018), 0.35)
    M_GRAPH = material('graphite', (0.02, 0.02, 0.022), 0.6)
    M_SILV = material('silver', (0.6, 0.6, 0.62), 0.3, 0.8)
    M_RED = material('red', (0.5, 0.02, 0.02), 0.4)

    # ---------------------------------------------------------------- body skin
    xs = stations()
    rings = [full_ring(x, half_section(x)) for x in xs]
    # close each end with scaled copies of the end ring (scaled with the end section, so the end faces
    # follow the corner set-backs instead of one flat n-gon that cuts through the sides)
    def fan(ring):
        c = np.array([ring[0, 0], 0.0, 0.5 * (ring[:, 2].min() + ring[:, 2].max())])
        return [c + k * (ring - c) for k in _FAN_K]
    rings = fan(rings[0])[::-1] + rings + fan(rings[-1])
    V, F = loft_mesh(rings)
    V[:, 1] *= plan_scale(V[:, 0], V[:, 2])
    body = mk_mesh('body', V, F)
    tri_caps(body)
    body.data.materials.append(M_BODY)
    print('skin', len(V), 'verts', round(time.time() - t0, 1), 's')

    # BVH of the uncut skin, for snapping lines
    def bvh_of(ob):
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
        t = BVHTree.FromBMesh(bm); bm.free(); return t
    skin = bvh_of(body)

    # ---------------------------------------------------------------- cutters
    cut_coll = bpy.data.collections.new('cutters'); sc.collection.children.link(cut_coll)

    def prism_xz(name, poly, y0, y1):
        poly = np.asarray(poly, float); n = len(poly)
        V = [(p[0], y0, p[1]) for p in poly] + [(p[0], y1, p[1]) for p in poly]
        F = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        ob = mk_mesh(name, V, F, cut_coll); tri_caps(ob); return ob

    def area2(poly):
        p = np.asarray(poly); return 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])

    def clip(poly, a, b, c):
        """keep a*x + b*z <= c (Sutherland-Hodgman)."""
        out = []; n = len(poly)
        for i in range(n):
            P, Q = np.asarray(poly[i]), np.asarray(poly[(i + 1) % n])
            fp, fq = a * P[0] + b * P[1] - c, a * Q[0] + b * Q[1] - c
            if fp <= 0: out.append(P)
            if fp * fq < 0:
                t = fp / (fp - fq); out.append(P + t * (Q - P))
        return out

    def shrink(poly, d):
        """inward offset of a (near-)convex polygon: clip by each edge moved inward by d."""
        poly = [np.asarray(p, float) for p in poly]
        if area2(poly) < 0: poly = poly[::-1]
        res = poly
        for i in range(len(poly)):
            P, Q = poly[i], poly[(i + 1) % len(poly)]
            e = Q - P; L = np.linalg.norm(e)
            if L < 1e-6: continue
            nrm = np.array([e[1], -e[0]]) / L      # outward for CCW
            res = clip(res, nrm[0], nrm[1], nrm @ P - d)
        return np.array(res)

    # wheel wells: arch outline (side photo) closed below the ground, cut from outside to |y| 18.3
    wells = []
    for a in ('FL', 'RL'):
        P = pts('arch_' + a)[:, [0, 2]]
        sP = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        su = np.linspace(0, sP[-1], 90)
        P = np.column_stack([pchip(sP, P[:, 0])(su), pchip(sP, P[:, 1])(su)])
        poly = np.vstack([[P[0, 0], -2.0], P, [P[-1, 0], -2.0]])
        wells.append(prism_xz('well_' + a, poly, -40.0, -18.3))
        wells.append(prism_xz('well_' + a.replace('L', 'R'), poly, 18.3, 40.0))

    # side windows: dlo split at the B-pillar band and the quarter divider, frame 0.35 inboard
    dlo = pts('dlo_L')[:, [0, 2]]
    bp = pts('b_pillar_L')[:, [0, 2]]
    qd = pts('quarter_divider_L')[:, [0, 2]]
    xb0, xb1 = bp[:, 0].min(), bp[:, 0].max()
    # divider edges: front edge (top qd[0] -> bottom qd[3]), rear edge (top qd[1] -> bottom qd[2])
    def keep_side(poly, P0, P1, ref):
        """keep the part of poly on the same side of line P0-P1 as point ref."""
        e = P1 - P0; n = np.array([e[1], -e[0]]); c = n @ P0
        sg = np.sign(n @ np.asarray(ref, float) - c)
        return clip(poly, -sg * n[0], -sg * n[1], -sg * c)
    front = clip(list(dlo), 1, 0, xb0)
    poly_rd = keep_side(clip(list(dlo), -1, 0, -xb1), qd[0], qd[3], [xb1 + 1.0, 35.0])
    poly_q = keep_side(list(dlo), qd[1], qd[2], [qd[:, 0].max() + 3.0, 32.0])
    # the aperture IS the daylight opening (side photo); 0.05 only keeps the cut edges off the traced vertices
    win_polys = {'front': shrink(front, 0.05), 'rear': shrink(poly_rd, 0.05), 'quarter': shrink(poly_q, 0.05)}
    apert = []
    for k, poly in win_polys.items():
        apert.append(prism_xz('win_%s_L' % k, poly, -40.0, -14.0))
        apert.append(prism_xz('win_%s_R' % k, poly, 14.0, 40.0))

    # cabin cavity: inner offset of the greenhouse (normal offset 0.9 -> vertical offset 0.9 sqrt(1 + |grad T|^2))
    WALL = 0.9
    Z_LOW = 23.0

    def Tin(x, w):
        e = 0.05
        t = T(x, w); tx = (T(x + e, w) - T(x - e, w)) / (2 * e); tw = (T(x, w + e) - T(x, np.maximum(w - e, 0)) ) / (2 * e)
        return t - WALL * np.sqrt(1 + tx ** 2 + tw ** 2)

    cav_rings = []
    for x in np.arange(-40.0, 58.0, 0.25):
        wd = np.linspace(0, 23.2, 400)
        ti = Tin(np.full_like(wd, x), wd)
        ok = ti > Z_LOW + 0.35
        if not ok[0]:
            continue
        wc = wd[np.argmin(ok)] if not ok.all() else wd[-1]
        wc = min(wc, 23.2)
        if wc < 1.5:
            continue
        n_top = 60
        wt = np.linspace(wc, 0, n_top)
        zt = np.maximum(Tin(np.full_like(wt, x), wt), Z_LOW + 0.3)
        half = [(0.0, Z_LOW)] + [(w, Z_LOW) for w in np.linspace(wc / 12, wc, 12)] + \
               [(wc, Z_LOW + (zt[0] - Z_LOW) * f) for f in np.linspace(0.2, 0.8, 4)] + list(zip(wt, zt))
        half = np.array(half); half[-1, 0] = 0.0
        cav_rings.append(full_ring(x, half))
    Vc, Fc = loft_mesh(cav_rings)
    cav = mk_mesh('cabin_cavity', Vc, Fc, cut_coll); tri_caps(cav)

    # windscreen and backlight apertures: slabs following the glass (T - 2.2 .. T + 1.0) over the glass region
    def glass_slab(name, x0, x1, wlim):
        rings_s = []
        for x in np.append(np.arange(x0, x1 - 0.05, 0.25), x1):   # last ring exactly at x1 (off the cavity ring pitch)
            wl = float(wlim(x))
            wd = np.linspace(0, 24, 600)
            okg = (G(np.full_like(wd, x), wd) > H(np.full_like(wd, x), wd) + 0.1)   # to the glass base line (no lip)
            if not okg[0]:
                continue
            wg = wd[np.argmin(okg)] - 0.6 if not okg.all() else wd[-1]
            wl = min(wl, wg)
            if wl < 1.0:
                continue
            ys = np.linspace(-wl, wl, 41)
            zt = T(np.full_like(ys, x), np.abs(ys))
            ring = [(x, y, z + 1.0) for y, z in zip(ys, zt)] + [(x, y, z - 2.2) for y, z in zip(ys[::-1], zt[::-1])]
            rings_s.append(np.array(ring))
        Vs, Fs = loft_mesh(rings_s)
        ob = mk_mesh(name, Vs, Fs, cut_coll); tri_caps(ob); return ob

    dA = dlo[(dlo[:, 0] < -11.5)]
    # A-pillar: windscreen opening side 2.2 mm inboard of the side-glass front edge (UNKNOWN width, smallest assumption)
    # windscreen half-width: the side-glass front edge (dlo, side photo) moved A_PILLAR along the surface inboard
    up = dlo[(dlo[:, 0] < -11.0) & (dlo[:, 1] > 28.3)]
    up = up[np.argsort(up[:, 0])]
    xa_tab, wa_tab = [], []
    for xq in np.arange(-31.5, -11.0, 0.25):
        zd = float(np.interp(xq, up[:, 0], up[:, 1]))
        wq = np.linspace(26.0, 0.0, 2601)
        tq = T(np.full_like(wq, xq), wq)
        i0 = int(np.argmax(tq >= zd))          # outermost point of the skin at the dlo height
        ds = np.sqrt(np.diff(wq[i0:]) ** 2 + np.diff(tq[i0:]) ** 2)
        sacc = np.concatenate([[0], np.cumsum(ds)])
        xa_tab.append(xq); wa_tab.append(float(np.interp(A_PILLAR, sacc, wq[i0:])))
    wa_tab = np.convolve(np.pad(wa_tab, 4, mode='edge'), np.ones(9) / 9, 'valid')
    wA = lambda x: np.interp(x, xa_tab, wa_tab)
    print('A-pillar windscreen half-width', [(round(a, 1), round(b, 2)) for a, b in zip(xa_tab[::10], wa_tab[::10])])
    apert.append(glass_slab('win_screen', X_WS - 1.0, -13.875, wA))   # header end between cavity rings -14.0/-13.75 (no fin)
    # backlight half-width: rear photo 12.3 at the top .. 17.1 at the base (x 1.08 perspective) less 0.4 frame
    # backlight half-width (W5): the rear photo shows the backlight over 0.95-0.97 of the cabin width at every row, so
    # its edge runs C_PILLAR inboard of the roof/side-glass intersection (cab = side) along the whole opening
    C_PILLAR = 0.9
    xbl_tab = np.arange(28.0, X_BL + 1.01, 0.25); wbl_tab = []
    for xq in xbl_tab:
        wq = np.linspace(0, 26, 2601); xx = np.full_like(wq, xq)
        cab = zCab(xx) - crown(xx) * (wq / 20.0) ** ROOF_P; side = zBelt(xx) + (W_GLASS - wq) * K_GLASS
        wbl_tab.append(float(wq[np.argmax(side <= cab)]) - C_PILLAR)
    wBL = lambda x: np.interp(x, xbl_tab, wbl_tab)
    print('backlight half-width', [(round(a, 1), round(b, 2)) for a, b in zip(xbl_tab[::8], wbl_tab[::8])])
    apert.append(glass_slab('win_back', 29.6, X_BL + 1.0, wBL))

    # ---------------------------------------------------------------- grooves (swept rectangles snapped to the skin)
    def densify(P, step, closed):
        P = np.asarray(P, float)
        if closed: P = np.vstack([P, P[:1]])
        out = []
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
            out.append(a + (b - a) * (np.arange(n)[:, None] / n))
        out.append(P[-1:])
        Q = np.vstack(out)
        if closed: Q = Q[:-1]
        return Q

    model_lines = {}

    def snap(P):
        S_, N_ = [], []
        for p in P:
            loc, nrm, _, _ = skin.find_nearest(Vector(p))
            S_.append(tuple(loc)); N_.append(tuple(nrm))
        return np.array(S_), np.array(N_)

    groove_obs = []

    def groove(name, P, closed=False, step=0.15, ext=0.0):
        P = np.array(P, float)
        if ext:   # T-junction ends: move the end cap off the other groove's centre plane (still inside it)
            for i, j in ((0, 1), (-1, -2)):
                d = P[i] - P[j]; P[i] = P[i] + ext * d / np.linalg.norm(d)
        Q = densify(P, step, closed)
        Sx, N = snap(Q)
        keep = np.concatenate([[True], np.linalg.norm(np.diff(Sx, axis=0), axis=1) > 0.02])
        Sx, N = Sx[keep], N[keep]
        model_lines[name] = {'pts': np.round(Sx, 3).tolist(), 'closed': closed, 'straight': False,
                             'note': 'groove centreline snapped to the skin'}
        hw = GROOVE_W / 2
        # a swept rectangle folds on itself at a sharp turn: split the path there into separate cutters, each run
        # past the corner by the half width so their union fills the corner
        if closed:
            Sx = np.vstack([Sx, Sx[:1]]); N = np.vstack([N, N[:1]])
        d = np.diff(Sx, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
        turn = np.degrees(np.arccos(np.clip(np.sum(d[1:] * d[:-1], axis=1), -1, 1)))
        cuts = [0] + [i + 1 for i in np.where(turn > 25.0)[0]] + [len(Sx) - 1]
        if closed and len(cuts) == 2:
            cuts = [0, len(Sx) // 2, len(Sx) - 1]
        obs = []
        for k, (i0, i1) in enumerate(zip(cuts[:-1], cuts[1:])):
            S_ = Sx[i0:i1 + 1].copy(); Nn = N[i0:i1 + 1].copy()
            if len(S_) < 2:
                continue
            if i0 > 0 or closed:
                S_[0] = S_[0] + (S_[0] - S_[1]) / np.linalg.norm(S_[0] - S_[1]) * (hw + 0.03)
            if i1 < len(Sx) - 1 or closed:
                S_[-1] = S_[-1] + (S_[-1] - S_[-2]) / np.linalg.norm(S_[-1] - S_[-2]) * (hw + 0.03)
            if len(Nn) > 2:   # light normal smoothing
                Nn[1:-1] = (Nn[:-2] + 2 * Nn[1:-1] + Nn[2:]) / 4
            Nn /= np.linalg.norm(Nn, axis=1)[:, None]
            n = len(S_)
            T_ = np.zeros_like(S_)
            T_[1:-1] = S_[2:] - S_[:-2]; T_[0] = S_[1] - S_[0]; T_[-1] = S_[-1] - S_[-2]
            T_ /= np.linalg.norm(T_, axis=1)[:, None] + 1e-12
            Bn = np.cross(T_, Nn); Bn /= np.linalg.norm(Bn, axis=1)[:, None] + 1e-12
            # every cutter piece gets its own width/depth (+0..2 %, +0..0.018 mm) so no two cutters share a wall or
            # floor plane or put a vertex on the other's wall (coplanar overlaps leave zero-area slivers)
            ig = len(groove_obs)
            hwi = hw * (1 + 0.004 * (ig % 5)); dpi = GROOVE_D + 0.003 * (ig % 7)
            prof = [(-hwi, 0.45), (hwi, 0.45), (hwi, -dpi), (-hwi, -dpi)]
            Vg = [p + bb * u + nn * v for p, bb, nn in zip(S_, Bn, Nn) for u, v in prof]
            Fg = []
            for i in range(n - 1):
                a_, c_ = i * 4, (i + 1) * 4
                for j in range(4):
                    Fg.append((a_ + j, a_ + (j + 1) % 4, c_ + (j + 1) % 4, c_ + j))
            Fg.append((3, 2, 1, 0)); kk = (n - 1) * 4; Fg.append((kk, kk + 1, kk + 2, kk + 3))
            ob = mk_mesh('groove_%s_%d' % (name, k), Vg, Fg, cut_coll)
            bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
            groove_obs.append(ob); obs.append(ob)
        return obs

    def line_only(name, P, closed=False):
        Sx, _ = snap(densify(P, 0.15, closed))
        model_lines[name] = {'pts': np.round(Sx, 3).tolist(), 'closed': closed, 'straight': False,
                             'note': 'outline snapped to the skin (cut as part of a shared groove)'}

    G_LINES = ['shut_door_FL', 'shut_door_RL', 'shut_door_RL_rear', 'shut_door_FR', 'shut_door_RR', 'shut_door_RR_rear',
               'shut_door_FL_link', 'shut_door_FR_link', 'shut_door_RL_rear_link_top', 'shut_door_RR_rear_link_top',
               'shut_door_RL_rear_link_arch', 'shut_door_RR_rear_link_arch',   # closure links (not in any photo)
               'foglamp_L', 'foglamp_R',
               'shut_bonnet', 'shut_boot', 'bumper_front_top_L', 'bumper_front_top_R']
    for nme in G_LINES:
        e = NET[nme]
        # T-junction ends (bonnet side shut meets the lamp-top shut at T; door shuts meet the window / divider / arch):
        # end caps pushed 0.07 into the other groove so no coincident caps leave needle faces
        groove(nme, e['pts'], e.get('closed', False), ext=0.0 if e.get('closed', False) else 0.07)
    # boot lid trailing edge shut just under the edge; bonnet front shut just under the bonnet edge (lamp to lamp)
    # tail: the boot lid rear shut runs along the tail lamp top line (z 26, rear photo) between the boot side shuts
    # (|y| 20.6); the lamp outlines are open grooves ending in it (no parallel grooves 0.25 apart)
    TL = np.array(NET['tail_lamp_L']['pts'])
    ttop = TL[:4]                                          # inner (-18.1) -> outer (-26.9), z 26
    xb = float(np.interp(20.6, -ttop[:, 1], ttop[:, 0]))
    half = np.vstack([[[xb, -20.6, 26.0]], ttop[:1]])
    groove('shut_boot_rear', np.vstack([half, (half * [1, -1, 1])[::-1]]))
    # rear bumper top = the tail lamp bottom: ONE groove (side trace -> lamp bottom -> rear trace, rear photo)
    BS = np.array(NET['bumper_rear_top_L']['pts']); BR = np.array(NET['bumper_rear_top']['pts'])
    lb = TL[4:]                                            # outer bottom -> inner bottom, z 18.9
    hb = np.vstack([BS[BS[:, 0] < lb[0, 0] - 1.0], lb, BR[(BR[:, 1] > lb[-1, 1] + 1.0) & (BR[:, 1] < 0)], [[BR[0, 0], 0.0, BR[0, 2]]]])
    groove('bumper_rear_top_cut', np.vstack([hb, (hb[:-1] * [1, -1, 1])[::-1]]))
    line_only('bumper_rear_top', BR)
    line_only('bumper_rear_top_L', BS); line_only('bumper_rear_top_R', BS * [1, -1, 1])
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        groove('tail_lamp_' + sfx + '_cut', np.vstack([[[xb, -20.6, 26.0]], ttop[1:], TL[4:5]]) * [1, sgn, 1], ext=0.07)
        groove('tail_lamp_' + sfx + '_inner', np.vstack([ttop[:1], TL[7:8]]) * [1, sgn, 1], ext=0.07)
        line_only('tail_lamp_' + sfx, TL * [1, sgn, 1], True)
    # bumper front top across the face (lamp and grille bottoms sit on it)
    groove('bumper_front_face', [[-72.3, y, 16.45] for y in np.linspace(-25.0, 25.0, 41)])
    # nose: the bonnet front shut IS the bonnet front edge, straight and level lamp to lamp (owner), continuing along
    # the lamp tops to the wing-top shuts (|y| 24); lamp outlines are open U grooves ending in it, grille sides run
    # down to the bumper face groove (one groove per physical line)
    LP = np.array(NET['lamp_opening_L']['pts'])           # closed: T (wing shut meets the lamp top) -> top -> J -> U
    iJ = NET['lamp_opening_L'].get('split', {'J': 1})['J']   # no split before the camera lift (skin-only pass)
    BE = np.array(NET['bonnet_front_edge']['pts'])
    topL = LP[:iJ + 1]                                    # T_L -> J_L
    shf = np.vstack([topL, BE[1:-1], (topL * [1, -1, 1])[::-1]])
    groove('shut_bonnet_front', shf)
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        groove('lamp_opening_' + sfx + '_cut', np.vstack([LP[iJ:], LP[:1]]) * [1, sgn, 1], ext=0.07)
        line_only('lamp_opening_' + sfx, LP * [1, sgn, 1], True)
    GO = np.array(NET['grille_opening']['pts'])          # closed loop; its top is the bonnet front edge
    gu = GO[GO[:, 2] < Z_EDGE - 0.35]                      # sides and bottom (below the shared top)
    k0 = int(np.argmax(np.abs(np.diff(np.vstack([gu, gu[:1]])[:, 1])) > 2.0)) + 1   # break where the loop wraps over the top
    gu = np.roll(gu, -k0, axis=0)
    groove('grille_cut', gu, ext=0.07)
    line_only('grille_opening', GO, True)
    # door tops: 0.7 outboard of the dlo along the A-pillar and roof rail to the quarter divider front edge, both sides
    # (print: the frame strip between the window edge and the groove is >= 0.86 ON THE SURFACE; no groove on the A-pillar,
    # where the 1.5 mm pillar has no room: the front door's top edge there is the window opening itself)
    GW = 0.15                                            # groove half-width
    XB_SHUT = float(NET['shut_door_RL']['pts'][0][0])     # rear door front shut x at the belt (B groove continues it)
    def up_surface(x, z0, dist):
        # march up the left side skin from the window edge height z0 at station x by an arc length dist
        prev = None; acc = 0.0
        for z in np.arange(z0, z0 + 3.0, 0.01):
            h = skin.ray_cast(Vector((x, -45.0, z)), Vector((0, 1, 0)))[0]
            if h is None: break
            q = np.array(h)
            if prev is not None:
                acc += np.linalg.norm(q - prev)
                if acc >= dist: return q
            prev = q
        return prev
    # quarter divider front edge (rear door window rear edge) and its inward normal into the divider
    e0, e3 = qd[0], qd[3]; ed = (e0 - e3) / np.linalg.norm(e0 - e3); nd = np.array([-ed[1], ed[0]])
    if nd[0] < 0: nd = -nd
    DIV_OFF = 0.86 + GW + 0.05
    div_top_x = e0[0] + DIV_OFF / nd[0]
    top = dlo[(dlo[:, 1] > 29.5) & (dlo[:, 0] > -12.0) & (dlo[:, 0] < div_top_x + 0.3)]
    top = top[np.argsort(top[:, 0])]
    xs_r = np.arange(top[0, 0], div_top_x + 1e-6, 0.5)
    rail = np.array([up_surface(xq, float(np.interp(xq, top[:, 0], top[:, 1])), 0.86 + GW) for xq in xs_r])
    print('door-top rail z at x 0: %.2f (window edge %.2f)' % (np.interp(0.0, rail[:, 0], rail[:, 2]), np.interp(0.0, top[:, 0], top[:, 1])))
    # divider groove: DIV_OFF behind the window edge, from the belt (joins the rear door rear shut) to the rail end
    z_b = 28.99
    div_bot = np.array([e3[0] + (z_b - e3[1]) * ed[0] / ed[1] + DIV_OFF / nd[0], z_b])
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        groove('shut_door_top_' + sfx, rail * [1, sgn, 1])
        # B: one groove at the rear door front shut's x from the belt; ends at z 39 (B-pillar web >= 0.58 below it)
        groove('shut_door_B_' + sfx, [[XB_SHUT, -23.6 * sgn, 28.37], [XB_SHUT, -21.6 * sgn, 33.0], [XB_SHUT, -20.9 * sgn, 39.0]])
        groove('shut_door_div_' + sfx, [[div_bot[0], -24.8 * sgn, div_bot[1]], [rail[-1, 0], rail[-1, 1] * sgn, rail[-1, 2]]])
    print('cutters ready', round(time.time() - t0, 1), 's')

    # ---------------------------------------------------------------- booleans (EXACT) on the closed solid
    def bool_apply(target, cutters, label):
        c = bpy.data.collections.new('op_' + label); sc.collection.children.link(c)
        for ob in cutters:
            for uc in list(ob.users_collection): uc.objects.unlink(ob)
            c.objects.link(ob)
        md = target.modifiers.new(label, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.operand_type = 'COLLECTION'
        md.collection = c; md.solver = os.environ.get('EXT_SOLVER', 'MANIFOLD')
        md.use_self = os.environ.get('EXT_SELF', '0') == '1'; md.use_hole_tolerant = os.environ.get('EXT_HOLE', '0') == '1'
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=md.name)
        c.hide_render = True; c.hide_viewport = True
        print('bool', label, len(target.data.vertices), 'verts', round(time.time() - t0, 1), 's')

    _st = os.environ.get('EXT_BOOLS', 'wells,cabin,grooves').split(',')
    _ops = {'wells': lambda: wells, 'cabin': lambda: [cav] + apert, 'cav': lambda: [cav], 'apert': lambda: apert,
            'grooves': lambda: groove_obs}
    for k in _st:
        if k in _ops: bool_apply(body, _ops[k](), k)
    if os.environ.get('EXT_KEEP'):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['EXT_KEEP']); return
    for c in [cut_coll] + [c for c in bpy.data.collections if c.name.startswith('op_')]:
        for ob in list(c.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(c)

    bm = bmesh.new(); bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)   # boolean crossings within 0.2 um of a skin vertex leave needle triangles
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-4)
    # the boolean can leave collinear needle triangles where a groove wall crosses a skin edge almost at a vertex:
    # collapse their shortest edge (the face has no area, so the surface does not change)
    for _ in range(4):
        nd = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-9]
        if not nd: break
        for f in nd:
            if f.is_valid:
                e = min(f.edges, key=lambda e: e.calc_length())
                if e.is_valid: bmesh.ops.collapse(bm, edges=[e], uvs=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data); bm.free()
    for p in body.data.polygons: p.use_smooth = True
    try:
        body.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception:
        pass

    # ---------------------------------------------------------------- placeholder wheels (excluded from shape gates)
    def cylinder(name, c, r, width, mat, nseg=64):
        V, F = [], []
        for s in (-0.5, 0.5):
            for i in range(nseg):
                a = 2 * math.pi * i / nseg
                V.append((c[0] + r * math.cos(a), c[1] + s * width, c[2] + r * math.sin(a)))
        F.append(list(range(nseg))); F.append(list(range(2 * nseg - 1, nseg - 1, -1)))
        F += [(i, (i + 1) % nseg, nseg + (i + 1) % nseg, nseg + i) for i in range(nseg)]
        ob = mk_mesh(name, V, F); tri_caps(ob); ob.data.materials.append(mat)
        for p in ob.data.polygons: p.use_smooth = False
        return ob

    for nm, x in (('F', AXLE_F), ('R', AXLE_R)):
        for sd, y in (('L', -TRACK_HALF), ('R', TRACK_HALF)):
            cylinder('wheel_tyre_%s%s' % (nm, sd), (x, y, WHEEL_Z), TYRE_R, TYRE_W, M_GRAPH)
            yo = y + np.sign(y) * (TYRE_W / 2 - 0.15)
            cylinder('wheel_rim_%s%s' % (nm, sd), (x, yo, WHEEL_Z), RIM_R, 0.4, M_SILV)

    # ---------------------------------------------------------------- measured model lines
    bv = bvh_of(body)

    def ray(o, d):
        loc, nrm, i, dist = bv.ray_cast(Vector(o), Vector(d))
        return None if loc is None else np.array(loc)

    # lines that live on the closed surface are measured on the uncut skin (the open windows and wells would
    # otherwise let the rays through); cut edges (arches, dlo) are measured on the cut body
    def sray(o, d):
        loc, nrm, i, dist = skin.ray_cast(Vector(o), Vector(d))
        return None if loc is None else np.array(loc)

    # profile at y = 0 as one ordered path: front face (rays along +x), top (rays down), rear face (rays along -x)
    def profile(top):
        zdir, zo = ((0, 0, -1), 80) if top else ((0, 0, 1), -10)
        mid = []
        for x in np.arange(-74.9, 75.0, 0.1):
            h = sray((x, 0, zo), zdir)
            if h is not None: mid.append([round(float(x), 4), 0.0, round(float(h[2]), 4)])
        def face(x0, dx, z0, z1):
            out = []
            for z in np.arange(z0, z1, 0.05 if z1 > z0 else -0.05):
                h = sray((x0, 0, z), (dx, 0, 0))
                if h is not None: out.append([round(float(h[0]), 4), 0.0, round(float(z), 4)])
            return out
        zf, zr = mid[0][2], mid[-1][2]
        if top:   # the reference profile starts on the nose at z 12.6 and ends on the tail at z 15.2
            return face(-90, 1, 12.6, zf) + mid + face(90, -1, zr, 15.2)
        return face(-90, 1, 9.7, zf) + mid + face(90, -1, zr, 11.4)
    cl = profile(True)
    model_lines['centreline'] = {'pts': cl, 'closed': False, 'straight': False, 'note': 'top profile at y = 0: end faces and top (ray cast, uncut skin)'}
    und = profile(False)
    model_lines['underside'] = {'pts': und, 'closed': False, 'straight': False, 'note': 'bottom z at y = 0 (ray cast)'}
    Vb = np.array([v.co[:] for v in body.data.vertices])
    pw = []
    zl = np.arange(6.8, 30.0, 0.2)
    for x in np.arange(-74.9, 75.0, 0.1):        # plan silhouette: largest |y| over all heights
        best = None
        for z in zl:
            h = sray((x, -60, z), (0, 1, 0))
            if h is not None and (best is None or h[1] < best): best = h[1]
        if best is not None: pw.append([round(float(x), 3), round(float(-best), 4), Z_M])
    for y in np.arange(0.0, 25.0, 0.25):      # the end faces, measured along x (most forward / rearward point)
        for x0, dx in ((-90.0, 1), (90.0, -1)):
            hs = [sray((x0, -y, z), (dx, 0, 0)) for z in zl]
            hs = [h for h in hs if h is not None]
            if hs:
                xe = min(h[0] for h in hs) if dx > 0 else max(h[0] for h in hs)
                pw.append([round(float(xe), 4), round(float(y), 3), Z_M])
    pw.sort(key=lambda p: p[0])
    model_lines['plan_halfwidth'] = {'pts': pw, 'closed': False, 'straight': False, 'note': 'plan silhouette (largest |y| over all heights)'}

    # the bonnet front edge and the boot lid rear edge are the shut lines along them: the groove centrelines on the skin
    def on_groove(gname, ylim):
        P = np.array(model_lines[gname]['pts']); P = P[np.abs(P[:, 1]) <= ylim + 1e-6]
        if gname == 'shut_bonnet_front': P = P[np.abs(P[:, 2] - Z_EDGE) < 0.25]
        return P[np.argsort(P[:, 1])].round(3).tolist()
    model_lines['bonnet_front_edge'] = {'pts': on_groove('shut_bonnet_front', float(np.abs(np.array(NET['bonnet_front_edge']['pts'])[:, 1]).max())), 'closed': False, 'straight': True,
                                        'note': 'bonnet front shut centreline on the skin between the lamp inner sides'}
    model_lines['boot_lid_rear_edge'] = {'pts': on_groove('shut_boot_rear', 20.8), 'closed': False, 'straight': True,
                                         'note': 'boot lid rear shut centreline on the skin'}
    # arches: radial search from the wheel centre on the lip plane for the first skin hit (ray along +y)
    for a, xc in (('FL', AXLE_F), ('RL', AXLE_R)):
        ref = pts('arch_' + a)
        out = []
        a0 = math.atan2(ref[0, 2] - WHEEL_Z, ref[0, 0] - xc); a1 = math.atan2(ref[-1, 2] - WHEEL_Z, ref[-1, 0] - xc)
        a0, a1 = sorted([a0 % (2 * math.pi) if a0 < -math.pi / 2 else a0, a1 % (2 * math.pi) if a1 < -math.pi / 2 else a1])
        for ang in np.linspace(a0, a1, 81):
            last = None
            for r in np.arange(6.0, 18.0, 0.05):
                x = xc + r * math.cos(ang); z = WHEEL_Z + r * math.sin(ang)
                if z < ref[:, 2].min() - 0.2: break
                h = ray((x, -60, z), (0, 1, 0))
                if h is not None and h[1] < -24.0:
                    last = [round(float(x), 3), round(float(h[1]), 3), round(float(z), 3)]; break
            if last: out.append(last)
        model_lines['arch_' + a] = {'pts': out, 'closed': False, 'straight': False, 'note': 'arch edge, radial ray search'}
        model_lines['arch_' + a.replace('L', 'R')] = {'pts': [[p[0], -p[1], p[2]] for p in out], 'closed': False, 'straight': False}
    # side lines on the skin (sill, rubbing strip level)
    for nme in ('sill_L', 'rubbing_strip_L'):
        e = NET[nme]
        Q = densify(e['pts'], 0.25, e.get('closed', False))
        Sx = []
        for p in Q:
            h = sray((p[0], -60, p[2]), (0, 1, 0))
            if h is not None: Sx.append([round(float(v), 3) for v in h])
        model_lines[nme] = {'pts': Sx, 'closed': False, 'straight': False, 'note': 'side ray cast at the reference x, z (uncut skin)'}
        model_lines[nme[:-2] + '_R'] = {'pts': [[p[0], -p[1], p[2]] for p in Sx], 'closed': False, 'straight': False}
    # belt: the glass-base crease (largest convex curvature across the section between |y| 21.5 and 25.5) per x
    bl = []
    for p in densify(NET['belt_L']['pts'], 0.5, False):
        ws = np.arange(21.5, float(wE(p[0])) - 0.3, 0.02); zs_ = []   # inboard of the shoulder edge
        for w in ws:
            h = sray((p[0], -w, 80), (0, 0, -1)); zs_.append(h[2] if h is not None else np.nan)
        zs_ = np.array(zs_); d2 = np.gradient(np.gradient(zs_, ws), ws)
        kk = np.exp(-0.5 * (np.arange(-10, 11) / 5.0) ** 2); kk /= kk.sum()
        d2 = np.convolve(np.pad(d2, 10, mode='edge'), kk, 'valid')   # facets: smooth over 0.1 mm
        k = np.nanargmax(np.abs(d2) * (d2 > 0))   # concave corner where the glass rises off the door top
        bl.append([round(float(p[0]), 3), round(float(-ws[k]), 3), round(float(zs_[k]), 3)])
    model_lines['belt_L'] = {'pts': bl, 'closed': False, 'straight': False, 'note': 'glass base crease per x (uncut skin)'}
    model_lines['belt_R'] = {'pts': [[p[0], -p[1], p[2]] for p in bl], 'closed': False, 'straight': False}
    # daylight opening: the aperture edge (cut body), probed 0.25 outside the traced outline
    dl = np.array(NET['dlo_L']['pts']); Q = densify(dl, 0.25, True)
    c2 = Q[:, [0, 2]].mean(0); Sx = []
    for p in Q:
        n2 = p[[0, 2]] - c2; n2 /= np.linalg.norm(n2)
        h = ray((p[0] + 0.25 * n2[0], -60, p[2] + 0.25 * n2[1]), (0, 1, 0))
        if h is not None and h[1] < -15: Sx.append([round(float(p[0]), 3), round(float(h[1]), 3), round(float(p[2]), 3)])
    model_lines['dlo_L'] = {'pts': Sx, 'closed': True, 'straight': False, 'note': 'aperture edge y at the traced x, z'}
    model_lines['dlo_R'] = {'pts': [[p[0], -p[1], p[2]] for p in Sx], 'closed': True, 'straight': False}
    model_lines['roof'] = {'pts': [p for p in cl if -14 < p[0] < 32], 'closed': False, 'straight': False, 'note': 'centreline over the roof'}

    json.dump(model_lines, open(LINES_OUT, 'w'), indent=0)
    txt = bpy.data.texts.new('exterior_lines.json'); txt.write(json.dumps(model_lines))

    # ---------------------------------------------------------------- finish
    bpy.ops.object.select_all(action='DESELECT')
    dims = Vb.max(0) - Vb.min(0)
    print('BODY bbox min', np.round(Vb.min(0), 3), 'max', np.round(Vb.max(0), 3), 'size', np.round(dims, 3))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)
    print('saved', BLEND_OUT, round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    try:
        import bpy  # noqa: F401
    except ImportError:
        print('run inside Blender'); sys.exit(1)
    run()
