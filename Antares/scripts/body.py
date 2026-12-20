"""Round 20 builds 1-3 (none shipped): the body of the 150 mm saloon as one mirrored, design-driven Catmull-Clark skin.

Build 1 interpolated generated cage targets (sections from the rails in ZONES; Jacobi on the limit surface) and
displaced masked insets: lumpy and saw-toothed. Build 2 cut the lamp, grille, plate and strip outlines as conforming
edge loops on a shared-station front cap and added the window tub; the base skin was still unfair. Build 3 replaces
the interpolation with fit_cage: a regularised least-squares fit of a regular cage (adjacent column ratio <= 1.3:1) to
dense samples of the design curves only, lam * |D2 P|^2 on the control net, dropped across the declared creases, the
A step and the shut columns. On design d7 at lam 0.1 the body (x -56..+64.7) fits fair with 0 crossings; the face
and tail do not, and 37's face and tail do not meet the d7 skin (joint steps up to 2.7 mm). See REVIEW.md Step 63.

    python3 body.py targets OUT.json           # design -> cage targets and check samples (needs scipy; design.py)
    python3 body.py fit NPZ TARGETS LAM OUT    # the regularised fit (called by the Blender half)
    Blender -b --factory-startup -P Antares/scripts/body.py -- OUTDIR [LEVEL] [--lam L] [--bare]
                                               # --bare: fitted bare skin and the R1-R3 rejection test only;
                                               # otherwise the build, checks, renders, .blend, STL
"""
import json, math, os, re, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
REF = os.path.join(ANT, 'agents', 'ref')
R37_BLEND = os.path.join(ANT, 'Exterior-study.blend')

NR = 15                                  # half-points per side column: 0 tuck .. 14 crown
NK = 7                                   # cap columns: 0 = end ring .. 6 = centreline
CAP_F = [1.0, 0.885, 0.745, 0.575, 0.385, 0.19, 0.0]   # cap columns as fractions of the ring's distance from y 0 (adjacent gaps <= 1.3:1)
COL_HMAX, COL_GRAD = 4.5, 0.22           # regular cage: largest column gap (mm) and the gap growth per mm away from a small gap
LAND = dict(WB=-32.55, WT=-14.65, AF=-29.56, B1=2.79, B2=4.27, CF=40.9, RT=27.41, RB=48.37)   # opening ends (no design curve)
X_RING_F, X_RING_R = -67.0, 69.0
SHUT_W, SHUT_D, STRIP_H, LENS_D, GRILLE_D, PLATE_D = 0.45, 0.25, 0.30, 0.25, 0.60, 0.30
SHELL_T = 1.2
SNAP_EK = dict(tail_lamp=0.95, plate_rear=0.95)   # outline snap may move a vertex up to EK x its shortest edge (front 0.45: 0.7 folds at the lamp/shut corner)
Z_A2F, Z_A2R = 10.3, 12.5                # second bumper row (under the face's bulge), front / rear
PROF_TAPER = 10.0                        # mm from y 0 over which an end row blends from the y-0 profile to its band
INNER_RP = 4.0                           # mm over which the inner wall's positions are smoothed
INNER_R = 2.5                            # mm over which the inner wall's offset direction is diffused
KEY = 0.2                                # parts sunk into the host skin
TUCK_DZ = 0.0                            # end-cap tuck under the bottom row: flat (0.4 up hooked and folded at the corners)
INSET_R = 0.10                           # half width of the lens / grille / plate edge ramp (0.04 folded under the bonnet crease)
SHUT_RAWN = bool(os.environ.get('B2_RAWN'))
BAND_TOL = 0.8                           # skin vertices farther than this from an inset's band are not part of it
INSET_NR = 1.0                           # mm over which the inset displacement direction is diffused
INNER_MIN = (0.4, 0.8)                   # inner wall points nearer the outer skin than 0.4 mm go to 0.8 mm behind it
STRIP_W = 1.2                            # strip width (>= 0.45); the design gives the strip line only
GRILLE_S1, LAMP_S0, BONNET_Z = 8.64, 9.31, 20.22   # grille outer end / lamp inner end (nose band s), bonnet edge z over the grille


# ====================================================================== part 1: targets (system python3 + scipy)
FIT_DAMP = 1e-2                          # numerical guard: damp * |cage move| (rms) so cage directions no sample sees (under a sharp crease) stay put
FIT_LAM = 0.1                            # build 3: the knee of the sweep on d6 and d7 (no lambda reached bare G3 max <= 0.03)
FIT_SHUTS = ('shut_C', 'bonnet_shut', 'lid_shut')   # shut_C is protected; the other two lie on the creased cage row 8
PROT_ROWS = ('crown_glass', 'dlo_top', 'belt', 'arch_front', 'arch_rear', 'shut_C')
P_LIMITS = dict(crown_glass=0.10, dlo_top=0.109, belt=0.054, arch_front=0.088, arch_rear=0.055, shut_C=0.10)   # build-2 ruling 3


def graded_cols(xaf, xar, x_step):
    """Regular cage columns: the arch columns (named), the end rings and the opening landmarks are fixed; every free
    span is filled from a size field h(x) = min(HMAX, g_s + GRAD * distance to each small gap s), equal steps in
    integral(1/h), so adjacent gaps stay within 1.3:1 outside the arch columns."""
    fixed = {X_RING_F: ('ring', X_RING_F), X_RING_R: ('ring', X_RING_R)}
    for i, x in enumerate(xaf): fixed[float(x)] = ('archF', i)
    for i, x in enumerate(xar): fixed[float(x)] = ('archR', i)
    for k in ('WB', 'AF', 'WT', 'B1', 'B2', 'RT'): fixed[LAND[k]] = ('x', LAND[k])
    fixed[x_step + 0.55] = ('x', x_step + 0.55)
    src = [(LAND['WB'], LAND['AF'], 1.0), (LAND['B1'], LAND['B2'], LAND['B2'] - LAND['B1']),
           (xaf[0], xaf[0], 1.69), (xaf[-1], xaf[-1], 1.73), (xar[0], xar[0], 1.3), (xar[-1], xar[-1], 1.74),
           (X_RING_F, X_RING_F, 3.0), (X_RING_R, X_RING_R, 3.0)]
    for xr in filter(None, os.environ.get('ANTARES_REFINE_X', '').split(',')):     # fallback 1: columns x2 within 6 mm
        src.append((float(xr) - 6.0, float(xr) + 6.0, 1.95))

    def h(x):
        return min([COL_HMAX] + [g + COL_GRAD * max(a - x, x - b, 0.0) for a, b, g in src])
    fx = sorted(fixed); out = [fixed[fx[0]]]
    for a, b in zip(fx[:-1], fx[1:]):
        if fixed[a][0] == fixed[b][0] and fixed[a][0] in ('archF', 'archR'): out.append(fixed[b]); continue
        xx = np.linspace(a, b, 401); xm = 0.5 * (xx[1:] + xx[:-1])
        f = np.r_[0, np.cumsum(np.diff(xx) / np.array([h(x) for x in xm]))]; n = max(1, int(round(f[-1])))
        out += [('x', float(np.interp(k * f[-1] / n, f, xx))) for k in range(1, n)] + [fixed[b]]
    return out


def fit_data(dz, D, C):
    """Build 3 data: dense 0.5 mm samples of the on-skin design curves (the 27 judged by G2, plus shut_C, a protected
    row) and the design sections (design.py SECTION_X), folded to the left side. Weight 4 on the protected rows."""
    out = []; L = LAND
    for name, cv in C.items():
        if cv.get('type') == 'section' or (name in SHUT_NAMES and name not in FIT_SHUTS): continue
        P = resample3(dz.evaluate(cv, 3000), 0.5); P[:, 1] = -np.abs(P[:, 1]); x = P[:, 0]
        keep = np.abs(x) <= D['fixed']['L'] / 2 + 0.05
        if name == 'crown_glass': keep &= ~(((x > L['WB']) & (x < L['WT'])) | ((x > L['RT']) & (x < L['RB'])))
        if name == 'shoulder':                         # the side's widest line ends where the band plans take the corner;
            ends = [dz.evaluate(C[k], 400) for k in ('nose_plan_hi', 'tail_plan_hi')]     # beyond, it lies off the body
            keep &= (x >= ends[0][np.argmin(ends[0][:, 1]), 0]) & (x <= ends[1][np.argmin(ends[1][:, 1]), 0])
        P = P[keep]
        if name == 'rubbing_strip': P[:, 1] += dz.STRIP_PROUD          # the strip face is proud; the skin is under it
        out.append(dict(name=name, w=4.0 if name in PROT_ROWS else 1.0, pts=P.round(5).tolist()))
    for x in dz.SECTION_X:
        P, _ = dz.section_at(D, x, 400)
        if P is None: continue
        P = resample3(P, 0.5); P[:, 1] = -np.abs(P[:, 1])
        zb = {n_: float(np.interp(x, *np.array(sorted((q[0], q[2]) for q in dz.evaluate(C[n_], 2000))).T)) for n_ in ('belt', 'dlo_top')}
        dlo = L['AF'] <= x <= L['B1'] or L['B2'] <= x <= L['CF']; scr = L['WB'] <= x <= L['WT'] or L['RT'] <= x <= L['RB']
        P = P[~((dlo & (P[:, 2] > zb['belt'] + 0.3) & (P[:, 2] < zb['dlo_top'] - 0.3)) | (scr & (P[:, 2] > zb['dlo_top'] + 0.3)))]
        out.append(dict(name=f'section_{x:g}', w=1.0, pts=P.round(5).tolist()))
    return out


def targets_main(out):
    sys.path.insert(0, HERE)
    import design as dz
    D = dz.jload(os.environ.get('ANTARES_DESIGN', dz.DESIGN)); dz.CURVES.update(D['curves']); C = D['curves']

    def ev(name, m=400):
        return dz.evaluate(C[name], m)

    fit = fit_data(dz, D, C)                             # build 3: design curves and design sections (before ZONES changes)

    # ---- composite rails for the side sections: edge = bonnet_shut | A step | belt | C pillar | lid_shut; crown
    bs, be, ls = ev('bonnet_shut', 300), ev('belt', 300), ev('lid_shut', 300)
    z_ahead, z_behind = 30.17, 27.73                     # ruling: the A-pillar step, no blend
    x_step = float(np.mean(ev('shut_A', 50)[:, 0]))      # in the shut_A groove
    ya = bs[-1, 1] + (bs[-1, 1] - bs[-20, 1]) / (bs[-1, 0] - bs[-20, 0]) * (x_step - 0.08 - bs[-1, 0])
    step_pts = [[x_step - 0.08, ya, z_ahead], [x_step - 0.04, ya, z_ahead], [x_step + 0.04, be[0, 1], z_behind],
                [x_step + 0.08, be[0, 1], z_behind]]
    pre_belt = np.array([[x, be[0, 1], z_behind + (be[0, 2] - z_behind) * (x - x_step) / (be[0, 0] - x_step)]
                         for x in np.linspace(x_step + 0.5, be[0, 0] - 0.3, 6)])
    cpil = np.array([be[-1] + (ls[0] - be[-1]) * f for f in np.linspace(0.1, 0.9, 6)])
    ramp = np.array([bs[-1] + (np.array(step_pts[0]) - bs[-1]) * f for f in np.linspace(0.25, 0.75, 3)])
    edge = np.vstack([bs[::6], ramp, step_pts, pre_belt, be[::6], cpil, ls[::6]])
    crown = np.vstack([ev('crown_bonnet', 120), ev('crown_glass', 200), ev('crown_deck', 120)])
    D2 = {'curves': dict(C)}
    D2['curves']['belt'] = {'cp': edge.tolist()}             # 'belt' keeps its crease role in section_at
    D2['curves']['crown_all'] = {'cp': crown.tolist()}
    dz.ZONES[:] = [(-80.0, 80.0, ['sill', 'rubbing_strip', 'shoulder', 'belt', 'dlo_top', 'crown_all'])]

    def section(x):
        P, used = dz.section_at(D2, x, 200)
        return P, {u[0]: np.array([x, -abs(u[1]), u[2]]) for u in used}

    # ---- band rows (ends): s -> xyz on a band (lo, hi) at height z(s)
    def zfun(name, default=None):
        sz = dz.bspline(C[name]['cp'], np.linspace(0, 1, 400)); o = np.argsort(sz[:, 0])
        return lambda s: np.interp(s, sz[o, 0], sz[o, 1])

    def band(lo, hi, s, z, from_end=False):
        cv = {'on': [lo, hi], 'from_end': from_end}; s = np.atleast_1d(s); z = np.broadcast_to(z, s.shape)
        return np.array([dz.band_point(cv, si, zi) for si, zi in zip(s, z)])

    zstrip_f, ztop_f = zfun('bumper_front_strip'), zfun('bumper_front_top')
    zstrip_r, ztop_r = zfun('bumper_rear_strip'), zfun('bumper_rear_top')
    hl = dz.evaluate(C['headlamp'], 600)                     # lamp outline on the nose band (3D)
    hl_sz = dz.bspline(C['headlamp']['cp'], np.linspace(0, 1, 600))

    def lamp_top_z(s, drop=0.0):
        top = hl_sz[hl_sz[:, 1] > 20.5]; o = np.argsort(top[:, 0])
        g = C['grille']['quad']; zt = ztop_f(np.asarray(s, float)) + 0.05
        zg = zt + (BONNET_Z - zt) * 2 / 3                    # over the grille: rows 5-8 evenly spaced (the grille is an inset loop)
        s0, s1 = top[o, 0].min(), top[o, 0].max()
        zl = np.interp(np.clip(s, s0, s1), top[o, 0], top[o, 1])
        w = np.clip((s - g[1]) / (s0 + 1.2 - g[1]), 0, 1); w = w * w * (3 - 2 * w)
        return zg - drop * (1 - w) + w * (zl - zg)

    def front_row(a, s):
        s = np.atleast_1d(np.asarray(s, float))
        if a == 1: return band('fb_plan_lo', 'fb_plan_hi', s, 8.0)
        if a == 2: return band('fb_plan_lo', 'fb_plan_hi', s, Z_A2F)
        if a == 3: return band('fb_plan_lo', 'fb_plan_hi', s, zstrip_f(s))
        if a == 4: return band('fb_plan_lo', 'fb_plan_hi', s, ztop_f(s))
        if a == 5: return band('nose_plan_lo', 'nose_plan_hi', s, ztop_f(s) + 0.05)
        if a == 6: return band('nose_plan_lo', 'nose_plan_hi', s, 0.5 * (ztop_f(s) + lamp_top_z(s)))
        if a == 7: return band('nose_plan_lo', 'nose_plan_hi', s, lamp_top_z(s))      # the lamp / grille top outline

    def rear_row(a, s):
        s = np.atleast_1d(np.asarray(s, float))
        if a == 1:
            P = band('rb_plan_lo', 'rb_plan_hi', s, 12.5); P[:, 2] = 9.5
            L = dz.plan_len('rb_plan_lo'); d = 2.8 - 1.8 * np.clip(s / L, 0, 1) ** 2
            P[:, 0] -= d * np.clip((P[:, 0] - 60.0) / 6.0, 0, 1); return P
        if a == 2: return band('rb_plan_lo', 'rb_plan_hi', s, Z_A2R)
        Lr = dz.plan_len('rb_plan_hi')
        if a == 3: return band('rb_plan_lo', 'rb_plan_hi', Lr - s, zstrip_r(Lr - s), True)
        if a == 4: return band('rb_plan_lo', 'rb_plan_hi', Lr - s, ztop_r(Lr - s), True)
        if a == 5: return band('tail_plan_lo', 'tail_plan_hi', s, ztop_r(Lr - s) + 0.35)
        if a == 6: return band('tail_plan_lo', 'tail_plan_hi', s, 23.4)
        if a == 7: return band('tail_plan_lo', 'tail_plan_hi', s, 28.2)

    def row_curve(fn, a):
        """Dense (s, xyz) of an end row from the centreline outwards, s re-zeroed where y = 0."""
        s = np.linspace(-20, 75, 1400); P = fn(a, s)
        i0 = int(np.argmin(np.abs(P[:, 1]) + 1e3 * (P[:, 1] > 0.05)))
        keep = np.arange(i0, len(s)); P = P[keep]; P[0, 1] = 0.0
        d = np.r_[1.0, np.linalg.norm(np.diff(P, axis=0), axis=1)]
        return P[d > 1e-6]

    def cross_x(P, x, front):
        """First point of an end row (centre outwards) where it reaches the station x on the side."""
        f = P[:, 0] - x; i = np.flatnonzero(np.sign(f[:-1]) != np.sign(f[1:]))
        i = i[0]; t = f[i] / (f[i] - f[i + 1]); return P[i] + t * (P[i + 1] - P[i]), i + t

    FR = {a: row_curve(front_row, a) for a in range(1, 8)}
    RR = {a: row_curve(rear_row, a) for a in range(1, 8)}
    # the y = 0 profiles: each end row is moved along its plan normal so its centre lies on the profile
    for rows, profs in ((FR, ('nose_bumper_y0', 'nose_upper_y0')), (RR, ('tail_bumper_y0', 'tail_upper_y0'))):
        for a, P in rows.items():
            pr = ev(profs[0] if a <= 4 else profs[1], 600); o = np.argsort(pr[:, 2])
            z0 = float(np.clip(P[0, 2], pr[:, 2].min(), pr[:, 2].max()))
            dx = np.interp(z0, pr[o, 2], pr[o, 0]) - P[0, 0]
            tg = np.gradient(P[:, :2], axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
            nrm = np.c_[tg[:, 1], -tg[:, 0]]            # plan normal; signed so it points away from the car (+-x at the centre)
            nrm *= np.sign(nrm[0, 0] * np.sign(P[0, 0]))
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
            w = 1.0 - np.clip(sl / PROF_TAPER, 0, 1) ** 2 * (3 - 2 * np.clip(sl / PROF_TAPER, 0, 1))
            P[:, :2] += (dx * np.sign(P[0, 0]) * w)[:, None] * nrm   # the profile holds at y 0, the band from PROF_TAPER out
            rows[a] = P

    # ---- arches: planar curves; the end columns carry the legs
    def arch_pts(name, xs):
        A = ev(name, 2000); top = A[A[:, 2] > A[:, 2].min() + 1.0]
        return A
    AFc, ARc = ev('arch_front', 3000), ev('arch_rear', 3000)

    def arch_at(A, t):
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
        return np.c_[[np.interp(np.asarray(t) * L[-1], L, A[:, i]) for i in range(3)]].T

    T_LEG = [0.0, 0.045, 0.09, 0.14]          # rows 1..4 on the end columns (fraction of arch length)

    def arch_cols(A, n):
        tt = np.linspace(T_LEG[-1], 1 - T_LEG[-1], n)
        return arch_at(A, tt)

    AF_top, AR_top = arch_cols(AFc, 9), arch_cols(ARc, 11)
    # columns (x of the station; arch columns carry their own row-4 point)
    cols = graded_cols(AF_top[:, 0], AR_top[:, 0], x_step)
    def col_x(c):
        k, v = c
        if k == 'archF': return float(AF_top[v, 0])
        if k == 'archR': return float(AR_top[v, 0])
        return float(v)

    # snap arch columns to the opening landmarks behind the rear arch top (C foot, rear screen base)
    XC = [col_x(c) for c in cols]

    def lerp_sec(P, a, b, fr):
        """Points on section polyline P (n,3) between arc positions of points a and b at fractions fr."""
        Q = P[:, 1:]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        ia = int(np.argmin(np.linalg.norm(Q - a[1:], axis=1))); ib = int(np.argmin(np.linalg.norm(Q - b[1:], axis=1)))
        out = []
        for f in fr:
            s = L[ia] + f * (L[ib] - L[ia]); out.append([P[0, 0], np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])])
        return np.array(out)

    TOP_F = [0.84, 0.67, 0.5, 0.33, 0.16]      # rows 9..13 between the edge and the crown, by half-breadth
    ROOF_F = [0.8, 0.58, 0.37, 0.18]          # rows 10..13 between dlo_top and the crown

    def top_rows(P, e, cz, fr):
        """Rows on the camber arc from rail point e to the crown at fractions fr of e's half-breadth."""
        Q = P[P[:, 1] >= e[1] - 1e-6]          # inboard of e
        Q = Q[np.argsort(Q[:, 1])]
        return np.array([[P[0, 0], e[1] * f, np.interp(e[1] * f, Q[:, 1], Q[:, 2])] for f in fr])

    side = []
    meta = []
    for ci, c in enumerate(cols):
        x = XC[ci]; R = [None] * NR
        P, rails = section(x)
        R[14] = rails['crown_all']; R[8] = rails['belt']; R[7] = rails['shoulder']
        if c[0] == 'ring': R[7] = cross_x((FR if x < 0 else RR)[7], x, x < 0)[0]
        cabin = 'dlo_top' in rails or (LAND['WB'] - 0.01 <= x <= LAND['RB'] + 0.01)
        if 'dlo_top' in rails:
            R[9] = rails['dlo_top']
            R[10:14] = list(top_rows(P, R[9], R[14][2], ROOF_F))
        elif cabin:
            mid = top_rows(P, R[8], R[14][2], [0.93] + ROOF_F)
            R[9:14] = list(mid)
        else:
            R[9:14] = list(top_rows(P, R[8], R[14][2], TOP_F))
        kind = c[0]
        if 'sill' in rails and 'rubbing_strip' in rails and kind == 'x':
            R[1] = rails['sill']; R[3] = rails['rubbing_strip']
            R[2] = lerp_sec(P, R[1], R[3], [0.5])[0]
            R[4], R[5], R[6] = lerp_sec(P, R[3], R[7], [0.3, 0.58, 0.82])
        elif kind in ('archF', 'archR'):
            A, top, Ac = (AF_top, AF_top, AFc) if kind == 'archF' else (AR_top, AR_top, ARc)
            i = c[1]; R[4] = top[i].copy(); R[4][1] = R[7][1] + 0.0 if False else R[4][1]
            n = len(top)
            if i in (0, n - 1):
                legs = arch_at(Ac, T_LEG if i == 0 else [1 - t for t in T_LEG])
                R[1], R[2], R[3] = legs[0], legs[1], legs[2]; R[4] = legs[3]
            # rows 5, 6 between the arch lip and the shoulder (straight in the station plane, then onto the section)
            for j, f in ((5, 0.42), (6, 0.74)):
                q = R[4] + f * (R[7] - R[4]); R[j] = q
        else:      # bumper zone ahead of the front arch / behind the rear arch: band rows crossing the station
            rows = FR if x < 0 else RR
            for a in range(1, 7):
                R[a] = cross_x(rows[a], x, x < 0)[0]
        # underside tuck: 2 mm inboard, 0.4 up
        if R[1] is None: R[1] = R[2] = R[3] = R[4] - [0, 0, 3]    # interior arch columns: rows 0-3 are not used
        R[0] = R[1] + np.array([0.0, 2.0, 0.4])
        if kind in ('archF', 'archR') and c[1] in (0, len(AF_top if kind == 'archF' else AR_top) - 1):
            zb = 8.0 if kind == 'archF' else 9.5
            R[0] = np.array([R[1][0], R[1][1], zb])
        side.append([np.asarray(p, float) for p in R]); meta.append(dict(kind=kind, x=x))

    # ---- the end rings' top rows become the bonnet front edge / boot lid rear edge
    def at_y(P, y):
        """First point of an end row (centre outwards) at half-breadth |y| (a shared y-plane station)."""
        yy = np.maximum.accumulate(-P[:, 1])
        if y >= yy[-1] - 1e-9: return P[-1].copy()
        return np.array([np.interp(y, yy, P[:, i]) for i in range(3)])

    def arc_at_y(P, y):
        yy = np.maximum.accumulate(-P[:, 1]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
        return float(np.interp(y, yy, L))

    def plan_normal(P, y):
        a, b = at_y(P, max(y - 0.2, 0.0)), at_y(P, y + 0.2); t = (b - a)[:2]; t /= np.linalg.norm(t) + 1e-12
        n = np.array([t[1], -t[0], 0.0]); return n * np.sign(n[0] * np.sign(P[0, 0]) + 1e-12)

    bf = ev('bonnet_front', 200)

    def bonnet_edge(y):
        """Bonnet front edge at half-breadth y: the lamp / grille top row (cap row 7) at the same y-plane station, plus
        the step across the bonnet shut: 0.45 behind / 0.29 above over the lamps; over the grille level at the design z
        (bonnet_front 20.22), set back by bonnet_front's own centre offset. One continuous function (no branch jump)."""
        y = abs(y); P7 = FR[7]; p7 = at_y(P7, y)
        nrm = plan_normal(P7, y)                                      # outward plan normal of row 7 at y
        b0 = bf[np.argmin(np.abs(bf[:, 1]))]; c7 = at_y(P7, 0.0)
        back_g = float(np.dot(c7[:2] - b0[:2], nrm[:2] * 0 + [np.sign(c7[0]), 0]))   # bonnet_front behind row 7 at y 0
        s7 = arc_at_y(P7, y); w = np.clip((s7 - GRILLE_S1) / (LAMP_S0 + 1.2 - GRILLE_S1), 0, 1); w = w * w * (3 - 2 * w)
        back = (1 - w) * max(back_g, 0.0) + w * 0.45
        q = p7 - back * nrm; q[2] = (1 - w) * BONNET_Z + w * (p7[2] + 0.29)
        q[1] = -y; return q

    lse = ls[-1]

    def lid_edge(y):
        y = abs(y); P7 = RR[7]; o = np.argsort(-P7[:, 1]); yy = -P7[o, 1]
        x7 = np.interp(y, yy, P7[o, 0]); f = y / abs(lse[1])
        xc = 71.32; x = x7 - 0.25 + (xc - (P7[0, 0] - 0.25)) * (1 - f) * 0 if False else x7 - 0.25 * f
        return np.array([min(x, 71.32), -y, 30.45 + (lse[2] - 30.45) * f ** 2])

    caps = {}
    for tag, ring_i, rows, edgef in (('f', 0, FR, bonnet_edge), ('r', len(cols) - 1, RR, lid_edge)):
        ring = side[ring_i]
        wing = ring[8] if tag == 'r' else np.array(bs[0])
        if tag == 'r':
            wing = np.array(lse)
        ring[8] = wing
        for k in range(1, NK):
            ring[8 + k] = edgef(abs(wing[1]) * CAP_F[k])
        ring[14][1] = 0.0
        G = [[None] * NK for _ in range(9)]
        for a in range(9):
            for k in range(NK):
                if a == 8: G[a][k] = ring[8 + k]; continue
                if k == 0: G[a][k] = ring[a]; continue
                if a == 0: continue
                P = rows[a]
                if tag == 'f':                  # B1: every row at the same y-plane station (one physical half-breadth)
                    G[a][k] = at_y(P, abs(wing[1]) * CAP_F[k]); continue
                p_ring, i_r = cross_x(P, ring[a][0], tag == 'f')
                L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
                Lr = np.interp(i_r, np.arange(len(L)), L); s = CAP_F[k] * Lr
                G[a][k] = np.array([np.interp(s, L, P[:, i]) for i in range(3)])
        for k in range(1, NK):          # tuck under the bottom row
            q = G[1][k].copy(); inward = np.array([1.0 if tag == 'f' else -1.0, 0.0, 0.0])
            G[0][k] = q + 2.0 * inward + np.array([0, 0, TUCK_DZ])
        for a in range(9):
            G[a][NK - 1] = np.array(G[a][NK - 1]); G[a][NK - 1][1] = 0.0
        caps[tag] = G

    # ---- vertex table, faces, creases, holes
    verts, idx = [], {}

    def add(key, p):
        idx[key] = len(verts); verts.append([float(v) for v in p])
    NC = len(cols)
    for i in range(NC):
        side[i][14][1] = 0.0
        for j in range(NR): add(('m', i, j), side[i][j])
    for tag, ring in (('f', 0), ('r', NC - 1)):
        for a in range(9):
            for k in range(NK):
                if a == 8: idx[(tag, a, k)] = idx[('m', ring, 8 + k)]
                elif k == 0: idx[(tag, a, k)] = idx[('m', ring, a)]
                else: add((tag, a, k), caps[tag][a][k])
    I = {n: min(range(NC), key=lambda i: abs(XC[i] - v)) for n, v in LAND.items()}
    iAF0 = cols.index(('archF', 0)); iAF1 = cols.index(('archF', len(AF_top) - 1))
    iAR0 = cols.index(('archR', 0)); iAR1 = cols.index(('archR', len(AR_top) - 1))

    def hole(i, j):
        if (iAF0 <= i < iAF1 or iAR0 <= i < iAR1) and j <= 3: return 'arch'
        if j == 8 and (I['AF'] <= i < I['B1'] or I['B2'] <= i < I['CF']): return 'dlo'
        if 10 <= j <= 13 and (I['WB'] <= i < I['WT'] or I['RT'] <= i < I['RB']): return 'screen'
        return None
    faces, holes = [], []
    for i in range(NC - 1):
        for j in range(NR - 1):
            q = [idx[('m', i, j)], idx[('m', i + 1, j)], idx[('m', i + 1, j + 1)], idx[('m', i, j + 1)]]
            (holes if hole(i, j) else faces).append(q)
    for tag, flip in (('f', True), ('r', False)):
        for a in range(8):
            for k in range(NK - 1):
                q = [idx[(tag, a, k)], idx[(tag, a + 1, k)], idx[(tag, a + 1, k + 1)], idx[(tag, a, k + 1)]]
                faces.append(q[::-1] if flip else q)
    creases = []
    shelf_x = (ev('nose_plan_lo')[:, 0].max(), ev('tail_plan_lo')[:, 0].min())

    def cr(ka, kb, w=1.0): creases.append([idx[ka], idx[kb], w])
    for i in range(NC - 1):
        x0, x1 = XC[i], XC[i + 1]
        if not (x0 >= be[-1, 0] - 0.01 and x1 <= ls[0, 0] + 0.01):          # bonnet shut / belt / lid shut; none in
            cr(('m', i, 8), ('m', i + 1, 8))                                # the C-pillar gap (no designed line there)
        if LAND['AF'] - 0.1 <= x0 and x1 <= LAND['CF'] + 0.1: cr(('m', i, 9), ('m', i + 1, 9))   # dlo_top
        if not (iAF0 <= i < iAF1 or iAR0 <= i < iAR1):
            bump = i < iAF0 or i >= iAR1
            cr(('m', i, 1), ('m', i + 1, 1))                                # sill / bumper bottom
            cr(('m', i, 3), ('m', i + 1, 3), 0.0 if bump else 1.0)         # rubbing strip line (strip inset carries it)
            if bump:
                cr(('m', i, 4), ('m', i + 1, 4))                            # bumper top (step curve)
                if x1 <= shelf_x[0] + 0.01 or x0 >= shelf_x[1] - 0.01:      # shelf back only where a band bottom
                    cr(('m', i, 5), ('m', i + 1, 5))                        # (nose/tail_plan_lo) declares it
    for tag in 'fr':
        for k in range(NK - 1):
            for a, w in ((1, 1.0), (4, 1.0), (5, 1.0), (7, 0.0), (8, 1.0)):
                if w > 0: cr((tag, a, k), (tag, a, k + 1), w)
    # A-pillar step: the vertical edge pair at the shut is sharp (columns WB and the one behind it)
    iS = I['WB']
    for j in range(1, 8):
        pass
    # columns where the along-x smoothing term is dropped: the A step (WB and the column behind it) and the shut lines
    def near_col(x): return int(np.argmin(np.abs(np.array(XC) - x)))
    shut_cols = dict(A_step=[I['WB'], cols.index(('x', x_step + 0.55))])
    for nm in ('shut_B', 'shut_C'):
        P_ = ev(nm, 400); shut_cols[nm] = [near_col(float(P_[np.argmax(P_[:, 2]), 0]))]
    # check samples: every designed curve that lies on the skin
    samples = {}
    for name, cv in C.items():
        typ = cv.get('type')
        if typ in ('section',): continue
        P = dz.evaluate(cv, 600)
        samples[name] = dict(type=typ, pts=P.tolist())
    # band grids (s, z) -> xyz for the lens / grille / plate insets, and their outlines in (s, z) and 3D
    def band_grid(lo, hi, z0, z1):
        cv = {'on': [lo, hi]}; ss = np.arange(-2.0, 45.0, 0.05); zs = np.arange(z0, z1, 0.05)
        zl, zh = C[lo]['cp'][0][2], C[hi]['cp'][0][2]; Lo, Hi = dz.on_plan(lo, ss, cv), dz.on_plan(hi, ss, cv)
        G = np.array([np.c_[(Lo * (1 - (z - zl) / (zh - zl)) + Hi * (z - zl) / (zh - zl))[:, :2], np.full(len(ss), z)] for z in zs])
        return dict(s=ss.tolist(), z=zs.tolist(), xyz=G.reshape(-1, 3).round(4).tolist())
    bands = dict(nose=band_grid('nose_plan_lo', 'nose_plan_hi', 16.0, 23.0), tail=band_grid('tail_plan_lo', 'tail_plan_hi', 18.0, 28.5))
    insets = {}
    for name, bk in (('headlamp', 'nose'), ('grille', 'nose'), ('tail_lamp', 'tail'), ('plate_rear', 'tail')):
        cv = C[name]; t = np.linspace(0, 1, 1200); sz = dz.bspline(cv['cp'], t); P = dz.evaluate(cv, 1200)
        insets[name] = dict(band=bk, half=bool(cv.get('half')), sz=sz.tolist(), xyz=P.tolist())
    # projected traces for the carried rows (camera, trace polyline) are judged in the Blender half via lines/
    T = dict(verts=verts, faces=faces, holes=holes, creases=creases, NC=NC, NR=NR, XC=XC,
             cols=[list(map(str, c)) for c in cols], I=I, arch=dict(F=[iAF0, iAF1], R=[iAR0, iAR1]),
             x_step=x_step, samples=samples, fit=fit, shut_cols=shut_cols, bands=bands, insets=insets, fixed=D['fixed'],
             arch_curves=dict(F=AFc[::10].tolist(), R=ARc[::10].tolist()),
             idx_side=[[idx[('m', i, j)] for j in range(NR)] for i in range(NC)],
             idx_cap={t: [[idx[(t, a, k)] for k in range(NK)] for a in range(9)] for t in 'fr'})
    with open(out, 'w') as f: json.dump(T, f)
    print('targets', len(verts), 'faces', len(faces), 'holes', len(holes), 'creases', len(creases), 'cols', NC)



# ====================================================================== part 2: the Blender build
def _log_to(path):
    import time
    t0 = time.time(); f = open(path, 'a')

    def log(*a):
        line = '%7.1fs ' % (time.time() - t0) + ' '.join(str(x) for x in a); print(line, flush=True); f.write(line + '\n'); f.flush()
    return log


def mesh_arrays(me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    assert (lt == 4).all(), 'quads only'
    return co.reshape(-1, 3), lv.reshape(-1, 4)


def mesh_from_arrays(name, co, fv):
    import bpy
    me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', np.asarray(co, np.float32).ravel())
    me.loops.add(fv.size); me.loops.foreach_set('vertex_index', np.asarray(fv, np.int32).ravel())
    me.polygons.add(len(fv)); me.polygons.foreach_set('loop_start', np.arange(0, fv.size, 4, dtype=np.int32))
    me.update(calc_edges=True); return me


def vertex_normals(co, fv):
    fn = np.cross(co[fv[:, 2]] - co[fv[:, 0]], co[fv[:, 3]] - co[fv[:, 1]])
    vn = np.zeros_like(co)
    for k in range(4):
        for a in range(3): vn[:, a] += np.bincount(fv[:, k], fn[:, a], len(co))
    return vn / (np.linalg.norm(vn, axis=1)[:, None] + 1e-20)


def orient_faces(F, log):
    """Consistent winding over the half cage (breadth-first: neighbours cross a shared edge in opposite directions)."""
    from collections import deque, defaultdict
    F = [list(f) for f in F]; E = defaultdict(list)
    for i, f in enumerate(F):
        for k in range(len(f)): E[frozenset((f[k], f[(k + 1) % len(f)]))].append(i)
    seen = [False] * len(F); flips = 0
    for s0 in range(len(F)):
        if seen[s0]: continue
        seen[s0] = True; q = deque([s0])
        while q:
            i = q.popleft(); f = F[i]
            for k in range(len(f)):
                a, b = f[k], f[(k + 1) % len(f)]
                for j in E[frozenset((a, b))]:
                    if j == i or seen[j]: continue
                    g = F[j]; m = len(g); same = any(g[t] == a and g[(t + 1) % m] == b for t in range(m))
                    if same: F[j] = g[::-1]; flips += 1
                    seen[j] = True; q.append(j)
    log('orient: flipped', flips, 'half-cage faces for consistent winding'); return F


def build_cage(T, log):
    """Half cage (hole faces dropped) -> full mirrored cage mesh with edge creases; returns obj and solve data."""
    import bpy
    V = np.array(T['verts']); used = sorted({i for f in T['faces'] for i in f}); rm = {o: n for n, o in enumerate(used)}
    H = V[used]; Fh = orient_faces([[rm[i] for i in f] for f in T['faces']], log)
    cen = np.abs(H[:, 1]) < 1e-6; n = len(H); mir = np.arange(n); mir[~cen] = n + np.arange(int((~cen).sum()))
    full = lambda Hp: np.r_[Hp, Hp[~cen] * [1, -1, 1]]
    F = np.array(Fh + [[int(mir[i]) for i in f[::-1]] for f in Fh], np.int32)
    co = full(H)
    fn = np.cross(co[F[:, 2]] - co[F[:, 0]], co[F[:, 3]] - co[F[:, 1]]); c = co[F].mean(1)
    if (np.sign((fn * (c - np.c_[c[:, 0], np.zeros(len(c)), np.full(len(c), 18.0)])).sum(1))).sum() < 0:
        F = F[:, ::-1].copy(); log('cage faces flipped to point outward')
    me = mesh_from_arrays('cage', co, F)
    ek = {tuple(sorted(e.vertices)): e.index for e in me.edges}; cw = np.zeros(len(me.edges)); miss = 0
    for a, b, w in T['creases']:
        if a in rm and b in rm:
            for p, q in ((rm[a], rm[b]), (mir[rm[a]], mir[rm[b]])):
                k = ek.get(tuple(sorted((int(p), int(q)))))
                if k is None: miss += 1
                else: cw[k] = max(cw[k], w)
    at = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); at.data.foreach_set('value', cw)
    ob = bpy.data.objects.new('cage', me); bpy.context.scene.collection.objects.link(ob)
    log('cage', len(co), 'verts', len(F), 'faces', int((cw > 0).sum()), 'crease edges', miss, 'crease misses')
    return ob, H, cen, full


def limit_stencils(ob, level, log):
    """The Catmull-Clark limit points at `level` are a fixed linear map of the cage: S (n_limit x n_cage). Cage vertices
    more than 4 face-steps apart share no limit point, so one evaluation per colour gives every stencil: x = 1 on the
    colour's vertices, y = their index + 1 (the owner of each limit point is y / x - 1)."""
    import bpy
    from collections import deque
    ss = ob.modifiers['ss']; me = ob.data; n = len(me.vertices); co_save = np.empty(n * 3); me.vertices.foreach_get('co', co_save)
    nb = [set() for _ in range(n)]
    for p in me.polygons:
        vs = list(p.vertices)
        for a in vs: nb[a].update(vs)
    color = np.full(n, -1)
    for v in range(n):
        B, fr = {v}, {v}
        for _ in range(4): fr = set().union(*(nb[u] for u in fr)) - B; B |= fr
        used = {int(color[u]) for u in B if color[u] >= 0}; c = 0
        while c in used: c += 1
        color[v] = c
    ss.levels = ss.render_levels = level
    rows, cols, vals = [], [], []; bad = 0
    for c in range(int(color.max()) + 1):
        sel = color == c; X = np.zeros((n, 3)); X[sel, 0] = 1.0; X[sel, 1] = np.flatnonzero(sel) + 1
        me.vertices.foreach_set('co', X.ravel()); me.update()
        dg = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(dg).to_mesh()
        L = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', L); ob.evaluated_get(dg).to_mesh_clear(); L = L.reshape(-1, 3)
        nz = np.abs(L[:, 0]) > 1e-7; j = np.rint(L[nz, 1] / L[nz, 0]).astype(int) - 1
        ok = (j >= 0) & (j < n); ok[ok] &= color[j[ok]] == c; bad += int((~ok).sum())
        rows.append(np.flatnonzero(nz)[ok]); cols.append(j[ok]); vals.append(L[nz, 0][ok])
    me.vertices.foreach_set('co', co_save); me.update()
    dg = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(dg).to_mesh(); Lc, fv = mesh_arrays(m); ob.evaluated_get(dg).to_mesh_clear()
    ss.levels = ss.render_levels = 1
    r, cc, vv = np.concatenate(rows), np.concatenate(cols), np.concatenate(vals); C0 = co_save.reshape(-1, 3)
    pred = np.zeros_like(Lc)
    for k in range(3): np.add.at(pred[:, k], r, vv * C0[cc, k])
    rs = np.bincount(r, vv, len(Lc))
    log(f'stencils level {level}: {int(color.max()) + 1} colours, {len(vv)} entries for {len(Lc)} limit points, undecoded {bad};'
        f' row sums {rs.min():.6f}..{rs.max():.6f}; S @ cage vs Blender limit max {np.abs(pred - Lc).max():.2e} mm')
    return r, cc, vv, Lc, fv


def fit_cage(ob, H, cen, full, T, lam, work, log, level=3):
    """Build 3 (ruling B): regularised least-squares fit of the cage to the design curves only. The limit stencils come
    from Blender; the solve (scipy lsqr) runs in python3 (`body.py fit`)."""
    import bpy
    ss = ob.modifiers.new('ss', 'SUBSURF'); ss.levels = ss.render_levels = 1; ss.quality = 3; ss.use_limit_surface = True
    ss.boundary_smooth = 'PRESERVE_CORNERS'; ss.use_creases = True; ss.use_custom_normals = False
    r, c, v, Lc, fvL = limit_stencils(ob, level, log)
    me = ob.data; ev_ = np.array([e.vertices[:] for e in me.edges]); cw = np.empty(len(me.edges)); me.attributes['crease_edge'].data.foreach_get('value', cw)
    Fc = np.array([p.vertices[:] for p in me.polygons]); n = len(H)
    used = sorted({i for f in T['faces'] for i in f}); rm = np.full(len(T['verts']), -1); rm[used] = np.arange(len(used))
    skipv = np.array(sorted({int(rm[T['idx_side'][i][j]]) for k_, cs in T['shut_cols'].items() for i in cs
                             for j in (range(5, NR) if k_ == 'A_step' else range(1, 9)) if rm[T['idx_side'][i][j]] >= 0}), int)
    tuck = [(int(rm[T['idx_side'][i][0]]), int(rm[T['idx_side'][i][1]])) for i in range(T['NC'])]
    tuck += [(int(rm[T['idx_cap'][t][0][k]]), int(rm[T['idx_cap'][t][1][k]])) for t in 'fr' for k in range(NK)]
    tuck = np.array([p for p in tuck if min(p) >= 0], int)
    npz = os.path.join(work, 'fit_in.npz'); outp = os.path.join(work, f'fit_out_{lam:g}.npz')
    np.savez(npz, r=r, c=c, v=v, Lc=Lc, fvL=fvL, co=full(H), n=n, cen=cen, edges=ev_, cw=cw, faces=Fc, skipv=skipv, tuck=tuck)
    t0 = time.time()
    res = subprocess.run(['/usr/bin/python3', os.path.abspath(__file__), 'fit', npz, os.path.join(work, 'targets.json'), repr(lam), outp],
                         capture_output=True, text=True)
    for ln in (res.stdout + res.stderr).splitlines(): log('fit|', ln)
    if res.returncode: raise RuntimeError('fit failed')
    Hn = np.load(outp)['H']; me.vertices.foreach_set('co', full(Hn).ravel()); me.update()
    log(f'fit_cage lambda {lam:g}: {time.time() - t0:.1f} s, cage moved max {np.abs(Hn - H).max():.3f} mm')
    return dict(json.load(open(outp.replace('.npz', '.json'))))


def dense_skin(ob, level, log):
    import bpy
    ss = ob.modifiers['ss']; ss.levels = ss.render_levels = level
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m = ev.to_mesh()
    co, fv = mesh_arrays(m); ev.to_mesh_clear(); ss.levels = ss.render_levels = 1
    e = np.linalg.norm(co[fv[:, 1]] - co[fv[:, 0]], axis=1); e2 = np.linalg.norm(co[fv[:, 3]] - co[fv[:, 0]], axis=1)
    log(f'dense level {level}: {len(co)} verts {len(fv)} quads, edge p50 {np.median(np.r_[e, e2]):.3f} p90 {np.quantile(np.r_[e, e2], .9):.3f} max {max(e.max(), e2.max()):.3f} mm')
    return co, fv


def ramp(d, half, r=0.04):
    return np.clip((half + r - d) / (2 * r), 0.0, 1.0)


def resample3(P, step):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, d[-1], 1 + max(1, int(np.ceil(d[-1] / step))))
    return np.c_[[np.interp(s, d, P[:, k]) for k in range(3)]].T


