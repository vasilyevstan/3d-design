#!/usr/bin/env python3
"""Round 20 Stage D: the design curves, their checks and the design-book sheets (plain Python, no Blender).

design.json holds every line of the body as a typed cubic B-spline (<= 10 control points, left side y <= 0 or the
centreline). Each curve names its sources and its checks:
  checks: traced photo lines {"cam", "line", "side" L|R, "trace": [f0, f1] part of the trace, "t": [t0, t1] part of
          the curve}; M2 = max(p90 trace->curve, p90 curve->trace) in mm (pixel * depth / focal), as round 19's
          metrics.py: curve samples only count within 3 mm of the trace and away from open trace ends.
  points: triangulated landmarks {"name", "side"} (agents/ref/points-solved.json, accepted only); 3D distance in mm.
Sheets: S1 body curves (M2 <= 0.5), S2 typed layout (<= 0.5), S3 face (<= 0.4), S4 tail (<= 0.5); a sheet passes
when every check passes. Iteration 37 is the control (its round-19 line values and its feature pixels from the ray
maps on the drive): it must fail.

    python3 Antares/scripts/design.py seed            # first design.json from stations.json (refuses to overwrite)
    python3 Antares/scripts/design.py tune CURVE ...  # move one curve's control points against its checks
    python3 Antares/scripts/design.py sheets [--round N]
"""
import argparse, json, os, sys
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

ANT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ANT, 'agents', 'ref')
DRIVE = os.environ.get('ANTARES_DRIVE', '/Volumes/BigMac_Ext/copilot_tmp/antares_r20')
R37 = os.environ.get('ANTARES_R37', '/Volumes/BigMac_Ext/copilot_tmp/antares_r19/iter/37/ray')
DESIGN = os.path.join(REF, 'design.json')
LIMIT = {'S1': 0.5, 'S2': 0.5, 'S3': 0.4, 'S4': 0.5}


def jload(p):
    with open(p) as f: return json.load(f)


# ---------------------------------------------------------------- cameras (Blender convention, as blueprint.py)
def qmat(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def cameras():
    C = {}
    for f in sorted(os.listdir(os.path.join(REF, 'cameras'))):
        c = jload(os.path.join(REF, 'cameras', f))
        if c.get('fit', {}).get('rms_mm') is not None or c.get('fit', {}).get('status', '').startswith('R20'):
            c['_R'] = qmat(c['rotation_quat_wxyz']); c['_k'] = c['lens_mm'] / c['sensor_width_mm'] * c['width']
            C[f[:-5]] = c
    return C


def project(c, P):
    """-> uv px (n,2) and depth mm (n,) along the view axis."""
    Pc = (np.atleast_2d(P) - np.asarray(c['location'])) @ c['_R']; d = -Pc[:, 2]; W = c['width']
    return np.c_[W/2 + Pc[:, 0]/d*c['_k'] - c['shift_x']*W, c['height']/2 - Pc[:, 1]/d*c['_k'] + c['shift_y']*W], d


# ---------------------------------------------------------------- curves
def knots(n, k=3):
    return np.r_[np.zeros(k), np.linspace(0, 1, n - k + 1), np.ones(k)]


CURVES = {}         # name -> curve, for curves drawn on other curves ('on')


def bspline(cp, t):
    P = np.asarray(cp, float); k = min(3, len(P) - 1)
    return BSpline(knots(len(P), k), P, k)(t)


def plan_at(name, s):
    """Point on plan curve `name` at arc length s (mm) from its start (the centreline)."""
    Q = bspline(CURVES[name]['cp'], np.linspace(0, 1, 800)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s = np.asarray(s, float); out = np.c_[[np.interp(s, L, Q[:, i]) for i in range(3)]].T
    over = s > L[-1]
    if over.any():      # continue straight along the end tangent
        tg = (Q[-1] - Q[-2]) / np.linalg.norm(Q[-1] - Q[-2]); out[over] = Q[-1] + np.outer(s[over] - L[-1], tg)
    return out


QUAD_N = 40


def quad_to_cp(q, half=False, n=QUAD_N):
    """Rounded quad in (s, z) on a band surface: q = [s_in, s_out, zb_in, zb_out, zt_in, zt_out, r]. Closed loop from
    mid-top, or (half) the open half from the centreline top round the outer end to the centreline bottom.
    -> (n, 2) dense polyline used as B-spline control points."""
    s0, s1, zb0, zb1, zt0, zt1, r = [float(v) for v in q]
    if half: s0 = 0.0
    TI, TO, BO, BI = np.array([s0, zt0]), np.array([s1, zt1]), np.array([s1, zb1]), np.array([s0, zb0])
    poly = [TI, TO, BO, BI] if half else [0.5 * (TI + TO), TO, BO, BI, TI, 0.5 * (TI + TO)]
    return _round_path(poly, [r] * len(poly), n)


def _corner(A, C, B, r):
    """Quadratic rounded corner at C between A and C, C and B: (P1, C, P2), r clamped to [0.15, 0.45 * each edge]."""
    rr = max(0.15, min(r, 0.45 * np.linalg.norm(A - C), 0.45 * np.linalg.norm(B - C)))
    return C + rr * (A - C) / (np.linalg.norm(A - C) + 1e-9), C, C + rr * (B - C) / (np.linalg.norm(B - C) + 1e-9)


def _round_path(poly, radii, n):
    rounded = [poly[0]]
    for i in range(1, len(poly) - 1):
        P1, C, P2 = _corner(poly[i - 1], poly[i], poly[i + 1], radii[i])
        u = np.linspace(0, 1, 9)[:, None]; rounded += list((1 - u) ** 2 * P1 + 2 * u * (1 - u) * C + u ** 2 * P2)
    rounded.append(poly[-1]); R = np.array(rounded)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]; t = np.linspace(0, L[-1], n)
    return np.c_[np.interp(t, L, R[:, 0]), np.interp(t, L, R[:, 1])]


POLY_N = 60


def poly_to_cp(V, n=POLY_N):
    """Closed rounded polygon in (s, z) on a band: V = [[s, z, r], ...] in loop order, each corner with its own radius (a
    lamp with a raked end and a stepped bottom). Starts mid first edge. -> (n, 2) dense polyline used as control points."""
    V = np.asarray(V, float).reshape(-1, 3); P = [V[i, :2] for i in range(len(V))]; k = len(P); m = 0.5 * (P[0] + P[1])
    return _round_path([m] + [P[i % k] for i in range(1, k + 1)] + [m], [0.0] + [V[i % k, 2] for i in range(1, k + 1)] + [0.0], n)


POLY_TAGS = ['in_top', 'out_top', 'out_bot', 'seam_bot', 'seam_bot_hi', 'in_bot']


def quad_to_poly(q, s_seam=None):
    """The six-corner lamp outline started from a rounded quad: inner top, outer top, outer bottom, the seam step on the
    bottom (indicator bottom, then the headlamp glass bottom) and inner bottom; tags POLY_TAGS."""
    s0, s1, zb0, zb1, zt0, zt1, r = [float(v) for v in q[:7]]; sj = s_seam if s_seam is not None else s0 + 0.7 * (s1 - s0)
    r = min(r, 1.5)
    return [[s0, zt0, r], [s1, zt1, r], [s1, zb1, r], [sj, zb1, 0.15], [sj - 0.05, zb0, 0.15], [s0, zb0, r]]


PROFILE_OFFSET = not os.environ.get('ANTARES_RULED_BANDS')     # 1 -> delta = 0 (the ruled band: GA1/GA4 negative control)
DELTA_FADE = {'fb_plan_hi': (15.5, 17.02), 'rb_plan_hi': (17.5, 18.3)}  # optA amendment 1 M1: smoothstep to 0 at the shelf edge


def band_delta(lo, hi, z):
    """Outward offset (mm) of the band's y-0 profile from the ruled band's centre at heights z (optA amendment 1): the
    profile is read from the typed curve itself, held at its end values outside its z range, and faded by a smoothstep
    to 0 at a bumper's top edge so the shelf edge stays the plan curve."""
    z = np.atleast_1d(np.asarray(z, float))
    sil = CURVES[hi].get('sil') or CURVES[lo].get('sil')
    if not PROFILE_OFFSET or not sil: return np.zeros_like(z)
    P = evaluate(CURVES[sil['profile']], 600); o = np.argsort(P[:, 2]); zl, zh = CURVES[lo]['cp'][0][2], CURVES[hi]['cp'][0][2]
    w = np.clip((z - zl) / (zh - zl), 0.0, 1.0); bx = plan_at(lo, [0.0])[0, 0] * (1 - w) + plan_at(hi, [0.0])[0, 0] * w
    d = np.interp(z, P[o, 2], P[o, 0]) - bx; d = -d if sil.get('side', 'max') == 'min' else d
    if hi in DELTA_FADE:
        a, b = DELTA_FADE[hi]; t = np.clip((z - a) / (b - a), 0.0, 1.0); d = d * (1 - (3 * t * t - 2 * t ** 3))
    return d


def band_xyz(lo, hi, s, z, cv=None):
    """The band surface S(s, z) = ruled blend of the two plan curves + band_delta(z) along the unit outward horizontal
    normal of the blended plan curve at s (optA amendment 1: one surface for the design and the model). Outside the band's
    heights the nearer plan curve is used (the under-roll below a bumper is its lower plan moved by the profile)."""
    cv = cv or {}; s = np.atleast_1d(np.asarray(s, float)); z = np.atleast_1d(np.asarray(z, float))
    zl, zh = CURVES[lo]['cp'][0][2], CURVES[hi]['cp'][0][2]; w = np.clip((z - zl) / (zh - zl), 0.0, 1.0)[:, None]
    P = on_plan(lo, s, cv) * (1 - w) + on_plan(hi, s, cv) * w; P[:, 2] = z
    d = band_delta(lo, hi, z)
    if np.any(d != 0):
        e = 0.05; T = (on_plan(lo, s + e, cv) - on_plan(lo, s - e, cv)) * (1 - w) + (on_plan(hi, s + e, cv) - on_plan(hi, s - e, cv)) * w
        n = np.c_[-T[:, 1], T[:, 0]]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        n *= np.where((n * P[:, :2]).sum(1) < 0, -1.0, 1.0)[:, None]; P[:, :2] += n * d[:, None]
    return P


def band_point(cv, s, z):
    lo, hi = cv['on']; return band_xyz(lo, hi, [s], [z], cv)[0]


def poly_corner_xyz(cv, V, tag):
    """3D middle of a poly corner's rounded arc (what a picker clicks as the corner)."""
    V = np.asarray(V, float).reshape(-1, 3); i = cv.get('poly_tags', POLY_TAGS).index(tag); k = len(V)
    P1, C, P2 = _corner(V[(i - 1) % k, :2], V[i, :2], V[(i + 1) % k, :2], V[i, 2])
    s, z = 0.25 * P1 + 0.5 * C + 0.25 * P2; return band_point(cv, s, z)


def shape_corner_xyz(cv, vec, name):
    """Corner landmark on a quad or poly outline, or None (then the nearest outline point judges it)."""
    tag = quad_corner(name)
    if tag is None: return None
    if 'poly' in cv: return poly_corner_xyz(cv, vec, tag) if tag in cv.get('poly_tags', POLY_TAGS) else None
    if 'quad' in cv: return quad_corner_xyz(cv, vec, tag)
    return None


def plan_len(name):
    Q = bspline(CURVES[name]['cp'], np.linspace(0, 1, 800)); return float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())


