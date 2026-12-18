"""Round 19 S2: the clay shell of the 150 mm sedan, built from Antares/agents/ref/stations.json.

One continuous half cage (y <= 0) of quads whose edge loops follow the feature lines of the station table,
mirrored exactly at y = 0, Subdivision Surface (2 view / 3 render), fitted so the limit surface passes through
the table targets, then Solidify (1 mm reveal in the window and arch openings). Separate simple block-outs:
wheels, lamps, grille, mirrors, boot spoiler, exhaust, dark cabin tub.

Run: Blender -b --factory-startup -P Antares/scripts/shell.py -- NN [outdir]
Writes <outdir or /Volumes/BigMac_Ext/antares_r19/iter>/NN/antares-NN.blend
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
    bon_crease=(0.47, 0.62), bon_valley=0.0,  # bonnet creases (row 11) from the lamp inner ends to the scuttle; centre dip
    s_roof=[0.62, 0.36, 0.15],         # roof/screen rows 11..13 as fractions of the rail half-breadth
    glass_g=0.458,                     # side glass tumblehome: half-breadth lost per mm of height (belt -> DLO top)
    ws_base_dy=0.5, ws_base_dz=0.6, ws_top_drop=1.0, rs_y=19.5, rs_z_base=33.2, rail_dz=0.8, rail_dy=1.0, ws_bow=1.3, rs_bow=1.1,
    nose_g=[0.0, 0.08, 0.19, 0.30, 0.40, 0.62, 1.0],   # front cap plan set-back (fraction, at cap_s) below the bumper top:
    # photo-side silhouette envelope (the nose is pointed in plan: 1.0 mm back at y 8, 1.7 at y 14, 2.2 at y 18)
    camber_pow=2.2, cap_p=(4.5, 2.5), cap_s=[1.0, 0.93, 0.8, 0.6, 0.4, 0.2, 0.0], cap_f=[0.3, 0.56, 0.78],
    under_in=2.5, under_end=0.6, lip_drop=-0.5, corner_in=0.8, shell_t=1.0, tub_in=1.6,
    disc_y=2.0, crease=dict(bonnet=0.55, shoulder=0.9, edge=0.9, front=1.0, bumper=0.85, sill=0.5, hole=1.0),
    fit_iters=6, corner_deg=40.0,
)
if os.environ.get('SHELL_P'):                  # experiment overrides, e.g. SHELL_P='{"fit_iters": 0}'
    P.update(json.loads(os.environ['SHELL_P']))


# ------------------------------------------------------------------ table access
def series(key, field='z', sigma=0.0):
    xs, vs = [], []
    for s in T['stations']:
        e = s[field].get(key)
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
TAIL = np.vstack([[(70.0, 0.0, 9.3), (73.4, 0.0, 9.8), (74.6, 0.0, 10.5)], TAIL[TAIL[:, 2] > 10.6]])  # bumper underside
# tucked up ~1.7 mm (photo-rear-right: square lower edge)
BFE = np.array([(0, -71.7, 20.3), (3.5, -71.6, 20.3), (7.5, -70.3, 20.6), (11.5, -68.6, 21.6),
                (15.5, -67.6, 22.4), (19.0, -66.9, 22.6), (21.5, -66.5, 22.8)])   # bonnet front edge (y, x, z), set
# back at the corners to the photo-side silhouette envelope (raked lamp faces)
BLE = np.array([(0, 72.3, 29.8), (8.7, 71.8, 29.8), (14.2, 70.9, 29.8), (19.0, 70.1, 29.9),
                (22.0, 69.5, 30.0)])        # boot lid rear edge (y, x, z): photo-rear-right lid edge trace z 29.7-29.9;
# the photo-side outline (back-projected at y 0..-25) puts the deck top incl. the kick-up at z 30.4 by x 71.3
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
    else:
        z10 = min(z9 + P['rail_dz'], crown(x) - 0.35)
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
    R[0] = (xl, hb - ui, sb); R[1] = (xl, hb - P['corner_in'], sb + 0.7)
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
        for j, s in zip(range(9, 14), st):
            R[j] = (x, y8*s, cz - (cz - z8)*s**P['camber_pow'] - dip*(j >= 12)*(1 - s/st[2]*0.5))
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


def material(name, rgb, rough=0.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0); m.roughness = rough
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
    for it in range(n):
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); em = ev.to_mesh()
        L = np.array([v.co for v in em.vertices[:len(V)]], float); ev.to_mesh_clear()
        err = np.linalg.norm(L - tgt, axis=1)
        print(f'fit {it}: max {err.max():.3f} mean {err.mean():.3f} mm')
        V += 0.9*(tgt - L); V[cl, 1] = 0.0; V[:, 1] = np.minimum(V[:, 1], 0.0)
        for v, p in zip(me.vertices, V):
            v.co = p
        me.update()
    return V


# ------------------------------------------------------------------ block-outs
def surface(ob):
    dg = bpy.context.evaluated_depsgraph_get(); return BVHTree.FromObject(ob, dg)


def patch(name, bvh, path_xy, z0, z1, nu, nv, off, thick, mat, coll, mirror=True, hub=None):
    """A grid laid on the shell: path in plan (x, y) x heights z0..z1 (scalars or one per path point), projected
    onto the surface along horizontal rays (from a plan hub point, or along the path normal when hub is None),
    then solidified. A ray that slips past an edge (hit much deeper than the row below) keeps the row-below depth."""
    path = np.array(path_xy, float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    z0 = np.broadcast_to(np.asarray(z0, float), len(path)); z1 = np.broadcast_to(np.asarray(z1, float), len(path))
    tg = np.gradient(path, axis=0); nrm2 = np.c_[tg[:, 1], -tg[:, 0]]       # path normals, interpolated along it
    nrm2 *= np.where((nrm2*path).sum(1) < 0, -1.0, 1.0)[:, None]
    bm = bmesh.new(); G = []; depth = {}
    for a in range(nv + 1):
        row = []
        for b in range(nu + 1):
            t = seg[-1]*b/nu; x, y = np.interp(t, seg, path[:, 0]), np.interp(t, seg, path[:, 1])
            zb, zt = np.interp(t, seg, z0), np.interp(t, seg, z1); z = zb + (zt - zb)*a/nv
            if hub is None:
                d = Vector((np.interp(t, seg, nrm2[:, 0]), np.interp(t, seg, nrm2[:, 1]), 0.0)).normalized()
            else:
                d = Vector((x - hub[0], y - hub[1], 0.0)).normalized()
            o = Vector((x, y, z)) + d*40.0; loc, nrm, _, dist = bvh.ray_cast(o, -d)
            if loc is None or (b in depth and dist > depth[b] + 1.2):
                dist = depth.get(b, 40.0); loc = o - d*dist; nrm = d
            depth[b] = dist
            row.append(bm.verts.new(loc + nrm*off))
        G.append(row)
    for a in range(nv):
        for b in range(nu):
            bm.faces.new((G[a][b], G[a][b + 1], G[a + 1][b + 1], G[a + 1][b]))
    bm.normal_update()
    if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = add_obj(name, me, mat, coll)
    if mirror:
        mirror_mod(ob, merge=False)
    s = ob.modifiers.new('Solidify', 'SOLIDIFY'); s.thickness = thick; s.offset = 1.0
    return ob


def tyre_mesh(name, width=6.4, r_in=7.1):
    prof = [(r_in, -width/2), (8.7, -width/2 - 0.15), (9.45, -width/2 + 0.35), (TYRE_R, -width/2 + 1.0),
            (TYRE_R, width/2 - 1.0), (9.45, width/2 - 0.35), (8.7, width/2 + 0.15), (r_in, width/2),
            (r_in - 0.3, 0.0)]
    n = 64; bm = bmesh.new(); rings = []
    for k in range(n):
        a = 2*math.pi*k/n
        rings.append([bm.verts.new((r*math.cos(a), w, r*math.sin(a))) for r, w in prof])
    m = len(prof)
    for k in range(n):
        A, B = rings[k], rings[(k + 1) % n]
        for i in range(m):
            bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def disc_mesh(name, r=7.1):
    """Flat five-spoke disc. Photo-side wheel: the windows between the broad spokes run from r 3.3 out to the
    rim (6.35) and widen outward (about 19 deg inner, 34 deg outer)."""
    radii = [0.0, 1.5, 2.4, 3.3, 4.3, 5.3, 6.35, r]; m = 10; bm = bmesh.new()
    half = lambda rr: 9.5 + 7.5*float(np.clip((rr - 3.3)/3.05, 0, 1))
    ctr = bm.verts.new((0, 0, 0)); R = []
    for rr in radii[1:]:
        ring = []
        for k in range(5):
            for a in np.linspace(90 + 72*k + half(rr), 90 + 72*(k + 1) - half(rr), m):
                ring.append(bm.verts.new((rr*math.cos(math.radians(a)), 0, rr*math.sin(math.radians(a)))))
        R.append(ring)
    n = 5*m
    for k in range(n):
        bm.faces.new((ctr, R[0][k], R[0][(k + 1) % n]))
    for i in range(len(R) - 1):
        win = 3.3 <= radii[i + 1] and radii[i + 2] <= 6.35
        for k in range(n):
            if win and k % m == m - 1:
                continue
            bm.faces.new((R[i][k], R[i + 1][k], R[i + 1][(k + 1) % n], R[i][(k + 1) % n]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def sweep(name, secs, mat, coll, mirror=True, cap=True):
    """A tube through closed cross-sections (lists of equal-length point lists), ends capped."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in sec] for sec in secs]; m = len(secs[0])
    for A, B in zip(R[:-1], R[1:]):
        for k in range(m):
            bm.faces.new((A[k], A[(k + 1) % m], B[(k + 1) % m], B[k]))
    if cap:
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = add_obj(name, me, mat, coll)
    if mirror:
        mirror_mod(ob, merge=False)
    return ob


