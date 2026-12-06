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
EXT_T = float(os.environ.get('EXT_T', '0.10'))   # bonnet side shut end past the lamp-top groove centre at T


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
X_BOOT_EDGE = 70.3                    # deck flat to its break (side photo deck edge 69.61 at |y| 20 -> centre 70.6); the rear face drops vertically from it
# piecewise smoothing: the bonnet nose, bonnet, cabin, deck and rear face are smoothed separately so the edges stay put
_segs = [(-75.0, X_EDGE, 0.0), (X_EDGE, X_WS, 2.0), (X_WS, X_BL, 2.0), (X_BL, X_BOOT_EDGE, 0.8), (X_BOOT_EDGE, 75.0, 0.0)]   # sigma: zebra-smooth panels (trace noise is curvature noise)
_cx, _cz = [], []
for lo, hi, sg in _segs:
    m = (CL[:, 0] >= lo - 1e-6) & (CL[:, 0] <= hi + 1e-6)
    xs, zs = smooth_curve(CL[m, 0], CL[m, 2], lo, hi, sg)
    _cx.append(xs); _cz.append(zs)
CX, CZ = np.concatenate(_cx), np.concatenate(_cz)
_o = np.argsort(CX, kind='stable'); CX, CZ = CX[_o], CZ[_o]


def zC_net(x):
    return np.interp(x, CX, CZ)


UND = pts('underside')
zB_net = pchip(UND[:, 0], UND[:, 2])
# Stage 2a: the loft is boxed at both ends (bonnet carried forward past its front edge with its own slope, deck carried
# rearward level, flat bottoms); the end faces are cut from it by the end sweeps (centre profile x plan set-back, below)
S_BON = float((zC_net(X_EDGE + 0.3) - Z_EDGE) / 0.3)    # bonnet slope at its front edge (side photo)
X_DECK = 70.3
Z_DECK = float(zC_net(X_DECK))


def zC(x):
    x = np.asarray(x, float); z = zC_net(x)
    z = np.where(x < X_EDGE, smax(Z_EDGE + S_BON * (x - X_EDGE), 17.6, 0.3), z)
    return np.where(x > X_DECK, Z_DECK, z)


def zB(x):
    x = np.asarray(x, float)
    return np.where(x < -71.6, float(zB_net(-71.6)), np.where(x > 72.5, float(zB_net(72.5)), zB_net(x)))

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
ROOF_P = 4.0         # roof cross-section exponent: Stage 2a flatter crown (side camera roof high at the centre, master
                     # front 3/4 silhouette wants the far cant rail higher), same centre and dlo pin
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


# plan corner map (Stage 2a, band model). The centre profile (centreline top, underside bottom) gives, per height z, the
# frontmost x_f(z) and rearmost x_r(z) of the body at y = 0. At height z the body reaches |y| where its distance from the
# end, d = x - x_f(z) (or x_r(z) - x), equals the set-back dx(|y|) of that band (curves.json plan_setback):
#   front: bumper bar and lower bumper DF (z <= 16.6), headlamp band DL (z >= 17.5), blended between (the bar top shelf);
#   rear : bumper bar DR_BAR (z <= 18.2), lamp panel and deck DR_UP (z >= 19.0).
# So the nose and tail faces keep the side-photo profile at every |y| (blunt vertical bar, raked lamp face, vertical
# lamp panel) and the corners follow the plan set-backs; each x-section keeps its x (no folds).
PSB = NET['plan_setback']
def _inv(tab):
    t = np.asarray(tab, float); t = t[t[:, 1] > 0] if (t[:, 1] == 0).sum() > 1 else t
    y0 = float(np.asarray(tab, float)[np.asarray(tab, float)[:, 1] == 0][:, 0].max())
    dk = np.concatenate([[0.0], t[t[:, 1] > 0][:, 1]]); yk = np.concatenate([[y0], t[t[:, 1] > 0][:, 0]])
    f = pchip(dk, yk)
    return lambda d: np.where(np.asarray(d) < 0, y0, f(np.maximum(d, 0.0)))
_IF, _IL, _IRB, _IRU = (_inv(PSB[k]) for k in ('front_bar', 'front_lamp', 'rear_bar', 'rear_upper'))
_ZB_F, _ZB_R = PSB['bands']['front']['bar_lamp_blend_z'], PSB['bands']['rear']['bar_upper_blend_z']
def plan_scale(x, z=None):
    """loft plan (bumper-bar level): front DF from x -75, rear DR_BAR from x 75; the end sweeps cut the other bands"""
    x = np.asarray(x, float)
    f = np.ones_like(x)
    mf, mr = x < -45.0, x > 50.0
    f[mf] = np.minimum(_IF(x[mf] + 75.5) / W_MAX, 1.0)   # 0.5 proud: the end sweep cuts the corner
    f[mr] = np.minimum(_IRB(75.5 - x[mr]) / W_MAX, 1.0)
    return f


def _tab(t, extra):
    return np.vstack([np.asarray(t, float), extra])