def on_plan(name, s, cv):
    """plan_at for an outline drawn on a band: s from the centreline, or ('from_end') back from the band's side end, so a
    line that runs mostly along the side keeps its place there when the centre moves. s < 0 is the mirrored (car-right)
    side, for an outline that crosses the centreline off-centre (the front plate)."""
    s = np.asarray(s, float)
    s = plan_len(name) - s if cv.get('from_end') else s
    P = plan_at(name, np.abs(s)); P[s < 0, 1] *= -1.0; return P


def quad_corner(name):
    """'in_top' / 'out_bot' ... for a landmark named after a lamp, plate or grille corner (tl_out_top, plate_R_bot_out@white),
    else None (then the nearest outline point is used)."""
    tk = set(name.split('@')[0].split('_'))
    io = 'out' if 'out' in tk else 'in' if 'in' in tk else None; tb = 'top' if 'top' in tk else 'bot' if 'bot' in tk else None
    return f'{io}_{tb}' if io and tb else None


def quad_corner_xyz(cv, q, which):
    """3D point of a quad's corner on its band (q = the 7 quad numbers): the middle of the rounded corner arc, which is
    what a picker clicks as the corner (r (1 - 1/sqrt 2) in from the sharp vertex in s and z)."""
    s0, s1, zb0, zb1, zt0, zt1, r = [float(v) for v in q[:7]]
    if cv.get('half'): s0 = 0.0
    s = s0 if which.startswith('in') else s1; z = dict(in_top=zt0, out_top=zt1, in_bot=zb0, out_bot=zb1)[which]
    rr = max(0.15, min(r, 0.45 * abs(s1 - s0), 0.45 * abs((zt0 if which.startswith('in') else zt1) - (zb0 if which.startswith('in') else zb1))))
    d = rr * (1 - 1 / np.sqrt(2)) if not (cv.get('half') and which.startswith('in')) else 0.0
    s += d if which.startswith('in') else -d; z += -d if which.endswith('top') else d
    return band_point(cv, s, z)


def tspan(t0, t1, m):
    """m parameters from t0 to t1; t1 < t0 on a closed outline runs through t = 1 -> 0 (a span across the loop start)."""
    return np.mod(np.linspace(t0, t1 + 1.0, m), 1.0) if t1 < t0 else np.linspace(t0, t1, m)


def evaluate(cv, m=200, t0=0.0, t1=1.0):
    t = tspan(t0, t1, m)
    if 'on' not in cv: return bspline(cv['cp'], t)
    sz = bspline(cv['cp'], t); lo, hi = cv['on']; return band_xyz(lo, hi, sz[:, 0], sz[:, 1], cv)


def band_visible(cv, m, t0, t1, side, cam):
    """For a curve drawn on a band ('on'): mask of samples whose band surface faces the camera (outward plan normal
    against the view ray). Hidden parts (round a corner, on the far side) are not seen, so they are not judged.
    None for other curves."""
    if 'on' not in cv: return None
    t = tspan(t0, t1, m); sz = bspline(cv['cp'], t); lo, hi = cv['on']
    zl, zh = CURVES[lo]['cp'][0][2], CURVES[hi]['cp'][0][2]; w = ((sz[:, 1] - zl) / (zh - zl))[:, None]
    e = 0.05; T = (on_plan(lo, sz[:, 0] + e, cv) - on_plan(lo, sz[:, 0] - e, cv)) * (1 - w) + (on_plan(hi, sz[:, 0] + e, cv) - on_plan(hi, sz[:, 0] - e, cv)) * w
    P = band_xyz(lo, hi, sz[:, 0], sz[:, 1], cv)
    n = np.c_[-T[:, 1], T[:, 0]]; n *= np.where((n * P[:, :2]).sum(1) < 0, -1.0, 1.0)[:, None]
    O = np.asarray(cam['location'], float)
    def vis(Pn, nn): return (nn * (Pn[:, :2] - O[:2])).sum(1) < 0
    if side == 'LR':
        Pm, nm = P[::-1] * [1, -1, 1], n[::-1] * [1, -1]
        return np.r_[vis(Pm, nm), vis(P, n)]
    if side == 'R': return vis(P * [1, -1, 1], n * [1, -1])
    return vis(P, n)


def sil_points(P, band, cam):
    """Profile points at y 0 -> the band points that make the side-view outline at the same heights (perspective: the
    outline of a rounded end is drawn by points nearer the camera, which look longer). band = [lo, hi, 'max'|'min']."""
    lo, hi, side = band; s = np.linspace(0.0, 45.0, 90); m = len(P)
    G = band_xyz(lo, hi, np.tile(s, m), np.repeat(P[:, 2], len(s))).reshape(m, len(s), 3)   # the surface S at the profile heights
    u = project(cam, G.reshape(-1, 3))[0][:, 0].reshape(len(P), len(s))
    j = np.argmax(u, 1) if side == 'max' else np.argmin(u, 1)
    return G[np.arange(len(P)), j]


def mirror(P, side):
    if side == 'LR': return np.r_[P[::-1] * [1, -1, 1], P]
    return P * [1, -1, 1] if side == 'R' else P


def fit_spline(pts, n, fixed=None):
    """Least-squares clamped cubic through an ordered 3D polyline (chord parameter); fixed = {axis: value}."""
    pts = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; s /= s[-1]
    k = 3; T = knots(n, k); B = BSpline.design_matrix(np.clip(s, 0, 1 - 1e-12), T, k).toarray()
    B[-1] = 0; B[-1, -1] = 1
    A = np.r_[B, 1e-3 * np.diff(np.eye(n), 2, axis=0)]
    P = np.linalg.lstsq(A, np.r_[pts, np.zeros((n - 2, 3))], rcond=None)[0]
    P[0], P[-1] = pts[0], pts[-1]
    for ax, v in (fixed or {}).items(): P[:, 'xyz'.index(ax)] = v
    return np.round(P, 3)


FAIR_R = 300.0      # mm: wrong-sign curvature tighter than this radius is a lump
STEP_MM = 5.0       # trust region: the most a control point moves in one tune


def curvature(cv, m=400):
    """Signed curvature in the curve's fairness plane (default: the two axes of largest extent) and the t samples."""
    f = cv.get('fair', {})
    if 'on' in cv:
        q = bspline(cv['cp'], np.linspace(0, 1, m)); ax = 'sz'
        d1 = np.gradient(q, axis=0); d2 = np.gradient(d1, axis=0)
        return np.linspace(0, 1, m), (d1[:, 0]*d2[:, 1] - d1[:, 1]*d2[:, 0]) / (np.linalg.norm(d1, axis=1)**3 + 1e-12), ax
    P = evaluate(cv, m)
    ax = f.get('plane') or ''.join(sorted('xyz'[i] for i in np.argsort(np.ptp(P, axis=0))[-2:]))
    q = P[:, ['xyz'.index(ax[0]), 'xyz'.index(ax[1])]]; d1 = np.gradient(q, axis=0); d2 = np.gradient(d1, axis=0)
    k = (d1[:, 0]*d2[:, 1] - d1[:, 1]*d2[:, 0]) / (np.linalg.norm(d1, axis=1)**3 + 1e-12)
    return np.linspace(0, 1, m), k, ax


def planes(cv):
    """Coordinate planes in which the curve is judged: its declared plane, else each plane that contains the
    curve's main direction and an axis spanning > 0.3 mm (a y-wiggle of a side-view line shows in plan). A plane
    across the main direction folds the curve onto itself and is never judged."""
    if 'on' in cv: return ['sz']
    if cv.get('fair', {}).get('plane'): return [cv['fair']['plane']]
    P = evaluate(cv, 200); e = np.ptp(P, axis=0); m = int(np.argmax(e))
    out = [''.join(sorted('xyz'[m] + 'xyz'[o])) for o in range(3) if o != m and e[o] > 0.3]
    return out or [''.join(sorted('xyz'[i] for i in np.argsort(e)[-2:]))]