class Skin:
    """Dense skin queries in the folded (left, y <= 0) frame."""
    def __init__(self, co, fv):
        from mathutils.bvhtree import BVHTree
        from mathutils.kdtree import KDTree
        self.co, self.fv = co, fv; self.bvh = BVHTree.FromPolygons(co.tolist(), fv.tolist(), all_triangles=False)
        Qf = co.copy(); Qf[:, 1] = -np.abs(Qf[:, 1]); self.Qf = Qf
        self.kd = KDTree(len(co))
        for i, p in enumerate(Qf): self.kd.insert(p, i)
        self.kd.balance()

    def near(self, P):
        out = np.empty((len(P), 3)); nr = np.empty((len(P), 3)); dist = np.empty(len(P))
        for i, p in enumerate(P):
            h = self.bvh.find_nearest(p)
            out[i], nr[i], dist[i] = h[0], h[1], h[3]
        return out, nr, dist

    def ray_y(self, P):
        from mathutils import Vector
        out = []
        for p in P:
            h = self.bvh.ray_cast(Vector((p[0], -60.0, p[2])), Vector((0, 1, 0)))
            if h[0] is not None: out.append(h[0][:])
        return np.array(out)

    def candidates(self, P, r):
        S = set()
        for p in resample3(P, 0.1):
            for (_, i, _) in self.kd.find_range(p, r): S.add(i)
        return np.fromiter(S, int, len(S))

    def dist_to(self, idx, P):
        from mathutils.kdtree import KDTree
        D = resample3(P, 0.01); kd = KDTree(len(D))
        for i, p in enumerate(D): kd.insert(p, i)
        kd.balance(); return np.array([kd.find(self.Qf[i])[2] for i in idx])


def band_coords(T, key, Qf, idx):
    from mathutils.kdtree import KDTree
    B = T['bands'][key]; G = np.array(B['xyz']); ns = len(B['s']); kd = KDTree(len(G))
    for i, p in enumerate(G): kd.insert(p, i)
    kd.balance(); s = np.array(B['s']); out = np.empty((len(idx), 2))
    for k, i in enumerate(idx):
        j = kd.find(Qf[i])[1]; out[k] = s[j % ns], Qf[i, 2]
    return out


def inside_poly(P, poly):
    x, y = P[:, 0], P[:, 1]; ins = np.zeros(len(P), bool); xp, yp = poly[:, 0], poly[:, 1]; xq, yq = np.roll(xp, 1), np.roll(yp, 1)
    for a, b, c, d in zip(xp, yp, xq, yq):
        m = ((b > y) != (d > y)); ins ^= m & (x < (c - a) * (y - b) / (d - b + 1e-30) + a)
    return ins


def sd_poly(P, poly):
    """Signed distance (negative inside) from 2-D points to a closed polygon."""
    A = poly; B = np.roll(poly, -1, 0); d = np.full(len(P), np.inf)
    for a, b in zip(A, B):
        e = b - a; t = np.clip(((P - a) @ e) / max(e @ e, 1e-30), 0, 1); d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * e), axis=1))
    return np.where(inside_poly(P, poly), -d, d)


def band_frame(T, key):
    """Band grid points (folded frame) and unit outward normals from the grid's s / z tangents."""
    B = T['bands'][key]; ns, nz = len(B['s']), len(B['z']); G = np.array(B['xyz']).reshape(nz, ns, 3)
    dS = np.gradient(G, axis=1); dZ = np.gradient(G, axis=0); n = np.cross(dS, dZ)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    return G.reshape(-1, 3), n.reshape(-1, 3), np.array(B['s']), ns


def conform_inset(T, sk, name, depth, lab, h, E, disp, nrm, fover, proj, sdv):
    """B1b: the designed outline becomes an edge loop. Vertices within h/2 of the outline (band s, z) and the nearer
    end of every edge still crossing it snap onto the 3-D outline; vertices inside sink by depth along the analytic
    band normal (one rim row: outline at 0, first inside row at -depth); faces whose vertices are all on / inside
    the outline take the inset material."""
    from mathutils.kdtree import KDTree
    co, Qf = sk.co, sk.Qf; I = T['insets'][name]; P3 = np.array(I['xyz']); sz = np.array(I['sz'])
    if I['half']: sz = np.r_[sz, (sz * [-1, 1])[::-1]]
    G, Gn, s_, ns = band_frame(T, I['band']); kd = KDTree(len(G))
    for k, p in enumerate(G): kd.insert(p, k)
    kd.balance()
    idx = sk.candidates(P3, 6.0); F = [kd.find(Qf[i]) for i in idx]; gd = np.array([f[2] for f in F])
    idx = idx[gd < BAND_TOL]; gj = np.array([f[1] for f, g in zip(F, gd) if g < BAND_TOL]); bc = np.c_[s_[gj % ns], Qf[idx, 2]]
    sd = sd_poly(bc, sz); sdf = np.full(len(co), np.inf); sdf[idx] = sd
    snap = np.zeros(len(co), bool); snap[idx[np.abs(sd) < 0.5 * h]] = True
    e = E[np.isfinite(sdf[E[:, 0]]) & np.isfinite(sdf[E[:, 1]])]
    cr = (np.sign(sdf[e[:, 0]]) != np.sign(sdf[e[:, 1]])) & ~snap[e[:, 0]] & ~snap[e[:, 1]]
    ce = e[cr]; pick = np.where(np.abs(sdf[ce[:, 0]]) <= np.abs(sdf[ce[:, 1]]), ce[:, 0], ce[:, 1]); snap[pick] = True
    P3s, _, _ = sk.near(P3); proj[name] = P3s
    if I['half']: P3s = np.vstack([P3s, (P3s * [1, -1, 1])[::-1]])
    D = resample3(P3s, 0.01); kd2 = KDTree(len(D))
    for k, p in enumerate(D): kd2.insert(p, k)
    el = np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1); emin = np.full(len(co), np.inf)
    np.minimum.at(emin, E[:, 0], el); np.minimum.at(emin, E[:, 1], el)
    kd2.balance(); sv = np.flatnonzero(snap); mv = []; far = []; WHY = []; EK = SNAP_EK.get(name, 0.45)
    for i in sv:
        t = np.array(kd2.find(Qf[i])[0]); m = np.linalg.norm(t - Qf[i])
        if m > min(0.75 * h, EK * emin[i]): far.append(i); WHY.append((m > 0.75 * h, m > EK * emin[i])); continue  # off-band, past the outline's end or a packed crease
        mv.append(m); t[1] *= -1 if co[i, 1] > 0 else 1
        if abs(co[i, 1]) < 1e-6: t[1] = 0.0 if abs(t[1]) < 0.5 * h else t[1]
        co[i] = t
    sv = np.setdiff1d(sv, far); sdf[sv] = 0.0
    inn = np.flatnonzero(sdf < 0); gmap = dict(zip(idx, gj)); n = Gn[[gmap[i] for i in inn]]
    vnr = vertex_normals(co, sk.fv)[inn]; n *= np.sign((n * vnr).sum(1).mean())
    n[:, 1] *= np.where(co[inn, 1] > 0, -1, 1); nrm[inn] = n; disp[inn] = np.minimum(disp[inn], -depth)
    fs = sdf[sk.fv]; fin = (fs <= 0).all(1) & (fs < 0).any(1); fover[fin] = lab
    sdv[name] = sdf
    return dict(n_in=int(len(inn)), n_snap=int(len(sv)), snap_move_p90=round(float(np.quantile(mv, .9)), 3) if mv else 0,
                faces=int(fin.sum()), depth=depth, snap_refused=len(far), refused_by=dict(h=int(sum(a for a, b in WHY)), emin=int(sum(b for a, b in WHY))))


def conform_strip(sk, P0, name, h, E, disp, label, fover, proj):
    """B1 for strips: both strip edges (STRIP_W/2 either side of the projected design curve) become edge loops -
    vertices within h/2 of an edge and the nearer end of each edge still crossing it snap onto it; vertices inside
    stand STRIP_H proud (one rim row); faces with all vertices on / inside take strip material."""
    from mathutils.kdtree import KDTree
    from mathutils import Vector
    co, Qf = sk.co, sk.Qf; P, _, d = sk.near(P0); proj[name] = P
    idx = sk.candidates(P, STRIP_W / 2 + 0.4); dd = sk.dist_to(idx, P); sdf = np.full(len(co), np.inf); sdf[idx] = dd - STRIP_W / 2
    snap = np.zeros(len(co), bool); snap[idx[np.abs(sdf[idx]) < 0.5 * h]] = True
    e = E[np.isfinite(sdf[E[:, 0]]) & np.isfinite(sdf[E[:, 1]])]
    cr = (np.sign(sdf[e[:, 0]]) != np.sign(sdf[e[:, 1]])) & ~snap[e[:, 0]] & ~snap[e[:, 1]]
    ce = e[cr]; snap[np.where(np.abs(sdf[ce[:, 0]]) <= np.abs(sdf[ce[:, 1]]), ce[:, 0], ce[:, 1])] = True
    D = resample3(P, 0.01); kd = KDTree(len(D))
    for k, p in enumerate(D): kd.insert(p, k)
    kd.balance()
    el = np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1); emin = np.full(len(co), np.inf)
    np.minimum.at(emin, E[:, 0], el); np.minimum.at(emin, E[:, 1], el)
    sv = np.flatnonzero(snap); mv = []; far = []
    for i in sv:
        c = np.array(kd.find(Qf[i])[0]); v = Qf[i] - c; r = np.linalg.norm(v)
        if r < 1e-6: far.append(i); continue
        t = np.array(sk.bvh.find_nearest(Vector(c + v / r * STRIP_W / 2))[0])
        m = np.linalg.norm(t - Qf[i])
        if m > min(0.75 * h, 0.45 * emin[i]): far.append(i); continue
        mv.append(m); t[1] *= -1 if co[i, 1] > 0 else 1; co[i] = t
    sv = np.setdiff1d(sv, far); sdf[sv] = 0.0
    inn = np.flatnonzero(sdf < 0); disp[inn] = np.maximum(disp[inn], STRIP_H); label[inn] = 2
    fs = sdf[sk.fv]; fin = (fs <= 0).all(1) & (fs < 0).any(1); fover[fin] = 2
    return dict(n_in=int(len(inn)), n_snap=int(len(sv)), snap_refused=len(far), faces=int(fin.sum()),
                snap_move_p90=round(float(np.quantile(mv, .9)), 3) if mv else 0, skin_to_curve_p90=round(float(np.quantile(d, .9)), 3))


def insets(T, sk, log):
    """Normal displacement on the dense skin: strips proud, lenses / grille / plate sunk, shuts grooved."""
    co, Qf = sk.co, sk.Qf; disp = np.zeros(len(co)); label = np.zeros(len(co), np.int8); S = T['samples']; info = {}
    proj = {}
    nrm = np.full((len(co), 3), np.nan); fover = np.full(len(sk.fv), -1, np.int16); E = edge_table(sk.fv)[0]
    h = float(np.median(np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1))); sdv = {}
    for name in ('rubbing_strip', 'bumper_front_strip', 'bumper_rear_strip'):
        info[name] = conform_strip(sk, np.array(S[name]['pts']), name, h, E, disp, label, fover, proj)
    for name, depth, lab in (('headlamp', LENS_D, 3), ('tail_lamp', LENS_D, 4), ('grille', GRILLE_D, 1), ('plate_rear', PLATE_D, 1)):
        info[name] = conform_inset(T, sk, name, depth, lab, h, E, disp, nrm, fover, proj, sdv)
    shut_v = np.zeros(len(co), bool); rawn = vertex_normals(co, sk.fv)
    for name in ('shut_A', 'shut_B', 'shut_C', 'bonnet_shut', 'lid_shut', 'lid_rear_edge'):
        P0 = np.array(S[name]['pts'])
        P = sk.ray_y(P0) if name in ('shut_A', 'shut_B', 'shut_C') else sk.near(P0)[0]
        proj[name] = P; yoff = np.abs(P[:, 1] - P0[:len(P), 1]) if name in ('shut_A', 'shut_B', 'shut_C') else sk.near(P0)[2]
        idx = sk.candidates(P, SHUT_W / 2 + 0.2); dd = sk.dist_to(idx, P); g = ramp(dd, SHUT_W / 2)
        if name == 'bonnet_shut': g = np.where(sdv['headlamp'][idx] <= 0, 0.0, g)   # the groove ends on the lamp rim loop
        if name in ('shut_A', 'shut_B', 'shut_C'):                    # a door shut is cut in the side skin; where the skin
            wall = np.abs(rawn[idx, 0]) > 0.7; g = np.where(wall, 0.0, g)  # faces fore/aft (the A-step wall) the step is the break
            info.setdefault('_wall', {})[name] = int((wall & (dd < SHUT_W / 2)).sum())
        for e0, e1 in ((P[0], P[min(5, len(P) - 1)]), (P[-1], P[max(-6, -len(P))])):     # square ends: no round cap
            t0 = (e1 - e0) / max(np.linalg.norm(e1 - e0), 1e-9); g = np.where((sk.Qf[idx] - e0) @ t0 < 0, 0.0, g)
        disp[idx] = disp[idx] * (1 - g) - SHUT_D * g; label[idx[g > 0.5]] = 0; shut_v[idx[g > 0.5]] = True; info.setdefault('_core', {})[name] = idx[g > 0.99]
        nrm[idx[g > 0]] = rawn[idx[g > 0]] if SHUT_RAWN else np.nan     # a groove moves along the skin normal
        info[name] = dict(n=int((g > 0.5).sum()), design_to_skin_p90=round(float(np.quantile(yoff, .9)), 3), max=round(float(yoff.max()), 3))
    fover[shut_v[sk.fv].sum(1) >= 2] = -1                                # a groove through an inset stays paint
    core = info.pop('_core'); wl = info.pop('_wall', {}); log('insets', json.dumps(info)); log('DEVIATION shut groove not cut on fore/aft-facing step wall (verts):', wl); info['_core'] = core
    return disp, label, proj, info, nrm, fover




SHUT_NAMES = ('shut_A', 'shut_B', 'shut_C', 'bonnet_shut', 'lid_shut', 'lid_rear_edge')
CONSTRUCTION = ('fb_plan_hi', 'nose_plan_lo', 'nose_plan_hi', 'tail_plan_hi')   # band edges outside the band's visible span
FINAL_SKIN = ('rubbing_strip',)         # its design line is the strip face (+0.30 proud of the section)


def fidelity(T, bvh0, bvh1):
    """Check 1: every designed curve on the skin -> distance to the built surface (folded left). Insets/steps on the
    pre-inset skin; the proud rubbing strip on the final skin; shuts are projected guides (reported apart)."""
    out = {}; L = LAND
    for name, sm in T['samples'].items():
        if sm['type'] in ('section',): continue
        P = np.array(sm['pts']); P[:, 1] = -np.abs(P[:, 1]); x = P[:, 0]
        keep = np.abs(x) <= T['fixed']['L'] / 2 + 0.05                    # past the body ends there is no skin
        if name == 'crown_glass':                                          # the open windscreen and rear screen
            keep &= ~(((x > L['WB']) & (x < L['WT'])) | ((x > L['RT']) & (x < L['RB'])))
        P = P[keep]
        bv = bvh1 if name in FINAL_SKIN else bvh0
        d = np.array([bv.find_nearest(p)[3] for p in P])
        out[name] = dict(type=sm['type'], p90=round(float(np.quantile(d, .9)), 3), max=round(float(d.max()), 3),
                         guide=name in SHUT_NAMES or name in CONSTRUCTION, n=int(len(P)), dropped=int((~keep).sum()))
    return out


def fid_summary(F):
    g = {k: v for k, v in F.items() if not v['guide']}
    allp90 = max(v['p90'] for v in g.values()); worst = sorted(g.items(), key=lambda kv: -kv[1]['p90'])[:5]
    return allp90, max(v['max'] for v in g.values()), sum(v['p90'] <= 0.10 for v in g.values()), len(g), worst



# ---------------------------------------------------------------------- closed body, parts
def smooth_normals(co, fv, log, R=INNER_R):
    """Vertex normals diffused over about R mm (Jacobi averaging over edges)."""
    E, _, _, _ = edge_table(fv); n = vertex_normals(co, fv); h = float(np.median(np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1)))
    k = int((R / h) ** 2); deg = np.bincount(E.ravel(), minlength=len(co)) + 1.0
    for _ in range(k):
        s_ = n.copy()
        for c in range(3):
            s_[:, c] += np.bincount(E[:, 0], n[E[:, 1], c], len(co)) + np.bincount(E[:, 1], n[E[:, 0], c], len(co))
        n = s_ / deg[:, None]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    log('inner wall normals diffused over', R, 'mm:', k, 'iterations at edge', round(h, 3)); return n


def smooth_inner(P, fv, log, R=INNER_RP):
    """Laplacian smoothing of the inner wall over about R mm (hole edges pinned): removes its folds behind creases."""
    E, cnt, _, _ = edge_table(fv); bnd = np.zeros(len(P), bool); bnd[E[cnt == 1].ravel()] = True
    h = float(np.median(np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1))); k = int((R / h) ** 2)
    deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); P = P.copy()
    for _ in range(k):
        S = np.zeros_like(P)
        for c in range(3):
            S[:, c] = np.bincount(E[:, 0], P[E[:, 1], c], len(P)) + np.bincount(E[:, 1], P[E[:, 0], c], len(P))
        Q = 0.5 * P + 0.5 * S / deg[:, None]; Q[bnd] = P[bnd]; P = Q
    log('inner wall positions smoothed over', R, 'mm:', k, 'iterations'); return P


def push_inside(P, co1, fv, log, tmin=INNER_MIN):
    """Inner wall points nearer the outer skin than tmin[0] (or outside it, at tight convex corners) are moved to
    tmin[1] behind their nearest outer point."""
    from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons(co1.tolist(), fv.tolist(), all_triangles=False); P = P.copy(); moved = 0
    for i, p in enumerate(P):
        q, n, _, _ = bv.find_nearest(p)
        if q is None: continue
        q, n = np.array(q), np.array(n); s_ = float(np.dot(p - q, n))
        if s_ > -tmin[0]: P[i] = q - tmin[1] * n; moved += 1
    log('inner wall: moved', moved, 'points nearer than', tmin[0], 'to', tmin[1], 'mm inside the outer skin'); return P


def closed_body(co1, fv, fmat, log, co0=None):
    """Outer = the inset skin; inner wall = the smooth pre-inset skin offset 1.2 inward (so strips and grooves do
    not fold the inner wall); rims close the holes."""
    import bpy
    me = mesh_from_arrays('skin', co1 if co0 is None else co0, fv); me.polygons.foreach_set('material_index', fmat.astype(np.int32))
    ob = bpy.data.objects.new('skin_tmp', me); bpy.context.scene.collection.objects.link(ob)
    so = ob.modifiers.new('so', 'SOLIDIFY'); so.thickness = SHELL_T; so.offset = -1.0; so.use_even_offset = False
    so.use_rim = True; so.use_quality_normals = True
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    co, fv2 = mesh_arrays(me2); ref = co1 if co0 is None else co0
    assert np.allclose(co[:len(co1)], ref, atol=1e-4) and (fv2[:len(fv)] == fv).all(), 'solidify order'
    nv = len(co1); assert len(co) == 2 * nv, 'solidify vertex layout'
    co[:nv] = co1
    if co0 is not None:                     # inner wall along diffused normals: no fold behind creases tighter than 1.2
        co[nv:] = smooth_inner(co0 - SHELL_T * smooth_normals(co0, fv, log), fv, log)
    me2.vertices.foreach_set('co', co.astype(np.float32).ravel()); me2.update()
    mi = np.empty(len(fv2), np.int32); me2.polygons.foreach_get('material_index', mi); mi[len(fv):] = 1
    me2.polygons.foreach_set('material_index', mi); me2.polygons.foreach_set('use_smooth', np.ones(len(fv2), bool))
    body = bpy.data.objects.new('body', me2); bpy.context.scene.collection.objects.link(body)
    log('closed body', len(co), 'verts', len(fv2), 'faces (skin', len(fv), ')')
    from mathutils.bvhtree import BVHTree
    bo = BVHTree.FromPolygons(co1.tolist(), fv.tolist(), all_triangles=False)
    th = np.array([bo.find_nearest(p)[3] for p in co[nv:]]); k = int(np.argmin(th))
    log('wall thickness (inner point to outer skin) min', round(float(th.min()), 3), 'at', co[nv + k].round(2).tolist(),
        'p01', round(float(np.quantile(th, .01)), 3), 'p50', round(float(np.median(th)), 3))
    closed_body.thick = dict(min=round(float(th.min()), 3), p01=round(float(np.quantile(th, .01)), 3))
    return body, co, fv2


PARTS = ['tyre_F', 'tyre_R', 'rim_F', 'rim_R', 'disc_F', 'disc_R', 'wheel_back_F', 'wheel_back_R'] + \
        [f'nut_{a}{i}' for a in 'FR' for i in range(5)] + [f'nut_well_{a}{i}' for a in 'FR' for i in range(5)] + \
        ['mirror', 'mirror_glass', 'handle_front', 'handle_rear', 'exhaust', 'spoiler']
MATS = ['paint', 'trim_black', 'wheel_silver', 'lens', 'tail_red', 'brightwork', 'plate', 'grille_slat']


def append_37(names, mats):
    import bpy
    with bpy.data.libraries.load(R37_BLEND, link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]; dst.materials = [m for m in mats if m in src.materials]
        dst.worlds = [w for w in src.worlds if w == 'courtyard']
    out = {}
    for ob in dst.objects:
        bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in dst.objects:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
        new = bpy.data.objects.new(ob.name + '_p', me); bpy.context.scene.collection.objects.link(new)
        bpy.data.objects.remove(ob); new.name = new.name[:-2]; out[new.name] = new
    return out


def obj_co(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def set_co(ob, co):
    ob.data.vertices.foreach_set('co', np.asarray(co, np.float32).ravel()); ob.data.update()


def signed_dist(bvh, P):
    sd = np.empty(len(P)); nn = np.empty((len(P), 3))
    for i, p in enumerate(P):
        h = bvh.find_nearest(p); sd[i] = np.dot(np.subtract(p, h[0]), h[1]); nn[i] = h[1]
    return sd, nn


def slab_mesh(name, Top, Bot):
    """Closed solid between two (ny, nu, 3) grids."""
    import bpy
    ny, nu, _ = Top.shape; n = ny * nu; ix = np.arange(n).reshape(ny, nu)
    q = lambda a, b, c, d: np.stack([a.ravel(), b.ravel(), c.ravel(), d.ravel()], 1)
    F = [q(ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]), q(ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]) + n]
    ring = np.r_[ix[0, :], ix[1:, -1], ix[-1, -2::-1], ix[-2:0:-1, 0]]
    F.append(np.stack([ring, ring + n, np.roll(ring, -1) + n, np.roll(ring, -1)], 1))
    co = np.vstack([Top.reshape(-1, 3), Bot.reshape(-1, 3)]); F = np.vstack(F)
    me = mesh_from_arrays(name, co, F); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    nrm = vertex_normals(co, F); c = co.mean(0)
    if ((co - c) * nrm).sum() < 0: me.flip_normals()
    return ob


def make_spoiler(P, T, bvh, proj, log, H_SP=1.0, DEPTH=4.5, YH=19.0):
    """Low boot spoiler (count 1): a lip on the lid face just ahead of lid_rear_edge, rising to H_SP at its rear edge,
    flush with the lid at its front edge and ends; its base is the lid surface KEY below (a conforming socket)."""
    from mathutils import Vector
    import bpy
    old = P.pop('spoiler', None)
    if old: bpy.data.objects.remove(old)
    E = proj['lid_rear_edge']; o = np.argsort(np.abs(E[:, 1])); ey, ex = np.abs(E[o, 1]), E[o, 0]
    ys = np.linspace(-YH, YH, 77); us = np.linspace(0, 1, 9); Top = np.zeros((len(ys), len(us), 3)); Bot = Top.copy(); bad = 0
    for i, y in enumerate(ys):
        xe = np.interp(abs(y), ey, ex) - SHUT_W / 2 - 0.3; f = np.clip((YH - abs(y)) / 3.0, 0, 1); f = f * f * (3 - 2 * f)
        for j, u in enumerate(us):
            x = xe - DEPTH * (1 - u); h = bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
            if h[0] is None or h[1][2] <= 0: bad += 1; continue
            S, n = np.array(h[0]), np.array(h[1]); Top[i, j] = S + n * (H_SP * u ** 1.6 * f + 0.002); Bot[i, j] = S - n * KEY
    ob = slab_mesh('spoiler', Top, Bot); ob.data.materials.append(bpy.data.materials['paint']); P['spoiler'] = ob
    C = obj_co(ob); sd, _ = signed_dist(bvh, Bot.reshape(-1, 3))
    r = dict(built=True, misses=bad, sink=round(float(-sd.min()), 3), gap=round(float(max(0, sd.max())), 3),
             foot_sd_p10_p90=[round(float(np.quantile(sd, q)), 3) for q in (.1, .9)], height=H_SP, depth=DEPTH, half_span=YH)
    log('spoiler', r); return r


