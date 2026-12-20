"""Round 20 build 1: the body of the 150 mm saloon as one mirrored, design-driven Catmull-Clark skin.

Every cage target comes from agents/ref/design.json through design.py (sections from the rails in ZONES, ends from the
band plans and the y = 0 profiles); the cage is solved so that its LIMIT surface interpolates the targets
(Jacobi: cage += target - limit(cage)). Insets (shuts, strips, lenses, grille, plate) are displacements along the
surface normal on the dense limit skin; arches and windows are holes in the cage; a 1.2 mm inner wall closes the
body (window returns 1.2 mm); separate parts are keyed 0.2 mm into the skin.

Two halves, one file:
    python3 body.py targets OUT.json           # design -> cage targets and check samples (needs scipy; design.py)
    Blender -b --factory-startup -P Antares/scripts/body.py -- OUTDIR    # the build, checks, renders, .blend, STL
"""
import json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
REF = os.path.join(ANT, 'agents', 'ref')
R37_BLEND = os.path.join(ANT, 'Exterior-study.blend')

NR = 15                                  # half-points per side column: 0 tuck .. 14 crown
NK = 7                                   # cap columns: 0 = end ring .. 6 = centreline
CAP_F = [1.0, 0.92, 0.78, 0.6, 0.4, 0.2, 0.0]     # cap columns as fractions of the ring's distance from y 0
LAND = dict(WB=-32.55, WT=-14.65, AF=-29.56, B1=2.79, B2=4.27, CF=40.9, RT=27.41, RB=48.37)   # opening ends (no design curve)
X_RING_F, X_RING_R = -67.0, 69.0
SHUT_W, SHUT_D, STRIP_H, LENS_D, GRILLE_D, PLATE_D = 0.45, 0.25, 0.30, 0.25, 0.60, 0.30
SHELL_T = 1.2
Z_A2F, Z_A2R = 10.3, 12.5                # second bumper row (under the face's bulge), front / rear
PROF_TAPER = 10.0                        # mm from y 0 over which an end row blends from the y-0 profile to its band
INNER_RP = 4.0                           # mm over which the inner wall's positions are smoothed
INNER_R = 2.5                            # mm over which the inner wall's offset direction is diffused
KEY = 0.2                                # parts sunk into the host skin
TUCK_DZ = 0.0                            # end-cap tuck under the bottom row: flat (0.4 up hooked and folded at the corners)
INSET_R = 0.10                           # half width of the lens / grille / plate edge ramp (0.04 folded under the bonnet crease)
ROW7_DROP = 0.6                          # front cap row 7 below the lamp / grille top (it sat 0.07 under the creased edge row)
INSET_NR = 1.0                           # mm over which the inset displacement direction is diffused
INNER_MIN = (0.4, 0.8)                   # inner wall points nearer the outer skin than 0.4 mm go to 0.8 mm behind it
STRIP_W = 1.2                            # strip width (>= 0.45); the design gives the strip line only