def fairness(cv):
    """Lumps: samples whose curvature has the wrong sign (declared 'sign', else the |k|-weighted majority) and a
    radius under FAIR_R, outside the declared inflexion zones 'except' [[t0, t1], ...], in every judged plane.
    -> (count, tightest radius mm)"""
    if cv.get('type') in ('inset', 'hole') or cv.get('fair', {}).get('skip'): return 0, None
    f = cv.get('fair', {}); n, rmin = 0, None
    for pl in planes(cv):
        t, k, _ = curvature(dict(cv, fair=dict(f, plane=pl)))
        sg = f.get('sign') if len(planes(cv)) == 1 and f.get('sign') else (1 if (k * np.abs(k)).sum() >= 0 else -1)
        ok = np.ones_like(t, bool)
        for a, b in f.get('except', []): ok &= ~((t >= a) & (t <= b))
        ok[:4] = ok[-4:] = False
        bad = ok & (sg * k < -1.0 / FAIR_R); n += int(bad.sum())
        if bad.any():
            r = float(1.0 / np.max(-sg * k[bad])); rmin = round(r, 1) if rmin is None else min(rmin, round(r, 1))
    return n, rmin


def turns(cv):
    """Sign changes of the curvature in the curve's principal plane (fairness): count of inflexions."""
    P = evaluate(cv, 400); d1 = np.gradient(P, axis=0); d2 = np.gradient(d1, axis=0)
    n = np.cross(d1, d2); ax = np.argmax(np.abs(n).sum(0)); s = np.sign(np.round(n[:, ax] / (np.abs(n[:, ax]).max() + 1e-12), 3))
    s = s[s != 0]; return int((np.diff(s) != 0).sum())


# ---------------------------------------------------------------- sections from the rails
ZONES = [   # (x0, x1, rails bottom -> top); a rail is used where it spans the station
    (-64.0, -31.0, ['sill', 'rubbing_strip', 'shoulder', 'bonnet_shut', 'crown_bonnet']),
    (-31.0, 45.0, ['sill', 'rubbing_strip', 'shoulder', 'belt', 'dlo_top', 'crown_glass']),
    (45.0, 70.0, ['sill', 'rubbing_strip', 'shoulder', 'lid_shut', 'crown_deck'])]
STRIP_PROUD = 0.30


def rail_at(cv, x):
    """(y, z) where the curve crosses the station plane x (first crossing), or None."""
    P = evaluate(cv, 1500); f = P[:, 0] - x; i = np.flatnonzero(np.sign(f[:-1]) != np.sign(f[1:]))
    if not len(i): return None
    i = i[0]; a = f[i] / (f[i] - f[i + 1]); q = P[i] + a * (P[i + 1] - P[i]); return q[1], q[2]


def section_at(D, x, m=120):
    """Half section at station x: C2 spline in (y, z) through the rail crossings, horizontal at the crown.
    -> (points (m,3), list of (rail, y, z) used)."""
    from scipy.interpolate import CubicSpline, PchipInterpolator
    rails = next((r for a, b, r in ZONES if a <= x < b), None)
    if rails is None: return None, []
    used = []
    for r in rails:
        if r not in D['curves']: continue
        q = rail_at(D['curves'][r], x)
        if q is None: continue
        y, z = q
        if r == 'rubbing_strip': y += STRIP_PROUD       # the strip is proud of the skin
        used.append((r, y, z))
    if len(used) < 3 or not used[-1][0].startswith('crown'): return None, used
    Q = np.array([[u[1], u[2]] for u in used]); names = [u[0] for u in used]
    cuts = [0] + [i for i, n in enumerate(names) if n in CREASE_RAILS and 0 < i < len(names) - 1] + [len(names) - 1]
    if len(names) - 2 not in cuts: cuts.insert(-1, len(names) - 2)     # the panel top is its own camber arc
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        q = Q[a:b + 1]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        top = b == len(names) - 1
        if top:         # camber: z = zc - a y^2 from the last rail to the crown (horizontal there, never above it)
            yy = np.linspace(q[0, 0], 0.0, 40); ac = max(q[1, 1] - q[0, 1], 0.0) / q[0, 0] ** 2
            seg = np.c_[yy, q[1, 1] - ac * yy ** 2]
        else:
            nxt = cuts[cuts.index(b) + 1]
            slope = None
            if nxt == len(names) - 1 and names[b] not in CREASE_RAILS:   # meet the camber arc tangentially
                y0, z0 = Q[b]; ac = max(Q[-1, 1] - z0, 0.0) / y0 ** 2; tg = np.array([1.0, -2 * ac * y0]); slope = tg / np.linalg.norm(tg)
            start = (1, np.array([0.0, 1.0])) if a == 0 and names[0] == 'shoulder' else 'natural'   # widest line: vertical
            ctrl = None
            if len(q) == 2 and slope is not None and start != 'natural':   # both tangents known: quadratic Bezier, no overshoot
                A = np.c_[start[1], slope]
                if abs(np.linalg.det(A)) > 1e-6:
                    tt = np.linalg.solve(A, q[1] - q[0])
                    if tt[0] > 0 and tt[1] > 0: ctrl = q[0] + tt[0] * start[1]
            if ctrl is not None:
                u = np.linspace(0, 1, 40)[:, None]; seg = (1 - u) ** 2 * q[0] + 2 * u * (1 - u) * ctrl + u ** 2 * q[1]
            elif slope is not None or start != 'natural':
                seg = CubicSpline(s, q, bc_type=(start, (1, slope) if slope is not None else 'natural'))(np.linspace(0, s[-1], 40))
            elif len(q) == 2:
                seg = q[0] + np.outer(np.linspace(0, 1, 20), q[1] - q[0])
            else:       # shape-preserving between creases: never wider than its rails
                seg = PchipInterpolator(s, q, axis=0)(np.linspace(0, s[-1], 40))
        out.append(seg if not out else seg[1:])
    YZ = np.vstack(out); return np.c_[np.full(len(YZ), x), YZ], used


CREASE_RAILS = {'belt', 'dlo_top', 'rubbing_strip'}
SECTION_X = [-55.0, -20.0, 0.0, 20.0, 35.0, 60.0]
HALF_W = 55.64 / 2


def side_limit(D, cv, P):
    """Largest |y| a curve may reach at each sample P: the half-width (strips may stand proud of it); a face or tail band
    and everything drawn on it stay inside the widest line of the side (the shoulder)."""
    lim = np.full(len(P), HALF_W + (STRIP_PROUD if cv.get('type') == 'proud' else 0.0) + 0.05)
    band = cv.get('band') or cv.get('on')
    if (cv.get('side_cap') or (band and D['curves'].get(band[1], {}).get('side_cap'))) and 'shoulder' in D['curves']:
        S = evaluate(D['curves']['shoulder'], 400); lim = np.minimum(lim, -np.interp(P[:, 0], S[:, 0], S[:, 1]) + 0.05)
    return lim


def width_excess(D, cv):
    """How far (mm) the curve pokes out of the body (0 if inside)."""
    if cv.get('type') == 'section': return 0.0
    P = evaluate(cv, 400); return float(max(0.0, (np.abs(P[:, 1]) - side_limit(D, cv, P)).max()))


def section_point_dist(D, X):
    """Distance (mm) in the station plane from a landmark on the body (e.g. a shut end on the door-top crease) to the
    designed section through it."""
    P, _ = section_at(D, float(X[0]))
    if P is None: return 9.9
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 1:], axis=0), axis=1))]; t = np.linspace(0, L[-1], 800)
    Q = np.c_[np.interp(t, L, P[:, 1]), np.interp(t, L, P[:, 2])]
    return float(np.min(np.hypot(Q[:, 0] - X[1], Q[:, 1] - X[2])))


def section_checks(D):
    """Per station: widest |y| (must not pass the factory half-width) and lumps between creases."""
    out = []
    for x in SECTION_X:
        P, used = section_at(D, x)
        if P is None: out.append(dict(x=x, ok=False, why='rails missing: ' + ','.join(u[0] for u in used))); continue
        names = [u[0] for u in used]; YZ = P[:, 1:]
        d1 = np.gradient(YZ, axis=0); d2 = np.gradient(d1, axis=0)
        k = (d1[:, 0]*d2[:, 1] - d1[:, 1]*d2[:, 0]) / (np.linalg.norm(d1, axis=1)**3 + 1e-12)
        # exclude +-3 samples around crease rails
        ex = np.zeros(len(k), bool)
        for n, y, z in used:
            if n in CREASE_RAILS: ex |= np.hypot(YZ[:, 0] - y, YZ[:, 1] - z) < 1.0
        ex[:3] = ex[-3:] = True
        sg = 1 if (k[~ex] * np.abs(k[~ex])).sum() >= 0 else -1
        lumps = int((~ex & (sg * k < -1.0 / FAIR_R)).sum()); wid = float(-YZ[:, 0].min())
        out.append(dict(x=x, widest=round(wid, 3), z_widest=round(float(YZ[np.argmin(YZ[:, 0]), 1]), 2), lumps=lumps,
                        rails=names, ok=lumps == 0 and wid <= HALF_W + 0.05))
    return out


# ---------------------------------------------------------------- M2 (round-19 definition)
def resample2(a, step=1.0, closed=False):
    a = np.asarray(a, float); a = np.r_[a, a[:1]] if closed else a
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    s = np.linspace(0, d[-1], 1 + max(1, int(np.ceil(d[-1] / step))))
    return np.c_[np.interp(s, d, a[:, 0]), np.interp(s, d, a[:, 1])]