def side_y(bvh, x, z, y0=-45.0):
    """Body side surface half-breadth at (x, z) (ray along +y), None when the ray misses."""
    loc = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))[0]
    return None if loc is None else loc.y


def arches(bvh, coll, mats):
    """Dark wheelhouse liners (no daylight through the arch) and a 0.7 mm body-colour lip round each opening."""
    for tag, (xc, zc, r) in (('F', P['arch_f']), ('R', P['arch_r'])):
        n = 40; angs = [math.radians(-25 + 230*k/n) for k in range(n + 1)]
        yo = -HBM(xc) + 0.6; yi = -15.5; R = r + 0.25
        sweep('liner_' + tag, [[(xc + rr*math.cos(a), yy, zc + rr*math.sin(a)) for rr, yy in
                                ((R, yo), (R + 0.3, yo), (R + 0.3, yi), (R, yi))] for a in angs], mats['tub'], coll)
        wall = [(xc + R*math.cos(a), yi, zc + R*math.sin(a)) for a in angs]
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in wall])
        me = bpy.data.meshes.new('liner_wall_' + tag); bm.to_mesh(me); bm.free()
        mirror_mod(add_obj('liner_wall_' + tag, me, mats['tub'], coll), merge=False)
        secs = []
        ys = {}
        for a in [math.radians(4 + 172*k/n) for k in range(n + 1)]:
            sec = []
            for dr, dy in ((0.0, -0.05), (0.7, -0.05), (0.7, 0.45), (0.0, 0.45)):
                x, z = xc + (r + dr)*math.cos(a), zc + (r + dr)*math.sin(a)
                y = side_y(bvh, x, z); ys[dr] = y if y is not None and abs(y + HBM(xc)) < 2.5 else ys.get(dr, -HBM(xc))
                sec.append((x, ys[dr] - 0.35 + dy if dy < 0 else ys[dr] + dy, z))
            secs.append(sec)
        sweep('arch_lip_' + tag, secs, mats['body'], coll)