def place_parts(P, T, bvh, log, proj):
    """Wheels on the design arches (WB 87.29, tracks); trim keyed KEY mm into the skin along its fixing direction."""
    fx = T['fixed']; AF = np.array(T['arch_curves']['F']); AR = np.array(T['arch_curves']['R'])
    xm = 0.5 * ((AF[:, 0].min() + AF[:, 0].max()) / 2 + (AR[:, 0].min() + AR[:, 0].max()) / 2)
    axles = dict(F=(xm - fx['WB'] / 2, fx['track_front'] / 2), R=(xm + fx['WB'] / 2, fx['track_rear'] / 2))
    res = {}
    for a, (xa, ha) in axles.items():
        t = obj_co(P['tyre_' + a]); L = t[t[:, 1] < 0]
        c = np.array([(L[:, 0].min() + L[:, 0].max()) / 2, (L[:, 1].min() + L[:, 1].max()) / 2])
        dx, dy = xa - c[0], -ha - c[1]
        for n, ob in P.items():
            if n.endswith('_' + a) or n.startswith(('nut_' + a, 'nut_well_' + a)):
                co = obj_co(ob); co[:, 0] += dx; co[:, 1] += np.where(co[:, 1] < 0, dy, -dy); set_co(ob, co)
        t = obj_co(P['tyre_' + a]); L, R_ = t[t[:, 1] < 0], t[t[:, 1] > 0]
        res['axle_' + a] = dict(x=round(float((L[:, 0].min() + L[:, 0].max()) / 2), 3),
                                track=round(float((R_[:, 1].min() + R_[:, 1].max()) / 2 - (L[:, 1].min() + L[:, 1].max()) / 2), 3),
                                moved=[round(dx, 3), round(dy, 3)])
    keyed = {}
    from mathutils import Vector

    def hits(C, D):
        t = np.full(len(C), np.nan)
        for i, (p, dv) in enumerate(zip(C, D)):
            h = bvh.ray_cast(Vector(p - 15 * dv), Vector(dv), 40.0)
            if h[0] is not None and np.dot(h[1], dv) < 0: t[i] = h[3] - 15    # host faces the part (outside)
        return t
    for n, d, with_ in (('handle_front', (0, 1, 0), []), ('handle_rear', (0, 1, 0), []), ('mirror', (0, 1, 0), ['mirror_glass']),
                        ('exhaust', (0, 0, 1), [])):
        if n not in P: keyed[n] = 'missing'; continue
        co = obj_co(P[n]); d = np.array(d, float)
        D = np.tile(d, (len(co), 1)); D[:, 1] *= np.where(co[:, 1] > 0, -1, 1) if d[1] else 1
        along = (co * D).sum(1); side = co[:, 1] <= 0 if d[1] else np.ones(len(co), bool)
        foot = side & (along >= along[side].max() - 0.25)
        t0 = hits(co[foot], D[foot]); ok = ~np.isnan(t0)
        if not ok.any(): keyed[n] = 'no host under footprint'; log('part', n, 'no host'); continue
        tr = float(np.median(t0[ok])) + KEY                          # rigid move: footprint median onto the socket floor
        for m in [n] + with_:
            c2 = obj_co(P[m]); D2 = np.tile(d, (len(c2), 1)); D2[:, 1] *= np.where(c2[:, 1] > 0, -1, 1) if d[1] else 1
            set_co(P[m], c2 + tr * D2)
        co = obj_co(P[n]); along = (co * D).sum(1); amax = np.max(along[side]) if d[1] else along.max()
        # socket: the base (within 1 mm of the deepest point along d) conforms to the host, KEY below its surface
        w = np.clip((along - (amax - 1.2)) / 0.6, 0, 1)
        t = hits(co, D); t = np.where(np.isnan(t), 0, t); base = w > 0
        shift = np.zeros(len(co)); dd = t + KEY                        # move so the vertex lies KEY beyond the skin
        shift[base] = w[base] * dd[base]
        # keep the base's own relief: shift relative to the deepest vertex's own offset
        co2 = co + shift[:, None] * D
        for _ in range(4):                     # refine the socket floor by the nearest-surface distance
            b = np.flatnonzero(w >= 0.999)
            sd, nn = signed_dist(bvh, co2[b]); cosd = np.maximum(0.2, -(nn * D[b]).sum(1))
            co2[b] += ((sd + KEY) / cosd)[:, None] * D[b]
        set_co(P[n], co2)
        C = co2[side]; sd, _ = signed_dist(bvh, C); al = (C * D[side]).sum(1); ft = al >= al.max() - 0.25
        keyed[n] = dict(moved=round(tr, 3), sink=round(float(-sd.min()), 3), gap=round(float(max(0.0, sd[ft].max())), 3),
                        foot_sd_p10_p90=[round(float(np.quantile(sd[ft], q)), 3) for q in (.1, .9)])
    keyed['spoiler'] = make_spoiler(P, T, bvh, proj, log)
    res['keyed'] = keyed; log('parts', json.dumps(res)); return res


# ---------------------------------------------------------------------- checks 2, 4
def edge_table(fv):
    E = np.sort(np.stack([fv, np.roll(fv, -1, 1)], 2).reshape(-1, 2), 1)
    key = E[:, 0].astype(np.int64) * (1 << 31) + E[:, 1]; o = np.argsort(key, kind='stable'); ks = key[o]
    first = np.r_[True, ks[1:] != ks[:-1]]; gid = np.cumsum(first) - 1; cnt = np.bincount(gid)
    return E[o][first], cnt, gid, o


def open_edges(fv):
    E, cnt, _, _ = edge_table(fv); return int((cnt == 1).sum()), int((cnt > 2).sum())


def _seg_tri(P0, P1, A, B, C, tol=1e-9):
    """Vectorised segment-triangle hit (Moller-Trumbore). Returns (hit mask, hit points)."""
    d = P1 - P0; e1 = B - A; e2 = C - A; h = np.cross(d, e2); a = (e1 * h).sum(1)
    ok = np.abs(a) > 1e-12; f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0); s = P0 - A
    u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (d * q).sum(1); t = f * (e2 * q).sum(1)
    m = ok & (u >= -tol) & (v >= -tol) & (u + v <= 1 + tol) & (t >= -tol) & (t <= 1 + tol)
    return m, P0 + t[:, None] * d


def _pt_seg(H, A, B):
    d = B - A; t = np.clip(((H - A) * d).sum(1) / np.maximum((d * d).sum(1), 1e-30), 0, 1)
    return np.linalg.norm(H - (A + t[:, None] * d), axis=1)


def shared_cross(co, fv, a, b, eps=1e-4):
    """Face pairs that share 1-2 indices: count a crossing when their triangles meet away from the legal shared
    vertex / edge (segment-triangle hits farther than eps mm from the common element), or fold flat across a
    shared edge (dihedral > 175 deg)."""
    T = [(0, 1, 2), (0, 2, 3)]; out = np.zeros(len(a), bool)
    for ta in T:
        for tb in T:
            ia, ib = fv[a][:, ta], fv[b][:, tb]; com = ia[:, :, None] == ib[:, None, :]
            nshare = com.any(2).sum(1); Ta, Tb = co[ia], co[ib]
            sv = np.where(com.any(2), ia, -1)                             # shared indices of the triangle pair (or -1)
            for X, Y in ((Ta, Tb), (Tb, Ta)):
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    m, H = _seg_tri(X[:, i], X[:, j], Y[:, 0], Y[:, 1], Y[:, 2])
                    if not m.any(): continue
                    dmin = np.full(len(a), np.inf)
                    for k in range(3):
                        has = sv[:, k] >= 0; pv = co[np.maximum(sv[:, k], 0)]
                        dmin = np.where(has, np.minimum(dmin, np.linalg.norm(H - pv, axis=1)), dmin)
                    two = nshare == 2
                    if two.any():
                        o = np.argsort(sv < 0, axis=1, kind='stable')[:, :2]; e0 = np.take_along_axis(sv, o, 1)
                        de = _pt_seg(H, co[np.maximum(e0[:, 0], 0)], co[np.maximum(e0[:, 1], 0)])
                        dmin = np.where(two, np.minimum(dmin, de), dmin)
                    out |= m & (dmin > eps)
            two = nshare == 2
            if two.any():
                na = np.cross(Ta[:, 1] - Ta[:, 0], Ta[:, 2] - Ta[:, 0]); nb = np.cross(Tb[:, 1] - Tb[:, 0], Tb[:, 2] - Tb[:, 0])
                c = (na * nb).sum(1) / np.maximum(np.linalg.norm(na, axis=1) * np.linalg.norm(nb, axis=1), 1e-30)
                out |= two & (c < -0.9962)
    return out


def crossings(co, fv, log, slab=3.0, limit=200, nf_skin=0):
    from mathutils.bvhtree import BVHTree
    X = co[fv][:, :, 0]; fmin, fmax = X.min(1), X.max(1); c = X.mean(1); found = set()
    for x0 in np.arange(c.min(), c.max() + slab, slab):
        A = np.flatnonzero((c >= x0) & (c < x0 + slab)); Bm = np.flatnonzero((fmax >= x0 - 0.01) & (fmin <= x0 + slab + 0.01))
        if not len(A): continue
        def tree(F):
            u, inv = np.unique(fv[F], return_inverse=True)
            return BVHTree.FromPolygons(co[u].tolist(), inv.reshape(-1, 4).tolist(), all_triangles=False)
        pr = tree(A).overlap(tree(Bm))
        if not pr: continue
        pr = np.array(pr); a, b = A[pr[:, 0]], Bm[pr[:, 1]]; m = a != b; a, b = a[m], b[m]
        share = (fv[a][:, :, None] == fv[b][:, None, :]).any((1, 2))
        for p, q in zip(a[~share], b[~share]): found.add((min(p, q), max(p, q)))
        sa, sb = a[share], b[share]
        if len(sa):
            hit = shared_cross(co, fv, sa, sb)
            for p, q in zip(sa[hit], sb[hit]): found.add((min(p, q), max(p, q)))
    crossings.pairs = np.array(sorted(found), int).reshape(-1, 2)
    where = [co[fv[p]].mean(0).round(2).tolist() for p, q in list(found)[:5]]
    if nf_skin:
        grp = lambda f: 'outer' if f < nf_skin else ('inner' if f < 2 * nf_skin else 'rim')
        from collections import Counter
        cls = Counter(tuple(sorted((grp(p), grp(q)))) for p, q in found); log('crossing classes', dict(cls))
        if found:
            fa = np.array(list(found)); g = np.array([[grp(p) == 'outer', grp(q) == 'outer'] for p, q in fa])
            crossings.last = dict(c=co[fv[fa[:, 0]]].mean(1), oo=g.all(1))
        oo = [co[fv[p]].mean(0) for p, q in found if p < nf_skin and q < nf_skin]
        if oo:
            oo = np.array(oo); log('outer-outer crossings by x bin', np.histogram(oo[:, 0], bins=np.arange(-76, 77, 8))[0].tolist())
        ii = [co[fv[p]].mean(0) for p, q in found if grp(p) != 'outer' or grp(q) != 'outer']
        if ii:
            ii = np.array(ii); log('other crossings by x bin', np.histogram(ii[:, 0], bins=np.arange(-76, 77, 8))[0].tolist(),
                                   'z bins', np.histogram(ii[:, 2], bins=np.arange(0, 48, 4))[0].tolist())
    return len(found), where


def fairness(bvh, feat_kd, planes=None, step=1.0, lim=0.03, near=2.0, region=None, xrange=None):
    """Check 2: plane sections of the skin by polar rays, resampled at 1 mm arc length; Delta-3 of position projected
    on the surface normal (the curvature-rate part; a constant radius gives 0), away from features (near mm)."""
    from mathutils import Vector
    if planes is None:
        planes = [('z', z) for z in np.arange(9.0, 44.1, 2.0)] + [('x', x) for x in np.arange(-70.0, 72.1, 4.0)]
    worst, rows, n_ok, n_bad, hot = (0.0, None), [], 0, 0, []
    for ax, v in planes:
        if ax == 'z': O = Vector((0, 0, v)); th = np.linspace(-np.pi, np.pi, 6000, endpoint=False); D = [Vector((math.cos(t), math.sin(t), 0)) for t in th]
        else: O = Vector((v, 0, 18.0)); th = np.linspace(-np.pi, np.pi, 3000, endpoint=False); D = [Vector((0, math.cos(t), math.sin(t))) for t in th]
        H, N = [], []
        for d in D:
            h = bvh.ray_cast(O, d)
            if h[0] is None: H.append(None); N.append(None)
            else: H.append(np.array(h[0])); N.append(np.array(h[1]))
        runs, cur = [], []
        for h, nrm in zip(H, N):
            if h is None or (cur and np.linalg.norm(h - cur[-1][0]) > 0.6):
                if len(cur) > 8: runs.append(cur)
                cur = [] if h is None else [(h, nrm)]
            else: cur.append((h, nrm))
        if len(cur) > 8: runs.append(cur)
        for r in runs:
            P = np.array([a for a, _ in r]); Nn = np.array([b for _, b in r])
            dd = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            if dd[-1] < 4 * step: continue
            sa = np.arange(0, dd[-1], step); Q = np.c_[[np.interp(sa, dd, P[:, k]) for k in range(3)]].T
            Qn = np.c_[[np.interp(sa, dd, Nn[:, k]) for k in range(3)]].T
            d3 = Q[3:] - 3 * Q[2:-1] + 3 * Q[1:-2] - Q[:-3]; nm = 0.5 * (Qn[1:-2] + Qn[2:-1])
            nm /= np.linalg.norm(nm, axis=1)[:, None] + 1e-12; v3 = np.abs((d3 * nm).sum(1))
            fd = np.array([feat_kd.find(q)[2] for q in Q]); fe = fd < near
            ok = ~(fe[:-3] | fe[1:-2] | fe[2:-1] | fe[3:])
            if region is not None: ok &= np.linalg.norm(Q[1:-2] - region[0], axis=1) < region[1]
            if xrange is not None: ok &= (Q[1:-2, 0] >= xrange[0]) & (Q[1:-2, 0] <= xrange[1])
            if not ok.any(): continue
            n_ok += int(ok.sum()); n_bad += int((v3[ok] > lim).sum()); k = int(np.argmax(np.where(ok, v3, 0)))
            hot += [(float(v3[i]), Q[i + 1]) for i in np.flatnonzero(ok & (v3 > lim))]
            if v3[k] * ok[k] > worst[0]: worst = (float(v3[k]), Q[k + 1].round(2).tolist(), f'{ax}={v:g}')
    top = []
    for v, q in sorted(hot, key=lambda t: -t[0]):
        if all(np.linalg.norm(np.abs(q) - np.abs(np.array(t[1]))) > 4.0 for t in top): top.append((round(v, 3), q.round(1).tolist()))
        if len(top) == 10: break
    hb = [(v, q) for v, q in hot if -56 <= q[0] <= 64.7]
    body = dict(over=len(hb), max=round(max((v for v, _ in hb), default=0.0), 4),
                at=max(hb, key=lambda t: t[0])[1].round(2).tolist() if hb else None)
    return dict(max=round(worst[0], 4), at=worst[1], plane=worst[2] if worst[1] else None, samples=n_ok, over=n_bad, hot=top, body=body)