def trace_part(L, rng, box=None):
    a = np.asarray(L['pts'], float)
    if L.get('closed'): a = np.r_[a, a[:1]]
    if box is not None:      # keep the longest contiguous run of the trace inside the box
        a = resample2(a, 1.0); m = (a[:, 0] >= box[0]) & (a[:, 0] <= box[2]) & (a[:, 1] >= box[1]) & (a[:, 1] <= box[3])
        if L.get('closed') and m.any() and not m.all():
            k = int(np.argmin(m)); a, m = np.roll(a, -k, axis=0), np.roll(m, -k)
        e = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0])); runs = list(zip(e[::2], e[1::2]))
        i0, i1 = max(runs, key=lambda r: r[1] - r[0]) if runs else (0, 0); a = a[i0:i1]
    if rng and tuple(rng) != (0, 1):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]; d /= d[-1]
        s = np.linspace(rng[0], rng[1], 200); a = np.c_[np.interp(s, d, a[:, 0]), np.interp(s, d, a[:, 1])]
    return a


def m2(trace, q, mmpx_q, mmpx_t, closed=False, one_sided=None, censor=True):
    """trace (px, resampled 1 px), q model line px with mm/px each; -> (value, p90 T>M, p90 M>T). one_sided 'mt': the
    trace is partly an occlusion/silhouette edge with no counterpart on the model line, so only M>T is judged.
    censor=False (a declared homologous span): model samples 3 mm or more off the trace still count."""
    if not len(q): return None, None, None
    tq = cKDTree(q); d1, i1 = tq.query(trace); d1 = d1 * mmpx_t
    d2, ia = cKDTree(trace).query(q); d2 = d2 * mmpx_q
    ok = np.ones(len(q), bool) if closed else (ia >= max(2, int(0.03*len(trace)))) & (ia < len(trace) - max(2, int(0.03*len(trace))))
    d2 = d2[ok & (d2 < 3.0)] if censor else d2[ok]
    p1 = float(np.quantile(d1, 0.9)); p2 = float(np.quantile(d2, 0.9)) if len(d2) else p1
    return (p2 if one_sided == 'mt' else max(p1, p2)), p1, p2


class Ctx:
    def __init__(self):
        self.C = cameras(); self.L = {}
        for c in self.C:
            f = os.path.join(REF, 'lines', c + '.json')
            if os.path.exists(f): self.L[c] = jload(f)['lines']
        sp = os.path.join(REF, 'points-solved.json')
        self.P = {k: v for k, v in jload(sp)['points'].items() if v['accepted']} if os.path.exists(sp) else {}

    def check_line(self, cvs, ck, dense=1500):
        c = self.C[ck['cam']]; L = self.L[ck['cam']][ck['line']]
        tr = resample2(trace_part(L, ck.get('trace'), ck.get('box')), 1.0)
        runs = []
        for cv in cvs:
            P = evaluate(cv, dense if not ck.get('sil_band') else 300, *ck.get('t', (0, 1)))
            if ck.get('sil_band'): P = sil_points(P, ck['sil_band'], c)
            P = mirror(P, ck.get('side', 'L'))
            vm = band_visible(cv, dense, *ck.get('t', (0, 1)), ck.get('side', 'L'), c)
            if vm is None: runs.append(P); continue
            e = np.flatnonzero(np.diff(np.r_[0, vm.astype(int), 0]))       # visible runs only (no bridging across hidden parts)
            runs += [P[a:b] for a, b in zip(e[::2], e[1::2]) if b - a >= 2]
        if not runs: return 9.9, 9.9, 9.9
        q = np.vstack([resample_poly_px(*project(c, R)) for R in runs]); uv, d = q[:, :2], q[:, 2]
        mm_q = q[:, 2] / c['_k']
        mm_t = np.full(len(tr), np.median(d) / c['_k']); i = cKDTree(q[:, :2]).query(tr)[1]; mm_t = q[i, 2] / c['_k']
        return m2(tr, q[:, :2], mm_q, mm_t, closed=L.get('closed', False) and not ck.get('trace') and not ck.get('box'),
                  one_sided=ck.get('one_sided'), censor=not ck.get('declared'))

    def check_point(self, cv, pk):
        p = self.P.get(pk['name'])
        if p is None: return None
        X = np.asarray(p['xyz_L'], float); X = mirror(X[None], pk.get('side', 'L'))[0]
        Xc = shape_corner_xyz(cv, cv.get('poly', cv.get('quad')), pk['name'])     # a corner landmark judges the outline's corner
        if Xc is not None: return point_dist(mirror(Xc[None], pk.get('side', 'L')), X, pk)
        return point_dist(evaluate(cv, 4000), X, pk)


def surf_dist(lo, hi, X):
    """Plan distance (mm) from landmark X to the band surface S at X's height."""
    s = np.linspace(-1.0, 90.0, 1800); P = band_xyz(lo, hi, s, np.full(len(s), X[2]))
    return float(np.min(np.linalg.norm(P[:, :2] - X[:2], axis=1)))


def band_silhouette(lo, hi, prof, z0, z1, n=2, side='max'):
    """Band centre (y 0) x vs the centreline profile x at the two heights z0, z1 (mm). The outline itself is judged on
    the profile through sil_points, so the band and the profile describe one surface."""
    zl, zh = CURVES[lo]['cp'][0][2], CURVES[hi]['cp'][0][2]
    c0 = plan_at(lo, np.array([0.0]))[0, 0], plan_at(hi, np.array([0.0]))[0, 0]
    Pr = evaluate(CURVES[prof], 600); out = []
    for z in np.linspace(z0, z1, n):
        w = (z - zl) / (zh - zl); i = np.argmin(np.abs(Pr[:, 2] - z)); out.append(c0[0] * (1 - w) + c0[1] * w - Pr[i, 0])
    return np.array(out)


def point_dist(Q, X, pk):
    """Curve samples Q to a landmark X: 'xyz' 3D (default); 'xy' plan only (band-edge curves); 'y' half-breadth at
    the same x (a handle a little below a lengthwise line still gives the side's y there)."""
    axes = pk.get('axes') or ('xy' if pk.get('xy') else 'xyz')
    if axes == 'y':
        if not (Q[:, 0].min() <= X[0] <= Q[:, 0].max()): return 9.9
        i = int(np.argmin(np.abs(Q[:, 0] - X[0]))); return float(abs(abs(Q[i, 1]) - abs(X[1])))
    ax = ['xyz'.index(a) for a in axes]
    return float(np.min(np.linalg.norm(Q[:, ax] - X[ax], axis=1)))


def resample_poly_px(uv, d):
    """Densify a projected polyline to <= 0.5 px spacing, carrying depth."""
    seg = np.linalg.norm(np.diff(uv, axis=0), axis=1); n = np.maximum(1, np.ceil(seg / 0.5).astype(int))
    out = [np.c_[uv[i] + np.outer(np.arange(k) / k, uv[i+1] - uv[i]), d[i] + np.arange(k) / k * (d[i+1] - d[i])]
           for i, k in enumerate(n)]
    return np.vstack(out + [np.r_[uv[-1], d[-1]][None]])


# ---------------------------------------------------------------- iteration 37 control (round-19 ray maps)
def r37_lines():
    f = os.path.join(R37, 'metrics.json')
    if not os.path.exists(f): return {}
    m = jload(f); return {(c, k): v for c in ('photo-side', 'photo-front') for k, v in m.get(c, {}).get('lines', {}).items()}


def r37_pixels(cam):
    """Iteration 37's model feature pixels in the photo's pixel frame (for overlays), keyed as the traced lines."""
    f = os.path.join(R37, f'ray-{cam}.npz')
    if not os.path.exists(f): return {}
    from scipy.ndimage import binary_fill_holes, binary_erosion
    R = np.load(f); obj, xyz, names = R['obj'], R['xyz'], list(R['names']); h, w = obj.shape; hit = obj >= 0
    o = np.where(hit, obj, len(names))

    def sel(pre): return np.array([any(n.startswith(p) for p in pre) for n in names] + [False])

    def bnd(m): return np.argwhere(m & ~binary_erosion(m))[:, ::-1].astype(float)

    def rows(m, top=True):
        out = [(i, (np.flatnonzero(m[:, i])[0] if top else np.flatnonzero(m[:, i])[-1])) for i in np.flatnonzero(m.any(0))]
        return np.array(out, float).reshape(-1, 2)
    model = binary_fill_holes(hit & ~sel(('tyre', 'disc', 'rim', 'nut', 'liner', 'wheel_back', 'mirror', 'wiper', 'exhaust',
                                          'tub', 'seat', 'dash', 'interior'))[o])
    ys = np.sign(np.nan_to_num(xyz[..., 1])); X = np.nan_to_num(xyz[..., 0]); Z = np.nan_to_num(xyz[..., 2])

    def reg(pre, side=0):
        m = sel(pre)[o] & hit; return m & (ys == side) if side else m
    F = {'outline': bnd(model)}
    if cam == 'photo-side':
        win = model & (~hit | sel(('tub', 'seat', 'dash', 'interior'))[o]) & (np.arange(h)[:, None] < h*0.6)
        F.update(belt_L=rows(win, False), dlo_L=bnd(win), rubbing_strip_L=rows(reg(('strip_side', 'strip_door', 'strip_wing'))),
                 bumper_front_strip=rows(reg(('strip_front',))), bumper_rear_strip=rows(reg(('strip_rear',))),
                 tail_lamp_L=bnd(reg(('tail_',), -1)), lamp_opening_L=bnd(reg(('headlamp', 'indicator', 'lamp_'), -1)))
    elif cam == 'photo-front':
        body = sel(('body',))[o] & hit
        F.update(bonnet_front_edge=rows(body & (X < -64.0) & (Z > 19.9) & (np.abs(np.nan_to_num(xyz[..., 1])) < 25.0), False),
                 lamp_opening_R=bnd(reg(('headlamp', 'indicator', 'lamp_'), 1)), lamp_opening_L=bnd(reg(('headlamp', 'indicator', 'lamp_'), -1)),
                 grille_opening=bnd(reg(('grille',))), bumper_front_strip=rows(reg(('strip_front',), 1)),
                 foglamp_R=bnd(reg(('foglamp',), 1)), foglamp_L=bnd(reg(('foglamp',), -1)))
    elif cam == 'photo-rear-left':
        F.update(tail_lamp_L=bnd(reg(('tail_',), -1)))
    sc = jload(os.path.join(REF, 'cameras', cam + '.json'))['width'] / w
    return {k: v * sc for k, v in F.items()}


