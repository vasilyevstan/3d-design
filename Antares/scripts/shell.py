"""Round 19 S2: the clay shell of the 150 mm sedan, built from Antares/agents/ref/stations.json.

One continuous half cage (y <= 0) of quads whose edge loops follow the feature lines of the station table,
mirrored exactly at y = 0, Subdivision Surface (2 view / 3 render), fitted so the limit surface passes through
the table targets, then Solidify (1 mm reveal in the window and arch openings). Separate simple block-outs:
wheels, lamps, grille, mirrors, boot spoiler, exhaust (all in trim.py), dark cabin tub.

Run: Blender -b --factory-startup -P Antares/scripts/shell.py -- NN [outdir]
Writes <outdir or $ANTARES_DRIVE/iter>/NN/antares-NN.blend (ANTARES_DRIVE defaults to
/Volumes/BigMac_Ext/copilot_tmp/antares_r19)
"""
import bpy, bmesh, json, os, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'agents', 'ref')
T = json.load(open(os.path.join(REF, 'stations.json')))
FR = T['frame']
AXF, AXR = FR['axle_x']
WZ, TYRE_R = FR['wheel_centre_z'], FR['tyre_r']
HALF_W, HEIGHT = FR['half_width'], FR['height']
TRACK_F, TRACK_R = 46.701, 46.669
LM = {k: v['x'] for k, v in T['landmarks'].items()}

# ------------------------------------------------------------------ tunables (one place, per iteration)
P = dict(
    ring0_x=-68.3, ringI_x=68.6,       # side/cap seam columns at the nose and tail
    arch_f=(-48.03, 10.65, 10.15),     # arch lip circles (x, z, r), fitted to the S1 arch traces
    arch_r=(38.73, 11.0, 10.32),
    arch_theta=(144.0, 36.0),          # row-4 lip angles at the arch boundary columns
    s_top=[0.9, 0.72, 0.52, 0.32, 0.15],   # bonnet/deck rows 9..13 as fractions of the edge half-breadth
    bon_crease=(0.47, 0.62), bon_valley=0.0, bon_ridge=(0.6, 0.6),  # bonnet creases (row 11) from the lamp inner ends to the scuttle; centre dip
    s_roof=[0.62, 0.36, 0.15],         # roof/screen rows 11..13 as fractions of the rail half-breadth
    glass_g=0.458,                     # side glass tumblehome: half-breadth lost per mm of height (belt -> DLO top)
    ws_base_dy=0.5, ws_base_dz=0.6, ws_top_drop=0.15, rs_y=19.5, rs_z_base=33.2, rail_dz=0.8, rail_dy=1.0, ws_bow=1.3, rs_bow=1.1,
    nose_g=[0.0, 0.08, 0.19, 0.30, 0.40, 0.62, 1.0],   # front cap plan set-back (fraction, at cap_s) below the bumper top:
    # photo-side silhouette envelope (the nose is pointed in plan: 1.0 mm back at y 8, 1.7 at y 14, 2.2 at y 18)
    camber_pow=2.2, cap_p=(4.5, 2.5), cap_s=[1.0, 0.93, 0.8, 0.6, 0.4, 0.2, 0.0], cap_f=[0.3, 0.56, 0.78],
    under_in=2.5, under_end=0.6, lip_drop=-0.5, corner_in=0.8, shell_t=1.0, tub_in=1.6, tub_top=0.6,
    disc_y=2.0, wheel_rot=(-19.8, -15.8), tail_lift=0.8, tail_roll=1.2, crease=dict(bonnet=0.8, shoulder=0.9, edge=0.9, front=1.0, bumper=0.85, sill=0.5, hole=1.0),
    fit_iters=6, corner_deg=40.0,
)
if os.environ.get('SHELL_P'):                  # experiment overrides, e.g. SHELL_P='{"fit_iters": 0}'
    P.update(json.loads(os.environ['SHELL_P']))


# ------------------------------------------------------------------ table access
def series(key, field='z', sigma=0.0):
    xs, vs = [], []
    for s in T['stations']:
        e = s[field].get(key + '_build') or s[field].get(key)    # struck values frozen as build input (S4)
        if e is not None and e['v'] is not None and np.isfinite(e['v']):
            xs.append(s['x']); vs.append(e['v'])
    xs, vs = np.array(xs), np.array(vs)
    o = np.argsort(xs); xs, vs = xs[o], vs[o]
    if sigma > 0:
        w = np.exp(-0.5*((xs[:, None]-xs[None, :])/sigma)**2); vs = (w @ vs)/w.sum(1)
    return lambda x, xs=xs, vs=vs: float(np.interp(x, xs, vs))


def poly(name):
    return np.array(T['polylines'][name]['pts'], float)


def lin(x, xs, vs):
    return float(np.interp(x, xs, vs))


def smooth_xy(pts, deg=2):
    c = np.polyfit(pts[:, 0], pts[:, 1], deg)
    return lambda x: float(np.polyval(c, np.clip(x, pts[:, 0].min(), pts[:, 0].max())))