_TF = _tab(PSB['front_bar'], [[W_MAX + 0.5, 26.0], [40.0, 40.0]])
_TL = _tab(PSB['front_lamp'], [[W_MAX + 0.5, 9.0], [40.0, 23.0]])
_TRB = _tab(PSB['rear_bar'], [[W_MAX + 0.5, 11.0], [40.0, 25.0]])
_TRU = _tab(PSB['rear_upper'], [[W_MAX + 0.5, 11.0], [40.0, 25.0]])


_DXF = {}


def _dx(tab, y):     # monotone smooth set-back (a linear table facets the corner)
    k = id(tab)
    if k not in _DXF:
        _DXF[k] = pchip(tab[:, 0], tab[:, 1])
    return _DXF[k](np.abs(y))


def end_setback(front, y, z):
    """plan set-back dx(|y|) of the end face at height z (0 on the centre profile)"""
    if front:
        t = smoothstep(_ZB_F[0], _ZB_F[1], z); d = _dx(_TF, y) * (1 - t) + _dx(_TL, y) * t
        f = smoothstep(21.5, 22.5, z)          # above the lamp tops the sweep leaves the bonnet alone
    else:
        t = smoothstep(_ZB_R[0], _ZB_R[1], z); d = _dx(_TRB, y) * (1 - t) + _dx(_TRU, y) * t
        f = smoothstep(29.6, 30.4, z)          # above the deck
    return d * (1 - f) - 1.5 * f