# ---------------------------------------------------------------- evaluate all sheets
def run_checks(D, ctx):
    res = []
    for name, cv in D['curves'].items():
        group = [D['curves'][g] for g in cv.get('with', [])] + [cv]
        for ck in cv.get('checks', []):
            if ck['cam'] not in ctx.C or ck['line'] not in ctx.L.get(ck['cam'], {}): continue
            v, p1, p2 = ctx.check_line(group if ck.get('union') else [cv], ck)
            res.append(dict(sheet=cv['sheet'], curve=name, kind='line', cam=ck['cam'], line=ck['line'], m2=v, t2m=p1, m2t=p2,
                            info=bool(ck.get('info'))))
        if cv.get('sil') and cv.get('band', [None, None])[1] == name:
            e = np.abs(band_silhouette(*cv['band'], cv['sil']['profile'], *cv['sil']['z'], side=cv['sil'].get('side', 'max')))
            res.append(dict(sheet=cv['sheet'], curve=name, kind='line', cam='photo-side', line='band_centre_tie', m2=float(np.percentile(e, 90))))
        for pk in (cv.get('surf_points', []) if cv.get('band', [None, None])[1] == name else []):   # reported once per band
            if pk['name'] in ctx.P:
                v = surf_dist(*cv['band'], np.asarray(ctx.P[pk['name']]['xyz_L'], float))
                res.append(dict(sheet=cv['sheet'], curve=name, kind='point', cam='3d', line=pk['name'] + '_on_band', m2=v))
        for pk in cv.get('sec_points', []):
            if pk['name'] in ctx.P:
                v = section_point_dist(D, np.asarray(ctx.P[pk['name']]['xyz_L'], float))
                res.append(dict(sheet=cv['sheet'], curve=name, kind='point', cam='3d', line=pk['name'] + '_on_section', m2=v))
        for pk in cv.get('points', []):
            v = ctx.check_point(cv, pk)
            if v is not None: res.append(dict(sheet=cv['sheet'], curve=name, kind='point', cam='3d', line=pk['name'] + '_' + pk.get('side', 'L'), m2=v,
                                              info=bool(pk.get('info'))))
    return res


ROSTER = os.path.join(REF, 'design-roster.json')


def row_key(x): return f"{x['curve']}@{x['cam']}:{x['line']}"


def roster():
    """Frozen required rows per sheet (curve@cam:line), independent of the candidate: a sheet fails when one is
    missing, not finite or demoted to info. Rows shown on purpose are listed under 'shown' with their reason."""
    return jload(ROSTER) if os.path.exists(ROSTER) else {}


def summary(res, D=None):
    out = {}; RO = roster().get('required', {})
    lumps = {n: fairness(cv) for n, cv in (D or {}).get('curves', {}).items()}
    judged = {x['curve'] for x in res if x['m2'] is not None}
    for s, lim in LIMIT.items():
        lp = [f'{n} ({c} samples, r {r} mm)' for n, (c, r) in lumps.items() if c and D['curves'][n]['sheet'] == s]
        for n, cv in (D or {}).get('curves', {}).items():
            e = width_excess(D, cv) if cv['sheet'] == s else 0.0
            if e > 0.05: lp.append(f'{n} outside the body by {e:.2f} mm')
        if s == 'S1' and D:
            for sc in section_checks(D):
                if not sc['ok']: lp.append(f"section x {sc['x']}: " + (sc.get('why') or f"widest {sc['widest']} (limit {HALF_W + 0.05:.2f}), lumps {sc['lumps']}"))
        nj = [n for n, cv in (D or {}).get('curves', {}).items() if cv['sheet'] == s and n not in judged
              and not (cv.get('band') and set(cv['band']) & judged)]        # a band is judged through either plan curve
        r = [x for x in res if x['sheet'] == s and x['m2'] is not None and not x.get('info')]   # info rows: shown, not judged
        inf = [x for x in res if x['sheet'] == s and x['m2'] is not None and x.get('info')]
        miss = [x for x in res if x['sheet'] == s and x['m2'] is None]
        got = {row_key(x): x for x in res if x['sheet'] == s}
        lost = [k for k in RO.get(s, []) if k not in got or got[k]['m2'] is None or not np.isfinite(got[k]['m2']) or got[k].get('info')]
        worst = sorted(r, key=lambda x: -x['m2'])[:3]
        out[s] = dict(n=len(r), limit=lim, mean=round(float(np.mean([x['m2'] for x in r])), 3) if r else None,
                      max=round(float(max([x['m2'] for x in r])), 3) if r else None,
                      fails=[f"{x['curve']}@{x['cam']}:{x['line']} {x['m2']:.2f}" for x in r if x['m2'] > lim],
                      missing=[f"{x['curve']}@{x['cam']}:{x['line']}" for x in miss],
                      worst=[f"{x['curve']}@{x['cam']}:{x['line']} {x['m2']:.2f} mm" for x in worst],
                      lumps=lp, not_judged=nj, info=[f"{x['curve']}@{x['cam']}:{x['line']} {x['m2']:.2f} mm" for x in inf], lost=lost,
                      passed=bool(r) and not miss and not lp and not nj and not lost and all(x['m2'] <= lim for x in r))
    return out