SB = series('sill_bottom', sigma=1.5)
RS = series('rubbing_strip', sigma=1.5)
SH = series('shoulder', sigma=2.0)
SC_ = series('sill_crease', sigma=2.0)
CROWN = series('crown', sigma=0.8)
HBM0 = series('max_body', 'hb', sigma=3.0)
_hbx = np.linspace(-72.5, 71.3, 600)
HB_SCALE = HALF_W/max(HBM0(x) for x in _hbx)
HBM = lambda x: HBM0(x)*HB_SCALE
_crx = np.linspace(-14.6, 27.4, 200)
CROWN_ADD = HEIGHT - max(CROWN(x) for x in _crx)


def _smooth_span(f, x0, x1, deg=3):
    """Polynomial through a table series over [x0, x1], pinned at both ends (bonnet/deck panels have no ripples)."""
    xs = np.linspace(x0, x1, 40); w = np.ones(40); w[[0, -1]] = 50.0
    c = np.polyfit(xs, [f(x) for x in xs], deg, w=w); return lambda x: float(np.polyval(c, x))


_CB = _smooth_span(CROWN, -70.0, LM['windscreen_base'])


def crown(x):
    if x <= LM['windscreen_base']:
        return _CB(x)
    if x >= LM['rear_screen_base']:
        return _CD(x)
    w = np.clip(min(x - LM['windscreen_top'], LM['rear_screen_top'] - x)/4.0 + 1.0, 0, 1)
    bow = 0.0                         # the table's screen centrelines are chords; real screens bow out (photo-side)
    for x0, x1, b in ((LM['windscreen_base'], LM['windscreen_top'], P['ws_bow']),
                      (LM['rear_screen_top'], LM['rear_screen_base'], P['rs_bow'])):
        if x0 < x < x1:
            bow += b*math.sin(math.pi*(x - x0)/(x1 - x0))
    return CROWN(x) + CROWN_ADD*w + bow


def sill_crease(x):
    return SC_(x) if -32.5 <= x <= 12.5 else SB(x) + 0.37*(RS(x) - SB(x))


BELT = poly('belt'); BELT_Z = lambda x: lin(x, BELT[:, 0], BELT[:, 2])
BELT_HB = series('belt', 'hb', sigma=5.0)
BON = poly('bonnet_edge'); BON_Z = smooth_xy(np.c_[BON[:, 0], BON[:, 2]], 3); BON_Y = smooth_xy(np.c_[BON[:, 0], -BON[:, 1]])
DECK = poly('boot_deck_edge'); DECK_Z = smooth_xy(np.c_[DECK[:, 0], DECK[:, 2]], 1)
DECK_Y = smooth_xy(np.c_[DECK[:, 0], -DECK[:, 1]], 1)
_d = poly('dlo'); _i = int(np.argmax(_d[:, 0])); _u = _d[_i:]; _u = _u[np.argsort(_u[:, 0])]
DLO_UP = lambda x: lin(x, _u[:, 0], _u[:, 2])
TUMBLE = np.array(T['tumblehome_hb_z'], float); TUMBLE = TUMBLE[np.isfinite(TUMBLE[:, 0])]
TUMB = lambda z: lin(z, TUMBLE[:, 1], TUMBLE[:, 0])
BFT = poly('bumper_front_top'); BRT = poly('bumper_rear_top')
NOSE = poly('nose_face_y0'); NOSE[:, 0] += -74.8 - NOSE[:, 0].min()   # fit overshoot ~0.2 at the bumper
TAIL = poly('tail_face_y0'); TAIL[:, 0] += 75.0 - TAIL[:, 0].max()
TAIL = np.vstack([[(70.0, 0.0, 10.1), (73.2, 0.0, 10.6), (74.5, 0.0, 11.3)], TAIL[TAIL[:, 2] > 11.4]])  # bumper underside
# tucked up ~1.7 mm (photo-rear-right: square lower edge)
# lamp unit in plan (x, y; left side) with bottom/top heights per point: headlamp HL then the wraparound indicator
HL = [(-72.3, -9.8), (-72.25, -10.3), (-72.1, -11.2), (-71.9, -12.6), (-71.6, -14.5), (-71.2, -17.5), (-70.7, -20.9)]
# indicator ends in the photo-side "D" (lamp_opening trace): top corner x -65.2, convex rear edge widest at
# (-63.63, 19.4), bottom corner (-64.67, 17.56)
IND = [(-70.0, -22.4), (-68.6, -24.4), (-66.6, -25.5), (-65.2, -25.8), (-64.67, -25.88), (-63.9, -25.95),
       (-63.63, -25.97)]
ZLO = [17.7, 17.65, 17.62, 17.6, 17.6, 17.6, 17.55, 17.6, 17.6, 17.6, 17.56, 17.56, 17.87, 19.0]
ZHI = [20.5, 20.9, 21.3, 21.9, 22.15, 22.2, 22.2, 22.0, 21.8, 21.65, 21.5, 20.8, 19.74, 19.4]   # lamp_R_3d tops (iter 28)