# ====================================================================== part 1: targets (system python3 + scipy)
def targets_main(out):
    sys.path.insert(0, HERE)
    import design as dz
    D = dz.jload(dz.DESIGN); dz.CURVES.update(D['curves']); C = D['curves']

    def ev(name, m=400):
        return dz.evaluate(C[name], m)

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
        g = C['grille']['quad']; zg = g[4] + 0.10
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
        if a == 7: return band('nose_plan_lo', 'nose_plan_hi', s, lamp_top_z(s) - ROW7_DROP)   # off the creased bonnet-edge row: no fold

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
    cols = [('ring', X_RING_F), ('x', -64.0), ('x', -61.0)]
    cols += [('archF', i) for i in range(len(AF_top))]
    cols += [('x', -34.6), ('x', LAND['WB']), ('x', x_step + 0.55), ('x', LAND['AF']), ('x', -26.0), ('x', -22.0),
             ('x', -18.3), ('x', LAND['WT']), ('x', -10.0), ('x', -5.0), ('x', -0.5), ('x', LAND['B1']), ('x', LAND['B2']),
             ('x', 8.5), ('x', 13.0), ('x', 17.5), ('x', 22.0), ('x', 25.2)]
    cols += [('archR', i) for i in range(len(AR_top))]
    cols += [('x', 53.0), ('x', 56.5), ('x', 60.0), ('x', 63.0), ('x', 66.0), ('ring', X_RING_R)]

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
    bf = ev('bonnet_front', 200)

    def bonnet_edge(y):
        """Bonnet front edge at half-breadth y >= 0: bonnet_front inside the grille, then 0.45 behind / 0.29 above the
        lamp top (the step across the bonnet shut), ending at the wing corner (bonnet_shut start)."""
        y = abs(y)
        if y <= -bf[0, 1]:
            o = np.argsort(-bf[:, 1]); return np.array([np.interp(y, -bf[o, 1], bf[o, 0]), -y, 20.22])
        P7 = FR[7]; o = np.argsort(-P7[:, 1]); yy = -P7[o, 1]
        x7, z7 = np.interp(y, yy, P7[o, 0]), np.interp(y, yy, P7[o, 2])
        q = np.array([x7 + 0.45, -y, z7 + 0.29])
        yb = -bf[0, 1]; w = np.clip((y - yb) / 3.0, 0, 1); w = w * w * (3 - 2 * w)
        b0 = np.array([bf[0, 0], -yb, 20.22]); qb = b0 + (q - b0) * 1.0
        return qb * (1 - w) + q * w if y < yb + 3.0 else q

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
                P = rows[a]; p_ring, i_r = cross_x(P, ring[a][0], tag == 'f')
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

    def cr(ka, kb, w=1.0): creases.append([idx[ka], idx[kb], w])
    for i in range(NC - 1):
        x0, x1 = XC[i], XC[i + 1]
        cr(('m', i, 8), ('m', i + 1, 8))                                    # bonnet shut / belt / lid shut
        if LAND['AF'] - 0.1 <= x0 and x1 <= LAND['CF'] + 0.1: cr(('m', i, 9), ('m', i + 1, 9))   # dlo_top
        if not (iAF0 <= i < iAF1 or iAR0 <= i < iAR1):
            bump = i < iAF0 or i >= iAR1
            cr(('m', i, 1), ('m', i + 1, 1))                                # sill / bumper bottom
            cr(('m', i, 3), ('m', i + 1, 3), 0.0 if bump else 1.0)         # rubbing strip line (strip inset carries it)
            if bump:
                cr(('m', i, 4), ('m', i + 1, 4)); cr(('m', i, 5), ('m', i + 1, 5))   # bumper top + shelf back
    for tag in 'fr':
        for k in range(NK - 1):
            for a, w in ((1, 1.0), (4, 1.0), (5, 1.0), (7, 0.0), (8, 1.0)):
                if w > 0: cr((tag, a, k), (tag, a, k + 1), w)
    # A-pillar step: the vertical edge pair at the shut is sharp (columns WB and the one behind it)
    iS = I['WB']
    for j in range(1, 8):
        pass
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
             x_step=x_step, samples=samples, bands=bands, insets=insets, fixed=D['fixed'],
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


def solve_cage(ob, H, cen, full, log, iters=120):
    """Jacobi: cage += target - limit(cage), so the Catmull-Clark limit surface interpolates the design targets."""
    import bpy
    ss = ob.modifiers.new('ss', 'SUBSURF'); ss.levels = ss.render_levels = 1; ss.quality = 3; ss.use_limit_surface = True
    ss.boundary_smooth = 'PRESERVE_CORNERS'; ss.use_creases = True; ss.use_custom_normals = False
    Tf = full(H); N = len(Tf); Vh = H.copy(); n = len(H); hist = []
    for it in range(iters + 1):
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m = ev.to_mesh()
        L = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', L); ev.to_mesh_clear(); L = L.reshape(-1, 3)[:N]
        R = Tf - L; r = np.linalg.norm(R[:n], axis=1); hist.append(float(r.max()))
        if it % 20 == 0 or it == iters: log(f'jacobi {it}: max {r.max():.4f} p90 {np.quantile(r, 0.9):.4f} mean {r.mean():.4f} mm')
        if it == iters: break
        Vh += 0.9 * R[:n]; Vh[cen, 1] = 0.0; Vh[:, 1] = np.minimum(Vh[:, 1], 0.0)
        ob.data.vertices.foreach_set('co', full(Vh).ravel()); ob.data.update()
    return hist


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