# ---------------------------------------------------------------- tune one curve against its checks
def _problem(D, ctx, name, smooth=0.02, prior=0.02, lock_ends=False, fairw=1.0):
    """One curve's tuning problem: start vector, residual function (all of its evidence and rules), and writers."""
    cv = D['curves'][name]; P0 = np.asarray(cv['cp'], float); n = len(P0)
    PL = planes(cv); SG = {}
    for pl in PL:
        _, k0, _ = curvature(dict(cv, fair=dict(cv.get('fair', {}), plane=pl)))
        SG[pl] = (cv.get('fair', {}).get('sign') if len(PL) == 1 and cv.get('fair', {}).get('sign') else (1 if (k0 * np.abs(k0)).sum() >= 0 else -1))
    fixed = cv.get('fixed', {}); free_ax = [0, 1] if 'on' in cv else [i for i, a in enumerate('xyz') if a not in fixed]
    if cv.get('zgrid'): free_ax = [0]       # an end-face profile is x(z): heights fixed on a grid, no hook or loop
    cams = {ck['cam'] for ck in cv.get('checks', [])}
    ypinned = bool([p for p in cv.get('points', []) if p['name'] in ctx.P])
    along_x = int(np.argmax(np.ptp(evaluate(cv, 100), axis=0))) == 0   # in both cameras y of a lengthwise line is seen at ~1/4 scale
    ywt = 0.0 if ('on' in cv or 1 not in free_ax) else (0.3 if along_x else 0.0) if ypinned else (1.0 if (cams <= {'photo-side'} or along_x) else 0.3)
    lockidx = set(cv.get('lock', [])) | ({0, n - 1} if lock_ends else set())
    var = [(i, a) for i in range(n) if i not in lockidx for a in free_ax if not (cv.get('plane_y') and a == 1)
           and not (cv.get('type') == 'plan' and i == 0 and a == 1)        # a plan curve starts on the centreline
           and not (cv.get('type') == 'plan' and i == 1 and a == 0)        # ... square to it (mirror-smooth): x1 = x0
           and not ('on' in cv and cv.get('half') and i == 0 and a == 0)  # so does a half outline on a band (s = 0)
           and not (cv.get('centre_start') and ((i == 0 and a == 0) or (i == 1 and a == 1)))]   # a rider crossing the centre
    if cv.get('plane_y') and 1 in free_ax: var.append((-1, 1))   # an arch lip lies in one y plane on the body side
    obs = []
    riders = [(rn, rc) for rn, rc in D['curves'].items() if name in rc.get('on', [])] if cv.get('type') == 'plan' else []
    sil = cv.get('sil')
    if cv.get('surface_only'): riders = []      # the band is set by surface evidence; its riders are fitted inside it
    for rn, rc in riders:         # a plan curve is judged through the outlines drawn on it (held)
        for ck in rc.get('checks', []):
            if ck.get('info'): continue        # unreliable evidence never steers the design
            if ck['cam'] in ctx.C and ck['line'] in ctx.L.get(ck['cam'], {}):
                c = ctx.C[ck['cam']]; tr = resample2(trace_part(ctx.L[ck['cam']][ck['line']], ck.get('trace'), ck.get('box')), 3.0)
                obs.append((dict(ck, rider=rn), c, tr, []))
    for ck in cv.get('checks', []):
        if ck.get('info'): continue        # unreliable evidence never steers the design
        if ck['cam'] in ctx.C and ck['line'] in ctx.L.get(ck['cam'], {}):
            c = ctx.C[ck['cam']]; tr = resample2(trace_part(ctx.L[ck['cam']][ck['line']], ck.get('trace'), ck.get('box')), 3.0)
            other = [project(c, mirror(evaluate(D['curves'][g], 600), ck.get('side', 'L'))) for g in cv.get('with', [])] if ck.get('union') else []
            obs.append((ck, c, tr, other))
    if cv.get('sil'):           # a band's plan shape draws the end outline: judge it there too (through the profile)
        prof = cv['sil']['profile']
        for ck in D['curves'][prof].get('checks', []):
            if ck.get('sil_band') and name in ck['sil_band'][:2] and ck['cam'] in ctx.C and ck['line'] in ctx.L.get(ck['cam'], {}):
                c = ctx.C[ck['cam']]; tr = resample2(trace_part(ctx.L[ck['cam']][ck['line']], ck.get('trace'), ck.get('box')), 3.0)
                obs.append((dict(ck, rider=prof), c, tr, []))
    secp = [np.asarray(ctx.P[pk['name']]['xyz_L'], float) for pk in cv.get('sec_points', []) if pk['name'] in ctx.P]
    pts = [(dict(pk, curve=rn), mirror(np.asarray(ctx.P[pk['name']]['xyz_L'], float)[None], pk.get('side', 'L'))[0])
           for rn, rc in [(name, cv)] + riders for pk in rc.get('points', []) if pk['name'] in ctx.P and not pk.get('info')]   # riders' points judge a plan curve too

    if 'quad' in cv:        # a rounded quad is tuned through its 7 numbers (the centreline side fixed for a half; 'lock' = held numbers)
        Q0 = np.asarray(cv['quad'], float)
        var = [(i, 'q') for i in range(7) if not (cv.get('half') and i == 0) and not (cv.get('rect') and i in (3, 5)) and i not in cv.get('lock', [])]
    if 'poly' in cv:        # a rounded polygon: every corner's s, z and radius
        Q0 = np.asarray(cv['poly'], float).ravel(); var = [(i, 'q') for i in range(len(Q0))]

    spts = [(pk, mirror(np.asarray(ctx.P[pk['name']]['xyz_L'], float)[None], 'L')[0])
            for pk in cv.get('surf_points', []) if pk['name'] in ctx.P]      # landmarks that lie on this band surface
    allriders = [D['curves'][rn] for rn, rc in D['curves'].items() if name in rc.get('on', [])] if cv.get('type') == 'plan' else []
    if spts or sil or allriders: CURVES[name] = cv
    endcap = None
    if (cv.get('side_cap') or cv.get('end_along_side')) and cv.get('type') == 'plan' and 'shoulder' in D['curves']:   # ends on/along the side
        S = evaluate(D['curves']['shoulder'], 400); endcap = (S[:, 0], S[:, 1], np.gradient(S[:, 1], S[:, 0]))

    def qnow(p):
        q = Q0.copy()
        for j, (i, _) in enumerate(var): q[i] = p[j]
        if cv.get('rect'): q[3], q[5] = q[2], q[4]
        return q

    def build(p):
        if 'poly' in cv: return poly_to_cp(qnow(p), cv.get('poly_n', POLY_N))
        if 'quad' in cv:
            q = Q0.copy()
            for j, (i, _) in enumerate(var): q[i] = p[j]
            if cv.get('rect'): q[3], q[5] = q[2], q[4]        # plates and grille: level top and bottom edges
            return quad_to_cp(q, cv.get('half', False))
        P = P0.copy()
        for j, (i, a) in enumerate(var):
            if i < 0: P[:, a] = p[j]
            else: P[i, a] = p[j]
        if cv.get('type') == 'plan': P[1, 0] = P[0, 0]
        if cv.get('centre_start'):      # a line drawn across an end starts on the centreline and crosses it level
            P[0, 0] = plan_len(cv['on'][1]) if cv.get('from_end') else 0.0; P[1, 1] = P[0, 1]
        return P

    def res(p, blocks=False):
        P = build(p); c2 = dict(cv, cp=P); r = []
        if riders or spts or sil or allriders: CURVES[name] = c2
        Pw = evaluate(c2, 300); r.append(100.0 * np.maximum(0.0, np.abs(Pw[:, 1]) - side_limit(D, c2, Pw)))   # nothing pokes out
        if endcap is not None:      # riders run on past the end along its tangent: so the end runs along the side
            sx, sy, sg = endcap; d_ = P[-1] - P[-2]
            if cv.get('side_cap'): r.append([5.0 * (abs(P[-1, 1]) + np.interp(P[-1, 0], sx, sy))])
            if cv.get('end_y') is not None: r.append([3.0 * (P[-1, 1] - cv['end_y'])])   # flush with the side below
            r.append([5.0 * (d_[1] - np.interp(P[-1, 0], sx, sg) * d_[0]) / (np.hypot(d_[0], d_[1]) + 1e-9)])
        for ck, c, tr, other in obs:
            src = D['curves'][ck['rider']] if ck.get('rider') else c2
            Q = evaluate(src, 600 if not ck.get('sil_band') else 200, *ck.get('t', (0, 1)))
            if ck.get('sil_band'): Q = sil_points(Q, ck['sil_band'], c)
            Q = mirror(Q, ck.get('side', 'L'))
            vm = band_visible(src, 600, *ck.get('t', (0, 1)), ck.get('side', 'L'), c)
            if vm is None or vm.sum() < 2: vm = np.ones(len(Q), bool)       # hidden samples: no weight (fixed length)
            uv, d = project(c, Q)
            UV = np.vstack([uv[vm]] + [o[0] for o in other]); DD = np.concatenate([d[vm]] + [o[1] for o in other])
            tq = cKDTree(UV); dd, ii = tq.query(tr)
            r.append(dd * DD[ii] / c['_k'] * ck.get('w', 1.0) * (0.0 if ck.get('one_sided') == 'mt' else 1.0))   # occlusion-bounded
            dd2 = cKDTree(tr).query(uv)[0] * d / c['_k']; dd2 = np.where(dd2 < 3.0, dd2, 3.0 + 0.1 * (dd2 - 3.0)) * vm
            r.append(0.5 * dd2[::4] * ck.get('w', 1.0))
        if cv.get('meets'):         # meets another outline's edge at the centre (bumper bar top = grille bottom)
            m_ = cv['meets']; g_ = CURVES.get(m_['curve'], D['curves'][m_['curve']])
            r.append([m_.get('w', 5.0) * (P[0, 1] - float(np.asarray(g_['quad'], float)[m_['quad_i']]))])
        for pk, X in spts:
            r.append([surf_dist(*cv['band'], X) * pk.get('w', 2.0)])
        if secp:
            D2 = dict(D, curves=dict(D['curves'], **{name: c2}))
            r.append([section_point_dist(D2, X) * 2.0 for X in secp])
        if sil: r.append(band_silhouette(*cv['band'], sil['profile'], *sil['z'], side=sil.get('side', 'max')) * sil.get('w', 2.0))
        for pk, X in pts:
            rc_ = cv if pk['curve'] == name else D['curves'][pk['curve']]
            Xc = shape_corner_xyz(rc_, (qnow(p) if rc_ is cv else rc_.get('poly', rc_.get('quad'))), pk['name']) if ('poly' in rc_ or 'quad' in rc_) else None
            if Xc is not None: Q = mirror(Xc[None], pk.get('side', 'L'))
            else: Q = evaluate(dict(cv, cp=P) if pk['curve'] == name else D['curves'][pk['curve']], 1500)
            r.append([point_dist(Q, X, pk) * pk.get('w', 2.0)])
        if 'on' in cv:              # an outline drawn on a band stays inside it (no extrapolation above, below or past the centre)
            zl_, zh_ = CURVES[cv['on'][0]]['cp'][0][2], CURVES[cv['on'][1]]['cp'][0][2]
            past = (np.maximum(0.0, P[:, 0] - plan_len(cv['on'][1])) if cv.get('from_end')
                    else np.zeros(len(P)) if cv.get('cross_centre') else np.maximum(0.0, -P[:, 0]))   # never past the centre (unless ruled across it)
            r.append(30.0 * np.r_[np.maximum(0.0, P[:, 1] - zh_ - 0.05), np.maximum(0.0, zl_ - 0.05 - P[:, 1]), past])
        if cv.get('zmono'):         # a centreline end profile climbs: no hook at its top
            r.append(30.0 * np.maximum(0.0, -cv['zmono'] * np.diff(P[:, 2])))
        if fairw and cv.get('type') not in ('inset', 'hole') and not cv.get('fair', {}).get('skip'):
            for pl in PL:
                t, k, _ = curvature(dict(cv, cp=P, fair=dict(cv.get('fair', {}), plane=pl)), 200); ok = np.ones_like(t, bool)
                for a_, b_ in cv.get('fair', {}).get('except', []): ok &= ~((t >= a_) & (t <= b_))
                ok[:3] = ok[-3:] = False
                r.append(fairw * np.where(ok, np.maximum(0.0, -SG[pl] * k - 0.5 / FAIR_R), 0.0) * 300.0)
        r.append(smooth * np.diff(P, 2, axis=0).ravel() * 10)
        r.append(prior * (P - P0).ravel())
        if ywt: r.append(ywt * (P[:, 1] - P0[:, 1]))      # y without a 3D point is weakly seen: it moves mainly to remove a lump
        if blocks: return r
        return np.concatenate([np.atleast_1d(x) for x in r])
    p0 = np.array([Q0[i] if a == 'q' else P0[:, a].mean() if i < 0 else P0[i, a] for i, a in var])

    def finish(x):
        if 'quad' in cv: cv['quad'] = np.round(qnow(x), 3).tolist()
        if 'poly' in cv: cv['poly'] = np.round(qnow(x), 3).reshape(-1, 3).tolist()
        cv['cp'] = np.round(build(x), 3).tolist(); CURVES[name] = cv

    def state(x):       # the curve at x, as the other curves of a joint solve see it
        c2 = dict(cv, cp=build(x))
        if 'quad' in cv: c2['quad'] = qnow(x).tolist()
        if 'poly' in cv: c2['poly'] = qnow(x).reshape(-1, 3).tolist()
        return c2
    return dict(name=name, cv=cv, p0=p0, res=res, finish=finish, state=state,
                desc=lambda: (name, 'obs', [(o[0].get('rider', name), o[0]['cam'], o[0]['line']) for o in obs], 'spts', len(spts), 'sil', bool(sil), 'pts', len(pts)))