def _bfe():
    """Bonnet front edge (y, x, z), ruling P1: level x -71.70, z 20.30 for |y| <= 9.6; then on the lamp tops
    (outline x + 1.6 for the photo's 1.6 mm face lean (three-model look, iter 26; + 0.9 on the indicator so
    the wing corner does not fold), top z + 0.15) with a C1 blend over y 9.6-12.6; then the indicator top to the wing corner,
    the corner kept at x >= -66.5."""
    L = np.array(HL + IND); ly, lx, lz = -L[:, 1], L[:, 0] + np.where(-L[:, 1] <= 21.0, 1.6, 0.9), np.array(ZHI) + 0.15
    z0 = lz.copy()              # iter 31: relax the top kinks, never below the lamp tops (x kept: bfe_shelf)
    for _ in range(4):
        lz[1:-1] = np.maximum(z0[1:-1], 0.25*lz[:-2] + 0.5*lz[1:-1] + 0.25*lz[2:])
    rows = [(0.0, -71.7, 20.3), (4.7, -71.7, 20.3), (9.6, -71.7, 20.3)]
    for y in (10.6, 11.6, 12.6):
        w = (y - 9.6)/3.0; w = w*w*(3 - 2*w)
        rows.append((y, -71.7 + w*(lin(y, ly, lx) + 71.7), 20.3 + w*(lin(y, ly, lz) - 20.3)))
    rows += [(y, x, z) for y, x, z in zip(ly, lx, lz) if 12.6 < y < 23.0]
    rows.append((23.86, -66.5, lin(23.86, ly, lz)))
    return np.array(rows)


BFE = _bfe()
BLE = np.array([(0, 72.3, 30.1), (8.7, 71.8, 30.1), (14.2, 70.9, 30.1), (19.0, 70.1, 30.1),
                (22.0, 69.5, 30.1)])        # boot lid rear edge (y, x, z): photo-rear-right lid edge trace z 29.7-29.9;
# the photo-side outline (back-projected at y 0..-25) puts the deck top incl. the kick-up at z 30.4 by x 71.3;
# iter 28: edge raised to 30.1 and the spoiler made flush with the lid face (no step/trough behind it)
_CD = _smooth_span(lambda x: CROWN(x) if x <= 66.0 else CROWN(66.0) + (BLE[0, 2] - CROWN(66.0))*(x - 66.0)/(BLE[0, 1] - 66.0),
                  LM['rear_screen_base'], 72.0)      # deck runs flat to the lid corner, then a vertical lid face
XWB, XWT, XAF = LM['windscreen_base'], LM['windscreen_top'], LM['A_pillar_foot']
XB1, XB2, XCF = LM['B_pillar_front'], LM['B_pillar_rear'], LM['C_pillar_foot']
XRT, XRB = LM['rear_screen_top'], LM['rear_screen_base']


def edge8(x):
    """Row 8: bonnet side crease -> belt (window base) -> boot deck edge, as (half-breadth, z)."""
    if x <= -33.0:
        return BON_Y(x), BON_Z(max(x, -65.0)) - max(0.0, -65.0 - x)*0.25
    if x < XAF:
        f = (x + 33.0)/(XAF + 33.0); f = f*f*(3 - 2*f)
        return (1-f)*BON_Y(-33) + f*BELT_HB(XAF), (1-f)*BON_Z(-33) + f*BELT_Z(XAF)
    if x <= XCF:
        return BELT_HB(x), BELT_Z(x)
    if x < 48.0:
        f = (x - XCF)/(48.0 - XCF); return (1-f)*BELT_HB(XCF) + f*DECK_Y(48), (1-f)*30.82 + f*DECK_Z(48)
    return DECK_Y(x), DECK_Z(x) - max(0.0, x - 66.0)*0.05


def row4z(x):
    if x <= BFT[-1, 0]:
        return lin(x, BFT[:, 0], BFT[:, 2])
    if x >= BRT[0, 0]:
        return lin(x, BRT[:, 0], BRT[:, 2])
    return RS(x) + 0.65*(SH(x) - RS(x))


# ------------------------------------------------------------------ columns
def arch_cols(c):
    xc, zc, r = c; t0, t1 = P['arch_theta']; n = 8
    return [xc + r*math.cos(math.radians(t0 + (t1 - t0)*i/n)) for i in range(n + 1)]


AF, AR = arch_cols(P['arch_f']), arch_cols(P['arch_r'])
COLS = ([P['ring0_x'], -65.5, -63.6, -61.0] + AF + [-36.0, XWB, XAF, -26.0, -22.0, -18.0, XWT, -10.0, -5.0, 0.0,
        XB1, XB2, 9.0, 14.0, 19.0, 23.2, XRT] + AR + [XRB, 52.5, 56.5, 60.5, 64.0, 66.3, P['ringI_x']])
NC, NR = len(COLS), 15
ci = lambda x: int(np.argmin([abs(c - x) for c in COLS]))
I_AFL, I_AFR, I_ARL, I_ARR = ci(AF[0]), ci(AF[-1]), ci(AR[0]), ci(AR[-1])
I_WB, I_WT, I_AF, I_B1, I_B2 = ci(XWB), ci(XWT), ci(XAF), ci(XB1), ci(XB2)
I_RT, I_RB, I_CF = ci(XRT), ci(XRB), ci(XCF)
ZONE = lambda x: 'bonnet' if x < XWB - 0.01 else 'deck' if x > XRB + 0.01 else 'cabin'