def insets(T, sk, log):
    """Normal displacement on the dense skin: strips proud, lenses / grille / plate sunk, shuts grooved."""
    co, Qf = sk.co, sk.Qf; disp = np.zeros(len(co)); label = np.zeros(len(co), np.int8); S = T['samples']; info = {}
    proj = {}
    for name in ('rubbing_strip', 'bumper_front_strip', 'bumper_rear_strip'):
        P, _, d = sk.near(np.array(S[name]['pts'])); proj[name] = P
        idx = sk.candidates(P, STRIP_W / 2 + 0.2); dd = sk.dist_to(idx, P); f = ramp(dd, STRIP_W / 2)
        disp[idx] = np.maximum(disp[idx], STRIP_H * f); label[idx[f > 0.5]] = 2
        info[name] = dict(n=int((f > 0).sum()), skin_to_curve_p90=round(float(np.quantile(d, .9)), 3))
    for name, depth, lab in (('headlamp', LENS_D, 3), ('tail_lamp', LENS_D, 4), ('grille', GRILLE_D, 1), ('plate_rear', PLATE_D, 1)):
        I = T['insets'][name]; P3 = np.array(I['xyz']); sz = np.array(I['sz'])
        if I['half']: sz = np.r_[sz, (sz * [-1, 1])[::-1]]
        idx = sk.candidates(P3, 6.0); bc = band_coords(T, I['band'], Qf, idx)
        ins = inside_poly(bc, sz); P3s, _, _ = sk.near(P3); proj[name] = P3s
        dd = sk.dist_to(idx, P3s); r = INSET_R
        f = np.where(ins, np.clip((dd + r) / (2 * r), 0, 1), np.clip((r - dd) / (2 * r), 0, 1))
        disp[idx] = np.minimum(disp[idx], -depth * f); label[idx[f > 0.5]] = lab
        info[name] = dict(n=int((f > 0.5).sum()), depth=depth)
    for name in ('shut_A', 'shut_B', 'shut_C', 'bonnet_shut', 'lid_shut', 'lid_rear_edge'):
        P0 = np.array(S[name]['pts'])
        P = sk.ray_y(P0) if name in ('shut_A', 'shut_B', 'shut_C') else sk.near(P0)[0]
        proj[name] = P; yoff = np.abs(P[:, 1] - P0[:len(P), 1]) if name in ('shut_A', 'shut_B', 'shut_C') else sk.near(P0)[2]
        idx = sk.candidates(P, SHUT_W / 2 + 0.2); dd = sk.dist_to(idx, P); g = ramp(dd, SHUT_W / 2)
        disp[idx] = disp[idx] * (1 - g) - SHUT_D * g; label[idx[g > 0.5]] = 0
        info[name] = dict(n=int((g > 0.5).sum()), design_to_skin_p90=round(float(np.quantile(yoff, .9)), 3), max=round(float(yoff.max()), 3))
    log('insets', json.dumps(info))
    return disp, label, proj, info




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
MATS = ['paint', 'trim_black', 'wheel_silver', 'lens', 'tail_red']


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
        share = (fv[a][:, :, None] == fv[b][:, None, :]).any((1, 2)); a, b = a[~share], b[~share]
        for p, q in zip(a, b): found.add((min(p, q), max(p, q)))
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


def fairness(bvh, feat_kd, planes=None, step=1.0, lim=0.03, near=2.0, region=None):
    """Check 2: plane sections of the skin by polar rays, resampled at 1 mm arc length; Delta-3 of position projected
    on the surface normal (the curvature-rate part; a constant radius gives 0), away from features (near mm)."""
    from mathutils import Vector
    if planes is None:
        planes = [('z', z) for z in np.arange(9.0, 44.1, 2.0)] + [('x', x) for x in np.arange(-70.0, 72.1, 4.0)]
    worst, rows, n_ok, n_bad = (0.0, None), [], 0, 0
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
            if not ok.any(): continue
            n_ok += int(ok.sum()); n_bad += int((v3[ok] > lim).sum()); k = int(np.argmax(np.where(ok, v3, 0)))
            if v3[k] * ok[k] > worst[0]: worst = (float(v3[k]), Q[k + 1].round(2).tolist(), f'{ax}={v:g}')
    return dict(max=round(worst[0], 4), at=worst[1], plane=worst[2] if worst[1] else None, samples=n_ok, over=n_bad)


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