def tune(D, ctx, name, **kw):
    pr = _problem(D, ctx, name, **kw); p0, res = pr['p0'], pr['res']
    s = least_squares(res, p0, loss='soft_l1', f_scale=0.3, diff_step=1e-4, max_nfev=300,
                      bounds=(p0 - STEP_MM, p0 + STEP_MM))       # a design round moves a control point <= STEP_MM
    if os.environ.get('TUNE_DEBUG'):
        print(*pr['desc']())
        for k, (b0, b1) in enumerate(zip(res(p0, True), res(s.x, True))):
            print(f'  block {k:2d} n {np.size(b1):4d}  ss {np.sum(np.square(b0)):9.3f} -> {np.sum(np.square(b1)):9.3f}')
    before = float(np.sqrt(np.mean(res(p0) ** 2))); after = float(np.sqrt(np.mean(res(s.x) ** 2)))
    pr['finish'](s.x)
    return after, before


def tune_group(D, ctx, names, **kw):
    """Joint solve of coupled curves (a band, the outlines drawn on it, its end profile, the next band): all of their
    evidence at once, so they stop trading residuals pass after pass. -> (after, before) rms, per-curve rms after."""
    prs = [_problem(D, ctx, n, **kw) for n in names]; cut = np.cumsum([0] + [len(p['p0']) for p in prs])
    orig = {p['name']: p['cv'] for p in prs}; sl = list(zip(prs, cut[:-1], cut[1:]))

    def put(x):
        for p, a, b in sl:
            c2 = p['state'](x[a:b]); D['curves'][p['name']] = c2; CURVES[p['name']] = c2

    def res(x):
        put(x); return np.concatenate([p['res'](x[a:b]) for p, a, b in sl])
    p0 = np.concatenate([p['p0'] for p in prs])
    try:
        before = float(np.sqrt(np.mean(res(p0) ** 2)))
        s = least_squares(res, p0, loss='soft_l1', f_scale=0.3, diff_step=1e-4, max_nfev=150, bounds=(p0 - STEP_MM, p0 + STEP_MM))
        put(s.x); after = float(np.sqrt(np.mean(res(s.x) ** 2)))
        each = {p['name']: round(float(np.sqrt(np.mean(p['res'](s.x[a:b]) ** 2))), 3) for p, a, b in sl}
    finally:
        for n, cv in orig.items(): D['curves'][n] = cv; CURVES[n] = cv
    for p, a, b in sl: p['finish'](s.x[a:b])
    return after, before, each