def pillar(x):
    """DLO edge (row 9) on the glass plane and the screen/roof edge (row 10) just inside it, as (y9, z9, y10, z10)."""
    y8, z8 = edge8(x); g = P['glass_g']
    z9 = max(DLO_UP(x), z8 + 1.4); y9 = y8 - g*(z9 - z8)
    if x <= XWT + 0.01:               # straight windscreen side edge from the A-pillar foot to the screen top corner
        za = max(DLO_UP(XAF), edge8(XAF)[1] + 1.4) + P['rail_dz']; zt = crown(XWT) - P['ws_top_drop']
        f = (x - XAF)/(XWT - XAF); z10 = za + f*(zt - za)
    else:                             # the rail never dips below the windscreen top corner (it made a peak there)
        zt = crown(XWT) - P['ws_top_drop'] if x < XB1 else 0.0
        z10 = min(max(z9 + P['rail_dz'], zt), crown(x) - 0.35)
    y10 = y8 - g*(z10 - z8) - P['rail_dy']
    return y9, z9, y10, z10


def column(i):
    """15 target points (x, y, z) of column i, left side (y <= 0), bottom (row 0) to the centreline (row 14)."""
    x = COLS[i]; y8, z8 = edge8(x)
    xl = 0.5*(COLS[i + 1] + P['arch_r'][0] + P['arch_r'][2]) if i == I_RB else x   # lower body clear of the arch
    hb = HBM(xl); y8l, z8l = edge8(xl)
    sb, rs = SB(xl) - P['lip_drop']*float(np.clip((-56.0 - xl)/6.0, 0, 1)), RS(xl); z4 = row4z(xl); z2 = min(sill_crease(xl), rs - 1.0)
    z5 = float(np.clip(SH(xl), z4 + 0.3*(z8l - z4), z4 + 0.6*(z8l - z4)))
    R = [None]*NR
    ui = float(np.interp(xl, [-62, -56, 47, 53], [P['under_end'], P['under_in'], P['under_in'], P['under_end']]))
    tr = float(np.clip((xl - 60.0)/6.0, 0, 1))    # rear bumper bottom lifted and rolled in (photo-side, photo-rear-right)
    sb += P['tail_lift']*tr; ui += P['tail_roll']*tr
    if 49.0 < xl < 66.3:   # straight bumper bottom from the arch to the corner (photo-side: z 8.5 at x 50.7, 9.3 at 64.7)
        sb = SB(49.0) + (SB(66.3) + P['tail_lift'] - SB(49.0))*(xl - 49.0)/17.3
    if xl > 0:      # bumper underside tucks under its corner row (row 0 stood 0.1 mm outside row 1: a bulging lip)
        ui = max(ui, P['corner_in'] + 0.7*(1 + 0.5*P['tail_roll']*tr))
    R[0] = (xl, hb - ui, sb); R[1] = (xl, hb - P['corner_in'] - 0.5*P['tail_roll']*tr, sb + 0.7)
    R[2] = (xl, hb - 0.15, z2); R[3] = (xl, hb, rs); R[4] = (xl, hb, z4); R[5] = (xl, hb, z5)
    for j, f in ((6, 0.5), (7, 0.85)):
        R[j] = (xl, hb - (hb - y8l)*f**1.4, z5 + (z8l - z5)*f)
    R[8] = (x, y8, z8)
    cz = crown(x); zone = ZONE(x); dip = 0.0
    if zone != 'cabin':
        st = list(P['s_top'])
        if zone == 'bonnet':          # two creases converging from the scuttle to the lamp inner ends, centre dips
            s11 = float(np.interp(x, [-71.0, XWB], P['bon_crease'])); st[2:] = [s11, 0.62*s11, 0.3*s11]
            st[1] = max(st[1], s11 + 0.13)
        dip = P['bon_valley']*float(np.clip((-60.0 - x)/8.0, 0.0, 1.0))**1.3 if zone == 'bonnet' else 0.0
        # photo-front: the bonnet centre stands as a raised panel; the surface between its creases (row 11) and
        # the wing edge (row 8) is a shallow valley (scuttle depth h0 -> h1 at the front edge)
        rg = float(np.interp(x, [-71.0, XWB - 12.0, XWB], [P['bon_ridge'][1], P['bon_ridge'][0], 0.15])) if zone == 'bonnet' else 0.0
        for j, s in zip(range(9, 14), st):
            R[j] = (x, y8*s, cz - (cz - z8)*s**P['camber_pow'] - dip*(j >= 12)*(1 - s/st[2]*0.5)
                    - rg*{9: 0.45, 10: 0.8}.get(j, 0.0))
    else:
        if x < XAF - 0.01:            # windscreen base corner: just ahead of the A-pillar foot
            y10, z10 = pillar(XAF)[2:]; y10 -= P['ws_base_dy']; z10 += P['ws_base_dz']
            y9, z9 = 0.5*(y8 + y10), 0.5*(z8 + z10)
        elif x <= XRT + 0.01:         # A pillar, roof rail
            y9, z9, y10, z10 = pillar(x)
        else:                         # rear screen side edge, C pillar sail
            yt, zt = pillar(XRT)[2:]; f = (x - XRT)/(XRB - XRT)
            y10, z10 = yt + f*(P['rs_y'] - yt), zt + f*(P['rs_z_base'] - zt)
            y9, z9 = pillar(x)[:2] if x <= XCF + 0.01 else (0.5*(y8 + y10), 0.5*(z8 + z10))
        R[9] = (x, y9, z9); R[10] = (x, y10, z10)
        for j, s in zip(range(11, 14), P['s_roof']):
            R[j] = (x, y10*s, cz - (cz - z10)*s**2)
    R[14] = (x, 0.0, cz - (dip if zone == 'bonnet' else 0.0))
    R = [list(p) for p in R]
    # screen ends warped in plan (corners of the windscreen base aft, rear screen base forward)
    for idx, x0, dx in ((I_WB, XWB, 1.5), (I_WT, XWT, 0.8), (I_RT, XRT, -0.8), (I_RB, XRB, -1.9)):
        if i == idx:
            y10 = R[10][1]
            for j in range(10, 15):
                R[j][0] = x0 + dx*(R[j][1]/y10)**2
    if i == I_CF:
        R[8][0] = R[9][0] = XCF
    for c, L, Rr in ((P['arch_f'], I_AFL, I_AFR), (P['arch_r'], I_ARL, I_ARR)):
        if L <= i <= Rr:
            xc, zc, r = c; t0, t1 = P['arch_theta']
            th = math.radians(t0 + (t1 - t0)*(i - L)/(Rr - L))
            R[4][0], R[4][2] = xc + r*math.cos(th), zc + r*math.sin(th)
            if i in (L, Rr):
                sgn = -1 if i == L else 1
                for j, tdeg in ((3, 18.0), (2, 0.0)):
                    a = math.radians(tdeg); R[j][0], R[j][2] = xc + sgn*r*math.cos(a), zc + r*math.sin(a)
                for j in (0, 1):
                    R[j][0] = xc + sgn*r
            R[5][2] = max(R[5][2], R[4][2] + 1.6)
    for p in R:
        p[1] = -abs(p[1])
    return R


