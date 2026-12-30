"""Rear bumper section (R65 R2, RULING.md): one script owns the rear bumper (`bumper_rear_skin`, `strip_rear`) after
the rear end's plan warp. It replaces `bumperplan.py` in the chain: the plan move is bumperplan's own field (imported,
unchanged, checked to reproduce the Step 174 skin and strip hashes), then the section is rebuilt on top of it in the same
run, so nothing is stacked on a saved warp.

Section (agents/ref/bumperform.json):
- Directions. Each vertex moves along its own plan direction: +x on the run (|y| <= Yc), radial from (xc, Yc) in the
  corner, outward in |y| on the side return (x < xc). tau is the position along the bumper (|y| on the run, the angle
  times rho0 in the corner, the distance forward of xc on the side), r the distance along the direction. One ray field
  r_o(tau, z) of the outer face is cast along these directions.
- Face flat and vertical. For each tau the crest is the outermost point of the face below the bright strip (its height
  smoothed along the bumper). Below it, the outer face moves to the crest's r: delta(tau, z) = r_crest - r_face(z),
  blended in over `blend` under the crest, 0 above it (top, ledge, strip seat and the plan outline unchanged). The bottom
  h_arris keeps its own arris: there the face line is extrapolated from above, so the underside is translated whole and
  the lower arris stays as crisp as the run's. delta is applied equally through the shell (outer, inner face and
  underside at the same tau and z move together), so no face folds; it fades in over the side return's first
  front_fade mm at the arch.
- Side-wrap lower edge. From the arch to the plan corner (|y| >= y_full) the bottom moves down `drop.mm`, blended to 0
  along the run by |y| y_zero (smoothstep in tau); the face above stretches up to z_hinge. The centre lower edge stays.
- The strip is only plan-moved (its seat is above the crest, unchanged).
- R2B lower round (`round`): the whole run gets the side photo's lower round - the plate's lowest band curls whole onto a
  quarter-ellipse arc (a fore-aft x b up) leaving the vertical face tangentially and turning forward through theta(tau)
  (< 90 deg); the lowest z per tau stays. The bottom also rises raise(tau): ~1 mm at the rear corners (|y| 16 to the plan
  corner) and 0.15-0.2 on the run, the centre kept. Profiles are [[tau, value], ...] knots.
- R2B apron (`apron`): the hidden `body` apron behind the bumper (x >= x_min, z < z_top, both sides) is selected by
  position only - never by vertex index - so it runs on Step 175's body and on rearform.py's regenerated one (whose
  region, z >= 27.6 and x >= 54, is disjoint). Its vertices are compressed up to stay clear above the curled skin and
  follow the corner raise, so none shows below the bumper.
- Cycle-3 lower-corner loft (`loft`): refine() cuts every edge of the curl zone 4 times (linear, surface unchanged;
  skin 105k -> 811k faces); the section field is read bicubic (C1) and its crest clamp is faded out below the arris
  (section.clamp_fade); loft_outer() lays the outer face onto its own fair line per tau before the round (snap);
  tau_geo makes the round's and the snap's fields C1 in arc length at the run/corner junction. `cornerfold` gates the
  corner (dihedral increase > 4 deg vs `planref`, visible in the 11 views + photo cameras; Step 180 = variant s178 and
  the two B6 attempts must fail). Status: 275 visible folds of 4-9 deg remain on the down-facing lip faces at tau 23-25
  (Step 180: 732 up to 38 deg); the gate is not met.

    Blender -b BASE.blend --python-exit-code 1 -P bumperform.py -- build OUT.blend WARP.json [cand|r2|ctl_lean|ctl_fold|ctl_turn|ctl_noapron|ctl_apron_show|plan|planref|s178]
    Blender -b X.blend    --python-exit-code 1 -P bumperform.py -- probe OUT.npz
    Blender -b FIN.blend  --python-exit-code 1 -P bumperform.py -- cornerfold PLANREF_SKIN.npz OUT.json [--skin SKIN.npz]
    python3 bumperform.py gates S176.npz CAND.npz [CTL.npz ...]      # exit 3 on any FAIL of the candidate

BASE is the chain's blend before this step (... quarternormals, rearform), its bumper still Step 170's (build refuses
anything else). WARP is the plan-warp file bumperplan.py used (r63/boot/plan_warp.json). `plan` = the plan move only
(= Step 174's bumper); `planref` = the plan move on the refined mesh (cornerfold's reference); `s178` = Step 178/180's
section without refine or loft (cornerfold control); `r2` = R2 without the round and apron; ctl_lean = the candidate with the lower face pushed forward
again (lean); ctl_fold = the inner face's delta faded out one blend below the crest (a crease on the inner face);
ctl_turn = the round's theta + 30 deg (end cap turned past 90: inverted must fail); ctl_noapron = no apron move (overlap
must fail); ctl_apron_show = the apron pushed down instead (apron_hidden must fail).
Run `exhaustplace.py build ... cand` and then `paint2.py build cand3` after it.
Gates (vs the Step 174 probe): G-R2 lean (crest-to-foot) <= lean_max and bulge (face max - min, foot to strip) <=
bulge_max at every station; lower arris radius <= arris_r_max (corner-to-surface gap on the 45-degree ray / 0.414);
P7 side-return lower edge within p7_edge_tol of the photo; ledge (bumperplan's probe) within ledge_tol of 174;
centre lower edge and face height at the centre unchanged; plan outline (whole section max x) unchanged; L unchanged;
no face turned > turn_deg; no edge between real faces (>= fold_area_min) sharper than 174 by > fold_deg; symmetric; no new
penetration of the body, exhaust or wheels; strip seat unchanged; every other object hash-identical.
Controls that must fail: Step 174 (lean, bulge, P7 edge), ctl_lean (lean), ctl_fold (fold), the R63 preview-1 straight run
(0006d16: ledge).
R2B gates (vs the Step 176 probe): (a) P2/P5 lower-edge outline vs the photos' hand-picked lip (photo_lower) at |y| 0-27;
(b) P7 lower profile incl. the round (p7_profile, u <= gate_u_max); (e) owner-rear camera: the lower edge's outer ends no
lower than the centre; (f) apron: moved body vertices hidden in the 11 views + 5 photo cameras, no visible open edge,
skin x body overlap pairs <= Step 176's, body outside the apron region and H's region hash-identical; inverted ignores
faces < turn_area_min (zero-area slivers on the y = 0 seam). Controls: ctl_turn, ctl_noapron, ctl_apron_show, ctl_lean,
and the R2/R2X candidates 42b7be1 and 212322e (a, b, f).
"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bumperplan as BP                                     # noqa: E402  the plan field and section tools
try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:
    bpy = None

REF = HERE.parent / 'agents' / 'ref'
CFG = json.loads((REF / 'bumperform.json').read_text())
SKIN, STRIP = BP.SKIN, BP.STRIP
BODY = 'body'
sstep = BP.sstep


# ---------------------------------------------------------------- directions
def polar(x, Y):
    P = CFG['polar']; xc, Yc, k = P['xc'], P['Yc'], P['rho0']
    run = Y <= Yc; side = ~run & (x < xc); cor = ~run & ~side
    phi = np.arctan2(Y - Yc, x - xc)
    tau = np.where(run, Y, np.where(cor, Yc + k * phi, Yc + k * np.pi / 2 + (xc - x)))
    r = np.where(run, x - xc, np.where(cor, np.hypot(x - xc, Y - Yc), Y - Yc))
    ux = np.where(run, 1.0, np.where(cor, np.cos(phi), 0.0))
    uY = np.where(run, 0.0, np.where(cor, np.sin(phi), 1.0))
    return tau, r, ux, uY


def unpolar(tau, r):
    P = CFG['polar']; xc, Yc, k = P['xc'], P['Yc'], P['rho0']; t1 = Yc + k * np.pi / 2
    phi = np.clip((tau - Yc) / k, 0, np.pi / 2)
    x = np.where(tau <= Yc, xc + r, np.where(tau < t1, xc + r * np.cos(phi), xc - (tau - t1)))
    Y = np.where(tau <= Yc, tau, np.where(tau < t1, Yc + r * np.sin(phi), Yc + r))
    ux = np.where(tau <= Yc, 1.0, np.where(tau < t1, np.cos(phi), 0.0))
    uY = np.where(tau <= Yc, 0.0, np.where(tau < t1, np.sin(phi), 1.0))
    return x, Y, ux, uY


def tau_x(tau):
    """x of a side-return tau (the arch fade)"""
    P = CFG['polar']; return P['xc'] - (tau - P['Yc'] - P['rho0'] * np.pi / 2)


def gsmooth(a, sigma_steps, w=None):
    """Gaussian along axis 0, NaN/weight aware, edges reflected"""
    if sigma_steps <= 0:
        return a.copy()
    n = int(4 * sigma_steps) + 1; g = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma_steps) ** 2)
    w = np.isfinite(a).astype(float) if w is None else w
    a0 = np.where(np.isfinite(a), a, 0.0)
    pad = lambda q: np.pad(q, [(n, n)] + [(0, 0)] * (q.ndim - 1), mode='reflect')
    conv = lambda q: np.apply_along_axis(lambda c: np.convolve(c, g, mode='valid'), 0, pad(q))
    return conv(a0 * w) / np.maximum(conv(w), 1e-12)


# ---------------------------------------------------------------- Blender helpers
def bvh(V, T):
    return BVHTree.FromPolygons(V.tolist(), T.tolist())


def ray_field(tree, taus, zs, rf):
    x0, Y0, ux, uY = unpolar(taus, rf); R = np.full((len(taus), len(zs)), np.nan)
    for i in range(len(taus)):
        d = Vector((-ux[i], uY[i], 0.0))
        for j, z in enumerate(zs):
            h = tree.ray_cast(Vector((x0[i], -Y0[i], z)), d, rf + 5)
            if h[0] is not None:
                R[i, j] = rf - h[3]
    return R


def section_field(V, T, SV, ST, inner_early=0.0, clamp_fade=None):
    """delta(tau, z) (outward, along each tau's direction) and drop(tau) weights on the grid. clamp_fade (cycle-3
    loft): the 'never past the crest line' clamp min(smoothed, raw + overshoot) is faded out below zb + h_arris +
    clamp_fade, so the arris and underside take the tau-smoothed delta alone; the clamp's per-column raw residue
    (the extrapolated arris line jumps from column to column) printed 25-35 deg creases on the refined arris rows.
    The crest line is the face's, above the arris, where the clamp stays."""
    G, P, F = CFG['grid'], CFG['polar'], CFG['face']
    t_max = P['Yc'] + P['rho0'] * np.pi / 2 + (P['xc'] - P['x_front'])
    taus = np.arange(0, t_max + 1e-9, G['dtau']); zs = np.arange(G['z0'], G['z1'] + 1e-9, G['dz'])
    R = ray_field(bvh(V, T), taus, zs, P['r_far'])
    ks = zs >= 14.0; RS = ray_field(bvh(SV, ST), taus, zs[ks], P['r_far'])
    n = len(taus); zb = np.full(n, np.nan); zcr = np.full(n, np.nan); zsb = np.full(n, F['strip_fallback_z'])
    for i in range(n):
        hit = np.isfinite(R[i])
        if hit.sum() < 20:
            continue
        zb[i] = zs[hit].min()
        sh = np.isfinite(RS[i])
        if sh.any():
            zsb[i] = zs[ks][sh].min()
        band = hit & (zs >= zb[i] + F['h_arris']) & (zs <= zsb[i] - F['crest_below_strip'])
        if band.any():
            zcr[i] = zs[band][np.argmax(R[i, band])]
    zcs = gsmooth(zcr, F['crest_sigma'] / G['dtau'])
    D = np.zeros((n, len(zs))); rc = np.full(n, np.nan)
    for i in range(n):
        hit = np.isfinite(R[i])
        if not np.isfinite(zb[i]) or not np.isfinite(zcs[i]):
            continue
        zh = zs[hit]; rh = R[i, hit]
        rr = np.interp(zs, zh, rh)                                  # fills interior gaps
        a0 = zb[i] + F['h_arris']; m = (zs >= a0) & (zs <= a0 + F['fit_dz'])
        sl = np.polyfit(zs[m], rr[m], 1)[0] if m.sum() > 2 else 0.0
        lo = zs < a0; rr[lo] = np.interp(a0, zs, rr) + sl * (zs[lo] - a0)
        rc[i] = np.interp(zcs[i], zh, rh)
        D[i] = np.where(zs <= zcs[i], (rc[i] - rr) * (1 - sstep(zcs[i] - F['blend'], zcs[i], zs)), 0.0)
    side = taus > P['Yc'] + P['rho0'] * np.pi / 2
    D *= np.where(side, sstep(P['x_front'], P['x_front'] + F['front_fade'], tau_x(taus)), 1.0)[:, None]
    zb = np.interp(taus, taus[np.isfinite(zb)], zb[np.isfinite(zb)])
    Ds = gsmooth(D, F['delta_sigma'] / G['dtau'], np.ones_like(D))
    wc = 1.0 if clamp_fade is None else sstep(zb[:, None] + F['h_arris'], zb[:, None] + F['h_arris'] + clamp_fade, zs[None, :])
    D = Ds - wc * np.maximum(Ds - D - F['smooth_overshoot'], 0.0)                 # never past the crest line
    Dz = gsmooth(D.T, F['inner_sigma_z'] / G['dz'], np.ones_like(D.T)).T          # the inner face follows a z-smoothed delta,
    Dz *= np.array([1 - sstep(c - F['blend'] - inner_early, c - inner_early, zs) if np.isfinite(c) else np.ones(len(zs)) for c in zcs])   # faded like D
    Rf = np.array([np.interp(zs, zs[np.isfinite(r)], r[np.isfinite(r)]) if np.isfinite(r).sum() > 1 else np.full(len(zs), -9.0) for r in R])
    return dict(taus=taus, zs=zs, D=D, Dz=Dz, Rf=Rf, zb=zb, zcs=zcs, rc=rc, R=R)