def feature_points(T, co, fv, proj):
    """Feature set for the fairness mask: designed feature lines (all but the profiles and the soft shoulder), the shut
    lines as built, every hole / open boundary and every edge sharper than 20 degrees on the dense skin."""
    from mathutils.kdtree import KDTree
    pts = []
    for n, sm in T['samples'].items():
        if sm['type'] in ('profile', 'radius', 'section') or n in CONSTRUCTION: continue
        P = resample3(np.array(sm['pts']), 0.25); pts += [P, P * [1, -1, 1]]
    for n, P in proj.items():
        P = resample3(P, 0.25); pts += [P, P * [1, -1, 1]]
    E, cnt, gid, o = edge_table(fv); pts.append(co[np.unique(E[cnt == 1])])
    fn = np.cross(co[fv[:, 2]] - co[fv[:, 0]], co[fv[:, 3]] - co[fv[:, 1]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-20
    face_of = np.repeat(np.arange(len(fv)), 4)[o]; two = np.flatnonzero(cnt == 2); st = np.r_[0, np.cumsum(cnt)[:-1]]
    f1, f2 = face_of[st[two]], face_of[st[two] + 1]; sharp = (fn[f1] * fn[f2]).sum(1) < math.cos(math.radians(20.0))
    pts.append(co[np.unique(E[two[sharp]])])
    A = np.vstack(pts); kd = KDTree(len(A))
    for i, p in enumerate(A): kd.insert(p, i)
    kd.balance(); return kd, int(sharp.sum())



def arch_tunnels(T, sk, log):
    """Revolved-style liners: each arch edge (on the skin) swept inward to y -12, 0.8 mm thick, black; the outer lip
    starts 0.3 mm inside the 1.2 mm wall so it is keyed into the rim."""
    import bpy
    obs = []
    for a in 'FR':
        A = np.array(T['arch_curves'][a]); A = resample3(A, 0.5); P, _, _ = sk.near(np.c_[A[:, 0], -np.abs(A[:, 1]), A[:, 2]])
        y0 = P[:, 1] + 0.3; n = len(P)
        co = np.vstack([np.c_[P[:, 0], y0, P[:, 2]], np.c_[P[:, 0], np.full(n, -12.0), P[:, 2]]])
        fv = np.array([[i, i + 1, n + i + 1, n + i] for i in range(n - 1)])
        co = np.vstack([co, co * [1, -1, 1]]); fv = np.vstack([fv, (fv + 2 * n)[:, ::-1]])
        me = mesh_from_arrays('tunnel_' + a, co, fv); ob = bpy.data.objects.new('tunnel_' + a, me)
        bpy.context.scene.collection.objects.link(ob)
        so = ob.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.8; so.offset = 0.0; so.use_rim = True
        dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear(); ob.data = me2; obs.append(ob)
    log('arch tunnels', [o.name for o in obs]); return obs


def setup_look(sc, mats):
    import bpy
    sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'AgX'
    if 'courtyard' in bpy.data.worlds: sc.world = bpy.data.worlds['courtyard']
    sc.render.film_transparent = False


def set_paint(mode):
    import bpy
    m = bpy.data.materials.get('paint')
    if not m or not m.node_tree: return
    for nd in m.node_tree.nodes:
        if nd.type == 'BSDF_PRINCIPLED':
            nd.inputs['Base Color'].default_value = (0.30, 0.30, 0.30, 1) if mode == 'grey' else (0.008, 0.022, 0.014, 1)


RENDER_VIEWS = ('photo-side', 'photo-front', 'silver-front-left', 'silver-rear-left')   # optA A7
RENDER_SCALE = 50


def camera_from(c, name='cam'):
    import bpy
    cd = bpy.data.cameras.new(name); cd.lens = c['lens_mm']; cd.sensor_width = c['sensor_width_mm']; cd.sensor_fit = 'HORIZONTAL'
    cd.shift_x = c.get('shift_x') or 0.0; cd.shift_y = c.get('shift_y') or 0.0; cd.clip_start = 1.0; cd.clip_end = 10000.0
    ob = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(ob)
    ob.location = c['location']; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = c['rotation_quat_wxyz']
    return ob


def render_views(outdir, tag, log):
    import bpy
    sc = bpy.context.scene; rd = os.path.join(outdir, 'renders'); os.makedirs(rd, exist_ok=True)
    for v in RENDER_VIEWS:
        c = json.load(open(os.path.join(REF, 'cameras', v + '.json'))); cam = camera_from(c, 'cam_' + v)
        sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = c['width'], c['height']
        sc.render.resolution_percentage = RENDER_SCALE
        for mode in ('grey', 'green'):
            set_paint(mode); sc.render.filepath = os.path.join(rd, f'{tag}_{v}_{mode}.png'); bpy.ops.render.render(write_still=True)
        log('rendered', tag, v)


def r37_main(argv):
    """Inside Blender on Exterior-study.blend: renders of iteration 37 and the fidelity control (check 1)."""
    import bpy
    outdir = argv[0]; log = _log_to(os.path.join(outdir, 'build.log')); log('---- r37 run')
    T = json.load(open(os.path.join(outdir, 'work', 'targets.json')))
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []; off = 0
    for n in ('body', 'bumper_front_skin', 'bumper_rear_skin'):
        ob = bpy.data.objects[n]; me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); V.append(co.reshape(-1, 3))
        F += [[off + k for k in p.vertices] for p in me.polygons]; off += len(me.vertices)
    bvh = BVHTree.FromPolygons(np.vstack(V).tolist(), F)
    Fd = fidelity(T, bvh, bvh); fs = fid_summary(Fd)
    for k, v in sorted(Fd.items(), key=lambda kv: -kv[1]['p90']): log('fid37', k, v)
    log('CONTROL fidelity on iteration 37: worst p90', fs[0], 'max', fs[1], 'curves <= 0.10:', fs[2], '/', fs[3])
    json.dump(dict(p90=fs[0], max=fs[1], n_ok=fs[2], n=fs[3], per={k: v for k, v in Fd.items()}),
              open(os.path.join(outdir, 'work', 'fid37.json'), 'w'))
    for o in bpy.data.objects:
        if o.type == 'CAMERA': o.select_set(False)
    render_views(outdir, 'r37', log)


def relax_crossings(co0, fv, D, co1, log, core, rounds=20, floor=0.6):
    """Where groove / lens displacement vectors cross in a tight crease, average the displacement vectors over the
    crossing faces' 2-ring; after 6 rounds make it shallower there - but never below `floor` x the design depth
    (conductor ruling: a shut or lens may not fade). Crossings left at the floor are carried as G1 FAIL. Reports the
    depth per named shut (min / p10 of |D| / design depth on the groove core)."""
    E = edge_table(fv)[0]; d0 = np.linalg.norm(D, axis=1); D0 = D.copy(); touched = np.zeros(len(co0), bool); n = -1
    lo = floor * d0
    for r in range(rounds):
        n, _ = crossings(co0 + D, fv, lambda *a: None)
        if n == 0: break
        vs = np.zeros(len(co0), bool); vs[fv[crossings.pairs].ravel()] = True
        for _ in range(2):
            m = vs[E[:, 0]] | vs[E[:, 1]]; vs[E[m].ravel()] = True
        touched |= vs; Em = E[vs[E[:, 0]] | vs[E[:, 1]]]
        if r >= 6: D[vs] *= 0.7
        else:
            for _ in range(4):
                acc = np.zeros_like(D); cnt = np.zeros(len(D))
                np.add.at(acc, Em[:, 0], D[Em[:, 1]]); np.add.at(acc, Em[:, 1], D[Em[:, 0]])
                np.add.at(cnt, Em[:, 0], 1); np.add.at(cnt, Em[:, 1], 1)
                upd = vs & (cnt > 0); D[upd] = 0.5 * D[upd] + 0.5 * acc[upd] / cnt[upd, None]
        dn = np.linalg.norm(D, axis=1); sh = (d0 > 0.05) & (dn < lo)           # floor: back up along the design direction
        D[sh] = D0[sh] / d0[sh, None] * lo[sh, None]
    n, _ = crossings(co0 + D, fv, lambda *a: None); left = crossings.pairs
    co1[:] = co0 + D; dn = np.linalg.norm(D, axis=1)
    per = {}
    for nm, ix in core.items():
        ix = ix[d0[ix] > 0.05]
        if len(ix): rr = dn[ix] / (SHUT_D); per[nm] = dict(min=round(float(rr.min()), 3), p10=round(float(np.quantile(rr, .1)), 3), n=int(len(ix)))
    t = touched & (d0 > 0.05)
    out = dict(rounds=r + 1, left=int(n), floor=floor, verts=int(touched.sum()), grooved_verts=int(t.sum()),
               min_depth_ratio=round(float((dn[t] / d0[t]).min()), 3) if t.any() else 1.0, shut_depth=per,
               left_at=np.unique(co0[fv[left[:, 0]]].mean(1).round(0), axis=0)[:6].tolist() if n else [])
    log('G1 relax (DEVIATION if verts > 0)', json.dumps(out)); return out


def boundary_loops(fv):
    """Open boundary loops of a quad mesh (ordered vertex index lists)."""
    E, cnt, _, _ = edge_table(fv); B = E[cnt == 1]; nb = {}
    for a, b in B: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen, loops = set(), []
    for v0 in nb:
        if v0 in seen: continue
        L = [v0]; seen.add(v0); prev, cur = None, v0
        while True:
            nx = [w for w in nb[cur] if w != prev and (w not in seen or (w == v0 and len(L) > 2))]
            if not nx: break
            w = nx[0]
            if w == v0: break
            L.append(w); seen.add(w); prev, cur = cur, w
        loops.append(L)
    return loops


def build_tub(co1, cob, nv, fv, log, gap=0.6, depth=8.0, wall=0.6, zmin=26.0, taper=0.3, flare=2, nring=10, only=None):
    """B3: a black closed tub - one pocket behind every window opening. Each pocket starts on the opening's inner-wall
    loop moved `gap` inward (no contact, so no crossing with the inner wall), runs `depth` mm along the opening's mean
    wall-offset direction, narrowing to `taper` of its size (so its sides leave the inner wall), and is closed by a fan; solidified `wall` mm about its mid-surface (gap >= wall/2 + 0.3 clear of the inner wall)."""
    import bpy
    loops = [L for L in boundary_loops(fv) if co1[L, 2].mean() > zmin and len(L) > 20]
    if only is not None: loops = [loops[only]]
    nbr = {}
    for f in fv:
        for a, b in zip(f, np.roll(f, -1)): nbr.setdefault(a, set()).add(b); nbr.setdefault(b, set()).add(a)
    V, F, info = [], [], []
    for L in loops:
        n = len(L); Li = np.array(L) + nv; P = cob[Li]; d = (cob[Li] - co1[L]).mean(0); d /= np.linalg.norm(d); tp = taper
        nl = cob[Li] - co1[L]; nl /= np.linalg.norm(nl, axis=1)[:, None]
        r0 = P + gap * nl; c0 = r0.mean(0);   # start ring along each loop point's own wall normal
        r1 = c0 + depth * d + (r0 - c0) * tp; c = r1.mean(0); n = len(L)
        # flange: follows the inner wall `flare` rings out from the opening, `gap` off it - light-tight lip over the slit
        rf = r0.copy(); Ls = set(L)
        for i, v in enumerate(L):
            t = co1[L[(i + 1) % n]] - co1[L[i - 1]]; t /= np.linalg.norm(t); prev, cur = v, None
            cand = [w for w in nbr[v] if w not in Ls]
            if not cand: continue
            cur = min(cand, key=lambda w: abs((co1[w] - co1[v]) @ t) / np.linalg.norm(co1[w] - co1[v]))
            for _ in range(int(flare) - 1):
                e = co1[cur] - co1[prev]; nx_ = max(nbr[cur], key=lambda w: (co1[w] - co1[cur]) @ e / (np.linalg.norm(co1[w] - co1[cur]) + 1e-9))
                prev, cur = cur, nx_
            m = cob[cur + nv] - co1[cur]; rf[i] = cob[cur + nv] + gap * m / np.linalg.norm(m)
        R = [rf] + [r0 + (r1 - r0) * t for t in np.linspace(0, 1, nring + 1)]      # rings: flange, start, loft..., end
        V.append(np.vstack(R + [c[None]])); o = sum(len(v) for v in V[:-1]); m = len(R)
        for i in range(n):
            j = (i + 1) % n
            for r in range(m - 1): F.append([o + r * n + i, o + r * n + j, o + (r + 1) * n + j, o + (r + 1) * n + i])
            F.append([o + (m - 1) * n + i, o + (m - 1) * n + j, o + m * n, o + m * n])
        info.append(dict(n=n, c=P.mean(0).round(2).tolist(), dir=d.round(2).tolist()))
    Vt = np.vstack(V)
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bi = BVHTree.FromPolygons(cob.tolist(), (np.asarray(fv) + nv).tolist()); pushed = 0
    for k in range(len(Vt)):                    # keep the tub's mid-surface >= gap off the inner wall (clearance >= gap - wall/2)
        for _ in range(4):
            h = bi.find_nearest(Vector(Vt[k]))
            if h[0] is None or h[3] >= gap - 1e-3: break
            w = Vt[k] - np.array(h[0]); w = w / (np.linalg.norm(w) + 1e-12) if np.linalg.norm(w) > 1e-6 else np.array(h[1])
            Vt[k] = np.array(h[0]) + gap * w; pushed += 1
    me = bpy.data.meshes.new('tub'); me.from_pydata(Vt.tolist(), [], [list(dict.fromkeys(f)) for f in F])
    me.validate(); ob = bpy.data.objects.new('tub', me); bpy.context.scene.collection.objects.link(ob)
    so = ob.modifiers.new('so', 'SOLIDIFY'); so.thickness = wall; so.offset = 0.0; so.use_rim = True
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me2; log('B3 tub pockets', len(loops), 'vertices pushed off the inner wall', pushed, json.dumps(info)); return ob, loops


def tub_rays(objs, tub_name, loops, co1, cob, nouter, log, reach=15.0):
    """G7: from every registered camera, rays aimed at points inside every window opening (loop points stepped
    10/30/60 % toward the loop centre). The ONLY exclusion: the first hit is the outer paint skin (the ray never
    reaches the opening). Every other ray counts, at any angle, and is classed by its first hit: black (tub within
    `reach` mm of the opening loop), tub_far, rim (the 1.2 return), inner wall, or escape (no hit). Only black passes."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    import glob
    dg = __import__('bpy').context.evaluated_depsgraph_get(); V, F, tag = [], [], []; off = 0
    for o in objs:
        me = o.evaluated_get(dg).to_mesh(); me.transform(o.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        for k, p in enumerate(me.polygons):
            F.append([off + q for q in p.vertices]); tag.append(2 if o.name == tub_name else (1 if k < nouter else (0 if k < 2 * nouter else 3)))
        V.append(co); off += len(co); o.evaluated_get(dg).to_mesh_clear()
    bvh = BVHTree.FromPolygons(np.vstack(V).tolist(), F); tag = np.array(tag)
    LP = np.vstack([co1[L] for L in loops]); kd = KDTree(len(LP))
    for k, v in enumerate(LP): kd.insert(Vector(v), k)
    kd.balance()
    WN = []
    for L in loops:
        c = co1[L].mean(0); WN.append(('screen_front' if abs(c[1]) < 5 and c[0] < 0 else 'screen_rear' if abs(c[1]) < 5 else
                                       ('side_front' if c[0] < 5 else 'side_rear') + ('_R' if c[1] < 0 else '_L')))
    cams = [(os.path.basename(f)[:-5], np.array(json.load(open(f))['location'])) for f in sorted(glob.glob(os.path.join(REF, 'cameras', '*.json')))]
    CL = ('black', 'tub_far', 'rim', 'inner', 'escape')
    per_cam, per_win = {}, {w: dict.fromkeys(CL + ('skipped_outer_first',), 0) for w in WN}; worst = {}; tb = dict(rim=0, inner=0)
    for name, cp in cams:
        pc = per_cam.setdefault(name, dict.fromkeys(CL + ('skipped_outer_first',), 0))
        for wn, L in zip(WN, loops):
            sl = slice(None, None, max(1, len(L) // 24)); P = co1[L][sl]; c = co1[L].mean(0)
            for f_ in (0.1, 0.3, 0.6):
                for q in P + (c - P) * f_:
                    dvec = (q - cp) / np.linalg.norm(q - cp); h = bvh.ray_cast(Vector(cp), Vector(dvec))
                    if h[0] is None: cl = 'escape'
                    elif tag[h[2]] == 1: cl = 'skipped_outer_first'
                    elif tag[h[2]] == 2: cl = 'black' if kd.find(h[0])[2] <= reach else 'tub_far'
                    else: cl = 'rim' if tag[h[2]] == 3 else 'inner'
                    pc[cl] += 1; per_win[wn][cl] += 1
                    if cl in ('rim', 'inner') and kd.find(h[0])[2] <= reach: tb[cl] += 1   # info only: these faces are trim_black material
                    if cl not in ('black', 'skipped_outer_first') and cl not in worst:
                        worst[cl] = dict(cam=name, window=wn, aim=q.round(2).tolist(), hit=None if h[0] is None else np.array(h[0]).round(2).tolist())
    tot = {k: sum(v[k] for v in per_cam.values()) for k in CL + ('skipped_outer_first',)}
    log('G7 rays per class', tot); log('G7 rays per window', json.dumps(per_win)); log('G7 rays per camera', json.dumps(per_cam))
    log('G7 first example per failing class', json.dumps(worst))
    log('G7 info (not the gate): rim/inner hits within', reach, 'mm of the opening, on trim_black body faces', tb)
    n_all = sum(tot[k] for k in CL); return tot['black'], n_all, tot, worst


def build_body(T, outdir, level, log, lam):
    """cage -> fitted limit skin (dense) -> insets -> closed 1.2 mm body. Returns a dict of arrays/objects."""
    import bpy
    ob, H, cen, full = build_cage(T, log)
    hist = fit_cage(ob, H, cen, full, T, lam, os.path.join(outdir, 'work'), log)
    co0, fv = dense_skin(ob, level, log)
    sk = Skin(co0, fv); log('skin trees built')
    cobare = co0.copy(); disp, label, proj, info, nrm, fover = insets(T, sk, log)
    vn = smooth_normals(co0, fv, log, R=INSET_NR); ov = np.isfinite(nrm[:, 0]); vn[ov] = nrm[ov]   # lens/grille/plate: band normal
    co1 = co0 + disp[:, None] * vn; info['relax'] = relax_crossings(co0, fv, disp[:, None] * vn, co1, log, info['_core'])
    fl = label[fv]; fmat = np.zeros(len(fv), np.int16)
    fmat[fover >= 0] = fover[fover >= 0]
    sk = Skin(co0, fv)                                                    # trees on the snapped bare skin
    return dict(cage=ob, hist=hist, cobare=cobare, co0=co0, co1=co1, fv=fv, disp=disp, label=label, fmat=fmat, proj=proj, info=info, sk0=sk)


def zebra_crop(outdir, P, n, log, name='zebra_worst.png'):
    import bpy
    m = bpy.data.materials.new('zebra'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mu = nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 30.0; si = nt.nodes.new('ShaderNodeMath'); si.operation = 'SINE'
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0
    em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    L = nt.links; L.new(tc.outputs['Reflection'], sp.inputs[0]); L.new(sp.outputs[2], mu.inputs[0]); L.new(mu.outputs[0], si.inputs[0])
    L.new(si.outputs[0], gt.inputs[0]); L.new(gt.outputs[0], em.inputs['Color']); L.new(em.outputs[0], out.inputs[0])
    sc = bpy.context.scene; body = bpy.data.objects['body']; old = [s_.material for s_ in body.material_slots]
    for s_ in body.material_slots: s_.material = m
    hidden = [o for o in sc.objects if o.type == 'MESH' and o is not body and not o.hide_render]
    for o in hidden: o.hide_render = True
    cd = bpy.data.cameras.new('zcam'); cd.type = 'ORTHO'; cd.ortho_scale = 14.0; cd.clip_start = 1; cd.clip_end = 1000
    cam = bpy.data.objects.new('zcam', cd); sc.collection.objects.link(cam)
    from mathutils import Vector
    cam.location = Vector(P) + Vector(n) * 100; cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-Vector(n)).to_track_quat('-Z', 'Z'); sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = 900; sc.render.resolution_percentage = 100
    vt = sc.view_settings.view_transform; sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.join(outdir, name); bpy.ops.render.render(write_still=True)
    sc.view_settings.view_transform = vt
    for s_, mm in zip(body.material_slots, old): s_.material = mm
    for o in hidden: o.hide_render = False
    log('zebra crop', name, 'at', list(np.round(P, 2)), 'normal', list(np.round(n, 2)))


def design_mask(T, co, fv, extra=None):
    """Frozen design feature mask for the bare-skin fairness (R1): the designed feature lines (not the profiles, the soft
    shoulder or construction lines), the designed inset outlines, and the designed openings (open boundaries)."""
    from mathutils.kdtree import KDTree
    pts = []
    for n, sm in T['samples'].items():
        if sm['type'] in ('profile', 'radius', 'section') or n in CONSTRUCTION: continue
        P = resample3(np.array(sm['pts']), 0.25); pts += [P, P * [1, -1, 1]]
    for n, ins in T['insets'].items():
        P = resample3(np.array(ins['xyz']), 0.25); pts += [P, P * [1, -1, 1]]
    E, cnt, _, _ = edge_table(fv); pts.append(co[np.unique(E[cnt == 1])])
    if extra is not None: pts.append(extra)
    A = np.vstack(pts); kd = KDTree(len(A))
    for i, p in enumerate(A): kd.insert(p, i)
    kd.balance(); return kd


def bare_main(T, outdir, level, lam, log):
    """Build 3 rejection test (ruling 4) on the bare fitted skin: R1 fairness, R2 fidelity + protected rows, R3 crossings."""
    import bpy
    from mathutils.bvhtree import BVHTree
    ob, H, cen, full = build_cage(T, log)
    fr = fit_cage(ob, H, cen, full, T, lam, os.path.join(outdir, 'work'), log)
    co, fv = dense_skin(ob, level, log); bvh = BVHTree.FromPolygons(co.tolist(), fv.tolist(), all_triangles=False)
    N = dict(lam=lam, level=level, fit={k: v for k, v in fr.items() if k != 'per'})
    FA = fairness(bvh, design_mask(T, co, fv)); lim_n = FA['samples'] * 115 / 2290
    r1 = FA['max'] <= 0.10 and FA['over'] <= lim_n
    log('R1 G3 bare (frozen design mask)', json.dumps(FA), f'| limit max 0.10 and over <= {lim_n:.0f} (115/2290 of samples):', 'PASS' if r1 else 'FAIL',
        '| G3 0.03:', 'PASS' if FA['max'] <= 0.03 else 'FAIL')
    Sm = dict(T['samples']); rs = np.array(Sm['rubbing_strip']['pts']); rs[:, 1] = np.sign(rs[:, 1]) * (np.abs(rs[:, 1]) - 0.30)
    Sm['rubbing_strip'] = dict(Sm['rubbing_strip'], pts=rs.tolist())     # bare skin: the strip's section line (0.30 under its face)
    F = fidelity(dict(T, samples=Sm), bvh, bvh)
    for k, v in sorted(F.items(), key=lambda kv: -kv[1]['p90']): log('fid', k, v)
    g = {k: v for k, v in F.items() if not v['guide']}; worst = max(g.values(), key=lambda v: v['p90'])
    over = {k: v['p90'] for k, v in g.items() if v['p90'] > 0.20}; pbad = {k: (F[k]['p90'], P_LIMITS[k]) for k in PROT_ROWS if F[k]['p90'] > P_LIMITS[k]}
    r2 = not over and not pbad
    log('R2 G2 bare: worst p90', worst['p90'], 'curves > 0.20:', over, '| protected', {k: (F[k]['p90'], P_LIMITS[k]) for k in PROT_ROWS},
        'over limit:', pbad, 'PASS' if r2 else 'FAIL', '| G2 0.10 count', sum(v['p90'] <= 0.10 for v in g.values()), '/', len(g))
    nx, w = crossings(co, fv, log); r3 = nx == 0
    cx = co[fv[crossings.pairs[:, 0]]].mean(1) if nx else np.zeros((0, 3)); inb = (cx[:, 0] >= -56) & (cx[:, 0] <= 64.7)
    reg3 = dict(body=int(inb.sum()), face=int((cx[:, 0] < -56).sum()), tail=int((cx[:, 0] > 64.7).sum()),
                where_body=cx[inb][:5].round(2).tolist())
    log('R3 by region (body x -56..64.7 / face / tail):', reg3)
    f0 = fv[len(fv) // 3]; c0 = co[f0].mean(0); loc = np.flatnonzero(np.linalg.norm(co[fv].mean(1) - c0, axis=1) < 4)
    from mathutils import Matrix, Vector
    Rm = np.array(Matrix.Rotation(math.radians(50), 3, Vector(co[f0[1]] - co[f0[0]]).normalized()))
    patch = (co[f0] - c0) * 3 @ Rm.T + c0; nx_c, _ = crossings(np.vstack([co, patch]), np.vstack([fv[loc], [len(co) + np.arange(4)]]), log)
    log('R3 G1 bare crossings', nx, w, 'PASS' if r3 else 'FAIL', '| CONTROL tilted duplicate patch -> crossings', nx_c, 'FAIL' if nx_c else 'PASSES (control broken)')
    N.update(R1=dict(FA, pass_=r1), R2=dict(worst=worst['p90'], over=over, prot={k: F[k]['p90'] for k in PROT_ROWS}, pbad=pbad, pass_=r2,
             per={k: v['p90'] for k, v in F.items()}), R3=dict(cross=nx, ctrl=nx_c, pass_=r3, region=reg3))
    json.dump(N, open(os.path.join(outdir, 'work', f'bare_{lam:g}.json'), 'w'), default=str)
    me = mesh_from_arrays('bare', co, fv); bo = bpy.data.objects.new('bare', me); bpy.context.scene.collection.objects.link(bo)
    ob.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, f'bare_{lam:g}.blend'), compress=True)
    log('BARE DONE', json.dumps({k: N[k] for k in ('lam', 'R3')}, default=str), 'R1', r1, 'R2', r2, 'R3', r3)


def blender_main(argv):
    import bpy
    if argv and argv[0] == '--r37': return r37_main(argv[1:])
    if argv and argv[0] == '--patchscene': return patch_scene_main(argv[1:])
    if argv and argv[0] == '--refit': return refit_main(argv[1:])
    if argv and argv[0] == '--stitch': return stitch_main(argv[1:])
    outdir = argv[0]; level = int(argv[1]) if len(argv) > 1 else 5
    lam = float(argv[argv.index('--lam') + 1]) if '--lam' in argv else FIT_LAM
    work = os.path.join(outdir, 'work'); os.makedirs(work, exist_ok=True)
    log = _log_to(os.path.join(outdir, 'build.log')); log('==== body.py build, level', level)
    tj = os.path.join(work, 'targets.json')
    subprocess.run(['/usr/bin/python3', os.path.abspath(__file__), 'targets', tj], check=True)
    T = json.load(open(tj))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    if '--bare' in argv: return bare_main(T, outdir, level, lam, log)
    B = build_body(T, outdir, level, log, lam)
    co0, co1, fv = B['co0'], B['co1'], B['fv']
    E, cnt, _, _ = edge_table(fv); el = np.linalg.norm(co1[E[:, 0]] - co1[E[:, 1]], axis=1)
    near_ins = np.isin(E[:, 0], np.flatnonzero(B['disp'] != 0))
    log('edge length all p50/p90/max', *np.round(np.quantile(el, [.5, .9, 1]), 3), '| near insets p50/p90/max',
        *np.round(np.quantile(el[near_ins], [.5, .9, 1]), 3))
    N = dict(level=level, edge_ins_p90=round(float(np.quantile(el[near_ins], .9)), 3))
    from mathutils.bvhtree import BVHTree
    bvh1 = BVHTree.FromPolygons(co1.tolist(), fv.tolist(), all_triangles=False)
    # ---- check 1 fidelity
    F = fidelity(T, B['sk0'].bvh, bvh1); fs = fid_summary(F)
    for k, v in sorted(F.items(), key=lambda kv: -kv[1]['p90']): log('fid', k, v)
    log('CHECK 1 fidelity worst p90', fs[0], 'max', fs[1], 'curves <= 0.10:', fs[2], '/', fs[3])
    N.update(fid_p90=fs[0], fid_max=fs[1], fid_ok=f'{fs[2]}/{fs[3]}', fid_worst=[(k, v['p90'], v['max']) for k, v in fs[4][:3]])
    # ---- P: protected rows, p90 within +0.02 of build 1 (same level); control: the roof moved 0.2 mm in geometry
    PROT = ('crown_glass', 'dlo_top', 'belt', 'shut_C', 'arch_front', 'arch_rear')
    b1 = {}
    b1log = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(outdir))), 'build1', 'final', 'build.log')
    if os.path.exists(b1log) and level == 5:
        import ast
        for ln in open(b1log):
            m_ = re.search(r" fid (\S+) (\{.*\})$", ln.rstrip())
            if m_ and m_.group(1) in PROT: b1[m_.group(1)] = ast.literal_eval(m_.group(2))['p90']
    if len(b1) == len(PROT):
        bad = {k: (F[k]['p90'], b1[k]) for k in PROT if F[k]['p90'] > b1[k] + 0.02}
        log('CHECK P protected p90 vs build 1 (+0.02):', {k: (F[k]['p90'], b1[k]) for k in PROT}, 'PASS' if not bad else f'FAIL {bad}')
        cr_ = co1.copy(); cr_[cr_[:, 2] > 36, 2] += 0.2
        Tc = dict(T, samples={'crown_glass': T['samples']['crown_glass']})
        Fc = fidelity(Tc, BVHTree.FromPolygons(cr_.tolist(), fv.tolist(), all_triangles=False), BVHTree.FromPolygons(cr_.tolist(), fv.tolist(), all_triangles=False))
        log('CONTROL P roof (z > 36) moved 0.2 mm in geometry -> crown_glass p90', Fc['crown_glass']['p90'], 'vs build 1', b1['crown_glass'],
            'FAIL' if Fc['crown_glass']['p90'] > b1['crown_glass'] + 0.02 else 'PASSES (control broken)')
        N.update(P='PASS' if not bad else 'FAIL')
    else: log('CHECK P NOT JUDGED (needs level 5 and build1/final/build.log)', level, sorted(b1))
    # ---- P: upper-cage targets aft of the bonnet shut (x > -44) and above the belt, hashed against build 1
    import hashlib
    def upper_hash(TT):
        bp = np.array(TT['samples']['belt']['pts']); bp = bp[np.argsort(bp[:, 0])]; V_ = np.array(TT['verts'])
        sel = (V_[:, 0] > -44.0) & (V_[:, 2] > np.interp(V_[:, 0], bp[:, 0], bp[:, 2]))
        return hashlib.sha1(json.dumps(np.round(V_[sel], 9).tolist()).encode()).hexdigest()[:16], int(sel.sum())
    b1t = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(outdir))), 'build1', 'final', 'work', 'targets.json')
    if os.path.exists(b1t):
        T1 = json.load(open(b1t)); h2, n2 = upper_hash(T); h1, n1 = upper_hash(T1)
        log('CHECK P upper-cage hash (x > -44, above belt)', n2, 'verts', h2, 'build 1', n1, h1, 'PASS (identical)' if (h1, n1) == (h2, n2) else 'FAIL')
        Tm = dict(T, verts=[list(v) for v in T['verts']]); k_ = [i for i, v in enumerate(Tm['verts']) if v[0] > 0 and v[2] > 40][0]; Tm['verts'][k_][2] += 1e-6
        log('CONTROL P one upper-cage vertex moved 1e-6 mm -> hash', upper_hash(Tm)[0], 'FAIL' if upper_hash(Tm)[0] != h1 else 'PASSES (control broken)')
    else: log('CHECK P upper-cage hash NOT JUDGED (no build1 targets.json)')
    # ---- body, materials, parts
    body, cob, fvb = closed_body(co1, fv, B['fmat'], log, co0)
    P = append_37(PARTS, MATS); log('appended', len(P), 'parts')   # no 37 tub: it pokes through the new skin
    for m in MATS:
        if m in bpy.data.materials: body.data.materials.append(bpy.data.materials[m])
        else: log('MISSING material', m)
    for a in ('arch_lip_F',): pass
    tun = arch_tunnels(T, B['sk0'], log)
    for o in tun: o.data.materials.append(bpy.data.materials['trim_black'])
    PR = place_parts(P, T, bvh1, log, B['proj'])
    # ---- check 2 fairness and its control
    fk, nsharp = feature_points(T, co1, fv, B['proj']); log('feature mask: sharp edges', nsharp)
    FA = fairness(bvh1, fk); log('CHECK 2 fairness', json.dumps(FA))
    vn = vertex_normals(co1, fv)
    from mathutils import Vector
    # the control needs a spot that passes unbumped (else the bump proves nothing): first passing candidate
    for x0, z0 in ((-5.0, 21.0), (-5.0, 25.0), (10.0, 25.0), (-15.0, 25.0), (20.0, 22.0), (0.0, 26.0), (-25.0, 22.0)):
        h = bvh1.ray_cast(Vector((x0, 0, z0)), Vector((0, -1, 0)))
        if h[0] is None: continue
        bp = np.array(h[0]); fd = fk.find(bp)[2]
        FB = fairness(bvh1, fk, planes=[('z', z0), ('x', x0)], region=(bp, 5.0))
        if fd > 4.0 and FB['max'] <= 0.03 and FB['samples'] >= 6: break
    d2 = ((co1 - bp) ** 2).sum(1); bump = 0.2 * np.exp(-d2 / (2 * 1.5 ** 2)) * (co1[:, 1] < 0)
    cob2 = co1 + bump[:, None] * vn; bvh2 = BVHTree.FromPolygons(cob2.tolist(), fv.tolist(), all_triangles=False)
    FC = fairness(bvh2, fk, planes=[('z', z0), ('x', x0)], region=(bp, 5.0))
    ok_base = FB['max'] <= 0.03
    log('CONTROL 2 bump 0.2 sigma 1.5 at', bp.round(2).tolist(), 'feature dist', round(fd, 2), '| unbumped', FB['max'],
        'PASS' if ok_base else 'FAIL (no clean control spot found)', '-> bumped', FC['max'],
        'FAIL' if FC['max'] > 0.03 else 'PASSES (control broken)')
    N.update(d3_max=FA['max'], d3_at=FA['at'], d3_over=f"{FA['over']}/{FA['samples']}", d3_ctrl=FC['max'])
    # ---- check 3 zebra at worst fairness sample
    if FA['at']:
        hh = bvh1.find_nearest(Vector(FA['at'])); setup_look(sc, MATS); zebra_crop(outdir, np.array(hh[0]), np.array(hh[1]), log)
    # ---- check 4 topology and controls
    oe, nm = open_edges(fvb); log('CHECK 4 open edges', oe, 'non-manifold (>2 faces)', nm)
    nx0, w0 = crossings(B['cobare'], fv, log); log('CHECK G1 bare skin crossings', nx0, w0)
    nxs, ws = crossings(B['co0'], fv, log); log('G1 diag snapped (undisplaced) skin crossings', nxs, ws)
    nx1, w1 = crossings(co1, fv, log); log('CHECK G1 inset skin crossings', nx1, w1)
    np.savez(os.path.join(work, 'g1_inset.npz'), pairs=crossings.pairs, co0=B['co0'], co1=co1, fv=fv, disp=B['disp'], fmat=B['fmat'], label=B['label'])
    nx, where = crossings(cob, fvb, log, nf_skin=len(fv))
    co3 = np.array([[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0], [1, -1, -1], [1, 3, -1], [1, 3, 1.]]) + [0, 0, 60]
    nx_s, _ = crossings(co3, np.array([[0, 1, 2, 3], [0, 4, 5, 6]]), log)
    log('CONTROL G1 shared-index intersecting quad pair -> crossings', nx_s, 'FAIL (counts 1)' if nx_s == 1 else 'WRONG (control broken)')
    N.update(cross_bare=nx0, cross_inset=nx1)
    if hasattr(crossings, 'last'): np.savez(os.path.join(work, 'cross.npz'), cob=cob, nskin=len(co1), **crossings.last)
    log('CHECK 4 self-crossings', nx, where)
    oe_c, _ = open_edges(np.delete(fvb, 1234, 0)); log('CONTROL 4a deleted face -> open edges', oe_c, 'FAIL' if oe_c else 'PASSES (control broken)')
    f0 = fvb[5000]; c0 = cob[f0].mean(0); loc = np.flatnonzero(np.linalg.norm(cob[fvb].mean(1) - c0, axis=1) < 4)
    from mathutils import Matrix
    Rm = np.array(Matrix.Rotation(math.radians(50), 3, Vector(cob[f0[1]] - cob[f0[0]]).normalized()))
    patch = (cob[f0] - c0) * 3 @ Rm.T + c0; cc = np.vstack([cob, patch]); ff = np.vstack([fvb[loc], [len(cob) + np.arange(4)]])
    nx_c, _ = crossings(cc, ff, log); log('CONTROL 4b tilted duplicate patch -> crossings', nx_c, 'FAIL' if nx_c else 'PASSES (control broken)')
    N.update(open_edges=oe, crossings=nx)
    # ---- B3 tub and G7
    tub, wl = build_tub(co1, cob, len(co1), fv, log)
    tub.data.materials.append(bpy.data.materials['trim_black'])
    from mathutils.bvhtree import BVHTree as _B
    bb = _B.FromPolygons(cob.tolist(), fvb.tolist()); bt = _B.FromObject(tub, bpy.context.evaluated_depsgraph_get())
    for k, L in enumerate(wl):
        tk, _ = build_tub(co1, cob, len(co1), fv, lambda *a: None, only=k)
        nk = len(bb.overlap(_B.FromObject(tk, bpy.context.evaluated_depsgraph_get()))); bpy.data.objects.remove(tk)
        if nk: log('G7 pocket', k, 'loop centre', co1[L].mean(0).round(1).tolist(), 'overlapping pairs', nk)
    ov = bb.overlap(bt)
    if ov:
        ct = np.array([v.co[:] for v in tub.data.vertices]); fb_ = sorted({b for _, b in ov})
        log('G7 diag overlapping tub faces', len(fb_), 'tub verts there', [ct[list(tub.data.polygons[b].vertices)].round(2).tolist() for b in fb_[:3]],
            'body faces', [cob[fvb[a]].round(2).tolist() for a, _ in ov[:3]])
    tx = len(ov); fb = np.array(sorted({a for a, _ in ov}), int)
    log('CHECK G7 tub x body overlapping face pairs', tx, 'body faces', len(fb), 'of which outer', int((fb < len(fv)).sum()),
        'inner', int(((fb >= len(fv)) & (fb < 2 * len(fv))).sum()), 'rim', int((fb >= 2 * len(fv)).sum()),
        'at', (cob[fvb[fb]].mean(1)[::max(1, len(fb) // 8)].round(1).tolist() if len(fb) else []))
    ok7, n7, r7, w7 = tub_rays([body, tub], 'tub', wl, co1, cob, len(fv), log)
    log('CHECK G7 tub rays: black within 15 mm', ok7, '/', n7, '(every ray that reaches an opening, any angle)', 'PASS' if ok7 == n7 and n7 > 0 and tx == 0 else 'FAIL', json.dumps(r7))
    log('G7 -- control run (tub deleted) below')
    c7, nc7, _, _ = tub_rays([body], 'tub', wl, co1, cob, len(fv), log)
    log('CONTROL G7 tub deleted -> black within 15 mm', c7, '/', nc7, 'FAIL' if c7 < nc7 else 'PASSES (control broken)')
    N.update(g7=f'{ok7}/{n7}', g7_tub_cross=tx)
    # ---- check 5 dimensions
    L_, W_ = np.ptp(cob[:, 0]), np.ptp(cob[:, 1]); tz = min(obj_co(P[n])[:, 2].min() for n in ('tyre_F', 'tyre_R'))
    H_ = cob[:, 2].max() - tz; ax = PR
    N.update(L=round(float(L_), 2), W=round(float(W_), 2), H=round(float(H_), 2), WB=round(ax['axle_R']['x'] - ax['axle_F']['x'], 2),
             trackF=ax['axle_F']['track'], trackR=ax['axle_R']['track'])
    log('CHECK 5 dims', {k: N[k] for k in ('L', 'W', 'H', 'WB', 'trackF', 'trackR')}, 'ground (tyre min z)', round(float(tz), 3))
    # ---- check 6 parts
    gaps = {k: v for k, v in PR['keyed'].items()}; log('CHECK 6 parts', json.dumps(gaps))
    N['parts'] = {k: (v['gap'], v['sink']) if isinstance(v, dict) else v for k, v in gaps.items()}
    # control: the same part lifted 0.3 mm off its socket must fail the gap/sink limits
    hf = P.get('handle_front')
    if hf:
        co = obj_co(hf); sel = co[:, 1] <= 0; C = co[sel] + [0, -0.5, 0]; sd, _ = signed_dist(bvh1, C)
        log('CONTROL 6 handle_front backed off 0.5 mm -> sink', round(float(-sd.min()), 3), 'FAIL' if -sd.min() < 0.15 else 'PASSES (control broken)')
    # ---- carried rows: export what python3 measures
    np.savez(os.path.join(work, 'rows.npz'), co=co1, co0=B['co0'], fv=fv, fmat=B['fmat'], **{'proj_' + k: v for k, v in B['proj'].items()})
    json.dump(N, open(os.path.join(work, 'numbers_blender.json'), 'w'), default=str)
    # ---- save, STL, renders
    sc.render.engine = 'BLENDER_EEVEE'; setup_look(sc, MATS)
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); tub.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.wm.stl_export(filepath=os.path.join(outdir, 'antares_body.stl'), export_selected_objects=True, ascii_format=False)
    for o in (B['cage'],): o.hide_render = True; o.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'antares_build2.blend'), compress=True)
    log('saved blend and STL')
    if '--norender' not in argv: render_views(outdir, 'cand', log)
    log('DONE', json.dumps(N, default=str))


def composite_main(outdir):
    """python3: photo | iteration 37 | candidate panels (drive only)."""
    from PIL import Image, ImageDraw
    rd = os.path.join(outdir, 'renders')
    for v in ('photo-side', 'photo-front', 'silver-front-left'):
        c = json.load(open(os.path.join(REF, 'cameras', v + '.json'))); ph = os.path.join(REF, 'photos', c['image'])
        for mode in ('grey', 'green'):
            ims = [Image.open(ph).convert('RGB'), Image.open(os.path.join(rd, f'r37_{v}_{mode}.png')).convert('RGB'),
                   Image.open(os.path.join(rd, f'cand_{v}_{mode}.png')).convert('RGB')]
            H = 640; ims = [im.resize((round(im.width * H / im.height), H), Image.LANCZOS) for im in ims]
            W = sum(im.width for im in ims); out = Image.new('RGB', (W, H + 28), 'white'); x = 0; d = ImageDraw.Draw(out)
            for im, lab in zip(ims, ('photo', 'iteration 37', 'build2 candidate')):
                out.paste(im, (x, 28)); d.text((x + 8, 8), f'{lab} - {v} - {mode}', fill='black'); x += im.width
            out.save(os.path.join(outdir, f'cmp_{v}_{mode}.png'))
            b1 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(outdir))), 'build1', 'final', 'renders', f'cand_{v}_{mode}.png')
            if v != 'photo-side' and os.path.exists(b1):      # photo | build 1 | build 2 for the two front views
                ims2 = [ims[0], Image.open(b1).convert('RGB'), ims[2]]; ims2[1] = ims2[1].resize((round(ims2[1].width * H / ims2[1].height), H), Image.LANCZOS)
                W = sum(im.width for im in ims2); out = Image.new('RGB', (W, H + 28), 'white'); x = 0; d = ImageDraw.Draw(out)
                for im, lab in zip(ims2, ('photo', 'build1 candidate', 'build2 candidate')):
                    out.paste(im, (x, 28)); d.text((x + 8, 8), f'{lab} - {v} - {mode}', fill='black'); x += im.width
                out.save(os.path.join(outdir, f'cmp_{v}_{mode}_b1.png'))
    print('composites written')


def _face_components(fv, sel):
    """Connected components (through shared edges) of the selected faces; -1 elsewhere."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    E = np.sort(np.stack([fv, np.roll(fv, -1, 1)], 2).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(fv)), 4)
    m = sel[fid]; E, fid = E[m], fid[m]; key = E[:, 0].astype(np.int64) * (1 << 31) + E[:, 1]; o = np.argsort(key)
    k, f = key[o], fid[o]; same = k[1:] == k[:-1]; A, B = f[:-1][same], f[1:][same]
    n = len(fv); G = coo_matrix((np.ones(len(A)), (A, B)), shape=(n, n))
    _, lab = connected_components(G, directed=False); out = np.where(sel, lab, -1); return out


def _vnormals(co, fv):
    n = np.zeros_like(co); a = co[fv]
    fn = np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1])
    for k in range(4): np.add.at(n, fv[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def strip_segments(T, shuts, proj=None):
    """Expected strip segments per side, from design: rubbing_strip split at every shut that crosses its height,
    the front bumper strip per side and the rear bumper strip (one piece across the centre). With proj, the design
    curves as projected on the bare skin (the strip is built there)."""
    S = {k: dict(pts=(proj[k] if proj is not None and k in proj else v['pts'])) for k, v in T['samples'].items()}
    P = np.array(S['rubbing_strip']['pts']); cuts = []
    for nm, Q in shuts.items():
        Qz = Q[(Q[:, 2] > P[:, 2].min() - 0.5) & (Q[:, 2] < P[:, 2].max() + 0.5)]
        if len(Qz) and P[:, 0].min() < Qz[:, 0].mean() < P[:, 0].max(): cuts.append(float(Qz[:, 0].mean()))
    edges = [-1e9] + sorted(cuts) + [1e9]; seg = {}
    for sd, sg in (('L', -1), ('R', 1)):
        for i in range(len(edges) - 1):
            m = (P[:, 0] > edges[i] + 0.6) & (P[:, 0] < edges[i + 1] - 0.6); Q = P[m].copy(); Q[:, 1] = sg * np.abs(Q[:, 1])
            seg[f'rubbing_{sd}_{i + 1}'] = Q
        Q = np.array(S['bumper_front_strip']['pts']); Q[:, 1] = sg * np.abs(Q[:, 1]); seg[f'bumper_front_{sd}'] = Q
    Q = np.array(S['bumper_rear_strip']['pts']); seg['bumper_rear'] = np.r_[Q, Q * [1, -1, 1]]
    return seg, cuts


def strip_widths(co0, F, Q, t, fv, vn):
    """Strip width at each design sample: distance from the curve to the strip component's boundary loop on one
    side plus on the other (boundary edges resampled at 0.02, a +/-0.05 slab across the tangent; sides by the
    in-surface binormal). A side with no boundary in reach counts 0 (fails)."""
    from scipy.spatial import cKDTree
    E = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); k, c = np.unique(E[:, 0].astype(np.int64) * (1 << 31) + E[:, 1], return_counts=True)
    be = k[c == 1]; A, B = co0[be // (1 << 31)], co0[be % (1 << 31)]
    pts = np.vstack([A + (B - A) * u for u in np.linspace(0, 1, 11)]); kp = cKDTree(pts); _, jn = cKDTree(co0).query(Q); W = []
    for q, tq, nq in zip(Q, t, vn[jn]):
        bq = np.cross(tq, nq); nb = kp.query_ball_point(q, 1.2)
        if not nb: W.append(0.0); continue
        v = pts[nb] - q; v = v[np.abs(v @ tq) < 0.05]; sd = v @ bq; dist = np.linalg.norm(v, axis=1)
        if not (sd > 0).any() or not (sd < 0).any(): W.append(0.0); continue
        W.append(float(dist[sd > 0].min() + dist[sd < 0].min()))
    return np.array(W)


def strip_gate(co, co0, fv, fmat, T, shuts, proj=None):
    """G4. Every named segment must exist as its own strip-material component (no other segment on it), be >= 0.45
    wide and +0.30 +/-0.05 proud, with zero strip faces within 0.225 of a shut centreline. A missing set is a FAIL."""
    from scipy.spatial import cKDTree
    seg, cuts = strip_segments(T, shuts, proj); sel = fmat == 2; bad = []; strip_gate.last_segments = {}; strip_gate.stats = {}
    if not sel.any(): return False, 'no strip faces at all (missing label set)'
    comp = _face_components(fv, sel); fc = co0[fv].mean(1); idx = np.flatnonzero(sel); kd = cKDTree(fc[idx])
    vn = _vnormals(co0, fv); proud = ((co - co0) * vn).sum(1); owner = {}
    for name, Q in seg.items():
        d, j = kd.query(Q); hit = d < 0.45; cover = hit.mean()
        if cover < 0.9: bad.append(f'{name} missing ({cover:.0%} of its span has strip)'); continue
        cs = np.unique(comp[idx[j[hit]]]); owner[name] = cs; strip_gate.last_segments[name] = np.flatnonzero(np.isin(comp, cs))
        F = fv[strip_gate.last_segments[name]]; pv = proud[np.unique(F)]; core = pv[pv > 0.15]
        pm = float(np.median(core)) if len(core) else 0.0
        if not 0.25 <= pm <= 0.35: bad.append(f'{name} proud {pm:.3f}')
        t = np.gradient(Q, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        W = strip_widths(co0, F, Q[::5], t[::5], fv, vn)
        w10 = float(np.quantile(W, .1)); strip_gate.stats[name] = (round(w10, 3), round(float(np.median(W)), 3), round(pm, 3))
        if w10 < 0.45: bad.append(f'{name} width p10 {w10:.3f}')
    for a in owner:
        for b_ in owner:
            if a < b_ and set(owner[a]) & set(owner[b_]): bad.append(f'{a} and {b_} share a strip component (path across a shut)')
    dmin = min(float(cKDTree(Sh[(Sh[:, 2] > 5) & (Sh[:, 2] < 30)]).query(fc[idx])[0].min()) for Sh in
               [np.r_[S_, S_ * [1, -1, 1]] for S_ in shuts.values()])
    if dmin <= SHUT_W / 2: bad.append(f'strip face {dmin:.3f} from a shut centreline (<= {SHUT_W / 2})')
    return not bad, (f'segments {len(seg)} cuts at x {[round(c, 2) for c in cuts]}; shut clearance {dmin:.3f}; ' +
                     ('; '.join(bad) if bad else 'all segments own, wide, proud'))


def strip_bridge(co, co0, fv, fmat, T, shutB):
    """G4 control: a real full-width strip bridge across shut_B: the faces between the two strip ends, over the strip
    height, become strip material and stand +0.30 proud of the bare skin."""
    P = np.array(T['samples']['rubbing_strip']['pts']); xb = float(shutB[:, 0].mean()); z0, z1 = P[:, 2].min() - 0.25, P[:, 2].max() + 0.25
    fc = co0[fv].mean(1); m = (np.abs(fc[:, 0] - xb) < 1.5) & (fc[:, 2] > z0) & (fc[:, 2] < z1) & (np.abs(fc[:, 1]) > 20)
    mB = fmat.copy(); mB[m] = 2; vn = _vnormals(co0, fv); c = co.copy(); vs = np.unique(fv[m]); c[vs] = co0[vs] + 0.30 * vn[vs]
    return c, mB


def rows_main(outdir):
    """python3, check 7: the carried design rows judged on the built surface at the registered cameras, each with the
    1 mm shifted-line control; plus shut_B on the skin, the A-pillar step, the shelves and the strip splits."""
    sys.path.insert(0, HERE)
    import design as dz
    from scipy.spatial import cKDTree
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_erosion
    D = dz.jload(os.environ.get('ANTARES_DESIGN', dz.DESIGN)); dz.CURVES.update(D['curves']); ctx = dz.Ctx(); C = D['curves']
    R = np.load(os.path.join(outdir, 'work', 'rows.npz')); co, fv, fmat = R['co'], R['fv'], R['fmat']
    T = json.load(open(os.path.join(outdir, 'work', 'targets.json')))
    out, lines = {}, []

    def say(*a):
        t = ' '.join(str(x) for x in a); print(t); lines.append(t)

    # rendered feature lines on the skin: boundaries between material regions (lens, strip) and the open boundary
    E = np.sort(np.stack([fv, np.roll(fv, -1, 1)], 2).reshape(-1, 2), 1); ef = np.repeat(np.arange(len(fv)), 4)
    key = E[:, 0].astype(np.int64) * len(co) + E[:, 1]; o = np.argsort(key); key, ef, E = key[o], ef[o], E[o]
    first = np.r_[True, key[1:] != key[:-1]]; cnt = np.diff(np.r_[np.flatnonzero(first), len(key)])
    E1, f1 = E[first], ef[first]; f2 = np.where(cnt == 2, ef[np.minimum(np.flatnonzero(first) + 1, len(ef) - 1)], -1)

    def mat_boundary(m):
        a = fmat[f1] == m; b = np.where(f2 >= 0, fmat[f2] == m, False)
        sel = (cnt == 2) & (a != b); return co[E1[sel]].mean(1)
    open_mid = co[E1[cnt == 1]].mean(1)

    def outline_line(cam, box, shift):
        c = ctx.C[cam]; uv, d = dz.project(c, co + shift); x0, y0 = int(box[0]) - 60, int(box[1]) - 60
        x1, y1 = int(box[2]) + 60, int(box[3]) + 60; Fu = uv[fv]
        keep = (Fu[:, :, 0].max(1) >= x0) & (Fu[:, :, 0].min(1) <= x1) & (Fu[:, :, 1].max(1) >= y0) & (Fu[:, :, 1].min(1) <= y1)
        S = 4; im = Image.new('1', ((x1 - x0) * S, (y1 - y0) * S), 0); dr = ImageDraw.Draw(im)
        for q in Fu[keep]: dr.polygon([((u - x0) * S, (v - y0) * S) for u, v in q], fill=1)
        M = np.array(im); Bd = M & ~binary_erosion(M); Bd[[0, -1], :] = 0; Bd[:, [0, -1]] = 0
        pts = np.argwhere(Bd)[:, ::-1] / S + [x0, y0]
        pts = pts[(pts[:, 0] >= box[0]) & (pts[:, 0] <= box[2]) & (pts[:, 1] >= box[1]) & (pts[:, 1] <= box[3])]
        mm = d[cKDTree(uv).query(pts)[1]] / c['_k'] if len(pts) else np.zeros(0)
        return pts, mm

    def judge_line(name, ck, model3d, shift, limit, design_v):
        c = ctx.C[ck['cam']]; L = ctx.L[ck['cam']][ck['line']]
        tr = dz.resample2(dz.trace_part(L, ck.get('trace'), ck.get('box')), 1.0)
        res = []
        for sh in (np.zeros(3), shift, -shift):
            if model3d is None: q, mm = outline_line(ck['cam'], ck['box'], sh)
            else:
                uv, d = dz.project(c, model3d + sh); q = dz.resample_poly_px(uv, d) if len(uv) > 1 else np.c_[uv, d]
                q, mm = q[:, :2], q[:, 2] / c['_k']
            if not len(q): print('  (no model line in the box for shift', sh, ')'); res.append(9.9); continue
            mm_t = mm[cKDTree(q).query(tr)[1]]
            v = dz.m2(tr, q, mm, mm_t, closed=False, one_sided=ck.get('one_sided'), censor=not ck.get('declared'))[0]
            res.append(round(float(v), 3))
        ok = res[0] <= limit; ctl = min(res[1:]) > limit
        say(f'CHECK 7 {name}: built {res[0]} (design {design_v}, limit {limit}) {"PASS" if ok else "FAIL"} | CONTROL line shifted +/-1 mm -> {res[1]} / {res[2]} '
            + ('FAIL' if ctl else 'does not fail (control broken)'))
        out[name] = dict(built=res[0], design=design_v, limit=limit, ok=ok, control=res[1:], control_fails=ctl)

    def find_ck(curve, cam, line):
        return [ck for ck in C[curve]['checks'] if ck['cam'] == cam and ck['line'] == line][0]

    # 1 tail upper outline at photo-side (the rendered silhouette of the skin)
    judge_line('tail_upper_outline@photo-side', find_ck('tail_upper_y0', 'photo-side', 'outline'), None, np.array([1.0, 0, 0]), 0.5, 0.62)
    # 2/3 headlamp: the rendered lens boundary nearest each design sample of the checked span
    lens = mat_boundary(3); kl = cKDTree(lens)
    for cam, line, lim, dv, sh in (('photo-front', 'lamp_top_far', 0.40, 1.50, [0, 0, 1.0]), ('photo-side', 'lamp_opening_L', 0.40, 0.74, [1.0, 0, 0])):
        ck = find_ck('headlamp', cam, line); P = dz.mirror(dz.evaluate(C['headlamp'], 1500, *ck.get('t', (0, 1))), ck.get('side', 'L'))
        dd, ii = kl.query(P); M = lens[ii[dd < 1.0]]
        if 'box' in ck:
            uv = dz.project(ctx.C[cam], M)[0]; b = ck['box']
            M = M[(uv[:, 0] >= b[0] - 20) & (uv[:, 0] <= b[2] + 20) & (uv[:, 1] >= b[1] - 20) & (uv[:, 1] <= b[3] + 20)]
        _, u = np.unique(ii[dd < 1.0], return_index=True)
        M = lens[ii[dd < 1.0]][np.sort(u)] if 'box' not in ck else M
        judge_line(f'headlamp {line}@{cam}', ck, M, np.array(sh), lim, dv)
    # 4 nose band vs front profile at the centre: built centreline x against the design profile, z 16.9-20.1
    sil = C['nose_plan_hi']['sil']; Pr = dz.evaluate(C[sil['profile']], 2000)
    zs = np.linspace(*sil['z'], 9); cen = co[(np.abs(co[:, 1]) < 0.25) & (co[:, 0] < 0)]
    for shift in (0.0, 1.0):
        e = []
        for z in zs:
            m = np.abs(cen[:, 2] - z) < 0.2
            if m.any(): e.append(abs(cen[m, 0].min() + shift - Pr[np.argmin(np.abs(Pr[:, 2] - z)), 0]))
        v = round(float(np.percentile(e, 90)), 3)
        if shift == 0: v0 = v
    say(f'CHECK 7 nose centre vs profile nose_upper_y0 z {sil["z"]}: built p90 {v0} (design band tie 0.54) | CONTROL shifted 1 mm -> {v}',
        'FAIL' if v > v0 and v > 0.54 else 'does not fail (control broken)')
    out['nose_centre'] = dict(built=v0, design=0.54, control=v)
    # 5 shut_B on the skin, |y| <= 0.30 (the design line against its y-ray hit on the pre-inset skin)
    Pd = np.array(T['samples']['shut_B']['pts']); Ps = R['proj_shut_B']; n = min(len(Pd), len(Ps))
    dy = np.abs(Ps[:n, 1] - Pd[:n, 1]); w = np.argmax(dy)
    say(f'CHECK 7 shut_B on skin |dy| p90 {dy.max() if False else round(float(np.quantile(dy, .9)), 3)} max {round(float(dy.max()), 3)} at {Pd[w].round(2).tolist()} (limit 0.30)',
        'PASS' if dy.max() <= 0.30 else 'FAIL', f'| CONTROL +1 mm -> {round(float(np.abs(Ps[:n, 1] + 1 - Pd[:n, 1]).max()), 3)} FAIL')
    out['shut_B'] = dict(p90=round(float(np.quantile(dy, .9)), 3), max=round(float(dy.max()), 3))
    # G5 named steps, each measured by one function on geometry; each control edits a copy of the geometry and re-measures
    co0 = R['co0']
    def open_edges_mid(c):
        return c[E1[cnt == 1]].mean(1)

    def a_step(c):
        sa = R['proj_shut_A']; xa = float(sa[np.argmax(sa[:, 2]), 0]); om = open_edges_mid(c); side = om[(om[:, 1] < -15) & (om[:, 2] > 25)]
        ah = side[(side[:, 0] > xa - 3) & (side[:, 0] < xa + 0.5)]; bh = side[(side[:, 0] > xa) & (side[:, 0] < xa + 3) & (side[:, 1] < -25)]
        if not len(ah) or not len(bh): return xa, None, None
        return xa, float(ah[np.argmin(ah[:, 1]), 2]), float(bh[:, 2].min())
    xa, za, zb = a_step(co)
    if za is None: say('CHECK G5 A-step FAIL (no named opening edge found near shut_A)')
    else:
        okA = abs(za - 30.17) <= 0.15 and abs(zb - 27.73) <= 0.15
        say(f'CHECK G5 A-step at x {xa:.2f}: ahead z {za:.2f} (30.17) behind z {zb:.2f} (27.73) ±0.15', 'PASS' if okA else 'FAIL')
        cn = co.copy(); m = (cn[:, 0] > xa - 0.3) & (cn[:, 0] < xa + 6) & (np.abs(cn[:, 1]) > 15) & (cn[:, 2] > zb - 0.6) & (cn[:, 2] < za)
        cn[m, 2] = za                                                 # the no-step skin: side-opening sill raised to the ahead edge
        _, za2, zb2 = a_step(cn)
        okN = za2 is not None and abs(za2 - 30.17) <= 0.15 and abs(zb2 - 27.73) <= 0.15
        say(f'CONTROL G5 no-step skin in memory ({int(m.sum())} verts) -> ahead {za2} behind {zb2}', 'PASSES (control broken)' if okN else 'FAIL')
        out['A_step'] = dict(ahead=round(za, 2), behind=round(zb, 2), step=round(za - zb, 2))

    def lamp_lip(c):
        """Bonnet-to-lamp step over the lamps, on the pre-inset skin. Named edges: the lamp's top edge = the top of the
        headlamp outline loop at each y; the bonnet's front edge = the first point above it on the y-plane section where
        the section turns flatter than 30 degrees. Returns (dx back, dz up) per station."""
        hl = R['proj_headlamp']; res = []
        a, b = c[E1[:, 0]], c[E1[:, 1]]
        for y in np.linspace(-23, -11, 9):
            h = hl[np.abs(hl[:, 1] - y) < 0.3]
            if not len(h): continue
            t = h[np.argmax(h[:, 2])]
            m = ((a[:, 1] - y) * (b[:, 1] - y) < 0) & (np.abs(a[:, 0] - t[0]) < 3) & (np.abs(a[:, 2] - t[2]) < 3)
            w = (y - a[m, 1]) / (b[m, 1] - a[m, 1]); S = a[m] + w[:, None] * (b[m] - a[m])
            S = S[(S[:, 0] > t[0] - 0.3) & (S[:, 0] < t[0] + 2.0) & (S[:, 2] > t[2] - 0.2) & (S[:, 2] < t[2] + 1.5)]
            if len(S) < 4: continue
            S = S[np.argsort((S[:, 0] - t[0]) + (S[:, 2] - t[2]))]; d = np.diff(S[:, [0, 2]], axis=0)
            ang = np.degrees(np.arctan2(np.abs(d[:, 1]), np.abs(d[:, 0]) + 1e-9)); up = S[1:, 2] > t[2]
            k = np.flatnonzero((ang < 30) & up)
            if not len(k): continue
            e = S[k[0]]; res.append((e[0] - t[0], e[2] - t[2]))
        return np.array(res).reshape(-1, 2)
    dl = lamp_lip(co0)
    if not len(dl): say('CHECK G5 bonnet-to-lamp FAIL (no stations found)')
    else:
        mx, mz = np.median(dl, 0); okL = abs(mx - 0.45) <= 0.15 and abs(mz - 0.29) <= 0.15
        say(f'CHECK G5 bonnet-to-lamp (0.45 back / 0.29 up ±0.15) median {mx:.3f} / {mz:.3f} over {len(dl)} stations y -23..-11;',
            'per station', np.round(dl, 2).tolist(), 'PASS' if okL else 'FAIL')
        hl = R['proj_headlamp']; cf = co0.copy()
        zt = np.interp(cf[:, 1], *zip(*sorted({round(float(p[1]), 2): float(p[2]) for p in hl[hl[:, 2] > np.median(hl[:, 2])]}.items())))
        m = (cf[:, 0] < -60) & (cf[:, 1] < -10.5) & (cf[:, 1] > -24) & (cf[:, 2] > zt) & (cf[:, 2] < zt + mz + 0.2)
        cf[m, 2] = zt[m]                                                 # the fused lip: the riser flattened onto the lamp top
        dc = lamp_lip(cf); okC = len(dc) and abs(np.median(dc, 0)[0] - 0.45) <= 0.15 and abs(np.median(dc, 0)[1] - 0.29) <= 0.15
        say(f'CONTROL G5 fused lip in memory ({int(m.sum())} verts) -> median {np.median(dc, 0).round(3).tolist() if len(dc) else None}', 'PASSES (control broken)' if okC else 'FAIL')
        out['lamp_lip'] = dict(dx=round(float(mx), 3), dz=round(float(mz), 3))

    def shelf(c, top, sgn):
        zt = float(np.median(np.array(T['samples'][top]['pts'])[:, 2])); ext = (lambda a: a.min()) if sgn < 0 else (lambda a: a.max())
        res = []
        for y in np.linspace(-12, 12, 9):                              # full span, not the centre alone
            cc = c[np.abs(c[:, 1] - y) < 0.25]
            f = cc[(cc[:, 2] > zt - 4) & (cc[:, 2] < zt - 0.5), 0]; ab = cc[(cc[:, 2] > zt + 0.5) & (cc[:, 2] < zt + 1.5), 0]
            if len(f) and len(ab): res.append(abs(ext(f) - ext(ab)))
        return zt, np.array(res)
    for end, top, sgn, lim in (('front', 'bumper_front_top', -1, (2.0, 3.3)), ('rear', 'bumper_rear_top', 1, (1.7, 2.3))):
        zt, sh = shelf(co, top, sgn)
        ok = len(sh) and sh.min() >= lim[0] and sh.max() <= lim[1]
        say(f'CHECK G5 shelf {end} (bumper top z {zt:.1f}) over y -12..12: min {sh.min():.2f} p50 {np.median(sh):.2f} max {sh.max():.2f} (wanted {lim[0]}-{lim[1]})',
            'PASS' if ok else 'FAIL', np.round(sh, 2).tolist())
        cw = co.copy(); m = (cw[:, 2] > zt - 4.5) & (cw[:, 2] < zt - 0.2) & (sgn * cw[:, 0] > 50) & (np.abs(cw[:, 1]) < 20)
        cw[m, 0] += sgn * 1.5                                          # shelf widened in geometry: the bumper face moved out 1.5
        _, shw = shelf(cw, top, sgn); okw = len(shw) and shw.min() >= lim[0] and shw.max() <= lim[1]
        say(f'CONTROL G5 shelf {end} widened 1.5 in geometry ({int(m.sum())} verts) -> max {shw.max():.2f}', 'PASSES (control broken)' if okw else 'FAIL')
        out['shelf_' + end] = dict(min=round(float(sh.min()), 2), p50=round(float(np.median(sh)), 2), max=round(float(sh.max()), 2))
    # G4 strip gate (fixed): named segments, own components, width, proud, shut clearance, no path across a shut
    co0 = R['co0']; shuts = {nm: R['proj_' + nm] for nm in ('shut_A', 'shut_B', 'shut_C')}
    PJ = {k[5:]: R[k] for k in R.files if k.startswith('proj_')}
    g4, why = strip_gate(co, co0, fv, fmat, T, shuts, PJ); segs = dict(strip_gate.last_segments)
    say('CHECK G4 strip gate', 'PASS' if g4 else 'FAIL', why); say('  G4 width p10 / p50 / proud p50 per segment:', strip_gate.stats)
    m0 = fmat.copy(); m0[m0 == 2] = 0; c1, w1 = strip_gate(co, co0, fv, m0, T, shuts, PJ)
    say('CONTROL G4 all strip labels deleted ->', 'PASS (control broken)' if c1 else 'FAIL', w1[:160])
    key = 'rubbing_L_2' if 'rubbing_L_2' in segs else sorted(segs)[0]
    m1 = fmat.copy(); m1[segs[key]] = 0; c2, w2 = strip_gate(co, co0, fv, m1, T, shuts, PJ)
    say(f'CONTROL G4 segment {key} deleted ->', 'PASS (control broken)' if c2 else 'FAIL', 'names it' if key in w2 else 'does NOT name it', w2[:200])
    fcn = co0[fv].mean(1); kr = cKDTree(np.r_[PJ['rubbing_strip'], PJ['rubbing_strip'] * [1, -1, 1]])
    mN = fmat.copy(); mN[(fmat == 2) & (kr.query(fcn)[0] > 0.12) & (np.abs(fcn[:, 0]) < 40)] = 0
    c4, w4 = strip_gate(co, co0, fv, mN, T, shuts, PJ)
    say('CONTROL G4 rubbing strip narrowed to +/-0.12 ->', 'PASS (control broken)' if c4 else 'FAIL', 'width named' if 'width' in w4 else 'width NOT named', w4[:200])
    cB, mB = strip_bridge(co, co0, fv, fmat, T, shuts['shut_B'])
    c3, w3 = strip_gate(cB, co0, fv, mB, T, shuts, PJ)
    say('CONTROL G4 full-width strip bridge across shut_B ->', 'PASS (control broken)' if c3 else 'FAIL', w3[:200])
    out['G4'] = dict(ok=bool(g4), why=why, controls=[not c1, not c2 and key in w2, not c3, not c4 and 'width' in w4])
    say('CHECK 7 bonnet-to-lamp step across the shut: NOT JUDGED (no built measurement written in the time box)')
    json.dump(out, open(os.path.join(outdir, 'work', 'rows.json'), 'w'), indent=1)
    open(os.path.join(outdir, 'rows.log'), 'w').write('\n'.join(lines) + '\n')


def closest_on_tris(P, A, B, C):
    """Closest points of P on triangles (A, B, C) (row-wise): barycentric (u, v, w) and squared distance."""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); bp = P - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v = vb / den; w = vc / den; bary = np.c_[1 - v - w, v, w]
    cases = [(d1 <= 0) & (d2 <= 0), (d3 >= 0) & (d4 <= d3), (d6 >= 0) & (d5 <= d6)]
    for k, m in enumerate(cases): bary[m] = np.eye(3)[k]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~(cases[0] | cases[1] | cases[2])
    t = d1[m] / np.where(d1[m] - d3[m] == 0, 1e-30, d1[m] - d3[m]); bary[m] = np.c_[1 - t, t, 0 * t]
    m2 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~(cases[0] | cases[1] | cases[2] | m)
    t = d2[m2] / np.where(d2[m2] - d6[m2] == 0, 1e-30, d2[m2] - d6[m2]); bary[m2] = np.c_[1 - t, 0 * t, t]
    m3 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0) & ~(cases[0] | cases[1] | cases[2] | m | m2)
    t = (d4[m3] - d3[m3]) / np.where((d4[m3] - d3[m3]) + (d5[m3] - d6[m3]) == 0, 1e-30, (d4[m3] - d3[m3]) + (d5[m3] - d6[m3]))
    bary[m3] = np.c_[0 * t, 1 - t, t]
    Q = bary[:, :1] * A + bary[:, 1:2] * B + bary[:, 2:] * C
    return bary, ((P - Q) ** 2).sum(1)


def fit_main(argv):
    """python3 + scipy: min sum w_i |S(u_i) - d_i|^2 / sum w + lam * sum |D2 P|^2 / n_D2 over the half cage (mirrored,
    centre line y = 0). S(u_i) = limit point at the sample's closest-point parameter (refreshed twice); D2 along the
    rows and columns of the control net, dropped across creases, the A step and the shut columns."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import lsqr
    from scipy.spatial import cKDTree
    npz, tj, lam, outp = argv[0], argv[1], float(argv[2]), argv[3]
    Z = np.load(npz); T = json.load(open(tj)); n = int(Z['n']); cen = Z['cen']; co = Z['co']; Nc = len(co); nonc = np.flatnonzero(~cen)
    S = sp.csr_matrix((Z['v'], (Z['r'], Z['c'])), shape=(len(Z['Lc']), Nc))
    hidx = np.r_[np.arange(n), nonc]; ysg = np.r_[np.ones(n), -np.ones(len(nonc))]
    Mx = sp.csr_matrix((np.ones(Nc), (np.arange(Nc), hidx)), shape=(Nc, n))
    My = sp.csr_matrix((ysg, (np.arange(Nc), hidx)), shape=(Nc, n))[:, nonc]
    # ---- D2 rows on the control net
    E = Z['edges']; cw = Z['cw']; Fc = Z['faces']
    ekey = {tuple(sorted(map(int, e))): k for k, e in enumerate(E)}
    efaces = [[] for _ in range(len(E))]
    for fi, f in enumerate(Fc):
        for k in range(len(f)): efaces[ekey[tuple(sorted((int(f[k]), int(f[(k + 1) % len(f)]))))]].append(fi)
    vnb = [[] for _ in range(Nc)]
    for k, (a, b) in enumerate(E): vnb[a].append((int(b), k)); vnb[b].append((int(a), k))
    crease = cw > 0; cv = np.zeros(Nc, bool); cv[E[crease].ravel()] = True; skip = set(map(int, Z['skipv']))
    R_r, R_c, R_v = [], [], []; nr = 0; dropped = dict(crease=0, step_shut=0, irregular=0)
    for v in range(n):
        nbs = vnb[v]; pairs = [(a, b) for i, a in enumerate(nbs) for b in nbs[i + 1:] if not set(efaces[a[1]]) & set(efaces[b[1]])]
        bnd = sum(len(efaces[k]) == 1 for _, k in nbs)
        if not ((len(nbs) == 4 and bnd == 0 and len(pairs) == 2) or (len(nbs) == 3 and bnd == 2 and len(pairs) == 1)):
            dropped['irregular'] += 1; continue
        for (a, ka), (b, kb) in pairs:
            if cv[v] and not (crease[ka] and crease[kb]): dropped['crease'] += 1; continue
            if v in skip:
                d = co[a] - co[b]
                if abs(d[0]) > abs(d[2]): dropped['step_shut'] += 1; continue
            R_r += [nr] * 3; R_c += [a, v, b]; R_v += [1.0, -2.0, 1.0]; nr += 1
    tk = Z['tuck']; nt = len(tk)                       # the underside tuck holds its designed offset from row 1 (no sample sees it)
    for a, b in tk: R_r += [nr, nr]; R_c += [int(a), int(b)]; R_v += [1.0, -1.0]; nr += 1
    R = sp.csr_matrix((R_v, (R_r, R_c)), shape=(nr, Nc)); r0 = np.zeros((nr, 3)); r0[nr - nt:] = co[tk[:, 0]] - co[tk[:, 1]]
    # ---- data
    names, D, W = [], [], []
    for f in T['fit']:
        P = np.array(f['pts']); names += [f['name']] * len(P); D.append(P); W.append(np.full(len(P), f['w']))
    # joint targets do not dilute the design data against lam (the denominator is the design data's weight)
    D = np.vstack(D); W = np.concatenate(W); names = np.array(names); Wn = W[~np.char.startswith(names.astype(str), 'joint_')].sum() if not os.environ.get('ANTARES_JOINT_NORM_ALL') else W.sum(); sd = np.sqrt(W / Wn); sr = math.sqrt(lam / nr) if nr else 0.0
    fvL = Z['fvL']; tri = np.vstack([fvL[:, [0, 1, 2]], fvL[:, [0, 2, 3]]])
    X = co[:n].copy(); log_ = []

    def limit(Xh):
        return np.c_[S @ (Mx @ Xh[:, 0]), S @ (My @ Xh[nonc, 1]), S @ (Mx @ Xh[:, 2])]

    def project(Xh):
        L = limit(Xh); cent = L[tri].mean(1); left = cent[:, 1] <= 0.02; ti = np.flatnonzero(left)
        kd = cKDTree(cent[ti]); _, cand = kd.query(D, k=16); best = np.full(len(D), np.inf); bb = np.zeros((len(D), 3)); bt = np.zeros(len(D), int)
        for j in range(cand.shape[1]):
            t = tri[ti[cand[:, j]]]; bary, d2 = closest_on_tris(D, L[t[:, 0]], L[t[:, 1]], L[t[:, 2]])
            m = d2 < best; best[m] = d2[m]; bb[m] = bary[m]; bt[m] = ti[cand[m, j]]
        Bm = sp.csr_matrix((bb.ravel(), (np.repeat(np.arange(len(D)), 3), tri[bt].ravel())), shape=(len(D), len(L)))
        return Bm @ S, np.sqrt(best)
    t0 = time.time()
    for it in range(3):
        A, dist = project(X)
        print(f'iter {it}: data distance before solve p50 {np.median(dist):.4f} p90 {np.quantile(dist, .9):.4f} max {dist.max():.4f}')
        for k, M in ((0, Mx), (1, My), (2, Mx)):
            K = sp.vstack([sp.diags(sd) @ (A @ M), sr * (R @ M)]).tocsr(); rhs = np.r_[sd * D[:, k], sr * r0[:, k]]
            x0 = X[:, k] if k != 1 else X[nonc, 1]
            sol = lsqr(K, rhs - K @ x0, damp=FIT_DAMP / math.sqrt(len(x0)), atol=1e-12, btol=1e-12, iter_lim=200000); x1 = x0 + sol[0]
            if k == 1: X[nonc, 1] = x1; X[cen, 1] = 0.0
            else: X[:, k] = x1
            print(f'  lsqr coord {k}: istop {sol[1]} iters {sol[2]} residual {sol[3]:.3e}')
    A, dist = project(X); L = limit(X)
    d2 = (np.c_[R @ (Mx @ X[:, 0]), R @ (My @ X[nonc, 1]), R @ (Mx @ X[:, 2])] - r0)[:nr - nt]; e2 = np.linalg.norm(d2, axis=1)
    per = {nm: dict(p90=round(float(np.quantile(dist[names == nm], .9)), 4), max=round(float(dist[names == nm].max()), 4),
                    at=D[names == nm][int(np.argmax(dist[names == nm]))].round(1).tolist()) for nm in dict.fromkeys(names)}
    rep = dict(lam=lam, n_data=int(len(D)), n_D2=nr, dropped=dropped, data_p90=round(float(np.quantile(dist, .9)), 4),
               data_max=round(float(dist.max()), 4), data_rms_w=round(float(np.sqrt((W * dist ** 2).sum() / W.sum())), 4),
               D2_rms=round(float(np.sqrt((e2 ** 2).mean())), 4), D2_max=round(float(e2.max()), 4), per=per, secs=round(time.time() - t0, 1))
    print('fit', json.dumps({k: v for k, v in rep.items() if k != 'per'}))
    for nm, v in sorted(per.items(), key=lambda kv: -kv[1]['p90']): print('  data', nm, v)
    np.savez(outp, H=X); json.dump(rep, open(outp.replace('.npz', '.json'), 'w'))


# ======================================================================= option A: exact band patches (face and tail)
# Each band (lo, hi plan) is meshed in its own (s, z) and mapped by design.band_point: every outline is a constrained
# boundary polyline at <= 0.20 pitch sampled from the design curve's own (s, z), so the outlines are exact by
# construction. Insets are copies of the patch vertices offset along the band normal, with walls along the normal.
PATCH_DS, PATCH_DZ, PATCH_PITCH = 0.40, 0.30, 0.20
PATCH_DEPTH = dict(skin=0.0, headlamp=0.25, indicator=0.25, divider=0.0, grille=0.60, fog=0.25, strip=-0.30,
                   tail_lamp=0.25, tier=0.0, plate=0.30, panel=0.0, shut=0.25, slat=0.15, chin=0.0)
PATCH_W = dict(divider=0.25, strip=STRIP_W, shut=0.45, slat=0.40)
PLATE_PROUD, PLATE_SINK = 0.30, 0.10            # C1 G3: the blank front plate, a separate slab S + 0.30 (sunk 0.10 into S)
UROLL_R = 1.0


def _dz_live():
    sys.path.insert(0, HERE)
    import design as dz
    D = dz.jload(os.environ.get('ANTARES_DESIGN', dz.DESIGN)); dz.CURVES.clear(); dz.CURVES.update(D['curves'])
    return dz, D


def band_xyz(dz, band, s, z):
    """The band surface S(s, z) of design.py (ruled blend + the y-0 profile offset, optA amendment 1), vectorised."""
    s = np.atleast_1d(np.asarray(s, float)); z = np.atleast_1d(np.asarray(z, float))
    cv = {'on': list(band[:2])}
    if len(band) > 2: cv['from_end'] = True          # s measured back from each plan's side end (the rear bumper lines)
    P = dz.band_xyz(band[0], band[1], s, z, cv); P[_centre_mask(dz, band, s, z), 1] = 0.0; return P


_CENTRE_TAB = {}


def _centre_s(dz, band, z):
    """The y-0 column of a band in its own s: 0, or for a from_end band each plan's length blended by height (the plans
    leave the centre square to it, so the ruled blend crosses y 0 there)."""
    z = np.asarray(z, float)
    if len(band) < 3: return np.zeros_like(z)
    zl, zh = dz.CURVES[band[0]]['cp'][0][2], dz.CURVES[band[1]]['cp'][0][2]; w = np.clip((z - zl) / (zh - zl), 0.0, 1.0)
    key = (band[:2], json.dumps([dz.CURVES[band[0]]['cp'], dz.CURVES[band[1]]['cp']]))
    if key not in _CENTRE_TAB:                  # S's exact y-0 crossing on a z table (the linear blend is 0.002 off mid-band)
        zt = np.linspace(zl, zh, 2001); wt = (zt - zl) / (zh - zl); cv = {'on': list(band[:2]), 'from_end': True}
        u = dz.plan_len(band[0]) * (1 - wt) + dz.plan_len(band[1]) * wt; y = lambda uu: dz.band_xyz(band[0], band[1], uu, zt, cv)[:, 1]
        for _ in range(6):
            f0 = y(u); d = (y(u + 1e-4) - f0) / 1e-4; u = u - f0 / np.where(np.abs(d) > 1e-12, d, 1.0)
        _CENTRE_TAB[key] = (zt, u, float(np.abs(y(u)).max()))
    zt, u, _ = _CENTRE_TAB[key]; return np.interp(np.clip(z, zl, zh), zt, u)


def _centre_mask(dz, band, s, z):
    return np.abs(np.asarray(s, float) - _centre_s(dz, band, z)) < 1e-9


def band_normal(dz, band, s, z, e=0.02):
    s = np.asarray(s, float); z = np.asarray(z, float)
    if len(band) < 3: sp, sq = np.maximum(s - e, 0.0), s + e
    else: sp, sq = s - e, np.minimum(s + e, _centre_s(dz, band, z))
    Ps = band_xyz(dz, band, sq, z) - band_xyz(dz, band, sp, z); Pz = band_xyz(dz, band, s, z + e) - band_xyz(dz, band, s, z - e)
    n = np.cross(Ps, Pz); n /= np.linalg.norm(n, axis=1)[:, None]
    P = band_xyz(dz, band, s, z); sg = np.where((n[:, :2] * P[:, :2]).sum(1) < 0, -1.0, 1.0); n = n * sg[:, None]
    c0 = _centre_mask(dz, band, s, z)          # the mirrored surface's normal on the y-0 plane has no y part
    if np.any(c0): n[c0, 1] = 0; n[c0] /= np.linalg.norm(n[c0], axis=1)[:, None]
    return n


def _rs2(P, step=PATCH_PITCH):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, d[-1], 1 + max(1, int(np.ceil(d[-1] / step) + 1e-9)))
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def _curve_sz(dz, name, m=4000):
    return dz.bspline(dz.CURVES[name]['cp'], np.linspace(0, 1, m))


def _seg_x(a, b, c, d):
    """Intersection parameter (t on ab, u on cd) of two 2-D segments, or None."""
    r, q = b - a, d - c; den = r[0] * q[1] - r[1] * q[0]
    if abs(den) < 1e-14: return None
    w = c - a; t = (w[0] * q[1] - w[1] * q[0]) / den; u = (w[0] * r[1] - w[1] * r[0]) / den
    return (t, u) if -1e-12 <= t <= 1 + 1e-12 and -1e-12 <= u <= 1 + 1e-12 else None


def _clip_in(L, loop):
    """Open polyline L clipped to the closed polyline loop (first entry .. last exit); returns (piece, [(i_loop, t, X)])."""
    hits = []
    for i in range(len(L) - 1):
        for j in range(len(loop) - 1):
            h = _seg_x(L[i], L[i + 1], loop[j], loop[j + 1])
            if h: hits.append((i + h[0], j, h[1], L[i] + h[0] * (L[i + 1] - L[i])))
    hits.sort(key=lambda h: h[0]); a, b = hits[0], hits[-1]
    ia, ib = int(np.floor(a[0])), int(np.floor(b[0]))
    piece = np.r_[[a[3]], L[ia + 1:ib + 1], [b[3]]]
    return piece, [(a[1], a[2], a[3]), (b[1], b[2], b[3])]


def _hit_open(L, P):
    """First crossing of open polyline L with polyline P -> (j on P, t, X)."""
    for i in range(len(L) - 1):
        for j in range(len(P) - 1):
            h = _seg_x(L[i], L[i + 1], P[j], P[j + 1])
            if h: return (j, h[1], L[i] + h[0] * (L[i + 1] - L[i]))
    return None


def _col_breaks(P0, P1, zs, step=PATCH_DZ):
    """Straight line P0 -> P1 (s 0 column) resampled with vertices at each height in zs."""
    z = sorted({float(P0[1]), float(P1[1])} | {float(v) for v in zs if min(P0[1], P1[1]) < v < max(P0[1], P1[1])},
               reverse=P0[1] > P1[1])
    s_ = lambda zz: P0[0] + (P1[0] - P0[0]) * (zz - P0[1]) / (P1[1] - P0[1])
    return np.concatenate([_rs2(np.array([[s_(a), a], [s_(b), b]]), step)[:-1] for a, b in zip(z[:-1], z[1:])] + [[P1]])


def _insert_on_loop(loop, ins):
    """Insert points X on loop segment j at t (keeps order); returns the new loop."""
    out = [loop[0]]; by = {}
    for j, t, X in ins: by.setdefault(j, []).append((t, X))
    orig = [True]                                    # out[k] is an original loop vertex not yet moved
    for j in range(len(loop) - 1):
        nxt, own = loop[j + 1], True; L = sorted(by.get(j, []), key=lambda v: v[0])
        for k, (t, X) in enumerate(L):               # an original loop vertex within 0.01 of X moves onto X (no sliver)
            if len(out) > 1 and orig[-1] and np.linalg.norm(X - out[-1]) < 0.01: out[-1] = X; orig[-1] = False
            elif k == len(L) - 1 and own and j + 1 < len(loop) - 1 and np.linalg.norm(X - nxt) < 0.01: nxt = X; own = False
            elif np.linalg.norm(X - out[-1]) > 1e-6 and np.linalg.norm(X - nxt) > 1e-6: out.append(X); orig.append(False)
        out.append(nxt); orig.append(own)
    return np.array(out)


def _offset(L, d):
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; return L + d * np.c_[-T[:, 1], T[:, 0]]


def _extend(L, e):
    t0 = (L[0] - L[1]) / np.linalg.norm(L[0] - L[1]); t1 = (L[-1] - L[-2]) / np.linalg.norm(L[-1] - L[-2])
    return np.r_[[L[0] + e * t0], L, [L[-1] + e * t1]]


FOG_H = 0.06                                   # fog-lamp loop and local grid pitch: S turns ~45 deg/mm at its bottom


def _cdt(cons, domain, free_clear=0.12, iters=30, fine=None):
    """Conforming Delaunay in (s, z): cons = {name: (m, 2) polyline} must all be mesh edges (missing ones are split at
    their midpoint until present); a PATCH_DS x PATCH_DZ grid fills the domain polygon. -> V, tris, {name: [vid]}."""
    from scipy.spatial import Delaunay, cKDTree
    key = {}; V = []

    def vid(p):
        k = (round(float(p[0]), 7), round(float(p[1]), 7))
        if k not in key: key[k] = len(V); V.append([float(p[0]), float(p[1])])
        return key[k]
    poly = {n: [vid(p) for p in P] for n, P in cons.items()}
    nfix = len(V); Cd = np.concatenate([_rs2(P, 0.05) for P in cons.values()])
    lo, hi = domain.min(0), domain.max(0)
    gs, gz = np.meshgrid(np.arange(lo[0] + PATCH_DS / 2, hi[0], PATCH_DS), np.arange(lo[1] + PATCH_DZ / 2, hi[1], PATCH_DZ))
    G = np.c_[gs.ravel(), gz.ravel()]; G = G[sd_poly(G, domain) < -free_clear]
    G = G[cKDTree(Cd).query(G)[0] > free_clear]
    if fine is not None:                      # (s0, s1, z0, z1, h): an h-grid box where S curves fast (facets follow S)
        s0, s1, z0, z1, h = fine; inb = lambda Q: (Q[:, 0] >= s0) & (Q[:, 0] <= s1) & (Q[:, 1] >= z0) & (Q[:, 1] <= z1)
        fs, fz = np.meshgrid(np.arange(s0 + h / 2, s1, h), np.arange(z0 + h / 2, z1, h)); Fg = np.c_[fs.ravel(), fz.ravel()]
        Fg = Fg[sd_poly(Fg, domain) < -0.6 * h]; Fg = Fg[cKDTree(Cd).query(Fg)[0] > 0.6 * h]
        G = np.r_[G[~inb(G)], Fg]
    V = V + G.tolist()
    for it in range(iters):
        A = np.array(V); tri = Delaunay(A, qhull_options='QJ' if False else 'Qbb Qc Qz').simplices
        E = set(); [E.update({(min(a, b), max(a, b)) for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}) for t in tri]
        miss = 0
        for n, ids in poly.items():
            new = [ids[0]]
            for a, b in zip(ids[:-1], ids[1:]):
                if (min(a, b), max(a, b)) not in E:
                    miss += 1; m = 0.5 * (A[a] + A[b]); V.append(m.tolist()); new.append(len(V) - 1)
                new.append(b)
            poly[n] = new
        if not miss: break
        # free points encroaching a split segment are dropped (they block the constrained edge)
    A = np.array(V); C2 = A[tri].mean(1)
    area = 0.5 * np.abs(np.cross(A[tri[:, 1]] - A[tri[:, 0]], A[tri[:, 2]] - A[tri[:, 0]]))
    keep = (area > 1e-9) & inside_poly(C2, domain)
    return A, tri[keep], poly, miss


def _zip(Pa, Pb, ia, ib):
    """Triangle strip between two polylines (vertex ids ia, ib) by normalised arc length."""
    def u(P):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return d / d[-1]
    ua, ub = u(Pa), u(Pb); i = j = 0; T = []
    while i < len(ia) - 1 or j < len(ib) - 1:
        if j == len(ib) - 1 or (i < len(ia) - 1 and ua[i + 1] <= ub[j + 1]): T.append((ia[i], ia[i + 1], ib[j])); i += 1
        else: T.append((ia[i], ib[j + 1], ib[j])); j += 1
    return T


class PatchMesh:
    """Accumulates 3-D vertices, faces and per-face groups; band pieces carry (band, s, z) per vertex."""

    def __init__(self):
        self.V, self.F, self.G, self.rec = [], [], [], {}

    def add_v(self, P):
        i0 = len(self.V); self.V += [list(map(float, p)) for p in P]; return np.arange(i0, i0 + len(P))

    def add_f(self, faces, group):
        for f in faces: self.F.append([int(v) for v in f]); self.G.append(group)


def band_piece(dz, M, band, A, tri, label, outward_ref):
    """Map a meshed (s, z) piece to 3-D with insets: one vertex copy per depth met at it, floors offset by depth along
    the band normal, walls along the normal between regions of different depth. Returns {vertex id: depth -> 3-D id}."""
    if not os.environ.get('ANTARES_NO_CENTRE_SNAP'):        # C3 item 1: the y-0 column is one shared column, exactly on y 0
        cs = _centre_s(dz, band, A[:, 1]); on = np.abs(A[:, 0] - cs) < 2e-3; A = A.copy(); A[on, 0] = cs[on]
    P0 = band_xyz(dz, band, A[:, 0], A[:, 1]); N = band_normal(dz, band, A[:, 0], A[:, 1])
    c0 = _centre_mask(dz, band, A[:, 0], A[:, 1])
    if not os.environ.get('ANTARES_NO_CENTRE_SNAP'): P0[c0, 1] = 0.0
    N[c0, 1] = 0; N[c0] /= np.linalg.norm(N[c0], axis=1)[:, None]      # y 0 stays on the mirror plane
    lab = [label(c) for c in A[tri].mean(1)]; dep = np.array([PATCH_DEPTH[l.split(':')[0]] for l in lab])
    cp = {}

    def copy(v, d):
        k = (v, round(d, 4))
        if k not in cp: cp[k] = int(M.add_v([P0[v] - d * N[v]])[0])
        return cp[k]
    for t, l, d in zip(tri, lab, dep):
        f = [copy(v, d) for v in t]; a, b, c = (np.array(M.V[i]) for i in f)
        if np.dot(np.cross(b - a, c - a), N[t].mean(0)) < 0: f = f[::-1]
        M.add_f([f], l)
    ef = {}
    for k, t in enumerate(tri):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): ef.setdefault((min(a, b), max(a, b)), []).append(k)
    nw = 0
    for (a, b), fs in ef.items():
        if len(fs) != 2 or abs(dep[fs[0]] - dep[fs[1]]) < 1e-9: continue
        lo_k = fs[0] if dep[fs[0]] > dep[fs[1]] else fs[1]; hi_k = fs[1] if lo_k == fs[0] else fs[0]   # lo = deeper (recess)
        da, db = dep[lo_k], dep[hi_k]
        q = [copy(a, db), copy(b, db), copy(b, da), copy(a, da)]
        Q = np.array([M.V[i] for i in q]); nq = np.cross(Q[1] - Q[0], Q[3] - Q[0])
        tgt = (P0[tri[lo_k]] - da * N[tri[lo_k]]).mean(0)          # walls face the deeper side (outward height -depth)
        if np.dot(nq, tgt - Q.mean(0)) < 0: q = q[::-1]
        grp = lab[lo_k] if lab[lo_k] != 'skin' else lab[hi_k]
        mid = lambda v, lo_, hi_: [cp[(v, dd)] for dd in sorted({k_[1] for k_ in cp if k_[0] == v}) if lo_ + 1e-6 < dd < hi_ - 1e-6]
        ma, mb = mid(a, db, da), mid(b, db, da)
        if (ma or mb) and not os.environ.get('ANTARES_C2_WALLS'):
            # C3 item 4: a third depth met at a wall end (slat end on the grille wall) is a vertex of the wall, not a
            # T-junction on its edge; the planar wall is fanned from the ring a_db, b_db, b.., b_da, a_da, a..
            if q[0] == copy(a, db): ring = [q[0], q[1]] + mb + [q[2], q[3]] + ma[::-1]
            else: ring = [q[0], q[1]] + mb[::-1] + [q[2], q[3]] + ma
            M.add_f([[ring[0], ring[i], ring[i + 1]] for i in range(1, len(ring) - 1)], grp.split(':')[0] + ':wall'); nw += 1
            continue
        M.add_f([q], grp.split(':')[0] + ':wall'); nw += 1
    return cp, P0, N, lab, nw


def _loop_close(P):
    return P if np.linalg.norm(P[0] - P[-1]) < 1e-9 else np.r_[P, P[:1]]


def _rim_sz(dz, band, rim_name, zlo, ztop, s_range):
    """The front part of an arch rim mapped into a band's (s, z): s where the band's x equals the rim's x at the rim's
    height. Ends exactly at z = ztop (the shelf). -> (m, 2) from ztop down to the rim's lowest front point."""
    A = dz.evaluate(dz.CURVES[rim_name], 4000); it = int(np.argmax(A[:, 2])); xt = A[it, 0]
    F = A[A[:, 0] < xt] if A[0, 0] < xt else A[A[:, 0] > xt]
    F = F[np.argsort(F[:, 2])]; zr0 = float(F[:, 2].min())
    z = np.r_[np.linspace(zr0, ztop, 400)]; x = np.interp(z, F[:, 2], F[:, 0])
    sg = np.linspace(*s_range, 4001); out = []
    for xi, zi in zip(x, z):
        X = band_xyz(dz, band, sg, np.full(len(sg), zi))[:, 0]; o = np.argsort(X); out.append([float(np.interp(xi, X[o], sg[o])), zi])
    return _rs2(np.array(out[::-1]))