def cap(ring, front):
    """End cap: 9 levels (rows 0..8 of the end ring) x 7 columns across to the centreline profile."""
    prof = NOSE if front else TAIL
    s_k, (p_lo, p_hi) = P['cap_s'], P['cap_p']
    ztop_cl = ring[14][2]; z0 = ring[0][2]; z4 = ring[4][2]; z8 = ring[8][2]
    zcl4 = z4 if front else z4
    G = [[None]*7 for _ in range(9)]
    for a in range(9):
        side = ring[a]
        if a <= 4:
            zc = max(side[2], prof[:, 2].min() + 0.2) if a == 0 else side[2]
        else:
            zc = zcl4 + ([*P['cap_f'], 1.0][a - 5])*(ztop_cl - zcl4)    # centre levels kept clear of the lid edge
        xcl = lin(zc, prof[:, 2], prof[:, 0])
        p = p_lo if a <= 3 else p_lo + (p_hi - p_lo)*(a - 3)/5.0
        for k, s in enumerate(s_k):
            if a == 8:
                G[a][k] = ring[8 + k]; continue
            if k == 0:
                G[a][k] = side; continue
            g = lin(s, P['cap_s'][::-1], P['nose_g']) if front and a <= 4 else s**p
            G[a][k] = [xcl + (side[0] - xcl)*g, side[1]*s, zc + (side[2] - zc)*g if front and a <= 4 else zc + (side[2] - zc)*s]
    # face under the lid edge: levels 5..7 per column between the bumper top (4) and the lid edge (8), spaced like
    # the centreline profile, so the face never folds back over the creased edge
    zl = [G[a][6][2] for a in range(4, 9)]; xl = [lin(z, prof[:, 2], prof[:, 0]) for z in zl]
    for a in (5, 6, 7):
        f = (zl[a - 4] - zl[0])/(zl[4] - zl[0]); h = (xl[a - 4] - xl[0])/(xl[4] - xl[0] + 1e-9)
        h = float(np.clip(h, 0.0, 1.0))
        fs = (ring[a][2] - ring[4][2])/(ring[8][2] - ring[4][2])            # the side ring's own spacing
        for k in range(1, 7):
            lo, hi = G[4][k], G[8][k]; fk = f + (fs - f)*s_k[k]**2
            G[a][k] = [lo[0] + h*(hi[0] - lo[0]), lo[1] + fk*(hi[1] - lo[1]), lo[2] + fk*(hi[2] - lo[2])]
    return G


def top_edge(ring, front):
    """Overwrite rows 9..14 of the end ring with the bonnet front / boot lid rear edge."""
    E = BFE if front else BLE; y8 = -ring[8][1]
    if front:       # wing top meets the bonnet corner (no notch where it poked ahead of and above it)
        ring[8] = [E[-1, 1] - 0.2, ring[8][1], min(ring[8][2], E[-1, 2] - 0.15)]
    for j, s in zip(range(9, 15), P['cap_s'][1:]):
        yy = y8*s; ring[j] = [lin(yy, E[:, 0], E[:, 1]), -yy, lin(yy, E[:, 0], E[:, 2])]
    ring[14][1] = 0.0