def wheels(coll, mats):
    for tag, x, tr in (('F', AXF, TRACK_F), ('R', AXR, TRACK_R)):
        yc = -tr/2
        me = tyre_mesh('tyre_' + tag)
        for v in me.vertices:
            v.co.x += x; v.co.y += yc; v.co.z = max(v.co.z + WZ, 0.0)
        ob = add_obj('tyre_' + tag, me, mats['tyre'], coll); mirror_mod(ob, merge=False)
        sm = ob.modifiers.new('Smooth', 'WEIGHTED_NORMAL')
        me = disc_mesh('disc_' + tag)
        for v in me.vertices:
            v.co.x += x; v.co.y += yc - P['disc_y']; v.co.z += WZ
        ob = add_obj('disc_' + tag, me, mats['disc'], coll); mirror_mod(ob, merge=False)
        s = ob.modifiers.new('Solidify', 'SOLIDIFY'); s.thickness = 0.5; s.offset = 1.0
        n = 48; ca = [(math.cos(2*math.pi*k/n), math.sin(2*math.pi*k/n)) for k in range(n + 1)]
        sweep('rim_' + tag, [[(x + rr*c, yc + yy, WZ + rr*sn) for rr, yy in
                              ((6.45, -3.05), (7.1, -3.2), (7.1, -P['disc_y'] + 0.2), (6.45, -P['disc_y'] + 0.2))]
                             for c, sn in ca], mats['disc'], coll)        # silver rim lip, disc recessed behind it
        bm = bmesh.new()
        for yy in (yc - 1.35, yc - 1.05):
            ring = [bm.verts.new((x + 6.9*math.cos(2*math.pi*k/n), yy, WZ + 6.9*math.sin(2*math.pi*k/n)))
                    for k in range(n)]
            bm.faces.new(ring)
        me = bpy.data.meshes.new('wheel_back_' + tag); bm.to_mesh(me); bm.free()
        mirror_mod(add_obj('wheel_back_' + tag, me, mats['tub'], coll), merge=False)