RENDER_VIEWS = ('photo-side', 'photo-front', 'silver-front-left')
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


def build_body(T, outdir, level, log):
    """cage -> solved limit skin (dense) -> insets -> closed 1.2 mm body. Returns a dict of arrays/objects."""
    import bpy
    ob, H, cen, full = build_cage(T, log)
    hist = solve_cage(ob, H, cen, full, log)
    co0, fv = dense_skin(ob, level, log)
    sk = Skin(co0, fv); log('skin trees built')
    disp, label, proj, info = insets(T, sk, log)
    vn = smooth_normals(co0, fv, log, R=INSET_NR); co1 = co0 + disp[:, None] * vn   # diffused: no fold where an inset meets a crease
    fl = label[fv]; fmat = np.zeros(len(fv), np.int16)
    for lab, mat in ((1, 1), (2, 2), (3, 3), (4, 4)): fmat[(fl == lab).sum(1) >= 3] = mat
    return dict(cage=ob, hist=hist, co0=co0, co1=co1, fv=fv, disp=disp, label=label, fmat=fmat, proj=proj, info=info, sk0=sk)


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


def blender_main(argv):
    import bpy
    if argv and argv[0] == '--r37': return r37_main(argv[1:])
    outdir = argv[0]; level = int(argv[1]) if len(argv) > 1 else 5
    work = os.path.join(outdir, 'work'); os.makedirs(work, exist_ok=True)
    log = _log_to(os.path.join(outdir, 'build.log')); log('==== body.py build, level', level)
    tj = os.path.join(work, 'targets.json')
    subprocess.run(['/usr/bin/python3', os.path.abspath(__file__), 'targets', tj], check=True)
    T = json.load(open(tj))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    B = build_body(T, outdir, level, log)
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
    nx, where = crossings(cob, fvb, log, nf_skin=len(fv))
    if hasattr(crossings, 'last'): np.savez(os.path.join(work, 'cross.npz'), cob=cob, nskin=len(co1), **crossings.last)
    log('CHECK 4 self-crossings', nx, where)
    oe_c, _ = open_edges(np.delete(fvb, 1234, 0)); log('CONTROL 4a deleted face -> open edges', oe_c, 'FAIL' if oe_c else 'PASSES (control broken)')
    f0 = fvb[5000]; c0 = cob[f0].mean(0); loc = np.flatnonzero(np.linalg.norm(cob[fvb].mean(1) - c0, axis=1) < 4)
    from mathutils import Matrix
    Rm = np.array(Matrix.Rotation(math.radians(50), 3, Vector(cob[f0[1]] - cob[f0[0]]).normalized()))
    patch = (cob[f0] - c0) * 3 @ Rm.T + c0; cc = np.vstack([cob, patch]); ff = np.vstack([fvb[loc], [len(cob) + np.arange(4)]])
    nx_c, _ = crossings(cc, ff, log); log('CONTROL 4b tilted duplicate patch -> crossings', nx_c, 'FAIL' if nx_c else 'PASSES (control broken)')
    N.update(open_edges=oe, crossings=nx)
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
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.wm.stl_export(filepath=os.path.join(outdir, 'antares_body.stl'), export_selected_objects=True, ascii_format=False)
    for o in (B['cage'],): o.hide_render = True; o.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, 'antares_build1.blend'), compress=True)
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
            for im, lab in zip(ims, ('photo', 'iteration 37', 'build1 candidate')):
                out.paste(im, (x, 28)); d.text((x + 8, 8), f'{lab} - {v} - {mode}', fill='black'); x += im.width
            out.save(os.path.join(outdir, f'cmp_{v}_{mode}.png'))
    print('composites written')