# ------------------------------------------------------------------ cage
def build_targets():
    C = [column(i) for i in range(NC)]
    top_edge(C[0], True); top_edge(C[-1], False)
    FC, RC = cap(C[0], True), cap(C[-1], False)
    verts, idx = [], {}

    def add(key, p):
        idx[key] = len(verts); verts.append(p)
    for i in range(NC):
        for j in range(NR):
            add(('m', i, j), C[i][j])
    for tag, G, ring in (('f', FC, 0), ('r', RC, NC - 1)):
        for a in range(9):
            for k in range(7):
                if a == 8:
                    idx[(tag, a, k)] = idx[('m', ring, 8 + k)]
                elif k == 0:
                    idx[(tag, a, k)] = idx[('m', ring, a)]
                else:
                    add((tag, a, k), G[a][k])
    faces = []
    for i in range(NC - 1):
        for j in range(NR - 1):
            faces.append(((i, j), [idx[('m', i, j)], idx[('m', i + 1, j)], idx[('m', i + 1, j + 1)], idx[('m', i, j + 1)]]))
    for tag, flip in (('f', False), ('r', True)):
        for a in range(8):
            for k in range(6):
                q = [idx[(tag, a, k)], idx[(tag, a + 1, k)], idx[(tag, a + 1, k + 1)], idx[(tag, a, k + 1)]]
                faces.append(((tag, a, k), q[::-1] if flip else q))
    return np.array(verts, float), faces, idx


def hole(key, windows=True):
    if key[0] in ('f', 'r'):
        return False
    i, j = key
    if (I_AFL <= i < I_AFR or I_ARL <= i < I_ARR) and j <= 3:
        return True
    if not windows:
        return False
    if j == 8 and (I_AF <= i < I_B1 or I_B2 <= i < I_CF):
        return True
    return 10 <= j <= 13 and (I_WB <= i < I_WT or I_RT <= i < I_RB)


def make_mesh(name, verts, faces, windows):
    """Half cage as a mesh; returns the mesh and the table index of each kept vertex."""
    used = np.zeros(len(verts), bool); keep_f = [q for key, q in faces if not hole(key, windows)]
    for q in keep_f:
        used[q] = True
    order = np.flatnonzero(used); new = -np.ones(len(verts), int); new[order] = np.arange(len(order))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts[order].tolist(), [], [[int(new[k]) for k in q] for q in keep_f])
    me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    roof = [f for f in bm.faces if f.calc_center_median().z > 43 and abs(f.calc_center_median().x) < 10]
    if sum(f.normal.z for f in roof) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return me, order


def set_creases(me, order, idx):
    """Crease weights on the feature loops (edge attribute crease_edge); window/arch rims fully sharp."""
    vid = {int(k): n for n, k in enumerate(order)}
    under = {idx[('m', i, 0)] for i in range(NC)} | {idx[(t, 0, k)] for t in 'fr' for k in range(7)}
    under = {vid[k] for k in under if k in vid}
    cw, want = P['crease'], {}

    def mark(a, b, w):
        if a in vid and b in vid:
            want[frozenset((vid[a], vid[b]))] = w
    for i in range(NC - 1):
        for j, w in ((5, cw['shoulder']), (8, cw['edge']), (2, cw['sill'])):
            mark(idx[('m', i, j)], idx[('m', i + 1, j)], w)
        if 0 < i and COLS[i + 1] < XWB:
            mark(idx[('m', i, 11)], idx[('m', i + 1, 11)], cw['bonnet'])
        if COLS[i + 1] <= P['arch_f'][0] - P['arch_f'][2] or COLS[i] >= P['arch_r'][0] + P['arch_r'][2]:
            mark(idx[('m', i, 4)], idx[('m', i + 1, 4)], cw['bumper'])     # bumper top, side part
    for ring in (0, NC - 1):
        for j in range(8, 14):
            mark(idx[('m', ring, j)], idx[('m', ring, j + 1)], cw['front'])
    for tag in 'fr':
        for k in range(6):
            mark(idx[(tag, 4, k)], idx[(tag, 4, k + 1)], cw['bumper'])
    cnt = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            cnt[ek] = cnt.get(ek, 0) + 1
    at = me.attributes.get('crease_edge') or me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    n_rim, rim = 0, {}
    for e in me.edges:
        a, b = e.vertices; w = want.get(frozenset((a, b)), 0.0)
        if cnt.get(e.key, 0) == 1:
            on_cl = abs(me.vertices[a].co.y) < 1e-9 and abs(me.vertices[b].co.y) < 1e-9
            if not on_cl and not (a in under and b in under):
                w = cw['hole']; n_rim += 1
                for u, v in ((a, b), (b, a)):
                    rim.setdefault(u, []).append(me.vertices[v].co - me.vertices[u].co)
        at.data[e.index].value = w
    # opening corners stay corners (no B-spline overshoot of the rim around a sharp turn)
    vc = me.attributes.get('crease_vert') or me.attributes.new('crease_vert', 'FLOAT', 'POINT')
    n_c = 0
    for v, d in rim.items():
        if len(d) == 2 and d[0].angle(-d[1], 0.0) > math.radians(P['corner_deg']):
            vc.data[v].value = 1.0; n_c += 1
    print('corner vertices', n_c)
    return len(want), n_rim