def box(name, lo, hi, mat, coll, bevel=0.0, mirror=True):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([(a + b)/2 + c*(b - a) for a, b, c in zip(lo, hi, v.co)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = add_obj(name, me, mat, coll)
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3
    if mirror:
        mirror_mod(ob, merge=False)
    return ob


def tail(bvh, coll, mats):
    """Tail band (photo-rear-right, back-projected onto the shell): dark full-width band z 20..27.9, outer lamps
    divided red / smoked / red wrapping the corner, red strips running inward to a recessed plate pocket."""
    dark, red, smoke = mats['grille'], mats['tail'], mats['smoke']
    wrap = [(73.0, -18.0), (72.2, -21.0), (71.0, -23.6), (69.0, -25.4), (66.4, -26.2)]
    zp0, zp1, yp = 22.4, 27.6, 9.7
    patch('tail_band', bvh, [(73.0, -yp)] + wrap, 20.0, 27.9, 22, 6, 0.04, 0.3, dark, coll)
    patch('tail_band_lo', bvh, [(73.0, 0.0), (73.0, -yp)], 20.0, zp0, 8, 2, 0.04, 0.3, dark, coll)
    patch('tail_band_hi', bvh, [(73.0, 0.0), (73.0, -yp)], zp1, 27.9, 8, 1, 0.04, 0.3, dark, coll)
    for nm, z0, z1, m in (('top', 25.9, 27.7, red), ('mid', 23.1, 25.9, smoke), ('low', 20.3, 23.1, red)):
        patch('tail_lamp_' + nm, bvh, wrap, z0 + 0.08, z1 - 0.08, 16, 2, 0.14, 0.3, m, coll)
    for nm, z0, z1 in (('top', 26.0, 27.6), ('low', 20.7, 22.7)):
        patch('tail_strip_' + nm, bvh, [(73.0, -10.5), (73.0, -17.6)], z0, z1, 8, 1, 0.12, 0.3, red, coll)
    patch('plate_pocket', bvh, [(73.0, 0.0), (73.0, -yp + 0.05)], zp0 + 0.05, zp1 - 0.05, 8, 2, -0.66, 0.15, dark, coll)
    patch('plate_rear', bvh, [(73.0, 0.0), (73.0, -8.6)], 23.0, 27.0, 8, 2, -0.4, 0.15, mats['lamp'], coll)
    return box('cut_plate', (71.9, -yp, zp0), (78.0, yp, zp1), mats['grille'], coll, mirror=False)


def cutter(ob, cuts):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    cuts.objects.link(ob); ob.display_type = 'WIRE'; ob.hide_render = True
    return ob


def face(bvh, coll, cuts, mats):
    """Front from photo-front traces back-projected onto the shell: headlamps with rounded inner ends, separate
    wraparound indicators, recessed grille with two slats, plate, fog lamps and intake recessed in the bumper,
    chrome bumper strip and a dark lower lip."""
    lamp, dark, tub = mats['lamp'], mats['grille'], mats['tub']
    hl = [(-72.3, -9.8), (-72.25, -10.3), (-72.1, -11.2), (-71.9, -12.6), (-71.6, -14.5), (-71.2, -17.5), (-70.7, -20.9)]
    unit = hl + [(-70.0, -22.4), (-68.6, -24.4), (-66.6, -25.5), (-64.4, -25.9)]
    patch('lamp_frame', bvh, unit, [17.9, 17.7, 17.6, 17.5, 17.5, 17.4, 17.3, 17.3, 17.3, 17.5, 17.9],
          [20.6, 21.0, 21.3, 21.5, 21.8, 21.9, 21.9, 21.8, 21.4, 20.5, 19.4], 30, 6, 0.03, 0.3, dark, coll)
    patch('headlamp', bvh, hl, [18.1, 17.85, 17.75, 17.7, 17.65, 17.6, 17.55],
          [20.5, 20.9, 21.15, 21.35, 21.6, 21.7, 21.7], 24, 6, 0.1, 0.3, lamp, coll)
    patch('indicator', bvh, unit[7:], [17.6, 17.6, 17.8, 18.2], [21.65, 21.25, 20.4, 19.2], 10, 4, 0.1, 0.3,
          mats['ind'], coll)
    cutter(patch('cut_grille', bvh, [(-72.4, 9.3), (-72.4, -9.3)], 17.1, 20.0, 8, 3, -0.8, 1.6, tub, coll,
                 mirror=False), cuts)
    patch('grille_floor', bvh, [(-72.4, 9.4), (-72.4, -9.4)], 17.0, 20.2, 8, 3, -0.74, 0.1, tub, coll, mirror=False)
    for z0 in (17.9, 18.9):
        patch('grille_slat', bvh, [(-72.4, 9.3), (-72.4, -9.3)], z0, z0 + 0.4, 8, 1, -0.55, 0.3, mats['trim'], coll,
              mirror=False)
    cutter(patch('cut_fog', bvh, [(-74.3, -13.5), (-73.8, -19.5)], 10.2, 12.0, 6, 2, -0.6, 3.0, tub, coll), cuts)
    patch('foglamp', bvh, [(-74.3, -13.6), (-73.8, -19.4)], 10.3, 11.9, 6, 2, -0.5, 0.15, lamp, coll)
    cutter(patch('cut_intake', bvh, [(-74.8, 12.0), (-74.8, -12.0)], 9.1, 10.6, 10, 2, -0.6, 3.0, tub, coll,
                 mirror=False), cuts)
    patch('intake_floor', bvh, [(-74.8, 12.1), (-74.8, -12.1)], 9.0, 10.7, 10, 2, -0.55, 0.1, tub, coll, mirror=False)
    patch('plate_front', bvh, [(-74.8, 8.6), (-74.8, -8.6)], 11.7, 15.1, 8, 2, 0.12, 0.2, mats['plate'], coll,
          mirror=False)
    wrapf = [(-74.6, 0.0), (-74.4, -16.0), (-73.4, -21.0), (-71.2, -24.6), (-68.0, -26.6), (-62.5, -27.3)]
    # black lower spoiler (separate part): photo-side outline steps back under the bumper face to x -71.3 (y 0) /
    # -68.4 (y -25) and runs back to the arch with its bottom at z 5.5 to 6
    lip = [(-71.3, 0.0, 6.0), (-71.0, -8.0, 5.95), (-70.4, -14.0, 5.9), (-69.5, -19.0, 5.8), (-68.6, -23.0, 5.7),
           (-67.4, -25.6, 5.6), (-64.5, -26.6, 5.55), (-61.0, -26.9, 5.6)]
    L = resample(np.array(lip), 0.6); secs = []
    for k, (x, y, zb) in enumerate(L):
        t = L[min(k + 1, len(L) - 1), :2] - L[max(k - 1, 0), :2]; t /= np.linalg.norm(t); nx, ny = t[1], -t[0]
        if nx > 0 and abs(ny) < abs(nx):
            nx, ny = -nx, -ny
        if nx*x + ny*y < 0:
            nx, ny = -nx, -ny
        secs.append([(x + nx*a, y + ny*a, z) for a, z in ((0.0, zb), (0.0, 8.6), (-1.6, 8.6), (-1.6, zb))])
    secs = secs[::-1] + [[(x, -y, z) for x, y, z in sec] for sec in secs[1:]]
    sweep('spoiler_front', secs, dark, coll, mirror=False)
    # chrome strip only outboard of the plate (photo-front), top at plate-top height rising to the corners
    patch('strip_front', bvh, [(-74.6, -9.4)] + wrapf[1:-1] + [(-59.3, -27.6)], [15.0, 15.3, 15.4, 15.5, 15.4, 14.9],
          [15.75, 16.05, 16.15, 16.25, 16.15, 15.65], 26, 2, 0.05, 0.4, mats['chrome'], coll)


def resample(pts, step):
    pts = np.array(pts, float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, seg[-1], max(2, int(seg[-1]/step) + 1))
    return np.c_[[np.interp(t, seg, pts[:, k]) for k in range(pts.shape[1])]].T


def side_rib(name, bvh, xz, w, d_out, d_in, mat, coll, yfun=None, push=0.0, centre=None):
    """Tube along a side path (x, z), w wide in the side plane, from d_out outside to d_in inside the body side
    (horizontal ray), or around the plane yfun(x, z) where the side is open (windows). push moves the path away
    from a centre point (x, z) in the side plane (to sit on the frame round an opening)."""
    Q = resample(xz, 0.5); rows = []
    for k, (x, z) in enumerate(Q):
        t = Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]; t /= np.linalg.norm(t); nx, nz = -t[1], t[0]
        if centre is not None:
            if (x - centre[0])*nx + (z - centre[1])*nz < 0:
                nx, nz = -nx, -nz
            x, z = x + push*nx, z + push*nz
        rows.append([x, z, nx, nz, yfun(x, z) if yfun else side_y(bvh, x, z)])
    ok = [r[4] for r in rows if r[4] is not None]; prev = ok[0]; secs = []
    for x, z, nx, nz, y in rows:
        y = prev if y is None else y; prev = y
        secs.append([(x + a*nx*w/2, y + d, z + a*nz*w/2) for a, d in ((-1, -d_out), (1, -d_out), (1, d_in), (-1, d_in))])
    return sweep(name, secs, mat, coll)


def top_shuts(bvh, coll, cuts, mats):
    """Bonnet and boot lid shut lines along the wing / quarter tops (S1 bonnet_edge and boot_deck_edge, smoothed):
    dark 0.4 mm inlay lines laid with vertical rays. Cut as Booleans they empty the mesh (the shell self-overlaps
    under these creases), so they stay inlays until the panels are split."""
    for name, path in (('bonnet', [(-69.9, -21.3), (-64.0, -23.5), (-58.0, -24.2), (-48.0, -24.0), (-33.6, -24.0)]),
                       ('boot', [(48.6, -24.4), (54.0, -24.5), (60.0, -24.2), (66.0, -23.4), (69.8, -22.0)])):
        Q = resample(np.array(path)[:, :2], 0.5); secs = []
        for k, (x, y) in enumerate(Q):
            t = Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]; t /= np.linalg.norm(t); nx, ny = -t[1], t[0]
            hit = bvh.ray_cast(Vector((x, y, 70.0)), Vector((0, 0, -1)))[0]; z = hit.z if hit else secs[-1][0][2] + 1.0
            secs.append([(x + a*nx*0.2, y + a*ny*0.2, z + d) for a, d in ((-1, 0.04), (1, 0.04), (1, -0.4), (-1, -0.4))])
        sweep('shut_' + name, secs, mats['grille'], coll)