def patch_front(dz, D, depth_scale=1.0):
    """The face: nose band (headlamp, indicator split, grille), the level shelf, the fb band (fog lamp, bumper strip, bumper
    top line) ending on the arch_front rim, and the under-roll; one side, mirrored and welded at y 0."""
    C = D['curves']; NB, FB = ('nose_plan_lo', 'nose_plan_hi'), ('fb_plan_lo', 'fb_plan_hi')
    zl, zh = C[NB[0]]['cp'][0][2], C[NB[1]]['cp'][0][2]; Ll, Lh = dz.plan_len(NB[0]), dz.plan_len(NB[1])
    z8, z17 = C[FB[0]]['cp'][0][2], C[FB[1]]['cp'][0][2]
    M = PatchMesh(); info = dict(outlines={}, pieces={})
    NS = int(np.ceil(Ll / PATCH_DS))
    # ---- nose band
    gr = _rs2(_curve_sz(dz, 'grille')); hl = _loop_close(_rs2(_curve_sz(dz, 'headlamp')))
    # C1 G2: the grille slats, level bars 0.40 wide (+-0.20 about each design line), tops 0.15 below S on the 0.60 floor
    slat = {}; slat_z = []
    for k, nm in enumerate(n for n in ('grille_slat_1', 'grille_slat_2') if n in C):
        zc = float(np.mean(_curve_sz(dz, nm)[:, 1])); slat_z.append(zc); ins_g = []
        for tag, zz in (('c', zc), ('a', zc + PATCH_W['slat'] / 2), ('b', zc - PATCH_W['slat'] / 2)):
            h = _hit_open(np.array([[0.0, zz], [Ll + 5.0, zz]]), gr); ins_g.append(h)
            slat[f'slat{k + 1}_{tag}'] = _rs2(np.array([[0.0, zz], h[2]]))
        gr = _insert_on_loop(gr, ins_g)
    if os.environ.get('ANTARES_EMPTY_GRILLE'): slat, slat_z = {}, []        # G2 negative control
    sp = _rs2(_curve_sz(dz, 'indicator_split', 400), 0.02); spe = _rs2(_extend(sp, 0.6), 0.02)
    ins = []; div = {}
    for k, d in (('div_a', PATCH_W['divider'] / 2), ('div_c', 0.0), ('div_b', -PATCH_W['divider'] / 2)):
        piece, x = _clip_in(_offset(spe, d) if d else spe, hl); div[k] = _rs2(piece); ins += x
    # S creases at the band top z = zh (blend weight clamped above it); where the lamp rises over zh the floor gets an
    # edge on that line so no floor facet straddles the crease (M4 / GA7)
    if hl[:, 1].max() > zh + 1e-6:
        cr, x = _clip_in(_rs2(np.array([[Lh, zh], [0.0, zh]]), PATCH_DS / 2), hl); div['crease'] = _rs2(cr); ins += x
    hl = _insert_on_loop(hl, ins)
    # the lamp top rises up to 0.05 above nose_plan_hi (the bonnet front edge): there the top row rides 0.03 above it
    up = hl[hl[:, 1] > 0.5 * (hl[:, 1].min() + hl[:, 1].max())]; up = up[np.argsort(up[:, 0])]
    top = _rs2(np.array([[Lh, zh], [0, zh]])); inl = (top[:, 0] > up[0, 0]) & (top[:, 0] < up[-1, 0])
    top[inl, 1] = np.maximum(zh, np.interp(top[inl, 0], up[:, 0], up[:, 1]) + 0.03)
    info['top_bump'] = dict(max=round(float(top[:, 1].max() - zh), 4), span=[round(float(top[top[:, 1] > zh, 0].min()), 2), round(float(top[top[:, 1] > zh, 0].max()), 2)] if (top[:, 1] > zh).any() else None)
    cons = dict(bot=np.c_[np.linspace(0, Ll, NS + 1), np.full(NS + 1, zl)], end=_rs2(np.array([[Ll, zl], [Lh, zh]])),
                top=top, cl_hi=_rs2(np.array([[0, zh], gr[0]]), PATCH_DZ),
                cl_g=_col_breaks(gr[0], gr[-1], [v + d for v in slat_z for d in (-PATCH_W['slat'] / 2, 0, PATCH_W['slat'] / 2)]),
                cl_lo=_rs2(np.array([gr[-1], [0, zl]]), PATCH_DZ), grille=gr, headlamp=hl, **div, **slat)
    dom = np.r_[cons['bot'], cons['end'][1:], cons['top'][1:], cons['cl_hi'][1:], cons['cl_g'][1:], cons['cl_lo'][1:-1]]
    A, tri, poly, miss = _cdt(cons, dom)
    grp = np.r_[gr, gr[:1]]; spd = _rs2(spe, 0.005)
    from scipy.spatial import cKDTree
    kd = cKDTree(spd)

    def lab_n(c):
        if inside_poly(c[None], grp)[0]:
            return 'slat' if any(abs(c[1] - v) < PATCH_W['slat'] / 2 for v in slat_z) else 'grille'
        if inside_poly(c[None], hl)[0]:
            if kd.query(c)[0] <= PATCH_W['divider'] / 2: return 'divider'
            return 'indicator' if c[0] > np.interp(c[1], sp[:, 1], sp[:, 0]) else 'headlamp'
        return 'skin'
    PD = dict(PATCH_DEPTH)
    if depth_scale != 1.0:
        for k in PATCH_DEPTH: PATCH_DEPTH[k] = PD[k] * depth_scale
    try:
        cpN, P0n, Nn, labn, nwn = band_piece(dz, M, NB, A, tri, lab_n, None)
    finally:
        PATCH_DEPTH.update(PD)
    info['pieces']['nose'] = dict(verts=len(A), tris=len(tri), walls=nwn, missing_edges=miss)
    info['nose'] = dict(A=A, poly=poly, cp=cpN, band=NB, lab=labn, tri=tri)
    # ---- fb band
    s_end = Ll * 0 + dz.plan_len(FB[1])
    rim = _rim_sz(dz, FB, 'arch_front', z8, z17, (20.0, s_end + 6.0))            # from z17 down to the rim's front bottom
    s_top, s_bot = float(rim[0, 0]), float(rim[-1, 0]); zr0 = float(rim[-1, 1])
    fog = _loop_close(_rs2(_curve_sz(dz, 'foglamp'), FOG_H)); sc = _curve_sz(dz, 'bumper_front_strip'); hw = PATCH_W['strip'] / 2
    ru, rd = _rs2(sc + [0, hw]), _rs2(sc[::-1] - [0, hw])         # ribbon loop through the centre line's two ends
    rib = np.r_[ru, _rs2(np.array([ru[-1], sc[-1]]))[1:], _rs2(np.array([sc[-1], rd[0]]))[1:], rd[1:],
                _rs2(np.array([rd[-1], sc[0]]))[1:], _rs2(np.array([sc[0], ru[0]]))[1:]]
    st = _curve_sz(dz, 'bumper_front_top')
    zs = sorted({float(st[0, 1])})
    # C1 G1: S tucks under below the fog lamps (the chin lip); level rows (a line across fb, since delta is a function of
    # z) at <= 0.12 of 3-D arc on the profile, the crease row (largest turn in 8.60-8.70) labelled; chin = below it
    zq = np.linspace(z8, min(float(fog[:, 1].min()) - 0.08, z8 + 1.2), 2400); Pq = band_xyz(dz, FB, np.zeros_like(zq), zq)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pq[:, [0, 2]], axis=0), axis=1))]
    rows = sorted({float(np.interp(a, arc, zq)) for a in np.arange(0.12, arc[-1] - 0.06, 0.12)})
    T = np.diff(Pq[:, [0, 2]], axis=0); ang = np.degrees(np.arctan2(T[:, 1], T[:, 0])); turn = np.abs(np.diff(ang))
    win = (zq[1:-1] > 8.55) & (zq[1:-1] < 8.75)
    z_cr = float(zq[1:-1][win][np.argmax(turn[win])]) if win.any() else None
    zprof = [p[2] for p in C['nose_bumper_y0']['cp'] if z8 < p[2] < float(fog[:, 1].min()) - 0.05]
    rows = sorted(set(rows) | set(zprof) | ({z_cr} if z_cr else set()))
    rows = [r for i, r in enumerate(rows) if i == 0 or r - rows[i - 1] > 0.008 or r == z_cr or r in zprof]
    chin = {}
    for r in rows:
        e = np.array([[0.0, r], [s_bot + 1.0 if r < zr0 else s_end + 6.0, r]])
        chin[r] = e
    info['chin'] = dict(z_crease=z_cr, rows=len(rows))
    cons2 = dict(top=np.c_[np.linspace(s_top, 0, NS + 1), np.full(NS + 1, z17)],
                 cl_a=_rs2(np.array([[0, z17], st[0]]), PATCH_DZ), cl_b=_rs2(np.array([st[0], [0, z8]]), PATCH_DZ),
                 bot=_rs2(np.array([[0, z8], [s_bot, z8]]), PATCH_DS), endc=_rs2(np.array([[s_bot, z8], [s_bot, zr0]])),
                 rim=rim[::-1].copy(), fog=fog, strip=rib, strip_c=_rs2(sc), step=_rs2(st))
    ins_e, ins_r = [], []
    for k, (r, e) in enumerate(chin.items()):
        if r < zr0: h = _hit_open(e, cons2['endc']); ins_e.append(h)
        else: h = _hit_open(e, cons2['rim']); ins_r.append(h)
        cons2['crease' if r == z_cr else f'chin{k}'] = _rs2(np.array([[0.0, r], h[2]]), PATCH_DS / 2)
    if ins_e: cons2['endc'] = _insert_on_loop(cons2['endc'], ins_e)
    if ins_r: cons2['rim'] = _insert_on_loop(cons2['rim'], ins_r)
    cons2['cl_b'] = _col_breaks(st[0], np.array([0.0, z8]), list(chin))
    dom2 = np.r_[cons2['top'], cons2['cl_a'][1:], cons2['cl_b'][1:], cons2['bot'][1:], cons2['endc'][1:], cons2['rim'][1:-1]]
    fb_ = np.r_[fog.min(0) - 0.6, fog.max(0) + 0.6]
    A2, tri2, poly2, miss2 = _cdt(cons2, dom2, fine=(fb_[0], fb_[2], fb_[1], fb_[3], FOG_H))

    def lab_f(c):
        if inside_poly(c[None], fog)[0]: return 'fog'
        if inside_poly(c[None], rib)[0]: return 'strip'
        return 'chin' if z_cr is not None and c[1] < z_cr else 'skin'
    if depth_scale != 1.0:
        for k in PATCH_DEPTH: PATCH_DEPTH[k] = PD[k] * depth_scale
    try:
        cpF, P0f, Nf, labf, nwf = band_piece(dz, M, FB, A2, tri2, lab_f, None)
    finally:
        PATCH_DEPTH.update(PD)
    info['pieces']['fb'] = dict(verts=len(A2), tris=len(tri2), walls=nwf, missing_edges=miss2, s_rim_top=s_top, s_rim_bot=s_bot)
    info['fb'] = dict(A=A2, poly=poly2, cp=cpF, band=FB, lab=labf, tri=tri2)
    # ---- shelf: ruled level ring nose_plan_lo -> fb_plan_hi by normalised arc length
    ia = [cpN[(v, 0.0)] for v in poly['bot']]; ib = [cpF[(v, 0.0)] for v in poly2['top'][::-1]]
    Pa, Pb = np.array([M.V[i] for i in ia]), np.array([M.V[i] for i in ib])
    sh = _zip(Pa, Pb, ia, ib); sh = [f if np.cross(np.array(M.V[f[1]]) - M.V[f[0]], np.array(M.V[f[2]]) - M.V[f[0]])[2] > 0 else f[::-1] for f in sh]
    M.add_f(sh, 'shelf')
    # ---- under-roll: quarter round r 1.0 from fb_plan_lo inward and up under the bumper
    ib = [cpF[(v, 0.0)] for v in poly2['bot']]; B = np.array([M.V[i] for i in ib])
    n = band_normal(dz, FB, A2[poly2['bot'], 0], A2[poly2['bot'], 1]); n[:, 2] = 0; n[A2[poly2['bot'], 0] == 0, 1] = 0; n /= np.linalg.norm(n, axis=1)[:, None]
    rows = [ib]
    rr = np.full(len(B), UROLL_R)
    if not os.environ.get('ANTARES_C2_CHIN'):          # C3 item 4: the roll radius stays inside the plan radius (no fold)
        for i in range(len(B)):
            a_, c_ = B[max(i - 3, 0), :2], B[min(i + 3, len(B) - 1), :2]; b_ = B[i, :2]
            la, lb, lc = np.linalg.norm(b_ - c_), np.linalg.norm(a_ - c_), np.linalg.norm(a_ - b_)
            ar = abs(np.cross(b_ - a_, c_ - a_)) / 2
            if ar > 1e-9: rr[i] = min(UROLL_R, 0.7 * la * lb * lc / (4 * ar))
        rr = np.minimum(rr, np.convolve(np.r_[rr[:2], rr, rr[-2:]], np.ones(5) / 5, 'valid'))
        ns_ = n.copy()                                  # the roll direction turns as a fan round a sharp plan corner
        for i in range(len(n)):
            if A2[poly2['bot'][i], 0] == 0: continue
            ns_[i] = n[max(i - 3, 0):i + 4].sum(0)
        n = ns_ / np.linalg.norm(ns_, axis=1)[:, None]
    rcol = rr[:, None]
    for th in np.radians([22.5, 45, 67.5, 90]):
        R = B - rcol * n + rcol * (n * np.cos(th) - np.array([0, 0, 1.0]) * np.sin(th))
        rows.append(list(M.add_v(R)))
    for r0, r1 in zip(rows[:-1], rows[1:]):
        Q = [[r0[i], r0[i + 1], r1[i + 1], r1[i]] for i in range(len(r0) - 1)]
        Q = [q if np.dot(np.cross(np.array(M.V[q[1]]) - M.V[q[0]], np.array(M.V[q[3]]) - M.V[q[0]]),
                         np.array(M.V[q[0]]) - (B[i] - rr[i] * n[i])) > 0 else q[::-1] for i, q in enumerate(Q)]
        M.add_f(Q, 'chin_roll' if z_cr is not None else 'underroll')
    info['plate'] = plate_slab(dz, D) if 'plate_front' in C else None
    info['joint_front'] = dict(top=[cpN[(v, 0.0)] for v in poly['top']], end=[cpN[(v, 0.0)] for v in poly['end']],
                               rim=[cpF[(v, 0.0)] for v in poly2['rim']], endc=[cpF[(v, 0.0)] for v in poly2['endc']],
                               roll_end=[r[-1] for r in rows])
    return M, info