def bilinear(taus, zs, A, t, z):
    fi = np.clip((t - taus[0]) / (taus[1] - taus[0]), 0, len(taus) - 1.000001)
    fj = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.000001)
    i = fi.astype(int); j = fj.astype(int); a = fi - i; b = fj - j
    return (A[i, j] * (1 - a) * (1 - b) + A[i + 1, j] * a * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j + 1] * a * b)


def bicubic(taus, zs, A, t, z):
    """cycle-3 loft: Catmull-Rom (C1) interpolation of a grid field; bilinear is only C0, and on the refined rows its
    slope jump at every grid line (second difference / dtau, up to 0.5 at the arris) printed as 5-26 deg creases"""
    fi = np.clip((t - taus[0]) / (taus[1] - taus[0]), 1, len(taus) - 2.000001)
    fj = np.clip((z - zs[0]) / (zs[1] - zs[0]), 1, len(zs) - 2.000001)
    i = fi.astype(int); j = fj.astype(int); a = fi - i; b = fj - j

    def w(u):
        return np.stack([((-u + 2) * u - 1) * u / 2, ((3 * u - 5) * u * u + 2) / 2, ((-3 * u + 4) * u + 1) * u / 2, (u - 1) * u * u / 2])
    wa, wb = w(a), w(b); out = np.zeros(len(t))
    for p in range(4):
        for q in range(4):
            out += wa[p] * wb[q] * A[i - 1 + p, j - 1 + q]
    return out


def set_co(o, V):
    o.data.vertices.foreach_set('co', V.ravel()); o.data.update()


# ---------------------------------------------------------------- lower round, corner raise, hidden apron (R2B)
def knots(t, K):
    """C1 profile through [[tau, value], ...]: smoothstep between knots, flat outside"""
    K = np.asarray(K, float); out = np.full(np.shape(t), K[0, 1])
    for (t0, v0), (t1, v1) in zip(K[:-1], K[1:]):
        out = out + (v1 - v0) * sstep(t0, t1, t)
    return out


def tau_bins(tv, vals, dt, sigma, how, roll=0):
    """per-tau-bin min or max of vals, gaps filled, rolling min/max over +-roll bins (the mesh's vertex columns do not
    land in every bin, so a bin can miss the section's lowest row), Gaussian-smoothed along tau; returns (taus, profile)"""
    ib = np.clip(np.round(tv / dt).astype(int), 0, None); n = ib.max() + 1
    acc = np.full(n, np.inf if how == 'min' else -np.inf)
    (np.minimum if how == 'min' else np.maximum).at(acc, ib, vals)
    if roll:
        pad = np.pad(acc, roll, constant_values=acc[0] * 0 + (np.inf if how == 'min' else -np.inf))
        acc = (np.min if how == 'min' else np.max)(np.lib.stride_tricks.sliding_window_view(pad, 2 * roll + 1), axis=1)
    tt = np.arange(n) * dt; ok = np.isfinite(acc)
    return tt, gsmooth(np.interp(tt, tt[ok], acc[ok]), sigma / dt)


def round_geo(V, R=None):
    """per-tau section numbers of the (plan + R2) skin: lowest z, outer face r over the round's height, floor's front r"""
    R = R or CFG['round']; tv, rv, _, _ = polar(V[:, 0], np.abs(V[:, 1])); dt, sg = R['dtau'], R['sigma']
    tt, zb = tau_bins(tv, V[:, 2], dt, sg, 'min', R['roll']); zbv = np.interp(tv, tt, zb)
    low = V[:, 2] < zbv + knots(tv, R['b']) + 0.5
    _, Rf = tau_bins(tv[low], rv[low], dt, sg, 'max'); n = len(Rf)
    fl = V[:, 2] < zbv + 0.5; _, Re = tau_bins(tv[fl], rv[fl], dt, sg, 'min')
    tt = tt[:n]; g = dict(tt=tt, zb=zb[:n], Rf=Rf, Re=np.interp(tt, tt[:len(Re)], Re[:n]))
    for k in ('a', 'b', 'raise', 'weight', 'theta'):
        g[k] = knots(tt, R[k])
    return g