def end_profiles():
    """centre profiles of the end faces (x, z), bottom -> top, from the network centreline and underside. The bar faces
    are carried 0.3 beyond the loft cap (x -75 / 75), so the sweep crosses the loft there instead of lying on it."""
    clf = CL[CL[:, 0] <= X_EDGE + 1e-6][:, [0, 2]]; clf = clf[np.argsort(clf[:, 0])]
    unf = UND[UND[:, 0] <= -72.0 + 1e-6][:, [0, 2]]; unf = unf[np.argsort(-unf[:, 0])]   # lip front up to the bar
    k = (unf[1, 0] - unf[0, 0]) / (unf[1, 1] - unf[0, 1])
    lip0 = [unf[0, 0] + k * (3.0 - unf[0, 1]), 3.0]       # lip front carried straight down through the loft bottom
    rake = (clf[-1, 0] - clf[-2, 0]) / (clf[-1, 1] - clf[-2, 1])
    top = [clf[-1, 0] + rake * (33.0 - clf[-1, 1]), 33.0]  # headlamp rake carried up (above the edge it is ahead of the bonnet)
    F = np.vstack([[lip0], unf, clf, [top]])
    clr = CL[CL[:, 0] >= 70.5][:, [0, 2]]; clr = clr[np.lexsort((clr[:, 1], -clr[:, 0]))]
    unr = UND[UND[:, 0] >= 73.6 - 1e-6][:, [0, 2]]; unr = unr[np.argsort(unr[:, 0])]
    R = np.vstack([[[unr[0, 0], 3.0]], unr, clr, [[70.35, 29.75], [70.2, 30.2], [70.2, 33.0]]])
    # push (cut-face beyond the loft cap): only where the set-back is ~0, i.e. on the flat middle of the bar face
    F = np.hstack([F, np.maximum(0.0, -74.4 - F[:, :1]) * 0.5])
    R = np.hstack([R, np.maximum(0.0, R[:, :1] - 74.4) * 0.5])
    return F, R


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

    M_BODY = material('body_green', (0.035, 0.075, 0.05), 0.35)    # lifted so the form reads (owner: dark green, almost black)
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

    # ---------------------------------------------------------------- end faces (nose and tail): one swept cutter each
    # surface x(s, y) = profile_x(s) -/+ set-back(|y|, z(s)); closed with a far wall, subtracted once from the boxed loft
    def end_cutter(name, P, front):
        # resample the profile by arc length (0.08) so the cut face has regular rows along its creases
        seg = np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1); sa = np.concatenate([[0], np.cumsum(seg)])
        ss = np.unique(np.concatenate([np.arange(0, sa[-1], 0.08), sa]))
        Px = np.interp(ss, sa, P[:, 0]); Pz = np.interp(ss, sa, P[:, 1]); Pp = np.interp(ss, sa, P[:, 2])
        ys = np.unique(np.concatenate([np.linspace(-34.0, 34.0, 341), [0.0]]))
        sg = -1.0 if front else 1.0                # front: the cut face is x <= surface (material removed ahead)
        far = -95.0 if front else 95.0
        nY = len(ys)
        Vc = []
        for x0, z0, p0 in zip(Px, Pz, Pp):
            d = end_setback(front, ys, z0)
            d = d - p0 * (1.0 - smoothstep(0.0, 0.3, d))
            Vc.extend((x0 - sg * dd, y, z0) for y, dd in zip(ys, d))
        nS = len(Px)
        for x0, z0 in zip(Px, Pz):
            Vc.extend((far, y, z0) for y in ys)
        off = nS * nY
        Fc = []
        for i in range(nS - 1):
            for j in range(nY - 1):
                a, b = i * nY + j, (i + 1) * nY + j
                Fc.append((a, a + 1, b + 1, b)); Fc.append((off + a, off + b, off + b + 1, off + a + 1))
        for i in range(nS - 1):                       # side walls y = -34 / +34
            for j in (0, nY - 1):
                a, b = i * nY + j, (i + 1) * nY + j
                Fc.append((a, b, off + b, off + a))
        for i in (0, nS - 1):                         # bottom and top walls
            for j in range(nY - 1):
                a = i * nY + j
                Fc.append((a, off + a, off + a + 1, a + 1))
        ob = mk_mesh(name, Vc, Fc)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        return ob
    _PF, _PR = end_profiles()
    end_obs = [end_cutter('end_front', _PF, True), end_cutter('end_rear', _PR, False)]

    for ob in end_obs:
        md = body.modifiers.new(ob.name, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = ob; md.solver = 'MANIFOLD'
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(ob, do_unlink=True)
    print('ends cut', len(body.data.vertices), 'verts', round(time.time() - t0, 1), 's')

    # BVH of the skin (ends cut, no openings), for snapping lines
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

    def shrink_cv(poly, d):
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

    def shrink(poly, d):
        """inward offset of a (possibly non-convex) outline: resample at 0.05, move every vertex along its smoothed
        inward normal by d (a convex edge clip chops a non-convex lamp outline)."""
        poly = [np.asarray(p, float) for p in poly]
        if area2(poly) < 0: poly = poly[::-1]
        P = np.vstack(poly + [poly[0]])
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); sa = np.concatenate([[0], np.cumsum(seg)])
        t = np.arange(0, sa[-1], 0.05)
        Q = np.c_[np.interp(t, sa, P[:, 0]), np.interp(t, sa, P[:, 1])]
        T = np.roll(Q, -1, 0) - np.roll(Q, 1, 0)
        for _ in range(int(d / 0.05) + 2):
            T = (np.roll(T, -1, 0) + 2 * T + np.roll(T, 1, 0)) / 4
        T /= np.linalg.norm(T, axis=1)[:, None]
        Nin = np.c_[-T[:, 1], T[:, 0]]             # inward (left of travel) for CCW
        R = Q + Nin * d
        # drop vertices that crossed (closer than d to the original outline)
        dm = np.min(np.linalg.norm(R[:, None, :] - Q[None, ::2, :], axis=2), axis=1)
        R = R[dm > 0.8 * d]
        return R[::2]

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
    win_polys = {'front': shrink_cv(front, 0.05), 'rear': shrink_cv(poly_rd, 0.05), 'quarter': shrink_cv(poly_q, 0.05)}
    apert = []
    for k, poly in win_polys.items():
        apert.append(prism_xz('win_%s_L' % k, poly, -40.0, -14.0))
        apert.append(prism_xz('win_%s_R' % k, poly, 14.0, 40.0))

    # cabin cavity: inner offset of the greenhouse. Stage 2a print: a TRUE offset in each cross-section (erosion of the
    # heightfield by a disc of radius WALL in (w, z), the x slope folded in as sqrt(1 + tx^2)); the old local-gradient
    # offset left the convex cant-rail corner 0.54-0.67 thick at the B-pillar top, divider and C-pillar base
    WALL = 1.0
    Z_LOW = 23.0

    def Tin(x, w):
        x0 = float(np.asarray(x).ravel()[0]); w = np.asarray(w, float)
        st_ = 0.02; K = int(np.ceil(WALL / st_))
        we = np.arange(-K * st_, 23.2 + WALL + 1e-9 + K * st_, st_)
        xe = np.full_like(we, x0); e = 0.05
        t = T(xe, np.abs(we)); tx = (T(xe + e, np.abs(we)) - T(xe - e, np.abs(we))) / (2 * e)
        fx = np.sqrt(1 + tx ** 2)
        best = np.full(len(we), np.inf)
        for k in range(-K, K + 1):
            dw = k * st_
            r = np.sqrt(max(WALL ** 2 - dw ** 2, 0.0))
            cand = np.roll(t - r * fx, -k)
            if k > 0: cand[-k:] = np.inf
            elif k < 0: cand[:-k] = np.inf
            best = np.minimum(best, cand)
        return np.interp(w, we, best)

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

    def groove(name, P, closed=False, step=0.15, ext=0.0, width=None):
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
        hw = (width or GROOVE_W) / 2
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
               'shut_bonnet', 'shut_boot', 'bumper_front_top_L', 'bumper_front_top_R']
    for nme in G_LINES:
        e = NET[nme]
        # T-junction ends (bonnet side shut meets the lamp-top shut at T; door shuts meet the window / divider / arch):
        # end caps pushed 0.07 into the other groove so no coincident caps leave needle faces
        P_ = np.asarray(e['pts'], float)
        if nme.startswith('bumper_front_top'):    # Stage 2a: across the nose the bumper top is the bar-shelf crease
            line_only(nme, P_)
            groove(nme + '_side', P_[np.abs(P_[:, 1]) >= 25.2])
            continue
        groove(nme, P_, e.get('closed', False), ext=0.0 if e.get('closed', False) else (EXT_T if nme == 'shut_bonnet' else 0.07),
               width=0.40 if nme.endswith('_FL_link') or nme.endswith('_FR_link') else None)   # print: A-foot link >= 0.30 on the skin
    # boot lid trailing edge shut just under the edge; bonnet front shut just under the bonnet edge (lamp to lamp)
    # tail: the boot lid rear shut runs along the tail lamp top line (z 26, rear photo) between the boot side shuts
    # (|y| 20.6); the lamp outlines are open grooves ending in it (no parallel grooves 0.25 apart)
    TL = np.array(NET['tail_lamp_L']['pts'])
    ttop = TL[:4]                                          # inner (-18.1) -> outer (-26.9), z 26
    xb = float(np.interp(20.6, -ttop[:, 1], ttop[:, 0]))
    half = np.vstack([[[xb, -20.6, 26.0]], ttop[:1]])
    groove('shut_boot_rear', np.vstack([half, (half * [1, -1, 1])[::-1]]))
    # rear bumper top = the tail lamp bottom: ONE groove (side trace -> lamp bottom -> rear trace, rear photo)
    # Stage 2a: the rear bumper top and the lamp outlines are the end-face creases and the colour inlays (no grooves)
    BS = np.array(NET['bumper_rear_top_L']['pts']); BR = np.array(NET['bumper_rear_top']['pts'])
    line_only('bumper_rear_top', BR)
    line_only('bumper_rear_top_L', BS); line_only('bumper_rear_top_R', BS * [1, -1, 1])
    # the shared bumper top: left side return -> rear face -> right side return (name kept for the review line map)
    _bl = BS[np.argsort(BS[:, 0])]; _br = BR[np.argsort(BR[:, 1])]
    line_only('bumper_rear_top_cut', np.vstack([_bl, _br, (_bl * [1, -1, 1])[::-1]]))
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        line_only('tail_lamp_' + sfx, TL * [1, sgn, 1], True)
    # nose: the bonnet front shut IS the bonnet front edge, straight and level lamp to lamp (owner), continuing along
    # the lamp tops to the wing-top shuts (|y| 24); lamp outlines are open U grooves ending in it, grille sides run
    # down to the bumper face groove (one groove per physical line)
    LP = np.array(NET['lamp_opening_L']['pts'])           # closed: T (wing shut meets the lamp top) -> top -> J -> U
    iJ = NET['lamp_opening_L'].get('split', {'J': 1})['J']   # no split before the camera lift (skin-only pass)
    BE = np.array(NET['bonnet_front_edge']['pts'])
    topL = LP[:iJ + 1]                                    # T_L -> J_L
    # Stage 2a: the lamp tops are the headlamp-unit edges (colour bodies below); the shut groove is the bonnet front
    # edge itself, straight and level lamp to lamp (owner), ending in the lamp units' inner top corners
    groove('shut_bonnet_front', BE, ext=0.10)
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        line_only('lamp_opening_' + sfx, LP * [1, sgn, 1], True)
    GO = np.array(NET['grille_opening']['pts'])
    line_only('grille_opening', GO, True)
    # ---------------------------------------------------------------- face colour bodies (Stage 2a)
    # Each part is a sheet solid on the skin: a 2-D outline in a projection frame (direction d into the body), a
    # triangulated grid inside it, every vertex ray-cast along d onto the skin, front = hit + d*f0, back = hit + d*f1.
    # The body gets the matching pocket (same outline, front 1 mm proud, back at the part's back), so each colour body
    # is a separate watertight solid sitting in its pocket (touching the body, no floating parts).
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector as _V2
    inlay_cut = []          # pocket cutters (subtracted from the body)
    colour_obs = []         # (object, material)

    def frame(yaw_deg, side):
        a = math.radians(yaw_deg)
        d = np.array([math.cos(a), side * math.sin(a), 0.0])      # side -1: left (-y) part, looking from front-left
        u = np.array([-d[1], d[0], 0.0]); v = np.array([0.0, 0.0, 1.0])
        return d, u, v

    def inside(poly, P):
        x, y = P[:, 0], P[:, 1]; res = np.zeros(len(P), bool)
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
            c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1)
            res ^= c
        return res

    def resample(poly, step):
        P = np.vstack([poly, poly[:1]])
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); sa = np.concatenate([[0], np.cumsum(seg)])
        n = max(8, int(sa[-1] / step))
        t = np.linspace(0, sa[-1], n, endpoint=False)
        return np.c_[np.interp(t, sa, P[:, 0]), np.interp(t, sa, P[:, 1])]

    def sheet(name, poly, fr, f0, f1, step=0.2, bvh=None):
        """closed solid between hit+d*f0 and hit+d*f1 over the 2-D outline poly (u, v) in frame fr"""
        d, u, v = fr
        poly = resample(np.asarray(poly, float), step)
        lo, hi = poly.min(0), poly.max(0)
        gu, gv = np.meshgrid(np.arange(lo[0] + step / 2, hi[0], step), np.arange(lo[1] + step / 2, hi[1], step))
        G = np.c_[gu.ravel(), gv.ravel()]
        G = G[inside(poly, G)]
        # keep grid points off the outline (no slivers)
        if len(G):
            dmin = np.min(np.linalg.norm(G[:, None, :] - poly[None, :, :], axis=2), axis=1)
            G = G[dmin > 0.5 * step]
        pts2 = np.vstack([poly, G]); m = len(poly)
        res = delaunay_2d_cdt([_V2((float(a), float(b))) for a, b in pts2], [(i, (i + 1) % m) for i in range(m)],
                              [list(range(m))], 1, 1e-6)
        ov, _, of = res[0], res[1], res[2]
        O = np.array([[p[0], p[1]] for p in ov])
        bt = bvh or skin
        H = []
        for a, b in O:
            o = a * u + b * v - 200.0 * d
            h = bt.ray_cast(_V2(o), _V2(d))[0]
            if h is None:
                return None
            H.append(np.array(h))
        H = np.array(H)
        Fv = H + d * f0; Bv = H + d * f1
        n = len(O)
        # boundary loop in output indices: map the original outline vertices
        orig = res[3]
        loop = []
        for i in range(m):
            for k, ol in enumerate(orig):
                if i in ol:
                    loop.append(k); break
        Fc = [tuple(f) for f in of] + [tuple(n + k for k in f[::-1]) for f in of]
        for i in range(len(loop)):
            a, b = loop[i], loop[(i + 1) % len(loop)]
            Fc.append((a, n + a, n + b, b))
        ob = mk_mesh(name, np.vstack([Fv, Bv]), Fc)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        return ob

    def part(name, poly, fr, f0, f1, mat, pocket=True, step=0.2):
        ob = sheet(name, poly, fr, f0, f1, step)
        ob.data.materials.append(mat); colour_obs.append(ob)
        if pocket:
            c = sheet(name + '_pocket', poly, fr, -1.0, f1, step)
            inlay_cut.append(c)
        return ob

    def uv(P, fr):
        d, u, v = fr
        P = np.asarray(P, float)
        return np.c_[P @ u, P @ v]

    # headlamp units (master front 3/4, close front photos): black surround = the lamp opening; clear main lens and
    # clear indicator lens set 0.35 inside it, 0.15 recessed, separated by the surround's divider (|y| 21.2-22.3)
    LP = np.array(NET['lamp_opening_L']['pts'])
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        fr = frame(40.0, sgn)                          # lamp seen from front-outboard: front face and side wrap both hit
        P = LP * [1, sgn, 1]
        P[:, 1] = np.sign(P[:, 1]) * np.maximum(np.abs(P[:, 1]), 10.6)   # inner end stops at the grille end (|y| 10.45)
        po = uv(P, fr)
        sur = part('headlamp_surround_' + sfx, po, fr, 0.10, 0.80, M_GRAPH)
        # divider: the u of the surface points at |y| 21.2 and 22.3 (lamp face)
        def u_at(yabs):
            h = skin.ray_cast(Vector((-90.0, -sgn * yabs, 19.0)), Vector((1, 0, 0)))[0]
            return float(np.array(h) @ fr[1])
        u1, u2 = u_at(21.45), u_at(21.95)            # divider web 0.5 (print floor 0.45; photo: a thin seam)
        # inner (main lamp) side has the larger |y|... orientation by sign of u along -sgn*y
        s_ = 1.0 if u2 > u1 else -1.0
        main = clip(list(po), s_, 0.0, s_ * u1)          # keep the side of u1 toward the centre
        ind = clip(list(po), -s_, 0.0, -s_ * u2)
        for nm2, pl in (('main', main), ('ind', ind)):
            sh = shrink(pl, 0.35)
            if len(sh) < 3: continue
            lens = sheet('headlamp_%s_%s' % (nm2, sfx), sh, fr, 0.25, 0.80)
            lens.data.materials.append(M_SILV); colour_obs.append(lens)
            cut = sheet('hl_hole_%s_%s' % (nm2, sfx), sh, fr, -1.0, 0.85)
            md = sur.modifiers.new('hole', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'MANIFOLD'
            bpy.context.view_layer.objects.active = sur; bpy.ops.object.modifier_apply(modifier=md.name)
            bpy.data.objects.remove(cut, do_unlink=True)
    # grille (master front 3/4, close front photos): black panel between the lamps, top under the bonnet front shut,
    # three horizontal slots (two bars); slot/bar heights at the 0.45 print floor
    frx = frame(0.0, 1)
    GO = np.array(NET['grille_opening']['pts'])
    GL = GO[GO[:, 1] <= 0]; GL = GL[np.argsort(np.arctan2(GL[:, 2] - GL[:, 2].mean(), GL[:, 1]))]
    GO = np.vstack([GL, (GL * [1, -1, 1])[::-1]])                       # symmetric: left half traced, mirrored
    GO = GO[np.argsort(np.arctan2(GO[:, 2] - GO[:, 2].mean(), GO[:, 1] - 0.0))]
    gpo = clip(list(uv(GO, frx)), 0.0, 1.0, Z_EDGE - 0.30)
    gr = part('grille', gpo, frx, 0.10, 0.80, M_GRAPH)
    gy = float(np.abs(GO[:, 1]).max()) - 0.75
    for k, (z0, z1) in enumerate(((19.15, 19.60), (18.25, 18.70), (17.40, 17.85))):
        cut = sheet('grille_slot_%d' % k, [(-gy, z0), (gy, z0), (gy, z1), (-gy, z1)], frx, -1.0, 0.45)
        md = gr.modifiers.new('slot', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'MANIFOLD'
        bpy.context.view_layer.objects.active = gr; bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(cut, do_unlink=True)
    # plate recess (master front 3/4: plate |y| <= 8.3, z 11.5-15.1), blank, 0.22 deep (body colour)
    inlay_cut.append(sheet('plate_recess', [(-8.3, 11.5), (8.3, 11.5), (8.3, 15.1), (-8.3, 15.1)], frx, -1.0, 0.22))
    # fog lamps (master front 3/4: |y| 15.9-22.1 on the lower face): clear lens in a black surround
    FG = np.array(NET['foglamp_L']['pts'])
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        po = uv(FG * [1, sgn, 1], frx)
        fs = part('foglamp_surround_' + sfx, po, frx, 0.05, 0.70, M_GRAPH, step=0.15)
        sh = shrink(list(po), 0.30)
        lens = sheet('foglamp_lens_' + sfx, sh, frx, 0.20, 0.70, 0.15)
        lens.data.materials.append(M_SILV); colour_obs.append(lens)
        cut = sheet('fl_hole_' + sfx, sh, frx, -1.0, 0.75, 0.15)
        md = fs.modifiers.new('hole', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'MANIFOLD'
        bpy.context.view_layer.objects.active = fs; bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(cut, do_unlink=True)
    # black lower lip (master front 3/4, side photo): the lip face below z 8.5 across the front
    part('lower_lip', [(-23.5, 6.95), (23.5, 6.95), (23.5, 8.45), (-23.5, 8.45)], frx, 0.0, 0.60, M_GRAPH, step=0.25)

    # chrome strip on the bumper bar (master front 3/4 z 14.83-15.43; side photo z ~14.7): proud 0.25, from the plate
    # edge (|y| 9.7) round the corner along the side to the front arch (x -58.5)
    def strip_path(sgn, zc):
        out = []
        for y in np.arange(9.7, 26.0, 0.1):
            h = skin.ray_cast(Vector((-90.0, sgn * y, zc)), Vector((1, 0, 0)))
            if h[0] is None: continue
            if abs(h[1][0]) < abs(h[1][1]): break
            out.append(np.array(h[0]))
        side = []
        for x in np.arange(-58.5, -76.0, -0.1):
            h = skin.ray_cast(Vector((x, sgn * 60.0, zc)), Vector((0, -sgn, 0)))
            if h[0] is None: continue
            if abs(h[1][1]) < abs(h[1][0]): break
            side.append(np.array(h[0]))
        P = np.array(out + side[::-1])
        # resample by arc length, light smoothing in plan
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); keep = np.concatenate([[True], seg > 1e-4]); P = P[keep]
        sa = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        t = np.arange(0, sa[-1], 0.12)
        Q = np.c_[np.interp(t, sa, P[:, 0]), np.interp(t, sa, P[:, 1])]
        for _ in range(3):
            Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        return Q
    Z_S0, Z_S1 = 14.83, 15.43
    for sgn, sfx in ((1, 'L'), (-1, 'R')):
        Q = strip_path(-sgn, 0.5 * (Z_S0 + Z_S1))
        T_ = np.gradient(Q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]
        Nn = np.c_[T_[:, 1], -T_[:, 0]]
        # outward = away from the car centre (-75..75 box centre at x -40)
        if np.mean(np.sum(Nn * (Q - [-40.0, 0.0]), axis=1)) < 0: Nn = -Nn
        prof = [(-0.35, Z_S0), (0.25, Z_S0 + 0.06), (0.25, Z_S1 - 0.06), (-0.35, Z_S1)]
        Vs = [(q[0] + nn[0] * o, q[1] + nn[1] * o, z) for q, nn in zip(Q, Nn) for o, z in prof]
        Fs = []
        for i in range(len(Q) - 1):
            a_, c_ = i * 4, (i + 1) * 4
            for j in range(4):
                Fs.append((a_ + j, a_ + (j + 1) % 4, c_ + (j + 1) % 4, c_ + j))
        Fs.append((3, 2, 1, 0)); kk = (len(Q) - 1) * 4; Fs.append((kk, kk + 1, kk + 2, kk + 3))
        st = mk_mesh('chrome_strip_' + sfx, Vs, Fs)
        bm = bmesh.new(); bm.from_mesh(st.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(st.data); bm.free()
        st.data.materials.append(M_SILV); colour_obs.append(st)
        cpy = st.copy(); cpy.data = st.data.copy(); cpy.name = 'strip_pocket_' + sfx; sc.collection.objects.link(cpy)
        inlay_cut.append(cpy)
    # rear bumper chrome strip (rear photo: one strip across the whole bar, z 15.75-16.77 rotated-plane reading, plate
    # anchored 16.3; side photo: along the bar side from the rear arch x 49 to the corner, z 16.3-17.0): z 16.05-16.65,
    # proud 0.25, continuous from the left rear arch round the tail to the right rear arch
    def rear_strip_path(zc):
        def side(sgn):
            out = []
            for x in np.arange(49.0, 76.0, 0.1):
                h = skin.ray_cast(Vector((x, sgn * 60.0, zc)), Vector((0, -sgn, 0)))
                if h[0] is None: continue
                if abs(h[1][1]) < abs(h[1][0]): break
                out.append(np.array(h[0]))
            return out
        back = []
        for y in np.arange(-26.0, 26.0001, 0.1):
            h = skin.ray_cast(Vector((90.0, y, zc)), Vector((-1, 0, 0)))
            if h[0] is None: continue
            if abs(h[1][0]) < abs(h[1][1]): continue
            back.append(np.array(h[0]))
        P = np.array(side(-1) + back + side(1)[::-1])
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); P = P[np.concatenate([[True], seg > 1e-4])]
        sa = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        t = np.arange(0, sa[-1], 0.12)
        Q = np.c_[np.interp(t, sa, P[:, 0]), np.interp(t, sa, P[:, 1])]
        for _ in range(3):
            Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        return Q
    ZR0, ZR1 = 16.05, 16.65
    Q = rear_strip_path(0.5 * (ZR0 + ZR1))
    T_ = np.gradient(Q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]
    Nn = np.c_[T_[:, 1], -T_[:, 0]]
    if np.mean(np.sum(Nn * (Q - [40.0, 0.0]), axis=1)) < 0: Nn = -Nn
    prof = [(-0.35, ZR0), (0.25, ZR0 + 0.06), (0.25, ZR1 - 0.06), (-0.35, ZR1)]
    Vs = [(q[0] + nn[0] * o, q[1] + nn[1] * o, z) for q, nn in zip(Q, Nn) for o, z in prof]
    Fs = []
    for i in range(len(Q) - 1):
        a_, c_ = i * 4, (i + 1) * 4
        for j in range(4):
            Fs.append((a_ + j, a_ + (j + 1) % 4, c_ + (j + 1) % 4, c_ + j))
    Fs.append((3, 2, 1, 0)); kk = (len(Q) - 1) * 4; Fs.append((kk, kk + 1, kk + 2, kk + 3))
    st = mk_mesh('chrome_strip_rear', Vs, Fs)
    bm = bmesh.new(); bm.from_mesh(st.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(st.data); bm.free()
    st.data.materials.append(M_SILV); colour_obs.append(st)
    cpy = st.copy(); cpy.data = st.data.copy(); cpy.name = 'strip_pocket_rear'; sc.collection.objects.link(cpy)
    inlay_cut.append(cpy)
    print('face parts', len(colour_obs), round(time.time() - t0, 1), 's')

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
    _st = _st + ['inlays'] if 'grooves' in _st else _st
    _ops = {'inlays': lambda: inlay_cut, 'wells': lambda: wells, 'cabin': lambda: [cav] + apert, 'cav': lambda: [cav], 'apert': lambda: apert,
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
    # boolean crossings within 0.2 um of a skin vertex can leave needle triangles: weld ONLY the vertices of such faces
    # (a global weld also merges legitimate near-coincident groove/aperture corners and makes non-manifold edges)
    nd0 = [f for f in bm.faces if f.calc_area() < 1e-9]
    if nd0:
        vs = list({v for f in nd0 for v in f.verts})
        bmesh.ops.remove_doubles(bm, verts=vs, dist=2e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=list({e for f in nd0 if f.is_valid for e in f.edges}), dist=2e-4)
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
    print('body cleanup: needles %d, nonmanifold after %d' % (len(nd0), sum(1 for e in bm.edges if not e.is_manifold)))
    bm.to_mesh(body.data); bm.free()
    for p in body.data.polygons: p.use_smooth = True
    try:
        body.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception:
        pass

    # ---------------------------------------------------------------- wheels (side photo crop of the rear wheel, master
    # front 3/4): 205/50 R16 tyre with a rounded shoulder (graphite), flat five-spoke alloy face in silver: thin outer lip,
    # five trapezoid windows (r 0.42-0.88 of the visible rim radius 6.84), five lug nuts on r 1.75, centre cap r 0.95,
    # face 0.5 inside the lip. Windows show the graphite backing (dark, as in the photo). Tyre flattened at z 0 (the
    # loaded contact patch; print floor) and an axle stub r 1.5 into the wheel-well wall (|y| 18.3) so nothing floats.
    def revolve(name, prof, c, side, nseg=96):
        V, F, idx = [], [], []
        for r, w in prof:
            if r < 1e-6:
                idx.append([len(V)] * nseg); V.append((c[0], c[1] + side * w, c[2]))
            else:
                idx.append(list(range(len(V), len(V) + nseg)))
                for i in range(nseg):
                    a = 2 * math.pi * i / nseg
                    V.append((c[0] + r * math.cos(a), c[1] + side * w, c[2] + r * math.sin(a)))
        n = len(prof)
        for k in range(n):
            A, Bq = idx[k], idx[(k + 1) % n]
            for i in range(nseg):
                q = [A[i], A[(i + 1) % nseg], Bq[(i + 1) % nseg], Bq[i]]
                q2 = [q[0]] + [v for j, v in enumerate(q[1:]) if v != q[j]]
                if q2[-1] == q2[0]: q2 = q2[:-1]
                if len(set(q2)) >= 3: F.append(tuple(q2))
        ob = mk_mesh(name, V, F)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        return ob

    def mk_box(name, lo, hi):
        V = [(a, b, c) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        ob = mk_mesh(name, V, F)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        return ob

    def arc(cr, cw, rad, a0, a1, n=8):
        return [(cr + rad * math.cos(t), cw + rad * math.sin(t)) for t in np.linspace(math.radians(a0), math.radians(a1), n)]

    def boolean(target, cutter, op='DIFFERENCE'):
        md = target.modifiers.new('b', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'MANIFOLD'
        bpy.context.view_layer.objects.active = target; bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(cutter, do_unlink=True)

    HW = TYRE_W / 2; RL = 6.84; RSH = 1.1; RB = 6.95
    y_well = 18.3
    tyre_prof = ([(0.0, -(TRACK_HALF - y_well + 0.5)), (1.5, -(TRACK_HALF - y_well + 0.5)), (1.5, -HW)]
                 + arc(TYRE_R - RSH, -HW + RSH, RSH, 270, 360) + arc(TYRE_R - RSH, HW - RSH, RSH, 0, 90)
                 + [(8.0, HW - 0.02), (7.4, HW - 0.12), (RB, HW - 0.25), (RB, 1.8), (0.0, 1.8)])
    rim_prof = [(0.0, 1.8), (RB, 1.8), (RB, HW - 0.25), (RL, HW - 0.15), (6.35, HW - 0.25), (6.2, 2.55),
                (0.95, 2.55), (0.95, 2.70), (0.5, 2.78), (0.0, 2.80)]
    for nm, x in (('F', AXLE_F), ('R', AXLE_R)):
        for sd, y in (('L', -TRACK_HALF), ('R', TRACK_HALF)):
            side = float(np.sign(y)); c = (x, y, WHEEL_Z)
            ty = revolve('wheel_tyre_%s%s' % (nm, sd), tyre_prof, c, side)
            ground = mk_box('gcut', (x - 15, y - 10, -5.0), (x + 15, y + 10, 0.0))
            boolean(ty, ground)
            ty.data.materials.append(M_GRAPH)
            rim = revolve('wheel_rim_%s%s' % (nm, sd), rim_prof, c, side)
            # five windows (trapezoids in polar: r 2.9-6.0, half-angle 13 deg inside, 23 deg outside; spoke at r 6 is 1.9 wide)
            for k in range(5):
                a0 = 2 * math.pi * k / 5 + math.radians(18)
                wpts = []
                for t in np.linspace(-1, 1, 9): wpts.append((2.9, a0 + t * math.radians(13)))
                for t in np.linspace(1, -1, 13): wpts.append((6.0, a0 + t * math.radians(23)))
                wpts = [(r * math.cos(a), r * math.sin(a)) for r, a in wpts]
                m_ = len(wpts)
                Vw = [(x + px, y + side * w, WHEEL_Z + pz) for w in (1.5, 3.6) for px, pz in wpts]
                Fw = [tuple(range(m_))[::-1], tuple(range(m_, 2 * m_))] + \
                     [(i, (i + 1) % m_, m_ + (i + 1) % m_, m_ + i) for i in range(m_)]
                cw = mk_mesh('wcut', Vw, Fw)
                bm = bmesh.new(); bm.from_mesh(cw.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cw.data); bm.free()
                boolean(rim, cw)
            # five lug nuts (r 0.47 on a 1.75 circle, 0.22 proud of the face)
            for k in range(5):
                a = 2 * math.pi * k / 5 + math.radians(18 + 36)
                nut = revolve('nut', [(0.0, 2.45), (0.47, 2.45), (0.47, 2.77), (0.0, 2.77)],
                              (x + 1.75 * math.cos(a), y, WHEEL_Z + 1.75 * math.sin(a)), side, 16)
                boolean(rim, nut, 'UNION')
            rim.data.materials.append(M_SILV)
            for o in (ty, rim):
                for p_ in o.data.polygons: p_.use_smooth = False

    # ---------------------------------------------------------------- one palette material per body (booleans leave
    # empty slots or the cutter's material behind: reset every mesh to exactly one material, all faces index 0)
    pal = {'body': M_BODY}
    for o in sc.objects:
        if o.type != 'MESH' or not o.data.polygons: continue
        m_ = pal.get(o.name) or next((m for m in o.data.materials if m is not None), None)
        if m_ is None: continue
        o.data.materials.clear(); o.data.materials.append(m_)
        o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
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
        if top:   # the reference profile starts and ends on the bumper bar faces
            return face(-90, 1, float(CL[0, 2]), zf) + mid + face(90, -1, zr, float(CL[-1, 2]))
        return face(-90, 1, float(UND[0, 2]), zf) + mid + face(90, -1, zr, float(UND[-1, 2]))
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