def flank(bvh, coll, cuts, mats):
    """Side detail measured on photo-side: chrome window surround on the DLO, black B-pillar (x 1.5..5.7) and
    rear-door divider with the fixed quarter-light, door shut grooves (cut 0.5 mm into the shell), handles and
    the side repeater."""
    D = poly('dlo')
    zb = lambda x: float(np.interp(x, [-29.6, 4.0, 26.0, 39.2], [27.7, 28.7, 29.7, 33.3]))
    ybelt = lambda x: float(np.interp(x, [-29.6, 4.0, 26.0, 39.2], [-25.9, -24.6, -24.5, -22.9]))
    ytop = -18.0; ztop = 42.6
    yplane = lambda x, z: ybelt(x) + (ytop - ybelt(x))*float(np.clip((z - zb(x))/(ztop - zb(x)), 0, 1))
    cen = (D[:, 0].mean(), D[:, 2].mean())
    frame = lambda x, z: min(side_y(bvh, x, z) or 0.0, yplane(x, z) - 0.3)
    side_rib('dlo_chrome', bvh, D[:, [0, 2]], 0.6, 0.3, 0.2, mats['chrome'], coll, yfun=frame, push=0.35, centre=cen)
    side_rib('b_pillar', bvh, [(3.6, zb(3.6) - 0.2), (3.6, 42.8)], 4.2, 0.2, 0.6, mats['trim'], coll, yfun=yplane)
    side_rib('divider', bvh, [(23.6, 42.6), (28.6, zb(28.6))], 1.2, 0.2, 0.6, mats['trim'], coll, yfun=yplane)
    for k, x in (('f', 1.4), ('r', 5.8)):
        side_rib('b_chrome_' + k, bvh, [(x, zb(x)), (x, 42.6)], 0.4, 0.3, 0.1, mats['chrome'], coll, yfun=yplane)
    shuts = dict(front=[(-32.1, 28.6), (-32.1, 9.6)], mid=[(3.2, 28.9), (3.2, 18.1), (3.5, 9.6)],
                 rear=[(34.6, 30.4), (35.6, 28.1), (35.9, 26.6), (35.8, 23.6), (35.8, 21.6), (34.7, 20.7),
                       (31.8, 20.1), (29.8, 18.5), (28.1, 16.0), (27.4, 14.8), (27.3, 9.6)])   # the door bottoms sit on the sill crease (a groove there empties the Boolean)
    for k, path in shuts.items():
        cutter(side_rib('cut_shut_' + k, bvh, path, 0.4, 1.0, 0.5, mats['tub'], coll), cuts)
    for k, (x0, x1, z0, z1) in dict(front=(-5.3, -1.0, 23.3, 25.0), rear=(27.3, 31.5, 24.1, 25.8)).items():
        patch('handle_' + k, bvh, [(x0, -28.0), (x1, -28.0)], z0, z1, 4, 2, 0.05, 0.35, mats['grille'], coll)
    patch('repeater', bvh, [(-39.6, -28.0), (-38.2, -28.0)], 20.6, 21.5, 2, 1, 0.05, 0.25, mats['rep'], coll)