def _plate_normal(dz, band, s, z, e=0.02):
    """Outward unit normal of S for a cross-centre outline (s < 0 is the mirrored car-right side): central differences."""
    S = lambda a, b: dz.band_xyz(band[0], band[1], a, b, {})
    n = np.cross(S(s + e, z) - S(s - e, z), S(s, z + e) - S(s, z - e)); n /= np.linalg.norm(n, axis=1)[:, None]
    return n * np.where(n[:, 0] > 0, -1.0, 1.0)[:, None]            # the face looks forward (-x)


def plate_slab(dz, D, proud=None):
    """C1 G3: the blank front plate as its own closed slab (not mirrored, not cut into the band): top = S + PLATE_PROUD
    along S's normal over the design quad (rounded corners), sides along the normal down to S - PLATE_SINK."""
    proud = PLATE_PROUD if proud is None else proud; cv = D['curves']['plate_front']; band = tuple(cv['on'])
    q = cv['quad']; ol = _rs2(dz.quad_to_cp(q, False, 400), PATCH_PITCH)[:-1]
    A, tri, poly, miss = _cdt(dict(o=np.r_[ol, ol[:1]]), ol)
    P = dz.band_xyz(band[0], band[1], A[:, 0], A[:, 1], {}); N = _plate_normal(dz, band, A[:, 0], A[:, 1])
    n = len(A); V = np.r_[P + proud * N, P - PLATE_SINK * N]
    F = []
    for t in tri:
        f = list(t)
        if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), N[f].mean(0)) < 0: f = f[::-1]
        F += [f, [v + n for v in f[::-1]]]
    ring = poly['o'][:-1] if poly['o'][0] == poly['o'][-1] else poly['o']
    for a, b in zip(ring, ring[1:] + ring[:1]):
        f = [a, b, b + n, a + n]; c = V[f].mean(0); m = np.cross(V[f[1]] - V[f[0]], V[f[3]] - V[f[0]])
        if np.dot(m, c - P.mean(0)) < 0: f = f[::-1]
        F.append(f)
    s0, s1, zb0, zb1, zt0, zt1, r = [float(v) for v in q[:7]]; corners = {}
    for tag in ('in_top', 'out_top', 'out_bot', 'in_bot'):
        sz = np.array([s0 if tag.startswith('in') else s1, dict(in_top=zt0, out_top=zt1, in_bot=zb0, out_bot=zb1)[tag]])
        corners[tag] = int(ring[int(np.argmin(np.linalg.norm(A[ring] - sz, axis=1)))])
    return dict(V=V, F=F, A=A, band=band, corners=corners, proud=proud, missing_edges=miss)


def _clip_before(L, loop):
    """Open polyline L up to its first crossing of the closed polyline loop -> (piece, (j_loop, t, X)) or (L, None)."""
    best = None
    for i in range(len(L) - 1):
        for j in range(len(loop) - 1):
            h = _seg_x(L[i], L[i + 1], loop[j], loop[j + 1])
            if h and (best is None or i + h[0] < best[0]): best = (i + h[0], j, h[1], L[i] + h[0] * (L[i + 1] - L[i]))
        if best is not None and best[0] <= i + 1: break
    if best is None: return L, None
    i = int(np.floor(best[0])); P = L[:i + 1]
    if np.linalg.norm(P[-1] - best[3]) < 1e-9: P = P[:-1]
    return np.r_[P, [best[3]]], (best[1], best[2], best[3])


def _rim_sz_rear(dz, band, zlo, ztop, s_range):
    """The rear part of the arch_rear rim (x above its crown) mapped into a band's (s, z), from ztop down to zlo."""
    A = dz.evaluate(dz.CURVES['arch_rear'], 4000); xt = A[int(np.argmax(A[:, 2])), 0]
    F = A[A[:, 0] > xt]; F = F[np.argsort(F[:, 2])]
    z = np.linspace(zlo, ztop, 300); x = np.interp(z, F[:, 2], F[:, 0]); sg = np.linspace(*s_range, 4001); out = []
    for xi, zi in zip(x, z):
        X = band_xyz(dz, band, sg, np.full(len(sg), zi))[:, 0]; o = np.argsort(X); out.append([float(np.interp(xi, X[o], sg[o])), zi])
    return _rs2(np.array(out[::-1]))


def _loop_path(loop, i0, i1):
    """Closed loop (last == first) from vertex i0 forward to i1."""
    n = len(loop) - 1; out = [loop[i0 % n]]; k = i0
    while k % n != i1 % n:
        k += 1; out.append(loop[k % n])
    return np.array(out)


def _near(loop, X):
    return int(np.argmin(np.linalg.norm(loop[:-1] - X, axis=1)))


def patch_tail(dz, D, depth_scale=1.0):
    """The tail: tail band (tail lamp with two flush tier dividers, the lid rear edge shut, the plate pocket and the black
    tail panel), the 0.30 riser and level rear shelf, the rb band (bumper strip, bumper top line) out to the arch_rear rim
    in the from_end parameter of its lines, and the under-roll; one side, mirrored and welded at y 0."""
    C = D['curves']; TB, RB = ('tail_plan_lo', 'tail_plan_hi'), ('rb_plan_lo', 'rb_plan_hi', 'fe')
    zl, zh = C[TB[0]]['cp'][0][2], C[TB[1]]['cp'][0][2]; Ll, Lh = dz.plan_len(TB[0]), dz.plan_len(TB[1])
    r0, r1 = C[RB[0]]['cp'][0][2], C[RB[1]]['cp'][0][2]; Rl, Rh = dz.plan_len(RB[0]), dz.plan_len(RB[1]); Rc = max(Rl, Rh)
    M = PatchMesh(); info = dict(pieces={}); W = PATCH_W['divider']
    # ---- tail band
    hl = _loop_close(_rs2(_curve_sz(dz, 'tail_lamp'))); ins = []; cons = {}; tier_c = []
    for nm in ('tail_tier_1', 'tail_tier_2'):
        te = _rs2(_extend(_rs2(_curve_sz(dz, nm, 400), 0.02), 0.6), 0.02)
        for k, d in (('a', W / 2), ('c', 0.0), ('b', -W / 2)):
            piece, x = _clip_in(_offset(te, d) if d else te, hl); cons[f'{nm}_{k}'] = _rs2(piece); ins += x
            if k == 'c': tier_c.append(_rs2(piece, 0.005))
    lc = _rs2(_curve_sz(dz, 'lid_rear_edge', 2000), 0.02); hw = PATCH_W['shut'] / 2
    cen, xc = _clip_before(lc, hl); ins.append(xc); s_c = float(cen[-1, 0])
    lo_e = _offset(lc, -hw); lo_e[0, 0] = 0.0; lo_e, x2 = _clip_before(lo_e, hl); ins.append(x2)
    up_e = _offset(lc, hw); up_e[0, 0] = 0.0; up_e = up_e[up_e[:, 0] < s_c]
    up_e = np.r_[up_e, [[s_c, float(np.interp(s_c, lc[:, 0], lc[:, 1])) + hw]]]
    hl = _insert_on_loop(hl, ins)
    iXc, iX2 = _near(hl, xc[2]), _near(hl, x2[2])
    ib = int(np.argmin(hl[:-1, 0] + 4.0 * (hl[:-1, 1] - hl[:-1, 1].min())))          # the lamp's inner bottom corner
    sb = float(hl[ib, 0]); zb = float(hl[ib, 1])
    pl = _curve_sz(dz, 'plate_rear'); pl[0, 0] = pl[-1, 0] = 0.0
    zp_t, zp_b = float(pl[0, 1]), float(pl[-1, 1]); zs_lo, zs_c, zs_up = float(lo_e[0, 1]), float(lc[0, 1]), float(up_e[0, 1])
    cl = np.concatenate([_rs2(np.array([[0, a], [0, b]]), PATCH_DZ)[:-1] for a, b in
                         ((zl, zp_b), (zp_b, zp_t), (zp_t, zs_lo), (zs_lo, zs_c), (zs_c, zs_up), (zs_up, zh))] + [[[0, zh]]])
    cons.update(bot=np.r_[_rs2(np.array([[0, zl], [sb, zl]]), PATCH_DS)[:-1], _rs2(np.array([[sb, zl], [Ll, zl]]), PATCH_DS)],
                end=_rs2(np.array([[Ll, zl], [Lh, zh]]), PATCH_DZ), top=_rs2(np.array([[Lh, zh], [0, zh]]), PATCH_DS),
                cl=cl, tail_lamp=hl, plate=_rs2(pl), shut_c=_rs2(cen), shut_lo=_rs2(lo_e), shut_up=_rs2(up_e),
                shut_cap=_rs2(np.array([up_e[-1], hl[iXc]]), 0.1), panel_c=_rs2(np.array([hl[ib], [sb, zl]]), PATCH_DZ))
    dom = np.r_[cons['bot'], cons['end'][1:], cons['top'][1:], cl[::-1][1:-1]]
    A, tri, poly, miss = _cdt(cons, dom)
    from scipy.spatial import cKDTree
    kt = cKDTree(np.concatenate(tier_c))
    shut_poly = np.r_[[[0, zs_lo]], [[0, zs_up]], up_e[1:], _loop_path(hl, iXc, iX2)[::-1][::-1] if False else _loop_path(hl, iX2, iXc)[::-1], lo_e[::-1][1:]]
    panel_poly = np.r_[[[0, zl]], [[sb, zl]], _loop_path(hl, ib, iX2), lo_e[::-1][1:]]
    plate_poly = np.r_[pl, pl[:1]]

    def lab_t(c):
        if inside_poly(c[None], hl)[0]: return 'tier' if kt.query(c)[0] <= W / 2 else 'tail_lamp'
        if inside_poly(c[None], plate_poly)[0]: return 'plate'
        if inside_poly(c[None], shut_poly)[0]: return 'shut'
        if inside_poly(c[None], panel_poly)[0]: return 'panel'
        return 'skin'
    PD = dict(PATCH_DEPTH)
    if depth_scale != 1.0:
        for k in PATCH_DEPTH: PATCH_DEPTH[k] = PD[k] * depth_scale
    try:
        cpT, _, _, labt, nwt = band_piece(dz, M, TB, A, tri, lab_t, None)
    finally:
        PATCH_DEPTH.update(PD)
    info['pieces']['tail'] = dict(verts=len(A), tris=len(tri), walls=nwt, missing_edges=miss, shut_end_s=round(s_c, 3),
                                  shut_design_end_s=round(float(lc[-1, 0]), 3))
    info['tail'] = dict(A=A, poly=poly, cp=cpT, band=TB, lab=labt, tri=tri)
    # ---- rb band in the from_end parameter u (u = plan length - s): the y-0 column is u = Rc, the rim end below u 0
    # §2 item 4: the rb patch ends on the band end column u 0 (x 61.26, z 18.3 -> 12.5); arch_rear is 11.6 away, so the
    # strip's side run (u < 0) is not on the patch (design conflict, reported)
    def clip_u(P):
        if P[0, 0] < P[-1, 0]: return clip_u(P[::-1])[::-1]
        i = int(np.argmax(P[:, 0] < 0))
        if P[i, 0] >= 0: return P
        t = P[i - 1, 0] / (P[i - 1, 0] - P[i, 0]); q = P[i - 1] + t * (P[i] - P[i - 1]); q[0] = 0.0
        return np.r_[P[:i], [q]] if np.linalg.norm(P[i - 1] - q) > 0.02 else np.r_[P[:i - 1], [q]]
    sc0 = _curve_sz(dz, 'bumper_rear_strip'); st0 = _curve_sz(dz, 'bumper_rear_top'); hw2 = PATCH_W['strip'] / 2
    sc, st = clip_u(sc0), clip_u(st0); info['rb_clip'] = dict(strip_u_min=round(float(sc0[:, 0].min()), 2), top_u_min=round(float(st0[:, 0].min()), 2))
    u_top = u_bot = 0.0
    ucf = lambda z: float(_centre_s(dz, RB, z))
    # centre_start lines cross the centre level: each starts where it meets the y-0 column
    def col_start(P):                       # P ordered from the centre outward: start it on the (slanted) y-0 column
        gap = P[:, 0] - np.array([ucf(z) for z in P[:, 1]]); i = int(np.argmax(gap <= 0))
        if i == 0: P = P.copy(); P[0, 0] = ucf(P[0, 1]); return P
        t = gap[i - 1] / (gap[i - 1] - gap[i]); p0 = P[i - 1] + t * (P[i] - P[i - 1]); p0[0] = ucf(p0[1])
        return np.r_[[p0], P[i:]] if np.linalg.norm(P[i] - p0) > 0.02 else np.r_[[p0], P[i + 1:]]
    sc = col_start(sc)
    ru, rd = _rs2(col_start(sc + [0, hw2])), _rs2(col_start(sc - [0, hw2]))[::-1]
    ru[0, 0] = ucf(ru[0, 1]); rd[-1, 0] = ucf(rd[-1, 1])
    # bumper_rear_top runs up to 0.35 above rb_plan_hi on the back face (z 18.35-18.65): only its part below the band
    # top (the side, z <= r1 - 0.02) can be an edge on the band; the rest coincides with the shelf edge within 0.35
    st_cov = float((st[:, 1] <= r1 - 0.02).mean()); k_in = int(np.argmax(st[:, 1] <= r1 - 0.02)); st = st[k_in:]
    zst = float(sc[0, 1])
    rib = np.r_[ru, _rs2(np.array([ru[-1], sc[-1]]), PATCH_DZ)[1:], _rs2(np.array([sc[-1], rd[0]]), PATCH_DZ)[1:], rd[1:]]
    rim = _col_breaks(np.array([0.0, r1]), np.array([0.0, r0]), [ru[-1, 1], sc[-1, 1], rd[0, 1]] + ([st[-1, 1]] if abs(st[-1, 0]) < 1e-9 else []))
    zs = sorted([r0, float(rd[-1, 1]), float(sc[0, 1]), float(ru[0, 1]), r1])
    clr = np.concatenate([_rs2(np.array([[ucf(a), a], [ucf(b), b]]), PATCH_DZ)[:-1] for a, b in zip(zs[:-1], zs[1:]) if b - a > 1e-9] + [[[Rh, r1]]])
    if not os.environ.get('ANTARES_NO_CENTRE_SNAP'): clr[:, 0] = [ucf(z) for z in clr[:, 1]]      # the slanted y-0 column, exact
    cons2 = dict(top=_rs2(np.array([[Rh, r1], [0.0, r1]]), PATCH_DS),
                 rim=rim, bot=_rs2(np.array([[u_bot, r0], [Rl, r0]]), PATCH_DS), cl=clr,
                 strip=rib, strip_c=_rs2(sc), step=_rs2(st))
    info['step_cover'] = round(st_cov, 3)
    dom2 = np.r_[cons2['top'], cons2['rim'][1:], cons2['bot'][1:], clr[1:-1]]
    A2, tri2, poly2, miss2 = _cdt(cons2, dom2)
    ribp = np.r_[rib, [ru[0]]]

    def lab_r(c):
        return 'strip' if inside_poly(c[None], ribp)[0] else 'skin'
    if depth_scale != 1.0:
        for k in PATCH_DEPTH: PATCH_DEPTH[k] = PD[k] * depth_scale
    try:
        cpR, _, _, labr, nwr = band_piece(dz, M, RB, A2, tri2, lab_r, None)
    finally:
        PATCH_DEPTH.update(PD)
    info['pieces']['rb'] = dict(verts=len(A2), tris=len(tri2), walls=nwr, missing_edges=miss2, u_rim_top=round(u_top, 3),
                                u_rim_bot=round(u_bot, 3), centre_slant=round(Rh - Rl, 3))
    info['rb'] = dict(A=A2, poly=poly2, cp=cpR, band=RB, lab=labr, tri=tri2)
    # ---- riser (0.30 straight down from the tail band bottom) and the level shelf at r1 to the rb top row out to u 0
    it = [cpT[(v, 0.0)] for v in poly['bot']]; Pt = np.array([M.V[i] for i in it])
    Pr = Pt.copy(); Pr[:, 2] = r1; Pr[np.abs(Pt[:, 1]) < 1e-9, 1] = 0.0; ir = list(M.add_v(Pr))
    Q = [[it[i], it[i + 1], ir[i + 1], ir[i]] for i in range(len(it) - 1)]
    Q = [q if np.dot(np.cross(np.array(M.V[q[1]]) - M.V[q[0]], np.array(M.V[q[3]]) - M.V[q[0]])[:2], Pt[i, :2]) > 0 else q[::-1] for i, q in enumerate(Q)]
    M.add_f(Q, 'shelf')
    top_ids = poly2['top']; k0 = int(np.argmin(np.abs(A2[top_ids, 0])))
    ia = [cpR[(v, 0.0)] for v in top_ids[:k0 + 1]]; Pa = np.array([M.V[i] for i in ia])
    sh = _zip(Pr, Pa, ir, ia); sh = [f if np.cross(np.array(M.V[f[1]]) - M.V[f[0]], np.array(M.V[f[2]]) - M.V[f[0]])[2] > 0 else f[::-1] for f in sh]
    M.add_f(sh, 'shelf')
    # ---- under-roll from S(u, r0) (M3): quarter round r 1.0 inward and up, along the rb bottom row to the rim
    bid = list(poly2['bot']); bu = A2[bid, 0]; k1 = int(np.argmax(bu >= Rl - 1e-9))      # the fan apex u >= Rl is one point
    bid = bid[:k1 + 1]; ib_ = [cpR[(v, 0.0)] for v in bid]; B = np.array([M.V[i] for i in ib_])
    n = band_normal(dz, RB, A2[bid, 0], A2[bid, 1]); n[:, 2] = 0; n /= np.linalg.norm(n, axis=1)[:, None]
    ap = np.abs(B[:, 1]) < 1e-6; n[ap] = [1.0, 0.0, 0.0]
    rows = [ib_]
    if os.environ.get('ANTARES_C2_UROLL'):           # control: c2's quarter round r 1.0 from rb_plan_lo
        for th in np.radians([22.5, 45, 67.5, 90]):
            R = B - UROLL_R * n + UROLL_R * (n * np.cos(th) - np.array([0, 0, 1.0]) * np.sin(th))
            R[ap, 1] = 0.0; rows.append(list(M.add_v(R)))
    else:   # C3: below rb_plan_lo S is that plan moved by tail_bumper_y0 (M3); level rows at <= 0.12 of profile arc
        Pp = dz.evaluate(C['tail_bumper_y0'], 2000); Pp = Pp[Pp[:, 2] <= r0 + 1e-9]; Pp = Pp[np.argsort(-Pp[:, 2])]
        # the profile's floor run (x 72.3 -> 68.1 at z 9.6 -> 9.05) is the underside: an offset of S by more than the rb
        # corner's plan radius folds (swallowtail), so the rows stop where the profile turns to the floor (slope < 30 deg
        # from level) and the skin's own underside carries the floor run
        sl = np.degrees(np.arctan2(np.abs(np.gradient(Pp[:, 2])), np.abs(np.gradient(Pp[:, 0])) + 1e-12))
        kf = int(np.argmax(sl < 30.0)) if (sl < 30.0).any() else len(Pp); Pp = Pp[:max(kf, 2)]
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pp[:, [0, 2]], axis=0), axis=1))]
        zr = [float(np.interp(a, arc, Pp[:, 2])) for a in np.r_[np.arange(0.12, arc[-1] - 0.06, 0.12), arc[-1]]]
        zr = [z for i, z in enumerate(zr) if r0 - z > 0.005 and (i == 0 or zr[i - 1] - z > 0.004)]
        ub = A2[bid, 0]
        for z in zr:
            R = band_xyz(dz, RB, ub, np.full(len(ub), z)); R[ap, 1] = 0.0; rows.append(list(M.add_v(R)))
        info['underroll'] = dict(rows=len(zr), z_bottom=round(zr[-1], 3), x_centre_bottom=round(float(R[ap, 0].max()) if ap.any() else -1, 3))
        B = np.tile([55.0, 0.0, 22.0], (len(B), 1)); n = np.zeros_like(B)      # orientation: away from a point inside
    for ra, rb_ in zip(rows[:-1], rows[1:]):
        Q = [[ra[i], ra[i + 1], rb_[i + 1], rb_[i]] for i in range(len(ra) - 1)]
        Q = [q if np.dot(np.cross(np.array(M.V[q[1]]) - M.V[q[0]], np.array(M.V[q[3]]) - M.V[q[0]]),
                         np.array(M.V[q[0]]) - (B[i] - UROLL_R * n[i])) > 0 else q[::-1] for i, q in enumerate(Q)]
        M.add_f(Q, 'underroll')
    _weld_dupes(M)
    info['joint_tail'] = dict(top=[cpT[(v, 0.0)] for v in poly['top']], end=[cpT[(v, 0.0)] for v in poly['end']],
                              riser_end=[it[-1], ir[-1]], rb_top_side=[cpR[(v, 0.0)] for v in top_ids[k0:]],
                              rim=[cpR[(v, 0.0)] if (v, 0.0) in cpR else next(i for k, i in cpR.items() if k[0] == v) for v in poly2['rim']],
                              roll_end=[r[-1] for r in rows])
    if not os.environ.get('ANTARES_C2_UROLL'):           # C3: the under-roll's side column and bottom row join the skin
        info['joint_tail'].update(roll_side=[r[0] for r in rows], roll_end=[rows[-1][i] for i in range(len(rows[-1]))])
    return M, info