def material(name, rgb, rough=0.6, metal=0.0, coat=0.0, coat_rough=0.03, spec=0.5):
    """Principled material (S4 ruling P0e); the viewport/Workbench colour equals the base colour."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0); m.roughness = rough; m.metallic = metal
    m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    for k, v in (('Base Color', (*rgb, 1.0)), ('Roughness', rough), ('Metallic', metal), ('Coat Weight', coat),
                 ('Coat Roughness', coat_rough), ('Specular IOR Level', spec)):
        b.inputs[k].default_value = v
    return m


def materials():
    # glass over a chrome bowl, faked opaque (a clear lens over a bowl read milky under the warm look, iter 29)
    lens = material('lens', (0.62, 0.64, 0.66), 0.12, metal=0.6, coat=1.0)
    black = material('trim_black', (0.006, 0.006, 0.006), 0.55)
    bright = material('brightwork', (0.90, 0.90, 0.90), 0.10, metal=1.0)
    # very dark green satin, reads near black; the coat carries the shape highlights (conductor review, iter 35)
    return dict(body=material('paint', (0.008, 0.022, 0.014), 0.35, coat=0.3, coat_rough=0.3, spec=0.3), tub=black,
                slat=material('grille_slat', (0.035, 0.035, 0.035), 0.3),
                grille=black, trim=black, tyre=material('tyre', (0.015, 0.015, 0.015), 0.85),
                disc=material('wheel_silver', (0.75, 0.75, 0.75), 0.35, metal=0.9), lamp=lens, ind=lens,
                tail=material('tail_red', (0.30, 0.01, 0.01), 0.15, coat=0.5), smoke=material('smoked', (0.025, 0.022, 0.022), 0.08, coat=1.0),
                chrome=bright, exhaust=bright, plate=material('plate', (0.85, 0.85, 0.83), 0.4),
                rep=material('repeater', (0.6, 0.25, 0.02), 0.15, coat=0.5))


def smooth_by_angle_group(deg=30.0):
    """Geometry Nodes 'Smooth by Angle' (P0a): faces smooth, edges sharper than deg marked sharp."""
    g = bpy.data.node_groups.get('SmoothByAngle')
    if g:
        return g
    g = bpy.data.node_groups.new('SmoothByAngle', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    f = N.new('GeometryNodeSetShadeSmooth'); f.domain = 'FACE'; f.inputs['Shade Smooth'].default_value = True
    e = N.new('GeometryNodeSetShadeSmooth'); e.domain = 'EDGE'
    ang = N.new('GeometryNodeInputMeshEdgeAngle'); cmp = N.new('FunctionNodeCompare')
    cmp.data_type = 'FLOAT'; cmp.operation = 'LESS_EQUAL'; cmp.inputs[1].default_value = math.radians(deg)
    L.new(gi.outputs[0], f.inputs['Geometry']); L.new(f.outputs[0], e.inputs['Geometry'])
    L.new(ang.outputs['Unsigned Angle'], cmp.inputs[0]); L.new(cmp.outputs[0], e.inputs['Shade Smooth'])
    L.new(e.outputs[0], go.inputs[0])
    return g


# every solidified trim part gets a rounded rim (iter 29-30: flat 90 deg rims under the 30 deg rule read as
# decals; the blind reviewers preferred iter 24's rounded glossy lenses, handles and strips); recess floors plug
# their holes and stay square
def round_rim(ob):
    s = ob.modifiers.get('Solidify'); t = s.thickness if s else 0.2
    b = ob.modifiers.new('Bevel', 'BEVEL'); b.width = min(0.12, 0.45*t); b.segments = 5
    b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30.0)
    return b


def smooth_by_angle(ob):
    for m in [m for m in ob.modifiers if m.type == 'WEIGHTED_NORMAL']:
        ob.modifiers.remove(m)
    m = ob.modifiers.new('SmoothByAngle', 'NODES'); m.node_group = smooth_by_angle_group()
    return m


def add_obj(name, me, mat, coll):
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    me.materials.append(mat); return ob


def mirror_mod(ob, merge=True):
    m = ob.modifiers.new('Mirror', 'MIRROR'); m.use_axis = (False, True, False)
    m.use_clip = merge; m.use_mirror_merge = merge; m.merge_threshold = 1e-4
    return m


def subsurf(ob, view=2, render=3):
    s = ob.modifiers.new('Subsurf', 'SUBSURF'); s.levels, s.render_levels = view, render
    s.use_limit_surface = True; s.use_creases = True; s.quality = 3
    return s


def fit(ob, T_, n):
    """Move cage vertices so the limit surface passes through the targets (centreline kept at y 0)."""
    me = ob.data; V = np.array([v.co for v in me.vertices], float)
    tgt = np.array(T_, float); cl = np.abs(tgt[:, 1]) < 1e-9
    # the bonnet/wing corner over the lamp ends is too tight for the fit (it rippled into a fold): left unfitted
    w = np.where((tgt[:, 0] < -64.0) & (tgt[:, 2] > 21.0) & (np.abs(tgt[:, 1]) > 15.0), 0.0, 1.0)[:, None]
    for it in range(n):
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); em = ev.to_mesh()
        L = np.array([v.co for v in em.vertices[:len(V)]], float); ev.to_mesh_clear()
        err = np.linalg.norm(L - tgt, axis=1)
        print(f'fit {it}: max {err.max():.3f} mean {err.mean():.3f} mm')
        V += 0.9*w*(tgt - L); V[cl, 1] = 0.0; V[:, 1] = np.minimum(V[:, 1], 0.0)
        for v, p in zip(me.vertices, V):
            v.co = p
        me.update()
    return V


# ------------------------------------------------------------------ block-outs
def surface(ob):
    dg = bpy.context.evaluated_depsgraph_get(); return BVHTree.FromObject(ob, dg)


# ------------------------------------------------------------------ main
WORLD = '/Applications/Blender.app/Contents/Resources/5.2/datafiles/studiolights/world/courtyard.exr'


def look(sc):
    """Render setup: EEVEE, AgX, exposure 0, courtyard world at strength 1, rotation 0, DESATURATED to neutral
    grey (round-19 conductor review of iter 33: the warm HDRI turned the paint olive, silver bronze, chrome copper;
    the real car is black with grey reflections); every 3D view in Material Preview with this scene world."""
    sc.render.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
    w = bpy.data.worlds.new('courtyard'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(WORLD, check_existing=True)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.0
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 1.0
    nt.links.new(env.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], bg.inputs[0])
    for scr in bpy.data.screens:
        for a in scr.areas:
            for sp in a.spaces:
                if sp.type == 'VIEW_3D':
                    sh = sp.shading; sh.type = 'MATERIAL'; sh.use_scene_world = True
                    sp.clip_start = 1.0; sp.clip_end = 20000.0


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nn = argv[0] if argv else '01'
    base = argv[1] if len(argv) > 1 else os.path.join(os.environ.get('ANTARES_DRIVE', '/Volumes/BigMac_Ext/copilot_tmp/antares_r19'), 'iter')
    out = os.path.join(base, nn); os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    coll = bpy.data.collections.new('Sedan'); sc.collection.children.link(coll)
    mats = materials()
    verts, faces, idx = build_targets()
    obs = {}
    # dark closed tub (P0f fallback, iter 25 A/B: an open light cabin read as an empty shell): the same cage
    # moved inward/down with no window holes, so the openings read as dark tinted glass 1-2 mm behind the skin
    tub_v = verts.copy(); ti = P['tub_in']
    tub_v[:, 1] = np.sign(tub_v[:, 1])*np.maximum(np.abs(tub_v[:, 1]) - ti, 0.0)
    tub_v[:, 2] -= P['tub_top']*np.clip((tub_v[:, 2] - 18.0)/4.0, 0.0, 1.0)
    tub_v[:, 2] += 2*ti*np.clip((14.0 - tub_v[:, 2])/4.0, 0.0, 1.0)
    tub_v[:, 0] -= np.sign(tub_v[:, 0])*2*ti*np.clip((np.abs(tub_v[:, 0]) - 55.0)/5.0, 0.0, 1.0)
    for name, win, mat, V_ in (('body', True, 'body', verts), ('tub', False, 'tub', tub_v)):
        me, order = make_mesh(name, V_, faces, win)
        ob = add_obj(name, me, mats[mat], coll); obs[name] = ob
        n_cr, n_rim = set_creases(me, order, idx)
        for p in me.polygons:
            p.use_smooth = True
        mirror_mod(ob); subsurf(ob)
        print(name, 'cage', len(me.vertices), 'faces', len(me.polygons), 'creases', n_cr, 'rim edges', n_rim)
        fit(ob, V_[order], P['fit_iters'])
        ob['targets'] = V_[order].ravel().tolist()
    body, tub = obs['body'], obs['tub']
    tub.modifiers['Subsurf'].levels = 1
    cuts = bpy.data.collections.new('Cutters'); sc.collection.children.link(cuts)
    sys.path.insert(0, HERE); import trim
    trim.blockouts(body, coll, cuts, mats)
    # shell thickness (S4 P0b): solidify the cage before subdivision (outer and rim edges creased, so the outer
    # limit surface and the opening edges keep their shape) and relax the inner cage, which otherwise folds
    # through itself at tightly spaced concave crease loops. Measured strict crossings (viewport/render):
    # iter 24 1290/4154; end-thinning to 0.3 as ruled 874/3364; this 94/239 (zero not reached, see notes)
    sw = body.modifiers.new('Solidify', 'SOLIDIFY'); sw.thickness = P['shell_t']; sw.offset = -1.0
    sw.use_even_offset = False; sw.use_rim = True; sw.use_quality_normals = False
    sw.edge_crease_outer = 1.0; sw.edge_crease_rim = 1.0; sw.edge_crease_inner = 0.0
    body.vertex_groups.new(name='inner'); sw.shell_vertex_group = 'inner'
    sm = body.modifiers.new('InnerSmooth', 'SMOOTH'); sm.vertex_group = 'inner'; sm.factor = 0.5; sm.iterations = 3
    bpy.context.view_layer.objects.active = body
    for name in ('Solidify', 'InnerSmooth'):
        while body.modifiers.find(name) > body.modifiers.find('Subsurf'):
            bpy.ops.object.modifier_move_up(modifier=name)
    for c in cuts.objects:   # one Boolean per cutter: the collection operand leaves non-manifold edges
        bo = body.modifiers.new('Recess_' + c.name[4:], 'BOOLEAN'); bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'; bo.object = c
    sy = mirror_mod(body); sy.name = 'Symmetry'; sy.use_bisect_axis[1] = True   # exact symmetry after solidify
    trim.wheels(coll, mats)
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and not ob.hide_render:
            if ob.name != 'body' and 'floor' not in ob.name and 'Solidify' in ob.modifiers and 'Bevel' not in ob.modifiers:
                round_rim(ob)
            smooth_by_angle(ob)
    sc['iteration'] = nn
    look(sc)
    path = os.path.join(out, f'antares-{nn}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print('saved', path)


if __name__ == '__main__':
    main()