def mirror_head(coll, mats):
    """Door mirror from photo-side (head x -28.3..-20.0, z 28.4..32.6, top rising rearward, rounded nose) and
    photo-front (head out to about y -32.4); the root sits on the sail at the A-pillar foot."""
    prof = [(-28.3, 29.6), (-27.9, 28.7), (-27.0, 28.4), (-21.0, 28.4), (-20.1, 28.8), (-20.0, 31.0), (-20.4, 32.3),
            (-21.4, 32.6), (-25.0, 32.2), (-27.3, 31.3), (-28.1, 30.5)]
    secs = []
    for y, sc, ax, az in ((-25.6, 0.45, -28.3, 29.6), (-26.8, 0.8, -28.3, 29.6), (-28.0, 1.0, 0, 0), (-31.2, 1.0, 0, 0),
                          (-32.4, 0.8, -24.2, 30.5)):
        secs.append([(ax + (x - ax)*sc if sc != 1 else x, y, az + (z - az)*sc if sc != 1 else z) for x, z in prof])
    sweep('mirror', secs, mats['body'], coll)
    glass = [[(-20.15, y, z) for y, z in sec] for sec in ([(-28.4, 28.9), (-28.4, 32.1), (-31.0, 32.1), (-31.0, 28.9)],
                                                         [(-28.4, 28.9), (-28.4, 32.1), (-31.0, 32.1), (-31.0, 28.9)])]
    glass[1] = [(-19.95, y, z) for _, y, z in glass[1]]
    sweep('mirror_glass', glass, mats['grille'], coll)