def _weld_dupes(M):
    """Weld coincident vertices (the from_end fan apex at the rb centre bottom) and drop faces that collapse."""
    V = np.round(np.array(M.V), 7); _, first, inv = np.unique(V, axis=0, return_index=True, return_inverse=True)
    rep = first[inv.ravel()]; F, G = [], []
    for f, g in zip(M.F, M.G):
        h = [int(rep[v]) for v in f]; h = [v for i, v in enumerate(h) if v != h[i - 1]] if len(h) > 3 else h
        if len(set(h)) >= 3 and len(set(h)) == len(h): F.append(h); G.append(g)
    M.F, M.G = F, G


TAIL_OUTLINES = [('tail_lamp', 'tail', 'tail_lamp', 0.0), ('tail_tier_1', 'tail', 'tail_tier_1_c', 0.0),
                 ('tail_tier_2', 'tail', 'tail_tier_2_c', 0.0), ('lid_rear_edge', 'tail', 'shut_c', PATCH_DEPTH['shut']),
                 ('plate_rear', 'tail', 'plate', 0.0), ('bumper_rear_strip', 'rb', 'strip_c', PATCH_DEPTH['strip']),
                 ('bumper_rear_top', 'rb', 'step', 0.0)]


def mirror_patch(M):
    """Mirror the left half across y 0 and weld the y-0 vertices (s = 0 column)."""
    V = np.array(M.V); n = len(V); W = V * [1, -1, 1]; on = np.abs(V[:, 1]) < 1e-9
    idx = np.where(on, np.arange(n), np.arange(n) + n)
    F = [list(f) for f in M.F] + [[int(idx[v]) for v in f[::-1]] for f in M.F]
    G = list(M.G) * 2
    used = np.zeros(2 * n, bool); [used.__setitem__(f, True) for f in F]
    V2 = np.r_[V, W]; remap = -np.ones(2 * n, int); remap[used] = np.arange(used.sum())
    return V2[used], [[int(remap[v]) for v in f] for f in F], G, remap



PATCH_OBJ = dict(skin=('body_patch', 'paint'), shelf=('body_patch', 'paint'), underroll=('body_patch', 'paint'),
                 headlamp=('headlamp_lens', 'lens'), indicator=('indicator_lens', 'lens'), divider=('lamp_divider', 'trim_black'),
                 grille=('grille', 'trim_black'), fog=('foglamp_front', 'lens'), strip=('strip_front', 'brightwork'),
                 tail_lamp=('tail_lamp', 'tail_red'), tier=('tail_tier', 'trim_black'), plate=('plate_pocket', 'trim_black'),
                 panel=('tail_panel', 'trim_black'), shut=('body_patch_shut', 'trim_black'),
                 slat=('grille_slat', 'grille_slat'), chin=('chin_lip', 'trim_black'), chin_roll=('chin_lip', 'trim_black'),
                 plate_front=('plate_front', 'plate'))
PATCH_OBJ_TAIL = dict(strip=('strip_rear', 'trim_black'))            # C1 G4 (bright trim) is the front strip only


def patch_objects(npz, suffix):
    """Blender: one object per patch face group (walls are trim_black, named after their inset)."""
    Z = np.load(npz); V, F, G = Z['V'], Z['F'], Z['G']; obs = {}
    import bpy
    cen = lambda i: V[[v for v in F[i] if v >= 0]].mean(0)
    look = not os.environ.get('ANTARES_C2_LOOK')                      # C3 look items (palette only, no geometry)
    z_t1 = json.load(open(os.environ.get('ANTARES_DESIGN', os.path.join(ANT, 'agents', 'ref', 'design.json'))))['curves']['tail_tier_1']['cp'][0][1]
    for g in sorted(set(G.tolist())):
        base, _, wall = g.partition(':'); nm, mat = (PATCH_OBJ_TAIL if suffix == 'tail' and base in PATCH_OBJ_TAIL else PATCH_OBJ)[base]
        if wall: nm, mat = nm + '_wall', 'trim_black'
        sel = np.flatnonzero(G == g)
        if look and not wall and suffix == 'tail' and base == 'tail_lamp':      # top tier (above tail_tier_1) is amber
            top = np.array([cen(i)[2] > z_t1 for i in sel], bool)
            obs.setdefault(('tail_lamp_amber_' + suffix, 'amber'), []).extend(sel[top].tolist()); sel = sel[~top]
        if look and not wall and suffix == 'front' and base == 'strip':          # top 0.40 of the strip is brightwork
            sv = np.unique([v for i in sel for v in F[i] if v >= 0]); P = V[sv]
            C_ = np.array([cen(i) for i in sel])
            ztop = np.array([P[np.hypot(*(P[:, :2] - c[:2]).T) <= 0.8][:, 2].max() for c in C_])
            br = C_[:, 2] >= ztop - 0.40
            obs.setdefault(('strip_front_' + suffix, 'brightwork'), []).extend(sel[br].tolist())
            obs.setdefault(('strip_front_lower_' + suffix, 'trim_black'), []).extend(sel[~br].tolist()); continue
        obs.setdefault((nm + '_' + suffix, mat), []).extend(sel.tolist())
    out = []
    for (nm, mat), sel in obs.items():
        fs = [[int(v) for v in F[i] if v >= 0] for i in sel]; used = sorted({v for f in fs for v in f}); rm = {v: k for k, v in enumerate(used)}
        me = bpy.data.meshes.new(nm); me.from_pydata(V[used].tolist(), [], [[rm[v] for v in f] for f in fs]); me.update()
        ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob)
        if mat == 'amber' and mat not in bpy.data.materials:
            ma = bpy.data.materials['tail_red'].copy() if 'tail_red' in bpy.data.materials else bpy.data.materials.new('amber')
            ma.name = 'amber'; ma.use_nodes = True
            for n in ma.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (1.0, 0.42, 0.02, 1.0)
            ma.diffuse_color = (1.0, 0.42, 0.02, 1.0)
        if mat in bpy.data.materials: me.materials.append(bpy.data.materials[mat])
        for p in me.polygons: p.use_smooth = not nm.endswith('_wall')
        out.append(ob)
    return out


def patch_scene_main(argv):
    """Blender: OUTDIR SKIN_NPZ TAG VIEWS PATCH_NPZ... -> the d7 fit skin with the face (and tail) cut away where the
    patches are, the patches, 37's reused parts placed as 37 places them (A6), renders and the .blend (checkpoints)."""
    import bpy
    from mathutils.kdtree import KDTree
    outdir, skin, tag, views = argv[0], argv[1], argv[2], argv[3].split(','); patches = argv[4:]
    os.makedirs(outdir, exist_ok=True); log = _log_to(os.path.join(outdir, 'build.log')); log('---- patchscene', tag, patches)
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    parts = append_37(PARTS, MATS)
    pobs = []
    for p in patches: pobs += patch_objects(p, os.path.basename(p).split('_')[0])
    PV = np.vstack([obj_co(o) for o in pobs if o.name.startswith('body_patch')])
    kd = KDTree(len(PV))
    for i, v in enumerate(PV): kd.insert(v.tolist(), i)
    kd.balance()
    Z = np.load(skin); co, tr = Z['co'], Z['tris']; C = co[tr].mean(1)
    front = 'front' in ''.join(patches); rear = 'tail' in ''.join(patches)
    cut = np.zeros(len(tr), bool)
    # front: forward of the nose band end column (z >= 17.02) and of the arch_front rim below it (the joint, section 2)
    zt = [8.0, 10.08, 11, 12, 13, 14, 15, 16, 17.02, 21.85]; xt = [-58.42, -58.42, -58.19, -57.92, -57.62, -57.29, -56.9, -56.44, -56.68, -57.56]

    def xlim(z): return float(np.interp(z, zt, xt)) + 0.05
    for i, c in enumerate(C):
        if os.environ.get('ANTARES_PRECUT'): break
        if (front and c[0] < xlim(c[2]) and c[2] < 21.85) or (rear and c[0] > 60.0 and c[2] < 28.25) or \
                (rear and c[0] > 60.0 and c[2] < 18.35 and abs(c[1]) > 15.0):
            d = kd.find(c.tolist())[2]; cut[i] = d < 3.0 or (front and c[2] < 8.5 and c[0] < -60) or (rear and c[2] < 12.6 and c[0] > 62)
    keep = tr[~cut]; me = bpy.data.meshes.new('body'); me.from_pydata(co.tolist(), [], keep.tolist()); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(bpy.data.materials['paint']); ob = bpy.data.objects.new('body', me); sc.collection.objects.link(ob)
    log('skin tris', len(tr), 'cut', int(cut.sum()))
    setup_look(sc, MATS)
    global RENDER_VIEWS
    RENDER_VIEWS = tuple(views); render_views(outdir, tag, log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, f'{tag}.blend'), compress=True)

def _joint_chain(npz, side=-1):
    """The patch's joint (A4 boundary) on one side as one ordered 3-D chain (left side y <= 0), outer pieces in order."""
    Z = np.load(npz); V = Z['V']; J = json.loads(str(Z['joint']))
    order = ['top', 'end', 'rim'] if 'endc' in J else ['top', 'end', 'riser_end', 'rb_top_side', 'rim']
    ch = []
    for k in order:
        P = V[J[k]]
        if k == 'rim' and 'endc' in J:                  # front: the rim borders the wheel opening, not the skin; only its
            P = P[[0, -1]]; P = P[[int(np.argmax(P[:, 2]))]]   # top (the shelf end corner) is a skin joint
        if k == 'top': P = P[::-1] if abs(P[0, 1]) > abs(P[-1, 1]) else P       # from y 0 out to the side end
        elif ch and np.linalg.norm(P[-1] - ch[-1][-1]) < np.linalg.norm(P[0] - ch[-1][-1]): P = P[::-1]
        ch.append(P)
    C = np.vstack(ch); keep = np.r_[True, np.linalg.norm(np.diff(C, axis=0), axis=1) > 1e-6]; return C[keep]


_KEEP_ON_PATCH = set(os.environ.get('ANTARES_KEEP_ON_PATCH', '').split(','))


def refit_main(argv):
    """Blender: OUTDIR D7_TARGETS FRONT_NPZ TAIL_NPZ LAM LEVEL -> the d7 body refit with the patch joints as weight-50 targets
    (A4: sampled at <= 0.20 from the patch boundary; design samples lying on a patch removed), the dense skin, the stitch
    to both patches (shared vertices along each joint chain) and GA2 / GA3 / GA5 with their controls."""
    import bpy
    from mathutils.kdtree import KDTree
    from mathutils.bvhtree import BVHTree
    outdir, tsrc, fnpz, tnpz, lam, level = argv[0], argv[1], argv[2], argv[3], float(argv[4]), int(argv[5])
    work = os.path.join(outdir, 'work'); os.makedirs(work, exist_ok=True); log = _log_to(os.path.join(outdir, 'build.log'))
    log('==== refit', argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    T = json.load(open(tsrc)); PV = np.vstack([np.load(f)['V'] for f in (fnpz, tnpz)]); PV = PV[PV[:, 1] <= 0.01]
    kd = KDTree(len(PV))
    for i, v in enumerate(PV): kd.insert(v.tolist(), i)
    kd.balance()
    fit = []; drop = {}
    for f in T['fit']:
        P = np.array(f['pts']); keep = np.array([f['name'] in _KEEP_ON_PATCH or kd.find(p.tolist())[2] > 0.6 for p in P])
        drop[f['name']] = int((~keep).sum())
        if keep.any(): fit.append(dict(f, pts=P[keep].tolist()))
    chains = {}
    for nm, f in (('joint_front', fnpz), ('joint_tail', tnpz)):
        if os.environ.get('ANTARES_JOINT_ONLY', nm) != nm: continue
        C = resample3(_joint_chain(f), 0.20); chains[nm] = C; wj = float(os.environ.get('ANTARES_JOINT_W', 50))
        near = np.zeros(len(C), bool)                     # fallback 1: weight 200 within 6 mm of a refined corner
        for cn in filter(None, os.environ.get('ANTARES_CORNER', '').split(';')):
            q = np.array([float(v) for v in cn.split(',')]); q[1] = -abs(q[1]); near |= np.linalg.norm(C - q, axis=1) < 6.0
        if (~near).any(): fit.append(dict(name=nm, pts=C[~near].tolist(), w=wj))
        if near.any(): fit.append(dict(name=nm + '_corner', pts=C[near].tolist(), w=200.0))
    wp = float(os.environ.get('ANTARES_PATCH_TARGET_W', 0))
    if wp > 0:                                          # the patch's own outer surface holds the skin under it (cut later)
        for nm, f in (('patch_front', fnpz), ('patch_tail', tnpz)):
            Z = np.load(f); V, Fz, Gz = Z['V'], Z['F'], Z['G']
            sel = np.isin(Gz, ['skin', 'shelf']); ids = np.unique(Fz[sel][Fz[sel] >= 0]); P = V[ids]; P = P[P[:, 1] <= 0.01]
            P = P[np.unique(np.round(P / 1.0).astype(int), axis=0, return_index=True)[1]]
            fit.append(dict(name=nm, pts=P.tolist(), w=wp))
    log('targets: dropped on patches', {k: v for k, v in drop.items() if v}, '| joint samples', {k: len(v) for k, v in chains.items()})
    json.dump(dict(T, fit=fit), open(os.path.join(work, 'targets.json'), 'w'))
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    ob, H, cen, full = build_cage(T, log)
    fr = fit_cage(ob, H, cen, full, T, lam, work, log)
    log('fit', json.dumps({k: v for k, v in fr.items() if k != 'per'}))
    for nm in chains: log('fit joint', nm, fr['per'].get(nm))
    co, fv = dense_skin(ob, level, log); tris = np.vstack([fv[:, [0, 1, 2]], fv[:, [0, 2, 3]]])
    np.savez(os.path.join(outdir, 'skin.npz'), co=co, tris=tris)
    bvh = BVHTree.FromPolygons(co.tolist(), fv.tolist(), all_triangles=False)
    rep = dict(lam=lam, fit={k: v for k, v in fr.items() if k != 'per'}, joint_fit={k: fr['per'].get(k) for k in chains})
    for nm, C in chains.items():                         # GA2 step: the joint chain to the fitted skin (both sides)
        d = np.array([bvh.find_nearest(p.tolist())[3] for p in C])
        rep['step_' + nm] = dict(median=round(float(np.median(d)), 4), p90=round(float(np.quantile(d, .9)), 4), max=round(float(d.max()), 4),
                                 at=C[int(np.argmax(d))].round(2).tolist())
        log('GA2 step', nm, rep['step_' + nm])
    FA = fairness(bvh, design_mask(T, co, fv), xrange=(-56.0, 64.7)); lim_n = FA['samples'] * 115 / 2290
    F = fidelity(T, bvh, bvh); pr = {k: F[k]['p90'] for k in PROT_ROWS}; pbad = {k: (pr[k], P_LIMITS[k]) for k in PROT_ROWS if pr[k] > P_LIMITS[k]}
    ga3 = FA['max'] <= 0.10 and FA['over'] <= lim_n and not pbad
    rep['GA3'] = dict(R1=FA, over_limit=round(lim_n, 1), prot=pr, pbad=pbad, pass_=ga3)
    log('GA3 body x -56..64.7 R1', json.dumps(FA), f'| over limit {lim_n:.0f}', '| protected', pr, 'over:', pbad, '->', 'PASS' if ga3 else 'FAIL')
    PVa = np.vstack([np.load(f)['V'] for f in (fnpz, tnpz)])          # second reading: the skin the shell keeps (patch area as a feature)
    FK = fairness(bvh, design_mask(T, co, fv, PVa), xrange=(-56.0, 64.7)); lk = FK['samples'] * 115 / 2290
    rep['GA3_kept'] = dict(R1=FK, over_limit=round(lk, 1), pass_=FK['max'] <= 0.10 and FK['over'] <= lk and not pbad)
    log('GA3 kept-skin reading (patch area within 2 mm masked like a feature) R1', json.dumps({k: FK[k] for k in ('max', 'at', 'over', 'samples')}), f'| over limit {lk:.0f}', '->', 'PASS' if rep['GA3_kept']['pass_'] else 'FAIL')
    g = {k: v['p90'] for k, v in F.items() if not v['guide']}; rep['GA4_skin'] = g
    log('GA4 (skin) curves p90 > 0.20:', {k: v for k, v in g.items() if v > 0.20})
    json.dump(rep, open(os.path.join(outdir, 'refit.json'), 'w'), indent=1, default=str)
    bo = bpy.data.objects.new('skin', mesh_from_arrays('skin', co, fv)); sc.collection.objects.link(bo); ob.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'refit.blend'), compress=True)
    log('REFIT DONE')


def _patch_chain_ids(npz):
    """Left-side joint chain as patch vertex ids (A4 boundary, §2 items 1-4), ordered from y 0 at the top outward/down."""
    Z = np.load(npz); V = Z['V']; J = json.loads(str(Z['joint']))
    order = ['top', 'end', 'rim', 'endc', 'roll_end'] if 'endc' in J else ['top', 'end', 'riser_end', 'rb_top_side', 'rim'] + (['roll_side', 'roll_end'] if 'roll_side' in J else [])
    ids = []; _patch_chain_ids.keys = []
    for k in order:
        L = list(J[k])
        if k == 'top' and abs(V[L[0], 1]) > abs(V[L[-1], 1]): L = L[::-1]
        elif ids and np.linalg.norm(V[L[-1]] - V[ids[-1]]) < np.linalg.norm(V[L[0]] - V[ids[-1]]): L = L[::-1]
        if ids and np.linalg.norm(V[L[0]] - V[ids[-1]]) > 1e-6 and k == 'roll_end' and np.linalg.norm(V[L[0]] - V[ids[-1]]) > 0.5: continue
        add = [i for i in L if not ids or i != ids[-1]]; ids += add; _patch_chain_ids.keys += [k] * len(add)
    return ids


JOINT_LIST = ['front:top', 'front:end', 'front:shelf', 'tail:top', 'tail:end', 'tail:riser_end', 'tail:rb_top_side', 'tail:rim']
ZIP_KEYS = dict(front=['top', 'end'], tail=['top', 'end', 'riser_end', 'rb_top_side', 'rim', 'roll_side', 'roll_end'])
JOINT_ALIAS = {'front:shelf': 'front:rim'}            # tail:rim is the rb end column (x 61.26)