# ---------------------------------------------------------------- drawing
def draw_overlays(D, ctx, res, out, r37=True):
    from PIL import Image, ImageDraw
    os.makedirs(out, exist_ok=True)
    byc = {}
    for name, cv in D['curves'].items():
        for ck in cv.get('checks', []): byc.setdefault(ck['cam'], []).append((name, cv, ck))
    for cam, items in byc.items():
        c = ctx.C.get(cam)
        if c is None: continue
        path = os.path.join(REF, 'photos', c['image'])
        if not os.path.exists(path): continue
        im = Image.open(path).convert('RGB'); dr = ImageDraw.Draw(im); W = im.width; lw = max(2, W // 900)
        if r37:
            from scipy.ndimage import maximum_filter
            m = np.zeros((im.height, im.width), bool)
            for k, q in r37_pixels(cam).items():
                q = np.round(q).astype(int); q = q[(q[:, 0] >= 0) & (q[:, 0] < W) & (q[:, 1] >= 0) & (q[:, 1] < im.height)]
                m[q[:, 1], q[:, 0]] = True
            m = maximum_filter(m, size=lw); a = np.asarray(im).copy(); a[m] = (255, 40, 200)
            im = Image.fromarray(a); dr = ImageDraw.Draw(im)
        drawn = set()
        for name, cv, ck in items:
            L = ctx.L.get(cam, {}).get(ck['line'])
            if L is not None:
                a = trace_part(L, ck.get('trace'), ck.get('box')); dr.line([tuple(p) for p in a], fill=(0, 200, 255), width=lw)
            key = (name, ck.get('side', 'L'))
            if key in drawn: continue
            drawn.add(key); uv, d = project(c, mirror(evaluate(cv, 600), ck.get('side', 'L')))
            vm = band_visible(cv, 600, 0, 1, ck.get('side', 'L'), c)      # parts facing away are not drawn (no false loops)
            ok = (d > 0) & (vm if vm is not None else True)
            e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
            for a_, b_ in zip(e[::2], e[1::2]):
                if b_ - a_ >= 2: dr.line([tuple(p) for p in uv[a_:b_]], fill=(40, 255, 40), width=lw)
        for p in ctx.P.values():
            for side in ('L', 'R'):
                uv, d = project(c, mirror(np.asarray(p['xyz_L'])[None], side))
                if d[0] > 0: u, v = uv[0]; dr.ellipse([u - 3*lw, v - 3*lw, u + 3*lw, v + 3*lw], outline=(255, 230, 0), width=lw)
        rows = [x for x in res if x['cam'] == cam]
        txt = '  '.join(f"{x['line']} {x['m2']:.2f}" + (f"/37 {R37L[(cam, x['line'])]:.2f}" if (cam, x['line']) in R37L else '')
                        for x in rows if x['m2'] is not None)
        bb = np.vstack([project(c, mirror(evaluate(cv, 100), ck.get('side', 'L')))[0] for _, cv, ck in items])
        x0, y0 = np.maximum(bb.min(0) - 0.06 * W, 0); x1, y1 = np.minimum(bb.max(0) + 0.06 * W, [W, im.height])
        im = im.crop((int(x0), int(y0), int(x1), int(y1))); im.thumbnail((2400, 2400))
        canvas = Image.new('RGB', (im.width, im.height + 60), 'white'); canvas.paste(im, (0, 0))
        ImageDraw.Draw(canvas).text((8, im.height + 6), f'{cam}: green design, cyan trace, magenta iteration 37, yellow triangulated points',
                                    fill=(0, 0, 0)); ImageDraw.Draw(canvas).text((8, im.height + 30), txt[:400], fill=(0, 0, 0))
        canvas.save(os.path.join(out, f'{cam}.jpg'), quality=90)


TYPE_COL = {'profile': (20, 20, 20), 'edge': (20, 20, 20), 'crease': (200, 30, 30), 'shut': (30, 90, 220), 'step': (230, 130, 0),
            'inset': (140, 40, 170), 'proud': (20, 150, 60), 'hole': (110, 110, 110), 'radius': (200, 120, 160), 'plan': (0, 170, 190),
            'section': (150, 150, 150)}


def draw_book(D, S, out, rnd):
    """Curves-only design book (no photos): S1 body curves, S2 typed layout, S3 face 4:1, S4 tail 4:1."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True); CURVES.update(D['curves'])
    F = ImageFont.load_default(size=22); Fs = ImageFont.load_default(size=17)
    polys = {n: evaluate(cv, 500) for n, cv in D['curves'].items()}
    secs = [section_at(D, x)[0] for x in SECTION_X]

    def panel(img, box, view, scale, centre, names, both=True, sections=False, title=''):
        x0, y0, x1, y1 = box
        sub = Image.new('RGB', (x1 - x0, y1 - y0), 'white'); dr = ImageDraw.Draw(sub)     # clipped to the panel's box
        cx, cy = (x1 - x0) / 2, (y1 - y0) / 2
        def tf(P):
            if view == 'side': u, v = P[:, 0], P[:, 2]
            elif view == 'plan': u, v = P[:, 0], -P[:, 1]
            elif view == 'front': u, v = -P[:, 1], P[:, 2]
            else: u, v = P[:, 1], P[:, 2]
            return np.c_[cx + (u - centre[0]) * scale, cy - (v - centre[1]) * scale]
        if sections:
            for P in secs:
                if P is None: continue
                for sd in ((1, -1) if both else (1,)):
                    dr.line([tuple(p) for p in tf(P * [1, sd, 1])], fill=TYPE_COL['section'], width=2)
        for n in names:
            cv = D['curves'][n]; P = polys[n]; col = TYPE_COL.get(cv.get('type'), (0, 0, 0))
            for sd in ((1, -1) if both and cv.get('fixed', {}).get('y') != 0.0 and not cv.get('cross_centre') else (1,)):
                q = tf(P * [1, sd, 1]); dr.line([tuple(p) for p in q], fill=col, width=3 if view != 'front' else 2)
        img.paste(sub, (x0, y0)); dr = ImageDraw.Draw(img); dr.rectangle(box, outline=(200, 200, 200))
        dr.text((x0 + 8, y0 + 6), title, fill=(0, 0, 0), font=Fs)
    def frame_numbers(img, sheet, y):
        v = S[sheet]; dr = ImageDraw.Draw(img)
        dr.text((30, y), f"{sheet} {'PASS' if v['passed'] else 'FAIL'}: {v['n']} checks, mean {v['mean']} mm, max {v['max']} mm "
                f"(limit {v['limit']}); round {rnd}", fill=(0, 0, 0), font=F)
        wrong = ['STILL-WRONG: ' + ('; '.join(v['worst']) or 'no checks')] + \
                ([f"lumps: {'; '.join(v['lumps'])}"] if v['lumps'] else []) + \
                ([f"NOT JUDGED: {', '.join(v['not_judged'])}"] if v['not_judged'] else []) + \
                ([f"INFO (shown, not judged: layout, other car or weak view): {', '.join(v['info'])}"] if v.get('info') else []) + \
                ([f"LOST (required row missing): {', '.join(v['lost'])}"] if v.get('lost') else [])
        for i, w in enumerate(wrong): dr.text((30, y + 32 + 26 * i), w[:230], fill=(170, 0, 0), font=Fs)
    def legend(img, y):
        dr = ImageDraw.Draw(img); x = 30
        for t, c in TYPE_COL.items():
            dr.line([(x, y + 10), (x + 40, y + 10)], fill=c, width=4); dr.text((x + 46, y), t, fill=(0, 0, 0), font=Fs); x += 150
    body = [n for n, cv in D['curves'].items() if cv['sheet'] in ('S1', 'S2')]
    allc = list(D['curves'])
    sc = 15.0
    # S1 and S2: side, plan, front, rear
    for sheet, names, secs_on in (('S1', [n for n in body if D['curves'][n]['sheet'] == 'S1'], True), ('S2', allc, False)):
        img = Image.new('RGB', (2600, 2100), 'white'); dr = ImageDraw.Draw(img)
        dr.text((30, 20), f'Antares design book, {sheet}: ' + ('body curves and sections' if sheet == 'S1' else 'typed layout (all lines)'),
                fill=(0, 0, 0), font=ImageFont.load_default(size=30))
        panel(img, (30, 70, 2330, 820), 'side', sc, (0, 23), names, both=False, title='side (left), 15 px/mm')
        panel(img, (30, 840, 2330, 1730), 'plan', sc, (0, 0), names, sections=False, title='plan')
        panel(img, (2340, 70, 2590, 820), 'front', 4.4, (0, 23), names, sections=secs_on, title='front')
        panel(img, (2340, 840, 2590, 1730), 'rear', 4.4, (0, 23), names, sections=secs_on, title='rear / sections')
        legend(img, 1745); frame_numbers(img, sheet, 1790); img.save(os.path.join(out, f'design-{sheet}.png'))
    for sheet, centre, view in (('S3', (0, 17), 'front'), ('S4', (0, 22), 'rear')):
        names = [n for n in allc if D['curves'][n]['sheet'] in ('S1', 'S2', sheet)]
        img = Image.new('RGB', (2600, 2100), 'white'); dr = ImageDraw.Draw(img)
        dr.text((30, 20), f"Antares design book, {sheet}: {'face' if sheet == 'S3' else 'tail'} at 4:1 ({view} elevation and side)",
                fill=(0, 0, 0), font=ImageFont.load_default(size=30))
        panel(img, (30, 70, 1700, 1500), view, 4 * sc * 0.48, centre, names, title=f'{view} elevation, 4:1 of the S1 scale x 0.48')
        xr = (-64.0, 23.0) if sheet == 'S3' else (64.0, 23.0)
        panel(img, (1710, 70, 2590, 1500), 'side', 4 * sc * 0.48, xr, names, both=False, title='side, same scale')
        legend(img, 1745); frame_numbers(img, sheet, 1790); img.save(os.path.join(out, f'design-{sheet}.png'))


R37L = r37_lines()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['seed', 'tune', 'sheets', 'roster'])
    ap.add_argument('curves', nargs='*'); ap.add_argument('--round', default='d1'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--smooth', type=float, default=0.02); ap.add_argument('--no-images', action='store_true')
    ap.add_argument('--group', action='store_true', help='tune the listed curves jointly')
    ap.add_argument('--keep', help='seed: rebuild settings and checks, keep the control points of this design where they fit')
    a = ap.parse_args()
    if a.cmd == 'seed':
        if os.path.exists(DESIGN) and not a.force: sys.exit('design.json exists; use --force')
        from design_seed import seed
        D = seed()
        if a.keep:          # a round starts from the previous accepted design; the seed only brings new settings and evidence
            K = jload(a.keep)['curves']; kept, fresh = [], []
            for n, cv in D['curves'].items():
                k = K.get(n)
                if k and 'poly' in cv and 'quad' in k:     # a kept quad seeds the new poly outline
                    CURVES.update(D['curves']); CURVES.update({kk: vv for kk, vv in K.items() if kk in cv.get('on', [])})
                    cv['poly'] = quad_to_poly(k['quad'], cv.get('s_seam')); cv['cp'] = np.round(poly_to_cp(cv['poly'], cv.get('poly_n', POLY_N)), 3).tolist()
                    kept.append(n + ' (quad->poly)'); continue
                if k and np.shape(k.get('cp')) == np.shape(cv.get('cp')) and ('quad' in k) == ('quad' in cv) and ('poly' in k) == ('poly' in cv):
                    cv['cp'] = k['cp']
                    if 'quad' in k: cv['quad'] = k['quad']
                    if 'poly' in k: cv['poly'] = k['poly']
                    kept.append(n)
                else: fresh.append(n)
            D.setdefault('log', []).append(dict(seed_keep=os.path.basename(a.keep), fresh=fresh))
            print(f'kept {len(kept)} curves from {a.keep}; fresh from the seed: {fresh}')
        json.dump(D, open(DESIGN, 'w'), indent=1); print('wrote', DESIGN); return
    D = jload(DESIGN); CURVES.update(D['curves']); ctx = Ctx()
    if a.cmd == 'tune' and a.group:
        after, before, each = tune_group(D, ctx, a.curves, smooth=a.smooth)
        print(f'group {a.curves}: residual rms {before:.3f} -> {after:.3f}; {each}')
        for n in a.curves: print(f'  {n}: lumps {fairness(D["curves"][n])}')
        D.setdefault('log', []).append(dict(round=a.round, tune_group=a.curves, smooth=a.smooth))
        json.dump(D, open(DESIGN, 'w'), indent=1)
    elif a.cmd == 'tune':
        for n in a.curves:
            after, before = tune(D, ctx, n, smooth=a.smooth); print(f'{n}: residual rms {before:.3f} -> {after:.3f}, lumps {fairness(D["curves"][n])}')
        D.setdefault('log', []).append(dict(round=a.round, tune=a.curves, smooth=a.smooth))
        json.dump(D, open(DESIGN, 'w'), indent=1)
    res = run_checks(D, ctx)
    if a.cmd == 'roster':       # freeze the required rows (a deliberate, reviewed act): judged rows now -> required
        RO = dict(_doc=roster.__doc__.split(':')[0] + '. Frozen by `design.py roster`; change it only by a ruling.',
                  required={s: sorted(row_key(x) for x in res if x['sheet'] == s and x['m2'] is not None and not x.get('info')) for s in LIMIT},
                  shown={row_key(x): next((ck.get('note', 'info') for ck in D['curves'][x['curve']].get('checks', []) + D['curves'][x['curve']].get('points', [])
                                           if (ck.get('cam', '3d') == x['cam'] and ck.get('line') == x['line']) or
                                           (x['cam'] == '3d' and ck.get('name', '') + '_' + ck.get('side', 'L') == x['line'])), 'info')
                         for x in res if x.get('info')})
        json.dump(RO, open(ROSTER, 'w'), indent=1); print('roster ->', ROSTER, {s: len(v) for s, v in RO['required'].items()}); return
    S = summary(res, D)
    for x in sorted(res, key=lambda r: (r['sheet'], r['curve'])):
        k = (x['cam'], x['line']); c37 = f"   37: {R37L[k]:.2f}" if k in R37L else ''
        print(f"  {x['sheet']} {x['curve']:18s} {x['cam']:18s} {x['line']:22s} {('%.3f' % x['m2']) if x['m2'] is not None else 'MISSING':>8s}{c37}")
    for s, v in S.items():
        print(f"{s}: {'PASS' if v['passed'] else 'FAIL'} n={v['n']} mean {v['mean']} max {v['max']} (limit {v['limit']}); worst {v['worst']}")
        if v['lumps']: print(f"    lumps: {v['lumps']}")
        if v['not_judged']: print(f"    NOT JUDGED (no check): {v['not_judged']}")
        if v.get('info'): print(f"    INFO (shown, not judged): {v['info']}")
        if v.get('lost'): print(f"    LOST (required by the roster: missing, not finite or demoted to info): {v['lost']}")
    print('iteration 37 control (round-19 metrics): side', np.mean([v for (c, _), v in R37L.items() if c == 'photo-side']).round(3) if R37L else 'n/a',
          'front', np.mean([v for (c, _), v in R37L.items() if c == 'photo-front']).round(3) if R37L else 'n/a', '-> must FAIL (> limits)')
    if a.cmd == 'sheets' and not a.no_images:      # the receipt goes with the book pages; judge-only runs write nothing
        json.dump(dict(round=a.round, sheets=S, checks=res, fairness={n: fairness(cv) for n, cv in D['curves'].items()}),
                  open(os.path.join(REF, 'design-m2.json'), 'w'), indent=1)
        draw_overlays(D, ctx, res, os.path.join(DRIVE, 'design', a.round)); print('overlays ->', os.path.join(DRIVE, 'design', a.round))
        draw_book(D, S, os.path.join(ANT, 'views', 'r20'), a.round); print('design book ->', os.path.join(ANT, 'views', 'r20'))
    if a.cmd == 'sheets' and not all(v['passed'] for v in S.values()): sys.exit(1)


if __name__ == '__main__':
    main()