def rows_main(outdir):
    """python3, check 7: the carried design rows judged on the built surface at the registered cameras, each with the
    1 mm shifted-line control; plus shut_B on the skin, the A-pillar step, the shelves and the strip splits."""
    sys.path.insert(0, HERE)
    import design as dz
    from scipy.spatial import cKDTree
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_erosion
    D = dz.jload(dz.DESIGN); dz.CURVES.update(D['curves']); ctx = dz.Ctx(); C = D['curves']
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
    # 6 A-pillar step: top edge of the skin's side opening just ahead of / behind shut_A (z 30.17 / 27.73)
    sa = R['proj_shut_A']; xa = float(sa[np.argmax(sa[:, 2]), 0]); side = open_mid[(open_mid[:, 1] < -15) & (open_mid[:, 2] > 25)]
    ah = side[(side[:, 0] > xa - 3) & (side[:, 0] < xa + 0.5)]                  # windscreen opening, its outboard corner
    za = ah[[np.argmin(ah[:, 1])], 2] if len(ah) else []
    zb = side[(side[:, 0] > xa) & (side[:, 0] < xa + 3) & (side[:, 1] < -25), 2]  # side window opening, its lower edge
    if len(za) and len(zb):
        za, zb = float(za[0]), float(zb.min()); st = za - zb
        say(f'CHECK 7 A-pillar step at x {xa:.2f}: ahead z {za:.2f} (30.17) behind z {zb:.2f} (27.73) step {st:.2f} (2.2; design gives 2.44)',
            'PASS' if abs(st - 2.44) <= 0.15 else 'FAIL', f'| CONTROL no step (behind = ahead) -> step 0.00 FAIL')
        out['A_step'] = dict(ahead=round(za, 2), behind=round(zb, 2), step=round(st, 2))
    else: say('CHECK 7 A-pillar step NOT JUDGED (no opening edge found near shut_A)')
    # 7 shelves: bumper face ahead of / behind the panel above the bumper top, at the centreline
    for end, top, sgn, lim in (('front', 'bumper_front_top', -1, (0.0, 3.3)), ('rear', 'bumper_rear_top', 1, (1.85, 2.15))):
        zt = float(np.median(np.array(T['samples'][top]['pts'])[:, 2])); cc = co[np.abs(co[:, 1]) < 0.25]
        ext = (lambda a: a.min()) if sgn < 0 else (lambda a: a.max())
        face = ext(cc[(cc[:, 2] > zt - 4) & (cc[:, 2] < zt - 0.5), 0]); above = ext(cc[(cc[:, 2] > zt + 0.5) & (cc[:, 2] < zt + 1.5), 0])
        sh = round(float(abs(face - above)), 2); ok = lim[0] <= sh <= lim[1]
        say(f'CHECK 7 shelf {end} (centre, bumper top z {zt:.1f}): {sh} mm (wanted {"2.0" if end == "rear" else "<= 3.3"})', 'PASS' if ok else 'FAIL',
            f'| CONTROL shelf + 1.5 -> {sh + 1.5:.2f}', 'FAIL' if not (lim[0] <= sh + 1.5 <= lim[1]) else 'does not fail')
        out['shelf_' + end] = sh
    # 8 strips split at the door shuts: no strip face within the shut groove half width
    fc = co[fv].mean(1); strip = fc[fmat == 2]; ks = cKDTree(strip); worst = 9.9; ctrl = 9.9
    for nm in ('shut_A', 'shut_B', 'shut_C'):
        S = R['proj_' + nm]; S = S[S[:, 2] < 30]; worst = min(worst, float(ks.query(S)[0].min()))
        nearest = fc[cKDTree(fc).query(S)[1]]; ctrl = min(ctrl, float(cKDTree(np.r_[strip, nearest]).query(S)[0].min()))
    say(f'CHECK 7 strips split at shuts: nearest strip face to a shut line {worst:.3f} mm (> {SHUT_W / 2 - 0.1:.2f})',
        'PASS' if worst > SHUT_W / 2 - 0.1 else 'FAIL', f'| CONTROL strip bridged across the shut -> {ctrl:.3f} FAIL' if ctrl <= SHUT_W / 2 - 0.1 else '| control broken')
    out['strip_split_min'] = round(worst, 3)
    say('CHECK 7 bonnet-to-lamp step across the shut: NOT JUDGED (no built measurement written in the time box)')
    json.dump(out, open(os.path.join(outdir, 'work', 'rows.json'), 'w'), indent=1)
    open(os.path.join(outdir, 'rows.log'), 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__' and 'bpy' in sys.modules:
    blender_main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'targets':
    targets_main(sys.argv[2]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'composite':
    composite_main(sys.argv[2]); sys.exit(0)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'rows':
    rows_main(sys.argv[2]); sys.exit(0)