def tau_geo(tv, r, J=None):
    """cycle-3 loft: the field parameter at the run/corner junction (tau = Yc). tau is arc length on the run but r/rho0 x
    arc length in the corner, so a field smooth in tau (Rf, a, b, raise, ...) has its slope along the bumper jump by r/rho0
    (1.6 at the face) there: a crease in plan. tau' = tau + (r/rho0 - 1) h Phi(u), u = (tau - Yc)/h on [0, 1],
    Phi(u) = u - 3u^2 + 3u^3 - u^4 (Phi' = (1 - u)^2 (1 - 4u): 1 at the junction, 0 at u = 1, integral 0) makes every field
    C1 in arc length at radius r; tau' = tau outside Yc..Yc + h and monotone (Phi' >= -1/4)."""
    J = J or CFG['loft']['junction']; P = CFG['polar']; u = np.clip((tv - P['Yc']) / J['h'], 0, 1)
    return tv + (r / P['rho0'] - 1) * J['h'] * (u - 3 * u ** 2 + 3 * u ** 3 - u ** 4)


def round_map(V, g, R=None, junction=False):
    """skin (n, 3) -> moved skin. 1. Corner raise: the bottom band (arris_keep) moves up raise(tau), the face above
    stretches to z_hinge. 2. Lower round: the plate's lowest b_v curls whole onto a quarter-ellipse arc (a fore-aft
    along the tau direction, b up) that leaves the vertical face tangentially at z0 = bottom + b_v and turns forward to
    a tangent angle theta(tau) (< 90 deg, so the plate's end cap turns < 90 deg); the tangent angle grows linearly with
    the source height, so the bend is spread evenly over the band; anything below the band's foot (local dips under
    the tau-smoothed bottom) runs straight on along the end tangent. Vertices inside the plate keep their depth below
    the outer face along the arc's normal. z0 is lowered per tau (n_iter passes) by what the curl lifted the lowest
    point (n_iter passes) and the rest is ramped in over the band, so the lowest z stays. weight(tau) fades both out on the side return."""
    R = R or CFG['round']; Y = np.abs(V[:, 1]); tv, rv, ux, uY = polar(V[:, 0], Y)
    if junction:                                            # cycle 3: fields C1 along the bumper at the run/corner junction
        tv = tau_geo(tv, rv)
    gi = lambda k: np.interp(tv, g['tt'], g[k])
    zb, Rf, w = gi('zb'), gi('Rf'), gi('weight'); a, b, rz = gi('a'), gi('b'), gi('raise') * w
    th = np.radians(gi('theta')); k_ = b / a; ph_max = np.arctan2(k_ * np.sin(th), np.cos(th)); bv = b * np.sin(ph_max)
    z1 = V[:, 2] + rz * (1 - sstep(zb + R['arris_keep'], R['z_hinge'], V[:, 2]))
    d = Rf - rv; dlt = np.zeros(len(V)); n_iter = R['n_iter']
    for it in range(n_iter + 1):
        z0 = zb + rz + bv - dlt; lo = z1 < z0
        u = np.clip((z0 - z1) / bv, 0, None); ext = np.maximum(u - 1, 0) * bv       # below the band: straight on
        psi = th * np.minimum(u, 1); phi = np.arctan2(k_ * np.sin(psi), np.cos(psi))
        Cr = Rf - a + a * np.cos(phi) - ext * np.sin(th); Cz = z0 - b * np.sin(phi) - ext * np.cos(th)
        Nr, Nz = b * np.cos(phi), -a * np.sin(phi); nn = np.hypot(Nr, Nz); Nr, Nz = Nr / nn, Nz / nn
        rn = np.where(lo, Cr - d * Nr, rv); zn = np.where(lo, Cz - d * Nz, z1)
        dr = w * (rn - rv); zf = z1 + w * (zn - z1)
        if it < n_iter:                                     # lift of the lowest point per tau bin -> lower z0 by it
            tt, zmin = tau_bins(tv, zf, R['dtau'], 0.0, 'min', R['roll']); _, zt = tau_bins(tv, z1, R['dtau'], 0.0, 'min', R['roll'])
            dlt = dlt + np.interp(tv, tt, gsmooth(zmin - zt, R['sigma'] / R['dtau']))
    ramp = sstep(0.0, 0.6, np.clip((z0 - z1) / bv, 0, 1)) * w
    for it in range(2):                                     # what is left: ramp it in over the band's upper part
        tt, zmin = tau_bins(tv, zf, R['dtau'], 0.0, 'min', R['roll']); _, zt = tau_bins(tv, z1, R['dtau'], 0.0, 'min', R['roll'])
        zf = zf - ramp * np.interp(tv, tt, gsmooth(zmin - zt, R['sigma'] / R['dtau']))
    W = V.copy(); W[:, 0] += dr * ux; W[:, 1] = np.sign(V[:, 1]) * (Y + dr * uY); W[:, 2] = zf
    return W


def apron_lift(B, V, W, g, A=None):
    """hidden body apron behind the bumper (body vertices x >= x_min, z < z_top, both sides; chosen by position only).
    The skin vertices the round moved (W vs V, measured, not modelled) give a ceiling per (tau, r) cell; every region
    vertex must sit >= clear above the moved skin in its cell and the 8 around it. z' = z_top - (z_top - z) k, one k per
    tau bin (the largest that clears every vertex of the bin), min-spread and smoothed along tau, faded to 1 over
    x_min..x_min + x_fade. The region's lowest vertex per tau bin also rises follow_raise x the skin's corner raise, so
    the apron's foot stays behind the raised bumper corner seen from behind. Monotone in z, topology unchanged. Returns the new z, the moved mask and a summary."""
    A = A or CFG['apron']; c = A['clear']
    reg = (B[:, 0] >= A['x_min']) & (B[:, 2] < A['z_top'])
    P = B[reg]; tv, rv, _, _ = polar(P[:, 0], np.abs(P[:, 1]))
    ts, rs, _, _ = polar(W[:, 0], np.abs(W[:, 1])); mv = np.linalg.norm(W - V, axis=1) > 1e-6
    dt, drr = A['dtau'], A['dr']
    it = lambda t: np.clip(np.round(t / dt).astype(int), 0, None)
    ir = lambda r: np.clip(np.round(r / drr).astype(int), 0, None)
    nt, nr = int(max(it(ts).max(), it(tv).max())) + 2, int(max(ir(rs).max(), ir(rv).max())) + 2
    top = np.full((nt, nr), -np.inf); np.maximum.at(top, (it(ts[mv]), ir(rs[mv])), W[mv, 2])
    t2 = top.copy()
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            t2 = np.maximum(t2, np.roll(np.roll(top, di, 0), dj, 1))
    zreq = t2[it(tv), ir(rv)] + c
    need = np.where(np.isfinite(zreq) & (P[:, 2] < zreq), (A['z_top'] - zreq) / np.maximum(A['z_top'] - P[:, 2], 1e-6), 1.0)
    ib = it(tv); n = int(ib.max()) + 1; kb = np.ones(n); np.minimum.at(kb, ib, np.clip(need, A['k_min'], 1))
    fr = A['follow_raise'] * np.interp(tv, g['tt'], g['raise'] * g['weight'])   # the apron's foot follows the corner raise
    zlo = np.full(n, np.inf); np.minimum.at(zlo, ib, P[:, 2]); frb = np.zeros(n); np.maximum.at(frb, ib, fr)
    kb = np.minimum(kb, np.where(np.isfinite(zlo), 1 - frb / np.maximum(A['z_top'] - zlo, 1e-6), 1.0).clip(A['k_min'], 1))
    r = int(round(A['spread'] / dt)); kb = np.array([kb[max(0, i - r):i + r + 1].min() for i in range(n)])
    kb = gsmooth(kb, A['sigma'] / dt)
    k = 1 - (1 - np.interp(tv / dt, np.arange(n), kb)) * sstep(A['x_min'], A['x_min'] + A['x_fade'], P[:, 0])
    z = B[:, 2].copy(); z[reg] = A['z_top'] - (A['z_top'] - P[:, 2]) * k
    moved = np.zeros(len(B), bool); moved[reg] = np.abs(z[reg] - B[reg, 2]) > 1e-7
    return z, moved, dict(k_min=round(float(kb.min()), 3), lift_max=round(float((z - B[:, 2]).max()), 3), n_moved=int(moved.sum()),
                          clipped=int((need < A['k_min']).sum()))