def wipers(bvh, coll, mats):
    """Two black wiper arms parked along the windscreen base (photo-front: blades from the centre to near each
    A-pillar), resting on the lower screen frame."""
    def edge(y):
        prev = None
        for x in np.arange(-37.0, -24.0, 0.1):
            h = bvh.ray_cast(Vector((x, y, 70.0)), Vector((0, 0, -1)))[0]
            if h is None or (prev is not None and h.z < prev[1] - 2.0):
                return prev
            prev = (x, h.z)
        return prev
    for name, y0, y1 in (('wiper_l', -2.0, -21.0), ('wiper_r', 16.0, -1.0)):
        secs = []
        for y in np.linspace(y0, y1, 12):
            x, z = edge(y); x, z = x + 0.7, z + 0.15
            secs.append([(x - 0.3, y, z), (x + 0.3, y, z + 0.25), (x + 0.3, y, z + 0.65), (x - 0.3, y, z + 0.4)])
        sweep(name, secs, mats['grille'], coll, mirror=False)


def blockouts(body, coll, cuts, mats):
    bvh = surface(body)
    lamp, dark = mats['lamp'], mats['grille']
    face(bvh, coll, cuts, mats)
    flank(bvh, coll, cuts, mats)
    wipers(bvh, coll, mats)
    # rubbing strips: doors and rear bumper (photo-side traces)
    patch('strip_side', bvh, [(-38.9, -28.0), (27.8, -28.0)], [14.6, 15.2], [15.7, 16.3], 30, 2, 0.05, 0.45,
          dark, coll)
    patch('strip_rear', bvh, [(49.3, -27.6), (69.0, -27.2), (72.5, -24.0), (74.5, -18.0), (74.5, 0.0)],
          [16.0, 16.4, 16.5, 16.5, 16.5], [17.1, 17.4, 17.5, 17.5, 17.5], 26, 2, 0.05, 0.45, dark, coll)
    patch('strip_side_chrome', bvh, [(-38.9, -28.0), (27.8, -28.0)], [15.4, 16.0], [15.75, 16.35], 30, 1, 0.5, 0.08,
          mats['chrome'], coll)
    patch('strip_rear_chrome', bvh, [(49.3, -27.6), (69.0, -27.2), (72.5, -24.0), (74.5, -18.0), (74.5, 0.0)],
          [16.75, 17.05, 17.15, 17.15, 17.15], [17.1, 17.4, 17.5, 17.5, 17.5], 26, 1, 0.5, 0.08, mats['chrome'], coll)
    top_shuts(bvh, coll, cuts, mats)
    cutter(tail(bvh, coll, mats), cuts)
    arches(bvh, coll, mats)
    # boot spoiler (trim sheet): photo-rear-left shows a soft kick-up formed in the lid edge, not a wedge; it fades
    # out round the lid corners
    secs = []
    for k in range(15):
        yy = -22.0*k/14; xe = lin(-yy, BLE[:, 0], BLE[:, 1]) - 0.3
        h = 0.55*float(np.clip((22.0 + yy)/6.0, 0.15, 1.0))
        zs = bvh.ray_cast(Vector((xe - 1.2, yy, 60.0)), Vector((0, 0, -1)))[0].z
        secs.append([(xe - 3.0, yy, zs - 0.3), (xe - 0.1, yy, zs - 0.3), (xe, yy, zs + h*0.8), (xe - 0.6, yy, zs + h),
                     (xe - 1.6, yy, zs + h*0.6)])
    secs = secs[::-1]
    sweep('spoiler', secs, mats['body'], coll)
    mirror_head(coll, mats)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.0, depth=7.0, location=(69.8, -16.0, 8.4),
                                        rotation=(0, math.pi/2, 0))
    e = bpy.context.active_object; e.name = 'exhaust'
    for c in e.users_collection:
        c.objects.unlink(e)
    coll.objects.link(e); e.data.materials.append(mats['exhaust'])


# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nn = argv[0] if argv else '01'
    base = argv[1] if len(argv) > 1 else '/Volumes/BigMac_Ext/antares_r19/iter'
    out = os.path.join(base, nn); os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    coll = bpy.data.collections.new('Sedan'); sc.collection.children.link(coll)
    mats = dict(body=material('clay_body', (0.55, 0.55, 0.53)), tub=material('clay_dark', (0.10, 0.10, 0.11)),
                tyre=material('clay_tyre', (0.07, 0.07, 0.07)), disc=material('clay_disc', (0.80, 0.80, 0.80)),
                lamp=material('clay_lamp', (0.82, 0.84, 0.86)), grille=material('clay_grille', (0.12, 0.12, 0.12)),
                tail=material('clay_tail', (0.35, 0.14, 0.13)), smoke=material('clay_smoke', (0.16, 0.12, 0.12)),
                ind=material('clay_ind', (0.9, 0.84, 0.72)), trim=material('clay_trim', (0.3, 0.3, 0.3)),
                chrome=material('clay_chrome', (0.78, 0.78, 0.78)), plate=material('clay_plate', (0.92, 0.92, 0.9)),
                rep=material('clay_rep', (0.9, 0.45, 0.1)), exhaust=material('clay_exhaust', (0.6, 0.6, 0.6)))
    verts, faces, idx = build_targets()
    obs = {}
    tub_v = verts.copy(); ti = P['tub_in']        # tub: the same cage moved inward/down (no window holes)
    tub_v[:, 1] = np.sign(tub_v[:, 1])*np.maximum(np.abs(tub_v[:, 1]) - ti, 0.0)
    tub_v[:, 2] -= ti*np.clip((tub_v[:, 2] - 18.0)/4.0, 0.0, 1.0)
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
    blockouts(body, coll, cuts, mats)
    so = body.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = P['shell_t']; so.offset = -1.0
    so.use_even_offset = False; so.use_rim = True; so.use_quality_normals = False   # even offset spikes at rims
    for c in cuts.objects:   # one Boolean per cutter: the collection operand leaves non-manifold edges
        bo = body.modifiers.new('Recess_' + c.name[4:], 'BOOLEAN'); bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'; bo.object = c
    sy = mirror_mod(body); sy.name = 'Symmetry'; sy.use_bisect_axis[1] = True   # exact symmetry after solidify
    wheels(coll, mats)
    sc['iteration'] = nn
    sc.render.engine = 'BLENDER_WORKBENCH'
    path = os.path.join(out, f'antares-{nn}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print('saved', path)


if __name__ == '__main__':
    main()