def stitch_main(argv):
    """Blender: OUTDIR SKIN_NPZ FRONT_NPZ TAIL_NPZ -> the cut skin zipped to both patch joints with shared vertices
    (stitched.npz, stitched.blend) and GA2 (open joint edges, step) / GA5 (outer crossings) with their controls."""
    import bpy
    from mathutils.kdtree import KDTree
    from mathutils.bvhtree import BVHTree
    outdir, skn, fnpz, tnpz = argv[:4]; log = _log_to(os.path.join(outdir, 'stitch.log')); log('==== stitch', argv)
    S = np.load(skn); co = S['co'].astype(float); tris = S['tris']
    bvh0 = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
    PV, PF, PG, chains, ckeys = [], [], [], {}, {}
    off = len(co)
    for tag, f in (('front', fnpz), ('tail', tnpz)):
        Z = np.load(f); V = Z['V']; F = Z['F']; G = Z['G']
        kv = KDTree(len(V))
        for i, v in enumerate(V): kv.insert(v.tolist(), i)
        kv.balance()
        L = _patch_chain_ids(f); R = [kv.find((V[i] * [1, -1, 1]).tolist())[1] for i in L]
        K = _patch_chain_ids.keys
        ch, kk = (R[::-1] + L[1:], K[::-1] + K[1:]) if R[0] == L[0] else (R[::-1] + L, K[::-1] + K)
        chains[tag] = [off + i for i in ch]; ckeys[tag] = kk
        for fc, g in zip(F, G):
            if g == 'plate_front': continue                       # the separate plate blank is not part of the shell
            PF.append([off + i for i in fc if i >= 0]); PG.append(str(g))
        PV.append(V); off += len(V)
    PV = np.vstack(PV); allco = np.vstack([co, PV])
    pf_tri = [t for f in PF for t in ([f] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]])]
    pbvh = BVHTree.FromPolygons(allco.tolist(), pf_tri, all_triangles=True)
    log('patch faces', len(PF), 'chains', {k: len(v) for k, v in chains.items()})
    rep = {}
    for tag, ch in chains.items():                          # GA2 step: each joint vertex to the uncut fitted skin
        d = np.array([bvh0.find_nearest(allco[i].tolist())[3] for i in ch])
        rep['step_' + tag] = dict(median=round(float(np.median(d)), 4), p90=round(float(np.quantile(d, .9)), 4), max=round(float(d.max()), 4),
                                  n_over_015=int((d > 0.15).sum()), n=len(d), at=allco[ch[int(np.argmax(d))]].round(2).tolist())
        for kk in sorted(set(ckeys[tag])):
            m = np.array(ckeys[tag]) == kk
            rep['step_' + tag + ':' + kk] = dict(median=round(float(np.median(d[m])), 4), max=round(float(d[m].max()), 4), n_over_015=int((d[m] > 0.15).sum()),
                                                 at=allco[np.array(ch)[m][int(np.argmax(d[m]))]].round(2).tolist())
            log('GA2 step', tag, kk, rep['step_' + tag + ':' + kk])
    # cut: a skin triangle goes if the patch lies over it (its nearest patch point is not on a joint) or it is within
    # 0.25 of a joint chain
    import collections
    CH = np.vstack([resample3(allco[ch], 0.02) for ch in chains.values()]); kc = KDTree(len(CH))
    for i, v in enumerate(CH): kc.insert(v.tolist(), i)
    kc.balance()
    nbr = collections.defaultdict(set)                     # inward direction of the patch at each joint vertex
    for f in PF:
        for a_ in f: nbr[a_].update(f)
    CV, CM = [], []
    for tag_, ch in chains.items():
        cs = set(ch)
        for k, i in enumerate(ch):
            t = allco[ch[min(k + 1, len(ch) - 1)]] - allco[ch[max(k - 1, 0)]]; t /= max(np.linalg.norm(t), 1e-9)
            inn = [j for j in nbr[i] if j not in cs]
            m = (allco[inn].mean(0) - allco[i]) if inn else np.zeros(3); m -= np.dot(m, t) * t
            if not os.environ.get('ANTARES_C2_CUT') and (tag_, ckeys[tag_][k]) == ('front', 'top'):   # C3 item 3: at the bonnet lip the cut runs along the skin's own normal
                ns = np.array(bvh0.find_nearest(allco[i].tolist())[1]); mm = np.cross(ns, t)
                if np.linalg.norm(mm) > 1e-9: m = mm if np.dot(mm, m) >= 0 else -mm
            CV.append(allco[i]); CM.append(m / max(np.linalg.norm(m), 1e-9))
    CV, CM = np.array(CV), np.array(CM); km = KDTree(len(CV))
    for i, v in enumerate(CV): km.insert(v.tolist(), i)
    km.balance()
    cen = co[tris].mean(1); cut = np.zeros(len(tris), bool)
    # C3: the rb under-roll now ends on its bottom row (level, z zrb); the skin's floor below it is kept (joint rule)
    zrb = -1e9 if os.environ.get('ANTARES_C2_CUT') else float(np.load(tnpz)['V'][:, 2].min())
    Zt = np.load(tnpz); Jt = json.loads(str(Zt['joint'])); rbp = None
    if 'roll_side' in Jt and zrb > -1e8:            # the bottom row's plan outline (both halves): skin floor inside it stays
        Lr = Zt['V'][Jt['roll_end']][:, :2]; Lr = Lr if Lr[0, 1] < Lr[-1, 1] else Lr[::-1]
        Rr = (Lr * [1, -1])[::-1]; rbp = np.r_[[[40.0, Lr[0, 1]]], Lr, Rr[1:], [[40.0, Rr[-1, 1]]]]
    for k, c in enumerate(cen):
        if c[0] > -50 and c[0] < 58: continue
        q, _, dc = kc.find(c.tolist())
        if dc < 0.25: cut[k] = True; continue
        if rbp is not None and c[0] > 61.3 and c[2] < zrb - 0.05:
            if not inside_poly(c[None, :2], rbp)[0]: cut[k] = True
            continue
        if (c[0] > 61.3 and zrb - 0.05 <= c[2] < 12.6) or (c[0] < -58.5 and c[2] < 8.5):
            if pbvh.find_nearest(c.tolist(), 3.0)[0] is not None: cut[k] = True; continue
        if dc < 4.0:
            j = km.find(c.tolist())[1]
            if np.dot(c - np.array(q), CM[j]) > 0: cut[k] = True; continue
        if dc < 4.0: continue
        hit = pbvh.find_nearest(c.tolist(), 3.0)
        if hit[0] is not None: cut[k] = True; continue
        if os.environ.get('ANTARES_C2_CUT'): continue           # control: the c2 cut (keeps the skin flaring past the patch)
        rd = c - np.array([0.0, 0.0, 18.0]); rd /= np.linalg.norm(rd)      # C3: skin over or under the patch along the radial
        if pbvh.ray_cast(c.tolist(), (-rd).tolist(), 15.0)[0] is not None or pbvh.ray_cast(c.tolist(), rd.tolist(), 15.0)[0] is not None:
            cut[k] = True
    keep = tris[~cut]
    # drop islands left under the patch (components much smaller than the body)
    import collections
    par = np.arange(len(co))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in keep:
        a, b, c = fd(t[0]), fd(t[1]), fd(t[2]); par[b] = a; par[fd(c)] = a
    root = np.array([fd(t[0]) for t in keep]); cnt = collections.Counter(root.tolist())
    big = {r for r, n in cnt.items() if n > 2000}; keep = keep[np.isin(root, list(big))]
    log('cut skin tris', int(cut.sum()), 'kept', len(keep), 'components kept', len(big), 'of', len(cnt))
    # open boundary of the cut skin near each chain -> ordered run -> zip on the chain's arc length
    E = np.sort(np.r_[keep[:, [0, 1]], keep[:, [1, 2]], keep[:, [2, 0]]], 1); u, c = np.unique(E, axis=0, return_counts=True)
    bnd = u[c == 1]
    zips = []; ZIP_NEAR = float(os.environ.get('ANTARES_ZIP_NEAR', '0.8'))
    E0 = np.sort(np.r_[tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], 1); u0, c0 = np.unique(E0, axis=0, return_counts=True)
    # C3: the uncut skin's own open edges (wheel openings, sill) are never zipped to a joint
    ob0 = set() if os.environ.get('ANTARES_ZIP_LONGEST') else set(u0[c0 == 1].ravel().tolist())
    for tag, ch in chains.items():
        P = allco[ch]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        kp = KDTree(len(P))
        for i, v in enumerate(P): kp.insert(v.tolist(), i)
        kp.balance()
        near = lambda v: kc.find(co[v].tolist())[2] < ZIP_NEAR and kp.find(co[v].tolist())[2] < 3.0 and v not in ob0
        if tag == list(chains)[0]:
            adj = collections.defaultdict(list); eid = {}
            for k, (a, b) in enumerate(bnd): adj[a].append((b, k)); adj[b].append((a, k))
            used = np.zeros(len(bnd), bool); loops = []
            for k0 in range(len(bnd)):
                if used[k0]: continue
                used[k0] = True; a, b = bnd[k0]; L = [a, b]
                while b != a:
                    nx = [(w, k) for w, k in adj[b] if not used[k]]
                    if not nx: break
                    w, k = nx[0]; used[k] = True; L.append(w); b = w
                loops.append(L[:-1] if L[-1] == L[0] else L)
            log('cut skin boundary loops', len(loops), 'sizes', sorted(len(L) for L in loops)[-8:])
        best = []; allruns = []
        for L in loops:
            fl = np.array([near(v) for v in L]); n = len(L)
            if fl.any() and not fl.all():                     # close short gaps (<= 15 vertices) inside a near run
                k = int(np.argmax(fl)); fr = np.r_[fl[k:], fl[:k]]; i = 0
                while i < n:
                    if not fr[i]:
                        j = i
                        while j < n and not fr[j]: j += 1
                        if j < n and j - i <= 15: fr[i:j] = True
                        i = j
                    else: i += 1
                fl = np.r_[fr[n - k:], fr[:n - k]]
            if not fl.any(): continue
            if fl.all(): run = L
            else:
                k = int(np.argmin(fl)); Lr = L[k:] + L[:k]; flr = np.r_[fl[k:], fl[:k]]; run, cur = [], []
                for v, f_ in zip(Lr, flr):
                    if f_: cur.append(v)
                    else:
                        if len(cur) > len(run): run = cur
                        cur = []
                if len(cur) > len(run): run = cur
            if len(run) > len(best): best = run
            if fl.all(): allruns.append(list(run))
            else:                                               # C3: every near run, not just the longest
                k = int(np.argmin(fl)); Lr = L[k:] + L[:k]; flr = np.r_[fl[k:], fl[:k]]; cur = []
                for v, f_ in zip(Lr + [None], list(flr) + [False]):
                    if f_: cur.append(v)
                    else:
                        if len(cur) >= 4: allruns.append(cur)
                        cur = []
            if fl.sum() > 20:
                dd = np.array([kc.find(co[v].tolist())[2] for v in L]); runs = np.diff(np.r_[0, fl.astype(int), 0]); 
                log('dbg', tag, 'loop', n, 'near', int(fl.sum()), 'runs', int((runs == 1).sum()), 'dc pct', np.quantile(dd, [.1, .5, .9]).round(2).tolist(),
                    'far pts', co[np.array(L)[~fl]][::max(1, int((~fl).sum()) // 6)].round(1).tolist()[:7])
        path = best
        # parameter of each run vertex on the chain (projection to the nearest chain segment)
        def proj(x):
            j = kp.find(x.tolist())[1]; best_t, best_d = d[j], 1e9
            for a in (j - 1, j):
                if a < 0 or a + 1 >= len(P): continue
                e = P[a + 1] - P[a]; t = np.clip(np.dot(x - P[a], e) / max(np.dot(e, e), 1e-12), 0, 1); q = P[a] + t * e
                dd = np.linalg.norm(x - q)
                if dd < best_d: best_d, best_t = dd, d[a] + t * (d[a + 1] - d[a])
            return best_t
        def zip_piece(path, ur):
            i0, i1 = int(np.searchsorted(d, ur[0])), int(np.searchsorted(d, ur[-1], side='right')) - 1
            i0 = max(0, min(i0, len(ch) - 1)); i1 = max(i0, i1)
            if ur[0] - d[max(i0 - 1, 0)] < 0.5 and i0 > 0: i0 -= 1
            if i1 + 1 < len(ch) and d[i1 + 1] - ur[-1] < 0.5: i1 += 1
            ca, ua = ch[i0:i1 + 1], d[i0:i1 + 1]; i = j = 0; T = []
            while i < len(ca) - 1 or j < len(path) - 1:
                if j == len(path) - 1 or (i < len(ca) - 1 and ua[i + 1] <= ur[j + 1]): T.append((ca[i], ca[i + 1], path[j])); i += 1
                else: T.append((ca[i], path[j + 1], path[j])); j += 1
            return T, i0, i1
        if os.environ.get('ANTARES_ZIP_LONGEST'):         # control: c2's single longest run
            pieces = [best]
        else:                                              # C3: every near run, split where its chain parameter turns back
            pieces = []
            for run in allruns:
                ur = np.array([proj(co[v]) for v in run])
                if ur[0] > ur[-1]: run, ur = run[::-1], ur[::-1]
                cut_at = [0] + [k for k in range(1, len(ur)) if ur[k] < ur[k - 1] - 1.0 or ur[k] - ur[k - 1] > 3.0] + [len(ur)]
                for a_, b_ in zip(cut_at[:-1], cut_at[1:]):
                    if b_ - a_ >= 4: pieces.append(run[a_:b_])
        T_all, used_iv, nrun = [], [], 0
        kk_arr = np.array(ckeys[tag]); okk = np.isin(kk_arr, ZIP_KEYS[tag])
        for path in sorted(pieces, key=len, reverse=True):
            ur = np.array([proj(co[v]) for v in path])
            if ur[0] > ur[-1]: path, ur = path[::-1], ur[::-1]
            ur = np.maximum.accumulate(ur)
            m_ = (d >= ur[0] - 1e-6) & (d <= ur[-1] + 1e-6)
            if path is not best and m_.any() and okk[m_].mean() < 0.5: continue       # not a skin joint (wheel opening)
            if any(min(ur[-1], b) - max(ur[0], a) > 0.3 for a, b in used_iv): continue      # chain span already zipped
            T, i0, i1 = zip_piece(path, ur); T_all += T; used_iv.append((float(ur[0]), float(ur[-1]))); nrun += len(path)
        if not os.environ.get('ANTARES_ZIP_LONGEST') and not os.environ.get('ANTARES_NO_GAPFILL'):
            # C3: close single joint edges left between zip pieces with one triangle to the nearest skin boundary vertex
            ze = {tuple(sorted(e)) for tr_ in T_all for e in zip(tr_, tr_[1:] + tr_[:1])}
            bv = np.array(sorted({v for L in loops for v in L} - ob0), int); nfill = 0
            if len(bv):
                for k in range(len(ch) - 1):
                    a_, b_ = ch[k], ch[k + 1]
                    k1, k2 = ckeys[tag][k], ckeys[tag][k + 1]
                    listed = {JOINT_ALIAS.get(j_, j_) for j_ in JOINT_LIST}
                    if not ((k1 == k2 and f'{tag}:{k1}' in listed) or {k1, k2} == {'end', 'rim'}) or tuple(sorted((a_, b_))) in ze: continue
                    m = (allco[a_] + allco[b_]) / 2; dd = np.linalg.norm(co[bv] - m, axis=1); j = int(np.argmin(dd))
                    if dd[j] <= ZIP_NEAR: T_all.append((a_, b_, int(bv[j]))); nfill += 1
            log('zip gap fill', tag, nfill)
        zips += T_all; iv = sorted(used_iv)
        log('zip keys', tag, {kk_: [round(float(d[kk_arr == kk_].min()), 2), round(float(d[kk_arr == kk_].max()), 2)] for kk_ in dict.fromkeys(ckeys[tag])})
        rep['zip_' + tag] = dict(run=nrun, pieces=len(iv), spans=[[round(a, 2), round(b, 2)] for a, b in iv],
                                 chain_len=round(float(d[-1]), 2), chain_n=len(ch), tris=len(T_all))
        log('zip', tag, rep['zip_' + tag])
    # orient zip triangles like the neighbouring skin (outward): flip if the normal faces the body centre line
    Z3 = []
    for t in zips:
        A = allco[list(t)]; n = np.cross(A[1] - A[0], A[2] - A[0]); c = A.mean(0)
        hit = bvh0.find_nearest(c.tolist()); Z3.append(list(t) if np.dot(n, hit[1]) >= 0 else list(t)[::-1])
    def openj(faces):
        Ef = np.sort(np.array([e for f in faces for e in zip(f, f[1:] + f[:1])]), 1)
        uu, cc = np.unique(Ef, axis=0, return_counts=True); cnt = {tuple(e): n for e, n in zip(uu.tolist(), cc)}
        out = {}
        for tag, ch in chains.items():
            for k, e in enumerate(zip(ch[:-1], ch[1:])):
                if cnt.get(tuple(sorted(e)), 0) == 1:
                    kk = ckeys[tag][k] if ckeys[tag][k] == ckeys[tag][k + 1] else ckeys[tag][k] + '|' + ckeys[tag][k + 1]
                    out[tag + ':' + kk] = out.get(tag + ':' + kk, 0) + 1
                    openj.at.setdefault(tag + ':' + kk, []).append(allco[list(e)].mean(0).round(2).tolist())
        return out
    openj.at = {}
    faces_un = [list(t) for t in keep] + PF
    faces = faces_un + Z3
    oj = openj(faces); rep['open_at'] = {k: v[:8] for k, v in openj.at.items() if 'roll' not in k and 'endc' not in k and k != 'front:rim'}
    log('open joint edges at', rep['open_at']); oj0 = openj(faces_un); rep['open_joint_edges'] = oj; rep['control_unstitched_open'] = oj0
    lim = lambda r: r['median'] <= 0.05 and r['max'] <= 0.15
    # Q3: the frozen joint list (skin-adjoining chains only; the front rim, endc and roll_end border the wheel opening and
    # underside). Each listed joint must exist, have 0 open edges and its step within median 0.05 / max 0.15.
    present = {f'{t}:{k}' for t in chains for k in set(ckeys[t])}
    drop = set(filter(None, os.environ.get('ANTARES_DROP_JOINT', '').split(',')))      # Q3 control: a joint removed
    present -= drop
    res = {}
    for jk in JOINT_LIST:
        alias = JOINT_ALIAS.get(jk, jk)
        if alias not in present: res[jk] = 'MISSING'; continue
        if jk == 'front:shelf':                       # the shelf edge ends at one point P_F: the end/rim junction vertex
            t_, k_ = alias.split(':'); ch = chains[t_]; kk = ckeys[t_]
            i = next(j for j in range(1, len(ch)) if kk[j - 1] == 'end' and kk[j] == 'rim'); d = bvh0.find_nearest(allco[ch[i]].tolist())[3]
            res[jk] = dict(open=sum(v for k, v in oj.items() if k in ('front:end|rim', 'front:rim|end')), step_max=round(float(d), 4))
            res[jk]['ok'] = res[jk]['open'] == 0 and d <= 0.15; continue
        r = rep.get('step_' + alias, dict(median=0, max=0)); o = oj.get(alias, 0)
        res[jk] = dict(open=o, step_median=r['median'], step_max=r['max'], ok=o == 0 and lim(r))
    ga2 = all(isinstance(v, dict) and v['ok'] for v in res.values())
    rep['GA2_frozen'] = res
    log('GA2 frozen joint list', res, '| all open', oj, '->', 'PASS' if ga2 else 'FAIL' + (' (CONTROL run, dropped ' + ','.join(drop) + ')' if drop else ''))
    log('GA2 CONTROL unstitched copy open joint edges', oj0, '->', 'FAIL (control works)' if any(oj0.values()) else 'PASS (control BROKEN)')
    log('GA2 CONTROL 37 graft F1 median 0.51 / max 2.68 ->', 'FAIL (control works)' if not lim(dict(median=0.51, max=2.68)) else 'PASS (BROKEN)')
    rep['GA2'] = ga2
    # GA5: outer-to-outer crossings over the stitched shell near the patches (x < -45 or x > 40)
    fv = np.array([f + [f[-1]] * (4 - len(f)) for f in faces], int)
    cx = allco[fv].mean(1)[:, 0]; loc = np.flatnonzero((cx < -45) | (cx > 40))
    u_, inv = np.unique(fv[loc], return_inverse=True); co_l = allco[u_]; fv_l = inv.reshape(-1, 4)
    nx, w = crossings(co_l, fv_l, log); rep['GA5'] = dict(n=nx, where=w)
    nsk, npf = len(keep), len(PF); cls = lambda f: 'skin' if f < nsk else ('patch' if f < nsk + npf else 'zip')
    import collections as _c
    pc = _c.Counter(tuple(sorted((cls(loc[p]), cls(loc[q])))) for p, q in crossings.pairs); log('GA5 classes', dict(pc))
    gp = _c.Counter(tuple(sorted((PG[loc[p] - nsk], PG[loc[q] - nsk]))) for p, q in crossings.pairs if cls(loc[p]) == cls(loc[q]) == 'patch')
    log('GA5 patch-patch groups', dict(gp))
    for kind in set(pc):
        P_ = [allco[fv[loc[p]]].mean(0).round(1).tolist() for p, q in crossings.pairs if tuple(sorted((cls(loc[p]), cls(loc[q])))) == kind]
        log('GA5', kind, 'x hist', np.histogram([q[0] for q in P_], bins=[-80, -70, -65, -60, -55, -45, 40, 60, 65, 70, 80])[0].tolist(), P_[:4])
    log('GA5 crossings (outer shell incl. patch-vs-body, ends)', nx, w, '->', 'PASS' if nx == 0 else 'FAIL')
    pf = np.flatnonzero(np.array([len(set(f)) == 4 for f in fv_l]))
    f0 = pf[len(pf) // 2]; c0 = co_l[fv_l[f0]].mean(0); th = np.radians(30); Rm = np.array([[1, 0, 0], [0, np.cos(th), -np.sin(th)], [0, np.sin(th), np.cos(th)]])
    nb = np.flatnonzero(np.linalg.norm(co_l[fv_l].mean(1) - c0, axis=1) < 3)
    dup = (co_l[fv_l[f0]] - c0) * 3 @ Rm.T + c0
    nx_c, _ = crossings(np.vstack([co_l, dup]), np.vstack([fv_l[nb], [len(co_l) + np.arange(4)]]), log)
    log('GA5 CONTROL tilted duplicate patch ->', nx_c, 'FAIL (control works)' if nx_c > 0 else 'PASS (control BROKEN)')
    rep['GA5_control'] = nx_c
    json.dump(rep, open(os.path.join(outdir, 'stitch.json'), 'w'), indent=1, default=str)
    np.savez(os.path.join(outdir, 'stitched.npz'), co=allco, fv=fv, nskin=len(keep), npatch=len(PF))
    used = np.unique(np.r_[keep.ravel(), np.array(Z3, int).ravel()]); remap = np.full(len(allco), -1); remap[used] = np.arange(len(used))
    np.savez(os.path.join(outdir, 'skin_cut.npz'), co=allco[used], tris=remap[np.r_[keep, np.array(Z3, int)]])
    if len(argv) > 4:                                       # GA4 on the stitched outer shell (skin + patches)
        T = json.load(open(argv[4])); ft = [f[:3] if f[3] == f[2] else f for f in fv.tolist()]
        sb = BVHTree.FromPolygons(allco.tolist(), ft, all_triangles=False); F = fidelity(T, sb, sb)
        g = {k: v['p90'] for k, v in F.items() if not v['guide']}; bad = {k: v for k, v in g.items() if v > 0.20}
        rep['GA4'] = dict(p90=g, over=bad, pass_=not bad); json.dump(rep, open(os.path.join(outdir, 'stitch.json'), 'w'), indent=1, default=str)
        PVs = allco[np.unique(np.array([v for f in PF for v in f]))]
        FK = fairness(sb, design_mask(T, allco, fv, PVs), xrange=(-56.0, 64.7)); lk = FK['samples'] * 115 / 2290
        rep['R1_shell'] = dict(R1={k: FK[k] for k in ('max', 'at', 'over', 'samples')}, over_limit=round(lk, 1))
        log('GA3 R1 on the stitched shell (patches masked like features, 2 mm)', rep['R1_shell'], '->', 'PASS' if FK['max'] <= 0.10 and FK['over'] <= lk else 'FAIL', '| hot', FK.get('hot', [])[:6])
        log('GA4 stitched shell: curves p90 > 0.20', bad, '->', 'PASS' if not bad else 'FAIL', '| all', {k: round(v, 3) for k, v in sorted(g.items(), key=lambda kv: -kv[1])})
    log('STITCH DONE')


FRONT_OUTLINES = [('headlamp', 'nose', 'headlamp', 0.0), ('grille', 'nose', 'grille', 0.0),
                  ('grille_slat_1', 'nose', 'slat1_c', PATCH_DEPTH['slat']), ('grille_slat_2', 'nose', 'slat2_c', PATCH_DEPTH['slat']),
                  ('indicator_split', 'nose', 'div_c', 0.0), ('foglamp', 'fb', 'fog', 0.0),
                  ('bumper_front_strip', 'fb', 'strip_c', PATCH_DEPTH['strip']), ('bumper_front_top', 'fb', 'step', 0.0)]


def ga1_outline(dz, D, M, info, name, piece, key, d, moved=None, snap=None):
    """GA1 on one outline: each mesh vertex = band_point(s, z) (+ the proud offset) within 0.001, and the 3-D outline
    (vertices and chord midpoints) against the design curve p90 <= 0.02, max <= 0.05."""
    from scipy.spatial import cKDTree
    cv = D['curves'][name]; pc = info[piece]; ids = pc['poly'][key]; A = pc['A']
    dv = {}
    for (v, dd) in pc['cp']: dv.setdefault(v, []).append(dd)
    dl = np.array([round(d, 4) if (v, round(d, 4)) in pc['cp'] else min(dv[v], key=abs) for v in ids])   # where an outline
    V = np.array([M.V[pc['cp'][(v, dd)]] for v, dd in zip(ids, dl)])          # borders only recesses (lamp meets shut) its floor
    if moved is not None: V[moved] += 0.1 * band_normal(dz, pc['band'], A[[ids[moved]], 0], A[[ids[moved]], 1])[0]
    if snap is not None: V = snap(V)
    E = np.array([dz.band_point(cv, s, z) for s, z in A[ids]])
    E = E - dl[:, None] * band_normal(dz, pc['band'], A[ids, 0], A[ids, 1])
    e1 = np.linalg.norm(V - E, axis=1).max()
    t = np.linspace(0, 1, 20000); sz = dz.bspline(cv['cp'], t); Q = dz.evaluate(cv, 20000)
    if d: Q = Q - d * band_normal(dz, pc['band'], sz[:, 0], sz[:, 1])
    if np.any(dl != d):                         # judge the curve distance on the outline's own level
        V = V + (dl - d)[:, None] * band_normal(dz, pc['band'], A[ids, 0], A[ids, 1])
    X = np.r_[V, 0.5 * (V[1:] + V[:-1])]; dd, j = cKDTree(Q).query(X)
    span = (j > 0) & (j < len(Q) - 1); ext = int((~span).sum()) if not cv.get('closed') and name not in ('grille',) else 0
    if ext: dd = dd[span]          # an edge line extended to meet its lamp rim: judged over the design span
    p90, mx = float(np.quantile(dd, 0.9)), float(dd.max())
    ok = e1 <= 0.001 and p90 <= 0.02 and mx <= 0.05
    return dict(n=len(ids), vertex_max=round(float(e1), 5), p90=round(p90, 4), max=round(mx, 4), beyond_end=ext, pass_=bool(ok))


def ga7_insets(dz, M, info, regions=('headlamp', 'indicator', 'grille', 'slat', 'fog', 'strip'), pieces=('nose', 'fb')):
    """GA7: each inset floor's measured depth below the band surface (nearest point on a 0.03 grid of the band) and the
    wall angle to the floor normal."""
    from scipy.spatial import cKDTree
    V = np.array(M.V); out = {}
    vf = {}
    for k, (f, g) in enumerate(zip(M.F, M.G)):
        if ':' not in g:
            for v in f: vf.setdefault(v, []).append(k)
    fn = []
    for f in M.F:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]; fn.append(np.cross(b - a, c - a))          # area-weighted
    fn = np.array(fn)
    for piece in pieces:
        pc = info[piece]; A = pc['A']
        for reg in regions:
            want = PATCH_DEPTH[reg]; tol = 0.05 if reg == 'grille' else 0.03
            vs = sorted({pc['cp'][(v, round(dd, 4))] for (v, dd) in pc['cp'] if False} | set())
            tri_ids = [i for i, l in enumerate(pc['lab']) if l == reg]
            if not tri_ids: continue
            sv = sorted(set(pc['tri'][tri_ids].ravel()))
            fl = [pc['cp'][k] for k in ((v, round(want, 4)) for v in sv) if k in pc['cp']]
            if not fl: fl = [pc['cp'][(v, 0.0)] for v in sv if (v, 0.0) in pc['cp']]
            lo, hi = A[sv].min(0) - 0.5, A[sv].max(0) + 0.5
            zl_, zh_ = (dz.CURVES[b]['cp'][0][2] for b in pc['band'][:2])                # the band surface itself, s >= 0
            gs, gz = np.meshgrid(np.arange(max(lo[0], 0.0) if len(pc['band']) < 3 else lo[0], hi[0], 0.03), np.arange(max(lo[1], zl_), min(hi[1], zh_ + 0.1), 0.03))
            S = band_xyz(dz, pc['band'], gs.ravel(), gz.ravel()); dist = cKDTree(S).query(V[fl])[0]
            if want < 0: dist = -dist
            dev = float(np.abs(dist - want).max())
            ang = []
            for k, (f, g) in enumerate(zip(M.F, M.G)):
                if g != reg + ':wall' or len(f) != 4: continue
                for i0, i1 in ((0, 3), (1, 2)):
                    e = V[f[i1]] - V[f[i0]]; e /= np.linalg.norm(e) + 1e-30
                    # the floor end of the wall edge is the end that carries this inset's floor faces (quad order varies)
                    fa, fb_ = ([q for q in vf.get(f[k], []) if M.G[q] == reg] for k in (i1, i0))
                    fv = fa or fb_ or vf.get(f[i1 if want > 0 else i0], [])
                    if fv:
                        n = fn[fv].mean(0); n /= np.linalg.norm(n) + 1e-30; ang.append(np.degrees(np.arccos(min(1, abs(e @ n)))))
            amax = float(max(ang)) if ang else (0.0 if want == 0 else 90.0)      # a flush region has no walls of its own
            gate = reg != 'strip'
            out[f'{piece}:{reg}'] = dict(want=want, depth_min=round(float(dist.min()), 4), depth_max=round(float(dist.max()), 4),
                                         dev_max=round(dev, 4), tol=tol, walls=len(ang) // 2, wall_angle_max=round(amax, 2),
                                         pass_=bool(dev <= tol and amax <= 5.0) if gate else None)
    return out


def _skin_snapper(npz):
    """Nearest point on a skin mesh (npz co, fv triangles): emulates build 2's snapped headlamp (GA1 control)."""
    from scipy.spatial import cKDTree
    Z = np.load(npz); co, fv = Z['co'], Z['tris']; Cc = co[fv].mean(1); kd = cKDTree(Cc)

    def snap(P):
        out = []
        for p in P:
            idx = kd.query(p, 24)[1]; A, B, C = co[fv[idx, 0]], co[fv[idx, 1]], co[fv[idx, 2]]
            bary, d2 = closest_on_tris(np.repeat(p[None], len(idx), 0), A, B, C); j = int(np.argmin(d2))
            out.append(bary[j, 0] * A[j] + bary[j, 1] * B[j] + bary[j, 2] * C[j])
        return np.array(out)
    return snap


def _face_n(M, f):
    a, b, c = (np.array(M.V[i]) for i in f[:3]); n = np.cross(b - a, c - a); return n / (np.linalg.norm(n) + 1e-15)


def g1_fog_chin(dz, M, info):
    """C1 G1: fog-lamp floor normals within 20 deg of horizontal-forward (elevation |asin nz|, and facing -x); the chin
    lip's lower edge (the centre column, where S turns back to vertical below the tuck) within 0.30 of (-71.66, 8.6)."""
    el = []; fw = []
    for f, g in zip(M.F, M.G):
        if g != 'fog': continue
        n = _face_n(M, f); el.append(np.degrees(np.arcsin(min(1.0, abs(n[2]))))); fw.append(n[0] < 0)
    el = np.array(el); r = dict(faces=len(el), elev_max=round(float(el.max()), 2), elev_p90=round(float(np.quantile(el, 0.9)), 2),
                                forward=bool(np.all(fw)), z_crease=info.get('chin', {}).get('z_crease'))
    r['normal_pass'] = bool(r['elev_max'] <= 20.0 and r['forward'])
    pc = info['fb']; A = pc['A']; col = np.flatnonzero(np.abs(A[:, 0]) < 1e-9); col = col[np.argsort(A[col, 1])]
    X = np.array([M.V[pc['cp'][(v, 0.0)]] for v in col]); x0 = X[0, 0]
    k = int(np.argmax(np.abs(X[:, 0] - x0) > 0.05)); E = X[max(k - 1, 0)]
    r['chin_edge'] = [round(float(E[0]), 3), round(float(E[2]), 3)]
    r['chin_dist'] = round(float(np.hypot(E[0] + 71.66, E[2] - 8.6)), 3); r['chin_pass'] = bool(r['chin_dist'] <= 0.30)
    r['pass_'] = r['normal_pass'] and r['chin_pass']; return r


def g2_slats(dz, M, info):
    """C1 G2 on the half mesh: slat bars = connected 'slat' floor components; count 2, 3-D width 0.40 +- 0.03 (top edge to
    bottom edge), tops 0.15 +- 0.03 below S."""
    pc = info['nose']; A = pc['A']; inv = {m: (v, d) for (v, d), m in pc['cp'].items()}
    fs = [f for f, g in zip(M.F, M.G) if g == 'slat']; par = {}

    def fd(a):
        while par.setdefault(a, a) != a: a = par[a]
        return a
    for f in fs:
        for v in f[1:]: par[fd(v)] = fd(f[0])
    comps = {}
    for f in fs: comps.setdefault(fd(f[0]), set()).update(f)
    bars = []
    for vs in comps.values():
        vs = sorted(vs); sv = np.array([A[inv[m][0]] for m in vs]); P = np.array([M.V[m] for m in vs])
        P0 = band_xyz(dz, pc['band'], sv[:, 0], sv[:, 1]); N = band_normal(dz, pc['band'], sv[:, 0], sv[:, 1])
        dep = ((P0 - P) * N).sum(1); zt, zb = sv[:, 1].max(), sv[:, 1].min()
        T, B = P[np.abs(sv[:, 1] - zt) < 1e-6], P[np.abs(sv[:, 1] - zb) < 1e-6]
        from scipy.spatial import cKDTree
        w = cKDTree(B).query(T)[0]
        bars.append(dict(z=[round(float(zb), 3), round(float(zt), 3)], width_min=round(float(w.min()), 3), width_max=round(float(w.max()), 3),
                         top_depth=[round(float(dep.min()), 3), round(float(dep.max()), 3)]))
    ok = len(bars) == 2 and all(abs(b['width_min'] - 0.40) <= 0.03 and abs(b['width_max'] - 0.40) <= 0.03 and
                                abs(b['top_depth'][0] - 0.15) <= 0.03 and abs(b['top_depth'][1] - 0.15) <= 0.03 for b in bars)
    return dict(count=len(bars), bars=bars, pass_=bool(ok))


def g3_plate(dz, pl):
    """C1 G3: the plate's 4 corners (and its whole top rim) on S + 0.30 along S's normal within 0.01."""
    A = pl['A']; n = len(A); dev = {}
    for tag, v in pl['corners'].items():
        E = dz.band_xyz(pl['band'][0], pl['band'][1], A[[v], 0], A[[v], 1], {}) + PLATE_PROUD * _plate_normal(dz, pl['band'], A[[v], 0], A[[v], 1])
        dev[tag] = round(float(np.linalg.norm(pl['V'][v] - E[0])), 4)
    E = dz.band_xyz(pl['band'][0], pl['band'][1], A[:, 0], A[:, 1], {}) + PLATE_PROUD * _plate_normal(dz, pl['band'], A[:, 0], A[:, 1])
    return dict(corners=dev, top_max=round(float(np.linalg.norm(pl['V'][:n] - E, axis=1).max()), 4),
                s_span=[round(float(A[:, 0].min()), 3), round(float(A[:, 0].max()), 3)], pass_=bool(max(dev.values()) <= 0.01))


def front_c1_gates(dz, D, M, info, L):
    """C1 G1-G3 with their negative controls."""
    out = {}
    g1 = g1_fog_chin(dz, M, info); out['G1'] = g1; L.append('G1 fog/chin: ' + json.dumps(g1))
    ctl = os.environ.get('ANTARES_G1_CONTROL', '/Volumes/BigMac_Ext/copilot_tmp/antares_r20/d8/design-d8S.json')
    keep = dict(dz.CURVES); Ds = dz.jload(ctl); dz.CURVES.clear(); dz.CURVES.update(Ds['curves'])
    try:
        Ms, infos = patch_front(dz, Ds); c = g1_fog_chin(dz, Ms, infos)
    finally:
        dz.CURVES.clear(); dz.CURVES.update(keep)
    L.append(f'G1 {"PASS" if g1["normal_pass"] else "FAIL"} | CONTROL d8S profile ({os.path.basename(ctl)}) -> fog elev_max {c["elev_max"]} p90 {c["elev_p90"]}' +
             (' FAIL (control works)' if not c['normal_pass'] else ' PASS (CONTROL BROKEN)'))
    g2 = g2_slats(dz, M, info); out['G2'] = g2; L.append('G2 slats: ' + json.dumps(g2))
    os.environ['ANTARES_EMPTY_GRILLE'] = '1'
    try:
        Me, infoe = patch_front(dz, D); c = g2_slats(dz, Me, infoe)
    finally:
        del os.environ['ANTARES_EMPTY_GRILLE']
    L.append(f'G2 {"PASS" if g2["pass_"] else "FAIL"} | CONTROL empty grille -> count {c["count"]}' + (' FAIL (control works)' if not c['pass_'] else ' PASS (CONTROL BROKEN)'))
    if info.get('plate'):
        g3 = g3_plate(dz, info['plate']); out['G3'] = g3; L.append('G3 plate: ' + json.dumps(g3))
        c = g3_plate(dz, plate_slab(dz, D, proud=0.0))
        L.append(f'G3 {"PASS" if g3["pass_"] else "FAIL"} | CONTROL plate at 0 proud -> corners {c["corners"]}' + (' FAIL (control works)' if not c['pass_'] else ' PASS (CONTROL BROKEN)'))
    return out


def patch_main(argv):
    """python3 body.py patch OUTDIR [SKIN_NPZ]: front patch -> OUTDIR/front_patch.npz and the GA1 / GA7 lines."""
    out = argv[0]; os.makedirs(out, exist_ok=True); dz, D = _dz_live(); t0 = time.time(); L = []
    M, info = patch_front(dz, D)
    L.append(f'front patch: {info["pieces"]} top bump {info["top_bump"]} ({time.time() - t0:.0f}s)')
    G1 = {}
    for name, piece, key, d in FRONT_OUTLINES:
        G1[name] = ga1_outline(dz, D, M, info, name, piece, key, d)
        L.append(f'GA1 {name}: ' + json.dumps(G1[name]))
    ok1 = all(v['pass_'] for v in G1.values())
    c1 = ga1_outline(dz, D, M, info, 'headlamp', 'nose', 'headlamp', 0.0, moved=len(info['nose']['poly']['headlamp']) // 3)
    L.append(f'GA1 {"PASS" if ok1 else "FAIL"} | CONTROL one headlamp vertex moved 0.1 -> ' + json.dumps(c1) + (' FAIL (control works)' if not c1['pass_'] else ' PASS (CONTROL BROKEN)'))
    if len(argv) > 1:
        c2 = ga1_outline(dz, D, M, info, 'headlamp', 'nose', 'headlamp', 0.0, snap=_skin_snapper(argv[1]))
        L.append('GA1 CONTROL headlamp snapped to the d7 fit skin (emulates build 2) -> ' + json.dumps(c2) + (' FAIL (control works)' if not c2['pass_'] else ' PASS (CONTROL BROKEN)'))
    if hasattr(dz, 'PROFILE_OFFSET'):
        keep = dz.PROFILE_OFFSET; dz.PROFILE_OFFSET = False                  # ANTARES_RULED_BANDS=1: judge against delta = 0
        try:
            c3 = {n: ga1_outline(dz, D, M, info, n, pc_, k, d) for n, pc_, k, d in FRONT_OUTLINES if n in ('foglamp', 'headlamp')}
        finally:
            dz.PROFILE_OFFSET = keep
        L.append('GA1 CONTROL judged on the ruled band (ANTARES_RULED_BANDS=1, delta 0) -> ' + json.dumps(c3) +
                 (' FAIL (control works)' if not all(v['pass_'] for v in c3.values()) else ' PASS (CONTROL BROKEN)'))
    G7 = ga7_insets(dz, M, info); ok7 = all(v['pass_'] for v in G7.values() if v['pass_'] is not None)
    for k, v in G7.items(): L.append(f'GA7 {k}: ' + json.dumps(v))
    M0, info0 = patch_front(dz, D, depth_scale=0.0); G70 = ga7_insets(dz, M0, info0)
    c7 = all(v['pass_'] for v in G70.values() if v['pass_'] is not None)
    L.append(f'GA7 {"PASS" if ok7 else "FAIL"} | CONTROL face with depth 0 -> ' + json.dumps({k: v['dev_max'] for k, v in G70.items()}) + (' FAIL (control works)' if not c7 else ' PASS (CONTROL BROKEN)'))
    GC = front_c1_gates(dz, D, M, info, L)
    V, F, G, _ = mirror_patch(M)
    L.append(centre_seam_gate(V, F, 'front'))
    if info.get('plate'):                                     # the plate crosses the centre off-centre: added after the mirror
        pl = info['plate']; o = len(V); V = np.r_[V, pl['V']]; F = F + [[v + o for v in f] for f in pl['F']]; G = G + ['plate_front'] * len(pl['F'])
    Fp = -np.ones((len(F), 4), int)
    for i, f in enumerate(F): Fp[i, :len(f)] = f
    np.savez(os.path.join(out, 'front_patch.npz'), V=V, F=Fp, G=np.array(G), joint=json.dumps({k: [int(x) for x in v] for k, v in info['joint_front'].items()}))
    json.dump(dict(GA1=G1, GA7=G7, C1G=GC, pieces=info['pieces'], top_bump=info['top_bump']), open(os.path.join(out, 'ga_front.json'), 'w'), indent=1)
    L.append(f'front patch mirrored: {len(V)} verts, {len(F)} faces -> front_patch.npz ({time.time() - t0:.0f}s)')
    open(os.path.join(out, 'patch.log'), 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


def tail_main(argv):
    """python3 body.py tailpatch OUTDIR: tail patch -> OUTDIR/tail_patch.npz and the GA1 / GA7 lines with their controls."""
    out = argv[0]; os.makedirs(out, exist_ok=True); dz, D = _dz_live(); t0 = time.time(); L = []
    M, info = patch_tail(dz, D)
    L.append(f'tail patch: {info["pieces"]} bumper_rear_top drawn fraction {info["step_cover"]} ({time.time() - t0:.0f}s)')
    G1 = {}
    for name, piece, key, d in TAIL_OUTLINES:
        G1[name] = ga1_outline(dz, D, M, info, name, piece, key, d); L.append(f'GA1 {name}: ' + json.dumps(G1[name]))
    ok1 = all(v['pass_'] for v in G1.values())
    c1 = ga1_outline(dz, D, M, info, 'tail_lamp', 'tail', 'tail_lamp', 0.0, moved=len(info['tail']['poly']['tail_lamp']) // 3)
    L.append(f'GA1 {"PASS" if ok1 else "FAIL"} | CONTROL one tail_lamp vertex moved 0.1 -> ' + json.dumps(c1) + (' FAIL (control works)' if not c1['pass_'] else ' PASS (CONTROL BROKEN)'))
    keep = dz.PROFILE_OFFSET; dz.PROFILE_OFFSET = False
    try:
        c3 = {n: ga1_outline(dz, D, M, info, n, pc_, k, d) for n, pc_, k, d in TAIL_OUTLINES if n in ('tail_lamp', 'bumper_rear_strip')}
    finally:
        dz.PROFILE_OFFSET = keep
    L.append('GA1 CONTROL judged on the ruled band (ANTARES_RULED_BANDS=1, delta 0) -> ' + json.dumps(c3) +
             (' FAIL (control works)' if not all(v['pass_'] for v in c3.values()) else ' PASS (CONTROL BROKEN)'))
    regs = ('tail_lamp', 'tier', 'plate', 'shut', 'strip')
    G7 = ga7_insets(dz, M, info, regs, ('tail', 'rb')); ok7 = all(v['pass_'] for v in G7.values() if v['pass_'] is not None)
    for k, v in G7.items(): L.append(f'GA7 {k}: ' + json.dumps(v))
    M0, info0 = patch_tail(dz, D, depth_scale=0.0); G70 = ga7_insets(dz, M0, info0, regs, ('tail', 'rb'))
    c7 = all(v['pass_'] for v in G70.values() if v['pass_'] is not None and v['want'] != 0)
    L.append(f'GA7 {"PASS" if ok7 else "FAIL"} | CONTROL tail with depth 0 -> ' + json.dumps({k: v['dev_max'] for k, v in G70.items()}) + (' FAIL (control works)' if not c7 else ' PASS (CONTROL BROKEN)'))
    ct = ga7_tilt_control(dz, M, info, 'tail_lamp', ('tail', 'rb'), regs)
    L.append('GA7 CONTROL one tail_lamp wall tilted 10 deg -> ' + json.dumps(ct) + (' FAIL (control works)' if not ct['pass_'] else ' PASS (CONTROL BROKEN)'))
    V, F, G, _ = mirror_patch(M); Fp = -np.ones((len(F), 4), int)
    for i, f in enumerate(F): Fp[i, :len(f)] = f
    L.append(centre_seam_gate(V, F, 'tail'))
    np.savez(os.path.join(out, 'tail_patch.npz'), V=V, F=Fp, G=np.array(G), joint=json.dumps({k: [int(x) for x in v] for k, v in info['joint_tail'].items()}))
    json.dump(dict(GA1=G1, GA7=G7, pieces=info['pieces'], step_cover=info['step_cover']), open(os.path.join(out, 'ga_tail.json'), 'w'), indent=1)
    L.append(f'tail patch mirrored: {len(V)} verts, {len(F)} faces -> tail_patch.npz ({time.time() - t0:.0f}s)')
    open(os.path.join(out, 'tail.log'), 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


def centre_seam_gate(V, F, tag):
    """C3 item 1: the mirrored patch's y-0 column is one shared column: 0 distinct vertices within 0.001 of each other and
    0 open edges on y 0. The ANTARES_NO_CENTRE_SNAP build (the c2 mirrored halves) is the control."""
    from scipy.spatial import cKDTree
    used = np.unique(np.array([v for f in F for v in f])); pr = cKDTree(V[used]).query_pairs(1e-3)
    E = np.sort(np.array([e for f in F for e in zip(f, f[1:] + f[:1])]), 1); u, c = np.unique(E, axis=0, return_counts=True)
    ob = u[c == 1]; oc = int((np.abs(V[ob][:, :, 1]).max(1) < 0.01).sum())
    ok = not pr and oc == 0
    ctl = ' (CONTROL run: must FAIL)' if os.environ.get('ANTARES_NO_CENTRE_SNAP') else ''
    return f'C3-1 {tag} centre seam: duplicate vertex pairs within 0.001 {len(pr)}, open edges on y 0 {oc} -> {"PASS" if ok else "FAIL"}{ctl}'


def ga7_tilt_control(dz, M, info, reg, pieces, regs):
    """GA7 wall-angle negative control: the floor end of one `reg` wall is slid sideways so that wall leans 10 deg off the
    floor normal; GA7 on that region must FAIL."""
    import copy
    M2 = copy.copy(M); M2.V = [list(v) for v in M.V]; V = np.array(M.V)
    fl = {v for f, g in zip(M.F, M.G) if g == reg for v in f}
    k = next(i for i, g in enumerate(M.G) if g == reg + ':wall' and len(M.F[i]) == 4); f = M.F[k]
    Q = V[f]; e_rim = Q[1] - Q[0]; e_rim /= np.linalg.norm(e_rim)
    for i0, i1 in ((0, 3), (1, 2)):
        a, b = (f[i1], f[i0]) if f[i1] in fl else (f[i0], f[i1])          # a = floor end, b = rim end
        w = V[a] - V[b]; d = np.linalg.norm(w); side = np.cross(w / d, e_rim)
        M2.V[a] = (V[a] + np.tan(np.radians(10.0)) * d * side).tolist()
    G = ga7_insets(dz, M2, info, (reg,), pieces)
    r = [v for kk, v in G.items() if kk.endswith(':' + reg)][0]
    return dict(wall_angle_max=r['wall_angle_max'], pass_=r['pass_'])


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'tailpatch':
    tail_main(sys.argv[2:]); sys.exit(0)


if __name__ == '__main__' and 'bpy' in sys.modules:
    blender_main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'targets':
    targets_main(sys.argv[2]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'composite':
    composite_main(sys.argv[2]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'fit':
    fit_main(sys.argv[2:]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'rows':
    rows_main(sys.argv[2]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'patch':
    patch_main(sys.argv[2:]); sys.exit(0)