def refine(o, L=None):
    """cycle-3 loft, step 1: linear subdivision of the skin where the round curls it. Zone = triangles with every vertex
    below zone_top(tau) (the curl's top z0 = zb + raise + b sin(phi_max) per tau, +0.4, + the side-wrap drop the section
    stage takes off later), centroid tau in [tau_min, tau_max] (from the run's end to where the round has faded out on the
    side return) and face normal not into the car or up (outer face, underside and cap; the hidden inner face and floor stay
    as they are). Every zone edge is cut `cuts` times (zone triangles grid-filled, border triangles fanned or triangulated),
    so the rows are ~0.06 mm and the round (radius >= 1.1 mm at the corner's tight end) bends < 4 deg per row. New vertices
    lie on the old edges, so the surface (and every ray, outline and seat measured on it) is unchanged. Deterministic:
    the same input gives the same topology (planref and cand share it)."""
    import bmesh
    L = L or CFG['loft']['refine']; bm = bmesh.new(); bm.from_mesh(o.data); n0 = len(bm.faces)
    bm.verts.index_update(); C = np.array([v.co[:] for v in bm.verts])
    FV = np.array([[v.index for v in f.verts] for f in bm.faces]); P = C[FV]; c = P.mean(1)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    tv, rv, ux, uY = polar(c[:, 0], np.abs(c[:, 1])); nr = n[:, 0] * ux + n[:, 1] * np.sign(c[:, 1]) * uY
    zone = ((P[:, :, 2] < L['z_top']).all(1) & (tv >= L['tau'][0]) & (tv <= L['tau'][1])
            & (nr >= L['normal_out_min']) & (n[:, 2] <= L['normal_up_max']))
    bm.faces.ensure_lookup_table()
    ed = list({e for i in np.nonzero(zone)[0] for e in bm.faces[int(i)].edges})
    ed.sort(key=lambda e: (e.verts[0].index, e.verts[1].index))
    bmesh.ops.subdivide_edges(bm, edges=ed, cuts=L['cuts'], use_grid_fill=True, use_single_edge=True, smooth=0.0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(o.data); o.data.update(); n1 = len(o.data.polygons); bm.free()
    return dict(faces=[n0, n1], zone_faces=int(zone.sum()), cuts=L['cuts'], tau=L['tau'])


def vertex_normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, T[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)


def tau_median(tv, vals, dt, sigma):
    """per-tau-bin median of vals, empty bins filled linearly, Gaussian-smoothed along tau; returns (taus, profile)"""
    ib = np.round(tv / dt).astype(int); o = np.argsort(ib, kind='stable'); u, st = np.unique(ib[o], return_index=True)
    med = np.array([np.median(a) for a in np.split(vals[o], st[1:])])
    tt = np.arange(u.min(), u.max() + 1) * dt; prof = np.interp(tt, u * dt, med)
    return tt, gsmooth(prof, sigma / dt, np.ones_like(prof))


def loft_outer(Vn, T, g, S=None):
    """cycle-3 loft, step 2: the outer face of the lower band is laid onto a fair line before the round curls it. The
    section stage's delta is a bilinear grid field of ray hits on the old facets; on the 5x finer rows its residue
    (a few hundredths of a mm, kinked on the grid rows) prints as creases up to 25 deg (the old corner fold). Target
    line Tt(tau) = the face's own median radius per tau bin (z from the arris top zb + h_arris to the strip-seat fade),
    lightly smoothed along tau: the face is made exactly vertical on its own line, so its plan and lean stay. Above
    the arris every outer-face vertex (normal r component, smoothstep face_nr) goes to Tt; at and below the arris top
    the arris and underside translate whole by the face line's move there (Tt - ra, ra = the face's median radius in
    the first arris_band above it), faded out through the plate by depth below ra, so the arris keeps its shape and
    nothing shears across a row (no flipped faces); blended over blend_z from zc + zc_shift. With geo the medians are
    binned on tau_geo, so the target is C1 in arc length at the run/corner junction. Faded out in z below the strip
    seat and in tau at the run (tau_in) and before the side return's end (tau_out)."""
    S = S or CFG['loft']['snap']; tv, rv, ux, uY = polar(Vn[:, 0], np.abs(Vn[:, 1])); N = vertex_normals(Vn, T); z = Vn[:, 2]
    nr = N[:, 0] * ux + N[:, 1] * np.sign(Vn[:, 1]) * uY
    zc = np.interp(tv, g['tt'], g['zb']) + S['h_arris']
    face = (nr > S['face_nr'][1]) & (z >= zc) & (z <= S['z'][0])
    low = face & (z <= zc + S['arris_band'])
    tg = tau_geo(tv, rv) if S.get('geo') else tv
    tt, Tt = tau_median(tg[face], rv[face], S['dtau'], S['sigma'])
    ta, ra = tau_median(tg[low], rv[low], S['dtau'], S['sigma'])
    Tv = np.interp(tg, tt, Tt); rav = np.interp(tg, ta, ra); dra = Tv - rav
    zc = zc + S.get('zc_shift', 0.0); up = sstep(zc, zc + S['blend_z'], z)
    dr = up * sstep(*S['face_nr'], nr) * (Tv - rv) + (1 - up) * dra * (1 - sstep(*S['depth'], rav - rv))
    dr *= (1 - sstep(*S['z'], z)) * sstep(*S['tau_in'], tv) * (1 - sstep(*S['tau_out'], tv))
    V2 = Vn.copy(); V2[:, 0] += dr * ux; V2[:, 1] = np.sign(Vn[:, 1]) * (np.abs(Vn[:, 1]) + dr * uY)
    mv = np.abs(dr) > 1e-6
    return V2, dict(n=int(mv.sum()), move_max=round(float(np.abs(dr).max()), 3),
                    move_p99=round(float(np.percentile(np.abs(dr[mv]), 99)), 3) if mv.any() else 0.0)


def cmd_build(out, warp, variant='cand'):
    got = BP.base_hashes()
    for nm, hx in BP.CFG['base'].items():
        if got[nm] != hx:
            sys.exit(f'REFUSED: {nm} is not the Step 170 object (hash {got[nm][:12]})')
    skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    for o in (skin, strip):
        if not np.allclose(np.array(o.matrix_world), np.eye(4)):
            sys.exit(f'REFUSED: {o.name} has a transform')
    others = {o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH' and o.name not in (SKIN, STRIP)}
    # 1. the plan move: bumperplan's field, exactly as bumperplan.py build cand
    Fd = BP.load_field(warp); g = BP.CFG['grid']
    V, T = BP.mesh(skin); SV, ST = BP.mesh(strip)
    ys = np.arange(0, g['y_max'] + 1e-9, g['dy'])
    Sx = BP.outline(V, T, ys + BP.EPS)
    m, _, _, info = BP.plan_move(Fd, Sx - Sx[0], ys, 'cand')
    dxv = lambda P: np.interp(np.abs(P[:, 1]), ys, m) * sstep(*Fd['x_fade'], P[:, 0])
    V = V.copy(); V[:, 0] += dxv(V); SV = SV.copy(); SV[:, 0] += dxv(SV)
    set_co(skin, V); set_co(strip, SV)
    h = BP.base_hashes()
    for nm in (SKIN, STRIP):
        if h[nm] != CFG['step174'][nm]:
            sys.exit(f'REFUSED: the plan move does not reproduce Step 174 ({nm} {h[nm][:12]})')
    rep = dict(variant=variant, plan=dict(info, reproduces_step174=True))
    if variant not in ('plan', 's178'):
        rep['refine'] = refine(skin)
    if variant not in ('plan', 'planref'):
        V, T = BP.mesh(skin)
        F0 = CFG['face']; S = section_field(V, T, SV, ST, inner_early=F0['blend'] if variant == 'ctl_fold' else 0.0,
                                         clamp_fade=None if variant in ('s178', 'r2') else CFG['loft']['section']['clamp_fade'])
        F, Dr = CFG['face'], CFG['drop']
        Y = np.abs(V[:, 1]); tv, rv, ux, uY = polar(V[:, 0], Y)
        # outer face: the full delta (fills the old step and lean); vertices inside the shell (inner face) take the z-smoothed
        # delta, so the outer face's step is not printed onto the inner face as a crease
        win = sstep(F['inner_depth'][0], F['inner_depth'][1], bilinear(S['taus'], S['zs'], S['Rf'], tv, V[:, 2]) - rv)
        ip = bilinear if variant in ('s178', 'r2') else bicubic
        dv = ip(S['taus'], S['zs'], S['D'], tv, V[:, 2]) * (1 - win) + ip(S['taus'], S['zs'], S['Dz'], tv, V[:, 2]) * win
        xo = BP.outline(V, T, np.array([Dr['y_zero']]) + BP.EPS)[0]
        Ys = Y[np.abs(V[:, 0] - Dr['x_full']) < 0.3].max()
        ta, tb = polar(np.array([xo, Dr['x_full']]), np.array([Dr['y_zero'], Ys]))[0]
        zbv = np.interp(tv, S['taus'], S['zb'])
        dz = Dr['mm'] * sstep(ta, tb, tv) * (1 - sstep(zbv + Dr['arris_keep'], Dr['z_hinge'], V[:, 2]))
        if variant == 'ctl_lean':
            dv = dv - CFG['controls']['lean_mm'] * (1 - np.clip((V[:, 2] - zbv) / 3.0, 0, 1)) * (V[:, 2] < 15.0)
        Vn = V.copy(); Vn[:, 0] += dv * ux; Yn = Y + dv * uY
        Vn[:, 1] = np.sign(V[:, 1]) * Yn; Vn[:, 2] -= dz
        set_co(skin, Vn)
        i0 = np.argmin(np.abs(S['taus'] - 0)); rep.update(
            tau_corner=[round(float(ta), 3), round(float(tb), 3)],
            delta_max=round(float(dv.max()), 3), delta_min=round(float(dv.min()), 3), drop_max=round(float(dz.max()), 3),
            crest_z={f'{t:g}': round(float(np.interp(t, S['taus'], S['zcs'])), 3) for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)},
            zbot={f'{t:g}': round(float(np.interp(t, S['taus'], S['zb'])), 3) for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)},
            delta_at_bottom={f'{t:g}': round(float(np.interp(t, S['taus'], S['D'][:, max(0, int((S['zb'][i0] - S['zs'][0]) / (S['zs'][1] - S['zs'][0])))])), 3)
                             for t in (0, 10, 18, 22, 24, 26, 28, 32, 36, 40)})
        if variant not in ('r2', 'ctl_r2'):
            # 3. the lower round and corner raise on the skin, then the hidden body apron cleared above the curl
            Rr = json.loads(json.dumps(CFG['round']))
            if variant == 'ctl_turn':                            # control: the round turned on past 90 deg (end cap inverted)
                Rr['theta'] = [[t, v + 30.0] for t, v in Rr['theta']]
            g = round_geo(Vn, Rr)
            if variant == 's178':                                # control: Step 178's section (no refine, no loft)
                W = round_map(Vn, g, Rr)
            else:
                V2, rep['loft'] = loft_outer(Vn, T, g); W = round_map(V2, g, Rr, junction=True)
            set_co(skin, W)
            body = bpy.data.objects[BODY]
            if not np.allclose(np.array(body.matrix_world), np.eye(4)):
                sys.exit('REFUSED: body has a transform')
            nb = len(body.data.vertices); Bv = np.empty(nb * 3); body.data.vertices.foreach_get('co', Bv); Bv = Bv.reshape(-1, 3)
            if variant != 'ctl_noapron':
                zn, moved, ainfo = apron_lift(Bv, Vn, W, g)
                if variant == 'ctl_apron_show':                  # control: the same vertices pushed down instead, so they show
                    zn = np.where(moved, Bv[:, 2] - CFG['controls']['apron_show_mm'], Bv[:, 2])
                Bn = Bv.copy(); Bn[:, 2] = zn; set_co(body, Bn)
                rep['apron'] = dict(ainfo, x=[round(float(Bv[moved, 0].min()), 2), round(float(Bv[moved, 0].max()), 2)],
                                    z=[round(float(Bv[moved, 2].min()), 2), round(float(Bv[moved, 2].max()), 2)])
            gi = lambda k, t: round(float(np.interp(t, g['tt'], g[k])), 3)
            rep['round'] = dict(rise_max=round(float((W[:, 2] - Vn[:, 2]).max()), 3), fore_max=round(float(np.linalg.norm(W - Vn, axis=1).max()), 3),
                                zb={f'{t:g}': gi('zb', t) for t in (0, 10, 13, 16, 20, 24, 28, 32)},
                                Rf={f'{t:g}': gi('Rf', t) for t in (0, 10, 13, 16, 20, 24, 28, 32)},
                                floor_front={f'{t:g}': gi('Re', t) for t in (0, 10, 13, 16, 20, 24, 28, 32)})
    after = {o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH' and o.name not in (SKIN, STRIP, BODY)}
    rep['others_identical'] = after == {k: v for k, v in others.items() if k != BODY}
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
    Path(out).with_suffix('.json').write_text(json.dumps(rep, indent=1))
    print('BUILD', json.dumps(rep), flush=True)


# ---------------------------------------------------------------- probe
def station_rays(tree, stations, kind, zs, far=85.0):
    """r(z) along -x (run, at y = -Y) or -|y| (side, at x): NaN where no hit"""
    R = np.full((len(stations), len(zs)), np.nan)
    for i, s in enumerate(stations):
        for j, z in enumerate(zs):
            if kind == 'run':
                h = tree.ray_cast(Vector((far, -s, z)), Vector((-1, 0, 0)), 40)
                R[i, j] = h[0].x if h[0] is not None else np.nan
            else:
                h = tree.ray_cast(Vector((s, -40.0, z)), Vector((0, 1, 0)), 20)
                R[i, j] = -h[0].y if h[0] is not None else np.nan
    return R


def arris(tree, s, kind, rface, zb):
    """corner-to-surface gap on the 45-degree ray into the lower arris (r, z plane) -> radius of a 90-degree fillet"""
    d = 1.5
    if kind == 'run':
        h0 = tree.ray_cast(Vector((rface - 0.25, -s, zb - 3)), Vector((0, 0, 1)), 6)
        zu = h0[0].z if h0[0] is not None else zb
        h = tree.ray_cast(Vector((rface + d, -s, zu - d)), Vector((-1, 0, 1)).normalized(), 5)
    else:
        h0 = tree.ray_cast(Vector((s, -(rface - 0.25), zb - 3)), Vector((0, 0, 1)), 6)
        zu = h0[0].z if h0[0] is not None else zb
        h = tree.ray_cast(Vector((s, -(rface + d), zu - d)), Vector((0, 1, 1)).normalized(), 5)
    gap = (h[3] - d * np.sqrt(2)) if h[0] is not None else np.nan
    return zu, gap, gap / (np.sqrt(2) - 1)


def project(P, cam):
    q = np.array(cam['rotation_quat_wxyz'], float); w, x, y, z = q / np.linalg.norm(q)
    Rm = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                   [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                   [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    pc = (P - np.array(cam['location'])) @ Rm; Wd, Ht = cam['width'], cam['height']
    f = cam['lens_mm'] / (cam.get('sensor_width_mm') or 36.0)
    u = Wd * (0.5 + f * pc[:, 0] / -pc[:, 2] - (cam.get('shift_x') or 0))
    v = Ht / 2 - Wd * (f * pc[:, 1] / -pc[:, 2] - (cam.get('shift_y') or 0))
    return u, v


def round_top(s, kind):
    """height of the lower round above the bottom at a station (b(tau) w(tau)); lean and bulge are measured above it"""
    R = CFG['round']; x, Y = (CFG['polar']['xc'] + 5.0, s) if kind == 'run' else (s, CFG['polar']['Yc'] + 5.0)
    t = polar(np.array([x]), np.array([Y]))[0]
    return float(knots(t, R['b'])[0] * knots(t, R['weight'])[0])


def section(V, T, y0):
    """points of the mesh cut by the plane y = y0"""
    d = V[:, 1] - y0; A = V[T]; D = d[T]; out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = D[:, a], D[:, b]; m = da * db < 0
        t = da[m] / (da[m] - db[m]); out.append(A[m, a] + (A[m, b] - A[m, a]) * t[:, None])
    return np.concatenate(out)


def cam_json(name):
    return json.loads((REF / 'cameras' / name).read_text())


def probe_body(R):
    """hidden apron (R2B f): region coordinates, open edges, visibility from the 11 views and 5 photo cameras, overlap
    with the skin, and hashes of everything outside the apron region and of H's rear region (z >= 27.6, x >= 54)"""
    import hashlib
    from bpy_extras.object_utils import world_to_camera_view
    A, Pb = CFG['apron'], CFG['probe_body']; body = bpy.data.objects[BODY]; me = body.data; n = len(me.vertices)
    Vb = np.empty(n * 3); me.vertices.foreach_get('co', Vb); Vb = Vb.reshape(-1, 3)
    M = np.array(body.matrix_world); Vb = Vb @ M[:3, :3].T + M[:3, 3]
    reg = (Vb[:, 0] >= Pb['x_min']) & (Vb[:, 2] < Pb['z_max']) & (np.abs(Vb[:, 1]) < Pb['y_max'])
    apr = (Vb[:, 0] >= A['x_min']) & (Vb[:, 2] < A['z_top'])
    hreg = (Vb[:, 2] >= Pb['h_z']) & (Vb[:, 0] >= Pb['h_x'])
    hx = lambda m: hashlib.sha256(np.ascontiguousarray(Vb[m], np.float32).tobytes()).hexdigest()
    R['body_n'] = np.array([n, len(me.edges), len(me.polygons), int(hreg.sum()), int(apr.sum())])
    R['body_hash_outside'] = np.array(hx(~apr)); R['body_hash_h'] = np.array(hx(hreg))
    ri = np.nonzero(reg)[0]; R['body_reg_i'] = ri; R['body_reg_V'] = Vb[ri]
    le = np.empty(len(me.loops), np.int64); me.loops.foreach_get('edge_index', le)
    open_e = np.nonzero(np.bincount(le, minlength=len(me.edges)) == 1)[0]
    ev = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
    ov = np.zeros(n, bool); ov[ev[open_e].ravel()] = True
    R['body_open_edges'] = np.array(len(open_e)); R['body_reg_open'] = ov[ri]
    # visibility of every region vertex: first hit of the ray from the camera is the vertex itself
    scn = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    cams = [(f'view {m.frame}', m.camera) for m in sorted(scn.timeline_markers, key=lambda m: m.frame) if m.camera]
    for nm in Pb['photo_cameras']:
        cams.append((nm, cam_json(nm + '.json')))
    vis = np.zeros((len(cams), len(ri)), bool)
    for ci, (nm, c) in enumerate(cams):
        if isinstance(c, dict):
            loc = Vector(c['location']); u, v = project(Vb[ri], c); inf = (u >= 0) & (u <= c['width']) & (v >= 0) & (v <= c['height'])
        else:
            loc = c.matrix_world.translation; inf = np.array([0 <= q.x <= 1 and 0 <= q.y <= 1 and q.z > 0
                                                              for q in (world_to_camera_view(scn, c, Vector(p)) for p in Vb[ri])])
        for j in np.nonzero(inf)[0]:
            p = Vector(Vb[ri[j]]); d = p - loc; L = d.length
            hit, hl, _, _, ob, _ = scn.ray_cast(dg, loc, d / L, distance=L + 0.2)
            vis[ci, j] = hit and ob is not None and ob.name == BODY and (hl - p).length < Pb['vis_tol']
    R['body_reg_vis'] = vis; R['vis_cams'] = np.array([c[0] for c in cams])
    # overlap pairs skin x body (BVH of every polygon, as the R2B report's base 108)
    sk = bpy.data.objects[SKIN]; ms = sk.data; Vs = np.empty(len(ms.vertices) * 3); ms.vertices.foreach_get('co', Vs)
    tb = BVHTree.FromPolygons(Vb.tolist(), [tuple(q.vertices) for q in me.polygons])
    ts = BVHTree.FromPolygons(Vs.reshape(-1, 3).tolist(), [tuple(q.vertices) for q in ms.polygons])
    R['overlap'] = np.array(len(ts.overlap(tb)))


def cmd_probe(out):
    St, Pc = CFG['stations'], CFG['p7']
    skin, strip = bpy.data.objects[SKIN], bpy.data.objects[STRIP]
    V, T = BP.mesh(skin); SV, ST = BP.mesh(strip); tr = bvh(V, T); st = bvh(SV, ST)
    zs = np.arange(9.0, 18.3, St['dz']); R = dict(zs=zs, V=V.astype(np.float32), T=T.astype(np.int32))
    rows = []
    for kind, ss in (('run', St['run_y']), ('side', St['side_x'])):
        A = station_rays(tr, ss, kind, zs); B = station_rays(st, ss, kind, zs)
        R['prof_' + kind] = A
        for i, s in enumerate(ss):
            hit = np.isfinite(A[i]); zb = zs[hit].min(); zt = zs[hit].max()
            zsb = zs[np.isfinite(B[i])].min() if np.isfinite(B[i]).any() else zt - 2.2
            f0, f1 = zb + round_top(s, kind) + St['foot'], zsb - St['top_below_strip']
            m = hit & (zs >= f0) & (zs <= f1); r = A[i]
            lean = float(np.interp(f1, zs[hit], r[hit]) - np.interp(f0, zs[hit], r[hit]))
            bulge = float(r[m].max() - r[m].min())
            rface = float(np.interp(zb + 0.6, zs[hit], r[hit]))
            zu, gap, rad = arris(tr, s, kind, rface, zb)
            rows.append([0 if kind == 'run' else 1, s, zb, zsb, zt, lean, bulge, rface, zu, gap, rad])
    R['stations'] = np.array(rows, float)
    cam = json.loads((REF / 'cameras' / Pc['camera']).read_text()); u, v = project(V, cam)
    sel = V[:, 1] < -26.0; edge = []
    for uc in Pc['u']:
        k = sel & (np.abs(u - uc) <= 4)
        edge.append(v[k].max() if k.any() else np.nan)
    R['p7_edge'] = np.array(edge)
    ys = np.arange(0, 28.01, 0.25); R['plan'] = BP.outline(V, T, ys + BP.EPS); R['plan_y'] = ys
    allx = [(o.matrix_world @ Vector(c)).x for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() for c in o.bound_box]
    R['L'] = np.array([max(allx), min(allx)])
    R['skin_z'] = np.array([V[:, 2].min(), V[:, 2].max()])
    # outer-face vertices (first hit of a ray coming in along each vertex's own direction), for the fold report
    _, _, ux, uY = polar(V[:, 0], np.abs(V[:, 1])); outer = np.zeros(len(V), bool)
    for i, p in enumerate(V):
        d = Vector((ux[i], np.sign(p[1]) * uY[i], 0.0)); h = tr.ray_cast(Vector(p) + 3.0 * d, -d, 3.2)
        outer[i] = h[0] is not None and abs(h[3] - 3.0) < 0.03
    R['outer'] = outer
    # strip seat: signed distance of every strip vertex to the skin (the strip is not moved, so it must not change)
    seat = np.full(len(SV), np.nan)
    for i, p in enumerate(SV):
        h = tr.find_nearest(Vector(p), 1.0)
        if h[0] is not None:
            seat[i] = h[3] if (Vector(p) - h[0]).dot(h[1]) >= 0 else -h[3]
    R['strip_seat'] = seat
    # symmetry
    neg = V[:, 1] < -0.05; dm = [tr.find_nearest(Vector((p[0], -p[1], p[2])))[3] for p in V[neg][::7]]
    R['sym'] = np.array([max(dm)])
    # penetration: skin vertices inside body, exhaust or wheels (nearest point within 0.6 mm, behind its face)
    pen = {}
    names = [o.name for o in bpy.data.objects if o.type == 'MESH' and (o.name in ('body', 'exhaust') or 'wheel' in o.name.lower() or 'tyre' in o.name.lower() or 'tire' in o.name.lower())]
    for nm in names:
        Vo, To = BP.mesh(bpy.data.objects[nm]); to = bvh(Vo, To); c = 0
        for p in V:
            h = to.find_nearest(Vector(p), 0.6)
            if h[0] is not None and (Vector(p) - h[0]).dot(h[1]) < 0:
                c += 1
        pen[nm] = c
    R['pen'] = np.array(json.dumps(pen))
    R['hashes'] = np.array(json.dumps({o.name: BP.geo_hash(o) for o in bpy.data.objects if o.type == 'MESH'}))
    probe_body(R)
    np.savez_compressed(out, **R)
    led = str(Path(out).with_suffix('')) + '_bp.npz'
    BP.cmd_probe(led)
    print('PROBE', out, flush=True)


# ---------------------------------------------------------------- gates (plain python)
def tri_normals(V, T):
    a = V[T]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)


def evaluate(base, cand):
    G, Pc = CFG['gates'], CFG['p7']
    B, C = np.load(base), np.load(cand)
    Bl = np.load(base.replace('.npz', '_bp.npz')); Cl = np.load(cand.replace('.npz', '_bp.npz'))
    rows = []; sc = C['stations']; sb = B['stations']
    nm = lambda r: ('y %g' if r[0] == 0 else 'side x %g') % r[1]
    wl = np.argmax(np.abs(sc[:, 5])); wb = np.argmax(sc[:, 6])
    rows.append(('lean', 'G-R2 face lean (strip foot - lower foot) ' + ', '.join(f'{nm(r)}: {r[5]:+.2f}' for r in sc) +
                 f'; worst {sc[wl, 5]:+.3f} at {nm(sc[wl])} (|.| <= {G["lean_max"]})', np.abs(sc[:, 5]).max() <= G['lean_max']))
    rows.append(('bulge', 'G-R2 face bulge ' + ', '.join(f'{nm(r)}: {r[6]:.2f}' for r in sc) +
                 f'; worst {sc[wb, 6]:.3f} at {nm(sc[wb])} (<= {G["bulge_max"]})', sc[:, 6].max() <= G['bulge_max']))
    ra = sc[:, 10]; wa = np.nanargmax(ra)
    rows.append(('arris', 'info (superseded by the R2B lower round): lower arris radius ' + ', '.join(f'{nm(r)}: {r[10]:.2f}' for r in sc) +
                 f'; worst {ra[wa]:.2f} at {nm(sc[wa])} (<= {G["arris_r_max"]})', True))
    ph = np.array(Pc['photo_lower_edge_v'], float); e = (ph - C['p7_edge']) / Pc['px_per_mm']; eb = (ph - B['p7_edge']) / Pc['px_per_mm']
    rows.append(('p7_edge', 'P7 side-return lower edge, photo - model (mm, + = model high) ' + ', '.join(f'u {u}: {x:+.2f}' for u, x in zip(Pc['u'], e)) +
                 f'; worst {np.abs(e).max():.3f} (<= {G["p7_edge_tol"]}); Step 176 was {eb.min():+.2f}..{eb.max():+.2f}', np.abs(e).max() <= G['p7_edge_tol']))
    dep = lambda L: np.c_[L[:, 1] - L[:, 2], L[:, 4] - L[:, 5]]      # bumper outer top edge - body above it, both sides
    lb, lc = dep(Bl['ledge']), dep(Cl['ledge']); ly = Bl['ledge_y']; d = lc - lb; k = np.unravel_index(np.nanargmax(np.abs(d)), d.shape)
    rows.append(('ledge', f'ledge depth vs Step 176, worst {d[k]:+.3f} at y {ly[k[0]]:g}; '
                 f'Step 176 {np.nanmin(lb):.2f}..{np.nanmax(lb):.2f}, this {np.nanmin(lc):.2f}..{np.nanmax(lc):.2f} (|.| <= {G["ledge_tol"]})',
                 np.nanmax(np.abs(d)) <= G['ledge_tol']))
    rows.append(('exhaust', f'skin below z {BP.CFG["gates"]["exhaust_z"]:g} to the exhaust min {float(Cl["exhaust_min"]):.3f} (Step 176 {float(Bl["exhaust_min"]):.3f}; >= min(174, {BP.CFG["gates"]["exhaust_min"]}))',
                 float(Cl['exhaust_min']) >= min(float(Bl['exhaust_min']), BP.CFG['gates']['exhaust_min']) - 1e-6))
    c0, b0 = sc[(sc[:, 0] == 0) & (sc[:, 1] == 0)][0], sb[(sb[:, 0] == 0) & (sb[:, 1] == 0)][0]
    rows.append(('centre_bottom', f'centre lowest z {c0[2]:.3f} vs Step 176 {b0[2]:.3f} (|.| <= {G["centre_bottom_tol"]})', abs(c0[2] - b0[2]) <= G['centre_bottom_tol']))
    fh, fb = c0[4] - c0[2], b0[4] - b0[2]
    rows.append(('face_h_centre', f'face height at the centre {fh:.3f} vs Step 176 {fb:.3f} (|.| <= {G["face_h_tol"]}); '
                 f'whole skin z extent (direct-rear outline incl. the side wrap) {np.ptp(C["skin_z"]):.2f} vs {np.ptp(B["skin_z"]):.2f}', abs(fh - fb) <= G['face_h_tol']))
    dp = np.abs(C['plan'] - B['plan']); rows.append(('plan', f'plan outline (whole-section max x) vs Step 176 max {np.nanmax(dp):.4f} (<= {G["plan_tol"]})', np.nanmax(dp) <= G['plan_tol']))
    rows.append(('L', f'overall length {C["L"][0] - C["L"][1]:.3f} vs Step 176 {B["L"][0] - B["L"][1]:.3f} (|.| <= {G["L_tol"]})', abs((C['L'][0] - C['L'][1]) - (B['L'][0] - B['L'][1])) <= G['L_tol']))
    same_topo = C['T'].shape == B['T'].shape and np.array_equal(C['T'], B['T'])
    if same_topo:
        cosang = (tri_normals(C['V'].astype(float), C['T']) * tri_normals(B['V'].astype(float), B['T'])).sum(1)
        tar = lambda V: np.linalg.norm(np.cross(V[C['T'][:, 1]] - V[C['T'][:, 0]], V[C['T'][:, 2]] - V[C['T'][:, 0]]), axis=1) / 2
        real = (tar(C['V'].astype(float)) >= G['turn_area_min']) & (tar(B['V'].astype(float)) >= G['turn_area_min'])
        nsl = int(((cosang < np.cos(np.radians(G['turn_deg']))) & ~real).sum())
        turned = int(((cosang < np.cos(np.radians(G['turn_deg']))) & real).sum()); mt = float(np.degrees(np.arccos(np.clip(cosang[real].min(), -1, 1))))
    else:
        turned, mt, nsl = -1, float('nan'), 0
    rows.append(('inverted', f'faces turned > {G["turn_deg"]:g} deg vs Step 176: {turned} (max turn {mt:.1f} deg; faces >= {G["turn_area_min"]:g} mm2, '
                 f'{nsl} sliver faces below it turned - zero-area slivers on the y = 0 seam, normal undefined)', turned == 0))
    if same_topo:
        (E, db, ab), (_, dc, ac) = edge_dihedrals(B['V'].astype(float), B['T']), edge_dihedrals(C['V'].astype(float), C['T'])
        ok = (ab >= G['fold_area_min']) & (ac >= G['fold_area_min']); inc = np.where(ok, dc - db, -np.inf); w = np.argmax(inc)
        fold = f'max {inc[w]:.1f} deg at {np.round(C["V"][E[w]].astype(float).mean(0), 2).tolist()} ({db[w]:.1f} -> {dc[w]:.1f}), {int((inc > G["fold_deg"]).sum())} edges over'
        fold_ok = inc[w] <= G['fold_deg']
    else:
        fold, fold_ok = 'topology differs', False
    rows.append(('fold', f'edge dihedral increase vs Step 176 (edges between faces >= {G["fold_area_min"]:g} mm2): {fold} (<= {G["fold_deg"]:g})', fold_ok))
    sb_, sc_ = B['strip_seat'], C['strip_seat']; ok = np.isfinite(sb_) & np.isfinite(sc_)
    ds = np.abs(sc_ - sb_)[ok] if ok.any() else np.array([np.inf]); lost = int((np.isfinite(sb_) & ~np.isfinite(sc_)).sum())
    rows.append(('strip_seat', f'strip-to-skin seat (signed, {ok.sum()} strip vertices within 1 mm) change vs Step 176 max {ds.max():.4f}, '
                 f'lost {lost}; this min {np.nanmin(sc_):+.3f} vs 176 {np.nanmin(sb_):+.3f} (change <= {G["seat_tol"]}, none lost)',
                 ds.max() <= G['seat_tol'] and lost == 0))
    rows.append(('symmetric', f'mirror distance max {float(C["sym"][0]):.4f} vs Step 176 {float(B["sym"][0]):.4f} (its tessellation is not mirrored; <= 174 + {G["sym_tol"]})',
                 float(C['sym'][0]) <= float(B['sym'][0]) + G['sym_tol']))
    pb, pc = json.loads(str(B['pen'])), json.loads(str(C['pen']))
    rows.append(('penetration', 'skin vertices inside ' + ', '.join(f'{k}: {pc[k]} (176 {pb.get(k)})' for k in pc), all(pc[k] <= pb.get(k, 0) for k in pc)))
    hb, hc = json.loads(str(B['hashes'])), json.loads(str(C['hashes']))
    diff = sorted(k for k in hc if hc[k] != hb.get(k))
    rows.append(('others', 'objects differing from Step 176: ' + (', '.join(diff) or 'none') + ' (only bumper_rear_skin and body allowed)', set(diff) <= {SKIN, BODY}))
    rows += evaluate_r2b(B, C)
    return rows


def lower_edge(V, T, cam, y0):
    """the lowest image point of the skin's section at y = y0 (x > 60) in a camera: u, v, px per mm of z there"""
    P = section(V, T, y0); P = P[P[:, 0] > 60]
    if not len(P):
        return np.nan, np.nan, np.nan
    u, v = project(P, cam); i = np.argmax(v); u2, v2 = project(np.array([P[i], P[i] + [0, 0, 1.0]]), cam)
    return u[i], v[i], abs(v2[1] - v2[0])


def evaluate_r2b(B, C):
    """R2B gates: (a) P2/P5 lower-edge outline, (b) P7 lower profile, (e) owner-rear lower edge ends, (f) the apron"""
    G, PL = CFG['gates'], CFG['photo_lower']; V, T = C['V'].astype(float), C['T']; rows = []
    fm = lambda a: ' '.join(f'{s:g}:{x:+.2f}' if np.isfinite(x) else f'{s:g}:n/a' for s, x in zip(PL['stations'], a))
    worst = 0.0
    for nm in ('P2', 'P5'):
        cam = cam_json(PL[nm]['camera']); ph = np.array(PL[nm]['picks'], float); res = []
        for s in PL['stations']:
            u, v, pm = lower_edge(V, T, cam, -s + 1.3e-4)
            res.append((v - np.interp(u, ph[:, 0], ph[:, 1], left=np.nan, right=np.nan)) / pm)
        res = np.array(res); worst = max(worst, np.nanmax(np.abs(res)) if np.isfinite(res).any() else np.inf)
        rows.append((f'lower_{nm}', f'(a) {nm} lower-edge outline, model - photo (mm, + = model low) at |y| ' + fm(res) +
                     f'; worst {np.nanmax(np.abs(res)):.2f} (<= {G["p2p5_tol"]})', np.nanmax(np.abs(res)) <= G['p2p5_tol']))
    P7 = CFG['p7_profile']; cam = cam_json(P7['camera']); Vl = V[V[:, 1] < 0]; u, v = project(Vl, cam)
    def prof(shift):
        out = []
        for uc, vc in P7['picks']:
            k = np.abs(u + shift - uc) <= P7['du']
            out.append((v[k].max() - vc) / P7['px_per_mm'] if k.any() else np.nan)
        return np.array(out)
    p0, p1 = prof(0.0), prof(P7['shift_px']); us = np.array([q[0] for q in P7['picks']]); g = us <= P7['gate_u_max']
    rows.append(('p7_profile', '(b) P7 lower profile incl. the round, model - photo (mm, + = model low) ' +
                 ' '.join(f'u{int(a)}:{x:+.2f}' for a, x in zip(us, p0)) + f'; worst u <= {P7["gate_u_max"]} {np.nanmax(np.abs(p0[g])):.2f} '
                 f'(<= {G["p7_profile_tol"]}); end columns u > {P7["gate_u_max"]} = the bumper-end position item (not admitted: P2/P5 '
                 f'do not show it); with the rear end registered ({P7["shift_px"]:+g} px): ' + ' '.join(f'{x:+.2f}' for x in p1),
                 np.nanmax(np.abs(p0[g])) <= G['p7_profile_tol']))
    OR = CFG['owner_rear']; cam = cam_json(OR['camera'])
    vc = lower_edge(V, T, cam, 1.3e-4)[1]; ends = [(s * sd, lower_edge(V, T, cam, s * sd + 1.3e-4)[1]) for s in OR['ends'] for sd in (-1, 1)]
    we = max(ends, key=lambda q: q[1] if np.isfinite(q[1]) else -1e9)
    rows.append(('owner_rear_ends', f'(e) owner-rear camera: lower edge v at the centre {vc:.1f} px, outer ends |y| {OR["ends"][0]:g}-{OR["ends"][-1]:g} '
                 f'lowest {we[1]:.1f} px at y {we[0]:+g} (end - centre {we[1] - vc:+.1f} px = {(we[1] - vc) / OR["px_per_mm"]:+.2f} mm, <= 0: no lower than the centre)',
                 we[1] <= vc))
    # (f) the hidden apron
    bi, ci = B['body_reg_i'], C['body_reg_i']; same = np.array_equal(bi, ci) and np.array_equal(B['body_n'][:3], C['body_n'][:3])
    if same:
        mv = np.linalg.norm(C['body_reg_V'] - B['body_reg_V'], axis=1) > 1e-6
        vis_c, vis_b = C['body_reg_vis'][:, mv], B['body_reg_vis'][:, mv]
        per = {str(nm): int(a.sum() + b.sum()) for nm, a, b in zip(C['vis_cams'], vis_c, vis_b) if a.sum() + b.sum()}
        nvis = int((vis_c.any(0) | vis_b.any(0)).sum()); nopen = int((C['body_reg_open'][mv] & (vis_c.any(0) | vis_b.any(0))).sum())
        rows.append(('apron_hidden', f'(f) body apron: {int(mv.sum())} vertices moved (lift max {np.max(C["body_reg_V"][mv, 2] - B["body_reg_V"][mv, 2]) if mv.any() else 0:.2f} mm), '
                     f'visible before or after in {len(C["vis_cams"])} cameras (11 views + 5 photo): {nvis} {per or ""} (== 0)', nvis == 0))
        rows.append(('apron_open', f'(f) body open edges {int(C["body_open_edges"])} vs Step 176 {int(B["body_open_edges"])} (topology unchanged); '
                     f'moved open-edge vertices visible: {nopen} (== 0)', int(C['body_open_edges']) == int(B['body_open_edges']) and nopen == 0))
    else:
        rows.append(('apron_hidden', '(f) body topology or region differs from Step 176', False))
    rows.append(('overlap', f'(f) skin x body BVH overlap pairs {int(C["overlap"])} vs Step 176 {int(B["overlap"])} (R2B report base on the Step 175 body: '
                 f'{G["overlap_s175"]}; <= Step 176)', int(C['overlap']) <= int(B['overlap'])))
    rows.append(('body_outside', f'(f) body outside the apron region (x >= {CFG["apron"]["x_min"]}, z < {CFG["apron"]["z_top"]}) and H\'s rear region '
                 f'(z >= {CFG["probe_body"]["h_z"]}, x >= {CFG["probe_body"]["h_x"]}, {int(C["body_n"][3])} vertices) hash-identical to Step 176: '
                 f'{str(C["body_hash_outside"]) == str(B["body_hash_outside"])}, {str(C["body_hash_h"]) == str(B["body_hash_h"])}; apron region found: {int(C["body_n"][4])} vertices',
                 str(C['body_hash_outside']) == str(B['body_hash_outside']) and str(C['body_hash_h']) == str(B['body_hash_h']) and int(C['body_n'][4]) > 0))
    return rows


def edge_dihedrals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ar = np.linalg.norm(n, axis=1) / 2; n = n / (2 * ar[:, None] + 1e-30)
    e = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1).reshape(-1, 2), 1); f = np.repeat(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; i = np.nonzero((e[1:] == e[:-1]).all(1))[0]; f0, f1 = f[i], f[i + 1]
    return e[i], np.degrees(np.arccos(np.clip((n[f0] * n[f1]).sum(1), -1, 1))), np.minimum(ar[f0], ar[f1])


def cmd_cornerfold(ref, out, skin_npz=None):
    """cycle-3 gate (B6 rider, the gate the B6 attempts used): edges of the skin whose dihedral grew > deg over the same
    edge of the reference skin (REF.npz: probe of the same topology before the section - `planref` for the refined
    candidate, `plan` for Step 178), both faces >= area_min (0.002 mm2 / 16: the refined rows' faces count like the old
    ones), at the lower corners (reference midpoint tau >= tau_min, z < z_max), de-duplicated on a `dedupe` grid; a fold is
    visible when it is the first ray hit (within lamplift's foldvis_tol) from one of the 11 timeline views or the photo
    cameras, in frame. Both sides reported. --skin FIN.npz puts another skin (V, T) into this scene first (the B6 attempts,
    whose blends are gone, are re-tested in the Step 178 scene)."""
    import lamplift as LL
    K = CFG['loft']['corner_fold']; skin = bpy.data.objects[SKIN]
    if skin_npz:
        d = np.load(skin_npz); me = bpy.data.meshes.new('skin_x'); me.from_pydata(d['V'].astype(float).tolist(), [], d['T'].tolist())
        skin.data = me
    V, T = BP.mesh(skin); R = np.load(ref); Vr, Tr = R['V'].astype(float), R['T']
    if not np.array_equal(T, Tr):
        sys.exit('REFUSED: the reference skin has another topology')
    E, d0, a0 = edge_dihedrals(Vr, T); _, d1, a1 = edge_dihedrals(V, T)
    m0 = (Vr[E[:, 0]] + Vr[E[:, 1]]) / 2; tv, _, _, _ = polar(m0[:, 0], np.abs(m0[:, 1]))
    cor = (tv >= K['tau_min']) & (m0[:, 2] < K['z_max']) & (a0 >= K['area_min']) & (a1 >= K['area_min'])
    inc = np.where(cor, d1 - d0, -np.inf); k = inc > K['deg']
    m = (V[E[:, 0]] + V[E[:, 1]]) / 2; q = np.unique(np.round(m[k] / K['dedupe']).astype(int), axis=0, return_index=True)[1]
    W, I = m[k][q], inc[k][q]; rep_path = str(Path(out).with_suffix('')) + '_folds.json'
    json.dump(dict(folds={SKIN: dict(added=int(k.sum()), where=W.round(5).tolist(), inc=I.round(2).tolist())}), open(rep_path, 'w'))
    vis_out = str(Path(out).with_suffix('')) + '_vis.json'
    LL.foldvis(rep_path, vis_out, [str(REF / 'cameras' / (c + '.json')) for c in K['photo_cameras']])
    fv = json.load(open(vis_out))[SKIN]['visible_at']; isv = np.array([str(p) in fv for p in W.round(5).tolist()], bool)
    res = dict(edges_corner=int(cor.sum()), edges_over=int(k.sum()), max_inc=round(float(inc[cor].max()), 2), points=len(W))
    for nm, sd in (('left', W[:, 1] < 0), ('right', W[:, 1] >= 0)):
        v = sd & isv; w = np.argmax(np.where(v, I, -1)) if v.any() else None
        res[nm] = dict(points=int(sd.sum()), visible=int(v.sum()), hidden=int((sd & ~isv).sum()),
                       worst_visible=None if w is None else [round(float(I[w]), 1), np.round(W[w], 2).tolist()],
                       visible_by_inc={f'{a:g}-{b:g}': int((v & (I > a) & (I <= b)).sum()) for a, b in ((4, 6), (6, 8), (8, 10), (10, 15), (15, 20), (20, 90))})
    ok = res['left']['visible'] == 0 and res['right']['visible'] == 0; res['pass'] = ok
    Path(out).write_text(json.dumps(res, indent=1))
    print('GATE', 'PASS' if ok else 'FAIL', 'corner_fold |', f'lower-corner edges (tau >= {K["tau_min"]}, z < {K["z_max"]}) whose dihedral grew > {K["deg"]} deg '
          f'over the reference: {res["edges_over"]} of {res["edges_corner"]} (max {res["max_inc"]}); visible in 11 views + {len(K["photo_cameras"])} photo cameras: '
          f'left {res["left"]["visible"]} (worst {res["left"]["worst_visible"]}), right {res["right"]["visible"]} (worst {res["right"]["worst_visible"]}) (== 0 both sides)', flush=True)


def cmd_gates(base, cand, *ctls):
    rows = evaluate(base, cand); bad = 0
    for k, v, ok in rows:
        print('GATE', 'PASS' if ok else 'FAIL', k, '|', v); bad += not ok
    for c in ctls:
        fails = [k for k, v, ok in evaluate(base, c) if not ok]
        print('CONTROL', Path(c).stem, 'fails:', ', '.join(fails) or 'NOTHING')
    sys.exit(3 if bad else 0)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2], a[3] if len(a) > 3 else 'cand')
    elif a[0] == 'probe':
        cmd_probe(a[1])
    elif a[0] == 'cornerfold':
        cmd_cornerfold(a[1], a[2], a[a.index('--skin') + 1] if '--skin' in a else None)
    elif a[0] == 'gates':
        cmd_gates(*a[1:])
